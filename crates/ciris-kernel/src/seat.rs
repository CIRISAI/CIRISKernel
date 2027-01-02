//! **stands**: the seat as two consents, the bounded walk of live seats, and the members at the head a row
//! names (KERNEL.md sections 5 and 7; CC 2.7.5, 2.7.7, 2.7.8). `seat.py`.
//!
//! A seat of key k in scope s over object o is live iff a kept, concluded **offer** by a conferrer names
//! (k, s, o), a kept, concluded **acceptance** by k is paired with it, neither is withdrawn by its own
//! signer, and no counting cut removes it. The conferrer is one parameter with three values: the object's
//! own key, a key holding a live seat that may confer this one, or a group whose count is met over the head
//! the offer names. Which seat may confer which, what each holds, and every count are table data
//! ([`SeatLaw`]).
//!
//! When several counted acts on one object are concurrent, the holders of a scope over it are the keys
//! common to the tips, until a counted act names them all (tips wait). A counted act counts only if every
//! counted act it is built on counts, and a reader's own acknowledged line voids older-head acts for that
//! reader only ([`crate::line`]).
//!
//! Whether an offer or an unseat was validly made is concluded ([`seat_rule`]); whether a seat is live now
//! is derived ([`Seats`]). No instant, digest or list position is read.
//!
//! **A duty seat stands only on a member** (CC 4.5.4, "a non-member holds no duty"). Over any community (an
//! object that is its own founding row), a seat that makes its holder a duty holder stands only where that holder
//! holds the roster's seat over the same community at the same reading: a member seat, or the founding seat
//! where it holds `member`. A conferral on a key that is not a member seats nobody and is no voice in a duty
//! count; when the key's widening lands the seat stands with no further row. An end of the holder's stay ends
//! the duty seats whose offers are in that end's past: a counted removal from the roster, or the holder's own
//! withdrawal of a seat that holds `member`. Nothing revives: a later admission does not seat an offer so
//! ended, and a conferral that is not in the end's past waits for the next admission. At tips the duty seat
//! follows the folded roster. A seat the duty holders place that is no duty (a node's detector seat) is not
//! asked for membership.
//!
//! **A moderator's lone removal is in force only while the end rule says so.** It is an act under the
//! moderator's `moderate` standing, and the seat walk counts it as a live unseat only where the end rule of
//! [`crate::conferral`] (E2 to E8), re-expressed over seat rows, gives it in force over the rows held: an end of
//! that standing (the moderator's own laying down, a counted removal of it, the other holders' counted
//! withdrawal of its duty) takes it out of force from the end's head on, unless another duty holder's receipt
//! of it is held. An AI agent's key is seated in [`AGENT`], on the roster and in no count.
//!
//! **A founding record seats its listed members and its named duty holders** (CC 4.5.4), each by its own
//! signature on it, with no count. A founding row with a [`SeatRow::duty_holders`] map seats each key of `to`
//! that signed it in the row's own scope (`member`) and in each duty whose entry names it; one offer then
//! gives a key several seats, and [`Live::scope`] is the seat's scope, not always the offer's. A withdrawal of
//! the founding row that names a scope ([`SeatRow::scope`]) ends that one seat; one that names none ends every
//! seat the row gives its signer, which is an end of its stay. A founding row of scope `duty` with no map is
//! read as before. The duty rules engage over either.

use crate::cut::{Cut, CutSpec};
use crate::graph::Graph;
use crate::layers::{Concluded, Past};
use crate::line::{self, LineSpec};
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::rc::Rc;
use alloc::string::String;
use alloc::vec::Vec;
use core::cell::RefCell;

mod vote;
pub use vote::{
    election_counts, election_now, election_stands, election_view_stop, election_wiring, room_answer, room_locked_in,
    room_locked_in_full, LockClass, LockSince, RoomAnswer, RoomWait, LOCK_CLASSES,
};
pub use vote::{ElectionNow, ElectionWindow, NoElection};
pub use vote::{ViewStop, BALLOT_WINDOW_SECS, ELECTION_RANKS, GRACE_SECS_DEFAULT};

/// What a seat is over: a row (a group is the row that founded it) or a key.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Obj<I, K> {
    /// A row, by digest.
    Row(I),
    /// A key.
    Key(K),
}

/// A reference as the signed object writes it (CC 2.6.1.7; `manifests/signed_object_v2.cddl`, parent
/// repository): a row is named by its row id, a `hash-digest` `[-16, digest]` (inside a `row-ref` the
/// caller has read the edition); a key is named by its identity reference, the text
/// `urn:ietf:params:oauth:ckt:sha-256:` and 43 base64url characters.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reference<'r> {
    /// A `hash-digest`: the algorithm and the digest.
    Digest {
        /// The COSE algorithm; -16 is SHA-256.
        alg: i64,
        /// The digest bytes.
        digest: &'r [u8],
    },
    /// A text reference.
    Text(&'r str),
}

/// The COSE algorithm of SHA-256, the one a row id uses.
pub const SHA_256: i64 = -16;
/// The prefix of an identity reference (RFC 9278 JWK thumbprint URI, SHA-256).
pub const IDENTITY_PREFIX: &str = "urn:ietf:params:oauth:ckt:sha-256:";

/// Whether a text is an identity reference: the prefix and exactly 43 base64url characters.
pub fn is_identity_reference(s: &str) -> bool {
    s.strip_prefix(IDENTITY_PREFIX)
        .is_some_and(|t| t.len() == 43 && t.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_'))
}

impl<I, K> Obj<I, K> {
    /// The object a reference names, read from its form alone: a SHA-256 `hash-digest` of 32 bytes is a row,
    /// an identity reference is a key, and anything else names nothing. `row` and `key` turn the reference
    /// into the caller's own id types.
    pub fn from_reference(r: Reference<'_>, row: impl FnOnce(&[u8]) -> I, key: impl FnOnce(&str) -> K) -> Option<Self> {
        match r {
            Reference::Digest { alg, digest } if alg == SHA_256 && digest.len() == 32 => Some(Obj::Row(row(digest))),
            Reference::Text(t) if is_identity_reference(t) => Some(Obj::Key(key(t))),
            _ => None,
        }
    }
}

/// Who confers a seat.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Conf {
    /// The object's own key.
    Own,
    /// A key holding a live seat that may confer this one (`under`).
    Seat,
    /// A group, whose count over the head the row names is met.
    Group,
    /// A root grant ([`SeatRow::bundle`] the grant's id): the seat the grant gives its key in the room it names, for
    /// its duty, read against the trust root this node reads ([`CutSpec::trust_root`], [`crate::root::RootView::seat_grant`]).
    /// The row is the owner's acceptance of the grant: signed by the owner of the grantee's key, `to` the grantee, citing
    /// the owner binding it is made under ([`SeatRow::cites`]); the seat lane reads it through the standing reading
    /// ([`root_reading`]).
    Root,
}

/// The least length of the window of a lone admission, in seconds: 72 hours (CC 4.5.13, "a family MAY set it longer and
/// never shorter"). A record stating none, a value that is not a number, or one under this reads as this.
pub const LONE_ADMIT_FLOOR_SECS: u64 = 259_200;

/// What a family record says of the policy member `lone_admit_window_secs` ([`SeatRow::lone_admit_window`]).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[non_exhaustive]
pub enum LoneWindow {
    /// The adapter does not read the field. Nothing lands by a lone admission: the length is unknown, and an unset fact
    /// never gives the shorter window.
    #[default]
    Unread,
    /// The record states none: the field is absent, or is not a number. The window is [`LONE_ADMIT_FLOOR_SECS`].
    Unstated,
    /// The record states this many seconds. Under [`LONE_ADMIT_FLOOR_SECS`] it reads as the floor.
    Secs(u64),
}

/// What a record row says of a member the tips of a roster are compared by (CC 2.7.8, "The protocol and policy in force at a
/// head": `consensus_protocol_entrenched`, `policy`, `membership`, "compared by equality"). The one shape the host answers it in,
/// with the default [`Fact::Unread`]: a fact the host does not give never makes two versions equal.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Fact<T> {
    /// The host does not read the member. Two tips under different record versions that leave it unread wait at their common
    /// members; two tips under one record version are equal without reading it.
    #[default]
    Unread,
    /// The record states none: the member is absent. Its reading is the text's default (entrenched false, membership public)
    /// and, for the record's `policy`, only absent.
    Unstated,
    /// The record states this value.
    Stated(T),
}

/// What `law.lock` reads (CC 4.5.13: a community with no duty holder is locked, from its founding where the founding seats nobody).
/// The default, and any setting a caller forgets, is [`LockLaw::AsText`]: it locks. Only a check about counting votes on a roster
/// states [`LockLaw::NotRead`].
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum LockLaw {
    /// The lock is read as the text has it.
    #[default]
    AsText,
    /// The lock is not read: a room with no duty holder goes on as it does (the worlds that test the count).
    NotRead,
}

/// What `law.early_close` reads (CC 4.5.13, as ruled): where the set holds, from every person of the electorate, one ballot that
/// counts, the acceptance needs no landing of the ballot window. The default is [`EarlyClose::On`].
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum EarlyClose {
    /// The early close is read.
    #[default]
    On,
    /// The acceptance needs its landing always.
    Off,
}

/// An election's id as the kernel names it (CC 4.5.13 "One result on every node"): the room and the ids of the latest seating
/// rows that count, ascending; empty for a room never seated (the roster's genesis). The host hashes it; the kernel never does.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct ElectionId<I, K> {
    /// The room (community) the election is for.
    pub room: Obj<I, K>,
    /// The latest seating rows that count, in order of id; none for the genesis of the roster.
    pub tips: Vec<I>,
}

/// How the regime of a tip holds one member: absent, a value, or unread by the version `I` (equal to nothing but itself).
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Held<V, I> {
    Absent,
    Val(V),
    Unread(I),
}

/// The regime of a tip: the protocol, the entrenched flag, the record's policy, the membership, and a founders' seating.
type Regime<'a, R> = (
    Option<&'a <R as SeatRow>::Word>,
    Held<bool, &'a <R as Row>::Id>,
    Held<&'a <R as SeatRow>::Word, &'a <R as Row>::Id>,
    Held<bool, &'a <R as Row>::Id>,
    Option<usize>,
);

/// What an owner-binding says its own key is (its `{target_kind}`): a machine's key. A binding that states none, or a guardian's (`person`), types
/// nobody ([`SeatRow::target_kind`] is `None`). CC 8.3.4 "A key's kind across its records", CC 3.2 "Who owns a key".
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[non_exhaustive]
pub enum MachineKind {
    /// The bound key is a node's.
    Node,
    /// The bound key is an AI agent's.
    Agent,
}

/// What a row is, as the seat reads it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SeatKind {
    /// An offer of a seat.
    Offer,
    /// An acceptance of an offer.
    Accept,
    /// A withdrawal of a row by its own signer (or by the holder against the offer that seats it).
    Withdraw,
    /// An unseat: a cut on the seat slot.
    Unseat,
    /// A cosignature, a voice for a counted row.
    Cosign,
    /// A ranked ballot ([`SeatRow::ranking`], best first), naming its election by [`SeatRow::of`].
    Ballot,
    /// A member's decline of the election its [`SeatRow::of`] names: the count is read with its signer struck.
    Decline,
    /// A reader's acknowledgement of a head (with [`SeatRow::room`]). With [`SeatRow::of`] naming a
    /// moderator's lone removal instead, a receipt of that act, which keeps it in force after the moderator's
    /// standing ends: a duty holder's, or with [`Conf::Group`] the room's count's, met over the persons at the
    /// heads it names.
    Ack,
    /// A quarantine marker (`quarantine:{state}`, CC 3.1.9.2) of a key ([`SeatRow::target_key`]): state `withhold`,
    /// or `release`, its withholder's supersedes of the withhold it names by [`SeatRow::target`]. A lone act of a
    /// `slash` holder.
    Quarantine,
    /// A slashing verdict (`slashing:{outcome}`) about a key ([`SeatRow::target_key`]): `proven_rogue` or
    /// `not_proven` ([`SeatRow::outcome`]); it fires only on a proven ground. A lone act of a `slash` holder.
    Slashing,
    /// A takedown notice of a content row ([`SeatRow::of`]). A lone act of a `takedown` holder.
    TakedownNotice,
    /// A `reconsideration:{grounds}` row naming ([`SeatRow::of`]) a takedown notice, with its
    /// [`SeatRow::outcome`] (`reversed` takes the takedown down). A lone act of a `review` holder (CC 4.5.5).
    Reconsideration,
    /// The accord's halt (`accord:invoke:constitutional:{halt_id}`, CC 4.2.1.1): one holder's act, which fires and is
    /// no voice (the ruling of 2026-11-28).
    Halt,
    /// The halt's confirmation (`accord:lifecycle:confirmed`): one cosigned row naming ([`SeatRow::cites`]) the halt,
    /// a strict majority of the standing holders; the halting holder signs it as anyone ([`Act::HaltConfirm`]).
    HaltConfirmed,
    /// `window:held` of an election (CC 4.5.13): the held row of the ballot window (no candidate) or of a candidate's grace
    /// ([`SeatRow::window_cand`]), naming the election ([`SeatRow::election_id`]), at the signer's own instant
    /// ([`SeatRow::asserted`]).
    WindowHeld,
    /// `window:landed` of an election: a landing that names its held row ([`SeatRow::window_held`]), at the signer's own instant
    /// ([`SeatRow::asserted`]); the signer is the held row's.
    WindowLanded,
    /// A `membership:proposal:v1`: an invitation to one key ([`SeatRow::to`], exactly one) into the group
    /// [`SeatRow::obj`] names, with the role it offers ([`SeatRow::role`]), the roster head its emitter read
    /// ([`SeatRow::head`]) and a required end ([`SeatRow::expires`]). It seats no one: a widening that seats a key not
    /// active in the group reads it through the key's acceptance ([`SeatRow::answers`], [`widening_enabled`]). A
    /// proposal naming nobody concludes nothing (no open door).
    Proposal,
    /// An answer to a self roster's proposal (`objection:assent:v1` or `objection:raised:v1`, CC 3.3.6.4 and 3.1.9.2):
    /// [`Row::signer`] is the voting key, [`SeatRow::answers`] the proposal it answers (the proposal's id is also among
    /// [`Row::names`]), [`SeatRow::says`] the state (`assent` or `raised`), and [`SeatRow::obj`] the identity key of the
    /// roster it votes in (`Obj::Key`, the answer's `cohort_key_id`). An answer whose object is not the proposal's
    /// roster is not read. The strict majority of the roster approving, the proposer counted, lands the proposal at
    /// once (an `assent` is a voice of it, through the key view like every voice: [`answer_keys`]); a strict majority
    /// of the others raising refuses it. A key that answers both ways says nothing.
    Answer,
    /// Anything else.
    Other,
}

/// The fields the seat reads. Every accessor has a default for a row that does not carry the field.
pub trait SeatRow: Row {
    /// A scope or policy name.
    type Word: Ord + Clone + AsRef<str>;
    /// What the row is.
    fn seat_kind(&self) -> SeatKind;
    /// The caller's word for scope `s`. **Required.** The crate names one scope itself: `moderate`, which the
    /// lone signer of a founding record with no `duty_holders` map holds (CC 4.5.4: "A record one person signs
    /// MAY name none, and that person then holds every declared duty"; `moderate` is a duty every record
    /// declares). For a `String` word: `fn word(s: &'static str) -> String { s.into() }`; for a `&'a str` word:
    /// `fn word(s: &'static str) -> &'a str { s }`.
    fn word(s: &'static str) -> Self::Word;
    /// On an owner-binding (an offer of scope `owner`): the `author` of its payload, the `iss` of the one who authors the
    /// row (CC 2.6.1.3: "An authored family's payload carries `author`"); `None` on a binding
    /// whose payload states none. **Required**, so an adapter cannot leave it unsaid (with a default a binding naming no
    /// author would read as one). The owner a binding names is its author, and the binding seats only where its owner
    /// statement ([`SeatRow::to`]) is the author's key or a key of the author's person read in the binding's own past
    /// (CC 2.6.1.7: "A statement's key MUST be a key of its `iss`"); with no author the binding concludes nothing
    /// ([`Seats::owner`]).
    ///
    /// **On every other row** (from 0.19.0): the identity the row is signed as, the wire's `iss`, and on a resignation its `member` (CC 2.6.1.4 "The
    /// leaving member, equal to the CWT sub"). In a room a row that states somebody else than its signer signs as there is kept and is nobody's: no voice, no
    /// act, no leaving (`KEY_IN_ROOM.md` 2a). State it also where it is the signing key itself: such a row of a key that a person's list has is the person's, unless
    /// the key had an identity of its own (from 0.19.1; 0.19.0 read it as nobody's). `None` says nothing, and the row is read by its signer alone, as before 0.19.0.
    fn author(&self) -> Option<&Self::Key>;
    /// **On a counted row, whom cosigner `k` signs as** (from 0.20.0): the `iss` of that cosigner's own statement over the row, as [`SeatRow::author`] is the presenting signer's.
    /// Read like it: the signature is the named person's voice where that person's list has the key, and no voice where it names somebody the key does not sign as. `None`
    /// (the default) says nothing, and the signature is read by the lists of keys alone, as before: then a key that two persons' lists hold is no voice.
    fn cosigner_author(&self, _k: &Self::Key) -> Option<&Self::Key> {
        None
    }
    /// The keys an offer or unseat names.
    fn to(&self) -> &[Self::Key] {
        &[]
    }
    /// Its scope (an offer, unseat, or a standing acceptance). On a withdrawal: the one seat of the row it
    /// withdraws that it ends (a founder laying down one duty of a founding record), or `None` for every seat
    /// that row gives its signer.
    fn scope(&self) -> Option<&Self::Word> {
        None
    }
    /// The object (an offer, unseat, or a standing acceptance).
    fn obj(&self) -> Option<Obj<Self::Id, Self::Key>> {
        None
    }
    /// Who confers.
    fn conf(&self) -> Option<Conf> {
        None
    }
    /// For a conferred seat, the offer whose seat it is under.
    fn under(&self) -> Option<&Self::Id> {
        None
    }
    /// Further signatures on the row itself.
    fn cosigners(&self) -> &[Self::Key] {
        &[]
    }
    /// The subjects a row names (their keys are the row's own keys).
    fn subjects(&self) -> &[Self::Key] {
        &[]
    }
    /// The grant carries sub-delegation: it may confer the same or narrower.
    fn sub(&self) -> bool {
        false
    }
    /// The heads a counted row is counted over.
    fn head(&self) -> &[Self::Id] {
        &[]
    }
    /// The key this row revokes, where it is a `key:revocation` (the key of [`crate::key_end::KeyEndRow::revocation`];
    /// an adapter that implements both returns the same key from each), whoever signed it. The owner reading
    /// ([`Seats::owner`]) reads it with [`crate::Row::signer`] and [`SeatRow::head`] to tell the OWNER's revocation (the
    /// binding it names in `refs.head` ends, CC 2.4.1.1 "Who may revoke a key", #114) from the key's own, which
    /// [`crate::key_end`] reads by `signer == key`. Default: none, so a row type that presents no revocation ends no
    /// binding.
    fn key_revocation(&self) -> Option<&Self::Key> {
        None
    }
    /// For a key's own revocation row: whether it spares the act `act` that key signed, though it does not end it by its
    /// past (D12, row 17a): it states a moment, and either `act` states an instant before it, or `act` states none and
    /// `act_in_past` (the revocation has the act in its own past). A revocation that states no moment spares nothing.
    /// The adapter knows both instants. Default: `false`, so a row type that presents no moment voids every act.
    ///
    /// The instant alone holds no act up (CC 2.4.1.1 "An end is a cut"): the kernel asks this only for an act the revocation
    /// has in its past, or, with `act_in_past` false, for one the reader held first ([`SeatRow::held_first`]): there the instant decides, and
    /// an act that states none is not spared. Never answer from `act_in_past` where the act states an instant.
    fn revocation_spares(&self, _act: &Self, _act_in_past: bool) -> bool {
        false
    }
    /// For a key's own revocation row: whether it states a moment (`revoked_after`). One that states none voids every act of
    /// the key, held first or not. Default: `false`: [`SeatRow::held_first`] is then not asked, and an act beside the
    /// revocation falls.
    fn revocation_bounded(&self) -> bool {
        false
    }
    /// Whether the reader held this row before it held the row `end`: the reader's own fact, from its store (CC 2.4.1.1), and nothing else. A
    /// settled count is no part of it: the settled act keeps standing by its own rule (CC 2.7.8), and a row counted in it stands through
    /// it for nothing else. Asked for an act and the own revocation of the key that signed it, where the revocation states a
    /// moment; by [`crate::contact_end::contact`] for a binding and a ROTATION of a statement key of it; and by
    /// [`crate::key_end::counts_for`] and [`crate::key_end::counts_by`] for a row a key signed alone (a key grant, a consent, an
    /// attestation) and a revocation or a rotation of that key, never for a voice in a count or an acknowledgement. Compare the statement the revoked key signed on this row with the revocation's own (for a rotation, the OLD key's
    /// statement on this row with the old key's own on the rotation record, which both keys sign); another key's statement held
    /// early says nothing of it. Equal instants, or a row dropped and received again after the revocation, are not first.
    /// It is not enough: the act's own instant must also be before the moment ([`SeatRow::revocation_spares`]).
    /// Default: `false`, not held first: the act then stands only in the revocation's past.
    ///
    /// This is one reader's fact: two readers that received the rows in another order may answer differently, and stay so. A
    /// revocation that names the row makes every reader agree.
    fn held_first(&self, _end: &Self) -> bool {
        false
    }
    /// A community's record: the protocol it declares (CC 3.3.4: its `consensus_protocol`), a word of the closed
    /// set ([`RoomProtocol::parse`]; a word outside it is no protocol). Read on the founding record and on a change
    /// of the record (a counted offer of scope `record`). The protocol rows of the policy table (`cosigned_act`,
    /// `community_remove`, `wa_adjudication`: [`Policy::Protocol`]) are counted under the one in force
    /// ([`protocol_record`]). An adopter MUST implement it: with the default `None` no room has a protocol, so no
    /// removal and no admission under the room's protocol concludes in any room.
    fn consensus_protocol(&self) -> Option<&Self::Word> {
        None
    }
    /// A community's founding record: its `cohort_subkind`. `infrastructure` makes the object an
    /// [`CommunityKind::Infrastructure`] community ([`kind_of`]); any other value, or none, a community. Also what a LATER version of the
    /// record (scope `record`) states, for `public_declaration`: a version that states another concludes nothing.
    fn cohort_subkind(&self) -> Option<&Self::Word> {
        None
    }
    /// A group's founding record: its group kind (`family` for a family record, which carries a `family_key_id`;
    /// `community` or none for a community). `family` makes the object a [`CommunityKind::Family`] ([`kind_of`]),
    /// whatever its scope or `cohort_subkind`. Default `None`: a community.
    fn group_kind(&self) -> Option<&Self::Word> {
        None
    }
    /// An affiliation's record (CC 4.4.3.12): the designated official, a key, read from the record in force in an
    /// act's own past. Default `None`: the record names none.
    fn official(&self) -> Option<&Self::Key> {
        None
    }
    /// An affiliation's record: the body that conferred or oversees it (its founding row), whose review holders may
    /// countersign. **The field's name is the Constitution's to give**: this accessor is the one place it is read.
    /// Default `None`.
    fn overseen_by(&self) -> Option<&Self::Id> {
        None
    }
    /// The row's family parameter (the registered family names `quarantine:{state}`, `slashing:{outcome}`,
    /// `takedown_notice:{basis}`, `reconsideration:{grounds}`): a marker's state, a verdict's outcome, a notice's legal
    /// basis (an opaque word the kernel does not read but must have), a reconsideration's grounds. Default `None`.
    fn family_param(&self) -> Option<&Self::Word> {
        None
    }
    /// A reconsideration's outcome (`reversed`, `partial`, `upheld`), a row member. Default `None`.
    fn outcome(&self) -> Option<&Self::Word> {
        None
    }
    /// A key's registration (an offer of scope `registered` over its own key) that states the key is an AI agent's
    /// (its identity type). It is the key's own WORD that it is an agent's ([`word_of`]): the key is an agent's in a place where
    /// the row that gives it that place is this row or has it in its past (`KEY_KIND.md` 1). Read too on a list's first record: a
    /// voice whose every first record says so is an agent's voice, which seats no further key by its own count (ruled 2026-11-30).
    /// Default `false`.
    fn agent_registration(&self) -> bool {
        false
    }
    /// A key's registration (an offer of scope `registered` over its own key) that states the key is a node's: its
    /// identity type includes `node`. The twin of [`SeatRow::agent_registration`], and the key's own word as that is. A founding
    /// record whose every signer is a node's or an agent's at the record (the word in the record's own past) concludes nothing
    /// (`no_person_founder`; CC 3.1.3.2 "A node gives no acceptance"; CC 3.2 "Infrastructure does not vote"). An
    /// adopter MUST implement it: with the default `false` a node's key reads as a person's. Default `false`.
    fn node_registration(&self) -> bool {
        false
    }
    /// An onward trust edge (a `delegates_to` row) that speaks for a group, or a licence (`licensure`) issued under
    /// one: that group (the edge's `on_behalf`, the licence's authority), so a one-officer affiliation's edge or own
    /// licence is read as its counted act, a proposal until countersigned ([`countersigned`]). Default `None`.
    fn edge_body(&self) -> Option<Obj<Self::Id, Self::Key>> {
        None
    }
    /// On an END of a key's voice (a self roster's eviction of the key, a revocation of the key in either lane): the rows
    /// it names in `refs.trusted_through`, "the last rows of the revoked key held good" (at most 64). A row the key signed
    /// counts for its person only where every end the reader holds reaches it: it is among the end's ancestors, or among
    /// these or in their past ([`author_person_at`], M10.5). Default empty: the end holds no row good.
    fn trusted_through(&self) -> &[Self::Id] {
        &[]
    }
    /// The key a quarantine marker or a slashing verdict is about. Default `None`.
    fn target_key(&self) -> Option<&Self::Key> {
        None
    }
    /// A group's record: `consensus_protocol_entrenched`, or `None` where the record states none. `None` is "the record states
    /// none", and it reads false (CC 2.6.1): stating false and leaving it out are one act. A version that names an entrenched head
    /// and does not state `true` concludes nothing (CC 3.3.4 "Consensus-protocol amendment", ruled 2026-12-25; F5), so a change
    /// that states none no longer leaves the flag as it is. A host that does not read the flag at all returns `None` and sees its
    /// changes of an entrenched room stop, the safe side. Default `None`.
    fn protocol_entrenched(&self) -> Option<bool> {
        None
    }
    /// An infrastructure record's `admission_quorum_basis` (`founders`): a change moving it away concludes nothing
    /// (no weakening, CC 3.2). Default `None`, read as `founders`.
    fn admission_quorum_basis(&self) -> Option<&Self::Word> {
        None
    }
    /// A counted version of the group's record carrying `dissolved_at`: the act `dissolve`, after which no row over
    /// the group concludes and every seat over it ends. Default `false`.
    fn dissolves(&self) -> bool {
        false
    }
    /// An infrastructure room's recovery widening (CC 3.2): the row, counted at a strict majority over the holders
    /// of the bundle in force of the room's root, that names the key a stalled room's widening seats. Such a widening
    /// is undecided ([`stalled_recovery`]); the seat rule concludes nothing for it. Default `None`.
    fn bundle(&self) -> Option<&Self::Id> {
        None
    }
    /// A group's founding record: the id it declares for the group, which a reference naming the group by id
    /// alone names ([`group_of`]). A founding row is its group's object by its own digest whatever it declares.
    /// Default `None`: the row declares none.
    fn group_id(&self) -> Option<&Self::Id> {
        None
    }
    /// An admission's role: `founder` on an offer of the member seat over a family seats the founder role too (a
    /// family's one-row founder admission, F1); on a change of an infrastructure community's record (scope
    /// `record`), the keys it names are seated as founders (a founders' amendment, CC 3.1.3.2). Default `None`.
    fn role(&self) -> Option<&Self::Word> {
        None
    }
    /// A counted act: the protocol and policy in force at it, as one value the caller compares by equality.
    /// Tips whose values differ do not fold ([`Seats::tips_fold`]). `None` where the caller states none.
    fn regime(&self) -> Option<&Self::Word> {
        None
    }
    /// On an end of a moderator's standing: it lifts the receipts of acts under the ended standing, so only the
    /// count's own receipt keeps such an act in force (conferral's [`crate::conferral::ConferralRow::lifts`]).
    /// Honoured on a counted unseat and on a conferrer's withdrawal of its own offer that seats another (CC
    /// 2.4.1.1 (i) and (iii)); the holder's own end never lifts (`lifts_on_own_end`) and a lone removal lifts
    /// nothing. Default `false`.
    fn lifts(&self) -> bool {
        false
    }
    /// The policy row a count is read from.
    fn policy(&self) -> Option<&Self::Word> {
        None
    }
    /// The scope counted (default `member`).
    fn counted(&self) -> Option<&Self::Word> {
        None
    }
    /// The object counted over, when it is not the object.
    fn over(&self) -> Option<Obj<Self::Id, Self::Key>> {
        None
    }
    /// A declared threshold: a counted row's, read under a policy row it states with the binding off; on a record
    /// declaring a `weighted:{rubric}` protocol, that protocol's threshold. Never read from a row counted under the
    /// room's protocol (a quorum's number is its word's).
    fn need(&self) -> Option<usize> {
        None
    }
    /// An acceptance: the offer it accepts (none for a standing acceptance). A cosignature: the content
    /// it is a voice for.
    fn of(&self) -> Option<&Self::Id> {
        None
    }
    /// A window's landing: the opener it lands and the outcome it states. A self roster's lone-path eviction that
    /// lands `landed` ends the target's seat as a counted eviction does ([`SeatRow::evicts`]). Default `None`.
    fn landing(&self) -> Option<(&Self::Id, &Self::Word)> {
        None
    }
    /// An opener of a self roster's eviction window (`self_roster_evict`, CC 3.3.6.4): the key it proposes to evict.
    /// Default `None`.
    fn evicts(&self) -> Option<&Self::Key> {
        None
    }
    /// An opener of a self roster's addition window (`self_roster_add`): the keys it proposes to add. A landed addition
    /// seats each that signed the opener (its own consent). Default `None`.
    fn adds(&self) -> Option<&[Self::Key]> {
        None
    }
    /// A withdrawal: the row it withdraws.
    fn target(&self) -> Option<&Self::Id> {
        None
    }
    /// For a key's rotation record presented among the rows (the key lane in one causal order with the seat's): the
    /// old key it rotates and the key it rotates to. A counted row citing one has the old key as no voice (the
    /// subject of the dispute, T3). Default: none.
    fn rotates(&self) -> Option<(&Self::Key, &Self::Key)> {
        None
    }
    /// The content a cosignature names (default the row's own id).
    fn content(&self) -> Option<&Self::Id> {
        None
    }
    /// The rows a row cites (the wire's `refs.also.cites`; the Constitution's G23, G24): a reconsideration its
    /// takedown notice, a lift the act it lifts. Each cites one row. Default none. (A quarantine release is no citation: it names its
    /// withhold by [`SeatRow::target`], G21.)
    fn cites(&self) -> &[Self::Id] {
        &[]
    }
    /// The duties a founding row declares beside the four the law names.
    fn duties(&self) -> &[Self::Word] {
        &[]
    }
    /// A founding record's duty holders (CC 4.5.4): per duty, the members who hold it. Read on a founding row
    /// only (an offer whose object is its own id). Where it is not empty, the row seats each key of
    /// [`SeatRow::to`] that signed it (signer or cosigner) in the row's own scope (`member`), and each such key
    /// an entry names in that entry's duty; a key of `to` that did not sign is seated in nothing, whatever it
    /// accepts later, and an entry's key that is not a listed signer is seated in nothing. Default empty: the
    /// founding row seats each key of `to` that signed it in its one scope (a founding row seats by the
    /// signatures on it, with or without a map). A withdrawal of the founding row that names a
    /// scope ([`SeatRow::scope`] on the withdrawal) ends that one seat of its signer's.
    fn duty_holders(&self) -> &[(Self::Word, Vec<Self::Key>)] {
        &[]
    }
    /// Whether the record carries a `duty_holders` member at all, even an empty one (CC 4.5.4 "What the five lines give"). A
    /// founding record that carries it is judged whole by the text ([`founding_reading`]): an entry naming a key that did not
    /// sign, several persons signing and none named, a declared duty nobody holds, and a later version of the record that
    /// carries the member, are refused. A record that does NOT carry it is the older presentation, stored before the map was
    /// written, and stands as it did (its listed signers are members, and nobody holds a duty it names).
    ///
    /// **Required, with no default**: said wrongly it either refuses every amendment of a community's record (`true` for one that
    /// carries no member) or passes a new record that names nobody as an older one (`false` for one that carries an empty member).
    /// Say whether the member is in the row's payload, and nothing else.
    fn duty_holders_carried(&self) -> bool;
    /// A roster merge (the text's `group:roster` version, CC 4.4.3.17): a counted offer of scope `member` naming two
    /// or more tips of its room as its heads, stating its member roster outright in [`SeatRow::merge_members`] (an
    /// infrastructure room's founders among them) ([`merge_concludes`]). It carries no duty seats (the
    /// Constitution's N5): the duty seats, the founder and node seats among them, are the fold of the conferral,
    /// withdrawal, resignation and election rows in its past over the roster it states.
    fn merge(&self) -> bool {
        false
    }
    /// A roster merge's member seats ([`SeatRow::to`] is every key it seats in any scope).
    fn merge_members(&self) -> &[Self::Key] {
        &[]
    }
    /// A record's whole-number weights, read by a `weighted:{rubric}` protocol on the record that declares it
    /// ([`protocol_record`]; a counted row's own weights are read only under a policy row the row states, binding
    /// off).
    fn weights(&self) -> &[(Self::Key, u64)] {
        &[]
    }
    /// A ranked offer's options.
    fn options(&self) -> &[Self::Key] {
        &[]
    }
    /// A ballot's ranking.
    fn ranking(&self) -> &[Self::Key] {
        &[]
    }
    /// The election a ballot, a decline, an acceptance or a window row names (CC 4.5.13): the room and the latest seating rows. Default
    /// `None`: a row that names none concludes nothing as an election's row.
    fn election_id(&self) -> Option<ElectionId<Self::Id, Self::Key>> {
        None
    }
    /// An acceptance's set: the ids of the ballots, withdrawals, declines, resignations and the rows showing a person has no key
    /// that stands, which it was counted over (the digest's stand-in, [`SeatRow::election_id`] being the election). Default empty.
    fn set(&self) -> &[Self::Id] {
        &[]
    }
    /// A founding record's `election_grace_secs` (the policy member of the room's record): the seconds of a candidate's grace. Default
    /// `None`: the record states none, and the grace is [`vote::GRACE_SECS_DEFAULT`] (86,400).
    fn election_grace_secs(&self) -> Option<u64> {
        None
    }
    /// A grace's held row names its candidate here; the ballot window's names none. Default `None`.
    fn window_cand(&self) -> Option<&Self::Key> {
        None
    }
    /// A window landing's held row. Default `None`: a landing naming none closes nothing.
    fn window_held(&self) -> Option<&Self::Id> {
        None
    }
    /// The deputy's edge an act acts under (CC 4.5.4: "A deputy's act counts under the seat it hangs from, where that seat is live at the head the
    /// act names"): the row the act names as its edge. The act is a lone act of a duty (a quarantine, a slashing verdict, a takedown notice, a
    /// content withhold, a lone removal of an agent's key) signed by the edge's delegate. Not the act's own `under()` (that is an offer's, the
    /// row it hangs from), and not `agent_consent::acts_under`. Default `None`: a host that fills nothing reads as before, no act is a
    /// deputy's. The model is the row field `under_edge` (`seat.py` `deputy_act_reason`).
    fn under_edge(&self) -> Option<&Self::Id> {
        None
    }
    /// A held row of the end a seat's own row states (CC 4.5.13, "One result on every node"): the seating row it names (an offer, a founding
    /// record too; its [`SeatRow::expires`] is the end it states). The row is a [`SeatKind::WindowHeld`] that names no election, and its landing
    /// ([`SeatRow::window_held`]) is signed by its signer. Default `None`: a held row names no seat, and a stated end closes nothing. The model
    /// is `seat.py` `send_held`.
    fn window_seat(&self) -> Option<&Self::Id> {
        None
    }
    /// A membership acceptance (or decline): the proposal it answers, under `refs.answers`, its whole binding to it.
    /// A widening seats a key not active in the group only through an acceptance that answers a proposal
    /// ([`SeatKind::Proposal`]) for that group ([`widening_enabled`]). Default `None`: an acceptance that answers none
    /// admits no one.
    fn answers(&self) -> Option<&Self::Id> {
        None
    }
    /// What an answer or a landing says (one method for the seat and the window): a window answer's word (`assent`,
    /// `raised`, `for`, `against`, `cosign`, `ballot`, `object`, `withdraw`), a landing's outcome, and an
    /// [`SeatKind::Answer`]'s state (`assent` or `raised`). Default `None`.
    fn says(&self) -> Option<&Self::Word> {
        None
    }
    /// A proposal's `expires_at`, in the unit [`SeatRow::asserted`] states its own instant in (the crate compares the
    /// two and never converts them). Default `None`: a proposal stating none is refused, `expires_at` being required.
    fn expires(&self) -> Option<i64> {
        None
    }
    /// A family record's policy member `lone_admit_window_secs` (the length of the window of a lone admission of a member
    /// whose keys are lost, CC 3.3.4, CC 4.5.13), read on the founding record and on a change of the record: whether the
    /// adapter reads the field ([`LoneWindow::Unread`], the default: no window ever elapses, because a fact the caller did
    /// not give must never give a shorter window), the record states none ([`LoneWindow::Unstated`]: the field is absent
    /// or **not a number**), or states `n` seconds ([`LoneWindow::Secs`]). The crate reads at most this field, at the
    /// record in force at the head the proposal names, and never less than [`LONE_ADMIT_FLOOR_SECS`].
    fn lone_admit_window(&self) -> LoneWindow {
        LoneWindow::Unread
    }
    /// The instant the row's signer states for it (`asserted_at`), in the unit of [`SeatRow::expires`]. A widening is
    /// read through its own stated instant against its proposal's end, never a clock (CC 3.1.3.2 Admission (3), (4)).
    /// Default `None`.
    fn asserted(&self) -> Option<i64> {
        None
    }
    /// A key's registration that states `user` among its `identity_type`: an offer of scope `registered` over its own
    /// key, or, for a person's own genesis `key:record`, the offer that FOUNDS its self roster (`Conf::Own`, scope
    /// `self`, over its own row, `to` the key; one row has one seat kind). The set may also hold `accord_holder` (a
    /// key whose set is `{user, accord_holder}` qualifies, one that is `accord_holder` only does not; the
    /// Constitution's ruling on Q17). An owner reading ([`Seats::owner`]) names an owner only where its key has such
    /// a registration among the rows read; the binding itself concludes without it
    /// ([`SeatRow::agent_registration`] is the agent's twin). Default `false`.
    fn user_registration(&self) -> bool {
        false
    }
    /// On a person's registration row ([`SeatRow::user_registration`]): whether the node reading places that person in a minor band (`age::placed_minor`).
    /// A band stays with its person, so a host answers it on the person's own node only, and `false` on every other node. An owner whose registration says so
    /// counts for nothing (CC 3.2 "Who may be an owner"; issue #105). Default `false`: no band is read, as before.
    fn registrant_in_minor_band(&self) -> bool {
        false
    }
    /// On a row that seats `key` in a room: what the first records of that key that the reader HOLDS say of it, all together, as
    /// `(node, agent)`; `(false, false)` where one of them says neither, so that the key is a person's. Read only where the row's own past holds no first
    /// record of the key (a silent row, `KEY_IN_ROOM.md` 2c). Default `None`: no record of the key is held, or the host does not say.
    fn held_kinds(&self, _key: &Self::Key) -> Option<(bool, bool)> {
        None
    }
    /// On an owner-binding (an offer of scope `owner` over a key): what the binding says its OWN key is, the wire's `{target_kind}` as a
    /// [`MachineKind`]: `node` or `agent` types that key a machine's, live or ended, whatever other record of the key says (CC 8.3.4). Only a
    /// binding the bound key itself signed types it. A binding that states none, or a guardian's (`person`), types nobody. Default `None`.
    fn target_kind(&self) -> Option<MachineKind> {
        None
    }
    /// A membership resignation: a [`SeatKind::Withdraw`] that names no [`SeatRow::target`] and no scope, over the
    /// group [`SeatRow::obj`] names, at the roster heads it names ([`SeatRow::head`], and among [`Row::names`]). The
    /// crate derives what it ends: every `member` or `agent` seat of its signer over the group standing at those heads;
    /// where no stay stands there it concludes nothing. Default `false`.
    fn resigns(&self) -> bool {
        false
    }
    /// The key whose signature verified this row, as checked by the door (the room key a voice signed through in a
    /// private room); never a value the row states. The election reads a fork per signing key: two keys of one voice
    /// are two keys. `None`: the signer is read as the signing key, so two concurrent rows of one signer are a fork
    /// unless chained.
    fn signing_key(&self) -> Option<&Self::Key> {
        None
    }
    /// An acknowledgement: the object (room) whose head it acknowledges. On a CONTENT row a notice names (`of()`: a
    /// takedown, quarantine or slashing notice's content), the room the content is in: the lone-act rule reads
    /// `room()`, else `obj()`, there (persist K32). Default `None`.
    fn room(&self) -> Option<Obj<Self::Id, Self::Key>> {
        None
    }
    /// A `detection:*` row (CC 3.4.8, CC 4.5.7): a node's claim that a match was made. A takedown notice on the basis `perceptual_hash_csam` that names one is
    /// signed by the owner of the node that signed it (`detection_owner_signs`). Default false.
    fn detection(&self) -> bool {
        false
    }
    /// The digests of the bytes the row commits to (its blob, its in-row bytes and its disclosures), as the host names them: the kernel compares them for
    /// equality only. A takedown notice counts for every row of its room that commits to a digest the notice's content row commits to (CC 4.5.3, "The
    /// same bytes in two rooms"; [`crate::withdraws::takedowns`]). Default none: the row is reached only by a notice that names it.
    fn commits_to(&self) -> &[String] {
        &[]
    }
    /// A community's record: the licence classes its charter declares (CC 3.4.7, CC 4.4.3.12: "the charter enumerates
    /// the licence classes the affiliation issues"; any community may be an authority), each with its `legal_weight`,
    /// read by [`crate::charter`]. A version is the whole record: `None` (or none listed) declares none. Default
    /// `None`.
    fn licence_classes(&self) -> Option<&[(Self::Word, bool)]> {
        None
    }
    /// A community's founding record: its `declared_cohort`. `affiliations` makes the object a
    /// [`CommunityKind::Affiliation`] ([`kind_of`]). Default `None`.
    fn declared_cohort(&self) -> Option<&Self::Word> {
        None
    }
    /// On an owner binding: the group it names in `on_behalf_of` (CC 3.4, "A key held for an organisation"): its founding record
    /// ([`kind_of`]) must be an affiliation's, or the binding concludes nothing (`owner_binding_not_an_affiliation`); not held, the
    /// reading waits on it. Default `None`: a personal steward's binding.
    fn on_behalf_of(&self) -> Option<ObjOf<Self>> {
        None
    }
    /// A `content_class:{class}` flag row (CC 4.5.13, CC 3.3.12). Where its signer holds `moderate` at the head it names it is a withhold,
    /// a lone act of that duty ([`content_withhold`]), and the members may lift it; the same row of a member with no such duty is the
    /// proposal that opens a window, and no act. Default false.
    fn content_flag(&self) -> bool {
        false
    }
    /// A founding row that declares its community's `membership` `private` (CC 3.1.3.2): a private room, whose
    /// roster seats room keys. Read on a founding row only. Default false: a founding row with no `membership`
    /// reads public. A room is private or public by its founding row, and no record change moves it (people
    /// found a new room). A seating finality refuses there is the text's `membership_room_key_ended`.
    fn private_room(&self) -> bool {
        false
    }
    /// The record version's `consensus_protocol_entrenched` as the tips of a roster are compared by it (CC 2.7.8; absent reads
    /// false, CC 2.6.1). Not [`SeatRow::protocol_entrenched`], which the F5 rule reads and whose `None` cannot say whether the host
    /// reads the flag. Default [`Fact::Unread`]: two tips under different record versions then wait at their common members.
    /// [`Fact::Stated`] `(b)`: the record states `b`; [`Fact::Unstated`]: it states none.
    fn regime_entrenched(&self) -> Fact<bool> {
        Fact::Unread
    }
    /// The record version's `policy` member as the tips of a roster are compared by it (CC 2.7.8): an opaque word that is equal
    /// exactly when the two policy maps are equal, such as the hex of the digest of the member's canonical encoding (the crate
    /// compares it by equality and reads nothing in it). Not [`SeatRow::policy`], which is the act's own word. [`Fact::Unstated`]:
    /// the record carries no `policy`, which equals only another absent one (no sentence gives it a value, so a stated empty map
    /// differs from it). Default [`Fact::Unread`].
    fn regime_policy(&self) -> Fact<&Self::Word> {
        Fact::Unread
    }
    /// The record version's `membership` as the tips of a roster are compared by it (CC 2.7.8; [`Fact::Stated`] `(true)`: private).
    /// Absent reads public (CC 2.6.1). A room is private or public by its founding record and no change moves it (CC 3.3.2), so a
    /// change that states none ([`Fact::Unstated`]) has the founding record's. Not [`SeatRow::private_room`] (a plain bool read on the
    /// founding row, which cannot say it is unread). Default [`Fact::Unread`].
    fn regime_membership(&self) -> Fact<bool> {
        Fact::Unread
    }
}

/// A count, read from the policy table.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Policy {
    /// `yes / n >= num / den`, and n > 0.
    AtLeast(u64, u64),
    /// `yes / n > num / den`.
    Strict(u64, u64),
    /// `yes / n > num / den`, and never fewer than `least` voices (`StrictFloor(num, den, least)`): a plain
    /// threshold with a floor; the member a removal names is a voice of it, as on any plain count.
    StrictFloor(u64, u64, u64),
    /// The recall (CC 4.5.13: "A recall is one row cosigned by more than two thirds of the standing roster ... The
    /// floor is two voices"): [`Policy::StrictFloor`]'s comparison and floor, counted over the base less the key it
    /// removes, that key no voice (it judges one holder, as the lift does).
    Recall(u64, u64, u64),
    /// One voice.
    One,
    /// The threshold the row declares.
    Declared,
    /// The room's declared protocol: the count its record in force declares ([`protocol_record`],
    /// [`RoomProtocol`]); the policy table's protocol rows (`cosigned_act`, `community_remove`, `wa_adjudication`).
    /// Met by nothing where no protocol of the set is in force.
    Protocol,
    /// The ranked tally: the ballots the row names, and the row seats the winner.
    Ranked,
    /// CC 4.5.4 (iv): conferral by a strict majority of the duty holders.
    DutyConfer,
    /// CC 4.5.4 (iv): withdrawal by a strict majority of the other duty holders.
    DutyWithdraw,
    /// CC 3.3.4 `unanimous`: every member at the head signs an admission; a removal is signed by every
    /// member but the one it names, and those signers are a strict majority of the roster.
    Unanimous,
    /// CC 3.3.4 `weighted:{rubric}`: the sum of the signing members' whole-number weights reaches the
    /// whole-number threshold, both carried on the group's signed record (here: the row's `weights` and
    /// `need`).
    Weighted,
    /// CC 4.5.13, the members' check as a counted row: an offer that seats again an agent's key a moderator
    /// removed alone. Its voices are the signers of the objections it names ([`lift_voices`]), the removal's
    /// author and the key it seats no voice; it is met by more than half of the members at the head the
    /// removal names (persons: the key removed is an agent's, in no count), the removal's author apart, never
    /// fewer than two voices. A counted row of this policy that is no such re-seating concludes nothing.
    Lift,
    /// Not a count (a seat, not a threshold).
    NotACount,
}

/// A room's declared protocol (CC 3.3.4: its record's `consensus_protocol`), one of the closed set of the
/// Constitution's `consensus_protocols.tsv` (copied into `data/`): who is counted and the rule the count meets. A word
/// outside the set is no protocol: a protocol row counted under it concludes nothing, and a change of the record naming
/// it changes nothing. A quorum's number, and a weighted count's weights and threshold, are the record's (the word, and
/// the record row that states it: [`SeatRow::weights`], [`SeatRow::need`]), never a counted row's.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum RoomProtocol {
    /// `founder_only`: one founder signs an admission, counted over the founders (scope `founder`); the set states no
    /// removal under it, so a removal concludes nothing.
    FounderOnly,
    /// `unanimous`: every member signs an admission; a removal is signed by every member but the one it names, and
    /// those signers are a strict majority of the roster ([`Policy::Unanimous`]).
    Unanimous,
    /// `majority`: more than half of the members sign.
    Majority,
    /// `quorum:{m}/{n}`: any `m` members sign, `m` an absolute count, `1 <= m <= n`.
    Quorum(u64, u64),
    /// `weighted:{rubric}`: the sum of the signing members' weights reaches the threshold, both on the record.
    Weighted,
}

/// The kinds of the protocol set, as `consensus_protocols.tsv` writes them, in its order.
pub const PROTOCOL_KINDS: [&str; 5] = ["founder_only", "unanimous", "majority", "quorum:{m}/{n}", "weighted:{rubric}"];

/// A whole number of a protocol word: one to nine digits, no leading zero (one spelling per number).
fn protocol_count(w: &str) -> Option<u64> {
    let ok = (1..=9).contains(&w.len()) && w.bytes().all(|b| b.is_ascii_digit()) && !w.starts_with('0');
    if ok {
        w.parse().ok()
    } else {
        None
    }
}

impl RoomProtocol {
    /// The protocol a record's word names, or `None` for a word outside the set.
    pub fn parse(w: &str) -> Option<RoomProtocol> {
        match w {
            "founder_only" => return Some(RoomProtocol::FounderOnly),
            "unanimous" => return Some(RoomProtocol::Unanimous),
            "majority" => return Some(RoomProtocol::Majority),
            _ => {}
        }
        if let Some(q) = w.strip_prefix("quorum:") {
            let (m, n) = q.split_once('/')?;
            let (m, n) = (protocol_count(m)?, protocol_count(n)?);
            return (m <= n).then_some(RoomProtocol::Quorum(m, n));
        }
        match w.strip_prefix("weighted:") {
            Some(rubric) if !rubric.is_empty() => Some(RoomProtocol::Weighted),
            _ => None,
        }
    }
    /// The protocol a record's word names (`infrastructure` false), or the word an infrastructure community's
    /// record may state (CC 3.2, "Live and stalled"): `quorum:{M}/{N}`, M an absolute count of founder voices, at
    /// least 2 and the strict majority of N (`N / 2 + 1`), N the cap on its active founders. Any other word there
    /// (`quorum:1/1`, `quorum:2/5`, `quorum:3/3`, `majority`) is none, the text's
    /// `federation_community_consensus_protocol_violation`. M is never recomputed from the founders held.
    pub fn parse_in(w: &str, infrastructure: bool) -> Option<RoomProtocol> {
        let p = RoomProtocol::parse(w)?;
        if !infrastructure {
            return Some(p);
        }
        match p {
            RoomProtocol::Quorum(m, n) if m >= 2 && m == n / 2 + 1 => Some(p),
            _ => None,
        }
    }
    /// The body a count under it is taken over: the founders for `founder_only` (a family's protocol, Q3: the
    /// founders its record names; no family is built, and no community may declare it: [`community_protocol`]), the
    /// members otherwise.
    pub fn body(self) -> &'static str {
        match self {
            RoomProtocol::FounderOnly => "founder",
            _ => "member",
        }
    }
}

/// Where a conferred scope lies.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Over {
    /// Over the same object as the seat that confers it.
    Same,
    /// Over the conferring holder's own key.
    Holder,
}

/// The table data the seat reads (CC 4.5.4 and the policy table). None of it is code.
#[derive(Clone, Debug, Default)]
pub struct SeatLaw {
    /// The duties the law names (`moderate`, `review`, `slash`, `takedown`).
    pub duties: Vec<String>,
    /// What a seat holds at zero hops, by scope.
    pub holds: BTreeMap<String, Vec<String>>,
    /// What a seat may confer, by scope, and over which object.
    pub confers: BTreeMap<String, (Vec<String>, Over)>,
    /// What the holder of a seat over an object may end over that object, by scope.
    pub ends: BTreeMap<String, Vec<String>>,
    /// Scopes whose ending is final: no offer re-seats the key once such an unseat is in its past. A roster
    /// seat named here (`member`, [`AGENT`]: a room key's seat) is final over a private room only
    /// ([`SeatRow::private_room`]), by any end that stands: a counted removal of the seat, or the key's own end
    /// of its stay; an acceptance of an offer seating the key is refused as the offer is. A moderator's lone
    /// removal is never final.
    pub final_scopes: Vec<String>,
    /// The seats over a community its duty holders do not place (the roster's own: `member`).
    pub roster_seats: Vec<String>,
    /// The longest chain of conferred seats below a root.
    pub depth: usize,
    /// The count each policy row names.
    pub policy: BTreeMap<String, Policy>,
    /// The act-to-policy binding (the Constitution's `governance_policy_acts.tsv`): which policy rows each counted
    /// act may take. `None`: this law binds no act to a policy, and the binding is the caller's (the behaviour
    /// before it). `Some(rows)`: the binding is on: a counted row whose stated policy its act may not take
    /// concludes nothing, and one over an object with a kind whose act has no row concludes nothing. The seat
    /// fixture's law carries `Some`.
    pub acts: Option<Vec<ActRule>>,
    /// A community's removal floor: the policy table's `community_remove` floor cell (`2 voices`): a counted removal
    /// takes that many voices besides the member it removes (CC 4.5.13, CC 3.1.3.2), under any community protocol,
    /// and with no acts table under any policy the row states. Never read below [`COMMUNITY_FLOOR`]: 0 (no cell)
    /// reads as two. A family has no floor.
    pub removal_floor: usize,
    /// The instants of a proposal (`expires`, `asserted`) in ticks per second: what a stated end of at most 30 days
    /// ([`PROPOSAL_MAX_DAYS`]) is measured in. 0 (unsaid) reads as 1000, the wire's millisecond `asserted_at`
    /// ([`crate::tables::seat_law_text`] states it so); the reference model's instants are seconds, so its fixtures state 1.
    pub ticks_per_second: u64,
    /// The kind of an object, from its founding row's scope (`holder`: an accord; `self`: a self roster; `member`,
    /// `duty`, and every scope the map does not name: a community). A key object is a self roster. An object with no
    /// founding row has no kind and no act.
    pub kinds: BTreeMap<String, CommunityKind>,
    /// `law.lock` (CC 4.5.13). Built by hand it must be stated; left out it locks ([`LockLaw::default`]).
    pub lock: LockLaw,
    /// `law.early_close` (CC 4.5.13). Built by hand it must be stated; left out it is on ([`EarlyClose::default`]).
    pub early_close: EarlyClose,
}

/// CC 3.1.3.2 "Decline, withdrawal, expiry": a proposal's `expires_at` is "at most 30 days" after its `asserted_at`.
/// THE 30 days, stated once; [`proposal_expiry_valid`] turns it into the law's instant unit.
pub const PROPOSAL_MAX_DAYS: i64 = 30;

/// What a reading has judged of the landings of family lone admissions: whether landing `l` stands in a VIEW, kept by the
/// landing's id and the view, never by the landing alone (whether an earlier landing stands depends on the rows in view: an
/// objection concurrent with it counts again with it). A view is the ids of the concluded rows read, each with whether it
/// counts under the cut in hand: two readers whose cuts differ never share an answer. A landing is judged over its own past,
/// each landing of which is judged over its own, and so is every member list read at a head, so without it a chain of `n` lone
/// admissions is read in time exponential in `n`. A clone is the same memo (`Rc`): every build below the one that made it
/// shares it. It is not global. Pass it on where [`CutSpec::family_lone_stands`] hands it.
#[derive(Debug)]
pub struct LoneMemo<I> {
    done: Rc<RefCell<LoneJudged<I>>>,
}

/// (landing, the view's rows and whether each counts) -> whether the landing stands.
type LoneJudged<I> = BTreeMap<(I, Vec<(I, bool)>), bool>;

impl<I> Default for LoneMemo<I> {
    fn default() -> Self {
        LoneMemo { done: Rc::new(RefCell::new(BTreeMap::new())) }
    }
}

impl<I> Clone for LoneMemo<I> {
    fn clone(&self) -> Self {
        LoneMemo { done: Rc::clone(&self.done) }
    }
}

impl<I: Ord + Clone> LoneMemo<I> {
    /// What was judged of landing `l` in the view `view` (the rows read, ascending, each with whether it counts), if anything.
    pub(crate) fn get(&self, l: &I, view: &[(I, bool)]) -> Option<bool> {
        self.done.borrow().get(&(l.clone(), view.to_vec())).copied()
    }

    /// Keep that landing `l` stands, or does not, in the view `view`.
    pub(crate) fn put(&self, l: &I, view: Vec<(I, bool)>, stands: bool) {
        self.done.borrow_mut().insert((l.clone(), view), stands);
    }
}

/// The law's instants in a second: [`SeatLaw::ticks_per_second`], 0 (unsaid) read as 1000 (the wire's milliseconds).
pub(crate) fn ticks_per_second(law: &SeatLaw) -> i64 {
    if law.ticks_per_second == 0 {
        1000
    } else {
        i64::try_from(law.ticks_per_second).unwrap_or(i64::MAX)
    }
}

/// Whether proposal `pr` states a valid end (CC 3.1.3.2: "`expires_at` is REQUIRED on a proposal, after its
/// `asserted_at` and at most 30 days later"): both instants stated (a fact not given is a missing fact, never a
/// permissive one), the end after the instant, and no more than [`PROPOSAL_MAX_DAYS`] later, in the law's instant unit
/// ([`SeatLaw::ticks_per_second`]). A proposal that does not is not one anyone can accept: nothing rests on it
/// ([`Refusal::ProposalExpiryInvalid`], [`ProposalState::Invalid`]). The Python twin is `seat.proposal_expiry_reason`.
pub fn proposal_expiry_valid<R: SeatRow>(law: &SeatLaw, pr: &R) -> bool {
    let (Some(e), Some(a)) = (pr.expires(), pr.asserted()) else { return false };
    let ticks = ticks_per_second(law);
    let max = PROPOSAL_MAX_DAYS.saturating_mul(86_400).saturating_mul(ticks);
    e > a && e.checked_sub(a).is_some_and(|d| d <= max)
}

impl SeatLaw {
    fn is_duty(&self, scope: &str, declared: &[&str]) -> bool {
        let head = scope.split(':').next().unwrap_or(scope);
        scope == "duty" || self.duties.iter().any(|d| d == head) || declared.contains(&head)
    }
    fn policy_of(&self, p: Option<&str>) -> Option<Policy> {
        p.and_then(|p| self.policy.get(p).copied())
    }
}

macro_rules! words {
    ($(#[$m:meta])* $name:ident { $($(#[$vm:meta])* $v:ident = $w:literal),* $(,)? }) => {
        $(#[$m])*
        #[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
        #[non_exhaustive]
        pub enum $name { $($(#[$vm])* $v),* }
        impl $name {
            /// The word the acts table writes.
            pub fn word(self) -> &'static str {
                match self { $($name::$v => $w),* }
            }
            /// The value the acts table's word names.
            pub fn from_word(w: &str) -> Option<Self> {
                match w { $($w => Some($name::$v),)* _ => None }
            }
        }
    };
}

words! {
    /// A counted act of the acts table (`act`).
    Act {
        /// A widening of a roster seat.
        Admit = "admit",
        /// A removal of a roster seat.
        Remove = "remove",
        /// The duty holders' conferral of a duty (CC 4.5.4 (iv)).
        DutyConfer = "duty_confer",
        /// The other duty holders' withdrawal of a duty (CC 4.5.4 (iv)).
        DutyWithdraw = "duty_withdraw",
        /// The duty holders' conferral of a detector seat (CC 4.5.7).
        SeatConfer = "seat_confer",
        /// The duty holders' withdrawal of a detector seat (CC 4.5.7).
        SeatWithdraw = "seat_withdraw",
        /// The members' recall of a duty holder (CC 4.5.13).
        Recall = "recall",
        /// The members' lift of a moderator's act: the seat re-seated (CC 4.5.13).
        Lift = "lift",
        /// The members' fallback on a moderation action (a window).
        ModerationFallback = "moderation_fallback",
        /// The election's seating (CC 4.5.13).
        ElectionSeating = "election_seating",
        /// A poll.
        Poll = "poll",
        /// A change of the community's record.
        RecordChange = "record_change",
        /// The accord's confirmation of a halt (a window).
        HaltConfirm = "halt_confirm",
        /// The accord's resumption.
        Resume = "resume",
        /// An act of the accord's standing majority.
        StandingAct = "standing_act",
        /// A body's finding.
        Finding = "finding",
        /// A custodian's replacement.
        Replace = "replace",
        /// A change of content of a class the table names (`content`, `irreversible`): its default policy.
        Change = "change",
        /// The group's dissolution: a terminal version of its record carrying `dissolved_at`.
        Dissolve = "dissolve",
        /// A `membership:keeps` row: further content tips for one end of a member's seat (CC 3.1.3.2). It seats and removes nobody, so
        /// [`act_of`] never gives it; [`keeps_counts`] answers whether it counts.
        Keeps = "keeps",
        /// A community's acceptance of an authority: its onward trust edge, counted over its authority set
        /// ([`crate::trust_rows`]).
        Accept = "accept",
        /// A steward purge: one `takedown_notice` cosigned under the trust root's protocol, counted over the holders
        /// of the bundle in force (CC 2.4.1.1, CC 3.3.2).
        Purge = "purge",
        /// An affiliation's quarantine of a member (CC 4.4.3.12). No row is this act yet.
        Quarantine = "quarantine",
        /// An affiliation's slashing verdict on a member (CC 4.4.3.12). No row is this act yet.
        Slash = "slash",
        /// An affiliation's takedown against a member (CC 4.4.3.12). No row is this act yet.
        Takedown = "takedown",
    }
}

words! {
    /// The scope class of a counted act (the acts table's `scope`).
    ScopeClass {
        /// A member's seat.
        Member = "member",
        /// An AI agent's seat.
        Agent = "agent",
        /// A founder's seat over an infrastructure community.
        Founder = "founder",
        /// A node's seat over an infrastructure community (no voice, in no base).
        Node = "node",
        /// A duty seat.
        Duty = "duty",
        /// A detector seat (`detect:{list id}`, CC 4.5.7): no declared duty.
        Detect = "detect",
        /// The seat of `moderate`, by election.
        Moderate = "moderate",
        /// A key of a self roster.
        Key = "key",
        /// The seat a moderator's act took: the lift re-seats it.
        Act = "act",
        /// Content.
        Content = "content",
        /// The community's record.
        Record = "record",
        /// A halt.
        Halt = "halt",
        /// An irreversible change of content.
        Irreversible = "irreversible",
        /// A custodian.
        Custodian = "custodian",
        /// Any scope.
        Any = "any",
        /// A trust edge: a community's onward acceptance of an authority ([`crate::trust_rows`]).
        TrustEdge = "trust_edge",
        /// A license seat: the issuer's standing over an authority ([`crate::trust_rows`]); over a community its duty
        /// holders confer and withdraw it, and its holder is no duty holder.
        License = "license",
        /// The selection a steward purge takes down (CC 2.4.1.1, CC 3.3.2).
        Selection = "selection",
    }
}

words! {
    /// The kind of an object (the acts table's `community_kind`).
    CommunityKind {
        /// A community.
        Community = "community",
        /// An infrastructure community (its record's `cohort_subkind`): founders and nodes' seats.
        Infrastructure = "infrastructure",
        /// A family (CC 3.3.4, 3.1.3.2, 4.5.12.5): its founding record's group kind ([`SeatRow::group_kind`]).
        /// Keyless; no duty seats; its protocol any of the set, `founder_only` and `quorum:1/{n}` included.
        Family = "family",
        /// A self roster.
        SelfRoster = "self",
        /// The accord.
        Accord = "accord",
        /// An affiliation.
        Affiliation = "affiliation",
        /// A body.
        Body = "body",
        /// A custody.
        Custody = "custody",
        /// A voice's roster of room keys (CC 3.1.3.2): a founding row of scope `key`; its keys come and go by the self
        /// roster's door.
        Voice = "voice",
    }
}

words! {
    /// Whether the counted row states its policy (`row`, one of those listed) or the act fixes it (`fixed`).
    Choice {
        /// The act takes its one row: the counted row states it or none, and a row stating another policy
        /// concludes nothing.
        Fixed = "fixed",
        /// The counted row states one of the rows listed.
        Row = "row",
    }
}

/// One row of the acts table: an act over a scope class and a kind of object, the policy rows it may take, and
/// whether the counted row chooses.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ActRule {
    /// The act.
    pub act: Act,
    /// Its scope class.
    pub scope: ScopeClass,
    /// The kind of object.
    pub kind: CommunityKind,
    /// The policy rows it may take.
    pub policies: Vec<String>,
    /// Whether the row states one of them, or the act fixes its one (stated or not; another stated is refused).
    pub choice: Choice,
}

/// The kind of `obj`: a self roster for a key object; otherwise, for a founding row, its scope read through
/// [`SeatLaw::kinds`], a community where the map names none (the binding reaches every room, whatever scope founds
/// it); `None` where no founding row of it is held.
pub fn kind_of<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    obj: &ObjOf<R>,
) -> Option<CommunityKind> {
    let id = match obj {
        Obj::Key(_) => return Some(CommunityKind::SelfRoster),
        Obj::Row(i) => i,
    };
    let g = get(id)?;
    if g.seat_kind() != SeatKind::Offer || !founding(g) {
        return None;
    }
    // the group kind of the founding record: `family` or `community`; a community's cohort_subkind then splits off an
    // infrastructure community
    if g.group_kind().is_some_and(|k| k.as_ref() == "family") {
        return Some(CommunityKind::Family);
    }
    let kind = g.scope().and_then(|sc| law.kinds.get(sc.as_ref()).copied()).unwrap_or(CommunityKind::Community);
    // a community's record says whether it is an infrastructure community: `cohort_subkind`
    if kind == CommunityKind::Community && g.cohort_subkind().is_some_and(|c| c.as_ref() == "infrastructure") {
        return Some(CommunityKind::Infrastructure);
    }
    // an affiliation (CC 3.4.7, CC 4.4.3.12: a licensing authority) is a community record whose `declared_cohort` is
    // `affiliations`
    if kind == CommunityKind::Community && g.declared_cohort().is_some_and(|c| c.as_ref() == "affiliations") {
        return Some(CommunityKind::Affiliation);
    }
    Some(kind)
}
/// The row `r` cites ([`the_cite`]) where `pick` takes it, among the rows `get` holds.
fn cited<'r, R: SeatRow + 'r>(
    r: &R,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    pick: &dyn Fn(&R) -> bool,
) -> Option<&'r R> {
    the_cite(r).and_then(get).filter(|q| pick(q))
}

/// The one row `r` cites, or `None`: a reconsideration names ITS notice and a lift THE act, so a row whose cites are
/// not exactly one names nothing (r98). The one accessor: the rule that validates the row and every reader of what it
/// acts on ([`act_in_force`]) read the same id.
fn the_cite<R: SeatRow>(r: &R) -> Option<&R::Id> {
    match r.cites() {
        [one] => Some(one),
        _ => None,
    }
}

/// The wire words of the immediate-removal legal bases of a takedown notice (CC 4.5.3, CC 3.3.2 `LegalBasis`, by the wire
/// string, never the PascalCase name): the bytes are destroyed on receipt and no counter-notice runs. "A removal on an
/// immediate-removal basis is not objectable" (CC 4.5.13 "What no lift reaches"): the members' lift never reaches one.
pub const IMMEDIATE_BASES: [&str; 5] =
    ["tvec_terrorist", "ncmec_csam", "gifct_cip", "perceptual_hash_csam", "court_order"];
/// The wire words of the legal bases that withhold first, with a window (CC 4.5.3): the only takedown notices the members'
/// lift reaches. The closed list: a word outside both sets is read as not liftable, never as liftable.
pub const WITHHOLD_BASES: [&str; 4] = ["dmca512", "dsa_article16", "community_standards", "osa_illegal_content"];

/// What the legal basis of a takedown notice requires of a holder (CC 4.5.3, "Withhold windows and reversal"), the table as data. `None`: the bytes are
/// destroyed on receipt of the notice (an immediate-removal basis: "a reachable holder MUST destroy the bytes on receipt of the notice"). `Some(secs)`:
/// the holder stops serving the bytes and keeps them withheld for the window, then deletes them: "The windows are `Dmca512` 10 days, `DsaArticle16` 14 days,
/// `OsaIllegalContent` 14 days and `CommunityStandards` 30 days", "counted on each holder from the instant it executes the tombstone". The Python twin is
/// `seat.BASES`; [`IMMEDIATE_BASES`] and [`WITHHOLD_BASES`] are its two halves (a test holds them to it).
pub const BASES: [(&str, Option<i64>); 9] = [
    ("tvec_terrorist", None),
    ("ncmec_csam", None),
    ("gifct_cip", None),
    ("perceptual_hash_csam", None),
    ("court_order", None),
    ("dmca512", Some(864_000)),
    ("dsa_article16", Some(1_209_600)),
    ("community_standards", Some(2_592_000)),
    ("osa_illegal_content", Some(1_209_600)),
];

/// What a holder does with the bytes a takedown notice names, by the notice's basis ([`BASES`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Requires {
    /// Destroy the bytes on receipt of the notice (an immediate-removal basis).
    DestroyOnReceipt,
    /// Stop serving the bytes, keep them withheld for `secs` on the holder's own clock from the instant it executes the tombstone, then delete them.
    WithholdThenDelete {
        /// The window, in seconds.
        secs: i64,
    },
    /// A basis outside the closed set (or none): the kernel cannot say. A host keeps the bytes withheld and destroys nothing.
    Unknown,
}

/// What the basis `basis` (a wire word) requires ([`BASES`]). The Python twin is `seat.basis_requires`.
pub fn basis_requires(basis: Option<&str>) -> Requires {
    match basis.and_then(|b| BASES.iter().find(|(w, _)| *w == b)) {
        Some((_, None)) => Requires::DestroyOnReceipt,
        Some((_, Some(secs))) => Requires::WithholdThenDelete { secs: *secs },
        None => Requires::Unknown,
    }
}

/// Whether the members' lift reaches lone act `r` by its basis (CC 4.5.13 "What no lift reaches"): a takedown notice only
/// on a basis of [`WITHHOLD_BASES`] (its [`SeatRow::family_param`]); an immediate-removal basis, a word of neither set and
/// no basis at all are not liftable. Every other lone act has no basis and is not asked. A lift of one that is not
/// liftable concludes nothing ([`lift_voices`]). The Python twin is `seat.liftable_basis`.
pub fn liftable_basis<R: SeatRow>(r: &R) -> bool {
    r.seat_kind() != SeatKind::TakedownNotice || r.family_param().is_some_and(|b| WITHHOLD_BASES.contains(&b.as_ref()))
}

// a row the members may lift: a duty holder's lone act, or a content flag (a withhold where its signer holds `moderate`)
fn liftable<R: SeatRow>(q: &R) -> bool {
    lone_act_duty(q.seat_kind()).is_some() || q.content_flag()
}

/// The act a lift cites: a duty holder's lone act, or a lone removal (an unseat).
fn lifted<'r, R: SeatRow + 'r>(r: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<&'r R> {
    cited(r, get, &|q: &R| liftable(q) || q.seat_kind() == SeatKind::Unseat)
}

/// The act a counted row is, decided from its kind, its scope and its object, never from the policy it states:
/// (act, scope class, kind) as the acts table writes them, or `None` (not a counted act, or an object with no
/// kind). `get` looks a row up among those the caller holds (the row's past).
///
/// - Over a community: an offer whose `content()` names an unseat of the same seat (object, scope, keys) is the
///   lift, of that seat's scope class (the table binds the agent's); an offer or unseat of a roster seat
///   ([`SeatLaw::roster_seats`]) is an admission or a removal of that seat; one of a detector seat
///   (`detect:*`) is the holders' conferral or withdrawal of that seat; an offer of a duty under the ranked count
///   ([`Policy::Ranked`]) of `moderate` is the election's seating, THE ONE ACT READ FROM THE STATED POLICY in this
///   tag (the election is not answered safely by it: a caller must not rely on a ranked seating); another offer of
///   a duty is the duty holders' conferral; an unseat of a duty is the recall, whatever `counted()` it states: CC
///   4.5.13, "A counted withdrawal of a seat ends it where its voices meet either count, the members' recall or the
///   duty holders' own, and it states neither", so the row is read by the union of the two counts (`union_row`).
///   Any other scope, or none, is no act.
/// - Over a family: an offer or unseat of a member or founder seat is an admission or a removal of a member; one of
///   scope `agent` is an admission or a removal of an agent's key (CC 4.5.13), and an offer of it that cites an unseat
///   of the same key, scope and object is the lift (the table binds the agent's); a change of the record and its
///   dissolution.
/// - Over an accord: any counted row is a standing act.
/// - Over a self roster: an offer or unseat of a key, or of the roster's own seat, admits or removes a key.
///
/// A moderator's lone removal is a removal by its shape; whether it is counted at all is the seat rule's.
pub fn act_of<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    r: &R,
) -> Option<(Act, ScopeClass, CommunityKind)> {
    // the halt's confirmation (the ruling of 2026-11-28): a cosigned accord:lifecycle:confirmed row naming a halt of
    // the accord it is over is halt_confirm
    if r.seat_kind() == SeatKind::HaltConfirmed {
        let obj = r.obj()?;
        let kind = kind_of(law, get, &obj)?;
        return (kind == CommunityKind::Accord && confirmed_halt(r, get).is_some()).then_some((
            Act::HaltConfirm,
            ScopeClass::Halt,
            kind,
        ));
    }
    let offer = match r.seat_kind() {
        SeatKind::Offer => true,
        SeatKind::Unseat => false,
        _ => return None,
    };
    if r.conf() != Some(Conf::Group) {
        return None;
    }
    let obj = r.obj()?;
    let kind = kind_of(law, get, &obj)?;
    let sc = r.scope().map(|s| s.as_ref());
    match kind {
        CommunityKind::Community => {
            if offer {
                // the lift of a duty holder's lone act (quarantine, slash, takedown): an offer of scope `act` naming it
                if offer
                    && sc == Some("act")
                    && lifted(r, get).is_some_and(|c| liftable(c) && c.obj().as_ref() == Some(&obj))
                {
                    return Some((Act::Lift, ScopeClass::Act, kind));
                }
                let lift = lifted(r, get).is_some_and(|c| {
                    c.seat_kind() == SeatKind::Unseat
                        && c.obj().as_ref() == Some(&obj)
                        && c.scope().map(|s| s.as_ref()) == sc
                        && c.to() == r.to()
                });
                if lift {
                    // the seat re-seated: the table binds the agent's
                    return Some((Act::Lift, ScopeClass::from_word(sc?)?, kind));
                }
            }
            let sc = sc?;
            if law.roster_seats.iter().any(|x| x == sc) {
                let class = ScopeClass::from_word(sc)?;
                return Some((if offer { Act::Admit } else { Act::Remove }, class, kind));
            }
            // a change of the community's record (its consensus_protocol, say): the act record_change; one carrying
            // `dissolved_at`, the act dissolve
            if offer && sc == "record" {
                let act = if r.dissolves() { Act::Dissolve } else { Act::RecordChange };
                return Some((act, ScopeClass::Record, kind));
            }
            // a license seat (the issuer's standing over the community, [`crate::trust_rows`]): conferred and
            // withdrawn by the duty holders' count; its holder is no duty holder
            if sc == "license" {
                return Some((if offer { Act::SeatConfer } else { Act::SeatWithdraw }, ScopeClass::License, kind));
            }
            // a detector seat (CC 4.5.7: `detect:{list id}`, conferred and "withdrawn by the count of (iv)")
            if sc == "detect" || sc.starts_with("detect:") {
                return Some((if offer { Act::SeatConfer } else { Act::SeatWithdraw }, ScopeClass::Detect, kind));
            }
            let declared: Vec<&str> = match &obj {
                Obj::Row(i) => get(i).map_or(Vec::new(), record_duties),
                Obj::Key(_) => Vec::new(),
            };
            if !law.is_duty(sc, &declared) {
                return None;
            }
            if offer {
                // THE ONE ACT READ FROM THE STATED POLICY: the election is not answered safely by this tag, and a
                // caller must not rely on a ranked seating. The election seats `moderate` alone (CC 4.5.13): a ranked
                // offer of another duty is that duty's conferral
                if sc == "moderate" && law.policy_of(r.policy().map(|x| x.as_ref())) == Some(Policy::Ranked) {
                    return Some((Act::ElectionSeating, ScopeClass::Moderate, kind));
                }
                return Some((Act::DutyConfer, ScopeClass::Duty, kind));
            }
            // CC 4.5.13: "A counted withdrawal of a seat ends it where its voices meet either count, the members'
            // recall or the duty holders' own, and it states neither": the `counted` the row states is ignored, and
            // the row is the recall act, read by the union of the two counts (`union_row`, `policy_in_force`)
            Some((Act::Recall, ScopeClass::Duty, kind))
        }
        CommunityKind::Infrastructure => {
            // the founders' own roster, a node's seat (placed and removed by the founders' count), and a change of
            // the record (under the founders' protocol)
            let class = match sc? {
                "record" if offer => return Some((Act::RecordChange, ScopeClass::Record, kind)),
                "founder" => ScopeClass::Founder,
                "node" => ScopeClass::Node,
                _ => return None,
            };
            Some((if offer { Act::Admit } else { Act::Remove }, class, kind))
        }
        CommunityKind::Family => {
            // a family's acts (the table's family rows): an admission and a removal of a member, a promotion to and a
            // demotion from the founder role (counted as an admission and as a removal: F1), a change of the record
            // and its dissolution, and an AI agent's seat (CC 4.5.13, R1): admitted and removed under the family's
            // protocol (the table's `cosigned_act` rows of scope `agent`, kind `family`), a removal lifted by the
            // members' check by a re-seating that cites an unseat of the same key (the table's `moderation_overturn`
            // row of scope `agent`, kind `family`). No duty seat and no moderator (F4): a member's seat removes an
            // agent's key alone there ([`removing_standing`])
            match sc? {
                "record" if offer => {
                    Some((if r.dissolves() { Act::Dissolve } else { Act::RecordChange }, ScopeClass::Record, kind))
                }
                "agent" => {
                    let lift = offer
                        && lifted(r, get).is_some_and(|c| {
                            c.seat_kind() == SeatKind::Unseat
                                && c.obj().as_ref() == Some(&obj)
                                && c.scope().map(|s| s.as_ref()) == sc
                                && c.to() == r.to()
                        });
                    let act = if lift {
                        Act::Lift
                    } else if offer {
                        Act::Admit
                    } else {
                        Act::Remove
                    };
                    Some((act, ScopeClass::Agent, kind))
                }
                "member" | "founder" => Some((if offer { Act::Admit } else { Act::Remove }, ScopeClass::Member, kind)),
                _ => None,
            }
        }
        // a counted row over the selection is the steward purge; any other is a standing act
        CommunityKind::Accord if sc == Some("selection") => Some((Act::Purge, ScopeClass::Selection, kind)),
        CommunityKind::Accord => Some((Act::StandingAct, ScopeClass::Any, kind)),
        CommunityKind::Affiliation => {
            // an affiliation's acts (the table's affiliation rows, CC 4.4.3.12): an appointment of a member (the
            // appointee's acceptance is the second consent), a removal of one ([`affiliation_removal`]), a promotion
            // to and a demotion from the officer role (an appointment and a removal, as a family's founder role), a
            // change of the record (its charter, [`crate::charter`]) and its dissolution. No duty seat
            match sc? {
                "record" if offer => {
                    Some((if r.dissolves() { Act::Dissolve } else { Act::RecordChange }, ScopeClass::Record, kind))
                }
                "member" | OFFICER => Some((if offer { Act::Admit } else { Act::Remove }, ScopeClass::Member, kind)),
                "license" => Some((if offer { Act::SeatConfer } else { Act::SeatWithdraw }, ScopeClass::License, kind)),
                _ => None,
            }
        }
        // a self roster's keys, and a voice's room keys (CC 3.1.3.2: the self roster's door)
        CommunityKind::SelfRoster | CommunityKind::Voice => {
            let sc = sc?;
            let own = match &obj {
                Obj::Row(i) => get(i).and_then(|g| g.scope()).map(|s| s.as_ref() == sc),
                Obj::Key(_) => None,
            };
            if sc == "key" || own == Some(true) {
                Some((if offer { Act::Admit } else { Act::Remove }, ScopeClass::Key, kind))
            } else {
                None
            }
        }
        _ => None,
    }
}

/// A change of community `obj`'s record that states its `consensus_protocol`: a counted offer of scope `record`
/// over `obj` (the act `record_change`), carrying the new protocol.
fn is_amendment<R: SeatRow>(q: &R, obj: &ObjOf<R>) -> bool {
    q.seat_kind() == SeatKind::Offer
        && q.conf() == Some(Conf::Group)
        && q.obj().as_ref() == Some(obj)
        && q.scope().is_some_and(|s| s.as_ref() == "record")
        && q.consensus_protocol().is_some()
}

/// The ids row `from` names, and those they name, through the rows of `by` alone: an id named and not held is in
/// the answer and is followed no further (a row not concluded carries nothing).
fn concluded_anc<'a, R: SeatRow>(by: &BTreeMap<&'a R::Id, &'a R>, from: &'a R) -> BTreeSet<&'a R::Id> {
    let mut out: BTreeSet<&'a R::Id> = BTreeSet::new();
    let mut stack: Vec<&'a R::Id> = from.names().iter().collect();
    while let Some(i) = stack.pop() {
        if out.insert(i) {
            if let Some(&q) = by.get(i) {
                stack.extend(q.names().iter());
            }
        }
    }
    out
}

/// The record row whose `consensus_protocol` is in force in a row's past `p`: the newest change of the record there
/// (a counted change of the object: a row with it in its past has it in force), or the founding record. The order
/// among the changes is read over the concluded rows of `p` alone (a row not concluded carries nothing: a change
/// naming only such a row is concurrent with what that row names). `None` where `obj` has no founding row, or where
/// the newest changes disagree (two concurrent changes stating different protocols, or the same with different
/// numbers: none is in force). A seat outlasts a change of protocol: no seat is judged again under the new one (CC
/// 4.5.4). The one read of a room's protocol: the binding's refusal, the count and the room-key rules call it.
pub fn protocol_record<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Option<&'a R> {
    let Obj::Row(i) = obj else { return None };
    let g = p.get(i)?;
    if g.seat_kind() != SeatKind::Offer || !founding(g) {
        return None;
    }
    let am: Vec<&'a R> = p.rows().filter(|q| is_amendment(*q, obj) && in_force_change(p, law, spec, q)).collect();
    if am.is_empty() {
        return Some(g);
    }
    let by: BTreeMap<&'a R::Id, &'a R> = p.rows().map(|q| (q.id(), q)).collect();
    let anc: Vec<BTreeSet<&'a R::Id>> = am.iter().map(|&q| concluded_anc(&by, q)).collect();
    let newest: Vec<&'a R> = am.iter().copied().filter(|q| !anc.iter().any(|a| a.contains(q.id()))).collect();
    let first = newest.iter().copied().min_by(|a, b| a.id().cmp(b.id()))?;
    let stated = |q: &'a R| {
        let w: BTreeSet<(&'a R::Key, u64)> = q.weights().iter().map(|(k, n)| (k, *n)).collect();
        (q.consensus_protocol().map(|x| x.as_ref()), q.need(), w)
    };
    let one = stated(first);
    newest.iter().all(|q| stated(q) == one).then_some(first)
}

/// The room's declared protocol in force in a row's past `p`: [`protocol_record`]'s `consensus_protocol` (`None`
/// where it states none, or where no record is in force).
pub fn protocol_of<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Option<&'a R::Word> {
    protocol_record(p, law, spec, obj).and_then(|g| g.consensus_protocol())
}

/// The regime a record version `rec` puts a tip under (CC 2.7.8 "compared by equality"; the reference is `seat.regime_fields`): its
/// protocol, its entrenched flag (absent reads false), its `policy` (absent equals only absent) and its `membership` (absent reads
/// public; a change that states none has the `founding` record's). A member the host does not read is held as that version's own, equal
/// to nothing but itself, so two different versions that leave it unread wait; two tips under one version hold the same value.
fn record_regime<'a, R: SeatRow>(
    rec: Option<&'a R>,
    founding: Option<&'a R>,
) -> (Option<&'a R::Word>, Held<bool, &'a R::Id>, Held<&'a R::Word, &'a R::Id>, Held<bool, &'a R::Id>) {
    let Some(rec) = rec else { return (None, Held::Absent, Held::Absent, Held::Absent) };
    let flag = |r: &'a R, f: Fact<bool>| match f {
        Fact::Unread => Held::Unread(r.id()),
        Fact::Unstated => Held::Val(false),
        Fact::Stated(b) => Held::Val(b),
    };
    let entrenched = flag(rec, rec.regime_entrenched());
    let policy = match rec.regime_policy() {
        Fact::Unread => Held::Unread(rec.id()),
        Fact::Unstated => Held::Absent,
        Fact::Stated(w) => Held::Val(w),
    };
    let membership = match (rec.regime_membership(), founding) {
        (Fact::Unstated, Some(f)) if f.id() != rec.id() => flag(f, f.regime_membership()),
        (m, _) => flag(rec, m),
    };
    (rec.consensus_protocol(), entrenched, policy, membership)
}

/// The founders an infrastructure community's founding row seats: its distinct signers that are among its `to()` (a
/// signer it does not name is seated in nothing, and no founder). The founding record's word is checked against their
/// number; every later count reads the founder seats at its own heads (P1, Q5).
pub fn founders_of<'r, R: SeatRow + 'r>(get: &dyn Fn(&R::Id) -> Option<&'r R>, obj: &ObjOf<R>) -> usize {
    let Obj::Row(i) = obj else { return 0 };
    // a founding row seats the keys that signed it: a signer it does not name is seated in nothing, and no founder
    get(i).map_or(0, |g| {
        core::iter::once(g.signer()).chain(g.cosigners()).filter(|k| g.to().contains(*k)).collect::<BTreeSet<_>>().len()
    })
}

/// The body a counted row counts (the act's own, never the row's `counted()`), the one reading of it: an infrastructure
/// community's founders (`founder`); a family under `founder_only`, its active founders (`founder`); an affiliation's
/// officers ([`OFFICER`], CC 4.4.3.12); an accord's holders (`holder`); a self roster's own seat or a voice's (its
/// founding row's scope, `key` for a key object); the duty holders (`duty`) for the duty holders' acts (a duty's
/// conferral and withdrawal, a detector seat's); the members (`member`) for every other act of a community (an
/// admission, a removal, the recall, the lift, the election, a change of the record). `None` where the row has no
/// object or its object has no kind. The act is read where the law binds acts ([`SeatLaw::acts`]); with none, a row
/// is no duty act. The two places that compared a row's `counted()` to a body (the act table's, the protocol's) both
/// call it.
pub fn counted_body<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    r: &R,
) -> Option<&'a str> {
    let get = |i: &R::Id| p.get(i);
    let get: &dyn Fn(&R::Id) -> Option<&'a R> = &get;
    let obj = r.obj()?;
    let kind = kind_of(law, get, &obj)?;
    let act = law.acts.as_ref().and_then(|_| act_of(law, get, r)).map(|(a, _, _)| a);
    Some(body_of(p, law, spec, act, kind, &obj))
}

fn body_of<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    act: Option<Act>,
    kind: CommunityKind,
    obj: &ObjOf<R>,
) -> &'a str {
    match kind {
        // an affiliation's body for every counted act is its officers (CC 4.4.3.12)
        CommunityKind::Affiliation => OFFICER,
        CommunityKind::Infrastructure => "founder",
        CommunityKind::Accord => "holder",
        // a family under `founder_only` counts its active founders; under any other protocol its members
        CommunityKind::Family => {
            let founder_only = protocol_of(p, law, spec, obj)
                .and_then(|w| RoomProtocol::parse(w.as_ref()))
                .is_some_and(|w| w == RoomProtocol::FounderOnly);
            if founder_only {
                "founder"
            } else {
                "member"
            }
        }
        CommunityKind::SelfRoster | CommunityKind::Voice => match obj {
            Obj::Row(i) => {
                let key: &'a str = "key";
                p.get(i).and_then(|g| g.scope()).map_or(key, |s| s.as_ref())
            }
            Obj::Key(_) => "key",
        },
        _ if matches!(act, Some(Act::DutyConfer | Act::DutyWithdraw | Act::SeatConfer | Act::SeatWithdraw)) => "duty",
        _ => "member",
    }
}

/// The protocol a community's record may declare (CC 3.3.4, closed by CC 4.5.13 and the Constitution's Q1 and Q3): a
/// word of the set under which no one voice admits or removes, and not `founder_only` (a family's, not a
/// community's). `None` for any other: `quorum:1/{n}`, `founder_only`, a `weighted:{rubric}` record one of whose
/// `weights` reaches its threshold `need` (the text's `federation_community_consensus_protocol_violation`).
pub fn community_protocol<K: PartialEq>(w: &str, need: Option<usize>, weights: &[(K, u64)]) -> Option<RoomProtocol> {
    let p = RoomProtocol::parse(w)?;
    match p {
        RoomProtocol::FounderOnly | RoomProtocol::Quorum(1, _) => None,
        // a record weighing one key twice states no weights (refused at the change, as at use)
        RoomProtocol::Weighted
            if weights.iter().enumerate().any(|(i, (k, _))| weights[..i].iter().any(|(j, _)| j == k)) =>
        {
            None
        }
        RoomProtocol::Weighted if need.is_some_and(|t| weights.iter().any(|(_, x)| *x as u128 >= t as u128)) => None,
        _ => Some(p),
    }
}

/// What a counted row is counted under ([`policy_in_force`]).
struct InForce<'a, R: SeatRow> {
    /// The policy.
    pol: Option<Policy>,
    /// The threshold a declared or weighted count reads: the record's under the room's protocol (a quorum's `m`, a
    /// weighted count's threshold), the row's own otherwise.
    need: Option<usize>,
    /// The row whose weights a weighted count reads: the record under the room's protocol, `None` for the row's own.
    weights: Option<&'a R>,
    /// An infrastructure community's (M, N) (CC 3.2): the count is live while the founder seats at the row's heads
    /// number at least M + 1, and N caps them (read by the count, which counts them).
    infra: Option<(usize, usize)>,
    /// The community floor of voices, where this policy governs alone in place of a protocol that states no rule.
    floor: usize,
    /// A family under `founder_only`: a removal (a demotion too) takes an active founder other than the one it
    /// names, so the keys it names are no voice of it.
    exclude_target: bool,
    /// A family's removal: one naming only its own signer, on that signature alone, concludes nothing (F3: the
    /// resignation is the leaving).
    no_self_removal: bool,
    /// A removal under the room's protocol (`community_remove`: "the member being removed is not counted"): the key
    /// it removes is neither counted over nor a voice.
    base_excludes_target: bool,
    /// The body this part of a union row counts over (`duty`: the duty holders' withdrawal, CC 4.5.4; `member`: the
    /// members' recall, CC 4.5.13), in place of the `counted` the row states; `None` for every other row. A row
    /// whose parts carry a body is met where ANY part is, not all ([`union_row`]).
    body: Option<&'static str>,
}

impl<'a, R: SeatRow> InForce<'a, R> {
    fn plain(pol: Option<Policy>, need: Option<usize>) -> Self {
        InForce {
            pol,
            need,
            weights: None,
            infra: None,
            floor: 0,
            exclude_target: false,
            no_self_removal: false,
            base_excludes_target: false,
            body: None,
        }
    }
}

/// CC 4.5.13: "A counted withdrawal of a seat ends it where its voices meet either count, the members' recall or the
/// duty holders' own, and it states neither." Whether `r` is such a row: a counted unseat of a duty seat over a
/// community (the act [`Act::Recall`] over [`ScopeClass::Duty`]), whatever `counted` or duty policy it states. It is
/// read by the union of the two counts, each over the row's own head, and sits on BOTH lines ([`line_bodies`]).
pub(crate) fn union_row<'r, R: SeatRow + 'r>(law: &SeatLaw, get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &R) -> bool {
    r.seat_kind() == SeatKind::Unseat
        && matches!(act_of(law, get, r), Some((Act::Recall, ScopeClass::Duty, CommunityKind::Community)))
}

/// Union row `p.row()`'s count at ONE door (`duty`: the duty holders' withdrawal, CC 4.5.4; `member`: the members'
/// recall, CC 4.5.13) over its own past and head, with the keys `void` taken out of its voices. The per-door
/// survival rule 4 reads: a row stands at a fork where some door's count is met by that door's own voices.
fn door_met<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    door: &str,
    void: &BTreeSet<R::Key>,
    heads: Option<&[R::Id]>,
) -> bool {
    let Ok(fs) = policy_in_force(law, spec, p, p.row()) else { return false };
    // the heads the count is read at: the row's own, or those given (a rescue's, without the void changes)
    let local = MembersAt::<R>::default();
    if let Some(h) = heads {
        *local.recount_heads.borrow_mut() = Some(h.to_vec());
    }
    let cache = heads.map(|_| &local);
    fs.iter().filter(|f| f.body == Some(door)).any(|f| count_under(p, law, spec, cache, f, void, HeldTo::Own))
}

/// The bodies (`counted` values) a row sits on for the readers of its line (rule 4, head work, the tips): its own
/// `counted` (default `member`), and for a [`union_row`] BOTH the duty holders' and the members' ("the row is on both
/// lines"), the duty holders' first. Whether a voice's standing on one door's line carries a count is judged per
/// door where rule 4 reads it (`door_met`).
pub(crate) fn line_bodies<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    r: &'r R,
) -> Vec<&'r str> {
    if union_row(law, get, r) {
        alloc::vec!["duty", "member"]
    } else {
        alloc::vec![r.counted().map_or("member", |c| c.as_ref())]
    }
}

/// The text's floor of a community's counted removal (CC 4.5.13: "In a community the floor is never fewer than two
/// voices"; CC 3.1.3.2: "A removal has no such second voice, so one signature never removes").
pub const COMMUNITY_FLOOR: usize = 2;

/// The voices a community's counted removal takes besides the keys it removes: the law's cell
/// ([`SeatLaw::removal_floor`]), never fewer than [`COMMUNITY_FLOOR`], so a law with no cell (a hand-built one, or
/// [`crate::tables::seat_law_text`] alone) still never removes on one signature. A family has no such floor (its
/// protocols include `founder_only`; ruled 2026-11-30): what binds a family under every protocol is that an
/// admission is two consents.
fn community_floor(law: &SeatLaw) -> usize {
    law.removal_floor.max(COMMUNITY_FLOOR)
}

/// The word a `row`-choice act's row takes from its shape, whatever listed word it states, or `None` (it states its
/// word). The rulings of 2026-11-30 (CC 3.1.3.2 "The rule", CC 4.5.13): the policy word of a community admission is
/// resolved from the row's shape; no store states a word, and a stated one is no input. A counted widening (an
/// admission of a `member` or `agent` seat over a community: no author, its statements over one payload, no window
/// landing, not a merge) is counted "under its declared consensus_protocol and under no other fraction ... The count
/// that enacts it is the protocol's": the word is `cosigned_act` where the acts row lists it. A widening landed through
/// a window is `community_invite`'s path; no counted row is a landing, so a row with [`SeatRow::landing`] takes no word
/// here. Every other `row` choice (an affiliation's two paths) still states its word.
fn shape_word<R: SeatRow>(
    act: Act,
    sc: ScopeClass,
    kind: CommunityKind,
    r: &R,
    pols: &[String],
) -> Option<&'static str> {
    // a family's counted admission of a member reads as a community's does (the ruling of 2026-12-25): it states no word and
    // is `cosigned_act`; the word `family_lone_admit` is the window's, never a counted row's ([`policy_in_force`])
    let widening = act == Act::Admit
        && matches!(sc, ScopeClass::Member | ScopeClass::Agent)
        && matches!(kind, CommunityKind::Community | CommunityKind::Family)
        && !r.merge()
        && r.landing().is_none();
    (widening && pols.iter().any(|p| p == "cosigned_act")).then_some("cosigned_act")
}

/// The policy a counted row is counted under: one [`InForce`], or several for policies the table joins by `&` (every
/// one must be met), or `Err(())`: the row concludes nothing. With the binding on ([`SeatLaw::acts`] `Some`), from the
/// row's act ([`act_of`]) and the acts table: a fixed act refuses a different stated policy and accepts its own or
/// none; a row's choice is its shape's where the shape says one ([`shape_word`]: a counted community admission is
/// `cosigned_act`, whichever listed word it states), and otherwise one of those listed, stated. A counted row over an
/// object with a kind whose act has no row, or that states a policy its act may not take, concludes nothing; so does a
/// change of the record naming a word its room may not declare ([`community_protocol`]; an infrastructure community's
/// must be a quorum), and a row whose body (`counted()`, `over()`) is not its act's own. A protocol row
/// ([`Policy::Protocol`]) is counted under the room's protocol in force in the row's past ([`protocol_record`]), never
/// one the row states, over the protocol's own body and with the record's numbers, never the row's `need()`
/// ([`protocol_part`]). With the binding off, the row's own policy and need, a protocol row read the same way.
fn policy_in_force<'a, R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    p: &Past<'_, 'a, R>,
    r: &R,
) -> Result<Vec<InForce<'a, R>>, ()> {
    let get = |i: &R::Id| p.get(i);
    let get: &dyn Fn(&R::Id) -> Option<&'a R> = &get;
    // a roster merge states no policy: each tip counts it under the room's protocol, `cosigned_act` (a roster version
    // is "cosigned under the group's consensus_protocol", CC 3.1.3 `group:roster`, ruled 2026-11-30; the reference's
    // merge_concludes reads it so); an infrastructure room's merge is its founders' amendment ([`merge_concludes`])
    let stated = r.policy().map(|x| x.as_ref()).or_else(|| r.merge().then_some("cosigned_act"));
    let mut word = stated;
    if law.acts.is_some() {
        match (act_of(law, get, r), r.obj()) {
            (None, Some(obj)) => {
                if kind_of(law, get, &obj).is_some() {
                    return Err(());
                }
            }
            (None, None) => {}
            (Some((act, sc, kind)), _) => {
                // CC 4.5.13 "it states neither": a counted unseat of a duty is read by BOTH counts, the duty holders'
                // withdrawal (CC 4.5.4) and the members' recall, each over its own body; the row's stated `counted`
                // narrows neither. It states no policy, or one of the two the union is made of; any other word is
                // refused as a fixed act refuses it
                if act == Act::Recall
                    && kind == CommunityKind::Community
                    && matches!(stated, None | Some("duty_withdraw") | Some("moderator_recall"))
                {
                    return Ok(alloc::vec![
                        InForce { body: Some("duty"), ..InForce::plain(law.policy_of(Some("duty_withdraw")), None) },
                        InForce {
                            body: Some("member"),
                            ..InForce::plain(law.policy_of(Some("moderator_recall")), r.need())
                        },
                    ]);
                }
                let (pols, choice) = policy_for(law, act, sc, kind).ok_or(())?;
                match choice {
                    Choice::Fixed => {
                        let one = pols.first().ok_or(())?;
                        if stated.is_some_and(|s| s != one.as_str()) {
                            return Err(());
                        }
                        word = Some(one.as_str());
                    }
                    Choice::Row => {
                        // the row's shape says its word ([`shape_word`]), whichever listed word it states (a stated
                        // `community_invite` on a counted widening is no input); a word the act may not take still
                        // concludes nothing (below); a merge states `cosigned_act` above
                        // `family_lone_admit` is met only by the window, which lands through a landing and no counted row: a
                        // counted row that states it seats nobody by its signatures
                        if kind == CommunityKind::Family && stated == Some("family_lone_admit") {
                            return Err(());
                        }
                        if let Some(w) = shape_word(act, sc, kind, r, pols) {
                            if stated.is_none_or(|s| pols.iter().any(|p| p == s)) {
                                word = Some(w);
                            }
                        }
                        if !word.is_some_and(|s| pols.iter().any(|p| p == s)) {
                            return Err(());
                        }
                        // an affiliation's choice between its two paths
                        if kind == CommunityKind::Affiliation
                            && p.row().id() == r.id()
                            && !affiliation_path(p, law, spec)
                        {
                            return Err(());
                        }
                    }
                }
                // a stated regime is a consistency check: it must be the room's protocol in force in the row's past
                if r.regime().is_some_and(|g| r.obj().and_then(|o| protocol_of(p, law, spec, &o)) != Some(g)) {
                    return Err(());
                }
                // a change of the record that states a protocol names one its room may declare, or concludes nothing
                // (an infrastructure community's: its founders' strict majority, checked by the count at its heads)
                if act == Act::RecordChange {
                    if let Some(w) = r.consensus_protocol() {
                        let ok = if kind == CommunityKind::Infrastructure {
                            RoomProtocol::parse_in(w.as_ref(), true).is_some()
                        } else {
                            community_protocol(w.as_ref(), r.need(), r.weights()).is_some()
                        };
                        if !ok {
                            return Err(());
                        }
                    }
                }
                // `role: founder` is read on a family's admission of the member seat and on an infrastructure
                // community's founders' amendment, and nowhere else
                if role_of(r).is_some()
                    && !matches!(
                        (kind, r.scope().map(|s| s.as_ref()), role_of(r).map(|x| x.as_ref())),
                        (CommunityKind::Family, Some("member"), Some("founder"))
                            | (CommunityKind::Infrastructure, Some("record"), _)
                            | (CommunityKind::Affiliation, Some("member"), Some(OFFICER))
                    )
                {
                    return Err(());
                }
                // an entrenched record: a change of its protocol, or of the flag, concludes nothing (F5)
                if act == Act::RecordChange && !entrenchment_allows(law, spec, p, r) {
                    return Err(());
                }
                // the body an act counts is the act's own, over its own object, never one the row states; a
                // protocol row's is its protocol's (`protocol_part`); a duty's conferral, withdrawal and recall are
                // read by their own gates (`duty_gate`, `duty_over`, `act_of`'s body)
                if law.policy_of(word) != Some(Policy::Protocol)
                    && !matches!(act, Act::DutyConfer | Act::DutyWithdraw | Act::Recall)
                {
                    if r.obj().is_none() {
                        return Err(());
                    }
                    let counted = r.counted().map_or("member", |c| c.as_ref());
                    // (`over`, another object: H2 in the seat rule refuses it for every count)
                    if Some(counted) != counted_body(p, law, spec, r) {
                        return Err(());
                    }
                }
            }
        }
    }
    let Some(w) = word.filter(|w| w.contains('&')) else {
        let pol = law.policy_of(word);
        if pol != Some(Policy::Protocol) {
            // with no acts table, a removal of a roster seat over a community under a policy the row states still
            // takes the community's floor (CC 3.1.3.2: "one signature never removes"), whatever that policy
            let floor = if law.acts.is_none()
                && r.seat_kind() == SeatKind::Unseat
                && r.scope().is_some_and(|sc| law.roster_seats.iter().any(|x| x == sc.as_ref()))
                && r.obj().is_some_and(|o| kind_of(law, get, &o) == Some(CommunityKind::Community))
            {
                community_floor(law)
            } else {
                0
            };
            return Ok(alloc::vec![InForce { floor, ..InForce::plain(pol, r.need()) }]);
        }
        return Ok(alloc::vec![protocol_part(law, spec, p, r)?]);
    };
    // policies joined by `&` (a change of the record: the protocol in force and the standing default): each is met
    let mut out: Vec<InForce<'a, R>> = Vec::new();
    for part in w.split('&') {
        match law.policy_of(Some(part)) {
            Some(Policy::Protocol) => out.push(protocol_part(law, spec, p, r)?),
            pol => out.push(InForce::plain(pol, r.need())),
        }
    }
    Ok(out)
}

/// Whether change `r` of the record is allowed by its entrenchment (F5, the one place it is read; CC 3.3.4 "Consensus-protocol
/// amendment", ruled 2026-12-25): a version that names an entrenched head concludes nothing unless it states
/// [`SeatRow::protocol_entrenched`] `Some(true)`. Stating false and leaving it out are one act. A version that states a protocol
/// states the protocol in force there (under `weighted`, its weights and threshold too); an infrastructure record's basis stays
/// `founders`. Each head the version names is read in its own past, so a version naming two heads of which one is entrenched is under
/// the entrenched one. Where none of them is, or it names none, the record in force in its own past is read, so naming an older head
/// escapes nothing. A version of a record entrenched at neither is allowed whatever it states. The reference is `seat.entrenchment_allows`.
fn entrenchment_allows<R: SeatRow, S: CutSpec<R>>(law: &SeatLaw, spec: &S, p: &Past<'_, '_, R>, r: &R) -> bool {
    let Some(obj) = r.obj() else { return true };
    let entrenched = |rec: &R| rec.protocol_entrenched() == Some(true);
    let g = p.graph();
    let mut recs: Vec<&R> = Vec::new();
    for h in r.head() {
        let Some(hi) = g.idx(h).filter(|hi| p.ancestors().binary_search(hi).is_ok()) else { continue };
        let mut anc = in_past_of(g, p.ancestors().iter().copied(), hi);
        anc.push(hi);
        anc.sort_unstable();
        anc.dedup();
        let ph = Past::new(g, hi, &anc);
        if let Some(rec) = protocol_record(&ph, law, spec, &obj).filter(|x| entrenched(x)) {
            recs.push(rec);
        }
    }
    if recs.is_empty() {
        recs.extend(protocol_record(p, law, spec, &obj).filter(|x| entrenched(x)));
    }
    if recs.is_empty() {
        return true;
    }
    if r.protocol_entrenched() != Some(true) {
        return false;
    }
    if kind_of(law, &|i| p.get(i), &obj) == Some(CommunityKind::Infrastructure) {
        // an infrastructure record's entrenchment means no WEAKENING (CC 3.2): its basis stays `founders`, the flag
        // stays, and M is never lowered (the count checks M against the present one, with the founders it reads)
        return r.admission_quorum_basis().is_none_or(|b| b.as_ref() == "founders");
    }
    let Some(w) = r.consensus_protocol() else { return true };
    // under `weighted`, the weights and threshold are the protocol: restating either is a change of it
    let set = |q: &R| q.weights().iter().map(|(k, n)| (k.clone(), *n)).collect::<BTreeSet<_>>();
    recs.iter().all(|rec| {
        let weighted =
            rec.consensus_protocol().and_then(|x| RoomProtocol::parse(x.as_ref())) == Some(RoomProtocol::Weighted);
        !(weighted && (r.need() != rec.need() || set(r) != set(rec)))
            && rec.consensus_protocol().map(|x| x.as_ref()) == Some(w.as_ref())
    })
}

/// A dissolution of the group: a counted offer of scope `record` carrying `dissolved_at` (the act dissolve).
fn is_dissolve<R: SeatRow>(q: &R) -> bool {
    q.seat_kind() == SeatKind::Offer
        && q.conf() == Some(Conf::Group)
        && q.scope().is_some_and(|s| s.as_ref() == "record")
        && q.dissolves()
}

/// A concluded dissolution of `obj` is in past `p`: the group's record is withdrawn, every seat over it ends, and no
/// row over it concludes after (the text's refusal `group_dissolved`).
fn dissolved_in<R: SeatRow>(p: &Past<'_, '_, R>, obj: &ObjOf<R>) -> bool {
    p.rows().any(|q| is_dissolve(q) && q.obj().as_ref() == Some(obj))
}

/// The one row an infrastructure room admits without its founders' count while stalled (CC 3.2): a widening whose only
/// change is one added founder seat, for a key named by a row ([`SeatRow::bundle`]) counted at a strict majority over
/// the holders of the bundle in force of the root the room stands under, whose `scope` names this room, signed by the
/// named key. With no trust root read ([`CutSpec::trust_root`]), the kernel holds no bundle holders, so `p.row()` of
/// that shape is UNDECIDED: the reason `stalled_recovery_needs_bundle` (the seat rule concludes nothing for it);
/// `None` for a row of another shape, or in a room that is live. With one read, [`recovery_verdict`] judges it.
pub fn stalled_recovery<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Option<&'static str> {
    stalled_recovery_waits(p, law, spec).map(|_| "stalled_recovery_needs_bundle")
}

/// [`stalled_recovery`], naming the row it waits on: the grant the widening names ([`SeatRow::bundle`]), where
/// `p.row()` is a stalled room's recovery widening; `None` where [`stalled_recovery`] is `None`.
pub fn stalled_recovery_waits<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Option<crate::Wait<R::Id>> {
    let r = p.row();
    let b = r.bundle()?;
    if r.seat_kind() != SeatKind::Offer || r.scope().is_none_or(|s| s.as_ref() != "founder") {
        return None;
    }
    let obj = r.obj()?;
    let get = |i: &R::Id| p.get(i);
    if kind_of(law, &get, &obj) != Some(CommunityKind::Infrastructure) || r.to().len() != 1 || !signed_by(r, &r.to()[0])
    {
        return None;
    }
    let rec = protocol_record(p, law, spec, &obj)?;
    let Some(RoomProtocol::Quorum(m, _)) = RoomProtocol::parse_in(rec.consensus_protocol()?.as_ref(), true) else {
        return None;
    };
    let founders = founders_at(p, law, spec).len() as u64;
    (founders < m + 1).then(|| crate::Wait(b.clone()))
}

/// Whether the keys `voices` meet community `obj`'s DECLARED `consensus_protocol` in force in past `p`
/// ([`protocol_record`]), counted over `members`, for an act that seats and removes nobody: the protocol's own numbers
/// and weights, never a row's. `false` where no protocol a community may declare is in force. Read by
/// [`crate::trust_rows`] for a community's own licence.
pub fn declared_count<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    members: &BTreeSet<R::Key>,
    voices: &BTreeSet<R::Key>,
) -> bool {
    let Some(rec) = protocol_record(p, law, spec, obj) else { return false };
    let Some(word) = rec.consensus_protocol() else { return false };
    let Some(proto) = community_protocol(word.as_ref(), rec.need(), rec.weights()) else { return false };
    record_protocol_met(rec, proto, members, voices)
}

/// Whether `voices` meet protocol `proto` as record `rec` states it, counted over `members`: the one count of an act that seats and removes
/// nobody ([`declared_count`], [`keeps_counts`]). `founder_only` is no count over members: `false`.
fn record_protocol_met<R: SeatRow>(
    rec: &R,
    proto: RoomProtocol,
    members: &BTreeSet<R::Key>,
    voices: &BTreeSet<R::Key>,
) -> bool {
    let (pol, need) = match proto {
        RoomProtocol::Unanimous => (Policy::Unanimous, None),
        RoomProtocol::Majority => (Policy::Strict(1, 2), None),
        RoomProtocol::Quorum(m, _) => match usize::try_from(m) {
            Ok(m) => (Policy::Declared, Some(m)),
            Err(_) => return false,
        },
        RoomProtocol::Weighted => (Policy::Weighted, rec.need()),
        RoomProtocol::FounderOnly => return false,
    };
    let weight = |k: &R::Key| rec.weights().iter().find(|(x, _)| x == k).map_or(0, |(_, n)| *n);
    count_of(Some(pol), true, &[], members, voices, need, weight)
}

/// The keys whose end of a stay as a member of `obj` is among `p`: a leaving ([`count_left_by`]) or a concluded counted removal of the
/// member seat, with no admission of the key after it there. What a `keeps` row's count leaves out ([`keeps_counts`]). The Python twin
/// is `seat.ended_in_past`.
fn ended_in_past<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> BTreeSet<R::Key> {
    let member = |m: &R| m.scope().is_some_and(|s| s.as_ref() == "member");
    let mut out = count_left_by(p, law, spec, obj, "member");
    for q in p.rows() {
        if q.seat_kind() == SeatKind::Unseat && q.obj().as_ref() == Some(obj) && member(q) {
            for k in q.to() {
                if !seated_after(p, obj, k, q.id(), member) {
                    out.insert(k.clone());
                }
            }
        }
    }
    out
}

/// Whether the lock stops row `r`, a receipt or a landing of a window of the room that is not the members' fallback on a report (CC 4.5.13: "any
/// other window of the room" is stopped; the cell `window:{state}` of `data/lock_table.tsv`), over its concluded causal past `p`: the room is
/// locked there (`LOCK_CLASSES` `other_window`). Asked by [`crate::window::rule`] for the window rows it judges. `seat.py` `lock_blocks`.
pub(crate) fn lock_stops_window<'a, R: SeatRow + 'a, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    r: &'a R,
) -> bool {
    law.lock != LockLaw::NotRead && vote::lock_stops_class(p, law, spec, None, r, "other_window")
}

/// Whether the `membership:keeps` row `p.row()` counts (CC 3.1.3.2, "The tips": "A counted `membership:keeps` row names further tips
/// for one end, which it cites in `refs.also.cites`, and it names the roster head it is counted over. It takes the count a removal of
/// that member takes in that room (CC 4.5.13), over the members at that head less each whose end is in the row's past. Where one voice
/// remains, that voice's signature meets the count."), over its concluded causal past `p`. The row is presented as [`SeatKind::Other`],
/// with [`SeatRow::obj`] the room, [`SeatRow::head`] the roster head it names, [`SeatRow::to`] the member whose end it extends and
/// [`SeatRow::cites`] the rows it cites; its signers are its voices. It extends the ONE cited row that is a removal
/// or a resignation of that member, compared by person (`ContentRow::extends`): none, or two, and it concludes nothing
/// (`keeps_cites_no_end`); a cited end is read whether or not it counts itself (any held row of the past, through the graph). The members are those at the head less each whose end is in its past, by person, the
/// agents out (every count of a room is by person); the member the row is about is no voice of it and in no base, though they were admitted again. One person remaining: that person's signature meets the count; none, nothing does.
/// More: the count a removal of the member takes in that room, the room's protocol over those members with the
/// community's floor of two voices (`community_floor`, a family's [`FAMILY_REMOVAL_FLOOR`]). A locked room does not stop it (CC 4.5.13,
/// the `keeps` class of [`LOCK_CLASSES`]). A family under `founder_only` counts its founders as its removal does: one founder other than the one the end is of, among the founders at the head less the ended ones. The row names the newest heads in its own past, as every counted row does (a removal is a newer head; a resignation is none). An affiliation is not read here: `false`. The Python twin is
/// `seat.keeps_counts`.
pub fn keeps_counts<'a, R: SeatRow + 'a, S: CutSpec<R>>(p: &Past<'_, 'a, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let Some(obj) = r.obj() else { return false };
    if vote::lock_stops_class(p, law, spec, None, r, "keeps") {
        return false; // `community_locked`, were the table to stop it
    }
    let rows: Vec<&R> = p.rows().collect();
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    if !community(&by, &obj) {
        return false;
    }
    // an affiliation and any other room are not read in this release (the Python twin answers false for them too)
    if !matches!(
        kind_of(law, &|i: &R::Id| p.get(i), &obj),
        Some(CommunityKind::Community) | Some(CommunityKind::Family)
    ) {
        return false;
    }
    let pp = Persons::of_row(&rows, law, spec, &obj, Some(r), None);
    let persons = |ks: &[R::Key]| pp.base(&ks.iter().cloned().collect());
    let mine = persons(r.to());
    // the one end it extends
    let mut ends: Vec<&R::Id> = Vec::new();
    // a cited end is read whether or not it counts: any held row of the row's past, not only a concluded one
    let g = p.graph();
    for c in r.cites() {
        let Some(qi) = g.idx(c).filter(|&qi| g.in_past(qi, p.index())) else { continue };
        let q = g.row(qi);
        if q.obj().as_ref() != Some(&obj) {
            continue;
        }
        let hit = match q.seat_kind() {
            SeatKind::Unseat => {
                q.scope().is_some_and(|s| s.as_ref() == "member")
                    && persons(q.to()).intersection(&mine).next().is_some()
            }
            SeatKind::Withdraw => {
                // (whose the resignation is: who signed it, at its own past)
                let near: Vec<&R> = rows.iter().copied().filter(|x| p.past(x.id(), q.id())).collect();
                // by WHOSE SEAT IT ENDED, not by the list that names its signing key: a machine's leaving ends its own seat and nobody else's
                // (`leaves`; the Python twin `seat.leaving_is_of`), so a row about a person whose list names the agent cites no end of theirs
                let signs = signs_on(&near, law, spec, q, q.signer());
                q.target().is_none()
                    && q.resigns()
                    && if signs_machine(&near, law, spec, q, q.signer()) {
                        leaves(&near, None, law, spec, q, &signs).iter().any(|k| r.to().contains(k))
                    } else {
                        pp.base(&signs).intersection(&mine).next().is_some()
                    }
            }
            _ => false,
        };
        if hit && !ends.contains(&q.id()) {
            ends.push(q.id());
        }
    }
    if ends.len() != 1 {
        return false; // `keeps_cites_no_end`, or two ends
    }
    // a counted row names the newest heads in its own past (H1), as every counted row does; none is no head
    if r.head().is_empty() || newer_head_in_past(p, law, &obj, r.head(), &signers(r)) {
        return false;
    }
    // the members at its head less each seat whose end is in its past, by key (a person whose other key still sits is still a member, as
    // every count of the room reads them), and its voices; the member the row is about apart, by person, though another key of theirs sits
    // or they were admitted again
    let ended = ended_in_past(p, law, spec, &obj);
    let mut mem = persons_at_with(p, law, spec, &obj, r.head(), "member", None);
    mem.retain(|k| !ended.contains(k));
    let voices = voices_with(r, p, spec);
    let (base, yes) = pp.count(&mem, &voices, Some(&mem), r.to());
    match base.len() {
        0 => false,
        1 => !yes.is_empty(),
        _ => {
            // the protocol as the room's own removal reads it: a family may declare any word of the set and no duty but `founder`, a
            // community those no one voice meets ([`community_protocol`])
            let Some(rec) = protocol_record(p, law, spec, &obj) else { return false };
            let Some(word) = rec.consensus_protocol() else { return false };
            let family = kind_of(law, &|i: &R::Id| p.get(i), &obj) == Some(CommunityKind::Family);
            let proto = if family {
                let w = rec.weights();
                let twice = w.iter().enumerate().any(|(i, (k, _))| w[..i].iter().any(|(j, _)| j == k));
                let duties =
                    row_of(&by, &obj).is_some_and(|g| g.duty_holders().iter().any(|(d, _)| d.as_ref() != "founder"));
                RoomProtocol::parse(word.as_ref()).filter(|x| !(duties || twice && *x == RoomProtocol::Weighted))
            } else {
                community_protocol(word.as_ref(), rec.need(), rec.weights())
            };
            let Some(proto) = proto else { return false };
            // a family under founder_only counts its founders: one active founder other than the one the end is of, as its removal
            // takes (`removal_set founder-target`); the founders at the head less each whose end is in the row's past
            let by_founders = proto == RoomProtocol::FounderOnly;
            if by_founders {
                let mut founders = founders_at(p, law, spec);
                founders.retain(|k| !ended.contains(k));
                return !pp.count(&founders, &voices, Some(&founders), r.to()).1.is_empty();
            }
            let floor = if family { FAMILY_REMOVAL_FLOOR } else { community_floor(law) };
            yes.len() >= floor && record_protocol_met(rec, proto, &base, &yes)
        }
    }
}

/// A counted removal of a member of an affiliation (the acts row `remove / member / affiliation`:
/// `affiliation_member_action | cosigned_act`). `get` looks a row up among those the caller holds (the row's past).
pub fn affiliation_removal<'r, R: SeatRow + 'r>(law: &SeatLaw, get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &R) -> bool {
    r.seat_kind() == SeatKind::Unseat
        && r.conf() == Some(Conf::Group)
        && r.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == OFFICER)
        && r.obj().is_some_and(|obj| kind_of(law, get, &obj) == Some(CommunityKind::Affiliation))
}

/// A row as the standing lane reads it, for a root grant's acceptance ([`root_reading`]): the acceptance itself, or an
/// owner binding of the grantee's key (an offer of scope `owner` over the key, `to` the owner).
struct StandsOn<'a, R: SeatRow> {
    row: &'a R,
    kind: crate::standing::Kind,
    on: Option<R::Id>,
    node: Option<R::Key>,
    owner: Option<R::Key>,
    // on a binding naming a group: Some(Ok(true)) an affiliation, Some(Ok(false)) a group of another kind, Some(Err(id)) not held
    behalf: Option<Result<bool, R::Id>>,
}

impl<R: SeatRow> crate::standing::StandingRow for StandsOn<'_, R> {
    /// The seat lane reads each row's signatures itself, so a row it presents is one the key signed.
    fn cosigned_by_key(&self) -> bool {
        true
    }
    fn on_behalf(&self) -> crate::standing::OnBehalf<'_, R::Id> {
        match &self.behalf {
            None => crate::standing::OnBehalf::None,
            Some(Ok(true)) => crate::standing::OnBehalf::Affiliation,
            Some(Ok(false)) => crate::standing::OnBehalf::NotAffiliation,
            Some(Err(g)) => crate::standing::OnBehalf::NotHeld(g),
        }
    }
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.row.id()
    }
    fn kind(&self) -> crate::standing::Kind {
        self.kind
    }
    fn signer(&self) -> &R::Key {
        self.row.signer()
    }
    fn head(&self) -> Option<&R::Id> {
        None
    }
    fn on(&self) -> Option<&R::Id> {
        self.on.as_ref()
    }
    fn cites(&self) -> Option<&[R::Id]> {
        (self.kind == crate::standing::Kind::Acceptance).then(|| self.row.cites())
    }
    fn node(&self) -> Option<&R::Key> {
        self.node.as_ref()
    }
    fn owner(&self) -> Option<&R::Key> {
        self.owner.as_ref()
    }
}

/// Why a `Conf::Root` offer `r` is, or is not, the seat a root grant gives (cross-object rest 5; CC 3.1.2.1, CC 2.6.1.9:
/// "On a reply to a root's grant (trust:confers), the author is the owner of the key the grant names and the sub is the
/// grantee"). `r` is the grant's acceptance, as the seat lane reads it: it names the grant ([`SeatRow::bundle`]), is to
/// the key the grant names, over the room the grant names, of the grant's duty, and the grant resolves at this node
/// ([`crate::root::RootView::seat_grant`], which refuses a grant naming a person's key, `grantee_has_no_owner`). It
/// stands on the owner's acceptance the standing reading accepts: [`crate::standing::owner_of`] over `rows` (the rows
/// the reader holds, concluded) and `past` (is the first row in the past of the second). `Err` is the registered
/// outcome's name, which concludes nothing: `acceptance_by_grantee` (signed by the grantee's own key, named first),
/// `acceptance_other_binding`, `owner_binding_other_key`, `acceptance_not_by_owner`, or a seat-grant reason. With no root read it seats nothing (`no_root_read`).
pub fn root_reading<R: SeatRow, S: CutSpec<R>>(
    spec: &S,
    r: &R,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
) -> Result<(), &'static str> {
    use crate::conferral::{Role, Who};
    use crate::standing::{Kind, StandingRow};
    let (Some(view), Some(gid), Some(scope), Some(obj)) = (spec.trust_root(), r.bundle(), r.scope(), r.obj()) else {
        return Err("no_root_read");
    };
    let k = view.seat_grant(gid, &obj, scope.as_ref())?;
    if r.to() != [k.clone()].as_slice() {
        return Err("acceptance_other_grantee");
    }
    // the owner bindings of the grantee's key among the rows, and the acceptance, as the standing lane reads them
    let of_key: ObjOf<R> = Obj::Key(k.clone());
    let is_binding = |q: &R| {
        q.seat_kind() == SeatKind::Offer
            && q.scope().is_some_and(|s| s.as_ref() == "owner")
            && q.obj().as_ref() == Some(&of_key)
    };
    let bound: Vec<&R> = rows.iter().copied().filter(|q| is_binding(q)).collect();
    let mut seen: Vec<StandsOn<'_, R>> = bound
        .iter()
        .map(|&b| StandsOn {
            row: b,
            kind: Kind::Binding,
            // a binding that names an earlier binding of the key re-binds it and ends it
            on: b.names().iter().find(|n| *n != b.id() && bound.iter().any(|x| x.id() == *n)).cloned(),
            node: Some(k.clone()),
            owner: match b.to() {
                [o] => Some(o.clone()),
                _ => None,
            },
            // the group a binding names: its kind is the kernel's own reading of its founding record among the rows held
            behalf: b.on_behalf_of().map(|g| {
                let get = |i: &R::Id| rows.iter().copied().find(|q| q.id() == i);
                match kind_of(&SeatLaw::default(), &get, &g) {
                    Some(k) => Ok(k == CommunityKind::Affiliation),
                    None => match g {
                        Obj::Row(i) => Err(i),
                        Obj::Key(_) => Ok(false),
                    },
                }
            }),
        })
        .collect();
    seen.push(StandsOn { row: r, kind: Kind::Acceptance, on: None, node: None, owner: None, behalf: None });
    let held: Vec<&StandsOn<'_, R>> = seen.iter().collect();
    let index: BTreeMap<&R::Id, &StandsOn<'_, R>> = held.iter().map(|x| (x.id(), *x)).collect();
    let role = |x: &R::Key| if *x == k { Role::Grantee } else { Role::Other };
    let grant = crate::conferral::Standing {
        role: &role,
        other_standing: false,
        who: Who::ConferrerOnly,
        reader_acks: &[],
        deputy_depth: 0,
    };
    let asked = |a: &R::Id, b: &R::Id| -> Result<bool, R::Id> { Ok(past(a, b)) };
    let me = held.last().copied().ok_or("no_root_read")?;
    match crate::standing::owner_of(me, &index, &held, &asked, &grant) {
        Ok(Ok(_)) => Ok(()),
        Ok(Err(why)) => Err(why.as_str()),
        Err(_) => Err("cited_binding_not_held"),
    }
}

/// Whether a `Conf::Root` offer `r` is the seat a root grant gives ([`root_reading`]: it seats only where the
/// acceptance reads as the owner's).
fn root_seat<R: SeatRow, S: CutSpec<R>>(spec: &S, r: &R, rows: &[&R], past: &dyn Fn(&R::Id, &R::Id) -> bool) -> bool {
    root_reading(spec, r, rows, past).is_ok()
}

/// The duty that authorises a duty holder's lone act against a key or content (CC 4.5.5; CC 3.1.9.2): `slash` for a
/// quarantine marker and a slashing verdict (there is no quarantine duty), `takedown` for a takedown notice; `None`
/// for any other row.
pub fn lone_act_duty(k: SeatKind) -> Option<&'static str> {
    match k {
        SeatKind::Quarantine | SeatKind::Slashing => Some("slash"),
        SeatKind::TakedownNotice => Some("takedown"),
        _ => None,
    }
}

/// THE end reading, as key ends and withdrawals read it: an end, once in a row's past, is never revived, and an end
/// concurrent with a row cuts it (rule 4). For an act that is itself an END (a release, its withhold's end): whether
/// an end of its author's `scope` seat over its room ([`ends_of`]: a lay-down, an unseat, the end of its stay) that
/// `counts` is concurrent with row `i`, neither in the other's past, and so cuts it. An end in its past left its
/// author no standing to make it (the act's own rule refuses it); an end with it in its past cuts nothing.
fn end_never_revived<R: SeatRow>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &R>,
    i: usize,
    scope: &str,
    counts: &dyn Fn(usize) -> bool,
) -> bool {
    let g = &c.g;
    let r = g.row(i);
    let obj = r.obj();
    c.cs().iter().copied().any(|e| {
        if e == i || g.in_past(e, i) || g.in_past(i, e) || !counts(e) {
            return false;
        }
        ends_of(Some(law), by, g.row(e))
            .into_iter()
            .any(|(k, sc, ob)| k == r.signer() && ob == obj && sc.is_none_or(|s| s == scope || roster_word(s)))
    })
}

/// The key a quarantine marker or a slashing verdict is about ([`SeatRow::target_key`]); for a release, its
/// withhold's (a release names its withhold by [`SeatRow::target`], not a key).
fn marker_key<'r, R: SeatRow + 'r>(r: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<R::Key> {
    if r.seat_kind() == SeatKind::Quarantine && r.family_param().is_some_and(|s| s.as_ref() == "release") {
        return r.target().and_then(get).and_then(|w| w.target_key()).cloned();
    }
    r.target_key().cloned()
}

/// The keys a signer signs as over `rows`: itself, and the person it speaks for there ([`Persons::voice`]: the person's
/// first key) where that is another key. Two keys are one person where their sets meet. A key that speaks for nobody
/// (revoked, evicted, a key of two persons) and an agent's key are only themselves. The Python twin is
/// `seat.person_set`.
fn person_set_over<R: SeatRow, S: CutSpec<R>>(rows: &[&R], law: &SeatLaw, spec: &S, k: &R::Key) -> BTreeSet<R::Key> {
    signed_as(k, Persons::over(rows, law, spec, None, kv_of::<R, _>(spec)).voice(k))
}

/// [`person_set_over`] read in `row`'s OWN past (the rows of `p` before it): the party a key signed as, at the row it
/// signed. A row's person is fixed by its past.
fn person_at_row<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    row: &R,
    k: &R::Key,
) -> BTreeSet<R::Key> {
    let rows: Vec<&'a R> = p.rows().filter(|x| x.id() != row.id() && p.past(x.id(), row.id())).collect();
    signs_on(&rows, law, spec, row, k)
}

/// The keys the author of act `x` counts as where row `p.row()` judges that act (a lift of a removal, the room's receipt of it, an admission of the key it
/// removed), counted by `pers`: the party whose act it was, read AT THE ACT ([`person_at_row`]), as the standing it was made by is. Nothing that happens to the
/// key afterwards makes the act somebody else's, or lets its author judge it: not its removal from the person's list, and not a machine's seat the room gives it
/// (`KEY_IN_ROOM.md` 2b). The reference is `seat.act_author`.
fn act_author<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    pers: &Persons<'_, R>,
    x: &R,
) -> Vec<R::Key> {
    let mut ks = alloc::vec![x.signer().clone()];
    if !pers.keys() {
        for k in person_at_row(p, law, spec, x, x.signer()) {
            if k != *x.signer() {
                ks.push(pers.member(&k));
                ks.push(k);
            }
        }
    }
    ks
}

/// An act in a room is its PERSON's, from any live device: key `k` is one of `base` (a roster's persons, each named by
/// its first key) or speaks for one over `p`, the act's own past ([`Persons::voices`], one voice per person). A key
/// that speaks for nobody there and an agent's key are no one of `base` but themselves. Over a self roster's own keys
/// the count is of keys: one device, one voice. The Python twin is `seat.acts_for`.
fn acts_for<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    base: &BTreeSet<R::Key>,
    obj: &ObjOf<R>,
) -> bool {
    let rows: Vec<&'a R> = p.rows().collect();
    // (the act's own past: a key the room has seated as a machine acts there as itself, [`Persons::of_row`])
    acts_by(&Persons::of_row(&rows, law, spec, obj, Some(p.row()), None), k, base, false)
}

/// [`acts_for`] over persons already read: a key of the base speaks for itself while it counts as a voice (a key its own
/// roster evicted, a revoked key and a key of two persons are none); any other key by its person. Over a self roster's own
/// keys it is the key's own seat.
///
/// `person`: the seats of `base` are members' seats, which a person holds. A key that the room has seated as a machine uses none of them, also one that names
/// the key itself (`KEY_IN_ROOM.md` 3: in a family a member's seat does what `moderate` does in a community).
fn acts_by<R: SeatRow>(pers: &Persons<'_, R>, k: &R::Key, base: &BTreeSet<R::Key>, person: bool) -> bool {
    if pers.keys() {
        return base.contains(k);
    }
    if person && pers.seated.contains(k) {
        return false;
    }
    if base.contains(k) {
        return pers.voice(k).is_some();
    }
    let one: BTreeSet<R::Key> = core::iter::once(k.clone()).collect();
    !pers.voices(&one, base).is_empty()
}

/// The parties an act is against, by person: each key [`act_targets`] names, read where it signed (a takedown's
/// content author at the content row, any other act's key over the act's past).
fn act_target_persons<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    t: &R,
) -> BTreeSet<R::Key> {
    let get = |i: &R::Id| p.get(i);
    if t.seat_kind() == SeatKind::TakedownNotice {
        return match t.of().and_then(get) {
            Some(c) => person_at_row(p, law, spec, c, c.signer()),
            None => BTreeSet::new(),
        };
    }
    let rows: Vec<&'a R> = p.rows().collect();
    // (an act against a key the room has seated as a machine is against that key, and not against the person whose list names it)
    let itself = |k: &R::Key| t.obj().is_some_and(|o| machine_seated_in(&rows, law, spec, &o, k));
    act_targets(t, &get)
        .iter()
        .flat_map(|k| if itself(k) { BTreeSet::from([k.clone()]) } else { person_set_over(&rows, law, spec, k) })
        .collect()
}

/// The keys an act is against: a quarantine marker's or a slashing verdict's key; a takedown notice's content row's
/// signer (the member whose content it takes down); an unseat's `to`.
fn act_targets<'r, R: SeatRow + 'r>(r: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> BTreeSet<R::Key> {
    match r.seat_kind() {
        SeatKind::Quarantine | SeatKind::Slashing => marker_key(r, get).into_iter().collect(),
        SeatKind::TakedownNotice => r.of().and_then(get).map(|c| c.signer().clone()).into_iter().collect(),
        _ => r.to().iter().cloned().collect(),
    }
}

/// Whether a quarantine marker, a slashing verdict or a takedown notice (`p.row()`) concludes: its shape holds (a
/// marker's state `withhold` or `release`, a release naming the withhold of the same key it lifts; a verdict's
/// outcome `proven_rogue` or `not_proven`; a takedown naming a content row in its past), it names the newest
/// counted changes over its room in its past, and: in a community it is ONE duty holder's signature, of the duty
/// that authorises it ([`lone_act_duty`]), never counted; in an affiliation it is the body's act over its officers
/// (one officer makes it a proposal: [`act_in_force`] asks for a countersign).
fn lone_act_rule<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let k = r.seat_kind();
    let Some(duty) = lone_act_duty(k) else { return false };
    let Some(obj) = r.obj() else { return false };
    let is = |w: Option<&R::Word>, xs: &[&str]| w.is_some_and(|w| xs.contains(&w.as_ref()));
    match k {
        SeatKind::Quarantine => {
            let release = is(r.family_param(), &["release"]);
            if !is(r.family_param(), &["withhold", "release"]) || (!release && r.target_key().is_none()) {
                return false;
            }
            if release {
                // a release is the withholding holder's `supersedes` of its own withhold, named by `target()` (the
                // Constitution's G21 as re-ruled: the quarantine fold ranks withhold over release); a release of
                // anything else concludes nothing
                let Some(w) = r.target().and_then(|i| p.get(i)) else { return false };
                if w.seat_kind() != SeatKind::Quarantine
                    || !is(w.family_param(), &["withhold"])
                    || w.target_key().is_none()
                    || w.obj() != r.obj()
                {
                    return false;
                }
                // only the holder that withheld releases it, from any live device of it (the withhold's signer read at
                // the withhold, the release's at the release): another holder's release does nothing
                let rows: Vec<&R> = p.rows().collect();
                if person_at_row(p, law, spec, w, w.signer()).is_disjoint(&signs_on(&rows, law, spec, r, r.signer())) {
                    return false;
                }
            }
        }
        SeatKind::Slashing => {
            if !is(r.family_param(), &["proven_rogue", "not_proven"]) || r.target_key().is_none() {
                return false;
            }
        }
        _ => {
            // a notice's legal basis (its family parameter) is an opaque word, and must be there; its content row is
            // the room's (its `room`, or its object)
            let Some(cr) = r.of().and_then(|i| p.get(i)) else { return false };
            if r.family_param().is_none() || cr.room().or(cr.obj()).as_ref() != Some(&obj) {
                return false;
            }
        }
    }
    let heads = r.head();
    if heads.is_empty() || newer_head_in_past(p, law, &obj, heads, &signers(r)) {
        return false;
    }
    // a marker's or a verdict's key (a release's: its withhold's) is seated over the room at the act's heads
    let key = marker_key(r, &|i: &R::Id| p.get(i));
    if let Some(t) = key.as_ref().filter(|_| matches!(k, SeatKind::Quarantine | SeatKind::Slashing)) {
        if !members_at_with(p, law, spec, &obj, heads, "member", None).contains(t)
            && !members_at_with(p, law, spec, &obj, heads, AGENT, None).contains(t)
        {
            return false;
        }
    }
    if kind_of(law, &|i: &R::Id| p.get(i), &obj) == Some(CommunityKind::Affiliation) {
        return affiliation_count(p, law, spec);
    }
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    // one duty holder's signature, from any live device of the holder (read in the act's own past)
    community(&by, &obj)
        && signers(r).len() == 1
        && (holder_or_deputy(p, law, spec, r, &obj, heads, duty, None) || detection_owner_signs(p, law, spec))
        && !second_bite(p, law, spec) // CC 4.5.13: no second bite
}

/// The act a lone act of a holder is, and the item it is on, as (act, its parameter, item, room), or `None` where `r` is
/// none of them (CC 4.5.13 "No second bite"): a takedown notice on its content row (`of`, whatever its basis: a basis is
/// no new fact); a quarantine marker or a slashing verdict on the key it is about, each state or outcome its own act; a
/// content withhold on the item it names (`of`), each class (its [`SeatRow::family_param`]) its own act; a lone removal of
/// an agent's key on that key. The Python twin is `seat.act_item`.
type ActItem<R> = (&'static str, String, Result<<R as Row>::Id, <R as Row>::Key>, Option<ObjOf<R>>);

fn act_item<'r, R: SeatRow + 'r>(r: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<ActItem<R>> {
    let param = || r.family_param().map(|w| String::from(w.as_ref())).unwrap_or_default();
    match r.seat_kind() {
        SeatKind::TakedownNotice => Some(("takedown_notice", String::new(), Ok(r.of()?.clone()), r.obj())),
        SeatKind::Quarantine => Some(("quarantine", param(), Err(marker_key(r, get)?), r.obj())),
        SeatKind::Slashing => Some(("slashing", param(), Err(r.target_key()?.clone()), r.obj())),
        SeatKind::Unseat
            if r.conf() == Some(Conf::Group) && r.to().len() == 1 && r.scope().is_some_and(|s| s.as_ref() == AGENT) =>
        {
            Some(("agent_removal", String::new(), Err(r.to()[0].clone()), r.obj()))
        }
        _ if r.content_flag() => Some(("content_class", param(), Ok(r.of()?.clone()), r.obj())),
        _ => None,
    }
}

/// Whether the members lifted act `old` in the past `p` (CC 4.5.13): a concluded lift among its rows (a counted offer of
/// scope `act` that cites it, or the re-seating of an agent's key a lone removal took, which cites it or names it as its
/// `content`), not taken back by its author (a withdrawal of `old` by its author's person: an act that was withdrawn was
/// not lifted). The Python twin is `seat.lifted_in`.
fn lifted_in<'a, R: SeatRow, S: CutSpec<R>>(p: &Past<'_, 'a, R>, law: &SeatLaw, spec: &S, old: &R) -> bool {
    let lift = |q: &&R| {
        q.seat_kind() == SeatKind::Offer
            && q.conf() == Some(Conf::Group)
            && q.id() != old.id()
            && (the_cite(*q) == Some(old.id()) || q.content() == Some(old.id()))
            && q.scope()
                .is_some_and(|s| s.as_ref() == "act" || (s.as_ref() == AGENT && old.seat_kind() == SeatKind::Unseat))
    };
    if !p.rows().any(|q| lift(&q)) {
        return false;
    }
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    let g = p.graph();
    let taken = p.rows().any(|w| {
        if w.seat_kind() != SeatKind::Withdraw || w.target() != Some(old.id()) {
            return false;
        }
        let Some(wi) = g.idx(w.id()) else { return false };
        let anc: Vec<usize> = in_past_of(g, p.ancestors().iter().copied(), wi);
        let pw = Past::new(g, wi, &anc);
        withdraws_as_author(&pw, law, spec, &|i: &R::Id| by.get(i).copied(), old, w)
    });
    !taken
}

/// CC 4.5.13 "No second bite": "The moderator whose act was lifted MUST NOT take the same act on the same item again."
/// The text lets the same moderator act again "on new facts stated in the act", and no row of a member states new facts
/// yet (ruled 2026-12-24), so ANY second act of the same kind on the same item by the moderator whose act was lifted is
/// barred. The moderator is a PERSON, from any device ([`person_at_row`]: each key read in its own row's past); another
/// holder may act. "Lifted" is a concluded lift in `p.row()`'s causal past ([`lifted_in`]); an act its author withdrew was
/// not lifted. Only the LONE path is closed to a barred signer: a row that also carries the voices of the room's ordinary
/// count (a lone removal) concludes as the count's act, where the barred moderator's voice counts as any member's does.
/// The Python twin is `seat.second_bite`.
fn second_bite<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let get = |i: &R::Id| p.get(i);
    let Some(mine) = act_item(r, &get) else { return false };
    let who = person_at_row(p, law, spec, r, r.signer());
    p.rows().any(|old| {
        old.id() != r.id()
            && act_item(old, &get).is_some_and(|theirs| theirs == mine)
            && !who.is_disjoint(&person_at_row(p, law, spec, old, old.signer()))
            && lifted_in(p, law, spec, old)
    })
}

/// The halt a confirmation names (its [`SeatRow::cites`]), over the confirmation's own object.
fn confirmed_halt<'r, R: SeatRow + 'r>(r: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<&'r R> {
    if r.seat_kind() != SeatKind::HaltConfirmed {
        return None;
    }
    cited(r, get, &|q: &R| q.seat_kind() == SeatKind::Halt).filter(|h| h.obj().is_some() && h.obj() == r.obj())
}

/// Whether an `accord:lifecycle:confirmed` row (`p.row()`) concludes: it names a halt of the accord it is over, at the
/// newest counted changes in its past, and its signers are a strict majority of the standing holders there (the
/// ruling of 2026-11-28; accord_halt's cancel cell).
fn confirmation_rule<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let get = |i: &R::Id| p.get(i);
    let Some(obj) = r.obj() else { return false };
    if confirmed_halt(r, &get).is_none() || kind_of(law, &get, &obj) != Some(CommunityKind::Accord) {
        return false;
    }
    let heads = r.head();
    if heads.is_empty() || newer_head_in_past(p, law, &obj, heads, &signers(r)) {
        return false;
    }
    let holders = members_at_with(p, law, spec, &obj, heads, "holder", None);
    let v = signers(r).into_iter().filter(|k| holders.contains(k)).count();
    2 * v > holders.len()
}

/// The one exception to the duty-holder gate of a takedown notice (CC 4.5.3, "Notice admission": "The one exception is `PerceptualHashCsam` on a hash match: the
/// owner of the node where the detection occurred signs it"; CC 4.5.7: "The owner's notice names that row, and a node admits the notice when its signer owns the
/// node that signed the detection"; #193): a notice (`p.row()`) on the basis `perceptual_hash_csam` that cites exactly one `detection:*` row in its past
/// ([`SeatRow::detection`]), signed by a key that is, or speaks as the person of, a live owner of the key that signed that row (an owner-binding of the node
/// not withdrawn). A notice that names no detection row has no node of detection: the fact is not given, and it reads as no. The Python twin is
/// `seat.detection_owner_signs`.
fn detection_owner_signs<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    if r.seat_kind() != SeatKind::TakedownNotice
        || r.family_param().is_none_or(|w| w.as_ref() != "perceptual_hash_csam")
    {
        return false;
    }
    let Some(det) = the_cite(r).and_then(|i| p.get(i)).filter(|q| q.detection()) else { return false };
    let Some(obj) = r.obj() else { return false };
    let rows: Vec<&R> = p.rows().collect();
    let owners = agent_owners(&rows, det.signer());
    !owners.is_empty() && acts_for(p, law, spec, r.signer(), &owners, &obj)
}

/// The rows whose signers a reviewer of the takedown `t` is recused as (CC 4.5.4: "A reviewer is recused from a reconsideration of an act they took, of an item
/// they authored or reported, and of an act that names them"; #189): the act itself (its signer took it) and every `content_class:reported` row of the
/// item `t` takes down (its signer reported it). The item's author is read by [`act_target_persons`]. A report filed privately is no row held here. The
/// Python twin is `seat.recusal_rows`.
fn recusal_rows<'a, R: SeatRow>(t: &'a R, rows: impl IntoIterator<Item = &'a R>) -> Vec<&'a R> {
    let mut out = alloc::vec![t];
    out.extend(rows.into_iter().filter(|q| {
        q.content_flag()
            && q.family_param().is_some_and(|w| w.as_ref() == "reported")
            && t.of().is_some()
            && q.of() == t.of()
    }));
    out
}

/// Whether a `reconsideration` row (`p.row()`) concludes: one `review` holder's signature at the newest counted
/// changes in its past, naming a takedown notice in its past (CC 4.5.5).
fn reconsideration_rule<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let takedown = |q: &R| q.seat_kind() == SeatKind::TakedownNotice;
    let Some(t) = cited(r, &|i: &R::Id| p.get(i), &takedown) else { return false };
    let Some(obj) = t.obj() else { return false };
    // no act is reversed by its own target: the content's author never reconsiders its takedown
    // (by person: the content's author read at the content row, the reviewer read here, from any device of either)
    let mine: Vec<&R> = p.rows().collect();
    // and a reviewer is recused from an act they took and an item they reported (#189: the act's signer and the reporters of the item, each read at its row)
    let mut against = act_target_persons(p, law, spec, t);
    for q in recusal_rows(t, mine.iter().copied()) {
        against.extend(person_at_row(p, law, spec, q, q.signer()));
    }
    if !signs_on(&mine, law, spec, r, r.signer()).is_disjoint(&against) {
        return false;
    }
    let heads = r.head();
    let is = |w: Option<&R::Word>, xs: &[&str]| w.is_some_and(|w| xs.contains(&w.as_ref()));
    t.seat_kind() == SeatKind::TakedownNotice
        && is(r.family_param(), &["new_evidence", "procedural_error", "quorum_compromise"])
        && is(r.outcome(), &["reversed", "partial", "upheld"])
        && !heads.is_empty()
        && !newer_head_in_past(p, law, &obj, heads, &signers(r))
        && acts_for(p, law, spec, r.signer(), &members_at_with(p, law, spec, &obj, heads, "review", None), &obj)
}

/// The reconsideration `q` is signed by a person a reviewer is recused as ([`recusal_rows`]: the content's author, the act's signer, a reporter of the item),
/// read over every row held ([`act_signs_held`]): one that concluded before the link arrived stays concluded and has no effect. The Python twin is
/// `seat.reviewer_is_author`.
fn reviewer_is_author<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, q: &R, td: &R) -> bool {
    let Some(t) = td.of().and_then(|i| c.g.idx(i)) else { return false };
    let Some(qi) = c.g.idx(q.id()) else { return false };
    let who = act_signs_held(c, law, spec, qi, q.signer());
    let mut named = act_signs_held(c, law, spec, t, c.g.row(t).signer());
    for x in recusal_rows(td, c.cs().iter().map(|&i| c.g.row(i))) {
        if let Some(xi) = c.g.idx(x.id()) {
            named.extend(act_signs_held(c, law, spec, xi, x.signer()));
        }
    }
    !who.is_disjoint(&named)
}

/// Whether act `act` (a quarantine marker, a slashing verdict or a takedown notice; any other row: whether it
/// concluded) is in force for reader `own` over `c`. A lone act of a community: concluded and not behind the
/// reader's line; in force by the end rule (`removal_in_force` read for its duty: its signer's standing live, or
/// another duty holder's receipt keeping it); not lifted by the members (a lift counted for the reader, an offer of
/// scope `act` naming it under `moderation_overturn`); a takedown not reversed by a concluded `reconsideration`
/// naming it; a quarantine withhold not lifted by a release in force that names it (a withhold outranks a release
/// whatever their instants); a slashing verdict fires only on a proven ground (`not_proven`: `false`). In an
/// affiliation the act is the body's, over its officers; with one officer it is decided only by a countersign
/// naming it, and a concurrent withdrawal by the acting seat leaves nothing decided (rule 4).
pub fn act_in_force<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    act: &R::Id,
    own: Option<&R::Key>,
) -> bool {
    let Some(i) = c.g.idx(act) else { return false };
    if !c.concluded(i) {
        return false;
    }
    let Some(duty) = lone_act_duty(c.g.row(i).seat_kind()) else { return true };
    lone_act_in_force(c, law, spec, act, own, duty)
}

/// [`act_in_force`] for a lone act read under the duty `duty`, whatever the row's kind: the end rule (E1 to E8), the members' lift, and
/// the rest as for a quarantine, a slashing verdict or a takedown. A moderator's content withhold (a `content_class:{class}` row, CC 4.5.13)
/// is read under `moderate` ([`content_withhold`]). The Python twin is `seat.act_in_force(.., duty)`.
pub fn lone_act_in_force<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    act: &R::Id,
    own: Option<&R::Key>,
    duty: &str,
) -> bool {
    let g = &c.g;
    let Some(i) = g.idx(act) else { return false };
    if !c.concluded(i) {
        return false;
    }
    let r = g.row(i);
    let q = Seats::new(c, law, spec, own);
    if q.stale().contains(&i) {
        return false;
    }
    let Some(obj) = r.obj() else { return false };
    let counts = |j: usize| q.cut().counts(j) && !q.stale().contains(&j);
    let held = |pick: &dyn Fn(&R) -> bool| c.cs().iter().copied().filter(|&j| counts(j) && pick(g.row(j))).collect();
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), i);
    let p = Past::new(g, i, &anc);
    if kind_of(law, &|x: &R::Id| p.get(x), &obj) == Some(CommunityKind::Affiliation) {
        if needs_countersign(&p, law, spec)
            && !decided_over(g, c.cs(), &p, law, spec, true, Some(&|at, k| !act_signs(c, law, spec, at, k).is_empty()))
        {
            return false;
        }
    } else {
        let by: BTreeMap<&R::Id, &R> = g.rows().iter().map(|x| (x.id(), *x)).collect();
        let unseats: Vec<(usize, Option<ObjOf<R>>)> = c
            .cs()
            .iter()
            .copied()
            .filter(|&u| g.row(u).seat_kind() == SeatKind::Unseat && counts(u))
            .map(|u| (u, g.row(u).obj()))
            .collect();
        let cache = MembersAt::<R>::default();
        let now = Seats::build(c, law, spec, own, None, Some(&cache));
        // a release is an END of its withhold (it supersedes it), not a standing act: it is read by the one end
        // reading ([`end_never_revived`]), not by the E rules a standing lone act is read by (live standing, or a
        // receipt): it stands where its author's end has it in its past, and an end concurrent with it cuts it
        let release =
            r.seat_kind() == SeatKind::Quarantine && r.family_param().is_some_and(|s| s.as_ref() == "release");
        if release {
            if end_never_revived(c, law, &by, i, duty, &counts) {
                return false;
            }
        } else if !detection_owner_signs(&p, law, spec)
            && !removal_in_force(c, i, law, spec, &by, &unseats, &now, &cache, &BTreeSet::new(), &BTreeSet::new(), duty)
        {
            // (an owner's notice on a hash match rests on no duty seat, so no end of a seat ends it)
            return false;
        }
        let lifted: Vec<usize> = held(&|x: &R| {
            x.seat_kind() == SeatKind::Offer
                && x.scope().is_some_and(|s| s.as_ref() == "act")
                && the_cite(x) == Some(act)
                && x.conf() == Some(Conf::Group)
        });
        if !lifted.is_empty() {
            return false;
        }
        if r.seat_kind() == SeatKind::TakedownNotice {
            let reversed: Vec<usize> = held(&|x: &R| {
                x.seat_kind() == SeatKind::Reconsideration
                    && the_cite(x) == Some(act)
                    && x.outcome().is_some_and(|o| o.as_ref() == "reversed")
                    && !reviewer_is_author(c, law, spec, x, r)
            });
            if !reversed.is_empty() {
                return false;
            }
        }
    }
    if r.seat_kind() == SeatKind::Quarantine && r.family_param().is_some_and(|s| s.as_ref() == "withhold") {
        let releases: Vec<usize> = c
            .cs()
            .iter()
            .copied()
            .filter(|&j| {
                let x = g.row(j);
                x.seat_kind() == SeatKind::Quarantine
                    && x.family_param().is_some_and(|s| s.as_ref() == "release")
                    && x.target() == Some(act)
            })
            .collect();
        if releases.iter().any(|&j| act_in_force(c, law, spec, g.row(j).id(), own)) {
            return false;
        }
    }
    !(r.seat_kind() == SeatKind::Slashing && r.family_param().is_none_or(|o| o.as_ref() != "proven_rogue"))
}

/// What a `content_class:{class}` flag row is to the item it flags (CC 4.5.13, "A moderator's withhold").
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Withhold {
    /// Not a withhold: the row is no content flag, or it names no head, or its signer holds no `moderate` at the head it names (the
    /// flag of a member with no such duty is the proposal that opens a window), or it has not concluded.
    No,
    /// A withhold that stands: a lone act of a `moderate` holder, in force by the end rule (E1 to E8), not lifted.
    Stands,
    /// A withhold the members lifted (`moderation_overturn`): it no longer holds the item, which stays consent-gated.
    Lifted,
    /// A withhold out of force: after an end of its signer's `moderate` seat no clean receipt by another holder keeps it, or the seat's
    /// end is in its past.
    Out,
}

/// Whether the content flag `flag` is a withhold, and where it stands ([`Withhold`]): the row names a head and its signer (a person, from any
/// live device) holds `moderate` over its room at that head; it is then a lone act of that duty and reads as slash, takedown and quarantine do
/// ([`lone_act_in_force`], E1 to E8: "No carve-out"), and the members' lift of it is the policy row `moderation_overturn`. The signer's own
/// withdrawal ends it too; that is read by the caller ([`crate::moderation::item_state`]). `seat.act_in_force(.., duty="moderate")`.
pub fn content_withhold<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    flag: &R::Id,
    own: Option<&R::Key>,
) -> Withhold {
    let g = &c.g;
    let Some(i) = g.idx(flag) else { return Withhold::No };
    let r = g.row(i);
    let (Some(obj), false) = (r.obj(), r.head().is_empty()) else { return Withhold::No };
    if !c.concluded(i) || !r.content_flag() || !held_at_head(c, law, spec, i, &obj, "moderate") {
        return Withhold::No;
    }
    let q = Seats::new(c, law, spec, own);
    if !lifts_of(c, &q, flag).is_empty() {
        Withhold::Lifted
    } else if lone_act_in_force(c, law, spec, flag, own, "moderate") {
        Withhold::Stands
    } else {
        Withhold::Out
    }
}

/// Whether the signer of row `i` (a person, from any live device) held `duty` over `obj` at the head the row names. A row that names no head: no.
pub(crate) fn held_at_head<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    i: usize,
    obj: &ObjOf<R>,
    duty: &str,
) -> bool {
    let r = c.g.row(i);
    if r.head().is_empty() {
        return false;
    }
    let anc: Vec<usize> = in_past_of(&c.g, c.cs().iter().copied(), i);
    let p = Past::new(&c.g, i, &anc);
    holder_or_deputy(&p, law, spec, r, obj, r.head(), duty, None)
}

/// The members' lifts of the act `flag` among the concluded rows (`moderation_overturn`: a counted offer of scope `act` citing it), by index,
/// read through the seat reading `q` ([`Seats`]). The one reading [`content_withhold`] and [`crate::moderation::withhold_reading`] share.
/// `seat.py` `content_withhold`'s `lifted`.
pub fn lifts_of<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, q: &Seats<'_, '_, R, S>, flag: &R::Id) -> Vec<usize> {
    c.cs()
        .iter()
        .copied()
        .filter(|&j| {
            let x = c.g.row(j);
            q.cut().counts(j)
                && !q.stale().contains(&j)
                && x.seat_kind() == SeatKind::Offer
                && x.scope().is_some_and(|s| s.as_ref() == "act")
                && the_cite(x) == Some(flag)
                && x.conf() == Some(Conf::Group)
        })
        .collect()
}

/// The persons reading over `obj` among the concluded rows, built ONCE for the questions [`same_person`] answers (the reading is the cost, not the
/// question).
pub fn persons_over<'a, R: SeatRow + 'a, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Persons<'a, R> {
    let rows: Vec<&'a R> = c.cs().iter().map(|&i| c.g.row(i)).collect();
    // (a key the room has seated as a machine is itself there, [`Persons::of_row`]: it lays down no moderator's act as the person
    // whose list names it)
    Persons::of_row(&rows, law, spec, obj, None, None)
}

/// Keys `a` and `b` are one person in `pp` ([`persons_over`]): by the list, as a base reads them ([`Persons::member`]), and a key the
/// room has seated as a machine as itself (`Persons::of_row`), so that it lays down no moderator's act as the person whose list
/// names it. `moderation.py` `same_person`.
pub fn same_person<R: SeatRow>(pp: &Persons<'_, R>, a: &R::Key, b: &R::Key) -> bool {
    if a == b {
        return true;
    }
    pp.acts_as(a) == pp.acts_as(b)
}

/// The key whose `moderate` seat over `obj` the lone act `act` (by index: a withhold, an approve-to-keep) stands on: its signer's own where that
/// key holds the duty at the heads the act names, else the key the signer speaks for that holds it there (a moderator's act is its person's from
/// any live device). What [`seat_ends`] and [`row_counts`] are asked about. `moderation.py` `seat_key`.
pub fn seat_key<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    act: usize,
    obj: &ObjOf<R>,
) -> R::Key {
    let r = c.g.row(act);
    let anc: Vec<usize> = in_past_of(&c.g, c.cs().iter().copied(), act);
    let holds = members_at(&Past::new(&c.g, act, &anc), law, spec, obj, r.head(), "moderate");
    if holds.contains(r.signer()) {
        return r.signer().clone();
    }
    act_signs_held(c, law, spec, act, r.signer())
        .into_iter()
        .find(|k| holds.contains(k))
        .unwrap_or_else(|| r.signer().clone())
}

/// The withdrawal `r` is the lay-down, by the person of `key`, of a seat of theirs over `obj` that carries `moderate` (the duty or the member
/// seat): signed by any device of the person, of an offer (or the founding row) that seats a key of theirs, or of an acceptance one of their keys
/// signed. It ends the person's seat whichever device signed it and whichever of their keys it seats, as [`lone_act_in_force`] reads it.
/// `moderation.py` `lays_down`.
fn lays_down<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, pp: &Persons<'_, R>, r: &R, key: &R::Key, obj: &ObjOf<R>) -> bool {
    if r.seat_kind() != SeatKind::Withdraw || !same_person(pp, r.signer(), key) {
        return false;
    }
    let Some(t) = r.target().and_then(|t| by.get(t)).copied() else { return false };
    if !end_scope(by, r).is_some_and(|s| matches!(s.as_ref(), "moderate" | "duty" | "member")) {
        return false;
    }
    match t.seat_kind() {
        SeatKind::Accept => {
            let o = match t.of() {
                Some(of) => by.get(of).copied(),
                None => Some(t),
            };
            o.is_some_and(|o| o.obj().as_ref() == Some(obj)) && same_person(pp, t.signer(), key)
        }
        SeatKind::Offer => t.obj().as_ref() == Some(obj) && t.to().iter().any(|k| same_person(pp, k, key)),
        _ => false,
    }
}

/// The held rows (by index) that end the `moderate` seat of the key `key` ([`seat_key`]) over `obj`, read from what the seat lane reads as an end
/// (`ends_of`: a counted unseat of the duty or of the member seat ends the seat of the key it NAMES) and what a person ends themselves, which is
/// the person's from any device ([`same_person`]): the resignation, and a lay-down of a seat of theirs. Only ends that count for the reader
/// are read (`cut().counts`, not stale): a recall that is contested, cut or behind the reader's line ends nothing. Whose seat ended is the seat
/// lane's answer, never a person comparison of a named key. `moderation.py` `seat_ends`.
pub fn seat_ends<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    q: &Seats<'_, '_, R, S>,
    pp: &Persons<'_, R>,
    key: &R::Key,
    obj: &ObjOf<R>,
) -> Vec<usize> {
    let by: BTreeMap<&R::Id, &R> = c.cs().iter().map(|&i| (c.g.row(i).id(), c.g.row(i))).collect();
    c.cs()
        .iter()
        .copied()
        .filter(|&i| {
            if !q.cut().counts(i) || q.stale().contains(&i) {
                return false;
            }
            let r = c.g.row(i);
            let resigns = r.seat_kind() == SeatKind::Withdraw
                && r.target().is_none()
                && r.resigns()
                && r.obj().as_ref() == Some(obj)
                && same_person(pp, r.signer(), key);
            resigns
                || ends_of(Some(law), &by, r).iter().any(|(k, sc, o)| {
                    o.as_ref() == Some(obj)
                        && matches!(*sc, Some("moderate") | Some("duty") | Some("member"))
                        && *k == key
                })
                || lays_down(&by, pp, r, key, obj)
        })
        .collect()
}

/// Whether row `x` (index) COUNTS, read for the seat of `key` (the one the act stands on, [`seat_key`]: for a withdrawal, the withhold's), at this reader (CC 4.5.13, "A moderator's withhold"; `REPORTS.md` R1 and R4): unless (a) an end
/// of its signer's seat is in its own past and no later seating of the key in `moderate` stands after it there (a moderator recalled and seated
/// again counts again), or (c) a seat end is held, the row is not in that end's past, and no row the READER signed (any device of its person) has
/// the row in its past and not the end. No arrival order and no instant is read. `moderation.py` `row_counts`.
#[allow(clippy::too_many_arguments)]
pub fn row_counts<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    q: &Seats<'_, '_, R, S>,
    pp: &Persons<'_, R>,
    x: usize,
    key: &R::Key,
    obj: &ObjOf<R>,
    own: Option<&R::Key>,
) -> bool {
    let ends = seat_ends(c, law, q, pp, key, obj);
    let anc: Vec<usize> = in_past_of(&c.g, c.cs().iter().copied(), x);
    let p = Past::new(&c.g, x, &anc);
    let seats = |m: &R| m.scope().is_some_and(|s| matches!(s.as_ref(), "moderate" | "duty"));
    if ends.iter().any(|&e| c.g.in_past(e, x) && !seated_after(&p, obj, key, c.g.row(e).id(), seats)) {
        return false;
    }
    // (an end in the row's own past is settled above: the key was seated again after it)
    ends.iter().all(|&e| {
        c.g.in_past(e, x)
            || c.g.in_past(x, e)
            || c.cs().iter().any(|&y| {
                own.is_some_and(|o| same_person(pp, c.g.row(y).signer(), o)) && c.g.in_past(x, y) && !c.g.in_past(e, y)
            })
    })
}

/// The newest versions of `obj`'s record among `p`'s rows (its counted changes of scope `record`), or its founding
/// row where there is none. Each version is a whole record.
pub(crate) fn record_versions<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Vec<&'a R> {
    let Obj::Row(f) = obj else { return Vec::new() };
    let Some(g) = p.get(f).filter(|g| founding(*g)) else { return Vec::new() };
    let vs: Vec<&'a R> = p
        .rows()
        .filter(|q| {
            q.seat_kind() == SeatKind::Offer
                && q.conf() == Some(Conf::Group)
                && q.obj().as_ref() == Some(obj)
                && q.scope().is_some_and(|s| s.as_ref() == "record")
                && in_force_change(p, law, spec, q)
        })
        .collect();
    if vs.is_empty() {
        return alloc::vec![g];
    }
    vs.iter().copied().filter(|q| !vs.iter().any(|x| x.id() != q.id() && p.past(q.id(), x.id()))).collect()
}

/// A field of `obj`'s record in force among `p`'s rows: the one value its newest versions agree on, or `None`
/// where they disagree or state none.
fn record_value<'a, R: SeatRow, S: CutSpec<R>, T: PartialEq + ?Sized + 'a>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    field: impl Fn(&'a R) -> Option<&'a T>,
) -> Option<&'a T> {
    let vs = record_versions(p, law, spec, obj);
    let first = field(*vs.first()?);
    vs.iter().all(|v| field(*v) == first).then_some(first).flatten()
}

/// A change `q` of a record read among `p`'s rows (a row's concluded past): a one-officer affiliation's change is in
/// force there only once decided there: a countersign naming it is among those rows, with no withdrawal of it by its
/// acting seat there that does not have the countersign in its past (rule 4), and no end of the countersigner's
/// overseer seat there that does not have it in its past ([`overseer_cut`]).
fn in_force_change<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S, q: &R) -> bool {
    let g = p.graph();
    let Some(qi) = g.idx(q.id()) else { return true };
    let anc: Vec<usize> = in_past_of(g, p.ancestors().iter().copied(), qi);
    let pq = Past::new(g, qi, &anc);
    if !needs_countersign(&pq, law, spec) {
        return true;
    }
    let rows: Vec<usize> = p.rows().filter_map(|x| g.idx(x.id())).collect();
    decided_over(g, &rows, &pq, law, spec, false, None)
}

/// An affiliation's deciding seats at `heads`: its officers (CC 4.4.3.12), the members whose seat carries the
/// officer role there ([`OFFICER`]). A member with no role is subject to the body's power and no voice (a charter
/// granting one is not read).
fn deciding_seats<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
) -> BTreeSet<R::Key> {
    members_at_with(p, law, spec, obj, heads, OFFICER, None)
}

/// The Constitution's `admitted` for a removal from an affiliation (formal/affiliation/Affiliation.lean): the body's
/// own signature (every voice a deciding seat, at least one); with one deciding seat the act stands as a proposal (it
/// concludes, and is in force only where a countersign names it: [`Seats`]); with two or more, two voices at least,
/// the member removed not counted.
/// The one reading of an affiliation's two paths (the Constitution's ruling), wherever the acts row's choice
/// `affiliation_member_action|cosigned_act, row` is read: a removal and the lone acts ([`affiliation_count`]), a
/// change of the record, a dissolution, a license seat ([`policy_in_force`]), an accepted trust edge
/// ([`affiliation_path_at`], `trust_rows`). `affiliation_member_action` is the one-officer countersigned path, its
/// voices exactly one officer and the eligible outside voice on the act's row (G15), so a body of two officers or
/// more does not meet it; `cosigned_act` is the officers under the declared protocol, the path of two officers or
/// more. The officers are counted BY PERSON, at the act's own heads over its own object (an edge's: its body).
/// `true` where `p.row()` states neither path.
fn affiliation_path<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let word = r.policy().map(|w| w.as_ref());
    if !matches!(word, Some("affiliation_member_action" | "cosigned_act")) {
        return true;
    }
    let Some(obj) = act_obj(r) else { return true };
    if kind_of(law, &|i: &R::Id| p.get(i), &obj) != Some(CommunityKind::Affiliation) {
        return true;
    }
    let n = officers(p, law, spec, &obj).base(&deciding_seats(p, law, spec, &obj, &act_heads(p, law, &obj))).len();
    if word == Some("affiliation_member_action") {
        n == 1
    } else {
        n >= 2
    }
}

/// `affiliation_path` for row `i` of the set `seats` is built on, read over that row's own past.
pub fn affiliation_path_at<R: SeatRow, S: CutSpec<R>>(seats: &Seats<'_, '_, R, S>, i: usize) -> bool {
    let c = seats.c();
    let g = &c.g;
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), i);
    affiliation_path(&Past::new(g, i, &anc), seats.law(), seats.spec())
}

fn affiliation_count<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    // the path the row states, before the officers are read
    if !affiliation_path(p, law, spec) {
        return false;
    }
    let Some(obj) = r.obj() else { return false };
    let seats = deciding_seats(p, law, spec, &obj, r.head());
    let vs = voices(r, p);
    let pp = officers(p, law, spec, &obj);
    // the officers' voices, by person
    if !vs.iter().any(|k| officer_key(&pp, &seats, k)) {
        return false;
    }
    if pp.base(&seats).len() == 1 {
        // the officer's voice, and any outside voice on the row an eligible countersigner (G15): its decision
        let cs = countersigners(p, law, spec);
        return vs.iter().all(|k| officer_key(&pp, &seats, k) || cs.contains(k));
    }
    if !vs.iter().all(|k| officer_key(&pp, &seats, k)) {
        return false;
    }
    let targets: Vec<R::Key> = act_targets(r, &|i: &R::Id| p.get(i)).into_iter().collect();
    pp.count(&seats, &vs, None, &targets).1.len() >= 2
}

/// A counted act of an affiliation that needs the countersign while the body has ONE officer (the Constitution's
/// ruling on item 8): every counted act but the admission of a member, so the four acts against a member, an
/// officer's appointment or removal, a change of the record (the official, overseen_by, the protocol, the licence
/// classes; a dissolution), a license seat's conferral or withdrawal. An officer's own lay-down is no counted act and
/// needs none.
fn affiliation_act<'r, R: SeatRow + 'r>(law: &SeatLaw, get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &R) -> bool {
    // an onward trust edge it signs
    if let Some(b) = r.edge_body() {
        return kind_of(law, get, &b) == Some(CommunityKind::Affiliation);
    }
    if r.obj().is_none_or(|obj| kind_of(law, get, &obj) != Some(CommunityKind::Affiliation)) {
        return false;
    }
    if lone_act_duty(r.seat_kind()).is_some() {
        return true;
    }
    let k = r.seat_kind();
    if !matches!(k, SeatKind::Offer | SeatKind::Unseat) || r.conf() != Some(Conf::Group) {
        return false;
    }
    let admission = k == SeatKind::Offer
        && r.scope().is_some_and(|s| s.as_ref() == "member")
        && role_of(r).is_none_or(|x| x.as_ref() != OFFICER);
    !admission
}

// ---- THE re-count on growth (the DRY item; r81 B2 generalised to every conferral, attack-r's r95 f2/f5) -----------

/// A change of group `o`'s body: a counted act over it (`Conf::Group`, naming its head), or a single key's own or
/// conferred offer of a seat over it other than a roster seat (a lone conferral of a duty, an officer or license seat).
pub(crate) fn body_change<R: SeatRow>(q: &R, o: &ObjOf<R>) -> bool {
    if !matches!(q.seat_kind(), SeatKind::Offer | SeatKind::Unseat) || q.obj().as_ref() != Some(o) || founding(q) {
        return false;
    }
    match q.conf() {
        Some(Conf::Group) => !q.head().is_empty(),
        Some(Conf::Own) | Some(Conf::Seat) => q.scope().is_none_or(|s| !roster_word(s.as_ref())),
        _ => false,
    }
}

/// The role a row states, as the seat rule reads it: the ONE reading of [`SeatRow::role`]. `role: member` on a row of
/// scope `member` is no role (the role equals the scope: Server's invite states it), so it reads as `None`, on a
/// proposal, an acceptance's widening and every other row alike. Any other stated role is read as stated.
pub(crate) fn role_of<R: SeatRow>(r: &R) -> Option<&R::Word> {
    r.role().filter(|x| !(x.as_ref() == "member" && r.scope().is_some_and(|s| s.as_ref() == "member")))
}

/// The standing a seat of scope `sc` over `o` gives: `duty` for any duty (a holder of any one duty is a duty holder),
/// or the scope itself.
pub(crate) fn scope_class<R: SeatRow>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    o: &ObjOf<R>,
    sc: Option<&str>,
) -> Option<String> {
    let sc = sc?;
    let head = sc.split(':').next().unwrap_or(sc);
    let declared = match o {
        Obj::Row(i) => c.g.idx(i).is_some_and(|x| record_duties(c.g.row(x)).contains(&head)),
        Obj::Key(_) => false,
    };
    let community = matches!(o, Obj::Row(i) if c.g.idx(i).is_some_and(|x| founding(c.g.row(x))));
    if sc == "duty" || law.duties.iter().any(|d| d == head) || (community && head == "moderate") || declared {
        return Some(String::from("duty"));
    }
    Some(String::from(sc))
}

/// The rows that GROW group `o`'s body among the concluded rows of `c`: its changes that seat ([`body_change`], an
/// offer) and the acceptances completing them (a one-officer body's countersign is a voice on the act's own row, G15).
/// An end is no growth: the end rule reads it.
pub(crate) fn growth_of<R: SeatRow>(c: &Concluded<'_, R>, o: &ObjOf<R>) -> Vec<usize> {
    let grows = |q: &R| q.seat_kind() == SeatKind::Offer && body_change(q, o);
    c.cs()
        .iter()
        .copied()
        .filter(|&x| {
            let q = c.g.row(x);
            grows(q)
                || (q.seat_kind() == SeatKind::Accept
                    && q.of().and_then(|i| c.g.idx(i)).is_some_and(|i| grows(c.g.row(i))))
        })
        .collect()
}

/// One key's concurrent lone conferrals over one group are one batch, each read at the head it names (the
/// Constitution's ruling, stated once for every seat a lone key may confer: a duty, an officer or license seat, any
/// seat that is no roster seat): growth row `x` (or the offer it accepts) and act `q`, both a single key's own or
/// conferred offer over `o` by the same key, are not growth against each other. So a verdict never turns on how many
/// such rows there are, and the re-count does not nest once per row. Growth by another signer, a counted act, and the
/// signers' own later row re-count it as before.
pub(crate) fn one_batch<R: SeatRow>(c: &Concluded<'_, R>, q: usize, x: usize) -> bool {
    let xr = c.g.row(x);
    let off = if xr.seat_kind() == SeatKind::Accept {
        match xr.of().and_then(|i| c.g.idx(i)) {
            Some(i) => c.g.row(i),
            None => return false,
        }
    } else {
        xr
    };
    let lone = |r: &R| r.seat_kind() == SeatKind::Offer && matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat));
    let qr = c.g.row(q);
    lone(qr) && lone(off) && off.signer() == qr.signer()
}

/// The growth of `o`'s body the reader holds concurrent with row `q` (neither in the other's past), none in `void`.
pub(crate) fn concurrent_growth<R: SeatRow>(
    c: &Concluded<'_, R>,
    _law: &SeatLaw,
    q: usize,
    o: &ObjOf<R>,
    void: &BTreeSet<usize>,
) -> Vec<usize> {
    growth_of(c, o)
        .into_iter()
        .filter(|&x| {
            // (an acceptance of a void offer is void growth too: it completes nothing)
            let xr = c.g.row(x);
            let of_void = xr.of().and_then(|i| c.g.idx(i)).is_some_and(|i| void.contains(&i));
            x != q
                && !void.contains(&x)
                && !of_void
                && !behind_act(c, x, q)
                && !c.g.ancestors(q).has(x)
                && !c.g.ancestors(x).has(q)
                && !one_batch(c, q, x)
        })
        .collect()
}

/// Act `q` is behind the heads `later` (a later row's): every head `q` names is in the past of `later`, and `later`
/// names a head `q`'s line has not reached.
fn behind_heads<R: SeatRow>(c: &Concluded<'_, R>, q: usize, later: &[usize]) -> bool {
    let g = &c.g;
    let hq: Vec<usize> = g.row(q).head().iter().filter_map(|h| g.idx(h)).collect();
    if hq.is_empty() || !hq.iter().all(|&h| later.iter().any(|&l| l == h || g.ancestors(l).has(h))) {
        return false;
    }
    !later.iter().all(|&l| hq.iter().any(|&a| a == l || g.ancestors(a).has(l)))
}

/// Growth row `x` (or the offer it accepts) is BEHIND act `q`: every head it names is in `q`'s own past, and `q`
/// names a head `x`'s line has not reached (a row written at an older head than `q`'s, from the old past). It is no
/// growth against `q`: `q` was counted at a newer head, and the row from behind it is the one re-counted (the
/// Constitution's ruling on the batch, r98; an acceptance of an offer in `q`'s past among it, r97 A1).
fn behind_act<R: SeatRow>(c: &Concluded<'_, R>, x: usize, q: usize) -> bool {
    let g = &c.g;
    let xr = g.row(x);
    let off = if xr.seat_kind() == SeatKind::Accept {
        match xr.of().and_then(|i| g.idx(i)) {
            Some(i) => g.row(i),
            None => return false,
        }
    } else {
        xr
    };
    let hx: Vec<usize> = off.head().iter().filter_map(|h| g.idx(h)).collect();
    let hq: Vec<usize> = g.row(q).head().iter().filter_map(|h| g.idx(h)).collect();
    if hx.is_empty() || hq.is_empty() || !hx.iter().all(|&h| g.ancestors(q).has(h)) {
        return false;
    }
    !hq.iter().all(|&h| hx.iter().any(|&a| a == h || g.ancestors(a).has(h)))
}

/// The growth of the DECIDING body of counted act `q` (the body it is counted over, [`SeatRow::counted`]) the reader
/// holds concurrent with it: the concurrent growth that seats a key in that body (by the standing it gives: a duty for
/// any duty; an officer by the officer role; a founder by the founder role), no change of the record (a protocol's or
/// the record's own change has its own fold), and no conferral of a duty by the same deciding voices beside a duty
/// conferral (a holder's, or the same holders', concurrent conferrals of duties are one batch, as the tips fold reads
/// them).
pub(crate) fn deciding_growth<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    q: usize,
    o: &ObjOf<R>,
    void: &BTreeSet<usize>,
) -> Vec<usize> {
    let g = &c.g;
    let qr = g.row(q);
    // the bodies q sits on: its own, and a union row's (CC 4.5.13) both the duty holders' and the members'
    let bodies = line_bodies(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), qr);
    let body = bodies[0];
    let cls = |sc: Option<&str>| scope_class(c, law, o, sc);
    let offer_of = |x: usize| {
        let xr = g.row(x);
        if xr.seat_kind() == SeatKind::Accept {
            xr.of().and_then(|i| g.idx(i)).map(|i| g.row(i))
        } else {
            Some(xr)
        }
    };
    let seats_body = |x: &R| {
        let sc = x.scope().map(|w| w.as_ref());
        if sc == Some("record") {
            return false;
        }
        let role = role_of(x).map(|w| w.as_ref());
        match body {
            OFFICER => role == Some(OFFICER) || sc == Some(OFFICER),
            "founder" => role == Some("founder") || sc == Some("founder"),
            _ => bodies.iter().any(|b| cls(sc) == cls(Some(b))),
        }
    };
    // its deciding voices: the signers WITH STANDING at its heads (members, founders, officers there), not the seated keys'
    // own yes: a stranger's signature on a row is no voice of its batch
    let signed = |x: &R| -> BTreeSet<R::Key> { signers(x).into_iter().filter(|k| !x.to().contains(k)).collect() };
    let standing = |x: &R| -> BTreeSet<R::Key> {
        let raw = signed(x);
        let (Some(xi), Some(ob)) = (g.idx(x.id()), x.obj()) else { return raw };
        if x.head().is_empty() {
            return raw;
        }
        let anc = in_past_of(g, c.cs().iter().copied(), xi);
        let p = Past::new(g, xi, &anc);
        let mut st: BTreeSet<R::Key> = BTreeSet::new();
        for sc in ["member", "founder", OFFICER] {
            st.extend(members_at(&p, law, spec, &ob, x.head(), sc));
        }
        let got: BTreeSet<R::Key> = raw.intersection(&st).cloned().collect();
        if got.is_empty() {
            raw
        } else {
            got
        }
    };
    let own = |x: &R| -> BTreeSet<R::Key> { standing(x) };
    let duty = |x: &R| cls(x.scope().map(|w| w.as_ref())).as_deref() == Some("duty");
    // one batch: the same deciding voices' duty conferrals (the lead's ruling on r97 B4/B5); one at a later head is
    // no batch with one behind it: the row from behind is re-counted against its signers' own later change
    // and one body's concurrent COUNTED changes (offer, `Conf::Group`, stating a head) by the same deciding voices at
    // the SAME head set, of the same seat of the same body, are one batch, each read at the head it names (the
    // Constitution's ruling, 2026-12-01, CC 2.7.7 and 2.7.8: the lone-conferral batch carried to counted changes of
    // the roster itself); a different voice set or a different head is no batch
    let counted_change =
        |x: &R| x.seat_kind() == SeatKind::Offer && x.conf() == Some(Conf::Group) && !x.head().is_empty();
    let head_set = |x: &R| -> BTreeSet<R::Id> { x.head().iter().cloned().collect() };
    let same_batch = |x: &R| {
        (duty(qr) && duty(x) && own(x) == own(qr))
            || (counted_change(qr)
                && counted_change(x)
                && own(x) == own(qr)
                && x.obj() == qr.obj()
                && cls(x.scope().map(|w| w.as_ref())) == cls(qr.scope().map(|w| w.as_ref()))
                && head_set(x) == head_set(qr))
    };
    concurrent_growth(c, law, q, o, void)
        .into_iter()
        .filter(|&x| offer_of(x).is_some_and(|xr| seats_body(xr) && !same_batch(xr)))
        .collect()
}

/// The rows `q`'s authority over `o` is re-counted over: its own past, with the concurrent growth the reader holds
/// and their pasts (the body at the newest counted changes the reader holds).
pub(crate) fn with_growth<R: SeatRow>(c: &Concluded<'_, R>, q: usize, growth: &[usize]) -> Vec<usize> {
    let qa = c.g.ancestors(q);
    (0..c.g.len()).filter(|&j| qa.has(j) || growth.iter().any(|&x| x == j || c.g.ancestors(x).has(j))).collect()
}

/// The grown rows with the ends the reader holds (r97 V1, V2): every concluded end of a seat over `o` ([`ends_of`])
/// not in `void` that does not have `q` in its past (an end after `q` cuts nothing of it), with its past, read by the
/// count's own end reading over these rows.
fn with_growth_ends<R: SeatRow>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    q: usize,
    o: &ObjOf<R>,
    void: &BTreeSet<usize>,
    mut rows: Vec<usize>,
) -> Vec<usize> {
    let by: BTreeMap<&R::Id, &R> = c.g.rows().iter().map(|x| (x.id(), *x)).collect();
    for &e in c.cs() {
        if void.contains(&e) || c.g.ancestors(e).has(q) || rows.contains(&e) {
            continue;
        }
        if ends_of(Some(law), &by, c.g.row(e)).iter().any(|(_, _, ob)| ob.as_ref() == Some(o)) {
            rows.extend((0..c.g.len()).filter(|&j| j == e || c.g.ancestors(e).has(j)));
        }
    }
    rows.sort_unstable();
    rows.dedup();
    rows
}

/// THE re-count on growth (one reading for the seat walk and the trust walk): act `q` over group `o`, CONCURRENT with
/// growth of `o`'s body the reader holds ([`concurrent_growth`]), still holds over the grown body: over its own past
/// with that growth and their pasts ([`with_growth`]), at the newest counted changes there. `true` where no growth
/// is concurrent with it (an act the growth has in its past stands as made).
/// - a lone conferral (a single key's own or conferred offer): by the one gate ([`authority_gate_at`]);
/// - a counted conferral (`Conf::Group`): its count met again at the newest counted changes among the grown rows. An
///   election's seating (C1 to C5) and a lift are read by their own counts, not here;
/// - any other act: `other` on the grown rows where the caller gives one (the trust walk's edge), else it stands.
pub(crate) fn recount_on_growth<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    q: usize,
    o: &ObjOf<R>,
    void: &BTreeSet<usize>,
    other: Option<&dyn Fn(&[usize]) -> bool>,
) -> bool {
    recount_on_growth_c(c, law, spec, q, o, void, other, None)
}

/// [`recount_on_growth`], its lone gate's answers kept in `cache`'s [`MembersAt::regates`]: a Seats build re-counts
/// its conferrals, and each re-count's gate builds Seats over the grown rows, so without one memo for every level
/// the builds are exponential in the depth of a chain of lone conferrals. Only that memo is shared: the re-count
/// reads none of `cache`'s reading state, and its own builds keep their own [`MembersAt::gates`].
#[allow(clippy::too_many_arguments)]
fn recount_on_growth_c<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    q: usize,
    o: &ObjOf<R>,
    void: &BTreeSet<usize>,
    other: Option<&dyn Fn(&[usize]) -> bool>,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let g = &c.g;
    // a person's device list and a voice's list of room keys: no row gives way because its signer signed something newer
    // elsewhere (D16); two changes at one head, each with its own majority, are both in (D11)
    if is_self_kind(kind_of(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), o)) {
        return true;
    }
    let r = g.row(q);
    let lone = r.seat_kind() == SeatKind::Offer && matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat));
    let counted = r.seat_kind() == SeatKind::Offer && r.conf() == Some(Conf::Group) && !r.head().is_empty();
    let mut growth =
        if counted { deciding_growth(c, law, spec, q, o, void) } else { concurrent_growth(c, law, q, o, void) };
    // and an act from BEHIND its signers' own later counted change the reader holds (its heads strictly in that
    // change's past, it not in it, one of its deciding voices among the change's signers, no change of the record):
    // re-counted at the newest counted changes, whatever that change confers (the Constitution's batch ruling; r99)
    {
        let mine: BTreeSet<R::Key> = signers(r).into_iter().filter(|k| !r.to().contains(k)).collect();
        let room = match o {
            Obj::Row(i) => g.idx(i).map(|x| record_duties(g.row(x))),
            Obj::Key(_) => None,
        };
        for &x in c.cs() {
            let xr = g.row(x);
            if x == q || void.contains(&x) || growth.contains(&x) || g.ancestors(x).has(q) {
                continue;
            }
            // ANY held row the signers signed on the room after q's heads (a vote, an admission, an acknowledgement,
            // a message naming a later head: the Constitution's rule 2), its heads the ones it names, or the changes
            // over the room among the rows it names
            if xr.scope().is_some_and(|s| s.as_ref() == "record") {
                continue;
            }
            // (a withdrawal of an offer that seats a key in a self roster ends no seat, and is still a row its signer
            // signed: it is read here as any other row; the Constitution's ruling of 2026-12-18)
            // (the named changes are read only where the row is not on the room by its own object, or states no head:
            // a row of another room is rejected by the cheap tests first, and the answer is the same)
            let named = || -> Vec<usize> {
                xr.names()
                    .iter()
                    .filter_map(|n| g.idx(n))
                    .filter(|&n| change(law, g.row(n), o, room.as_deref(), &|i: &R::Id| g.idx(i).map(|x| g.row(x))))
                    .collect()
            };
            let direct = xr.obj().as_ref() == Some(o) || xr.room().as_ref() == Some(o);
            let named_changes = if direct && !xr.head().is_empty() { Vec::new() } else { named() };
            if !direct && named_changes.is_empty() {
                continue;
            }
            let later: Vec<usize> =
                if xr.head().is_empty() { named_changes } else { xr.head().iter().filter_map(|h| g.idx(h)).collect() };
            if later.is_empty() || !behind_heads(c, q, &later) {
                continue;
            }
            // (a change built on a row from behind q is no change ahead of q: it merges the stale line, r99 k3)
            let stale_line = c
                .cs()
                .iter()
                .copied()
                .any(|y| y != q && g.ancestors(x).has(y) && !g.ancestors(q).has(y) && behind_act(c, y, q));
            if signers(xr).iter().any(|k| mine.contains(k)) && !stale_line {
                growth.push(x);
            }
        }
    }
    if growth.is_empty() {
        return true;
    }
    let idx: Vec<usize> = with_growth_ends(c, law, q, o, void, with_growth(c, q, &growth))
        .into_iter()
        .filter(|&j| j != q && c.concluded(j))
        .collect();
    if !lone && !counted {
        return other.is_none_or(|f| f(idx.as_slice()));
    }
    let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    if counted && (is_election(law, r) || matches!(act_of(law, &get, r), Some((Act::Lift, _, _)))) {
        return true;
    }
    // the grown rows, with `q` read last over them
    // in id order, so the same rows always build the same graph whichever parent graph they are read from (the
    // re-counts' gate memo is kept per row set, [`MembersAt::regates`])
    let mut rows = idx.clone();
    rows.sort_by(|&a, &b| g.row(a).id().cmp(g.row(b).id()));
    rows.push(q);
    let sub = g.sub(rows.iter().map(|&j| g.row(j)));
    let with = Concluded::with(sub, Some(rows.iter().map(|&j| c.concluded(j) || j == q).collect()));
    let last = with.g.len() - 1;
    let pp: Vec<usize> = with.cs().iter().copied().filter(|&j| j != last).collect();
    let past = Past::new(&with.g, last, &pp);
    // a fresh reading state, carrying the re-counts' gate memo of the builds above
    let mut local = MembersAt::<R>::default();
    if let Some(c) = cache {
        local.regates = Rc::clone(&c.regates);
        local.lone = c.lone.clone();
    }
    if lone {
        return authority_gate_at_c(law, spec, &past, Some(&local));
    }
    // the count at the newest counted changes over `o` among the grown rows. Its answer is a function of the
    // conferral and exactly these rows (the graph is built from them in id order, `q` last; the reading state is
    // fresh and `recount_heads` is read off the rows), so it is kept as the lone gate's is, in `regates` under the
    // same key (a row is lone or counted, never both: the keys never meet). Without it every Seats build re-ran the
    // whole count of each counted change it held, each count building Seats over its own past again: the cost grew
    // with the changes held, whatever room they were on, and exponentially with their nesting.
    let mut ids: Vec<R::Id> = rows.iter().map(|&j| g.row(j).id().clone()).collect();
    ids.sort();
    let key = (r.id().clone(), ids);
    let kept = local.regates.borrow().get(&key).copied();
    if let Some(m) = kept {
        return m;
    }
    *local.recount_heads.borrow_mut() = Some(act_heads_over(&past, law, o));
    let m = count_met(&past, law, spec, Some(&local));
    local.regates.borrow_mut().insert(key, m);
    m
}

/// The affiliation a counted act is of: its `obj`, or for an onward trust edge its [`SeatRow::edge_body`].
fn act_obj<R: SeatRow>(r: &R) -> Option<ObjOf<R>> {
    r.edge_body().or_else(|| r.obj())
}

/// The heads an act's deciding seats are read at (its own past `p`): those it states, or (an edge, which states
/// none) the newest counted changes over `obj` in `p`, or its founding row where there is none.
fn act_heads<R: SeatRow>(p: &Past<'_, '_, R>, law: &SeatLaw, obj: &ObjOf<R>) -> Vec<R::Id> {
    let u = p.row();
    if !u.head().is_empty() {
        return u.head().to_vec();
    }
    act_heads_over(p, law, obj)
}

/// `u` (a concluded counted act of an affiliation, [`affiliation_act`], read over its own past `p`) has one deciding
/// seat: a proposal until countersigned.
fn needs_countersign<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let u = p.row();
    if !affiliation_act(law, &|i: &R::Id| p.get(i), u) {
        return false;
    }
    let Some(obj) = act_obj(u) else { return false };
    let seats = deciding_seats(p, law, spec, &obj, &act_heads(p, law, &obj));
    // officers are counted by person: two keys of one person in the roster are one officer
    officers(p, law, spec, &obj).base(&seats).len() == 1
}

/// The persons over `p`'s rows for a count over the affiliation `obj`: its officers are counted by person (ruled on
/// CIRISConstitution#224, as every count), so another live key of an officer's person is that officer.
fn officers<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    p: &Past<'_, 'r, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Persons<'r, R> {
    let rows: Vec<&'r R> = p.rows().collect();
    Persons::of_row(&rows, law, spec, obj, Some(p.row()), None)
}

/// Key `k` is one of the officers' keys, by person: a key of the deciding `seats`, or another live key of an
/// officer's person (its own device). The person is read over the act's own past, as every count reads it: a verdict
/// for a presented row is fixed by its past, so a binding concurrent with the act, or written after it, does not make
/// an outside voice the officer's own (the unlinked-keys residual, stated once).
fn officer_key<R: SeatRow>(pp: &Persons<'_, R>, seats: &BTreeSet<R::Key>, k: &R::Key) -> bool {
    if seats.contains(k) {
        return true;
    }
    if pp.seated.contains(k) {
        return false; // a key the affiliation has seated as a machine is no officer's device
    }
    let op = pp.base(seats);
    op.contains(&pp.member(k)) || pp.voice(k).is_some_and(|v| op.contains(&v))
}

/// The one reading of the countersign a caller takes (trust_rows' onward edges): row `i` of the set `seats` is built
/// on stands for its reader where it needs no countersign (no one-officer affiliation's act at its own past), or is
/// decided over the set: a countersign naming it counts there, no withdrawal of it by its signer there lacks that
/// countersign in its past (rule 4), and no end of the countersigner's overseer seat there lacks it (`overseer_cut`).
pub fn countersigned<R: SeatRow, S: CutSpec<R>>(seats: &Seats<'_, '_, R, S>, i: usize) -> bool {
    let c = seats.c();
    let g = &c.g;
    let (law, spec) = (seats.law(), seats.spec());
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), i);
    let pu = Past::new(g, i, &anc);
    if !needs_countersign(&pu, law, spec) {
        return true;
    }
    let rows: Vec<usize> =
        c.cs().iter().copied().filter(|&j| seats.cut().counts(j) && !seats.stale().contains(&j)).collect();
    decided_over(g, &rows, &pu, law, spec, false, Some(&|at, k| !act_signs(c, law, spec, at, k).is_empty()))
}

/// The eligible outside voices on act `pu.row()`'s OWN row (the Constitution's G15: a countersign is the outside key's
/// voice on the act, its own statement over the act's row, not a separate row naming it), read over the act's own
/// past `pu`: its signers outside its deciding seat that are the designated official of the record in force there,
/// or a review holder of the body the record's `overseen_by` names, at the newest counted changes over it there.
/// The seat is read by person ([`officer_key`]).
fn countersigners<R: SeatRow, S: CutSpec<R>>(pu: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Key> {
    countersigners_held(pu, law, spec, None, None)
}

/// [`countersigners`] for a reader: `held` are the rows the reader holds, and the link from a device to its person is
/// read from all of them, whether or not the act names it (the Python twin: `countersigners(..., held)`).
fn countersigners_held<R: SeatRow, S: CutSpec<R>>(
    pu: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    held: Option<&[&R]>,
    reach: Option<&dyn Fn(usize, &R::Key) -> bool>,
) -> BTreeSet<R::Key> {
    let u = pu.row();
    let Some(obj) = act_obj(u) else { return BTreeSet::new() };
    let seats = deciding_seats(pu, law, spec, &obj, &act_heads(pu, law, &obj));
    // outside the seat by person: another key of the officer's own person is the officer (the links from the rows held, and a seat that made a key a
    // machine's from the act's own past: [`Persons::of_row`])
    let near: Vec<&R> = pu.rows().collect();
    let pp = match held {
        Some(h) => {
            let over = Persons::over(h, law, spec, Some(&obj), kv_of::<R, _>(spec));
            over.seen(&near, law, spec, &obj, Some(u))
        }
        None => officers(pu, law, spec, &obj),
    };
    // a reader reads each signer as the act's own reach lets it speak ([`act_signs`]): a key that speaks for nobody at the
    // act countersigns nothing
    let at = pu.graph().idx(u.id());
    let speaks = |k: &R::Key| match (reach, at) {
        (Some(f), Some(a)) => f(a, k),
        _ => true,
    };
    let outside: Vec<R::Key> = signers(u).into_iter().filter(|k| !officer_key(&pp, &seats, k) && speaks(k)).collect();
    if outside.is_empty() {
        return BTreeSet::new();
    }
    let off = record_value(pu, law, spec, &obj, |v: &R| v.official());
    let body: Option<ObjOf<R>> = match record_value(pu, law, spec, &obj, |v: &R| v.overseen_by()) {
        Some(b) if pu.get(b).is_some() => Some(Obj::Row(b.clone())),
        _ => None,
    };
    let overseers: BTreeSet<R::Key> = match &body {
        Some(body) => members_at_with(pu, law, spec, body, &act_heads_over(pu, law, body), "review", None),
        None => BTreeSet::new(),
    };
    // the official and the overseers act as persons, from any live device
    let official: BTreeSet<R::Key> = off.into_iter().cloned().collect();
    // (a key the room has seated as a machine acts there as itself: the seating is read at the act's own past, [`Persons::of_row`])
    let held_for = |o: &ObjOf<R>| {
        held.map(|h| {
            let over = Persons::over(h, law, spec, Some(o), kv_of::<R, _>(spec));
            over.seen(&near, law, spec, o, Some(pu.row()))
        })
    };
    let acts = |k: &R::Key, base: &BTreeSet<R::Key>, o: &ObjOf<R>| match held_for(o) {
        Some(ph) => acts_by(&ph, k, base, false),
        None => acts_for(pu, law, spec, k, base, o),
    };
    outside
        .into_iter()
        .filter(|k| acts(k, &official, &obj) || body.as_ref().is_some_and(|b| acts(k, &overseers, b)))
        .collect()
}

/// The newest counted changes over `obj` among `p`'s rows, or its founding row where there is none.
fn act_heads_over<R: SeatRow>(p: &Past<'_, '_, R>, law: &SeatLaw, obj: &ObjOf<R>) -> Vec<R::Id> {
    let room = room_in(p, obj);
    let hm = head_map(law, p.rows());
    let chs: Vec<&R> =
        p.rows().filter(|q| change_h(law, *q, obj, room.as_deref(), &hm, &|i: &R::Id| p.get(i))).collect();
    let mut heads: Vec<R::Id> = chs
        .iter()
        .filter(|q| !chs.iter().any(|q2| q.id() != q2.id() && p.past(q.id(), q2.id())))
        .map(|q| q.id().clone())
        .collect();
    if heads.is_empty() {
        if let Obj::Row(b) = obj {
            heads.push(b.clone());
        }
    }
    heads
}

/// A proposal `pu.row()` (a one-officer affiliation's act, read over its own past `pu`) is decided over the rows
/// `rows` of `g` (a row's concluded past, or a reader's): an eligible outside voice is on its own row
/// ([`countersigners`]), and no end among `rows` of that voice's overseer seat lacks the act in its past
/// ([`overseer_cut`]). The decision and its countersign are one row, so a later withdrawal naming the act has both in
/// its past: an act held on the officer's voice alone is decided by no other row.
fn decided_over<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    pu: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    held: bool,
    reach: Option<&dyn Fn(usize, &R::Key) -> bool>,
) -> bool {
    let u = pu.row();
    let Some(obj) = act_obj(u) else { return false };
    let off = record_value(pu, law, spec, &obj, |v: &R| v.official()).cloned();
    let body = record_value(pu, law, spec, &obj, |v: &R| v.overseen_by()).map(|b| Obj::Row(b.clone()));
    let ui = g.idx(u.id());
    // whether an act is in force reads the link from a device to its person from every row the reader holds; a seat's reading,
    // and a later row's, take the act's own past (a binding beside the act, or after it, changes no seat it decided)
    let rows_held: Option<Vec<&R>> = held.then(|| rows.iter().map(|&i| g.row(i)).collect());
    countersigners_held(pu, law, spec, rows_held.as_deref(), reach).iter().any(|k| {
        off.as_ref() == Some(k) || !body.as_ref().is_some_and(|b| overseer_cut(g, rows.iter().copied(), ui, b, k))
    })
}

/// By the end rule, an end of countersigner `k`'s `review` seat over the overseeing body `body` (its withdrawal naming
/// the scope, or an unseat of it) among `rows` that does not have the countersign `c` in its past cuts it: an
/// ex-overseer countersigns nothing.
fn overseer_cut<R: SeatRow>(
    g: &Graph<'_, R>,
    rows: impl Iterator<Item = usize>,
    c: Option<usize>,
    body: &ObjOf<R>,
    k: &R::Key,
) -> bool {
    let Some(c) = c else { return false };
    let by_id = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    rows.filter(|&w| w != usize::MAX && w != c).any(|w| {
        let wr = g.row(w);
        let end = match wr.seat_kind() {
            SeatKind::Withdraw => {
                wr.signer() == k
                    && wr.scope().is_some_and(|s| s.as_ref() == "review")
                    && wr.target().and_then(by_id).and_then(|t| t.obj()).as_ref() == Some(body)
            }
            SeatKind::Unseat => {
                wr.to().contains(k)
                    && wr.scope().is_some_and(|s| s.as_ref() == "review")
                    && wr.obj().as_ref() == Some(body)
            }
            _ => false,
        };
        end && !g.in_past(c, w)
    })
}

/// A stalled infrastructure room's recovery widening (CC 3.2), judged against the trust root this node reads
/// ([`CutSpec::trust_root`]): `Ok`, or why not (the model's `seat.recovery_verdict`). The six checks: the grant it
/// names ([`SeatRow::bundle`]) resolves for this node ([`crate::root::Root::grant_in_force`]); its scope names this
/// room; the key's identity type includes `user` and excludes `node` (both by [`crate::root::RootView`]); the
/// widening is signed by the key the grant names; only while stalled; one founder seat, and nothing else changed.
/// With no trust root read: `stalled_recovery_needs_bundle`, undecided.
pub fn recovery_verdict<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Result<(), &'static str> {
    recovery_judged(p, law, spec).map_err(|(why, _)| why)
}

/// [`recovery_verdict`], with the row a refusal waits on: with no trust root read, the grant a stalled widening
/// names ([`stalled_recovery_waits`]); with one, the row the root reading does not hold
/// ([`crate::root::RootView::waits_on`]) where the refusal is the grant's.
fn recovery_judged<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Result<(), (&'static str, Option<R::Id>)> {
    let Some(view) = spec.trust_root() else {
        return Err(("stalled_recovery_needs_bundle", stalled_recovery_waits(p, law, spec).map(|w| w.0)));
    };
    let r = p.row();
    let Some(obj) = r.obj() else { return Err(("not_a_recovery", None)) };
    let get = |i: &R::Id| p.get(i);
    if r.seat_kind() != SeatKind::Offer
        || r.scope().is_none_or(|s| s.as_ref() != "founder")
        || kind_of(law, &get, &obj) != Some(CommunityKind::Infrastructure)
    {
        return Err(("not_a_recovery", None));
    }
    let Some(rec) = protocol_record(p, law, spec, &obj) else { return Err(("not_a_recovery", None)) };
    let Some(RoomProtocol::Quorum(m, _)) =
        rec.consensus_protocol().and_then(|w| RoomProtocol::parse_in(w.as_ref(), true))
    else {
        return Err(("not_a_recovery", None));
    };
    if r.to().len() != 1 || r.consensus_protocol().is_some() || !r.cosigners().is_empty() {
        return Err(("recovery_changes_more", None));
    }
    let founders = founders_at(p, law, spec).len() as u64;
    if founders > m {
        return Err(("not_stalled", None));
    }
    let Some(gid) = r.bundle() else { return Err(("not_a_recovery", None)) };
    let named = view.recovery_grant(gid, &obj).map_err(|why| (why, view.waits_on(gid)))?;
    if r.to()[0] != named || *r.signer() != named {
        return Err(("not_signed_by_named_key", None));
    }
    Ok(())
}

/// The room's protocol in force at protocol row `r` ([`policy_in_force`]): in a community, the record's protocol
/// ([`community_protocol`]) over the members, with the record's numbers; in an infrastructure community, a strict
/// majority of the `founder` seats at the row's heads (CC 3.2, the Constitution's P1 and Q5: N counted by the kernel,
/// M = N / 2 + 1; the founding record's word is checked against its signers, [`founders_of`], and a change's word
/// against the founders at its own heads).
fn protocol_part<'a, R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    p: &Past<'_, 'a, R>,
    r: &R,
) -> Result<InForce<'a, R>, ()> {
    let get = |i: &R::Id| p.get(i);
    let get: &dyn Fn(&R::Id) -> Option<&'a R> = &get;
    let obj = r.obj().ok_or(())?;
    let rec = protocol_record(p, law, spec, &obj).ok_or(())?;
    let counted = r.counted().map_or("member", |c| c.as_ref());
    if kind_of(law, get, &obj) == Some(CommunityKind::Infrastructure) {
        // CC 3.2, "Live and stalled": the record's M founder voices (absolute, never recomputed), over the `founder`
        // seats held at the row's heads; live while they number at least M + 1, and N caps them (both read by the
        // count). A founding row seating more founders than N founds no protocol that concludes
        let Obj::Row(i) = &obj else { return Err(()) };
        let founding = p.get(i).ok_or(())?;
        let word = rec.consensus_protocol().ok_or(())?;
        let Some(RoomProtocol::Quorum(m, n)) = RoomProtocol::parse_in(word.as_ref(), true) else { return Err(()) };
        let (m, n) = (usize::try_from(m).map_err(|_| ())?, usize::try_from(n).map_err(|_| ())?);
        // its record MUST be entrenched; its founding word states N = the founders it seats; and a founder seat is
        // added only by a founders' amendment (or the stalled recovery widening): a plain founder widening is none
        if founding.protocol_entrenched() != Some(true) {
            return Err(());
        }
        if core::ptr::eq(rec, founding) && founders_of(get, &obj) != n {
            return Err(());
        }
        if r.seat_kind() == SeatKind::Offer && r.scope().is_some_and(|s| s.as_ref() == "founder") {
            return Err(());
        }
        if Some(counted) != counted_body(p, law, spec, r) {
            return Err(());
        }
        // the founder removed is not counted
        let base_excludes_target = r.seat_kind() == SeatKind::Unseat;
        return Ok(InForce {
            infra: Some((m, n)),
            base_excludes_target,
            ..InForce::plain(Some(Policy::Declared), Some(m))
        });
    }
    let word = rec.consensus_protocol().ok_or(())?;
    let family = kind_of(law, get, &obj) == Some(CommunityKind::Family);
    let proto = if family {
        // a family (CC 3.3.4, 3.1.3.2, 4.5.12.5): every protocol of the set, founder_only and quorum:1/n included, and
        // no floor of two voices; its record carries no duty map, its founder roles apart (F4: duty_holders_on_family)
        let Obj::Row(i) = &obj else { return Err(()) };
        if p.get(i).ok_or(())?.duty_holders().iter().any(|(d, _)| d.as_ref() != "founder") {
            return Err(());
        }
        RoomProtocol::parse(word.as_ref()).ok_or(())?
    } else {
        community_protocol(word.as_ref(), rec.need(), rec.weights()).ok_or(())?
    };
    // the body: a family under founder_only counts its active founders (the `founder` role standing at the row's
    // heads: the founding roles and later conferred ones, less demotions and leavings); every other count its members
    // an affiliation's body for every counted act is its officers under its declared protocol (CC 4.4.3.12)
    if Some(counted) != counted_body(p, law, spec, r) {
        return Err(());
    }
    if family && proto == RoomProtocol::FounderOnly {
        // each act takes one active founder; a removal (a demotion too) one other than the one it names
        let exclude_target = r.seat_kind() == SeatKind::Unseat;
        return Ok(InForce { exclude_target, ..InForce::plain(Some(Policy::One), None) });
    }
    // a record weighing one key twice states no weights
    if proto == RoomProtocol::Weighted {
        let w = rec.weights();
        if w.iter().map(|(k, _)| k).collect::<BTreeSet<_>>().len() != w.len() {
            return Err(());
        }
    }
    let (pol, need) = match proto {
        RoomProtocol::Unanimous => (Policy::Unanimous, None),
        RoomProtocol::Majority => (Policy::Strict(1, 2), None),
        RoomProtocol::Quorum(m, _) => (Policy::Declared, Some(usize::try_from(m).map_err(|_| ())?)),
        RoomProtocol::Weighted => (Policy::Weighted, rec.need()),
        // a family's protocol: no community declares it (community_protocol), so this arm is not reached
        RoomProtocol::FounderOnly => (Policy::One, None),
    };
    Ok(InForce {
        weights: Some(rec),
        no_self_removal: family && r.seat_kind() == SeatKind::Unseat,
        // a removal under the room's protocol counts the other members (the sheet's removal rules for quorum and
        // weighted are the admission rule over them; unanimous reads its own rule)
        base_excludes_target: r.seat_kind() == SeatKind::Unseat && proto != RoomProtocol::Unanimous,
        // in a community the floor is never fewer than two voices, so one voice never decides who is in a room,
        // whatever its size (CC 4.5.13): a counted removal takes two voices besides the member it removes. A family's
        // counted removal of a member takes the same two ([`FAMILY_REMOVAL_FLOOR`]; the owner's decision of 2026-12-24)
        // under every protocol but `founder_only` (returned above: one active founder removes alone); a demotion and a
        // lone removal of an agent's key are no counted removal of a member
        floor: match r.seat_kind() {
            SeatKind::Unseat if !family => community_floor(law),
            SeatKind::Unseat if r.scope().is_some_and(|s| s.as_ref() == "member") => FAMILY_REMOVAL_FLOOR,
            _ => 0,
        },
        ..InForce::plain(Some(pol), need)
    })
}

/// Whether counted row `r` is the members' lift: its act ([`act_of`]) where the binding is on and the object has a
/// kind, its policy in force (`pol`, [`Policy::Lift`]) otherwise.
fn is_lift<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    r: &R,
    pol: Option<Policy>,
) -> bool {
    match law.acts.as_ref().and_then(|_| act_of(law, get, r)) {
        Some((act, _, _)) => act == Act::Lift,
        None => pol == Some(Policy::Lift),
    }
}

/// The policy rows an act may take over a scope class and a kind of object, and whether the counted row chooses
/// one of them ([`Choice::Row`]) or the act fixes it ([`Choice::Fixed`]): the acts table's row, or `None` (no row,
/// or a law that binds no act: [`SeatLaw::acts`] `None`). What a store asks so that it keeps no list of its own.
pub fn policy_for(law: &SeatLaw, act: Act, scope: ScopeClass, kind: CommunityKind) -> Option<(&[String], Choice)> {
    law.acts
        .as_ref()?
        .iter()
        .find(|a| a.act == act && a.scope == scope && a.kind == kind)
        .map(|a| (a.policies.as_slice(), a.choice))
}

/// Whether a scope held covers the scope wanted: equal, or the wanted one narrower by a `:` segment. This is also the
/// consent-scope rule (`consent_state::scope_covers`, Constitution C1.3).
pub fn covers(have: &str, want: &str) -> bool {
    have == want || (want.len() > have.len() && want.starts_with(have) && want.as_bytes()[have.len()] == b':')
}

type ObjOf<R> = Obj<<R as Row>::Id, <R as Row>::Key>;
/// One seat of an offer: the offer and the seat's scope.
type SeatOf<R> = (<R as Row>::Id, <R as SeatRow>::Word);
/// Keyed by the heads, the acceptances and withdrawals of the row's own past read with them, the changes void for
/// the row being read, the object and the scope.
type MembersMemo<R> = BTreeMap<
    (Vec<<R as Row>::Id>, Vec<<R as Row>::Id>, Vec<<R as Row>::Id>, ObjOf<R>, String),
    BTreeSet<<R as Row>::Key>,
>;
/// One tip's line: the concluded rows in its past with it, and the offers that seat each key there.
type Line<R> = (Vec<usize>, BTreeMap<<R as Row>::Key, BTreeSet<<R as Row>::Id>>);
type CommonMemo<R> = RefCell<BTreeMap<(String, ObjOf<R>), Option<BTreeSet<<R as Row>::Key>>>>;
/// What a walk places a seat at: its least depth, its least root among the standings at that depth, and every root
/// it stands on ([`Live::roots`]).
type Rooted<I, K> = (usize, Root<I, K>, BTreeSet<Root<I, K>>);
type Step<'r, R> =
    ((&'r <R as Row>::Id, &'r <R as Row>::Key, Sc<'r, <R as SeatRow>::Word>), Rooted<<R as Row>::Id, <R as Row>::Key>);

/// A walk's root: the one root a seat stands on, as its least and its only.
fn sole<I: Ord + Clone, K: Ord + Clone>(root: Root<I, K>) -> Rooted<I, K> {
    (0, root.clone(), BTreeSet::from([root]))
}

/// The root a live seat is walked from.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Root<I, K> {
    /// A key: the signer of a self-rooted offer.
    Key(K),
    /// A group: the object of a counted offer.
    Group(Obj<I, K>),
}

/// A live seat.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Live<I, K, W> {
    /// The offer that seats it.
    pub offer: I,
    /// The key seated.
    pub k: K,
    /// Its scope: the offer's own, or for a founding record the member seat or a duty its map names.
    pub scope: W,
    /// What it is over.
    pub obj: Obj<I, K>,
    /// Links below its root (the least, where it stands on several standings).
    pub depth: usize,
    /// Its root: the least of the roots at its least depth. A seat under an authored conferral stands while ANY one
    /// of the signer's standings does (Q21), so it has several: [`Live::roots`] is the whole set, and a root-qualified
    /// query matches any of them.
    pub root: Root<I, K>,
    /// Every root the seat stands on (never empty; [`Live::root`] is one of them).
    pub roots: BTreeSet<Root<I, K>>,
    /// The kinds the key is a machine's by IN THIS SEAT, `(node, agent)`: asked of the row that gave the seat, by the key's own word
    /// in that row's past (`KEY_KIND.md` 1, 4; [`kinds_at`]). A seat by a landing: of the request it landed.
    pub kinds: (bool, bool),
}

/// Up to how many keys an offer seats before [`Seats::new`] reads its signers as a set.
const SIGNERS_SCANNED: usize = 8;

/// Whether withdrawal `w` ends the seat key `k` has of offer `o` in scope `sc`: the one reading of whose withdrawal ends an
/// offer's seat, read by the seats and by a window's recount. A seat in a self roster ends only by the roster's count, and a
/// room key's seat in its voice by that count or the key's own withdrawal; an owner-binding is ended only by a voice of it (a
/// cosigner presented beside them ends nothing); otherwise the seated key's own withdrawal ends it, and so does a lone
/// conferrer's (a signer who is not seated by the row, of an offer that is no count, no duty seat and no founding record): a
/// count's signer, a cosigner, or a key with no standing ends nothing, whoever is presented as signer. `sg`: the keys `w` is signed as; `lv`: those whose seats it
/// ends ([`leaves`]). `eq`: `o` is a duty seat.
#[allow(clippy::too_many_arguments)]
pub(crate) fn withdrawal_ends<'a, R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    by: &BTreeMap<&'a R::Id, &'a R>,
    o: &R,
    k: &R::Key,
    sc: Option<&str>,
    w: &R,
    sg: &BTreeSet<R::Key>,
    lv: &BTreeSet<R::Key>,
    eq: bool,
) -> bool {
    w.target().is_none_or(|t| t == o.id()) // (a resignation names none: it is in `wd` under what it ends)
        && !roster_seat_offer(law, &|i: &R::Id| by.get(i).copied(), o, w.signer())
        && (!binding_row(o) || binding_voice_read(c, law, spec, o, w))
        && (lv.contains(k)
            || (!sg.iter().any(|x| o.to().contains(x)) && o.conf() != Some(Conf::Group) && !eq && !founds_itself(o)))
        && w.scope().is_none_or(|ws| sc.is_some_and(|s| ws.as_ref() == s))
}

/// The keys withdrawal `w` signs as, read in its own past: its person's live devices ([`act_signs`]), or its signer alone.
pub(crate) fn withdrawal_signs<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    w: &R,
) -> BTreeSet<R::Key> {
    let get = |i: &R::Id| c.g.idx(i).map(|j| c.g.row(j));
    let over = w.target().and_then(&get).and_then(|o| o.obj());
    match c.g.idx(w.id()) {
        // over a device list or a voice's list the withdrawal is read by its own past alone: whether a removal of its key
        // landed is what the caller is asking (the windows of those lists), and only the key's own withdrawal ends anything there
        Some(at) if over.is_some_and(|o| is_self_kind(kind_of(law, &get, &o))) => {
            let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
            let mut pers = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
            pers.far = None;
            signed_as(w.signer(), pers.voice(w.signer()))
        }
        Some(at) => act_signs(c, law, spec, at, w.signer()),
        None => own_signs(w),
    }
}

/// Whether `k` signed row `r`: its signer or one of its cosigners (`signers(r).contains(k)`, with no set).
pub(crate) fn signed_by<R: SeatRow>(r: &R, k: &R::Key) -> bool {
    r.signer() == k || r.cosigners().contains(k)
}

pub(crate) fn signers<R: SeatRow>(r: &R) -> BTreeSet<R::Key> {
    let mut s: BTreeSet<R::Key> = r.cosigners().iter().cloned().collect();
    s.insert(r.signer().clone());
    s
}

/// A slot of [`SeatCut`]: a key's own, a seat (the key, its scope, its object), or a window's.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum SeatSlot<I, K> {
    /// A key's slot: every row is on its signer's, and a removal of the key cuts it.
    Key(K),
    /// A seat's slot: an offer is on each seat it places, an unseat cuts each it ends.
    Seat(K, String, Obj<I, K>),
    /// A window's slot (its opener): the opener and its answers are on it, a landing cuts it.
    Win(I),
}

/// What a cut of [`SeatCut`] says: an unseat says the seat is ended; a landing (or an answer) says its word; any
/// other row says itself.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum SeatSay<I, W> {
    /// An unseat: the seat is ended.
    Out,
    /// A window row's word ([`SeatRow::says`]).
    Word(W),
    /// Any other row.
    Row(I),
}

/// The cut over seat and window rows at this pin: the slots each row is on and cuts, what it says, the voices it
/// needs, read off the row's own fields (the reference's `seat.py` and `window.py` builders, which every fixture's
/// rows carry). A caller writes no slot table.
/// - on: the signer's key slot; an offer (a merge included) on [`SeatSlot::Seat`] of each key it seats, its scope
///   and object; an acceptance stating its scope and object on the signer's own seat there; a plain window opener
///   (no seat act and no lone act) on its own [`SeatSlot::Win`], and an answer on its opener's.
/// - cuts: an unseat each [`SeatSlot::Seat`] it ends; a landing its opener's [`SeatSlot::Win`].
/// - says: [`SeatSay::Out`] for an unseat, the window row's word where it states one, otherwise the row itself.
/// - need: [`SeatRow::need`], one where it states none. rejects: none.
/// - a voice: a cosign whose [`SeatRow::of`] is the cut's [`SeatRow::content`].
///
/// `trust_root` and `key_view` stay at their defaults: they are the caller's store's readings, not the cut's (a
/// store with key records wraps this and supplies its key view).
pub struct SeatCut;

impl<R: crate::window::WindowRow> CutSpec<R> for SeatCut {
    type Slot = SeatSlot<R::Id, R::Key>;
    type Say = SeatSay<R::Id, String>;
    fn key_slot(&self, k: &R::Key) -> Self::Slot {
        SeatSlot::Key(k.clone())
    }
    fn on_slots(&self, r: &R) -> BTreeSet<Self::Slot> {
        use crate::window::WinKind;
        let mut s = BTreeSet::new();
        s.insert(SeatSlot::Key(r.signer().clone()));
        let seat = |k: &R::Key| Some(SeatSlot::Seat(k.clone(), String::from(r.scope()?.as_ref()), r.obj()?));
        match r.seat_kind() {
            SeatKind::Offer => s.extend(r.to().iter().filter_map(seat)),
            SeatKind::Accept => s.extend(seat(r.signer())),
            _ => {}
        }
        match r.win_kind() {
            // a plain opener: a seat act or a lone act that opens its own window is on no window slot
            Some(WinKind::Open) if r.seat_kind() == SeatKind::Other => {
                s.insert(SeatSlot::Win(r.id().clone()));
            }
            Some(WinKind::Answer) => s.extend(r.of().map(|o| SeatSlot::Win(o.clone()))),
            _ => {}
        }
        s
    }
    fn cuts_of(&self, r: &R) -> BTreeSet<Self::Slot> {
        let mut s = BTreeSet::new();
        if r.seat_kind() == SeatKind::Unseat {
            if let (Some(sc), Some(obj)) = (r.scope(), r.obj()) {
                s.extend(r.to().iter().map(|k| SeatSlot::Seat(k.clone(), String::from(sc.as_ref()), obj.clone())));
            }
        }
        if r.win_kind() == Some(crate::window::WinKind::Landing) {
            s.extend(r.of().map(|o| SeatSlot::Win(o.clone())));
        }
        s
    }
    fn says(&self, r: &R) -> Self::Say {
        if r.seat_kind() == SeatKind::Unseat {
            return SeatSay::Out;
        }
        match r.says() {
            Some(w) => SeatSay::Word(String::from(w.as_ref())),
            None => SeatSay::Row(r.id().clone()),
        }
    }
    fn need(&self, r: &R) -> usize {
        r.need().unwrap_or(1)
    }
    fn is_voice_for(&self, cosign: &R, cut: &R) -> bool {
        cosign.seat_kind() == SeatKind::Cosign && cosign.of() == cut.content()
    }
    fn landing_stands(
        &self,
        c: &Concluded<'_, R>,
        law: &SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        crate::window::self_roster_stands(c, law, self, l, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &Concluded<'_, R>,
        law: &SeatLaw,
        l: usize,
        memo: &RosterMemo<R::Id, R::Key>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        crate::window::self_roster_stands(c, law, &crate::cut::WithRosters::new(self, memo), l, cut_counts)
    }
    fn family_lone_stands(
        &self,
        c: &Concluded<'_, R>,
        law: &SeatLaw,
        l: usize,
        memo: &LoneMemo<R::Id>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        crate::window::family_lone_stands(c, law, self, l, memo, cut_counts)
    }
}

/// The reader's line over seat rows: a counted act is an offer or unseat conferred by a group that names a
/// head; a reader's acknowledgement is an [`SeatKind::Ack`] with a room.
pub struct SeatLine;

impl<R: SeatRow> LineSpec<R> for SeatLine {
    type Obj = ObjOf<R>;
    fn own_heads_only(&self, r: &R) -> bool {
        r.merge()
    }
    fn counted_act<'r>(&self, r: &'r R) -> Option<(Self::Obj, &'r [R::Id])> {
        match r.seat_kind() {
            SeatKind::Offer | SeatKind::Unseat if r.conf() == Some(Conf::Group) && !r.head().is_empty() => {
                r.obj().map(|o| (o, r.head()))
            }
            _ => None,
        }
    }
    fn ack_by<'r>(&self, r: &'r R, own: &R::Key) -> Option<(Self::Obj, &'r [R::Id])> {
        if r.seat_kind() == SeatKind::Ack && r.signer() == own {
            r.room().map(|o| (o, r.head()))
        } else {
            None
        }
    }
    /// H6: every row `own` signed or cosigned (its seating or acceptance, a counted row, a cosignature, its
    /// withdrawal, a window's row, an acknowledgement, content) is over the object `object_of` reads.
    fn acknowledges<'r>(&self, r: &'r R, own: &R::Key, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<Self::Obj> {
        if r.signer() == own || r.cosigners().contains(own) {
            object_of(r, get)
        } else {
            None
        }
    }
}

/// [`SeatLine`] for a reader that holds the law and the cut: the same line, strict over a person's device list and a
/// voice's list of room keys (CC 3.3.6.4: "A row naming a head of which the reader has acknowledged a successor is a
/// sibling. It is void for that reader"). A counted change over such a list is behind an acknowledged change in force,
/// its count met over the rows held ([`stands`]), where every head it names is strictly in that change's past; an open,
/// refused or withdrawn proposal draws no line. A room, a conferral end and every other object keep the sibling-safe
/// line. The reference is `seat.strict_line`.
struct StrictSeatLine<'a, S, I> {
    law: &'a SeatLaw,
    spec: &'a S,
    /// Every founding record of one key read as its genesis head ([`head_map`]): the object of a counted act is its head.
    hm: &'a BTreeMap<I, I>,
}

impl<R: SeatRow, S: CutSpec<R>> LineSpec<R> for StrictSeatLine<'_, S, R::Id> {
    type Obj = ObjOf<R>;
    fn own_heads_only(&self, r: &R) -> bool {
        LineSpec::<R>::own_heads_only(&SeatLine, r)
    }
    fn counted_act<'r>(&self, r: &'r R) -> Option<(Self::Obj, &'r [R::Id])> {
        LineSpec::<R>::counted_act(&SeatLine, r).map(|(o, h)| (alias_obj(self.hm, o), h))
    }
    fn ack_by<'r>(&self, r: &'r R, own: &R::Key) -> Option<(Self::Obj, &'r [R::Id])> {
        LineSpec::<R>::ack_by(&SeatLine, r, own).map(|(o, h)| (alias_obj(self.hm, o), h))
    }
    fn acknowledges<'r>(&self, r: &'r R, own: &R::Key, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<Self::Obj> {
        LineSpec::<R>::acknowledges(&SeatLine, r, own, get).map(|o| alias_obj(self.hm, o))
    }
    fn strict(&self, c: &Concluded<'_, R>, r: usize, m: usize) -> bool {
        let get = |i: &R::Id| c.g.idx(i).map(|j| c.g.row(j));
        match c.g.row(r).obj() {
            Some(o) if is_self_kind(kind_of(self.law, &get, &o)) => stands(c, self.law, self.spec, m),
            _ => false,
        }
    }
    fn draws_none(&self, c: &Concluded<'_, R>, r: usize, m: usize) -> bool {
        let get = |i: &R::Id| c.g.idx(i).map(|j| c.g.row(j));
        c.g.row(r).obj().is_some_and(|o| is_self_kind(kind_of(self.law, &get, &o))) && !self.strict(c, r, m)
    }
    fn spares(&self, c: &Concluded<'_, R>, r: usize, m: usize) -> bool {
        line_spares(c, self.law, self.spec, r, m)
    }
}

/// Change `r` stands beside `m` by itself: at `m`'s own head (or at one of the heads `m` joins), its count met by two or more keys.
/// `seat.met_beside`.
fn met_beside<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, r: usize, m: usize) -> bool {
    let g = &c.g;
    let (rr, rm) = (g.row(r), g.row(m));
    let Some(obj) = rr.obj() else { return false };
    if rr.head().iter().all(|h| rm.head().contains(h))
        && self_roster_change(rr)
        && quorum_over(g, c.cs(), law, spec, r, None) == Quorum::Landed
    {
        let anc = in_past_of(g, c.cs().iter().copied(), r);
        let counted = rr.counted().map(|w| w.as_ref()).unwrap_or("member");
        let past = Past::new(g, r, &anc);
        // a key that revoked itself in the change's past is no second voice
        let dead = list_revoked(&past, law, spec, &obj);
        let base = persons_at_with(&past, law, spec, &obj, rr.head(), counted, None);
        return base.iter().filter(|k| !dead.contains(*k)).count() >= 2;
    }
    false
}

/// Row `q` is a change of list `obj` beside `m` (neither in the other's past) that names only heads in `m`'s past and does not stand
/// there by itself ([`met_beside`]): a sibling, void for a reader that acknowledged `m`. A one-day landing is read by its request.
/// `seat.beside_void`.
fn beside_void<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    q: usize,
    obj: &ObjOf<R>,
    m: usize,
) -> bool {
    let g = &c.g;
    let p = match g.row(q).landing() {
        Some((op, says)) if says.as_ref() == "landed" => match g.idx(op) {
            Some(p) if roster_change_opener(c, law, p) => p,
            _ => return false,
        },
        _ if self_roster_change(g.row(q)) => q,
        _ => return false,
    };
    let heads = g.row(p).head();
    q != m
        && p != m
        && g.row(p).obj().as_ref() == Some(obj)
        && !g.in_past(q, m)
        && !g.in_past(m, q)
        && !heads.is_empty()
        && heads.iter().all(|h| g.idx(h).is_some_and(|h| g.in_past(h, m)))
        && !met_beside(c, law, spec, p, m)
}

/// Whether change `r` of a device list (or a voice's list of room keys) stands for the reader beside acknowledged change
/// `m` in force (CC 3.3.6.4), so that two readers with the same rows have the same list whichever of two honest changes
/// came first:
/// * beside: `r` is at `m`'s own head (or at one of the heads `m` joins) and two or more keys met its count (the count's base there holds two or more: more
///   than half of that is two). A change one key carried alone is void beside `m`;
/// * merge: a later change that has both in its past is in force by its count over the list as it is without `r` and without every
///   other change void beside `m`, so none of them gives a voice for itself or for another.
///
/// The reference is `seat.line_spares`.
fn line_spares<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, r: usize, m: usize) -> bool {
    let g = &c.g;
    let Some(obj) = g.row(r).obj() else { return false };
    if met_beside(c, law, spec, r, m) {
        return true;
    }
    // a later change that has both in its past; the walk below is made only where there is one
    let later = |d: usize| {
        d != r
            && d != m
            && self_roster_change(g.row(d))
            && g.row(d).obj().as_ref() == Some(&obj)
            && g.in_past(r, d)
            && g.in_past(m, d)
    };
    if !c.cs().iter().copied().any(later) {
        return false;
    }
    // what the reader holds void beside `m` gives such a change no voice and no head: `r`, every other change one key carried there, and
    // what is built on one (CC 2.7.8: a version is counted over "the newest counted versions among the heads it names", and a
    // sibling is none for this reader). Two such changes would else speak for each other
    let void: Vec<usize> =
        c.cs().iter().copied().filter(|&q| q == r || beside_void(c, law, spec, q, &obj, m)).collect();
    let on_r = |x: usize| void.iter().any(|&v| x == v || g.in_past(v, x));
    c.cs().iter().copied().any(|d| {
        let rd = g.row(d);
        if d == r
            || d == m
            || !g.in_past(r, d)
            || !g.in_past(m, d)
            || !self_roster_change(rd)
            || rd.obj().as_ref() != Some(&obj)
        {
            return false;
        }
        let heads: Vec<R::Id> = rd.head().iter().filter(|h| !g.idx(h).is_some_and(on_r)).cloned().collect();
        if heads.is_empty() {
            return false;
        }
        // (an answer to `d` is after `r` through `d`: it is an answer all the same)
        let rows: Vec<usize> = c
            .cs()
            .iter()
            .copied()
            .filter(|&x| {
                !on_r(x) || x == d || (g.row(x).seat_kind() == SeatKind::Answer && g.row(x).answers() == Some(rd.id()))
            })
            .collect();
        let at = MembersAt::<R>::default();
        *at.recount_heads.borrow_mut() = Some(heads);
        quorum_over(g, &rows, law, spec, d, Some(&at)) == Quorum::Landed
    })
}

/// The scope of an AI agent's seat over a room (CC 4.5.13): on the roster, and in no count.
pub const AGENT: &str = "agent";
/// The canonical member role of an affiliation's deciding seat (CC 4.4.3.12): a member whose seat carries
/// `role: officer` (the founding record's signers listed with it, and those appointed or promoted with it since). An
/// affiliation's body for every counted act is its officers under its declared protocol; with none it is dissolved.
pub const OFFICER: &str = "officer";
/// The seat of a node over an infrastructure community: on the roster, no voice and in no base, as an agent's
/// seat ([`persons`] leaves its holders out of every count).
pub const NODE: &str = "node";

/// `m` less the agents' keys: every count of a room is by person.
pub fn persons<K: Ord + Clone>(m: BTreeSet<K>, agents: &BTreeSet<K>) -> BTreeSet<K> {
    if agents.is_empty() {
        return m;
    }
    m.into_iter().filter(|k| !agents.contains(k)).collect()
}

fn row_of<'a, R: SeatRow>(by: &BTreeMap<&R::Id, &'a R>, o: &ObjOf<R>) -> Option<&'a R> {
    match o {
        Obj::Row(i) => by.get(i).copied(),
        Obj::Key(_) => None,
    }
}

/// A founding row whose `duty_holders` map names a holder.
fn lists_holders<R: SeatRow>(g: &R) -> bool {
    g.duty_holders().iter().any(|(_, ks)| !ks.is_empty())
}

/// Whether `o` is a founding row (its object is its own id).
pub(crate) fn founding<R: SeatRow>(o: &R) -> bool {
    o.obj() == Some(Obj::Row(o.id().clone()))
}

/// The scope of a seat the walk holds: a word a row carries, or `moderate`, which the lone signer of a founding
/// record holds whatever the record carries ([`SeatRow::word`] makes it when a seat is read out).
#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Sc<'a, W> {
    /// A word of a row.
    Row(&'a W),
    /// `node`, the seat an infrastructure community's founding record gives a listed node key by its persons'
    /// signatures (CC 3.1.3.2 "A node at founding").
    Node,
    /// `moderate`, held by a lone founder.
    Moderate,
}

/// A seat the walk starts from: the offer's index, the key it seats, and the scope.
type BaseSeat<'a, R> = (usize, &'a <R as Row>::Key, Sc<'a, <R as SeatRow>::Word>);

impl<W> Clone for Sc<'_, W> {
    fn clone(&self) -> Self {
        *self
    }
}
impl<W> Copy for Sc<'_, W> {}

impl<W: AsRef<str>> Sc<'_, W> {
    fn s(&self) -> &str {
        match self {
            Sc::Row(w) => w.as_ref(),
            Sc::Node => NODE,
            Sc::Moderate => "moderate",
        }
    }
}

/// Why a community's founding record is REFUSED WHOLE, seating nobody (CC 4.5.4 "What the five lines give"). A store reads
/// it to explain a room that is not there; [`FoundingRefusal::token`] is the word.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FoundingRefusal {
    /// `founding_duty_holder_not_signer`: an entry names a key that did not sign the record (after the entries that conclude
    /// nothing are dropped, [`EntryDropped`]), or one that signed and is no listed member.
    DutyHolderNotSigner,
    /// `founding_duty_holders_unnamed`: several listed persons sign the record and it names no holder (an entry naming nobody
    /// names none).
    DutyHoldersUnnamed,
    /// `founding_duty_unheld`: a declared duty (`moderate` always, the record's [`SeatRow::duties`]) has no holder once the
    /// entries that conclude nothing are dropped. A lone signer who names some duties but not all is refused too: "may name
    /// none" is the whole of the exemption.
    DutyUnheld,
    /// `duty_holders_after_founding`: a later version of the record (scope `record`) carries a `duty_holders` member.
    DutyHoldersAfterFounding,
    /// `membership_private_refused`: the record states `membership: private` with `cohort_subkind: public` (CC 3.1.3.2; answer 5 of the
    /// Constitution session, CIRISConstitution#338: a public room's joiner's acceptance counts only from an announced key, which no room
    /// key is). Asked of [`crate::public_rooms::declaration`], by `public_declaration`.
    MembershipPrivateRefused,
    /// `cohort_subkind_after_founding`: a later version of a community's record (scope `record`) states another `cohort_subkind` than the
    /// first version's, and concludes nothing (answer 4: who reads a room is fixed by its first version). The text names no token for a
    /// version that "concludes nothing"; this one is ours. Asked of [`crate::public_rooms::declaration`], by `public_declaration`.
    SubkindAfterFounding,
}

impl FoundingRefusal {
    /// The text's token of the refusal.
    pub fn token(self) -> &'static str {
        match self {
            FoundingRefusal::DutyHolderNotSigner => "founding_duty_holder_not_signer",
            FoundingRefusal::DutyHoldersUnnamed => "founding_duty_holders_unnamed",
            FoundingRefusal::DutyUnheld => "founding_duty_unheld",
            FoundingRefusal::DutyHoldersAfterFounding => "duty_holders_after_founding",
            FoundingRefusal::MembershipPrivateRefused => "membership_private_refused",
            FoundingRefusal::SubkindAfterFounding => "cohort_subkind_after_founding",
        }
    }
}

/// Why one entry of a founding record's `duty_holders` concludes nothing, for that entry only (the record stands unless
/// that leaves a declared duty unheld).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum EntryDropped {
    /// `founding_duty_holder_node`: a key that is a node's at the record (its `node` word in the record's own past).
    Node,
    /// `founding_duty_holder_agent_owner_unsigned`: an agent's key whose held owner binding names no owner that signed the
    /// record (or none is held).
    AgentOwnerUnsigned,
}

impl EntryDropped {
    /// The text's token of the dropped entry.
    pub fn token(self) -> &'static str {
        match self {
            EntryDropped::Node => "founding_duty_holder_node",
            EntryDropped::AgentOwnerUnsigned => "founding_duty_holder_agent_owner_unsigned",
        }
    }
}

/// What a founding record is to the room it founds: [`founding_reading`]'s three answers.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FoundingReading {
    /// The record stands and seats by its signatures (and its map, or its lone signer holding every declared duty).
    Stands,
    /// The record stands and names no moderator: a record that does not carry a `duty_holders` member (the older
    /// presentation, [`SeatRow::duty_holders_carried`]) that more than one person signed. Its listed signers are members and
    /// nobody holds `moderate` or any duty through it; the room has no moderator until one is seated (an election, or a
    /// conferral by the members' count). A record one person signs without the member is plain `Stands`: that person holds
    /// every declared duty.
    StandsNoModerator,
    /// The record concludes nothing and seats nobody, for this reason.
    Refused(FoundingRefusal),
}

/// The one public reading of a community's founding record `r` (CC 4.5.4 "What the five lines give"), over `rows`, the
/// concluded rows of its own past: [`FoundingReading::Stands`], [`FoundingReading::StandsNoModerator`] or
/// [`FoundingReading::Refused`] with its reason. The seat rule reads the same refusal and a refused record concludes nothing.
/// Only a community's own founding record (scope `member` or any but `duty`; not a family's, a key's roster, the older
/// presentation of scope `duty`) is asked, and a later version of one that carries `duty_holders`. A key the record lists or that
/// signed it is a node's or an agent's AT THE RECORD: by a word of the key ([`word_of`]) that is among `rows`, the record's own past
/// (`KEY_KIND.md` 5f). A word that is held and is not in the record's past changes nothing here, so a caller MUST pass the record's
/// own past and nothing beside it. `_spec` is read no more. The Python twin is `seat.founding_refusal`.
pub fn founding_reading<R: SeatRow, S: CutSpec<R>>(law: &SeatLaw, _spec: &S, rows: &[&R], r: &R) -> FoundingReading {
    let get = |i: &R::Id| if i == r.id() { Some(r) } else { rows.iter().copied().find(|q| q.id() == i) };
    if let Some(why) = founding_refusal(law, rows, &get, r) {
        return FoundingReading::Refused(why);
    }
    if r.seat_kind() == SeatKind::Offer && founding_community(law, r) && !r.duty_holders_carried() {
        // (the signers are read at the record: a word of the key in the record's own past, `KEY_KIND.md` 5f)
        let own: Vec<&R> = rows.iter().copied().chain(core::iter::once(r)).collect();
        let recs = placed_records(law, &own, r);
        if listed_persons(r, &recs) > 1 {
            return FoundingReading::StandsNoModerator;
        }
    }
    FoundingReading::Stands
}

/// The number of listed persons that signed founding record `r`: a key it lists and signed that is no node's and no agent's at
/// the record (`recs`: what the record gives each key it lists, [`placed_records`]; CC 3.2 "Infrastructure does not vote").
fn listed_persons<R: SeatRow>(r: &R, recs: &Records<R>) -> usize {
    signers(r).iter().filter(|k| r.to().contains(*k) && !not_a_person::<R>(recs, k)).count()
}

/// `r` is a community's own founding record that CC 4.5.4's five lines read: a founding offer of the record's own
/// (`Conf::Own`), of the community kind, whose scope is not the older presentation's `duty`.
fn founding_community<R: SeatRow>(law: &SeatLaw, r: &R) -> bool {
    let get = |i: &R::Id| if i == r.id() { Some(r) } else { None };
    founding(r)
        && r.conf() == Some(Conf::Own)
        && r.scope().is_some_and(|s| s.as_ref() != "duty")
        && kind_of(law, &get, &Obj::Row(r.id().clone())) == Some(CommunityKind::Community)
}

/// The keys that own key `k` by an unwithdrawn owner binding (an offer of scope `owner` over `k`, naming its owner in `to`) among
/// `rows`, the founding record's own past. The Python twin is `seat.agent_owners`.
fn agent_owners<R: SeatRow>(rows: &[&R], k: &R::Key) -> BTreeSet<R::Key> {
    let all: Vec<&R> = rows.to_vec();
    let gone: BTreeSet<&R::Id> =
        all.iter().filter(|q| q.seat_kind() == SeatKind::Withdraw).filter_map(|q| q.target()).collect();
    all.iter()
        .copied()
        .filter(|q| binding_row(*q) && q.obj() == Some(Obj::Key(k.clone())) && !gone.contains(q.id()))
        .flat_map(|q| q.to().iter().cloned())
        .collect()
}

/// A founding record's `duty_holders` entries read by the text: `(held, dropped)`. `held` is a map from each duty the
/// record names to the keys that hold it (a listed member that signed the record; an agent's key only where its owner
/// signed too); `dropped` the `(duty, key, reason)` of every entry that concludes nothing for that entry only: a node's key
/// and an agent's key whose owner did not sign. A key that is neither dropped nor a listed signer holds nothing
/// ([`FoundingRefusal::DutyHolderNotSigner`] asks whether the record names one). `rows` as [`founding_reading`]. The Python
/// twin is `seat.founding_entries`.
#[allow(clippy::type_complexity)]
pub fn founding_entries<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    _spec: &S,
    rows: &[&R],
    r: &R,
) -> (BTreeMap<String, BTreeSet<R::Key>>, Vec<(String, R::Key, EntryDropped)>) {
    let own: Vec<&R> = rows.iter().copied().chain(core::iter::once(r)).collect();
    let recs = placed_records(law, &own, r);
    entries_read(rows, r, &recs)
}

#[allow(clippy::type_complexity)]
fn entries_read<R: SeatRow>(
    rows: &[&R],
    r: &R,
    recs: &Records<R>,
) -> (BTreeMap<String, BTreeSet<R::Key>>, Vec<(String, R::Key, EntryDropped)>) {
    let sigs = signers(r);
    let (mut held, mut dropped): (BTreeMap<String, BTreeSet<R::Key>>, Vec<(String, R::Key, EntryDropped)>) =
        (BTreeMap::new(), Vec::new());
    for (d, ks) in r.duty_holders() {
        let ok = held.entry(String::from(d.as_ref())).or_default();
        for k in ks {
            // at the record: a word of the key in the record's own past (`KEY_KIND.md` 5f)
            let (node, agent) = recs.get(k).copied().unwrap_or((false, false));
            if node {
                dropped.push((String::from(d.as_ref()), k.clone(), EntryDropped::Node));
            } else if agent && agent_owners(rows, k).is_disjoint(&sigs) {
                dropped.push((String::from(d.as_ref()), k.clone(), EntryDropped::AgentOwnerUnsigned));
            } else if sigs.contains(k) && r.to().contains(k) {
                ok.insert(k.clone());
            }
        }
    }
    (held, dropped)
}

/// The facts of one version of a room's record that `public_rooms` reads, from a row (the seating and the subkind it states). A LATER
/// version states no seating here: "a later version of its record that states another `membership` concludes nothing" is not asked of
/// the subkind (the reference is `seat.public_declaration`). The kind is a community's: the refusals of the other kinds are not asked.
fn record_version<R: SeatRow>(r: &R, founding_record: bool) -> crate::public_rooms::Version<'_> {
    crate::public_rooms::Version {
        kind: crate::public_rooms::Kind::Community,
        membership: (founding_record && r.private_room()).then_some(crate::public_rooms::Seating::Private),
        cohort_subkind: r.cohort_subkind().map(|w| w.as_ref()),
    }
}

/// The refusal of a record's declaration of who reads its room, asked of [`crate::public_rooms::declaration`] and nothing else: a
/// founding record that states `membership: private` with `cohort_subkind: public` is refused ([`FoundingRefusal::MembershipPrivateRefused`],
/// answer 5); a later version of a community's record (scope `record`) that states another `cohort_subkind` than the first version's
/// concludes nothing ([`FoundingRefusal::SubkindAfterFounding`], answer 4). CIRISConstitution#338. `None`: the record stands as it did. The
/// reference is `seat.public_declaration`. `get` finds a row among the record's own past.
fn public_declaration<'r, R: SeatRow + 'r>(get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &R) -> Option<FoundingRefusal> {
    use crate::public_rooms::{declaration, DeclarationRefusal, Declared};
    let declared = if founding(r) {
        declaration(&record_version(r, true), None)
    } else {
        let Some(Obj::Row(id)) = r.obj() else { return None };
        let first = get(&id).filter(|f| founding(*f))?;
        declaration(&record_version(r, false), Some(&record_version(first, true)))
    };
    match declared {
        Declared::Stands => None,
        Declared::ConcludesNothing => Some(FoundingRefusal::SubkindAfterFounding),
        Declared::Refused(DeclarationRefusal::PrivateRefused) => Some(FoundingRefusal::MembershipPrivateRefused),
        // (a community's record: the kinds that carry no `membership` are not asked)
        Declared::Refused(DeclarationRefusal::NotACommunity) => None,
    }
}

/// Whether the consent of key `key` to a roster seat over `obj` counts (CC 4.4.3.6: "In a public room (CC 3.2) a joiner's acceptance counts
/// only from a key whose occurrence sits on a node with a live federation-scope owner-binding"). THE ONE place the seat rule asks: the
/// answer is [`crate::public_rooms::acceptance_counts`], asked of the room's FIRST record (`get` finds it; a later version is read by
/// nobody: [`crate::public_rooms::reads`]), with the host's facts of the key ([`CutSpec::joiner_nodes`]). A room whose first record does
/// not declare it public: every consent counts, as before. A refused record is nobody's: nothing counts. The reference is
/// `seat.public_consent`.
pub(crate) fn public_consent<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    spec: &S,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    obj: &ObjOf<R>,
    key: &R::Key,
) -> bool {
    use crate::public_rooms::{acceptance_counts, reads, Acceptance};
    let Obj::Row(id) = obj else { return true };
    let Some(g) = get(id) else { return true };
    match reads(&record_version(g, true), &[]) {
        Ok(reading) => acceptance_counts(reading, &spec.joiner_nodes(key)) == Acceptance::Counts,
        Err(_) => false,
    }
}

/// Offer `o` is an admission of a joiner to a roster seat: `member` or `agent` over a room whose record it is not (a room's founding row is
/// its founders' own signatures: PUBLIC_ROOMS.md, Open). The reference is `seat.joiner_asked`.
fn joiner_asked<R: SeatRow>(o: &R) -> bool {
    !founding(o) && o.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == AGENT)
}

/// The reason founding record `r` is refused whole, or `None` ([`founding_reading`]). `get` finds a row among `rows`.
fn founding_refusal<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    rows: &[&R],
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    r: &R,
) -> Option<FoundingRefusal> {
    if r.seat_kind() != SeatKind::Offer {
        return None;
    }
    if !founding(r) {
        // a later version of a community's record that carries `duty_holders`, even empty
        let community = r.obj().is_some_and(|o| kind_of(law, get, &o) == Some(CommunityKind::Community));
        let record = community && r.scope().is_some_and(|s| s.as_ref() == "record");
        if record && r.duty_holders_carried() {
            return Some(FoundingRefusal::DutyHoldersAfterFounding);
        }
        return if record { public_declaration(get, r) } else { None };
    }
    if !founding_community(law, r) {
        return None;
    }
    if let Some(why) = public_declaration(get, r) {
        return Some(why);
    }
    // the older presentation (a record stored before the map was written) stands as it did
    if !r.duty_holders_carried() {
        return None;
    }
    // (the signers and the entries are read at the record: `KEY_KIND.md` 5f)
    let own: Vec<&R> = rows.iter().copied().chain(core::iter::once(r)).collect();
    let named = placed_records(law, &own, r);
    let entries = r.duty_holders();
    if !entries.iter().any(|(_, ks)| !ks.is_empty()) {
        // several listed persons sign it and it names none; one person signing may name none
        return (listed_persons(r, &named) >= 2).then_some(FoundingRefusal::DutyHoldersUnnamed);
    }
    let (held, dropped) = entries_read(rows, r, &named);
    let sigs = signers(r);
    if entries.iter().any(|(d, ks)| {
        ks.iter().any(|k| !sigs.contains(k) && !dropped.iter().any(|(dd, kk, _)| dd.as_str() == d.as_ref() && kk == k))
    }) {
        return Some(FoundingRefusal::DutyHolderNotSigner);
    }
    let declared = record_duties(r).into_iter().filter(|d| *d != "moderate");
    if core::iter::once("moderate").chain(declared).any(|d| held.get(d).is_none_or(|ks| ks.is_empty())) {
        return Some(FoundingRefusal::DutyUnheld);
    }
    None
}

/// A founding record one person signs with no `duty_holders` map (CC 4.5.4): a community's founding row (scope
/// `member`) whose `to` is one key, signed by that key. Who else signed it is nothing to it: a key the record doesn't
/// list has no part in it. The older presentation, a lone founder's row of scope `duty`, is read as before.
fn lone_founding<R: SeatRow>(o: &R) -> bool {
    // a family holds no duty seat (F4)
    founding(o)
        && o.group_kind().is_none_or(|k| k.as_ref() != "family")
        && o.duty_holders().is_empty()
        && o.scope().map(|s| s.as_ref()) == Some("member")
        && o.to().len() == 1
        && signed_by(o, &o.to()[0])
}

/// The scopes offer `o` seats key `k` in (`signed`: k signed it). One, the offer's own scope, for every offer
/// but a founding row. A founding row seats by the signatures on it (CC 3.1.3.2: a listed key that did not sign
/// is `membership_founding_member_unsigned`, and joins by an ordinary admission): a listed member who did not
/// sign it in nothing, whatever it accepts later; one who signed it in its own scope, and where it has a
/// `duty_holders` map, in each duty whose entry names it. The lone signer of a record with no map holds
/// `moderate` and each duty its record declares ([`SeatRow::duties`]), not the law's other named duties.
fn seat_scopes<'a, R: SeatRow>(o: &'a R, k: &R::Key, signed: bool) -> Vec<Sc<'a, R::Word>> {
    let Some(own) = o.scope() else { return Vec::new() };
    if o.merge() {
        let mut out = Vec::new();
        if o.merge_members().contains(k) {
            out.push(Sc::Row(own));
        }
        return out;
    }
    if !founding(o) {
        // an admission carrying `role: founder` (a family's one-row founder admission) seats the founder role too; a
        // founders' amendment of an infrastructure record (scope `record`) seats its keys as founders
        // (only on a counted row: an own or uncounted offer's role seats nothing)
        if let Some(role) =
            role_of(o).filter(|x| (x.as_ref() == "founder" || x.as_ref() == OFFICER) && o.conf() == Some(Conf::Group))
        {
            match own.as_ref() {
                "member" => return alloc::vec![Sc::Row(own), Sc::Row(role)],
                "record" => return alloc::vec![Sc::Row(role)],
                _ => {}
            }
        }
        return alloc::vec![Sc::Row(own)];
    }
    if !signed {
        return Vec::new();
    }
    if lone_founding(o) {
        let mut out = alloc::vec![Sc::Row(own), Sc::Moderate];
        out.extend(
            o.duties()
                .iter()
                .filter(|d| *d != own && d.as_ref() != "moderate" && declares_duty(d.as_ref()))
                .map(Sc::Row),
        );
        return out;
    }
    if o.duty_holders().is_empty() {
        return alloc::vec![Sc::Row(own)];
    }
    let mut out = alloc::vec![Sc::Row(own)];
    out.extend(o.duty_holders().iter().filter(|(d, ks)| ks.contains(k) && d != own).map(|(d, _)| Sc::Row(d)));
    out
}

/// A family's founder role conferred after founding (a promotion, or an admission carrying the role): a seat of scope
/// `founder` over a family that stands only on the member's seat, and ends with the member's stay (F1).
fn family_role_seat<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, o: &R, sc: &str) -> bool {
    // a family's founder role, or an affiliation's officer role (CC 4.4.3.12), conferred after founding
    !founding(o)
        && o.obj().and_then(|ob| row_of(by, &ob)).is_some_and(|g| {
            (sc == "founder" && g.group_kind().is_some_and(|k| k.as_ref() == "family"))
                || (sc == OFFICER && g.declared_cohort().is_some_and(|c| c.as_ref() == "affiliations"))
        })
}

/// A duty seat a founding row gives by its `duty_holders` map, or to its lone signer: a seat of that row in a
/// scope not its own.
fn founding_duty<R: SeatRow>(o: &R, sc: &str) -> bool {
    (!o.duty_holders().is_empty() || lone_founding(o)) && founding(o) && o.scope().map(|x| x.as_ref()) != Some(sc)
}

/// A seat placed over a community by its duty holders: the object is a founding row seating duty holders,
/// and the scope is any but the roster's own.
pub(crate) fn duty_seat<R: SeatRow>(law: &SeatLaw, by: &BTreeMap<&R::Id, &R>, o: &R) -> bool {
    placed_in_duty_room(by, o) && o.scope().is_none_or(|s| !law.roster_seats.iter().any(|x| x == s.as_ref()))
}

fn placed_in_duty_room<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, o: &R) -> bool {
    let Some(obj) = o.obj() else { return false };
    row_of(by, &obj).is_some_and(|g| g.id() != o.id()) && duty_room(by, &obj)
}

/// [`duty_seat`] read without the law, by the Constitution's roster scopes: [`ends_of`] is handed no law.
fn placed_duty<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, o: &R) -> bool {
    placed_in_duty_room(by, o) && o.scope().is_none_or(|s| !["member", AGENT, "node"].contains(&s.as_ref()))
}

/// A community whose founding row seats duty holders: the only place the duty rules engage. A founding row
/// of scope `duty`, or one whose `duty_holders` map names a holder.
fn duty_room<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, obj: &ObjOf<R>) -> bool {
    community(by, obj)
        && row_of(by, obj)
            .is_some_and(|g| g.scope().map(|s| s.as_ref()) == Some("duty") || lists_holders(g) || lone_founding(g))
}

/// A community: an object that is its own founding row. The duty-seat rule (a duty seat stands only on the
/// roster's seat; an end of the stay ends the duty seats before it) reaches every community, whatever its
/// founding row seats (CC 4.5.4: "a non-member holds no duty").
fn community<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, obj: &ObjOf<R>) -> bool {
    row_of(by, obj).is_some_and(|g| g.seat_kind() == SeatKind::Offer && founding(g))
}

/// A duty seat proper, the seat of `o` in scope `sc`: over a community, a seat of another row whose scope is
/// no roster seat and makes its holder a duty holder, or a duty seat a founding row gives by its
/// `duty_holders` map. The seat the membership rule reaches, in every community. (Who may confer it is
/// [`duty_seat`]'s, and that is unchanged.)
fn duty_held<R: SeatRow>(law: &SeatLaw, by: &BTreeMap<&R::Id, &R>, o: &R, sc: &str) -> bool {
    if founding_duty(o, sc) || family_role_seat(by, o, sc) {
        return true;
    }
    let Some(obj) = o.obj() else { return false };
    let roster = o.scope().is_some_and(|s| law.roster_seats.iter().any(|x| x == s.as_ref()));
    community(by, &obj) && !founding(o) && !roster && law.is_duty(sc, &declared(by, &obj))
}

/// Row `r` hangs from a root grant's seat: following `under` from it reaches a row of conf `Root` (the walk visits each row
/// once).
/// [`under_root`] over a row lookup `get` in place of the map of the rows.
fn under_root_get<'r, R: SeatRow + 'r>(get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &'r R) -> bool {
    let mut seen: Vec<&R::Id> = Vec::new();
    let mut at = r;
    while let Some(u) = at.under() {
        if seen.contains(&u) {
            return false;
        }
        seen.push(u);
        let Some(up) = get(u) else { return false };
        if up.conf() == Some(Conf::Root) {
            return true;
        }
        at = up;
    }
    false
}

fn under_root<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, r: &R) -> bool {
    let mut seen: Vec<&R::Id> = Vec::new();
    let mut at = r;
    while let Some(u) = at.under() {
        if seen.contains(&u) {
            return false;
        }
        seen.push(u);
        let Some(&up) = by.get(u) else { return false };
        if up.conf() == Some(Conf::Root) {
            return true;
        }
        at = up;
    }
    false
}

/// CC 4.5.5: "A deputy's edge names the edge it hangs from, its delegator's seat edge, in `refs.also.under`. A conferral of
/// a seat names no row there, so a duty-scoped `delegates_to` that names one seats nobody." An offer over a community (not
/// its founding row) whose scope is a duty there and that states `under` concludes nothing, whoever signs it (`Conf::Own`
/// or `Conf::Seat`), accepted or not, the lone holder included. Not touched: a scope that is no duty, a counted row, a row
/// stating no `under`, and a hop that hangs from a root grant's seat (CC 3.2, "A chain from a root grant": the charter's
/// `sub_delegation` and the scopes it carries decide it). The Python twin is `seat.deputy_edge`.
fn deputy_edge<R: SeatRow>(law: &SeatLaw, by: &BTreeMap<&R::Id, &R>, r: &R) -> bool {
    if r.under().is_none() || !matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat)) || founding(r) {
        return false;
    }
    let Some(obj) = r.obj() else { return false };
    let Some(sc) = r.scope() else { return false };
    community(by, &obj) && law.is_duty(sc.as_ref(), &declared(by, &obj)) && !under_root(by, r)
}

/// The seat of offer `o` in scope `s` is the roster's own over a community: a scope its duty holders do not
/// place, or the founding row's own scope where it holds `member`. Every other seat over the community is a
/// duty seat.
fn roster_seat<R: SeatRow>(law: &SeatLaw, o: &R, s: &str) -> bool {
    let roster = law.roster_seats.iter().any(|x| x == s);
    let own = (o.obj() == Some(Obj::Row(o.id().clone())) && o.scope().map(|x| x.as_ref()) == Some(s)) || roster;
    own && (roster || covers(s, "member") || law.holds.get(s).is_some_and(|h| h.iter().any(|x| x == "member")))
}

/// The presence a seat `sc` of offer `o` is in its room, compared by what the scopes hold and not by name:
/// [`AGENT`] for an agent's seat; `member` for a roster seat that is or holds membership (`member`, a founding
/// scope holding it, as the founding `duty` seat does, `founder` where it holds `member`); another roster seat's
/// own name; `None` for a seat that is no presence (a duty, a detector).
fn seat_class<'s, R: SeatRow>(law: &SeatLaw, o: &R, sc: &'s str) -> Option<&'s str> {
    if sc == AGENT {
        return Some(AGENT);
    }
    let holds_member = covers(sc, "member") || law.holds.get(sc).is_some_and(|h| h.iter().any(|x| x == "member"));
    if roster_seat(law, o, sc) {
        return Some(if holds_member { "member" } else { sc });
    }
    (holds_member && !law.is_duty(sc, &[])).then_some("member")
}

/// Key `k` consented to offer `t`: it signed it, or an acceptance of it by `k` is in the withdrawal's own
/// concluded past (`before`: one naming it, or a standing acceptance the offer names, of its scope and object). A
/// withdrawal of an offer `k` never consented to is a decline: it ends that offer for `k` and nothing else, and is
/// no end of a stay.
///
/// An acceptance is a person's from any live device: `signs` gives the keys the acceptance's signer signs as.
fn consented<R: SeatRow>(
    by: &BTreeMap<&R::Id, &R>,
    t: &R,
    k: &R::Key,
    before: &dyn Fn(&R) -> bool,
    signs: &dyn Fn(&R) -> BTreeSet<R::Key>,
) -> bool {
    signed_by(t, k)
        || by.values().any(|a| {
            a.seat_kind() == SeatKind::Accept
                && (a.signer() == k || signs(*a).contains(k))
                && before(*a)
                && (a.of() == Some(t.id())
                    || (a.of().is_none()
                        && t.names().contains(a.id())
                        && a.scope() == t.scope()
                        && a.obj().is_none_or(|x| Some(x) == t.obj())))
        })
}

/// The keys a row's signer signs as when no person is read: itself alone.
fn own_signs<R: SeatRow>(w: &R) -> BTreeSet<R::Key> {
    core::iter::once(w.signer().clone()).collect()
}

/// Row `r` is about a list of keys: a change of it, a row that answers, accepts, withdraws or lands one, and a row about such a row in turn (the withdrawal of an answer): what
/// the row is about, followed down to the first that names an object, as [`room_of_row`] follows it. The reference is `seat.about_list`.
fn of_list<'r, R: SeatRow + 'r>(law: &SeatLaw, get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &R) -> bool {
    let below = |r: &R| r.target().or(r.of()).or(r.answers()).or(r.landing().map(|(op, _)| op)).cloned();
    let listed = |o: &ObjOf<R>| is_self_kind(kind_of(law, &|i: &R::Id| get(i), o));
    if let Some(o) = r.obj() {
        return listed(&o);
    }
    let (mut at, mut seen) = (below(r), BTreeSet::new());
    while let Some(q) = at.filter(|i| seen.insert(i.clone())).and_then(|i| get(&i)) {
        if let Some(o) = q.obj() {
            return listed(&o);
        }
        at = below(q);
    }
    false
}

/// The keys a row's signer signs as, for a row among `rows`, a past (`past(a, b)`: a is in b's past), or what a reader holds. An ACCEPTANCE is read over its
/// own past, and no row beside it or after it takes it back (R3a). A LEAVING is an act, read as a reader who holds `rows` reads it (R3; [`act_signs_held`]):
/// its person's, from any live device, and nobody's where the person takes that device off the list beside it. Both are read over the leaving's own past alone
/// where no row of a list stands beside it, which is the same. Kept per row. The Python twin is `seat.signs_as` (`held`: the rows).
fn signs_by_past<'s, 'r: 's, R: SeatRow, S: CutSpec<R>>(
    rows: &'s [&'r R],
    past: &'s dyn Fn(&R::Id, &R::Id) -> bool,
    law: &'s SeatLaw,
    spec: &'s S,
) -> impl Fn(&R) -> BTreeSet<R::Key> + 's {
    let memo: core::cell::RefCell<BTreeMap<R::Id, BTreeSet<R::Key>>> = core::cell::RefCell::new(BTreeMap::new());
    // the rows of lists of keys, and the rows as a set of their own: each made once, where a leaving asks for it
    let lists: core::cell::OnceCell<Vec<&'s R>> = core::cell::OnceCell::new();
    let held: core::cell::OnceCell<Concluded<'s, R>> = core::cell::OnceCell::new();
    move |w: &R| {
        if let Some(v) = memo.borrow().get(w.id()) {
            return v.clone();
        }
        // (a row about a list of keys is read by its own past alone: that list is what a link is read from, and to read it from everything held would ask it of itself)
        let by = |i: &R::Id| rows.iter().copied().find(|q| q.id() == i).map(|q| -> &'s R { q });
        let beside = w.seat_kind() == SeatKind::Withdraw
            && lists
                .get_or_init(|| {
                    let by: BTreeMap<&R::Id, &'s R> = rows.iter().map(|q| (q.id(), *q)).collect();
                    let all = rows.iter().map(|q| -> &'s R { q });
                    all.filter(|q| of_list(law, &|i: &R::Id| by.get(i).copied(), *q)).collect()
                })
                .iter()
                .any(|q| q.id() != w.id() && !past(q.id(), w.id()))
            && !of_list(law, &by, w);
        if beside {
            let set = held.get_or_init(|| concluded_in(spec.order(), rows.iter().map(|q| -> &'s R { q })));
            if let Some(at) = set.g.idx(w.id()) {
                let v = act_signs_held(set, law, spec, at, w.signer());
                memo.borrow_mut().insert(w.id().clone(), v.clone());
                return v;
            }
        }
        let own: Vec<&R> = rows.iter().copied().filter(|q| q.id() != w.id() && past(q.id(), w.id())).collect();
        // the links a rule reads beside its past ([`CutSpec::links`]) are not read here: whose stay a row ends is fixed by the
        // row's own past
        let mut pers = Persons::over(&own, law, spec, None, kv_of::<R, _>(spec));
        pers.far = None;
        let v = signs_row(&own, law, spec, w, w.signer(), &pers, &|_| None);
        memo.borrow_mut().insert(w.id().clone(), v.clone());
        v
    }
}

/// [`roster_seat`] in the offer's own scope.
fn roster_offer<R: SeatRow>(law: &SeatLaw, o: &R) -> bool {
    o.scope().is_some_and(|s| roster_seat(law, o, s.as_ref()))
}

/// Whether withdrawal `w` is its signer's own end of a stay as a member, and of which community: a withdrawal
/// by a key of an offer of the roster's seat that names it, or of its own acceptance of one (the offer the
/// acceptance names, or a standing acceptance's own scope and object). `before(a)`: row `a` is concluded and in
/// `w`'s past; the consent a withdrawal ends is read there only (a row written after it, or one that concludes
/// nothing, is none).
pub(crate) fn stay_end<R: SeatRow>(
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &R>,
    w: &R,
    before: &dyn Fn(&R) -> bool,
) -> Option<ObjOf<R>> {
    stay_end_as(law, by, w, w.signer(), before, &own_signs::<R>)
}

/// [`stay_end`] for each key whose seats the withdrawal ends (`lvw`, [`leaves`]): the key and the community of
/// each stay it ends. A person's own end of its stay is its person's, from any live device.
pub(crate) fn stay_end_by<R: SeatRow>(
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &R>,
    w: &R,
    lvw: &BTreeSet<R::Key>,
    before: &dyn Fn(&R) -> bool,
    signs: &dyn Fn(&R) -> BTreeSet<R::Key>,
) -> Vec<(R::Key, ObjOf<R>)> {
    lvw.iter().filter_map(|k| stay_end_as(law, by, w, k, before, signs).map(|o| (k.clone(), o))).collect()
}

/// [`stay_end`] read for the key `k` the signer signs as; `signs` gives the keys an acceptance's signer signs as.
pub(crate) fn stay_end_as<R: SeatRow>(
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &R>,
    w: &R,
    k: &R::Key,
    before: &dyn Fn(&R) -> bool,
    signs: &dyn Fn(&R) -> BTreeSet<R::Key>,
) -> Option<ObjOf<R>> {
    // a resignation names no target (ruled): it ends the signer's stay in the group it names, and concludes only where
    // a stay stands at its head ([`resignation_concludes`]), so a concluded one ends that stay
    if w.target().is_none() && w.resigns() {
        let obj = w.obj()?;
        return community(by, &obj).then_some(obj);
    }
    let mut t = *by.get(w.target()?)?;
    // a withdrawal that names a duty seat lays down that seat, and the stay goes on
    // and one naming a roster scope ends the stay only where its target gives the signer that seat
    if let Some(ws) = w.scope() {
        let offer = t.seat_kind() == SeatKind::Offer;
        if !(offer
            && roster_seat(law, t, ws.as_ref())
            && seat_scopes(t, k, signed_by(t, k)).iter().any(|s| s.s() == ws.as_ref()))
        {
            return None;
        }
    }
    if t.seat_kind() == SeatKind::Accept && t.signer() == k {
        match t.of() {
            Some(of) => t = *by.get(of)?,
            None => {
                let (obj, s) = (t.obj()?, t.scope()?);
                let roster = law.roster_seats.iter().any(|x| x == s.as_ref());
                // a standing acceptance withdrawn ends a stay only where an offer seating k named it
                let used = by.values().any(|m| {
                    m.seat_kind() == SeatKind::Offer
                        && m.obj().as_ref() == Some(&obj)
                        && m.to().contains(k)
                        && m.scope() == Some(s)
                        && m.names().contains(t.id())
                        && before(*m)
                });
                return (roster && community(by, &obj) && used).then_some(obj);
            }
        }
    }
    if t.seat_kind() != SeatKind::Offer || !t.to().contains(k) || !consented(by, t, k, before, signs) {
        return None; // a key that never consented to the offer it withdraws declines it
    }
    let obj = t.obj()?;
    (community(by, &obj) && roster_offer(law, t)).then_some(obj)
}

/// The seats a resignation `w` ends ([`SeatRow::resigns`]; CC 3.1.3.2, the ruling that a resignation names no
/// target): the offers among `by` that give its signer a `member` or `agent` seat over the group it names, which the
/// signer consented to by `w` ([`consented`]) and which stand at the roster heads it names (an offer that is a head
/// or in a head's past, `in_past(a, b)`: a in the past of b). A stay seated after those heads is no stay at them, and
/// an earlier stay already ended is the seat rule's to refuse ([`resignation_concludes`]). The one derivation of the
/// target G9 once had the store write; empty for any row but a resignation.
pub(crate) fn resigned_stays<'a, R: SeatRow>(
    by: &BTreeMap<&R::Id, &'a R>,
    in_past: &dyn Fn(&R::Id, &R::Id) -> bool,
    w: &R,
) -> Vec<&'a R> {
    resigned_stays_by(by, in_past, w, &own_signs(w), &own_signs::<R>, None)
}

/// [`resigned_stays`] for the party that leaves: `lvw` the keys whose seats it ends ([`leaves`]), and `kind` whether it leaves as a machine, which ends its
/// machine's seats and nobody else's; a person's leaving ends no machine's seat (`KEY_IN_ROOM.md` 5). `None`: both, for a caller that reads keys alone.
pub(crate) fn resigned_stays_by<'a, R: SeatRow>(
    by: &BTreeMap<&R::Id, &'a R>,
    in_past: &dyn Fn(&R::Id, &R::Id) -> bool,
    w: &R,
    lvw: &BTreeSet<R::Key>,
    signs: &dyn Fn(&R) -> BTreeSet<R::Key>,
    kind: Option<(&SeatLaw, bool)>,
) -> Vec<&'a R> {
    if w.seat_kind() != SeatKind::Withdraw || w.target().is_some() || !w.resigns() {
        return Vec::new();
    }
    let Some(obj) = w.obj() else { return Vec::new() };
    by.values()
        .copied()
        .filter(|o| {
            // a person a family's lone landing seated is a member by the landing: it is the seat their resignation ends
            // (CC 3.3.4); the landing's proposal names the person, and the landing is a head or in a head's past
            let by_landing = o.landing().is_some_and(|(op, says)| {
                says.as_ref() == "landed"
                    && by.get(op).is_some_and(|pr| {
                        pr.seat_kind() == SeatKind::Proposal
                            && pr.obj().as_ref() == Some(&obj)
                            && lvw.iter().any(|k| pr.to().contains(k))
                    })
            });
            let stay = o.seat_kind() == SeatKind::Offer
                && o.obj().as_ref() == Some(&obj)
                && o.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == AGENT)
                && lvw.iter().any(|k| {
                    o.to().contains(k)
                        && kind.is_none_or(|(law, machine)| machine_place(law, by, in_past, *o, k) == machine)
                        && consented(by, o, k, &|a: &R| in_past(a.id(), w.id()), signs)
                });
            (stay || by_landing) && w.head().iter().any(|h| h == o.id() || in_past(o.id(), h))
        })
        .collect()
}

/// A resignation concludes only where a stay of its signer stands at the head it names: the signer holds the
/// `member` or `agent` seat over the group there ([`members_at`]), the head being the newest counted changes of the
/// group in its past (H4, as every withdrawal of a seat over a community), and some seat of the signer there is one it
/// ends ([`resigned_stays`]). Where none stands, it concludes nothing: it never reaches back to an earlier stay.
fn resignation_concludes<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    by: &BTreeMap<&R::Id, &R>,
    r: &R,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let Some(room) = r.obj() else { return false };
    if !community(by, &room) || r.head().is_empty() || r.scope().is_some() {
        return false;
    }
    let void = cache.map(|c| c.current_void()).unwrap_or_default();
    if newer_head_in_past_v(p, law, &room, r.head(), &signers(r), &void) {
        return false;
    }
    // a person resigns from any live device: the signer signs as itself and the person it speaks for
    let rows: Vec<&R> = p.rows().collect();
    let machine = signs_machine(&rows, law, spec, r, r.signer());
    let lvw = leaves(&rows, None, law, spec, r, &signs_on(&rows, law, spec, r, r.signer()));
    let in_p = |a: &R::Id, b: &R::Id| p.past(a, b);
    let sg = signs_by_past(&rows, &in_p, law, spec);
    // a stay of the party that leaves: one of its keys seated at the heads, in a place of the kind it leaves as
    let stands = ["member", AGENT].into_iter().any(|sc| {
        let m = members_at_with(p, law, spec, &room, r.head(), sc, cache);
        let pl = if sc == AGENT || m.is_empty() {
            BTreeSet::new()
        } else {
            placed_at_with(p, law, spec, &room, r.head(), sc, false, cache)
        };
        lvw.iter().any(|k| m.contains(k) && (sc == AGENT || pl.contains(k)) == machine)
    });
    stands && !resigned_stays_by(by, &|a, b| p.past(a, b), r, &lvw, &sg, Some((law, machine))).is_empty()
}

/// The roster seat a key's own end of its stay ([`stay_end`]) ends: the scope the withdrawal names, or else the
/// scope of the offer it withdraws (through an acceptance, the offer accepted, or a standing acceptance's own).
fn end_scope<'a, R: SeatRow>(by: &BTreeMap<&R::Id, &'a R>, w: &'a R) -> Option<&'a R::Word> {
    if let Some(s) = w.scope() {
        return Some(s);
    }
    let t = *by.get(w.target()?)?;
    match (t.seat_kind(), t.of()) {
        (SeatKind::Accept, Some(of)) => {
            let o: &'a R = *by.get(of)?;
            o.scope()
        }
        _ => t.scope(),
    }
}

fn founding_many<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, obj: &ObjOf<R>) -> bool {
    row_of(by, obj).is_some_and(|g| {
        g.seat_kind() == SeatKind::Offer && g.obj() == Some(Obj::Row(g.id().clone())) && g.to().len() > 1
    })
}

fn own_keys<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, obj: &ObjOf<R>) -> BTreeSet<R::Key> {
    match obj {
        Obj::Key(k) => core::iter::once(k.clone()).collect(),
        Obj::Row(_) => match row_of(by, obj) {
            Some(g) => {
                let mut s = signers(g);
                s.extend(g.subjects().iter().cloned());
                s
            }
            None => BTreeSet::new(),
        },
    }
}

/// The seating rows whose stated end a landing has closed (CC 4.5.13: "The end a seat's own row states closes by the same two rows, the held row
/// naming the seating row. That end has run when the held row's `asserted_at` is not before it, and no node's clock is read. Until that landing
/// the seat stands for every row"; the landing names no head, answer 2 of the Constitution session of 2027-01-01 on CIRISConstitution#338: it is an end as a holder's withdrawal of the seat's row is, read in the rows that have it in their past). A held row ([`SeatRow::window_seat`]) of a seating
/// offer whose [`SeatRow::expires`] the held row's [`SeatRow::asserted`] is not before (an instant missing: not run), signed by a member of the
/// room at the newest counted changes of the held row's own past; a landing ([`SeatKind::WindowLanded`], [`SeatRow::window_held`]) signed by the
/// same key, that of the held row's person (answer 3). The rows are `cs`, concluded, of graph `g`: the seats read them all, an act's deputy chain reads its own past. Each roster is read over the rows in the held row's own past alone, so a reading below this one holds fewer rows and ends. The
/// Python twin is `seat.seat_end_closed`.
fn seat_end_closed<'a, R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'a, R>,
    cs: &[usize],
    law: &SeatLaw,
    spec: &S,
    by: &BTreeMap<&'a R::Id, &'a R>,
) -> BTreeSet<R::Id> {
    let mut out = BTreeSet::new();
    let kv = spec.key_view();
    let counts = |q: &R| kv.is_none_or(|kv| kv.counts(q.id(), q.signer()));
    for &hi in cs {
        let h = g.row(hi);
        if h.seat_kind() != SeatKind::WindowHeld {
            continue;
        }
        let Some(seat) = h.window_seat() else { continue };
        let Some(s) = by
            .get(seat)
            .copied()
            .filter(|s| s.seat_kind() == SeatKind::Offer && g.idx(s.id()).is_some_and(|si| cs.contains(&si)))
        else {
            continue;
        };
        let (Some(end), Some(at)) = (s.expires(), h.asserted()) else { continue };
        if at < end || !counts(h) {
            continue;
        }
        let Some(room) = s.obj() else { continue };
        let Obj::Row(room_id) = &room else { continue };
        // the member who signs: a member of the room at the newest counted changes in the held row's own past
        let before: Vec<usize> = cs.iter().copied().filter(|&q| g.in_past(q, hi)).collect();
        let decl = declared(by, &room);
        let chs: Vec<usize> = before
            .iter()
            .copied()
            .filter(|&q| change(law, g.row(q), &room, Some(decl.as_slice()), &|i: &R::Id| g.idx(i).map(|x| g.row(x))))
            .collect();
        let mut heads: Vec<R::Id> = chs
            .iter()
            .filter(|&&q| !chs.iter().any(|&q2| q2 != q && g.in_past(q, q2)))
            .map(|&q| g.row(q).id().clone())
            .collect();
        if heads.is_empty() {
            heads.push(room_id.clone());
        }
        let past = Past::new(g, hi, &before);
        let mem = members_at(&past, law, spec, &room, &heads, "member");
        let rows: Vec<&R> = before.iter().map(|&q| g.row(q)).filter(|q| !is_election(law, *q)).collect();
        let pp = Persons::of_row(&rows, law, spec, &room, Some(h), None);
        if pp.voices(&BTreeSet::from([h.signer().clone()]), &mem).is_empty() {
            continue;
        }
        let landed = cs.iter().any(|&li| {
            let l = g.row(li);
            l.seat_kind() == SeatKind::WindowLanded
                && l.window_held() == Some(h.id())
                && l.signer() == h.signer()
                && counts(l)
        });
        if landed {
            out.insert(s.id().clone());
        }
    }
    out
}

fn declared<'a, R: SeatRow>(by: &BTreeMap<&R::Id, &'a R>, obj: &ObjOf<R>) -> Vec<&'a str> {
    let Some(g) = row_of(by, obj) else { return Vec::new() };
    // `moderate` is "a duty every community's record declares" (CC 4.5.4), whatever the law's own list names: the
    // one-founder room's founder holds it, and holds it as a duty
    let every = community(by, obj).then_some("moderate");
    every.into_iter().chain(record_duties(g)).collect()
}

/// A roster scope (a member's, an agent's): never a duty a record declares, so a record's entry naming one is
/// ignored.
fn roster_word(d: &str) -> bool {
    d == "member" || d == AGENT
}

/// A name in a record's `duties` list that declares a duty (CC 4.5.13, Roles: "An `infra:*` name in it declares no duty,
/// since a capability is not a judgment"): not a roster scope, and not an `infra:*` name. Read as if absent, by every
/// reader of the list. The Python twin is `seat.record_duties`.
fn declares_duty(d: &str) -> bool {
    !roster_word(d) && !d.starts_with("infra:")
}

/// The duties record `g` declares ([`declares_duty`]), from the record the caller names: its first version, the
/// founding row (CC 4.5.13: "It is read from the record's first version alone. A later version that states another
/// list adds no duty and drops none"), never a later version of it. `moderate` is no entry of the list: [`declared`]
/// adds it.
fn record_duties<R: SeatRow>(g: &R) -> Vec<&str> {
    g.duties().iter().map(|d| d.as_ref()).filter(|d| declares_duty(d)).collect()
}

/// The family of an owner binding: the ownership family's pattern (CC 3.2; the Constitution's ruling for 0.5.1, the
/// family alone).
pub const OWNER_BINDING_FAMILY: &str = "ownership:{relation}:{target_kind}:{version}";

/// The one recogniser of an owner binding on the wire (CC 3.2, "Who owns a key"), BY ITS FAMILY ALONE (the
/// Constitution's ruling for 0.5.1): a row whose header family resolves ([`crate::audience::family_of`]) to the
/// ownership family, [`OWNER_BINDING_FAMILY`]. One row, two statements: the owned key's (the presented signer, its
/// `iss` the row's `sub`) and the owner's (the second consent). The payload table requires `delegation_purpose:
/// "owner_binding"` on that family, and the store's door refuses a row of it without that purpose, or one carrying
/// the purpose under another family, so the crate makes no second test: a `self:delegates_to` row with that purpose
/// is no binding. [`Seats`] reads no family: a store's [`SeatRow`] adapter presents each row this accepts as an
/// offer of scope `owner` over the owned key (its `sub`), which [`Seats::owner`], [`nodes_of`] and `standing` read.
/// An owner binding is placed by its own scope in `audience` and follows nothing.
pub fn owner_binding(family: &str) -> bool {
    crate::audience::family_of(family).is_some_and(|f| f.0 == OWNER_BINDING_FAMILY)
}

/// The live seats over a concluded set, for reader `own` (the reader's line), with the cut the caller's
/// [`CutSpec`] states. An immutable snapshot: what it reads is fixed when built, and its answers are kept
/// once asked, so its fields are read through methods.
pub struct Seats<'c, 'a, R: SeatRow, S: CutSpec<R>> {
    c: &'c Concluded<'a, R>,
    cut: Cut<'c, 'a, R, S>,
    law: &'c SeatLaw,
    spec: &'c S,
    by: BTreeMap<&'a R::Id, &'a R>,
    stale: BTreeSet<usize>,
    /// The counted changes of a list whose count is not met here (they are in `stale` too): open requests, or ones only a landing
    /// carries. What such a landing or approval changes is read with its request ([`roster_change`]).
    open_requests: BTreeSet<usize>,
    /// The landings of a list's one-day changes that this reading does not hold: undone, and carried by no count.
    undone: BTreeSet<usize>,
    /// The election's seatings that do not stand (C4, C5): they seat nobody and are no tip.
    beaten: BTreeSet<usize>,
    /// The moderators' lone removals the end rule holds out of force over this set ([`removal_in_force`]):
    /// they end nothing here, and a reading of one line of the set (a tip, the fold) leaves them out too.
    dropped: BTreeSet<R::Id>,
    /// The ends this roster TAKES, (key, row, object): its counted removals from a roster seat that count, are not
    /// void for the reader, not out of force and not contested, and the holders' own ends of a stay. The one reading
    /// of a departure: the election's close reads it, so the election and the roster cannot disagree.
    ended: Vec<(R::Key, usize, ObjOf<R>)>,
    /// The contested pairs of widenings ([`Seats::contested`]).
    contested: BTreeSet<(R::Id, R::Id)>,
    recs: Vec<Live<R::Id, R::Key, R::Word>>,
    /// Every founding record of one key read as its genesis head ([`head_map`]): a roster of a key is read at the one head, whichever
    /// record a row names, so the seats are kept over the head and every object asked is read there ([`Seats::al`]).
    hm: BTreeMap<R::Id, R::Id>,
    /// The rows the person-registration gate of the owner reading is read over, where the reader holds more than the
    /// set read ([`owner_at_rows`], T1 clarification, 2026-12-04): `None` reads it over `c`. Only that a registration
    /// is HELD is read there; every end stays in `c`.
    gate: Option<Vec<&'a R>>,
    /// Per live seat, whether it is a duty seat proper ([`duty_held`]): such a seat follows the folded roster.
    duty: Vec<bool>,
    /// [`Seats::tips`] and [`Seats::tips_common`] by object (and scope), kept once asked: the seats are fixed
    /// when built, and no reader enters either (the reader's line is in `stale`).
    tips_memo: RefCell<BTreeMap<ObjOf<R>, Vec<usize>>>,
    /// The landings that are the head of their change: a self roster's lone-path landing that stands, of a proposal its
    /// count did not land (with the roster each changes).
    lone_tips: Vec<(usize, ObjOf<R>)>,
    common_memo: CommonMemo<R>,
    fold_memo: CommonMemo<R>,
}

impl<'c, 'a, R: SeatRow, S: CutSpec<R>> Seats<'c, 'a, R, S> {
    /// Walk the live seats.
    pub fn new(c: &'c Concluded<'a, R>, law: &'c SeatLaw, spec: &'c S, own: Option<&R::Key>) -> Self {
        Self::build_r(c, law, spec, own, None, None, None, true, true)
    }

    /// The reader's roster (the ruling of 2026-11-27): [`Seats::new`] over the rows as they conclude for reader
    /// `own` ([`for_reader`] gives them, and the changes void for that reader, `reader`). A count that stands for
    /// this reader and not for a reader with no row is in its roster; one refused for it is not (CC 2.7.9).
    pub fn for_reader(
        c: &'c Concluded<'a, R>,
        law: &'c SeatLaw,
        spec: &'c S,
        own: &R::Key,
        reader: &BTreeSet<R::Id>,
    ) -> Self {
        Self::build_r(c, law, spec, Some(own), None, None, Some(reader), true, true)
    }

    /// [`Seats::new`], with the lone removals out of force given (`drop`) instead of judged over `c`: a reading
    /// of one line of a larger set, or (`Some` of none) of the set with every removal taken as made. `cache`:
    /// the members at a head, kept for every build below this one (the heads' pasts are the same in each), so a
    /// chain of lone removals is read in polynomial time.
    pub(crate) fn build(
        c: &'c Concluded<'a, R>,
        law: &'c SeatLaw,
        spec: &'c S,
        own: Option<&R::Key>,
        drop: Option<&BTreeSet<R::Id>>,
        cache: Option<&MembersAt<R>>,
    ) -> Self {
        Self::build_r(c, law, spec, own, drop, cache, None, false, true)
    }

    /// [`Seats::build`] that reads no family's lone admission (a landing of [`SeatRow`] proposals over a family seats
    /// nobody here). The persons a landing is judged by are read from seats built so ([`rosters_by_key`]): a landing does
    /// not give the persons that judge it, so the reading cannot ask itself.
    pub(crate) fn build_plain(
        c: &'c Concluded<'a, R>,
        law: &'c SeatLaw,
        spec: &'c S,
        own: Option<&R::Key>,
        drop: Option<&BTreeSet<R::Id>>,
        cache: Option<&MembersAt<R>>,
    ) -> Self {
        Self::build_r(c, law, spec, own, drop, cache, None, false, false)
    }

    /// [`Seats::build`] for a lone landing's own past, which shares `memo` with the reading that judges it.
    pub(crate) fn build_lone(c: &'c Concluded<'a, R>, law: &'c SeatLaw, spec: &'c S, memo: &LoneMemo<R::Id>) -> Self {
        Self::build(c, law, spec, None, None, Some(&MembersAt::with_lone(memo)))
    }

    #[allow(clippy::too_many_arguments)]
    fn build_r(
        c: &'c Concluded<'a, R>,
        law: &'c SeatLaw,
        spec: &'c S,
        own: Option<&R::Key>,
        drop: Option<&BTreeSet<R::Id>>,
        cache: Option<&MembersAt<R>>,
        reader: Option<&BTreeSet<R::Id>>,
        roster: bool,
        lone: bool,
    ) -> Self {
        // what is read of the lists is kept for this build and every reading below it, where the host's spec keeps none
        let host = spec;
        let lists = RosterMemo::default();
        let shared = crate::cut::WithRosters::new(spec, &lists);
        let spec = &shared;
        // what is judged of a family's lone landings is kept for this build and every build below it: where the caller gave
        // no reading state and a landing is held, a fresh one carries it
        let seeded = MembersAt::<R>::default();
        let cache = cache.or_else(|| {
            let landed = |&i: &usize| c.g.row(i).landing().is_some_and(|(_, says)| says.as_ref() == "landed");
            c.cs().iter().any(landed).then_some(&seeded)
        });
        let judged: LoneMemo<R::Id> = cache.map(|m| m.lone.clone()).unwrap_or_default();
        // the reader's line is read before the cut: a counted act void for this reader (behind its line, or built
        // on such an act, every row taken as counting) cuts nothing for it (CC 2.7.8). A counted row the reader
        // signed acknowledges the changes in its past but those void for it ([`ack_void`]), and, over the rows
        // concluded for the reader, those void for the reader
        // an election's seating sits on the line by the heads it names, as any roster change
        let except = |a: usize| -> BTreeSet<usize> { ack_void(c, law, spec, a, reader) };
        // every founding record of one key is the one genesis head of its roster (CC 2.4.1.1, CC 3.3.6.4; the ruling of 2026-12-18):
        // the rows stay as admitted, and this reading names them by their head
        let hm = head_map(law, c.cs().iter().map(|&i| c.g.row(i)));
        let al = |o: Option<ObjOf<R>>| -> Option<ObjOf<R>> { o.map(|o| alias_obj(&hm, o)) };
        let mut behind = if own.is_some() {
            line::void_except_p(
                c,
                &StrictSeatLine { law, spec, hm: &hm },
                &|a, b| head_id_in_past(c, &hm, a, b),
                own,
                |_| true,
                |_| false,
                &except,
            )
        } else {
            BTreeSet::new()
        };
        // a reader's roster reads S'' over the rows it holds: a change self-forked there cuts nothing and seats
        // nothing (a void change neither adds nor removes members); the readings of a line inside the kernel do not
        if roster {
            behind.extend(roster_void(c, law, spec, reader));
        }
        let cut = Cut::new_without(c, host, &behind);
        let g = &c.g;
        let by: BTreeMap<&'a R::Id, &'a R> = g.rows().iter().map(|r| (r.id(), *r)).collect();
        let cs = c.cs();
        // the duty seats whose own row states an end that a landing has closed (CC 4.5.13; `seat.py` `seat_end_closed`): they end as a withdrawal ends them
        let closed_ends = if cs.iter().any(|&i| g.row(i).window_seat().is_some()) {
            seat_end_closed(&c.g, cs, law, spec, &by)
        } else {
            BTreeSet::new()
        };
        // the concluded withdrawals by the row they withdraw, and the concluded acceptances by their signer
        let mut wd: BTreeMap<&R::Id, Vec<&R>> = BTreeMap::new();
        let mut acc: Vec<usize> = Vec::new();
        // the holders' own ends of a stay as a member: (withdrawal, key, community); the key is the one the
        // withdrawal's signer signs as (a person's own end of its stay is its person's, from any live device)
        let mut left: Vec<(usize, R::Key, ObjOf<R>)> = Vec::new();
        // the resignations a machine signed: each ends its machine's seats alone
        let mut machine_left: BTreeSet<usize> = BTreeSet::new();
        // one view of a seat end (r104): a lay-down behind the reader's line ends no seat in its roster, as it is no
        // vacancy for its elections ([`reader_ends`], the one function both read); the holder keeps the seat for it
        let re0: BTreeSet<R::Id> = match own {
            Some(k) if roster => reader_ends(c, law, spec, k, reader),
            _ => BTreeSet::new(),
        };
        // the keys a row's signer signs as: itself, and the person it speaks for over the rows held
        // read per act ([`act_signs`]: the link from everything held, an end that does not reach the act takes its
        // authority), once per row
        let sg_memo: core::cell::RefCell<BTreeMap<R::Id, BTreeSet<R::Key>>> = core::cell::RefCell::new(BTreeMap::new());
        let sg = |w: &R| -> BTreeSet<R::Key> {
            if let Some(v) = sg_memo.borrow().get(w.id()) {
                return v.clone();
            }
            let v = match g.idx(w.id()) {
                Some(at) => act_signs_held(c, law, spec, at, w.signer()),
                None => own_signs(w),
            };
            sg_memo.borrow_mut().insert(w.id().clone(), v.clone());
            v
        };
        // the keys whose seats in the room a withdrawal ends ([`leaves`]), once per row
        let lv_memo: core::cell::RefCell<BTreeMap<R::Id, BTreeSet<R::Key>>> = core::cell::RefCell::new(BTreeMap::new());
        let lv = |w: &R| -> BTreeSet<R::Key> {
            if let Some(v) = lv_memo.borrow().get(w.id()) {
                return v.clone();
            }
            let v = match g.idx(w.id()) {
                Some(i) => leaves_at(c, law, spec, i, &sg(w)),
                None => own_signs(w),
            };
            lv_memo.borrow_mut().insert(w.id().clone(), v.clone());
            v
        };
        for &i in cs {
            let r = g.row(i);
            match r.seat_kind() {
                SeatKind::Withdraw if re0.contains(r.id()) => {}
                SeatKind::Withdraw => {
                    if let Some(t) = r.target() {
                        wd.entry(t).or_default().push(r);
                    }
                    // a resignation names no target: it withdraws each stay it ends
                    let in_past = |a: &R::Id, b: &R::Id| g.idx(a).zip(g.idx(b)).is_some_and(|(a, b)| g.in_past(a, b));
                    if r.target().is_none() && r.resigns() {
                        let machine = c.signed(i).map(|s| s.machine).unwrap_or_else(|| {
                            let near: Vec<&R> =
                                cs.iter().copied().filter(|&q| g.in_past(q, i)).map(|q| g.row(q)).collect();
                            signs_machine(&near, law, spec, r, r.signer())
                        });
                        if machine {
                            machine_left.insert(i);
                        }
                        for t in resigned_stays_by(&by, &in_past, r, &lv(r), &sg, Some((law, machine))) {
                            wd.entry(t.id()).or_default().push(r);
                        }
                    }
                    let held_to = |a: &R| c.concluded_id(a.id()) && g.id_in_past(a.id(), i);
                    for (k, room) in stay_end_by(law, &by, r, &lv(r), &held_to, &sg) {
                        left.push((i, k, room));
                    }
                }
                SeatKind::Accept => acc.push(i),
                _ => {}
            }
        }
        let none: Vec<&R> = Vec::new();
        let wd_of = |id: &R::Id| wd.get(id).unwrap_or(&none);
        // an acceptance of key `k`'s seat ends by a withdrawal of it that its person signs, from any live device: a removed
        // device's ends nothing
        let ended = |row: &R, k: &R::Key| wd_of(row.id()).iter().any(|w| sg(w).contains(k));
        let eq = |o: &R| duty_seat(law, &by, o);
        // the election (C4, C5): the seatings that do not stand, and per seating its twins (the seatings over its
        // set of its election: one seat, so its holder's withdrawal of any of them ends it)
        let local_e = MembersAt::<R>::with_lone(&judged);
        let elections = cs.iter().any(|&i| is_election(law, g.row(i)));
        // for a reader, the seat ends behind its line are no vacancy ends ([`reader_ends`])
        if let (true, Some(k)) = (elections, own) {
            *local_e.rends.borrow_mut() = if roster { re0.clone() } else { reader_ends(c, law, spec, k, reader) };
        }
        let memo_e = if own.is_some() { &local_e } else { cache.unwrap_or(&local_e) };
        let twins = if elections { vote::twins(c, law) } else { BTreeMap::new() };
        let twin_ids: BTreeMap<&R::Id, Vec<&R::Id>> = twins
            .iter()
            .map(|(&q, ts)| (g.row(q).id(), ts.iter().filter(|&&t| t != q).map(|&t| g.row(t).id()).collect()))
            .collect();
        let none_ids: Vec<&R::Id> = Vec::new();
        // a withdrawal that names a scope ends that one seat of the row it withdraws
        // (a seat the duty holders of a community place, lone or counted, is not ended by its conferrer's later
        // withdrawal: duty holders are equals, CC 4.5.4 (iv), CC 2.7.5 "any bound voice ends the relation alone". A
        // placer that is one key and no body, a delegation, owner-binding or grant by the object's own key, is no
        // duty seat (`eq` is false) and its conferrer's withdrawal ends it)
        let off_ended = |o: &R, k: &R::Key, sc: Sc<'a, R::Word>| {
            let own = |w: &&R| withdrawal_ends(c, law, spec, &by, o, k, Some(sc.s()), w, &sg(w), &lv(w), eq(o));
            // the holder's withdrawal of a twin seating ends this one
            let twin =
                |t: &&R::Id| wd_of(t).iter().any(|w| lv(w).contains(k) && sg(w).iter().any(|x| o.to().contains(x)));
            wd_of(o.id()).iter().any(own) || twin_ids.get(o.id()).unwrap_or(&none_ids).iter().any(twin)
        };
        // the changes void in the first pass and the roster's S'' void cut nothing (`cut` is built without them),
        // and still count for the line's settle: a change built on a void one is in the roster's void unless S''
        // rescues it, and a rescued one counts (the reference's checkpoint.settle exempts the rescued)
        let mut stale = line::void_except_p(
            c,
            &StrictSeatLine { law, spec, hm: &hm },
            &|a, b| head_id_in_past(c, &hm, a, b),
            own,
            |i| cut.counts(i),
            |_| false,
            &except,
        );
        stale.extend(behind.iter().copied());
        // two concurrent widenings spending one acceptance are contested: neither seats its key (CC 3.1.3.2 (5))
        let pairs = contested_pairs(c, law, spec, &|m| stale.contains(&m) || !cut.counts(m));
        stale.extend(pairs.iter().flat_map(|&(i, j)| [i, j]));
        let contested: BTreeSet<(R::Id, R::Id)> = pairs
            .iter()
            .map(|&(i, j)| {
                let (a, b) = (g.row(i).id().clone(), g.row(j).id().clone());
                if a <= b {
                    (a, b)
                } else {
                    (b, a)
                }
            })
            .collect();
        // a seating behind the reader's line does not stand for it and takes no part in C4
        let mut beaten = if elections {
            // the acceptances that stand (CC 4.5.13), the adopter's answer: none, where it gives none
            let mut untaken = memo_e.not_taken();
            untaken.extend(stale.iter().map(|&i| g.row(i).id().clone()));
            let stands = spec.election_stands(c, law, &stale, &untaken).unwrap_or_default();
            cs.iter().copied().filter(|&i| is_election(law, g.row(i)) && !stands.contains(&i)).collect()
        } else {
            BTreeSet::new()
        };
        // a self roster's counted change stands at this reading only where its count is met over the rows of the reading,
        // the answers among them ([`quorum_standing`], CC 3.3.6.4: "a strict majority of the roster approving gives
        // landed at once"); one that does not seats nothing and cuts nothing, and a row built on it is void with it
        // and the removals that together would leave a device list with nobody conclude nothing here too (D9b)
        let removal = |i: usize| g.row(i).seat_kind() == SeatKind::Unseat && self_roster_change(g.row(i));
        let group = if cs.iter().any(|&i| removal(i)) { group_void_of(c, law, spec) } else { BTreeSet::new() };
        let pend: Vec<usize> = cs
            .iter()
            .copied()
            .filter(|&i| {
                self_roster_change(g.row(i))
                    && !stale.contains(&i)
                    && (quorum_over(g, cs, law, spec, i, cache) != Quorum::Landed || (removal(i) && group.contains(&i)))
            })
            .collect();
        let open_requests: BTreeSet<usize> = pend.iter().copied().filter(|i| !group.contains(i)).collect();
        if !pend.is_empty() {
            let built = open_window_void(c, law, spec, &pend, &stale);
            stale.extend(pend);
            stale.extend(built);
        }
        // a change built on a one-day change that was undone is counted over the list as that head reads now
        let dead = fallen_counts(c, law, spec, &stale, cs, cache);
        if !dead.is_empty() {
            stale.extend(named_on(g, cs, dead));
        }
        // each unseat that counts, with its object read once
        // a one-officer affiliation's act is a proposal: decided only by an eligible outside voice on its own row
        // ([`decided_over`], G15)
        let decided = |u: usize| {
            let anc: Vec<usize> = in_past_of(g, cs.iter().copied(), u);
            let pu = Past::new(g, u, &anc);
            if !needs_countersign(&pu, law, spec) {
                return true;
            }
            let rows: Vec<usize> = cs.iter().copied().filter(|&j| cut.counts(j) && !stale.contains(&j)).collect();
            decided_over(g, &rows, &pu, law, spec, false, Some(&|at, k| !act_signs(c, law, spec, at, k).is_empty()))
        };
        let unseats: Vec<(usize, Option<ObjOf<R>>)> = cs
            .iter()
            .copied()
            .filter(|&i| g.row(i).seat_kind() == SeatKind::Unseat && cut.counts(i) && !stale.contains(&i) && decided(i))
            .map(|i| (i, al(g.row(i).obj())))
            .collect();
        // every other undecided proposal of a one-officer affiliation (an officer's appointment, a license seat, a
        // change of its record, a dissolution) is void for this reading as a row behind the line is: it seats, cuts
        // and declares nothing until a countersign naming it counts here
        let undecided: Vec<usize> = cs
            .iter()
            .copied()
            .filter(|&i| g.row(i).seat_kind() == SeatKind::Offer && cut.counts(i) && !stale.contains(&i) && !decided(i))
            .collect();
        stale.extend(undecided);
        // CC 2.7.7 rule 4 over one head (CC 2.4.1.1 "Which record begins a self"; the ruling of 2026-12-18; `seat.one_head_state` rewrites the
        // slots): a counted eviction cuts the key's seat on its roster, and a row on that seat concurrent with it does not count, whichever
        // record of the family the row names. The cut over the raw slots already voids a row on the record the eviction names; this adds
        // the rows on another record of the same family. Held with the seatings that stand for nobody: it seats nobody and is no tip.
        if !hm.is_empty() {
            let mut hp: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();
            for &(u, ref uo) in &unseats {
                let ur = g.row(u);
                if stale.contains(&u) {
                    continue;
                }
                for &i in cs {
                    let o = g.row(i);
                    if i == u
                        || o.seat_kind() != SeatKind::Offer
                        || o.obj() == ur.obj()
                        || al(o.obj()) != *uo
                        || o.scope() != ur.scope()
                        || !o.to().iter().any(|k| ur.to().contains(k))
                        || !cut.counts(i)
                    {
                        continue;
                    }
                    let in_i = hp.entry(i).or_insert_with(|| head_anc(g, &hm, i)).contains(&u);
                    let in_u = hp.entry(u).or_insert_with(|| head_anc(g, &hm, u)).contains(&i);
                    if !in_i && !in_u {
                        beaten.insert(i);
                    }
                }
            }
        }
        // the re-count on growth ([`recount_on_growth`]; r81 B2 generalised): a conferral of an authority seat (no
        // roster seat, and no change of the record) concurrent with growth of its body the reader holds is re-counted
        // over the grown body; one that fails seats nothing, and every row built on it is void with it
        // the re-counts agree (attack-r's M3): read to a fixed point, each pass over the previous pass's result (a
        // conferral that failed is no growth, and what rests on it is void, for the next), until no seat changes
        let cand: Vec<(usize, ObjOf<R>)> = cs
            .iter()
            .copied()
            .filter_map(|i| {
                let q = g.row(i);
                let ok = cut.counts(i)
                    && !stale.contains(&i)
                    && q.seat_kind() == SeatKind::Offer
                    && q.scope().is_none_or(|s| !roster_word(s.as_ref()) && s.as_ref() != "record");
                q.obj().filter(|o| ok && body_change(q, o)).map(|o| (i, o))
            })
            .collect();
        let built = |f: &BTreeSet<usize>| -> BTreeSet<usize> {
            cs.iter().copied().filter(|&j| f.iter().any(|&x| g.ancestors(j).has(x))).collect()
        };
        let mut regrown: BTreeSet<usize> = BTreeSet::new();
        // one gate memo for the re-counts of this build and of every build below them
        let local_g = MembersAt::<R>::with_lone(&judged);
        let regate = cache.unwrap_or(&local_g);
        for _ in 0..=cand.len() {
            let mut vn: BTreeSet<usize> = stale.clone();
            vn.extend(regrown.iter().copied());
            vn.extend(built(&regrown));
            // inflationary: a conferral that failed stays failed, and the others are read again over that result,
            // so the passes cannot oscillate; each pass only adds
            let mut next: BTreeSet<usize> = regrown.clone();
            next.extend(
                cand.iter()
                    .filter(|(i, o)| {
                        let mut v = vn.clone();
                        v.remove(i);
                        !vn.contains(i) && !recount_on_growth_c(c, law, spec, *i, o, &v, None, Some(regate))
                    })
                    .map(|(i, _)| *i),
            );
            let done = next == regrown;
            regrown = next;
            if done {
                break;
            }
        }
        if !regrown.is_empty() {
            let b = built(&regrown);
            stale.extend(regrown);
            stale.extend(b);
        }
        // a moderator's lone removal is an act under its `moderate` standing, live only while the end rule
        // says it is in force
        let local = MembersAt::<R>::with_lone(&judged);
        let mut dropped = match drop {
            Some(d) => d.clone(),
            None => out_of_force(c, law, spec, own, &by, &unseats, cache.unwrap_or(&local)),
        };
        let unseats: Vec<(usize, Option<ObjOf<R>>)> = if dropped.is_empty() {
            unseats
        } else {
            unseats.into_iter().filter(|(u, _)| !dropped.contains(g.row(*u).id())).collect()
        };
        // CC 2.7.7 rule 5: counted removals that remove each other's voices concurrently are contested, and neither
        // is in force (a voice concurrent with its own removal is no voice). Judged over the whole set, and carried
        // with the lone removals out of force into a reading of one line of it (the tips, the fold)
        // a dissolution is a cut over every seat of its group, so it is contested as a removal is (the ruling on FA6)
        let cuts: Vec<(usize, Option<ObjOf<R>>)> = unseats
            .iter()
            .cloned()
            .chain(
                cs.iter()
                    .copied()
                    .filter(|&i| {
                        let q = g.row(i);
                        is_dissolve(q) && cut.counts(i) && !stale.contains(&i) && !dropped.contains(q.id())
                    })
                    .map(|i| (i, al(g.row(i).obj()))),
            )
            .collect();
        // every other counted act over the group's voices too (the ruling on the superseded version, (b)): an offer
        // counted by voices, not an election's seating (its count is C1 to C5) and not a lift (its voices are the
        // objections it names, counted over the persons at both heads)
        let acts: Vec<usize> = cs
            .iter()
            .copied()
            .filter(|&i| {
                let q = g.row(i);
                q.seat_kind() == SeatKind::Offer
                    && q.conf() == Some(Conf::Group)
                    && cut.counts(i)
                    && !stale.contains(&i)
                    && !beaten.contains(&i)
                    && !dropped.contains(q.id())
                    && !is_election(law, q)
                    && !is_dissolve(q) // a dissolution is read as a cut, above
                    && !q.content().and_then(|x| by.get(x)).is_some_and(|u| u.seat_kind() == SeatKind::Unseat)
            })
            .collect();
        let held_out = contested_out(c, law, spec, &cuts, &acts, cache.unwrap_or(&local));
        let unseats: Vec<(usize, Option<ObjOf<R>>)> = if held_out.is_empty() {
            unseats
        } else {
            unseats.into_iter().filter(|(u, _)| !held_out.contains(g.row(*u).id())).collect()
        };
        dropped.extend(held_out);
        let roster_scope = |q: &R| q.scope().is_some_and(|s| law.roster_seats.iter().any(|x| x == s.as_ref()));
        let taken_ends: Vec<(R::Key, usize, ObjOf<R>)> = unseats
            .iter()
            .filter(|(u, _)| roster_scope(g.row(*u)))
            .flat_map(|(u, o)| {
                o.iter().flat_map(move |o| g.row(*u).to().iter().map(move |k| (k.clone(), *u, o.clone())))
            })
            .chain(left.iter().map(|(w, k, room)| (k.clone(), *w, room.clone())))
            .collect();
        // a removal from the roster: of a member's seat, or of any seat the law names the roster's own
        let member = |s: Option<&R::Word>| {
            s.is_some_and(|x| x.as_ref() == "member" || law.roster_seats.iter().any(|r| r == x.as_ref()))
        };
        // a self roster's lone-path eviction that LANDED ends the target's seat as a counted eviction does: one ends
        // reading ([`landed_evictions`], the one reading `key_evictions` and `evicted_from` ask too)
        let landed_win = landed_windows(c, law, spec, &stale, &|i| cut.counts(i));
        let undone: BTreeSet<usize> = cs
            .iter()
            .copied()
            .filter(|&l| {
                let Some((op, says)) = g.row(l).landing() else { return false };
                let Some(p) = g.idx(op) else { return false };
                says.as_ref() == "landed"
                    && roster_change_opener(c, law, p)
                    && !landed_win.iter().any(|w| w.opener == p)
                    && !(self_roster_change(g.row(p)) && quorum_over(g, cs, law, spec, p, cache) == Quorum::Landed)
            })
            .collect();
        let lone_tips: Vec<(usize, ObjOf<R>)> = landed_win
            .iter()
            .filter(|w| {
                !(self_roster_change(g.row(w.opener))
                    && quorum_over(g, cs, law, spec, w.opener, cache) == Quorum::Landed)
            })
            .map(|w| (w.at, alias_obj(&hm, w.obj.clone())))
            .collect();
        // a family's lone admission that LANDED and stands seats its person as a member (CC 3.3.4): read only where a landing
        // of a membership proposal is held (one cheap scan), and never inside a reading of the persons it is judged by
        let family_win: Vec<LandedWindow<R>> =
            if lone { family_lone_landings(c, law, spec, &stale, &judged, &|i| cut.counts(i)) } else { Vec::new() };
        let mut lone_tips = lone_tips;
        lone_tips.extend(family_win.iter().map(|w| (w.at, alias_obj(&hm, w.obj.clone()))));
        let landed = landed_evictions(c, law, spec, &landed_win);
        // whether offer `oi` is in the past of end `e`, as a roster reads a past ([`head_anc`]): every first record of one key is the one
        // head of its list (CC 2.4.1.1; D18 of `PERSONS_AND_DEVICES.md`), so an end that names any of them has the head in its past,
        // whichever record has the lesser id. Any other offer: the graph's own past. (0.16.4: asked of the graph's past, a later first
        // record with the lesser id was in no past of the removal of its key, and the key was on its list again)
        let offer_in_past = |oi: usize, e: usize| {
            let id = g.row(oi).id();
            if hm.contains_key(id) {
                head_id_in_past(c, &hm, id, e)
            } else {
                g.in_past(oi, e)
            }
        };
        let unseated = |oi: usize, k: &R::Key, sc: Sc<'a, R::Word>| {
            if landed.iter().any(|e| {
                e.target == *k
                    && al(g.row(oi).obj()).as_ref() == Some(&alias_obj(&hm, e.obj.clone()))
                    && e.scope.as_ref() == sc.s()
                    && offer_in_past(oi, e.at)
            }) {
                return true;
            }
            if unseats.is_empty() {
                return false;
            }
            let o = g.row(oi);
            let dutyish = law.is_duty(sc.s(), &[])
                || duty_seat(law, &by, o)
                || founding_duty(o, sc.s())
                || family_role_seat(&by, o, sc.s());
            let oo = al(o.obj());
            unseats.iter().any(|(u, uo)| {
                let (u, ur) = (*u, g.row(*u));
                let same = ur.to().contains(k) && *uo == oo;
                let held = same
                    && (ur.scope().map(|x| x.as_ref()) == Some(sc.s())
                        || (dutyish
                            && member(ur.scope())
                            && oo.as_ref().is_some_and(|x| holds_roster(c, law, u, k, x))));
                held && offer_in_past(oi, u)
            })
        };
        // a duty seat whose offer is in the past of its holder's own end of its stay as a member is ended by it
        // and so is every seat of the key in the roster scope its end ends, whatever row seated it: an end is of the
        // key's stay in that scope, not of a row, as a counted removal's cut reaches every offer on the slot in its past
        // end `w` (a key's own end of its stay) ends `o`'s seat `sc`: the two seats are the same presence
        let same_class = |w: usize, o: &R, sc: &str, k: &R::Key| {
            let wr = g.row(w);
            // a person's leaving ends every member's seat of theirs, a machine's its machine's seats (`KEY_IN_ROOM.md` 5)
            if wr.target().is_none() && wr.resigns() {
                let in_past = |a: &R::Id, b: &R::Id| g.idx(a).zip(g.idx(b)).is_some_and(|(a, b)| g.in_past(a, b));
                return seat_class(law, o, sc).is_some_and(|c| c == "member" || c == AGENT)
                    && machine_place(law, &by, &in_past, o, k) == machine_left.contains(&w);
            }
            let mut t = wr.target().and_then(|t| by.get(t)).copied();
            if let Some(a) = t.filter(|a| a.seat_kind() == SeatKind::Accept) {
                if let Some(of) = a.of() {
                    t = by.get(of).copied();
                }
            }
            end_scope(&by, wr).is_some_and(|es| {
                let a = seat_class(law, t.unwrap_or(o), es.as_ref());
                a.is_some() && a == seat_class(law, o, sc)
            })
        };
        let resigned = |oi: usize, k: &R::Key, sc: Sc<'a, R::Word>| {
            if left.is_empty() {
                return false;
            }
            let o = g.row(oi);
            let oo = o.obj();
            let duty = duty_held(law, &by, o, sc.s());
            left.iter().any(|(w, k2, room)| {
                k2 == k && oo.as_ref() == Some(room) && g.in_past(oi, *w) && (duty || same_class(*w, o, sc.s(), k))
            })
        };
        // a key's own row on a roster seat concurrent with its own end of its stay there (neither in the other's
        // past) is no voice: its signature on the offer, or its acceptance of it (CIRISConstitution#224, ruled: the
        // rule a removed key's concurrent rows have, read for the key's own end). Other keys' rows are untouched.
        // and so is one before the end: a consent that does not have the end in its past (a standing acceptance given
        // earlier is a consent like any other)
        // (whose seat it is: the key's, and the person's whose list names the key, as the base of a count reads a seat. So a person who leaves under one
        // device takes back the yes another of their devices gives beside that)
        let whose = |row: usize, k: &R::Key| -> R::Key {
            if let Some(s) = c.signed(row).filter(|_| g.row(row).signer() == k) {
                return s.person.clone();
            }
            let near: Vec<&R> = cs.iter().copied().filter(|&q| g.in_past(q, row)).map(|q| g.row(q)).collect();
            person_by_list(&near, law, spec, k)
        };
        let own_void = |row: usize, o: &R, k: &R::Key| {
            let Some(os) = o.scope() else { return false };
            if left.is_empty() || seat_class(law, o, os.as_ref()).is_none() {
                return false;
            }
            let oo = o.obj();
            let beside: Vec<&R::Key> = left
                .iter()
                .filter(|(w, _, room)| {
                    oo.as_ref() == Some(room)
                        && (g.concurrent(row, *w) || g.in_past(row, *w))
                        && same_class(*w, o, os.as_ref(), k)
                })
                .map(|(_, k2, _)| k2)
                .collect();
            beside.contains(&k) || (!beside.is_empty() && beside.contains(&&whose(row, k)))
        };
        // `signed`: whether k signed the offer, read by the caller once per offer's signer set
        let by_get = |i: &R::Id| by.get(i).copied();
        // CC 2.4.1.1: a withdrawal "retires its target as a cut does ... An act under the target that the withdrawal
        // has among its ancestors stands. One that has the withdrawal in its own past does not count." An acceptance
        // with a conferrer's withdrawal of its offer in its own past does not count, though a group or duty offer is
        // not ended by that withdrawal (`off_ended`). Accept-then-withdraw is unchanged (a count once met is final,
        // CC 2.7.5; CC 4.5.4 (iv)). A lone conferrer's withdrawal concurrent with the acceptance is derived by the
        // Constitution, fail-closed: at the withdrawal's head the accepter is no holder, so the withdrawal is the
        // conferrer's own and no seat stands from the join on (a counted conferral's concurrent withdrawal is a
        // limit: not read here)
        // (whose withdrawal ends the offer is `off_ended`'s reading, the one function: a count's signer, a cosigner, or a key
        // with no standing ends nothing, whoever is presented as the row's signer; and before the acceptance the LONE
        // conferrer's of a duty or counted offer too: the one voice that signed it beside the invited keys)
        let lone_conferrer = |o: &R, sc: Option<&str>, w: &R| {
            let voices: BTreeSet<R::Key> = signers(o).into_iter().filter(|x| !o.to().contains(x)).collect();
            !voices.is_empty()
                && !binding_row(o)
                && w.target() == Some(o.id())
                && !roster_seat_offer(law, &by_get, o, w.signer())
                && voices.is_subset(&sg(w))
                && w.scope().is_none_or(|ws| sc.is_some_and(|s| ws.as_ref() == s))
        };
        let offer_withdrawn_before = |a: usize, o: &R| {
            let lone = o.cosigners().iter().all(|c| c == o.signer());
            let ar = g.row(a);
            let sc: Option<&str> = o.scope().map(|s| s.as_ref());
            wd_of(o.id()).iter().any(|w| {
                // the conferrer's own withdrawal is its person's, from any live device
                (withdrawal_ends(c, law, spec, &by, o, ar.signer(), sc, w, &sg(w), &lv(w), eq(o))
                    || lone_conferrer(o, sc, w))
                    && g.idx(w.id()).is_some_and(|wi| g.in_past(wi, a) || (lone && g.concurrent(wi, a)))
            })
        };
        let accepted = |oi: usize, o: &R, k: &R::Key, signed: bool| {
            // a roster merge restates seats each key already took by its own consent on a named tip
            if o.merge() {
                return true;
            }
            // a root grant's seat stands on the owner's acceptance of the grant (the offer's signer, read by
            // `root_seat`), not on the grantee's own: the grantee node consents by its owner's
            if signed || o.conf() == Some(Conf::Root) {
                // a room's founding record is a seat row of the key check ([`key_row_class`]): its signer's own revocation
                // reads it by kind
                if signed && founds_itself(o) && spec.key_view().is_some_and(|kv| !kv.counts(o.id(), k)) {
                    return false;
                }
                // the joiner's signature on the admission: a public room counts it only from an announced key (`public_consent`); where
                // it does not count, the joiner's acceptance is read below
                let uncounted =
                    signed && joiner_asked(o) && o.obj().is_some_and(|ob| !public_consent(spec, &by_get, &ob, k));
                if !uncounted {
                    return !own_void(oi, o, k);
                }
            }
            // a node's seat over an infrastructure community stands on the founders' count alone (a node has no
            // agency): by its scope and the object's kind; every other seat needs the seated key's own acceptance
            if o.conf() == Some(Conf::Group)
                && o.scope().is_some_and(|x| x.as_ref() == NODE)
                && o.obj().is_some_and(|ob| kind_of(law, &by_get, &ob) == Some(CommunityKind::Infrastructure))
            {
                return true;
            }
            acc.iter().any(|&a| {
                let ar = g.row(a);
                // an acceptance is its person's, from any live device
                if ar.seat_kind() != SeatKind::Accept || !sg(ar).contains(k) {
                    return false;
                }
                let paired = ar.of() == Some(o.id())
                    || (ar.of().is_none()
                        && o.names().contains(ar.id())
                        && ar.scope() == o.scope()
                        && ar.obj().is_none_or(|x| Some(x) == o.obj()));
                paired && !ended(ar, k) && cut.counts(a) && !own_void(a, o, k) && !offer_withdrawn_before(a, o)
            })
        };
        // a roster merge states the roster outright: a member or duty seat placed in its past that it does not state
        // is ended by it
        let merges: Vec<usize> =
            cs.iter().copied().filter(|&i| g.row(i).merge() && cut.counts(i) && !stale.contains(&i)).collect();
        // D9: an addition that seats the list's first key with a standing removal of it in its past seats nothing (an addition
        // beside the removal is read by D1, D7, D11)
        let first_back = |at: usize, obj: &ObjOf<R>, k: &R::Key| {
            let obj = &alias_obj(&hm, obj.clone());
            first_key_of::<R>(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), obj).as_ref() == Some(k)
                && (unseats
                    .iter()
                    .any(|(u, uo)| uo.as_ref() == Some(obj) && g.row(*u).to().contains(k) && g.in_past(*u, at))
                    || landed
                        .iter()
                        .any(|e| e.target == *k && alias_obj(&hm, e.obj.clone()) == *obj && g.in_past(e.at, at)))
        };
        let merged_out = |oi: usize, k: &R::Key, sc: Sc<'a, R::Word>| {
            merges.iter().any(|&mi| {
                mi != oi && g.in_past(oi, mi) && {
                    // a merge states its member roster and nothing of any other scope: a duty seat folds (N5)
                    let m = g.row(mi);
                    sc.s() == "member" && !m.merge_members().contains(k)
                }
            })
        };
        // a node's key is seated in no room but an infrastructure community (CC 3.2 "Infrastructure does not vote", Trust
        // + serve: a node serves "without being a member of any room"): over any other room a seat of a node-typed key,
        // by the founding row or a later admission, is no seat. Over an infrastructure community the founding row seats
        // its listed node keys in scope `node` by the persons' signatures, the node's own signature none (CC 3.1.3.2 "A
        // node at founding"). Whether a key is a node's is asked of the row that seats it (`kat`, below). The reference
        // is `seat.Seats` (node_barred, founded_node, scopes_of).
        // THE KIND OF A SEAT (`KEY_KIND.md` 1, 4): asked of the row that gives the seat. A word of the key ([`word_of`]) that is that
        // row or is in its past, among the rows read; a word that is held and is neither changes nothing in the seat, and no end of a
        // key is read
        let worded: core::cell::OnceCell<BTreeSet<R::Key>> = core::cell::OnceCell::new();
        // (what the row says of the key, `None` where nothing does)
        let recorded: core::cell::OnceCell<BTreeSet<R::Key>> = core::cell::OnceCell::new();
        let said_of = |oi: usize, k: &R::Key| -> Option<(bool, bool)> {
            // (a key with no record and no word among the rows, and no fact of the host about it: nothing says what it is)
            let known = recorded.get_or_init(|| {
                let one = |&i: &usize| first_record_of(law, g.row(i)).or_else(|| word_of(law, g.row(i)).map(|w| w.0));
                cs.iter().filter_map(one).collect()
            });
            if !known.contains(k) && g.row(oi).held_kinds(k).is_none() {
                return None;
            }
            let own: Vec<&R> = cs.iter().copied().filter(|&i| i == oi || g.in_past(i, oi)).map(|i| g.row(i)).collect();
            place_reading(law, &own, g.row(oi), k)
        };
        let kat_row = |oi: usize, k: &R::Key| -> (bool, bool) {
            // (the cheap test first: a key with no word among the rows, and no fact of the host about it, is a person's everywhere)
            let ws = worded.get_or_init(|| cs.iter().filter_map(|&i| word_of(law, g.row(i))).map(|w| w.0).collect());
            if !ws.contains(k) && g.row(oi).held_kinds(k).is_none() {
                return (false, false);
            }
            said_of(oi, k).unwrap_or_default()
        };
        let kat = |o: &R, k: &R::Key| -> (bool, bool) {
            let Some(oi) = g.idx(o.id()) else { return (false, false) };
            // the first key of a list that has several first records (every one of them is the list's one head, [`head_map`]): its
            // place on the list is a machine's only where EVERY first record read is its word or has it in its past. "Of several
            // first records one without the word is enough" for a person's list (`KEY_KIND.md` 5d), whichever has the lesser id
            match hm.get(o.id()) {
                Some(h) => cs
                    .iter()
                    .copied()
                    .filter(|&q| hm.get(g.row(q).id()) == Some(h))
                    .map(|q| kat_row(q, k))
                    .fold((true, true), |(n, a), x| (n && x.0, a && x.1)),
                None => kat_row(oi, k),
            }
        };
        let node_barred = |o: &R, k: &R::Key, sc: Sc<'a, R::Word>| {
            let Some(ob) = o.obj() else { return false };
            // a roster of keys (kind self or voice) is no room: a node's or an agent's own roster seats its key (CC 3.1.3.2;
            // CC 3.2 Trust + serve: a node serves "without being a member of any room")
            if is_self_kind(kind_of(law, &by_get, &ob)) {
                return false;
            }
            if !community(&by, &ob) || kind_of(law, &by_get, &ob) == Some(CommunityKind::Infrastructure) {
                return false;
            }
            let s = sc.s();
            if !(law.roster_seats.iter().any(|x| x == s) || covers(s, "member") || s == "founder") {
                return false;
            }
            // a founder listed in a room that is not infrastructure, or a later admission: a node's where the row that seats the
            // key is the key's `node` word or has it in its past
            kat(o, k).0
        };
        let infra_founding = |o: &R| {
            founds_itself(o)
                && o.obj().is_some_and(|ob| kind_of(law, &by_get, &ob) == Some(CommunityKind::Infrastructure))
        };
        let founded_node = |o: &R, k: &R::Key| {
            infra_founding(o)
                && o.to().contains(k)
                && !signed_by(o, k) // a node never signs the founding
                && kat(o, k).0
        };
        let scopes_of = |o: &'a R, k: &R::Key, signed: bool| -> Vec<Sc<'a, R::Word>> {
            if founded_node(o, k) {
                return alloc::vec![Sc::Node];
            }
            let scopes = seat_scopes(o, k, signed);
            if infra_founding(o) && kat(o, k).0 && !scopes.is_empty() {
                return alloc::vec![Sc::Node]; // a node that signed it is still a node's seat, never a founder's
            }
            scopes
        };
        // keys and scopes are borrowed from the rows through the walk, and copied once into each live seat
        let mut base: Vec<BaseSeat<'a, R>> = Vec::new();
        // a concluded dissolution of a group ends every seat over it (it reads as the withdrawal of the group's record)
        // (one contested by rule 5, or carried out of force into this line's reading, ends nothing)
        let gone: Vec<ObjOf<R>> = cs
            .iter()
            .filter(|&&i| cut.counts(i) && !stale.contains(&i))
            .map(|&i| g.row(i))
            .filter(|q| is_dissolve(*q) && !dropped.contains(q.id()))
            .filter_map(|q| q.obj())
            .collect();
        // a root grant's acceptance is read through the standing reading over the rows concluded here
        let root_rows: Vec<&'a R> = if cs.iter().any(|&i| g.row(i).conf() == Some(Conf::Root)) {
            cs.iter().map(|&i| g.row(i)).collect()
        } else {
            Vec::new()
        };
        let root_past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
            (Some(a), Some(b)) => g.in_past(a, b),
            _ => false,
        };
        for &oi in cs {
            let o = g.row(oi);
            if o.seat_kind() != SeatKind::Offer
                || !cut.counts(oi)
                || stale.contains(&oi)
                || beaten.contains(&oi)
                || dropped.contains(o.id())
            {
                continue;
            }
            // CC 2.4.1.1 "Which record begins a self" (the Constitution session's reading of 2026-12-18): a founding record
            // that is not its family's genesis head is read as that head (a renewal is the same head, never a change on top of
            // it), so it is no roster row of its own: the head's own seats are the roster's, and a row naming the record reads
            // as naming the head. The record stays admitted and concluded as its own row; only this roster reading skips it.
            // The reference is `seat.one_head_state` (drops every row whose id maps elsewhere in `head_map`).
            if hm.get(o.id()).is_some_and(|h| h != o.id()) {
                continue;
            }
            // a root grant's seat is re-read at the reader: held only while its grant resolves in this node's root view
            // now, whatever it concluded under
            if o.conf() == Some(Conf::Root) && !root_seat(spec, o, &root_rows, &root_past) {
                continue;
            }
            if !gone.is_empty() && o.obj().is_some_and(|ob| gone.contains(&ob)) {
                continue;
            }
            // an offer seating many keys reads its signers as a set, built once (not once per key)
            let many = o.to().len() > SIGNERS_SCANNED;
            let sig: BTreeSet<&R::Key> =
                if many { o.cosigners().iter().chain(core::iter::once(o.signer())).collect() } else { BTreeSet::new() };
            for k in o.to() {
                let signed = if many { sig.contains(k) } else { signed_by(o, k) };
                if !(accepted(oi, o, k, signed) || founded_node(o, k)) {
                    continue;
                }
                for sc in scopes_of(o, k, signed) {
                    // (a duty seat whose own stated end has closed by a held row and a landing: `seat_end_closed`)
                    let closed = closed_ends.contains(o.id())
                        && o.obj().is_some_and(|ob| law.is_duty(sc.s(), &declared(&by, &ob)));
                    if !off_ended(o, k, sc)
                        && !deputy_edge(law, &by, o)
                        && !closed
                        && !unseated(oi, k, sc)
                        && !resigned(oi, k, sc)
                        && !merged_out(oi, k, sc)
                        && !o.obj().is_some_and(|ob| first_back(oi, &ob, k))
                        && !node_barred(o, k, sc)
                    {
                        base.push((oi, k, sc));
                    }
                }
            }
        }
        // one link per pass: at most `depth` links below a root
        type At<'r, I, K, W> = BTreeMap<(&'r I, &'r K, Sc<'r, W>), Rooted<I, K>>;
        // per (offer, key), the least depth any of its seats is at: what a seat conferred under it reads
        type Held<'r, I, K> = BTreeMap<(&'r I, &'r K), Rooted<I, K>>;
        let walk = |base: &[BaseSeat<'a, R>]| {
            let mut at: At<'a, R::Id, R::Key, R::Word> = BTreeMap::new();
            let mut held: Held<'a, R::Id, R::Key> = BTreeMap::new();
            for _ in 0..(law.depth + 1) {
                let mut add: Vec<Step<'a, R>> = Vec::new();
                for &(oi, k, sc) in base {
                    let o = g.row(oi);
                    let key = (o.id(), k, sc);
                    if at.contains_key(&key) {
                        continue;
                    }
                    let obj = o.obj();
                    match o.conf() {
                        Some(Conf::Own) => {
                            let founding = obj == Some(Obj::Row(o.id().clone()));
                            let ok = founding
                                || !obj.as_ref().is_some_and(|x| founding_many(&by, x))
                                || matches!(&obj, Some(Obj::Row(f)) if held.contains_key(&(f, o.signer())));
                            if ok {
                                add.push((key, sole(Root::Key(o.signer().clone()))));
                            }
                        }
                        Some(Conf::Group) => {
                            if let Some(x) = obj {
                                add.push((key, sole(Root::Group(alias_obj(&hm, x)))));
                            }
                        }
                        Some(Conf::Root) => add.push((key, sole(Root::Key(o.signer().clone())))),
                        _ if eq(o) => {
                            if let Some(x) = obj {
                                add.push((key, sole(Root::Group(alias_obj(&hm, x)))));
                            }
                        }
                        Some(Conf::Seat) => {
                            if let Some(u) = o.under() {
                                if let (Some(up), Some(hit)) = (by.get(u), held.get(&(u, o.signer()))) {
                                    if may_confer(law, spec, &by, *up, o) {
                                        add.push((key, (hit.0 + 1, hit.1.clone(), hit.2.clone())));
                                    }
                                }
                            } else if let Some(hit) = authored_under(law, spec, &by, &held, o) {
                                // CC 2.4.1.1 "Another standing": an act another live standing of its signer
                                // authorises at its head stands on that standing (persist P12(e); ruled Q21): on
                                // every one that authorises it, so each of their roots is its
                                add.push((key, (hit.0 + 1, hit.1, hit.2)));
                            }
                        }
                        None => {}
                    }
                }
                if add.is_empty() {
                    break;
                }
                for ((i, k, sc), v) in add {
                    held.entry((i, k))
                        .and_modify(|h| {
                            h.2.extend(v.2.iter().cloned());
                            if v.0 < h.0 {
                                h.0 = v.0;
                                h.1 = v.1.clone();
                            }
                        })
                        .or_insert_with(|| v.clone());
                    at.entry((i, k, sc)).or_insert(v);
                }
            }
            at
        };
        let mut at = walk(&base);
        // a duty seat stands only where its holder holds the roster's seat over the same community at this
        // reading. The walk is run again without the duty seats of keys that are not members, until none is
        // left (a seat under one falls too). Where no offer is a duty seat proper, nothing is run again.
        let held: Vec<bool> = base.iter().map(|&(oi, _, sc)| duty_held(law, &by, g.row(oi), sc.s())).collect();
        if held.contains(&true) {
            let mut on: Vec<bool> = base.iter().map(|_| true).collect();
            loop {
                let mem: BTreeSet<(ObjOf<R>, &R::Key)> = at
                    .keys()
                    .filter_map(|&(oid, k, sc)| {
                        let o = by[oid];
                        if roster_seat(law, o, sc.s()) {
                            o.obj().map(|x| (x, k))
                        } else {
                            None
                        }
                    })
                    .collect();
                // an agent's key holds a duty "by its own statement and its owner's signature" (CC 4.5.4, an agent's
                // key): the one live owner of the agent's key, by an owner-binding in the conferral's past, signed it;
                // the duty seat stands while that binding does (two owners are none)
                // an agent is recognised by its agent seat (over any room) or its agent registration, whatever scope
                // it was admitted under (as ruled for KP5)
                // the one agent recognition ([`registered_agents`] with the agent seats)
                // (by the seat: an `agent` seat in the room, or a seat there that a row with the key's `agent` word in its past gave)
                let agents: BTreeSet<(ObjOf<R>, &R::Key)> = at
                    .keys()
                    .filter(|&&(oid, k, sc)| sc.s() == AGENT || kat(by[oid], k).1)
                    .filter_map(|&(oid, k, _)| by[oid].obj().map(|x| (x, k)))
                    .collect();
                // an owner counts only where it qualifies over the rows this build reads, by the one qualification
                // ([`owner_qualifies_in`]); the registration unseen here leaves the duty seat unstanding (fail closed)
                let all_rows: Vec<&R> = c.cs().iter().map(|&q| g.row(q)).collect();
                let get_row = |i: &R::Id| by.get(i).copied();
                let voice_holds = |obj: &ObjOf<R>, sc: &str, k: &R::Key| {
                    at.keys().any(|&(oid, k2, s2)| k2 == k && s2.s() == sc && by[oid].obj().as_ref() == Some(obj))
                };
                let mut owners: BTreeMap<ObjOf<R>, Vec<(&R::Key, &R::Id)>> = BTreeMap::new();
                for &(oid, k2, sc) in at.keys() {
                    // (asked of the binding: the owner's kind is read at the row that binds, `KEY_KIND.md` 5g)
                    if sc.s() == "owner"
                        && owner_qualifies_in(law, &all_rows, None, &get_row, &voice_holds, k2, Some(oid))
                    {
                        if let Some(x) = by[oid].obj() {
                            owners.entry(x).or_default().push((k2, oid));
                        }
                    }
                }
                // the owner's signature on the seating is carried either way: the owner cosigns the conferral row, or
                // the owner cosigns the agent's own acceptance of it; the binding in the signed row's past (a row that
                // only cites the binding is no signature)
                let bound = |oi: usize, k: &R::Key| {
                    let Some(ws) = owners.get(&Obj::Key(k.clone())) else { return false };
                    let one = ws.iter().all(|(w, _)| *w == ws[0].0);
                    let o = g.row(oi);
                    let carriers: Vec<usize> = core::iter::once(oi)
                        .chain(c.cs().iter().copied().filter(|&a| {
                            let ar = g.row(a);
                            ar.seat_kind() == SeatKind::Accept && ar.signer() == k && ar.of() == Some(o.id())
                        }))
                        .collect();
                    // the duty is tied to the binding: the binding is in the CONFERRAL's own past (a new binding
                    // revives no old conferral; the end of the one it stands on ends it for good)
                    one && ws.iter().any(|&(w, b)| {
                        g.idx(b).is_some_and(|bi| g.in_past(bi, oi))
                            && carriers.iter().any(|&ci| signed_by(g.row(ci), w))
                    })
                };
                let mut dropped = false;
                for (j, &(oi, k, _)) in base.iter().enumerate() {
                    let room = g.row(oi).obj();
                    let member = room.as_ref().is_some_and(|x| mem.contains(&(x.clone(), k)));
                    let agent = room.is_some_and(|x| agents.contains(&(x, k)));
                    if on[j] && held[j] && (!member || (agent && !bound(oi, k))) {
                        on[j] = false;
                        dropped = true;
                    }
                }
                if !dropped {
                    break;
                }
                let kept: Vec<BaseSeat<'a, R>> =
                    base.iter().zip(&on).filter(|(_, keep)| **keep).map(|(b, _)| *b).collect();
                at = walk(&kept);
            }
        }
        // an affiliation with no officer is dissolved at that point (CC 4.4.3.12): every seat over it ends
        let objs: BTreeSet<ObjOf<R>> = at.keys().filter_map(|&(oid, _, _)| by[oid].obj()).collect();
        let with_officer: BTreeSet<ObjOf<R>> =
            at.keys().filter(|&&(_, _, sc)| sc.s() == OFFICER).filter_map(|&(oid, _, _)| by[oid].obj()).collect();
        let get = |i: &R::Id| by.get(i).copied();
        let ended: BTreeSet<ObjOf<R>> = objs
            .into_iter()
            .filter(|o| !with_officer.contains(o) && kind_of(law, &get, o) == Some(CommunityKind::Affiliation))
            .collect();
        if !ended.is_empty() {
            at.retain(|&(oid, _, _), _| !by[oid].obj().is_some_and(|o| ended.contains(&o)));
        }
        let recs: Vec<Live<R::Id, R::Key, R::Word>> = at
            .into_iter()
            .filter_map(|((oid, k, sc), (depth, root, roots))| {
                let o = by[oid];
                let scope = match sc {
                    // the scope `agent` is the reading of the place and nobody's to state: stated over a key whose first records are a person's it is a
                    // member's seat, so that no host's word alone silences anybody (`KEY_IN_ROOM.md` 2c). Where nothing says what the key is it stands
                    Sc::Row(w)
                        if w.as_ref() == AGENT && g.idx(oid).and_then(|i| said_of(i, k)) == Some((false, false)) =>
                    {
                        R::word("member")
                    }
                    Sc::Row(w) => w.clone(),
                    Sc::Node => R::word(NODE),
                    Sc::Moderate => R::word("moderate"),
                };
                Some(Live {
                    offer: oid.clone(),
                    k: k.clone(),
                    scope,
                    obj: alias_obj(&hm, o.obj()?),
                    depth,
                    root,
                    roots,
                    kinds: kat(o, k),
                })
            })
            .collect();
        let mut duty: Vec<bool> =
            recs.iter().map(|r| by.get(&r.offer).is_some_and(|o| duty_held(law, &by, *o, r.scope.as_ref()))).collect();
        // a self roster's lone-path addition that LANDED seats each key that signed its opener, as a counted addition
        // does, and the same ends reading ends it (a later counted or landed eviction, with the landing in its past)
        let mut recs = recs;
        for w in landed_win.iter() {
            let (i, p) = (w.at, g.row(w.opener));
            let Some(keys) = p.adds() else { continue };
            let (o, sc) = (alias_obj(&hm, w.obj.clone()), &w.scope);
            for k in keys.iter().filter(|k| p.signer() == *k || p.cosigners().contains(*k)) {
                let ended = unseats.iter().any(|(u, uo)| {
                    let ur = g.row(*u);
                    ur.to().contains(k)
                        && uo.as_ref() == Some(&o)
                        && ur.scope().is_some_and(|x| x.as_ref() == sc.as_ref())
                        && g.in_past(i, *u)
                }) || landed.iter().any(|e| {
                    e.target == *k
                        && alias_obj(&hm, e.obj.clone()) == o
                        && e.scope.as_ref() == sc.as_ref()
                        && g.in_past(i, e.at)
                }) || first_back(i, &o, k);
                if !ended {
                    recs.push(Live {
                        offer: g.row(i).id().clone(),
                        k: k.clone(),
                        scope: sc.clone(),
                        obj: o.clone(),
                        depth: 0,
                        root: Root::Group(o.clone()),
                        roots: BTreeSet::from([Root::Group(o.clone())]),
                        kinds: kat(p, k), // the place is given by the request
                    });
                    duty.push(false);
                }
            }
        }
        // and the same ends reading ends it (a later counted or landed eviction, or a removal, with the landing in its past)
        for w in family_win.iter() {
            let (i, p) = (w.at, g.row(w.opener));
            let [k] = p.to() else { continue };
            let o = alias_obj(&hm, w.obj.clone());
            // the person's own end of their stay (a resignation) with the landing in its past ends the seat as it ends any
            let resigned = left.iter().any(|(wi, k2, room)| k2 == k && *room == o && g.in_past(i, *wi));
            let ended = resigned
                || unseats.iter().any(|(u, uo)| {
                    let ur = g.row(*u);
                    ur.to().contains(k)
                        && uo.as_ref() == Some(&o)
                        && ur.scope().is_some_and(|x| x.as_ref() == w.scope.as_ref())
                        && g.in_past(i, *u)
                })
                || landed.iter().any(|e| {
                    e.target == *k
                        && alias_obj(&hm, e.obj.clone()) == o
                        && e.scope.as_ref() == w.scope.as_ref()
                        && g.in_past(i, e.at)
                });
            if !ended {
                recs.push(Live {
                    offer: g.row(i).id().clone(),
                    k: k.clone(),
                    scope: w.scope.clone(),
                    obj: o.clone(),
                    depth: 0,
                    root: Root::Group(o.clone()),
                    roots: BTreeSet::from([Root::Group(o.clone())]),
                    kinds: kat(g.row(w.opener), k), // the place is given by the proposal
                });
                duty.push(false);
            }
        }
        Seats {
            c,
            cut,
            law,
            spec: host,
            by,
            stale,
            open_requests,
            undone,
            beaten,
            dropped,
            ended: taken_ends,
            contested,
            recs,
            hm,
            gate: None,
            duty,
            tips_memo: RefCell::default(),
            lone_tips,
            common_memo: RefCell::default(),
            fold_memo: RefCell::default(),
        }
    }

    /// `o` is a founding record that reads as another (its family's genesis head) and is not that head.
    fn non_head(&self, o: &ObjOf<R>) -> bool {
        matches!(o, Obj::Row(i) if self.hm.get(i).is_some_and(|h| h != i))
    }

    /// An object read at its genesis head ([`head_map`]): every founding record of one key is the one head of its roster.
    fn al(&self, o: &ObjOf<R>) -> ObjOf<R> {
        alias_obj(&self.hm, o.clone())
    }

    /// The concluded set.
    pub fn c(&self) -> &'c Concluded<'a, R> {
        self.c
    }
    /// The removals this reading holds out of force or contested (a moderator's lone removal the end rule takes out,
    /// rule 5's contest): they end nothing here.
    pub fn dropped(&self) -> &BTreeSet<R::Id> {
        &self.dropped
    }
    /// The law it was built under.
    pub fn law(&self) -> &'c SeatLaw {
        self.law
    }
    /// The cut's spec it was built with.
    pub fn spec(&self) -> &'c S {
        self.spec
    }
    /// The cut over it. For a reader (`own` set) it is that reader's: solved without the counted acts behind
    /// the reader's line, which cut nothing for it (0.5.0). With no reader it is the cut over the set.
    pub fn cut(&self) -> &Cut<'c, 'a, R, S> {
        &self.cut
    }
    /// The contested pairs of widenings (CC 3.1.3.2 Admission (5): two concurrent widenings citing one acceptance of
    /// a proposal, with no deciding row over the same group that is itself neither void nor contested): each pair's
    /// two offers, the lesser id first. Both are void for the walk and seat nothing. A caller that
    /// must tell a widening that is CONTESTED from one that is merely ABSENT (not held, not concluded, not seated)
    /// asks this: the pair is the contest, and a deciding row naming both ends it. `seat.Seats.contested`.
    pub fn contested(&self) -> &BTreeSet<(R::Id, R::Id)> {
        &self.contested
    }
    /// The ends this roster takes: (key, row, object) for each counted removal that stands and each key's own end of its stay.
    pub(crate) fn ended(&self) -> &[(R::Key, usize, ObjOf<R>)] {
        &self.ended
    }
    /// The counted acts that do not count for this reader.
    pub fn stale(&self) -> &BTreeSet<usize> {
        &self.stale
    }
    /// Every live seat.
    pub fn recs(&self) -> &[Live<R::Id, R::Key, R::Word>] {
        &self.recs
    }

    fn has(&self, rec: &Live<R::Id, R::Key, R::Word>, s: &str) -> bool {
        let sc = rec.scope.as_ref();
        if s == "duty" && self.law.is_duty(sc, &declared(&self.by, &rec.obj)) {
            return true; // a holder of any one duty is a duty holder
        }
        covers(sc, s) || self.law.holds.get(sc).is_some_and(|h| h.iter().any(|x| x == s))
    }

    /// A duty seat follows the folded roster: with several tips, its holder is among the members, or the
    /// agents, the fold seats. Any other seat is not asked.
    fn member(&self, i: usize) -> bool {
        let r = &self.recs[i];
        !self.duty[i]
            || self.tips_fold("member", &r.obj).is_none_or(|c| c.contains(&r.k))
            || self.tips_fold(AGENT, &r.obj).is_some_and(|c| c.contains(&r.k))
    }

    /// The live seats that give scope `s` over `o` (rooted at `root`, when given), by index.
    fn giving<'s>(
        &'s self,
        s: &'s str,
        o: &'s ObjOf<R>,
        root: Option<&'s Root<R::Id, R::Key>>,
    ) -> impl Iterator<Item = &'s Live<R::Id, R::Key, R::Word>> + 's {
        let o = self.al(o);
        self.recs
            .iter()
            .enumerate()
            .filter(move |(i, r)| {
                r.obj == o && self.has(r, s) && root.is_none_or(|x| r.roots.contains(x)) && self.member(*i)
            })
            .map(|(_, r)| r)
    }

    /// Whether key `k` stands in scope `s` over `o` (rooted at `root`, when given). With several tips, a key
    /// stands only if the fold of their changes seats it ([`Seats::tips_fold`]).
    pub fn stands(&self, k: &R::Key, s: &str, o: &ObjOf<R>, root: Option<&Root<R::Id, R::Key>>) -> bool {
        let any = self.giving(s, o, root).any(|r| r.k == *k);
        any && self.tips_fold(s, o).is_none_or(|c| c.contains(k))
    }

    /// The keys a group's own authority is counted over (one source of the body rule): an affiliation's officers
    /// (CC 4.4.3.12); any other community's duty holders (CC 4.5.4).
    pub fn authority_body(&self, o: &ObjOf<R>) -> BTreeSet<R::Key> {
        if kind_of(self.law, &|i: &R::Id| self.by.get(i).copied(), o) == Some(CommunityKind::Affiliation) {
            return self.holders(OFFICER, o, None);
        }
        self.holders("duty", o, None)
    }

    /// The keys a group's declared protocol is counted over: an affiliation's officers, any other community's members.
    pub fn protocol_body(&self, o: &ObjOf<R>) -> BTreeSet<R::Key> {
        if kind_of(self.law, &|i: &R::Id| self.by.get(i).copied(), o) == Some(CommunityKind::Affiliation) {
            return self.holders(OFFICER, o, None);
        }
        self.holders("member", o, None)
    }

    /// Group `o` is dissolved: a concluded dissolution of it is held ([`SeatRow::dissolves`]), or, with no signer,
    /// every member it seated has an end of their seat (its roster empty, folded at tips, its founding row held, and
    /// a member's own end of its stay among the rows): no row over it concludes. An affiliation with no officer is dissolved (CC 4.4.3.12).
    pub fn dissolved(&self, o: &ObjOf<R>) -> bool {
        let g = &self.c.g;
        if self.c.cs().iter().any(|&i| {
            let q = g.row(i);
            is_dissolve(q) && q.obj().as_ref() == Some(o) && !self.dropped.contains(q.id()) && !self.stale.contains(&i)
        }) {
            return true;
        }
        // an affiliation with no officer is dissolved at that point (CC 4.4.3.12): not locked, and no election
        if kind_of(self.law, &|i: &R::Id| self.by.get(i).copied(), o) == Some(CommunityKind::Affiliation)
            && self.holders(OFFICER, o, None).is_empty()
        {
            return true;
        }
        community(&self.by, o) && self.roster(o).is_empty() && {
            let sg = |w: &R| match g.idx(w.id()) {
                Some(at) => act_signs_held(self.c, self.law, self.spec, at, w.signer()),
                None => own_signs(w),
            };
            self.c.cs().iter().any(|&i| {
                let q = g.row(i);
                let held_to = |a: &R| self.c.concluded_id(a.id()) && g.id_in_past(a.id(), i);
                let lvq = leaves_at(self.c, self.law, self.spec, i, &sg(q));
                stay_end_by(self.law, &self.by, q, &lvq, &held_to, &sg).iter().any(|(_, room)| room == o)
            })
        }
    }

    /// The room's whole roster over `o`: the keys holding `member`, [`AGENT`] (CC 4.5.13) and [`NODE`].
    /// Content, wraps and audience read it. No count reads it: a count is taken of the members (or the scope
    /// it names) less the agents.
    pub fn roster(&self, o: &ObjOf<R>) -> BTreeSet<R::Key> {
        let mut m = self.holders("member", o, None);
        m.extend(self.holders(AGENT, o, None));
        m.extend(self.holders(NODE, o, None));
        m
    }

    /// The keys holding scope `s` over `o`.
    pub fn holders(&self, s: &str, o: &ObjOf<R>, root: Option<&Root<R::Id, R::Key>>) -> BTreeSet<R::Key> {
        let got: BTreeSet<R::Key> = self.giving(s, o, root).map(|r| r.k.clone()).collect();
        match self.tips_fold(s, o) {
            None => got,
            Some(c) => got.intersection(&c).cloned().collect(),
        }
    }

    /// The kinds key `k` is a machine's by in its seat of scope `s` over `o`, `(node, agent)`: asked of the row that gave the seat
    /// ([`Live::kinds`]; `KEY_KIND.md` 4). Where several rows seat it, the seat is a machine's place only where every one of them gives
    /// one. `(false, false)` where it holds no such seat. The reference is `seat.Seats.kinds_of`.
    pub fn kinds_of(&self, s: &str, o: &ObjOf<R>, k: &R::Key) -> (bool, bool) {
        let mut out: Option<(bool, bool)> = None;
        for r in self.giving(s, o, None).filter(|r| r.k == *k) {
            out = Some(out.map_or(r.kinds, |(n, a)| (n && r.kinds.0, a && r.kinds.1)));
        }
        out.unwrap_or((false, false))
    }

    /// The holders of scope `s` over `o` whose seat is a MACHINE's place: an agent's (`agent` true), or of either kind. A key seated as
    /// a member by a row with its `agent` word in its past is on the roster and in no count (`KEY_KIND.md` 5a, 5b); a key whose place
    /// on a list is a machine's is no key of the list's person (5c). The reference is `seat.Seats.placed`.
    pub fn placed(&self, s: &str, o: &ObjOf<R>, agent: bool) -> BTreeSet<R::Key> {
        self.holders(s, o, None)
            .into_iter()
            .filter(|k| {
                let (n, a) = self.kinds_of(s, o, k);
                a || (!agent && n)
            })
            .collect()
    }

    /// **The one split of a room's roster** (`KEY_IN_ROOM.md` 2c, 4): the keys that hold a seat on it, a member's or an agent's, that is a machine's
    /// (`machine`), or a person's. A seat is a machine's where its place says so ([`Live::kinds`]), or, where nothing says it, by the scope `agent` its row
    /// states. A key may be in both: a member's seat in a person's place beside a machine's. Every reader of a room asks this one. The reference is
    /// `seat.Seats.roster_keys`.
    pub fn roster_keys(&self, o: &ObjOf<R>, machine: bool) -> BTreeSet<R::Key> {
        let (members, agents) = (self.holders("member", o, None), self.holders(AGENT, o, None));
        let oo = self.al(o);
        self.recs
            .iter()
            .filter(|r| r.obj == oo)
            .filter(|r| {
                let sc = r.scope.as_ref();
                let on = if sc == AGENT {
                    agents.contains(&r.k)
                } else {
                    (sc == "member" || sc == "founder") && members.contains(&r.k)
                };
                on && (r.kinds.0 || r.kinds.1 || sc == AGENT) == machine
            })
            .map(|r| r.k.clone())
            .collect()
    }

    /// The single holder, where the seat is single-valued (an owner): two live holders is none.
    pub fn one(&self, s: &str, o: &ObjOf<R>) -> Option<R::Key> {
        // the one distinct key, found by reference; only the answer is copied
        let o = &self.al(o);
        crate::ops::one(self.recs.iter().filter(|r| r.obj == *o && self.has(r, s)).map(|r| &r.k)).cloned()
    }

    /// **The raw owner reading** (CC 3.2): it reads NO revocation, of the node or of the owner. A caller that asks who
    /// owns a key now passes [`live_owner`] (or [`live_binding`], [`live_binding_at`]), never this alone: they apply
    /// [`crate::key_end::revoked_at`], the one revocation reading, over this one, and [`nodes_of`] is the inverse of
    /// [`live_owner`]. The holder of the `owner` seat over key `node` is [`Seats::one`] (two live owners is none),
    /// after the re-binding rule of [`crate::standing::answers`]: a concluded `owner` offer over the node that has an
    /// earlier binding's offer in its past re-binds it and ends it (a stint, not a rival), whether or not the new
    /// owner has accepted yet. The owner must be a person (or a room key, `owner_qualifies`) over THE SET READ:
    /// a binding concludes without it, and owns once the registration is held (no wire row names it); read at a head's
    /// past that lacks the registration, there is no owner (fail closed). Read over the rows the caller concluded (a
    /// reading row's past). A binding is also ended by the OWNER's revocation of the node key (CC 2.4.1.1 "Who may
    /// revoke a key", #114): a `key:revocation` of `node` that names the binding in `refs.head`, signed by the owner or
    /// by a live key of its person read in the revocation's own past (`Seats::owner_revoked`); the node key stays
    /// live and its statements stand, and a later first binding is a new owner. `seat.Seats.owner`.
    ///
    /// This is the GENERAL owner (OWNERS.md rules 1 and 3): the owner over the bindings whose owner is a person; where no such
    /// binding was ever held, the owner over the room-key bindings if they are all of one room (a key that lives in one room
    /// only), never for a key bound in two. A room key speaks in its room alone: [`Seats::owner_in`] asks one room.
    pub fn owner(&self, node: &R::Key) -> Option<R::Key> {
        crate::ops::one(self.owner_rows(node).iter().map(|x| &x.0)).cloned()
    }

    /// The owner of `node` IN `room` (OWNERS.md rule 2): the one owner over the bindings whose owner is a room key of a voice
    /// of that room. Bindings in other rooms and by persons are not read; two owners of one room are none; the re-binding
    /// rule runs within the class. A voice whose founding record states no room ([`SeatRow::room`]) is read as one class of
    /// its own: ask it with `None` ([`Seats::owner_in_unstated`]). The Python twin is `seat.Seats.owner(room=)`.
    pub fn owner_in(&self, node: &R::Key, room: &ObjOf<R>) -> Option<R::Key> {
        let want = Some(room.clone());
        crate::ops::one(self.owner_rows_by(node, Some(&want), &|_| true).iter().map(|x| &x.0)).cloned()
    }

    /// [`Seats::owner_in`] for the voices whose founding record states no room: one class of its own, where two such voices
    /// are rivals (closed).
    pub fn owner_in_unstated(&self, node: &R::Key) -> Option<R::Key> {
        let want = None;
        crate::ops::one(self.owner_rows_by(node, Some(&want), &|_| true).iter().map(|x| &x.0)).cloned()
    }

    /// The live owner of `node` and every binding row (offer) that seats it (CC 2.4.1.1: "Where one row between two
    /// keys is the whole record, as an owner-binding is, that row is the head"; CC 3.4.7.3: "a same-owner refresh is
    /// idempotent"): [`Seats::owner`] and ALL the live rows of that one owner. Several rows of one owner are one owner,
    /// none picked (TEXT, and as shipped: persist `owner_of`); two distinct owners are none. `seat.Seats.owner_binding`.
    pub fn owner_binding(&self, node: &R::Key) -> Option<(R::Key, BTreeSet<R::Id>)> {
        let o = self.owner(node)?;
        let rows = self.owner_rows(node).into_iter().filter(|x| x.0 == o).map(|x| x.1).collect();
        Some((o, rows))
    }

    /// The live `owner` seats over key `node`, each with the offer (binding row) that seats it, after the re-binding
    /// rule and the owner's revocation (CC 2.4.1.1 "Who may revoke a key", #114: the revocation ends the one binding it
    /// names in `refs.head`, [`Seats::owner_revoked`]): the one reading [`Seats::owner`] and [`Seats::owner_binding`]
    /// share.
    fn owner_rows(&self, node: &R::Key) -> Vec<(R::Key, R::Id)> {
        self.owner_rows_by(node, None, &|_| true).into_iter().map(|x| (x.0, x.1)).collect()
    }

    /// The class of a binding whose owner is key `owner` (OWNERS.md; agreed by the Constitution 2026-12-24: "A person's binding
    /// gives the owner outside rooms; in a room the owner is the room key bound there; two owners of one kind are none"): a
    /// room key, a live seat in a voice roster that is no agent's, is `(true, the room its voice's founding record states)`, an
    /// unstated room being one class of its own; any other key is the general class `(false, None)`. The Python twin is
    /// `seat.owner_class`.
    fn owner_class(&self, owner: &R::Key) -> OwnerClass<R> {
        let g = &self.c.g;
        let rows: Vec<&'a R> = self.c.cs().iter().map(|&q| g.row(q)).collect();
        let get = |i: &R::Id| self.by.get(i).copied();
        match owner_voice_in(self.law, &rows, &get, &|obj, sc, k| self.holders(sc, obj, None).contains(k), owner) {
            Some(v) => (true, v.room()),
            None => (false, None),
        }
    }

    /// [`Seats::owner_rows`], each with the key that stated the binding (the owner statement's key, which is the owner
    /// itself or a key of its person): [`live_owner`] and its kin read that key's own revocation (D12).
    ///
    /// `ask` is the class asked (OWNERS.md): `None` the general question, `Some(room)` the room's (`Some(None)`: the voices that
    /// state no room). `live` is the caller's last filter on the rows (the key end of the statement key, D12), applied BEFORE
    /// the class is selected, as the reference reads it: a person's binding that the filter voids still makes the question a
    /// general one. The re-binding rule runs within a class: a binding re-binds only the bindings of its own owner's class (one
    /// whose owner is not read re-binds every class).
    fn owner_rows_by(
        &self,
        node: &R::Key,
        ask: Ask<'_, R>,
        live: &dyn Fn(&(R::Key, R::Id, R::Key)) -> bool,
    ) -> Vec<(R::Key, R::Id, R::Key)> {
        let o: ObjOf<R> = Obj::Key(node.clone());
        let c = self.c;
        let classes: RefCell<BTreeMap<R::Key, OwnerClass<R>>> = RefCell::new(BTreeMap::new());
        let class_of = |k: &R::Key| -> OwnerClass<R> {
            classes.borrow_mut().entry(k.clone()).or_insert_with(|| self.owner_class(k)).clone()
        };
        // a binding names a group in `on_behalf_of` (CC 3.4, "A key held for an organisation"): the group held and an affiliation, the
        // binding is a steward's; held and of another kind, it concludes nothing (no owner, no rival, no re-binding of any row); not held,
        // it counts for nothing until the group's founding record is held. `seat.owner_rows`, group_ok
        let get = |i: &R::Id| self.by.get(i).copied();
        let group_ok = |r: &R| match r.on_behalf_of() {
            None => true,
            Some(g) => kind_of(self.law, &get, &g) == Some(CommunityKind::Affiliation),
        };
        let rebinds: Vec<usize> = c
            .cs()
            .iter()
            .copied()
            .filter(|&q| {
                let r = c.g.row(q);
                r.seat_kind() == SeatKind::Offer
                    && r.scope().is_some_and(|w| w.as_ref() == "owner")
                    && r.obj().as_ref() == Some(&o)
                    && group_ok(r)
            })
            .collect();
        // the class of a binding offer: its owner's, read as the offer's first owner statement says; none where no owner is read
        // (such an offer re-binds every class)
        let offer_class = |q: usize| -> Option<OwnerClass<R>> {
            let r = c.g.row(q);
            r.to().iter().find_map(|kk| self.binding_author(r.id(), kk)).map(|a| class_of(&a))
        };
        let rebinds: Vec<(usize, Option<OwnerClass<R>>)> = rebinds.into_iter().map(|q| (q, offer_class(q))).collect();
        let rebound = |offer: &R::Id, class: &OwnerClass<R>| {
            c.g.idx(offer).is_some_and(|oi| {
                rebinds.iter().any(|(q, cq)| *q != oi && c.g.in_past(oi, *q) && cq.as_ref().is_none_or(|x| x == class))
            })
        };
        // a binding by a person, held at all (live or not, concluded or not read): the general question is then answered over
        // those alone, never over a room key's
        let general_held = ask.is_none()
            && c.cs().iter().any(|&q| {
                let r = c.g.row(q);
                r.seat_kind() == SeatKind::Offer
                    && r.scope().is_some_and(|w| w.as_ref() == "owner")
                    && r.obj().as_ref() == Some(&o)
                    && group_ok(r)
                    && r.to().iter().any(|kk| self.binding_author(r.id(), kk).is_some_and(|a| !class_of(&a).0))
            });
        // the revocations of the node key (CC 2.4.1.1 "Who may revoke a key"): each ends the binding it names, if its
        // signer is a key of the owner's person (`owner_revoked`)
        let revokers: Vec<usize> =
            c.cs().iter().copied().filter(|&q| c.g.row(q).key_revocation() == Some(node)).collect();
        // "the owner must be a person" gates THIS reading, not the binding's conclusion (the wire binding names no
        // row, so the owner's registration is never in its past): each candidate owner is read once over the set
        let mut known: BTreeMap<(R::Key, R::Id), bool> = BTreeMap::new();
        let mut out = Vec::new();
        for r in self
            .recs
            .iter()
            .filter(|r| r.obj == o && self.has(r, "owner") && self.by.get(&r.offer).is_none_or(|x| group_ok(x)))
        {
            // the owner is the binding's author, and the binding seats only where its statement is the author's
            let Some(owner) = self.binding_author(&r.offer, &r.k) else { continue };
            if rebound(&r.offer, &class_of(&owner)) || self.owner_revoked(&revokers, &owner, &r.offer) {
                continue;
            }
            // (asked of the binding: the owner's kind is read at the row that binds, `KEY_KIND.md` 5g)
            let ok = *known
                .entry((owner.clone(), r.offer.clone()))
                .or_insert_with(|| self.owner_qualifies(&owner, &r.offer));
            if ok {
                out.push((owner, r.offer.clone(), r.k.clone()));
            }
        }
        out.retain(|x| live(x));
        // the class asked (OWNERS.md): a room's rows are the room keys of that room; the general question reads a person's
        // bindings where one was ever held, else the room-key bindings if they are all of one class (a key that lives in one
        // room only), never for a key bound in two rooms
        match ask {
            Some(room) => out.retain(|x| class_of(&x.0) == (true, room.clone())),
            None if general_held => out.retain(|x| !class_of(&x.0).0),
            None => {
                let mut cl: Vec<OwnerClass<R>> = Vec::new();
                for x in &out {
                    let k = class_of(&x.0);
                    if !cl.contains(&k) {
                        cl.push(k);
                    }
                }
                if cl.len() != 1 {
                    out.clear();
                }
            }
        }
        out
    }

    /// The owner binding `offer` read as its author names it (CC 2.6.1.3, CC 2.6.1.7, CC 3.2, CC 4.4.3): `kid` is the key of
    /// its owner statement ([`SeatRow::to`]); the owner is the binding's [`SeatRow::author`], and the binding concludes
    /// only where the party `kid` speaks for, read in the binding's OWN past (the binding included, [`Persons::voice`]),
    /// is the one the author names: that voice is not none and is the author. A `kid` that is its own author is asked
    /// the same. `None`, the binding concluding nothing, where the row states no author or the party is another.
    /// So a key bound under an identity owns nothing by a binding it authors under its own reference.
    /// `seat.binding_authored`.
    pub(crate) fn binding_author(&self, offer: &R::Id, kid: &R::Key) -> Option<R::Key> {
        let c = self.c;
        let o = *self.by.get(offer)?;
        let a = o.author()?;
        let oi = c.g.idx(offer)?;
        let rows: Vec<&R> =
            c.cs().iter().copied().filter(|&p| p == oi || c.g.in_past(p, oi)).map(|p| c.g.row(p)).collect();
        let pp = Persons::over(&rows, self.law, self.spec, None, kv_of::<R, _>(self.spec));
        let own = pp.voice(kid);
        let person = if own.as_ref() == Some(a) {
            // what concluded in the binding's own past stays (a link only adds): an EVICTION of the key that does not
            // reach the binding takes it away (a removed device's act, R3); a key's own revocation never does here
            // (`live_owner` reads it, with its stated moment)
            // (what an eviction reaches is the one reading, [`end_reaches`]: its request's past and its `trusted_through`)
            let gone = key_evictions(c, self.law, self.spec, kid).into_iter().any(|e| !end_reaches(c, e, oi));
            if gone {
                None
            } else {
                own
            }
        } else {
            // R3: a device claims a node for its person; the link comes from everything held, whether or not the binding
            // names it, and a removal that does not have the binding in its past takes the device's authority
            act_person(c, self.law, self.spec, oi, kid, crate::key_end::none(), &|_| false, true)
        };
        if person.as_ref() != Some(a) {
            return None;
        }
        Some(a.clone())
    }

    /// Whether the owner `owner`'s binding `offer` is ended by one of `revokers` (the node key's revocations, as rows of
    /// the set read): the revocation names `offer` in its `refs.head`, and its signer is `owner` or a key of `owner`'s
    /// person read in the revocation's OWN past (the same voice, [`Persons::voice`]). It ends that binding only (CC
    /// 2.4.1.1 "Who may revoke a key", #114); any other signer concludes nothing here (the signer table's
    /// `key_revocation_no_standing`). `seat.owner_revoked`.
    pub(crate) fn owner_revoked(&self, revokers: &[usize], owner: &R::Key, offer: &R::Id) -> bool {
        let c = self.c;
        revokers.iter().any(|&q| {
            let qr = c.g.row(q);
            if !qr.head().contains(offer) {
                return false;
            }
            // R3: any live device of the owner's person ends the binding by revoking the node key; the link from everything
            // held, a removed device's revocation counted only where the removal has it in its past (`owner` is the
            // person, the binding's author)
            act_person(c, self.law, self.spec, q, qr.signer(), kv_of::<R, _>(self.spec), &|_| false, false).as_ref()
                == Some(owner)
        })
    }

    /// An owner qualifies over the set this reading reads (CC 3.2 "Who owns a key": "a binding whose owner is not a
    /// person counts for nothing"): (a) a person ([`owner_is_person`]: a concluded `user` registration, federation
    /// scope, held anywhere in the set); or (b) in a private room, a room key that holds a live `key` seat in a voice
    /// roster of the set, is no agent's ([`registered_agents`]: an agent voice's room key owns nothing, G40) and
    /// whose seat has not ended (G41, G42). TEXT (CC 3.2 under room keys) and the steward's ruling that room keys
    /// belong to members' devices, never to nodes. The one place the person-ness of an owner is read: monotone in the
    /// held rows (a registration arriving later can only make an owner qualify), so a binding concludes on its own
    /// two statements and owns once the registration is held. Read at a head or an instant, it is read over that
    /// reading's set: a set that does not hold the registration gives no owner (fail closed). `seat.owner_qualifies`.
    fn owner_qualifies(&self, owner: &R::Key, at: &R::Id) -> bool {
        let g = &self.c.g;
        let rows: Vec<&'a R> = self.c.cs().iter().map(|&q| g.row(q)).collect();
        let get = |i: &R::Id| self.by.get(i).copied();
        let gate: Option<&[&'a R]> = self.gate.as_deref();
        owner_qualifies_in(
            self.law,
            &rows,
            gate,
            &get,
            &|obj, sc, k| self.holders(sc, obj, None).contains(k),
            owner,
            Some(at),
        )
    }

    /// This reading with the person-registration gate of the owner reading read over `rows` (the concluded rows of the
    /// whole set a reader holds) beside the cut it reads everything else over (T1 clarification, 2026-12-04):
    /// [`owner_at_rows`] passes it. Only that a registration of the owner key as a person is HELD is read from `rows`;
    /// the binding, its withdrawal and every end stay in the set read, so the gate can only move a reading from no
    /// owner to the one owner the binding names.
    fn with_gate(mut self, rows: Vec<&'a R>) -> Self {
        self.gate = Some(rows);
        self
    }

    /// Who key `k` is over the deferrals of the agent whose key is `agent`, at this reading of the seats (CC 4.3), for
    /// a request naming `domain` (lowercased) or none. Read over a head's past, it is the seat a
    /// `deferral:response` is judged at ([`deferral_seat_at`]; [`crate::amendment`]).
    /// - [`DeferralSeat::Conferrer`]: `k` is the agent's steward, the one owner reading ([`Seats::owner`]): "an
    ///   agent's seat is conferred by its steward, the holder of its live owner-binding".
    /// - [`DeferralSeat::Unscoped`]: `k` is a person (no agent registration, no agent seat) seated in the unscoped
    ///   seat, [`DEFERRAL_SCOPE`] over the agent's key, by an offer the conferrer signed under its owner seat.
    /// - [`DeferralSeat::Handed`]: `k` stands in the unscoped seat on a live chain from the conferrer, and is not
    ///   that person: an agent the answering was handed to, or a further link.
    /// - [`DeferralSeat::Domain`]: `k` stands, on a live chain from the conferrer, in `{DEFERRAL_SCOPE}:{domain}`
    ///   only, for the domain the request names.
    /// - [`DeferralSeat::Unseated`]: none of these. A seat over the agent's key not on a chain from the conferrer
    ///   (one the agent's own key placed, `Conf::Own`) seats nobody here: "the agent's own key never confers it".
    ///
    /// The chain is read from the live seats ([`Seats::recs`]): no second walk.
    pub fn deferral_seat(&self, agent: &R::Key, k: &R::Key, domain: Option<&str>) -> DeferralSeat {
        let Some(conferrer) = self.owner(agent) else { return DeferralSeat::Unseated };
        if conferrer == *k {
            return DeferralSeat::Conferrer;
        }
        let o: ObjOf<R> = Obj::Key(agent.clone());
        // the links from the conferrer's owner seat down to a live seat's offer, where its chain starts there
        let links = |offer: &R::Id| -> Option<usize> {
            let mut at = *self.by.get(offer)?;
            let mut n = 1;
            while n <= self.law.depth + 1 {
                if at.conf() != Some(Conf::Seat) {
                    return None;
                }
                let up = *self.by.get(at.under()?)?;
                if up.scope().is_some_and(|s| s.as_ref() == "owner") {
                    let top =
                        up.obj().as_ref() == Some(&o) && up.to().contains(&conferrer) && at.signer() == &conferrer;
                    return top.then_some(n);
                }
                at = up;
                n += 1;
            }
            None
        };
        let chains = |s: &str| -> Vec<(usize, bool)> {
            if !self.stands(k, s, &o, None) {
                return Vec::new();
            }
            self.giving(s, &o, None)
                .filter(|r| r.k == *k)
                .filter_map(|r| links(&r.offer).map(|n| (n, r.scope.as_ref() == s)))
                .collect()
        };
        let unscoped = chains(DEFERRAL_SCOPE);
        if !unscoped.is_empty() {
            // (the holder's kind is asked of the row that conferred the seat, `KEY_KIND.md` 4: an agent's where that row is the key's
            // `agent` word or has it in its past, or where the key holds an `agent` seat. A word signed later changes nothing here)
            let agent_key = self.kinds_of(DEFERRAL_SCOPE, &o, k).1
                || self.recs.iter().any(|r| r.k == *k && r.scope.as_ref() == AGENT);
            let person = !agent_key && unscoped.iter().any(|&(n, exact)| n == 1 && exact);
            return if person { DeferralSeat::Unscoped } else { DeferralSeat::Handed };
        }
        let Some(d) = domain else { return DeferralSeat::Unseated };
        if !chains(&alloc::format!("{DEFERRAL_SCOPE}:{d}")).is_empty() {
            return DeferralSeat::Domain;
        }
        DeferralSeat::Unseated
    }

    /// The frontier of the counted acts on `o` that count, with its founding row.
    pub fn tips(&self, o: &ObjOf<R>) -> Vec<usize> {
        // CC 2.4.1.1 (2026-12-18): a founding record that is not its family's genesis head is no roster row (one_head_state drops it), so it
        // has no tips of its own; the rows built on it are read as built on the head
        if self.non_head(o) {
            return Vec::new();
        }
        let o = &self.al(o);
        if let Some(t) = self.tips_memo.borrow().get(o) {
            return t.clone();
        }
        let t = self.tips_of(o);
        self.tips_memo.borrow_mut().insert(o.clone(), t.clone());
        t
    }

    fn tips_of(&self, o: &ObjOf<R>) -> Vec<usize> {
        self.tips_skipping(o, &BTreeSet::new())
    }

    /// [`Seats::tips`] with the rows `skip` left out of the acts (the changes a removal names none of,
    /// [`next_change_names`]); never memoised.
    pub fn tips_skipping(&self, o: &ObjOf<R>, skip: &BTreeSet<usize>) -> Vec<usize> {
        let o = &self.al(o);
        let g = &self.c.g;
        // a renewal (a founding record that is not its family's head) is no act on the roster: the head is the one founding row
        let non_head = |id: &R::Id| self.hm.get(id).is_some_and(|h| h != id);
        let acts: Vec<usize> = self
            .c
            .cs()
            .iter()
            .copied()
            .filter(|&i| {
                let r = g.row(i);
                matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
                    && r.obj().map(|x| self.al(&x)).as_ref() == Some(o)
                    && (r.conf() == Some(Conf::Group) || self.al(&Obj::Row(r.id().clone())) == *o)
                    && !(non_head(r.id()) && founding(r))
                    && self.cut.counts(i)
                    && !self.stale.contains(&i)
                    && !self.beaten.contains(&i)
                    && !skip.contains(&i)
            })
            .collect();
        // a self roster's change that landed alone has its landing for its head, not the proposal
        let mut acts = acts;
        acts.extend(
            self.lone_tips
                .iter()
                .filter(|(i, ob)| ob == o && self.cut.counts(*i) && !skip.contains(i))
                .map(|(i, _)| *i),
        );
        // the frontier as a roster reads it: a founding record of a family of several names nothing, and a row naming one reads as
        // naming the head (CC 2.4.1.1; the ruling of 2026-12-18; `seat.head_past`), so a renewal's own names put nothing
        // in the past of the rows built on it
        if self.hm.is_empty() {
            return g.frontier(&acts);
        }
        let pasts: Vec<BTreeSet<usize>> = acts.iter().map(|&a| head_anc(g, &self.hm, a)).collect();
        acts.iter()
            .enumerate()
            .filter(|(n, &r)| !pasts.iter().enumerate().any(|(m, p)| m != *n && p.contains(&r)))
            .map(|(_, &r)| r)
            .collect()
    }

    /// With several tips, the keys holding `s` over `o` common to all of them; `None` with one tip or none.
    pub fn tips_common(&self, s: &str, o: &ObjOf<R>) -> Option<BTreeSet<R::Key>> {
        let o = &self.al(o);
        let key = (String::from(s), o.clone());
        if let Some(t) = self.common_memo.borrow().get(&key) {
            return t.clone();
        }
        let t = self.common_of(s, o);
        self.common_memo.borrow_mut().insert(key, t.clone());
        t
    }

    /// The seats read over one line of the concluded rows (the rows at `ids`), with the offers that seat each
    /// key in scope `s` over `o`.
    /// A tip's line: the concluded rows in its past, with the acceptances held that complete an offer there (a seat
    /// is two consents, (a): an acceptance concluded after the tip completes the seat its offer places at the tip).
    fn tip_ids(&self, t: usize, o: &ObjOf<R>) -> Vec<usize> {
        let g = &self.c.g;
        // a tip's line as a roster reads it: a founding record of a family of several names nothing and a row naming one reads as
        // naming the head, so the line is the tip, the head and what the head's own past holds (CC 2.4.1.1; `seat.head_past`)
        let mut ids: Vec<usize> = if self.hm.is_empty() {
            self.c.cs().iter().copied().filter(|&q| q == t || g.in_past(q, t)).collect()
        } else {
            let hp = head_anc(g, &self.hm, t);
            self.c.cs().iter().copied().filter(|&q| q == t || hp.contains(&q)).collect()
        };
        let rows: Vec<&R> = self.c.cs().iter().map(|&q| g.row(q)).collect();
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
        let at = |q: &R| g.idx(q.id()).is_some_and(|i| i == t || g.in_past(i, t));
        let in_past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
            (Some(a), Some(b)) => g.in_past(a, b),
            _ => false,
        };
        let sg = signs_by_past(&rows, &in_past, self.law, self.spec);
        let lv = leaves_by_past(&rows, &in_past, self.law, self.spec, &sg);
        ids.extend(completing(&rows, self.law, &by, o, &at, &in_past, &sg, &lv).iter().filter_map(|q| g.idx(q.id())));
        // a device list's change (or a voice's list's) stands by its answers, which are after it: the answers held to the changes
        // of this line are read with it, as [`members_at`] reads them
        if is_self_kind(kind_of(self.law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), o)) {
            let ans: Vec<usize> = self
                .c
                .cs()
                .iter()
                .copied()
                .filter(|&q| {
                    let a = g.row(q);
                    a.seat_kind() == SeatKind::Answer
                        && !ids.contains(&q)
                        && a.answers().and_then(|of| g.idx(of)).is_some_and(|of| ids.contains(&of))
                })
                .collect();
            ids.extend(ans);
        }
        ids.sort_unstable();
        ids
    }
    fn line_seats(&self, ids: &[usize], s: &str, o: &ObjOf<R>) -> BTreeMap<R::Key, BTreeSet<R::Id>> {
        let g = &self.c.g;
        let sc = Concluded::with(g.sub(ids.iter().map(|&q| g.row(q))), None);
        let q = Seats::build(&sc, self.law, self.spec, None, Some(&self.dropped), None);
        let mut seated: BTreeMap<R::Key, BTreeSet<R::Id>> = BTreeMap::new();
        let o = &q.al(o);
        for r in q.recs.iter().filter(|r| r.obj == *o && q.has(r, s)) {
            seated.entry(r.k.clone()).or_default().insert(r.offer.clone());
        }
        seated
    }

    /// With several tips, the keys holding `s` over `o` when every tip's changes are folded (KERNEL.md section
    /// 7; `models/roster_fork/fold.py`); `None` with one tip or none.
    ///
    /// * A key every tip seats is in.
    /// * A key some tip's line removed is out, unless a later addition of it has that removal in its past. So a
    ///   key one tip admits and another removes is out.
    /// * A key some tip adds is in where the counted offer that adds it meets its count on the voices of keys
    ///   the fold seats, over the members at its heads that the fold seats: a least fixed point from the common
    ///   keys.
    /// * Tips that differ in protocol or policy do not fold: the answer is then the keys common to them. The regime of a tip
    ///   is the record version in force there, compared on its `consensus_protocol`, [`SeatRow::regime_entrenched`],
    ///   [`SeatRow::regime_policy`] and [`SeatRow::regime_membership`] (CC 2.7.8), and a founders' seating; with no acts
    ///   table, the row's stated [`SeatRow::regime`]. Two tips under one record version are equal with nothing read; a
    ///   member the host does not read ([`Fact::Unread`]) is equal to nothing but itself, so two versions that leave it
    ///   unread wait.
    pub fn tips_fold(&self, s: &str, o: &ObjOf<R>) -> Option<BTreeSet<R::Key>> {
        let o = &self.al(o);
        let at = (String::from(s), o.clone());
        if let Some(t) = self.fold_memo.borrow().get(&at) {
            return t.clone();
        }
        let t = self.fold_of(s, o, &at);
        self.fold_memo.borrow_mut().insert(at, t.clone());
        t
    }

    fn fold_of(&self, s: &str, o: &ObjOf<R>, key: &(String, ObjOf<R>)) -> Option<BTreeSet<R::Key>> {
        let tp = self.tips(o);
        if tp.len() <= 1 {
            return None;
        }
        let g = &self.c.g;
        let lines: Vec<Line<R>> = tp
            .iter()
            .map(|&t| {
                let ids = self.tip_ids(t, o);
                let seated = self.line_seats(&ids, s, o);
                (ids, seated)
            })
            .collect();
        let mut common: BTreeSet<R::Key> = lines[0].1.keys().cloned().collect();
        let mut union: BTreeSet<R::Key> = BTreeSet::new();
        for (_, sd) in &lines {
            common.retain(|k| sd.contains_key(k));
            union.extend(sd.keys().cloned());
        }
        // the regime: once the binding reads it, the room's protocol in force in each tip's past (each act's own
        // policy is fixed by the table and no part of it); with no acts table, the row's stated regime
        // a tip that changes the record's founder set (a founder's seating) is a regime of its own too: tips on either
        // side of it wait at their common members
        // (a founders' amendment of an infrastructure record, scope `record` with role founder, is such a seating too)
        let founders = |t: usize| {
            let r = g.row(t);
            matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
                && (r.scope().is_some_and(|s| s.as_ref() == "founder")
                    || (r.scope().is_some_and(|s| s.as_ref() == "record")
                        && role_of(r).is_some_and(|x| x.as_ref() == "founder")
                        && !r.to().is_empty()))
        };
        let founding_row: Option<&R> = match o {
            Obj::Row(i) => g.idx(i).map(|x| g.row(x)),
            Obj::Key(_) => None,
        };
        let regimes: BTreeSet<Regime<'_, R>> = tp
            .iter()
            .map(|&t| {
                let own = founders(t).then_some(t);
                if self.law.acts.is_none() {
                    return (g.row(t).regime(), Held::Absent, Held::Absent, Held::Absent, own);
                }
                // a tip that is itself a change of the record's protocol is under its NEW protocol, so tips on either
                // side of the change are two regimes and wait (the text's wait rule, the ruling of 2026-11-27)
                if is_amendment(g.row(t), o) {
                    let (p, e, po, m) = record_regime(Some(g.row(t)), founding_row);
                    return (p, e, po, m, own);
                }
                // the past as a roster reads it ([`head_anc`]): the founding records of one key are one genesis head, so a tip under
                // any of them has the head's record in its past and is under the head's regime, not under none
                let anc: Vec<usize> = if self.hm.is_empty() {
                    in_past_of(g, self.c.cs().iter().copied(), t)
                } else {
                    head_anc(g, &self.hm, t).into_iter().filter(|&q| self.c.concluded(q)).collect()
                };
                let pt = Past::new(g, t, &anc);
                let (p, e, po, m) = record_regime(protocol_record(&pt, self.law, self.spec, o), founding_row);
                (p, e, po, m, own)
            })
            .collect();
        if regimes.len() > 1 {
            return Some(common); // tips that differ in protocol or policy wait
        }
        // k is seated at some tip by an offer that every other line either never held k against, or removed k
        // in that offer's past
        // per line, the keys any of its offers over `o` names: a line outside this set never seated k, so it
        // cannot have removed k, and no seats need reading for it
        let named: Vec<BTreeSet<&R::Key>> = lines
            .iter()
            .map(|(ids, _)| {
                ids.iter()
                    .map(|&q| g.row(q))
                    .filter(|r| r.seat_kind() == SeatKind::Offer && r.obj().map(|x| self.al(&x)).as_ref() == Some(o))
                    .flat_map(|r| r.to().iter())
                    .collect()
            })
            .collect();
        let seen_at: RefCell<BTreeMap<Vec<usize>, BTreeSet<R::Key>>> = RefCell::new(BTreeMap::new());
        let survives = |k: &R::Key| {
            lines.iter().any(|(_, sd)| {
                sd.get(k).is_some_and(|offs| {
                    offs.iter().any(|off| {
                        let Some(oi) = g.idx(off) else { return false };
                        lines.iter().zip(&named).all(|((ids2, sd2), named2)| {
                            if sd2.contains_key(k) || !named2.contains(k) {
                                return true;
                            }
                            if ids2.contains(&oi) {
                                return false; // this line ended the very seat
                            }
                            let seen: Vec<usize> = in_past_of(g, ids2.iter().copied(), oi);
                            // the seats over one subset are read once, by its row ids (no answer changes)
                            let mut m = seen_at.borrow_mut();
                            let held = m
                                .entry(seen.clone())
                                .or_insert_with(|| self.line_seats(&seen, s, o).into_keys().collect());
                            !held.contains(k) // else removed beside it
                        })
                    })
                })
            })
        };
        let cand: Vec<R::Key> = union.iter().filter(|k| !common.contains(*k) && survives(k)).cloned().collect();
        // every counted offer that adds k meets its count on the voices of keys the fold seats, over the
        // members at its heads that the fold seats
        let members: MembersAt<R> = MembersAt::default();
        let count_holds = |k: &R::Key, seated: &BTreeSet<R::Key>| {
            let offs: BTreeSet<&R::Id> = lines.iter().filter_map(|(_, sd)| sd.get(k)).flatten().collect();
            offs.into_iter().all(|off| {
                let Some(i) = g.idx(off) else { return false };
                let r = g.row(i);
                if r.conf() != Some(Conf::Group) {
                    // a family's lone landing is its proposer's, as a PERSON: the landing's signer is read as the person it
                    // speaks for, so a counted removal of the proposer beside the landing holds the admitted person out
                    // of the fold (CC 3.3.4, the ruling of 2026-12-25)
                    let lone = r
                        .landing()
                        .and_then(|(op, _)| g.idx(op))
                        .is_some_and(|x| g.row(x).seat_kind() == SeatKind::Proposal);
                    let who: R::Key = if lone {
                        let anc: Vec<usize> = in_past_of(g, self.c.cs().iter().copied(), i);
                        let rows: Vec<&R> = anc.iter().map(|&q| g.row(q)).collect();
                        party_of(&signs_on(&rows, self.law, self.spec, r, r.signer()), r.signer())
                            .unwrap_or_else(|| r.signer().clone())
                    } else {
                        r.signer().clone()
                    };
                    return seated.contains(&who) || !union.contains(&who);
                }
                // a vote is judged at the past of the row it is on (D11, R3b): a change of a device list or a voice's list of
                // room keys that stands was counted there with its answers ([`quorum_standing`]) and is not counted again
                // here, so a removal beside it takes no vote from it
                let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
                if r.obj().is_some_and(|o| is_self_kind(kind_of(self.law, &get, &o))) {
                    return true;
                }
                let anc: Vec<usize> = in_past_of(g, self.c.cs().iter().copied(), i);
                let p = Past::new(g, i, &anc);
                let Some(obj) = r.obj() else { return false };
                let counted = r.counted().map(|c| c.as_ref()).unwrap_or("member");
                let of_seated =
                    if obj == *o && counted == s { Some(seated.clone()) } else { self.tips_fold(counted, &obj) };
                let Ok(fs) = policy_in_force(self.law, self.spec, &p, r) else { return false };
                // joined policies are a change of the record's, which seats no key
                let [f] = fs.as_slice() else { return true };
                let held = HeldTo::Again(of_seated.as_ref());
                count_under(&p, self.law, self.spec, Some(&members), f, &BTreeSet::new(), held)
            })
        };
        // a count over this scope asked meanwhile reads the common keys
        self.fold_memo.borrow_mut().insert(key.clone(), Some(common.clone()));
        let mut got = common;
        loop {
            // least fixed point: a voice counts once its key is in
            let more: Vec<R::Key> =
                cand.iter().filter(|k| !got.contains(*k) && count_holds(k, &got)).cloned().collect();
            if more.is_empty() {
                break;
            }
            got.extend(more);
        }
        Some(got)
    }

    fn common_of(&self, s: &str, o: &ObjOf<R>) -> Option<BTreeSet<R::Key>> {
        let tp = self.tips(o);
        if tp.len() <= 1 {
            return None;
        }
        let g = &self.c.g;
        let mut out: Option<BTreeSet<R::Key>> = None;
        for t in tp {
            let sub: Vec<&R> = self.tip_ids(t, o).into_iter().map(|q| g.row(q)).collect();
            let sc = Concluded::with(g.sub(sub), None);
            let q = Seats::build(&sc, self.law, self.spec, None, Some(&self.dropped), None);
            let m: BTreeSet<R::Key> =
                q.recs.iter().filter(|r| r.obj == q.al(o) && q.has(r, s)).map(|r| r.k.clone()).collect();
            out = Some(match out {
                None => m,
                Some(x) => x.intersection(&m).cloned().collect(),
            });
        }
        out
    }
}

/// Seats read **at a held row** (0.3): the instant is the one row `at` states ([`crate::Dated`]), never a
/// clock. A seat counts at that instant only when the offer that seats it covers it: stated at or before it,
/// and not ended by it (`asserted_at <= t < valid_until`, [`crate::covers_at`]). An owner's standing judged at
/// the row being admitted is `holders_at(owner, node, None, admitted)`. The tip reading is the fold
/// ([`Seats::tips_fold`]).
///
/// Only the seating offer's own instants are read. A seat conferred under an offer whose own standing ended is
/// not ended by it here; that chain is the conferring offer's `valid_until`, which the caller states on the
/// conferred offer when it applies.
impl<'c, 'a, R: SeatRow + crate::Dated, S: CutSpec<R>> Seats<'c, 'a, R, S> {
    fn offer_covers(&self, offer: &R::Id, t: &R::Instant) -> bool {
        let g = &self.c.g;
        g.idx(offer).is_some_and(|i| {
            let r = g.row(i);
            crate::covers_at(r.asserted_at(), r.valid_until(), t)
        })
    }

    /// The keys holding scope `s` over `o` at the instant row `at` states; `None` when `at` is not held or
    /// states no instant.
    pub fn holders_at(
        &self,
        s: &str,
        o: &ObjOf<R>,
        root: Option<&Root<R::Id, R::Key>>,
        at: &R::Id,
    ) -> Option<BTreeSet<R::Key>> {
        let t = self.c.g.instant_of(at)?;
        let got: BTreeSet<R::Key> =
            self.giving(s, o, root).filter(|r| self.offer_covers(&r.offer, &t)).map(|r| r.k.clone()).collect();
        Some(match self.tips_fold(s, o) {
            None => got,
            Some(c) => got.intersection(&c).cloned().collect(),
        })
    }

    /// Whether key `k` stands in scope `s` over `o` at the instant row `at` states; `None` when `at` is not
    /// held or states no instant.
    pub fn stands_at(
        &self,
        k: &R::Key,
        s: &str,
        o: &ObjOf<R>,
        root: Option<&Root<R::Id, R::Key>>,
        at: &R::Id,
    ) -> Option<bool> {
        let t = self.c.g.instant_of(at)?;
        Some(self.stands_at_instant(k, s, o, root, &t))
    }

    /// Whether key `k` stands in scope `s` over `o` within a seat's term at the instant `t` a row states: at `t`,
    /// [`Seats::stands_at_instant`]; with no instant (`None`), only by a seat whose offer states no term (no instant
    /// meets no term). The one read of a seat's term for a licence ([`crate::trust_rows`]).
    pub fn stands_within(
        &self,
        k: &R::Key,
        s: &str,
        o: &ObjOf<R>,
        root: Option<&Root<R::Id, R::Key>>,
        t: Option<&R::Instant>,
    ) -> bool {
        match t {
            Some(t) => self.stands_at_instant(k, s, o, root, t),
            None => {
                let g = &self.c.g;
                let any = self
                    .giving(s, o, root)
                    .any(|r| r.k == *k && g.idx(&r.offer).is_some_and(|i| g.row(i).valid_until().is_none()));
                any && self.tips_fold(s, o).is_none_or(|c| c.contains(k))
            }
        }
    }

    /// Whether key `k` stands in scope `s` over `o` at instant `t`: [`Seats::stands_at`] at an instant the caller
    /// read from a row these seats do not hold (a licence read over its own past, [`crate::trust_rows`]).
    pub fn stands_at_instant(
        &self,
        k: &R::Key,
        s: &str,
        o: &ObjOf<R>,
        root: Option<&Root<R::Id, R::Key>>,
        t: &R::Instant,
    ) -> bool {
        let any = self.giving(s, o, root).any(|r| r.k == *k && self.offer_covers(&r.offer, t));
        any && self.tips_fold(s, o).is_none_or(|c| c.contains(k))
    }
}

/// The scope of a seat over one party's deferrals (CC 4.3, CC 3.4.7): `resolve_deferral`, and a domain seat's
/// `resolve_deferral:{domain}` (a narrowing by one `:` segment, [`covers`]). An owner, and a self, confers it
/// ([`crate::tables::seat_law_text`]); the Constitution's ruling of 2026-12-01 named it so in the law (it was `wa`).
pub const DEFERRAL_SCOPE: &str = "resolve_deferral";

/// Who a key is over an agent's deferrals at one reading of the seats ([`Seats::deferral_seat`]; CC 4.3).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DeferralSeat {
    /// The conferrer of the agent's seat: its steward, the holder of its live owner-binding.
    Conferrer,
    /// The person holding the agent's unscoped seat, conferred by the conferrer itself.
    Unscoped,
    /// On a live chain from the conferrer bearing the unscoped seat, not that person: an agent handed the answering.
    Handed,
    /// On a live chain from the conferrer bearing the domain seat the request names.
    Domain,
    /// No seat bearing what the request needs.
    Unseated,
}

impl DeferralSeat {
    /// A response it signs is admitted (CC 4.3, Admission): every seat but [`DeferralSeat::Unseated`].
    pub fn answers(self) -> bool {
        self != DeferralSeat::Unseated
    }
    /// An approval it signs may authorise an identity amendment (CC 4.3: "it is signed by the conferrer or by the
    /// person holding the unscoped seat"; CC 3.1.5).
    pub fn approves(self) -> bool {
        matches!(self, DeferralSeat::Conferrer | DeferralSeat::Unscoped)
    }
    /// The seat's name in `models/causal_kernel/amendment.py` and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            DeferralSeat::Conferrer => "conferrer",
            DeferralSeat::Unscoped => "unscoped",
            DeferralSeat::Handed => "handed",
            DeferralSeat::Domain => "domain",
            DeferralSeat::Unseated => "unseated",
        }
    }
}

/// [`Seats::deferral_seat`] at the held row `head`: read over the concluded rows in `head`'s past, `head` among them
/// (the head a `deferral:response` names in `refs.head`, CC 4.3: "the newest its signer holds of the record that
/// seats it"). `None` where `head` is not held or did not conclude: the reading waits on it.
pub fn deferral_seat_at<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    head: &R::Id,
    agent: &R::Key,
    k: &R::Key,
    domain: Option<&str>,
) -> Option<DeferralSeat> {
    let h = c.g.idx(head).filter(|&h| c.concluded(h))?;
    let rows = c.cs().iter().copied().filter(|&q| q == h || c.g.in_past(q, h)).map(|q| c.g.row(q));
    let sc = concluded_in(c.g.order(), rows);
    Some(Seats::new(&sc, law, spec, None).deferral_seat(agent, k, domain))
}

/// Whether unseat `u` cuts a roster seat key `k` holds over `obj`: an offer in `u`'s past seats `k` in the
/// unseat's scope (or it is the founding row, holding `member`, and the scope is `member`). A cut of a roster
/// scope the key does not hold ends no stay, and so no duty seat.
fn holds_roster<R: SeatRow>(c: &Concluded<'_, R>, law: &SeatLaw, u: usize, k: &R::Key, obj: &ObjOf<R>) -> bool {
    let g = &c.g;
    let Some(us) = g.row(u).scope() else { return false };
    c.cs().iter().copied().any(|q| seated_by(law, g.row(q), us, k, obj) && g.in_past(q, u))
}

/// Offer `m` seats key `k` over `obj` in roster scope `us` ([`holds_roster`] of one row): one of the scopes it
/// gives `k` (a founding record's several seats included), or the founding row holding `member`.
fn seated_by<R: SeatRow>(law: &SeatLaw, m: &R, us: &R::Word, k: &R::Key, obj: &ObjOf<R>) -> bool {
    m.seat_kind() == SeatKind::Offer
        && m.obj().as_ref() == Some(obj)
        && m.to().contains(k)
        && (seat_scopes(m, k, signed_by(m, k)).iter().any(|s| s.s() == us.as_ref())
            || (us.as_ref() == "member" && founding(m) && roster_offer(law, m)))
}

/// The room's count's receipt `q` of lone removal `x` (CIRISConstitution#218): a count over the persons of
/// `x`'s room, whatever room or counted scope the row states, at heads none older than `x`'s (each is `x`'s
/// head or has it in its past), the remover no voice of it and not counted over. Its count is [`room_count`]:
/// more than half of the persons of the room less the remover, never fewer than two, whatever policy or need the
/// row states (one key's `accord_halt`, or a declared need of none, is no receipt).
fn count_receipt<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    q: usize,
    x: usize,
    law: &SeatLaw,
    spec: &S,
    cache: &MembersAt<R>,
) -> bool {
    let g = &c.g;
    let (qr, xr) = (g.row(q), g.row(x));
    let Some(obj) = xr.obj() else { return false };
    if qr.obj().as_ref() != Some(&obj) || qr.over().is_some_and(|o| o != obj) {
        return false;
    }
    let hx: Vec<usize> = xr.head().iter().filter_map(|h| g.idx(h)).collect();
    let fresh = |h: &R::Id| g.idx(h).is_some_and(|hi| hx.iter().any(|&e| hi == e || g.in_past(e, hi)));
    if qr.head().is_empty() || !qr.head().iter().all(fresh) {
        return false;
    }
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), q);
    let p = Past::new(g, q, &anc);
    let mut mem = persons_at_with(&p, law, spec, &obj, qr.head(), "member", Some(cache));
    for k in left_in_past_by(&p, law, spec, &obj, "member") {
        mem.remove(&k);
    }
    // the room less the remover by person, in the base as in the voices (R5: one rule for a count that judges one
    // member's act, as the overturn and the lift)
    let rows: Vec<&R> = p.rows().collect();
    let pp = Persons::of_row(&rows, law, spec, &obj, Some(qr), Some(cache));
    let (mem, v) = pp.count_less(&mem, &voices_with(qr, &p, spec), None, &act_author(&p, law, spec, &pp, xr));
    let yes = v.iter().filter(|k| mem.contains(*k)).count();
    // the members' check of one member's act, whatever policy or need the row states
    room_count(yes, mem.len())
}

/// The overturn's fraction (F2): more than `OVERTURN_NUM / OVERTURN_DEN` of the base (the table's `moderation_overturn`
/// row, enact `strict_majority`). The one definition: [`overturn_needed`], `room_count`, the window's clause
/// ([`crate::window::overturn_how`]) and the screen's [`crate::moderation::voices_needed`] all read it here.
pub const OVERTURN_NUM: usize = 1;
/// The voices a family's counted removal of a member takes besides the member removed, under every protocol but
/// `founder_only` (CC 3.1.3.2 "A removal has no such second voice, so one signature never removes"; the owner's decision of
/// 2026-12-24, which reverses the ruling of 2026-11-30 that a family has no floor): in a family of two nobody is removed,
/// and resignation is the exit. The one exception is `founder_only`: one active founder removes alone.
pub const FAMILY_REMOVAL_FLOOR: usize = 2;
/// See [`OVERTURN_NUM`].
pub const OVERTURN_DEN: usize = 2;
/// The overturn's floor (F2): never fewer than two voices (CC 4.5.13: "The floor is two voices").
pub const OVERTURN_FLOOR: usize = 2;

/// The voices the members' check of one member's act needs of a base of `base` members (F2): the least `yes` with
/// `yes / base` more than [`OVERTURN_NUM`] / [`OVERTURN_DEN`], never fewer than [`OVERTURN_FLOOR`]. THE ONE definition
/// of the overturn's threshold: the lift's count, the count's receipt of a lone removal, the window's clause and the
/// screen's voices needed read it. The Python twin is `seat.room_count` over `POLICY["moderation_overturn"]`.
pub fn overturn_needed(base: usize) -> usize {
    core::cmp::max(OVERTURN_NUM * base / OVERTURN_DEN + 1, OVERTURN_FLOOR)
}

/// The members' check of one member's act (the overturn's lift, the count's receipt of a lone removal): more than
/// half of the base, never fewer than two voices ([`overturn_needed`]). Whatever policy or need a row states, these
/// counts are read by this rule alone.
fn room_count(yes: usize, base: usize) -> bool {
    yes >= overturn_needed(base)
}

/// Whether unseat `u` (a row of `c` that counts) is a moderator's lone removal of an agent's key made under the
/// remover's standing: it concludes as a lone removal, and the room's count of it is not met (a removal the
/// persons' count carries is the count's act, not the moderator's).
fn lone_act<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    u: usize,
    law: &SeatLaw,
    spec: &S,
    cache: &MembersAt<R>,
) -> bool {
    let g = &c.g;
    let r = g.row(u);
    if r.conf() != Some(Conf::Group) || r.to().len() != 1 || r.scope().map(|s| s.as_ref()) != Some(AGENT) {
        return false;
    }
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), u);
    // the answer reads the row's own past and the reading state alone: kept per (row, past, state) for every build
    // that shares the cache (each build below a build asks it of every lone removal again). The row names its object, and
    // the object's kind decides the removing standing ([`removing_standing`]), so a community's reading and a family's
    // never share an entry
    let key = cache.gate_key(r.id(), false, anc.iter().map(|&q| g.row(q).id().clone()).collect());
    let known = cache.lone_acts.borrow().get(&key).copied();
    if let Some(v) = known {
        return v;
    }
    let p = Past::new(g, u, &anc);
    let v = lone_removal(r, &p, law, spec, Some(cache)) && !count_met(&p, law, spec, Some(cache));
    cache.lone_acts.borrow_mut().insert(key, v);
    v
}

/// The lone removals among `unseats` that the end rule holds out of force over `c` ([`removal_in_force`]).
fn out_of_force<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    own: Option<&R::Key>,
    by: &BTreeMap<&R::Id, &R>,
    unseats: &[(usize, Option<ObjOf<R>>)],
    cache: &MembersAt<R>,
) -> BTreeSet<R::Id> {
    let g = &c.g;
    let acts: Vec<usize> = unseats.iter().map(|(u, _)| *u).filter(|&u| lone_act(c, u, law, spec, cache)).collect();
    // the author's withdrawal of its own lone removal restores the seat (CC 4.5.13, R3): the removal is out, whatever
    // else holds, and is no end of anything and no voice (a withdrawn removal is not in force, as one the end rule drops)
    let wd: BTreeSet<usize> = acts.iter().copied().filter(|&u| withdrawn_by_author(c, law, spec, u)).collect();
    let acts: Vec<usize> = acts.into_iter().filter(|u| !wd.contains(u)).collect();
    let withdrawn = || -> BTreeSet<R::Id> { wd.iter().map(|&u| g.row(u).id().clone()).collect() };
    if acts.is_empty() {
        return withdrawn();
    }
    let lone: BTreeSet<usize> = acts.iter().copied().collect();
    // No cascade (CIRISConstitution#218): a lone removal out of force ends no standing (and voids no receipt: a
    // receipter is a person, and a lone removal removes only an agent). So an act's verdict waits for the verdict
    // of every other lone removal y that could end its remover's standing (y removes the remover), whether y is
    // in its past (an end it reads under E4 only if y is in force), concurrent with it, or after it (E8). One
    // exception, an ordered pair: where y has x in its past and x could end y's standing too, y is in
    // force only if x is not, so y cannot be what puts x out of force: x is decided first, without y (no end of
    // it and no cut in its reading), and y then reads x's verdict. The acts are decided one strongly connected
    // component at a time, in rounds: every component whose waits are decided, against what the rounds before
    // decided out of force. A component of two or more (agent moderators removing each other at one head, a pair
    // or a ring) is decided together, each read as an end of another's: CC 2.7.7 rule 5, read for a set, two cuts
    // by keys of equal standing that undo each other stay contested, until a voice none of them can remove
    // settles them (a person's receipt, or the count's).
    let n = acts.len();
    // act j could end the standing of act i's remover: it removes that remover
    let dep = |i: usize, j: usize| {
        let (xr, yr) = (g.row(acts[i]), g.row(acts[j]));
        i != j && yr.obj() == xr.obj() && yr.to().first() == Some(xr.signer())
    };
    // the ordered pairs act i opens: a later act it could end, which could end it
    let after: Vec<BTreeSet<usize>> =
        (0..n).map(|i| (0..n).filter(|&j| dep(i, j) && dep(j, i) && g.in_past(acts[i], acts[j])).collect()).collect();
    let waits: Vec<BTreeSet<usize>> =
        (0..n).map(|i| (0..n).filter(|&j| dep(i, j) && !after[i].contains(&j)).collect()).collect();
    let mut nows: BTreeMap<BTreeSet<R::Id>, Seats<'_, '_, R, S>> = BTreeMap::new();
    let mut decided: BTreeMap<usize, bool> = BTreeMap::new();
    let mut out: BTreeSet<usize> = BTreeSet::new();
    while decided.len() < n {
        let pend: Vec<usize> = (0..n).filter(|j| !decided.contains_key(j)).collect();
        let reach: Vec<BTreeSet<usize>> = (0..n)
            .map(|i| {
                let mut seen: BTreeSet<usize> = BTreeSet::new();
                if decided.contains_key(&i) {
                    return seen;
                }
                let mut todo = alloc::vec![i];
                while let Some(t) = todo.pop() {
                    for &j in &waits[t] {
                        if !decided.contains_key(&j) && seen.insert(j) {
                            todo.push(j);
                        }
                    }
                }
                seen
            })
            .collect();
        let mut comps: Vec<BTreeSet<usize>> = Vec::new();
        for &i in &pend {
            let mut comp: BTreeSet<usize> = reach[i].iter().copied().filter(|&j| reach[j].contains(&i)).collect();
            comp.insert(i);
            let ready = comp.iter().all(|&m| waits[m].iter().all(|j| decided.contains_key(j) || comp.contains(j)));
            if ready && !comps.contains(&comp) {
                comps.push(comp);
            }
        }
        let excl: BTreeSet<usize> = out.iter().map(|&j| acts[j]).chain(wd.iter().copied()).collect();
        let mut got: Vec<(usize, bool)> = Vec::new();
        for comp in &comps {
            for &j in comp {
                // an ordered pair's later act is no end of the earlier, and no cut in its reading
                let ex: BTreeSet<usize> = excl.iter().copied().chain(after[j].iter().map(|&k| acts[k])).collect();
                let drop: BTreeSet<R::Id> = ex.iter().map(|&y| g.row(y).id().clone()).collect();
                let now = nows
                    .entry(drop.clone())
                    .or_insert_with(|| Seats::build(c, law, spec, own, Some(&drop), Some(cache)));
                let v = removal_in_force(c, acts[j], law, spec, by, unseats, now, cache, &ex, &lone, "moderate");
                got.push((j, v));
            }
        }
        for (j, v) in got {
            decided.insert(j, v);
            if !v {
                out.insert(j);
            }
        }
    }
    let decided: BTreeMap<usize, bool> = decided.into_iter().map(|(j, v)| (acts[j], v)).collect();
    decided.into_iter().filter(|(_, v)| !*v).map(|(x, _)| g.row(x).id().clone()).chain(withdrawn()).collect()
}

/// CC 4.5.13 (R3): lone removal `u` (a row of `c`) is withdrawn by its author: a concluded withdrawal naming it
/// ([`SeatRow::target`]), signed by `u`'s author's person (any live device of it, read in the withdrawal's own past, as
/// the removal itself is read: [`person_set_over`]) and made with `u` in its past. It restores the seat and admits
/// nothing: the key's seat is read as it was before `u` ([`out_of_force`] holds it out of force, so it ends nothing
/// and is no voice). The Python twin is `seat.withdrawn_by_author`.
fn withdrawn_by_author<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, u: usize) -> bool {
    let g = &c.g;
    let ur = g.row(u);
    // the person a signer was at row `at`: the keys it signs as over the rows in `at`'s own past
    let person_at = |at: usize, k: &R::Key| -> BTreeSet<R::Key> {
        if let Some(s) = c.signed(at) {
            return s.keys.clone();
        }
        let rows: Vec<&R> = in_past_of(g, c.cs().iter().copied(), at).into_iter().map(|q| g.row(q)).collect();
        signs_on(&rows, law, spec, g.row(at), k)
    };
    c.cs().iter().copied().any(|w| {
        let wr = g.row(w);
        wr.seat_kind() == SeatKind::Withdraw
            && wr.target() == Some(ur.id())
            && g.in_past(u, w)
            && (wr.signer() == ur.signer() || !person_at(w, wr.signer()).is_disjoint(&person_at(u, ur.signer())))
    })
}

/// CC 4.5.13 read with the end rule (CC 2.4.1.1, CC 4.5.5; `conferral`, rules E2 to E8, re-expressed over
/// seat rows): a moderator's lone removal `x` is an act under its `moderate` standing.
///
/// * E7: a seat that gave the remover `moderate` at the heads `x` names is live now (`now`, the seats with every
///   removal taken as made) and no end of it is held: in force. A seat taken up after `x`'s head authorises
///   nothing earlier, and nothing puts `x` back in force once each such seat has an end held (CC 2.4.1.1: "A
///   receipt ... revives no act"): not the same offer accepted again, not a new conferral. An end in the past
///   of the heads `x` names is not read (the seat was live there again).
/// * The ends of its standing held: a withdrawal of a standing offer by its holder (or by the conferrer of
///   an offer that is not counted), of the holder's acceptance of one, or of the holder's stay; a counted
///   unseat that cuts the holder's standing seat or its roster seat with a standing offer in its past. The
///   standing is the seats that give the remover `moderate` at the heads `x` names.
/// * E4: an end in `x`'s past: not in force (not counted). E3: `x` names a head that has every head of the
///   end's in its past (`h_e`: a counted end's heads; a withdrawal's newest counted acts on the room): not in
///   force (not counted).
/// * E8: otherwise in force only under a receipt of `x` (a [`SeatKind::Ack`] whose `of` is `x`) by a duty
///   holder at the heads `x` names other than the remover, without the end in its past. E2: else not in force.
///
/// With several ends held, in force only where each keeps it. Where the standing is gone and no end of it is
/// held, E2 and E8 with no end.
#[allow(clippy::too_many_arguments)]
fn removal_in_force<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    x: usize,
    law: &SeatLaw,
    spec: &S,
    by: &BTreeMap<&R::Id, &R>,
    unseats: &[(usize, Option<ObjOf<R>>)],
    now: &Seats<'_, '_, R, S>,
    cache: &MembersAt<R>,
    not_ends: &BTreeSet<usize>,
    lone: &BTreeSet<usize>,
    scope: &str,
) -> bool {
    let g = &c.g;
    let xr = g.row(x);
    let Some(obj) = xr.obj() else { return true };
    // a family has no duty holder: a member's seat is the standing a lone removal is read on, and a member's receipt
    // keeps it (R2: [`removing_standing`]); a duty other than `moderate` is read as it is stated
    let scope =
        if scope == "moderate" { removing_standing(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), &obj) } else { scope };
    // the remover's key: the person its signer speaks for over the rows held (a moderator's act is its person's, from
    // any live device), else the signer itself
    let sgs = |w: &R| match g.idx(w.id()) {
        Some(at) => act_signs_held(c, law, spec, at, w.signer()),
        None => own_signs(w),
    };
    // a signer that speaks for nobody at its act (a removed device) has no standing of its own, though its key names the person
    let nobody = sgs(xr).is_empty();
    let m_own: R::Key = sgs(xr).into_iter().find(|k| k != xr.signer()).unwrap_or_else(|| xr.signer().clone());
    let m = &m_own;
    // the standing at the heads x names, and the duty holders there
    let mut standing: BTreeSet<SeatOf<R>> = BTreeSet::new();
    let mut duty: Option<BTreeSet<R::Key>> = None;
    let mut agents: Option<BTreeSet<R::Key>> = None;
    // x's own past: its acceptances that complete a seat at a head it names are read with that head (a seat is two
    // consents: the ruling of 2026-11-26 on acceptances, (a))
    let px: Vec<usize> = in_past_of(g, c.cs().iter().copied(), x);
    let px_rows: Vec<&R> = px.iter().map(|&q| g.row(q)).collect();
    let in_past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    let sgx = signs_by_past(&px_rows, &in_past, law, spec);
    let lvx = leaves_by_past(&px_rows, &in_past, law, spec, &sgx);
    for h in xr.head() {
        let Some(hi) = g.idx(h) else { continue };
        let at = |q: usize| q == hi || g.in_past(q, hi);
        let at_row = |q: &R| g.idx(q.id()).is_some_and(at);
        let acc: Vec<usize> = completing(&px_rows, law, by, &obj, &at_row, &in_past, &sgx, &lvx)
            .iter()
            .filter_map(|q| g.idx(q.id()))
            .collect();
        // read once per (head, acceptances, object, remover) for every build that shares the cache: the build of a
        // head's past holds lone removals of its own, each read here in turn, and unkept that is a doubling per row
        let mut acc_ids: Vec<R::Id> = acc
            .iter()
            .copied()
            .chain(
                px.iter()
                    .copied()
                    .filter(|&q| g.row(q).seat_kind() != SeatKind::Accept && beside_heads(g.row(q), &obj)),
            )
            .map(|a| g.row(a).id().clone())
            .collect();
        acc_ids.sort();
        // the standing read is the removing standing of the object's kind (a member's seat in a family, a duty in a
        // community), so the memo keeps the scope read: two readings of one head and one remover never share an entry
        let key = (h.clone(), acc_ids, obj.clone(), m.clone(), String::from(scope));
        let known = cache.standing.borrow().get(&key).cloned();
        let (st, d, ag) = match known {
            Some(v) => v,
            None => {
                // and the withdrawals of x's past, as members_at reads them
                let sub: Vec<&R> = c
                    .cs()
                    .iter()
                    .copied()
                    .filter(|&q| {
                        at(q) || acc.contains(&q) || (g.in_past(q, x) && g.row(q).seat_kind() == SeatKind::Withdraw)
                    })
                    .map(|q| g.row(q))
                    .collect();
                let sc = Concluded::with(g.sub(sub), None);
                let sc = signed_beside(sc, &px_rows, &in_past, law, spec, &obj, &at_row, &sgx);
                let q = Seats::build(&sc, law, spec, None, None, Some(cache));
                let st: BTreeSet<SeatOf<R>> = q
                    .recs
                    .iter()
                    .filter(|r| r.k == *m && r.obj == obj && q.has(r, scope))
                    .map(|r| (r.offer.clone(), r.scope.clone()))
                    .collect();
                // the receipts that keep it: a duty holder's, or in a family a member's
                let v = (
                    st,
                    q.holders(if scope == "member" { "member" } else { "duty" }, &obj, None),
                    q.holders(AGENT, &obj, None),
                );
                cache.standing.borrow_mut().insert(key, v.clone());
                v
            }
        };
        standing.extend(st);
        duty = Some(match duty {
            None => d,
            Some(before) => before.intersection(&d).cloned().collect(),
        });
        agents = Some(match agents {
            None => ag,
            Some(before) => before.intersection(&ag).cloned().collect(),
        });
    }
    let agents = agents.unwrap_or_default();
    let mut duty = duty.unwrap_or_default();
    // never the remover's own receipt, and never an agent's: an agent's receipt is no receipt (CC 2.4.1.1;
    // keeping another's act in force is a voice, which an agent does not have), for every lone removal
    if nobody {
        standing.clear();
    } else {
        duty.remove(m);
    }
    duty.retain(|k| !agents.contains(k));
    // the receipts of x that may keep it: a duty holder's other than the remover's, void where a counted
    // unseat of a seat that key holds over the room does not have the receipt in its past (conferral's
    // key_cut); and the room's own, a counted ack met over the persons at its heads (CIRISConstitution#218)
    let acks: Vec<(usize, bool)> = c
        .cs()
        .iter()
        .copied()
        .filter_map(|q| {
            let qr = g.row(q);
            if qr.seat_kind() != SeatKind::Ack || qr.of() != Some(xr.id()) {
                return None;
            }
            if qr.conf() == Some(Conf::Group) {
                return count_receipt(c, q, x, law, spec, cache).then_some((q, true));
            }
            // a duty holder's receipt is its person's, from any live device; a key the room has seated as a machine receipts as itself ([`act_signs_held`])
            let qs = sgs(qr);
            if !qs.iter().any(|k| duty.contains(k)) {
                return None;
            }
            // a single key's receipt by the end rule, through the key view
            if spec.key_view().is_some_and(|kv| !kv.counts(qr.id(), qr.signer())) {
                return None;
            }
            let cut = unseats.iter().any(|(u, uo)| {
                qs.iter().any(|k| {
                    g.row(*u).to().contains(k)
                        && uo.as_ref() == Some(&obj)
                        && !not_ends.contains(u)
                        && !g.in_past(q, *u)
                        && holds_roster(c, law, *u, k, &obj)
                })
            });
            (!cut).then_some((q, false))
        })
        .collect();
    // an end stating `lifts` lifts every receipt but the count's own, in CC 2.4.1.1's cases: (i) a counted end;
    // (iii) a conferrer ending its own offer (its withdrawal of an offer seating another), counted or not: the
    // lone person duty holder's own offer of `moderate` in a room whose record seats no duty holder, ended by its
    // withdrawal. (ii) The holder's own end never lifts (`lifts_on_own_end`, refused at the door; handed one, no
    // lift is read), and a moderator's lone removal lifts nothing.
    let lifts = |e: usize| {
        let er = g.row(e);
        if !er.lifts() {
            return false;
        }
        match er.seat_kind() {
            SeatKind::Unseat => er.conf() == Some(Conf::Group) && !lone.contains(&e),
            SeatKind::Withdraw => er
                .target()
                .and_then(|t| by.get(t))
                .is_some_and(|t| t.seat_kind() == SeatKind::Offer && !t.to().contains(er.signer())),
            _ => false,
        }
    };
    let kept = |e: Option<usize>| {
        acks.iter().any(|&(q, counted)| e.is_none_or(|e| !g.in_past(e, q)) && (counted || e.is_none_or(|e| !lifts(e))))
    };
    // the ends of the standing held
    let ids: BTreeSet<&R::Id> = standing.iter().map(|(o, _)| o).collect();
    let after = |e: usize| ids.iter().any(|o| g.idx(o).is_some_and(|oi| g.in_past(oi, e)));
    let roster = |s: Option<&R::Word>| {
        s.is_some_and(|x| x.as_ref() == "member" || law.roster_seats.iter().any(|r| r == x.as_ref()))
    };
    // each end held, with the standing seats it ends
    let of = |pick: &dyn Fn(&SeatOf<R>) -> bool| -> BTreeSet<SeatOf<R>> {
        standing.iter().filter(|s| pick(s)).cloned().collect()
    };
    let before = |o: &R::Id, e: usize| g.idx(o).is_some_and(|oi| g.in_past(oi, e));
    let mut found: Vec<(usize, BTreeSet<SeatOf<R>>)> = Vec::new();
    for &w in c.cs() {
        let wr = g.row(w);
        if wr.seat_kind() != SeatKind::Withdraw {
            continue;
        }
        let Some(t) = wr.target().and_then(|t| by.get(t)) else { continue };
        let offer_end = t.seat_kind() == SeatKind::Offer
            && ids.contains(t.id())
            && wr.scope().is_none_or(|ws| standing.contains(&(t.id().clone(), ws.clone())))
            && (sgs(wr).contains(m)
                || (!sgs(wr).iter().any(|x| t.to().contains(x))
                    && t.conf() != Some(Conf::Group)
                    && !duty_seat(law, by, *t)));
        let accept_end = t.seat_kind() == SeatKind::Accept
            && (t.signer() == m || sgs(t).contains(m))
            && sgs(wr).contains(m)
            && t.of().is_some_and(|o| ids.contains(o));
        let held = |a: &R| c.concluded_id(a.id()) && g.id_in_past(a.id(), w);
        let stay = sgs(wr).contains(m) && stay_end_as(law, by, wr, m, &held, &sgs).as_ref() == Some(&obj) && after(w);
        if offer_end {
            found.push((w, of(&|s| s.0 == *t.id() && wr.scope().is_none_or(|ws| *ws == s.1))));
        } else if accept_end {
            found.push((w, of(&|s| Some(&s.0) == t.of())));
        } else if stay {
            found.push((w, of(&|s| before(&s.0, w))));
        }
    }
    for (u, uo) in unseats {
        let ur = g.row(*u);
        if *u == x || !ur.to().contains(m) || uo.as_ref() != Some(&obj) || !after(*u) || not_ends.contains(u) {
            continue; // (a lone removal out of force ends no standing: no cascade)
        }
        if roster(ur.scope()) && holds_roster(c, law, *u, m, &obj) {
            found.push((*u, of(&|s| before(&s.0, *u))));
        } else if standing.iter().any(|(_, sc)| ur.scope() == Some(sc)) {
            found.push((*u, of(&|s| before(&s.0, *u) && ur.scope() == Some(&s.1))));
        }
    }
    // an end in the past of the head x names did not end the standing live there (a seat taken up again); nor did
    // one that the remover's own acceptance, in x's past, of a standing offer has in its past
    let again = |e: usize, sc: &BTreeSet<SeatOf<R>>| {
        px.iter().any(|&a| {
            let ar = g.row(a);
            ar.seat_kind() == SeatKind::Accept
                && ar.signer() == m
                && g.in_past(e, a)
                && sc.iter().any(|(o, _)| ar.of() == Some(o))
        })
    };
    found.retain(|(e, sc)| {
        !xr.head().iter().all(|h| g.idx(h).is_some_and(|hi| hi == *e || g.in_past(*e, hi))) && !again(*e, sc)
    });
    // E7: a seat that gave the remover `moderate` at x's head is live and has no end held. Nothing else puts the
    // removal back in force: not the same offer accepted again, not a new conferral (CC 2.4.1.1)
    let ended: BTreeSet<&SeatOf<R>> = found.iter().flat_map(|(_, sc)| sc.iter()).collect();
    let live: BTreeSet<(&R::Id, &R::Word)> =
        now.recs.iter().filter(|r| r.k == *m && r.obj == obj).map(|r| (&r.offer, &r.scope)).collect();
    if now.stands(m, scope, &obj, None) && standing.iter().any(|s| live.contains(&(&s.0, &s.1)) && !ended.contains(s)) {
        return true;
    }
    let ends: Vec<usize> = found.iter().map(|(e, _)| *e).collect();
    if ends.is_empty() {
        return kept(None);
    }
    // h_e: the heads a counted end names; for a withdrawal, the newest counted acts on the room in its past
    // (None where a head the end names is not held: that makes nothing later)
    let head_of = |e: usize| -> Option<Vec<usize>> {
        let er = g.row(e);
        if er.seat_kind() == SeatKind::Unseat {
            return er.head().iter().map(|h| g.idx(h)).collect();
        }
        let acts: Vec<usize> = c
            .cs()
            .iter()
            .copied()
            .filter(|&q| {
                let qr = g.row(q);
                g.in_past(q, e)
                    && matches!(qr.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
                    && qr.obj().as_ref() == Some(&obj)
                    && (qr.conf() == Some(Conf::Group) || founding(qr))
            })
            .collect();
        Some(g.frontier(&acts))
    };
    let hx: Vec<usize> = xr.head().iter().filter_map(|h| g.idx(h)).collect();
    let later = |he: Option<Vec<usize>>| {
        he.is_some_and(|he| !he.is_empty() && hx.iter().any(|&h| he.iter().all(|&e| g.in_past(e, h))))
    };
    ends.iter().all(|&e| !g.in_past(e, x) && !later(head_of(e)) && kept(Some(e)))
}

/// The standings a conferral that names none stands on (CC 2.4.1.1 "Another standing": "An act that another live
/// standing of its signer authorises at its head stands on that standing. So one grantor's end does not reach what
/// another still consents to"; CONFERRAL_END.md E7: nothing binds an act to one standing; ruled for Q21): any live
/// seat `held` of the row's signer (never the row's own) for which [`may_confer`] holds. The seat stands while at
/// least one does (the walk is read afresh over the live seats); it is placed at the least depth of them, and of
/// those the least root, a placement no id picks. It stands on EVERY root of every standing that authorises it
/// ([`Live::roots`]), so a root-qualified query sees each.
fn authored_under<R: SeatRow, S: CutSpec<R>, V: Ord + Clone>(
    law: &SeatLaw,
    spec: &S,
    by: &BTreeMap<&R::Id, &R>,
    held: &BTreeMap<(&R::Id, &R::Key), (usize, V, BTreeSet<V>)>,
    o: &R,
) -> Option<(usize, V, BTreeSet<V>)> {
    let hits: Vec<&(usize, V, BTreeSet<V>)> = held
        .iter()
        .filter(|(&(u, k), _)| k == o.signer() && u != o.id())
        .filter(|(&(u, _), _)| by.get(u).is_some_and(|up| may_confer(law, spec, by, up, o)))
        .map(|(_, v)| v)
        .collect();
    let best = hits.iter().min_by(|a, b| (a.0, &a.1).cmp(&(b.0, &b.1)))?;
    let roots: BTreeSet<V> = hits.iter().flat_map(|h| h.2.iter().cloned()).collect();
    Some((best.0, best.1.clone(), roots))
}

fn may_confer<R: SeatRow, S: CutSpec<R>>(law: &SeatLaw, spec: &S, by: &BTreeMap<&R::Id, &R>, up: &R, o: &R) -> bool {
    let (Some(us), Some(os)) = (up.scope(), o.scope()) else { return false };
    // a chain from a root grant (its top seat a `Conf::Root` seat naming the grant) passes on only where the charter
    // in force at this node carries sub_delegation for the grant's duty; with no root read the gate is closed, and the
    // row's own `sub` mark is not read for it
    let mut top = up;
    let mut hops = 0;
    while top.conf() == Some(Conf::Seat) && hops <= by.len() {
        let Some(t) = top.under().and_then(|u| by.get(u)) else { break };
        top = *t;
        hops += 1;
    }
    if top.conf() == Some(Conf::Root) {
        let Some(gid) = top.bundle() else { return false };
        let open = spec.trust_root().and_then(|v| v.sub_delegation(gid)) == Some(true);
        return open && covers(us.as_ref(), os.as_ref()) && o.obj() == up.obj();
    }
    if up.sub() && covers(us.as_ref(), os.as_ref()) && o.obj() == up.obj() {
        return true; // the grant carried sub-delegation: the same or narrower
    }
    let Some((scopes, over)) = law.confers.get(us.as_ref()) else { return false };
    let want = match over {
        Over::Same => up.obj(),
        Over::Holder => Some(Obj::Key(o.signer().clone())),
    };
    scopes.iter().any(|s| covers(s, os.as_ref())) && o.obj() == want
}

/// The heads a count is read over: the newest of the heads named (one in another named head's past is
/// dropped). Several concurrent newest heads (tips) stay, and are intersected.
fn counted_heads<'r, 'h, R: SeatRow + 'r>(
    _law: &SeatLaw,
    heads: &'h [R::Id],
    _row: &dyn Fn(&R::Id) -> Option<&'r R>,
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
) -> alloc::borrow::Cow<'h, [R::Id]> {
    let behind_another = |a: &R::Id| heads.iter().any(|b| a != b && past(a, b));
    if !heads.iter().any(behind_another) {
        return alloc::borrow::Cow::Borrowed(heads); // the usual case: nothing is copied
    }
    alloc::borrow::Cow::Owned(heads.iter().filter(|a| !behind_another(a)).cloned().collect())
}

/// An election's seating: an offer conferred by a count ([`Conf::Group`]) whose policy reads as
/// [`Policy::Ranked`]. A roster change: it names the newest counted changes over the room as its heads (H4) and
/// sits on the reader's line by them. Its count is its election's (roster-kinds' election2: the electorate its
/// id and vacancy fix), never read at its heads; it is a counted change every later counted row must name.
pub fn is_election<R: SeatRow>(law: &SeatLaw, r: &R) -> bool {
    r.seat_kind() == SeatKind::Offer
        && r.conf() == Some(Conf::Group)
        && law.policy_of(r.policy().map(|x| x.as_ref())) == Some(Policy::Ranked)
}

/// The object a row is over: its object, its room, or the object of the row its `of` or `target` names (an
/// acceptance, a cosignature, a withdrawal, a window's answer). `None` where none is read.
pub(crate) fn object_of<'r, R: SeatRow + 'r>(r: &'r R, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<ObjOf<R>> {
    let mut r = r;
    for _ in 0..8 {
        if let Some(o) = r.obj().or_else(|| r.room()) {
            return Some(o);
        }
        let next = if r.seat_kind() == SeatKind::Withdraw { r.target() } else { r.of() };
        r = next.filter(|t| *t != r.id()).and_then(get)?;
    }
    None
}

/// The rows as a concluded set of their own (each taken as concluded), over the ancestry of the graph they come from: `order` is its
/// extra ancestry ([`Graph::order`], [`Past::order`], [`CutSpec::order`]), so a rebuild keeps an order only an answer of a store states.
/// Nothing is added that runs through a row left out.
pub(crate) fn concluded_in<'a, R: Row>(
    order: &[(R::Id, R::Id)],
    rows: impl IntoIterator<Item = &'a R>,
) -> Concluded<'a, R> {
    Concluded::with(Graph::with_order(rows, order.iter().map(|(b, a)| (b, a))), None)
}

/// The key's own end in a row's past, for its person (ruled on CIRISConstitution#224): the key's own revocation
/// (CC 2.4.1.1: "only the key's own revocation ends its liveness"), an unseat of its `registered` seat by the key
/// itself, is among `p` (the row's concluded past). The key record's stated end is read against the key's own
/// instant on the key's own rows ([`crate::key_end`], the half-open end), never here: no foreign clock is read.
pub fn key_record_ended<R: SeatRow>(p: &Past<'_, '_, R>, k: &R::Key) -> bool {
    revoked_itself(p.rows(), k)
}

// The seat lane's own revocation over a past, for the count readings ([`Persons`], [`rosters_by_key`]) that read the
// seat lane's rows alone, with the key lane through their key view. The owner and holder readings do NOT read this:
// they read [`crate::key_end::revoked_at`] (instant-aware, both lanes).
fn revoked_itself<'r, R: SeatRow + 'r>(rows: impl IntoIterator<Item = &'r R>, k: &R::Key) -> bool {
    rows.into_iter().any(|q| {
        q.seat_kind() == SeatKind::Unseat
            && q.scope().is_some_and(|s| s.as_ref() == "registered")
            && q.obj() == Some(Obj::Key(k.clone()))
            && q.to().contains(k)
            && q.signer() == k
    })
}

/// The rows end `e` holds good (its `trusted_through`): its own, and for a lone-path landing the PROPOSAL's. The one place
/// that says whose.
fn holds_good<'c, R: SeatRow>(c: &'c Concluded<'_, R>, e: usize) -> &'c [R::Id] {
    let end = c.g.row(e);
    match end.landing().and_then(|(op, _)| c.g.idx(op)) {
        Some(p) => c.g.row(p).trusted_through(),
        None => end.trusted_through(),
    }
}

/// The counted changes of a device list (or a voice's list of room keys) whose count no longer holds once the one-day
/// changes in their past that were undone are taken out (CC 3.3.6.4: "counted over the roster as that head reads, with the
/// landing or without it", read at the reader): counted again over their own past and answers without those landings, an
/// undone landing named as a head standing for the heads its proposal names. A removed device that comes back by its
/// objection is in the count again, so what the other added alone in between does not stand. The reference is
/// `seat.fallen_counts`.
#[allow(clippy::nonminimal_bool)]
fn fallen_counts<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    stale: &BTreeSet<usize>,
    cs: &[usize],
    cache: Option<&MembersAt<R>>,
) -> Vec<usize> {
    let g = &c.g;
    let landings: Vec<(usize, usize)> = cs
        .iter()
        .filter_map(|&l| {
            let (op, says) = g.row(l).landing()?;
            let p = g.idx(op)?;
            (says.as_ref() == "landed" && roster_change_opener(c, law, p)).then_some((l, p))
        })
        .collect();
    if landings.is_empty() {
        return Vec::new();
    }
    let standing: BTreeSet<usize> = landed_windows(c, law, spec, stale, &|_| true).iter().map(|w| w.opener).collect();
    let dead: BTreeMap<usize, usize> = landings
        .into_iter()
        .filter(|&(_, p)| {
            !standing.contains(&p)
                && !(self_roster_change(g.row(p)) && quorum_over(g, cs, law, spec, p, cache) == Quorum::Landed)
        })
        .collect();
    falls_without(c, law, spec, &dead, stale, cs)
}

/// The counted changes of a list (none of `stale`) whose count is not met once the landings `dead` (each with its proposal) are
/// taken out: the one reading of [`fallen_counts`] and [`lost_with`].
fn falls_without<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    dead: &BTreeMap<usize, usize>,
    stale: &BTreeSet<usize>,
    cs: &[usize],
) -> Vec<usize> {
    let g = &c.g;
    if dead.is_empty() {
        return Vec::new();
    }
    let rows: Vec<usize> = cs.iter().copied().filter(|x| !dead.contains_key(x)).collect();
    cs.iter()
        .copied()
        .filter(|&x| {
            let r = g.row(x);
            if !self_roster_change(r) || stale.contains(&x) || !dead.keys().any(|&l| g.in_past(l, x)) {
                return false;
            }
            // an undone landing gives way to the heads its proposal names; a proposal is behind its landing, so this ends
            let mut todo: Vec<&R::Id> = r.head().iter().rev().collect();
            let mut heads: Vec<R::Id> = Vec::new();
            while let Some(h) = todo.pop() {
                match g.idx(h).and_then(|i| dead.get(&i)) {
                    Some(&p) => todo.extend(g.row(p).head().iter().rev()),
                    None if !heads.contains(h) => heads.push(h.clone()),
                    None => {}
                }
            }
            let again = MembersAt::<R>::default();
            *again.recount_heads.borrow_mut() = Some(heads);
            quorum_over(g, &rows, law, spec, x, Some(&again)) != Quorum::Landed
        })
        .collect()
}

/// `base` and every row of `cs` that names one of it as a head, directly or through the heads between. A row that only has one
/// of them in its past is not built on it: what is not in force puts nothing behind it (D7).
fn named_on<R: SeatRow>(
    g: &crate::graph::Graph<'_, R>,
    cs: &[usize],
    base: impl IntoIterator<Item = usize>,
) -> BTreeSet<usize> {
    let mut out: BTreeSet<usize> = base.into_iter().collect();
    let mut grew = !out.is_empty();
    while grew {
        grew = false;
        for &x in cs {
            if !out.contains(&x) && g.row(x).head().iter().filter_map(|h| g.idx(h)).any(|h| out.contains(&h)) {
                out.insert(x);
                grew = true;
            }
        }
    }
    out
}

/// The changes of a list that are not in force once the landing `l` of proposal `p` is undone: those whose count it carried,
/// and those built on them. A removal among them silences nobody's answer to `l` (D8, D11b).
pub(crate) fn lost_with<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    l: usize,
    p: usize,
) -> BTreeSet<usize> {
    if !roster_change_opener(c, law, p) {
        return BTreeSet::new();
    }
    let dead = BTreeMap::from([(l, p)]);
    named_on(&c.g, c.cs(), falls_without(c, law, spec, &dead, &BTreeSet::new(), c.cs()))
}

/// The rows built on a self roster's proposal that did not land by its count (`pend`), which are void with it: every
/// row that names the proposal as a head ([`named_on`]) EXCEPT its own window's rows (the held row, the answers, the landing, a withdrawal
/// of those) and, where the proposal landed through a landing that stands, the rows that have that landing in their past.
/// The proposal itself seats and ends nothing (the caller stales it). A proposal its count refused comes back through no
/// landing: no landing of it stands.
fn open_window_void<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    pend: &[usize],
    stale: &BTreeSet<usize>,
) -> Vec<usize> {
    let g = &c.g;
    let mut wins: BTreeMap<usize, Vec<usize>> = BTreeMap::new();
    for w in landed_windows(c, law, spec, stale, &|_| true) {
        if pend.contains(&w.opener) {
            wins.entry(w.opener).or_default().push(w.at);
        }
    }
    let mut own: BTreeSet<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&x| {
            let r = g.row(x);
            pend.iter().any(|&q| r.of() == Some(g.row(q).id()) || r.landing().is_some_and(|(o, _)| o == g.row(q).id()))
        })
        .collect();
    let withdrawn: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&x| g.row(x).target().and_then(|t| g.idx(t)).is_some_and(|t| own.contains(&t)))
        .collect();
    own.extend(withdrawn);
    let on: Vec<(usize, BTreeSet<usize>)> = pend.iter().map(|&q| (q, named_on(g, c.cs(), [q]))).collect();
    c.cs()
        .iter()
        .copied()
        .filter(|&x| !own.contains(&x))
        .filter(|&x| {
            on.iter().any(|(q, on)| {
                x != *q
                    && on.contains(&x)
                    && !wins.get(q).is_some_and(|ls| ls.iter().any(|&l| l == x || g.in_past(l, x)))
            })
        })
        .collect()
}

/// A self roster's lone-path window that landed and STANDS: the landing row, its proposal, the roster and its scope.
pub(crate) struct LandedWindow<R: SeatRow> {
    /// The landing row (its `names` are the change's head).
    pub at: usize,
    /// The proposal (the opener: it carries the key it evicts or adds, and the `trusted_through` rows it holds good).
    pub opener: usize,
    /// The roster (the opener's object).
    pub obj: ObjOf<R>,
    /// The roster's own scope.
    pub scope: R::Word,
}

/// Whether row `p` opens a change of a self roster's or a voice's roster: it evicts or adds a key over an object of that
/// kind. The one test [`landed_windows`] and [`fallen_counts`] share (a window of another family is neither).
fn roster_change_opener<R: SeatRow>(c: &Concluded<'_, R>, law: &SeatLaw, p: usize) -> bool {
    let g = &c.g;
    let get = |id: &R::Id| g.idx(id).map(|x| g.row(x));
    let o = g.row(p);
    o.obj().is_some_and(|obj| is_self_kind(kind_of(law, &get, &obj))) && (o.evicts().is_some() || o.adds().is_some())
}

/// THE ONE READING of a self roster's lone-path window that landed (CC 3.3.6.4, 4.5.13): each concluded landing outside
/// `stale` that says `landed` of a concluded opener over a roster row, and that STANDS ([`CutSpec::landing_stands`]: the
/// window's outcome under the recount of the rows concurrent with the landing is `landed`, and it is one of the landings
/// that state it; "Recount" and "The outcome"). A proposal that is contested, refused or open changes nothing: the target
/// of an eviction stays seated and the key of an addition is not seated. [`Seats`] reads it for evictions and additions,
/// and [`landed_evictions`] for the ends, with no copy. `cut_counts`: which rows count under the cut.
pub(crate) fn landed_windows<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    stale: &BTreeSet<usize>,
    cut_counts: &dyn Fn(usize) -> bool,
) -> Vec<LandedWindow<R>> {
    // no landing that says `landed` is held: nothing to read
    if !c.cs().iter().any(|&i| c.g.row(i).landing().is_some_and(|(_, says)| says.as_ref() == "landed")) {
        return Vec::new();
    }
    let group = group_void_held(c, law, spec);
    landed_windows_over(c, law, spec, stale, &|i| cut_counts(i) && !group.contains(&i))
}

/// [`landed_windows`] with the rows that count given, the group of removals that would empty a list apart ([`group_void_of`]
/// reads the windows here, so it is not read inside itself).
fn landed_windows_over<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    stale: &BTreeSet<usize>,
    cut_counts: &dyn Fn(usize) -> bool,
) -> Vec<LandedWindow<R>> {
    let g = &c.g;
    let ws: Vec<LandedWindow<R>> = c
        .cs()
        .iter()
        .copied()
        .filter(|i| !stale.contains(i))
        .filter_map(|i| {
            let (op, says) = g.row(i).landing()?;
            if says.as_ref() != "landed" {
                return None;
            }
            let pi = g.idx(op)?;
            if !c.concluded(pi) {
                return None;
            }
            let o = g.row(pi).obj()?;
            let scope = match &o {
                Obj::Row(gid) => g.row(g.idx(gid)?).scope()?.clone(),
                Obj::Key(_) => return None,
            };
            // only a self roster's or a voice's change window (CC 3.3.6.4): the landing of any other family's window
            // (moderation, content) is no roster change and no head
            if !roster_change_opener(c, law, pi) {
                return None;
            }
            landing_stands_known(c, law, spec, i, cut_counts).then_some(LandedWindow {
                at: i,
                opener: pi,
                obj: o,
                scope,
            })
        })
        .collect();
    head_current(c, law, spec, ws)
}

/// The length of the window of family proposal `o`, in the law's instant units ([`SeatLaw::ticks_per_second`]): the policy
/// member `lone_admit_window_secs` of the family's record version in force at the head the proposal names (the founding
/// record, or the newest change of the record in that head's past; versions that disagree read as none), never under
/// [`LONE_ADMIT_FLOOR_SECS`]. `rows`: the concluded rows read (indices into `g`). `None`: no window ever elapses, because the
/// length is not known: the adapter reads no such field ([`LoneWindow::Unread`]) in a version the reading depends on, a head
/// is not held, or the length overflows an instant. A fact not given never gives the shorter window. The Python twin is
/// `seat.lone_admit_secs`.
pub(crate) fn lone_window_ticks<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    o: &R,
) -> Option<i64> {
    let obj = o.obj()?;
    let hs: Vec<usize> = o.head().iter().map(|h| g.idx(h)).collect::<Option<Vec<usize>>>()?;
    let anc: Vec<usize> = rows.iter().copied().filter(|&q| hs.iter().any(|&h| q == h || g.in_past(q, h))).collect();
    let pp = Past::new(g, g.idx(o.id())?, &anc);
    let versions = record_versions(&pp, law, spec, &obj);
    let stated: Vec<LoneWindow> = versions.iter().map(|v| v.lone_admit_window()).collect();
    if stated.is_empty() || stated.contains(&LoneWindow::Unread) {
        return None;
    }
    // versions of the record that stand together at the head and differ (a fork of it) give the LONGEST window stated, an
    // unstated one being the floor: a fork never gives a shorter window than either branch
    let secs = stated
        .iter()
        .map(|w| match w {
            LoneWindow::Secs(n) => (*n).max(LONE_ADMIT_FLOOR_SECS),
            _ => LONE_ADMIT_FLOOR_SECS,
        })
        .max()
        .unwrap_or(LONE_ADMIT_FLOOR_SECS);
    i64::try_from(secs).ok()?.checked_mul(ticks_per_second(law))
}

/// Whether landing `landing` of a family's lone admission comes at least `window` after its held row `held`, by the two rows'
/// own stated instants ([`SeatRow::asserted`]); either missing, no window known, or an overflow: not elapsed.
pub(crate) fn lone_elapsed<R: SeatRow>(held: &R, landing: &R, window: Option<i64>) -> bool {
    match (held.asserted(), landing.asserted(), window) {
        (Some(a), Some(b), Some(w)) => b.checked_sub(a).is_some_and(|d| d >= w),
        _ => false,
    }
}

/// A family's lone admissions of a member that LANDED and stand (CC 3.3.4 "A member whose keys are lost", CC 3.3.6.4, CC 4.5.13;
/// the Python twin is `seat.family_lone_landings`): each concluded landing outside `stale` that says `landed` of a concluded
/// membership proposal ([`SeatKind::Proposal`]) and that [`CutSpec::family_lone_stands`] answers for (its window's outcome
/// under the recount is `landed`, it is one of the landings that state it, and no line of the page gives a reason against it:
/// [`crate::window::lone_reason`]). Its person is seated as a member by the landing, which is a roster head and ends no
/// other seat. With no such landing held it is one scan of the concluded rows. The scope is `member`. A spec that does not
/// answer [`CutSpec::family_lone_stands`] gets none.
pub(crate) fn family_lone_landings<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    stale: &BTreeSet<usize>,
    memo: &LoneMemo<R::Id>,
    cut_counts: &dyn Fn(usize) -> bool,
) -> Vec<LandedWindow<R>> {
    let g = &c.g;
    let lone_of = |i: usize| -> Option<usize> {
        let (op, says) = g.row(i).landing()?;
        let pi = g.idx(op)?;
        (says.as_ref() == "landed" && g.row(pi).seat_kind() == SeatKind::Proposal).then_some(pi)
    };
    if !c.cs().iter().any(|&i| lone_of(i).is_some()) {
        return Vec::new();
    }
    c.cs()
        .iter()
        .copied()
        .filter(|i| !stale.contains(i))
        .filter_map(|i| {
            let pi = lone_of(i).filter(|&pi| c.concluded(pi))?;
            let obj = g.row(pi).obj()?;
            spec.family_lone_stands(c, law, i, memo, cut_counts).then(|| LandedWindow {
                at: i,
                opener: pi,
                obj,
                scope: R::word("member"),
            })
        })
        .collect()
}

/// The landed windows whose change is still at the head it names (H1): a landing seats or ends only where the head its
/// proposal names is the newest counted change over the roster in the landing's own past (not counting the proposal's own
/// landings), and no other landing of the same roster at that head is concurrent with it: two changes at one head, neither
/// in the other's past, stand neither until both are signed again.
fn head_current<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    ws: Vec<LandedWindow<R>>,
) -> Vec<LandedWindow<R>> {
    let g = &c.g;
    let by_count = |q: &R| {
        !self_roster_change(q)
            || g.idx(q.id()).is_some_and(|i| quorum_over(g, c.cs(), law, spec, i, None) == Quorum::Landed)
    };
    let newer = |w: &LandedWindow<R>| {
        let o = g.row(w.opener);
        if o.evicts().is_none() && o.adds().is_none() {
            return false;
        }
        let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), w.at)
            .into_iter()
            .filter(|&q| g.row(q).landing().is_none_or(|(op, _)| op != o.id()))
            .collect();
        let past = Past::new(g, w.at, &anc);
        let lone = !(self_roster_change(o) && by_count(o));
        let force = |l: &R| landing_in_force(&past, law, spec, l);
        newer_head_in_past_g(&past, law, &w.obj, o.head(), &BTreeSet::new(), &by_count, &force, lone)
    };
    let ok: Vec<LandedWindow<R>> = ws.into_iter().filter(|w| !newer(w)).collect();
    let forks = |w: &LandedWindow<R>| {
        let o = g.row(w.opener);
        // (only two LONE landings cancel each other: a proposal that landed by its count is no fork of a lone landing)
        ok.iter().filter(|w2| !(self_roster_change(g.row(w2.opener)) && by_count(g.row(w2.opener)))).any(|w2| {
            w2.at != w.at
                && w2.opener != w.opener
                && w2.obj == w.obj
                && g.row(w2.opener).head() == o.head()
                && g.concurrent(w.at, w2.at)
        })
    };
    ok.iter()
        .filter(|w| !forks(w))
        .map(|w| LandedWindow { at: w.at, opener: w.opener, obj: w.obj.clone(), scope: w.scope.clone() })
        .collect()
}

/// A self roster's lone-path eviction that landed and stands: the landing row, its proposal, the target, the roster and
/// its scope.
pub(crate) struct LandedEviction<R: SeatRow> {
    /// The landing row (the end's position: its ancestors, and its `names` as head).
    pub at: usize,
    /// The evicted key (the opener's [`SeatRow::evicts`]).
    pub target: R::Key,
    /// The roster (the opener's object).
    pub obj: ObjOf<R>,
    /// The roster's own scope.
    pub scope: R::Word,
}

/// The self rosters' lone-path evictions that landed ([`landed_windows`] of a proposal that [`SeatRow::evicts`] a key). It
/// ends the target's seat as a counted eviction does, at the landing. Two concurrent landed evictions of each other (each
/// one's target the other's opener, over one roster) are contested (rule 4, CC 2.7.7 rule 5): neither lands. [`Seats`],
/// [`key_evictions`], [`evicted_from`] and [`self_roster_ends`] each read this and no copy.
pub(crate) fn landed_evictions<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    windows: &[LandedWindow<R>],
) -> Vec<LandedEviction<R>> {
    let g = &c.g;
    let void = group_void(c, law, spec, windows);
    // a removal that would leave the list with nobody on it concludes nothing, by any path (the ruling of 2026-12-16)
    let ws: Vec<(usize, &R::Key, ObjOf<R>, R::Word, &R::Key)> = windows
        .iter()
        .filter_map(|w| {
            let p = g.row(w.opener);
            let t = p.evicts()?;
            if void.contains(&w.at) {
                return None;
            }
            let anc = g.ancestors(w.at);
            let base: Vec<usize> = c.cs().iter().copied().filter(|&x| anc.has(x)).collect();
            let past = Past::new(g, w.at, &base);
            (!empties_list(&past, law, spec, &w.obj, w.scope.as_ref(), p.head(), core::slice::from_ref(t), None))
                .then(|| (w.at, t, w.obj.clone(), w.scope.clone(), p.signer()))
        })
        .collect();
    ws.iter()
        .filter(|(i, t, o, _, s)| {
            !ws.iter().any(|(j, t2, o2, _, s2)| j != i && o2 == o && t2 == s && t == s2 && g.concurrent(*i, *j))
        })
        .map(|(i, t, o, sc, _)| LandedEviction { at: *i, target: (*t).clone(), obj: o.clone(), scope: sc.clone() })
        .collect()
}

/// [`landed_evictions`] over the cut of the set `c` itself (no reader's line, nothing stale): for the readings that hold no
/// `Seats`.
fn landed_evictions_of<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Vec<LandedEviction<R>> {
    // no landing that says `landed` is held: nothing to read, and no cut to build
    if !c.cs().iter().any(|&i| c.g.row(i).landing().is_some_and(|(_, says)| says.as_ref() == "landed")) {
        return Vec::new();
    }
    let cut = Cut::new(c, spec);
    landed_evictions(c, law, spec, &landed_windows(c, law, spec, &BTreeSet::new(), &|i| cut.counts(i)))
}

/// Rule 4 for an eviction concurrent with row `at`: an eviction of `k` from self roster `g` (an unseat of its own
/// scope `s` over `g`) that concluded, neither in the row's past nor having the row in its own, counts at its own
/// head and is out of force from that head on: the key is out for a row that has every head the eviction names in
/// its past.
fn evicted_from<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    g: &ObjOf<R>,
    s: &str,
    k: &R::Key,
) -> bool {
    // a landed lone-path eviction counts at its own head, the landing's `names`, as a counted one does
    let head_in_past = |head: &[R::Id]| {
        !head.is_empty() && head.iter().all(|h| c.g.idx(h).is_some_and(|h| h == at || c.g.in_past(h, at)))
    };
    // every founding record of one key is one head: an eviction over either is over it (CC 3.3.6.4)
    let hm = head_map(law, c.cs().iter().map(|&i| c.g.row(i)));
    let g = &alias_obj(&hm, g.clone());
    let landed = landed_evictions_of(c, law, spec).iter().any(|l| {
        l.target == *k
            && alias_obj(&hm, l.obj.clone()) == *g
            && l.scope.as_ref() == s
            && c.g.concurrent(l.at, at)
            && head_in_past(c.g.row(l.at).names())
    });
    landed
        || c.cs().iter().copied().any(|e| {
            let er = c.g.row(e);
            er.seat_kind() == SeatKind::Unseat
            && er.obj().map(|x| alias_obj(&hm, x)).as_ref() == Some(g)
            && er.scope().is_some_and(|x| x.as_ref() == s)
            && er.to().contains(k)
            && c.g.concurrent(e, at)
            && !er.head().is_empty()
            && er.head().iter().all(|h| c.g.idx(h).is_some_and(|h| h == at || c.g.in_past(h, at)))
            // a self roster's eviction concluded as a proposal counts as one only where it has landed at the current
            // reading ([`quorum_standing`]); an unlanded one cuts nothing, concurrent or not
            && (!self_roster_change(er) || quorum_standing(c, law, spec, None, e) == Quorum::Landed)
        })
}

/// THE READER'S OWN ROW, the one definition for every reader's line (`key_end`'s limb (b) and [`takes_up`]): row
/// `a` is reader `own`'s where (i) `own` signed it itself, concluded or not (its cosign rows among them); (ii) never
/// because another signer's row lists `own` as a cosigner, a seat row included (STRICT, review-48 R2s; r101 R2);
/// (iii) each only where `own`'s key stands at it: `ends_ok(a)`, the caller's reading of the key's ONE set of ends
/// (`key_end` passes [`crate::key_end::key_ends`]: both revocation forms, a retired key's none; a caller with a key
/// view passes its counts; one with neither passes [`seat_lane_ends_ok`], the seat lane's revocations alone, which
/// cannot see a rotation). The reference is `checkpoint.own_row`.
pub fn own_row<R: SeatRow>(c: &Concluded<'_, R>, a: usize, own: &R::Key, ends_ok: &dyn Fn(usize) -> bool) -> bool {
    let g = &c.g;
    let r = g.row(a);
    // STRICT (review-48 R2s): only the rows `own` signed itself (its cosign rows among them); never another signer's
    // row listing it as a cosigner, a seat row included (an offer over the signer's own object concludes on its word
    // alone, so a forged cosigner breaks no count)
    let mine = r.signer() == own;
    if !mine {
        return false;
    }
    // the key-end cut over the key's one set of ends, as the caller reads them (RK2: the body adds no registered scan
    // of its own, which would count a retired key's self-unseat)
    ends_ok(a)
}

/// The key-end cut with no key lane: row `a` is in the PAST of each of `own`'s [`registered_ends`] (a row concurrent
/// with one, or after it, is none). For a caller that holds no key view; it cannot see a rotation, so a retired key's
/// self-unseat is read as an end here (a reader with no key lane holds no K1 either). `checkpoint.seat_lane_ends_ok`.
pub fn seat_lane_ends_ok<'c, R: SeatRow>(c: &'c Concluded<'_, R>, own: &R::Key) -> impl Fn(usize) -> bool + 'c {
    let rs = registered_ends(c, own, &|_| true);
    move |a| rs.iter().all(|&x| c.g.in_past(a, x))
}

/// Row `q` is key `k`'s revocation in the seat lane: an unseat of `k`'s `registered` seat over `k`, by `k` itself.
/// `checkpoint.registered_self_unseat`.
pub fn registered_self_unseat<R: SeatRow>(q: &R, k: &R::Key) -> bool {
    // its LONE act (CC 2.4.1.1): an unseat of the key's registered seat counted by a group is no revocation of the
    // key, concluded or not; the one definition (registered_ends, the TR2 rotation rule, closing_voids)
    q.seat_kind() == SeatKind::Unseat
        && q.scope().is_some_and(|s| s.as_ref() == "registered")
        && q.obj() == Some(Obj::Key(k.clone()))
        && q.to().contains(k)
        && q.signer() == k
        && q.conf() != Some(Conf::Group)
}

/// Key `k`'s seat-lane revocations: each CONCLUDED [`registered_self_unseat`] of `k` (one that concluded nothing ends
/// nothing, r106 U2), each where `keep` takes it ([`crate::key_end::key_ends`] passes
/// [`crate::key_end::revocation_stands`]: ordered against `k`'s rotations, r110 RK2, r114). The half of
/// [`crate::key_end::key_ends`] the seat lane reads. `checkpoint.registered_ends`.
pub fn registered_ends<R: SeatRow>(c: &Concluded<'_, R>, k: &R::Key, keep: &dyn Fn(usize) -> bool) -> Vec<usize> {
    c.cs().iter().copied().filter(|&e| registered_self_unseat(c.g.row(e), k) && keep(e)).collect()
}

/// THE READER'S LINE taking up an identity's foundings `fs` (the ruling on one self roster per identity), MONOTONE,
/// in the line's order: the reader's own rows (every row it signed or cosigned, concluded for everyone or not, each
/// counting only where its key stands: its own revocation, an unseat of its `registered` seat, not in that row's past,
/// the K1 rule) that reach a founding of `fs` (are it, or have it in their past); of those, the EARLIEST (none of the
/// others in its past) fix what the line took up, the foundings they reach. A later row reaching another founding
/// takes up nothing (acknowledging never un-voids). One founding is the reader's roster; two or none is a wait. The
/// reference is `checkpoint.takes_up`; key_end's reader line is the same rule.
pub fn takes_up<R: SeatRow>(
    c: &Concluded<'_, R>,
    own: &R::Key,
    fs: &[usize],
    ends_ok: &dyn Fn(usize) -> bool,
) -> BTreeSet<usize> {
    let g = &c.g;
    let n = g.rows().len();
    let reach = |a: usize| -> BTreeSet<usize> { fs.iter().copied().filter(|&f| a == f || g.in_past(f, a)).collect() };
    // the reader's own rows ([`own_row`], the one definition), each only where its key stands (`ends_ok`: the key
    // lane's reading, K1 on the person lane too: a thief's row with the reader's stolen key seeds no line)
    let taking: Vec<usize> = (0..n).filter(|&a| own_row(c, a, own, ends_ok) && !reach(a).is_empty()).collect();
    taking.iter().copied().filter(|&a| !taking.iter().any(|&b| b != a && g.in_past(b, a))).flat_map(reach).collect()
}

/// THE ONE AGENT RECOGNITION, as keys: the keys of `seated` (live seats as (key, scope) pairs) that hold an
/// [`AGENT`] seat over any room, and the keys `rows` register as agents (`registered_agents`: an agent
/// registration, or an agent voice's room key), whatever scope a key was admitted under. Every agent reading in this
/// module reads it ([`Seats`]' duty walk, a deferral's seat, the person map's rosters), and a caller that needs to know
/// whether a key is an agent's (`withdraws::WithdrawRow::agent`, which the CALLER fills) fills it from this or from
/// [`agent_keys`], never from a second test of its own.
pub fn agent_keys_of<'r, 's, R: SeatRow + 'r>(
    law: &SeatLaw,
    rows: impl IntoIterator<Item = &'r R>,
    seated: impl IntoIterator<Item = (&'s R::Key, &'s str)>,
) -> BTreeSet<R::Key>
where
    R::Key: 's,
{
    let mut out = registered_agents(law, rows);
    out.extend(seated.into_iter().filter(|(_, sc)| *sc == AGENT).map(|(k, _)| k.clone()));
    out
}

/// [`agent_keys_of`] over the concluded set `c`: the keys that hold an [`AGENT`] seat over any room, and the keys that have an `agent`
/// word among the concluded rows ([`word_of`]). What a host fills `withdraws::WithdrawRow::agent` from. A SEAT's kind is asked of the seat
/// ([`Seats::kinds_of`], `KEY_KIND.md` 4), never of this.
pub fn agent_keys<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Key> {
    let seats = Seats::new(c, law, spec, None);
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    agent_keys_of(law, rows, seats.recs().iter().map(|r| (&r.k, r.scope.as_ref())))
}

/// The keys that hold an agent's PLACE over `room` (over any object where `None`) in the seats over `c`: an [`AGENT`] seat, or a seat
/// that a row with the key's `agent` word in its past gave (`KEY_KIND.md` 5a). A key is asked in the room that is read: it can be a
/// person's in another. The reference is `seat.agent_places`.
pub(crate) fn agent_places<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    room: Option<&ObjOf<R>>,
) -> BTreeSet<R::Key> {
    let seats = Seats::new(c, law, spec, None);
    seats
        .recs()
        .iter()
        .filter(|r| room.is_none_or(|o| &r.obj == o) && (r.scope.as_ref() == AGENT || r.kinds.1))
        .map(|r| r.k.clone())
        .collect()
}

/// The keys that have an `agent` word among `rows` ([`word_of`]): what a caller reads that hands in a placing row with its past. The
/// reference is `seat.registered_agents`.
pub(crate) fn registered_agents<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    rows: impl IntoIterator<Item = &'r R>,
) -> BTreeSet<R::Key> {
    rows.into_iter().filter_map(|q| word_of(law, q)).filter(|w| w.2).map(|w| w.0).collect()
}

/// Row `q` as a key's OWN WORD that it is a machine's (`KEY_KIND.md` 2): `(key, says node, says agent)`, or `None` for any other row.
/// A key record of the key (an offer of scope `registered` over the key, signed by it) that states `node` or `agent`; the first record
/// of a list (a person's own, a voice's) that states one, which is the record of its first key; an owner-binding over the key that the
/// key signed whose [`SeatRow::target_kind`] is a machine's, live or ended. Only a row the key itself signed is its word: a row another
/// key signs over it is none. The reference is `seat.word_of`.
pub fn word_of<R: SeatRow>(law: &SeatLaw, q: &R) -> Option<(R::Key, bool, bool)> {
    if q.seat_kind() != SeatKind::Offer {
        return None;
    }
    if founding(q) {
        // the first record of a list: the record of its first key
        let k = q.signer();
        let (n, a) = (q.node_registration(), q.agent_registration());
        return ((n || a) && q.to().contains(k) && self_founding(law, q)).then(|| (k.clone(), n, a));
    }
    let Some(Obj::Key(k)) = q.obj() else { return None };
    if q.signer() != &k {
        return None;
    }
    if q.scope().is_some_and(|s| s.as_ref() == "registered") {
        let (n, a) = (q.node_registration(), q.agent_registration());
        return (n || a).then_some((k, n, a));
    }
    if q.scope().is_some_and(|s| s.as_ref() == "owner") {
        return match q.target_kind() {
            Some(MachineKind::Node) => Some((k, true, false)),
            Some(MachineKind::Agent) => Some((k, false, true)),
            _ => None,
        };
    }
    None
}

/// The kinds each key's own words give it among some rows: `(node, agent)` by key.
type Records<R> = BTreeMap<<R as Row>::Key, (bool, bool)>;

/// The key whose FIRST RECORD row `q` is, whatever it says of it: a key record of its own (an offer of scope `registered` over the key, signed by it), or the
/// first record of a list of its own. `None` for any other row. The reference is `seat.first_record_key`.
fn first_record_of<R: SeatRow>(law: &SeatLaw, q: &R) -> Option<R::Key> {
    if q.seat_kind() != SeatKind::Offer {
        return None;
    }
    if founding(q) {
        return (q.to().contains(q.signer()) && self_founding(law, q)).then(|| q.signer().clone());
    }
    match q.obj() {
        Some(Obj::Key(k)) if q.signer() == &k && q.scope().is_some_and(|s| s.as_ref() == "registered") => Some(k),
        _ => None,
    }
}

/// **THE ONE READING of what key `k` is in the place that row `r` gives it** (`KEY_KIND.md` 1; `KEY_IN_ROOM.md` 2c): the kinds it is a machine's by there,
/// `(node, agent)`; `(false, false)` for a person's place; `None` where nothing says it. `own` is `r` with the rows of its own past.
///
/// In a ROOM a seat is a name's (CIRISConstitution#335): the first records of the key that `own` holds decide, all of them together, a machine's place only
/// where every one says so. A later record or a binding gives no seat its kind. Where `own` holds none (a silent row) the first records the reader holds
/// decide, as the host states them ([`SeatRow::held_kinds`]); without that fact the key's other words in `own` are read, and else nothing says it. But a person's list
/// decides before a record that is only held, where `own` has it name the key in a person's place (`listed_as_person`): what the key signs beside the row, or after
/// its person has taken it off the list, makes no machine's seat of theirs. On a list
/// of keys, and in any other place: a word of the key ([`word_of`]) that is `r` or is in its past. The reference is `seat.place_reading`.
pub fn place_reading<R: SeatRow>(law: &SeatLaw, own: &[&R], r: &R, k: &R::Key) -> Option<(bool, bool)> {
    let or = |a: (bool, bool), b: (bool, bool)| (a.0 || b.0, a.1 || b.1);
    let word = |q: &R| word_of(law, q).filter(|w| &w.0 == k).map(|w| (w.1, w.2));
    let said = own.iter().filter_map(|q| word(q)).fold((false, false), or);
    let get = |i: &R::Id| own.iter().copied().find(|q| q.id() == i);
    let kind = r.obj().and_then(|o| kind_of(law, &get, &o));
    if kind.is_none() || is_self_kind(kind) {
        return Some(said);
    }
    let firsts: Vec<Option<(bool, bool)>> =
        own.iter().filter(|q| first_record_of(law, **q).as_ref() == Some(k)).map(|q| word(q)).collect();
    if !firsts.is_empty() {
        let all = firsts.iter().all(Option::is_some);
        return Some(if all { firsts.into_iter().flatten().fold((false, false), or) } else { (false, false) });
    }
    let held = r.held_kinds(k);
    if held.is_some_and(|(n, a)| n || a) && listed_as_person(law, own, r, k) {
        return Some((false, false));
    }
    held.or((said != (false, false)).then_some(said))
}

/// A person's list names key `k` in a PERSON's place in the past of row `r` (`own`: that past, and `r`): an addition the key signed, to a list that another key began,
/// with no machine's word of the key in the addition's own past, and no end of that place there that does not come before the addition. The reference is
/// `seat.listed_as_person`.
fn listed_as_person<R: SeatRow>(law: &SeatLaw, own: &[&R], r: &R, k: &R::Key) -> bool {
    let get = |i: &R::Id| own.iter().copied().find(|q| q.id() == i);
    let list = |a: &R| match a.obj() {
        Some(Obj::Row(g)) if g != *a.id() => get(&g).filter(|g| self_founding(law, *g) && g.signer() != k),
        _ => None,
    };
    let adds = |a: &R| {
        let names = a.to().contains(k) && a.seat_kind() == SeatKind::Offer || a.adds().is_some_and(|x| x.contains(k));
        names && signed_by(a, k)
    };
    let added: Vec<(&R, &R)> =
        own.iter().copied().filter(|a| a.id() != r.id() && adds(a)).filter_map(|a| Some((a, list(a)?))).collect();
    if added.is_empty() {
        return false;
    }
    let g = Graph::new(own.iter().copied());
    let past = |a: &R, b: &R| match (g.idx(a.id()), g.idx(b.id())) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    added.into_iter().any(|(a, f)| {
        let before: Vec<&R> = own.iter().copied().filter(|q| q.id() == a.id() || past(q, a)).collect();
        let over = |e: &R| {
            let op = e.landing().and_then(|(op, _)| get(op)).unwrap_or(e);
            e.key_revocation().is_some() || op.obj() == Some(Obj::Row(f.id().clone()))
        };
        place_reading(law, &before, a, k).unwrap_or_default() == (false, false)
            && !own.iter().any(|e| ends_of_key(&get, *e, k) && over(e) && !past(e, a))
    })
}

/// [`place_reading`] for every key a room's record lists, signs it or names for a duty: what each is there.
fn placed_records<R: SeatRow>(law: &SeatLaw, own: &[&R], r: &R) -> Records<R> {
    let mut keys = signers(r);
    keys.extend(r.to().iter().cloned());
    keys.extend(r.duty_holders().iter().flat_map(|(_, ks)| ks.iter().cloned()));
    keys.into_iter().map(|k| (k.clone(), place_reading(law, own, r, &k).unwrap_or_default())).collect()
}

/// Key `k` is no person among the rows `recs` was read from: one of its own words there says `node` or `agent`.
fn not_a_person<R: SeatRow>(recs: &Records<R>, k: &R::Key) -> bool {
    recs.get(k).is_some_and(|&(n, a)| n || a)
}

/// THE ONE READING of a key's kind (`KEY_KIND.md` 1): the kinds key `k` is a machine's by IN THE PLACE that row `row` gives it,
/// `(node, agent)`: a word of `k` ([`word_of`]) that is `row` itself or is in its past, among the concluded rows of `c`. A word that is
/// held and is neither changes nothing in that place, whenever it is held or named later; no end of a key is read. A host fills a
/// caller's fact of a key's kind (a trust-root grant's `identity`, a manifest's) from this, at the row that grants. `(false, false)`
/// for a row that is not held. The reference is `seat.kinds_at`.
pub fn kinds_at<R: SeatRow>(c: &Concluded<'_, R>, law: &SeatLaw, row: &R::Id, k: &R::Key) -> (bool, bool) {
    let g = &c.g;
    let Some(at) = g.idx(row) else { return (false, false) };
    let own: Vec<&R> = c.cs().iter().copied().filter(|&q| q == at || g.in_past(q, at)).map(|q| g.row(q)).collect();
    place_reading(law, &own, g.row(at), k).unwrap_or_default()
}

/// [`kinds_at`] where only rows are at hand: the kinds key `k` is a machine's by in the place row `row` gives it, the past read among
/// `rows` (the row with its past, each row once). For a host that states the scope of a seating row ITSELF, because the signed bytes
/// state none: it states `agent` for the key a row seats exactly where this answers `agent` at that row, and never from a record of
/// the key that is merely held (`KEY_KIND.md` 4, 5a). `(false, false)` where `row` is not among `rows`. The reference is
/// `seat.kinds_at_in`.
pub fn kinds_at_in<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    rows: impl IntoIterator<Item = &'r R>,
    row: &R::Id,
    k: &R::Key,
) -> (bool, bool) {
    let mut seen: BTreeSet<&R::Id> = BTreeSet::new();
    let uniq: Vec<&R> = rows.into_iter().filter(|q| seen.insert(q.id())).collect();
    let g = Graph::new(uniq.iter().copied());
    let Some(at) = g.idx(row) else { return (false, false) };
    let own: Vec<&R> =
        uniq.iter().copied().filter(|q| g.idx(q.id()).is_some_and(|i| i == at || g.in_past(i, at))).collect();
    place_reading(law, &own, g.row(at), k).unwrap_or_default()
}

/// `r` is a founding record no person's signature stands behind: every signer a node's or an agent's key AT THE RECORD (a word of the
/// key in the record's own past, `KEY_KIND.md` 5f), in any room kind (CC 3.1.3.2 "A node gives no acceptance" and "A node at
/// founding"; CC 3.2 "Infrastructure does not vote"). It is admitted, concludes nothing and seats nobody. A key's own roster of keys (a
/// self roster, a voice) is no room: the rule is a room's. The reference is `seat.no_person_founder`.
fn no_person_founder<R: SeatRow>(law: &SeatLaw, r: &R, p: &Past<'_, '_, R>) -> bool {
    let get = |i: &R::Id| if i == r.id() { Some(r) } else { None };
    let kind = kind_of(law, &get, &Obj::Row(r.id().clone()));
    if kind.is_none() || is_self_kind(kind) {
        return false; // a roster of keys, not a room
    }
    let own: Vec<&R> = p.rows().chain(core::iter::once(r)).collect();
    let recs = placed_records(law, &own, r);
    signers(r).iter().all(|k| not_a_person::<R>(&recs, k))
}

/// `r` is the founding record of an `infrastructure` community that lists a PERSON who did not sign it (CC 3.1.3.2 "A node
/// at founding": the founding rule, every listed member signed, counts only the persons the record lists; a node listed
/// never signs it, and its standing is serve, store and replicate, never a vote). Such a record concludes nothing. A listed key is a
/// node's there where the record's own past holds its `node` word (`KEY_KIND.md` 5a): without it the key is a person who did not sign.
/// The reference is `seat.infra_person_unsigned`.
fn infra_person_unsigned<R: SeatRow>(law: &SeatLaw, r: &R, p: &Past<'_, '_, R>) -> bool {
    let get = |i: &R::Id| if i == r.id() { Some(r) } else { None };
    if kind_of(law, &get, &Obj::Row(r.id().clone())) != Some(CommunityKind::Infrastructure) {
        return false;
    }
    let own: Vec<&R> = p.rows().chain(core::iter::once(r)).collect();
    let recs = placed_records(law, &own, r);
    r.to().iter().any(|k| !signed_by(r, k) && !not_a_person::<R>(&recs, k))
}

/// `g` is the founding row of an AI agent's voice: a founding row whose kind is [`CommunityKind::Voice`] and that
/// answers [`SeatRow::agent_registration`]. THE ONE reading of the mark on a voice: [`is_agent_voice`] (it seats no
/// further key) and [`registered_agents`] (its room key is in no count) both read it. The reference is
/// `seat.agent_voice_founding`.
pub(crate) fn agent_voice_founding<R: SeatRow>(law: &SeatLaw, g: &R) -> bool {
    let get = |i: &R::Id| if i == g.id() { Some(g) } else { None };
    g.agent_registration() && kind_of(law, &get, &Obj::Row(g.id().clone())) == Some(CommunityKind::Voice)
}

/// `g` is the founding record of a self roster: its founding scope read through [`SeatLaw::kinds`] as
/// [`CommunityKind::SelfRoster`].
fn self_founding<R: SeatRow>(law: &SeatLaw, g: &R) -> bool {
    let get = |i: &R::Id| if i == g.id() { Some(g) } else { None };
    g.seat_kind() == SeatKind::Offer && founding(g) && is_self_kind(kind_of(law, &get, &Obj::Row(g.id().clone())))
}

/// The family of a founding record of a self: the key that signed it, whether it founds a voice's roster of room keys (apart from a
/// person's own roster, CC 3.1.3.2), and its room (a voice's records name its one room, a person's none). Every founding record of one
/// family, first or renewal, is the ONE genesis head of that key's roster (CC 2.4.1.1 "Which record begins a self": the first record or
/// a renewal of the same key that supersedes its own earlier record; CC 3.1.3.2 "The record names the key's one room in `room`, and the
/// key has standing in that room only"; the ruling of 2026-12-18). The reference is `seat.founding_family`.
type Family<R> = (<R as Row>::Key, bool, Option<ObjOf<R>>);

fn founding_family<R: SeatRow>(law: &SeatLaw, g: &R) -> Option<Family<R>> {
    if !self_founding(law, g) {
        return None;
    }
    let get = |i: &R::Id| if i == g.id() { Some(g) } else { None };
    let voice = kind_of(law, &get, &Obj::Row(g.id().clone())) == Some(CommunityKind::Voice);
    Some((g.signer().clone(), voice, g.room()))
}

/// The genesis head of every founding record held in `rows`: a founding record of a family of two or more reads as the least id of
/// the family (a NAME only: every record stays its own admitted row, citable, and a row that names either reads the same). Only
/// the families of two or more records appear. A roster reading, never a pick of which record seats. The reference is `seat.head_map`.
fn head_map<'r, R: SeatRow + 'r>(law: &SeatLaw, rows: impl IntoIterator<Item = &'r R>) -> BTreeMap<R::Id, R::Id> {
    let mut fam: BTreeMap<Family<R>, BTreeSet<&'r R::Id>> = BTreeMap::new();
    for g in rows {
        if let Some(f) = founding_family(law, g) {
            fam.entry(f).or_default().insert(g.id());
        }
    }
    let mut out = BTreeMap::new();
    for ids in fam.values().filter(|v| v.len() > 1) {
        if let Some(h) = ids.iter().next().copied() {
            for &i in ids {
                out.insert(i.clone(), h.clone());
            }
        }
    }
    out
}

/// An object read at its genesis head: a founding record of a family of several is the head of them all.
fn alias_obj<I: Ord + Clone, K: Clone>(hm: &BTreeMap<I, I>, o: Obj<I, K>) -> Obj<I, K> {
    match &o {
        Obj::Row(i) => match hm.get(i) {
            Some(h) => Obj::Row(h.clone()),
            None => o,
        },
        Obj::Key(_) => o,
    }
}

/// The past of row `i` as a roster reads it: a founding record of a family of several (a key of `hm`) names nothing (a genesis
/// head has no past, CC 2.4.1.1 "Which record begins a self"; the ruling of 2026-12-18), and a row naming a record reads as
/// naming the family's head, so the head is in its past and the renewal's own names are not. The reference is
/// `seat.head_past` read through `seat.one_head_state` (`State.anc`).
fn head_anc<R: Row>(g: &Graph<'_, R>, hm: &BTreeMap<R::Id, R::Id>, i: usize) -> BTreeSet<usize> {
    let mut out = BTreeSet::new();
    let mut todo = alloc::vec![i];
    while let Some(x) = todo.pop() {
        if hm.contains_key(g.row(x).id()) {
            continue;
        }
        for &n in g.named(x) {
            let mut add = alloc::vec![n];
            if let Some(h) = hm.get(g.row(n).id()).and_then(|h| g.idx(h)) {
                add.push(h);
            }
            for a in add {
                if a != i && out.insert(a) {
                    todo.push(a);
                }
            }
        }
    }
    out
}

/// How the reader's line reads a past: a founding record of a family of several names nothing and a head naming a record reads as naming
/// the family's head (CC 2.4.1.1; the ruling of 2026-12-18; `seat.head_past` through `one_head_state`). The graph's own with no family.
fn head_id_in_past<R: SeatRow>(c: &Concluded<'_, R>, hm: &BTreeMap<R::Id, R::Id>, a: &R::Id, b: usize) -> bool {
    if hm.is_empty() {
        return c.g.id_in_past(a, b);
    }
    let a = hm.get(a).unwrap_or(a);
    c.g.idx(a).is_some_and(|ai| head_anc(&c.g, hm, b).contains(&ai))
}

/// `o` is an offer that seats a key in a self roster or a voice's roster of room keys (a person's list's founding row too,
/// D12c; a voice's founding row not), is not a key's own record, and is not `who`'s to withdraw. CC 3.3.6.4: "a seat in a self roster ends only by the
/// roster's count", so nobody's withdrawal ends it. CC 3.1.3.2, of a room key: "Its seat in the voice is ended by the
/// voice's own count or by the key's own withdrawal", so the key it seats leaves by withdrawing it and nobody else's
/// withdrawal ends it. Such a withdrawal ends no seat. It is still a row its signer signed: where it names a newer head
/// of a room, that signer's row at the old head is behind it as behind any other row (`recount_on_growth`).
fn roster_seat_offer<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    o: &R,
    who: &R::Key,
) -> bool {
    if o.seat_kind() != SeatKind::Offer {
        return false;
    }
    match o.obj() {
        // D12c: the founding row of a person's list is no exception: its withdrawal ends no seat either
        Some(Obj::Row(i)) if &i == o.id() => matches!(kind_of(law, get, &Obj::Row(i)), Some(CommunityKind::SelfRoster)),
        Some(Obj::Row(i)) => match kind_of(law, get, &Obj::Row(i)) {
            Some(CommunityKind::SelfRoster) => true,
            Some(CommunityKind::Voice) => !o.to().contains(who),
            _ => false,
        },
        _ => false,
    }
}

/// A person's own rosters: a self roster, and a voice's roster of room keys (the table's kind `voice` is the self
/// roster's door for a voice's keys), read alike by the person a key counts as.
fn is_self_kind(k: Option<CommunityKind>) -> bool {
    matches!(k, Some(CommunityKind::SelfRoster) | Some(CommunityKind::Voice))
}

/// What [`rosters_by_key`] reads of a set of rows: for each key the founding rows of the lists it is a PERSON's key on (a live place
/// that is no machine's), and `machines`: the keys that hold a live place on a list where every such place is a machine's (the row
/// that added the key is its own word or has it in its past; for a first key, the list's first record: `KEY_KIND.md` 5c, 5d). Such a
/// key is its own: no voice and no key of the list's person.
#[derive(Clone, Debug)]
struct RostersRead<I, K> {
    rosters: BTreeMap<K, BTreeSet<I>>,
    machines: BTreeSet<K>,
}

/// What a reading has already read of the device lists, per exact set of rows ([`CutSpec::roster_memo`]). Reading the persons behind
/// the keys of a set builds its seats, each counted change of which is judged over its own past with the persons behind
/// its voices: the same pasts are asked for again and again, and without a memo the cost doubled with every counted change of a room.
/// An entry is a function of the rows, the law and the spec's facts, so a memo serves one law and one state of those facts.
#[derive(Debug)]
pub struct RosterMemo<I, K> {
    read: RefCell<BTreeMap<Vec<I>, Rc<RostersRead<I, K>>>>,
    // whether a landing of a list's one-day change stands ([`CutSpec::landing_stands`]), per landing and the exact view it is judged in
    landings: RefCell<BTreeMap<ViewKey<I>, bool>>,
    // whether a list's change has its count ([`quorum_over`]), per change, the exact view and the reading state
    counts: RefCell<BTreeMap<(ViewKey<I>, StateKey<I>), Quorum>>,
}

/// What a reading state adds to the rows ([`MembersAt::state_key`]): the rows void for the row being read, those void for the reader, the
/// ends behind the reader's line, the rows left untaken, a merge's tip, and the heads of a count read again.
type StateKey<I> = (Vec<I>, Vec<I>, Vec<I>, Vec<I>, Option<I>, Option<Vec<I>>);

/// A question about one row in one view: the row, every row of the graph with what the reading takes of it (concluded, counting), and the
/// ancestry the graph was given beside its rows' names. The three fix the graph, so two readings share an answer only where nothing the
/// answer is computed from differs.
type ViewKey<I> = (I, Vec<(I, bool, bool)>, Vec<(I, I)>);

impl<I, K> Default for RosterMemo<I, K> {
    fn default() -> Self {
        RosterMemo {
            read: RefCell::new(BTreeMap::new()),
            landings: RefCell::new(BTreeMap::new()),
            counts: RefCell::new(BTreeMap::new()),
        }
    }
}

/// The view of row `i` over `g`: `of(j)` says what the reading takes of row `j`.
fn view_key<R: Row>(g: &Graph<'_, R>, i: usize, of: &dyn Fn(usize) -> (bool, bool)) -> ViewKey<R::Id> {
    let mut rows: Vec<(R::Id, bool, bool)> = (0..g.rows().len())
        .map(|j| {
            let (a, b) = of(j);
            (g.row(j).id().clone(), a, b)
        })
        .collect();
    rows.sort_unstable();
    (g.row(i).id().clone(), rows, g.order().to_vec())
}

/// [`CutSpec::landing_stands`], kept in the spec's memo. A landing is judged over the members at its heads, whose list is read with every
/// landing in their past, each judged over its own: without the memo the cost multiplies with every one-day change built on another.
fn landing_stands_known<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    l: usize,
    cut_counts: &dyn Fn(usize) -> bool,
) -> bool {
    let Some(memo) = spec.roster_memo() else { return spec.landing_stands(c, law, l, cut_counts) };
    let key = view_key(&c.g, l, &|j| (c.concluded(j), c.concluded(j) && cut_counts(j)));
    let known = memo.landings.borrow().get(&key).copied();
    known.unwrap_or_else(|| {
        let got = spec.landing_stands(c, law, l, cut_counts);
        memo.landings.borrow_mut().insert(key, got);
        got
    })
}

/// [`rosters_read`] through the spec's memo, or through one made here and handed to every reading below.
fn rosters_known<R: SeatRow, S: CutSpec<R>>(rows: &[&R], law: &SeatLaw, spec: &S) -> Rc<RostersRead<R::Id, R::Key>> {
    let Some(memo) = spec.roster_memo() else {
        let memo = RosterMemo::default();
        let shared = crate::cut::WithRosters::new(spec, &memo);
        return Rc::new(rosters_read(rows, law, &shared));
    };
    let mut ids: Vec<R::Id> = rows.iter().map(|q| q.id().clone()).collect();
    ids.sort();
    if let Some(got) = memo.read.borrow().get(&ids) {
        return Rc::clone(got);
    }
    let got = Rc::new(rosters_read(rows, law, spec));
    memo.read.borrow_mut().insert(ids, Rc::clone(&got));
    got
}

/// The self rosters each key is live in over `rows` (a row's concluded past): for every key a live seat of a self
/// roster's own scope holds there (an object of kind [`CommunityKind::SelfRoster`] through [`SeatLaw::kinds`],
/// admitted by its count and not evicted), the founding rows of the rosters `keep` keeps; and the keys holding an
/// AI agent's seat there. A key that revoked itself among `rows` is in none.
#[allow(clippy::type_complexity)]
pub(crate) fn rosters_by_key<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    rows: &[&'r R],
    law: &SeatLaw,
    spec: &S,
    keep: &dyn Fn(&ObjOf<R>, &str, &R::Key) -> bool,
) -> (BTreeMap<R::Key, Vec<&'r R>>, BTreeSet<R::Key>) {
    let read = rosters_known(rows, law, spec);
    let mut out: BTreeMap<R::Key, Vec<&'r R>> = BTreeMap::new();
    for g in rows.iter().copied() {
        let Some(s) = g.scope() else { continue };
        let o = Obj::Row(g.id().clone());
        for (k, gs) in &read.rosters {
            if gs.contains(g.id()) && keep(&o, s.as_ref(), k) {
                out.entry(k.clone()).or_default().push(g);
            }
        }
    }
    (out, read.machines.clone())
}

/// The reading [`rosters_by_key`] gives, for every roster: the seats over `rows` built, and each self roster's holders read.
fn rosters_read<R: SeatRow, S: CutSpec<R>>(rows: &[&R], law: &SeatLaw, spec: &S) -> RostersRead<R::Id, R::Key> {
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let get = |i: &R::Id| by.get(i).copied();
    let sc = concluded_in(spec.order(), rows.iter().copied());
    let seats = Seats::build_plain(&sc, law, spec, None, None, None);
    let mut out: BTreeMap<R::Key, BTreeSet<R::Id>> = BTreeMap::new();
    // the keys with a place on a list that is a machine's (`KEY_KIND.md` 5c): no key of that list's person
    let mut placed: BTreeSet<R::Key> = BTreeSet::new();
    // one self per key (CC 2.6.1.1, CC 2.6.1.7; the ruling of 2026-12-18): every founding record of one key is the ONE genesis head of its
    // roster ([`head_map`]: `seats` reads every record's object at the head), so none is skipped and each lists the keys the roster holds.
    // The roster is the genesis key plus every landed bind, less every landed eviction (CC 3.3.6.4); "never picks" stays for one
    // key on two DIFFERENT persons' rosters ([`person_at`]: the names differ)
    for g in rows.iter().copied() {
        if g.seat_kind() != SeatKind::Offer || !founding(g) {
            continue;
        }
        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) {
            continue;
        }
        let Some(s) = g.scope() else { continue };
        for k in seats.holders(s.as_ref(), &o, None) {
            if revoked_itself(rows.iter().copied(), &k) {
                continue;
            }
            let (node, agent) = seats.kinds_of(s.as_ref(), &o, &k);
            if node || agent {
                placed.insert(k);
            } else {
                out.entry(k).or_default().insert(g.id().clone());
            }
        }
    }
    // a key with a person's place on some list is no machine's key here, whatever its place on another
    let machines = placed.into_iter().filter(|k| !out.contains_key(k)).collect();
    RostersRead { rosters: out, machines }
}

/// What a statement speaks for ([`Persons::statement_voice`]): the answer of one statement row.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum StatementVoice<K> {
    /// The statement speaks for this party.
    SpeaksFor(K),
    /// `iss` is not the key's own and the key does not speak for `iss` over the row's past.
    KidNotOfIss,
    /// The key signed under its own reference, speaks for another party, and the row is not one of the two it may sign
    /// on: no voice of anyone.
    SeatedKeySignsAsItself,
    /// The same on one of the two rows (its proof of possession, its own revocation of itself): read in its role, no
    /// voice of that party.
    OwnRow,
    /// The key has no voice over the past, whatever `iss`.
    NoVoice,
}

impl<K> StatementVoice<K> {
    /// The answer's name: `speaks_for`, `kid_not_of_iss`, `seated_key_signs_as_itself`, `own_row`, `no_voice`.
    pub fn as_str(&self) -> &'static str {
        match self {
            StatementVoice::SpeaksFor(_) => "speaks_for",
            StatementVoice::KidNotOfIss => "kid_not_of_iss",
            StatementVoice::SeatedKeySignsAsItself => "seated_key_signs_as_itself",
            StatementVoice::OwnRow => "own_row",
            StatementVoice::NoVoice => "no_voice",
        }
    }
}

/// What the statement of key `kid` signed as `iss` on row `at` of `c` speaks for, read over the row's own past, the
/// row included ([`Persons::statement_voice`]); `own_row` is the caller's word that the row is one of the two a seated
/// key may sign under its own reference. `None` where `at` did not conclude. The reference is `seat.statement_voice`.
pub fn statement_voice_at<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    kid: &R::Key,
    iss: &R::Key,
    own_row: bool,
) -> Option<StatementVoice<R::Key>> {
    if !c.concluded(at) {
        return None;
    }
    let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| q == at || c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
    Some(Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec)).statement_voice(kid, iss, own_row))
}

/// The person key `k` is at row `at` of `c`, as a function of rows (ruled on CIRISConstitution#224), with no
/// instant: the self roster (an object of kind [`CommunityKind::SelfRoster`]: a person's own key roster, CC
/// 3.3.6.4, or a voice's room keys in a private room, CC 3.1.3.2) where, in the row's own past, `k` is the genesis
/// key (it signed the founding record) or was seated by a counted addition that landed (`self_roster_add`), no
/// eviction of it has landed (`self_roster_evict`), and an eviction concurrent with the row follows rule 4 (it
/// counts at its own head and is out of force from that head on); and the key's own revocation is not in the row's
/// past ([`key_record_ended`]). The answer is the person's identity key, `Obj::Key` of the genesis key that signed
/// the founding record (the self roster's object is the identity key, never one roster row or one key record), so
/// two rosters founded by one genesis key are one person. `None` where `at` did not conclude, where no self roster
/// has `k` live there, or where rosters of several identity keys do (two persons is none, as two owners are). The kind is read through [`SeatLaw::kinds`]: a law
/// with no kinds names no person. A count is then over persons ([`persons_of`]).
pub fn person_at<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
) -> Option<ObjOf<R>> {
    person_kept(c, at, law, spec, k, &|g, s| !evicted_from(c, law, spec, at, g, s, k))
}

/// The person key `k` is in row `at`'s OWN causal past ([`person_at`] with no rule 4): an eviction concurrent with the row is
/// no part of that past. For what a row says at its own head (a key grant, CC 3.3.2: "The seat is read in the row's own causal
/// past, so a seat that ends after the grant leaves the grant standing"), never for a count. `seat.person_in`.
pub(crate) fn person_in_past<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
) -> Option<ObjOf<R>> {
    person_kept(c, at, law, spec, k, &|_, _| true)
}

// the person `k` is over the concluded rows in `at`'s past, by the self rosters `keep` leaves in play for it
fn person_kept<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    keep: &dyn Fn(&ObjOf<R>, &str) -> bool,
) -> Option<ObjOf<R>> {
    if !c.concluded(at) {
        return None;
    }
    let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
    person_over(&rows, law, spec, k, keep)
}

/// The person `k` is over EVERY concluded row held, with no row's past and no end rule: the reading of a node that asks now
/// ([`crate::agent_consent::may_act`]). `None` for no person or two. The Python twin is `seat.person_in` over the state's rows.
pub(crate) fn person_in_all<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
) -> Option<ObjOf<R>> {
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    person_over(&rows, law, spec, k, &|_, _| true)
}

// the person `k` is over `rows` alone, by the self rosters `keep` leaves in play for it
fn person_over<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    keep: &dyn Fn(&ObjOf<R>, &str) -> bool,
) -> Option<ObjOf<R>> {
    let keep = |g: &ObjOf<R>, s: &str, key: &R::Key| key != k || keep(g, s);
    let (mut rosters, machines) = rosters_by_key(rows, law, spec, &keep);
    let hit = rosters.remove(k).unwrap_or_default();
    // a key whose every place on a list is a machine's (an agent's voice's own room key; a key added by a row with its word in its
    // past) is its own key, as [`Persons::voice`] reads it: no key of the list's person, and never nobody (`KEY_KIND.md` 5c, 5d)
    if hit.is_empty() && machines.contains(k) {
        return Some(Obj::Key(k.clone()));
    }
    // the person is its IDENTITY key, the genesis key that signed its rosters' founding records (the self roster's
    // object is the identity key, never one roster row or one key record): two rosters of one genesis key are one
    let names: BTreeSet<&R::Key> = hit.iter().map(|g| g.signer()).collect();
    if names.len() == 1 {
        names.into_iter().next().map(|g| Obj::Key(g.clone()))
    } else {
        None
    }
}

/// The party of a row the key AUTHORED (M10.5, ruled by the Constitution session 2026-12-04, read as Persist reads a voice):
/// the voice `k` speaks as over the concluded rows in `at`'s causal past, `at` included ([`Persons::voice`]: the person's
/// genesis key, `k` itself for a key of no roster, an agent's key too, `None` for a key of two persons or one that revoked
/// itself in that past), unless some END of key `k`'s voice that the reader holds (a self roster's concluded eviction of `k`
/// that has landed, or a revocation of `k` in either lane) does not reach row `at`: the row is neither among the end's
/// ancestors nor named by the end's [`SeatRow::trusted_through`] (or in the past of a row it names: the `prev` chain). Then
/// `None`. A key with no held end passes through unchanged. No instant.
///
/// Which to call: THIS for the party of a GRANT or a vote a key signed (a consent grant's party,
/// [`crate::consent::Reading::person`]; a leaf vouch's member-to-device link, [`crate::mls::members_for_commit`]);
/// [`author_revoker_at`] for a consent REVOCATION (M10.6'); [`person_at`] for a COUNT over persons, which keeps its head-wise
/// rule 4 and is unchanged. A grant the end does not reach counts for no one. The reference is `seat.author_person_at`.
pub fn author_person_at<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
) -> Option<R::Key> {
    author_party_at(c, at, law, spec, k, false)
}

/// A key's OWN revocation voids its act on row `at` (D12, row 17a, CC 2.4.1.1), whether or not the revocation has the act in
/// its past, unless the cut holds it (CC 2.4.1.1 "An end is a cut"), under a revocation that states a moment: the revocation has
/// the act in its past, or the reader held the act first ([`SeatRow::held_first`]); and in both cases the act's own instant is
/// before the moment ([`SeatRow::revocation_spares`]; an act that states none stands only in the past). An instant alone holds
/// nothing up: it is the word of whoever holds the key. Nor does holding it first alone: what is signed with a taken key and sent
/// at once is held first by everybody, and the moment is there to end it. Or the act is a seat the person accepted and
/// the revocation has it in its past (R3a). A revocation that states no moment spares nothing else. Votes keep their own rule
/// ([`author_person_at`]). The Python twin is `seat.revoked_after_act`.
fn own_revocation_voids<R: SeatRow>(c: &Concluded<'_, R>, at: usize, k: &R::Key) -> bool {
    !voiding_revocations(c, at, k).is_empty()
}

/// The key `k`'s own revocations that void its act on row `at`, by the one rule of [`own_revocation_voids`] (graph indices,
/// ascending): the rows [`crate::contact_end`] names as the end of a binding voided by a statement key's own end.
pub(crate) fn voiding_revocations<R: SeatRow>(c: &Concluded<'_, R>, at: usize, k: &R::Key) -> Vec<usize> {
    let act = c.g.row(at);
    c.cs()
        .iter()
        .copied()
        .filter(|&e| {
            let er = c.g.row(e);
            if er.key_revocation() != Some(k) || er.signer() != k || e == at {
                return false;
            }
            match revoked_row_stands(c, e, at) {
                Some(v) => !v,
                None => {
                    let past = c.g.in_past(at, e);
                    !((past || er.revocation_bounded() && act.held_first(er)) && er.revocation_spares(act, past))
                }
            }
        })
        .collect()
}

/// The kind of row a key's own revocation reads apart (D12, R3a): a room's founding record and an accepted seat
/// ([`KeyRowClass::Seat`]), a row of a device list or of a voice's list of room keys ([`KeyRowClass::List`]: its founding row, a counted change
/// of a self roster, a one-day request, an answer, receipt or landing OF one of them); every other row (own acts, votes, an
/// answer or landing of any other window) is `None`. The one list of exceptions:
/// [`crate::key_end`] reads it for every statement, and an act reads it through [`own_revocation_voids`]. The Python twin
/// is `seat.key_row_class`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub(crate) enum KeyRowClass {
    Seat,
    List,
}

pub(crate) fn key_row_class<R: SeatRow>(c: &Concluded<'_, R>, r: &R) -> Option<KeyRowClass> {
    if founds_itself(r) {
        // a list's own founding row is a row of the list
        let list = r.scope().is_some_and(|s| matches!(s.as_ref(), "self" | "key"));
        return Some(if list { KeyRowClass::List } else { KeyRowClass::Seat });
    }
    if r.seat_kind() == SeatKind::Accept {
        return Some(KeyRowClass::Seat);
    }
    // the change of a list the row is, or answers, receipts or lands
    let of_list = |o: &R| self_roster_change(o) || o.evicts().is_some() || o.adds().is_some();
    let top = r.of().or(r.answers()).or(r.landing().map(|(op, _)| op));
    (of_list(r) || top.and_then(|t| c.g.idx(t)).is_some_and(|t| of_list(c.g.row(t)))).then_some(KeyRowClass::List)
}

/// Whether a key's signature on row `r` is a VOICE in a count, never a row the key signed alone (CC 2.4.1.1): `r` is itself counted by
/// a group (an offer or an unseat), or speaks for a row a group counts (a cosignature, a ballot, a decline, an answer, a
/// receipt or landing of a window). Read from the row alone. The Python twin is `key_end.is_voice_row`.
pub(crate) fn is_voice_row<R: SeatRow>(r: &R) -> bool {
    match r.seat_kind() {
        SeatKind::Offer | SeatKind::Unseat => r.conf() == Some(Conf::Group),
        SeatKind::Cosign | SeatKind::Ballot | SeatKind::Decline | SeatKind::Answer | SeatKind::HaltConfirmed => true,
        SeatKind::Other => {
            r.key_revocation().is_none() && (r.of().is_some() || r.answers().is_some() || r.landing().is_some())
        }
        _ => false,
    }
}

/// Whether row `r` is one a group's count makes stand: a counted offer or unseat (an election's seating among them), a window's
/// landing, the opening of an election, a halt's confirmation. The Python twin is `key_end.is_counted_row`.
pub(crate) fn is_counted_row<R: SeatRow>(r: &R) -> bool {
    match r.seat_kind() {
        SeatKind::Offer | SeatKind::Unseat => r.conf() == Some(Conf::Group),
        SeatKind::HaltConfirmed => true,
        _ => r.landing().is_some(),
    }
}

/// Whether row `x` stands against the key's OWN revocation `e` (a revocation row signed by the key it revokes, which also
/// signed or cosigned `x`), by the kind of row, whatever moment `e` states: a list row stands unless `e` is in its own past
/// (read as a vote), a seat row stands where `e` has it in its past, and one `e` does not have in its past is read by `e`'s
/// moment, as any other act. `None`: the caller's own rule reads it. The Python twin is `seat.revoked_row_stands`.
pub(crate) fn revoked_row_stands<R: SeatRow>(c: &Concluded<'_, R>, e: usize, x: usize) -> Option<bool> {
    let er = c.g.row(e);
    let k = er.key_revocation()?;
    let xr = c.g.row(x);
    if er.signer() != k || !signers(xr).contains(k) {
        return None;
    }
    match key_row_class(c, xr)? {
        KeyRowClass::List => Some(!c.g.in_past(e, x)),
        KeyRowClass::Seat => c.g.in_past(x, e).then_some(true),
    }
}

/// The keys a row's signer signs as, for the ACT on row `at` (R3): itself, and the person it speaks for over the rows in
/// `at`'s own past (with the device links the reader holds, [`Persons`]), unless an eviction of the signer from its
/// self roster does not reach the act ([`eviction_unreached`]: a removal beside the act takes its authority, one that
/// has the act in its request's past, or names it as trusted, does not). A revocation of the key that does not reach
/// the act is read by [`author_person_at`], which has the key-lane view this one has not. The Python twin is
/// `seat.person_set` over `rep_for_act`.
fn act_signs<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
) -> BTreeSet<R::Key> {
    act_signs_in(c, law, spec, at, k, true)
}

/// Whether row `at` takes a seat or a duty a room gave (R3a): an acceptance of an offer or an invitation over a room, no device
/// list's and no binding's. The Python twin is `seat.room_acceptance`.
fn room_acceptance<R: SeatRow>(c: &Concluded<'_, R>, law: &SeatLaw, at: usize) -> bool {
    let a = c.g.row(at);
    if a.seat_kind() != SeatKind::Accept {
        return false;
    }
    let get = |i: &R::Id| c.g.idx(i).map(|j| c.g.row(j));
    let Some(obj) = a.obj().or_else(|| a.of().or(a.answers()).and_then(get).and_then(|t| t.obj())) else {
        return false;
    };
    let room = matches!(&obj, Obj::Row(i) if get(i).is_some_and(|g| g.seat_kind() == SeatKind::Offer && founding(g)));
    room && !is_self_kind(kind_of(law, &get, &obj))
}

/// [`act_signs`], with the device links beside the act's past (`links`) or without them.
fn act_signs_in<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
    links: bool,
) -> BTreeSet<R::Key> {
    // a row whose own past the set does not hold whole: who signed it is given with it
    if let Some(s) = c.signed(at).filter(|_| c.g.row(at).signer() == k) {
        return s.keys.clone();
    }
    // a revoked key signs as nobody
    if !c.concluded(at) || own_revocation_voids(c, at, k) {
        return BTreeSet::new();
    }
    let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
    let mut pers = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    if !links {
        pers.far = None;
    }
    // a device that its person's list has removed, by a removal that does not reach the act, is that person's no more (R2 of `PERSONS_AND_DEVICES.md`): it signs as
    // itself, and a list's first key, whose name is the person's, as nobody. A removal beside an acceptance takes no seat a room gave (R3a), and one in its past
    // is read there. No list is read for a key that signs as a machine ([`signs_row`])
    let removed = if room_acceptance(c, law, at) { eviction_seen } else { eviction_unreached };
    signs_row(&rows, law, spec, c.g.row(at), k, &pers, &|lists| {
        removed(c, law, spec, at, k, lists).then(|| {
            let first = c.cs().iter().map(|&q| c.g.row(q)).any(|q| q.signer() == k && self_founding(law, q));
            signed_as(k, (!first).then(|| k.clone()))
        })
    })
}

/// [`act_signs`] as a READER takes it (R3): the link from a device to its person from every row of the set `c`, whether or not
/// the act names it, beside the ends [`act_signs`] reads; the links a rule is given beside its past ([`CutSpec::links`]) are not
/// read, so inside a rule the set is the row's own past and one device's leaving ends no other seat of its person. A row over
/// a device list, or a voice's list, is read by its own past alone (that list is what the link is read from). The Python twin
/// is `seat.signs_as` with the rows held.
fn act_signs_held<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
) -> BTreeSet<R::Key> {
    let g = &c.g;
    let near = act_signs_in(c, law, spec, at, k, false);
    if c.signed(at).is_some() || !c.concluded(at) || own_revocation_voids(c, at, k) {
        return near;
    }
    // a key that signs there as a machine is read by no list, held or not ([`signs_machine`])
    let past: Vec<&R> = c.cs().iter().copied().filter(|&q| g.in_past(q, at)).map(|q| g.row(q)).collect();
    if signs_machine(&past, law, spec, g.row(at), k) {
        return near;
    }
    let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    let of_list = |r: &R| of_list(law, &get, r);
    // a link to read: an addition of `k` to a list, beside the act
    let beside = |&q: &usize| {
        q != at
            && !g.in_past(q, at)
            && g.row(q).seat_kind() == SeatKind::Offer
            && g.row(q).to().contains(k)
            && of_list(g.row(q))
    };
    let cs = c.cs();
    // or an addition of `k` in the act's past that gives it no person there: it may have landed by an answer the act's past
    // does not hold (the list is read from the rows held)
    let bare = near.len() <= 1;
    let added = |&q: &usize| {
        q != at && g.row(q).seat_kind() == SeatKind::Offer && g.row(q).to().contains(k) && of_list(g.row(q))
    };
    // (a key whose place on a list is a machine's signs as itself: the persons below read it so, `KEY_KIND.md` 5c)
    if of_list(g.row(at)) {
        return near;
    }
    // a row that names its author is read by the lists [`lists_at_row`] says; a key that two of those persons' lists hold for the act signs as nobody
    let named = stated_author(law, &get, g.row(at), k);
    let on = (named == Some(k) || lists_naming(c, law, k, &|_| false) > 1)
        .then(|| lists_holding(c, law, spec, at, k, &|_| false));
    // (whose key `k` is, is asked of a row that names `k` itself alone)
    let (near_by, held_by) = match &on {
        Some(h) if named == Some(k) => (listed_by(&past, law, spec, k), h.listed(k)),
        _ => (Listed::unasked(), Listed::unasked()),
    };
    let (lists, named) = match named.map(|a| lists_at_row(&near_by, &held_by, k, a)) {
        Some((l, a)) => (l, Some(a)),
        None => (None, None),
    };
    let two = |h: &Rc<PersonsCore<R>>| {
        h.named(k).iter().filter(|p| lists.as_ref().is_none_or(|l| l.contains(*p))).count() > 1
    };
    if on.as_ref().is_some_and(two) {
        return BTreeSet::new();
    }
    if !(cs.iter().any(beside) || (bare && cs.iter().any(added))) {
        return near;
    }
    // the rows of the lists, less an end that has the act in its past (it reaches the act, so the act stands), and for an
    // acceptance of a room's seat less every end that is not in its own past (R3a)
    let taken = room_acceptance(c, law, at);
    let is_end = |r: &R| ends_of_key(&get, r, k);
    let rows: Vec<&R> = cs
        .iter()
        .copied()
        .filter(|&q| {
            // (an end that REACHES the act is spared: its request has the act in its past, or names it as trusted, the one
            // reach reading, [`end_reaches`])
            let spared = end_reaches(c, q, at) || (taken && !g.in_past(q, at));
            of_list(g.row(q)) && !(is_end(g.row(q)) && spared)
        })
        .map(|q| g.row(q))
        .collect();
    let out =
        signed_as(k, Persons::over(&rows, law, spec, None, crate::key_end::none()).near.voice_by(k, lists.as_ref()));
    if named.is_some() && party_of(&out, k) != named {
        return BTreeSet::new();
    }
    out
}

/// The party of a consent REVOCATION an ended key authored (M10.6', the Constitution's ruling): the voice `k` speaks as in
/// the revocation's OWN past, whatever end of `k` does not reach it. Such a revocation still blocks, and keeps its person
/// for ONE purpose: that person's later grant from a live key, with the revocation in its past, lifts it. It never grants,
/// counts as the person for nothing else, and nobody else lifts it. A GRANT by the same key is [`author_person_at`]'s.
/// The reference is `seat.author_revoker_at`.
pub fn author_revoker_at<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
) -> Option<R::Key> {
    author_party_at(c, at, law, spec, k, true)
}

// the one body: `revoking` is the M10.6' branch (a revocation reads no end), kept apart from the grant's
fn author_party_at<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    revoking: bool,
) -> Option<R::Key> {
    if !c.concluded(at) {
        return None;
    }
    let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| q == at || c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
    let pp = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    // (a row in a room is read there: a key the room has seated as a machine is its own author, and the author a row states holds: [`lists_at_row`])
    let near: Vec<&R> = rows.iter().copied().filter(|q| q.id() != c.g.row(at).id()).collect();
    let named = stated_author(law, &|i: &R::Id| near.iter().copied().find(|q| q.id() == i), c.g.row(at), k);
    if signs_machine(&near, law, spec, c.g.row(at), k) {
        return named.is_none_or(|a| a == k).then(|| k.clone());
    }
    let v = match named {
        Some(a) => pp.voice_naming(&pp.near.listed(k), k, a),
        None => pp.voice(k),
    }?;
    if revoking {
        return Some(v);
    }
    // a key that two persons' lists hold for the act is nobody's (CC 4.4.3.30), read from the rows held
    if lists_hold_two(c, law, spec, at, k, &|_| false) {
        return None;
    }
    // the removal of `k` from ANOTHER person's list is the two-lists rule's to read, not an end of this voice
    let own: BTreeSet<R::Key> = pp.far.as_ref().unwrap_or(&pp.near).named(k).into_iter().collect();
    (!voice_unreached(c, law, spec, at, k, &own)).then_some(v)
}

/// Some end of key `k`'s voice that the reader holds (a landed eviction from a self roster, or a revocation of either form)
/// does not reach row `at`. `own`: the persons whose lists hold `k` in the row's past; where there is one, the removal of `k`
/// from ANOTHER person's list is the two-lists rule's to read, not an end of this voice. The Python twin is
/// `seat.author_unreached`.
fn voice_unreached<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
    own: &BTreeSet<R::Key>,
) -> bool {
    revocation_unreached(c, at, k)
        || key_evictions_of(c, law, spec, k).iter().any(|e| {
            let theirs = own.is_empty()
                || matches!(&e.1, Obj::Row(g) if c.g.idx(g).is_some_and(|gi| own.contains(c.g.row(gi).signer())));
            theirs && !end_reaches(c, e.0, at) && !reseated_before(c, law, spec, e, at, k)
        })
}

/// A row that ends a key's seat or record: an unseat, a key's revocation, and a landing of a one-day eviction. The Python
/// twin is `seat._end_rows`.
fn is_key_end<R: SeatRow>(g: &Graph<'_, R>, r: &R) -> bool {
    ends_key(&|i: &R::Id| g.idx(i).map(|j| g.row(j)), r)
}

/// Row `r` ENDS key `k`'s place on a list of keys, or `k` itself: a removal that names `k`, the landing of a one-day removal of `k`, `k`'s revocation. **The one test for
/// what a reading of `k`'s place leaves out**, where it reads no end or only those some row knows of. The ends of OTHER keys stay in every such reading: the next
/// change of a list names them as its head, and without them it does not stand, so a person who took one device off and added another would not be heard from the
/// new one ("A device added today can therefore sign a row written yesterday", CC 2.6.1.7). `get` finds a row by its id. The reference is `seat.ends_of_key`.
pub(crate) fn ends_of_key<'r, R: SeatRow + 'r>(get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &R, k: &R::Key) -> bool {
    let names = |o: &R| o.seat_kind() == SeatKind::Unseat && o.to().contains(k) || o.evicts() == Some(k);
    r.key_revocation() == Some(k)
        || match r.landing() {
            Some((op, _)) => get(op).is_some_and(names),
            None => r.seat_kind() == SeatKind::Unseat && r.to().contains(k),
        }
}

/// The lists that ever had each key among `rows`, by founding row: [`rosters_by_key`] with no end of the key itself read ([`ends_of_key`]) but those `known` keeps, and
/// no withdrawal where `known` keeps none. One reading over every row answers for each key that no such end names, and one more for each that one does.
/// The reference is `seat.link_rows` with `seat.rosters_of`.
#[allow(clippy::type_complexity)]
pub(crate) fn rosters_less_ends<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    rows: &[&'r R],
    law: &SeatLaw,
    spec: &S,
    known: &dyn Fn(&R) -> bool,
) -> (BTreeMap<R::Key, Vec<&'r R>>, BTreeSet<R::Key>) {
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let get = |i: &R::Id| by.get(i).copied();
    let (mut rosters, mut machines) = rosters_by_key(rows, law, spec, &|_, _, _| true);
    let ends: Vec<&R> = rows.iter().copied().filter(|q| ends_key(&get, *q) && !known(q)).collect();
    let mut ended: BTreeSet<&R::Key> = BTreeSet::new();
    for e in &ends {
        let op = e.landing().and_then(|(op, _)| get(op)).unwrap_or(*e);
        ended.extend(op.to().iter().chain(op.evicts()).chain(e.key_revocation()));
    }
    for k in ended {
        let less: Vec<&'r R> = rows.iter().copied().filter(|q| known(q) || !ends_of_key(&get, *q, k)).collect();
        let (mut lists, own) = rosters_by_key(&less, law, spec, &|_, _, _| true);
        match lists.remove(k) {
            Some(gs) => rosters.insert(k.clone(), gs),
            None => rosters.remove(k),
        };
        if own.contains(k) {
            machines.insert(k.clone());
        } else {
            machines.remove(k);
        }
    }
    (rosters, machines)
}

/// [`is_key_end`] for a reader that holds rows and no graph: `get` finds a row by its id.
fn ends_key<'r, R: SeatRow + 'r>(get: &dyn Fn(&R::Id) -> Option<&'r R>, r: &R) -> bool {
    r.seat_kind() == SeatKind::Unseat
        || r.key_revocation().is_some()
        || r.landing()
            .is_some_and(|(op, _)| get(op).is_some_and(|o| o.seat_kind() == SeatKind::Unseat || o.evicts().is_some()))
}

/// Whether the withdrawal on row `w` is by the author of the row it names, read over everything the reader HOLDS: the one
/// answer for "may this key take that row back" (CC 2.4.1.1 rule 1; R6 of `PERSONS_AND_DEVICES.md`), for a caller that reads
/// content ([`crate::withdraws::Parties::same_author`]).
///
/// The withdrawal's signer is read as an authored act reads it at the withdrawal ([`author_person_at`]: an end of the key
/// that the reader holds and that does not reach the withdrawal has taken its authority). The target's signer is read as the
/// party it signed as AT the target: the link from everything held, and only the ends in the target's own past, since a row
/// keeps its person as its author when its device is removed later. The withdrawal is its author's where the two are one
/// party. So any live device of a person takes back a row any of that person's devices signed, a later-removed one's
/// included; and a removed key's withdrawal stands only where the removal's request has it in its past or names it as
/// trusted (CC 2.6.1.7), for a row it signed before the removal as for one signed after.
///
/// One key that speaks for nobody still takes back a row it signed itself: a key two persons' lists hold, which is live,
/// unremoved and unrevoked (the Constitution's ruling of 2026-12-18). `false` where either row did not conclude. The
/// reference is `seat.withdrawal_by_author`.
pub fn withdrawal_by_author<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    w: &R::Id,
) -> bool {
    let g = &c.g;
    let Some(wi) = g.idx(w) else { return false };
    let Some(ti) = g.row(wi).target().and_then(|t| g.idx(t)) else { return false };
    if !c.concluded(wi) || !c.concluded(ti) {
        return false;
    }
    withdrawal_by_parts(c, law, spec, wi, g.row(ti).signer(), &|q| g.in_past(q, ti))
}

/// The ids of the key-end rows (an unseat, a key's revocation, the landing of a one-day eviction) among the concluded rows
/// in the past of row `at`: what a holder keeps of a row's past when it drops that past. With the row's signer it is all
/// [`withdrawal_by_author`] reads of its target's own past ([`withdrawal_by_author_kept`]). Empty where `at` is not held.
/// The reference is `seat.key_ends_before`.
pub fn key_ends_before<R: SeatRow>(c: &Concluded<'_, R>, at: &R::Id) -> BTreeSet<R::Id> {
    let g = &c.g;
    let Some(ai) = g.idx(at) else { return BTreeSet::new() };
    c.cs()
        .iter()
        .copied()
        .filter(|&q| g.in_past(q, ai) && is_key_end(g, g.row(q)))
        .map(|q| g.row(q).id().clone())
        .collect()
}

/// [`withdrawal_by_author`] for a target whose own past the reader no longer holds (it dropped that past, or holds the
/// target itself no more): the target's signer and the ids of the key-end rows its past held are the caller's, kept from
/// while it held that past ([`key_ends_before`], asked of the target, or of each row it dropped and gathered along the
/// target's held past). The links are read from everything held, as there; the ends are read from `ends` in place of the
/// target's past, so the answer is the one the full reading gives. The key-end rows named must be among the rows of `c`:
/// one that is not held is not read.
///
/// A caller that kept nothing of a dropped past must wait and not ask: an empty set reads the target as signed with no
/// end before it, which gives a row a removed key signed after its removal to that key's person. `false` where the
/// withdrawal did not conclude. The reference is `seat.withdrawal_by_author` with `kept`.
pub fn withdrawal_by_author_kept<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    w: &R::Id,
    target_signer: &R::Key,
    ends: &BTreeSet<R::Id>,
) -> bool {
    let g = &c.g;
    let Some(wi) = g.idx(w) else { return false };
    if !c.concluded(wi) {
        return false;
    }
    withdrawal_by_parts(c, law, spec, wi, target_signer, &|q| ends.contains(g.row(q).id()))
}

/// The one body of [`withdrawal_by_author`] and [`withdrawal_by_author_kept`]: the withdrawal on concluded row `wi`
/// against a target signed by `s`, `end_before(q)` saying whether key-end row `q` is in the target's own past.
fn withdrawal_by_parts<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    wi: usize,
    s: &R::Key,
    end_before: &dyn Fn(usize) -> bool,
) -> bool {
    let g = &c.g;
    let k = g.row(wi).signer();
    let pr = author_person_at(c, wi, law, spec, k);
    // the target's signer as the party it signed as at the target: the link from everything held, the ends in its own past
    let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    let held: Vec<&R> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| !ends_of_key(&get, g.row(q), s) || end_before(q))
        .map(|q| g.row(q))
        .collect();
    let mut at_target = Persons::over(&held, law, spec, None, kv_of::<R, _>(spec));
    at_target.far = None;
    // (a target that a machine signed in its room is that key's own, whatever list names it: read at the target, where it is held)
    let itself = g.row(wi).target().and_then(|t| g.idx(t)).is_some_and(|ti| {
        let near: Vec<&R> = c.cs().iter().copied().filter(|&q| g.in_past(q, ti)).map(|q| g.row(q)).collect();
        signs_machine(&near, law, spec, g.row(ti), s)
    });
    if pr.is_some() && pr == (if itself { Some(s.clone()) } else { at_target.voice(s) }) {
        return true;
    }
    if pr.is_some() || k != s {
        return false;
    }
    // a key two persons' lists hold takes back a row it signed itself, while it is live there
    let past: Vec<&R> = c.cs().iter().copied().filter(|&q| q == wi || g.in_past(q, wi)).map(|q| g.row(q)).collect();
    let pp = Persons::over(&past, law, spec, None, kv_of::<R, _>(spec));
    let own: BTreeSet<R::Key> = pp.near.named(k).into_iter().collect();
    let two = lists_hold_two(c, law, spec, wi, k, &|_| false) || own.len() > 1;
    two && !pp.near.revoked.contains(k) && !voice_unreached(c, law, spec, wi, k, &own)
}

/// An AUTHORED act and a key on two persons' lists (CC 4.4.3.30, ruled 2026-12-17: "a roster key speaks for no party where two
/// selves' rosters hold it"): whether two persons' lists hold `k` for the act on row `at`, read from every row HELD (less
/// `skip`). A list holds `k` where `k` has a standing seat on it over the rows held; a list whose removal of `k` is in the
/// act's OWN past does not hold it for that act. A removal beside the act, or after it, frees nothing: otherwise a removal
/// arriving later would give a voice to a row that had none. A vote is not read here: it is read in its counted row's own
/// past (R3b), so that a count that concluded stays concluded. The Python twin is `seat.lists_hold_two`.
fn lists_hold_two<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
    skip: &dyn Fn(usize) -> bool,
) -> bool {
    // (a key that no two lists name is on no two lists: the cheap test first)
    lists_naming(c, law, k, skip) > 1 && lists_holding(c, law, spec, at, k, skip).named(k).len() > 1
}

/// How many persons' lists name key `k` in a row that `c` holds (less `skip`), landed or not, `k`'s own founding record among them. The reference is `seat.lists_naming`.
fn lists_naming<R: SeatRow>(c: &Concluded<'_, R>, law: &SeatLaw, k: &R::Key, skip: &dyn Fn(usize) -> bool) -> usize {
    let g = &c.g;
    let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    let mut named: BTreeSet<&R::Key> = BTreeSet::new();
    for &q in c.cs() {
        let r = g.row(q);
        if skip(q) || !(r.seat_kind() == SeatKind::Offer || r.adds().is_some()) {
            continue;
        }
        let Some(Obj::Row(o)) = r.obj() else { continue };
        if !is_self_kind(kind_of(law, &get, &Obj::Row(o.clone()))) {
            continue;
        }
        let founds = o == *r.id() && r.signer() == k;
        if founds || r.to().contains(k) {
            if let Some(f) = get(&o) {
                named.insert(f.signer());
            }
        }
    }
    named.len()
}

/// What the lists of keys say of `k` for the act on row `at`, as [`lists_hold_two`] reads them: no person for a key that ended itself.
fn lists_holding<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
    skip: &dyn Fn(usize) -> bool,
) -> Rc<PersonsCore<R>> {
    let g = &c.g;
    let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    let is_end = |r: &R| ends_of_key(&get, r, k);
    // (a key whose place on a list is a machine's is named by no person there: the persons below leave such a place out)
    // the rows of the lists alone (a list is read from its own rows, and a reading of them asks for no act's person again)
    let of_list = |r: &R| of_list(law, &get, r);
    let rows: Vec<&R> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| !skip(q) && of_list(g.row(q)) && (!is_end(g.row(q)) || g.in_past(q, at)))
        .map(|q| g.row(q))
        .collect();
    Persons::over(&rows, law, spec, None, crate::key_end::none()).near
}

/// Whether `c` holds a concluded, landed eviction of `k` from a self roster (an end of `k`'s voice, whatever row it reaches).
/// [`crate::mls::members_for_commit`] reads it over the Commit's own past: an evicted device is no leaf.
pub fn key_evicted<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, k: &R::Key) -> bool {
    !key_evictions(c, law, spec, k).is_empty()
}

/// Whether the key `k` is ended for the row `at` it signed (CC 3.3.6.4 "A device added back": "Where it keeps its key, each
/// row it signs after MUST have its new occurrence in its past, by naming under `voice` a head of the roster that seats it
/// again"): some concluded, landed eviction of `k` that `c` holds is not behind a standing return in `at`'s own past
/// (`reseated_before`: a seating that stands, in `at`'s past, with that eviction in its own past). A return beside the
/// eviction, or before a later eviction, re-seats nothing for that eviction. A row of `k` whose past names no return after
/// every eviction speaks for nobody; the eviction still ends every leaf, vouch and KeyPackage of `k` from before the return
/// (M10.5). `at` is the row's id (a vouch, a KeyPackage). [`key_evicted`] stays the answer for the whole key. The twin of
/// `seat.key_evicted_at`.
pub fn key_evicted_at<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: &R::Id,
    k: &R::Key,
) -> bool {
    key_evicted_for(c, c, law, spec, at, k)
}

/// [`key_evicted_at`] with the evictions read in `evs` (a Commit's past) and the row and its returns read in `rows` (everything
/// held): a Commit's reader holds the evictions of its own past, and the return in the row's own past. The evictions of `evs`
/// are matched to `rows` by id. The twin of `mls._evicted_for`.
pub(crate) fn key_evicted_for<R: SeatRow, S: CutSpec<R>>(
    evs: &Concluded<'_, R>,
    rows: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: &R::Id,
    k: &R::Key,
) -> bool {
    let held = key_evictions_of(evs, law, spec, k);
    let Some(ai) = rows.g.idx(at) else { return !held.is_empty() };
    held.iter().any(|e| match rows.g.idx(evs.g.row(e.0).id()) {
        Some(ej) => !reseated_before(rows, law, spec, &(ej, e.1.clone(), e.2.clone()), ai, k),
        None => true,
    })
}

/// The removals of `k` ([`key_evictions_of`]) from the lists of the persons `lists` (`None`: from every list; [`lists_at_row`]).
fn evictions_from<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    lists: Option<&BTreeSet<R::Key>>,
) -> Vec<(usize, ObjOf<R>, R::Word)> {
    let first = |o: &ObjOf<R>| match o {
        Obj::Row(f) => c.g.idx(f).map(|i| c.g.row(i).signer()),
        _ => None,
    };
    let read = |e: &(usize, ObjOf<R>, R::Word)| lists.is_none_or(|l| first(&e.1).is_some_and(|p| l.contains(p)));
    key_evictions_of(c, law, spec, k).into_iter().filter(read).collect()
}

/// Whether a concluded, landed eviction of `k` from a self roster (one of `lists`) does not reach row `at`.
fn eviction_unreached<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
    lists: Option<&BTreeSet<R::Key>>,
) -> bool {
    evictions_from(c, law, spec, k, lists)
        .iter()
        .any(|e| !end_reaches(c, e.0, at) && !reseated_before(c, law, spec, e, at, k))
}

/// Whether an eviction of `k` from a self roster (one of `lists`) is in row `at`'s own past, with no later seating of `k` there before it: an
/// acceptance of a room's seat reads only these (R3a), and one beside it takes nothing.
fn eviction_seen<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
    lists: Option<&BTreeSet<R::Key>>,
) -> bool {
    evictions_from(c, law, spec, k, lists)
        .iter()
        .any(|e| c.g.in_past(e.0, at) && !reseated_before(c, law, spec, e, at, k))
}

/// Whether a revocation of `k` (either lane) does not reach row `at`. This is the ONE place the revocation case of M10.6 is
/// read: a row of `k` its revocation does not reach is no one's, a REVOCATION of consent among them blocks as an
/// unresolved key's (C1.8c) and is not lifted by the same person's other key (a softening is pending).
fn revocation_unreached<R: SeatRow + crate::key_end::KeyEndRow>(c: &Concluded<'_, R>, at: usize, k: &R::Key) -> bool {
    key_revocations(c, k).into_iter().any(|e| !end_reaches(c, e, at))
}

/// Whether a concluded row of `c` may be an end of key `k` (a cheap question asked before a reading is rebuilt over fewer rows): an unseat of
/// `k`, its revocation, or any landing of a removal.
pub(crate) fn names_key_end<R: SeatRow>(c: &Concluded<'_, R>, k: &R::Key) -> bool {
    c.cs().iter().map(|&q| c.g.row(q)).any(|r| {
        is_key_end(&c.g, r)
            && (r.landing().is_some()
                || r.key_revocation() == Some(k)
                || r.seat_kind() == SeatKind::Unseat && r.to().contains(k))
    })
}

/// The concluded evictions of `k` from a self roster that have landed (the set [`evicted_from`] reads): an unseat of `k`
/// over a self roster's founding row, in the roster's own scope; a counted one only where it stands at the reading
/// ([`quorum_standing`]).
pub(crate) fn key_evictions<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
) -> Vec<usize> {
    key_evictions_of(c, law, spec, k).into_iter().map(|e| e.0).collect()
}

/// [`key_evictions`], each with the roster it ends the seat on (its object and scope): a counted eviction's own, a landed
/// one's from its proposal.
pub(crate) fn key_evictions_of<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
) -> Vec<(usize, ObjOf<R>, R::Word)> {
    let landed = landed_evictions_of(c, law, spec).into_iter().filter(|l| {
        l.target == *k && matches!(&l.obj, Obj::Row(g) if c.g.idx(g).is_some_and(|gi| self_founding(law, c.g.row(gi))))
    });
    let landed: Vec<(usize, ObjOf<R>, R::Word)> = landed.map(|l| (l.at, l.obj, l.scope)).collect();
    landed
        .into_iter()
        .chain(c.cs().iter().copied().filter_map(|e| {
            let er = c.g.row(e);
            let ok = er.seat_kind() == SeatKind::Unseat
                && er.to().contains(k)
                && matches!(er.obj(), Some(Obj::Row(g)) if c.g.idx(&g).is_some_and(|gi| {
                    let gr = c.g.row(gi);
                    self_founding(law, gr) && gr.scope() == er.scope()
                }))
                && (!self_roster_change(er) || Quorum::Landed == quorum_standing(c, law, spec, None, e));
            ok.then(|| Some((e, er.obj()?, er.scope()?.clone()))).flatten()
        }))
        .filter(|(e, obj, _)| list_had(c, law, spec, *e, obj, k))
        .collect()
}

/// The list `obj`, which removal `e` is over, HAD key `k`: `k` took a place on it by a row that does not come after `e`. "The roster that seats it revokes it by its
/// count" (CC 2.4.1.1, "Three may revoke a key, and no other"). So a list that never had a key ends nothing of it, whatever that list's own count says: not its
/// word, not its leaf in a call group, and not what it owns. An addition beside the removal is one the removal ends, and a place that a rotation hands on is one the
/// list gave (its void of a rotation ends the key that was rotated into). The reference is `seat.list_had`.
fn list_had<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    e: usize,
    obj: &ObjOf<R>,
    k: &R::Key,
) -> bool {
    let g = &c.g;
    let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    let Obj::Row(f) = obj else { return false };
    let Some(first) = get(f).map(|f| f.signer()) else { return false };
    if first == k {
        return true;
    }
    let before = || c.cs().iter().copied().filter(|&q| q != e && !g.in_past(e, q)).map(|q| g.row(q));
    let rows: Vec<&R> = before().filter(|q| of_list(law, &get, *q)).collect();
    // (the key itself, and each key it was rotated from)
    let mut seen: BTreeSet<&R::Key> = BTreeSet::new();
    let mut todo = alloc::vec![k];
    while let Some(j) = todo.pop() {
        if seated_ever(&rows, law, spec, first, j, None) {
            return true;
        }
        seen.insert(j);
        todo.extend(
            before().filter_map(|q| q.rotates()).filter(|(old, new)| *new == j && !seen.contains(old)).map(|x| x.0),
        );
    }
    false
}

/// The person `person`'s own list SEATED key `k` among `rows`, with its consent, whatever has ended its place since (no end of `k` is read, [`ends_of_key`], and no
/// withdrawal), or `k` is the first key: a key that was only offered is none. The reference is `seat.seated_ever`.
pub(crate) fn seated_ever<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    law: &SeatLaw,
    spec: &S,
    person: &R::Key,
    k: &R::Key,
    cache: Option<&MembersAt<R>>,
) -> bool {
    if k == person {
        return true;
    }
    // (the cheap test first: some row there names the key)
    if !rows.iter().any(|q| q.to().contains(k) || q.adds().is_some_and(|a| a.contains(k))) {
        return false;
    }
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let get = |i: &R::Id| by.get(i).copied();
    let read: Vec<&R> = rows
        .iter()
        .copied()
        .filter(|q| !is_election(law, *q) && q.seat_kind() != SeatKind::Withdraw && !ends_of_key(&get, *q, k))
        .collect();
    let sub = concluded_in(spec.order(), read.iter().copied());
    let seats = Seats::build(&sub, law, spec, None, None, cache);
    read.iter().filter(|g| g.signer() == person && self_founding(law, **g)).any(|g| {
        let o = Obj::Row(g.id().clone());
        g.scope().is_some_and(|sc| seats.holders(sc.as_ref(), &o, None).contains(k))
    })
}

/// A later occurrence seats key `k` again for row `at` after eviction `e` (CC 2.6.1.7: "A later occurrence of the identity
/// that binds the key, in the row's own past, seats it for that row"): a concluded row seating `k` over `e`'s roster in its
/// scope (a counted offer that stands, or a lone addition that landed, at its landing), in `at`'s own past, with `e` in its
/// own past. Each eviction is judged alone: one that comes after the occurrence still ends the key.
/// The first key of a person's list (D9): the founding row's signer; for a voice's list of room keys, its first key. A removed
/// first key is never added back: its device comes back with a new key.
pub(crate) fn first_key_of<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    obj: &ObjOf<R>,
) -> Option<R::Key> {
    let Obj::Row(i) = obj else { return None };
    let f = get(i)?;
    match kind_of(law, get, obj) {
        Some(CommunityKind::SelfRoster) => Some(f.signer().clone()),
        Some(CommunityKind::Voice) => f.to().first().cloned(),
        _ => None,
    }
}

pub(crate) fn reseated_before<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    e: &(usize, ObjOf<R>, R::Word),
    at: usize,
    k: &R::Key,
) -> bool {
    let g = &c.g;
    let (ei, obj, sc) = e;
    // every founding record of one key is one head: a bind over either record seats the key again after an eviction over either
    let hm = head_map(law, c.cs().iter().map(|&i| g.row(i)));
    let obj = &alias_obj(&hm, obj.clone());
    // D9: the list's first key is never added back
    if first_key_of::<R>(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), obj).as_ref() == Some(k) {
        return false;
    }
    let counted = c.cs().iter().copied().filter(|&q| {
        let qr = g.row(q);
        qr.seat_kind() == SeatKind::Offer
            && qr.to().contains(k)
            && qr.obj().map(|x| alias_obj(&hm, x)).as_ref() == Some(obj)
            && qr.scope().is_some_and(|x| x.as_ref() == sc.as_ref())
            && (!self_roster_change(qr) || Quorum::Landed == quorum_standing(c, law, spec, None, q))
    });
    let cut = Cut::new(c, spec);
    let lone: Vec<usize> = landed_windows(c, law, spec, &BTreeSet::new(), &|i| cut.counts(i))
        .into_iter()
        .filter(|w| {
            let p = g.row(w.opener);
            alias_obj(&hm, w.obj.clone()) == *obj
                && w.scope.as_ref() == sc.as_ref()
                && p.adds().is_some_and(|ks| ks.contains(k))
                && (p.signer() == k || p.cosigners().contains(k))
        })
        .map(|w| w.at)
        .collect();
    counted.chain(lone).any(|q| (q == at || g.in_past(q, at)) && g.in_past(*ei, q))
}

/// The concluded revocations of `k`, either lane: a key-lane revocation, a concluded registered self-unseat
/// ([`crate::key_end::key_ends`] filtered as [`crate::key_end::revoked_at`] reads them).
fn key_revocations<R: SeatRow + crate::key_end::KeyEndRow>(c: &Concluded<'_, R>, k: &R::Key) -> Vec<usize> {
    crate::key_end::key_ends(c, k, &BTreeSet::new())
        .into_iter()
        .map(|(e, _)| e)
        .filter(|&e| {
            let r = c.g.row(e);
            r.revocation().is_some() || registered_self_unseat(r, k)
        })
        .collect()
}

/// End `e` reaches row `at`: `at` is `e` itself or among the ancestors of its request, or `e` names it in `trusted_through` or names a row
/// that has it in its past (the `prev` chain puts the rest of a series in the end's past).
fn end_reaches<R: SeatRow>(c: &Concluded<'_, R>, e: usize, at: usize) -> bool {
    let er = c.g.row(e);
    // the request of a one-day removal is its proposal: the waiting row and the landing add nothing (R3: what a removal
    // reaches is measured from its request, not from its landing)
    let q = er.landing().and_then(|(op, _)| c.g.idx(op)).map(|p| c.g.row(p)).unwrap_or(er);
    // the rows an end holds good are its own `trusted_through`; a lone-path landing carries no such field (it has no
    // other role than stating the outcome), so for it they are the PROPOSAL's
    end_reaches_body(c.g.row(at).id(), er, q, holds_good(c, e), &|a, b| match (c.g.idx(a), c.g.idx(b)) {
        (Some(a), Some(b)) => c.g.in_past(a, b),
        _ => false,
    })
}

/// The one body of "end `e` reaches row `at`" (R3 of PERSONS_AND_DEVICES.md), for a reader with a [`Concluded`] and for a
/// rule that has only a past: `at` is the end or its request, or is in the past of the request, or the request names it
/// (`good`, its `trusted_through`) or a row that has it in its past. The Python twin is `seat.end_reaches_in`.
pub(crate) fn end_reaches_body<R: SeatRow>(
    at: &R::Id,
    e: &R,
    request: &R,
    good: &[R::Id],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
) -> bool {
    at == e.id() || at == request.id() || past(at, request.id()) || good.iter().any(|t| t == at || past(at, t))
}

/// A person's live keys over the concluded set `c`, with no instant: the inverse of [`persons_of`]. The keys of the
/// self rosters founded by the person's genesis key `person` (live seats of each in its own scope, as
/// [`person_at`] reads them) that count as that person ([`Persons`]: a key of two persons, an agent's key, a key
/// that revoked itself are none of its keys), and the genesis key itself while it counts as itself. A person whose
/// genesis key revoked itself keeps its other live keys. With `audience::audiences` and [`nodes_of`] it gives the keys a row
/// reaches: the node set = audiences ∘ person_keys ∘ nodes_of (ADOPTING.md). The reference is `seat.person_keys`.
pub fn person_keys<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    person: &R::Key,
) -> BTreeSet<R::Key> {
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let pp = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    let mut cand: BTreeSet<R::Key> =
        pp.near.rosters.iter().filter(|(_, gs)| gs.contains(person)).map(|(k, _)| k.clone()).collect();
    cand.insert(person.clone());
    // a key that revoked itself is no live key, in either lane and whether or not the caller passes a key view
    // ([`crate::key_end::revoked_at`], as [`nodes_of`] and [`live_owner`] read it)
    cand.into_iter()
        .filter(|k| pp.voice(k).as_ref() == Some(person) && !crate::key_end::revoked_at(c, k, None))
        .collect()
}

/// The node keys `owner` owns over the concluded set `c`, with no instant: the inverse of a node's owner-binding.
/// The inverse of the one owner reading, [`Seats::owner`]: every key object whose owner is `owner` (a key holds the
/// owner seat only by its own signature or acceptance; the binding's withdrawal or the owner seat's unseat ends it;
/// two live owners is none; a re-binding ends the binding before it), where neither the node key nor the owner
/// revoked itself ([`crate::key_end::revoked_at`], the one revocation reading, with no instant).
/// Which keys are nodes is the key records' (the caller's: `identity_type` `node`). The reference is
/// `seat.nodes_of`.
pub fn nodes_of<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    owner: &R::Key,
) -> BTreeSet<R::Key> {
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    if !person_live(c, law, spec, owner, None) {
        return BTreeSet::new();
    }
    let seats = Seats::new(c, law, spec, None);
    let objs: BTreeSet<R::Key> = rows
        .iter()
        .filter(|q| q.seat_kind() == SeatKind::Offer && q.scope().is_some_and(|s| s.as_ref() == "owner"))
        .filter_map(|q| match q.obj() {
            Some(Obj::Key(k)) => Some(k),
            _ => None,
        })
        .collect();
    // the inverse of the one owner reading ([`Seats::owner`]: two live owners is none, a re-binding ends the
    // binding before it), read through the one function [`live_owner`] reads
    objs.into_iter()
        .filter(|n| live_owner_rows(c, law, spec, &seats, n, None, None).map(|x| x.0).as_ref() == Some(owner))
        .collect()
}

/// Every key that ever owned `node` by an owner-binding over the concluded set `c`, with no instant: the owner each
/// concluded binding of `node` names, read as [`Seats::owner`] reads a binding's owner (its [`SeatRow::author`], where its
/// owner statement is the author's or a key of the author's person in the binding's own past), whether the binding is
/// live or ended (withdrawn, re-bound, revoked by its owner, past its term). No end, no person gate and no instant is
/// read: a link once made stays. The one-step link (i) of [`linked_keys`]. The reference is `seat.owners_ever`.
pub fn owners_ever<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
) -> BTreeSet<R::Key> {
    let seats = Seats::new(c, law, spec, None);
    let o: ObjOf<R> = Obj::Key(node.clone());
    let mut out = BTreeSet::new();
    for &q in c.cs() {
        let r = c.g.row(q);
        if !binding_row(r) || r.obj().as_ref() != Some(&o) {
            continue;
        }
        for kid in r.to().iter().filter(|k| signed_by(r, k)) {
            out.extend(seats.binding_author(r.id(), kid));
        }
    }
    out
}

/// Every key that `key` ever owned by an owner-binding over the concluded set `c`, with no instant: the inverse of
/// [`owners_ever`] (the object of each concluded binding one of whose owners, read as [`owners_ever`] reads them, is
/// `key`), whether the binding is live or ended. The one-step link (iv) of [`linked_keys`]: an identity is announced
/// where one of its nodes is (CC 5.4.6 "An announcement is a binding"), so the walk reaches the nodes a key bound. The
/// reference is `seat.owned_ever`.
fn owned_ever<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    key: &R::Key,
) -> BTreeSet<R::Key> {
    let seats = Seats::new(c, law, spec, None);
    let mut out = BTreeSet::new();
    for &q in c.cs() {
        let r = c.g.row(q);
        if !binding_row(r) {
            continue;
        }
        let Some(Obj::Key(n)) = r.obj() else { continue };
        if out.contains(&n) {
            continue;
        }
        if r.to().iter().filter(|k| signed_by(r, k)).any(|kid| seats.binding_author(r.id(), kid).as_ref() == Some(key))
        {
            out.insert(n);
        }
    }
    out
}

/// The lists that ever had each key over the concluded set `c`, by founding row: each key's places read with no end of its own ([`rosters_less_ends`]) and no withdrawal.
pub(crate) fn rosters_ever<'a, R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
) -> BTreeMap<R::Key, Vec<&'a R>> {
    let rows: Vec<&'a R> = c.cs().iter().map(|&q| c.g.row(q)).filter(|r| r.seat_kind() != SeatKind::Withdraw).collect();
    rosters_less_ends(&rows, law, spec, &|_| false).0
}

/// Every key seated, ever, in a self roster that `key` was ever seated in, over the concluded set `c`: the rosters read
/// with no end (no eviction, withdrawal or revocation), so an evicted key stays a mate. The one-step link (ii) of
/// [`linked_keys`]. The reference is `seat.roster_mates`.
fn roster_mates<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    key: &R::Key,
) -> BTreeSet<R::Key> {
    let rosters = rosters_ever(c, law, spec);
    let Some(mine) = rosters.get(key) else { return BTreeSet::new() };
    rosters
        .iter()
        .filter(|(_, gs)| gs.iter().any(|g| mine.iter().any(|m| m.id() == g.id())))
        .map(|(k, _)| k.clone())
        .collect()
}

/// The keys one step from `key` over the concluded set `c`, the links by which an identity is announced (CC 5.4.6: "a
/// fresh user key and node key with no self roster shared with, and no row linking it to, any announced identity of the
/// person"): (i) its owners by an owner-binding, live or ended ([`owners_ever`]); (ii) every key of a self roster it is
/// or was seated in, evicted keys included; (iii) every key of the person the key records put it in ([`Persons`],
/// [`person_keys`], and the person's own key); (iv) every key it owns or owned by an owner-binding, the inverse of (i),
/// so a node reaches its owner, the owner's person, and every node any key of that person bound. A statement signed
/// under two keys is no link. Hand it to [`crate::route::linked_bound`], which follows it to its end. The reference is
/// `seat.linked_keys`.
pub fn linked_keys<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    key: &R::Key,
) -> BTreeSet<R::Key> {
    let mut out = owners_ever(c, law, spec, key);
    out.extend(roster_mates(c, law, spec, key));
    out.extend(owned_ever(c, law, spec, key));
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let pp = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    if let Some(p) = pp.voice(key) {
        out.extend(person_keys(c, law, spec, &p));
        out.insert(p);
    }
    out.remove(key);
    out
}

/// Every key ever seated in a self roster founded by the person's genesis key `person` over the concluded set `c`, and the
/// genesis key itself: the rosters read with no end (no eviction, withdrawal or revocation), so a key since removed stays
/// one. For delivery only (who a removal is owed to, [`nodes_ever_of`]): no count, seat or ownership answer reads it.
/// The reference is `seat.person_keys_ever`.
pub fn person_keys_ever<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    person: &R::Key,
) -> BTreeSet<R::Key> {
    let rosters = rosters_ever(c, law, spec);
    let mut out: BTreeSet<R::Key> =
        rosters.iter().filter(|(_, gs)| gs.iter().any(|g| g.signer() == person)).map(|(k, _)| k.clone()).collect();
    out.insert(person.clone());
    out
}

/// The node keys a key of the person `person` ever bound over the concluded set `c`, live binding or withdrawn: every node
/// with a concluded owner-binding that carries the node's own signature and whose author is a key of the person ever
/// ([`person_keys_ever`], a key since removed included), except a node that now has a live owner ([`live_owner`]) who is no
/// key of the person (it was sold and bound anew; a binding the node never signed is no live binding). Read from the bindings presented, whatever their end. For delivery only
/// (who a removal is owed to, [`crate::audience::audiences_owing`]): no count, seat or ownership answer reads it. Beside
/// [`nodes_of`], which reads the live binding. The reference is `seat.nodes_ever_of`.
pub fn nodes_ever_of<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    person: &R::Key,
) -> BTreeSet<R::Key> {
    let keys = person_keys_ever(c, law, spec, person);
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let objs: BTreeSet<R::Key> = rows
        .iter()
        .filter(|q| q.seat_kind() == SeatKind::Offer && q.scope().is_some_and(|s| s.as_ref() == "owner"))
        .filter_map(|q| match q.obj() {
            Some(Obj::Key(k)) => Some(k),
            _ => None,
        })
        .collect();
    objs.into_iter()
        .filter(|n| {
            let o: ObjOf<R> = Obj::Key(n.clone());
            let mine = rows.iter().copied().any(|r| {
                binding_row(r)
                    && r.obj().as_ref() == Some(&o)
                    && signed_by(r, n)
                    // both the author and the key that states the binding are keys of the person, ever: a removal since
                    // ends the binding's authority, never who the rows are owed to
                    && r.author().is_some_and(|a| keys.contains(a))
                    && r.to().iter().any(|k| keys.contains(k) && signed_by(r, k))
            });
            mine && live_owner(c, law, spec, n).is_none_or(|o| keys.contains(&o))
        })
        .collect()
}

/// Which rows of `person`'s device list a peer is owed (D10 of PERSONS_AND_DEVICES.md; one device list per person, placed at
/// `self`), over the concluded set `c`. `received`: the ids of that person's device-signed rows the peer may receive. The
/// ids owed: the founding row of each self roster the person's own key founded; every change of the list that is in force
/// (landed by its count, [`quorum_standing`], or by a one-day window or separate answers whose landing stands,
/// `landed_windows`) with its request, waiting rows, standing landings, every answer over it whenever it arrived (an
/// objection after the landing too) and the withdrawals of those answers; the key records of the keys those name and the
/// own revocation of every key the list ever held; and a row of the list that a returned waiting row or landing cites
/// (`cites`), in force or not, with what it rests on. A request still open, refused or undone is left out, and so is a cited
/// row that is no row of the list (a private one). Nothing is owed where `received` holds no row signed by a key of the
/// person. The caller MUST present every row of the person with its instant: a waiting row's citation is a reference only
/// where the cited rows have instants, and every OTHER row of the target with none then counts as a sign of life (D3; the cited
/// row itself never does), so a key record that is not cited and has no instant stops a one-day removal
/// (check_device_list.py, "key record without an instant"). For delivery only: no count, seat or ownership answer reads it; no
/// node's address row,
/// nothing of a private room's list. The reference is `seat.device_list_owed`.
pub fn device_list_owed<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    person: &R::Key,
    received: &[R::Id],
) -> BTreeSet<R::Id>
where
    R: SeatRow + crate::key_end::KeyEndRow + crate::window::WindowRow,
    S: CutSpec<R>,
{
    use crate::window::WinKind;
    let g = &c.g;
    let get = |i: &R::Id| g.idx(i).map(|x| g.row(x));
    let all: Vec<&R> = c.cs().iter().map(|&i| g.row(i)).collect();
    let selves: BTreeSet<R::Id> = all
        .iter()
        .copied()
        .filter(|r| {
            r.seat_kind() == SeatKind::Offer
                && founding(*r)
                && r.signer() == person
                && kind_of(law, &get, &Obj::Row(r.id().clone())) == Some(CommunityKind::SelfRoster)
        })
        .map(|r| r.id().clone())
        .collect();
    if selves.is_empty() {
        return BTreeSet::new();
    }
    let ever = person_keys_ever(c, law, spec, person);
    let signed_by_person = |r: &R| core::iter::once(r.signer()).chain(r.cosigners().iter()).any(|k| ever.contains(k));
    if !received.iter().filter_map(&get).any(signed_by_person) {
        return BTreeSet::new();
    }
    let on = |r: &R| matches!(r.obj(), Some(Obj::Row(o)) if selves.contains(&o));
    fn host<R: SeatRow>(x: &R) -> Option<&R::Id> {
        x.of().or_else(|| x.landing().map(|l| l.0))
    }
    let mut out: BTreeSet<R::Id> = selves.clone();
    let mut packages: Vec<(&R, Vec<&R>)> = Vec::new();
    for (&i, r) in c.cs().iter().zip(all.iter().copied()) {
        if on(r) && self_roster_change(r) && quorum_standing(c, law, spec, None, i) == Quorum::Landed {
            packages.push((r, Vec::new()));
        }
    }
    let cut = Cut::new(c, spec);
    for lw in landed_windows(c, law, spec, &BTreeSet::new(), &|j| cut.counts(j)) {
        if matches!(&lw.obj, Obj::Row(o) if selves.contains(o)) {
            packages.push((g.row(lw.opener), alloc::vec![g.row(lw.at)]));
        }
    }
    // what a change rests on: its request, waiting rows, landings given, every answer over it, and those answers' withdrawals
    let rest = |out: &mut BTreeSet<R::Id>, p: &R, landings: &[&R]| {
        out.insert(p.id().clone());
        for x in all.iter().copied() {
            let over = host(x) == Some(p.id());
            let wk = x.win_kind();
            if over && wk == Some(WinKind::Receipt) {
                out.insert(x.id().clone());
            }
            if (over && wk == Some(WinKind::Answer))
                || (x.seat_kind() == SeatKind::Answer && x.answers() == Some(p.id()))
            {
                out.insert(x.id().clone());
            }
        }
        out.extend(landings.iter().map(|l| l.id().clone()));
        for w in all.iter().copied().filter(|w| w.seat_kind() == SeatKind::Withdraw) {
            if w.target().is_some_and(|t| out.contains(t)) {
                out.insert(w.id().clone());
            }
        }
    };
    for (p, landings) in &packages {
        rest(&mut out, p, landings);
    }
    // a returned waiting row or landing that cites a row of the list: that row, in force or not, and what it rests on
    let returned: Vec<&R> = all
        .iter()
        .copied()
        .filter(|r| out.contains(r.id()) && matches!(r.win_kind(), Some(WinKind::Receipt | WinKind::Landing)))
        .collect();
    for r in returned {
        for cid in r.cites() {
            let Some(x) = get(cid) else { continue };
            if out.contains(cid) {
                continue;
            }
            let part = matches!(x.win_kind(), Some(WinKind::Receipt | WinKind::Landing | WinKind::Answer));
            let top = if part { host(x).and_then(&get) } else { Some(x) };
            let Some(top) = top else { continue };
            if !on(top) {
                continue;
            }
            rest(&mut out, top, &[]);
            out.insert(cid.clone());
        }
    }
    // each key the list ever held: its own revocation (either lane)
    for k in &ever {
        for (e, _) in crate::key_end::key_ends(c, k, &BTreeSet::new()) {
            if g.row(e).revocation().is_some() {
                out.insert(g.row(e).id().clone());
            }
        }
    }
    // the key records of the keys the returned rows name or are signed by
    let mut keys: BTreeSet<R::Key> = BTreeSet::new();
    for r in all.iter().copied().filter(|r| out.contains(r.id())) {
        keys.insert(r.signer().clone());
        keys.extend(r.to().iter().cloned());
        keys.extend(r.evicts().cloned());
    }
    for r in all.iter() {
        if r.seat_kind() == SeatKind::Offer
            && r.scope().is_some_and(|s| s.as_ref() == "registered")
            && matches!(r.obj(), Some(Obj::Key(ref k)) if k == r.signer() && keys.contains(k))
        {
            out.insert(r.id().clone());
        }
    }
    out
}

/// The rows the next change of the list `obj` must name (PERSONS_AND_DEVICES.md D14b; a row is judged by its own past):
/// `(heads, cites)`. HEADS: the list's newest places (the tips, [`Seats::tips`]; the landing of a one-day change is its tip),
/// every change in force that another does not have in its past being a tip. CITES: every answer through which a change in
/// their past landed (a counted change's assents, [`quorum_standing`] landed) that is not itself in the past of those tips: a
/// yes that landed a change is needed because a later row that names only the head is judged by its own past and would count
/// the change without it. A one-day change's landing names its answers, so they are in its past. `removing`: the keys the
/// change drafted removes (empty for an addition or any other change). A removal names no change that a key it removes landed
/// ALONE (by the one-day path), and none built on one: named as a head it would put the removed key's own additions into the
/// count against it. The caller of such a removal sees the newest places BEFORE those changes, and the answers behind them; the
/// changes built on a one-day addition of the removed key are not in its past, so they are not in force in the removal's own
/// reading, whoever approved them.
///
/// `own`: the key that writes the row. A change of the list that is void for it (D7b: one key carried it alone, beside a
/// change `own` signed or acknowledged) is not named, nor one built on it: named as a head it would be in the count of the new
/// row. One case names it all the same: the removal of the very key it added. Remove one key at a time, the key that signed
/// first. With `own` `None` every reader's list is read. For the caller that writes the row: no count reads it. CITES holds as well
/// every first record of the list that is held and is not in the past of those tips: a list with several first records is read from
/// them all, so the new change names them all (`KEY_KIND.md` 5d). The reference is `seat.next_change_names`.
pub fn next_change_names<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    removing: &[R::Key],
    own: Option<&R::Key>,
) -> (BTreeSet<R::Id>, BTreeSet<R::Id>)
where
    R: SeatRow,
    S: CutSpec<R>,
{
    let g = &c.g;
    let seats = Seats::new(c, law, spec, None);
    // every first record of one key is the one head of its list ([`head_map`]): the list is asked by any of them, and a row over any
    // of them is a row of the list
    let obj = &seats.al(obj);
    let over_list = |i: usize| g.row(i).obj().map(|x| seats.al(&x)).as_ref() == Some(obj);
    let mut skip: BTreeSet<usize> = BTreeSet::new();
    if !removing.is_empty() {
        // the one-day changes a removed key landed alone: their landings and requests
        let bad: BTreeSet<usize> = seats
            .lone_tips
            .iter()
            .filter(|(_, ob)| ob == obj)
            .filter_map(|(l, _)| {
                let (op, _) = g.row(*l).landing()?;
                let o = g.idx(op)?;
                removing.contains(g.row(o).signer()).then_some([*l, o])
            })
            .flatten()
            .collect();
        if !bad.is_empty() {
            // and everything built on one
            skip =
                c.cs().iter().copied().filter(|&i| bad.contains(&i) || bad.iter().any(|&b| g.in_past(b, i))).collect();
        }
    }
    if own.is_some() {
        let mine = Seats::new(c, law, spec, own);
        // a change that added a key the row removes is named, void for the writer or not
        let adds = |i: usize| {
            let r = g.row(i);
            r.seat_kind() != SeatKind::Unseat && r.to().iter().any(|k| removing.contains(k))
        };
        skip.extend(mine.stale.iter().copied().filter(|&i| over_list(i) && !adds(i)));
        skip.extend(
            seats
                .lone_tips
                .iter()
                .filter(|t| t.1 == *obj && !mine.lone_tips.contains(t))
                .filter(|(l, _)| !g.row(*l).landing().and_then(|(op, _)| g.idx(op)).is_some_and(&adds))
                .map(|(l, _)| *l),
        );
    }
    let tips = seats.tips_skipping(obj, &skip);
    let in_past = |i: usize| tips.iter().any(|&t| i == t || g.in_past(i, t));
    let heads: BTreeSet<R::Id> = tips.iter().map(|&t| g.row(t).id().clone()).collect();
    let mut cites: BTreeSet<R::Id> = BTreeSet::new();
    for &i in c.cs() {
        let r = g.row(i);
        if !over_list(i) || !in_past(i) || !self_roster_change(r) {
            continue;
        }
        if quorum_standing(c, law, spec, None, i) != Quorum::Landed {
            continue;
        }
        for &j in c.cs() {
            let a = g.row(j);
            if a.seat_kind() == SeatKind::Answer
                && a.answers() == Some(r.id())
                && a.says().is_some_and(|w| matches!(w.as_ref(), "assent" | "approve"))
                && !in_past(j)
            {
                cites.insert(a.id().clone());
            }
        }
    }
    // every first record of the list that is held and is not in the past of those tips (`KEY_KIND.md` 5d): the new change is read by
    // its own past, and the first key's place on the list from the first records that past holds. With all of them named it reads
    // the list as this reader does, whichever first record the tips' own pasts hold and whichever has the lesser id: so whoever
    // holds a first key cannot stop the list's next change by signing a further first record that says `agent`
    if let Obj::Row(gid) = obj {
        if let Some(family) = g.idx(gid).and_then(|i| founding_family(law, g.row(i))) {
            for &i in c.cs() {
                if !in_past(i) && founding_family(law, g.row(i)).as_ref() == Some(&family) {
                    cites.insert(g.row(i).id().clone());
                }
            }
        }
    }
    (heads, cites)
}

/// A host that remembers an answer that read a node's owner (a refusal, a declined pull) asks again for that node when a voice of its
/// owner binding is stored; a binding the node has not cosigned is held, in force for nobody, and starts no wait.
///
/// The live owner of key `node` over the concluded set `c`, with no instant: the one owner reading, [`Seats::owner`],
/// as [`nodes_of`] reads it, of which it is the inverse (`n` is in `nodes_of(c, law, spec, o)` exactly when
/// `live_owner(c, law, spec, n)` is `Some(o)`). `None` where no `owner` offer is over the key, where the node key or
/// its owner revoked itself, or where there is no one owner (two live owners; a withdrawn or unseated binding; an
/// unaccepted re-binding, a binding the owner revoked: CC 2.4.1.1 "Who may revoke a key", #114; the node key itself
/// stays live). It is the `owner` [`crate::audience::receives`] takes: pass this, never [`Seats::owner`]
/// alone, which reads no revocation. Revocation is [`crate::key_end::revoked_at`], with no instant. The reference is
/// `seat.live_owner`.
pub fn live_owner<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
) -> Option<R::Key> {
    binding_of(c, law, spec, node, None, None, &|_, _| true, None).map(|x| x.0)
}

/// The owner of key `node` IN ROOM `room` (OWNERS.md rule 2: "a binding under a room key is read in its room alone and is no
/// owner anywhere else, whatever key it names"): [`live_owner`] over the bindings whose owner is a room key of a voice of that
/// room. Bindings in other rooms and by persons are not read; two voices of one room are none; the re-binding rule runs within
/// the class (a person's later binding never replaces a room key's, and the reverse). A voice whose founding record states no
/// room ([`SeatRow::room`]) is no room asked here: [`live_owner_in_unstated`]. [`live_owner`] is the general owner and keeps its
/// answer for a key with a person's binding. The Python twin is `seat.live_owner_in`.
pub fn live_owner_in<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    room: &ObjOf<R>,
) -> Option<R::Key> {
    let want = Some(room.clone());
    binding_of(c, law, spec, node, None, Some(&want), &|_, _| true, None).map(|x| x.0)
}

/// [`live_owner_in`] over the voices whose founding record states no room: one class of its own, where two such voices are rivals.
pub fn live_owner_in_unstated<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
) -> Option<R::Key> {
    let want = None;
    binding_of(c, law, spec, node, None, Some(&want), &|_, _| true, None).map(|x| x.0)
}

/// [`live_binding`] of the owner in `room` ([`live_owner_in`]): the owner and every live binding row that seats it, or `None`.
pub fn live_binding_in<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    room: &ObjOf<R>,
) -> Option<(R::Key, BTreeSet<R::Id>)> {
    let want = Some(room.clone());
    binding_of(c, law, spec, node, None, Some(&want), &|_, _| true, None).filter(|x| !x.1.is_empty())
}

/// The live owner of `node` and every binding row that seats it over the concluded set `c`, with no instant (CC
/// 2.4.1.1: "Where one row between two keys is the whole record, as an owner-binding is, that row is the head"; CC
/// 3.4.7.3: "a same-owner refresh is idempotent"): [`live_owner`] with the rows that seat it. Several live rows of the
/// SAME owner (re-signed at room scope and at federation) are one owner, all of them returned, none picked (TEXT, and as
/// shipped: persist `owner_of`; a trace names them all in its `refs.head`); only distinct owners give no owner. `None`
/// where [`live_owner`] is `None`. The reference is `seat.live_binding`.
pub fn live_binding<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
) -> Option<(R::Key, BTreeSet<R::Id>)> {
    binding_of(c, law, spec, node, None, None, &|_, _| true, None).filter(|x| !x.1.is_empty())
}

/// The owner-binding of `node` read at each of the rows `rows` (graph indices), each in that row's OWN causal past
/// (Constitution T1, 2026-12-04; CC 2.4.1.1 rule 5: a trace counts for the owner its binding names, read in the
/// trace's own causal past): for each row, [`live_binding`] over the concluded rows in the row's past, the row itself
/// included. A row not concluded in `c` gives `None`. The reading is by causal past, never by instant: no two keys'
/// instants are compared, and a withdrawal or re-binding held in `c` but not in a row's past changes nothing for that
/// row.
///
/// WHICH owner comes from the row's own past: the binding, its withdrawal, the key ends. ONLY the person-registration
/// gate (that a registration of the owner key as a person is HELD, [`SeatRow::user_registration`]) is read from the whole
/// concluded set `c` beside each row's cut (Constitution, T1 clarification, 2026-12-04): on the wire an owner-binding
/// names no row, so the registration is never in a trace's past and every trace would read no owner. The gate reads no end
/// of anything (a revocation, eviction or withdrawal that would change the answer stays a read of the row's past), so it
/// can only move a reading from no owner to the one owner the binding names, never to another owner, never back; readers
/// holding different sets differ only as none and an answer.
///
/// Cost: one masked [`Concluded`] over a clone of the graph per row, then the one reading. The reference is
/// `seat.owner_at_rows`.
pub fn owner_at_rows<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    rows: &[usize],
) -> Vec<Option<(R::Key, BTreeSet<R::Id>)>> {
    owner_at_rows_for(c, law, spec, node, None, rows)
}

/// [`owner_at_rows`] of the owner IN `room` ([`live_owner_in`]): each row reads the owner of `node` among the room keys of
/// that room, in its own causal past. The Python twin is `seat.owner_at_rows(.., room)`.
pub fn owner_at_rows_in<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    room: &ObjOf<R>,
    rows: &[usize],
) -> Vec<Option<(R::Key, BTreeSet<R::Id>)>> {
    let want = Some(room.clone());
    owner_at_rows_for(c, law, spec, node, Some(&want), rows)
}

fn owner_at_rows_for<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    ask: Ask<'_, R>,
    rows: &[usize],
) -> Vec<Option<(R::Key, BTreeSet<R::Id>)>> {
    rows.iter()
        .map(|&i| {
            if i >= c.g.len() || !c.concluded(i) {
                return None;
            }
            let at = past_cut(c, i, true);
            // the gate beside the cut: only that the owner key's person registration is HELD is read from the whole
            // set `c`; the binding, its withdrawal, every end stay in the row's past
            binding_of(&at, law, spec, node, None, ask, &|_, _| true, Some(c)).filter(|x| !x.1.is_empty())
        })
        .collect()
}

/// The concluded rows of row `i`'s own causal past as a [`Concluded`] of their own (a row not in the past is masked out), with `i` itself
/// where `with_self`: the cut [`owner_at_rows`] reads each row in, and the refused-peer read's ([`crate::refused_peer`]).
pub(crate) fn past_cut<'a, R: SeatRow>(c: &Concluded<'a, R>, i: usize, with_self: bool) -> Concluded<'a, R> {
    let mut mask = alloc::vec![false; c.g.len()];
    for q in c.g.ancestors(i).iter() {
        mask[q] = c.concluded(q);
    }
    mask[i] = with_self;
    Concluded::with(c.g.clone(), Some(mask))
}

/// What roster a founding row founds, for the refused-peer read ([`crate::refused_peer`]): a person's own, a voice's room keys, or neither.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum RosterSort {
    /// A person's own roster of keys.
    SelfRoster,
    /// A voice's roster of room keys.
    Voice,
    /// Any other group.
    Other,
}

/// The sort of the roster founding row `g` founds ([`kind_of`]).
pub(crate) fn roster_sort<R: SeatRow>(law: &SeatLaw, c: &Concluded<'_, R>, g: &R) -> RosterSort {
    let get = |i: &R::Id| c.g.idx(i).map(|j| c.g.row(j));
    match kind_of(law, &get, &Obj::Row(g.id().clone())) {
        Some(CommunityKind::SelfRoster) => RosterSort::SelfRoster,
        Some(CommunityKind::Voice) => RosterSort::Voice,
        _ => RosterSort::Other,
    }
}

/// Every DISTINCT live owner of `node` over the concluded set `c`, sorted: the owners [`live_owner_rows`] would choose between
/// ([`live_binding_rows`]: the node key live, a binding whose statement key has not revoked itself), where [`live_owner`] answers only
/// the one owner and `None` for none or for two. `gate`: as [`binding_of`]. The refused-peer read's several-owner reading
/// (`models/causal_kernel/refused_peer.py` `_owners_at`); no person-liveness test, as the model has none there.
pub(crate) fn live_owners<'a, R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    gate: Option<&Concluded<'a, R>>,
) -> Vec<R::Key> {
    let mut seats = Seats::new(c, law, spec, None);
    if let Some(w) = gate {
        seats = seats.with_gate(w.cs().iter().map(|&q| w.g.row(q)).collect());
    }
    let mut out: Vec<R::Key> = live_binding_rows(c, &seats, node, None, None).into_iter().map(|x| x.0).collect();
    out.sort();
    out.dedup();
    out
}

/// The distinct live owners of `node` in each ROOM class (OWNERS.md; [`Seats::owner_class`]), sorted by room, `None` for the voices whose
/// founding record states none: the several-owner reading of [`live_owner_in`], which answers `None` for none and for two alike.
/// A room is listed where some binding over the node names a room key of a voice there as its owner, live or not. The refused-peer
/// read's (`models/causal_kernel/refused_peer.py` `_room_owners`).
pub(crate) fn live_owners_by_room<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
) -> Vec<(Option<ObjOf<R>>, Vec<R::Key>)> {
    let seats = Seats::new(c, law, spec, None);
    let mut rooms: BTreeSet<Option<ObjOf<R>>> = BTreeSet::new();
    for &q in c.cs() {
        let r = c.g.row(q);
        if r.seat_kind() == SeatKind::Offer
            && r.scope().is_some_and(|w| w.as_ref() == "owner")
            && r.obj() == Some(Obj::Key(node.clone()))
        {
            for k in r.to() {
                if let (true, room) = seats.binding_author(r.id(), k).map_or((false, None), |a| seats.owner_class(&a)) {
                    rooms.insert(room);
                }
            }
        }
    }
    rooms
        .into_iter()
        .map(|room| {
            let mut ks: Vec<R::Key> =
                live_binding_rows(c, &seats, node, None, Some(&room)).into_iter().map(|x| x.0).collect();
            ks.sort();
            ks.dedup();
            (room, ks)
        })
        .collect()
}

/// Why [`one_owner`] names no one owner (Constitution T1; CC 3.1.8.1: a count's traces must all name one owner).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum OwnerSplit<K> {
    /// No rows were given.
    NoRows,
    /// The first row (in the order given; its graph index) whose own causal past reads no owner. A row with no owner
    /// is named before any split of owners.
    NoOwner(usize),
    /// The first two distinct owners met, in the order of the rows given: a count spanning an owner change.
    Two(K, K),
}

/// The ONE owner every row of `rows` names for `node`, each read in its own causal past ([`owner_at_rows`]; Constitution
/// T1; CC 2.4.1.1 rule 5; CC 3.1.8.1: a people count spanning an owner change is refused). `Err(NoRows)` for no rows;
/// `Err(NoOwner(i))` for the first row whose past reads no owner; `Err(Two(a, b))` for the first two distinct owners
/// met; otherwise the one owner. By causal past, never by instant; the person-registration gate is read from the whole
/// set `c` beside each cut ([`owner_at_rows`]), so a reader without the registration reads no owner (`NoOwner`) where a
/// reader holding it reads the one. Cost as [`owner_at_rows`]. The reference is
/// `seat.one_owner`.
pub fn one_owner<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    rows: &[usize],
) -> Result<R::Key, OwnerSplit<R::Key>> {
    let got = owner_at_rows(c, law, spec, node, rows);
    if let Some(k) = got.iter().position(|x| x.is_none()) {
        return Err(OwnerSplit::NoOwner(rows[k]));
    }
    let mut one: Option<R::Key> = None;
    for (o, _) in got.into_iter().flatten() {
        match &one {
            None => one = Some(o),
            Some(a) if *a != o => return Err(OwnerSplit::Two(a.clone(), o)),
            Some(_) => {}
        }
    }
    one.ok_or(OwnerSplit::NoRows)
}

/// [`live_binding`] at the instant `t` a row states: only binding rows whose offer covers `t` ([`crate::covers_at`]).
/// The owner is read as [`live_owner`] reads it, its revocation read AT `t` ([`crate::key_end::revoked_at`]: a key
/// whose `revoked_after` is after `t` is still live at `t`); no row covering `t` is `None`.
pub fn live_binding_at<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    t: &R::Instant,
) -> Option<(R::Key, BTreeSet<R::Id>)>
where
    R: SeatRow + crate::key_end::KeyEndRow + crate::Dated<Instant = <R as crate::key_end::KeyEndRow>::T>,
    S: CutSpec<R>,
{
    binding_of(c, law, spec, node, Some(*t), None, &|seats, id| seats.offer_covers(id, t), None)
        .filter(|x| !x.1.is_empty())
}

/// The live owner of `node` and every binding row (offer) that seats it and passes `keep`: the one reading
/// [`live_owner`], [`live_binding`] and [`live_binding_at`] share.
///
/// `gate`: the whole concluded set a reader holds, where the person-registration gate of the owner reading is read
/// beside `c` ([`owner_at_rows`], T1 clarification, 2026-12-04); `None` reads it over `c`. Nothing else is read from it.
#[allow(clippy::too_many_arguments)]
fn binding_of<'a, R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    at: Option<<R as crate::key_end::KeyEndRow>::T>,
    ask: Ask<'_, R>,
    keep: &dyn Fn(&Seats<'_, '_, R, S>, &R::Id) -> bool,
    gate: Option<&Concluded<'a, R>>,
) -> Option<(R::Key, BTreeSet<R::Id>)> {
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let o: ObjOf<R> = Obj::Key(node.clone());
    if !rows.iter().any(|q| {
        q.seat_kind() == SeatKind::Offer
            && q.scope().is_some_and(|s| s.as_ref() == "owner")
            && q.obj().as_ref() == Some(&o)
    }) {
        return None;
    }
    let mut seats = Seats::new(c, law, spec, None);
    if let Some(w) = gate {
        seats = seats.with_gate(w.cs().iter().map(|&q| w.g.row(q)).collect());
    }
    let (owner, ids) = live_owner_rows(c, law, spec, &seats, node, at, ask)?;
    let ids = ids.into_iter().filter(|id| keep(&seats, id)).collect();
    Some((owner, ids))
}

/// The keys holding scope `s` over `o` that have not revoked themselves, over the concluded set `c`: [`Seats::holders`]
/// less the keys that revoked themselves ([`crate::key_end::revoked_at`], the one check [`live_owner`], [`nodes_of`]
/// and [`live_roster`] read). A holder reading alone reads no revocation; a caller that asks who holds a seat now
/// (persist's key-end holders) passes this. The reference is `seat.live_holders`.
pub fn live_holders<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    s: &str,
    o: &ObjOf<R>,
) -> BTreeSet<R::Key> {
    let mut hs = Seats::new(c, law, spec, None).holders(s, o, None);
    hs.retain(|k| !crate::key_end::revoked_at(c, k, None));
    hs
}

/// The one live roster of `room` over the concluded set `c`: [`Seats::roster`] (the `member`, [`AGENT`] and [`NODE`]
/// seats: the roster content, wraps and audience read) less the keys that revoked themselves
/// ([`crate::key_end::revoked_at`]). Whoever means "the keys on the roster now" (the copy plane's placement, a
/// room's reach) reads this and no second roster. [`members_at_row`] is the same reading at a row's own past. The
/// reference is `seat.live_roster`.
pub fn live_roster<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    room: &ObjOf<R>,
) -> BTreeSet<R::Key> {
    let mut hs = Seats::new(c, law, spec, None).roster(room);
    hs.retain(|k| !crate::key_end::revoked_at(c, k, None));
    hs
}

/// A conferral by a node's owner: the live owner and the offers that seat the delegate ([`owner_confers`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Conferral<K, I> {
    /// The live owner of the node.
    pub owner: K,
    /// The owner's offers (its `self:delegates_to` rows) that seat the caller in a scope covering the one asked; every
    /// one is named, none picked.
    pub offers: BTreeSet<I>,
}

/// Whether the live owner of `node` has conferred `scope` on `caller` (CC 2.6.1.9: "A scoped delegation seats only
/// with that statement": the owner's offer, and the delegate's own acceptance, [`Seats`] reads both). The owner is
/// [`live_binding`]'s (at `t`, [`live_binding_at`], when given); the seat is the caller's over the owner's key in a
/// scope that [`covers`] the one asked: a held `secrets` covers a wanted `secrets:reader`, never the reverse (TEXT, CC
/// 4.5.5 "Sub-scope matching is directional"; as shipped: persist `scope_covers`). An owner's delegation to its own key
/// confers nothing (pending the Constitution's ruling, Q7). `seat.owner_confers`.
pub fn owner_confers<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    caller: &R::Key,
    scope: &str,
    t: Option<&R::Instant>,
) -> Option<Conferral<R::Key, R::Id>>
where
    R: SeatRow + crate::key_end::KeyEndRow + crate::Dated<Instant = <R as crate::key_end::KeyEndRow>::T>,
    S: CutSpec<R>,
{
    let (owner, _) = match t {
        Some(t) => live_binding_at(c, law, spec, node, t),
        None => live_binding(c, law, spec, node),
    }?;
    if owner == *caller {
        return None;
    }
    let seats = Seats::new(c, law, spec, None);
    let o: ObjOf<R> = Obj::Key(owner.clone());
    let stands = match t {
        Some(t) => seats.stands_at_instant(caller, scope, &o, None, t),
        None => seats.stands(caller, scope, &o, None),
    };
    if !stands {
        return None;
    }
    let offers: BTreeSet<R::Id> = seats
        .recs()
        .iter()
        .filter(|r| r.k == *caller && r.obj == o && covers(r.scope.as_ref(), scope))
        .filter(|r| t.is_none_or(|t| seats.offer_covers(&r.offer, t)))
        .map(|r| r.offer.clone())
        .collect();
    if offers.is_empty() {
        None
    } else {
        Some(Conferral { owner, offers })
    }
}

/// The keys on `room`'s roster at the head of the held row `row` (persist item 7): the row's own [`SeatRow::head`] and
/// its concluded past, as [`members_at`] reads them. The roster is the one [`Seats::roster`] reads, as content, wraps
/// and audience read it: the `member` seats and the [`AGENT`] seats (TEXT, CC 4.5.13: "on the roster for content, wraps
/// and audience"), and, in an infrastructure community only, the [`NODE`] seats (TEXT CC 4.4.3.19, and as shipped:
/// persist `subject_within_audience` takes every key on the roster). `Err(Wait(x))` where `row` or a head it names is
/// not held. A caller plugs it into `audience::Joins::at_head` as `|room, id| members_at_row(c, law, spec, id, room)`.
/// `seat.members_at_row`.
pub fn members_at_row<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    row: &R::Id,
    room: &ObjOf<R>,
) -> Result<BTreeSet<R::Key>, crate::Wait<R::Id>> {
    let g = &c.g;
    let i = g.idx(row).ok_or_else(|| crate::Wait(row.clone()))?;
    let heads: Vec<R::Id> = g.row(i).head().to_vec();
    if let Some(h) = heads.iter().find(|h| g.idx(h).is_none()) {
        return Err(crate::Wait(h.clone()));
    }
    let p: Vec<usize> = g.ancestors(i).iter().filter(|q| c.cs().contains(q)).collect();
    Ok(roster_at_heads(c, law, spec, i, &p, room, &heads))
}

/// [`members_at_row`] for a row whose concluded past is `p` (indexes, ascending) and whose heads are `heads`, held or not yet written. `at`: a held row to stand on,
/// of which nothing is read. The reference is `seat.roster_at_heads`.
pub(crate) fn roster_at_heads<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    p: &[usize],
    room: &ObjOf<R>,
    heads: &[R::Id],
) -> BTreeSet<R::Key> {
    let g = &c.g;
    let past = Past::new(g, at, p);
    let mut out = members_at(&past, law, spec, room, heads, "member");
    out.extend(members_at(&past, law, spec, room, heads, AGENT));
    if kind_of(law, &|x: &R::Id| g.idx(x).map(|j| g.row(j)), room) == Some(CommunityKind::Infrastructure) {
        out.extend(members_at(&past, law, spec, room, heads, NODE));
    }
    // the same roster as [`live_roster`]: less the keys that revoked themselves in the row's own past
    let gone = crate::key_end::revoked_among(c, &out, p);
    out.retain(|k| !gone.contains(k));
    out
}

/// The key view a seat count passes the person map: its cut's ([`CutSpec::key_view`]), and where the cut carries
/// none, [`crate::key_end::none`] (no key lane: key-lane revocations given up), named at each call (r108).
fn kv_of<R: SeatRow, S: CutSpec<R>>(spec: &S) -> &dyn crate::key_end::KeyView<R::Id, R::Key> {
    spec.key_view().unwrap_or(crate::key_end::none())
}

/// The device links a reader holds, for a conclusion rule to read beside a row's own past (R3 of PERSONS_AND_DEVICES.md:
/// the link from a device to its person is read from whatever the reader holds, whether or not the row names it). A rule sees
/// a row's past only, so the rows are concluded twice:
///
/// 1. once as ever, with a spec whose [`CutSpec::links`] is `None`;
/// 2. then again: [`Links::of`] that result, a spec that gives those links, and the rule run through [`Links::rule`].
///
/// A link that arrives ADDS conclusions and takes none back: what concluded without links stays concluded, and any other
/// row is asked with the links beside its past. Of its past it reads everything but a CHANGE of who holds what (an offer, an
/// end, a withdrawal, a landing) that concludes by a link alone and that the row does not build on (its heads and the row it
/// acts on, and what those build on in turn): its writer may not have held the link, and the two stand as if neither had seen
/// the other. The answer is a function of the rows held, in any order.
///
/// Concluded is not in force: an act whose device was removed beside it, or one a rule bars for the same person, may have
/// concluded and have no effect. Ask the reader's function ([`act_in_force`], [`author_person_at`]) before anything that
/// can't be undone. The reference is `seat.links_of` and `seat.linked_rule`.
pub struct Links<'a, R: Row> {
    rows: Vec<&'a R>,
    ids: BTreeSet<&'a R::Id>,
    first: BTreeSet<&'a R::Id>,
    // the persons over a past and the links, per the past's rows that are no links and the keys revoked in that past
    #[allow(clippy::type_complexity)]
    kept: RefCell<BTreeMap<(Vec<R::Id>, BTreeSet<R::Key>), Rc<PersonsCore<R>>>>,
    // set while the persons are built: what they are built from reads no links
    busy: core::cell::Cell<bool>,
}

impl<'a, R: SeatRow> Links<'a, R> {
    /// The links of the set `c`, concluded without links: its concluded rows. A removal among them is read for no key it removes (an end beside a row is the reader's to
    /// read), and it stays for what the list built on it since (`rosters_less_ends`).
    pub fn of(c: &Concluded<'a, R>) -> Self {
        let held: Vec<&'a R> = c.cs().iter().map(|&i| c.g.row(i)).collect();
        let first = held.iter().map(|q| q.id()).collect();
        let mut l =
            Links { rows: Vec::new(), ids: BTreeSet::new(), first, kept: RefCell::default(), busy: Default::default() };
        l.add(held);
        l
    }

    /// These links and, beside them, concluded rows of device lists held outside the set: every row of those lists, the removals included (a removal is read for no key it
    /// removes, and a later addition names it as its head).
    pub fn with(mut self, rows: impl IntoIterator<Item = &'a R>) -> Self {
        self.add(rows);
        self
    }

    fn add(&mut self, rows: impl IntoIterator<Item = &'a R>) {
        for q in rows {
            if self.ids.insert(q.id()) {
                self.rows.push(q);
            }
        }
        self.kept.borrow_mut().clear();
    }

    /// The answer of `rule` for the row `p` is the past of, with these links: `yes` where the row concluded without them;
    /// else `rule` over the past it reads (see [`Links`]). `rule` MUST be run with a spec that gives these links.
    pub fn rule<'b, T>(&self, p: &Past<'_, 'b, R>, yes: T, rule: impl FnOnce(&Past<'_, 'b, R>) -> T) -> T
    where
        R: 'b,
    {
        let g = p.graph();
        if self.first.contains(g.row(p.index()).id()) {
            return yes;
        }
        let mut on: BTreeSet<usize> = BTreeSet::new();
        let mut todo = alloc::vec![p.index()];
        while let Some(i) = todo.pop() {
            let q = g.row(i);
            for x in q.head().iter().chain(q.target()).chain(q.of()).chain(q.landing().map(|(op, _)| op)) {
                if let Some(j) = g.idx(x).filter(|j| p.ancestors().binary_search(j).is_ok()) {
                    if on.insert(j) {
                        todo.push(j);
                    }
                }
            }
        }
        let change = |q: &R| {
            matches!(q.seat_kind(), SeatKind::Offer | SeatKind::Unseat | SeatKind::Withdraw) || q.landing().is_some()
        };
        let read: Vec<usize> = p
            .ancestors()
            .iter()
            .copied()
            .filter(|i| on.contains(i) || !change(g.row(*i)) || self.first.contains(g.row(*i).id()))
            .collect();
        rule(&Past::new(g, p.index(), &read))
    }

    /// The persons over `own` and the links, built by `build` from the link rows that are not among `own`; `None` while
    /// they are being built. `revoked`: the keys that revoked themselves among `own`.
    fn core(
        &self,
        own: &[&R],
        revoked: &BTreeSet<R::Key>,
        build: impl FnOnce(&[&R]) -> PersonsCore<R>,
    ) -> Option<Rc<PersonsCore<R>>> {
        if self.busy.get() {
            return None;
        }
        // (the links hold the ends too: which of them the past holds is part of the question)
        let by: BTreeMap<&R::Id, &R> = own.iter().map(|q| (q.id(), *q)).collect();
        let get = |i: &R::Id| by.get(i).copied();
        let part = |q: &&&R| !self.ids.contains(q.id()) || ends_key(&get, **q);
        let key = (own.iter().filter(part).map(|q| q.id().clone()).collect(), revoked.clone());
        if let Some(hit) = self.kept.borrow().get(&key) {
            return Some(hit.clone());
        }
        let have: BTreeSet<&R::Id> = own.iter().map(|q| q.id()).collect();
        let extra: Vec<&R> = self.rows.iter().copied().filter(|q| !have.contains(q.id())).collect();
        self.busy.set(true);
        let core = Rc::new(build(&extra));
        self.busy.set(false);
        self.kept.borrow_mut().insert(key, core.clone());
        Some(core)
    }
}

/// The persons a count reads over `rows` (a counted row's concluded past), ruled on CIRISConstitution#224: one voice
/// and one member per person, however many of its keys sign or are seated. A person is named by its self roster's
/// genesis key, the founding record's signer ("a voice is named by the identity reference of its first room key",
/// CC 3.1.3.2). Built once per count, and only where `rows` hold a self roster or a key's own revocation; otherwise
/// every key is its own person. A count over a self roster (or a key object) reads keys ([`Persons::keys`]).
pub struct Persons<'r, R: SeatRow> {
    // over the rows handed in: a counted row's own past
    near: Rc<PersonsCore<R>>,
    // over those rows with the device links the reader holds beside them ([`Links`]), inside a rule that is given links
    far: Option<Rc<PersonsCore<R>>>,
    keys: bool,
    // the keys a row has seated in the count's room as a machine ([`Persons::of_row`]): each signs there as itself
    seated: BTreeSet<R::Key>,
    // each signer of the row that states whom it signs as ([`SeatRow::author`], [`SeatRow::cosigner_author`]): that author, and (where it names the signer itself) whose key
    // the signer is in the row's own past
    named: BTreeMap<R::Key, (R::Key, Rc<Listed<R::Key>>)>,
    // the keys seated in the count's room that have lost their place on a list since, each with whose its seat is ([`seats_given`])
    given: BTreeMap<R::Key, R::Key>,
    _rows: core::marker::PhantomData<&'r R>,
}

/// **WHOSE A SEAT IS, IS READ AT THE ROW THAT GIVES IT**, for each key that `room` seats and to which something has happened since a list named it (it came off the list,
/// ended itself, or is named by a second list, its own first record among them):
/// 1. the key's own, where that row's past holds a first record the key signed as itself: the seat is that name's, and another person's list takes nothing from it;
/// 2. else the person's whose list gave the key its place, as that past has it, or as it was told later. No end of the key after that changes it ("it stands although the
///    key that accepted it, or signed the founding record, has ended", CC 2.6.1.7; R3a of `PERSONS_AND_DEVICES.md`), no first record the key signs beside or after
///    that, and no second list;
/// 3. else the key's own.
///
/// So taking a device off one's list adds no member to a room, and leaves nobody else a vote or a leaving there. A seat the room gives the key after the removal is the
/// key's own. `near`: what the lists say over `rows`. Empty in the common case. The reference is `seat._member_rep`.
fn seats_given<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    law: &SeatLaw,
    spec: &S,
    room: &ObjOf<R>,
    near: &PersonsCore<R>,
    kv: &dyn crate::key_end::KeyView<R::Id, R::Key>,
) -> BTreeMap<R::Key, R::Key> {
    let mut out = BTreeMap::new();
    // (the cheap test first: no list of keys; no row that could end a place on one, and no key that two lists name)
    let may_end = |q: &&R| q.seat_kind() == SeatKind::Unseat || q.landing().is_some() || q.key_revocation().is_some();
    let twice: BTreeSet<&R::Key> =
        near.rosters.iter().filter(|(k, gs)| gs.len() > 1 && near.named(k).len() > 1).map(|x| x.0).collect();
    if near.founders.is_empty() || (twice.is_empty() && !rows.iter().any(may_end)) {
        return out;
    }
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let get = |i: &R::Id| by.get(i).copied();
    let mut changed = twice;
    for e in rows.iter().copied().filter(|q| ends_key(&get, *q)) {
        let op = e.landing().and_then(|(op, _)| get(op)).unwrap_or(e);
        changed.extend(op.to().iter().chain(op.evicts()).chain(e.key_revocation()));
    }
    let gives: Vec<&R> = rows
        .iter()
        .copied()
        .filter(|q| {
            q.seat_kind() == SeatKind::Offer
                && q.obj().as_ref() == Some(room)
                && q.to().iter().any(|k| changed.contains(k))
        })
        .collect();
    let keys: BTreeSet<&R::Key> = gives.iter().flat_map(|q| q.to().iter()).filter(|k| changed.contains(*k)).collect();
    if keys.is_empty() {
        return out;
    }
    let set = concluded_in(spec.order(), rows.iter().copied());
    let g = &set.g;
    let in_past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    let past = |a: &R, b: &R| in_past(a.id(), b.id());
    // who the lists say a member's key is of, or `None` where none names it
    let listed = |rows: Vec<&R>, k: &R::Key| -> Option<R::Key> {
        let core = Persons::core_of(&rows, &[], law, spec, false, kv);
        let named = if core.revoked.contains(k) || core.machines.contains(k) { Vec::new() } else { core.named(k) };
        (!named.is_empty()).then(|| core.member(k))
    };
    for k in keys {
        // (a machine's seat is the key's own, whoever lists it: the rows that give the key a seat in a person's place are asked)
        let mine: Vec<&R> =
            gives.iter().copied().filter(|q| q.to().contains(k) && !machine_place(law, &by, &in_past, *q, k)).collect();
        if mine.is_empty() {
            continue;
        }
        // the newest row that seats it: an earlier stay is over
        let last: Vec<&R> = mine.iter().copied().filter(|s| !mine.iter().any(|q| past(s, q))).collect();
        let own = |q: &R| q.signer() == k && self_founding(law, q);
        let whose = if rows.iter().any(|q| own(q) && last.iter().any(|s| past(q, s))) {
            None
        } else {
            // the list as the row that gives the seat knows it; as it was told later, less the ends of the key that that row does not know; as it stands (a list
            // that adds the key after a removal)
            let known = last.iter().map(|s| listed(rows.iter().copied().filter(|q| past(q, s)).collect(), k));
            let told = last.iter().map(|s| {
                let read = |q: &&R| !own(q) && (!ends_of_key(&get, *q, k) || past(q, s));
                listed(rows.iter().copied().filter(read).collect(), k)
            });
            let stands = core::iter::once_with(|| listed(rows.iter().copied().filter(|q| !own(q)).collect(), k));
            known.chain(told).chain(stands).flatten().next()
        };
        out.insert(k.clone(), whose.unwrap_or_else(|| k.clone()));
    }
    out
}

impl<'r, R: SeatRow + 'r> Persons<'r, R> {
    /// The persons over `rows` for a count over `obj` (`None`: no object read).
    pub fn over<S: CutSpec<R>>(
        rows: &[&'r R],
        law: &SeatLaw,
        spec: &S,
        obj: Option<&ObjOf<R>>,
        kv: &dyn crate::key_end::KeyView<R::Id, R::Key>,
    ) -> Self {
        Self::over_in(rows, law, spec, obj, kv, None)
    }

    /// [`Persons::over`], what it reads of `rows` kept in `cache` (it reads `rows` alone: every count over the same past
    /// reads the same). Where `spec` gives device links ([`CutSpec::links`]), the same is read once more over `rows` and
    /// the links, and kept there.
    fn over_in<S: CutSpec<R>>(
        rows: &[&'r R],
        law: &SeatLaw,
        spec: &S,
        obj: Option<&ObjOf<R>>,
        kv: &dyn crate::key_end::KeyView<R::Id, R::Key>,
        cache: Option<&MembersAt<R>>,
    ) -> Self {
        // a change void for the reader by its line adds no key to the roster it reads (CC 3.3.6.4 and CC 2.7.9; the reference is
        // `seat.rosters_of`, which drops the reader's void rows from P; MUTATION reader_void_roster_unread: it does not)
        let voided: Vec<&'r R>;
        let rows: &[&'r R] = match cache {
            Some(c) if !c.rvoid.borrow().is_empty() => {
                let rv = c.rvoid.borrow();
                voided = rows.iter().copied().filter(|q| !rv.contains(q.id())).collect();
                &voided
            }
            _ => rows,
        };
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
        let get = |i: &R::Id| by.get(i).copied();
        let keys = obj.is_some_and(|o| match o {
            Obj::Key(_) => true,
            Obj::Row(_) => is_self_kind(kind_of(law, &get, o)),
        });
        let memo_key = cache.map(|_| (rows.iter().map(|q| q.id().clone()).collect::<Vec<R::Id>>(), keys));
        let hit = match (cache, memo_key.as_ref()) {
            (Some(c), Some(k)) => c.persons.borrow().get(k).cloned(),
            _ => None,
        };
        let near = match hit {
            Some(core) => core,
            None => {
                let core = Rc::new(Self::core_of(rows, &[], law, spec, keys, kv));
                if let (Some(c), Some(k)) = (cache, memo_key) {
                    c.persons.borrow_mut().insert(k, core.clone());
                }
                core
            }
        };
        let far = match spec.links() {
            // (the middle pass's value holds no device link: the persons are those of the rows)
            Some(l) if !keys && !l.rows.is_empty() => {
                l.core(rows, &near.revoked, |extra| Self::core_of(rows, extra, law, spec, keys, kv))
            }
            _ => None,
        };
        let given = match obj {
            Some(o @ Obj::Row(_)) if !keys => seats_given(rows, law, spec, o, &near, kv),
            _ => BTreeMap::new(),
        };
        Persons {
            near,
            far,
            keys,
            seated: BTreeSet::new(),
            named: BTreeMap::new(),
            given,
            _rows: core::marker::PhantomData,
        }
    }

    /// **The persons of a row of room `room`**, over `near`, the row's own past: what a count of it, a voice and an act on it are read by. A key that a row
    /// among `near` HAS seated in that room as a machine ([`machine_seated_in`]) signs there as ITSELF, whatever list names it: it is no voice of any count,
    /// also where a member's seat names it, and no answer and no act of a person, whether or not that seat still stands (`KEY_IN_ROOM.md` 2a, 3, 4; CC 4.5.4
    /// "in no count and in no base of any count"). A seating the row does not have in its past changes nothing on it. Only the voice changes: a base is read
    /// by the list ([`Persons::member`]). `row`, where given, is held to the author it states: naming somebody else than its signer signs as, it is nobody's.
    /// The ONE constructor for a reading in a room. The reference is `seat.rep_of` with `room` and `named`.
    pub(crate) fn of_row<S: CutSpec<R>>(
        near: &[&'r R],
        law: &SeatLaw,
        spec: &S,
        room: &ObjOf<R>,
        row: Option<&R>,
        cache: Option<&MembersAt<R>>,
    ) -> Self {
        Self::over_in(near, law, spec, Some(room), kv_of::<R, _>(spec), cache).seen(near, law, spec, room, row)
    }

    /// These persons as the row whose past is `near` sees them in `room` ([`Persons::of_row`]): for a reader that holds more than that past.
    pub(crate) fn seen<S: CutSpec<R>>(
        mut self,
        near: &[&R],
        law: &SeatLaw,
        spec: &S,
        room: &ObjOf<R>,
        row: Option<&R>,
    ) -> Self {
        if !self.keys {
            self.seated = machine_seated_keys(near, law, spec, room, None);
            if let Some(r) = row {
                let own = r.author().map(|a| (r.signer(), a));
                let others = r.cosigners().iter().filter_map(|k| Some((k, r.cosigner_author(k)?)));
                for (k, a) in own.into_iter().chain(others) {
                    // (whose key `k` is in the row's own past is asked of a signature that names `k` itself alone)
                    let past = if a == k { listed_by(near, law, spec, k) } else { Listed::unasked() };
                    self.named.insert(k.clone(), (a.clone(), Rc::new(past)));
                }
            }
        }
        self
    }

    /// The voice of `k` over `core`, a key the room has seated as a machine read as itself ([`Persons::of_row`]).
    fn voice_in(&self, core: &PersonsCore<R>, k: &R::Key) -> Option<R::Key> {
        let named = self.named.get(k);
        if self.seated.contains(k) {
            return core.voice(k).map(|_| k.clone()).filter(|k| named.is_none_or(|(a, _)| a == k));
        }
        match named {
            Some((a, past)) => core.voice_naming(past, k, a),
            None => core.voice(k),
        }
    }

    /// **A vote on a row of its own** (an objection a lift names, a ballot, a decline, a row of an election's window): the person of the base `base` whose it is, by these
    /// persons, the count's. It is read at the past of the row it is on, `near`, and nowhere else ("A vote is read in the past of the row it is on", CC 2.6.1.7): no voice
    /// where that past has seated the key in the room as a machine, nor where the row names another author. The reference is `seat.person_for` with `near` and `named`.
    pub(crate) fn vote<S: CutSpec<R>>(
        &self,
        near: &[&R],
        law: &SeatLaw,
        spec: &S,
        row: &R,
        base: &BTreeSet<R::Key>,
    ) -> Option<R::Key> {
        let k = row.signer();
        if self.keys {
            return base.contains(k).then(|| k.clone());
        }
        if signs_machine(near, law, spec, row, k) {
            return None;
        }
        let past = if row.author() == Some(k) { listed_by(near, law, spec, k) } else { Listed::unasked() };
        self.seat_by(&self.base(base), &|core| match row.author() {
            Some(a) => core.voice_naming(&past, k, a),
            None => core.voice(k),
        })
    }

    /// The voice of key `k` on a row that states the author `named`, by these persons: for a caller that reads the machines of the room itself ([`PersonsCore::voice_naming`]).
    pub(crate) fn voice_naming(&self, past: &Listed<R::Key>, k: &R::Key, named: &R::Key) -> Option<R::Key> {
        self.far.as_ref().unwrap_or(&self.near).voice_naming(past, k, named)
    }

    /// What the persons are over `own` and, beside them, `links` (the device links from outside a row's past). A key's own
    /// revocation in the key lane is read among `own` alone: an end beside a row is the reader's to read.
    fn core_of<S: CutSpec<R>>(
        own: &[&R],
        links: &[&R],
        law: &SeatLaw,
        spec: &S,
        keys: bool,
        kv: &dyn crate::key_end::KeyView<R::Id, R::Key>,
    ) -> PersonsCore<R> {
        let all: Vec<&R> = own.iter().chain(links).copied().collect();
        let rows: &[&R] = &all;
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
        let get = |i: &R::Id| by.get(i).copied();
        let any_self = rows.iter().any(|g| {
            g.seat_kind() == SeatKind::Offer
                && founding(*g)
                && is_self_kind(kind_of(law, &get, &Obj::Row(g.id().clone())))
        });
        // (a key's own end beside the row, among the links, is the reader's to read)
        let mut revoked: BTreeSet<R::Key> = own
            .iter()
            .filter(|q| {
                q.seat_kind() == SeatKind::Unseat
                    && q.scope().is_some_and(|s| s.as_ref() == "registered")
                    && q.to().contains(q.signer())
                    && q.obj() == Some(Obj::Key(q.signer().clone()))
            })
            .map(|q| q.signer().clone())
            .collect();
        // a key's own revocation in the key lane too (the one set of a key's ends, through the key view the caller
        // MUST pass: key_end::revoked_in, r106 PG1; key_end::none() gives up key-lane revocations, r108)
        {
            let ids: Vec<R::Id> = own.iter().map(|q| q.id().clone()).collect();
            let ks: BTreeSet<R::Key> =
                rows.iter().flat_map(|q| core::iter::once(q.signer().clone()).chain(q.to().iter().cloned())).collect();
            revoked.extend(ks.into_iter().filter(|k| kv.revoked(k, &ids)));
        }
        let none = PersonsCore {
            rosters: BTreeMap::new(),
            revoked: BTreeSet::new(),
            machines: BTreeSet::new(),
            founders: BTreeSet::new(),
            words: BTreeSet::new(),
        };
        if keys || (!any_self && revoked.is_empty()) {
            return PersonsCore { revoked, ..none };
        }
        let held: BTreeSet<&R::Id> = own.iter().map(|q| q.id()).collect();
        let (rosters, machines) = if links.is_empty() {
            rosters_by_key(rows, law, spec, &|_, _, _| true)
        } else {
            rosters_less_ends(rows, law, spec, &|q| held.contains(q.id()))
        };
        let rosters = rosters.into_iter().map(|(k, gs)| (k, gs.iter().map(|g| g.signer().clone()).collect())).collect();
        let founders: BTreeSet<R::Key> = rows
            .iter()
            .filter(|g| {
                // every self kind: a person's self roster and a voice's roster of room keys alike, so a voice's
                // evicted first room key is no voice of it (0.5.1, review-48 r120)
                g.seat_kind() == SeatKind::Offer
                    && founding(**g)
                    && is_self_kind(kind_of(law, &get, &Obj::Row(g.id().clone())))
            })
            .map(|g| g.signer().clone())
            .collect();
        // a key whose every place on a list is a machine's is its own key: no voice and no key of the list's person (`KEY_KIND.md` 5c,
        // 5d; `rosters_read`). A word of a key that the row adding it does not have in its past changes nothing here
        let core = PersonsCore { rosters, revoked, machines, founders, words: BTreeSet::new() };
        // (a key's word that it is a machine's is asked for only where a person's list has the key, which is rare: [`PersonsCore::listed`])
        let said: Vec<(&R, R::Key)> = rows
            .iter()
            .filter_map(|q| Some((*q, word_of(law, *q)?.0)))
            .filter(|(_, k)| !core.founders.contains(k) && core.rosters.contains_key(k))
            .collect();
        if said.is_empty() {
            return core;
        }
        let sc = concluded_in(spec.order(), rows.iter().copied());
        let begins = |q: &R, k: &R::Key| {
            sc.g.idx(q.id()).is_some_and(|at| {
                let past: Vec<&R> =
                    sc.cs().iter().copied().filter(|&p| sc.g.in_past(p, at)).map(|p| sc.g.row(p)).collect();
                Self::core_of(&past, &[], law, spec, false, crate::key_end::none()).named(k).is_empty()
            })
        };
        let words = said.into_iter().filter(|(q, k)| begins(q, k)).map(|(_, k)| k).collect();
        PersonsCore { words, ..core }
    }

    /// Whether this count reads keys, not persons (a self roster's own count).
    pub fn keys(&self) -> bool {
        self.keys
    }

    /// The voice key `k` counts as, or `None` (no voice): a key of exactly one self roster counts as its person
    /// (the genesis key), a key of none as itself; none for a key of two persons (two genesis keys), a key that
    /// revoked itself. A person's other live keys speak for it after its genesis key revoked itself. An
    /// agent's key is itself, never its owner (CC 4.5.13).
    /// Given device links beside the rows ([`Links`]), the link is read from them too.
    pub fn voice(&self, k: &R::Key) -> Option<R::Key> {
        if self.keys {
            return Some(k.clone());
        }
        self.voice_in(self.far.as_ref().unwrap_or(&self.near), k)
    }

    /// What a statement speaks for, given the identity it signed as. A statement's key MUST be a key of its `iss`; a
    /// key that a live occurrence of an identity binds MUST sign as that identity, its `iss` the identity's reference
    /// and its `kid` its own. It signs under its own reference on two rows only: on an occurrence row its proof of
    /// possession MUST be so signed, and its own revocation of itself MAY be, and is then judged with no other row
    /// (`own_row` covers both). Any other statement such a key signs under its own
    /// reference is no voice of anyone ([`StatementVoice::SeatedKeySignsAsItself`]). Whether an occurrence binds the
    /// key is read in that row's own causal past: `self` is built over the statement row's past, the row included.
    /// It reads [`Persons::voice`] and nothing else, so an agent's key, a room key, a revoked key and a key of two
    /// persons are what `voice` makes them. The reference is `seat.statement_voice`.
    pub fn statement_voice(&self, kid: &R::Key, iss: &R::Key, own_row: bool) -> StatementVoice<R::Key> {
        let Some(v) = self.voice(kid) else { return StatementVoice::NoVoice };
        if iss != kid {
            return if &v == iss { StatementVoice::SpeaksFor(iss.clone()) } else { StatementVoice::KidNotOfIss };
        }
        if &v == kid {
            return StatementVoice::SpeaksFor(kid.clone());
        }
        if own_row {
            StatementVoice::OwnRow
        } else {
            StatementVoice::SeatedKeySignsAsItself
        }
    }

    /// The member key `k` counts as in a base: a key of exactly one self roster is its person, any other key
    /// itself (a revoked key, a key of two rosters, are still members; they are no voice). Seats are told apart as the
    /// row's own past does: a device link from outside it merges no two seats the room gave.
    ///
    /// A key the room has seated as a machine (`Persons::of_row`) is read by the list here: a seat it holds in a person's place
    /// counts as its person's, one member with the person's own seat. Its voice is not the person's ([`Persons::voice`]), so the person
    /// speaks for that seat under another key and has one voice, never two.
    ///
    /// Given the room, whose a seat is, is read at the row that gives it: a key that the person has taken off their list since leaves the seat theirs
    /// ("It stands although the key that accepted it ... has ended", CC 2.6.1.7), and a seat given after that is the key's own.
    pub fn member(&self, k: &R::Key) -> R::Key {
        if self.keys {
            return k.clone();
        }
        self.given.get(k).cloned().unwrap_or_else(|| self.near.member(k)) // (by the list, also for a key the room has seated as a machine)
    }

    /// Whose the seat of `k` is, the device links beside the rows read too: for a leaving ([`leaves`]), and for a voice that only a link joins to a seat
    /// ([`Persons::seat_voice`]). Else [`Persons::member`].
    fn seat_of(&self, k: &R::Key) -> R::Key {
        self.given.get(k).cloned().unwrap_or_else(|| self.far.as_ref().unwrap_or(&self.near).member(k))
    }

    /// Who key `k` acts as where two keys are asked whether they are one person ([`same_person`]): its member ([`Persons::member`]),
    /// and itself where the room has seated it as a machine ([`Persons::of_row`]).
    pub(crate) fn acts_as(&self, k: &R::Key) -> R::Key {
        let seated = self.seated.contains(k); // (a key the room has seated as a machine acts as itself)
        if seated {
            k.clone()
        } else {
            self.member(k)
        }
    }

    /// The persons a base counts as, one member each.
    pub fn base(&self, keys: &BTreeSet<R::Key>) -> BTreeSet<R::Key> {
        keys.iter().map(|k| self.member(k)).collect()
    }

    /// The one reading of a count by person (ruled on CIRISConstitution#224): `(the base, the voices)`, the base
    /// counted by member ([`Persons::base`]), the voices mapped to persons and held to the voting base (`voters`,
    /// else the base), and the keys `apart` that the counted row names (a recall's holder) set apart BY PERSON from both, so their own
    /// devices are them. Every count reads it: the seat rule's count, the fold; a count that judges an act (a lift, the room's receipt of a
    /// removal, an admission that a removal binds) leaves the act's author out as they were at the act (`act_author`).
    pub fn count(
        &self,
        base: &BTreeSet<R::Key>,
        voices: &BTreeSet<R::Key>,
        voters: Option<&BTreeSet<R::Key>>,
        apart: &[R::Key],
    ) -> (BTreeSet<R::Key>, BTreeSet<R::Key>) {
        self.count_less(base, voices, voters, &self.apart_keys(apart))
    }

    /// [`Persons::count`] with the keys to leave out given as they stand: who the author of a judged act counts as ([`act_author`]).
    fn count_less(
        &self,
        base: &BTreeSet<R::Key>,
        voices: &BTreeSet<R::Key>,
        voters: Option<&BTreeSet<R::Key>>,
        less: &[R::Key],
    ) -> (BTreeSet<R::Key>, BTreeSet<R::Key>) {
        let mut b = self.base(base);
        for x in less {
            b.remove(x);
        }
        (b, self.voices_less(voices, voters.unwrap_or(base), less))
    }

    /// The keys a count sets apart BY PERSON for the named keys: each key, its member and its voice, so the person's
    /// other devices are it (a count over keys, a self roster's, sets the key alone apart). The one reading of "the
    /// holder concerned is its person" (CC 4.5.4: "no key of that person is a voice of the withdrawal, and that
    /// person is not in its base"), for the recall's [`Persons::count`] and the duty withdrawal's `to`. A key the room has seated as a machine is
    /// itself, and nobody whose list names it.
    pub fn apart_keys(&self, apart: &[R::Key]) -> Vec<R::Key> {
        let mut ks = Vec::new();
        for k in apart {
            ks.push(k.clone());
            if !self.keys && !self.seated.contains(k) {
                ks.push(self.member(k));
                ks.extend(self.near.voice(k));
                ks.extend(self.far.iter().flat_map(|f| f.voice(k).into_iter().chain([f.member(k)])));
            }
        }
        ks
    }

    /// The persons of `base` the keys `voices` speak for, one voice each (`Persons::seat_voice`), and each by a key of its own (`own_key_each`).
    pub fn voices(&self, voices: &BTreeSet<R::Key>, base: &BTreeSet<R::Key>) -> BTreeSet<R::Key> {
        self.voices_less(voices, base, &[])
    }

    /// [`Persons::voices`] less the persons `less`, who are set apart: they are no voice and take no key, so the others are placed without them.
    fn voices_less(&self, voices: &BTreeSet<R::Key>, base: &BTreeSet<R::Key>, less: &[R::Key]) -> BTreeSet<R::Key> {
        let b = self.base(base);
        let pairs = voices.iter().filter_map(|v| Some((self.seat_voice(v, &b)?, v.clone())));
        own_key_each(pairs.filter(|(p, _)| !less.contains(p)))
    }

    /// The person of the base `b` ([`Persons::base`]) key `k` speaks for. With device links beside the rows: who it speaks
    /// for by the rows alone, where that is in the base; else the seat its linked person holds, under that person's name or
    /// under another of its devices'. So a link that arrives can add a voice to a count, and never takes one or merges two
    /// (R3b of PERSONS_AND_DEVICES.md). `seat.seat_voice`.
    fn seat_voice(&self, k: &R::Key, b: &BTreeSet<R::Key>) -> Option<R::Key> {
        // a key the room has seated as a machine is no voice of any count, also where a member's seat names it
        if self.seated.contains(k) {
            return None;
        }
        if self.keys && b.contains(k) {
            return Some(k.clone());
        }
        self.seat_by(b, &|core| self.voice_in(core, k))
    }

    /// The person of the base `b` that `voice` says by the rows alone, where that is in the base, else with the links beside them ([`Persons::seat_voice`]).
    fn seat_by(&self, b: &BTreeSet<R::Key>, voice: &dyn Fn(&PersonsCore<R>) -> Option<R::Key>) -> Option<R::Key> {
        if let Some(x) = voice(&self.near).filter(|x| b.contains(x)) {
            return Some(x);
        }
        let x = voice(self.far.as_ref()?)?;
        if b.contains(&x) {
            return Some(x);
        }
        // (whose that other seat is, is read at the row that gives it, here too: a list that names a key later takes no seat that was given to a name)
        b.iter().find(|m| self.seat_of(m) == x).cloned()
    }
}

/// Whether a row among `rows` HAS seated `key` in room `room` as a machine: an `agent` seat, or a seat that the key's own word, in the
/// past of the row that gives it, makes a machine's place (`KEY_KIND.md` 5a, 5b), whether or not that seat still stands. `rows` is the
/// past of a row the key signs, as it concluded (with the row itself, where it is held). The kernel reads this itself wherever it reads
/// a voice, an answer or a person's act in a room (`Persons::of_row`). A host asks it for a row the kernel does not read so: a
/// statement placed at the room that the key signs under a person's name is not that person's where this answers true (the
/// Constitution's reading of 2026-12-31 for CC 4.5.4: such a key "acts under its seat in a room only under a consent to share its
/// traces"). It reads the rows given and nothing beside them, so the answer for a row never changes. The reference is
/// `seat.machine_seated`.
pub fn machine_seated_in<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    law: &SeatLaw,
    spec: &S,
    room: &ObjOf<R>,
    key: &R::Key,
) -> bool {
    let only: BTreeSet<R::Key> = core::iter::once(key.clone()).collect();
    machine_seated_keys(rows, law, spec, room, Some(&only)).contains(key)
}

/// The ROOM that row `row` acts in, by the row itself: the community or family that it, or the row it is about (its target, what it answers or accepts, and so
/// on down), names as its object or is placed at. `None` for a row about a list of keys, and about no room. So a reading that is given the ROW never has to be
/// told its room, and no caller can forget to say it. The reference is `seat.act_room`.
fn room_of_row<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    row: &'r R,
) -> Option<ObjOf<R>> {
    let mut at = Some(row);
    let mut seen: BTreeSet<&R::Id> = BTreeSet::new();
    while let Some(r) = at.filter(|r| seen.insert(r.id())) {
        let own = (r.seat_kind() == SeatKind::Offer && founding(r)).then(|| Obj::Row(r.id().clone()));
        // (a ballot and a decline name their election, and the election its room)
        let voted = r.election_id().map(|e| e.room);
        for o in [r.obj(), r.room(), own, voted].into_iter().flatten() {
            let Obj::Row(i) = &o else { continue };
            if i == row.id() || get(i).is_some() {
                let kind = kind_of(law, &|x: &R::Id| if x == row.id() { Some(row) } else { get(x) }, &o);
                return (kind.is_some() && !is_self_kind(kind)).then_some(o);
            }
        }
        at = r.target().or(r.of()).or(r.answers()).and_then(get);
    }
    None
}

/// **THE ONE READING of a key that signs a row of a room as a machine** (`KEY_IN_ROOM.md` 2a, rule 2): a row in `near`, the row's own past, has seated `k` in the
/// room the row acts in as a machine ([`machine_seated_in`]), or the row is the key's own consent to such a seat, for which no person's list is read. Such a key
/// is no voice and no person there, and its acts are its own. Every lane asks it here or through [`signs_row`]. The reference is `seat.signs_as_machine`.
fn signs_machine<R: SeatRow, S: CutSpec<R>>(near: &[&R], law: &SeatLaw, spec: &S, row: &R, k: &R::Key) -> bool {
    if row.seat_kind() == SeatKind::Accept && k == row.signer() && row.scope().is_some_and(|s| s.as_ref() == AGENT) {
        return true;
    }
    let get = |i: &R::Id| near.iter().copied().find(|q| q.id() == i);
    // (the cheap test first: some row of a room lists the key)
    near.iter().any(|q| q.seat_kind() == SeatKind::Offer && q.to().contains(k) && !matches!(q.obj(), Some(Obj::Key(_))))
        && room_of_row(law, &get, row).is_some_and(|o| machine_seated_in(near, law, spec, &o, k))
}

/// **BY WHOSE LISTS A ROW OF A ROOM IS READ THAT NAMES ITS AUTHOR, AND WHOM IT NAMES** (`KEY_IN_ROOM.md` 2a, rule 1): the persons whose lists are read (`None`: every list),
/// and the author it is read as naming. Key `k` signs the row and `named` is the author it states ([`SeatRow::author`]). `past`, `held`: whose key `k` is in the row's own past, and
/// by all that is held ([`Listed`]).
/// 1. A row that names the signing key ITSELF names `k`'s own name or the person whose list has `k`, by the first of these that there is: a record of `k`'s own in the
///    row's past; a list that has `k` there; a record of `k`'s own that is only held; a list that is only held. "A reader that holds one reads it as it reads a
///    statement of the key signed as the identity", and "Where the key had an identity of its own before it was bound, what it signs under that identity speaks for that identity
///    alone" (CC 2.6.1.7). Two lists of other persons: nobody's.
/// 2. A row that names somebody else is read by that person's list alone, an act and a vote alike: "A statement's key MUST be a key of its `iss`" (CC 2.6.1.7). So a key that
///    two persons' lists hold speaks for each in the rows that name them, and nothing it signs later changes whose an earlier row is. What keeps one key from being two voices
///    of one count is [`own_key_each`].
///
/// The reference is `seat.lists_at_row`.
fn lists_at_row<K: Ord + Clone>(past: &Listed<K>, held: &Listed<K>, k: &K, named: &K) -> (Option<BTreeSet<K>>, K) {
    let alone = |p: &K| (Some(BTreeSet::from([p.clone()])), p.clone());
    if named != k {
        return alone(named);
    }
    if past.own || past.others.is_empty() && held.own {
        return alone(k);
    }
    let others: BTreeSet<K> = past.others.union(&held.others).cloned().collect();
    match others.first() {
        Some(p) if others.len() == 1 => alone(p),
        Some(_) => (Some(others), k.clone()),
        None => (None, k.clone()),
    }
}

/// **EACH VOICE OF A COUNT NEEDS A KEY OF ITS OWN**: of the `(person, key)` pairs of ONE answer of one count (the person gave that answer by the key), the persons that can each
/// be given a different key from among those they answered by. So one key is at most one voice of an answer, whichever persons its rows name, and a floor of two voices asks
/// two keys; two persons who gave the same answer by one key alone are one voice. No row that arrives lowers the number: a further pair only adds a way to place somebody. The
/// persons are placed in order, and one that is placed stays placed, so the answer is the same in every order of arrival. Only a key that two persons' lists hold can answer for
/// two persons, so every other count reads as before. The reference is `seat.own_key_each`.
pub(crate) fn own_key_each<K: Ord + Clone>(pairs: impl IntoIterator<Item = (K, K)>) -> BTreeSet<K> {
    let (mut keys_of, mut by_key): (BTreeMap<K, BTreeSet<K>>, BTreeMap<K, BTreeSet<K>>) = Default::default();
    for (p, k) in pairs {
        by_key.entry(k.clone()).or_default().insert(p.clone());
        keys_of.entry(p).or_default().insert(k);
    }
    if by_key.values().all(|ps| ps.len() < 2) {
        return keys_of.into_keys().collect();
    }
    // (`held`: the person each key is given to; a person that is placed keeps a key, though not always the same one)
    fn place<K: Ord + Clone>(
        p: &K,
        keys_of: &BTreeMap<K, BTreeSet<K>>,
        held: &mut BTreeMap<K, K>,
        seen: &mut BTreeSet<K>,
    ) -> bool {
        for k in &keys_of[p] {
            if !seen.insert(k.clone()) {
                continue;
            }
            let free = match held.get(k).cloned() {
                Some(q) => place(&q, keys_of, held, seen),
                None => true,
            };
            if free {
                held.insert(k.clone(), p.clone());
                return true;
            }
        }
        false
    }
    let mut held: BTreeMap<K, K> = BTreeMap::new();
    keys_of.keys().filter(|p| place(*p, &keys_of, &mut held, &mut BTreeSet::new())).cloned().collect()
}

/// Whose key `k` is over `rows` ([`Listed`]). No link beside the rows is read.
pub(crate) fn listed_by<R: SeatRow, S: CutSpec<R>>(rows: &[&R], law: &SeatLaw, spec: &S, k: &R::Key) -> Listed<R::Key> {
    Persons::over(rows, law, spec, None, kv_of::<R, _>(spec)).near.listed(k)
}

/// The author that row `row` states, where `k` is its signer and it is a row of a room (a cosigner states none, and a row about a list of keys is read by that list).
fn stated_author<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    row: &'r R,
    k: &R::Key,
) -> Option<&'r R::Key> {
    row.author().filter(|_| k == row.signer() && room_of_row(law, get, row).is_some())
}

/// The keys `k` signs row `row` as, an act, `near` the row's own past and `pers` what the lists of keys say there (with the links a rule is given, or without them): itself and
/// the person it speaks for. In a room a key the room has seated as a machine signs as itself alone ([`signs_machine`]), and a row that states its author is read by
/// [`lists_at_row`]: it is kept, and nobody's, where its signer does not sign as who it names (`KEY_IN_ROOM.md` 2a). `ended`: what `k` signs as instead where an end of it takes
/// the act's authority, if one does. The reference is `seat.signs_as`.
fn signs_row<R: SeatRow, S: CutSpec<R>>(
    near: &[&R],
    law: &SeatLaw,
    spec: &S,
    row: &R,
    k: &R::Key,
    pers: &Persons<'_, R>,
    ended: &dyn Fn(Option<&BTreeSet<R::Key>>) -> Option<BTreeSet<R::Key>>,
) -> BTreeSet<R::Key> {
    let get = |i: &R::Id| near.iter().copied().find(|q| q.id() == i);
    let named = stated_author(law, &get, row, k);
    if signs_machine(near, law, spec, row, k) {
        return named.is_none_or(|a| a == k).then(|| k.clone()).into_iter().collect();
    }
    let core = pers.far.as_ref().unwrap_or(&pers.near);
    let (lists, named) = match named.map(|a| lists_at_row(&pers.near.listed(k), &core.listed(k), k, a)) {
        Some((l, a)) => (l, Some(a)),
        None => (None, None),
    };
    let mut out = signed_as(k, core.voice_by(k, lists.as_ref()));
    if !out.is_empty() {
        out = ended(lists.as_ref()).unwrap_or(out);
    }
    if named.is_some() && party_of(&out, k) != named {
        return BTreeSet::new();
    }
    out
}

/// The keys that key `k` signs as where it speaks for `v` ([`Persons::voice`]): itself and `v`, and nobody where it speaks for nobody. The reference is `seat.person_set`.
fn signed_as<K: Ord + Clone>(k: &K, v: Option<K>) -> BTreeSet<K> {
    v.into_iter().flat_map(|v| [k.clone(), v]).collect()
}

/// Row `r` is signed by the party that signed row `t`, each read at its own row ([`person_at_row`]): any live device of a person for a row of that person, a key
/// the room has seated as a machine for its own rows alone. A key that speaks for nobody is the party of a row it signed itself while it is live. Over a
/// person's own list "Only the key that signed an answer withdraws it" (CC 3.3.6.4). The reference is `seat.same_author`.
pub(crate) fn same_author<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    r: &R,
    t: &R,
) -> bool {
    let get = |i: &R::Id| rows.iter().copied().find(|q| q.id() == i);
    let near =
        |w: &R| -> Vec<&R> { rows.iter().copied().filter(|q| q.id() != w.id() && past(q.id(), w.id())).collect() };
    let signs = |w: &R| signs_on(&near(w), law, spec, w, w.signer());
    let over = t.obj().or_else(|| t.target().or(t.of()).and_then(get).and_then(|x| x.obj()));
    let (s, k) = (t.signer(), r.signer());
    if over.is_some_and(|o| is_self_kind(kind_of(law, &get, &o))) {
        return s == k;
    }
    let pr = party_of(&signs(r), k);
    if pr.is_some() && pr == party_of(&signs(t), s) {
        return true;
    }
    pr.is_none() && s == k && own_key_live(&near(r), law, spec, k)
}

/// Whose a seat of key `k` is, as the base of a count reads it: the person whose list of keys names it over `near`, or the key itself ([`Persons::member`]). No
/// link held beside `near` is read.
fn person_by_list<R: SeatRow, S: CutSpec<R>>(near: &[&R], law: &SeatLaw, spec: &S, k: &R::Key) -> R::Key {
    let mut pers = Persons::over(near, law, spec, None, kv_of::<R, _>(spec));
    pers.far = None;
    pers.member(k)
}

/// The keys `k` signs row `row` as, over `near`, the row's own past: what the lists of keys say there, held to the room the row is in and the author it states
/// ([`signs_row`]). The ONE answer to "who signed this row" for a caller that has the row and its past. The reference is `seat.signs_as`.
pub(crate) fn signs_on<R: SeatRow, S: CutSpec<R>>(
    near: &[&R],
    law: &SeatLaw,
    spec: &S,
    row: &R,
    k: &R::Key,
) -> BTreeSet<R::Key> {
    signs_row(near, law, spec, row, k, &Persons::over(near, law, spec, None, kv_of::<R, _>(spec)), &|_| None)
}

/// **Whose seats in its room the withdrawal `w` ends** (`KEY_IN_ROOM.md` 5), of the keys `signs` its signer signs it as, over `near`, `w`'s own past. A MACHINE's
/// ends its machine's seat and nobody else's. A PERSON's resignation ends every seat there that counts as theirs, one that names another of their keys included
/// ("whichever device signed", CC 4.5.13). And no leaving ends the seat of somebody else, also where that seat names the very key that signs: a device its person has
/// taken off their list leaves their seat standing ("It gives no authority in anything the person has a seat in", CC 2.6.1.7). Whose a seat is, is read as a base
/// reads it ([`Persons::member`]), and no other leaving is read for it: over `held`, the rows of a reader who holds more than that past, or over the past and the
/// links beside it. The ONE answer, beside [`signs_on`] for who signed. The reference is `seat.leavers`.
fn leaves<R: SeatRow, S: CutSpec<R>>(
    near: &[&R],
    held: Option<&[&R]>,
    law: &SeatLaw,
    spec: &S,
    w: &R,
    signs: &BTreeSet<R::Key>,
) -> BTreeSet<R::Key> {
    if w.seat_kind() != SeatKind::Withdraw {
        return signs.clone();
    }
    let get = |i: &R::Id| near.iter().copied().find(|q| q.id() == i);
    let (Some(v), Some(room)) = (party_of(signs, w.signer()), room_of_row(law, &get, w)) else { return signs.clone() };
    let gives = |q: &R| q.seat_kind() == SeatKind::Offer && q.obj().as_ref() == Some(&room);
    let seats: BTreeSet<&R::Key> = near.iter().filter(|q| gives(q)).flat_map(|q| q.to().iter()).collect();
    // the rows that say whose each of them is: no leaving among them, and no later seat of the room
    let had: BTreeSet<&R::Id> = near.iter().map(|q| q.id()).collect();
    let rows: Vec<&R> = held
        .unwrap_or(near)
        .iter()
        .copied()
        .filter(|q| q.seat_kind() != SeatKind::Withdraw && (!gives(q) || had.contains(q.id())))
        .collect();
    // (a key that no list has added is its own, also where it begins a list, whose name it is: the common room, where nobody is seated by a further key. So the
    // lists are read only where a seat names a key that some list added)
    let links: &[&R] = spec.links().filter(|_| held.is_none()).map_or(&[], |l| &l.rows);
    let by: core::cell::OnceCell<BTreeMap<&R::Id, &R>> = core::cell::OnceCell::new();
    let get = |i: &R::Id| by.get_or_init(|| rows.iter().map(|q| (q.id(), *q)).collect()).get(i).copied();
    let further = rows.iter().chain(links).copied().any(|q| {
        !founding(q)
            && (q.seat_kind() == SeatKind::Offer || q.adds().is_some())
            && q.to().iter().chain(q.adds().into_iter().flatten()).any(|k| seats.contains(k))
            && of_list(law, &get, q)
    });
    // (each of the two readings is built once, where a seat asks for it; the rows given are all a reader holds, and a rule reads the links beside its past)
    let past: Vec<&R> = near.iter().copied().filter(|q| q.seat_kind() != SeatKind::Withdraw).collect();
    let (read, known) = (core::cell::OnceCell::new(), core::cell::OnceCell::new());
    // (a key that signs as itself leaves the seat that was its own in the leaving's own past: a list that names the key beside the leaving makes none of its rows,
    // and no seat it has left, that list's person's)
    let theirs = |k: &R::Key| {
        if !further {
            return *k == v;
        }
        read.get_or_init(|| seats_read(&rows, law, spec, &room, held.is_none())).seat_of(k) == v
            || (*k == v
                && k == w.signer()
                && known.get_or_init(|| seats_read(&past, law, spec, &room, held.is_none())).seat_of(k) == v)
    };
    let mut out: BTreeSet<R::Key> = signs.iter().filter(|k| !seats.contains(*k) || theirs(k)).cloned().collect();
    if w.target().is_none() && w.resigns() {
        out.extend(seats.into_iter().filter(|k| !signs.contains(*k) && theirs(k)).cloned());
    }
    if out != *signs && signs_machine(near, law, spec, w, w.signer()) {
        return signs.clone();
    }
    out
}

/// The persons by whom [`leaves`] reads whose the seats of `room` are over `rows`, with the links beside them (`links`) or without.
fn seats_read<'r, R: SeatRow, S: CutSpec<R>>(
    rows: &[&'r R],
    law: &SeatLaw,
    spec: &S,
    room: &ObjOf<R>,
    links: bool,
) -> Persons<'r, R> {
    let mut pers = Persons::over(rows, law, spec, Some(room), kv_of::<R, _>(spec));
    if !links {
        pers.far = None;
    }
    pers
}

/// [`leaves`] for row `at` of the set `c`, over the concluded rows in its past; who signed a row whose own past the set does not hold whole is given with it.
pub(crate) fn leaves_at<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    signs: &BTreeSet<R::Key>,
) -> BTreeSet<R::Key> {
    if let Some(s) = c.signed(at) {
        return s.leaves.clone();
    }
    let near: Vec<&R> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
    let held: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    leaves(&near, Some(&held), law, spec, c.g.row(at), signs)
}

/// [`leaves`] for a row among `rows`, a past (`past(a, b)`: a is in b's past), `signs` who signed it there ([`signs_by_past`]).
pub(crate) fn leaves_by_past<'s, 'r: 's, R: SeatRow, S: CutSpec<R>>(
    rows: &'s [&'r R],
    past: &'s dyn Fn(&R::Id, &R::Id) -> bool,
    law: &'s SeatLaw,
    spec: &'s S,
    signs: &'s dyn Fn(&R) -> BTreeSet<R::Key>,
) -> impl Fn(&R) -> BTreeSet<R::Key> + 's {
    move |w: &R| {
        let near: Vec<&R> = rows.iter().copied().filter(|q| q.id() != w.id() && past(q.id(), w.id())).collect();
        leaves(&near, Some(rows), law, spec, w, &signs(w))
    }
}

/// The seat offer `o` gives key `k` is a MACHINE's ([`place_reading`] at the offer, its own past read among `by`; where nothing says what the key is, the scope
/// `agent` it states). The reference is `seat.machine_place`.
fn machine_place<'a, R: SeatRow>(
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &'a R>,
    in_past: &dyn Fn(&R::Id, &R::Id) -> bool,
    o: &R,
    k: &R::Key,
) -> bool {
    if o.scope().is_some_and(|s| s.as_ref() == NODE) {
        return true;
    }
    let own: Vec<&R> = by.values().copied().filter(|q| q.id() == o.id() || in_past(q.id(), o.id())).collect();
    let recorded = |q: &&R| first_record_of(law, *q).or_else(|| word_of(law, *q).map(|w| w.0)).as_ref() == Some(k);
    match place_reading(law, &own, o, k).filter(|_| o.held_kinds(k).is_some() || own.iter().any(recorded)) {
        Some((n, a)) => n || a,
        None => o.scope().is_some_and(|s| s.as_ref() == AGENT),
    }
}

/// [`machine_seated_in`] for several keys at once. The keys of `only` that a row among `near` HAS seated in room `room` as a machine: an `agent` seat, or a seat that the key's own
/// word, in the past of the row that gives it, makes a machine's place (`KEY_KIND.md` 5a). Whether or not that seat still stands: the
/// seat is read at the row that gave it, so no removal after it is read, and no end of the stay either, whatever its shape (a
/// withdrawal of the seating row, a withdrawal of the key's own acceptance, a resignation). Neither a removal nor the key's own
/// laying down gives the key a person's voice in that room. A bare `node` seat is another key's row over the key and
/// types nobody; with the key's own `node` word in its seating row's past it is a machine's place. The rows that can have seated a
/// key there are the room's founding record and its counted admissions. The reference is `seat.machine_seated`.
fn machine_seated_keys<R: SeatRow, S: CutSpec<R>>(
    near: &[&R],
    law: &SeatLaw,
    spec: &S,
    room: &ObjOf<R>,
    only: Option<&BTreeSet<R::Key>>,
) -> BTreeSet<R::Key> {
    let mut out = BTreeSet::new();
    let Obj::Row(rid) = room else { return out };
    // the rows that can have seated a key there: the room's founding record and its counted admissions
    let seating = |q: &R| {
        q.seat_kind() == SeatKind::Offer
            && q.obj().as_ref() == Some(room)
            && (q.conf() == Some(Conf::Group) || q.id() == rid)
    };
    // (the cheap test first: nothing more is read where no such row lists one of the keys)
    // (and an ordinary member is answered at once: a machine's seat is of scope `agent`, or its key's own word, or what its held records say, is there)
    let worded: BTreeSet<R::Key> = near.iter().filter_map(|q| word_of(law, *q)).map(|w| w.0).collect();
    let keys: BTreeSet<&R::Key> = near
        .iter()
        .copied()
        .filter(|q| seating(q))
        .flat_map(|q| {
            let stated = q.scope().is_some_and(|s| s.as_ref() == AGENT);
            let worded = &worded;
            q.to().iter().filter(move |k| stated || worded.contains(*k) || q.held_kinds(k).is_some())
        })
        .filter(|k| only.is_none_or(|o| o.contains(*k)))
        .collect();
    if keys.is_empty() {
        return out;
    }
    let by: BTreeMap<&R::Id, &R> = near.iter().map(|q| (q.id(), *q)).collect();
    let get = |i: &R::Id| by.get(i).copied();
    if !by.contains_key(rid) || is_self_kind(kind_of(law, &get, room)) {
        return out;
    }
    let all = concluded_in(spec.order(), near.iter().copied());
    let g = &all.g;
    let past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(x), Some(y)) => g.in_past(x, y),
        _ => false,
    };
    for k in keys {
        let cands: Vec<&R> = near.iter().copied().filter(|q| seating(q) && q.to().contains(k)).collect();
        for q in cands {
            // (most rows say it themselves: an admission, or a founding record, that gives the key no machine's place seats no machine, and one that does and that the key
            // signed has seated it, since the row concluded and no end is read. Only a consent on another row, or a seat of another scope, asks for the room's seats as
            // that row knows them)
            if q.scope().is_none_or(|s| s.as_ref() == AGENT || s.as_ref() == "member") {
                if !machine_place(law, &by, &past, q, k) {
                    continue;
                }
                if signed_by(q, k) {
                    out.insert(k.clone());
                    break;
                }
            }
            // no end of the stay is read, whatever its shape and whoever signed it: a withdrawal of the seating row, a withdrawal of the
            // key's own acceptance, a resignation (which names no target). A `Withdraw` is read only where it is in the seating row's
            // own past, where it is no end of this seat
            let kept: Vec<&R> =
                near.iter().copied().filter(|x| x.seat_kind() != SeatKind::Withdraw || past(x.id(), q.id())).collect();
            let heads = [q.id().clone()];
            let Some(sc) = rows_at_heads(&kept, &past, law, spec, room, &heads) else { continue };
            let seats = Seats::build(&sc, law, spec, None, None, None);
            let own = match q.scope() {
                Some(s) if s.as_ref() != AGENT && s.as_ref() != "member" => {
                    seats.placed(s.as_ref(), room, false).contains(k)
                }
                _ => false,
            };
            if own || seats.roster_keys(room, true).contains(k) {
                out.insert(k.clone());
                break;
            }
        }
    }
    out
}

/// A count over persons ([`Persons`]): the persons of `base` that the keys `voices` speak for, one voice each,
/// read over `rows` for a count over `obj`.
pub fn persons_of<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    rows: &[&'r R],
    law: &SeatLaw,
    spec: &S,
    voices: &BTreeSet<R::Key>,
    base: &BTreeSet<R::Key>,
) -> BTreeSet<R::Key> {
    Persons::over(rows, law, spec, None, kv_of::<R, _>(spec)).voices(voices, base)
}

/// The live `scope` seats over `obj`, read from the rows in the past of the heads only (`p`: a row's
/// concluded ancestors). Several heads: the keys common to the newest counted of them. A head one key wrote
/// (an outsider's own admission) is read through to the heads it names, so it narrows no count.
pub fn members_at<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
) -> BTreeSet<R::Key> {
    members_at_c(p, law, spec, obj, heads, scope, None)
}

/// What is read of the seats at a row's heads ([`members_at_how`]): the holders of a scope, or those of them whose seat is a
/// machine's PLACE ([`Seats::placed`]: an agent's alone where `true`).
#[derive(Clone, Copy, PartialEq, Eq)]
enum AtHeads {
    Holders,
    Placed(bool),
    /// The one split of a room's roster ([`Seats::roster_keys`]): the machines (`true`), or the persons.
    Roster(bool),
}

impl AtHeads {
    /// The part of a memo's key that tells the readings apart (no scope word holds the mark).
    fn tag(self, scope: &str) -> String {
        match self {
            AtHeads::Holders => String::from(scope),
            AtHeads::Placed(true) => alloc::format!("{scope}\u{1}agent"),
            AtHeads::Placed(false) => alloc::format!("{scope}\u{1}machine"),
            AtHeads::Roster(true) => String::from("\u{1}roster machines"),
            AtHeads::Roster(false) => String::from("\u{1}roster persons"),
        }
    }

    /// The answer, from the seats at the heads.
    fn read<R: SeatRow, S: CutSpec<R>>(
        self,
        seats: &Seats<'_, '_, R, S>,
        obj: &ObjOf<R>,
        scope: &str,
    ) -> BTreeSet<R::Key> {
        match self {
            AtHeads::Holders => seats.holders(scope, obj, None),
            AtHeads::Placed(agent) => seats.placed(scope, obj, agent),
            AtHeads::Roster(machine) => seats.roster_keys(obj, machine),
        }
    }
}

/// [`members_at`], each head's seats built with `cache` for the builds below it.
fn members_at_c<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    members_at_how(p, law, spec, obj, heads, scope, AtHeads::Holders, cache)
}

/// The seats over `obj` at the row's heads, read as `how` says: [`members_at_c`], or the holders whose seat is a machine's place.
#[allow(clippy::too_many_arguments)]
fn members_at_how<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    how: AtHeads,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    members_at_all(p, law, spec, obj, heads, &[(scope, how)], cache).pop().unwrap_or_default()
}

/// [`members_at_how`] for several questions at the same heads, answered by ONE build of the seats there, which is what each costs.
fn members_at_all<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    asked: &[(&str, AtHeads)],
    cache: Option<&MembersAt<R>>,
) -> Vec<BTreeSet<R::Key>> {
    let nobody = || asked.iter().map(|_| BTreeSet::new()).collect();
    // as members_in over p's rows with p's closure, read by index: a head's past is taken whole once
    let g = p.graph();
    let anc = p.ancestors();
    let void = cache.map(|c| c.current_void()).unwrap_or_default();
    let heads = counted_heads(law, heads, &|h| g.idx(h).map(|i| g.row(i)), &|a, b| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    });
    // the void changes are no heads (the ruling of 2026-11-27)
    let mut hs: Vec<usize> = Vec::new();
    for h in heads.iter().filter(|h| !void.contains(*h)) {
        let Some(hi) = g.idx(h).filter(|hi| anc.binary_search(hi).is_ok()) else { return nobody() };
        hs.push(hi);
    }
    if hs.is_empty() {
        return nobody();
    }
    // a head naming a founding record of a family of several is read as the family's genesis head, whose past is its own alone
    // (CC 2.4.1.1 "Which record begins a self"; the ruling of 2026-12-18; the reference is `seat.one_head_state`, which rewrites the
    // heads and the objects). The family is read over the rows of THIS past alone: a row concludes from its own past, so the same
    // answer in every arrival order (the model builds the reading's State over the row's concluded past). A record whose family
    // the past does not complete is its own head.
    let hm = head_map(law, anc.iter().map(|&q| g.row(q)));
    let alias_ix = |i: usize| hm.get(g.row(i).id()).and_then(|h| g.idx(h)).unwrap_or(i);
    if !hm.is_empty() {
        for h in hs.iter_mut() {
            *h = alias_ix(*h);
        }
        hs.sort_unstable();
        hs.dedup_by(|a, b| a == b);
    }
    let aobj = alias_obj(&hm, obj.clone());
    let obj = &aobj;
    let rows: Vec<&R> = anc.iter().map(|&q| g.row(q)).collect();
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let in_past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    // the union of the heads' pasts, the void changes apart: several heads are folded by the seats over it
    // (Seats::tips_fold, the guarded fold of CC 2.7.8), not intersected
    let hpast: Vec<BTreeSet<usize>> =
        if hm.is_empty() { Vec::new() } else { hs.iter().map(|&hi| head_anc(g, &hm, hi)).collect() };
    let at = |q: usize| {
        !void.contains(g.row(q).id())
            && hs
                .iter()
                .enumerate()
                .any(|(n, &hi)| q == hi || if hm.is_empty() { g.ancestors(hi).has(q) } else { hpast[n].contains(&q) })
    };
    // read with the heads' rows: the acceptances in the row's own past that complete a seat placed there (a seat is
    // two consents: the ruling of 2026-11-26 on acceptances, (a)), and the withdrawals in that past (a leaving, a
    // laying down: a withdrawal is no counted change, so no head is read through)
    let at_row = |q: &R| g.idx(q.id()).is_some_and(at);
    let sg = signs_by_past(&rows, &in_past, law, spec);
    let lv = leaves_by_past(&rows, &in_past, law, spec, &sg);
    let acc: BTreeSet<&R::Id> =
        completing(&rows, law, &by, obj, &at_row, &in_past, &sg, &lv).iter().map(|q| q.id()).collect();
    // a self roster's change in the heads' past stands by its answers ([`quorum_standing`]), which are after it: the
    // answers the row holds of those changes are read with them (a head is the last landed row, and the row naming it
    // holds the answers that landed it)
    let ans: BTreeSet<&R::Id> = anc
        .iter()
        .copied()
        .filter(|&q| {
            let a = g.row(q);
            a.seat_kind() == SeatKind::Answer
                && !at(q)
                && !void.contains(a.id())
                && a.answers().and_then(|o| g.idx(o)).is_some_and(&at)
        })
        .map(|q| g.row(q).id())
        .collect();
    // every first record of one key is the ONE head of its list, so a reading that holds the head holds every first record of it
    // among the rows of this past: the first key's place on the list is read from them all (`KEY_KIND.md` 5d), whichever of them
    // a row names. The reference is `seat._with_first_records`
    let first_record =
        |q: usize| !void.contains(g.row(q).id()) && hm.get(g.row(q).id()).and_then(|h| g.idx(h)).is_some_and(at);
    let read = |q: usize| {
        at(q)
            || first_record(q)
            || g.row(q).seat_kind() == SeatKind::Withdraw
            || acc.contains(g.row(q).id())
            || ans.contains(g.row(q).id())
    };
    let sc = concluded_in(g.order(), anc.iter().filter(|&&q| read(q)).map(|&q| g.row(q)));
    let sc = signed_beside(sc, &rows, &in_past, law, spec, obj, &at_row, &sg);
    // the heads a count read again is given ([`MembersAt`]'s `recount_heads`) are that one row's: the changes behind its heads are
    // counted at their own
    let given = cache.and_then(|c| c.recount_heads.borrow_mut().take());
    let seats = Seats::build(&sc, law, spec, None, None, cache);
    let out = asked.iter().map(|(scope, how)| how.read(&seats, obj, scope)).collect();
    if let Some(c) = cache {
        *c.recount_heads.borrow_mut() = given;
    }
    out
}

/// The acceptances among `rows` (a counted row's own past, by index) that complete a seat placed at a head
/// (`at`: in that head's past), read with the head's rows (a seat is two consents: the ruling of 2026-11-26 on
/// acceptances, (a)). Each is signed by the key its offer seats (never a cosignature, never another key's row),
/// of an offer at the head (no seat is created from outside the heads), the offer not ended among `rows`: a
/// withdrawal of it or of the acceptance, a counted removal of the key with the offer in its past, or the key's
/// own end of its stay with the offer in its past. In a private room a key whose stay ended completes nothing. `signs`: who signed a row; `ends`: whose seats a
/// leaving ends ([`leaves`]).
#[allow(clippy::too_many_arguments)]
fn completing<'a, R: SeatRow>(
    rows: &[&'a R],
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &R>,
    obj: &ObjOf<R>,
    at: &dyn Fn(&R) -> bool,
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    signs: &dyn Fn(&R) -> BTreeSet<R::Key>,
    ends: &dyn Fn(&R) -> BTreeSet<R::Key>,
) -> Vec<&'a R> {
    let private = row_of(by, obj).is_some_and(|f| community(by, obj) && f.private_room());
    let mut out = Vec::new();
    for &a in rows {
        if at(a) || a.seat_kind() != SeatKind::Accept {
            continue;
        }
        let Some(&o) = a.of().and_then(|o| by.get(o)) else { continue };
        if !at(o) || o.seat_kind() != SeatKind::Offer {
            continue;
        }
        // an acceptance is its person's, from any live device: the keys it signs as that the offer seats
        let ks: Vec<R::Key> = signs(a).into_iter().filter(|k| o.to().contains(k)).collect();
        let stands = ks.iter().any(|k| {
            !rows.iter().any(|q| match q.seat_kind() {
                SeatKind::Withdraw => {
                    q.target().is_some_and(|t| t == o.id() || t == a.id())
                        || (ends(*q).contains(k)
                            && stay_end_as(
                                law,
                                by,
                                q,
                                k,
                                &|x: &R| by.contains_key(x.id()) && past(x.id(), q.id()),
                                signs,
                            )
                            .as_ref()
                                == Some(obj)
                            && (private || past(o.id(), q.id())))
                }
                SeatKind::Unseat => q.to().contains(k) && q.obj() == o.obj() && past(o.id(), q.id()),
                _ => false,
            })
        });
        if stands {
            out.push(a);
        }
    }
    out
}

/// `void`, and every counted change of `acts` built on one in it (a head it names in it), but those `stop` keeps.
fn built_closure<R: SeatRow>(
    g: &Graph<'_, R>,
    acts: &[usize],
    void: &BTreeSet<usize>,
    stop: &dyn Fn(usize) -> bool,
) -> BTreeSet<usize> {
    let mut out = void.clone();
    loop {
        let more: Vec<usize> = acts
            .iter()
            .copied()
            .filter(|&q| {
                !out.contains(&q)
                    && g.row(q).head().iter().any(|h| g.idx(h).is_some_and(|hi| out.contains(&hi)))
                    && !stop(q)
                    && !g.row(q).merge() // a roster merge is judged by its own count on each tip it names
            })
            .collect();
        if more.is_empty() {
            return out;
        }
        out.extend(more);
    }
}

/// S'' (the ruling of 2026-11-27): the counted changes over the row's object in its past `p` void for it. The only
/// automatic effect of a key signing two things outside an election; it voids a change, never a key.
/// - self-forked: every counted voice of `q` (its signers who are members at its heads) has, in `p`, acknowledged a
///   counted change `q` is behind (every head `q` names strictly in the past of that change's own heads, `q` not in
///   its past);
/// - T at the fork point: a self-forked `q` is void only where, of the members seated at its heads, those who
///   signed only the other side (the rows without `q` in their past on a line through a change `q` is behind)
///   outnumber those who signed only `q`'s side (`q` and the rows built on it); equal, none on either side included,
///   neither is void, so depth decides nothing; only counted changes count, through their counted voices; only
///   changes on a side (the competing line by heads back to the fork point, and what is built on it; never a row a
///   side merely cites); only a voice resting on a seat held at the fork point, or granted by an offer not on `q`'s
///   side and not self-forked; a key's yes on an offer seating it counts for neither side; a merge of both lines is
///   on neither;
/// - built on: a counted change naming a void head is void with it, unless rescued (the head rules, ruled
///   2026-11-30): a voice of it never voiced a self-forked change, signed only one side, and was a member at its
///   heads (read without the void change); it then counts without the void change.
fn void_changes<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Id> {
    let Some(obj) = p.row().obj() else { return BTreeSet::new() };
    void_changes_in(p.graph(), p.ancestors(), &obj, law, spec, cache)
}

/// [`void_changes`] over the rows `anc` (by index, concluded, closed under their pasts) for object `obj`: the past
/// of a counting row, or the rows a reader's roster holds ([`roster_void`]).
fn void_changes_in<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    anc: &[usize],
    obj: &ObjOf<R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Id> {
    // every founding record of one key is the one genesis head: a change over either is over `obj`
    let hm = head_map(law, anc.iter().map(|&q| g.row(q)));
    let obj = &alias_obj(&hm, obj.clone());
    let counted =
        |q: usize| LineSpec::<R>::counted_act(&SeatLine, g.row(q)).is_some_and(|(o, _)| alias_obj(&hm, o) == *obj);
    let acts: Vec<usize> = anc.iter().copied().filter(|&q| counted(q)).collect();
    if acts.is_empty() {
        return BTreeSet::new();
    }
    let held: BTreeSet<usize> = anc.iter().copied().collect();
    let by: BTreeMap<&R::Id, &R> = anc.iter().map(|&q| (g.row(q).id(), g.row(q))).collect();
    // per change: its counted voices, and the members at its heads
    let mut info: BTreeMap<usize, (BTreeSet<R::Key>, BTreeSet<R::Key>)> = BTreeMap::new();
    for &q in &acts {
        let qa: Vec<usize> = in_past_of(g, anc.iter().copied(), q);
        let pq = Past::new(g, q, &qa);
        let qr = g.row(q);
        let mem = members_at_with(&pq, law, spec, obj, qr.head(), "member", cache);
        let v: BTreeSet<R::Key> = voices_with(qr, &pq, spec).into_iter().filter(|k| mem.contains(k)).collect();
        info.insert(q, (v, mem));
    }
    // heads strictly in the past of a held row's (a head not held is in no row's past here)
    // a head naming a record of a family of several is read as the family's genesis head (CC 2.4.1.1; the ruling of 2026-12-18;
    // `seat.one_head_state` rewrites the heads), so a change on the second record is behind a change that names the first
    let ah = |h: &R::Id| -> R::Id { hm.get(h).unwrap_or(h).clone() };
    let older = |hs: &[R::Id], than: &[R::Id]| {
        !hs.is_empty()
            && hs.iter().all(|h| {
                let h = ah(h);
                than.iter().any(|t| g.idx(&ah(t)).is_some_and(|ti| held.contains(&ti) && g.id_in_past(&h, ti)))
            })
    };
    let behind = |q: usize, c: usize| c != q && !g.in_past(q, c) && older(g.row(q).head(), g.row(c).head());
    // each voice's rows over the object
    let keys: BTreeSet<&R::Key> = info.values().flat_map(|(v, _)| v.iter()).collect();
    let mut signed: BTreeMap<&R::Key, Vec<usize>> = BTreeMap::new();
    for k in keys {
        let rows: Vec<usize> = anc
            .iter()
            .copied()
            .filter(|&a| {
                signed_by(g.row(a), k)
                    && object_of(g.row(a), &|i| by.get(i).copied()).map(|x| alias_obj(&hm, x)).as_ref() == Some(obj)
            })
            .collect();
        signed.insert(k, rows);
    }
    let none = Vec::new();
    // the changes q is behind that k acknowledged by a row without q in its past (a merge of both lines is no fork)
    let forked_by = |q: usize, k: &R::Key| -> Vec<usize> {
        signed
            .get(k)
            .unwrap_or(&none)
            .iter()
            .copied()
            .filter(|&a| a != q && !g.in_past(q, a))
            .flat_map(|a| acts.iter().copied().filter(move |&c| (c == a || g.in_past(c, a)) && behind(q, c)))
            .collect()
    };
    let forked = |q: usize| {
        let v = &info[&q].0;
        !v.is_empty() && v.iter().all(|k| !forked_by(q, k).is_empty())
    };
    let out: BTreeSet<usize> = acts.iter().copied().filter(|&q| forked(q)).collect();
    if out.is_empty() {
        return BTreeSet::new();
    }
    // the changes q is behind (the other side's line)
    let line = |q: usize| -> Vec<usize> { acts.iter().copied().filter(|&c| behind(q, c)).collect() };
    // T at q's fork point: of the members seated at q's heads, those who voiced only the other side against those who
    // voiced only q's side (the fourth attack's tightening, the Constitution's reading of T):
    // - only counted changes count, through their counted voices (a post, an acknowledgement or an acceptance is no
    //   voice);
    // - only changes on a side: q's side is q and the changes built on it; the other side is the competing line (the
    //   changes q is behind and those they name as heads, back to the fork point) and the changes built on it; a row a
    //   side merely cites is not on it; a merge of both lines is on neither;
    // - only standing: a voice counts where the key held the seat it rests on (a member's seat; a duty for a
    //   duty-counted change) at the fork point, or holds it by an offer that is not on q's side and not self-forked;
    // - the beneficiary of an offer (its yes on the offer seating it) counts for neither side.
    let declared_here = declared(&by, obj);
    let t_void = |q: usize| {
        let mem = &info[&q].1;
        let qr = g.row(q);
        let hs: Vec<usize> = qr.head().iter().filter_map(|h| g.idx(h)).collect();
        let at_fp = |a: usize| hs.iter().any(|&h| a == h || g.in_past(a, h));
        let lq = line(q);
        let qa: Vec<usize> = in_past_of(g, anc.iter().copied(), q);
        let pq = Past::new(g, q, &qa);
        let duty_fp = members_at_with(&pq, law, spec, obj, qr.head(), "duty", cache);
        // the competing line, by heads, back to the fork point
        let mut chain: BTreeSet<usize> = BTreeSet::new();
        let mut todo: Vec<usize> = lq.clone();
        while let Some(x) = todo.pop() {
            if at_fp(x) || !held.contains(&x) || !chain.insert(x) {
                continue;
            }
            todo.extend(g.row(x).head().iter().filter_map(|h| g.idx(h)));
        }
        let pool: &[usize] = &acts;
        let rows: Vec<usize> = pool
            .iter()
            .copied()
            .filter(|&a| !at_fp(a) && object_of(g.row(a), &|i| by.get(i).copied()).as_ref() == Some(obj))
            .collect();
        // k's voice on `a` relies on the seat of the bodies given: a row's own, or ONE door of a union row at a time
        let standing = |k: &R::Key, a: usize, bodies: &[&str]| -> bool {
            let duty = |b: &str| b == "duty";
            if bodies.iter().any(|&b| if duty(b) { duty_fp.contains(k) } else { mem.contains(k) }) {
                return true;
            }
            anc.iter().copied().any(|o| {
                let or = g.row(o);
                let fits = or.scope().is_some_and(|s| {
                    bodies.iter().any(|&b| {
                        if duty(b) {
                            law.is_duty(s.as_ref(), &declared_here)
                        } else {
                            s.as_ref() == "member"
                        }
                    })
                });
                or.seat_kind() == SeatKind::Offer
                    && fits
                    && or.to().contains(k)
                    && (o != q && !g.in_past(q, o) && !out.contains(&o) && g.in_past(o, a))
            })
        };
        let keys = |a: usize| -> BTreeSet<R::Key> {
            let r = g.row(a);
            if r.seat_kind() == SeatKind::Accept {
                return BTreeSet::new();
            }
            let mut ks = match info.get(&a) {
                Some((v, _)) => v.clone(),
                None => signers(r),
            };
            if r.seat_kind() == SeatKind::Offer {
                ks.retain(|k| !r.to().contains(k)); // the beneficiary is no evidence for its side
            }
            let bodies = line_bodies(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), r);
            if !union_row(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), r) {
                return ks.into_iter().filter(|k| mem.contains(k) && standing(k, a, &bodies)).collect();
            }
            // a union row (CC 4.5.13: "either count"): each door is judged on its own. The voices standing on THAT
            // door's line count for the row, and only where that door's count is met with them alone; a standing
            // on one line never carries a count on the other
            let qa: Vec<usize> = in_past_of(g, anc.iter().copied(), a);
            let pa = Past::new(g, a, &qa);
            let mut out: BTreeSet<R::Key> = BTreeSet::new();
            for &d in &bodies {
                let vs: BTreeSet<R::Key> =
                    ks.iter().filter(|k| mem.contains(*k) && standing(k, a, &[d])).cloned().collect();
                let void: BTreeSet<R::Key> = ks.difference(&vs).cloned().collect();
                if !vs.is_empty() && door_met(&pa, law, spec, d, &void, None) {
                    out.extend(vs);
                }
            }
            out
        };
        let mut km: BTreeSet<R::Key> = BTreeSet::new();
        let mut ko: BTreeSet<R::Key> = BTreeSet::new();
        for &a in &rows {
            let mine = (a == q || g.in_past(q, a)) && !lq.iter().any(|&c| g.in_past(c, a));
            let other = a != q
                && !g.in_past(q, a)
                && !g.in_past(a, q)
                && (chain.contains(&a) || lq.iter().any(|&c| g.in_past(c, a)));
            if mine {
                km.extend(keys(a));
            } else if other {
                ko.extend(keys(a));
            }
        }
        ko.difference(&km).count() > km.difference(&ko).count()
    };
    let tv: BTreeSet<usize> = out.iter().copied().filter(|&q| t_void(q)).collect();
    // a change built on a void one is void with it, unless RESCUED (the head rules, ruled 2026-11-30): a voice of it
    // never voiced a self-forked change, signed only one side, and was a member at its heads. It then counts without
    // the void change (naming a void change as a head adopts nothing); naming both lines is not enough
    let lines: BTreeMap<usize, Vec<usize>> = tv.iter().map(|&f| (f, line(f))).collect();
    let forked_voices: BTreeSet<R::Key> = out.iter().flat_map(|q| info[q].0.iter().cloned()).collect();
    // the sides of f's fork a counted voice k signed, `b` (the row judged) apart: f's (f and what is built on it),
    // the other (the changes f is behind and what is built on them); a merge of both lines is on neither
    let both_sides = |k: &R::Key, f: usize, b: usize| -> bool {
        let l = &lines[&f];
        let (mut on_f, mut on_o) = (false, false);
        for &x in &acts {
            if x == b || !info[&x].0.contains(k) {
                continue;
            }
            let fx = x == f || g.in_past(f, x);
            let ox = l.iter().any(|&c| x == c || g.in_past(c, x));
            if fx && !ox {
                on_f = true;
            } else if ox && !fx {
                on_o = true;
            }
        }
        on_f && on_o
    };
    let rescued = |b: usize| -> bool {
        let forks: Vec<usize> = in_past_of(g, tv.iter().copied(), b);
        let gone = |x: usize| forks.iter().any(|&f| x == f || g.in_past(f, x));
        // a member at its heads read without the void changes and what is built on them: a seat a void change
        // gives is no standing for the rescue; of the body the row counts (a duty withdrawal's duty holders)
        let br = g.row(b);
        let heads: Vec<R::Id> = br.head().iter().filter(|h| g.idx(h).is_none_or(|hi| !gone(hi))).cloned().collect();
        if heads.is_empty() {
            return false;
        }
        let ba: Vec<usize> = anc.iter().copied().filter(|&x| g.in_past(x, b) && !gone(x)).collect();
        let pb = Past::new(g, b, &ba);
        let bodies = line_bodies(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), br);
        // (no cache: the members here are read over a past without the void changes)
        let usable = |k: &R::Key| !forked_voices.contains(k) && forks.iter().all(|&f| !both_sides(k, f, b));
        let vb = voices_with(br, &pb, spec);
        if union_row(law, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), br) {
            // a union row (CC 4.5.13: "either count") is rescued door by door: the voices of a member of THAT door's
            // body, never forking, rescue it only where that door's count is met with them alone
            return bodies.iter().any(|&d| {
                let md = members_at(&pb, law, spec, obj, &heads, d);
                let ud: BTreeSet<R::Key> = vb.iter().filter(|k| md.contains(*k) && usable(k)).cloned().collect();
                let void: BTreeSet<R::Key> = vb.difference(&ud).cloned().collect();
                !ud.is_empty() && door_met(&pb, law, spec, d, &void, Some(&heads))
            });
        }
        let mem: BTreeSet<R::Key> =
            bodies.iter().flat_map(|&body| members_at(&pb, law, spec, obj, &heads, body)).collect();
        vb.into_iter().filter(|k| mem.contains(k)).any(|k| usable(&k))
    };
    built_closure(g, &acts, &tv, &rescued).into_iter().map(|i| g.row(i).id().clone()).collect()
}

/// S'' over the rows a reader's roster holds (`c`'s concluded rows), for each object a counted act is over, as if
/// one row had them all in its past: the changes the roster leaves out (they neither add nor remove members).
fn roster_void<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    reader: Option<&BTreeSet<R::Id>>,
) -> BTreeSet<usize> {
    let hm = head_map(law, c.cs().iter().map(|&i| c.g.row(i)));
    let objs: BTreeSet<ObjOf<R>> = c
        .cs()
        .iter()
        .filter_map(|&i| LineSpec::<R>::counted_act(&SeatLine, c.g.row(i)).map(|(o, _)| alias_obj(&hm, o)))
        .collect();
    let cache = MembersAt::<R>::default();
    if let Some(rv) = reader {
        *cache.rvoid.borrow_mut() = rv.clone();
    }
    let mut out = BTreeSet::new();
    for obj in &objs {
        for id in void_changes_in(&c.g, c.cs(), obj, law, spec, Some(&cache)) {
            if let Some(i) = c.g.idx(&id) {
                out.insert(i);
            }
        }
    }
    out
}

/// The counted changes void for a reader's own counted row `a` (index in `c`): the line does not take them as
/// acknowledged by it (a fork head it had to name).
fn ack_void<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    a: usize,
    reader: Option<&BTreeSet<R::Id>>,
) -> BTreeSet<usize> {
    // in the rows concluded for a reader, the changes its line voided are left out of its own counted rows too, and
    // the row's own void is read with them (the reference's _ack_void reads the same)
    let mut out: BTreeSet<usize> = reader.map(|rv| rv.iter().filter_map(|i| c.g.idx(i)).collect()).unwrap_or_default();
    let ar = c.g.row(a);
    // one rule for bundles and rosters: an acknowledgement settles only if the acknowledged change counts over that
    // acknowledgement row's own past, so an explicit acknowledgement reads S'' over its own past too, over the room
    // it names, as a counted row does over its object
    let explicit = if ar.seat_kind() == SeatKind::Ack { ar.room() } else { None };
    if LineSpec::<R>::counted_act(&SeatLine, ar).is_none() && explicit.is_none() {
        return out;
    }
    let anc: Vec<usize> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, a)).collect();
    let pa = Past::new(&c.g, a, &anc);
    let cache = MembersAt::<R>::default();
    if let Some(rv) = reader {
        *cache.rvoid.borrow_mut() = rv.clone();
    }
    let v = match explicit {
        Some(room) => void_changes_in(&c.g, &anc, &room, law, spec, Some(&cache)),
        None => void_changes(&pa, law, spec, Some(&cache)),
    };
    out.extend(v.iter().filter_map(|i| c.g.idx(i)));
    out
}

/// The rows as they conclude for reader `own` (the ruling of 2026-11-27, the reader-line exclusion): the changes
/// void for it by its line are left out of every counting row's fold and heads, so a count that stands for this
/// reader and not for a reader with no row concludes, and one refused for it does not (CC 2.7.9: "A reader's own
/// acknowledged head closes older heads for that reader only"). Returns the rows so concluded and the changes void
/// for the reader; build its roster with [`Seats::for_reader`].
///
/// With `own` `None`, the rows as they conclude for a reader with no row of its own: only the concurrent founders'
/// amendments it holds are read in (`held_pairs`, C2). Every reader holds the rows it is given, so a roster is
/// built over what this returns (with [`Seats::new`] where `own` is `None`).
pub fn for_reader<'a, R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    own: Option<&R::Key>,
) -> (Concluded<'a, R>, BTreeSet<R::Id>) {
    let rv: BTreeSet<R::Id> = match own {
        Some(own) => {
            let hm = head_map(law, c.cs().iter().map(|&i| c.g.row(i)));
            line::void_except_p(
                c,
                &StrictSeatLine { law, spec, hm: &hm },
                &|a, b| head_id_in_past(c, &hm, a, b),
                Some(own),
                |_| true,
                |_| false,
                &|a: usize| ack_void(c, law, spec, a, None),
            )
            .into_iter()
            .map(|i| c.g.row(i).id().clone())
            .collect()
        }
        None => BTreeSet::new(),
    };
    let pairs = held_pairs(c);
    let ends = own.map(|k| reader_ends(c, law, spec, k, None)).unwrap_or_default();
    if rv.is_empty() && pairs.is_empty() && ends.is_empty() {
        return (c.clone(), rv);
    }
    let cache = MembersAt::<R>::default();
    *cache.rvoid.borrow_mut() = rv.clone();
    *cache.rpairs.borrow_mut() = pairs;
    *cache.rends.borrow_mut() = ends;
    // one memo of the device lists read, for the whole pass, as [`conclude`] has
    let own_memo = RosterMemo::default();
    let spec = &crate::cut::WithRosters::new(spec, &own_memo);
    let rows: Vec<&'a R> = c.g.rows().to_vec();
    // a roster merge is concluded as for every reader: its count is on each named tip, reader-independent, and a tip
    // the reader holds void does not block it
    let rc = crate::layers::conclude(
        rows,
        |p| {
            if p.row().merge() {
                return c.g.idx(p.row().id()).is_some_and(|i| c.cs().contains(&i));
            }
            seat_rule_with(p, law, spec, &|_| true, Some(&cache), None)
        },
        None,
    );
    (rc, rv)
}

/// The concurrent founders' amendments the rows `c` hold (CC 2.7.8's wait, read for the reader holding them): pairs
/// of concluded record versions seating founders over one room ([`SeatRow::role`] `founder`, a `to`), neither in
/// the other's past, with no record version of that room naming both.
fn held_pairs<R: SeatRow>(c: &Concluded<'_, R>) -> Vec<HeldPair<R>> {
    let g = &c.g;
    let vs: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| {
            let q = g.row(i);
            q.seat_kind() == SeatKind::Offer
                && q.conf() == Some(Conf::Group)
                && q.scope().is_some_and(|s| s.as_ref() == "record")
                && q.obj().is_some()
        })
        .collect();
    let seating: Vec<usize> = vs
        .iter()
        .copied()
        .filter(|&i| role_of(g.row(i)).is_some_and(|x| x.as_ref() == "founder") && !g.row(i).to().is_empty())
        .collect();
    let mut out = Vec::new();
    for (n, &a) in seating.iter().enumerate() {
        for &b in &seating[n + 1..] {
            let (ra, rb) = (g.row(a), g.row(b));
            if ra.obj() != rb.obj() || g.in_past(a, b) || g.in_past(b, a) {
                continue;
            }
            if vs.iter().any(|&q| g.row(q).obj() == ra.obj() && g.in_past(a, q) && g.in_past(b, q)) {
                continue;
            }
            let ks: BTreeSet<R::Key> = ra.to().iter().chain(rb.to().iter()).cloned().collect();
            let Some(o) = ra.obj() else { continue };
            out.push((ra.id().clone(), rb.id().clone(), ks, o));
        }
    }
    out
}

/// The seat ends behind reader `own`'s line (the Constitution's ruling on H4: a lay-down is a roster change: it
/// names the newest counted changes over its room and sits on the reader's line by them): each withdrawal of a
/// seat over a community whose newest named counted changes (the room's founding row where it names none) are all
/// strictly in the past of the own heads of a counted act on the reader's line, it not in that act's past (the
/// sibling-safe line). Such an end is no vacancy end for that reader. The line is read as the reader's roster
/// reads it: a counted row the reader signed does not acknowledge the changes void for it ([`ack_void`], with
/// `reader` the changes void for the reader where `c` holds the rows concluded for it).
pub(crate) fn reader_ends<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    own: &R::Key,
    reader: Option<&BTreeSet<R::Id>>,
) -> BTreeSet<R::Id> {
    let g = &c.g;
    let by: BTreeMap<&R::Id, &R> = c.cs().iter().map(|&i| (g.row(i).id(), g.row(i))).collect();
    let hm = head_map(law, c.cs().iter().map(|&i| g.row(i)));
    let all_rows: Vec<&R> = c.cs().iter().map(|&i| g.row(i)).collect();
    let in_p = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    let sg = signs_by_past(&all_rows, &in_p, law, spec);
    let mut lines: BTreeMap<ObjOf<R>, Vec<usize>> = BTreeMap::new();
    let mut out = BTreeSet::new();
    for &w in c.cs() {
        let wr = g.row(w);
        if wr.seat_kind() != SeatKind::Withdraw {
            continue;
        }
        let Some(t) = wr.target().and_then(|t| by.get(t)).copied() else { continue };
        if !matches!(t.seat_kind(), SeatKind::Offer | SeatKind::Accept) {
            continue;
        }
        let Some(room) = object_of(t, &|i| by.get(i).copied()) else { continue };
        if !community(&by, &room) {
            continue;
        }
        // CC 4.5.13 (ruled, pin rc24 0e67aeec): an end a holder signs of their own seat binds every reader that holds it, whatever head the
        // reader has acknowledged, as a resignation does: a withdrawal signed by the holder, or by a live device of the holder's person,
        // of the holder's own seat is never behind a line. What stays is an end somebody else signs (a conferrer's withdrawal of the
        // offer another holds the seat by).
        let holders: BTreeSet<R::Key> = if t.seat_kind() == SeatKind::Offer {
            t.to().iter().cloned().collect()
        } else {
            BTreeSet::from([t.signer().clone()])
        };
        if sg(wr).iter().any(|k| holders.contains(k)) {
            continue;
        }
        let line = lines.entry(room.clone()).or_insert_with(|| {
            line::own_line_with_p(
                c,
                &StrictSeatLine { law, spec, hm: &hm },
                &|a, b| head_id_in_past(c, &hm, a, b),
                Some(own),
                &room,
                &|a: usize| ack_void(c, law, spec, a, reader),
            )
        });
        if line.is_empty() {
            continue;
        }
        // its heads: the newest counted changes among the rows it names, else the room's founding row
        let declared_r = declared(&by, &room);
        let named: Vec<usize> = wr
            .names()
            .iter()
            .filter_map(|n| g.idx(n))
            .filter(|&q| {
                change(law, g.row(q), &room, Some(declared_r.as_slice()), &|i: &R::Id| g.idx(i).map(|x| g.row(x)))
            })
            .collect();
        let mut hs: Vec<usize> =
            named.iter().copied().filter(|&a| !named.iter().any(|&b| a != b && g.in_past(a, b))).collect();
        if hs.is_empty() {
            match &room {
                Obj::Row(id) => hs.extend(g.idx(id)),
                Obj::Key(_) => continue,
            }
        }
        let behind = line.iter().any(|&a| {
            !g.in_past(w, a)
                && w != a
                && hs.iter().all(|&h| g.row(a).head().iter().any(|ah| g.idx(ah).is_some_and(|ai| g.in_past(h, ai))))
        });
        // behind the line, and in the past of none of its acts: an act on the line built on it (an opening's seating
        // the reader acknowledged) brings it onto the line (r104)
        let on_line = line.iter().any(|&a| g.in_past(w, a));
        if behind && !on_line {
            out.insert(wr.id().clone());
        }
    }
    out
}

/// [`members_at`] over any concluded rows, with the closure given as `past(a, b)`: a in the past of b.
pub fn members_in<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
) -> BTreeSet<R::Key> {
    members_in_scopes(rows, past, law, spec, obj, heads, &[scope]).pop().unwrap_or_default()
}

/// [`members_in`] for several scopes at once, in the order given: the seats at each head are walked once and
/// read for every scope.
pub fn members_in_scopes<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scopes: &[&str],
) -> Vec<BTreeSet<R::Key>> {
    members_in_scopes_with(rows, past, law, spec, obj, heads, scopes, None)
}

/// [`members_in_scopes`], sharing what a reading has judged of a family's lone landings ([`LoneMemo`]).
#[allow(clippy::too_many_arguments)]
pub(crate) fn members_in_scopes_with<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scopes: &[&str],
    judged: Option<&LoneMemo<R::Id>>,
) -> Vec<BTreeSet<R::Key>> {
    seats_in_scopes_with(rows, past, law, spec, obj, heads, scopes, judged, false).into_iter().map(|x| x.0).collect()
}

/// The keys over `obj` at the heads that are in no count of `scope`, read over `rows` as [`members_in_scopes`] reads the seats: an AI
/// agent's seat ([`AGENT`]), a node's seat ([`NODE`]), and a seat of `scope` or `member` that is an agent's place; over a list of keys,
/// the keys whose place on the list is a machine's. What a window's base leaves out ([`crate::window`]), the same keys
/// [`agents_at_with`] gives a counted row. The reference is `seat.agents_at`.
#[allow(clippy::too_many_arguments)]
pub(crate) fn uncounted_in_scope_with<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    judged: Option<&LoneMemo<R::Id>>,
) -> BTreeSet<R::Key> {
    if !may_be_uncounted(law, rows) {
        return BTreeSet::new(); // no seat of those scopes and no word of any key: nothing is out of the count
    }
    seats_in_scopes_with(rows, past, law, spec, obj, heads, &[scope], judged, true)
        .pop()
        .map(|x| x.1)
        .unwrap_or_default()
}

/// Whether some key can be in no count over `rows`: a row of scope [`AGENT`] or [`NODE`], or a key's own word ([`word_of`]).
fn may_be_uncounted<R: SeatRow>(law: &SeatLaw, rows: &[&R]) -> bool {
    rows.iter().any(|q| {
        q.scope().is_some_and(|s| s.as_ref() == AGENT || s.as_ref() == NODE)
            || word_of(law, *q).is_some()
            || q.to().iter().any(|k| q.held_kinds(k).is_some())
    })
}

/// In ONE walk of the seats at the heads, for each scope of `scopes`: its holders ([`members_in_scopes`]) and, where `uncounted`, the
/// keys in no count of it ([`uncounted_in_scope_with`]; empty otherwise).
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
pub(crate) fn seats_in_scopes_with<R: SeatRow, S: CutSpec<R>>(
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scopes: &[&str],
    judged: Option<&LoneMemo<R::Id>>,
    uncounted: bool,
) -> Vec<(BTreeSet<R::Key>, BTreeSet<R::Key>)> {
    let state = judged.map(MembersAt::with_lone);
    let Some(sc) = rows_at_heads(rows, past, law, spec, obj, heads) else {
        return scopes.iter().map(|_| (BTreeSet::new(), BTreeSet::new())).collect();
    };
    let seats = Seats::build(&sc, law, spec, None, None, state.as_ref());
    if !(uncounted && may_be_uncounted(law, rows)) {
        return scopes.iter().map(|scope| (seats.holders(scope, obj, None), BTreeSet::new())).collect();
    }
    // the seats of the two machine scopes, each read only where some row is of that scope
    let has = |sc: &str| rows.iter().any(|q| q.scope().is_some_and(|s| s.as_ref() == sc));
    let mut machines: BTreeSet<R::Key> = BTreeSet::new();
    for sc in [AGENT, NODE] {
        if has(sc) {
            machines.extend(seats.holders(sc, obj, None));
        }
    }
    let get = |i: &R::Id| rows.iter().copied().find(|q| q.id() == i);
    let list = is_self_kind(kind_of(law, &get, obj));
    // a list of keys: the scope its first record states
    let own = match obj {
        Obj::Row(g) if list => get(g).and_then(|g| g.scope()),
        _ => None,
    };
    // a room: the machines of its roster, less a key that also holds a seat in a person's place: that seat is a person's and stays in the base, whether or not
    // the machine's seat stands (`KEY_IN_ROOM.md` 4; its key casts no vote: [`Persons::count`])
    if !list {
        machines.extend(seats.roster_keys(obj, true));
        for k in seats.roster_keys(obj, false) {
            machines.remove(&k);
        }
    }
    scopes
        .iter()
        .map(|scope| {
            let mut out = machines.clone();
            if list {
                out.extend(seats.placed(own.as_ref().map_or(*scope, |w| w.as_ref()), obj, false));
            } else if !matches!(*scope, "member" | "founder" | AGENT | NODE) {
                out.extend(seats.placed(scope, obj, true));
            }
            (seats.holders(scope, obj, None), out)
        })
        .collect()
}

/// `sc`, the rows read at a roster's heads (`at`) and those read beside them, with who signed the ones beside them given ([`Concluded::with_signed`]): each
/// leaving of room `obj` (a resignation, a withdrawal of a seat, of an acceptance or of a removal there) and each acceptance, read by `sg` ([`signs_by_past`]) over
/// `rows`, the whole past the heads are named in. The heads' rows need not hold the list that says whose device signed, or the seat that made the key a
/// machine's. Nothing is given where `rows` hold no list of keys and no machine: every key is then its own, whatever the set holds. The one place the seats at
/// a head learn it, for every reading of them. The reference is `seat.seats_at_heads`.
#[allow(clippy::too_many_arguments)]
fn signed_beside<'a, R: SeatRow, S: CutSpec<R>>(
    sc: Concluded<'a, R>,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    at: &dyn Fn(&R) -> bool,
    sg: &dyn Fn(&R) -> BTreeSet<R::Key>,
) -> Concluded<'a, R> {
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let get = |i: &R::Id| by.get(i).copied();
    let of_room = |r: &R| r.obj().as_ref() == Some(obj);
    let beside = |r: &R| match r.seat_kind() {
        SeatKind::Accept => true,
        SeatKind::Withdraw => match r.target() {
            None => r.resigns() && of_room(r),
            Some(t) => get(t).is_some_and(|t| of_room(t) || t.of().and_then(&get).is_some_and(&of_room)),
        },
        _ => false,
    };
    let todo: Vec<usize> = sc.cs().iter().copied().filter(|&i| beside(sc.g.row(i)) && !at(sc.g.row(i))).collect();
    if todo.is_empty() {
        return sc;
    }
    let list = |q: &R| {
        q.seat_kind() == SeatKind::Offer && founding(q) && is_self_kind(kind_of(law, &get, &Obj::Row(q.id().clone())))
    };
    if !(may_be_uncounted(law, rows) || rows.iter().any(|q| list(q))) {
        return sc;
    }
    let signed = todo
        .into_iter()
        .map(|i| {
            let w = sc.g.row(i);
            // (only a resignation is asked whether a machine signed it: which seats it ends)
            let near: Vec<&R> = rows.iter().copied().filter(|q| q.id() != w.id() && past(q.id(), w.id())).collect();
            let machine = w.target().is_none() && w.resigns() && signs_machine(&near, law, spec, w, w.signer());
            let keys = sg(w);
            let leaves = leaves(&near, Some(rows), law, spec, w, &keys);
            (i, crate::layers::Signed { keys, leaves, machine, person: person_by_list(&near, law, spec, w.signer()) })
        })
        .collect();
    sc.with_signed(signed)
}

/// The rows a reading of the seats at `heads` reads among `rows` ([`members_in_scopes`]), as a concluded set ([`signed_beside`]): as [`members_at`], the union of the heads'
/// pasts, folded (not intersected), with the acceptances of the rows given that complete a seat there, their withdrawals, the answers
/// of the list changes among them, and every first record among `rows` of each list a first record of which is read (every first
/// record of one key is the one head of its list: `KEY_KIND.md` 5d; `seat._with_first_records`). `None` with no head, or a head not held.
fn rows_at_heads<'r, R: SeatRow, S: CutSpec<R>>(
    rows: &[&'r R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
) -> Option<Concluded<'r, R>> {
    let heads = counted_heads(law, heads, &|h| rows.iter().copied().find(|q| q.id() == h), past);
    if heads.is_empty() || !heads.iter().all(|h| rows.iter().any(|q| q.id() == h)) {
        return None;
    }
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let at = |q: &R| heads.iter().any(|h| q.id() == h || past(q.id(), h));
    let sg = signs_by_past(rows, past, law, spec);
    let lv = leaves_by_past(rows, past, law, spec, &sg);
    let acc: BTreeSet<&R::Id> = completing(rows, law, &by, obj, &at, past, &sg, &lv).iter().map(|q| q.id()).collect();
    // a self roster's change in the heads' past stands by its answers ([`quorum_standing`]), which are after it: the
    // answers among the rows given of those changes are read with them, as [`members_at`] reads them
    let ans: BTreeSet<&R::Id> = rows
        .iter()
        .copied()
        .filter(|a| {
            a.seat_kind() == SeatKind::Answer && !at(a) && a.answers().and_then(|o| by.get(o)).is_some_and(|o| at(o))
        })
        .map(|a| a.id())
        .collect();
    let families: BTreeSet<Family<R>> =
        rows.iter().copied().filter(|q| at(q)).filter_map(|q| founding_family(law, q)).collect();
    let first_record = |q: &R| !families.is_empty() && founding_family(law, q).is_some_and(|f| families.contains(&f));
    let sub = rows.iter().copied().filter(|q| {
        at(q) || first_record(q) || q.seat_kind() == SeatKind::Withdraw || acc.contains(q.id()) || ans.contains(q.id())
    });
    Some(signed_beside(concluded_in(spec.order(), sub), rows, past, law, spec, obj, &at, &sg))
}

/// [`left_in_past`] for persons: the keys whose own leaving is among `p`, a concluded withdrawal that ends their seat
/// (`leaves`: whose seats it ends, by the party that signed it), of the acceptance or offer that
/// seats them in `scope` over `obj`, with no seating of the key in that scope after it among `p`. A person leaves
/// from any live device. The Python twin is `seat.left_in_past`.
pub fn left_in_past_by<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    scope: &str,
) -> BTreeSet<R::Key> {
    let rows: Vec<&R> = p.rows().collect();
    let in_p = |a: &R::Id, b: &R::Id| p.past(a, b);
    let sg = signs_by_past(&rows, &in_p, law, spec);
    let lv = leaves_by_past(&rows, &in_p, law, spec, &sg);
    let mut out = BTreeSet::new();
    for w in p.rows() {
        if w.seat_kind() != SeatKind::Withdraw {
            continue;
        }
        let sw = lv(w);
        // a resignation names no target: it leaves the member and agent seats the stays it ends give the keys its
        // signer signs as
        if w.target().is_none() && w.resigns() {
            let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
            let ends =
                |m: &R| m.scope().is_some_and(|s| s.as_ref() == scope) || (scope == "member" && m.landing().is_some());
            let near: Vec<&R> = p.rows().filter(|q| p.past(q.id(), w.id())).collect();
            let machine = signs_machine(&near, law, spec, w, w.signer());
            if w.obj().as_ref() == Some(obj)
                && resigned_stays_by(&by, &|a, b| p.past(a, b), w, &sw, &sg, Some((law, machine)))
                    .iter()
                    .any(|o| ends(o))
            {
                for k in &sw {
                    if !seated_after(p, obj, k, w.id(), ends) {
                        out.insert(k.clone());
                    }
                }
            }
            continue;
        }
        let Some(t) = w.target().and_then(|t| p.get(t)) else { continue };
        let ts = w.scope().or(t.scope());
        for k in &sw {
            let role = w.scope().is_none()
                && t.seat_kind() == SeatKind::Offer
                && !founding(t)
                && seat_scopes(t, k, false).iter().any(|s| s.s() == scope);
            if t.obj().is_some_and(|x| x != *obj) || (ts.is_some_and(|s| s.as_ref() != scope) && !role) {
                continue;
            }
            let own = match t.seat_kind() {
                SeatKind::Accept => t.signer() == k || sg(t).contains(k),
                SeatKind::Offer => t.to().contains(k),
                _ => false,
            };
            if own && !seated_after(p, obj, k, w.id(), |m| m.scope().is_some_and(|s| s.as_ref() == scope)) {
                out.insert(k.clone());
            }
        }
    }
    out
}

/// The keys whose own leaving is among `p`: a concluded withdrawal, signed by the key, of the acceptance or
/// offer that seats it in `scope` over `obj`, with no seating of the key in that scope after it among `p`. A
/// version with a key's leaving in its own past does not count that key (`RosterHead.leaving_binds_by_past`),
/// unless a re-admission of the key that has the leaving in its own past is there too. A count over the duty
/// holders also leaves out
/// [`stay_ended_in_past`], which [`count_members`] subtracts.
#[deprecated(note = "reads a leaving by the signing key alone; use `left_in_past_by`, which reads it by person")]
pub fn left_in_past<R: SeatRow>(p: &Past<'_, '_, R>, obj: &ObjOf<R>, scope: &str) -> BTreeSet<R::Key> {
    let mut out = BTreeSet::new();
    for w in p.rows() {
        if w.seat_kind() != SeatKind::Withdraw {
            continue;
        }
        // a resignation names no target: it leaves the member and agent seats the stays it ends give its signer
        if w.target().is_none() && w.resigns() {
            let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
            let ends =
                |m: &R| m.scope().is_some_and(|s| s.as_ref() == scope) || (scope == "member" && m.landing().is_some());
            if w.obj().as_ref() == Some(obj)
                && resigned_stays(&by, &|a, b| p.past(a, b), w).iter().any(|o| ends(o))
                && !seated_after(p, obj, w.signer(), w.id(), ends)
            {
                out.insert(w.signer().clone());
            }
            continue;
        }
        let Some(t) = w.target().and_then(|t| p.get(t)) else { continue };
        // a withdrawal that names a scope leaves that one seat of the row it withdraws (a founder's duty laid down)
        let ts = w.scope().or(t.scope());
        // a withdrawal naming no scope of an admission (not a founding row) leaves every seat it gives its signer: a
        // founders' amendment's founder seat (scope `record`), an admission's founder role
        let role = w.scope().is_none()
            && t.seat_kind() == SeatKind::Offer
            && !founding(t)
            && seat_scopes(t, w.signer(), false).iter().any(|s| s.s() == scope);
        if t.obj().is_some_and(|x| x != *obj) || (ts.is_some_and(|s| s.as_ref() != scope) && !role) {
            continue;
        }
        let own = match t.seat_kind() {
            SeatKind::Accept => t.signer() == w.signer(),
            SeatKind::Offer => t.to().contains(w.signer()),
            _ => false,
        };
        if own && !seated_after(p, obj, w.signer(), w.id(), |m| m.scope().is_some_and(|s| s.as_ref() == scope)) {
            out.insert(w.signer().clone());
        }
    }
    out
}

/// Whether `p` (a counted row's past) holds an offer over `obj` seating `k`, by `seats`, that has the leaving
/// `w` in its own past: a seating of the key after its leaving. The one test of a re-admission, read by
/// [`left_in_past`] and [`stay_ended_in_past`].
fn seated_after<R: SeatRow>(
    p: &Past<'_, '_, R>,
    obj: &ObjOf<R>,
    k: &R::Key,
    w: &R::Id,
    seats: impl Fn(&R) -> bool,
) -> bool {
    p.rows().any(|m| {
        m.seat_kind() == SeatKind::Offer
            && m.obj().as_ref() == Some(obj)
            && m.to().contains(k)
            && seats(m)
            && p.past(w, m.id())
    })
}

/// [`stay_ended_in_past`] for persons: the keys whose own end of a stay as a member of `obj` is among `p`, read from
/// any live device of the person (`signed_as`), with no admission of the key after it there. The Python twin is
/// `seat.stay_ended_in_past`.
pub fn stay_ended_in_past_by<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> BTreeSet<R::Key> {
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    let mut out = BTreeSet::new();
    if !community(&by, obj) {
        return out;
    }
    let rows: Vec<&R> = p.rows().collect();
    let in_p = |a: &R::Id, b: &R::Id| p.past(a, b);
    let sg = signs_by_past(&rows, &in_p, law, spec);
    let lv = leaves_by_past(&rows, &in_p, law, spec, &sg);
    for w in p.rows().filter(|w| w.seat_kind() == SeatKind::Withdraw) {
        let held_to = |a: &R| p.get(a.id()).is_some() && p.past(a.id(), w.id());
        for (k, room) in stay_end_by(law, &by, w, &lv(w), &held_to, &sg) {
            if room == *obj && !seated_after(p, obj, &k, w.id(), |m| roster_offer(law, m)) {
                out.insert(k);
            }
        }
    }
    out
}

/// The keys whose own end of a stay as a member of `obj` is among `p` (a counted row's past) with no
/// admission of the key after it there: a count over the duty holders with such an end in its past does not
/// count that key, since the end ended its duty seats. Empty where `obj` is not a community. A counted removal needs no such reading: it is a head, read by [`members_at`].
#[deprecated(
    note = "reads an end of a stay by the signing key alone; use `stay_ended_in_past_by`, which reads it by person"
)]
pub fn stay_ended_in_past<R: SeatRow>(p: &Past<'_, '_, R>, law: &SeatLaw, obj: &ObjOf<R>) -> BTreeSet<R::Key> {
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    let mut out = BTreeSet::new();
    if !community(&by, obj) {
        return out;
    }
    for w in p.rows().filter(|w| w.seat_kind() == SeatKind::Withdraw) {
        if stay_end(law, &by, w, &|a| p.get(a.id()).is_some() && p.past(a.id(), w.id())).as_ref() != Some(obj) {
            continue;
        }
        let k = w.signer();
        if !seated_after(p, obj, k, w.id(), |m| roster_offer(law, m)) {
            out.insert(k.clone());
        }
    }
    out
}

/// The keys that signed a counted row: its signer, its cosigners, and the signers of the cosignatures it
/// names that themselves name every head it is counted over.
pub fn voices<R: SeatRow>(r: &R, p: &Past<'_, '_, R>) -> BTreeSet<R::Key> {
    let mut v = voices_raw(r, p);
    // a self roster's counted change: the keys that assent to it by an answer row held in `p` (CC 3.3.6.4, the quorum
    // path); a key that spoke by a statement on the row and by an assent is one voice (a set)
    v.extend(answer_keys(r, p, &|_| true).0);
    // a counted row citing a rotation of a key (the self roster's void of it, T3): the old key the rotation claims to
    // succeed is the subject of the dispute and no voice of it
    for n in r.names() {
        if let Some((old, _)) = p.get(n).and_then(|q| q.rotates()) {
            v.remove(old);
        }
    }
    v
}

/// A counted change of a self roster: the proposer's `identity:occurrence` (an offer) or revocation (an unseat) under
/// the policy rows `self_roster_add` and `self_roster_evict` (CC 3.3.6.4, 4.5.13).
fn self_roster_change<R: SeatRow>(r: &R) -> bool {
    matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
        && r.conf() == Some(Conf::Group)
        && r.policy().is_some_and(|w| matches!(w.as_ref(), "self_roster_add" | "self_roster_evict"))
}

/// The keys that answer counted self-roster change `r` by the [`SeatKind::Answer`] rows held in `p`, as
/// (assenting, raising): each answer names `r` in [`SeatRow::answers`], is over `r`'s roster ([`SeatRow::obj`] is the
/// roster's own object, or the identity key that signed the roster's founding row, the answer's `cohort_key_id`), and
/// counts only where `counts` says its signer's signature on that row does (the key view, [`voices_with`]). A key that
/// answered both ways says nothing and is in neither. Empty for a row that is no self-roster change (CC 3.3.6.4).
///
/// **The reading.** A count reads the answers in the past `p` it is given, so a proposal's count at a row `at` is the
/// count over `at`'s past, the answers in it among the rows, and at the current reading over every answer held: more
/// held answers can only add voices (a strict majority approving lands the change once, a strict majority of the
/// others raising refuses it once). The one clause that is not monotone is the text's own: the key that answers both
/// ways.
pub fn answer_keys<R: SeatRow>(
    r: &R,
    p: &Past<'_, '_, R>,
    counts: &dyn Fn(&R) -> bool,
) -> (BTreeSet<R::Key>, BTreeSet<R::Key>) {
    let (mut yes, mut no): (BTreeSet<R::Key>, BTreeSet<R::Key>) = (BTreeSet::new(), BTreeSet::new());
    if !self_roster_change(r) {
        return (yes, no);
    }
    let roster = r.obj();
    for a in p.rows() {
        if a.seat_kind() != SeatKind::Answer || a.answers() != Some(r.id()) || !counts(a) {
            continue;
        }
        // the answer's object is the proposal's roster: the roster's own object, or its identity key
        let over = match (a.obj(), &roster) {
            (Some(x), Some(y)) if x == *y => true,
            (Some(Obj::Key(k)), Some(Obj::Row(g))) => p.get(g).is_some_and(|f| *f.signer() == k),
            _ => false,
        };
        if !over {
            continue;
        }
        match a.says().map(|w| w.as_ref()) {
            Some("assent") => {
                yes.insert(a.signer().clone());
            }
            Some("raised") => {
                no.insert(a.signer().clone());
            }
            _ => {}
        }
    }
    let both: BTreeSet<R::Key> = yes.intersection(&no).cloned().collect();
    yes.retain(|k| !both.contains(k));
    no.retain(|k| !both.contains(k));
    (yes, no)
}

/// The answers of a counted roster change that their own signer may withdraw (CC, ruled 2026-12-16): an objection only. A yes
/// on a device list is never withdrawn: a withdrawal of it does nothing, before the majority as well as after. The one
/// place the choice is made.
const WITHDRAWABLE: [&str; 1] = ["raised"];

/// Where a self roster's counted change stands at a reading ([`quorum_standing`], CC 3.3.6.4: the quorum path).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Quorum {
    /// A strict majority of the roster at the head the change names approves it, the proposer counted (its own signers
    /// and the keys that assent by an answer row in the reading): it lands at once, seats and cuts from here on.
    Landed,
    /// A strict majority of the others raised: refused at once.
    Refused,
    /// Neither: a proposal, seating and cutting nothing, that more answers in the reading can still land or refuse.
    Open,
    /// An occurrence of a key already seated at the head it names, in a person's own roster: no roster change (no
    /// count, no window, nothing seated anew).
    NoChange,
}

/// THE ONE READING of a self roster's counted change `q` (a row of `c`) at a reading (CC 3.3.6.4, the quorum path),
/// the crate's `seat.quorum_standing`: [`Quorum::Landed`] where a strict majority of the roster at the head `q` names
/// approves, the proposer counted; [`Quorum::Refused`] where a strict majority of the others raised;
/// [`Quorum::NoChange`] where `q` is an occurrence of a key already seated at the head it names of a person's own
/// roster; [`Quorum::Open`] otherwise (and for a row that is no self-roster change, or did not conclude: it stands by
/// its own conclusion and this reading says nothing of it).
///
/// `at`: `None` reads the current reading, every concluded row of `c`; `Some(a)` reads `a`'s past (the concluded rows
/// in the past of row `a`), the reading a row `a` that names `q` as a head holds. The count is the seat rule's own
/// ([`seat_rule`]'s group count) over `q`'s past and the answers of the reading ([`SeatKind::Answer`], named
/// by [`SeatRow::answers`]), so the voices read through the key view like every voice. Monotone in the reading: a row
/// added adds assents and raised, never takes a seat of the count away; the one clause that is not monotone is the
/// text's own, a key that answers both ways says nothing ([`answer_keys`]). A self-roster change concludes as a
/// proposal ([`seat_rule`]) and seats, cuts and counts as a head only where this says landed: [`Seats`] reads it for
/// every concluded change of its set, the head rules over the row's own past (`newer_head_in_past_g`),
/// [`members_at`] for the answers of the changes in the heads' past, [`person_at`] and `rosters_by_key` through
/// [`Seats`], and [`person_at`]'s rule 4 for a concurrent eviction. The reference is `seat.quorum_standing`.
pub fn quorum_standing<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: Option<usize>,
    q: usize,
) -> Quorum {
    quorum_standing_with(c, law, spec, at, q, None)
}

/// Whether row `i` of `c` concluded and, where it is a self roster's counted change, stands at the current reading
/// ([`quorum_standing`] says [`Quorum::Landed`]): the reading of "its count is met" for a concluded set. Every other row
/// stands as it concluded. The reference is `seat.stands` (the checks' reading of a concluded set).
pub fn stands<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, i: usize) -> bool {
    stands_alone(c, law, spec, i)
        && (c.g.row(i).seat_kind() != SeatKind::Unseat
            || !self_roster_change(c.g.row(i))
            || !group_void_of(c, law, spec).contains(&i))
}

/// [`stands`] without the group of removals that would empty a list together ([`group_void`]): what the outcome of a window
/// reads ([`crate::window`]). The group is read from the windows that landed, so the reader of the windows adds it
/// ([`group_void_held`]), once.
pub(crate) fn stands_alone<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, i: usize) -> bool {
    c.concluded(i) && (!self_roster_change(c.g.row(i)) || quorum_standing(c, law, spec, None, i) == Quorum::Landed)
}

/// The counted removals a window's outcome reads as ending nothing because, with another at the same head, they would leave a
/// list with nobody on it ([`group_void`]); empty where the set holds no counted removal of a list.
pub(crate) fn group_void_held<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
) -> BTreeSet<usize> {
    let counted = |&i: &usize| c.g.row(i).seat_kind() == SeatKind::Unseat && self_roster_change(c.g.row(i));
    if c.cs().iter().any(counted) {
        group_void_of(c, law, spec)
    } else {
        BTreeSet::new()
    }
}

/// [`group_void`] over the cut of the set `c` itself: the lone-path landings are read as [`landed_evictions_of`] reads them.
fn group_void_of<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<usize> {
    let cut = Cut::new(c, spec);
    let windows = landed_windows_over(c, law, spec, &BTreeSet::new(), &|i| cut.counts(i));
    group_void(c, law, spec, &windows)
}

/// The removals that conclude nothing because, with the others at the same head, they would leave a device list with
/// nobody on it (the ruling of 2026-12-16, D9b): the counted removals of a self roster that stand and its lone-path
/// landings, read at one head, whose targets together are every live key there. Read at the reading (a second removal
/// arriving takes the first back), not in a row's own conclusion: [`stands`] and [`landed_evictions`] ask it. The
/// reference is `seat.group_void`; a single removal that empties the list is [`empties_list`]'s, in the count's own
/// reading.
fn group_void<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    windows: &[LandedWindow<R>],
) -> BTreeSet<usize> {
    let g = &c.g;
    // fewer than two removals: nothing to read together (a single one is `empties_list`'s)
    let counted =
        c.cs().iter().filter(|&&e| g.row(e).seat_kind() == SeatKind::Unseat && self_roster_change(g.row(e))).count();
    if counted + windows.len() < 2 {
        return BTreeSet::new();
    }
    type Entry<R> = (ObjOf<R>, <R as SeatRow>::Word, Vec<<R as Row>::Id>, Vec<(usize, Vec<<R as Row>::Key>)>);
    let mut groups: Vec<Entry<R>> = Vec::new();
    let mut add = |obj: ObjOf<R>, scope: R::Word, head: &[R::Id], at: usize, to: Vec<R::Key>| {
        let mut h = head.to_vec();
        h.sort();
        match groups.iter_mut().find(|(o, s, hh, _)| *o == obj && *s == scope && *hh == h) {
            Some(e) => e.3.push((at, to)),
            None => groups.push((obj, scope, h, alloc::vec![(at, to)])),
        }
    };
    for &e in c.cs() {
        let r = g.row(e);
        if r.seat_kind() == SeatKind::Unseat
            && self_roster_change(r)
            && quorum_over(g, c.cs(), law, spec, e, None) == Quorum::Landed
        {
            if let (Some(obj), Some(sc)) = (r.obj(), r.scope()) {
                add(obj, sc.clone(), r.head(), e, r.to().to_vec());
            }
        }
    }
    for w in windows {
        let p = g.row(w.opener);
        if let Some(t) = p.evicts() {
            add(w.obj.clone(), w.scope.clone(), p.head(), w.at, alloc::vec![t.clone()]);
        }
    }
    let mut out = BTreeSet::new();
    for (obj, scope, head, xs) in &groups {
        if xs.len() < 2 {
            continue;
        }
        let first = xs[0].0;
        let anc = g.ancestors(first);
        let base: Vec<usize> = c.cs().iter().copied().filter(|&x| anc.has(x)).collect();
        let past = Past::new(g, first, &base);
        let mem = members_at_with(&past, law, spec, obj, head, scope.as_ref(), None);
        if !mem.is_empty() && mem.iter().all(|k| xs.iter().any(|(_, to)| to.contains(k))) {
            out.extend(xs.iter().map(|(at, _)| *at));
        }
    }
    out
}

/// [`quorum_standing`], its answer kept in `cache` (per proposal, the rows it is read over and the reading state: the
/// model's `_STAND_MEMO`).
fn quorum_standing_with<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: Option<usize>,
    q: usize,
    cache: Option<&MembersAt<R>>,
) -> Quorum {
    if !c.concluded(q) || !self_roster_change(c.g.row(q)) {
        return Quorum::Open;
    }
    // the reading's concluded rows, ascending: all of them, or the concluded rows in the past of `at`
    let rows: Vec<usize> = match at {
        None => c.cs().to_vec(),
        Some(a) => c.cs().iter().copied().filter(|&x| c.g.in_past(x, a)).collect(),
    };
    if rows.binary_search(&q).is_err() {
        return Quorum::Open; // the proposal is not in the reading
    }
    quorum_over(&c.g, &rows, law, spec, q, cache)
}

/// [`quorum_standing`] over the reading `rows` (concluded rows of `g`, ascending) for the self-roster change `qi`
/// among them: the proposal's concluded past and the answers naming it, read as the past of the proposal
/// (`Past::new` over exactly those rows, the answers among the voices). The answers are bounded causally
/// ([`effective_answers`]). The reference is `seat.quorum_standing`.
fn quorum_over<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    qi: usize,
    cache: Option<&MembersAt<R>>,
) -> Quorum {
    // kept with the lists read, for every reading of the pass: a reading state starts with nothing kept, and each list read makes one
    let state = cache.map_or_else(|| Some(StateKey::<R::Id>::default()), MembersAt::state_key);
    let (Some(state), Some(memo)) = (state, spec.roster_memo()) else {
        return quorum_counted(g, rows, law, spec, qi, cache);
    };
    let read: BTreeSet<usize> = rows.iter().copied().collect();
    let key = (view_key(g, qi, &|j| (read.contains(&j), false)), state);
    let known = memo.counts.borrow().get(&key).copied();
    known.unwrap_or_else(|| {
        let got = quorum_counted(g, rows, law, spec, qi, cache);
        memo.counts.borrow_mut().insert(key, got);
        got
    })
}

/// [`quorum_over`], counted.
fn quorum_counted<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    qi: usize,
    cache: Option<&MembersAt<R>>,
) -> Quorum {
    let q = g.row(qi);
    // P: the reading's rows in the proposal's past; the answers: the reading's answer rows naming the proposal
    // a founding record of a family of several names nothing, and a row naming one reads as naming the head ([`head_anc`])
    let hm = head_map(law, rows.iter().map(|&x| g.row(x)));
    let base: Vec<usize> = if hm.is_empty() {
        let anc = g.ancestors(qi);
        rows.iter().copied().filter(|&x| anc.has(x)).collect()
    } else {
        // (with every first record of each list whose head is in that past: [`members_at_how`] reads the first key's place from them all)
        let anc = head_anc(g, &hm, qi);
        let first_record = |x: usize| hm.get(g.row(x).id()).and_then(|h| g.idx(h)).is_some_and(|hi| anc.contains(&hi));
        rows.iter().copied().filter(|&x| anc.contains(&x) || first_record(x)).collect()
    };
    let mut ans: Vec<usize> = rows
        .iter()
        .copied()
        .filter(|&a| {
            let r = g.row(a);
            r.seat_kind() == SeatKind::Answer && r.answers() == Some(q.id())
        })
        .collect();
    // `target_voice: assent`: an answer its own signer withdrew is no answer (CC 2.4.1.1 rule 1), so a key that raised
    // and withdrew it, then assented, says one thing
    if q.policy().is_some_and(|w| w.as_ref() == "self_roster_evict" && spec.target_assents(w.as_ref())) {
        let gone = crate::window::own_withdrawals(rows.iter().map(|&i| g.row(i)));
        ans.retain(|&a| {
            !WITHDRAWABLE.contains(&g.row(a).says().map_or("", |w| w.as_ref()))
                || !gone.contains(&(g.row(a).id(), g.row(a).signer()))
        });
    }
    // the proposer's withdrawal of its own proposal, an answer row saying `withdraw` or a withdrawal naming it (CC
    // 3.3.6.4): an approval with it in its past approves nothing; a count met before it, or beside it, stands; with it
    // held and no count met the proposal is refused
    let wds: Vec<usize> = rows
        .iter()
        .copied()
        .filter(|&w| {
            let r = g.row(w);
            r.signer() == q.signer()
                && match r.seat_kind() {
                    SeatKind::Withdraw => r.target() == Some(q.id()),
                    SeatKind::Answer => {
                        r.answers() == Some(q.id()) && r.says().is_some_and(|s| s.as_ref() == "withdraw")
                    }
                    _ => false,
                }
        })
        .collect();
    // the count reads through the pass's cache, a cache of its own where the caller gave none
    let local = MembersAt::<R>::default();
    let cache = cache.unwrap_or(&local);
    // the changes void for the proposal (S''), as the seat rule reads them for its count (the model's `_VOID.append`)
    let void = void_changes(&Past::new(g, qi, &base), law, spec, Some(cache));
    cache.void.borrow_mut().push(void);
    let eff = effective_answers(g, qi, &base, &ans, &wds, law, spec, cache);
    let out = standing_over(g, qi, &base, &eff, law, spec, cache);
    cache.void.borrow_mut().pop();
    if !wds.is_empty() && out == Quorum::Open {
        return Quorum::Refused;
    }
    out
}

/// The answers read for proposal `qi` (CC 3.3.6.4, the causal bound: "An answer that names the landing came after it
/// and changes nothing"): an answer is DISREGARDED where its own causal past already holds the proposal and effective
/// answers that meet the enact count (landed) or the cancel count (refused) without it. Read in causal order (fewest
/// ancestors first), each answer against the effective answers in its own past. So an assent then a raise by one key
/// before the count is met say nothing (both ways, [`answer_keys`]), a raise whose past holds the met count is ignored
/// (it unseats nobody: removal is by eviction), and two answers of one key with neither in the other's past say
/// nothing, always. The reference is `seat.effective_answers`.
#[allow(clippy::too_many_arguments)]
fn effective_answers<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    qi: usize,
    base: &[usize],
    ans: &[usize],
    wds: &[usize],
    law: &SeatLaw,
    spec: &S,
    cache: &MembersAt<R>,
) -> Vec<usize> {
    let mut order: Vec<usize> = ans.to_vec();
    order.sort_by(|&a, &b| (g.level(a), g.row(a).id()).cmp(&(g.level(b), g.row(b).id())));
    let mut eff: Vec<usize> = Vec::new();
    for a in order {
        // an approval with the proposer's withdrawal in its past approves nothing
        if g.row(a).says().is_some_and(|s| s.as_ref() == "assent") && wds.iter().any(|&w| g.in_past(w, a)) {
            continue;
        }
        let before: Vec<usize> = eff.iter().copied().filter(|&b| g.in_past(b, a)).collect();
        if matches!(standing_over(g, qi, base, &before, law, spec, cache), Quorum::Landed | Quorum::Refused) {
            continue; // it came after the landing (or the refusal) and changes nothing
        }
        eff.push(a);
    }
    eff
}

/// The standing of proposal `qi` over its past `base` and the answers `ans` (all by index): kept per (proposal, those
/// rows, the reading state) in `cache`, as the model keeps it per (proposal, the rows read, the planted breaks and
/// tables). The caller has pushed the proposal's void.
fn standing_over<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    qi: usize,
    base: &[usize],
    ans: &[usize],
    law: &SeatLaw,
    spec: &S,
    cache: &MembersAt<R>,
) -> Quorum {
    let mut pp: Vec<usize> = base.iter().chain(ans.iter()).copied().collect();
    pp.sort_unstable();
    pp.dedup();
    let past = Past::new(g, qi, &pp);
    let mut ids: Vec<R::Id> = pp.iter().map(|&x| g.row(x).id().clone()).collect();
    ids.sort();
    let key = cache.gate_key(g.row(qi).id(), false, ids);
    let kept = cache.stands.borrow().get(&key).copied();
    match kept {
        Some(v) => v,
        None => {
            let v = quorum_read(&past, law, spec, cache);
            cache.stands.borrow_mut().insert(key, v);
            v
        }
    }
}

/// A removal that would leave a self roster's list (a person's devices, a voice's room keys) with nobody on it
/// concludes nothing, by any path, and where one row names several targets: the live keys of list `obj`, in its own `scope`,
/// at the heads the removal names, less `targets`, are none. A person's last device ends by revoking its own key (D12). The reference is
/// `seat.empties_list`.
#[allow(clippy::too_many_arguments)]
fn empties_list<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    scope: &str,
    heads: &[R::Id],
    targets: &[R::Key],
    cache: Option<&MembersAt<R>>,
) -> bool {
    let get = |i: &R::Id| p.get(i);
    if heads.is_empty() {
        return false; // a row naming no head is read by its own rule
    }
    if !is_self_kind(kind_of(law, &get, obj)) {
        return false;
    }
    // a key that revoked itself in the removal's past is no live key of the list
    let dead = list_revoked(p, law, spec, obj);
    members_at_with(p, law, spec, obj, heads, scope, cache).iter().all(|k| targets.contains(k) || dead.contains(k))
}

/// [`quorum_over`]'s reading, `p` the proposal's past with the answers among its rows (`p.row()` the proposal).
fn quorum_read<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: &MembersAt<R>,
) -> Quorum {
    let q = p.row();
    // the heads the count is read at: the proposal's own, or the ones a count read again is given ([`fallen_counts`])
    let given = cache.recount_heads.borrow().clone();
    let heads: &[R::Id] = given.as_deref().unwrap_or(q.head());
    let Some(obj) = q.obj() else { return Quorum::Open };
    // an occurrence of a key already seated at the head it names, in a person's own roster (a voice's roster of room
    // keys keeps its own rule): no count, no window, it seats nothing new
    let get = |i: &R::Id| p.get(i);
    if q.seat_kind() == SeatKind::Offer
        && !q.to().is_empty()
        && kind_of(law, &get, &obj) == Some(CommunityKind::SelfRoster)
    {
        let scope = q.scope().map(|s| s.as_ref()).unwrap_or("member");
        let seated = members_at_with(p, law, spec, &obj, heads, scope, Some(cache));
        if q.to().iter().all(|k| seated.contains(k)) {
            return Quorum::NoChange;
        }
    }
    let scope = q.scope().map(|s| s.as_ref()).unwrap_or("member");
    if q.seat_kind() == SeatKind::Unseat && empties_list(p, law, spec, &obj, scope, heads, q.to(), Some(cache)) {
        return Quorum::Open;
    }
    if count_met(p, law, spec, Some(cache)) {
        return Quorum::Landed;
    }
    // a strict majority of the others raising refuses it: the persons of the roster at the head (less the keys that
    // left, as the count reads them), the proposer apart, the target of an eviction no voter
    let mem = count_members_with(p, law, spec, Some(cache));
    let mut vot = mem.clone();
    if q.seat_kind() == SeatKind::Unseat {
        vot.retain(|k| !q.to().contains(k));
    }
    let rows: Vec<&R> = p.rows().collect();
    let pp = Persons::over_in(&rows, law, spec, Some(&obj), kv_of::<R, _>(spec), Some(cache));
    let raised = answer_keys(q, p, &|_| true).1;
    let (base, said) = pp.count(&mem, &raised, Some(&vot), core::slice::from_ref(q.signer()));
    if !base.is_empty() && 2 * said.len() > base.len() {
        Quorum::Refused
    } else {
        Quorum::Open
    }
}

/// Whether self-roster change `q` (a row of `p`'s concluded past) has landed over `p` as the reading: the one reading
/// the head rules ask of a change ([`newer_head_in_past_g`]). The reference is `seat.landed_in`.
fn change_landed<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    q: &R,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let g = p.graph();
    let Some(qi) = g.idx(q.id()) else { return false };
    quorum_over(g, p.ancestors(), law, spec, qi, cache) == Quorum::Landed
}

fn voices_raw<R: SeatRow>(r: &R, p: &Past<'_, '_, R>) -> BTreeSet<R::Key> {
    let heads: BTreeSet<&R::Id> = r.head().iter().collect();
    let content = r.content().unwrap_or(r.id());
    let mut v = signers(r);
    // a cosignature that is a voice is a row the counted row names: read those, not every row of its past
    for n in r.names() {
        let Some(c) = p.get(n) else { continue };
        if c.seat_kind() == SeatKind::Cosign && c.of() == Some(content) && heads.iter().all(|h| c.names().contains(*h))
        {
            v.insert(c.signer().clone());
        }
    }
    v
}

/// [`voices`] as a count reads them: each voice by the end rule through the cut's key view
/// ([`CutSpec::key_view`]): the signer's and each cosigner's signature on the counted row, and each named cosign
/// row's signer's on that row, counts only where [`crate::key_end::counts_by`] holds. With no key view, every voice
/// counts. The one place every seat count reads a key's end.
pub fn voices_with<R: SeatRow, S: CutSpec<R>>(r: &R, p: &Past<'_, '_, R>, spec: &S) -> BTreeSet<R::Key> {
    let Some(kv) = spec.key_view() else { return voices(r, p) };
    let heads: BTreeSet<&R::Id> = r.head().iter().collect();
    let content = r.content().unwrap_or(r.id());
    let mut v: BTreeSet<R::Key> = signers(r).into_iter().filter(|k| kv.counts(r.id(), k)).collect();
    for n in r.names() {
        let Some(c) = p.get(n) else { continue };
        if c.seat_kind() == SeatKind::Cosign
            && c.of() == Some(content)
            && heads.iter().all(|h| c.names().contains(*h))
            && kv.counts(c.id(), c.signer())
        {
            v.insert(c.signer().clone());
        }
    }
    // a self roster's counted change: each assent by the key view, its signer's signature on that answer row
    v.extend(answer_keys(r, p, &|a| kv.counts(a.id(), a.signer())).0);
    // the old key a cited rotation claims to succeed is no voice (as in [`voices`])
    let all = voices(r, p);
    v.retain(|k| all.contains(k));
    v
}

/// CC 4.5.13: a moderator of the room removes an AI agent's key alone. `r` (the row of `p`, or a row in its
/// past) is a counted unseat of one key's [`AGENT`] seat (the seat's scope says whose key it is), and its
/// signer holds `moderate` over the object at the head it names.
fn lone_removal<R: SeatRow, S: CutSpec<R>>(
    r: &R,
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> bool {
    if r.seat_kind() != SeatKind::Unseat || r.conf() != Some(Conf::Group) || r.to().len() != 1 {
        return false;
    }
    let (Some(scope), Some(obj)) = (r.scope(), r.obj()) else { return false };
    // a room's moderator, over the room (CC 4.5.13): over an object that is no community (a key's own roster) an
    // unseat is an ordinary counted row
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    if !community(&by, &obj) {
        return false;
    }
    // an unseat of an agent's seat, of a key that holds one at the head the row names: a person's key is not
    // removed so, whatever scope the row states. This is also what makes a lift restore and not admit.
    let agent = scope.as_ref() == AGENT;
    if !agent || !members_at_with(p, law, spec, &obj, r.head(), AGENT, cache).contains(&r.to()[0]) {
        return false;
    }
    // a lone act by a key is read through the same end rule: a revoked moderator key's late lone removal does not
    // stand (the key view)
    if spec.key_view().is_some_and(|kv| !kv.counts(r.id(), r.signer())) {
        return false;
    }
    // the signer's person holds the removing standing at the newest heads the row names, read with the withdrawals in
    // the row's own past, from any live device (R2: `moderate` in a community, a member's seat in a family)
    let duty = removing_standing(law, &|i: &R::Id| p.get(i), &obj);
    holder_or_deputy(p, law, spec, r, &obj, r.head(), duty, cache)
}

/// The seat that removes an agent's key alone over `obj` (CC 4.5.13, R2): `moderate` in a community; in a family, which
/// has no duty holder, a MEMBER's seat. It stands in four places: who removes an agent's key alone ([`lone_removal`]),
/// who opens the lift's window ([`crate::window`]: the overturn's opener scope), which standing keeps the removal in
/// force ([`removal_in_force`]), and whose receipt keeps it (the duty holders there, the members in a family). A member
/// is a person: an agent's key is none ([`lone_holder`] reads persons). The Python twin is `seat.removing_standing`.
pub(crate) fn removing_standing<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    obj: &ObjOf<R>,
) -> &'static str {
    if kind_of(law, get, obj) == Some(CommunityKind::Family) {
        "member"
    } else {
        "moderate"
    }
}

/// F1, THE ONE READING of "a lone act of a holder of `duty`": key `signer`, the signer of row `rid`, speaks for a person
/// that holds `duty` over `obj` at the `heads` the row names, from any live device of it (the key view read in the row's
/// own past, [`acts_by`]). A moderator's lone removal of an agent's key ([`lone_removal`], over its removing standing),
/// the duty holders' lone acts (a quarantine marker, a slashing verdict, a takedown notice: [`lone_act_rule`]) and a
/// content withhold ([`content_withhold`]) are each this reading; each keeps its own other terms (the key view read,
/// the single signer). `rid` is `p.row()` or a row in its past. The Python twin is `seat.lone_holder`.
#[allow(clippy::too_many_arguments)]
fn lone_holder<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    signer: &R::Key,
    rid: &R::Id,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    duty: &str,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let holds = members_at_with(p, law, spec, obj, heads, duty, cache);
    acts_for_in(p, law, spec, signer, rid, obj, &holds, duty == "member", cache)
}

/// Whether `signer`, the signer of row `rid`, speaks for one of `base` (keys of persons) in the rows of `rid`'s own past, from any live device
/// (the key view read there): the one reading of "a key acts for a person" that [`lone_holder`] and the deputy's act ([`deputy_act_counts`])
/// share. `seat.py` `acts_for`.
#[allow(clippy::too_many_arguments)]
fn acts_for_in<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    signer: &R::Key,
    rid: &R::Id,
    obj: &ObjOf<R>,
    base: &BTreeSet<R::Key>,
    person: bool,
    cache: Option<&MembersAt<R>>,
) -> bool {
    // the persons are read over the rows of the act's own past
    let rows: Vec<&R> = if p.row().id() == rid {
        p.rows().collect()
    } else {
        p.rows().filter(|x| x.id() != rid && p.past(x.id(), rid)).collect()
    };
    // kept per row set for every build that shares the cache: a chain of removals asks it of each earlier one again
    acts_by(
        &Persons::of_row(&rows, law, spec, obj, p.get(rid).or_else(|| (p.row().id() == rid).then(|| p.row())), cache),
        signer,
        base,
        person,
    )
}

/// Row `r`, a lone act of `duty` over `obj`: its signer holds the duty ([`lone_holder`], THE reading of a lone act), or it is a deputy's act
/// that counts under the seat it hangs from ([`deputy_act_counts`]; `r` states the edge it acts under, [`SeatRow::under_edge`]). `seat.py`
/// `holder_or_deputy`.
#[allow(clippy::too_many_arguments)]
fn holder_or_deputy<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    r: &R,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    duty: &str,
    cache: Option<&MembersAt<R>>,
) -> bool {
    lone_holder(p, law, spec, r.signer(), r.id(), obj, heads, duty, cache)
        || (r.under_edge().is_some() && deputy_act_counts(p, law, spec, r, obj, heads, duty, cache))
}

/// CC 4.5.4 and CC 4.5.5: "A deputy's act counts under the seat it hangs from, where that seat is live at the head the act names." Whether act `r`
/// (it states the edge it acts under) counts as an act of `duty`: the chain of deputy's edges it hangs from holds at most `law.depth` edges and
/// reaches a seat row of the room; the act's signer is the first edge's delegate; every edge is accepted (two consents), covers the duty and,
/// as a hop, is within the scope of the edge above it, which grants `sub_delegation` and is its signer's; no edge of the chain is withdrawn by its
/// delegator or its delegate with the withdrawal in the act's past; and the delegator of the top edge holds the duty at the heads the act names
/// (`deputy_under_not_held` where it does not). Read over the act's own past `p`. The Python twin is `seat.deputy_act_reason`. (The seat is
/// live where the delegator holds the edge's scope at the heads; the model asks it of the very seat row the chain hangs from.)
#[allow(clippy::too_many_arguments)]
fn deputy_act_counts<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    r: &R,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    duty: &str,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    let mut chain: Vec<&R> = Vec::new();
    let mut at = r.under_edge().and_then(|e| by.get(e).copied());
    while let Some(e) = at {
        if !deputy_edge(law, &by, e) || chain.iter().any(|x| x.id() == e.id()) {
            break;
        }
        if chain.len() >= law.depth {
            return false; // `deputy_depth_exceeded`
        }
        chain.push(e);
        at = e.under().and_then(|u| by.get(u).copied());
    }
    // the end an edge's own row states closes as a seat's stated end does (answer 7): a landing in the act's past ends the edge for it
    let closed_edges = seat_end_closed(p.graph(), p.ancestors(), law, spec, &by);
    if chain.iter().any(|e| closed_edges.contains(e.id())) {
        return false; // `deputy_edge_ended`
    }
    // the chain ends at a seat row (not a deputy's edge) held in the past
    let (Some(first), Some(top), Some(_seat)) = (chain.first().copied(), chain.last().copied(), at) else {
        return false;
    };
    let who =
        |k: &R::Key, rid: &R::Id, base: BTreeSet<R::Key>| acts_for_in(p, law, spec, k, rid, obj, &base, false, cache);
    if !who(r.signer(), r.id(), first.to().iter().cloned().collect()) {
        return false; // `deputy_not_the_signer`
    }
    for (i, e) in chain.iter().enumerate() {
        let accepted = p
            .rows()
            .any(|a| a.seat_kind() == SeatKind::Accept && a.of() == Some(e.id()) && e.to().contains(a.signer()))
            || e.to().iter().any(|k| k != e.signer() && e.cosigners().contains(k));
        if !accepted {
            return false; // `deputy_edge_not_accepted`
        }
        if !e.scope().is_some_and(|s| covers(s.as_ref(), duty)) {
            return false; // `deputy_scope_not_covered`
        }
        if let Some(up) = chain.get(i + 1) {
            if !up.sub() {
                return false; // `deputy_sub_delegation_not_granted`
            }
            let within = matches!((up.scope(), e.scope()), (Some(a), Some(b)) if covers(a.as_ref(), b.as_ref()));
            if !within || !who(e.signer(), e.id(), up.to().iter().cloned().collect()) {
                return false;
            }
        }
    }
    // a withdrawal of an edge of the chain by its delegator or its delegate, in the act's past, ends the act under it
    for w in p.rows().filter(|w| w.seat_kind() == SeatKind::Withdraw) {
        let Some(e) = w.target().and_then(|t| chain.iter().find(|e| e.id() == t)) else { continue };
        let mut ends: BTreeSet<R::Key> = e.to().iter().cloned().collect();
        ends.insert(e.signer().clone());
        if acts_for_in(p, law, spec, w.signer(), w.id(), obj, &ends, false, cache) {
            return false; // `deputy_edge_withdrawn`
        }
    }
    // the seat the top edge hangs from is live at the head the act names: its delegator holds the edge's scope there
    let Some(scope) = top.scope() else { return false };
    let holds = members_at_with(p, law, spec, obj, heads, scope.as_ref(), cache);
    acts_for_in(p, law, spec, top.signer(), r.id(), obj, &holds, false, cache) // else `deputy_under_not_held`
}

/// The voices of a re-seating row (`p.row()`, a counted offer of [`Policy::Lift`]), or `None` where it is
/// none. The row cites a removal ([`SeatRow::content`]) that is a moderator's lone removal of an agent's key
/// (an unseat of its [`AGENT`] seat), of the same key, scope and object, and names the head that removal names.
/// Its voices are the signers of the cosignatures it names whose `of` is the removal: the caller presents
/// each objection to the removal (an answer `object` in its `moderation_overturn` window) as such a
/// cosignature. The removal's author is no voice. The row's own signers are no voices either.
///
/// Returns the removal's author and the voices. The count ([`Policy::Lift`]) is taken of the persons seated at
/// both the removal's head and the lift's own heads (the agents apart) less that author. The key removed is an agent's, so it is in no count
/// (an agent "acts under its own key and has no vote").
pub fn lift_voices<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Option<(R::Key, BTreeSet<R::Key>)> {
    let (x, os) = lift_objections(p, law, spec, None)?;
    let person = |c: &&R| {
        let near: Vec<&R> = p.rows().filter(|q| p.past(q.id(), c.id())).collect();
        !signs_machine(&near, law, spec, *c, c.signer())
            && (c.author().is_none() || !signs_on(&near, law, spec, *c, c.signer()).is_empty())
    };
    Some((x.signer().clone(), os.into_iter().filter(person).map(|c| c.signer().clone()).collect()))
}

/// The removal that lift `p.row()` cites (who its author counts as is read there, [`act_author`]), and the objections to it that the lift names: each by the end rule, none that
/// its signer's person took back in the lift's own past, and none of the removal's author. Whose voice each is, is read at its own row ([`lift_votes`]).
fn lift_objections<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> Option<(&'a R, Vec<&'a R>)> {
    let r = p.row();
    let rem = lifted(r, &|i: &R::Id| p.get(i))?;
    // the lift of a duty holder's lone act (quarantine, slash, takedown): an offer of scope `act` naming it
    let act_lift = r.seat_kind() == SeatKind::Offer
        && r.scope().is_some_and(|s| s.as_ref() == "act")
        && liftable(rem)
        && rem.obj() == r.obj();
    if act_lift && !liftable_basis(rem) {
        return None; // a takedown on an immediate-removal basis, or on none the text names, is not objectable
    }
    if !act_lift {
        if r.seat_kind() != SeatKind::Offer || !lone_removal(rem, p, law, spec, cache) {
            return None;
        }
        // the same seat; the re-seating names the newest counted changes in its own past as every roster row does
        // (H4), so it no longer names the removal's head
        if rem.obj() != r.obj() || rem.scope() != r.scope() || rem.to() != r.to() {
            return None;
        }
    }
    let mut v: Vec<&'a R> = Vec::new();
    for n in r.names() {
        let Some(c) = p.get(n) else { continue };
        // each objection by the end rule, through the key view
        // (the seat rule also takes the author out of the members counted over, which alone would leave it no voice there; it is taken out here too for a caller that counts
        // these voices over members of its own)
        if c.seat_kind() == SeatKind::Cosign
            && c.of() == Some(rem.id())
            && c.signer() != rem.signer()
            && spec.key_view().is_none_or(|kv| kv.counts(c.id(), c.signer()))
        {
            // none that its signer's person took back in the lift's own past
            let back = |w: &&R| {
                let all: Vec<&R> = p.rows().collect();
                w.seat_kind() == SeatKind::Withdraw
                    && w.target() == Some(c.id())
                    && same_author(&all, &|a, b| p.past(a, b), law, spec, *w, c)
            };
            if !p.rows().any(|w| back(&w)) && !v.iter().any(|q| q.id() == c.id()) {
                v.push(c);
            }
        }
    }
    Some((rem, v))
}

/// The base of a lift and its voices, the persons `less` apart (the removal's author as they were at the removal): `mem` by person, and the persons of it whose the objections
/// `os` are, each read at its own row ([`Persons::vote`]), by `pp`, the lift's own persons.
fn lift_votes<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    pp: &Persons<'_, R>,
    mem: &BTreeSet<R::Key>,
    os: &[&R],
    less: &[R::Key],
) -> (BTreeSet<R::Key>, BTreeSet<R::Key>) {
    let vote = |c: &&R| {
        let near: Vec<&R> = p.rows().filter(|q| p.past(q.id(), c.id())).collect();
        Some((pp.vote(&near, law, spec, *c, mem)?, c.signer().clone()))
    };
    let mut b = pp.base(mem);
    for x in less {
        b.remove(x);
    }
    // (the act's author takes no key: the others are placed without them)
    (b, own_key_each(os.iter().filter_map(vote).filter(|(p, _)| !less.contains(p))))
}

/// The base of a lift (`p.row()`, a re-seating citing a lone removal): the persons seated at BOTH the removal's
/// head and the lift's own heads, the newest counted changes in its past (H4, no exemption). A member removed, or
/// that left, since the removal is out of it; one admitted since is out of it too, so a room that grows after a
/// removal cannot pack its lift; a member removed and re-admitted is in it. The caller takes the removal's author
/// apart. Where the row cites no held removal, the persons at its own heads.
fn lift_base<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    let r = p.row();
    let mut mem = persons_at_with(p, law, spec, obj, r.head(), "member", cache);
    if let Some(rem) = lifted(r, &|i: &R::Id| p.get(i)) {
        let at_rem = persons_at_with(p, law, spec, obj, rem.head(), "member", cache);
        mem.retain(|k| at_rem.contains(k));
    }
    mem
}

/// The count that can cut counted row `r` (CC 2.7.3, 2.7.5, 2.7.7 rule 6: settled "once n − t + 1 of the n members
/// there have given receipts, where t can cut it"): `(t, n)`, or `None` where no t is read (never final). t is read
/// from the policy in force, the one the count reads ([`policy_in_force`]: the shape's, so a counted widening's
/// stated word is no input), over the base that count reads: n is `m`, the members at the row's heads, less the key
/// a recall or a removal under the room's protocol removes. A fraction: the least yes it meets over n (strictly more
/// where it is strict); a quorum the record declares: its m; unanimous: n; never fewer than [`COMMUNITY_FLOOR`] in a
/// community. No t: a weighted count (a sum, not a count of members), a declared need a row states itself, a duty
/// holders', a lift's or a ranked count, and a row refused its policy. Joined policies (a change of the record): the
/// largest t.
fn cut_threshold<'a, R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    p: &Past<'_, 'a, R>,
    r: &R,
    m: &BTreeSet<R::Key>,
) -> Option<(usize, usize)> {
    let fs = policy_in_force(law, spec, p, r).ok()?;
    let first = fs.first()?;
    let n = if matches!(first.pol, Some(Policy::Recall(..))) || first.base_excludes_target {
        m.iter().filter(|k| !r.to().contains(*k)).count()
    } else {
        m.len()
    };
    let mut t = 0;
    for f in &fs {
        let ti = match f.pol {
            // a quorum the record declares (the room's protocol, or an infrastructure room's founders' M)
            Some(Policy::Declared) if f.weights.is_some() || f.infra.is_some() => f.need?,
            Some(Policy::Unanimous) => n,
            Some(
                pol @ (Policy::Strict(..)
                | Policy::AtLeast(..)
                | Policy::StrictFloor(..)
                | Policy::Recall(..)
                | Policy::One),
            ) => (0..=n).find(|&y| met(Some(pol), y, n, None))?,
            _ => return None,
        };
        t = t.max(ti);
    }
    let get = |i: &R::Id| p.get(i);
    let get: &dyn Fn(&R::Id) -> Option<&'a R> = &get;
    match r.obj().and_then(|o| kind_of(law, get, &o)) {
        Some(CommunityKind::Community) => t = t.max(COMMUNITY_FLOOR),
        // a family's removal of a member takes its floor of two besides the member removed (`founder_only` has none)
        Some(CommunityKind::Family) => t = fs.iter().map(|f| f.floor).fold(t, usize::max),
        _ => {}
    }
    Some((t, n))
}

/// Counted act `i` of `c` is FINAL BY ACKNOWLEDGEMENT: it concluded as a count (its own count met: not a lone act,
/// whose receipts are E8's), and CLEAN receipts (an [`SeatKind::Ack`] whose `of` is it) from n - t + 1 of the n members
/// at its heads are held, t the count that can cut it (`cut_threshold`: the policy in force, as the count reads it).
/// Read `c` as the rows concluded with NO key view: the finality spec carries none, and a final act is not reopened by
/// a later cut. A receipt is clean only where (`keys`: the key lane with these rows in one causal order, and the self
/// roster's concluded acts) its signer's key stands at it by the plain end rule, and neither an end of a key that is a
/// voice of the count nor a cut of the act is in its past. The ids it holds for go in
/// [`crate::key_end::KeyReading::final_`].
pub fn final_by_ack<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    i: usize,
    keys: Option<(&Concluded<'_, R>, &BTreeSet<R::Id>)>,
) -> bool {
    if !c.concluded(i) {
        return false;
    }
    let g = &c.g;
    let r = g.row(i);
    if !matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat) || r.conf() != Some(Conf::Group) {
        return false;
    }
    let Some(obj) = r.obj() else { return false };
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), i);
    let p = Past::new(g, i, &anc);
    if !count_met(&p, law, spec, None) {
        return false;
    }
    let m = members_at(&p, law, spec, &obj, r.head(), "member");
    let Some((t, n)) = cut_threshold(law, spec, &p, r, &m) else { return false };
    if n == 0 {
        return false;
    }
    // every voice of the count: its signers, its cosigners and the signers of the cosign rows it names
    let voices = voices(r, &p);
    let on = spec.on_slots(r);
    let clean = |q: usize| -> bool {
        let Some((kc, roster)) = keys else { return true };
        let qr = g.row(q);
        let Some(ki) = kc.g.idx(qr.id()) else { return false };
        if !crate::key_end::counts_for(kc, ki, qr.signer(), None, &BTreeSet::new(), roster) {
            return false;
        }
        if voices.iter().any(|k| crate::key_end::key_ends(kc, k, roster).iter().any(|&(e, _)| kc.g.in_past(e, ki))) {
            return false;
        }
        // no cut of the act in its past: a row cutting its slots, or a withdrawal of it
        !c.cs().iter().any(|&x| {
            x != i && g.in_past(x, q) && (!spec.cuts_of(g.row(x)).is_disjoint(&on) || g.row(x).target() == Some(r.id()))
        })
    };
    // the receipts that block a cut are those of the members the cut is counted over (`Settled.ack_blocking_quorum`: the
    // blocking list is inside the counted set): where the count leaves out the key it removes, that key's receipt blocks nothing
    let excludes = n < m.len();
    let in_base = |k: &R::Key| m.contains(k) && !(excludes && r.to().contains(k));
    let rec: BTreeSet<&R::Key> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| {
            let qr = g.row(q);
            qr.seat_kind() == SeatKind::Ack && qr.of() == Some(r.id()) && in_base(qr.signer()) && clean(q)
        })
        .map(|q| g.row(q).signer())
        .collect();
    rec.len() >= core::cmp::max(1, (n + 1).saturating_sub(t))
}

/// The evictions from a person's self roster that concluded in `c` and landed at its reading ([`quorum_standing`]): a counted unseat over a self roster (an object of
/// kind [`CommunityKind::SelfRoster`]) of exactly one key, which held a live seat of that roster in the row's past
/// (it removes the key itself, from its own self roster), or the rotated-to key of a rotation it cites whose old key
/// holds a seat there (the roster's void of the rotation, T3). Read `c` as the rows concluded with no key view; the
/// ids go in [`crate::key_end::KeyReading::roster`]. The caller presents the person's self-roster rows. It reads COUNTED
/// evictions only: a landed lone-path eviction is not listed (the roster's void of a rotation needs only the counted one).
pub fn self_roster_ends<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Id> {
    let g = &c.g;
    let mut out = BTreeSet::new();
    for &e in c.cs() {
        let er = g.row(e);
        if er.seat_kind() != SeatKind::Unseat || er.conf() != Some(Conf::Group) || er.to().len() != 1 {
            continue;
        }
        // a self roster's eviction concluded as a proposal is an end only where it landed at the reading (0.6.12)
        if self_roster_change(er) && quorum_standing(c, law, spec, None, e) != Quorum::Landed {
            continue;
        }
        let Some(obj) = er.obj() else { continue };
        let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| g.in_past(q, e)).map(|q| g.row(q)).collect();
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
        if kind_of(law, &|i| by.get(i).copied(), &obj) != Some(CommunityKind::SelfRoster) {
            continue;
        }
        let (rosters, _) = rosters_by_key(&rows, law, spec, &|_, _, _| true);
        let in_roster = |k: &R::Key| rosters.get(k).is_some_and(|v| v.iter().any(|q| Obj::Row(q.id().clone()) == obj));
        let k = &er.to()[0];
        let cites = er
            .names()
            .iter()
            .filter_map(|n| by.get(n))
            .any(|q| q.rotates().is_some_and(|(old, new)| new == k && in_roster(old)));
        if in_roster(k) || cites {
            out.insert(er.id().clone());
        }
    }
    out
}

/// Whether a count is met: `yes` voices of `n`, under `policy`.
pub fn met(policy: Option<Policy>, yes: usize, n: usize, declared: Option<usize>) -> bool {
    met_wide(policy, yes as u128, n as u128, declared.map(|d| d as u128))
}

/// [`met`] over counts wider than a `usize`: a base a caller states as a `u64` (`window::Base::Stated`) is
/// read whole on every target, 32-bit ones included. `usize` and `u64` widen to `u128` without loss, so the
/// answer is the same on every target.
pub fn met_wide(policy: Option<Policy>, y: u128, n: u128, declared: Option<u128>) -> bool {
    // the recall's threshold is the strict fraction with a floor; its base is read by the count
    if let Some(Policy::Recall(num, den, least)) = policy {
        return met_wide(Some(Policy::StrictFloor(num, den, least)), y, n, declared);
    }
    // strictly more than `num / den` of n
    let strict = |num: u64, den: u64| y * den as u128 > num as u128 * n;
    match policy {
        Some(Policy::AtLeast(num, den)) => n > 0 && y * den as u128 >= num as u128 * n,
        // no count is met over an empty base (CC 4.5.13)
        Some(Policy::Strict(num, den)) => n > 0 && strict(num, den),
        Some(Policy::StrictFloor(num, den, least)) => strict(num, den) && y >= least as u128,
        Some(Policy::One) => y >= 1,
        Some(Policy::Declared) => declared.is_some_and(|d| y >= d),
        _ => false,
    }
}

/// The counted acts that are out of force as contested (CC 2.7.7 rule 5: "Two cuts by keys of equal standing that
/// undo each other stay contested. A voice that the other cannot remove settles them"; rule 4 and the paragraph
/// after it; CC 2.6.1.9, 2.6.1.11), among the counted removals `unseats` and the other counted acts `acts`. A voice
/// of a counted act `u` is no voice where a counted removal over the same group, concurrent with `u` and in force,
/// removes its key from a head at or before `u`'s; `u` is in force only if its count is still met without those
/// voices. Only a removal ends a voice, and only one that counts, is not void for the reader (the caller passes
/// those) and is in force here. The removals are read as the well-founded fixed point: two that each need a voice
/// the other removes are both out of force (the roster stays as it was); one that needs nothing the other removes
/// stands, and the other falls. Every other act is then read against the removals in force (a contested removal
/// takes nothing). It is the end rule (a removed key's voice counts only where its removal is in that row's past)
/// read for counted rows, whatever they do. The edge: a counted act and a concurrent removal of a voice it needs do
/// not both stand; the remedy is to sign the act again forward, by voices seated at the newer head.
fn contested_out<'a, R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    unseats: &[(usize, Option<ObjOf<R>>)],
    acts: &[usize],
    cache: &MembersAt<R>,
) -> BTreeSet<R::Id> {
    let g = &c.g;
    // a device list and a voice's list of room keys are not read here: a vote is judged at the past of the row it is on,
    // so a removal beside a change takes no vote from it (D11, R3b)
    let get = |i: &R::Id| g.idx(i).map(|j| g.row(j));
    let own_list = |u: usize| g.row(u).obj().is_some_and(|o| is_self_kind(kind_of(law, &get, &o)));
    // every group (CC 2.7.7 is not scoped by kind); a moderator's lone removal is judged by the end rule and its
    // receipts (out_of_force), not here
    let grp: Vec<usize> = unseats
        .iter()
        .map(|(u, _)| *u)
        .filter(|&u| g.row(u).conf() == Some(Conf::Group) && !own_list(u) && !lone_act(c, u, law, spec, cache))
        .collect();
    // every other counted act over the group's voices is read against the removals in force (the ruling on the
    // superseded version, (b): a voice of a key concurrent with a counted removal of it is not in force from the
    // head the removal names, whatever the act does)
    let grp_a: Vec<usize> =
        acts.iter().copied().filter(|&a| g.row(a).conf() == Some(Conf::Group) && !own_list(a)).collect();
    if grp.is_empty() || grp.len() + grp_a.len() < 2 {
        return BTreeSet::new();
    }
    let past_of = |u: usize| -> Vec<usize> { in_past_of(g, c.cs().iter().copied(), u) };
    // the keys a cut removes: an unseat's `to`; a dissolution's, every key holding a seat over its group in its past
    let cut_keys: BTreeMap<usize, BTreeSet<R::Key>> = grp
        .iter()
        .map(|&u| {
            let ur = g.row(u);
            let ks: BTreeSet<R::Key> = if is_dissolve(ur) {
                let anc = past_of(u);
                let sc = concluded_in(g.order(), anc.iter().map(|&q| g.row(q)));
                let obj = ur.obj();
                Seats::build(&sc, law, spec, None, None, None)
                    .recs
                    .iter()
                    .filter(|x| obj.as_ref() == Some(&x.obj))
                    .map(|x| x.k.clone())
                    .collect()
            } else {
                ur.to().iter().cloned().collect()
            };
            (u, ks)
        })
        .collect();
    let mut threats: BTreeMap<usize, Vec<(usize, BTreeSet<R::Key>)>> = BTreeMap::new();
    for &u in grp.iter().chain(grp_a.iter()) {
        let ur = g.row(u);
        // a removed key's concurrent voice counts at its own head and is not in force from the removal's head
        // on: u2 voids a voice of u only where u counts from u2's heads on (each head of u2 a head of u, or in
        // the past of one); a removal that has u in its past takes nothing
        let cands: Vec<usize> = grp
            .iter()
            .copied()
            .filter(|&u2| u2 != u && g.row(u2).obj() == ur.obj() && !g.in_past(u, u2) && !g.in_past(u2, u))
            .filter(|&u2| {
                g.row(u2).head().iter().all(|h2| {
                    ur.head().iter().any(|h| h == h2 || g.idx(h2).zip(g.idx(h)).is_some_and(|(a, b)| g.in_past(a, b)))
                })
            })
            .collect();
        if cands.is_empty() {
            continue;
        }
        let anc = past_of(u);
        let vs = voices_with(ur, &Past::new(g, u, &anc), spec);
        let t: Vec<(usize, BTreeSet<R::Key>)> = cands
            .into_iter()
            .map(|u2| (u2, cut_keys[&u2].iter().filter(|k| vs.contains(*k)).cloned().collect::<BTreeSet<_>>()))
            .filter(|(_, ks)| !ks.is_empty())
            .collect();
        if !t.is_empty() {
            threats.insert(u, t);
        }
    }
    if threats.is_empty() {
        return BTreeSet::new();
    }
    let holds = |u: usize, live: &BTreeSet<usize>| -> bool {
        let Some(t) = threats.get(&u) else { return true };
        let void: BTreeSet<R::Key> =
            t.iter().filter(|(u2, _)| live.contains(u2)).flat_map(|(_, ks)| ks.iter().cloned()).collect();
        let anc = past_of(u);
        count_met_void(&Past::new(g, u, &anc), law, spec, None, &void)
    };
    let (mut d, mut pos): (BTreeSet<usize>, BTreeSet<usize>) = (BTreeSet::new(), grp.iter().copied().collect());
    loop {
        let d2: BTreeSet<usize> = grp.iter().copied().filter(|&u| holds(u, &pos)).collect();
        let p2: BTreeSet<usize> = grp.iter().copied().filter(|&u| holds(u, &d)).collect();
        if d2 == d && p2 == pos {
            break;
        }
        d = d2;
        pos = p2;
    }
    // `d`: the removals in force. Every other act is read against them alone: a contested removal takes nothing
    let live = &d;
    grp.iter()
        .copied()
        .filter(|u| !d.contains(u))
        .chain(grp_a.iter().copied().filter(|&a| !holds(a, live)))
        .map(|u| g.row(u).id().clone())
        .collect()
}

/// A tip's roster as its own line gives it, READER-INDEPENDENT: read over the tip's past alone, with no reader's line.
/// (members, per duty its holders.)
type TipRoster<K> = (BTreeSet<K>, BTreeMap<String, BTreeSet<K>>);

fn merge_tip_roster<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    t: usize,
    side: bool,
    memo: &RefCell<BTreeMap<(usize, bool), TipRoster<R::Key>>>,
) -> TipRoster<R::Key> {
    if let Some(x) = memo.borrow().get(&(t, side)) {
        return x.clone();
    }
    let g = p.graph();
    // a tip's side: its line and the rows built on it (a member's own end after the tip); an earlier change: its line
    let rows: Vec<&R> = p
        .ancestors()
        .iter()
        .copied()
        .filter(|&x| x == t || g.in_past(x, t) || (side && g.in_past(t, x)))
        .map(|x| g.row(x))
        .collect();
    let cc = concluded_in(g.order(), rows);
    let q = Seats::new(&cc, law, spec, None);
    let by: BTreeMap<&R::Id, &R> = cc.g.rows().iter().map(|r| (r.id(), *r)).collect();
    let mut duties: BTreeSet<String> = law.duties.iter().cloned().collect();
    duties.extend(declared(&by, obj).into_iter().map(String::from));
    duties.insert(String::from("founder"));
    duties.insert(String::from(NODE));
    let out: TipRoster<R::Key> = (
        q.holders("member", obj, None),
        duties
            .into_iter()
            .map(|d| {
                let h = q.holders(&d, obj, None);
                (d, h)
            })
            .collect(),
    );
    memo.borrow_mut().insert((t, side), out.clone());
    out
}

/// The roster a merge of the tips `tips` (indices) must state: every member seated at any named tip, less every
/// member a removal or the member's own end on any named tip's line took out; and the duty seats standing on any tip
/// for a member it seats, less those an end on any tip took. The roster at each counted change of a line is read once
/// (`memo`).
fn merge_content<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    tips: &[usize],
) -> TipRoster<R::Key> {
    let g = p.graph();
    let memo: RefCell<BTreeMap<(usize, bool), TipRoster<R::Key>>> = RefCell::new(BTreeMap::new());
    let is_change = |x: usize| {
        let q = g.row(x);
        (q.obj().as_ref() == Some(obj)
            && q.conf() == Some(Conf::Group)
            && matches!(q.seat_kind(), SeatKind::Offer | SeatKind::Unseat))
            || *obj == Obj::Row(q.id().clone())
    };
    let mut members: BTreeSet<R::Key> = BTreeSet::new();
    let mut gone: BTreeSet<R::Key> = BTreeSet::new();
    let mut held: BTreeMap<String, BTreeSet<R::Key>> = BTreeMap::new();
    let mut ended: BTreeMap<String, BTreeSet<R::Key>> = BTreeMap::new();
    for &t in tips {
        let (m, d) = merge_tip_roster(p, law, spec, obj, t, true, &memo);
        let line: Vec<usize> =
            p.ancestors().iter().copied().filter(|&x| (x == t || g.in_past(x, t)) && is_change(x)).collect();
        let mut ever: BTreeSet<R::Key> = BTreeSet::new();
        let mut ever_d: BTreeMap<String, BTreeSet<R::Key>> = BTreeMap::new();
        let mut rs: Vec<TipRoster<R::Key>> =
            line.into_iter().map(|x| merge_tip_roster(p, law, spec, obj, x, false, &memo)).collect();
        rs.push((m.clone(), d.clone()));
        for (em, ed) in rs {
            ever.extend(em);
            for (k, v) in ed {
                ever_d.entry(k).or_default().extend(v);
            }
        }
        gone.extend(ever.difference(&m).cloned());
        for (dn, v) in &ever_d {
            let now = d.get(dn).cloned().unwrap_or_default();
            ended.entry(dn.clone()).or_default().extend(v.difference(&now).cloned());
        }
        for (dn, v) in d {
            held.entry(dn).or_default().extend(v);
        }
        members.extend(m);
    }
    let members: BTreeSet<R::Key> = members.difference(&gone).cloned().collect();
    let mut duties: BTreeMap<String, BTreeSet<R::Key>> = BTreeMap::new();
    for (dn, v) in held {
        let e = ended.get(&dn).cloned().unwrap_or_default();
        // a duty is held by a member; a founder or a node by its seat
        let seat = dn == "founder" || dn == NODE;
        let keep: BTreeSet<R::Key> =
            v.into_iter().filter(|k| (seat || members.contains(k)) && !e.contains(k)).collect();
        if !keep.is_empty() {
            duties.insert(dn, keep);
        }
    }
    (members, duties)
}

/// A roster merge concludes where (the Constitution's ruling): it names two or more tips of its room, none in another's
/// past, and they are the newest counted changes in its past; it is counted on EACH named tip separately, by that
/// tip's own members as that tip's own line gives them, under the room's protocol as an admission is counted there,
/// never over a reader's fold; and it states exactly the fixed roster ([`merge_content`]).
#[doc(hidden)]
/// x
pub fn merge_concludes<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let Some(obj) = r.obj() else {
        {
            return false;
        }
    };
    let g = p.graph();
    let tips: Vec<usize> = r.head().iter().filter_map(|h| g.idx(h)).filter(|i| p.ancestors().contains(i)).collect();
    if tips.len() < 2 || tips.len() != r.head().len() {
        {
            return false;
        }
    }
    if tips.iter().any(|&a| tips.iter().any(|&b| a != b && g.in_past(a, b))) {
        {
            return false;
        }
    }
    let acts: Vec<usize> = p
        .ancestors()
        .iter()
        .copied()
        .filter(|&x| {
            let q = g.row(x);
            (q.obj().as_ref() == Some(&obj)
                && q.conf() == Some(Conf::Group)
                && matches!(q.seat_kind(), SeatKind::Offer | SeatKind::Unseat))
                || obj == Obj::Row(q.id().clone())
        })
        .collect();
    let newest: BTreeSet<usize> = acts.iter().copied().filter(|&a| !acts.iter().any(|&b| g.in_past(a, b))).collect();
    if newest != tips.iter().copied().collect::<BTreeSet<_>>() {
        {
            return false;
        }
    }
    // a merge naming a tip S''-void over the merge row's own past concludes nothing (reader-independent: its past
    // holds every tip), so its fixed content never enacts a void removal or admission
    let void = void_changes(p, law, spec, None);
    if tips.iter().any(|&t| void.contains(g.row(t).id())) {
        {
            return false;
        }
    }
    let infra_merge = kind_of(law, &|i| p.get(i), &obj) == Some(CommunityKind::Infrastructure);
    let me = p.index();
    // each tip's side: its line and the rows built on it (a member's own end after the tip)
    let side = |t: usize| -> Vec<usize> {
        p.ancestors().iter().copied().filter(|&x| x == t || g.in_past(x, t) || g.in_past(t, x)).collect()
    };
    let word_at = |t: usize| -> Option<(usize, usize)> {
        let line: Vec<usize> = p.ancestors().iter().copied().filter(|&x| x == t || g.in_past(x, t)).collect();
        let pt = Past::new(g, t, &line);
        match protocol_record(&pt, law, spec, &obj)?
            .consensus_protocol()
            .and_then(|w| RoomProtocol::parse_in(w.as_ref(), true))
        {
            Some(RoomProtocol::Quorum(m, n)) => Some((usize::try_from(m).ok()?, usize::try_from(n).ok()?)),
            _ => None,
        }
    };
    if infra_merge {
        // an infrastructure room: a founders' amendment on EACH tip, M of that tip's active founders; a stalled tip
        // (at most M active founders) signs no merge, a merge being widening and removal both; nodes never sign
        let v = voices(r, p);
        for &t in &tips {
            let Some((m, _)) = word_at(t) else {
                {
                    return false;
                }
            };
            let line: Vec<usize> = p.ancestors().iter().copied().filter(|&x| x == t || g.in_past(x, t)).collect();
            let sd = side(t);
            let pl = Past::new(g, t, &line);
            let ps = Past::new(g, me, &sd);
            let tid = [g.row(t).id().clone()];
            let mut founders = persons_at_with(&pl, law, spec, &obj, &tid, "founder", None);
            // the tip's departed founders: the count's own reading (count_left), over the tip's side
            for k in count_left_by(&ps, law, spec, &obj, "founder") {
                founders.remove(&k);
            }
            if founders.len() <= m || v.iter().filter(|k| founders.contains(*k)).count() < m {
                {
                    return false;
                }
            }
        }
    } else {
        // counted on each tip as an admission at that tip is, through the seat rule's own count (count_met): over
        // the tip's side alone, its heads that tip, with no reader's line, and seating no key of its own there
        for &t in &tips {
            let anc = side(t);
            let pt = Past::new(g, me, &anc);
            let local = MembersAt::<R>::default();
            *local.merge_tip.borrow_mut() = Some(g.row(t).id().clone());
            let lv: BTreeSet<R::Id> = void_changes_in(g, &anc, &obj, law, spec, None);
            local.void.borrow_mut().push(lv);
            if !count_met(&pt, law, spec, Some(&local)) {
                {
                    return false;
                }
            }
        }
    }
    let (members, duties) = merge_content(p, law, spec, &obj, &tips);
    // a merge states its member roster and carries no duty seats (N5): they fold, and merge_content derives them
    let stated: BTreeSet<R::Key> = r.merge_members().iter().cloned().collect();
    if stated != members {
        {
            return false;
        }
    }
    if !infra_merge {
        return true;
    }
    // the word: kept while the stated founders are at most N; above N a new word, N the founders, M their strict
    // majority and never below the M in force. Stating fewer than M + 1 founders is valid: the merged room is stalled
    let nf = duties.get("founder").map_or(0, |f| f.len());
    let own = r.consensus_protocol().and_then(|w| RoomProtocol::parse_in(w.as_ref(), true));
    tips.iter().all(|&t| {
        let Some((m, n)) = word_at(t) else { return false };
        if nf <= n {
            own.is_none_or(|w| matches!(w, RoomProtocol::Quorum(m2, n2) if usize::try_from(m2) == Ok(m) && usize::try_from(n2) == Ok(n)))
        } else {
            matches!(own, Some(RoomProtocol::Quorum(m2, n2))
                if usize::try_from(n2) == Ok(nf) && usize::try_from(m2) == Ok(nf / 2 + 1) && nf / 2 + 1 >= m)
        }
    })
}

/// The conclusion rule of the seat: was an offer, unseat, acceptance or withdrawal validly made, at the
/// head it names. `p` gives the row's concluded ancestors; `other` concludes a row the seat does not read.
pub fn seat_rule<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    other: &dyn Fn(&Past<'_, '_, R>) -> bool,
) -> bool {
    seat_rule_with(p, law, spec, other, None, None)
}

/// [`seat_rule`], telling a row that waits from one that concludes nothing: `Ok` the rule's answer over the rows
/// read, or `Err(Wait(x))` where it concludes nothing only for want of row `x`, which the caller does not hold
/// ([`crate::Wait`]). The rule over a kept row reads only its concluded ancestors, which no arrival changes; the one
/// read outside them is the trust root's, for a stalled room's recovery widening ([`recovery_verdict`]): with no
/// trust root read it waits on the grant it names ([`stalled_recovery_waits`]); with one, on the row the reading
/// lacks ([`crate::root::RootView::waits_on`]). `Ok(false)` concludes nothing with all it reads held.
pub fn seat_rule_why<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    other: &dyn Fn(&Past<'_, '_, R>) -> bool,
) -> Result<bool, crate::Wait<R::Id>> {
    let w = RefCell::new(None);
    let v = seat_rule_with(p, law, spec, other, None, Some(&w));
    match (v, w.into_inner()) {
        (false, Some(x)) => Err(crate::Wait(x)),
        (v, _) => Ok(v),
    }
}

/// The founding rows a reference by id alone names, where more than one is held under the id: ascending, each
/// once ([`group_of`]). Not a [`crate::Wait`]: every rival is held, so no arrival settles it; a reference that names
/// a row of one chain (its founding row's digest, or a row at a head of it: [`group_at`]) does.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Rivals<I>(pub Vec<I>);

/// The group a reference naming it BY ID ALONE resolves to among `rows` (an acceptance edge to a community, a
/// licence's authority, `overseen_by`, a root grant's room token, a listing's group: the Constitution's ruling that
/// such a reference never picks between two founding rows). The founding rows held under `gid` are those whose
/// own digest is `gid` or that declare it ([`SeatRow::group_id`]). Exactly one: its object, `Obj::Row` of its
/// digest. Two or more: [`Rivals`], and the reference concludes nothing. None held: `Ok(None)`.
///
/// The crate resolves no reference by id itself: [`crate::trust`] walks keys, and a root grant's scope is compared
/// as a row digest ([`crate::root::RootReading`]). A caller that holds such a reference as a group id resolves it
/// here first, and reads nothing through it while it is [`Rivals`].
pub fn group_of<'r, R: SeatRow + 'r>(
    rows: impl IntoIterator<Item = &'r R>,
    gid: &R::Id,
) -> Result<Option<ObjOf<R>>, Rivals<R::Id>> {
    let mut held: Vec<R::Id> = rows
        .into_iter()
        .filter(|r| founding(*r) && (r.id() == gid || r.group_id() == Some(gid)))
        .map(|r| r.id().clone())
        .collect();
    held.sort_unstable();
    held.dedup();
    match held.len() {
        0 => Ok(None),
        1 => Ok(Some(Obj::Row(held.remove(0)))),
        _ => Err(Rivals(held)),
    }
}

/// The group a reference naming a row of its chain resolves to: the object of held row `head` (a founding row is
/// its own), whatever other founding rows share its declared id. `None` where `head` is not held or carries no object.
pub fn group_at<'r, R: SeatRow + 'r>(get: &dyn Fn(&R::Id) -> Option<&'r R>, head: &R::Id) -> Option<ObjOf<R>> {
    get(head)?.obj()
}

/// Why an acceptance does not admit its key into a group ([`widening_enabled`], the seat rule's widening arm): the
/// text's refusals of CC 3.1.3.2 "Admission", each by its token ([`Refusal::token`]). The first two are the retryable
/// ones (the row they name is not held, or not an admitted one); the others are terminal. There is no token for
/// "joins by vouch only": the vouch is the proposal's emitter being an active member at the head the proposal names.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// `membership_acceptance_unresolved`: no acceptance is held, or the one named is spent (a widening in the past
    /// already seated its key by it, Admission (5)).
    AcceptanceUnresolved,
    /// `membership_proposal_unresolved`: the proposal the acceptance answers is not held, or is no admitted one: not a
    /// proposal naming one key, or its emitter is no active member at the head it names (a founder under
    /// `founder_only`, the body the group counts: [`counted_body`]).
    ProposalUnresolved,
    /// `membership_declined`: the key declined the proposal, and withdrew the acceptance the widening cites.
    Declined,
    /// `membership_proposal_expired`: the widening is not before the proposal's `expires_at`, the proposal states none,
    /// or its emitter withdrew it (a withdrawn proposal counts as expired).
    ProposalExpired,
    /// `membership_acceptance_mismatch`: the acceptance answers no proposal, is not the key's, or names another group
    /// or role than the proposal.
    AcceptanceMismatch,
    /// `membership_proposal_expiry_invalid`: the proposal states no valid end ([`proposal_expiry_valid`]: no
    /// `expires_at`, no `asserted_at`, an end not after it, or more than 30 days after it). The text names no token;
    /// this one is ours. Terminal: nothing rests on such a proposal, whatever else its rows say.
    ProposalExpiryInvalid,
    /// `membership_acceptance_withdrawn`: terminal: the acceptance the widening names is withdrawn by its key in the
    /// widening's causal past, and no decline stands there (CC 3.1.3.2, #121). Not retryable: nothing arrives in a
    /// widening's own past.
    AcceptanceWithdrawn,
    /// `membership_reply_conflict`: both a live acceptance and a live decline by the key to one proposal in the
    /// widening's past (a reply its key withdrew in that past is not read).
    ReplyConflict,
    /// `acceptance_not_counted`: in a public room (its first record states `cohort_subkind: public`) the acceptance is from a key with no
    /// occurrence on a node with a live federation-scope owner-binding (CC 4.4.3.6; `public_consent`). The text names no token; this one
    /// is the module's ([`crate::public_rooms::Acceptance::NotCounted`]). Not retryable by the rows of the proposal: the host's facts change it.
    AcceptanceNotCounted,
}

impl Refusal {
    /// The text's token of the refusal.
    pub fn token(self) -> &'static str {
        match self {
            Refusal::AcceptanceUnresolved => "membership_acceptance_unresolved",
            Refusal::ProposalUnresolved => "membership_proposal_unresolved",
            Refusal::Declined => "membership_declined",
            Refusal::ProposalExpired => "membership_proposal_expired",
            Refusal::AcceptanceMismatch => "membership_acceptance_mismatch",
            Refusal::ReplyConflict => "membership_reply_conflict",
            Refusal::AcceptanceWithdrawn => "membership_acceptance_withdrawn",
            Refusal::ProposalExpiryInvalid => "membership_proposal_expiry_invalid",
            Refusal::AcceptanceNotCounted => crate::public_rooms::Acceptance::NotCounted.as_str(),
        }
    }
}

/// Whether `q`, an invitation or a reply to one, was taken back among the concluded `rows`: a withdrawal naming it as target, by the party that signed it
/// ([`same_author`]: any live device of the person). CC 3.1.3.2: "The inviter withdraws a proposal with the ordinary `withdraws`", and "K's withdrawal of one
/// reply ends the difference" (#121). A stranger's withdrawal of it is none. The ONE reading, for [`admission`], [`proposal_state`] and a family's lone admission.
pub(crate) fn taken_back<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    q: &R,
) -> bool {
    let takes = |w: &&R| w.seat_kind() == SeatKind::Withdraw && w.target() == Some(q.id());
    let near: Vec<&R> = rows.iter().map(|&i| g.row(i)).collect();
    let past = |a: &R::Id, b: &R::Id| g.idx(a).zip(g.idx(b)).is_some_and(|(a, b)| g.in_past(a, b));
    near.iter().copied().filter(takes).any(|w| same_author(&near, &past, law, spec, w, q))
}

/// Key `k`'s live replies of `kind` (an acceptance or a decline) to proposal `pid` among the concluded `rows`: the
/// replies not withdrawn among those rows ([`taken_back`]), the ONE reading of a reply, for [`admission`] and
/// [`proposal_state`]. A widening is judged over its own causal past, so `rows` there are that past.
pub(crate) fn live_replies<'a, R: SeatRow, S: CutSpec<R>>(
    g: &'a Graph<'_, R>,
    rows: &'a [usize],
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    pid: &R::Id,
    kind: SeatKind,
) -> Vec<&'a R> {
    rows.iter()
        .map(|&q| g.row(q))
        .filter(|q| {
            q.seat_kind() == kind
                && reply_by(g, rows, law, spec, q, k)
                && q.answers() == Some(pid)
                && !taken_back(g, rows, law, spec, q)
        })
        .collect()
}

/// The keys the signer of row `at` signs as, read in `at`'s OWN past among `rows` ([`person_set_over`]).
fn signs_as_at<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
) -> BTreeSet<R::Key> {
    let past: Vec<&R> = rows.iter().copied().filter(|&q| q != at && g.in_past(q, at)).map(|q| g.row(q)).collect();
    signs_on(&past, law, spec, g.row(at), k)
}

/// Reply `q` is the invited person `k`'s: signed by `k`, or by another live device of `k`, read in `q`'s own past (an
/// act in a room is its person's, from any live device; a device evicted or revoked before it, a key of two persons
/// and an agent's key speak for nobody). The Python twin is `seat.reply_by`.
fn reply_by<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    q: &R,
    k: &R::Key,
) -> bool {
    g.idx(q.id()).is_some_and(|qi| signs_as_at(g, rows, law, spec, qi, q.signer()).contains(k))
}

/// Whether key `k` holds a live reply of `kind` to proposal `pid` among the concluded `rows` ([`live_replies`]).
fn reply_held<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    pid: &R::Id,
    kind: SeatKind,
) -> bool {
    !live_replies(g, rows, law, spec, k, pid, kind).is_empty()
}

/// The vouch: the proposal `pr` (held at index `pi`) over group `obj` has its emitter an active member at the head it
/// names (Q11: that head, no instant), or a founder where the group counts its founders ([`counted_body`]): the ONE
/// reading, for [`admission`] and [`proposal_state`].
#[allow(clippy::too_many_arguments)]
pub(crate) fn proposal_vouched<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    pi: usize,
    pr: &R,
    obj: &ObjOf<R>,
    judged: Option<&LoneMemo<R::Id>>,
) -> bool {
    let state = judged.map(MembersAt::with_lone);
    let anc: Vec<usize> = in_past_of(g, rows.iter().copied(), pi);
    let pp = Past::new(g, pi, &anc);
    counted_body(&pp, law, spec, pr).is_some_and(|sc| {
        let members = members_at_c(&pp, law, spec, obj, pr.head(), sc, state.as_ref());
        // a device key of a member's person emits for it: one voice per person, as every count. A key the room has seated as a machine puts nobody forward,
        // also where a member's seat names it
        let rows: Vec<&R> = pp.rows().collect();
        let pers = Persons::of_row(&rows, law, spec, obj, Some(pr), None);
        let emitter: BTreeSet<R::Key> = core::iter::once(pr.signer().clone()).collect();
        !pers.seated.contains(pr.signer())
            && (members.contains(pr.signer()) || !pers.voices(&emitter, &members).is_empty())
    })
}

/// CC 3.1.3.2 Admission (1) to (5), for key `k` and its acceptance `a`, over the concluded rows `rows` (indexes into
/// `g`, ascending). `widening`: the widening that cites it, whose role, group and stated instant are read ((3) and (4):
/// the widening is before the proposal's `expires_at`, both as the rows state them, never a clock); `None`: the door's
/// question, whether the acceptance could admit at all.
fn admission<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    a: &R,
    widening: Option<&R>,
) -> Result<(), Refusal> {
    let facts =
        widening.map(|w| Widening { obj: w.obj(), role: role_of(w), at: w.asserted(), id: w.id(), judged: None });
    admission_over(g, rows, law, spec, k, a, facts)
}

/// What [`admission`] reads of the row that cites the acceptance: its object, role, stated instant and id. A counted
/// widening is such a row; so is the landing of a family's lone admission (CC 3.3.4), which states no object or role of
/// its own, so its proposal's are given.
pub(crate) struct Widening<'w, R: SeatRow> {
    /// The group the row seats its key in.
    pub obj: Option<ObjOf<R>>,
    /// The role it states.
    pub role: Option<&'w R::Word>,
    /// Its stated instant (`asserted_at`).
    pub at: Option<i64>,
    /// Its id (a widening is not its own spend).
    pub id: &'w R::Id,
    /// What the reading in hand has judged of a family's lone landings ([`LoneMemo`]).
    pub judged: Option<&'w LoneMemo<R::Id>>,
}

impl<R: SeatRow> Widening<'_, R> {
    /// The row's stated instant, as [`SeatRow::asserted`] says it of a counted widening.
    fn asserted(&self) -> Option<i64> {
        self.at
    }
}

/// [`admission`] over the facts of the citing row.
pub(crate) fn admission_over<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    k: &R::Key,
    a: &R,
    widening: Option<Widening<'_, R>>,
) -> Result<(), Refusal> {
    let Some(pid) = a.answers().filter(|_| a.seat_kind() == SeatKind::Accept && reply_by(g, rows, law, spec, a, k))
    else {
        return Err(Refusal::AcceptanceMismatch);
    };
    let held = |q: usize| rows.binary_search(&q).is_ok();
    let Some(pi) = g.idx(pid).filter(|&i| held(i)) else { return Err(Refusal::ProposalUnresolved) };
    let pr = g.row(pi);
    // (1): a proposal for this group (and role) naming this key, and only it: one naming nobody admits nobody
    let Some(obj) = pr.obj().filter(|_| pr.seat_kind() == SeatKind::Proposal) else {
        return Err(Refusal::ProposalUnresolved);
    };
    if pr.to() != core::slice::from_ref(k) {
        return Err(Refusal::AcceptanceMismatch);
    }
    if widening.as_ref().is_some_and(|w| w.obj.as_ref() != Some(&obj) || (w.role.is_some() && w.role != role_of(pr))) {
        return Err(Refusal::AcceptanceMismatch);
    }
    // the proposal's stated end is no valid end: nothing rests on it, before any reply, withdrawal or time is read
    if !proposal_expiry_valid(law, pr) {
        return Err(Refusal::ProposalExpiryInvalid);
    }
    // the key's live replies to the proposal, judged over these rows (CC 3.1.3.2, #121): a withdrawn acceptance is
    // no acceptance (a live decline then declines; none: `membership_acceptance_withdrawn`, terminal), and a live
    // decline beside a live acceptance is both replies in the past
    let declined = reply_held(g, rows, law, spec, k, pid, SeatKind::Decline);
    if taken_back(g, rows, law, spec, a) {
        return Err(if declined { Refusal::Declined } else { Refusal::AcceptanceWithdrawn });
    }
    if declined {
        return Err(Refusal::ReplyConflict);
    }
    // (2): not withdrawn by its emitter (the ordinary `withdraws`), and (3), (4): the widening before its end
    if taken_back(g, rows, law, spec, pr) {
        return Err(Refusal::ProposalExpired);
    }
    match (pr.expires(), widening.as_ref()) {
        (None, _) => return Err(Refusal::ProposalExpired),
        (Some(e), Some(w)) if w.asserted().is_none_or(|t| t >= e) => return Err(Refusal::ProposalExpired),
        _ => {}
    }
    // the vouch: its emitter an active member at the head it names (Q11: that head, no instant), or a founder where
    // the group counts its founders ([`counted_body`])
    let vouched = proposal_vouched(g, rows, law, spec, pi, pr, &obj, widening.as_ref().and_then(|w| w.judged));
    if !vouched {
        return Err(Refusal::ProposalUnresolved);
    }
    // (5): the acceptance is unspent: no widening in the past already seated its key by it
    let spent = rows.iter().any(|&q| {
        let q = g.row(q);
        widening.as_ref().is_none_or(|w| q.id() != w.id)
            && q.seat_kind() == SeatKind::Offer
            && q.conf() == Some(Conf::Group)
            && q.obj().as_ref() == Some(&obj)
            && q.to().contains(k)
            && q.names().contains(a.id())
    });
    if spent {
        return Err(Refusal::AcceptanceUnresolved);
    }
    // a public room: the joiner's acceptance counts only from an announced key (`public_consent`)
    if !public_consent(spec, &|i: &R::Id| g.idx(i).map(|j| g.row(j)), &obj, a.signer()) {
        return Err(Refusal::AcceptanceNotCounted);
    }
    Ok(())
}

/// Whether the acceptance `acceptance` could admit its key `signer` into the group its proposal names, over the
/// concluded rows `c` (CC 3.1.3.2 Admission (1), (2) and (5), and the vouch): the door's question before a widening is
/// signed, with the text's tokens ([`Refusal::token`]). `Err(Refusal::AcceptanceUnresolved)` also where the acceptance
/// is not held or concluded. The widening's own instant against the proposal's `expires_at` ((3), (4)) is read by the
/// seat rule over the widening itself ([`seat_rule`]).
pub fn widening_enabled<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    acceptance: &R::Id,
    signer: &R::Key,
) -> Result<(), Refusal> {
    let Some(ai) = c.g.idx(acceptance).filter(|&i| c.concluded(i)) else { return Err(Refusal::AcceptanceUnresolved) };
    admission(&c.g, c.cs(), law, spec, signer, c.g.row(ai), None)
}

/// Where an invitation stands: [`proposal_state`]'s answer, one per state of Server's invitation (`pending`,
/// `accepted`, `joined`, `declined`, `expired`, `withdrawn`; `contested` is shown as the text says: both replies held),
/// and the two a reader of held rows can be told besides (`waits`: a row the answer depends on is not held;
/// `not_a_proposal`, and `invalid`: its stated end is no valid end).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ProposalState<I> {
    /// The proposal row is not held (or not concluded): retry when it is. Names the row waited for.
    Waits(I),
    /// The row is no admitted proposal: not a [`SeatKind::Proposal`], not naming one group and exactly one key, or
    /// its emitter does not vouch (no active member at the head it names, [`Refusal::ProposalUnresolved`]).
    NotAProposal,
    /// The proposal's emitter withdrew it (a concluded [`SeatKind::Withdraw`] naming it as target, signed by its own
    /// signer: the one reading [`widening_enabled`] has as `membership_proposal_expired`).
    Withdrawn,
    /// The invitee holds both a live (unwithdrawn) acceptance and a live decline of it (`membership_reply_conflict` as
    /// the text says).
    Contested,
    /// The invitee's live (unwithdrawn) decline of it is held, with no live acceptance: terminal
    /// (`membership_declined`).
    Declined,
    /// The proposal states no valid end ([`proposal_expiry_valid`]): terminal, nothing rests on it. Read before
    /// any reply, withdrawal, widening or the clock.
    Invalid,
    /// A concluded widening seats the invitee through this proposal: it cites an acceptance of the proposal, over the
    /// proposal's group, and is not one of a contested pair. Several can stand (two acceptances of one proposal, each
    /// spent by its own widening; a contest a deciding row ended): the id is the least, a listing choice, the state
    /// the same whichever is named. A family's lone admission that landed and stands ([`crate::window::lone_admission`]) is
    /// also one: the id is its landing's (the least where several stand).
    Joined(I),
    /// The invitee's acceptance is held and admits ([`widening_enabled`]'s `Ok`: vouched, the proposal not withdrawn;
    /// or spent only by a contested pair of widenings, which seat no one): no concluded widening yet.
    /// Names the least such acceptance's id. Once accepted it is never `Expired`: the widening's own instant is read
    /// against `expires_at` by the seat rule ([`Refusal::ProposalExpired`]).
    Accepted(I),
    /// No admitting acceptance is held and `now >= expires` (or the proposal states no end: `expires_at` is required,
    /// and a proposal stating none is `membership_proposal_expired`).
    Expired,
    /// Otherwise: open, awaiting the invitee's reply.
    Pending,
}

impl<I> ProposalState<I> {
    /// The state's token: `waits`, `not_a_proposal`, `invalid`, `withdrawn`, `contested`, `declined`, `joined`, `accepted`,
    /// `expired`, `pending`.
    pub fn as_str(&self) -> &'static str {
        match self {
            ProposalState::Waits(_) => "waits",
            ProposalState::NotAProposal => "not_a_proposal",
            ProposalState::Invalid => "invalid",
            ProposalState::Withdrawn => "withdrawn",
            ProposalState::Contested => "contested",
            ProposalState::Declined => "declined",
            ProposalState::Joined(_) => "joined",
            ProposalState::Accepted(_) => "accepted",
            ProposalState::Expired => "expired",
            ProposalState::Pending => "pending",
        }
    }
}

/// Where the invitation `proposal` stands over the concluded rows `c` (an invitation's states, as Server shows them):
/// the same admission machinery as [`widening_enabled`] (the same reply, withdrawal and vouch readings), read for the
/// proposal rather than for one acceptance.
///
/// Precedence, first that holds: [`ProposalState::Waits`] / [`ProposalState::NotAProposal`] (nothing else is
/// answerable of a row not held or no proposal), `Invalid` (a stated end that is no valid end: terminal, nothing rests
/// on it), `Joined` (a concluded widening seated the invitee through it: the
/// admission was checked over the widening's own past, so a withdrawal or a decline it did not see changes nothing
/// it gave; a join is final), `Withdrawn` (the emitter ended the invitation: nothing the invitee does after or before
/// reopens it), `Contested` (both live replies held: neither is read; a reply its key withdrew is not read, CC 3.1.3.2,
/// #121, so withdrawing one reply ends the difference), `Declined` (a terminal reply is read before time: an
/// invitation declined after its end is declined), `Accepted` (an acceptance is read before time: accepted, then
/// past its end, is accepted), `Expired`, `Pending`.
///
/// `now` is the CALLER's instant, in the unit [`SeatRow::expires`] states its end in (the crate holds no clock and
/// never converts): `Expired` is `now >= expires` (the end itself is past, as a widening at the end is not before it).
/// Monotone in the held rows for a fixed `now`, but `now` moving can move `Pending` to `Expired`: the answer is a
/// reading AT `now`, never a fact the rows hold.
pub fn proposal_state<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    proposal: &R::Id,
    now: i64,
) -> ProposalState<R::Id> {
    let (g, rows) = (&c.g, c.cs());
    let Some(pi) = g.idx(proposal).filter(|&i| c.concluded(i)) else { return ProposalState::Waits(proposal.clone()) };
    let pr = g.row(pi);
    let (Some(obj), [k]) = (pr.obj().filter(|_| pr.seat_kind() == SeatKind::Proposal), pr.to()) else {
        return ProposalState::NotAProposal;
    };
    if !proposal_vouched(g, rows, law, spec, pi, pr, &obj, None) {
        return ProposalState::NotAProposal;
    }
    if !proposal_expiry_valid(law, pr) {
        return ProposalState::Invalid;
    }
    // the acceptances of this proposal that admit (the door's `Ok`), and the widenings that cite one and seat
    let admitting: Vec<&R> = live_replies(g, rows, law, spec, k, proposal, SeatKind::Accept)
        .into_iter()
        .filter(|a| {
            // spent (`AcceptanceUnresolved`) only by a widening of a contested pair: held and valid still
            matches!(admission(g, rows, law, spec, k, a, None), Ok(()) | Err(Refusal::AcceptanceUnresolved))
        })
        .collect();
    let cites_any = |w: &R| {
        w.seat_kind() == SeatKind::Offer
            && w.conf() == Some(Conf::Group)
            && w.obj().as_ref() == Some(&obj)
            && w.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == AGENT)
            && w.to().contains(k)
            && rows.iter().map(|&q| g.row(q)).any(|a| {
                a.seat_kind() == SeatKind::Accept
                    && reply_by(g, rows, law, spec, a, k)
                    && a.answers() == Some(proposal)
                    && w.names().contains(a.id())
            })
    };
    // a widening of a contested pair seats nobody
    let seats = Seats::new(c, law, spec, None);
    let contested = seats.contested().clone();
    let joined = rows
        .iter()
        .map(|&q| g.row(q))
        .filter(|w| cites_any(w) && !contested.iter().any(|(a, b)| a == w.id() || b == w.id()))
        .map(|w| w.id())
        .min();
    if let Some(w) = joined {
        return ProposalState::Joined(w.clone());
    }
    // a family's lone admission that landed and stands seats the person too: joined, the landing its row (the least where
    // several stand)
    let lone = family_lone_landings(c, law, spec, &BTreeSet::new(), &LoneMemo::default(), &|i| seats.cut().counts(i))
        .into_iter()
        .filter(|w| g.row(w.opener).id() == proposal)
        .map(|w| g.row(w.at).id())
        .min();
    if let Some(l) = lone {
        return ProposalState::Joined(l.clone());
    }
    if taken_back(g, rows, law, spec, pr) {
        return ProposalState::Withdrawn;
    }
    let accepted = reply_held(g, rows, law, spec, k, proposal, SeatKind::Accept);
    let declined = reply_held(g, rows, law, spec, k, proposal, SeatKind::Decline);
    if accepted && declined {
        return ProposalState::Contested;
    }
    if declined {
        return ProposalState::Declined;
    }
    if let Some(a) = admitting.iter().map(|a| a.id()).min() {
        return ProposalState::Accepted(a.clone());
    }
    if pr.expires().is_none_or(|e| now >= e) {
        return ProposalState::Expired;
    }
    ProposalState::Pending
}

/// The seat rule's widening arm: counted offer `r` of the member or agent seat over a community or a family seats each
/// key of [`SeatRow::to`] not active in the group at the heads it names only through an admitted acceptance of that key
/// ([`admission`]). A role change of an active member, a merge, a landed window, a recovery widening and a node's or
/// a founder's seat (infrastructure) are no widening.
fn admission_stands<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    r: &R,
    obj: &ObjOf<R>,
    cache: &MembersAt<R>,
) -> bool {
    let get = |i: &R::Id| p.get(i);
    let widening = matches!(
        act_of(law, &get, r),
        Some((Act::Admit, ScopeClass::Member | ScopeClass::Agent, CommunityKind::Community | CommunityKind::Family))
    );
    if !widening || r.merge() || r.landing().is_some() || r.bundle().is_some() {
        return true;
    }
    r.to().iter().all(|k| {
        let active = ["member", AGENT]
            .into_iter()
            .any(|sc| members_at_with(p, law, spec, obj, r.head(), sc, Some(cache)).contains(k));
        active
            || r.names().iter().filter_map(|n| p.get(n)).any(|a| {
                a.seat_kind() == SeatKind::Accept
                    && admission(p.graph(), p.ancestors(), law, spec, k, a, Some(r)).is_ok()
            })
    })
}

/// The contested pairs of widenings of `c` (CC 3.1.3.2 Admission (5), "two concurrent widenings citing one acceptance
/// are contested until a row naming both decides"; CC 2.7.7 rule 2: both count or neither): counted offers of the
/// member or agent seat that cite the same acceptance of a proposal ([`SeatRow::answers`]) for a key they both seat,
/// neither in the other's past, with no DECIDING row. A deciding row is a counted change over the SAME group (the two
/// widenings' object) that has both in its own past (the row naming both: from it on neither is contested), and that
/// is itself neither void (`void`: behind the reader's line, or not counted by the cut) nor contested. A row of
/// another group, or a contested or void one, decides nothing. Each pair is `(i, j)` with `i < j`. One widening with
/// the other in its past is the spent acceptance ([`widening_enabled`]): the later one concludes nothing.
fn contested_pairs<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    void: &dyn Fn(usize) -> bool,
) -> Vec<(usize, usize)> {
    let g = &c.g;
    let cites = |i: usize, k: &R::Key| -> Vec<R::Id> {
        let r = g.row(i);
        r.names()
            .iter()
            .filter(|n| {
                g.idx(n).is_some_and(|a| {
                    let a = g.row(a);
                    a.seat_kind() == SeatKind::Accept && a.answers().is_some() && reply_by(g, c.cs(), law, spec, a, k)
                })
            })
            .cloned()
            .collect()
    };
    let widenings: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| {
            let r = g.row(i);
            r.seat_kind() == SeatKind::Offer
                && r.conf() == Some(Conf::Group)
                && r.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == AGENT)
                && !r.to().is_empty()
        })
        .collect();
    let mut sharing: Vec<(usize, usize)> = Vec::new();
    for (n, &i) in widenings.iter().enumerate() {
        for &j in &widenings[n + 1..] {
            let (a, b) = (g.row(i), g.row(j));
            if a.obj() != b.obj() || g.in_past(i, j) || g.in_past(j, i) {
                continue;
            }
            let shared = a.to().iter().any(|k| {
                let mine = cites(j, k);
                b.to().contains(k) && cites(i, k).iter().any(|x| mine.contains(x))
            });
            if shared {
                sharing.push((i, j));
            }
        }
    }
    // a deciding row that is itself contested decides nothing, and that contests more: read to a fixed point (the
    // set only grows, from the pairs no row decides to those whose deciders are all out)
    let mut contested: BTreeSet<usize> = BTreeSet::new();
    loop {
        let pairs: Vec<(usize, usize)> = sharing
            .iter()
            .copied()
            .filter(|&(i, j)| {
                let o = g.row(i).obj();
                !c.cs().iter().any(|&m| {
                    m != i
                        && m != j
                        && g.in_past(i, m)
                        && g.in_past(j, m)
                        && g.row(m).conf() == Some(Conf::Group)
                        && g.row(m).obj() == o
                        && !void(m)
                        && !contested.contains(&m)
                })
            })
            .collect();
        let now: BTreeSet<usize> = pairs.iter().flat_map(|&(i, j)| [i, j]).collect();
        if now == contested {
            return pairs;
        }
        contested = now;
    }
}

/// The class of an owner-binding (OWNERS.md): `(false, None)` the general class (a person's key: the owner outside rooms), or
/// `(true, room)` a room key's, `room` the room its voice's founding record states ([`SeatRow::room`]; `None` stated none, one
/// class of its own).
type OwnerClass<R> = (bool, Option<ObjOf<R>>);

/// The owner a reading asks (OWNERS.md): `None` the general owner; `Some(room)` the owner in that room, a room key of a voice
/// of it (`Some(None)`: the voices whose founding record states no room).
type Ask<'a, R> = Option<&'a Option<ObjOf<R>>>;

/// The ONE qualification of an owner (CC 3.2 "Who owns a key"), over `rows`, the set a reading reads: (a) a person
/// ([`owner_is_person`]); or (b) in a private room, a room key that is no agent's ([`registered_agents`]) and that
/// `voice_holds` says holds a live `key` seat, by the scope the voice's founding row names, in a voice community
/// founded in `rows`. `voice_holds(room, scope, key)` is the caller's seat reading: [`Seats::holders`] for a reading
/// over a concluded set, the walk's live seats for the agent duty seat's `bound` test inside the build. Both callers
/// read this and no second copy; a set that does not hold the registration qualifies no one (fail closed).
fn owner_qualifies_in<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    rows: &[&'r R],
    gate: Option<&[&'r R]>,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    voice_holds: &dyn Fn(&ObjOf<R>, &str, &R::Key) -> bool,
    owner: &R::Key,
    at: Option<&R::Id>,
) -> bool {
    owner_is_person(law, rows, gate.unwrap_or(rows), owner, at)
        || owner_voice_in(law, rows, get, voice_holds, owner).is_some()
}

/// The founding row of the voice (a roster of room keys) in which key `owner` holds a live seat, as a room key (CC 3.2 "the
/// same, under room keys"), or `None`: the room key is no agent's ([`registered_agents`]) and its seat has not ended (`voice_holds`,
/// as [`owner_qualifies_in`]). The one reading of "a room key" that [`owner_qualifies_in`] and [`Seats::owner_class`] share. The
/// Python twin is `seat.owner_voice`.
fn owner_voice_in<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    rows: &[&'r R],
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    voice_holds: &dyn Fn(&ObjOf<R>, &str, &R::Key) -> bool,
    owner: &R::Key,
) -> Option<&'r R> {
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let holds = |g: &R| {
        let obj = Obj::Row(g.id().clone());
        founding(g)
            && kind_of(law, get, &obj) == Some(CommunityKind::Voice)
            // an agent's voice owns nothing: a voice whose every first record is its first key's own word (`KEY_KIND.md` 5d). A word
            // the first key signs later changes nothing for the voice
            && !is_agent_voice(law, &by, &obj)
            && g.scope().is_some_and(|sc| {
                // CC 3.2 under room keys: the voice is NAMED by its first room key, and ANY live key of the voice qualifies
                // it, so removing the first key leaves its nodes owned
                voice_holds(&obj, sc.as_ref(), owner)
                    || (g.to().contains(owner) && {
                        let mut cands: BTreeSet<R::Key> = g.to().iter().cloned().collect();
                        for q in rows.iter() {
                            if q.seat_kind() == SeatKind::Offer && q.obj().as_ref() == Some(&obj) {
                                cands.extend(q.to().iter().cloned());
                            }
                        }
                        cands.iter().any(|k| voice_holds(&obj, sc.as_ref(), k))
                    })
            })
    };
    // the least id, never the first row met: a key two voices seat has one answer in every order
    rows.iter().copied().filter(|&g| holds(g)).min_by(|a, b| a.id().cmp(b.id()))
}

/// A key an owner binding may name as owner (CC 3.2, "Who owns a key": the owner is an adult, "a `federation_keys`
/// identity with `user` in its `identity_type` that is not itself steward-bound"): it has a concluded `user`
/// registration among `rows`, the set an owner reading reads ([`SeatRow::user_registration`]; a set holding `accord_holder` beside `user` counts, one of
/// `accord_holder` alone does not) SIGNED BY THE OWNER KEY ITSELF (the identity type is the key's own record: a
/// registration another key signed over it states nothing the key said, so it is no `user` registration of the
/// key), and is not itself steward-bound, which here is: a concluded owner offer of its own over itself naming
/// another key as owner, with no ADMITTED withdrawal of it ([`withdrawal_admitted`]: a concluded withdrawal its
/// signer may make; a withdrawal that is no end of the binding frees nothing). A registration that states the person is placed in a minor band
/// ([`SeatRow::registrant_in_minor_band`], the host's answer on the person's own node) is no registration here: the binding counts for nothing; an owner
/// with no band counts.
///
/// The registration takes either of two shapes, one row one seat kind: the `registered` offer over the key (a node's,
/// an agent's, a later record's), or, for a person's own genesis `key:record`, the FOUNDING of their self roster
/// ([`self_founding`] of scope `self`: an `Offer` of `Conf::Own` over its own row, `to` the key, signed by it; a
/// voice's founding is no person's federation record: room keys own by their own route, [`Seats::owner_qualifies`] (b)).
/// Each states [`SeatRow::user_registration`] and is the owner key's own. `gate` is the set the registration is read
/// over (`rows` unless [`owner_at_rows`] gives the whole concluded set a reader holds: T1 clarification, 2026-12-04); it
/// reads that a registration is HELD and no end of anything.
fn owner_is_person<R: SeatRow>(law: &SeatLaw, rows: &[&R], gate: &[&R], owner: &R::Key, at: Option<&R::Id>) -> bool {
    let o: ObjOf<R> = Obj::Key(owner.clone());
    // the owner's own words that it is a machine's (`KEY_KIND.md` 5g, 5h): none, in nearly every reading, and then nothing is built
    let is_word = |q: &R| word_of(law, q).is_some_and(|w| &w.0 == owner);
    let worded = rows.iter().chain(gate.iter()).any(|q| is_word(q));
    // the rows of `set`, each once, with the graph over them and the owner's words among them
    let read = |set: &mut dyn Iterator<Item = &R>| -> BTreeSet<R::Id> {
        let mut seen: BTreeSet<&R::Id> = BTreeSet::new();
        let uniq: Vec<&R> = set.filter(|q| seen.insert(q.id())).collect();
        let g = Graph::new(uniq.iter().copied());
        let words: Vec<usize> = uniq.iter().filter(|q| is_word(q)).filter_map(|q| g.idx(q.id())).collect();
        // every row that is a word of the owner or has one in its past
        uniq.iter()
            .filter(|q| g.idx(q.id()).is_some_and(|qi| words.iter().any(|&w| w == qi || g.in_past(w, qi))))
            .map(|q| q.id().clone())
            .collect()
    };
    // `machine`: the owner is a machine's AT THE BINDING `at`, the binding being its word or having it in its past, read over the
    // rows and the gate together (with no binding at hand: it has a word among them)
    let machine = worded
        && match at {
            Some(a) => read(&mut rows.iter().chain(gate.iter()).copied()).contains(a),
            None => true,
        };
    // `late`: the `user` records of the owner, among the rows the registration is read over, that have its machine word in their OWN
    // past. Such a record concludes nothing and is no registration
    let late: BTreeSet<R::Id> = if worded { read(&mut gate.iter().copied()) } else { BTreeSet::new() };
    // `gate`: the rows the registration is read over (the set read, or the whole set a reader holds); the binding and its
    // withdrawal stay in `rows`
    let registered = gate.iter().any(|&q| {
        q.user_registration()
            && !q.registrant_in_minor_band()
            && !late.contains(q.id())
            && q.signer() == owner
            && ((q.seat_kind() == SeatKind::Offer
                && q.scope().is_some_and(|s| s.as_ref() == "registered")
                && q.obj().as_ref() == Some(&o))
                || (q.conf() == Some(Conf::Own)
                    && q.to().contains(owner)
                    && q.scope().is_some_and(|s| s.as_ref() == "self")
                    && self_founding(law, q)))
    });
    let bound = rows.iter().any(|&q| {
        q.seat_kind() == SeatKind::Offer
            && q.scope().is_some_and(|s| s.as_ref() == "owner")
            && q.obj().as_ref() == Some(&o)
            && q.signer() == owner
            && !q.to().is_empty()
            && !q.to().contains(owner)
            && !rows.iter().any(|&w| {
                w.seat_kind() == SeatKind::Withdraw
                    && w.target() == Some(q.id())
                    && (w.signer() == q.signer() || q.to().contains(w.signer()) || q.author() == Some(w.signer()))
            })
    });
    registered && !bound && !machine
}
/// Whether withdrawal `w` of row `t` is one the seat rule admits: a key its signer signs as (`signs`: itself and the person it
/// speaks for, so any live device of the person) signed `t` or, for an offer, is a key it seats (the one test the Withdraw
/// arm of [`seat_rule`] applies before it concludes one).
fn withdrawal_admitted<R: SeatRow>(t: &R, signs: &BTreeSet<R::Key>) -> bool {
    if founds_itself(t) {
        return signs.iter().any(|k| t.to().contains(k));
    }
    signs.iter().any(|k| signed_by(t, k) || (t.seat_kind() == SeatKind::Offer && t.to().contains(k)))
}

/// The party a key signs as, from its [`person_set_over`] set: its person's key, itself for a key of no list, `None` for
/// nobody. The Python twin is `seat._party`.
fn party_of<K: Ord + Clone>(signs: &BTreeSet<K>, k: &K) -> Option<K> {
    if signs.is_empty() {
        return None;
    }
    Some(signs.iter().find(|x| *x != k).unwrap_or(k).clone())
}

/// CC 2.4.1.1 rule 1 for a key that speaks for nobody over `rows`, an act's own past: the key is still a live key of some
/// person there and has not revoked itself. That is a key two persons' lists hold: it speaks as neither, and it is live,
/// unremoved and unrevoked. A key removed from every list it was on takes nothing back. The Python twin is
/// `seat.own_key_live`.
fn own_key_live<R: SeatRow, S: CutSpec<R>>(rows: &[&R], law: &SeatLaw, spec: &S, k: &R::Key) -> bool {
    let pp = Persons::over(rows, law, spec, None, kv_of::<R, _>(spec));
    let core = pp.far.as_ref().unwrap_or(&pp.near);
    !core.machines.contains(k) && !core.revoked.contains(k) && !core.named(k).is_empty()
}

/// Whether withdrawal `r` of row `t` is by `t`'s author, or by a key `t` seats, as the seat rule reads it in the rows' own
/// pasts (R6 of `PERSONS_AND_DEVICES.md`; CC 2.4.1.1 rule 1; CC 2.6.1.7). The signer of `t` is read as the party it signed as
/// AT `t` ([`person_at_row`]) and `r`'s signer as the party it signs as at `r`: `r` is by `t`'s author where the two are one.
/// So a row signed on one device of a person is taken back from any live device of that person, and a key that was its
/// person's at `t` and is not at `r` (removed, the removal in `r`'s past) takes nothing back, the rows it signed itself
/// included. A key that speaks for nobody at `r` because two persons' lists hold it still takes back a row it signed itself
/// ([`own_key_live`]). Over a device list or a voice's list a row is taken back only by the key that signed it: the keys are
/// read, no person. The other keys on `t` (its cosigners, the keys an offer seats) are read as a key `r`'s signer signs as.
/// The Python twin is `seat.withdraws_as_author`.
fn withdraws_as_author<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    get: &dyn Fn(&R::Id) -> Option<&'a R>,
    t: &R,
    r: &R,
) -> bool {
    let mine: Vec<&R> = p.rows().collect();
    let signs = signs_on(&mine, law, spec, r, r.signer());
    let top = t.target().or(t.of());
    let over = t.obj().or_else(|| top.and_then(get).and_then(|x| x.obj()));
    if founds_itself(t) || over.is_some_and(|o| is_self_kind(kind_of(law, get, &o))) {
        return withdrawal_admitted(t, &signs);
    }
    let seats = |x: &R::Key| t.seat_kind() == SeatKind::Offer && t.to().contains(x);
    let (s, k) = (t.signer(), r.signer());
    if signs.iter().any(|x| (x != s && signed_by(t, x)) || seats(x)) {
        return true;
    }
    let pr = party_of(&signs, k);
    if pr.is_some() && pr == party_of(&person_at_row(p, law, spec, t, s), s) {
        return true;
    }
    pr.is_none() && s == k && own_key_live(&mine, law, spec, k)
}

/// An offer that is its own object: the founding record of a room or of a key roster. It is withdrawn by those it
/// lists, each for itself (CC 3.1.3.2: it seats a listed member that signed it; CC 4.5.4); a signer it does not list
/// has no seat in it.
fn founds_itself<R: SeatRow>(o: &R) -> bool {
    o.seat_kind() == SeatKind::Offer && matches!(o.obj(), Some(Obj::Row(i)) if &i == o.id())
}

/// An owner-binding row: an offer of scope `owner` (one row, the owned key's statement and the owner's).
fn binding_row<R: SeatRow>(t: &R) -> bool {
    t.seat_kind() == SeatKind::Offer && t.scope().is_some_and(|s| s.as_ref() == "owner")
}

/// The signer of withdrawal `w` is a voice of owner-binding `t` (CC 2.4.1.1; CC 2.6.1.3): the node key (the row's
/// signer), its owner statement's key ([`SeatRow::to`]), its [`SeatRow::author`], or a key of the author's person read in
/// `w`'s own past (`past`, the rows of it without `w`, [`Persons::voice`]). A cosigner presented beside them is no voice of the
/// binding: its withdrawal ends nothing.
fn binding_voice<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    t: &R,
    w: &R,
    past: &dyn Fn() -> Vec<&'r R>,
) -> bool {
    let s = w.signer();
    if s == t.signer() || t.to().contains(s) || t.author() == Some(s) {
        return true;
    }
    let Some(a) = t.author() else { return false };
    let rows = past();
    let pp = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    let v = pp.voice(s);
    v.is_some() && v == pp.voice(a)
}

/// The person key `k` speaks for as the ACT on row `at` reads it (R3 of PERSONS_AND_DEVICES.md): the link from a device to
/// its person from every row held (and any the spec's links give), whether or not the act names it, and every end held
/// EXCEPT one that has the act in its past (the removal reaches the act, so the act stands); an end beside the act or
/// before it takes its authority. This is not a VOTE's reading (R3b). `skip` leaves rows out; `drop_registered` leaves
/// out a key record's own end (a key's revocation is read by [`live_owner`], with its stated moment). `seat.rep_for_act`.
#[allow(clippy::too_many_arguments)]
#[allow(clippy::nonminimal_bool)]
fn act_person<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
    kv: &dyn crate::key_end::KeyView<R::Id, R::Key>,
    skip: &dyn Fn(usize) -> bool,
    drop_registered: bool,
) -> Option<R::Key> {
    // a key that two persons' lists hold for the act acts for nobody ([`lists_hold_two`])
    if lists_hold_two(c, law, spec, at, k, skip) {
        return None;
    }
    let get = |i: &R::Id| c.g.idx(i).map(|j| c.g.row(j));
    let is_end = |r: &R| r.key_revocation().is_none() && ends_of_key(&get, r, k);
    let rows: Vec<&R> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| {
            let r = c.g.row(q);
            !skip(q)
                && !(is_end(r) && end_reaches(c, q, at))
                && !(drop_registered
                    && r.seat_kind() == SeatKind::Unseat
                    && r.scope().is_some_and(|s| s.as_ref() == "registered"))
        })
        .map(|q| c.g.row(q))
        .collect();
    Persons::over(&rows, law, spec, None, kv).voice(k)
}

/// [`binding_voice`] as the READER takes it, where a withdrawal `w` ends a binding `t` (R3): the node key, or the key whose
/// act reading ([`act_person`], over every row held but `w` and the rows that have it in their past) speaks for the person the
/// binding's author names. A removed device's withdrawal that the removal does not reach ends nothing.
fn binding_voice_read<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, t: &R, w: &R) -> bool {
    let s = w.signer();
    if s == t.signer() {
        return true;
    }
    let (Some(a), Some(wi)) = (t.author(), c.g.idx(w.id())) else { return false };
    let skip = |q: usize| q == wi || c.g.in_past(wi, q);
    act_person(c, law, spec, wi, s, kv_of::<R, _>(spec), &skip, false).as_ref() == Some(a)
}

/// The owner `o` (a person, named by its first key, or a voice by its first room key) still has a live key at `at`: one key
/// of the person ever seated and not evicted that has not revoked itself ([`crate::key_end::revoked_at`], with its stated
/// moment). "Is the owner revoked" for a person is that it has NO live key left: its first key revoking itself leaves its
/// other devices (R2, D12); a lone key that revoked itself leaves none. `seat.person_live`.
fn person_live<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    o: &R::Key,
    at: Option<<R as crate::key_end::KeyEndRow>::T>,
) -> bool {
    let mut cand = person_keys_ever(c, law, spec, o);
    cand.insert(o.clone());
    cand.retain(|k| !key_evicted(c, law, spec, k));
    cand.iter().any(|k| !crate::key_end::revoked_at(c, k, at))
}

/// The live binding rows of `node` at `at` as (owner, binding row, statement key): the node key live (none otherwise); the bindings
/// whose statement key has not revoked itself (D12: an act before its stated moment stands, at or after it void; the person's name
/// outlives the key). The one filter [`live_owner_rows`] and [`live_owners`] share.
fn live_binding_rows<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    seats: &Seats<'_, '_, R, S>,
    node: &R::Key,
    at: Option<<R as crate::key_end::KeyEndRow>::T>,
    ask: Ask<'_, R>,
) -> Vec<(R::Key, R::Id, R::Key)> {
    if crate::key_end::revoked_at(c, node, at) {
        return Vec::new();
    }
    // a binding its statement key's revocation has in its past, stated before the moment, stands, as one held first and so dated does;
    // any other falls (CC 2.4.1.1 "An end is a cut"): the one act rule, [`own_revocation_voids`]. The class asked is selected after it
    seats.owner_rows_by(node, ask, &|x| {
        !crate::key_end::revoked_at(c, &x.2, at) || !c.g.idx(&x.1).is_some_and(|oi| own_revocation_voids(c, oi, &x.2))
    })
}

/// The live owner of `node` at `at` and the binding rows that seat it: the one reading [`binding_of`] and [`nodes_of`]
/// share. The node key live; the bindings whose statement key has not revoked itself (D12: an act before its stated moment
/// stands, at or after it void; the person's name outlives the key); one distinct owner; and that owner with a live key left
/// ([`person_live`]). `seat.live_owner`.
fn live_owner_rows<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    seats: &Seats<'_, '_, R, S>,
    node: &R::Key,
    at: Option<<R as crate::key_end::KeyEndRow>::T>,
    ask: Ask<'_, R>,
) -> Option<(R::Key, Vec<R::Id>)> {
    let rows = live_binding_rows(c, seats, node, at, ask);
    let owner = crate::ops::one(rows.iter().map(|x| &x.0)).cloned()?;
    if !person_live(c, law, spec, &owner, at) {
        return None;
    }
    let ids = rows.into_iter().filter(|x| x.0 == owner).map(|x| x.1).collect();
    Some((owner, ids))
}

/// An infrastructure room's liveness (CC 3.2, "Live and stalled"), as [`infra_live`] reads it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Liveness {
    /// Its active founders number at least M + 1: its founders' count admits and removes.
    Live,
    /// Fewer: its founders admit and remove nothing, and only the recovery widening adds a founder.
    Stalled {
        /// The active founders: the `founder` seats held there, less those whose leaving is in the row's past.
        active: usize,
        /// The record's M.
        m: u64,
    },
}

/// Infrastructure room `obj`'s liveness at held row `at`: the `founder` seats at `at` as a head (read from the
/// concluded rows at or before it), less the keys whose leaving is among them, against the M of the record in force
/// there ([`protocol_record`]): the count the seat rule reads for "stalled" ([`stalled_recovery`]), at any row the
/// caller asks about. `None` where `at` is not held or not concluded, or `obj` is no infrastructure room there with
/// a quorum word.
pub fn infra_live<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    at: &R::Id,
) -> Option<Liveness> {
    let g = &c.g;
    let i = g.idx(at)?;
    if !c.concluded(i) {
        return None;
    }
    let all = c.all();
    let mut anc: Vec<usize> = g.ancestors(i).iter().filter(|&q| all[q]).collect();
    anc.push(i);
    anc.sort_unstable();
    let p = Past::new(g, i, &anc);
    let get = |x: &R::Id| p.get(x);
    if kind_of(law, &get, obj) != Some(CommunityKind::Infrastructure) {
        return None;
    }
    let rec = protocol_record(&p, law, spec, obj)?;
    let Some(RoomProtocol::Quorum(m, _)) = RoomProtocol::parse_in(rec.consensus_protocol()?.as_ref(), true) else {
        return None;
    };
    let mut active = persons_at_with(&p, law, spec, obj, core::slice::from_ref(at), "founder", None);
    for k in left_in_past_by(&p, law, spec, obj, "founder") {
        active.remove(&k);
    }
    let active = active.len();
    Some(if active as u64 > m { Liveness::Live } else { Liveness::Stalled { active, m } })
}

/// Conclude every kept row by [`seat_rule`] (`other` for a row the seat does not read; `root` as in
/// [`layers::conclude`](crate::layers::conclude)): the same conclusions, with the members at a head read once
/// per (heads, object, scope) over the whole pass.
///
/// Within one pass that is sound: a row concludes on its ancestors alone, so the concluded rows in a head's
/// past are fixed before any row naming the head is read, and `law` and `spec` are fixed. The cache lives and
/// dies with the call; it is not kept across calls, nor shared between readers (it reads none).
pub fn conclude<'a, R: SeatRow, S: CutSpec<R>>(
    kept_rows: impl IntoIterator<Item = &'a R>,
    law: &SeatLaw,
    spec: &S,
    other: &dyn Fn(&Past<'_, '_, R>) -> bool,
    root: Option<&dyn Fn(&R) -> bool>,
) -> Concluded<'a, R> {
    let cache = MembersAt::<R>::default();
    // one memo of the device lists read, for the whole pass: the rows' pasts overlap
    let own = RosterMemo::default();
    let spec = &crate::cut::WithRosters::new(spec, &own);
    crate::layers::conclude(kept_rows, |p| seat_rule_with(p, law, spec, other, Some(&cache), None), root)
}

/// The members at a head, kept per (sorted heads, object, scope) for one [`conclude`].
///
/// No memo here is keyed by the graph's extra ancestry ([`Graph::order`], [`CutSpec::order`]): a cache is made for one reading, over one
/// spec and one graph, whose order is constant, and every rebuild of that reading hands the same order on ([`concluded_in`], [`Graph::sub`]).
pub(crate) struct MembersAt<R: SeatRow> {
    memo: RefCell<MembersMemo<R>>,
    // per (head, object, key, scope): the seats that give the key the removing standing at the head, and the duty holders
    // (a family's members) there
    standing: RefCell<StandingMemo<R>>,
    // the changes void for the counting rows being read (innermost last; [`void_changes`]), and for the reader the
    // rows are concluded for ([`for_reader`])
    void: RefCell<Vec<BTreeSet<<R as Row>::Id>>>,
    rvoid: RefCell<BTreeSet<<R as Row>::Id>>,
    // the concurrent founders' amendments the reader holds ([`held_pairs`]): each line's later founders' count reads
    // the founders common to the two (C2)
    rpairs: RefCell<Vec<HeldPair<R>>>,
    // the seat ends behind the reader's line ([`reader_ends`]): no vacancy end for it (H4, the election)
    pub(crate) rends: RefCell<BTreeSet<<R as Row>::Id>>,
    // the lock's verdict on a room in one past, for the whole pass (`vote::lock_stops`): keyed by the rows of the past and the room, never
    // by a digest. A MembersAt serves ONE reading with ONE spec, so the host's facts are the same for every entry
    pub(crate) locks: RefCell<BTreeMap<(Vec<<R as Row>::Id>, ObjOf<R>), bool>>,
    // a roster merge's count on one named tip: the tip it is counted at (its heads read as that tip alone, and it
    // seats no key of its own there: counted as an admission at the tip is)
    merge_tip: RefCell<Option<<R as Row>::Id>>,
    // a re-count on growth ([`recount_on_growth`]): the heads the count is read at, the newest counted changes over
    // the grown rows, in place of the row's own
    recount_heads: RefCell<Option<Vec<<R as Row>::Id>>>,
    // the rows the roster does not take for the reading in hand (the roster's own S'' void, for every reader, and the
    // reader's line): with `rvoid` and `rends`, what the election's close leaves out ([`election`]'s `taken`)
    untaken: RefCell<BTreeSet<<R as Row>::Id>>,
    // the one authority gate's answer per row ([`authority_gate`]): a row's gate reads only its own past (a Seats
    // built over it), so it is kept per row and per reading state (the void, the reader's ends and untaken
    // rows, the merge tip, the re-count's heads, the held pairs). Without it a Seats build re-concludes every row of its set, each
    // gated by a Seats build over its own past: exponential in the depth of a chain of gated offers
    gates: RefCell<BTreeMap<GateKey<R>, bool>>,
    // a re-count's lone gate ([`recount_on_growth`]) per (conferral, the grown rows it is read over): the reading is
    // of a graph of exactly those rows under a fresh reading state, so the two name it. Shared (`Rc`) by every
    // build below the one that made it, the re-counts' own fresh states included
    regates: Rc<RefCell<BTreeMap<ReGateKey<R>, bool>>>,
    // the persons over a past's rows ([`Persons::over_in`]): per (the rows' ids, whether the count reads keys)
    persons: RefCell<BTreeMap<(Vec<<R as Row>::Id>, bool), Rc<PersonsCore<R>>>>,
    // [`lone_act`] per row, its past and the reading state (as `gates`)
    lone_acts: RefCell<BTreeMap<GateKey<R>, bool>>,
    // [`quorum_standing`] per self-roster change, the rows it is read over (its past and its answers) and the reading
    // state (as `gates`): the model's `_STAND_MEMO`
    stands: RefCell<BTreeMap<GateKey<R>, Quorum>>,
    // what was judged of a family's lone landings ([`LoneMemo`]): shared by every build below the one that made it
    lone: LoneMemo<<R as Row>::Id>,
}

/// What [`Persons`] reads of its rows: for each key the persons it is a live key of (the signer of each founding record),
/// the revoked keys, the machines' keys and the founders.
struct PersonsCore<R: Row> {
    rosters: BTreeMap<R::Key, Vec<R::Key>>,
    revoked: BTreeSet<R::Key>,
    // the keys whose every place on a list is a machine's (`KEY_KIND.md` 5c, 5d; [`rosters_read`]): each its own key in a count, whatever list names it
    machines: BTreeSet<R::Key>,
    // the genesis keys: the signers of the self rosters' founding records
    founders: BTreeSet<R::Key>,
    // the keys a person's list names that say of themselves that they are a machine's, by a row signed while no list had them ([`PersonsCore::listed`])
    words: BTreeSet<R::Key>,
}

/// Whose key `k` is by what some rows say ([`PersonsCore::listed`]): the OTHER persons whose lists have it, and whether it has an IDENTITY OF ITS OWN: a first record that it signed
/// as itself, the founding record of a list of its own or its own word that it is a machine's ([`word_of`]). None that it signs while a person's list has it, as that record's own past
/// shows, begins one: "One that the key authors as itself is the genesis record of nothing" (CC 2.4.1.1). The reference is `seat.own_identity` with `seat.persons_named`.
pub(crate) struct Listed<K> {
    others: BTreeSet<K>,
    own: bool,
}

impl<K> Listed<K> {
    /// For a row that does not name its signing key, of which neither is asked.
    pub(crate) fn unasked() -> Self {
        Listed { others: BTreeSet::new(), own: false }
    }
}

impl<R: Row> PersonsCore<R> {
    /// The persons key `k` is a live key of, one each.
    fn named(&self, k: &R::Key) -> Vec<R::Key> {
        self.rosters.get(k).into_iter().flatten().cloned().collect::<BTreeSet<_>>().into_iter().collect()
    }
    /// [`Persons::voice`] over this core alone.
    fn voice(&self, k: &R::Key) -> Option<R::Key> {
        self.voice_by(k, None)
    }
    /// Whose key `k` is over this core.
    fn listed(&self, k: &R::Key) -> Listed<R::Key> {
        let own = self.founders.contains(k) || self.words.contains(k);
        Listed { others: self.named(k).into_iter().filter(|p| p != k).collect(), own }
    }
    /// [`PersonsCore::voice`] on a row that names the author `named`, a vote or an act ([`lists_at_row`]): who the signing key `k` signs it as, where the row names them.
    /// `past`: whose key `k` is in the row's own past ([`listed_by`]), asked only where the row names `k` itself.
    fn voice_naming(&self, past: &Listed<R::Key>, k: &R::Key, named: &R::Key) -> Option<R::Key> {
        let (lists, named) = lists_at_row(past, &self.listed(k), k, named);
        self.voice_by(k, lists.as_ref()).filter(|v| *v == named)
    }
    /// [`PersonsCore::voice`] by the lists of the persons `lists` alone (`None`: every list), a founding record of `k`'s own being the list of its own name.
    fn voice_by(&self, k: &R::Key, lists: Option<&BTreeSet<R::Key>>) -> Option<R::Key> {
        if self.revoked.contains(k) {
            return None;
        }
        // a machine's key is out before the map: never the voice of the person whose list names it, an agent's or a node's alike; it stays
        // its own key, which no count's base holds (CC 4.5.4: "in no count and in no base of any count"; CC 3.2: "Infrastructure does not vote")
        if self.machines.contains(k) {
            return Some(k.clone());
        }
        let names: Vec<R::Key> = self.named(k).into_iter().filter(|p| lists.is_none_or(|l| l.contains(p))).collect();
        match names.as_slice() {
            // a genesis key its own roster evicted is no voice of its person (G33: an eviction ends a key AS THE
            // PERSON'S); its own rows read as a bare key's, and the identity the room seats is no voice of it
            [] if self.founders.contains(k) => None,
            [] => Some(k.clone()),
            // the name outlives a revoked genesis key as it outlives an evicted one (CC 3.3.6.4: "Nothing is reserved to
            // the genesis key"): the revocation ends that key only
            [g] => Some(g.clone()),
            _ => None,
        }
    }
    /// [`Persons::member`] over this core alone.
    fn member(&self, k: &R::Key) -> R::Key {
        if self.revoked.contains(k) || self.machines.contains(k) {
            return k.clone();
        }
        match self.named(k).as_slice() {
            [g] => g.clone(),
            _ => k.clone(),
        }
    }
}

/// The key of a kept re-count gate answer: the conferral and the sorted ids of the grown rows ([`MembersAt::regates`]).
type ReGateKey<R> = (<R as Row>::Id, Vec<<R as Row>::Id>);

/// The key of a kept gate answer: the row, the duty flag, its concluded past as read, and the reading state
/// ([`MembersAt::gates`]).
type GateKey<R> = (
    <R as Row>::Id,
    bool,
    Vec<<R as Row>::Id>,
    Vec<<R as Row>::Id>,
    Vec<<R as Row>::Id>,
    Vec<<R as Row>::Id>,
    Option<<R as Row>::Id>,
    Option<Vec<<R as Row>::Id>>,
    Vec<(<R as Row>::Id, <R as Row>::Id)>,
);

/// Two concurrent founders' amendments a reader holds: their ids, the keys the two seat, and the room.
type HeldPair<R> = (<R as Row>::Id, <R as Row>::Id, BTreeSet<<R as Row>::Key>, ObjOf<R>);

impl<R: SeatRow> MembersAt<R> {
    /// The rows the reader's roster does not TAKE: the roster's own S'' void, the reader's line void and the seat ends behind its
    /// line, and what the reading left untaken (`seat.py` `taken`).
    pub(crate) fn not_taken(&self) -> BTreeSet<R::Id> {
        let mut v = self.untaken.borrow().clone();
        v.extend(self.rvoid.borrow().iter().cloned());
        v.extend(self.rends.borrow().iter().cloned());
        v
    }

    /// The changes void for the row being read: its own (S'') and its reader's.
    fn current_void(&self) -> BTreeSet<R::Id> {
        let mut v = self.void.borrow().last().cloned().unwrap_or_default();
        v.extend(self.rvoid.borrow().iter().cloned());
        v
    }
}

/// What [`removal_in_force`] reads of the seats at one head: the remover's standing seats, the duty holders,
/// and the agents.
type StandingAt<R> = (BTreeSet<SeatOf<R>>, BTreeSet<<R as Row>::Key>, BTreeSet<<R as Row>::Key>);
type StandingMemo<R> =
    BTreeMap<(<R as Row>::Id, Vec<<R as Row>::Id>, ObjOf<R>, <R as Row>::Key, String), StandingAt<R>>;

impl<R: SeatRow> Default for MembersAt<R> {
    fn default() -> Self {
        MembersAt {
            memo: RefCell::default(),
            standing: RefCell::default(),
            void: RefCell::default(),
            rvoid: RefCell::default(),
            rpairs: RefCell::default(),
            rends: RefCell::default(),
            locks: RefCell::default(),
            merge_tip: RefCell::default(),
            recount_heads: RefCell::default(),
            untaken: RefCell::default(),
            gates: RefCell::default(),
            regates: Rc::default(),
            persons: RefCell::default(),
            lone_acts: RefCell::default(),
            stands: RefCell::default(),
            lone: LoneMemo::default(),
        }
    }
}

impl<R: SeatRow> MembersAt<R> {
    /// A fresh reading state that keeps what is already judged of a family's lone landings.
    pub(crate) fn with_lone(lone: &LoneMemo<R::Id>) -> Self {
        MembersAt { lone: lone.clone(), ..Self::default() }
    }

    /// This state as a key a memo wider than the state may use. `None` where the reader holds concurrent founders' amendments: nothing
    /// is shared there.
    fn state_key(&self) -> Option<StateKey<R::Id>> {
        let ids = |s: &BTreeSet<R::Id>| s.iter().cloned().collect::<Vec<_>>();
        self.rpairs.borrow().is_empty().then(|| {
            (
                self.void.borrow().last().map(ids).unwrap_or_default(),
                ids(&self.rvoid.borrow()),
                ids(&self.rends.borrow()),
                ids(&self.untaken.borrow()),
                self.merge_tip.borrow().clone(),
                self.recount_heads.borrow().clone(),
            )
        })
    }

    /// The key a gate answer is kept under: `id`, `duty`, and every reading state a Seats build reads.
    fn gate_key(&self, id: &R::Id, duty: bool, past: Vec<R::Id>) -> GateKey<R> {
        (
            id.clone(),
            duty,
            past,
            self.current_void().into_iter().collect(),
            self.rends.borrow().iter().cloned().collect(),
            self.untaken.borrow().iter().cloned().collect(),
            self.merge_tip.borrow().clone(),
            self.recount_heads.borrow().clone(),
            self.rpairs.borrow().iter().map(|h| (h.0.clone(), h.1.clone())).collect(),
        )
    }
}

/// [`members_at`], through the pass's cache when there is one. A head that is not among the row's concluded
/// ancestors makes the set empty for that row alone, so such a call is answered and not kept.
fn members_at_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    members_at_memo(p, law, spec, obj, heads, scope, AtHeads::Holders, cache)
}

/// The holders of `scope` over `obj` at the heads whose seat is a MACHINE's place (an agent's alone where `agent`): the row that gave
/// the seat is the key's own word or has it in its past (`KEY_KIND.md` 5a to 5c; [`Seats::placed`]). Nothing is, where no row of the
/// past is a key's word: then no seat is built for it. The reference is `seat.placed_at`.
#[allow(clippy::too_many_arguments)]
fn placed_at_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    agent: bool,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    if !p.rows().any(|q| word_of(law, q).is_some()) {
        return BTreeSet::new();
    }
    members_at_memo(p, law, spec, obj, heads, scope, AtHeads::Placed(agent), cache)
}

/// [`placed_at_with`] with no reading state: for a lane that asks one seat ([`crate::agent_consent`]).
pub(crate) fn placed_at<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    agent: bool,
) -> BTreeSet<R::Key> {
    placed_at_with(p, law, spec, obj, heads, scope, agent, None)
}

/// [`members_at_how`], kept per reading in `cache` where one is given.
#[allow(clippy::too_many_arguments)]
fn members_at_memo<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    how: AtHeads,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    let Some(cache) = cache else { return members_at_how(p, law, spec, obj, heads, scope, how, None) };
    // a head void for the row or its reader is no head (members_at_c leaves it out): only the others must be among
    // the row's concluded ancestors
    let cv = cache.current_void();
    if !heads
        .iter()
        .filter(|h| !cv.contains(*h))
        .all(|h| p.graph().idx(h).is_some_and(|hi| p.ancestors().binary_search(&hi).is_ok()))
    {
        return BTreeSet::new();
    }
    let mut hs = heads.to_vec();
    hs.sort();
    hs.dedup();
    // the heads' seats are read with the acceptances and withdrawals of the row's own past (members_at_c), and with who signed them as that past reads it:
    // those rows are part of the key
    let g = p.graph();
    let mut own: Vec<R::Id> =
        p.ancestors().iter().map(|&q| g.row(q)).filter(|q| beside_heads(*q, obj)).map(|q| q.id().clone()).collect();
    own.sort();
    let void: Vec<R::Id> = cache.current_void().into_iter().collect();
    let key = (hs, own, void, obj.clone(), how.tag(scope));
    if let Some(m) = cache.memo.borrow().get(&key) {
        return m.clone();
    }
    // what a count asks at these heads next is read from the same build: in a room that may hold a machine, who of its roster is one ([`agents_at_with`])
    let mut asked = alloc::vec![(scope, how)];
    let rows: Vec<&R> = p.rows().collect();
    if may_be_uncounted(law, &rows) && !is_self_kind(kind_of(law, &|i: &R::Id| p.get(i), obj)) {
        asked.extend([scope, "member", AGENT].map(|sc| (sc, AtHeads::Holders)));
        asked.extend([true, false].map(|machine| ("member", AtHeads::Roster(machine))));
        if rows.iter().any(|q| q.scope().is_some_and(|sc| sc.as_ref() == NODE)) {
            asked.push((NODE, AtHeads::Holders));
        }
        if !matches!(scope, "member" | "founder" | AGENT | NODE) {
            asked.push((scope, AtHeads::Placed(true)));
        }
    }
    let got = members_at_all(p, law, spec, obj, heads, &asked, Some(cache));
    let mut memo = cache.memo.borrow_mut();
    let (hs, own, void, obj, tag) = key;
    for ((sc, h), m) in asked.iter().zip(got) {
        memo.entry((hs.clone(), own.clone(), void.clone(), obj.clone(), h.tag(sc))).or_insert(m);
    }
    memo.get(&(hs, own, void, obj, tag)).cloned().unwrap_or_default()
}

/// Row `q` is read beside the heads of a roster over `obj` (an acceptance, a withdrawal), or can say who signed such a row: a change of another list or room.
fn beside_heads<R: SeatRow>(q: &R, obj: &ObjOf<R>) -> bool {
    matches!(q.seat_kind(), SeatKind::Accept | SeatKind::Withdraw)
        || q.landing().is_some()
        || (matches!(q.seat_kind(), SeatKind::Offer | SeatKind::Unseat) && q.obj().as_ref() != Some(obj))
}

/// The members a group-conferred offer or unseat `p.row()` is counted over, exactly as [`seat_rule`] reads
/// them: the live seats of its counted scope (default `member`) over its object (or `over`), at every head it
/// names ([`members_at`]: read from the concluded rows in each head's past, intersected over the heads), less
/// the keys holding [`AGENT`] at those heads (every count of a room is by person), less
/// the keys whose own leaving is in the row's past ([`left_in_past`]; for a count over the duty holders, the
/// end of a holder's stay as a member too, [`stay_ended_in_past`]). With [`voices`], what
/// [`GroupCount`] needs. Empty for a row with no object.
pub fn count_members<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Key> {
    count_members_with(p, law, spec, None)
}

/// The keys over `obj` at the heads that are in no count of `scope`: an AI agent's seat ([`AGENT`]), a node's seat ([`NODE`], over an
/// infrastructure community), and a seat of `scope` or `member` that is an agent's PLACE (the row that gave it is the key's `agent` word
/// or has it in its past: `KEY_KIND.md` 5a, 5b). Over a list of keys (a person's own, a voice's): the keys whose place on the list is a
/// machine's, of either kind (5c). The reference is `seat.agents_at`.
fn agents_at_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    let mut out = BTreeSet::new();
    let rows: Vec<&R> = p.rows().collect();
    if !may_be_uncounted(law, &rows) {
        return out;
    }
    for sc in [AGENT, NODE] {
        if p.rows().any(|q| q.scope().is_some_and(|s| s.as_ref() == sc)) {
            out.extend(members_at_with(p, law, spec, obj, heads, sc, cache));
        }
    }
    if is_self_kind(kind_of(law, &|i: &R::Id| p.get(i), obj)) {
        // a list of keys: the scope its first record states
        let own = match obj {
            Obj::Row(g) => p.get(g).and_then(|g| g.scope()),
            Obj::Key(_) => None,
        };
        let list_scope = own.as_ref().map_or(scope, |w| w.as_ref());
        out.extend(placed_at_with(p, law, spec, obj, heads, list_scope, false, cache));
    } else {
        // the machines of the roster, less a key that also holds a seat in a person's place ([`Seats::roster_keys`]; `KEY_IN_ROOM.md` 4)
        let roster =
            |machine: bool| members_at_memo(p, law, spec, obj, heads, "member", AtHeads::Roster(machine), cache);
        out.extend(roster(true));
        for k in roster(false) {
            out.remove(&k);
        }
        if !matches!(scope, "member" | "founder" | AGENT | NODE) {
            out.extend(placed_at_with(p, law, spec, obj, heads, scope, true, cache));
        }
    }
    out
}

/// [`members_at`] of `scope` less the agents at the same heads ([`agents_at_with`]): the keys a count is taken of. Every count of a
/// room is by person (CC 4.5.13: an agent "has no vote"), so a key whose seat is an agent's is no voice and is not counted over; a
/// count of a list is by key, less the keys whose place on the list is a machine's. The reference is `seat.counted_keys`.
fn persons_at_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    scope: &str,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    let m = members_at_with(p, law, spec, obj, heads, scope, cache);
    if m.is_empty() || scope == AGENT {
        return m;
    }
    persons(m, &agents_at_with(p, law, spec, obj, heads, scope, cache))
}

/// The `founder` seats held at the row's heads, less those whose leaving is in its past: what "stalled" reads,
/// whatever scope the row itself is counted in (the model's `members_at(.., "founder") - count_left(.., "founder")`).
fn founders_at<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Key> {
    let r = p.row();
    let Some(obj) = r.obj() else { return BTreeSet::new() };
    let scope = "founder";
    let mut mem = persons_at_with(p, law, spec, &obj, r.head(), scope, None);
    for k in left_in_past_by(p, law, spec, &obj, scope) {
        mem.remove(&k);
    }
    mem
}

fn count_members_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    count_members_in(p, law, spec, cache, None)
}

/// [`count_members_with`] over `body` where given (a part of a union row, [`union_row`]), else over the row's own
/// `counted`.
fn count_members_in<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
    body: Option<&str>,
) -> BTreeSet<R::Key> {
    let r = p.row();
    let Some(obj) = r.obj() else { return BTreeSet::new() };
    let over = obj; // H2: a counted row is counted over its own object
    let counted = body.unwrap_or_else(|| r.counted().map(|c| c.as_ref()).unwrap_or("member"));
    let tip: Option<R::Id> = cache.and_then(|c| c.merge_tip.borrow().clone());
    let recount: Option<Vec<R::Id>> = cache.and_then(|c| c.recount_heads.borrow().clone());
    let heads: &[R::Id] = match (&tip, &recount) {
        (Some(t), _) => core::slice::from_ref(t),
        (None, Some(h)) => h.as_slice(),
        (None, None) => r.head(),
    };
    let mut mem = persons_at_with(p, law, spec, &over, heads, counted, cache);
    if !mem.is_empty() {
        for k in count_left_by(p, law, spec, &over, counted) {
            mem.remove(&k);
        }
    }
    mem
}

/// [`count_left`] for persons ([`left_in_past_by`], [`stay_ended_in_past_by`]): the one reading, for every count and
/// for a merge tip's departed founders.
pub fn count_left_by<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    scope: &str,
) -> BTreeSet<R::Key> {
    let mut out = left_in_past_by(p, law, spec, obj, scope);
    let duties: Vec<&str> = match obj {
        Obj::Row(i) => p.get(i).map_or(Vec::new(), record_duties),
        Obj::Key(_) => Vec::new(),
    };
    let role = match obj {
        Obj::Row(i) => p.get(i).is_some_and(|g| {
            (scope == "founder" && g.group_kind().is_some_and(|k| k.as_ref() == "family"))
                || (scope == OFFICER && g.declared_cohort().is_some_and(|c| c.as_ref() == "affiliations"))
        }),
        Obj::Key(_) => false,
    };
    if law.is_duty(scope, &duties) || role {
        out.extend(stay_ended_in_past_by(p, law, spec, obj));
    }
    out.extend(list_revoked(p, law, spec, obj));
    out
}

/// The keys a count over a person's device list, or a voice's list of room keys, leaves out because they revoked themselves in
/// the past `p` of the change counted (CC 3.3.6.4: "Both thresholds are counted over it, less each key whose own revocation is in
/// the past of the change"): in neither the base nor the voices. A revocation the change does not have in its past is not read, so
/// every reader counts alike. The seat lane's revocation is read from the rows, the key lane's through the cut's key view. Empty
/// over any other object: a room's count is of persons and reads a key's end by its person. `seat.list_revoked`.
fn list_revoked<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> BTreeSet<R::Key> {
    let rows: Vec<&R> = p.rows().collect();
    list_revoked_in(&rows, &|i: &R::Id| p.get(i), law, spec, obj)
}

/// [`list_revoked`] over the rows `rows`, the past of the change (or of the one-day request) counted.
pub(crate) fn list_revoked_in<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    rows: &[&'r R],
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> BTreeSet<R::Key> {
    if !is_self_kind(kind_of(law, get, obj)) {
        return BTreeSet::new();
    }
    let ids: Vec<R::Id> = rows.iter().map(|q| q.id().clone()).collect();
    let kv = kv_of::<R, _>(spec);
    let ks: BTreeSet<&R::Key> =
        rows.iter().flat_map(|q| core::iter::once(q.signer()).chain(q.cosigners()).chain(q.to())).collect();
    ks.into_iter().filter(|k| revoked_itself(rows.iter().copied(), k) || kv.revoked(k, &ids)).cloned().collect()
}

/// The keys a count over `scope` at `obj` leaves out for a leaving in its row's past `p`: the leaving of that seat
/// ([`left_in_past`]), and for a count over the duty holders (or a family's founder role, which ends with any leaving
/// of the key), the end of the key's stay as a member ([`stay_ended_in_past`]). The one reading, for every count and
/// for a merge tip's departed founders.
#[deprecated(note = "reads a leaving by the signing key alone; use `count_left_by`, which reads it by person")]
#[allow(deprecated)]
pub fn count_left<R: SeatRow>(p: &Past<'_, '_, R>, law: &SeatLaw, obj: &ObjOf<R>, scope: &str) -> BTreeSet<R::Key> {
    let mut out = left_in_past(p, obj, scope);
    // a count over the duty holders: a holder whose own end of its stay as a member is in the row's past
    let duties: Vec<&str> = match obj {
        Obj::Row(i) => p.get(i).map_or(Vec::new(), record_duties),
        Obj::Key(_) => Vec::new(),
    };
    // and a family's founder role ends with any leaving of the key (its member seat, or the founding row) in the
    // row's past, whatever head that row names
    // (an affiliation's officer role stands on the member seat too: it ends with any leaving of it)
    let role = match obj {
        Obj::Row(i) => p.get(i).is_some_and(|g| {
            (scope == "founder" && g.group_kind().is_some_and(|k| k.as_ref() == "family"))
                || (scope == OFFICER && g.declared_cohort().is_some_and(|c| c.as_ref() == "affiliations"))
        }),
        Obj::Key(_) => false,
    };
    if law.is_duty(scope, &duties) || role {
        out.extend(stay_ended_in_past(p, law, obj));
    }
    out
}

/// Whether `key` is a founder of `obj` at row `at` (a row of `c`), for a family or an infrastructure community
/// (`false` for any other object): by the reading a count uses, over the row's own concluded past. The `founder`
/// seats over `obj` at the heads the row names, or, for a row naming none, at the newest counted changes over
/// `obj` in its past (the founding row where there is none); persons only. [`members_at`] reads every withdrawal
/// in the row's past with the heads, so a key whose own leaving is there is no founder, and a family's founder
/// role, which stands on the member seat, ends with any leaving of it. The founding row itself has no past: no
/// founder at it. A row `c` does not hold is read as none.
pub fn is_founder<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    key: &R::Key,
    obj: &ObjOf<R>,
    at: &R::Id,
) -> bool {
    let g = &c.g;
    let Some(i) = g.idx(at) else { return false };
    let anc: Vec<usize> = in_past_of(g, c.cs().iter().copied(), i);
    let p = Past::new(g, i, &anc);
    let kind = kind_of(law, &|x: &R::Id| p.get(x), obj);
    if !matches!(kind, Some(CommunityKind::Family) | Some(CommunityKind::Infrastructure)) {
        return false;
    }
    // read at the newest counted changes in the row's own past, never at the heads it states (a stale head is read
    // past, as newer_head_in_past refuses it for a count)
    let heads: Vec<R::Id> = {
        let room = room_in(&p, obj);
        let hm = head_map(law, p.rows());
        let chs: Vec<&R> =
            p.rows().filter(|q| change_h(law, *q, obj, room.as_deref(), &hm, &|i: &R::Id| p.get(i))).collect();
        let newest: Vec<R::Id> = chs
            .iter()
            .filter(|q| !chs.iter().any(|q2| q.id() != q2.id() && p.past(q.id(), q2.id())))
            .map(|q| q.id().clone())
            .collect();
        match (newest.is_empty(), obj) {
            (false, _) => newest,
            (true, Obj::Row(f)) => alloc::vec![f.clone()],
            (true, Obj::Key(_)) => return false,
        }
    };
    persons_at_with(&p, law, spec, obj, &heads, "founder", None).contains(key)
}

/// CC 4.5.4: a duty seat is placed only by the founding record, by "the duty holders of C, counted under line
/// (iv)", or by "the members' count under line (v)", which "is the election of rule 2". So a counted offer of a
/// duty scope over a community concludes only where it is the duty holders' count or an election's acceptance
/// ([`Policy::Ranked`]). The duty holders' count is over all the duty holders of the room it confers in:
/// [`SeatRow::counted`] the duty holders' scope itself (`duty`), under [`Policy::DutyConfer`], with
/// [`SeatRow::over`] absent or the room. A members' count under an admission-style policy, one duty's holders, a
/// policy such as `accord_halt`, or a count over another room confers no duty (CIRISConstitution#241). A seat
/// that makes its holder no duty holder (a node's detector seat) is not reached.
fn duty_gate<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    by: &BTreeMap<&R::Id, &R>,
    p: &Past<'_, '_, R>,
    r: &R,
) -> bool {
    let (Some(obj), Some(s)) = (r.obj(), r.scope()) else { return true };
    let declared = declared(by, &obj);
    if !community(by, &obj) || !law.is_duty(s.as_ref(), &declared) {
        return true;
    }
    // the gate reads the policy in force (the acts table's, where it binds: a fixed act's row may state none)
    let Ok(fs) = policy_in_force(law, spec, p, r) else { return false };
    let pol = fs.first().and_then(|f| f.pol);
    if pol == Some(Policy::Ranked) {
        return true;
    }
    // over all the duty holders (one duty's holders are not all of them), under the duty policy
    r.counted().is_some_and(|c| c.as_ref() == "duty") && pol == Some(Policy::DutyConfer)
}

/// A counted change of `obj`'s roster, `q` concluded: a roster-changing row that concludes under the policy the
/// room's record binds to its act, however many voices that policy needs (the ruling of 2026-11-26). The line's
/// counted act, not a self-admission under a policy it states itself (with the binding off, H3: no head a count
/// may name; with the acts table on, a self-admission concluded under the room's declared protocol is one); and,
/// where `room` (`obj` is a community), a duty holder's own conferral of a duty over it (an offer `Conf::Own` or
/// `Conf::Seat`, not the founding row, of a scope that is no roster seat: the lone holder's, on one voice).
fn change<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    q: &'r R,
    obj: &ObjOf<R>,
    room: Option<&[&str]>,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
) -> bool {
    change_h(law, q, obj, room, &BTreeMap::new(), get)
}

/// [`change`], every founding record of one key read as its genesis head (`hm`, [`head_map`]): a counted change over either record
/// of the key is a change of the one roster.
fn change_h<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    q: &'r R,
    obj: &ObjOf<R>,
    room: Option<&[&str]>,
    hm: &BTreeMap<R::Id, R::Id>,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
) -> bool {
    if LineSpec::<R>::counted_act(&SeatLine, q).is_some_and(|(o, _)| alias_obj(hm, o) == alias_obj(hm, obj.clone())) {
        return true;
    }
    room.is_some_and(|declared| own_conferral(law, q, obj, declared, get))
}

/// A self roster's landed lone-path window over `obj` is a counted change of it, as the counted eviction or addition
/// it is (a head a later count names, H1): a landing that says `landed` of a [`SeatRow::evicts`] or [`SeatRow::adds`]
/// opener over `obj`, held in `p`.
fn landed_change<R: SeatRow>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    q: &R,
    obj: &ObjOf<R>,
    stands: &dyn Fn(&R) -> bool,
    force: &dyn Fn(&R) -> bool,
) -> bool {
    q.landing().is_some_and(|(op, says)| {
        says.as_ref() == "landed"
            && p.get(op).is_some_and(|o| {
                // a family's lone admission is a counted change of it as well (CC 3.3.4): its landing is a roster head
                (o.seat_kind() == SeatKind::Proposal
                    && o.obj().as_ref() == Some(obj)
                    && kind_of(law, &|i: &R::Id| p.get(i), obj) == Some(CommunityKind::Family)
                    && force(q))
                    || (o.evicts().is_some() || o.adds().is_some())
                    && o.obj().as_ref() == Some(obj)
                    // a proposal that landed by its count is the head, not its landing
                    && !(self_roster_change(o) && stands(o))
                    && force(q)
            })
    })
}

/// Whether landing `l` of a one-day change of a self roster is still in force over `p`, a row's own past: the window's
/// outcome there, under the recount, is landed, and `l` states it ([`CutSpec::landing_stands`]). One that was undone (the
/// removed device objected, or gave another sign of life) is no change of the list: it neither bars its victim's own
/// landing nor moves the head a later change must name (the ruling of 2026-12-16). Judged from that past alone, so every
/// reader answers alike. The reference is `seat.landing_in_force`.
fn landing_in_force<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S, l: &R) -> bool {
    let c = concluded_in(p.order(), p.rows());
    c.g.idx(l.id()).is_none_or(|i| {
        // a family's lone landing is in force only where the window stands for it and no line of the page is against it
        let lone =
            l.landing().and_then(|(op, _)| c.g.idx(op)).is_some_and(|x| c.g.row(x).seat_kind() == SeatKind::Proposal);
        if lone {
            spec.family_lone_stands(&c, law, i, &LoneMemo::default(), &|_| true)
        } else {
            landing_stands_known(&c, law, spec, i, &|_| true)
        }
    })
}

/// A one-key conferral of a duty over a room: an offer of `Conf::Own` or `Conf::Seat` over `obj`, not its founding
/// row, of a duty scope (`declared`: the room's declared duties). An own offer of any other scope is no counted
/// change.
fn own_conferral<'r, R: SeatRow + 'r>(
    law: &SeatLaw,
    q: &'r R,
    obj: &ObjOf<R>,
    declared: &[&str],
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
) -> bool {
    // a deputy's edge changes nothing of the room: it seats nobody (CC 4.5.5; `seat.py` `own_conferral`)
    (q.under().is_none() || under_root_get(get, q))
        && q.seat_kind() == SeatKind::Offer
        && matches!(q.conf(), Some(Conf::Own) | Some(Conf::Seat))
        && q.obj().as_ref() == Some(obj)
        && !founding(q)
        && q.scope().is_some_and(|s| {
            !roster_word(s.as_ref())
                && s.as_ref() != NODE
                && !law.roster_seats.iter().any(|x| x == s.as_ref())
                && law.is_duty(s.as_ref(), declared)
        })
}

/// The declared duties of `obj` where it is a community among `p` (its founding row is there), else `None`.
fn room_in<'a, R: SeatRow>(p: &Past<'_, 'a, R>, obj: &ObjOf<R>) -> Option<Vec<&'a str>> {
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    community(&by, obj).then(|| declared(&by, obj))
}

/// Whether the newest heads named are not the newest counted changes over `obj` in `p`, a counted row's
/// concluded past (H1): a counted change over `obj` ([`change`]) in `p` that is neither one of them nor in the
/// past of one (the void changes apart: [`newer_head_in_past_v`]); or one of them that is
/// neither such a change nor `obj`'s founding row (H3, H8: no other row, a version row, a note or a row
/// naming itself, is a head of a count). A counted row over a roster concludes only at the newest counted
/// changes over it in its own past (CC 2.7.8). A cosignature needs no reading of its own: it is a voice only
/// where the row names it, so the row's past holds the cosignature's.
pub(crate) fn newer_head_in_past<R: SeatRow>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    keys: &BTreeSet<R::Key>,
) -> bool {
    newer_head_in_past_v(p, law, obj, heads, keys, &BTreeSet::new())
}

/// [`newer_head_in_past`] as the head rules read a self roster's changes: a change that has not landed over `p`
/// ([`change_landed`]) is no head, and after a lone path the landing is. An opening over a self roster asks this one.
pub(crate) fn newer_landed_head_in_past<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
) -> bool {
    let landed = |q: &R| !self_roster_change(q) || change_landed(p, law, spec, q, None);
    newer_head_in_past_g(p, law, obj, heads, &BTreeSet::new(), &landed, &|l| landing_in_force(p, law, spec, l), false)
}

/// [`newer_head_in_past`], the changes in `void` (void for the row being read: [`void_changes`], and its reader's)
/// apart: a void change is no head of the row and need not be named.
fn newer_head_in_past_v<R: SeatRow>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    _keys: &BTreeSet<R::Key>,
    void: &BTreeSet<R::Id>,
) -> bool {
    newer_head_in_past_g(p, law, obj, heads, void, &|_| true, &|_| true, false)
}

/// [`newer_head_in_past_v`], a counted change standing only where `stands` says it does: the head rules' one reading
/// of a self roster's change (a head only where it has landed over `p`, [`change_landed`]; the model's `change(q, obj,
/// by)` with `by`). Every other change stands as it concluded. A change that does not stand is no head of the row and
/// need not be named; a row naming it as a head names a row that is no change, and is refused.
#[allow(clippy::too_many_arguments)]
fn newer_head_in_past_g<R: SeatRow>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    void: &BTreeSet<R::Id>,
    stands: &dyn Fn(&R) -> bool,
    force: &dyn Fn(&R) -> bool,
    lone: bool,
) -> bool {
    // the named heads are an antichain: a named head in another named head's past is refused, not dropped
    if heads.iter().any(|a| heads.iter().any(|b| a != b && p.past(a, b))) {
        return true;
    }
    let heads: Vec<&R::Id> = heads.iter().filter(|h| !void.contains(*h)).collect();
    let room = room_in(p, obj);
    // the head rule is read over the row's own past as the rows name their objects: the model's `newer_head_in_past` aliases nothing
    // (the one-head rewrite is the roster reading's, `seat.one_head_state`; a conclusion reads the raw rows with `head_past`), so a row
    // naming heads over two records of one key, one of them a change over the other record, concludes nothing
    let hm: BTreeMap<R::Id, R::Id> = BTreeMap::new();
    if heads.iter().any(|&h| {
        alias_obj(&hm, obj.clone()) != alias_obj(&hm, Obj::Row(h.clone()))
            && !p.get(h).is_some_and(|q| {
                (change_h(law, q, obj, room.as_deref(), &hm, &|i: &R::Id| p.get(i)) && stands(q))
                    || landed_change(p, law, q, obj, stands, &|_| true)
            })
    }) {
        return true;
    }
    // a one-day landing bars no counted change at the older head, though it may be named as a head: otherwise what a lost
    // device did by itself in a day stands in the way of its own removal. It does bar a later one-day change (`lone`), which
    // is asked again at the newer head
    // over a device list only a change built on a head named bars: one beside it, at an older head, changes as much where the
    // row has seen it as where it has not (D7c)
    let list = !heads.is_empty() && is_self_kind(kind_of(law, &|i: &R::Id| p.get(i), obj));
    p.rows().any(|q| {
        ((change_h(law, q, obj, room.as_deref(), &hm, &|i: &R::Id| p.get(i)) && stands(q))
            || (lone && landed_change(p, law, q, obj, stands, force)))
            && !heads.iter().any(|&h| h == q.id() || p.past(q.id(), h))
            && (!list || heads.iter().any(|&h| p.past(h, q.id())))
            && !void.contains(q.id())
    })
}

/// A lone duty holder with an offer of a duty seat standing confers no other alone until that offer is accepted or
/// withdrawn: whether `p` (a conferral's past) holds an offer over the conferral's room of any duty scope, signed by
/// a holder in `mem` (the duty holders at its heads), to a key not among them that has not consented to it (neither
/// signed it nor accepted it in `p`), that no withdrawal in `p` ends. It
/// counts for the lone test only: the key offered holds nothing until it accepts.
fn lone_offer_stands<R: SeatRow>(law: &SeatLaw, p: &Past<'_, '_, R>, r: &R, mem: &BTreeSet<R::Key>) -> bool {
    let Some(obj) = r.obj() else { return false };
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    let declared = declared(&by, &obj);
    let gone: BTreeSet<&R::Id> =
        p.rows().filter(|w| w.seat_kind() == SeatKind::Withdraw).filter_map(|w| w.target()).collect();
    p.rows().any(|o| {
        o.seat_kind() == SeatKind::Offer
            && o.id() != r.id()
            && o.obj().as_ref() == Some(&obj)
            && !founding(o)
            && mem.contains(o.signer())
            && o.scope().is_some_and(|s| law.is_duty(s.as_ref(), &declared))
            && o.to().iter().any(|k| {
                !mem.contains(k)
                    && !signed_by(o, k)
                    // an offer the key once accepted is consumed, though it then withdrew the acceptance (left
                    // the seat): rule (2) makes the conferrer's withdrawal of it no end of the ended seat
                    && !p.rows().any(|a| a.seat_kind() == SeatKind::Accept && a.signer() == k && a.of() == Some(o.id()))
            })
            && !gone.contains(o.id())
    })
}

/// CC 4.5.13 (R4): the authors (keys) of the lone removals that bind admission `p.row()`; empty where none does. The row
/// is an admission of an agent's key (a counted offer of scope `agent`) that has in its past a lone removal of that key
/// over its room still in force (not out of force by the end rule or the author's withdrawal: [`Seats::dropped`]; not
/// lifted by a concluded re-seating citing it), and the removal's author, a person from any device, holds a member's seat
/// over the room at the heads the row names. Families and communities alike. A lift is no such admission (it cites the
/// removal). Each author ([`act_author`]) is then no voice and not counted over, and the count needs two
/// voices at least. Two members who each removed the key are both apart, whatever the order the rows arrived in: the
/// answer is a set, never the first removal found. Where the author holds no seat, nothing binds: an ordinary
/// admission. The ONE reading, for the seat rule's count ([`count_under`]) and the fold at tips. The Python twin is
/// `seat.removal_binding`.
fn removal_binding<'a, R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> Vec<&'a R> {
    let r = p.row();
    if r.seat_kind() != SeatKind::Offer
        || r.conf() != Some(Conf::Group)
        || r.scope().is_none_or(|s| s.as_ref() != AGENT)
    {
        return Vec::new();
    }
    let Some(obj) = r.obj() else { return Vec::new() };
    let get = |i: &R::Id| p.get(i);
    if obj == Obj::Row(r.id().clone()) || lifted(r, &get).is_some() {
        return Vec::new();
    }
    let rems: Vec<&'a R> = p
        .rows()
        .filter(|q| {
            q.seat_kind() == SeatKind::Unseat
                && q.conf() == Some(Conf::Group)
                && q.scope().is_some_and(|s| s.as_ref() == AGENT)
                && q.obj().as_ref() == Some(&obj)
                && q.to().iter().any(|k| r.to().contains(k))
        })
        .collect();
    if rems.is_empty() {
        return Vec::new();
    }
    // the removals in force over the row's past: not held out by the end rule or the author's withdrawal
    let sc = concluded_in(p.order(), p.rows());
    let q = Seats::build(&sc, law, spec, None, None, None);
    let local = MembersAt::<R>::default();
    let cache_in = cache.unwrap_or(&local);
    let mut out: Vec<&'a R> = Vec::new();
    for u in rems {
        if q.dropped().contains(u.id()) {
            continue;
        }
        // a concluded re-seating citing it lifted it
        if p.rows().any(|x| x.seat_kind() == SeatKind::Offer && lifted(x, &get).is_some_and(|l| l.id() == u.id())) {
            continue;
        }
        let Some(ui) = sc.g.idx(u.id()) else { continue };
        if !lone_act(&sc, ui, law, spec, cache_in) {
            continue;
        }
        // the author, as they were at the removal, holds a member's seat over the room at the heads the admission names
        if lone_holder(p, law, spec, u.signer(), u.id(), &obj, r.head(), "member", cache) {
            out.push(u);
        }
    }
    out
}

/// A counted row's count ([`Conf::Group`]), met over `p`: the lift, the ranked tally, the duty count, or the
/// policy's threshold over the persons at the heads the row names. [`seat_rule`]'s group arm, after a
/// moderator's lone removal is read.
fn count_met<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> bool {
    count_met_void(p, law, spec, cache, &BTreeSet::new())
}

/// Counted row `p.row()`'s count is still met over `p` with the voices `void` taken out: the one re-count for a voice
/// a concurrent end or removal discounts (`contested_out` here; [`crate::trust_rows`]' discounted voice of an ended
/// key). It reads the seat model's voices path ([`voices`], the persons counted, the agents apart).
pub fn still_met<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    void: &BTreeSet<R::Key>,
) -> bool {
    count_met_void(p, law, spec, None, void)
}

/// [`count_met`] with the voices `void` taken out (a concurrent counted removal's: [`contested_out`]).
fn count_met_void<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
    void: &BTreeSet<R::Key>,
) -> bool {
    // the count reads the policy in force (the acts table, the room's protocol), never the stated one; policies the
    // table joins by `&` are each met (a change of the record: the protocol in force and the standing default)
    let Ok(fs) = policy_in_force(law, spec, p, p.row()) else { return false };
    // a union row (CC 4.5.13: "either count") is met where any of its parts is; every other row's parts, all
    if fs.iter().any(|f| f.body.is_some()) {
        fs.iter().any(|f| count_under(p, law, spec, cache, f, void, HeldTo::Own))
    } else {
        !fs.is_empty() && fs.iter().all(|f| count_under(p, law, spec, cache, f, void, HeldTo::Own))
    }
}

/// Whom a count is held to ([`count_under`]).
#[derive(Clone, Copy)]
enum HeldTo<'a, K> {
    /// The row is judged at its own past: everybody at the heads it names.
    Own,
    /// A row that has concluded is asked again by a reader who seats fewer, the fold at several tips: the keys it seats, or everybody at the heads where it gives
    /// no set. What no voice decides was settled at the row's own past and is not asked a second time: an election's set, and in an infrastructure room the
    /// count of its active founders and two founders' amendments beside each other (CC 3.2 T6, CC 2.7.8).
    Again(Option<&'a BTreeSet<K>>),
}

/// [`count_met`]'s count under one policy in force `f`, held to `held`: the ONE count of a counted row, for the seat rule and for the fold. The reference is
/// `seat._count_under`.
fn count_under<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
    f: &InForce<'_, R>,
    void: &BTreeSet<R::Key>,
    held: HeldTo<'_, R::Key>,
) -> bool {
    let r = p.row();
    let again = matches!(held, HeldTo::Again(_));
    let of = |mut ks: BTreeSet<R::Key>| {
        if let HeldTo::Again(Some(seated)) = held {
            ks.retain(|k| seated.contains(k));
        }
        ks
    };
    let is_offer = r.seat_kind() == SeatKind::Offer;
    // a roster merge counted at one tip seats no key of its own there (merge_concludes)
    let merging = cache.is_some_and(|c| c.merge_tip.borrow().is_some());
    let to: &[R::Key] = if merging { &[] } else { r.to() };
    let Some(obj) = r.obj() else { return false };
    let pol = f.pol;
    // the lift is told by its act where the binding is on and the object has a kind, by its policy otherwise
    if is_lift(law, &|i| p.get(i), r, pol) {
        // the overturn's count over the objections the row names, at the head the removal names
        // a lift restores and does not admit: the removal it cites is a lone removal, so the key held its
        // agent's seat at that head (lone_removal)
        let Some((removal, os)) = lift_objections(p, law, spec, cache) else { return false };
        // the members are persons: the key removed is an agent's, no voice and not counted over; the base is the
        // persons at both heads ([`lift_base`])
        let mem = of(lift_base(p, law, spec, &obj, cache));
        // the author is not among the members the majority is taken of, and its own keys are the author: the
        // objections and the members by person, the author apart by person
        let rows: Vec<&R> = p.rows().collect();
        let pp = Persons::over_in(&rows, law, spec, Some(&obj), kv_of::<R, _>(spec), cache);
        let (mem, v) = lift_votes(p, law, spec, &pp, &mem, &os, &act_author(p, law, spec, &pp, removal));
        return count_of(pol, is_offer, to, &mem, &v, None, |_| 0);
    }
    if pol == Some(Policy::Ranked) {
        // the election's seating (C1 to C5): its electorate read at its election's vacancy, not at a head
        if !is_offer || again {
            return again;
        }
        // the election's own rule, over the acceptance's concluded causal past alone (`vote`): the adopter answers it
        let sub = concluded_in(p.order(), p.rows().chain(core::iter::once(r)));
        let Some(ri) = sub.g.idx(r.id()) else { return false };
        let past: Vec<usize> = sub.cs().iter().copied().filter(|&q| sub.g.in_past(q, ri)).collect();
        // whether an acceptance concludes is read in its own causal past alone, alike on every node (CC 4.5.13, "One result on every node"):
        // a reader's line, void and seat ends decide nothing here, so nothing is left untaken
        return spec.election_counts(&sub, law, ri, &past, &BTreeSet::new());
    }
    let mut mem = of(count_members_in(p, law, spec, cache, f.body));
    if let Some((m, n)) = f.infra.filter(|_| !again) {
        // CC 2.7.8's wait for founders' amendments: two concurrent ones are concurrent versions of the record. Until a
        // version names both (and restates the word for the founders it leaves), no founders' count concludes over a
        // past holding both; that version is itself a founders' amendment, counted at the present M over the
        // founders common to the two (the founders at its heads) and signed by every key the two seated
        let amends: Vec<&R> = p
            .rows()
            .filter(|q| {
                q.seat_kind() == SeatKind::Offer
                    && q.conf() == Some(Conf::Group)
                    && q.obj().as_ref() == Some(&obj)
                    && q.scope().is_some_and(|s| s.as_ref() == "record")
            })
            .collect();
        let seating: Vec<&R> = amends
            .iter()
            .copied()
            .filter(|q| role_of(*q).is_some_and(|x| x.as_ref() == "founder") && !q.to().is_empty())
            .collect();
        let mut pair_keys: BTreeSet<R::Key> = BTreeSet::new();
        for (i, a) in seating.iter().enumerate() {
            for b in &seating[i + 1..] {
                let (ai, bi) = (a.id(), b.id());
                if p.past(ai, bi) || p.past(bi, ai) || amends.iter().any(|q| p.past(ai, q.id()) && p.past(bi, q.id())) {
                    continue;
                }
                pair_keys.extend(a.to().iter().cloned());
                pair_keys.extend(b.to().iter().cloned());
            }
        }
        if !pair_keys.is_empty() {
            if r.scope().is_none_or(|s| s.as_ref() != "record") {
                return false;
            }
            let v = voices_with(r, p, spec);
            if !pair_keys.iter().all(|k| v.contains(k)) {
                return false;
            }
            let common: BTreeSet<R::Key> = mem.iter().filter(|k| !pair_keys.contains(*k)).cloned().collect();
            let union: BTreeSet<R::Key> = common.iter().chain(pair_keys.iter()).cloned().collect();
            let new_r: Vec<&R::Key> =
                if is_offer { to.iter().filter(|k| !union.contains(*k)).collect() } else { Vec::new() };
            let Some(RoomProtocol::Quorum(m2, n2)) =
                r.consensus_protocol().and_then(|w| RoomProtocol::parse_in(w.as_ref(), true))
            else {
                return false;
            };
            if usize::try_from(n2) != Ok(union.len() + new_r.len()) || !usize::try_from(m2).is_ok_and(|m2| m2 >= m) {
                return false;
            }
            if !new_r.iter().all(|k| v.contains(*k)) {
                return false;
            }
            // one voice per person, as every count ([`Persons::count`])
            let rows: Vec<&R> = p.rows().collect();
            let pp = Persons::of_row(&rows, law, spec, &obj, Some(r), cache);
            let vot: BTreeSet<R::Key> = common.iter().filter(|k| !void.contains(*k)).cloned().collect();
            return pp.count(&common, &v, Some(&vot), &[]).1.len() >= m;
        }
        // C2 (the ruling on reader_state): for a reader holding two concurrent founders' amendments, a founders' count
        // whose own past holds only one of them reads the founders common to the two
        if let Some(cache) = cache {
            let held: BTreeSet<R::Key> = cache
                .rpairs
                .borrow()
                .iter()
                .filter(|(a, b, _, o)| *o == obj && p.get(a).is_some() != p.get(b).is_some())
                .flat_map(|(_, _, ks, _)| ks.iter().cloned())
                .collect();
            if !held.is_empty() {
                mem.retain(|k| !held.contains(k));
            }
        }
        // stalled (fewer than M + 1 active founders): the founders' count admits and removes nothing
        if r.scope().is_none_or(|s| s.as_ref() != "record") && mem.len() < m + 1 {
            return false;
        }
        // N in the word is documentary once a removal leaves it stale; M binds
        if r.scope().is_some_and(|s| s.as_ref() == "record") {
            // a founders' amendment: it seats its new keys, signed by each, and is a widening by the founders'
            // count, so a stalled room makes none
            let new: Vec<&R::Key> =
                if is_offer { to.iter().filter(|k| !mem.contains(*k)).collect() } else { Vec::new() };
            let v = voices_with(r, p, spec);
            if !new.iter().all(|k| v.contains(*k)) {
                return false;
            }
            if !new.is_empty() && mem.len() < m + 1 {
                return false;
            }
            // the word (the Constitution's narrowing): a version leaving the founders at or below the word's N keeps
            // it (counted at the present M); one leaving more names a new word, N the founders it leaves and M its
            // strict majority. No version names a word whose M is below the present M or is not its N's strict
            // majority; a new word other than the one in force states the founders the version leaves
            let n_after = mem.len() + new.len();
            let stated = match r.consensus_protocol() {
                None => None,
                Some(w) => match RoomProtocol::parse_in(w.as_ref(), true) {
                    Some(RoomProtocol::Quorum(m2, n2)) => Some((m2, n2)),
                    _ => return false,
                },
            };
            let unchanged = stated.is_none_or(|(m2, n2)| usize::try_from(m2) == Ok(m) && usize::try_from(n2) == Ok(n));
            if unchanged && n_after > n {
                return false;
            }
            if let Some((m2, n2)) = stated.filter(|_| !unchanged) {
                if !usize::try_from(m2).is_ok_and(|m2| m2 >= m) {
                    return false;
                }
                if usize::try_from(n2) != Ok(n_after) {
                    return false;
                }
            }
        }
    }
    // a family under founder_only: a removal takes an active founder other than the one it names
    // voices voided by a concurrent counted removal ([`contested_out`]) are none; under the room's protocol the key a
    // removal removes is neither counted over nor a voice
    // an eviction from a self roster: the key evicted is no voice of it (a roster whose only live key is the one
    // evicted cannot evict it: the one-key residual)
    let evicts = r.seat_kind() == SeatKind::Unseat && r.policy().is_some_and(|w| w.as_ref() == "self_roster_evict");
    let drop_to = f.exclude_target || f.base_excludes_target || evicts;
    let mem: BTreeSet<R::Key> =
        if f.base_excludes_target { mem.into_iter().filter(|k| !to.contains(k)).collect() } else { mem };
    // a count over persons, one voice and one member per person (ruled on CIRISConstitution#224): the voices are
    // mapped to persons first and then held to the voting base (the members less the voided and the excluded
    // target), so a device of the target or of a voided member is no voice; the base is counted by person
    let rows: Vec<&R> = p.rows().collect();
    let pp = Persons::of_row(&rows, law, spec, &obj, Some(r), cache);
    // `target_voice: assent`: the evicted key that signs the proposal or assents by an answer row is one approving voice
    // (a key that says two things says nothing), and its raised counts for nothing (`quorum_read`)
    let t_ass: BTreeSet<R::Key> = if evicts && spec.target_assents(r.policy().map_or("", |w| w.as_ref())) {
        let said = voices_with(r, p, spec);
        let raised = answer_keys(r, p, &|_| true).1;
        to.iter().filter(|k| said.contains(*k) && !raised.contains(*k)).cloned().collect()
    } else {
        BTreeSet::new()
    };
    let vot: BTreeSet<R::Key> = mem
        .iter()
        .filter(|k| !(void.contains(*k) || drop_to && to.contains(*k) && !t_ass.contains(*k)))
        .cloned()
        .collect();
    let key_mem = mem;
    // a lone removal in force binds an admission of its key (CC 4.5.13, R4): each author is no voice and not in the
    // base, by person, and the count needs two voices at least
    let bound = removal_binding(p, law, spec, cache);
    let authors: Vec<R::Key> = bound.iter().flat_map(|x| act_author(p, law, spec, &pp, x)).collect();
    let (mem, v) = pp.count_less(&key_mem, &voices_with(r, p, spec), Some(&vot), &authors);
    if !bound.is_empty() && v.len() < 2 {
        return false;
    }
    // CC 4.5.4: "The holder concerned is its person: no key of that person is a voice of the withdrawal, and that
    // person is not in its base": the duty holders' withdrawal reads the keys it removes as their persons
    let apart_to: Vec<R::Key>;
    let to: &[R::Key] = if pol == Some(Policy::DutyWithdraw) {
        apart_to = pp.apart_keys(to);
        &apart_to
    } else {
        to
    };
    // a family's removal naming only its own signer, on that signature alone, concludes nothing (F3)
    if f.no_self_removal && v.iter().all(|k| to.contains(k)) {
        return false;
    }
    // the community floor on a removal (`removal_floor_met`, the one reading of it, which a caller of
    // `group_count` asks too)
    let floored = GroupCount { policy: pol, offer: is_offer, to, members: &mem, voices: &v, need: f.need };
    if !removal_floor_met(&floored, f.floor) {
        return false;
    }
    // the recall is told by its act where the binding reads one (an unseat of a duty counted over the members), by
    // its policy otherwise: the base exclusion of the holder follows Act::Recall, and Policy::Recall is only the
    // threshold its fixed row maps to
    let pol = match (law.acts.as_ref().and_then(|_| act_of(law, &|i| p.get(i), r)), pol) {
        (Some((Act::Recall, _, _)), Some(Policy::StrictFloor(n, d, l))) => Some(Policy::Recall(n, d, l)),
        (Some((a, _, _)), Some(Policy::Recall(n, d, l))) if a != Act::Recall => Some(Policy::StrictFloor(n, d, l)),
        (_, pol) => pol,
    };
    // the recall judges one holder: the holder apart by person, from the base and the voices
    let (mem, v) = if !is_offer && matches!(pol, Some(Policy::Recall(..))) {
        pp.count(&key_mem, &voices_with(r, p, spec), Some(&vot), r.to())
    } else {
        (mem, v)
    };
    if pol == Some(Policy::DutyConfer) && mem.len() < 2 && lone_offer_stands(law, p, r, &mem) {
        return false; // a lone holder with a duty offer of its own standing confers no other alone
    }
    // the threshold and the weights in force: the record's under the room's protocol, the row's otherwise
    let count = GroupCount { policy: pol, offer: is_offer, to, members: &mem, voices: &v, need: f.need };
    let wr: &R = f.weights.unwrap_or(r);
    // a ranked count was answered above, so the count answers
    group_count(&count, |k| wr.weights().iter().find(|(w, _)| w == k).map_or(0, |(_, x)| *x)).unwrap_or(false)
}

/// The kind of counted end an unseat is, for the one-target rule.
#[derive(Clone, Copy, PartialEq, Eq)]
enum EndKind {
    /// A removal from the roster (a roster seat).
    Removal,
    /// The members' recall of a duty holder.
    Recall,
    /// The duty holders' withdrawal of a duty seat.
    DutyWithdraw,
    /// A demotion: the `founder` role.
    Demotion,
}

/// [`EndKind`] of unseat `r`: a demotion (scope `founder`), a removal (a roster seat or `member`), a recall (the
/// ranked recall's policy, or counted over the members), else a duty withdrawal.
fn end_kind<R: SeatRow>(law: &SeatLaw, r: &R) -> EndKind {
    let sc = r.scope().map(|s| s.as_ref());
    if sc == Some("founder") {
        return EndKind::Demotion;
    }
    if sc.is_some_and(|s| s == "member" || law.roster_seats.iter().any(|x| x == s)) {
        return EndKind::Removal;
    }
    let recall = matches!(law.policy_of(r.policy().map(|x| x.as_ref())), Some(Policy::Recall(..)))
        || r.counted().map_or("member", |c| c.as_ref()) == "member";
    if recall {
        EndKind::Recall
    } else {
        EndKind::DutyWithdraw
    }
}

fn seat_rule_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    other: &dyn Fn(&Past<'_, '_, R>) -> bool,
    cache: Option<&MembersAt<R>>,
    waits: Option<&RefCell<Option<R::Id>>>,
) -> bool {
    let r = p.row();
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    if end_of_ended(p, law, spec, &by, r) {
        return false; // (2): no second end of a seat
    }
    match r.seat_kind() {
        SeatKind::Offer | SeatKind::Unseat => {
            let is_offer = r.seat_kind() == SeatKind::Offer;
            let conf = r.conf();
            // CC 4.5.4 "What the five lines give": a community's founding record that names a holder that did not sign, that
            // names none where several persons sign, or that leaves a declared duty unheld, and a later version of a record
            // that carries `duty_holders`, are refused whole: they conclude nothing and seat nobody
            if is_offer && (founding(r) || r.scope().is_some_and(|s| s.as_ref() == "record")) {
                let rows: Vec<&R> = p.rows().collect();
                if founding_refusal(law, &rows, &|i: &R::Id| p.get(i), r).is_some() {
                    return false;
                }
            }
            // after a group's dissolution no row over it concludes (group_dissolved)
            if !founding(r) && r.obj().is_some_and(|o| dissolved_in(p, &o)) {
                return false;
            }
            // a dissolution is counted at the newest heads in its own past: every counted row over the group there
            // is a head or in a head's past
            if is_dissolve(r) {
                let obj = r.obj();
                let stale = p.rows().any(|q| {
                    q.conf() == Some(Conf::Group)
                        && matches!(q.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
                        && q.obj() == obj
                        && !r.head().contains(q.id())
                        && !r.head().iter().any(|h| p.past(q.id(), h))
                });
                if stale {
                    return false;
                }
            }
            if is_offer && revoked_before(law, spec, r, p, &by, cache) {
                return false; // a revoked key does not re-seat itself; a room key whose seat's end stands is not seated again
            }
            if is_offer && !founding(r) && r.obj().is_some_and(|o| is_agent_voice(law, &by, &o)) {
                return false; // an agent's voice is its one room key (ruled 2026-11-30)
            }
            if is_offer && deputy_edge(law, &by, r) {
                // CC 4.5.5: a deputy's edge seats nobody; it concludes where the row it hangs from is held (an act may name only a row that
                // concluded), and `Seats` reads it as no seat. `seat.py` `deputy_edge_stands`
                return r.under().and_then(|u| by.get(u)).is_some_and(|u| {
                    u.seat_kind() == SeatKind::Offer
                        && (u.obj() == r.obj() || r.obj() == Some(Obj::Row(u.id().clone())))
                });
            }
            if !founding(r) && !roster_placement(law, r, &by) {
                return false; // who places a roster seat over a group
            }
            // a single key's own offer of a duty (or one under its seat) concludes only where that key is the lone
            // person duty holder: "or by the lone holder with the new holder's acceptance" (CC 4.5.4), in every
            // community (CIRISConstitution#241)
            let own_duty = || {
                r.obj().is_some_and(|o| {
                    !founding(r)
                        && community(&by, &o)
                        && r.scope().is_some_and(|s| law.is_duty(s.as_ref(), &declared(&by, &o)))
                })
            };
            if is_offer
                && matches!(conf, Some(Conf::Own) | Some(Conf::Seat) | Some(Conf::Root))
                && !authority_gate(law, spec, r, p, &by, cache, duty_seat(law, &by, r) || own_duty())
            {
                return false;
            }
            let Some(obj) = r.obj() else { return false };
            match conf {
                Some(Conf::Own) => {
                    if obj == Obj::Row(r.id().clone()) {
                        // one self per key (CC 2.6.1.1, CC 2.6.1.7; the ruling of 2026-12-18): a second record of the
                        // key that begins a self is a founding row of the same roster, named by the key (CC 2.4.1.1:
                        // "Renewals that do not name each other all count"), so it concludes as the first does
                        if is_offer && no_person_founder(law, r, p) {
                            return false; // no person signs (any room kind): its `moderate` is unheld
                        }
                        if is_offer && infra_person_unsigned(law, r, p) {
                            return false; // an infrastructure founding: every listed person signs
                        }
                        // a `user` record of a key that a live occurrence of another identity binds MUST be authored by that identity; one
                        // the key authors as itself is the genesis record of nothing (CC 3.3.6.4): a key that speaks for another
                        // identity in the founding's own past (a live key of a self roster another key founded) founds no
                        // self roster of its own. `seat.seat_rule`'s self founding.
                        if is_offer
                            && self_founding(law, r)
                            && kind_of(law, &|i: &R::Id| if i == r.id() { Some(r) } else { None }, &obj)
                                == Some(CommunityKind::SelfRoster)
                        {
                            let rows: Vec<&R> = p.rows().collect();
                            let pp = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
                            if pp.near.named(r.signer()).iter().any(|g| g != r.signer()) {
                                return false;
                            }
                        }
                        return is_offer; // a founding row is its own object
                    }
                    // over infrastructure a founder seat comes only by a founders' amendment: an own offer seats none
                    if r.scope().is_some_and(|s| s.as_ref() == "founder")
                        && kind_of(law, &|i| p.get(i), &obj) == Some(CommunityKind::Infrastructure)
                    {
                        return false;
                    }
                    if !is_offer && founding_many(&by, &obj) {
                        return false; // among several founding keys, ending a seat takes the count
                    }
                    // an owner binding concludes on its own two statements, as in 0.5.x; "the owner must be a
                    // person" gates the owner READING ([`Seats::owner_qualifies`]): the wire binding names no row
                    own_keys(&by, &obj).contains(r.signer())
                }
                // the seat a root grant gives: its key, its room, its duty, while the grant resolves here
                Some(Conf::Root) => is_offer, // read by the one gate (authority_gate: root_seat)
                Some(Conf::Seat) => {
                    if !is_offer {
                        return ender(law, spec, r, p, &by);
                    }
                    r.under().and_then(|u| by.get(u)).is_some_and(|u| u.to().contains(r.signer()))
                }
                Some(Conf::Group) => {
                    // one target per counted end (the Constitution's ruling on review-54's multi-target hole): a
                    // removal, a recall, a duty withdrawal or a demotion naming more than one key concludes nothing;
                    // several are several rows, each judged alone at its head
                    if !is_offer && r.to().len() != 1 {
                        match end_kind(law, r) {
                            EndKind::Removal => return false,
                            EndKind::Recall => return false,
                            EndKind::DutyWithdraw => return false,
                            EndKind::Demotion => return false,
                        }
                    }
                    if r.merge() {
                        return merge_concludes(p, law, spec);
                    }
                    // an infrastructure room's recovery widening while stalled: judged against the trust root this
                    // node reads ([`recovery_verdict`]); with none read, undecided ([`stalled_recovery`])
                    if r.bundle().is_some() {
                        let v = recovery_judged(p, law, spec);
                        if let (Err((_, Some(x))), Some(w)) = (&v, waits) {
                            *w.borrow_mut() = Some(x.clone());
                        }
                        return v.is_ok();
                    }
                    // H2: a counted row is counted over its own object; one stating another concludes nothing
                    if r.over().is_some_and(|o| o != obj) {
                        return false;
                    }
                    if is_offer && !duty_gate(law, spec, &by, p, r) {
                        return false; // CC 4.5.4: a duty is placed by its holders' count or an election
                    }
                    // CC 4.5.13: a locked room (no duty holder in the row's causal past) admits, removes and acts on nothing but what
                    // `LOCK_CLASSES` exempts (the election's own rows, a resignation, a person's withdrawal of their own row)
                    if vote::lock_stops(p, law, spec, cache, r) {
                        return false; // `community_locked`
                    }
                    // the changes void for this row (S'') are no heads of it and add nothing to its members; the
                    // pass's cache carries them down (a cache of its own where the caller gave none)
                    let local = MembersAt::<R>::default();
                    let cache = cache.unwrap_or(&local);
                    let void = void_changes(p, law, spec, Some(cache));
                    cache.void.borrow_mut().push(void);
                    // H1, H4: every counted row names the newest counted changes over its object in its own past, a
                    // lone removal, a self-admission, a lift and an election's seating included
                    // (CC 3.1.3.2 Admission: a key not active is seated only through its admitted acceptance)
                    // (a self roster's change is a head only where it has landed over this past: `change_landed`)
                    let landed = |q: &R| !self_roster_change(q) || change_landed(p, law, spec, q, Some(cache));
                    let force = |l: &R| landing_in_force(p, law, spec, l);
                    let ok =
                        if newer_head_in_past_g(p, law, &obj, r.head(), &cache.current_void(), &landed, &force, false)
                            || (is_offer && !admission_stands(p, law, spec, r, &obj, cache))
                        {
                            false
                        } else if !is_offer && lone_removal(r, p, law, spec, Some(cache)) && !second_bite(p, law, spec)
                        {
                            // CC 4.5.13: a moderator, an agent's key. A moderator whose removal of that key was lifted takes
                            // no second bite: the lone path is closed to it, and a row that also meets the room's count
                            // falls through to it as the count's act
                            true
                        } else if affiliation_removal(law, &|i: &R::Id| by.get(i).copied(), r) {
                            // CC 4.4.3.12: the body's signature, and its seats' floor
                            policy_in_force(law, spec, p, r).is_ok() && affiliation_count(p, law, spec)
                        } else if self_roster_change(r) {
                            // a self roster's counted change concludes as a proposal: its count is read at the reading, over
                            // the answers ([`quorum_standing`], CC 3.3.6.4), and it stands only where that says landed
                            true
                        } else {
                            count_met(p, law, spec, Some(cache))
                        };
                    cache.void.borrow_mut().pop();
                    ok
                }
                None => false,
            }
        }
        SeatKind::Accept if revoked_before(law, spec, r, p, &by, cache) => false, // the same offer accepted again
        // an acceptance of an offer over a dissolved group seats nothing (group_dissolved)
        SeatKind::Accept
            if r.of()
                .and_then(|o| by.get(o))
                .and_then(|o| o.obj())
                .or_else(|| r.obj())
                .is_some_and(|o| dissolved_in(p, &o)) =>
        {
            false
        }
        // an offer is accepted by its invited person from any live device (R1): the signer signs as the person, read in the
        // acceptance's own past
        // CC 4.5.13: the joiner's answer to an admission, and every acceptance of one, is stopped in a locked room (`community_locked`)
        SeatKind::Accept | SeatKind::Proposal if vote::lock_stops(p, law, spec, cache, r) => false,
        // CC 4.5.13: a held row or a landing of a window of the room that is no ballot window or grace has the lock in its past: stopped
        SeatKind::WindowHeld | SeatKind::WindowLanded if vote::lock_stops(p, law, spec, cache, r) => false,
        SeatKind::Accept => match r.of() {
            None => true,
            Some(o) => by.get(o).is_some_and(|o| {
                o.to().contains(r.signer()) || {
                    let mine: Vec<&R> = p.rows().collect();
                    let ps = signs_on(&mine, law, spec, r, r.signer());
                    o.to().iter().any(|k| ps.contains(k))
                }
            }),
        },
        SeatKind::Withdraw if r.target().is_none() && r.resigns() => resignation_concludes(p, law, spec, &by, r, cache),
        SeatKind::Withdraw => match r.target().and_then(|t| by.get(t)) {
            Some(t) => {
                let admitted = if binding_row(*t) {
                    binding_voice(law, spec, *t, r, &|| p.rows().collect())
                } else {
                    withdraws_as_author(p, law, spec, &|i: &R::Id| by.get(i).copied(), *t, r)
                };
                if !admitted {
                    return false;
                }
                // H4: a withdrawal of a seat over a community (a resignation, a laying down) names the newest
                // counted changes over the room in its own past among the rows it names
                if !matches!(t.seat_kind(), SeatKind::Offer | SeatKind::Accept) {
                    return true;
                }
                let Some(room) = object_of(*t, &|i| by.get(i).copied()) else { return true };
                // (the proposer's withdrawal of a request to add a key to a list of keys ends no seat, and names the request alone: "The proposer MAY withdraw its
                // own open proposal, an addition or an eviction, since the proposal is its own row", CC 3.3.6.4)
                let request = is_self_kind(kind_of(law, &|i| by.get(i).copied(), &room))
                    && t.seat_kind() == SeatKind::Offer
                    && !t.to().contains(r.signer());
                if request || !community(&by, &room) {
                    return true;
                }
                let named: Vec<R::Id> = r
                    .names()
                    .iter()
                    .filter(|n| {
                        room == Obj::Row((*n).clone())
                            || by.get(*n).is_some_and(|q| {
                                change(law, *q, &room, Some(declared(&by, &room).as_slice()), &|i: &R::Id| {
                                    by.get(i).copied()
                                })
                            })
                    })
                    .cloned()
                    .collect();
                // the rows a withdrawal names are no declared heads: the newest of them are read, as a count's heads
                let named: Vec<R::Id> =
                    named.iter().filter(|a| !named.iter().any(|b| *a != b && p.past(a, b))).cloned().collect();
                !newer_head_in_past_v(
                    p,
                    law,
                    &room,
                    &named,
                    &signers(r),
                    &cache.map(|c| c.current_void()).unwrap_or_default(),
                )
            }
            None => false,
        },
        SeatKind::Cosign => true,
        SeatKind::Quarantine | SeatKind::Slashing | SeatKind::TakedownNotice => lone_act_rule(p, law, spec),
        SeatKind::Reconsideration => reconsideration_rule(p, law, spec),
        SeatKind::HaltConfirmed => confirmation_rule(p, law, spec),
        // a content flag is a withhold, a lone act of `moderate` (CC 4.5.13): no second bite
        _ if r.content_flag() && second_bite(p, law, spec) => false,
        _ => other(p),
    }
}

/// A seat a row ends, for rule (2): the key, the scope, the object.
type EndedSeat<'a, R> = (&'a <R as Row>::Key, Option<&'a str>, Option<ObjOf<R>>);

/// The seats row `r` ends (rule (2)): an unseat, each key it names in its scope; a withdrawal, the seat its
/// target gives (its signer's own where it holds it, else every key a lone signer's target seats), in [`end_scope`]'s
/// scope. A removal of an agent's key is none here: a lone one may be lifted or fall out of force, and then it
/// ended nothing.
fn ends_of<'a, R: SeatRow>(law: Option<&SeatLaw>, by: &BTreeMap<&R::Id, &'a R>, r: &'a R) -> Vec<EndedSeat<'a, R>> {
    match r.seat_kind() {
        SeatKind::Unseat => {
            let sc = r.scope().map(|s| s.as_ref());
            if sc == Some(AGENT) {
                return Vec::new();
            }
            r.to().iter().map(|k| (k, sc, r.obj())).collect()
        }
        SeatKind::Withdraw => {
            let Some(t) = r.target().and_then(|t| by.get(t)).copied() else { return Vec::new() };
            let sc = end_scope(by, r).map(|s| s.as_ref());
            match t.seat_kind() {
                SeatKind::Accept if t.signer() == r.signer() => {
                    let o = match t.of() {
                        Some(of) => by.get(of).copied(),
                        None => Some(t),
                    };
                    o.map(|o| alloc::vec![(r.signer(), sc, o.obj())]).unwrap_or_default()
                }
                // a device's seat on its person's list is the list's count's (and a room key's is the count's or its own)
                SeatKind::Offer
                    if law.is_some_and(|l| roster_seat_offer(l, &|i: &R::Id| by.get(i).copied(), t, r.signer())) =>
                {
                    Vec::new()
                }
                SeatKind::Offer if t.to().contains(r.signer()) => alloc::vec![(r.signer(), sc, t.obj())],
                // a seat a count, a founding record or a duty list gives is not its signers' to take back: the same
                // reading as the seats themselves (`off_ended` in `Seats::build`), so that such a withdrawal is no
                // earlier end of the holder's own leaving or of a counted removal
                SeatKind::Offer if t.conf() == Some(Conf::Group) || founds_itself(t) || placed_duty(by, t) => {
                    Vec::new()
                }
                SeatKind::Offer => t.to().iter().map(|k| (k, sc, t.obj())).collect(),
                _ => Vec::new(),
            }
        }
        _ => Vec::new(),
    }
}

/// The seats (key, scope, object) row `r` ends, as the seat model reads ends (`ends_of`), owned: the one read of
/// ends for [`crate::trust_rows`]. `by` looks a row up among those held.
pub fn ended_seats_under<'a, R: SeatRow>(
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &'a R>,
    r: &'a R,
) -> Vec<(R::Key, Option<String>, Option<ObjOf<R>>)> {
    ends_of(Some(law), by, r).into_iter().map(|(k, sc, o)| (k.clone(), sc.map(String::from), o)).collect()
}

/// [`ended_seats_under`] read without the law, so a withdrawal of a seat on a person's own list, which ends nothing
/// (CC 3.3.6.4), is read here as an end.
#[deprecated(note = "use ended_seats_under, which reads the kinds of the law")]
pub fn ended_seats<'a, R: SeatRow>(
    by: &BTreeMap<&R::Id, &'a R>,
    r: &'a R,
) -> Vec<(R::Key, Option<String>, Option<ObjOf<R>>)> {
    ends_of(None, by, r).into_iter().map(|(k, sc, o)| (k.clone(), sc.map(String::from), o)).collect()
}

/// (2): an end of a seat that has an end of that seat in its own past is no end, whoever signed either (a
/// lay-down, a counted unseat, a withdrawal of the offer): every seat `r` ends has a concluded end in `r`'s
/// past with no seating of the key in that scope after it there.
///
/// Only an end in force is an earlier end: a counted removal rule 5 holds contested out (or a lone removal out
/// of force) ended nothing, and leaves the seat to a later end (the ruling on S4).
fn end_of_ended<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    by: &BTreeMap<&R::Id, &R>,
    r: &R,
) -> bool {
    let seats = ends_of(Some(law), by, r);
    if seats.is_empty() {
        return false;
    }
    // the removals out of force over the row's past, read once and only where an unseat is a candidate end
    let out: RefCell<Option<BTreeSet<R::Id>>> = RefCell::new(None);
    let in_force = |q: &R| {
        if q.seat_kind() != SeatKind::Unseat {
            return true;
        }
        let mut o = out.borrow_mut();
        let dropped = o.get_or_insert_with(|| {
            let sc = concluded_in(p.order(), p.rows());
            Seats::build(&sc, law, spec, None, None, None).dropped
        });
        !dropped.contains(q.id())
    };
    seats.iter().all(|(k, sc, obj)| {
        p.rows().any(|q| {
            ends_of(Some(law), by, q).iter().any(|e| e.0 == *k && e.1 == *sc && e.2 == *obj)
                && !obj.as_ref().is_some_and(|o| {
                    seated_after(p, o, k, q.id(), |m| {
                        seat_scopes(m, k, signed_by(m, k)).iter().any(|x| Some(x.s()) == *sc)
                    })
                })
                && in_force(q)
        })
    })
}

/// What a group's count reads, once the caller has resolved it: the count the policy row names, whether the
/// row is an offer (else an unseat), the keys it seats or removes, the members it is counted over and its
/// voices.
///
/// # Contract
///
/// [`group_count`] gives the seat rule's answer only for input read as the seat rule reads it. Nothing here
/// can check that without the rows, and a stale or partial roster is answered, not refused.
///
/// - `members` is [`count_members`]: the live seats of the counted scope read from the **concluded** rows in
///   each head's past, **intersected over every head** the row names (so tips wait and a waiting row counts
///   for nothing), **less the agents' keys at those heads** (the holders of [`AGENT`]; [`persons`]), **less
///   the keys whose own leaving is in the counted row's past** ([`left_in_past`]). It is
///   a function of the head *and the row*: cache [`members_at`] per head if you will, and subtract
///   `left_in_past` on every count (and, for a count over the duty holders, [`stay_ended_in_past`]).
/// - `voices` is [`voices`] read as **persons** ([`persons_of`] over the row's past and `members`): the row's
///   signer, its cosigners, and the signers of the cosignatures it names that name every head it is counted
///   over, each key a member or speaking for the member its person is named by, one voice per person however many
///   live keys of it sign; a key with no person, or two, is no voice.
/// - Under [`Policy::Lift`] the two are read otherwise: `voices` is [`lift_voices`] (the objections the row
///   names, the removal's author left out) and `members` is [`members_at`] at both the removal's head and the
///   lift's own heads (the keys seated at both), less the agents (the key removed among them) and less that
///   author, with no leaving subtracted. The seat rule asks besides that the key seated held the seat it seats
///   (`agent`) at the removal's head.
/// - A removal of a roster seat over a community takes the floor of two besides: [`removal_floor_met`], which the seat
///   rule reads before this count (and, under the room's protocol, over `members` less the keys removed).
/// - `to`, `members`, `voices` and the weights are in **one** key space. A caller counting persons (KERNEL.md
///   7b) collapses `to` the same way, once each: two devices of one person in `to` are one key.
#[derive(Clone, Copy, Debug)]
pub struct GroupCount<'a, K> {
    /// The count, from the policy table.
    pub policy: Option<Policy>,
    /// An offer (true) or an unseat (false).
    pub offer: bool,
    /// The keys the row seats or removes (`SeatRow::to`).
    /// A key the row seats is no voice of its count; a key it removes is a voice like any other, except
    /// under `unanimous`, the duty withdrawal and the recall (`Policy::Recall`), whose
    /// text excludes it.
    pub to: &'a [K],
    /// The members at the head, less those whose own leaving is in the row's past.
    pub members: &'a BTreeSet<K>,
    /// The keys that signed the row (`voices`).
    pub voices: &'a BTreeSet<K>,
    /// The threshold the row declares (`SeatRow::need`).
    pub need: Option<usize>,
}

/// Whether a group's count is met: [`seat_rule`]'s `Conf::Group` arm after the members and voices are read,
/// and the very code that arm runs (see the contract on [`GroupCount`]). `weight` is a key's whole-number
/// weight (a `weighted` count), summed exactly. `None` for [`Policy::Ranked`] only: a ranked count is a tally
/// of the ballots the row names (`ranked::ranked`), which the seat rule reads before any count of voices. Any
/// other policy, a policy the table does not name included, is `Some`.
///
/// A caller that already holds the roster at the head (persist resolves a ballot's) answers here directly,
/// without presenting the roster as rows: the same answer as the seat rule over those rows, with no graph.
pub fn group_count<K: Ord>(c: &GroupCount<'_, K>, weight: impl Fn(&K) -> u64) -> Option<bool> {
    let GroupCount { policy: pol, offer: is_offer, to, members: mem, voices: v, need } = *c;
    if matches!(pol, Some(Policy::Ranked)) {
        return None;
    }
    Some(count_of(pol, is_offer, to, mem, v, need, weight))
}

/// The community's floor on a removal (CC 4.5.13: "In a community the floor is never fewer than two voices"; CC
/// 3.1.3.2: "one signature never removes"): `true` for an offer or a `floor` of 0; for an unseat, at least `floor` of
/// its voices are members other than the keys it removes. [`seat_rule`] reads it before the count [`group_count`]
/// answers, on a removal of a roster seat over a community, with `floor` [`COMMUNITY_FLOOR`] or the law's larger
/// cell ([`SeatLaw::removal_floor`]); a family's removal has none. A caller answering such a removal with
/// [`group_count`] asks both.
pub fn removal_floor_met<K: Ord>(c: &GroupCount<'_, K>, floor: usize) -> bool {
    c.offer || floor == 0 || c.voices.iter().filter(|k| c.members.contains(*k) && !c.to.contains(k)).count() >= floor
}

fn count_of<K: Ord>(
    pol: Option<Policy>,
    is_offer: bool,
    to: &[K],
    mem: &BTreeSet<K>,
    v: &BTreeSet<K>,
    need: Option<usize>,
    weight: impl Fn(&K) -> u64,
) -> bool {
    if matches!(pol, Some(Policy::DutyConfer) | Some(Policy::DutyWithdraw)) {
        let yes: BTreeSet<&K> = v.iter().filter(|k| mem.contains(*k)).collect();
        return duty_count_keys(pol == Some(Policy::DutyWithdraw), to, &yes, mem);
    }
    if pol == Some(Policy::Lift) {
        // the members' check: more than half of the members (the caller has taken the act's author and the
        // key removed out of them, and the author out of the voices), never fewer than two; the key seated
        // is no voice
        let yes = v.iter().filter(|k| mem.contains(*k) && !to.contains(k)).count();
        return is_offer && room_count(yes, mem.len());
    }
    // the recall judges one holder: it is counted over the members less the holder it recalls, and that holder
    // is no voice of it, as the lift is counted over the room less the one it judges. A row is a recall when its
    // policy reads as `Policy::Recall` (the table's `moderator_recall`)
    if !is_offer && matches!(pol, Some(Policy::Recall(..))) {
        let base = mem.iter().filter(|k| !to.contains(k)).count();
        let yes = v.intersection(mem).filter(|k| !to.contains(k)).count();
        return met(pol, yes, base, need);
    }
    // no key admits itself (CC 2.7.5): a key the row seats is no voice of its count. On a removal the member
    // removed is a voice like any other unless the policy's own text excludes it: `unanimous` (below), the duty
    // withdrawal and the recall (above) do. The voices that are members, ascending
    // and each once, read off the two sorted sets with no set built.
    let unanimous = pol == Some(Policy::Unanimous);
    let yes = || v.intersection(mem).filter(move |k| !(is_offer || unanimous) || !to.contains(k));
    if pol == Some(Policy::Weighted) {
        // in u128, so no further voice can lower the sum (`SeatCount.weighted_mono`, over Nat)
        let sum: u128 = yes().map(|k| weight(k) as u128).sum();
        return need.is_some_and(|t| t > 0 && sum >= t as u128);
    }
    let n_yes = yes().count();
    if unanimous {
        let others = mem.iter().filter(|k| !to.contains(k)).count();
        return if is_offer {
            !mem.is_empty() && n_yes == others && to.iter().all(|k| !mem.contains(k) || v.contains(k))
        } else {
            n_yes == others && 2 * n_yes > mem.len()
        };
    }
    met(pol, n_yes, mem.len(), need)
}

fn duty_count_keys<K: Ord>(withdraw: bool, to: &[K], yes: &BTreeSet<&K>, mem: &BTreeSet<K>) -> bool {
    let mem_r: BTreeSet<&K> = mem.iter().collect();
    let to_r: BTreeSet<&K> = to.iter().collect();
    let base: BTreeSet<&K> = if withdraw { mem_r.difference(&to_r).copied().collect() } else { mem_r.clone() };
    let y = yes.intersection(&base).count();
    2 * y > base.len() && (y >= 2 || mem.len() < 2)
}

/// Who places a roster seat over a group (an object that is its own founding row): a member or agent seat
/// ([`seat_class`]) is placed or removed only by a counted row, the founding record, the key's own end, or (an
/// agent's key) a moderator's lone removal, itself a counted row (CC 3.1.3.2, CC 4.5.13, derived on
/// CIRISConstitution#224): one key's own row ([`Conf::Own`]) or a row under a seat ([`Conf::Seat`]) of such a seat
/// concludes nothing. A roster seat needs the key's own consent under every protocol: no flag on a row waives it (the
/// seat walk asks each key's acceptance, a node's seat over an infrastructure community alone excepted, by its scope
/// and the kind). Whether a counted row meets the room's declared protocol is [`act_of`]'s read, not this one.
fn roster_placement<R: SeatRow>(law: &SeatLaw, r: &R, by: &BTreeMap<&R::Id, &R>) -> bool {
    let (Some(obj), Some(sc)) = (r.obj(), r.scope()) else { return true };
    if !community(by, &obj) || seat_class(law, r, sc.as_ref()).is_none() {
        return true;
    }
    if matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat)) {
        return false;
    }
    true
}

/// `obj` is an AI agent's voice: a voice ([`CommunityKind::Voice`]) whose founding row says its key is an agent's
/// ([`SeatRow::agent_registration`] on that row, read by [`agent_voice_founding`]). The Constitution's ruling of
/// 2026-11-30 (text owed): "An agent's voice seats no further key by its own count", so an offer over it concludes
/// nothing. The reference is `seat.is_agent_voice`.
fn is_agent_voice<R: SeatRow>(law: &SeatLaw, by: &BTreeMap<&R::Id, &R>, obj: &ObjOf<R>) -> bool {
    let Some(g) = row_of(by, obj) else { return false };
    // `KEY_KIND.md` 5d (the Constitution's reading of 2026-12-30): a voice has a person's list where SOME first record of it is no word
    // of its first key, and its own count then seats further keys; a first record that says agent takes nothing from that list. An
    // agent's voice has none: every first record of it among the rows read says agent (every first record of one key and room is one
    // head, [`head_map`])
    let Some(f) = founding_family(law, g) else { return false };
    by.values().copied().filter(|&q| founding_family(law, q).as_ref() == Some(&f)).all(|q| agent_voice_founding(law, q))
}

/// Finality ([`SeatLaw::final_scopes`]): offer or acceptance `r` would seat a key again in a scope whose end is
/// final, with that end in its past. A scope that is no roster seat (`registered`): a concluded unseat of the same
/// key, scope and object in the offer's past. A roster seat, a room key's seat over a private room
/// ([`SeatRow::private_room`]): [`room_key_ended`] (the text's refusal `membership_room_key_ended`); an acceptance of
/// an offer seating the key is read as the offer is. A row concurrent with the end is not refused (a removal's cut voids it; a resignation does not reach it).
fn revoked_before<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    r: &R,
    p: &Past<'_, '_, R>,
    by: &BTreeMap<&R::Id, &R>,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let fin = |s: &str| law.final_scopes.iter().any(|f| f == s);
    let (o, keys): (&R, Vec<&R::Key>) = match r.seat_kind() {
        SeatKind::Accept => match r.of().and_then(|o| by.get(o)) {
            Some(o) if o.seat_kind() == SeatKind::Offer => (*o, alloc::vec![r.signer()]),
            _ => return false,
        },
        _ => {
            if founding(r) {
                return false; // a founding row has no past
            }
            // a scope that holds a roster seat is read as one (`founder` included)
            if r.scope().is_none_or(|s| seat_class(law, r, s.as_ref()).is_none()) {
                // a voice's room key whose seat has ended is not seated again (the Constitution's ruling of
                // 2026-11-30, text owed): scope `key` is final over a voice, not over a person's self roster
                let voice = r.scope().is_some_and(|s| s.as_ref() == "key")
                    && r.obj().is_some_and(|o| {
                        kind_of(law, &|i: &R::Id| by.get(i).copied(), &o) == Some(CommunityKind::Voice)
                    });
                return p.rows().any(|q| {
                    q.seat_kind() == SeatKind::Unseat
                        && q.scope().is_some_and(|s| voice || fin(s.as_ref()))
                        && q.scope() == r.scope()
                        && q.obj() == r.obj()
                        && q.to().iter().any(|k| r.to().contains(k))
                });
            }
            (r, r.to().iter().collect())
        }
    };
    let Some(obj) = o.obj() else { return false };
    if !row_of(by, &obj).is_some_and(|g| community(by, &obj) && g.private_room()) {
        return false;
    }
    keys.into_iter().any(|k| {
        // a roster seat is a word the row carries (the lone founder's `moderate` is no roster seat)
        seat_scopes(o, k, signed_by(o, k))
            .into_iter()
            .any(|sc| seat_class(law, o, sc.s()).is_some_and(fin) && room_key_ended(law, spec, p, by, k, &obj, cache))
    })
}

/// The end of key `k`'s stay over `obj` is among `p` (a row's concluded past), and it stands: a removal that is no
/// moderator's lone act (an unseat of a roster seat whose count is met over its own past, or that is not counted
/// at all) with an offer seating `k` in that seat in its past; or `k`'s own end of its stay ([`stay_end`]). A room
/// key is one presence in one room: an end of any of its roster seats bars every roster seat of it. A moderator's
/// lone removal is never final: the members may lift it, and out of force it ends nothing.
fn room_key_ended<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    p: &Past<'_, '_, R>,
    by: &BTreeMap<&R::Id, &R>,
    k: &R::Key,
    obj: &ObjOf<R>,
    cache: Option<&MembersAt<R>>,
) -> bool {
    // a person's own end of its stay is its person's, from any live device
    let rows_p: Vec<&R> = p.rows().collect();
    let in_p = |a: &R::Id, b: &R::Id| p.past(a, b);
    let sg = signs_by_past(&rows_p, &in_p, law, spec);
    let lv = leaves_by_past(&rows_p, &in_p, law, spec, &sg);
    let removed = p.rows().any(|q| {
        let Some(qs) = q.scope() else { return false };
        if q.seat_kind() != SeatKind::Unseat
            || q.obj().as_ref() != Some(obj)
            || seat_class(law, q, qs.as_ref()).is_none()
            || !q.to().contains(k)
        {
            return false;
        }
        if !p.rows().any(|m| seated_by(law, m, qs, k, obj) && p.past(m.id(), q.id())) {
            return false; // it ended no seat of k's
        }
        // every roster unseat over a community that concludes is counted ([`roster_placement`]): only a moderator's
        // lone removal, whose count is not met, is no final end
        let g = p.graph();
        let Some(u) = g.idx(q.id()) else { return false };
        let anc: Vec<usize> = in_past_of(g, p.ancestors().iter().copied(), u);
        count_met(&Past::new(g, u, &anc), law, spec, cache)
    });
    removed
        || p.rows().any(|w| {
            w.seat_kind() == SeatKind::Withdraw
                && lv(w).contains(k)
                && stay_end_as(law, by, w, k, &|a| p.get(a.id()).is_some() && p.past(a.id(), w.id()), &sg).as_ref()
                    == Some(obj)
        })
}

/// `authority_gate` for the row a past is of: the one gate read again over another past than the one the row
/// concluded over (a lone conferral re-counted over the grown body the reader holds, [`crate::trust_rows`]). True for
/// a row the gate does not read (a founding row, a counted row).
pub fn authority_gate_at<R: SeatRow, S: CutSpec<R>>(law: &SeatLaw, spec: &S, p: &Past<'_, '_, R>) -> bool {
    authority_gate_at_c(law, spec, p, None)
}

/// [`authority_gate_at`] for a re-count, through `cache`: a fresh reading state carrying the re-counts' gate memo
/// ([`MembersAt::regates`]), where the answer for this row over exactly these rows is kept.
fn authority_gate_at_c<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    p: &Past<'_, '_, R>,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let r = p.row();
    if r.seat_kind() != SeatKind::Offer || !matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat) | Some(Conf::Root)) {
        return true;
    }
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    let own_duty = r.obj().is_some_and(|o| {
        !founding(r) && community(&by, &o) && r.scope().is_some_and(|s| law.is_duty(s.as_ref(), &declared(&by, &o)))
    });
    let duty = duty_seat(law, &by, r) || own_duty;
    let Some(cache) = cache else { return authority_gate(law, spec, r, p, &by, None, duty) };
    let mut past: Vec<R::Id> = p.rows().map(|q| q.id().clone()).collect();
    past.sort();
    let key = (r.id().clone(), past);
    if let Some(&g) = cache.regates.borrow().get(&key) {
        return g;
    }
    let g = authority_gate(law, spec, r, p, &by, Some(cache), duty);
    cache.regates.borrow_mut().insert(key, g);
    g
}

/// THE ONE GATE (the r73 attack) on a single key's offer (`Conf::Own` or `Conf::Seat`, not a founding row) of a
/// group's authority seat over a group: an act of its AUTHORITY BODY ([`Seats::authority_body`]), concluded only where
/// its signer alone is that body, whether or not the founding row names holders. A duty seat (`duty`): the lone duty
/// holder ([`lone`], CC 4.5.4 (iv)). An officer seat ([`OFFICER`]) or a license seat over a community record (a
/// community, an infrastructure community, an affiliation): its signer alone is the body. So a locked or dissolved
/// group (no body) signs nothing, and a founding signer's own offer does not revive it. The one other path to a
/// seat of a group's authority: a root grant's seat (`Conf::Root`), only where the grant resolves at this node, its
/// scope carrying the duty, for this room and this key ([`root_seat`]). Any other offer: true.
fn authority_gate<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    r: &R,
    p: &Past<'_, '_, R>,
    by: &BTreeMap<&R::Id, &R>,
    cache: Option<&MembersAt<R>>,
    duty: bool,
) -> bool {
    // one cache for the builds below this gate, so every row's gate is answered once ([`MembersAt::gates`])
    let local;
    let cache = match cache {
        Some(c) => c,
        None => {
            local = MembersAt::<R>::default();
            &local
        }
    };
    // the past as read: one cache serves sub-sets in which a row's concluded past differs (an election's rows less
    // its seatings, a seating's own sub-set), and the gate's Seats are built over exactly that past
    let mut past: Vec<R::Id> = p.rows().map(|q| q.id().clone()).collect();
    past.sort();
    let key = cache.gate_key(r.id(), duty, past);
    if let Some(&g) = cache.gates.borrow().get(&key) {
        return g;
    }
    let g = authority_gate_read(law, spec, r, p, by, cache, duty);
    cache.gates.borrow_mut().insert(key, g);
    g
}

/// [`authority_gate`]'s reading, with the cache its builds share.
fn authority_gate_read<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    r: &R,
    p: &Past<'_, '_, R>,
    by: &BTreeMap<&R::Id, &R>,
    cache: &MembersAt<R>,
    duty: bool,
) -> bool {
    let cache = Some(cache);
    if r.conf() == Some(Conf::Root) {
        let rows: Vec<&R> = p.rows().collect();
        return root_seat(spec, r, &rows, &|a: &R::Id, b: &R::Id| p.past(a, b));
    }
    if duty {
        return lone(law, spec, r, p, cache);
    }
    let Some(obj) = r.obj() else { return true };
    let authority_scope = r.scope().is_some_and(|s| s.as_ref() == OFFICER || s.as_ref() == "license");
    let group = matches!(
        kind_of(law, &|i: &R::Id| by.get(i).copied(), &obj),
        Some(CommunityKind::Community | CommunityKind::Infrastructure | CommunityKind::Affiliation)
    );
    if founding(r) || !authority_scope || !group {
        return true;
    }
    let sc = concluded_in(p.order(), p.rows());
    let seats = Seats::build(&sc, law, spec, None, None, cache);
    let body = seats.authority_body(&obj);
    body.len() == 1 && body.contains(r.signer())
}

fn lone<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    r: &R,
    p: &Past<'_, '_, R>,
    cache: Option<&MembersAt<R>>,
) -> bool {
    let Some(obj) = r.obj() else { return false };
    let sc = concluded_in(p.order(), p.rows());
    let seats = Seats::build(&sc, law, spec, None, None, cache);
    // the holders are persons: an agent holding a duty is no holder this count reads
    let held = persons(seats.holders("duty", &obj, None), &seats.holders(AGENT, &obj, None));
    // and a lone holder with an offer of a duty seat standing confers no other alone
    held.len() == 1 && held.contains(r.signer()) && !lone_offer_stands(law, p, r, &held)
}

/// Whether owner offer `offer` over `obj` is re-bound: another concluded owner offer over `obj` has it in its causal past (a stint, not a rival; every
/// class of owner). The re-binding rule of the owner reading ([`Seats::owner`]) without its classes. `seat.py` `rebinding_drops`.
fn rebound_offer<R: SeatRow>(g: &Graph<'_, R>, cs: &[usize], obj: &ObjOf<R>, offer: &R::Id) -> bool {
    g.idx(offer).is_some_and(|oi| {
        cs.iter().any(|&q| {
            let r = g.row(q);
            q != oi
                && r.seat_kind() == SeatKind::Offer
                && r.scope().is_some_and(|w| w.as_ref() == "owner")
                && r.obj().as_ref() == Some(obj)
                && g.in_past(oi, q)
        })
    })
}

fn ender<R: SeatRow, S: CutSpec<R>>(
    law: &SeatLaw,
    spec: &S,
    r: &R,
    p: &Past<'_, '_, R>,
    by: &BTreeMap<&R::Id, &R>,
) -> bool {
    let Some(up) = r.under().and_then(|u| by.get(u)) else { return false };
    if up.seat_kind() != SeatKind::Offer || up.obj() != r.obj() || !up.to().contains(r.signer()) {
        return false;
    }
    let (Some(us), Some(rs), Some(obj)) = (up.scope(), r.scope(), r.obj()) else { return false };
    if !law.ends.get(us.as_ref()).is_some_and(|e| e.iter().any(|x| x == rs.as_ref())) {
        return false;
    }
    // it ends another scope's seat of the object's own key, or (the same scope) the ender's own seat
    let own = us.as_ref() == rs.as_ref();
    if r.to().len() != 1 || if own { r.to()[0] != *r.signer() } else { Obj::Key(r.to()[0].clone()) != obj } {
        return false;
    }
    let sc = concluded_in(p.order(), p.rows());
    let sole = Seats::build(&sc, law, spec, None, None, None);
    // the owner's seat is read with the re-binding rule ([`Seats::owner`]): a guardian whose binding has the earlier binding in its own past is the one
    // holder there, and its step-down concludes (issue 229; CC 3.2, CC 3.4.13 Q7 rule 3). Two bindings that know nothing of each other are two live
    // owners, none. `seat.py` `_ender`, `rebinding_drops`
    if us.as_ref() == "owner" {
        let held: BTreeSet<&R::Key> = sole
            .recs
            .iter()
            .filter(|x| x.obj == obj && sole.has(x, "owner") && !rebound_offer(&sc.g, sc.cs(), &obj, &x.offer))
            .map(|x| &x.k)
            .collect();
        return held.len() == 1 && held.contains(r.signer());
    }
    sole.one(us.as_ref(), &obj).as_ref() == Some(r.signer())
}

// ---- the kind of a concluded roster change (0.5.2; persist: a removal mints, an admission wraps) -----------------

/// What one concluded row changed on a room's roster ([`roster_change`]): the keys it seats, the keys it unseats, and
/// whether the unseating is the signer's own end of its stay. `seat.py`'s `roster_change`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum RosterChange<K> {
    /// The row seats these keys on the roster and unseats none: a founding row's founders, a counted admission whose
    /// joiner's consent it carries or names, the acceptance that completes an offered seat, a lone-path addition's
    /// landing.
    Admission(BTreeSet<K>),
    /// The row unseats these keys and seats none: a counted removal, a lone-path eviction's landing, a conferrer's
    /// withdrawal of its own offer that seats another.
    Removal(BTreeSet<K>),
    /// The row is its signer's own end of its stay: a withdrawal whose one unseated key is its signer (a
    /// `membership:resignation`, presented per WIRE_MAP G9).
    Resignation(K),
    /// The row seats some keys and unseats others: a roster version stating its roster outright (a merge).
    Both {
        /// The keys it seats.
        admitted: BTreeSet<K>,
        /// The keys it unseats.
        removed: BTreeSet<K>,
    },
    /// The row changes no roster seat: it seats and unseats nobody in this reading (an offer not yet accepted, a row
    /// void for the reader, a removal out of force or contested, any row of another kind).
    Other,
}

impl<K: Ord + Clone> RosterChange<K> {
    /// The row unseats a key: [`RosterChange::Removal`], [`RosterChange::Resignation`] or [`RosterChange::Both`].
    pub fn unseats(&self) -> bool {
        matches!(self, RosterChange::Removal(_) | RosterChange::Resignation(_) | RosterChange::Both { .. })
    }
    /// The keys the row seats (none where it seats none).
    pub fn admitted(&self) -> BTreeSet<K> {
        match self {
            RosterChange::Admission(a) | RosterChange::Both { admitted: a, .. } => a.clone(),
            _ => BTreeSet::new(),
        }
    }
    /// The keys the row unseats (none where it unseats none).
    pub fn removed(&self) -> BTreeSet<K> {
        match self {
            RosterChange::Removal(d) | RosterChange::Both { removed: d, .. } => d.clone(),
            RosterChange::Resignation(k) => core::iter::once(k.clone()).collect(),
            _ => BTreeSet::new(),
        }
    }
}

/// The seats a room's roster is: a community's [`Seats::roster`] (`member`, [`AGENT`], [`NODE`]); a self roster's
/// or a voice's roster's own scope (its founding row's); over a key object, `key` (WIRE_MAP G5).
fn roster_scopes<'r, R: SeatRow + 'r>(law: &SeatLaw, by: &BTreeMap<&R::Id, &'r R>, room: &ObjOf<R>) -> Vec<String> {
    let i = match room {
        Obj::Key(_) => return alloc::vec![String::from("key")],
        Obj::Row(i) => i,
    };
    let get = |x: &R::Id| by.get(x).copied();
    if is_self_kind(kind_of(law, &get, room)) {
        if let Some(s) = by.get(i).and_then(|f| f.scope()) {
            return alloc::vec![String::from(s.as_ref())];
        }
    }
    alloc::vec![String::from("member"), String::from(AGENT), String::from(NODE)]
}

fn roster_keys<R: SeatRow, S: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    room: &ObjOf<R>,
    scopes: &[String],
) -> BTreeSet<R::Key> {
    let mut out = BTreeSet::new();
    for s in scopes {
        out.extend(seats.holders(s, room, None));
    }
    out
}

/// **The kind of a concluded roster change** (0.5.2): what concluded row `row` changed on `room`'s roster in the
/// reading `seats` (built with [`Seats::new`], or [`Seats::for_reader`] over [`for_reader`]'s rows). `None` where the
/// row is not held or did not conclude; otherwise the [`RosterChange`]. The roster is [`Seats::roster`] over a
/// community (members, agents and nodes), and a self roster's or a voice's roster's own scope (its founding row's,
/// `key` over a key object). `seat.py`'s `roster_change`.
///
/// It is derived from the readings the seat lane already makes, never a second rule: the roster over the concluded
/// rows in the row's own past is compared with the roster over those rows and the row, each read as
/// [`members_at`] reads a past (no reader, every removal taken as made), both without the rows `seats` holds void
/// ([`Seats::stale`]: behind the reader's line or built on a void act, re-counted away on growth, an undecided
/// proposal) and those it holds out of force or contested ([`Seats::dropped`]). So:
/// - the change is made by the row whose arrival completes it: a two-consent seat by the acceptance completing it
///   (the offer before it seats nobody: [`RosterChange::Other`]), or by the widening naming a standing acceptance;
///   a self roster's lone-path window by its `landed` landing, or by the answer that completes its count (the request itself,
///   the row that opens the window, is [`RosterChange::Other`]; approvals beside each other that complete a count together are
///   no one row's change); a founding row seats its signing founders;
/// - a key the row unseats is reported only where `seats` holds no live roster seat of it whose offer is the row or
///   in the row's past: a removal this reading does not take (void for the reader, contested, out of force) is not
///   reported. A key re-admitted after the row is still reported as unseated by it;
/// - a row that seats and unseats is [`RosterChange::Both`]; a withdrawal whose one unseated key is its own signer is
///   [`RosterChange::Resignation`]; a conferrer's withdrawal of an offer seating another is a removal.
///
/// Two concurrent rows each completing one key's seat (one stay on each of two tips) are each an admission of it.
///
/// Cost: two seat walks over the row's past per row asked. A row of no seat kind is answered at once.
pub fn roster_change<R: SeatRow, S: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    room: &ObjOf<R>,
    row: &R::Id,
) -> Option<RosterChange<R::Key>> {
    let own = RosterMemo::default();
    let spec = crate::cut::WithRosters::new(seats.spec, &own);
    changes_of(seats, &spec, core::slice::from_ref(room), row)?.pop()
}

/// [`roster_change`] of one row for several rosters, in their order; `spec` is the reading's, with its memo.
fn changes_of<R: SeatRow, S: CutSpec<R>, T: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    spec: &T,
    rooms: &[ObjOf<R>],
    row: &R::Id,
) -> Option<Vec<RosterChange<R::Key>>> {
    let c = seats.c;
    let g = &c.g;
    let x = g.idx(row)?;
    if !c.concluded(x) {
        return None;
    }
    let xr = g.row(x);
    let kind = xr.seat_kind();
    // an answer to a counted change of a list: the row that can complete its count
    let asked = if kind == SeatKind::Answer {
        xr.answers().and_then(|q| g.idx(q)).filter(|&q| self_roster_change(g.row(q)))
    } else {
        None
    };
    if !matches!(kind, SeatKind::Offer | SeatKind::Accept | SeatKind::Withdraw | SeatKind::Unseat)
        && xr.landing().is_none()
        && asked.is_none()
    {
        return Some(rooms.iter().map(|_| RosterChange::Other).collect());
    }
    let out = |j: usize| seats.stale.contains(&j) || seats.dropped.contains(g.row(j).id());
    // void here, a landing this reading does not hold, or an answer to a change whose count is not met here
    if out(x) || seats.undone.contains(&x) || asked.is_some_and(|q| seats.stale.contains(&q)) {
        return Some(rooms.iter().map(|_| RosterChange::Other).collect());
    }
    // a request that is open at this reading is no change, but the landing or the answer that carries it is one: the request is
    // among the rows that one is read over
    let void = |j: usize| out(j) && !seats.open_requests.contains(&j);
    let before: Vec<&R> = c.cs().iter().copied().filter(|&j| g.in_past(j, x) && !void(j)).map(|j| g.row(j)).collect();
    let mut after = before.clone();
    after.push(xr);
    // the roster over a past, each row taken as concluded, as `members_at` reads one: no reader, every removal as made. The
    // seats are one walk whichever roster is asked, so they are built once for all of them
    let none: BTreeSet<R::Id> = BTreeSet::new();
    let (bc, ac) = (concluded_in(spec.order(), before), concluded_in(spec.order(), after));
    let (bs, as_) = (
        Seats::build(&bc, seats.law, spec, None, Some(&none), None),
        Seats::build(&ac, seats.law, spec, None, Some(&none), None),
    );
    let change = |room: &ObjOf<R>| {
        let scopes = roster_scopes(seats.law, &seats.by, room);
        let b = roster_keys(&bs, room, &scopes);
        let a = roster_keys(&as_, room, &scopes);
        let added: BTreeSet<R::Key> = a.difference(&b).cloned().collect();
        // a key this reading still seats on the roster by an offer the row has in its past: the row did not unseat it here
        let still = |k: &R::Key| {
            seats.recs.iter().any(|r| {
                r.k == *k
                    && r.obj == *room
                    && scopes.iter().any(|s| seats.has(r, s))
                    && g.idx(&r.offer).is_some_and(|oi| oi == x || g.in_past(oi, x))
            })
        };
        let removed: BTreeSet<R::Key> = b.difference(&a).filter(|k| !still(k)).cloned().collect();
        match (added.is_empty(), removed.is_empty()) {
            (true, true) => RosterChange::Other,
            (false, false) => RosterChange::Both { admitted: added, removed },
            (false, true) => RosterChange::Admission(added),
            (true, false) if kind == SeatKind::Withdraw && removed.len() == 1 && removed.contains(xr.signer()) => {
                RosterChange::Resignation(xr.signer().clone())
            }
            (true, false) => RosterChange::Removal(removed),
        }
    };
    Some(rooms.iter().map(change).collect())
}

/// Every concluded row of `seats` that changes `room`'s roster ([`roster_change`] not [`RosterChange::Other`]), with
/// its change, in index order. `seat.py`'s `roster_changes`.
pub fn roster_changes<R: SeatRow, S: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    room: &ObjOf<R>,
) -> Vec<(R::Id, RosterChange<R::Key>)> {
    let g = &seats.c.g;
    let own = RosterMemo::default();
    let spec = crate::cut::WithRosters::new(seats.spec, &own);
    seats
        .c
        .cs()
        .iter()
        .filter_map(|&i| {
            let id = g.row(i).id();
            let ch = changes_of(seats, &spec, core::slice::from_ref(room), id)?.pop()?;
            (ch != RosterChange::Other).then(|| (id.clone(), ch))
        })
        .collect()
}

/// The concluded rows of `seats` whose change unseats a key of `room`'s roster ([`RosterChange::unseats`]: a
/// removal, a resignation, or a roster version that removes), in index order: the room's own part of
/// [`room_removals`]. A resignation is among them (CC 5.1: "Once a member
/// leaves, subsequent content is sealed under a key that member cannot derive"; CC 4.4.3.22). `seat.py`'s
/// `roster_removals`.
pub fn roster_removals<R: SeatRow, S: CutSpec<R>>(seats: &Seats<'_, '_, R, S>, room: &ObjOf<R>) -> Vec<R::Id> {
    roster_changes(seats, room).into_iter().filter(|(_, ch)| ch.unseats()).map(|(id, _)| id).collect()
}

/// The rows that took a key off `room`'s roster or off a member's list, in index order: `room`'s own [`roster_removals`], and
/// those of the self or voice roster of each key on `room`'s roster in `seats`: "A device revoked from a member who stays is a
/// removal for this purpose" (CC 4.4.3.22): an occurrence evicted from its person's self roster, or in a private room a
/// room key evicted from its voice. Only the rosters of the keys seated now are read, found also where a member's first key is off
/// its own list (0.16.1); a member since removed has its room removal among the first. Present each member's self or voice
/// roster rows among the rows (WIRE_MAP section 8, (2)).
///
/// **What changed, and not whether a writer owes a new key**: that is read from who got the key,
/// [`crate::epoch::seal_under_entitled`] (CC 4.4.3.10). A key can be off a list with no row that is a removal (approvals beside each
/// other that meet a count together, an addition undone, its own revocation), and a key that is off a list may write one more
/// removal of itself for ever. `seat.py`'s `room_removals`.
pub fn room_removals<R: SeatRow, S: CutSpec<R>>(seats: &Seats<'_, '_, R, S>, room: &ObjOf<R>) -> Vec<R::Id> {
    let c = seats.c;
    let g = &c.g;
    let scopes = roster_scopes(seats.law, &seats.by, room);
    let members = roster_keys(seats, room, &scopes);
    let own = RosterMemo::default();
    let spec = crate::cut::WithRosters::new(seats.spec, &own);
    // the room's own and each member's, each row read once for all of them
    let lists: Vec<ObjOf<R>> = core::iter::once(room.clone()).chain(lists_of(seats, room, &members)).collect();
    let unseats =
        |id: &R::Id| changes_of(seats, &spec, &lists, id).is_some_and(|ch| ch.iter().any(RosterChange::unseats));
    c.cs().iter().map(|&i| g.row(i).id()).filter(|id| unseats(id)).cloned().collect()
}

/// The self and voice rosters of the keys `members`, `room` apart: each roster one of them founded, is on, or was ever put on. A
/// member whose first key is off its own list keeps its seat in the room under that key, so the list is not found by the keys
/// live on it. `seat.py`'s `lists_of`.
fn lists_of<R: SeatRow, S: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    room: &ObjOf<R>,
    members: &BTreeSet<R::Key>,
) -> BTreeSet<ObjOf<R>> {
    let g = &seats.c.g;
    let rows = || seats.c.cs().iter().map(|&i| g.row(i));
    let get = |i: &R::Id| seats.by.get(i).copied();
    // (a list's founding row is an offer over itself that names the key it is founded for)
    let of_member = |o: &ObjOf<R>| {
        rows().any(|q| {
            (q.seat_kind() == SeatKind::Offer || q.adds().is_some())
                && q.to().iter().chain(q.adds().unwrap_or_default()).any(|k| members.contains(k))
                && q.obj().is_some_and(|x| seats.al(&x) == seats.al(o))
        })
    };
    rows()
        .filter(|f| f.seat_kind() == SeatKind::Offer && founding(*f))
        .map(|f| Obj::Row(f.id().clone()))
        .filter(|o| o != room && is_self_kind(kind_of(seats.law, &get, o)) && of_member(o))
        .collect()
}

/// The rows of `of` in the past of row `b`, in the order given: the same as asking `g.in_past(q, b)` of each, but the
/// past of `b` is asked once and kept in the graph (a question per row is a search of the graph each, and a build
/// asks it of every row of a past, again for every row whose past it takes).
fn in_past_of<R: Row>(g: &Graph<'_, R>, of: impl Iterator<Item = usize>, b: usize) -> Vec<usize> {
    let past = g.ancestors(b);
    of.filter(|&q| past.has(q)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use alloc::vec;

    struct Lcg(u64);
    impl Lcg {
        fn next(&mut self, n: u64) -> u64 {
            self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            (self.0 >> 33) % n.max(1)
        }
    }

    #[derive(Clone, Debug)]
    struct T {
        id: u32,
        names: Vec<u32>,
        signer: u32,
        kind: SeatKind,
        to: Vec<u32>,
        author: Option<u32>,
        cosigners: Vec<u32>,
        scope: Option<String>,
        target: Option<u32>,
        obj: Option<Obj<u32, u32>>,
        user: bool,
        policy: Option<String>,
        answers: Option<u32>,
        says: Option<String>,
    }

    impl Row for T {
        type Id = u32;
        type Key = u32;
        fn id(&self) -> &u32 {
            &self.id
        }
        fn names(&self) -> &[u32] {
            &self.names
        }
        fn signer(&self) -> &u32 {
            &self.signer
        }
    }

    /// A test row holds no key lane: no key records, no revocations, no key ends.
    impl crate::key_end::KeyEndRow for T {
        type T = i64;
    }

    impl SeatRow for T {
        fn duty_holders_carried(&self) -> bool {
            false
        }
        type Word = String;
        fn word(s: &'static str) -> String {
            s.into()
        }
        fn author(&self) -> Option<&u32> {
            self.author.as_ref()
        }
        fn seat_kind(&self) -> SeatKind {
            self.kind
        }
        fn to(&self) -> &[u32] {
            &self.to
        }
        fn cosigners(&self) -> &[u32] {
            &self.cosigners
        }
        fn scope(&self) -> Option<&String> {
            self.scope.as_ref()
        }
        fn obj(&self) -> Option<Obj<u32, u32>> {
            if self.kind == SeatKind::Answer {
                return self.obj.clone();
            }
            (self.kind == SeatKind::Offer).then(|| self.obj.clone().unwrap_or(Obj::Row(0)))
        }
        fn conf(&self) -> Option<Conf> {
            (self.kind == SeatKind::Offer).then_some(if self.policy.is_some() { Conf::Group } else { Conf::Own })
        }
        fn policy(&self) -> Option<&String> {
            self.policy.as_ref()
        }
        fn answers(&self) -> Option<&u32> {
            self.answers.as_ref()
        }
        fn says(&self) -> Option<&String> {
            self.says.as_ref()
        }
        fn target(&self) -> Option<&u32> {
            self.target.as_ref()
        }
        fn user_registration(&self) -> bool {
            self.user
        }
    }

    struct NoCut;
    impl CutSpec<T> for NoCut {
        type Slot = u32;
        type Say = ();
        fn key_slot(&self, k: &u32) -> u32 {
            *k
        }
        fn on_slots(&self, r: &T) -> BTreeSet<u32> {
            core::iter::once(r.signer).collect()
        }
        fn cuts_of(&self, _r: &T) -> BTreeSet<u32> {
            BTreeSet::new()
        }
        fn says(&self, _r: &T) {}
    }

    fn row(id: u32, names: Vec<u32>, signer: u32, kind: SeatKind) -> T {
        T {
            id,
            names,
            signer,
            kind,
            to: vec![],
            author: None,
            cosigners: vec![],
            scope: None,
            target: None,
            obj: None,
            user: false,
            policy: None,
            answers: None,
            says: None,
        }
    }

    // key `who`'s own `user` registration: the record an owner reading asks of an owner
    fn registration(id: u32, who: u32) -> T {
        let mut r = row(id, vec![], who, SeatKind::Offer);
        r.scope = Some("registered".into());
        r.obj = Some(Obj::Key(who));
        r.user = true;
        r
    }

    // node 7's owner binding to `owner`, accepted by its cosignature, naming `names`
    fn binding(id: u32, owner: u32, names: Vec<u32>) -> T {
        let mut b = row(id, names, 7, SeatKind::Offer);
        b.to = vec![owner];
        b.author = Some(owner);
        b.cosigners = vec![owner];
        b.scope = Some("owner".into());
        b.obj = Some(Obj::Key(7));
        b
    }

    /// One key's concurrent lone conferrals are ONE batch (the Constitution's ruling of 2026-11-29), read where the
    /// rule reads it: `concurrent_growth`. Key 1's lone license trio from the founding row: none is growth against
    /// another; its lone duty and license conferrals: neither is growth against the other; key 2's lone conferral
    /// beside them is still growth.
    #[test]
    fn one_keys_concurrent_lone_conferrals_are_one_batch() {
        let law = SeatLaw::default();
        let mut f = row(0, vec![], 1, SeatKind::Offer);
        f.to = vec![1];
        f.scope = Some("duty".into());
        let lone = |id: u32, signer: u32, to: u32, scope: &str| {
            let mut o = row(id, vec![0], signer, SeatKind::Offer);
            o.to = vec![to];
            o.scope = Some(scope.into());
            o
        };
        let growth = |rows: &[T], q: u32| -> Vec<u32> {
            let g = crate::graph::Graph::new(rows.iter());
            let c = Concluded::with(g, Some(alloc::vec![true; rows.len()]));
            let qi = c.g.idx(&q).unwrap();
            let mut ids: Vec<u32> = concurrent_growth(&c, &law, qi, &Obj::Row(0), &BTreeSet::new())
                .iter()
                .map(|&x| c.g.row(x).id)
                .collect();
            ids.sort();
            ids
        };
        let trio = [f.clone(), lone(10, 1, 2, "license"), lone(11, 1, 3, "license"), lone(12, 1, 4, "license")];
        assert_eq!(growth(&trio, 10), Vec::<u32>::new(), "key 1's lone license trio is one batch");
        let mixed = [f.clone(), lone(13, 1, 5, "duty"), lone(10, 1, 2, "license")];
        assert_eq!(growth(&mixed, 10), Vec::<u32>::new(), "its duty conferral is no growth against its license one");
        assert_eq!(growth(&mixed, 13), Vec::<u32>::new(), "nor its license conferral against its duty one");
        let other = [f, lone(14, 2, 6, "license"), lone(10, 1, 2, "license")];
        assert_eq!(growth(&other, 10), alloc::vec![14], "another key's lone conferral is still growth");
    }

    /// The one authority gate's kept answer is per row AND per past as read (windows-rows' read of fd0c6d5): one
    /// cache serves readings over sub-sets where a row's past differs, so the answer must not depend on which
    /// reading filled the cache first. A lone duty act by 1: over the full past (2 laid its duty down) 1 is the lone
    /// holder and the gate passes; over the past without the lay-down 1 and 2 hold it and the gate refuses. Read in
    /// both orders over one cache, each reading answers as a fresh one does.
    #[test]
    fn the_gate_memo_answers_per_past_in_either_order() {
        let law = SeatLaw::default();
        let mut f = row(0, vec![], 1, SeatKind::Offer);
        f.to = vec![1, 2];
        f.cosigners = vec![2];
        f.scope = Some("duty".into());
        let mut w = row(20, vec![0], 2, SeatKind::Withdraw);
        w.target = Some(0);
        let mut r = row(30, vec![0, 20], 1, SeatKind::Offer);
        r.to = vec![3];
        r.scope = Some("duty".into());
        let rows = [f, w, r];
        let g = crate::graph::Graph::new(rows.iter());
        let ix = |id: u32| g.idx(&id).unwrap();
        let mut full = vec![ix(0), ix(20)];
        full.sort();
        let sub = vec![ix(0)];
        let gate = |anc: &[usize], cache: &MembersAt<T>| {
            let p = Past::new(&g, ix(30), anc);
            let by: BTreeMap<&u32, &T> = p.rows().map(|q| (q.id(), q)).collect();
            authority_gate(&law, &NoCut, &rows[2], &p, &by, Some(cache), true)
        };
        let (a_full, a_sub) = (gate(&full, &MembersAt::default()), gate(&sub, &MembersAt::default()));
        assert_ne!(a_full, a_sub, "the two pasts must answer differently for the test to bite");
        let one = MembersAt::default();
        assert_eq!((gate(&full, &one), gate(&sub, &one)), (a_full, a_sub), "full then sub over one cache");
        let two = MembersAt::default();
        assert_eq!((gate(&sub, &two), gate(&full, &two)), (a_sub, a_full), "sub then full over one cache");
    }

    /// The one owner reading: one binding gives its owner; a re-binding (a binding with the earlier one in its
    /// past) moves the owner; two concurrent bindings are two owners, none (the consent cases in check_consent.py
    /// read the same rule through `seat.Seats.owner`).
    #[test]
    fn a_rebinding_moves_the_owner() {
        let law = SeatLaw::default();
        // the wire binding names no row: the owners' registrations are held beside it, in no binding's past
        let owner = |rows: &[T]| {
            let mut all = vec![registration(20, 8), registration(21, 9)];
            all.extend(rows.iter().cloned());
            let c = Concluded::with(Graph::new(all.iter()), None);
            Seats::new(&c, &law, &NoCut, None).owner(&7)
        };
        assert_eq!(owner(&[binding(1, 8, vec![])]), Some(8), "one binding");
        assert_eq!(owner(&[binding(1, 8, vec![]), binding(2, 9, vec![1])]), Some(9), "a re-binding moves it");
        assert_eq!(owner(&[binding(1, 8, vec![]), binding(2, 9, vec![])]), None, "two owners is none");
        assert_eq!(owner(&[binding(1, 8, vec![]), binding(2, 8, vec![1])]), Some(8), "a re-binding to the same owner");
    }

    /// The person test of an owner, asked alone ([`owner_is_person`]; `check_admission.owner_person_units`): the founding of a person's own
    /// list of devices states them a user; the founding of a voice's list of room keys does not. A public owner reading tells a room key
    /// from a person before it asks this, so only the test itself shows it.
    #[test]
    fn a_voices_founding_is_no_registration_of_a_person() {
        let mut law = SeatLaw::default();
        law.kinds.insert("self".into(), CommunityKind::SelfRoster);
        law.kinds.insert("key".into(), CommunityKind::Voice);
        let founds = |scope: &str| {
            let mut f = row(1, vec![], 8, SeatKind::Offer);
            f.to = vec![8];
            f.scope = Some(scope.into());
            f.obj = Some(Obj::Row(1));
            f.user = true;
            f
        };
        let person = |f: &T| owner_is_person(&law, &[f], &[f], &8, None);
        let (own, voice) = (founds("self"), founds("key"));
        assert!(self_founding(&law, &own) && self_founding(&law, &voice), "both found a list of keys");
        assert!(person(&own), "a person's own list");
        assert!(!person(&voice), "a voice's list");
    }

    /// An owner binding as the wire has it (the Constitution's ruling for 0.5.1): one row of the ownership family,
    /// statements over one payload (kid, iss), its `sub` the owned key and its `author` the owner.
    struct Wire {
        id: u32,
        family: &'static str,
        sub: u32,
        author: u32,
        stmts: Vec<(u32, u32)>,
    }

    impl crate::audience::AudienceRow for Wire {
        type Id = u32;
        type Key = u32;
        fn id(&self) -> &u32 {
            &self.id
        }
        fn family(&self) -> &str {
            self.family
        }
        fn scope(&self) -> &str {
            "self"
        }
        fn room(&self) -> Option<&u32> {
            None
        }
        fn signer(&self) -> &u32 {
            &self.sub
        }
        fn named(&self) -> &[u32] {
            &[]
        }
        fn names(&self) -> &[u32] {
            &[]
        }
        fn concluded(&self) -> bool {
            true
        }
    }

    /// The store's presentation: a row [`owner_binding`] accepts is an offer of scope `owner` over its `sub`, the
    /// presented signer the statement whose `iss` is the `sub`, every other statement a cosigner, `to` its author;
    /// any other row is no seat row.
    fn presented(w: &Wire) -> T {
        let mut t = row(w.id, vec![], w.sub, SeatKind::Other);
        if owner_binding(w.family) {
            t.kind = SeatKind::Offer;
            t.signer = w.stmts.iter().find(|s| s.1 == w.sub).map_or(w.sub, |s| s.0);
            t.cosigners = w.stmts.iter().filter(|s| s.1 != w.sub).map(|s| s.0).collect();
            t.to = vec![w.author];
            t.author = Some(w.author);
            t.scope = Some("owner".into());
            t.obj = Some(Obj::Key(w.sub));
        }
        t
    }

    /// The owner binding is recognised by its family alone (0.5.1): an ownership row of the owned key's and the
    /// owner's statements binds (its owner read by `Seats::owner`, its node by `nodes_of`, placed by `audiences` by
    /// its own scope); the owned key's statement with an affiliation's voice and no owner statement binds nobody; a
    /// `self:delegates_to` row, whatever purpose its payload carries, is no binding.
    #[test]
    fn an_owner_binding_by_its_family() {
        use crate::audience::{audiences, Joins, PersonsOf, Placed, Placement};
        assert!(owner_binding("ownership:responsible_party:node:v1"));
        assert!(owner_binding(OWNER_BINDING_FAMILY));
        assert!(!owner_binding("self:delegates_to"));
        let law = SeatLaw::default();
        let read = |w: &Wire| {
            let rows = [presented(w), registration(20, 8)];
            let c = Concluded::with(Graph::new(rows.iter()), None);
            (Seats::new(&c, &law, &NoCut, None).owner(&7), nodes_of(&c, &law, &NoCut, &8))
        };
        let both = Wire {
            id: 1,
            family: "ownership:responsible_party:node:v1",
            sub: 7,
            author: 8,
            stmts: vec![(7, 7), (8, 8)],
        };
        assert_eq!(read(&both), (Some(8), BTreeSet::from([7])), "the owned key's and the owner's statements");
        let voice = Wire { stmts: vec![(7, 7), (30, 30)], ..both };
        assert_eq!(read(&voice), (None, BTreeSet::new()), "an affiliation's voice is no owner statement");
        let purpose = Wire { id: 2, family: "self:delegates_to", sub: 7, author: 8, stmts: vec![(7, 7), (8, 8)] };
        assert_eq!(read(&purpose), (None, BTreeSet::new()), "a delegates_to row is no owner binding");
        let b = Wire {
            id: 1,
            family: "ownership:responsible_party:node:v1",
            sub: 7,
            author: 8,
            stmts: vec![(7, 7), (8, 8)],
        };
        let rows = [&b];
        let voice_of = |k: &u32| Some(*k);
        let keys_of = |k: &u32| BTreeSet::from([*k]);
        let person = PersonsOf { voice: &voice_of, keys: &keys_of };
        let joins = Joins { history: &|_| None, at_head: &|_, _| Ok(BTreeSet::new()) };
        let placed = audiences(&rows, &|_| BTreeSet::new(), &person, &joins);
        assert!(
            matches!(placed.get(&1), Some(Placed::Placed(Placement::SelfCollective, _))),
            "an owner binding is placed by its own scope and follows nothing: {:?}",
            placed.get(&1)
        );
    }

    /// An order only an answer of a store states (an edge: `a` is in `b`'s past though no row between them is held) is kept by every rebuild
    /// of a reading over some of the rows ([`concluded_in`], [`Graph::sub`]): two bindings of one node that no row orders are two owners,
    /// and one ordered after the other by an edge only is a re-binding, in the graph and in a graph rebuilt from it. A pair with an end left
    /// out is dropped, and nothing runs through a row left out. [`crate::cut::WithOrder`] says the order and delegates the rest.
    #[test]
    fn an_order_only_an_edge_states_survives_a_rebuild() {
        let law = SeatLaw::default();
        let rows = [binding(1, 8, vec![]), binding(2, 9, vec![]), registration(20, 8), registration(21, 9)];
        let owner = |c: &Concluded<'_, T>| Seats::new(c, &law, &NoCut, None).owner(&7);
        let plain = Concluded::with(Graph::new(rows.iter()), None);
        assert_eq!(owner(&plain), None, "two bindings no row orders: two owners, none");
        let edges = [(2u32, 1u32)];
        let ordered = Concluded::with(Graph::with_order(rows.iter(), edges.iter().map(|(b, a)| (b, a))), None);
        assert_eq!(owner(&ordered), Some(9), "ordered after the first by an edge: a re-binding");
        let again = concluded_in(ordered.g.order(), rows.iter());
        assert_eq!(owner(&again), Some(9), "a rebuild over the same rows keeps the order");
        let two = ordered.g.sub(rows.iter().take(2));
        assert!(two.in_past(two.idx(&1).unwrap(), two.idx(&2).unwrap()), "a rebuild over some rows keeps it");
        let without = ordered.g.sub(rows.iter().skip(1));
        assert!(without.order().is_empty(), "a pair with an end left out is dropped");
        let spec = crate::cut::WithOrder { inner: &NoCut, order: &edges };
        assert_eq!(CutSpec::<T>::order(&spec), &edges[..]);
        assert_eq!(CutSpec::<T>::key_slot(&spec, &5), 5);
        assert!(CutSpec::<T>::order(&NoCut).is_empty());
    }

    /// The follows families and their references are one list (the derivation `check_audience.py` holds against the
    /// pinned cell): every family the table marks `follows` has a reference, and no other family has one.
    #[test]
    fn every_follows_family_has_its_reference() {
        let f: BTreeSet<&str> = crate::audience::FOLLOWS.iter().map(|x| x.0).collect();
        let r: BTreeSet<&str> = crate::audience::FOLLOWS_REF.iter().map(|x| x.0).collect();
        assert_eq!(f, r);
        assert!(!r.contains(OWNER_BINDING_FAMILY), "an owner binding follows nothing");
    }

    /// Two versions that seat different keys (the second ends some seats the first holds, and seats others),
    /// read at every set of heads in a random order through one pass's cache: each answer is the members at
    /// those heads, as read with no cache.
    #[test]
    fn the_members_cache_answers_per_set_of_heads_and_scope() {
        let law = SeatLaw::default();
        let mut g = Lcg(5);
        let (mut cases, mut bad, mut differ) = (0usize, 0usize, 0usize);
        for _ in 0..2_000 {
            let n = 2 + g.next(6) as u32;
            let mut f = row(0, vec![], 1, SeatKind::Offer);
            f.to = vec![1];
            f.scope = Some("member".into());
            let mut rows = vec![f];
            let (mut v1, mut v2) = (vec![0u32], vec![]);
            for k in 2..=n {
                // scopes that are no roster seat: one key's own row places them (a member or agent seat over a group
                // is placed only by the founding record or a counted row)
                for (j, sc) in ["guest", "founder"].iter().enumerate() {
                    if g.next(3) == 0 {
                        continue;
                    }
                    let id = 100 * (j as u32 + 1) + k;
                    let mut o = row(id, vec![0], 1, SeatKind::Offer);
                    o.to = vec![k];
                    o.cosigners = vec![k];
                    o.scope = Some((*sc).into());
                    rows.push(o);
                    if g.next(3) == 0 {
                        v2.push(id);
                    } else {
                        v1.push(id);
                        if g.next(2) == 0 {
                            // the key leaves at the second version
                            let mut w = row(300 + id, vec![id], k, SeatKind::Withdraw);
                            w.target = Some(id);
                            rows.push(w);
                            v2.push(300 + id);
                        }
                    }
                }
            }
            rows.push(row(1000, v1, 1, SeatKind::Other));
            v2.push(1000);
            rows.push(row(1001, v2, 1, SeatKind::Other));
            for j in 0..3 {
                rows.push(row(2000 + j, vec![1001], 1, SeatKind::Other));
            }
            let cache = MembersAt::<T>::default();
            let sets: [&[u32]; 6] = [&[1000], &[1001], &[1000, 1001], &[1001, 1000], &[1000, 1000], &[1001, 1001]];
            crate::layers::conclude(
                rows.iter(),
                |p| {
                    if p.row().id >= 2000 {
                        for _ in 0..8 {
                            let heads = sets[g.next(6) as usize];
                            let scope = ["guest", "founder"][g.next(2) as usize];
                            let want = members_at(p, &law, &NoCut, &Obj::Row(0), heads, scope);
                            let got = members_at_with(p, &law, &NoCut, &Obj::Row(0), heads, scope, Some(&cache));
                            cases += 1;
                            bad += (got != want) as usize;
                            let first = members_at(p, &law, &NoCut, &Obj::Row(0), &heads[..1], scope);
                            differ += (want != first) as usize;
                        }
                    }
                    seat_rule(p, &law, &NoCut, &|_| true)
                },
                None,
            );
        }
        assert!(differ > 1_000, "only {differ} reads where a later head changes the members");
        assert_eq!(bad, 0, "{bad} of {cases} cached reads differ");
    }
    /// A self roster's counted change is voiced by the keys that assent to it by an answer row (CC 3.3.6.4, the quorum
    /// path): the proposer and each assenting key, a key once however it speaks; an answer over another roster, one that
    /// answers another proposal and one by a key that answered both ways are not read; a raised answer is read apart.
    #[test]
    fn a_self_roster_change_is_voiced_by_its_assents() {
        // 0: the roster's founding (key 1); 1: key 1 proposes key 2's addition (key 2 cosigns); answers 2.. by keys 3 and 4
        let mut founding = row(0, vec![], 1, SeatKind::Offer);
        founding.to = vec![1];
        founding.scope = Some("self".into());
        let mut proposal = row(1, vec![0], 1, SeatKind::Offer);
        proposal.to = vec![2];
        proposal.cosigners = vec![2];
        proposal.scope = Some("self".into());
        proposal.policy = Some("self_roster_add".into());
        proposal.obj = Some(Obj::Row(0));
        let answer = |id: u32, by: u32, of: u32, says: &str, obj: Obj<u32, u32>| {
            let mut a = row(id, vec![of], by, SeatKind::Answer);
            a.answers = Some(of);
            a.says = Some(says.into());
            a.obj = Some(obj);
            a
        };
        let keys = |rows: &[T]| -> (BTreeSet<u32>, BTreeSet<u32>, BTreeSet<u32>) {
            let g = crate::graph::Graph::new(rows.iter());
            let c = Concluded::with(g, Some(alloc::vec![true; rows.len()]));
            let qi = c.g.idx(&1).unwrap();
            // the reading: every other row held (the answers are after the proposal)
            let anc: Vec<usize> = (0..rows.len()).filter(|&i| i != qi).collect();
            let p = Past::new(&c.g, qi, &anc);
            let (yes, no) = answer_keys(&rows[qi], &p, &|_| true);
            (voices(&rows[qi], &p), yes, no)
        };
        let base = |extra: Vec<T>| {
            let mut v = vec![founding.clone(), proposal.clone()];
            v.extend(extra);
            v
        };
        let identity = Obj::Key(1);
        let (v, yes, no) = keys(&base(vec![answer(2, 3, 1, "assent", identity.clone())]));
        let set = |xs: &[u32]| -> BTreeSet<u32> { xs.iter().copied().collect() };
        assert_eq!((v, yes, no), (set(&[1, 2, 3]), set(&[3]), set(&[])), "an assent over the identity is a voice");
        let (v, _, _) = keys(&base(vec![answer(2, 3, 1, "assent", Obj::Row(0))]));
        assert!(v.contains(&3), "an assent over the roster's own object is a voice");
        let (v, _, _) = keys(&base(vec![answer(2, 3, 1, "assent", Obj::Key(9))]));
        assert!(!v.contains(&3), "an answer over another roster is not read");
        let mut other = answer(2, 3, 5, "assent", identity.clone());
        other.names = vec![1];
        let (v, _, _) = keys(&base(vec![other]));
        assert!(!v.contains(&3), "an answer to another proposal is not read");
        let (v, yes, no) =
            keys(&base(vec![answer(2, 3, 1, "assent", identity.clone()), answer(3, 3, 1, "raised", identity.clone())]));
        assert!(!v.contains(&3) && yes.is_empty() && no.is_empty(), "a key that answers both ways says nothing");
        let (v, yes, no) =
            keys(&base(vec![answer(2, 3, 1, "raised", identity.clone()), answer(3, 4, 1, "assent", identity.clone())]));
        assert_eq!(
            (v.contains(&3), yes, no),
            (false, set(&[4]), set(&[3])),
            "a raised answer is no voice, and is read apart"
        );
        let (v, _, _) = keys(&base(vec![answer(2, 1, 1, "assent", identity)]));
        assert_eq!(v, set(&[1, 2]), "a key that signed the row and assented is one voice");
    }
}
