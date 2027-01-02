//! The moderator election and the lock, as CC 4.5.13 and CC 4.5.4 state them at `53f85465` (`models/causal_kernel/ELECTION.md`
//! holds each rule with its sentence). The reference is `models/causal_kernel/seat.py`, the section "the moderator election",
//! and this file follows its functions in its order and by its names, so the two can be read side by side.
//!
//! Nothing signed opens an election. Its id ([`ElectionId`]) is named by what every node holds: the room and the latest seating
//! rows that count, read in the causal past of the row that names it. Two layers read an acceptance: its own past decides whether
//! it concludes ([`Ctx::election_count`]); the rows held decide whether it stands ([`Ctx::election_standing`]).
//!
//! Part 1: the id, the seating rows and the lock. Everything here is a function of a set of rows (a causal past), no clock, no hash.
use super::{
    concluded_in, founding, kind_of, roster_word, seat_scopes, signed_by, CommunityKind, ElectionId, MembersAt, Obj,
    ObjOf, Persons, SeatKind, SeatLaw, SeatRow, Seats, AGENT,
};
mod count;
use crate::cut::CutSpec;
use crate::key_end::KeyEndRow;
use crate::layers::Concluded;
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::string::String;
use alloc::vec::Vec;
pub use count::{ViewStop, BALLOT_WINDOW_SECS, GRACE_SECS_DEFAULT};

/// A duty seat as the seat reads it: (offer, key, scope).
type SeatId<R> = (<R as Row>::Id, <R as Row>::Key, String);

/// The election's reading over one concluded set, with the pass's cache.
pub(super) struct Ctx<'c, 'a, R: SeatRow + KeyEndRow, S: CutSpec<R>> {
    pub c: &'c Concluded<'a, R>,
    pub law: &'c SeatLaw,
    pub spec: &'c S,
    pub memo: &'c MembersAt<R>,
    /// The rows the reader's roster does not take (its void, its line, the seat ends behind it): `seat.py` `taken` leaves them out of the
    /// seats the lock reads. An input of one question, never a part of a shared key.
    pub untaken: &'c BTreeSet<R::Id>,
    /// The key lane the person map reads where the spec gives none: a key that revoked itself in the rows read is no voice (the kernel's own
    /// reading of the rows, `key_end::revoked_in`), as the model's `rep_of` reads it. A spec's own key view is read first.
    own_keys: OwnKeys<'c, 'a, R>,
    /// The changes void by their own past over a set of rows, read once ([`Ctx::taken`]): a function of the rows alone.
    voids: core::cell::RefCell<BTreeMap<Vec<usize>, BTreeSet<usize>>>,
}

/// The kernel's own reading of which keys revoked themselves among the rows a count reads, for the person map: no row is cut (`counts` is
/// true), a key's own revocation in the rows read ends its voice. Used only where the spec gives no key view.
struct OwnKeys<'c, 'a, R: SeatRow + KeyEndRow> {
    c: &'c Concluded<'a, R>,
}

impl<R: SeatRow + KeyEndRow> crate::key_end::KeyView<R::Id, R::Key> for OwnKeys<'_, '_, R> {
    fn counts(&self, _row: &R::Id, _key: &R::Key) -> bool {
        true
    }
    fn revoked(&self, key: &R::Key, past: &[R::Id]) -> bool {
        let rows: Vec<usize> = past.iter().filter_map(|i| self.c.g.idx(i)).filter(|&i| self.c.concluded(i)).collect();
        crate::key_end::revoked_in(self.c, key, &rows)
    }
}

impl<'c, 'a, R: SeatRow + KeyEndRow, S: CutSpec<R>> Ctx<'c, 'a, R, S> {
    pub(super) fn new(
        c: &'c Concluded<'a, R>,
        law: &'c SeatLaw,
        spec: &'c S,
        memo: &'c MembersAt<R>,
        untaken: &'c BTreeSet<R::Id>,
    ) -> Self {
        Ctx { c, law, spec, memo, untaken, own_keys: OwnKeys { c }, voids: core::cell::RefCell::new(BTreeMap::new()) }
    }

    /// The key lane the person map reads: the spec's, else the kernel's own over the rows.
    pub(super) fn kv(&self) -> &dyn crate::key_end::KeyView<R::Id, R::Key> {
        self.spec.key_view().unwrap_or(&self.own_keys)
    }
}

impl<'c, 'a, R: SeatRow + KeyEndRow, S: CutSpec<R>> Ctx<'c, 'a, R, S> {
    fn row(&self, i: usize) -> &'a R {
        self.c.g.row(i)
    }

    /// The seats founding row `e` gave, as (offer, key, scope): each duty seat it gives a signer (`id_seats`).
    fn id_seats(&self, e: &R) -> Vec<SeatId<R>> {
        if !founding(e) {
            return e
                .to()
                .first()
                .map(|k| alloc::vec![(e.id().clone(), k.clone(), String::from("moderate"))])
                .unwrap_or_default();
        }
        let own = e.scope().map(|s| s.as_ref()).unwrap_or("");
        let decl: Vec<&str> = e.duties().iter().map(|d| d.as_ref()).filter(|d| !roster_word(d)).collect();
        let mut out = Vec::new();
        for k in e.to() {
            for sc in seat_scopes(e, k, signed_by(e, k)) {
                let s = sc.s();
                if (s != own || s == "duty") && self.law.is_duty(s, &decl) {
                    out.push((e.id().clone(), k.clone(), String::from(s)));
                }
            }
        }
        out
    }

    /// The community `obj` names in the rows `p`: the index of its founding row, only where it is a community (a family, a self
    /// roster, a voice, an infrastructure room and an affiliation have no such election and no lock).
    fn community(&self, p: &[usize], obj: &ObjOf<R>) -> Option<usize> {
        let Obj::Row(id) = obj else { return None };
        let gi = self.c.g.idx(id).filter(|i| p.binary_search(i).is_ok())?;
        let get = |i: &R::Id| self.c.g.idx(i).filter(|x| p.binary_search(x).is_ok()).map(|x| self.row(x));
        (kind_of(self.law, &get, obj) == Some(CommunityKind::Community)).then_some(gi)
    }

    /// THE ONE SET of changes an election's answer is read over (CC 4.5.13, "One result on every node"): the rows of `p` the reader's roster takes,
    /// which are the concluded rows less the changes void by their own past, every reader's alike ([`Ctx::void_of`]), and less the reader's own
    /// `untaken` rows where a caller gives them. [`election_now`], the election's id, the lock and the seats' own reading of an acceptance all ask it
    /// (CIRISKernel#245: a winner told to name a change the seats set aside). `seat.py` `taken`.
    pub(super) fn taken(&self, p: &[usize]) -> Vec<usize> {
        let void = self.void_of(p);
        p.iter().copied().filter(|&q| !self.untaken.contains(self.row(q).id()) && !void.contains(&q)).collect()
    }

    /// The changes over the rooms of `p` that are void by their own past, as if one row had all of `p` in its past: self-forked, and built on a void
    /// change unless rescued (`roster_void_over`). None of a reader's line is read. `seat.py` `_void_of`.
    fn void_of(&self, p: &[usize]) -> BTreeSet<usize> {
        if let Some(v) = self.voids.borrow().get(p) {
            return v.clone();
        }
        let v = crate::seat::roster_void_over(&self.c.g, p, self.law, self.spec, None);
        self.voids.borrow_mut().insert(p.to_vec(), v.clone());
        v
    }

    /// The seats over `obj` among the rows `p` the roster takes, each taken as concluded: the duty holders as persons' keys and the agents'.
    fn duty_holders(&self, p: &[usize], obj: &ObjOf<R>) -> BTreeSet<R::Key> {
        let sub = concluded_in(self.c.g.order(), self.taken(p).into_iter().map(|q| self.c.g.row(q)));
        let seats = Seats::build(&sub, self.law, self.spec, None, None, Some(self.memo));
        let agents = seats.holders(AGENT, obj, None);
        // a duty seat that is an agent's PLACE (the row that gave it is the key's `agent` word or has it in its past, `KEY_KIND.md`
        // 5a) holds no duty as a person either
        let placed = seats.placed("duty", obj, true);
        seats.holders("duty", obj, None).into_iter().filter(|k| !agents.contains(k) && !placed.contains(k)).collect()
    }

    /// The rows `p` less the election's acceptances, as a concluded set: a person is its self roster's, never a seat's (the persons of a
    /// reading are read over these, so an acceptance's standing never waits on itself). `seat.py` `_np`.
    fn np(&self, p: &[usize]) -> Concluded<'a, R> {
        concluded_in(self.c.g.order(), p.iter().map(|&q| self.row(q)).filter(|r| !is_election(self.law, *r)))
    }

    /// The keys of `person` that stand over `p`: `person_keys` (the one reading of a person's keys) over the rows less the acceptances,
    /// and a key that was ROTATED stands only through its successor (`key_end::successor`, the one reading of a rotation). A key whose
    /// revocation does not stand while a rotation of it does lives while the key it was rotated to does; a rotated-to key that is
    /// revoked leaves the person none (CC 2.4.1.1). `seat.py` `keys_standing`.
    fn keys_standing(&self, p: &[usize], person: &R::Key) -> BTreeSet<R::Key> {
        let sub = self.np(p);
        let keys = super::person_keys(&sub, self.law, self.spec, person, &super::Place::Any);
        let roster = super::self_roster_ends(&sub, self.law, self.spec);
        let revoked = |k: &R::Key| {
            crate::key_end::key_ends(&sub, k, &roster).iter().any(|&(e, _)| {
                let r = sub.g.row(e);
                r.revocation().is_some() || super::registered_self_unseat(r, k)
            })
        };
        let live = |k: &R::Key| {
            let (mut cur, mut seen) = (k.clone(), Vec::new());
            loop {
                match crate::key_end::successor(&sub, &cur, None, &roster) {
                    Some(n) if !seen.contains(&n) && n != cur => {
                        seen.push(cur);
                        cur = n;
                    }
                    _ => return !revoked(&cur),
                }
            }
        };
        keys.into_iter().filter(|k| live(k)).collect()
    }

    /// A duty holder's key `k` still stands over `p`: it speaks for a person (`Persons::voice`) whose standing keys hold it, or, as a
    /// person's genesis key, the person has another key of its own that stands (`keys_standing`). `seat.py` `holder_stands`.
    fn holder_stands(&self, p: &[usize], k: &R::Key) -> bool {
        let sub = self.np(p);
        let rows: Vec<&R> = sub.cs().iter().map(|&q| sub.g.row(q)).collect();
        let pp = Persons::over(&rows, self.law, self.spec, None, self.kv());
        let by_person = pp.voice(k).is_some_and(|rp| self.keys_standing(p, &rp).contains(k));
        if by_person || !self.keys_standing(p, k).is_empty() {
            return true;
        }
        // a holder with another standing key of their own identity is still a holder (CC 4.5.4): a revoked device key has no voice of
        // its own, so the person behind it is the one whose own roster SEATED it, with its consent (a roster that only names it, or
        // offers it and is never answered, is none), and exactly one such person: a key seated in two persons' rosters speaks for
        // neither
        let mine: Vec<R::Key> =
            self.self_founders(p).into_iter().filter(|person| person != k && self.seated_ever(p, person, k)).collect();
        matches!(mine.as_slice(), [one] if !self.keys_standing(p, one).is_empty())
    }

    /// A community with no person holding a duty over it in the seats over the causal past `p` (an agent holds no duty as a
    /// person; a holder with no key that stands is no holder), from the founding where its founding record seats nobody. The fact
    /// the election needs; [`Ctx::room_locked`] is what the lock reads. False for any room that is no community.
    pub(super) fn no_duty_holder(&self, p: &[usize], obj: &ObjOf<R>) -> bool {
        let Some(gi) = self.community(p, obj) else { return false };
        let g = self.row(gi);
        // the model's shortcut, line for line: a founding that seats a key that is no registered agent, and nothing in `p` that ends
        // a seat (a lay-down, an unseat, a key's revocation, a rotation record), is not locked, with no need to read the seats. A
        // rotation ends no key where the revocation of the old one is absent, but the model reads it as one and so do we: the
        // full reading answers it (H09c to H09g).
        let ends = |q: &usize| {
            let r = self.row(*q);
            matches!(r.seat_kind(), SeatKind::Withdraw | SeatKind::Unseat)
                || r.key_revocation().is_some()
                || r.rotates().is_some()
                || self.seat_end_landing(r, None)
        };
        // (every key with an `agent` word among the rows: more than the agents by their seats, so the shortcut says "not locked" less
        // often, never wrongly)
        let agents = super::registered_agents(self.law, p.iter().map(|&q| self.row(q)));
        if self.id_seats(g).iter().any(|s| !agents.contains(&s.1)) && !p.iter().any(ends) {
            return false;
        }
        // a sharper sufficient condition, with no seats built (`seat.py` `_holder_untouched`): a holder of the founding whose seat no row of
        // the past can have ended still holds, whoever else has left. In doubt it says no, and the seats are read.
        if self.holder_untouched(p, g, &agents) {
            return false;
        }
        self.no_duty_holder_full(p, obj)
    }

    /// Whether `r` is the landing of a held row of a seat's end ([`SeatRow::window_seat`]), over room `obj` where one is given: an end of a duty
    /// seat the lock reads. `seat.py` `is_seat_end_landing`.
    pub(super) fn seat_end_landing(&self, r: &R, obj: Option<&ObjOf<R>>) -> bool {
        let g = &self.c.g;
        r.seat_kind() == SeatKind::WindowLanded
            && r.window_held().and_then(|h| g.idx(h)).is_some_and(|hi| {
                g.row(hi)
                    .window_seat()
                    .and_then(|s| g.idx(s))
                    .is_some_and(|si| obj.is_none_or(|o| g.row(si).obj().as_ref() == Some(o)))
            })
    }

    /// [`Ctx::no_duty_holder`] without any shortcut: the seats are read. For the test that holds the two readings equal.
    pub(super) fn no_duty_holder_full(&self, p: &[usize], obj: &ObjOf<R>) -> bool {
        if self.community(p, obj).is_none() {
            return false;
        }
        !self.duty_holders(p, obj).into_iter().any(|k| self.holder_stands(p, &k))
    }

    /// Sufficient, never necessary, for "the room has a duty holder": some non-agent holder `k` of the room, seated by founding `g` or by a
    /// conferral of a duty that `k` accepted (a counted one or the lone holder's own; `k` a member), whose seat NO row of `p` can have
    /// ended: no withdrawal signed by `k` or by a key of `k`'s person, or aimed at a row that seats `k`; no unseat naming a key of `k`'s
    /// person; no revocation or rotation of one; no merge, landing or dissolution; no stated end. `seat.py` `_holder_untouched`;
    /// `check_lock_shortcut.py` and `tests/vote_shortcut.rs` hold the two readings equal on every world.
    fn holder_untouched(&self, p: &[usize], g: &R, agents: &BTreeSet<R::Key>) -> bool {
        if p.iter().any(|&q| super::is_dissolve(self.row(q)) && self.row(q).obj() == g.obj()) {
            return false;
        }
        let room = Obj::Row(g.id().clone());
        let decl: Vec<&str> = g.duties().iter().map(|d| d.as_ref()).filter(|d| !roster_word(d)).collect();
        let roster = |sc: &R::Word| self.law.roster_seats.iter().any(|x| x == sc.as_ref());
        let rows: Vec<&R> = p.iter().map(|&q| self.row(q)).collect();
        let mut cands: BTreeMap<R::Key, BTreeSet<&R::Id>> = BTreeMap::new();
        for s in self.id_seats(g) {
            if !agents.contains(&s.1) {
                cands.entry(s.1).or_default().insert(g.id());
            }
        }
        let members: BTreeSet<&R::Key> = g
            .to()
            .iter()
            .chain(
                rows.iter()
                    .filter(|r| {
                        r.seat_kind() == SeatKind::Offer
                            && r.obj().as_ref() == Some(&room)
                            && r.conf() == Some(super::Conf::Group)
                            && r.scope().is_some_and(roster)
                    })
                    .flat_map(|r| r.to().iter()),
            )
            .collect();
        for (ci, c) in p.iter().copied().map(|q| (q, self.row(q))).filter(|(_, c)| {
            c.seat_kind() == SeatKind::Offer
                && c.obj().as_ref() == Some(&room)
                && c.id() != g.id()
                && matches!(c.conf(), Some(super::Conf::Own | super::Conf::Group))
                && c.to().len() == 1
                && c.scope().is_some_and(|sc| !roster(sc) && self.law.is_duty(sc.as_ref(), &decl))
                && (c.under().is_none() || super::under_root_get(&|i: &R::Id| self.c.g.idx(i).map(|x| self.row(x)), *c))
        }) {
            // a conferral counted beside a newer counted change of the room (neither in the other's past) is void on the line, and of two
            // tips neither may stand: only a conferral no counted change of the room is concurrent with is a candidate (`seat.py`)
            let g_ = &self.c.g;
            if p.iter().any(|&qi| {
                qi != ci
                    && !g_.in_past(qi, ci)
                    && !g_.in_past(ci, qi)
                    && super::change(self.law, self.row(qi), &room, Some(decl.as_slice()), &|i: &R::Id| {
                        g_.idx(i).map(|x| g_.row(x))
                    })
            }) {
                continue;
            }
            let k = &c.to()[0];
            let accs: Vec<&R> = rows
                .iter()
                .copied()
                .filter(|a| a.seat_kind() == SeatKind::Accept && a.of() == Some(c.id()) && a.signer() == k)
                .collect();
            let acc: Vec<&R::Id> = accs.iter().map(|a| a.id()).collect();
            let signed = c.signer() == k || c.cosigners().contains(k);
            if agents.contains(k) || !members.contains(k) || (!signed && acc.is_empty()) {
                continue;
            }
            // a person's duty seat stands on an acceptance that states `adult` (CC 4.5.4): the election's own row, or a row that answers the conferral; a
            // second signature is none (`seat.py` `_holder_untouched`)
            if self.law.duty_adult == super::AdultLaw::Asked
                && !(if is_election(self.law, c) { c.states_adult() } else { accs.iter().any(|a| a.states_adult()) })
            {
                continue;
            }
            let e = cands.entry(k.clone()).or_default();
            e.insert(c.id());
            e.extend(acc);
        }
        if cands.is_empty() {
            return false;
        }
        let ends: Vec<&R> = rows
            .iter()
            .copied()
            .filter(|r| {
                matches!(r.seat_kind(), SeatKind::Withdraw | SeatKind::Unseat)
                    || r.key_revocation().is_some()
                    || r.landing().is_some()
                    || self.seat_end_landing(r, None)
                    || r.merge()
                    || r.rotates().is_some()
                    || r.record().is_some_and(|x| x.succ_of.is_some())
            })
            .collect();
        if ends.is_empty() {
            return true;
        }
        let named: Vec<(R::Key, BTreeSet<R::Key>)> = self
            .self_founders(p)
            .into_iter()
            .map(|person| {
                let n = self.keys_named_for(p, &person);
                (person, n)
            })
            .collect();
        cands.iter().any(|(k, seating_own)| {
            let mut rel: BTreeSet<&R::Key> = BTreeSet::from([k]);
            for (person, n) in &named {
                if n.contains(k) {
                    rel.extend(n.iter());
                    rel.insert(person);
                }
            }
            let mut seating: BTreeSet<&R::Id> = seating_own.clone();
            seating.extend(rows.iter().filter(|r| r.to().contains(k) && r.scope().is_some_and(roster)).map(|r| r.id()));
            !ends.iter().any(|r| match r.seat_kind() {
                SeatKind::Withdraw => rel.contains(r.signer()) || r.target().is_some_and(|t| seating.contains(t)),
                SeatKind::Unseat => r.to().iter().any(|x| rel.contains(x)) || rel.contains(r.signer()),
                _ => {
                    if let Some(x) = r.key_revocation() {
                        rel.contains(x)
                    } else if let Some((old, new)) = r.rotates() {
                        rel.contains(old) || rel.contains(new)
                    } else if let Some(x) = r.record().and_then(|x| x.succ_of.map(|o| (o, x.key))) {
                        rel.contains(x.0) || rel.contains(x.1)
                    } else {
                        true // a merge, a landing: in doubt
                    }
                }
            })
        })
    }

    /// Room `obj` is LOCKED in the causal past `p` (CC 4.5.13): it has no duty holder there, unless `law.lock` is not read.
    pub(super) fn room_locked(&self, p: &[usize], obj: &ObjOf<R>) -> bool {
        self.law.lock != super::LockLaw::NotRead && self.no_duty_holder(p, obj)
    }

    /// The lock's verdict is kept by the pass, per (the rows of the past, the room), in `MembersAt::locks` (`lock_stops`): the key is the
    /// rows themselves, no digest, and a `MembersAt` serves one reading with one spec.
    ///
    /// The seating rows over `obj` among the rows `p` (a row's concluded causal past): a row that seats a duty holder and counts: a
    /// founding record that names one (its own index), a conferral of a duty its holder accepted (the conferral's own row), and an
    /// election's acceptance that STANDS in `p`. Part 4 supplies the standing; until then no acceptance is one.
    pub(super) fn seating_rows(&self, p: &[usize], obj: &ObjOf<R>) -> Vec<usize> {
        let mut out = Vec::new();
        let Some(gi) = self.community(p, obj) else { return out };
        if !self.id_seats(self.row(gi)).is_empty() {
            out.push(gi);
        }
        let stand = self.standing(p);
        for &q in p {
            let r = self.row(q);
            if r.seat_kind() != SeatKind::Offer || r.obj().as_ref() != Some(obj) || q == gi {
                continue;
            }
            if is_election(self.law, r) {
                if stand.contains(&q) {
                    out.push(q);
                }
                continue;
            }
            let Some(sc) = r.scope() else { continue };
            let decl: Vec<&str> =
                self.row(gi).duties().iter().map(|d| d.as_ref()).filter(|d| !roster_word(d)).collect();
            if self.law.roster_seats.iter().any(|x| x == sc.as_ref()) || !self.law.is_duty(sc.as_ref(), &decl) {
                continue;
            }
            // a deputy's edge seats nobody (CC 4.5.5): no seating row of an election
            if r.under().is_some()
                && matches!(r.conf(), Some(super::Conf::Own | super::Conf::Seat))
                && !super::under_root_get(&|i: &R::Id| self.c.g.idx(i).map(|x| self.row(x)), r)
            {
                continue;
            }
            let said = |k: &R::Key| {
                r.signer() == k
                    || r.cosigners().contains(k)
                    || p.iter().any(|&a| {
                        let ar = self.row(a);
                        ar.seat_kind() == SeatKind::Accept && ar.of() == Some(r.id()) && ar.signer() == k
                    })
            };
            if r.to().iter().any(said) {
                out.push(q);
            }
        }
        out
    }

    /// The acceptances among `p` that stand (the larger set, the landing, the early close): part 4. Until then none.
    pub(super) fn standing(&self, p: &[usize]) -> BTreeSet<usize> {
        self.standing_rows(p, &BTreeSet::new())
    }

    /// The id of `obj`'s election read in the causal past `p` of the row that names it: the room and the latest seating rows (those
    /// in no other seating row's causal past) in order of id; no tips for a room never seated (the roster's genesis). `None` where
    /// `p` holds no community `obj`.
    pub(super) fn election_id(&self, p: &[usize], obj: &ObjOf<R>) -> Option<ElectionId<R::Id, R::Key>> {
        let taken = self.taken(p);
        let p = taken.as_slice();
        self.community(p, obj)?;
        let rows = self.seating_rows(p, obj);
        let g = &self.c.g;
        let mut tips: Vec<R::Id> = rows
            .iter()
            .filter(|&&s| !rows.iter().any(|&t| t != s && g.in_past(s, t)))
            .map(|&s| self.row(s).id().clone())
            .collect();
        tips.sort();
        Some(ElectionId { room: obj.clone(), tips })
    }
}

impl<'c, 'a, R: SeatRow + KeyEndRow, S: CutSpec<R>> Ctx<'c, 'a, R, S> {
    /// Where a locked room's lock comes from (`seat.py` `lock_since`): `None` where the room is not locked in `p`.
    pub(super) fn lock_since(&self, p: &[usize], obj: &ObjOf<R>) -> Option<LockSince<R::Id>> {
        if !self.room_locked(p, obj) {
            return None;
        }
        let ends: Vec<usize> = p
            .iter()
            .copied()
            .filter(|&q| {
                let r = self.row(q);
                matches!(r.seat_kind(), SeatKind::Withdraw | SeatKind::Unseat)
                    || r.key_revocation().is_some()
                    || r.rotates().is_some()
                    || self.seat_end_landing(r, None)
            })
            .collect();
        if ends.is_empty() {
            return Some(LockSince::Founding);
        }
        let g = &self.c.g;
        let mut ids: Vec<R::Id> = ends
            .iter()
            .filter(|&&e| !ends.iter().any(|&f| f != e && g.in_past(e, f)))
            .map(|&e| self.row(e).id().clone())
            .collect();
        ids.sort();
        Some(LockSince::Ends(ids))
    }
}

/// Where a room's lock comes from: the founding seated nobody who holds a duty, or the rows that end a seat and have no other such
/// row after them (the rows to look at, not each a proof that it was the last holder's).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum LockSince<I> {
    /// Nothing in the past ends a seat: locked from the founding.
    Founding,
    /// The latest rows that end a seat, in order of id.
    Ends(Vec<I>),
}

/// What a host asks of one room at some heads of the concluded set `c`: whether it is locked there and since what, and the id its
/// election would have there (a row that names an election names exactly this id).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RoomAnswer<I, K> {
    /// Locked at the heads (`law.lock` read as text, and no duty holder); `None` where the room is no community there.
    pub locked: Option<bool>,
    /// Where the lock comes from; `None` where not locked.
    pub since: Option<LockSince<I>>,
    /// The election's id read at the heads; `None` where the room is no community there.
    pub election: Option<ElectionId<I, K>>,
    /// THE ACCEPTANCES OWED (CC 4.5.4, "The holder's own statement"): for each conferral or election outcome that stands and whose person holder took no duty seat
    /// because no acceptance of theirs states `adult` (`duty_acceptance_adult_unstated`): (the conferral or election row, the duty, the person who must sign). Empty
    /// where nothing is owed (and under `law.duty_adult` not read). The host asks it to raise the request to the person (CIRISServer#1184). Read over every concluded
    /// row of the reader (the seats a head-limited read would show are the host's own question: see `ADOPTING.md`); with heads, only the offers in their past are kept.
    pub owed: Vec<super::Owed<I, K>>,
}

/// Why a room's answer waits: the question names no head, or heads the reader does not hold or holds and has not concluded. A
/// room read over fewer rows than the heads name would miss a seating (and read as locked, or carry the wrong election id), so it is
/// never answered over them.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum RoomWait<I> {
    /// An empty list of heads names no past: there is no answer over nothing. (`None` heads read every concluded row.)
    NoHeads,
    /// Heads not held, or held and not concluded, in order of id; the answer comes when they are.
    Missing(Vec<I>),
}

impl<I> RoomWait<I> {
    /// The wait's token: the crate's own words (the text states a room answer's heads in words only).
    pub fn as_str(&self) -> &'static str {
        match self {
            RoomWait::NoHeads => "no_heads",
            RoomWait::Missing(_) => "missing",
        }
    }
}

/// The host's answer for `room` read in the concluded rows that are, or are in the causal past of, one of `heads` (`None`: every
/// concluded row; `Some(&[])`: [`RoomWait::NoHeads`]). A head that is not held or not concluded is a wait that names it, never an
/// answer over the heads that are.
pub fn room_answer<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    room: &ObjOf<R>,
    heads: Option<&[R::Id]>,
) -> Result<RoomAnswer<R::Id, R::Key>, RoomWait<R::Id>> {
    let memo = MembersAt::<R>::default();
    let none = BTreeSet::new();
    let ctx = Ctx::new(c, law, spec, &memo, &none);
    let hs: Option<Vec<usize>> = match heads {
        None => None,
        Some([]) => return Err(RoomWait::NoHeads),
        Some(h) => {
            let mut missing: Vec<R::Id> =
                h.iter().filter(|i| !c.g.idx(i).is_some_and(|x| c.concluded(x))).cloned().collect();
            if !missing.is_empty() {
                missing.sort();
                missing.dedup();
                return Err(RoomWait::Missing(missing));
            }
            Some(h.iter().filter_map(|i| c.g.idx(i)).collect())
        }
    };
    let p: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&q| hs.as_ref().is_none_or(|h| h.iter().any(|&x| x == q || c.g.in_past(q, x))))
        .collect();
    let election = ctx.election_id(&p, room);
    let in_room = election.is_some();
    let since = ctx.lock_since(&p, room);
    let owed = if in_room {
        let seats = Seats::new(c, law, spec, None);
        seats
            .acceptances_owed(room)
            .into_iter()
            .filter(|o| {
                c.g.idx(&o.row)
                    .is_some_and(|x| hs.as_ref().is_none_or(|h| h.iter().any(|&y| y == x || c.g.in_past(x, y))))
            })
            .collect()
    } else {
        Vec::new()
    };
    Ok(RoomAnswer { locked: in_room.then(|| since.is_some()), since, election, owed })
}

/// An acceptance of the election: a counted offer under the ranked count.
pub(super) fn is_election<R: SeatRow>(law: &SeatLaw, o: &R) -> bool {
    o.seat_kind() == SeatKind::Offer
        && o.conf() == Some(super::Conf::Group)
        && law.policy_of(o.policy().map(|x| x.as_ref())) == Some(super::Policy::Ranked)
}

/// "Each person ranks up to three": a ballot ranking more is void, the whole ballot.
pub const ELECTION_RANKS: usize = 3;

/// One class of a row over a room the lock reads (`seat.py` `LOCK_TABLE`, `LOCK_FAMILY`): whether a row of the class may still
/// conclude while the room is locked, and the family and label of `data/lock_table.tsv` (CC 4.5.13) that say so.
/// `tests/lock_table.rs` holds this table to the file, so the crate cannot drift from it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct LockClass {
    /// The class's name.
    pub class: &'static str,
    /// Whether a row of the class concludes while the room is locked (the file's `free` or `exempt`).
    pub may_conclude: bool,
    /// The family of `data/lock_table.tsv` that rules it, and the label of a `by_act` family's act; none for a class the file does
    /// not name (a counted removal, any other counted act: stopped).
    pub family: Option<(&'static str, Option<&'static str>)>,
}

/// The classes. A class not listed, and a row whose class is not known, is not exempt: nothing unlisted unlocks a room.
pub const LOCK_CLASSES: &[LockClass] = &[
    LockClass { class: "ballot", may_conclude: true, family: Some(("ballot:moderator", None)) },
    LockClass { class: "decline", may_conclude: true, family: Some(("ballot:moderator_decline", None)) },
    LockClass { class: "acceptance", may_conclude: true, family: Some(("ballot:moderator_acceptance", None)) },
    LockClass {
        class: "window_row",
        may_conclude: true,
        family: Some(("window:{state}", Some("the ballot window and a candidate's grace"))),
    },
    LockClass {
        class: "fallback_window",
        may_conclude: true,
        family: Some(("window:{state}", Some("the members' fallback on a report"))),
    },
    LockClass {
        class: "check_window",
        may_conclude: true,
        family: Some(("window:{state}", Some("the members' check on a holder's act"))),
    },
    LockClass {
        class: "seat_end_window",
        may_conclude: true,
        family: Some(("window:{state}", Some("the end a seat's row states"))),
    },
    LockClass {
        class: "other_window",
        may_conclude: false,
        family: Some(("window:{state}", Some("any other window of the room"))),
    },
    LockClass { class: "resignation", may_conclude: true, family: Some(("membership:{stage}", Some("resignation"))) },
    LockClass {
        class: "own_withdrawal",
        may_conclude: true,
        family: Some(("membership:{stage}", Some("withdrawal of one's own row"))),
    },
    LockClass { class: "admit", may_conclude: false, family: Some(("membership:{stage}", Some("proposal"))) },
    LockClass { class: "admit_proposal", may_conclude: false, family: Some(("membership:{stage}", Some("proposal"))) },
    LockClass {
        class: "admit_acceptance",
        may_conclude: false,
        family: Some(("membership:{stage}", Some("acceptance of an admission"))),
    },
    LockClass { class: "report_vote", may_conclude: true, family: Some(("ballot:moderation_action", None)) },
    LockClass { class: "keeps", may_conclude: true, family: Some(("membership:{stage}", Some("keeps"))) },
    LockClass { class: "remove", may_conclude: false, family: None },
    LockClass { class: "duty_confer", may_conclude: false, family: Some(("duty_seat:end", None)) },
    LockClass { class: "duty_end", may_conclude: false, family: Some(("duty_seat:end", None)) },
    LockClass { class: "other_count", may_conclude: false, family: None },
    LockClass { class: "post", may_conclude: false, family: None },
];

/// Whether acceptance `ai` of a moderator election concludes over its own concluded causal past `p` (`CutSpec::election_counts`'s
/// answer, for an adopter whose rows are [`KeyEndRow`]s): `seat.py` `election_count`. `untaken`: the rows the reader's roster does not take.
pub fn election_counts<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    ai: usize,
    p: &[usize],
    untaken: &BTreeSet<R::Id>,
) -> bool {
    let memo = MembersAt::<R>::default();
    let ctx = Ctx::new(c, law, spec, &memo, untaken);
    ctx.election_count(ai, p)
}

/// The acceptances of the election among the concluded rows of `c` less `void` that STAND (`CutSpec::election_stands`'s answer):
/// `seat.py` `election_standing`.
pub fn election_stands<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    void: &BTreeSet<usize>,
    untaken: &BTreeSet<R::Id>,
) -> BTreeSet<usize> {
    let memo = MembersAt::<R>::default();
    let ctx = Ctx::new(c, law, spec, &memo, untaken);
    ctx.standing_over(void)
}

/// Why a room has no election to read ([`election_now`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum NoElection {
    /// The room's founding row is not among the concluded rows, or it founds no community.
    NoCommunity,
    /// The room has a duty holder: nothing to elect.
    NotLocked,
}

impl NoElection {
    /// The reason's token: the crate's own words (CC 4.5.13 states when a room has an election in words only).
    pub fn as_str(&self) -> &'static str {
        match self {
            NoElection::NoCommunity => "no_community",
            NoElection::NotLocked => "not_locked", // CC 4.5.13
        }
    }
}

/// One window of an election ([`ElectionNow::windows`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ElectionWindow<I, K> {
    /// The held row.
    pub held: I,
    /// The candidate whose grace it holds; `None`: the ballot window.
    pub candidate: Option<K>,
    /// The landings that close it, in order of id; empty while it is open.
    pub landings: Vec<I>,
}

/// The election of a room as it stands ([`election_now`]).
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct ElectionNow<I, K> {
    /// The election's id.
    pub id: ElectionId<I, K>,
    /// What the acceptance names as its heads: the newest counted changes over the room.
    pub head: Vec<I>,
    /// Exactly the rows the acceptance counts ([`SeatRow::set`]).
    pub set: Vec<I>,
    /// The other rows it names, so that its own past reads as this one: the seating rows (with a conferral, its acceptance; for a room never
    /// seated, the founding record), the ends of the duty seats that are not in the set, and a landing of the grace of each candidate passed
    /// over. None of them is in the set or among the heads.
    pub cites: Vec<I>,
    /// The persons who may vote and be elected.
    pub electorate: BTreeSet<K>,
    /// Those with one ballot that counts.
    pub voted: BTreeSet<K>,
    /// Those who declined.
    pub declined: BTreeSet<K>,
    /// The least number of ballots.
    pub floor: usize,
    /// Whom the count over [`ElectionNow::set`] elects, the declined and the passed over struck; `None`: nobody yet. PROVISIONAL until there is a
    /// landing or [`ElectionNow::early`]: one more ballot may change it.
    pub winner: Option<K>,
    /// The landings that close the ballot window: the acceptance names one, unless [`ElectionNow::early`].
    pub landings: Vec<I>,
    /// Every person of the electorate has a ballot that counts: the acceptance needs no landing.
    pub early: bool,
    /// The held rows of this election by members of the roster, in order of id.
    pub windows: Vec<ElectionWindow<I, K>>,
    /// The candidates a landing of their grace passes over.
    pub passed: BTreeSet<K>,
}

/// The election of room `obj` AS IT STANDS over the concluded rows of `c`, for a member's node (0.16.2): who has voted, who has won so far, what is
/// missing, and exactly what the winner's acceptance must name. An acceptance signed by [`ElectionNow::winner`], with these heads, this set, these
/// cites and one landing (none where `early`), concludes and stands. It is read alike for every reader. The host counts nothing itself.
/// `seat.py` `election_now`; `check_election_now.py` builds that acceptance in every world of the election's cases.
pub fn election_now<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Result<ElectionNow<R::Id, R::Key>, NoElection> {
    let memo = MembersAt::<R>::default();
    let none = BTreeSet::new();
    let ctx = Ctx::new(c, law, spec, &memo, &none);
    ctx.now(c.cs(), obj)
}

/// Per acceptance of the election, the acceptances over its set of its election, itself among them: one seat, so its holder's
/// withdrawal of any of them ends it (`seat.py` `ender_parts` twins). Keyed by (the room, the election's id, the set).
pub(super) fn twins<R: SeatRow>(c: &Concluded<'_, R>, law: &SeatLaw) -> BTreeMap<usize, Vec<usize>> {
    let el: Vec<usize> = c.cs().iter().copied().filter(|&q| is_election(law, c.g.row(q))).collect();
    let key = |q: usize| {
        let r = c.g.row(q);
        (r.obj(), r.election_id(), r.set().iter().cloned().collect::<BTreeSet<R::Id>>())
    };
    let keys: Vec<_> = el.iter().map(|&q| key(q)).collect();
    el.iter()
        .zip(&keys)
        .map(|(&q, k)| (q, el.iter().zip(&keys).filter(|(_, k2)| *k2 == k).map(|(&x, _)| x).collect()))
        .collect()
}

/// Which rule of the acceptance's view stops it, for a test or a host that explains: the rule and what it read, or `None` where the
/// view holds. `seat.py` `acceptance_view` returns `None` at each of these.
pub fn election_view_stop<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    ai: usize,
    p: &[usize],
) -> Option<ViewStop> {
    let memo = MembersAt::<R>::default();
    let none = BTreeSet::new();
    let ctx = Ctx::new(c, law, spec, &memo, &none);
    ctx.acceptance_view_why(ai, p).err()
}

/// Whether community `obj` is locked over the concluded rows of `c` (`CutSpec::room_locked`'s answer, for an adopter whose rows are
/// [`KeyEndRow`]s): `seat.py` `room_locked`. `untaken`: the rows the reader's roster does not take.
pub fn room_locked_in<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    untaken: &BTreeSet<R::Id>,
) -> bool {
    let memo = MembersAt::<R>::default();
    let ctx = Ctx::new(c, law, spec, &memo, untaken);
    ctx.room_locked(c.cs(), obj)
}

/// The room of a held row or a landing of a window (on a landing through its held row): an election's window is its election id's room
/// ([`SeatRow::election_id`]), a seat's end ([`SeatRow::window_seat`]) the seating row's object. `seat.py` `window_room`.
fn window_room<'a, R: SeatRow + 'a>(p: &crate::layers::Past<'_, 'a, R>, r: &R) -> Option<ObjOf<R>> {
    let held: &R = match r.window_held().and_then(|h| p.get(h)) {
        Some(h) if r.seat_kind() == SeatKind::WindowLanded => h,
        _ => r,
    };
    // the room of an election's window is named by its election: without it the lock finds no room for the row and stops nothing, whatever
    // class the row has (so a wrong class of an election's window went unseen: 0.20.0's planted break `lock_election_window_stopped`)
    if let Some(e) = held.election_id() {
        return Some(e.room);
    }
    held.window_seat().and_then(|s| p.get(s)).and_then(|s| s.obj())
}

/// The class of a `window:held` or `window:landed` row presented as [`SeatKind::WindowHeld`] or [`SeatKind::WindowLanded`]: the election's ballot
/// window and a candidate's grace (it names an election: [`SeatRow::election_id`], on a landing through its held row) are `window_row`, and the end a seat's row (a deputy's edge) states is `seat_end_window`, which
/// the lock lets conclude; any other window of the room is `other_window`, which it stops (CC 4.5.13, the cell `window:{state}` of
/// `data/lock_table.tsv`). The members' fallback on a report is no such row here: its receipt and landing are window rows
/// ([`crate::window::rule`]), which ask [`LOCK_CLASSES`] `other_window` themselves unless they are the fallback's. `seat.py` `window_class`.
fn window_class<'a, R: SeatRow + 'a>(r: &R, get: &dyn Fn(&R::Id) -> Option<&'a R>) -> &'static str {
    // an election's window, or the end a seat's row (a deputy's edge) states: both go on in a locked room (answers 4 and 5 of the Constitution
    // session of 2027-01-01 on CIRISConstitution#338; the model's `window_class`)
    let (election, seat) = if r.seat_kind() == SeatKind::WindowLanded {
        match r.window_held().and_then(get) {
            Some(h) => (h.election_id().is_some(), h.window_seat().is_some()),
            None => (r.election_id().is_some(), false),
        }
    } else {
        (r.election_id().is_some(), r.window_seat().is_some())
    };
    if election {
        "window_row"
    } else if seat {
        "seat_end_window"
    } else {
        "other_window"
    }
}

/// The class (`LOCK_CLASSES`) of row `r` over a room, or `None` for a row that is no act of the room (`seat.py` `lock_class`). `get`
/// finds a row held by id.
pub(super) fn lock_class<'a, R: SeatRow + 'a>(
    law: &SeatLaw,
    r: &R,
    get: &dyn Fn(&R::Id) -> Option<&'a R>,
) -> Option<&'static str> {
    let roster = |sc: &R::Word| law.roster_seats.iter().any(|x| x == sc.as_ref());
    match r.seat_kind() {
        SeatKind::Ballot => Some("ballot"),
        SeatKind::Decline if (r.election_id().is_some() || r.of().is_some()) && r.answers().is_none() => {
            Some("decline")
        }
        SeatKind::WindowHeld | SeatKind::WindowLanded => Some(window_class(r, get)),
        SeatKind::Withdraw => Some(if r.target().is_none() && r.resigns() { "resignation" } else { "own_withdrawal" }),
        SeatKind::Proposal if r.obj().is_some() => Some("admit_proposal"),
        SeatKind::Accept => {
            if r.answers().and_then(get).is_some_and(|p| p.seat_kind() == SeatKind::Proposal) {
                return Some("admit_acceptance");
            }
            let of = r.of().and_then(get);
            of.filter(|o| {
                o.seat_kind() == SeatKind::Offer
                    && o.conf() == Some(super::Conf::Group)
                    && o.scope().is_some_and(roster)
            })
            .map(|_| "admit_acceptance")
        }
        k @ (SeatKind::Offer | SeatKind::Unseat) if r.conf() == Some(super::Conf::Group) => {
            let offer = k == SeatKind::Offer;
            if offer && is_election(law, r) {
                return Some("acceptance");
            }
            match r.scope() {
                Some(sc) if roster(sc) => Some(if offer { "admit" } else { "remove" }),
                Some(sc) if law.is_duty(sc.as_ref(), &[]) => Some(if offer { "duty_confer" } else { "duty_end" }),
                _ => Some("other_count"),
            }
        }
        _ => None,
    }
}

/// Whether the lock stops row `r` (CC 4.5.13: "nobody may post, admit or act"): `r` is a counted act over a locked room that
/// `LOCK_CLASSES` does not exempt, and the room is locked in the rows of `p`, the concluded causal past of `r` (`seat.py`
/// `lock_blocks`). The adopter answers the room's lock by [`CutSpec::room_locked`].
pub(super) fn lock_stops<'a, R: SeatRow + 'a, S: CutSpec<R>>(
    p: &crate::layers::Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
    r: &'a R,
) -> bool {
    if law.lock == super::LockLaw::NotRead {
        return false;
    }
    let get = |i: &R::Id| p.get(i);
    let Some(class) = lock_class(law, r, &get) else { return false };
    lock_stops_class(p, law, spec, cache, r, class)
}

/// [`lock_stops`] for a row whose class the caller names (`LOCK_CLASSES`): a `keeps` row is presented as no kind the lock reads
/// ([`crate::seat::keeps_counts`]), and asks the table for its own class.
pub(super) fn lock_stops_class<'a, R: SeatRow + 'a, S: CutSpec<R>>(
    p: &crate::layers::Past<'_, 'a, R>,
    law: &SeatLaw,
    spec: &S,
    cache: Option<&MembersAt<R>>,
    r: &'a R,
    class: &str,
) -> bool {
    if law.lock == super::LockLaw::NotRead {
        return false;
    }
    if LOCK_CLASSES.iter().find(|c| c.class == class).is_none_or(|c| c.may_conclude) {
        return false;
    }
    let obj = r
        .obj()
        .or_else(|| r.of().or(r.answers()).and_then(|x| p.get(x)).and_then(|o| o.obj()))
        .or_else(|| window_room(p, r));
    let Some(obj) = obj else { return false };
    let own = Obj::Row(r.id().clone());
    // a room whose founding row is not held in the past is no room the lock reads (`obj not in by`)
    let Obj::Row(rid) = &obj else { return false };
    if obj == own || p.get(rid).is_none() {
        return false;
    }
    // the lock's verdict is read in the row's own causal past alone, alike on every node: a reader's line, void and seat ends decide nothing.
    // It is a function of the rows of that past and the room, so the pass keeps it: the rows of one admission (its proposal, the joiner's
    // acceptance, the counted offer) and a row asked again by a recount are read over pasts that differ by few rows, and the same past
    // twice is read once. The key is the TIPS of the past, the rows of it that no other row of it has in its own past, with the room: a few
    // ids, exact, no digest. They determine the past: every row of it is a tip or lies in the past of a tip (the past is finite), and a tip's
    // past is the graph's; so over one graph (a `MembersAt` serves one reading over one graph, and one spec) the same tips are the same
    // past. The handshake rows of an admission (a proposal, and the joiner's answer to it) are left out first: they seat nobody and end no
    // seat, so the proposal, the answer and the offer of one admission share one reading. The rows left still determine the set the same
    // way (each is a tip or in the past of one of the tips of what is left), and the handshake rows that are not in it are the ones the
    // reading may leave out (`tests/vote_memo.rs` holds the pass's answers equal to the unshared ones on every scenario).
    let key = cache.map(|_| {
        let inert =
            |q: &R| q.seat_kind() == SeatKind::Proposal || (q.seat_kind() == SeatKind::Accept && q.answers().is_some());
        let g = p.graph();
        let kept: Vec<usize> = p.ancestors().iter().copied().filter(|&q| !inert(g.row(q))).collect();
        let mut covered = crate::graph::Bits::new(g.len());
        for &b in &kept {
            covered.union(g.ancestors(b));
        }
        let mut tips: Vec<R::Id> = kept.iter().filter(|&&a| !covered.has(a)).map(|&a| g.row(a).id().clone()).collect();
        tips.sort();
        (tips, obj.clone())
    });
    if let (Some(c), Some(k)) = (cache, &key) {
        if let Some(v) = c.locks.borrow().get(k) {
            return *v;
        }
    }
    let sub = concluded_in(p.order(), p.rows());
    let locked = spec.room_locked(&sub, law, &obj, &BTreeSet::new());
    if let (Some(c), Some(k)) = (cache, key) {
        c.locks.borrow_mut().insert(k, locked);
    }
    locked
}

/// Whether an adopter's own [`CutSpec`] answers the election, which it gives through the kernel: the names of the answers it does NOT give
/// like the kernel's, empty where it gives them all. A spec that forgets one gets rooms that can never elect (the defaults fail closed), with
/// no word, so every adopter runs this once over its own spec and a small world of its own rows: `acceptance` (an index of `c`) is an
/// acceptance of the election that concludes and stands, over the room `locked`, which is locked in its past; `open` is a room with a duty
/// holder; `c` is the world concluded under the adopter's own spec, so an acceptance that does not conclude there names `election_counts`.
pub fn election_wiring<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    acceptance: usize,
    locked: &ObjOf<R>,
    open: &ObjOf<R>,
) -> Vec<&'static str> {
    let none = BTreeSet::new();
    let past: Vec<usize> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, acceptance)).collect();
    let mut out = Vec::new();
    if !c.concluded(acceptance)
        || spec.election_counts(c, law, acceptance, &past, &none)
            != election_counts(c, law, spec, acceptance, &past, &none)
    {
        out.push("election_counts");
    }
    if spec.election_stands(c, law, &BTreeSet::new(), &none)
        != Some(election_stands(c, law, spec, &BTreeSet::new(), &none))
    {
        out.push("election_stands");
    }
    if spec.room_locked(c, law, locked, &none) != room_locked_in(c, law, spec, locked, &none)
        || spec.room_locked(c, law, open, &none) != room_locked_in(c, law, spec, open, &none)
    {
        out.push("room_locked");
    }
    out
}

/// [`room_locked_in`] with no shortcut: the seats are read whatever the past holds. A test holds it equal to [`room_locked_in`] (the shortcuts
/// answer "not locked" only where the full reading does); a host has no use for it.
pub fn room_locked_in_full<R: SeatRow + KeyEndRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    untaken: &BTreeSet<R::Id>,
) -> bool {
    let memo = MembersAt::<R>::default();
    let ctx = Ctx::new(c, law, spec, &memo, untaken);
    law.lock != super::LockLaw::NotRead && ctx.no_duty_holder_full(c.cs(), obj)
}
