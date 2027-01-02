//! Where the seat rule asks `public_rooms` (CIRISConstitution#338, answers 4 and 5; CC 4.4.3.6), replayed from
//! `models/causal_kernel/check_public_door.py` (fixture `public_door.json`), each case in six arrival orders of its rows:
//!
//! - the joiner rule at the admission door: in a room whose FIRST record states `cohort_subkind: public`, a joiner's acceptance counts only
//!   from a key on a node with a live federation-scope owner-binding. The host's facts of the key are `CutSpec::joiner_nodes` (here the
//!   case's); the seat rule asks `public_rooms::acceptance_counts` through `seat::public_consent` and repeats nothing of it;
//! - an acceptance that is not counted is KEPT: its row concludes (the case states the conclusion of every row), the widening that cites it concludes
//!   nothing, and the door names it `membership_acceptance_unannounced`, as it names `membership_acceptance_unresolved`;
//! - the founding refusals: a founding record that states `membership: private` with `cohort_subkind: public` is refused
//!   (`membership_private_refused`), and a later version that states another `cohort_subkind` concludes nothing.
//!
//! A case marked `model_only` is a scenario the model presents with rows (`seat.PRESENT`) that the crate does not read.

use crate::common;
use ciris_kernel::audience::Placement;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::public_rooms::JoinerNode;
use ciris_kernel::seat::{founding_reading, seat_rule, widening_enabled, FoundingReading, Obj, Seats};
use ciris_kernel::Row;
use common::{fixture, orders, report, rows_with_refs, seat_law, sorted_ids, DictCut, J, JOINER_NODES};
use std::collections::BTreeMap;

fn refs_of(c: &J) -> BTreeMap<String, String> {
    c.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

fn node(n: &J) -> JoinerNode {
    JoinerNode {
        live: n.at("live").b(),
        owner_binding: n.at("binding").b(),
        placed: n.at("placed").opt_s().map(|p| match p.as_str() {
            "commons" => Placement::Commons,
            "self_collective" => Placement::SelfCollective,
            "targeted_family" => Placement::TargetedFamily,
            "targeted_room" => Placement::TargetedRoom,
            "addressed" => Placement::Addressed,
            x => panic!("a placement {x}"),
        }),
    }
}

#[test]
fn the_seat_rule_asks_public_rooms() {
    let fx = fixture("public_door.json");
    let law = seat_law(&fx);
    let room = Obj::Row("g".to_string());
    let (mut cases, mut bad) = (0usize, 0usize);
    for c in fx.at("cases").arr() {
        let name = c.at("name").s();
        let kind = c.at("kind").s();
        if c.get("model_only").is_some_and(|m| m.b()) {
            continue;
        }
        let refs = refs_of(c);
        let rows = rows_with_refs(c.at("rows").arr(), &refs);
        let want: BTreeMap<String, bool> =
            rows.iter().map(|r| r.id().clone()).zip(c.at("c").arr().iter().map(|w| w.b())).collect();
        JOINER_NODES.with(|m| {
            let mut m = m.borrow_mut();
            m.clear();
            if kind == "join" {
                for (k, ns) in c.at("nodes").obj() {
                    m.insert(k.clone(), ns.arr().iter().map(node).collect());
                }
            }
        });
        for order in orders(&rows) {
            let cc = conclude(kept(&order, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            cases += 1;
            let got: BTreeMap<String, bool> =
                (0..order.len()).map(|i| (cc.g.row(i).id.clone(), cc.concluded(i))).collect();
            if got != want {
                bad += 1;
                eprintln!("{name}: concluded {got:?}, want {want:?}");
            }
            if kind == "join" {
                let held = sorted_ids(&Seats::new(&cc, &law, &DictCut, None).holders("member", &room, None));
                cases += 1;
                if held != c.at("members").strs() {
                    bad += 1;
                    eprintln!("{name}: the room holds {held:?}, want {:?}", c.at("members").strs());
                }
                // the agent seat is asked the joiner rule as the member seat is: a member admitted to it by its own signature counts only from an announced key
                if let Some(agents) = c.get("agents") {
                    let got = sorted_ids(&Seats::new(&cc, &law, &DictCut, None).holders("agent", &room, None));
                    cases += 1;
                    if got != agents.strs() {
                        bad += 1;
                        eprintln!("{name}: the agent seat is held by {got:?}, want {:?}", agents.strs());
                    }
                }
                for (acc, tok) in c.at("door").obj() {
                    let signer =
                        rows.iter().find(|r| r.id() == acc).map(|r| r.signer().clone()).expect("the acceptance");
                    let got = widening_enabled(&cc, &law, &DictCut, acc, &signer).err().map(|r| r.token().to_string());
                    cases += 1;
                    if got != tok.opt_s() {
                        bad += 1;
                        eprintln!("{name}: the door answers {got:?} for {acc}, want {:?}", tok.opt_s());
                    }
                }
            }
        }
        if kind == "found" {
            let id = c.at("record").s().to_string();
            let g = rows.iter().find(|r| *r.id() == id).expect("the record");
            let past: Vec<&common::TRow> = rows.iter().filter(|q| g.names().contains(q.id())).collect();
            let got = match founding_reading(&law, &DictCut, &past, g) {
                FoundingReading::Stands => "stands",
                FoundingReading::StandsNoModerator => "stands_no_moderator",
                FoundingReading::Refused(why) => why.token(),
            };
            cases += 1;
            if got != c.at("reading").s() {
                bad += 1;
                eprintln!("{name}: the record reads {got}, want {}", c.at("reading").s());
            }
        }
    }
    JOINER_NODES.with(|m| m.borrow_mut().clear());
    report("the seat rule asks public rooms (check_public_door.py)", cases, bad);
    assert!(cases >= 300);
    assert_eq!(bad, 0);
}

/// A spec that wraps the host's (the refused-peer gather's and the device lists' wrappers) states the host's facts of a key as the host does:
/// "each method of `CutSpec` is delegated, the defaulted ones too".
#[test]
fn a_wrapped_spec_states_the_hosts_facts() {
    use ciris_kernel::cut::{CutSpec, WithOrder, WithRosters};
    use ciris_kernel::seat::RosterMemo;
    let one = JoinerNode { live: true, owner_binding: true, placed: Some(Placement::Commons) };
    JOINER_NODES.with(|m| {
        let mut m = m.borrow_mut();
        m.clear();
        m.insert("d".to_string(), vec![one]);
    });
    let k = "d".to_string();
    let order: Vec<(String, String)> = Vec::new();
    let by_order = WithOrder { inner: &DictCut, order: &order };
    assert_eq!(CutSpec::<common::TRow>::joiner_nodes(&by_order, &k), vec![one]);
    let memo = RosterMemo::default();
    let by_rosters = WithRosters::new(&DictCut, &memo);
    assert_eq!(CutSpec::<common::TRow>::joiner_nodes(&by_rosters, &k), vec![one]);
    assert!(CutSpec::<common::TRow>::joiner_nodes(&by_rosters, &"e".to_string()).is_empty());
    JOINER_NODES.with(|m| m.borrow_mut().clear());
}
