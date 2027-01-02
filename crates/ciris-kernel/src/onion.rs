//! The relays of the Anonymous Tier (CC 5.4.6, CC 3.3.6.2): who is a relay, who relays now, who is dealt to each layer for a
//! period, the candidates of a walk, whether anonymous mode may be enabled, and what the exit may hand the store.
//! The reference is `models/causal_kernel/onion.py`; the rules page is `models/causal_kernel/RELAYS.md`, each rule with its
//! quotation and every point the text does not settle, written as a question; checked by `check_onion.py`.
//!
//! One function for each question:
//!
//! | Question | Function |
//! |---|---|
//! | is a hop key valid, or which half is reused | [`hop_key_valid`] |
//! | is a route in force and announced (the route leg, asked once) | [`route_state`] |
//! | may a node be a relay for the period, and what a seat is reported for | [`placed`] |
//! | does a node relay packets now | [`relays_now`] |
//! | who is dealt to each layer for a period | [`deal`] |
//! | the candidates of each layer for a sender's route | [`walk`] |
//! | the candidates for hop one | [`guards`] |
//! | the exits a cover packet may take | [`cover_exit`] |
//! | may anonymous mode be enabled | [`availability`] |
//! | is a node a transit identity whose route is this row | [`transit_route`] |
//! | is a node listed as a relay candidate for referral | [`referral_listed`] |
//! | what may the exit hand the store | [`exit_accepts`] |
//!
//! **Calls, not copies.** The route row in force is [`crate::route::in_force`]'s answer, taken as an [`Answer`]: nothing here reads
//! a route row. The owner is [`crate::seat::live_owner`]'s answer. The kernel compares no bytes: where a rule is about two keys
//! being equal, the host states each equality ([`HopKey`]). It hashes nothing and reads no clock: the period is a number the host
//! states, and so is each relay's rank for it (see [`LAYER_DEAL_TAG`] for the bytes the host hashes; the period is [`period_of`]'s). Which relays ANSWER is the sender's own
//! probing, a fact the host states for each relay. Drawing among the candidates is the sender's: the kernel gives the set.
//!
//! **Where the text does not settle a point** (RELAYS.md, section 6) the answer is the one that concludes nothing or waits, or is
//! marked "as built": [`layer_of`] (the layer deal), [`owner_keeps`] (which of two relays of one owner stays) and the owner-age
//! fact of [`walk`] are each the one place to change; the rank hash is stated at [`LAYER_DEAL_TAG`].

use crate::route::Answer;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// Relays dealt to each layer, and answering in each layer, for the tier to be available (`constants.tsv`: `onion_layer_floor`).
pub const FLOOR: usize = 3;
/// The layers of a route: exactly three hops, one from each (CC 5.4.6 item 4).
pub const LAYERS: usize = 3;
/// A period is 3,600 s and counts from 1970-01-01T00:00:00Z.
pub const PERIOD_SECS: u64 = 3600;
/// The tag of the layer deal, 25 bytes. The host's hash for a relay's rank is SHA-256 over these bytes, then the key id as its
/// UTF-8 bytes, then the period as eight bytes, big-endian; the rank it states is the first eight bytes of the digest read as
/// a big-endian number. The kernel hashes nothing.
pub const LAYER_DEAL_TAG: &[u8; 25] = b"ciris:onion:layer-deal:v1";

/// The period of an instant in unix seconds: `unix_seconds / 3600`, rounded down. The one place for it.
pub fn period_of(unix_seconds: u64) -> u64 {
    unix_seconds / PERIOD_SECS
}

/// What the host states of a hop key that is carried: whether each half equals a half of another key of the node (the transit
/// pair's halves, the row's `encryption_pubkeys`, the transport x25519 and ed25519, the signer's pinned keys).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct HopKey {
    /// The ML-KEM-768 half (bytes 0..1184) equals a half of another key of the node.
    pub ml_kem_reuse: bool,
    /// The X25519 half (bytes 1184..1216) equals a half of another key of the node.
    pub x25519_reuse: bool,
}

/// The half of a hop key that is reused, under the text's token.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum HopKeyRefusal {
    /// `onion_hop_ml_kem_768_reuse`: the first half.
    MlKem768Reuse,
    /// `onion_hop_x25519_reuse`: the second half.
    X25519Reuse,
}

impl HopKeyRefusal {
    /// The text's token.
    pub fn as_str(self) -> &'static str {
        match self {
            HopKeyRefusal::MlKem768Reuse => "onion_hop_ml_kem_768_reuse",
            HopKeyRefusal::X25519Reuse => "onion_hop_x25519_reuse",
        }
    }
}

/// A node's hop key.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum HopKeyState {
    /// Carried, and no half is reused.
    Valid,
    /// None carried: not yet capable, and simply not placed.
    Absent,
    /// A half is reused: the node carries no valid hop key.
    Refused(HopKeyRefusal),
}

/// Is this hop key valid (CC 3.3.6.2)? `hop` is `None` where the row carries none. Both halves reused: the first half's token
/// (as built, the text does not say: Q6).
pub fn hop_key_valid(hop: Option<HopKey>) -> HopKeyState {
    match hop {
        None => HopKeyState::Absent,
        Some(h) if h.ml_kem_reuse => HopKeyState::Refused(HopKeyRefusal::MlKem768Reuse),
        Some(h) if h.x25519_reuse => HopKeyState::Refused(HopKeyRefusal::X25519Reuse),
        Some(_) => HopKeyState::Valid,
    }
}

/// The route leg of a relay, of a transit identity and of a referral: read once.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum RouteState<I> {
    /// A route row is in force and announced.
    Live,
    /// The route is a pinned seat's.
    Seat,
    /// A route row is in force and is not announced.
    Unannounced,
    /// No route row is in force (none, or contested until a row names both).
    None,
    /// The route waits for this row.
    Wait(I),
}

/// The route leg: `route` is [`crate::route::in_force`]'s answer; `announced` is the row in force's scope (not `self`). A relay's transit pair and hop key are read from its row at `federation`
/// alone (CC 3.3.6.2): for a node that is not a seat, `route` is [`crate::route::in_force_at`] at the placement `federation`, and no other placement is read here.
pub fn route_state<I: Clone>(route: &Answer<I>, announced: bool) -> RouteState<I> {
    match route {
        Answer::Undecided(i) => RouteState::Wait(i.clone()),
        Answer::Pinned(_) => RouteState::Seat,
        Answer::Contested(_) | Answer::None => RouteState::None,
        Answer::InForce(_) if announced => RouteState::Live,
        Answer::InForce(_) => RouteState::Unannounced,
    }
}

/// What the host states of a node.
#[derive(Clone, Debug)]
pub struct Node<'a, I, K> {
    /// [`crate::route::in_force`]'s answer for the node key (with the pin, for a seat).
    pub route: &'a Answer<I>,
    /// The row in force is announced (its scope is not `self`).
    pub announced: bool,
    /// The hop key the row carries, with its reuse facts.
    pub hop: Option<HopKey>,
    /// The row carries `"onion_relay": { "opt_out": true }`.
    pub opt_out: bool,
    /// The node is in anonymous mode.
    pub anonymous: bool,
    /// [`crate::seat::live_owner`]'s answer for the node.
    pub owner: Option<&'a K>,
    /// The node is owner-bound under the lineage its owner accepted (the shipped bundle's by default).
    pub lineage_accepted: bool,
}

/// Why a node is not a relay for the period.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why {
    /// The node is in anonymous mode.
    Anonymous,
    /// No route row is in force.
    NoRoute,
    /// The route row in force is not announced.
    Unannounced,
    /// No hop key is carried.
    NoHopKey,
    /// A half of the hop key is reused.
    HopKeyReused,
    /// The row carries the opt-out marker.
    OptedOut,
    /// No one owner is bound to the node.
    Unowned,
    /// The owner's accepted lineage is not the one the node is bound under.
    LineageNotAccepted,
}

impl Why {
    /// The name in the model and the scene file.
    pub fn as_str(self) -> &'static str {
        match self {
            Why::Anonymous => "anonymous",
            Why::NoRoute => "no_route",
            Why::Unannounced => "unannounced",
            Why::NoHopKey => "no_hop_key",
            Why::HopKeyReused => "hop_key_reused",
            Why::OptedOut => "opted_out",
            Why::Unowned => "unowned",
            Why::LineageNotAccepted => "lineage_not_accepted",
        }
    }
}

/// What a serve seat is out of conformance for (CC 5.4.6 item 1), reported; the two are independent.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SeatReport {
    /// `seat_opted_out`: the seat carries the marker.
    OptedOut,
    /// `seat_without_hop_key`: the seat has no valid hop key.
    WithoutHopKey,
}

impl SeatReport {
    /// The text's token.
    pub fn as_str(self) -> &'static str {
        match self {
            SeatReport::OptedOut => "seat_opted_out",
            SeatReport::WithoutHopKey => "seat_without_hop_key",
        }
    }
}

/// May a node be a relay for the period.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Placed<I> {
    /// It is.
    Relay,
    /// It is not.
    Not(Why),
    /// The route waits for this row.
    Wait(I),
}

/// The answer of [`placed`]: whether, and what a seat is reported for.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Placing<I> {
    /// Whether the node is a relay.
    pub placed: Placed<I>,
    /// A serve seat's reports, the marker's first.
    pub reports: Vec<SeatReport>,
}

/// May this node be a relay for the period (CC 5.4.6 items 1 and 4)? A route in force and announced, a valid hop key, no marker,
/// owner-bound under the accepted lineage. A node in anonymous mode is not. A serve seat (a pinned route) is a node like any other here
/// (R5, derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): its seat does not stand
/// in place of an owner-binding, so it too is owner-bound under an accepted lineage; it is reported for a marker and for a key that is not
/// valid.
pub fn placed<I: Clone, K>(n: &Node<'_, I, K>) -> Placing<I> {
    let st = route_state(n.route, n.announced);
    if let RouteState::Wait(i) = st {
        return Placing { placed: Placed::Wait(i), reports: Vec::new() };
    }
    let seat = matches!(st, RouteState::Seat);
    let hop = hop_key_valid(n.hop);
    let mut reports = Vec::new();
    if seat {
        if n.opt_out {
            reports.push(SeatReport::OptedOut);
        }
        if hop != HopKeyState::Valid {
            reports.push(SeatReport::WithoutHopKey);
        }
    }
    let not = |w: Why, reports: Vec<SeatReport>| Placing { placed: Placed::Not(w), reports };
    if n.anonymous {
        return not(Why::Anonymous, reports);
    }
    match st {
        RouteState::None => return not(Why::NoRoute, reports),
        RouteState::Unannounced => return not(Why::Unannounced, reports),
        _ => {}
    }
    match hop {
        HopKeyState::Absent => return not(Why::NoHopKey, reports),
        HopKeyState::Refused(_) => return not(Why::HopKeyReused, reports),
        HopKeyState::Valid => {}
    }
    if n.opt_out {
        return not(Why::OptedOut, reports);
    }
    if n.owner.is_none() {
        return not(Why::Unowned, reports);
    }
    if !n.lineage_accepted {
        return not(Why::LineageNotAccepted, reports);
    }
    Placing { placed: Placed::Relay, reports }
}

/// The owner's setting to relay for others.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Setting {
    /// The default.
    Default,
    /// The owner turned relaying on, over the device policy.
    On,
    /// The owner turned relaying off.
    OptedOut,
}

/// The device the node runs on.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Device {
    /// A server or a home node: relays by default without qualification.
    Fixed,
    /// A phone-class node.
    Phone {
        /// On Wi-Fi.
        wifi: bool,
        /// Charging.
        charging: bool,
        /// On a metered connection.
        metered: bool,
    },
}

/// Why a node does not relay now.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NotNow {
    /// No valid hop key.
    NoValidHopKey,
    /// The owner opted out.
    OptedOut,
    /// A phone by default, not on Wi-Fi while charging on a connection that is not metered.
    DevicePolicy,
}

impl NotNow {
    /// The name in the model and the scene file.
    pub fn as_str(self) -> &'static str {
        match self {
            NotNow::NoValidHopKey => "no_valid_hop_key",
            NotNow::OptedOut => "opted_out",
            NotNow::DevicePolicy => "device_policy",
        }
    }
}

/// Does this node relay packets now? The valid hop key first; then a seat always (it reads neither the setting nor the device);
/// else the owner's setting, then the device policy (`constants.tsv`: `phone_relay_default`).
pub fn relays_now(hop: Option<HopKey>, seat: bool, setting: Setting, device: Device) -> Result<(), NotNow> {
    if hop_key_valid(hop) != HopKeyState::Valid {
        return Err(NotNow::NoValidHopKey);
    }
    if seat {
        return Ok(());
    }
    match (setting, device) {
        (Setting::OptedOut, _) => Err(NotNow::OptedOut),
        (Setting::On, _) | (Setting::Default, Device::Fixed) => Ok(()),
        (Setting::Default, Device::Phone { wifi, charging, metered }) => {
            if wifi && charging && !metered {
                Ok(())
            } else {
                Err(NotNow::DevicePolicy)
            }
        }
    }
}

/// A relay as the host lists it for the deal.
#[derive(Clone, Debug)]
pub struct Listed<K> {
    /// The node key.
    pub node: K,
    /// [`crate::seat::live_owner`]'s answer: `None` is no one owner (a seat), its own owner for this rule.
    pub owner: Option<K>,
    /// The relay's rank for the period, lowest first (the host hashes: see [`LAYER_DEAL_TAG`]).
    pub rank: u64,
    /// [`placed`] answered [`Placed::Relay`].
    pub placed: bool,
}

/// The relays dealt to each layer for a period.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Deal<K: Ord> {
    /// The period, as the host stated it.
    pub period: u64,
    /// The relays of each layer.
    pub layers: [BTreeSet<K>; LAYERS],
    /// The relays left out because their owner has another that stays.
    pub withheld: BTreeSet<K>,
}

/// Which of the relays of one owner stays in the deal: the lower stated rank; equal ranks, the lower key (derived by the Constitution's
/// session, 2027-01-02, CIRISConstitution#338: RELAYS.md R9). The one place to change.
pub fn owner_keeps<K: Ord>(group: &[&Listed<K>]) -> usize {
    let mut best = 0;
    for (i, r) in group.iter().enumerate() {
        if (r.rank, &r.node) < (group[best].rank, &group[best].node) {
            best = i;
        }
    }
    best
}

/// The layer of the relay at this position of the ranking: the three in turn (as built: the retired model of
/// `formal/onion_layers`; RELAYS.md R9). The one place to change.
pub fn layer_of(position: usize) -> usize {
    position % LAYERS
}

/// Who is dealt to each layer for the period (CC 5.4.6 item 4): the placed relays, at most one for each owner, ranked and dealt
/// in turn to the three layers. A pure function of the listed relays: their order is no input.
pub fn deal<K: Ord + Clone>(period: u64, listed: &[Listed<K>]) -> Deal<K> {
    let mut seen: BTreeSet<&K> = BTreeSet::new();
    let rows: Vec<&Listed<K>> = listed.iter().filter(|r| r.placed && seen.insert(&r.node)).collect();
    let mut withheld: BTreeSet<K> = BTreeSet::new();
    let mut owners: BTreeSet<&K> = BTreeSet::new();
    for r in &rows {
        if let Some(o) = &r.owner {
            owners.insert(o);
        }
    }
    for o in owners {
        let group: Vec<&Listed<K>> = rows.iter().copied().filter(|r| r.owner.as_ref() == Some(o)).collect();
        if group.len() > 1 {
            let keep = owner_keeps(&group);
            for (i, r) in group.iter().enumerate() {
                if i != keep {
                    withheld.insert(r.node.clone());
                }
            }
        }
    }
    let mut dealt: Vec<&Listed<K>> = rows.into_iter().filter(|r| !withheld.contains(&r.node)).collect();
    dealt.sort_by(|a, b| (a.rank, &a.node).cmp(&(b.rank, &b.node)));
    let mut layers: [BTreeSet<K>; LAYERS] = [BTreeSet::new(), BTreeSet::new(), BTreeSet::new()];
    for (i, r) in dealt.iter().enumerate() {
        layers[layer_of(i)].insert(r.node.clone());
    }
    Deal { period, layers, withheld }
}

/// The layer a relay is dealt to, or `None` where it is dealt to none.
pub fn layer_index<K: Ord>(d: &Deal<K>, node: &K) -> Option<usize> {
    d.layers.iter().position(|l| l.contains(node))
}

/// The candidates of each layer for a sender's route (the other hops): the dealt relays, never the sender, whose owner has the
/// least age (`aged`, a fact the host states; no constant for a least age exists, so the host states every owner as aged: RELAYS.md R10) and that answer (`answering`, the sender's own probes).
///
/// R8 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): a route has exactly
/// three hops, one from each of three layers. With no `guard` stated, the candidates of each layer. With the guard of the route, the guard
/// is the hop of the layer it is dealt to (that layer answers the guard alone), the two other hops come one from each of the two other
/// layers, and no relay is two hops of one route; a guard dealt to no layer leaves no hop to draw (all three layers empty). The reference
/// is `onion.walk`.
pub fn walk<K: Ord + Clone>(
    d: &Deal<K>,
    sender: &K,
    aged: &BTreeSet<K>,
    answering: &BTreeSet<K>,
    guard: Option<&K>,
) -> [BTreeSet<K>; LAYERS] {
    let one = |l: &BTreeSet<K>| -> BTreeSet<K> {
        l.iter()
            .filter(|n| *n != sender && Some(*n) != guard && aged.contains(*n) && answering.contains(*n))
            .cloned()
            .collect()
    };
    if let Some(g) = guard {
        let Some(gl) = layer_index(d, g) else {
            return [BTreeSet::new(), BTreeSet::new(), BTreeSet::new()];
        };
        let hop = |i: usize| if i == gl { BTreeSet::from([g.clone()]) } else { one(&d.layers[i]) };
        return [hop(0), hop(1), hop(2)];
    }
    [one(&d.layers[0]), one(&d.layers[1]), one(&d.layers[2])]
}

/// The candidates for hop one, each with the layer it is dealt to (R8): the guard is the hop of that layer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Guards<K> {
    /// The sender's consented contacts that are dealt relays, never the sender, outside any room the route serves, each with its layer.
    Contacts(BTreeMap<K, usize>),
    /// With no such contact: the serve seats that are dealt relays, never the sender, each with its layer.
    Seats(BTreeMap<K, usize>),
}

/// Hop one (CC 5.4.6 item 4): a guard from the sender's own consented contacts that offer relay and are outside any room the
/// route serves; with none, a serve seat. Each candidate is said with the layer it is dealt to (R8), so that the route's two other hops
/// come one from each of the two other layers ([`walk`]). Keeping the guard and drawing two are the sender's.
pub fn guards<K: Ord + Clone>(
    d: &Deal<K>,
    seats: &BTreeSet<K>,
    sender: &K,
    contacts: &BTreeSet<K>,
    in_room: &BTreeSet<K>,
) -> Guards<K> {
    let lay = |n: &&K| layer_index(d, *n).map(|l| ((*n).clone(), l));
    let c: BTreeMap<K, usize> =
        contacts.iter().filter(|n| *n != sender && !in_room.contains(*n)).filter_map(|n| lay(&n)).collect();
    if !c.is_empty() {
        return Guards::Contacts(c);
    }
    Guards::Seats(seats.iter().filter(|n| *n != sender).filter_map(|n| lay(&n)).collect())
}

/// The exits a cover packet may take: the exits the node's routes reach for the period, never the guard.
pub fn cover_exit<K: Ord + Clone>(reached: &BTreeSet<K>, guard: &K) -> BTreeSet<K> {
    reached.iter().filter(|n| *n != guard).cloned().collect()
}

/// Why anonymous mode may not be enabled, under the text's token.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Unavailable {
    /// `onion_tier_unavailable_floor`: fewer than three relays dealt to a layer.
    Floor,
    /// `onion_tier_unavailable_liveness`: fewer than three answering in a layer.
    Liveness,
}

impl Unavailable {
    /// The text's token.
    pub fn as_str(self) -> &'static str {
        match self {
            Unavailable::Floor => "onion_tier_unavailable_floor",
            Unavailable::Liveness => "onion_tier_unavailable_liveness",
        }
    }
}

/// Whether the tier is available at a node, with the counts the client shows.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Availability {
    /// Relays dealt to each layer.
    pub dealt: [usize; LAYERS],
    /// Dealt relays answering in each layer.
    pub answering: [usize; LAYERS],
    /// `None` when the tier is available.
    pub unavailable: Option<Unavailable>,
}

/// May anonymous mode be enabled (CC 5.4.6 item 4)? The floor on the deal first, then three answering in each layer.
pub fn availability<K: Ord>(d: &Deal<K>, answering: &BTreeSet<K>) -> Availability {
    let dealt = [d.layers[0].len(), d.layers[1].len(), d.layers[2].len()];
    let n = |l: &BTreeSet<K>| l.iter().filter(|k| answering.contains(*k)).count();
    let ans = [n(&d.layers[0]), n(&d.layers[1]), n(&d.layers[2])];
    let unavailable = if dealt.iter().any(|x| *x < FLOOR) {
        Some(Unavailable::Floor)
    } else if ans.iter().any(|x| *x < FLOOR) {
        Some(Unavailable::Liveness)
    } else {
        None
    };
    Availability { dealt, answering: ans, unavailable }
}

/// The identity type of a key, as its records state it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum KeyType {
    /// `node`.
    Node,
    /// Any other type.
    Other,
    /// The key's records disagree.
    Disagree,
}

/// Is a node a transit identity whose route is this row.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Transit<I> {
    /// It is.
    Is,
    /// It is not.
    IsNot,
    /// The route waits for this row.
    WaitRoute(I),
    /// The key's records disagree.
    WaitRecords,
}

/// A55: the key is of type `node` and `route::in_force` answers this row (a seat's pinned row included).
pub fn transit_route<I: Clone + PartialEq>(route: &Answer<I>, row: &I, key: KeyType) -> Transit<I> {
    if let Answer::Undecided(i) = route {
        return Transit::WaitRoute(i.clone());
    }
    match key {
        KeyType::Disagree => return Transit::WaitRecords,
        KeyType::Other => return Transit::IsNot,
        KeyType::Node => {}
    }
    match route {
        Answer::InForce(i) | Answer::Pinned(i) if i == row => Transit::Is,
        _ => Transit::IsNot,
    }
}

/// Is a node listed as a relay candidate for referral.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Referral<I> {
    /// It is.
    Listed,
    /// It is not.
    Not,
    /// The route waits for this row.
    Wait(I),
}

/// E47: the route in force and announced (a seat's included). Its owner, device, marker and seat narrow nothing (CC 5.4.3: a
/// referral is a hint; that a node offers relay and reports a free slot are the host's live facts).
pub fn referral_listed<I: Clone>(route: &Answer<I>, announced: bool) -> Referral<I> {
    match route_state(route, announced) {
        RouteState::Live | RouteState::Seat => Referral::Listed,
        RouteState::Wait(i) => Referral::Wait(i),
        RouteState::Unannounced | RouteState::None => Referral::Not,
    }
}

/// The identity type of a key record offered to the exit.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum IdentityType {
    /// `rendezvous`.
    Rendezvous,
    /// `pseudonym`.
    Pseudonym,
    /// Any other type.
    Other,
}

/// What the exit is offered.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ExitItem {
    /// A key record, and whether it is offered as an identity (and not as the inline key of a row).
    KeyRecord {
        /// The record's `identity_type`.
        identity_type: IdentityType,
        /// It is offered as an identity.
        as_identity: bool,
    },
    /// A `rendezvous:route` row; `seat`: its `rendezvous_node_key_id` names a key holding a serve seat.
    RendezvousRoute {
        /// The node holds a serve seat.
        seat: bool,
    },
    /// A cover packet.
    Cover,
    /// Anything else.
    Other,
}

/// What the exit may hand the store.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Exit {
    /// The store may take it.
    Store,
    /// `federation_rendezvous_key_not_an_identity`.
    Refused,
    /// A route whose node holds no serve seat is not used.
    NotUsed,
    /// Nothing is written.
    Nothing,
}

impl Exit {
    /// The name in the model and the scene file.
    pub fn as_str(self) -> &'static str {
        match self {
            Exit::Store => "store",
            Exit::Refused => "refused",
            Exit::NotUsed => "not_used",
            Exit::Nothing => "nothing",
        }
    }
}

/// The text's token for a rendezvous or pseudonym key offered as an identity (the pseudonym's as built: Q7).
pub const NOT_AN_IDENTITY: &str = "federation_rendezvous_key_not_an_identity";

/// What the exit may hand the store (CC 5.4.6 items 3, 6 and 9; CC 3.1.4).
pub fn exit_accepts(item: ExitItem) -> Exit {
    match item {
        ExitItem::KeyRecord {
            identity_type: IdentityType::Rendezvous | IdentityType::Pseudonym,
            as_identity: true,
        } => Exit::Refused,
        ExitItem::RendezvousRoute { seat: false } => Exit::NotUsed,
        ExitItem::Cover => Exit::Nothing,
        _ => Exit::Store,
    }
}
