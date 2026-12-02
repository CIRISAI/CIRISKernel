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
//! **The leaves at a roster head** ([`members_at`]) are the device keys with a live vouch whose member is seated at
//! that head: the members [`crate::seat::members_at_row`] gives, by person ([`crate::seat::Persons::base`]), so a
//! person with three vouched devices has three leaves, and the person's own key has none unless it is a vouched device.
//! A node key is never a leaf: a key that holds a `node` seat over the room, as member or as device, is out. Every row
//! is read in the concluded past of `head`, the row that names the roster head: **a vouch, a withdrawal or a
//! revocation not in that past is not read there**, so the row a caller presents (a Commit, an Add) must name the
//! vouch it relies on. The instant is that row's own `asserted_at` ([`Dated`]; no clock): a head stating none reads no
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
//! `["CEG-mls-group/2", room]` and a call group `["CEG-mls-call-group/2", room, call]`; this crate has no crypto, so
//! the caller computes them (a door recomputes from a group id that the group is of the room the vouch names, CC
//! 2.6.1.11).
//!
//! Read as a function of the concluded rows and the head's own instant, no arrival order is read. As shipped: not
//! yet; this is the reading the text states, for persist's M-c and M-d.

use crate::cut::CutSpec;
use crate::graph::Graph;
use crate::key_end::{self, KeyEndRow};
use crate::layers::Concluded;
use crate::seat::{self, Obj, Persons, SeatLaw, SeatRow, Seats};
use crate::withdraws::{self, Parties, WithdrawRow};
use crate::{covers_at, Dated, Wait};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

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
}

// whether vouch `v` has an admitted withdrawal among the concluded rows of `c`
fn withdrawn<R: LeafVouchRow>(c: &Concluded<'_, R>, v: usize, who: &Parties<'_, R::Key, R::Id>) -> bool {
    let vr = c.g.row(v);
    let past = |a: &R::Id, b: &R::Id| -> Result<bool, R::Id> {
        match (c.g.idx(a), c.g.idx(b)) {
            (Some(x), Some(y)) => Ok(c.g.in_past(x, y)),
            (None, _) => Err(a.clone()),
            (_, None) => Err(b.clone()),
        }
    };
    c.cs().iter().any(|&w| {
        let wr = c.g.row(w);
        wr.vouch_withdraws() == Some(vr.id()) && withdraws::admits(&AsWithdraw(wr), &AsWithdraw(vr), &past, who).is_ok()
    })
}

// the live vouches over the concluded set `c`: each device key with the ids of its live vouches for `room` at `t`,
// for the members `roster` counts as. The one reading [`leaf_vouch_live`] and [`members_at`] share.
fn live_in<'a, R, S>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Parties<'_, R::Key, R::Id>,
    roster: &BTreeSet<R::Key>,
    room: &Obj<R::Id, R::Key>,
    t: Option<<R as KeyEndRow>::T>,
) -> BTreeMap<R::Key, BTreeSet<R::Id>>
where
    R: LeafVouchRow,
    S: CutSpec<R>,
{
    let Some(t) = t else { return BTreeMap::new() };
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let kv = spec.key_view().unwrap_or(key_end::none());
    let persons = Persons::over(&rows, law, spec, None, kv).base(roster);
    let nodes = Seats::new(c, law, spec, None).holders(seat::NODE, room, None);
    let vouches: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| {
            let r = c.g.row(i);
            r.is_leaf_vouch() && r.vouch_room().as_ref() == Some(room)
        })
        .collect();
    let mut keys: BTreeMap<R::Key, BTreeSet<R::Key>> = BTreeMap::new();
    let mut out: BTreeMap<R::Key, BTreeSet<R::Id>> = BTreeMap::new();
    for &v in &vouches {
        let r = c.g.row(v);
        let Some(m) = r.vouch_member() else { continue };
        let d = r.signer();
        if !persons.contains(m) || nodes.contains(m) || nodes.contains(d) {
            continue;
        }
        let (Some(from), Some(until)) = (r.vouch_from(), r.vouch_until()) else { continue };
        if !covers_at(Some(from), Some(until), &t) {
            continue;
        }
        if !keys.entry(m.clone()).or_insert_with(|| seat::person_keys(c, law, spec, m)).contains(d) {
            continue;
        }
        if key_end::revoked_at(c, d, Some(t)) || withdrawn(c, v, who) {
            continue;
        }
        // superseded: a vouch of the same device for the room that has this one in its past
        if vouches.iter().any(|&w| w != v && c.g.row(w).signer() == d && c.g.in_past(v, w)) {
            continue;
        }
        out.entry(d.clone()).or_default().insert(r.id().clone());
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
    live_in(c, law, spec, who, &roster, room, Some(*t)).remove(device).unwrap_or_default()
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
    let sub = Concluded::with(Graph::new(past.iter().copied()), None);
    let t = c.g.row(i).asserted_at();
    Ok(live_in(&sub, law, spec, who, &roster, room, t).into_keys().collect())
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
    let b = members_at(c, law, spec, who, room, to)?;
    let a = match from {
        Some(f) => members_at(c, law, spec, who, room, f)?,
        None => BTreeSet::new(),
    };
    Ok(Delta { adds: b.difference(&a).cloned().collect(), removes: a.difference(&b).cloned().collect() })
}
