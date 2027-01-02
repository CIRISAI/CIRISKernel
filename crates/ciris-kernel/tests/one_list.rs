//! Differential: one list per reading (`models/causal_kernel/ONE_LIST.md`, CIRISKernel#230), against `models/causal_kernel/check_one_list.py` (fixture
//! `one_list.json`): each record stands in its own place; a key's roster is read from the place of the row read; a key removed from one list is not live
//! through another list it begins; and ONE answer for who is given a room's key.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{
    author_person_at, person_at, person_keys, room_key_recipients, seat_rule, stands, statement_voice_at, Obj, Place,
    StatementVoice,
};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

fn rows_of(case: &J) -> Vec<TRow> {
    let refs: BTreeMap<String, String> =
        case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    rows_with_refs(case.at("rows").arr(), &refs)
}

/// The arrival orders the cases are read in: as written, reversed.
fn orders(rows: &[TRow]) -> Vec<Vec<TRow>> {
    let mut rev = rows.to_vec();
    rev.reverse();
    vec![rows.to_vec(), rev]
}

#[test]
fn a_key_and_a_person_read_in_a_place() {
    let fx = fixture("one_list.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("reads").arr() {
        let place = case.at("place").opt_s().map_or(Place::Outside, |r| Place::Room(r.to_string()));
        for rs in orders(&rows_of(case)) {
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let i = c.g.idx(&"at".to_string()).expect("the row asked at");
            for (k, want) in case.at("reps").obj() {
                let got = person_at(&c, i, &law, &DictCut, k, &place);
                cases += 1;
                if got != want.opt_s().map(Obj::Key) {
                    bad += 1;
                    eprintln!("  {}: rep({k}) is {got:?}, want {:?}", case.at("name").s(), want.opt_s());
                }
            }
            let got: Vec<String> =
                person_keys(&c, &law, &DictCut, &case.at("person").s().to_string(), &place).into_iter().collect();
            let want: Vec<String> = case.at("keys").strs();
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: keys are {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("a key's person and a person's keys in a place (check_one_list.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_count_in_a_private_room_reads_the_voices_placed_in_it() {
    let fx = fixture("one_list.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("counts").arr() {
        let rid = case.at("row").s().to_string();
        for rs in orders(&rows_of(case)) {
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let got = c.g.idx(&rid).is_some_and(|i| c.concluded(i) || stands(&c, &law, &DictCut, i));
            cases += 1;
            if got != case.at("concludes").b() {
                bad += 1;
                eprintln!("  {}: concluded {got}, want {}", case.at("name").s(), case.at("concludes").b());
            }
        }
    }
    report("a count in a private room (check_one_list.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn who_is_given_a_rooms_key() {
    let fx = fixture("one_list.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("recipients").arr() {
        let room = Obj::Row(case.at("room").s().to_string());
        let not_allowed: BTreeSet<String> = case.at("not_allowed").strs().into_iter().collect();
        let agents: BTreeMap<String, Vec<String>> =
            case.at("agents").obj().iter().map(|(k, v)| (k.clone(), v.strs())).collect();
        for rs in orders(&rows_of(case)) {
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let allows = |n: &String, _: &Obj<String, String>| !not_allowed.contains(n);
            let agents_on = |n: &String| agents.get(n).cloned().unwrap_or_default();
            let got: Vec<String> = room_key_recipients(
                &c,
                &law,
                &DictCut,
                &room,
                case.at("allows").b().then_some(&allows as &dyn Fn(&String, &Obj<String, String>) -> bool),
                (!agents.is_empty()).then_some(&agents_on as &dyn Fn(&String) -> Vec<String>),
            )
            .into_iter()
            .collect();
            let want = case.at("want").strs();
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: given {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("who is given a room's key (check_one_list.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// Where `rep_of`'s rule for a key elsewhere could decide an answer that is not a count (the model's `check_one_list.py` PINS): a key of a self and a voice, and of voices in
/// two rooms, read by the authored-row and the statement readings. They read no place, so the rule cannot decide there; the cases pin that the crate answers as the model does.
#[test]
fn a_key_elsewhere_decides_no_answer_that_is_not_a_count() {
    let fx = fixture("one_list.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("pins").arr() {
        let rid = case.at("row").s().to_string();
        let key = case.at("key").s().to_string();
        for rs in orders(&rows_of(case)) {
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let i = c.g.idx(&rid).expect("the row asked at");
            let want = case.at("want").opt_s();
            let (got, tag) = match case.at("kind").s() {
                "author" => (author_person_at(&c, i, &law, &DictCut, &key), String::new()),
                _ => {
                    let v = statement_voice_at(&c, i, &law, &DictCut, &key, &case.at("iss").s().to_string(), false)
                        .expect("the row concluded");
                    let party = match &v {
                        StatementVoice::SpeaksFor(p) => Some(p.clone()),
                        _ => None,
                    };
                    (party, v.as_str().to_string())
                }
            };
            cases += 1;
            if got != want || (!tag.is_empty() && tag != case.at("tag").s()) {
                bad += 1;
                eprintln!("  {}: got {got:?} {tag}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("a key elsewhere in a reading that is not a count (check_one_list.py)", cases, bad);
    assert_eq!(bad, 0);
}
