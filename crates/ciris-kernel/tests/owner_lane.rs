//! Differential (kernel 0.6, lane A): the owner binding row, an owner's conferral of a scope, the members at a row's own
//! head, a seat under an authored conferral, live holders, and a key record's life, against
//! `models/causal_kernel/check_owner_lane.py` (fixture `owner_lane.json`). Every case's rows are concluded by the
//! accept-all rule: the seats read what the rows say, the door is not under test.

use crate::common;
use ciris_kernel::key_end::{
    conclude_rule, greatest_end, record_in_force, revocation_in_force, revoked_at, well_formed, EndRule,
};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{
    linked_keys, live_binding, live_binding_at, live_holders, live_roster, members_at_row, one_owner, owner_at_rows,
    owner_confers, Obj, OwnerSplit, Root, Seats,
};
use common::*;
use std::collections::BTreeMap;

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

fn opt_t(case: &J) -> Option<i64> {
    case.get("t").filter(|t| !t.is_null()).map(|t| t.i())
}

#[test]
fn the_owner_binding_row() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("binding").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let node = case.at("node").s().to_string();
            let got = match opt_t(case) {
                Some(t) => live_binding_at(&c, &law, &DictCut, &node, &t),
                None => live_binding(&c, &law, &DictCut, &node),
            };
            let want = case.at("want");
            let ok = match (&got, want.is_null()) {
                (None, true) => true,
                (Some((o, b)), false) => want.at("owner").s() == o.as_str() && want.at("bindings").str_set() == *b,
                _ => false,
            };
            // Seats::owner_binding is the same owner with every row (with no instant); it reads no revocation (the
            // live reading gates it on the node's and the owner's key records), so where the live reading names an
            // owner it is that one
            let ob = Seats::new(&c, &law, &DictCut, None).owner_binding(&node);
            // with no instant: no live owner is no raw owner unless a self-revocation took it; a live one IS the raw one
            let revoked = rows.iter().any(|r| r.kind == "revoke" || r.kind == "unseat");
            let consistent = match (&got, opt_t(case)) {
                (_, Some(_)) => true,
                (None, None) => ob.is_none() || revoked,
                (Some(_), None) => got == ob,
            };
            cases += 1;
            if !ok || !consistent {
                bad += 1;
                eprintln!(
                    "  {} (reversed {reversed}): got {got:?}, want {want:?}, owner_binding {ob:?}",
                    case.at("name").s()
                );
            }
        }
    }
    report("an owner's binding row (check_owner_lane.py)", cases, bad);
    assert_eq!(bad, 0);
}

// the OWNER's revocation of the node key (CC 2.4.1.1 "Who may revoke a key", #114; check_owner_lane.py O10): the rows are
// `revoke` rows of the node key (`key`), their `head` the binding they end, their `ra` a revoked_after the owner's ignores
#[test]
fn an_owners_revocation_ends_its_binding() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("owner_revoke").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let node = case.at("node").s().to_string();
            let got = match opt_t(case) {
                Some(t) => live_binding_at(&c, &law, &DictCut, &node, &t),
                None => live_binding(&c, &law, &DictCut, &node),
            };
            let want = case.at("want");
            let ok = match (&got, want.is_null()) {
                (None, true) => true,
                (Some((o, b)), false) => want.at("owner").s() == o.as_str() && want.at("bindings").str_set() == *b,
                _ => false,
            };
            // the node key's own liveness: only its own revocation ends it, never its owner's
            let revoked = revoked_at(&c, &node, opt_t(case)) == case.at("revoked").b();
            cases += 1;
            if !ok || !revoked {
                bad += 1;
                eprintln!(
                    "  {} (reversed {reversed}): got {got:?}, want {want:?}, revoked ok {revoked}",
                    case.at("name").s()
                );
            }
        }
    }
    report("an owner's revocation of its node key (check_owner_lane.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn an_owner_confers_a_scope() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("confers").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let t = opt_t(case);
            let got = owner_confers(
                &c,
                &law,
                &DictCut,
                &case.at("node").s().to_string(),
                &case.at("caller").s().to_string(),
                case.at("scope").s(),
                t.as_ref(),
            );
            let want = case.at("want");
            let ok = match (&got, want.is_null()) {
                (None, true) => true,
                (Some(g), false) => g.owner == want.at("owner").s() && g.offers == want.at("offers").str_set(),
                _ => false,
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("an owner's conferral of a scope (check_owner_lane.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn members_at_a_rows_own_head() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("members_at_row").arr() {
        for reversed in [false, true] {
            let refs = refs_of(case);
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let room = Obj::Row(case.at("room").s().to_string());
            let got = members_at_row(&c, &law, &DictCut, &case.at("row").s().to_string(), &room);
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
    report("members at a row's own head (check_owner_lane.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_owner_at_a_rows_own_causal_past() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for reversed in [false, true] {
        for case in fx.at("owner_at_rows").arr() {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let node = case.at("node").s().to_string();
            // a row not held reads none: an index past the graph
            let idx: Vec<usize> = case.at("at").strs().iter().map(|id| c.g.idx(id).unwrap_or(usize::MAX)).collect();
            let got = owner_at_rows(&c, &law, &DictCut, &node, &idx);
            let want = case.at("want").arr();
            let ok = got.len() == want.len()
                && got.iter().zip(want).all(|(g, w)| match (g, w.is_null()) {
                    (None, true) => true,
                    (Some((o, b)), false) => w.at("owner").s() == o.as_str() && w.at("bindings").str_set() == *b,
                    _ => false,
                });
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): got {got:?}", case.at("name").s());
            }
        }
        for case in fx.at("one_owner").arr() {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let node = case.at("node").s().to_string();
            let ids = case.at("at").strs();
            let idx: Vec<usize> = ids.iter().map(|id| c.g.idx(id).unwrap()).collect();
            let got = one_owner(&c, &law, &DictCut, &node, &idx);
            let w = case.at("want").strs();
            let ok = match (&got, w[0].as_str()) {
                (Ok(o), "ok") => *o == w[1],
                (Err(OwnerSplit::NoRows), "no_rows") => true,
                (Err(OwnerSplit::NoOwner(i)), "no_owner") => c.g.idx(&w[1]) == Some(*i),
                (Err(OwnerSplit::Two(a, b)), "two") => *a == w[1] && *b == w[2],
                _ => false,
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): got {got:?}, want {w:?}", case.at("name").s());
            }
        }
    }
    report("an owner read at a row's own causal past (check_owner_lane.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_seat_under_an_authored_conferral_and_live_holders() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("authored").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let c = conclude(kept(&rows, |_| true), |_| true, None);
        let o = Obj::Key(case.at("obj").s().to_string());
        let got: Vec<String> =
            Seats::new(&c, &law, &DictCut, None).holders(case.at("scope").s(), &o, None).into_iter().collect();
        cases += 1;
        if got != case.at("want").strs() {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want").strs());
        }
    }
    for case in fx.at("live_holders").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let c = conclude(kept(&rows, |_| true), |_| true, None);
        let o = Obj::Row(case.at("obj").s().to_string());
        let got: Vec<String> = live_holders(&c, &law, &DictCut, case.at("scope").s(), &o).into_iter().collect();
        cases += 1;
        if got != case.at("want").strs() {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want").strs());
        }
    }
    // F7: the one live roster (the roster less the keys that revoked themselves)
    for case in fx.at("live_roster").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let c = conclude(kept(&rows, |_| true), |_| true, None);
        let room = Obj::Row(case.at("room").s().to_string());
        let got: Vec<String> = live_roster(&c, &law, &DictCut, &room).into_iter().collect();
        cases += 1;
        if got != case.at("want").strs() {
            bad += 1;
            eprintln!("  {}: got {got:?}, want {:?}", case.at("name").s(), case.at("want").strs());
        }
    }
    // F3: a root-qualified query matches any of the roots a seat stands on, in both row orders
    for case in fx.at("rooted").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let o = Obj::Key(case.at("obj").s().to_string());
            let root = Root::Key(case.at("root").s().to_string());
            let got: Vec<String> = Seats::new(&c, &law, &DictCut, None)
                .holders(case.at("scope").s(), &o, Some(&root))
                .into_iter()
                .collect();
            cases += 1;
            if got != case.at("want").strs() {
                bad += 1;
                let want = case.at("want").strs();
                eprintln!("  {} (reversed {reversed}): got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("a seat under an authored conferral, live holders (check_owner_lane.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_key_records_life() {
    let fx = fixture("owner_lane.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("key_life").arr() {
        let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        for r in rows.iter_mut() {
            if r.kind == "rec" {
                let typ = r.fs("typ").unwrap_or("").to_string();
                let room = r.f("room").is_some_and(|x| x.b());
                r.end = if typ == "user" || typ == "accord_holder" {
                    EndRule::Forbidden
                } else if (typ == "node" || typ == "agent") && !room {
                    EndRule::Required
                } else {
                    EndRule::Optional
                };
            }
        }
        let c = conclude(kept(&rows, |r| well_formed(r, 10)), conclude_rule, None);
        for ch in case.at("checks").arr() {
            let ch = ch.arr();
            let ok = match ch[0].s() {
                "rec" => record_in_force(&c, &ch[1].s().to_string(), ch[2].i()) == ch[3].b(),
                "rv" => revocation_in_force(&c, &ch[1].s().to_string()) == ch[2].b(),
                _ => {
                    let want = if ch[2].is_null() { None } else { Some(ch[2].i()) };
                    greatest_end(&c, &ch[1].s().to_string()) == want
                }
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {}: {ch:?}", case.at("name").s());
            }
        }
    }
    report("a key record's life (check_owner_lane.py)", cases, bad);
    assert_eq!(bad, 0);
}

// the keys one step from a key by which an identity is announced (CC 5.4.6 item 1; check_owner_lane.py O12): its owners by
// an owner-binding, live or ended; every key of a self roster it is or was seated in; every key of its person
#[test]
fn the_keys_one_step_from_a_key() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("linked_keys").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got: Vec<String> =
                linked_keys(&c, &law, &DictCut, &case.at("key").s().to_string()).into_iter().collect();
            let want = case.at("want").strs();
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("the keys one step from a key (check_owner_lane.py O12)", cases, bad);
    assert!(cases > 0);
    assert_eq!(bad, 0);
}

#[test]
fn the_links_followed_to_their_end() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("linked_closure").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let key = case.at("key").s().to_string();
            // every key the links reach from the key, each key once (the walk of `route::linked_bound`)
            let mut seen: std::collections::BTreeSet<String> = [key.clone()].into();
            let mut todo = vec![key.clone()];
            while let Some(x) = todo.pop() {
                for l in linked_keys(&c, &law, &DictCut, &x) {
                    if seen.insert(l.clone()) {
                        todo.push(l);
                    }
                }
            }
            seen.remove(&key);
            let got: Vec<String> = seen.into_iter().collect();
            let want = case.at("want").strs();
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): got {got:?}, want {want:?}", case.at("name").s());
            }
        }
    }
    report("the links followed to their end (check_owner_lane.py O12)", cases, bad);
    assert!(cases > 0);
    assert_eq!(bad, 0);
}
