//! What a person owes (0.21.0; EDGE_PATH.md line E52; rules: `models/causal_kernel/OWED.md`; CC 5.4.6, CC 3.3.6.4, CC 4.4.3.16, CC 3.3.2).
//!
//! **One answer with named parts** ([`owed`]), each part asking the function that answers it:
//! - `device_list`: the rows of the person's device list a peer is owed (CC 3.3.6.4, "Who is owed a change of the roster"). The answer is
//!   [`crate::seat::device_list_owed`]'s, which reads the whole concluded set; the host asks it once and hands the ids in, and they are
//!   carried, sorted.
//! - `occurrences`: a row to sign for each contact and device not held ([`occurrences_owed`]; CC 5.4.6, "An occurrence follows its
//!   bindings").
//! - `epoch_grants`: for each minter and room, [`crate::epoch::grants_owed`] over every live key of the room's voices.
//!
//! - `bindings`: a binding of each of the person's nodes addressed to each accepted contact, unless held ([`bindings_owed`]; O5, derived by
//!   the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): a node that came after the contact
//!   owes it as an earlier one does. A device that came after a contact owes its occurrence there as an earlier one does
//!   ([`occurrences_owed`]).
//!
//! **What stays the host's, with the sentence:** the seal of an invitation to each live device of the invitee ("An invitation is sealed
//! to a key the inviter already holds"; the envelope is no row); the count of a voice's room keys against the person's devices ("The
//! choice for each device there is whether the device makes a room key"); the bound on grants in a pass; what the host has sent and not
//! yet read.
//!
//! **The acceptances owed for duty seats** (an adult's acceptance of a conferred seat) are another lane's. Its part belongs in
//! [`Owed`] as a field `acceptances`; nothing of it is here.

use crate::epoch::{grants_owed, Archive, GrantsOwed, OwedGrant, VoiceKeys};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// A live device of the person.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Device<K> {
    /// The device's key.
    pub key: K,
    /// It is the roster's first key (the genesis key, not an added device).
    pub first: bool,
    /// It has a pair row of its own (an occurrence pairing its identity key and its room key).
    pub pair_row: bool,
}

/// A place a live binding of a node the person owns is addressed to: a contact, or a group the owner re-signed a binding at.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Place<K, I> {
    /// The contact (or the group).
    pub contact: K,
    /// The live binding addressed to it.
    pub binding: I,
}

/// An occurrence row of a device at a place, held.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Held<K, I> {
    /// The device it is about.
    pub device: K,
    /// The place it is addressed to.
    pub contact: K,
    /// `Some(row)` where it is held but not whole (the device's own statement is missing): the row is waited on.
    pub half: Option<I>,
}

/// One occurrence row a person's nodes are owed to sign.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OccurrenceOwed<K, I> {
    /// The device it is about.
    pub device: K,
    /// The place it is addressed to.
    pub contact: K,
    /// The person's least live binding to that place: what the row cites.
    pub binding: I,
    /// The device's own voice the row waits for (its proof of possession); `None` for the first key, which the person signs alone.
    pub with: Option<K>,
}

/// [`occurrences_owed`]'s answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Occurrences<K, I> {
    /// The rows owed, by (place, device).
    pub owed: Vec<OccurrenceOwed<K, I>>,
    /// The half-voiced rows waited on, ascending.
    pub waits: Vec<I>,
}

/// CC 5.4.6: one occurrence row of each device at each place a binding of a node the person owns is addressed to, unless held. The first key
/// (the roster's genesis key) carries a row only where it has its own pair row (as built, the text does not say). A half-voiced row held is
/// waited on, never owed twice. The reference is `owed.occurrences_owed`.
pub fn occurrences_owed<K: Ord + Clone, I: Ord + Clone>(
    devices: &[Device<K>],
    places: &[Place<K, I>],
    held: &[Held<K, I>],
) -> Occurrences<K, I> {
    let mut bindings: BTreeMap<&K, &I> = BTreeMap::new();
    for p in places {
        let b = bindings.entry(&p.contact).or_insert(&p.binding);
        if p.binding < **b {
            *b = &p.binding;
        }
    }
    let mut ds: Vec<&Device<K>> = devices.iter().collect();
    ds.sort_by(|a, b| a.key.cmp(&b.key));
    let (mut owed, mut waits) = (Vec::new(), BTreeSet::new());
    for (contact, binding) in bindings {
        for d in &ds {
            if d.first && !d.pair_row {
                continue;
            }
            let mine: Vec<&Held<K, I>> = held.iter().filter(|h| h.device == d.key && h.contact == *contact).collect();
            if mine.iter().any(|h| h.half.is_none()) {
                continue;
            }
            if !mine.is_empty() {
                waits.extend(mine.iter().filter_map(|h| h.half.clone()));
                continue;
            }
            owed.push(OccurrenceOwed {
                device: d.key.clone(),
                contact: contact.clone(),
                binding: binding.clone(),
                with: if d.first { None } else { Some(d.key.clone()) },
            });
        }
    }
    Occurrences { owed, waits: waits.into_iter().collect() }
}

/// A binding of a node held, addressed to a contact.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BindingHeld<K> {
    /// The node.
    pub node: K,
    /// The contact it is addressed to.
    pub contact: K,
}

/// A binding a person's node owes a contact: the node's binding addressed to that contact is not held.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BindingOwed<K> {
    /// The node that owes it.
    pub node: K,
    /// The contact it is owed to.
    pub contact: K,
}

/// O5: each of the person's nodes owes each contact the person has accepted a binding of it addressed to that contact, unless one is held. A
/// node that came after the contact owes it as an earlier one does: "each device" has no date in it, and a contact's node shows its address
/// only to a node of a person its own person has said yes to, so it must learn that the new node is that person's. The answer is by contact
/// then node, and is the same in every order the facts are handed in. The reference is `owed.bindings_owed`.
pub fn bindings_owed<K: Ord + Clone>(nodes: &[K], contacts: &[K], held: &[BindingHeld<K>]) -> Vec<BindingOwed<K>> {
    let nodes: BTreeSet<&K> = nodes.iter().collect();
    let contacts: BTreeSet<&K> = contacts.iter().collect();
    let have: BTreeSet<(&K, &K)> = held.iter().map(|h| (&h.node, &h.contact)).collect();
    let mut out = Vec::new();
    for c in &contacts {
        for n in &nodes {
            if !have.contains(&(*n, *c)) {
                out.push(BindingOwed { node: (*n).clone(), contact: (*c).clone() });
            }
        }
    }
    out
}

/// One minter's epochs to ask about in one room: the rows held and the voices seated. Every live key of the roster is asked about.
pub struct GrantAsk<'g, G: OwedGrant> {
    /// The room.
    pub community: G::Group,
    /// The minter (a key of the person, or a voice it passes).
    pub minter: G::Key,
    /// The room's `archive_mode`.
    pub archive: Archive,
    /// The grant rows of the room held.
    pub rows: Vec<&'g G>,
    /// The voices seated, with their live keys.
    pub roster: Vec<VoiceKeys<G::Key>>,
}

/// What a host states about one person.
pub struct Facts<'g, G: OwedGrant> {
    /// The host's instant, milliseconds.
    pub now: i64,
    /// The ids [`crate::seat::device_list_owed`] answered for the person.
    pub device_list: BTreeSet<G::Id>,
    /// The person's live devices.
    pub devices: Vec<Device<G::Key>>,
    /// The places a live binding of the person's nodes is addressed to.
    pub places: Vec<Place<G::Key, G::Id>>,
    /// The occurrence rows held.
    pub held: Vec<Held<G::Key, G::Id>>,
    /// The epoch mints to ask about.
    pub grants: Vec<GrantAsk<'g, G>>,
    /// The person's live nodes ([`crate::seat::nodes_of`]) (O5).
    pub nodes: Vec<G::Key>,
    /// The contacts the person has accepted (O5).
    pub contacts: Vec<G::Key>,
    /// The bindings held, each of a node addressed to a contact (O5).
    pub bindings_held: Vec<BindingHeld<G::Key>>,
}

/// The epoch grants of one minter in one room.
pub struct MinterOwed<G: OwedGrant> {
    /// The room.
    pub community: G::Group,
    /// The minter.
    pub minter: G::Key,
    /// What each live key is owed.
    pub answer: GrantsOwed<G::Id, G::Key>,
}

/// What a person owes: ONE answer with named parts. A function of the rows stated and nothing else: no order of arrival is read.
pub struct Owed<G: OwedGrant> {
    /// The rows of the device list a peer is owed, ascending.
    pub device_list: Vec<G::Id>,
    /// The bindings of the person's nodes owed to each accepted contact (O5).
    pub bindings: Vec<BindingOwed<G::Key>>,
    /// The occurrence rows to sign.
    pub occurrences: Occurrences<G::Key, G::Id>,
    /// The epoch grants, by (room, minter).
    pub epoch_grants: Vec<MinterOwed<G>>,
}

/// **What a person owes** (E52): each part asks its own function. The reference is `owed.owed`.
pub fn owed<G: OwedGrant>(f: &Facts<'_, G>) -> Owed<G> {
    let mut epoch_grants: Vec<MinterOwed<G>> = f
        .grants
        .iter()
        .map(|a| {
            let targets: Vec<(G::Key, G::Key)> =
                a.roster.iter().flat_map(|v| v.keys.iter().map(|k| (v.voice.clone(), k.clone()))).collect();
            MinterOwed {
                community: a.community.clone(),
                minter: a.minter.clone(),
                answer: grants_owed(&a.rows, &a.community, &a.minter, &a.roster, &targets, a.archive, f.now),
            }
        })
        .collect();
    epoch_grants.sort_by(|a, b| (&a.community, &a.minter).cmp(&(&b.community, &b.minter)));
    Owed {
        device_list: f.device_list.iter().cloned().collect(),
        bindings: bindings_owed(&f.nodes, &f.contacts, &f.bindings_held),
        occurrences: occurrences_owed(&f.devices, &f.places, &f.held),
        epoch_grants,
    }
}
