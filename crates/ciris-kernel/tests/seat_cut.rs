//! `seat::SeatCut`, the crate's cut over seat and window rows, against the tests' `DictCut` (which reads the slot
//! fields the reference's builders write on each row) over every scenario of `seat.json`, `tables.json` and
//! `window_bound.json`: the same slots each row is on and cuts, what it says, the voices it needs, and which cosign
//! is a voice of which cut. Rows the reference builds for its own checks only, with slots no wire row carries, are
//! listed apart (MODEL_ONLY) and must be every row where the two differ.

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::seat::{Obj, SeatCut, SeatSay, SeatSlot};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// The kinds the reference builds for its own checks: claims, deciders and shares of the cut's own worlds
/// (`check_cut.py`), roster versions that remove by a `removes` field, a roster instance's `speak` rows, and the route
/// model's `msg` (route is no 0.5.x verdict: persist's A10).
const MODEL_ONLY: [&str; 10] =
    ["claim", "decider", "share", "evict", "removal", "retired", "roster", "speak", "partial", "msg"];

fn obj_name(o: &Obj<String, String>) -> String {
    match o {
        Obj::Row(s) | Obj::Key(s) => s.clone(),
    }
}

fn slot_j(s: &SeatSlot<String, String>) -> J {
    match s {
        SeatSlot::Key(k) => J::Arr(vec![J::Str("key".into()), J::Str(k.clone())]),
        SeatSlot::Seat(k, sc, o) => {
            J::Arr(vec![J::Str("seat".into()), J::Str(k.clone()), J::Str(sc.clone()), J::Str(obj_name(o))])
        }
        SeatSlot::Win(i) => J::Arr(vec![J::Str("win".into()), J::Str(i.clone())]),
    }
}

fn say_j(s: &SeatSay<String, String>) -> J {
    match s {
        SeatSay::Out => J::Str("out".into()),
        SeatSay::Word(w) => J::Str(w.clone()),
        SeatSay::Row(i) => J::Str(i.clone()),
    }
}

/// Every (rows, refs) set the three fixtures carry.
fn worlds() -> Vec<(String, Vec<TRow>)> {
    let mut out = Vec::new();
    fn walk(j: &J, at: &str, out: &mut Vec<(String, Vec<TRow>)>) {
        match j {
            J::Obj(m) => {
                if let (Some(J::Arr(rows)), Some(J::Obj(refs))) = (m.get("rows"), m.get("refs")) {
                    let refs: BTreeMap<String, String> =
                        refs.iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
                    out.push((at.to_string(), rows_with_refs(rows, &refs)));
                }
                for (k, v) in m {
                    walk(v, &format!("{at}.{k}"), out);
                }
            }
            J::Arr(v) => {
                for (i, x) in v.iter().enumerate() {
                    walk(x, &format!("{at}[{i}]"), out);
                }
            }
            _ => {}
        }
    }
    for name in ["seat.json", "tables.json", "window_bound.json"] {
        walk(&fixture(name), name, &mut out);
    }
    out
}

/// A row the reference builds by hand for its own checks, with a slot field no wire row of its kind carries: one
/// that removes by a `removes` field (`check_cut.py`'s worlds); a row "under a seat" that is no seat act (a roster
/// instance's note or opener: the model's own `on` seat); the route model's acknowledgement of a message; an answer
/// to an opener that is no plain `open` row (hand-built, not by `window.answer`).
fn own_row(r: &TRow, rows: &[TRow]) -> bool {
    let seat_on = |x: &J| matches!(x, J::Arr(a) if a.first().is_some_and(|h| *h == J::Str("seat".into())));
    let on_seat = r.f("on").is_some_and(|o| o.arr().iter().any(seat_on));
    let of_kind =
        |k: &str| r.f("of").and_then(|o| rows.iter().find(|q| J::Str(q.id.clone()) == *o)).is_some_and(|q| q.kind == k);
    r.f("removes").is_some()
        || (on_seat && !matches!(r.kind.as_str(), "offer" | "accept"))
        || (r.kind == "ack" && of_kind("msg"))
        || (r.kind == "answer" && r.f("on").is_none() && !of_kind("open"))
}

#[test]
fn seat_cut_is_the_fixtures_cut() {
    let (dict, cut) = (DictCut, SeatCut);
    let (mut rows_n, mut pairs_n, mut model_only, mut bad) = (0usize, 0usize, 0usize, 0usize);
    let mut seen_kinds: BTreeSet<String> = BTreeSet::new();
    let mut bad_kinds: BTreeMap<String, usize> = BTreeMap::new();
    for (at, rows) in worlds() {
        for r in &rows {
            let head = r.kind.split(':').next().unwrap_or("").to_string();
            let on: BTreeSet<J> = cut.on_slots(r).iter().map(slot_j).collect();
            let cuts: BTreeSet<J> = cut.cuts_of(r).iter().map(slot_j).collect();
            let same = on == dict.on_slots(r)
                && cuts == dict.cuts_of(r)
                && say_j(&cut.says(r)) == dict.says(r)
                && cut.need(r) == dict.need(r)
                && CutSpec::<TRow>::rejects(&cut, r).is_empty() == dict.rejects(r).is_empty();
            if MODEL_ONLY.contains(&head.as_str()) || own_row(r, &rows) {
                model_only += 1;
                continue;
            }
            rows_n += 1;
            seen_kinds.insert(head.clone());
            if !same {
                bad += 1;
                let e = bad_kinds.entry(head.clone()).or_default();
                *e += 1;
                if *e == 1 {
                    eprintln!(
                        "{at} {} ({}): on {on:?} / {:?}; cuts {cuts:?} / {:?}; says {:?} / {:?}; need {} / {}",
                        r.id,
                        r.kind,
                        dict.on_slots(r),
                        dict.cuts_of(r),
                        say_j(&cut.says(r)),
                        dict.says(r),
                        cut.need(r),
                        dict.need(r)
                    );
                }
            }
        }
        for a in rows.iter().filter(|a| a.kind == "cosign") {
            for b in rows.iter().filter(|b| b.kind == "unseat" || b.kind == "offer") {
                pairs_n += 1;
                if cut.is_voice_for(a, b) != dict.is_voice_for(a, b) {
                    bad += 1;
                    eprintln!("{at}: is_voice_for({}, {}) differs", a.id, b.id);
                }
            }
        }
    }
    report("seat::SeatCut against the fixtures' cut", rows_n + pairs_n, bad);
    eprintln!("kinds read: {seen_kinds:?}; {model_only} rows of the reference's own kinds set apart");
    eprintln!("differing rows by kind: {bad_kinds:?}");
    assert!(rows_n > 10_000 && pairs_n > 100, "{rows_n} rows, {pairs_n} pairs");
    for k in ["offer", "unseat", "accept", "withdraw", "cosign", "ack", "msg", "open", "answer", "receipt", "landing"] {
        assert!(seen_kinds.contains(k), "no {k} row read");
    }
    assert_eq!(bad, 0, "{bad} rows or pairs differ");
}
