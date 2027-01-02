//! Differential: the typed answer for a row asked as an act (`seat::act_answer`, #251) against `models/causal_kernel/check_act_in_force.py`
//! (fixture `moderation.json`, `act_answers`), in both orders of the rows; and `seat::act_in_force` keeps what it said.

use crate::common::*;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::seat::{act_answer, act_in_force, ActAnswer};
use ciris_kernel::Row;

#[test]
fn a_row_asked_as_an_act() {
    let fx = fixture("moderation.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("act_answers").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let row = case.at("row").s().to_string();
            let got = act_answer(&c, &law, &DictCut, &row, None);
            let forced = act_in_force(&c, &law, &DictCut, &row, None);
            n += 1;
            if got.as_str() != case.at("want").s() || forced != case.at("in_force").b() {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {} / {forced}", case.at("name").s(), got.as_str());
            }
        }
    }
    report("a row asked as an act (check_act_in_force.py)", n, bad);
    assert!(n > 0);
    assert_eq!(bad, 0);
    assert_eq!(ActAnswer::NotAnAct.as_str(), "not_an_act");
}
