//! The moderator election's acceptance concludes over its own causal past (`seat::election_counts`), against every scenario of fixture
//! `seat.json` that states its standing (the generator's election, early-close and lock worlds): the rows that conclude, in six arrival
//! orders. A scenario with an acceptance that STANDS is the standing's (part 4) where the stub changes the answer: counted apart.
//! `SEAT_FIXTURE=<path>` reads another dump of the same shape (a scratch file of `seat_cases()`).

mod common;
use ciris_kernel::layers::{conclude, kept, Past};
use ciris_kernel::seat::{seat_rule, HoldFacts, Known, LockLaw, EarlyClose};
use common::*;
use std::collections::BTreeSet;

fn load() -> J {
    match std::env::var("SEAT_FIXTURE") {
        Ok(p) => parse(&std::fs::read_to_string(&p).unwrap_or_else(|e| panic!("{p}: {e}"))),
        Err(_) => fixture("seat.json"),
    }
}

#[test]
fn election_counts_by_model() {
    let fx = load();
    let base = law_of(fx.at("law"));
    let (mut scen, mut rows_n, mut bad, mut standing_scen, mut alike, mut alike_bad) = (0, 0, 0, 0, 0, 0);
    for (si, sc) in fx.at("scenarios").arr().iter().enumerate() {
        let (Some(f), Some(stand)) = (sc.get("facts"), sc.get("standing")) else { continue };
        if sc.at("rule").s() != "seat" {
            continue;
        }
        let mut law = base.clone();
        law.lock = if sc.at("law").at("lock").s() == "not_read" { LockLaw::NotRead } else { LockLaw::AsText };
        law.early_close = if sc.at("law").at("early_close").s() == "off" { EarlyClose::Off } else { EarlyClose::On };
        let set = |k: &str| -> Known<BTreeSet<String>> {
            if f.at("facts_stated").b() { Known::Is(f.at(k).str_set()) } else { Known::Unknown }
        };
        let facts: HoldFacts<String, String> = HoldFacts {
            minor: set("minor"),
            no_root: set("no_root"),
            lapsed: f.at("lapsed").arr().iter().map(|t| (t.arr()[0].s().to_string(), t.arr()[1].s().to_string(), t.arr()[2].s().to_string())).collect(),
        };
        let spec = FactsCut(facts);
        let refs = sc.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(sc.at("rows").arr(), &refs);
        let want_ids = sc.at("a").at("kept").strs();
        let want_c: Vec<bool> = sc.at("a").at("c").arr().iter().map(|x| x.b()).collect();
        let has_standing = !stand.arr().is_empty();
        scen += 1;
        standing_scen += usize::from(has_standing);
        // alike on every node (CC 4.5.13, "One result on every node"): an acceptance concludes, and a proposal or an acceptance of an
        // admission is stopped or not, for every reader as for a reader with no line (`for_reader`'s rows)
        {
            let c = conclude(kept(&rows, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &spec, &|_| true), None);
            let readers: BTreeSet<String> = rows.iter().map(|r| r.signer.clone()).collect();
            for k in &readers {
                let (rc, _) = ciris_kernel::seat::for_reader(&c, &law, &spec, Some(k));
                for i in 0..c.g.len() {
                    let r = c.g.row(i);
                    let alike_row = r.policy.as_deref() == Some("moderator_election") || matches!(r.kind.as_str(), "proposal") || (r.kind == "accept" && r.answers.is_some());
                    if alike_row {
                        alike += 1;
                        if rc.concluded(i) != c.concluded(i) {
                            alike_bad += 1;
                            eprintln!("scenario {si} reader {k} row {}: concluded {} for the reader, {} for none", r.id, rc.concluded(i), c.concluded(i));
                        }
                    }
                }
            }
        }
        for order in orders(&rows) {
            let c = conclude(kept(&order, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &spec, &|_| true), None);
            for (id, want) in want_ids.iter().zip(&want_c) {
                let Some(i) = c.g.idx(id) else { continue };
                rows_n += 1;
                if c.concluded(i) != *want {
                    bad += 1;
                    let why = if c.concluded(i) { String::new() } else { let past: Vec<usize> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, i)).collect(); format!(" stop {:?}", ciris_kernel::seat::election_view_stop(&c, &law, &spec, i, &past)) };
                    eprintln!("scenario {si} row {id}{why}: concluded {} (want {want}){}", c.concluded(i), if has_standing { " [a standing acceptance]" } else { "" });
                }
            }
        }
    }
    eprintln!("election_counts: {scen} scenarios ({standing_scen} with a standing acceptance), {rows_n} row answers, {bad} disagreements");
    eprintln!("alike for every reader: {alike} row readings, {alike_bad} differ");
    report("the moderator election's acceptances against check_election.py and check_election_close.py", rows_n, bad);
    report("the election and the lock read alike for every reader", alike, alike_bad);
    assert_eq!(alike_bad, 0);
    assert_eq!(bad, 0);
}
