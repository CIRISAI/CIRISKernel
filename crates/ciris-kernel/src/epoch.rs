//! A room's content epochs on day one, with no MLS (0.5.2; CC 4.4.3.4, CC 4.4.3.5, CC 4.4.3.10, CC 4.4.3.22, CC 5.1).
//!
//! A room's content opens by `key_grant:epoch:v1` rows (`manifests/family_payloads_v2.cddl`, `key-grant`, in the
//! Constitution's tree): each carries `community` (the room), `minter` (an identity: the person, or the voice in a
//! private room) and `epoch` (a uint), and wraps that epoch's key to one recipient. The caller presents each as an
//! [`EpochGrant`]. The **mint** of (community, minter, epoch) is the set of grant rows sharing the three ([`mints`]).
//!
//! - [`next_epoch`]: one greater than the greatest epoch among the room's mints of that minter in the past given, 1
//!   where there is none. A function of a past, not of arrival order.
//! - The epoch rotates on a removal only, never on an admission (CC 4.4.3.10: "The epoch rotates because of a removal
//!   and never because of an admission"). An admission wraps the current epoch's key to the joiner's occurrences.
//! - **The writer's duty**: a writer seals only under a key whose mint has in its past every removal of the room's
//!   roster the writer holds; where no held key meets that, it mints first (CC 4.4.3.5: "After a removal each minter
//!   rotates its epoch DEK before its next sealed write"). [`mint_covers`] answers one mint, [`covering`] every held
//!   mint of the room: none means mint first. The removals are [`crate::seat::roster_removals`] of the room.
//! - Two keys may share (community, minter, epoch) (one minter's two devices): both stand. A writer seals under the
//!   one whose grant row id is least ([`seal_row`]; the caller's id order is the row id's bytes); a reader tries each.
//!
//! **A mint covers a removal where the removal is in the past of every row of the mint the caller presents**, not of
//! one: a later wrap of an old epoch's key to a joiner names the admission and so the removals before it, while the
//! epoch's first rows, which reached the removed member, do not. A caller that holds only such a later row of a mint
//! reads it as covering: present every held row of the mint.
//!
//! What stays the producer's: the coalescing of removals within its window T (2 s by default, CC 5.1: "all removals
//! admitted within one coalescing window T are batched into a single epoch rotation"), which is its timing and not a
//! rule over rows; the wrap set (the roster's current occurrences, [`crate::seat::Seats::roster`] and each member's
//! own key roster); and the bytes (the key, the wrap, `wrap_algorithm`).
//!
//! The reference is `models/causal_kernel/epoch.py`, checked by `check_epoch.py` (its cases, and a writer that
//! follows the duty over every history to a bound). `tests/epoch.rs` replays the cases (`tests/fixtures/epoch.json`).

use crate::conferral::Past;
use alloc::collections::BTreeMap;
use alloc::vec::Vec;
use core::fmt::Debug;

/// A `key_grant:epoch:v1` row, as this module reads it. The caller has verified and decoded it.
pub trait EpochGrant {
    /// The row's digest (persist: `RowId`).
    type Id: Ord + Clone + Debug;
    /// A room's id: the payload's `community` (a `group-ref`).
    type Group: Ord + Clone + Debug;
    /// An identity: the payload's `minter` (an `identity-ref`).
    type Key: Ord + Clone + Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// The room whose epoch key it wraps (`community`).
    fn community(&self) -> &Self::Group;
    /// The epoch's minter (`minter`).
    fn minter(&self) -> &Self::Key;
    /// The epoch index (`epoch`).
    fn epoch(&self) -> u64;
}

/// One mint: the grant rows of one room sharing a minter and an epoch, in id order.
pub struct Mint<'g, G: EpochGrant> {
    /// The minter.
    pub minter: G::Key,
    /// The epoch.
    pub epoch: u64,
    /// Its rows among those given, in id order (never empty).
    pub rows: Vec<&'g G>,
}

/// The mints of room `community` among `grants`, ordered by (minter, epoch).
pub fn mints<'g, G: EpochGrant>(grants: &[&'g G], community: &G::Group) -> Vec<Mint<'g, G>> {
    let mut by: BTreeMap<(G::Key, u64), Vec<&'g G>> = BTreeMap::new();
    for g in grants.iter().copied().filter(|g| g.community() == community) {
        by.entry((g.minter().clone(), g.epoch())).or_default().push(g);
    }
    by.into_iter()
        .map(|((minter, epoch), mut rows)| {
            rows.sort_by(|a, b| a.id().cmp(b.id()));
            Mint { minter, epoch, rows }
        })
        .collect()
}

/// The next epoch of `minter` in room `community`: one greater than the greatest epoch of its mints among `grants`
/// (a past: the grant rows held, or those in a row's past), 1 where there is none. `None` where the greatest is
/// `u64::MAX`: no epoch follows it. The order of `grants` is not read.
pub fn next_epoch<G: EpochGrant>(grants: &[&G], community: &G::Group, minter: &G::Key) -> Option<u64> {
    match grants.iter().filter(|g| g.community() == community && g.minter() == minter).map(|g| g.epoch()).max() {
        None => Some(1),
        Some(top) => top.checked_add(1),
    }
}

/// Whether `mint` covers `removals`: every removal is in the past of every row of the mint. `Err(x)` where the answer
/// waits on row `x` (the `past` oracle cannot tell until it is held); a removal known to be outside one row's past
/// answers `Ok(false)` whatever else waits. A mint with no rows covers nothing; with no removals every other mint
/// covers.
pub fn mint_covers<G: EpochGrant, P: Past<G::Id>>(
    past: &P,
    mint: &Mint<'_, G>,
    removals: &[G::Id],
) -> Result<bool, G::Id> {
    if mint.rows.is_empty() {
        return Ok(false);
    }
    let mut need = None;
    for g in &mint.rows {
        for r in removals {
            match past.in_past(r, g.id()) {
                Ok(true) => {}
                Ok(false) => return Ok(false),
                Err(x) => need = need.or(Some(x)),
            }
        }
    }
    match need {
        Some(x) => Err(x),
        None => Ok(true),
    }
}

/// The mints of room `community` among `grants` (the held grant rows) that cover `removals` (the room's concluded
/// removals the writer holds, [`crate::seat::roster_removals`]), ordered by (minter, epoch). Empty: no held key
/// meets the duty, and the writer mints first ([`next_epoch`]). `Err(x)`: a mint's answer waits on row `x`; the
/// writer may mint first instead of waiting.
pub fn covering<'g, G: EpochGrant, P: Past<G::Id>>(
    past: &P,
    grants: &[&'g G],
    community: &G::Group,
    removals: &[G::Id],
) -> Result<Vec<Mint<'g, G>>, G::Id> {
    let mut out = Vec::new();
    for m in mints(grants, community) {
        if mint_covers(past, &m, removals)? {
            out.push(m);
        }
    }
    Ok(out)
}

/// The row a writer seals under among `rows`, the grant rows of one (community, minter, epoch) it holds: the one with
/// the least id. Two keys sharing the three (one minter's two devices) both stand; every writer picks the same one,
/// and a reader tries each. `None` where `rows` is empty.
pub fn seal_row<'g, G: EpochGrant>(rows: &[&'g G]) -> Option<&'g G> {
    rows.iter().copied().min_by(|a, b| a.id().cmp(b.id()))
}
