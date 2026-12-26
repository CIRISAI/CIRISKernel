//! Differential: who a founding record stands for and seats (CC 3.1.3.2 "A node gives no acceptance" and "A node at
//! founding"; CC 3.2 "Infrastructure does not vote", Trust + serve and "Who owns a key"). A founding stands only where a
//! person signs it, in any room kind; a key is no person where any key record held of it has an identity type that
//! includes `node` or `agent`; a node's key is seated in no room but an infrastructure community, where the founding seats
//! its listed nodes by the persons' signatures and stands only where every listed person signed. Against
//! `models/causal_kernel/check_key_person.py` (FOUNDING_CASES; fixture `founding.json`), each case read in three arrival
//! orders, the key records held beside the rows given through [`CutSpec::held_records`].

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{seat_rule, Obj, SeatLaw, Seats};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// [`DictCut`] with the key records the reader holds.
struct HeldCut<'a> {
    held: Vec<&'a TRow>,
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
}

#[test]
fn a_founding_stands_only_where_a_person_signs() {
    let fx = fixture("founding.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let held = rows_with_refs(case.at("held").arr(), &refs);
        let spec = HeldCut { held: held.iter().collect() };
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
            let seats = Seats::new(&c, &law, &spec, None);
            for probe in case.at("probes").arr() {
                let want = probe.at("want");
                let got = match probe.at("ask").s() {
                    "c" => J::Bool(c.concluded_id(&probe.at("row").s().to_string())),
                    _ => {
                        let room = Obj::Row(probe.at("room").s().to_string());
                        let who = seats.holders(probe.at("scope").s(), &room, None);
                        J::Arr(sorted_ids(&who).into_iter().map(J::Str).collect())
                    }
                };
                cases += 1;
                if &got != want {
                    bad += 1;
                    eprintln!("  {} (order {order}): got {got:?}, want {want:?}", case.at("name").s());
                }
            }
        }
    }
    report("a founding stands only where a person signs (check_key_person.py FOUNDING_CASES)", cases, bad);
    assert!(cases >= 81);
    assert_eq!(bad, 0);
}
