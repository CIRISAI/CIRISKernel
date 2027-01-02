//! **What the kernel keeps between two readings gives the answers of reading each again from nothing.** A reading that is kept (the persons behind the keys
//! of a past, the members at a head, a view of a graph, the people a row is read beside) must never change an answer: so each is read twice over many small
//! random inputs, once as it is and once with [`crate::old_reading`] on, which makes each of them again every time it is asked, as it was before (`COSTS.md`
//! 5). The answers must be equal on every input. The inputs are the shapes the tests build (`device_list.rs`, `mls_commit.rs`, `owner_lane.rs`), with random
//! heads, counts, keys taken off, revocations, withdrawals and lapsed terms; some of them land and some do not.
//!
//! Each test says how many inputs it reads; the whole of them take a few seconds in a release build, and longer in a debug one (`KEPT_CASES` sets the
//! number, and `cargo test --release kept_tests -- --ignored` reads ten times as many).

use crate::common::{self, rows_with_refs, DictCut, TRow, J};
use crate::layers::{conclude, kept, Concluded};
use crate::mls::{leaf_vouch_live, members_at, members_for_commit, vouches_for_commit};
use crate::old_reading;
use crate::seat::{self, Obj, SeatLaw, Seats};
use crate::withdraws::Parties;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::format;
use alloc::string::{String, ToString};
use alloc::vec::Vec;
use std::string::String as StdString;

struct Lcg(u64);

impl Lcg {
    fn next(&mut self, n: u64) -> u64 {
        self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        (self.0 >> 33) % n.max(1)
    }
    fn coin(&mut self, per_hundred: u64) -> bool {
        self.next(100) < per_hundred
    }
    /// A random non-empty subset of `from`, in its order.
    fn some_of<T: Clone>(&mut self, from: &[T]) -> Vec<T> {
        let mut out: Vec<T> = from.iter().filter(|_| self.coin(60)).cloned().collect();
        if out.is_empty() {
            out.push(from[self.next(from.len() as u64) as usize].clone());
        }
        out
    }
}

/// How many random inputs each test reads: the number in `KEPT_CASES`, or 120.
fn cases() -> u64 {
    std::env::var("KEPT_CASES").ok().and_then(|v| v.parse().ok()).unwrap_or(120)
}

fn quoted(keys: &[StdString]) -> StdString {
    keys.iter().map(|k| format!("\"{k}\"")).collect::<Vec<_>>().join(",")
}

/// The refs of a fixture's first case: the names the row objects carry, and the two object literals (the list `S` and the room `f`).
fn objects(file: &str, section: &str) -> (BTreeMap<StdString, StdString>, StdString, StdString) {
    let fx = common::fixture(file);
    let c0 = &fx.at(section).arr()[0];
    let refs: BTreeMap<StdString, StdString> =
        c0.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let (mut list, mut room) = (StdString::new(), StdString::new());
    for (k, v) in &refs {
        let (_, h) = k.split_once('|').unwrap();
        if v == "S" {
            list = format!("[-16, \"{h}\"]");
        } else {
            room = format!("[-16, \"{h}\"]");
        }
    }
    (refs, list, room)
}

/// The rows of a person's device list with random changes: each add or removal is built on the last change, or on an earlier one (a fork); counted by a random
/// set of the keys on the list; now and then a key revokes itself. Returns the rows and every key named.
fn device_rows(
    rng: &mut Lcg,
    list: &str,
    room: &str,
    refs: &BTreeMap<StdString, StdString>,
) -> (Vec<TRow>, Vec<StdString>) {
    let mut rows: Vec<StdString> = alloc::vec![
        format!(
            r#"{{"conf":"self","family":"offer","id":"S","kind":"offer","names":[],"obj":{list},"on":[["seat","g1","self","S"]],"scope":"self","signer":"g1","to":["g1"]}}"#
        ),
        format!(
            r#"{{"conf":"group","cosigners":["k1"],"counted":"self","family":"offer","head":["S"],"id":"d1","kind":"offer","names":["S"],"obj":{list},"on":[["seat","k1","self","S"]],"policy":"self_roster_add","scope":"self","signer":"g1","to":["k1"]}}"#
        ),
        format!(
            r#"{{"conf":"self","consensus_protocol":"majority","cosigners":[],"family":"offer","id":"rm1","kind":"offer","names":[],"obj":{room},"on":[["seat","g1","member","rm1"]],"scope":"member","signer":"g1","to":["g1"]}}"#
        ),
    ];
    let mut keys: Vec<StdString> = alloc::vec!["g1".into(), "k1".into()];
    let mut changes: Vec<StdString> = alloc::vec!["d1".into()];
    let n = 1 + rng.next(8);
    for i in 0..n {
        let pick = |rng: &mut Lcg| {
            if rng.coin(60) {
                changes.last().unwrap().clone()
            } else {
                changes[rng.next(changes.len() as u64) as usize].clone()
            }
        };
        let mut heads = alloc::vec![pick(rng)];
        // (a change that names two heads: a merge of two lines, or an acknowledgement of a change it is behind)
        if changes.len() > 1 && rng.coin(25) {
            let other = pick(rng);
            if !heads.contains(&other) {
                heads.push(other);
            }
        }
        heads.sort();
        let head = heads.join("\",\"");
        let names = if i == 0 { format!("\"{head}\",\"rm1\"") } else { format!("\"{head}\"") };
        let cos = rng.some_of(&keys);
        if rng.coin(65) || keys.len() < 3 {
            let k = format!("c{i}");
            let mut cs = cos.clone();
            cs.push(k.clone());
            rows.push(format!(
                r#"{{"conf":"group","cosigners":[{}],"counted":"self","family":"offer","head":["{head}"],"id":"a{i}","kind":"offer","names":[{names}],"obj":{list},"on":[["seat","{k}","self","S"]],"policy":"self_roster_add","scope":"self","signer":"g1","to":["{k}"]}}"#,
                quoted(&cs)
            ));
            keys.push(k);
            changes.push(format!("a{i}"));
        } else {
            let k = keys[1 + rng.next(keys.len() as u64 - 1) as usize].clone();
            rows.push(format!(
                r#"{{"conf":"group","cosigners":[{}],"counted":"self","cuts":[["seat","{k}","self","S"]],"family":"unseat","head":["{head}"],"id":"e{i}","kind":"unseat","names":[{names}],"obj":{list},"policy":"self_roster_evict","says":"out","scope":"self","signer":"g1","to":["{k}"]}}"#,
                quoted(&cos)
            ));
            changes.push(format!("e{i}"));
        }
        if rng.coin(8) {
            let k = keys[rng.next(keys.len() as u64) as usize].clone();
            let at = changes.last().unwrap().clone();
            rows.push(format!(
                r#"{{"family":"revoke","id":"rv{i}","key":"{k}","kind":"revoke","names":["{at}"],"ra":null,"signer":"{k}"}}"#
            ));
        }
    }
    let j = common::parse(&format!("[{}]", rows.join(",")));
    keys.push("zz".into());
    (rows_with_refs(j.arr(), refs), keys)
}

fn law_of_fixture(file: &str) -> SeatLaw {
    common::law_of(common::fixture(file).at("law"))
}

/// Everything read of a device list that a kept reading could change, for every key.
fn read_lists(rows: &[TRow], law: &SeatLaw, keys: &[StdString]) -> Vec<StdString> {
    let c = conclude(kept(rows, |_| true), |_| true, None);
    let mut out = Vec::new();
    for k in keys {
        out.push(format!("keys {k}: {:?}", seat::person_keys(&c, law, &DictCut, k, &crate::seat::Place::Any)));
        out.push(format!("ever {k}: {:?}", seat::person_keys_ever(&c, law, &DictCut, k)));
    }
    let room = Obj::Row("rm1".to_string());
    out.push(format!("members: {:?}", Seats::new(&c, law, &DictCut, None).holders("member", &room, None)));
    out
}

/// `read` with the kept readings, and again with them all read anew: the answers must be the same.
fn same_both_ways<T: PartialEq + core::fmt::Debug>(what: &str, seed: u64, read: impl Fn() -> T) {
    let kept = read();
    let anew = old_reading::with(&read);
    assert_eq!(kept, anew, "{what}: seed {seed}: the kept readings answer otherwise than reading each again");
}

#[test]
fn a_persons_device_list_is_read_the_same_kept_or_not() {
    let (refs, list, room) = objects("roster_change.json", "cycles");
    let law = common::seat_law(&common::fixture("roster_change.json"));
    let mut landed = 0;
    for seed in 0..cases() {
        let mut rng = Lcg(seed * 7919 + 1);
        let (rows, keys) = device_rows(&mut rng, &list, &room, &refs);
        same_both_ways("device list", seed, || read_lists(&rows, &law, &keys));
        // (a reading where a change landed: the lists that only answer "nobody" would make the test say nothing)
        if read_lists(&rows, &law, &keys).iter().any(|l| l.starts_with("keys g1") && l.contains("\"c")) {
            landed += 1;
        }
    }
    assert!(landed > cases() / 10, "{landed} of {} inputs landed a device: the inputs say too little", cases());
}

/// A commit over a person's devices: a chain of adds (each counted by the devices before), vouches of random devices, some of them replaced, withdrawn or
/// lapsed, a device key revoked, and a commit that names its tree. Returns the rows and the devices.
fn commit_rows(
    rng: &mut Lcg,
    refs: &BTreeMap<StdString, StdString>,
    list: &str,
    room: &str,
) -> (Vec<TRow>, Vec<StdString>) {
    let mut rows: Vec<StdString> = alloc::vec![
        format!(
            r#"{{"conf":"self","consensus_protocol":"majority","cosigners":["b"],"family":"offer","id":"f","kind":"offer","names":[],"obj":{room},"on":[["seat","a","member","f"],["seat","b","member","f"]],"scope":"member","signer":"a","to":["a","b"]}}"#
        ),
        format!(
            r#"{{"asserted_at":0,"expires_at":2592000,"family":"proposal","head":["f"],"id":"pp~addp~p1","kind":"proposal","names":["f"],"obj":{room},"role":null,"signer":"a","to":["p1"]}}"#
        ),
        format!(
            r#"{{"answers":"pp~addp~p1","family":"accept","id":"pa~addp~p1","kind":"accept","names":["pp~addp~p1"],"obj":{room},"of":null,"on":[["seat","p1","member","f"]],"scope":"member","signer":"p1"}}"#
        ),
        format!(
            r#"{{"asserted_at":1,"conf":"group","cosigners":["p1","a","b"],"family":"offer","head":["f"],"id":"addp","kind":"offer","names":["f","pa~addp~p1"],"obj":{room},"on":[["seat","p1","member","f"]],"scope":"member","signer":"a","to":["p1"]}}"#
        ),
        format!(
            r#"{{"conf":"self","family":"offer","id":"S","kind":"offer","names":[],"obj":{list},"on":[["seat","p1","self","S"]],"scope":"self","signer":"p1","to":["p1"]}}"#
        ),
    ];
    let n = 1 + rng.next(5) as usize;
    let devices: Vec<StdString> = (1..=n).map(|i| format!("d{i}")).collect();
    let mut last = StdString::from("S");
    let mut chain = alloc::vec![last.clone()];
    for i in 1..=n {
        let prev = if rng.coin(75) { last.clone() } else { chain[rng.next(chain.len() as u64) as usize].clone() };
        let cos = if rng.coin(85) { devices[..i].to_vec() } else { rng.some_of(&devices[..i]) };
        rows.push(format!(
            r#"{{"conf":"group","cosigners":[{}],"counted":"self","family":"offer","head":["{prev}"],"id":"a{i}","kind":"offer","names":["{prev}"],"obj":{list},"on":[["seat","d{i}","self","S"]],"policy":"self_roster_add","scope":"self","signer":"p1","to":["d{i}"]}}"#,
            quoted(&cos)
        ));
        last = format!("a{i}");
        chain.push(last.clone());
    }
    // the vouches: one or two of a device, built on a random change, a later one replacing an earlier
    let mut vouches: Vec<(StdString, StdString)> = Vec::new();
    for d in &devices {
        for round in 0..1 + rng.next(2) {
            let id = format!("v{}_{round}", &d[1..]);
            let on = if rng.coin(70) { last.clone() } else { chain[rng.next(chain.len() as u64) as usize].clone() };
            let names = match vouches.iter().rev().find(|(dd, _)| dd == d) {
                Some((_, old)) if rng.coin(70) => format!("\"{on}\",\"{old}\""),
                _ => format!("\"{on}\""),
            };
            let until = 2 + rng.next(14);
            let signer = if rng.coin(8) { "zz".to_string() } else { d.clone() };
            rows.push(format!(
                r#"{{"family":"leaf_vouch","id":"{id}","kind":"leaf_vouch","member":"p1","names":[{names}],"room":{room},"signer":"{signer}","valid_from":0,"valid_until":{until}}}"#
            ));
            vouches.push((d.clone(), id));
        }
    }
    let mut extra: Vec<StdString> = Vec::new();
    for (d, v) in &vouches {
        if rng.coin(12) {
            extra.push(format!(r#"{{"family":"leaf_withdraw","id":"w{v}","kind":"leaf_withdraw","names":["{v}"],"signer":"{d}","target":"{v}"}}"#));
        }
    }
    if rng.coin(15) {
        let d = &devices[rng.next(n as u64) as usize];
        extra.push(format!(r#"{{"family":"revoke","id":"rv_{d}","key":"{d}","kind":"revoke","names":["{last}"],"ra":3,"signer":"{d}"}}"#));
    }
    rows.extend(extra.iter().cloned());
    rows.push(r#"{"family":"key_package","id":"kp1","kind":"key_package","names":[],"signer":"d1"}"#.to_string());
    let mut names: Vec<StdString> = alloc::vec!["addp".into(), last.clone()];
    names.extend(vouches.iter().map(|(_, v)| v.clone()));
    names.extend(extra.iter().filter_map(|e| e.split("\"id\":\"").nth(1)?.split('"').next().map(|s| s.to_string())));
    rows.push(format!(
        r#"{{"asserted_at":5,"cites":["kp1"],"digest":7,"family":"commit","further":[],"head":["addp"],"id":"c1","kind":"commit","leaves":[{}],"names":[{}],"prev":null,"room":{room},"signer":"a"}}"#,
        quoted(&devices),
        quoted(&names)
    ));
    let j = common::parse(&format!("[{}]", rows.join(",")));
    (rows_with_refs(j.arr(), refs), devices)
}

fn with_who<T>(f: impl FnOnce(&Parties<'_, StdString, StdString>) -> T) -> T {
    let same = |a: &StdString, b: &StdString| a == b;
    let every = |_: &StdString| true;
    let no_key = |_: &StdString| false;
    let no_id = |_: &StdString| false;
    let no_row = |_: &StdString, _: &StdString| -> Option<StdString> { None };
    let no_owner = |_: &StdString, _: &StdString| -> Option<(StdString, BTreeSet<StdString>)> { None };
    f(&Parties {
        not_affiliation: &every,
        same_person: &same,
        same_author: &same,
        proxy_live: &no_row,
        delegate_live: &no_row,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
        competing: &no_key,
        kept: &no_id,
    })
}

fn read_commit(
    rows: &[TRow],
    law: &SeatLaw,
    devices: &[StdString],
    room: &Obj<StdString, StdString>,
) -> Vec<StdString> {
    let c: Concluded<'_, TRow> = conclude(kept(rows, |_| true), |_| true, None);
    let commit = "c1".to_string();
    let mut out = Vec::new();
    with_who(|who| {
        out.push(format!("members_for_commit: {:?}", members_for_commit(&c, law, &DictCut, who, room, &commit)));
        out.push(format!("vouches_for_commit: {:?}", vouches_for_commit(&c, law, &DictCut, who, room, &commit)));
        out.push(format!("members_at: {:?}", members_at(&c, law, &DictCut, who, room, &commit)));
        for d in devices {
            out.push(format!("live {d}: {:?}", leaf_vouch_live(&c, law, &DictCut, who, room, d, &5)));
        }
    });
    out
}

#[test]
fn a_commits_members_are_read_the_same_kept_or_not() {
    let (refs, list, room_lit) = objects("mls_commit.json", "standing");
    let law = law_of_fixture("mls_commit.json");
    let room = Obj::Row("f".to_string());
    let (mut with_leaves, mut without) = (0, 0);
    for seed in 0..cases() {
        let mut rng = Lcg(seed * 104729 + 3);
        let (rows, devices) = commit_rows(&mut rng, &refs, &list, &room_lit);
        same_both_ways("commit", seed, || read_commit(&rows, &law, &devices, &room));
        if read_commit(&rows, &law, &devices, &room)[0] == "members_for_commit: Ok({})" {
            without += 1;
        } else {
            with_leaves += 1;
        }
    }
    assert!(
        with_leaves > cases() / 5 && without > 0,
        "{with_leaves} commits with leaves, {without} without: the inputs say too little"
    );
}

/// A node's owner bindings, some withdrawn by the owner's key or by another, with a device list of the owner's on some of them.
fn owner_rows(rng: &mut Lcg, refs: &BTreeMap<StdString, StdString>, list: &str) -> (Vec<TRow>, StdString) {
    let node = "n1";
    let lit = refs.iter().find(|(_, v)| v.as_str() == node).map(|(k, _)| k.clone()).expect("the node's reference");
    let mut rows: Vec<StdString> = Vec::new();
    let n = 1 + rng.next(6);
    let lists = rng.coin(40);
    if lists {
        rows.push(format!(
            r#"{{"conf":"self","family":"offer","id":"S","kind":"offer","names":[],"obj":{list},"on":[["seat","o1","self","S"]],"scope":"self","signer":"o1","to":["o1"]}}"#
        ));
        rows.push(format!(
            r#"{{"conf":"group","cosigners":["o1","x1"],"counted":"self","family":"offer","head":["S"],"id":"s1","kind":"offer","names":["S"],"obj":{list},"on":[["seat","x1","self","S"]],"policy":"self_roster_add","scope":"self","signer":"o1","to":["x1"]}}"#
        ));
    }
    let ident = refs.iter().find(|(_, v)| v.as_str() == "o1").map(|(k, _)| k.clone()).expect("the owner's reference");
    rows.push(format!(
        r#"{{"conf":"self","family":"offer","id":"ru~o1","identity":["user"],"kind":"offer","names":[],"obj":"{ident}","on":[["seat","o1","registered","o1"]],"scope":"registered","signer":"o1","to":["o1"]}}"#
    ));
    let mut ids = Vec::new();
    for i in 0..n {
        let owner = if rng.coin(85) { "o1".to_string() } else { "o2".to_string() };
        let id = format!("b{i}");
        rows.push(format!(
            r#"{{"author":"{owner}","conf":"self","cosigners":["{owner}"],"family":"offer","id":"{id}","kind":"offer","names":["ru~o1"],"obj":"{lit}","on":[["seat","{owner}","owner","{node}"]],"scope":"owner","signer":"{node}","to":["{owner}"]}}"#
        ));
        ids.push((id, owner));
    }
    for (id, owner) in &ids {
        if rng.coin(55) {
            let who = match rng.next(4) {
                0 => node.to_string(),
                1 => "x1".to_string(),
                2 => "zz".to_string(),
                _ => owner.clone(),
            };
            rows.push(format!(
                r#"{{"family":"withdraw","id":"w{id}","kind":"withdraw","names":["{id}"],"signer":"{who}","target":"{id}"}}"#
            ));
        }
    }
    let j = common::parse(&format!("[{}]", rows.join(",")));
    (rows_with_refs(j.arr(), refs), node.to_string())
}

fn read_owner(rows: &[TRow], law: &SeatLaw, node: &StdString) -> Vec<StdString> {
    let c = conclude(kept(rows, |_| true), |_| true, None);
    let at = Obj::Key(node.clone());
    let s = Seats::new(&c, law, &DictCut, None);
    alloc::vec![
        format!("holders: {:?}", s.holders("owner", &at, None)),
        format!("one: {:?}", s.one("owner", &at)),
        format!("owner: {:?}", s.owner(node)),
    ]
}

#[test]
fn an_owners_bindings_are_read_the_same_kept_or_not() {
    let fx = common::fixture("owner_lane.json");
    let mut refs: BTreeMap<StdString, StdString> =
        fx.at("binding").arr()[0].at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let law = law_of_fixture("owner_lane.json");
    let (more, list, _) = objects("roster_change.json", "cycles");
    refs.extend(more);
    let mut with_owner = 0;
    for seed in 0..cases() {
        let mut rng = Lcg(seed * 1299709 + 5);
        let (rows, node) = owner_rows(&mut rng, &refs, &list);
        same_both_ways("owner", seed, || read_owner(&rows, &law, &node));
        if !read_owner(&rows, &law, &node)[2].ends_with("None") {
            with_owner += 1;
        }
    }
    // (the reading asks who the keys are: J is the fixtures' row value, named here so the test's rows are the tests' rows)
    let _ = J::Null;
    assert!(with_owner > 0, "no input had an owner");
}

/// Every case of the fixtures that hold rows (the cases the models' checks are made of: forks, voids, landings, acknowledgements, revocations), each read
/// for every key in it and for every seat it places, kept and anew. Where a case's rows or law are in a shape this reading does not take, the case is left out
/// (`skipped`), and the test says how many were read.
#[test]
fn the_cases_of_the_fixtures_are_read_the_same_kept_or_not() {
    use crate::seat::SeatRow;
    let files = [
        "roster_change.json",
        "device_list.json",
        "key_person.json",
        "key_kind.json",
        "key_end_counts.json",
        "links.json",
        "acts_person.json",
        "author_device.json",
        "mls.json",
        "mls_commit.json",
        "mls_m11.json",
        "mls_m13.json",
        "mls_m2.json",
        "owner_lane.json",
        "resignation.json",
        "private_room.json",
        "roster_merge.json",
        "self_line.json",
    ];
    let cap = cases() as usize;
    let (mut read, mut skipped) = (0usize, 0usize);
    for file in files {
        let fx = common::fixture(file);
        let law = match fx.get("law") {
            Some(l) => std::panic::catch_unwind(core::panic::AssertUnwindSafe(|| common::law_of(l))).ok(),
            None => std::panic::catch_unwind(core::panic::AssertUnwindSafe(|| common::seat_law(&fx))).ok(),
        };
        let Some(law) = law else {
            skipped += 1;
            continue;
        };
        let mut taken = 0usize;
        for v in fx.obj().values() {
            let J::Arr(list) = v else { continue };
            for case in list {
                let (Some(J::Arr(js)), Some(J::Obj(_))) = (case.get("rows"), case.get("refs")) else { continue };
                if taken >= cap {
                    break;
                }
                let refs: BTreeMap<StdString, StdString> =
                    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
                let rows = std::panic::catch_unwind(core::panic::AssertUnwindSafe(|| rows_with_refs(js, &refs)));
                let Ok(rows) = rows else {
                    skipped += 1;
                    continue;
                };
                taken += 1;
                let keys: BTreeSet<StdString> = rows
                    .iter()
                    .flat_map(|r| {
                        core::iter::once(SeatRow::author(r).cloned().unwrap_or_default())
                            .chain(core::iter::once(r.signer.clone()))
                            .chain(SeatRow::to(r).iter().cloned())
                            .chain(SeatRow::cosigners(r).iter().cloned())
                    })
                    .collect();
                let room = case.get("room").or(case.get("obj")).and_then(|r| {
                    if let J::Str(s) = r {
                        Some(s.clone())
                    } else {
                        None
                    }
                });
                let commit = case.get("commit").and_then(|r| if let J::Str(s) = r { Some(s.clone()) } else { None });
                let battery = || {
                    // (a law or a row that a reading refuses by panicking is the same panic both ways: it is left out, never read)
                    std::panic::catch_unwind(core::panic::AssertUnwindSafe(|| {
                        let c = conclude(kept(&rows, |_| true), |_| true, None);
                        let mut out: Vec<StdString> = Vec::new();
                        for k in &keys {
                            out.push(format!(
                                "keys {k}: {:?}",
                                seat::person_keys(&c, &law, &DictCut, k, &crate::seat::Place::Any)
                            ));
                            out.push(format!("ever {k}: {:?}", seat::person_keys_ever(&c, &law, &DictCut, k)));
                        }
                        let s = Seats::new(&c, &law, &DictCut, None);
                        for k in &keys {
                            out.push(format!("owner {k}: {:?}", s.owner(k)));
                        }
                        for r in &rows {
                            if let (Some(o), Some(sc)) = (SeatRow::obj(r), SeatRow::scope(r)) {
                                out.push(format!("holders {}: {:?}", r.id, s.holders(sc, &o, None)));
                            }
                        }
                        if let (Some(room), Some(commit)) = (&room, &commit) {
                            let room = Obj::Row(room.clone());
                            with_who(|who| {
                                out.push(format!("{:?}", members_for_commit(&c, &law, &DictCut, who, &room, commit)));
                                out.push(format!("{:?}", vouches_for_commit(&c, &law, &DictCut, who, &room, commit)));
                                out.push(format!("{:?}", members_at(&c, &law, &DictCut, who, &room, commit)));
                            });
                        }
                        out
                    }))
                    .ok()
                };
                let now = battery();
                let then = old_reading::with(battery);
                assert_eq!(
                    now,
                    then,
                    "{file}: {:?}: the kept readings answer otherwise than reading each again",
                    case.get("name")
                );
                if now.is_some() {
                    read += 1;
                } else {
                    skipped += 1;
                }
            }
        }
    }
    assert!(read > 500, "{read} cases read, {skipped} left out: the fixtures were not found");
    std::println!("{read} fixture cases read kept and anew, {skipped} left out");
}

/// The long form: ten times the inputs. `cargo test --release kept_tests -- --ignored`: about a minute.
#[test]
#[ignore]
fn the_kept_readings_over_ten_times_the_inputs() {
    std::env::set_var("KEPT_CASES", "1200");
    a_persons_device_list_is_read_the_same_kept_or_not();
    a_commits_members_are_read_the_same_kept_or_not();
    an_owners_bindings_are_read_the_same_kept_or_not();
    the_cases_of_the_fixtures_are_read_the_same_kept_or_not();
}

#[allow(dead_code)]
fn _types(_: BTreeSet<String>) {}
