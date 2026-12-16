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

mod election;
pub use election::{election_closed, ELECTION_RANKS};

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
    /// The opening of an election (act `election_open`, the Constitution's ruling of 2026-11-28): it cites the seat
    /// end it opens for ([`SeatRow::cites`], in its past) and names the newest counted changes over the room as its
    /// heads; counted by a strict majority of the members as persons at those heads, floor min(2, members). The
    /// election's id is its row id: ballots, receipts, declines and the seating name it by [`SeatRow::of`].
    ElectionOpen,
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
    /// row (CC 2.6.1.3: "An authored family's payload carries `author`"); `None` on any other row, and on a binding
    /// whose payload states none. **Required**, so an adapter cannot leave it unsaid (with a default a binding naming no
    /// author would read as one). The owner a binding names is its author, and the binding seats only where its owner
    /// statement ([`SeatRow::to`]) is the author's key or a key of the author's person read in the binding's own past
    /// (CC 2.6.1.7: "A statement's key MUST be a key of its `iss`"); with no author the binding concludes nothing
    /// ([`Seats::owner`]).
    fn author(&self) -> Option<&Self::Key>;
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
    /// [`CommunityKind::Infrastructure`] community ([`kind_of`]); any other value, or none, a community.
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
    /// (its identity type): such a key is an agent's wherever it is seated. Read too on a voice's founding row (scope
    /// `key`): an agent's voice, which seats no further key and whose room key is in no count (ruled 2026-11-30).
    /// Default `false`.
    fn agent_registration(&self) -> bool {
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
    /// A group's record: `consensus_protocol_entrenched`, or `None` where the row states none (a change that
    /// states none leaves the flag as it is). On the record in force, a change of its `consensus_protocol`, or of
    /// this flag, concludes nothing (F5); every other amendment concludes under the protocol. Default `None`.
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
    /// takedown notice, a lift the act it lifts, an election's opening ([`SeatKind::ElectionOpen`]) the seat end it
    /// opens for. Each cites one row. Default none. (A quarantine release is no citation: it names its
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
    /// A founding row that declares its community's `membership` `private` (CC 3.1.3.2): a private room, whose
    /// roster seats room keys. Read on a founding row only. Default false: a founding row with no `membership`
    /// reads public. A room is private or public by its founding row, and no record change moves it (people
    /// found a new room). A seating finality refuses there is the text's `membership_room_key_ended`.
    fn private_room(&self) -> bool {
        false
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
    /// The kind of an object, from its founding row's scope (`holder`: an accord; `self`: a self roster; `member`,
    /// `duty`, and every scope the map does not name: a community). A key object is a self roster. An object with no
    /// founding row has no kind and no act.
    pub kinds: BTreeMap<String, CommunityKind>,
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
        /// A community's acceptance of an authority: its onward trust edge, counted over its authority set
        /// ([`crate::trust_rows`]).
        Accept = "accept",
        /// A steward purge: one `takedown_notice` cosigned under the trust root's protocol, counted over the holders
        /// of the bundle in force (CC 2.4.1.1, CC 3.3.2).
        Purge = "purge",
        /// The members' opening of an election for an ended duty seat (CC 4.5.13). No row is this act yet: the
        /// opening row's shape is the election's.
        ElectionOpen = "election_open",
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

/// The act a lift cites: a duty holder's lone act, or a lone removal (an unseat).
fn lifted<'r, R: SeatRow + 'r>(r: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>) -> Option<&'r R> {
    cited(r, get, &|q: &R| lone_act_duty(q.seat_kind()).is_some() || q.seat_kind() == SeatKind::Unseat)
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
                    && lifted(r, get)
                        .is_some_and(|c| lone_act_duty(c.seat_kind()).is_some() && c.obj().as_ref() == Some(&obj))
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
                Obj::Row(i) => get(i).map_or(Vec::new(), |g| g.duties().iter().map(|d| d.as_ref()).collect()),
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
            // and its dissolution. No duty seat, no moderator, no agent (F4)
            match sc? {
                "record" if offer => {
                    Some((if r.dissolves() { Act::Dissolve } else { Act::RecordChange }, ScopeClass::Record, kind))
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
    fs.iter().filter(|f| f.body == Some(door)).any(|f| count_under(p, law, spec, cache, f, void))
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
    let widening = act == Act::Admit
        && matches!(sc, ScopeClass::Member | ScopeClass::Agent)
        && kind == CommunityKind::Community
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

/// Whether change `r` of the record is allowed by its entrenchment (F5, the one place it is read): on a record in
/// force ([`protocol_record`]) carrying [`SeatRow::protocol_entrenched`], a change stating another protocol, or one
/// stating a protocol without the flag (a change of the flag), concludes nothing; a change that states no protocol (a
/// rename, a role, metadata) is allowed. A record not entrenched allows every change.
fn entrenchment_allows<R: SeatRow, S: CutSpec<R>>(law: &SeatLaw, spec: &S, p: &Past<'_, '_, R>, r: &R) -> bool {
    let Some(obj) = r.obj() else { return true };
    let Some(rec) = protocol_record(p, law, spec, &obj) else { return true };
    if rec.protocol_entrenched() != Some(true) {
        return true;
    }
    if kind_of(law, &|i| p.get(i), &obj) == Some(CommunityKind::Infrastructure) {
        // an infrastructure record's entrenchment means no WEAKENING (CC 3.2): its basis stays `founders`, the flag
        // stays, and M is never lowered (the count checks M against the present one, with the founders it reads)
        if r.admission_quorum_basis().is_some_and(|b| b.as_ref() != "founders") {
            return false;
        }
        return r.consensus_protocol().is_none() || r.protocol_entrenched() == Some(true);
    }
    let Some(w) = r.consensus_protocol() else { return r.protocol_entrenched() != Some(false) };
    // under `weighted`, the weights and threshold are the protocol: restating either is a change of it
    let set = |q: &R| q.weights().iter().map(|(k, n)| (k.clone(), *n)).collect::<BTreeSet<_>>();
    let weighted =
        rec.consensus_protocol().and_then(|x| RoomProtocol::parse(x.as_ref())) == Some(RoomProtocol::Weighted);
    if weighted && (r.need() != rec.need() || set(r) != set(rec)) {
        return false;
    }
    rec.consensus_protocol().map(|x| x.as_ref()) == Some(w.as_ref()) && r.protocol_entrenched() == Some(true)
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
}

impl<R: SeatRow> crate::standing::StandingRow for StandsOn<'_, R> {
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
/// `acceptance_other_binding`, or a seat-grant reason. With no root read it seats nothing (`no_root_read`).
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
        })
        .collect();
    seen.push(StandsOn { row: r, kind: Kind::Acceptance, on: None, node: None, owner: None });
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
        ends_of(by, g.row(e))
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
                // only the holder that withheld releases it: another holder's release does nothing
                if w.signer() != r.signer() {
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
    community(&by, &obj)
        && signers(r).len() == 1
        && members_at_with(p, law, spec, &obj, heads, duty, None).contains(r.signer())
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

/// Whether a `reconsideration` row (`p.row()`) concludes: one `review` holder's signature at the newest counted
/// changes in its past, naming a takedown notice in its past (CC 4.5.5).
fn reconsideration_rule<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let takedown = |q: &R| q.seat_kind() == SeatKind::TakedownNotice;
    let Some(t) = cited(r, &|i: &R::Id| p.get(i), &takedown) else { return false };
    let Some(obj) = t.obj() else { return false };
    // no act is reversed by its own target: the content's author never reconsiders its takedown
    if act_targets(t, &|i: &R::Id| p.get(i)).contains(r.signer()) {
        return false;
    }
    let heads = r.head();
    let is = |w: Option<&R::Word>, xs: &[&str]| w.is_some_and(|w| xs.contains(&w.as_ref()));
    t.seat_kind() == SeatKind::TakedownNotice
        && is(r.family_param(), &["new_evidence", "procedural_error", "quorum_compromise"])
        && is(r.outcome(), &["reversed", "partial", "upheld"])
        && !heads.is_empty()
        && !newer_head_in_past(p, law, &obj, heads, &signers(r))
        && members_at_with(p, law, spec, &obj, heads, "review", None).contains(r.signer())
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
    let g = &c.g;
    let Some(i) = g.idx(act) else { return false };
    if !c.concluded(i) {
        return false;
    }
    let r = g.row(i);
    let Some(duty) = lone_act_duty(r.seat_kind()) else { return true };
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
        if needs_countersign(&p, law, spec) && !decided_over(g, c.cs(), &p, law, spec) {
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
            if end_never_revived(c, &by, i, duty, &counts) {
                return false;
            }
        } else if !removal_in_force(
            c,
            i,
            law,
            spec,
            &by,
            &unseats,
            &now,
            &cache,
            &BTreeSet::new(),
            &BTreeSet::new(),
            duty,
        ) {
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

/// The newest versions of `obj`'s record among `p`'s rows (its counted changes of scope `record`), or its founding
/// row where there is none. Each version is a whole record.
fn record_versions<'a, R: SeatRow, S: CutSpec<R>>(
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
    decided_over(g, &rows, &pq, law, spec)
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
        Obj::Row(i) => c.g.idx(i).is_some_and(|x| {
            c.g.row(x).duties().iter().any(|d| d.as_ref() == head && d.as_ref() != "member" && d.as_ref() != AGENT)
        }),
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
pub(crate) fn deciding_growth<R: SeatRow>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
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
    // its deciding voices: not the seated keys' own yes
    let own = |x: &R| -> BTreeSet<R::Key> { signers(x).into_iter().filter(|k| !x.to().contains(k)).collect() };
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
        if ends_of(&by, c.g.row(e)).iter().any(|(_, _, ob)| ob.as_ref() == Some(o)) {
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
    let r = g.row(q);
    let lone = r.seat_kind() == SeatKind::Offer && matches!(r.conf(), Some(Conf::Own) | Some(Conf::Seat));
    let counted = r.seat_kind() == SeatKind::Offer && r.conf() == Some(Conf::Group) && !r.head().is_empty();
    let mut growth = if counted { deciding_growth(c, law, q, o, void) } else { concurrent_growth(c, law, q, o, void) };
    // and an act from BEHIND its signers' own later counted change the reader holds (its heads strictly in that
    // change's past, it not in it, one of its deciding voices among the change's signers, no change of the record):
    // re-counted at the newest counted changes, whatever that change confers (the Constitution's batch ruling; r99)
    {
        let mine: BTreeSet<R::Key> = signers(r).into_iter().filter(|k| !r.to().contains(k)).collect();
        let room = match o {
            Obj::Row(i) => g.idx(i).map(|x| g.row(x).duties().iter().map(|d| d.as_ref()).collect::<Vec<&str>>()),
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
            // (the named changes are read only where the row is not on the room by its own object, or states no head:
            // a row of another room is rejected by the cheap tests first, and the answer is the same)
            let named = || -> Vec<usize> {
                xr.names()
                    .iter()
                    .filter_map(|n| g.idx(n))
                    .filter(|&n| change(law, g.row(n), o, room.as_deref()))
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
    let idx: Vec<usize> = with_growth_ends(c, q, o, void, with_growth(c, q, &growth))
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
    let sub = Graph::new(rows.iter().map(|&j| g.row(j)));
    let with = Concluded::with(sub, Some(rows.iter().map(|&j| c.concluded(j) || j == q).collect()));
    let last = with.g.len() - 1;
    let pp: Vec<usize> = with.cs().iter().copied().filter(|&j| j != last).collect();
    let past = Past::new(&with.g, last, &pp);
    // a fresh reading state, carrying the re-counts' gate memo of the builds above
    let mut local = MembersAt::<R>::default();
    if let Some(c) = cache {
        local.regates = Rc::clone(&c.regates);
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
    Persons::over(&rows, law, spec, Some(obj), kv_of::<R, _>(spec))
}

/// Key `k` is one of the officers' keys, by person: a key of the deciding `seats`, or another live key of an
/// officer's person (its own device). The person is read over the act's own past, as every count reads it: a verdict
/// for a presented row is fixed by its past, so a binding concurrent with the act, or written after it, does not make
/// an outside voice the officer's own (the unlinked-keys residual, stated once).
fn officer_key<R: SeatRow>(pp: &Persons<'_, R>, seats: &BTreeSet<R::Key>, k: &R::Key) -> bool {
    if seats.contains(k) {
        return true;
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
    decided_over(g, &rows, &pu, law, spec)
}

/// The eligible outside voices on act `pu.row()`'s OWN row (the Constitution's G15: a countersign is the outside key's
/// voice on the act, its own statement over the act's row, not a separate row naming it), read over the act's own
/// past `pu`: its signers outside its deciding seat that are the designated official of the record in force there,
/// or a review holder of the body the record's `overseen_by` names, at the newest counted changes over it there.
/// The seat is read by person ([`officer_key`]).
fn countersigners<R: SeatRow, S: CutSpec<R>>(pu: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Key> {
    let u = pu.row();
    let Some(obj) = act_obj(u) else { return BTreeSet::new() };
    let seats = deciding_seats(pu, law, spec, &obj, &act_heads(pu, law, &obj));
    // outside the seat by person: another key of the officer's own person is the officer
    let pp = officers(pu, law, spec, &obj);
    let outside: Vec<R::Key> = signers(u).into_iter().filter(|k| !officer_key(&pp, &seats, k)).collect();
    if outside.is_empty() {
        return BTreeSet::new();
    }
    let off = record_value(pu, law, spec, &obj, |v: &R| v.official());
    let overseers: BTreeSet<R::Key> = match record_value(pu, law, spec, &obj, |v: &R| v.overseen_by()) {
        Some(b) if pu.get(b).is_some() => {
            let body = Obj::Row(b.clone());
            members_at_with(pu, law, spec, &body, &act_heads_over(pu, law, &body), "review", None)
        }
        _ => BTreeSet::new(),
    };
    outside.into_iter().filter(|k| off == Some(k) || overseers.contains(k)).collect()
}

/// The newest counted changes over `obj` among `p`'s rows, or its founding row where there is none.
fn act_heads_over<R: SeatRow>(p: &Past<'_, '_, R>, law: &SeatLaw, obj: &ObjOf<R>) -> Vec<R::Id> {
    let room = room_in(p, obj);
    let chs: Vec<&R> = p.rows().filter(|q| change(law, *q, obj, room.as_deref())).collect();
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
) -> bool {
    let u = pu.row();
    let Some(obj) = act_obj(u) else { return false };
    let off = record_value(pu, law, spec, &obj, |v: &R| v.official()).cloned();
    let body = record_value(pu, law, spec, &obj, |v: &R| v.overseen_by()).map(|b| Obj::Row(b.clone()));
    let ui = g.idx(u.id());
    countersigners(pu, law, spec).iter().any(|k| {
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
        // whatever its size (CC 4.5.13): a counted removal takes two voices besides the member it removes (a family
        // has no floor)
        floor: if r.seat_kind() == SeatKind::Unseat && !family { community_floor(law) } else { 0 },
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
}

/// Up to how many keys an offer seats before [`Seats::new`] reads its signers as a set.
const SIGNERS_SCANNED: usize = 8;

/// Whether `k` signed row `r`: its signer or one of its cosigners (`signers(r).contains(k)`, with no set).
fn signed_by<R: SeatRow>(r: &R, k: &R::Key) -> bool {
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
fn founding<R: SeatRow>(o: &R) -> bool {
    o.obj() == Some(Obj::Row(o.id().clone()))
}

/// The scope of a seat the walk holds: a word a row carries, or `moderate`, which the lone signer of a founding
/// record holds whatever the record carries ([`SeatRow::word`] makes it when a seat is read out).
#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Sc<'a, W> {
    /// A word of a row.
    Row(&'a W),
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
            Sc::Moderate => "moderate",
        }
    }
}

/// A founding record one person signs with no `duty_holders` map (CC 4.5.4): a community's founding row (scope
/// `member`) whose `to` is one key, signed by that key and by no other. The older presentation, a lone
/// founder's row of scope `duty`, is read as before.
fn lone_founding<R: SeatRow>(o: &R) -> bool {
    // a family holds no duty seat (F4)
    founding(o)
        && o.group_kind().is_none_or(|k| k.as_ref() != "family")
        && o.duty_holders().is_empty()
        && o.scope().map(|s| s.as_ref()) == Some("member")
        && o.to().len() == 1
        && *o.signer() == o.to()[0]
        && o.cosigners().iter().all(|c| c == o.signer())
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
                .filter(|d| *d != own && d.as_ref() != "moderate" && !roster_word(d.as_ref()))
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
fn duty_seat<R: SeatRow>(law: &SeatLaw, by: &BTreeMap<&R::Id, &R>, o: &R) -> bool {
    let Some(obj) = o.obj() else { return false };
    let Some(g) = row_of(by, &obj) else { return false };
    if g.id() == o.id() || !duty_room(by, &obj) {
        return false;
    }
    o.scope().is_none_or(|s| !law.roster_seats.iter().any(|x| x == s.as_ref()))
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
fn consented<R: SeatRow>(by: &BTreeMap<&R::Id, &R>, t: &R, k: &R::Key, before: &dyn Fn(&R) -> bool) -> bool {
    signed_by(t, k)
        || by.values().any(|a| {
            a.seat_kind() == SeatKind::Accept
                && a.signer() == k
                && before(*a)
                && (a.of() == Some(t.id())
                    || (a.of().is_none()
                        && t.names().contains(a.id())
                        && a.scope() == t.scope()
                        && a.obj().is_none_or(|x| Some(x) == t.obj())))
        })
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
    let k = w.signer();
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
    if t.seat_kind() != SeatKind::Offer || !t.to().contains(k) || !consented(by, t, k, before) {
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
    if w.seat_kind() != SeatKind::Withdraw || w.target().is_some() || !w.resigns() {
        return Vec::new();
    }
    let Some(obj) = w.obj() else { return Vec::new() };
    let k = w.signer();
    by.values()
        .copied()
        .filter(|o| {
            o.seat_kind() == SeatKind::Offer
                && o.obj().as_ref() == Some(&obj)
                && o.scope().is_some_and(|s| s.as_ref() == "member" || s.as_ref() == AGENT)
                && o.to().contains(k)
                && w.head().iter().any(|h| h == o.id() || in_past(o.id(), h))
                && consented(by, o, k, &|a: &R| in_past(a.id(), w.id()))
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
    let stands = ["member", AGENT]
        .into_iter()
        .any(|sc| members_at_with(p, law, spec, &room, r.head(), sc, cache).contains(r.signer()));
    stands && !resigned_stays(by, &|a, b| p.past(a, b), r).is_empty()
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

fn declared<'a, R: SeatRow>(by: &BTreeMap<&R::Id, &'a R>, obj: &ObjOf<R>) -> Vec<&'a str> {
    let Some(g) = row_of(by, obj) else { return Vec::new() };
    // `moderate` is "a duty every community's record declares" (CC 4.5.4), whatever the law's own list names: the
    // one-founder room's founder holds it, and holds it as a duty
    let every = community(by, obj).then_some("moderate");
    every.into_iter().chain(g.duties().iter().map(|d| d.as_ref()).filter(|d| !roster_word(d))).collect()
}

/// A roster scope (a member's, an agent's): never a duty a record declares, so a record's entry naming one is
/// ignored.
fn roster_word(d: &str) -> bool {
    d == "member" || d == AGENT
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
    /// The rows the person-registration gate of the owner reading is read over, where the reader holds more than the
    /// set read ([`owner_at_rows`], T1 clarification, 2026-12-04): `None` reads it over `c`. Only that a registration
    /// is HELD is read there; every end stays in `c`.
    gate: Option<Vec<&'a R>>,
    /// Per live seat, whether it is a duty seat proper ([`duty_held`]): such a seat follows the folded roster.
    duty: Vec<bool>,
    /// [`Seats::tips`] and [`Seats::tips_common`] by object (and scope), kept once asked: the seats are fixed
    /// when built, and no reader enters either (the reader's line is in `stale`).
    tips_memo: RefCell<BTreeMap<ObjOf<R>, Vec<usize>>>,
    common_memo: CommonMemo<R>,
    fold_memo: CommonMemo<R>,
}

impl<'c, 'a, R: SeatRow, S: CutSpec<R>> Seats<'c, 'a, R, S> {
    /// Walk the live seats.
    pub fn new(c: &'c Concluded<'a, R>, law: &'c SeatLaw, spec: &'c S, own: Option<&R::Key>) -> Self {
        Self::build_r(c, law, spec, own, None, None, None, true)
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
        Self::build_r(c, law, spec, Some(own), None, None, Some(reader), true)
    }

    /// [`Seats::new`], with the lone removals out of force given (`drop`) instead of judged over `c`: a reading
    /// of one line of a larger set, or (`Some` of none) of the set with every removal taken as made. `cache`:
    /// the members at a head, kept for every build below this one (the heads' pasts are the same in each), so a
    /// chain of lone removals is read in polynomial time.
    fn build(
        c: &'c Concluded<'a, R>,
        law: &'c SeatLaw,
        spec: &'c S,
        own: Option<&R::Key>,
        drop: Option<&BTreeSet<R::Id>>,
        cache: Option<&MembersAt<R>>,
    ) -> Self {
        Self::build_r(c, law, spec, own, drop, cache, None, false)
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
    ) -> Self {
        // the reader's line is read before the cut: a counted act void for this reader (behind its line, or built
        // on such an act, every row taken as counting) cuts nothing for it (CC 2.7.8). A counted row the reader
        // signed acknowledges the changes in its past but those void for it ([`ack_void`]), and, over the rows
        // concluded for the reader, those void for the reader
        // an election's seating sits on the line by the heads it names, as any roster change
        let except = |a: usize| -> BTreeSet<usize> { ack_void(c, law, spec, a, reader) };
        let mut behind = if own.is_some() {
            line::void_except(c, &SeatLine, own, |_| true, |_| false, &except)
        } else {
            BTreeSet::new()
        };
        // a reader's roster reads S'' over the rows it holds: a change self-forked there cuts nothing and seats
        // nothing (a void change neither adds nor removes members); the readings of a line inside the kernel do not
        if roster {
            behind.extend(roster_void(c, law, spec, reader));
        }
        let cut = Cut::new_without(c, spec, &behind);
        let g = &c.g;
        let by: BTreeMap<&'a R::Id, &'a R> = g.rows().iter().map(|r| (r.id(), *r)).collect();
        let cs = c.cs();
        // the concluded withdrawals by the row they withdraw, and the concluded acceptances by their signer
        let mut wd: BTreeMap<&R::Id, Vec<&R>> = BTreeMap::new();
        let mut acc: BTreeMap<&R::Key, Vec<usize>> = BTreeMap::new();
        // the holders' own ends of a stay as a member: (withdrawal, key, community)
        let mut left: Vec<(usize, &R::Key, ObjOf<R>)> = Vec::new();
        // one view of a seat end (r104): a lay-down behind the reader's line ends no seat in its roster, as it is no
        // vacancy for its elections ([`reader_ends`], the one function both read); the holder keeps the seat for it
        let re0: BTreeSet<R::Id> = match own {
            Some(k) if roster => reader_ends(c, law, spec, k, reader),
            _ => BTreeSet::new(),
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
                    for t in resigned_stays(&by, &in_past, r) {
                        wd.entry(t.id()).or_default().push(r);
                    }
                    if let Some(room) = stay_end(law, &by, r, &|a| c.concluded_id(a.id()) && g.id_in_past(a.id(), i)) {
                        left.push((i, r.signer(), room));
                    }
                }
                SeatKind::Accept => acc.entry(r.signer()).or_default().push(i),
                _ => {}
            }
        }
        let none: Vec<&R> = Vec::new();
        let wd_of = |id: &R::Id| wd.get(id).unwrap_or(&none);
        let ended = |row: &R| !wd_of(row.id()).is_empty();
        let eq = |o: &R| duty_seat(law, &by, o);
        // the election (C4, C5): the seatings that do not stand, and per seating its twins (the seatings over its
        // set of its election: one seat, so its holder's withdrawal of any of them ends it)
        let local_e = MembersAt::<R>::default();
        let elections = cs.iter().any(|&i| election::is_election(law, g.row(i)));
        // for a reader, the seat ends behind its line are no vacancy ends ([`reader_ends`])
        if let (true, Some(k)) = (elections, own) {
            *local_e.rends.borrow_mut() = if roster { re0.clone() } else { reader_ends(c, law, spec, k, reader) };
        }
        let memo_e = if own.is_some() { &local_e } else { cache.unwrap_or(&local_e) };
        let ecx = election::Ctx { c, law, spec, memo: memo_e };
        let twins = if elections { ecx.twins() } else { BTreeMap::new() };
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
            let own = |w: &&R| {
                w.target().is_none_or(|t| t == o.id()) // (a resignation names none: it is in `wd` under what it ends)
                    // an owner-binding is ended only by a voice of it: a cosigner presented beside them ends nothing
                    && (!binding_row(o) || binding_voice(law, spec, o, w, &|| past_rows(c, w)))
                    && (w.signer() == k || (!o.to().contains(w.signer()) && o.conf() != Some(Conf::Group) && !eq(o)))
                    && w.scope().is_none_or(|ws| ws.as_ref() == sc.s())
            };
            // the holder's withdrawal of a twin seating ends this one
            let twin = |t: &&R::Id| wd_of(t).iter().any(|w| w.signer() == k && o.to().contains(w.signer()));
            wd_of(o.id()).iter().any(own) || twin_ids.get(o.id()).unwrap_or(&none_ids).iter().any(twin)
        };
        // the changes void in the first pass and the roster's S'' void cut nothing (`cut` is built without them),
        // and still count for the line's settle: a change built on a void one is in the roster's void unless S''
        // rescues it, and a rescued one counts (the reference's checkpoint.settle exempts the rescued)
        let mut stale = line::void_except(c, &SeatLine, own, |i| cut.counts(i), |_| false, &except);
        stale.extend(behind.iter().copied());
        // two concurrent widenings spending one acceptance are contested: neither seats its key (CC 3.1.3.2 (5))
        let pairs = contested_pairs(c, &|m| stale.contains(&m) || !cut.counts(m));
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
        let beaten = if elections { ecx.beaten(&stale) } else { BTreeSet::new() };
        // a self roster's counted change stands at this reading only where its count is met over the rows of the reading,
        // the answers among them ([`quorum_standing`], CC 3.3.6.4: "a strict majority of the roster approving gives
        // landed at once"); one that does not seats nothing and cuts nothing, and a row built on it is void with it
        let pend: Vec<usize> = cs
            .iter()
            .copied()
            .filter(|&i| {
                self_roster_change(g.row(i))
                    && !stale.contains(&i)
                    && quorum_over(g, cs, law, spec, i, cache) != Quorum::Landed
            })
            .collect();
        if !pend.is_empty() {
            let built: Vec<usize> = cs.iter().copied().filter(|&x| pend.iter().any(|&q| g.in_past(q, x))).collect();
            stale.extend(pend);
            stale.extend(built);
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
            decided_over(g, &rows, &pu, law, spec)
        };
        let unseats: Vec<(usize, Option<ObjOf<R>>)> = cs
            .iter()
            .copied()
            .filter(|&i| g.row(i).seat_kind() == SeatKind::Unseat && cut.counts(i) && !stale.contains(&i) && decided(i))
            .map(|i| (i, g.row(i).obj()))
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
        let local_g = MembersAt::<R>::default();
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
        let local = MembersAt::<R>::default();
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
                    .map(|i| (i, g.row(i).obj())),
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
            .chain(left.iter().map(|(w, k, room)| ((*k).clone(), *w, room.clone())))
            .collect();
        // a removal from the roster: of a member's seat, or of any seat the law names the roster's own
        let member = |s: Option<&R::Word>| {
            s.is_some_and(|x| x.as_ref() == "member" || law.roster_seats.iter().any(|r| r == x.as_ref()))
        };
        // a self roster's lone-path eviction that LANDED (its `landed` landing concluded: the window's outcome, as
        // every window) ends the target's seat as a counted eviction does: one ends reading
        let landed0: Vec<(usize, &R::Key, ObjOf<R>, &R::Word, &R::Key)> = cs
            .iter()
            .copied()
            .filter(|i| !stale.contains(i))
            .filter_map(|i| {
                let (op, says) = g.row(i).landing()?;
                if says.as_ref() != "landed" {
                    return None;
                }
                let p = *by.get(op)?;
                if !c.concluded_id(p.id()) {
                    return None;
                }
                let t = p.evicts()?;
                let o = p.obj()?;
                let sc = match &o {
                    Obj::Row(gid) => by.get(gid)?.scope()?,
                    Obj::Key(_) => return None,
                };
                Some((i, t, o, sc, p.signer()))
            })
            .collect();
        // two concurrent landed evictions of each other (each one's target the other's opener, over one roster) are
        // contested (rule 4, CC 2.7.7 rule 5): neither lands, as where both object
        let landed: Vec<(usize, &R::Key, ObjOf<R>, &R::Word)> = landed0
            .iter()
            .filter(|(i, t, o, _, s)| {
                !landed0
                    .iter()
                    .any(|(j, t2, o2, _, s2)| j != i && o2 == o && t2 == s && t == s2 && g.concurrent(*i, *j))
            })
            .map(|(i, t, o, sc, _)| (*i, *t, o.clone(), *sc))
            .collect();
        let unseated = |oi: usize, k: &R::Key, sc: Sc<'a, R::Word>| {
            if landed.iter().any(|(l, t, lo, lsc)| {
                *t == k && g.row(oi).obj().as_ref() == Some(lo) && lsc.as_ref() == sc.s() && g.in_past(oi, *l)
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
            let oo = o.obj();
            unseats.iter().any(|(u, uo)| {
                let (u, ur) = (*u, g.row(*u));
                let same = ur.to().contains(k) && *uo == oo;
                let held = same
                    && (ur.scope().map(|x| x.as_ref()) == Some(sc.s())
                        || (dutyish
                            && member(ur.scope())
                            && oo.as_ref().is_some_and(|x| holds_roster(c, law, u, k, x))));
                held && g.in_past(oi, u)
            })
        };
        // a duty seat whose offer is in the past of its holder's own end of its stay as a member is ended by it
        // and so is every seat of the key in the roster scope its end ends, whatever row seated it: an end is of the
        // key's stay in that scope, not of a row, as a counted removal's cut reaches every offer on the slot in its past
        // end `w` (a key's own end of its stay) ends `o`'s seat `sc`: the two seats are the same presence
        let same_class = |w: usize, o: &R, sc: &str| {
            let wr = g.row(w);
            // a resignation ends every member or agent seat of its signer
            if wr.target().is_none() && wr.resigns() {
                return seat_class(law, o, sc).is_some_and(|c| c == "member" || c == AGENT);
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
                *k2 == k && oo.as_ref() == Some(room) && g.in_past(oi, *w) && (duty || same_class(*w, o, sc.s()))
            })
        };
        // a key's own row on a roster seat concurrent with its own end of its stay there (neither in the other's
        // past) is no voice: its signature on the offer, or its acceptance of it (CIRISConstitution#224, ruled: the
        // rule a removed key's concurrent rows have, read for the key's own end). Other keys' rows are untouched.
        // and so is one before the end: a consent that does not have the end in its past (a standing acceptance given
        // earlier is a consent like any other)
        let own_void = |row: usize, o: &R, k: &R::Key| {
            let Some(os) = o.scope() else { return false };
            if left.is_empty() || seat_class(law, o, os.as_ref()).is_none() {
                return false;
            }
            let oo = o.obj();
            left.iter().any(|(w, k2, room)| {
                *k2 == k
                    && oo.as_ref() == Some(room)
                    && same_class(*w, o, os.as_ref())
                    && (g.concurrent(row, *w) || g.in_past(row, *w))
            })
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
        let offer_withdrawn_before = |a: usize, o: &R| {
            let lone = o.cosigners().iter().all(|c| c == o.signer());
            wd_of(o.id()).iter().any(|w| {
                signed_by(o, w.signer())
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
                return !own_void(oi, o, k);
            }
            // a node's seat over an infrastructure community stands on the founders' count alone (a node has no
            // agency): by its scope and the object's kind; every other seat needs the seated key's own acceptance
            if o.conf() == Some(Conf::Group)
                && o.scope().is_some_and(|x| x.as_ref() == NODE)
                && o.obj().is_some_and(|ob| kind_of(law, &by_get, &ob) == Some(CommunityKind::Infrastructure))
            {
                return true;
            }
            acc.get(k).is_some_and(|accs| {
                accs.iter().any(|&a| {
                    let ar = g.row(a);
                    if ar.seat_kind() != SeatKind::Accept || ar.signer() != k {
                        return false;
                    }
                    let paired = ar.of() == Some(o.id())
                        || (ar.of().is_none()
                            && o.names().contains(ar.id())
                            && ar.scope() == o.scope()
                            && ar.obj().is_none_or(|x| Some(x) == o.obj()));
                    paired && !ended(ar) && cut.counts(a) && !own_void(a, o, k) && !offer_withdrawn_before(a, o)
                })
            })
        };
        // a roster merge states the roster outright: a member or duty seat placed in its past that it does not state
        // is ended by it
        let merges: Vec<usize> =
            cs.iter().copied().filter(|&i| g.row(i).merge() && cut.counts(i) && !stale.contains(&i)).collect();
        let merged_out = |oi: usize, k: &R::Key, sc: Sc<'a, R::Word>| {
            merges.iter().any(|&mi| {
                mi != oi && g.in_past(oi, mi) && {
                    // a merge states its member roster and nothing of any other scope: a duty seat folds (N5)
                    let m = g.row(mi);
                    sc.s() == "member" && !m.merge_members().contains(k)
                }
            })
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
                if !accepted(oi, o, k, signed) {
                    continue;
                }
                for sc in seat_scopes(o, k, signed) {
                    if !off_ended(o, k, sc) && !unseated(oi, k, sc) && !resigned(oi, k, sc) && !merged_out(oi, k, sc) {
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
                                add.push((key, sole(Root::Group(x))));
                            }
                        }
                        Some(Conf::Root) => add.push((key, sole(Root::Key(o.signer().clone())))),
                        _ if eq(o) => {
                            if let Some(x) = obj {
                                add.push((key, sole(Root::Group(x))));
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
                let agent_keys: BTreeSet<R::Key> =
                    agent_keys_of(law, c.cs().iter().map(|&q| g.row(q)), at.keys().map(|t| (t.1, t.2.s())));
                let agents: BTreeSet<(ObjOf<R>, &R::Key)> = at
                    .keys()
                    .filter(|&&(_, k, _)| agent_keys.contains(k))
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
                    if sc.s() == "owner" && owner_qualifies_in(law, &all_rows, None, &get_row, &voice_holds, k2) {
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
                    Sc::Row(w) => w.clone(),
                    Sc::Moderate => R::word("moderate"),
                };
                Some(Live { offer: oid.clone(), k: k.clone(), scope, obj: o.obj()?, depth, root, roots })
            })
            .collect();
        let mut duty: Vec<bool> =
            recs.iter().map(|r| by.get(&r.offer).is_some_and(|o| duty_held(law, &by, *o, r.scope.as_ref()))).collect();
        // a self roster's lone-path addition that LANDED seats each key that signed its opener, as a counted addition
        // does, and the same ends reading ends it (a later counted or landed eviction, with the landing in its past)
        let mut recs = recs;
        for i in cs.iter().copied().filter(|i| !stale.contains(i)) {
            let Some((op, says)) = g.row(i).landing() else { continue };
            if says.as_ref() != "landed" {
                continue;
            }
            let Some(p) = by.get(op).copied() else { continue };
            if !c.concluded_id(p.id()) {
                continue;
            }
            let Some(keys) = p.adds() else { continue };
            let Some(o) = p.obj() else { continue };
            let Some(sc) = (match &o {
                Obj::Row(gid) => by.get(gid).and_then(|f| f.scope()),
                Obj::Key(_) => None,
            }) else {
                continue;
            };
            for k in keys.iter().filter(|k| p.signer() == *k || p.cosigners().contains(*k)) {
                let ended = unseats.iter().any(|(u, uo)| {
                    let ur = g.row(*u);
                    ur.to().contains(k)
                        && uo.as_ref() == Some(&o)
                        && ur.scope().is_some_and(|x| x.as_ref() == sc.as_ref())
                        && g.in_past(i, *u)
                }) || landed
                    .iter()
                    .any(|(l, t, lo, lsc)| *t == k && *lo == o && lsc.as_ref() == sc.as_ref() && g.in_past(i, *l));
                if !ended {
                    recs.push(Live {
                        offer: g.row(i).id().clone(),
                        k: k.clone(),
                        scope: sc.clone(),
                        obj: o.clone(),
                        depth: 0,
                        root: Root::Group(o.clone()),
                        roots: BTreeSet::from([Root::Group(o.clone())]),
                    });
                    duty.push(false);
                }
            }
        }
        Seats {
            c,
            cut,
            law,
            spec,
            by,
            stale,
            beaten,
            dropped,
            ended: taken_ends,
            contested,
            recs,
            gate: None,
            duty,
            tips_memo: RefCell::default(),
            common_memo: RefCell::default(),
            fold_memo: RefCell::default(),
        }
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
        self.recs
            .iter()
            .enumerate()
            .filter(move |(i, r)| {
                r.obj == *o && self.has(r, s) && root.is_none_or(|x| r.roots.contains(x)) && self.member(*i)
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
        community(&self.by, o)
            && self.roster(o).is_empty()
            && self.c.cs().iter().any(|&i| {
                let q = g.row(i);
                stay_end(self.law, &self.by, q, &|a| self.c.concluded_id(a.id()) && g.id_in_past(a.id(), i))
                    .is_some_and(|room| room == *o)
            })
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

    /// The single holder, where the seat is single-valued (an owner): two live holders is none.
    pub fn one(&self, s: &str, o: &ObjOf<R>) -> Option<R::Key> {
        // the one distinct key, found by reference; only the answer is copied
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
    pub fn owner(&self, node: &R::Key) -> Option<R::Key> {
        crate::ops::one(self.owner_rows(node).iter().map(|x| &x.0)).cloned()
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
        let o: ObjOf<R> = Obj::Key(node.clone());
        let c = self.c;
        let rebinds: Vec<usize> = c
            .cs()
            .iter()
            .copied()
            .filter(|&q| {
                let r = c.g.row(q);
                r.seat_kind() == SeatKind::Offer
                    && r.scope().is_some_and(|w| w.as_ref() == "owner")
                    && r.obj().as_ref() == Some(&o)
            })
            .collect();
        let rebound =
            |offer: &R::Id| c.g.idx(offer).is_some_and(|oi| rebinds.iter().any(|&q| q != oi && c.g.in_past(oi, q)));
        // the revocations of the node key (CC 2.4.1.1 "Who may revoke a key"): each ends the binding it names, if its
        // signer is a key of the owner's person (`owner_revoked`)
        let revokers: Vec<usize> =
            c.cs().iter().copied().filter(|&q| c.g.row(q).key_revocation() == Some(node)).collect();
        // "the owner must be a person" gates THIS reading, not the binding's conclusion (the wire binding names no
        // row, so the owner's registration is never in its past): each candidate owner is read once over the set
        let mut known: BTreeMap<R::Key, bool> = BTreeMap::new();
        let mut out = Vec::new();
        for r in self.recs.iter().filter(|r| r.obj == o && self.has(r, "owner") && !rebound(&r.offer)) {
            // the owner is the binding's author, and the binding seats only where its statement is the author's
            let Some(owner) = self.binding_author(&r.offer, &r.k) else { continue };
            if self.owner_revoked(&revokers, &owner, &r.offer) {
                continue;
            }
            let ok = *known.entry(owner.clone()).or_insert_with(|| self.owner_qualifies(&owner));
            if ok {
                out.push((owner, r.offer.clone()));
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
    fn binding_author(&self, offer: &R::Id, kid: &R::Key) -> Option<R::Key> {
        let c = self.c;
        let o = *self.by.get(offer)?;
        let a = o.author()?;
        let oi = c.g.idx(offer)?;
        let rows: Vec<&R> =
            c.cs().iter().copied().filter(|&p| p == oi || c.g.in_past(p, oi)).map(|p| c.g.row(p)).collect();
        let pp = Persons::over(&rows, self.law, self.spec, None, kv_of::<R, _>(self.spec));
        if pp.voice(kid).as_ref() != Some(a) {
            return None;
        }
        Some(a.clone())
    }

    /// Whether the owner `owner`'s binding `offer` is ended by one of `revokers` (the node key's revocations, as rows of
    /// the set read): the revocation names `offer` in its `refs.head`, and its signer is `owner` or a key of `owner`'s
    /// person read in the revocation's OWN past (the same voice, [`Persons::voice`]). It ends that binding only (CC
    /// 2.4.1.1 "Who may revoke a key", #114); any other signer concludes nothing here (the signer table's
    /// `key_revocation_no_standing`). `seat.owner_revoked`.
    fn owner_revoked(&self, revokers: &[usize], owner: &R::Key, offer: &R::Id) -> bool {
        let c = self.c;
        revokers.iter().any(|&q| {
            let qr = c.g.row(q);
            if !qr.head().contains(offer) {
                return false;
            }
            if qr.signer() == owner {
                return true;
            }
            let rows: Vec<&R> =
                c.cs().iter().copied().filter(|&p| p == q || c.g.in_past(p, q)).map(|p| c.g.row(p)).collect();
            let pp = Persons::over(&rows, self.law, self.spec, None, kv_of::<R, _>(self.spec));
            let v = pp.voice(qr.signer());
            v.is_some() && v == pp.voice(owner)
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
    fn owner_qualifies(&self, owner: &R::Key) -> bool {
        let g = &self.c.g;
        let rows: Vec<&'a R> = self.c.cs().iter().map(|&q| g.row(q)).collect();
        let get = |i: &R::Id| self.by.get(i).copied();
        let gate: Option<&[&'a R]> = self.gate.as_deref();
        owner_qualifies_in(self.law, &rows, gate, &get, &|obj, sc, k| self.holders(sc, obj, None).contains(k), owner)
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
            let g = &self.c.g;
            let agent_key = agent_keys_of(
                self.law,
                self.c.cs().iter().map(|&q| g.row(q)),
                self.recs.iter().map(|r| (&r.k, r.scope.as_ref())),
            )
            .contains(k);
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
        if let Some(t) = self.tips_memo.borrow().get(o) {
            return t.clone();
        }
        let t = self.tips_of(o);
        self.tips_memo.borrow_mut().insert(o.clone(), t.clone());
        t
    }

    fn tips_of(&self, o: &ObjOf<R>) -> Vec<usize> {
        let g = &self.c.g;
        let acts: Vec<usize> = self
            .c
            .cs()
            .iter()
            .copied()
            .filter(|&i| {
                let r = g.row(i);
                matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
                    && r.obj().as_ref() == Some(o)
                    && (r.conf() == Some(Conf::Group) || Obj::Row(r.id().clone()) == *o)
                    && self.cut.counts(i)
                    && !self.stale.contains(&i)
                    && !self.beaten.contains(&i)
            })
            .collect();
        g.frontier(&acts)
    }

    /// With several tips, the keys holding `s` over `o` common to all of them; `None` with one tip or none.
    pub fn tips_common(&self, s: &str, o: &ObjOf<R>) -> Option<BTreeSet<R::Key>> {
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
        let mut ids: Vec<usize> = self.c.cs().iter().copied().filter(|&q| q == t || g.in_past(q, t)).collect();
        let rows: Vec<&R> = self.c.cs().iter().map(|&q| g.row(q)).collect();
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
        let at = |q: &R| g.idx(q.id()).is_some_and(|i| i == t || g.in_past(i, t));
        let in_past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
            (Some(a), Some(b)) => g.in_past(a, b),
            _ => false,
        };
        ids.extend(completing(&rows, self.law, &by, o, &at, &in_past).iter().filter_map(|q| g.idx(q.id())));
        ids.sort_unstable();
        ids
    }
    fn line_seats(&self, ids: &[usize], s: &str, o: &ObjOf<R>) -> BTreeMap<R::Key, BTreeSet<R::Id>> {
        let g = &self.c.g;
        let sc = Concluded::with(Graph::new(ids.iter().map(|&q| g.row(q))), None);
        let q = Seats::build(&sc, self.law, self.spec, None, Some(&self.dropped), None);
        let mut seated: BTreeMap<R::Key, BTreeSet<R::Id>> = BTreeMap::new();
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
    /// * Tips that differ in protocol or policy ([`SeatRow::regime`]) do not fold: the answer is then the keys
    ///   common to them ([`Seats::tips_common`]).
    pub fn tips_fold(&self, s: &str, o: &ObjOf<R>) -> Option<BTreeSet<R::Key>> {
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
        let regimes: BTreeSet<(Option<&R::Word>, Option<usize>)> = tp
            .iter()
            .map(|&t| {
                let own = founders(t).then_some(t);
                if self.law.acts.is_none() {
                    return (g.row(t).regime(), own);
                }
                // a tip that is itself a change of the record's protocol is under its NEW protocol, so tips on either
                // side of the change are two regimes and wait (the text's wait rule, the ruling of 2026-11-27)
                if is_amendment(g.row(t), o) {
                    return (g.row(t).consensus_protocol(), own);
                }
                let anc: Vec<usize> = in_past_of(g, self.c.cs().iter().copied(), t);
                let pt = Past::new(g, t, &anc);
                (protocol_of(&pt, self.law, self.spec, o), own)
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
                    .filter(|r| r.seat_kind() == SeatKind::Offer && r.obj().as_ref() == Some(o))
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
                    return seated.contains(r.signer()) || !union.contains(r.signer());
                }
                let anc: Vec<usize> = in_past_of(g, self.c.cs().iter().copied(), i);
                let p = Past::new(g, i, &anc);
                let Some(obj) = r.obj() else { return false };
                let over = obj; // H2: a counted row is counted over its own object
                let counted = r.counted().map(|c| c.as_ref()).unwrap_or("member");
                let ok = if over == *o && counted == s { Some(seated.clone()) } else { self.tips_fold(counted, &over) };
                let mut mem = count_members_with(&p, self.law, self.spec, Some(&members));
                if let Some(ok) = ok {
                    mem.retain(|m| ok.contains(m));
                }
                let Ok(fs) = policy_in_force(self.law, self.spec, &p, r) else { return false };
                // joined policies are a change of the record's, which seats no key
                let [f] = fs.as_slice() else { return true };
                let pol = f.pol;
                // a re-seating's voices (its act the lift) are the objections it names, counted over the members
                // the fold seats
                let (apart, v) = if is_lift(self.law, &|i| p.get(i), r, pol) {
                    let Some((author, v)) = lift_voices_with(&p, self.law, self.spec, Some(&members)) else {
                        return false;
                    };
                    // the base: the persons at both the removal's head and the lift's own heads ([`lift_base`]);
                    // the removal's author apart by person (the key removed is an agent's: in no count)
                    let base = lift_base(&p, self.law, self.spec, &over, Some(&members));
                    mem.retain(|m| base.contains(m));
                    (alloc::vec![author], v)
                } else {
                    (Vec::new(), voices_with(r, &p, self.spec))
                };
                if pol == Some(Policy::DutyConfer) && mem.len() < 2 && lone_offer_stands(self.law, &p, r, &mem) {
                    return false;
                }
                match pol {
                    Some(Policy::Ranked) => true, // an election's ballots are read by the seat rule alone
                    _ => {
                        // the threshold and the weights in force (the record's under the room's protocol)
                        let wr: &R = f.weights.unwrap_or(r);
                        let rows: Vec<&R> = p.rows().collect();
                        let pp = Persons::over(&rows, self.law, self.spec, r.obj().as_ref(), kv_of::<R, _>(self.spec));
                        let (mem, v) = pp.count(&mem, &v, None, &apart);
                        count_of(pol, true, r.to(), &mem, &v, f.need, |x| {
                            wr.weights().iter().find(|(w, _)| w == x).map_or(0, |(_, n)| *n)
                        })
                    }
                }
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
            let sc = Concluded::with(Graph::new(sub), None);
            let q = Seats::build(&sc, self.law, self.spec, None, Some(&self.dropped), None);
            let m: BTreeSet<R::Key> =
                q.recs.iter().filter(|r| r.obj == *o && q.has(r, s)).map(|r| r.k.clone()).collect();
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
    let sc = concluded_over(rows);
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
    for k in left_in_past(&p, &obj, "member") {
        mem.remove(&k);
    }
    // the room less the remover by person, in the base as in the voices (R5: one rule for a count that judges one
    // member's act, as the overturn and the lift)
    let rows: Vec<&R> = p.rows().collect();
    let pp = Persons::over_in(&rows, law, spec, Some(&obj), kv_of::<R, _>(spec), Some(cache));
    let (mem, v) = pp.count(&mem, &voices_with(qr, &p, spec), None, &[xr.signer().clone()]);
    let yes = v.iter().filter(|k| mem.contains(*k)).count();
    // the members' check of one member's act, whatever policy or need the row states
    room_count(yes, mem.len())
}

/// The members' check of one member's act (the overturn's lift, the count's receipt of a lone removal): more than
/// half of the base, never fewer than two voices. Whatever policy or need a row states, these counts are read by
/// this rule alone.
fn room_count(yes: usize, base: usize) -> bool {
    2 * yes > base && yes >= 2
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
    // that shares the cache (each build below a build asks it of every lone removal again)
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
    if acts.is_empty() {
        return BTreeSet::new();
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
        let excl: BTreeSet<usize> = out.iter().map(|&j| acts[j]).collect();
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
    decided.into_iter().filter(|(_, v)| !*v).map(|(x, _)| g.row(x).id().clone()).collect()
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
    let m = xr.signer();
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
    for h in xr.head() {
        let Some(hi) = g.idx(h) else { continue };
        let at = |q: usize| q == hi || g.in_past(q, hi);
        let at_row = |q: &R| g.idx(q.id()).is_some_and(at);
        let acc: Vec<usize> =
            completing(&px_rows, law, by, &obj, &at_row, &in_past).iter().filter_map(|q| g.idx(q.id())).collect();
        // read once per (head, acceptances, object, remover) for every build that shares the cache: the build of a
        // head's past holds lone removals of its own, each read here in turn, and unkept that is a doubling per row
        let mut acc_ids: Vec<R::Id> = acc
            .iter()
            .copied()
            .chain(px.iter().copied().filter(|&q| g.row(q).seat_kind() == SeatKind::Withdraw))
            .map(|a| g.row(a).id().clone())
            .collect();
        acc_ids.sort();
        let key = (h.clone(), acc_ids, obj.clone(), m.clone());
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
                let sc = Concluded::with(Graph::new(sub), None);
                let q = Seats::build(&sc, law, spec, None, None, Some(cache));
                let st: BTreeSet<SeatOf<R>> = q
                    .recs
                    .iter()
                    .filter(|r| r.k == *m && r.obj == obj && q.has(r, scope))
                    .map(|r| (r.offer.clone(), r.scope.clone()))
                    .collect();
                let v = (st, q.holders("duty", &obj, None), q.holders(AGENT, &obj, None));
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
    duty.remove(m);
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
            if !duty.contains(qr.signer()) {
                return None;
            }
            // a single key's receipt by the end rule, through the key view
            if spec.key_view().is_some_and(|kv| !kv.counts(qr.id(), qr.signer())) {
                return None;
            }
            let cut = unseats.iter().any(|(u, uo)| {
                g.row(*u).to().contains(qr.signer())
                    && uo.as_ref() == Some(&obj)
                    && !not_ends.contains(u)
                    && !g.in_past(q, *u)
                    && holds_roster(c, law, *u, qr.signer(), &obj)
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
            && (wr.signer() == m
                || (!t.to().contains(wr.signer()) && t.conf() != Some(Conf::Group) && !duty_seat(law, by, *t)));
        let accept_end = t.seat_kind() == SeatKind::Accept
            && t.signer() == m
            && wr.signer() == m
            && t.of().is_some_and(|o| ids.contains(o));
        let held = |a: &R| c.concluded_id(a.id()) && g.id_in_past(a.id(), w);
        let stay = wr.signer() == m && stay_end(law, by, wr, &held).as_ref() == Some(&obj) && after(w);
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

fn concluded_over<'a, R: Row>(rows: impl IntoIterator<Item = &'a R>) -> Concluded<'a, R> {
    Concluded::with(Graph::new(rows), None)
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
    c.cs().iter().copied().any(|e| {
        let er = c.g.row(e);
        er.seat_kind() == SeatKind::Unseat
            && er.obj().as_ref() == Some(g)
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

/// The rival self-roster foundings for reader `own`: of an identity's foundings held, the one the reader's line takes
/// up ([`takes_up`]) is its roster and the others are rivals for it; where the line takes up neither or both, none is
/// chosen and the reader waits. The reference is `seat.reader_rivals`.
fn reader_rivals<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    own: Option<&R::Key>,
) -> BTreeSet<R::Id> {
    let Some(own) = own else { return BTreeSet::new() };
    // the reader key's ends, read by the key view the spec carries (none: no key lane)
    let kv = spec.key_view();
    let lane = seat_lane_ends_ok(c, own);
    let ends_ok = |a: usize| match kv {
        Some(kv) => kv.counts(c.g.row(a).id(), own),
        None => lane(a),
    };
    let mut mine: BTreeMap<&R::Key, Vec<usize>> = BTreeMap::new();
    for i in c.cs().iter().copied().filter(|&i| self_founding(law, c.g.row(i))) {
        mine.entry(c.g.row(i).signer()).or_default().push(i);
    }
    let mut out = BTreeSet::new();
    for fs in mine.values().filter(|fs| fs.len() > 1) {
        let t = takes_up(c, own, fs, &ends_ok);
        if t.len() == 1 {
            out.extend(fs.iter().filter(|f| !t.contains(f)).map(|&f| c.g.row(f).id().clone()));
        }
    }
    out
}

/// Row `r` is a rival founding, or built on one: a row over it, or the acceptance or withdrawal of a row over it.
fn rival_row<R: SeatRow>(r: &R, by: &BTreeMap<&R::Id, &R>, rivals: &BTreeSet<R::Id>) -> bool {
    let hit = |q: &R| rivals.contains(q.id()) || matches!(q.obj(), Some(Obj::Row(o)) if rivals.contains(&o));
    if hit(r) {
        return true;
    }
    [r.of(), r.target()].into_iter().flatten().any(|i| by.get(i).is_some_and(|q| hit(q)))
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

/// [`agent_keys_of`] over the concluded set `c`: the keys of AI agents there (CC 4.5.13: "an agent has no vote"), the
/// seated ones read through [`Seats`]. What `withdraws::WithdrawRow::agent` is filled from.
pub fn agent_keys<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Key> {
    let seats = Seats::new(c, law, spec, None);
    agent_keys_of(law, c.cs().iter().map(|&q| c.g.row(q)), seats.recs().iter().map(|r| (&r.k, r.scope.as_ref())))
}

/// The keys an agent registration names among `rows`: a `registered` offer over a key whose
/// [`SeatRow::agent_registration`] says so. With the agent seats, THE ONE agent recognition (an agent seat over any
/// room, or an agent registration, whatever scope the key was admitted under): Seats' duty reading and the person map
/// ([`Persons`]) both read it. The room key of an agent's voice is an agent's too ([`agent_voice_founding`]: the mark
/// on the voice's founding row; ruled 2026-11-30): seated and speaking, in no count. The reference is
/// `seat.registered_agents` / `seat.agent_keys`.
fn registered_agents<'r, R: SeatRow + 'r>(law: &SeatLaw, rows: impl IntoIterator<Item = &'r R>) -> BTreeSet<R::Key> {
    let mut out = BTreeSet::new();
    for q in rows {
        if q.seat_kind() == SeatKind::Offer
            && q.scope().is_some_and(|s| s.as_ref() == "registered")
            && q.agent_registration()
        {
            if let Some(Obj::Key(k)) = q.obj() {
                out.insert(k);
            }
        } else if agent_voice_founding(law, q) {
            out.extend(q.to().iter().cloned());
        }
    }
    out
}

/// `r` is a community's founding record that no person signs: every signer an agent's key by the one recognition
/// ([`registered_agents`] over `p`, `r`'s past: an agent registration, or an agent's voice). It concludes nothing (the
/// Constitution's answer of 2026-11-30, from CC 4.5.4: `moderate` is a duty every record declares, an agent holds a
/// duty only with its owner's signature on the record, and a record leaving a declared duty unheld is refused). Ruled
/// sufficient: the owner requirement is on the duty, not the founding, so a record an agent signs beside any person
/// concludes, the agent holding no duty without its owner. The reference is `seat.agents_only_founding`.
fn agents_only_founding<R: SeatRow>(law: &SeatLaw, r: &R, p: &Past<'_, '_, R>) -> bool {
    let get = |i: &R::Id| if i == r.id() { Some(r) } else { None };
    if kind_of(law, &get, &Obj::Row(r.id().clone())) != Some(CommunityKind::Community) {
        return false;
    }
    let agents = registered_agents(law, p.rows());
    signers(r).iter().all(|k| agents.contains(k))
}

/// `g` is the founding row of an AI agent's voice: a founding row whose kind is [`CommunityKind::Voice`] and that
/// answers [`SeatRow::agent_registration`]. THE ONE reading of the mark on a voice: [`is_agent_voice`] (it seats no
/// further key) and [`registered_agents`] (its room key is in no count) both read it. The reference is
/// `seat.agent_voice_founding`.
fn agent_voice_founding<R: SeatRow>(law: &SeatLaw, g: &R) -> bool {
    let get = |i: &R::Id| if i == g.id() { Some(g) } else { None };
    g.agent_registration() && kind_of(law, &get, &Obj::Row(g.id().clone())) == Some(CommunityKind::Voice)
}

/// `g` is the founding record of a self roster: its founding scope read through [`SeatLaw::kinds`] as
/// [`CommunityKind::SelfRoster`].
fn self_founding<R: SeatRow>(law: &SeatLaw, g: &R) -> bool {
    let get = |i: &R::Id| if i == g.id() { Some(g) } else { None };
    g.seat_kind() == SeatKind::Offer && founding(g) && is_self_kind(kind_of(law, &get, &Obj::Row(g.id().clone())))
}

/// A person's own rosters: a self roster, and a voice's roster of room keys (the table's kind `voice` is the self
/// roster's door for a voice's keys), read alike by the person a key counts as.
fn is_self_kind(k: Option<CommunityKind>) -> bool {
    matches!(k, Some(CommunityKind::SelfRoster) | Some(CommunityKind::Voice))
}

/// The self rosters each key is live in over `rows` (a row's concluded past): for every key a live seat of a self
/// roster's own scope holds there (an object of kind [`CommunityKind::SelfRoster`] through [`SeatLaw::kinds`],
/// admitted by its count and not evicted), the founding rows of the rosters `keep` keeps; and the keys holding an
/// AI agent's seat there. A key that revoked itself among `rows` is in none.
#[allow(clippy::type_complexity)]
fn rosters_by_key<'r, R: SeatRow + 'r, S: CutSpec<R>>(
    rows: &[&'r R],
    law: &SeatLaw,
    spec: &S,
    keep: &dyn Fn(&ObjOf<R>, &str, &R::Key) -> bool,
) -> (BTreeMap<R::Key, Vec<&'r R>>, BTreeSet<R::Key>) {
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let get = |i: &R::Id| by.get(i).copied();
    let sc = concluded_over(rows.iter().copied());
    let seats = Seats::build(&sc, law, spec, None, None, None);
    // the one agent recognition: an agent seat over any room, or an agent registration ([`registered_agents`])
    let agents: BTreeSet<R::Key> =
        agent_keys_of(law, rows.iter().copied(), seats.recs().iter().map(|x| (&x.k, x.scope.as_ref())));
    let mut out: BTreeMap<R::Key, Vec<&'r R>> = BTreeMap::new();
    // one self roster per identity (G1, as ruled): a reader's roster for an identity is the founding its LINE takes up
    // (the rivals, and every row over them, conclude nothing for that reader: [`reader_rivals`]). Two foundings by one
    // identity still among `rows` are held by a reader whose line takes up neither or both: it waits and never picks
    let mut founded: BTreeMap<&R::Key, usize> = BTreeMap::new();
    for g in rows.iter().copied().filter(|g| self_founding(law, *g)) {
        *founded.entry(g.signer()).or_default() += 1;
    }
    for g in rows.iter().copied() {
        if g.seat_kind() != SeatKind::Offer || !founding(g) {
            continue;
        }
        if self_founding(law, g) && founded.get(g.signer()).is_some_and(|&n| n > 1) {
            continue;
        }
        let o = Obj::Row(g.id().clone());
        if !is_self_kind(kind_of(law, &get, &o)) {
            continue;
        }
        let Some(s) = g.scope() else { continue };
        for k in seats.holders(s.as_ref(), &o, None) {
            if keep(&o, s.as_ref(), &k) && !revoked_itself(rows.iter().copied(), &k) {
                let v = out.entry(k).or_default();
                if !v.iter().any(|x| x.id() == g.id()) {
                    v.push(g);
                }
            }
        }
    }
    (out, agents)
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
/// A statement a key signs under its own reference (`iss` is `kid`, not one of the two rows) is `SeatedKeySignsAsItself` where the
/// reader holds (`c`) a seating that binds `kid` to another identity and no concluded eviction of `kid` from that roster is in
/// the row's past, whether or not the seating is in the row's past; a key evicted in the row's past reads as a bare key.
/// A statement signed as `iss` with the seating in the row's past is `KidNotOfIss` where the reader holds a concluded eviction of `kid`
/// from `iss`'s self roster that does not reach the row (it has not the row in its past, nor holds it good in `trusted_through`),
/// unless a later occurrence is in the row's past (`eviction_cuts`).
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
    let got = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec)).statement_voice(kid, iss, own_row);
    if got == StatementVoice::SpeaksFor(iss.clone()) && iss != kid && eviction_cuts(c, law, spec, at, kid, iss) {
        return Some(StatementVoice::KidNotOfIss);
    }
    if got == StatementVoice::SpeaksFor(kid.clone()) && iss == kid && !own_row {
        // a NEGATIVE, read from the holdings (`c`): a seating the reader holds that binds `kid` to another identity and is
        // live at the row (no concluded eviction of `kid` from that roster is in the row's past) makes the statement `kid`
        // signed under its own reference no voice of anyone, whether or not the seating is in the row's own past
        let dropped: Vec<usize> =
            key_evictions(c, law, spec, kid).into_iter().filter(|&e| e != at && !c.g.in_past(e, at)).collect();
        let held: Vec<&R> = c.cs().iter().copied().filter(|q| !dropped.contains(q)).map(|q| c.g.row(q)).collect();
        if Persons::over(&held, law, spec, None, kv_of::<R, _>(spec)).voice(kid).is_some_and(|v| &v != kid) {
            return Some(StatementVoice::SeatedKeySignsAsItself);
        }
    }
    Some(got)
}

/// Rule 2, an eviction is forward-only: for a statement `kid` signed as `iss` with its seating in the row's past, the reader
/// holds (`c`) a concluded eviction of `kid` from the self roster of `iss` that does not reach the row ([`end_reaches`]: the row is
/// in the eviction's own past, or the eviction holds it good in `trusted_through`, CC 4.4.3.30), and no
/// later occurrence binds `kid` again within the row's past (a counted addition of `kid` to that roster that has the eviction
/// in its past). The reference is `seat.eviction_cuts`.
fn eviction_cuts<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    kid: &R::Key,
    iss: &R::Key,
) -> bool {
    key_evictions(c, law, spec, kid).into_iter().any(|e| {
        let Some(Obj::Row(g)) = c.g.row(e).obj() else { return false };
        let Some(gi) = c.g.idx(&g) else { return false };
        if c.g.row(gi).signer() != iss || end_reaches(c, e, at) {
            return false;
        }
        !c.cs().iter().any(|&q| {
            let qr = c.g.row(q);
            qr.seat_kind() == SeatKind::Offer
                && qr.to().contains(kid)
                && qr.obj().is_some_and(|o| matches!(o, Obj::Row(h) if c.g.idx(&h) == Some(gi)))
                && c.g.in_past(q, at)
                && c.g.in_past(e, q)
        })
    })
}

/// [`statement_voice_at`] with the rotation way (CC 2.6.1.7, step 8: "A statement's key MUST be a key of its `iss`"; the
/// reader "holds a record of that key whose own `iss` is the statement's, and that record reaches the genesis key's record
/// through rotation records"; "A link stands where its predecessor's statement stands"; "A link through a rotation with a
/// rival hands on nothing, and the statement is `kid_not_of_iss` until a rotation names both"). Where [`statement_voice_at`]
/// answers [`StatementVoice::KidNotOfIss`] and `kid` is a key of no roster (its voice is itself), the first key of its
/// concluded rotation chain ([`crate::key_end::first_key`], read over the same past, the self roster's concluded acts
/// ([`self_roster_ends`]) voiding a rotation) speaks for `iss`: then `kid` does, as [`StatementVoice::SpeaksFor`]. A fork,
/// a voided rotation or a cycle shows no first key, and the answer stays `KidNotOfIss`. Every other answer is
/// [`statement_voice_at`]'s. It needs the rows to be [`crate::key_end::KeyEndRow`]s, which [`statement_voice_at`] does not.
/// Text: CIRISConstitution rc24 `4d8e7e11`, CC 2.6.1.7 (i) the chain is read in the statement row's own causal past, and a concluded void, a rival rotation, or
/// the predecessor's own revocation that the reader holds (`c`) cuts it; a statement as the identity stands against a concluded eviction
/// only where the eviction has its row in its past; (ii) a void (a concluded eviction by the
/// identity's key roster naming the rotated-into key and citing the rotation) hands on nothing, as in [`crate::key_end::successor`].
/// The reference is `seat.statement_voice_at`.
pub fn statement_voice_with_rotation_at<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    at: usize,
    law: &SeatLaw,
    spec: &S,
    kid: &R::Key,
    iss: &R::Key,
    own_row: bool,
) -> Option<StatementVoice<R::Key>> {
    let got = statement_voice_at(c, at, law, spec, kid, iss, own_row)?;
    if got != StatementVoice::KidNotOfIss {
        return Some(got);
    }
    let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| q == at || c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
    let persons = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    if persons.voice(kid).as_ref() != Some(kid) {
        return Some(got);
    }
    let past = concluded_over(rows.iter().copied());
    let roster = self_roster_ends(&past, law, spec);
    let Some(fk) = crate::key_end::first_key(&past, kid, None, &roster) else { return Some(got) };
    if &fk == kid {
        return Some(got);
    }
    match persons.statement_voice(&fk, iss, own_row) {
        StatementVoice::SpeaksFor(p) if !rotation_chain_cut(c, law, spec, kid, &fk, &rows) => {
            Some(StatementVoice::SpeaksFor(p))
        }
        _ => Some(got),
    }
}

/// Whether the rows the reader holds (`c`) cut the rotation chain `fk` .. `kid` that the statement row's past (`rows`)
/// shows: a link's rotation voided by a concluded void of the self roster (a void has no "after"), a rival rotation of a link's old key (the first key over `c` is not `fk`), or the old key's
/// own revocation with a bound not after the link's instant. The reference is `seat.rotation_chain_cut`.
fn rotation_chain_cut<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    kid: &R::Key,
    fk: &R::Key,
    rows: &[&R],
) -> bool {
    let mut steps: Vec<(R::Key, R::Key, &R)> = Vec::new(); // (old key, new key, the rotation row), kid back to fk
    let mut k = kid.clone();
    while &k != fk {
        let Some(r) = rows.iter().copied().find(|r| r.record().is_some_and(|x| x.key == &k && x.succ_of.is_some()))
        else {
            return true;
        };
        let p = r.record().and_then(|x| x.succ_of.cloned()).expect("a rotation");
        steps.push((p.clone(), k.clone(), r));
        k = p;
    }
    let cutting: BTreeSet<R::Id> = self_roster_ends(c, law, spec); // a void has no "after": every concluded void cuts
    if crate::key_end::first_key(c, kid, None, &cutting).as_ref() != Some(fk) {
        return true;
    }
    steps.iter().any(|(p, _, r)| {
        let Some(ao) = r.record().and_then(|x| x.at_old) else { return false };
        c.cs().iter().any(|&i| {
            let w = c.g.row(i);
            w.signer() == p && w.revocation().is_some_and(|(rk, a)| rk == p && a.is_none_or(|a| ao >= a))
        })
    })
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
    if !c.concluded(at) {
        return None;
    }
    let rows: Vec<&R> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, at)).map(|q| c.g.row(q)).collect();
    let keep = |g: &ObjOf<R>, s: &str, key: &R::Key| key != k || !evicted_from(c, law, spec, at, g, s, k);
    let hit = rosters_by_key(&rows, law, spec, &keep).0.remove(k).unwrap_or_default();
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
    let v = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec)).voice(k)?;
    if !revoking && author_unreached(c, law, spec, at, k) {
        None
    } else {
        Some(v)
    }
}

/// Whether `c` holds a concluded, landed eviction of `k` from a self roster (an end of `k`'s voice, whatever row it reaches).
/// [`crate::mls::members_for_commit`] reads it over the Commit's own past: an evicted device is no leaf.
pub fn key_evicted<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, k: &R::Key) -> bool {
    !key_evictions(c, law, spec, k).is_empty()
}

/// Whether some end of key `k`'s voice held in `c` does not reach row `at` ([`author_person_at`]).
fn author_unreached<R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
) -> bool {
    eviction_unreached(c, law, spec, at, k) || revocation_unreached(c, at, k)
}

/// Whether a concluded, landed eviction of `k` from a self roster does not reach row `at`.
fn eviction_unreached<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    at: usize,
    k: &R::Key,
) -> bool {
    key_evictions(c, law, spec, k).into_iter().any(|e| !end_reaches(c, e, at))
}

/// Whether a revocation of `k` (either lane) does not reach row `at`. This is the ONE place the revocation case of M10.6 is
/// read: a row of `k` its revocation does not reach is no one's, a REVOCATION of consent among them blocks as an
/// unresolved key's (C1.8c) and is not lifted by the same person's other key (a softening is pending).
fn revocation_unreached<R: SeatRow + crate::key_end::KeyEndRow>(c: &Concluded<'_, R>, at: usize, k: &R::Key) -> bool {
    key_revocations(c, k).into_iter().any(|e| !end_reaches(c, e, at))
}

/// The concluded evictions of `k` from a self roster that have landed (the set [`evicted_from`] reads): an unseat of `k`
/// over a self roster's founding row, in the roster's own scope; a counted one only where it stands at the reading
/// ([`quorum_standing`]).
fn key_evictions<R: SeatRow, S: CutSpec<R>>(c: &Concluded<'_, R>, law: &SeatLaw, spec: &S, k: &R::Key) -> Vec<usize> {
    c.cs()
        .iter()
        .copied()
        .filter(|&e| {
            let er = c.g.row(e);
            er.seat_kind() == SeatKind::Unseat
                && er.to().contains(k)
                && matches!(er.obj(), Some(Obj::Row(g)) if c.g.idx(&g).is_some_and(|gi| {
                    let gr = c.g.row(gi);
                    self_founding(law, gr) && gr.scope() == er.scope()
                }))
                && (!self_roster_change(er) || Quorum::Landed == quorum_standing(c, law, spec, None, e))
        })
        .collect()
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

/// End `e` reaches row `at`: `at` is `e` itself or among its ancestors, or `e` names it in `trusted_through` or names a row
/// that has it in its past (the `prev` chain puts the rest of a series in the end's past).
fn end_reaches<R: SeatRow>(c: &Concluded<'_, R>, e: usize, at: usize) -> bool {
    if e == at || c.g.in_past(at, e) {
        return true;
    }
    c.g.row(e).trusted_through().iter().filter_map(|t| c.g.idx(t)).any(|t| t == at || c.g.in_past(at, t))
}

/// A person's live keys over the concluded set `c`, with no instant: the inverse of [`persons_of`]. The keys of the
/// self rosters founded by the person's genesis key `person` (live seats of each in its own scope, as
/// [`person_at`] reads them) that count as that person ([`Persons`]: a key of two persons, an agent's key, a key
/// that revoked itself are none of its keys), and the genesis key itself while it counts as itself. A person whose
/// genesis key revoked itself has no live key. With `audience::audiences` and [`nodes_of`] it gives the keys a row
/// reaches: the node set = audiences ∘ person_keys ∘ nodes_of (ADOPTING.md). The reference is `seat.person_keys`.
pub fn person_keys<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    person: &R::Key,
) -> BTreeSet<R::Key> {
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let pp = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    let mut cand: BTreeSet<R::Key> =
        pp.rosters.iter().filter(|(_, gs)| gs.iter().any(|g| g.signer() == person)).map(|(k, _)| k.clone()).collect();
    cand.insert(person.clone());
    cand.into_iter().filter(|k| pp.voice(k).as_ref() == Some(person)).collect()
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
    let revoked = |k: &R::Key| crate::key_end::revoked_at(c, k, None);
    if revoked(owner) {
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
    objs.into_iter().filter(|n| owner_of_node(&seats, n, &revoked).as_ref() == Some(owner)).collect()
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

/// Every key seated, ever, in a self roster that `key` was ever seated in, over the concluded set `c`: the rosters read
/// with no end (no eviction, withdrawal or revocation), so an evicted key stays a mate. The one-step link (ii) of
/// [`linked_keys`]. The reference is `seat.roster_mates`.
fn roster_mates<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    key: &R::Key,
) -> BTreeSet<R::Key> {
    let rows: Vec<&R> = c
        .cs()
        .iter()
        .map(|&q| c.g.row(q))
        .filter(|r| !matches!(r.seat_kind(), SeatKind::Unseat | SeatKind::Withdraw))
        .collect();
    let (rosters, _) = rosters_by_key(&rows, law, spec, &|_, _, _| true);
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
/// [`person_keys`], and the person's own key). A statement signed under two keys is no link. Hand it to
/// [`crate::route::linked_bound`], which follows it to its end. The reference is `seat.linked_keys`.
pub fn linked_keys<R: SeatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    key: &R::Key,
) -> BTreeSet<R::Key> {
    let mut out = owners_ever(c, law, spec, key);
    out.extend(roster_mates(c, law, spec, key));
    let rows: Vec<&R> = c.cs().iter().map(|&q| c.g.row(q)).collect();
    let pp = Persons::over(&rows, law, spec, None, kv_of::<R, _>(spec));
    if let Some(p) = pp.voice(key) {
        out.extend(person_keys(c, law, spec, &p));
        out.insert(p);
    }
    out.remove(key);
    out
}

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
    binding_of(c, law, spec, node, None, &|_, _| true, None).map(|x| x.0)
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
    binding_of(c, law, spec, node, None, &|_, _| true, None).filter(|x| !x.1.is_empty())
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
    rows.iter()
        .map(|&i| {
            if i >= c.g.len() || !c.concluded(i) {
                return None;
            }
            let mut mask = alloc::vec![false; c.g.len()];
            for q in c.g.ancestors(i).iter() {
                mask[q] = c.concluded(q);
            }
            mask[i] = true;
            let at = Concluded::with(c.g.clone(), Some(mask));
            // the gate beside the cut: only that the owner key's person registration is HELD is read from the whole
            // set `c`; the binding, its withdrawal, every end stay in the row's past
            binding_of(&at, law, spec, node, None, &|_, _| true, Some(c)).filter(|x| !x.1.is_empty())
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
    binding_of(c, law, spec, node, Some(*t), &|seats, id| seats.offer_covers(id, t), None).filter(|x| !x.1.is_empty())
}

/// The live owner of `node` and every binding row (offer) that seats it and passes `keep`: the one reading
/// [`live_owner`], [`live_binding`] and [`live_binding_at`] share.
///
/// `gate`: the whole concluded set a reader holds, where the person-registration gate of the owner reading is read
/// beside `c` ([`owner_at_rows`], T1 clarification, 2026-12-04); `None` reads it over `c`. Nothing else is read from it.
fn binding_of<'a, R: SeatRow + crate::key_end::KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'a, R>,
    law: &SeatLaw,
    spec: &S,
    node: &R::Key,
    at: Option<<R as crate::key_end::KeyEndRow>::T>,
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
    let owner = owner_of_node(&seats, node, &|k| crate::key_end::revoked_at(c, k, at))?;
    let ids = seats.owner_rows(node).into_iter().filter(|x| x.0 == owner && keep(&seats, &x.1)).map(|x| x.1).collect();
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
    let past = Past::new(g, i, &p);
    let mut out = members_at(&past, law, spec, room, &heads, "member");
    out.extend(members_at(&past, law, spec, room, &heads, AGENT));
    if kind_of(law, &|x: &R::Id| g.idx(x).map(|j| g.row(j)), room) == Some(CommunityKind::Infrastructure) {
        out.extend(members_at(&past, law, spec, room, &heads, NODE));
    }
    // the same roster as [`live_roster`]: less the keys that revoked themselves in the row's own past
    let gone = crate::key_end::revoked_among(c, &out, &p);
    out.retain(|k| !gone.contains(k));
    Ok(out)
}

/// The one owner of `node` over the seats read, where neither the node nor that owner revoked itself (`revoked`, the
/// one reading [`crate::key_end::revoked_at`] at the caller's instant): [`nodes_of`] and [`live_owner`] both read it.
fn owner_of_node<R: SeatRow, S: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    node: &R::Key,
    revoked: &dyn Fn(&R::Key) -> bool,
) -> Option<R::Key> {
    if revoked(node) {
        return None;
    }
    seats.owner(node).filter(|o| !revoked(o))
}

/// The key view a seat count passes the person map: its cut's ([`CutSpec::key_view`]), and where the cut carries
/// none, [`crate::key_end::none`] (no key lane: key-lane revocations given up), named at each call (r108).
fn kv_of<R: SeatRow, S: CutSpec<R>>(spec: &S) -> &dyn crate::key_end::KeyView<R::Id, R::Key> {
    spec.key_view().unwrap_or(crate::key_end::none())
}

/// The persons a count reads over `rows` (a counted row's concluded past), ruled on CIRISConstitution#224: one voice
/// and one member per person, however many of its keys sign or are seated. A person is named by its self roster's
/// genesis key, the founding record's signer ("a voice is named by the identity reference of its first room key",
/// CC 3.1.3.2). Built once per count, and only where `rows` hold a self roster or a key's own revocation; otherwise
/// every key is its own person. A count over a self roster (or a key object) reads keys ([`Persons::keys`]).
pub struct Persons<'r, R: SeatRow> {
    rosters: BTreeMap<R::Key, Vec<&'r R>>,
    revoked: BTreeSet<R::Key>,
    agents: BTreeSet<R::Key>,
    // the genesis keys: the signers of the self rosters' founding records
    founders: BTreeSet<R::Key>,
    keys: bool,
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

    /// [`Persons::over`], the rosters, the revoked, the agents and the founders over `rows` kept in `cache` (they
    /// read `rows` alone: every count over the same past reads the same).
    fn over_in<S: CutSpec<R>>(
        rows: &[&'r R],
        law: &SeatLaw,
        spec: &S,
        obj: Option<&ObjOf<R>>,
        kv: &dyn crate::key_end::KeyView<R::Id, R::Key>,
        cache: Option<&MembersAt<R>>,
    ) -> Self {
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
        let get = |i: &R::Id| by.get(i).copied();
        let keys = obj.is_some_and(|o| match o {
            Obj::Key(_) => true,
            Obj::Row(_) => is_self_kind(kind_of(law, &get, o)),
        });
        let memo_key = cache.map(|_| (rows.iter().map(|q| q.id().clone()).collect::<Vec<R::Id>>(), keys));
        if let (Some(c), Some(k)) = (cache, memo_key.as_ref()) {
            let hit = c.persons.borrow().get(k).cloned();
            if let Some(core) = hit {
                let (ids, revoked, agents, founders) = &*core;
                let rosters =
                    ids.iter().map(|(k, v)| (k.clone(), v.iter().filter_map(&get).collect::<Vec<&'r R>>())).collect();
                return Persons {
                    rosters,
                    revoked: revoked.clone(),
                    agents: agents.clone(),
                    founders: founders.clone(),
                    keys,
                };
            }
        }
        let built = Self::over_fresh(rows, law, spec, keys, &get, kv);
        if let (Some(c), Some(k)) = (cache, memo_key) {
            let ids = built
                .rosters
                .iter()
                .map(|(k, v)| (k.clone(), v.iter().map(|g| g.id().clone()).collect::<Vec<R::Id>>()))
                .collect();
            let core = (ids, built.revoked.clone(), built.agents.clone(), built.founders.clone());
            c.persons.borrow_mut().insert(k, Rc::new(core));
        }
        built
    }

    /// The persons over `rows`, read from the rows: [`Persons::over_in`] without its memo.
    fn over_fresh<S: CutSpec<R>>(
        rows: &[&'r R],
        law: &SeatLaw,
        spec: &S,
        keys: bool,
        get: &dyn Fn(&R::Id) -> Option<&'r R>,
        kv: &dyn crate::key_end::KeyView<R::Id, R::Key>,
    ) -> Self {
        let none = Persons {
            rosters: BTreeMap::new(),
            revoked: BTreeSet::new(),
            agents: BTreeSet::new(),
            founders: BTreeSet::new(),
            keys,
        };
        let any_self = rows.iter().any(|g| {
            g.seat_kind() == SeatKind::Offer
                && founding(*g)
                && is_self_kind(kind_of(law, get, &Obj::Row(g.id().clone())))
        });
        let mut revoked: BTreeSet<R::Key> = rows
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
            let ids: Vec<R::Id> = rows.iter().map(|q| q.id().clone()).collect();
            let ks: BTreeSet<R::Key> =
                rows.iter().flat_map(|q| core::iter::once(q.signer().clone()).chain(q.to().iter().cloned())).collect();
            revoked.extend(ks.into_iter().filter(|k| kv.revoked(k, &ids)));
        }
        if keys || (!any_self && revoked.is_empty()) {
            return Persons { revoked, ..none };
        }
        let (rosters, agents) = rosters_by_key(rows, law, spec, &|_, _, _| true);
        let founders: BTreeSet<R::Key> = rows
            .iter()
            .filter(|g| {
                // every self kind: a person's self roster and a voice's roster of room keys alike, so a voice's
                // evicted first room key is no voice of it (0.5.1, review-48 r120)
                g.seat_kind() == SeatKind::Offer
                    && founding(**g)
                    && is_self_kind(kind_of(law, get, &Obj::Row(g.id().clone())))
            })
            .map(|g| g.signer().clone())
            .collect();
        Persons { rosters, revoked, agents, founders, keys }
    }

    /// Whether this count reads keys, not persons (a self roster's own count).
    pub fn keys(&self) -> bool {
        self.keys
    }

    /// The voice key `k` counts as, or `None` (no voice): a key of exactly one self roster counts as its person
    /// (the genesis key), a key of none as itself; none for a key of two persons (two genesis keys), a key that
    /// revoked itself, and a key whose person's genesis key revoked itself (its devices then speak for no one). An
    /// agent's key is itself, never its owner (CC 4.5.13).
    pub fn voice(&self, k: &R::Key) -> Option<R::Key> {
        if self.keys {
            return Some(k.clone());
        }
        if self.revoked.contains(k) {
            return None;
        }
        // an agent's key is out before the map: never its owner's voice, whatever roster lists it; it stays its own
        // key, which no count's base holds (CC 4.5.13: "an agent has no vote")
        if self.agents.contains(k) {
            return Some(k.clone());
        }
        let names = self.named(k);
        match names.as_slice() {
            // a genesis key its own roster evicted is no voice of its person (G33: an eviction ends a key AS THE
            // PERSON'S); its own rows read as a bare key's, and the identity the room seats is no voice of it
            [] if self.founders.contains(k) => None,
            [] => Some(k.clone()),
            [g] if !self.revoked.contains(g) => Some(g.clone()),
            _ => None,
        }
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

    /// The persons key `k` is a live key of: the genesis keys of its self rosters, one each. A person is NAMED by its
    /// genesis key, so two rosters founded by the same key are one person.
    fn named(&self, k: &R::Key) -> Vec<R::Key> {
        let names: BTreeSet<R::Key> =
            self.rosters.get(k).map(|v| v.iter().map(|g| g.signer().clone()).collect()).unwrap_or_default();
        names.into_iter().collect()
    }

    /// The member key `k` counts as in a base: a key of exactly one self roster is its person, any other key
    /// itself (a revoked key, a key of two rosters, are still members; they are no voice).
    pub fn member(&self, k: &R::Key) -> R::Key {
        if self.keys || self.revoked.contains(k) {
            return k.clone();
        }
        match self.named(k).as_slice() {
            [g] => g.clone(),
            _ => k.clone(),
        }
    }

    /// The persons a base counts as, one member each.
    pub fn base(&self, keys: &BTreeSet<R::Key>) -> BTreeSet<R::Key> {
        keys.iter().map(|k| self.member(k)).collect()
    }

    /// The one reading of a count by person (ruled on CIRISConstitution#224): `(the base, the voices)`, the base
    /// counted by member ([`Persons::base`]), the voices mapped to persons and held to the voting base (`voters`,
    /// else the base), and the named keys `apart` (a lift's author, a receipt's remover, a recall's holder) set
    /// apart BY PERSON from both, so their own devices are them. Every count reads it: the seat rule's count and
    /// lift, the fold and its lift, the count's receipt.
    pub fn count(
        &self,
        base: &BTreeSet<R::Key>,
        voices: &BTreeSet<R::Key>,
        voters: Option<&BTreeSet<R::Key>>,
        apart: &[R::Key],
    ) -> (BTreeSet<R::Key>, BTreeSet<R::Key>) {
        let mut b = self.base(base);
        let mut v = self.voices(voices, voters.unwrap_or(base));
        for x in self.apart_keys(apart) {
            b.remove(&x);
            v.remove(&x);
        }
        (b, v)
    }

    /// The keys a count sets apart BY PERSON for the named keys: each key, its member and its voice, so the person's
    /// other devices are it (a count over keys, a self roster's, sets the key alone apart). The one reading of "the
    /// holder concerned is its person" (CC 4.5.4: "no key of that person is a voice of the withdrawal, and that
    /// person is not in its base"), for the recall's [`Persons::count`] and the duty withdrawal's `to`.
    pub fn apart_keys(&self, apart: &[R::Key]) -> Vec<R::Key> {
        let mut ks = Vec::new();
        for k in apart {
            ks.push(k.clone());
            if !self.keys {
                ks.push(self.member(k));
                ks.extend(self.voice(k));
            }
        }
        ks
    }

    /// The persons of `base` the keys `voices` speak for, one voice each.
    pub fn voices(&self, voices: &BTreeSet<R::Key>, base: &BTreeSet<R::Key>) -> BTreeSet<R::Key> {
        let b = self.base(base);
        voices.iter().filter_map(|v| self.voice(v)).filter(|p| b.contains(p)).collect()
    }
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
        let Some(hi) = g.idx(h).filter(|hi| anc.binary_search(hi).is_ok()) else { return BTreeSet::new() };
        hs.push(hi);
    }
    if hs.is_empty() {
        return BTreeSet::new();
    }
    let rows: Vec<&R> = anc.iter().map(|&q| g.row(q)).collect();
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    let in_past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    // the union of the heads' pasts, the void changes apart: several heads are folded by the seats over it
    // (Seats::tips_fold, the guarded fold of CC 2.7.8), not intersected
    let at = |q: usize| !void.contains(g.row(q).id()) && hs.iter().any(|&hi| q == hi || g.ancestors(hi).has(q));
    // read with the heads' rows: the acceptances in the row's own past that complete a seat placed there (a seat is
    // two consents: the ruling of 2026-11-26 on acceptances, (a)), and the withdrawals in that past (a leaving, a
    // laying down: a withdrawal is no counted change, so no head is read through)
    let at_row = |q: &R| g.idx(q.id()).is_some_and(at);
    let acc: BTreeSet<&R::Id> = completing(&rows, law, &by, obj, &at_row, &in_past).iter().map(|q| q.id()).collect();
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
    let read = |q: usize| {
        at(q)
            || g.row(q).seat_kind() == SeatKind::Withdraw
            || acc.contains(g.row(q).id())
            || ans.contains(g.row(q).id())
    };
    let sc = concluded_over(anc.iter().filter(|&&q| read(q)).map(|&q| g.row(q)));
    Seats::build(&sc, law, spec, None, None, cache).holders(scope, obj, None)
}

/// The acceptances among `rows` (a counted row's own past, by index) that complete a seat placed at a head
/// (`at`: in that head's past), read with the head's rows (a seat is two consents: the ruling of 2026-11-26 on
/// acceptances, (a)). Each is signed by the key its offer seats (never a cosignature, never another key's row),
/// of an offer at the head (no seat is created from outside the heads), the offer not ended among `rows`: a
/// withdrawal of it or of the acceptance, a counted removal of the key with the offer in its past, or the key's
/// own end of its stay with the offer in its past. In a private room a key whose stay ended completes nothing.
fn completing<'a, R: SeatRow>(
    rows: &[&'a R],
    law: &SeatLaw,
    by: &BTreeMap<&R::Id, &R>,
    obj: &ObjOf<R>,
    at: &dyn Fn(&R) -> bool,
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
) -> Vec<&'a R> {
    let private = row_of(by, obj).is_some_and(|f| community(by, obj) && f.private_room());
    let mut out = Vec::new();
    for &a in rows {
        if at(a) || a.seat_kind() != SeatKind::Accept {
            continue;
        }
        let Some(&o) = a.of().and_then(|o| by.get(o)) else { continue };
        let k = a.signer();
        if !at(o) || o.seat_kind() != SeatKind::Offer || !o.to().contains(k) {
            continue;
        }
        let ended = rows.iter().any(|q| match q.seat_kind() {
            SeatKind::Withdraw => {
                q.target().is_some_and(|t| t == o.id() || t == a.id())
                    || (q.signer() == k
                        && stay_end(law, by, q, &|x: &R| by.contains_key(x.id()) && past(x.id(), q.id())).as_ref()
                            == Some(obj)
                        && (private || past(o.id(), q.id())))
            }
            SeatKind::Unseat => q.to().contains(k) && q.obj() == o.obj() && past(o.id(), q.id()),
            _ => false,
        });
        if !ended {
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
    let counted = |q: usize| LineSpec::<R>::counted_act(&SeatLine, g.row(q)).is_some_and(|(o, _)| o == *obj);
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
    let older = |hs: &[R::Id], than: &[R::Id]| {
        !hs.is_empty()
            && hs
                .iter()
                .all(|h| than.iter().any(|t| g.idx(t).is_some_and(|ti| held.contains(&ti) && g.id_in_past(h, ti))))
    };
    let behind = |q: usize, c: usize| c != q && !g.in_past(q, c) && older(g.row(q).head(), g.row(c).head());
    // each voice's rows over the object
    let keys: BTreeSet<&R::Key> = info.values().flat_map(|(v, _)| v.iter()).collect();
    let mut signed: BTreeMap<&R::Key, Vec<usize>> = BTreeMap::new();
    for k in keys {
        let rows: Vec<usize> = anc
            .iter()
            .copied()
            .filter(|&a| signed_by(g.row(a), k) && object_of(g.row(a), &|i| by.get(i).copied()).as_ref() == Some(obj))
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
    let objs: BTreeSet<ObjOf<R>> =
        c.cs().iter().filter_map(|&i| LineSpec::<R>::counted_act(&SeatLine, c.g.row(i)).map(|(o, _)| o)).collect();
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
            line::void_except(c, &SeatLine, Some(own), |_| true, |_| false, &|a: usize| ack_void(c, law, spec, a, None))
                .into_iter()
                .map(|i| c.g.row(i).id().clone())
                .collect()
        }
        None => BTreeSet::new(),
    };
    let pairs = held_pairs(c);
    let ends = own.map(|k| reader_ends(c, law, spec, k, None)).unwrap_or_default();
    // the rival self-roster foundings for it: its line took up another of the identity's
    let rivals = reader_rivals(c, law, spec, own);
    if rv.is_empty() && pairs.is_empty() && ends.is_empty() && rivals.is_empty() {
        return (c.clone(), rv);
    }
    let cache = MembersAt::<R>::default();
    *cache.rvoid.borrow_mut() = rv.clone();
    *cache.rpairs.borrow_mut() = pairs;
    *cache.rends.borrow_mut() = ends;
    *cache.rrivals.borrow_mut() = rivals;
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
        let line = lines.entry(room.clone()).or_insert_with(|| {
            line::own_line_with(c, &SeatLine, Some(own), &room, &|a: usize| ack_void(c, law, spec, a, reader))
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
            .filter(|&q| change(law, g.row(q), &room, Some(declared_r.as_slice())))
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
    let heads = counted_heads(law, heads, &|h| rows.iter().copied().find(|q| q.id() == h), past);
    if heads.is_empty() || !heads.iter().all(|h| rows.iter().any(|q| q.id() == h)) {
        return scopes.iter().map(|_| BTreeSet::new()).collect();
    }
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    // as members_at: the union of the heads' pasts, folded (not intersected), with the acceptances of the rows
    // given that complete a seat there and their withdrawals
    let at = |q: &R| heads.iter().any(|h| q.id() == h || past(q.id(), h));
    let acc: BTreeSet<&R::Id> = completing(rows, law, &by, obj, &at, past).iter().map(|q| q.id()).collect();
    let sub: Vec<&R> =
        rows.iter().copied().filter(|q| at(q) || q.seat_kind() == SeatKind::Withdraw || acc.contains(q.id())).collect();
    let sc = concluded_over(sub);
    let seats = Seats::build(&sc, law, spec, None, None, None);
    scopes.iter().map(|scope| seats.holders(scope, obj, None)).collect()
}

/// The keys whose own leaving is among `p`: a concluded withdrawal, signed by the key, of the acceptance or
/// offer that seats it in `scope` over `obj`, with no seating of the key in that scope after it among `p`. A
/// version with a key's leaving in its own past does not count that key (`RosterHead.leaving_binds_by_past`),
/// unless a re-admission of the key that has the leaving in its own past is there too. A count over the duty
/// holders also leaves out
/// [`stay_ended_in_past`], which [`count_members`] subtracts.
pub fn left_in_past<R: SeatRow>(p: &Past<'_, '_, R>, obj: &ObjOf<R>, scope: &str) -> BTreeSet<R::Key> {
    let mut out = BTreeSet::new();
    for w in p.rows() {
        if w.seat_kind() != SeatKind::Withdraw {
            continue;
        }
        // a resignation names no target: it leaves the member and agent seats the stays it ends give its signer
        if w.target().is_none() && w.resigns() {
            let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
            let ends = |m: &R| m.scope().is_some_and(|s| s.as_ref() == scope);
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

/// The keys whose own end of a stay as a member of `obj` is among `p` (a counted row's past) with no
/// admission of the key after it there: a count over the duty holders with such an end in its past does not
/// count that key, since the end ended its duty seats. Empty where `obj` is not a community. A counted removal needs no such reading: it is a head, read by [`members_at`].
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
    c.concluded(i) && (!self_roster_change(c.g.row(i)) || quorum_standing(c, law, spec, None, i) == Quorum::Landed)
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
    let q = g.row(qi);
    // P: the reading's rows in the proposal's past; the answers: the reading's answer rows naming the proposal
    let anc = g.ancestors(qi);
    let base: Vec<usize> = rows.iter().copied().filter(|&x| anc.has(x)).collect();
    let ans: Vec<usize> = rows
        .iter()
        .copied()
        .filter(|&a| {
            let r = g.row(a);
            r.seat_kind() == SeatKind::Answer && r.answers() == Some(q.id())
        })
        .collect();
    // the count reads through the pass's cache, a cache of its own where the caller gave none
    let local = MembersAt::<R>::default();
    let cache = cache.unwrap_or(&local);
    // the changes void for the proposal (S''), as the seat rule reads them for its count (the model's `_VOID.append`)
    let void = void_changes(&Past::new(g, qi, &base), law, spec, Some(cache));
    cache.void.borrow_mut().push(void);
    let eff = effective_answers(g, qi, &base, &ans, law, spec, cache);
    let out = standing_over(g, qi, &base, &eff, law, spec, cache);
    cache.void.borrow_mut().pop();
    out
}

/// The answers read for proposal `qi` (CC 3.3.6.4, the causal bound: "An answer that names the landing came after it
/// and changes nothing"): an answer is DISREGARDED where its own causal past already holds the proposal and effective
/// answers that meet the enact count (landed) or the cancel count (refused) without it. Read in causal order (fewest
/// ancestors first), each answer against the effective answers in its own past. So an assent then a raise by one key
/// before the count is met say nothing (both ways, [`answer_keys`]), a raise whose past holds the met count is ignored
/// (it unseats nobody: removal is by eviction), and two answers of one key with neither in the other's past say
/// nothing, always. The reference is `seat.effective_answers`.
fn effective_answers<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    qi: usize,
    base: &[usize],
    ans: &[usize],
    law: &SeatLaw,
    spec: &S,
    cache: &MembersAt<R>,
) -> Vec<usize> {
    let mut order: Vec<usize> = ans.to_vec();
    order.sort_by(|&a, &b| (g.level(a), g.row(a).id()).cmp(&(g.level(b), g.row(b).id())));
    let mut eff: Vec<usize> = Vec::new();
    for a in order {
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

/// [`quorum_over`]'s reading, `p` the proposal's past with the answers among its rows (`p.row()` the proposal).
fn quorum_read<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: &MembersAt<R>,
) -> Quorum {
    let q = p.row();
    let Some(obj) = q.obj() else { return Quorum::Open };
    // an occurrence of a key already seated at the head it names, in a person's own roster (a voice's roster of room
    // keys keeps its own rule): no count, no window, it seats nothing new
    let get = |i: &R::Id| p.get(i);
    if q.seat_kind() == SeatKind::Offer
        && !q.to().is_empty()
        && kind_of(law, &get, &obj) == Some(CommunityKind::SelfRoster)
    {
        let scope = q.scope().map(|s| s.as_ref()).unwrap_or("member");
        let seated = members_at_with(p, law, spec, &obj, q.head(), scope, Some(cache));
        if q.to().iter().all(|k| seated.contains(k)) {
            return Quorum::NoChange;
        }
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
    // the signer holds `moderate` at the newest heads it names, read with the withdrawals in the row's own past (its
    // laying down of the seat there: members_at)
    members_at_with(p, law, spec, &obj, r.head(), "moderate", cache).contains(r.signer())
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
    lift_voices_with(p, law, spec, None)
}

fn lift_voices_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
) -> Option<(R::Key, BTreeSet<R::Key>)> {
    let r = p.row();
    let rem = lifted(r, &|i: &R::Id| p.get(i))?;
    // the lift of a duty holder's lone act (quarantine, slash, takedown): an offer of scope `act` naming it
    let act_lift = r.seat_kind() == SeatKind::Offer
        && r.scope().is_some_and(|s| s.as_ref() == "act")
        && lone_act_duty(rem.seat_kind()).is_some()
        && rem.obj() == r.obj();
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
    let mut v = BTreeSet::new();
    for n in r.names() {
        let Some(c) = p.get(n) else { continue };
        // each objection by the end rule, through the key view
        if c.seat_kind() == SeatKind::Cosign
            && c.of() == Some(rem.id())
            && spec.key_view().is_none_or(|kv| kv.counts(c.id(), c.signer()))
        {
            v.insert(c.signer().clone());
        }
    }
    // the seat rule also takes the author out of the members counted over, which alone would leave it no
    // voice there; it is taken out here too for a caller that counts these voices over members of its own
    v.remove(rem.signer());
    Some((rem.signer().clone(), v))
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
    if r.obj().is_some_and(|o| kind_of(law, get, &o) == Some(CommunityKind::Community)) {
        t = t.max(COMMUNITY_FLOOR);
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
    let rec: BTreeSet<&R::Key> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| {
            let qr = g.row(q);
            qr.seat_kind() == SeatKind::Ack && qr.of() == Some(r.id()) && m.contains(qr.signer()) && clean(q)
        })
        .map(|q| g.row(q).signer())
        .collect();
    rec.len() >= core::cmp::max(1, (n + 1).saturating_sub(t))
}

/// The evictions from a person's self roster that concluded in `c` and landed at its reading ([`quorum_standing`]): a counted unseat over a self roster (an object of
/// kind [`CommunityKind::SelfRoster`]) of exactly one key, which held a live seat of that roster in the row's past
/// (it removes the key itself, from its own self roster), or the rotated-to key of a rotation it cites whose old key
/// holds a seat there (the roster's void of the rotation, T3). Read `c` as the rows concluded with no key view; the
/// ids go in [`crate::key_end::KeyReading::roster`]. The caller presents the person's self-roster rows.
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
    // every group (CC 2.7.7 is not scoped by kind); a moderator's lone removal is judged by the end rule and its
    // receipts (out_of_force), not here
    let grp: Vec<usize> = unseats
        .iter()
        .map(|(u, _)| *u)
        .filter(|&u| g.row(u).conf() == Some(Conf::Group) && !lone_act(c, u, law, spec, cache))
        .collect();
    // every other counted act over the group's voices is read against the removals in force (the ruling on the
    // superseded version, (b): a voice of a key concurrent with a counted removal of it is not in force from the
    // head the removal names, whatever the act does)
    let grp_a: Vec<usize> = acts.iter().copied().filter(|&a| g.row(a).conf() == Some(Conf::Group)).collect();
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
                let sc = concluded_over(anc.iter().map(|&q| g.row(q)));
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
    let cc = concluded_over(rows);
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
pub static DBG_MERGE: core::sync::atomic::AtomicU32 = core::sync::atomic::AtomicU32::new(0);
/// x
pub fn merge_concludes<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> bool {
    let r = p.row();
    let Some(obj) = r.obj() else {
        {
            DBG_MERGE.store(1, core::sync::atomic::Ordering::Relaxed);
            return false;
        }
    };
    let g = p.graph();
    let tips: Vec<usize> = r.head().iter().filter_map(|h| g.idx(h)).filter(|i| p.ancestors().contains(i)).collect();
    if tips.len() < 2 || tips.len() != r.head().len() {
        {
            DBG_MERGE.store(2, core::sync::atomic::Ordering::Relaxed);
            return false;
        }
    }
    if tips.iter().any(|&a| tips.iter().any(|&b| a != b && g.in_past(a, b))) {
        {
            DBG_MERGE.store(3, core::sync::atomic::Ordering::Relaxed);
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
            DBG_MERGE.store(4, core::sync::atomic::Ordering::Relaxed);
            return false;
        }
    }
    // a merge naming a tip S''-void over the merge row's own past concludes nothing (reader-independent: its past
    // holds every tip), so its fixed content never enacts a void removal or admission
    let void = void_changes(p, law, spec, None);
    if tips.iter().any(|&t| void.contains(g.row(t).id())) {
        {
            DBG_MERGE.store(5, core::sync::atomic::Ordering::Relaxed);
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
                    DBG_MERGE.store(6, core::sync::atomic::Ordering::Relaxed);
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
            for k in count_left(&ps, law, &obj, "founder") {
                founders.remove(&k);
            }
            if founders.len() <= m || v.iter().filter(|k| founders.contains(*k)).count() < m {
                {
                    DBG_MERGE.store(7, core::sync::atomic::Ordering::Relaxed);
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
                    DBG_MERGE.store(8, core::sync::atomic::Ordering::Relaxed);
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
            DBG_MERGE.store(9, core::sync::atomic::Ordering::Relaxed);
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
        let Some((m, n)) = word_at(t) else { { DBG_MERGE.store(10, core::sync::atomic::Ordering::Relaxed); return false } };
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
    /// `membership_acceptance_withdrawn`: terminal: the acceptance the widening names is withdrawn by its key in the
    /// widening's causal past, and no decline stands there (CC 3.1.3.2, #121). Not retryable: nothing arrives in a
    /// widening's own past.
    AcceptanceWithdrawn,
    /// `membership_reply_conflict`: both a live acceptance and a live decline by the key to one proposal in the
    /// widening's past (a reply its key withdrew in that past is not read).
    ReplyConflict,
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
        }
    }
}

/// Whether the reply `q` (an acceptance or a decline) is withdrawn among `rows`: a withdrawal row naming it as target,
/// signed by the reply's own signer (CC 3.1.3.2: "K's withdrawal of one reply ends the difference"; #121). A stranger's
/// withdrawal of it is none.
fn reply_withdrawn<R: SeatRow>(g: &Graph<'_, R>, rows: &[usize], q: &R) -> bool {
    rows.iter().any(|&w| {
        let w = g.row(w);
        w.seat_kind() == SeatKind::Withdraw && w.target() == Some(q.id()) && w.signer() == q.signer()
    })
}

/// Key `k`'s live replies of `kind` (an acceptance or a decline) to proposal `pid` among the concluded `rows`: the
/// replies not withdrawn by `k` among those rows ([`reply_withdrawn`]), the ONE reading of a reply, for [`admission`] and
/// [`proposal_state`]. A widening is judged over its own causal past, so `rows` there are that past.
fn live_replies<'a, R: SeatRow>(
    g: &'a Graph<'_, R>,
    rows: &'a [usize],
    k: &'a R::Key,
    pid: &'a R::Id,
    kind: SeatKind,
) -> impl Iterator<Item = &'a R> {
    rows.iter().map(move |&q| g.row(q)).filter(move |q| {
        q.seat_kind() == kind && q.signer() == k && q.answers() == Some(pid) && !reply_withdrawn(g, rows, q)
    })
}

/// Whether key `k` holds a live reply of `kind` to proposal `pid` among the concluded `rows` ([`live_replies`]).
fn reply_held<R: SeatRow>(g: &Graph<'_, R>, rows: &[usize], k: &R::Key, pid: &R::Id, kind: SeatKind) -> bool {
    live_replies(g, rows, k, pid, kind).next().is_some()
}

/// Whether the proposal's emitter withdrew it (the ordinary `withdraws`: a concluded withdrawal naming it as target,
/// signed by the proposal's own signer): the ONE reading, for [`admission`] and [`proposal_state`].
fn proposal_withdrawn<R: SeatRow>(g: &Graph<'_, R>, rows: &[usize], pid: &R::Id, pr: &R) -> bool {
    rows.iter().any(|&q| {
        let q = g.row(q);
        q.seat_kind() == SeatKind::Withdraw && q.target() == Some(pid) && q.signer() == pr.signer()
    })
}

/// The vouch: the proposal `pr` (held at index `pi`) over group `obj` has its emitter an active member at the head it
/// names (Q11: that head, no instant), or a founder where the group counts its founders ([`counted_body`]): the ONE
/// reading, for [`admission`] and [`proposal_state`].
fn proposal_vouched<R: SeatRow, S: CutSpec<R>>(
    g: &Graph<'_, R>,
    rows: &[usize],
    law: &SeatLaw,
    spec: &S,
    pi: usize,
    pr: &R,
    obj: &ObjOf<R>,
) -> bool {
    let anc: Vec<usize> = in_past_of(g, rows.iter().copied(), pi);
    let pp = Past::new(g, pi, &anc);
    counted_body(&pp, law, spec, pr).is_some_and(|sc| {
        let members = members_at(&pp, law, spec, obj, pr.head(), sc);
        // a device key of a member's person emits for it: one voice per person, as every count
        let rows: Vec<&R> = pp.rows().collect();
        let emitter: BTreeSet<R::Key> = core::iter::once(pr.signer().clone()).collect();
        members.contains(pr.signer()) || !persons_of(&rows, law, spec, &emitter, &members).is_empty()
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
    let Some(pid) = a.answers().filter(|_| a.seat_kind() == SeatKind::Accept && a.signer() == k) else {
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
    if widening.is_some_and(|w| w.obj().as_ref() != Some(&obj) || (role_of(w).is_some() && role_of(w) != role_of(pr))) {
        return Err(Refusal::AcceptanceMismatch);
    }
    // the key's live replies to the proposal, judged over these rows (CC 3.1.3.2, #121): a withdrawn acceptance is
    // no acceptance (a live decline then declines; none: `membership_acceptance_withdrawn`, terminal), and a live
    // decline beside a live acceptance is both replies in the past
    let declined = reply_held(g, rows, k, pid, SeatKind::Decline);
    if reply_withdrawn(g, rows, a) {
        return Err(if declined { Refusal::Declined } else { Refusal::AcceptanceWithdrawn });
    }
    if declined {
        return Err(Refusal::ReplyConflict);
    }
    // (2): not withdrawn by its emitter (the ordinary `withdraws`), and (3), (4): the widening before its end
    if proposal_withdrawn(g, rows, pid, pr) {
        return Err(Refusal::ProposalExpired);
    }
    match (pr.expires(), widening) {
        (None, _) => return Err(Refusal::ProposalExpired),
        (Some(e), Some(w)) if w.asserted().is_none_or(|t| t >= e) => return Err(Refusal::ProposalExpired),
        _ => {}
    }
    // the vouch: its emitter an active member at the head it names (Q11: that head, no instant), or a founder where
    // the group counts its founders ([`counted_body`])
    let vouched = proposal_vouched(g, rows, law, spec, pi, pr, &obj);
    if !vouched {
        return Err(Refusal::ProposalUnresolved);
    }
    // (5): the acceptance is unspent: no widening in the past already seated its key by it
    let spent = rows.iter().any(|&q| {
        let q = g.row(q);
        widening.is_none_or(|w| q.id() != w.id())
            && q.seat_kind() == SeatKind::Offer
            && q.conf() == Some(Conf::Group)
            && q.obj().as_ref() == Some(&obj)
            && q.to().contains(k)
            && q.names().contains(a.id())
    });
    if spent {
        return Err(Refusal::AcceptanceUnresolved);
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
/// `not_a_proposal`).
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
    /// A concluded widening seats the invitee through this proposal: it cites an acceptance of the proposal, over the
    /// proposal's group, and is not one of a contested pair. Several can stand (two acceptances of one proposal, each
    /// spent by its own widening; a contest a deciding row ended): the id is the least, a listing choice, the state
    /// the same whichever is named.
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
    /// The state's token: `waits`, `not_a_proposal`, `withdrawn`, `contested`, `declined`, `joined`, `accepted`,
    /// `expired`, `pending`.
    pub fn as_str(&self) -> &'static str {
        match self {
            ProposalState::Waits(_) => "waits",
            ProposalState::NotAProposal => "not_a_proposal",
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
/// answerable of a row not held or no proposal), `Joined` (a concluded widening seated the invitee through it: the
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
    if !proposal_vouched(g, rows, law, spec, pi, pr, &obj) {
        return ProposalState::NotAProposal;
    }
    // the acceptances of this proposal that admit (the door's `Ok`), and the widenings that cite one and seat
    let admitting: Vec<&R> = live_replies(g, rows, k, proposal, SeatKind::Accept)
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
                    && a.signer() == k
                    && a.answers() == Some(proposal)
                    && w.names().contains(a.id())
            })
    };
    // a widening of a contested pair seats nobody
    let contested = Seats::new(c, law, spec, None).contested().clone();
    let joined = rows
        .iter()
        .map(|&q| g.row(q))
        .filter(|w| cites_any(w) && !contested.iter().any(|(a, b)| a == w.id() || b == w.id()))
        .map(|w| w.id())
        .min();
    if let Some(w) = joined {
        return ProposalState::Joined(w.clone());
    }
    if proposal_withdrawn(g, rows, proposal, pr) {
        return ProposalState::Withdrawn;
    }
    let accepted = reply_held(g, rows, k, proposal, SeatKind::Accept);
    let declined = reply_held(g, rows, k, proposal, SeatKind::Decline);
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
fn contested_pairs<R: SeatRow>(c: &Concluded<'_, R>, void: &dyn Fn(usize) -> bool) -> Vec<(usize, usize)> {
    let g = &c.g;
    let cites = |i: usize, k: &R::Key| -> Vec<R::Id> {
        let r = g.row(i);
        r.names()
            .iter()
            .filter(|n| {
                g.idx(n).is_some_and(|a| {
                    let a = g.row(a);
                    a.seat_kind() == SeatKind::Accept && a.answers().is_some() && a.signer() == k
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
) -> bool {
    if owner_is_person(law, rows, gate.unwrap_or(rows), owner) {
        return true;
    }
    if registered_agents(law, rows.iter().copied()).contains(owner) {
        return false;
    }
    rows.iter().copied().any(|g| {
        let obj = Obj::Row(g.id().clone());
        founding(g)
            && kind_of(law, get, &obj) == Some(CommunityKind::Voice)
            && g.scope().is_some_and(|sc| voice_holds(&obj, sc.as_ref(), owner))
    })
}

/// A key an owner binding may name as owner (CC 3.2, "Who owns a key": the owner is an adult, "a `federation_keys`
/// identity with `user` in its `identity_type` that is not itself steward-bound"): it has a concluded `user`
/// registration among `rows`, the set an owner reading reads ([`SeatRow::user_registration`]; a set holding `accord_holder` beside `user` counts, one of
/// `accord_holder` alone does not) SIGNED BY THE OWNER KEY ITSELF (the identity type is the key's own record: a
/// registration another key signed over it states nothing the key said, so it is no `user` registration of the
/// key), and is not itself steward-bound, which here is: a concluded owner offer of its own over itself naming
/// another key as owner, with no ADMITTED withdrawal of it ([`withdrawal_admitted`]: a concluded withdrawal its
/// signer may make; a withdrawal that is no end of the binding frees nothing). A minor band on record (the text
/// counts a binding whose owner a row places in a minor band for nothing) is not read; an owner with no band counts
/// (a limit).
///
/// The registration takes either of two shapes, one row one seat kind: the `registered` offer over the key (a node's,
/// an agent's, a later record's), or, for a person's own genesis `key:record`, the FOUNDING of their self roster
/// ([`self_founding`] of scope `self`: an `Offer` of `Conf::Own` over its own row, `to` the key, signed by it; a
/// voice's founding is no person's federation record: room keys own by their own route, [`Seats::owner_qualifies`] (b)).
/// Each states [`SeatRow::user_registration`] and is the owner key's own. `gate` is the set the registration is read
/// over (`rows` unless [`owner_at_rows`] gives the whole concluded set a reader holds: T1 clarification, 2026-12-04); it
/// reads that a registration is HELD and no end of anything.
fn owner_is_person<R: SeatRow>(law: &SeatLaw, rows: &[&R], gate: &[&R], owner: &R::Key) -> bool {
    let o: ObjOf<R> = Obj::Key(owner.clone());
    // `gate`: the rows the registration is read over (the set read, or the whole set a reader holds); the binding and its
    // withdrawal stay in `rows`
    let registered = gate.iter().any(|&q| {
        q.user_registration()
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
    registered && !bound
}

/// Whether withdrawal `w` of row `t` is one the seat rule admits: its signer signed `t` or, for an offer, is a key it
/// seats (the one test the Withdraw arm of [`seat_rule`] applies before it concludes one).
fn withdrawal_admitted<R: SeatRow>(t: &R, w: &R) -> bool {
    signed_by(t, w.signer()) || (t.seat_kind() == SeatKind::Offer && t.to().contains(w.signer()))
}

/// An owner-binding row: an offer of scope `owner` (one row, the owned key's statement and the owner's).
fn binding_row<R: SeatRow>(t: &R) -> bool {
    t.seat_kind() == SeatKind::Offer && t.scope().is_some_and(|s| s.as_ref() == "owner")
}

/// The rows of `w`'s own past that concluded in `c` (`w` itself is not among them: a reading of persons over a past
/// that held the withdrawal would read the withdrawal again).
fn past_rows<'a, R: SeatRow>(c: &Concluded<'a, R>, w: &R) -> Vec<&'a R> {
    let wi = c.g.idx(w.id());
    c.cs().iter().copied().filter(|&q| wi.is_some_and(|wi| c.g.in_past(q, wi))).map(|q| c.g.row(q)).collect()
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
    for k in left_in_past(&p, obj, "founder") {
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
    crate::layers::conclude(kept_rows, |p| seat_rule_with(p, law, spec, other, Some(&cache), None), root)
}

/// The members at a head, kept per (sorted heads, object, scope) for one [`conclude`].
struct MembersAt<R: SeatRow> {
    memo: RefCell<MembersMemo<R>>,
    // per (head, object, key): the seats that give the key `moderate` at the head, and the duty holders there
    standing: RefCell<StandingMemo<R>>,
    // the changes void for the counting rows being read (innermost last; [`void_changes`]), and for the reader the
    // rows are concluded for ([`for_reader`])
    void: RefCell<Vec<BTreeSet<<R as Row>::Id>>>,
    rvoid: RefCell<BTreeSet<<R as Row>::Id>>,
    // per election seating: its election's key, its electorate and its set, read over its own past
    // keyed by the seating, the rows of its past, and the taken view it was read under (election::ViewKey): never
    // by the seating alone, since one memo serves several readings (a reader's line, the roster's void, a sub-set)
    views: RefCell<BTreeMap<election::ViewKey<R>, election::View<R>>>,
    // the concurrent founders' amendments the reader holds ([`held_pairs`]): each line's later founders' count reads
    // the founders common to the two (C2)
    rpairs: RefCell<Vec<HeldPair<R>>>,
    // the seat ends behind the reader's line ([`reader_ends`]): no vacancy end for it (H4, the election)
    pub(crate) rends: RefCell<BTreeSet<<R as Row>::Id>>,
    // a roster merge's count on one named tip: the tip it is counted at (its heads read as that tip alone, and it
    // seats no key of its own there: counted as an admission at the tip is)
    merge_tip: RefCell<Option<<R as Row>::Id>>,
    // a re-count on growth ([`recount_on_growth`]): the heads the count is read at, the newest counted changes over
    // the grown rows, in place of the row's own
    recount_heads: RefCell<Option<Vec<<R as Row>::Id>>>,
    // the rival self-roster foundings for the reader ([`reader_rivals`]): they, and every row over them, conclude
    // nothing for it
    rrivals: RefCell<BTreeSet<<R as Row>::Id>>,
    // the rows the roster does not take for the reading in hand (the roster's own S'' void, for every reader, and the
    // reader's line): with `rvoid` and `rends`, what the election's close leaves out ([`election`]'s `taken`)
    untaken: RefCell<BTreeSet<<R as Row>::Id>>,
    // the one authority gate's answer per row ([`authority_gate`]): a row's gate reads only its own past (a Seats
    // built over it), so it is kept per row and per reading state (the void, the reader's ends, rivals and untaken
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
}

/// What [`Persons`] reads of its rows, by id: the rosters, the revoked keys, the agents and the founders.
type PersonsCore<R> = (
    BTreeMap<<R as Row>::Key, Vec<<R as Row>::Id>>,
    BTreeSet<<R as Row>::Key>,
    BTreeSet<<R as Row>::Key>,
    BTreeSet<<R as Row>::Key>,
);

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
    Vec<<R as Row>::Id>,
    Option<<R as Row>::Id>,
    Option<Vec<<R as Row>::Id>>,
    Vec<(<R as Row>::Id, <R as Row>::Id)>,
);

/// Two concurrent founders' amendments a reader holds: their ids, the keys the two seat, and the room.
type HeldPair<R> = (<R as Row>::Id, <R as Row>::Id, BTreeSet<<R as Row>::Key>, ObjOf<R>);

impl<R: SeatRow> MembersAt<R> {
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
type StandingMemo<R> = BTreeMap<(<R as Row>::Id, Vec<<R as Row>::Id>, ObjOf<R>, <R as Row>::Key), StandingAt<R>>;

impl<R: SeatRow> Default for MembersAt<R> {
    fn default() -> Self {
        MembersAt {
            memo: RefCell::default(),
            standing: RefCell::default(),
            void: RefCell::default(),
            rvoid: RefCell::default(),
            views: RefCell::default(),
            rpairs: RefCell::default(),
            rends: RefCell::default(),
            merge_tip: RefCell::default(),
            recount_heads: RefCell::default(),
            rrivals: RefCell::default(),
            untaken: RefCell::default(),
            gates: RefCell::default(),
            regates: Rc::default(),
            persons: RefCell::default(),
            lone_acts: RefCell::default(),
            stands: RefCell::default(),
        }
    }
}

impl<R: SeatRow> MembersAt<R> {
    /// The key a gate answer is kept under: `id`, `duty`, and every reading state a Seats build reads.
    fn gate_key(&self, id: &R::Id, duty: bool, past: Vec<R::Id>) -> GateKey<R> {
        (
            id.clone(),
            duty,
            past,
            self.current_void().into_iter().collect(),
            self.rends.borrow().iter().cloned().collect(),
            self.rrivals.borrow().iter().cloned().collect(),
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
    let Some(cache) = cache else { return members_at(p, law, spec, obj, heads, scope) };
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
    // the heads' seats are read with the acceptances and withdrawals of the row's own past (members_at_c): those
    // rows are part of the key
    let g = p.graph();
    let mut own: Vec<R::Id> = p
        .ancestors()
        .iter()
        .map(|&q| g.row(q))
        .filter(|q| matches!(q.seat_kind(), SeatKind::Accept | SeatKind::Withdraw))
        .map(|q| q.id().clone())
        .collect();
    own.sort();
    let void: Vec<R::Id> = cache.current_void().into_iter().collect();
    let key = (hs, own, void, obj.clone(), String::from(scope));
    if let Some(m) = cache.memo.borrow().get(&key) {
        return m.clone();
    }
    let m = members_at_c(p, law, spec, obj, heads, scope, Some(cache));
    cache.memo.borrow_mut().insert(key, m.clone());
    m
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

/// The keys holding [`AGENT`] over `obj` at the heads: on the roster, and in no count. Empty with no row of that
/// scope among `p`'s.
fn agents_at_with<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    cache: Option<&MembersAt<R>>,
) -> BTreeSet<R::Key> {
    let mut out = BTreeSet::new();
    for sc in [AGENT, NODE] {
        if p.rows().any(|q| q.scope().is_some_and(|s| s.as_ref() == sc)) {
            out.extend(members_at_with(p, law, spec, obj, heads, sc, cache));
        }
    }
    // an agent registered, whatever scope it was admitted under, is in no count either (the one recognition)
    out.extend(registered_agents(law, p.rows()));
    out
}

/// [`members_at`] of `scope` less the agents at the same heads: the keys a count of the room is taken of.
/// Every count of a room is by person (CC 4.5.13: an agent "has no vote"), so an agent's key is no voice and
/// is not counted over, whatever other seat it holds.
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
    persons(m, &agents_at_with(p, law, spec, obj, heads, cache))
}

/// The `founder` seats held at the row's heads, less those whose leaving is in its past: what "stalled" reads,
/// whatever scope the row itself is counted in (the model's `members_at(.., "founder") - count_left(.., "founder")`).
fn founders_at<R: SeatRow, S: CutSpec<R>>(p: &Past<'_, '_, R>, law: &SeatLaw, spec: &S) -> BTreeSet<R::Key> {
    let r = p.row();
    let Some(obj) = r.obj() else { return BTreeSet::new() };
    let scope = "founder";
    let mut mem = persons_at_with(p, law, spec, &obj, r.head(), scope, None);
    for k in left_in_past(p, &obj, scope) {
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
        for k in count_left(p, law, &over, counted) {
            mem.remove(&k);
        }
    }
    mem
}

/// The keys a count over `scope` at `obj` leaves out for a leaving in its row's past `p`: the leaving of that seat
/// ([`left_in_past`]), and for a count over the duty holders (or a family's founder role, which ends with any leaving
/// of the key), the end of the key's stay as a member ([`stay_ended_in_past`]). The one reading, for every count and
/// for a merge tip's departed founders.
pub fn count_left<R: SeatRow>(p: &Past<'_, '_, R>, law: &SeatLaw, obj: &ObjOf<R>, scope: &str) -> BTreeSet<R::Key> {
    let mut out = left_in_past(p, obj, scope);
    // a count over the duty holders: a holder whose own end of its stay as a member is in the row's past
    let duties: Vec<&str> = match obj {
        Obj::Row(i) => p.get(i).map_or(Vec::new(), |g| g.duties().iter().map(|d| d.as_ref()).collect()),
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
        let chs: Vec<&R> = p.rows().filter(|q| change(law, *q, obj, room.as_deref())).collect();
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
fn change<R: SeatRow>(law: &SeatLaw, q: &R, obj: &ObjOf<R>, room: Option<&[&str]>) -> bool {
    if LineSpec::<R>::counted_act(&SeatLine, q).is_some_and(|(o, _)| o == *obj) {
        return true;
    }
    room.is_some_and(|declared| own_conferral(law, q, obj, declared))
}

/// A self roster's landed lone-path window over `obj` is a counted change of it, as the counted eviction or addition
/// it is (a head a later count names, H1): a landing that says `landed` of a [`SeatRow::evicts`] or [`SeatRow::adds`]
/// opener over `obj`, held in `p`.
fn landed_change<R: SeatRow>(p: &Past<'_, '_, R>, q: &R, obj: &ObjOf<R>) -> bool {
    q.landing().is_some_and(|(op, says)| {
        says.as_ref() == "landed"
            && p.get(op).is_some_and(|o| (o.evicts().is_some() || o.adds().is_some()) && o.obj().as_ref() == Some(obj))
    })
}

/// A one-key conferral of a duty over a room: an offer of `Conf::Own` or `Conf::Seat` over `obj`, not its founding
/// row, of a duty scope (`declared`: the room's declared duties). An own offer of any other scope is no counted
/// change.
fn own_conferral<R: SeatRow>(law: &SeatLaw, q: &R, obj: &ObjOf<R>, declared: &[&str]) -> bool {
    q.seat_kind() == SeatKind::Offer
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
    newer_head_in_past_g(p, law, obj, heads, void, &|_| true)
}

/// [`newer_head_in_past_v`], a counted change standing only where `stands` says it does: the head rules' one reading
/// of a self roster's change (a head only where it has landed over `p`, [`change_landed`]; the model's `change(q, obj,
/// by)` with `by`). Every other change stands as it concluded. A change that does not stand is no head of the row and
/// need not be named; a row naming it as a head names a row that is no change, and is refused.
fn newer_head_in_past_g<R: SeatRow>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    obj: &ObjOf<R>,
    heads: &[R::Id],
    void: &BTreeSet<R::Id>,
    stands: &dyn Fn(&R) -> bool,
) -> bool {
    // the named heads are an antichain: a named head in another named head's past is refused, not dropped
    if heads.iter().any(|a| heads.iter().any(|b| a != b && p.past(a, b))) {
        return true;
    }
    let heads: Vec<&R::Id> = heads.iter().filter(|h| !void.contains(*h)).collect();
    let room = room_in(p, obj);
    if heads.iter().any(|&h| {
        *obj != Obj::Row(h.clone())
            && !p
                .get(h)
                .is_some_and(|q| (change(law, q, obj, room.as_deref()) && stands(q)) || landed_change(p, q, obj))
    }) {
        return true;
    }
    p.rows().any(|q| {
        ((change(law, q, obj, room.as_deref()) && stands(q)) || landed_change(p, q, obj))
            && !heads.iter().any(|&h| h == q.id() || p.past(q.id(), h))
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
        fs.iter().any(|f| count_under(p, law, spec, cache, f, void))
    } else {
        !fs.is_empty() && fs.iter().all(|f| count_under(p, law, spec, cache, f, void))
    }
}

/// [`count_met`]'s count under one policy in force `f`.
fn count_under<R: SeatRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
    f: &InForce<'_, R>,
    void: &BTreeSet<R::Key>,
) -> bool {
    let r = p.row();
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
        let Some((author, v)) = lift_voices_with(p, law, spec, cache) else { return false };
        // the members are persons: the key removed is an agent's, no voice and not counted over; the base is the
        // persons at both heads ([`lift_base`])
        let mem = lift_base(p, law, spec, &obj, cache);
        // the author is not among the members the majority is taken of, and its own keys are the author: the
        // objections and the members by person, the author apart by person
        let rows: Vec<&R> = p.rows().collect();
        let pp = Persons::over_in(&rows, law, spec, Some(&obj), kv_of::<R, _>(spec), cache);
        let (mem, v) = pp.count(&mem, &v, None, &[author]);
        return count_of(pol, is_offer, to, &mem, &v, None, |_| 0);
    }
    if pol == Some(Policy::Ranked) {
        // the election's seating (C1 to C5): its electorate read at its election's vacancy, not at a head
        return is_offer && election::count(p, law, spec, cache);
    }
    let mut mem = count_members_in(p, law, spec, cache, f.body);
    if let Some((m, n)) = f.infra {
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
            let pp = Persons::over_in(&rows, law, spec, Some(&obj), kv_of::<R, _>(spec), cache);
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
    let pp = Persons::over_in(&rows, law, spec, Some(&obj), kv_of::<R, _>(spec), cache);
    let vot: BTreeSet<R::Key> =
        mem.iter().filter(|k| !(void.contains(*k) || drop_to && to.contains(*k))).cloned().collect();
    let key_mem = mem;
    let (mem, v) = pp.count(&key_mem, &voices_with(r, p, spec), Some(&vot), &[]);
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
    // an election's opening is counted by its own rule (rules 1 and 2 of the election close)
    if r.seat_kind() == SeatKind::ElectionOpen {
        return election::open_concludes(p, law, spec, cache);
    }
    let by: BTreeMap<&R::Id, &R> = p.rows().map(|q| (q.id(), q)).collect();
    // a rival founding concludes nothing for the reader whose line took up another of the identity's, and neither
    // does everything built on it ([`reader_rivals`])
    if let Some(cache) = cache {
        let rivals = cache.rrivals.borrow();
        if !rivals.is_empty() && rival_row(r, &by, &rivals) {
            return false;
        }
    }
    if end_of_ended(p, law, spec, &by, r) {
        return false; // (2): no second end of a seat
    }
    match r.seat_kind() {
        SeatKind::Offer | SeatKind::Unseat => {
            let is_offer = r.seat_kind() == SeatKind::Offer;
            let conf = r.conf();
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
                        // one self roster per identity (G1, ruled): a second founding of a self roster by an identity
                        // whose roster is in the row's past is a rival founding and concludes nothing; no key
                        // re-founds itself, or adds a device, by founding
                        if is_offer
                            && self_founding(law, r)
                            && p.rows().any(|q| q.signer() == r.signer() && self_founding(law, q))
                        {
                            return false;
                        }
                        if is_offer && agents_only_founding(law, r, p) {
                            return false; // no person signs: its `moderate` is unheld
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
                            if pp.named(r.signer()).iter().any(|g| g != r.signer()) {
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
                    let ok = if newer_head_in_past_g(p, law, &obj, r.head(), &cache.current_void(), &landed)
                        || (is_offer && !admission_stands(p, law, spec, r, &obj, cache))
                    {
                        false
                    } else if !is_offer && lone_removal(r, p, law, spec, Some(cache)) {
                        true // CC 4.5.13: a moderator, an agent's key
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
        SeatKind::Accept => match r.of() {
            None => true,
            Some(o) => by.get(o).is_some_and(|o| o.to().contains(r.signer())),
        },
        SeatKind::Withdraw if r.target().is_none() && r.resigns() => resignation_concludes(p, law, spec, &by, r, cache),
        SeatKind::Withdraw => match r.target().and_then(|t| by.get(t)) {
            Some(t) => {
                let admitted = if binding_row(*t) {
                    binding_voice(law, spec, *t, r, &|| p.rows().collect())
                } else {
                    withdrawal_admitted(*t, r)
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
                if !community(&by, &room) {
                    return true;
                }
                let named: Vec<R::Id> = r
                    .names()
                    .iter()
                    .filter(|n| {
                        room == Obj::Row((*n).clone())
                            || by.get(*n).is_some_and(|q| change(law, *q, &room, Some(declared(&by, &room).as_slice())))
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
        _ => other(p),
    }
}

/// A seat a row ends, for rule (2): the key, the scope, the object.
type EndedSeat<'a, R> = (&'a <R as Row>::Key, Option<&'a str>, Option<ObjOf<R>>);

/// The seats row `r` ends (rule (2)): an unseat, each key it names in its scope; a withdrawal, the seat its
/// target gives (its signer's own where it holds it, else every key the target seats), in [`end_scope`]'s
/// scope. A removal of an agent's key is none here: a lone one may be lifted or fall out of force, and then it
/// ended nothing.
fn ends_of<'a, R: SeatRow>(by: &BTreeMap<&R::Id, &'a R>, r: &'a R) -> Vec<EndedSeat<'a, R>> {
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
                SeatKind::Offer if t.to().contains(r.signer()) => alloc::vec![(r.signer(), sc, t.obj())],
                SeatKind::Offer => t.to().iter().map(|k| (k, sc, t.obj())).collect(),
                _ => Vec::new(),
            }
        }
        _ => Vec::new(),
    }
}

/// The seats (key, scope, object) row `r` ends, as the seat model reads ends (`ends_of`), owned: the one read of
/// ends for [`crate::trust_rows`]. `by` looks a row up among those held.
pub fn ended_seats<'a, R: SeatRow>(
    by: &BTreeMap<&R::Id, &'a R>,
    r: &'a R,
) -> Vec<(R::Key, Option<String>, Option<ObjOf<R>>)> {
    ends_of(by, r).into_iter().map(|(k, sc, o)| (k.clone(), sc.map(String::from), o)).collect()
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
    let seats = ends_of(by, r);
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
            let sc = concluded_over(p.rows());
            Seats::build(&sc, law, spec, None, None, None).dropped
        });
        !dropped.contains(q.id())
    };
    seats.iter().all(|(k, sc, obj)| {
        p.rows().any(|q| {
            ends_of(by, q).iter().any(|e| e.0 == *k && e.1 == *sc && e.2 == *obj)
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
    row_of(by, obj).is_some_and(|g| agent_voice_founding(law, g))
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
                && w.signer() == k
                && stay_end(law, by, w, &|a| p.get(a.id()).is_some() && p.past(a.id(), w.id())).as_ref() == Some(obj)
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
    let sc = concluded_over(p.rows());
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
    let sc = concluded_over(p.rows());
    let seats = Seats::build(&sc, law, spec, None, None, cache);
    // the holders are persons: an agent holding a duty is no holder this count reads
    let held = persons(seats.holders("duty", &obj, None), &seats.holders(AGENT, &obj, None));
    // and a lone holder with an offer of a duty seat standing confers no other alone
    held.len() == 1 && held.contains(r.signer()) && !lone_offer_stands(law, p, r, &held)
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
    let sc = concluded_over(p.rows());
    let sole = Seats::build(&sc, law, spec, None, None, None);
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

// the roster over `rows`, each taken as concluded, as `members_at` reads a past: no reader, every removal as made
fn roster_over<R: SeatRow, S: CutSpec<R>>(
    rows: Vec<&R>,
    law: &SeatLaw,
    spec: &S,
    room: &ObjOf<R>,
    scopes: &[String],
) -> BTreeSet<R::Key> {
    let sc = concluded_over(rows);
    let none: BTreeSet<R::Id> = BTreeSet::new();
    let seats = Seats::build(&sc, law, spec, None, Some(&none), None);
    roster_keys(&seats, room, scopes)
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
///   a self roster's lone-path window by its `landed` landing; a founding row seats its signing founders;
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
    let c = seats.c;
    let g = &c.g;
    let x = g.idx(row)?;
    if !c.concluded(x) {
        return None;
    }
    let xr = g.row(x);
    let kind = xr.seat_kind();
    if !matches!(kind, SeatKind::Offer | SeatKind::Accept | SeatKind::Withdraw | SeatKind::Unseat)
        && xr.landing().is_none()
    {
        return Some(RosterChange::Other);
    }
    let void = |j: usize| seats.stale.contains(&j) || seats.dropped.contains(g.row(j).id());
    if void(x) {
        return Some(RosterChange::Other);
    }
    let before: Vec<&R> = c.cs().iter().copied().filter(|&j| g.in_past(j, x) && !void(j)).map(|j| g.row(j)).collect();
    let mut after = before.clone();
    after.push(xr);
    let scopes = roster_scopes(seats.law, &seats.by, room);
    let b = roster_over(before, seats.law, seats.spec, room, &scopes);
    let a = roster_over(after, seats.law, seats.spec, room, &scopes);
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
    Some(match (added.is_empty(), removed.is_empty()) {
        (true, true) => RosterChange::Other,
        (false, false) => RosterChange::Both { admitted: added, removed },
        (false, true) => RosterChange::Admission(added),
        (true, false) if kind == SeatKind::Withdraw && removed.len() == 1 && removed.contains(xr.signer()) => {
            RosterChange::Resignation(xr.signer().clone())
        }
        (true, false) => RosterChange::Removal(removed),
    })
}

/// Every concluded row of `seats` that changes `room`'s roster ([`roster_change`] not [`RosterChange::Other`]), with
/// its change, in index order. `seat.py`'s `roster_changes`.
pub fn roster_changes<R: SeatRow, S: CutSpec<R>>(
    seats: &Seats<'_, '_, R, S>,
    room: &ObjOf<R>,
) -> Vec<(R::Id, RosterChange<R::Key>)> {
    let g = &seats.c.g;
    seats
        .c
        .cs()
        .iter()
        .filter_map(|&i| {
            let id = g.row(i).id();
            roster_change(seats, room, id).filter(|ch| *ch != RosterChange::Other).map(|ch| (id.clone(), ch))
        })
        .collect()
}

/// The concluded rows of `seats` whose change unseats a key of `room`'s roster ([`RosterChange::unseats`]: a
/// removal, a resignation, or a roster version that removes), in index order: the room's own part of
/// [`room_removals`], which a writer's mint must cover. A resignation is among them (CC 5.1: "Once a member
/// leaves, subsequent content is sealed under a key that member cannot derive"; CC 4.4.3.22). `seat.py`'s
/// `roster_removals`.
pub fn roster_removals<R: SeatRow, S: CutSpec<R>>(seats: &Seats<'_, '_, R, S>, room: &ObjOf<R>) -> Vec<R::Id> {
    roster_changes(seats, room).into_iter().filter(|(_, ch)| ch.unseats()).map(|(id, _)| id).collect()
}

/// **The removals a writer's mint in `room` must have in its past** (CC 4.4.3.22; [`crate::epoch::seal_under`]), in
/// index order: `room`'s own [`roster_removals`], and those of the self or voice roster of each key on `room`'s roster
/// in `seats` (each roster the key holds a live seat of over the concluded rows, as the person map reads it): "A device
/// revoked from a member who stays is a removal for this purpose": an occurrence evicted from its person's self roster,
/// or in a private room a room key evicted from its voice. Only the rosters of the keys seated now are read; a member
/// since removed has its room removal among the first. Present each member's self or voice roster rows among the rows
/// (WIRE_MAP section 8, (2)). `seat.py`'s `room_removals`.
pub fn room_removals<R: SeatRow, S: CutSpec<R>>(seats: &Seats<'_, '_, R, S>, room: &ObjOf<R>) -> Vec<R::Id> {
    let c = seats.c;
    let g = &c.g;
    let mut out: BTreeSet<R::Id> = roster_removals(seats, room).into_iter().collect();
    let scopes = roster_scopes(seats.law, &seats.by, room);
    let members = roster_keys(seats, room, &scopes);
    let rows: Vec<&R> = c.cs().iter().map(|&i| g.row(i)).collect();
    let (rosters, _) = rosters_by_key(&rows, seats.law, seats.spec, &|_, _, _| true);
    let mut objs: BTreeSet<ObjOf<R>> = BTreeSet::new();
    for k in &members {
        for f in rosters.get(k).into_iter().flatten() {
            let o = Obj::Row(f.id().clone());
            if o != *room {
                objs.insert(o);
            }
        }
    }
    for o in &objs {
        out.extend(roster_removals(seats, o));
    }
    c.cs().iter().map(|&i| g.row(i).id()).filter(|id| out.contains(*id)).cloned().collect()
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
