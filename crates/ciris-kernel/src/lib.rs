//! # ciris-kernel
//!
//! The CIRIS causal kernel (`kernel/KERNEL.md`; CC 2.7 "The kernel") as pure functions over an abstract
//! row graph. A node gives it the rows it holds or has been offered, the present instant where an answer
//! reads one, and its own key. It returns what the rows conclude. There is no I/O, no clock, no
//! cryptography and no serialisation here: signature verification, decoding, storage and transport are the
//! caller's.
//!
//! The caller supplies rows through [`Row`] (id, the ids it names, its signer) and, for each answer, the
//! fields that answer reads, as small spec traits or closures. Ties are refused, never broken by position.
//!
//! | Module | KERNEL.md | What |
//! |---|---|---|
//! | [`mailbox`] | CC 5.4.6 | who may hold a sealed envelope for a peer that is away, for how long, and from whom: a serve seat, or a room's two member-owned always-on nodes; the retention; what a stranger hands in; which peers a sender hands an envelope to hold |
//! | [`age`] | CC 3.2, CC 3.4.11, CC 3.4.13 | the age band of a person on their own node, and what reads it: the owner, the node, the guardians, the co-signature, a public seat, the gate, the bar on a duty seat, an acceptance's statement |
//! | [`agent_consent`] | CC 4.5.4, CC 3.3.1 | does an agent act in a room under its owner's trace consent: a row, or a key now; the exemptions, the revocations and their answers |
//! | [`amendment`] | CC 3.1.5, CC 2.7.11, CC 4.3 | an agent's identity amendments: which count, why not, the profile chain |
//! | [`ops`] | 4 | select, group and reduce, interval, table cell, bounded repeat |
//! | [`graph`] | 2, 4 | the closure over what rows name: past, concurrency, frontier |
//! | [`layers`] | 3 | kept (the monotone door) and concluded |
//! | [`derived`] | 5, 6 | the order on kinds, the slot, removal by causal past, reach, tally |
//! | [`cut`] | 6 | the cut, by the well-founded fixed point |
//! | [`conferral`] | CC 2.4.1.1, CC 4.5.5 | the end of a conferral: an act counted at its head, and in force |
//! | [`config`] | CC 2.7.7 | a config key is a slot: its one value, contested, or none |
//! | [`consent_state`] | CC 3.3.1 | a subject's stance toward a target: granted, revoked, none |
//! | [`signers`] | CC 3.1 | who may sign a row of a family: the family model's signer rule |
//! | [`consent`] | CC 3.3.7, CC 5.2 | the consent peer set: grants in force, a principal's peers, may a node send |
//! | [`content`] | CC 2.4.1.1 | room content after a member's seat ends: the rows the end holds good |
//! | [`epoch`] | CC 2.7.8, CC 4.4.3.22 | a room's content epochs: a minter's next epoch, and the writer's own key that covers the removals held |
//! | [`erasure`] | CC 4.5.3, CC 4.5.5, CC 2.7.10 | may a row be erased: the family model's erasure route, a withdrawal, a takedown (bytes), a steward purge, a legal-hold freeze |
//! | [`audience`] | 7, CC 3.4.5.1, CC 5.2 | where a row is placed and who it is for (keys), family by family; the copy rule |
//! | [`standing`] | CC 3.1.2.1 | one row under a root grant and an owner binding: the chain of names, per owner |
//! | [`mod@line`] | 7, 8a | built on, and the reader's own acknowledged line |
//! | [`seat`] | 5 (stands), 7 | the seat: two consents, the bounded walk, members at a head, tips wait |
//! | [`window`] | 5 (window) | a window as rows: receipt, landing and recount; a window's table from its policy row |
//! | [`tables`] | CC 4.5.13 | the seat law's table cells from the acts and policy tables |
//! | [`head`] | 3, 3a | answers by head: receipts, one say, settled, missing; checkpoint and purge |
//! | [`held`] | 3 | the two layers held across admissions: one row admitted at a time, only what it releases recomputed |
//! | [`held_view`] | 3, 3a | the head layer held: `head::View` across admissions, only its dirty set recomputed; its checkpoint |
//! | [`key_end`] | 5 (two notions of time) | a key's own end and the rows that lapse |
//! | [`trust`] | 5 (stands), CC 4.4.3.34 | the reader's trust walk over acceptance edges, and the charters it reads |
//! | [`charter`] | CC 3.4.7, CC 4.4.3.12 | a community's charter: the licence classes its record in force declares |
//! | [`trust_rows`] | CC 4.4.3.34 | the reader's walk from acceptance edge rows, and the issuer's standing |
//! | [`ranked`] | 5 (the door's parameters) | the ranked count, with and without a declared order |
//! | [`root`] | CC 3.2 (T6), CC 2.7.8 | the trust root's lineage: its count, the fold at tips, bundles in force, grants |
//! | [`suites`] | CC 2.6.1.13, CC 3.2 (T6) | the suites in force: the default set, the door for a signature, a wrap and a digest |
//! | [`copy`] | CC 5, CC 2.1, CC 3.3.7 | what a node does with a row for a party (hold, offer, serve, park, discard), what is read, and standing between two keys |
//! | [`manifest`] | CC 3.1.2.1, CC 4.2.1, CC 4.5.5 | does a manifest row stand: the grant it reaches, its slot, its head, the owner's answer, the rows it cites; what waits |
//! | [`mls`] | CC 5.1, CC 5.4.4 | a room's MLS leaves: the live `mls:leaf_vouch`, the leaves at a roster head, the delta between two heads |
//! | [`location`] | CC 3.3.3, CC 3.2 | location proofs: H3 containment, a proof in force, geographic admission of a roster version, the rooms containing a cell |
//! | [`moderation`] | CC 4.5.13, CC 4.5.5 | a report's state at an instant, what a viewer is shown (view consent), the members' lift: standing and objections missing |
//! | [`route`] | CC 3.3.6.2, CC 5.3.4 | the route row in force for a node key: in force, contested, none, pinned |
//! | [`quarantine`] | CC 3.1.9.2 | what a standing quarantine withholds: a row of the subject's issuer in the marker's group, never its record, roster rows or markers; a blob only the withheld rows name |
//! | [`refused_peer`] | CC 3.4 | does a node take a row from a peer it refuses: the refusals in force, a prepared reader, the lines still taken, bytes, what rests on it |
//! | [`refused_peer_gather`] | CC 3.4 | the refused-peer reading over few rows: the questions a store answers, the past it settles, the known set in parts, when to ask again |
//! | [`onion`] | CC 5.4.6, CC 3.3.6.2 | the relays of the Anonymous Tier: a hop key valid, a node placed as a relay, a node relaying now, the layers dealt for a period, a walk's candidates, the guards, the tier available, a node listed for referral, what the exit hands the store |
//! | [`one_chat`] | CC 4.4.3.4, proofs/TwoRoom.lean | which of two persons' rooms of two is the chat: the full room founded last, then the greatest id; the rooms shown, the halves, the rooms still open |
//! | [`contact_end`] | CC 2.6.8, CC 2.4.1.1 | has a contact ended: a live owner-binding by A addressed to C, its withdrawal, the owner's revocation, a key's own end |
//! | [`key_plane`] | CC 5.2, CC 5.4.6, CC 2.4, CC 3.3.6.4, CC 2.6.1.10, CC 2.6.1.11 | what a node hands and takes on the key plane: the identities it requires, whether a key-plane row moves unasked, the signers that join, the first frame of a link, the device lists a store lacks, the rows that want a disclosure set |
//! | [`public_rooms`] | CC 3.2, CC 4.4.3.4, CC 4.4.3.6, CC 5.1 | a public room: who reads its content and by asking whom, the joiner rule, the listing, its items, a viewer's link, its holding claims, the seat, the publisher; the declarations refused |
// (the tests read the fixtures, so the crate has std where it is tested: `kept_tests`)
#![cfg_attr(not(test), no_std)]
#![forbid(unsafe_code)]
#![warn(missing_docs)]
// the row views are generic, so a tuple of their associated types reads as complex; each is named where it is built
#![allow(clippy::type_complexity)]

extern crate alloc;
#[cfg(test)]
extern crate self as ciris_kernel;

/// For the tests of what the kernel keeps between two readings (`kept_tests`): while it is on, each kept reading is made again every time it is asked, as it
/// was before it was kept, so that the two answers can be compared. Read only where a kept reading is looked up; no reading of the crate changes by it.
#[cfg(test)]
pub(crate) mod old_reading {
    use core::cell::Cell;
    std::thread_local! {
        static ON: Cell<bool> = const { Cell::new(false) };
    }
    /// Whether the kept readings are off on this thread.
    pub(crate) fn on() -> bool {
        ON.with(Cell::get)
    }
    /// `f` with them off.
    pub(crate) fn with<T>(f: impl FnOnce() -> T) -> T {
        ON.with(|c| c.set(true));
        let out = f();
        ON.with(|c| c.set(false));
        out
    }
}
#[cfg(test)]
#[allow(dead_code, unused_imports, clippy::all)]
#[path = "../tests/common/mod.rs"]
mod common;
#[cfg(test)]
mod kept_tests;

pub mod accord_halt;
pub mod age;
pub mod agent_consent;
pub mod amendment;
pub mod audience;
pub mod blind;
pub mod blob;
pub mod charter;
pub mod conferral;
pub mod config;
pub mod consent;
pub mod consent_state;
pub mod contact_end;
pub mod content;
pub mod copy;
pub mod cut;
pub mod derived;
pub mod epoch;
pub mod erasure;
pub mod graph;
pub mod head;
pub mod held;
pub mod held_view;
pub mod key_end;
pub mod key_grant;
pub mod key_plane;
pub mod layers;
pub mod line;
pub mod link;
pub mod location;
pub mod mailbox;
pub mod manifest;
pub mod mesh_config;
pub mod mls;
pub mod moderation;
pub mod naming;
pub mod one_chat;
pub mod onion;
pub mod ops;
pub mod owed;
pub mod planes;
pub mod poll;
pub mod public_rooms;
pub mod quarantine;
pub mod ranked;
pub mod refused_peer;
pub mod refused_peer_gather;
pub mod root;
pub mod route;
pub mod seat;
pub mod session;
pub mod signers;
pub mod standing;
pub mod study;
pub mod suites;
pub mod tables;
pub mod trust;
pub mod trust_rows;
pub mod window;
pub mod withdraws;

/// A signed row, as the kernel reads it: its digest, the digests it names, and the key that signed it.
/// The caller has verified the signature and decoded the bytes; the kernel never hashes or verifies.
pub trait Row {
    /// The row's digest (persist: `RowId`, `persist_row_hash`).
    type Id: Ord + Clone + core::fmt::Debug;
    /// A key id.
    type Key: Ord + Clone + core::fmt::Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// The digests it names: the row it answers, the head it extends, the proposal it votes on.
    fn names(&self) -> &[Self::Id];
    /// The key that signed it.
    fn signer(&self) -> &Self::Key;
    /// Whether `id`, one of [`names`](Row::names), is a PARENT of this row: a row that must be held before this one is
    /// read, and in its past. Default: every id it names. On the wire `names` carries every id a row names under any
    /// role, flattened; an id named only under one of the five namings that make no row wait (CC 2.7.3: a content row's
    /// `prev`, `further_prev` and `answers`, the `trusted_through` of an end or a `keeps` row, the `cites` of a held row, a
    /// wide occurrence's `head`) is no parent and is not waited for. One function decides it, [`naming::is_parent`]; a row
    /// type that reads the fields of a window row implements this with [`window::is_parent_of`], which asks it. The layers,
    /// [`Held`](held::Held), [`HeldView`](held_view::HeldView) and [`held::kept_of`] all read the parents through [`parents`].
    fn is_parent(&self, _id: &Self::Id) -> bool {
        true
    }
}

/// The ids that must be held before row `r` is read: its [`names`](Row::names) that are [`parents`](Row::is_parent).
/// The one place the layers, `Held`, `HeldView` and the graph read what a row waits for, and the one function a caller
/// that collects and waits on its own side asks.
pub fn parents<R: Row>(r: &R) -> impl Iterator<Item = &R::Id> + '_ {
    r.names().iter().filter(move |n| r.is_parent(n))
}

/// What an answer waits on: the row it reads that the caller does not hold. An answer that is `Err(Wait(x))`
/// concludes nothing yet and will not change until `x` arrives; hold the row and ask again when `x` is held. An
/// answer that is `Ok(false)` concludes nothing with what it reads all held: no row's arrival changes it, so it is
/// not re-asked. The conferral modules' `Answer::Undecided(x)` is the same notion. ADOPTING.md, "Re-asking".
///
/// A row kept by the fold reads only its concluded ancestors, and a later row is no row's ancestor (the
/// locality theorem, [`held`]): the seat and window rules over a kept row wait only on what lies outside the fold,
/// the trust root's rows (a stalled recovery's grant, the reader's anchor, a bundle the grant names). A row
/// offered whose names are not all held waits on those names ([`held::Held::lacks`]).
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Wait<I>(pub I);

/// A row's signed instants, for the answers read **at a held row** (the `_at` forms: [`seat::Seats::holders_at`],
/// [`key_end::live_at`], [`head::View::window_at`], ...). An answer read at a row takes its instant from that
/// row, never from a clock, so two nodes holding the same rows give the same answer (CC 2.7.9: a reading at a
/// node's own present binds only that node).
pub trait Dated: Row {
    /// An instant, in any one unit the caller uses throughout.
    type Instant: Ord + Copy;
    /// The instant the row's signer states for it (persist: `asserted_at`), when it states one.
    fn asserted_at(&self) -> Option<Self::Instant>;
    /// The instant the row's standing ends, when it states one (persist: `expires_at`, `valid_until`).
    fn valid_until(&self) -> Option<Self::Instant> {
        None
    }
}

/// Whether a row stated from `from` until `until` covers `t`: `from <= t < until`, half-open; a missing bound
/// does not limit.
pub fn covers_at<T: Ord>(from: Option<T>, until: Option<T>, t: &T) -> bool {
    from.is_none_or(|f| f <= *t) && until.is_none_or(|u| *t < u)
}
