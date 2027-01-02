//! Three layers (KERNEL.md section 3; CC 2.7.3): **kept**, **concluded**, and the derived answers built on
//! them. `causal_kernel.kept`, `concluded` and `arrive`.
//!
//! * kept: the least set closed under the door. A row is kept iff it is well formed alone and every row it
//!   names is kept. Nothing is refused because of another row.
//! * concluded: recursion on ancestry. The rule reads the row and its concluded ancestors only, so the
//!   answer is one, in every arrival order, and final once the row is kept (`Causal.concl_final`).

use crate::graph::Graph;
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec;
use alloc::vec::Vec;

/// The least set closed under the door, in the order offered, each id once.
/// `wf` reads the row alone (signature, shape and the row's own bounds are the caller's).
pub fn kept<R: Row>(offered: &[R], wf: impl Fn(&R) -> bool) -> Vec<&R> {
    let mut acc: BTreeSet<&R::Id> = BTreeSet::new();
    // a row waits on the distinct ids it names that are not yet kept
    let mut waiting_on: BTreeMap<&R::Id, Vec<usize>> = BTreeMap::new();
    let mut left: Vec<usize> = vec![0; offered.len()];
    let mut ready: Vec<usize> = Vec::new();
    for (i, r) in offered.iter().enumerate() {
        if !wf(r) {
            left[i] = usize::MAX;
            continue;
        }
        let names: BTreeSet<&R::Id> = crate::parents(r).collect();
        left[i] = names.len();
        for n in names {
            waiting_on.entry(n).or_default().push(i);
        }
        if left[i] == 0 {
            ready.push(i);
        }
    }
    while let Some(i) = ready.pop() {
        let id = offered[i].id();
        if !acc.insert(id) {
            continue;
        }
        if let Some(ws) = waiting_on.remove(id) {
            for w in ws {
                left[w] -= 1;
                if left[w] == 0 {
                    ready.push(w);
                }
            }
        }
    }
    let mut seen: BTreeSet<&R::Id> = BTreeSet::new();
    offered.iter().filter(|r| acc.contains(r.id()) && seen.insert(r.id())).collect()
}

/// A kept set with its closure and the conclusion of every row.
pub struct Concluded<'a, R: Row> {
    /// The kept rows and the closure over what they name.
    pub g: Graph<'a, R>,
    c: Vec<bool>,
    cs: Vec<usize>,
    // who signed the rows whose own past this set does not hold whole ([`Concluded::with_signed`])
    signed: BTreeMap<usize, Signed<R::Key>>,
    // whether the set holds no row that founds a list of keys or ends a key's record: read once ([`crate::seat`]'s `no_lists`)
    pub(crate) no_lists: core::cell::OnceCell<bool>,
}

/// Who signed a row, read over the row's own past.
#[derive(Clone)]
pub(crate) struct Signed<K> {
    /// The keys its signer signs it as.
    pub keys: BTreeSet<K>,
    /// Whose seats in the room a leaving ends: the leaver's own.
    pub leaves: BTreeSet<K>,
    /// Whether it signs as a machine that the room has seated.
    pub machine: bool,
    /// Whose a seat of the signer is, by the lists of keys.
    pub person: K,
}

impl<R: Row> Clone for Concluded<'_, R> {
    fn clone(&self) -> Self {
        Concluded {
            g: self.g.clone(),
            c: self.c.clone(),
            cs: self.cs.clone(),
            signed: self.signed.clone(),
            no_lists: self.no_lists.clone(),
        }
    }
}

impl<'a, R: Row> Concluded<'a, R> {
    /// A graph with the conclusions given (every row concluded when `c` is `None`). A row that
    /// [waits](Graph::waiting) on a cycle of names concludes nothing, whatever `c` says.
    pub fn with(g: Graph<'a, R>, c: Option<Vec<bool>>) -> Self {
        let mut c = c.unwrap_or_else(|| vec![true; g.len()]);
        for (i, ci) in c.iter_mut().enumerate() {
            *ci &= !g.waiting(i); // on a cycle of names, or naming one: no kept set holds it
        }
        let cs = (0..g.len()).filter(|&i| c[i]).collect();
        Concluded { g, c, cs, signed: BTreeMap::new(), no_lists: core::cell::OnceCell::new() }
    }
    /// These rows, with who signed some of them given, by index. A roster read at its heads takes in rows that stand beside them (a leaving, an acceptance),
    /// so the set holds such a row without all of its own past. Who signed a row is a fact of that past, so whoever holds it says it here, and every reading
    /// of the set takes it from here. The reference is `seat.whole_past`.
    pub(crate) fn with_signed(mut self, signed: BTreeMap<usize, Signed<R::Key>>) -> Self {
        self.signed = signed;
        self
    }
    /// Who signed row `i`, where the set does not hold its own past whole ([`Concluded::with_signed`]).
    pub(crate) fn signed(&self, i: usize) -> Option<&Signed<R::Key>> {
        self.signed.get(&i)
    }
    /// Room for `rows` more rows naming `names` ids in all.
    pub(crate) fn reserve(&mut self, rows: usize, names: usize) {
        self.g.reserve(rows, names);
        self.c.reserve(rows);
        self.cs.reserve(rows);
    }
    /// Record the conclusion of the row last added to `g` by [`Graph::push`] (none for a row that waits).
    pub(crate) fn conclude_pushed(&mut self, c: bool) {
        let i = self.c.len();
        debug_assert_eq!(i + 1, self.g.len(), "one conclusion per pushed row");
        let c = c && !self.g.waiting(i);
        self.no_lists.take();
        self.c.push(c);
        if c {
            self.cs.push(i);
        }
    }
    /// Whether row `i` concluded.
    #[inline]
    pub fn concluded(&self, i: usize) -> bool {
        self.c[i]
    }
    /// Whether the row with this id is held and concluded.
    pub fn concluded_id(&self, id: &R::Id) -> bool {
        self.g.idx(id).is_some_and(|i| self.c[i])
    }
    /// The concluded rows, in index order.
    pub fn cs(&self) -> &[usize] {
        &self.cs
    }
    /// The conclusion of every row, in index order.
    pub fn all(&self) -> &[bool] {
        &self.c
    }
}

/// What a conclusion rule is given: the row, its concluded ancestors (in index order) and the closure.
///
/// Its fields are private (0.3): a rule reads through the methods below, so a [`Past::recording`] past can
/// log every row a rule reads. [`Past::graph`] and [`Past::ancestors`] hand the rule the whole closure or the
/// whole concluded past; a recording past then logs that the rule read beyond its log ([`Recorded::escaped`]).
pub struct Past<'g, 'a, R: Row> {
    g: &'g Graph<'a, R>,
    i: usize,
    p: &'g [usize],
    log: Option<&'g core::cell::RefCell<Recorded>>,
}

/// The rows a conclusion rule read through a recording [`Past`], by index. `escaped` is set when the rule
/// asked for the whole closure or the whole concluded past ([`Past::graph`], [`Past::ancestors`]); the log
/// is then not the whole read set, and the sound read set is [`Past::reads`].
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Recorded {
    /// The row indices read, in the order read (repeats allowed).
    pub read: Vec<usize>,
    /// The rule read beyond what the log records.
    pub escaped: bool,
}

impl<'g, 'a, R: Row> Past<'g, 'a, R> {
    /// The past of row `i` in `g`, with `p` its concluded ancestors in ascending index order.
    pub fn new(g: &'g Graph<'a, R>, i: usize, p: &'g [usize]) -> Self {
        Past { g, i, p, log: None }
    }
    /// The same past, logging every row read through its methods into `log`.
    pub fn recording(g: &'g Graph<'a, R>, i: usize, p: &'g [usize], log: &'g core::cell::RefCell<Recorded>) -> Self {
        Past { g, i, p, log: Some(log) }
    }
    #[inline]
    fn note(&self, q: usize) {
        if let Some(l) = self.log {
            l.borrow_mut().read.push(q);
        }
    }
    #[inline]
    fn escape(&self) {
        if let Some(l) = self.log {
            l.borrow_mut().escaped = true;
        }
    }
    /// The index of the row being concluded.
    pub fn index(&self) -> usize {
        self.i
    }
    /// The closure over the kept set. A recording past marks the read as escaped: through the graph a rule
    /// can read any row.
    pub fn graph(&self) -> &'g Graph<'a, R> {
        self.escape();
        self.g
    }
    /// The extra ancestry this past's graph was given ([`Graph::order`]). Reads no row and marks no escape.
    pub fn order(&self) -> &'g [(R::Id, R::Id)] {
        self.g.order()
    }
    /// A graph over some rows with the extra ancestry this past's graph was given ([`Graph::sub`]). Reads no row and marks no escape: the
    /// order is the graph's, shared by every reading of it.
    pub fn sub(&self, rows: impl IntoIterator<Item = &'a R>) -> Graph<'a, R> {
        self.g.sub(rows)
    }
    /// Its concluded ancestors, by index, ascending. A recording past marks the read as escaped.
    pub fn ancestors(&self) -> &'g [usize] {
        self.escape();
        self.p
    }
    /// The sound read set, whatever the rule does: the row and its concluded ancestors, by index, ascending.
    /// A conclusion reads nothing else (`Causal.concl_final`, `conclOf_local`).
    pub fn reads(&self) -> Vec<usize> {
        let mut v: Vec<usize> = self.p.to_vec();
        if let Err(k) = v.binary_search(&self.i) {
            v.insert(k, self.i);
        }
        v
    }
    /// The row being concluded.
    pub fn row(&self) -> &'a R {
        self.note(self.i);
        self.g.row(self.i)
    }
    /// Its concluded ancestors, as rows.
    pub fn rows(&self) -> impl Iterator<Item = &'a R> + '_ {
        self.p.iter().map(move |&q| {
            self.note(q);
            self.g.row(q)
        })
    }
    /// The concluded ancestor with this id.
    pub fn get(&self, id: &R::Id) -> Option<&'a R> {
        let q = self.g.idx(id)?;
        // `p` is in index order (ascending), as `conclude` builds it
        if self.p.binary_search(&q).is_ok() {
            self.note(q);
            Some(self.g.row(q))
        } else {
            None
        }
    }
    /// Whether row `a` is in the past of row `b` (both by id; an id not held is in no past).
    pub fn past(&self, a: &R::Id, b: &R::Id) -> bool {
        match (self.g.idx(a), self.g.idx(b)) {
            (Some(a), Some(b)) => {
                self.note(a);
                self.note(b);
                self.g.in_past(a, b)
            }
            _ => false,
        }
    }
}

/// Conclude every kept row. `rule` reads the row and its concluded ancestors; `root`, when given, is the
/// test for a row with a root at or above it: a row with none concludes nothing.
pub fn conclude<'a, R: Row>(
    kept_rows: impl IntoIterator<Item = &'a R>,
    mut rule: impl FnMut(&Past<'_, 'a, R>) -> bool,
    root: Option<&dyn Fn(&R) -> bool>,
) -> Concluded<'a, R> {
    let g = Graph::new(kept_rows);
    let n = g.len();
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by_key(|&i| g.level(i)); // a row reads only rows of lower level
    let mut c = vec![false; n];
    for &i in &order {
        if g.waiting(i) {
            continue; // on a cycle of names, or naming one: no kept set holds it
        }
        let live = match root {
            None => true,
            Some(f) => f(g.row(i)) || g.ancestors(i).iter().any(|a| f(g.row(a))),
        };
        if !live {
            continue;
        }
        let p: Vec<usize> = g.ancestors(i).iter().filter(|&q| c[q]).collect();
        c[i] = rule(&Past::new(&g, i, &p));
    }
    Concluded::with(g, Some(c))
}

/// The same two layers as a node runs them: rows arrive one at a time in `order`; a row whose named rows are
/// not all held waits; a row is concluded once, when it is kept. Returns the held rows in the order the door
/// admitted them, concluded. That this equals [`conclude`] over [`kept`] in every order is what
/// `door_any_order` and `concl_final` state.
pub fn arrive<'a, R: Row>(
    order: &'a [R],
    rule: impl FnMut(&Past<'_, 'a, R>) -> bool,
    root: Option<&dyn Fn(&R) -> bool>,
    wf: impl Fn(&R) -> bool,
) -> Concluded<'a, R> {
    let mut held: Vec<&'a R> = Vec::new();
    let mut ids: BTreeSet<&R::Id> = BTreeSet::new();
    let mut waiting: Vec<&'a R> = Vec::new();
    for r in order {
        if ids.contains(r.id()) || waiting.iter().any(|w| w.id() == r.id()) {
            continue;
        }
        waiting.push(r);
        let mut moved = true;
        while moved {
            moved = false;
            let mut k = 0;
            while k < waiting.len() {
                let w = waiting[k];
                if wf(w) && crate::parents(w).all(|n| ids.contains(n)) {
                    waiting.remove(k);
                    ids.insert(w.id());
                    held.push(w);
                    moved = true;
                } else {
                    k += 1;
                }
            }
        }
    }
    // every ancestor of a held row was held before it, so the conclusion at admission is the conclusion
    // over the held set: the same recursion on ancestry
    conclude(held, rule, root)
}
