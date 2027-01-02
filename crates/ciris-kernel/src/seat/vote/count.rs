//! Part 3: the acceptance's own past decides whether it concludes (`seat.py` `acceptance_view`, `election_count`), with the
//! landing that closes a window (`closing_landings`). Everything here reads the acceptance's CONCLUDED CAUSAL PAST and nothing
//! held beside it; the rows held decide whether it STANDS (part 4).
use super::{is_election, Ctx, ElectionNow, ElectionWindow, NoElection};
use crate::cut::CutSpec;
use crate::key_end::KeyEndRow;
use crate::layers::Past;
use crate::ranked::runoff;
use crate::seat::{
    lone_elapsed, members_at, roster_word, ticks_per_second, CommunityKind, EarlyClose, ElectionId, Persons, SeatKind,
    SeatRow, AGENT, ELECTION_RANKS,
};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// The ballot window's length in seconds (CC 4.5.13: one day).
pub const BALLOT_WINDOW_SECS: i64 = 86_400;
/// A candidate's grace in seconds where the room's record names none (`election_grace_secs`).
pub const GRACE_SECS_DEFAULT: i64 = 86_400;

/// Why an acceptance concludes nothing over its own causal past, by the rule that stops it (`ELECTION.md`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ViewStop {
    /// The row names no election or no room.
    NoId,
    /// It does not seat exactly one key, or its room is no community in its past.
    Shape,
    /// R6: the id it states is not the one read in its own past.
    Id,
    /// R26: the room has a duty holder in its past, so there is nothing to elect.
    NotLocked,
    /// R17: an acceptance of this election already stands in its past.
    StandingInPast,
    /// It names no head.
    NoHead,
    /// R15: its set is not exactly the rows of the election in its past.
    Set,
    /// R12: no electorate, or fewer ballots than the floor.
    Floor,
}

/// An acceptance read over its own concluded causal past: `seat.py` `acceptance_view`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(in crate::seat) struct AcceptView<I, K> {
    /// The election the acceptance names.
    pub election: ElectionId<I, K>,
    /// The persons of the roster at the head it names (the agents apart).
    pub roster: BTreeSet<K>,
    /// The roster less those whose resignation is in the set, and those with no key that stands.
    pub electorate: BTreeSet<K>,
    /// One ballot a person: (person, ranking).
    pub folded: Vec<(K, Vec<K>)>,
    /// The persons whose decline is in the set.
    pub declined: BTreeSet<K>,
    /// The least number of ballots: the smaller of two and the electorate.
    pub floor: usize,
}

/// The rows of one election and who they are of ([`Ctx::election_rows`]).
struct ElectionRows<'a, R: SeatRow> {
    roster: BTreeSet<R::Key>,
    left: BTreeSet<R::Key>,
    keyless: BTreeSet<R::Key>,
    bals: Vec<usize>,
    decs: Vec<usize>,
    wds: Vec<usize>,
    expected: BTreeSet<R::Id>,
    pp: Persons<'a, R>,
}

/// The count's inputs ([`Ctx::election_folded`]).
struct Folded<K> {
    electorate: BTreeSet<K>,
    folded: Vec<(K, Vec<K>)>,
    declined: BTreeSet<K>,
}

impl<'c, 'a, R: SeatRow + KeyEndRow, S: CutSpec<R>> Ctx<'c, 'a, R, S> {
    /// The person key `k` speaks for in a count over the persons `base`, read by `pp` (`seat.py` `person_for`).
    fn person_for(pp: &Persons<'_, R>, k: &R::Key, base: &BTreeSet<R::Key>) -> Option<R::Key> {
        pp.voices(&BTreeSet::from([k.clone()]), base).into_iter().next()
    }

    /// The person whose vote row `x` is, one of `base`, read by `pp`: a ballot, a decline, a held row, a leaving. Read at the row's OWN past among `p`
    /// ([`Persons::vote`]): no voice where that has seated its signer in the room as a machine, or the row states another author.
    fn vote_of(&self, pp: &Persons<'_, R>, p: &[usize], x: usize, base: &BTreeSet<R::Key>) -> Option<R::Key> {
        pp.vote(&self.past_of(p, x), self.law, self.spec, self.row(x), base)
    }

    /// The rows of `p` in row `x`'s own past.
    fn past_of(&self, p: &[usize], x: usize) -> Vec<&'a R> {
        p.iter().copied().filter(|&q| self.c.g.in_past(q, x)).map(|q| self.row(q)).collect()
    }

    /// The id a row states for its election is the one read in the rows `p` (R6, and R7 for each ballot and decline in its own past).
    fn id_read(&self, p: &[usize], obj: &crate::seat::ObjOf<R>, e: &ElectionId<R::Id, R::Key>) -> bool {
        self.election_id(p, obj).as_ref() == Some(e)
    }

    /// The keys that signed the founding record of a self roster (a person's genesis key, or a voice's first room key) among `p`.
    pub(super) fn self_founders(&self, p: &[usize]) -> BTreeSet<R::Key> {
        p.iter()
            .map(|&q| self.row(q))
            .filter(|g| {
                g.seat_kind() == SeatKind::Offer
                    && g.obj() == Some(crate::seat::Obj::Row(g.id().clone()))
                    && matches!(kind_of_row(self, p, g), Some(CommunityKind::SelfRoster | CommunityKind::Voice))
            })
            .map(|g| g.signer().clone())
            .collect()
    }

    /// The person's own roster SEATED key `k`, with its consent, whatever has ended its place since, or `k` is the genesis key ([`crate::seat::seated_ever`]).
    pub(super) fn seated_ever(&self, p: &[usize], person: &R::Key, k: &R::Key) -> bool {
        let rows: Vec<&R> = p.iter().map(|&q| self.row(q)).collect();
        crate::seat::seated_ever(&rows, self.law, self.spec, person, k, Some(self.memo))
    }

    /// The keys the rows of `p` name as person `person`'s own: the person, each key offered into a self roster the person founded, and
    /// the keys each was rotated to. ONLY to pick which rows concern the person (revocations, removals); whether a key stands is
    /// `keys_standing`'s. `seat.py` `keys_named_for`.
    pub(super) fn keys_named_for(&self, p: &[usize], person: &R::Key) -> BTreeSet<R::Key> {
        let selves: Vec<&R::Id> = p
            .iter()
            .map(|&q| self.row(q))
            .filter(|g| {
                g.seat_kind() == SeatKind::Offer
                    && g.obj() == Some(crate::seat::Obj::Row(g.id().clone()))
                    && g.signer() == person
                    && matches!(kind_of_row(self, p, g), Some(CommunityKind::SelfRoster | CommunityKind::Voice))
            })
            .map(|g| g.id())
            .collect();
        let mut out: BTreeSet<R::Key> = BTreeSet::from([person.clone()]);
        for &q in p {
            let r = self.row(q);
            if r.seat_kind() == SeatKind::Offer
                && matches!(r.obj(), Some(crate::seat::Obj::Row(x)) if selves.contains(&&x))
            {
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
        let lv = crate::seat::leaves_by_past(&rows, &in_p, self.law, self.spec, &sg);
        let by: BTreeMap<&R::Id, &R> = rows.iter().map(|r| (r.id(), *r)).collect();
        let mut out = Vec::new();
        for (&q, w) in p.iter().zip(&rows) {
            if w.seat_kind() != SeatKind::Withdraw {
                continue;
            }
            let before = |a: &R| in_p(a.id(), w.id());
            for (k, o) in crate::seat::stay_end_by(self.law, &by, w, &lv(w), &before, &sg) {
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
        let pp = Persons::over(&pn, self.law, self.spec, None, self.kv());
        let window = self.ticks(secs);
        let mut out = Vec::new();
        for &hi in p {
            let h = self.row(hi);
            if h.seat_kind() != SeatKind::WindowHeld
                || h.window_cand() != cand
                || h.election_id().as_ref() != Some(e)
                || !counts(h)
            {
                continue;
            }
            if self.vote_of(&pp, p, hi, roster).is_none() {
                continue;
            }
            for &li in p {
                let l = self.row(li);
                if l.seat_kind() != SeatKind::WindowLanded
                    || l.window_held() != Some(h.id())
                    || l.signer() != h.signer()
                    || !counts(l)
                {
                    continue;
                }
                if lone_elapsed(h, l, window) {
                    out.push(li);
                }
            }
        }
        out
    }

    /// The rows of election `e` over room `obj` among the concluded rows `p`, and who they are of, at the roster heads `heads`: the one reading of
    /// them, for an acceptance ([`Ctx::acceptance_view_why`]) and for a node about to write one ([`Ctx::now`]). `at`: a row to stand on.
    /// `seat.py` `election_rows`.
    fn election_rows(
        &self,
        at: usize,
        p: &[usize],
        obj: &crate::seat::ObjOf<R>,
        e: &ElectionId<R::Id, R::Key>,
        heads: &[R::Id],
    ) -> ElectionRows<'a, R> {
        let g = &self.c.g;
        // the roster at the heads it names: read over the rows in the heads' own past (a head, or in a head's past), as the model's `sub`
        let hs: Vec<usize> = heads.iter().filter_map(|h| g.idx(h)).collect();
        let ph: Vec<usize> = p.iter().copied().filter(|&q| hs.iter().any(|&h| h == q || g.in_past(q, h))).collect();
        let past = Past::new(g, at, &ph);
        let mut mem = members_at(&past, self.law, self.spec, obj, heads, "member");
        let agents = members_at(&past, self.law, self.spec, obj, heads, AGENT);
        mem.retain(|k| !agents.contains(k)); // an agent is no voice and no candidate
        let pn: Vec<&R> = p.iter().map(|&q| self.row(q)).filter(|q| !is_election(self.law, *q)).collect();
        // (each ballot, decline and window row is a vote on a row of its own: [`Ctx::vote_of`])
        let pp = Persons::over(&pn, self.law, self.spec, Some(obj), self.kv());
        let roster = pp.base(&mem); // R13
        let res: Vec<(usize, R::Key)> = self
            .stay_ends(p, obj)
            .into_iter()
            .filter_map(|(w, k)| {
                // (a leaving is its signer's vote to go; the other keys it takes along are its person's)
                let who = if k == *self.row(w).signer() {
                    self.vote_of(&pp, p, w, &roster)
                } else {
                    let machine = crate::seat::signs_machine(&self.past_of(p, w), self.law, self.spec, self.row(w), &k);
                    Self::person_for(&pp, &k, &roster).filter(|_| !machine)
                };
                Some((w, who?))
            })
            .collect();
        let left: BTreeSet<R::Key> = res.iter().map(|(_, k)| k.clone()).collect();
        let named = |q: &R| q.election_id().as_ref() == Some(e);
        let bals: Vec<usize> =
            p.iter().copied().filter(|&q| self.row(q).seat_kind() == SeatKind::Ballot && named(self.row(q))).collect();
        let decs: Vec<usize> =
            p.iter().copied().filter(|&q| self.row(q).seat_kind() == SeatKind::Decline && named(self.row(q))).collect();
        let mut tgt: BTreeSet<&R::Id> = bals.iter().chain(decs.iter()).map(|&q| self.row(q).id()).collect();
        let mut wds: Vec<usize> = Vec::new();
        loop {
            // a withdrawal of a withdrawal of the election's rows is of the election too
            let more: Vec<usize> = p
                .iter()
                .copied()
                .filter(|&q| {
                    let r = self.row(q);
                    r.seat_kind() == SeatKind::Withdraw
                        && r.target().is_some_and(|t| tgt.contains(t))
                        && !tgt.contains(r.id())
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
        let keyless: BTreeSet<R::Key> =
            roster.iter().filter(|k| self.keys_standing(p, k).is_empty()).cloned().collect();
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
        let expected: BTreeSet<R::Id> = bals
            .iter()
            .chain(decs.iter())
            .chain(wds.iter())
            .chain(res.iter().map(|(w, _)| w))
            .chain(rev.iter())
            .map(|&q| self.row(q).id().clone())
            .collect();
        ElectionRows { roster, left, keyless, bals, decs, wds, expected, pp }
    }

    /// The electorate, one ballot a person and the persons who declined, of the rows [`Ctx::election_rows`] read, the set `have` counted.
    /// `seat.py` `election_folded`.
    fn election_folded(
        &self,
        er: &ElectionRows<'a, R>,
        have: &BTreeSet<&R::Id>,
        p: &[usize],
        obj: &crate::seat::ObjOf<R>,
        e: &ElectionId<R::Id, R::Key>,
    ) -> Folded<R::Key> {
        let g = &self.c.g;
        let ElectionRows { roster, left, keyless, bals, decs, wds, pp, .. } = er;
        let by: BTreeMap<&R::Id, usize> = p.iter().map(|&q| (self.row(q).id(), q)).collect();
        let electorate: BTreeSet<R::Key> =
            roster.iter().filter(|k| !left.contains(*k) && !keyless.contains(*k)).cloned().collect();
        let kv = self.spec.key_view();
        let counts = |q: &R| kv.is_none_or(|kv| kv.counts(q.id(), q.signer()));
        // R7: a row counts only where the election it names is the one read in ITS OWN past
        let idok = |qi: usize| {
            let pb: Vec<usize> = p.iter().copied().filter(|&x| g.in_past(x, qi)).collect();
            self.id_read(&pb, obj, e)
        };
        let gone: BTreeSet<&R::Id> = wds
            .iter()
            .map(|&w| self.row(w))
            .filter_map(|w| {
                let t = w.target()?;
                let tr = self.row(*by.get(t)?);
                // (from any live device of its voter: [`crate::seat::same_author`])
                let rows: Vec<&R> = p.iter().map(|&q| self.row(q)).collect();
                let past = |a: &R::Id, b: &R::Id| by.get(a).zip(by.get(b)).is_some_and(|(&a, &b)| g.in_past(a, b));
                (tr.seat_kind() == SeatKind::Ballot
                    && counts(w)
                    && crate::seat::same_author(&rows, &past, self.law, self.spec, w, tr))
                .then_some(t)
            })
            .collect();
        let mut per: BTreeMap<R::Key, BTreeSet<Vec<R::Key>>> = BTreeMap::new();
        let mut cast: Vec<(R::Key, R::Key)> = Vec::new();
        for &bi in bals {
            let b = self.row(bi);
            if !have.contains(b.id()) || gone.contains(b.id()) || b.ranking().is_empty() || !counts(b) || !idok(bi) {
                continue;
            }
            if b.ranking().len() > ELECTION_RANKS {
                continue; // R10
            }
            let Some(who) = self.vote_of(pp, p, bi, &electorate) else { continue }; // R13: any other person
            per.entry(who.clone()).or_default().insert(b.ranking().to_vec());
            cast.push((who, b.signer().clone()));
        }
        // each voice of a count needs a key of its own ([`crate::seat::own_key_each`]): a key that two persons' lists hold casts one person's ballot, whichever
        // persons its ballots name
        let placed = crate::seat::own_key_each(cast);
        // R9: agreeing ballots one; disagreeing ballots, neither withdrawn, none until a withdrawal leaves one
        let folded: Vec<(R::Key, Vec<R::Key>)> = per
            .into_iter()
            .filter(|(k, _)| placed.contains(k))
            .filter_map(|(k, s)| if s.len() == 1 { s.into_iter().next().map(|r| (k, r)) } else { None })
            .collect();
        let mut declined = BTreeSet::new();
        for &di in decs {
            let d = self.row(di);
            if !have.contains(d.id()) || !idok(di) || !counts(d) {
                continue;
            }
            if let Some(who) = self.vote_of(pp, p, di, roster) {
                declined.insert(who);
            }
        }
        Folded { electorate, folded, declined }
    }

    /// Acceptance `ai` read over its own concluded causal past `p` (ascending), or `None` where it concludes nothing there. The rules
    /// are `ELECTION.md` R*: its id read in its own past; the room locked there; no standing acceptance of its election in that past; its
    /// set exactly the ballots, withdrawals, declines, resignations and key-ending rows of the election in that past; the electorate the
    /// persons of the roster at its head less the resigned and the keyless; the floor the smaller of two and the electorate.
    pub(in crate::seat) fn acceptance_view_why(
        &self,
        ai: usize,
        p: &[usize],
    ) -> Result<AcceptView<R::Id, R::Key>, ViewStop> {
        // the heads it is read on: those it names that are among the rows read. A reader that holds one of them void reads the acceptance
        // without it (the caller leaves the reader's void rows out: `acceptance_on_rest`, the standing), "and the roster is read on the
        // rest" (CC 4.5.13). A head void by its own past is every reader's: it is among the rows read, and the roster over it is nobody's.
        let a = self.row(ai);
        let heads: Vec<R::Id> =
            a.head().iter().filter(|h| self.c.g.idx(h).is_some_and(|i| p.binary_search(&i).is_ok())).cloned().collect();
        // the acceptance's own past less the changes void by it (`taken`)
        let taken = self.taken(p);
        let p = taken.as_slice();
        let (Some(obj), Some(e)) = (a.obj(), a.election_id()) else { return Err(ViewStop::NoId) };
        if a.to().len() != 1 || self.community(p, &obj).is_none() {
            return Err(ViewStop::Shape);
        }
        if !self.id_read(p, &obj, &e) {
            return Err(ViewStop::Id);
        }
        if !self.no_duty_holder(p, &obj) {
            return Err(ViewStop::NotLocked);
        }
        // R17 is implied by R6 where the standing acceptance counts as a seating row (the id read in this past then names it): kept as the
        // model keeps it, and shown by case A90, which no plant of its own can change
        let stand = self.standing(p);
        if p.iter().any(|q| {
            stand.contains(q) && is_election(self.law, self.row(*q)) && self.row(*q).election_id().as_ref() == Some(&e)
        }) {
            return Err(ViewStop::StandingInPast);
        }
        if heads.is_empty() {
            return Err(ViewStop::NoHead);
        }
        let er = self.election_rows(ai, p, &obj, &e, &heads);
        let have: BTreeSet<&R::Id> = a.set().iter().collect();
        if have != er.expected.iter().collect() {
            return Err(ViewStop::Set);
        }
        let Folded { electorate, folded, declined } = self.election_folded(&er, &have, p, &obj, &e);
        let roster = er.roster;
        let floor = electorate.len().min(2);
        if electorate.is_empty() || folded.len() < floor.max(1) {
            return Err(ViewStop::Floor);
        }
        // the count reads no age row and no binding (CC 4.5.13, ruled at pin rc24 53f85465): every person of the electorate may be named
        Ok(AcceptView { election: e, roster, electorate, folded, declined, floor })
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
        let early = self.early_in_past(&v);
        // the landing it rests on must be NAMED by the acceptance (CC 4.5.13: "An acceptance that rests on that landing MUST name it. One that
        // names no landing stands by the early close alone"): a landing only reached through another row is not named
        let named = |l: &usize| r.names().contains(self.row(*l).id());
        if !early && !self.closing_landings(p, &v.election, None, &v.roster, BALLOT_WINDOW_SECS).iter().any(named) {
            return false;
        }
        let me = &r.to()[0];
        let options: Vec<R::Key> = v.electorate.difference(&v.declined).cloned().collect();
        let order = runoff(&v.folded, &options, 1, false);
        order.contains(me) && r.signer() == me
    }
    /// The rows of `p` that end a duty seat over `obj`, or a stay it rests on, or leave its holder no key: what a row must have in its past to
    /// read the room as locked. Read wide: a row that ends nothing by itself does no harm in a past. `seat.py` `_seat_end_rows`.
    fn seat_end_rows(&self, p: &[usize], obj: &crate::seat::ObjOf<R>, gi: usize) -> Vec<usize> {
        let g = self.row(gi);
        let mut held: BTreeSet<R::Key> = self.id_seats(g).into_iter().map(|s| s.1).collect();
        let decl: Vec<&str> = g.duties().iter().map(|d| d.as_ref()).filter(|d| !roster_word(d)).collect();
        let mut rows: BTreeSet<&R::Id> = BTreeSet::from([g.id()]);
        for &q in p {
            let r = self.row(q);
            if q != gi && r.seat_kind() == SeatKind::Offer && r.obj().as_ref() == Some(obj) {
                rows.insert(r.id());
                if is_election(self.law, r) || r.scope().is_some_and(|s| self.law.is_duty(s.as_ref(), &decl)) {
                    held.extend(r.to().iter().cloned());
                }
            }
        }
        for &q in p {
            let r = self.row(q);
            if r.seat_kind() == SeatKind::Accept && r.of().is_some_and(|o| rows.contains(o)) {
                rows.insert(r.id());
            }
        }
        let pn: Vec<&R> = p.iter().map(|&q| self.row(q)).filter(|q| !is_election(self.law, *q)).collect();
        let pp = Persons::over(&pn, self.law, self.spec, None, self.kv());
        let mut keys: BTreeSet<R::Key> = BTreeSet::new();
        for k in &held {
            keys.extend(self.keys_named_for(p, k));
            keys.extend(pp.voice(k));
        }
        for k in keys.clone() {
            keys.extend(self.keys_named_for(p, &k));
        }
        p.iter()
            .copied()
            .filter(|&q| {
                let r = self.row(q);
                match r.seat_kind() {
                    SeatKind::Withdraw => {
                        keys.contains(r.signer())
                            && (r.target().is_some_and(|t| rows.contains(t))
                                || (r.target().is_none() && r.resigns() && r.obj().as_ref() == Some(obj)))
                    }
                    SeatKind::Unseat => r.obj().as_ref() == Some(obj) || r.to().iter().any(|k| keys.contains(k)),
                    _ => {
                        r.key_revocation().is_some_and(|k| keys.contains(k))
                            || r.rotates().is_some_and(|(old, _)| keys.contains(old))
                            || self.seat_end_landing(r, Some(obj))
                    }
                }
            })
            .collect()
    }

    /// The election as it stands over the concluded rows `p` ([`super::election_now`]). `seat.py` `election_now`.
    pub(in crate::seat) fn now(
        &self,
        p: &[usize],
        obj: &crate::seat::ObjOf<R>,
    ) -> Result<ElectionNow<R::Id, R::Key>, NoElection> {
        let g = &self.c.g;
        // the changes the room's roster takes for every reader (`taken`): the one set
        let taken = self.taken(p);
        let p = taken.as_slice();
        let Some(gi) = self.community(p, obj) else { return Err(NoElection::NoCommunity) };
        if !self.no_duty_holder(p, obj) {
            return Err(NoElection::NotLocked);
        }
        let Some(e) = self.election_id(p, obj) else { return Err(NoElection::NoCommunity) };
        // the newest counted changes over the room, the founding row where there is none
        let by: BTreeMap<&R::Id, &R> = p.iter().map(|&q| (self.row(q).id(), self.row(q))).collect();
        let declared = crate::seat::declared(&by, obj);
        let chg: Vec<usize> = p
            .iter()
            .copied()
            .filter(|&q| {
                q == gi
                    || crate::seat::change(self.law, self.row(q), obj, Some(&declared), &|i: &R::Id| {
                        self.c.g.idx(i).map(|x| self.c.g.row(x))
                    })
            })
            .collect();
        let mut head: Vec<R::Id> = chg
            .iter()
            .filter(|&&q| !chg.iter().any(|&x| x != q && g.in_past(q, x)))
            .map(|&q| self.row(q).id().clone())
            .collect();
        head.sort();
        let er = self.election_rows(gi, p, obj, &e, &head);
        let have: BTreeSet<&R::Id> = er.expected.iter().collect();
        let Folded { electorate, folded, declined } = self.election_folded(&er, &have, p, obj, &e);
        let least = electorate.len().min(2);
        let v = AcceptView { election: e, roster: er.roster, electorate, folded, declined, floor: least };
        let passed = self.passed_over(p, &v, obj);
        let options: Vec<R::Key> =
            v.electorate.iter().filter(|k| !v.declined.contains(*k) && !passed.contains(*k)).cloned().collect();
        let met = !v.electorate.is_empty() && v.folded.len() >= least.max(1);
        let winner =
            if met && !options.is_empty() { crate::ranked::ranked(&v.folded, &options, 1, false).0 } else { None };
        // the windows of this election, each held row by a member of the roster, with the landings that close it
        let mut windows: Vec<ElectionWindow<R::Id, R::Key>> = Vec::new();
        for &hi in p {
            let h = self.row(hi);
            if h.seat_kind() != SeatKind::WindowHeld
                || h.election_id().as_ref() != Some(&v.election)
                || self.vote_of(&er.pp, p, hi, &v.roster).is_none()
            {
                continue;
            }
            let secs = if h.window_cand().is_none() { BALLOT_WINDOW_SECS } else { self.grace_secs(p, obj) };
            let one: Vec<usize> =
                p.iter().copied().filter(|&q| q == hi || self.row(q).seat_kind() != SeatKind::WindowHeld).collect();
            let mut landings: Vec<R::Id> = self
                .closing_landings(&one, &v.election, h.window_cand(), &v.roster, secs)
                .into_iter()
                .map(|l| self.row(l).id().clone())
                .collect();
            landings.sort();
            windows.push(ElectionWindow { held: h.id().clone(), candidate: h.window_cand().cloned(), landings });
        }
        windows.sort_by(|a, b| a.held.cmp(&b.held));
        let mut landings: Vec<R::Id> =
            windows.iter().filter(|w| w.candidate.is_none()).flat_map(|w| w.landings.iter().cloned()).collect();
        landings.sort();
        // what it names beside its set and its heads, so that its own past reads as this one
        let mut cites: BTreeSet<R::Id> = v.election.tips.iter().cloned().collect();
        if cites.is_empty() {
            cites.insert(self.row(gi).id().clone());
        }
        for &q in p {
            let r = self.row(q);
            let Some(of) = r.of().filter(|o| r.seat_kind() == SeatKind::Accept && v.election.tips.contains(o)) else {
                continue;
            };
            if by.get(of).is_some_and(|o| o.to().contains(r.signer())) {
                cites.insert(r.id().clone());
            }
        }
        cites.extend(self.seat_end_rows(p, obj, gi).into_iter().map(|q| self.row(q).id().clone()));
        for w in windows.iter().filter(|w| w.candidate.as_ref().is_some_and(|c| passed.contains(c))) {
            cites.extend(w.landings.first().cloned());
        }
        cites.retain(|i| !er.expected.contains(i) && !head.contains(i));
        let early = self.early_in_past(&v) && !v.electorate.is_empty();
        Ok(ElectionNow {
            id: v.election,
            head,
            set: er.expected.into_iter().collect(),
            cites: cites.into_iter().collect(),
            electorate: v.electorate,
            voted: v.folded.into_iter().map(|(k, _)| k).collect(),
            declined: v.declined,
            floor: least,
            winner,
            landings,
            early,
            windows,
            passed,
        })
    }

    /// The early close read in the acceptance's own past: every person of its electorate has a counted ballot in its set.
    pub(in crate::seat) fn early_in_past(&self, v: &AcceptView<R::Id, R::Key>) -> bool {
        self.law.early_close == EarlyClose::On && v.folded.len() == v.electorate.len()
    }

    /// The candidates a held landing of their grace passes over: a held landing that closes the candidate's grace, and no acceptance of
    /// the candidate that is concurrent with it or before it: an acceptance concurrent with that landing is counted with it, one that
    /// has the landing in its past counts for nothing (CC 4.5.13, "The clock of a window"). `seat.py` `passed_over`.
    fn passed_over(
        &self,
        rows: &[usize],
        v: &AcceptView<R::Id, R::Key>,
        obj: &crate::seat::ObjOf<R>,
    ) -> BTreeSet<R::Key> {
        let g = &self.c.g;
        let secs = self.grace_secs(rows, obj);
        let mut out = BTreeSet::new();
        for c in &v.electorate {
            let ls = self.closing_landings(rows, &v.election, Some(c), &v.roster, secs);
            if ls.is_empty() {
                continue;
            }
            let accs: Vec<usize> = rows
                .iter()
                .copied()
                .filter(|&q| {
                    let r = self.row(q);
                    is_election(self.law, r)
                        && r.election_id().as_ref() == Some(&v.election)
                        && r.to().first() == Some(c)
                })
                .collect();
            if ls.iter().any(|&l| accs.iter().all(|&x| g.in_past(l, x))) {
                out.insert(c.clone());
            }
        }
        out
    }

    /// Acceptance `ai`, concluded, is VALID over the rows held `rows` (CC 4.5.13 "One result on every node"): its view holds over its own
    /// past; the node holds the landing that closes the ballot window (or the early close holds, the electorate read also at the newest
    /// heads among the rows held); the count over exactly its set yields its signer once the candidates who declined (in the set) and those
    /// a held landing passed over are struck; no decline of its signer is concurrent with it (that seats nobody; a decline that has it in
    /// its past concludes nothing); no landing of its signer's own grace is in its past. `seat.py` `_valid_acceptance`.
    fn valid_acceptance(&self, ai: usize, rows: &[usize]) -> bool {
        let g = &self.c.g;
        let a = self.row(ai);
        let (Some(obj), Some(e)) = (a.obj(), a.election_id()) else { return false };
        let Some(&me) = a.to().first().as_ref() else { return false };
        let pa: Vec<usize> = rows.iter().copied().filter(|&q| g.in_past(q, ai)).collect();
        let Some(v) = self.acceptance_view(ai, &pa) else { return false };
        let landed = self
            .closing_landings(&pa, &e, None, &v.roster, BALLOT_WINDOW_SECS)
            .iter()
            .any(|l| a.names().contains(self.row(*l).id())); // the landing it names
        let mut early = self.early_in_past(&v);
        if early {
            // the electorate for the early close is also read from the newest heads among the rows the reader holds: a person of that
            // roster the acceptance's head leaves out must have a counted ballot in its set too (else its landing is needed)
            // (the changes the room's roster takes, `taken`: a void change names no head here, as in the answer)
            let rn: Vec<usize> =
                self.taken(rows).into_iter().filter(|&q| !is_election(self.law, self.row(q))).collect();
            let by: BTreeMap<&R::Id, &R> = rn.iter().map(|&q| (self.row(q).id(), self.row(q))).collect();
            let declared = crate::seat::declared(&by, &obj);
            let chg: Vec<usize> = rn
                .iter()
                .copied()
                .filter(|&q| {
                    crate::seat::change(self.law, self.row(q), &obj, Some(&declared), &|i: &R::Id| {
                        self.c.g.idx(i).map(|x| self.c.g.row(x))
                    })
                })
                .collect();
            let mut hs: Vec<R::Id> = chg
                .iter()
                .copied()
                .filter(|&q| !chg.iter().any(|&x| x != q && g.in_past(q, x)))
                .map(|q| self.row(q).id().clone())
                .collect();
            hs.sort();
            if hs.is_empty() {
                if let crate::seat::Obj::Row(id) = &obj {
                    hs.push(id.clone());
                }
            }
            let past = Past::new(g, ai, &rn);
            let mut mem = members_at(&past, self.law, self.spec, &obj, &hs, "member");
            let ag = members_at(&past, self.law, self.spec, &obj, &hs, AGENT);
            mem.retain(|k| !ag.contains(k));
            let pnr: Vec<&R> = rn.iter().map(|&q| self.row(q)).collect();
            let pp = Persons::over(&pnr, self.law, self.spec, Some(&obj), self.kv());
            let seen: BTreeSet<&R::Key> = v.folded.iter().map(|(k, _)| k).collect();
            early = pp.base(&mem).iter().filter(|k| !v.roster.contains(*k)).all(|k| seen.contains(k));
        }
        if !landed && !early {
            return false; // R19
        }
        let gone = self.passed_over(rows, &v, &obj);
        let secs = self.grace_secs(rows, &obj);
        if self.closing_landings(rows, &e, Some(me), &v.roster, secs).iter().any(|&l| g.in_past(l, ai)) {
            return false; // R20: it counts for nothing
        }
        let struck: BTreeSet<R::Key> = v.declined.union(&gone).cloned().collect();
        let options: Vec<R::Key> = v.electorate.difference(&struck).cloned().collect();
        let won = crate::ranked::ranked(&v.folded, &options, 1, false).0;
        if won.as_ref() != Some(me) || struck.contains(me) {
            return false; // R11, R22
        }
        let rnp: Vec<&R> = rows.iter().map(|&q| self.row(q)).filter(|q| !is_election(self.law, *q)).collect();
        let pp = Persons::over(&rnp, self.law, self.spec, None, self.kv());
        for &di in rows {
            let d = self.row(di);
            if d.seat_kind() != SeatKind::Decline || d.election_id().as_ref() != Some(&e) || g.in_past(ai, di) {
                continue;
            }
            if self.vote_of(&pp, rows, di, &v.roster).as_ref() == Some(me) && !g.in_past(di, ai) {
                return false; // a decline concurrent with it seats nobody
            }
        }
        true
    }

    /// The acceptances among the concluded rows `rows` (causally closed, the rows less `void`) that STAND: of the valid acceptances of
    /// one election the one counted over the larger set (a larger set being a count); two different sets of equal size stand for nobody,
    /// until an acceptance over their union is held (CC 4.5.13). `seat.py` `election_standing`.
    pub(in crate::seat) fn standing_rows(&self, rows: &[usize], void: &BTreeSet<usize>) -> BTreeSet<usize> {
        let rs: Vec<usize> = rows.iter().copied().filter(|q| !void.contains(q)).collect();
        let mut groups: BTreeMap<(Option<crate::seat::ObjOf<R>>, Option<ElectionId<R::Id, R::Key>>), Vec<usize>> =
            BTreeMap::new();
        for &q in &rs {
            let r = self.row(q);
            if is_election(self.law, r) && self.valid_acceptance(q, &rs) {
                groups.entry((r.obj(), r.election_id())).or_default().push(q);
            }
        }
        let mut out = BTreeSet::new();
        for xs in groups.values() {
            let size = |q: &usize| self.row(*q).set().iter().collect::<BTreeSet<_>>().len();
            let top = xs.iter().map(size).max().unwrap_or(0);
            let best: Vec<usize> = xs.iter().copied().filter(|q| size(q) == top).collect();
            let sets: BTreeSet<BTreeSet<&R::Id>> = best.iter().map(|&q| self.row(q).set().iter().collect()).collect();
            if sets.len() == 1 {
                out.extend(best);
            }
        }
        out
    }

    /// [`Ctx::standing_rows`] over every concluded row of the set (`seat.py` `election_standing`).
    pub(in crate::seat) fn standing_over(&self, void: &BTreeSet<usize>) -> BTreeSet<usize> {
        self.standing_rows(self.c.cs(), void)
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
