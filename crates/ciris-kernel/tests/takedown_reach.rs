//! Differential: which rows a takedown notice reaches and what its basis requires (`withdraws::takedowns`, `seat::basis_requires`, `seat::BASES`), against
//! `models/causal_kernel/check_takedown_reach.py` (fixture `takedown_reach.json`), rows concluded as the model concluded them, in both orders.

use crate::common;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::moderation::LiftFacts;
use ciris_kernel::seat::{basis_requires, Requires, BASES, IMMEDIATE_BASES, WITHHOLD_BASES};
use ciris_kernel::withdraws::takedowns;
use ciris_kernel::Row;
use common::*;
use std::collections::BTreeMap;

fn requires_word(r: Requires) -> (String, i64) {
    match r {
        Requires::DestroyOnReceipt => ("destroy".to_string(), 0),
        Requires::WithholdThenDelete { secs } => ("withhold".to_string(), secs),
        _ => ("unknown".to_string(), 0),
    }
}

#[test]
fn a_takedown_reaches_the_rows_that_commit_to_its_bytes() {
    let fx = fixture("takedown_reach.json");
    let law = law_of(fx.at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        for reversed in [false, true] {
            let refs: BTreeMap<String, String> =
                case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let got: Vec<(String, (String, i64), Vec<String>)> =
                takedowns(&c, &law, &DictCut, &case.at("row").s().to_string(), None, &|_: &String| {
                    None::<LiftFacts<String, i64>>
                })
                .into_iter()
                .map(|t| (t.id, requires_word(t.requires), t.cut))
                .collect();
            let want: Vec<(String, (String, i64), Vec<String>)> = case
                .at("want")
                .arr()
                .iter()
                .map(|w| {
                    let rq = w.at("requires").arr();
                    let secs = if rq.len() > 1 { rq[1].i() } else { 0 };
                    (w.at("id").s().to_string(), (rq[0].s().to_string(), secs), w.at("cut").strs())
                })
                .collect();
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report("what a takedown notice reaches (check_takedown_reach.py)", n, bad);
    assert_eq!(bad, 0);
}

/// The two halves of the table of bases are the table's: no second list of what each basis requires.
#[test]
fn the_table_of_bases_is_one() {
    for (b, w) in BASES {
        let want = match w {
            None => Requires::DestroyOnReceipt,
            Some(secs) => Requires::WithholdThenDelete { secs },
        };
        assert_eq!(basis_requires(Some(b)), want, "{b}");
        assert_eq!(IMMEDIATE_BASES.contains(&b), w.is_none(), "{b}");
        assert_eq!(WITHHOLD_BASES.contains(&b), w.is_some(), "{b}");
    }
    assert_eq!(IMMEDIATE_BASES.len() + WITHHOLD_BASES.len(), BASES.len());
    assert_eq!(basis_requires(Some("legal_order")), Requires::Unknown);
    assert_eq!(basis_requires(None), Requires::Unknown);
    report("the table of bases (check_takedown_reach.py)", BASES.len(), 0);
}
