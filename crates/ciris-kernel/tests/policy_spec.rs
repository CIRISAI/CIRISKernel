//! Differential: a window's table from its policy row (`window::spec_from_policy`), against `window.py`'s
//! `spec_from_policy` over every row of the governance policy table and every plant of `check_policy_spec.py`
//! (fixture `policy_spec.json`). The row is decoded here from the table's own JSON, unchanged, as a caller would.

use crate::common;
use ciris_kernel::window::{
    spec_from_policy, Active, Cell, Comparison, CountedCells, PolicyRefusal, PolicyRow, PolicyTable, RuleCell, Stated,
    Why, WindowSpec, Words,
};
use common::*;
use std::collections::BTreeMap;

fn opt_u(j: Option<&J>) -> Option<u64> {
    j.filter(|x| !x.is_null()).map(|x| x.i() as u64)
}

fn rule(j: &J) -> RuleCell {
    RuleCell {
        kind: j.at("kind").s().into(),
        num: opt_u(j.get("num")),
        den: opt_u(j.get("den")),
        count: opt_u(j.get("count")),
        roles: j.get("roles").map(|x| x.strs()).unwrap_or_default(),
        choices: opt_u(j.get("choices")),
    }
}

fn cell(j: &J) -> Cell {
    Cell { value: j.at("value").s().into(), cc_ref: j.get("cc_ref").and_then(|x| x.opt_s()) }
}

fn stated(j: &J) -> Stated {
    match j {
        J::Null => Stated::Null,
        J::Str(s) => Stated::Text(s.clone()),
        J::Obj(_) => Stated::Fraction(j.at("num").i() as u64, j.at("den").i() as u64),
        x => panic!("a prose cell {x:?}"),
    }
}

fn words(j: &J) -> Words {
    match j {
        J::Arr(_) => Words::Listed(j.strs()),
        J::Str(s) => Words::Word(s.clone()),
        x => panic!("a words cell {x:?}"),
    }
}

/// The row, every field of the table's JSON.
fn row_of(j: &J) -> PolicyRow {
    let c = j.at("counted");
    PolicyRow {
        family: j.at("family").s().into(),
        cc_ref: j.at("cc_ref").s().into(),
        kind: j.at("kind").s().into(),
        standing_set: j.at("standing_set").s().into(),
        base: j.at("base").s().into(),
        enact: stated(j.at("enact")),
        cancel: stated(j.at("cancel")),
        floor: stated(j.at("floor")),
        enact_rule: rule(j.at("enact_rule")),
        cancel_rule: rule(j.at("cancel_rule")),
        floor_rule: rule(j.at("floor_rule")),
        counted: CountedCells {
            count_set: cell(c.at("count_set")),
            voice: cell(c.at("voice")),
            counted_at: cell(c.at("counted_at")),
            voices: cell(c.at("voices")),
            target_silent: cell(c.at("target_silent")),
            changes_set: cell(c.at("changes_set")),
            target_voice: cell(c.at("target_voice")),
        },
        cancel_over: j.at("cancel_over").s().into(),
        at_window: j.at("at_window").s().into(),
        concluder: j.at("concluder").s().into(),
        opener: j.at("opener").s().into(),
        opener_says: j.at("opener_says").s().into(),
        outcome_words: words(j.at("outcome_words")),
        answer_words: words(j.at("answer_words")),
        default_at_close: j.at("default_at_close").s().into(),
        landed_means: j.at("landed_means").s().into(),
        refused_means: j.at("refused_means").s().into(),
        comparison: Comparison {
            enact: j.at("comparison").at("enact").s().into(),
            cancel: j.at("comparison").at("cancel").s().into(),
            floor: j.at("comparison").at("floor").s().into(),
        },
        stated_census: opt_u(j.get("stated_census")),
        window_secs: j.at("window_secs").i() as u64,
        window_class: j.at("window_class").s().into(),
        irreversible: j.at("irreversible").b(),
        reverse_path: j.at("reverse_path").b(),
        corridor: j.at("corridor").s().into(),
        model: j.at("model").strs(),
        status: j.at("status").s().into(),
        note: j.at("note").s().into(),
    }
}

fn table_of(j: &J) -> PolicyTable {
    let m = |k: &str| j.at(k).obj().iter().map(|(a, b)| (a.clone(), b.i() as u64)).collect::<BTreeMap<_, _>>();
    PolicyTable { min_count: m("min_count"), window_classes: m("window_classes") }
}

fn active_of(j: &J) -> Option<Active> {
    match j {
        J::Null => None,
        J::Str(s) if s == "within_k" => Some(Active::WithinK),
        J::Arr(a) if a[0].s() == "census" => Some(Active::Census(a[1].i() as u64)),
        x => panic!("active {x:?}"),
    }
}

/// A refusal as the model writes it: [cell, why, other].
fn refusal_word(r: &PolicyRefusal) -> (String, String, Option<String>) {
    let (w, o) = match r.why {
        Why::Unstated => ("unstated", None),
        Why::Unknown => ("unknown", None),
        Why::Disagrees(o) => ("disagrees", Some(o)),
        Why::NoWindow => ("no_window", None),
        Why::NotAWindow => ("not_a_window", None),
        Why::Local => ("local", None),
        Why::NoCell(o) => ("no_cell", Some(o)),
        Why::Caller(o) => ("caller", Some(o)),
    };
    (r.cell.into(), w.into(), o.map(String::from))
}

#[test]
fn policy_rows_give_the_models_tables() {
    let fx = fixture("policy_spec.json");
    let (mut cases, mut bad, mut specs) = (0usize, 0usize, 0usize);
    for c in fx.at("cases").arr() {
        let name = c.at("name").s();
        let got: Result<WindowSpec<i64>, Vec<PolicyRefusal>> = spec_from_policy(
            &row_of(c.at("row")),
            &table_of(c.at("table")),
            active_of(c.at("active")),
            c.at("seat").opt_s().as_deref(),
            1, // the model's instants are seconds
        );
        cases += 1;
        let ok = match (&got, c.at("spec")) {
            (Ok(s), J::Obj(_)) => {
                specs += 1;
                let mut m = BTreeMap::new();
                m.insert("w".to_string(), c.at("spec").clone());
                let want = windows_of(&J::Obj(m)).remove("w").unwrap();
                // a self roster's words: the model states its table as `approve` and `object`, the crate as the row's own
                // `assent` and `raised`; every reading takes them as one (window::canon)
                let own = |w: &str| match w {
                    "approve" if s.opener_says.as_deref() == Some("assent") => "assent".to_string(),
                    "object" if s.opener_says.as_deref() == Some("assent") => "raised".to_string(),
                    _ => w.to_string(),
                };
                let mut want = want;
                if name.contains("self_roster_") {
                    want.opener_says = want.opener_says.as_deref().map(own);
                    want.at_once.iter_mut().chain(want.at_close.iter_mut()).for_each(|c| c.value = own(&c.value));
                }
                *s == want
            }
            (Err(rs), J::Null) => {
                let want: Vec<(String, String, Option<String>)> = c
                    .at("refusals")
                    .arr()
                    .iter()
                    .map(|r| {
                        let r = r.arr();
                        (r[0].s().into(), r[1].s().into(), r[2].opt_s())
                    })
                    .collect();
                // the order as returned: both languages sort by (cell, why's word, the cell it names)
                rs.iter().map(refusal_word).collect::<Vec<_>>() == want
            }
            _ => false,
        };
        if !ok {
            bad += 1;
            eprintln!("{name}: crate {got:?}");
        }
    }
    report("policy_spec", cases, bad);
    assert!(cases > 90 && specs > 30, "{cases} cases, {specs} tables");
    assert_eq!(bad, 0, "{bad} of {cases} differ");
}

/// A secs the caller's instant type cannot hold is refused, never truncated.
#[test]
fn a_length_the_instant_cannot_hold_is_refused() {
    let fx = fixture("policy_spec.json");
    let c = fx.at("cases").arr().iter().find(|c| c.at("name").s() == "default_content, its opener as member").unwrap();
    let mut row = row_of(c.at("row"));
    let mut table = table_of(c.at("table"));
    row.window_secs = 1 << 40;
    table.window_classes.insert(row.window_class.clone(), 1 << 40);
    let got: Result<WindowSpec<u32>, _> = spec_from_policy(&row, &table, Some(Active::WithinK), None, 1);
    assert_eq!(got.unwrap_err(), vec![PolicyRefusal { cell: "window_secs", why: Why::Unknown }]);
    assert!(spec_from_policy::<u64>(&row, &table, Some(Active::WithinK), None, 1).is_ok());
}

// ---- the seat law's table cells (`tables::law_from_tables`, fixture `law_tables.json`) ------------------------------
use ciris_kernel::seat::{Act, ActRule, Choice, CommunityKind, Policy, ScopeClass};
use ciris_kernel::tables::{held_shut, law_from_tables, ActsRow, LawRefusal, LawWhy, ProtocolRow};

fn policy_word(name: &str, a: &[J]) -> Policy {
    let n = |i: usize| a[i].i() as u64;
    match a[0].s() {
        "atleast" => Policy::AtLeast(n(1), n(2)),
        "strict" => Policy::Strict(n(1), n(2)),
        "recall" => Policy::Recall(n(1), n(2), n(3)),
        "one" => Policy::One,
        "declared" => Policy::Declared,
        "protocol" => Policy::Protocol,
        "ranked" => Policy::Ranked,
        "duty" if name == "duty_confer" => Policy::DutyConfer,
        "duty" if name == "duty_withdraw" => Policy::DutyWithdraw,
        "lift" => Policy::Lift,
        "unanimous" => Policy::Unanimous,
        "weighted" => Policy::Weighted,
        "not_a_count" => Policy::NotACount,
        x => panic!("a policy {x}"),
    }
}

fn law_why(w: LawWhy) -> &'static str {
    match w {
        LawWhy::Unknown => "unknown",
        LawWhy::Duplicate => "duplicate",
        LawWhy::NoRow => "no_row",
        LawWhy::Disagrees => "disagrees",
        LawWhy::Unstated => "unstated",
    }
}

#[test]
fn the_tables_give_the_models_seat_law() {
    let fx = fixture("law_tables.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for c in fx.at("cases").arr() {
        let acts: Vec<ActsRow> = c
            .at("acts")
            .arr()
            .iter()
            .map(|a| ActsRow {
                act: a.at("act").s().into(),
                scope: a.at("scope").s().into(),
                community_kind: a.at("community_kind").s().into(),
                policy: a.at("policy").s().into(),
                choice: a.at("choice").s().into(),
                cc_ref: a.at("cc_ref").s().into(),
            })
            .collect();
        let fams: Vec<PolicyRow> = c.at("families").arr().iter().map(row_of).collect();
        let protos: Vec<ProtocolRow> = c
            .at("protocols")
            .arr()
            .iter()
            .map(|p| ProtocolRow { kind: p.at("kind").s().into(), rule: p.at("rule").s().into() })
            .collect();
        let got = law_from_tables(&acts, &fams, &protos);
        cases += 1;
        let ok = match (&got, c.at("law")) {
            (Ok(l), J::Obj(_)) => {
                let w = c.at("law");
                let pol: BTreeMap<String, Policy> =
                    w.at("policy").obj().iter().map(|(k, v)| (k.clone(), policy_word(k, v.arr()))).collect();
                let rules: Vec<ActRule> = w
                    .at("acts")
                    .arr()
                    .iter()
                    .map(|r| {
                        let r = r.arr();
                        ActRule {
                            act: Act::from_word(r[0].s()).unwrap(),
                            scope: ScopeClass::from_word(r[1].s()).unwrap(),
                            kind: CommunityKind::from_word(r[2].s()).unwrap(),
                            policies: r[3].strs(),
                            choice: Choice::from_word(r[4].s()).unwrap(),
                        }
                    })
                    .collect();
                l.policy == pol
                    && l.acts.as_ref() == Some(&rules)
                    && l.removal_floor == w.at("removal_floor").i() as usize
            }
            (Err(rs), J::Null) => {
                let want: Vec<(String, String, String, String)> = c
                    .at("refusals")
                    .arr()
                    .iter()
                    .map(|r| {
                        let r = r.arr();
                        (r[0].s().into(), r[1].s().into(), r[2].s().into(), r[3].s().into())
                    })
                    .collect();
                let mine: Vec<(String, String, String, String)> = rs
                    .iter()
                    .map(|r: &LawRefusal| (r.table.into(), r.row.clone(), r.cell.into(), law_why(r.why).into()))
                    .collect();
                mine == want
            }
            _ => false,
        };
        if !ok {
            bad += 1;
            eprintln!("{}: crate {:?}", c.at("name").s(), got.as_ref().map(|l| (&l.policy, l.removal_floor)));
        }
    }
    report("law_tables", cases, bad);
    assert!(cases > 20, "{cases} cases");
    assert_eq!(bad, 0, "{bad} of {cases} differ");
}

/// A row's table in the reference's words: answers assent and raised as approve and object; the overturn's leaves as
/// its reading words (check_policy_spec.py, WORDS and READING).
fn in_words(mut d: WindowSpec<i64>, fam: &str) -> WindowSpec<i64> {
    let v = |w: &str| -> String {
        match w {
            "assent" => "approve".into(),
            "raised" => "object".into(),
            w => w.into(),
        }
    };
    let o = |w: &str| -> String {
        match (fam, w) {
            ("moderation_overturn", "landed") => "lifted".into(),
            ("moderation_overturn", "refused") => "stands".into(),
            (_, w) => w.into(),
        }
    };
    for cl in d.at_once.iter_mut().chain(d.at_close.iter_mut()) {
        cl.value = v(&cl.value);
        cl.out = o(&cl.out);
        if let ciris_kernel::window::How::MoreOfVoted(_, _, _, against) = &mut cl.how {
            *against = v(against);
        }
    }
    d.opener_says = d.opener_says.map(|w| v(&w));
    d.silent = d.silent.map(|w| o(&w));
    d.default = o(&d.default);
    d
}

// ---- the act binding (`window::rule_bound`, `window::outcome_bound`, fixture `window_bound.json`) -------------------
#[test]
fn bound_openers_take_the_models_tables() {
    use ciris_kernel::layers::{conclude, kept};
    use ciris_kernel::seat::seat_rule;
    use ciris_kernel::window::{outcome_bound, rule_bound, rule_bound_why, Outcome, WindowRow};
    let fx = fixture("window_bound.json");
    let law = law_of(fx.at("law"));
    let table = table_of(fx.at("table"));
    let rows: BTreeMap<String, PolicyRow> =
        fx.at("families").arr().iter().map(|f| (f.at("family").s().to_string(), row_of(f))).collect();
    // the row's table in the reference's words, as check_policy_spec.families gives it (its WORDS and READING)
    let families = |fam: &str, _obj: &ciris_kernel::seat::Obj<String, String>, seat: Option<&str>| {
        let row = rows.get(fam)?;
        let active = (row.base == "active" && row.stated_census.is_none()).then_some(Active::WithinK);
        let several = row.counted.count_set.value.split('-').next().unwrap_or("").contains('+');
        let d: WindowSpec<i64> = spec_from_policy(row, &table, active, seat.filter(|_| several), 1).ok()?;
        Some(in_words(d, fam))
    };
    let none = |_: &String| -> Option<WindowSpec<i64>> { None };
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    let why_ok = std::cell::Cell::new(0usize);
    for c in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            c.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rs = rows_with_refs(c.at("rows").arr(), &refs);
        let got = conclude(
            kept(&rs, |_| true),
            |p| {
                // rule_bound_why tells a wait from concluding nothing; read as rule_bound, it is rule_bound
                let why = rule_bound_why(p, &families, &none, &law, &spec);
                let plain = rule_bound(p, &families, &none, &law, &spec);
                assert_eq!(why.is_some(), p.row().win_kind().is_some(), "rule_bound_why answers a window row only");
                why_ok.set(why_ok.get() + why.as_ref().is_some_and(|r| r.is_ok()) as usize);
                assert_eq!(why.map(|r| r.unwrap_or(false)), plain, "rule_bound_why and rule_bound differ");
                match plain {
                    Some(v) => v,
                    None => seat_rule(p, &law, &spec, &|_| true),
                }
            },
            None,
        );
        let ids: Vec<String> = got.g.rows().iter().map(|r| r.id.clone()).collect();
        let cs: Vec<bool> = (0..ids.len()).map(|i| got.concluded(i)).collect();
        let want_c: Vec<bool> = c.at("c").arr().iter().map(|x| x.b()).collect();
        let o = match got.g.idx(&"p".to_string()) {
            Some(pi) => match outcome_bound(&got, pi, &families, &none, &law, &spec, &|_| true) {
                Outcome::None => "none".to_string(),
                Outcome::Open => "open".into(),
                Outcome::Contested => "contested".into(),
                Outcome::Landed(s) => s,
            },
            None => "none".into(),
        };
        cases += 1;
        if ids != c.at("kept").strs() || cs != want_c || o != c.at("outcome").s() {
            bad += 1;
            eprintln!("{}: crate {o}, {cs:?}", c.at("name").s());
        }
    }
    report("window_bound", cases, bad);
    assert!(cases > 40, "{cases} cases");
    assert!(why_ok.get() > 40, "rule_bound_why answered {} window rows", why_ok.get());
    assert_eq!(bad, 0, "{bad} of {cases} differ");
}

/// A bound-path wait: a stalled infrastructure room's recovery widening (an offer) that opens a window, under a law
/// that binds no act (its table by name). The seat rule waits on the grant it names, with no trust root read, and
/// `rule_bound_why` passes the wait on as `Err(Wait(grant))`; `rule_bound` reads it as concluding nothing, as the
/// model does (`check_acts`: undecided).
#[test]
fn a_bound_opener_that_waits_says_on_what() {
    use ciris_kernel::layers::{conclude, kept};
    use ciris_kernel::seat::seat_rule;
    use ciris_kernel::window::{rule_bound, rule_bound_why};
    use ciris_kernel::Wait;
    let fx = fixture("window_bound.json");
    let w = fx.at("wait");
    let mut law = law_of(fx.at("law"));
    law.acts = None;
    let refs: BTreeMap<String, String> =
        w.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let rs = rows_with_refs(w.at("rows").arr(), &refs);
    let mut m = BTreeMap::new();
    m.insert(w.at("window").s().to_string(), w.at("spec").clone());
    let specs = windows_of(&J::Obj(m));
    let windows = |n: &String| specs.get(n).cloned();
    let families =
        |_: &str, _: &ciris_kernel::seat::Obj<String, String>, _: Option<&str>| -> Option<WindowSpec<i64>> { None };
    let spec = DictCut;
    let row = w.at("row").s().to_string();
    let seen = std::cell::RefCell::new(None);
    let c = conclude(
        kept(&rs, |_| true),
        |p| {
            let why = rule_bound_why(p, &families, &windows, &law, &spec);
            let plain = rule_bound(p, &families, &windows, &law, &spec);
            if p.row().id == row {
                *seen.borrow_mut() = Some((why.clone(), plain));
            }
            match plain {
                Some(v) => v,
                None => seat_rule(p, &law, &spec, &|_| true),
            }
        },
        None,
    );
    let (why, plain) = seen.into_inner().expect("the widening was read");
    assert_eq!(why, Some(Err(Wait(w.at("wait_on").s().to_string()))), "rule_bound_why names the grant it waits on");
    assert_eq!(plain, Some(false), "rule_bound reads a wait as concluding nothing");
    let i = c.g.idx(&row).unwrap();
    assert_eq!(c.concluded(i), w.at("concluded").b(), "the model's conclusion");
}

/// custodian_replace is held shut in 0.5.0 (the Constitution's ruling): its voice and counted_at are unstated, so its
/// count is no count; affiliation_member_action and cosigned_act, unstated too, are ruled and counted.
#[test]
fn custodian_replace_is_held_shut() {
    let fx = fixture("law_tables.json");
    let c = &fx.at("cases").arr()[0];
    let fams: Vec<PolicyRow> = c.at("families").arr().iter().map(row_of).collect();
    let shut: Vec<(String, &str)> = held_shut(&fams).into_iter().map(|r| (r.row, r.cell)).collect();
    assert_eq!(
        shut,
        vec![
            ("custodian_replace".to_string(), "counted.voice"),
            ("custodian_replace".to_string(), "counted.counted_at")
        ]
    );
    assert_eq!(c.at("law").at("policy").at("custodian_replace").arr()[0].s(), "not_a_count");
}

// ---- the window's length in the caller's instant units (0.5.1) ------------------------------------------------------

/// `window_secs` is seconds; `WindowSpec::secs` is in the caller's units: 86 400 s at 1 000 ticks a second is
/// 86 400 000 (milliseconds, the wire's `asserted_at`), and a product past `u64` is refused, never wrapped.
#[test]
fn a_window_length_is_stated_in_the_callers_units() {
    let fx = fixture("policy_spec.json");
    let c = fx.at("cases").arr().iter().find(|c| c.at("name").s() == "default_content").unwrap();
    let (row, table) = (row_of(c.at("row")), table_of(c.at("table")));
    assert_eq!(row.window_secs, 86_400);
    let ms: WindowSpec<i64> = spec_from_policy(&row, &table, Some(Active::WithinK), None, 1000).unwrap();
    assert_eq!(ms.secs, 86_400_000);
    let s: WindowSpec<i64> = spec_from_policy(&row, &table, Some(Active::WithinK), None, 1).unwrap();
    assert_eq!(s.secs, 86_400);
    let over: Result<WindowSpec<u64>, _> = spec_from_policy(&row, &table, Some(Active::WithinK), None, u64::MAX);
    assert_eq!(over.unwrap_err(), vec![PolicyRefusal { cell: "window_secs", why: Why::Unknown }]);
}

/// End to end, in milliseconds: a window built by `spec_from_policy` at 1 000 ticks a second, over rows whose
/// instants are milliseconds. A member's landing 86 400 ms (86.4 s) after its receipt is short of the 24-hour window
/// and concludes nothing; one 86 400 000 ms after it is elapsed and concludes (a room's content change, two of three
/// approving, landed at the close: the bound fixture's case).
#[test]
fn a_millisecond_window_closes_after_its_day_not_its_seconds() {
    use ciris_kernel::layers::{conclude, kept};
    use ciris_kernel::seat::seat_rule;
    use ciris_kernel::window::{outcome_bound, rule_bound, Outcome};
    let fx = fixture("window_bound.json");
    let law = law_of(fx.at("law"));
    let table = table_of(fx.at("table"));
    let rows: BTreeMap<String, PolicyRow> =
        fx.at("families").arr().iter().map(|f| (f.at("family").s().to_string(), row_of(f))).collect();
    let families = |fam: &str, _obj: &ciris_kernel::seat::Obj<String, String>, seat: Option<&str>| {
        let row = rows.get(fam)?;
        let active = (row.base == "active" && row.stated_census.is_none()).then_some(Active::WithinK);
        let several = row.counted.count_set.value.split('-').next().unwrap_or("").contains('+');
        let d: WindowSpec<i64> = spec_from_policy(row, &table, active, seat.filter(|_| several), 1000).ok()?;
        Some(in_words(d, fam))
    };
    let none = |_: &String| -> Option<WindowSpec<i64>> { None };
    let spec = DictCut;
    let case = fx
        .at("cases")
        .arr()
        .iter()
        .find(|c| c.at("name").s().starts_with("a room's content change, two of three approve and a member lands"))
        .expect("the bound fixture's floor case");
    let refs: BTreeMap<String, String> =
        case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let run = |landing_at: i64| -> (bool, String) {
        let js: Vec<J> = case
            .at("rows")
            .arr()
            .iter()
            .map(|r| match r {
                J::Obj(m) if m.get("kind").is_some_and(|k| k.s() == "landing") => {
                    let mut m = m.clone();
                    m.insert("at".into(), J::Int(landing_at));
                    J::Obj(m)
                }
                x => x.clone(),
            })
            .collect();
        let rs = rows_with_refs(&js, &refs);
        let c = conclude(
            kept(&rs, |_| true),
            |p| match rule_bound(p, &families, &none, &law, &spec) {
                Some(v) => v,
                None => seat_rule(p, &law, &spec, &|_| true),
            },
            None,
        );
        let li = c.g.rows().iter().position(|r| r.kind == "landing").unwrap();
        let pi = c.g.idx(&"p".to_string()).unwrap();
        let o = match outcome_bound(&c, pi, &families, &none, &law, &spec, &|_| true) {
            Outcome::Landed(s) => s,
            x => format!("{x:?}"),
        };
        (c.concluded(li), o)
    };
    let (early, _) = run(86_400);
    assert!(!early, "a landing 86.4 s after its receipt closes a 24-hour window");
    let (late, o) = run(86_400_000);
    assert!(late, "a landing 24 h after its receipt does not close the window");
    assert_eq!(o, "landed");
}

// ---- the whole seat law from the crate (0.5.1: persist authors no cell of it) ---------------------------------------

/// `tables::seat_law_text()` is the law every fixture is run under, cell for cell: depth, duties, holds, confers,
/// ends, final scopes, roster seats and kinds (tables.json's law carries no kinds); and `law_from_tables` builds the
/// whole law, those cells with the tables' own.
#[test]
fn the_crate_states_the_whole_seat_law() {
    use ciris_kernel::tables::seat_law_text;
    let text = seat_law_text();
    let mut n = 0;
    for name in ["seat.json", "window_bound.json", "key_person.json", "tables.json"] {
        let fx = fixture(name);
        let law = law_of(fx.at("law"));
        assert_eq!(text.depth, law.depth, "{name}: depth");
        assert_eq!(text.duties, law.duties, "{name}: duties");
        assert_eq!(text.holds, law.holds, "{name}: holds");
        assert_eq!(text.confers, law.confers, "{name}: confers");
        assert_eq!(text.ends, law.ends, "{name}: ends");
        assert_eq!(text.final_scopes, law.final_scopes, "{name}: final_scopes");
        assert_eq!(text.roster_seats, law.roster_seats, "{name}: roster_seats");
        if fx.at("law").get("kinds").is_some() {
            assert_eq!(text.kinds, law.kinds, "{name}: kinds");
        }
        n += 1;
    }
    assert_eq!(n, 4);
    // the whole law: law_from_tables over the vendored tables carries the text's cells too
    let fx = fixture("law_tables.json");
    let c = &fx.at("cases").arr()[0];
    let acts: Vec<ActsRow> = c
        .at("acts")
        .arr()
        .iter()
        .map(|a| ActsRow {
            act: a.at("act").s().into(),
            scope: a.at("scope").s().into(),
            community_kind: a.at("community_kind").s().into(),
            policy: a.at("policy").s().into(),
            choice: a.at("choice").s().into(),
            cc_ref: a.at("cc_ref").s().into(),
        })
        .collect();
    let fams: Vec<PolicyRow> = c.at("families").arr().iter().map(row_of).collect();
    let protos: Vec<ProtocolRow> = c
        .at("protocols")
        .arr()
        .iter()
        .map(|p| ProtocolRow { kind: p.at("kind").s().into(), rule: p.at("rule").s().into() })
        .collect();
    let law = law_from_tables(&acts, &fams, &protos).expect("the vendored tables give the law");
    assert_eq!((law.depth, &law.duties, &law.kinds), (text.depth, &text.duties, &text.kinds));
    assert_eq!((&law.holds, &law.confers, &law.ends), (&text.holds, &text.confers, &text.ends));
    assert_eq!((&law.final_scopes, &law.roster_seats), (&text.final_scopes, &text.roster_seats));
    assert!(law.acts.is_some() && !law.policy.is_empty() && law.removal_floor == 2);
}

// ---- the pinned tables, read from their own bytes (persist's G.2 #10) -----------------------------------------------

/// SHA-256 (FIPS 180-4), for checking the vendored bytes are the pinned ones; the crate itself hashes nothing.
fn sha256(data: &[u8]) -> String {
    const K: [u32; 64] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98,
        0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
        0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8,
        0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
        0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819,
        0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
        0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
        0xc67178f2,
    ];
    let mut h: [u32; 8] =
        [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
    let mut msg = data.to_vec();
    let bits = (data.len() as u64).wrapping_mul(8);
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bits.to_be_bytes());
    for chunk in msg.chunks(64) {
        let mut w = [0u32; 64];
        for (wi, b) in w.iter_mut().zip(chunk.chunks(4)) {
            *wi = u32::from_be_bytes([b[0], b[1], b[2], b[3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16].wrapping_add(s0).wrapping_add(w[i - 7]).wrapping_add(s1);
        }
        let mut v = h;
        for (k, wi) in K.iter().zip(w.iter()) {
            let s1 = v[4].rotate_right(6) ^ v[4].rotate_right(11) ^ v[4].rotate_right(25);
            let ch = (v[4] & v[5]) ^ (!v[4] & v[6]);
            let t1 = v[7].wrapping_add(s1).wrapping_add(ch).wrapping_add(*k).wrapping_add(*wi);
            let s0 = v[0].rotate_right(2) ^ v[0].rotate_right(13) ^ v[0].rotate_right(22);
            let maj = (v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]);
            let t2 = s0.wrapping_add(maj);
            v = [t1.wrapping_add(t2), v[0], v[1], v[2], v[3].wrapping_add(t1), v[4], v[5], v[6]];
        }
        for (hi, vi) in h.iter_mut().zip(v.iter()) {
            *hi = hi.wrapping_add(*vi);
        }
    }
    h.iter().map(|x| format!("{x:08x}")).collect()
}

/// Over the pinned bytes themselves (`data/governance_policy.json`, sha256 cc93d14b…, policy pin 48f8195b with the election opening gone (CC 4.5.13 at `53f85465`); and
/// `data/governance_policy_acts.tsv`, sha256 cb84fde2…, 57 acts rows): `law_from_tables` builds the law, and
/// `spec_from_policy` at 1 000 ticks a second gives a window table for exactly the eight rows that have one, each
/// as long as its row says in milliseconds, and refuses `accord_halt` on its `local` concluder alone.
#[test]
fn the_pinned_tables_give_the_eight_windows() {
    let root = format!("{}/../../data", env!("CARGO_MANIFEST_DIR"));
    let policy = std::fs::read(format!("{root}/governance_policy.json")).expect("the vendored policy table");
    let acts_bytes = std::fs::read(format!("{root}/governance_policy_acts.tsv")).expect("the vendored acts table");
    assert_eq!(sha256(b"abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    assert_eq!(sha256(&policy), "cc93d14b21f8139890f8b7f4479e446f72811bdb0023eb97bd32be53f73fc35c");
    assert_eq!(sha256(&acts_bytes), "cb84fde2fd831541f7cc2898afffbdc0467f6af7cdae97cb3d521f725e9a5342");
    let pol = parse(std::str::from_utf8(&policy).unwrap());
    assert_eq!(pol.at("_meta").at("policy_sha256").s()[..8], *"48f8195b");
    // the acts table's rows as the table writes them (its seven columns; `families` read by no law cell)
    let text = String::from_utf8(acts_bytes).unwrap();
    let mut lines = text.lines().filter(|l| !l.starts_with('#') && !l.trim().is_empty());
    let head: Vec<&str> = lines.next().unwrap().split('\t').collect();
    assert_eq!(head[..6], ["act", "scope", "community_kind", "policy", "choice", "cc_ref"]);
    let acts: Vec<ActsRow> = lines
        .map(|l| {
            let c: Vec<&str> = l.split('\t').collect();
            ActsRow {
                act: c[0].into(),
                scope: c[1].into(),
                community_kind: c[2].into(),
                policy: c[3].into(),
                choice: c[4].into(),
                cc_ref: c[5].into(),
            }
        })
        .collect();
    assert_eq!(acts.len(), 57, "the acts table's rows");
    let fams: Vec<PolicyRow> = pol.at("families").arr().iter().map(row_of).collect();
    assert_eq!(fams.len(), 21);
    let protos: Vec<ProtocolRow> = pol
        .at("protocols")
        .at("kinds")
        .arr()
        .iter()
        .map(|p| ProtocolRow { kind: p.at("kind").s().into(), rule: p.at("rule").s().into() })
        .collect();
    let law = law_from_tables(&acts, &fams, &protos).expect("the pinned tables give the law");
    assert_eq!(law.acts.as_ref().map(|a| a.len()), Some(57));
    let table = table_of(&pol);
    let mut gives: Vec<String> = Vec::new();
    for f in &fams {
        let active = (f.base == "active" && f.stated_census.is_none()).then_some(Active::WithinK);
        let seat = f.counted.count_set.value.split('-').next().unwrap_or("").contains('+').then_some("self");
        let got: Result<WindowSpec<i64>, _> = spec_from_policy(f, &table, active, seat, 1000);
        match got {
            Ok(w) => {
                assert_eq!(w.secs, f.window_secs as i64 * 1000, "{}: its length in milliseconds", f.family);
                gives.push(f.family.clone());
            }
            Err(why) if f.family == "accord_halt" => {
                assert_eq!(why, vec![PolicyRefusal { cell: "concluder", why: Why::Local }], "accord_halt");
            }
            Err(_) => {}
        }
    }
    gives.sort();
    assert_eq!(
        gives,
        [
            "community_invite",
            "default_content",
            "default_irreversible",
            "default_standing",
            "moderation_action",
            "moderation_overturn",
            "self_roster_add",
            "self_roster_evict"
        ]
    );
}
