//! An election costs what its room's own rows cost: the reads of its conclusion grow with the room's own rows (the moderator election, CC 4.5.13).
//!
//! A room of `n` persons whose one moderator lays the duty down; every person ballots (all first choice `m1`); `m1` signs the acceptance,
//! which the early close lets conclude with no landing. The rule reads each row's concluded past (`Past`), so the sum of the reads is
//! the sum of the sizes of the pasts it read: with `n + 3` rows, at most about `n` times `n`. The test counts the reads through a
//! recording `Past` (the rows the rule read, by index) for rooms of 2, 4, 8 and 16, and holds that doubling the room multiplies the
//! reads by at most 2.5 (the reads grow with the room's own rows, as the seat's do): a rule that read the whole past for each of the room's
//! rows would grow by four.

mod common;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::{kept, Past, Recorded};
use ciris_kernel::seat::{seat_rule, EarlyClose, HoldFacts, Known, LockLaw, Obj, Seats};
use common::*;
use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet};

fn room(n: usize) -> (Vec<TRow>, BTreeMap<String, String>) {
    let hex = format!("{:064x}", 7);
    let obj = format!("[-16,\"{hex}\"]");
    let m = |i: usize| format!("\"m{i}\"");
    let list = |f: &dyn Fn(usize) -> String| (0..n).map(f).collect::<Vec<_>>().join(",");
    let mut rows = vec![format!(
        "{{\"conf\":\"self\",\"consensus_protocol\":\"majority\",\"cosigners\":[{}],\"duty_holders\":[[\"moderate\",[\"m0\"]]],\
         \"family\":\"offer\",\"id\":\"g\",\"kind\":\"offer\",\"names\":[],\"obj\":{obj},\"on\":[{}],\"scope\":\"member\",\
         \"signer\":\"m0\",\"to\":[{}]}}",
        (1..n).map(m).collect::<Vec<_>>().join(","),
        list(&|i| format!("[\"seat\",\"m{i}\",\"member\",\"g\"]")),
        list(&m)
    )];
    rows.push("{\"family\":\"withdraw\",\"id\":\"lm\",\"kind\":\"withdraw\",\"names\":[\"g\"],\"scope\":\"moderate\",\"signer\":\"m0\",\"target\":\"g\"}".to_string());
    let e = "[\"election\",\"g\",[\"g\"]]";
    for i in 0..n {
        rows.push(format!(
            "{{\"family\":\"ballot\",\"id\":\"b{i}\",\"kind\":\"ballot\",\"names\":[\"lm\"],\"of\":{e},\"ranking\":[\"m1\"],\"signer\":\"m{i}\"}}"
        ));
    }
    let set = list(&|i| format!("\"b{i}\""));
    rows.push(format!(
        "{{\"conf\":\"group\",\"family\":\"offer\",\"head\":[\"g\"],\"id\":\"ec\",\"kind\":\"offer\",\"names\":[{set},\"lm\",\"g\"],\
         \"obj\":{obj},\"of\":{e},\"on\":[[\"seat\",\"m1\",\"moderate\",\"g\"]],\"policy\":\"moderator_election\",\"scope\":\"moderate\",\
         \"set\":[{set}],\"signer\":\"m1\",\"to\":[\"m1\"]}}"
    ));
    let mut refs = BTreeMap::new();
    refs.insert(format!("-16|{hex}"), "g".to_string());
    (rows_with_refs(parse(&format!("[{}]", rows.join(","))).arr(), &refs), refs)
}

/// The sum of the rows the rule read over the whole conclusion, and whether the acceptance concluded and stands.
fn reads(n: usize) -> (usize, bool) {
    let mut law = law_of(fixture("seat.json").at("law"));
    law.lock = LockLaw::AsText;
    law.early_close = EarlyClose::On;
    let spec = FactsCut(HoldFacts { minor: Known::Is(BTreeSet::new()), no_root: Known::Is(BTreeSet::new()), lapsed: BTreeSet::new() });
    let (rows, _) = room(n);
    let k = kept(&rows, |_| true);
    let g = Graph::new(k.iter().copied());
    let mut order: Vec<usize> = (0..g.len()).collect();
    order.sort_by_key(|&i| g.level(i));
    let mut c = vec![false; g.len()];
    let mut total = 0usize;
    for &i in &order {
        if g.waiting(i) {
            continue;
        }
        let p: Vec<usize> = g.ancestors(i).iter().filter(|&q| c[q]).collect();
        let log = RefCell::new(Recorded::default());
        c[i] = seat_rule(&Past::recording(&g, i, &p, &log), &law, &spec, &|_| true);
        total += log.borrow().read.len();
    }
    let cc = ciris_kernel::layers::Concluded::with(g, Some(c));
    let ec = cc.g.idx(&"ec".to_string()).expect("the acceptance is kept");
    let seats = Seats::new(&cc, &law, &spec, None);
    let seated = seats.holders("duty", &Obj::Row("g".to_string()), None).contains("m1");
    (total, cc.concluded(ec) && seated)
}

#[test]
fn an_election_costs_what_its_rooms_rows_cost() {
    let mut last = 0usize;
    for n in [2usize, 4, 8, 16] {
        let (total, seated) = reads(n);
        eprintln!("vote_scaling: a room of {n:>2} persons, {:>3} rows: {total} reads, the winner {}", n + 3, if seated { "seated" } else { "NOT seated" });
        assert!(seated, "the election of a room of {n} seats its winner (else this measures nothing)");
        if last > 0 {
            assert!(2 * total <= 5 * last, "doubling the room to {n} multiplied the reads by more than two and a half: {last} -> {total}");
        }
        last = total;
    }
}
