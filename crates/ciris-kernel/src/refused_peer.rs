//! Does a node take a row from a peer it refuses (CC 3.4 "A node's refusal of a peer"; kernel 0.10.0).
//! `models/causal_kernel/refused_peer.py`, rules page `models/causal_kernel/REFUSED_PEER.md`, checked by `check_refused_peer.py`.
//!
//! Two reads over held rows, no clock and no arrival order. A row not taken is a statement about the node, never a verdict on the
//! peer, and a refusal changes no count (nothing here is read by a count). **A prepared reader** ([`Reader`]) is built once over a
//! held set; then [`Reader::take`] is asked once per incoming row. With no refusal in force the answer is [`Take::Taken`] after one
//! lookup of the row and no walk of the graph.
//!
//! # What a [`Reader`] holds, and when it is rebuilt
//!
//! It borrows the [`Concluded`] set it was built over, so it cannot outlive a change of that set: **rebuild it whenever the held set
//! changes** (a row is admitted, a row concludes). What it computes at build time: the refusals in force ([`Reader::refusals`]:
//! the `config:refused_peer` rows about the node, signed by the node or its live owner, not withdrawn, and each peer of a
//! `config:admission` row in force, read through [`crate::config::config_value`]) and the keys of the node's person (the node, its live
//! owner, the keys of that person, and the voice bound for each private room). If no refusal-family row is held, nothing else is
//! computed. What it fills lazily and keeps while the set is unchanged: the persons a key is a device of, the owners of a key (in a
//! row's own past, and over every row held), one [`seat::Seats`] for the binding reads, and each row's answer. A fresh reader and a
//! prepared one answer alike (`tests/refused_peer.rs`).
//!
//! # The answer
//!
//! * [`Take::Taken`]; [`Take::NotTaken`] with the refusal row; [`Take::Waits`] with what it waits on.
//! * A row is **from** peer P where its signer is P, a device of P's person, a node P's person owns, or a room key the host says is
//!   P's ([`Facts`]). Who carried it is never read.
//!   - A device is P's where it is seated on a self roster of P over every row held now, OR it was seated and no removal of it that
//!     counts is in the row's own past (a removal counts only where no later seat of that key is also in that past, and takes the key
//!     off that roster's person only). P need only be AMONG the persons that seat it.
//!   - A node is P's where P is its one owner in the row's own past or over every row held. Where it has two live owners, one P's, in
//!     either reading, and neither reading names P alone, the row **waits** ([`WaitOn::Row`]) unless a line of 1.3 takes it; where
//!     every owner is a refused peer's it is from a refused peer and does not wait.
//! * **What is still taken** from P (any line): (1) a row of a room both are in (the node's person seated; the signer, or a person it
//!   is a device of, seated at the head the row names; a head not held waits for it); (2) a row that ends something the node holds
//!   (a withdrawal, a revocation, an eviction, an erasure, a takedown); (3) a key record or a roster row of P or of a node P owns;
//!   (4) an owner-binding of P or of a node P owns that is no request; (5) a row a held row names that is no request. A **request** is
//!   exactly two rows: a proposal naming the node's person, or an owner-binding whose `for_key` names it; lines 4 and 5 never take
//!   one.
//! * **Bytes** are refused only where every row that commits to them is not taken ([`Reader::bytes`]).
//! * **What rests on it**: no room key is returned to a sealed invitation that claims a refused peer ([`Reader::room_key`]); a yes to
//!   be shown an address ends while the node refuses its person ([`Reader::yes`]).
//!
//! # Facts the host supplies, and what each answers when it is not supplied
//!
//! No default is permissive. [`Facts::room_keys`] is the host's `(room key -> person)` binding: `None` (not supplied) makes a key
//! the rows cannot place as someone's device or a node's **wait** ([`WaitOn::RoomKeys`]) while any refusal is in force;
//! `Some(map)` says a key not in it is nobody's, the page's own default; [`RoomKey::Unread`] waits. [`Facts::voices`] is the node's
//! own binding of its person to a voice in a private room (never a row): a proposal into a private room naming a key no held row
//! places waits for it ([`WaitOn::Voice`]). A proposal into a room whose founding row is not held waits on that row
//! ([`WaitOn::Row`]) unless the rows already place the key it names. A row not held, or not concluded, waits on itself. A head a row names that is not held
//! waits on the head. No row that commits to a digest held: the bytes wait ([`WaitOn::Commit`]). A claim the host cannot read waits
//! ([`Claim::Unread`]).

use crate::config::{self, ConfigValue};
use crate::contact_end::{withdrawal_standing, ContactRow, Delegations, Standing};
use crate::cut::CutSpec;
use crate::layers::Concluded;
use crate::seat::{self, Obj, RosterSort, SeatKind, SeatLaw, SeatRow, Seats};
use crate::withdraws::Parties;
use crate::Wait;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::rc::Rc;
use alloc::vec::Vec;
use core::cell::RefCell;
use core::fmt::Debug;

type ObjOf<R> = Obj<<R as crate::Row>::Id, <R as crate::Row>::Key>;

/// The family of a node's refusal of one peer.
pub const REFUSED_PEER: &str = "config:refused_peer";
/// The family of a node's admission configuration, whose `refused_peers` set is one refusal of each peer it names.
pub const ADMISSION: &str = "config:admission";
/// The families of an erasure and of a takedown notice: rows that end a held row.
pub const END_FAMILIES: [&str; 2] = ["erasure", "takedown_notice"];

/// A row as the refused-peer read sees it, beside the seat's and the key lane's reads ([`ContactRow`]).
pub trait RefusedPeerRow: ContactRow {
    /// A digest of bytes a row commits to.
    type Digest: Ord + Clone + Debug;
    /// The row's family name (`config:refused_peer`, `config:admission`, `erasure`, `takedown_notice`, `chat:message`, ...).
    /// **Required**: an adapter that left it unsaid would read every refusal as no refusal.
    fn family(&self) -> Option<&str>;
    /// A refusal's `refused_peer` (exactly one peer), or an admission's `refused_peers` (the set). Empty where the row names none:
    /// a refusal naming none, or several, refuses nobody.
    fn peers(&self) -> &[Self::Key] {
        &[]
    }
    /// The digests of the bytes the row commits to. Empty: it commits to none.
    fn commits(&self) -> &[Self::Digest] {
        &[]
    }
    /// The room a row belongs to, where it is a row of one: [`SeatRow::room`], and for a proposal the group it invites into. An adapter
    /// whose room rows carry the room elsewhere (a key grant's) overrides it.
    fn row_room(&self) -> Option<Obj<Self::Id, Self::Key>> {
        self.room().or_else(|| if self.seat_kind() == SeatKind::Proposal { self.obj() } else { None })
    }
}

/// What the host says of a room key.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum RoomKey<K> {
    /// A binding or an opened invitation says the room key is this person's.
    Person(K),
    /// The host holds a binding it cannot read: the row waits.
    Unread,
}

/// The host's facts. The default says nothing: no room-key map, no voice bound.
#[derive(Clone, Debug)]
pub struct Facts<I, K> {
    /// `(room key -> binding)`. `None`: not supplied, and a key the rows cannot place waits ([`WaitOn::RoomKeys`]). `Some`: a key not
    /// in the map is nobody's and its rows are taken (the page's own default).
    pub room_keys: Option<BTreeMap<K, RoomKey<K>>>,
    /// `(private room -> the voice key of the node's person in it)`: the binding "this voice is this person", never a row.
    pub voices: BTreeMap<I, K>,
}

impl<I, K> Default for Facts<I, K> {
    fn default() -> Self {
        Facts { room_keys: None, voices: BTreeMap::new() }
    }
}

/// What an answer waits on.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[non_exhaustive]
pub enum WaitOn<I, K, D> {
    /// A row not held or not concluded, a head not held, or the row itself where its owner or a room-key binding cannot be told.
    Row(I),
    /// The voice of the node's person in this private room: the host's binding.
    Voice(I),
    /// The roster that seats this key: no held row places it.
    VoiceKey(K),
    /// The host's room-key map was not supplied.
    RoomKeys,
    /// A row that commits to this digest.
    Commit(D),
    /// The invitation's claim, which the host could not read.
    Claim,
}

/// Does the node take the row.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Take<I, K, D> {
    /// Taken.
    Taken,
    /// Not taken: the refusal row in force that names the peer the row is from (the least id where several do).
    NotTaken(I),
    /// It waits.
    Waits(WaitOn<I, K, D>),
}

/// Whether bytes are served.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Bytes<I, K, D> {
    /// A row that commits to them is taken.
    Taken,
    /// Every row that commits to them is not taken: the least refusal row among them.
    Refused(I),
    /// It waits.
    Waits(WaitOn<I, K, D>),
}

/// What a sealed invitation claims.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Claim<K> {
    /// It claims nobody.
    Nobody,
    /// It claims this person (the same fact as a room key's person, 1.2).
    Person(K),
    /// The host cannot read the claim.
    Unread,
}

/// Whether a room key is returned to a sealed invitation.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum RoomKeyAnswer<I> {
    /// It is returned.
    Returns,
    /// It is not: the refusal row that names the claimed person.
    Refuses(I),
    /// The claim cannot be read.
    WaitsOnClaim,
}

/// Whether a yes to be shown an address stands.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Yes<I> {
    /// The node does not refuse the person: it stands.
    Stands,
    /// It ends while the refusal row stands.
    Ended(I),
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Line {
    Yes,
    No,
}

enum Rq<I, K, D> {
    Yes,
    No,
    Wait(WaitOn<I, K, D>),
}

enum Peer<I, K, D> {
    Yes,
    No,
    Wait(WaitOn<I, K, D>),
}

type WaitOf<R> = WaitOn<<R as crate::Row>::Id, <R as crate::Row>::Key, <R as RefusedPeerRow>::Digest>;
type TakeOf<R> = Take<<R as crate::Row>::Id, <R as crate::Row>::Key, <R as RefusedPeerRow>::Digest>;

// what is read once of a key over every row held
struct Base<R: RefusedPeerRow> {
    // the evictions of the key from a self roster that have landed, each with its roster and scope
    evs: Vec<(usize, ObjOf<R>, R::Word)>,
    // the persons that seat it now, every removal and re-add read
    now: BTreeSet<R::Key>,
    // the persons that seated it, every removal set aside
    was: BTreeSet<R::Key>,
    // some roster of the key is a person's own (not a voice's room keys)
    selfish: bool,
    // some roster of the key is a voice's
    voiced: bool,
}

struct Cache<'c, 'a, R: RefusedPeerRow, S: CutSpec<R>> {
    memo: BTreeMap<usize, TakeOf<R>>,
    base: BTreeMap<R::Key, Rc<Base<R>>>,
    persons: BTreeMap<(usize, R::Key), Rc<BTreeSet<R::Key>>>,
    owners_at: BTreeMap<(R::Key, usize, bool), Rc<Vec<R::Key>>>,
    owners_all: BTreeMap<R::Key, Rc<Vec<R::Key>>>,
    seats: Option<Rc<Seats<'c, 'a, R, S>>>,
    namers: Option<BTreeMap<usize, Vec<usize>>>,
}

/// The prepared reader: the refusals in force and the node's keys, built once over one held set. See the module.
pub struct Reader<'c, 'a, R: RefusedPeerRow, S: CutSpec<R>> {
    c: &'c Concluded<'a, R>,
    law: &'c SeatLaw,
    spec: &'c S,
    node: R::Key,
    facts: &'c Facts<R::Id, R::Key>,
    refusals: Vec<(R::Id, R::Key)>,
    n_keys: BTreeSet<R::Key>,
    cache: RefCell<Cache<'c, 'a, R, S>>,
}

fn head_of<R: RefusedPeerRow>(r: &R) -> &[R::Id] {
    SeatRow::head(r)
}

impl<'c, 'a, R: RefusedPeerRow, S: CutSpec<R>> Reader<'c, 'a, R, S> {
    /// Builds the reader over the concluded set `c` for `node`.
    pub fn new(
        c: &'c Concluded<'a, R>,
        law: &'c SeatLaw,
        spec: &'c S,
        node: &R::Key,
        facts: &'c Facts<R::Id, R::Key>,
    ) -> Self {
        let mut rd = Reader {
            c,
            law,
            spec,
            node: node.clone(),
            facts,
            refusals: Vec::new(),
            n_keys: BTreeSet::new(),
            cache: RefCell::new(Cache {
                memo: BTreeMap::new(),
                base: BTreeMap::new(),
                persons: BTreeMap::new(),
                owners_at: BTreeMap::new(),
                owners_all: BTreeMap::new(),
                seats: None,
                namers: None,
            }),
        };
        let any = c.cs().iter().any(|&i| matches!(c.g.row(i).family(), Some(REFUSED_PEER) | Some(ADMISSION)));
        if !any {
            return rd;
        }
        rd.refusals = rd.compute_refusals();
        if !rd.refusals.is_empty() {
            rd.n_keys = rd.compute_n_keys();
        }
        rd
    }

    /// The refusals in force: `(row, peer)`, sorted. Empty: every row is taken.
    pub fn refusals(&self) -> &[(R::Id, R::Key)] {
        &self.refusals
    }

    fn row(&self, i: usize) -> &'a R {
        self.c.g.row(i)
    }

    // ---- reads over rows ----------------------------------------------------------------------------------------------
    fn base(&self, k: &R::Key) -> Rc<Base<R>> {
        if let Some(b) = self.cache.borrow().base.get(k) {
            return b.clone();
        }
        let c = self.c;
        let held: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
        let evs = seat::key_evictions_of(c, self.law, self.spec, k);
        let gone: BTreeSet<usize> = evs.iter().map(|e| e.0).collect();
        let was_rows: Vec<&R> = c.cs().iter().copied().filter(|q| !gone.contains(q)).map(|q| c.g.row(q)).collect();
        let (mut selfish, mut voiced) = (false, false);
        let mut people = |rows: &[&R], kinds: bool| -> BTreeSet<R::Key> {
            let hit = seat::rosters_by_key(rows, self.law, self.spec, &|_, _, _| true).0.remove(k).unwrap_or_default();
            if kinds {
                for g in &hit {
                    match seat::roster_sort(self.law, c, g) {
                        RosterSort::SelfRoster => selfish = true,
                        RosterSort::Voice => voiced = true,
                        RosterSort::Other => {}
                    }
                }
            }
            hit.iter().map(|g| g.signer().clone()).collect()
        };
        let now = people(&held, true);
        let was = people(&was_rows, false);
        let b = Rc::new(Base { evs, now, was, selfish, voiced });
        self.cache.borrow_mut().base.insert(k.clone(), b.clone());
        b
    }

    // the persons key `k` is a device of, as row `ri` reads it (the module's rule)
    fn persons(&self, ri: usize, k: &R::Key) -> Rc<BTreeSet<R::Key>> {
        if let Some(p) = self.cache.borrow().persons.get(&(ri, k.clone())) {
            return p.clone();
        }
        let c = self.c;
        let b = self.base(k);
        let mut cut: BTreeSet<R::Key> = BTreeSet::new();
        for e in &b.evs {
            if c.g.in_past(e.0, ri) && !seat::reseated_before(c, self.law, self.spec, e, ri, k) {
                if let Obj::Row(g) = &e.1 {
                    if let Some(gi) = c.g.idx(g) {
                        cut.insert(c.g.row(gi).signer().clone());
                    }
                }
            }
        }
        let mut out = b.now.clone();
        out.extend(b.was.difference(&cut).cloned());
        let out = Rc::new(out);
        self.cache.borrow_mut().persons.insert((ri, k.clone()), out.clone());
        out
    }

    // key `k` is P, or one of P's: a device of P's person as row `ri` reads it
    fn is(&self, ri: usize, k: &R::Key, p: &R::Key) -> bool {
        k == p || self.persons(ri, k).contains(p)
    }

    // the distinct live owners of `node` in row `ri`'s own past (the row itself too where `own` and it is an owner-binding)
    fn owners_at(&self, ri: usize, node: &R::Key, own: bool) -> Rc<Vec<R::Key>> {
        let r = self.row(ri);
        let self_row = own && r.seat_kind() == SeatKind::Offer && r.scope().is_some_and(|w| w.as_ref() == "owner");
        let key = (node.clone(), ri, self_row);
        if let Some(o) = self.cache.borrow().owners_at.get(&key) {
            return o.clone();
        }
        let cut = seat::past_cut(self.c, ri, self_row);
        let out = Rc::new(seat::live_owners(&cut, self.law, self.spec, node, Some(self.c)));
        self.cache.borrow_mut().owners_at.insert(key, out.clone());
        out
    }

    // the distinct live owners of `node` over every row held
    fn owners_all(&self, node: &R::Key) -> Rc<Vec<R::Key>> {
        if let Some(o) = self.cache.borrow().owners_all.get(node) {
            return o.clone();
        }
        let out = Rc::new(seat::live_owners(self.c, self.law, self.spec, node, None));
        self.cache.borrow_mut().owners_all.insert(node.clone(), out.clone());
        out
    }

    fn seats(&self) -> Rc<Seats<'c, 'a, R, S>> {
        if let Some(s) = &self.cache.borrow().seats {
            return s.clone();
        }
        let s = Rc::new(Seats::new(self.c, self.law, self.spec, None));
        self.cache.borrow_mut().seats = Some(s.clone());
        s
    }

    fn compute_n_keys(&self) -> BTreeSet<R::Key> {
        let c = self.c;
        let mut keys: BTreeSet<R::Key> = BTreeSet::new();
        keys.insert(self.node.clone());
        if let Some(o) = seat::live_owner(c, self.law, self.spec, &self.node) {
            keys.extend(seat::person_keys(c, self.law, self.spec, &o));
            keys.insert(o);
        }
        for v in self.facts.voices.values() {
            keys.extend(seat::person_keys(c, self.law, self.spec, v));
            keys.insert(v.clone());
        }
        keys
    }

    // ---- the refusals in force (1.1) -------------------------------------------------------------------------------------
    fn about(&self, r: &R) -> bool {
        r.subjects() == core::slice::from_ref(&self.node)
    }

    // N signs row `i`, or N's live owner does: the one owner read in the row's own past, the signer a key of that person there
    fn signed_by_node_or_owner(&self, i: usize) -> bool {
        let r = self.row(i);
        if r.signer() == &self.node {
            return true;
        }
        let owners = self.owners_at(i, &self.node, false);
        owners.len() == 1
            && (r.signer() == &owners[0]
                || seat::person_in_past(self.c, i, self.law, self.spec, r.signer())
                    == Some(Obj::Key(owners[0].clone())))
    }

    // some admitted withdrawal of row `ti` stands: [`crate::withdraws::admits`], or the node's live owner withdrawing what its NODE signed
    // (admits has no arm for it: its rule 5 reaches an agent's rows only)
    fn withdrawn(&self, ti: usize) -> bool {
        let c = self.c;
        let t = self.row(ti);
        let none = Delegations::<R::Id, R::Key>::default();
        c.cs().iter().copied().any(|wi| {
            let w = self.row(wi);
            if w.seat_kind() != SeatKind::Withdraw || w.target() != Some(t.id()) {
                return false;
            }
            if let Standing::Ends =
                withdrawal_standing(c, self.law, self.spec, wi, ti, alloc::vec![self.node.clone()], false, &none)
            {
                return true;
            }
            if t.signer() == &self.node {
                let owners = self.owners_at(wi, &self.node, false);
                return owners.len() == 1
                    && (w.signer() == &owners[0]
                        || seat::person_in_past(c, wi, self.law, self.spec, w.signer())
                            == Some(Obj::Key(owners[0].clone())));
            }
            false
        })
    }

    fn compute_refusals(&self) -> Vec<(R::Id, R::Key)> {
        let c = self.c;
        let mut out: Vec<(R::Id, R::Key)> = Vec::new();
        for i in c.cs().iter().copied() {
            let r = self.row(i);
            if r.family() == Some(REFUSED_PEER)
                && r.peers().len() == 1
                && self.about(r)
                && self.signed_by_node_or_owner(i)
                && !self.withdrawn(i)
            {
                out.push((r.id().clone(), r.peers()[0].clone()));
            }
        }
        out.extend(self.admission_peers());
        out.sort();
        out
    }

    // the peers of the admission set in force: the node's config leaf `admission`, read as every config leaf is (config_value)
    fn admission_peers(&self) -> Vec<(R::Id, R::Key)> {
        let c = self.c;
        let adm: Vec<usize> = c
            .cs()
            .iter()
            .copied()
            .filter(|&i| {
                let r = self.row(i);
                r.family() == Some(ADMISSION) && self.about(r) && self.signed_by_node_or_owner(i)
            })
            .collect();
        if adm.is_empty() {
            return Vec::new();
        }
        let ids: BTreeSet<&R::Id> = adm.iter().map(|&i| self.row(i).id()).collect();
        let mut rows = adm.clone();
        rows.extend(c.cs().iter().copied().filter(|&w| {
            let wr = self.row(w);
            wr.seat_kind() == SeatKind::Withdraw && wr.target().is_some_and(|t| ids.contains(t))
        }));
        let owner = seat::live_owner(c, self.law, self.spec, &self.node);
        let mut owner_keys: BTreeSet<R::Key> = BTreeSet::new();
        if let Some(o) = &owner {
            owner_keys.extend(seat::person_keys(c, self.law, self.spec, o));
            owner_keys.insert(o.clone());
        }
        let live = owner.as_ref().and_then(|_| seat::live_binding(c, self.law, self.spec, &self.node));
        let node = self.node.clone();
        let whole = |k: &R::Key| -> Option<R::Key> {
            let p = self.base(k).now.clone();
            if p.len() == 1 {
                p.into_iter().next()
            } else {
                None
            }
        };
        let same_person = |x: &R::Key, y: &R::Key| whole(x).is_some() && whole(x) == whole(y);
        let same_author = |x: &R::Key, y: &R::Key| x == y || same_person(x, y);
        let not_affiliation = |_: &R::Key| true;
        let no_pair = |_: &R::Key, _: &R::Key| -> Option<R::Id> { None };
        let no_owner = |_: &R::Id, _: &R::Key| -> Option<(R::Key, BTreeSet<R::Id>)> { None };
        let no_key = |_: &R::Key| false;
        let no_id = |_: &R::Id| false;
        let who = Parties {
            not_affiliation: &not_affiliation,
            same_person: &same_person,
            same_author: &same_author,
            proxy_live: &no_pair,
            delegate_live: &no_pair,
            owner_recovery: &no_pair,
            owner_at_head: &no_owner,
            competing: &no_key,
            kept: &no_id,
        };
        let value = |r: &R| {
            let mut v: Vec<R::Key> = r.peers().to_vec();
            v.sort();
            v
        };
        let got = config::config_value::<R, u8, Vec<R::Key>>(
            c,
            &rows,
            &0u8,
            |_| Some(0u8),
            |r| r.seat_kind() == SeatKind::Withdraw,
            |r| r.seat_kind() == SeatKind::Withdraw,
            |_| alloc::vec![node.clone()],
            &who,
            |_| None,
            &value,
            |a, b| b == &self.node && owner_keys.contains(a),
            head_of::<R>,
            |o, n| match &live {
                Some((lo, ids)) if lo == o && n == &self.node => ids.clone(),
                _ => BTreeSet::new(),
            },
        );
        let ConfigValue::Value(peers) = got else { return Vec::new() };
        // the row that speaks it: of those that state this set, the one no other of them has in its past
        let cands: Vec<usize> = adm.iter().copied().filter(|&i| value(self.row(i)) == peers).collect();
        let speaker = cands
            .iter()
            .copied()
            .filter(|&i| !cands.iter().any(|&j| j != i && c.g.in_past(i, j)))
            .map(|i| self.row(i).id().clone())
            .min();
        match speaker {
            Some(id) => peers.into_iter().map(|p| (id.clone(), p)).collect(),
            None => Vec::new(),
        }
    }

    // ---- from the peer (1.2) ----------------------------------------------------------------------------------------------
    // key `k`, as it signs row `ri`, is P's
    fn peer_of_signer(&self, ri: usize, k: &R::Key, p: &R::Key, own: bool) -> Peer<R::Id, R::Key, R::Digest> {
        if self.is(ri, k, p) {
            return Peer::Yes;
        }
        match &self.facts.room_keys {
            Some(map) => match map.get(k) {
                Some(RoomKey::Unread) => return Peer::Wait(WaitOn::Row(self.row(ri).id().clone())),
                Some(RoomKey::Person(q)) if self.is(ri, q, p) => return Peer::Yes,
                _ => {}
            },
            None => {
                // not supplied: a key the rows place neither as someone's own device nor as a node may be a room key of the peer's
                let placed = self.n_keys.contains(k)
                    || self.base(k).selfish
                    || !self.owners_at(ri, k, own).is_empty()
                    || !self.owners_all(k).is_empty();
                if !placed {
                    return Peer::Wait(WaitOn::RoomKeys);
                }
            }
        }
        let owners = self.owners_at(ri, k, own);
        let ours = owners.iter().any(|o| self.is(ri, o, p));
        let whole = self.owners_all(k);
        let wours = whole.iter().any(|o| self.is(ri, o, p));
        if whole.len() == 1 && wours {
            return Peer::Yes;
        }
        if whole.len() >= 2 && wours {
            return Peer::Wait(WaitOn::Row(self.row(ri).id().clone()));
        }
        if owners.len() == 1 && ours {
            return Peer::Yes;
        }
        if owners.len() >= 2 && ours {
            return Peer::Wait(WaitOn::Row(self.row(ri).id().clone()));
        }
        Peer::No
    }

    // every live owner of key `k` is a refused peer's: the wait of 1.2 is none, the row is from a refused peer either way
    fn owners_refused(&self, ri: usize, k: &R::Key, peers: &BTreeSet<R::Key>) -> bool {
        let mut owners: BTreeSet<R::Key> = self.owners_at(ri, k, true).iter().cloned().collect();
        owners.extend(self.owners_all(k).iter().cloned());
        owners.len() >= 2 && owners.iter().all(|o| peers.iter().any(|q| self.is(ri, o, q)))
    }

    // ---- a request ---------------------------------------------------------------------------------------------------------
    // a row addressed to N's person that asks: a proposal naming its person, or an owner-binding whose `for_key` names it
    fn request(&self, ri: usize) -> Rq<R::Id, R::Key, R::Digest> {
        let r = self.row(ri);
        if r.seat_kind() == SeatKind::Offer && r.scope().is_some_and(|w| w.as_ref() == "owner") {
            return if r.for_key().is_some_and(|k| self.n_keys.contains(k)) { Rq::Yes } else { Rq::No };
        }
        if r.seat_kind() != SeatKind::Proposal {
            return Rq::No;
        }
        let mut pend: Option<WaitOf<R>> = None;
        for k in r.to() {
            if self.n_keys.contains(k) {
                return Rq::Yes;
            }
            let b = self.base(k);
            if b.selfish {
                continue; // a key of a person's own roster that is not N's person's: someone else's
            }
            let Some(Obj::Row(room)) = r.obj() else {
                // it states no group: malformed, or an adapter that could not read it; never "no request"
                pend = pend.or(Some(WaitOn::Row(r.id().clone())));
                continue;
            };
            let Some(gi) = self.c.g.idx(&room) else {
                // its founding row is not held: private or public cannot be told
                pend = pend.or(Some(WaitOn::Row(room)));
                continue;
            };
            if !self.row(gi).private_room() {
                continue; // a public room names persons: not N's person's
            }
            if !self.facts.voices.contains_key(&room) {
                pend = pend.or(Some(WaitOn::Voice(room)));
            } else if !b.voiced {
                pend = pend.or(Some(WaitOn::VoiceKey(k.clone())));
            } // a held voice that is not the bound one: someone else's
        }
        match pend {
            Some(w) => Rq::Wait(w),
            None => Rq::No,
        }
    }

    // ---- the lines of 1.3 ----------------------------------------------------------------------------------------------------
    // 1: a row of a room both are in
    fn line_room(&self, ri: usize) -> Result<Line, WaitOf<R>> {
        let r = self.row(ri);
        let Some(room) = r.row_room() else { return Ok(Line::No) };
        let m = match seat::members_at_row(self.c, self.law, self.spec, r.id(), &room) {
            Ok(m) => m,
            Err(Wait(x)) => return Err(WaitOn::Row(x)),
        };
        if !m.contains(r.signer()) {
            let mine = self.persons(ri, r.signer());
            if !m.iter().any(|x| !self.persons(ri, x).is_disjoint(&mine)) {
                return Ok(Line::No);
            }
        }
        Ok(if self.n_keys.iter().any(|k| m.contains(k)) { Line::Yes } else { Line::No })
    }

    // 2: the row ends something the node holds
    fn line_ends(&self, ri: usize) -> Line {
        let c = self.c;
        let r = self.row(ri);
        let held = |t: Option<&R::Id>| t.is_some_and(|t| c.g.idx(t).is_some());
        let ends = match r.seat_kind() {
            SeatKind::Withdraw => held(r.target()),
            SeatKind::Unseat => c.cs().iter().any(|&q| {
                let qr = c.g.row(q);
                qr.seat_kind() == SeatKind::Offer
                    && qr.obj() == r.obj()
                    && qr.scope() == r.scope()
                    && qr.to().iter().any(|k| r.to().contains(k))
            }),
            _ => match r.key_revocation() {
                Some(k) => {
                    r.head().iter().any(|h| held(Some(h)))
                        || c.cs().iter().any(|&q| c.g.row(q).record().is_some_and(|x| x.key == k))
                }
                None => r.family().is_some_and(|f| END_FAMILIES.contains(&f)) && held(r.target()),
            },
        };
        if ends {
            Line::Yes
        } else {
            Line::No
        }
    }

    // 3: a key record or a roster row of P or of a node P owns
    fn line_keyrec_roster(&self, ri: usize, p: &R::Key) -> bool {
        let r = self.row(ri);
        if let Some(rec) = r.record() {
            if matches!(self.peer_of_signer(ri, rec.key, p, false), Peer::Yes) {
                return true;
            }
        }
        if matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat | SeatKind::Accept)
            && r.scope().is_none_or(|w| w.as_ref() != "owner")
        {
            match r.obj() {
                Some(Obj::Row(g)) => {
                    if let Some(gi) = self.c.g.idx(&g) {
                        let gr = self.row(gi);
                        if seat::roster_sort(self.law, self.c, gr) != RosterSort::Other && gr.signer() == p {
                            return true;
                        }
                    }
                }
                Some(Obj::Key(g)) if &g == p || matches!(self.peer_of_signer(ri, &g, p, false), Peer::Yes) => {
                    return true;
                }
                Some(Obj::Key(_)) | None => {}
            }
        }
        false
    }

    // 4: an owner-binding of P or of a node P owns, and no request to N's person
    fn line_binding(&self, ri: usize, p: &R::Key) -> Result<bool, WaitOf<R>> {
        let r = self.row(ri);
        if !(r.seat_kind() == SeatKind::Offer && r.scope().is_some_and(|w| w.as_ref() == "owner")) {
            return Ok(false);
        }
        match self.request(ri) {
            Rq::Wait(w) => return Err(w),
            Rq::Yes => return Ok(false),
            Rq::No => {}
        }
        let signed = seat::signers(r);
        let seats = self.seats();
        let mut author: Option<R::Key> = None;
        for k in r.to().iter().filter(|k| signed.contains(*k)) {
            if let Some(a) = seats.binding_author(r.id(), k) {
                author = Some(a);
            }
        }
        if author.is_some_and(|a| self.is(ri, &a, p)) {
            return Ok(true);
        }
        Ok(match r.obj() {
            Some(Obj::Key(n)) => matches!(self.peer_of_signer(ri, &n, p, false), Peer::Yes),
            _ => false,
        })
    }

    // 5: a row the node holds names this row, and this row is no request
    fn line_named(&self, ri: usize) -> Result<bool, WaitOf<R>> {
        match self.request(ri) {
            Rq::Wait(w) => return Err(w),
            Rq::Yes => return Ok(false),
            Rq::No => {}
        }
        if self.cache.borrow().namers.is_none() {
            let mut m: BTreeMap<usize, Vec<usize>> = BTreeMap::new();
            for h in self.c.cs().iter().copied() {
                for n in self.row(h).names() {
                    if let Some(ni) = self.c.g.idx(n) {
                        m.entry(ni).or_default().push(h);
                    }
                }
            }
            self.cache.borrow_mut().namers = Some(m);
        }
        let hs: Vec<usize> = self.cache.borrow().namers.as_ref().and_then(|m| m.get(&ri).cloned()).unwrap_or_default();
        Ok(hs.into_iter().any(|h| h != ri && matches!(self.take_at(h), Take::Taken)))
    }

    // ---- the answer ---------------------------------------------------------------------------------------------------------
    /// Does the node take row `id`.
    pub fn take(&self, id: &R::Id) -> TakeOf<R> {
        match self.c.g.idx(id) {
            Some(i) if self.c.concluded(i) => self.take_at(i),
            _ => Take::Waits(WaitOn::Row(id.clone())),
        }
    }

    fn take_at(&self, ri: usize) -> TakeOf<R> {
        if self.refusals.is_empty() {
            return Take::Taken;
        }
        if let Some(t) = self.cache.borrow().memo.get(&ri) {
            return t.clone();
        }
        let t = self.take_row(ri);
        self.cache.borrow_mut().memo.insert(ri, t.clone());
        t
    }

    fn take_row(&self, ri: usize) -> TakeOf<R> {
        let r = self.row(ri);
        let s = r.signer();
        let peers: BTreeSet<R::Key> = self.refusals.iter().map(|x| x.1.clone()).collect();
        // the peers the row is from, and those it may be from (a wait)
        let mut froms: Vec<R::Key> = Vec::new();
        let mut waits: Vec<(R::Key, WaitOf<R>)> = Vec::new();
        for p in &peers {
            match self.peer_of_signer(ri, s, p, true) {
                Peer::Yes => froms.push(p.clone()),
                Peer::Wait(w) => waits.push((p.clone(), w)),
                Peer::No => {}
            }
        }
        if !waits.is_empty() && self.owners_refused(ri, s, &peers) {
            froms.extend(waits.drain(..).map(|x| x.0));
            froms.sort();
        }
        if froms.is_empty() && waits.is_empty() {
            return Take::Taken;
        }
        // the lines independent of the peer; a line that waits and no line that takes makes the row wait, never not taken
        let mut first_wait: Option<WaitOf<R>> = None;
        match self.line_room(ri) {
            Ok(Line::Yes) => return Take::Taken,
            Ok(Line::No) => {}
            Err(w) => first_wait = Some(w),
        }
        if self.line_ends(ri) == Line::Yes {
            return Take::Taken;
        }
        match self.line_named(ri) {
            Ok(true) => return Take::Taken,
            Ok(false) => {}
            Err(w) => first_wait = first_wait.or(Some(w)),
        }
        let mut pend: Option<WaitOf<R>> = None;
        let mut excused = |p: &R::Key| -> bool {
            if self.line_keyrec_roster(ri, p) {
                return true;
            }
            match self.line_binding(ri, p) {
                Ok(b) => b,
                Err(w) => {
                    pend = pend.take().or(Some(w));
                    false
                }
            }
        };
        let open_from: Vec<R::Key> = froms.iter().filter(|p| !excused(p)).cloned().collect();
        let open_wait: Vec<&(R::Key, WaitOf<R>)> = waits.iter().filter(|(p, _)| !excused(p)).collect();
        if open_from.is_empty() && open_wait.is_empty() {
            return Take::Taken;
        }
        if let Some(w) = first_wait.or(pend) {
            return Take::Waits(w);
        }
        if let Some(p) = open_from.iter().min() {
            let id = self.refusals.iter().filter(|x| &x.1 == p).map(|x| x.0.clone()).min();
            if let Some(id) = id {
                return Take::NotTaken(id);
            }
        }
        match open_wait.first() {
            Some((_, w)) => Take::Waits(w.clone()),
            None => Take::Taken,
        }
    }

    /// Whether bytes with this digest are served: refused only where every row that commits to them is not taken.
    pub fn bytes(&self, digest: &R::Digest) -> Bytes<R::Id, R::Key, R::Digest> {
        let mut rows: Vec<usize> =
            self.c.cs().iter().copied().filter(|&i| self.row(i).commits().contains(digest)).collect();
        if rows.is_empty() {
            return Bytes::Waits(WaitOn::Commit(digest.clone()));
        }
        rows.sort_by(|&a, &b| self.row(a).id().cmp(self.row(b).id()));
        let got: Vec<TakeOf<R>> = rows.iter().map(|&i| self.take_at(i)).collect();
        if got.iter().any(|g| matches!(g, Take::Taken)) {
            return Bytes::Taken;
        }
        if let Some(w) = got.iter().filter_map(|g| if let Take::Waits(w) = g { Some(w) } else { None }).min() {
            return Bytes::Waits(w.clone());
        }
        match got.iter().filter_map(|g| if let Take::NotTaken(i) = g { Some(i) } else { None }).min() {
            Some(i) => Bytes::Refused(i.clone()),
            None => Bytes::Waits(WaitOn::Commit(digest.clone())),
        }
    }

    fn refusal_of(&self, person: &R::Key) -> Option<R::Id> {
        self.refusals.iter().filter(|x| &x.1 == person).map(|x| x.0.clone()).min()
    }

    /// Whether a room key is returned to a sealed invitation that makes this claim (the same fact as 1.2's room-key binding).
    pub fn room_key(&self, claim: &Claim<R::Key>) -> RoomKeyAnswer<R::Id> {
        match claim {
            Claim::Unread => RoomKeyAnswer::WaitsOnClaim,
            Claim::Nobody => RoomKeyAnswer::Returns,
            Claim::Person(p) => match self.refusal_of(p) {
                Some(i) => RoomKeyAnswer::Refuses(i),
                None => RoomKeyAnswer::Returns,
            },
        }
    }

    /// Whether a yes to be shown an address, given to `person` by the node's person (a fact on its devices, no row), stands: it
    /// ends while the node refuses `person`.
    pub fn yes(&self, person: &R::Key) -> Yes<R::Id> {
        match self.refusal_of(person) {
            Some(i) => Yes::Ended(i),
            None => Yes::Stands,
        }
    }
}
