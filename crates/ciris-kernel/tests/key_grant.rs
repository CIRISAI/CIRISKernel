//! Differential (kernel 0.9.0): does a key grant conclude (CC 3.3.2) against `models/causal_kernel/key_grant.py` (fixture
//! `key_grant.json`, written by `check_key_grant.py`): the legs, the signer's own end by the end rule, a forward, a reader's own
//! line, and the seat lane's out-of-force read.

use crate::common;
use ciris_kernel::key_grant::{concludes, in_force_at, By, KeyGrant, Reader, Sealed, WaitOn};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::Obj;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

// the answer, written as the model writes it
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
fn a_key_grant_concludes() {
    let fx = fixture("key_grant.json");
    let law = law_of(fx.at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let placed_in: BTreeMap<String, Vec<String>> =
                case.at("placed").obj().iter().map(|(k, v)| (k.clone(), v.strs())).collect();
            let placed = |id: &String| -> Sealed<String, Obj<String, String>> {
                match placed_in.get(id).map(|v| v.as_slice()) {
                    Some([w, f]) if w == "placed" => Sealed::Placed(Obj::Row(f.clone())),
                    Some([w, x]) if w == "wait" => Sealed::Waits(x.clone()),
                    _ => Sealed::Refused,
                }
            };
            let gid = case.at("gid").s().to_string();
            let own = case.at("reader").opt_s();
            let (fin, roster): (BTreeSet<String>, BTreeSet<String>) = (BTreeSet::new(), BTreeSet::new());
            let reader = own.as_ref().map(|o| Reader { own: Some(o), final_: &fin, roster: &roster });
            let got = concludes(&c, &law, &DictCut, &gid, &placed, case.at("complete").b(), None, reader.as_ref());
            let want = case.at("want").strs();
            n += 1;
            if word(&got) != want {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {:?}, model {want:?}", case.at("name").s(), word(&got));
            }
        }
    }
    report("a key grant concludes (check_key_grant.py)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_grant_in_force_at_a_row() {
    let fx = fixture("key_grant.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("in_force").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let c = conclude(kept(&rows, |_| true), |_| true, None);
        let removals = case.at("removals").strs();
        let got = in_force_at(&c, &case.at("gid").s().to_string(), &case.at("at").s().to_string(), &removals);
        n += 1;
        if got != case.at("want").b() {
            bad += 1;
            eprintln!("  {}: crate {got}", case.at("name").s());
        }
    }
    report("a grant is in force at a row (check_key_grant.py lane A)", n, bad);
    assert_eq!(bad, 0);
}
