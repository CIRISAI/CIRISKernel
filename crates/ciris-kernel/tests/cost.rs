//! What the public functions cost at growing sizes (criterion 4 of the 1.0 freeze: "a bench for every costly function").
//!
//! Every test is `#[ignore]`, so the ordinary suite does not pay. Run: `cargo test --release --test cost -- --ignored --nocapture`.
//! Each bench prints one line, `BENCH<TAB>function<TAB>shape<TAB>n=ms,n=ms,...<TAB>exponent`, from which `evidence/bench.tsv` is
//! filled (`tools/bench_table.py --fill`). The exponent is the slope between the two largest sizes run (log of the ratio of the times over
//! log of the ratio of the sizes). A size runs only if the one before took less than `COST_BUDGET_SECS` (default 20), so a blow-up ends
//! the line and does not run on; the last size run is the last one printed. No dependency: the clock is `std::time::Instant`.
//! `KERNEL_NO_TIME_BOUND` is the existing bound's switch (tests/seat.rs); these benches assert no time, only answers.
#![allow(dead_code, unused_imports, unused_macros, clippy::type_complexity)]

mod common;
#[path = "common/dag.rs"]
mod dag;

use ciris_kernel::audience::{family_in, FamilyMatch, FamilyPlacement, FAMILIES};
use ciris_kernel::cut::WithRosters;
use ciris_kernel::epoch::{grants_owed, mints, next_epoch, rotation_due, Archive, EpochGrant, OwedGrant, VoiceKeys};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::owed::{occurrences_owed, Device, Held, Place};
use ciris_kernel::seat::{person_keys, seat_rule, Obj, RosterMemo, SeatLaw, Seats};
use ciris_kernel::session::{holder, SessionRow};
use ciris_kernel::window::{self, LoneAdmission, WindowSpec};
use common::*;
use std::collections::BTreeMap;
use std::time::{Duration, Instant};

fn budget() -> Duration {
    Duration::from_secs(std::env::var("COST_BUDGET_SECS").ok().and_then(|s| s.parse().ok()).unwrap_or(20))
}

/// The sizes a bench runs: the list in the environment variable `var` (comma separated), else `default`.
fn sizes_from_env(var: &str, default: &[usize]) -> Vec<usize> {
    std::env::var(var)
        .ok()
        .map(|v| v.split(',').filter_map(|x| x.trim().parse().ok()).collect())
        .unwrap_or_else(|| default.to_vec())
}

/// Run `f(n)` (it returns the time it measured, for the part it times) for each size, ascending, while the last took less than the
/// budget; print the line.
fn bench(function: &str, shape: &str, sizes: &[usize], mut f: impl FnMut(usize) -> Duration) {
    let mut done: Vec<(usize, Duration)> = Vec::new();
    for &n in sizes {
        let t = f(n);
        done.push((n, t));
        if t > budget() {
            break;
        }
    }
    let times: Vec<String> = done.iter().map(|(n, t)| format!("{n}={:.3}", t.as_secs_f64() * 1e3)).collect();
    let growth = match done.as_slice() {
        [.., (n1, t1), (n2, t2)] if t1.as_nanos() > 0 => {
            format!("{:.2}", (t2.as_secs_f64() / t1.as_secs_f64()).ln() / (*n2 as f64 / *n1 as f64).ln())
        }
        _ => "-".to_string(),
    };
    println!("BENCH\t{function}\t{shape}\t{}\t{growth}", times.join(","));
}

/// The best of `reps` runs of `f` (a short function is timed over many runs, and the least is taken).
fn best(reps: usize, mut f: impl FnMut()) -> Duration {
    (0..reps)
        .map(|_| {
            let t = Instant::now();
            f();
            t.elapsed()
        })
        .min()
        .unwrap_or_default()
}

// ---- a chain of lone admissions (layers::conclude, window::lone_admission, Seats::holders) -------------------------------------------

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

/// The three parts of reading a chain, each timed: `conclude`, `window::lone_admission` for the last proposal, `Seats::holders`.
fn lone_chain(law: &SeatLaw, n: usize, removed: bool) -> [Duration; 3] {
    let hex = format!("{:064x}", 7);
    let refs: BTreeMap<String, String> = [(format!("-16|{hex}"), "g".to_string())].into_iter().collect();
    let js: Vec<J> = chain(n, &hex, removed).iter().map(|t| parse(t)).collect();
    let rows = rows_with_refs(&js, &refs);
    let tables = |_w: &String| -> Option<WindowSpec<i64>> { None };
    let t0 = Instant::now();
    let c = conclude(
        kept(&rows, |_| true),
        |p| window::rule(p, &tables, law, &DictCut).unwrap_or_else(|| seat_rule(p, law, &DictCut, &|_| true)),
        None,
    );
    let t1 = Instant::now();
    let got = window::lone_admission(&c, law, &DictCut, &format!("p{}", n - 1), &[]);
    let t2 = Instant::now();
    let mem = Seats::new(&c, law, &DictCut, None).holders("member", &Obj::Row("g".to_string()), None);
    let t3 = Instant::now();
    assert!(matches!(got, LoneAdmission::Seats(_)), "n = {n}: {got:?}");
    assert!(mem.contains("A") && mem.contains("X"));
    assert_eq!(mem.contains("K0"), !removed);
    [t1 - t0, t2 - t1, t3 - t2]
}

fn lone(removed: bool) {
    let law = law_of(fixture("family_lone_admit.json").at("law"));
    let shape =
        if removed { "a chain of n lone admissions, each removed again" } else { "a chain of n lone admissions" };
    // one run of the chain gives the three timings: run the sizes once, keep the parts, print a line for each
    let mut all: Vec<(usize, [Duration; 3])> = Vec::new();
    for n in sizes_from_env("COST_CHAIN_SIZES", &[10, 20, 30, 100, 300]) {
        let t = lone_chain(&law, n, removed);
        let total: Duration = t.iter().sum();
        all.push((n, t));
        if total > budget() {
            break;
        }
    }
    let sizes: Vec<usize> = all.iter().map(|(n, _)| *n).collect();
    for (k, name) in ["layers::conclude", "window::lone_admission", "seat::Seats::holders"].iter().enumerate() {
        let mut it = all.iter();
        bench(name, shape, &sizes, |n| {
            let (m, t) = it.next().expect("size");
            assert_eq!(*m, n);
            t[k]
        });
    }
}

#[test]
#[ignore]
fn cost_lone_admissions() {
    lone(false);
}

#[test]
#[ignore]
fn cost_lone_admissions_removed() {
    lone(true);
}

// ---- audience::family_in: n family patterns ---------------------------------------------------------------------------------------

/// `audience::matches` as it was before issue 116 (two `Vec`s of segments per pattern tried), kept here as the reference "before".
fn matches_before(pattern: &str, name: &str) -> Option<usize> {
    let p: Vec<&str> = pattern.split(':').collect();
    let n: Vec<&str> = name.split(':').collect();
    let (p, n) = if p.last() == Some(&"*") {
        if n.len() < p.len() {
            return None;
        }
        (&p[..p.len() - 1], &n[..p.len() - 1])
    } else if p.len() != n.len() {
        return None;
    } else {
        (&p[..], &n[..])
    };
    let mut lit = 0;
    for (a, b) in p.iter().zip(n) {
        if a.starts_with('{') && a.ends_with('}') {
            continue;
        }
        if a != b {
            return None;
        }
        lit += 1;
    }
    Some(lit)
}

fn table_of(n: usize) -> Vec<(&'static str, FamilyPlacement)> {
    let cell = FAMILIES[0].1;
    (0..n)
        .map(|i| {
            let p: &'static str = Box::leak(format!("fam{i}:{{kind}}:sub{}:*", i % 7).into_boxed_str());
            (p, cell)
        })
        .collect()
}

const LOOKUPS: usize = 200;

#[test]
#[ignore]
fn cost_family_in() {
    let shape = "a table of n patterns of four segments, 200 names asked (ms for the 200)";
    let names: Vec<String> =
        (0..LOOKUPS).map(|i| format!("fam{}:x:sub{}:y:z", (i * 37) % 1000, (i * 37) % 7)).collect();
    bench("audience::family_in", shape, &[10, 100, 1000, 10000], |n| {
        let t = table_of(n);
        best(5, || {
            for nm in &names {
                std::hint::black_box(family_in(&t, nm));
            }
        })
    });
    // the same loop over the pattern matcher as it was before issue 116: the numbers "before"
    bench("audience::family_in (before issue 116, as kept in this bench)", shape, &[10, 100, 1000, 10000], |n| {
        let t = table_of(n);
        best(5, || {
            for nm in &names {
                let mut best_k: Option<usize> = None;
                for f in &t {
                    if let Some(k) = matches_before(f.0, nm) {
                        best_k = Some(best_k.map_or(k, |b| b.max(k)));
                    }
                }
                std::hint::black_box(best_k);
            }
        })
    });
    // and the real table, the way a host asks it
    let real: Vec<String> = FAMILIES.iter().map(|f| f.0.replace(['{', '}'], "").replace('*', "x:y")).collect();
    bench("audience::family_of", "the 200 names of the real table, each asked (ms for all)", &[1], |_| {
        best(20, || {
            for nm in real.iter().take(LOOKUPS) {
                std::hint::black_box(ciris_kernel::audience::family_of(nm));
            }
        })
    });
}

// ---- epoch: n grants -------------------------------------------------------------------------------------------------------------

#[derive(Debug)]
struct Grant {
    id: String,
    minter: String,
    epoch: u64,
    recipient: String,
}

impl EpochGrant for Grant {
    type Id = String;
    type Group = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn community(&self) -> &String {
        static R: std::sync::OnceLock<String> = std::sync::OnceLock::new();
        R.get_or_init(|| "r".to_string())
    }
    fn minter(&self) -> &String {
        &self.minter
    }
    fn epoch(&self) -> u64 {
        self.epoch
    }
    fn recipient(&self) -> Option<&String> {
        Some(&self.recipient)
    }
}

impl OwedGrant for Grant {
    fn asserted_at(&self) -> i64 {
        i64::try_from(self.epoch).unwrap_or(0)
    }
}

/// n members, each granted each of n epochs minted by `A`: n squared rows.
fn grants(n: usize) -> (Vec<Grant>, Vec<VoiceKeys<String>>) {
    let mut rows = Vec::new();
    for e in 1..=n {
        for k in 0..n {
            rows.push(Grant {
                id: format!("g{e}_{k}"),
                minter: "A".into(),
                epoch: e as u64,
                recipient: format!("K{k}"),
            });
        }
    }
    let mut roster: Vec<VoiceKeys<String>> =
        (0..n).map(|k| VoiceKeys { voice: format!("K{k}"), keys: vec![format!("K{k}")] }).collect();
    roster.push(VoiceKeys { voice: "A".into(), keys: vec!["A".into()] });
    (rows, roster)
}

#[test]
#[ignore]
fn cost_epoch() {
    let shape = "n members and n epochs (n squared grant rows), every key asked";
    bench("epoch::grants_owed", shape, &[10, 30, 100, 300], |n| {
        let (rows, roster) = grants(n);
        let refs: Vec<&Grant> = rows.iter().collect();
        let targets: Vec<(String, String)> =
            roster.iter().flat_map(|v| v.keys.iter().map(|k| (v.voice.clone(), k.clone()))).collect();
        let t = Instant::now();
        let a = grants_owed(&refs, &"r".to_string(), &"A".to_string(), &roster, &targets, Archive::Retain, 0);
        let d = t.elapsed();
        assert_eq!(a.answers.len(), n + 1);
        d
    });
    bench("epoch::mints", shape, &[10, 30, 100, 300], |n| {
        let (rows, _) = grants(n);
        let refs: Vec<&Grant> = rows.iter().collect();
        let t = Instant::now();
        let m = mints(&refs, &"r".to_string());
        let d = t.elapsed();
        assert_eq!(m.len(), n);
        d
    });
    bench("epoch::next_epoch", shape, &[10, 30, 100, 300], |n| {
        let (rows, _) = grants(n);
        let refs: Vec<&Grant> = rows.iter().collect();
        let t = Instant::now();
        let e = next_epoch(&refs, &"r".to_string(), &"A".to_string());
        let d = t.elapsed();
        assert_eq!(e.epoch, n as u64 + 1);
        d
    });
    bench("epoch::rotation_due", "one mint of n rows, n entitled keys", &[10, 100, 1000, 10000], |n| {
        let (mut rows, _) = grants(1);
        for k in 1..n {
            rows.push(Grant { id: format!("x{k}"), minter: "A".into(), epoch: 1, recipient: format!("K{k}") });
        }
        let refs: Vec<&Grant> = rows.iter().collect();
        let ms = mints(&refs, &"r".to_string());
        let ent = |k: &String| k == "A" || k.starts_with('K');
        best(5, || {
            std::hint::black_box(rotation_due(&ms[0], &ent));
        })
    });
}

// ---- owed: n devices and n contacts ----------------------------------------------------------------------------------------------

#[test]
#[ignore]
fn cost_owed() {
    bench(
        "owed::occurrences_owed",
        "n devices, n contacts, none held (n squared rows owed)",
        &[10, 30, 100, 300],
        |n| {
            let devices: Vec<Device<String>> =
                (0..n).map(|i| Device { key: format!("D{i}"), first: false, pair_row: false }).collect();
            let places: Vec<Place<String, String>> =
                (0..n).map(|i| Place { contact: format!("C{i}"), binding: format!("b{i}") }).collect();
            let held: Vec<Held<String, String>> = Vec::new();
            let t = Instant::now();
            let o = occurrences_owed(&devices, &places, &held);
            let d = t.elapsed();
            assert_eq!(o.owed.len(), n * n);
            d
        },
    );
    bench("owed::occurrences_owed (held)", "n devices, n contacts, every row held", &[10, 30, 100, 300], |n| {
        let devices: Vec<Device<String>> =
            (0..n).map(|i| Device { key: format!("D{i}"), first: false, pair_row: false }).collect();
        let places: Vec<Place<String, String>> =
            (0..n).map(|i| Place { contact: format!("C{i}"), binding: format!("b{i}") }).collect();
        let held: Vec<Held<String, String>> = (0..n)
            .flat_map(|i| (0..n).map(move |j| Held { device: format!("D{i}"), contact: format!("C{j}"), half: None }))
            .collect();
        let t = Instant::now();
        let o = occurrences_owed(&devices, &places, &held);
        let d = t.elapsed();
        assert!(o.owed.is_empty());
        d
    });
}

// ---- session::holder: n claims ---------------------------------------------------------------------------------------------------

struct Claim {
    id: String,
    key: String,
    at: i64,
    sup: Option<String>,
}

impl SessionRow for Claim {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn signer(&self) -> &String {
        &self.key
    }
    fn subject(&self) -> &String {
        &self.key
    }
    fn has_key_members(&self) -> bool {
        true
    }
    fn claimed_at(&self) -> i64 {
        self.at
    }
    fn valid_until(&self) -> Option<i64> {
        Some(self.at + 80_000_000)
    }
    fn held_since(&self) -> Option<i64> {
        self.sup.as_ref().map(|_| 0)
    }
    fn supersedes(&self) -> Option<&String> {
        self.sup.as_ref()
    }
}

#[test]
#[ignore]
fn cost_session() {
    bench("session::holder", "n claims by n keys", &[10, 100, 1000, 10000], |n| {
        let rows: Vec<Claim> =
            (0..n).map(|i| Claim { id: format!("c{i}"), key: format!("K{i}"), at: i as i64, sup: None }).collect();
        best(3, || {
            std::hint::black_box(holder(&rows, n as i64 + 1));
        })
    });
    bench("session::holder (renewals)", "one claim renewed n times in a chain", &[10, 100, 1000, 10000], |n| {
        let rows: Vec<Claim> = (0..n)
            .map(|i| Claim {
                id: format!("c{i}"),
                key: "K".into(),
                at: i as i64,
                sup: if i == 0 { None } else { Some(format!("c{}", i - 1)) },
            })
            .collect();
        best(3, || {
            std::hint::black_box(holder(&rows, n as i64 + 1));
        })
    });
}

// ---- a device list with n one-day changes, each built on the one before (CIRISKernel#203) -----------------------------------------

/// One person `g1`'s list `S`, a key `k1` on it, and `n` one-day additions of a device (`q0`, `q1`, ...), each named by the landing of the one
/// before: the shape of `roster_change.json`'s `chains`, grown to any length.
fn device_list(n: usize) -> Vec<String> {
    let (hs, hr) = (format!("{:064x}", 0x2e19), format!("{:064x}", 0xfaf7));
    let (os, or) = (format!("[-16,\"{hs}\"]"), format!("[-16,\"{hr}\"]"));
    let mut rows = vec![
        format!("{{\"conf\":\"self\",\"family\":\"offer\",\"id\":\"S\",\"kind\":\"offer\",\"names\":[],\"obj\":{os},\"on\":[[\"seat\",\"g1\",\"self\",\"S\"]],\"scope\":\"self\",\"signer\":\"g1\",\"to\":[\"g1\"]}}"),
        format!("{{\"conf\":\"group\",\"cosigners\":[\"k1\"],\"counted\":\"self\",\"family\":\"offer\",\"head\":[\"S\"],\"id\":\"d1\",\"kind\":\"offer\",\"names\":[\"S\"],\"obj\":{os},\"on\":[[\"seat\",\"k1\",\"self\",\"S\"]],\"policy\":\"self_roster_add\",\"scope\":\"self\",\"signer\":\"g1\",\"to\":[\"k1\"]}}"),
        format!("{{\"conf\":\"self\",\"consensus_protocol\":\"majority\",\"cosigners\":[],\"family\":\"offer\",\"id\":\"rm1\",\"kind\":\"offer\",\"names\":[],\"obj\":{or},\"on\":[[\"seat\",\"g1\",\"member\",\"rm1\"]],\"scope\":\"member\",\"signer\":\"g1\",\"to\":[\"g1\"]}}"),
    ];
    for i in 0..n {
        let (head, names) = if i == 0 {
            ("d1".to_string(), "\"d1\",\"rm1\"".to_string())
        } else {
            (format!("L{}", i - 1), format!("\"L{}\"", i - 1))
        };
        rows.push(format!("{{\"conf\":\"group\",\"cosigners\":[\"n{i}\"],\"counted\":\"self\",\"family\":\"offer\",\"head\":[\"{head}\"],\"id\":\"q{i}\",\"kind\":\"offer\",\"names\":[{names}],\"obj\":{os},\"on\":[[\"seat\",\"n{i}\",\"self\",\"S\"]],\"policy\":\"self_roster_add\",\"scope\":\"self\",\"signer\":\"k1\",\"slot\":[\"win\",\"q{i}\"],\"to\":[\"n{i}\"],\"window\":\"self_roster_add\"}}"));
        rows.push(format!("{{\"at\":0,\"family\":\"receipt\",\"id\":\"r{i}\",\"kind\":\"receipt\",\"names\":[\"q{i}\"],\"of\":\"q{i}\",\"signer\":\"k1\"}}"));
        rows.push(format!("{{\"at\":86400,\"cuts\":[[\"win\",\"q{i}\"]],\"family\":\"landing\",\"id\":\"L{i}\",\"kind\":\"landing\",\"names\":[\"r{i}\"],\"of\":\"q{i}\",\"receipt\":\"r{i}\",\"says\":\"landed\",\"signer\":\"k1\"}}"));
    }
    rows
}

#[test]
#[ignore]
fn cost_device_list() {
    let law = seat_law(&fixture("roster_change.json"));
    let hex = |h: u64| format!("{h:064x}");
    let refs: BTreeMap<String, String> =
        [(format!("-16|{}", hex(0x2e19)), "S".to_string()), (format!("-16|{}", hex(0xfaf7)), "rm1".to_string())]
            .into_iter()
            .collect();
    let mut all: Vec<(usize, [Duration; 2])> = Vec::new();
    for n in sizes_from_env("COST_LIST_SIZES", &[5, 10, 20, 30, 100]) {
        let js: Vec<J> = device_list(n).iter().map(|t| parse(t)).collect();
        let rows = rows_with_refs(&js, &refs);
        let memo = RosterMemo::default();
        let hands = WithRosters::new(&DictCut, &memo);
        let t0 = Instant::now();
        let c = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &hands, &|_| true), None);
        let t1 = Instant::now();
        let keys = person_keys(&c, &law, &hands, &"g1".to_string());
        let t2 = Instant::now();
        assert_eq!(keys.len(), n + 2, "n = {n}: g1, k1 and the {n} devices");
        all.push((n, [t1 - t0, t2 - t1]));
        if t1 - t0 + (t2 - t1) > budget() {
            break;
        }
    }
    let sizes: Vec<usize> = all.iter().map(|(n, _)| *n).collect();
    for (k, name) in ["layers::conclude", "seat::person_keys"].iter().enumerate() {
        let mut it = all.iter();
        bench(name, "a person's list with n one-day changes, each built on the one before", &sizes, |n| {
            let (m, t) = it.next().expect("size");
            assert_eq!(*m, n);
            t[k]
        });
    }
}
