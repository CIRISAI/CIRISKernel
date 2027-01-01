//! Differential: what counts as the target's silence in a lone path removal (CC 3.3.6.4), against
//! `models/causal_kernel/check_lone_silence.py` (fixture `lone_silence.json`): the held row cites the rows of the target
//! it holds (`refs.also.cites`, `WindowRow::cites`), the newest is the reference, and a row of the target is a sign of
//! life only if its instant is later, or it has the proposal in its past. The window's outcome under recount, the rows
//! as listed and in reverse.

use crate::common;
use ciris_kernel::cut::Cut;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::seat_rule;
use ciris_kernel::window::{self, Outcome};
use common::*;
use std::collections::BTreeMap;

#[test]
fn a_target_is_silent_past_the_row_the_held_row_cites() {
    let fx = fixture("lone_silence.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("window_cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let want = case.at("outcome").s().to_string();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
                None,
            );
            let cut = Cut::new(&c, &spec);
            let got = match c.g.idx(&case.at("opener").s().to_string()) {
                None => "none".to_string(),
                Some(i) => match window::outcome(&c, i, &tables, &law, &spec, &|j| cut.counts(j)) {
                    Outcome::None => "none".to_string(),
                    Outcome::Open => "open".to_string(),
                    Outcome::Contested => "contested".to_string(),
                    Outcome::Landed(s) => s,
                },
            };
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: got {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("the target's silence past the cited row (check_lone_silence.py)", cases, bad);
    assert_eq!(bad, 0);
}
