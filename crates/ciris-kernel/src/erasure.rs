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
//!   caller's [`Parties`]. **What it drops is read from the family model's `descends_on_withdrawal` column
//!   ([`DESCENDS_ON_WITHDRAWAL`], CC 6.1.5 N5) and never from the route** (the Constitution's ruling, 2026-12-01): what a
//!   holder other than the signer drops when a row of the family is withdrawn. [`Descent::BytesAndWords`]: the row's
//!   bytes-plane objects (its disclosures and blob), the statement kept ([`Erase::Erase`] at [`Plane::Bytes`]);
//!   [`Descent::Row`]: the whole row, its disclosures with it, the withdrawal kept as the record ([`Plane::Row`]);
//!   [`Descent::Nothing`]: nothing ([`Erase::Keeps`]: the withdrawal changes standing only, and the disclosures stay until
//!   a notice or a purge reaches them). It is independent of the route and applies to a route-`none` family by the same
//!   cell; a gap or an unknown value is [`Descent::Undecided`] and refuses ([`Reason::DescentUndecided`]): no erasure, fail
//!   closed for the store. **The signer's own copy is exempt** ([`crate::withdraws::keeps_copy`] of the `node` presented:
//!   the signer's, or a named party's, own `self` copy keeps everything: [`Erase::Keeps`]). A refused withdrawal carries
//!   its own reason ([`Reason::Kept`], [`Reason::NotAdmitted`]), or waits on the delegation row the past cannot place
//!   ([`Hold::Row`]).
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
//! The route gates (b) and (c) only: `Nothing`, `Undecided` and an unknown family refuse them; `Purge`, `Dsar` and `Both`
//! admit them. A duty holder's notice reaches bytes-plane objects whatever the descent cell; a steward purge reaches any
//! plane.
//!
//! **What another section keeps** (`kept_elsewhere`, the caller's property of the record, as legal hold is): CC 2.7.10, "a
//! purge never drops bytes another section keeps", binds a withdrawal's descent and the notice and the purge alike. An
//! erasure that would otherwise stand is [`Reason::KeptElsewhere`] and drops nothing; unlike a legal hold it does not wait
//! (nothing lifts it). A hold on a record that is also kept elsewhere refuses first.
//!
//! **Legal hold** (`held`, the caller's property of the record; CC 2.7.10, CC 4.4.3.12) is a freeze: an erasure that would
//! otherwise reach a held record **waits** ([`Erase::Wait`] with [`Hold::LegalHold`]) and drops nothing; the caller records
//! [`LEGAL_HOLD_VIOLATION_ATTEMPT`] (`hard_case:legal_hold_violation_attempt`) where it was asked to drop anyway. It waits only
//! where the erasure would stand: a refused act refuses, held or not.
//!
//! **A dropped row offered again** ([`offered_again`]; CC 3.1.3.4 "Erasing a small file", CC 2.7.10, CC 4.5.3;
//! `models/causal_kernel/OFFERED_AGAIN.md`, `offered_again.py`): what a node does with a row it is offered while it holds a
//! record that the row, or its bytes, were dropped. [`Again::Drop`]: a row, of any family, whose whole row a standing record
//! dropped (a withdrawal of a family whose `descends_on_withdrawal` cell is [`Descent::Row`], or a purge tombstone that reaches
//! the statement): "a node that holds that record does not keep the dropped row if it is offered again, a deletion duty and not
//! a verdict on the row"; it holds for every row that goes whole, not for files only (derived by the Constitution's session,
//! 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328). A holder of the tombstone and not yet of its reversal
//! does not keep it; after the reversal it does. [`Again::KeepWithoutBytes`]: a tombstone stands (`purge_tombstoned`, CC 4.5.3) or a withdrawal cuts the bytes
//! ([`Descent::BytesAndWords`]), and the row has bytes-plane objects. [`Again::Keep`]: the rest. The signer's own node keeps
//! what a withdrawal would drop; a tombstone reaches it too. A [`Record::Lift`] names the notice whose tombstone it lifts,
//! whether it came before or after. The answer is a function of the records held, in no arrival order. The row is not
//! refused as wrong: its withdrawal or tombstone stands in its place.
//!
//! A pure function of the row, the act and the caller's readings: no clock, nothing ranked, and with every reading held the
//! answer does not change when another row arrives except by the monotone readings it is built from.

use crate::audience::family_of;
use crate::conferral::Past;
use crate::root::{Reader, Root, RootBundle, RootGrant};
use crate::withdraws::{admits, keeps_copy, Parties, Refusal, WithdrawRow};

#[rustfmt::skip]
#[path = "erasure_table.rs"]
mod table;
pub use table::{DESCENDS_ON_WITHDRAWAL, ERASURE_ROUTE};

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

/// A family's `descends_on_withdrawal` cell (CC 6.1.5 N5): what a holder other than the signer drops when a row of the
/// family is withdrawn.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Descent {
    /// `bytes_and_words`: the row's bytes-plane objects (its disclosures and blob); the statement is kept.
    BytesAndWords,
    /// `row`: the whole row, its disclosures with it; the withdrawal is kept as the record.
    Row,
    /// `nothing`: nothing is dropped; the withdrawal changes standing only.
    Nothing,
    /// A gap, or a value outside the vocabulary: no default is taken, and the store drops nothing.
    Undecided,
}

/// The plane an erasure reaches.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Plane {
    /// The row itself, its claim.
    Statement,
    /// The bytes: a disclosure of the row, a copy served.
    Bytes,
    /// The whole row, its disclosures with it (a withdrawal of a [`Descent::Row`] family): an answer only, never asked.
    Row,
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
    /// The family's `descends_on_withdrawal` cell is undecided: a withdrawal drops nothing.
    DescentUndecided,
    /// Another section keeps the record (CC 2.7.10): the erasure would drop what it keeps.
    KeptElsewhere,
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
            Reason::DescentUndecided => "descent_undecided",
            Reason::KeptElsewhere => "kept_elsewhere",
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
    /// The act stands and drops nothing: a withdrawal of a `nothing` family, or the signer's own copy.
    Keeps,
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

/// The family's descent cell: [`Descent::Undecided`] for a gap; `None` for a family no pattern matches (or two tie on).
pub fn descent_of(family: &str) -> Option<Descent> {
    let (pattern, _) = family_of(family)?;
    DESCENDS_ON_WITHDRAWAL.iter().find(|(p, _)| p == pattern).map(|(_, d)| *d)
}

/// What a withdrawal of a row of descent cell `d` drops: [`Erase::Erase`] at [`Plane::Bytes`] (`bytes_and_words`) or
/// [`Plane::Row`] (`row`), [`Erase::Keeps`] (`nothing`), or [`Reason::DescentUndecided`] (a gap: nothing is dropped).
pub fn reach<I>(d: Descent) -> Erase<I> {
    match d {
        Descent::BytesAndWords => Erase::Erase(Plane::Bytes),
        Descent::Row => Erase::Erase(Plane::Row),
        Descent::Nothing => Erase::Keeps,
        Descent::Undecided => Erase::Refuse(Reason::DescentUndecided),
    }
}

/// Whether `row` may be erased by `act`, at `plane` for a notice or a purge (a withdrawal's reach is its family's
/// descent), at `node`'s copy, the record being `held` (a legal hold: waits) or `kept_elsewhere` (CC 2.7.10: refused). See
/// the module.
#[allow(clippy::too_many_arguments)]
pub fn may_erase<R: WithdrawRow, P: Past<R::Id>>(
    row: &R,
    act: &Act<'_, R>,
    plane: Plane,
    p: &P,
    who: &Parties<'_, R::Key, R::Id>,
    node: &R::Key,
    held: bool,
    kept_elsewhere: bool,
) -> Erase<R::Id> {
    // (a) is read from the descent cell, never the route
    if let Act::Withdraws(w) = act {
        let Some(descent) = row.family().and_then(descent_of) else { return Erase::Refuse(Reason::FamilyUnknown) };
        if let r @ Erase::Refuse(_) = reach(descent) {
            return r;
        }
        match admits(*w, row, p, who) {
            Ok(_) => {}
            Err(Refusal::Wait(i)) => return Erase::Wait(Hold::Row(i)),
            Err(Refusal::Kept) => return Erase::Refuse(Reason::Kept),
            Err(Refusal::NotAdmitted) => return Erase::Refuse(Reason::NotAdmitted),
        }
        if descent == Descent::Nothing || keeps_copy(row, node, who) {
            return Erase::Keeps;
        }
        return if kept_elsewhere {
            Erase::Refuse(Reason::KeptElsewhere)
        } else if held {
            Erase::Wait(Hold::LegalHold)
        } else {
            reach(descent)
        };
    }
    let route = match row.family().and_then(route_of) {
        None => return Erase::Refuse(Reason::FamilyUnknown),
        Some(r) => r,
    };
    match route {
        Route::Undecided => return Erase::Refuse(Reason::RouteUndecided),
        Route::Nothing => return Erase::Refuse(Reason::RouteNone),
        Route::Purge | Route::Dsar | Route::Both => {}
    }
    match act {
        Act::Withdraws(_) => unreachable!("read above"),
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
                return Erase::Refuse(Reason::PurgeNotCounted(why));
            }
        }
    }
    if kept_elsewhere {
        Erase::Refuse(Reason::KeptElsewhere)
    } else if held {
        Erase::Wait(Hold::LegalHold)
    } else {
        Erase::Erase(plane)
    }
}

/// Why a `steward_purge` does not count ([`purge_counted_why`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PurgeWhy {
    /// `purge_head_not_in_force`: the bundle its `refs.head` names is not one of the reader's bundles in force. The
    /// crate's own word: the text states it in words (CC 4.5.3).
    HeadNotInForce,
    /// The root's reason: `genesis_bundle_not_anchored`, `rebind_bundle_void`, `rebind_bundle_not_in_line`,
    /// `rebind_count_short` ([`Root::rebind_counts_why`]).
    Root(crate::root::Why),
}

impl PurgeWhy {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            PurgeWhy::HeadNotInForce => "purge_head_not_in_force",
            PurgeWhy::Root(w) => w.as_str(),
        }
    }
}

/// A record the node holds about a row it is offered again ([`offered_again`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Record<I> {
    /// An admitted withdrawal of the row ([`may_erase`]'s `Act::Withdraws` reading), with the family's descent cell.
    Withdrawn(Descent),
    /// A tombstone naming the row, executing the notice `I`: [`Plane::Bytes`] for a duty holder's takedown, [`Plane::Statement`]
    /// for a steward purge (which reaches any plane). The host states only tombstones whose notice stands
    /// ([`crate::withdraws::taken_down`], [`purge_counted`]).
    Tombstone(Plane, I),
    /// A counted reversal naming the notice `I`: the tombstone of that notice no longer stands (CC 4.5.3).
    Lift(I),
}

/// The answer of [`offered_again`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Again {
    /// Keep the row whole.
    Keep,
    /// Keep the row, and not its bytes: `purge_tombstoned` (CC 4.5.3), or the family's descent cuts them.
    KeepWithoutBytes,
    /// Do not keep the row: a deletion duty, no verdict on the row or its signer (CC 3.1.3.4).
    Drop,
}

impl Again {
    /// The answer's name in `models/causal_kernel/offered_again.py` and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            Again::Keep => "keep",
            Again::KeepWithoutBytes => "keep_without_bytes",
            Again::Drop => "drop",
        }
    }
}

/// What a node does with a row it is offered again. `file_with_bytes`: no longer read (every row that goes whole is dropped, not files
/// only; a host passes what it had, [`crate::blob::FileRow::carries_bytes`]). `has_bytes`: the row has bytes-plane objects a cut reaches. `own`: the node is
/// the signer's own. See the module, "A dropped row offered again".
pub fn offered_again<I: PartialEq>(_file_with_bytes: bool, has_bytes: bool, records: &[Record<I>], own: bool) -> Again {
    let (mut whole, mut cut) = (false, false);
    for r in records {
        match r {
            Record::Withdrawn(_) if own => {}
            Record::Withdrawn(d) => match d {
                Descent::Row => whole = true,
                Descent::BytesAndWords => cut = true,
                Descent::Nothing | Descent::Undecided => {}
            },
            Record::Tombstone(plane, id) => {
                if records.iter().any(|q| matches!(q, Record::Lift(l) if l == id)) {
                    continue;
                }
                match plane {
                    Plane::Statement | Plane::Row => whole = true,
                    Plane::Bytes => cut = true,
                }
            }
            Record::Lift(_) => {}
        }
    }
    if whole {
        Again::Drop
    } else if (cut || whole) && has_bytes {
        Again::KeepWithoutBytes
    } else {
        Again::Keep
    }
}

/// Whether a `steward_purge` counts for the reader (CC 4.5.3, CC 3.3.2): `head`, the bundle its `refs.head` names, is one of
/// the reader's bundles in force ([`Root::heads`]), and `signers` are a strict majority of that bundle's holders (the root's
/// count, as [`Root::rebind_counts`] reads it). `Ok` where it counts; else the root's reason: `genesis_bundle_not_anchored`,
/// `purge_head_not_in_force`, `rebind_bundle_void`, `rebind_bundle_not_in_line`, `rebind_count_short`. A head that is in force
/// beside a concurrent head not in its line is refused by the line check (fail closed).
pub fn purge_counted_why<B, G>(
    root: &Root<'_, B, G>,
    head: &B::Id,
    signers: &[B::Key],
    rd: &Reader<B::Id, B::Key>,
) -> Result<(), PurgeWhy>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    let hs = root.heads(rd).ok_or(PurgeWhy::Root(crate::root::Why::GenesisBundleNotAnchored))?;
    if !hs.contains(head) {
        return Err(PurgeWhy::HeadNotInForce);
    }
    root.rebind_counts_why(head, signers, rd).map_err(PurgeWhy::Root)
}

/// [`purge_counted_why`] as the token string: one reading, two shapes.
#[deprecated(note = "use purge_counted_why: one reading, typed")]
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
    purge_counted_why(root, head, signers, rd).map_err(PurgeWhy::as_str)
}
