//! The pass keeps the lock's verdict (`MembersAt::locks`): `seat::conclude` (one cache for the whole pass) must conclude every row as the
//! model does, on every scenario of `seat.json`, as `seat_rule` row by row (no cache) does. The memo's key leaves out the handshake rows of
//! an admission (a proposal and the joiner's answer); this holds that equal on every world the model has (the lock worlds, the elections, the
//! ordinary rosters), in six arrival orders.

mod common;
use ciris_kernel::layers::{kept, Past};
use ciris_kernel::seat::{conclude, EarlyClose, HoldFacts, Known, LockLaw};
use common::*;
use std::collections::BTreeSet;

#[test]
fn the_passes_memo_changes_no_answer() {
    let fx = fixture("seat.json");
    let base = law_of(fx.at("law"));
    let (mut rows_n, mut bad, mut scen) = (0, 0, 0);
    for (si, sc) in fx.at("scenarios").arr().iter().enumerate() {
        if sc.at("rule").s() != "seat" {
            continue;
        }
        let mut law = base.clone();
        let l = sc.at("law");
        law.lock = if l.at("lock").s() == "not_read" { LockLaw::NotRead } else { LockLaw::AsText };
        law.early_close = if l.at("early_close").s() == "off" { EarlyClose::Off } else { EarlyClose::On };
        if let Some(h) = sc.get("holds") {
            law.holds = h.obj().iter().map(|(k, v)| (k.clone(), v.strs())).collect();
        }
        let f = sc.get("facts");
        let set = |k: &str| match f {
            Some(f) if f.at("facts_stated").b() => Known::Is(f.at(k).str_set()),
            Some(_) => Known::Unknown,
            None => Known::Is(BTreeSet::new()),
        };
        let lapsed = f.map_or_else(BTreeSet::new, |f| {
            f.at("lapsed").arr().iter().map(|t| (t.arr()[0].s().to_string(), t.arr()[1].s().to_string(), t.arr()[2].s().to_string())).collect()
        });
        let spec = FactsCut(HoldFacts { minor: set("minor"), no_root: set("no_root"), lapsed });
        let refs = sc.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(sc.at("rows").arr(), &refs);
        let want_ids = sc.at("a").at("kept").strs();
        let want: Vec<bool> = sc.at("a").at("c").arr().iter().map(|x| x.b()).collect();
        scen += 1;
        for order in orders(&rows) {
            let c = conclude(kept(&order, |_| true), &law, &spec, &|_: &Past<'_, '_, TRow>| true, None);
            for (id, w) in want_ids.iter().zip(&want) {
                let Some(i) = c.g.idx(id) else { continue };
                rows_n += 1;
                if c.concluded(i) != *w {
                    bad += 1;
                    eprintln!("scenario {si} row {id}: concluded {} in one pass (want {w})", c.concluded(i));
                }
            }
        }
    }
    eprintln!("vote_memo: {scen} scenarios, {rows_n} row answers, {bad} differ");
    report("the pass's memo of the lock against the model's rows concluded", rows_n, bad);
    assert_eq!(bad, 0);
}
