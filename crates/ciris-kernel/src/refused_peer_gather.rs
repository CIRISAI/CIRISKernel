//! The gather for a refused peer (CC 3.4 "A node's refusal of a peer"; kernel 0.12). `models/causal_kernel/refused_peer_gather.py`, rules page
//! `models/causal_kernel/REFUSED_PEER_GATHER.md`, checked by `check_refused_peer_gather.py`.
//!
//! [`crate::refused_peer::Reader`] answers over every row held. A store cannot hand over every row for each arriving row. The gather says, round
//! by round, which few rows the answer needs, then runs the EXISTING reading over exactly those rows: it restates no rule of the page. **Its
//! answer is the full reading's, always.**
//!
//! ```text
//! prepare(node, facts, got)           -> Done(Prepared) | Ask(questions, pasts) | Waits(row)        the node's part, the same for every row
//! step(node, row, facts, got, ..)     -> Done(Take) | Ask(questions, pasts)                         the arriving row
//! known(part, node, facts, got)       -> Done(keys) | Ask(questions, pasts) | Waits(row)            one part of the set of keys the node knows
//! claim(..) / yes(..)                 -> from the prepared part alone (1.5)
//! bytes_of(digest, answers)           -> 1.4
//! touched_by(question, row)           -> may this row, landing or erased, change the answer to this question
//! ```
//!
//! # The loop a store writes
//!
//! ```text
//! let mut got = Got::new();                        // or the kept answers of `prepare`, until a row it read changes
//! loop {
//!     match step(&node, &row, concluded, &facts, &got, &law, &spec, None) {
//!         Gather::Done(take) => break take,
//!         Gather::Ask { questions, pasts } => {
//!             for q in questions { got.give(q.clone(), store.ask(&q), store.unreadable(&q)); }   // IsNamed: got.give_named(id, yes)
//!             for p in pasts { for (a, v) in store.in_past(&p.row, &p.others) { got.give_past(p.row.clone(), a, v); } }
//!         }
//!         Gather::Waits(x) => break wait_on(x),
//!     }
//! }
//! ```
//!
//! A step is a pure function of its input: it keeps no state, the same `got` in any order gives the same result, it never repeats a question that is
//! in `got`. An empty answer IS an answer ("asked, none held"). The row asked about is not held yet: the step reads its fields from the row itself.
//!
//! # The questions (one index lookup each; none returns a room's or a family's content)
//!
//! | question | the rows | asked when |
//! |---|---|---|
//! | `Refusals(node)` | `config:refused_peer` and `config:admission` rows about the node | first, always |
//! | `Row(id)` | that row | a row the reading must read is named and not given |
//! | `Ends(id)` | withdrawals whose target is `id` | a refusal, an offer, an acceptance or a binding is being read |
//! | `Owners(k)` | owner-bindings about key `k` (their acceptances are rows naming the binding) | `k` may be a node |
//! | `Seats(k)` | offers and unseats on a SELF or voice roster that name `k` | `k` may be a device |
//! | `Roster(name)` | the roster rows of a self's or voice's roster, by its name (the identity key), never content | a key's seat or removal there must be judged |
//! | `RoomRoster(name)` | the roster rows of a room, by the GROUP ID a row states ([`RefusedPeerRow::roster_name`]), never content | only where the row may be from a refused peer: line 1; and the known set's `Room` part |
//! | `NamersIn(id)` | the votes, receipts and replies on a change or a binding: rows naming `id` in the roles [`VOTE_ROLES`] and families [`VOTE_FAMILIES`] | for each roster change and binding read |
//! | `IsNamed(id)` | yes or no: does a held row whose signer the node KNOWS name `id` (the store joins on the known set) | only the arriving row, only where line 5 is reached |
//! | `KeyRows(k)` | key records and revocations of `k` | only where a line or a signer's standing reads them |
//! | `Contacts(k)` | owner-bindings the person `k` authors, addressed to someone | the known set's `Contacts` part only |
//!
//! The store maps each to its families and columns; the kernel names no family here beyond the ones the full reading reads.
//!
//! # The past
//!
//! `in_past(b, [a, ..])` for each `a`: [`PastAnswer::Yes`], `No` or `Waits(row not held)`. The caller answers it, exactly. The step asks it ONLY where
//! the row may be from a refused peer (and in `prepare`), once every wanted row is in, in one round: for each gathered row `b`, one question for all
//! the others `a` that the rows' names (and the yes answers already given) leave open, skipping the pairs whose reverse is known (a past has no
//! cycle). **An ordinary message asks none.** A yes answer is added as ancestry beside what the rows name ([`crate::graph::Graph::with_order`]), and carried through every graph the seat's readings rebuild from the rows they are handed ([`crate::cut::WithOrder`] around the caller's spec). **No row between two others is ever handed over.**
//!
//! **Store contract: a given row's past is complete.** A row whose past is not all held is never given: it is listed as `unreadable` beside the
//! answer it would have been in, with its signers. So `in_past` answers `Waits` only for the arriving row; any `Waits` makes the row wait on the row
//! it names. A store may keep a yes or a no between held rows (it never changes), never a `Waits`.
//!
//! # Rows held and not readable (rule 4)
//!
//! A row whose signer is not proven is ABSENT for every question: it is not given and not listed. A row whose signer IS proven and whose past is not
//! all held is listed, as [`Got::give`]'s `unreadable`. It counts only where the key the question asks about signed it itself: for `Seats(K)`,
//! `Owners(K)` and `KeyRows(K)` of the arriving row's signer, the row waits on it; for `Refusals(node)`, where the node or a key of its live owner
//! signed it, every row waits on it. For any other question it is absent: what that leaves standing is the refusal or the seat, never the permissive
//! answer.
//!
//! # When to drop a kept answer
//!
//! [`touched_by`] says, for a kept answer and a row that lands or is erased, whether the answer may have changed. It may say yes too often, never no
//! wrongly. A store that changes between rounds asks again each answered question a landed row touches, before it gives the answers; the answer is
//! then that of the store as it stands at the last round. The kept [`Prepared`] says which questions it rests on ([`Prepared::rests_on`]): drop it
//! when a row touches any. The known set's parts are kept by [`touched_by_part`].
//!
//! # What this is checked against
//!
//! The answer is the full reading's for every case of `check_refused_peer.py` and for random worlds, with the arriving row held out; no refusal held:
//! one round; a message from someone never refused asks no past question, no `RoomRoster`, no `IsNamed`; the rows fetched are the same when the
//! store grows tenfold with unrelated rows (`tests/refused_peer_gather.rs`, fixture `refused_peer_gather.json`).

use crate::cut::{CutSpec, WithOrder};
use crate::graph::Graph;
use crate::layers::Concluded;
use crate::refused_peer::{
    Bytes, Claim, Facts, Reader, RefusedPeerRow, RoomKey, RoomKeyAnswer, Take, WaitOn, Yes, ADMISSION, END_FAMILIES,
    REFUSED_PEER,
};
use crate::seat::{self, Obj, SeatKind, SeatLaw, SeatRow};
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// The wire roles in which a vote, receipt, landing or reply names the row it is on, for [`Question::NamersIn`]: `refs.answers` (an
/// objection, an acceptance, a decline), `refs.also.ack` (a receipt of an act) and `refs.target` (a window's held row and its landing name
/// their opener so).
pub const VOTE_ROLES: [&str; 3] = ["answers", "ack", "target"];
/// The wire families of those rows, for [`Question::NamersIn`], without their version. The reading uses no other family it finds under
/// these roles, so a store filters by both inside its lookup. A withdrawal is [`Question::Ends`]'s.
pub const VOTE_FAMILIES: [&str; 8] = [
    "objection:assent",
    "objection:raised",
    "window:held",
    "window:landed",
    "window:refused",
    "membership:acceptance",
    "membership:decline",
    "act:ack",
];

type IdOf<R> = <R as Row>::Id;
type KeyOf<R> = <R as Row>::Key;
type Q<R> = Question<IdOf<R>, KeyOf<R>>;
type TakeOf<R> = Take<IdOf<R>, KeyOf<R>, <R as RefusedPeerRow>::Digest>;
type Refs<R> = Vec<(IdOf<R>, KeyOf<R>)>;
// the caller's spec with the order a yes of the past states carried through every graph a reading rebuilds ([`crate::cut::WithOrder`]); the one place
// its type is named
type Ordered<'o, R, S> = WithOrder<'o, S, IdOf<R>>;

/// One question to the store: one index lookup, with typed arguments. Each answer is rows, held and concluded or not as the store says
/// ([`Got::give`]); `IsNamed` answers yes or no ([`Got::give_named`]).
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[non_exhaustive]
pub enum Question<I, K> {
    /// `config:refused_peer` and `config:admission` rows about the node.
    Refusals(K),
    /// That row.
    Row(I),
    /// Withdrawals whose target is the row.
    Ends(I),
    /// Owner-bindings about the key (their acceptances are rows naming the binding).
    Owners(K),
    /// Offers and unseats on a self's or voice's roster that name the key.
    Seats(K),
    /// The roster rows of a roster, by its name ([`RefusedPeerRow::roster_name`]), never its content.
    Roster(Obj<I, K>),
    /// The roster rows of a room, by the group id a row states, never its content.
    RoomRoster(Obj<I, K>),
    /// The votes, receipts and replies on a change or a binding: rows naming the id in [`VOTE_ROLES`] and of the families [`VOTE_FAMILIES`].
    NamersIn(I),
    /// Yes or no: does a held row whose signer the node KNOWS name the id. Only the arriving row.
    IsNamed(I),
    /// Key records and revocations of the key (and the rotations that name it).
    KeyRows(K),
    /// Owner-bindings the person authors, addressed to someone (the known set's `Contacts` part).
    Contacts(K),
}

/// A row the store gives, with its own flag: whether it concluded.
pub struct Held<'r, R> {
    /// The row, by reference.
    pub row: &'r R,
    /// The store's: whether the row concluded. Nothing is concluded again here.
    pub concluded: bool,
}

impl<R> Clone for Held<'_, R> {
    fn clone(&self) -> Self {
        *self
    }
}

impl<R> Copy for Held<'_, R> {}

/// The store's answer to one pair of a past question.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum PastAnswer<I> {
    /// `a` is in the past of `b`, in spite of a gap.
    Yes,
    /// It is not (the past of `b` is complete).
    No,
    /// A row not held decides: wait on it. Only for the arriving row.
    Waits(I),
}

/// One past question: for each row of `others`, is it in the past of `row`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PastQuestion<I> {
    /// The row whose past is asked.
    pub row: I,
    /// The rows asked about.
    pub others: Vec<I>,
}

/// What a store has given so far: for each question asked, the rows it returned (an empty answer is an answer), the unreadable rows listed beside
/// it, and the answers to past questions.
pub struct Got<'r, R: RefusedPeerRow> {
    answers: BTreeMap<Q<R>, Vec<Held<'r, R>>>,
    named: BTreeMap<IdOf<R>, bool>,
    unreadable: BTreeMap<Q<R>, Vec<(IdOf<R>, BTreeSet<KeyOf<R>>)>>,
    past: BTreeMap<(IdOf<R>, IdOf<R>), PastAnswer<IdOf<R>>>,
}

impl<'r, R: RefusedPeerRow> Default for Got<'r, R> {
    fn default() -> Self {
        Got::new()
    }
}

impl<'r, R: RefusedPeerRow> Clone for Got<'r, R> {
    fn clone(&self) -> Self {
        Got {
            answers: self.answers.clone(),
            named: self.named.clone(),
            unreadable: self.unreadable.clone(),
            past: self.past.clone(),
        }
    }
}

impl<'r, R: RefusedPeerRow> Got<'r, R> {
    /// Nothing given.
    pub fn new() -> Self {
        Got { answers: BTreeMap::new(), named: BTreeMap::new(), unreadable: BTreeMap::new(), past: BTreeMap::new() }
    }

    /// The store's answer to `q`: the rows, and beside them the ids it holds and cannot present with their signers (empty: none). Gives again
    /// (a landed row touched `q`): the old answer is replaced.
    pub fn give(&mut self, q: Q<R>, rows: Vec<Held<'r, R>>, unreadable: Vec<(IdOf<R>, BTreeSet<KeyOf<R>>)>) {
        if unreadable.is_empty() {
            self.unreadable.remove(&q);
        } else {
            self.unreadable.insert(q.clone(), unreadable);
        }
        self.answers.insert(q, rows);
    }

    /// The store's answer to `IsNamed(id)`.
    pub fn give_named(&mut self, id: IdOf<R>, yes: bool) {
        self.named.insert(id, yes);
    }

    /// The store's answer for one pair of a past question: `a` against `b`.
    pub fn give_past(&mut self, b: IdOf<R>, a: IdOf<R>, answer: PastAnswer<IdOf<R>>) {
        self.past.insert((b, a), answer);
    }

    /// Whether `q` is answered.
    pub fn has(&self, q: &Q<R>) -> bool {
        match q {
            Question::IsNamed(i) => self.named.contains_key(i),
            _ => self.answers.contains_key(q),
        }
    }

    /// The questions answered, in order (not `IsNamed`; its answers are [`Got::named`]).
    pub fn questions(&self) -> impl Iterator<Item = &Q<R>> {
        self.answers.keys()
    }

    /// The rows given for `q`, if it is answered.
    pub fn rows(&self, q: &Q<R>) -> &[Held<'r, R>] {
        self.answers.get(q).map_or(&[][..], |v| v.as_slice())
    }

    /// The answer given to `IsNamed(id)`.
    pub fn named(&self, id: &IdOf<R>) -> Option<bool> {
        self.named.get(id).copied()
    }

    /// Forget the answer to `q`: it is asked again.
    pub fn forget(&mut self, q: &Q<R>) {
        self.answers.remove(q);
        self.unreadable.remove(q);
        if let Question::IsNamed(i) = q {
            self.named.remove(i);
        }
    }
}

/// What a gather returns.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Gather<T, I, K> {
    /// The answer.
    Done(T),
    /// Ask these, and give the answers; then call again. Questions and past questions are each in an order the answer does not depend on.
    Ask {
        /// The questions not yet in `got`.
        questions: Vec<Question<I, K>>,
        /// The past questions, one for each row.
        pasts: Vec<PastQuestion<I>>,
    },
    /// It waits on this row (a past answered `Waits`; `prepare` and `known` only: [`step`] answers a wait as `Done(Take::Waits)`).
    Waits(I),
}

/// The node's part, the same for every arriving row: the refusals in force over the rows of its own questions. The caller keeps it until a row it
/// read changes ([`touched_by`] over [`Prepared::rests_on`]).
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct Prepared<I, K> {
    /// The refusals in force, `(row, peer)`, sorted.
    pub refusals: Vec<(I, K)>,
    /// The questions the refusals rest on.
    pub rests_on: BTreeSet<Question<I, K>>,
    /// The refusal rows that state no subject (or several, the node among them) and that the node or its live owner signed, sorted: while one is held no
    /// row is taken. Read once here, so an ordinary message costs no reading of its own.
    pub unstated: Vec<I>,
}

/// One part of the set of keys the node knows ([`known`]): the parts' union is the set ([`Reader::knows`]).
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[non_exhaustive]
pub enum KnownPart<I> {
    /// The node's person's keys and the voices the host binds.
    Person,
    /// Every signing key of each live contact of that person.
    Contacts,
    /// Every signing key of each one seated now in this room (a group id), where the node's person is seated in it.
    Room(I),
    /// The caller's own set ([`Facts::trusted`]); it asks nothing.
    Trusted,
}

/// What the gather reads from the host: the node's key, the seat law and cut, and the facts.
struct Env<'e, R: RefusedPeerRow, S: CutSpec<R>> {
    node: &'e KeyOf<R>,
    law: &'e SeatLaw,
    spec: &'e S,
    facts: &'e Facts<IdOf<R>, KeyOf<R>>,
}

// ---- the gathered world ---------------------------------------------------------------------------------------------------
// the rows given so far (only the questions in `only`, where it is given), the arriving row among them, and the ancestry the rows' names give plus
// the yes answers of the past questions. The flag of each row is the store's.
struct World<'r, 'g, R: RefusedPeerRow> {
    got: &'g Got<'r, R>,
    rows: BTreeMap<IdOf<R>, Held<'r, R>>,
}

impl<'r, 'g, R: RefusedPeerRow> World<'r, 'g, R> {
    fn new(got: &'g Got<'r, R>, only: Option<&BTreeSet<Q<R>>>, row: Option<Held<'r, R>>) -> Self {
        let mut rows: BTreeMap<IdOf<R>, Held<'r, R>> = BTreeMap::new();
        for (q, v) in &got.answers {
            if only.is_none_or(|o| o.contains(q)) {
                for h in v {
                    rows.insert(h.row.id().clone(), *h);
                }
            }
        }
        if let Some(h) = row {
            rows.insert(h.row.id().clone(), h);
        }
        World { got, rows }
    }

    // the rows the store gave for `q` (whatever `only` says: an answer is the store's)
    fn ans(&self, q: &Q<R>) -> Vec<&'r R> {
        self.got.rows(q).iter().map(|h| h.row).collect()
    }

    fn has(&self, q: &Q<R>) -> bool {
        self.got.has(q)
    }

    // every yes of the past between two gathered rows, `(b, a)`: `a` is among the ancestors of `b`
    fn yes_pairs(&self) -> Vec<(&IdOf<R>, &IdOf<R>)> {
        self.got
            .past
            .iter()
            .filter(|((b, a), v)| {
                matches!(v, PastAnswer::Yes) && self.rows.contains_key(b) && self.rows.contains_key(a)
            })
            .map(|((b, a), _)| (b, a))
            .collect()
    }

    fn graph(&self) -> Graph<'r, R> {
        Graph::with_order(self.rows.values().map(|h| h.row), self.yes_pairs())
    }

    // the pairs of gathered rows whose order the rows' names leave open: for each row b, in_past(b, every other row a) where a is not among b's
    // ancestors and b is not among a's (a past has no cycle), and no answer is held. Asked in one round, once all rows are in.
    fn settle(&self) -> Vec<PastQuestion<IdOf<R>>> {
        let g = self.graph();
        let ids: Vec<&IdOf<R>> = self.rows.keys().collect();
        let mut out = Vec::new();
        for (bi, b) in ids.iter().enumerate() {
            let others: Vec<IdOf<R>> = ids
                .iter()
                .enumerate()
                .filter(|(ai, a)| {
                    *ai != bi
                        && !g.in_past(*ai, bi)
                        && !g.in_past(bi, *ai)
                        && !self.got.past.contains_key(&((**b).clone(), (***a).clone()))
                })
                .map(|(_, a)| (**a).clone())
                .collect();
            if !others.is_empty() {
                out.push(PastQuestion { row: (**b).clone(), others });
            }
        }
        out
    }

    // a past answered with a gap (the contract: only for the arriving row): the row waits on the row not held. EXCEPT (CC 3.1.3.2 "The series": a content
    // row does not wait for a row it names this way): where `row` is the arriving CONTENT row ([`RefusedPeerRow::is_content`]) and the row not held is one it
    // names only as `prev` or `further_prev` ([`RefusedPeerRow::prev_names`]), the answer is read as the full reading reads it, over the rows held, as if
    // that row were not named. Any other row waits as before.
    fn waited(&self, row: Option<&R>) -> Option<IdOf<R>> {
        self.got
            .past
            .iter()
            .filter(|((b, a), _)| self.rows.contains_key(b) && self.rows.contains_key(a))
            .filter_map(|((b, _), v)| match v {
                PastAnswer::Waits(x) => {
                    let behind_prev = row.is_some_and(|r| b == r.id() && r.is_content() && r.prev_names().contains(x));
                    if behind_prev {
                        None
                    } else {
                        Some(x.clone())
                    }
                }
                _ => None,
            })
            .min()
    }

    // `f` over a reading of exactly these rows, the yes answers of the past added to what the rows name
    fn evaluate<T, S: CutSpec<R>>(
        &self,
        env: &Env<'_, R, S>,
        refusals: Option<Refs<R>>,
        named: Option<BTreeSet<IdOf<R>>>,
        node_keys: bool,
        f: impl for<'x> FnOnce(&Reader<'x, 'r, R, Ordered<'x, R, S>>) -> T,
    ) -> T {
        let flags: Vec<bool> = self.rows.values().map(|h| h.concluded).collect();
        let c = Concluded::with(self.graph(), Some(flags));
        // the yes pairs travel through every graph the seat's readings rebuild from the rows they are handed: the caller's spec, wrapped
        let order: Vec<(IdOf<R>, IdOf<R>)> =
            self.yes_pairs().into_iter().map(|(b, a)| (b.clone(), a.clone())).collect();
        let spec: Ordered<'_, R, S> = WithOrder { inner: env.spec, order: &order };
        let mut rd = Reader::new(&c, env.law, &spec, env.node, env.facts);
        if let Some(r) = refusals {
            rd = rd.with_refusals(r);
        }
        if let Some(n) = named {
            rd = rd.with_named(n);
        }
        if node_keys {
            rd = rd.with_node_keys();
        }
        f(&rd)
    }
}

// ---- what to ask -------------------------------------------------------------------------------------------------------------
fn is_binding<R: SeatRow>(r: &R) -> bool {
    r.seat_kind() == SeatKind::Offer && r.scope().is_some_and(|w| w.as_ref() == "owner")
}

// the keys a binding row names: its owner statement, its cosigners, its signer, its author
fn keys_of<R: SeatRow>(b: &R) -> BTreeSet<R::Key> {
    let mut out: BTreeSet<R::Key> = b.to().iter().chain(b.cosigners()).cloned().collect();
    out.insert(b.signer().clone());
    out.extend(b.author().cloned());
    out
}

fn on_behalf<R: SeatRow>(b: &R) -> Option<IdOf<R>> {
    match b.on_behalf_of() {
        Some(Obj::Row(i)) => Some(i),
        _ => None,
    }
}

// what placing key k takes: its seats (and so each roster it is on), its records, and where k may be a node its owner-bindings
fn key_wants<R: RefusedPeerRow>(w: &World<'_, '_, R>, k: &KeyOf<R>, node: bool, out: &mut Vec<Q<R>>) {
    out.push(Question::Seats(k.clone()));
    out.push(Question::KeyRows(k.clone()));
    if node {
        out.push(Question::Owners(k.clone()));
    }
    for r in w.ans(&Question::Seats(k.clone())) {
        if let Some(name) = r.roster_name() {
            if r.scope().is_none_or(|s| s.as_ref() != "registered") {
                out.push(Question::Roster(name));
            }
        }
    }
    if node {
        for b in w.rows.values().map(|h| h.row) {
            if is_binding(b) && b.obj() == Some(Obj::Key(k.clone())) {
                out.push(Question::Ends(b.id().clone()));
                out.extend(on_behalf(b).map(Question::Row));
            }
        }
    }
}

// what a count of a roster needs: the votes, receipts and replies on each of its changes and on each owner-binding, the same for each of those in
// turn, and what ends each
fn change_wants<R: RefusedPeerRow>(w: &World<'_, '_, R>, out: &mut Vec<Q<R>>) {
    let gave: BTreeSet<&IdOf<R>> = w
        .got
        .answers
        .iter()
        .filter(|(q, _)| matches!(q, Question::Roster(_) | Question::RoomRoster(_) | Question::Seats(_)))
        .flat_map(|(_, v)| v.iter().map(|h| h.row.id()))
        .collect();
    for (i, h) in &w.rows {
        let (r, kinds) = (h.row, h.row.row_kinds());
        if (gave.contains(i) && kinds.roster_change) || is_binding(r) {
            out.push(Question::NamersIn(i.clone()));
            out.push(Question::Ends(i.clone()));
        } else if kinds.vote
            && [r.of(), r.target()]
                .into_iter()
                .flatten()
                .any(|x| w.rows.contains_key(x) && w.has(&Question::NamersIn(x.clone())))
        {
            out.push(Question::NamersIn(i.clone()));
        }
    }
}

// the keys the owner-bindings over `node` name: every owner it may have
fn owner_keys<R: RefusedPeerRow>(w: &World<'_, '_, R>, node: &KeyOf<R>) -> BTreeSet<KeyOf<R>> {
    let mut out = BTreeSet::new();
    for b in w.rows.values().map(|h| h.row) {
        if is_binding(b) && b.obj() == Some(Obj::Key(node.clone())) {
            out.extend(keys_of(b));
        }
    }
    out
}

// what the keys of a person take: its key, its roster by its name (the identity key), each key on it
fn person_wants<R: RefusedPeerRow>(w: &World<'_, '_, R>, o: &KeyOf<R>, out: &mut Vec<Q<R>>) {
    key_wants(w, o, false, out);
    let name = Question::Roster(Obj::Key(o.clone()));
    out.push(name.clone());
    for x in w.ans(&name) {
        for m in x.to() {
            key_wants(w, m, false, out);
        }
    }
}

// what the keys of the node's person take: the node's seats, records and owner-bindings (and what ends each), the owner's person and its keys, the
// voices the host binds
fn person_part_wants<R: RefusedPeerRow>(
    w: &World<'_, '_, R>,
    n: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    out: &mut Vec<Q<R>>,
) {
    change_wants(w, out);
    key_wants(w, n, true, out);
    for b in w.ans(&Question::Owners(n.clone())) {
        if is_binding(b) {
            out.push(Question::Ends(b.id().clone()));
            out.extend(on_behalf(b).map(Question::Row));
        }
    }
    for o in owner_keys(w, n) {
        person_wants(w, &o, out);
    }
    for v in facts.voices.values().flatten() {
        person_wants(w, v, out);
    }
}

// the node's part: the refusals, their ends and signers, the node's owner and the keys of the owner's person, the voices
fn node_wants<R: RefusedPeerRow>(
    w: &World<'_, '_, R>,
    n: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    out: &mut Vec<Q<R>>,
) {
    let q = Question::Refusals(n.clone());
    out.push(q.clone());
    if !w.has(&q) {
        return;
    }
    let refs = w.ans(&q);
    if refs.is_empty() && w.got.unreadable.get(&q).is_none_or(|u| u.is_empty()) {
        return; // step 1: none in force is Taken
    }
    let mut keys: BTreeSet<KeyOf<R>> = BTreeSet::new();
    person_part_wants(w, n, facts, out);
    for r in refs {
        out.push(Question::Ends(r.id().clone()));
        keys.insert(r.signer().clone());
        for wd in w.ans(&Question::Ends(r.id().clone())) {
            keys.insert(wd.signer().clone());
        }
    }
    keys.remove(n);
    for k in keys {
        key_wants(w, &k, false, out);
    }
}

// the persons key k may be a device of, from the rows alone: k, and the signer of the founding row of each roster a held row names k on (every
// removal set aside, no count read, no ancestry): a superset of what the full reading can say, and no past question
fn ever_persons<R: RefusedPeerRow>(w: &World<'_, '_, R>, k: &KeyOf<R>) -> BTreeSet<KeyOf<R>> {
    let mut out = BTreeSet::new();
    out.insert(k.clone());
    for r in w.rows.values().map(|h| h.row) {
        if matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat | SeatKind::Proposal)
            && !is_binding(r)
            && r.to().contains(k)
        {
            if let Some(Obj::Row(g)) = r.obj() {
                if let Some(h) = w.rows.get(&g) {
                    if h.row.obj() == Some(Obj::Row(h.row.id().clone())) {
                        out.insert(h.row.signer().clone());
                    }
                }
            }
        }
    }
    out
}

// what each part of the known set takes. Person: the node's person's keys and voices. Contacts: the live contacts of that person (the bindings it
// authors addressed to someone: Contacts(owner)), each one's keys. Room(group): the room's roster rows and the keys of each one seated (and their
// persons). Trusted: nothing.
fn part_wants<R: RefusedPeerRow>(
    w: &World<'_, '_, R>,
    part: &KnownPart<IdOf<R>>,
    n: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    out: &mut Vec<Q<R>>,
) {
    if matches!(part, KnownPart::Trusted) {
        return;
    }
    person_part_wants(w, n, facts, out);
    match part {
        KnownPart::Contacts => {
            for o in owner_keys(w, n) {
                let q = Question::Contacts(o.clone());
                out.push(q.clone());
                for b in w.ans(&q) {
                    out.push(Question::Ends(b.id().clone()));
                    out.push(Question::NamersIn(b.id().clone()));
                    if let Some(f) = b.for_key() {
                        key_wants(w, f, true, out);
                    }
                    for k in b.to().iter().chain(b.cosigners()) {
                        key_wants(w, k, false, out);
                    }
                    if let Some(f) = b.for_key() {
                        person_wants(w, f, out);
                    }
                    if let Some(Obj::Key(k)) = b.obj() {
                        key_wants(w, &k, true, out);
                    }
                }
            }
            change_wants(w, out);
        }
        KnownPart::Room(g) => {
            let q = Question::RoomRoster(Obj::Row(g.clone()));
            out.push(q.clone());
            for r in w.ans(&q) {
                for x in r.to() {
                    key_wants(w, x, false, out);
                    for p in ever_persons(w, x) {
                        person_wants(w, &p, out);
                    }
                }
            }
            change_wants(w, out);
        }
        _ => {}
    }
}

// what the placing of row t's signer takes: the signer's seats and records and owners, the room key the host binds to it, the owners'
fn placement_wants<R: RefusedPeerRow>(
    w: &World<'_, '_, R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    t: &R,
    out: &mut Vec<Q<R>>,
) {
    let s = t.signer();
    key_wants(w, s, true, out);
    if let Some(RoomKey::Person(q)) = room_key(facts, s) {
        key_wants(w, q, false, out);
    }
    for o in owner_keys(w, s) {
        key_wants(w, &o, false, out);
        if let Some(RoomKey::Person(v)) = room_key(facts, &o) {
            key_wants(w, v, false, out);
        }
    }
}

fn room_key<'f, I, K: Ord>(facts: &'f Facts<I, K>, k: &K) -> Option<&'f RoomKey<K>> {
    facts.room_keys.as_ref().and_then(|m| m.get(k))
}

// whether row t may be from one of `peers`: its signer (or the room key the host binds to it, or an owner of it) is a peer, or a key a peer's
// person ever seated, or the host cannot read the binding. False is a proof the full reading gives Taken (froms and waits empty)
fn placed<R: RefusedPeerRow>(
    w: &World<'_, '_, R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    t: &R,
    peers: &BTreeSet<KeyOf<R>>,
) -> bool {
    // the host did not supply its room-key map: no row can prove that a key is nobody's room key, so the reading itself answers
    if facts.room_keys.is_none() {
        return true;
    }
    let s = t.signer();
    let mut ks: BTreeSet<KeyOf<R>> = BTreeSet::new();
    ks.insert(s.clone());
    match room_key(facts, s) {
        Some(RoomKey::Unread) => return true,
        Some(RoomKey::Person(q)) => {
            ks.insert(q.clone());
        }
        _ => {}
    }
    ks.extend(owner_keys(w, s));
    for k in ks.clone() {
        // a room key that owns the node, as the host's map gives it to a person
        match room_key(facts, &k) {
            Some(RoomKey::Unread) => return true,
            Some(RoomKey::Person(v)) => {
                ks.insert(v.clone());
            }
            _ => {}
        }
    }
    ks.iter().any(|k| peers.contains(k) || ever_persons(w, k).iter().any(|p| peers.contains(p)))
}

// what the reading of row t takes where t may be from a refused peer: the lines of 1.3
fn target_wants<R: RefusedPeerRow>(w: &World<'_, '_, R>, t: &R, out: &mut Vec<Q<R>>) {
    let s = t.signer();
    change_wants(w, out);
    for q in ever_persons(w, s) {
        key_wants(w, &q, false, out);
    }
    if let Some(room) = t.row_room() {
        out.extend(match room {
            Obj::Row(i) => Some(Question::Row(i)),
            Obj::Key(_) => None,
        });
        out.extend(t.roster_name().map(Question::RoomRoster));
    }
    out.extend(t.head().iter().cloned().map(Question::Row));
    if t.seat_kind() == SeatKind::Withdraw {
        out.extend(t.target().cloned().map(Question::Row));
    } else if let Some(k) = t.key_revocation() {
        out.extend(t.head().iter().cloned().map(Question::Row));
        out.push(Question::KeyRows(k.clone()));
    } else if t.seat_kind() == SeatKind::Unseat {
        out.extend(t.roster_name().map(Question::RoomRoster));
        for k in t.to() {
            key_wants(w, k, false, out);
        }
    } else if t.family().is_some_and(|f| END_FAMILIES.contains(&f)) {
        out.extend(t.target().cloned().map(Question::Row));
    }
    if let Some(rec) = t.record() {
        key_wants(w, rec.key, true, out);
        out.push(Question::KeyRows(rec.key.clone()));
    }
    if matches!(t.seat_kind(), SeatKind::Offer | SeatKind::Unseat | SeatKind::Accept)
        && t.scope().is_none_or(|x| x.as_ref() != "owner")
    {
        match t.obj() {
            Some(Obj::Row(g)) => out.push(Question::Row(g)),
            Some(Obj::Key(k)) => key_wants(w, &k, true, out),
            None => {}
        }
    }
    if is_binding(t) {
        for k in t.to().iter().chain(t.cosigners()) {
            key_wants(w, k, false, out);
        }
        if let Some(Obj::Key(n)) = t.obj() {
            key_wants(w, &n, true, out);
            out.push(Question::Owners(n));
        }
        out.extend(on_behalf(t).map(Question::Row));
    }
    if t.seat_kind() == SeatKind::Proposal {
        for k in t.to() {
            key_wants(w, k, false, out);
        }
        if let Some(Obj::Row(g)) = t.obj() {
            out.push(Question::Row(g));
        }
    }
    if t.record().is_none() {
        if let Some(k) = t.key_revocation() {
            key_wants(w, k, false, out);
        }
    }
    out.push(Question::IsNamed(t.id().clone()));
}

// a change of a self's or a voice's roster, given for a key's seats, that does not state the roster it is on
// ([`RefusedPeerRow::roster_name`] is none): that roster cannot be asked, so whose device the key is cannot be told. The least such row;
// the reading waits on it, and never takes the key for nobody's.
fn nameless<R: RefusedPeerRow>(w: &World<'_, '_, R>) -> Option<IdOf<R>> {
    w.got
        .answers
        .iter()
        .filter(|(q, _)| matches!(q, Question::Seats(_)))
        .flat_map(|(_, rows)| rows.iter().map(|h| h.row))
        .filter(|r| matches!(r.obj(), Some(Obj::Row(_))) && r.roster_name().is_none())
        .map(|r| r.id().clone())
        .min()
}

// the questions of `wants` not in `got`, once each, in the order wanted
fn missing<R: RefusedPeerRow>(w: &World<'_, '_, R>, wants: Vec<Q<R>>) -> Vec<Q<R>> {
    let mut seen: BTreeSet<Q<R>> = BTreeSet::new();
    wants.into_iter().filter(|q| !w.has(q) && seen.insert(q.clone())).collect()
}

// the questions of `wants` that are in `got`: the ones the world is read over
fn grow<R: RefusedPeerRow>(got: &Got<'_, R>, mine: &mut BTreeSet<Q<R>>, wants: &[Q<R>]) -> bool {
    let new: Vec<Q<R>> = wants.iter().filter(|q| got.has(q) && !mine.contains(*q)).cloned().collect();
    let any = !new.is_empty();
    mine.extend(new);
    any
}

// ---- prepare ---------------------------------------------------------------------------------------------------------------
/// The node's part: the refusals in force, the same for every arriving row, read over the rows of its own questions alone. `got` holds the answers
/// to the questions asked so far. The caller keeps the result until a row it read changes ([`Prepared::rests_on`], [`touched_by`]).
pub fn prepare<'r, R, S>(
    node: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    got: &Got<'r, R>,
    law: &SeatLaw,
    spec: &S,
) -> Gather<Prepared<IdOf<R>, KeyOf<R>>, IdOf<R>, KeyOf<R>>
where
    R: RefusedPeerRow,
    S: CutSpec<R>,
{
    let env = Env::<R, S> { node, law, spec, facts };
    let mut mine: BTreeSet<Q<R>> = BTreeSet::new();
    let (w, wants) = loop {
        let w = World::new(got, Some(&mine), None);
        let mut wants = Vec::new();
        node_wants(&w, node, facts, &mut wants);
        if !grow(got, &mut mine, &wants) {
            break (w, wants);
        }
    };
    let miss = missing(&w, wants);
    if !miss.is_empty() {
        return Gather::Ask { questions: miss, pasts: Vec::new() };
    }
    if w.ans(&Question::Refusals(node.clone())).is_empty() {
        return Gather::Done(Prepared { refusals: Vec::new(), rests_on: mine, unstated: Vec::new() });
    }
    if let Some(x) = nameless(&w) {
        return Gather::Waits(x);
    }
    let pasts = w.settle();
    if !pasts.is_empty() {
        return Gather::Ask { questions: Vec::new(), pasts };
    }
    if let Some(x) = w.waited(None) {
        return Gather::Waits(x);
    }
    let (refusals, unstated) = w.evaluate(&env, None, None, false, |rd| (rd.refusals().to_vec(), rd.unstated_ids()));
    Gather::Done(Prepared { refusals, rests_on: mine, unstated })
}

// ---- rule 4: rows held and not readable --------------------------------------------------------------------------------------
// the store lists, beside an answer, the rows whose signer is proven and whose past is not all held, each with its signers. One counts only where
// the key the question asks about signed it itself: for Seats, Owners and KeyRows of the arriving row's signer, that row waits on it; for
// Refusals, where the node or a key of its live owner signed it, every row waits on it. In every other question it is absent.
fn unreadable_wait<'r, R: RefusedPeerRow, S: CutSpec<R>>(
    env: &Env<'_, R, S>,
    row: &R,
    got: &Got<'r, R>,
    refusals: bool,
) -> Option<IdOf<R>> {
    let mut keys: Option<BTreeSet<KeyOf<R>>> = None;
    let mut best: Option<IdOf<R>> = None;
    for (q, v) in &got.unreadable {
        if v.is_empty() {
            continue;
        }
        let hit: Option<IdOf<R>> = match q {
            Question::Seats(k) | Question::Owners(k) | Question::KeyRows(k) if k == row.signer() => {
                v.iter().filter(|(_, sg)| sg.contains(k)).map(|(i, _)| i.clone()).min()
            }
            Question::Refusals(n) if n == env.node && refusals => {
                let ks = keys.get_or_insert_with(|| {
                    let w = World::new(got, None, None);
                    let flags: Vec<bool> = w.rows.values().map(|h| h.concluded).collect();
                    let c = Concluded::with(w.graph(), Some(flags));
                    let mut ks: BTreeSet<KeyOf<R>> = BTreeSet::new();
                    ks.insert(env.node.clone());
                    if let Some(o) = seat::live_owner(&c, env.law, env.spec, env.node) {
                        ks.extend(seat::person_keys(&c, env.law, env.spec, &o, &seat::Place::Any));
                        ks.insert(o);
                    }
                    ks
                });
                v.iter().filter(|(_, sg)| sg.iter().any(|k| ks.contains(k))).map(|(i, _)| i.clone()).min()
            }
            _ => None,
        };
        best = match (best, hit) {
            (Some(a), Some(b)) => Some(a.min(b)),
            (a, b) => a.or(b),
        };
    }
    best
}

// ---- step ---------------------------------------------------------------------------------------------------------------------
/// Does the node take the arriving row `row`, which the store has not given (it is not held yet): the step reads its fields from the row itself.
/// `concluded`: the store's flag for it. `prepared`: the node's part as [`prepare`] kept it (`None`: read it from `got`, which then holds the answers
/// of `prepare`'s questions too). `Done(take)` is the full reading's answer, waits included; `Ask` says what to ask next.
#[allow(clippy::too_many_arguments)]
pub fn step<'r, R, S>(
    node: &KeyOf<R>,
    row: &'r R,
    concluded: bool,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    got: &Got<'r, R>,
    law: &SeatLaw,
    spec: &S,
    prepared: Option<&Prepared<IdOf<R>, KeyOf<R>>>,
) -> Gather<TakeOf<R>, IdOf<R>, KeyOf<R>>
where
    R: RefusedPeerRow,
    S: CutSpec<R>,
{
    let wait_row = |x: IdOf<R>| Gather::Done(Take::Waits(WaitOn::Row(x)));
    let env = Env::<R, S> { node, law, spec, facts };
    if let Some(x) = unreadable_wait(&env, row, got, false) {
        return wait_row(x);
    }
    let owned;
    let prep = match prepared {
        Some(p) => p,
        None => match prepare(node, facts, got, law, spec) {
            Gather::Done(p) => {
                owned = p;
                &owned
            }
            Gather::Ask { questions, pasts } => return Gather::Ask { questions, pasts },
            Gather::Waits(x) => return wait_row(x),
        },
    };
    if let Some(x) = unreadable_wait(&env, row, got, true) {
        return wait_row(x); // (again: the node's owner is read by now)
    }
    let w = World::new(got, None, Some(Held { row, concluded }));
    // a refusal that states no subject (signed by the node or its live owner): no row is taken until it does. `prepare` read them once, over the rows of
    // the node's own questions, which hold the owner; the arriving row is not held and never waits on itself.
    if let Some(x) = prep.unstated.iter().find(|u| *u != row.id()) {
        return wait_row(x.clone());
    }
    if prep.refusals.is_empty() {
        return Gather::Done(Take::Taken); // whatever the arriving row's flag: it is the door's own business where no refusal is in force
    }
    let peers: BTreeSet<KeyOf<R>> = prep.refusals.iter().map(|x| x.1.clone()).collect();
    let mut pw = Vec::new();
    placement_wants(&w, facts, row, &mut pw);
    let pw = missing(&w, pw);
    if !pw.is_empty() {
        return Gather::Ask { questions: pw, pasts: Vec::new() };
    }
    if let Some(x) = nameless(&w) {
        return wait_row(x);
    }
    if !placed(&w, facts, row, &peers) {
        return Gather::Done(Take::Taken);
    }
    let mut wants = Vec::new();
    target_wants(&w, row, &mut wants);
    let miss = missing(&w, wants);
    if !miss.is_empty() {
        return Gather::Ask { questions: miss, pasts: Vec::new() };
    }
    let pasts = w.settle(); // only here: the row may be from a refused peer (an ordinary message answered above asks none)
    if !pasts.is_empty() {
        return Gather::Ask { questions: Vec::new(), pasts };
    }
    if let Some(x) = w.waited(Some(row)) {
        return wait_row(x); // the store's contract: a given row's past is complete, a gap is only the arriving row's
    }
    // IsNamed true stands for a held row of a known signer that names the row: the existing reading runs over it
    let named: BTreeSet<IdOf<R>> =
        if got.named(row.id()) == Some(true) { [row.id().clone()].into() } else { BTreeSet::new() };
    let res = w.evaluate(&env, Some(prep.refusals.clone()), Some(named), false, |rd| rd.take(row.id()));
    // a wait on a room not held names its group id
    let (room, name) = (row.row_room(), row.roster_name());
    if let (Take::Waits(WaitOn::Row(x)), Some(Obj::Row(r)), Some(Obj::Row(g))) = (&res, &room, &name) {
        if x == r {
            return Gather::Done(Take::Waits(WaitOn::Row(g.clone())));
        }
    }
    Gather::Done(res)
}

// ---- the known set, in parts -------------------------------------------------------------------------------------------------
/// One part of the set of keys the node knows, a gather of its own: the questions first, then the set, over the rows of those questions alone
/// (pasts asked as the reading tests them). `Trusted` is the caller's own ([`Facts::trusted`]) and asks nothing. `knows(k)` is membership in the
/// union of the parts ([`Reader::knows`]); [`touched_by_part`] says when to ask again.
pub fn known<'r, R, S>(
    part: &KnownPart<IdOf<R>>,
    node: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    got: &Got<'r, R>,
    law: &SeatLaw,
    spec: &S,
) -> Gather<BTreeSet<KeyOf<R>>, IdOf<R>, KeyOf<R>>
where
    R: RefusedPeerRow,
    S: CutSpec<R>,
{
    if matches!(part, KnownPart::Trusted) {
        return Gather::Done(facts.trusted.clone());
    }
    let env = Env::<R, S> { node, law, spec, facts };
    let mut mine: BTreeSet<Q<R>> = BTreeSet::new();
    let (w, wants) = loop {
        let w = World::new(got, Some(&mine), None);
        let mut wants = Vec::new();
        part_wants(&w, part, node, facts, &mut wants);
        if !grow(got, &mut mine, &wants) {
            break (w, wants);
        }
    };
    let miss = missing(&w, wants);
    if !miss.is_empty() {
        return Gather::Ask { questions: miss, pasts: Vec::new() };
    }
    if let Some(x) = nameless(&w) {
        return Gather::Waits(x);
    }
    let pasts = w.settle();
    if !pasts.is_empty() {
        return Gather::Ask { questions: Vec::new(), pasts };
    }
    if let Some(x) = w.waited(None) {
        return Gather::Waits(x);
    }
    let rooms: BTreeSet<IdOf<R>> = match part {
        KnownPart::Room(g) => w
            .ans(&Question::RoomRoster(Obj::Row(g.clone())))
            .into_iter()
            .filter_map(|r| match r.obj() {
                Some(Obj::Row(o)) if o == *r.id() => Some(o),
                _ => None,
            })
            .collect(),
        _ => BTreeSet::new(),
    };
    let set = w.evaluate(&env, Some(Vec::new()), None, true, |rd| match part {
        KnownPart::Person => rd.known_person(),
        KnownPart::Contacts => rd.known_contacts(),
        _ => rooms.iter().flat_map(|g| rd.known_room(g)).collect(),
    });
    Gather::Done(set)
}

// ---- 1.4 and 1.5 ----------------------------------------------------------------------------------------------------------------
/// Whether bytes with this digest are served (1.4). `answers`: this gather's answer for each held row that commits to the digest, by row id. Any
/// taken: served; else the least wait; else refused by the least refusal; no such row: waits on the digest.
pub fn bytes_of<R: RefusedPeerRow>(
    digest: &<R as RefusedPeerRow>::Digest,
    answers: &BTreeMap<IdOf<R>, TakeOf<R>>,
) -> Bytes<IdOf<R>, KeyOf<R>, <R as RefusedPeerRow>::Digest> {
    if answers.is_empty() {
        return Bytes::Waits(WaitOn::Commit(digest.clone()));
    }
    if answers.values().any(|g| matches!(g, Take::Taken)) {
        return Bytes::Taken;
    }
    if let Some(w) = answers.values().filter_map(|g| if let Take::Waits(w) = g { Some(w) } else { None }).min() {
        return Bytes::Waits(w.clone());
    }
    match answers.values().filter_map(|g| if let Take::NotTaken(i) = g { Some(i) } else { None }).min() {
        Some(i) => Bytes::Refused(i.clone()),
        None => Bytes::Waits(WaitOn::Commit(digest.clone())),
    }
}

/// Whether a room key is returned to a sealed invitation that makes this claim (1.5), from the prepared part alone.
pub fn claim<'r, R, S>(
    node: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    got: &Got<'r, R>,
    law: &SeatLaw,
    spec: &S,
    who: &Claim<KeyOf<R>>,
) -> Gather<RoomKeyAnswer<IdOf<R>>, IdOf<R>, KeyOf<R>>
where
    R: RefusedPeerRow,
    S: CutSpec<R>,
{
    from_prepared(node, facts, got, law, spec, |rd| rd.room_key(who))
}

/// Whether a yes to be shown an address, given to `person` by the node's person, stands (1.5), from the prepared part alone.
pub fn yes<'r, R, S>(
    node: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    got: &Got<'r, R>,
    law: &SeatLaw,
    spec: &S,
    person: &KeyOf<R>,
) -> Gather<Yes<IdOf<R>>, IdOf<R>, KeyOf<R>>
where
    R: RefusedPeerRow,
    S: CutSpec<R>,
{
    from_prepared(node, facts, got, law, spec, |rd| rd.yes(person))
}

fn from_prepared<'r, R, S, T>(
    node: &KeyOf<R>,
    facts: &Facts<IdOf<R>, KeyOf<R>>,
    got: &Got<'r, R>,
    law: &SeatLaw,
    spec: &S,
    f: impl for<'x> FnOnce(&Reader<'x, 'r, R, Ordered<'x, R, S>>) -> T,
) -> Gather<T, IdOf<R>, KeyOf<R>>
where
    R: RefusedPeerRow,
    S: CutSpec<R>,
{
    match prepare(node, facts, got, law, spec) {
        Gather::Done(p) => {
            let env = Env::<R, S> { node, law, spec, facts };
            let w = World::new(got, Some(&p.rests_on), None);
            Gather::Done(w.evaluate(&env, Some(p.refusals), None, false, f))
        }
        Gather::Ask { questions, pasts } => Gather::Ask { questions, pasts },
        Gather::Waits(x) => Gather::Waits(x),
    }
}

// ---- when to ask again --------------------------------------------------------------------------------------------------------
/// May a row of the structure the known set's parts read: a roster change, a vote, a withdrawal, a key record or revocation, an owner-binding.
fn touched_known<R: RefusedPeerRow>(r: &R) -> bool {
    let k = r.row_kinds();
    k.roster_change
        || k.vote
        || r.seat_kind() == SeatKind::Withdraw
        || r.record().is_some()
        || r.key_revocation().is_some()
        || is_binding(r)
}

/// May row `r`, landing or erased, change the answer to the question `q`. The store drops a kept answer by it: it may say yes too often, never no
/// wrongly. Each is the question's own lookup fields against the row's. (A past answer between held rows never changes.)
pub fn touched_by<R: RefusedPeerRow>(q: &Question<IdOf<R>, KeyOf<R>>, r: &R) -> bool {
    match q {
        Question::Refusals(n) => {
            matches!(r.family(), Some(REFUSED_PEER) | Some(ADMISSION))
                && (r.subjects().contains(n) || r.subjects().is_empty())
        }
        Question::Row(i) => r.id() == i,
        Question::Ends(i) => r.seat_kind() == SeatKind::Withdraw && r.target() == Some(i),
        Question::Owners(k) => is_binding(r) && r.obj() == Some(Obj::Key(k.clone())),
        Question::Seats(k) => {
            matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
                && (r.to().contains(k) || r.obj() == Some(Obj::Key(k.clone())))
        }
        Question::Roster(n) | Question::RoomRoster(n) => r.roster_name().as_ref() == Some(n),
        Question::NamersIn(i) => {
            r.row_kinds().vote
                && (r.of() == Some(i) || r.answers() == Some(i) || r.target() == Some(i) || r.names().contains(i))
        }
        Question::IsNamed(i) => r.names().contains(i) || touched_known(r),
        Question::KeyRows(k) => {
            r.record().is_some_and(|x| x.key == k || x.succ_of == Some(k)) || r.key_revocation() == Some(k)
        }
        Question::Contacts(k) => is_binding(r) && r.to().contains(k) && r.for_key().is_some(),
    }
}

/// May row `r`, landing or erased, change this part of the known set (`Trusted` is the caller's own: never).
pub fn touched_by_part<R: RefusedPeerRow>(part: &KnownPart<IdOf<R>>, r: &R) -> bool {
    !matches!(part, KnownPart::Trusted) && touched_known(r)
}
