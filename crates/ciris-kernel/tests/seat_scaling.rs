//! A seat question costs what the asked room's own rows cost, not what the store holds (0.6.11, the performance fix).
//!
//! Persist reported one seat question over ~930 rows from many unrelated rooms that did not finish in six minutes,
//! where the same question over an empty store takes seconds: the counted changes of every room in the past were
//! each re-counted (`recount_on_growth`), each re-count building the seats again over its own past, unshared.
//!
//! Each room here is a founding row and `STEPS` steps of two CONCURRENT counted admissions (so every change has
//! concurrent growth to re-count against), each admission with its proposal and the joiner's acceptance. The asked room
//! is one more such room. The question is the members of the asked room at its head, read over a store of `n`
//! unrelated rooms, concluded as persist concludes (`seat::conclude`, one cache for the pass).
//!
//! Two shapes of store:
//! - `disjoint`: the rooms share no row (the rows of other rooms are in no past of the asked room's);
//! - `linked`: each room's founding names the previous room's last rows (as a key's lane does: the rows one key signed
//!   in order), so every unrelated row is in the past of the asked room's heads.
//!
//! In both the answer must be the one over the asked room's rows alone. The elapsed time is printed (run with
//! `--nocapture`): look at how it grows with `n` for the same asked room; the fix makes it grow with the rows reached,
//! not exponentially with the counted changes held.

use crate::common;
use ciris_kernel::seat::{conclude, Obj, Seats};
use common::{fixture, law_of, parse, rows_with_refs, DictCut, TRow};
use std::collections::{BTreeMap, BTreeSet};
use std::time::Instant;

/// One room's rows as JSON text, and the ids of its last heads. `prior`: rows the founding names (a lane).
fn room_json(t: usize, steps: usize, prior: &[String]) -> (Vec<String>, Vec<String>, String) {
    let hex = format!("{:064x}", t + 1);
    let obj = format!("[-16,\"{hex}\"]");
    let g = format!("g{t}");
    let (a, b, c) = (format!("a{t}"), format!("b{t}"), format!("c{t}"));
    let names = |v: &[String]| v.iter().map(|x| format!("\"{x}\"")).collect::<Vec<_>>().join(",");
    let mut rows = vec![format!(
        "{{\"conf\":\"self\",\"consensus_protocol\":\"majority\",\"cosigners\":[\"{b}\",\"{c}\"],\
         \"duty_holders\":[[\"moderate\",[\"{a}\"]]],\"family\":\"offer\",\"id\":\"{g}\",\"kind\":\"offer\",\"names\":[{}],\"obj\":{obj},\
         \"on\":[[\"seat\",\"{a}\",\"member\",\"{g}\"],[\"seat\",\"{b}\",\"member\",\"{g}\"],[\"seat\",\"{c}\",\"member\",\"{g}\"]],\
         \"scope\":\"member\",\"signer\":\"{a}\",\"to\":[\"{a}\",\"{b}\",\"{c}\"]}}",
        names(prior)
    )];
    let mut heads = vec![g.clone()];
    for s in 0..steps {
        let mut next = Vec::new();
        for side in ["x", "y"] {
            let d = format!("d{t}{side}{s}");
            let (pp, pa, v) = (format!("pp{t}{side}{s}"), format!("pa{t}{side}{s}"), format!("v{t}{side}{s}"));
            let h = names(&heads);
            rows.push(format!(
                "{{\"asserted_at\":0,\"expires_at\":1000000,\"family\":\"proposal\",\"head\":[{h}],\"id\":\"{pp}\",\
                 \"kind\":\"proposal\",\"names\":[{h}],\"obj\":{obj},\"role\":null,\"signer\":\"{a}\",\"to\":[\"{d}\"]}}"
            ));
            rows.push(format!(
                "{{\"answers\":\"{pp}\",\"family\":\"accept\",\"id\":\"{pa}\",\"kind\":\"accept\",\"names\":[\"{pp}\"],\
                 \"obj\":{obj},\"of\":null,\"on\":[[\"seat\",\"{d}\",\"member\",\"{g}\"]],\"scope\":\"member\",\"signer\":\"{d}\"}}"
            ));
            rows.push(format!(
                "{{\"asserted_at\":1,\"conf\":\"group\",\"cosigners\":[\"{b}\",\"{d}\"],\"family\":\"offer\",\"head\":[{h}],\
                 \"id\":\"{v}\",\"kind\":\"offer\",\"names\":[{h},\"{pa}\"],\"obj\":{obj},\
                 \"on\":[[\"seat\",\"{d}\",\"member\",\"{g}\"]],\"policy\":\"community_invite\",\"scope\":\"member\",\
                 \"signer\":\"{a}\",\"to\":[\"{d}\"]}}"
            ));
            next.push(v);
        }
        heads = next;
    }
    (rows, heads, format!("-16|{hex}"))
}

/// The store: `n` unrelated rooms then the asked room (index `n`), as rows; and the refs naming each room's object.
fn store(n: usize, steps: usize, linked: bool) -> (Vec<TRow>, String) {
    let (mut all, mut refs) = (Vec::new(), BTreeMap::new());
    let mut prior: Vec<String> = Vec::new();
    for t in 0..=n {
        let (rows, heads, key) = room_json(t, steps, &prior);
        refs.insert(key, format!("g{t}"));
        all.extend(rows);
        prior = if linked { heads } else { Vec::new() };
    }
    let js = parse(&format!("[{}]", all.join(",")));
    (rows_with_refs(js.arr(), &refs), format!("g{n}"))
}

/// The members of `room` at its head, over `rows` concluded as one pass.
fn members(rows: &[TRow], room: &str) -> BTreeSet<String> {
    // hand-built rooms: the lock is read (each room has a moderator) and the early close is on, both stated
    let mut law = law_of(fixture("seat.json").at("law"));
    law.lock = ciris_kernel::seat::LockLaw::AsText;
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    law.early_close = ciris_kernel::seat::EarlyClose::On;
    let cc = conclude(rows.iter(), &law, &DictCut, &|_| true, None);
    Seats::new(&cc, &law, &DictCut, None).holders("member", &Obj::Row(room.to_string()), None)
}

fn run(linked: bool, ns: &[usize], steps: usize) {
    // the answer over the asked room's rows alone
    let (alone_rows, room) = store(0, steps, false);
    let alone = members(&alone_rows, &room);
    // more than its three founders: an admission that concludes nothing would leave this test measuring nothing
    assert!(alone.len() > 3, "the asked room seats nobody beside its founders: {alone:?}");
    eprintln!(
        "seat_scaling ({}): the asked room alone seats {} keys",
        if linked { "linked" } else { "disjoint" },
        alone.len()
    );
    for &n in ns {
        let (rows, room) = store(n, steps, linked);
        let t0 = Instant::now();
        // the asked room is room `n` of the store: its keys are named by its own index, so compare by shape: the
        // alone room is room 0, whose keys end in `0`; map the store's keys (suffix n) onto it
        let got = members(&rows, &room);
        let dt = t0.elapsed();
        let norm = |k: &str, t: usize| k.replacen(&format!("{t}"), "0", 1);
        let got_norm: BTreeSet<String> = got.iter().map(|k| norm(k, n)).collect();
        eprintln!(
            "seat_scaling ({}): n = {n:>3} unrelated rooms, {:>4} rows: {} members in {:?}",
            if linked { "linked" } else { "disjoint" },
            rows.len(),
            got.len(),
            dt
        );
        assert_eq!(got_norm, alone, "unrelated rooms changed the asked room's members (n = {n}, linked = {linked})");
    }
}

#[test]
fn a_seat_question_is_bound_by_the_asked_room_disjoint() {
    run(false, &[0, 5, 20], 3);
}

#[test]
fn a_seat_question_is_bound_by_the_asked_room_linked() {
    run(true, &[0, 5, 20], 3);
}

/// The size persist reported (~930 rows). Run with `--ignored --nocapture`.
#[test]
#[ignore]
fn a_seat_question_over_a_store_of_fifty_rooms() {
    run(false, &[0, 5, 20, 50], 3);
    run(true, &[0, 5, 20, 50], 3);
}

/// Persist's hang (kernel-v0.6.10): a person's self roster (its genesis key record, the founding) with `n` CONCURRENT
/// counted adds at the founding head, each cosigned by the device it adds (an `identity:occurrence` presented as a
/// counted self-roster offer). `same`: every add names the same device (repeated test runs); else distinct devices.
fn self_roster(n: usize, same: bool) -> (Vec<TRow>, String) {
    let hex = format!("{:064x}", 7);
    let obj = format!("[-16,\"{hex}\"]");
    let mut rows = vec![format!(
        "{{\"conf\":\"self\",\"cosigners\":[],\"family\":\"offer\",\"id\":\"g\",\"kind\":\"offer\",\"names\":[],\
         \"obj\":{obj},\"on\":[[\"seat\",\"A\",\"self\",\"g\"]],\"scope\":\"self\",\"signer\":\"A\",\"to\":[\"A\"]}}"
    )];
    for i in 0..n {
        let d = if same { "D".to_string() } else { format!("D{i}") };
        rows.push(format!(
            "{{\"asserted_at\":{i},\"conf\":\"group\",\"counted\":\"self\",\"cosigners\":[\"{d}\"],\"family\":\"offer\",\
             \"head\":[\"g\"],\"id\":\"o{i}\",\"kind\":\"offer\",\"names\":[\"g\"],\"obj\":{obj},\
             \"on\":[[\"seat\",\"{d}\",\"self\",\"g\"]],\"policy\":\"self_roster_add\",\"scope\":\"self\",\
             \"signer\":\"A\",\"to\":[\"{d}\"]}}"
        ));
    }
    let js = parse(&format!("[{}]", rows.join(",")));
    let refs: BTreeMap<String, String> = [(format!("-16|{hex}"), "g".to_string())].into_iter().collect();
    (rows_with_refs(js.arr(), &refs), "g".to_string())
}

fn run_self(same: bool, ns: &[usize]) {
    let a = |s: &str| s.to_string();
    // hand-built rooms: the lock is read (each room has a moderator) and the early close is on, both stated
    let mut law = law_of(fixture("seat.json").at("law"));
    law.lock = ciris_kernel::seat::LockLaw::AsText;
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    law.early_close = ciris_kernel::seat::EarlyClose::On;
    for &n in ns {
        let (rows, room) = self_roster(n, same);
        let t0 = Instant::now();
        let cc = conclude(rows.iter(), &law, &DictCut, &|_| true, None);
        let seats = Seats::new(&cc, &law, &DictCut, None);
        let got = seats.holders("self", &Obj::Row(room.clone()), None);
        eprintln!(
            "seat_scaling (self roster, {}): n = {n:>2} concurrent adds: {} holders in {:?}",
            if same { "same device" } else { "distinct devices" },
            got.len(),
            t0.elapsed()
        );
        // the ruling of 2026-12-01: one body's concurrent counted changes by the same voices at one head are one
        // batch, so every add stands (no alternation, no cost growth)
        let want: BTreeSet<String> = if same {
            [a("A"), a("D")].into_iter().collect()
        } else {
            std::iter::once(a("A")).chain((0..n).map(|i| format!("D{i}"))).collect()
        };
        let got: BTreeSet<String> = got.into_iter().collect();
        assert_eq!(got, want, "n = {n} concurrent adds (same device: {same})");
    }
}

/// Persist's 13-row hang (kernel-v0.6.10): all of A's concurrent adds stand, quickly.
#[test]
fn concurrent_adds_to_one_self_roster() {
    run_self(true, &[1, 2, 3, 4, 5, 6, 7, 8, 9]);
    run_self(false, &[1, 2, 3, 4, 5, 6, 7, 8, 9]);
}
