//! Admission of a member (CC 3.1.3.2 Admission (1) to (5)), the owner a person (CC 3.2 "Who owns a key"), a
//! resignation's target (the ruling that it names none) and the rivals of two first key records of one genesis key,
//! replayed from `models/causal_kernel/check_admission.py` (fixture `admission.json`): each case's rows, which conclude
//! under [`seat_rule`], the keys the room holds afterwards ([`Seats::holders`]), the door's answer for each acceptance
//! ([`widening_enabled`], the text's tokens), and the reference by id to two first key records ([`group_of`]).

mod common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{
    group_of, live_owner, live_owner_in, live_owner_in_unstated, nodes_of, proposal_state, seat_rule, widening_enabled,
    Obj, ProposalState, Rivals, Seats,
};
use common::{fixture, law_of, report, rows_with_refs, sorted_ids, DictCut, J};
use std::collections::BTreeMap;

fn refs_of(c: &J) -> BTreeMap<String, String> {
    c.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

#[test]
fn admission_replay() {
    let fx = fixture("admission.json");
    let mut law = law_of(fixture("seat.json").at("law"));
    // the lock the cases were made under (the fixture says): a room with a moderator is read with the lock, as the check reads it
    law.lock = if fx.get("lock").is_some_and(|l| l.s() == "not_read") {
        ciris_kernel::seat::LockLaw::NotRead
    } else {
        ciris_kernel::seat::LockLaw::AsText
    };
    let room = Obj::Row("g".to_string());
    let (mut cases, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let name = c.at("name").s();
        let rows = rows_with_refs(c.at("rows").arr(), &refs_of(c));
        let cc = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
        let mut cmp = |ok: bool, what: String| {
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("{name}: {what}");
            }
        };
        for (i, w) in c.at("c").arr().iter().enumerate() {
            cmp(cc.concluded(i) == w.b(), format!("concluded {}", cc.g.row(i).id));
        }
        // the row the case is about, its last, answers as the text says
        let last = c.at("c").arr().len() - 1;
        cmp(cc.concluded(last) == c.at("want").b(), format!("the case's row concludes {}", cc.concluded(last)));
        if c.at("kind").s() != "owner" {
            let held = sorted_ids(&Seats::new(&cc, &law, &DictCut, None).holders("member", &room, None));
            cmp(held == c.at("members").strs(), format!("members {held:?}"));
        }
        // the one owner reading of node n: the binding concludes on its own statements, and the reading asks the
        // owner to be a person (or a live room key) over the rows held
        if let Some(want) = c.get("owner") {
            let got = Seats::new(&cc, &law, &DictCut, None).owner(&"n".to_string());
            cmp(got == want.opt_s(), format!("the owner of n is {got:?}"));
        }
        // the contested pairs as a named set (F9), where the case states them: contested is not absent
        if let Some(want) = c.get("contested") {
            let seats = Seats::new(&cc, &law, &DictCut, None);
            let got: Vec<Vec<String>> = seats.contested().iter().map(|(a, b)| vec![a.clone(), b.clone()]).collect();
            let want: Vec<Vec<String>> = want.arr().iter().map(|p| p.strs()).collect();
            cmp(got == want, format!("contested pairs {got:?}, want {want:?}"));
        }
    }
    // one key, several owner bindings (OWNERS.md): the general owner, the owner in each room, and the nodes of each owner
    for c in fx.at("owner_classes").arr() {
        let name = c.at("name").s();
        let rows = rows_with_refs(c.at("rows").arr(), &refs_of(c));
        let n = "N".to_string();
        for order in 0..3usize {
            let mut rs = rows.clone();
            match order {
                1 => rs.reverse(),
                2 => {
                    let k = rs.len() / 2;
                    rs.rotate_left(k)
                }
                _ => {}
            }
            let cc = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let mut cmp = |got: Option<String>, want: Option<String>, what: &str| {
                cases += 1;
                if got != want {
                    bad += 1;
                    eprintln!("{name} (order {order}): {what} is {got:?}, want {want:?}");
                }
            };
            cmp(live_owner(&cc, &law, &DictCut, &n), c.at("general").opt_s(), "the general owner");
            for r in c.at("rooms").arr() {
                let want = r.at("owner").opt_s();
                let got = match r.at("room").opt_s() {
                    Some(room) => live_owner_in(&cc, &law, &DictCut, &n, &Obj::Key(room)),
                    None => live_owner_in_unstated(&cc, &law, &DictCut, &n),
                };
                cmp(got, want, "the owner in the room");
            }
            for (owner, want) in c.at("nodes").obj() {
                let got = nodes_of(&cc, &law, &DictCut, owner).contains(&n);
                cases += 1;
                if got != want.b() {
                    bad += 1;
                    eprintln!("{name} (order {order}): nodes_of {owner} holds N is {got}");
                }
            }
        }
    }
    // the door: an acceptance that could admit its key, with the text's tokens
    for d in fx.at("door").arr() {
        let name = d.at("case").s();
        let case = fx.at("cases").arr().iter().find(|c| c.at("name").s() == name).expect("the door's case");
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let cc = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
        let (acceptance, signer) = (d.at("acceptance").s().to_string(), d.at("signer").s().to_string());
        let got = widening_enabled(&cc, &law, &DictCut, &acceptance, &signer).err().map(|r| r.token().to_string());
        cases += 1;
        if got != d.at("refusal").opt_s() {
            bad += 1;
            eprintln!("{name}: door {} answers {got:?}", d.at("acceptance").s());
        }
    }
    // two concurrent first key records of one genesis key: rivals, never a pick (P12(a))
    for c in fx.at("rivals").arr() {
        let name = c.at("name").s();
        let rows = rows_with_refs(c.at("rows").arr(), &refs_of(c));
        let cc = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
        for (i, w) in c.at("c").arr().iter().enumerate() {
            cases += 1;
            if cc.concluded(i) != w.b() {
                bad += 1;
                eprintln!("{name}: concluded {}", cc.g.row(i).id);
            }
        }
        let got = group_of(rows.iter(), &c.at("id").s().to_string());
        let want_rivals = c.at("rivals");
        cases += 1;
        let ok = match got {
            Err(Rivals(ids)) => !want_rivals.is_null() && ids == want_rivals.strs(),
            Ok(Some(Obj::Row(id))) => want_rivals.is_null() && Some(id) == c.at("group").opt_s(),
            _ => false,
        };
        if !ok {
            bad += 1;
            eprintln!("{name}: the reference by id answers wrongly");
        }
    }
    report("admission, the owner a person, a resignation's target, two key records (check_admission.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// An invitation's state ([`proposal_state`]), replayed from `check_admission.py` (fixture `admission.json`, `states`):
/// the token and the id it names, over the rows held and the caller's `now`.
#[test]
fn proposal_state_replay() {
    let fx = fixture("admission.json");
    let mut law = law_of(fixture("seat.json").at("law"));
    // the lock the cases were made under (the fixture says): a room with a moderator is read with the lock, as the check reads it
    law.lock = if fx.get("lock").is_some_and(|l| l.s() == "not_read") {
        ciris_kernel::seat::LockLaw::NotRead
    } else {
        ciris_kernel::seat::LockLaw::AsText
    };
    let (mut cases, mut bad) = (0, 0);
    for c in fx.at("states").arr() {
        let name = c.at("name").s();
        let rows = rows_with_refs(c.at("rows").arr(), &refs_of(c));
        let cc = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
        let got = proposal_state(&cc, &law, &DictCut, &c.at("proposal").s().to_string(), c.at("now").i());
        let id = match &got {
            ProposalState::Waits(i) | ProposalState::Joined(i) | ProposalState::Accepted(i) => Some(i.clone()),
            _ => None,
        };
        cases += 1;
        if got.as_str() != c.at("state").s() || id != c.at("id").opt_s() {
            bad += 1;
            eprintln!("{name}: the state is {} {id:?}", got.as_str());
        }
    }
    report("an invitation's state (check_admission.py, proposal_state)", cases, bad);
    assert_eq!(bad, 0);
}
