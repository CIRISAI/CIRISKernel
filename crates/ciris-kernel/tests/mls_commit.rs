//! Differential: the MLS Commit readings (`mls::commit_head`, `mls::branch_standing`, `mls::commit_delta`,
//! `mls::key_package_spent_by`), against `models/causal_kernel/check_commit.py` (fixture `mls_commit.json`), which reads
//! the Constitution's checked model `formal/mls_commit`. Every case's rows are concluded by the accept-all rule. Each case
//! is read with the rows as listed and reversed.

mod common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::mls::{
    branch_standing, branch_standing_from, commit_delta, commit_delta_from, commit_head, commit_head_from,
    key_package_served, key_package_spent, key_package_spent_by, members_for_commit, vouches_for_commit,
    welcome_counts, welcome_starts, CommitHead, CommitRow, Mls, WelcomeRow, SUITE_CLASSICAL,
};
use ciris_kernel::seat::Obj;
use ciris_kernel::withdraws::Parties;
use common::*;
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};

thread_local! {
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
        self.kind == "commit"
    }
    fn commit_prev(&self) -> Option<&String> {
        if self.kind == "commit" {
            self.prev.as_ref()
        } else {
            None
        }
    }
    fn commit_further_prev(&self) -> &[String] {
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
        let want = head_want(case.at("want"));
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
        let ok = match &got {
            Ok(b) => !is_wait(want) && want.b() == *b,
            Err(w) => is_wait(want) && want.arr()[1].s() == w.0,
        };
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
        if !standing_matches(&got, case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    each(fx.at("heads").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let got = with_who(|who| commit_head(c, &law, &DictCut, who, room, &commits));
        let want = head_want(case.at("want"));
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
        if !standing_matches(&got, case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
        }
    });
    each(fx.at("heads").arr(), |case, c, room| {
        let commits = case.at("commits").str_set();
        let got = with_who(|who| commit_head(c, &law, &DictCut, who, room, &commits));
        let want = head_want(case.at("want"));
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
        if !standing_matches(&got, case.at("want")) {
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
        let want = head_want(case.at("want"));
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
