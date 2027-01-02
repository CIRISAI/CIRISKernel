//! **Which occurrence holds a session** (CC 3.1.3.1 "`session:*`"; the constant `session_claim_max_secs`):
//! [`holder`]. `models/causal_kernel/session.py`; rules page `models/causal_kernel/SESSION_HOLDER.md`.
//!
//! The host keys the `session:*` rows by `(community_id, session_id)` and hands in the rows of one key. Each is a claim or
//! not: a row with no `community_id`, `session_id` or `claimed_at`, or no `valid_until`, or about an occurrence other than its
//! signer, is no claim; a lease that does not run forward from its `claimed_at` for at most 86,400 s is out of the window
//! (`session_claim_out_of_window`) and never enters the fold. A renewal keeps its claim's place only where it supersedes a
//! claim of its own signer, begins before that claim ends, and states the claim's place in `held_since`; else it concludes
//! nothing (`session_renewal_mismatch`), as a row that supersedes a row that concluded nothing does. The holder is the earliest
//! place among the claims live at `now`, ties on the lowest key, whatever the order of arrival. A superseded claim is live until
//! its successor's `claimed_at`. No live claim: [`Holder::Unclaimed`]; no weak claim exists. A renewal of a row not held waits.
//!
//! A pure function of the rows and `now`.

use alloc::collections::BTreeMap;
use alloc::vec::Vec;

/// The longest lease of a claim, in milliseconds (`session_claim_max_secs`, 86,400 s).
pub const SESSION_CLAIM_MAX_MS: i64 = 86_400_000;

/// A `session:*` row of one `(community_id, session_id)`. Instants are POSIX milliseconds.
pub trait SessionRow {
    /// A row id.
    type Id: Ord + Clone;
    /// A key.
    type Key: Ord + Clone;
    /// The row's id.
    fn id(&self) -> &Self::Id;
    /// The key that signed it: the claiming occurrence.
    fn signer(&self) -> &Self::Key;
    /// The occurrence the row is about (`attested_key_id`).
    fn subject(&self) -> &Self::Key;
    /// Whether the row states its `community_id`, `session_id` and `claimed_at`.
    fn has_key_members(&self) -> bool;
    /// `claimed_at`.
    fn claimed_at(&self) -> i64;
    /// `valid_until`, where stated.
    fn valid_until(&self) -> Option<i64>;
    /// `held_since`, where stated.
    fn held_since(&self) -> Option<i64>;
    /// The row this one supersedes, where it names one.
    fn supersedes(&self) -> Option<&Self::Id>;
}

/// Why a row is no claim that folds.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Nothing {
    /// A member is missing, or the row is not its own occurrence's.
    NotAClaim,
    /// The lease is not forward, or is over a day (`session_claim_out_of_window`).
    OutOfWindow,
    /// The renewal does not keep the place (`session_renewal_mismatch`).
    RenewalMismatch,
}

/// The answer of [`holder`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Holder<I, K> {
    /// The occurrence that holds the session, the claim that says so, and its place (a kept `held_since`, else `claimed_at`).
    Holder {
        /// The occurrence.
        key: K,
        /// The claim.
        claim: I,
        /// Its place.
        place: i64,
    },
    /// No claim is live: nobody acts.
    Unclaimed,
    /// A renewal names a row not held: nothing is said until it is.
    Waits(Vec<I>),
}

#[derive(Clone)]
enum Fold<I> {
    Concludes(i64),
    Nothing(Nothing),
    Wait(I),
}

fn fold<'a, R: SessionRow>(
    r: &'a R,
    by: &BTreeMap<R::Id, &'a R>,
    memo: &mut BTreeMap<R::Id, Fold<R::Id>>,
    stack: &mut Vec<R::Id>,
) -> Fold<R::Id> {
    if let Some(f) = memo.get(r.id()) {
        return f.clone();
    }
    if stack.contains(r.id()) {
        return Fold::Nothing(Nothing::RenewalMismatch);
    }
    stack.push(r.id().clone());
    let out = fold_one(r, by, memo, stack);
    stack.pop();
    memo.insert(r.id().clone(), out.clone());
    out
}

fn fold_one<'a, R: SessionRow>(
    r: &'a R,
    by: &BTreeMap<R::Id, &'a R>,
    memo: &mut BTreeMap<R::Id, Fold<R::Id>>,
    stack: &mut Vec<R::Id>,
) -> Fold<R::Id> {
    let Some(until) = r.valid_until() else { return Fold::Nothing(Nothing::NotAClaim) };
    if !r.has_key_members() || r.subject() != r.signer() {
        return Fold::Nothing(Nothing::NotAClaim);
    }
    let at = r.claimed_at();
    if at >= until || until - at > SESSION_CLAIM_MAX_MS {
        return Fold::Nothing(Nothing::OutOfWindow);
    }
    let bad = Fold::Nothing(Nothing::RenewalMismatch);
    let (Some(held), Some(sup)) = (r.held_since(), r.supersedes()) else {
        return if r.held_since().is_none() && r.supersedes().is_none() { Fold::Concludes(at) } else { bad };
    };
    let Some(old) = by.get(sup).copied() else { return Fold::Wait(sup.clone()) };
    match fold(old, by, memo, stack) {
        Fold::Concludes(_) => {}
        Fold::Wait(i) => return Fold::Wait(i),
        Fold::Nothing(_) => return bad,
    }
    let old_until = old.valid_until().unwrap_or(i64::MIN);
    let want = old.held_since().unwrap_or(old.claimed_at());
    if r.signer() != old.signer() || at >= old_until || held != want {
        return bad;
    }
    Fold::Concludes(held)
}

/// The standing of each claim of the rows handed in: `Ok(place)` where it concludes.
pub fn folded<R: SessionRow>(rows: &[R]) -> BTreeMap<R::Id, Result<i64, Nothing>> {
    let by: BTreeMap<R::Id, &R> = rows.iter().map(|r| (r.id().clone(), r)).collect();
    let mut memo = BTreeMap::new();
    rows.iter()
        .filter_map(|r| match fold(r, &by, &mut memo, &mut Vec::new()) {
            Fold::Concludes(p) => Some((r.id().clone(), Ok(p))),
            Fold::Nothing(n) => Some((r.id().clone(), Err(n))),
            Fold::Wait(_) => None,
        })
        .collect()
}

/// Which occurrence holds the session at `now` (milliseconds), over the rows of one `(community_id, session_id)`.
pub fn holder<R: SessionRow>(rows: &[R], now: i64) -> Holder<R::Id, R::Key> {
    let by: BTreeMap<R::Id, &R> = rows.iter().map(|r| (r.id().clone(), r)).collect();
    let mut memo = BTreeMap::new();
    let mut waits = Vec::new();
    let mut concluded: Vec<(&R, i64)> = Vec::new();
    for r in rows {
        match fold(r, &by, &mut memo, &mut Vec::new()) {
            Fold::Concludes(p) => concluded.push((r, p)),
            Fold::Wait(i) => waits.push(i),
            Fold::Nothing(_) => {}
        }
    }
    if !waits.is_empty() {
        waits.sort();
        waits.dedup();
        return Holder::Waits(waits);
    }
    let mut best: Option<(i64, &R)> = None;
    for &(r, place) in &concluded {
        let until = r.valid_until().unwrap_or(i64::MIN);
        if now >= until || r.claimed_at() > now {
            continue;
        }
        // a superseded claim is live until its successor's claimed_at, never before
        let ended = concluded.iter().any(|(s, _)| s.supersedes() == Some(r.id()) && now >= s.claimed_at());
        if ended {
            continue;
        }
        let better = match best {
            None => true,
            Some((p, b)) => (place, r.signer()) < (p, b.signer()),
        };
        if better {
            best = Some((place, r));
        }
    }
    match best {
        None => Holder::Unclaimed,
        Some((place, r)) => Holder::Holder { key: r.signer().clone(), claim: r.id().clone(), place },
    }
}
