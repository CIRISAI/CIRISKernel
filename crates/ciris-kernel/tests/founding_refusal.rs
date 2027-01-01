//! Differential: a community's founding record refused whole or standing (CC 4.5.4 "What the five lines give"). A record
//! that names a holder that did not sign it, names none where several persons sign, or leaves a declared duty unheld, is
//! refused (`seat::founding_reading`), and so is a later version of a record that carries `duty_holders`; an entry that names
//! a node's key, or an agent's key whose owner did not sign, concludes nothing for that entry only. Against
//! `models/causal_kernel/check_duty_seats.py` (FOUNDING_CASES and HELD_CASES; fixture `founding_refusal.json`): the record's
//! past is the rows it names. A key record that the reader holds beside them is not handed in, and changes nothing.

use crate::common;
use ciris_kernel::seat::{founding_reading, FoundingReading};
use ciris_kernel::Row;
use common::*;
use std::collections::BTreeMap;

#[test]
fn a_founding_record_is_refused_whole_or_stands() {
    let fx = fixture("founding_refusal.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let id = case.at("record").s().to_string();
        let g = rows.iter().find(|r| *r.id() == id).expect("the record");
        // its past: the rows it names
        let past: Vec<&TRow> = rows.iter().filter(|q| g.names().contains(q.id())).collect();
        let got = match founding_reading(&law, &DictCut, &past, g) {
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
