//! A duty seat that names a further key of a person's list is that person's seat (CC 4.5.4, "A seat that names a further key of a person's list"),
//! replayed from `models/causal_kernel/check_duty_seat_device.py` (fixture `duty_seat_device.json`): the person's lone takedown, withhold, slashing
//! and removal of an agent's key, signed by the first key or by a device of the list, concludes and is in force as from a seat that names the first
//! key; an eviction in the seat row's own past, or a first record of the key's own there, makes the name the key's own. Every case in three
//! arrival orders of its rows, concluded with the device links the reader holds, as an adapter reads them. Each ask is the kernel's own: a row
//! concludes, a lone act is in force (`seat::act_in_force`, the function a host asks).

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{act_in_force, name_for, seat_rule, Links, Name, SeatLaw};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// [`DictCut`] with links: an adapter's wrapper, which stores the links it is given for as long as it lives.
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
    fn links(&self) -> Option<&Links<'_, TRow>> {
        self.links
    }
}

#[test]
fn a_duty_seat_that_names_a_device_is_the_persons() {
    let fx = fixture("duty_seat_device.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let row = case.at("row").s().to_string();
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
            let none = Linked { links: None };
            let first = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &none, &|_| true), None);
            let links = Links::of(&first);
            let spec = Linked { links: Some(&links) };
            let c =
                conclude(kept(&rs, |_| true), |p| links.rule(p, true, |p| seat_rule(p, &law, &spec, &|_| true)), None);
            let got = match case.at("query").s() {
                "concl" => c.g.idx(&row).is_some_and(|i| c.concluded(i)),
                "force" => act_in_force(&c, &law, &spec, &row, None),
                q => panic!("unknown query {q}"),
            };
            cases += 1;
            if got != case.at("want").b() {
                bad += 1;
                eprintln!(
                    "  {} [{}] (order {order}): crate {got}, model {}",
                    case.at("name").s(),
                    case.at("query").s(),
                    case.at("want").b()
                );
            }
        }
    }
    report("a duty seat that names a person's device (check_duty_seat_device.py)", cases, bad);
    println!("duty seat that names a device: {cases} readings, {bad} disagreements");
    assert!(cases > 200);
    assert_eq!(bad, 0);
}

/// What a producer writes for a key (`seat::name_for`), against `seat.name_for` of the model: a first key, a further key, a key on no list, a key taken off its list, a key on two
/// lists, and a change held and not yet decided.
#[test]
fn a_producer_names_a_person_by_the_first_key_of_their_list() {
    let fx = fixture("duty_seat_device.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("names").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let undecided: BTreeSet<String> = case.at("undecided").strs().into_iter().collect();
        let key = case.at("key").s().to_string();
        let want = case.at("want").arr();
        let want = match want[0].s() {
            "named" => Name::Named(want[1].s().to_string()),
            "wait" => Name::Wait,
            _ => Name::CannotSay,
        };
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
            let spec = DictCut;
            let c = conclude(
                kept(&rs, |_| true),
                |p| {
                    if undecided.contains(&p.row().id) {
                        false
                    } else {
                        seat_rule(p, &law, &spec, &|_| true)
                    }
                },
                None,
            );
            let got = name_for(&c, &law, &spec, &key);
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {} (order {order}): crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report("what a producer writes for a key (check_duty_seat_device.py)", cases, bad);
    assert!(cases >= 21);
    assert_eq!(bad, 0);
}
