//! The kernel functions persist calls, at roster and row sizes 3, 16, 128, 1,024 and 16,384, with no
//! dependency (the crate has none, and CI runs `--offline`). The rows are shaped as persist's adapter
//! presents them (`src/kernel/` in CIRISPersist: a 32-byte row id, a `String` key, the seat fields).
//!
//!     cargo run --release --example persist_paths [filter | =name] [--sizes 3,16,128] [--list]
//!
//! A filter runs the benches whose names contain it; `=name` runs that one bench alone, and only its own
//! section's setup (`tools/kernel_bench_ab.py` runs each bench so, in a process of its own).
//!
//! Prints one TSV line per bench: name, size, median nanoseconds per call, samples, iterations per sample,
//! and allocations per call (a counting global allocator). A bench whose next size, read quadratically from
//! its last, would take over two seconds a call is printed as skipped.
//! Every bench computes its answer once before timing and checks the timed calls give the same answer, so
//! a fast wrong path cannot pass unnoticed here either.
#![allow(deprecated)] // left_in_past: measured as persist calls it
#[path = "../tests/common/dag.rs"]
mod dag;
// the tests' one row type (`TRow`), for the reads that take the fixtures' rows: a person's device list, a commit's members
#[allow(dead_code, unused_imports, clippy::all)]
#[path = "../tests/common/mod.rs"]
mod common;

use ciris_kernel::audience;
use ciris_kernel::content;
use ciris_kernel::copy;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::graph::Graph;
use ciris_kernel::head::{self, Entry, Kind, Reading};
use ciris_kernel::held::{Held, HeldSpec, Rules};
use ciris_kernel::held_view::HeldView;
use ciris_kernel::key_end::{self, EndRule, KeyEndRow, Record};
use ciris_kernel::layers::{self, Concluded, Past};
use ciris_kernel::line;
use ciris_kernel::moderation::{self, ModerationRow};
use ciris_kernel::seat::{
    self, group_count, Conf, GroupCount, Obj, Policy, SeatKind, SeatLaw, SeatLine, SeatRow, Seats,
};
use ciris_kernel::trust::{self, Accepts};
use ciris_kernel::window::{self, Base, Clause, How, WinKind, WindowRow, WindowSpec};
use ciris_kernel::{derived, Row};
use std::collections::{BTreeMap, BTreeSet};
use std::hint::black_box;
use std::time::Instant;

type Id = [u8; 32];

/// Counts allocations, so a bench reports allocations per call beside its time.
struct Counting;
static ALLOCS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
unsafe impl std::alloc::GlobalAlloc for Counting {
    unsafe fn alloc(&self, l: std::alloc::Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        unsafe { std::alloc::System.alloc(l) }
    }
    unsafe fn dealloc(&self, p: *mut u8, l: std::alloc::Layout) {
        unsafe { std::alloc::System.dealloc(p, l) }
    }
    unsafe fn realloc(&self, p: *mut u8, l: std::alloc::Layout, n: usize) -> *mut u8 {
        ALLOCS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        unsafe { std::alloc::System.realloc(p, l, n) }
    }
}
#[global_allocator]
static GLOBAL: Counting = Counting;

fn allocs() -> u64 {
    ALLOCS.load(std::sync::atomic::Ordering::Relaxed)
}

fn rid(tag: u8, i: u32) -> Id {
    let mut out = [0u8; 32];
    out[0] = 0xff;
    out[1] = tag;
    out[28..].copy_from_slice(&i.to_be_bytes());
    out
}

fn key(i: usize) -> String {
    format!("urn:ietf:params:oauth:ckt:sha-256:k{i:042}")
}

/// A row as persist's `KRow` presents it.
#[derive(Clone, Debug)]
struct B {
    id: Id,
    names: Vec<Id>,
    signer: String,
    kind: SeatKind,
    to: Vec<String>,
    scope: Option<String>,
    obj: Option<Obj<Id, String>>,
    conf: Option<Conf>,
    cosigners: Vec<String>,
    head: Vec<Id>,
    policy: Option<String>,
    counted: Option<String>,
    need: Option<usize>,
    of: Option<Id>,
    target: Option<Id>,
    win: Option<WinKind>,
    window: Option<String>,
    says: Option<String>,
    receipt: Option<Id>,
    at: Option<i64>,
    rec: Option<(String, i64, Option<i64>)>,
    sigs: Vec<String>,
    protocol: Option<String>,
    answers: Option<Id>,
    expires: Option<i64>,
    asserted: Option<i64>,
}

impl B {
    fn new(id: Id, names: Vec<Id>, signer: String) -> B {
        B {
            id,
            names,
            signer,
            kind: SeatKind::Other,
            to: Vec::new(),
            scope: None,
            obj: None,
            conf: None,
            cosigners: Vec::new(),
            head: Vec::new(),
            policy: None,
            counted: None,
            need: None,
            of: None,
            target: None,
            win: None,
            window: None,
            says: None,
            receipt: None,
            at: None,
            rec: None,
            sigs: Vec::new(),
            protocol: None,
            answers: None,
            expires: None,
            asserted: None,
        }
    }
}

impl Row for B {
    type Id = Id;
    type Key = String;
    fn id(&self) -> &Id {
        &self.id
    }
    fn names(&self) -> &[Id] {
        &self.names
    }
    fn signer(&self) -> &String {
        &self.signer
    }
}

impl SeatRow for B {
    fn duty_holders_carried(&self) -> bool {
        false
    }
    type Word = String;
    fn word(s: &'static str) -> String {
        s.into()
    }
    // an owner binding names its owner in `to`: that key is its author. On every other row the author is not stated
    // (from 0.19.0 a row whose author is another key than its signer is nobody's in a room: reading `to` there made a
    // counted row that seats a key its author)
    fn author(&self) -> Option<&String> {
        if self.scope.as_deref().is_some_and(|s| s == "owner") {
            self.to.first()
        } else {
            None
        }
    }
    fn seat_kind(&self) -> SeatKind {
        self.kind
    }
    fn to(&self) -> &[String] {
        &self.to
    }
    fn scope(&self) -> Option<&String> {
        self.scope.as_ref()
    }
    fn obj(&self) -> Option<Obj<Id, String>> {
        self.obj.clone()
    }
    fn conf(&self) -> Option<Conf> {
        self.conf
    }
    fn cosigners(&self) -> &[String] {
        &self.cosigners
    }
    fn head(&self) -> &[Id] {
        &self.head
    }
    fn policy(&self) -> Option<&String> {
        self.policy.as_ref()
    }
    fn counted(&self) -> Option<&String> {
        self.counted.as_ref()
    }
    fn need(&self) -> Option<usize> {
        self.need
    }
    fn of(&self) -> Option<&Id> {
        self.of.as_ref()
    }
    fn target(&self) -> Option<&Id> {
        self.target.as_ref()
    }
    fn consensus_protocol(&self) -> Option<&String> {
        self.protocol.as_ref()
    }
    fn says(&self) -> Option<&String> {
        self.says.as_ref()
    }
    fn answers(&self) -> Option<&Id> {
        self.answers.as_ref()
    }
    fn expires(&self) -> Option<i64> {
        self.expires
    }
    fn asserted(&self) -> Option<i64> {
        self.asserted
    }
}

impl WindowRow for B {
    type T = i64;
    fn win_kind(&self) -> Option<WinKind> {
        self.win
    }
    fn window(&self) -> Option<&String> {
        self.window.as_ref()
    }
    fn receipt(&self) -> Option<&Id> {
        self.receipt.as_ref()
    }
    fn at(&self) -> Option<i64> {
        self.at
    }
}

impl KeyEndRow for B {
    type T = i64;
    fn record(&self) -> Option<Record<'_, String, i64>> {
        self.rec.as_ref().map(|(k, from, until)| Record {
            key: k,
            from: *from,
            until: *until,
            succ_of: None,
            at_old: None,
            sigs: &self.sigs,
            end: EndRule::Optional,
        })
    }
}

/// Persist's `NoCut`: every row on its signer's key slot, no row a cut.
struct NoCut;
impl CutSpec<B> for NoCut {
    type Slot = String;
    type Say = ();
    fn key_slot(&self, k: &String) -> String {
        k.clone()
    }
    fn on_slots(&self, r: &B) -> BTreeSet<String> {
        std::iter::once(r.signer.clone()).collect()
    }
    fn cuts_of(&self, _r: &B) -> BTreeSet<String> {
        BTreeSet::new()
    }
    fn says(&self, _r: &B) {}
}

/// Persist's `law::seat_law()`.
fn law() -> SeatLaw {
    SeatLaw {
        roster_seats: vec!["member".into(), "founder".into()],
        depth: 1,
        // the benches count votes on a roster: the lock is not read (as the count's own tests state)
        lock: seat::LockLaw::NotRead,
        policy: [
            ("founder_only", Policy::One),
            ("unanimous", Policy::Unanimous),
            ("majority", Policy::Strict(1, 2)),
            ("quorum", Policy::Declared),
            ("weighted", Policy::Weighted),
            // a row counted under the room's declared protocol (the founding record's `consensus_protocol`)
            ("cosigned_act", Policy::Protocol),
        ]
        .iter()
        .map(|(w, p)| (w.to_string(), *p))
        .collect(),
        ..Default::default()
    }
}

/// The newest counted change of [`ballot`]'s roster: its founding record.
fn ballot_head(_n: usize) -> Id {
    rid(0, 0)
}

/// A ballot as a store presents it, by its real rows (the heads ruling of 2026-11-26: no caller-synthesised
/// heads): the founding record `G`, which seats all `n` members, each a cosigner of it (its own yes), and declares
/// the room's `consensus_protocol`; and the counted row `C` at head `[G]`, the newest counted change over the room,
/// with `voices` voices. (A separate admission of the members would need a proposal and an acceptance of each.) `C` seats one more key, so it is proposed to and accepts (`P`, `Q`; CC 3.1.3.2 "Admission"), and `C`
/// names the acceptance. (Since 0.12 a widening seats no key without them: the ballot before that concluded `C`
/// over nothing, and `group_count=seat_rule` failed.)
fn ballot(n: usize, voices: usize, policy: &str) -> Vec<B> {
    let gid = rid(0, 0);
    let members: Vec<String> = (0..n).map(key).collect();
    let g_signer = members[0].clone();
    let mut rows = Vec::with_capacity(4);
    let mut g = B::new(gid, Vec::new(), g_signer.clone());
    g.kind = SeatKind::Offer;
    g.to = members.clone();
    g.cosigners = members[1..].to_vec();
    g.scope = Some("member".into());
    g.obj = Some(Obj::Row(gid));
    g.conf = Some(Conf::Own);
    g.protocol = Some("unanimous".into());
    rows.push(g);
    let head = ballot_head(n);
    let newcomer = key(n + 7);
    let mut p = B::new(rid(4, 0), vec![head], members[0].clone());
    p.kind = SeatKind::Proposal;
    p.to = vec![newcomer.clone()];
    p.obj = Some(Obj::Row(gid));
    p.head = vec![head];
    p.expires = Some(1_000_000_000);
    p.asserted = Some(0);
    rows.push(p);
    let mut q = B::new(rid(5, 0), vec![rid(4, 0)], newcomer.clone());
    q.kind = SeatKind::Accept;
    q.scope = Some("member".into());
    q.obj = Some(Obj::Row(gid));
    q.answers = Some(rid(4, 0));
    rows.push(q);
    let mut c = B::new(rid(3, 0), vec![head, rid(5, 0)], members[0].clone());
    c.asserted = Some(1);
    c.kind = SeatKind::Offer;
    c.to = vec![newcomer];
    c.scope = Some("member".into());
    c.obj = Some(Obj::Row(gid));
    c.conf = Some(Conf::Group);
    c.cosigners = members[1..voices.max(1)].to_vec();
    c.head = vec![head];
    c.policy = Some(policy.into());
    c.counted = Some("member".into());
    rows.push(c);
    rows
}

/// Owner bindings as persist's `owner::owner_rows` presents them: `n` offers of `owner` over the node's key,
/// conferred by the node and accepted by the owner's cosignature; every other one withdrawn by its owner.
fn owner(n: usize) -> Vec<B> {
    let node = key(1_000_000);
    let mut rows = Vec::new();
    for i in 0..n {
        let mut o = B::new(rid(4, i as u32), Vec::new(), node.clone());
        o.kind = SeatKind::Offer;
        o.to = vec![key(i)];
        o.scope = Some("owner".into());
        o.obj = Some(Obj::Key(node.clone()));
        o.conf = Some(Conf::Own);
        o.cosigners = vec![key(i)];
        rows.push(o);
    }
    for i in (0..n).step_by(2) {
        let t = rid(4, i as u32);
        let mut w = B::new(rid(5, i as u32), vec![t], key(i));
        w.kind = SeatKind::Withdraw;
        w.target = Some(t);
        rows.push(w);
    }
    rows
}

/// A person's device list that has had `pairs` changes, each a device added and taken off again, each change counted by
/// two keys and built on the one before (the shape of `roster_change.json`'s `cycles`, and of issue 203): as the
/// tests' rows, so that the row type is the one the tests read.
fn device_list(pairs: usize) -> Vec<common::TRow> {
    let fx = common::fixture("roster_change.json");
    let c0 = &fx.at("cycles").arr()[0];
    let refs: BTreeMap<String, String> =
        c0.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let (mut list_obj, mut room_obj) = (String::new(), String::new());
    for (k, v) in &refs {
        let (_, h) = k.split_once('|').unwrap();
        if v == "S" {
            list_obj = format!("[-16, \"{h}\"]");
        } else {
            room_obj = format!("[-16, \"{h}\"]");
        }
    }
    let mut rows = vec![
        format!(
            r#"{{"conf":"self","family":"offer","id":"S","kind":"offer","names":[],"obj":{list_obj},"on":[["seat","g1","self","S"]],"scope":"self","signer":"g1","to":["g1"]}}"#
        ),
        format!(
            r#"{{"conf":"group","cosigners":["k1"],"counted":"self","family":"offer","head":["S"],"id":"d1","kind":"offer","names":["S"],"obj":{list_obj},"on":[["seat","k1","self","S"]],"policy":"self_roster_add","scope":"self","signer":"g1","to":["k1"]}}"#
        ),
        format!(
            r#"{{"conf":"self","consensus_protocol":"majority","cosigners":[],"family":"offer","id":"rm1","kind":"offer","names":[],"obj":{room_obj},"on":[["seat","g1","member","rm1"]],"scope":"member","signer":"g1","to":["g1"]}}"#
        ),
    ];
    let mut prev = "d1".to_string();
    for i in 0..pairs {
        let names = if i == 0 { r#""d1","rm1""#.to_string() } else { format!(r#""{prev}""#) };
        rows.push(format!(
            r#"{{"conf":"group","cosigners":["k1","c{i}"],"counted":"self","family":"offer","head":["{prev}"],"id":"a{i}","kind":"offer","names":[{names}],"obj":{list_obj},"on":[["seat","c{i}","self","S"]],"policy":"self_roster_add","scope":"self","signer":"g1","to":["c{i}"]}}"#
        ));
        rows.push(format!(
            r#"{{"conf":"group","cosigners":["k1"],"counted":"self","cuts":[["seat","c{i}","self","S"]],"family":"unseat","head":["a{i}"],"id":"e{i}","kind":"unseat","names":["a{i}"],"obj":{list_obj},"policy":"self_roster_evict","says":"out","scope":"self","signer":"g1","to":["c{i}"]}}"#
        ));
        prev = format!("e{i}");
    }
    let j = common::parse(&format!("[{}]", rows.join(",")));
    common::rows_with_refs(j.arr(), &refs)
}

/// A row as `copy::route` reads it (an `AudienceRow`), as the copy tests present one.
struct CopyRow {
    id: String,
    family: String,
    scope: String,
    room: Option<String>,
    signer: String,
    names: Vec<String>,
}

impl audience::AudienceRow for CopyRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &str {
        &self.family
    }
    fn scope(&self) -> &str {
        &self.scope
    }
    fn room(&self) -> Option<&String> {
        self.room.as_ref()
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn named(&self) -> &[String] {
        &[]
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn concluded(&self) -> bool {
        true
    }
}

/// A moderated room of `n` members, one post `c1` of the third, one flag `f1` of it by a moderator, an objection to the flag
/// from each other member, and a report: the shape of `moderation.json`'s lifted item.
fn item_rows(n: usize) -> Vec<common::TRow> {
    let fx = common::fixture("moderation.json");
    let refs: BTreeMap<String, String> =
        fx.at("item_answers").arr()[0].at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let h = refs.keys().next().unwrap().split_once('|').unwrap().1.to_string();
    let obj = format!("[-16, \"{h}\"]");
    let members: Vec<String> = (1..=n.max(4)).map(|i| format!("p{i}")).collect();
    let quote = |v: &[String]| v.iter().map(|x| format!("\"{x}\"")).collect::<Vec<_>>().join(",");
    let on: Vec<String> = members.iter().map(|m| format!("[\"seat\",\"{m}\",\"member\",\"g\"]")).collect();
    let mut rows = vec![
        format!(
            r#"{{"conf":"self","consensus_protocol":"majority","cosigners":[{}],"duty_holders":[["moderate",["p1","p2"]]],"family":"offer","id":"g","kind":"offer","names":[],"obj":{obj},"on":[{}],"scope":"member","signer":"p1","to":[{}]}}"#,
            quote(&members[1..]),
            on.join(","),
            quote(&members)
        ),
        format!(r#"{{"family":"post","id":"c1","kind":"post","names":["g"],"room":{obj},"signer":"p3"}}"#),
        format!(
            r#"{{"family":"content_class:harm","head":["g"],"id":"f1","kind":"content_class:harm","names":["g","c1"],"obj":{obj},"of":"c1","signer":"p1","window":"moderation_overturn"}}"#
        ),
    ];
    for i in 2..=n.max(4) {
        rows.push(format!(
            r#"{{"family":"answer","id":"o{i}","kind":"answer","names":["f1"],"of":"f1","on":[["win","f1"]],"says":"object","signer":"p{i}"}}"#
        ));
    }
    rows.push(format!(
        r#"{{"family":"report","id":"rp","kind":"report","names":["g","c1"],"of":"c1","room":{obj},"signer":"p3"}}"#
    ));
    let j = common::parse(&format!("[{}]", rows.join(",")));
    common::rows_with_refs(j.arr(), &refs)
}

/// A commit over a room whose one member `p1` has a list of `n` devices, each with a vouch, the tree holding all of them (the
/// shape of `mls_commit.json`'s commits).
fn commit_rows(n: usize) -> Vec<common::TRow> {
    let fx = common::fixture("mls_commit.json");
    let c0 = &fx.at("standing").arr()[0];
    let refs: BTreeMap<String, String> =
        c0.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let (mut list_obj, mut room_obj) = (String::new(), String::new());
    for (k, v) in &refs {
        let (_, h) = k.split_once('|').unwrap();
        if v == "S" {
            list_obj = format!("[-16, \"{h}\"]");
        } else {
            room_obj = format!("[-16, \"{h}\"]");
        }
    }
    let mut rows = vec![
        format!(
            r#"{{"conf":"self","consensus_protocol":"majority","cosigners":["b"],"family":"offer","id":"f","kind":"offer","names":[],"obj":{room_obj},"on":[["seat","a","member","f"],["seat","b","member","f"]],"scope":"member","signer":"a","to":["a","b"]}}"#
        ),
        format!(
            r#"{{"asserted_at":0,"expires_at":2592000,"family":"proposal","head":["f"],"id":"pp~addp~p1","kind":"proposal","names":["f"],"obj":{room_obj},"role":null,"signer":"a","to":["p1"]}}"#
        ),
        format!(
            r#"{{"answers":"pp~addp~p1","family":"accept","id":"pa~addp~p1","kind":"accept","names":["pp~addp~p1"],"obj":{room_obj},"of":null,"on":[["seat","p1","member","f"]],"scope":"member","signer":"p1"}}"#
        ),
        format!(
            r#"{{"asserted_at":1,"conf":"group","cosigners":["p1","a","b"],"family":"offer","head":["f"],"id":"addp","kind":"offer","names":["f","pa~addp~p1"],"obj":{room_obj},"on":[["seat","p1","member","f"]],"scope":"member","signer":"a","to":["p1"]}}"#
        ),
        format!(
            r#"{{"conf":"self","family":"offer","id":"S","kind":"offer","names":[],"obj":{list_obj},"on":[["seat","p1","self","S"]],"scope":"self","signer":"p1","to":["p1"]}}"#
        ),
    ];
    for i in 1..=n {
        // each add is counted by the list as it stands: every device on it signs, and the new one
        let prev = if i == 1 { "S".to_string() } else { format!("a{}", i - 1) };
        let co = (1..=i).map(|j| format!("\"d{j}\"")).collect::<Vec<_>>().join(",");
        rows.push(format!(
            r#"{{"conf":"group","cosigners":[{co}],"counted":"self","family":"offer","head":["{prev}"],"id":"a{i}","kind":"offer","names":["{prev}"],"obj":{list_obj},"on":[["seat","d{i}","self","S"]],"policy":"self_roster_add","scope":"self","signer":"p1","to":["d{i}"]}}"#
        ));
        rows.push(format!(
            r#"{{"family":"leaf_vouch","id":"v{i}","kind":"leaf_vouch","member":"p1","names":["a{n}"],"room":{room_obj},"signer":"d{i}","valid_from":0,"valid_until":10}}"#
        ));
    }
    rows.push(r#"{"family":"key_package","id":"kp1","kind":"key_package","names":[],"signer":"d1"}"#.to_string());
    let leaves: Vec<String> = (1..=n).map(|i| format!("\"d{i}\"")).collect();
    let names: Vec<String> =
        ["\"addp\"".to_string(), format!("\"a{n}\"")].into_iter().chain((1..=n).map(|i| format!("\"v{i}\""))).collect();
    rows.push(format!(
        r#"{{"asserted_at":5,"cites":["kp1"],"digest":7,"family":"commit","further":[],"head":["addp"],"id":"c1","kind":"commit","leaves":[{}],"names":[{}],"prev":null,"room":{room_obj},"signer":"a"}}"#,
        leaves.join(","),
        names.join(",")
    ));
    let j = common::parse(&format!("[{}]", rows.join(",")));
    common::rows_with_refs(j.arr(), &refs)
}

// a view-consent as the model's dicts state it: `sub`, `flag`, `cites`, `placed`; a withdrawal's `target`
impl ModerationRow for common::TRow {
    fn is_view_consent(&self) -> bool {
        self.kind == "view_consent"
    }
    fn view_class(&self) -> Option<&str> {
        if self.kind == "view_consent" {
            self.fs("flag")
        } else {
            None
        }
    }
    fn view_sub(&self) -> Option<&String> {
        match self.m.get("sub") {
            Some(common::J::Str(s)) if self.kind == "view_consent" => Some(s),
            _ => None,
        }
    }
    fn view_cites(&self) -> &[String] {
        if self.kind == "view_consent" {
            &self.cites
        } else {
            &[]
        }
    }
    fn view_placed(&self) -> bool {
        self.kind == "view_consent" && matches!(self.m.get("placed"), Some(common::J::Bool(true)))
    }
    fn view_withdraws(&self) -> Option<&String> {
        if self.kind == "view_withdraw" {
            self.target.as_ref()
        } else {
            None
        }
    }
    fn flag_class(&self) -> Option<&str> {
        self.kind.strip_prefix("content_class:")
    }
    fn flag_item(&self) -> Option<&String> {
        match self.m.get("of") {
            Some(common::J::Str(s)) if self.kind.starts_with("content_class:") => Some(s),
            _ => None,
        }
    }
    fn landing_of(&self) -> Option<&String> {
        if self.kind == "rlanding" {
            self.of.as_ref()
        } else {
            None
        }
    }
    fn flag_withdraws(&self) -> Option<&String> {
        if self.kind == "flag_withdraw" {
            self.target.as_ref()
        } else {
            None
        }
    }
}

/// A row as `content::answers` reads it (a `ContentRow`): what a room's content, its roster versions and a member's acts are.
#[derive(Clone, Debug)]
struct ContentRowB {
    id: String,
    kind: content::Kind,
    signer: String,
    head: Option<String>,
    prev: Vec<String>,
    retracts: Option<String>,
    parents: Vec<String>,
    seat: content::SeatAt,
}

impl content::ContentRow for ContentRowB {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> content::Kind {
        self.kind
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn head(&self) -> Option<&String> {
        self.head.as_ref()
    }
    fn prev(&self) -> &[String] {
        &self.prev
    }
    fn tips(&self) -> &[String] {
        &[]
    }
    fn retracts(&self) -> Option<&String> {
        self.retracts.as_ref()
    }
    fn extends(&self) -> Option<&String> {
        None
    }
    fn seat(&self) -> content::SeatAt {
        self.seat
    }
    fn parents(&self) -> &[String] {
        &self.parents
    }
    fn room(&self) -> Option<&String> {
        None
    }
    fn removes(&self) -> Option<&String> {
        None
    }
    fn concludes(&self) -> bool {
        true
    }
    fn subjects(&self) -> &[String] {
        &[]
    }
}

/// A member's `n` acts in one room, in a chain, every fourth taken back by the member, across two roster versions: the
/// first admits the member and holds the first half of the acts, the second does not list the member.
fn content_rows(n: usize) -> Vec<ContentRowB> {
    let mk = |id: String, kind, head: Option<String>| ContentRowB {
        id,
        kind,
        signer: "B".into(),
        head,
        prev: Vec::new(),
        retracts: None,
        parents: Vec::new(),
        seat: content::SeatAt::Sits,
    };
    let mut h0 = mk("h0".into(), content::Kind::Head, None);
    h0.seat = content::SeatAt::Admits;
    let mut h1 = mk("h1".into(), content::Kind::Head, None);
    h1.seat = content::SeatAt::Out;
    h1.parents = vec!["h0".into()];
    let mut rows = vec![h0, h1];
    for i in 0..n {
        let mut c = mk(format!("c{i:06}"), content::Kind::Content, Some(if i < n / 2 { "h0" } else { "h1" }.into()));
        if i > 0 {
            c.prev = vec![format!("c{:06}", i - 1)];
        }
        rows.push(c);
        if i % 4 == 3 {
            let mut r = mk(format!("r{i:06}"), content::Kind::Content, Some("h0".into()));
            r.retracts = Some(format!("c{i:06}"));
            rows.push(r);
        }
    }
    rows
}

/// A group's ledger: the ballot's roster, then `n` counted acts in a chain, each at the head of the one
/// before, with one fork at the middle; for `line::settle` and `Seats::tips`.
fn ledger(n: usize) -> Vec<B> {
    let mut rows = ballot(n.min(64), 1, "founder_only");
    rows.pop();
    let gid = rid(0, 0);
    let mut prev = ballot_head(n.min(64)); // the admission: the newest counted change before the chain
    for i in 0..n {
        let mut c = B::new(rid(6, i as u32), vec![prev], key(0));
        c.kind = SeatKind::Offer;
        c.to = vec![key(10_000 + i)];
        c.scope = Some("member".into());
        c.obj = Some(Obj::Row(gid));
        c.conf = Some(Conf::Group);
        c.head = vec![prev];
        c.policy = Some("founder_only".into());
        rows.push(c);
        if i == n / 2 {
            let mut f = rows.last().unwrap().clone();
            f.id = rid(7, 0);
            f.to = vec![key(20_000)];
            rows.push(f);
        }
        prev = rid(6, i as u32);
    }
    rows
}

fn chain_edges(n: usize, extra: usize) -> Vec<Accepts<String, ()>> {
    let mut e: Vec<Accepts<String, ()>> =
        (0..n).map(|i| Accepts { src: key(i), dst: key(i + 1), classes: None, depth: 5 }).collect();
    let mut g = dag::Lcg(3);
    for _ in 0..extra {
        let a = (g.next() as usize) % (n + 1);
        let b = (g.next() as usize) % (n + 1);
        e.push(Accepts { src: key(a), dst: key(b), classes: None, depth: (g.next() % 6) as u32 });
    }
    e
}

/// A window: the ballot's roster (`n` members), an opener at head `[G]`, an answer from each member, the
/// concluder's receipt and its landing.
fn window_rows(n: usize) -> Vec<B> {
    let mut rows = ballot(n, 1, "founder_only");
    rows.pop();
    let head = ballot_head(n);
    let mut o = B::new(rid(8, 0), vec![head], key(0));
    o.win = Some(WinKind::Open);
    o.window = Some("w".into());
    o.obj = Some(Obj::Row(rid(0, 0)));
    o.head = vec![head];
    let oid = o.id;
    rows.push(o);
    let mut ans = Vec::new();
    for i in 0..n {
        let mut a = B::new(rid(9, i as u32), vec![oid], key(i));
        a.win = Some(WinKind::Answer);
        a.of = Some(oid);
        a.says = Some(if i % 3 == 0 { "no".into() } else { "approve".into() });
        ans.push(a.id);
        rows.push(a);
    }
    let mut r = B::new(rid(10, 0), vec![oid], key(0));
    r.win = Some(WinKind::Receipt);
    r.of = Some(oid);
    r.at = Some(0);
    let recid = r.id;
    rows.push(r);
    let mut l = B::new(rid(11, 0), [vec![recid], ans].concat(), key(0));
    l.win = Some(WinKind::Landing);
    l.of = Some(oid);
    l.receipt = Some(recid);
    l.at = Some(100);
    l.says = Some("enact".into());
    rows.push(l);
    rows
}

fn window_spec() -> WindowSpec<i64> {
    WindowSpec {
        counted: "member".into(),
        concluder: "member".into(),
        opener: None,
        opener_says: Some("approve".into()),
        at_once: vec![Clause {
            value: "approve".into(),
            how: How::AtLeast(2, 3, 1),
            over: Base::All,
            out: "enact".into(),
        }],
        silent: None,
        at_close: vec![Clause { value: "approve".into(), how: How::Strict, over: Base::All, out: "enact".into() }],
        default: "cancel".into(),
        target_votes: false,
        secs: 50,
    }
}

/// Key records: `n` keys, each with a record and a renewal naming it; every third key's records end.
fn key_rows(n: usize) -> Vec<B> {
    let mut rows = Vec::new();
    for i in 0..n {
        let k = key(i);
        let until = if i % 3 == 0 { Some(50) } else { Some(1_000) };
        let mut r = B::new(rid(12, i as u32), Vec::new(), k.clone());
        r.rec = Some((k.clone(), 0, until));
        r.sigs = vec![k.clone()];
        let mut s = B::new(rid(13, i as u32), vec![r.id], k.clone());
        s.rec = Some((k.clone(), 10, until.map(|u| u + 10)));
        s.sigs = vec![k.clone()];
        rows.push(r);
        rows.push(s);
    }
    rows
}

type HStore = BTreeMap<u32, Entry<u32, u32, i64>>;

/// A head store: one roster version with `n` members, `n` acts at it, one receipt per act from a member.
fn head_store(n: usize) -> HStore {
    let mut s = BTreeMap::new();
    let mut v = Entry::new(0u32, Kind::Seat, 0u32, Vec::new());
    v.members = (0..n as u32).collect();
    v.q = n / 3 + 1;
    s.insert(0, v);
    for i in 0..n as u32 {
        let a = 1 + 2 * i;
        let mut e = Entry::new(a, Kind::Act, i, vec![0]);
        e.head = Some(0);
        s.insert(a, e);
        let mut k = Entry::new(a + 1, Kind::Ack, (i + 1) % n as u32, vec![a]);
        k.of = Some(a);
        s.insert(a + 1, k);
    }
    s
}

type PEntry = Entry<Id, String, i64>;

/// `head_store` shaped as persist's rows: 32-byte ids, 76-byte keys.
fn head_store_p(n: usize) -> BTreeMap<Id, PEntry> {
    let mut s = BTreeMap::new();
    let mut v = Entry::new(rid(5, 0), Kind::Seat, key(0), Vec::new());
    v.members = (0..n).map(key).collect();
    v.q = n / 3 + 1;
    s.insert(v.id, v);
    for i in 0..n as u32 {
        let a = 1 + 2 * i;
        let mut e = Entry::new(rid(5, a), Kind::Act, key(i as usize), vec![rid(5, 0)]);
        e.head = Some(rid(5, 0));
        s.insert(e.id, e);
        let mut k = Entry::new(rid(5, a + 1), Kind::Ack, key((i as usize + 1) % n), vec![rid(5, a)]);
        k.of = Some(rid(5, a));
        s.insert(k.id, k);
    }
    s
}

// ---- the harness ------------------------------------------------------------------------------------------

struct H {
    filter: Option<String>,
    /// The last median of each bench, by name, with its size: a bench whose next size would take more
    /// than the budget, read quadratically from the last, is skipped and printed as such.
    last: std::cell::RefCell<BTreeMap<String, (usize, f64)>>,
    /// Print each bench's name instead of running it (`--list`).
    list: bool,
}

impl H {
    /// Whether a section holds a bench the filter names: its setup is skipped otherwise, so a bench run alone
    /// (`=name`, in a process of its own) has the same heap before it in every binary.
    fn wants(&self, prefixes: &[&str]) -> bool {
        self.filter.as_ref().is_none_or(|f| match f.strip_prefix('=') {
            Some(x) => prefixes.iter().any(|p| x.starts_with(p)),
            None => prefixes.iter().any(|p| p.contains(f.as_str()) || f.starts_with(p)),
        })
    }

    fn named(&self, name: &str) -> bool {
        self.filter.as_ref().is_none_or(|f| match f.strip_prefix('=') {
            Some(x) => name == x,
            None => name.contains(f.as_str()),
        })
    }
    fn run<T: PartialEq + std::fmt::Debug>(&self, name: &str, n: usize, mut f: impl FnMut() -> T) {
        if !self.named(name) {
            return;
        }
        if self.list {
            println!("{name}");
            return;
        }
        if let Some(&(m, ns)) = self.last.borrow().get(name) {
            let r = n as f64 / m as f64;
            if ns * r * r > 2e9 {
                println!("{name}\t{n}\tskipped\t0\t0\t-");
                return;
            }
        }
        // one call and no timing, for a profiler that counts what the call does (`BENCH_ONCE=1`)
        if std::env::var_os("BENCH_ONCE").is_some() {
            black_box(f());
            println!("{name}\t{n}\tonce");
            return;
        }
        let want = f();
        let a0 = allocs();
        let t = Instant::now();
        let got = black_box(f());
        let one = t.elapsed().as_nanos().max(1) as f64;
        let per = allocs() - a0;
        assert_eq!(got, want, "{name}/{n}: a second call answered differently");
        // a sample is at least 20 ms; 9 samples, fewer for slow calls
        let iters = ((20e6 / one).ceil() as usize).clamp(1, 1_000_000);
        let samples = if one > 300e6 { 3 } else { 9 };
        let mut ts = Vec::with_capacity(samples);
        for _ in 0..samples {
            let t = Instant::now();
            for _ in 0..iters {
                black_box(f());
            }
            ts.push(t.elapsed().as_nanos() as f64 / iters as f64);
        }
        ts.sort_by(|a, b| a.partial_cmp(b).unwrap());
        let med = ts[samples / 2];
        self.last.borrow_mut().insert(name.to_string(), (n, med));
        println!("{name}\t{n}\t{med:.1}\t{samples}\t{iters}\t{per}");
    }
}

impl H {
    /// A bench of a call that changes its state (`Held::admit`): each sample gets a fresh state from `setup`,
    /// built outside the timing, and times one call on it. Prints the median of 31 samples; the answer of
    /// every call must be the first one's.
    fn run_mut<S, T: PartialEq + std::fmt::Debug>(
        &self,
        name: &str,
        n: usize,
        setup: impl Fn() -> S,
        mut f: impl FnMut(&mut S) -> T,
    ) {
        if !self.named(name) {
            return;
        }
        if self.list {
            println!("{name}");
            return;
        }
        let mut st = setup();
        let a0 = allocs();
        let want = f(&mut st);
        let per = allocs() - a0;
        drop(st);
        let samples = 31;
        let mut ts = Vec::with_capacity(samples);
        for _ in 0..samples {
            let mut st = setup();
            let t = Instant::now();
            let got = black_box(f(&mut st));
            ts.push(t.elapsed().as_nanos() as f64);
            assert_eq!(got, want, "{name}/{n}: a later call answered differently");
            drop(st);
        }
        ts.sort_by(|a, b| a.partial_cmp(b).unwrap());
        println!("{name}\t{n}\t{:.1}\t{samples}\t1\t{per}", ts[samples / 2]);
    }
}

/// `n` rows shaped as persist's `KRow`, each naming up to three of the 64 before it (`dag::dag(n, 3, 64, 7)`).
fn held_rows(n: usize) -> Vec<B> {
    dag::dag(n as u32, 3, 64, 7)
        .into_iter()
        .map(|d| B::new(rid(9, d.id), d.names.iter().map(|&q| rid(9, q)).collect(), key(d.signer as usize)))
        .collect()
}

/// A copy of a held view with room for the next admissions: a clone has none, and its first push would
/// copy every buffer, which no caller holding one view pays.
fn fresh<'a, S: Clone + HeldSpec<B>>(b: &Held<'a, B, S>) -> Held<'a, B, S> {
    let mut c = b.clone();
    c.reserve(512, 1024);
    c
}

fn concluded<'a>(rows: &'a [B], law: &SeatLaw) -> Concluded<'a, B> {
    layers::conclude(rows.iter(), |p| seat::seat_rule(p, law, &NoCut, &|_| true), None)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut sizes = vec![3usize, 16, 128, 1_024, 16_384];
    let mut filter = None;
    let mut list = false;
    let mut i = 0;
    while i < args.len() {
        if args[i] == "--list" {
            list = true;
            sizes = vec![3];
            i += 1;
        } else if args[i] == "--sizes" {
            sizes = args[i + 1].split(',').map(|s| s.parse().unwrap()).collect();
            i += 2;
        } else {
            filter = Some(args[i].clone());
            i += 1;
        }
    }
    let h = H { filter, last: Default::default(), list };
    let law = law();
    if !h.list {
        println!("bench\tsize\tns_per_call\tsamples\titers\tallocs_per_call");
    }
    for &n in &sizes {
        let gobj = Obj::Row(rid(0, 0));
        if h.wants(&["graph::"]) {
            // the graph
            let d = dag::dag(n as u32, 3, 64, 7);
            h.run("graph::Graph::new", n, || Graph::new(d.iter()).len());
            h.run("graph::Graph::new+ancestors(last)", n, || Graph::new(d.iter()).depth(n - 1));
        }
        if h.wants(&["seat::seat_rule/"]) {
            // the seat rule over a ballot, as persist first called it, and its parts
            for (pol, v) in [("majority", n / 2 + 1), ("founder_only", 1), ("unanimous", n)] {
                let rows = ballot(n, v, pol);
                h.run(&format!("seat::seat_rule/ballot/{pol}"), n, || {
                    let c = concluded(&rows, &law);
                    c.concluded(c.g.len() - 1)
                });
            }
        }
        // <group_count>
        if h.wants(&["seat::group_count"]) {
            // the same counts over the roster already resolved (persist's `consensus::count` shape): the sets given,
            // and the sets built from the roster's keys on every call, as persist's adapter builds them
            let keys: Vec<String> = (0..n).map(key).collect();
            for (pol, v) in [("majority", n / 2 + 1), ("founder_only", 1), ("unanimous", n)] {
                let policy = law.policy.get(pol).copied();
                let to = [key(n + 7)];
                let mem: BTreeSet<&str> = keys.iter().map(String::as_str).collect();
                let vs: BTreeSet<&str> = keys[..v.max(1)].iter().map(String::as_str).collect();
                let to_s: Vec<&str> = to.iter().map(String::as_str).collect();
                h.run(&format!("seat::group_count/{pol}"), n, || {
                    let c = GroupCount { policy, offer: true, to: &to_s, members: &mem, voices: &vs, need: None };
                    group_count(&c, |_| 1)
                });
                h.run(&format!("seat::group_count+sets/{pol}"), n, || {
                    let mem: BTreeSet<&str> = keys.iter().map(String::as_str).collect();
                    let vs: BTreeSet<&str> = keys[..v.max(1)].iter().map(String::as_str).collect();
                    let c = GroupCount { policy, offer: true, to: &to_s, members: &mem, voices: &vs, need: None };
                    group_count(&c, |_| 1)
                });
                let rows = ballot(n, v, pol);
                h.run(&format!("seat::group_count=seat_rule/{pol}"), n, || {
                    let c = concluded(&rows, &law);
                    let direct = GroupCount { policy, offer: true, to: &to_s, members: &mem, voices: &vs, need: None };
                    assert_eq!(Some(c.concluded(c.g.len() - 1)), group_count(&direct, |_| 1), "{pol}/{n}");
                    0u8
                });
            }
        }
        // </group_count>
        if h.wants(&[
            "seat::members_at",
            "seat::voices",
            "seat::left_in_past",
            "seat::met",
            "seat::Seats::new",
            "seat::Seats::holders",
            "seat::Seats::one",
            "seat::Seats::new/one_offer_seats_all",
        ]) {
            let rows = ballot(n, n / 2 + 1, "majority");
            let c = concluded(&rows, &law);
            let last = c.g.len() - 1;
            let anc: Vec<usize> = c.g.ancestors(last).iter().filter(|&q| c.concluded(q)).collect();
            let p = Past::new(&c.g, last, &anc);
            let head = [ballot_head(n)];
            h.run("seat::members_at", n, || seat::members_at(&p, &law, &NoCut, &gobj, &head, "member").len());
            h.run("seat::voices", n, || seat::voices(p.row(), &p).len());
            h.run("seat::left_in_past", n, || seat::left_in_past(&p, &gobj, "member").len());
            h.run("seat::met", n, || seat::met(Some(Policy::Strict(1, 2)), black_box(n / 2 + 1), black_box(n), None));
            h.run("seat::Seats::new", n, || Seats::new(&c, &law, &NoCut, None).recs().len());
            // one founding offer seating every member, each its cosigner (the first shape of persist's ballot)
            let mut one = B::new(rid(0, 0), Vec::new(), key(0));
            one.kind = SeatKind::Offer;
            one.to = (0..n).map(key).collect();
            one.cosigners = (1..n).map(key).collect();
            one.scope = Some("member".into());
            one.obj = Some(Obj::Row(rid(0, 0)));
            one.conf = Some(Conf::Own);
            let one_rows = vec![one];
            let one_c = concluded(&one_rows, &law);
            h.run("seat::Seats::new/one_offer_seats_all", n, || Seats::new(&one_c, &law, &NoCut, None).recs().len());
            let s = Seats::new(&c, &law, &NoCut, None);
            h.run("seat::Seats::holders", n, || s.holders("member", &gobj, None).len());
            h.run("seat::Seats::one", n, || s.one("member", &gobj));
        }
        if h.wants(&["owner/"]) {
            // the owner seat
            let rows = owner(n);
            let node = Obj::Key(key(1_000_000));
            h.run("owner/conclude+Seats::holders", n, || {
                let c = concluded(&rows, &law);
                Seats::new(&c, &law, &NoCut, None).holders("owner", &node, None).len()
            });
            let c = concluded(&rows, &law);
            h.run("owner/Seats::new+one", n, || Seats::new(&c, &law, &NoCut, None).one("owner", &node));
        }
        if h.wants(&["trust::", "derived::"]) {
            // the trust walk
            let e = chain_edges(n, n);
            let last_key = key(n);
            let near = key(3.min(n));
            h.run("trust::reaches/hit", n, || trust::reaches(&e, &key(0), &(), trust::HOP_CAP, &near));
            h.run("trust::reaches/miss", n, || trust::reaches(&e, &key(0), &(), trust::HOP_CAP, &key(n + 9)));
            h.run("trust::reaches/last", n, || trust::reaches(&e, &key(0), &(), trust::HOP_CAP, &last_key));
            let pairs: Vec<(String, String)> = e.iter().map(|x| (x.src.clone(), x.dst.clone())).collect();
            h.run("derived::reach/5", n, || derived::reach(&key(0), 5, &pairs).len());
            // <index>
            // the edges indexed once, for a caller that walks them again and again
            let ix = trust::EdgeIndex::new(&e);
            h.run("trust::EdgeIndex::reaches/hit", n, || ix.reaches(&key(0), &(), trust::HOP_CAP, &near));
            h.run("trust::EdgeIndex::reaches/miss", n, || ix.reaches(&key(0), &(), trust::HOP_CAP, &key(n + 9)));
            h.run("trust::EdgeIndex::new", n, || trust::EdgeIndex::new(&e).reaches(&key(0), &(), 0, &near));
            // </index>
        }
        if h.wants(&["line::", "seat::Seats::tips", "seat::Seats::new+holders/", "seat::Seats::new+tips_common/"]) {
            // the reader's line
            let rows = ledger(n);
            let c = concluded(&rows, &law);
            let own = key(0);
            h.run("line::settle", n, || line::settle(&c, &SeatLine, &gobj, Some(&own), |_| true).len());
            h.run("line::void", n, || line::void(&c, &SeatLine, Some(&own), |_| true).len());
            let s = Seats::new(&c, &law, &NoCut, None);
            h.run("seat::Seats::tips", n, || s.tips(&gobj).len());
            // every addition accepted by its joiner, so each key a tip adds is a seat the fold must judge
            let mut joined = ledger(n);
            for r in joined.iter_mut().filter(|r| r.conf == Some(Conf::Group)) {
                r.cosigners = r.to.clone();
            }
            let cj = concluded(&joined, &law);
            h.run("seat::Seats::new+holders/two_tips", n, || {
                Seats::new(&cj, &law, &NoCut, None).holders("member", &gobj, None).len()
            });
            // the usual fork: a long shared history and two tips at its end, each adding one key
            let mut end = ledger(n);
            end.retain(|r| r.id != rid(7, 0));
            for r in end.iter_mut().filter(|r| r.conf == Some(Conf::Group)) {
                r.cosigners = r.to.clone();
            }
            let mut f = end.last().unwrap().clone();
            f.id = rid(7, 1);
            f.to = vec![key(20_001)];
            f.cosigners = f.to.clone();
            end.push(f);
            let ce = concluded(&end, &law);
            h.run("seat::Seats::new+holders/two_tips_at_the_end", n, || {
                Seats::new(&ce, &law, &NoCut, None).holders("member", &gobj, None).len()
            });
            // the same fork read as the keys common to the tips, the rule the fold replaced
            h.run("seat::Seats::new+tips_common/two_tips_at_the_end", n, || {
                Seats::new(&ce, &law, &NoCut, None).tips_common("member", &gobj).map_or(0, |m| m.len())
            });
            // many tips: n / 8 counted additions (at least two), all on the last row of a history of n
            let mut many = end.clone();
            many.pop();
            let base = many.last().unwrap().clone();
            for i in 0..(n / 8).max(2) {
                let mut f = base.clone();
                f.id = rid(7, 100 + i as u32);
                f.to = vec![key(30_000 + i)];
                f.cosigners = f.to.clone();
                many.push(f);
            }
            let cm = concluded(&many, &law);
            h.run("seat::Seats::new+holders/many_tips", n, || {
                Seats::new(&cm, &law, &NoCut, None).holders("member", &gobj, None).len()
            });
        }
        if h.wants(&["head::"]) {
            // head
            let store = head_store(n);
            h.run("head::View::new", n, || head::View::new(&store, &[], 0u32, Reading::Broad, true).c().len());
            let v = head::View::new(&store, &[], 0u32, Reading::Broad, true);
            h.run("head::View::answers", n, || v.answers(10).counts_at.len());
            h.run("head::View::settled(one act)", n, || v.settled(&1));
            h.run("head::purge", n, || head::purge(&store, 0u32, 10, Reading::Broad).0.len());
        }
        if h.wants(&["held_view::"]) {
            // issue #4, slice 4: the head layer held. Rows shaped as persist's: a 32-byte id, a 76-byte key. A
            // head store of n acts with a receipt each, purged at a checkpoint; then `since` rows arrive (one
            // new act and 16 receipts of it). Persist's question first: resume + admit against a cold fold.
            let store = head_store_p(n);
            let own = key(0);
            let (cut, _) = head::purge(&store, own.clone(), 10, Reading::Broad);
            let m = n as u32;
            let mut since: Vec<PEntry> = Vec::new();
            let mut x = Entry::new(rid(5, 2 * m + 1), Kind::Act, key(3), vec![rid(5, 0)]);
            x.head = Some(rid(5, 0));
            since.push(x);
            for j in 0..16u32 {
                let mut k = Entry::new(rid(6, j), Kind::Ack, key(j as usize + 4), vec![rid(5, 2 * m + 1)]);
                k.of = Some(rid(5, 2 * m + 1));
                since.push(k);
            }
            let base = HeldView::new(&cut, own.clone(), Reading::Broad, true);
            let cp = base.checkpoint();
            // the caller's store: whole rows by id
            let rows: BTreeMap<Id, PEntry> = store.iter().map(|(i, e)| (*i, e.clone())).collect();
            let fetch = |i: &Id| rows.get(i).cloned();
            let mut all = cut.clone();
            for e in &since {
                all.insert(e.id, e.clone());
            }
            h.run("held_view::cold(View::new over the store and the rows since)", n, || {
                head::View::new(&all, &[], own.clone(), Reading::Broad, true).c().len()
            });
            h.run("held_view::resume+admit(rows since)", n, || {
                let mut v = HeldView::resume(&cp, fetch).expect("resumes");
                v.admit_all(since.iter().cloned()).kept.len() + v.len()
            });
            h.run("held_view::resume", n, || HeldView::resume(&cp, fetch).expect("resumes").len());
            h.run("held_view::checkpoint", n, || base.checkpoint().len());
            if !h.list && h.named("held_view::checkpoint_bytes") {
                println!("held_view::checkpoint_bytes\t{n}\t{}\t-\t-\t-", cp.len());
            }
            h.run("held_view::new", n, || HeldView::new(&cut, own.clone(), Reading::Broad, true).len());
            // one row admitted against the held view, against View::new over the store plus it
            let mut rk = Entry::new(rid(7, 0), Kind::Ack, key(9), vec![rid(5, 1)]);
            rk.of = Some(rid(5, 1));
            h.run_mut(
                "held_view::admit(one receipt)",
                n,
                || base.clone(),
                |v| {
                    let a = v.admit(rk.clone()).unwrap();
                    // the bound, by count: the entry and what it names, never the store
                    assert_eq!(a.visited, 1 + 1);
                    assert_eq!(a.dirty, vec![rid(5, 1), rid(7, 0)]);
                    a.visited
                },
            );
            h.run_mut(
                "held_view::admit(one act, 16 receipts waiting)",
                n,
                || {
                    let mut v = base.clone();
                    for e in &since[1..] {
                        assert!(v.admit(e.clone()).unwrap().waiting);
                    }
                    v
                },
                |v| {
                    let a = v.admit(since[0].clone()).unwrap();
                    assert_eq!(a.kept.len(), 17);
                    assert_eq!(a.visited, 17 + 17);
                    a.dirty.len()
                },
            );
            let mut with = cut.clone();
            with.insert(rk.id, rk.clone());
            h.run("held_view::refold(one receipt)", n, || {
                head::View::new(&with, &[], own.clone(), Reading::Broad, true).c().len()
            });
            h.run("held_view::clone", n, || base.clone().len());
        }
        if h.wants(&["held::"]) {
            // issue #4: one row admitted against a held view, against the whole fold over the same rows
            let rows = held_rows(n);
            let spec =
                Rules { wf: |_: &B| true, rule: |p: &Past<'_, '_, B>| seat::seat_rule(p, &law, &NoCut, &|_| true) };
            let m = n as u32;
            let tips = [rid(9, m - 1), rid(9, m - 2), rid(9, m / 2)];
            let x = B::new(rid(9, m), tips.to_vec(), key(3));
            let base = Held::new(spec, rows.iter());
            assert_eq!(base.len(), n);
            if !h.list && h.named("held::past_bytes") {
                // memory, not time: the bytes the held view's pasts hold, with the default window and with every
                // past kept (what a held view held before the window)
                let mut all = Held::empty(spec);
                all.set_past_window(usize::MAX);
                for r in &rows {
                    let _ = all.admit(r);
                }
                println!(
                    "held::past_bytes(window={})\t{n}\t{}\t-\t-\t-",
                    base.past_window(),
                    base.concluded().g.past_bytes()
                );
                println!("held::past_bytes(every past)\t{n}\t{}\t-\t-\t-", all.concluded().g.past_bytes());
            }
            h.run_mut("held::admit(one)", n, || fresh(&base), |hv| hv.admit(&x).unwrap().visited);
            // the kernel's own work, with a rule that reads nothing: what is left is the rule's
            let free = Rules { wf: |_: &B| true, rule: |_: &Past<'_, '_, B>| true };
            let base_free = Held::new(free, rows.iter());
            h.run_mut(
                "held::admit(one)/rule_reads_nothing",
                n,
                || fresh(&base_free),
                |hv| hv.admit(&x).unwrap().visited,
            );
            h.run("held::past_of_x(depth)", n, || base.concluded().g.depth(m as usize - 1));
            let mut with_x = rows.clone();
            with_x.push(x.clone());
            h.run("held::refold(one)", n, || concluded(&with_x, &law).cs().len());
            let mut shuffled = rows.clone();
            let mut g = dag::Lcg(5);
            for i in (1..shuffled.len()).rev() {
                shuffled.swap(i, (g.next() as usize) % (i + 1));
            }
            h.run("held::new/in_order", n, || Held::new(spec, rows.iter()).len());
            h.run("held::new/shuffled", n, || Held::new(spec, shuffled.iter()).len());
            // one new row with `d` dependents already waiting on it: the re-fold persist runs today
            for d in [1usize, 16, 256] {
                let deps: Vec<B> = (0..d as u32)
                    .map(|j| B::new(rid(10, j), vec![rid(9, m), rid(9, (j * 7) % m)], key(j as usize % 16)))
                    .collect();
                let waiting = {
                    let mut hv = fresh(&base);
                    for r in &deps {
                        assert!(hv.admit(r).unwrap().waiting);
                    }
                    hv
                };
                h.run_mut(
                    &format!("held::admit_dependents/{d}"),
                    n,
                    || fresh(&waiting),
                    |hv| {
                        let a = hv.admit(&x).unwrap();
                        assert_eq!(a.kept.len(), d + 1);
                        // the bound: the rows kept and what they name, never the store
                        assert_eq!(a.visited, (d + 1) + 3 + 2 * d);
                        a.dirty.len()
                    },
                );
                let mut all = with_x.clone();
                all.extend(deps.iter().cloned());
                h.run(&format!("held::refold_dependents/{d}"), n, || concluded(&all, &law).cs().len());
            }
            h.run("held::clone", n, || base.clone().len());
        }
        if h.wants(&["window::"]) {
            // window
            let rows = window_rows(n);
            let spec = window_spec();
            let tables = |w: &String| if w == "w" { Some(spec.clone()) } else { None };
            let rule = |p: &Past<'_, '_, B>| {
                window::rule(p, &tables, &law, &NoCut).unwrap_or_else(|| seat::seat_rule(p, &law, &NoCut, &|_| true))
            };
            h.run("window::rule/conclude", n, || {
                let c = layers::conclude(rows.iter(), rule, None);
                c.concluded(c.g.len() - 1)
            });
            let c = layers::conclude(rows.iter(), rule, None);
            let op = c.g.idx(&rid(8, 0)).unwrap();
            h.run("window::outcome", n, || window::outcome(&c, op, &tables, &law, &NoCut, &|_| true));
        }
        if h.wants(&["key_end::"]) {
            // key end
            let rows = key_rows(n);
            let c = layers::conclude(rows.iter(), key_end::conclude_rule, None);
            let k0 = key(1);
            h.run("key_end::live", n, || key_end::live(&c, &k0, 20));
            h.run("key_end::ended", n, || key_end::ended(&c, &k0, 60));
            h.run("key_end::retained", n, || key_end::retained(&c, 60).len());
            h.run("key_end::conclude", n, || layers::conclude(rows.iter(), key_end::conclude_rule, None).cs().len());
        }
        if h.wants(&["audience::family"]) {
            // a family name against the first `n` patterns of the table (the table has 388 of them: a size past that is
            // the whole table), and against the whole table (`family_of`: the seat asks it several times a row, issue 116)
            let table = &audience::FAMILIES[..n.min(audience::FAMILIES.len())];
            let names = [
                "chat:general",
                "event:lifecycle:open",
                "accord:invoke:drill:d7",
                "evidence:s:k:c:p",
                "no:such:family:at:all",
            ];
            h.run("audience::family_in/table", n, || {
                names
                    .iter()
                    .map(|w| matches!(audience::family_in(table, w), audience::FamilyMatch::One(_)) as usize)
                    .sum::<usize>()
            });
            h.run("audience::family_of", n, || {
                names.iter().map(|w| audience::family_of(w).is_some() as usize).sum::<usize>()
            });
        }
        if h.wants(&["audience::receives", "copy::route"]) {
            // who a row reaches, with `n` keys in the room (`copy::route`: what a node does with a row for a peer, and
            // for itself) and `n` keys on the person's list (`audience::receives`)
            let keys: Vec<String> = (0..n).map(key).collect();
            let room: BTreeSet<String> = keys.iter().cloned().collect();
            let person_keys: BTreeSet<String> = keys.iter().cloned().collect();
            let person = "person".to_string();
            let voice = |k: &String| person_keys.contains(k).then(|| person.clone());
            let keys_of = |p: &String| if *p == person { person_keys.clone() } else { BTreeSet::new() };
            let persons = audience::PersonsOf { voice: &voice, keys: &keys_of };
            // an audience of one key, the person's last; a node that is its device (a hit, found after the list is read)
            // and one that is nobody's (a miss)
            let one = audience::Audience::Keys(std::iter::once(key(n + 1)).collect());
            let listed = audience::Audience::Keys(BTreeSet::from([key(n - 1)]));
            let (stranger, device) = (key(n + 5), key(0));
            h.run("audience::receives/miss", n, || audience::receives(&one, &stranger, &persons, None));
            h.run("audience::receives/list_hit", n, || audience::receives(&listed, &device, &persons, None));
            h.run("audience::contains/all_reached", n, || {
                let b = audience::Audience::Keys(keys.iter().cloned().collect());
                audience::contains(&listed, &b, &persons)
            });
            let row = CopyRow {
                id: "c1".into(),
                family: "chat:msg".into(),
                scope: "community".into(),
                room: Some("r1".into()),
                signer: key(0),
                names: vec!["r1".into()],
            };
            let (me, bob) = (key(1), key(2));
            let roster_of = |_: &String| room.clone();
            let history = |_: &String| None;
            let at_head = |_: &String, _: &String| Ok(room.clone());
            let joins = audience::Joins { history: &history, at_head: &at_head };
            let owner_of = |_: &String| None;
            let withdrawn = |_: &String| Ok(None);
            let taken_down = |_: &String| Vec::new();
            let settled = |_: &String| Ok(true);
            let lapsed = |_: &String| false;
            let lacks = |_: &CopyRow| None;
            let no_key = |_: &String| false;
            let no_id = |_: &String| false;
            let no_row = |_: &CopyRow| false;
            let sending = |_: &String, _: &CopyRow| copy::Sending::NotReplicated;
            let rd = copy::Readings::<CopyRow> {
                me: &me,
                roster: &roster_of,
                person: &persons,
                joins: &joins,
                owner_of: &owner_of,
                withdrawn: &withdrawn,
                taken_down: &taken_down,
                takedown_settled: &settled,
                lapsed: &lapsed,
                lacks: &lacks,
                trusted: &no_key,
                named_by_trusted: &no_id,
                required: &no_row,
                stranger_public: &no_row,
                sending: &sending,
            };
            let link = copy::LinkFacts {
                attributed: Some(bob.clone()),
                key_matches_row: true,
                announced: true,
                shaping: ciris_kernel::planes::LinkShaping::Offering,
                wants: copy::Want::Row,
                whole_size: 0,
            };
            assert_eq!(copy::route(&row, &copy::Party::Peer(bob.clone()), &link, &rd).0.word(), "offer");
            assert_eq!(copy::route(&row, &copy::Party::Me, &link, &rd).0.word(), "hold");
            h.run("copy::route/peer_in_room", n, || {
                copy::route(&row, &copy::Party::Peer(bob.clone()), &link, &rd).0.word()
            });
            h.run("copy::route/me_in_room", n, || copy::route(&row, &copy::Party::Me, &link, &rd).0.word());
        }
        if h.wants(&["moderation::item_answer"]) {
            // an item flagged by a moderator and objected to by `n` members (`moderation::item_answer`: the item's answer,
            // with the members' lift counted); and below, a commit whose tree holds `n` devices of one member, each vouched
            // (`mls::members_for_commit`)
            let (rows, law) = (item_rows(n), common::law_of(common::fixture("owner_lane.json").at("law")));
            let c = Concluded::with(Graph::new(rows.iter()), Some(vec![true; rows.len()]));
            let reports = [moderation::ItemReport::new(
                "rp".to_string(),
                moderation::Readings::new(Some(1000), moderation::Vote::None),
            )];
            let spec = WindowSpec {
                counted: "member".into(),
                concluder: "member".into(),
                opener: None,
                opener_says: None,
                at_once: vec![],
                silent: None,
                at_close: vec![],
                default: "refused".into(),
                target_votes: false,
                secs: 172_800,
            };
            let (item, item_room) = ("c1".to_string(), "g".to_string());
            let lifted = |f: &String| (f == "f1").then(|| (2..=n).map(|i| format!("o{i}")).collect::<Vec<String>>());
            let first = moderation::item_answer(
                &c,
                &law,
                &common::DictCut,
                &item,
                &item_room,
                None,
                &reports,
                &spec,
                173_801,
                false,
                "reported",
                &lifted,
            );
            assert_eq!(first.read.item, moderation::Item::Gated, "the members lifted the withhold");
            h.run("moderation::item_answer/lifted", n, || {
                let a = moderation::item_answer(
                    &c,
                    &law,
                    &common::DictCut,
                    &item,
                    &item_room,
                    None,
                    &reports,
                    &spec,
                    173_801,
                    false,
                    "reported",
                    &lifted,
                );
                a.read.item
            });
        }
        // past 128 devices the reading takes minutes (it grows about as the 2.3th power of them, COSTS.md), so it is not run there
        if h.wants(&["mls::members_for_commit"]) && n <= 128 {
            let fx = common::fixture("mls_commit.json");
            let mlaw = common::law_of(fx.at("law"));
            let rows = commit_rows(n);
            let kept_rows = layers::kept(&rows, |_| true);
            let c = layers::conclude(kept_rows, |_| true, None);
            let room = Obj::Row("f".to_string());
            let commit = "c1".to_string();
            let same = |a: &String, b: &String| a == b;
            let every = |_: &String| true;
            let no_key = |_: &String| false;
            let no_id = |_: &String| false;
            let no_row = |_: &String, _: &String| -> Option<String> { None };
            let no_owner = |_: &String, _: &String| -> Option<(String, BTreeSet<String>)> { None };
            let who = ciris_kernel::withdraws::Parties {
                not_affiliation: &every,
                same_person: &same,
                same_author: &same,
                proxy_live: &no_row,
                delegate_live: &no_row,
                owner_recovery: &no_row,
                owner_at_head: &no_owner,
                competing: &no_key,
                kept: &no_id,
            };
            // the tree's devices are the answer: a bench that read an empty set would be fast and wrong
            assert_eq!(
                ciris_kernel::mls::members_for_commit(&c, &mlaw, &common::DictCut, &who, &room, &commit)
                    .map(|s| s.len()),
                Ok(n),
                "the commit's members"
            );
            h.run("mls::members_for_commit/n_devices", n, || {
                ciris_kernel::mls::members_for_commit(&c, &mlaw, &common::DictCut, &who, &room, &commit)
                    .map(|s| s.len())
            });
        }
        if h.wants(&["content::answers"]) {
            // a member's `n` acts in a room, read after the member's seat ended (`content::answers`)
            let rows = content_rows(n);
            let refs: Vec<&ContentRowB> = rows.iter().collect();
            let rank: BTreeMap<&str, usize> = rows.iter().enumerate().map(|(i, r)| (r.id.as_str(), i)).collect();
            let seat = content::Seat { member: &|k: &String| k == "B", counted: &|k: &String| k == "count" };
            // a row is in the past of every row after it in the list: the chain's own order
            let past = |a: &String, b: &String| Ok::<bool, String>(rank[a.as_str()] < rank[b.as_str()]);
            let first = content::answers(&refs, &seat, &past);
            assert!(first.values().all(|a| matches!(a, content::Answer::Judged(_))), "every row decided");
            h.run("content::answers/chain", n, || content::answers(&refs, &seat, &past).len());
        }
        if h.wants(&["seat::person_keys", "seat::roster_changes"]) {
            // a person's device list with `n` changes (n pairs: a device added, then taken off), every row concluded:
            // the reading alone (issue 203: about the fourth power of the changes)
            let fx = common::fixture("roster_change.json");
            let law = common::seat_law(&fx);
            let rows = device_list(n);
            let c = Concluded::with(Graph::new(rows.iter()), Some(vec![true; rows.len()]));
            let g1 = "g1".to_string();
            h.run("seat::person_keys/device_list", n, || {
                seat::person_keys(&c, &law, &common::DictCut, &g1, &seat::Place::Any)
            });
        }
    }
}
