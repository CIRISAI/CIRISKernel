//! Differential: the policy cell `counted.target_voice` of `self_roster_evict` (CC 3.3.6.4), against
//! `models/causal_kernel/check_target_assent.py` (fixture `target_assent.json`), each case stating its cell. `no` reads as
//! it always did; `assent`: the key an eviction names is in the base and its assent counts as one voice, its objection
//! counts for nothing and an objection it withdrew is no answer. Also the proposer's withdrawal of its own proposal:
//! an approval with it in its past approves nothing, a count met before it or beside it stands, and with it held and
//! no count met the proposal is refused. The quorum path's standing, the window twin's outcome under the table the cell
//! gives, and a person's live keys, the rows as listed and in reverse.

use crate::common;
use ciris_kernel::cut::Cut;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{person_keys, quorum_standing, seat_rule, Quorum};
use ciris_kernel::window::{self, Outcome};
use common::*;
use std::collections::BTreeMap;

#[test]
fn the_cell_target_voice_is_read_by_both_twins() {
    let fx = fixture("target_assent.json");
    let law = law_of(fx.at("law"));
    let landed = windows_of(fx.at("windows"));
    let landed_tables = |w: &String| landed.get(w).cloned();
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let cell = case.at("cell").s().to_string();
        let spec = CellCut(cell == "assent");
        let kind = case.at("kind").s().to_string();
        let row = case.at("row").s().to_string();
        let own = windows_of(fx.at("tables").at(&cell));
        let own_tables = |w: &String| own.get(w).cloned();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let (got, want): (String, String) = match kind.as_str() {
                "standing" => {
                    let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &spec, &|_| true), None);
                    let got = match c.g.idx(&row) {
                        Some(i) if c.concluded(i) => match quorum_standing(&c, &law, &spec, None, i) {
                            Quorum::Landed => "landed",
                            Quorum::Refused => "refused",
                            Quorum::Open => "open",
                            Quorum::NoChange => "nochange",
                        },
                        _ => "unconcluded",
                    };
                    (got.to_string(), case.at("want").s().to_string())
                }
                "window" => {
                    let c = conclude(
                        kept(&rs, |_| true),
                        |p| {
                            window::rule(p, &own_tables, &law, &spec)
                                .unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true))
                        },
                        None,
                    );
                    let cut = Cut::new(&c, &spec);
                    let got = match c.g.idx(&row) {
                        None => "none".to_string(),
                        Some(i) => match window::outcome(&c, i, &own_tables, &law, &spec, &|j| cut.counts(j)) {
                            Outcome::None => "none".to_string(),
                            Outcome::Open => "open".to_string(),
                            Outcome::Contested => "contested".to_string(),
                            Outcome::Landed(s) => s,
                        },
                    };
                    (got, case.at("want").s().to_string())
                }
                "keys" => {
                    let c = conclude(
                        kept(&rs, |_| true),
                        |p| {
                            window::rule(p, &landed_tables, &law, &spec)
                                .unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true))
                        },
                        None,
                    );
                    let got: Vec<String> =
                        person_keys(&c, &law, &spec, &row, &ciris_kernel::seat::Place::Any).into_iter().collect();
                    (format!("{got:?}"), format!("{:?}", case.at("want").strs()))
                }
                other => panic!("unknown kind {other}"),
            };
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {} [{cell}] {kind}: got {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("the policy cell target_voice (check_target_assent.py)", cases, bad);
    assert!(cases > 0);
    assert_eq!(bad, 0);
}
