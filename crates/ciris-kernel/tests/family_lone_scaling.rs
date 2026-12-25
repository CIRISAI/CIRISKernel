//! A chain of lone admissions costs what its rows cost, not a multiple for each one before it: the judgment of a landing reads
//! the past of that landing, in which every earlier landing is judged in its turn, and so does every member list read at a head.
//!
//! One family, `n` persons admitted one after the other by the window, each proposal naming the head before it; and the same
//! with every person removed again by the family's count. The question is the answer for the last proposal and the members of the
//! family. The measure is how the time grows from 8 to 16 persons, on one machine in one run: a reading that judges a landing
//! once per view (`seat::LoneMemo`, shared by every build below the first) grows about 20 times; one that starts again at any
//! nested reading grows at least 3 times for each person, 6 000 times for eight.

mod common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{seat_rule, Obj, SeatLaw, Seats};
use ciris_kernel::window::{self, LoneAdmission, WindowSpec};
use common::*;
use std::collections::BTreeMap;
use std::time::{Duration, Instant};

/// The most the time may grow from 4 persons to 8 (it grows about 10 to 20 times; three times a person is 81).
const GROWTH_4_TO_8: u32 = 50;
/// The most the time may grow from 8 persons to 16 (about 20 to 25 times; three times a person is 6 561).
const GROWTH_8_TO_16: u32 = 200;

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

fn read(law: &SeatLaw, n: usize, removed: bool) -> Duration {
    let hex = format!("{:064x}", 7);
    let refs: BTreeMap<String, String> = [(format!("-16|{hex}"), "g".to_string())].into_iter().collect();
    let js: Vec<J> = chain(n, &hex, removed).iter().map(|t| parse(t)).collect();
    let rows = rows_with_refs(&js, &refs);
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
    let took = t0.elapsed();
    assert!(matches!(got, LoneAdmission::Seats(_)), "n = {n}: {got:?}");
    assert!(mem.contains("A") && mem.contains("X"), "n = {n}: a founding member is out");
    for i in 0..n {
        assert_eq!(mem.contains(&format!("K{i}")), !removed, "n = {n}, removed again {removed}: K{i}");
    }
    eprintln!("  {n} lone admissions, removed again {removed}: {took:?}");
    took
}

#[test]
fn a_chain_of_lone_admissions_is_read_in_polynomial_time() {
    let law = law_of(fixture("family_lone_admit.json").at("law"));
    for removed in [false, true] {
        // the answers are asserted at every size, whatever the time bound; each size is bounded before the next is read, so a
        // reading that starts again fails here and does not run on
        let bounded = std::env::var_os("KERNEL_NO_TIME_BOUND").is_none();
        let least = Duration::from_millis(5);
        let (t4, t8) = (read(&law, 4, removed).max(least), read(&law, 8, removed).max(least));
        if bounded {
            assert!(t8 < t4 * GROWTH_4_TO_8, "4 persons {t4:?}, 8 persons {t8:?} (removed again {removed})");
        }
        let t16 = read(&law, 16, removed);
        if bounded {
            assert!(t16 < t8 * GROWTH_8_TO_16, "8 persons {t8:?}, 16 persons {t16:?} (removed again {removed})");
        }
    }
}
