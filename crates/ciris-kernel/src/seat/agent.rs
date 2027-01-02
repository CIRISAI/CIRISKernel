//! An agent with several keys (`models/causal_kernel/AGENT_KEYS.md`, K1 to K13; CC 3.3.6 "An agent in several places", "What an added key signs",
//! "How an added key ends"). The reference is `seat.agent_keys_at_row` and `agent_keys.py` (the rules, read over the rows `seat.agent_rows` maps).
//!
//! **One function answers who counts as an agent at a row: [`agent_keys_at_row`].** Its answer is a function of the rows held and nothing else: no
//! clock (the row's own stated instant reads a term), no arrival order. A host that states no add ([`SeatRow::agent_add`]) gets the first key alone,
//! as before. Whose a row of an added key is, is [`agent_counts`]; whether a key is live now, [`agent_live`].
use super::{MachineKind, Obj, SeatKind, SeatLaw, SeatRow};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec;
use alloc::vec::Vec;

/// An owner's add of a further key to an agent (an `identity:occurrence` row that states the class `agent`): the facts a host states of it
/// ([`SeatRow::agent_add`]). The row's signer is the owner (from any live device); its names hold the first key's record, the binding and what the add cites.
#[derive(Clone, Copy, Debug)]
pub struct AgentAdd<'r, K, I> {
    /// The agent it adds to: its identity, named by its first key.
    pub agent: &'r K,
    /// The added key: the occurrence key.
    pub key: &'r K,
    /// The row states the class `agent`.
    pub class_agent: bool,
    /// The added key made its own verified statement over the same payload.
    pub own: bool,
    /// The owner-binding the add names.
    pub binding: &'r I,
    /// The first key record it names in `refs.head`.
    pub head: Option<&'r I>,
    /// The end of the term the add states (`valid_until`), read against the instant a row states.
    pub until: Option<i64>,
}

/// The owner's eviction of an added key (`identity:occurrence_revocation` of the key under the agent): one row, no window.
#[derive(Clone, Copy, Debug)]
pub struct AgentEvict<'r, K, I> {
    /// The agent.
    pub agent: &'r K,
    /// The key it ends.
    pub key: &'r K,
    /// The rows it holds good (`trusted_through`): a row of the key that is one of them, or has one in its past, stands against the eviction.
    pub trusted_through: &'r [I],
}

/// Whose a row signed by a key is (K9).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum AgentCount<K, I> {
    /// It counts as the agent's, the agent named by its first key.
    Agent(K),
    /// It does not count.
    No,
    /// It waits on a row that decides it and is not held. Waiting is never counting.
    Wait(I),
}

enum Kind<K, I> {
    Rec { key: K, says: Option<bool> },
    Bind { agent: K, owner: K, leaf: Option<bool>, cosign: bool, until: Option<i64> },
    Add { agent: K, key: K, class_agent: bool, own: bool, binding: I, head: Option<I>, until: Option<i64> },
    Evict { agent: K, key: K, tt: Vec<I> },
    Unbind { binding: I },
    Revoke { key: K, tt: Vec<I> },
    Other,
}

struct Rd<'a, R: SeatRow> {
    by: BTreeMap<&'a R::Id, &'a R>,
    kind: BTreeMap<&'a R::Id, Kind<R::Key, R::Id>>,
    person: &'a dyn Fn(&R::Key) -> R::Key,
}

/// The one mapping of a row into the reading's vocabulary (`seat.agent_rows`).
fn classify<R: SeatRow>(law: &SeatLaw, q: &R) -> Kind<R::Key, R::Id> {
    if let Some(a) = q.agent_add() {
        return Kind::Add {
            agent: a.agent.clone(),
            key: a.key.clone(),
            class_agent: a.class_agent,
            own: a.own,
            binding: a.binding.clone(),
            head: a.head.cloned(),
            until: a.until,
        };
    }
    if let Some(e) = q.agent_evict() {
        return Kind::Evict { agent: e.agent.clone(), key: e.key.clone(), tt: e.trusted_through.to_vec() };
    }
    if let Some((k, tt)) = q.key_end_through() {
        return Kind::Revoke { key: k.clone(), tt: tt.to_vec() };
    }
    match q.seat_kind() {
        SeatKind::Offer => {
            if let (Some(Obj::Key(agent)), true) = (q.obj(), q.scope().is_some_and(|s| s.as_ref() == "owner")) {
                if let Some(owner) = q.to().first() {
                    let cosign = q.agent_cosigned() || q.signer() == &agent || q.cosigners().contains(&agent);
                    let leaf = q.target_kind().map(|m| m == MachineKind::Agent);
                    return Kind::Bind { agent, owner: owner.clone(), leaf, cosign, until: q.stated_until() };
                }
            }
            match super::word_of(law, q) {
                Some((key, n, a))
                    if q.scope().is_some_and(|s| s.as_ref() == "registered")
                        || matches!(q.obj(), Some(Obj::Row(ref i)) if i == q.id()) =>
                {
                    Kind::Rec {
                        key,
                        says: if a {
                            Some(true)
                        } else if n {
                            Some(false)
                        } else {
                            None
                        },
                    }
                }
                _ => Kind::Other,
            }
        }
        SeatKind::Withdraw => match q.target() {
            Some(t) => Kind::Unbind { binding: t.clone() },
            None => Kind::Other,
        },
        _ => Kind::Other,
    }
}

impl<'a, R: SeatRow> Rd<'a, R> {
    fn new(law: &SeatLaw, rows: &[&'a R], person: &'a dyn Fn(&R::Key) -> R::Key) -> Self {
        let mut by = BTreeMap::new();
        let mut kind = BTreeMap::new();
        for &q in rows {
            by.insert(q.id(), q);
            let mut k = classify(law, q);
            // an unbind names its target beside what it names
            if let Kind::Unbind { .. } = k {
                k = classify(law, q);
            }
            kind.insert(q.id(), k);
        }
        Rd { by, kind, person }
    }
    /// The ids row `i` names; an unbind that names none names its target (`seat.agent_rows`).
    fn names_of(&self, i: &R::Id) -> Vec<&R::Id> {
        let Some(r) = self.by.get(i) else { return Vec::new() };
        match (r.names().is_empty(), self.kind.get(i)) {
            (true, Some(Kind::Unbind { binding })) => {
                self.by.get_key_value(binding).map(|(k, _)| vec![*k]).unwrap_or_default()
            }
            _ => r.names().iter().collect(),
        }
    }
    /// The ids below row `i`, and the least id some row below it names that is not held.
    fn past(&self, i: &R::Id) -> (BTreeSet<&R::Id>, Option<&R::Id>) {
        let mut seen: BTreeSet<&R::Id> = BTreeSet::new();
        let mut need: Option<&R::Id> = None;
        let mut todo: Vec<&R::Id> = self.names_of(i);
        while let Some(j) = todo.pop() {
            if seen.contains(j) {
                continue;
            }
            match self.by.get_key_value(j) {
                None => need = Some(need.map_or(j, |n| n.min(j))),
                Some((jk, _)) => {
                    seen.insert(*jk);
                    todo.extend(self.names_of(jk));
                }
            }
        }
        (seen, need)
    }
    fn under(&self, a: &R::Id, b: &R::Id) -> bool {
        self.past(b).0.contains(a)
    }
    /// The end `e` holds the row `i` good; a virtual row (`None`: a row that names every tip of the rows held) is held good by none.
    fn reaches(&self, e: &R::Id, tt: &[R::Id], i: Option<&R::Id>) -> bool {
        let Some(i) = i else { return false };
        if self.under(i, e) || i == e {
            return true;
        }
        tt.iter().any(|t| t == i || (self.by.contains_key(t) && self.under(i, t)))
    }
    /// The ends of key `k`: its own revocation, or its owner's under a binding of `k` that the row names.
    fn revocations(&self, k: &R::Key) -> Vec<(&R::Id, &[R::Id])> {
        let mut out = Vec::new();
        for (&id, kd) in &self.kind {
            if let Kind::Revoke { key, tt } = kd {
                if key != k {
                    continue;
                }
                let by = self.by[id].signer();
                let owned = self.kind.iter().any(|(&bid, b)| {
                    matches!(b, Kind::Bind { agent, owner, .. } if agent == k && (self.person)(owner) == (self.person)(by)) && self.under(bid, id)
                });
                if by == k || owned {
                    out.push((id, tt.as_slice()));
                }
            }
        }
        out
    }
    fn by_live_key(&self, r: &R::Id, k: &R::Key) -> bool {
        self.revocations(k).iter().all(|(e, tt)| self.reaches(e, tt, Some(r)))
    }
    fn unbinds(&self, b: &R::Id, owner: &R::Key) -> Vec<&'a R::Id> {
        self.kind
            .iter()
            .filter(|(id, k)| {
                matches!(k, Kind::Unbind { binding } if binding == b)
                    && (self.person)(self.by[*id].signer()) == (self.person)(owner)
            })
            .map(|(id, _)| *id)
            .collect()
    }
    fn bind(&self, b: &R::Id) -> Option<(&R::Key, &R::Key, Option<bool>, bool, Option<i64>)> {
        match self.kind.get(b) {
            Some(Kind::Bind { agent, owner, leaf, cosign, until }) => Some((agent, owner, *leaf, *cosign, *until)),
            _ => None,
        }
    }
    fn bind_ok(&self, b: &R::Id) -> bool {
        let Some((agent, _, _, cosign, _)) = self.bind(b) else { return false };
        if !cosign {
            return false;
        }
        if !self.by_live_key(b, agent) {
            return false;
        }
        self.by_live_key(b, self.by[b].signer())
    }
    fn stands_in(&self, b: &R::Id, owner: &R::Key, i: &R::Id) -> bool {
        self.under(b, i) && !self.unbinds(b, owner).iter().any(|e| self.under(e, i))
    }
    /// What the identity is by its own word (K1): `Some(true)` agent, `Some(false)` node, `None` nothing held says.
    fn agent_word(&self, a: &R::Key) -> Option<bool> {
        let mut says: BTreeSet<bool> = BTreeSet::new();
        for (&id, k) in &self.kind {
            match k {
                Kind::Rec { key, says: Some(s) } if key == a && self.by[id].signer() == a => {
                    says.insert(*s);
                }
                Kind::Bind { agent, leaf: Some(l), cosign: true, .. } if agent == a => {
                    says.insert(*l);
                }
                _ => {}
            }
        }
        if says.contains(&true) {
            Some(true)
        } else if says.contains(&false) {
            Some(false)
        } else {
            None
        }
    }
    /// What the row `d` is (K1, K2): an add, no add, or the row it waits on.
    fn add_word(&self, d: &R::Id) -> AddWord<R::Id> {
        let Some(Kind::Add { agent, class_agent, own, binding, head, .. }) = self.kind.get(d) else {
            return AddWord::No;
        };
        if !class_agent {
            return AddWord::No;
        }
        if !own {
            return AddWord::No;
        }
        let dsig = self.by[d].signer();
        let Some((bk, _)) = self.by.get_key_value(binding) else { return AddWord::Wait(binding.clone()) };
        let Some((bagent, bowner, _, bcosign, _)) = self.bind(bk) else { return AddWord::No };
        if bagent != agent || !self.under(bk, d) {
            return AddWord::No;
        }
        if (self.person)(dsig) != (self.person)(bowner) {
            return AddWord::No;
        }
        if !bcosign {
            return AddWord::Wait((*bk).clone());
        }
        let Some(h) = head.as_ref().filter(|h| self.by.contains_key(*h)) else {
            return AddWord::Wait(head.clone().unwrap_or_else(|| d.clone()));
        };
        if !matches!(self.kind.get(h), Some(Kind::Rec { key, .. }) if key == agent) && !self.first_record_of(h, agent) {
            return AddWord::No;
        }
        if self.agent_word(agent) != Some(true) {
            return match self.past(d).1 {
                Some(n) => AddWord::Wait(n.clone()),
                None => AddWord::No,
            };
        }
        // (an end of the binding in the add's own past is no case here: `counts_in` and `agent_live` read every end of the add, the binding's withdrawal among them)
        for (&cid, c) in &self.kind {
            if let Kind::Bind { agent: ca, owner: co, cosign: true, .. } = c {
                if ca == agent && (self.person)(co) != (self.person)(bowner) && self.stands_in(cid, co, d) {
                    return AddWord::No;
                }
            }
        }
        if self.by_live_key(d, dsig) {
            AddWord::Yes
        } else {
            AddWord::No
        }
    }
    fn first_record_of(&self, h: &R::Id, agent: &R::Key) -> bool {
        self.by.get(h).is_some_and(|r| r.signer() == agent) && matches!(self.kind.get(h), Some(Kind::Rec { .. }))
    }
    /// The evictions of the key `d` adds that end `d`: the owner's, and not one `d` has in its past (a new add after it: K6).
    fn evicts(&self, d: &R::Id) -> Vec<(&R::Id, &[R::Id])> {
        let Some(Kind::Add { agent, key, binding, .. }) = self.kind.get(d) else { return Vec::new() };
        let Some((_, owner, _, _, _)) = self.bind(binding) else { return Vec::new() };
        self.kind
            .iter()
            .filter_map(|(&e, k)| match k {
                Kind::Evict { agent: ea, key: ek, tt }
                    if ea == agent
                        && ek == key
                        && (self.person)(self.by[e].signer()) == (self.person)(owner)
                        && !self.under(e, d) =>
                {
                    Some((e, tt.as_slice()))
                }
                _ => None,
            })
            .collect()
    }
    /// The ends of the add `d`: its evictions and its binding's withdrawals, each with what it holds good.
    fn ends(&self, d: &R::Id) -> Vec<(&R::Id, &[R::Id])> {
        let mut out = self.evicts(d);
        if let Some(Kind::Add { binding, .. }) = self.kind.get(d) {
            if let Some((_, owner, _, _, _)) = self.bind(binding) {
                out.extend(self.unbinds(binding, owner).into_iter().map(|e| (e, &[][..])));
            }
        }
        out
    }
    fn add_counts_for(&self, d: &R::Id, x: Option<&R::Id>, _xp: &BTreeSet<&R::Id>, x_at: Option<i64>) -> bool {
        let Some(Kind::Add { key, binding, until: dun, .. }) = self.kind.get(d) else { return false };
        if !self.bind_ok(binding) {
            return false;
        }
        let mut ends = self.ends(d);
        ends.extend(self.revocations(key));
        if !ends.iter().all(|(e, tt)| self.reaches(e, tt, x)) {
            return false;
        }
        let bun = self.bind(binding).and_then(|b| b.4);
        let late = |u: Option<i64>| matches!((u, x_at), (Some(u), Some(a)) if a >= u);
        !(late(*dun) || late(bun))
    }
}

enum AddWord<I> {
    Yes,
    No,
    Wait(I),
}

/// Whose the row `x`, signed by `by` and stating the instant `at`, is (K4 to K9): [`AgentCount::Agent`], [`AgentCount::No`] or the row it waits on. `rows`: the rows held,
/// `x` among them; `person`: the person a key is the device of (the owner signs from any live device), the key itself where it is none. The reference is `seat.agent_counts`.
pub fn agent_counts<R: SeatRow>(
    law: &SeatLaw,
    rows: &[&R],
    x: &R::Id,
    person: &dyn Fn(&R::Key) -> R::Key,
) -> AgentCount<R::Key, R::Id> {
    match rows.iter().find(|q| q.id() == x) {
        Some(q) => counts_as(&Rd::new(law, rows, person), x, q.signer(), q.asserted()),
        None => AgentCount::Wait(x.clone()),
    }
}

fn counts_as<R: SeatRow>(s: &Rd<'_, R>, x: &R::Id, by: &R::Key, at: Option<i64>) -> AgentCount<R::Key, R::Id> {
    let (past, need) = s.past(x);
    counts_in(s, Some(x), past, need, by, at)
}

/// [`counts_as`] for the row `x` (`None`: a virtual row whose past is `past`, naming every tip of the rows held) with its past read.
fn counts_in<'s, R: SeatRow>(
    s: &Rd<'s, R>,
    x: Option<&R::Id>,
    past: BTreeSet<&'s R::Id>,
    need: Option<&R::Id>,
    by: &R::Key,
    at: Option<i64>,
) -> AgentCount<R::Key, R::Id> {
    let mut adds: BTreeMap<&R::Key, Vec<&R::Id>> = BTreeMap::new();
    let mut wait: Option<R::Id> = None;
    let pool: Vec<&R::Id> = past.iter().copied().collect();
    for d in pool {
        if !matches!(s.kind.get(d), Some(Kind::Add { key, .. }) if key == by) {
            continue;
        }
        let Some(Kind::Add { agent, .. }) = s.kind.get(d) else { continue };
        match s.add_word(d) {
            AddWord::Yes => adds.entry(agent).or_default().push(d),
            AddWord::Wait(w) => wait = wait.or(Some(w)),
            AddWord::No => {}
        }
    }
    // an add that ended in the row's own past is not counted (K8)
    let here: Vec<(&R::Key, Vec<&R::Id>)> = adds
        .into_iter()
        .map(|(a, ds)| {
            (a, ds.into_iter().filter(|d| !s.ends(d).iter().any(|(e, _)| past.contains(e))).collect::<Vec<_>>())
        })
        .filter(|(_, ds)| !ds.is_empty())
        .collect();
    if here.len() > 1 {
        return AgentCount::No;
    }
    for (a, ds) in &here {
        if ds.iter().any(|d| s.add_counts_for(d, x, &past, at)) {
            return AgentCount::Agent((*a).clone());
        }
    }
    if let Some(w) = wait {
        return AgentCount::Wait(w);
    }
    match need {
        Some(n) if here.is_empty() => AgentCount::Wait(n.clone()),
        _ => AgentCount::No,
    }
}

/// **THE KEYS THAT COUNT AS AGENT `a` AT THE ROW `rid`**, by the row's own past: its first key, unless an end of it stands against the row, and each added key of
/// it whose add is in the row's past and stands against every end of the add, of the binding it names and of the key; a key added to two agents, both standing
/// there, is neither's. What a deputy's act, a duty seat and a conferred seat's acceptance by `a` ask; with no add among `rows` it is the first key, as before.
/// `rows`: the rows held; `person`: as [`agent_counts`]. The reference is `seat.agent_keys_at_row`.
pub fn agent_keys_at_row<R: SeatRow>(
    law: &SeatLaw,
    rows: &[&R],
    a: &R::Key,
    rid: &R::Id,
    person: &dyn Fn(&R::Key) -> R::Key,
) -> BTreeSet<R::Key> {
    let s = Rd::new(law, rows, person);
    let mut out = BTreeSet::new();
    let Some(r0) = s.by.get(rid) else { return out };
    if s.by_live_key(rid, a) {
        out.insert(a.clone());
    }
    let at = r0.asserted();
    let added: BTreeSet<&R::Key> = s
        .kind
        .values()
        .filter_map(|k| match k {
            Kind::Add { agent, key, .. } if agent == a => Some(key),
            _ => None,
        })
        .collect();
    for key in added {
        if counts_as(&s, rid, key, at) == AgentCount::Agent(a.clone()) {
            out.insert(key.clone());
        }
    }
    out
}

/// The agent whose identity key `k` signs as over `rows`, taken as the row's own past (`own`: their ids; the rest of `rows` are held beside it), and the instant its
/// terms end (`None`: no term; a row that states an instant at or after it is not the agent's): a row of `k` that names every tip of `own` would count as the agent's,
/// or `None`. What a voice reads of an added key. The reference is `seat.agent_of_added`.
pub(crate) fn agent_of_added<R: SeatRow>(
    law: &SeatLaw,
    rows: &[&R],
    own: &BTreeSet<&R::Id>,
    k: &R::Key,
    person: &dyn Fn(&R::Key) -> R::Key,
) -> Option<(R::Key, Option<i64>)> {
    let s = Rd::new(law, rows, person);
    let own_past: BTreeSet<&R::Id> = s.by.keys().copied().filter(|i| own.contains(*i)).collect();
    let AgentCount::Agent(a) = counts_in(&s, None, own_past.clone(), None, k, None) else { return None };
    // the row counts while one of the adds that count for it is in term: the latest end among them
    let mut term: Option<Option<i64>> = None;
    for (&d, kd) in &s.kind {
        let Kind::Add { agent, key, binding, until, .. } = kd else { continue };
        if key != k || agent != &a || !matches!(s.add_word(d), AddWord::Yes) || !own_past.contains(d) {
            continue;
        }
        if s.ends(d).iter().any(|(e, _)| own_past.contains(e)) || !s.add_counts_for(d, None, &own_past, None) {
            continue;
        }
        let t = match (until, s.bind(binding).and_then(|b| b.4)) {
            (Some(x), Some(y)) => Some((*x).min(y)),
            (x, y) => x.or(y),
        };
        term = Some(match (term, t) {
            (None, t) => t,
            (Some(None), _) | (Some(_), None) => None,
            (Some(Some(x)), Some(y)) => Some(x.max(y)),
        });
    }
    Some((a, term.flatten()))
}

/// [`agent_of_added`] for the row `row` itself: the agent whose identity key `k` signs as at that row, read over `rows` (the row's own past, the row, and the rows the
/// reader holds beside it), by the row's own id and its stated instant. An end held beside the row that names it in `trusted_through` reaches it here. The reference is
/// `seat.agent_of_added` with the row judged.
pub(crate) fn agent_of_added_at<R: SeatRow>(
    law: &SeatLaw,
    rows: &[&R],
    row: &R,
    k: &R::Key,
    person: &dyn Fn(&R::Key) -> R::Key,
) -> Option<R::Key> {
    let s = Rd::new(law, rows, person);
    match counts_as(&s, row.id(), k, row.asserted()) {
        AgentCount::Agent(a) => Some(a),
        _ => None,
    }
}

/// The adds of key `k` that stand now (K10): none where two agents hold it; each add no other standing add of its agent has in its past. `now` is the caller's
/// instant: a term that has reached it is over. Only a live key is given content. The reference is `agent_keys.live`.
pub fn agent_live<R: SeatRow>(
    law: &SeatLaw,
    rows: &[&R],
    k: &R::Key,
    now: i64,
    person: &dyn Fn(&R::Key) -> R::Key,
) -> Vec<R::Id> {
    let s = Rd::new(law, rows, person);
    let mut ok: Vec<(&R::Id, &R::Key)> = Vec::new();
    for (&d, kd) in &s.kind {
        let Kind::Add { agent, key, binding, until, .. } = kd else { continue };
        if key != k
            || !matches!(s.add_word(d), AddWord::Yes)
            || !s.bind_ok(binding)
            || !s.ends(d).is_empty()
            || !s.revocations(k).is_empty()
        {
            continue;
        }
        let bun = s.bind(binding).and_then(|b| b.4);
        if until.is_some_and(|u| now >= u) || bun.is_some_and(|u| now >= u) {
            continue;
        }
        ok.push((d, agent));
    }
    if ok.iter().map(|(_, a)| *a).collect::<BTreeSet<_>>().len() > 1 {
        return Vec::new();
    }
    ok.iter()
        .filter(|(d, a)| !ok.iter().any(|(e, b)| b == a && e != d && s.under(d, e)))
        .map(|(d, _)| (*d).clone())
        .collect()
}

/// Whether the first key of `a` is live: no end of it is held.
pub fn agent_first_live<R: SeatRow>(
    law: &SeatLaw,
    rows: &[&R],
    a: &R::Key,
    person: &dyn Fn(&R::Key) -> R::Key,
) -> bool {
    Rd::new(law, rows, person).revocations(a).is_empty()
}

/// The row `a`, signed by a key of an agent's, is the agent `k`'s own: its signer is `k`, or one of the keys that count as `k` at the row ([`agent_keys_at_row`]).
/// What a conferred seat's acceptance by the agent reads (`seat.py`: `carriers`).
pub(crate) fn signs_as_agent<R: SeatRow>(law: &SeatLaw, rows: &[&R], k: &R::Key, a: &R) -> bool {
    a.signer() == k || agent_keys_at_row(law, rows, k, a.id(), &|q: &R::Key| q.clone()).contains(a.signer())
}

/// **AN AGENT'S ROW AND ITS OWNER'S SELF** (`AGENT_KEYS.md` part 3; derived 2027-01-02, CIRISConstitution#338): for the row `rid`, `None` where it is no agent's row or no owner's binding
/// stands in its own past, else `(owner, ended)`: the owner whose binding is in the row's own past and stands there (the owner's withdrawal of it is not in that past), and whether
/// the reader holds an end of that binding. Two owners' bindings standing there: the agent has no owner at the row (CC 2.4.1.1 rule 5). Who a key signs as at the row is
/// [`agent_keys_at_row`]; no second reading. What a host fills [`crate::audience::AudienceRow::agent_owner`] from. The reference is `seat.agent_owner_at_row`.
pub fn agent_owner_at_row<R: SeatRow>(
    law: &SeatLaw,
    rows: &[&R],
    rid: &R::Id,
    person: &dyn Fn(&R::Key) -> R::Key,
) -> Option<(R::Key, bool)> {
    let s = Rd::new(law, rows, person);
    let k = s.by.get(rid)?.signer();
    let agents: BTreeSet<&R::Key> = s
        .kind
        .values()
        .filter_map(|kd| match kd {
            Kind::Bind { agent, .. } if agent == k => Some(agent),
            Kind::Add { agent, key, .. } if key == k => Some(agent),
            _ => None,
        })
        .collect();
    for a in agents {
        if !agent_keys_at_row(law, rows, a, rid, person).contains(k) {
            continue;
        }
        let mut owners: BTreeMap<R::Key, Vec<&R::Id>> = BTreeMap::new();
        for (&bid, kd) in &s.kind {
            let Kind::Bind { agent, owner, .. } = kd else { continue };
            if agent != a
                || !s.bind_ok(bid)
                || !s.under(bid, rid)
                || s.unbinds(bid, owner).iter().any(|e| s.under(e, rid))
            {
                continue;
            }
            owners.entry(person(owner)).or_default().push(bid);
        }
        if owners.len() != 1 {
            return None;
        }
        let bid = *owners.values().next()?.iter().min()?;
        let Some((_, owner, _, _, _)) = s.bind(bid) else { return None };
        return Some((owner.clone(), !s.unbinds(bid, owner).is_empty()));
    }
    None
}
