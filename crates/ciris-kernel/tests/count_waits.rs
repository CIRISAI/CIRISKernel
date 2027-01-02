//! Differential: the held answers a report's undefended reading waits for (`seat::waits_for`, `seat::report_outcome`; CIRISKernel#250, CC 4.5.13 at rc27) against
//! `models/causal_kernel/check_count_waits.py` (fixture `count_waits.json`), in both orders of the rows.

use crate::common::*;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::moderation::ReportState;
use ciris_kernel::seat::{report_outcome, waits_for, Outcome};
use ciris_kernel::Row;

#[test]
fn the_held_answers_a_report_waits_for() {
    let fx = fixture("count_waits.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            let mut waiting = rows_with_refs(case.at("waiting").arr(), &refs);
            if reversed {
                rows.reverse();
                waiting.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let held: Vec<&TRow> = waiting.iter().collect();
            let got = waits_for(&c, &law, &DictCut, &case.at("report").s().to_string(), &held);
            let want: Vec<String> = case.at("waits").strs();
            let state = match case.at("today").s() {
                "removed" => ReportState::Removed,
                "gated" => ReportState::Gated,
                _ => ReportState::Keep,
            };
            let out = report_outcome(state, &got);
            let want_out = if case.at("now").s() == "no_outcome" {
                Outcome::NoOutcome(want.clone())
            } else {
                Outcome::State(state)
            };
            n += 1;
            if got != want || out != want_out {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {got:?} {out:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("the held answers a report waits for (check_count_waits.py)", n, bad);
    assert!(n > 0);
    assert_eq!(bad, 0);
}

/// The guard: the undefended reading is named in `moderation.rs` (where `ReportState::Removed` is given) and in `seat.rs` (`waits_for`, `report_outcome`) and nowhere else, so no
/// other code reads a report as undefended without asking the function. A new file that says "undefended" must be added here beside a call of `seat::report_outcome`.
#[test]
fn no_other_code_reads_undefended_without_the_function() {
    let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let mut named = Vec::new();
    let mut stack = vec![dir];
    while let Some(d) = stack.pop() {
        for e in std::fs::read_dir(d).unwrap() {
            let p = e.unwrap().path();
            if p.is_dir() {
                stack.push(p);
            } else if p.extension().is_some_and(|x| x == "rs")
                && std::fs::read_to_string(&p).unwrap().contains("undefended")
            {
                named.push(p.file_name().unwrap().to_string_lossy().to_string());
            }
        }
    }
    named.sort();
    assert_eq!(named, vec!["moderation.rs".to_string(), "seat.rs".to_string()]);
}
