//! **May a row be erased** (CC 4.5.3, CC 4.5.5, CC 2.4.1.1, CC 2.7.10; persist K18 and K19, ruled by the Constitution
//! 2026-12-01): [`may_erase`]. `models/causal_kernel/erasure.py`.
//!
//! **The route** ([`ERASURE_ROUTE`], K19) is the family model's `erasure_route` cell per family, derived and pinned by
//! `tools/family_placement.py` into `erasure_table.rs`: the words that lead its value, or each item of a list value.
//! [`Route::Purge`] (a steward purge on a cosigned notice), [`Route::Dsar`] (a producer's `withdraws` and its tombstone; the
//! pinned lists put `purge` beside it, [`Route::Both`]), [`Route::Nothing`] (an accountability record, or a row never
//! stored: unpurgeable), and [`Route::Undecided`] for a gap or a word outside the vocabulary: **fail closed**. **Legal hold is
//! no route** (CC 2.7.10: purge never drops an accountability or legal-hold record): a cell's `legal_hold: none in code`
//! text is a note the generator never reads as a word. The hold is a freeze the routes read (below).
//!
//! **Three acts** (K18) ask an erasure of a row at a [`Plane`], `Statement` (the row, its claim) or `Bytes` (a disclosure of
//! it, a copy served):
//!
//! * [`Act::Withdraws`]: (a) an admitted `withdraws` of the row, by [`crate::withdraws::admits`] (rules 0 to 5) over the
//!   caller's [`Parties`]. Any plane. It is the producer's dsar, so it needs a family whose route has `dsar`; a refused
//!   withdrawal carries its own reason ([`Reason::Kept`], [`Reason::NotAdmitted`]), or waits on the delegation row the past
//!   cannot place ([`Hold::Row`]).
//! * [`Act::Takedown`]: (b) a duty-holder's `takedown_notice` admitted under CC 4.5.5 on a live chain bearing `takedown`:
//!   the notices [`crate::withdraws::taken_down`] reads in force against the row (by [`crate::seat::act_in_force`], the
//!   crate's duty-chain reading). None: [`Reason::NoTakedown`]. It reaches the **bytes plane only**: a room's takedown
//!   holder may erase a disclosure of a row in that room, never the statement ([`Reason::PlaneNotReached`]). The caller
//!   reads `taken_down` against the content row the disclosure is of.
//! * [`Act::StewardPurge`]: (c) a `steward_purge`, a `takedown_notice` with that basis, counted at a strict majority over the
//!   holders of the bundle in force, naming that bundle in `refs.head` (accord holders, no claimant; CC 3.3.2). The caller
//!   reads the count through [`purge_counted`] (the root's holders and count); a refused count is
//!   [`Reason::PurgeNotCounted`]. Any plane.
//!
//! The route gates the acts: `Nothing`, `Undecided` and an unknown family refuse every act; `Purge` admits (b) and (c);
//! `Dsar` and `Both` admit (a), (b) and (c).
//!
//! **Legal hold** (`held`, the caller's property of the record; CC 2.7.10, CC 4.4.3.12) is a freeze: an erasure that would
//! otherwise reach a held record **waits** ([`Erase::Wait`] with [`Hold::LegalHold`]) and drops nothing; the caller records
//! [`LEGAL_HOLD_VIOLATION_ATTEMPT`] (`hard_case:legal_hold_violation_attempt`) where it was asked to drop anyway. It waits only
//! where the erasure would stand: a refused act refuses, held or not.
//!
//! A pure function of the row, the act and the caller's readings: no clock, nothing ranked, and with every reading held the
//! answer does not change when another row arrives except by the monotone readings it is built from.

use crate::audience::family_of;
use crate::conferral::Past;
use crate::root::{Reader, Root, RootBundle, RootGrant};
use crate::withdraws::{admits, Parties, Refusal, WithdrawRow};

#[rustfmt::skip]
#[path = "erasure_table.rs"]
mod table;
pub use table::ERASURE_ROUTE;

/// The token a caller records where it was asked to drop a legal-hold record (CC 4.4.3.12).
pub const LEGAL_HOLD_VIOLATION_ATTEMPT: &str = "hard_case:legal_hold_violation_attempt";

/// A family's `erasure_route` cell.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Route {
    /// `purge`: a steward purge on a cosigned notice.
    Purge,
    /// `dsar` alone: a producer's `withdraws` and its tombstone.
    Dsar,
    /// `dsar` and `purge`.
    Both,
    /// `none`: unpurgeable (an accountability record) or never stored.
    Nothing,
    /// A gap, or a word outside the vocabulary: no default is taken.
    Undecided,
}

/// The plane an erasure reaches.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Plane {
    /// The row itself, its claim.
    Statement,
    /// The bytes: a disclosure of the row, a copy served.
    Bytes,
}

/// The ways an erasure is asked of a row.
pub enum Act<'a, R: WithdrawRow> {
    /// (a) a `withdraws` of the row.
    Withdraws(&'a R),
    /// (b) the takedown notices in force against the row's content ([`crate::withdraws::taken_down`]).
    Takedown(&'a [R::Id]),
    /// (c) a `steward_purge`, with the answer of [`purge_counted`].
    StewardPurge(Result<(), &'static str>),
}

/// Why an erasure waits.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Hold<I> {
    /// The record is under legal hold (a freeze): [`LEGAL_HOLD_VIOLATION_ATTEMPT`] names an attempt to drop it anyway.
    LegalHold,
    /// The past cannot place this delegation row until the caller holds it ([`Refusal::Wait`]).
    Row(I),
}

/// Why an erasure is refused.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reason {
    /// No family pattern matches the name, or two tie on it.
    FamilyUnknown,
    /// The family's route is `none`.
    RouteNone,
    /// The family's route is undecided.
    RouteUndecided,
    /// A withdrawal erases only on a family whose route has `dsar`.
    RouteNoDsar,
    /// No rule admits the withdrawal.
    NotAdmitted,
    /// Only a rule the kept list bars would admit the withdrawal.
    Kept,
    /// No takedown notice is in force.
    NoTakedown,
    /// A takedown reaches the bytes plane only.
    PlaneNotReached,
    /// The steward purge is not counted: the root's reason.
    PurgeNotCounted(&'static str),
}

impl Reason {
    /// The reason's name in `models/causal_kernel/erasure.py` and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            Reason::FamilyUnknown => "family_unknown",
            Reason::RouteNone => "route_none",
            Reason::RouteUndecided => "route_undecided",
            Reason::RouteNoDsar => "route_no_dsar",
            Reason::NotAdmitted => "not_admitted",
            Reason::Kept => "kept",
            Reason::NoTakedown => "no_takedown",
            Reason::PlaneNotReached => "plane_not_reached",
            Reason::PurgeNotCounted(_) => "purge_not_counted",
        }
    }
}

/// The answer of [`may_erase`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Erase<I> {
    /// The erasure stands at this plane.
    Erase(Plane),
    /// It would stand and waits: nothing is dropped.
    Wait(Hold<I>),
    /// It does not stand.
    Refuse(Reason),
}

/// The family's route: [`Route::Undecided`] for a gap; `None` for a family no pattern matches (or two tie on).
pub fn route_of(family: &str) -> Option<Route> {
    let (pattern, _) = family_of(family)?;
    ERASURE_ROUTE.iter().find(|(p, _)| p == pattern).map(|(_, r)| *r)
}

/// Whether `row` may be erased at `plane` by `act`, the record being `held` or not. See the module.
pub fn may_erase<R: WithdrawRow, P: Past<R::Id>>(
    row: &R,
    act: &Act<'_, R>,
    plane: Plane,
    p: &P,
    who: &Parties<'_, R::Key, R::Id>,
    held: bool,
) -> Erase<R::Id> {
    let route = match row.family().and_then(route_of) {
        None => return Erase::Refuse(Reason::FamilyUnknown),
        Some(r) => r,
    };
    let dsar = match route {
        Route::Undecided => return Erase::Refuse(Reason::RouteUndecided),
        Route::Nothing => return Erase::Refuse(Reason::RouteNone),
        Route::Dsar | Route::Both => true,
        Route::Purge => false,
    };
    match act {
        Act::Withdraws(w) => {
            if !dsar {
                return Erase::Refuse(Reason::RouteNoDsar);
            }
            match admits(*w, row, p, who) {
                Ok(_) => {}
                Err(Refusal::Wait(i)) => return Erase::Wait(Hold::Row(i)),
                Err(Refusal::Kept) => return Erase::Refuse(Reason::Kept),
                Err(Refusal::NotAdmitted) => return Erase::Refuse(Reason::NotAdmitted),
            }
        }
        Act::Takedown(notices) => {
            if notices.is_empty() {
                return Erase::Refuse(Reason::NoTakedown);
            }
            if plane != Plane::Bytes {
                return Erase::Refuse(Reason::PlaneNotReached);
            }
        }
        Act::StewardPurge(counted) => {
            if let Err(why) = counted {
                return Erase::Refuse(Reason::PurgeNotCounted(*why));
            }
        }
    }
    if held {
        Erase::Wait(Hold::LegalHold)
    } else {
        Erase::Erase(plane)
    }
}

/// Whether a `steward_purge` counts for the reader (CC 4.5.3, CC 3.3.2): `head`, the bundle its `refs.head` names, is one of
/// the reader's bundles in force ([`Root::heads`]), and `signers` are a strict majority of that bundle's holders (the root's
/// count, as [`Root::rebind_counts`] reads it). `Ok` where it counts; else the root's reason: `genesis_bundle_not_anchored`,
/// `purge_head_not_in_force`, `rebind_bundle_void`, `rebind_bundle_not_in_line`, `rebind_count_short`. A head that is in force
/// beside a concurrent head not in its line is refused by the line check (fail closed).
pub fn purge_counted<B, G>(
    root: &Root<'_, B, G>,
    head: &B::Id,
    signers: &[B::Key],
    rd: &Reader<B::Id, B::Key>,
) -> Result<(), &'static str>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    let hs = root.heads(rd).ok_or("genesis_bundle_not_anchored")?;
    if !hs.contains(head) {
        return Err("purge_head_not_in_force");
    }
    root.rebind_counts(head, signers, rd)
}
