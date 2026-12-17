//! Differential: a finished decision read over persons (`window::outcome`), against
//! `models/causal_kernel/check_window_person.py` (fixture `window_person.json`). The END of a voter's key is read at the
//! past of the row its voice is on; the LINK from a device to its person is read from every row held; a removal the row
//! does not have in its past takes no voice from it.

mod common;
use ciris_kernel::cut::Cut;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::seat_rule;
use ciris_kernel::window::{self, Outcome};
use common::*;
use std::collections::BTreeMap;

#[test]
fn a_removed_device_keeps_the_voice_it_had() {
    let fx = fixture("window_person.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let want = case.at("want").s().to_string();
        for order in 0..4usize {
            let mut rs = rows.clone();
            match order {
                1 => rs.reverse(),
                2 => {
                    let n = rs.len() / 3;
                    rs.rotate_left(n)
                }
                3 => {
                    let n = rs.len() / 3;
                    rs.rotate_right(n)
                }
                _ => {}
            }
            let c = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
                None,
            );
            let cut = Cut::new(&c, &spec);
            let i = c.g.idx(&case.at("opener").s().to_string()).expect("the opener");
            let got = match window::outcome(&c, i, &tables, &law, &spec, &|j| cut.counts(j)) {
                Outcome::None => "none".to_string(),
                Outcome::Open => "open".to_string(),
                Outcome::Contested => "contested".to_string(),
                Outcome::Landed(s) => s,
            };
            cases += 1;
            let ok = match want.strip_prefix("!").or(want.strip_prefix("not ")) {
                Some(not) => got != not,
                None => got == want,
            };
            if !ok {
                bad += 1;
                eprintln!("  {}: got {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("a finished decision over persons (check_window_person.py)", cases, bad);
    assert_eq!(bad, 0);
}
