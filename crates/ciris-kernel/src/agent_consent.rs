//! Does an agent act in a room under its owner's trace consent (CC 4.5.4 "An agent acts in a room under its owner's trace consent
//! (normative)"; CC 3.3.1 `consent:community_trust`). `models/causal_kernel/agent_consent.py`, rules page
//! `models/causal_kernel/AGENT_CONSENT.md`, checked by `check_agent_consent.py`.
//!
//! Two questions, asked over the concluded rows the node holds, with no clock and no arrival order (the `at` of a row is never read):
//!
//! * [`acts_under`]: does this row, signed by an agent's key, act under a consent. For a store that decides whether to **admit** the row
//!   (an act that concludes nothing is not applied), or to **serve** it.
//! * [`may_act`]: may this key act in this room now, reading the roster at the heads the caller names, over every row held. For a screen
//!   that decides whether to **offer** the agent's controls, and for a node about to sign.
//!
//! The reasons come in ONE order in both, and the first that holds is the answer:
//!
//! 0. What is needed to read the row: its family, its room (whose founding row must be held) and its roster head. Unstated: it
//!    **waits**. A room of kind self, or an exemption: [`NotBound`].
//! 1. The key holds no agent seat over the room at the head (an `agent` seat, or a `member` seat of a key the rows know as an agent's:
//!    `seat::registered_agents_held`, a registration that says agent or an agent's voice in a private room, read from every row held): [`NotBound::NoAgentSeat`] for a row; [`MayAct::NotSeated`], or
//!    [`MayAct::Removed`] with the unseat row that ended it, for a key. A person's key never holds one.
//! 2. A missing row or fact: a row in the past not held (a cited row among them: a cite is a parent), or a cited grant with no stated
//!    placement. It **waits**. A grant that stands makes the unstated one of another irrelevant.
//!    **The agent's owner** is read here too: in the acting row's own past ([`seat::owner_at_rows`]; for [`may_act`], over every row held,
//!    [`seat::live_binding`]). No owner-binding of the agent held at all: it **waits** on [`Missing::Owner`] (its own row, which no
//!    stranger can write). A binding held and no one owner reads (two owners, withdrawn, revoked, unaccepted): every grant is
//!    [`NoConsent::NotOwner`]. [`may_act`] waits only on rows that matter to the agent (the roster rows at the heads, its binding, the
//!    grants that count for it with the node bindings that make them, their revocations); [`acts_under`] waits on any row missing from the
//!    row's own past.
//!    **The owners are read by class** (OWNERS.md; the Constitution's answer of 2026-12-24): a grant placed at a PRIVATE room (a community
//!    whose founding record says `membership` private) asks both owners, the node's and the agent's, IN that room
//!    ([`seat::live_binding_in`], [`seat::owner_at_rows_in`]); a grant placed anywhere else asks the general ones. The agent's owner is
//!    read per class of the grant weighed. Where a room's class holds no binding of the agent, that is [`NoConsent::NotOwner`], never a
//!    wait (a stranger can place a grant at any private room); the wait on [`Missing::Owner`] is for no binding of any class at all.
//!    The room the voices' founding rows state ([`crate::seat::SeatRow::room`]) and the room the act states are one `Obj::Row`.
//! 3. Revoked: [`NoConsent::Revoked`]; [`MayAct::Revoked`] names the party and the revocation row.
//! 4. No grant: the row names none, none that names the key, none signed by the node or an owner, or one placed elsewhere
//!    ([`NoConsent`]; [`MayAct::NoGrant`]). A row that names ANY grant of the agent's placed elsewhere concludes nothing, though
//!    another grant it names stands (CC 4.5.4 at rc24 `eb4d3e0a`).
//!
//! Otherwise [`ActsUnder::Acts`] with the least cited grant that stands; [`MayAct::Yes`] with every grant that stands (names the key,
//! signed by the node or an owner, placed at the room or in the Commons) when no revocation is unanswered.
//!
//! **A grant counts only for the agent's own owner.** The owner of the node the grant is placed by (`attested`), read AT THE GRANT in its
//! own past (the owner-binding it names), must be a person who is also the agent's owner; persons by roster, not keys, so a device of the
//! owner counts. Any other grant naming the agent is [`NoConsent::NotOwner`]: no grant to act under, and its revocations and regrants do
//! nothing for this agent. A node whose binding is not in the grant's past, or that has no one owner, is `NotOwner`, never a wait (a
//! stranger could cause one). A stranger's grant cited beside one that counts does not void the row; a grant of the agent's own owner
//! placed elsewhere does.
//!
//! **Revocations**, over a causal past alone (the row's own; for [`may_act`] every row held). A revocation is a row of verb `withdraws`
//! or `recants` whose target is a grant naming the key (ANY such grant, not only the cited one: an agent on two nodes is silenced by one
//! node's revocation until that node answers), or a revocation already so; signed by a party of that grant. A **party** is the person
//! the signer is AT the row ([`seat::person_at`], read through [`party_of`]), else the key: the node and the agent key are parties as
//! keys. A withdrawal of a revocation by the same party is a revocation too (C1.9). A `recants` counts only from the party that signed
//! the grant. Each party is folded apart: party p's revocation is answered only by a grant naming the key that p signs, with the
//! revocation in ITS past; another party's grant never answers it.
//!
//! **The exemptions** ([`EXEMPT`], [`Exemption`]): by FAMILY, never by row kind where a family is stated; an acceptance and a withdrawal
//! are verbs, judged by their target. A key row is exempt where it is about the signer (or the agent's own voice). Any family not in the
//! table, and the families ruled bound (`delivery:{class}`, `act:ack`, `rendezvous:route`, `deferral:response:{outcome}`, a generic
//! `consent:{kind}`), are bound.
//!
//! # Cost
//!
//! [`acts_under`] is per row: it reads that row's past once (a masked copy of the graph for each owner-binding read, [`seat::owner_at_rows`], so
//! the agent's owner once, and the node's owner once per cited grant, each in that grant's own past), then the grants and revocations of the
//! agent in it. Reads are cached within one call, by key and row. [`may_act`] reads the agent's owner and each node's over every row held
//! once ([`seat::live_binding`], and per counting grant). Ask `acts_under` once per row a node admits, not in a loop over a screen.
//!
//! # Facts the store supplies, and what each answers when it is not supplied
//!
//! [`AgentConsentRow`] extends [`RefusedPeerRow`] (so the family is the one that read already needs) and, through it, the seat's and the
//! key lane's reads (`signer`, `subjects`, `cites`, `head`, `to`, `cosigners`). **No default is permissive.** What a row leaves unsaid
//! is a row that waits (family, room, head, a placement, a key row's subject) or one that gives no consent (no cites, no subjects, no
//! attester), never one that acts. The methods whose silent default would read a revocation as no revocation, or a grant as placed
//! right, are **required**: [`AgentConsentRow::act_room`], [`AgentConsentRow::act_verb`], [`AgentConsentRow::act_targets`] and
//! [`AgentConsentRow::grant_placed`].
//!
//! A row whose parents are not all held waits on the least one that is missing. Rows that are held but did not conclude are not read as
//! revocations or as grants.

use crate::consent::Reading;
use crate::consent_state::{party_of, Party};
use crate::cut::CutSpec;
use crate::layers::{Concluded, Past};
use crate::refused_peer::RefusedPeerRow;
use crate::seat::{self, CommunityKind, Obj, SeatKind, SeatLaw};
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;
use core::cell::RefCell;

/// The family of an owner's trace consent: the grant an agent acts under.
pub const GRANT: &str = "consent:community_trust";

/// What an act is, where a row states one: the verb of an acceptance or of a withdrawal.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Verb {
    /// `accepts`: an acceptance of a seat.
    Accepts,
    /// `withdraws`: the signer's withdrawal of a row.
    Withdraws,
    /// `recants`: a withdrawal of a grant that only its attester makes.
    Recants,
}

/// Where a grant says it is placed.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum GrantPlace<I> {
    /// In this room.
    Room(I),
    /// In the Commons: every room.
    Commons,
    /// The row states no placement. The answer waits on it; it is never read as the room asked about.
    Unstated,
}

/// A row as the agent-consent read sees it: the refused-peer read's fields (the family, and through it the seat's and the key lane's),
/// and what an acting row, a grant and a revocation state.
///
/// Read besides: [`SeatRow::cites`](crate::seat::SeatRow::cites) (the grants a row cites; **empty reads as citing none**, so no row acts), [`SeatRow::head`](crate::seat::SeatRow::head) (the
/// roster head the row names; **empty reads as unstated**, and the row waits), [`SeatRow::subjects`](crate::seat::SeatRow::subjects) (the keys a grant names; empty: it
/// names none), [`SeatRow::to`](crate::seat::SeatRow::to) and [`SeatRow::cosigners`](crate::seat::SeatRow::cosigners) (an offer's keys), [`SeatRow::seat_kind`](crate::seat::SeatRow::seat_kind).
pub trait AgentConsentRow: RefusedPeerRow {
    /// The room the row acts in (a group's founding row; an object that is a key is a self roster, which binds nothing). **Required**.
    /// `None`: the row states none, and it waits.
    fn act_room(&self) -> Option<Obj<Self::Id, Self::Key>>;
    /// The verb the row states: `accepts`, `withdraws` or `recants`. `None`: it states none (the crate still reads a seat acceptance and a
    /// seat withdrawal by their kind, and `membership:acceptance` and `membership:resignation` by their family). **Required**: an adapter
    /// that left it unsaid would read a revocation as no revocation, and the agent as free to act.
    fn act_verb(&self) -> Option<Verb>;
    /// What a withdrawal, a recant or an acceptance is OF: the rows it targets. **Required**. A row that states none is read as exempt
    /// from nothing and revoking nothing: an acceptance or a withdrawal with no target is bound.
    fn act_targets(&self) -> &[Self::Id];
    /// On a grant: where it is placed. **Required**, with no default: an adapter that left it unsaid would place every grant in every
    /// room. [`GrantPlace::Unstated`] makes the answer wait.
    fn grant_placed(&self) -> GrantPlace<Self::Id>;
    /// On a grant: the key that attested it (the node), whose owner-binding in the grant's own past makes the grant the agent's owner's
    /// or not. `None`: states none, and the grant counts for nobody ([`NoConsent::NotOwner`]).
    fn grant_attested(&self) -> Option<&Self::Key> {
        None
    }
    /// On a `key:*` row: the key it is about. `None`: unstated, and the row waits.
    fn key_about(&self) -> Option<&Self::Key> {
        None
    }
    /// On an `identity:*` row: the `identity_key_id` it is about. `None`: unstated, and the row waits.
    fn identity_key(&self) -> Option<&Self::Key> {
        None
    }
    /// The agent's own voice key: a store fact, never a row. An `identity:occurrence_revocation` about it is the agent's own. `None`
    /// (the default): the store states none, and an identity row about any key but the signer's is bound.
    fn agent_voice(&self) -> Option<&Self::Key> {
        None
    }
}

/// The exemptions: why a row binds nothing on the agent that signs it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Exemption {
    /// Its acceptance of its own seat.
    Acceptance,
    /// Its withdrawal of its seat, of its own rows, of a grant naming it.
    Withdrawal,
    /// Its own key rows.
    KeyRows,
    /// Its own consent rows.
    ConsentRows,
    /// Its `view_consent` rows.
    ViewConsent,
    /// The rows that carry the room's encryption.
    Encryption,
    /// The rows that carry the room's delivery.
    Delivery,
    /// A deferral it raises.
    Deferral,
    /// A row it signs as a scorer.
    Capacity,
}

/// The exemption table, by family (the registry's exact strings, CC 3.1; `{..}` and `*` stand for any non-empty rest). An acceptance and a
/// withdrawal are by verb, not here. **A family not listed is bound.** Placed 2026-12-24.
pub const EXEMPT: &[(Exemption, &[&str])] = &[
    (Exemption::KeyRows, &["key:record", "key:revocation", "identity:occurrence", "identity:occurrence_revocation"]),
    (
        Exemption::ConsentRows,
        &[
            "consent:state:{stance}",
            "consent:stream:{kind}",
            "consent:deletion_sla:{days}",
            "consent:deletion_complete",
            "consent:decay:{stage}",
            "consent:partnership_grant",
            "consent:partnership_accept",
            "consent:scope:{kind}",
            "consent:replication:{version}",
            GRANT,
        ],
    ),
    (Exemption::ViewConsent, &["view_consent:{class}"]),
    (Exemption::Encryption, &["mls:leaf_vouch", "mls:key_package", "mls:commit", "mls:welcome", "key_grant:{axis}"]),
    (Exemption::Delivery, &["delivery_ack:{stream_id}", "custody:ack"]),
    (Exemption::Deferral, &["deferral:request"]),
    (Exemption::Capacity, &["capacity:*"]),
];

/// A fact a row did not state.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Fact {
    /// The row's family.
    Family,
    /// The row's room.
    Room,
    /// The roster head the row names.
    Head,
    /// The placement of a grant.
    Placed,
    /// The key a `key:*` row is about.
    About,
    /// The identity an `identity:*` row is about.
    IdentityKeyId,
}

/// What an answer waits on.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Missing<I, K> {
    /// A row not held (a room's founding row, a cited row, a row in the past, a target).
    Row(I),
    /// A fact the row states none of.
    Fact {
        /// Which fact.
        fact: Fact,
        /// The row that states none.
        row: I,
    },
    /// The agent's own owner-binding: no row of it is held at all (a binding needs the owned key's own signature, so no stranger can
    /// cause this wait).
    Owner(K),
}

/// Why a row binds nothing on the key that signed it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum NotBound {
    /// The room is a self roster (a person's own key list): nothing binds an agent there.
    SelfRoom,
    /// The key holds no agent seat over the room at the row's head.
    NoAgentSeat,
    /// An exemption holds.
    Exempt(Exemption),
}

/// Why a row that is bound concludes nothing.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum NoConsent {
    /// A revocation in the row's past of a grant naming the key is unanswered.
    Revoked,
    /// The row cites no grant.
    NoGrant,
    /// The cited grant does not name the key.
    NotNamed,
    /// The cited grant is signed by neither the node nor an owner.
    GrantAuthor,
    /// The cited grant names the key but is not its owner's: the node it is placed by is not owned (read in the grant's own past) by the
    /// person who owns the key. A stranger's grant is no grant, and its revocations and regrants do nothing for this key.
    NotOwner,
    /// A grant the row cites is placed in another room.
    PlacedElsewhere,
}

/// Does a row act under a consent: [`acts_under`].
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum ActsUnder<I, K> {
    /// A rule that is no consent's binds nothing on it.
    NotBound(NotBound),
    /// It acts under this cited grant (the least that stands).
    Acts(I),
    /// It is bound and concludes nothing.
    Nothing(NoConsent),
    /// It waits.
    Waits(Missing<I, K>),
}

/// May a key act in a room: [`may_act`].
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum MayAct<I, K> {
    /// Yes: every grant that stands, sorted.
    Yes(Vec<I>),
    /// The key holds no agent seat over the room at the heads.
    NotSeated,
    /// Its agent seat was ended by a concluded unseat (the least id): whether that is in force or lifted is the window's to say.
    Removed(I),
    /// It waits.
    Waits(Missing<I, K>),
    /// A revocation is unanswered: the party that made it, and its row (the least id where several).
    Revoked {
        /// The party that revoked.
        party: Party<K>,
        /// The revocation row.
        row: I,
    },
    /// No grant stands: none held names the key, none is signed by the node or an owner, or each is placed elsewhere.
    NoGrant,
}

type IdOf<R> = <R as Row>::Id;
type KeyOf<R> = <R as Row>::Key;

enum Ex<I, K> {
    No,
    Is(Exemption),
    Wait(Missing<I, K>),
}

// one grant, apart from revocations
enum Gs<I> {
    Stands,
    Waits(I),
    Nothing(NoConsent),
}

// an owner-binding read: the owner and every binding row that seats it
type Binding<R> = Option<(KeyOf<R>, BTreeSet<IdOf<R>>)>;

// the agent's owner: a party, a wait on its own binding (none of it held), or no one owner reads
enum Ko<K> {
    Ok(Party<K>),
    Waits(K),
    None,
}

struct Cx<'c, 'a, R: AgentConsentRow, S: CutSpec<R>> {
    c: &'c Concluded<'a, R>,
    law: &'c SeatLaw,
    spec: &'c S,
    // the owner-bindings read, by key and the row read at (None: over every row held)
    // and the class asked (`None`: the general owner; `Some(room)`: the owner in that room, OWNERS.md)
    owners: RefCell<BTreeMap<(KeyOf<R>, Option<usize>, Option<Obj<IdOf<R>, KeyOf<R>>>), Binding<R>>>,
    // the owner of the agent at the row an ADDED key signs, by [`seat::agent_owner_at_row`] (the binding that stands in the row's own past): (agent, row, owner)
    added_owner: RefCell<Option<(KeyOf<R>, usize, KeyOf<R>)>>,
}

// the party of a consent row is the person its signer is at that row ([`seat::person_at`]); `counts` and `owner` are not read by
// [`party_of`]
impl<R: AgentConsentRow, S: CutSpec<R>> Reading<IdOf<R>, KeyOf<R>> for Cx<'_, '_, R, S> {
    fn counts(&self, _row: &IdOf<R>, _key: &KeyOf<R>) -> bool {
        true
    }
    fn person(&self, key: &KeyOf<R>, row: &IdOf<R>, _inclusive: bool) -> Option<KeyOf<R>> {
        let i = self.c.g.idx(row)?;
        match seat::person_at(self.c, i, self.law, self.spec, key, &seat::Place::Any)? {
            Obj::Key(p) => Some(p),
            Obj::Row(_) => None,
        }
    }
    fn owner(&self, _node: &KeyOf<R>, _row: Option<&IdOf<R>>, _inclusive: bool) -> Option<KeyOf<R>> {
        None
    }
}

fn stated(f: Option<&str>) -> Option<&str> {
    f.filter(|s| !s.is_empty() && *s != "unknown")
}

// a family against the table's patterns: `{..}` and `*` are any non-empty rest
fn fam_match(fam: &str, pats: &[&str]) -> bool {
    pats.iter().any(|p| match p.find(['{', '*']) {
        None => fam == *p,
        Some(cut) => fam.len() > cut && fam.starts_with(&p[..cut]),
    })
}

fn verb_of<R: AgentConsentRow>(r: &R) -> Option<Verb> {
    r.act_verb()
        .or(match r.seat_kind() {
            SeatKind::Accept => Some(Verb::Accepts),
            SeatKind::Withdraw => Some(Verb::Withdraws),
            _ => None,
        })
        .or(match r.family() {
            Some("membership:acceptance") => Some(Verb::Accepts),
            Some("membership:resignation") => Some(Verb::Withdraws),
            _ => None,
        })
}

// row t is an offer or acceptance that seats k: its own seat
fn seats_k<R: AgentConsentRow>(t: &R, k: &KeyOf<R>) -> bool {
    matches!(t.seat_kind(), SeatKind::Offer | SeatKind::Accept)
        && (t.signer() == k || t.to().contains(k) || t.cosigners().contains(k))
}

impl<'c, 'a, R: AgentConsentRow, S: CutSpec<R>> Cx<'c, 'a, R, S> {
    fn row(&self, i: usize) -> &'a R {
        self.c.g.row(i)
    }

    /// Whose the row `i` is, by the one function of whose a row is ([`seat::agent_counts`], over the row's own past and the row): `No` where no add of an agent
    /// is held in that past (the signer is then itself). The reference is `agent_consent.signs_as`.
    fn signs_as(&self, i: usize) -> seat::AgentCount<KeyOf<R>, IdOf<R>> {
        match self.added_rows(i) {
            Some(rows) => seat::agent_counts(self.law, &rows, self.c.g.row(i).id(), &self.person_fn(i)),
            None => seat::AgentCount::No,
        }
    }

    /// The rows the agent's keys are read over at row `i`: its own past and the row; `None` where no add of an agent is held in that past.
    fn added_rows(&self, i: usize) -> Option<Vec<&R>> {
        let g = &self.c.g;
        let mut rows: Vec<&R> = g.past(i, false).into_iter().map(|q| g.row(q)).collect();
        // the ends the reader holds beside the row take its authority where they do not reach it (K4): as the room's reading of an added key gets them
        let held = self.spec.held_agent_ends();
        if !rows.iter().any(|q| q.agent_add().is_some()) {
            return None;
        }
        rows.extend(held.iter());
        rows.push(g.row(i));
        Some(rows)
    }

    fn person_fn(&self, i: usize) -> impl Fn(&KeyOf<R>) -> KeyOf<R> + '_ {
        move |k: &KeyOf<R>| match seat::person_at(self.c, i, self.law, self.spec, k, &seat::Place::Any) {
            Some(Obj::Key(p)) => p,
            _ => k.clone(),
        }
    }

    /// The owner of the agent at row `i` where an added key signs it ([`seat::agent_owner_at_row`]): AGENT_KEYS.md K5, "A stays the agent's name, and its added keys speak for it
    /// while the binding stands". The reference is `agent_consent.acts_under`.
    fn added_owner_at(&self, i: usize) -> Option<KeyOf<R>> {
        let rows = self.added_rows(i)?;
        seat::agent_owner_at_row(self.law, &rows, self.c.g.row(i).id(), &self.person_fn(i)).map(|(o, _)| o)
    }

    fn id_of(&self, i: usize) -> IdOf<R> {
        self.row(i).id().clone()
    }

    // the party a key is at row `at`: its person there, else the key (consent_state::party_of)
    fn party_at(&self, at: usize, key: &KeyOf<R>) -> Party<KeyOf<R>> {
        party_of(self, key, self.row(at).id())
    }

    // the owner-binding of `key` in the class `room` asks (`None`: the general owner; `Some(room)`: the owner in that room, OWNERS.md):
    // read in row `at`'s own causal past ([`seat::owner_at_rows`], [`seat::owner_at_rows_in`]), or over every row held
    // ([`seat::live_binding`], [`seat::live_binding_in`]); never from a row that did not conclude
    fn owner_binding(&self, key: &KeyOf<R>, at: Option<usize>, room: Option<&Obj<IdOf<R>, KeyOf<R>>>) -> Binding<R> {
        if let (Some(i), None, Some((a, r, o))) = (at, room, self.added_owner.borrow().as_ref()) {
            if i == *r && key == a {
                return Some((o.clone(), BTreeSet::new()));
            }
        }
        let memo = (key.clone(), at, room.cloned());
        if let Some(v) = self.owners.borrow().get(&memo) {
            return v.clone();
        }
        let v = match (at, room) {
            (None, None) => seat::live_binding(self.c, self.law, self.spec, key),
            (None, Some(r)) => seat::live_binding_in(self.c, self.law, self.spec, key, r),
            (Some(i), None) => seat::owner_at_rows(self.c, self.law, self.spec, key, &[i]).into_iter().next().flatten(),
            (Some(i), Some(r)) => {
                seat::owner_at_rows_in(self.c, self.law, self.spec, key, r, &[i]).into_iter().next().flatten()
            }
        };
        self.owners.borrow_mut().insert(memo, v.clone());
        v
    }

    // the class a grant asks (OWNERS.md; agreed by the Constitution 2026-12-24): a grant placed at a PRIVATE room (a community whose
    // founding record says `membership` private) asks both owners, the node's and the agent's, IN that room; a grant placed anywhere
    // else (a household, a community by public keys, the Commons) or not placed asks the general ones. The room is the
    // object the voices' founding rows state ([`SeatRow::room`]) and the acts state: one and the same `Obj::Row`
    fn grant_room(&self, gi: usize) -> Option<Obj<IdOf<R>, KeyOf<R>>> {
        let GrantPlace::Room(p) = self.row(gi).grant_placed() else { return None };
        let private = self.c.g.idx(&p).map(|j| self.row(j)).is_some_and(|g| seat::founding(g) && g.private_room());
        private.then(|| Obj::Row(p))
    }

    // the agent k's owner in the class `room` asks, read in row `at`'s past (or over every row held): a party, a wait on `owner:k` where
    // no binding of k is held at all (the general class only: a stranger can place a grant at any private room), or none where a
    // binding is held and no one owner of the class reads (two owners, withdrawn, revoked, unaccepted), or where none of a room's
    // class is held
    fn kowner(&self, k: &KeyOf<R>, at: Option<usize>, room: Option<&Obj<IdOf<R>, KeyOf<R>>>) -> Ko<KeyOf<R>> {
        match self.owner_binding(k, at, room) {
            None => {
                let held = self.c.cs().iter().map(|&q| self.row(q)).any(|q| {
                    q.seat_kind() == SeatKind::Offer
                        && q.scope().is_some_and(|w| w.as_ref() == "owner")
                        && q.obj() == Some(Obj::Key(k.clone()))
                });
                if held || room.is_some() {
                    Ko::None
                } else {
                    Ko::Waits(k.clone())
                }
            }
            Some((owner, _)) => Ko::Ok(match at {
                Some(i) => self.party_at(i, &owner),
                None => match seat::person_in_all(self.c, self.law, self.spec, &owner) {
                    Some(Obj::Key(p)) => Party::Person(p),
                    _ => Party::Unresolved(owner),
                },
            }),
        }
    }

    // a grant counts for agent k only where the node's owner at the grant (read in its own past, in the class the grant asks) is the
    // person who is k's owner in that class, read in the acting row `own`'s past (`None`: over every row held)
    fn counts(&self, gi: usize, k: &KeyOf<R>, own: Option<usize>) -> bool {
        let Some(node) = self.row(gi).grant_attested() else { return false };
        let room = self.grant_room(gi);
        let Ko::Ok(kp) = self.kowner(k, own, room.as_ref()) else { return false };
        if node == k {
            return false;
        }
        match self.owner_binding(node, Some(gi), room.as_ref()) {
            Some((owner, _)) => self.party_at(gi, &owner) == kp,
            None => false,
        }
    }

    // a grant naming k: family `consent:community_trust`, k among its subjects, and no withdrawal itself
    fn is_grant(&self, i: usize, k: &KeyOf<R>) -> bool {
        let g = self.row(i);
        stated(g.family()) == Some(GRANT)
            && g.subjects().contains(k)
            && !matches!(verb_of(g), Some(Verb::Withdraws | Verb::Recants))
    }

    // the concluded rows of a row's past, ascending
    fn past_of(&self, i: usize) -> Vec<usize> {
        self.c.g.past(i, false).into_iter().filter(|&q| self.c.concluded(q)).collect()
    }

    // does key k hold an agent seat over `room` at `heads`, over the concluded rows `past` (ascending indices)
    fn agent_seat(&self, k: &KeyOf<R>, room: &IdOf<R>, heads: &[IdOf<R>], past: &[usize]) -> bool {
        if self.c.g.is_empty() {
            return false;
        }
        // no row is being read: the index is never asked of the past `members_at` builds from `past`
        let p = Past::new(&self.c.g, 0, past);
        let obj = Obj::Row(room.clone());
        // an `agent` seat, or a member's seat that is an agent's PLACE: the row that gave it is the key's own `agent` word or has it in
        // its past (`KEY_KIND.md` 5a; [`seat::placed_at`]). A word the seating row does not have in its past changes nothing in the seat
        seat::members_at(&p, self.law, self.spec, &obj, heads, seat::AGENT).contains(k)
            || seat::placed_at(&p, self.law, self.spec, &obj, heads, "member", true).contains(k)
    }

    // a concluded unseat of k's agent seat over room: the least id. An unseat of its `member` seat is one where that seat was an agent's
    // place at the heads the unseat names, read over the unseat's own past. The reference is `agent_consent.removal_of`.
    fn removal_of(&self, k: &KeyOf<R>, room: &IdOf<R>) -> Option<IdOf<R>> {
        let g = &self.c.g;
        let obj = Obj::Row(room.clone());
        let agent_member = |qi: usize| {
            let past: Vec<usize> = self.c.cs().iter().copied().filter(|&x| g.in_past(x, qi)).collect();
            let p = Past::new(g, qi, &past);
            seat::placed_at(&p, self.law, self.spec, &obj, g.row(qi).head(), "member", true).contains(k)
        };
        self.c
            .cs()
            .iter()
            .copied()
            .filter(|&qi| {
                let q = g.row(qi);
                q.seat_kind() == SeatKind::Unseat
                    && q.obj().as_ref() == Some(&obj)
                    && q.to().contains(k)
                    && q.scope()
                        .is_some_and(|s| s.as_ref() == seat::AGENT || (s.as_ref() == "member" && agent_member(qi)))
            })
            .map(|qi| g.row(qi).id().clone())
            .min()
    }

    // the least id that a row among `roots` (and each root's past) names as a parent and that is not held
    fn unheld(&self, roots: &[usize], extra: &[IdOf<R>]) -> Option<IdOf<R>> {
        let g = &self.c.g;
        let mut miss: BTreeSet<IdOf<R>> = extra.iter().filter(|x| g.idx(x).is_none()).cloned().collect();
        let mut seen: BTreeSet<usize> = BTreeSet::new();
        for &i in roots {
            seen.insert(i);
            seen.extend(g.past(i, false));
        }
        for i in seen {
            miss.extend(crate::parents(g.row(i)).filter(|p| g.idx(p).is_none()).cloned());
        }
        miss.into_iter().next()
    }

    // which exemption the row is, if any; a target not held waits
    fn exempt(&self, i: usize) -> Ex<IdOf<R>, KeyOf<R>> {
        let r = self.row(i);
        let k = r.signer();
        let fam = stated(r.family()).unwrap_or("");
        if fam == "membership:resignation" {
            return Ex::Is(Exemption::Withdrawal); // it ends the member's own stay and names no target
        }
        if let Some(v) = verb_of(r) {
            let ts = r.act_targets();
            if !ts.is_empty() {
                let mut ok = true;
                for t in ts {
                    let Some(ti) = self.c.g.idx(t) else { return Ex::Wait(Missing::Row(t.clone())) };
                    let tt = self.row(ti);
                    ok &= match v {
                        Verb::Accepts => {
                            matches!(tt.seat_kind(), SeatKind::Offer | SeatKind::Proposal) && tt.to().contains(k)
                        }
                        Verb::Withdraws | Verb::Recants => tt.signer() == k || seats_k(tt, k) || self.is_grant(ti, k),
                    };
                }
                if ok {
                    return Ex::Is(if v == Verb::Accepts { Exemption::Acceptance } else { Exemption::Withdrawal });
                }
            }
        }
        for (ex, fams) in EXEMPT {
            if !fam_match(fam, fams) {
                continue;
            }
            if *ex == Exemption::KeyRows {
                let (fact, about) = if fam.starts_with("key:") {
                    (Fact::About, r.key_about())
                } else {
                    (Fact::IdentityKeyId, r.identity_key())
                };
                match about {
                    None => return Ex::Wait(Missing::Fact { fact, row: r.id().clone() }),
                    Some(a) if a != k && Some(a) != r.agent_voice() => continue,
                    Some(_) => {}
                }
            }
            return Ex::Is(*ex);
        }
        Ex::No
    }

    // the parties of grant g: its attester and the keys it names, each read at g
    fn parties_of(&self, gi: usize) -> BTreeSet<Party<KeyOf<R>>> {
        let g = self.row(gi);
        g.subjects().iter().chain(g.grant_attested()).map(|key| self.party_at(gi, key)).collect()
    }

    // the revocations of grants naming k among `past`: (the revocation, the grant it ends, its party), in the order they stand
    fn revocations(&self, k: &KeyOf<R>, past: &[usize], own: Option<usize>) -> Vec<(usize, usize, Party<KeyOf<R>>)> {
        let g = &self.c.g;
        let mut rows: Vec<usize> = past.to_vec();
        rows.sort_by(|&a, &b| (g.level(a), g.row(a).id()).cmp(&(g.level(b), g.row(b).id())));
        let mut root: BTreeMap<usize, (usize, Party<KeyOf<R>>)> = BTreeMap::new();
        let mut order: Vec<usize> = Vec::new();
        for w in rows {
            let wr = self.row(w);
            let Some(v @ (Verb::Withdraws | Verb::Recants)) = verb_of(wr) else { continue };
            for t in wr.act_targets() {
                let Some(ti) = g.idx(t) else { continue };
                // a grant naming k, or a revocation already so (a withdrawal of a revocation is a revocation, C1.9)
                let (gi, via_root) = if self.is_grant(ti, k) && self.counts(ti, k, own) {
                    (ti, false)
                } else if let Some((gj, _)) = root.get(&ti) {
                    (*gj, true)
                } else {
                    continue;
                };
                let pw = self.party_at(w, wr.signer());
                if via_root {
                    if root.get(&ti).is_some_and(|(_, p)| *p != pw) {
                        continue;
                    }
                } else if !self.parties_of(gi).contains(&pw) {
                    continue;
                }
                if v == Verb::Recants && pw != self.party_at(gi, self.row(gi).signer()) {
                    continue; // only the grant's attester recants (read: the party that signed it)
                }
                root.insert(w, (gi, pw));
                order.push(w);
                break;
            }
        }
        order.into_iter().filter_map(|w| root.remove(&w).map(|(gi, p)| (w, gi, p))).collect()
    }

    // party p's own grant in `past`, naming k, with revocation `v` in its past
    fn answered(&self, k: &KeyOf<R>, past: &[usize], v: usize, p: &Party<KeyOf<R>>, own: Option<usize>) -> bool {
        past.iter().any(|&q| {
            self.is_grant(q, k)
                && self.counts(q, k, own)
                && self.party_at(q, self.row(q).signer()) == *p
                && self.c.g.in_past(v, q)
        })
    }

    // the unanswered revocation (row, party) of a grant naming k over `past`: the least id where several
    fn unanswered(&self, k: &KeyOf<R>, past: &[usize], own: Option<usize>) -> Option<(usize, Party<KeyOf<R>>)> {
        self.revocations(k, past, own)
            .into_iter()
            .filter(|(v, _, p)| !self.answered(k, past, *v, p, own))
            .map(|(v, _, p)| (v, p))
            .min_by(|a, b| self.row(a.0).id().cmp(self.row(b.0).id()))
    }

    // one grant g that may name k, apart from revocations
    fn grant_state(&self, k: &KeyOf<R>, room: &IdOf<R>, gi: usize, own: Option<usize>) -> Gs<IdOf<R>> {
        let g = self.row(gi);
        if !g.subjects().contains(k) {
            return Gs::Nothing(NoConsent::NotNamed);
        }
        let attested = g.grant_attested();
        let ok = Some(g.signer()) == attested
            || g.subjects()
                .iter()
                .any(|s| s != k && Some(s) != attested && self.party_at(gi, g.signer()) == self.party_at(gi, s));
        if !ok {
            return Gs::Nothing(NoConsent::GrantAuthor);
        }
        if !self.counts(gi, k, own) {
            return Gs::Nothing(NoConsent::NotOwner); // a stranger's grant naming k: no grant to act under
        }
        match g.grant_placed() {
            GrantPlace::Unstated => Gs::Waits(g.id().clone()),
            GrantPlace::Room(p) if p == *room => Gs::Stands,
            GrantPlace::Commons => Gs::Stands,
            GrantPlace::Room(_) => Gs::Nothing(NoConsent::PlacedElsewhere),
        }
    }
}

fn placed_wait<I: Clone, K>(g: &I) -> Missing<I, K> {
    Missing::Fact { fact: Fact::Placed, row: g.clone() }
}

/// Does the row `row`, signed by an agent's key, act under a consent: the reasons in the module's order. `c` is the concluded set the
/// node holds; `law` and `spec` are the seat's, as every read of the crate takes them.
///
/// A row not held waits on itself. A row that is held but did not conclude is read as any row (its person is none).
pub fn acts_under<R: AgentConsentRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    row: &IdOf<R>,
) -> ActsUnder<IdOf<R>, KeyOf<R>> {
    acts_under_in(c, law, spec, row, false)
}

/// Whether the act `p.row()`, signed by an agent's key as a deputy under its edge, acts under its owner's trace consent: the one reading,
/// [`acts_under`], asked as a deputy's act (no agent seat is asked: the rule is "of the agent and not of the seat", D5 of the Constitution's
/// session, 2027-01-02, CIRISConstitution#338, derived; the steward may overturn it, #328). `p` is the act's own past, as the conclusion rule gets
/// it. A host that fills [`CutSpec::deputy_consent`] calls it. The act is read as concluded (an owner is read at a concluded row), in a set whose
/// own reads are told that the act is asked (`DeputyAsked`), so the asking does not ask itself. The reference is `seat.deputy_agent_consent`.
pub fn deputy_acts_under<R: AgentConsentRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let g = p.graph();
    let Some(i) = g.idx(p.row().id()) else { return false };
    let mut flags = alloc::vec![false; g.len()];
    for q in p.ancestors().iter() {
        flags[*q] = true;
    }
    flags[i] = true;
    let c = Concluded::with(g.clone(), Some(flags));
    let asked = crate::cut::DeputyAsked { inner: spec };
    matches!(acts_under_in(&c, law, &asked, p.row().id(), true), ActsUnder::Acts(_) | ActsUnder::NotBound(_))
}

fn acts_under_in<R: AgentConsentRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    row: &IdOf<R>,
    deputy: bool,
) -> ActsUnder<IdOf<R>, KeyOf<R>> {
    let cx = Cx { c, law, spec, owners: RefCell::new(BTreeMap::new()), added_owner: RefCell::new(None) };
    let g = &c.g;
    let Some(i) = g.idx(row) else { return ActsUnder::Waits(Missing::Row(row.clone())) };
    let r = cx.row(i);
    // whose the row is: the agent its signer signs as at the row (CC 3.3.6, "What an added key signs": "the key needs no owner-binding of its own"), by the one
    // answer [`seat::agent_counts`]; the consent, the seat, the grants and the removal read below are that agent's. A key that is no added key is itself
    let agent = match cx.signs_as(i) {
        seat::AgentCount::Wait(w) => return ActsUnder::Waits(Missing::Row(w)),
        seat::AgentCount::Agent(a) => a,
        seat::AgentCount::No => r.signer().clone(),
    };
    if &agent != r.signer() {
        if let Some(o) = cx.added_owner_at(i) {
            *cx.added_owner.borrow_mut() = Some((agent.clone(), i, o));
        }
    }
    let k = &agent;
    let fact = |fact: Fact| ActsUnder::Waits(Missing::Fact { fact, row: row.clone() });
    if stated(r.family()).is_none() {
        return fact(Fact::Family);
    }
    let Some(room_obj) = r.act_room() else { return fact(Fact::Room) };
    let kind = seat::kind_of(law, &|x: &IdOf<R>| g.idx(x).map(|j| g.row(j)), &room_obj);
    let room = match (&room_obj, kind) {
        (Obj::Key(_), _) | (_, Some(CommunityKind::SelfRoster)) => return ActsUnder::NotBound(NotBound::SelfRoom),
        (Obj::Row(id), None) => return ActsUnder::Waits(Missing::Row(id.clone())),
        (Obj::Row(id), Some(_)) => id.clone(),
    };
    match cx.exempt(i) {
        Ex::Wait(w) => return ActsUnder::Waits(w),
        Ex::Is(e) => return ActsUnder::NotBound(NotBound::Exempt(e)),
        Ex::No => {}
    }
    let heads = r.head();
    if heads.is_empty() {
        return fact(Fact::Head);
    }
    let past = cx.past_of(i);
    // a deputy's act is bound whether or not its key holds a seat (D5)
    if !deputy && !cx.agent_seat(k, &room, heads, &past) {
        return ActsUnder::NotBound(NotBound::NoAgentSeat);
    }
    let cites = r.cites();
    let mut roots = alloc::vec![i];
    let mut cg: Vec<usize> = Vec::new();
    for x in cites {
        if let Some(xi) = g.idx(x) {
            roots.push(xi);
            if stated(cx.row(xi).family()) == Some(GRANT) {
                cg.push(xi);
            }
        }
    }
    let miss = cx.unheld(&roots, cites);
    cg.sort_by(|&a, &b| g.row(a).id().cmp(g.row(b).id()));
    cg.dedup();
    // the owners are read in this row's past, each in the class of the grant weighed
    let own = Some(i);
    let states: Vec<(usize, Gs<IdOf<R>>)> = cg.iter().map(|&gi| (gi, cx.grant_state(k, &room, gi, own))).collect();
    // an agent with no binding at all waits on its owner: for the first cited grant whose class says so, or, citing none, the general
    let kwait = if cg.is_empty() {
        Some(cx.kowner(k, own, None))
    } else {
        cg.iter().map(|&gi| cx.kowner(k, own, cx.grant_room(gi).as_ref())).find(|x| matches!(x, Ko::Waits(_)))
    };
    if let (None, Some(Ko::Waits(owner))) = (&miss, &kwait) {
        return ActsUnder::Waits(Missing::Owner(owner.clone()));
    }
    let stands = states.iter().any(|(_, x)| matches!(x, Gs::Stands));
    let wait: Option<Missing<IdOf<R>, KeyOf<R>>> = match &miss {
        Some(m) => Some(Missing::Row(m.clone())),
        None => states.iter().find_map(|(_, x)| match x {
            Gs::Waits(gid) => Some(placed_wait(gid)),
            _ => None,
        }),
    };
    let rev = cx.unanswered(k, &past, own);
    if let Some(w) = &wait {
        if !stands || miss.is_some() {
            return ActsUnder::Waits(w.clone());
        }
    }
    if rev.is_some() {
        return ActsUnder::Nothing(NoConsent::Revoked);
    }
    if let Some(w) = wait {
        return ActsUnder::Waits(w); // a cited grant whose placement is unread may be one placed elsewhere
    }
    // CC 4.5.4: "A row that names a grant placed anywhere else concludes nothing", whatever other grant it names
    if states.iter().any(|(_, x)| matches!(x, Gs::Nothing(NoConsent::PlacedElsewhere))) {
        return ActsUnder::Nothing(NoConsent::PlacedElsewhere);
    }
    for (gi, x) in &states {
        if matches!(x, Gs::Stands) {
            return ActsUnder::Acts(cx.id_of(*gi));
        }
    }
    match states.first() {
        Some((_, Gs::Nothing(why))) => ActsUnder::Nothing(*why),
        _ => ActsUnder::Nothing(NoConsent::NoGrant),
    }
}

/// May key `key` act in `room` now, reading the roster at `heads` (the caller's: a node about to sign, a screen), over every row held:
/// the module's reasons, in its order. Rows that are not concluded are not read.
pub fn may_act<R: AgentConsentRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    key: &KeyOf<R>,
    room: &IdOf<R>,
    heads: &[IdOf<R>],
) -> MayAct<IdOf<R>, KeyOf<R>> {
    let cx = Cx { c, law, spec, owners: RefCell::new(BTreeMap::new()), added_owner: RefCell::new(None) };
    let g = &c.g;
    if !cx.agent_seat(key, room, heads, c.cs()) {
        return match cx.removal_of(key, room) {
            Some(rm) => MayAct::Removed(rm),
            None => MayAct::NotSeated,
        };
    }
    // the owners are read over every row held, each in the class of the grant weighed
    let own: Option<usize> = None;
    let mut cand: Vec<usize> = c.cs().iter().copied().filter(|&q| cx.is_grant(q, key)).collect();
    cand.sort_by(|&a, &b| g.row(a).id().cmp(g.row(b).id()));
    let mine: Vec<usize> = cand.iter().copied().filter(|&q| cx.counts(q, key, own)).collect();
    // the rows that matter to the agent: the roster heads, its owner-binding, the grants that count for it with the node bindings
    // that make them, their revocations; a gap in any other row, a stranger's included, is nobody's wait
    let mut matter: BTreeSet<IdOf<R>> = heads.iter().cloned().collect();
    if let Some((_, bs)) = cx.owner_binding(key, None, None) {
        matter.extend(bs);
    }
    for &gi in &mine {
        matter.insert(cx.id_of(gi));
        let room = cx.grant_room(gi);
        if let Some((_, bs)) = cx.owner_binding(key, None, room.as_ref()) {
            matter.extend(bs);
        }
        if let Some(node) = cx.row(gi).grant_attested() {
            if let Some((_, bs)) = cx.owner_binding(node, Some(gi), room.as_ref()) {
                matter.extend(bs);
            }
        }
    }
    matter.extend(cx.revocations(key, c.cs(), own).into_iter().map(|(v, _, _)| cx.id_of(v)));
    let roots: Vec<usize> = matter.iter().filter_map(|x| g.idx(x)).collect();
    let ids: Vec<IdOf<R>> = matter.iter().cloned().collect();
    if let Some(m) = cx.unheld(&roots, &ids) {
        return MayAct::Waits(Missing::Row(m));
    }
    let states: Vec<(usize, Gs<IdOf<R>>)> = cand.iter().map(|&gi| (gi, cx.grant_state(key, room, gi, own))).collect();
    // an agent with no binding at all waits on its owner, unless a grant stands: for the first candidate grant whose class says so, or,
    // with none, the general class
    let kwait = if cand.is_empty() {
        Some(cx.kowner(key, own, None))
    } else {
        cand.iter().map(|&gi| cx.kowner(key, own, cx.grant_room(gi).as_ref())).find(|x| matches!(x, Ko::Waits(_)))
    };
    if let Some(Ko::Waits(owner)) = &kwait {
        if !states.iter().any(|(_, x)| matches!(x, Gs::Stands)) {
            return MayAct::Waits(Missing::Owner(owner.clone()));
        }
    }
    let wait = states.iter().find_map(|(_, x)| match x {
        Gs::Waits(gid) => Some(placed_wait(gid)),
        _ => None,
    });
    let standing: Vec<IdOf<R>> =
        states.iter().filter(|(_, x)| matches!(x, Gs::Stands)).map(|(gi, _)| cx.id_of(*gi)).collect();
    if let Some(w) = wait {
        if standing.is_empty() {
            return MayAct::Waits(w);
        }
    }
    if let Some((v, party)) = cx.unanswered(key, c.cs(), own) {
        return MayAct::Revoked { party, row: cx.id_of(v) };
    }
    if standing.is_empty() {
        MayAct::NoGrant
    } else {
        MayAct::Yes(standing)
    }
}
