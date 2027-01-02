//! Differential: a finished decision read over persons (`window::outcome`), against
//! `models/causal_kernel/check_window_person.py` (fixture `window_person.json`). The END of a voter's key is read at the
//! past of the row its voice is on; the LINK from a device to its person is read from every row held; a removal the row
//! does not have in its past takes no voice from it.

use crate::common;
use ciris_kernel::cut::Cut;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::seat_rule;
use ciris_kernel::window::{self, Outcome};
use common::*;
use std::collections::BTreeMap;

#[test]
fn a_removed_device_keeps_the_voice_it_had() {
    let fx = fixture("window_person.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let want = case.at("want").s().to_string();
        for order in 0..4usize {
            let mut rs = rows.clone();
            match order {
                1 => rs.reverse(),
                2 => {
                    let n = rs.len() / 3;
                    rs.rotate_left(n)
                }
                3 => {
                    let n = rs.len() / 3;
                    rs.rotate_right(n)
                }
                _ => {}
            }
            let c = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
                None,
            );
            let cut = Cut::new(&c, &spec);
            let i = c.g.idx(&case.at("opener").s().to_string()).expect("the opener");
            let got = match window::outcome(&c, i, &tables, &law, &spec, &|j| cut.counts(j)) {
                Outcome::None => "none".to_string(),
                Outcome::Open => "open".to_string(),
                Outcome::Contested => "contested".to_string(),
                Outcome::Landed(s) => s,
            };
            cases += 1;
            let ok = match want.strip_prefix("!").or(want.strip_prefix("not ")) {
                Some(not) => got != not,
                None => got == want,
            };
            if !ok {
                bad += 1;
                eprintln!("  {}: got {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("a finished decision over persons (check_window_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// The ballots that stand, as the count reads them (`window::unwithdrawn_in`): a ballot is taken back from any live device of its voter, and by nobody else, a key
/// that the room has seated as an agent among them. Matching the signing key alone (`window::unwithdrawn`) finds only the first of these.
#[test]
fn a_ballot_is_taken_back_from_any_device_of_its_voter() {
    let fx = fixture("window_person.json");
    let mut law = law_of(fx.at("law"));
    law.lock = ciris_kernel::seat::LockLaw::NotRead; // who signs is under test, not the lock
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let (spec, table) = (DictCut, &windows["moderation_fallback"]);
    let (mut cases, mut bad, mut by_person) = (0usize, 0usize, 0usize);
    for case in fx.at("standing").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let c = conclude(
            kept(&rows, |_| true),
            |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
            None,
        );
        let all: Vec<&TRow> = c.cs().iter().map(|&i| c.g.row(i)).collect();
        let votes: Vec<&TRow> = all
            .iter()
            .copied()
            .filter(|r| r.kind == "answer" && r.of.as_deref() == Some(case.at("opener").s()))
            .collect();
        let words = window::ballot_words(table);
        let ids = |v: Vec<&TRow>| -> Vec<String> {
            let mut v: Vec<String> = v.into_iter().map(|r| r.id.clone()).collect();
            v.sort();
            v
        };
        let got = ids(window::unwithdrawn_in(&c, &law, &spec, votes.clone(), &words, |r| r.says.as_deref()));
        by_person += (ids(window::unwithdrawn(votes, &all, &words, |r| r.says.as_deref())) != got) as usize;
        cases += 1;
        if got != case.at("want").strs() {
            bad += 1;
            eprintln!("  {}: got {got:?}, expected {:?}", case.at("name").s(), case.at("want").strs());
        }
    }
    report("the ballots that stand (check_key_in_room.py)", cases, bad);
    assert_eq!(bad, 0);
    assert_eq!(by_person, 1, "the second device's taking back is the case that tells the two apart");
}
