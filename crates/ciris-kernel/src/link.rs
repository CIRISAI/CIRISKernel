//! A direct link, and showing a node's address; whether a node answers for an identity key; a dialled node; the rows a stranger needs to admit a
//! node's route row (rules page `models/causal_kernel/DIRECT_LINK.md`, model `link.py`, check `check_link.py`).
//!
//! One function for each question, and none repeats what another function of the crate answers: the host asks that function and states its answer
//! here as a fact. The refusal of a peer is [`crate::refused_peer`]'s ([`crate::refused_peer::Yes`]), a contact is [`crate::contact_end`]'s
//! ([`crate::contact_end::Contact`]), the owner of a node is [`crate::seat::live_owner`] and the nodes of an owner [`crate::seat::nodes_of`], the
//! route row in force is [`crate::route::in_force`], and **which room a room key is in is [`crate::audience::key_room_of_records`]** (question 3 has
//! no function of its own: hosts need placement's four answers and no other).
//!
//! | Question | Function |
//! |---|---|
//! | may this end show the address (A30, F06) | [`may_show_address`] |
//! | may the link go direct | [`may_go_direct`] |
//! | does this node answer for this identity key (A24) | [`answers_for`] |
//! | which room a room key is in (A25) | [`crate::audience::key_room_of_records`] |
//! | does a code dial proceed before the seal, and to what is the link keyed (A60, B41) | [`dial_before_seal`] |
//! | does a code have an owner step | [`owner_step`] |
//! | are the owner's rows admitted for the dialled node (B40) | [`owner_rows`] |
//! | the rows a stranger needs to admit a route row (F38) | [`admission_set`] |
//!
//! **A wait and a no are two answers.** Every function names the rows it waits on where a row is not yet held, and a final no never becomes a wait.
//! **The yes of a person is a fact the host states** (CC 5.4.6: "the yes is kept on that person's devices and is no row"): no function reads a
//! row to find one.
//!
//! Not decided here: dialling, closing a link, the host's stranger bucket and the size of a hello (a host's resource limit: the text gives no
//! number), whether a signature verifies (the door), and who a key's person is.

use crate::contact_end::Contact;
use crate::refused_peer::Yes;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// A reading the host makes over held rows: holds, does not hold, or waits on a row not yet held.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Read<I> {
    /// It holds.
    Holds,
    /// It does not hold (every row that could make it hold was read).
    Absent,
    /// It cannot be told until this row is held.
    Waits(I),
}

/// The yes the node's person has given to the peer's person, as the host's devices keep it (CC 5.4.6).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum YesGiven {
    /// None given.
    No,
    /// To the person: the acceptance of a contact, or an invitation to a room of two and its acceptance.
    Person,
    /// For a room: the act of allowing its members by name. It ends when that member's seat ends, unless the two are contacts.
    Room,
}

/// What the host states for [`may_show_address`].
pub struct ShowFacts<'a, I> {
    /// The yes given.
    pub yes: YesGiven,
    /// Whether the peer is a node of the node's own person (`seat::live_owner` and the persons reading).
    pub same_person: Read<I>,
    /// Whether the peer's seat in the room a room yes was given for stands.
    pub seat: Read<I>,
    /// The contact of the node's person with the peer ([`crate::contact_end::contact`]).
    pub contact: &'a Contact<I>,
    /// Whether the node refuses the peer ([`crate::refused_peer`]'s `Yes`: `Stands` is not refused).
    pub refusal: &'a Yes<I>,
}

/// What shows the address.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Ground {
    /// A node of the node's own person.
    OwnPerson,
    /// A yes to a person.
    Person,
    /// A yes for a room whose seat stands.
    Room,
    /// A yes for a room whose seat ended, and the two are contacts.
    Contact,
}

impl Ground {
    /// The model's word.
    pub fn as_str(self) -> &'static str {
        match self {
            Ground::OwnPerson => "own_person",
            Ground::Person => "person",
            Ground::Room => "room",
            Ground::Contact => "contact",
        }
    }
}

/// Why the address is not shown (the text names no token for these).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum NoShow<I> {
    /// The node refuses the peer: the row that stands.
    Refused(I),
    /// No yes is given, and the peer is of another person.
    NoYes,
    /// A yes for a room, whose seat ended, the two not contacts.
    RoomEnded,
}

/// One end's answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Show<I> {
    /// The address may be shown.
    Yes(Ground),
    /// It may not.
    No(NoShow<I>),
    /// It cannot be told until these rows are held (sorted, each once).
    Waits(Vec<I>),
}

/// Whether this node's end may show the peer its address (DIRECT_LINK.md D1-D7, D9). The refusal is read first: a refusal that stands is a no
/// whatever the yes, one that waits is a wait and never a yes. Then the grounds in this order: a node of the node's own person, a yes to a person,
/// a yes for a room (its seat standing, else the two being contacts). A ground that holds is yes whatever another waits on. A shared room is no
/// ground and is not an argument. The reference is `link.may_show_address`.
pub fn may_show_address<I: Ord + Clone>(f: &ShowFacts<'_, I>) -> Show<I> {
    match f.refusal {
        Yes::Ended(i) => return Show::No(NoShow::Refused(i.clone())),
        Yes::Waits(i) => return Show::Waits(alloc::vec![i.clone()]),
        _ => {}
    }
    let mut lacks: BTreeSet<I> = BTreeSet::new();
    let mut ground: Option<Ground> = None;
    match &f.same_person {
        Read::Holds => ground = Some(Ground::OwnPerson),
        Read::Waits(i) => {
            lacks.insert(i.clone());
        }
        Read::Absent => {}
    }
    match f.yes {
        YesGiven::No => {}
        YesGiven::Person => {
            ground.get_or_insert(Ground::Person);
        }
        YesGiven::Room => {
            if f.seat == Read::Holds {
                ground.get_or_insert(Ground::Room);
            } else if matches!(f.contact, Contact::Live(_)) {
                ground.get_or_insert(Ground::Contact);
            } else {
                if let Read::Waits(i) = &f.seat {
                    lacks.insert(i.clone());
                }
                if let Contact::Waits(i) = f.contact {
                    lacks.insert(i.clone());
                }
            }
        }
    }
    if let Some(g) = ground {
        return Show::Yes(g);
    }
    if !lacks.is_empty() {
        return Show::Waits(lacks.into_iter().collect());
    }
    Show::No(if f.yes == YesGiven::Room { NoShow::RoomEnded } else { NoShow::NoYes })
}

/// Which end said no.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum End {
    /// This node's.
    Mine,
    /// The peer's.
    Theirs,
}

/// Whether the link goes direct.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Link<I> {
    /// Both ends said yes.
    Direct,
    /// The link stays on its forwarder: the end that said no.
    Forwarder(End),
    /// It cannot be told until these rows are held (sorted, each once; empty where only the peer's end is not yet stated).
    Waits(Vec<I>),
}

/// Whether the link goes direct (D8): only where this end and the peer's end both say yes. A no of either end keeps it on its forwarder (this end
/// named first); else a wait; the peer's end not stated (`None`) is a wait. The reference is `link.may_go_direct`.
pub fn may_go_direct<I: Ord + Clone>(mine: &Show<I>, theirs: Option<&Show<I>>) -> Link<I> {
    if matches!(mine, Show::No(_)) {
        return Link::Forwarder(End::Mine);
    }
    if matches!(theirs, Some(Show::No(_))) {
        return Link::Forwarder(End::Theirs);
    }
    if matches!((mine, theirs), (Show::Yes(_), Some(Show::Yes(_)))) {
        return Link::Direct;
    }
    let mut lacks: BTreeSet<I> = BTreeSet::new();
    for s in [Some(mine), theirs].into_iter().flatten() {
        if let Show::Waits(v) = s {
            lacks.extend(v.iter().cloned());
        }
    }
    Link::Waits(lacks.into_iter().collect())
}

// ---- question 2 ----------------------------------------------------------------------------------------------------------------------------

/// How the node's own held bindings read the node's owner.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum HeldOwner<K> {
    /// The owner is the key's person.
    Same,
    /// The owner is another person's.
    Other(K),
}

/// What the host states for [`answers_for`]; a reading that lacks a row is `Err` naming the rows.
pub struct AnswersFacts<I, K> {
    /// The node's key is the key asked about.
    pub same_key: bool,
    /// The key's record says the key is a node's: `Ok(None)` where no self-signed record of the key is held.
    pub key_is_node: Result<Option<bool>, Vec<I>>,
    /// Whether this node is among the nodes of the key's person ([`crate::seat::nodes_of`]), and whether any node of the person is known.
    pub owns: Result<(bool, bool), Vec<I>>,
    /// The node's own held bindings' live owner's person, as against the key's (room keys' in-room bindings set aside): `Ok(None)` where none.
    pub held_owner: Result<Option<HeldOwner<K>>, Vec<I>>,
}

/// Why a node does answer for a key.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AnswersYes {
    /// The key is its own.
    SameKey,
    /// The key's person owns the node.
    Owned,
}

/// Why a node does not answer for a key (the text names no token).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum AnswersNo<K> {
    /// A node key is answered for by that node alone.
    NodeKey,
    /// The node is held as another person's: the owner.
    HeldAsAnothers(K),
    /// Nodes of the key's person are known and this is none of them.
    NotAmongKnown,
}

/// Whether a node answers for an identity key.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Answers<I, K> {
    /// It does.
    Yes(AnswersYes),
    /// It does not.
    No(AnswersNo<K>),
    /// A row is not yet held (sorted): a wait, never a no.
    Waits(Vec<I>),
    /// Nothing held says: concludes nothing.
    CannotSay,
}

/// Whether the node answers for the key (D9-D13), read in this order: the same key; the key's record (none held: `CannotSay`; a node's: `No`);
/// the person's nodes (yes if this is one); the node's held owner (another person's: `No`); otherwise `No` where nodes of the person are known, else
/// `CannotSay`. A reading that lacks a row is a wait. The reference is `link.answers_for`.
pub fn answers_for<I: Ord + Clone, K: Clone>(f: &AnswersFacts<I, K>) -> Answers<I, K> {
    fn waits<I: Ord + Clone, K>(v: &[I]) -> Answers<I, K> {
        let s: BTreeSet<I> = v.iter().cloned().collect();
        Answers::Waits(s.into_iter().collect())
    }
    if f.same_key {
        return Answers::Yes(AnswersYes::SameKey);
    }
    match &f.key_is_node {
        Err(v) => return waits(v),
        Ok(None) => return Answers::CannotSay,
        Ok(Some(true)) => return Answers::No(AnswersNo::NodeKey),
        Ok(Some(false)) => {}
    }
    let known = match &f.owns {
        Err(v) => return waits(v),
        Ok((true, _)) => return Answers::Yes(AnswersYes::Owned),
        Ok((false, known)) => *known,
    };
    match &f.held_owner {
        Err(v) => return waits(v),
        Ok(Some(HeldOwner::Other(k))) => return Answers::No(AnswersNo::HeldAsAnothers(k.clone())),
        _ => {}
    }
    if known {
        Answers::No(AnswersNo::NotAmongKnown)
    } else {
        Answers::CannotSay
    }
}

// ---- question 4 ----------------------------------------------------------------------------------------------------------------------------

/// A key record as it crossed: the key it records and the key that signed it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct KeyRecordFact<K> {
    /// The key the record states.
    pub of: K,
    /// The key that signed it.
    pub signer: K,
}

/// A route row as it crossed.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RouteFact<K> {
    /// The key that signed it.
    pub signer: K,
    /// The key it is about.
    pub subject: K,
    /// Whether it carries a transit key.
    pub transit: bool,
}

/// One voice of an owner binding as it crossed.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct VoiceFact<K> {
    /// The row is an owner binding.
    pub binding: bool,
    /// The key it binds.
    pub subject: K,
    /// The owner it names.
    pub author: K,
    /// The key that signed this voice.
    pub signer: K,
}

/// A refusal of a dialled node's rows, by the token of the text (CC 2.6.8).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CodeRefusal {
    /// The key record (or the plain hello) is not the dialled node's own.
    NodeKeyMismatch,
    /// The route row is not that node's own binding.
    RouteSignerMismatch,
    /// The route row carries no transit key.
    RouteCarriesNoTransitKey,
    /// The owner's key record is not the code's identity's own.
    OwnerMismatch,
    /// No owner binding of that identity binds the code's node.
    OwnerBindingNotForNode,
}

impl CodeRefusal {
    /// The text's token (`refusal_tokens.tsv`, CC 2.6.8).
    pub fn as_str(self) -> &'static str {
        match self {
            CodeRefusal::NodeKeyMismatch => "code_node_key_mismatch",
            CodeRefusal::RouteSignerMismatch => "code_route_signer_mismatch",
            CodeRefusal::RouteCarriesNoTransitKey => "code_route_carries_no_transit_key",
            CodeRefusal::OwnerMismatch => "code_owner_mismatch",
            CodeRefusal::OwnerBindingNotForNode => "code_owner_binding_not_for_node",
        }
    }
}

/// A row not yet held that a dial waits for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Want {
    /// The dialled node's key record.
    KeyRecord,
    /// The dialled node's route row.
    Route,
    /// The owner's key record.
    OwnerRecord,
    /// The owner's binding of the node.
    OwnerBinding,
}

impl Want {
    /// The model's word.
    pub fn as_str(self) -> &'static str {
        match self {
            Want::KeyRecord => "key_record",
            Want::Route => "route",
            Want::OwnerRecord => "owner_record",
            Want::OwnerBinding => "owner_binding",
        }
    }
}

/// What the host states for [`dial_before_seal`].
pub struct DialFacts<'a, K> {
    /// The code's node key (its `node_kid`: the anchor).
    pub code_node: &'a K,
    /// The fact that the dialled end's plain hello names the code's node (a match of bytes, the host's).
    pub hello_matches: bool,
    /// The key record that crossed, if it has.
    pub record: Option<&'a KeyRecordFact<K>>,
    /// The route row that crossed, if it has.
    pub route: Option<&'a RouteFact<K>>,
}

/// Whether a code dial proceeds before the seal.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Dialled<K> {
    /// It proceeds; the link is keyed to this node and to no other.
    Proceeds {
        /// The code's node.
        keyed_to: K,
    },
    /// Refused by name; nothing is stored.
    Refused(CodeRefusal),
    /// A row is not yet held: never a refusal.
    Waits(Vec<Want>),
}

/// Whether a code dial proceeds before the seal (D15-D19). The plain hello is not the code's node's, else the key record is not the node's own (its
/// record and its signer), else the route row is not that node's own binding (signer and subject), else the route row carries no transit key:
/// refused at once, whatever another row is. Then a row not yet held is a wait. The reference is `link.dial_before_seal`.
pub fn dial_before_seal<K: Eq + Clone>(f: &DialFacts<'_, K>) -> Dialled<K> {
    let n = f.code_node;
    if !f.hello_matches || f.record.is_some_and(|r| &r.of != n || &r.signer != n) {
        return Dialled::Refused(CodeRefusal::NodeKeyMismatch);
    }
    if let Some(r) = f.route {
        if &r.signer != n || &r.subject != n {
            return Dialled::Refused(CodeRefusal::RouteSignerMismatch);
        }
        if !r.transit {
            return Dialled::Refused(CodeRefusal::RouteCarriesNoTransitKey);
        }
    }
    let mut need = Vec::new();
    if f.record.is_none() {
        need.push(Want::KeyRecord);
    }
    if f.route.is_none() {
        need.push(Want::Route);
    }
    if need.is_empty() {
        Dialled::Proceeds { keyed_to: n.clone() }
    } else {
        Dialled::Waits(need)
    }
}

/// What a contact code names.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CodeKind {
    /// A `user` code: the owner's rows cross after the seal.
    User,
    /// A `node` code: one node, no owner step.
    Node,
}

/// Whether a dial has an owner step after the seal (D20): a `user` code does, a `node` code does not.
pub fn owner_step(kind: CodeKind) -> bool {
    kind == CodeKind::User
}

/// Whether the owner's rows are admitted for the dialled node.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Owned {
    /// Admitted.
    Admitted,
    /// Refused by name; nothing is stored.
    Refused(CodeRefusal),
    /// A row is not yet held.
    Waits(Vec<Want>),
}

/// Whether the owner's key record and owner binding that came with a dialled node are admitted for it (D20): the record is the code's identity's own
/// (its key and its signer), every voice is an owner binding of the code's node by the code's identity and signed by the identity or the node, and at
/// least one voice is the identity's own. A list that arrived empty names no binding: refused. A row not yet held is a wait. The reference is
/// `link.owner_rows`.
pub fn owner_rows<K: Eq>(
    identity: &K,
    node: &K,
    record: Option<&KeyRecordFact<K>>,
    bindings: Option<&[VoiceFact<K>]>,
) -> Owned {
    if record.is_some_and(|r| &r.of != identity || &r.signer != identity) {
        return Owned::Refused(CodeRefusal::OwnerMismatch);
    }
    if let Some(bs) = bindings {
        let ok = |b: &VoiceFact<K>| {
            b.binding && &b.subject == node && &b.author == identity && (&b.signer == identity || &b.signer == node)
        };
        if !bs.iter().all(ok) || !bs.iter().any(|b| &b.signer == identity) {
            return Owned::Refused(CodeRefusal::OwnerBindingNotForNode);
        }
    }
    let mut need = Vec::new();
    if record.is_none() {
        need.push(Want::OwnerRecord);
    }
    if bindings.is_none() {
        need.push(Want::OwnerBinding);
    }
    if need.is_empty() {
        Owned::Admitted
    } else {
        Owned::Waits(need)
    }
}

// ---- question 5 ----------------------------------------------------------------------------------------------------------------------------

/// A held row as the set reads it: what it names and who signed it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SetRow<I, K> {
    /// The rows it names.
    pub names: Vec<I>,
    /// The keys that signed a statement of it.
    pub signers: Vec<K>,
}

/// What the host states for [`admission_set`].
pub struct SetFacts<'a, I, K> {
    /// The route row in force ([`crate::route::in_force`]'s answer).
    pub route: &'a I,
    /// A held row, `None` where not held.
    pub row: &'a dyn Fn(&I) -> Option<SetRow<I, K>>,
    /// The ids of the held key records of a key.
    pub records: &'a dyn Fn(&K) -> Vec<I>,
    /// What the receiver already holds.
    pub held: &'a BTreeSet<I>,
}

/// A row or a key record the node does not hold that the set depends on (records first, then rows, each sorted).
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Lack<I, K> {
    /// No key record of this key is held.
    Record(K),
    /// This row is not held.
    Row(I),
}

/// The ordered set.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Admission<I, K> {
    /// The rows to send in order, and what is lacking (a set with lacks is not whole: the host waits).
    Set {
        /// The rows, each after every row it names and after the records of its signers; the route row last.
        order: Vec<I>,
        /// What the node does not hold.
        lacks: Vec<Lack<I, K>>,
    },
    /// The rows cannot be ordered: this is the least row of the cycle's remainder. Final.
    Cyclic(I),
}

/// The rows, in order, a stranger needs to admit the node's route row (D22-D26): the route row, every row it names (transitively), the key records
/// of every key that signed any of them, less what the receiver holds (dropped and not followed). Each row after the rows it names and the records
/// of its signers (a key's own record is proved by the key, so it waits on no record of that key); the route row last; free rows by least id. A
/// row or record not held is a lack. The count is the host's to bound. The reference is `link.admission_set`.
pub fn admission_set<I: Ord + Clone, K: Ord + Clone>(f: &SetFacts<'_, I, K>) -> Admission<I, K> {
    let mut lacks: BTreeSet<Lack<I, K>> = BTreeSet::new();
    let mut gathered: BTreeMap<I, Vec<I>> = BTreeMap::new();
    let mut seen: BTreeSet<I> = BTreeSet::new();
    let mut stack: Vec<I> = alloc::vec![f.route.clone()];
    while let Some(x) = stack.pop() {
        if !seen.insert(x.clone()) || f.held.contains(&x) {
            continue;
        }
        let Some(r) = (f.row)(&x) else {
            lacks.insert(Lack::Row(x));
            continue;
        };
        let mut deps = r.names.clone();
        for k in &r.signers {
            let recs = (f.records)(k);
            if recs.contains(&x) {
                continue;
            }
            if recs.is_empty() {
                lacks.insert(Lack::Record(k.clone()));
            }
            deps.extend(recs);
        }
        stack.extend(deps.iter().filter(|d| !f.held.contains(*d)).cloned());
        gathered.insert(x, deps);
    }
    let mut order = Vec::new();
    let mut left = gathered;
    while !left.is_empty() {
        let free = left
            .iter()
            .find(|(x, deps)| deps.iter().all(|d| !left.contains_key(d)) && (*x != f.route || left.len() == 1))
            .map(|(x, _)| x.clone());
        let Some(x) = free else {
            return Admission::Cyclic(left.keys().next().cloned().unwrap_or_else(|| f.route.clone()));
        };
        left.remove(&x);
        order.push(x);
    }
    Admission::Set { order, lacks: lacks.into_iter().collect() }
}
