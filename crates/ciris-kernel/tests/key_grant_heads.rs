//! Differential (kernel 0.13.0): a key grant that names several roster heads is read at their fold (CC 2.7.8, CC 3.3.2) against
//! `models/causal_kernel/check_key_grant.py` (fixture `key_grant_heads.json`): the legs read at the fold of the tips named, a tip left out, a
//! tip not held, a forward, a device of the minter's person, and the seat lane's read of a removal left out. Every case in six arrival
//! orders; the answer is the same in all. A tip's rows carry `head` (the adapter's `SeatRow::head()`: `refs.head` and `refs.further_heads`).

use crate::common;
use ciris_kernel::key_grant::{concludes, in_force_at, By, KeyGrant, WaitOn};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::Obj;
use common::*;
use std::collections::BTreeMap;

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

fn word(k: &KeyGrant<String, String>) -> Vec<String> {
    let s = |x: &str| x.to_string();
    match k {
        KeyGrant::NotAGrant => vec![s("not_a_grant")],
        KeyGrant::Concludes(By::Sealer) => vec![s("concludes"), s("sealer")],
        KeyGrant::Concludes(By::Forward(i)) => vec![s("concludes"), s("forward"), i.clone()],
        KeyGrant::ConcludesNothing(t) => vec![s("concludes_nothing"), s(t)],
        KeyGrant::Waits(WaitOn::Row(i)) => vec![s("waits"), s("row"), i.clone()],
        KeyGrant::Waits(WaitOn::Sealing(d)) => vec![s("waits"), s("sealing"), d.clone()],
        KeyGrant::Waits(WaitOn::Incomplete) => vec![s("waits"), s("incomplete")],
    }
}

#[test]
fn a_grant_naming_several_heads_is_read_at_their_fold() {
    let fx = fixture("key_grant_heads.json");
    let law = law_of(fx.at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs = refs_of(case);
        let base = rows_with_refs(case.at("rows").arr(), &refs);
        let gid = case.at("gid").s().to_string();
        let want = case.at("want").strs();
        for rows in orders(&base) {
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let placed = |_: &String| ciris_kernel::key_grant::Sealed::<String, Obj<String, String>>::Refused;
            let got = concludes(&c, &law, &DictCut, &gid, &placed, true, None, None);
            n += 1;
            if word(&got) != want {
                bad += 1;
                eprintln!("  {}: crate {:?}, model {want:?}", case.at("name").s(), word(&got));
            }
        }
    }
    report("a key grant naming several heads (check_key_grant.py)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_removal_left_out_of_the_heads_is_read_by_the_seat_lane() {
    let fx = fixture("key_grant_heads.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("in_force").arr() {
        let base = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let removals: Vec<String> = case.at("removals").strs();
        for rows in orders(&base) {
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got = in_force_at(&c, &case.at("gid").s().to_string(), &case.at("at").s().to_string(), &removals);
            n += 1;
            if got != case.at("want").b() {
                bad += 1;
                eprintln!("  {}: crate {got}", case.at("name").s());
            }
        }
    }
    report("a grant naming several heads is in force at a row (check_key_grant.py lane A)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_named_tips_are_what_is_read_and_a_tip_not_held_waits() {
    // the case rows, with the grant's heads cut to its first: the crate reads what the row names (the model's plant first_head_only)
    let fx = fixture("key_grant_heads.json");
    let law = law_of(fx.at("law"));
    let case = fx
        .at("cases")
        .arr()
        .iter()
        .find(|c| c.at("name").s() == "0 two tips: naming both concludes")
        .expect("the case itself");
    let refs = refs_of(case);
    let mut js: Vec<J> = case.at("rows").arr().to_vec();
    for r in js.iter_mut() {
        if let J::Obj(m) = r {
            if m.get("id") == Some(&J::Str("g".into())) {
                m.insert("head".into(), J::Arr(vec![J::Str("addb".into())]));
            }
        }
    }
    let rows = rows_with_refs(&js, &refs);
    let c = conclude(kept(&rows, |_| true), |_| true, None);
    let placed = |_: &String| ciris_kernel::key_grant::Sealed::<String, Obj<String, String>>::Refused;
    let got = concludes(&c, &law, &DictCut, &"g".to_string(), &placed, true, None, None);
    assert_ne!(word(&got), vec!["concludes".to_string(), "sealer".to_string()], "one head is not the fold of two");
}
