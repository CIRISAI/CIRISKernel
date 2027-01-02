//! The five namings that make no row wait, and "is this row kept" over the rows a host has stored (CC 2.7.3; `models/causal_kernel/HELD.md`), against
//! `models/causal_kernel/check_held_answer.py` (fixture `held_answer.json`): `window::is_parent_of` (which asks `naming::is_parent`) and
//! `held::kept_of`. The answer of `kept_of` is `Held::holds` of the crate's own store over the same rows, in every arrival order asked.

use crate::common;
use ciris_kernel::held::{kept_of, Held, KeptOf, Rules};
use ciris_kernel::layers::Past;
use ciris_kernel::naming::{is_parent, Namer, Role};
use ciris_kernel::window::is_parent_of;
use ciris_kernel::Row;
use common::*;
use std::collections::BTreeMap;

fn want_of(j: &J) -> KeptOf<String> {
    let a = j.arr();
    match a[0].s() {
        "kept" => KeptOf::Kept,
        "waits" => KeptOf::Waits(a[1].s().to_string()),
        "bound" => KeptOf::Bound,
        w => panic!("answer {w}"),
    }
}

#[test]
fn held_answer_cases() {
    let fx = fixture("held_answer.json");
    let (mut cases, mut bad) = (0, 0);
    for c in fx.at("namings").arr() {
        let r = &rows_of(std::slice::from_ref(c.at("row")))[0];
        let id = c.at("id").s().to_string();
        let got = is_parent_of(r, &id);
        cases += 1;
        if got != c.at("parent").b() || ciris_kernel::parents(r).any(|n| *n == id) != got {
            bad += 1;
            eprintln!("{}: parent {got}", c.at("name").s());
        }
    }
    for c in fx.at("cases").arr() {
        let stored = rows_of(c.at("stored").arr());
        let by: BTreeMap<&String, &TRow> = stored.iter().map(|r| (r.id(), r)).collect();
        let row = &rows_of(std::slice::from_ref(c.at("row")))[0];
        let bound = c.at("bound").i() as usize;
        let got = kept_of(row, |i: &String| by.get(i).copied(), bound);
        cases += 1;
        if got != want_of(c.at("want")) {
            bad += 1;
            eprintln!("{}: {got:?}", c.at("name").s());
        }
        // the crate's own store over the same rows: `kept_of` with no bound says kept exactly where the store holds the row
        let mut all: Vec<TRow> = stored.clone();
        if !by.contains_key(row.id()) {
            all.push(row.clone());
        }
        for o in orders(&all) {
            let h = Held::new(Rules { wf: |_: &TRow| true, rule: |_: &Past<'_, '_, TRow>| true }, o.iter());
            for r in &all {
                let k = kept_of(r, |i: &String| by.get(i).copied(), usize::MAX);
                cases += 1;
                if (k == KeptOf::Kept) != h.holds(r.id()) {
                    bad += 1;
                    eprintln!(
                        "{}: row {}: kept_of {k:?}, the store holds it: {}",
                        c.at("name").s(),
                        r.id(),
                        h.holds(r.id())
                    );
                }
            }
        }
    }
    report("the five namings, and whether a row is kept (check_held_answer.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// Generated worlds: rows that name earlier and later rows at random, some left out of the store. `kept_of` agrees with `Held::holds` in every order.
#[test]
fn kept_of_is_the_stores_answer() {
    let mut x: u64 = 0x2545_F491_4F6C_DD1D;
    let mut next = move |n: u64| {
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        x % n
    };
    let (mut cases, mut bad) = (0, 0);
    for _ in 0..400 {
        let n = 2 + next(7) as usize;
        let mut rows: Vec<TRow> = Vec::new();
        for i in 0..n {
            // each row names up to three others, earlier ones mostly, a later one now and then (a ring), an id nobody has (a gap)
            let mut names: Vec<String> = Vec::new();
            for _ in 0..next(4) {
                let t = match next(10) {
                    0 => "gap".to_string(),
                    1 => format!("r{}", next(n as u64)),
                    _ if i > 0 => format!("r{}", next(i as u64)),
                    _ => continue,
                };
                if !names.contains(&t) {
                    names.push(t);
                }
            }
            // half the names of a reply-like row are named only as the message it answers or an earlier version: no parents
            let mut m = BTreeMap::new();
            m.insert("id".to_string(), J::Str(format!("r{i}")));
            m.insert("kind".to_string(), J::Str("note".to_string()));
            m.insert("signer".to_string(), J::Str("k".to_string()));
            m.insert("names".to_string(), J::Arr(names.iter().cloned().map(J::Str).collect()));
            if next(3) == 0 && !names.is_empty() {
                m.insert("content_prev".to_string(), J::Arr(vec![J::Str(names[0].clone())]));
            }
            rows.push(rows_of(&[J::Obj(m)]).remove(0));
        }
        // the store lacks some rows
        let stored: Vec<TRow> = rows.iter().filter(|_| next(5) != 0).cloned().collect();
        let by: BTreeMap<&String, &TRow> = stored.iter().map(|r| (r.id(), r)).collect();
        for o in orders(&stored) {
            let h = Held::new(Rules { wf: |_: &TRow| true, rule: |_: &Past<'_, '_, TRow>| true }, o.iter());
            for r in &stored {
                let k = kept_of(r, |i: &String| by.get(i).copied(), usize::MAX);
                cases += 1;
                let ok = match &k {
                    KeptOf::Kept => h.holds(r.id()),
                    // what it waits on is not held by the store either
                    KeptOf::Waits(w) => !h.holds(r.id()) && !h.holds(w),
                    KeptOf::Bound => false,
                };
                if !ok {
                    bad += 1;
                    eprintln!("row {}: kept_of {k:?}, the store holds it: {}", r.id(), h.holds(r.id()));
                }
                // a bound below the rows read says so, and never a wrong answer
                let b = kept_of(r, |i: &String| by.get(i).copied(), 1);
                cases += 1;
                if b != KeptOf::Bound && b != k {
                    bad += 1;
                    eprintln!("row {}: at bound 1 {b:?}, unbounded {k:?}", r.id());
                }
            }
        }
    }
    report("kept_of against the crate's own store, generated worlds in every order asked", cases, bad);
    assert_eq!(bad, 0);
}

/// The rule itself, over every kind of row and every set of roles: an id is no parent only where every role is one of the five for the kind.
#[test]
fn the_rule_over_every_kind_and_role() {
    let roles = [
        Role::Head,
        Role::FurtherHeads,
        Role::Prev,
        Role::FurtherPrev,
        Role::Target,
        Role::Answers,
        Role::TrustedThrough,
        Role::Cites,
        Role::Other,
    ];
    let exempt = |n: Namer, r: Role| match r {
        Role::Prev | Role::FurtherPrev | Role::Answers => n.content,
        Role::TrustedThrough => n.ends_or_keeps,
        Role::Cites => n.held_row,
        Role::Head => n.wide_occurrence,
        _ => false,
    };
    let mut cases = 0;
    for k in 0..16u32 {
        let n =
            Namer { content: k & 1 != 0, held_row: k & 2 != 0, ends_or_keeps: k & 4 != 0, wide_occurrence: k & 8 != 0 };
        for set in 0..(1u32 << roles.len()) {
            let named: Vec<Role> =
                roles.iter().enumerate().filter(|(i, _)| set & (1 << i) != 0).map(|(_, r)| *r).collect();
            let want = named.is_empty() || named.iter().any(|&r| !exempt(n, r));
            assert_eq!(is_parent(n, &named), want, "{n:?} {named:?}");
            cases += 1;
        }
    }
    assert_eq!(cases, 16 * 512);
}
