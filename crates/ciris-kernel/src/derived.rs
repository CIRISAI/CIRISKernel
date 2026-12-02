//! Derived answers over concluded rows (KERNEL.md sections 5 and 6; CC 2.7.5, 2.7.7):
//! the order on kinds (`wins`), the slot (`slot`), removal by causal past (`counts`), the trust walk over
//! live edges (`reach`, `means`) and the count of distinct voices (`tally`). `causal_kernel.py`.
//!
//! The fields each answer reads are parameters, as in `kernel_lib`: the caller says which row carries a
//! target, a pick, a removal or an edge. No instant, no rank and no id is compared.

use crate::layers::Concluded;
use crate::ops;
use crate::withdraws::{self, Parties, WithdrawRow};
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// Rule 1, different kinds on one target: of `rows`, those with no row on the same target of a higher kind.
/// Rows of the top kind all win; the order on kinds decides between kinds and nothing else (`wins_unique`).
pub fn wins<R: Row, T: Ord, L: Ord>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    target: impl Fn(&R) -> Option<T>,
    label: impl Fn(&R) -> L,
) -> Vec<usize> {
    let mut top: BTreeMap<T, L> = BTreeMap::new();
    for &i in rows {
        let r = c.g.row(i);
        if let Some(t) = target(r) {
            let l = label(r);
            match top.get(&t) {
                Some(b) if *b >= l => {}
                _ => {
                    top.insert(t, l);
                }
            }
        }
    }
    rows.iter()
        .copied()
        .filter(|&i| {
            let r = c.g.row(i);
            target(r).is_some_and(|t| top.get(&t).is_some_and(|l| *l == label(r)))
        })
        .collect()
}

/// Rules 2 and 3: who holds a slot. `cands` are the concluded claims and deciding rows on it. A deciding row
/// carries a pick (a claim in its past) and speaks for that claim. Only the frontier speaks. Returns the one
/// value the frontier speaks (none when it speaks two) and the number of distinct values spoken.
/// So two concurrent claims are both or neither, and a row naming both decides (`Slot.descendant_decides`).
pub fn slot<R: Row, V: Ord + Clone>(
    c: &Concluded<'_, R>,
    cands: &[usize],
    picks: impl Fn(&R) -> Option<R::Id>,
    value: impl Fn(&R) -> V,
) -> (Option<V>, usize) {
    let spoken: Vec<V> = slot_spoken(c, cands, picks, value).into_iter().map(|(_, v)| v).collect();
    (ops::one(spoken.iter().cloned()), ops::count(spoken))
}

/// What the frontier of a slot speaks, row by row ([`slot`] reads it, and so does rule 5 of `crate::config`, which
/// needs to know whose voice each value is): each row of the frontier with the value it speaks, its own or that of
/// the claim it picks, in the order of `cands`.
pub fn slot_spoken<R: Row, V: Ord + Clone>(
    c: &Concluded<'_, R>,
    cands: &[usize],
    picks: impl Fn(&R) -> Option<R::Id>,
    value: impl Fn(&R) -> V,
) -> Vec<(usize, V)> {
    let ok: Vec<usize> = cands
        .iter()
        .copied()
        .filter(|&i| match picks(c.g.row(i)) {
            None => true,
            Some(p) => c.g.id_in_past(&p, i) && c.concluded_id(&p),
        })
        .collect();
    c.g.frontier(&ok)
        .into_iter()
        .map(|i| {
            let r = c.g.row(i);
            match picks(r).and_then(|p| c.g.idx(&p)) {
                Some(p) => (i, value(c.g.row(p))),
                None => (i, value(r)),
            }
        })
        .collect()
}

/// Removal by causal past (`Causal.counts`): row `i` counts iff it concluded and it is in the past of every
/// concluded row that removes `key(i)`. A row of a removed key counts when the removal has it among its
/// ancestors (`only_removals_stop_counting`, `sign_after_removal_never_counts`).
pub fn counts<R: Row, K: Ord>(
    c: &Concluded<'_, R>,
    i: usize,
    key: impl Fn(&R) -> Option<K>,
    removes: impl Fn(&R) -> Option<K>,
) -> bool {
    if !c.concluded(i) {
        return false;
    }
    let Some(k) = key(c.g.row(i)) else { return true };
    c.cs().iter().all(|&x| removes(c.g.row(x)).is_none_or(|rk| rk != k) || c.g.in_past(i, x))
}

/// The live edges: concluded rows that carry an edge (signer to key), with no concluded withdrawal that
/// names the edge and is signed by the edge's own signer (`only_withdrawals_remove`).
pub fn live_edges<R: Row>(
    c: &Concluded<'_, R>,
    edge_to: impl Fn(&R) -> Option<R::Key>,
    is_withdraw: impl Fn(&R) -> bool,
) -> Vec<(R::Key, R::Key)> {
    let wd: Vec<usize> = c.cs().iter().copied().filter(|&w| is_withdraw(c.g.row(w))).collect();
    let mut out = Vec::new();
    for &e in c.cs() {
        let r = c.g.row(e);
        let Some(to) = edge_to(r) else { continue };
        let ended = wd.iter().any(|&w| {
            let wr = c.g.row(w);
            wr.names().contains(r.id()) && wr.signer() == r.signer()
        });
        if !ended {
            out.push((r.signer().clone(), to));
        }
    }
    out
}

/// The keys a walk of at most `depth` live edges from the reader's own key arrives at. There is no trust
/// set among the inputs: it is a fold over the rows the reader's key signed (`no_own_edge_no_reach`).
///
/// The bounded repeat of `ops::fix` (each step adds every key an edge from the set reaches), walked one layer
/// at a time: a key enters at the first step that reaches it, and only the keys new at a step are read at the
/// next, so each edge is read once.
pub fn reach<K: Ord + Clone>(own: &K, depth: usize, edges: &[(K, K)]) -> BTreeSet<K> {
    let mut by_src: Vec<usize> = (0..edges.len()).collect();
    by_src.sort_by(|&x, &y| edges[x].0.cmp(&edges[y].0));
    let mut seen: BTreeSet<&K> = core::iter::once(own).collect();
    let mut layer: Vec<&K> = alloc::vec![own];
    for _ in 0..depth {
        let mut next: Vec<&K> = Vec::new();
        for s in layer {
            let lo = by_src.partition_point(|&x| edges[x].0 < *s);
            for &x in by_src[lo..].iter().take_while(|&&x| edges[x].0 == *s) {
                if seen.insert(&edges[x].1) {
                    next.push(&edges[x].1);
                }
            }
        }
        if next.is_empty() {
            break;
        }
        layer = next;
    }
    seen.into_iter().cloned().collect()
}

/// Whether row `i` means something to the reader: it concluded and its signer is in the reader's reach.
pub fn means<R: Row>(c: &Concluded<'_, R>, i: usize, reach: &BTreeSet<R::Key>) -> bool {
    c.concluded(i) && reach.contains(c.g.row(i).signer())
}

/// Distinct counting voices on a proposal: concluded votes that name it, signed by a key of the roster it is
/// counted over, that count. A voice that says two things says nothing.
pub fn tally<R: Row, C: Ord>(
    c: &Concluded<'_, R>,
    proposal: usize,
    is_vote: impl Fn(&R) -> bool,
    member: impl Fn(&R::Key) -> bool,
    choice: impl Fn(&R) -> C,
    want: &C,
    counting: impl Fn(usize) -> bool,
) -> usize {
    let pid = c.g.row(proposal).id();
    let votes: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&v| {
            let r = c.g.row(v);
            is_vote(r) && r.names().contains(pid) && member(r.signer()) && counting(v)
        })
        .collect();
    let by = ops::group_by(votes.iter().map(|&v| c.g.row(v)), |r| r.signer().clone());
    by.values().filter(|rs| ops::one(rs.iter().map(|r| choice(r))).as_ref() == Some(want)).count()
}

/// The fold default of CC 3.5.1 (KERNEL.md section 4: one voice may order its own rows), **causal first** (the
/// Constitution on CC 3.5.1, with CC 3.3.7: a row with an earlier row in its past is later, whatever either
/// states). Among the rows of `rows` that name a target, grouped by signer and target, of the rows of the highest
/// kind (`recants` over `withdraws` over `supersedes`, as `rank` gives it): a row beats every row in its own causal
/// past, and **every row something in its own past beat** (r97 CF1: a fork cannot revive a branch a row in its
/// past beat); among rows concurrent with each other, the later signed instant beats, then the lower row id. The
/// winner is a row no row beats through its past, of those the latest instant, then the lowest id; a group where
/// every row is so beaten has none. Each signer's chain is read on its own: rows of different signers are never
/// ranked against each other. Returns the winner for each (signer, target). The reference is
/// `consent.fold_default` in `models/causal_kernel/consent.py`.
pub fn fold_default<R: Row, N: Ord + Clone, T: Ord>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    target: impl Fn(&R) -> Option<N>,
    rank: impl Fn(&R) -> u8,
    at: impl Fn(&R) -> T,
) -> BTreeMap<(R::Key, N), usize> {
    let mut groups: BTreeMap<(R::Key, N), Vec<usize>> = BTreeMap::new();
    for &i in rows {
        let r = c.g.row(i);
        let Some(t) = target(r) else { continue };
        let key = (r.signer().clone(), t);
        groups.entry(key).or_default().push(i);
    }
    let ikey = |i: usize| {
        let r = c.g.row(i);
        (at(r), core::cmp::Reverse(r.id()))
    };
    let mut out: BTreeMap<(R::Key, N), usize> = BTreeMap::new();
    for (key, g) in groups {
        let top = g.iter().map(|&i| rank(c.g.row(i))).max();
        let mut g: Vec<usize> = g.into_iter().filter(|&i| Some(rank(c.g.row(i))) == top).collect();
        // a row's past first: what a row inherits is settled before the row is read
        g.sort_by_key(|&i| c.g.depth(i));
        let mut beat: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();
        let mut strong: BTreeSet<usize> = BTreeSet::new();
        for &y in &g {
            let mut st: BTreeSet<usize> = g.iter().copied().filter(|&x| c.g.in_past(x, y)).collect();
            let inherited: Vec<usize> = st.iter().flat_map(|z| beat.get(z).into_iter().flatten().copied()).collect();
            st.extend(inherited);
            strong.extend(st.iter().copied());
            st.extend(g.iter().copied().filter(|&x| x != y && c.g.concurrent(x, y) && ikey(y) > ikey(x)));
            beat.insert(y, st);
        }
        if let Some(w) = g.iter().copied().filter(|x| !strong.contains(x)).max_by(|&a, &b| ikey(a).cmp(&ikey(b))) {
            out.insert(key, w);
        }
    }
    out
}

/// What one signer says for one key ([`claims`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Claim {
    /// The signer's claim: its one row of the group that no other row of the group has in its past.
    Stands(usize),
    /// That one row ends the claim (a `recants` or a `withdraws`): the signer claims nothing for the key.
    Ended(usize),
    /// Two rows or more of the group, none in another's past (ascending by row id): the signer says two
    /// things, and has no claim for the key until one row of its own has them all in its past.
    Split(Vec<usize>),
}

/// A signer's claim for a key, by what its rows name and by no instant (CC 3.1.11, the `holon` family).
/// Among `rows`, grouped by signer and `key` (a row with no key is not read), the heads of a group are its
/// rows that no other row of the group has in its causal past. One head is the answer: [`Claim::Stands`], or
/// [`Claim::Ended`] where `ends` says the row ends a claim. Several heads are [`Claim::Split`]. So a later
/// claim replaces an earlier one only by naming it (a `supersedes`), directly or through rows between.
///
/// Each signer's group is read on its own: a row of another signer is in no group but its own, and neither
/// voids nor replaces a claim, whatever it names. It may still lie on the path by which one row of a signer
/// has another in its past. The answer is a function of the set of rows, in any order. A withdrawal by a key
/// that is not the claim's own is read by [`claims_withdrawn`].
pub fn claims<R: Row, N: Ord + Clone>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    key: impl Fn(&R) -> Option<N>,
    ends: impl Fn(&R) -> bool,
) -> BTreeMap<(R::Key, N), Claim> {
    read_claims(c, own_groups(c, rows, key), ends)
}

// each signer's rows for each key: the groups [`claims`] reads
fn own_groups<R: Row, N: Ord + Clone>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    key: impl Fn(&R) -> Option<N>,
) -> BTreeMap<(R::Key, N), Vec<usize>> {
    let mut groups: BTreeMap<(R::Key, N), Vec<usize>> = BTreeMap::new();
    for &i in rows {
        let r = c.g.row(i);
        if let Some(k) = key(r) {
            groups.entry((r.signer().clone(), k)).or_default().push(i);
        }
    }
    groups
}

// the heads of each group: the ONE reading of a claim, [`claims`] and [`claims_withdrawn`] alike
fn read_claims<R: Row, N: Ord + Clone>(
    c: &Concluded<'_, R>,
    groups: BTreeMap<(R::Key, N), Vec<usize>>,
    ends: impl Fn(&R) -> bool,
) -> BTreeMap<(R::Key, N), Claim> {
    let mut out = BTreeMap::new();
    for (k, g) in groups {
        let mut heads: Vec<usize> =
            g.iter().copied().filter(|&i| !g.iter().any(|&j| j != i && c.g.in_past(i, j))).collect();
        heads.sort_by(|&a, &b| c.g.row(a).id().cmp(c.g.row(b).id()));
        heads.dedup();
        let claim = match heads.as_slice() {
            [h] if ends(c.g.row(*h)) => Claim::Ended(*h),
            [h] => Claim::Stands(*h),
            _ => Claim::Split(heads),
        };
        out.insert(k, claim);
    }
    out
}

// a claim row and a withdrawal as [`withdraws::admits`] reads them: the claim's `subjects` are the keys it is about
struct AsClaim<'a, R: Row>(&'a R, &'a [R::Key]);

impl<R: Row> WithdrawRow for AsClaim<'_, R> {
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.0.id()
    }
    fn signer(&self) -> &R::Key {
        self.0.signer()
    }
    fn subjects(&self) -> &[R::Key] {
        self.1
    }
}

/// [`claims`] where a withdrawal by a key that is not the claim's signer may also end it, as CC 2.4.1.1 admits it
/// ([`withdraws::admits`], the one reading): the family model's `withdraws_by` for a config claim is `{attester,
/// subject}`, so the node a `config:{scope}` row is about (its subject) withdraws its owner's row. `subjects(row)` is
/// the keys a claim row names as its subject (the caller's: `sub`, `subject_key_ids`); `who` is the caller's
/// readings of the parties, as for any withdrawal ([`Parties`]: persons, affiliations, delegations; an inert `who`
/// admits nobody). A row `w` of another signer that `is_withdrawal` says is one (a `recants` is the signer's own,
/// never another's), naming claim row `t` in its `names`, joins the claim's group (as the signer's own withdrawal
/// does) where `admits(w, t)` is `Ok`, read over the held rows' past; a refusal, a wait or a row not held leaves the
/// claim standing (a withdrawal not yet admitted ends nothing; fail closed). The signer's later claim naming the
/// withdrawal stands, as after its own. It changes neither the conclusion rule nor which signer's claim wins
/// (node against owner is the caller's, pending the Constitution): it ends a claim and nothing else. A withdrawal so admitted is no claim of its own signer's: it leaves that signer's own group for the key (a node's value row concurrent with its withdrawal of its owner's row keeps its claim), unless it also names a row of its own group.
pub fn claims_withdrawn<R: Row, N: Ord + Clone>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    key: impl Fn(&R) -> Option<N>,
    ends: impl Fn(&R) -> bool,
    is_withdrawal: impl Fn(&R) -> bool,
    subjects: impl Fn(&R) -> Vec<R::Key>,
    who: &Parties<'_, R::Key, R::Id>,
) -> BTreeMap<(R::Key, N), Claim> {
    let past = |a: &R::Id, b: &R::Id| match (c.g.idx(a), c.g.idx(b)) {
        (Some(x), Some(y)) => Ok(c.g.in_past(x, y)),
        (None, _) => Err(a.clone()),
        (_, None) => Err(b.clone()),
    };
    let mut groups = own_groups(c, rows, &key);
    // admitted withdrawals of another signer's claim: they end that claim and are no claim of their own signer's
    let mut foreign: Vec<usize> = Vec::new();
    for &wi in rows {
        let w = c.g.row(wi);
        if !is_withdrawal(w) {
            continue;
        }
        for &ti in rows {
            let t = c.g.row(ti);
            let Some(k) = key(t) else { continue };
            if t.signer() == w.signer() || !w.names().contains(t.id()) {
                continue;
            }
            let subs = subjects(t);
            if withdraws::admits(&AsClaim(w, &[]), &AsClaim(t, &subs), &past, who).is_ok() {
                let g = groups.entry((t.signer().clone(), k)).or_default();
                if !g.contains(&wi) {
                    g.push(wi);
                }
                if !foreign.contains(&wi) {
                    foreign.push(wi);
                }
            }
        }
    }
    for wi in foreign {
        let w = c.g.row(wi);
        // a withdrawal that also names a row of its own signer's group keeps today's reading there
        let names_own = rows.iter().any(|&x| {
            let r = c.g.row(x);
            r.signer() == w.signer() && x != wi && key(r).is_some() && w.names().contains(r.id())
        });
        if let (Some(k), false) = (key(w), names_own) {
            let own = (w.signer().clone(), k);
            if let Some(g) = groups.get_mut(&own) {
                g.retain(|&x| x != wi);
                if g.is_empty() {
                    groups.remove(&own);
                }
            }
        }
    }
    read_claims(c, groups, ends)
}
