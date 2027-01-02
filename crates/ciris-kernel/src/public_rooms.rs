//! Public rooms (ROADMAP step 4): who may read a room's rows, and the rules a public room adds to a private one.
//! The reference is `models/causal_kernel/public_rooms.py`; the rules page is `models/causal_kernel/PUBLIC_ROOMS.md`, each rule with
//! its quotation; checked by `check_public_rooms.py` and `models/tla/PublicRooms.tla`. The eight questions the page asked were answered by
//! the Constitution session on 2027-01-01 (CIRISConstitution#338, "Public rooms: the eight answers"); each answer is in the function it
//! decides.
//!
//! One function for each question, and none of them repeats what the private answer already gives: where a public room answers as a private
//! room does, the host calls the same function it called before ([`crate::audience::place`] for a row's placement and audience,
//! [`crate::audience::receives`] for whether a node is in an audience, [`crate::copy::route`] for what a node does with a row for a peer,
//! [`crate::key_grant::concludes`] for a key grant). Nothing here is read from a row but the few facts named in [`Version`] and the arguments:
//! the host reads the roster, the owner of a node, a trust set and a binding's life, as it already does.
//!
//! A room is read as its roster's (`Roster`) until the host states the founding record ([`reads`]): the fail-closed answer.
//!
//! | Question | Function |
//! |---|---|
//! | how the roster is seated | [`seating_of`] |
//! | who reads the content | [`reads`] |
//! | is a record's declaration refused | [`declaration`] |
//! | may a node serve a row of the room | [`serves`] |
//! | what is a request for a row answered | [`ask_row`] |
//! | may this asker read this row | [`may_read`] |
//! | does a joiner's acceptance count | [`acceptance_counts`] |
//! | which listings of a room are live | [`live_listings`] |
//! | which live listings does a reader see | [`listing_shown`] |
//! | is a row an item of the room | [`is_item`] |
//! | is an outsider's reply shown | [`reply_shown`] |
//! | what is a viewer's link to a stream | [`viewer_link`] |
//! | where is a holding claim placed, and does it count | [`holding`] |
//! | may a person take a seat | [`crate::age::public_seat`] (it asks the band, and no other source names the age module) |
//! | may a key publish a stream there | [`publisher_allowed`] |
//! | does a leaving force a new key | [`leave_forces_rotation`] |
//!
//! Not here, because the answer is the private one: what a node pushes to a peer ([`crate::copy::route`] is unchanged: a public room's
//! audience is still the roster's claimed nodes, and nothing is pushed to a node whose owner has not joined), and whether a key grant to a
//! viewer stands (`public_rooms.stream_grant` is [`crate::key_grant::concludes`]: a viewer is granted no key, and the grant to a recipient
//! with no seat is refused as before, `key_grant_recipient_not_seat`).

use crate::audience::{receives, AudienceRow, PersonsOf, Placed, Placement};
use alloc::collections::BTreeSet;
use alloc::vec::Vec;

/// How a community's roster is seated, as its record states `membership` (CC 3.1.3.2).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Seating {
    /// Room keys seat the roster.
    Private,
    /// Identity keys seat the roster.
    Public,
}

/// What a community record is (CC 3.1.3.2): the kinds that decide which declarations are refused.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// An ordinary community.
    Community,
    /// An `infrastructure` community.
    Infrastructure,
    /// A designated body (CC 4.3).
    Designated,
    /// A `self` room.
    SelfRoom,
    /// A `family`.
    Family,
}

/// The facts of one version of a room's record that this page reads. The host builds one from the row ([`version_of`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Version<'a> {
    /// What the record is.
    pub kind: Kind,
    /// The `membership` it states; `None`: it states none (it reads public).
    pub membership: Option<Seating>,
    /// The `cohort_subkind` it states, if any.
    pub cohort_subkind: Option<&'a str>,
}

/// The version of a room's record a row is, from the facts a row states ([`AudienceRow::declared_membership`],
/// [`AudienceRow::declared_subkind`]); the kind is the host's (it reads it from the record, as [`crate::seat`] does).
pub fn version_of<R: AudienceRow>(r: &R, kind: Kind) -> Version<'_> {
    Version { kind, membership: r.declared_membership(), cohort_subkind: r.declared_subkind() }
}

/// Who reads a room's content.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reading {
    /// Anyone, by asking a node whose owner is on the roster (`cohort_subkind: public`).
    Anyone,
    /// The roster's keys only: what every room was before this page.
    Roster,
}

impl Reading {
    /// The reading's word in the model.
    pub fn as_str(self) -> &'static str {
        match self {
            Reading::Anyone => "anyone",
            Reading::Roster => "roster",
        }
    }
}

/// A declaration the text refuses, with its token.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DeclarationRefusal {
    /// `membership_private_refused`: an `infrastructure` community or a designated body that declares `private` (at its founding and at a
    /// later version), and a record that states `membership: private` with `cohort_subkind: public` (the Constitution session's answer
    /// 5, CIRISConstitution#338: a public room seats identity keys, and its joiner's acceptance counts only from an announced key, which
    /// no room key is).
    PrivateRefused,
    /// `membership_not_a_community`: a `self` room or a `family` that carries `membership`.
    NotACommunity,
}

impl DeclarationRefusal {
    /// The refusal's token.
    pub fn as_str(self) -> &'static str {
        match self {
            DeclarationRefusal::PrivateRefused => "membership_private_refused",
            DeclarationRefusal::NotACommunity => "membership_not_a_community",
        }
    }
}

/// What a declaration concludes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Declared {
    /// The record stands.
    Stands,
    /// A later version that states another `membership` or another `cohort_subkind`: it concludes nothing (CC 3.1.3.2; answer 4).
    ConcludesNothing,
    /// The record is refused.
    Refused(DeclarationRefusal),
}

/// How the roster is seated, by the founding record alone: private only where it says so, and a record that states none reads public.
/// "A room is private or public by its founding record, and no record change moves it between the two" (CC 3.1.3.2). The reference is
/// `public_rooms.membership_of`. `_later` is not read: a later version that states another `membership` concludes nothing.
pub fn seating_of(founding: &Version<'_>, _later: &[Version<'_>]) -> Seating {
    if founding.membership == Some(Seating::Private) {
        Seating::Private
    } else {
        Seating::Public
    }
}

/// Who reads the room's content. The reference is `public_rooms.reads`.
///
/// `Anyone` where the FOUNDING record states `cohort_subkind: public`, else `Roster`. "`cohort_subkind` is read from the first version only,
/// for every subkind ... A later version that states another concludes nothing" (the Constitution session's answer 4 of 2027-01-01 on
/// CIRISConstitution#338), so `later` is not read. A founding record that states `membership: private` with `cohort_subkind: public` is
/// refused, `membership_private_refused` (answer 5): the room does not stand, and the host reads it as nobody's.
pub fn reads(founding: &Version<'_>, later: &[Version<'_>]) -> Result<Reading, DeclarationRefusal> {
    if founding.cohort_subkind != Some("public") {
        return Ok(Reading::Roster);
    }
    if seating_of(founding, later) == Seating::Private {
        return Err(DeclarationRefusal::PrivateRefused);
    }
    Ok(Reading::Anyone)
}

/// What a record's declaration concludes. `founding` is the founding record where `rec` is a later version, `None` where `rec` is the
/// founding record. The reference is `public_rooms.declaration_refused`.
///
/// An `infrastructure` community and a designated body "MUST declare `public`": one that declares `private` is refused, at its founding and
/// at a later version. A `self` room and a `family` carry no `membership`. "A later version of its record that states another `membership`
/// concludes nothing", and so does a later version that states another `cohort_subkind` (answer 4). A founding record that states `private`
/// and `cohort_subkind: public` is refused (answer 5).
pub fn declaration(rec: &Version<'_>, founding: Option<&Version<'_>>) -> Declared {
    let mem = rec.membership;
    if matches!(rec.kind, Kind::Infrastructure | Kind::Designated) && mem == Some(Seating::Private) {
        return Declared::Refused(DeclarationRefusal::PrivateRefused);
    }
    if matches!(rec.kind, Kind::SelfRoom | Kind::Family) && mem.is_some() {
        return Declared::Refused(DeclarationRefusal::NotACommunity);
    }
    if let Some(f) = founding {
        if mem.is_some_and(|m| m != f.membership.unwrap_or(Seating::Public)) {
            return Declared::ConcludesNothing;
        }
        if rec.cohort_subkind.is_some_and(|s| Some(s) != f.cohort_subkind) {
            return Declared::ConcludesNothing;
        }
    }
    let first = founding.unwrap_or(rec);
    if first.cohort_subkind == Some("public") && first.membership == Some(Seating::Private) {
        return Declared::Refused(DeclarationRefusal::PrivateRefused);
    }
    Declared::Stands
}

/// Why a node does not serve a row of the room.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NotServed {
    /// The node's owner is not on the roster (`public_room_not_a_member_node`): a refusal of the request, and of no row.
    NotAMembersNode,
}

impl NotServed {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            NotServed::NotAMembersNode => "public_room_not_a_member_node",
        }
    }
}

/// Whether the node asked serves a row of the room to anyone who asks: only a node whose owner is on the roster does. "Being in an
/// audience permits serving a row" (CC 2.7.5), and the audience is the roster's nodes (the Constitution session's answer 7): a node that is
/// not a member's keeps what it read for its own reading and serves nobody, so that a removal and a takedown are read as the room has them.
/// `held`: the node holds the row; it is not read, a holding serves nobody. The reference is `public_rooms.serves`.
pub fn serves<K: Ord>(roster: &BTreeSet<K>, owner_of_node: Option<&K>, _held: bool) -> Result<(), NotServed> {
    if owner_of_node.is_some_and(|o| roster.contains(o)) {
        Ok(())
    } else {
        Err(NotServed::NotAMembersNode)
    }
}

/// Whether the roster seats the asker: its own key is on the room's roster, or the owner of the node that asks is. The host's fact, read as
/// [`serves`] reads the node's owner; the host fills [`Asker::seated`] from it. The reference is `public_rooms.seated`.
pub fn seated<K: Ord>(roster: &BTreeSet<K>, asker: &K, owner_of_asker: Option<&K>) -> bool {
    roster.contains(asker) || owner_of_asker.is_some_and(|o| roster.contains(o))
}

/// Why a row is not read by an asker. Each is the answer to a REQUEST for a row, and none refuses a row.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NotRead {
    /// A row of a room read by its roster, whose placement is refused, waits or is undecided (`not_placed`: the kernel's own word, as before).
    NotPlaced,
    /// A public room's row that is not placed in the room, asked of a member's node (`public_room_row_not_placed`): a refusal of the request.
    /// The node "gives the same answer for a row it does not hold" (CC 3.2), so it tells no stranger of a row placed elsewhere.
    PublicRoomRowNotPlaced,
    /// A request of a public room's rows, made of a node that is not a member's (`public_room_not_a_member_node`): a refusal of the request. "A node
    /// outside the roster serves the room's rows to nobody" (CC 3.2).
    NotAMembersNode,
    /// The asker is not in the row's audience, in a room read by its roster (`not_audience`: as before).
    NotAudience,
}

impl NotRead {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            NotRead::NotPlaced => "not_placed",
            NotRead::PublicRoomRowNotPlaced => "public_room_row_not_placed",
            NotRead::NotAMembersNode => "public_room_not_a_member_node",
            NotRead::NotAudience => "not_audience",
        }
    }
}

/// How an asker reads a row.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Read {
    /// By asking a member's node: a row of a public room (the room's content, roster, votes, removals: every row placed in the room).
    OnAsk,
    /// By being in the row's audience, as before.
    ByAudience,
    /// Not read.
    No(NotRead),
    /// A member's node of a room read by its roster does not hold the row, or holds it for another audience, and the asker is one the roster seats: the node
    /// says that it holds no such row, the one answer for both ("A seated asker gets one answer for a row the node does not hold and for a row it holds for
    /// another audience", 2027-01-02, derived). No refusal of the request and no token: "The text names no token here" (P3 of the Constitution's session, 2027-01-02, CIRISConstitution#338, derived; the steward may
    /// overturn it, #328). A member told that they are not in the audience would read it as their removal. An asker the roster does not seat, and any asker of a public room, is answered
    /// the one answer whatever the node holds ([`NotRead::PublicRoomRowNotPlaced`] of a public room, [`NotRead::NotAudience`] of a room read by
    /// its roster, [`NotRead::NotAMembersNode`] at a node that is not a member's). The model answers `("not_held",)`.
    NotHeld,
}

/// Whether a row is a row of the room: [`crate::audience::place`] placed it in the room (`TargetedRoom`) and it names the room. It takes
/// in every kind of row placed there. A report filed privately with a duty holder is placed at `self` and is no row of the room
/// (answer 8). The reference is `public_rooms.in_room`.
pub fn in_room<R: AudienceRow>(room: &R::Id, row: &R, placed: &Placed<R::Id, R::Key>) -> bool {
    matches!(placed, Placed::Placed(Placement::TargetedRoom, _)) && row.room() == Some(room)
}

/// Who asks: the key of the node that asks, its owner as [`crate::audience::receives`] reads one, and the persons it reads.
pub struct Asker<'a, K> {
    /// The key that asks.
    pub key: &'a K,
    /// Its owner, if it has a live one ([`crate::seat::live_owner`]).
    pub owner: Option<&'a K>,
    /// The persons, as [`crate::audience::receives`] reads them.
    pub person: &'a PersonsOf<'a, K>,
    /// The roster seats the asker ([`seated`]): read only by a member's node of a room read by its roster, for a row it does not hold or holds for another
    /// audience ([`Read::NotHeld`]).
    pub seated: bool,
}

/// The answer to a request for a row of the room, asked of a node `node_serves` says is (or is not) a member's ([`serves`]). `held` is the row the
/// node holds and [`crate::audience::place`]'s answer for it, or `None` where the node holds no such row. The reference is `public_rooms.ask_row`.
///
/// Every row placed in a public room is read by anyone who asks a member's node ("A non-member ... may read the content and the roster by asking a
/// member's node", CC 3.2; "The only plaintext bodies at community scope are an authorized `infrastructure` community's and a `public` room's, decided
/// by the community record", CC 4.4.3.4: the answer 8 of 2027-01-01). Any other row, and every row of a room read by its roster, is read by the keys
/// of its audience, as before.
///
/// A member's node asked by an asker the roster seats ([`Asker::seated`]) in a room read by its roster, for a row it does not hold OR holds for another audience,
/// says that it holds no such row ([`Read::NotHeld`]): the answers P3 and "one answer" of 2027-01-02 (derived). In a public room that one answer is
/// [`NotRead::PublicRoomRowNotPlaced`] for every asker, a seated one too. Every other asker is answered as follows.
///
/// In a public room a row that is unplaced, placed elsewhere, or not held, asked by one outside its audience, is answered one way by a member's node,
/// [`NotRead::PublicRoomRowNotPlaced`], and one way by any other node, [`NotRead::NotAMembersNode`]: "a member's node gives the same answer for a row it
/// does not hold", because "an answer that tells a held row from an unknown one tells a stranger of a row placed elsewhere" (CC 3.2). An asker in the
/// audience of a row placed elsewhere reads it as before. A room read by its roster keeps its own words ([`NotRead::NotPlaced`], [`NotRead::NotAudience`]),
/// and a row it does not hold is answered `not_audience`, as a row the asker is not in the audience of is.
pub fn ask_row<R: AudienceRow>(
    reading: Reading,
    room: &R::Id,
    held: Option<(&R, &Placed<R::Id, R::Key>)>,
    asker: &Asker<'_, R::Key>,
    node_serves: bool,
) -> Read {
    let public = reading == Reading::Anyone;
    let stranger = || {
        Read::No(match (public, node_serves) {
            (false, _) => NotRead::NotAudience,
            (true, true) => NotRead::PublicRoomRowNotPlaced,
            (true, false) => NotRead::NotAMembersNode,
        })
    };
    // ONE ANSWER for a row the node does not hold and for a row it holds for another audience (the Constitution's session, 2027-01-02, CIRISConstitution#338,
    // derived): "A seated asker gets one answer for a row the node does not hold and for a row it holds for another audience." In a public room that answer is
    // `public_room_row_not_placed`, for every asker ([`stranger`]); in a room read by its roster, asked of a member's node by an asker the roster seats, it is
    // [`Read::NotHeld`] (P3): no refusal, and no word that a row is held for an audience the asker is not in.
    let told_not_held = node_serves && asker.seated && !public;
    let Some((row, placed)) = held else {
        return if told_not_held { Read::NotHeld } else { stranger() };
    };
    let Placed::Placed(_, audience) = placed else {
        return if public { stranger() } else { Read::No(NotRead::NotPlaced) };
    };
    if public && in_room(room, row, placed) {
        return if node_serves { Read::OnAsk } else { Read::No(NotRead::NotAMembersNode) };
    }
    if receives(audience, asker.key, asker.person, asker.owner) {
        Read::ByAudience
    } else if told_not_held {
        Read::NotHeld
    } else {
        stranger()
    }
}

/// Whether `asker` may read `row` of the room, asked at a node `node_serves` says is (or is not) a member's ([`serves`]): [`ask_row`] for a row the node
/// holds. `placed` is [`crate::audience::place`]'s answer for the row. The reference is `public_rooms.may_read`.
pub fn may_read<R: AudienceRow>(
    reading: Reading,
    room: &R::Id,
    row: &R,
    placed: &Placed<R::Id, R::Key>,
    asker: &Asker<'_, R::Key>,
    node_serves: bool,
) -> Read {
    ask_row(reading, room, Some((row, placed)), asker, node_serves)
}

/// One node of a joiner's key, as the host reads it: the node's owner-binding, if it has one.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct JoinerNode {
    /// The binding is live (its owner is live: [`crate::seat::live_owner`]).
    pub live: bool,
    /// The row is an owner binding ([`crate::audience::is_owner_binding`]).
    pub owner_binding: bool,
    /// Where [`crate::audience::place`] places the binding: `Commons` is the federation; `None`: it is not placed.
    pub placed: Option<Placement>,
}

/// Whether a joiner's acceptance counts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Acceptance {
    /// It counts.
    Counts,
    /// The key has no occurrence on a node with a live federation-scope owner-binding (`membership_acceptance_unannounced`): the acceptance is NOT COUNTED.
    /// The row is kept and is never refused ("A row is never refused for what another row says", CC 2.7.3); the widening that cites it concludes nothing.
    Unannounced,
}

impl Acceptance {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            Acceptance::Counts => "counts",
            Acceptance::Unannounced => "membership_acceptance_unannounced",
        }
    }
}

/// Whether the joiner's acceptance counts. A private room has no such rule. In a public room "a joiner's acceptance counts only from a key
/// whose occurrence sits on a node with a live federation-scope owner-binding" (CC 4.4.3.6): `nodes` are the nodes the key has an
/// occurrence on that have a binding. The reference is `public_rooms.acceptance_counts`.
pub fn acceptance_counts(reading: Reading, nodes: &[JoinerNode]) -> Acceptance {
    if reading != Reading::Anyone {
        return Acceptance::Counts;
    }
    if nodes.iter().any(|n| n.live && n.owner_binding && n.placed == Some(Placement::Commons)) {
        Acceptance::Counts
    } else {
        Acceptance::Unannounced
    }
}

/// A `community:listing` row of one room, as the host reads it (CC 3.1.1).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Listing<I> {
    /// The row's id.
    pub id: I,
    /// The listings it supersedes. A later listing that names both of two live ones settles them.
    pub supersedes: Vec<I>,
    /// Its signer held the duty when it signed.
    pub duty: bool,
    /// It is withdrawn.
    pub withdrawn: bool,
}

/// A `regard:*` row about a listing, as the host reads it (CC 3.1.9.3, CC 3.2).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Regard<I, K> {
    /// Its signer.
    pub signer: K,
    /// It is positive.
    pub positive: bool,
    /// It is withdrawn.
    pub withdrawn: bool,
    /// Its family is `regard:room` (a regard of another subject lists nothing).
    pub about_room: bool,
    /// [`crate::audience::place`] places it at federation scope (`Commons`).
    pub at_federation: bool,
    /// The listing rows it names, by id.
    pub names: Vec<I>,
}

/// The live listings of a room, by id, sorted: signed while the signer held the duty, not withdrawn, and named by no later listing as its
/// `supersedes` ("one live row per community", CC 3.1.1). Two listings that neither supersedes both stand, and a later listing that
/// names both settles it: "A reader is shown each only through a regard for that very row" (CC 3.2), so nothing picks one (the answer 6).
/// The reference is `public_rooms.live_listings`.
pub fn live_listings<I: Ord + Clone>(listings: &[Listing<I>]) -> Vec<I> {
    let superseded: BTreeSet<&I> = listings.iter().flat_map(|l| l.supersedes.iter()).collect();
    let mut live: Vec<I> = listings
        .iter()
        .filter(|l| !superseded.contains(&l.id) && !l.withdrawn && l.duty)
        .map(|l| l.id.clone())
        .collect();
    live.sort();
    live
}

/// The live listings shown to a reader whose trust set is `trust`, sorted; empty: the room is listed for nobody. "A node lists a room for a
/// reader only where a key in that reader's trust set holds a positive `regard:room` row, placed at federation scope, on that room's
/// listing" (CC 3.2): a regard names a live listing by its id and shows that row only. The reference is `public_rooms.listing_shown`.
pub fn listing_shown<I: Ord + Clone, K: Ord>(
    listings: &[Listing<I>],
    regards: &[Regard<I, K>],
    trust: &BTreeSet<K>,
) -> Vec<I> {
    live_listings(listings)
        .into_iter()
        .filter(|id| {
            regards.iter().any(|r| {
                r.about_room
                    && trust.contains(&r.signer)
                    && r.positive
                    && !r.withdrawn
                    && r.at_federation
                    && r.names.contains(id)
            })
        })
        .collect()
}

/// Whether a row is an item of the room: a row [`crate::audience::place`] placed in the room, naming it, signed by a member ("An item of a
/// public room is a content row at `cohort_scope: community` with the room's `community_id`, authored by a member", CC 3.2), as a private
/// room's is. A non-member's reply is its own federation-scope row and is no item. The reference is `public_rooms.is_item`.
pub fn is_item<R: AudienceRow>(room: &R::Id, row: &R, placed: &Placed<R::Id, R::Key>, signer_on_roster: bool) -> bool {
    signer_on_roster && in_room(room, row, placed)
}

/// Whether an outside reply is shown to a reader: its author is in the reader's trust set, or seated in a room the reader reads
/// (`rosters_read`): "A key enters a reader's view only through an edge of the reader's trust set or a seat in a room the reader reads"
/// (CC 3.2). The reference is `public_rooms.reply_shown`.
pub fn reply_shown<K: Ord>(author: &K, trust: &BTreeSet<K>, rosters_read: &[&BTreeSet<K>]) -> bool {
    trust.contains(author) || rosters_read.iter().any(|r| r.contains(author))
}

/// A leg of a viewer's link to a stream.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ViewerLeg {
    /// The viewer asks a node.
    Ask,
    /// The viewer sends media to the node.
    Send,
    /// The node relays the viewer's frames to anyone.
    Relay,
}

/// What a viewer's link to a stream of a public room is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Link {
    /// The node answers the viewer's request, downstream only.
    ServedDown,
    /// The link is closed (`closed`).
    Closed,
    /// The room is not public: it has no viewer with no seat.
    NotAsked,
}

impl Link {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            Link::ServedDown => "served_down",
            Link::Closed => "closed",
            Link::NotAsked => "not_asked",
        }
    }
}

/// What a viewer's link to a live stream of a public room is (the Constitution session's answer 1): "its own request to a member's node,
/// answered downstream only: the viewer sends no media and is relayed to nobody". A public room's stream "is not sealed"; no grant is made
/// to a viewer ([`crate::key_grant::concludes`] is unchanged and refuses one); "an inbound link from a non-member is closed" (CC 5.3.3.5)
/// is said of the members' call legs. The reference is `public_rooms.viewer_link`.
pub fn viewer_link(reading: Reading, node_is_members: bool, leg: ViewerLeg) -> Link {
    if reading != Reading::Anyone {
        return Link::NotAsked;
    }
    match leg {
        ViewerLeg::Ask if node_is_members => Link::ServedDown,
        _ => Link::Closed,
    }
}

/// A holding claim of an item of the room: where it is placed, and whether it counts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Holding {
    /// Where the claim is placed: `Commons` (federation scope) in a public room, `TargetedRoom` in any other.
    pub placement: Placement,
    /// It counts: the node's owner is on the roster.
    pub counts: bool,
}

/// Where a holding claim (`custody:ack`) is placed and whether it counts. "The roster's nodes hold the bytes, and the holding claims are
/// placed at federation scope" (the answer 2 of 2027-01-01): a reader outside finds a member's node to ask by them. "There is no non-member
/// holder of community bytes" stands: a claim counts only from a node whose owner is on the roster. A room that is not public places its
/// claims at the room's scope. The reference is `public_rooms.holding`.
pub fn holding(reading: Reading, holder_owner_on_roster: bool) -> Holding {
    Holding {
        placement: if reading == Reading::Anyone { Placement::Commons } else { Placement::TargetedRoom },
        counts: holder_owner_on_roster,
    }
}

/// The answer to whether a person may take a seat in a public room ([`crate::age::public_seat`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Seat {
    /// The seat is open: the person's own node signs the acceptance.
    Open,
    /// The person's band does not read `adult`: the node signs no acceptance and reports `public_seat_band_not_adult` to that person's own surface
    /// alone (CC 3.4.13). It is a REPORT, not a refusal of a row: "A signer that declines to sign makes no row, and nothing is refused" (CC 2.7.3). No
    /// other node is told it.
    BandNotAdult,
}

impl Seat {
    /// The token of the report, or `None` where the seat is open.
    pub fn token(self) -> Option<&'static str> {
        match self {
            Seat::Open => None,
            Seat::BandNotAdult => Some("public_seat_band_not_adult"),
        }
    }
}

/// Whether a key may bind a stream of a public room as its publisher.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Publisher {
    /// The room is not public: its streams are the room's, and this page does not ask.
    NotAsked,
    /// A member seated on the roster.
    Allowed,
    /// Refused, `av_binding_publisher_not_member` (CC 5.3.3.5).
    NotMember,
}

impl Publisher {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            Publisher::NotAsked => "not_asked",
            Publisher::Allowed => "allowed",
            Publisher::NotMember => "av_binding_publisher_not_member",
        }
    }
}

/// May a key bind a stream of a public room as its publisher: "The publisher of a stream there MUST be a member seated on the room's roster.
/// A binding by a key that is not is refused, `av_binding_publisher_not_member`" (CC 5.1). The reference is `public_rooms.publisher_allowed`.
pub fn publisher_allowed(reading: Reading, publisher_on_roster: bool) -> Publisher {
    match (reading, publisher_on_roster) {
        (Reading::Roster, _) => Publisher::NotAsked,
        (Reading::Anyone, true) => Publisher::Allowed,
        (Reading::Anyone, false) => Publisher::NotMember,
    }
}

/// Who leaves.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Leaver {
    /// A viewer of a stream: holds no leaf.
    Viewer,
    /// A member removed from the roster.
    Member,
}

/// Whether a leaving forces a new key. "For such streams a viewer's leaving MUST NOT force rotation, since a viewer holds no leaf";
/// "Rotation-on-removal remains MANDATORY for every gated roster" (CC 5.1). In a room read by its roster a viewer has a seat, so it is a
/// member: a leaving forces one. The reference is `public_rooms.leave_forces_rotation`.
pub fn leave_forces_rotation(reading: Reading, who: Leaver) -> bool {
    match who {
        Leaver::Viewer => reading != Reading::Anyone,
        Leaver::Member => true,
    }
}
