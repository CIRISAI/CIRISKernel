//! Rule 4, the cut (KERNEL.md section 6; CC 2.7.7): removal by causal past, as one derived rule. `cut.py`.
//!
//! A cut is a concluded row that carries the slots it cuts. Once a cut counts, a row on one of those slots
//! that is concurrent with the cut does not count. Rows in its past stand, and rows that name it are judged
//! at the head they name. "Counts" refers to itself through negation, and two rows can each depend on the
//! other not counting; that is solved the only symmetric way, by the well-founded fixed point. A cut is
//! [`Status::Counts`] when it counts whatever the undecided ones do, [`Status::Void`] when it cannot count,
//! and [`Status::Contested`] otherwise. Two cuts by keys of equal standing that undo each other stay
//! contested (rule 5).

use crate::derived;
use crate::layers::Concluded;
use crate::ops;
use crate::Row;
use alloc::collections::BTreeSet;
use alloc::vec::Vec;
use core::cell::OnceCell;

/// What the cut reads of a row. The slots are the caller's (a key, a seat, a window, a contest).
pub trait CutSpec<R: Row> {
    /// A slot.
    type Slot: Ord + Clone;
    /// What a cut says on its slots; two concurrent cuts that say the same thing do not contest each other.
    type Say: Ord + Clone;
    /// The slot of a key: every row is on its signer's key slot, and a removal cuts it.
    fn key_slot(&self, k: &R::Key) -> Self::Slot;
    /// The slots a row is on, its signer's key slot included.
    fn on_slots(&self, r: &R) -> BTreeSet<Self::Slot>;
    /// The slots a row cuts; empty for a row that is not a cut.
    fn cuts_of(&self, r: &R) -> BTreeSet<Self::Slot>;
    /// What a cut says.
    fn says(&self, r: &R) -> Self::Say;
    /// The distinct signers among its live voices it needs (default one).
    fn need(&self, _r: &R) -> usize {
        1
    }
    /// The ids in its past, on a slot it cuts, that it voids: how a row naming both decides (rule 3).
    fn rejects(&self, _r: &R) -> Vec<R::Id> {
        Vec::new()
    }
    /// Whether `cosign`, a concluded row the cut names, is a voice for it.
    fn is_voice_for(&self, _cosign: &R, _cut: &R) -> bool {
        false
    }
    /// The nodes the key `key` has an occurrence on that hold an owner-binding, as the host reads them (`public_rooms::JoinerNode`: the
    /// binding is live, is an owner binding, and where `audience::place` puts it). Read by the seat rule only in a room whose FIRST
    /// record states `cohort_subkind: public`, where a joiner's acceptance counts only from a key on a node with a live federation-scope
    /// owner-binding (CC 4.4.3.6; `seat::public_consent`, which asks `public_rooms::acceptance_counts`). Default: none, so in a public room
    /// no key is known and no joiner's consent counts; every other room never asks.
    fn joiner_nodes(&self, _key: &R::Key) -> Vec<crate::public_rooms::JoinerNode> {
        Vec::new()
    }
    /// Whether the act `past.row()`, signed by an agent's key as a deputy under its edge, acts under its owner's trace consent (D5 of the
    /// Constitution's session, 2027-01-02, CIRISConstitution#338, derived): an act signed by an agent's key as a deputy concludes only where its
    /// owner's grant is in force for it, whether or not the key holds a seat in the room. The one reading is [`crate::agent_consent::acts_under`],
    /// asked as a deputy's; a host whose row is an [`crate::agent_consent::AgentConsentRow`] answers
    /// `Some(crate::agent_consent::deputy_acts_under(past, law, self))`. Default `None`: the host states no reading, and an agent's deputy act concludes
    /// nothing (no default is permissive, as in [`crate::agent_consent`]); a person's key as a deputy never asks it. `seat.py` `deputy_agent_consent`.
    fn deputy_consent(&self, _past: &crate::layers::Past<'_, '_, R>, _law: &crate::seat::SeatLaw) -> Option<bool> {
        None
    }
    /// The rows the reader holds BESIDE a row's own past that end an agent's added key (an eviction, the withdrawal of its binding, a revocation of a key),
    /// for the reading of who an added key signs as (`AGENT_KEYS.md` K4: an end that is beside a row and does not reach it takes the row's authority).
    /// Default: none, so an end counts only where it is in the row's own past.
    fn held_agent_ends(&self) -> &[R] {
        &[]
    }
    /// The trust root this node reads, for a stalled recovery ([`crate::seat::recovery_verdict`]); None (the
    /// default): such a recovery is undecided, and concludes nothing.
    #[allow(clippy::type_complexity)]
    fn trust_root(&self) -> Option<&dyn crate::root::RootView<R::Id, R::Key, crate::seat::Obj<R::Id, R::Key>>> {
        None
    }
    /// The key lane a count reads at its voices step ([`crate::seat::voices_with`]): each voice by the end rule
    /// ([`crate::key_end::counts_by`]). A store with key records MUST supply it; `None` (the default) lets every
    /// voice count, which is only for a caller with no key lane.
    fn key_view(&self) -> Option<&dyn crate::key_end::KeyView<R::Id, R::Key>> {
        None
    }
    /// The device links the reader holds, for a conclusion rule to read beside a row's own past ([`crate::seat::Links`], which
    /// says how the rows are concluded twice). `None`, the default: a link counts only in a row's own past, as before.
    fn links(&self) -> Option<&crate::seat::Links<'_, R>> {
        None
    }
    /// Whether the policy row `policy` reads `counted.target_voice: assent` (CC 3.3.6.4): the key an eviction names is in
    /// the base, its assent counts as one voice for the removal and its objection does not, and an objection it
    /// withdrew is no answer. The rule, not an option (CC, 2026-12-16): the default is `true` for `self_roster_evict` and
    /// `false` for every other policy, so a caller that supplies nothing reads the target's yes. A caller that wants the
    /// old reading (the cell `no`) overrides this and says `false`.
    fn target_assents(&self, policy: &str) -> bool {
        policy == "self_roster_evict"
    }
    /// Ancestry no held row states, `(b, a)`: `a` is in `b`'s past though no row between them is held (the answers a store gave, as
    /// [`crate::graph::Graph::with_order`] reads them). Empty, the default, for a host that holds every row; the refused-peer gather's
    /// spec says it. A reading that rebuilds a graph from some rows and has no parent graph to hand ([`crate::graph::Graph::sub`]) builds it
    /// with these pairs. One spec per reading: the order is constant for a reading, so no memo of a reading is keyed by it.
    fn order(&self) -> &[(R::Id, R::Id)] {
        &[]
    }
    /// What the reading in hand has already read of the device lists over a set of rows ([`crate::seat::RosterMemo`]): asked before a
    /// set is read again, below any reading that needs the persons behind keys. `None`, the default: the kernel keeps one for each
    /// such reading by itself. A host that asks several questions over one conclusion may share one among them ([`WithRosters`]).
    fn roster_memo(&self) -> Option<&crate::seat::RosterMemo<R::Id, R::Key>> {
        None
    }
    /// Whether landing `l` STANDS (CC 3.3.6.4, "Recount" and "The outcome"): the lone-path window it lands is landed
    /// under the recount of the rows concurrent with it, and `l` is one of the landings that say so. A landing that
    /// does not stand ends nothing and seats nothing. Default `true`, the earlier reading (a concluded landing that
    /// says `landed`); [`crate::seat::SeatCut`] answers it by [`crate::window::self_roster_stands`]. `cut_counts`: which
    /// rows count under the cut.
    fn landing_stands(
        &self,
        _c: &crate::layers::Concluded<'_, R>,
        _law: &crate::seat::SeatLaw,
        _l: usize,
        _cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        true
    }
    /// [`CutSpec::landing_stands`] with the memo of the reading in hand, for a spec that has none of its own to return from
    /// [`CutSpec::roster_memo`]: the answer reads the list again, each landing in its past judged in turn, and with no memo the cost
    /// multiplies with every one-day change built on another. Answer it as `landing_stands`, over the spec wrapped with `memo`
    /// ([`WithRosters::new`]), as [`crate::seat::SeatCut`] does. Default: `landing_stands`, the same answer, slower.
    fn landing_stands_in(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        _memo: &crate::seat::RosterMemo<R::Id, R::Key>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.landing_stands(c, law, l, cut_counts)
    }
    /// Whether community `obj` is LOCKED over the concluded rows of `c` (CC 4.5.13: "A community with no duty holder left locks:
    /// read-only to everyone"), the seats read over the rows less `untaken`. Asked only where `law.lock` reads the lock and a row's
    /// class is one the lock stops. **Default `true`**: a spec that does not answer it stops what the lock stops, because a fact
    /// not given never unlocks a room. The adopter answers it by [`crate::seat::room_locked_in`] over its row type.
    fn room_locked(
        &self,
        _c: &crate::layers::Concluded<'_, R>,
        _law: &crate::seat::SeatLaw,
        _obj: &crate::seat::Obj<R::Id, R::Key>,
        _untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        true
    }
    /// The acceptances of the moderator election that STAND over the concluded rows of `c` less `void` (CC 4.5.13 "One result on every
    /// node": of the valid acceptances of one election the one counted over the larger set; two different sets of equal size stand for
    /// nobody). `untaken`: the rows the reader's roster does not take (its void, its line, the seat ends behind it). `None` (the
    /// default): none stands, so no election seats anybody. The adopter answers it by [`crate::seat::election_stands`] over its row type.
    fn election_stands(
        &self,
        _c: &crate::layers::Concluded<'_, R>,
        _law: &crate::seat::SeatLaw,
        _void: &alloc::collections::BTreeSet<usize>,
        _untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> Option<alloc::collections::BTreeSet<usize>> {
        None
    }
    /// Whether acceptance `ai` of a moderator election CONCLUDES over its own concluded causal past `p` (ascending rows of `c`;
    /// CC 4.5.13). **Default `false`**: a spec that does not answer it concludes no election acceptance, because a fact not given never
    /// seats anybody. The reading needs the key lane's end rules (`R: KeyEndRow`), which the seat rule's bound does not carry, so the
    /// adopter answers it by [`crate::seat::election_counts`] over its own row type, as it does [`CutSpec::landing_stands`].
    fn election_counts(
        &self,
        _c: &crate::layers::Concluded<'_, R>,
        _law: &crate::seat::SeatLaw,
        _ai: usize,
        _p: &[usize],
        _untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        false
    }
    /// Whether landing `l` of a family's lone admission of a member whose keys are lost STANDS (CC 3.3.4, CC 3.3.6.4,
    /// CC 4.5.13: the policy row `family_lone_admit`; `memo` keeps what the reading has judged of a landing in a view, pass it on): its window's outcome under the recount is `landed`, and `l` is one
    /// of the landings that state it. **Default `false`**: a spec that does not answer it seats nobody by a lone
    /// admission, because a fact not given never permits (unlike [`CutSpec::landing_stands`], whose default is `true`).
    /// [`crate::seat::SeatCut`] answers it by [`crate::window::family_lone_stands`].
    fn family_lone_stands(
        &self,
        _c: &crate::layers::Concluded<'_, R>,
        _law: &crate::seat::SeatLaw,
        _l: usize,
        _memo: &crate::seat::LoneMemo<R::Id>,
        _cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        false
    }
}

/// The status of a row under the cut.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Status {
    /// The row did not conclude.
    ConcludesNothing,
    /// It counts whatever the undecided cuts do.
    Counts,
    /// It counts under some resolution of the undecided cuts and not under another.
    Contested,
    /// It cannot count.
    Void,
}

/// Who holds a slot under the cut.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Holder<V> {
    /// One value.
    Held(V),
    /// No row on the slot counts.
    Empty,
    /// Two values, or a contested row on the slot that no counting cut answers.
    Conflict,
}

/// The cut over a concluded set.
pub struct Cut<'c, 'a, R: Row, S: CutSpec<R>> {
    /// The concluded set.
    pub c: &'c Concluded<'a, R>,
    spec: &'c S,
    cuts: Vec<usize>,
    lo: BTreeSet<usize>,
    hi: BTreeSet<usize>,
    /// Each row's status, kept once asked: the cut is solved when built, so a status never changes.
    memo: Vec<OnceCell<Status>>,
}

impl<'c, 'a, R: Row, S: CutSpec<R>> Cut<'c, 'a, R, S> {
    /// Solve the cut by the well-founded fixed point.
    pub fn new(c: &'c Concluded<'a, R>, spec: &'c S) -> Self {
        Self::new_without(c, spec, &BTreeSet::new())
    }

    /// [`Cut::new`], with the rows of `without` cutting nothing (a counted act void for a reader: the reader's
    /// line is read before the cut, `seat::Seats`).
    pub fn new_without(c: &'c Concluded<'a, R>, spec: &'c S, without: &BTreeSet<usize>) -> Self {
        let cuts: Vec<usize> =
            c.cs().iter().copied().filter(|&i| !without.contains(&i) && !spec.cuts_of(c.g.row(i)).is_empty()).collect();
        let memo = (0..c.g.len()).map(|_| OnceCell::new()).collect();
        let mut me = Cut { c, spec, cuts, lo: BTreeSet::new(), hi: BTreeSet::new(), memo };
        let bound = me.cuts.len() + 2;
        let lo = ops::fix(BTreeSet::new(), bound, |l| me.t(&me.t(l)));
        me.hi = me.t(&lo);
        me.lo = lo;
        me
    }

    fn voided(&self, r: usize, slots: &BTreeSet<S::Slot>, a: &BTreeSet<usize>, as_cut: bool) -> bool {
        let g = &self.c.g;
        let rr = g.row(r);
        for &x in &self.cuts {
            if !a.contains(&x) || x == r {
                continue;
            }
            let xr = g.row(x);
            let xs = self.spec.cuts_of(xr);
            if self.spec.rejects(xr).iter().any(|i| i == rr.id()) && g.in_past(r, x) {
                let mine: BTreeSet<S::Slot> = self.spec.on_slots(rr).union(&self.spec.cuts_of(rr)).cloned().collect();
                if xs.intersection(&mine).next().is_some() {
                    return true;
                }
            }
            if !g.concurrent(x, r) {
                continue;
            }
            let mut hit: BTreeSet<S::Slot> = xs.intersection(slots).cloned().collect();
            if as_cut && self.spec.says(xr) == self.spec.says(rr) {
                for s in self.spec.cuts_of(rr) {
                    hit.remove(&s);
                }
            }
            if !hit.is_empty() {
                return true;
            }
        }
        false
    }

    fn voices(&self, cut: usize) -> Vec<usize> {
        let g = &self.c.g;
        let cr = g.row(cut);
        let mut v = alloc::vec![cut];
        for n in cr.names() {
            if let Some(q) = g.idx(n) {
                if self.c.concluded(q) && self.spec.is_voice_for(g.row(q), cr) {
                    v.push(q);
                }
            }
        }
        v
    }

    /// The cuts that count if exactly the cuts in `a` do the voiding.
    fn t(&self, a: &BTreeSet<usize>) -> BTreeSet<usize> {
        let g = &self.c.g;
        let mut out = BTreeSet::new();
        for &c in &self.cuts {
            let cr = g.row(c);
            let live: Vec<usize> = self
                .voices(c)
                .into_iter()
                .filter(|&v| {
                    let ks: BTreeSet<S::Slot> = core::iter::once(self.spec.key_slot(g.row(v).signer())).collect();
                    !self.voided(v, &ks, a, false)
                })
                .collect();
            if ops::count(live.iter().map(|&v| g.row(v).signer())) < self.spec.need(cr) {
                continue;
            }
            let mut slots = self.spec.on_slots(cr);
            slots.remove(&self.spec.key_slot(cr.signer()));
            slots.extend(self.spec.cuts_of(cr));
            if self.voided(c, &slots, a, true) {
                continue;
            }
            out.insert(c);
        }
        out
    }

    /// The status of row `i`.
    pub fn status(&self, i: usize) -> Status {
        *self.memo[i].get_or_init(|| self.solve(i))
    }

    fn solve(&self, i: usize) -> Status {
        if !self.c.concluded(i) {
            return Status::ConcludesNothing;
        }
        if self.cuts.is_empty() {
            // a concluded row that cuts a slot is among the cuts, so with none every concluded row counts
            return Status::Counts;
        }
        let r = self.c.g.row(i);
        if !self.spec.cuts_of(r).is_empty() {
            return if self.lo.contains(&i) {
                Status::Counts
            } else if self.hi.contains(&i) {
                Status::Contested
            } else {
                Status::Void
            };
        }
        let sl = self.spec.on_slots(r);
        if self.voided(i, &sl, &self.lo, false) {
            return Status::Void;
        }
        if self.voided(i, &sl, &self.hi, false) {
            Status::Contested
        } else {
            Status::Counts
        }
    }

    /// Whether row `i` counts.
    pub fn counts(&self, i: usize) -> bool {
        self.status(i) == Status::Counts
    }

    /// Who holds `slot`: the slot rule over the rows on it that count. A contested row on the slot that no
    /// counting cut has in its past leaves it in conflict. `on` says which rows are on the slot (the key slot
    /// of a signer is not meant here).
    pub fn holder<V: Ord + Clone>(
        &self,
        on: impl Fn(&R) -> bool,
        picks: impl Fn(&R) -> Option<R::Id>,
        value: impl Fn(&R) -> V,
    ) -> Holder<V> {
        let g = &self.c.g;
        let rows: Vec<usize> = self.c.cs().iter().copied().filter(|&i| on(g.row(i))).collect();
        let settled: Vec<usize> =
            rows.iter().copied().filter(|&x| !self.spec.cuts_of(g.row(x)).is_empty() && self.counts(x)).collect();
        if rows.iter().any(|&r| self.status(r) == Status::Contested && !settled.iter().any(|&x| g.in_past(r, x))) {
            return Holder::Conflict;
        }
        let counting: Vec<usize> = rows.iter().copied().filter(|&r| self.counts(r)).collect();
        match derived::slot(self.c, &counting, picks, value) {
            (Some(h), 1) => Holder::Held(h),
            (_, 0) => Holder::Empty,
            _ => Holder::Conflict,
        }
    }
}

/// A spec with ancestry no held row states: every method is the inner spec's, and [`CutSpec::order`] is `order`. The refused-peer gather
/// wraps the host's spec in it. Each method of [`CutSpec`] is delegated, the defaulted ones too: one left out would silently change answers.
pub struct WithOrder<'s, S, I> {
    /// The spec every answer but the order is the inner one's.
    pub inner: &'s S,
    /// The pairs `(b, a)`: `a` is in `b`'s past.
    pub order: &'s [(I, I)],
}

impl<R: Row, S: CutSpec<R>> CutSpec<R> for WithOrder<'_, S, R::Id> {
    type Slot = <S as CutSpec<R>>::Slot;
    type Say = <S as CutSpec<R>>::Say;
    fn key_slot(&self, k: &R::Key) -> Self::Slot {
        self.inner.key_slot(k)
    }
    fn on_slots(&self, r: &R) -> BTreeSet<Self::Slot> {
        self.inner.on_slots(r)
    }
    fn cuts_of(&self, r: &R) -> BTreeSet<Self::Slot> {
        self.inner.cuts_of(r)
    }
    fn says(&self, r: &R) -> Self::Say {
        self.inner.says(r)
    }
    fn need(&self, r: &R) -> usize {
        self.inner.need(r)
    }
    fn rejects(&self, r: &R) -> Vec<R::Id> {
        self.inner.rejects(r)
    }
    fn is_voice_for(&self, cosign: &R, cut: &R) -> bool {
        self.inner.is_voice_for(cosign, cut)
    }
    #[allow(clippy::type_complexity)]
    fn trust_root(&self) -> Option<&dyn crate::root::RootView<R::Id, R::Key, crate::seat::Obj<R::Id, R::Key>>> {
        self.inner.trust_root()
    }
    fn key_view(&self) -> Option<&dyn crate::key_end::KeyView<R::Id, R::Key>> {
        self.inner.key_view()
    }
    fn links(&self) -> Option<&crate::seat::Links<'_, R>> {
        self.inner.links()
    }
    fn joiner_nodes(&self, key: &R::Key) -> Vec<crate::public_rooms::JoinerNode> {
        self.inner.joiner_nodes(key)
    }
    fn deputy_consent(&self, past: &crate::layers::Past<'_, '_, R>, law: &crate::seat::SeatLaw) -> Option<bool> {
        self.inner.deputy_consent(past, law)
    }
    fn held_agent_ends(&self) -> &[R] {
        self.inner.held_agent_ends()
    }
    fn target_assents(&self, policy: &str) -> bool {
        self.inner.target_assents(policy)
    }
    fn election_counts(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        ai: usize,
        p: &[usize],
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        self.inner.election_counts(c, law, ai, p, untaken)
    }
    fn election_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        void: &alloc::collections::BTreeSet<usize>,
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> Option<alloc::collections::BTreeSet<usize>> {
        self.inner.election_stands(c, law, void, untaken)
    }
    fn room_locked(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        obj: &crate::seat::Obj<R::Id, R::Key>,
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        self.inner.room_locked(c, law, obj, untaken)
    }
    fn landing_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.landing_stands(c, law, l, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        memo: &crate::seat::RosterMemo<R::Id, R::Key>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.landing_stands_in(c, law, l, memo, cut_counts)
    }
    fn family_lone_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        memo: &crate::seat::LoneMemo<R::Id>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.family_lone_stands(c, law, l, memo, cut_counts)
    }
    fn roster_memo(&self) -> Option<&crate::seat::RosterMemo<R::Id, R::Key>> {
        self.inner.roster_memo()
    }
    fn order(&self) -> &[(R::Id, R::Id)] {
        self.order
    }
}

/// A spec for the reading of an agent's deputy act under its owner's consent ([`crate::agent_consent::deputy_acts_under`]): every method is the inner
/// spec's, each one delegated, the defaulted ones too, but [`CutSpec::deputy_consent`], which says the act is asked: the set the reading reads holds
/// the act itself (an owner is read at a concluded row), so the act's own standing is not asked again of itself.
pub struct DeputyAsked<'s, S> {
    /// The spec every answer but the asking of the act's consent is the inner one's.
    pub inner: &'s S,
}

impl<R: Row, S: CutSpec<R>> CutSpec<R> for DeputyAsked<'_, S> {
    type Slot = <S as CutSpec<R>>::Slot;
    type Say = <S as CutSpec<R>>::Say;
    fn key_slot(&self, k: &R::Key) -> Self::Slot {
        self.inner.key_slot(k)
    }
    fn on_slots(&self, r: &R) -> BTreeSet<Self::Slot> {
        self.inner.on_slots(r)
    }
    fn cuts_of(&self, r: &R) -> BTreeSet<Self::Slot> {
        self.inner.cuts_of(r)
    }
    fn says(&self, r: &R) -> Self::Say {
        self.inner.says(r)
    }
    fn need(&self, r: &R) -> usize {
        self.inner.need(r)
    }
    fn rejects(&self, r: &R) -> Vec<R::Id> {
        self.inner.rejects(r)
    }
    fn is_voice_for(&self, cosign: &R, cut: &R) -> bool {
        self.inner.is_voice_for(cosign, cut)
    }
    #[allow(clippy::type_complexity)]
    fn trust_root(&self) -> Option<&dyn crate::root::RootView<R::Id, R::Key, crate::seat::Obj<R::Id, R::Key>>> {
        self.inner.trust_root()
    }
    fn key_view(&self) -> Option<&dyn crate::key_end::KeyView<R::Id, R::Key>> {
        self.inner.key_view()
    }
    fn links(&self) -> Option<&crate::seat::Links<'_, R>> {
        self.inner.links()
    }
    fn joiner_nodes(&self, key: &R::Key) -> Vec<crate::public_rooms::JoinerNode> {
        self.inner.joiner_nodes(key)
    }
    fn deputy_consent(&self, _past: &crate::layers::Past<'_, '_, R>, _law: &crate::seat::SeatLaw) -> Option<bool> {
        Some(true)
    }
    fn held_agent_ends(&self) -> &[R] {
        self.inner.held_agent_ends()
    }
    fn target_assents(&self, policy: &str) -> bool {
        self.inner.target_assents(policy)
    }
    fn election_counts(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        ai: usize,
        p: &[usize],
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        self.inner.election_counts(c, law, ai, p, untaken)
    }
    fn election_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        void: &alloc::collections::BTreeSet<usize>,
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> Option<alloc::collections::BTreeSet<usize>> {
        self.inner.election_stands(c, law, void, untaken)
    }
    fn room_locked(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        obj: &crate::seat::Obj<R::Id, R::Key>,
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        self.inner.room_locked(c, law, obj, untaken)
    }
    fn landing_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.landing_stands(c, law, l, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        memo: &crate::seat::RosterMemo<R::Id, R::Key>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.landing_stands_in(c, law, l, memo, cut_counts)
    }
    fn family_lone_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        memo: &crate::seat::LoneMemo<R::Id>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.family_lone_stands(c, law, l, memo, cut_counts)
    }
    fn roster_memo(&self) -> Option<&crate::seat::RosterMemo<R::Id, R::Key>> {
        self.inner.roster_memo()
    }
    fn order(&self) -> &[(R::Id, R::Id)] {
        self.inner.order()
    }
}

/// A spec with a memo of the device lists read ([`crate::seat::RosterMemo`]): every other method is the inner spec's, each one
/// delegated, the defaulted ones too (one left out would silently change answers). The inner spec is held as a trait object, so a
/// reading that wraps the spec it was given is one type however deep it nests.
///
/// The kernel wraps the spec by itself where it needs the persons behind keys. A host that asks several questions over the same rows,
/// under one law and one key view, may wrap its spec once and ask them all through it. Make a new memo when the law, the key
/// view, the links, the held records or the trust root may have changed: the memo is keyed by rows alone.
pub struct WithRosters<'s, R: Row, Slot, Say> {
    /// The spec every answer but the memo is the inner one's.
    pub inner: &'s dyn CutSpec<R, Slot = Slot, Say = Say>,
    /// What the reading has read of the device lists.
    pub memo: &'s crate::seat::RosterMemo<R::Id, R::Key>,
}

impl<'s, R: Row, Slot, Say> WithRosters<'s, R, Slot, Say> {
    /// `spec` with the memo it already carries, or with `own`.
    pub fn new<S: CutSpec<R, Slot = Slot, Say = Say>>(
        spec: &'s S,
        own: &'s crate::seat::RosterMemo<R::Id, R::Key>,
    ) -> Self {
        WithRosters { inner: spec, memo: spec.roster_memo().unwrap_or(own) }
    }
}

impl<R: Row, Slot: Ord + Clone, Say: Ord + Clone> CutSpec<R> for WithRosters<'_, R, Slot, Say> {
    type Slot = Slot;
    type Say = Say;
    fn key_slot(&self, k: &R::Key) -> Self::Slot {
        self.inner.key_slot(k)
    }
    fn on_slots(&self, r: &R) -> BTreeSet<Self::Slot> {
        self.inner.on_slots(r)
    }
    fn cuts_of(&self, r: &R) -> BTreeSet<Self::Slot> {
        self.inner.cuts_of(r)
    }
    fn says(&self, r: &R) -> Self::Say {
        self.inner.says(r)
    }
    fn need(&self, r: &R) -> usize {
        self.inner.need(r)
    }
    fn rejects(&self, r: &R) -> Vec<R::Id> {
        self.inner.rejects(r)
    }
    fn is_voice_for(&self, cosign: &R, cut: &R) -> bool {
        self.inner.is_voice_for(cosign, cut)
    }
    #[allow(clippy::type_complexity)]
    fn trust_root(&self) -> Option<&dyn crate::root::RootView<R::Id, R::Key, crate::seat::Obj<R::Id, R::Key>>> {
        self.inner.trust_root()
    }
    fn key_view(&self) -> Option<&dyn crate::key_end::KeyView<R::Id, R::Key>> {
        self.inner.key_view()
    }
    fn links(&self) -> Option<&crate::seat::Links<'_, R>> {
        self.inner.links()
    }
    fn joiner_nodes(&self, key: &R::Key) -> Vec<crate::public_rooms::JoinerNode> {
        self.inner.joiner_nodes(key)
    }
    fn deputy_consent(&self, past: &crate::layers::Past<'_, '_, R>, law: &crate::seat::SeatLaw) -> Option<bool> {
        self.inner.deputy_consent(past, law)
    }
    fn held_agent_ends(&self) -> &[R] {
        self.inner.held_agent_ends()
    }
    fn target_assents(&self, policy: &str) -> bool {
        self.inner.target_assents(policy)
    }
    fn election_counts(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        ai: usize,
        p: &[usize],
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        self.inner.election_counts(c, law, ai, p, untaken)
    }
    fn election_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        void: &alloc::collections::BTreeSet<usize>,
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> Option<alloc::collections::BTreeSet<usize>> {
        self.inner.election_stands(c, law, void, untaken)
    }
    fn room_locked(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        obj: &crate::seat::Obj<R::Id, R::Key>,
        untaken: &alloc::collections::BTreeSet<R::Id>,
    ) -> bool {
        self.inner.room_locked(c, law, obj, untaken)
    }
    fn landing_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        // the inner spec answers with itself, not with this one: it is handed the memo
        self.inner.landing_stands_in(c, law, l, self.memo, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        memo: &crate::seat::RosterMemo<R::Id, R::Key>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.landing_stands_in(c, law, l, memo, cut_counts)
    }
    fn family_lone_stands(
        &self,
        c: &crate::layers::Concluded<'_, R>,
        law: &crate::seat::SeatLaw,
        l: usize,
        memo: &crate::seat::LoneMemo<R::Id>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.inner.family_lone_stands(c, law, l, memo, cut_counts)
    }
    fn order(&self) -> &[(R::Id, R::Id)] {
        self.inner.order()
    }
    fn roster_memo(&self) -> Option<&crate::seat::RosterMemo<R::Id, R::Key>> {
        Some(self.memo)
    }
}
