//! **A subject's stance toward a target** (CC 3.3.1: `consent:state:{stance}`): the fold of the stance rows one
//! subject has made about one target. `models/causal_kernel/consent_state.py`.
//!
//! `consent:scope:{kind}` is not a row: it is the `scope` member of a `consent:state:granted` row (CC 3.3.1), so a
//! grant's scope is read from the grant, here ([`stance_fold`]'s `scope`).
//!
//! The reading is the slot's ([`derived::slot_spoken`], rules 2 and 3 of CC 2.7.7) and nothing more:
//!
//! - **Winners by causal past.** Only the frontier of the stance rows speaks: a row with another in its past is
//!   overridden by it. "`revoked` overrides prior `granted`" is the causal case, a revocation with the grant in its
//!   past; a grant with the revocation in its past is a later grant, and consent stands again.
//! - **Concurrent `granted` and `revoked` of one subject on one target: neither counts** (rule 2). No grant counting
//!   means no consent, so the answer is restrictive with no "most restrictive wins" rule: it is [`Stance::None`]. A
//!   revocation that is concurrent with a grant revokes nothing the grant says.
//! - **Concurrent grants both count** (rule 2, "both count"): consent stands for each, and the scope in force is the
//!   union of their `scope` members; the grants differ in scope only, never in kind.
//! - **A later row of the subject that names both decides** (rule 3): it has both in its past, so it is the frontier.
//!   A deciding row may also name the stance it speaks for (`picks`, as [`derived::slot`]).
//! - **The target's own end is separate** (CC 2.4.1.1 rule 2): the subject's `withdraws` of the target ends the
//!   target itself, whatever its stances say, and is read by the caller where it reads who may withdraw
//!   ([`crate::withdraws::admits`]; `target_ended`). It is [`Stance::Ended`], not a revocation, and no stance row
//!   revives a target that has ended.
//!
//! A stance word that is neither `granted` nor `revoked` ([`Word::Other`]) is no consent: where it is on the frontier
//! the answer is [`Stance::None`] (fail closed). The rows are the concluded rows of one (subject, target), the
//! caller's; a row not concluded is not read. No clock, rank or id is read.

use crate::derived;
use crate::layers::Concluded;
use crate::Row;
use alloc::collections::BTreeSet;
use alloc::vec::Vec;

/// The stance a row states.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Word {
    /// `consent:state:granted`.
    Granted,
    /// `consent:state:revoked`.
    Revoked,
    /// Any other stance word: read as no consent.
    Other,
}

/// What a subject's stance rows conclude toward one target.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Stance<T> {
    /// No grant counts: no row, a concurrent grant and revocation (neither counts), or a stance word not read.
    None,
    /// Consent stands, with the scope the counting grants state (their union).
    Granted(BTreeSet<T>),
    /// The frontier of the stance rows is revocations alone.
    Revoked,
    /// The target itself has ended (its withdrawal by the subject): no stance is read.
    Ended,
}

/// The stance of the rows `rows` (concluded stance rows of one subject on one target). `word(r)` is the row's
/// stance, `scope(r)` the `scope` members of a grant, `picks(r)` the stance a deciding row speaks for, and
/// `target_ended` whether the target has ended ([`Stance::Ended`]).
pub fn stance_fold<R: Row, T: Ord + Clone>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    word: impl Fn(&R) -> Word,
    scope: impl Fn(&R) -> BTreeSet<T>,
    picks: impl Fn(&R) -> Option<R::Id>,
    target_ended: bool,
) -> Stance<T> {
    if target_ended {
        return Stance::Ended;
    }
    let held: Vec<usize> = rows.iter().copied().filter(|&i| c.concluded(i)).collect();
    let spoken = derived::slot_spoken(c, &held, picks, |r| (word(r), scope(r)));
    let words: BTreeSet<Word> = spoken.iter().map(|(_, (w, _))| *w).collect();
    match words.iter().next() {
        Some(Word::Granted) if words.len() == 1 => {
            Stance::Granted(spoken.iter().flat_map(|(_, (_, s))| s.iter().cloned()).collect())
        }
        Some(Word::Revoked) if words.len() == 1 => Stance::Revoked,
        _ => Stance::None,
    }
}
