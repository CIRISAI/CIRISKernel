//! Differential: any live device acts for its person, and a removed one does not (R1, R3, R3a of PERSONS_AND_DEVICES.md).
//! Against `models/causal_kernel/check_acts_by_person.py` (fixture `acts_person.json`), each case with the acts naming the rows
//! that seat the devices and again naming none of them, in three arrival orders, the rows concluded with the device links the
//! reader holds (`seat::Links`), as an adapter reads them.

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{act_in_force, seat_rule, withdrawal_by_author, Links, Obj, SeatLaw, Seats};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// [`DictCut`] with links: an adapter's wrapper, which stores the links it is given for as long as it lives.
struct Linked<'a> {
    links: Option<&'a Links<'a, TRow>>,
}

impl CutSpec<TRow> for Linked<'_> {
    type Slot = J;
    type Say = J;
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
    fn links(&self) -> Option<&Links<'_, TRow>> {
        self.links
    }
}

#[test]
fn any_live_device_acts_for_its_person() {
    let fx = fixture("acts_person.json");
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
            let member = |who: &str, room: &str| {
                Seats::new(&c, &law, &spec, None).holders("member", &Obj::Row(room.to_string()), None).contains(who)
            };
            if case.at("query").s() == "by_author" {
                // [the seat rule concludes the withdrawal, it is its author's over the rows held]
                let got = [c.g.idx(&row).is_some_and(|i| c.concluded(i)), withdrawal_by_author(&c, &law, &spec, &row)];
                let want: Vec<bool> = case.at("want").arr().iter().map(|v| v.b()).collect();
                cases += 1;
                if got[..] != want[..] {
                    bad += 1;
                    eprintln!("  {} (order {order}): crate {got:?}, want {want:?}", case.at("name").s());
                }
                continue;
            }
            let got = match case.at("query").s() {
                "concl" => c.g.idx(&row).is_some_and(|i| c.concluded(i)),
                "force" => act_in_force(&c, &law, &spec, &row, None),
                "seated" => member("z", "gc"),
                "seated_p1" | "seated_p1_seat" => member("p1", "gcz"),
                "mod_p1" => Seats::new(&c, &law, &spec, None)
                    .holders("moderate", &Obj::Row("gd".to_string()), None)
                    .contains("p1"),
                "seated_gcz_z" => member("z", "gcz"),
                "left_p1" => !member("p1", "gc"),
                q => panic!("unknown query {q}"),
            };
            cases += 1;
            if got != case.at("want").b() {
                bad += 1;
                eprintln!("  {} (order {order}): crate {got}", case.at("name").s());
            }
        }
    }
    println!("acts by person: {cases} readings, {bad} disagreements");
    assert!(cases > 200);
    assert_eq!(bad, 0);
}
