//! Differential: the MLS Commit readings (`mls::commit_head`, `mls::branch_standing`, `mls::commit_delta`,
//! `mls::key_package_spent_by`), against `models/causal_kernel/check_commit.py` (fixture `mls_commit.json`), which reads
//! the Constitution's checked model `formal/mls_commit`. Every case's rows are concluded by the accept-all rule. Each case
//! is read with the rows as listed and reversed.

mod common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::mls::{
    branch_standing, commit_delta, commit_head, key_package_spent, key_package_spent_by, CommitHead, CommitRow,
};
use ciris_kernel::seat::Obj;
use ciris_kernel::withdraws::Parties;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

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
        let want = case.at("want");
        let ok = match &got {
            Ok(ids) => {
                !is_wait(want)
                    && ids.iter().cloned().collect::<Vec<_>>() == want.strs()
                    && spent == Ok(!want.arr().is_empty())
            }
            Err(w) => is_wait(want) && want.arr()[1].s() == w.0 && spent.as_ref().err() == Some(w),
        };
        cases += 1;
        if !ok {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
        }
    });
    report("a KeyPackage is spent by a standing Commit (check_commit.py)", cases, bad);
    assert_eq!(bad, 0);
}
