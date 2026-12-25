//! What a standing quarantine withholds (CC 3.1.9.2 at CIRISConstitution rc24 `f9859c61`, the `quarantine:{state}` row; kernel 0.11.0).
//! `models/causal_kernel/quarantine.py`, rules page `models/causal_kernel/QUARANTINE_WITHHELD.md`, checked by `check_quarantine.py`.
//!
//! Whether a marker stands is read already ([`seat::act_in_force`]: concluded; in force by the end rule (E1 to E8); not lifted by the members;
//! a withhold not lifted by a release in force that names it). This module is what a standing withhold does. One read over held rows; no clock,
//! no order.
//!
//! **The question.** May the node serve row `r`, placed in group `G`, to a peer? [`Withheld::Free`], [`Withheld::Withheld`] with the marker, or
//! [`Withheld::Waits`] with the row.
//!
//! 1. `r` is withheld where a `quarantine:withhold` placed in `G` stands and its subject ([`SeatRow::target_key`]) is `r`'s ISSUER
//!    ([`QuarantineRow::issuer`]), toward every peer, the group's own members among them. The issuer is a fact of the row, stated by it and proven at
//!    the door, **never derived from a roster** (a row could name none): a person's device signs as the person, so a marker on a person covers every
//!    device of theirs; a node the person owns signs as itself and is not covered. A row the subject only cosigned has another issuer and is free.
//! 2. Never withheld, whoever issued it: a key record, a roster row (an offer, an unseat or an acceptance over a person's own roster or a voice's),
//!    any row of family `membership:*` (a resignation, an acceptance, a widening or a removal of the room the marker is placed in; CC 3.1.9.2 "its
//!    roster rows", ruled 2026-12-24) and every `quarantine:{state}` row, so a release always travels. Its content rows in the room stay withheld.
//!    The family is [`QuarantineRow::family_name`]; a row that states none stays withheld.
//! 3. A row the subject issued in another group is free: a marker in one group reaches no other. A marker placed outside any group (the commons, a
//!    person's own scope) withholds nothing.
//! 4. Several withholds of one subject: withheld while any stands (the least marker id is named); a release lifts only the withhold it names.
//! 5. **Blobs** ([`crate::blob::may_offer_unwithheld`], which reads [`Reader::withheld`] of each row that names the digest): a blob is withheld where every row that names it is withheld; another
//!    standing row that names it serves it, under that row's own family and audience.
//! 6. The node keeps what it holds: a withheld row still counts and is read, and ends nothing.
//! 7. A marker that does not stand withholds nothing and makes nothing wait: a key the held rows do not show holding `slash` in `G`, a marker
//!    naming a key that is no member. A stranger's marker silences nobody.
//! 8. A marker never makes a row wait. A duty holder's marker that names a row the node does not hold is not KEPT (a row waits for the rows it
//!    names before it is read): it is no row here until that row arrives, free until then and withheld after. Nothing is left that can wait for a
//!    marker. Only the row's own placement can: where the group it is placed in cannot be told ([`Group::Waits`]), that wait is the row's.
//!
//! # The prepared reader
//!
//! [`Reader::new`] is built once over a held set: one scan of the concluded rows for the withhold markers, by subject. [`Reader::withheld`] is then asked
//! once per row served. **With no withhold marker held, or none of the row's issuer, the answer is [`Withheld::Free`] after one lookup, with no walk of
//! the graph and no placement asked.** Only a row whose issuer is the subject of a marker is placed, and only then is each such marker's standing read
//! ([`seat::act_in_force`], cached per marker for the life of the reader). **Rebuild the reader whenever the held set changes** (a row admitted or
//! concluded): it borrows the set, so a stale one cannot outlive it. The rows it caches are the markers' standings; nothing else is kept.
//!
//! # What the host supplies
//!
//! `placed(id)`: the row's placement as the host reads it with [`crate::audience::place`], turned into a [`Group`] by [`group_of_placed`] (the
//! placement is the host's: it needs the roster, the persons and the members at the head the row names). No default: a reader asked with no
//! placement is not asked, so a host that cannot place a row answers [`Group::Waits`], never [`Group::Nowhere`].

use crate::audience::{Placed, Placement};
use crate::cut::CutSpec;
use crate::key_end::KeyEndRow;
use crate::layers::Concluded;
use crate::seat::{self, Obj, RosterSort, SeatKind, SeatLaw, SeatRow};

/// A row as the quarantine read sees it: the seat's and the key lane's reads, and the row's issuer.
pub trait QuarantineRow: SeatRow + KeyEndRow {
    /// The row's issuer (`iss`): the identity the row states it is issued by, proven at the door. A person's device states the person; a node states
    /// itself. **Required, with no default**: an issuer that is absent must never read as "someone else", so an adapter cannot leave it unsaid. It is a
    /// fact of the row and is not derived from any roster.
    fn issuer(&self) -> &Self::Key;
    /// The row's family name (`membership:acceptance`, `chat:message`, ...), as the row states it. Read for one thing: a row of family
    /// `membership:*` is a roster row of its room and is never withheld (rule 2). **`None` (the default) is a row that states no family**,
    /// and it is read as no membership row: the row stays withheld where a marker withholds it. An adapter that leaves this unset keeps
    /// every row of a marked subject withheld, its resignation and its acceptance among them; it never frees a row it cannot name.
    fn family_name(&self) -> Option<&str> {
        None
    }
}
use alloc::collections::BTreeMap;
use alloc::vec::Vec;
use core::cell::RefCell;

/// The group a row is placed in.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Group<I> {
    /// A targeted placement: the group (room or family).
    In(I),
    /// Placed outside any group (the commons, a person's own scope), or refused: no marker reaches it.
    Nowhere,
    /// The placement cannot be told yet: the row it waits on.
    Waits(I),
}

/// The group of a row from its placement ([`crate::audience::place`]): a targeted placement's `room`; none for any other; a placement that waits,
/// or that is undecided, waits (on the head it waits for, or on `own`, the row itself).
pub fn group_of_placed<I: Clone, K>(p: &Placed<I, K>, room: Option<&I>, own: &I) -> Group<I> {
    match p {
        Placed::Placed(Placement::TargetedFamily | Placement::TargetedRoom, _) => match room {
            Some(r) => Group::In(r.clone()),
            None => Group::Nowhere,
        },
        Placed::Placed(..) | Placed::Refused(_) => Group::Nowhere,
        Placed::Wait(w) => Group::Waits(w.0.clone()),
        _ => Group::Waits(own.clone()),
    }
}

/// Whether the node may serve a row.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Withheld<I> {
    /// Served as any row is.
    Free,
    /// Withheld toward every peer: the least standing withhold marker of the row's issuer in the row's group.
    Withheld(I),
    /// The row's own placement waits (or the row is not held): the row it waits on.
    Waits(I),
}

/// The prepared reader: the withhold markers of one held set, by subject. See the module.
pub struct Reader<'c, 'a, R: QuarantineRow, S: CutSpec<R>> {
    c: &'c Concluded<'a, R>,
    law: &'c SeatLaw,
    spec: &'c S,
    own: Option<R::Key>,
    markers: BTreeMap<R::Key, Vec<usize>>,
    standing: RefCell<BTreeMap<usize, bool>>,
}

impl<'c, 'a, R: QuarantineRow, S: CutSpec<R>> Reader<'c, 'a, R, S> {
    /// Builds the reader over the concluded set `c`. `own`: the reading node's key, for its own line ([`seat::act_in_force`]).
    pub fn new(c: &'c Concluded<'a, R>, law: &'c SeatLaw, spec: &'c S, own: Option<&R::Key>) -> Self {
        let mut markers: BTreeMap<R::Key, Vec<usize>> = BTreeMap::new();
        for i in c.cs().iter().copied() {
            let r = c.g.row(i);
            if r.seat_kind() == SeatKind::Quarantine && r.family_param().is_some_and(|w| w.as_ref() == "withhold") {
                if let Some(k) = r.target_key() {
                    markers.entry(k.clone()).or_default().push(i);
                }
            }
        }
        for v in markers.values_mut() {
            v.sort_by(|&a, &b| c.g.row(a).id().cmp(c.g.row(b).id()));
        }
        Reader { c, law, spec, own: own.cloned(), markers, standing: RefCell::new(BTreeMap::new()) }
    }

    /// Whether any withhold marker is held: with none, every row is free.
    pub fn any(&self) -> bool {
        !self.markers.is_empty()
    }

    // rule 2: the key's records, roster rows and every quarantine row travel
    fn free_row(&self, r: &R) -> bool {
        if r.family_name().is_some_and(|f| f.starts_with("membership:")) {
            return true;
        }
        match r.seat_kind() {
            SeatKind::Quarantine => true,
            SeatKind::Offer | SeatKind::Unseat | SeatKind::Accept => {
                r.record().is_some()
                    || match r.obj() {
                        Some(Obj::Row(g)) => self.c.g.idx(&g).is_some_and(|gi| {
                            seat::roster_sort(self.law, self.c, self.c.g.row(gi)) != RosterSort::Other
                        }),
                        _ => false,
                    }
            }
            _ => r.record().is_some(),
        }
    }

    fn stands(&self, m: usize) -> bool {
        if let Some(v) = self.standing.borrow().get(&m) {
            return *v;
        }
        let v = seat::act_in_force(self.c, self.law, self.spec, self.c.g.row(m).id(), self.own.as_ref());
        self.standing.borrow_mut().insert(m, v);
        v
    }

    /// The standing withhold markers that withhold row `id`, sorted, or the wait: the list is empty where the row is free.
    pub fn withholders(&self, id: &R::Id, placed: &dyn Fn(&R::Id) -> Group<R::Id>) -> Result<Vec<R::Id>, R::Id> {
        let Some(i) = self.c.g.idx(id) else { return Err(id.clone()) };
        if !self.c.concluded(i) {
            return Err(id.clone());
        }
        if self.markers.is_empty() {
            return Ok(Vec::new());
        }
        let Some(ms) = self.markers.get(self.c.g.row(i).issuer()) else { return Ok(Vec::new()) };
        if self.free_row(self.c.g.row(i)) {
            return Ok(Vec::new());
        }
        let g = match placed(id) {
            Group::In(g) => g,
            Group::Nowhere => return Ok(Vec::new()),
            Group::Waits(x) => return Err(x),
        };
        let mut out: Vec<R::Id> = Vec::new();
        for &m in ms {
            let mid = self.c.g.row(m).id();
            if matches!(placed(mid), Group::In(ref mg) if *mg == g) && self.stands(m) {
                out.push(mid.clone());
            }
        }
        Ok(out)
    }

    /// May the node serve row `id`, placed as `placed` reads it.
    pub fn withheld(&self, id: &R::Id, placed: &dyn Fn(&R::Id) -> Group<R::Id>) -> Withheld<R::Id> {
        match self.withholders(id, placed) {
            Err(x) => Withheld::Waits(x),
            Ok(v) => match v.into_iter().next() {
                Some(m) => Withheld::Withheld(m),
                None => Withheld::Free,
            },
        }
    }
}
