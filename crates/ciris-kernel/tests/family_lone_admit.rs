//! Differential: a family's lone admission of a member whose keys are lost (CC 3.3.4, CC 3.3.6.4, CC 4.5.13; the
//! Constitution's rulings of 2026-12-25), against `models/causal_kernel/check_family_lone_admit.py` (fixture
//! `family_lone_admit.json`, the cases of `FAMILY_LONE_ADMIT.md`). Each case's rows are read in several arrival orders; the
//! answer for each proposal (`window::lone_admission`) and the members afterwards (`Seats`) must be the page's.
//!
//! The fixture is read strictly: a field of a case or a row that this test does not know, or an answer word it does not
//! know, fails the test. Beside the cases are hand tests of what the fixture cannot say: an adapter that does not read the
//! window's length lands nothing, a spec that does not answer the standing seats nobody, an acts table without the
//! word has no such window, a missing or extreme instant never lands, and a community's proposal is as it was.

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{seat_rule, Choice, Obj, SeatLaw, Seats};
use ciris_kernel::window::{self, LoneAdmission, WindowSpec};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// The fields of a fixture case and of a row it carries that this test and the adapter read. Any other fails.
const CASE_FIELDS: &[&str] = &["member", "name", "number", "refs", "rows", "state"];
const ROW_FIELDS: &[&str] = &[
    "answers",
    "asserted_at",
    "at",
    "conf",
    "consensus_protocol",
    "cosigners",
    "counted",
    "cuts",
    "duty_holders",
    "expires_at",
    "family",
    "family_key_id",
    "group_kind",
    "head",
    "id",
    "identity",
    "key",
    "kind",
    "lone_admit_window_secs",
    "names",
    "obj",
    "of",
    "on",
    "policy",
    "ra",
    "receipt",
    "resigns",
    "role",
    "says",
    "scope",
    "signer",
    "target",
    "to",
];
const TOP_FIELDS: &[&str] = &["cases", "early_close", "floor_secs", "law", "lock"];
const WORDS: &[&str] = &["Seats", "Refused", "Contested", "Pending", "Nothing", "Waits"];
const DAY: i64 = 86_400;

/// [`DictCut`] with nothing more: it does not answer [`CutSpec::family_lone_stands`], so the default (`false`) is read.
struct Plain;

impl CutSpec<TRow> for Plain {
    type Slot = J;
    type Say = J;
    common::elect_hooks!();
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn landing_stands(&self, c: &Concluded<'_, TRow>, law: &SeatLaw, l: usize, counts: &dyn Fn(usize) -> bool) -> bool {
        DictCut.landing_stands(c, law, l, counts)
    }
}

/// The page's answer in the fixture's words: `["Seats"]`, `["Nothing", reason]`, `["Waits", row]` and so on.
fn words(a: &LoneAdmission<String>) -> Vec<String> {
    let w = |s: &str| vec![s.to_string()];
    match a {
        LoneAdmission::Seats(_) => w("Seats"),
        LoneAdmission::Refused => w("Refused"),
        LoneAdmission::Contested => w("Contested"),
        LoneAdmission::Pending => w("Pending"),
        LoneAdmission::Nothing(r) => vec!["Nothing".to_string(), r.as_str().to_string()],
        LoneAdmission::Waits(x) => vec!["Waits".to_string(), x.clone()],
        other => panic!("an answer this test does not know: {other:?}"),
    }
}

/// What a reader gets from `rs` (offered in this order): the answer for each of `pids` and the members of the family `g`.
fn read<S: CutSpec<TRow>>(
    rs: &[TRow],
    law: &SeatLaw,
    spec: &S,
    pids: &[String],
) -> (BTreeMap<String, Vec<String>>, BTreeSet<String>) {
    let held = kept(rs, |_| true);
    let ids: BTreeSet<&String> = held.iter().map(|r| &r.id).collect();
    // the rows offered and not held, each with the ids it lacks (what `Held::lacks` says)
    let waiting: Vec<(&TRow, Vec<String>)> = rs
        .iter()
        .filter(|r| !ids.contains(&r.id))
        .map(|r| {
            let mut lacks: Vec<String> = ciris_kernel::parents(r).filter(|n| !ids.contains(n)).cloned().collect();
            lacks.sort();
            lacks.dedup();
            (r, lacks)
        })
        .collect();
    let tables = |_w: &String| -> Option<WindowSpec<i64>> { None };
    let c = conclude(
        held.clone(),
        |p| window::rule(p, &tables, law, spec).unwrap_or_else(|| seat_rule(p, law, spec, &|_| true)),
        None,
    );
    let got = pids.iter().map(|p| (p.clone(), words(&window::lone_admission(&c, law, spec, p, &waiting)))).collect();
    let mem = Seats::new(&c, law, spec, None).holders("member", &Obj::Row("g".to_string()), None);
    (got, mem)
}

/// Arrival orders of a case: as written, reversed, rotated, and some shuffles (a fixed generator, no dependency).
fn orders(rows: &[TRow], salt: u64) -> Vec<Vec<TRow>> {
    let mut out = vec![rows.to_vec(), rows.iter().rev().cloned().collect()];
    let n = rows.len().max(1);
    for k in [n / 3, 2 * n / 3] {
        let mut r = rows.to_vec();
        r.rotate_left(k);
        out.push(r);
    }
    let mut s = salt.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    for _ in 0..3 {
        let mut r = rows.to_vec();
        for i in (1..r.len()).rev() {
            s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            r.swap(i, (s >> 33) as usize % (i + 1));
        }
        out.push(r);
    }
    out
}

fn strict(fx: &J) {
    for k in fx.obj().keys() {
        assert!(TOP_FIELDS.contains(&k.as_str()), "the fixture has a field this test does not read: {k}");
    }
    for case in fx.at("cases").arr() {
        for k in case.obj().keys() {
            assert!(CASE_FIELDS.contains(&k.as_str()), "a case has a field this test does not read: {k}");
        }
        for r in case.at("rows").arr() {
            for k in r.obj().keys() {
                assert!(ROW_FIELDS.contains(&k.as_str()), "a row has a field this test does not read: {k}");
            }
        }
        for v in case.at("state").obj().values() {
            assert!(WORDS.contains(&v.arr()[0].s()), "an answer word this test does not know: {v:?}");
        }
    }
}

/// The rows of fixture case `num`.
fn case_rows(fx: &J, num: &str) -> Vec<TRow> {
    let case = fx.at("cases").arr().iter().find(|c| c.at("number").s() == num).expect("a case of the fixture");
    let refs: BTreeMap<String, String> =
        case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    rows_with_refs(case.at("rows").arr(), &refs)
}

fn set(rs: &mut [TRow], id: &str, field: &str, v: J) {
    for r in rs.iter_mut().filter(|r| r.id == id) {
        r.m.insert(field.to_string(), v.clone());
    }
}

fn pid(s: &str) -> Vec<String> {
    vec![s.to_string()]
}

#[test]
fn a_lone_admission_is_the_pages() {
    let fx = fixture("family_lone_admit.json");
    strict(&fx);
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let pids: Vec<String> = case.at("state").obj().keys().cloned().collect();
        let salt: u64 = case.at("number").s().bytes().fold(7, |a, b| a * 31 + b as u64);
        for (o, rs) in orders(&rows, salt).iter().enumerate() {
            let (got, mem) = read(rs, &law, &DictCut, &pids);
            cases += 1;
            let mut why = Vec::new();
            for (p, want) in case.at("state").obj() {
                let want = want.strs();
                if got[p] != want {
                    why.push(format!("{p}: {:?}, not {want:?}", got[p]));
                }
            }
            for (k, want) in case.at("member").obj() {
                if mem.contains(k) != want.b() {
                    why.push(format!("member {k}: {}, not {}", mem.contains(k), want.b()));
                }
            }
            if !why.is_empty() {
                bad += 1;
                eprintln!("  {} (order {o}): {}", case.at("name").s(), why.join("; "));
            }
        }
    }
    report("a family's lone admission of a member whose keys are lost (check_family_lone_admit.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn an_adapter_that_does_not_read_the_length_lands_nothing() {
    let fx = fixture("family_lone_admit.json");
    let law = law_of(fx.at("law"));
    // case 1: landing at 4 days, which lands where the length is read (the fixture says it seats)
    for at in [4 * DAY, 365 * DAY] {
        let mut rs = case_rows(&fx, "1");
        set(&mut rs, "g", "lone_unread", J::Bool(true));
        set(&mut rs, "l", "asserted_at", J::Int(at));
        let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
        // the proposal ends at 20 days: at a year the landing is also past its end, which is the first line
        let want = if at > 20 * DAY {
            vec!["Nothing".to_string(), "membership_proposal_expired".to_string()]
        } else {
            vec!["Pending".to_string()]
        };
        assert_eq!(got["p"], want, "unread length, landing at {at}");
        assert!(!mem.contains("K"), "unread length, landing at {at}: seated");
    }
    // the proposal lasting its 30 days at most: the length unread, the landing at 29 days: still nothing
    let mut rs = case_rows(&fx, "1");
    set(&mut rs, "g", "lone_unread", J::Bool(true));
    set(&mut rs, "p", "expires_at", J::Int(30 * DAY));
    set(&mut rs, "l", "asserted_at", J::Int(29 * DAY));
    let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
    assert_eq!(got["p"], vec!["Pending".to_string()]);
    assert!(!mem.contains("K"));
}

#[test]
fn a_spec_that_does_not_answer_the_standing_seats_nobody() {
    let fx = fixture("family_lone_admit.json");
    let law = law_of(fx.at("law"));
    let rs = case_rows(&fx, "1");
    let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
    assert_eq!(got["p"], vec!["Seats".to_string()]);
    assert!(mem.contains("K"));
    let (got, mem) = read(&rs, &law, &Plain, &pid("p"));
    assert!(!mem.contains("K"), "a spec that answers nothing seated the person");
    assert_eq!(got["p"], vec!["Nothing".to_string(), "landing_not_standing".to_string()]);
}

#[test]
fn an_acts_table_without_the_word_has_no_such_window() {
    let fx = fixture("family_lone_admit.json");
    let mut law = law_of(fx.at("law"));
    let rs = case_rows(&fx, "1");
    // the pinned table: `cosigned_act`, fixed, and no `family_lone_admit`
    for a in law.acts.as_mut().expect("the fixture's law binds the acts").iter_mut() {
        if a.policies.iter().any(|p| p == "family_lone_admit") {
            a.policies = vec!["cosigned_act".to_string()];
            a.choice = Choice::Fixed;
        }
    }
    let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
    assert_eq!(got["p"], vec!["Nothing".to_string(), "not_a_proposal".to_string()]);
    assert!(!mem.contains("K"), "the window landed where the acts table has no such row");
    // with no acts bound at all, the window is read
    law.acts = None;
    let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
    assert_eq!(got["p"], vec!["Seats".to_string()]);
    assert!(mem.contains("K"));
}

#[test]
fn a_missing_or_extreme_instant_never_lands() {
    let fx = fixture("family_lone_admit.json");
    let law = law_of(fx.at("law"));
    let pending = vec!["Pending".to_string()];
    // a held row with no instant, and a landing with none
    for id in ["h", "l"] {
        let mut rs = case_rows(&fx, "3");
        for r in rs.iter_mut().filter(|r| r.id == id) {
            r.m.remove("asserted_at");
        }
        let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
        assert_eq!(got["p"], pending, "no instant on {id}");
        assert!(!mem.contains("K"));
    }
    // the family states the longest window an instant holds: the landing at 72 h has not run it
    let mut rs = case_rows(&fx, "3");
    set(&mut rs, "g", "lone_admit_window_secs", J::Int(i64::MAX));
    let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
    assert_eq!(got["p"], pending);
    assert!(!mem.contains("K"));
    // a length in ticks that overflows an instant is never elapsed
    let mut big = law.clone();
    big.ticks_per_second = u64::MAX;
    let rs = case_rows(&fx, "3");
    let (got, mem) = read(&rs, &big, &DictCut, &pid("p"));
    assert_eq!(got["p"], pending);
    assert!(!mem.contains("K"));
    // the held row at the least instant and the landing at the greatest: the difference overflows, and is not read as elapsed
    // (the proposal ends first: the first line to hold is its end)
    let mut rs = case_rows(&fx, "3");
    set(&mut rs, "h", "asserted_at", J::Int(i64::MIN));
    set(&mut rs, "l", "asserted_at", J::Int(i64::MAX));
    let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
    assert_ne!(got["p"], vec!["Seats".to_string()]);
    assert!(!mem.contains("K"));
}

#[test]
fn a_communitys_proposal_is_as_it_was() {
    let fx = fixture("family_lone_admit.json");
    let law = law_of(fx.at("law"));
    let mut rs = case_rows(&fx, "1");
    // the same rows over a community: its founding record is no family's
    for r in rs.iter_mut().filter(|r| r.id == "g") {
        r.m.remove("group_kind");
        r.m.remove("family_key_id");
        r.group_kind = None;
    }
    let held = kept(&rs, |_| true);
    let tables = |_w: &String| -> Option<WindowSpec<i64>> { None };
    let c = conclude(
        held,
        |p| window::rule(p, &tables, &law, &DictCut).unwrap_or_else(|| seat_rule(p, &law, &DictCut, &|_| true)),
        None,
    );
    for id in ["h", "l"] {
        let i = c.g.idx(&id.to_string()).expect("a held row");
        assert!(!c.concluded(i), "{id} of a community's proposal concluded");
    }
    let (got, mem) = read(&rs, &law, &DictCut, &pid("p"));
    assert_eq!(got["p"], vec!["Nothing".to_string(), "not_a_proposal".to_string()]);
    assert!(!mem.contains("K"));
}

#[test]
fn a_waiting_row_answers_the_least_id_it_lacks_whatever_the_order() {
    let fx = fixture("family_lone_admit.json");
    let law = law_of(fx.at("law"));
    let rs = case_rows(&fx, "1");
    // offered without the acceptance and the held row: the landing lacks both
    let offered: Vec<TRow> = rs.iter().filter(|r| r.id != "ac" && r.id != "h").cloned().collect();
    let held = kept(&offered, |_| true);
    let tables = |_w: &String| -> Option<WindowSpec<i64>> { None };
    let c = conclude(
        held,
        |p| window::rule(p, &tables, &law, &DictCut).unwrap_or_else(|| seat_rule(p, &law, &DictCut, &|_| true)),
        None,
    );
    let landing = offered.iter().find(|r| r.id == "l").expect("the landing");
    let want = LoneAdmission::Waits("ac".to_string());
    for lacks in [vec!["ac", "h"], vec!["h", "ac"]] {
        let lacks: Vec<String> = lacks.into_iter().map(String::from).collect();
        let got = window::lone_admission(&c, &law, &DictCut, &"p".to_string(), &[(landing, lacks)]);
        assert_eq!(got, want, "the answer follows the order the caller lists what is lacking");
    }
}
