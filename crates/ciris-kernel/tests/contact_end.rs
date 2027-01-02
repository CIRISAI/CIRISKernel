//! Differential (kernel 0.10.0): has a contact ended (CC 2.6.8, CC 2.4.1.1) against `models/causal_kernel/check_contact_end.py`
//! (fixture `contact_end.json`): a live owner-binding by A addressed to C, its withdrawal, the owner's `key:revocation`, an end that
//! reaches the bindings in its past, a binding before, after and concurrent with an end, and a binding whose statement key's own end
//! voids it (`key_end::counts_by`). Every case is replayed in the fixture's row orders.

use crate::common;
use ciris_kernel::contact_end::{contact, Contact, Delegations};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{live_owner, seat_rule, SeatKind, SeatRow as _};
use common::*;
use std::collections::BTreeMap;

fn word(a: &Contact<String>) -> Vec<String> {
    let s = |x: &str| x.to_string();
    match a {
        Contact::None => vec![s("none")],
        Contact::Live(v) => std::iter::once(s("live")).chain(v.iter().cloned()).collect(),
        Contact::Ended(v) => std::iter::once(s("ended")).chain(v.iter().cloned()).collect(),
        Contact::Waits(x) => vec![s("waits"), x.clone()],
        _ => vec![s("other")],
    }
}

// the fixture's rows in one of its orders
fn in_order(rows: &[TRow], order: &[String]) -> Vec<TRow> {
    order.iter().map(|id| rows.iter().find(|r| &r.id == id).unwrap_or_else(|| panic!("row {id}")).clone()).collect()
}

#[test]
fn a_contact_has_ended() {
    let fx = fixture("contact_end.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let mut deleg: Delegations<String, String> = Delegations::default();
        for e in case.at("delegates").arr() {
            let k = e.arr()[0].strs();
            deleg.delegates.insert((k[0].clone(), k[1].clone()), e.arr()[1].s().to_string());
        }
        for e in case.at("past").arr() {
            let k = e.arr()[0].strs();
            deleg.placed.insert((k[0].clone(), k[1].clone()), e.arr()[1].b());
        }
        let (a, with) = (case.at("person").s().to_string(), case.at("contact").s().to_string());
        let want = case.at("want").strs();
        for order in case.at("orders").arr() {
            let rs = in_order(&rows, &order.strs());
            let c = conclude(kept(&rs, |_| true), |_| true, None);
            let got = word(&contact(&c, &law, &DictCut, &a, &with, &deleg));
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report("a contact has ended (check_contact_end.py)", n, bad);
    assert_eq!(bad, 0);
}

// where a statement key's own revocation decides, `contact` and `seat::live_owner` read the binding alike: per binding the fixture says whether
// the contact stands (`agree`: the two answer alike), and the two bindings it `flag`s (the node key's bounded revocation that spares the
// binding, which `live_owner`'s node arm does not read: it owns nothing under any revocation of its node key)
#[test]
fn a_contact_and_the_owner_reading_agree_on_a_voided_binding() {
    let fx = fixture("contact_end.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad, mut flagged) = (0usize, 0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let c = conclude(
            kept(&rows, |_| true),
            |p| match p.row().seat_kind() {
                SeatKind::Withdraw => true,
                _ => seat_rule(p, &law, &DictCut, &|_| true),
            },
            None,
        );
        let a = case.at("person").s().to_string();
        for (list, agrees) in [(case.at("agree"), true), (case.at("flag"), false)] {
            for e in list.arr() {
                let (node, stands) = (e.arr()[0].s().to_string(), e.arr()[1].b());
                let owned = live_owner(&c, &law, &DictCut, &node).as_ref() == Some(&a);
                n += 1;
                if (owned == stands) != agrees {
                    bad += 1;
                    eprintln!(
                        "  {}: node {node}: contact stands {stands}, live_owner owns {owned}",
                        case.at("name").s()
                    );
                }
                flagged += usize::from(!agrees);
            }
        }
    }
    eprintln!("  ({flagged} bindings flagged: the node arm of live_owner)");
    report("a contact and the owner reading agree on a voided binding", n, bad);
    assert_eq!(bad, 0);
}
