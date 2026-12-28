//! A room's content epochs on day one, with no MLS (0.5.2; CC 2.7.8, CC 3.3.2, CC 4.4.3.10, CC 4.4.3.22, CC 5.1).
//!
//! A room's content opens by `key_grant:epoch:v1` rows (`manifests/family_payloads_v2.cddl`, `key-grant`, in the
//! Constitution's tree): each carries `community` (the room), `minter` and `epoch` (a uint), and wraps that epoch's
//! key to one recipient. The caller presents each as an [`EpochGrant`]. **The minter is a device**: "On the epoch axis
//! the sealer is the minter, which MUST be an active member occurrence at asserted_at" (CC 3.3.2): the minting
//! occurrence's key, or in a private room the room key. The key is named (community, minter, epoch), and its **mint**
//! is the set of grant rows sharing the three ([`mints`]).
//!
//! - [`next_epoch`]: "The epoch is the count of the writer's mint rows, and the writer's state is a fold over its own
//!   rows" (CC 2.7.8): one more than the number of the minter's own mints of the room in the past given. Where the
//!   epochs held are not exactly 1 to that number (a gap, or a number past the count), the count and the greatest
//!   disagree: the answer follows the count and says the series is irregular ([`NextEpoch::regular`]), for the store
//!   to report. Two mints under one number cannot be told from one mint's several rows here and are not seen.
//! - The epoch rotates on a removal only, never on an admission (CC 4.4.3.10: a new member "is granted the current
//!   epoch's key when a minter's roster gains them, and no earlier epoch's. The epoch rotates because of a removal
//!   and never because of an admission").
//! - **The writer's duty**: a writer seals under its own current mint ([`current`]: its mint of the room with the
//!   greatest epoch) only where no rotation of it is due; otherwise it mints first (CC 4.4.3.22: "After a removal each minter whose
//!   current epoch key reached a departed device rotates it before its next sealed write"). **Ask [`seal_under_entitled`]** (0.16.1).
//!   It reads who got the key: "A rotation is due at a minter when its current epoch key was wrapped to a device that is not
//!   entitled at the minter's head" (CC 4.4.3.10), and "A mint reached a key exactly when a row of the mint names that key in
//!   `recipient_key`" (CC 4.4.3.22). However a key went off a list, it is not entitled, and no row but the minter's own is read, so
//!   nobody else can make a rotation due by writing rows.
//!
//! [`seal_under`] and [`mint_covers`] (0.5.2) read a mint against removals named to them: a mint covers a removal where the removal is in
//! the past of every row of the mint. That is stricter than the text and depends on every way off a list being a named row; they stay
//! for a caller that has them.
//!
//! **Present every held row of the minter's own mint, and only rows the minter itself signed.** A later wrap of an old epoch's key to a
//! joiner says nothing of whom the epoch's first rows reached. A row signed by another device, of the same person too, is no row of
//! the mint (CC 4.4.3.10: "Only the minter grants its own epochs").
//!
//! What stays the producer's: the coalescing of removals within its window T (2 s by default, CC 5.1), which is its
//! timing and not a rule over rows; the wrap set (the roster's current occurrences); and the bytes (the key, the wrap,
//! `wrap_algorithm`).
//!
//! The reference is `models/causal_kernel/epoch.py`, checked by `check_epoch.py` (its cases, and two writers that
//! follow the duty over every history to a bound). `tests/epoch.rs` replays the cases (`tests/fixtures/epoch.json`).

use crate::conferral::Past;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;
use core::fmt::Debug;

/// A `key_grant:epoch:v1` row, as this module reads it. The caller has verified and decoded it.
pub trait EpochGrant {
    /// The row's digest (persist: `RowId`).
    type Id: Ord + Clone + Debug;
    /// A room's id: the payload's `community` (a `group-ref`).
    type Group: Ord + Clone + Debug;
    /// A device's key: the payload's `minter` (an `identity-ref` naming the minting occurrence; a room key in a
    /// private room).
    type Key: Ord + Clone + Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// The room whose epoch key it wraps (`community`).
    fn community(&self) -> &Self::Group;
    /// The minting occurrence's key (`minter`): the sealer of the row (CC 3.3.2).
    fn minter(&self) -> &Self::Key;
    /// The epoch index (`epoch`).
    fn epoch(&self) -> u64;
    /// The one key the wrap is made to (`recipient_key`). [`rotation_due`] reads it. Default `None`, not known: a rotation is
    /// due, so a caller that does not answer it mints at every write and never seals under a key that reached somebody it cannot name.
    fn recipient(&self) -> Option<&Self::Key> {
        None
    }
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

/// [`next_epoch`]'s answer.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct NextEpoch {
    /// The count of the minter's own mints of the room, plus one (CC 2.7.8).
    pub epoch: u64,
    /// The epochs held are exactly 1 to the count. `false`: a gap or a number past the count, so the greatest held
    /// plus one differs from [`NextEpoch::epoch`], which may name an epoch already held: a condition to report.
    pub regular: bool,
}

/// The next epoch of minter `minter` in room `community`: the count of its own mints among `grants` (a past: the
/// grant rows held, or those in a row's past), plus one, with whether its series is regular. The order of `grants`
/// is not read.
pub fn next_epoch<G: EpochGrant>(grants: &[&G], community: &G::Group, minter: &G::Key) -> NextEpoch {
    let held: BTreeSet<u64> =
        grants.iter().filter(|g| g.community() == community && g.minter() == minter).map(|g| g.epoch()).collect();
    let n = u64::try_from(held.len()).unwrap_or(u64::MAX);
    // regular: the n distinct epochs are 1..=n, so the greatest is n and the least 1
    let regular = held.first().is_none_or(|&f| f == 1) && held.last().is_none_or(|&l| l == n);
    NextEpoch { epoch: n.saturating_add(1), regular }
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

/// Minter `minter`'s current key in room `community`: its own mint with the greatest epoch among `grants`. `None`
/// where it has none.
pub fn current<'g, G: EpochGrant>(grants: &[&'g G], community: &G::Group, minter: &G::Key) -> Option<Mint<'g, G>> {
    mints(grants, community).into_iter().filter(|m| m.minter == *minter).max_by_key(|m| m.epoch)
}

/// **The writer's duty** (CC 4.4.3.22): the mint writer `minter` seals under in room `community`: its own
/// [`current`] mint, where that covers `removals` (the room's removals the writer holds,
/// [`crate::seat::room_removals`]). `Ok(None)`: it has no key, or its key does not cover them: it mints first, epoch
/// [`next_epoch`]. A writer never seals under another minter's key. `Err(x)`: the answer waits on row `x`; the writer
/// may mint first instead of waiting.
pub fn seal_under<'g, G: EpochGrant, P: Past<G::Id>>(
    past: &P,
    grants: &[&'g G],
    community: &G::Group,
    minter: &G::Key,
    removals: &[G::Id],
) -> Result<Option<Mint<'g, G>>, G::Id> {
    let Some(m) = current(grants, community, minter) else { return Ok(None) };
    Ok(if mint_covers(past, &m, removals)? { Some(m) } else { None })
}

/// Whether a rotation of `mint` is due (CC 4.4.3.10: "when its current epoch key was wrapped to a device that is not entitled at the
/// minter's head"): one of its rows wraps to a key `entitled` refuses, or does not say to which. A mint with no rows is due.
///
/// `entitled`: whether the minter would wrap a new epoch's key to that key now, over all the rows it holds. For a room's member that is
/// each of its live keys: [`crate::seat::person_keys`] of the key the member is seated under, which leaves out a device that is off the
/// list however it went off, and one that revoked itself. The reference is `epoch.rotation_due`.
pub fn rotation_due<G: EpochGrant>(mint: &Mint<'_, G>, entitled: &dyn Fn(&G::Key) -> bool) -> bool {
    mint.rows.is_empty() || mint.rows.iter().any(|g| !g.recipient().is_some_and(entitled))
}

/// The key writer `minter` seals a write in `community` under: its own [`current`] mint where no rotation of it is due
/// ([`rotation_due`]). `None`: it mints [`next_epoch`] first, to the entitled keys, and seals under that. An older epoch is never gone
/// back to. The reference is `epoch.seal_entitled`.
pub fn seal_under_entitled<'g, G: EpochGrant>(
    grants: &[&'g G],
    community: &G::Group,
    minter: &G::Key,
    entitled: &dyn Fn(&G::Key) -> bool,
) -> Option<Mint<'g, G>> {
    current(grants, community, minter).filter(|m| !rotation_due(m, entitled))
}
