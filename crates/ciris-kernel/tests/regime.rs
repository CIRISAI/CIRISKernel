//! Differential (kernel 0.13.0): the regime of a tip (CC 2.7.8, "The protocol and policy in force at a head": the roster version's
//! `consensus_protocol`, `consensus_protocol_entrenched`, `policy` and, for a room, `membership`, compared by equality) against
//! `models/causal_kernel/check_regime.py` (fixture `regime.json`): the roster read at a row that names the tips, `seat::members_at_row`.
//! Tips that differ wait at their common members; a member the host does not read ([`Fact::Unread`]) is equal to nothing but itself, so two
//! versions that leave it unread wait; two tips under one version are equal with nothing read. Every case in six arrival orders.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{members_at_row, Obj};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

fn roster(
    law: &ciris_kernel::seat::SeatLaw,
    js: &[J],
    refs: &BTreeMap<String, String>,
    room: &str,
    at: &str,
) -> Vec<BTreeSet<String>> {
    let base = rows_with_refs(js, refs);
    orders(&base)
        .into_iter()
        .map(|rows| {
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            members_at_row(&c, law, &DictCut, &at.to_string(), &Obj::Row(room.to_string()))
                .unwrap_or_else(|w| panic!("waits on {}", w.0))
        })
        .collect()
}

#[test]
fn tips_are_compared_by_the_four_members() {
    let fx = fixture("regime.json");
    let law = law_of(fx.at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let want: BTreeSet<String> = case.at("want").strs().into_iter().collect();
        for got in roster(&law, case.at("rows").arr(), &refs_of(case), case.at("room").s(), case.at("at").s()) {
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report("the regime of a tip (check_regime.py)", n, bad);
    assert_eq!(bad, 0);
}

// A host that reads none of the three members (the trait's defaults, [`Fact::Unread`]): every record row lists all three as unread. Tips
// under different record versions then wait at their common members, and tips under one version still fold.
#[test]
fn a_host_that_reads_none_of_them_waits_between_versions_and_folds_within_one() {
    let fx = fixture("regime.json");
    let law = law_of(fx.at("law"));
    let (mut waited, mut folded) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        // the cases that put two tips under different versions, and the one that puts two under one
        let different = name == "a change that restates every member as stated: the tips fold"
            || name == "a change that restates nothing the founding states: the tips fold";
        let same = name == "membership not read, both tips under that one version: the tips fold"
            || name == "policy not read, both tips under that one version: the tips fold";
        if !different && !same {
            continue;
        }
        let mut js: Vec<J> = case.at("rows").arr().to_vec();
        for r in js.iter_mut() {
            if let J::Obj(m) = r {
                if m.contains_key("consensus_protocol") {
                    m.remove("record_policy");
                    m.remove("membership");
                    m.remove("consensus_protocol_entrenched");
                    m.insert(
                        "unread".into(),
                        J::Arr(["entrenched", "policy", "membership"].map(|x| J::Str(x.into())).to_vec()),
                    );
                }
            }
        }
        let all: BTreeSet<String> = case.at("want").strs().into_iter().collect();
        for got in roster(&law, &js, &refs_of(case), case.at("room").s(), case.at("at").s()) {
            if different {
                // the tips wait: the members common to them, which lack the key the admission tip adds
                assert!(got.len() < all.len() && got.is_subset(&all), "{name}: read {got:?}");
                waited += 1;
            } else {
                assert_eq!(got, all, "{name}");
                folded += 1;
            }
        }
    }
    assert!(waited > 0 && folded > 0, "the cases were not found");
    report("a host that reads none of the regime members (check_regime.py)", waited + folded, 0);
}
