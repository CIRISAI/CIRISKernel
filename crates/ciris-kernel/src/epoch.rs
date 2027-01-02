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
//!   `recipient_key`" (CC 4.4.3.22). However a key went off a list, it is not entitled, and no row by a key that is not entitled is read
//!   but the minter's own, so nobody off the list can make a rotation due by writing rows.
//!
//! [`seal_under`] and [`mint_covers`] (0.5.2) read a mint against removals named to them: a mint covers a removal where the removal is in
//! the past of every row of the mint. That is stricter than the text and depends on every way off a list being a named row; they stay
//! for a caller that has them.
//!
//! **Present every held row that names the mint, whoever signed it, concluded or not** (0.16.2). A key is also passed on by a holder to
//! another key of its own voice (CC 3.3.2), and that row is a row of the mint. [`EpochGrant::signer`] and [`EpochGrant::concluded`] say which
//! rows are, and this module picks them: a row by anybody but the minter that concludes nothing is a row of no mint.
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
    /// The key that signed the row (0.16.2): the minter, or a holder that passed the key on to its own voice (CC 3.3.2). Default `None`,
    /// not known: read as the minter's own row, which can only make a rotation due.
    fn signer(&self) -> Option<&Self::Key> {
        None
    }
    /// Whether the row concluded ([`crate::key_grant::concludes`]; 0.16.2). Asked of a row the minter did not sign: one that concluded nothing
    /// is a row of no mint. Default `true`.
    fn concluded(&self) -> bool {
        true
    }
}

/// The minter signed `g`, or it does not say who did.
fn by_minter<G: EpochGrant>(g: &G) -> bool {
    g.signer().is_none_or(|s| s == g.minter())
}

/// Whether `g` is a row of the mint it names: the minter signed it (concluded or not: it wrapped the key, whatever became of the row), or
/// it concluded. So nobody adds to a mint, or to the count of a minter's mints, by writing. The reference is `epoch.of_mint`.
fn of_mint<G: EpochGrant>(g: &G) -> bool {
    by_minter(g) || g.concluded()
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

/// The mints of room `community` among `grants`, ordered by (minter, epoch). A row by anybody but the minter that concluded nothing is in
/// none ([`EpochGrant::concluded`]).
pub fn mints<'g, G: EpochGrant>(grants: &[&'g G], community: &G::Group) -> Vec<Mint<'g, G>> {
    let mut by: BTreeMap<(G::Key, u64), Vec<&'g G>> = BTreeMap::new();
    for g in grants.iter().copied().filter(|g| g.community() == community && of_mint(*g)) {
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
    let held: BTreeSet<u64> = grants
        .iter()
        .filter(|g| g.community() == community && g.minter() == minter && of_mint(**g))
        .map(|g| g.epoch())
        .collect();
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
/// minter's head"): somebody who has its key may not have it now. Everybody who has it got it by a chain of the mint's rows from the minter,
/// so it is due where `entitled` refuses the minter, or where a row read names a key it refuses, or does not say which. The rows read are
/// the minter's own and those signed by a key that is entitled. One signed by a key that is not is left out: the row that gave THAT key the
/// mint is read and names it, so nothing is lost, and a removed device makes nothing due by writing (0.16.2; 0.16.1 read every row given and
/// asked for the minter's alone, so it missed a key passed on). A mint with no row to read is due.
///
/// `entitled`: whether the minter would wrap a new epoch's key to that key now, over all the rows it holds. For a room's member that is
/// each of its live keys: [`crate::seat::person_keys`] of the key the member is seated under, which leaves out a device that is off the
/// list however it went off, and one that revoked itself. The reference is `epoch.rotation_due`.
pub fn rotation_due<G: EpochGrant>(mint: &Mint<'_, G>, entitled: &dyn Fn(&G::Key) -> bool) -> bool {
    let mut read = mint.rows.iter().filter(|g| by_minter(**g) || g.signer().is_some_and(entitled)).peekable();
    !entitled(&mint.minter) || read.peek().is_none() || read.any(|g| !g.recipient().is_some_and(entitled))
}

/// The key writer `minter` seals a write in `community` under: its own [`current`] mint where no rotation of it is due
/// ([`rotation_due`]). `None`: it mints [`next_epoch`] first, to the entitled keys, and seals under that. An older epoch is never gone
/// back to. A mint of which no row is the minter's own or by an entitled key is not read as the current one (0.16.2): a device that is off
/// its list may have written it in the voice's name, and it would be due at every write. The reference is `epoch.seal_entitled`.
pub fn seal_under_entitled<'g, G: EpochGrant>(
    grants: &[&'g G],
    community: &G::Group,
    minter: &G::Key,
    entitled: &dyn Fn(&G::Key) -> bool,
) -> Option<Mint<'g, G>> {
    current_entitled(grants, community, minter, entitled).filter(|m| !rotation_due(m, entitled))
}

// ---- Which epochs a live key is owed (0.21.0; EDGE_PATH.md B53; models/causal_kernel/OWED.md) -----------------------------------------

/// The window after which an honest holder has deleted a past epoch's key under `rotate-forward`: 30 days in milliseconds
/// (`constants.tsv`, `epoch_key_retention_secs`; CC 3.2, `archive_mode`).
pub const EPOCH_KEY_RETENTION_MS: i64 = 30 * 86_400 * 1_000;

/// A room's `archive_mode` (CC 3.2): how long a minter holds the key of a past epoch.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Archive {
    /// The default: past-epoch keys are deleted after [`EPOCH_KEY_RETENTION_MS`].
    RotateForward,
    /// Past-epoch keys are kept for ever.
    Retain,
}

/// A grant row as [`grants_owed`] reads it: an [`EpochGrant`] that also says when it was made and whether it waits.
pub trait OwedGrant: EpochGrant {
    /// The instant the row states (`asserted_at`, milliseconds). The instant of a mint is the least of its rows'.
    fn asserted_at(&self) -> i64;
    /// Whether the row waits on a row not held, so that it is no conclusion yet and no refusal. Default `false`. A key whose row waits
    /// is not owed that epoch again, and the row is named in the answer.
    fn waits(&self) -> bool {
        false
    }
}

/// A voice seated in the room, with its live keys (one entry for each voice): read through the one reading of a person's keys and voices
/// ([`crate::seat::person_keys`]). A key a minter would wrap a new epoch to is a live key of a seated voice.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct VoiceKeys<K> {
    /// The voice (its name: the identity reference of its first key).
    pub voice: K,
    /// Its live keys.
    pub keys: Vec<K>,
}

/// Why a key is owed no epoch ([`KeyOwed::Nothing`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why {
    /// The voice is not seated in the room: a grant to it concludes nothing (CC 3.3.2, `key_grant_recipient_not_seat`).
    NotSeat,
    /// The key is not a live key of the voice: a grant to it concludes nothing (CC 3.3.2, `key_grant_key_not_of_voice`).
    KeyNotOfVoice,
    /// The key is the minter's own: it minted the epochs.
    Minter,
    /// The minter holds no epoch key in the room.
    NoMint,
    /// Every epoch the minter holds is reached: a concluding row of the mint names the key.
    Holds,
    /// Every epoch the key lacks has a row that waits: none is owed again until it concludes or is refused.
    Waits,
    /// It lacks only the current epoch and a rotation of it is due: the minter mints the next epoch first.
    RotationFirst,
    /// It lacks only earlier epochs and its voice holds none of them: a new member is granted no earlier epoch's.
    NoEarlier,
}

impl Why {
    /// The word: the text's token for [`Why::NotSeat`] and [`Why::KeyNotOfVoice`]; the crate's own for the rest.
    pub fn as_str(self) -> &'static str {
        match self {
            Why::NotSeat => "key_grant_recipient_not_seat",
            Why::KeyNotOfVoice => "key_grant_key_not_of_voice",
            Why::Minter => "minter",
            Why::NoMint => "no_mint",
            Why::Holds => "holds",
            Why::Waits => "waits",
            Why::RotationFirst => "rotation_first",
            Why::NoEarlier => "no_earlier",
        }
    }
}

/// What one key is owed.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum KeyOwed {
    /// These epochs, ascending: the minter wraps each to the key.
    Owed(Vec<u64>),
    /// None, and why.
    Nothing(Why),
}

/// The answer for one key asked about.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct KeyAnswer<K> {
    /// The voice asked about.
    pub voice: K,
    /// The key asked about.
    pub key: K,
    /// What it is owed.
    pub owed: KeyOwed,
}

/// [`grants_owed`]'s answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GrantsOwed<I, K> {
    /// A rotation of the minter's current mint is due (CC 4.4.3.10): it mints the next epoch ([`next_epoch`]) to every live key first.
    pub rotate: bool,
    /// The minter's current epoch: its greatest of which the minter, or an entitled key, signed a row. `None` where it has none.
    pub current: Option<u64>,
    /// One answer for each distinct (voice, key) asked about, in that order. Never in the order the keys were asked in.
    pub answers: Vec<KeyAnswer<K>>,
    /// The rows among the mint's kept epochs that wait, ascending.
    pub waits: Vec<I>,
}

/// The mint of `minter` in `community` with the greatest epoch of which the minter, or an entitled key, signed a row (CC 4.4.3.16: "A
/// minter's current epoch key is that of its greatest epoch of which the minter, or an entitled key, signed a row"). The one reading of
/// the current mint: [`seal_under_entitled`] and [`grants_owed`] ask it. The reference is `epoch.seal_entitled` and `owed._current`.
pub fn current_entitled<'g, G: EpochGrant>(
    grants: &[&'g G],
    community: &G::Group,
    minter: &G::Key,
    entitled: &dyn Fn(&G::Key) -> bool,
) -> Option<Mint<'g, G>> {
    mints(grants, community)
        .into_iter()
        .filter(|m| m.minter == *minter && m.rows.iter().any(|g| by_minter(*g) || g.signer().is_some_and(entitled)))
        .max_by_key(|m| m.epoch)
}

/// **Which epochs is each key asked about owed** (B53; CC 4.4.3.16, CC 3.3.2, CC 3.2). Asked of the grant rows held, the room's `community`,
/// the `minter`, the voices seated in it with their live keys (`roster`), the (voice, key) pairs asked about (`targets`), the room's
/// `archive` mode and `now` (milliseconds).
///
/// For each distinct pair, in (voice, key) order: a voice not seated, or a key that is not a live key of it, is owed nothing (the
/// text's tokens); a minter that holds no epoch key grants nothing; the minter's own key is owed nothing; otherwise, for each epoch whose key
/// the minter still holds, a key that is not yet reached (no concluding row of the mint names it) and whose row does not wait is owed it
/// where its voice holds it through another key (or through the minter's own), or where it is the current epoch and no rotation of it is
/// due. "No epoch is wrapped again to a key that already holds it." An epoch past the archive window is not held (the current is).
///
/// Every row of the room that names the mint is presented, whoever signed it, concluded or not ([`EpochGrant::concluded`]). The bound on
/// grants in one pass and the wait for rows not held are the host's. The reference is `owed.grants_owed`.
pub fn grants_owed<G: OwedGrant>(
    grants: &[&G],
    community: &G::Group,
    minter: &G::Key,
    roster: &[VoiceKeys<G::Key>],
    targets: &[(G::Key, G::Key)],
    archive: Archive,
    now: i64,
) -> GrantsOwed<G::Id, G::Key> {
    let entitled = |k: &G::Key| roster.iter().any(|v| v.keys.contains(k));
    let cur = current_entitled(grants, community, minter, &entitled);
    let rotate = cur.as_ref().is_some_and(|m| rotation_due(m, &entitled));
    let current = cur.as_ref().map(|m| m.epoch);
    let all = mints(grants, community);
    let kept: Vec<&Mint<'_, G>> = all
        .iter()
        .filter(|m| m.minter == *minter)
        .filter(|m| {
            let first = m.rows.iter().map(|g| g.asserted_at()).min().unwrap_or(i64::MIN);
            let past = archive == Archive::RotateForward && now.saturating_sub(first) > EPOCH_KEY_RETENTION_MS;
            Some(m.epoch) == current || !past
        })
        .collect();
    // For each kept epoch, the keys a concluding row of its mint names, and the keys a waiting row names: one read of the rows of each
    // mint, so a key is asked in the time of a search and not of a scan. Keyed by the epoch (one mint of the minter has one epoch), which
    // is all a mint's rows say here: the rows are those `mints` gave for this room and minter.
    type Named<'a, K> = (BTreeSet<&'a K>, BTreeSet<&'a K>);
    let named: BTreeMap<u64, Named<'_, G::Key>> = kept
        .iter()
        .map(|m| {
            let (mut hit, mut wait) = (BTreeSet::new(), BTreeSet::new());
            for g in &m.rows {
                if let Some(k) = g.recipient() {
                    if g.waits() {
                        wait.insert(k);
                    } else if g.concluded() {
                        hit.insert(k);
                    }
                }
            }
            (m.epoch, (hit, wait))
        })
        .collect();
    let reached = |m: &Mint<'_, G>, k: &G::Key| named.get(&m.epoch).is_some_and(|n| n.0.contains(k));
    let waiting = |m: &Mint<'_, G>, k: &G::Key| named.get(&m.epoch).is_some_and(|n| n.1.contains(k));
    let mut ask: Vec<(G::Key, G::Key)> = targets.to_vec();
    ask.sort();
    ask.dedup();
    let mut answers = Vec::with_capacity(ask.len());
    for (voice, key) in ask {
        let nothing = |why| KeyAnswer { voice: voice.clone(), key: key.clone(), owed: KeyOwed::Nothing(why) };
        let Some(seated) = roster.iter().find(|v| v.voice == voice) else {
            answers.push(nothing(Why::NotSeat));
            continue;
        };
        if !seated.keys.contains(&key) {
            answers.push(nothing(Why::KeyNotOfVoice));
            continue;
        }
        if kept.is_empty() {
            answers.push(nothing(Why::NoMint));
            continue;
        }
        if key == *minter {
            answers.push(nothing(Why::Minter));
            continue;
        }
        let holds = |m: &Mint<'_, G>| {
            seated.voice == *minter
                || seated.keys.contains(minter)
                || seated.keys.iter().any(|x| *x != key && reached(m, x))
        };
        let (mut lacking, mut waited) = (0usize, 0usize);
        let mut epochs: Vec<u64> = Vec::new();
        for m in kept.iter().filter(|m| !reached(m, &key)) {
            if waiting(m, &key) {
                waited += 1;
                continue;
            }
            lacking += 1;
            if holds(m) || (Some(m.epoch) == current && !rotate) {
                epochs.push(m.epoch);
            }
        }
        let owed = if !epochs.is_empty() {
            KeyOwed::Owed(epochs)
        } else if lacking == 0 {
            KeyOwed::Nothing(if waited > 0 { Why::Waits } else { Why::Holds })
        } else if rotate && kept.iter().any(|m| Some(m.epoch) == current && !reached(m, &key) && !waiting(m, &key)) {
            KeyOwed::Nothing(Why::RotationFirst)
        } else {
            KeyOwed::Nothing(Why::NoEarlier)
        };
        answers.push(KeyAnswer { voice: voice.clone(), key: key.clone(), owed });
    }
    let waits: BTreeSet<G::Id> =
        kept.iter().flat_map(|m| m.rows.iter()).filter(|g| g.waits()).map(|g| g.id().clone()).collect();
    GrantsOwed { rotate, current, answers, waits: waits.into_iter().collect() }
}
