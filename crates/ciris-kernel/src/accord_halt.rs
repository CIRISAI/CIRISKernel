//! The life of a halt (CC 4.2.1, 4.2.1.1, 4.2.1.3; rules page `models/causal_kernel/ACCORD_HALT.md`, H1 to H13, model `accord_halt.py`).
//!
//! An `accord:invoke:constitutional` row pauses the effectful acts of AI agents, and nothing else reads it. One holder fires it alone. It lapses
//! when its fuse has run unless a strict majority of the holders confirms it in time, and a strict majority resumes it at any time.
//!
//! **What a host asks.** [`Halts::paused`] before every effectful act of an agent and before an admitted unit's effect. Nothing else asks it.
//!
//! **What a host records.** The kernel reads no clock and no order of arrival, so the node writes down three things, all from the kernel's own
//! answers, after each accord row or bundle it admits ([`Halts::record`]): that a halt latched here with the fuse in force then, the elapsed time
//! since (on a count no wall clock moves; time the node cannot account for counts as none), and that a confirmation or a resumption was counted, with
//! the elapsed time of its halt then. A fact a host leaves out reads so that the agents stay paused.

use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

use crate::root::{Reader, Root, RootBundle, RootGrant};

/// What a lifecycle row does to the halt it names. The words are compared exactly; the host presents no row of another kind.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Lifecycle {
    /// `accord:lifecycle:confirmed`: the halt no longer lapses.
    Confirmed,
    /// `accord:lifecycle:active`: the halt ends.
    Active,
}

/// A halt that latched at this node.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Latch {
    /// The seconds counted since it latched. A host that does not know says 0: the halt stands longer, never shorter.
    pub elapsed: u64,
    /// The fuse in force when it latched, in seconds ([`Root::halt_fuse_secs`]). No later bundle changes it.
    pub fuse: u64,
}

/// A halt row held, its one statement verified by the host.
#[derive(Clone, Debug)]
pub struct HeldHalt<I, K> {
    /// The row's id.
    pub id: I,
    /// The key that signed it.
    pub signer: K,
    /// Whether the node held a live acceptance edge to the root when it admitted the row. `None`: it did (a fact not given never frees a node).
    pub edge: Option<bool>,
    /// The latch, where the halt latched here.
    pub latch: Option<Latch>,
}

impl<I, K> HeldHalt<I, K> {
    /// A halt just admitted: reached, and not latched yet.
    pub fn new(id: I, signer: K) -> Self {
        Self { id, signer, edge: None, latch: None }
    }
}

/// A lifecycle row held, each of its statements verified by the host.
#[derive(Clone, Debug)]
pub struct LifecycleRow<I, K> {
    /// The row's id.
    pub id: I,
    /// Whether it confirms or resumes.
    pub kind: Lifecycle,
    /// The halt its `refs.target` names. It counts for no other.
    pub halt: I,
    /// The bundles its `refs.head` names, over which it is counted.
    pub heads: Vec<I>,
    /// The keys whose statements are held.
    pub voices: Vec<K>,
    /// Where the kernel once called it counted ([`Count::Counted`]): the elapsed seconds of its halt then (0 where the halt had not come). It stays
    /// counted whatever bundle follows.
    pub counted: Option<u64>,
}

/// What a halt is at this node.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum HaltState {
    /// The node held no edge to the root when the row was admitted: it is not bound.
    Unreached,
    /// Its signer is no holder of a bundle in force here, or no bundle is: the row is kept, and latches when one seats the signer. Never refused.
    Waits,
    /// It latches now: the agents are paused, and the host records the [`Latch`].
    ToLatch,
    /// It stands: the seconds left, or `None` where it is confirmed.
    Stands(Option<u64>),
    /// Its fuse has run and nobody confirmed it in time. It never latches again.
    Lapsed,
    /// A majority resumed it, before or after it came.
    Resumed,
}

/// Why an admitted unit's effect is refused while a halt is latched ([`HaltState::admission_why`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AdmissionWhy {
    /// `admission_halted`: the halt is latched, so the effect of an admitted unit is refused (CC 2.7.11).
    Halted,
}

impl AdmissionWhy {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            AdmissionWhy::Halted => "admission_halted",
        }
    }
}

impl HaltState {
    /// The agents are paused by it. One reading: [`HaltState::admission_why`].
    pub fn pauses(self) -> bool {
        self.admission_why().is_some()
    }

    /// The reason an admitted unit's effect is refused by this halt: `admission_halted` where it latches now or stands, else none.
    pub fn admission_why(self) -> Option<AdmissionWhy> {
        matches!(self, HaltState::ToLatch | HaltState::Stands(_)).then_some(AdmissionWhy::Halted)
    }
}

/// What a lifecycle row's count is now.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Count {
    /// A strict majority at every bundle in force, now or when the host recorded it.
    Counted,
    /// More statements are wanted.
    Short,
    /// A bundle it names is not held.
    Waits,
    /// It names bundles that are not the ones in force here: the holders sign again over those.
    Replaced,
}

/// What a host writes down after it admits an accord row or a bundle ([`Halts::record`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Record<I> {
    /// The halts that latch now, each with its latch.
    pub latches: Vec<(I, Latch)>,
    /// The lifecycle rows counted now for the first time, each with the elapsed seconds of its halt.
    pub counted: Vec<(I, u64)>,
}

/// A count of voices over the bundles a row names, at the reader's bundles in force (`in_force`): the one reading of "a strict majority of the holders of the
/// bundle in force" (CC 2.6.1.11, 4.2.1.3) that a halt's confirmation and resumption and a durable `mesh_config` row share. A bundle named and not held waits;
/// bundles named that are not the ones in force are replaced; else a strict majority at every bundle in force.
pub(crate) fn count_over<B, G>(
    root: &Root<'_, B, G>,
    rd: &Reader<B::Id, B::Key>,
    in_force: &[B::Id],
    named: &[B::Id],
    voices: &[B::Key],
) -> Count
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    if named.iter().any(|b| !root.holds(b)) {
        return Count::Waits;
    }
    let same =
        !named.is_empty() && named.iter().all(|b| in_force.contains(b)) && in_force.iter().all(|b| named.contains(b));
    if !same {
        return Count::Replaced;
    }
    if root.majority_at_each(voices, in_force, rd) {
        Count::Counted
    } else {
        Count::Short
    }
}

/// The halts and lifecycle rows a node holds, read at one reader of one root.
pub struct Halts<'r, 'a, B: RootBundle, G: RootGrant> {
    root: &'r Root<'a, B, G>,
    rd: &'r Reader<B::Id, B::Key>,
    heads: Vec<B::Id>,
    halts: BTreeMap<&'r B::Id, &'r HeldHalt<B::Id, B::Key>>,
    life: &'r [LifecycleRow<B::Id, B::Key>],
}

impl<'r, 'a, B, G> Halts<'r, 'a, B, G>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    /// The rows held, for the reader `rd` of `root`.
    pub fn new(
        root: &'r Root<'a, B, G>,
        rd: &'r Reader<B::Id, B::Key>,
        halts: &'r [HeldHalt<B::Id, B::Key>],
        life: &'r [LifecycleRow<B::Id, B::Key>],
    ) -> Self {
        let heads = root.heads(rd).unwrap_or_default();
        Self { root, rd, heads, halts: halts.iter().map(|h| (&h.id, h)).collect(), life }
    }

    /// What the lifecycle row's count is (H6, H7).
    pub fn count(&self, l: &LifecycleRow<B::Id, B::Key>) -> Count {
        if l.counted.is_some() {
            return Count::Counted;
        }
        count_over(self.root, self.rd, &self.heads, &l.heads, &l.voices)
    }

    /// The elapsed seconds of the halt when each row of `kind` that names it was counted.
    fn counted_for(&self, h: &HeldHalt<B::Id, B::Key>, kind: Lifecycle) -> impl Iterator<Item = u64> + '_ {
        let (id, now) = (h.id.clone(), h.latch.map_or(0, |l| l.elapsed));
        self.life
            .iter()
            .filter(move |l| l.kind == kind && l.halt == id && self.count(l) == Count::Counted)
            .map(move |l| l.counted.unwrap_or(now))
    }

    fn state_of(&self, h: &HeldHalt<B::Id, B::Key>) -> HaltState {
        if self.counted_for(h, Lifecycle::Active).next().is_some() {
            return HaltState::Resumed;
        }
        let Some(latch) = h.latch else {
            if h.edge == Some(false) {
                return HaltState::Unreached;
            }
            return if self.root.fires(&h.signer, &self.heads, self.rd) {
                HaltState::ToLatch
            } else {
                HaltState::Waits
            };
        };
        if self.counted_for(h, Lifecycle::Confirmed).any(|t| t < latch.fuse) {
            return HaltState::Stands(None);
        }
        if latch.elapsed >= latch.fuse {
            return HaltState::Lapsed;
        }
        HaltState::Stands(Some(latch.fuse - latch.elapsed))
    }

    /// What the halt `id` is at this node; `None` where it is not held.
    pub fn state(&self, id: &B::Id) -> Option<HaltState> {
        self.halts.get(id).map(|h| self.state_of(h))
    }

    /// The act gate's question: the halts that pause the agents, each by itself (H9). The agents may act only where there is none.
    pub fn paused(&self) -> Vec<(B::Id, HaltState)> {
        self.halts.values().map(|h| (h.id.clone(), self.state_of(h))).filter(|(_, s)| s.pauses()).collect()
    }

    /// What the host writes down now. Ask it after every accord row and every bundle admitted, and store what it says before anything else is admitted.
    pub fn record(&self) -> Record<B::Id> {
        let fuse = self.root.halt_fuse_secs(self.rd);
        let latches = self
            .halts
            .values()
            .filter(|h| self.state_of(h) == HaltState::ToLatch)
            .map(|h| (h.id.clone(), Latch { elapsed: 0, fuse }))
            .collect();
        let at = |i: &B::Id| self.halts.get(i).and_then(|h| h.latch).map_or(0, |l| l.elapsed);
        let counted = self
            .life
            .iter()
            .filter(|l| l.counted.is_none() && self.count(l) == Count::Counted)
            .map(|l| (l.id.clone(), at(&l.halt)))
            .collect();
        Record { latches, counted }
    }
}

// ---- the notify and the drill (H12, H13; CC 4.2.1.1) ----------------------------------------------------------------------------------------------

/// The kind of an invocation row held.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum InvocationKind {
    /// `accord:invoke:notify`.
    Notify,
    /// `accord:invoke:drill`.
    Drill,
    /// `accord:invoke:constitutional`: a halt. It is never a second row, whatever id or nonce it shares.
    Constitutional,
}

/// A notify, drill or halt row held, with the facts the node recorded about it (the kernel reads no clock and no order of arrival).
#[derive(Clone, Debug)]
pub struct Invocation<I, K, N> {
    /// The row's id.
    pub id: I,
    /// Its kind.
    pub kind: InvocationKind,
    /// The key that signed it (its one statement, verified by the host).
    pub signer: K,
    /// Its `invocation_id`.
    pub invocation_id: N,
    /// Its `nonce`.
    pub nonce: N,
    /// Its `valid_until`.
    pub valid_until: u64,
    /// Its `asserted_at`, in the unit of `valid_until`. The row's own field: no order of admission and no instant of admission is read (CC 4.2.1.1 at
    /// rc26; the rule before the re-pin read the place and the instant of admission, which a node recorded).
    pub asserted_at: u64,
}

/// H12 (CC 4.2.1.1 at rc26): the notify and drill rows that are a second row: kept, and they change nothing (`accord_invocation_replayed`). The row
/// already held is one the SAME key signed, of the same kind, itself not a second row, with the same `invocation_id` or the same `nonce`: another
/// holder's row is a row of its own. Of the two the second is the one with the later `asserted_at`, and at a tie the one with the greater row id; it is
/// a second row only where its `asserted_at` is before the other's `valid_until`. The answer is the same in every order the rows are held in. The
/// reference is `accord_halt.replayed`.
pub fn replayed<I: Ord + Clone, K: PartialEq, N: PartialEq>(rows: &[Invocation<I, K, N>]) -> BTreeSet<I> {
    let mut order: Vec<&Invocation<I, K, N>> = rows.iter().collect();
    order.sort_by(|a, b| (a.asserted_at, &a.id).cmp(&(b.asserted_at, &b.id)));
    let (mut out, mut kept): (BTreeSet<I>, Vec<&Invocation<I, K, N>>) = (BTreeSet::new(), Vec::new());
    for r in order {
        if r.kind != InvocationKind::Constitutional
            && kept.iter().any(|e| {
                e.kind == r.kind
                    && e.signer == r.signer
                    && (e.invocation_id == r.invocation_id || e.nonce == r.nonce)
                    && r.asserted_at < e.valid_until
            })
        {
            out.insert(r.id.clone());
            continue;
        }
        kept.push(r);
    }
    out
}

impl<'r, 'a, B, G> Halts<'r, 'a, B, G>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    /// H13: the holders of the bundles in force that have no drill of their own key held, sorted (a holder is named by its least key). A drill counts
    /// for the holder whose key some bundle in force seats and who signed it; a second row ([`replayed`]), a notify, a halt and a key no bundle in
    /// force seats count for nobody. The kernel says who has none and nothing about lateness: the reader holds the genesis bundle's publication time
    /// and the 7 days. The reference is `accord_halt.drill_less`.
    pub fn drill_less(&self, rows: &[Invocation<B::Id, B::Key, impl PartialEq>]) -> Vec<B::Key> {
        let seated = self.root.halter_holders(&self.heads);
        let gone = replayed(rows);
        let done: BTreeSet<&B::Key> = rows
            .iter()
            .filter(|r| r.kind == InvocationKind::Drill && !gone.contains(&r.id))
            .filter_map(|r| seated.get(&r.signer))
            .collect();
        let owed: BTreeSet<&B::Key> = seated.values().collect();
        owed.difference(&done).map(|k| (*k).clone()).collect()
    }
}
