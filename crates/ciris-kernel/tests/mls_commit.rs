//! Differential: the MLS Commit readings (`mls::commit_head`, `mls::branch_standing`, `mls::commit_delta`,
//! `mls::key_package_spent_by`), against `models/causal_kernel/check_commit.py` (fixture `mls_commit.json`), which reads
//! the Constitution's checked model `formal/mls_commit`. Every case's rows are concluded by the accept-all rule. Each case
//! is read with the rows as listed and reversed.

mod common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::mls::{
    branch_standing, branch_standing_from, commit_delta, commit_delta_from, commit_door, commit_head, commit_head_from,
    committer_duty, device_duty, key_package_served, key_package_spent, key_package_spent_by, leaves_before,
    members_for_commit, vouch_door, vouches_for_commit, welcome_counts, welcome_over_group, welcome_starts, AskWhy, At,
    CommitHead, CommitRow, CommitWait, DeviceFacts, Duty, GroupHead, MessageFacts, Mls, Own, Plan, Presented,
    VouchDoor, VouchRefusal, WelcomeOver, WelcomeRow, SUITE_CLASSICAL,
};
use ciris_kernel::seat::Obj;
use ciris_kernel::withdraws::Parties;
use common::*;
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};

// The heap a question holds, counted on the thread that asks it (the growth test): bytes alive now, and the most alive since the peak was reset
thread_local! {
    static LIVE: Cell<isize> = const { Cell::new(0) };
    static PEAK: Cell<isize> = const { Cell::new(0) };
}

struct Counting;

unsafe impl std::alloc::GlobalAlloc for Counting {
    unsafe fn alloc(&self, l: std::alloc::Layout) -> *mut u8 {
        let p = unsafe { std::alloc::System.alloc(l) };
        if !p.is_null() {
            LIVE.with(|c| {
                c.set(c.get() + l.size() as isize);
                PEAK.with(|k| k.set(k.get().max(c.get())));
            });
        }
        p
    }
    unsafe fn dealloc(&self, p: *mut u8, l: std::alloc::Layout) {
        unsafe { std::alloc::System.dealloc(p, l) };
        LIVE.with(|c| c.set(c.get() - l.size() as isize));
    }
}

#[global_allocator]
static COUNTING: Counting = Counting;

thread_local! {
    // how many times a Commit's links and kind were read: the work done, the same on every machine (the growth test)
    static READS: Cell<u64> = const { Cell::new(0) };
    // whether the test on this thread reads `mls_m2.json`: its rows state their own `mls`, a row stating none presents none.
    // In the older fixtures no row states `mls`, and the crate always applies M2, so every row is presented as stating
    // gen 0 and the classical suite: a Commit or KeyPackage its `commit_mls`, every other row its `version_mls`.
    static STATES_MLS: Cell<bool> = const { Cell::new(false) };
}

fn stated_mls(row: &TRow) -> Option<Mls> {
    match row.m.get("mls") {
        Some(J::Obj(o)) => Some(Mls { gen: o["gen"].i() as u64, suite: o["suite"].i() as u64 }),
        _ => None,
    }
}

fn presented_mls(row: &TRow) -> Option<Mls> {
    stated_mls(row).or_else(|| {
        if STATES_MLS.with(|c| c.get()) {
            None
        } else {
            Some(Mls { gen: 0, suite: SUITE_CLASSICAL })
        }
    })
}

fn is_commit_or_package(row: &TRow) -> bool {
    row.kind == "commit" || row.kind == "key_package"
}

// the Commit as the model's dicts state it: `prev`, `further`, `cites`, `leaves`; its roster head is `head`
impl CommitRow for TRow {
    fn is_commit(&self) -> bool {
        READS.with(|c| c.set(c.get() + 1));
        self.kind == "commit"
    }
    fn commit_prev(&self) -> Option<&String> {
        READS.with(|c| c.set(c.get() + 1));
        if self.kind == "commit" {
            self.prev.as_ref()
        } else {
            None
        }
    }
    fn commit_further_prev(&self) -> &[String] {
        READS.with(|c| c.set(c.get() + 1));
        if self.kind == "commit" {
            &self.further
        } else {
            &[]
        }
    }
    fn commit_cites(&self) -> &[String] {
        &self.cites
    }
    fn commit_leaves(&self) -> Option<&[String]> {
        self.leaves.as_deref()
    }
    fn key_package_suite(&self) -> Option<u64> {
        if self.kind != "key_package" {
            return None;
        }
        match self.m.get("suite") {
            Some(J::Int(i)) => Some(*i as u64),
            _ if STATES_MLS.with(|c| c.get()) => None,
            _ => Some(SUITE_CLASSICAL),
        }
    }
    fn key_package_vouch(&self) -> Option<&String> {
        match self.m.get("vouch") {
            Some(J::Str(v)) if self.kind == "key_package" => Some(v),
            _ => None,
        }
    }
    fn is_acceptance(&self) -> bool {
        self.kind == "accept"
    }
    fn is_key_package(&self) -> bool {
        self.kind == "key_package"
    }
    fn key_package_last_resort(&self) -> bool {
        self.kind == "key_package" && matches!(self.m.get("last_resort"), Some(J::Bool(true)))
    }
    fn commit_names_tree(&self) -> bool {
        matches!(self.m.get("tree"), Some(J::Bool(true)))
    }
    fn commit_mls(&self) -> Option<Mls> {
        if is_commit_or_package(self) {
            presented_mls(self)
        } else {
            None
        }
    }
    fn commit_call(&self) -> Option<[u8; 32]> {
        if !is_commit_or_package(self) {
            return None;
        }
        // a `call` is written as the 64 hex digits of its 32 bytes
        let hex = self.fs("call")?;
        let mut out = [0u8; 32];
        for (i, b) in out.iter_mut().enumerate() {
            *b = u8::from_str_radix(&hex[2 * i..2 * i + 2], 16).expect("a hex call id");
        }
        Some(out)
    }
    fn version_mls(&self) -> Option<Mls> {
        if is_commit_or_package(self) {
            None
        } else {
            presented_mls(self)
        }
    }
}

// the Welcome as the model's dicts state it: `cites` the Commit, `sub` the joiner
impl WelcomeRow for TRow {
    fn is_welcome(&self) -> bool {
        self.kind == "welcome"
    }
    fn welcome_commit(&self) -> Option<&String> {
        if self.kind == "welcome" {
            self.cites.first()
        } else {
            None
        }
    }
    fn welcome_joiner(&self) -> Option<&String> {
        match self.m.get("sub") {
            Some(J::Str(s)) if self.kind == "welcome" => Some(s),
            _ => None,
        }
    }
}

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

fn with_who<T>(f: impl FnOnce(&Parties<'_, String, String>) -> T) -> T {
    let same = |a: &String, b: &String| a == b;
    let every = |_: &String| true;
    let no_key = |_: &String| false;
    let no_id = |_: &String| false;
    let no_row = |_: &String, _: &String| -> Option<String> { None };
    let no_owner = |_: &String, _: &String| -> Option<(String, BTreeSet<String>)> { None };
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

// the answer as the fixture writes it: ["wait", id], ["empty"], ["one", id], ["fork", [ids]]
fn head_want(w: &J) -> CommitHead<String> {
    let a = w.arr();
    match a[0].s() {
        "empty" => CommitHead::Empty,
        "one" => CommitHead::One(a[1].s().to_string()),
        "fork" => CommitHead::Fork(a[1].str_set()),
        "wait" => CommitHead::Waits(a[1].s().to_string()),
        x => panic!("{x}"),
    }
}

// a group's head as the fixture writes it: `want`, and beside it `waiting` {tip: [ends]} where the case has one
fn group_want(case: &J, want: &J) -> GroupHead<String> {
    let waiting = match case {
        J::Obj(o) => o.get("waiting").map(|w| w.obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect()),
        _ => None,
    };
    GroupHead { head: head_want(want), waiting: waiting.unwrap_or_default() }
}

fn is_wait(w: &J) -> bool {
    matches!(w, J::Arr(a) if matches!(a.first(), Some(J::Str(s)) if s == "wait"))
}

/// Each case's rows, as listed and reversed.
fn each(cases: &[J], mut f: impl FnMut(&J, &ciris_kernel::layers::Concluded<'_, TRow>, &Obj<String, String>)) {
    for case in cases {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let room = Obj::Row(case.at("room").s().to_string());
            f(case, &c, &room);
        }
    }
}

#[test]
fn the_heads_of_a_groups_commits() {
    let fx = fixture("mls_commit.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    each(fx.at("heads").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let got = with_who(|who| commit_head(c, &law, &DictCut, who, room, &commits));
        let want = group_want(case, case.at("want"));
        cases += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    report("the heads of a group's Commits (check_commit.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_commit_stands() {
    let fx = fixture("mls_commit.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    each(fx.at("standing").arr(), |case, c, room| {
        let id = case.at("commit").s().to_string();
        let got = with_who(|who| branch_standing(c, &law, &DictCut, who, room, &id));
        let want = case.at("want");
        let ok = verdict_matches(&got, want);
        cases += 1;
        if !ok {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    report("a Commit stands (check_commit.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_leaves_a_commit_adds_and_removes() {
    let fx = fixture("mls_commit.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    each(fx.at("delta").arr(), |case, c, room| {
        let id = case.at("commit").s().to_string();
        let got = with_who(|who| commit_delta(c, &law, &DictCut, who, room, &id));
        let want = case.at("want").arr();
        let ok = match &got {
            Ok(d) => {
                !is_wait(case.at("want"))
                    && d.adds.iter().cloned().collect::<Vec<_>>() == want[0].strs()
                    && d.removes.iter().cloned().collect::<Vec<_>>() == want[1].strs()
            }
            Err(w) => is_wait(case.at("want")) && want[1].s() == w.0,
        };
        cases += 1;
        if !ok {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    report("the leaves a Commit adds and removes (check_commit.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_key_package_is_spent_by_a_standing_commit() {
    let fx = fixture("mls_commit.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    each(fx.at("spent").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let package = case.at("package").s().to_string();
        let got = with_who(|who| key_package_spent_by(c, &law, &DictCut, who, room, &commits, &package));
        let spent = with_who(|who| key_package_spent(c, &law, &DictCut, who, room, &commits, &package));
        let want = case.at("want").str_set();
        let ok = got == want && spent != want.is_empty();
        cases += 1;
        if !ok {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    report("a KeyPackage is spent by a standing Commit (check_commit.py)", cases, bad);
    assert_eq!(bad, 0);
}

// true, false, ["wait", id] or ["unrealised", [ends]]
fn verdict_matches(got: &Result<bool, CommitWait<String>>, want: &J) -> bool {
    match (got, want) {
        (Ok(b), J::Bool(w)) => b == w,
        (Err(CommitWait::Row(i)), J::Arr(w)) => w[0].s() == "wait" && w[1].s() == i,
        (Err(CommitWait::Unrealised(e)), J::Arr(w)) => w[0].s() == "unrealised" && w[1].str_set() == *e,
        _ => false,
    }
}

fn standing_matches(got: &Result<bool, ciris_kernel::Wait<String>>, want: &J) -> bool {
    match got {
        Ok(b) => !is_wait(want) && want.b() == *b,
        Err(w) => is_wait(want) && want.arr()[1].s() == w.0,
    }
}

#[test]
fn the_group_and_suite_change() {
    STATES_MLS.with(|c| c.set(true));
    let fx = fixture("mls_m2.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    each(fx.at("standing").arr(), |case, c, room| {
        let id = case.at("commit").s().to_string();
        let got = with_who(|who| branch_standing(c, &law, &DictCut, who, room, &id));
        cases += 1;
        if !verdict_matches(&got, case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    each(fx.at("heads").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let got = with_who(|who| commit_head(c, &law, &DictCut, who, room, &commits));
        let want = group_want(case, case.at("want"));
        cases += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    each(fx.at("spent").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let package = case.at("package").s().to_string();
        let got = with_who(|who| key_package_spent_by(c, &law, &DictCut, who, room, &commits, &package));
        let want = case.at("want").str_set();
        cases += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    each(fx.at("welcome").arr(), |case, c, room| {
        let id = case.at("welcome").s().to_string();
        let got = with_who(|who| welcome_counts(c, &law, &DictCut, who, room, &id));
        cases += 1;
        if !standing_matches(&got, case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    report("a room's MLS group and suite change (check_commit.py Part 6)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_end_of_a_vouch() {
    // M11'' and M12 (check_commit.py Part 7): a vouch's end binds a Commit only where it is in the Commit's past; a
    // last-resort KeyPackage is never spent. The rows state their own `mls` (none: none presented), as mls_m2.json.
    STATES_MLS.with(|c| c.set(false));
    let fx = fixture("mls_m11.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    each(fx.at("standing").arr(), |case, c, room| {
        let id = case.at("commit").s().to_string();
        let got = with_who(|who| branch_standing(c, &law, &DictCut, who, room, &id));
        cases += 1;
        if !verdict_matches(&got, case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    each(fx.at("heads").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let got = with_who(|who| commit_head(c, &law, &DictCut, who, room, &commits));
        let want = group_want(case, case.at("want"));
        cases += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    each(fx.at("spent").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let package = case.at("package").s().to_string();
        let got = with_who(|who| key_package_spent_by(c, &law, &DictCut, who, room, &commits, &package));
        let want = case.at("want").str_set();
        cases += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    each(fx.at("served").arr(), |case, c, room| {
        let commits: Vec<String> = case.at("commits").str_set().into_iter().collect();
        let package = case.at("package").s().to_string();
        let got = with_who(|who| key_package_served(c, &law, &DictCut, who, room, &commits, &package));
        cases += 1;
        if got != case.at("want").b() {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    report("a vouch's end and a last-resort KeyPackage (check_commit.py Part 7)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_joiner_reads_from_its_welcome() {
    // M13 (check_commit.py Part 8): a Welcome counts with no ancestry held, the starts it makes, and the `_from` readings
    // for a reader holding the device keys `me` (a set).
    STATES_MLS.with(|c| c.set(true));
    let fx = fixture("mls_m13.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    let me_of = |case: &J| -> Vec<String> { case.at("me").arr().iter().map(|k| k.s().to_string()).collect() };
    each(fx.at("welcome").arr(), |case, c, room| {
        let id = case.at("welcome").s().to_string();
        let got = with_who(|who| welcome_counts(c, &law, &DictCut, who, room, &id));
        cases += 1;
        if !standing_matches(&got, case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    // the derived start set, fixture and crate
    let starts_ok = |case: &J, c: &ciris_kernel::layers::Concluded<'_, TRow>, room: &Obj<String, String>| {
        let me = case.at("me").arr().iter().map(|k| k.s().to_string()).collect::<Vec<_>>();
        let got = with_who(|who| welcome_starts(c, &law, &DictCut, who, room, &me));
        got == case.at("starts").str_set()
    };
    each(fx.at("standing").arr(), |case, c, room| {
        if !starts_ok(case, c, room) {
            bad += 1;
            eprintln!("  {}: starts differ", case.at("name").s());
        }
        let id = case.at("commit").s().to_string();
        let me = me_of(case);
        let got = with_who(|who| branch_standing_from(c, &law, &DictCut, who, room, &me, &id));
        cases += 1;
        if !verdict_matches(&got, case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    each(fx.at("heads").arr(), |case, c, room| {
        if !starts_ok(case, c, room) {
            bad += 1;
            eprintln!("  {}: starts differ", case.at("name").s());
        }
        let commits = case.at("commits").str_set();
        let me = me_of(case);
        let got = with_who(|who| commit_head_from(c, &law, &DictCut, who, room, &me, &commits));
        let want = group_want(case, case.at("want"));
        cases += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    each(fx.at("delta").arr(), |case, c, room| {
        let id = case.at("commit").s().to_string();
        let me = me_of(case);
        let got = with_who(|who| commit_delta_from(c, &law, &DictCut, who, room, &me, &id));
        let want = case.at("want").arr();
        let ok = match &got {
            Ok(d) => {
                d.adds.iter().cloned().collect::<Vec<_>>() == want[0].strs()
                    && d.removes.iter().cloned().collect::<Vec<_>>() == want[1].strs()
            }
            Err(_) => false,
        };
        cases += 1;
        if !ok {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    report("a joiner reads from its Welcome's Commit (check_commit.py Part 8)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_commit_of_a_leaf_that_has_ended() {
    // check_mls_ended.py (MLS_ENDED_LEAF.md E1 to E10, kernel 0.17.0): the cases and 120 random groups of real rows, each in several arrival orders
    let fx = fixture("mls_ended.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let me: Vec<String> = case.at("me").strs();
        let room = Obj::Row(case.at("room").s().to_string());
        let commits = case.at("commits").str_set();
        // the random groups in two orders, the written cases in five
        let few = if case.at("name").s().starts_with("random") { 2 } else { 5 };
        for order in orders(case.at("rows").arr()).into_iter().take(few) {
            let rows = rows_with_refs(&order, &refs_of(case));
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let mut miss = |what: &str, got: String, want: String| {
                bad += 1;
                eprintln!("  {}: {what}: got {got}, want {want}", case.at("name").s());
            };
            for (id, want) in case.at("verdicts").obj() {
                let got = with_who(|who| match me.is_empty() {
                    true => branch_standing(&c, &law, &DictCut, who, &room, id),
                    false => branch_standing_from(&c, &law, &DictCut, who, &room, &me, id),
                });
                cases += 1;
                if !verdict_matches(&got, want) {
                    miss(id, format!("{got:?}"), format!("{want:?}"));
                }
            }
            let got = with_who(|who| match me.is_empty() {
                true => commit_head(&c, &law, &DictCut, who, &room, &commits),
                false => commit_head_from(&c, &law, &DictCut, who, &room, &me, &commits),
            });
            let want = group_want(case, case.at("head"));
            cases += 1;
            if got != want {
                miss("head", format!("{got:?}"), format!("{want:?}"));
            }
            let got = with_who(|who| welcome_starts(&c, &law, &DictCut, who, &room, &me));
            cases += 1;
            if got != case.at("starts").str_set() {
                miss("starts", format!("{got:?}"), format!("{:?}", case.at("starts")));
            }
            for (k, want) in case.at("spent").obj() {
                let got = with_who(|who| key_package_spent_by(&c, &law, &DictCut, who, &room, &commits, k));
                cases += 1;
                if got != want.str_set() {
                    miss(k, format!("spent by {got:?}"), format!("{want:?}"));
                }
            }
        }
    }
    assert!(cases >= 5 * 52 * 5 + 2 * 120 * 5, "every case of check_mls_ended.py is in the fixture");
    report("a Commit of a leaf that has ended (check_mls_ended.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_welcome_and_commit_door() {
    // check_mls_door.py (MLS_DOOR.md, EDGE_PATH.md row G2): the door of a leaf, of a Commit message, a device's duty and a committer's duty, each case in five arrival orders
    let fx = fixture("mls_door.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    let mut miss = |name: &str, got: String, want: String| {
        bad += 1;
        eprintln!("  {name}: got {got}, want {want}");
    };
    let rows_of = |case: &J, order: &[J]| rows_with_refs(order, &refs_of(case));
    for case in fx.at("door").arr() {
        let room = Obj::Row(case.at("room").s().to_string());
        let vouch = case.at("vouch").s().to_string();
        let commit = case.at("commit").opt_s();
        let stop = if case.at("stop").is_null() { None } else { Some(case.at("stop").i()) };
        let want = case.at("want").strs();
        for order in orders(case.at("rows").arr()) {
            let rows = rows_of(case, &order);
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let presented =
                Presented { vouch: &vouch, presentation_ok: case.at("pres").b(), leaf_is_entry: case.at("leaf").b() };
            let at = match &commit {
                Some(id) => At::Commit(id),
                None => At::Instant(case.at("t").i()),
            };
            let got =
                match with_who(|who| vouch_door(&c, &law, &DictCut, who, &room, &presented, at, stop, Some(2_592_000)))
                {
                    VouchDoor::Read(i) => vec!["read".to_string(), i],
                    VouchDoor::Refused(r) => vec!["refused".to_string(), r.as_str().to_string()],
                    VouchDoor::Waits(i) => vec!["wait".to_string(), i],
                };
            cases += 1;
            if got != want {
                miss(case.at("name").s(), format!("{got:?}"), format!("{want:?}"));
            }
        }
    }
    for case in fx.at("commit").arr() {
        let f = case.at("facts").arr();
        // the four facts of the first writing; the tree and the leaf's refusal are stated where the case has them
        let tree = f.get(4).is_none_or(|b| b.b());
        let leaf = f.get(5).and_then(|l| l.opt_s()).map(|l| match l.as_str() {
            "leaf_vouch_presentation_invalid" => VouchRefusal::PresentationInvalid,
            "leaf_vouch_absent" => VouchRefusal::Absent,
            "leaf_vouch_ended" => VouchRefusal::Ended,
            "leaf_vouch_other_room" => VouchRefusal::OtherRoom,
            "leaf_vouch_other_leaf" => VouchRefusal::OtherLeaf,
            "leaf_vouch_not_by_member" => VouchRefusal::NotByMember,
            "leaf_vouch_suite_retired" => VouchRefusal::SuiteRetired,
            x => panic!("a leaf refusal {x}"),
        });
        let facts = MessageFacts {
            external: f[0].b(),
            group_is_rows: f[1].b(),
            suite_is_rows: f[2].b(),
            adds_cited: f[3].b(),
            tree_is_rows: tree,
            leaf,
        };
        let got = match commit_door(&facts) {
            Ok(()) => vec!["ok".to_string()],
            Err(r) => vec!["refused".to_string(), r.as_str().to_string()],
        };
        cases += 1;
        if got != case.at("want").strs() {
            miss(case.at("name").s(), format!("{got:?}"), format!("{:?}", case.at("want")));
        }
    }
    for case in fx.at("duty").arr() {
        let room = Obj::Row(case.at("room").s().to_string());
        let me = case.at("me").strs();
        let applied = case.at("applied").str_set();
        let facts = DeviceFacts {
            applied: &applied,
            seated: case.at("seated").b(),
            host_asks: case.at("host_asks").b(),
            cannot_follow: case.at("cannot_follow").b(),
        };
        let mut want: Vec<Vec<String>> = case.at("want").arr().iter().map(|d| d.strs()).collect();
        want.sort();
        for order in orders(case.at("rows").arr()) {
            let rows = rows_of(case, &order);
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let mut got: Vec<Vec<String>> = with_who(|who| device_duty(&c, &law, &DictCut, who, &room, &me, &facts))
                .into_iter()
                .map(|d| match d {
                    Duty::Wait { start, row } => vec!["wait".to_string(), start, row],
                    Duty::Go(s) => vec!["go".to_string(), s],
                    Duty::Hold(s) => vec!["hold".to_string(), s],
                    Duty::Ask(w) => vec![
                        "ask".to_string(),
                        match w {
                            AskWhy::Removed => "removed",
                            AskWhy::Host => "host",
                            AskWhy::Line => "line",
                        }
                        .to_string(),
                    ],
                    Duty::Asked(a) => vec!["asked".to_string(), a],
                })
                .collect();
            got.sort();
            cases += 1;
            if got != want {
                miss(case.at("name").s(), format!("{got:?}"), format!("{want:?}"));
            }
        }
    }
    for case in fx.at("welcome").arr() {
        let room = Obj::Row(case.at("room").s().to_string());
        let me = case.at("me").strs();
        let applied = case.at("applied").str_set();
        let welcome = case.at("welcome").s().to_string();
        let want = case.at("want").strs();
        for order in orders(case.at("rows").arr()) {
            let rows = rows_of(case, &order);
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got = match with_who(|who| welcome_over_group(&c, &law, &DictCut, who, &room, &me, &welcome, &applied))
            {
                WelcomeOver::Applies(s) => vec!["applies".to_string(), s],
                WelcomeOver::Wait { start, row } => vec!["wait".to_string(), start, row],
                WelcomeOver::Applied(s) => vec!["applied".to_string(), s],
                WelcomeOver::Keeps => vec!["keeps".to_string()],
            };
            cases += 1;
            if got != want {
                miss(case.at("name").s(), format!("{got:?}"), format!("{want:?}"));
            }
        }
    }
    for case in fx.at("committer").arr() {
        let room = Obj::Row(case.at("room").s().to_string());
        let (me, heads, names) = (case.at("me").s().to_string(), case.at("heads").strs(), case.at("names").strs());
        let (tree, commits) = (case.at("tree").str_set(), case.at("commits").strs());
        let plan = Plan {
            me: &me,
            heads: &heads,
            names: &names,
            t: case.at("t").i(),
            tree: &tree,
            commits: &commits,
            suite: case.at("suite").i() as u64,
        };
        for order in orders(case.at("rows").arr()) {
            let rows = rows_of(case, &order);
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got = with_who(|who| committer_duty(&c, &law, &DictCut, who, &room, &plan));
            let want = case.at("want");
            let ok = match (&got, want) {
                (Err(x), J::Arr(w)) => w[0].s() == "wait" && w[1].s() == x.0,
                (Ok(d), J::Obj(_)) => {
                    let own = match d.own {
                        Own::Commit => "commit",
                        Own::Update => "update",
                        Own::None => "none",
                    };
                    let adds: BTreeMap<String, BTreeSet<String>> =
                        want.at("adds").obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect();
                    own == want.at("own").s()
                        && d.removes == want.at("removes").str_set()
                        && d.cites == want.at("cites").str_set()
                        && d.adds == adds
                }
                _ => false,
            };
            cases += 1;
            if !ok {
                miss(case.at("name").s(), format!("{got:?}"), format!("{want:?}"));
            }
            // what the Commit may carry, asked before it is a row: the withdrawals named with the rows it names
            if !case.at("leaves").is_null() {
                let named: Vec<String> = names.iter().cloned().chain(want.at("cites").strs()).collect();
                let got = with_who(|who| leaves_before(&c, &law, &DictCut, who, &room, &heads, &named, &plan.t));
                cases += 1;
                if got.as_ref().map(|s| s.iter().cloned().collect::<Vec<_>>()) != Ok(case.at("leaves").strs()) {
                    miss(case.at("name").s(), format!("leaves {got:?}"), format!("{:?}", case.at("leaves")));
                }
            }
        }
    }
    assert!(cases >= 64 * 2, "every case of check_mls_door.py is in the fixture");
    report("the Welcome and Commit door (check_mls_door.py)", cases, bad);
    assert_eq!(bad, 0);
}

// rows read in several arrival orders: as listed, reversed, and rotated
fn orders(rows: &[J]) -> Vec<Vec<J>> {
    let mut out = vec![rows.to_vec(), rows.iter().rev().cloned().collect()];
    for k in [3usize, 7, 11] {
        let mut r = rows.to_vec();
        let n = r.len();
        r.rotate_left(k % n);
        out.push(r);
    }
    out
}

#[test]
fn a_reader_decided_against_is_started_again() {
    // "Decided against" (check_commit.py Part 9, DECIDED_AGAINST.md, kernel 0.12.2): the fourth case of a reader's start. Every
    // case's `starts` is the set `welcome_starts` returns for the reader `me`; each is read in five arrival orders, and a field
    // of a case that this replay does not read fails it.
    STATES_MLS.with(|c| c.set(true));
    let fx = fixture("mls_m13.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    let read: BTreeSet<&str> = ["name", "rows", "refs", "room", "me", "want"].into_iter().collect();
    for case in fx.at("starts").arr() {
        let keys: BTreeSet<&str> = case.obj().keys().map(|k| k.as_str()).collect();
        assert_eq!(keys, read, "{}: a field this replay does not read", case.at("name").s());
        let me: Vec<String> = case.at("me").arr().iter().map(|k| k.s().to_string()).collect();
        let room = Obj::Row(case.at("room").s().to_string());
        for order in orders(case.at("rows").arr()) {
            let rows = rows_with_refs(&order, &refs_of(case));
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got = with_who(|who| welcome_starts(&c, &law, &DictCut, who, &room, &me));
            cases += 1;
            if got != case.at("want").str_set() {
                bad += 1;
                eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
            }
        }
    }
    assert!(cases >= 5 * 40, "the Part 9 cases are in the fixture");
    report("a reader decided against (check_commit.py Part 9)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_question_grows_with_its_rows_and_no_faster() {
    // Growth, counted and not timed: the same question (the reader's starts) over a group of 10, 100, 400 and 2,000 Commits and 20 members, a
    // fifth of the Commits signed by the reader. Two things are counted: how often a Commit's links and kind are read, and the most heap the
    // question holds beyond the rows (the sets it builds). Each must grow about as the rows do: 4 times the rows cost at most 6 times, and the
    // same for 5 times (400 to 2,000). A chain kept for every Commit would hold n*n/2 entries and fail the second. The time for 2,000 is printed only
    STATES_MLS.with(|c| c.set(true));
    let fx = fixture("mls_m13.json");
    let law = law_of(fx.at("law"));
    let mut seen: Vec<(usize, u64, isize)> = Vec::new();
    for case in fx.at("growth").arr() {
        let me: Vec<String> = case.at("me").arr().iter().map(|k| k.s().to_string()).collect();
        let room = Obj::Row(case.at("room").s().to_string());
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let c = conclude(kept(&rows, |_| true), |_| true, None);
        READS.with(|r| r.set(0));
        let base = LIVE.with(|l| l.get());
        PEAK.with(|p| p.set(base));
        let t = std::time::Instant::now();
        let got = with_who(|who| welcome_starts(&c, &law, &DictCut, who, &room, &me));
        let took = t.elapsed();
        let (n, held) = (READS.with(|r| r.get()), PEAK.with(|p| p.get()) - base);
        assert_eq!(got, case.at("want").str_set(), "{}", case.at("name").s());
        eprintln!("  {}: {} Commit reads, {} bytes held at most, {:?}", case.at("name").s(), n, held, took);
        seen.push((case.at("commits").i() as usize, n, held.max(1)));
    }
    assert_eq!(seen.len(), 4, "10, 100, 400 and 2,000 Commits");
    for w in seen.windows(2) {
        let (rows, reads, held) =
            (w[1].0 as f64 / w[0].0 as f64, w[1].1 as f64 / w[0].1.max(1) as f64, w[1].2 as f64 / w[0].2 as f64);
        let room = 1.5 * rows + 2.0;
        assert!(reads <= room, "{} to {} Commits: reads grew {reads:.1} times, rows {rows:.1}", w[0].0, w[1].0);
        assert!(held <= room, "{} to {} Commits: heap held grew {held:.1} times, rows {rows:.1}", w[0].0, w[1].0);
    }
}

#[test]
fn the_field_case_of_a_call_and_a_room() {
    // Edge's field case, written by hand: A adds C and B adds D on one predecessor; X decides for A's line and names B's in
    // `further_prev`; D has placed its KeyPackage row naming B's Commit, so it is no Joiner. D's `welcome_starts` holds the
    // Welcome into the deciding line (Y, on X, made by another member and spending the KeyPackage that names X), for a room's group
    // and for a call's. The world (the seat, vouch and KeyPackage rows, among them that ask) is the fixture case DA.1's; its
    // Commits, row and Welcomes are replaced by the ones written here, signed as there.
    STATES_MLS.with(|c| c.set(true));
    let fx = fixture("mls_m13.json");
    let law = law_of(fx.at("law"));
    let case = fx.at("starts").arr().iter().find(|c| c.at("name").s().starts_with("DA.1 ")).expect("DA.1");
    let ours = ["g0", "pa", "pb", "x", "y", "ack0", "wb", "wy"];
    let world: Vec<J> = case.at("rows").arr().iter().filter(|r| !ours.contains(&r.at("id").s())).cloned().collect();
    let find = |id: &str| case.at("rows").arr().iter().find(|r| r.at("id").s() == id).expect(id).clone();
    let (tc, tk, tw) = (find("pa"), find("ack0"), find("wb"));
    let strs = |xs: &[&str]| J::Arr(xs.iter().map(|x| J::Str(x.to_string())).collect());
    let commit =
        |id: &str, prev: Option<&str>, further: &[&str], cites: &[&str], leaves: &[&str], call: bool, by: &str| {
            let mut m = tc.obj().clone();
            let mut names = vec!["addp", "a3", "v1", "v2", "v3"];
            names.extend(prev);
            names.extend(further.iter().copied());
            m.insert("id".into(), J::Str(id.into()));
            m.insert("prev".into(), prev.map_or(J::Null, |p| J::Str(p.into())));
            m.insert("further".into(), strs(further));
            m.insert("cites".into(), strs(cites));
            m.insert("leaves".into(), strs(leaves));
            m.insert("names".into(), strs(&names));
            m.insert("signer".into(), J::Str(by.into()));
            if call {
                m.insert("call".into(), J::Str("ab".repeat(32)));
            }
            J::Obj(m)
        };
    let ack = |id: &str, of: &str| {
        let mut m = tk.obj().clone();
        m.insert("id".into(), J::Str(id.into()));
        m.insert("names".into(), strs(&["a3", of]));
        J::Obj(m)
    };
    let welcome = |id: &str, of: &str, by: &str| {
        let mut m = tw.obj().clone();
        m.insert("signer".into(), J::Str(by.into()));
        m.insert("id".into(), J::Str(id.into()));
        m.insert("cites".into(), J::Str(of.into()));
        m.insert("names".into(), strs(&[of]));
        J::Obj(m)
    };
    for call in [false, true] {
        let (l3, l2) = (["d1", "d3"], ["d1", "d2", "d3"]);
        let mut rows = world.clone();
        rows.extend([
            commit("g0", None, &[], &[], &l3, call, "a"),
            commit("pa", Some("g0"), &[], &[], &l3, call, "a"), // A's branch: adds C
            commit("pb", Some("g0"), &[], &["kd0"], &l2, call, "a"), // B's branch: adds D (d2)
            commit("x", Some("pa"), &["pb"], &[], &l3, call, "a"), // X decides for A's line, names B's
            commit("y", Some("x"), &[], &["kd1"], &l2, call, "b"), // Y on X adds D again
            ack("ack0", "pb"),                                  // D's owed row: it took B's Commit
            welcome("wb", "pb", "a"),
        ]);
        // D holds a tree only for the Commits in the past of its start (g0, pb) and for the Commit its Welcome cites (y): none for
        // A's Commit or for X
        for r in rows.iter_mut() {
            if let J::Obj(m) = r {
                if matches!(m.get("id"), Some(J::Str(i)) if i == "pa" || i == "x") {
                    m.insert("leaves".into(), J::Null);
                }
            }
        }
        let with_y: Vec<J> = rows.iter().cloned().chain([welcome("wy", "y", "b")]).collect();
        let me = vec!["d2".to_string()];
        let refs = refs_of(case);
        let room = Obj::Row(case.at("room").s().to_string());
        for (what, rs, want) in [
            ("with the Welcome into the deciding line", &with_y, ["pb", "y"].as_slice()),
            ("without it", &rows, ["pb"].as_slice()),
        ] {
            for order in orders(rs) {
                let t = rows_with_refs(&order, &refs);
                let c = conclude(kept(&t, |_| true), |_| true, None);
                let got = with_who(|who| welcome_starts(&c, &law, &DictCut, who, &room, &me));
                let want: BTreeSet<String> = want.iter().map(|x| x.to_string()).collect();
                assert_eq!(got, want, "call {call}, {what}");
                if rs.len() == with_y.len() {
                    // D reads its old line and the start y as two heads: it holds no tree for X, so y shadows nothing
                    let all: BTreeSet<String> = ["g0", "pa", "pb", "x", "y"].iter().map(|x| x.to_string()).collect();
                    let h = with_who(|who| commit_head_from(&c, &law, &DictCut, who, &room, &me, &all));
                    assert_eq!(
                        h.head,
                        CommitHead::Fork(["pb", "y"].iter().map(|x| x.to_string()).collect()),
                        "call {call}"
                    );
                    assert!(h.waiting.is_empty(), "call {call}");
                }
            }
        }
    }
}

#[test]
fn a_commits_vouches_are_its_leaves_by_vouch() {
    // `vouches_for_commit` (0.8.0) is `members_for_commit` with the vouches: the same devices, each with the held vouches
    // it stands under, every one a row the device signed. Over every Commit of the Commit fixtures, both orders.
    STATES_MLS.with(|c| c.set(false));
    let (mut cases, mut bad) = (0usize, 0usize);
    for name in ["mls_m11.json", "mls_commit.json"] {
        let fx = fixture(name);
        let law = law_of(fx.at("law"));
        each(fx.at("standing").arr(), |case, c, room| {
            let id = case.at("commit").s().to_string();
            let (keys, by) = with_who(|who| {
                (
                    members_for_commit(c, &law, &DictCut, who, room, &id),
                    vouches_for_commit(c, &law, &DictCut, who, room, &id),
                )
            });
            cases += 1;
            let ok = match (&keys, &by) {
                (Ok(k), Ok(m)) => {
                    m.keys().cloned().collect::<BTreeSet<_>>() == *k
                        && m.iter().all(|(d, vs)| {
                            !vs.is_empty() && vs.iter().all(|v| c.g.idx(v).is_some_and(|i| c.g.row(i).signer == *d))
                        })
                }
                (Err(a), Err(b)) => a == b,
                _ => false,
            };
            if !ok {
                bad += 1;
                eprintln!("  {name} {}: keys {keys:?}, vouches {by:?}", case.at("name").s());
            }
        });
    }
    report("a Commit's vouches by device are its leaves (vouches_for_commit)", cases, bad);
    assert!(cases > 0);
    assert_eq!(bad, 0);
}
