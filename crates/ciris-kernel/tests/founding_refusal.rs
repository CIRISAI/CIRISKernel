//! Differential: a community's founding record refused whole or standing (CC 4.5.4 "What the five lines give"). A record
//! that names a holder that did not sign it, names none where several persons sign, or leaves a declared duty unheld, is
//! refused (`seat::founding_reading`), and so is a later version of a record that carries `duty_holders`; an entry that names
//! a node's key, or an agent's key whose owner did not sign, concludes nothing for that entry only. Against
//! `models/causal_kernel/check_duty_seats.py` (FOUNDING_CASES and HELD_CASES; fixture `founding_refusal.json`): the record's
//! past is the rows it names, the key records the reader holds beside them given through [`CutSpec::held_records`].

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::Concluded;
use ciris_kernel::seat::{founding_reading, FoundingReading, SeatLaw};
use ciris_kernel::Row;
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
fn a_founding_record_is_refused_whole_or_stands() {
    let fx = fixture("founding_refusal.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let held = rows_with_refs(case.at("held").arr(), &refs);
        let spec = HeldCut { held: held.iter().collect() };
        let id = case.at("record").s().to_string();
        let g = rows.iter().find(|r| *r.id() == id).expect("the record");
        // its past: the rows it names
        let past: Vec<&TRow> = rows.iter().filter(|q| g.names().contains(q.id())).collect();
        let got = match founding_reading(&law, &spec, &past, g) {
            FoundingReading::Stands => "stands",
            FoundingReading::StandsNoModerator => "stands_no_moderator",
            FoundingReading::Refused(why) => why.token(),
        };
        cases += 1;
        if got != case.at("want").s() {
            bad += 1;
            eprintln!("  {}: got {got}, want {}", case.at("name").s(), case.at("want").s());
        }
    }
    report("a founding record refused whole or standing (check_duty_seats.py FOUNDING_CASES, HELD_CASES)", cases, bad);
    assert!(cases >= 29);
    assert_eq!(bad, 0);
}
