//! Where a row is placed and who it is for, family by family (CC 3.4.5.1, CC 5.2).
//!
//! The table is the family model's placement cells (the Constitution's `manifests/family_model.json`), derived and
//! pinned by `tools/family_placement.py` into `data/family_placement.json` and [`FAMILIES`]. The reference is
//! `models/causal_kernel/audience.py`, checked by `check_audience.py`; `tests/audience.rs` replays its fixture.
//!
//! **An audience is keys.** The room's roster ([`crate::seat::Seats::roster`]), the signer's own keys, the keys a
//! row names. Which nodes a key's rows go to (its claimed nodes) is the store's.
//!
//! * **Family.** A row's family is matched against the table's patterns: a segment `{name}` matches one segment, a
//!   final `*` one or more; the pattern with the most literal segments that matches decides. No pattern:
//!   [`Refusal::FamilyUnknown`]; two that tie: [`Refusal::FamilyAmbiguous`] ([`family_in`]).
//! * **Placement.** The cohort scope a row states is its placement ([`SCOPES`]): `self` is self_collective,
//!   `family` targeted_family, `community` and `affiliations` targeted_room, `species`, `biosphere` and
//!   `federation` commons, and `addressed` a row for the keys it names (0.6.12: on the wire an addressed row states
//!   `self` and names one recipient, [`AudienceRow::recipient`]; where its family's cell allows `addressed` and not
//!   `self` it is placed addressed, at the signer's self and the recipient). A family on the default takes any of the
//!   first four, chosen for each row; a family the CC table pins takes only the placements its cell names
//!   ([`Refusal::PlacementNotAllowed`]). A family whose cell is not table data is [`Placed::Undecided`], naming
//!   the family: no default is taken for it.
//! * **Key rows** (0.5.3; CC 3.1.3: "A key record is placed at federation scope, and a room key's record is placed
//!   in its room"; "A revocation is placed where the record of the key it revokes is placed"). A key record states no
//!   cohort scope; its payload carries `room` iff the key is a room key. So a row of a key family ([`KEY_FAMILIES`])
//!   whose caller presents [`AudienceRow::key_room`] is placed by the PRESENCE of that `room`, never by a scope word:
//!   [`KeyRoom::Room`] is a targeted room placement over that room, [`KeyRoom::Absent`] the commons; a revocation
//!   presents the revoked key's record's, or [`KeyRoom::RecordNotHeld`] ([`Refusal::FollowsNotHeld`] until it is
//!   held). A row presenting none (the default) is placed by its scope, as before 0.5.3.
//! * **A genesis bundle and what it cites** (0.5.3; CC 5.4.6: "The holders' key records and the roster version that
//!   seats them are public rows of this set"). A bundle is no row: [`bundle_placed`], the commons. A row any held
//!   bundle of the lineage cites, the one in force or a superseded one, marked by its caller
//!   ([`AudienceRow::cited_by_bundle`]), is placed at the commons ahead of its family's cell; a family no pattern
//!   matches is still refused. Which bundles are held is the caller's.
//! * **A row that states no placement** (0.6.11; CC 2.6.1.11: "A row the first bundle of a lineage names MAY state no
//!   `cohort_scope` ... A bundle Valid under the reader's anchor places such a row at `federation`, and a bundle merely
//!   held places nothing"). [`AudienceRow::stated_scope`] answers `None` for such a row (default `Some(scope())`: nothing
//!   moves for an implementer that does not present it), and [`placement_of`] reads it over [`AudienceRow::genesis`]: an
//!   accord invocation or lifecycle row at `federation` FIRST (never waiting, never refused); a key record or seat binding
//!   at `federation` where a [`Genesis::Valid`] bundle names it, else [`Placed::WaitBundle`]; any other row
//!   [`Refusal::PayloadInvalid`] (`edition2_payload_invalid`, detail `cohort_scope`, CC 2.6.1.11). A placement VALUE is no door refusal: a row that states one is placed by it.
//! * **An identity occurrence** (0.5.4; ruling 2026-12-02). An identity occurrence's audience is the `cohort_scope` it
//!   states, like every row: [`place`] reads it so. CC 5.4.6's sentence that it "is placed at the cohorts its owner's
//!   bindings are placed at" is the PRODUCER's duty (it states the scope its bindings are placed at), not a reader's
//!   derivation. [`place_occurrence`] (0.5.4, which derived a set of cohorts from the owner-binding rows the caller
//!   passes, [`OccurrenceOwner`]) is deprecated in favour of [`place`]; the placement set, the `left_out` list and the
//!   owner's self composition it carried are kept for callers that still use them.
//! * **Audience.** Every audience holds the signer and the keys the row names. Self_collective: the signer's own
//!   keys. Targeted: the room's roster; a row there may name only keys that were members at its own head
//!   ([`Joins::at_head`]; [`Refusal::NamedOutsideAudience`]), so its placement never changes with a later removal
//!   or admission, and names its room ([`Refusal::NoRoom`]). The check reads the parties a row names, never its
//!   producer: its signer, and the person its signer counts as ([`PersonsOf::voice`], 0.5.4), are not held to it
//!   (CC 2.1: "A row placed at a targeted scope (`family`, `community`, `affiliations`) names its own producer in
//!   `attested_key_id` and the party it is about in `subject_key_ids`", save where its family's table names another party
//!   there, CC 2.6.1.4; ruled 2026-11-30), so a room key's own record is placed in its room. The keys a seat offer
//!   or unseat over the room seats or removes, and the invitee a membership proposal over it names ([`seats_of`],
//!   derived from the row, never stated) are always within its audience, ahead of that rule: a pending admission
//!   names its joiner, a proposal its invitee, a removal its removed key. The roster
//!   is the roster as it stands (CC 5.2:
//!   a member removed later is owed nothing further; one admitted later is owed the older rows too, sealed by keys
//!   it lacks: see below). Commons: everyone. Addressed: the keys it names.
//! * **An in-room owner binding** (0.6.10; persist K21; CC 3.1.3.2, CC 3.2): a node's or an agent's room key is no voice
//!   and no member, and the binding that owns it is a row of the room that names it. The key a binding owns
//!   ([`AudienceRow::owned_key`], on a row [`is_owner_binding`] recognises) is within its audience, ahead of
//!   `named_within`, and so is reached by [`receives`] as a key of the audience; any other key the binding names is held
//!   to `named_within` as before.
//! * **Copy** ([`audiences`], [`carried`]: the Constitution's proposal c). Carriage is of rows: a room row is
//!   carried by a concluded room row of its room to that row's audience on the room's current roster; nothing
//!   reaches a key off the roster; a self or addressed row is carried only by a concluded row of its own signer or
//!   that signer's person; the carrier's signer is already in the row's audience; a key grant is never carried,
//!   and is served per its placement (the content's scope), opened only by the key it names.
//!   A refused or undecided row carries nothing and receives nothing.
//! * **Served is not readable.** `history_on_join` changes no audience: a later joiner is served the older room
//!   rows, sealed by keys it lacks (the tier gives the current epoch's key only, CC 4.4.3.16). `full` acts only on
//!   a kept stream, through its producer's own key grants within the catch-up bound: the caller's ([`history_of`]).

use crate::Wait;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

#[rustfmt::skip]
#[path = "audience_table.rs"]
mod table;
pub use table::{
    BLIND, DUTY_SEAT_FAMILIES, FAMILIES, FAMILY_MODEL_SHA256, FOLLOWS, PERMISSION_FAMILIES, SCOPES, SEAT_FAMILIES,
};

/// How a row of a `follows` family is placed against the row it follows ([`FOLLOWS`], [`follow`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Follows {
    /// At the followed row's own scope: its placement and its audience (the content a custody row holds, the stream a
    /// head heads). The follower's own placement must equal the followed row's and its own audience lie within the
    /// followed row's (by persons); its ANSWER is the followed row's: it inherits the followed row's audience
    /// ([`follow`]), and [`audiences`] keeps it tracking that audience as the copy rule widens it.
    Same,
    /// At that scope or narrower: an audience within the followed row's (a duty on the permission it attaches to).
    Narrower,
}

/// The key grant family's pattern: a row that resolves to it is never carried.
pub const KEY_GRANT: &str = "key_grant:{axis}";

/// The key families: a row of one whose caller presents [`AudienceRow::key_room`] is placed by it (CC 3.1.3), its
/// scope not read. The crate's reading of the text, not table data: the table's cells for both (`targeted_room`,
/// `commons`) are unchanged.
pub const KEY_FAMILIES: &[&str] = &["key:record", "key:revocation"];

/// What a key record says of its room: its payload `room`, present iff the key is a room key (CC 2.6.1.4's table of
/// the record's members: "Its presence makes the record a room key's"). On a key revocation, the same of the record
/// of the key it revokes (CC 3.1.3), which the caller finds by the revoked key.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum KeyRoom<'a, I> {
    /// The record carries no `room`: placed at federation scope, the commons.
    Absent,
    /// The record carries `room`, this room (the room's derived id, as [`AudienceRow::room`] gives a room): placed in
    /// it, as a targeted row of that room.
    Room(&'a I),
    /// On a revocation: the record of the key it revokes is not held, so where it is placed is not known. Refused
    /// [`Refusal::FollowsNotHeld`]: it waits for the record, as a following row waits for the row it follows.
    RecordNotHeld,
    /// On a revocation: the held records of the key it revokes name two different rooms. Refused
    /// [`Refusal::FollowsAmbiguous`]: a room key MUST NOT be used in a second room (ruled 2026-11-30).
    TwoRooms,
}

/// The store's reading behind [`AudienceRow::key_room`] on a revocation (ruled 2026-11-30), over `rooms`: the `room`
/// of each held record of the revoked key, `None` for a record that carries none. No record held:
/// [`KeyRoom::RecordNotHeld`]. The NARROWER placement wins: where any record carries a room, [`KeyRoom::Room`] of
/// it; where two records name different rooms, [`KeyRoom::TwoRooms`]; where none carries one, [`KeyRoom::Absent`].
pub fn key_room_of_records<'a, I: PartialEq>(rooms: &[Option<&'a I>]) -> KeyRoom<'a, I> {
    if rooms.is_empty() {
        return KeyRoom::RecordNotHeld;
    }
    let mut found: Option<&'a I> = None;
    for &r in rooms.iter().flatten() {
        match found {
            Some(f) if f != r => return KeyRoom::TwoRooms,
            _ => found = Some(r),
        }
    }
    found.map_or(KeyRoom::Absent, KeyRoom::Room)
}

/// Where a row is placed.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Placement {
    /// The owner's own keys.
    SelfCollective,
    /// A family's members.
    TargetedFamily,
    /// A room's roster.
    TargetedRoom,
    /// Everyone.
    Commons,
    /// The keys the row names.
    Addressed,
}

impl Placement {
    /// The placement's word in the family model.
    pub fn word(self) -> &'static str {
        match self {
            Placement::SelfCollective => "self_collective",
            Placement::TargetedFamily => "targeted_family",
            Placement::TargetedRoom => "targeted_room",
            Placement::Commons => "commons",
            Placement::Addressed => "addressed",
        }
    }

    /// The placement a cohort scope word is ([`SCOPES`]).
    pub fn of_scope(scope: &str) -> Option<Placement> {
        SCOPES.iter().find(|(s, _)| *s == scope).map(|(_, p)| *p)
    }
}

/// A family's placement cell.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FamilyPlacement {
    /// The placements a row of the family may take.
    Allowed(&'static [Placement]),
    /// The cell is not table data (a code, prose or gap source): the Constitution has not stated it.
    Undecided,
}

/// A family's `blind` cell (CC 2.6.1.10): the members of a row of the family that may be blinded, so may not be
/// carried in clear ([`crate::blind`]). The table's, as the Constitution states it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Blind {
    /// The members the family blinds (none, for `[]`).
    Members(&'static [&'static str]),
    /// The cell is a gap: the Constitution has not stated the family's erasure route.
    Undecided,
}

/// A person reading, through the seat model's ONE persons function (key-person): `voice`, the person a key counts as
/// ([`crate::seat::Persons::voice`]; `None` for a key of two persons, an agent's key, a key that revoked itself, an
/// evicted genesis key), and `keys`, a person's live keys ([`crate::seat::person_keys`]). No separate notion of a
/// person is kept here.
pub struct PersonsOf<'a, K> {
    /// The person a key counts as.
    pub voice: &'a dyn Fn(&K) -> Option<K>,
    /// A person's live keys.
    pub keys: &'a dyn Fn(&K) -> BTreeSet<K>,
}

/// Who a row is for.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Audience<K> {
    /// Every key.
    Everyone,
    /// These keys.
    Keys(BTreeSet<K>),
}

impl<K: Ord + Clone> Audience<K> {
    /// The key is in the audience.
    pub fn holds(&self, k: &K) -> bool {
        match self {
            Audience::Everyone => true,
            Audience::Keys(ks) => ks.contains(k),
        }
    }

    fn meet(&self, other: &Audience<K>) -> Audience<K> {
        match (self, other) {
            (Audience::Everyone, b) => b.clone(),
            (a, Audience::Everyone) => a.clone(),
            (Audience::Keys(a), Audience::Keys(b)) => Audience::Keys(a.intersection(b).cloned().collect()),
        }
    }

    fn join(&mut self, other: &Audience<K>) -> bool {
        match other {
            Audience::Everyone => {
                let was = matches!(self, Audience::Everyone);
                *self = Audience::Everyone;
                !was
            }
            Audience::Keys(b) => match self {
                Audience::Everyone => false,
                Audience::Keys(a) => {
                    let n = a.len();
                    a.extend(b.iter().cloned());
                    a.len() != n
                }
            },
        }
    }
}

/// Why a row is refused a placement.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// No family pattern matches the row's family.
    FamilyUnknown,
    /// The row states no cohort scope the table knows.
    ScopeUnknown,
    /// The family's cell does not take this placement.
    PlacementNotAllowed,
    /// A row's payload is invalid at the door, `edition2_payload_invalid`, with the member that is the fault as its
    /// detail ([`Refusal::detail`]). A row that states no `cohort_scope`, in a family none a genesis bundle may name
    /// unplaced (CC 2.6.1.11), is refused so with detail [`DETAIL_COHORT_SCOPE`]: Invalid, never waiting
    /// ([`placement_of`]).
    PayloadInvalid(&'static str),
    /// A targeted row names a key off the room's roster (CC 5.2).
    NamedOutsideAudience,
    /// A targeted row names no room.
    NoRoom,
    /// Two family patterns tie on the row's family.
    FamilyAmbiguous,
    /// A row of a `follows` family names no row it follows.
    FollowsNotNamed,
    /// The row it follows is not held.
    FollowsNotHeld,
    /// The row it follows is refused or undecided.
    FollowsUnplaced,
    /// It cites several rows, so names no one row it follows.
    FollowsAmbiguous,
    /// It is not at the placement of the row it follows.
    FollowsMismatch,
    /// Its audience is wider than the row it follows (its signer or a key it names is outside it).
    FollowsWider,
}

/// The detail of an `edition2_payload_invalid` refusal for a row stating no placement: the member at fault (CC 2.6.1.11).
pub const DETAIL_COHORT_SCOPE: &str = "cohort_scope";

impl Refusal {
    /// The refusal's detail, where it carries one: for `edition2_payload_invalid` the member at fault
    /// ([`DETAIL_COHORT_SCOPE`] for a row stating no placement).
    pub fn detail(self) -> Option<&'static str> {
        match self {
            Refusal::PayloadInvalid(d) => Some(d),
            _ => None,
        }
    }

    /// The refusal's name in the reference and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            Refusal::FamilyUnknown => "family_unknown",
            Refusal::ScopeUnknown => "scope_unknown",
            Refusal::PlacementNotAllowed => "placement_not_allowed",
            Refusal::PayloadInvalid(_) => "edition2_payload_invalid",
            Refusal::NamedOutsideAudience => "named_outside_audience",
            Refusal::NoRoom => "no_room",
            Refusal::FamilyAmbiguous => "family_ambiguous",
            Refusal::FollowsNotNamed => "follows_not_named",
            Refusal::FollowsNotHeld => "follows_not_held",
            Refusal::FollowsUnplaced => "follows_unplaced",
            Refusal::FollowsAmbiguous => "follows_ambiguous",
            Refusal::FollowsMismatch => "follows_mismatch",
            Refusal::FollowsWider => "follows_wider",
        }
    }
}

/// The answer for one row.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Placed<I, K> {
    /// Placed, with its audience.
    Placed(Placement, Audience<K>),
    /// Refused.
    Refused(Refusal),
    /// The family's placement cell is not table data: the family pattern.
    Undecided(&'static str),
    /// The placement waits: the members at the row's head cannot be read until the row `Wait` names is held
    /// ([`Joins::at_head`]'s `Err`). Never a verdict: no refusal, and no audience, is concluded from a row not held;
    /// hold the row and ask again when the named row arrives.
    Wait(Wait<I>),
    /// The row states no cohort scope, and no bundle Valid under the reader's anchor names it yet ([`placement_of`],
    /// [`Needs::GenesisBundle`]): no refusal and no end, and no row to name. Ask again when such a bundle is held.
    WaitBundle,
}

/// What a later member receives of the rows before its join (CC 2.1, CC 4.4.3.16).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum History {
    /// The rows before the join too.
    Full,
    /// Only the rows from the join (the default).
    FromJoin,
}

impl History {
    /// The value's word on the wire.
    pub fn from_word(w: &str) -> Option<History> {
        match w {
            "full" => Some(History::Full),
            "from_join" => Some(History::FromJoin),
            _ => None,
        }
    }
}

/// How the room's members joined, the caller's: read for a targeted row's audience.
pub struct Joins<'a, I, K> {
    /// The `history_on_join` the room's record states, where it states one (an unknown word: none). It changes no
    /// audience; [`history_of`] reads it for a kept stream.
    pub history: &'a dyn Fn(&I) -> Option<History>,
    /// The members of the room at the row's own head ([`crate::seat::members_at`]), which `named_within` reads.
    /// No fallback to the current roster: that would make a row's placement change with a later removal. `Err`: the
    /// head's members cannot be read until the named row is held ([`crate::seat::members_at_row`]'s own `Err`); the
    /// placement then waits ([`Placed::Wait`]), and is never refused or emptied for a head not held.
    pub at_head: &'a dyn Fn(&I, &I) -> Result<BTreeSet<K>, Wait<I>>,
}

/// What a seat row is to the room it names.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SeatAct {
    /// A seat offer: its `to` are seated.
    Offer,
    /// An unseat: its `to` are removed.
    Unseat,
    /// A membership proposal over the room: its `to` is the invitee, named within the audience and owed the row (the
    /// members co-sign the widening that cites it, the joiner accepts it); it seats nobody.
    Propose,
}

/// A row as this module reads it. The caller has verified and decoded it.
pub trait AudienceRow {
    /// The row's digest; also a room's id.
    type Id: Ord + Clone;
    /// A key id.
    type Key: Ord + Clone;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// The row's concrete family name, for example `membership:acceptance` or `provenance:build_manifest:linux-x86_64`,
    /// never a registry pattern such as `membership:{stage}`: every table and leaf rule reads it.
    fn family(&self) -> &str;
    /// The cohort scope the row states, or `addressed`. Where the row states none ([`AudienceRow::stated_scope`]
    /// answers `None`) this is not read: [`placement_of`] reads the row.
    fn scope(&self) -> &str;
    /// The cohort scope the row states, `None` where it states none (0.6.11; CC 2.6.1.11: a row a genesis bundle names
    /// MAY state none; an accord invocation and an accord lifecycle row state none). Default: `Some(self.scope())`, so
    /// an implementer that does not present absence keeps every answer.
    fn stated_scope(&self) -> Option<&str> {
        Some(self.scope())
    }
    /// What the reader holds of the genesis bundles that name this row ([`Genesis`]), read by [`place`] only for a row
    /// that [`AudienceRow::stated_scope`] says states none. Default [`Genesis::Absent`].
    fn genesis(&self) -> Genesis {
        Genesis::Absent
    }
    /// The room or family a targeted row is in.
    fn room(&self) -> Option<&Self::Id>;
    /// The key that signed it.
    fn signer(&self) -> &Self::Key;
    /// The keys the row names: attested, subjects, `for_key_id`.
    fn named(&self) -> &[Self::Key];
    /// The one key a row that states `self` is addressed to (0.6.12; CC 5.1: "There is no `addressed` value of
    /// `cohort_scope`, so an addressed row is, on the wire, a row that states `self` and names one recipient"): its
    /// `for_key_id` where it carries one, else its `sub` (a Welcome's joiner). `None` where it names none, or more than
    /// one: this crate cannot tell a recipient from the other keys [`AudienceRow::named`] lists. Default: none, so a row
    /// of an addressed-only family stating `self` is refused ([`Refusal::PlacementNotAllowed`]), as before.
    fn recipient(&self) -> Option<&Self::Key> {
        None
    }
    /// The rows it names.
    fn names(&self) -> &[Self::Id];
    /// A version of a community's record: the `membership` it states (CC 3.1.3.2), `None` where it states none. Read by
    /// [`crate::public_rooms::version_of`] only; no placement reads it. Default: none stated, which reads as before.
    fn declared_membership(&self) -> Option<crate::public_rooms::Seating> {
        None
    }
    /// A version of a community's record: the `cohort_subkind` it states, `None` where it states none. Read by
    /// [`crate::public_rooms::version_of`] only. Default: none stated, so a room reads as its roster's, as before. (Not named
    /// `cohort_subkind`: [`crate::seat::SeatRow`] has a method of that name, and a row type that is both would be ambiguous.)
    fn declared_subkind(&self) -> Option<&str> {
        None
    }
    /// On a seat row: whether it is an offer or an unseat. `None` on every other row.
    fn seat_act(&self) -> Option<SeatAct> {
        None
    }
    /// On a seat row: the object it is over.
    fn obj(&self) -> Option<&Self::Id> {
        None
    }
    /// On a seat row: the keys it seats or removes.
    fn to(&self) -> &[Self::Key] {
        &[]
    }
    /// The row concludes.
    fn concluded(&self) -> bool;
    /// Whether the row cites a blob by digest (`evidence_refs`, CC 2.6.1.4), so that [`crate::copy::route`] over a link that
    /// wants bytes answers [`Route::Serve`](crate::copy::Route::Serve): the bytes are served under the row's own family and
    /// audience, `custody:{kind}` excepted (a custody row is never a route to bytes). Default: the four families of 0.8.4
    /// ([`crate::planes::blob_family`]); a host presenting a row of another family that cites a blob (`holon:claim`,
    /// `holon:stake`, the study families, `takedown_notice`, `mls:commit`, a `scores` row with `evidence_refs`) overrides it.
    /// The blob gates of [`crate::blob`] do not read it: a row presented as naming the digest serves.
    fn cites_blob(&self) -> bool {
        crate::planes::blob_family(self.family())
    }
    /// On a custody report: the content row its `evidence_refs` names (the blob's address, resolved by the caller).
    fn evidence(&self) -> Option<&Self::Id> {
        None
    }
    /// On a stream head: the stream it heads (its `sub`, resolved by the caller to the stream's row).
    fn stream(&self) -> Option<&Self::Id> {
        None
    }
    /// On a delegation: its `delegation_purpose`. Read by nothing since 0.5.1 (an owner binding is recognised by its
    /// family alone, [`crate::seat::owner_binding`]); kept so an adapter that presents it still builds.
    fn purpose(&self) -> Option<&str> {
        None
    }
    /// The rows it cites in `refs.also.cites`.
    fn cites(&self) -> &[Self::Id] {
        &[]
    }
    /// The row's own `history_on_join` (set per stream by its producer, CC 2.1), where it states one. A word the
    /// caller does not know ([`History::from_word`] gives none) is absent: the door refuses it.
    fn history_on_join(&self) -> Option<History> {
        None
    }
    /// On a key record: whether its payload carries `room`, and which room; on a key revocation: the same of the
    /// record of the key it revokes, read over its held records by [`key_room_of_records`] (CC 3.1.3). Read only on a key family
    /// ([`KEY_FAMILIES`]), where it decides the placement and [`AudienceRow::scope`] is not read. `None` (the
    /// default): not presented, and the row is placed by its scope as before 0.5.3, so an implementer that does not
    /// present it keeps every answer.
    fn key_room(&self) -> Option<KeyRoom<'_, Self::Id>> {
        None
    }
    /// The row is cited by any genesis bundle of the lineage that the store holds, the one in force or a superseded
    /// one (a verifier follows `prev` back to the first bundle and needs each predecessor and the records it cites;
    /// ruled 2026-11-30): in the bundle's `refs.also.cites`, which holds each holder's and each seat's key record,
    /// each named transparency service's, and each seat's binding (CC 2.6.1.4's bundle table). Such a row is served
    /// to anyone (CC 5.4.6), so [`place`] answers the commons for it ahead of its family's cell, its scope and its
    /// [`AudienceRow::key_room`]. Which bundles are held and of the lineage is the trust root's reading and the
    /// store's: this module reads only the mark. `false` (the default): every answer as before 0.5.3.
    fn cited_by_bundle(&self) -> bool {
        false
    }
    /// On an owner binding: its author, the owner, the key of the owner's statement (the binding is one row with two
    /// statements: the node key's, the presented [`AudienceRow::signer`], and the owner's). Read by
    /// [`place_occurrence`] for a binding at `self`, which is the owner's self. `None` (the default): not presented,
    /// and the binding is served to [`place`]'s narrower audience.
    fn binding_owner(&self) -> Option<&Self::Key> {
        None
    }
    /// On an owner binding (CC 3.2): the key it owns, the binding's subject (a node's or an agent's key). Read by
    /// [`place`] on an owner binding placed in a room: an IN-ROOM owner binding (CC 3.1.3.2: a node's room key "is a key
    /// owned in the room by a member's room key, through the in-room owner-binding", and "is neither a voice nor a
    /// member"; the owner signs it under its room key and the key owned cosigns) names a key that is on no roster, and
    /// that key is within the binding's audience, ahead of `named_within`. Only that key, and only on a row
    /// [`is_owner_binding`] recognises. `None` (the default): not presented, and every key the row names is held to
    /// [`Refusal::NamedOutsideAudience`] as before.
    fn owned_key(&self) -> Option<&Self::Key> {
        None
    }
    /// On a self roster's removal PROPOSAL ([`REMOVAL_PROPOSALS`]): the key it names as removed, which the caller reads from
    /// the proposal. The proposal, its held rows and landings, the answers over it and their withdrawals are owed to this
    /// key, live or not ([`audiences_owing`]); without it a removed key, no longer a key of its person, is owed none of
    /// them. `None` (the default): every answer as before.
    fn removal_target(&self) -> Option<&Self::Key> {
        None
    }
    /// The row is a withdrawal of the rows it names. Read only to find the withdrawals of an answer over a removal
    /// ([`audiences_owing`]). `false` (the default): none is read, and a withdrawal of an answer is owed as every row is.
    fn is_withdrawal(&self) -> bool {
        false
    }
}

/// Where a genesis bundle (typ `ceg-genesis-bundle/2`, CC 2.6.1.11) is placed: the commons, served to anyone. CC
/// 5.4.6 puts "the holders' key records and the roster version that seats them" in the set a stranger carries, and
/// the accord's roster version is its bundle. A bundle is a signed object, not a row: it has no family and no cell,
/// so it is never given to [`place`]; this is its answer. The rows it cites are marked by
/// [`AudienceRow::cited_by_bundle`].
pub fn bundle_placed<I, K>() -> Placed<I, K> {
    Placed::Placed(Placement::Commons, Audience::Everyone)
}

/// What a reader holds of the genesis bundles that name a row (CC 2.6.1.11).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Genesis {
    /// A bundle Valid under the reader's anchor names the row: it places the row at `federation`.
    Valid,
    /// A bundle is held that names the row and none is Valid under the anchor: "a bundle merely held places nothing".
    Held,
    /// No held bundle names the row.
    Absent,
}

/// What an unplaced row waits for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Needs {
    /// A genesis bundle Valid under the reader's anchor that names the row.
    GenesisBundle,
}

/// Where a row's placement is read from ([`placement_of`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reading<'a> {
    /// The scope the row is read at: the one it states, or `federation` (an accord row, or a row a Valid bundle names).
    At(&'a str),
    /// The row waits: no end, no refusal, until what it needs is held.
    Wait(Needs),
    /// The row is Invalid: it states no scope and may state none.
    Invalid,
}

/// The families that may state no `cohort_scope` where a genesis bundle names them: a key record, and a seat's binding
/// (an `identity:occurrence`). CC 2.6.1.11: "A key record or seat binding that states no `cohort_scope` waits on a Valid
/// bundle that names it; a row of any other family that states none is Invalid." `holders`, `serve_nodes` and
/// `transparency_services` are disjoint, so a bundle places each named row by its family and its author alone.
pub const BUNDLE_NAMED_FAMILIES: &[&str] = &["key:record", "identity:occurrence"];

/// An accord invocation (`accord:invoke:*`) or an accord lifecycle row (`accord:lifecycle`, `accord:lifecycle:*`):
/// closed payloads that state no `cohort_scope` (CC 2.6.1.11), read at `federation`.
pub fn is_accord_row(family: &str) -> bool {
    family == "accord:lifecycle" || family.starts_with("accord:invoke:") || family.starts_with("accord:lifecycle:")
}

/// Where a row's placement is read from, for a row that states a scope or none (0.6.11; CC 2.6.1.11, "What a bundle
/// carries and names"; the checked model `formal/root_placement/RootPlacement.tla`, `models/causal_kernel/root_placement.py`).
/// In this order:
/// 1. an accord invocation or accord lifecycle row is read at `federation` (the pre-signed halts never wait on a
///    bundle and are never refused for their placement);
/// 2. a row that states a scope is read at it: a placement value is no door refusal here (the one door rule is
///    `cohort_scope` present and paired with its group id, CC 2.1), so nothing in this reading refuses one;
/// 3. a row of [`BUNDLE_NAMED_FAMILIES`] stating none is read at `federation` where [`Genesis::Valid`], and otherwise
///    waits ([`Needs::GenesisBundle`]): no end and no refusal, a bundle merely held ([`Genesis::Held`]) places nothing;
/// 4. any other row stating none is Invalid (a bundle that names one concludes nothing, so no Valid bundle places it).
///
/// Which bundle is Valid under which anchor, and that it is the first of its lineage or names the row again, is the
/// trust root's (`genesis`'s input), never read here.
pub fn placement_of<R: AudienceRow>(r: &R, genesis: Genesis) -> Reading<'_> {
    if is_accord_row(r.family()) {
        return Reading::At("federation");
    }
    if let Some(s) = r.stated_scope() {
        return Reading::At(s);
    }
    if !BUNDLE_NAMED_FAMILIES.contains(&r.family()) {
        return Reading::Invalid;
    }
    match genesis {
        Genesis::Valid => Reading::At("federation"),
        Genesis::Held | Genesis::Absent => Reading::Wait(Needs::GenesisBundle),
    }
}

// the number of literal segments by which `pattern` matches `name`: each segment of the pattern is a literal, a
// `{placeholder}` (any one segment), or, as the last segment alone, `*` (one or more further segments). It walks
// both with no allocation (it was two `Vec`s of segments per pattern tried, issue 116).
fn matches(pattern: &str, name: &str) -> Option<usize> {
    // the pattern's own segments, less a last one that is `*`
    let (fixed, open) = match pattern.strip_suffix('*') {
        Some("") => (None, true),
        Some(rest) if rest.ends_with(':') => (Some(&rest[..rest.len() - 1]), true),
        _ => (Some(pattern), false),
    };
    let mut names = name.split(':');
    let mut lit = 0;
    if let Some(fixed) = fixed {
        for a in fixed.split(':') {
            let b = names.next()?;
            if a.starts_with('{') && a.ends_with('}') {
                continue;
            }
            if a != b {
                return None;
            }
            lit += 1;
        }
    }
    // a `*` wants a segment more; with none, the name has as many segments as the pattern
    match (open, names.next()) {
        (true, Some(_)) | (false, None) => Some(lit),
        _ => None,
    }
}

/// How a family name resolves against a table of patterns.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FamilyMatch<'t> {
    /// No pattern matches.
    None,
    /// The one pattern with the most literal segments, with its cell.
    One(&'t (&'t str, FamilyPlacement)),
    /// Two patterns tie on the name: refused ([`Refusal::FamilyAmbiguous`]).
    Tie,
}

/// How `name` resolves against `table`: the most literal segments among the patterns that match; two that tie
/// decide nothing.
pub fn family_in<'t>(table: &'t [(&'t str, FamilyPlacement)], name: &str) -> FamilyMatch<'t> {
    let mut best: Option<(usize, &'t (&'t str, FamilyPlacement))> = None;
    let mut tie = false;
    for f in table {
        if let Some(k) = matches(f.0, name) {
            match best {
                Some((b, _)) if k < b => {}
                Some((b, _)) if k == b => tie = true,
                _ => {
                    best = Some((k, f));
                    tie = false;
                }
            }
        }
    }
    match best {
        None => FamilyMatch::None,
        Some(_) if tie => FamilyMatch::Tie,
        Some((_, f)) => FamilyMatch::One(f),
    }
}

/// The family pattern that decides a family name in [`FAMILIES`], with its cell; `None` where none matches or two
/// tie.
pub fn family_of(name: &str) -> Option<&'static (&'static str, FamilyPlacement)> {
    match family_in(FAMILIES, name) {
        FamilyMatch::One(f) => Some(f),
        _ => None,
    }
}

/// The keys a seat offer or unseat over the row's own room seats or removes, or a membership proposal over it
/// invites (its `to`): derived from the row, never stated by the caller. Only a row of a seat family
/// ([`SEAT_FAMILIES`]: one whose seats a body confers) seats or invites anyone, so a content row cannot use `to` to pass `named_within`. Empty on every other row.
pub fn seats_of<R: AudienceRow>(r: &R) -> &[R::Key] {
    let seat_family = family_of(r.family()).is_some_and(|f| SEAT_FAMILIES.contains(&f.0));
    if seat_family && r.seat_act().is_some() && r.obj().is_some() && r.obj() == r.room() {
        r.to()
    } else {
        &[]
    }
}

/// The placement and audience of one row, before the copy rule. `roster` is the room's roster as
/// [`crate::seat::Seats::roster`] reads it over the rows held; `person` the keys of the signer's person.
///
/// For a row of a `follows` family ([`FOLLOWS`]) this is its OWN scope and never its answer: such a row is placed only
/// by [`follow`] over its followed row's answer (as [`audiences`] gives it, carriage included), which
/// [`place_following`] resolves for one row. A caller that reads `place` alone for a custody receipt or a stream head
/// serves it to the wrong keys (K17).
pub fn place<R: AudienceRow>(
    r: &R,
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
) -> Placed<R::Id, R::Key> {
    place_in(FAMILIES, r, roster, person, joins)
}

/// The leaves of a family the text alone places outside a group, as (family pattern, the `{stage}` values placed at
/// the commons): the table's cell has no per-leaf arm. CC 3.1.2.1: "Of the `membership` family, only a grant's
/// acceptance and its decline are placed outside a group." `audience.py`'s `OUTSIDE_GROUP`.
const OUTSIDE_GROUP: &[(&str, &[&str])] = &[("membership:{stage}", &["acceptance", "decline"])];

/// Whether a row of family pattern `fam`, named `name`, placed at `placement`, is refused by the text's leaf rule
/// ([`OUTSIDE_GROUP`]): at the commons, a stage the text does not place outside a group. `audience.py`'s
/// `leaf_refused`.
fn leaf_refused(fam: &str, name: &str, placement: Placement) -> bool {
    if placement != Placement::Commons {
        return false;
    }
    let Some(&(_, leaves)) = OUTSIDE_GROUP.iter().find(|(p, _)| *p == fam) else { return false };
    let Some(at) = fam.split(':').position(|s| s == "{stage}") else { return false };
    name.split(':').nth(at).is_none_or(|s| !leaves.contains(&s))
}

/// [`place`] over another table of family patterns: the pinned [`FAMILIES`] in use, a synthetic table in a test
/// (the pinned table has no undecided family since d5d42bf, so the Undecided path is tested this way).
pub fn place_in<R: AudienceRow>(
    table: &'static [(&'static str, FamilyPlacement)],
    r: &R,
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
) -> Placed<R::Id, R::Key> {
    place_with(table, r, roster, person, joins, &BTreeSet::new())
}

/// [`place_in`] with `may_name`: keys the row may name beyond the members at its own head, the keys the row it withdraws names ([`withdrawn_names`]).
/// `audience.py`'s `place(.., may_name)`.
fn place_with<R: AudienceRow>(
    table: &'static [(&'static str, FamilyPlacement)],
    r: &R,
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
    may_name: &BTreeSet<R::Key>,
) -> Placed<R::Id, R::Key> {
    let &(fam, cell) = match family_in(table, r.family()) {
        FamilyMatch::One(f) => f,
        FamilyMatch::None => return Placed::Refused(Refusal::FamilyUnknown),
        FamilyMatch::Tie => return Placed::Refused(Refusal::FamilyAmbiguous),
    };
    // a row a held genesis bundle of the lineage cites is served to anyone (CC 5.4.6), ahead of its family's cell
    if r.cited_by_bundle() {
        return bundle_placed();
    }
    // a key row the caller presents `key_room` for: the presence of the record's `room` selects (CC 3.1.3), and the
    // scope word is not read; any other row: its scope, and the room it states
    let key = if KEY_FAMILIES.contains(&fam) { r.key_room() } else { None };
    let (mut placement, room) = match key {
        Some(KeyRoom::Absent) => (Placement::Commons, None),
        Some(KeyRoom::Room(id)) => (Placement::TargetedRoom, Some(id)),
        Some(KeyRoom::RecordNotHeld) => return Placed::Refused(Refusal::FollowsNotHeld),
        Some(KeyRoom::TwoRooms) => return Placed::Refused(Refusal::FollowsAmbiguous),
        // a row that states no scope is read by `placement_of` (an accord row, a row a Valid bundle names, or none);
        // a row that states one is placed by it as before, whatever its value
        None => {
            let reading =
                if r.stated_scope().is_some() { Reading::At(r.scope()) } else { placement_of(r, r.genesis()) };
            match reading {
                Reading::At(s) => match Placement::of_scope(s) {
                    Some(p) => (p, r.room()),
                    None => return Placed::Refused(Refusal::ScopeUnknown),
                },
                Reading::Wait(_) => return Placed::WaitBundle,
                Reading::Invalid => return Placed::Refused(Refusal::PayloadInvalid(DETAIL_COHORT_SCOPE)),
            }
        }
    };
    let allowed = match cell {
        FamilyPlacement::Undecided => return Placed::Undecided(fam),
        FamilyPlacement::Allowed(a) => a,
    };
    // an ADDRESSED row is, on the wire, a row that states `self` and names one recipient (CC 5.1: "It is placed at
    // `self` with the joiner named, and is held by the committer's own nodes and the joiner alone"): where the family's
    // cell allows `addressed` and not `self`, such a row is placed addressed, at the signer's self and its recipient
    let as_self = placement == Placement::SelfCollective
        && !allowed.contains(&Placement::SelfCollective)
        && allowed.contains(&Placement::Addressed)
        && r.recipient().is_some()
        && r.stated_scope() == Some("self");
    if as_self {
        placement = Placement::Addressed;
    }
    if !allowed.contains(&placement) || leaf_refused(fam, r.family(), placement) {
        return Placed::Refused(Refusal::PlacementNotAllowed);
    }
    let mut keys: BTreeSet<R::Key> = r.named().iter().cloned().collect();
    keys.insert(r.signer().clone());
    if as_self {
        keys = BTreeSet::new();
        keys.insert(r.signer().clone());
        keys.extend(r.recipient().cloned());
        if let Some(p) = (person.voice)(r.signer()) {
            keys.extend((person.keys)(&p));
        }
        return Placed::Placed(placement, Audience::Keys(keys));
    }
    match placement {
        Placement::Commons => return Placed::Placed(placement, Audience::Everyone),
        Placement::SelfCollective => {
            if let Some(p) = (person.voice)(r.signer()) {
                keys.extend((person.keys)(&p));
            }
        }
        Placement::Addressed => {}
        Placement::TargetedFamily | Placement::TargetedRoom => {
            let Some(room) = room else { return Placed::Refused(Refusal::NoRoom) };
            // WHO IS OWED: the current roster (CC 5.2 as ruled: a row is owed to the roster as it stands when the
            // node replicates; a member removed since is owed nothing further)
            let members = roster(room);
            // WHAT IT MAY NAME: the members at the row's own head, so placement never changes with a later removal
            // or admission; the keys a seat offer or unseat seats or removes are within its audience, ahead of it
            let within = match (joins.at_head)(room, r.id()) {
                Ok(w) => w,
                Err(w) => return Placed::Wait(w),
            };
            // a seat of a DUTY over the room (the moderator's acceptance) seats a member at the row's own head, never
            // an outsider: only such keys pass
            let duty = DUTY_SEAT_FAMILIES.contains(&fam);
            let seats: Vec<&R::Key> = seats_of(r).iter().filter(|k| !duty || within.contains(*k)).collect();
            // the check reads the parties a row names, never its producer: the signer is in every audience already,
            // and need not be a member at the row's head (CC 2.1; a room key's own record, CC 3.1.3.2)
            // and the producer written as that key's person is the producer too (ruled 2026-11-30): the person the
            // signer counts as, by the seat model's one persons function
            let signer = r.signer();
            let producer = (person.voice)(signer);
            // the key an in-room owner binding owns is no member of the room, and is within its audience
            let owned = if is_owner_binding(r) { r.owned_key() } else { None };
            let party = |k: &R::Key| k != signer && producer.as_ref() != Some(k) && owned != Some(k);
            if !r.named().iter().all(|k| !party(k) || within.contains(k) || seats.contains(&k) || may_name.contains(k))
            {
                return Placed::Refused(Refusal::NamedOutsideAudience);
            }
            keys.extend(seats.into_iter().cloned());
            // history_on_join changes no audience: a later joiner is served the older room rows, sealed by keys it
            // lacks (served is not readable; the tier gives the current epoch's key only, CC 4.4.3.16)
            keys.extend(members);
        }
    }
    Placed::Placed(placement, Audience::Keys(keys))
}

/// The `history_on_join` a caller reads for a KEPT STREAM, where `full` lets the producer's own key grants reach
/// a late joiner within the catch-up bound (CC 5.1; the caller's): the row's own, else the room record's, else
/// from_join. It changes no audience here.
pub fn history_of<R: AudienceRow>(r: &R, joins: &Joins<'_, R::Id, R::Key>) -> History {
    r.history_on_join().or_else(|| r.room().and_then(|room| (joins.history)(room))).unwrap_or(History::FromJoin)
}

// the room a placed row is in: a key row's own (`key_room`) where its caller presents one, else the room it states
fn placed_room<R: AudienceRow>(r: &R) -> Option<&R::Id> {
    let key_family = family_of(r.family()).is_some_and(|f| KEY_FAMILIES.contains(&f.0));
    let key = if key_family { r.key_room() } else { None };
    match key {
        Some(KeyRoom::Room(id)) => Some(id),
        Some(_) => None,
        None => r.room(),
    }
}

// a key of `k`'s person, `k` included
fn same_person<K: Ord + Clone>(person: &PersonsOf<'_, K>, k: &K, of: &K) -> bool {
    k == of || (person.voice)(of).is_some_and(|p| (person.voice)(k) == Some(p))
}

/// The keys a concluded placed row `d` naming `r` carries `r` to, or `None`: the copy rule of CC 5.2 as the
/// Constitution read it (proposal c), the one place it is stated. Carriage is of ROWS; served is not readable.
/// * c.1: a room row is carried by a concluded room row of the same room, to that row's audience;
/// * c.2: only to keys on the room's current roster (an offered key that never accepted gets the offer alone, a
///   removed key its removal alone);
/// * c.3: a self or an addressed row is carried only by a concluded row of its own signer or that signer's person,
///   into that row's audience (bounded by c.2 where it is a room row). `person` is [`PersonsOf`] over the seat
///   model's one persons function ([`crate::seat::Persons::voice`], [`crate::seat::person_keys`]), so an evicted
///   or revoked key, a key of two persons or an agent's key is no key of the person and carries nothing.
///
/// The carrier's signer is already in `r`'s audience (CC 5.2's gate). A key grant is never carried (CC 3.3.2): it is
/// served per its placement, the content's scope (so it is purged, taken down and replicated with the content), and
/// only the key it names can open it; in a room the members see that a grant exists and to which key, never the
/// key.
pub fn carried<R: AudienceRow>(
    r: &R,
    a: &Placed<R::Id, R::Key>,
    d: &R,
    ad: &Placed<R::Id, R::Key>,
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
) -> Option<Audience<R::Key>> {
    let (Placed::Placed(pr, ar), Placed::Placed(pd, aud)) = (a, ad) else { return None };
    let key_grant = family_of(r.family()).is_some_and(|f| f.0 == KEY_GRANT);
    if !d.concluded() || key_grant || !ar.holds(d.signer()) {
        return None;
    }
    let targeted = |p: &Placement| matches!(p, Placement::TargetedFamily | Placement::TargetedRoom);
    let on_roster = |room: &R::Id| aud.meet(&Audience::Keys(roster(room)));
    if targeted(pr) {
        if !targeted(pd) || placed_room(d) != placed_room(r) {
            return None;
        }
        return placed_room(r).map(on_roster);
    }
    if !same_person(person, d.signer(), r.signer()) {
        return None;
    }
    if targeted(pd) {
        placed_room(d).map(on_roster)
    } else {
        Some(aud.clone())
    }
}

// audience a is within audience b
// every PERSON audience a holds is one audience b holds (the ruling: "narrower" is over persons): a key of a is within
// b where b holds it or another key of its person
fn within<K: Ord>(a: &Audience<K>, b: &Audience<K>, person: &PersonsOf<'_, K>) -> bool {
    match (a, b) {
        (_, Audience::Everyone) => true,
        (Audience::Everyone, Audience::Keys(_)) => false,
        (Audience::Keys(a), Audience::Keys(b)) => {
            let held: BTreeSet<K> = b.iter().filter_map(|x| (person.voice)(x)).collect();
            a.iter().all(|k| b.contains(k) || (person.voice)(k).is_some_and(|p| held.contains(&p)))
        }
    }
}

/// A row of a `follows` family placed at the scope of the row it follows, where `rule` holds against the followed
/// row's answer, else the refusal. `named` is whether the row names the row it follows, or why not ([`followed_of`]);
/// `followed` that row's answer, `None` where it is not held. A row of a `follows` family is placed ONLY by this
/// (through [`audiences`] or [`place_following`]): [`place`] alone is its own scope and is never its answer.
/// * [`Follows::Same`]: the placement must equal the followed row's ([`Refusal::FollowsMismatch`]) and the row's own
///   audience lie within the followed row's, over persons ([`Refusal::FollowsWider`]: its signer or a key it names
///   is outside the followed row's audience); the ANSWER is the followed row's placement and audience, so a receipt
///   reaches whoever its file row reaches (K16/K17).
/// * [`Follows::Narrower`]: the row's own audience, where every person of it is a person of the followed row's, by
///   `person` (the Constitution's ruling), else [`Refusal::FollowsWider`].
pub fn follow<I: Clone, K: Ord + Clone>(
    named: Result<(), Refusal>,
    own: Placed<I, K>,
    followed: Option<&Placed<I, K>>,
    rule: Follows,
    person: &PersonsOf<'_, K>,
) -> Placed<I, K> {
    let Placed::Placed(p, a) = &own else { return own };
    if let Err(why) = named {
        return Placed::Refused(why);
    }
    let Some(f) = followed else { return Placed::Refused(Refusal::FollowsNotHeld) };
    // the followed row's placement waits: so does this one (a row not held is no ground for a refusal)
    if let Placed::Wait(w) = f {
        return Placed::Wait(w.clone());
    }
    // a followed row that waits on a genesis bundle: so does this one
    if matches!(f, Placed::WaitBundle) {
        return Placed::WaitBundle;
    }
    let Placed::Placed(fp, fa) = f else { return Placed::Refused(Refusal::FollowsUnplaced) };
    match rule {
        Follows::Same if p != fp => Placed::Refused(Refusal::FollowsMismatch),
        Follows::Same if within(a, fa, person) => Placed::Placed(*fp, fa.clone()),
        Follows::Same => Placed::Refused(Refusal::FollowsWider),
        Follows::Narrower if within(a, fa, person) => own,
        Follows::Narrower => Placed::Refused(Refusal::FollowsWider),
    }
}

/// The answer of ONE row of a `follows` family (K17, persist's per-row read): `own` is [`place`]'s answer for it,
/// `by` the held rows by id, `followed_answer` the answer of the row [`followed_of`] names, AS [`audiences`] GIVES
/// IT (carriage included; `None` where the caller has none). The rule is the family's ([`FOLLOWS`]) and the followed
/// row must conclude, as [`audiences`] reads them; a row of no `follows` family gets `own`. [`audiences`] places its
/// followers through this.
pub fn place_following<R: AudienceRow>(
    r: &R,
    own: Placed<R::Id, R::Key>,
    by: &BTreeMap<&R::Id, &R>,
    followed_answer: Option<&Placed<R::Id, R::Key>>,
    person: &PersonsOf<'_, R::Key>,
) -> Placed<R::Id, R::Key> {
    let Some(rule) = follows_rule(r.family()) else { return own };
    let target = followed_of(r, by);
    // the followed row must conclude, as a carrier must: a held row that concludes nothing is no row to follow
    let held = target.as_ref().ok().is_some_and(|f| by.get(*f).is_some_and(|x| x.concluded()));
    follow(target.map(|_| ()), own, followed_answer.filter(|_| held), rule, person)
}

/// The reference by which a row of a `follows` family names the row it follows (the ruling G34).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FollowsRef {
    /// A custody report's `evidence_refs`: the content it holds ([`AudienceRow::evidence`]).
    Evidence,
    /// A stream head's `sub`: the stream it heads ([`AudienceRow::stream`]).
    Stream,
    /// `refs.also.cites` ([`AudienceRow::cites`]): exactly one cited row of the given families (a duty's permission,
    /// [`PERMISSION_FAMILIES`]); cited rows of other families are not read.
    Cites(&'static [&'static str]),
    /// `refs.also.cites`: exactly one cited row of a family that is no permission ([`PERMISSION_FAMILIES`]): the item
    /// a viewer's `view_consent:{class}` names.
    CitesItem,
}

/// Each `follows` family's reference: the role the family already uses for the row it follows, where one exists,
/// else `refs.also.cites` (the ruling G34).
pub const FOLLOWS_REF: &[(&str, FollowsRef)] = &[
    ("custody:{kind}", FollowsRef::Evidence),
    ("stream:head", FollowsRef::Stream),
    ("duty:{kind}", FollowsRef::Cites(PERMISSION_FAMILIES)),
    // a viewer's view consent (CC 4.5.13, v1.0-rc23-pre12) is "placed where the item is placed", the item under
    // `refs.also.cites`: exactly one cited row that is no permission
    ("view_consent:{class}", FollowsRef::CitesItem),
];

/// An owner binding (CC 3.2), by [`crate::seat::owner_binding`], the one recogniser: its family alone (the
/// ownership family, the Constitution's ruling for 0.5.1). It is placed by its own scope and follows nothing.
pub fn is_owner_binding<R: AudienceRow>(x: &R) -> bool {
    crate::seat::owner_binding(x.family())
}

/// Who owns the node an identity occurrence is of, as the caller reads it, for [`place_occurrence`].
#[deprecated(
    note = "an identity occurrence is placed by `place` at the cohort_scope it states, like every row (CC ruling 2026-12-02); CC 5.4.6's bindings sentence is the producer's duty"
)]
pub enum OccurrenceOwner<'a, R> {
    /// The node is KNOWN to have no owner (the caller says so): the commons.
    Unowned,
    /// The live owner-binding rows the caller holds, by the seat lane's one owner reading
    /// ([`crate::seat::Seats::owner`], [`crate::seat::nodes_of`]): for an occurrence of a node's own identity, the
    /// bindings of THAT node key; for a person's own occurrence, the bindings of every node the person owns. A
    /// withdrawn or superseded binding is not passed, nor one held only because it arrived inside a contact envelope
    /// (carriage, placed nowhere for serving). None held yet: an empty slice, and no placement is known.
    Bindings(&'a [&'a R]),
}

/// The OWNER's self (ruled 2026-11-30; CC 5.4.6: "It is the self cohort over the owner-binding graph that decides
/// who reaches the unannounced remainder"): `owner`, its person's live keys ([`PersonsOf`]), and every node key any
/// of those keys owns (`nodes`, the caller's: [`crate::seat::nodes_of`] for a key). [`place_occurrence`] serves a
/// binding at `self` to it.
pub fn owner_self<K: Ord + Clone>(
    owner: &K,
    person: &PersonsOf<'_, K>,
    nodes: &dyn Fn(&K) -> BTreeSet<K>,
) -> BTreeSet<K> {
    let mut keys: BTreeSet<K> = BTreeSet::new();
    keys.insert(owner.clone());
    if let Some(p) = (person.voice)(owner) {
        keys.extend((person.keys)(&p));
    }
    let mut owned: BTreeSet<K> = BTreeSet::new();
    for k in &keys {
        owned.extend(nodes(k));
    }
    keys.extend(owned);
    keys
}

/// Whether peer node `node` receives the rows of audience `a` (persist's question; 0.5.7). [`Audience::Everyone`]:
/// yes. [`Audience::Keys`]: whether some key `k` of the audience has `node` in [`owner_self`]`(k, person, nodes)`, the
/// nodes being [`crate::seat::nodes_of`]. It is read from the node, the inverse of that composition: some key of the
/// audience is the node itself, a live key of the node's person (`person.keys` of `person.voice`), the node's live
/// `owner`, or a live key of the owner's person.
///
/// `owner` is [`crate::seat::live_owner`] of the node over the same concluded set: the one owner reading with the
/// revocation check [`crate::seat::nodes_of`] applies (the node or its owner revoked itself, two live owners, no
/// owner: `None`). Not [`crate::seat::Seats::owner`] alone, which reads no revocation. `person` is [`PersonsOf`] over
/// the same set ([`crate::seat::Persons::voice`], [`crate::seat::person_keys`]).
///
/// The two readings are equal because `person.keys` is `person.voice`'s inverse (a key `x` is in `keys(p)` exactly
/// when `voice(x)` is `p`), so `x` is a key of `k`'s person exactly when `k` is a key of `x`'s, and
/// [`crate::seat::live_owner`] is [`crate::seat::nodes_of`]'s inverse. A device key goes through its person
/// (`person.keys` of a device key is none, so never `keys(node)`); an agent's key is its own person; a key of two
/// persons, a revoked key, have no person and reach only as themselves; ownership is one level (the owner's own owner
/// is not read).
pub fn receives<K: Ord + Clone>(a: &Audience<K>, node: &K, person: &PersonsOf<'_, K>, owner: Option<&K>) -> bool {
    let Audience::Keys(ks) = a else { return true };
    let reach =
        |x: &K| ks.contains(x) || (person.voice)(x).is_some_and(|p| (person.keys)(&p).iter().any(|y| ks.contains(y)));
    reach(node) || owner.is_some_and(reach)
}

/// Whether audience `a` contains audience `b` (CC 3.1.3.3): everyone who receives `b` receives `a`.
/// [`Audience::Everyone`] contains any audience; no set of keys contains `Everyone`; an empty set is contained by any
/// audience. Otherwise every key of `b` is reached by `a`: it is in `a`, or a key of its PERSON is (`person.voice`, then
/// `person.keys`: the keys seated on that person's roster, as the receive gate reads a party). A pseudonym's key is not its
/// person's, and an agent's or a node's key reaches only as itself (CC 5.4.6): containment never joins a pseudonym to a self.
/// `audience.py`'s `contains`.
pub fn contains<K: Ord + Clone>(a: &Audience<K>, b: &Audience<K>, person: &PersonsOf<'_, K>) -> bool {
    let Audience::Keys(ak) = a else { return true };
    let Audience::Keys(bk) = b else { return false };
    bk.iter()
        .all(|x| ak.contains(x) || (person.voice)(x).is_some_and(|p| (person.keys)(&p).iter().any(|y| ak.contains(y))))
}

/// Where an identity occurrence is placed: a SET of cohorts ([`place_occurrence`]).
#[derive(Clone, Debug, PartialEq, Eq)]
#[deprecated(
    note = "an identity occurrence is placed by `place` at the cohort_scope it states, like every row (CC ruling 2026-12-02); CC 5.4.6's bindings sentence is the producer's duty"
)]
pub enum OccurrencePlaced<I, K> {
    /// The node is known unowned: the commons, served to everyone.
    Unowned,
    /// The cohorts its placed bindings give, one per distinct (placement, audience), in the bindings' id order;
    /// EMPTY is no placement known, served to no one (never the commons). `left_out`: each binding passed that
    /// contributes nothing, with its own answer (refused, or undecided: a row to fetch or decide). It neither widens
    /// nor blocks the set, which grows as bindings land.
    Cohorts {
        /// The cohorts.
        cohorts: Vec<(Placement, Audience<K>)>,
        /// The bindings left out, by id, with why.
        left_out: Vec<(I, Placed<I, K>)>,
    },
}

#[allow(deprecated)]
impl<I, K: Ord + Clone> OccurrencePlaced<I, K> {
    /// Who the occurrence is served to: everyone where unowned, else the union of its cohorts' audiences (no key
    /// where no placement is known).
    pub fn served(&self) -> Audience<K> {
        match self {
            OccurrencePlaced::Unowned => Audience::Everyone,
            OccurrencePlaced::Cohorts { cohorts, .. } => {
                let mut out = Audience::Keys(BTreeSet::new());
                for (_, a) in cohorts {
                    out.join(a);
                }
                out
            }
        }
    }
}

/// DEPRECATED (use [`place`]; CC ruling 2026-12-02: an identity occurrence's audience is the `cohort_scope` it states, like
/// every row, and CC 5.4.6's bindings sentence is the producer's duty). Where an identity occurrence is placed (0.5.4; CC 5.4.6, rc23 `part_5_transport_substrate.md:1115`, ruled
/// 2026-11-30): "An identity occurrence is placed at the cohorts its owner's bindings are placed at", that is the
/// scopes its bindings STATE: `self`, each family or group the owner re-signed a binding at, and `federation` where
/// the owner announced the node; an unowned node's is the commons; "A seat in a room places no device there". Each
/// binding is placed by [`place`] (its own scope, under the pinned cell: an owner binding has no addressed placement)
/// and a refused or undecided one contributes nothing. A binding at `self` is the OWNER's self (ruled 2026-11-30):
/// the node key signs it, but its party there is its author, so its audience is [`place`]'s widened by
/// [`owner_self`] of [`AudienceRow::binding_owner`] (`nodes`: the node keys a key owns, [`crate::seat::nodes_of`]);
/// where the caller presents no author, [`place`]'s, narrower. [`place`] and [`audiences`] are unchanged: the caller serves
/// the set, and the copy rule does not carry an occurrence (a row naming it in a room would place a device there).
#[deprecated(
    note = "use `place`: an identity occurrence is placed at the cohort_scope it states, like every row (CC ruling 2026-12-02)"
)]
#[allow(deprecated)]
pub fn place_occurrence<R: AudienceRow>(
    owner: OccurrenceOwner<'_, R>,
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    nodes: &dyn Fn(&R::Key) -> BTreeSet<R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
) -> OccurrencePlaced<R::Id, R::Key> {
    place_occurrence_in(FAMILIES, owner, roster, person, nodes, joins)
}

/// [`place_occurrence`] over another table of family patterns, as [`place_in`] is (a synthetic table in a test).
#[deprecated(
    note = "use `place_in`: an identity occurrence is placed at the cohort_scope it states, like every row (CC ruling 2026-12-02)"
)]
#[allow(deprecated)]
pub fn place_occurrence_in<R: AudienceRow>(
    table: &'static [(&'static str, FamilyPlacement)],
    owner: OccurrenceOwner<'_, R>,
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    nodes: &dyn Fn(&R::Key) -> BTreeSet<R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
) -> OccurrencePlaced<R::Id, R::Key> {
    let OccurrenceOwner::Bindings(bindings) = owner else { return OccurrencePlaced::Unowned };
    let mut bs: Vec<&R> = bindings.to_vec();
    bs.sort_by(|x, y| Ord::cmp(x.id(), y.id()));
    let mut cohorts: Vec<(Placement, Audience<R::Key>)> = Vec::new();
    let mut left_out: Vec<(R::Id, Placed<R::Id, R::Key>)> = Vec::new();
    for b in bs {
        // only an owner binding places an occurrence
        if !is_owner_binding(b) {
            left_out.push((b.id().clone(), Placed::Refused(Refusal::PlacementNotAllowed)));
            continue;
        }
        match place_in(table, b, roster, person, joins) {
            Placed::Placed(p, mut a) => {
                // a binding at self is the OWNER's self: its author's, where the caller presents the author
                if let (Placement::SelfCollective, Some(o), Audience::Keys(ks)) = (p, b.binding_owner(), &mut a) {
                    ks.extend(owner_self(o, person, nodes));
                }
                let c = (p, a);
                if !cohorts.contains(&c) {
                    cohorts.push(c);
                }
            }
            other => left_out.push((b.id().clone(), other)),
        }
    }
    OccurrencePlaced::Cohorts { cohorts, left_out }
}

/// The row a row of a `follows` family follows, read by its family's reference ([`FOLLOWS_REF`]); the refusal where
/// it names none. Under `cites`, the held cited rows (`by`) of the right family: exactly one; none gives
/// [`Refusal::FollowsNotNamed`], several of that family [`Refusal::FollowsAmbiguous`].
pub fn followed_of<'r, R: AudienceRow>(r: &'r R, by: &BTreeMap<&R::Id, &R>) -> Result<&'r R::Id, Refusal> {
    let role = family_of(r.family()).and_then(|f| FOLLOWS_REF.iter().find(|(p, _)| *p == f.0)).map(|(_, x)| *x);
    match role {
        Some(FollowsRef::Evidence) => r.evidence().ok_or(Refusal::FollowsNotNamed),
        Some(FollowsRef::Stream) => r.stream().ok_or(Refusal::FollowsNotNamed),
        Some(FollowsRef::Cites(_)) | Some(FollowsRef::CitesItem) => {
            let right = |c: &&R::Id| {
                by.get(*c).is_some_and(|x| match role {
                    Some(FollowsRef::Cites(of)) => family_of(x.family()).is_some_and(|f| of.contains(&f.0)),
                    _ => !family_of(x.family()).is_some_and(|f| PERMISSION_FAMILIES.contains(&f.0)),
                })
            };
            let mut hits = r.cites().iter().filter(right);
            match (hits.next(), hits.next()) {
                (Some(one), None) => Ok(one),
                (None, _) => Err(Refusal::FollowsNotNamed),
                (Some(_), Some(_)) => Err(Refusal::FollowsAmbiguous),
            }
        }
        None => Err(Refusal::FollowsNotNamed),
    }
}

// the follows rule of the row's family, where it has one
fn follows_rule(family: &str) -> Option<Follows> {
    let f = family_of(family)?;
    FOLLOWS.iter().find(|(p, _)| *p == f.0).map(|(_, r)| *r)
}

/// Every row's answer, the follows rule ([`follow`]) and then the copy rule applied ([`carried`]): a placed row's audience grows by the keys every
/// concluded placed row naming it carries it to; the least fixed point, which only grows. The consequence: a
/// joiner may hold the room's whole named reply chain, as ciphertext it cannot read.
pub fn audiences<R: AudienceRow>(
    rows: &[&R],
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
) -> BTreeMap<R::Id, Placed<R::Id, R::Key>> {
    audiences_owing(rows, roster, person, joins, &|_| BTreeSet::new())
}

/// The families whose row, where the caller presents [`AudienceRow::removal_target`], is a self roster's removal proposal.
pub const REMOVAL_PROPOSALS: &[&str] = &["identity:occurrence", "identity:occurrence_revocation"];
/// The family of a proposal's held rows and landings.
const REMOVAL_WINDOW: &str = "window:{state}";
/// The family of the answers over a proposal.
const REMOVAL_ANSWERS: &str = "objection:{state}";

#[derive(Clone, Copy, PartialEq, Eq)]
enum Over {
    Proposal,
    Window,
    Answer,
    Withdrawal,
}

/// [`audiences`], and then the rows of a self roster's removal owed beyond the audience they have (the ONE place it is
/// stated; reference `audience.removal_owed`). A PROPOSAL (a row of [`REMOVAL_PROPOSALS`] with a
/// [`AudienceRow::removal_target`]) is owed to the key it names, live or not, and to `owed(proposal)`, the node keys the
/// caller gives (every node a key of the person ever bound, [`crate::seat::nodes_ever_of`]). The rows over it are owed the
/// same: its held rows and landings (`window:{state}`) and the answers over it (`objection:{state}`) and their withdrawals,
/// found by the rows each names, transitively; an answer and a withdrawal of one are owed to everyone the proposal is owed
/// to, whoever signed them. Nothing else is owed, and the copy rule is not widened by it. For delivery only: no count, seat
/// or ownership answer reads it.
pub fn audiences_owing<R: AudienceRow>(
    rows: &[&R],
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
    owed: &dyn Fn(&R) -> BTreeSet<R::Key>,
) -> BTreeMap<R::Id, Placed<R::Id, R::Key>> {
    let mut out = audiences_base(rows, roster, person, joins);
    removal_owed(rows, &mut out, owed);
    out
}

fn removal_owed<R: AudienceRow>(
    rows: &[&R],
    out: &mut BTreeMap<R::Id, Placed<R::Id, R::Key>>,
    owed: &dyn Fn(&R) -> BTreeSet<R::Key>,
) {
    let base = out.clone();
    let live = |i: &R::Id| matches!(base.get(i), Some(Placed::Placed(_, Audience::Keys(_))));
    let pattern = |r: &R| family_of(r.family()).map(|f| f.0);
    for p in rows.iter().copied() {
        let Some(target) = p.removal_target() else { continue };
        if !live(p.id()) || !pattern(p).is_some_and(|f| REMOVAL_PROPOSALS.contains(&f)) {
            continue;
        }
        let mut keys = owed(p);
        keys.insert(target.clone());
        let extra = Audience::Keys(keys);
        let Some(Placed::Placed(_, pa)) = base.get(p.id()) else { continue };
        let mut whole = pa.clone();
        whole.join(&extra);
        let mut over: BTreeMap<&R::Id, Over> = BTreeMap::new();
        over.insert(p.id(), Over::Proposal);
        loop {
            let mut grew = false;
            for r in rows.iter().copied() {
                if over.contains_key(r.id()) || !live(r.id()) || !r.names().iter().any(|n| over.contains_key(n)) {
                    continue;
                }
                let role = match pattern(r) {
                    Some(f) if f == REMOVAL_WINDOW => Some(Over::Window),
                    Some(f) if f == REMOVAL_ANSWERS => Some(Over::Answer),
                    _ if r.is_withdrawal()
                        && r.names().iter().any(|n| matches!(over.get(n), Some(Over::Answer | Over::Proposal))) =>
                    {
                        Some(Over::Withdrawal)
                    }
                    _ => None,
                };
                if let Some(role) = role {
                    over.insert(r.id(), role);
                    grew = true;
                }
            }
            if !grew {
                break;
            }
        }
        for (i, role) in over {
            let add = match role {
                Over::Proposal | Over::Answer | Over::Withdrawal => &whole,
                Over::Window => &extra,
            };
            if let Some(Placed::Placed(_, a)) = out.get_mut(i) {
                a.join(add);
            }
        }
    }
}

/// A WITHDRAWAL MAY NAME WHAT ITS TARGET NAMES, and goes where its target goes (CC 2.4.1.1, "The withdrawal reaches the row's audience"; issue #181;
/// `audience.withdrawn_names`). A withdrawal refused [`Refusal::NamedOutsideAudience`] is placed again with the keys its targets name
/// ([`AudienceRow::named`] of each row it names that is placed): the target as it was placed, never the list as it stands later. A target that was
/// refused or is not held gives none, and a row that is no withdrawal is never read here.
fn withdrawn_names<R: AudienceRow>(
    rows: &[&R],
    out: &mut BTreeMap<R::Id, Placed<R::Id, R::Key>>,
    by: &BTreeMap<&R::Id, &R>,
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
) {
    for r in rows.iter().copied().filter(|r| r.is_withdrawal()) {
        if !matches!(out.get(r.id()), Some(Placed::Refused(Refusal::NamedOutsideAudience))) {
            continue;
        }
        let may: BTreeSet<R::Key> = r
            .names()
            .iter()
            .filter(|n| matches!(out.get(*n), Some(Placed::Placed(..))))
            .filter_map(|n| by.get(n))
            .flat_map(|t| t.named().iter().cloned())
            .collect();
        if !may.is_empty() {
            out.insert(r.id().clone(), place_with(FAMILIES, r, roster, person, joins, &may));
        }
    }
}

fn audiences_base<R: AudienceRow>(
    rows: &[&R],
    roster: &dyn Fn(&R::Id) -> BTreeSet<R::Key>,
    person: &PersonsOf<'_, R::Key>,
    joins: &Joins<'_, R::Id, R::Key>,
) -> BTreeMap<R::Id, Placed<R::Id, R::Key>> {
    let mut out: BTreeMap<R::Id, Placed<R::Id, R::Key>> =
        rows.iter().map(|r| (r.id().clone(), place(*r, roster, person, joins))).collect();
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|r| (r.id(), *r)).collect();
    withdrawn_names(rows, &mut out, &by, roster, person, joins);
    // follows, along chains of followers: each against its followed row's answer once that one is settled; a cycle
    // of followers places none
    let mut waiting: Vec<&R> = rows
        .iter()
        .filter(|r| matches!(out.get(r.id()), Some(Placed::Placed(..))))
        .filter(|r| follows_rule(r.family()).is_some())
        .copied()
        .collect();
    // the followers at the SAME scope, with the row each follows: their audience tracks the followed row's below
    let mut tracking: Vec<(&R::Id, &R::Id)> = Vec::new();
    while !waiting.is_empty() {
        let pending: BTreeSet<&R::Id> = waiting.iter().map(|r| r.id()).collect();
        let (ready, rest): (Vec<_>, Vec<_>) =
            waiting.into_iter().partition(|r| followed_of(*r, &by).map_or(true, |f| !pending.contains(f)));
        if ready.is_empty() {
            for r in &rest {
                out.insert(r.id().clone(), Placed::Refused(Refusal::FollowsUnplaced));
            }
            break;
        }
        for r in ready {
            let own = out.get(r.id()).cloned().expect("placed");
            let target = followed_of(r, &by).ok();
            let followed = target.and_then(|f| out.get(f)).cloned();
            let got = place_following(r, own, &by, followed.as_ref(), person);
            if let (Placed::Placed(..), Some(Follows::Same), Some(f)) = (&got, follows_rule(r.family()), target) {
                tracking.push((r.id(), f));
            }
            out.insert(r.id().clone(), got);
        }
        waiting = rest;
    }
    loop {
        let mut changed = false;
        // a Same follower holds its followed row's audience as the copy rule has widened it
        for (r, f) in &tracking {
            let Some(Placed::Placed(_, fa)) = out.get(*f).cloned() else { continue };
            if let Some(Placed::Placed(_, a)) = out.get_mut(*r) {
                if a.join(&fa) {
                    changed = true;
                }
            }
        }
        for d in rows.iter() {
            let Some(ad) = out.get(d.id()).cloned() else { continue };
            for n in d.names() {
                let Some(r) = by.get(n) else { continue };
                let Some(a) = out.get(n) else { continue };
                let Some(add) = carried(*r, a, *d, &ad, roster, person) else { continue };
                if let Some(Placed::Placed(_, a)) = out.get_mut(n) {
                    if a.join(&add) {
                        changed = true;
                    }
                }
            }
        }
        if !changed {
            return out;
        }
    }
}
