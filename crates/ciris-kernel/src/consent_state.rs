//! **A party's stance toward a target** (CC 3.3.1: `consent:state:{stance}`; the fold of `consent:community_trust`): the
//! per-party boundary fold, as the Constitution corrected it on 2026-12-01. `models/causal_kernel/consent_state.py`.
//! It replaces the 0.6.9 fold by causal-past frontier, which was wrong.
//!
//! > Each party's consent is its own, and each party's rows are folded apart from every other party's. A `withdraws` /
//! > `recants` is a boundary, not a deletion: a party's latest admitted revocation's `asserted_at` is that party's `R`.
//! > That party's own grants with `asserted_at ≤ R` are out of the fold, whichever row the revocation named, so revoking
//! > the newest grant never resurrects an older one. A party's revocation ends that party's consent, and only that
//! > party's own later grant, naming the revocation it follows, undoes it. A grant by another party does not restore it.
//! > ... no grant means no consent. `consent:state:*` rows on one subject use the same boundary fold.
//!
//! The rows are the concluded rows of one subject on one target, the caller's. A row's [`Word::Revoked`] is a
//! `consent:state:revoked` row or an admitted `withdraws` / `recants` of one of the party's grants
//! ([`crate::withdraws::admits`]; the caller presents it so). [`stance_fold`] answers for one party, `whose`:
//!
//! - **`R`** is the greatest `asserted_at` among the party's revocations ([`Stance::Revoked`] where one stands and no
//!   grant counts). A revocation stating no instant
//!   leaves `R` unbounded (fail closed: no grant counts unless it names that revocation).
//! - **A grant counts** where the party has no revocation, or where EVERY admitted revocation of the party is in its causal
//!   past (directly or through the chain of rows it extends, "naming the revocation it follows"; a regrant concurrent with a
//!   newer revocation is out though it has an older one in its past) and its own
//!   `asserted_at` is after `R`. A grant at or before `R` is out whatever it names; one stating no instant, with `R`
//!   stated, is out. A grant that names no revocation, or only an earlier one, does not undo the revocation, and a grant
//!   concurrent with a revocation that does not name it is out.
//! - **Between one party's own counting grants** the frontier by causal past speaks (CC 3.5.1: a row replaces every row
//!   it has in its causal past); concurrent grants both count and the scope in force is the union of their `scope`
//!   members. There is no "both or neither" and no deciding row (rules 2 and 3 of CC 2.7.7 are not this fold).
//!   [`stance_fold`] names no row. [`stance_fold_with_basis`] answers the same stance and also names the rows it rests
//!   on, as evidence for a caller such as a capacity row's `evidence_refs` (CC 3.4.5): the frontier counting grants, each
//!   with its own `scope` (their union is the `Granted` set), or the frontier revocations of the party (no scope), or
//!   the caller's end rows of the target. It names no row that DECIDES between grants: rules 2 and 3 of CC 2.7.7 are
//!   still not this fold. A caller filtering by scope keeps the [`Basis`] rows whose scope covers its scope.
//! - **Another party's rows are not read**: its grant restores nothing and its revocation ends nothing of this party's.
//!   A caller folds each party apart ([`stance_fold`] once per party) and reads the conjunction its family states (for
//!   `consent:community_trust`: capture runs only while every party a grant binds has a live consent, with the rows
//!   grouped by `attested_key_id`; the grouping and the conjunction are the caller's, the per-party fold is this one).
//! - **The target's own end is separate** (CC 2.4.1.1 rule 2): the subject's `withdraws` of the target ends the target
//!   itself, whatever its stances say, and is read by the caller ([`crate::withdraws::admits`]; `target_ended`). It is
//!   [`Stance::Ended`], not a revocation, and no stance row revives a target that has ended.
//! - **`consent:scope:{kind}`** is not a row of this fold: it is the `scope` member of a `consent:state:granted` row
//!   (read here as the grant's `scope`), and a `consent:scope:{kind}` row, if anyone emits one, is admitted and read by
//!   nothing (CC 3.3.1: "descriptive — no fold reads it and it confers nothing"). A `granted` without its `scope` member
//!   is malformed (the door's, not this fold's).
//!
//! - **The joint reading of a `capacity:*` row** (Constitution C1.1, ruling of 2026-12-04): [`joint`] combines the parties'
//!   folds (for an agent K: K and its owner, the owner's row counting toward K only with `for_key_id == K`, the
//!   caller's selection). Granted where at least one party's fold is `Granted` with a basis row covering the want and
//!   NO party's fold is `Revoked` (any party's standing revoke wins) or `Ended` (fail closed). A party that is `None`
//!   neither grants nor blocks; expiry is the caller's (it drops expired [`Basis`] rows before combining).
//! - **A consent `scope` follows segment narrowing** (C1.3, CC 3.3.1 sub-scoping): [`scope_covers`], which is
//!   [`crate::seat::covers`] and not the replication-class rule [`crate::consent::covers_class`].
//!
//! - **Whose consent a row states** (Constitution C1.8, ruling of 2026-12-04): (a) a consent row's party is the person its
//!   signer speaks for AT THAT ROW, `Reading::person(signer, row, true)`: a self's roster keys are one party; the party
//!   is never the signer key and never the person read at the head (an owner revokes with roster key A, A is later
//!   evicted, the same self grants with key B naming that revocation: Granted). (b) A grant whose signer resolves to no
//!   person at that row counts for no one. (c) A revoke whose signer resolves to no person at that row BLOCKS (a
//!   principal's key in doubt): it stands until that same key grants again naming it (a per-key fold of the unresolved
//!   key) or the revoke is withdrawn, and even then that key's grant grants nothing, it only lifts its own block.
//!   [`Party`], [`party_of`]; [`consent_read`] is the one reading a capacity row's consent calls, and
//!   [`consent_read_why`] the same reading with the reason it did not grant ([`NotGranted`]).
//!
//! - **A withdrawn revocation (C1.9)** (Constitution ruling): a revoke that is later withdrawn still sets its party's
//!   boundary, at the later of its own instant and the withdrawal's. Only that party's own later grant, naming what it
//!   follows, undoes it; a withdrawal never does. This needs no logic here, only a contract on the caller: it MUST NOT
//!   drop a withdrawn revoke. It presents the withdrawn revoke unchanged ([`Word::Revoked`] at its own instant), and it
//!   presents the `withdraws` / `recants` row that targets it ALSO as [`Word::Revoked`], at the withdrawal's own
//!   instant, naming the revoke. A withdrawal is one of the party's revoked rows like any other: a grant that names
//!   only the revocation does not have the withdrawal in its past and stays out.
//!
//! A stance word that is neither `granted` nor `revoked` ([`Word::Other`]) is not read. The answer is a function of the
//! concluded rows and the boundary instants they state (each party's own); no clock, rank or id is read, and no instant
//! of one party is compared with another's.

use crate::layers::Concluded;
use crate::Row;
use alloc::collections::BTreeSet;
use alloc::vec::Vec;

/// The stance a row states.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Word {
    /// `consent:state:granted`.
    Granted,
    /// `consent:state:revoked`, or an admitted `withdraws` / `recants` of the party's grant.
    Revoked,
    /// Any other stance word: not read.
    Other,
}

/// What a party's rows conclude toward one target.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Stance<T> {
    /// No grant counts and the party has no revocation: no row, or only words not read. No consent.
    None,
    /// Consent stands, with the scope the counting grants state (their union).
    Granted(BTreeSet<T>),
    /// The party's revocation stands: no grant of its own names it and follows it. No consent.
    Revoked,
    /// The target itself has ended (its withdrawal by the subject): no stance is read.
    Ended,
}

/// A row a stance rests on (see [`stance_fold_with_basis`]): its index in the caller's graph and, for a counting grant,
/// that row's own `scope` (empty for a revocation or an end row).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Basis<T> {
    /// The row's index in the graph the fold read (`c.g.row(row)`).
    pub row: usize,
    /// For a counting grant, its own `scope` members; empty for a revocation or an end row.
    pub scope: BTreeSet<T>,
}

/// The stance of party `whose` over `rows` (concluded rows of one subject on one target, of every party). `party(r)` is
/// whose consent a row states, `word(r)` its stance, `at(r)` its own `asserted_at` (`None` where it states none),
/// `scope(r)` the `scope` members of a grant, and `target_ended` whether the target has ended ([`Stance::Ended`]).
/// Names no row; see [`stance_fold_with_basis`].
#[allow(clippy::too_many_arguments)]
pub fn stance_fold<R: Row, P: PartialEq, T: Ord + Clone, I: Ord + Copy>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    whose: &P,
    party: impl Fn(&R) -> P,
    word: impl Fn(&R) -> Word,
    at: impl Fn(&R) -> Option<I>,
    scope: impl Fn(&R) -> BTreeSet<T>,
    target_ended: bool,
) -> Stance<T> {
    fold(c, rows, whose, party, word, at, scope, target_ended).0
}

/// [`stance_fold`]'s stance (unchanged) and the rows it rests on, in ascending row index. `target_end` are the caller's
/// admitted end rows of the target: non-empty gives [`Stance::Ended`] with one [`Basis`] each (empty scope). Otherwise:
/// `Granted` names each frontier counting grant with its own scope; `Revoked` each revocation of the party on the
/// frontier of the party's revocations (empty scope); `None` names nothing.
#[allow(clippy::too_many_arguments)]
pub fn stance_fold_with_basis<R: Row, P: PartialEq, T: Ord + Clone, I: Ord + Copy>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    whose: &P,
    party: impl Fn(&R) -> P,
    word: impl Fn(&R) -> Word,
    at: impl Fn(&R) -> Option<I>,
    scope: impl Fn(&R) -> BTreeSet<T>,
    target_end: &[usize],
) -> (Stance<T>, Vec<Basis<T>>) {
    let (stance, basis) = fold(c, rows, whose, party, word, at, scope, !target_end.is_empty());
    if target_end.is_empty() {
        return (stance, basis);
    }
    let ends: BTreeSet<usize> = target_end.iter().copied().collect();
    (stance, ends.into_iter().map(|row| Basis { row, scope: BTreeSet::new() }).collect())
}

/// The one fold body: the stance and its basis (none for `Ended`, which the caller fills from its end rows).
#[allow(clippy::too_many_arguments)]
fn fold<R: Row, P: PartialEq, T: Ord + Clone, I: Ord + Copy>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    whose: &P,
    party: impl Fn(&R) -> P,
    word: impl Fn(&R) -> Word,
    at: impl Fn(&R) -> Option<I>,
    scope: impl Fn(&R) -> BTreeSet<T>,
    target_ended: bool,
) -> (Stance<T>, Vec<Basis<T>>) {
    if target_ended {
        return (Stance::Ended, Vec::new());
    }
    let mine: Vec<usize> = rows.iter().copied().filter(|&i| c.concluded(i) && party(c.g.row(i)) == *whose).collect();
    let grants: Vec<usize> = mine.iter().copied().filter(|&i| word(c.g.row(i)) == Word::Granted).collect();
    let revs: Vec<usize> = mine.iter().copied().filter(|&i| word(c.g.row(i)) == Word::Revoked).collect();
    let counting: Vec<usize> = if revs.is_empty() {
        grants
    } else {
        let unbounded = revs.iter().any(|&v| at(c.g.row(v)).is_none());
        let bound: Option<I> = if unbounded { None } else { revs.iter().filter_map(|&v| at(c.g.row(v))).max() };
        grants
            .into_iter()
            .filter(|&g| {
                let follows = revs.iter().all(|&v| c.g.in_past(v, g));
                let after = match (bound, at(c.g.row(g))) {
                    (None, _) => true,
                    (Some(b), Some(t)) => t > b,
                    (Some(_), None) => false,
                };
                follows && after
            })
            .collect()
    };
    if counting.is_empty() {
        if revs.is_empty() {
            return (Stance::None, Vec::new());
        }
        let mut front = c.g.frontier(&revs);
        front.sort_unstable();
        return (Stance::Revoked, front.into_iter().map(|row| Basis { row, scope: BTreeSet::new() }).collect());
    }
    let mut front = c.g.frontier(&counting);
    front.sort_unstable();
    let basis: Vec<Basis<T>> = front.into_iter().map(|row| Basis { row, scope: scope(c.g.row(row)) }).collect();
    (Stance::Granted(basis.iter().flat_map(|b| b.scope.iter().cloned()).collect()), basis)
}

/// Whether a consent `scope` token held covers the scope wanted: the consent-scope vocabulary's covers rule
/// (Constitution C1.3, ruling of 2026-12-04; CC 3.3.1 sub-scoping). Segment narrowing: `analyze` covers
/// `analyze:capacity`; `analyze:capacity` covers itself and NOT a bare `analyze`; `analyze:train` does not cover
/// `analyze:capacity`. It is [`crate::seat::covers`] (delegated, one rule), NOT [`crate::consent::covers_class`]
/// (the replication-class vocabulary's trailing-colon namespace rule).
pub fn scope_covers(have: &str, want: &str) -> bool {
    crate::seat::covers(have, want)
}

/// The joint consent reading for a `capacity:*` row (Constitution C1.1, ruling of 2026-12-04). `folds` is each party's
/// [`stance_fold_with_basis`] result (the stance and its [`Basis`] rows), in any order. `None` (not granted) where any
/// fold is [`Stance::Revoked`] or [`Stance::Ended`] (any party's standing revoke wins; an ended target fails closed),
/// or where no [`Stance::Granted`] fold has a basis row with a scope entry that covers `want` ([`scope_covers`]).
/// Otherwise `Some(rows)`: the ascending, deduplicated row indices of every such covering basis row across the
/// granted folds, the evidence for `evidence_refs`. A [`Stance::None`] party neither grants nor blocks.
///
/// Expiry is the caller's: it drops expired [`Basis`] rows before combining, so a party whose grants have all
/// expired contributes nothing (its fold, rebuilt without them, is `None`, or its basis is empty) and blocks nothing.
pub fn joint<T: AsRef<str>>(folds: &[(Stance<T>, Vec<Basis<T>>)], want: &str) -> Option<Vec<usize>> {
    let all: Vec<(bool, &Stance<T>, &[Basis<T>])> = folds.iter().map(|(s, b)| (true, s, b.as_slice())).collect();
    classify(&all, want, |_| false).ok()
}

/// Whose consent a row states (Constitution C1.8, ruling of 2026-12-04).
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Party<K> {
    /// The person the row's signer speaks for at that row.
    Person(K),
    /// A row whose signer resolves to no person at that row (the signer key).
    Unresolved(K),
}

/// The party of a row signed by `signer`, read AT `row` (inclusive): `Person(p)` where `rd.person(signer, row, true)`
/// is `Some(p)`, else `Unresolved(signer)` (C1.8 a). The row is AUTHORED by `signer`, so the reading's `person` is
/// [`crate::seat::author_person_at`] (M10.5): a GRANT the key's ended voice does not reach is `Unresolved` and counts for no
/// one. A revocation is read by [`revoker_party_of`] (M10.6').
pub fn party_of<I, K: Clone>(rd: &dyn crate::consent::Reading<I, K>, signer: &K, row: &I) -> Party<K> {
    match rd.person(signer, row, true) {
        Some(p) => Party::Person(p),
        None => Party::Unresolved(signer.clone()),
    }
}

/// The party of a consent REVOCATION signed by `signer` at `row` (M10.6'): `Person(p)` where `rd.revoker(signer, row)` is
/// `Some(p)`, else `Unresolved(signer)`. A revocation an ended key's end does not reach still blocks as that person's, and
/// only that person's later grant naming it lifts it; it is never more than a block ([`crate::consent::Reading::revoker`]).
pub fn revoker_party_of<I, K: Clone>(rd: &dyn crate::consent::Reading<I, K>, signer: &K, row: &I) -> Party<K> {
    match rd.revoker(signer, row) {
        Some(p) => Party::Person(p),
        None => Party::Unresolved(signer.clone()),
    }
}

/// Why [`consent_read_why`] did not grant (Persist's scorer reports Granted, Revoked, Expired or Unspecified from it
/// and never re-derives the fold). Precedence: `Ended`, `Revoked`, (granted if any unexpired covering row exists),
/// `Expired`, `NotCovered`, `None`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum NotGranted {
    /// The target ended (any party's fold is [`Stance::Ended`]).
    Ended,
    /// Some party's fold is [`Stance::Revoked`] (an unresolved party's included). The rows are the union of those folds'
    /// basis rows (their frontier revocations), ascending, deduplicated.
    Revoked(Vec<usize>),
    /// No party blocks, and some [`Stance::Granted`] person fold has basis rows whose scope covers `want`, but every
    /// covering row is expired. The rows are those expired covering rows, ascending, deduplicated.
    Expired(Vec<usize>),
    /// No party blocks, some person fold is [`Stance::Granted`], but no basis row's scope covers `want`.
    NotCovered,
    /// No party blocks and no person fold is [`Stance::Granted`]: unspecified.
    None,
}

impl NotGranted {
    /// The reason's token. The text names no token for a consent that is not granted: these are the crate's own words
    /// (`REFUSALS.md`, names owed by the text).
    pub fn as_str(&self) -> &'static str {
        match self {
            NotGranted::Ended => "ended",
            NotGranted::Revoked(_) => "revoked",
            NotGranted::Expired(_) => "expired",
            NotGranted::NotCovered => "not_covered",
            NotGranted::None => "not_granted",
        }
    }
}

/// The one reading a capacity row's consent calls (Constitution C1.8 on C1.1). `principals` are the PERSON ids of the
/// consenting parties (the caller maps [`crate::consent::principals`] through the person reading at its cut: for an
/// agent K, K itself and its owner's person). Each row's party is [`party_of`] at that row. Folded apart
/// ([`stance_fold_with_basis`]): each `Party::Person(p)` for `p` in `principals` (a person not in `principals` is no
/// party and its rows are never read), and each `Party::Unresolved(k)` that has a revoking row among `rows`. Expired
/// basis rows (`expired(row index)`) are dropped. An unresolved party contributes only a block: `Revoked` or `Ended`
/// blocks, `Granted` (it lifted its own block) contributes no grant and no evidence (C1.8 b, c). The combination is
/// [`joint`]. `None` is not granted; `Some(rows)` the evidence rows, ascending. It is [`consent_read_why`]`.ok()`.
#[allow(clippy::too_many_arguments)]
pub fn consent_read<R: Row, T: Ord + Clone + AsRef<str>, I: Ord + Copy>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    principals: &BTreeSet<R::Key>,
    rd: &dyn crate::consent::Reading<R::Id, R::Key>,
    word: impl Fn(&R) -> Word,
    at: impl Fn(&R) -> Option<I>,
    scope: impl Fn(&R) -> BTreeSet<T>,
    target_end: &[usize],
    expired: impl Fn(usize) -> bool,
    want: &str,
) -> Option<Vec<usize>> {
    consent_read_why(c, rows, principals, rd, word, at, scope, target_end, expired, want).ok()
}

/// [`consent_read`] with the reason it did not grant: `Ok(rows)` is exactly what `consent_read` returns (the unexpired
/// covering basis rows, ascending); `Err(`[`NotGranted`]`)` says why not. The one body: the folds are computed once, and
/// the expired rows are classified before they are dropped.
#[allow(clippy::too_many_arguments)]
pub fn consent_read_why<R: Row, T: Ord + Clone + AsRef<str>, I: Ord + Copy>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    principals: &BTreeSet<R::Key>,
    rd: &dyn crate::consent::Reading<R::Id, R::Key>,
    word: impl Fn(&R) -> Word,
    at: impl Fn(&R) -> Option<I>,
    scope: impl Fn(&R) -> BTreeSet<T>,
    target_end: &[usize],
    expired: impl Fn(usize) -> bool,
    want: &str,
) -> Result<Vec<usize>, NotGranted> {
    let mut who: BTreeSet<Party<R::Key>> = principals.iter().cloned().map(Party::Person).collect();
    for &i in rows.iter().filter(|&&i| c.concluded(i)) {
        let r = c.g.row(i);
        if word(r) == Word::Revoked {
            let p = party_of(rd, r.signer(), r.id());
            if matches!(p, Party::Unresolved(_)) {
                who.insert(p);
            }
        }
    }
    // each party's fold, once: (is a person, stance, basis rows with expired ones still in)
    let folds: Vec<(bool, Stance<T>, Vec<Basis<T>>)> = who
        .iter()
        .map(|w| {
            let (st, basis) = stance_fold_with_basis(
                c,
                rows,
                w,
                |r| party_of(rd, r.signer(), r.id()),
                &word,
                &at,
                &scope,
                target_end,
            );
            (matches!(w, Party::Person(_)), st, basis)
        })
        .collect();
    let all: Vec<(bool, &Stance<T>, &[Basis<T>])> = folds.iter().map(|(p, s, b)| (*p, s, b.as_slice())).collect();
    classify(&all, want, expired)
}

/// THE one combination of the parties' folds (C1.1, C1.8, C1.9): [`joint`] and [`consent_read_why`] both read it.
/// Each fold is (whether it is a person's, its stance, its basis rows with any expired ones still in). Ended blocks
/// first, then Revoked (its rows: the Revoked folds' basis); only a person's Granted fold grants, by its rows whose
/// scope covers `want`; an expired covering row is no evidence.
fn classify<T: AsRef<str>>(
    folds: &[(bool, &Stance<T>, &[Basis<T>])],
    want: &str,
    expired: impl Fn(usize) -> bool,
) -> Result<Vec<usize>, NotGranted> {
    if folds.iter().any(|(_, s, _)| matches!(s, Stance::Ended)) {
        return Err(NotGranted::Ended);
    }
    let revoked: BTreeSet<usize> = folds
        .iter()
        .filter(|(_, s, _)| matches!(s, Stance::Revoked))
        .flat_map(|(_, _, b)| b.iter().map(|b| b.row))
        .collect();
    if folds.iter().any(|(_, s, _)| matches!(s, Stance::Revoked)) {
        return Err(NotGranted::Revoked(revoked.into_iter().collect()));
    }
    // only person folds grant (an unresolved key that lifted its own block grants nothing and is no evidence)
    let mut granted = false;
    let (mut live, mut dead): (BTreeSet<usize>, BTreeSet<usize>) = (BTreeSet::new(), BTreeSet::new());
    for (_, _, basis) in folds.iter().filter(|(p, s, _)| *p && matches!(s, Stance::Granted(_))) {
        granted = true;
        for b in basis.iter().filter(|b| b.scope.iter().any(|t| scope_covers(t.as_ref(), want))) {
            if expired(b.row) {
                dead.insert(b.row);
            } else {
                live.insert(b.row);
            }
        }
    }
    if !live.is_empty() {
        Ok(live.into_iter().collect())
    } else if !dead.is_empty() {
        Err(NotGranted::Expired(dead.into_iter().collect()))
    } else if granted {
        Err(NotGranted::NotCovered)
    } else {
        Err(NotGranted::None)
    }
}
