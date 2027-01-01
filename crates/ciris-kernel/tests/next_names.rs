//! The rows the next change of a device list must name (`seat::next_change_names`), against
//! `models/causal_kernel/check_next_names.py` (fixture `next_names.json`): the list's tips, and every answer through which a
//! change in their past landed that is not itself in their past. A row naming exactly these reads the list as a reader holding
//! everything does. Delivery to the writer of the row only: no count reads it.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{next_change_names, seat_rule, Obj};
use ciris_kernel::window;
use common::*;
use std::collections::BTreeMap;

#[test]
fn the_rows_the_next_change_must_name() {
    let fx = fixture("next_names.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let (want_heads, want_cites): (Vec<String>, Vec<String>) = (case.at("heads").strs(), case.at("cites").strs());
        // a world of counted changes alone concludes by the seat rule: its answers answer changes, not windows
        let windowed = rows.iter().any(|r| r.kind == "open");
        let removing: Vec<String> = case.at("removing").strs();
        let own: Option<String> = case.at("own").opt_s();
        let obj = Obj::Row(case.at("obj").s().to_string());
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
                |p| {
                    let w = if windowed { window::rule(p, &tables, &law, &spec) } else { None };
                    w.unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true))
                },
                None,
            );
            let (h, ct) = next_change_names(&c, &law, &spec, &obj, &removing, own.as_ref());
            let (heads, cites): (Vec<String>, Vec<String>) = (h.into_iter().collect(), ct.into_iter().collect());
            cases += 1;
            if heads != want_heads || cites != want_cites {
                bad += 1;
                eprintln!(
                    "  {}: heads {:?} cites {:?}, expected {:?} {:?}",
                    case.at("name").s(),
                    heads,
                    cites,
                    want_heads,
                    want_cites
                );
            }
        }
    }
    report("the heads and cites the next change must name (check_next_names.py)", cases, bad);
    assert_eq!(bad, 0);
}
