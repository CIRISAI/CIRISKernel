//! The election as it stands, for a member's node (`seat::election_now`, 0.16.2), against `check_election_now.py`'s worlds: the election's own
//! cases, each with the acceptances it holds and with each of them taken out. The model builds an acceptance from every answer and finds that it
//! seats the winner; here each answer is the model's, with the rows as listed and in reverse.

use crate::common;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::seat::{election_now, NoElection, Obj};
use common::{early_of, fixture, lock_of, report, rows_with_refs, seat_law, DictCut, J};
use std::collections::BTreeMap;

#[test]
fn the_election_as_it_stands() {
    let fx = fixture("election_now.json");
    let mut law = seat_law(&fx);
    let (mut cases, mut bad, mut open, mut won) = (0usize, 0usize, 0usize, 0usize);
    // the worlds with a change void by its own past (CIRISKernel#245): their own report
    let (mut void_cases, mut void_bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        law.lock = lock_of(case);
        law.early_close = early_of(case);
        let name = case.at("name").s();
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let want = case.at("answer");
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            let mut flags: Vec<bool> = case.at("c").arr().iter().map(|x| x.b()).collect();
            if reversed {
                rows.reverse();
                flags.reverse();
            }
            let c = Concluded::with(Graph::new(rows.iter()), Some(flags));
            cases += 1;
            let got = election_now(&c, &law, &DictCut, &Obj::Row("g".to_string()));
            let same = match (&got, want.get("none")) {
                (Err(NoElection::NoCommunity), Some(w)) => w.s() == "no_community",
                (Err(NoElection::NotLocked), Some(w)) => w.s() == "not_locked",
                (Ok(d), None) => {
                    open += 1;
                    won += usize::from(d.winner.is_some());
                    let windows: Vec<(String, Option<String>, Vec<String>)> = want
                        .at("windows")
                        .arr()
                        .iter()
                        .map(|w| (w.arr()[0].s().to_string(), w.arr()[1].opt_s(), w.arr()[2].strs()))
                        .collect();
                    let have: Vec<(String, Option<String>, Vec<String>)> =
                        d.windows.iter().map(|w| (w.held.clone(), w.candidate.clone(), w.landings.clone())).collect();
                    let set = |j: &J| j.str_set();
                    d.id.tips == want.at("tips").strs()
                        && d.head == want.at("head").strs()
                        && d.set == want.at("set").strs()
                        && d.cites == want.at("cites").strs()
                        && d.electorate == set(want.at("electorate"))
                        && d.voted == set(want.at("voted"))
                        && d.declined == set(want.at("declined"))
                        && d.passed == set(want.at("passed"))
                        && d.floor as i64 == want.at("floor").i()
                        && d.winner == want.at("winner").opt_s()
                        && d.landings == want.at("landings").strs()
                        && d.early == want.at("early").b()
                        && have == windows
                }
                _ => false,
            };
            if name.starts_with("void scene") {
                void_cases += 1;
                void_bad += usize::from(!same);
            }
            if !same {
                bad += 1;
                if bad <= 12 {
                    eprintln!("  {name}: {got:?}");
                }
            }
        }
    }
    report("the election as it stands (check_election_now.py)", cases, bad);
    report("the election read over the changes the room's roster takes (check_election_void.py)", void_cases, void_bad);
    assert!(void_cases >= 30, "{void_cases} readings of the worlds with a void change");
    assert_eq!(bad, 0);
    assert!(cases >= 600 && open >= 300 && won >= 200, "{cases} readings, {open} open, {won} with a winner");
}
