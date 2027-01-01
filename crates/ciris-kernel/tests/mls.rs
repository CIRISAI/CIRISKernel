//! Differential: the leaves of a room's MLS group (`mls::members_at`, `mls::leaf_vouch_live`, `mls::delta`), against
//! `models/causal_kernel/check_mls.py` (fixture `mls.json`). Every case's rows are concluded by the accept-all rule: the
//! seats read what the rows say, the door is not under test. Each case is read with the rows as listed and reversed.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::mls::{delta, leaf_vouch_live, members_at, seated_before};
use ciris_kernel::seat::Obj;
use ciris_kernel::withdraws::Parties;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

/// The readings of the parties the model's `withdraws.admits` reads with an empty `W`: a key is its own person and
/// author, no affiliation, no delegation.
fn with_who<T>(f: impl FnOnce(&Parties<'_, String, String>) -> T) -> T {
    let same = |a: &String, b: &String| a == b;
    let every = |_: &String| true;
    let no_key = |_: &String| false;
    let no_id = |_: &String| false;
    let no_row = |_: &String, _: &String| -> Option<String> { None };
    let no_owner = |_: &String, _: &String| -> Option<(String, BTreeSet<String>)> { None };
    f(&Parties {
        not_affiliation: &every,
        same_person: &same,
        same_author: &same,
        proxy_live: &no_row,
        delegate_live: &no_row,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
        competing: &no_key,
        kept: &no_id,
    })
}

#[test]
fn the_leaves_at_a_roster_head() {
    let fx = fixture("mls.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("members").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let room = Obj::Row(case.at("room").s().to_string());
            let got = with_who(|who| members_at(&c, &law, &DictCut, who, &room, &case.at("row").s().to_string()));
            let want = case.at("want").strs();
            let ok = match &got {
                Ok(m) => m.iter().cloned().collect::<Vec<_>>() == want,
                Err(w) => want.len() == 2 && want[0] == "wait" && want[1] == w.0,
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("the leaves at a roster head (check_mls.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// Who is seated, asked before the row that asks is there: the case's rows without it, its heads and what else it names (`seated_before`). The answer is the one
/// the placed row reads its members from.
#[test]
fn who_is_seated_before_the_commit_is_a_row() {
    let fx = fixture("mls.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad, mut several) = (0usize, 0usize, 0usize);
    for case in fx.at("planned").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let room = Obj::Row(case.at("room").s().to_string());
            let (heads, names) = (case.at("heads").strs(), case.at("names").strs());
            several += (heads.len() > 1) as usize;
            let got = seated_before(&c, &law, &DictCut, &room, &heads, &names);
            let want = case.at("want").arr();
            let ok = match &got {
                Ok(s) => {
                    !case.at("wait").b()
                        && s.persons.iter().cloned().collect::<Vec<_>>() == want[0].strs()
                        && s.agents.iter().cloned().collect::<Vec<_>>() == want[1].strs()
                }
                Err(w) => case.at("wait").b() && want[1].s() == w.0,
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("who is seated, before the Commit is a row (check_mls.py)", cases, bad);
    assert_eq!(bad, 0);
    assert!(several >= 18, "only {several} cases name several heads");
}

#[test]
fn the_live_vouches_of_a_device() {
    let fx = fixture("mls.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("vouch_live").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let room = Obj::Row(case.at("room").s().to_string());
            let t = case.at("t").i();
            let got =
                with_who(|who| leaf_vouch_live(&c, &law, &DictCut, who, &room, &case.at("device").s().to_string(), &t));
            let want: BTreeSet<String> = case.at("want").strs().into_iter().collect();
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("the live vouches of a device (check_mls.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_leaves_added_and_removed_between_two_heads() {
    let fx = fixture("mls.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("delta").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let room = Obj::Row(case.at("room").s().to_string());
            let from = case.at("from").opt_s();
            let to = case.at("to").s().to_string();
            let got = with_who(|who| delta(&c, &law, &DictCut, who, &room, from.as_ref(), &to));
            let want = case.at("want").arr();
            let ok = match &got {
                Ok(d) => {
                    !case.at("wait").b()
                        && d.adds.iter().cloned().collect::<Vec<_>>() == want[0].strs()
                        && d.removes.iter().cloned().collect::<Vec<_>>() == want[1].strs()
                }
                Err(w) => case.at("wait").b() && want[1].s() == w.0,
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {}: got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("the leaves added and removed between two heads (check_mls.py)", cases, bad);
    assert_eq!(bad, 0);
}
