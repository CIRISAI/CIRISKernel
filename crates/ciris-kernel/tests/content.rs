//! Differential: room content after a member's seat ends, against the case table of
//! `models/causal_kernel/conferral_content.py` (fixture `conferral_content.json`, which persist also runs):
//! every content row's `counted`, `in_force` and deciding rule, with the rows listed in each arrival order the
//! fixture gives and in reverse; then what a past that cannot tell does. The table holds receipts beside tips,
//! the reader's line on an end, removals of the member's keys, rows of two rooms, and retractions by a party a
//! row names (`subject_key_ids`).

use crate::common;
use ciris_kernel::content::{answers, answers_named, changed_named, Answer, ContentRow, Kind, Seat, SeatAt};
use ciris_kernel::withdraws::Parties;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug)]
struct CRow {
    id: String,
    kind: Kind,
    signer: String,
    names: Vec<String>,
    head: Option<String>,
    prev: Vec<String>,
    tips: Vec<String>,
    retracts: Option<String>,
    extends: Option<String>,
    seat: SeatAt,
    room: Option<String>,
    removes: Option<String>,
    concludes: bool,
    subjects: Vec<String>,
}

impl ContentRow for CRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> Kind {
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
        &self.tips
    }
    fn retracts(&self) -> Option<&String> {
        self.retracts.as_ref()
    }
    fn extends(&self) -> Option<&String> {
        self.extends.as_ref()
    }
    fn seat(&self) -> SeatAt {
        self.seat
    }
    fn parents(&self) -> &[String] {
        if self.kind == Kind::Head {
            &self.names
        } else {
            &[]
        }
    }
    fn room(&self) -> Option<&String> {
        self.room.as_ref()
    }
    fn removes(&self) -> Option<&String> {
        self.removes.as_ref()
    }
    fn concludes(&self) -> bool {
        self.concludes
    }
    fn subjects(&self) -> &[String] {
        &self.subjects
    }
}

fn row(j: &J) -> CRow {
    let opt = |k: &str| j.get(k).and_then(|v| v.opt_s());
    let list = |k: &str| j.get(k).map(|v| v.strs()).unwrap_or_default();
    CRow {
        id: j.at("id").s().to_string(),
        kind: match j.at("kind").s() {
            "head" => Kind::Head,
            "act" => Kind::Content,
            "end" => Kind::End,
            "tips" => Kind::Tips,
            "ack" => Kind::Ack,
            "keyend" => Kind::KeyEnd,
            "receipt" => Kind::Other,
            k => panic!("kind {k}"),
        },
        signer: j.at("signer").s().to_string(),
        names: j.at("names").strs(),
        head: opt("head"),
        prev: list("prev"),
        // a key removal's trusted rows are the rows it names
        tips: if j.at("kind").s() == "keyend" { j.at("names").strs() } else { list("trusted_through") },
        retracts: if opt("compose").as_deref() == Some("retract") { opt("target") } else { None },
        extends: opt("extends"),
        seat: match opt("seat").as_deref() {
            Some("admits") => SeatAt::Admits,
            Some("out") => SeatAt::Out,
            _ => SeatAt::Sits,
        },
        room: opt("room"),
        removes: opt("removes"),
        concludes: j.get("concludes").is_some_and(|v| v.b()),
        subjects: list("subject_key_ids"),
    }
}

/// The causal past by what the held rows name for the door. `hidden` is a row the caller does not hold: a walk
/// that reaches it cannot tell, and says which row it needs.
fn in_past(by: &BTreeMap<&str, &CRow>, hidden: Option<&str>, a: &str, b: &str) -> Result<bool, String> {
    let (mut todo, mut seen, mut need) = (vec![b], BTreeSet::new(), None);
    while let Some(x) = todo.pop() {
        if Some(x) == hidden {
            need = Some(x.to_string());
            continue;
        }
        let Some(r) = by.get(x) else { continue };
        for n in &r.names {
            if n == a {
                return Ok(true);
            }
            if seen.insert(n.as_str()) {
                todo.push(n.as_str());
            }
        }
    }
    need.map_or(Ok(false), Err)
}

/// The parties of the fixture (`conferral_content.py` `PARTY_OF`): every key but the affiliation's `A` and the
/// room's count is a party's (a person's, or the agent G's), and B, B2 are one person's keys, as are S, S2.
fn person_of(k: &str) -> Option<&str> {
    match k {
        "A" | "count" => None,
        "B" | "B2" => Some("b"),
        "S" | "S2" => Some("s"),
        k => Some(k),
    }
}

fn not_affiliation(k: &str) -> bool {
    person_of(k).is_some()
}

fn same_person(a: &str, b: &str) -> bool {
    person_of(a).is_some() && person_of(a) == person_of(b)
}

fn no_key(_: &String) -> bool {
    false
}

fn same_key(a: &String, b: &String) -> bool {
    a == b
}

fn no_owners(_: &String, _: &String) -> Option<(String, std::collections::BTreeSet<String>)> {
    None
}

fn no_delegate(_: &String, _: &String) -> Option<String> {
    None
}

/// The parties the fixture's readings give: a named party by person, no proxy, no delegate, nothing kept
fn parties<'a>(
    party: &'a dyn Fn(&String) -> bool,
    same: &'a dyn Fn(&String, &String) -> bool,
) -> Parties<'a, String, String> {
    Parties {
        not_affiliation: party,
        same_person: same,
        same_author: &same_key,
        proxy_live: &no_delegate,
        delegate_live: &no_delegate,
        owner_recovery: &no_delegate,
        owner_at_head: &no_owners,
        competing: &no_key,
        kept: &no_key,
    }
}

fn run(rows: &[&CRow], hidden: Option<&str>) -> BTreeMap<String, Answer<String>> {
    let seat = Seat { member: &|k: &String| k == "B" || k == "B2", counted: &|k: &String| k == "count" };
    let by: BTreeMap<&str, &CRow> = rows.iter().map(|r| (r.id.as_str(), *r)).collect();
    let (party, same) = (|k: &String| not_affiliation(k), |a: &String, b: &String| same_person(a, b));
    let nm = parties(&party, &same);
    answers_named(rows, &seat, &nm, &|a: &String, b: &String| in_past(&by, hidden, a, b))
}

/// `answers`, which reads no named party's retraction
fn run_plain(rows: &[&CRow]) -> BTreeMap<String, Answer<String>> {
    let seat = Seat { member: &|k: &String| k == "B" || k == "B2", counted: &|k: &String| k == "count" };
    let by: BTreeMap<&str, &CRow> = rows.iter().map(|r| (r.id.as_str(), *r)).collect();
    answers(rows, &seat, &|a: &String, b: &String| in_past(&by, None, a, b))
}

fn show(a: &Answer<String>) -> (bool, bool, String) {
    match a {
        Answer::Judged(j) => (j.counted, j.in_force, j.rule.as_str().to_string()),
        Answer::Undecided(i) => panic!("undecided, needs {i}"),
    }
}

/// The fixture's cases under `count_first`, the rule this crate implements. A case under another `merge`
/// states what a rejected reading gives, and is not run.
fn cases(fx: &J) -> Vec<&J> {
    let all = fx.at("cases").arr();
    let run: Vec<&J> = all.iter().filter(|c| c.at("merge").s() == "count_first").collect();
    assert!(run.len() + 1 >= all.len() && !run.is_empty(), "the fixture's merges changed");
    run
}

/// The histories of the worlds fixture, each with the roster heads of its group.
fn worlds(fx: &J) -> Vec<(Vec<CRow>, &J)> {
    let mut out = Vec::new();
    for g in fx.at("groups").arr() {
        let heads: Vec<CRow> = g.at("heads").arr().iter().map(row).collect();
        out.extend(g.at("worlds").arr().iter().map(|w| (heads.clone(), w)));
    }
    out
}

#[test]
fn case_table() {
    let fx = fixture("conferral_content.json");
    let (mut n, mut bad) = (0, 0);
    for c in cases(&fx) {
        let rows: Vec<CRow> = c.at("rows").arr().iter().map(row).collect();
        let by: BTreeMap<&str, &CRow> = rows.iter().map(|r| (r.id.as_str(), r)).collect();
        let want: BTreeMap<String, (bool, bool, String)> = c
            .at("answers")
            .obj()
            .iter()
            .map(|(k, v)| (k.clone(), (v.at("counted").b(), v.at("in_force").b(), v.at("rule").s().to_string())))
            .collect();
        let mut lists: Vec<Vec<&CRow>> = vec![rows.iter().collect(), rows.iter().rev().collect()];
        for o in c.at("orders").arr() {
            lists.push(o.strs().iter().map(|i| by[i.as_str()]).collect());
        }
        for list in lists {
            n += 1;
            let got: BTreeMap<String, (bool, bool, String)> =
                run(&list, None).iter().map(|(k, a)| (k.clone(), show(a))).collect();
            if got != want {
                bad += 1;
                eprintln!("{}: got {got:?}, want {want:?}", c.at("name").s());
            }
        }
    }
    report("room content after a seat ends (conferral_content.py case table)", n, bad);
    assert_eq!(bad, 0);
}

/// `answers` reads no retraction by a party a row names: on a case where no row names anyone it gives what
/// `answers_named` gives, and on a case where a named party's retraction takes a row out it leaves that row in.
#[test]
fn answers_reads_no_named_party() {
    let fx = fixture("conferral_content.json");
    let (mut n, mut bad, mut differ) = (0, 0, 0);
    for c in cases(&fx) {
        let rows: Vec<CRow> = c.at("rows").arr().iter().map(row).collect();
        let list: Vec<&CRow> = rows.iter().collect();
        let (plain, with) = (run_plain(&list), run(&list, None));
        n += 1;
        if rows.iter().all(|r| r.subjects.is_empty()) {
            if plain != with {
                bad += 1;
                eprintln!("{}: answers differs from answers_named with no row naming anyone", c.at("name").s());
            }
            continue;
        }
        for (x, a) in &with {
            let p = plain.get(x).map(show).expect("the same rows are answered");
            let w = show(a);
            if w.2 == "W.retracted" && p.2 != "W.retracted" {
                differ += 1;
            } else if p != w {
                bad += 1;
                eprintln!("{}: {x} is {p:?} under answers, {w:?} under answers_named", c.at("name").s());
            }
        }
    }
    assert!(differ > 0, "no case has a named party's retraction");
    report("room content, answers against answers_named (a named party's retraction alone differs)", n, bad);
    assert_eq!(bad, 0);
}

/// Every history of up to three rows and a sample of those of four, as `check_conferral_content.py` builds
/// them, against the reference's answers (fixture `conferral_content_worlds.json`).
#[test]
fn histories() {
    let fx = fixture("conferral_content_worlds.json");
    let (mut n, mut bad) = (0, 0);
    for (heads, w) in worlds(&fx) {
        let rows: Vec<CRow> = w.at("rows").arr().iter().map(row).collect();
        let list: Vec<&CRow> = heads.iter().chain(rows.iter()).collect();
        let got = run(&list, None);
        for (x, v) in w.at("answers").obj() {
            n += 1;
            let want = (v.arr()[0].b(), v.arr()[1].b(), v.arr()[2].s().to_string());
            if got.get(x).map(show) != Some(want.clone()) {
                bad += 1;
                if bad <= 5 {
                    eprintln!("{x}: got {:?}, want {want:?}, rows {rows:?}", got.get(x));
                }
            }
        }
        if got.len() != w.at("answers").obj().len() {
            bad += 1;
        }
    }
    report("room content, histories built row by row (conferral_content.py)", n, bad);
    assert_eq!(bad, 0);
}

/// Folding row by row with `changed` ends at `answers` over the same rows: over every history of the worlds
/// fixture, in the order it was built and with its rows arriving in reverse where the door allows.
#[test]
fn the_fold_by_arrival() {
    let fx = fixture("conferral_content_worlds.json");
    let seat = Seat { member: &|k: &String| k == "B" || k == "B2", counted: &|k: &String| k == "count" };
    let (party, same) = (|k: &String| not_affiliation(k), |a: &String, b: &String| same_person(a, b));
    let nm = parties(&party, &same);
    let (mut n, mut bad) = (0, 0);
    for (heads, w) in worlds(&fx) {
        let rows: Vec<CRow> = w.at("rows").arr().iter().map(row).collect();
        // the build order, and the reverse order where no row then precedes a row it names for the door
        let mut orders: Vec<Vec<&CRow>> = vec![rows.iter().collect()];
        let rev: Vec<&CRow> = rows.iter().rev().collect();
        let ok = rev.iter().enumerate().all(|(i, r)| r.names.iter().all(|m| !rev[i + 1..].iter().any(|q| &q.id == m)));
        if ok {
            orders.push(rev);
        }
        for order in orders {
            n += 1;
            let mut held: Vec<&CRow> = heads.iter().collect();
            let mut kept: BTreeMap<String, Answer<String>> = BTreeMap::new();
            for r in order {
                held.push(r);
                let by: BTreeMap<&str, &CRow> = held.iter().map(|r| (r.id.as_str(), *r)).collect();
                kept.extend(changed_named(&held, &r.id, &seat, &nm, &|a: &String, b: &String| {
                    in_past(&by, None, a, b)
                }));
            }
            if kept != run(&held, None) {
                bad += 1;
            }
        }
    }
    report("room content, folded row by row with changed", n, bad);
    assert_eq!(bad, 0);
}

/// With no end among the rows, every content row of the member at a head where it sits is counted, and in
/// force unless the member's own retraction of it is held or a key removal cuts it: a caller need not call this
/// module before it holds an end of the member's seat (or a removal of one of its keys). Over every history of
/// the worlds fixture, with its ends taken out.
// the member's rows reachable from `from` along predecessors within each row's room (a key removal's kept rows)
fn walk(by: &BTreeMap<&str, &CRow>, from: &[String]) -> BTreeSet<String> {
    let mut out = BTreeSet::new();
    let mut todo: Vec<(String, Option<Option<String>>)> = from.iter().map(|t| (t.clone(), None)).collect();
    while let Some((t, room)) = todo.pop() {
        let Some(x) = by.get(t.as_str()) else { continue };
        if x.kind != Kind::Content || !(x.signer == "B" || x.signer == "B2") {
            continue;
        }
        if room.is_some_and(|r| r != x.room) || !out.insert(t.clone()) {
            continue;
        }
        todo.extend(x.prev.iter().map(|p| (p.clone(), Some(x.room.clone()))));
    }
    out
}

#[test]
fn no_end_among_the_rows() {
    let fx = fixture("conferral_content_worlds.json");
    let (mut n, mut bad) = (0, 0);
    for (heads, w) in worlds(&fx) {
        let rows: Vec<CRow> = w.at("rows").arr().iter().map(row).collect();
        let list: Vec<&CRow> = heads.iter().chain(rows.iter()).filter(|r| r.kind != Kind::End).collect();
        let by: BTreeMap<&str, &CRow> = list.iter().map(|r| (r.id.as_str(), *r)).collect();
        let member = |k: &str| k == "B" || k == "B2";
        // a row of the member a key removal that is read cuts (its own revocation, or a concluded eviction by
        // another key of the person): its key, not in its past, and not taken up by the reader before the removal
        let cut = |r: &CRow| {
            member(r.signer.as_str())
                && r.kind != Kind::KeyEnd
                && list.iter().any(|q| {
                    q.kind == Kind::KeyEnd
                        && member(q.signer.as_str())
                        && (q.removes.as_deref() == Some(q.signer.as_str()) || q.concludes)
                        && q.removes.as_deref() == Some(r.signer.as_str())
                        && !in_past(&by, None, &r.id, &q.id).expect("held")
                        && !walk(&by, &q.tips).contains(&r.id)
                        && !list.iter().any(|a| {
                            a.kind == Kind::Ack
                                && in_past(&by, None, &r.id, &a.id).expect("held")
                                && !in_past(&by, None, &q.id, &a.id).expect("held")
                        })
                })
        };
        for (x, a) in run(&list, None) {
            n += 1;
            let me = list.iter().find(|r| r.id == x).expect("row");
            let out = list.iter().any(|h| Some(&h.id) == me.head.as_ref() && h.seat == SeatAt::Out);
            let retracted =
                list.iter().any(|r| member(r.signer.as_str()) && !cut(r) && r.retracts.as_ref() == Some(&x));
            let want = match (out, cut(me), retracted) {
                (true, _, _) => (false, false, "no_seat"),
                (_, true, _) => (false, false, "K.key_removed"),
                (_, _, true) => (true, false, "W.retracted"),
                _ => (true, true, "no_end"),
            };
            let (counted, in_force, rule) = show(&a);
            if (counted, in_force, rule.as_str()) != want {
                bad += 1;
            }
        }
    }
    report("room content with no end held (counted where seated; in force unless retracted or cut)", n, bad);
    assert_eq!(bad, 0);
}

/// A past that cannot tell gives no bit: with one roster head or end not held, every content row is either
/// undecided, naming that row, or judged as it is over the rows that are held.
#[test]
fn a_past_that_cannot_tell() {
    let fx = fixture("conferral_content.json");
    let (mut n, mut bad, mut undecided) = (0, 0, 0);
    for c in cases(&fx) {
        let rows: Vec<CRow> = c.at("rows").arr().iter().map(row).collect();
        for h in rows.iter().filter(|r| r.kind != Kind::Content) {
            let held: Vec<&CRow> = rows.iter().filter(|r| r.id != h.id).collect();
            let (dark, plain) = (run(&held, Some(&h.id)), run(&held, None));
            for (x, a) in &dark {
                n += 1;
                match a {
                    Answer::Undecided(i) if *i == h.id => undecided += 1,
                    Answer::Judged(_) if plain.get(x) == Some(a) => {}
                    other => {
                        bad += 1;
                        eprintln!("{}: without {}, {x} is {other:?}; held: {:?}", c.at("name").s(), h.id, plain.get(x));
                    }
                }
            }
        }
    }
    assert!(undecided > 0, "no case left a row undecided");
    report("room content, one row not held (undecided, never a wrong bit)", n, bad);
    assert_eq!(bad, 0);
}

/// A retraction's answer names the rule that admitted it (CC 2.4.1.1: which rule, 0 to 4): the member's own is rule
/// 1, a party the row names is rule 2, and a row with no retraction records none.
#[test]
fn a_retraction_records_the_rule_that_admitted_it() {
    let mk = |id: &str, kind: Kind, signer: &str| CRow {
        id: id.into(),
        kind,
        signer: signer.into(),
        names: vec![],
        head: if kind == Kind::Head { None } else { Some("H".into()) },
        prev: vec![],
        tips: vec![],
        retracts: None,
        extends: None,
        seat: SeatAt::Admits,
        room: None,
        removes: None,
        concludes: false,
        subjects: vec![],
    };
    let mut m1 = mk("m1", Kind::Content, "B");
    m1.subjects = vec!["S".into()];
    let (m2, m3) = (mk("m2", Kind::Content, "B"), mk("m3", Kind::Content, "B"));
    let (mut w1, mut w2) = (mk("w1", Kind::Content, "B2"), mk("w2", Kind::Content, "S2"));
    w1.retracts = Some("m2".into());
    w2.retracts = Some("m1".into());
    let rows = [mk("H", Kind::Head, "B"), m1, m2, m3, w1, w2];
    let list: Vec<&CRow> = rows.iter().collect();
    let seat = Seat { member: &|k: &String| k == "B" || k == "B2", counted: &|k: &String| k == "count" };
    let (party, same) = (|k: &String| not_affiliation(k), |a: &String, b: &String| same_person(a, b));
    let nobody = |_: &String, _: &String| -> Result<bool, String> { Ok(false) };
    let got = answers_named(&list, &seat, &parties(&party, &same), &nobody);
    let admitted = |x: &str| match &got[x] {
        Answer::Judged(j) => j.admitted,
        Answer::Undecided(i) => panic!("{x} waits on {i}"),
    };
    assert_eq!((admitted("m1"), admitted("m2"), admitted("m3")), (Some(2), Some(1), None));
}
