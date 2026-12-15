//! **copy**: what a node does with a row for a party, and who is no stranger to whom (kernel 0.6, Edge's asks K1, K2
//! and C; CC 5 "What moves to a peer", "What a node holds from a stranger", "Who carries what"; CC 2.1 audience; CC
//! 3.3.7 consent; CC 2.4.1.1 withdrawal).
//!
//! # [`route`] (K1)
//!
//! One answer for a row and a party: [`Route::Hold`] (the node keeps it), [`Route::Offer`] (send the row),
//! [`Route::Serve`] (send the file's bytes), [`Route::Park`] (hold it until the named row arrives) or
//! [`Route::Discard`] with a [`Reason`]. `route(row, Party::Me)` is the receiver's hold decision, `route(row,
//! Party::Peer(k))` the sender's gate; the audience of both is [`audience::place`] and [`audience::receives`], so the
//! two cannot disagree. The gates, in order, the first that fires deciding:
//!
//! 1. the row is withdrawn ([`Reason::Withdrawn`], read as [`crate::withdraws::admits`] reads it), taken down
//!    ([`Reason::TakenDown`], [`crate::withdraws::taken_down`]) or has lapsed ([`Reason::Lapsed`], not in
//!    [`crate::key_end::retained`]). A takedown the caller does not call settled
//!    ([`Readings::takedown_settled`]) parks on the takedown row instead (see **A takedown can be lifted**);
//! 2. a row it names is not held: [`Route::Park`] on the first (a withdrawal that waits on a delegation row parks
//!    too);
//! 3. the row has no placement ([`Reason::Unplaced`]); a placement that waits on a row not held (the members at the
//!    row's head cannot be read: [`audience::Joins::at_head`]'s `Err`) is [`Route::Park`] on that row, never a
//!    verdict: a missing head is never `Unplaced`;
//! 4. **Me**: in the audience, or required for the node, is [`Route::Hold`]; else [`Reason::NotAudience`]. A
//!    commons row of a key outside the trust set that no trusted row names is [`Keep::Evictable`] (CC 5, "What a node
//!    holds from a stranger": it MAY be held and MAY be evicted at any time; eviction is never a refusal), every
//!    other held row [`Keep::Bound`];
//! 5. **a peer**: a peer whose link is not attributed ([`LinkFacts::attributed`] is not the peer, or its presented
//!    transit key is not the route row's) is a stranger and gets only what CC 5 lets a stranger carry
//!    ([`STRANGER_CARRIES`] and the caller's [`Readings::stranger_public`]) that its audience holds; an attributed
//!    peer needs [`audience::receives`] over its live owner. Then the plane: what the link refuses is [`Reason::Refused`]:
//!    for [`Want::Row`] [`planes::plane`] of the row's encoded length (a row over Edge's `frame_limit` on a shaped-only
//!    link; the row of a large file is a small row and passes), for [`Want::Bytes`] of a file [`planes::plane_bytes`]
//!    of its declared size (more than 16 KiB on a shaped-only link). Then consent
//!    (Q15): a replication-class
//!    row also needs [`crate::consent::may_send`] ([`Reason::NoConsent`]); the stranger set is consent-free ("every
//!    road to a consent runs on strangers alone"). Then [`Route::Serve`] where the peer asks for the bytes of a file
//!    (Q14), else [`Route::Offer`].
//!
//! **A takedown can be lifted.** [`Reason::TakenDown`] is read from [`crate::seat::act_in_force`], a bool that is not
//! monotone in the rows held: a reconsideration that reverses the takedown, a lift by the members (CC 4.5.3, "Withhold
//! windows and reversal": "A reversal or a lift voids the notice at a node whenever that node comes to hold it, even
//! ahead of the notice"; CC 4.5.5) or the end of its signer's standing (a concurrent withdrawal, a revocation) can
//! flip it from a row the caller does not hold yet. The crate cannot tell from a bool whether the caller's past is
//! complete for that, so the caller says: [`Readings::takedown_settled`] answers, for each takedown row in force,
//! `Ok(true)` where nothing the caller can still receive changes it (it holds the reviewers' reconsiderations, the
//! members' lifts and the signer's standing as far as the text lets them reach it), `Ok(false)` or `Err(Wait(x))`
//! where it cannot tell. Anything but `Ok(true)` parks the row on the takedown row (or on `x`): no verdict. **A host
//! MUST NOT cut bytes on a takedown until it is settled**, that is, on a [`Route::Park`] of a takedown row, and cuts
//! only on [`Reason::TakenDown`]. The one exception is the text's own: under an immediate-removal basis a reachable
//! holder destroys the bytes on receipt, on a provisional answer "not undone if that answer later changes" (CC 4.5.3,
//! item 2); that choice is the host's and the crate does not make it. Pending the Constitution's ruling on which
//! rows settle a takedown, a caller that holds no more than its own past answers `Ok(true)` for every one.
//!
//! **Time.** [`Reason::Lapsed`] depends on the caller's `now` ([`Readings::lapsed`] reads the clock the crate has
//! not): the same rows give a different answer at a different instant. A caller re-asks `Lapsed` answers on its
//! retention tick, and a `Lapsed` row is not a withdrawn one: it is held again where a later reading (a restored
//! retention) finds it retained.
//!
//! **Pending the Constitution's ruling.** Q14: `Serve` is an answer of its own, not an `Offer` of the file row. Q15: a
//! replication-class row must pass `may_send` as well as the audience (the text says an audience means "may be
//! served", and a grant "moves that class and nothing else"). Q16: see [`Standing::Contact`]. Q14 and Q15 are
//! confirmed as shipped.
//!
//! **Deferred, not in 0.6.** Edge's design names a sixth outcome, `Relay{custody}`: a member's always-on node holding
//! for its cohort. It belongs to the relay tier (K5, K12), so [`Route`] has no such variant; it is `#[non_exhaustive]`
//! so that adding one is no break. For the same reason liveness counts and device state (a relay that answered this
//! period, a guard that answers, wifi and charging, anonymous mode) are NOT inputs: nothing in 0.6's `route` reads
//! them. [`LinkFacts::announced`] is carried for the relay tier and is not read here.
//!
//! The crate derives no wire or key fact. [`LinkFacts`] is what Edge supplies for the link and the request; every
//! other reading is a closure in [`Readings`] over rows the caller holds.
//!
//! # Answers carry what they read (K2)
//!
//! [`route`], [`between`] and [`owner_confers_reads`] return the answer with the [`Reads`] it depended on: ids (rows
//! read: the row, the rows it names, its room, a withdrawal, a takedown, a grant, the room a roster was read from, a
//! row waited on) and keys (a key read as "any row carrying it": the peer, the node, an owner, a person's key). A
//! caller registers them with [`crate::held::Held::register`] and is woken by [`crate::held::Admitted::wake`] exactly
//! when a kept row carries or names one of them. That replaces "re-ask on any Identity- or Membership-class row": a
//! row of those classes that touches none of the reads wakes nothing. Two things the reads cannot carry: time (a
//! lapse moves with the clock, not a row, so the caller re-asks `Lapsed` answers on its retention tick), and the
//! rows a closure of [`Readings`] read inside the caller (a roster read names the room; the seat rows that change it
//! name the room, so they wake it). No version counter is kept: the caller's [`crate::held::Held`] generation is it.
//!
//! # [`between`] (Edge C)
//!
//! [`Standing`] between two node keys, and the row it stands on. Edge opens a direct link, a call's media link and
//! `may_show_address` on `Standing::Stranger` being false.
//!
//! The reference is `models/causal_kernel/copy_row.py`, checked by `check_copy.py`; `tests/copy.rs` replays its case
//! table (`tests/fixtures/copy.json`).

use crate::audience::{self, Audience, AudienceRow, Joins, PersonsOf, Placed};
use crate::conferral::Past;
use crate::consent::{self, ConsentRow};
use crate::cut::CutSpec;
use crate::held::Reads;
use crate::key_end::KeyEndRow;
use crate::layers::Concluded;
use crate::planes::{self, LinkShaping};
use crate::seat::{self, Conferral, SeatLaw, SeatRow};
use crate::withdraws::{self, Parties, Refusal, WithdrawRow};
use crate::{Dated, Row, Wait};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;
use core::cell::RefCell;

/// The family patterns (the family model's own names, as [`audience::family_of`] gives them) a stranger carries on a
/// shaped link (CC 5, "Who carries what"): key records and revocations, occurrences and their revocations, and the
/// accord's rows (the halt, the notify and the drill, and the lifecycle rows of the roster's confirmation,
/// resumption and decisions). Pending a ruling on the roster's rows, the accord rows are read by family alone; the
/// accord's seated-holder signature check is the caller's. The rest of the stranger set the crate cannot name by
/// family (the routes of unowned nodes, a sender's allegiance rows, the sealed asks and answers by which a consent is
/// reached) is [`Readings::stranger_public`].
pub const STRANGER_CARRIES: &[&str] = &[
    "key:record",
    "key:revocation",
    "identity:occurrence",
    "identity:occurrence_revocation",
    "accord:invoke:constitutional:{halt_id}",
    "accord:invoke:drill:{drill_id}",
    "accord:invoke:notify:{notify_id}",
    "accord:lifecycle",
    "accord:lifecycle:{kind}",
];

/// The party a row is routed for.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Party<K> {
    /// This node: the receiver's hold decision.
    Me,
    /// A peer, by its node key: the sender's gate.
    Peer(K),
}

/// What the peer asks for (CC 5, "What moves to a peer": a row moves when requested, required and appropriate).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Want {
    /// The row.
    Row,
    /// The bytes of the file the row describes. A row that is no file has no bytes: [`Route::Offer`].
    Bytes,
}

/// The wire and key facts of the link, which Edge supplies and the crate never derives.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LinkFacts<K> {
    /// The node key the peer proved in the handshake on this link. `None`: a stranger link.
    pub attributed: Option<K>,
    /// The peer's presented transit key equals the one its route row names. False: the link is not the node's, whoever
    /// it says it is.
    pub key_matches_row: bool,
    /// The peer's destination is being announced on the wire now. Carried for the relay tier; not read by [`route`].
    pub announced: bool,
    /// The link's shaping ([`planes::LinkShaping`]).
    pub shaping: LinkShaping,
    /// What the peer asks for.
    pub wants: Want,
    /// For [`Want::Row`] the row's encoded length ([`planes::plane`]); for [`Want::Bytes`] the file's declared whole
    /// size (its `size` member), the file's not a chunk's ([`planes::plane_bytes`]).
    pub whole_size: u64,
}

/// The withdrawals in force against a row: every one admitted, with the rule of CC 2.4.1.1 that admitted it. The
/// answer is that the row is withdrawn; which withdrawal it is was never a choice, so none is picked (the set is the
/// evidence, ordered by id only because a set is).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Gone<I> {
    /// The withdrawal rows, each with its rule, 0 to 4 (the lowest that admits it).
    pub by: BTreeMap<I, u8>,
}

/// Whether a replication-class row moves to the peer under a consent grant (Q15).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Sending<I> {
    /// The row is not of a replication class: no grant is read.
    NotReplicated,
    /// A grant in force moves its class to the peer ([`crate::consent::may_send`]): the grant row.
    Granted(I),
    /// No grant moves it.
    NotGranted,
}

/// How long a held row is kept (CC 5, "What a node holds from a stranger").
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Keep {
    /// The node is bound to hold it: its audience names the node, it is required, or a trusted key signed or named
    /// it.
    Bound,
    /// The node MAY hold it and MAY evict it at any time: a stranger's commons row no trusted row names. Eviction is
    /// never a refusal and never a finding about the signer.
    Evictable,
}

/// Why a row is not kept or sent.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Reason<I> {
    /// A withdrawal in force retracts it.
    Withdrawn(Gone<I>),
    /// The takedown notices in force that name it: all of them, none picked.
    TakenDown(BTreeSet<I>),
    /// It has lapsed (not retained), the caller's reading.
    Lapsed,
    /// The party is not in its audience (nor is it required for the node).
    NotAudience,
    /// The row has no consent grant to this peer (Q15).
    NoConsent,
    /// The row has no placement: the family or scope is unknown or undecided; the word is
    /// [`audience::Refusal::as_str`] or `undecided`.
    Unplaced(&'static str),
    /// The link's plane refuses it ([`planes::plane`]).
    Refused(planes::Refusal),
}

impl<I> Reason<I> {
    /// The reason's name in the model and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            Reason::Withdrawn(_) => "withdrawn",
            Reason::TakenDown(_) => "taken_down",
            Reason::Lapsed => "lapsed",
            Reason::NotAudience => "not_audience",
            Reason::NoConsent => "no_consent",
            Reason::Unplaced(_) => "unplaced",
            Reason::Refused(planes::Refusal::TooLarge) => "refused_too_large",
            Reason::Refused(planes::Refusal::ShapedFrameLimit) => "refused_shaped_frame_limit",
        }
    }
}

/// What the node does with a row for a party.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Route<I> {
    /// Keep it.
    Hold(Keep),
    /// Send the row to the peer.
    Offer,
    /// Send the file's bytes to the peer (Q14: an answer of its own, apart from [`Route::Offer`]).
    Serve,
    /// Hold it until the named row arrives; then ask again.
    Park(Wait<I>),
    /// Neither keep nor send it, with the reason.
    Discard(Reason<I>),
}

impl<I> Route<I> {
    /// The outcome's name in the model and the fixture.
    pub fn word(&self) -> &'static str {
        match self {
            Route::Hold(Keep::Bound) => "hold",
            Route::Hold(Keep::Evictable) => "hold_evictable",
            Route::Offer => "offer",
            Route::Serve => "serve",
            Route::Park(_) => "park",
            Route::Discard(r) => r.as_str(),
        }
    }
}

/// The caller's readings of the rows it holds, each a closure so that the crate reads nothing it was not given and
/// records what it asked. Every row-level reading is over the one concluded set the audience is read over.
pub struct Readings<'a, R: AudienceRow> {
    /// This node's own key.
    pub me: &'a R::Key,
    /// The room's roster ([`audience::place`]): the ONE roster reading, `seat::live_roster(c, law, spec, room)`
    /// ([`crate::seat::Seats::roster`] less the keys that revoked themselves). It is not `live_holders(.., "member",
    /// room)`: that is the member seats only, and reads the agent and node seats out. The caller fills this from
    /// [`crate::seat::live_roster`] and from nothing else.
    pub roster: &'a dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    /// The persons reading ([`audience::PersonsOf`]).
    pub person: &'a PersonsOf<'a, R::Key>,
    /// How the room's members joined ([`audience::Joins`]; `at_head` is [`crate::seat::members_at_row`]).
    pub joins: &'a Joins<'a, R::Id, R::Key>,
    /// A node's live owner: [`crate::seat::live_owner`]. The one [`audience::receives`] takes.
    pub owner_of: &'a dyn Fn(&R::Key) -> Option<R::Key>,
    /// The withdrawal in force against a row ([`withdrawn_by`]), or the row to wait on.
    pub withdrawn: &'a dyn Fn(&R::Id) -> Result<Option<Gone<R::Id>>, Wait<R::Id>>,
    /// The takedown notices in force against a row ([`crate::withdraws::taken_down`]).
    pub taken_down: &'a dyn Fn(&R::Id) -> Vec<R::Id>,
    /// Whether a takedown notice in force (a row of [`Readings::taken_down`]'s answer) is SETTLED: no row the caller
    /// can still receive lifts, reverses or ends it ([`crate::seat::act_in_force`] is a bool that is not monotone).
    /// `Ok(true)` settled: [`Reason::TakenDown`]. `Ok(false)`: [`Route::Park`] on the takedown row. `Err(Wait(x))`:
    /// [`Route::Park`] on `x`. See the module's "A takedown can be lifted": a host cuts no bytes until it is
    /// settled.
    pub takedown_settled: &'a dyn Fn(&R::Id) -> Result<bool, Wait<R::Id>>,
    /// The row has lapsed: it is not in [`crate::key_end::retained`] at the caller's instant.
    pub lapsed: &'a dyn Fn(&R::Id) -> bool,
    /// The first row the row names that the caller does not hold ([`crate::held::Held::lacks`]), or a row the
    /// placement waits on ([`crate::seat::members_at_row`]'s `Err`).
    pub lacks: &'a dyn Fn(&R) -> Option<Wait<R::Id>>,
    /// The key is in the node's trust set ([`crate::trust`], CC 4.4.3.34).
    pub trusted: &'a dyn Fn(&R::Key) -> bool,
    /// A row by a key in the trust set names this row (a vote, a reply, a citation or a vouch).
    pub named_by_trusted: &'a dyn Fn(&R::Id) -> bool,
    /// The row is required for the node to seal, address and take part (the consent-free set of CC 5.4.6, and the rows
    /// of the cohorts it belongs to): held whatever the audience says.
    pub required: &'a dyn Fn(&R) -> bool,
    /// The rows of the stranger set the crate cannot name by family: routes of unowned nodes, a sender's allegiance
    /// rows, the sealed asks and answers by which a consent is reached ([`STRANGER_CARRIES`]).
    pub stranger_public: &'a dyn Fn(&R) -> bool,
    /// Whether the row moves to a peer under a consent grant (Q15): a replication-class row is
    /// [`crate::consent::may_send`] over the node's principals, any other [`Sending::NotReplicated`].
    pub sending: &'a dyn Fn(&R::Key, &R) -> Sending<R::Id>,
}

/// The withdrawals in force against `target` among `ws`, over the caller's past `p`: every one that
/// [`withdraws::admits`] admits, with its rule, none picked (the answer, withdrawn, does not depend on which). Where
/// none admits and one waits on a delegation row, that row ([`Readings::withdrawn`]'s `Err`): a withdrawal that cannot
/// be read yet decides nothing, and the row is parked, not kept and sent as if nothing retracted it. The waiting row
/// named is the first the caller's iteration meets, and it is evidence only: any arrival re-asks.
pub fn withdrawn_by<'r, R: WithdrawRow + 'r, P: Past<R::Id>>(
    target: &R,
    ws: impl IntoIterator<Item = &'r R>,
    p: &P,
    who: &Parties<'_, R::Key, R::Id>,
) -> Result<Option<Gone<R::Id>>, Wait<R::Id>> {
    let mut by: BTreeMap<R::Id, u8> = BTreeMap::new();
    let mut wait: Option<R::Id> = None;
    for w in ws {
        match withdraws::admits(w, target, p, who) {
            Ok(a) => {
                by.insert(w.id().clone(), a.rule);
            }
            Err(Refusal::Wait(i)) => wait = wait.take().or(Some(i)),
            Err(_) => {}
        }
    }
    match (by.is_empty(), wait) {
        (false, _) => Ok(Some(Gone { by })),
        (true, Some(i)) => Err(Wait(i)),
        (true, None) => Ok(None),
    }
}

/// What to do with `row` for `party`, over `link` and the caller's `rd`, and what the answer read ([`Reads`]). See
/// the module for the gates and their order.
///
/// Deprecated for [`route_live`]: this reads a consent grant as a gate INSIDE the audience ([`Readings::sending`],
/// [`Reason::NoConsent`]), which the Constitution's ruling does not have (CC 3.3.7, CC 5.2: a grant is a fourth arm
/// that moves the sender's own row to a peer OUTSIDE the audience, and adds nothing inside it). Its behaviour is
/// unchanged.
#[deprecated(note = "route_live: the grant is read live as the fourth arm (CC 3.3.7, CC 5.2)")]
pub fn route<R: AudienceRow>(
    row: &R,
    party: &Party<R::Key>,
    link: &LinkFacts<R::Key>,
    rd: &Readings<'_, R>,
) -> (Route<R::Id>, Reads<R::Id, R::Key>) {
    let reads = RefCell::new(Reads::new());
    let out = decide(row, party, link, rd, &reads, None);
    (out, reads.into_inner())
}

/// The consent rows [`route_live`] reads the grant arm over: the one concluded set of the grants and withdrawals the
/// caller holds, [`consent`]'s own reading of it, and the SENDER's instant.
pub struct Live<'a, 'b, R: AudienceRow, G: ConsentRow> {
    /// The concluded consent rows (grants, their withdrawals, the owner bindings' announcements).
    pub grants: &'a crate::layers::Concluded<'b, G>,
    /// The readings [`consent`] takes (the key view's verdicts, the person map, the one owner reading).
    pub reading: consent::Rd<'a, G>,
    /// The sender's own instant: a grant moves nothing at or after its `valid_until` (`None`: a grant with a term
    /// moves nothing).
    pub now: Option<G::T>,
    /// The row's dimension, where it has one beside its family (a grant's `attestation_prefixes` cover either).
    pub dimension: &'a dyn Fn(&R) -> Option<alloc::string::String>,
}

/// What to do with `row` for `party`, with the consent grant read live as the FOURTH arm (CC 3.3.7, CC 5.2; the
/// model is `copy_row.route_live`). A row moves to a peer where it is requested by the peer, required, or appropriate
/// for the peer (its audience names the peer): the three arms of [`route`]; OR a live `consent:replication` grant
/// from this node to the peer covers it, and the row is the node's own. Every other send is refused
/// ([`Reason::NotAudience`]) for every family.
///
/// The grant arm holds where ALL of: the row's signer is this node (`rd.me`), and the grant is the node's own with no
/// `for_key`, or its owner's with `for_key` naming the node (a steward's grant moves nothing); one of the grant's `attestation_prefixes` covers the row's family or
/// dimension ([`consent::covers_class`]); the grant is concluded, not withdrawn and the NEWEST in force for this
/// node to the peer (a grant a later grant supersedes moves nothing); and `live.now` is inside its `valid_until`. The
/// link must be attributed to the peer (a stranger link reads no grant).
///
/// A grant adds nothing inside the audience: nothing here ever answers [`Reason::NoConsent`], and
/// [`Readings::sending`] is NOT read (pass `&|_, _| Sending::NotReplicated`). Placement never reads a grant. The
/// grant read is in the answer's [`Reads`] (its id, and the node's owner's key). An owner's grant's `cohorts` allow
/// list (CC 6.1.5.3) is a separate rule and is not read here.
pub fn route_live<R, G>(
    row: &R,
    party: &Party<R::Key>,
    link: &LinkFacts<R::Key>,
    rd: &Readings<'_, R>,
    live: &Live<'_, '_, R, G>,
) -> (Route<R::Id>, Reads<R::Id, R::Key>)
where
    R: AudienceRow,
    G: ConsentRow + Row<Id = <R as AudienceRow>::Id, Key = <R as AudienceRow>::Key>,
{
    let reads = RefCell::new(Reads::new());
    let arm = |row: &R, peer: &R::Key| -> Option<R::Id> {
        if row.signer() != rd.me {
            return None;
        }
        if let Some(o) = live.reading.owner(rd.me, None, true) {
            reads.borrow_mut().add_key(o);
        }
        let dim = (live.dimension)(row);
        [Some(row.family().into()), dim].into_iter().flatten().find_map(|class: alloc::string::String| {
            own_grant(live.grants, live.reading, live.now, rd.me, peer, &class)
        })
    };
    let out = decide(row, party, link, rd, &reads, Some(&arm));
    (out, reads.into_inner())
}

// the grant arm's own read (CC 2.6.1.5, CC 3.3.7): a live grant to `peer` covering `class` by the node itself with no
// `for_key`, or by the node's owner with `for_key` naming the node. A steward's grant moves nothing here, and bounds
// nothing ([`consent::may_send`] reads stewards for its other callers).
fn own_grant<G: ConsentRow>(
    c: &crate::layers::Concluded<'_, G>,
    rd: consent::Rd<'_, G>,
    now: Option<G::T>,
    me: &G::Key,
    peer: &G::Key,
    class: &str,
) -> Option<G::Id> {
    consent::principals::<G>(me, None, rd).iter().find_map(|p| {
        let &g = consent::grants_in_force(c, p, None, now, rd).get(peer)?;
        let r = c.g.row(g);
        let named = if p == me { r.for_key().is_none() } else { r.for_key() == Some(me) };
        (named && consent::covers_class(r.classes(), class)).then(|| r.id().clone())
    })
}

type Arm<'x, R> = &'x dyn Fn(&R, &<R as AudienceRow>::Key) -> Option<<R as AudienceRow>::Id>;

fn decide<R: AudienceRow>(
    row: &R,
    party: &Party<R::Key>,
    link: &LinkFacts<R::Key>,
    rd: &Readings<'_, R>,
    reads: &RefCell<Reads<R::Id, R::Key>>,
    live: Option<Arm<'_, R>>,
) -> Route<R::Id> {
    let rid = |i: &R::Id| reads.borrow_mut().add_id(i.clone());
    let rkey = |k: &R::Key| reads.borrow_mut().add_key(k.clone());
    let id = row.id();
    rid(id);
    row.names().iter().for_each(rid);
    row.room().iter().for_each(|r| rid(r));
    rkey(rd.me);
    if let Party::Peer(p) = party {
        rkey(p);
    }
    // gate 1: gone
    match (rd.withdrawn)(id) {
        Ok(Some(g)) => {
            g.by.keys().for_each(rid);
            return Route::Discard(Reason::Withdrawn(g));
        }
        Ok(None) => {}
        Err(w) => {
            rid(&w.0);
            return Route::Park(w);
        }
    }
    let tds = (rd.taken_down)(id);
    tds.iter().for_each(rid);
    if !tds.is_empty() {
        // a takedown the past cannot call settled is no verdict: it can still be lifted (F8)
        for t in &tds {
            match (rd.takedown_settled)(t) {
                Ok(true) => {}
                Ok(false) => return Route::Park(Wait(t.clone())),
                Err(w) => {
                    rid(&w.0);
                    return Route::Park(w);
                }
            }
        }
        return Route::Discard(Reason::TakenDown(tds.into_iter().collect()));
    }
    if (rd.lapsed)(id) {
        return Route::Discard(Reason::Lapsed);
    }
    // gate 2: a row it names is not held
    if let Some(w) = (rd.lacks)(row) {
        rid(&w.0);
        return Route::Park(w);
    }
    // gate 3: placement, every reading recorded
    let roster = |r: &R::Id| {
        rid(r);
        (rd.roster)(r)
    };
    let voice = |k: &R::Key| {
        rkey(k);
        (rd.person.voice)(k)
    };
    let keys = |k: &R::Key| {
        rkey(k);
        (rd.person.keys)(k)
    };
    let history = |i: &R::Id| {
        rid(i);
        (rd.joins.history)(i)
    };
    let at_head = |a: &R::Id, b: &R::Id| {
        rid(a);
        rid(b);
        (rd.joins.at_head)(a, b).inspect_err(|w| rid(&w.0))
    };
    let person = PersonsOf { voice: &voice, keys: &keys };
    let joins = Joins { history: &history, at_head: &at_head };
    let aud = match audience::place(row, &roster, &person, &joins) {
        Placed::Placed(_, a) => a,
        Placed::Refused(x) => return Route::Discard(Reason::Unplaced(x.as_str())),
        Placed::Undecided(_) => return Route::Discard(Reason::Unplaced("undecided")),
        // a head not held is no ground for a verdict: hold the row until it arrives (F6)
        Placed::Wait(w) => {
            rid(&w.0);
            return Route::Park(w);
        }
        // a row that states no scope waits on a genesis bundle Valid under the anchor (CC 2.6.1.11): no row to name, so it
        // parks on its own id; the store asks again when such a bundle is held
        Placed::WaitBundle => return Route::Park(Wait(row.id().clone())),
    };
    let owner_of = |k: &R::Key| {
        rkey(k);
        let o = (rd.owner_of)(k);
        o.iter().for_each(rkey);
        o
    };
    match party {
        Party::Me => {
            if audience::receives(&aud, rd.me, &person, owner_of(rd.me).as_ref()) || (rd.required)(row) {
                Route::Hold(keep(row, &aud, rd, &rkey))
            } else {
                Route::Discard(Reason::NotAudience)
            }
        }
        Party::Peer(p) => {
            let attributed = link.attributed.as_ref() == Some(p) && link.key_matches_row;
            let mut in_audience = if attributed {
                audience::receives(&aud, p, &person, owner_of(p).as_ref())
            } else {
                aud.holds(p) && stranger_carries(row, rd)
            };
            // the grant arm (route_live): outside the audience, the node's own row under a live grant to the peer
            if let (false, true, Some(arm)) = (in_audience, attributed, live) {
                if let Some(g) = arm(row, p) {
                    rid(&g);
                    in_audience = true;
                }
            }
            if !in_audience {
                return Route::Discard(Reason::NotAudience);
            }
            let serve = link.wants == Want::Bytes && planes::file_family(row.family());
            let on = if serve {
                planes::plane_bytes(link.whole_size, link.shaping)
            } else {
                planes::plane(row.family(), link.whole_size, link.shaping)
            };
            if let Err(r) = on {
                return Route::Discard(Reason::Refused(r));
            }
            if attributed && live.is_none() {
                match (rd.sending)(p, row) {
                    Sending::NotGranted => return Route::Discard(Reason::NoConsent),
                    Sending::Granted(g) => rid(&g),
                    Sending::NotReplicated => {}
                }
            }
            if serve {
                Route::Serve
            } else {
                Route::Offer
            }
        }
    }
}

// the row is of CC 5's stranger set: a family the crate names, or one the caller marks
fn stranger_carries<R: AudienceRow>(row: &R, rd: &Readings<'_, R>) -> bool {
    audience::family_of(row.family()).is_some_and(|f| STRANGER_CARRIES.contains(&f.0)) || (rd.stranger_public)(row)
}

// how long a held row is kept: bound where its audience names the node or the node requires it, or a trusted key
// signed or named it; evictable where it is a stranger's commons row
fn keep<R: AudienceRow>(row: &R, aud: &Audience<R::Key>, rd: &Readings<'_, R>, rkey: &dyn Fn(&R::Key)) -> Keep {
    if matches!(aud, Audience::Keys(_)) || (rd.required)(row) {
        return Keep::Bound;
    }
    rkey(row.signer());
    if (rd.trusted)(row.signer()) || (rd.named_by_trusted)(row.id()) {
        Keep::Bound
    } else {
        Keep::Evictable
    }
}

/// The standing between two node keys: whether they are strangers, and the row each standing rests on.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Standing<I> {
    /// Both receive a room's roster ([`audience::receives`] over the room's live members): every such room's row
    /// (none picked: which room it is was never a choice).
    SharedRoom(BTreeSet<I>),
    /// A consent contact: both grant rows, one each way, as a set (none picked). AS SHIPPED (Q16; the text is silent,
    /// CC 5.4.6 uses the term): a live, non-withdrawn, unexpired `consent:replication:v1` grant covering `chat:`
    /// from each of the two to the other. One side's grant alone is only a request and gives no standing.
    Contact(BTreeSet<I>),
    /// One of them is a serve seat: the binding row of each of the two that is one (none picked). CC 5 has a serve
    /// seat carry a scoped body as a carrier that has said yes and be a node's guard of last resort; it states no
    /// standing beyond carriage, so Edge takes this variant for carriage and a guard only (D1, pending).
    Seat(BTreeSet<I>),
    /// No standing: a stranger.
    Stranger,
}

impl<I> Standing<I> {
    /// Whether they are strangers.
    pub fn is_stranger(&self) -> bool {
        matches!(self, Standing::Stranger)
    }
}

/// The readings [`between`] takes: rooms and seats, the caller's.
pub struct Ties<'a, I, K> {
    /// The rooms a key has a live seat in, by itself, its person or its owner: candidates only, each checked against
    /// the room's members below.
    pub rooms_of: &'a dyn Fn(&K) -> BTreeSet<I>,
    /// A room's live `member` seats ([`crate::seat::live_holders`]).
    pub members: &'a dyn Fn(&I) -> BTreeSet<K>,
    /// The persons reading ([`audience::PersonsOf`]).
    pub person: &'a PersonsOf<'a, K>,
    /// A node's live owner ([`crate::seat::live_owner`]).
    pub owner_of: &'a dyn Fn(&K) -> Option<K>,
    /// The binding row that seats a key as a serve seat in the bundle in force, if it is one.
    pub seat_of: &'a dyn Fn(&K) -> Option<I>,
    /// The grant row under which `from` has a chat grant to `to` in force (live, not withdrawn, in term, class
    /// `chat:`): [`crate::consent::may_send`] with the class `chat:`, which reads the grants through
    /// [`crate::consent::winners`]. `None`: no such grant.
    pub grant_to: &'a dyn Fn(&K, &K) -> Option<I>,
}

/// The standing between node keys `a` and `b`, with what it read (Edge C). Rooms both receive win, all named; else a
/// contact ([`Standing::Contact`]); else the serve seats among the two ([`Standing::Seat`]), all named; else
/// [`Standing::Stranger`]. `a == b` is the caller's own node ([`Party::Me`]), not a standing.
pub fn between<I: Ord + Clone, K: Ord + Clone>(t: &Ties<'_, I, K>, a: &K, b: &K) -> (Standing<I>, Reads<I, K>) {
    let reads = RefCell::new(Reads::<I, K>::new());
    let rid = |i: &I| reads.borrow_mut().add_id(i.clone());
    let rkey = |k: &K| reads.borrow_mut().add_key(k.clone());
    rkey(a);
    rkey(b);
    let voice = |k: &K| {
        rkey(k);
        (t.person.voice)(k)
    };
    let keys = |k: &K| {
        rkey(k);
        (t.person.keys)(k)
    };
    let person = PersonsOf { voice: &voice, keys: &keys };
    let owner_of = |k: &K| {
        rkey(k);
        let o = (t.owner_of)(k);
        o.iter().for_each(rkey);
        o
    };
    let mut rooms = (t.rooms_of)(a);
    rooms.extend((t.rooms_of)(b));
    let both = |room: &I| {
        rid(room);
        let aud = Audience::Keys((t.members)(room));
        let on = |k: &K| audience::receives(&aud, k, &person, owner_of(k).as_ref());
        on(a) && on(b)
    };
    let shared: BTreeSet<I> = rooms.iter().filter(|r| both(r)).cloned().collect();
    let seats: BTreeSet<I> = [a, b].into_iter().filter_map(|k| (t.seat_of)(k)).collect();
    seats.iter().for_each(rid);
    let contact: BTreeSet<I> = match ((t.grant_to)(a, b), (t.grant_to)(b, a)) {
        (Some(x), Some(y)) => BTreeSet::from([x, y]),
        (x, y) => {
            x.iter().chain(y.iter()).for_each(rid);
            BTreeSet::new()
        }
    };
    contact.iter().for_each(rid);
    let st = if !shared.is_empty() {
        Standing::SharedRoom(shared)
    } else if !contact.is_empty() {
        Standing::Contact(contact)
    } else if !seats.is_empty() {
        Standing::Seat(seats)
    } else {
        Standing::Stranger
    };
    (st, reads.into_inner())
}

/// [`seat::owner_confers`] with what it read: the keys `node` and `caller` (any row carrying one can change it), the
/// owner's key when there is one, and every offer of the owner that seats the caller. `None` reads the two keys only. The
/// answer is [`seat::owner_confers`]'s, unchanged.
pub fn owner_confers_reads<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    caller: &R::Key,
    scope: &str,
    t: Option<&R::Instant>,
) -> (Option<Conferral<R::Key, R::Id>>, Reads<R::Id, R::Key>)
where
    R: SeatRow + KeyEndRow + Dated<Instant = <R as KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let a = seat::owner_confers(c, law, spec, node, caller, scope, t);
    let mut reads = Reads::of(core::iter::empty(), [node.clone(), caller.clone()]);
    if let Some(x) = &a {
        reads.add_key(x.owner.clone());
        for o in &x.offers {
            reads.add_id(o.clone());
        }
    }
    (a, reads)
}
