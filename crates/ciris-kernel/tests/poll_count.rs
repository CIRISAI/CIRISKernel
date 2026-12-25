//! Differential: the count of a choice (`src/poll.rs`) against `models/causal_kernel/poll_count.py` (fixture `poll_count.json`):
//! each case's tally, its winner, the winner from the sum of two parts' tallies in either order, in the orders of the ballots.

mod common;
use ciris_kernel::poll::{add, count, tally, Rule, FLOOR};
use common::*;

#[test]
fn polls() {
    let fx = fixture("poll_count.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let options: Vec<String> = c.at("options").strs();
        let rule = if c.at("rule").s() == "majority" { Rule::Majority } else { Rule::Ranked };
        let ranks = c.at("ranks").i() as usize;
        assert_eq!(c.at("floor").i() as usize, FLOOR);
        let ballots: Vec<(String, Vec<String>)> =
            c.at("ballots").arr().iter().map(|b| (b.arr()[0].s().to_string(), b.arr()[1].strs())).collect();
        let want_t: Vec<(Vec<String>, u64)> =
            c.at("tally").arr().iter().map(|e| (e.arr()[0].strs(), e.arr()[1].i() as u64)).collect();
        let want_w = if c.at("winner").is_null() { None } else { Some(c.at("winner").s().to_string()) };
        for o in orders(&ballots) {
            n += 1;
            let t = tally(&o, &options, rule, ranks);
            let got: Vec<(Vec<String>, u64)> = t.iter().map(|(k, v)| (k.clone(), *v)).collect();
            let mut want = want_t.clone();
            want.sort();
            if got != want || count(&t, &options, rule, FLOOR) != want_w {
                bad += 1;
                eprintln!("poll {:?}: got {:?} / {:?}, expected {:?} / {:?}", ballots, got, count(&t, &options, rule, FLOOR), want, want_w);
            }
        }
        let parts: Vec<_> = c.at("parts").arr().iter().map(|p| {
            p.arr().iter().map(|e| (e.arr()[0].strs(), e.arr()[1].i() as u64)).collect::<std::collections::BTreeMap<_, _>>()
        }).collect();
        let pw = if c.at("parts_winner").is_null() { None } else { Some(c.at("parts_winner").s().to_string()) };
        let both = [parts[0].clone(), parts[1].clone()];
        let rev = [parts[1].clone(), parts[0].clone()];
        n += 2;
        if count(&add(&both), &options, rule, FLOOR) != pw || count(&add(&rev), &options, rule, FLOOR) != pw {
            bad += 1;
            eprintln!("sum of tallies: {:?}", ballots);
        }
    }
    report("poll_count.py: the count of a choice from a tally", n, bad);
    assert_eq!(bad, 0);
}
