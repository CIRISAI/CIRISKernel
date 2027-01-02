//! The mailbox (CC 5.4.6 item 6 and "Who carries what"; rules page `models/causal_kernel/MAILBOX.md`, M1 to M11, model `mailbox.py`): who may hold a
//! sealed envelope for a peer that is away, for how long, and from whom.
//!
//! One function for each question, and none works out again what another answers:
//!
//! | Question | Function |
//! |---|---|
//! | may this node hold an envelope for this recipient (C32) | [`may_hold`] |
//! | until when is it held (C33) | [`hold_secs`] (a number in, a number out), [`held_until`], [`held_at`] |
//! | what may a peer of this standing hand in (C31, and the carrier half of C38) | [`may_hand_in`] |
//! | to which peers may a sender hand an envelope to hold, and in which order (C38) | [`forwarders_for`] (one peer: [`may_hand_to`]; the order: [`rank_of`]) |
//!
//! **What a host hands in** ([`Facts`]): each one is a kernel answer the host already has, or a fact of a row it verified. A serve seat is a node the
//! bundle in force names in `serve_nodes` (the reading [`crate::copy::Ties`] takes as `seat_of`); a node's live owner is [`crate::seat::live_owner`]; a
//! person's nodes are [`crate::seat::nodes_of`]; a room's members are [`crate::seat::live_holders`]; whether the room's own replication consent names a node
//! is [`crate::consent::peer_set`] of the room's key (and [`Naming::Waits`] where [`crate::consent::waits`] is not empty); the standing between two keys is
//! [`crate::copy::between`]. The class of a node is a fact of its own occurrence row (CC 3.3.7), and `None` where none is held.
//!
//! **Not here.** A buffer's byte and count limits, a link's rate, whether a node is awake and whether an envelope was collected are the host's. The kernel
//! reads no clock: an instant is a number of seconds the host states.
//!
//! An answer is [`Answer::Wait`] where a row is not yet held or a choice is not yet made, and [`Answer::No`] where the facts as they stand refuse.

use crate::copy::Standing;
use alloc::collections::BTreeSet;
use alloc::vec::Vec;

/// `rendezvous_mailbox_retention_secs` (CC 5.4.6 item 6; `constants.tsv` at `rc26`): two hours, in seconds. The reference is `mailbox.RETENTION_SECS`.
pub const RENDEZVOUS_MAILBOX_RETENTION_SECS: u64 = 7_200;

/// A node's `device_class` (CC 3.3.7, CC 6.1.5.3). The personal class is `phone` and `laptop`; the server class is `server`, `embedded` and `service`;
/// `agent` is in neither.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Class {
    /// A phone. Never a mailbox.
    Phone,
    /// A laptop: personal, not always-on.
    Laptop,
    /// A server.
    Server,
    /// An embedded node.
    Embedded,
    /// A service.
    Service,
    /// An agent: in neither class (the page asks whether it is always-on; as built it is not).
    Agent,
}

impl Class {
    /// The class of the server class: `server`, `embedded` or `service`.
    pub fn always_on(self) -> bool {
        matches!(self, Class::Server | Class::Embedded | Class::Service)
    }
    /// The class as the row states it.
    pub fn as_str(self) -> &'static str {
        match self {
            Class::Phone => "phone",
            Class::Laptop => "laptop",
            Class::Server => "server",
            Class::Embedded => "embedded",
            Class::Service => "service",
            Class::Agent => "agent",
        }
    }
}

/// Where the recipient of an envelope is placed.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Scope<R> {
    /// Federation-scope targeted delivery: the mailbox is a serve seat.
    Federation,
    /// A room: the mailbox is every member-owned always-on node the room's replication consent places (two is what the rule asks; no cap).
    Room(R),
}

/// Whether the room's own `consent:replication` grant names a node.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Naming {
    /// A grant in force names it.
    Yes,
    /// None does.
    No,
    /// A row that grant needs is not yet held.
    Waits,
}

/// The facts a host states (see the module page). Each is asked of a node or a room, and none is worked out again here.
pub struct Facts<'a, K, R> {
    /// The node is named in `serve_nodes` of the bundle in force.
    pub seat: &'a dyn Fn(&K) -> bool,
    /// The node's live owner where a live owner-binding of it stands at `cohort_scope: federation` ([`crate::seat::live_owner`]).
    pub announced_owner: &'a dyn Fn(&K) -> Option<K>,
    /// The `device_class` of the node's own occurrence at `self`; `None` where no such row is held, which is `server` (CC 3.3.7).
    pub class: &'a dyn Fn(&K) -> Option<Class>,
    /// The persons who are the room's live members ([`crate::seat::live_holders`]).
    pub members: &'a dyn Fn(&R) -> BTreeSet<K>,
    /// The node keys a person owns ([`crate::seat::nodes_of`]).
    pub nodes_of: &'a dyn Fn(&K) -> BTreeSet<K>,
    /// Whether the room's own replication consent names the node.
    pub named: &'a dyn Fn(&R, &K) -> Naming,
}

/// Why a node or an envelope is refused. `as_str` is the text's token where the text has one (`serve_seat_owner_unannounced`), else the page's word.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// A phone is never a mailbox.
    Phone,
    /// Federation scope, and the node is no serve seat.
    NotServeSeat,
    /// A serve seat with no announced owner does not serve (the text's token).
    SeatOwnerUnannounced,
    /// A room, and no member of it owns this always-on node.
    NotMemberOwnedAlwaysOn,
    /// A room, and its replication consent does not name the node.
    NotPlaced,
    /// A scoped body offered by a stranger.
    StrangerScopedBody,
    /// A scoped body, while a direct link to the recipient stands.
    DirectLinkStands,
}

impl Refusal {
    /// The token of the text where it has one, else the page's word.
    pub fn as_str(self) -> &'static str {
        match self {
            Refusal::Phone => "phone",
            Refusal::NotServeSeat => "not_serve_seat",
            Refusal::SeatOwnerUnannounced => "serve_seat_owner_unannounced",
            Refusal::NotMemberOwnedAlwaysOn => "not_member_owned_always_on",
            Refusal::NotPlaced => "mailbox_node_not_placed",
            Refusal::StrangerScopedBody => "stranger_scoped_body",
            Refusal::DirectLinkStands => "direct_link_stands",
        }
    }
}

/// What a wait is for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Wait {
    /// A row the room's replication consent needs is not yet held.
    RoomConsentNotHeld,
}

impl Wait {
    /// The page's word.
    pub fn as_str(self) -> &'static str {
        match self {
            Wait::RoomConsentNotHeld => "room_consent_not_held",
        }
    }
}

/// The answer to "may this node hold", and to "may a sender hand it an envelope to hold".
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Answer {
    /// Yes. `last_resort` where a room has no always-on member and a seat holds: the client then says delivery needs both ends awake within two hours.
    Yes {
        /// A serve seat holds for a room with no always-on member.
        last_resort: bool,
    },
    /// Not yet.
    Wait(Wait),
    /// No, for the facts as they stand.
    No(Refusal),
}

fn seat_serves<K, R>(f: &Facts<'_, K, R>, node: &K) -> Answer {
    if !(f.seat)(node) {
        return Answer::No(Refusal::NotServeSeat);
    }
    if (f.announced_owner)(node).is_none() {
        return Answer::No(Refusal::SeatOwnerUnannounced);
    }
    Answer::Yes { last_resort: false }
}

fn always_on<K, R>(f: &Facts<'_, K, R>, node: &K) -> bool {
    (f.class)(node).unwrap_or(Class::Server).always_on()
}

/// May `node` hold an envelope for a recipient of `scope` (C32; MAILBOX.md M1 to M7). The reference is `mailbox.may_hold`.
pub fn may_hold<K: Ord + Clone, R: Ord + Clone>(f: &Facts<'_, K, R>, node: &K, scope: &Scope<R>) -> Answer {
    // M1: a phone is never a mailbox
    if (f.class)(node) == Some(Class::Phone) {
        return Answer::No(Refusal::Phone);
    }
    let room = match scope {
        // M2, M3: a serve seat with an announced owner
        Scope::Federation => return seat_serves(f, node),
        Scope::Room(r) => r,
    };
    // M4: the always-on nodes a live member of the room owns
    let mut cands: BTreeSet<K> = BTreeSet::new();
    for m in (f.members)(room) {
        cands.extend((f.nodes_of)(&m).into_iter().filter(|n| always_on(f, n)));
    }
    // M7: a room with no always-on member: a serve seat, as last resort
    if cands.is_empty() {
        return match seat_serves(f, node) {
            Answer::Yes { .. } => Answer::Yes { last_resort: true },
            other => other,
        };
    }
    if !cands.contains(node) {
        return Answer::No(Refusal::NotMemberOwnedAlwaysOn);
    }
    // M5, M6: every such node the room's consent names holds; two is what the rule asks and there is no cap (M6, derived by the
    // Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328)
    match (f.named)(room, node) {
        Naming::Waits => Answer::Wait(Wait::RoomConsentNotHeld),
        Naming::No => Answer::No(Refusal::NotPlaced),
        Naming::Yes => Answer::Yes { last_resort: false },
    }
}

/// How long an envelope with term `ttl_secs` is held, in seconds (C33; M8): the shorter of the term and [`RENDEZVOUS_MAILBOX_RETENTION_SECS`]. A number
/// in, a number out. The reference is `mailbox.hold_secs`.
pub fn hold_secs(ttl_secs: u64) -> u64 {
    ttl_secs.min(RENDEZVOUS_MAILBOX_RETENTION_SECS)
}

/// The instant an envelope received at `received` with term `ttl_secs` is held until (M8): received plus [`hold_secs`]. The reference is `mailbox.held_until`.
pub fn held_until(received: u64, ttl_secs: u64) -> u64 {
    received.saturating_add(hold_secs(ttl_secs))
}

/// Whether the envelope is still held at `now` (M8): before the instant it is held until, and no longer at it. The reference is `mailbox.held_at`.
pub fn held_at(now: u64, received: u64, ttl_secs: u64) -> bool {
    now < held_until(received, ttl_secs)
}

/// The kind of a sealed envelope, as the host flags it (the kernel never opens one).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// A device-join request.
    DeviceJoinRequest,
    /// A contact request.
    ContactRequest,
    /// A contact's acceptance.
    ContactAcceptance,
    /// An invitation.
    Invitation,
    /// An invitation's answer.
    InvitationAnswer,
    /// A group key wrap.
    GroupKeyWrap,
    /// A scoped body, a room body, or a live stream's chunk.
    ScopedBody,
}

impl Kind {
    /// Whether it is one of the sealed asks and answers by which a consent is reached.
    pub fn is_ask(self) -> bool {
        !matches!(self, Kind::ScopedBody)
    }
}

/// What a peer of this standing (`copy::between` over the sender and the peer) may hand in (C31, and the carrier half of C38; M9, M10). A stranger hands
/// in only the sealed asks and answers; a peer that has said yes hands in any kind. The reference is `mailbox.may_hand_in`.
pub fn may_hand_in<I>(standing: &Standing<I>, kind: Kind) -> Result<(), Refusal> {
    if kind.is_ask() || !standing.is_stranger() {
        Ok(())
    } else {
        Err(Refusal::StrangerScopedBody)
    }
}

/// May a sender hand an envelope of `kind` to `node` to hold, given the standing between them (C38; M11): where `node` may hold ([`may_hold`]) and the
/// standing lets the kind cross ([`may_hand_in`]); and no scoped body while a direct link to the recipient stands. The reference is `mailbox.may_hand_to`.
pub fn may_hand_to<K: Ord + Clone, R: Ord + Clone, I>(
    f: &Facts<'_, K, R>,
    standing: &Standing<I>,
    node: &K,
    scope: &Scope<R>,
    kind: Kind,
    direct: bool,
) -> Answer {
    if kind == Kind::ScopedBody && direct {
        return Answer::No(Refusal::DirectLinkStands);
    }
    let h = may_hold(f, node, scope);
    if !matches!(h, Answer::Yes { .. }) {
        return h;
    }
    match may_hand_in(standing, kind) {
        Ok(()) => h,
        Err(r) => Answer::No(r),
    }
}

/// Where a forwarder stands in the text's order (M7, derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward
/// may overturn it, #328): a direct link first, then a consented contact, and a serve seat only as last resort. A direct link to the
/// recipient is no peer of the list: where it stands it is used before any ([`Rank::Direct`]), and no scoped body is handed to a forwarder
/// ([`may_hand_to`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Rank {
    /// The direct link to the recipient, before every forwarder.
    Direct,
    /// A consented contact: a peer that has said yes, a contact or a room both receive.
    Contact,
    /// A peer of no standing (it carries the sealed asks only).
    Stranger,
    /// A serve seat, as last resort.
    LastResort,
}

/// The rank of a forwarder of this standing in the text's order. The reference is `mailbox.RANK`.
pub fn rank_of<I>(standing: &Standing<I>) -> Rank {
    match standing {
        Standing::SharedRoom(_) | Standing::Contact(_) => Rank::Contact,
        Standing::Stranger => Rank::Stranger,
        Standing::Seat(_) => Rank::LastResort,
    }
}

/// The peers of `peers` (each with its standing) a sender may hand an envelope to hold, each as [`may_hand_to`] answers it, in the text's order
/// ([`rank_of`]; within one rank by node key; never the order the peers are handed in): the host follows the order. While a direct link stands
/// no scoped body is handed to a forwarder. The reference is `mailbox.forwarders_for`.
pub fn forwarders_for<K: Ord + Clone, R: Ord + Clone, I>(
    f: &Facts<'_, K, R>,
    peers: &[(K, Standing<I>)],
    scope: &Scope<R>,
    kind: Kind,
    direct: bool,
) -> Vec<(K, Answer)> {
    let mut out: Vec<(Rank, K, Answer)> =
        peers.iter().map(|(n, s)| (rank_of(s), n.clone(), may_hand_to(f, s, n, scope, kind, direct))).collect();
    out.sort_by(|a, b| (a.0, &a.1).cmp(&(b.0, &b.1)));
    out.into_iter().map(|(_, n, a)| (n, a)).collect()
}
