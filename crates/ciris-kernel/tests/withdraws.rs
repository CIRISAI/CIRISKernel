//! Differential: who may withdraw a row (CC 2.4.1.1, rules 0 to 4), against `models/causal_kernel/withdraws.py`
//! (fixture `withdraws.json`: `check_withdraws.py`'s case table and a sample of its bounded sweep) through
//! `withdraws::admits`. The takedown (`withdraws::taken_down`) is checked in `seat.rs`, against every takedown
//! notice of `check_lone_acts.py`'s cases.

mod common;
use ciris_kernel::withdraws::{admits, Parties, Refusal, WithdrawRow};
use common::*;
use std::collections::BTreeMap;

struct WRow {
    id: String,
    signer: String,
    subjects: Vec<String>,
    cosigned: bool,
    quorum: bool,
    owner_binding: bool,
    agent: bool,
    head: Option<String>,
}

impl WithdrawRow for WRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn subjects(&self) -> &[String] {
        &self.subjects
    }
    fn cosigned(&self) -> bool {
        self.cosigned
    }
    fn quorum(&self) -> bool {
        self.quorum
    }
    fn owner_binding(&self) -> bool {
        self.owner_binding
    }
    fn agent(&self) -> bool {
        self.agent
    }
    fn head(&self) -> Option<&String> {
        self.head.as_ref()
    }
}

fn wrow(j: &J) -> WRow {
    WRow {
        id: j.at("id").s().to_string(),
        signer: j.at("signer").s().to_string(),
        subjects: j.at("subjects").strs(),
        cosigned: j.at("cosigned").b(),
        quorum: j.at("quorum").b(),
        owner_binding: j.at("owner_binding").b(),
        agent: j.at("agent").b(),
        head: j.at("head").opt_s(),
    }
}

// the fixture's answer, written the way the crate's is rendered below
fn want(j: &J) -> String {
    let a = j.arr();
    match a[0].s() {
        "admitted" => format!("admitted:{}:{}", a[1].s(), a[2].i()),
        "wait" => format!("wait:{}", a[1].s()),
        other => other.to_string(),
    }
}

#[test]
fn who_may_withdraw() {
    let fx = fixture("withdraws.json");
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("cases").arr() {
        let (w, t) = (wrow(case.at("w")), wrow(case.at("t")));
        let persons: BTreeMap<String, String> =
            case.at("persons").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let affiliations = case.at("affiliations").str_set();
        let competing = case.at("competing").str_set();
        let kept = case.at("kept").str_set();
        let triples = |k: &str| -> BTreeMap<(String, String), String> {
            let key = |r: &J| (r.arr()[0].s().to_string(), r.arr()[1].s().to_string());
            case.at(k).arr().iter().map(|r| (key(r), r.arr()[2].s().to_string())).collect()
        };
        let (proxies, delegates, recoveries) = (triples("proxies"), triples("delegates"), triples("recoveries"));
        let past: BTreeMap<(String, String), bool> = case
            .at("past")
            .arr()
            .iter()
            .map(|r| ((r.arr()[0].s().to_string(), r.arr()[1].s().to_string()), r.arr()[2].b()))
            .collect();
        let same_person = |a: &String, b: &String| persons.get(a).is_some() && persons.get(a) == persons.get(b);
        let same_author = |a: &String, b: &String| a == b || same_person(a, b);
        let not_affiliation = |k: &String| !affiliations.contains(k);
        let proxy_live = |h: &String, s: &String| proxies.get(&(h.clone(), s.clone())).cloned();
        let delegate_live = |f: &String, s: &String| delegates.get(&(f.clone(), s.clone())).cloned();
        let owner_recovery = |f: &String, s: &String| recoveries.get(&(f.clone(), s.clone())).cloned();
        let owner_at_head = |h: &String, a: &String| -> Option<(String, String)> {
            case.at("owner_at_head")
                .arr()
                .iter()
                .find(|r| r.arr()[0].s() == h && r.arr()[1].s() == a)
                .map(|r| (r.arr()[2].s().to_string(), r.arr()[3].s().to_string()))
        };
        let is_competing = |h: &String| competing.contains(h);
        let is_kept = |i: &String| kept.contains(i);
        let who = Parties {
            not_affiliation: &not_affiliation,
            same_person: &same_person,
            same_author: &same_author,
            proxy_live: &proxy_live,
            delegate_live: &delegate_live,
            owner_recovery: &owner_recovery,
            owner_at_head: &owner_at_head,
            competing: &is_competing,
            kept: &is_kept,
        };
        let in_past = |d: &String, w: &String| -> Result<bool, String> {
            past.get(&(d.clone(), w.clone())).copied().ok_or_else(|| d.clone())
        };
        let got = match admits(&w, &t, &in_past, &who) {
            Ok(a) => format!("admitted:{}:{}", a.target, a.rule),
            Err(Refusal::Wait(i)) => format!("wait:{i}"),
            Err(Refusal::Kept) => "kept".to_string(),
            Err(Refusal::NotAdmitted) => "not_admitted".to_string(),
        };
        n += 1;
        if got != want(case.at("want")) {
            bad += 1;
            eprintln!("{}: crate {got}, fixture {}", case.at("name").s(), want(case.at("want")));
        }
    }
    report("who may withdraw a row (check_withdraws.py case table)", n, bad);
    assert_eq!(bad, 0);
}

/// The refusal's name is the Constitution's reason for the one that is no wait
#[test]
fn the_refusal_reason() {
    assert_eq!(Refusal::<String>::NotAdmitted.as_str(), "federation_withdraws_not_admitted");
}
