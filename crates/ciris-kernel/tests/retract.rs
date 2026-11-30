//! Differential: the serving cut (CC 2.4.1.1), against `models/causal_kernel/retract.py` (fixture `retract.json`,
//! written by `check_retract.py`): the family cells the crate carries are the pinned table's, every case of the
//! model's table gives the model's answer, and every content row of `conferral_content.py`'s case table, with that
//! lane's own cut as each retraction's `stands`, gives the model's answer and agrees with the content lane's rule.

mod common;
use ciris_kernel::audience;
use ciris_kernel::content::Named;
use ciris_kernel::retract::{
    family_of, retracted, Acting, Count, Descends, FamilyStanding, Reason, Retracted, Target, Withdrawal, FAMILIES,
    FAMILY_MODEL_SHA256,
};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

fn descends(s: &str) -> Descends {
    match s {
        "bytes_and_words" => Descends::BytesAndWords,
        "row" => Descends::Row,
        "nothing" => Descends::Nothing,
        _ => panic!("descends {s}"),
    }
}

fn cells(j: &J) -> FamilyStanding {
    FamilyStanding {
        withdrawn: j.at("withdrawn").b(),
        subject_may_withdraw: j.at("subject_may").b(),
        accountability_record: j.at("signer_only").b(),
        adjudicated: j.at("adjudicated").b(),
        descends: descends(j.at("descends").s()),
    }
}

// a bool, or "?<id>": the row to fetch
fn fact(j: &J) -> Result<bool, String> {
    match j {
        J::Bool(b) => Ok(*b),
        J::Str(s) => Err(s.strip_prefix('?').unwrap_or_else(|| panic!("fact {s}")).to_string()),
        _ => panic!("fact {j:?}"),
    }
}

enum C {
    Lone,
    Met,
    Short,
    Wait(String),
}

// a withdrawal as the fixture states it, owned
struct OW {
    id: String,
    signer: String,
    recants: bool,
    count: C,
    acting: (String, Option<String>),
    stands: Result<bool, String>,
    adjudicated: bool,
    with_target: bool,
}

fn ow(j: &J) -> OW {
    let a = j.at("acting").strs();
    OW {
        id: j.at("id").s().to_string(),
        signer: j.at("signer").s().to_string(),
        recants: j.at("recants").b(),
        count: match j.at("count").s() {
            "lone" => C::Lone,
            "met" => C::Met,
            "short" => C::Short,
            s => C::Wait(s.strip_prefix('?').unwrap_or_else(|| panic!("count {s}")).to_string()),
        },
        acting: (a[0].clone(), a.get(1).cloned()),
        stands: fact(j.at("stands")),
        adjudicated: j.at("adjudicated").b(),
        with_target: j.at("with_target").b(),
    }
}

fn view(w: &OW) -> Withdrawal<'_, String, String> {
    Withdrawal {
        id: &w.id,
        signer: &w.signer,
        recants: w.recants,
        count: match &w.count {
            C::Lone => Count::Lone,
            C::Met => Count::Met,
            C::Short => Count::Short,
            C::Wait(i) => Count::Undecided(i),
        },
        acting: match (w.acting.0.as_str(), &w.acting.1) {
            ("own", None) => Acting::Own,
            ("proxy", Some(k)) => Acting::Proxy(k),
            ("delegate", Some(k)) => Acting::Delegate(k),
            x => panic!("acting {x:?}"),
        },
        stands: w.stands.as_ref().copied(),
        adjudicated: w.adjudicated,
        with_target: w.with_target,
    }
}

// the answer as one line, from the crate and from the fixture
fn show(a: &Retracted<String>) -> String {
    match a {
        Retracted::Yes { by, descends } => format!("yes {by} {}", descends.as_str()),
        Retracted::No(r) => format!("no {}", r.as_str()),
        Retracted::Undecided(i) => format!("undecided {i}"),
    }
}

fn show_fx(j: &J) -> String {
    if let Some(y) = j.get("yes") {
        format!("yes {} {}", y.at("by").s(), y.at("descends").s())
    } else if let Some(r) = j.get("no") {
        format!("no {}", r.s())
    } else {
        format!("undecided {}", j.at("undecided").s())
    }
}

// the answer the crate gives for one fixture entry (`target`, `withdrawals`) under the parties `party` (key ->
// party) and the keys that are no party's (`none`)
fn answer(e: &J, party: &BTreeMap<String, String>, none: &BTreeSet<String>) -> Retracted<String> {
    let t = e.at("target");
    let fam = cells(t.at("family"));
    let signer = t.at("signer").s().to_string();
    let subjects = t.at("subjects").strs();
    let authority = fact(t.at("authority"));
    let target = Target {
        family: &fam,
        signer: &signer,
        subjects: &subjects,
        counted: t.at("counted").b(),
        authority: authority.as_ref().copied(),
    };
    let owned: Vec<OW> = e.at("withdrawals").arr().iter().map(ow).collect();
    let ws: Vec<Withdrawal<'_, String, String>> = owned.iter().map(view).collect();
    let same = |a: &String, b: &String| party.get(a).is_some() && party.get(a) == party.get(b);
    let not_affiliation = |k: &String| !none.contains(k);
    retracted(&target, &ws, &Named { not_affiliation: &not_affiliation, same_person: &same })
}

fn parties(fx: &J) -> (BTreeMap<String, String>, BTreeSet<String>) {
    let party = fx.at("party").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    (party, fx.at("affiliations").str_set())
}

/// The cells the crate carries are the pinned table's, as the model reads it, pattern by pattern; the patterns are
/// the audience table's, so one matcher decides a family name for both.
#[test]
fn the_pinned_table() {
    let fx = fixture("retract.json");
    assert_eq!(FAMILY_MODEL_SHA256, fx.at("source").at("sha256").s(), "re-run tools/family_standing.py");
    assert_eq!(FAMILY_MODEL_SHA256, audience::FAMILY_MODEL_SHA256, "the two tables are pinned to one file");
    let want = fx.at("families").obj();
    assert_eq!(FAMILIES.len(), want.len());
    let pats: Vec<&str> = FAMILIES.iter().map(|(p, _)| *p).collect();
    let apats: Vec<&str> = audience::FAMILIES.iter().map(|(p, _)| *p).collect();
    assert_eq!(pats, apats, "the patterns are the audience table's");
    assert!(pats.windows(2).all(|w| w[0] < w[1]), "sorted, for family_of's search");
    for (p, c) in FAMILIES {
        assert_eq!(*c, cells(want.get(*p).unwrap_or_else(|| panic!("{p}"))), "{p}");
        // a name built from each pattern resolves to its cells
        let name: Vec<&str> =
            p.split(':').map(|s| if s == "*" || (s.starts_with('{') && s.ends_with('}')) { "x" } else { s }).collect();
        assert_eq!(family_of(&name.join(":")), Some(c), "{p}");
    }
    for p in fx.at("never").obj().keys() {
        assert!(!family_of_pattern(p).withdrawn, "{p} is never withdrawn");
    }
    for p in fx.at("adjudicated").obj().keys() {
        assert!(family_of_pattern(p).adjudicated, "{p} needs a finding");
    }
    // every reason has its name, and the fixture names every reason
    let names: Vec<String> = fx.at("reasons").strs();
    let all = [
        Reason::Unwithdrawn,
        Reason::NeverWithdrawn,
        Reason::OtherRoom,
        Reason::CountedNeedsCount,
        Reason::RecantsCounted,
        Reason::CountOnAuthored,
        Reason::RecantsNotSigner,
        Reason::SignerOnly,
        Reason::NotNamed,
        Reason::Affiliation,
        Reason::KeptList,
        Reason::AuthorityAct,
        Reason::NeedsAdjudication,
        Reason::KeyCut,
    ];
    assert_eq!(all.iter().map(|r| r.as_str().to_string()).collect::<Vec<_>>(), names);
}

fn family_of_pattern(p: &str) -> &'static FamilyStanding {
    &FAMILIES.iter().find(|(q, _)| *q == p).unwrap_or_else(|| panic!("{p}")).1
}

/// Every case of the model's table, with the cells the case states and with the crate's own cells for its family.
#[test]
fn the_case_table() {
    let fx = fixture("retract.json");
    let (party, none) = parties(&fx);
    let cases = fx.at("cases").arr();
    let mut bad = 0;
    for c in cases {
        let (got, want) = (show(&answer(c, &party, &none)), show_fx(c.at("answer")));
        if got != want {
            bad += 1;
            eprintln!("{}: crate {got}, model {want}", c.at("name").s());
        }
        let fam = c.at("target").at("family_name").s();
        assert_eq!(family_of_pattern(fam), &cells(c.at("target").at("family")), "{fam}");
    }
    report("the serving cut, every family (retract.py case table)", cases.len(), bad);
    assert_eq!(bad, 0);
}

/// Every content row of the content lane's case table: the crate gives the model's answer, the lane's rule is the
/// one `conferral_content.json` states, and the two agree: retracted wherever the lane's rule is `W.retracted`,
/// and never where the lane holds the row in force or forward. Rows a rule before any retraction decides are not
/// compared (the serving answer may still be yes).
#[test]
fn agrees_with_the_content_lane() {
    let fx = fixture("retract.json");
    let ag = fx.at("content_agreement");
    let (party, none) = parties(ag);
    let lane = fixture("conferral_content.json");
    let mut rules: BTreeMap<(String, String), String> = BTreeMap::new();
    for c in lane.at("cases").arr() {
        for (x, a) in c.at("answers").obj() {
            rules.insert((c.at("name").s().to_string(), x.clone()), a.at("rule").s().to_string());
        }
    }
    let rows = ag.at("rows").arr();
    let mut bad = 0;
    for e in rows {
        let (case, x, rule) = (e.at("case").s(), e.at("row").s(), e.at("rule").s());
        assert_eq!(rules.get(&(case.to_string(), x.to_string())).map(String::as_str), Some(rule), "{case} {x}");
        let got = answer(e, &party, &none);
        let want = show_fx(e.at("answer"));
        let yes = matches!(got, Retracted::Yes { .. });
        let agrees = match rule {
            "W.retracted" => yes,
            "no_end" | "T.held_good" | "E2.forward" => !yes,
            _ => true,
        };
        if show(&got) != want || !agrees {
            bad += 1;
            eprintln!("{case} {x}: crate {}, model {want}, lane {rule}", show(&got));
        }
    }
    report("the serving cut agrees with room content (conferral_content.py case table)", rows.len(), bad);
    assert_eq!(bad, 0);
}
