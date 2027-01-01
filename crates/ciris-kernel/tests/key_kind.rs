//! Differential: a key's kind, by its place (`models/causal_kernel/KEY_KIND.md`; the Constitution's reading of 2026-12-30 on CC 8.3.4 "A
//! key's kind across its records", CC 2.4.1.1, CC 2.6.1.7 and CC 3.2 "Who owns a key"). A key is a machine's IN A PLACE where the row
//! that gives it that place is its own word that it is a machine's, or has that word in its past. A word that the placing row neither
//! is nor has in its past changes nothing there, whenever it is held or named later; no end of a key is read for its kind, and no
//! record that is only held. Against `models/causal_kernel/check_key_kind.py` (fixture `key_kind.json`): what a key's word is; each
//! place case in three arrival orders, in one pass, with the device links of a first pass, and with the pass a host of 0.17.0 made
//! between the two (which changes nothing); and the term of a key.

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::key_end::{conclude_rule, ended, live, EndRule};
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{
    agent_keys, founding_reading, kinds_at, kinds_at_in, machine_seated_in, needs_middle_pass, person_keys,
    room_locked_in, seat_rule, stands, word_of, FoundingReading, Links, Obj, SeatLaw, Seats, NODE,
};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// [`DictCut`] with the device links of a pass, where a case is read with the passes. No record that is only held is given: none is
/// read for a key's kind.
struct Linked<'a> {
    links: Option<&'a Links<'a, TRow>>,
}

impl CutSpec<TRow> for Linked<'_> {
    type Slot = J;
    type Say = J;
    common::elect_hooks!();
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn landing_stands(&self, c: &Concluded<'_, TRow>, law: &SeatLaw, l: usize, counts: &dyn Fn(usize) -> bool) -> bool {
        DictCut.landing_stands(c, law, l, counts)
    }
    fn family_lone_stands(
        &self,
        c: &Concluded<'_, TRow>,
        law: &SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::LoneMemo<String>,
        counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        DictCut.family_lone_stands(c, law, l, memo, counts)
    }
    fn rejects(&self, r: &TRow) -> Vec<String> {
        DictCut.rejects(r)
    }
    fn is_voice_for(&self, cosign: &TRow, cut: &TRow) -> bool {
        DictCut.is_voice_for(cosign, cut)
    }
    fn links(&self) -> Option<&Links<'_, TRow>> {
        self.links
    }
}

/// The kinds `(node, agent)` as the fixture writes them: the names, sorted.
fn kinds_j(k: (bool, bool)) -> J {
    let mut out = Vec::new();
    if k.1 {
        out.push(J::Str("agent".to_string()));
    }
    if k.0 {
        out.push(J::Str("node".to_string()));
    }
    J::Arr(out)
}

/// The answers of a case's probes over the concluded set `c`, read with `spec` as a host reads them.
fn answers(c: &Concluded<'_, TRow>, law: &SeatLaw, spec: &Linked<'_>, probes: &[J]) -> Vec<J> {
    let seats = Seats::new(c, law, spec, None);
    let keys = |ks: BTreeSet<String>| J::Arr(ks.into_iter().map(J::Str).collect());
    probes
        .iter()
        .map(|probe| {
            let ask = probe.at("ask").s();
            if ask == "seated" {
                // asked of (the room, the key), over every row concluded: whether a row has seated the key there as a machine
                let rk = probe.at("key").arr();
                let (room, key) = (rk[0].s().to_string(), rk[1].s().to_string());
                let concluded: Vec<&TRow> = c.cs().iter().map(|&i| c.g.row(i)).collect();
                return J::Bool(machine_seated_in(&concluded, law, spec, &Obj::Row(room), &key));
            }
            if ask == "kinds" {
                // asked of (the row that gives the place, the key)
                let rk = probe.at("key").arr();
                let (row, key) = (rk[0].s().to_string(), rk[1].s().to_string());
                let got = kinds_at(c, law, &row, &key);
                // the same from the rows alone, as a host reads it that states a seating row's scope itself
                let concluded: Vec<&TRow> = c.cs().iter().map(|&i| c.g.row(i)).collect();
                assert_eq!(
                    kinds_at_in(law, concluded.iter().copied(), &row, &key),
                    got,
                    "kinds_at_in at {row} for {key}"
                );
                return kinds_j(got);
            }
            let key = probe.at("key").s().to_string();
            match ask {
                "stands" => J::Bool(c.g.idx(&key).is_some_and(|i| stands(c, law, spec, i))),
                "keys" => J::Arr(person_keys(c, law, spec, &key).into_iter().map(J::Str).collect()),
                "roster" => keys(seats.roster(&Obj::Row(key))),
                "holders" => keys(seats.holders("moderate", &Obj::Row(key), None)),
                "founders" => keys(seats.holders("founder", &Obj::Row(key), None)),
                "nodes" => keys(seats.holders(NODE, &Obj::Row(key), None)),
                // the members whose seat is an agent's place: on the roster, in no count
                "placed" => keys(seats.placed("member", &Obj::Row(key), true)),
                "locked" => J::Bool(room_locked_in(c, law, spec, &Obj::Row(key), &BTreeSet::new())),
                // the host's reading of a founding record, over the record's own past and nothing beside it
                "reading" => {
                    let i = c.g.idx(&key).expect("the record");
                    let past: Vec<&TRow> =
                        c.cs().iter().copied().filter(|&q| c.g.in_past(q, i)).map(|q| c.g.row(q)).collect();
                    let word = match founding_reading(law, spec, &past, c.g.row(i)) {
                        FoundingReading::Stands => "stands",
                        FoundingReading::StandsNoModerator => "stands_no_moderator",
                        FoundingReading::Refused(_) => "refused",
                    };
                    J::Str(word.to_string())
                }
                "owner" => seats.owner(&key).map_or(J::Null, J::Str),
                // what a host fills the `agent` fact of a withdrawal's target from: a key with an `agent` word or an `agent` seat anywhere.
                // It is no seat's kind
                "agent" => J::Bool(agent_keys(c, law, spec).contains(&key)),
                other => panic!("an ask this test does not read: {other}"),
            }
        })
        .collect()
}

/// A case read in one pass.
fn one_pass(rs: &[TRow], law: &SeatLaw, probes: &[J]) -> Vec<J> {
    let spec = Linked { links: None };
    let c = conclude(kept(rs, |_| true), |p| seat_rule(p, law, &spec, &|_| true), None);
    assert!(!needs_middle_pass(&c, law, &spec), "no reading asks for a pass between the two");
    answers(&c, law, &spec, probes)
}

/// A case read as a host reads it, with the device links of a first pass. `middle`: with the pass a host of 0.17.0 made between the
/// two ([`Links::ends_only`], kept for one release), which must change nothing.
fn with_passes(rs: &[TRow], law: &SeatLaw, probes: &[J], middle: bool) -> Vec<J> {
    let spec = Linked { links: None };
    let p0 = conclude(kept(rs, |_| true), |p| seat_rule(p, law, &spec, &|_| true), None);
    let p1;
    let base = if middle {
        let mid = Links::ends_only(&p0);
        let sm = Linked { links: Some(&mid) };
        p1 = conclude(kept(rs, |_| true), |p| mid.rule(p, true, |p| seat_rule(p, law, &sm, &|_| true)), None);
        assert_eq!(p1.cs(), p0.cs(), "the pass between the two concludes what the first concluded");
        &p1
    } else {
        &p0
    };
    let links = Links::of(base);
    let sl = Linked { links: Some(&links) };
    let c = conclude(kept(rs, |_| true), |p| links.rule(p, true, |p| seat_rule(p, law, &sl, &|_| true)), None);
    answers(&c, law, &sl, probes)
}

#[test]
fn a_keys_kind_by_its_place() {
    let fx = fixture("key_kind.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    // what a key's own word is (check_key_kind.py WORD_CASES)
    for case in fx.at("words").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let row = rows.iter().find(|r| r.id == case.at("row").s()).expect("the row");
        let got = match word_of(&law, row) {
            None => J::Null,
            Some((k, node, agent)) => J::Obj(
                [("key".to_string(), J::Str(k)), ("kinds".to_string(), kinds_j((node, agent)))].into_iter().collect(),
            ),
        };
        cases += 1;
        if &got != case.at("want") {
            bad += 1;
            eprintln!("  word: {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    }
    // a key in its places (PLACE_CASES)
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let probes = case.at("probes").arr();
        let want: Vec<J> = probes.iter().map(|p| p.at("want").clone()).collect();
        for order in 0..3usize {
            let mut rs = rows.clone();
            match order {
                1 => rs.reverse(),
                2 => {
                    let n = rs.len() / 2;
                    rs.rotate_left(n)
                }
                _ => {}
            }
            for (how, got) in [
                ("one pass", one_pass(&rs, &law, probes)),
                ("with the passes", with_passes(&rs, &law, probes, false)),
                ("with the pass of 0.17.0 between", with_passes(&rs, &law, probes, true)),
            ] {
                cases += probes.len();
                if got != want {
                    bad += 1;
                    eprintln!("  {} (order {order}, {how}): got {got:?}, want {want:?}", case.at("name").s());
                }
            }
        }
    }
    // for its term: a `user` or `accord_holder` record with the key's own machine record in its own past states no end and gives it
    // no term; any other record covers as its bytes say
    for case in fx.at("terms").arr() {
        let mut rows = rows_of(case.at("rows").arr());
        for r in rows.iter_mut() {
            r.end = match r.fs("typ").unwrap_or("") {
                "user" | "accord_holder" => EndRule::Forbidden,
                "node" | "agent" => EndRule::Required,
                _ => EndRule::Optional,
            };
        }
        let key = case.at("key").s().to_string();
        for _ in 0..2 {
            rows.reverse();
            let c = conclude(kept(&rows, |_| true), conclude_rule, None);
            for w in case.at("want").arr() {
                let now = w.arr()[0].i();
                let got = (live(&c, &key, now), ended(&c, &key, now));
                cases += 1;
                if got != (w.arr()[1].b(), w.arr()[2].b()) {
                    bad += 1;
                    eprintln!("  {}: (live, ended) at {now}: got {got:?}", case.at("name").s());
                }
            }
        }
    }
    report("a key's kind, by its place (check_key_kind.py)", cases, bad);
    assert!(cases >= 400);
    assert_eq!(bad, 0);
}
