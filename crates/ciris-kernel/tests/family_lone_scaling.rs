//! A chain of lone admissions costs what its rows cost, not a multiple for each one before it: the judgment of a landing reads
//! the past of that landing, in which every earlier landing is judged in its turn, and so does every member list read at a head.
//!
//! One family, `n` persons admitted one after the other by the window, each proposal naming the head before it; and the same
//! with every person removed again by the family's count. The question is the answer for the last proposal and the members of the
//! family. The work is counted (how often a row is asked whether it is a landing), the same on every machine: a reading that judges a
//! landing once per view (`seat::LoneMemo`, shared by every build below the first) grows about 12 times from 4 persons to 8; one that
//! starts again at any nested reading grows at least 3 times for each person, 81 times.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{seat_rule, Obj, SeatLaw, Seats};
use ciris_kernel::window::{self, LoneAdmission, WindowSpec};
use common::*;
use std::collections::BTreeMap;
use std::time::Instant;

/// The most the work may grow for four more persons.
const GROWTH: u64 = 40;

fn chain(n: usize, hex: &str, removed: bool) -> Vec<String> {
    let obj = format!("[-16,\"{hex}\"]");
    let mut rows = vec![format!(
        "{{\"conf\":\"self\",\"consensus_protocol\":\"majority\",\"cosigners\":[\"X\"],\"duty_holders\":[[\"founder\",[\"A\"]]],\
         \"family\":\"offer\",\"family_key_id\":\"FK\",\"group_kind\":\"family\",\"id\":\"g\",\"kind\":\"offer\",\"names\":[],\
         \"obj\":{obj},\"on\":[[\"seat\",\"A\",\"member\",\"g\"],[\"seat\",\"X\",\"member\",\"g\"]],\"scope\":\"member\",\
         \"signer\":\"A\",\"to\":[\"A\",\"X\"]}}"
    )];
    let mut prev = "g".to_string();
    for i in 0..n {
        let (p, a, h, l, k) = (format!("p{i}"), format!("a{i}"), format!("h{i}"), format!("l{i}"), format!("K{i}"));
        rows.push(format!(
            "{{\"asserted_at\":0,\"expires_at\":1728000,\"family\":\"proposal\",\"head\":[\"{prev}\"],\"id\":\"{p}\",\
             \"kind\":\"proposal\",\"names\":[\"{prev}\"],\"obj\":{obj},\"role\":null,\"signer\":\"A\",\"to\":[\"{k}\"]}}"
        ));
        rows.push(format!(
            "{{\"answers\":\"{p}\",\"family\":\"accept\",\"id\":\"{a}\",\"kind\":\"accept\",\"names\":[\"{p}\"],\"obj\":{obj},\
             \"of\":null,\"on\":[[\"seat\",\"{k}\",\"member\",\"g\"]],\"role\":null,\"scope\":\"member\",\"signer\":\"{k}\"}}"
        ));
        rows.push(format!(
            "{{\"asserted_at\":0,\"at\":0,\"family\":\"receipt\",\"id\":\"{h}\",\"kind\":\"receipt\",\"names\":[\"{p}\"],\
             \"of\":\"{p}\",\"signer\":\"A\"}}"
        ));
        rows.push(format!(
            "{{\"asserted_at\":259200,\"at\":259200,\"cuts\":[[\"win\",\"{p}\"]],\"family\":\"landing\",\"id\":\"{l}\",\
             \"kind\":\"landing\",\"names\":[\"{a}\",\"{h}\"],\"of\":\"{p}\",\"receipt\":\"{h}\",\"says\":\"landed\",\"signer\":\"A\"}}"
        ));
        prev = l.clone();
        if removed {
            let r = format!("r{i}");
            rows.push(format!(
                "{{\"conf\":\"group\",\"cosigners\":[\"X\"],\"counted\":\"member\",\"cuts\":[[\"seat\",\"{k}\",\"member\",\"g\"]],\
                 \"family\":\"unseat\",\"head\":[\"{l}\"],\"id\":\"{r}\",\"kind\":\"unseat\",\"names\":[\"{l}\"],\"obj\":{obj},\
                 \"policy\":null,\"says\":\"out\",\"scope\":\"member\",\"signer\":\"A\",\"to\":[\"{k}\"]}}"
            ));
            prev = r;
        }
    }
    rows
}

fn read(law: &SeatLaw, n: usize, removed: bool) -> u64 {
    let hex = format!("{:064x}", 7);
    let refs: BTreeMap<String, String> = [(format!("-16|{hex}"), "g".to_string())].into_iter().collect();
    let js: Vec<J> = chain(n, &hex, removed).iter().map(|t| parse(t)).collect();
    let rows = rows_with_refs(&js, &refs);
    READS.with(|c| c.set(0));
    let t0 = Instant::now();
    let tables = |_w: &String| -> Option<WindowSpec<i64>> { None };
    let c = conclude(
        kept(&rows, |_| true),
        |p| window::rule(p, &tables, law, &DictCut).unwrap_or_else(|| seat_rule(p, law, &DictCut, &|_| true)),
        None,
    );
    let last = format!("p{}", n - 1);
    let got = window::lone_admission(&c, law, &DictCut, &last, &[]);
    let mem = Seats::new(&c, law, &DictCut, None).holders("member", &Obj::Row("g".to_string()), None);
    let (took, reads) = (t0.elapsed(), READS.with(|c| c.get()));
    assert!(matches!(got, LoneAdmission::Seats(_)), "n = {n}: {got:?}");
    assert!(mem.contains("A") && mem.contains("X"), "n = {n}: a founding member is out");
    for i in 0..n {
        assert_eq!(mem.contains(&format!("K{i}")), !removed, "n = {n}, removed again {removed}: K{i}");
    }
    eprintln!("  {n} lone admissions, removed again {removed}: {reads} reads, {took:?}");
    reads
}

#[test]
fn a_chain_of_lone_admissions_is_read_in_polynomial_time() {
    let law = law_of(fixture("family_lone_admit.json").at("law"));
    for removed in [false, true] {
        // the answers are asserted at every size; each size is bounded before the next is read, so a reading that starts again
        // fails here and does not run on
        let mut last = read(&law, 4, removed);
        for n in [8usize, 12] {
            let now = read(&law, n, removed);
            assert!(now < last * GROWTH, "{n} persons: {now} reads, four fewer {last} (removed again {removed})");
            last = now;
        }
    }
}
