//! Part 3: the acceptance's own past decides whether it concludes (`seat.py` `acceptance_view`, `election_count`), with the
//! landing that closes a window (`closing_landings`). Everything here reads the acceptance's CONCLUDED CAUSAL PAST and nothing
//! held beside it; the rows held decide whether it STANDS (part 4).
use super::{is_election, Ctx};
use crate::cut::CutSpec;
use crate::key_end::KeyEndRow;
use crate::layers::Past;
use crate::ranked::runoff;
use crate::seat::{
    concluded_in, lone_elapsed, members_at, ticks_per_second, CommunityKind, EarlyClose, ElectionId, Persons, SeatKind, SeatRow, Seats, AGENT,
    ELECTION_RANKS,
};
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// The ballot window's length in seconds (CC 4.5.13: one day).
pub const BALLOT_WINDOW_SECS: i64 = 86_400;
/// A candidate's grace in seconds where the room's record names none (`election_grace_secs`).
pub const GRACE_SECS_DEFAULT: i64 = 86_400;

/// An acceptance read over its own concluded causal past: `seat.py` `acceptance_view`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(in crate::seat) struct AcceptView<I, K> {
    /// The election the acceptance names.
    pub election: ElectionId<I, K>,
    /// The persons of the roster at the head it names (the agents apart).
    pub roster: BTreeSet<K>,
    /// The roster less those whose resignation is in the set, and those with no key that stands.
    pub electorate: BTreeSet<K>,
    /// The electorate less who may not hold the duty (a minor, no accountable root, a fact not stated).
    pub cands: BTreeSet<K>,
    /// One ballot a person: (person, ranking).
    pub folded: Vec<(K, Vec<K>)>,
    /// The persons whose decline is in the set.
    pub declined: BTreeSet<K>,
    /// The least number of ballots: the smaller of two and the electorate.
    pub floor: usize,
}

impl<'c, 'a, R: SeatRow + KeyEndRow, S: CutSpec<R>> Ctx<'c, 'a, R, S> {
    /// The person key `k` speaks for in a count over the persons `base`, read by `pp` (`seat.py` `person_for`).
    fn person_for(pp: &Persons<'_, R>, k: &R::Key, base: &BTreeSet<R::Key>) -> Option<R::Key> {
        pp.voices(&BTreeSet::from([k.clone()]), base).into_iter().next()
    }

    /// The keys the rows of `p` name as person `person`'s own: the person, each key offered into a self roster the person founded, and
    /// the keys each was rotated to. ONLY to pick which rows concern the person (revocations, removals); whether a key stands is
    /// `keys_standing`'s. `seat.py` `keys_named_for`.
    fn keys_named_for(&self, p: &[usize], person: &R::Key) -> BTreeSet<R::Key> {
        let selves: Vec<&R::Id> = p
            .iter()
            .map(|&q| self.row(q))
            .filter(|g| {
                g.seat_kind() == SeatKind::Offer
                    && g.obj() == Some(crate::seat::Obj::Row(g.id().clone()))
                    && g.signer() == person
                    && matches!(
                        kind_of_row(self, p, g),
                        Some(CommunityKind::SelfRoster | CommunityKind::Voice)
                    )
            })
            .map(|g| g.id())
            .collect();
        let mut out: BTreeSet<R::Key> = BTreeSet::from([person.clone()]);
        for &q in p {
            let r = self.row(q);
            if r.seat_kind() == SeatKind::Offer && matches!(r.obj(), Some(crate::seat::Obj::Row(x)) if selves.contains(&&x)) {
                out.extend(r.to().iter().cloned());
            }
        }
        loop {
            let more: Vec<R::Key> = p
                .iter()
                .filter_map(|&q| self.row(q).record())
                .filter(|x| x.succ_of.is_some_and(|o| out.contains(o)) && !out.contains(x.key))
                .map(|x| x.key.clone())
                .collect();
            if more.is_empty() {
                return out;
            }
            out.extend(more);
        }
    }

    /// The holders' own ends of a stay in `obj` among `p`: each withdrawal row (index) with the key whose stay it ends, read as the
    /// seats read a withdrawal (`stay_end_by`): a person's own end of its stay is its person's from any live device, the consent a
    /// withdrawal ends read in its own past only. `seat.py` `stay_ends`.
    fn stay_ends(&self, p: &[usize], obj: &crate::seat::ObjOf<R>) -> Vec<(usize, R::Key)> {
        let rows: Vec<&R> = p.iter().map(|&q| self.row(q)).collect();
        let idx: BTreeMap<&R::Id, usize> = p.iter().map(|&q| (self.row(q).id(), q)).collect();
        let in_p = |a: &R::Id, b: &R::Id| match (idx.get(a), idx.get(b)) {
            (Some(&a), Some(&b)) => self.c.g.in_past(a, b),
            _ => false,
        };
        let sg = crate::seat::signs_by_past(&rows, &in_p, self.law, self.spec);
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|r| (r.id(), *r)).collect();
        let mut out = Vec::new();
        for (&q, w) in p.iter().zip(&rows) {
            if w.seat_kind() != SeatKind::Withdraw {
                continue;
            }
            let before = |a: &R| in_p(a.id(), w.id());
            for (k, o) in crate::seat::stay_end_by(self.law, &by, w, &sg(w), &before, &sg) {
                if &o == obj {
                    out.push((q, k));
                }
            }
        }
        out
    }

    /// The window of an election in ticks: seconds in the unit the rows state their instants in.
    fn ticks(&self, secs: i64) -> Option<i64> {
        secs.checked_mul(ticks_per_second(self.law))
    }

    /// `election_grace_secs`, the policy member of the room's record; [`GRACE_SECS_DEFAULT`] where none is named.
    pub(in crate::seat) fn grace_secs(&self, p: &[usize], obj: &crate::seat::ObjOf<R>) -> i64 {
        let g = self.community(p, obj).map(|gi| self.row(gi));
        g.and_then(|g| g.election_grace_secs()).and_then(|s| i64::try_from(s).ok()).unwrap_or(GRACE_SECS_DEFAULT)
    }

    /// The landings among `p` that close the window of election `e` for `cand` (none: the ballot window): a held row naming `e` (and the
    /// candidate), a landing naming that row, both signed by the SAME member of `roster` (by that member's own two instants, no node's
    /// clock), the landing's instant less the held row's at least the window's length. An instant missing: not run. `seat.py`
    /// `closing_landings`.
    pub(in crate::seat) fn closing_landings(
        &self,
        p: &[usize],
        e: &ElectionId<R::Id, R::Key>,
        cand: Option<&R::Key>,
        roster: &BTreeSet<R::Key>,
        secs: i64,
    ) -> Vec<usize> {
        let kv = self.spec.key_view();
        let counts = |q: &R| kv.is_none_or(|kv| kv.counts(q.id(), q.signer()));
        let pn: Vec<&R> = p.iter().map(|&q| self.row(q)).filter(|q| !is_election(self.law, *q)).collect();
        let pp = Persons::over(&pn, self.law, self.spec, None, crate::seat::kv_of::<R, _>(self.spec));
        let window = self.ticks(secs);
        let mut out = Vec::new();
        for &hi in p {
            let h = self.row(hi);
            if h.seat_kind() != SeatKind::WindowHeld || h.window_cand() != cand || h.election_id().as_ref() != Some(e) || !counts(h) {
                continue;
            }
            if Self::person_for(&pp, h.signer(), roster).is_none() {
                continue;
            }
            for &li in p {
                let l = self.row(li);
                if l.seat_kind() != SeatKind::WindowLanded || l.window_held() != Some(h.id()) || l.signer() != h.signer() || !counts(l) {
                    continue;
                }
                if lone_elapsed(h, l, window) {
                    out.push(li);
                }
            }
        }
        out
    }

    /// Acceptance `ai` read over its own concluded causal past `p` (ascending), or `None` where it concludes nothing there. The rules
    /// are `ELECTION.md` R*: its id read in its own past; the room locked there; no standing acceptance of its election in that past; its
    /// set exactly the ballots, withdrawals, declines, resignations and key-ending rows of the election in that past; the electorate the
    /// persons of the roster at its head less the resigned and the keyless; the floor the smaller of two and the electorate.
    pub(in crate::seat) fn acceptance_view_why(&self, ai: usize, p: &[usize]) -> Result<AcceptView<R::Id, R::Key>, alloc::string::String> {
        let a = self.row(ai);
        let (Some(obj), Some(e)) = (a.obj(), a.election_id()) else { return Err("no id".into()) };
        if a.to().len() != 1 || self.community(p, &obj).is_none() {
            return Err("shape".into());
        }
        if self.election_id(p, &obj).as_ref() != Some(&e) || !self.no_duty_holder(p, &obj) {
            return Err("R6 or R26".into());
        }
        let stand = self.standing(p);
        if p.iter().any(|q| stand.contains(q) && is_election(self.law, self.row(*q)) && self.row(*q).election_id().as_ref() == Some(&e)) {
            return Err("R17".into());
        }
        let heads = a.head();
        if heads.is_empty() {
            return Err("no head".into());
        }
        let g = &self.c.g;
        // the roster at the heads it names: read over the rows in the heads' own past (a head, or in a head's past), as the model's `sub`
        let hs: Vec<usize> = heads.iter().filter_map(|h| g.idx(h)).collect();
        let ph: Vec<usize> = p.iter().copied().filter(|&q| hs.iter().any(|&h| h == q || g.in_past(q, h))).collect();
        let past = Past::new(g, ai, &ph);
        let mut mem = members_at(&past, self.law, self.spec, &obj, heads, "member");
        let agents = members_at(&past, self.law, self.spec, &obj, heads, AGENT);
        mem.retain(|k| !agents.contains(k)); // an agent is no voice and no candidate
        let pn: Vec<&R> = p.iter().map(|&q| self.row(q)).filter(|q| !is_election(self.law, *q)).collect();
        let pp = Persons::over(&pn, self.law, self.spec, None, crate::seat::kv_of::<R, _>(self.spec));
        let roster = pp.base(&mem); // R13
        let by: BTreeMap<&R::Id, usize> = p.iter().map(|&q| (self.row(q).id(), q)).collect();
        let res: Vec<(usize, R::Key)> = self
            .stay_ends(p, &obj)
            .into_iter()
            .filter_map(|(w, k)| Some((w, Self::person_for(&pp, &k, &roster)?)))
            .collect();
        let left: BTreeSet<R::Key> = res.iter().map(|(_, k)| k.clone()).collect();
        let named = |q: &R| q.election_id().as_ref() == Some(&e);
        let bals: Vec<usize> = p.iter().copied().filter(|&q| self.row(q).seat_kind() == SeatKind::Ballot && named(self.row(q))).collect();
        let decs: Vec<usize> = p.iter().copied().filter(|&q| self.row(q).seat_kind() == SeatKind::Decline && named(self.row(q))).collect();
        let mut tgt: BTreeSet<&R::Id> = bals.iter().chain(decs.iter()).map(|&q| self.row(q).id()).collect();
        let mut wds: Vec<usize> = Vec::new();
        loop {
            // a withdrawal of a withdrawal of the election's rows is of the election too
            let more: Vec<usize> = p
                .iter()
                .copied()
                .filter(|&q| {
                    let r = self.row(q);
                    r.seat_kind() == SeatKind::Withdraw && r.target().is_some_and(|t| tgt.contains(t)) && !tgt.contains(r.id())
                })
                .collect();
            if more.is_empty() {
                break;
            }
            tgt.extend(more.iter().map(|&q| self.row(q).id()));
            wds.extend(more);
        }
        // a person with no key that stands (CC 4.5.4: a revoked holder) is of no electorate and no candidate, by the rows the acceptance
        // names: they are rows of its set as resignations are
        let keyless: BTreeSet<R::Key> = roster.iter().filter(|k| self.keys_standing(p, k).is_empty()).cloned().collect();
        let kc: BTreeSet<R::Key> = keyless.iter().flat_map(|k| self.keys_named_for(p, k)).collect();
        let rev: Vec<usize> = p
            .iter()
            .copied()
            .filter(|&q| {
                let r = self.row(q);
                r.key_revocation().is_some_and(|k| kc.contains(k))
                    || (r.seat_kind() == SeatKind::Unseat
                        && r.scope().is_some_and(|s| matches!(s.as_ref(), "self" | "key"))
                        && r.to().iter().any(|k| kc.contains(k)))
            })
            .collect();
        let expected: BTreeSet<&R::Id> = bals
            .iter()
            .chain(decs.iter())
            .chain(wds.iter())
            .chain(res.iter().map(|(w, _)| w))
            .chain(rev.iter())
            .map(|&q| self.row(q).id())
            .collect();
        let have: BTreeSet<&R::Id> = a.set().iter().collect();
        if have != expected {
            return Err(alloc::format!("R15 have {have:?} expected {expected:?} roster {roster:?} mem {mem:?} stays {:?}", self.stay_ends(p, &obj)));
        }
        let electorate: BTreeSet<R::Key> = roster.iter().filter(|k| !left.contains(*k) && !keyless.contains(*k)).cloned().collect();
        let kv = self.spec.key_view();
        let counts = |q: &R| kv.is_none_or(|kv| kv.counts(q.id(), q.signer()));
        // R7: a row counts only where the election it names is the one read in ITS OWN past
        let idok = |qi: usize| {
            let pb: Vec<usize> = p.iter().copied().filter(|&x| g.in_past(x, qi)).collect();
            self.election_id(&pb, &obj).as_ref() == Some(&e)
        };
        let gone: BTreeSet<&R::Id> = wds
            .iter()
            .map(|&w| self.row(w))
            .filter_map(|w| {
                let t = w.target()?;
                let tr = self.row(*by.get(t)?);
                (tr.seat_kind() == SeatKind::Ballot && w.signer() == tr.signer() && counts(w)).then_some(t)
            })
            .collect();
        let mut per: BTreeMap<R::Key, BTreeSet<Vec<R::Key>>> = BTreeMap::new();
        for &bi in &bals {
            let b = self.row(bi);
            if !have.contains(b.id()) || gone.contains(b.id()) || b.ranking().is_empty() || !counts(b) || !idok(bi) {
                continue;
            }
            if b.ranking().len() > ELECTION_RANKS {
                continue; // R10
            }
            let Some(who) = Self::person_for(&pp, b.signer(), &electorate) else { continue }; // R13: any other person
            per.entry(who).or_default().insert(b.ranking().to_vec());
        }
        // R9: agreeing ballots one; disagreeing ballots, neither withdrawn, none until a withdrawal leaves one
        let folded: Vec<(R::Key, Vec<R::Key>)> =
            per.into_iter().filter(|(_, s)| s.len() == 1).map(|(k, s)| (k, s.into_iter().next().unwrap())).collect();
        let mut declined = BTreeSet::new();
        for &di in &decs {
            let d = self.row(di);
            if !have.contains(d.id()) || !idok(di) || !counts(d) {
                continue;
            }
            if let Some(who) = Self::person_for(&pp, d.signer(), &roster) {
                declined.insert(who);
            }
        }
        let floor = electorate.len().min(2);
        if electorate.is_empty() || folded.len() < floor.max(1) {
            return Err("R12".into());
        }
        // who may not hold the duty (a minor, no accountable root, or a fact not stated) is no candidate: struck from every ranking
        // before the count, their own ballot counts, no decline owed (CC 4.5.4)
        let cands: BTreeSet<R::Key> = electorate.iter().filter(|k| self.may_hold(k)).cloned().collect();
        Ok(AcceptView { election: e, roster, electorate, cands, folded, declined, floor })
    }

    /// [`Ctx::acceptance_view_why`], `None` where it concludes nothing.
    pub(in crate::seat) fn acceptance_view(&self, ai: usize, p: &[usize]) -> Option<AcceptView<R::Id, R::Key>> {
        self.acceptance_view_why(ai, p).ok()
    }

    /// Whether acceptance `ai` CONCLUDES over its own concluded past `p`: the view holds, it rests on a closing landing in its own past
    /// or on the early close in its own past, and its signer is the winner, or the winner's runoff successor once the winners ahead of
    /// it declined (the yield itself is the standing's). The seating is the winner's own. `seat.py` `election_count`.
    pub(in crate::seat) fn election_count(&self, ai: usize, p: &[usize]) -> bool {
        let r = self.row(ai);
        if r.seat_kind() != SeatKind::Offer || r.to().is_empty() {
            return false;
        }
        if self.spec.key_view().is_some_and(|kv| !kv.counts(r.id(), r.signer())) {
            return false;
        }
        let Some(v) = self.acceptance_view(ai, p) else { return false };
        let Some(obj) = r.obj() else { return false };
        let early = self.law.early_close == EarlyClose::On && v.folded.len() == v.electorate.len();
        if !early && self.closing_landings(p, &v.election, None, &v.roster, BALLOT_WINDOW_SECS).is_empty() {
            return false;
        }
        let _ = obj;
        let me = &r.to()[0];
        let options: Vec<R::Key> = v.cands.difference(&v.declined).cloned().collect();
        let order = runoff(&v.folded, &options, 1, false);
        order.contains(me) && r.signer() == me
    }
}

/// The kind of the object row `g` founds, read over `p`.
fn kind_of_row<'a, R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    cx: &Ctx<'_, 'a, R, S>,
    p: &[usize],
    g: &R,
) -> Option<CommunityKind> {
    let get = |i: &R::Id| cx.c.g.idx(i).filter(|x| p.binary_search(x).is_ok()).map(|x| cx.c.g.row(x));
    crate::seat::kind_of(cx.law, &get, &crate::seat::Obj::Row(g.id().clone()))
}
