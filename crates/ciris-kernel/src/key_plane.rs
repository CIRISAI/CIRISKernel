//! What a node hands and takes on the key plane (rules page `models/causal_kernel/KEY_PLANE.md`, model `key_plane.py`, check
//! `check_key_plane.py`; CC 5.2 "What moves to a peer", CC 5.4.6 "Who carries what", CC 2.4, CC 3.3.6.4, CC 2.6.1.10, CC 2.6.1.11).
//!
//! One function for each question, each asked of the rows and of the facts a host states. Nothing here works out again what another
//! function answers: the host asks [`crate::seat::live_owner`], [`crate::seat::nodes_of`], [`crate::audience::PersonsOf`],
//! [`crate::audience::place`], [`crate::root::Root::counted`], [`crate::seat::device_list_owed`], [`crate::copy::withdrawn_by`] and
//! [`crate::audience::receives`], and states the answers.
//!
//! | question | function |
//! |---|---|
//! | which identities' rows a node requires (A53) | [`required_identities`], and [`required_row`], the one answer [`crate::copy::Readings::required`] reads |
//! | does a key-plane row move unasked, offered or applied (B15, B17) | [`moves_unasked`] |
//! | does the signer of a row that moved join the required set (B18) | [`signer_joins`], [`moved_closure`] |
//! | which rows are handed first on a new link, in which order (A59, B48) | [`first_frame`] |
//! | which persons' device lists this store lacks rows of (B47) | [`lists_missing`] |
//! | which held rows want a disclosure set (B30) | [`wants_disclosure_set`] |
//!
//! **A host's `required`.** `Readings::required` is a closure the caller hands in; it is unchanged. A host fills it with
//! `&|row| key_plane::required_row(row, &req)` where `req` is [`required_identities`] of its own node, so that the hold decision of
//! [`crate::copy::route`] for a node and the offer of [`moves_unasked`] read one required set.
//!
//! **A wait is not a no.** A placement that waits on a row ([`Unasked::Wait`]), a row that states no scope and waits on a bundle
//! ([`Unasked::WaitBundle`]), a withdrawal that cannot be read yet ([`SetWant::Wait`]) conclude nothing: no refusal, and the host asks
//! again when the row arrives. A row that is placed for everyone and required by nobody ([`Unasked::NotRequired`]) is no refusal either:
//! it waits on a pull, and it comes again when the required set grows ([`moved_closure`]).
//!
//! **Bounds of a host.** A count or byte limit of a buffer, the number of signers taken, the cut of a first frame are resources of the
//! host and are its facts: the answers here are whole lists, ordered, and the host cuts them (a cut of a frame MUST NOT drop a rank 0
//! item for a rank 1 item: the list is cut at the first group that does not fit). No number of the text is read by this module.
//!
//! **Time.** No function here reads an instant, and none reads the order in which rows arrived.
//!
//! **Refusal tokens.** None is served: these answers are waits and no-mores. A row whose placement the table refuses carries the word
//! [`crate::audience::Refusal::as_str`] gives (or `undecided`).

use crate::audience::{self, Audience, AudienceRow, PersonsOf, Placed, Placement};
use crate::Wait;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// The families of the key plane (K2, derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may
/// overturn it, #328): the three families of CC 2.4, the key record, the occurrence and the revocation. An owner-binding and
/// `identity:canonical_binding` are not of it and are left to their own audience.
pub const KEY_PLANE_FAMILIES: &[&str] =
    &["key:record", "identity:occurrence", "key:revocation", "identity:occurrence_revocation"];

/// The families of a revocation on the key plane: a key's and an occurrence's.
pub const REVOCATIONS: &[&str] = &["key:revocation", "identity:occurrence_revocation"];

/// The pattern of a halt row (rank 0 of the first frame), the name [`audience::family_of`] gives it.
pub const HALT_FAMILY: &str = "accord:invoke:constitutional:{halt_id}";

/// A row of the key plane: one of the three [`KEY_PLANE_FAMILIES`]; a family name is read by its first two segments
/// (`key:record:v1` is `key:record`). No prefix is read.
pub fn on_key_plane(family: &str) -> bool {
    let mut it = family.splitn(3, ':');
    let (Some(a), Some(b)) = (it.next(), it.next()) else { return false };
    KEY_PLANE_FAMILIES.iter().any(|f| f.split_once(':').is_some_and(|(x, y)| x == a && y == b))
}

/// A revocation of the key plane ([`REVOCATIONS`]).
pub fn is_revocation(family: &str) -> bool {
    REVOCATIONS.contains(&family)
}

/// What the peer holds of keys (K3): a value the host MUST state. [`PeerHolds::Unknown`] is "not known" and requires every revocation, as before K3;
/// [`PeerHolds::Keys`] narrows a revocation to the keys of which the peer holds the key's record, a row the key signed, or a row that names it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum PeerHolds<K> {
    /// Not known: every revocation is required of the peer.
    Unknown,
    /// Known: the keys the peer holds something of. Empty, no revocation is required of it.
    Keys(BTreeSet<K>),
}

impl<K: Ord> PeerHolds<K> {
    /// The peer holds something of the key, or it is not known what it holds (so the key's revocation is required).
    pub fn requires(&self, k: &K) -> bool {
        match self {
            PeerHolds::Unknown => true,
            PeerHolds::Keys(s) => s.contains(k),
        }
    }
}

/// The identities whose rows a node requires: the PEOPLE (the persons a key acts for) and the KEYS (the node, its live owner, and the
/// persons' live keys and nodes). A row that names one of them is required ([`required_row`]). `holds` is a fact about the peer (K3) the host
/// MUST state ([`PeerHolds`]): a revocation is required only of a peer that holds the key it revokes, or of every peer where what it holds is not
/// known. [`required_identities`] takes it; [`moved_closure`] adds to a known set what the rows it moves show, and never to an unknown one.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Required<K> {
    /// The persons.
    pub people: BTreeSet<K>,
    /// The live keys of the person's list, and the node's live owner: each with its record and its occurrence (CC 5.2, rc27).
    pub keys: BTreeSet<K>,
    /// The nodes with a live owner-binding to the person, and the node itself: each with its record and its binding. Neither set holds the other.
    pub nodes: BTreeSet<K>,
    /// What the peer holds of keys (K3).
    pub holds: PeerHolds<K>,
}

impl<K: Ord + Clone> Required<K> {
    /// The identity is one of the people or of the keys.
    pub fn knows(&self, k: &K) -> bool {
        self.people.contains(k) || self.keys.contains(k) || self.nodes.contains(k)
    }
}

/// The seat readings a node's required identities are read through, each an answer of the function named.
pub struct SeatReadings<'a, K> {
    /// A node's live owner: [`crate::seat::live_owner`].
    pub owner_of: &'a dyn Fn(&K) -> Option<K>,
    /// The person a key counts as, and a person's live keys ([`audience::PersonsOf`]).
    pub person: &'a PersonsOf<'a, K>,
    /// A person's live nodes: [`crate::seat::nodes_of`].
    pub nodes_of: &'a dyn Fn(&K) -> BTreeSet<K>,
}

/// Which identities' rows `node` requires (A53): itself, its live owner, the person its key acts for and the person its owner acts for,
/// and those persons' live devices (their live keys and their nodes). The one answer [`required_row`] reads; a host no longer hands in its
/// own. `key_plane.py`'s `required_identities`.
pub fn required_identities<K: Ord + Clone>(node: &K, s: &SeatReadings<'_, K>, holds: PeerHolds<K>) -> Required<K> {
    let owner = (s.owner_of)(node);
    let mut persons: Vec<K> = Vec::new();
    if let Some(p) = (s.person.voice)(node) {
        persons.push(p);
    }
    if let Some(q) = owner.as_ref().and_then(|o| (s.person.voice)(o)) {
        if !persons.contains(&q) {
            persons.push(q);
        }
    }
    // CC 5.2 (rc27, ed3a58d3): "For a node's own person two sets of keys are required, and neither holds the other. One is the live keys of the person's list,
    // each with its record and its occurrence. The other is the nodes with a live owner-binding to that person, each with its record and its binding."
    let mut keys: BTreeSet<K> = BTreeSet::new();
    let mut nodes: BTreeSet<K> = BTreeSet::new();
    nodes.insert(node.clone());
    if let Some(o) = owner {
        keys.insert(o);
    }
    for p in &persons {
        keys.extend((s.person.keys)(p));
        nodes.extend((s.nodes_of)(p));
    }
    for p in &persons {
        keys.remove(p);
        nodes.remove(p);
    }
    Required { people: persons.into_iter().collect(), keys, nodes, holds }
}

/// A row that is required for a node with this required set: of the key plane, and a revocation or naming one of its identities. Any other
/// row is left to its audience. This is what [`crate::copy::Readings::required`] reads. `key_plane.py`'s `required_row`.
pub fn required_row<R: AudienceRow>(row: &R, req: &Required<R::Key>) -> bool {
    let fam = row.family();
    if !on_key_plane(fam) {
        // K8 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): the node's required set holds,
        // for its own person's nodes, each one's record and binding. An owner-binding is off the key plane (K2) and still required where it names one.
        return crate::seat::owner_binding(fam) && row.named().iter().any(|n| req.nodes.contains(n));
    }
    if is_revocation(fam) {
        // K3: only where the peer holds the key's record, a row the key signed, or a row that names it
        return row.named().iter().any(|n| req.holds.requires(n));
    }
    // the record of a list key or a node; the occurrence of a list key (a node's is no row of its required set): neither set holds the other
    if fam == "identity:occurrence" || fam.starts_with("identity:occurrence:") {
        return row.named().iter().any(|n| req.people.contains(n) || req.keys.contains(n));
    }
    row.named().iter().any(|n| req.knows(n))
}

/// The peer a row is offered to (or the node that applies it).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Peer {
    /// A serve seat: the seats keep the commons among themselves (CC 5.2).
    ServeSeat,
    /// Any other node.
    Other,
}

/// Why a key-plane row moves unasked.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Basis {
    /// To a serve seat.
    ServeSeat,
    /// A revocation required of a peer that holds the key it revokes (K3).
    Revocation,
    /// The peer asked for it.
    Asked,
    /// It names an identity the node requires ([`required_row`]).
    Required,
}

impl Basis {
    /// The basis's word in the model and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            Basis::ServeSeat => "serve_seat",
            Basis::Revocation => "revocation",
            Basis::Asked => "asked",
            Basis::Required => "required",
        }
    }
}

/// Why a row is no answer of [`moves_unasked`]: the audience's.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why {
    /// Off the key plane.
    OffPlane,
    /// Placed for keys, not for everyone: [`crate::copy::route`] decides.
    Audience,
}

/// Whether a key-plane row moves without being asked.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Unasked<I> {
    /// It moves, offered or applied.
    Moves(Basis),
    /// Placed for everyone and required by nobody: it waits on a pull. No refusal, no finding about the signer.
    NotRequired,
    /// Not this answer's: ask [`crate::copy::route`].
    ByAudience(Why),
    /// The placement waits on a row not held.
    Wait(Wait<I>),
    /// The row states no scope and waits on a genesis bundle that names it (CC 2.6.1.4).
    WaitBundle,
    /// The row has no placement: the word of [`audience::Refusal::as_str`] or `undecided`.
    Unplaced(&'static str),
}

/// Whether the key-plane row `row`, placed as `placed` says, moves to (or is applied from) a peer without being asked (B15, B17): offered by
/// a sender that asks it for the peer's required set `req`, applied by a receiver that asks it for its own. `asked`: the peer asked for the
/// row. A serve seat is offered the commons whole; another node only what is a revocation, asked for or required. `key_plane.py`'s
/// `moves_unasked`.
pub fn moves_unasked<R: AudienceRow>(
    row: &R,
    placed: &Placed<R::Id, R::Key>,
    peer: Peer,
    req: &Required<R::Key>,
    asked: bool,
) -> Unasked<R::Id> {
    let fam = row.family();
    if !on_key_plane(fam) {
        return Unasked::ByAudience(Why::OffPlane);
    }
    match placed {
        Placed::Placed(_, Audience::Keys(_)) => return Unasked::ByAudience(Why::Audience),
        Placed::Wait(w) => return Unasked::Wait(w.clone()),
        Placed::WaitBundle => return Unasked::WaitBundle,
        Placed::Undecided(_) => return Unasked::Unplaced("undecided"),
        Placed::Refused(r) => return Unasked::Unplaced(r.as_str()),
        Placed::Placed(_, Audience::Everyone) => {}
    }
    if peer == Peer::ServeSeat {
        return Unasked::Moves(Basis::ServeSeat);
    }
    if asked {
        return Unasked::Moves(Basis::Asked);
    }
    if required_row(row, req) {
        return Unasked::Moves(if is_revocation(fam) { Basis::Revocation } else { Basis::Required });
    }
    Unasked::NotRequired
}

/// The identities that join the required set because `row` moved (B18, K5): its signer, so that the signer's key record and the rows that
/// seat that key are then handed or taken where the row's admission reads them. A party the row names does not join: only the rows the
/// row's own admission reads move with it, never that party's rows at large (K5, derived by the Constitution's session, 2027-01-02,
/// CIRISConstitution#338; the steward may overturn it, #328). One already required is not added. `key_plane.py`'s `signer_joins`.
pub fn signer_joins<R: AudienceRow>(row: &R, req: &Required<R::Key>) -> Vec<R::Key> {
    if req.knows(row.signer()) {
        return Vec::new();
    }
    alloc::vec![row.signer().clone()]
}

/// The rows of `rows` that move to a peer, and the required set once they have, where every row that moves brings its signer and named
/// parties ([`signer_joins`]) and every row is asked again until none changes. The answer is the same in every arrival order of `rows`.
/// `placed` is the row's placement ([`audience::place`]); `asked` says whether the peer asked for the row. `key_plane.py`'s `moved_closure`.
pub fn moved_closure<R: AudienceRow>(
    rows: &[R],
    placed: &dyn Fn(&R) -> Placed<R::Id, R::Key>,
    peer: Peer,
    req: &Required<R::Key>,
    asked: &dyn Fn(&R::Id) -> bool,
) -> (BTreeSet<R::Id>, Required<R::Key>) {
    let mut req = req.clone();
    let mut moved: BTreeSet<R::Id> = BTreeSet::new();
    loop {
        let mut changed = false;
        for r in rows {
            if moved.contains(r.id()) {
                continue;
            }
            if !matches!(moves_unasked(r, &placed(r), peer, &req, asked(r.id())), Unasked::Moves(_)) {
                continue;
            }
            moved.insert(r.id().clone());
            for k in signer_joins(r, &req) {
                req.keys.insert(k);
            }
            // the peer now holds a row this row's signer signed and a row that names what it names (K3)
            if let PeerHolds::Keys(h) = &mut req.holds {
                h.insert(r.signer().clone());
                h.extend(r.named().iter().cloned());
            }
            changed = true;
        }
        if !changed {
            break;
        }
    }
    (moved, req)
}

/// What a cited row is, as the host reads its shape.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CiteShape {
    /// A key record (`key:record`).
    Record,
    /// A seat's binding (an occurrence that carries a route).
    Binding,
    /// Any other row.
    Other,
}

/// A row a bundle cites (`refs.also.cites`).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Cite<I> {
    /// The row.
    pub id: I,
    /// Its shape.
    pub shape: CiteShape,
}

/// An object or a row a store holds, as [`first_frame`] reads it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Held<'a, I> {
    /// A genesis bundle. `counts`: [`crate::root::Root::counted`] is `Ok` (a bundle held short of its count concludes nothing).
    Bundle {
        /// The bundle.
        id: I,
        /// Whether it counts here.
        counts: bool,
        /// The bundles it extends (`refs.prev`, `refs.further_prev`).
        prev: Vec<I>,
        /// The rows it cites.
        cites: Vec<Cite<I>>,
    },
    /// A row.
    Row {
        /// The row.
        id: I,
        /// Its concrete family name.
        family: &'a str,
        /// The rows it names.
        names: Vec<I>,
    },
}

/// What an item of the first frame is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// A counted bundle.
    Bundle,
    /// A halt row.
    Halt,
    /// A key record a bundle cites.
    Record,
    /// A binding a bundle cites.
    Binding,
    /// Any other accord row.
    Accord,
}

impl Kind {
    /// The kind's word in the model and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            Kind::Bundle => "bundle",
            Kind::Halt => "halt",
            Kind::Record => "record",
            Kind::Binding => "binding",
            Kind::Accord => "accord",
        }
    }
}

/// One item of the first frame.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Handed<I> {
    /// The row or bundle.
    pub id: I,
    /// What it is.
    pub kind: Kind,
    /// 0 for a counted bundle and a halt row, 1 for the rest.
    pub rank: u8,
}

/// Why a held item is not in the first frame.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum LeftOut {
    /// A bundle whose count is not met.
    Uncounted,
    /// A cited row that is neither a record nor a binding.
    CitedOther,
    /// A row of no accord family.
    NotAccord,
}

impl LeftOut {
    /// The word in the model and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            LeftOut::Uncounted => "uncounted",
            LeftOut::CitedOther => "cited_other",
            LeftOut::NotAccord => "not_accord",
        }
    }
}

/// The first frame of a new link.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Frame<I> {
    /// The items in rank order. The host cuts this list, never dropping a rank 0 item for a rank 1 item.
    pub items: Vec<Handed<I>>,
    /// What is held and left out, by id then reason.
    pub left_out: Vec<(I, LeftOut)>,
}

/// An accord row a stranger carries (CC 5.4.6): a family of [`crate::copy::STRANGER_CARRIES`] under `accord:`.
fn accord_row(family: &str) -> bool {
    audience::family_of(family)
        .is_some_and(|f| f.0.starts_with("accord:") && crate::copy::STRANGER_CARRIES.contains(&f.0))
}

// ids in ancestry order: one after every id of `after[id]` that is also among them; ties by id
fn ancestry<I: Ord + Clone>(ids: &[I], after: &BTreeMap<I, Vec<I>>) -> Vec<I> {
    let mut left: Vec<I> = ids.to_vec();
    left.sort();
    left.dedup();
    let mut out = Vec::with_capacity(left.len());
    while !left.is_empty() {
        let pick = left
            .iter()
            .position(|i| !after.get(i).is_some_and(|a| a.iter().any(|x| x != i && left.contains(x))))
            .unwrap_or(0);
        out.push(left.remove(pick));
    }
    out
}

/// The rows handed first on a new link, in rank order (A59, B48). Rank 0: the counted bundles in ancestry order, then the halt rows in
/// ancestry order. Rank 1: for each counted bundle in that order the key records it cites then the bindings it cites (a row cited twice
/// once, at its first), then the other accord rows in ancestry order. Ties by id; never by an instant or by arrival. A bundle whose count is
/// not met is left out and so are the rows only it cites; a cited row that is neither a record nor a binding is left out, and so is a row of
/// no accord family. The set is the text's (CC 5.4.6, CC 2.6.1.11); the rank and the order are Persist's (`ask/accord.rs`), as built, the text
/// does not say. The cut to a count or a byte bound is the host's. `key_plane.py`'s `first_frame`.
pub fn first_frame<I: Ord + Clone>(held: &[Held<'_, I>]) -> Frame<I> {
    let mut left_out: Vec<(I, LeftOut)> = Vec::new();
    let mut prev: BTreeMap<I, Vec<I>> = BTreeMap::new();
    let mut counted: BTreeMap<I, &Vec<Cite<I>>> = BTreeMap::new();
    let mut ids: Vec<I> = Vec::new();
    for h in held {
        if let Held::Bundle { id, counts, prev: p, cites } = h {
            if *counts {
                prev.insert(id.clone(), p.clone());
                counted.insert(id.clone(), cites);
                ids.push(id.clone());
            } else {
                left_out.push((id.clone(), LeftOut::Uncounted));
            }
        }
    }
    let order = ancestry(&ids, &prev);
    let mut halts: Vec<I> = Vec::new();
    let mut others: Vec<I> = Vec::new();
    let mut names: BTreeMap<I, Vec<I>> = BTreeMap::new();
    for h in held {
        if let Held::Row { id, family, names: n } = h {
            if !accord_row(family) {
                left_out.push((id.clone(), LeftOut::NotAccord));
                continue;
            }
            names.insert(id.clone(), n.clone());
            if audience::family_of(family).is_some_and(|f| f.0 == HALT_FAMILY) {
                halts.push(id.clone());
            } else {
                others.push(id.clone());
            }
        }
    }
    let mut items: Vec<Handed<I>> =
        order.iter().map(|i| Handed { id: i.clone(), kind: Kind::Bundle, rank: 0 }).collect();
    items.extend(ancestry(&halts, &names).into_iter().map(|i| Handed { id: i, kind: Kind::Halt, rank: 0 }));
    let mut seen: BTreeSet<I> = BTreeSet::new();
    for b in &order {
        let mut cites: Vec<&Cite<I>> = counted[b].iter().collect();
        cites.sort_by(|x, y| x.id.cmp(&y.id));
        let (mut records, mut bindings) = (Vec::new(), Vec::new());
        for c in cites {
            if !seen.insert(c.id.clone()) {
                continue;
            }
            match c.shape {
                CiteShape::Record => records.push(c.id.clone()),
                CiteShape::Binding => bindings.push(c.id.clone()),
                CiteShape::Other => {
                    if !left_out.iter().any(|(i, w)| i == &c.id && *w == LeftOut::CitedOther) {
                        left_out.push((c.id.clone(), LeftOut::CitedOther));
                    }
                }
            }
        }
        items.extend(records.into_iter().map(|i| Handed { id: i, kind: Kind::Record, rank: 1 }));
        items.extend(bindings.into_iter().map(|i| Handed { id: i, kind: Kind::Binding, rank: 1 }));
    }
    items.extend(ancestry(&others, &names).into_iter().map(|i| Handed { id: i, kind: Kind::Accord, rank: 1 }));
    left_out.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.as_str().cmp(b.1.as_str())));
    Frame { items, left_out }
}

/// What a store holds of one person's device list, as [`lists_missing`] reads it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PersonList<I, K> {
    /// The person.
    pub person: K,
    /// This node holds a row signed as the person (one of their devices) that it may receive by name: a row addressed to it, a room it is
    /// in. A public row alone gives none (CC 3.3.6.4).
    pub claim: bool,
    /// The rows of the list owed, [`crate::seat::device_list_owed`] over the rows held.
    pub owed: BTreeSet<I>,
    /// The ids the owed rows name, held or not ([`crate::held::Held::lacks`] reads them).
    pub named: BTreeSet<I>,
    /// The ids this store holds.
    pub held: BTreeSet<I>,
    /// The held rows of the list that wait on a key or a record.
    pub key_wait: BTreeSet<I>,
}

/// One person whose list this store lacks rows of.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Missing<I, K> {
    /// The person.
    pub person: K,
    /// The ids to ask for: named by the owed rows and not held. In id order.
    pub lacks: Vec<I>,
    /// The owed rows held that wait on a key: nothing to ask for, they are here. In id order.
    pub waiting: Vec<I>,
}

/// The persons whose device list this store lacks rows of (B47): the receiver's side of [`crate::seat::device_list_owed`]. A person with no
/// claim is no person here; a person with nothing lacking and nothing waiting is left out. In person order. `key_plane.py`'s `lists_missing`.
pub fn lists_missing<I: Ord + Clone, K: Ord + Clone>(persons: &[PersonList<I, K>]) -> Vec<Missing<I, K>> {
    let mut ps: Vec<&PersonList<I, K>> = persons.iter().collect();
    ps.sort_by(|a, b| a.person.cmp(&b.person));
    let mut out = Vec::new();
    for p in ps {
        if !p.claim {
            continue;
        }
        let lacks: Vec<I> = p.named.difference(&p.held).cloned().collect();
        let waiting: Vec<I> = p.key_wait.intersection(&p.owed).cloned().collect();
        if !lacks.is_empty() || !waiting.is_empty() {
            out.push(Missing { person: p.person.clone(), lacks, waiting });
        }
    }
    out
}

/// What a host states of a held row for [`wants_disclosure_set`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SetFacts<'a, I, K> {
    /// The row commits to a blind digest (`redacted_claim_keys`), read from the row by the host.
    pub blind: bool,
    /// A disclosure set for the row is held.
    pub holds_set: bool,
    /// A withdrawal admitted against the row ([`crate::copy::withdrawn_by`]): `Ok(true)` one stands, `Ok(false)` none, `Err` a row to wait on.
    pub withdrawal: Result<bool, Wait<I>>,
    /// A tombstone stands against the row.
    pub tombstone: bool,
    /// The row's placement ([`audience::place`]).
    pub placed: &'a Placed<I, K>,
    /// Its audience names this node ([`audience::receives`]).
    pub receives: bool,
    /// A notice stands against the row: like a withdrawal or a tombstone, no set is presented or kept (K7; CC 2.6.1.10).
    pub notice: bool,
    /// This node is granted the set's key: at `self` and `family` the reader is the peer granted it, so that node wants the set (K7). A host that states none says `false`.
    pub granted: bool,
    /// The set's size in bytes, where the host knows it. One of [`SD_CLAIMS_MAX_BYTES`] or less comes with its row; a larger one is custody's (CC 3.1.3.3).
    pub set_bytes: Option<u64>,
}

/// A set of at most this many bytes (16 KiB) is presented beside its statement in the `sd_claims` header, on any link, to a peer who may see it (CC 2.6.1.10).
pub const SD_CLAIMS_MAX_BYTES: u64 = 16_384;

/// Whether a held row wants a disclosure set.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum SetWant<I> {
    /// It wants one: ask for it.
    Wants,
    /// The row commits to no blind digest.
    NotBlind,
    /// The set is held.
    HasSet,
    /// A withdrawal stands: no set is presented or kept.
    Withdrawn,
    /// A tombstone stands.
    Tombstoned,
    /// A notice stands against the row: no set is kept (K7).
    Noticed,
    /// The set is larger than [`SD_CLAIMS_MAX_BYTES`]: which of a cohort's nodes hold it is custody's (CC 3.1.3.3), and a node wants it only as those rows say.
    Custody,
    /// A row of `self` or a family: a set is presented only to a peer granted its key (as built, the text does not say whether this node is).
    SelfOrFamily,
    /// Its audience does not name this node: a holder that is not a reader is sent none.
    NotAudience,
    /// A withdrawal or a placement waits on a row.
    Wait(Wait<I>),
    /// The row states no scope and waits on a bundle.
    WaitBundle,
    /// The row has no placement: the word of [`audience::Refusal::as_str`] or `undecided`.
    Unplaced(&'static str),
}

/// Which held rows want a disclosure set (B30). `key_plane.py`'s `wants_disclosure_set`.
pub fn wants_disclosure_set<I: Clone, K>(f: &SetFacts<'_, I, K>) -> SetWant<I> {
    if !f.blind {
        return SetWant::NotBlind;
    }
    if f.holds_set {
        return SetWant::HasSet;
    }
    match &f.withdrawal {
        Err(w) => return SetWant::Wait(w.clone()),
        Ok(true) => return SetWant::Withdrawn,
        Ok(false) => {}
    }
    if f.tombstone {
        return SetWant::Tombstoned;
    }
    // K7 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328; CC 2.6.1.10): "A node holding a
    // withdrawal, a notice or a tombstone against the row presents no set and does not keep one presented to it": the one case where a reader keeps none
    if f.notice {
        return SetWant::Noticed;
    }
    match f.placed {
        Placed::Wait(w) => return SetWant::Wait(w.clone()),
        Placed::WaitBundle => return SetWant::WaitBundle,
        Placed::Undecided(_) => return SetWant::Unplaced("undecided"),
        Placed::Refused(r) => return SetWant::Unplaced(r.as_str()),
        // at `self` and `family` the reader is the peer granted the set's key, so that node wants it
        Placed::Placed(Placement::SelfCollective | Placement::TargetedFamily, _) if !f.granted => {
            return SetWant::SelfOrFamily
        }
        Placed::Placed(Placement::SelfCollective | Placement::TargetedFamily, _) => {}
        Placed::Placed(..) => {
            if !f.receives {
                return SetWant::NotAudience;
            }
        }
    }
    // a set of at most 16 KiB comes with its row; a larger one is custody's
    if f.set_bytes.is_some_and(|n| n > SD_CLAIMS_MAX_BYTES) {
        return SetWant::Custody;
    }
    SetWant::Wants
}
