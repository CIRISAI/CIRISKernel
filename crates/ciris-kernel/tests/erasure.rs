//! May a row be erased (`erasure::may_erase`, `erasure::ERASURE_ROUTE`) against `models/causal_kernel/check_erasure.py`
//! (fixture `erasure.json`). A steward purge's count (`erasure::purge_counted`) is checked in `root.rs`. A dropped row
//! offered again (`erasure::offered_again`) against `models/causal_kernel/check_offered_again.py` (fixture `offered_again.json`).

use crate::common;
use ciris_kernel::erasure::{
    may_erase, offered_again, reach, Act, Descent, Erase, Hold, Plane, Reason, Record, Route, DESCENDS_ON_WITHDRAWAL,
    ERASURE_ROUTE, LEGAL_HOLD_VIOLATION_ATTEMPT,
};
use ciris_kernel::withdraws::{Parties, WithdrawRow};
use common::{fixture, report, J};
use std::collections::{BTreeMap, BTreeSet};

struct ERow {
    id: String,
    signer: String,
    subjects: Vec<String>,
    family: Option<String>,
}
impl WithdrawRow for ERow {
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
    fn family(&self) -> Option<&str> {
        self.family.as_deref()
    }
}

fn erow(j: &J) -> ERow {
    ERow {
        id: j.at("id").s().to_string(),
        signer: j.at("signer").s().to_string(),
        subjects: j.at("subjects").strs(),
        family: j.get("family").and_then(|v| v.opt_s()),
    }
}

fn plane(s: &str) -> Plane {
    if s == "bytes" {
        Plane::Bytes
    } else {
        Plane::Statement
    }
}

fn word(p: Plane) -> &'static str {
    match p {
        Plane::Bytes => "bytes",
        Plane::Row => "row",
        Plane::Statement => "statement",
    }
}

fn render(e: Erase<String>) -> Vec<String> {
    match e {
        Erase::Erase(p) => vec!["erase".to_string(), word(p).to_string()],
        Erase::Keeps => vec!["keeps".to_string()],
        Erase::Wait(Hold::LegalHold) => vec!["wait".to_string(), "legal_hold".to_string()],
        Erase::Wait(Hold::Row(i)) => vec!["wait".to_string(), i],
        Erase::Refuse(Reason::PurgeNotCounted(why)) => vec!["refuse".to_string(), format!("purge_not_counted:{why}")],
        Erase::Refuse(r) => vec!["refuse".to_string(), r.as_str().to_string()],
    }
}

// the fact as a store gives it: a bool, or the answer of `blob::kept_by_other_row` with its reason
fn kept(j: &J) -> bool {
    match j {
        J::Bool(b) => *b,
        x => x.arr()[0].s() != "goes",
    }
}

#[test]
fn may_erase_replay() {
    let fx = fixture("erasure.json");
    assert_eq!(fx.at("token").s(), LEGAL_HOLD_VIOLATION_ATTEMPT);
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let t = erow(c.at("t"));
        let act = c.at("act");
        let w = act.get("w").map(erow);
        let persons: BTreeMap<String, String> = act
            .get("persons")
            .map(|p| p.obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect())
            .unwrap_or_default();
        let affiliations: BTreeSet<String> = act.get("affiliations").map(|a| a.str_set()).unwrap_or_default();
        let triples = |k: &str| -> BTreeMap<(String, String), String> {
            act.get(k)
                .map(|a| {
                    a.arr()
                        .iter()
                        .map(|r| ((r.arr()[0].s().to_string(), r.arr()[1].s().to_string()), r.arr()[2].s().to_string()))
                        .collect()
                })
                .unwrap_or_default()
        };
        let delegates = triples("delegates");
        let past: BTreeMap<(String, String), bool> = act
            .get("past")
            .map(|a| {
                a.arr()
                    .iter()
                    .map(|r| ((r.arr()[0].s().to_string(), r.arr()[1].s().to_string()), r.arr()[2].b()))
                    .collect()
            })
            .unwrap_or_default();
        let same_person = |a: &String, b: &String| persons.contains_key(a) && persons.get(a) == persons.get(b);
        let same_author = |a: &String, b: &String| a == b || same_person(a, b);
        let not_affiliation = |k: &String| !affiliations.contains(k);
        let no_row = |_: &String, _: &String| -> Option<String> { None };
        let delegate_live = |f: &String, s: &String| delegates.get(&(f.clone(), s.clone())).cloned();
        let no_owner = |_: &String, _: &String| -> Option<(String, BTreeSet<String>)> { None };
        let no = |_: &String| false;
        // the model's kept readings: the family model's table (the target's family), no caller list
        let who = Parties {
            not_affiliation: &not_affiliation,
            same_person: &same_person,
            same_author: &same_author,
            proxy_live: &no_row,
            delegate_live: &delegate_live,
            owner_recovery: &no_row,
            owner_at_head: &no_owner,
            competing: &no,
            kept: &no,
        };
        let in_past = |d: &String, w: &String| -> Result<bool, String> {
            past.get(&(d.clone(), w.clone())).copied().ok_or_else(|| d.clone())
        };
        let notices = act.get("notices").map(|a| a.strs()).unwrap_or_default();
        let counted: Result<(), &'static str> = match act.get("counted") {
            Some(v) if !v.is_null() => Err(Box::leak(v.s().to_string().into_boxed_str())),
            _ => Ok(()),
        };
        let a: Act<'_, ERow> = match act.at("kind").s() {
            "withdraws" => Act::Withdraws(w.as_ref().unwrap()),
            "takedown" => Act::Takedown(&notices),
            _ => Act::StewardPurge(counted),
        };
        let node = c.at("node").opt_s().unwrap_or_else(|| "nobody".to_string());
        let got = render(may_erase(
            &t,
            &a,
            plane(c.at("plane").s()),
            &in_past,
            &who,
            &node,
            c.at("held").b(),
            kept(c.at("kept_elsewhere")),
        ));
        n += 1;
        let want = c.at("want").strs();
        if got != want {
            bad += 1;
            eprintln!("{}: crate {got:?}, fixture {want:?}", c.at("name").s());
        }
    }
    report("may a row be erased (check_erasure.py case table)", n, bad);
    assert_eq!(bad, 0);
}

/// The pinned route column is the fixture's (the model's), family by family, and every family once.
#[test]
fn erasure_route_table() {
    let fx = fixture("erasure.json");
    let mut seen = BTreeSet::new();
    let (mut n, mut bad) = (0, 0);
    for t in fx.at("table").arr() {
        let fam = t.at("family").s();
        let routes = if t.at("routes").is_null() { Vec::new() } else { t.at("routes").strs() };
        let want = match routes.iter().map(|s| s.as_str()).collect::<Vec<_>>().as_slice() {
            [] => Route::Undecided,
            ["purge"] => Route::Purge,
            ["dsar"] => Route::Dsar,
            ["dsar", "purge"] => Route::Both,
            ["none"] => Route::Nothing,
            other => panic!("{fam}: {other:?}"),
        };
        let descent = match t.at("descends").opt_s().as_deref() {
            Some("bytes_and_words") => Descent::BytesAndWords,
            Some("row") => Descent::Row,
            Some("nothing") => Descent::Nothing,
            _ => Descent::Undecided,
        };
        if DESCENDS_ON_WITHDRAWAL.iter().find(|(p, _)| *p == fam).map(|(_, d)| *d) != Some(descent) {
            bad += 1;
            eprintln!("{fam}: descent differs from the fixture's {descent:?}");
        }
        n += 1;
        match ERASURE_ROUTE.iter().find(|(p, _)| *p == fam) {
            Some((p, r)) if *r == want => {
                seen.insert(*p);
            }
            got => {
                bad += 1;
                eprintln!("{fam}: crate {got:?}, fixture {want:?}");
            }
        }
    }
    assert_eq!(seen.len(), ERASURE_ROUTE.len());
    assert_eq!(ERASURE_ROUTE.len(), DESCENDS_ON_WITHDRAWAL.len());
    for r in fx.at("reach").arr() {
        let d = match r.at("descent").s() {
            "bytes_and_words" => Descent::BytesAndWords,
            "row" => Descent::Row,
            "nothing" => Descent::Nothing,
            _ => Descent::Undecided,
        };
        n += 1;
        if render(reach::<String>(d)) != r.at("want").strs() {
            bad += 1;
            eprintln!("reach {d:?}");
        }
    }
    report("the erasure route column (check_erasure.py table)", n, bad);
    assert_eq!(bad, 0);
}

fn record(j: &J) -> Record<String> {
    let a = j.arr();
    match a[0].s() {
        "withdrawn" => Record::Withdrawn(match a[1].s() {
            "row" => Descent::Row,
            "bytes_and_words" => Descent::BytesAndWords,
            "nothing" => Descent::Nothing,
            other => panic!("descent {other}"),
        }),
        "tomb" => Record::Tombstone(plane(a[1].s()), a[2].s().to_string()),
        "lift" => Record::Lift(a[1].s().to_string()),
        other => panic!("record {other}"),
    }
}

/// A dropped row offered again: the case table, and every order of every set of records (the answer is the same in each).
#[test]
fn offered_again_replay() {
    let fx = fixture("offered_again.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let recs: Vec<Record<String>> = c.at("records").arr().iter().map(record).collect();
        let got = offered_again(c.at("file_with_bytes").b(), c.at("has_bytes").b(), &recs, c.at("own").b());
        n += 1;
        if vec![got.as_str().to_string()] != c.at("want").strs() {
            bad += 1;
            eprintln!("{}: crate {got:?}, fixture {:?}", c.at("name").s(), c.at("want").strs());
        }
    }
    for h in fx.at("histories").arr() {
        let recs: Vec<Record<String>> = h.at("records").arr().iter().map(record).collect();
        let want = h.at("want");
        for (file, has, own, key) in
            [(true, true, false, "file"), (true, true, true, "own_file"), (false, true, false, "other")]
        {
            n += 1;
            let got = offered_again(file, has, &recs, own);
            if vec![got.as_str().to_string()] != want.at(key).strs() {
                bad += 1;
                eprintln!("history {recs:?} ({key}): crate {got:?}, fixture {:?}", want.at(key).strs());
            }
        }
        // the same records in the reverse order give the same answer
        let mut rev = recs.clone();
        rev.reverse();
        n += 1;
        if offered_again(true, true, &rev, false) != offered_again(true, true, &recs, false) {
            bad += 1;
            eprintln!("history {recs:?}: the reverse order differs");
        }
    }
    report("a dropped row offered again (check_offered_again.py)", n, bad);
    assert_eq!(bad, 0);
}
