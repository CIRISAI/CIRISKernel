//! A chain of lone admissions costs what its rows cost, not twice what the one before it did (the judgment of a landing reads the
//! past of that landing, in which every earlier landing is judged in its turn).
//!
//! One family, `n` persons admitted one after the other by the window: each proposal names the previous landing as its head. The
//! question is the answer for the last proposal and the members of the family. The spec counts how many times it is asked whether a
//! landing stands (`family_lone_stands`), and the test stops at once, with the count, if that passes a bound that grows with `n`
//! as a polynomial does; the count is the work, whatever the machine. The bound is generous: it is the reading that remembers a
//! judgment by landing and view that keeps under it (`seat::LoneMemo`).

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{seat_rule, LoneMemo, Obj, SeatLaw, Seats};
use ciris_kernel::window::{self, LoneAdmission, WindowSpec};
use common::*;
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};

/// [`DictCut`] that counts the questions it is asked about a landing, and fails past `cap`.
struct Counting {
    calls: Cell<usize>,
    cap: usize,
}

impl CutSpec<TRow> for Counting {
    type Slot = J;
    type Say = J;
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn landing_stands(&self, c: &Concluded<'_, TRow>, law: &SeatLaw, l: usize, counts: &dyn Fn(usize) -> bool) -> bool {
        DictCut.landing_stands(c, law, l, counts)
    }
    fn family_lone_stands(
        &self,
        c: &Concluded<'_, TRow>,
        law: &SeatLaw,
        l: usize,
        memo: &LoneMemo<String>,
        counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.calls.set(self.calls.get() + 1);
        assert!(
            self.calls.get() <= self.cap,
            "{} questions about a landing and still asking (bound {})",
            self.calls.get(),
            self.cap
        );
        DictCut.family_lone_stands(c, law, l, memo, counts)
    }
}

fn chain(n: usize, hex: &str) -> Vec<String> {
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
        prev = l;
    }
    rows
}

#[test]
fn a_chain_of_lone_admissions_is_read_in_polynomial_work() {
    let fx = fixture("family_lone_admit.json");
    let law = law_of(fx.at("law"));
    let hex = format!("{:064x}", 7);
    let refs: BTreeMap<String, String> = [(format!("-16|{hex}"), "g".to_string())].into_iter().collect();
    for n in [4usize, 8, 16, 24] {
        let js: Vec<J> = chain(n, &hex).iter().map(|t| parse(t)).collect();
        let rows = rows_with_refs(&js, &refs);
        let spec = Counting { calls: Cell::new(0), cap: 30 * n * n * n + 2000 };
        let held = kept(&rows, |_| true);
        let tables = |_w: &String| -> Option<WindowSpec<i64>> { None };
        let c = conclude(
            held,
            |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
            None,
        );
        let last = format!("p{}", n - 1);
        let got = window::lone_admission(&c, &law, &spec, &last, &[]);
        assert!(matches!(got, LoneAdmission::Seats(_)), "n = {n}: {got:?}");
        let mem = Seats::new(&c, &law, &spec, None).holders("member", &Obj::Row("g".to_string()), None);
        for i in 0..n {
            assert!(mem.contains(&format!("K{i}")), "n = {n}: K{i} is not a member");
        }
        eprintln!("  {n} lone admissions: {} questions about a landing", spec.calls.get());
    }
}
