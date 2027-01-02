//! **The leaves of a room's MLS group** (CC 5.1, CC 5.4.4; the leaf's door is the `mls:leaf_vouch` check):
//! `models/causal_kernel/mls.py`.
//!
//! MLS keys only addressing and live call media. A leaf is a seated member's DEVICE key, never a node key ("People,
//! not infrastructure, join a room"; "A node key is never a leaf"); it ends when its device key's occurrence is
//! revoked, its seat ends, or its vouch lapses or is withdrawn.
//!
//! **The vouch** is a row `mls:leaf_vouch`, authored by the member ([`LeafVouchRow::vouch_member`]) and signed under
//! its device key (the row's signer), stating `valid_from` and a required `valid_until`. Its `leaves` entries are
//! blinded; the entry for a room (`[leaf_key, room, suite]`) is the door's own reading of the presentation, and the
//! caller presents it as [`LeafVouchRow::vouch_room`]. This crate reads no leaf key and no suite.
//!
//! **A vouch is live** ([`leaf_vouch_live`]) when it is concluded, for the room asked, its term covers the instant
//! (`valid_from <= t < valid_until`, half-open; a vouch stating no `valid_from` or no `valid_until` is not live, the
//! text requires both), its device is one of the member's live keys ([`crate::seat::person_keys`]; "under a key that
//! is not the member's" is `leaf_vouch_not_by_member`), the device key has not revoked itself
//! ([`crate::key_end::revoked_at`], the one reading), it is not withdrawn ([`crate::withdraws::admits`], the one
//! reading: its signer under rule 1, the member it names under rule 2, and any rule the caller's [`Parties`] reads)
//! and it is not superseded: a vouch of the same device for the same room that has it in its causal past replaces it,
//! and no instant decides (a newer vouch that is itself withdrawn or lapsed still replaces it, so a withdrawn renewal
//! leaves no leaf: fail closed, as the route lane's Q5). **Two concurrent vouches of one device are both live, and
//! both are returned, none picked**: no rank.
//!
//! **A vouch's end binds a Commit only where it is in the Commit's causal past** (M11'', [`members_for_commit`]): the
//! vouches are the rows held (CC 5.1: a Commit does not name vouches), but their withdrawal and a later vouch of the same
//! device that replaces them are read in the Commit's past alone. A Commit with such an end in its past stands only where
//! its tree does not carry that leaf under that vouch; a Commit without it is untouched. The withdrawal is placed at the
//! room's scope, one per room, and a committer names it under `refs.also.cites`; no `trusted_through` on it. A term's lapse
//! is read at the Commit's own `asserted_at`, as before. [`members_at`] and [`leaf_vouch_live`] are unchanged.
//!
//! **The leaves at a roster head** ([`members_at`]) are the device keys with a live vouch whose member is seated at
//! that head: the members [`crate::seat::members_at_row`] gives, by person ([`crate::seat::Persons::base`]), so a
//! person with three vouched devices has three leaves, and the person's own key has none unless it is a vouched device.
//! A node key is never a leaf: a key that holds a `node` seat over the room, as member or as device, is out. Every row
//! is read in the concluded past of `head`, the row that names the roster head: **a vouch, a withdrawal or a
//! revocation not in that past is not read there**, so a row a caller presents to [`members_at`] (an Add) must name
//! the vouch it relies on. **A Commit does not** (0.6.12, CC 5.1: "A Commit does not name vouches ... The vouch is
//! the leaf's door, checked by whoever reads the tree"): [`members_for_commit`] reads the vouches the caller holds,
//! the seat side still in the head's past. The instant is that row's own `asserted_at` ([`Dated`]; no clock): a head stating none reads no
//! term, so it has no leaf. `Err(Wait(x))` where the head or a head it names is not held.
//!
//! **[`delta`]** is the leaves added and removed between two heads (`from` `None` is the empty group). A removal is a
//! seat that ended or a resignation, a device key revoked, a vouch that lapsed or was withdrawn. A Commit stands only
//! where it realises every removal concluded in its roster head's past (the Constitution's ruling of 2026-12-01; the
//! text is owed), so a node refuses the call key and the addressing key under an epoch while `delta` from that epoch's
//! head to the current head holds a removal.
//!
//! **Persist gathers**, for each reading: the concluded rows of the seat lane for the room (its founding record, the
//! offers and acceptances, withdrawals and removals, the self rosters of the members and their key records and
//! revocations, as for [`crate::seat::members_at_row`]); the `mls:leaf_vouch` rows for the room and the `withdraws` of
//! them (every row of the room's vouches, not only the live); the key-lane revocations of the device keys; and the
//! head rows themselves. Nothing here reads a payload: the caller presents the fields as [`LeafVouchRow`].
//!
//! **The group ids are the caller's.** The chat group is `SHA-256` over the deterministic encoding of
//! `["CEG-mls-group/3", room, gen]` and a call group `["CEG-mls-call-group/3", room, call, gen]`; this crate has no
//! crypto, so the caller computes them (a door recomputes from a group id that the group is of the room the vouch
//! names, CC 2.6.1.11).
//!
//! Read as a function of the concluded rows and the head's own instant, no arrival order is read. As shipped: not
//! yet; this is the reading the text states, for persist's M-c and M-d.
//!
//! **The Commit readings** (0.6.11; the Constitution's checked model `formal/mls_commit`, `MlsCommit.tla` and its
//! RULE.md; no sentence of the Parts states the rule yet, so none is quoted here): `models/causal_kernel/mls.py`,
//! `check_commit.py`. An `mls:commit:v1` row is authored, never counted. It names in `refs.head` the roster head it
//! realises (the row is its own head row for [`members_at`]), in `refs.prev` the Commit it extends, in
//! `refs.further_prev` the other branches it decides, and in `refs.also.cites` each KeyPackage it spends
//! ([`CommitRow`]).
//!
//! - **A Commit STANDS** ([`branch_standing`]) where every row it cites is held, every Commit it names stands, it states
//!   a roster head and its tree, and its tree holds no leaf that is not a leaf at its roster head ([`members_for_commit`] of the
//!   Commit row; no tree stated, it does not stand, so it spends no KeyPackage): it realises every removal concluded in its head's past (a seat ended, a resignation, a revoked
//!   device, a lapsed or withdrawn vouch). **A call key is derived only from a standing branch.**
//! - **The heads** ([`commit_head`]): two Commits on one predecessor both stand, as two branches ([`CommitHead::Fork`])
//!   until a later Commit names both (`prev` and `further_prev`). No instant, arrival order or digest picks one.
//! - **A KeyPackage is spent** ([`key_package_spent_by`]) by each standing Commit that cites it and whose suite it
//!   states; consume-once. A KeyPackage stating `last_resort` ([`CommitRow::key_package_last_resort`], M12) is never spent.
//! - **[`commit_delta`]** is [`delta`] from the Commit it extends to the Commit, each read by [`members_for_commit`].
//!
//! **The joiner's reading** (M13). A joiner holds no trees for the Commits before the one its Welcome cites, so the Welcome
//! counts on [`commit_stands_alone`] (the Commit read against its own tree, no ancestry: the full reading is every Commit it
//! names standing AND that, the checks written once), a KeyPackage of the joiner's device cited by the Commit, the committer's
//! signature and the joiner seated at the head. The reader's **starts** are derived, not a free input: the Commits cited by a
//! held Welcome for one of the reader's device keys `me` (a set; the union over its keys) that counts. [`branch_standing_from`],
//! [`commit_head_from`] and [`commit_delta_from`] read standing FOR the reader: the full reading, OR a start, OR standing alone
//! with every Commit it names standing for the reader; recursion stops at a start. No counting Welcome for `me`: exactly the
//! plain readings, at the cost of one pass over the held rows.
//!
//! **A Commit of a leaf that has ended** (0.17.0, CC 5.1; `models/causal_kernel/MLS_ENDED_LEAF.md`, `mls_ended.py`). A leaf ends by a held row: the removal or
//! resignation of its member, the removal or revocation of its device's key, the withdrawal of its vouch. A Commit whose sender's leaf has such an end that is not in
//! the Commit's past waits ([`CommitWait::Unrealised`]) until a Commit of the same group that has the end in its past, and is not itself such a Commit, stands: beneath
//! that one it stands as history, elsewhere it does not stand, nor does what is built on it. A Commit that has its own sender's end in its past stands only with a return
//! after it there too. A line is read back to a reader's start and no further. A reader that holds no such end reads as before.
//!
//! **A Commit that arrives before something it names does not stand until that arrives** (RULE.md: "No refusal is named
//! for it"): a Commit with an unheld name (head, prev, further_prev or a cite) is no candidate in [`commit_head`] and
//! spends no KeyPackage, so no Commit of anyone's can freeze a group's head by naming a row nobody holds. On a single
//! Commit ([`branch_standing`], [`commit_delta`]) the unheld name is `Wait`. The group ids are the caller's.
//!
//! **A room's MLS group and suite change** (0.6.19; the Constitution's rulings M4, M5' and M6;
//! `models/causal_kernel/mls.py`, `check_commit.py` Part 6). A `group:roster` version row states
//! `mls = {gen, suite}` ([`CommitRow::version_mls`]); an `mls:commit` row states `mls` always
//! ([`CommitRow::commit_mls`]) and a call group's Commit also `call`, the call id ([`CommitRow::commit_call`]; it is
//! no name, nothing waits on it); a KeyPackage states its `suite`. A higher `gen` is the successor group. The suites
//! are [`SUITE_CLASSICAL`] (77) and [`SUITE_COMPOSITE`] (0xF04D), no others. Always applied, no gate: a row that does
//! not state its `mls` fails closed. After the checks above, a Commit **stands** only where:
//!
//! - its `mls` (gen and suite) equals its head version's (M4); a Commit stating none, or a head version stating none,
//!   does not stand;
//! - its head version is well-formed (M5'): its suite is one of the two; no version in its past states a higher gen;
//!   a version in its past of the same gen states the same suite (no suite change in place); the classical suite is
//!   not stated once a version in its past states the composite (no going back);
//! - the Commits it names (`prev`, `further_prev`) state the same gen and the same `call` (none equals none);
//! - (M9) every KeyPackage it cites states a `suite` ([`CommitRow::key_package_suite`], required) equal to the
//!   Commit's `mls.suite`; one stating none, and the Commit does not stand; [`key_package_spent_by`] counts only those
//!   Commits;
//! - no two held versions of a different gen or suite from one fork point, neither in the other's past, lack a held version
//!   that descends from both, where the Commit's `mls` is one of the two: the Commit waits (`Wait` on the least id
//!   that is the lesser of such a pair), never one picked;
//! - (M6) where a held concluded version of another gen has the Commit's head in its past, the Commit is in that
//!   version's causal past: the successor group ends the Commits it does not hold.
//!
//! **[`welcome_counts`]** reads a Welcome ([`WelcomeRow`]): it counts only where the Commit it cites stands (a wait
//! propagates; a Commit not held is a wait on it), its signer is the Commit's signer, and its joiner is seated at the
//! head the Commit names ([`crate::seat::members_at_row`] of the Commit), and, where the Commit's suite is the
//! composite, the Commit names its tree ([`CommitRow::commit_names_tree`]: its `evidence_refs` holds exactly the
//! tree-blob digest, at most one entry and only under 61517, admission refusing anything else, so non-empty names the
//! tree; under 77 nothing changes). It is read at read time, not at
//! admission: a Welcome may arrive before its Commit. The door checks stay the caller's: the message's group id and
//! suite against the row, a vouch's suite equal to its group head's, a call group's suite the room head's.

use crate::cut::CutSpec;
use crate::key_end::{self, KeyEndRow};
use crate::layers::Concluded;
use crate::seat::{self, Obj, Persons, SeatKind, SeatLaw, SeatRow, Seats};
use crate::withdraws::{self, Parties, WithdrawRow};
use crate::{covers_at, Dated, Wait};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// The classical suite a room's MLS group states (`suite` 77).
pub const SUITE_CLASSICAL: u64 = 77;
/// The composite suite (`suite` 0xF04D, 61517): the one successor of [`SUITE_CLASSICAL`]; no other suite is allowed.
pub const SUITE_COMPOSITE: u64 = 0xF04D;

/// A row's `mls = {gen, suite}`: the group generation and the ciphersuite it states. A higher `gen` is the successor
/// group.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Mls {
    /// The group generation (`gen`).
    pub gen: u64,
    /// The ciphersuite (`suite`): [`SUITE_CLASSICAL`] or [`SUITE_COMPOSITE`].
    pub suite: u64,
}

/// A row as this module reads it, beside the seat lane's and the key lane's. Every default fails closed: a row that
/// does not say is no vouch, and a vouch that does not say its member, room or term is not live.
pub trait LeafVouchRow: SeatRow + KeyEndRow {
    /// The row is an `mls:leaf_vouch`. Default: no.
    fn is_leaf_vouch(&self) -> bool {
        false
    }
    /// On a vouch: the member whose leaf it is (its `author`, `iss` and `sub`: a person, an agent, or in a private room
    /// a voice). The device key is the row's signer. Default: none.
    fn vouch_member(&self) -> Option<&Self::Key> {
        None
    }
    /// On a vouch: the room its presented entry discloses (the room's derived id read as the room). Default: none.
    fn vouch_room(&self) -> Option<Obj<Self::Id, Self::Key>> {
        None
    }
    /// On a vouch: `valid_from`. Default: none.
    fn vouch_from(&self) -> Option<<Self as KeyEndRow>::T> {
        None
    }
    /// On a vouch: `valid_until`, required by the text. Default: none (not live).
    fn vouch_until(&self) -> Option<<Self as KeyEndRow>::T> {
        None
    }
    /// On a `withdraws` of a vouch: the vouch it withdraws. Default: none.
    fn vouch_withdraws(&self) -> Option<&Self::Id> {
        None
    }
    /// On a vouch: the `suite` it states, 77 or 61517 and no other value. Only [`vouch_door`] reads it (a vouch that states none is a presentation
    /// that is not valid; a vouch of 77 is retired by the release's stop). Default: none.
    fn vouch_suite(&self) -> Option<u64> {
        None
    }
}

/// The leaves added and removed between two heads: device keys.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Delta<K> {
    /// Leaves at `to` that are not leaves at `from`.
    pub adds: BTreeSet<K>,
    /// Leaves at `from` that are not leaves at `to`.
    pub removes: BTreeSet<K>,
}

// a vouch and its withdrawal as the one withdrawal reading sees them: the member a vouch names is its subject
struct AsWithdraw<'a, R>(&'a R);

impl<R: LeafVouchRow> WithdrawRow for AsWithdraw<'_, R> {
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.0.id()
    }
    fn signer(&self) -> &R::Key {
        self.0.signer()
    }
    fn subjects(&self) -> &[R::Key] {
        self.0.vouch_member().map(core::slice::from_ref).unwrap_or(&[])
    }
    fn family(&self) -> Option<&str> {
        self.0.vouch_member().map(|_| withdraws::LEAF_VOUCH)
    }
}

// whether vouch `v` has an admitted withdrawal among the concluded rows of `c`; `only` limits it to the withdrawals that
// are rows of that set (M11'': a Commit's past)
fn withdrawn<R: LeafVouchRow>(
    c: &Concluded<'_, R>,
    v: usize,
    who: &Parties<'_, R::Key, R::Id>,
    only: Option<&Concluded<'_, R>>,
) -> bool {
    withdrawals(c, v, who).into_iter().any(|w| only.is_none_or(|p| p.g.idx(c.g.row(w).id()).is_some()))
}

// the admitted withdrawals of the vouch `v` among the concluded rows of `c`
fn withdrawals<R: LeafVouchRow>(c: &Concluded<'_, R>, v: usize, who: &Parties<'_, R::Key, R::Id>) -> Vec<usize> {
    let vr = c.g.row(v);
    let past = |a: &R::Id, b: &R::Id| -> Result<bool, R::Id> {
        match (c.g.idx(a), c.g.idx(b)) {
            (Some(x), Some(y)) => Ok(c.g.in_past(x, y)),
            (None, _) => Err(a.clone()),
            (_, None) => Err(b.clone()),
        }
    };
    let ends = |w: &usize| {
        let wr = c.g.row(*w);
        wr.vouch_withdraws() == Some(vr.id()) && withdraws::admits(&AsWithdraw(wr), &AsWithdraw(vr), &past, who).is_ok()
    };
    c.cs().iter().copied().filter(ends).collect()
}

// The person the device `d` vouches for by the vouch at `v` of `vc`, for a Commit whose past is `c` (CC 5.1): the authored-row reading (M10, M10.5)
// over the rows of the Commit's past and of the vouch's own past alone. The removal or revocation of a device's key, and a second list that
// names the key, end the link for a Commit only where they are in the Commit's past: the Commits before stand, whoever sent them, and the next
// takes the leaf out. The reference is `mls._link_person`.
fn link_person<R, S>(
    c: &Concluded<'_, R>,
    vc: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    v: usize,
    d: &R::Key,
) -> Option<R::Key>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    // where no end of `d` is held, a person read from the rows held is the person read from fewer of them
    if !seat::names_key_end(vc, d) {
        let held = seat::author_person_at(vc, v, law, spec, d);
        if held.is_some() {
            return held;
        }
    }
    let in_c = |q: usize| c.g.idx(vc.g.row(q).id()).is_some_and(|i| c.cs().binary_search(&i).is_ok());
    let rows: Vec<&R> =
        vc.cs().iter().copied().filter(|&q| q == v || vc.g.in_past(q, v) || in_c(q)).map(|q| vc.g.row(q)).collect();
    let both = Concluded::with(vc.g.sub(rows), None);
    let at = both.g.idx(vc.g.row(v).id())?;
    seat::author_person_at(&both, at, law, spec, d)
}

/// Who is seated in a room, by name: what a row reads of its roster ([`seated_before`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Seated<K> {
    /// The persons: each by its first key, whichever of its keys is seated.
    pub persons: BTreeSet<K>,
    /// The keys the room has seated as agents: each its own, whoever lists it.
    pub agents: BTreeSet<K>,
}

/// Who the keys of `roster` hold their seats for, over the seats `seats` of the set whose rows are `rows`: the persons by the list, and the keys a room has seated as
/// machines. Neither holds a node's seat.
///
/// A MACHINE'S SEAT IS THE KEY'S OWN. An agent's key is seated "in a scope of its own" (CC 4.5.4), and of a vouch "the signer is the member whose leaf it is"
/// (CC 3.1.4). So the key that holds an `agent` seat, or a member's seat that is an agent's place (`KEY_KIND.md` 5a), is owed its leaf under its own name, whoever
/// lists it, and no person is read in by that seat. A node's seat gives nobody a leaf (CC 3.1.4: "a node key never vouches"), so it reads no person in either. A key
/// that also holds a member's seat in a person's place is read by the list for that seat, as every member's seat is. The reference is `mls._seated`.
fn seated_of<R: LeafVouchRow, S: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    rows: &[&R],
    law: &SeatLaw,
    spec: &S,
    roster: &BTreeSet<R::Key>,
    room: &Obj<R::Id, R::Key>,
) -> Seated<R::Key> {
    let nodes = seats.holders(seat::NODE, room, None);
    // (the one split of a room's roster; a seat in a node's place gives no leaf, as a node's seat)
    let (agents, both) = (seats.placed("member", room, true), seats.placed("member", room, false));
    let mut machines = seats.roster_keys(room, true);
    machines.retain(|k| roster.contains(k) && (agents.contains(k) || !both.contains(k)));
    let in_person_place = seats.roster_keys(room, false);
    let by_list: BTreeSet<R::Key> = roster
        .iter()
        .filter(|k| in_person_place.contains(*k) || !(machines.contains(*k) || nodes.contains(*k)))
        .cloned()
        .collect();
    let kv = spec.key_view().unwrap_or(key_end::none());
    Seated { persons: Persons::over(rows, law, spec, Some(room), kv).base(&by_list), agents: machines }
}

/// **Who a Commit will read as seated, asked before it is a row**: a row naming the roster heads `heads` of `room`, and the rows `names` besides, has those rows and
/// what lies under them as its past. By name, with no instant and no suite: which device of a person has a live vouch is [`members_for_commit`]'s, once the Commit
/// is placed. The answer is what that reads its members from, by the same two steps ([`crate::seat::members_at_row`]'s roster at the heads, and whose seats its keys
/// hold). Ask it again for each smaller past a plan tries. `Err(Wait(x))`: the least id among `heads` and `names` that is not held. A head that is held and has not
/// concluded seats nobody, here as for a placed Commit, whatever other head is named beside it: build nothing on that answer, and ask again when rows arrive. The
/// reference is `mls.seated_before`.
pub fn seated_before<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    room: &Obj<R::Id, R::Key>,
    heads: &[R::Id],
    names: &[R::Id],
) -> Result<Seated<R::Key>, Wait<R::Id>>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    if let Some(lack) = heads.iter().chain(names).filter(|i| c.g.idx(i).is_none()).min() {
        return Err(Wait(lack.clone()));
    }
    let named: Vec<usize> = heads.iter().chain(names).filter_map(|i| c.g.idx(i)).collect();
    let p: Vec<usize> =
        c.cs().iter().copied().filter(|&q| named.iter().any(|&n| n == q || c.g.in_past(q, n))).collect();
    let Some(&at) = named.first() else {
        return Ok(Seated { persons: BTreeSet::new(), agents: BTreeSet::new() });
    };
    let roster = seat::roster_at_heads(c, law, spec, at, &p, room, heads);
    let sub = Concluded::with(c.g.sub(p.iter().map(|&q| c.g.row(q))), None);
    let rows: Vec<&R> = sub.cs().iter().map(|&q| sub.g.row(q)).collect();
    Ok(seated_of(&Seats::new(&sub, law, spec, None), &rows, law, spec, &roster, room))
}

// The ways a vouch is not in force for a leaf (CC 5.1, "The door of a leaf"), as bits: the door reads them in the order the text names the refusals, whichever of them hold.
const W_ABSENT: u8 = 1; // no `valid_from` or `valid_until`, or the instant is before `valid_from`
const W_LAPSED: u8 = 2; // its term is over
const W_ENDED: u8 = 4; // its device key is revoked or evicted, it is withdrawn, or a later vouch of the device replaces it
const W_NOT_BY_MEMBER: u8 = 8; // it names no member, its member holds no seat at the head (door 4), a node's key, a key the room seated as a machine, or a device that is not the member's

// For each of `vouches` (rows of `vc`), the ways it is not in force for the members `roster` counts as, over the concluded set `c`, at `t` (none: all absent): a set of bits,
// empty where it is live. The seat side (persons, node seats, a device's keys and revocation) is read over `c`; the vouches, their withdrawals and their ends over `vc`. They
// are the same set for [`members_at`]; for a Commit's tree ([`members_for_commit`]) `vc` is the whole held set, `c` the Commit's past, and an end (a withdrawal, a replacing
// vouch) counts only where it is in `c` (M11''). `first`: stop at the first way found (liveness needs only whether there is one). The one reading [`live_in`] and
// [`vouch_door`] share. The reference is `mls._refusals`.
#[allow(clippy::too_many_arguments)]
fn refusals_in<'a, 'b, R, S>(
    c: &Concluded<'a, R>,
    vc: &Concluded<'b, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    roster: &BTreeSet<R::Key>,
    room: &Obj<R::Id, R::Key>,
    t: Option<<R as KeyEndRow>::T>,
    vouch_link: bool,
    vouches: &[usize],
    first: bool,
) -> BTreeMap<usize, u8>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    let Some(t) = t else { return vouches.iter().map(|&v| (v, W_ABSENT)).collect() };
    // what is read of the device lists is kept for every vouch below: vouches with one past read one list
    let lists = seat::RosterMemo::default();
    let shared = crate::cut::WithRosters::new(spec, &lists);
    let spec = &shared;
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let seats = Seats::new(c, law, spec, None);
    let nodes = seats.holders(seat::NODE, room, None);
    let Seated { mut persons, agents: machines } = seated_of(&seats, &rows, law, spec, roster, room);
    // a key the room HAS seated as a machine is owed the room's keys by that seat alone and as itself: no device of a person there while the seat stands, and
    // owed nothing new once it has ended, also where the key itself holds a member's seat (`KEY_IN_ROOM.md` 6; CC 4.4.3.16)
    let mut was: BTreeMap<R::Key, bool> = BTreeMap::new();
    persons.extend(machines.iter().cloned());
    let mut keys: BTreeMap<R::Key, BTreeSet<R::Key>> = BTreeMap::new();
    let mut out: BTreeMap<usize, u8> = BTreeMap::new();
    for &v in vouches {
        let r = vc.g.row(v);
        let d = r.signer();
        let mut why = 0u8;
        'w: {
            let m = r.vouch_member();
            match m {
                None => why |= W_NOT_BY_MEMBER,
                Some(m) if nodes.contains(m) || nodes.contains(d) => why |= W_NOT_BY_MEMBER,
                // door 4 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): what ends a vouch is
                // listed and closed (its term, its withdrawal in the Commit's past, the removal or revocation of a device's key); the end of a seat in the
                // room is not among them, so a key of a person who holds no seat at the head is a key that is not the member's
                Some(m) if !persons.contains(m) => why |= W_NOT_BY_MEMBER,
                Some(_) => {}
            }
            if first && why != 0 {
                break 'w;
            }
            match (r.vouch_from(), r.vouch_until()) {
                (Some(from), Some(until)) => {
                    if !covers_at(Some(from), Some(until), &t) {
                        why |= if t < from { W_ABSENT } else { W_LAPSED };
                    }
                }
                _ => why |= W_ABSENT,
            }
            if first && why != 0 {
                break 'w;
            }
            let Some(m) = m else { break 'w };
            // the leaf of a machine's seat, vouched by that key under its own name: no person's list is read for it, neither a link nor
            // an eviction (a further key of an agent, vouched under the agent's name, is read by the agent's own list below, as before)
            let own = machines.contains(m) && d == m;
            if !own && *was.entry(d.clone()).or_insert_with(|| seat::machine_seated_in(&rows, law, spec, room, d)) {
                why |= W_NOT_BY_MEMBER;
                if first {
                    break 'w;
                }
            }
            if own {
            } else if vouch_link {
                // M10: a Commit reads each vouch's member-to-device link in the VOUCH's own causal past (the device's self-roster
                // add is never in the Commit's past), through the authored-row reading (`link_person`); an eviction of the device
                // in the Commit's own past still removes the leaf.
                if link_person(c, vc, law, spec, v, d).as_ref() != Some(m) {
                    why |= W_NOT_BY_MEMBER;
                }
                if seat::key_evicted_for(c, vc, law, spec, r.id(), d) {
                    why |= W_ENDED;
                }
            } else {
                if !keys
                    .entry(m.clone())
                    .or_insert_with(|| seat::person_keys(c, law, spec, m, &seat::room_place(c, law, room)))
                    .contains(d)
                {
                    why |= W_NOT_BY_MEMBER;
                }
                // CC 3.3.6.4: at a head, an eviction of the device ends the vouch unless a standing return is in the vouch's own past
                if seat::key_evicted_for(c, vc, law, spec, r.id(), d) {
                    why |= W_ENDED;
                }
            }
            if first && why != 0 {
                break 'w;
            }
            // M11'': a Commit reads an END of a vouch (its withdrawal, a later vouch of the device that replaces it) only where
            // it is a row of the Commit's causal past `c`; the instant reading (`vouch_link` false) reads `vc`, the same set
            let ends = vouch_link.then_some(c);
            if key_end::revoked_at(c, d, Some(t)) || withdrawn(vc, v, who, ends) {
                why |= W_ENDED;
            }
            // superseded: a vouch of the same device for the room that has this one in its past
            if vouches.iter().any(|&w| {
                w != v
                    && vc.g.row(w).signer() == d
                    && vc.g.in_past(v, w)
                    && ends.is_none_or(|p| p.g.idx(vc.g.row(w).id()).is_some())
            }) {
                why |= W_ENDED;
            }
        }
        out.insert(v, why);
    }
    out
}

// the live vouches over the concluded set `c`: each device key with the ids of its live vouches for `room` at `t`, for the members `roster` counts as. The one
// reading [`leaf_vouch_live`] and [`members_at`] share: a vouch is live where [`refusals_in`] finds no way it is not.
#[allow(clippy::too_many_arguments)]
fn live_in<'a, 'b, R, S>(
    c: &Concluded<'a, R>,
    vc: &Concluded<'b, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    roster: &BTreeSet<R::Key>,
    room: &Obj<R::Id, R::Key>,
    t: Option<<R as KeyEndRow>::T>,
    vouch_link: bool,
) -> BTreeMap<R::Key, BTreeSet<R::Id>>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    if t.is_none() {
        return BTreeMap::new();
    }
    let vouches: Vec<usize> = vc
        .cs()
        .iter()
        .copied()
        .filter(|&i| {
            let r = vc.g.row(i);
            r.is_leaf_vouch() && r.vouch_room().as_ref() == Some(room)
        })
        .collect();
    let mut out: BTreeMap<R::Key, BTreeSet<R::Id>> = BTreeMap::new();
    for (v, why) in refusals_in(c, vc, law, spec, who, roster, room, t, vouch_link, &vouches, true) {
        if why == 0 {
            let r = vc.g.row(v);
            out.entry(r.signer().clone()).or_default().insert(r.id().clone());
        }
    }
    out
}

/// The live vouches of `device` for `room` at the instant `t` the caller reads, over the concluded set `c`: its member
/// seated in the room now ([`crate::seat::live_roster`], by person), the device one of the member's live keys, the term
/// covering `t`, no revocation of the device key, no admitted withdrawal, no later vouch of the device that has it in
/// its past. The ids, every one named and none picked (two concurrent vouches are both live); empty is no live
/// vouch. The reference is `mls.leaf_vouch_live`.
pub fn leaf_vouch_live<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    device: &R::Key,
    t: &<R as KeyEndRow>::T,
) -> BTreeSet<R::Id>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    let roster = seat::live_roster(c, law, spec, room);
    live_in(c, c, law, spec, who, &roster, room, Some(*t), false).remove(device).unwrap_or_default()
}

/// The leaves of `room` at the roster head of the held row `head` (the row that names it, as
/// [`crate::seat::members_at_row`] reads it): the device keys with a live vouch, in the row's own concluded past and at
/// its own `asserted_at`, whose member is seated at the head. Never a node key. `Err(Wait(x))` where `head` or a head it
/// names is not held. The reference is `mls.members_at`.
pub fn members_at<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    head: &R::Id,
) -> Result<BTreeSet<R::Key>, Wait<R::Id>>
where
    R: LeafVouchRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let roster = seat::members_at_row(c, law, spec, head, room)?;
    let i = c.g.idx(head).ok_or_else(|| Wait(head.clone()))?;
    let past: Vec<&R> =
        c.g.ancestors(i).iter().filter(|q| c.cs().binary_search(q).is_ok()).map(|q| c.g.row(q)).collect();
    let sub = Concluded::with(c.g.sub(past.iter().copied()), None);
    let t = c.g.row(i).asserted_at();
    Ok(live_in(&sub, &sub, law, spec, who, &roster, room, t, false).into_keys().collect())
}

/// The leaves a Commit's tree may hold: [`members_at`] of the Commit row, except that the vouches are those HELD in `c`,
/// not those in the Commit's causal past. M11'' (Constitution, 2026-12-05): an END of a vouch, its withdrawal or a later
/// vouch of the same device that replaces it, binds a Commit only where the end is in the Commit's causal past: a Commit
/// with the end in its past stands only where its tree does not carry that leaf under that vouch, a Commit without it is
/// untouched. The same holds for the removal or revocation of the device's key (0.16.0; from 0.6.20 on, one that neither had the vouch in its
/// past nor named it in `trusted_through` felled every Commit that carried the leaf). The withdrawal is placed at the room's scope, one per room, and a committer names it under `refs.also.cites`
/// (a Commit that names a Commit with it in its past has it in its own); no `trusted_through` on it. A term's lapse
/// stays read at the Commit's own `asserted_at`. CC 5.1: "A Commit does not name
/// vouches ... The vouch is the leaf's door, checked by whoever reads the tree"; a vouch cannot be a cited row, since
/// "A row that vouches for several rooms is placed at `self`, and each room sees only its presentation", so a room's
/// node would wait for ever on a row it is never served. A vouch counts where it is held, live for the room at the
/// Commit's own `asserted_at` (the rule `live_in` applies: term, the member's own device, not revoked, not withdrawn,
/// not ended in the Commit's past) and its member is seated at the head. The seat side (who is seated, the removals concluded, the
/// device revocations) stays read in the head's past, as [`members_at`]. Never a node key. Monotone in the held rows as
/// [`members_at`] is, inputs only. `Err(Wait(x))` as [`members_at`]. The reference is `mls.members_for_commit`.
pub fn members_for_commit<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commit: &R::Id,
) -> Result<BTreeSet<R::Key>, Wait<R::Id>>
where
    R: LeafVouchRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    Ok(vouches_for_commit(c, law, spec, who, room, commit)?.into_keys().collect())
}

/// [`members_for_commit`] with the vouches: each device a Commit's tree may hold, mapped to the ids of the vouches it stands
/// under, read as [`members_for_commit`] reads them (the vouches held in `c`, each live for the room at the Commit's own
/// `asserted_at` and not ended in the Commit's causal past; a returned device's key read per vouch, so a vouch from before
/// its return is not among them). Its keys are [`members_for_commit`]. A reader that answers per vouch (which vouch a leaf
/// stands under, which presented vouch is at its end) reads it here. `Err(Wait(x))` as [`members_at`]. The reference is
/// `mls.vouches_for_commit`.
pub fn vouches_for_commit<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commit: &R::Id,
) -> Result<BTreeMap<R::Key, BTreeSet<R::Id>>, Wait<R::Id>>
where
    R: LeafVouchRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let roster = seat::members_at_row(c, law, spec, commit, room)?;
    let i = c.g.idx(commit).ok_or_else(|| Wait(commit.clone()))?;
    let past: Vec<&R> =
        c.g.ancestors(i).iter().filter(|q| c.cs().binary_search(q).is_ok()).map(|q| c.g.row(q)).collect();
    let sub = Concluded::with(c.g.sub(past.iter().copied()), None);
    let t = c.g.row(i).asserted_at();
    Ok(live_in(&sub, c, law, spec, who, &roster, room, t, true))
}

/// The leaves a Commit that is not yet a row may carry, asked BEFORE it exists: a Commit naming the roster heads `heads` of `room` and the rows `names` besides, standing at the
/// instant `t`. What [`members_for_commit`] reads once the row is there, by the same steps: the roster at the heads (`seat::roster_at_heads`), the vouches held and their
/// ends read in the rows named and what lies under them, as [`seated_before`] reads who is seated. `Err(Wait(x))`: the least of `heads` and `names` not held. A committer asks it
/// for the tree it is about to state ([`committer_duty`]). The reference is `mls.leaves_before`.
#[allow(clippy::too_many_arguments)]
pub fn leaves_before<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    heads: &[R::Id],
    names: &[R::Id],
    t: &<R as KeyEndRow>::T,
) -> Result<BTreeSet<R::Key>, Wait<R::Id>>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    over_draft(c, law, spec, room, heads, names, |sub, roster| {
        live_in(sub, c, law, spec, who, roster, room, Some(*t), true).into_keys().collect()
    })
}

// What a Commit not yet a row reads: the set of rows of its past (the rows it names, `heads` and `names`, and what lies under them) and the roster at its heads, handed to `f`.
// `Err(Wait(x))`: the least of `heads` and `names` not held. The one place the draft's past is found ([`leaves_before`], the duty of a committer).
fn over_draft<R, S, T>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    room: &Obj<R::Id, R::Key>,
    heads: &[R::Id],
    names: &[R::Id],
    f: impl FnOnce(&Concluded<'_, R>, &BTreeSet<R::Key>) -> T,
) -> Result<T, Wait<R::Id>>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    if let Some(lack) = heads.iter().chain(names).filter(|i| c.g.idx(i).is_none()).min() {
        return Err(Wait(lack.clone()));
    }
    let named: Vec<usize> = heads.iter().chain(names.iter()).filter_map(|i| c.g.idx(i)).collect();
    let p: Vec<usize> =
        c.cs().iter().copied().filter(|&q| named.iter().any(|&n| n == q || c.g.in_past(q, n))).collect();
    let sub = Concluded::with(c.g.sub(p.iter().map(|&q| c.g.row(q))), None);
    let Some(&at) = named.first() else { return Ok(f(&sub, &BTreeSet::new())) };
    let roster = seat::roster_at_heads(c, law, spec, at, &p, room, heads);
    Ok(f(&sub, &roster))
}

/// The leaves added and removed between two heads of `room`: [`members_at`] at `to` less [`members_at`] at `from`, and
/// the reverse; `from` `None` is the empty group. A node holding a call key or an addressing key under the epoch of
/// `from` refuses it while `removes` is not empty (see the module). `Err(Wait(x))` as [`members_at`] (`to` is read
/// first). The reference is `mls.delta`.
pub fn delta<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    from: Option<&R::Id>,
    to: &R::Id,
) -> Result<Delta<R::Key>, Wait<R::Id>>
where
    R: LeafVouchRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    delta_by(from, to, |h| members_at(c, law, spec, who, room, h))
}

// the delta between two heads, the leaves of a head read by `at`
fn delta_by<K: Ord + Clone, I, F>(from: Option<&I>, to: &I, at: F) -> Result<Delta<K>, Wait<I>>
where
    F: Fn(&I) -> Result<BTreeSet<K>, Wait<I>>,
{
    let b = at(to)?;
    let a = match from {
        Some(f) => at(f)?,
        None => BTreeSet::new(),
    };
    Ok(Delta { adds: b.difference(&a).cloned().collect(), removes: a.difference(&b).cloned().collect() })
}

/// An `mls:commit:v1` row (and a KeyPackage it spends) as this module reads it, beside [`LeafVouchRow`]. The Commit's
/// roster head is [`SeatRow::head`] (`refs.head`). Every default fails closed: a row that does not say is no Commit, and a
/// Commit that states no head or no tree does not stand.
pub trait CommitRow: LeafVouchRow {
    /// The row is an `mls:commit:v1`. Default: no.
    fn is_commit(&self) -> bool {
        false
    }
    /// On a Commit: the Commit it extends (`refs.prev`); none on the group's first epoch. Default: none.
    fn commit_prev(&self) -> Option<&Self::Id> {
        None
    }
    /// On a Commit: the other branches it names (`refs.further_prev`). Default: none.
    fn commit_further_prev(&self) -> &[Self::Id] {
        &[]
    }
    /// On a Commit: each KeyPackage it spends (`refs.also.cites`). Default: none.
    fn commit_cites(&self) -> &[Self::Id] {
        &[]
    }
    /// On a Commit: the device keys the group's tree holds once it is applied, as the caller reads the group (this crate
    /// reads no MLS bytes). Default: none stated, so the Commit does not stand.
    fn commit_leaves(&self) -> Option<&[Self::Key]> {
        None
    }
    /// On a Commit: the `mls = {gen, suite}` it states. Default: none stated, so a Commit does not stand.
    fn commit_mls(&self) -> Option<Mls> {
        None
    }
    /// On a Commit: the call id (`call`, 32 bytes) of a call group's Commit; none is the room's chat group. Not a name:
    /// nothing waits on it. Default: none.
    fn commit_call(&self) -> Option<[u8; 32]> {
        None
    }
    /// On a KeyPackage: the `suite` it states (77 or 61517; M9, required). Default: none, so a Commit citing it does not
    /// stand.
    fn key_package_suite(&self) -> Option<u64> {
        None
    }
    /// On a KeyPackage: the leaf vouch its leaf key stands under (door 5, derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the
    /// steward may overturn it, #328): the host states it, as the kernel reads no MLS bytes. A KeyPackage is fresh only where that vouch is a vouch of the
    /// device for the room, in force at the Commit's instant and not the one withdrawn. Default: none, so the KeyPackage is not fresh (fails closed).
    fn key_package_vouch(&self) -> Option<&Self::Id> {
        None
    }
    /// Whether the row is an `mls:key_package`. Default: no (fails closed; an adopter presents it, as `is_commit`).
    fn is_key_package(&self) -> bool {
        false
    }
    /// Whether the row is a `membership:acceptance` placed as a row (the ask of M13' (b)). Default: no.
    fn is_acceptance(&self) -> bool {
        false
    }
    /// On a KeyPackage: whether it states `last_resort` (literal true; M12). A last-resort KeyPackage is never spent:
    /// several standing Commits may cite it ([`key_package_spent_by`] names none). Default: no.
    fn key_package_last_resort(&self) -> bool {
        false
    }
    /// On a Commit: whether its `evidence_refs` is non-empty, which names the tree blob (at most one entry, and only under
    /// the composite suite: admission refuses anything else). Default: no.
    fn commit_names_tree(&self) -> bool {
        false
    }
    /// On a `group:roster` version row: its `mls = {gen, suite}`; none on every other row. Default: none. A Commit whose
    /// head is a membership row (an admission, a removal) takes the `mls` of the version that row's head leads down to; on a
    /// version that states none no Commit stands.
    fn version_mls(&self) -> Option<Mls> {
        None
    }
}

/// A Welcome (`mls:welcome`) as [`welcome_counts`] reads it, beside [`CommitRow`]. Every default fails closed.
pub trait WelcomeRow: CommitRow {
    /// The row is a Welcome. Default: no.
    fn is_welcome(&self) -> bool {
        false
    }
    /// On a Welcome: the Commit it cites. Default: none.
    fn welcome_commit(&self) -> Option<&Self::Id> {
        None
    }
    /// On a Welcome: the key of the joiner it is for. Default: none.
    fn welcome_joiner(&self) -> Option<&Self::Key> {
        None
    }
}

// whether a cited KeyPackage states the suite of the Commit (M9); one stating none is of no Commit
fn kp_suite_is<R: CommitRow>(kp: &R, commit: &R) -> bool {
    kp.key_package_suite().is_some() && kp.key_package_suite() == commit.commit_mls().map(|m| m.suite)
}

/// The head of a group's Commits ([`commit_head`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum CommitHead<I> {
    /// No Commit stands: the group's first epoch is the head.
    Empty,
    /// One head.
    One(I),
    /// Two or more branches, none decided. No instant, arrival order or digest picks.
    Fork(BTreeSet<I>),
    /// No Commit stands and at least one waits on a name not held (the least missing id).
    Waits(I),
}

/// The heads of a group's Commits and, beside them, the tips of the lines that wait ([`commit_head`], [`commit_head_from`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GroupHead<I: Ord> {
    /// The heads over the Commits that stand. A Commit beneath a waiting line may be one of them: extending it leaves that line.
    pub head: CommitHead<I>,
    /// The tips of the lines that wait for an end to be realised, each with the ends (row ids). A device stays on its line; a member realises an
    /// end by a Commit on the tip with that end in its past. Empty where nothing waits.
    pub waiting: BTreeMap<I, BTreeSet<I>>,
}

/// Why a Commit does not stand yet ([`branch_standing`], [`branch_standing_from`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum CommitWait<I: Ord> {
    /// A row is not held (the least missing id): ask for it. Said before anything else.
    Row(I),
    /// A sender on the Commit's line has ended, the reader holds these ends (row ids), and no standing Commit has realised one: nothing to ask
    /// for. The Commit heads nothing, spends nothing and gives no new key; a key derived before stays in use, and nobody leaves the line.
    Unrealised(BTreeSet<I>),
}

// "stands by the other rules" (CC 5.1), what the reading of ended leaves ([`Ended`]) is read over
trait Base<R: CommitRow> {
    fn stands(&mut self, id: &R::Id) -> Result<bool, R::Id>;
    // whether the Commit stands ONLY because it is a start of the reader: its line ends there
    fn only_start(&mut self, _: &R::Id) -> bool {
        false
    }
}

impl<R, S> Base<R> for Stands<'_, '_, '_, R, S>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    fn stands(&mut self, id: &R::Id) -> Result<bool, R::Id> {
        Stands::stands(self, id)
    }
}

// [`Stands::loose`] as a base: the reading that needs no tree
struct Loose<'x, 'a, 'b, 'w, R: CommitRow, S>(&'x mut Stands<'a, 'b, 'w, R, S>);

impl<R, S> Base<R> for Loose<'_, '_, '_, '_, R, S>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    fn stands(&mut self, id: &R::Id) -> Result<bool, R::Id> {
        self.0.loose(id)
    }
}

impl<R, S> Base<R> for StandsFrom<'_, '_, '_, R, S>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    fn stands(&mut self, id: &R::Id) -> Result<bool, R::Id> {
        StandsFrom::stands(self, id)
    }
    fn only_start(&mut self, id: &R::Id) -> bool {
        StandsFrom::only_start(self, id)
    }
}

// one group of a room: the objects its Commits' heads are of, the generation, the call
type GroupOf<R> = (BTreeSet<Obj<<R as crate::Row>::Id, <R as crate::Row>::Key>>, Option<u64>, Option<[u8; 32]>);
// what the reading of one group's ended leaves finds: the Commits kept, and those of them that wait with the ends
type Kept = (BTreeSet<usize>, BTreeMap<usize, BTreeSet<usize>>);

// The Commits of a leaf that has ended (CC 5.1; `models/causal_kernel/MLS_ENDED_LEAF.md` E1 to E10), read over a [`Base`]. The ends are read once;
// `clear` drops what depends on the base. The reference is `mls_ended.Ended`.
struct Ended<'a, 'b, 'w, R: CommitRow, S> {
    c: &'b Concluded<'a, R>,
    law: &'b SeatLaw,
    spec: &'b S,
    who: &'b Parties<'w, R::Key, R::Id>,
    room: &'b Obj<R::Id, R::Key>,
    // the rows that unseat a member from the room, with whom
    unseats: Option<Vec<(usize, BTreeSet<R::Key>)>>,
    // the ends of a device: of its key, and of its vouches for the room
    device: BTreeMap<R::Key, BTreeSet<usize>>,
    ends: BTreeMap<usize, BTreeSet<usize>>,
    // whether a Commit of the line down from this one has an end of its sender's leaf held (depends on the base: a line ends at a start)
    touched: BTreeMap<usize, bool>,
    groups: BTreeMap<GroupOf<R>, Kept>,
}

impl<'a, 'b, 'w, R, S> Ended<'a, 'b, 'w, R, S>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    fn new(
        c: &'b Concluded<'a, R>,
        law: &'b SeatLaw,
        spec: &'b S,
        who: &'b Parties<'w, R::Key, R::Id>,
        room: &'b Obj<R::Id, R::Key>,
    ) -> Self {
        Ended {
            c,
            law,
            spec,
            who,
            room,
            unseats: None,
            device: BTreeMap::new(),
            ends: BTreeMap::new(),
            touched: BTreeMap::new(),
            groups: BTreeMap::new(),
        }
    }

    // forget what was read over one base, before another is read; the ends stay
    fn clear(&mut self) {
        self.touched.clear();
        self.groups.clear();
    }

    // E1: the held ends of the leaf that sent the Commit at `i`: a removal or resignation of the member it spoke for in the Commit's own past, the
    // removal or revocation of its key, the withdrawal of its vouch for the room. A term's lapse and a replaced vouch are none.
    fn ends_of(&mut self, i: usize) -> BTreeSet<usize> {
        if let Some(e) = self.ends.get(&i) {
            return e.clone();
        }
        let (c, room) = (self.c, self.room);
        let d = c.g.row(i).signer();
        let mut out = self.ends_of_device(d);
        if self.unseats.is_none() {
            let seats = Seats::new(c, self.law, self.spec, None);
            let of = |(id, ch): (R::Id, seat::RosterChange<R::Key>)| {
                ch.unseats().then(|| Some((c.g.idx(&id)?, ch.removed())))?
            };
            self.unseats = Some(seat::roster_changes(&seats, room).into_iter().filter_map(of).collect());
        }
        let unseats = self.unseats.as_deref().unwrap_or(&[]);
        if !unseats.is_empty() {
            let member = seat::voice_in_past(c, i, self.law, self.spec, d).unwrap_or_else(|| d.clone());
            out.extend(unseats.iter().filter(|(_, ks)| ks.contains(d) || ks.contains(&member)).map(|e| e.0));
        }
        self.ends.insert(i, out.clone());
        out
    }

    fn ends_of_device(&mut self, d: &R::Key) -> BTreeSet<usize> {
        if let Some(e) = self.device.get(d) {
            return e.clone();
        }
        let (c, room) = (self.c, self.room);
        let mut out: BTreeSet<usize> =
            seat::key_list_ends_of(c, self.law, self.spec, d).into_iter().map(|e| e.0).collect();
        out.extend(seat::key_revocations(c, d));
        for &v in c.cs() {
            let r = c.g.row(v);
            if r.is_leaf_vouch() && r.signer() == d && r.vouch_room().as_ref() == Some(room) {
                out.extend(withdrawals(c, v, self.who));
            }
        }
        self.device.insert(d.clone(), out.clone());
        out
    }

    // E2b: the Commit's own past ends its sender's leaf and holds no return after that end: the leaf is none that a tree read at that past may hold
    fn sender_ended(&mut self, i: usize) -> bool {
        let c = self.c;
        if !self.ends_of(i).iter().any(|&e| c.g.in_past(e, i)) {
            return false;
        }
        // the roster is the whole past's, not the one at the head the Commit names: a leaf that has ended may name an older head
        let r = c.g.row(i);
        let past: Vec<&R> =
            c.g.ancestors(i).iter().filter(|q| c.cs().binary_search(q).is_ok()).map(|q| c.g.row(q)).collect();
        let sub = Concluded::with(c.g.sub(past), None);
        let roster = seat::live_roster(&sub, self.law, self.spec, self.room);
        !live_in(&sub, c, self.law, self.spec, self.who, &roster, self.room, r.asserted_at(), true)
            .contains_key(r.signer())
    }

    // the Commits (held) that the one at `i` names, where its line goes on: none at a start (E9)
    fn below(&self, base: &mut dyn Base<R>, i: usize) -> Vec<usize> {
        let r = self.c.g.row(i);
        if base.only_start(r.id()) {
            return Vec::new();
        }
        r.commit_prev().into_iter().chain(r.commit_further_prev()).filter_map(|n| self.c.g.idx(n)).collect()
    }

    fn touched(&mut self, base: &mut dyn Base<R>, i: usize) -> bool {
        if let Some(&t) = self.touched.get(&i) {
            return t;
        }
        self.touched.insert(i, false);
        let t = !self.ends_of(i).is_empty() || self.below(base, i).into_iter().any(|n| self.touched(base, n));
        self.touched.insert(i, t);
        t
    }

    // E3: the group of a Commit. Of a head that founds a room the object is the row itself
    fn group(&self, i: usize) -> GroupOf<R> {
        let g = &self.c.g;
        let r = g.row(i);
        let of = |h: &R::Id| g.idx(h).map(|x| g.row(x).obj().unwrap_or_else(|| Obj::Row(h.clone())));
        (r.head().iter().filter_map(of).collect(), r.commit_mls().map(|m| m.gen), r.commit_call())
    }

    // E4 to E7 over one group: from every Commit that stands by the other rules, down to the largest set
    fn read(
        &self,
        base: &mut dyn Base<R>,
        of: &GroupOf<R>,
        ended: &mut dyn FnMut(usize) -> (BTreeSet<usize>, bool),
    ) -> Kept {
        let c = self.c;
        let st: Vec<usize> = c
            .cs()
            .iter()
            .copied()
            .filter(|&i| c.g.row(i).is_commit() && self.group(i) == *of && base.stands(c.g.row(i).id()) == Ok(true))
            .collect();
        let below: BTreeMap<usize, Vec<usize>> = st.iter().map(|&i| (i, self.below(base, i))).collect();
        // `st` with what a Commit names before it: the order the lines are walked up in
        let order = up_the_lines(&below);
        // E2b: what names an end of its own sender's leaf, and no return, falls with all that is built on it
        let mut lacks: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();
        for &i in &order {
            let (ends, own) = ended(i);
            if !own && below[&i].iter().all(|n| lacks.contains_key(n)) {
                lacks.insert(i, ends.into_iter().filter(|&e| !c.g.in_past(e, i)).collect());
            }
        }
        let all: BTreeSet<usize> = lacks.values().flatten().copied().collect();
        // E3: what each Commit that is not stale realises
        let realises: BTreeMap<usize, BTreeSet<usize>> = lacks
            .iter()
            .filter(|(_, l)| l.is_empty())
            .map(|(&i, _)| (i, all.iter().copied().filter(|&e| c.g.in_past(e, i)).collect()))
            .collect();
        let done: BTreeSet<usize> = realises.values().flatten().copied().collect();
        let mut keep: BTreeSet<usize> = lacks.keys().copied().collect();
        let mut settled: BTreeSet<usize>;
        loop {
            // the ends realised at or above each Commit by the kept ones, walked down the lines
            let mut above: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();
            for i in order.iter().rev().filter(|i| keep.contains(i)) {
                let mut mine = above.remove(i).unwrap_or_default();
                mine.extend(realises.get(i).into_iter().flatten().copied());
                for n in &below[i] {
                    above.entry(*n).or_default().extend(mine.iter().copied());
                }
                above.insert(*i, mine);
            }
            settled =
                keep.iter().copied().filter(|i| above.get(i).is_some_and(|a| !a.is_disjoint(&lacks[i]))).collect();
            // E5: out where an end it lacks is realised and it is not settled, with what is built on it
            let mut next: BTreeSet<usize> = BTreeSet::new();
            for &i in order.iter().filter(|i| keep.contains(i)) {
                if below[&i].iter().all(|n| next.contains(n)) && (lacks[&i].is_disjoint(&done) || settled.contains(&i))
                {
                    next.insert(i);
                }
            }
            if next == keep {
                break;
            }
            keep = next;
        }
        // E6: what lacks only ends nobody realised waits, and so does what is built on it
        let mut waits: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();
        for &i in order.iter().filter(|i| keep.contains(i)) {
            let mut w = if settled.contains(&i) { BTreeSet::new() } else { lacks[&i].clone() };
            for n in &below[&i] {
                w.extend(waits.get(n).into_iter().flatten().copied());
            }
            if !w.is_empty() {
                waits.insert(i, w);
            }
        }
        (keep, waits)
    }

    // the verdict of a Commit: E8 a row not held first, then the base, then the ends
    fn stands(&mut self, base: &mut dyn Base<R>, id: &R::Id) -> Result<bool, CommitWait<R::Id>> {
        if !base.stands(id).map_err(CommitWait::Row)? {
            return Ok(false);
        }
        let i = self.c.g.idx(id).expect("a standing Commit is held");
        // no end of a sender on its line is held: nothing here says otherwise (E10)
        if !self.touched(base, i) {
            return Ok(true);
        }
        let of = self.group(i);
        if !self.groups.contains_key(&of) {
            let mut facts: BTreeMap<usize, (BTreeSet<usize>, bool)> = BTreeMap::new();
            for &q in self.c.cs() {
                if self.c.g.row(q).is_commit() && self.group(q) == of {
                    facts.insert(q, (self.ends_of(q), self.sender_ended(q)));
                }
            }
            let kept = self.read(base, &of, &mut |q| facts.remove(&q).unwrap_or_default());
            self.groups.insert(of.clone(), kept);
        }
        let (keep, waits) = &self.groups[&of];
        match waits.get(&i) {
            _ if !keep.contains(&i) => Ok(false),
            None => Ok(true),
            Some(w) => Err(CommitWait::Unrealised(w.iter().map(|&e| self.c.g.row(e).id().clone()).collect())),
        }
    }

    // the heads of `commits` over what stands, and the tips of the lines that wait
    fn head(&mut self, base: &mut dyn Base<R>, commits: &BTreeSet<R::Id>) -> GroupHead<R::Id> {
        let mut tips: BTreeMap<R::Id, BTreeSet<R::Id>> = BTreeMap::new();
        let head = head_by(self.c, commits, |id| {
            let only = base.only_start(id);
            match self.stands(base, id) {
                Ok(b) => (Ok(b), only),
                Err(CommitWait::Row(w)) => (Err(w), only),
                Err(CommitWait::Unrealised(e)) => {
                    tips.insert(id.clone(), e);
                    (Ok(false), only)
                }
            }
        });
        // a waiting Commit that a kept one builds on is no tip (what is built on it waits too)
        let named: BTreeSet<usize> =
            tips.keys().filter_map(|id| self.c.g.idx(id)).flat_map(|i| self.below(base, i)).collect();
        tips.retain(|id, _| self.c.g.idx(id).is_some_and(|i| !named.contains(&i)));
        GroupHead { head, waiting: tips }
    }
}

// The keys of `below` in an order that puts what a Commit names before it (names outside the map are left out of the walk)
fn up_the_lines(below: &BTreeMap<usize, Vec<usize>>) -> Vec<usize> {
    let mut seen: BTreeSet<usize> = BTreeSet::new();
    let mut out: Vec<usize> = Vec::with_capacity(below.len());
    for &top in below.keys() {
        let mut todo: Vec<(usize, bool)> = alloc::vec![(top, false)];
        while let Some((i, done)) = todo.pop() {
            if done {
                out.push(i);
            } else if below.contains_key(&i) && seen.insert(i) {
                todo.push((i, true));
                todo.extend(below[&i].iter().map(|&n| (n, false)));
            }
        }
    }
    out
}

// whether Commits stand over the concluded set `c`, memoised: `Err(id)` is a wait on `id`
struct Stands<'a, 'b, 'w, R: CommitRow, S> {
    c: &'b Concluded<'a, R>,
    law: &'b SeatLaw,
    spec: &'b S,
    who: &'b Parties<'w, R::Key, R::Id>,
    room: &'b Obj<R::Id, R::Key>,
    memo: BTreeMap<R::Id, Result<bool, R::Id>>,
    // the same for [`Stands::loose`]
    lmemo: BTreeMap<R::Id, Result<bool, R::Id>>,
}

impl<'a, 'b, 'w, R, S> Stands<'a, 'b, 'w, R, S>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    fn new(
        c: &'b Concluded<'a, R>,
        law: &'b SeatLaw,
        spec: &'b S,
        who: &'b Parties<'w, R::Key, R::Id>,
        room: &'b Obj<R::Id, R::Key>,
    ) -> Self {
        Stands { c, law, spec, who, room, memo: BTreeMap::new(), lmemo: BTreeMap::new() }
    }

    // the index of a row that is held and concluded
    fn held(&self, id: &R::Id) -> Option<usize> {
        self.c.g.idx(id).filter(|i| self.c.cs().binary_search(i).is_ok())
    }

    fn stands(&mut self, id: &R::Id) -> Result<bool, R::Id> {
        if let Some(m) = self.memo.get(id) {
            return m.clone();
        }
        let Some(i) = self.held(id) else { return Err(id.clone()) };
        let r = self.c.g.row(i);
        if !r.is_commit() {
            return Ok(false);
        }
        self.memo.insert(id.clone(), Ok(false)); // a cycle of fields (not of names) fails closed
        let names: Vec<R::Id> = r.commit_prev().into_iter().chain(r.commit_further_prev()).cloned().collect();
        let waits: BTreeSet<&R::Id> =
            r.head().iter().chain(&names).chain(r.commit_cites()).filter(|x| self.held(x).is_none()).collect();
        let out = if let Some(w) = waits.into_iter().next() {
            Err(w.clone())
        } else {
            let subs: Vec<Result<bool, R::Id>> = names.iter().map(|n| self.stands(n)).collect();
            if let Some(w) = subs.iter().filter_map(|x| x.as_ref().err()).min() {
                Err(w.clone())
            } else if !subs.iter().all(|x| matches!(x, Ok(true))) {
                Ok(false)
            } else {
                self.core(id, i, true, false)
            }
        };
        self.memo.insert(id.clone(), out.clone());
        out
    }

    // "decided against", condition 1: whether the Commit stands as a reader that holds the trees of only some Commits reads it. As
    // [`Stands::stands`], except that a Commit that states NO tree is read by every check that needs none (held, a Commit, a head
    // stated and held, the rows it cites held, its `mls` the head version's and well-formed, the Commits it names of its own group
    // and themselves standing in this way); a tree that IS stated is held to `members_for_commit` as before.
    fn loose(&mut self, id: &R::Id) -> Result<bool, R::Id> {
        if let Some(m) = self.lmemo.get(id) {
            return m.clone();
        }
        let Some(i) = self.held(id) else { return Err(id.clone()) };
        let r = self.c.g.row(i);
        if !r.is_commit() {
            return Ok(false);
        }
        self.lmemo.insert(id.clone(), Ok(false)); // a cycle of fields (not of names) fails closed
        let names: Vec<R::Id> = r.commit_prev().into_iter().chain(r.commit_further_prev()).cloned().collect();
        let waits: BTreeSet<&R::Id> =
            r.head().iter().chain(&names).chain(r.commit_cites()).filter(|x| self.held(x).is_none()).collect();
        let out = if let Some(w) = waits.into_iter().next() {
            Err(w.clone())
        } else {
            let subs: Vec<Result<bool, R::Id>> = names.iter().map(|n| self.loose(n)).collect();
            if let Some(w) = subs.iter().filter_map(|x| x.as_ref().err()).min() {
                Err(w.clone())
            } else if !subs.iter().all(|x| matches!(x, Ok(true))) {
                Ok(false)
            } else {
                self.core(id, i, true, true)
            }
        };
        self.lmemo.insert(id.clone(), out.clone());
        out
    }

    // the checks of one Commit read against its own tree, written once ([`commit_stands_alone`], M13): it states a head and
    // a tree, its tree holds no leaf that is not a leaf at its head, its `mls` is its head version's (well-formed), the
    // KeyPackages it cites state its suite. `with_names` adds what it reads of the Commits it names (gen and call).
    fn core(&self, id: &R::Id, i: usize, with_names: bool, loose: bool) -> Result<bool, R::Id> {
        let r = self.c.g.row(i);
        if r.head().is_empty() {
            return Ok(false);
        }
        let out = match r.commit_leaves() {
            // a reader that holds no tree of this Commit (`loose`) reads it by every check that needs none
            None if loose => Ok(true),
            None => return Ok(false),
            Some(tree) => members_for_commit(self.c, self.law, self.spec, self.who, self.room, id)
                .map(|at| tree.iter().all(|k| at.contains(k)))
                .map_err(|w| w.0),
        };
        if out == Ok(true) {
            self.group_and_suite(i, with_names)
        } else {
            out
        }
    }

    // the Commit read against its own tree alone, never its prev or further: `Err(id)` a head or a KeyPackage it cites
    // that is not held
    fn alone(&self, id: &R::Id) -> Result<bool, R::Id> {
        let Some(i) = self.held(id) else { return Err(id.clone()) };
        let r = self.c.g.row(i);
        if !r.is_commit() {
            return Ok(false);
        }
        let waits: BTreeSet<&R::Id> =
            r.head().iter().chain(r.commit_cites()).filter(|x| self.held(x).is_none()).collect();
        if let Some(w) = waits.into_iter().next() {
            return Err(w.clone());
        }
        self.core(id, i, false, false)
    }

    // the Commits the row at `i` (stating `cv`) names are of its own group: the same gen and the same call (absent
    // equals absent)
    fn names_ok(&self, i: usize, cv: Mls) -> bool {
        let g = &self.c.g;
        let r = g.row(i);
        for n in r.commit_prev().into_iter().chain(r.commit_further_prev()) {
            let Some(nr) = g.idx(n).map(|x| g.row(x)) else { return false };
            if nr.commit_mls().map(|m| m.gen) != Some(cv.gen) {
                return false;
            }
            if nr.commit_call() != r.commit_call() {
                return false;
            }
        }
        true
    }

    // The roster version beneath the heads `hs`, where each is a membership row (an admission, a removal, a leaving): such a row states
    // no `mls` and names one head, and a Commit on it takes the group of the version its heads lead down to. Everything
    // else of the Commit is read at the membership row itself. A version that states no `mls` ends the walk: no Commit on it
    // stands. Of several, the one in no other's past.
    fn version_below(&self, hs: &[usize]) -> Option<usize> {
        let g = &self.c.g;
        let below = |mut x: usize| loop {
            let r = g.row(x);
            if r.version_mls().is_some() {
                return Some(x);
            }
            let membership = matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat | SeatKind::Withdraw)
                && r.scope().is_none_or(|s| s.as_ref() != "record");
            match r.head() {
                [one] if membership => x = g.idx(one).filter(|&n| n != x && g.in_past(n, x))?,
                _ => return None,
            }
        };
        let found: Vec<usize> = hs.iter().map(|&x| below(x)).collect::<Option<_>>()?;
        found.iter().copied().find(|&v| !found.iter().any(|&o| o != v && g.in_past(v, o)))
    }

    // M2 (rulings M4, M5', M6): a room's MLS group and suite change, read for the Commit at index `i` that stands on
    // every other count. `Err(id)` is a wait on `id` (two concurrent successors).
    fn group_and_suite(&self, i: usize, with_names: bool) -> Result<bool, R::Id> {
        let g = &self.c.g;
        let r = g.row(i);
        let hs: Vec<usize> = r.head().iter().filter_map(|x| g.idx(x)).collect();
        let stating = hs.iter().copied().find(|&x| g.row(x).version_mls().is_some());
        let Some(h) = stating.or_else(|| self.version_below(&hs)) else { return Ok(false) };
        let Some(mv) = g.row(h).version_mls() else { return Ok(false) };
        let Some(cv) = r.commit_mls() else { return Ok(false) };
        let versions: Vec<(usize, Mls)> =
            self.c.cs().iter().filter_map(|&x| g.row(x).version_mls().map(|m| (x, m))).collect();
        if cv.gen != mv.gen {
            return Ok(false);
        }
        if cv.suite != mv.suite {
            return Ok(false);
        }
        if mv.suite != SUITE_CLASSICAL && mv.suite != SUITE_COMPOSITE {
            return Ok(false);
        }
        for &(_, pv) in versions.iter().filter(|e| g.in_past(e.0, h)) {
            if pv.gen > mv.gen {
                return Ok(false);
            }
            if mv.suite == SUITE_CLASSICAL && pv.suite == SUITE_COMPOSITE {
                return Ok(false);
            }
            if pv.gen == mv.gen && pv.suite != mv.suite {
                return Ok(false);
            }
        }
        if with_names && !self.names_ok(i, cv) {
            return Ok(false);
        }
        for k in r.commit_cites() {
            // (a KeyPackage of another suite, or one stating none; a withdrawal the Commit follows is cited too and states none)
            if g.idx(k).is_some_and(|x| g.row(x).is_key_package() && !kp_suite_is(g.row(x), r)) {
                return Ok(false);
            }
        }
        // two concurrent successors (gen or suite differ, neither in the other's past, one fork point, no version
        // descending from both): a Commit of either gen waits, the least id of the pair; never one picked
        let mut wait: Option<&R::Id> = None;
        for &(a, av) in &versions {
            for &(b, bv) in &versions {
                let (ai, bi) = (g.row(a).id(), g.row(b).id());
                if ai >= bi || av == bv || g.in_past(a, b) || g.in_past(b, a) {
                    continue;
                }
                if !versions.iter().any(|&(p, _)| g.in_past(p, a) && g.in_past(p, b)) {
                    continue;
                }
                if mv != av && mv != bv {
                    continue;
                }
                if versions.iter().any(|&(j, _)| g.in_past(a, j) && g.in_past(b, j)) {
                    continue;
                }
                wait = Some(wait.map_or(ai, |w| w.min(ai)));
            }
        }
        if let Some(w) = wait {
            return Err(w.clone());
        }
        // a successor group ends the Commits of the group it leaves: only those in its past stand
        for &(h2, h2v) in &versions {
            if g.in_past(h, h2) && h2v.gen != mv.gen && !g.in_past(i, h2) {
                return Ok(false);
            }
        }
        Ok(true)
    }
}

/// Whether the Commit `commit` stands (see the module): a call key is derived only from a standing branch. A standing
/// Commit need not be a head. `Err(CommitWait::Unrealised(ends))` where a sender on its line has ended and no standing Commit has realised it (0.17.0; read
/// after every row is held). `Err(CommitWait::Row(x))` (the least missing id) where the Commit, a row it cites (head, prev,
/// further_prev, a KeyPackage) or a Commit it names, through its lineage, is not held; that is per Commit. The
/// reference is `mls_ended.branch_standing` over `mls.branch_standing`.
pub fn branch_standing<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commit: &R::Id,
) -> Result<bool, CommitWait<R::Id>>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    Ended::new(c, law, spec, who, room).stands(&mut Stands::new(c, law, spec, who, room), commit)
}

/// The heads of the Commits `commits` (the group's, as the caller gathered them): the standing Commits that no standing
/// Commit names in `prev` or `further_prev`. [`CommitHead::Empty`] where none stands. Two Commits on one predecessor are
/// both heads ([`CommitHead::Fork`]) until a later Commit names both; no instant, arrival order or digest picks one.
/// A Commit with an unheld name (or not held itself) does not stand and is no candidate: the others are decided without
/// it. [`CommitHead::Waits`] (the least missing id) only where none stands and one waits. Beside the heads, [`GroupHead::waiting`]: the tips of the lines
/// that wait for an end to be realised (0.17.0), which are no heads. The reference is `mls_ended.heads` over `mls.commit_head`.
pub fn commit_head<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commits: &BTreeSet<R::Id>,
) -> GroupHead<R::Id>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    Ended::new(c, law, spec, who, room).head(&mut Stands::new(c, law, spec, who, room), commits)
}

// the heads of `commits`, standing read by `stands` ([`commit_head`], [`commit_head_from`]): the answer, and whether the
// Commit stands ONLY as a start (M13'), which shadows none of the Commits it names
fn head_by<R: CommitRow>(
    c: &Concluded<'_, R>,
    commits: &BTreeSet<R::Id>,
    mut stands: impl FnMut(&R::Id) -> (Result<bool, R::Id>, bool),
) -> CommitHead<R::Id> {
    let mut up: Vec<&R::Id> = Vec::new();
    let mut solo: BTreeSet<&R::Id> = BTreeSet::new();
    let mut waits: BTreeSet<R::Id> = BTreeSet::new();
    for id in commits {
        let (res, only) = stands(id);
        if only {
            solo.insert(id);
        }
        match res {
            Ok(true) => up.push(id),
            Ok(false) => {}
            Err(w) => {
                waits.insert(w);
            }
        }
    }
    if up.is_empty() {
        return match waits.into_iter().next() {
            Some(w) => CommitHead::Waits(w),
            None => CommitHead::Empty,
        };
    }
    let mut shadowed: BTreeSet<&R::Id> = BTreeSet::new();
    for &id in up.iter().filter(|id| !solo.contains(**id)) {
        let r = c.g.row(c.g.idx(id).expect("a standing Commit is held"));
        shadowed.extend(r.commit_prev().into_iter().chain(r.commit_further_prev()));
    }
    let mut heads: BTreeSet<R::Id> = up.into_iter().filter(|i| !shadowed.contains(i)).cloned().collect();
    match heads.len() {
        0 => CommitHead::Empty,
        1 => CommitHead::One(heads.pop_first().expect("one head")),
        _ => CommitHead::Fork(heads),
    }
}

/// The leaves added and removed from the Commit `commit` extends (`refs.prev`; none on the first epoch is the empty
/// group) to `commit`: [`delta`] between the roster heads the two Commits name, each read at the Commit row. A Commit
/// that does not stand has a delta too. `Err(Wait(x))` where `commit` is not a held Commit, or as [`delta`]. The
/// reference is `mls.commit_delta`.
pub fn commit_delta<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commit: &R::Id,
) -> Result<Delta<R::Key>, Wait<R::Id>>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let r = c.g.idx(commit).filter(|i| c.cs().binary_search(i).is_ok()).map(|i| c.g.row(i));
    match r {
        Some(r) if r.is_commit() => {
            delta_by(r.commit_prev(), commit, |h| members_for_commit(c, law, spec, who, room, h))
        }
        _ => Err(Wait(commit.clone())),
    }
}

/// The standing Commits among `commits` that cite the KeyPackage `package` (`refs.also.cites`): it is SPENT where this is
/// not empty (consume-once). Two standing Commits on one KeyPackage (a fork) are both named; none is picked. A Commit
/// that is not held, or waits on a name, does not spend. The reference is `mls.key_package_spent_by`.
pub fn key_package_spent_by<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commits: &BTreeSet<R::Id>,
    package: &R::Id,
) -> BTreeSet<R::Id>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let mut out = BTreeSet::new();
    // M12: a last-resort KeyPackage is never spent: several standing Commits may cite it
    if c.g.idx(package).is_some_and(|x| c.g.row(x).key_package_last_resort()) {
        return out;
    }
    let mut st = Stands::new(c, law, spec, who, room);
    let mut ended = Ended::new(c, law, spec, who, room);
    for id in commits {
        let Some(i) = st.held(id) else { continue };
        let r = c.g.row(i);
        if !r.is_commit() || !r.commit_cites().contains(package) {
            continue;
        }
        if c.g.idx(package).is_some_and(|x| !kp_suite_is(c.g.row(x), r)) {
            continue;
        }
        if ended.stands(&mut st, id) == Ok(true) {
            out.insert(id.clone());
        }
    }
    out
}

/// Whether a store serves the KeyPackage `package` (M12): it is held and a KeyPackage ([`CommitRow::is_key_package`]), and
/// an ordinary one is served while it is not spent ([`key_package_spent_by`] empty); one stating `last_resort` is served
/// only while no other held KeyPackage with the same signer (the device) is unspent among `commits`. A KeyPackage of a device
/// that was removed from its person's list, or whose key is revoked, is not served, whichever it is. The store serves
/// through this and does not decide itself. (A KeyPackage names no room in this crate's reading: the signer is the device.)
/// The reference is `mls.key_package_served`.
pub fn key_package_served<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commits: &[R::Id],
    package: &R::Id,
) -> bool
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let set: BTreeSet<R::Id> = commits.iter().cloned().collect();
    let Some(p) = c.g.idx(package).filter(|x| c.cs().binary_search(x).is_ok()) else { return false };
    let pr = c.g.row(p);
    if !pr.is_key_package() {
        return false;
    }
    // a device that is off its person's list, or whose key is revoked, is added to no group
    if seat::key_evicted_at(c, law, spec, pr.id(), pr.signer()) || key_end::revoked_at(c, pr.signer(), None) {
        return false;
    }
    if !pr.key_package_last_resort() {
        return key_package_spent_by(c, law, spec, who, room, &set, package).is_empty();
    }
    let mut others = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| q != p)
        .map(|q| c.g.row(q))
        .filter(|q| q.is_key_package() && q.signer() == pr.signer());
    let spent = |q: &R| !key_package_spent_by(c, law, spec, who, room, &set, q.id()).is_empty();
    others.all(spent)
}

/// Whether the KeyPackage `package` is spent: [`key_package_spent_by`] names a Commit.
pub fn key_package_spent<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commits: &BTreeSet<R::Id>,
    package: &R::Id,
) -> bool
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    !key_package_spent_by(c, law, spec, who, room, commits, package).is_empty()
}

/// Whether the Welcome `welcome` counts (M6, M13): the Commit it cites stands read against its own tree alone
/// ([`commit_stands_alone`], not its ancestry: a joiner holds no trees before it; its waits propagate, a Commit not held is a
/// wait on it), the Welcome's signer is the Commit's signer, its `sub` ([`WelcomeRow::welcome_joiner`]) is a MEMBER seated at
/// the head the Commit names ([`crate::seat::members_at_row`] of the Commit row), and the Commit spends a KeyPackage of that
/// member, signed under any of the member's live device keys (CC 5.1: the first key or a later one; a key that is not a live
/// device of the member does not serve, and a device is not itself a member). The device-to-member link is read as a vouch's
/// is ([`members_for_commit`], M10): in the KeyPackage row's own causal past ([`crate::seat::author_person_at`]), with an
/// eviction or a revocation of the device in the Commit's causal past ending it. A further device of a seated member takes
/// a leaf with no change of the roster. `Err(Wait(welcome))` where the Welcome is not held; a row that is not a Welcome, or
/// cites no Commit, does not count. Read at read time, not at admission: a Welcome may arrive before its Commit. The
/// reference is `mls.welcome_counts`.
pub fn welcome_counts<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    welcome: &R::Id,
) -> Result<bool, Wait<R::Id>>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    Ok(!welcome_devices(c, law, spec, who, room, welcome)?.is_empty())
}

// the device keys that serve the Welcome `welcome` (CC 5.1; see [`welcome_counts`]): the signers of the KeyPackages the cited
// Commit spends that are live devices of the Welcome's member. Empty where the Welcome does not count.
fn welcome_devices<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    welcome: &R::Id,
) -> Result<Vec<R::Key>, Wait<R::Id>>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let Some(w) = c.g.idx(welcome).filter(|i| c.cs().binary_search(i).is_ok()) else {
        return Err(Wait(welcome.clone()));
    };
    let row = c.g.row(w);
    let Some(cited) = row.welcome_commit().filter(|_| row.is_welcome()) else { return Ok(Vec::new()) };
    // M13: the cited Commit stands read against its own tree alone: a joiner holds no trees before it
    if !Stands::new(c, law, spec, who, room).alone(cited).map_err(Wait)? {
        return Ok(Vec::new());
    }
    let ci = c.g.idx(cited).expect("a standing Commit is held");
    let commit = c.g.row(ci);
    if row.signer() != commit.signer() {
        return Ok(Vec::new());
    }
    if commit.commit_mls().is_some_and(|m| m.suite == SUITE_COMPOSITE) && !commit.commit_names_tree() {
        return Ok(Vec::new());
    }
    let at = seat::members_at_row(c, law, spec, cited, room)?;
    let Some(member) = row.welcome_joiner().filter(|j| at.contains(*j)) else { return Ok(Vec::new()) };
    // the Commit's causal past, as [`members_for_commit`] reads it: where an end of a device key counts
    let past: Vec<&R> =
        c.g.ancestors(ci).iter().filter(|q| c.cs().binary_search(q).is_ok()).map(|q| c.g.row(q)).collect();
    let sub = Concluded::with(c.g.sub(past.iter().copied()), None);
    let t = commit.asserted_at();
    let mut out: Vec<R::Key> = Vec::new();
    for k in commit.commit_cites() {
        let Some(x) = c.g.idx(k) else { continue };
        let kp = c.g.row(x);
        let d = kp.signer();
        if !kp.is_key_package() || out.contains(d) {
            continue;
        }
        // M10: the member-to-device link is read in the KeyPackage's own past (the device's self-roster add is never in
        // the Commit's past); an eviction or a revocation of the device in the Commit's own past ends it
        if seat::author_person_at(c, x, law, spec, d).as_ref() != Some(member)
            || seat::key_evicted_for(&sub, c, law, spec, kp.id(), d)
            || key_end::revoked_at(&sub, d, t)
        {
            continue;
        }
        out.push(d.clone());
    }
    Ok(out)
}

/// Whether the Commit `commit` stands read against its own tree alone, with NO ancestry: it never reads `prev` or
/// `further_prev` (M13). It is held and a Commit, states its `mls` and a tree, its `mls` equals its head version's and that
/// version is well-formed, its tree is a subset of [`members_for_commit`] (the removals in its head's past, the vouch ends
/// in its own past, the vouches in force), and the KeyPackages it cites state its suite. `Err(Wait(x))` where its head or a
/// KeyPackage it cites is not held, or the Commit itself. The full reading, [`branch_standing`], is every Commit it names
/// standing AND this one; the checks are written once. The reference is `mls.commit_stands_alone`.
pub fn commit_stands_alone<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    commit: &R::Id,
) -> Result<bool, Wait<R::Id>>
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    Stands::new(c, law, spec, who, room).alone(commit).map_err(Wait)
}

// whether Commits stand FOR a reader whose Welcomes start it (M13), memoised. A Commit stands for the reader where it stands
// by the full reading, OR it is a start, OR it stands alone and every Commit it names stands for the reader: the recursion
// stops at a start. With no start the answer is the full reading's and nothing more is read.
// The Commits held and concluded, and those of them that stand with the ends of the senders' leaves read (CC 5.1): a Commit that waits or is out answers no ask.
fn standing_commits<'a, 'b, 'w, R, S>(
    c: &Concluded<'a, R>,
    base: &mut Stands<'a, 'b, 'w, R, S>,
    ended: &mut Ended<'a, 'b, 'w, R, S>,
) -> (Vec<usize>, BTreeSet<usize>)
where
    R: CommitRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let commits: Vec<usize> = c.cs().iter().copied().filter(|&q| c.g.row(q).is_commit()).collect();
    let standing: BTreeSet<usize> =
        commits.iter().copied().filter(|&q| ended.stands(base, c.g.row(q).id()) == Ok(true)).collect();
    (commits, standing)
}

// whether the Commit at `e` cites a KeyPackage row signed by a key of `me`
fn cites_a_package_of<R: CommitRow>(c: &Concluded<'_, R>, me: &[R::Key], e: usize) -> bool {
    c.g.row(e).is_commit()
        && c.g
            .row(e)
            .commit_cites()
            .iter()
            .any(|k| c.g.idx(k).is_some_and(|x| c.g.row(x).is_key_package() && me.contains(c.g.row(x).signer())))
}

// whether the row at `q` is an ask of the reader `me` (A reader's start, "Asked"): its acceptance of a seat in the room, placed as a row, or its `withdraws` of its own
// vouch for the room (no liveness is read: a vouch whose term has ended is asked as any other is). The reference is `mls._asks`.
fn is_ask<R: CommitRow>(c: &Concluded<'_, R>, me: &[R::Key], room: &Obj<R::Id, R::Key>, q: usize) -> bool {
    let signed = |r: &R| me.contains(r.signer());
    let r = c.g.row(q);
    (r.is_acceptance() && signed(r))
        || (signed(r)
            && r.vouch_withdraws().and_then(|t| c.g.idx(t)).is_some_and(|ti| {
                let v = c.g.row(ti);
                v.is_leaf_vouch() && v.vouch_room().as_ref() == Some(room) && signed(v)
            }))
}

// whether the ask at `a` is answered (A reader's start, "Asked"): (b1) a Commit that cites a KeyPackage row of the reader has it in its past, that Commit one that stands
// for the reader by the reading that uses no start (`standing`) or, where a Commit `within` is cited, one in its past, that Commit excluded; (b3) a Commit, Welcome or
// KeyPackage row the reader signed has it in its causal past. `within` none: an ask read beside no cited Commit, as a device reads its own. The reference is
// `mls._ask_answered`.
fn ask_answered<R: WelcomeRow>(
    c: &Concluded<'_, R>,
    me: &[R::Key],
    a: usize,
    commits: &[usize],
    standing: &BTreeSet<usize>,
    within: Option<usize>,
) -> bool {
    let b1 = commits.iter().any(|&e| {
        Some(e) != within
            && cites_a_package_of(c, me, e)
            && c.g.in_past(a, e)
            && (within.is_some_and(|ci| c.g.in_past(e, ci)) || standing.contains(&e))
    });
    let b3 = c.cs().iter().copied().filter(|&y| me.contains(c.g.row(y).signer())).any(|y| {
        let r = c.g.row(y);
        (r.is_commit() || r.is_welcome() || r.is_key_package()) && c.g.in_past(a, y)
    });
    b1 || b3
}

// what each row of the reader ACKNOWLEDGES: a row acknowledges a Commit only where it names it, and only an MLS row does. A KeyPackage (a join row, an ask) the Commits it
// names; a Welcome the Commit it cites; a Commit its prev and further_prev, and where the reader signed it every Commit on its prev line (not through further_prev). Nothing is
// followed further, and no other row acknowledges anything: not a message, a resignation, a grant or a roster row. The Commits SOME row of the reader acknowledges: one set,
// the union over its rows (the arms ask only "does any row of the reader acknowledge it"; a row of the reader that is C itself is its signer's, and the caller leaves that out).
// A walk down prev stops at a Commit whose line was already walked, so it is linear. The reference is `mls._ArmsCtx.direct`.
fn acknowledged_by<R: WelcomeRow>(c: &Concluded<'_, R>, me: &[R::Key]) -> BTreeSet<usize> {
    let own = |e: usize| me.contains(c.g.row(e).signer());
    let held_c = |id: &R::Id| c.g.idx(id).filter(|i| c.cs().binary_search(i).is_ok() && c.g.row(*i).is_commit());
    let mut acked_set: BTreeSet<usize> = BTreeSet::new();
    let mut walked: BTreeSet<usize> = BTreeSet::new();
    for y in c.cs().iter().copied().filter(|&q| own(q)) {
        let r = c.g.row(y);
        if r.is_commit() {
            acked_set.extend(r.commit_prev().into_iter().chain(r.commit_further_prev()).filter_map(held_c));
            if own(y) {
                let mut at = r.commit_prev().and_then(held_c);
                while let Some(i) = at.filter(|i| walked.insert(*i)) {
                    acked_set.insert(i);
                    at = c.g.row(i).commit_prev().and_then(held_c);
                }
            }
        } else if r.is_welcome() {
            acked_set.extend(r.welcome_commit().and_then(held_c));
        } else if r.is_key_package() {
            acked_set.extend(r.names().iter().filter_map(held_c));
        }
    }
    acked_set
}

struct StandsFrom<'a, 'b, 'w, R: CommitRow, S> {
    base: Stands<'a, 'b, 'w, R, S>,
    starts: BTreeSet<R::Id>,
    memo: BTreeMap<R::Id, Result<bool, R::Id>>,
}

impl<'a, 'b, 'w, R, S> StandsFrom<'a, 'b, 'w, R, S>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    fn new(
        c: &'b Concluded<'a, R>,
        law: &'b SeatLaw,
        spec: &'b S,
        who: &'b Parties<'w, R::Key, R::Id>,
        room: &'b Obj<R::Id, R::Key>,
        me: &[R::Key],
    ) -> Self {
        // the starts, found once per call: one pass over the held rows for the Welcomes of a key of `me`, then each such
        // Welcome is read by [`welcome_devices`]; a wait makes no start
        let mut starts = BTreeSet::new();
        let mut base = Stands::new(c, law, spec, who, room);
        for &w in c.cs() {
            let row = c.g.row(w);
            // CC 5.1: the reader is a DEVICE. A Welcome is a candidate where its Commit spends a KeyPackage signed by a key of
            // `me`; it makes a start where that key is among the devices that serve it ([`welcome_devices`]), so a Welcome
            // for a sibling device of the same member (the same `sub`) gives no start
            let spends_mine = |ci: &R::Id| {
                c.g.idx(ci).is_some_and(|x| {
                    c.g.row(x).commit_cites().iter().any(|k| {
                        c.g.idx(k).is_some_and(|y| c.g.row(y).is_key_package() && me.contains(c.g.row(y).signer()))
                    })
                })
            };
            if row.is_welcome() && row.welcome_commit().is_some_and(spends_mine) {
                if let (Some(cited), Ok(devs)) =
                    (row.welcome_commit(), welcome_devices(c, law, spec, who, room, row.id()))
                {
                    if devs.iter().any(|d| me.contains(d)) {
                        starts.insert(cited.clone());
                    }
                }
            }
        }
        // M13' ("a member is not a joiner", CC ruling pending, 2026-12-05): a counting Welcome for a key of `me`, citing the
        // Commit C, makes a start where (a) OR (b) OR (c). (a) Joiner, BOTH: the reader has signed no held Commit of C's
        // group (the cited Commit's `mls.gen` and `call`, absent equals absent), and has signed no MLS row that acknowledges (names, 0.12.2) a Commit
        // of that group that CITES a key_package row signed by a key of `me`. (b) Asked: C's
        // past holds a row signed by `me` that is its acceptance (placed as a row) or its `withdraws` of its own leaf vouch
        // for this room (no liveness is read), AND (b1) no Commit that cites a KeyPackage of `me` has the ask in its past,
        // among those that stand for the reader by the full reading or are in C's past (C excluded), and (b3) no held row
        // signed by `me` that is an MLS row (a Commit, a Welcome or a KeyPackage; 0.12.2) has the ask in its past. (c) Acknowledged: some MLS row
        // signed by `me` other than C acknowledges C, that is names it (C itself not signed by `me`). Found once per call, and only where a Welcome counts.
        let cands = starts.clone();
        if !starts.is_empty() {
            let c = base.c;
            // "stands" is asked here with the ends of the senders' leaves read (CC 5.1): a Commit that waits or is out answers no ask
            let mut ended = Ended::new(c, law, spec, who, room);
            let group = |r: &R| (r.commit_mls().map(|m| m.gen), r.commit_call());
            let (commits, standing) = standing_commits(c, &mut base, &mut ended);
            let own = |e: usize| me.contains(c.g.row(e).signer());
            let cites_mine = |e: usize| cites_a_package_of(c, me, e);
            let asked = |ci: usize| {
                c.cs()
                    .iter()
                    .copied()
                    .filter(|&a| a != ci && c.g.in_past(a, ci) && is_ask(c, me, room, a))
                    .any(|a| !ask_answered(c, me, a, &commits, &standing, Some(ci)))
            };
            let acked_set = acknowledged_by(c, me);
            starts.retain(|s| {
                let Some(ci) = c.g.idx(s) else { return false };
                let grp = group(c.g.row(ci));
                let founded = commits.iter().any(|&e| group(c.g.row(e)) == grp && own(e));
                let acked = commits
                    .iter()
                    .any(|&z| group(c.g.row(z)) == grp && cites_mine(z) && (own(z) || acked_set.contains(&z)));
                let acknowledged = !own(ci) && acked_set.contains(&ci);
                (!founded && !acked) || acknowledged || asked(ci)
            });
            // the fourth case, "decided against": read over the starts of the three cases above only, never over a start it gives
            let given = decided_against(&mut base, &mut ended, &commits, me, &starts, &cands);
            starts.extend(given);
        }
        StandsFrom { base, starts, memo: BTreeMap::new() }
    }

    // whether the Commit stands for the reader ONLY because it is a start (the full reading does not give true)
    fn only_start(&mut self, id: &R::Id) -> bool {
        self.starts.contains(id) && self.base.stands(id) != Ok(true)
    }

    fn stands(&mut self, id: &R::Id) -> Result<bool, R::Id> {
        let free = false;
        if self.starts.is_empty() && !free {
            return self.base.stands(id);
        }
        if let Some(m) = self.memo.get(id) {
            return m.clone();
        }
        let full = self.base.stands(id);
        if full == Ok(true) {
            return full;
        }
        let alone = self.base.alone(id);
        let is_start = self.starts.contains(id) || (free && alone == Ok(true));
        if is_start {
            return Ok(true);
        }
        if alone != Ok(true) {
            return full;
        }
        let i = self.base.held(id).expect("a Commit that stands alone is held");
        self.memo.insert(id.clone(), Ok(false)); // a cycle fails closed
        let c = self.base.c;
        let r = c.g.row(i);
        let names: Vec<R::Id> = r.commit_prev().into_iter().chain(r.commit_further_prev()).cloned().collect();
        let subs: Vec<Result<bool, R::Id>> = names.iter().map(|n| self.stands(n)).collect();
        let out = if let Some(w) = subs.iter().filter_map(|x| x.as_ref().err()).min() {
            Err(w.clone())
        } else {
            Ok(subs.iter().all(|x| matches!(x, Ok(true))) && r.commit_mls().is_some_and(|cv| self.base.names_ok(i, cv)))
        };
        self.memo.insert(id.clone(), out.clone());
        out
    }
}

// The chain of a Commit is itself and the Commits in its past by `refs.prev` and `refs.further_prev` alone (a name not held ends that
// path; not the causal past: a KeyPackage row a Commit cites is no link). The questions asked of it are "is this target in the chain of that
// Commit": there are few targets (the reader's starts, the deciding Commits, Y), so the answer is turned round and kept for each TARGET: the set
// of Commits that have it in their chain, found in one walk down a child map built once. No chain is kept for a Commit: a line of n Commits
// holds n entries for a target, not n*n/2.
struct Desc<'a, 'b, R: CommitRow> {
    c: &'b Concluded<'a, R>,
    children: Option<BTreeMap<usize, Vec<usize>>>,
    memo: BTreeMap<usize, BTreeSet<usize>>,
}

impl<'a, 'b, R: WelcomeRow> Desc<'a, 'b, R> {
    fn new(c: &'b Concluded<'a, R>) -> Self {
        Desc { c, children: None, memo: BTreeMap::new() }
    }

    // the Commits that have `target` in their chain, the target itself included
    fn of(&mut self, target: usize) -> &BTreeSet<usize> {
        if !self.memo.contains_key(&target) {
            let c = self.c;
            let children = self.children.get_or_insert_with(|| {
                let mut m: BTreeMap<usize, Vec<usize>> = BTreeMap::new();
                for &q in c.cs() {
                    let r = c.g.row(q);
                    if !r.is_commit() {
                        continue;
                    }
                    for n in r.commit_prev().into_iter().chain(r.commit_further_prev()) {
                        if let Some(j) =
                            c.g.idx(n).filter(|j| c.cs().binary_search(j).is_ok() && c.g.row(*j).is_commit())
                        {
                            m.entry(j).or_default().push(q);
                        }
                    }
                }
                m
            });
            let mut out = BTreeSet::new();
            if c.cs().binary_search(&target).is_ok() && c.g.row(target).is_commit() {
                let mut todo = alloc::vec![target];
                while let Some(x) = todo.pop() {
                    if out.insert(x) {
                        todo.extend(children.get(&x).into_iter().flatten().copied());
                    }
                }
            }
            self.memo.insert(target, out);
        }
        &self.memo[&target]
    }

    // whether the row `y` REACHES the Commit `x` by MLS rows naming each other: a Commit its chain (itself included), a Welcome the chain of the
    // Commit it cites, a KeyPackage (a join row, an ask) the chains of the Commits it names. Never through any other row: not a message, a
    // resignation, a grant or a roster row
    fn reaches(&mut self, y: usize, x: usize) -> bool {
        let c = self.c;
        let r = c.g.row(y);
        if r.is_commit() {
            self.of(x).contains(&y)
        } else if r.is_welcome() {
            r.welcome_commit().and_then(|k| c.g.idx(k)).is_some_and(|k| self.of(x).contains(&k))
        } else if r.is_key_package() {
            r.names().iter().filter_map(|k| c.g.idx(k)).any(|k| self.of(x).contains(&k))
        } else {
            false
        }
    }
}

// "Decided against" (the fourth case of a reader's start, for a call's group and a room's; models/causal_kernel/DECIDED_AGAINST.md).
// `base` are the reader's starts by the three cases, `cands` the Commits cited by a counting Welcome for it (base among them). A
// candidate Y not in `base` is a start where EVERY current start s of the reader in Y's group is decided against: some Commit X with
// (1) X and its chain standing by every check that needs no tree ([`Stands::loose`]), (2) a further_prev F that is s or has s in its
// chain, (3) a prev P that is not s and has no s in its chain, (4) Y is X or has X in its chain, (5) every roster head X names is a
// head Y names or is in the causal past of one, (6) Y is not X and Y cites a KeyPackage signed by a key of the reader that has X in
// its causal past (the reader's ask), (7) where the roster at the newest heads the reader holds seats a person other than the reader's and X's
// signer's, a row held and concluded with X in its causal past, signed by a person seated at the head it names, is signed by such a
// person or by another device of the reader's own person; where it seats nobody else, or X's signer is the reader's own person,
// nothing more is asked (a person by the rows where they show whose key it is, else the key). The roster is the newest the reader holds, not
// a head somebody named: X's signer chooses the head X names and may sign an F of its own. The current starts are those no other start of the reader (same group) has in its chain. A start given here is read by nothing here. No Commit naming a
// further_prev: one scan and nothing more. The reference is `mls.decided_against_arm`.
fn decided_against<R, S>(
    st: &mut Stands<'_, '_, '_, R, S>,
    ended: &mut Ended<'_, '_, '_, R, S>,
    commits: &[usize],
    me: &[R::Key],
    base: &BTreeSet<R::Id>,
    cands: &BTreeSet<R::Id>,
) -> Vec<R::Id>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let c = st.c;
    // the Commits that could decide against something: naming a prev and a further_prev
    let deciders: Vec<usize> = commits
        .iter()
        .copied()
        .filter(|q| {
            let r = c.g.row(*q);
            r.commit_prev().is_some() && !r.commit_further_prev().is_empty()
        })
        .collect();
    let mut out = Vec::new();
    if deciders.is_empty() {
        return out;
    }
    let group = |i: usize| {
        let r = c.g.row(i);
        (r.commit_mls().map(|m| m.gen), r.commit_call())
    };
    let mut ch = Desc::new(c);
    let held = |id: &R::Id| c.g.idx(id).filter(|i| c.cs().binary_search(i).is_ok());
    let base_ix: Vec<usize> = base.iter().filter_map(&held).collect();
    // the deciders that stand as the reader reads them, found once
    // ... with the ends read over that same reading: a Commit that waits, or is out, decides against nothing
    ended.clear();
    let loose: Vec<usize> =
        deciders.iter().copied().filter(|&x| ended.stands(&mut Loose(&mut *st), c.g.row(x).id()) == Ok(true)).collect();
    // a row's person: where the rows show whose key it is, else the key
    let person = |i: usize| {
        let r = c.g.row(i);
        seat::author_person_at(c, i, st.law, st.spec, r.signer()).unwrap_or_else(|| r.signer().clone())
    };
    // who is excluded as the reader or X's signer: the person
    let excl = |i: usize| person(i);
    // an agent is no person: it is in no O, endorses nothing, and where it signs X nothing is waived
    // (an agent in THIS room: an `agent` seat here, or a seat here that a row with the key's `agent` word in its past gave,
    // `seat::agent_places`; `KEY_KIND.md` 5a. A word of a key that is only held changes nothing in the room)
    let agents = seat::agent_places(c, st.law, st.spec, Some(st.room));
    let mut newest: Option<BTreeSet<R::Key>> = None;
    let mut owners: BTreeMap<R::Key, Option<R::Key>> = BTreeMap::new();
    // the persons of a key, read at the newest rows it signed (those no other row of that key has in its past): one reading for a key however
    // many rows it signed, not one for each row (a reader that signed a fifth of 2,000 Commits would cost 400 readings of the persons)
    let key_persons_memo: core::cell::RefCell<BTreeMap<R::Key, BTreeSet<R::Key>>> =
        core::cell::RefCell::new(BTreeMap::new());
    let key_persons = |k: &R::Key| -> BTreeSet<R::Key> {
        if let Some(v) = key_persons_memo.borrow().get(k) {
            return v.clone();
        }
        let mut tips: Vec<usize> = Vec::new();
        for r in c.cs().iter().copied().filter(|&q| c.g.row(q).signer() == k) {
            if tips.iter().any(|&t| c.g.in_past(r, t)) {
                continue;
            }
            tips.retain(|&t| !c.g.in_past(t, r));
            tips.push(r);
        }
        let read: BTreeSet<R::Key> = tips.iter().map(|&t| person(t)).collect();
        // a newest row that shows no person (the key reads as itself) says nothing of whose key it is: it is left out where another shows one
        let mut ps: BTreeSet<R::Key> = read.iter().filter(|q| *q != k).cloned().collect();
        if ps.is_empty() {
            ps = read;
        }
        if ps.is_empty() {
            ps.insert(k.clone());
        }
        key_persons_memo.borrow_mut().insert(k.clone(), ps.clone());
        ps
    };
    let mine_p: BTreeSet<R::Key> = me.iter().flat_map(&key_persons).collect();
    // the seat-lane and key rows (a seat, an acceptance, a withdrawal, an unseat, a key's revocation, rotation or landing): what a roster is read from
    // besides its heads
    let seat_rows: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| {
            let r = c.g.row(q);
            r.seat_kind() != seat::SeatKind::Other
                || r.key_revocation().is_some()
                || r.rotates().is_some()
                || r.landing().is_some()
        })
        .collect();
    // the roster a row names, read once for each list of heads it names and seat rows in its past
    let seat_memo: core::cell::RefCell<BTreeMap<(Vec<R::Id>, Vec<usize>), Option<BTreeSet<R::Key>>>> =
        core::cell::RefCell::new(BTreeMap::new());
    for y in cands.iter().filter(|y| !base.contains(*y)) {
        let Some(yi) = held(y) else { continue };
        let grp = group(yi);
        let t: Vec<usize> = base_ix.iter().copied().filter(|&s| group(s) == grp).collect();
        let cur: Vec<usize> =
            t.iter().copied().filter(|&s| !t.iter().any(|&u| u != s && ch.of(s).contains(&u))).collect();
        let yrow = c.g.row(yi);
        let yheads: Vec<usize> = yrow.head().iter().filter_map(|h| c.g.idx(h)).collect();
        // the KeyPackages of the reader Y spends
        let asks: Vec<usize> = yrow
            .commit_cites()
            .iter()
            .filter_map(|k| c.g.idx(k))
            .filter(|&k| c.g.row(k).is_key_package() && me.contains(c.g.row(k).signer()))
            .collect();
        let xs: Vec<usize> = loose
            .iter()
            .copied()
            .filter(|&x| x != yi && ch.of(x).contains(&yi))
            .filter(|&x| {
                c.g.row(x)
                    .head()
                    .iter()
                    .all(|h| c.g.idx(h).is_some_and(|hi| yheads.iter().any(|&g| g == hi || c.g.in_past(hi, g))))
            })
            .collect();
        let xs: Vec<usize> = xs.into_iter().filter(|&x| asks.iter().any(|&k| ch.reaches(k, x))).collect();
        // 7: where the roster at the newest heads the reader holds seats a person other than the reader's and
        // X's signer's, a row with X in its past, signed by a person seated at the head it names, is signed by such a person or by
        // another device of the reader's own person; where it seats nobody else, or X's signer is the reader's person, nothing more
        let mut xs7: Vec<usize> = Vec::new();
        for x in xs {
            let xp = excl(x);
            let x_agent = agents.contains(&xp) && !mine_p.contains(&xp);
            // where an agent signs X its owner goes with it: not in O and no second voice; where no one owner is shown (none, or two) no person can
            // be told apart from the owner and only another device of the reader's own person is a second voice. The one owner reading
            let x_owner: Option<R::Key> = if x_agent {
                owners.entry(xp.clone()).or_insert_with(|| seat::live_owner(c, st.law, st.spec, &xp)).clone()
            } else {
                None
            };
            let no_voice = x_agent && x_owner.is_none();
            let ok = if mine_p.contains(&xp) {
                true
            } else {
                // the persons seated at the newest roster heads among the Commits held, not at a head somebody named for X, F or Y
                let mut others: BTreeSet<R::Key> = newest
                    .get_or_insert_with(|| {
                        let held_ix = |id: &R::Id| c.g.idx(id).filter(|i| c.cs().binary_search(i).is_ok());
                        let named: BTreeSet<usize> =
                            commits.iter().flat_map(|&q| c.g.row(q).head().iter().filter_map(&held_ix)).collect();
                        let mut roster = BTreeSet::new();
                        for &h in named.iter().filter(|&&h| !named.iter().any(|&g| g != h && c.g.in_past(h, g))) {
                            let naming = commits
                                .iter()
                                .copied()
                                .filter(|&q| c.g.row(q).head().iter().any(|x| held_ix(x) == Some(h)))
                                .min_by(|&p, &q| c.g.row(p).id().cmp(c.g.row(q).id()));
                            if let Some(q) = naming {
                                if let Ok(at) = seat::members_at_row(c, st.law, st.spec, c.g.row(q).id(), st.room) {
                                    roster.extend(at);
                                }
                            }
                        }
                        roster
                    })
                    .clone();
                // who is seated at the newest heads, before anyone is taken out
                let seated_newest = others.clone();
                others
                    .retain(|k| !mine_p.contains(k) && *k != xp && !agents.contains(k) && Some(k) != x_owner.as_ref());
                if no_voice {
                    others.clear();
                }
                (others.is_empty() && !x_agent)
                    || c.cs()
                        .iter()
                        .copied()
                        // a Commit names the head it is signed at; a KeyPackage or a Welcome names none on the wire
                        .filter(|&r| {
                            let row = c.g.row(r);
                            r != x
                                && (!row.head().is_empty() || row.is_key_package() || row.is_welcome())
                                && ch.reaches(r, x)
                        })
                        .any(|r| {
                            let ps = key_persons(c.g.row(r).signer());
                            // a key that shows two persons at its newest rows (or X's signer's at one) is no voice at all
                            if ps.len() != 1 {
                                return false;
                            }
                            let sibling = ps.iter().any(|q| mine_p.contains(q)) && !me.contains(c.g.row(r).signer());
                            let ok: Vec<&R::Key> = ps
                                .iter()
                                .filter(|q| {
                                    **q != xp && (!mine_p.contains(*q) || sibling) && (others.contains(*q) || sibling)
                                })
                                .collect();
                            if ok.is_empty() {
                                return false;
                            }
                            // no head to be seated at: its signer is a person of O, or the reader's own other device while that person is seated at the newest heads
                            if c.g.row(r).head().is_empty() {
                                // read at the newest heads in every case: another device of the reader's own person counts only while that person is seated there
                                return !sibling || ps.iter().any(|q| seated_newest.contains(q));
                            }
                            // the roster a row names is read from its heads AND the seat-lane and key rows in its past (a member's own leaving
                            // binds by causal past): read once for each of those, never by the heads alone
                            let heads: Vec<R::Id> = c.g.row(r).head().to_vec();
                            let past_seats: Vec<usize> =
                                seat_rows.iter().copied().filter(|&q| c.g.in_past(q, r)).collect();
                            let at = seat_memo
                                .borrow_mut()
                                .entry((heads, past_seats))
                                .or_insert_with(|| {
                                    seat::members_at_row(c, st.law, st.spec, c.g.row(r).id(), st.room).ok()
                                })
                                .clone();
                            at.is_some_and(|at| ok.iter().any(|q| at.contains(*q)))
                        })
            };
            if ok {
                xs7.push(x);
            }
        }
        let xs = xs7;
        if cur.is_empty() {
            continue;
        }
        let decided = |s: usize, ch: &mut Desc<'_, '_, R>| {
            xs.iter().any(|&x| {
                let r = c.g.row(x);
                let two = r.commit_further_prev().iter().any(|f| c.g.idx(f).is_some_and(|fi| ch.of(s).contains(&fi)));
                let three = r.commit_prev().and_then(|p| c.g.idx(p)).is_some_and(|pi| !ch.of(s).contains(&pi));
                two && three
            })
        };
        if cur.iter().all(|&s| decided(s, &mut ch)) {
            out.push(y.clone());
        }
    }
    out
}

/// The starts of the reader holding the device keys `me` (M13'): the Commits cited by a held Welcome that counts
/// ([`welcome_counts`]), whose Commit spends a KeyPackage signed by a key of `me` that serves the Welcome's member (CC 5.1:
/// the reader is a device, so a Welcome for a sibling device of the same member gives no start), and for which (a), (b) or
/// (c) holds (see [`branch_standing_from`]), or (0.12.2, "decided against") where every current start of the reader is decided
/// against by a Commit that stands, in the chain of the cited Commit: `models/causal_kernel/DECIDED_AGAINST.md`. That case reads the
/// starts of the first three only. The first three read a row as acknowledging a Commit only where it names it (0.12.2): more Welcomes
/// make a start, and a message or a resignation no longer makes one it never held. Cost as there. The reference
/// is `mls.welcome_starts`.
pub fn welcome_starts<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    me: &[R::Key],
) -> BTreeSet<R::Id>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    StandsFrom::new(c, law, spec, who, room, me).starts
}

/// [`branch_standing`] for a reader holding the device keys `me` (a SET: a node re-added under a new device key holds
/// Welcomes to two of its keys, and the starts are the union over all of them), M13. The starts are derived: the Commits cited
/// by a held Welcome whose Commit spends a KeyPackage signed by a key of `me` that serves the Welcome's member (CC 5.1; [`welcome_counts`] is true; a wait makes no start); there may
/// be several. A Commit stands for the reader where it stands by the full reading, OR it is a start, OR it stands alone
/// ([`commit_stands_alone`]) and every Commit it names stands for the reader by this same rule, so recursion stops at a
/// start. **M13' ("a member is not a joiner", CC ruling pending, 2026-12-05):** a counting Welcome for a key of `me`, citing
/// the Commit C, makes a start where (a) OR (b) OR (c). (a) Joiner, both: the reader has signed no held Commit of C's group
/// (the cited Commit's `mls.gen` and `call`, absent equals absent; this covers the founder), and has signed no held row whose
/// acknowledges (names, 0.12.2) a Commit of that group that cites a key_package row signed by a key of `me` (it has never
/// acknowledged a seat in the group). (b) Asked: C's past holds a row signed by `me` that is its acceptance of the seat at C's
/// roster head ([`CommitRow::is_acceptance`], placed as a row) or its `withdraws` of its own mls:leaf_vouch for this room (no
/// liveness is read); AND (b1) no Commit that cites a KeyPackage row signed by `me` has the ask in its own past, among the
/// Commits that stand for the reader by the full reading or are in C's past (C excluded); and (b3) no held row signed by `me`
/// (an MLS row, standing or not) has the ask in its past. (c) Acknowledged: some MLS row signed by a key of `me`, other than
/// C, names C (a Commit the reader signed names every Commit on its prev line; C itself not signed by `me`). Otherwise the reader reads by the full reading. **Cost:** one pass over the held rows for
/// the candidate Welcomes, once per call (the full standing of the held Commits only where a Welcome counts); where none is
/// a Welcome of a key of `me`, exactly [`branch_standing`]. The reference is `mls.branch_standing_from`.
pub fn branch_standing_from<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    me: &[R::Key],
    commit: &R::Id,
) -> Result<bool, CommitWait<R::Id>>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    Ended::new(c, law, spec, who, room).stands(&mut StandsFrom::new(c, law, spec, who, room, me), commit)
}

/// [`commit_head`] with standing for the reader holding `me` ([`branch_standing_from`]; M13). A Commit that stands for the
/// reader ONLY because it is a start shadows none of the Commits it names (M13'); one that stands by the recursion shadows as
/// before. **Cost** as
/// [`branch_standing_from`]: the starts are found once per call. The reference is `mls.commit_head_from`.
pub fn commit_head_from<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    me: &[R::Key],
    commits: &BTreeSet<R::Id>,
) -> GroupHead<R::Id>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    Ended::new(c, law, spec, who, room).head(&mut StandsFrom::new(c, law, spec, who, room, me), commits)
}

/// [`commit_delta`] for the reader holding `me` (M13). A Commit that is a start whose `prev` is not held has no earlier
/// group to read: its delta is from its own tree, its stated leaves added and none removed. Any other Commit: as
/// [`commit_delta`]. **Cost** as [`branch_standing_from`]. The reference is `mls.commit_delta_from`.
pub fn commit_delta_from<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    me: &[R::Key],
    commit: &R::Id,
) -> Result<Delta<R::Key>, Wait<R::Id>>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let held = c.g.idx(commit).filter(|i| c.cs().binary_search(i).is_ok()).map(|i| c.g.row(i));
    if let Some(r) = held.filter(|r| r.is_commit()) {
        let prev_unheld =
            r.commit_prev().is_some_and(|p| c.g.idx(p).filter(|i| c.cs().binary_search(i).is_ok()).is_none());
        if prev_unheld && StandsFrom::new(c, law, spec, who, room, me).starts.contains(commit) {
            return Ok(Delta {
                adds: r.commit_leaves().unwrap_or(&[]).iter().cloned().collect(),
                removes: BTreeSet::new(),
            });
        }
    }
    commit_delta(c, law, spec, who, room, commit)
}

// ---- the Welcome and Commit door (EDGE_PATH.md row G2; CC 5.1; `models/causal_kernel/MLS_DOOR.md`) ---------------------------------------------------------------------
// Four questions a host asks at the door of a group, each asked of the readings above and worked out beside none of them: `vouch_door` (a presented vouch, a room, a leaf: the
// vouch read, or the FIRST refusal in the order CC 5.1 names them), `commit_door` (four facts a host states of a Commit message), `device_duty` (a device's starts and what it
// holds: wait, go, hold its sends, ask to be added again) and `committer_duty` (a device about to make a Commit: its own leaf, the leaves it removes, those it adds again, the
// withdrawals it names). The kernel reads no MLS bytes and compares none: the byte comparisons, the well-formedness of a presentation and the signatures are the host's, and the
// host states the result as a fact.

/// The refusals of a presented vouch, in the order CC 5.1 names them (`Ord` is that order): the presentation first, the five, and the stop last as the release states it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum VouchRefusal {
    /// `leaf_vouch_presentation_invalid`: the presentation is not well formed (the host's fact), or the vouch states a suite that is none of the text's.
    PresentationInvalid,
    /// `leaf_vouch_absent`: the vouch is not held or is no vouch, states no term, or is presented before its `valid_from`.
    Absent,
    /// `leaf_vouch_ended`: its term is over, its member is no longer seated, its device key is revoked or evicted, it is withdrawn, or a later vouch of the device replaces it.
    Ended,
    /// `leaf_vouch_other_room`: the vouch names another room.
    OtherRoom,
    /// `leaf_vouch_other_leaf`: the leaf key the LeafNode carries is not the vouch's entry's (the host's fact).
    OtherLeaf,
    /// `leaf_vouch_not_by_member`: a node's key, a key the room seated as a machine, or a device that is not one of the member's keys.
    NotByMember,
    /// `leaf_vouch_suite_retired`: a vouch for a 0x004D leaf whose `valid_until` is after the stop.
    SuiteRetired,
}

impl VouchRefusal {
    /// The token of the Constitution.
    pub fn as_str(self) -> &'static str {
        match self {
            VouchRefusal::PresentationInvalid => "leaf_vouch_presentation_invalid",
            VouchRefusal::Absent => "leaf_vouch_absent",
            VouchRefusal::Ended => "leaf_vouch_ended",
            VouchRefusal::OtherRoom => "leaf_vouch_other_room",
            VouchRefusal::OtherLeaf => "leaf_vouch_other_leaf",
            VouchRefusal::NotByMember => "leaf_vouch_not_by_member",
            VouchRefusal::SuiteRetired => "leaf_vouch_suite_retired",
        }
    }
}

/// A vouch a leaf presents, with what the host states of it.
#[derive(Clone, Debug)]
pub struct Presented<'a, I> {
    /// The presented vouch row.
    pub vouch: &'a I,
    /// The presentation is well formed: the array's length is 1, 8 or 32, the leaf key's width fits the suite, one entry is disclosed, and the leaf key is not the signer's.
    pub presentation_ok: bool,
    /// The leaf key the LeafNode carries is the entry's: a byte comparison.
    pub leaf_is_entry: bool,
}

/// When a vouch is read: at an instant, or for a Commit that is held, at its own instant with the ends read only where they are in its causal past (M11'').
#[derive(Clone, Debug)]
pub enum At<'a, I, T> {
    /// At this instant, every end held.
    Instant(T),
    /// For the Commit with this id.
    Commit(&'a I),
}

/// What the door of a leaf says of a presented vouch.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum VouchDoor<I> {
    /// The vouch is in force for the leaf: its id.
    Read(I),
    /// The first refusal in the order of the text.
    Refused(VouchRefusal),
    /// The Commit it is read for, or a row it names, is not held (the id).
    Waits(I),
}

/// **The door of a leaf** (A67): whether the presented vouch is in force for a leaf of `room`, or the FIRST refusal, in the order [`VouchRefusal`] holds. Every way the vouch
/// is refused is read and the first in the order is answered; the ways it is not in force are the one reading [`leaf_vouch_live`] and [`members_at`] use (so a vouch is live
/// exactly where it has none). `stop`: the instant at which 0x004D stops, where the release states one. `max_term`: `leaf_vouch_max_secs` (2,592,000 s) in the unit of the
/// host's instants, or `None` to read no bound: a vouch whose `valid_until - valid_from` is over it is refused `leaf_vouch_presentation_invalid`, the first of the leaf's
/// refusals, read from the row alone (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328). The reference is
/// `mls_door.vouch_door`.
#[allow(clippy::too_many_arguments)]
pub fn vouch_door<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    presented: &Presented<'_, R::Id>,
    at: At<'_, R::Id, <R as KeyEndRow>::T>,
    stop: Option<<R as KeyEndRow>::T>,
    max_term: Option<<R as KeyEndRow>::T>,
) -> VouchDoor<R::Id>
where
    R: LeafVouchRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let mut why: BTreeSet<VouchRefusal> = BTreeSet::new();
    if !presented.presentation_ok {
        why.insert(VouchRefusal::PresentationInvalid);
    }
    let held = c.g.idx(presented.vouch).filter(|i| c.cs().binary_search(i).is_ok() && c.g.row(*i).is_leaf_vouch());
    match held {
        None => {
            why.insert(VouchRefusal::Absent);
        }
        Some(v) => {
            let r = c.g.row(v);
            if !matches!(r.vouch_suite(), Some(SUITE_CLASSICAL | SUITE_COMPOSITE)) {
                why.insert(VouchRefusal::PresentationInvalid);
            }
            if let (Some(m), Some(f), Some(u)) = (max_term, r.vouch_from(), r.vouch_until()) {
                if u > f && u - f > m {
                    why.insert(VouchRefusal::PresentationInvalid);
                }
            }
            // the vouches of the vouch's own room: a later one of the device replaces it
            let same_room: Vec<usize> = c
                .cs()
                .iter()
                .copied()
                .filter(|&i| c.g.row(i).is_leaf_vouch() && c.g.row(i).vouch_room() == r.vouch_room())
                .collect();
            let ways = match at {
                At::Instant(t) => {
                    let roster: BTreeSet<R::Key> = seat::live_roster(c, law, spec, room);
                    refusals_in(c, c, law, spec, who, &roster, room, Some(t), false, &same_room, false)
                }
                At::Commit(id) => {
                    let roster = match seat::members_at_row(c, law, spec, id, room) {
                        Ok(x) => x,
                        Err(Wait(x)) => return VouchDoor::Waits(x),
                    };
                    let Some(i) = c.g.idx(id) else { return VouchDoor::Waits(id.clone()) };
                    let past: Vec<&R> =
                        c.g.ancestors(i)
                            .iter()
                            .filter(|q| c.cs().binary_search(q).is_ok())
                            .map(|q| c.g.row(q))
                            .collect();
                    let sub = Concluded::with(c.g.sub(past.iter().copied()), None);
                    let t = c.g.row(i).asserted_at();
                    refusals_in(&sub, c, law, spec, who, &roster, room, t, true, &same_room, false)
                }
            };
            let bits = ways.get(&v).copied().unwrap_or(0);
            if bits & W_ABSENT != 0 {
                why.insert(VouchRefusal::Absent);
            }
            if bits & (W_LAPSED | W_ENDED) != 0 {
                why.insert(VouchRefusal::Ended);
            }
            if bits & W_NOT_BY_MEMBER != 0 {
                why.insert(VouchRefusal::NotByMember);
            }
            if r.vouch_room().as_ref() != Some(room) {
                why.insert(VouchRefusal::OtherRoom);
            }
            if !presented.leaf_is_entry {
                why.insert(VouchRefusal::OtherLeaf);
            }
            if r.vouch_suite() == Some(SUITE_CLASSICAL) && stop.zip(r.vouch_until()).is_some_and(|(s, u)| u > s) {
                why.insert(VouchRefusal::SuiteRetired);
            }
        }
    }
    match why.iter().next() {
        Some(w) => VouchDoor::Refused(*w),
        None => VouchDoor::Read(presented.vouch.clone()),
    }
}

/// The checks of a Commit message that a member makes, and the names the kernel gives for the reports. The text gives no token for them, and none is a refusal at a
/// door: the row is admitted, since only a member can read `message`; the member does not apply it, and for that member the Commit does not stand, with no token
/// (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328). The names are the kernel's own, owed by the text
/// (`REFUSALS.md`), and `Ord` is the order the text states the checks in: the message against its row (group id, suite, tree, sender), then the leaf's door, then the Adds.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum CommitRefusal {
    /// `mls_commit_group_not_the_rows`: the group id inside the message is not the id the row derives.
    GroupNotTheRows,
    /// `mls_commit_suite_not_the_rows`: the suite of the message is not the row's `mls.suite`.
    SuiteNotTheRows,
    /// `mls_commit_tree_not_the_rows`: the tree of the message is not the row's.
    TreeNotTheRows,
    /// `mls_commit_external`: the sender is no leaf of the tree, an external Commit ("No family carries a GroupInfo, so no member rejoins by an external commit"): the
    /// sender check.
    External,
    /// The leaf's door refuses a leaf the Commit carries: the [`VouchRefusal`] the host was answered by [`vouch_door`], under its own token.
    Leaf(VouchRefusal),
    /// `mls_commit_add_not_cited`: an Add's KeyPackage is not byte for byte one the Commit cites.
    AddNotCited,
}

impl CommitRefusal {
    /// The name of the report.
    pub fn as_str(self) -> &'static str {
        match self {
            CommitRefusal::GroupNotTheRows => "mls_commit_group_not_the_rows",
            CommitRefusal::SuiteNotTheRows => "mls_commit_suite_not_the_rows",
            CommitRefusal::TreeNotTheRows => "mls_commit_tree_not_the_rows",
            CommitRefusal::External => "mls_commit_external",
            CommitRefusal::Leaf(v) => v.as_str(),
            CommitRefusal::AddNotCited => "mls_commit_add_not_cited",
        }
    }
}

/// What the host states of a Commit message (or, for the group id, of a Welcome): byte comparisons, and the answer of the leaf's door.
#[derive(Clone, Copy, Debug)]
pub struct MessageFacts {
    /// It is an external Commit: its sender is no leaf of the tree.
    pub external: bool,
    /// The group id inside the message is the id the row derives (its room, `mls.gen` and `call`).
    pub group_is_rows: bool,
    /// The suite of the message is the row's `mls.suite`.
    pub suite_is_rows: bool,
    /// Every Add's KeyPackage is byte for byte one the Commit cites.
    pub adds_cited: bool,
    /// The tree of the message is the tree the row states. A host that states no such fact passes `true` ([`MessageFacts::passing`]): it reads no refusal of the tree.
    pub tree_is_rows: bool,
    /// The refusal [`vouch_door`] answered for a leaf the Commit carries (the first it names), or `None` where the door reads each. A host that asks none passes `None`.
    pub leaf: Option<VouchRefusal>,
}

impl MessageFacts {
    /// Facts under which no check refuses: the base of `MessageFacts { external: true, ..MessageFacts::passing() }`.
    pub const fn passing() -> Self {
        MessageFacts {
            external: false,
            group_is_rows: true,
            suite_is_rows: true,
            adds_cited: true,
            tree_is_rows: true,
            leaf: None,
        }
    }
}

/// **The checks of a Commit message** (D01, D02, D04, D42): `Ok` where none of them refuses, or the first in the order the text states them: the message against its row
/// (group id, suite, tree, sender), then the leaf's door, then the Adds. An `Err` is no refusal at a door: the member does not apply the Commit, and for that member it does
/// not stand. The reference is `mls_door.commit_door`.
pub fn commit_door(f: &MessageFacts) -> Result<(), CommitRefusal> {
    if !f.group_is_rows {
        return Err(CommitRefusal::GroupNotTheRows);
    }
    if !f.suite_is_rows {
        return Err(CommitRefusal::SuiteNotTheRows);
    }
    if !f.tree_is_rows {
        return Err(CommitRefusal::TreeNotTheRows);
    }
    if f.external {
        return Err(CommitRefusal::External);
    }
    if let Some(v) = f.leaf {
        return Err(CommitRefusal::Leaf(v));
    }
    if !f.adds_cited {
        return Err(CommitRefusal::AddNotCited);
    }
    Ok(())
}

/// Why a device asks to be added again ("Asking to be added again").
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum AskWhy {
    /// It applied a Commit whose tree lacks a leaf of its own that the Commit it extends held.
    Removed,
    /// Its host asks.
    Host,
    /// It cannot follow its group's line (the host's fact).
    Line,
}

/// What the host states of a device.
#[derive(Clone, Debug)]
pub struct DeviceFacts<'a, I> {
    /// The Commits the device applied.
    pub applied: &'a BTreeSet<I>,
    /// The device holds its seat.
    pub seated: bool,
    /// Its host asks to be added again.
    pub host_asks: bool,
    /// It cannot follow its group's line.
    pub cannot_follow: bool,
}

/// One thing a device does next.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Duty<I> {
    /// The start's Commit names a row that is not held (the least such): the device waits to apply it, and the Welcome is not refused.
    Wait {
        /// The start.
        start: I,
        /// The least row it names in `refs.prev` or `refs.further_prev` that is not held.
        row: I,
    },
    /// Every row the start names is held and the device has not applied it: apply its group.
    Go(I),
    /// The device applied the start and no row it signed acknowledges that Commit: it places a KeyPackage row naming it before any other row in the room.
    Hold(I),
    /// The device asks to be added again.
    Ask(AskWhy),
    /// A withdrawal of the device's own vouch is not answered (its id): it places no further one.
    Asked(I),
}

/// **What a device does next** (D22, D23 not built, D24, D27): the duties, none where nothing is asked of it. The starts are [`welcome_starts`]; what acknowledges a start is the reading
/// of a reader's start; an ask and whether it is answered are the readings of "Asked". The reference is `mls_door.device_duty`.
pub fn device_duty<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    me: &[R::Key],
    facts: &DeviceFacts<'_, R::Id>,
) -> BTreeSet<Duty<R::Id>>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let starts = welcome_starts(c, law, spec, who, room, me);
    let acked = acknowledged_by(c, me);
    let held = |id: &R::Id| c.g.idx(id).is_some_and(|i| c.cs().binary_search(&i).is_ok());
    let mut out = BTreeSet::new();
    for s in &starts {
        let Some(ci) = c.g.idx(s) else { continue };
        if facts.applied.contains(s) {
            if !acked.contains(&ci) {
                out.insert(Duty::Hold(s.clone()));
            }
            continue;
        }
        let r = c.g.row(ci);
        match r.commit_prev().into_iter().chain(r.commit_further_prev()).filter(|n| !held(n)).min() {
            Some(n) => out.insert(Duty::Wait { start: s.clone(), row: n.clone() }),
            None => out.insert(Duty::Go(s.clone())),
        };
    }
    let (commits, standing) = {
        let mut base = Stands::new(c, law, spec, who, room);
        let mut ended = Ended::new(c, law, spec, who, room);
        standing_commits(c, &mut base, &mut ended)
    };
    let open: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| {
            is_ask(c, me, room, q)
                && c.g.row(q).vouch_withdraws().is_some()
                && !ask_answered(c, me, q, &commits, &standing, None)
        })
        .collect();
    for &a in &open {
        out.insert(Duty::Asked(c.g.row(a).id().clone()));
    }
    if facts.seated && open.is_empty() {
        if facts.applied.iter().any(|x| took_out(c, x, me)) {
            out.insert(Duty::Ask(AskWhy::Removed));
        }
        if facts.host_asks {
            out.insert(Duty::Ask(AskWhy::Host));
        }
        // the host states the causes that are no rows (lost state, a message it cannot open); the rows show the one of door 2
        if facts.cannot_follow || line_broken(c, facts.applied, &standing) {
            out.insert(Duty::Ask(AskWhy::Line));
        }
    }
    out
}

// Door 2 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): the rows show that a device cannot follow
// its group's line where a Commit that stands names under `refs.further_prev` a Commit the device applied, or one with it in its chain, and under `refs.prev`
// one the device did not apply and that does not have it in its chain (a chain is by `refs.prev` and `refs.further_prev`). The reference is
// `mls_door.cannot_follow_line`.
fn line_broken<R: WelcomeRow>(c: &Concluded<'_, R>, applied: &BTreeSet<R::Id>, standing: &BTreeSet<usize>) -> bool {
    let mut ch = Desc::new(c);
    let mut on_line: BTreeSet<usize> = BTreeSet::new();
    for a in applied {
        if let Some(i) = c.g.idx(a) {
            on_line.extend(ch.of(i).iter().copied());
        }
    }
    standing.iter().any(|&x| {
        let r = c.g.row(x);
        let Some(p) = r.commit_prev() else { return false };
        r.is_commit()
            && !c.g.idx(p).is_some_and(|pi| on_line.contains(&pi))
            && r.commit_further_prev().iter().any(|f| c.g.idx(f).is_some_and(|fi| on_line.contains(&fi)))
    })
}

/// What a device that holds a group does with a Welcome ([`welcome_over_group`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum WelcomeOver<I> {
    /// The Welcome's Commit is a start for the device and every row it names is held: apply its group, and give up the one held.
    Applies(I),
    /// It is a start and names a row that is not held (the least): the device waits to apply; the Welcome is not refused.
    Wait {
        /// The start.
        start: I,
        /// The least row it names in `refs.prev` or `refs.further_prev` that is not held.
        row: I,
    },
    /// It is a start the device already applied.
    Applied(I),
    /// It is no start for the device: it reads the group it holds as it did (a member a Welcome names without its asking).
    Keeps,
}

/// **Whether a device that holds a group applies a Welcome** (door 1, derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may
/// overturn it, #328): a device gives up the group it holds for a Welcome's group exactly where the Welcome's Commit is a start for it, the four cases of a
/// reader's start ([`welcome_starts`]) and no other; a member a Welcome names without its asking reads the group as it did. There is no second reading of a
/// start: this asks [`welcome_starts`]. A Welcome that is not held, or cites no Commit held, is no start. The reference is `mls_door.welcome_over_group`.
#[allow(clippy::too_many_arguments)]
pub fn welcome_over_group<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    me: &[R::Key],
    welcome: &R::Id,
    applied: &BTreeSet<R::Id>,
) -> WelcomeOver<R::Id>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let Some(w) = c.g.idx(welcome).filter(|i| c.cs().binary_search(i).is_ok()).map(|i| c.g.row(i)) else {
        return WelcomeOver::Keeps;
    };
    let Some(ci) = w.is_welcome().then(|| w.welcome_commit()).flatten().and_then(|id| c.g.idx(id)) else {
        return WelcomeOver::Keeps;
    };
    let start = c.g.row(ci).id();
    if !welcome_starts(c, law, spec, who, room, me).contains(start) {
        return WelcomeOver::Keeps;
    }
    if applied.contains(start) {
        return WelcomeOver::Applied(start.clone());
    }
    let held = |id: &R::Id| c.g.idx(id).is_some_and(|i| c.cs().binary_search(&i).is_ok());
    let r = c.g.row(ci);
    match r.commit_prev().into_iter().chain(r.commit_further_prev()).filter(|n| !held(n)).min() {
        Some(n) => WelcomeOver::Wait { start: start.clone(), row: n.clone() },
        None => WelcomeOver::Applies(start.clone()),
    }
}

// whether the applied Commit left a key of `me` out of the tree the Commit it extends held
fn took_out<R: CommitRow>(c: &Concluded<'_, R>, x: &R::Id, me: &[R::Key]) -> bool {
    let Some(r) = c.g.idx(x).map(|i| c.g.row(i)).filter(|r| r.is_commit()) else { return false };
    let Some(prev) = r.commit_prev().and_then(|p| c.g.idx(p)).map(|i| c.g.row(i)) else { return false };
    match (prev.commit_leaves(), r.commit_leaves()) {
        (Some(before), Some(after)) => before.iter().any(|k| me.contains(k) && !after.contains(k)),
        _ => false,
    }
}

/// The duty of a device's own leaf ([`committer_duty`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Own {
    /// Its own leaf has a vouch in force at the Commit: it may make any Commit.
    Commit,
    /// Its vouch has lapsed (its term is over, and nothing else ended it): it signs exactly the Update that replaces its leaf, under a vouch placed first that is in force at the
    /// Update's instant.
    Update,
    /// Otherwise: it makes no Commit (it asks to be added again, or has left).
    None,
}

/// A Commit a device is about to make.
#[derive(Clone, Debug)]
pub struct Plan<'a, K, I, T> {
    /// The device's own key.
    pub me: &'a K,
    /// The roster heads the Commit names (`refs.head`).
    pub heads: &'a [I],
    /// The rows it names besides (`refs.prev`, `refs.further_prev`, `refs.also.cites`, ...).
    pub names: &'a [I],
    /// The Commit's instant.
    pub t: T,
    /// The device keys the group's tree holds now (the host's).
    pub tree: &'a BTreeSet<K>,
    /// The Commits the KeyPackages are read among ([`key_package_served`]).
    pub commits: &'a [I],
    /// The `mls.suite` the Commit states.
    pub suite: u64,
}

/// What a committer does.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CommitterDuty<K: Ord, I: Ord> {
    /// What its own leaf allows.
    pub own: Own,
    /// The leaves of the tree that are no leaf the Commit may carry (a lapsed leaf of its own, which its Update replaces, included).
    pub removes: BTreeSet<K>,
    /// Each device that asked and holds its seat, with the KeyPackages of it that are held, served and of the Commit's suite; the committer picks one. A device with none is removed only.
    pub adds: BTreeMap<K, BTreeSet<I>>,
    /// The withdrawals the Commit names under `refs.also.cites`.
    pub cites: BTreeSet<I>,
}

/// **What a committer does** (D34, D35): `Err(Wait(x))` for the least of `plan.heads` and `plan.names` not held, or its own leaf's duty, the leaves it removes, the devices it adds
/// again and the withdrawals it names. The withdrawals are the held, admitted ones of a vouch for the room whose device holds its seat ([`seated_before`]) and that are not answered
/// (the reading of "Asked" of a reader's start); the leaves that may be carried are [`leaves_before`] over the rows named with them. The reference is `mls_door.committer_duty`.
pub fn committer_duty<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    room: &Obj<R::Id, R::Key>,
    plan: &Plan<'_, R::Key, R::Id, <R as KeyEndRow>::T>,
) -> Result<CommitterDuty<R::Key, R::Id>, Wait<R::Id>>
where
    R: WelcomeRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let Seated { persons, agents } = seated_before(c, law, spec, room, plan.heads, plan.names)?;
    let (commits, standing) = {
        let mut base = Stands::new(c, law, spec, who, room);
        let mut ended = Ended::new(c, law, spec, who, room);
        standing_commits(c, &mut base, &mut ended)
    };
    let mut adds: BTreeMap<R::Key, BTreeSet<R::Id>> = BTreeMap::new();
    let mut cites: BTreeSet<R::Id> = BTreeSet::new();
    let mut withdrawn: BTreeMap<R::Key, BTreeSet<usize>> = BTreeMap::new();
    for &w in c.cs() {
        let Some(vi) = c.g.row(w).vouch_withdraws().and_then(|t| c.g.idx(t)) else { continue };
        let v = c.g.row(vi);
        if !v.is_leaf_vouch() || v.vouch_room().as_ref() != Some(room) || !withdrawals(c, vi, who).contains(&w) {
            continue;
        }
        let d = v.signer();
        let seated = agents.contains(d)
            || persons.iter().any(|p| seat::person_keys(c, law, spec, p, &seat::room_place(c, law, room)).contains(d));
        if !seated || ask_answered(c, core::slice::from_ref(d), w, &commits, &standing, None) {
            continue;
        }
        cites.insert(c.g.row(w).id().clone());
        adds.entry(d.clone()).or_default();
        withdrawn.entry(d.clone()).or_default().insert(vi);
    }
    let named: Vec<R::Id> = plan.names.iter().chain(cites.iter()).cloned().collect();
    let vs: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| c.g.row(i).is_leaf_vouch() && c.g.row(i).vouch_room().as_ref() == Some(room))
        .collect();
    // door 5 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): a KeyPackage is fresh where it is
    // held, served (so no Commit has spent it) and of the Commit's suite, and its leaf key stands under a vouch in force that is not the one withdrawn. There
    // is no wait for one: a committer that holds the withdrawal and no fresh KeyPackage of the device removes the leaf only.
    for (d, packages) in adds.iter_mut() {
        for &k in c.cs() {
            let r = c.g.row(k);
            if !(r.is_key_package()
                && r.signer() == d
                && r.key_package_suite() == Some(plan.suite)
                && key_package_served(c, law, spec, who, room, plan.commits, r.id()))
            {
                continue;
            }
            let Some(vi) = r.key_package_vouch().and_then(|v| c.g.idx(v)) else { continue };
            let v = c.g.row(vi);
            if !v.is_leaf_vouch()
                || v.vouch_room().as_ref() != Some(room)
                || v.signer() != d
                || withdrawn.get(d).is_some_and(|w| w.contains(&vi))
            {
                continue;
            }
            let with_package: Vec<R::Id> = named.iter().cloned().chain(core::iter::once(r.id().clone())).collect();
            let ways = over_draft(c, law, spec, room, plan.heads, &with_package, |sub, roster| {
                refusals_in(sub, c, law, spec, who, roster, room, Some(plan.t), true, &vs, false)
            })?;
            if ways.get(&vi) == Some(&0) {
                packages.insert(r.id().clone());
            }
        }
    }
    let seen = leaves_before(c, law, spec, who, room, plan.heads, &named, &plan.t)?;
    // the old leaf of a device that asked is removed in the one Commit that names its withdrawal, whatever vouch it may since have
    let mut removes: BTreeSet<R::Key> = plan.tree.difference(&seen).cloned().collect();
    removes.extend(plan.tree.iter().filter(|k| adds.contains_key(*k)).cloned());
    let ways = over_draft(c, law, spec, room, plan.heads, &named, |sub, roster| {
        refusals_in(sub, c, law, spec, who, roster, room, Some(plan.t), true, &vs, false)
    })?;
    let mine: Vec<u8> = vs.iter().filter(|&&i| c.g.row(i).signer() == plan.me).map(|i| ways[i]).collect();
    let own = if mine.contains(&0) {
        Own::Commit
    } else if mine.contains(&W_LAPSED) {
        Own::Update
    } else {
        Own::None
    };
    Ok(CommitterDuty { own, removes, adds, cites })
}
