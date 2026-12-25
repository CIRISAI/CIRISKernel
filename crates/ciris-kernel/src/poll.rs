//! The count of a choice among options, free of any row family (CC 4.5.13 "Ranked choice is one count, and any choice among
//! options may use it"). The reference is `models/causal_kernel/poll_count.py`; the cases are `poll_count.json`.
//!
//! The options are in their declared order. A ballot is a person and a choice (the rule [`Rule::Majority`]: one option) or a
//! ranking (the rule [`Rule::Ranked`]: best first, at most `ranks` options, three where none is declared). One ballot a
//! person: a person's agreeing ballots are one, disagreeing ballots none. What a node keeps is the [`Tally`]: how many
//! ballots carry each choice or ranking, a sum, so the tally of two parts is the sum of their tallies. The count is made from
//! the tally alone: a floor of two voices (fewer voters seat nothing); [`Rule::Majority`]: the option holding more than half
//! of the voters; [`Rule::Ranked`]: instant runoff, the options no counting ballot places first going out together (E1 of
//! CIRISConstitution#241), then the weakest standing option, a tie for weakest going against the option later in the declared
//! order. No poll opens in this release: this is the count only.
//!
//! A tally comes from a caller, so no arithmetic here may panic or wrap: sums saturate, a majority is read as `n > voters - n`
//! (never `2 * n`), the floor is compared as `u64`. An option declared twice is read once, at its first place in the order
//! ([`declared`]): a ballot naming it counts for that one option.
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// The least number of voters a count takes (the floor of two voices).
pub const FLOOR: usize = 2;
/// The ranks a ballot may carry where the poll declares none.
pub const DEFAULT_RANKS: usize = 3;

/// A poll's rule of count.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Rule {
    /// A strict majority of those who voted.
    Majority,
    /// Ranked choice.
    Ranked,
}

/// How many ballots carry each choice (a one-option ranking for [`Rule::Majority`]) or ranking.
pub type Tally<O> = BTreeMap<Vec<O>, u64>;

/// The options once each, in their declared order: an option declared twice is the first one only.
pub fn declared<O: Ord + Clone>(options: &[O]) -> Vec<O> {
    let mut seen = BTreeSet::new();
    options.iter().filter(|o| seen.insert((*o).clone())).cloned().collect()
}

/// One ballot a person: the choices each person's ballots agree on; a person whose ballots disagree has none. A ballot naming an
/// option the poll lacks, naming one twice, naming none, or more than `ranks` (one for [`Rule::Majority`]) is void.
pub fn fold<P: Ord + Clone, O: Ord + Clone>(
    ballots: &[(P, Vec<O>)],
    options: &[O],
    rule: Rule,
    ranks: usize,
) -> BTreeMap<P, Vec<O>> {
    let max = if rule == Rule::Majority { 1 } else { ranks };
    let mut per: BTreeMap<P, BTreeSet<Vec<O>>> = BTreeMap::new();
    for (p, c) in ballots {
        let distinct: BTreeSet<&O> = c.iter().collect();
        if c.is_empty() || c.len() > max || distinct.len() != c.len() || !c.iter().all(|o| options.contains(o)) {
            continue;
        }
        per.entry(p.clone()).or_default().insert(c.clone());
    }
    per.into_iter().filter(|(_, s)| s.len() == 1).map(|(p, mut s)| (p, s.pop_first().unwrap_or_default())).collect()
}

/// The tally of `ballots`.
pub fn tally<P: Ord + Clone, O: Ord + Clone>(ballots: &[(P, Vec<O>)], options: &[O], rule: Rule, ranks: usize) -> Tally<O> {
    let mut t = Tally::new();
    for c in fold(ballots, options, rule, ranks).into_values() {
        let n = t.entry(c).or_insert(0u64);
        *n = n.saturating_add(1);
    }
    t
}

/// The sum of tallies: the tally of the ballots of their parts, where no person has ballots in two parts.
pub fn add<O: Ord + Clone>(parts: &[Tally<O>]) -> Tally<O> {
    let mut t = Tally::new();
    for p in parts {
        for (c, n) in p {
            let m = t.entry(c.clone()).or_insert(0u64);
            *m = m.saturating_add(*n);
        }
    }
    t
}

/// The winner, from the tally alone, or none.
pub fn count<O: Ord + Clone>(t: &Tally<O>, options: &[O], rule: Rule, floor: usize) -> Option<O> {
    let options = &declared(options)[..];
    let voters: u64 = t.values().fold(0u64, |a, n| a.saturating_add(*n));
    if voters < u64::try_from(floor).unwrap_or(u64::MAX) {
        return None;
    }
    if rule == Rule::Majority {
        let mut firsts: BTreeMap<&O, u64> = BTreeMap::new();
        for (c, n) in t {
            if let Some(f) = c.first() {
                let m = firsts.entry(f).or_insert(0u64);
                *m = m.saturating_add(*n);
            }
        }
        return options.iter().find(|o| majority(firsts.get(o).copied().unwrap_or(0), voters)).cloned();
    }
    let mut standing: Vec<&O> = options.iter().collect();
    while !standing.is_empty() {
        let mut firsts: BTreeMap<&O, u64> = standing.iter().map(|o| (*o, 0)).collect();
        let mut live = 0u64;
        for (rk, n) in t {
            if let Some(f) = rk.iter().find(|o| standing.contains(o)) {
                let m = firsts.entry(f).or_insert(0u64);
                *m = m.saturating_add(*n);
                live = live.saturating_add(*n);
            }
        }
        if live == 0 {
            return None;
        }
        if let Some(w) = standing.iter().find(|o| majority(firsts[**o], live)) {
            return Some((**w).clone());
        }
        if standing.len() == 1 {
            return Some(standing[0].clone());
        }
        let none: Vec<&O> = standing.iter().copied().filter(|o| firsts[*o] == 0).collect();
        if !none.is_empty() && none.len() < standing.len() {
            standing.retain(|o| !none.contains(o));
            continue;
        }
        let low = standing.iter().map(|o| firsts[*o]).min().unwrap_or(0);
        let Some(out) = standing.iter().rposition(|o| firsts[*o] == low) else { return None };
        standing.remove(out);
    }
    None
}

/// More than half of `of`, without doubling (`n > of - n`).
fn majority(n: u64, of: u64) -> bool {
    n <= of && n > of - n
}
