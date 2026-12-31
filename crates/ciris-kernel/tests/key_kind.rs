//! Differential: a key's kind across its records (CC 8.3.4; CC 2.6.1.7, CC 3.2 "Who owns a key"). A key that any row it signed itself types
//! `node` or `agent` (a key record, or an owner-binding stating a machine's `target_kind`) is a machine's whatever other record of it says, in
//! any order; the PERSON a genesis key names is typed only where the typing row stands against the key's ends. Against
//! `models/causal_kernel/check_key_kind.py` (fixture `key_kind.json`), each case read in three arrival orders, the rows the reader holds beside them
//! given through [`CutSpec::held_records`].

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::key_end::{conclude_rule, ended, live, EndRule};
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{
    agent_keys, founding_reading, is_machine_key, is_machine_person, live_owner, needs_middle_pass, person_keys,
    room_locked_in, seat_rule, stands, FoundingReading, Links, Obj, SeatLaw, Seats, NODE,
};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// [`DictCut`] with the key records the reader holds, and the links of a pass where a case is read with the passes.
struct HeldCut<'a> {
    held: Vec<&'a TRow>,
    links: Option<&'a Links<'a, TRow>>,
}

impl CutSpec<TRow> for HeldCut<'_> {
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
    fn held_records(&self) -> &[&TRow] {
        &self.held
    }
    fn links(&self) -> Option<&Links<'_, TRow>> {
        self.links
    }
}

/// The answers of a name case's probes over the concluded set `c`, read with `spec` as a host reads them.
fn name_answers(c: &Concluded<'_, TRow>, law: &SeatLaw, spec: &HeldCut<'_>, probes: &[J]) -> Vec<J> {
    let seats = Seats::new(c, law, spec, None);
    let keys = |ks: BTreeSet<String>| J::Arr(ks.into_iter().map(J::Str).collect());
    probes
        .iter()
        .map(|probe| {
            let key = probe.at("key").s().to_string();
            match probe.at("ask").s() {
                "stands" => J::Bool(c.g.idx(&key).is_some_and(|i| stands(c, law, spec, i))),
                "roster" => keys(seats.roster(&Obj::Row(key))),
                "locked" => J::Bool(room_locked_in(c, law, spec, &Obj::Row(key), &BTreeSet::new())),
                "founders" => keys(seats.holders("founder", &Obj::Row(key), None)),
                "nodes" => keys(seats.holders(NODE, &Obj::Row(key), None)),
                // the host's reading of a founding record, over the record's own past (the rows of the pass before are in `spec`)
                "reading" => {
                    let i = c.g.idx(&key).expect("the record");
                    let past: Vec<&TRow> =
                        c.cs().iter().copied().filter(|&q| q == i || c.g.in_past(q, i)).map(|q| c.g.row(q)).collect();
                    let word = match founding_reading(law, spec, &past, c.g.row(i)) {
                        FoundingReading::Stands => "stands",
                        FoundingReading::StandsNoModerator => "stands_no_moderator",
                        FoundingReading::Refused(_) => "refused",
                    };
                    J::Str(word.to_string())
                }
                _ => keys(seats.holders("moderate", &Obj::Row(key), None)),
            }
        })
        .collect()
}

/// A name case read as a host reads it: the first pass; the MIDDLE pass where [`needs_middle_pass`] says so (`middle`: whether the
/// host makes it at all); the linked pass over that. The answers of the case's probes.
fn name_passes(rs: &[TRow], held: &[TRow], law: &SeatLaw, probes: &[J], middle: bool) -> Vec<J> {
    let spec = HeldCut { held: held.iter().collect(), links: None };
    let p0 = conclude(kept(rs, |_| true), |p| seat_rule(p, law, &spec, &|_| true), None);
    let p1;
    let base = if middle && needs_middle_pass(&p0, law, &spec) {
        let mid = Links::ends_only(&p0);
        let sm = HeldCut { held: held.iter().collect(), links: Some(&mid) };
        p1 = conclude(kept(rs, |_| true), |p| mid.rule(p, true, |p| seat_rule(p, law, &sm, &|_| true)), None);
        &p1
    } else {
        &p0
    };
    let links = Links::of(base);
    let sl = HeldCut { held: held.iter().collect(), links: Some(&links) };
    let c = conclude(kept(rs, |_| true), |p| links.rule(p, true, |p| seat_rule(p, law, &sl, &|_| true)), None);
    name_answers(&c, law, &sl, probes)
}

#[test]
fn a_keys_kind_across_its_records() {
    let fx = fixture("key_kind.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let held = rows_with_refs(case.at("held").arr(), &refs);
        let spec = HeldCut { held: held.iter().collect(), links: None };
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
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &spec, &|_| true), None);
            for probe in case.at("probes").arr() {
                let key = probe.at("key").s().to_string();
                let got = match probe.at("ask").s() {
                    "key" => J::Bool(is_machine_key(&c, &law, &spec, &key)),
                    "agent" => J::Bool(agent_keys(&c, &law, &spec).contains(&key)),
                    "person" => J::Bool(is_machine_person(&c, &law, &spec, &key)),
                    // a key on another key's list (check_key_kind.py LIST_CASES): whether a counted row stands, and a person's keys
                    "stands" => J::Bool(c.g.idx(&key).is_some_and(|i| stands(&c, &law, &spec, i))),
                    "keys" => J::Arr(person_keys(&c, &law, &spec, &key).into_iter().map(J::Str).collect()),
                    _ => live_owner(&c, &law, &spec, &key).map_or(J::Null, J::Str),
                };
                cases += 1;
                if &got != probe.at("want") {
                    bad += 1;
                    eprintln!(
                        "  {} (order {order}), {} {key}: got {got:?}, want {:?}",
                        case.at("name").s(),
                        probe.at("ask").s(),
                        probe.at("want")
                    );
                }
            }
        }
    }
    // the NAME of a person or a voice in a room (check_key_kind.py NAME_CASES; `KEY_KIND.md` 3g): a record that a first key signs of
    // itself after it was taken off its list takes nothing from the person: not the seat, not the place in a count, not the duty, not
    // the room. A case marked `passes` is read as a host reads it; `without_middle` states what a host that leaves the middle pass
    // out reads, and those answers are wrong
    let mut wrong_without = 0usize;
    for case in fx.at("names").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let held = rows_with_refs(case.at("held").arr(), &refs);
        let probes = case.at("probes").arr();
        let want: Vec<J> = probes.iter().map(|p| p.at("want").clone()).collect();
        let passes = case.at("passes") == &J::Bool(true);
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
            let got = if passes {
                name_passes(&rs, &held, &law, probes, true)
            } else {
                let spec = HeldCut { held: held.iter().collect(), links: None };
                let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &spec, &|_| true), None);
                name_answers(&c, &law, &spec, probes)
            };
            cases += probes.len();
            if got != want {
                bad += 1;
                eprintln!("  {} (order {order}): got {got:?}, want {want:?}", case.at("name").s());
            }
            if let Some(two) = case.get("without_middle") {
                let two: Vec<J> = two.arr().iter().map(|p| p.at("want").clone()).collect();
                let got2 = name_passes(&rs, &held, &law, probes, false);
                cases += probes.len();
                wrong_without += 1;
                if got2 != two || got2 == want {
                    bad += 1;
                    eprintln!("  {} (order {order}), two passes: got {got2:?}, the model {two:?}", case.at("name").s());
                }
            }
        }
    }
    assert!(wrong_without >= 6, "no case where two passes answer wrong");
    // for its term: a machine's key's later `user` or `accord_holder` record states no end and gives it no term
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
    report("a key's kind across its records (check_key_kind.py)", cases, bad);
    assert!(cases >= 100);
    assert_eq!(bad, 0);
}
