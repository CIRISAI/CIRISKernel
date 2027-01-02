//! Who a self roster's removal is owed to (`audience::audiences_owing`, `seat::nodes_ever_of`, `seat::person_keys_ever`),
//! against `models/causal_kernel/check_removal_audience.py` (fixture `removal_audience.json`): the proposal, its held rows
//! and landings, the answers over it and their withdrawals are owed to the key it names, live or not, and to every node a
//! key of the person ever bound; nothing else is. Delivery only: no count reads it.

use crate::common;
use ciris_kernel::audience::{
    audiences_owing, receives, Audience, AudienceRow, History, Joins, PersonsOf, Placed, SeatAct,
};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{live_owner, nodes_ever_of, person_keys, person_keys_ever, seat_rule, Persons};
use ciris_kernel::Wait;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

struct ARow {
    id: String,
    family: String,
    scope: String,
    room: Option<String>,
    signer: String,
    named: Vec<String>,
    names: Vec<String>,
    concluded: bool,
    seat: Option<SeatAct>,
    withdrawal: bool,
    obj: Option<String>,
    to: Vec<String>,
    target: Option<String>,
}

impl AudienceRow for ARow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &str {
        &self.family
    }
    fn scope(&self) -> &str {
        &self.scope
    }
    fn room(&self) -> Option<&String> {
        self.room.as_ref()
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn named(&self) -> &[String] {
        &self.named
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn concluded(&self) -> bool {
        self.concluded
    }
    fn seat_act(&self) -> Option<SeatAct> {
        self.seat
    }
    fn obj(&self) -> Option<&String> {
        self.obj.as_ref()
    }
    fn to(&self) -> &[String] {
        &self.to
    }
    fn removal_target(&self) -> Option<&String> {
        self.target.as_ref()
    }
    fn is_withdrawal(&self) -> bool {
        self.withdrawal
    }
}

fn arow(j: &J) -> ARow {
    let kind = j.get("kind").and_then(|v| v.opt_s());
    ARow {
        id: j.at("id").s().to_string(),
        family: j.at("family").s().to_string(),
        scope: j.at("scope").s().to_string(),
        room: j.get("room").and_then(|v| v.opt_s()),
        signer: j.at("signer").s().to_string(),
        named: j.at("named").strs(),
        names: j.at("names").strs(),
        concluded: j.at("concluded").b(),
        seat: match kind.as_deref() {
            Some("offer") => Some(SeatAct::Offer),
            Some("unseat") => Some(SeatAct::Unseat),
            Some("proposal") => Some(SeatAct::Propose),
            _ => None,
        },
        withdrawal: kind.as_deref() == Some("withdraw"),
        obj: j.get("obj").and_then(|v| v.opt_s()),
        to: j.get("to").map(|v| v.strs()).unwrap_or_default(),
        target: j.get("removal_target").and_then(|v| v.opt_s()),
    }
}

fn aud(a: &Audience<String>) -> Vec<String> {
    match a {
        Audience::Everyone => vec!["everyone".into()],
        Audience::Keys(ks) => ks.iter().cloned().collect(),
    }
}

#[test]
fn a_removal_is_owed_to_who_it_names() {
    let fx = fixture("removal_audience.json");
    let law = law_of(fx.at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let c = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
        let held: Vec<&TRow> = c.cs().iter().map(|&i| c.g.row(i)).collect();
        let pp = Persons::over(&held, &law, &DictCut, None, ciris_kernel::key_end::none());
        let vo = |k: &String| pp.voice(k);
        let pk = |p: &String| person_keys(&c, &law, &DictCut, p, &ciris_kernel::seat::Place::Any);
        let pe = PersonsOf { voice: &vo, keys: &pk };
        // the keys and nodes a person ever had
        for (p, e) in case.at("ever").obj() {
            n += 2;
            let (ks, ns) = (person_keys_ever(&c, &law, &DictCut, p), nodes_ever_of(&c, &law, &DictCut, p));
            if ks != e.at("keys").str_set() || ns != e.at("nodes").str_set() {
                bad += 1;
                eprintln!(
                    "{} ever of {p}: got {ks:?} {ns:?}, want {:?} {:?}",
                    case.at("name").s(),
                    e.at("keys"),
                    e.at("nodes")
                );
            }
        }
        let owed = |r: &ARow| -> BTreeSet<String> {
            let founder = r.obj.as_ref().and_then(|o| c.g.idx(o)).map(|i| c.g.row(i).signer.clone());
            founder.map(|f| nodes_ever_of(&c, &law, &DictCut, &f)).unwrap_or_default()
        };
        let arows: Vec<ARow> = case.at("arows").arr().iter().map(arow).collect();
        let list: Vec<&ARow> = arows.iter().collect();
        let ro = |_: &String| BTreeSet::new();
        let hi = |_: &String| -> Option<History> { None };
        let ah = |_: &String, _: &String| -> Result<BTreeSet<String>, Wait<String>> { Ok(BTreeSet::new()) };
        let got = audiences_owing(&list, &ro, &pe, &Joins { history: &hi, at_head: &ah }, &owed);
        let people: Vec<String> = case.at("people").strs();
        for (i, want) in case.at("answers").obj() {
            n += 1;
            let w = want.arr();
            let (want_aud, want_rec) = (&w[0], w[1].strs());
            let Some(Placed::Placed(_, a)) = got.get(i) else {
                bad += 1;
                eprintln!("{}: {i} not placed: {:?}", case.at("name").s(), got.contains_key(i));
                continue;
            };
            let got_aud = aud(a);
            let ok_aud = match want_aud {
                J::Str(s) => got_aud == vec![s.clone()],
                other => got_aud == other.strs(),
            };
            let rec: Vec<String> = people
                .iter()
                .filter(|x| receives(a, x, &pe, live_owner(&c, &law, &DictCut, x).as_ref()))
                .cloned()
                .collect();
            if !ok_aud || rec != want_rec {
                bad += 1;
                eprintln!(
                    "{}: {i} got {got_aud:?} received by {rec:?}, want {want_aud:?} {want_rec:?}",
                    case.at("name").s()
                );
            }
        }
    }
    report("a removal is owed to the key it names and its nodes (check_removal_audience.py)", n, bad);
    assert_eq!(bad, 0);
}

/// In a room: the roster as it stands no longer holds the removed key; the key the proposal names is owed it all the same.
#[test]
fn a_removal_in_a_room() {
    let fx = fixture("removal_audience.json");
    let room = fx.at("room");
    let roster: BTreeMap<String, BTreeSet<String>> =
        room.at("roster").obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect();
    let heads: BTreeMap<String, BTreeSet<String>> =
        room.at("at_head").obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect();
    let extra = room.at("extra").str_set();
    let vo = |k: &String| Some(k.clone());
    let pk = |p: &String| BTreeSet::from([p.clone()]);
    let pe = PersonsOf { voice: &vo, keys: &pk };
    let ro = |r: &String| roster.get(r).cloned().unwrap_or_default();
    let hi = |_: &String| -> Option<History> { None };
    let ah = |_: &String, i: &String| -> Result<BTreeSet<String>, Wait<String>> {
        Ok(heads.get(i).cloned().unwrap_or_default())
    };
    let arows: Vec<ARow> = room.at("arows").arr().iter().map(arow).collect();
    let list: Vec<&ARow> = arows.iter().collect();
    let got = audiences_owing(&list, &ro, &pe, &Joins { history: &hi, at_head: &ah }, &|_| extra.clone());
    let (mut n, mut bad) = (0usize, 0usize);
    for (i, want) in room.at("answers").obj() {
        n += 1;
        let ok = matches!(got.get(i), Some(Placed::Placed(_, a)) if aud(a) == want.strs());
        if !ok {
            bad += 1;
            eprintln!("room: {i} got {:?}, want {:?}", got.get(i).map(|_| ()), want.strs());
        }
    }
    report("a removal in a room (check_removal_audience.py)", n, bad);
    assert_eq!(bad, 0);
}

/// A withdrawal goes where its target went (CC 2.4.1.1, issue #181; `audience.withdrawn_names`): it may name what its target names, whether the key left
/// the roster before or after it, and the withdrawal of the request is owed to everyone the request is owed to; a target that was refused gives nothing.
#[test]
fn a_withdrawal_goes_where_its_target_went() {
    let fx = fixture("removal_audience.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for w in fx.at("withdrawals").arr() {
        let roster: BTreeMap<String, BTreeSet<String>> =
            w.at("roster").obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect();
        let heads: BTreeMap<String, BTreeSet<String>> =
            w.at("at_head").obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect();
        let extra = w.at("extra").str_set();
        let vo = |k: &String| Some(k.clone());
        let pk = |p: &String| BTreeSet::from([p.clone()]);
        let pe = PersonsOf { voice: &vo, keys: &pk };
        let ro = |r: &String| roster.get(r).cloned().unwrap_or_default();
        let hi = |_: &String| -> Option<History> { None };
        let ah = |_: &String, i: &String| -> Result<BTreeSet<String>, Wait<String>> {
            Ok(heads.get(i).cloned().unwrap_or_default())
        };
        let arows: Vec<ARow> = w.at("arows").arr().iter().map(arow).collect();
        // every order of arrival: the list as given and reversed
        for order in [false, true] {
            let mut list: Vec<&ARow> = arows.iter().collect();
            if order {
                list.reverse();
            }
            let got = audiences_owing(&list, &ro, &pe, &Joins { history: &hi, at_head: &ah }, &|_| extra.clone());
            for (i, want) in w.at("answers").obj() {
                n += 1;
                let want = want.strs();
                let ok = match got.get(i) {
                    Some(Placed::Placed(_, a)) => aud(a) == want,
                    Some(Placed::Refused(r)) => want.len() == 2 && want[0] == "refused" && r.as_str() == want[1],
                    _ => false,
                };
                if !ok {
                    bad += 1;
                    eprintln!("{}: {i} got {:?}, want {:?}", w.at("name").s(), got.get(i).map(|_| ()), want);
                }
            }
        }
    }
    report("a withdrawal goes where its target went (check_removal_audience.py)", n, bad);
    assert_eq!(bad, 0);
}
