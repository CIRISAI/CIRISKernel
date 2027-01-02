//! An agent's key as a moderator's deputy, in an ordinary room, a private room and a public room, replayed from
//! `models/causal_kernel/check_agent_deputy.py` (fixture `agent_deputy.json`). Every case in three arrival orders of its rows; the rows
//! are concluded by the window rule and the seat rule, as an adopter does (the opener of a lone removal is a row of its own window),
//! and each ask the model makes is asked of the crate's own function: a row concludes, a lone act is in force (`seat::act_in_force`), an
//! item is held (`moderation::item_state`), a keep counts (`moderation::keep_counts`), a content is taken down (`withdraws::taken_down`),
//! a key holds a seat or is on the roster (`Seats`), the room has no duty holder, a lift concludes. The door of a public room is asked of
//! the host's facts of the key the case states (`JOINER_NODES`).

use crate::common;
use ciris_kernel::audience::Placement;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::moderation::{item_state, keep_counts, Item};
use ciris_kernel::public_rooms::JoinerNode;
use ciris_kernel::seat::{self, seat_rule, Obj, SeatLaw, Seats};
use ciris_kernel::window::{self, WindowSpec};
use ciris_kernel::withdraws;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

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
fn an_agent_is_a_moderators_deputy() {
    replay("agent_deputy.json", "an agent as a moderator's deputy (check_agent_deputy.py)");
}

/// The cases of fixture `file`, each in three arrival orders; `what` is the line the run reports.
pub fn replay(file: &str, what: &str) {
    let fx = fixture(file);
    let mut law: SeatLaw = seat_law(&fx);
    // the model reads these worlds with the early close off (an election here is never decided early)
    law.early_close = seat::EarlyClose::Off;
    let windows = windows_of(fixture("seat.json").at("windows"));
    let table = |w: &String| windows.get(w).cloned();
    let overturn: WindowSpec<i64> = windows.get("moderation_overturn").cloned().expect("the overturn window");
    let room = Obj::Row("g".to_string());
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let name = format!("{} {}", case.at("id").s(), case.at("name").s());
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        JOINER_NODES.with(|m| {
            let mut m = m.borrow_mut();
            m.clear();
            for (k, ns) in case.at("nodes").obj() {
                m.insert(k.clone(), ns.arr().iter().map(node).collect());
            }
        });
        for order in 0..3usize {
            let mut rs = rows.clone();
            match order {
                1 => rs.reverse(),
                2 => {
                    let n = rs.len() / 2;
                    rs.rotate_left(n)
                }
                _ => {}
            }
            let spec = ElectCut;
            let c = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &table, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
                None,
            );
            let mut cmp = |ok: bool, what: String| {
                cases += 1;
                if !ok {
                    bad += 1;
                    eprintln!("{name}: {what}");
                }
            };
            for (id, want) in case.at("c").obj() {
                let got = c.g.idx(id).is_some_and(|i| c.concluded(i));
                cmp(got == want.b(), format!("row {id} concludes {got}, model {}", want.b()));
            }
            let q = Seats::new(&c, &law, &spec, None);
            for a in case.at("asks").arr() {
                let a = a.arr();
                let kind = a[0].s();
                let want = a[a.len() - 1].clone();
                match kind {
                    "c" | "lift" => {
                        let id = a[1].s().to_string();
                        let got = c.g.idx(&id).is_some_and(|i| c.concluded(i));
                        cmp(got == want.b(), format!("{kind} {id}: crate {got}"));
                    }
                    "f" => {
                        let id = a[1].s().to_string();
                        let got = seat::act_in_force(&c, &law, &spec, &id, None);
                        cmp(got == want.b(), format!("{id} in force: crate {got}"));
                    }
                    "item" => {
                        let read = item_state::<_, _, i64>(
                            &c,
                            &law,
                            &spec,
                            &"c1".to_string(),
                            &"g".to_string(),
                            None,
                            &[],
                            &overturn,
                            0,
                            false,
                            "reported",
                        );
                        let got = match read.item {
                            Item::Held => "held",
                            Item::Shown => "shown",
                            Item::Gated => "gated",
                            Item::Removed => "removed",
                            Item::TakenDown => "taken_down",
                            _ => "other",
                        };
                        cmp(got == want.s(), format!("the item is {got}"));
                    }
                    "keep" => {
                        let id = a[1].s().to_string();
                        let got = keep_counts(&c, &law, &spec, &id, &"g".to_string(), None);
                        cmp(got == want.b(), format!("keep {id}: crate {got}"));
                    }
                    "down" => {
                        let got = !withdraws::taken_down(&c, &law, &spec, &"c1".to_string(), None, &|_: &String| {
                            None::<ciris_kernel::moderation::LiftFacts<String, i64>>
                        })
                        .is_empty();
                        cmp(got == want.b(), format!("c1 taken down: crate {got}"));
                    }
                    "stands" => {
                        let got = q.stands(&a[1].s().to_string(), a[2].s(), &room, None);
                        cmp(got == want.b(), format!("{} stands in {}: crate {got}", a[1].s(), a[2].s()));
                    }
                    "roster" => {
                        let got = q.roster(&room).contains(a[1].s());
                        cmp(got == want.b(), format!("{} on the roster: crate {got}", a[1].s()));
                    }
                    "locked" => {
                        // the kernel's own answer (`seat.py` `room_locked`: no person holds a duty, and an agent's key holds none as a
                        // person), asked as a host asks it: nothing is worked out here from the holders
                        let got = seat::room_locked_in(&c, &law, &spec, &room, &BTreeSet::new());
                        cmp(got == want.b(), format!("the room is locked: crate {got}"));
                    }
                    k => panic!("an ask {k}"),
                }
            }
        }
    }
    JOINER_NODES.with(|m| m.borrow_mut().clear());
    report(what, cases, bad);
    assert!(cases >= 1000);
    assert_eq!(bad, 0);
}

/// A host that states no reading of an agent's consent ([`ciris_kernel::cut::CutSpec::deputy_consent`], default `None`) reads an agent's deputy act as
/// concluding nothing (no default is permissive: D5), and a person's key as a deputy never asks it. Case A03 (an agent, no seat, an act under M's edge that cites
/// its owner's grant) under `DictCut`, which states none: the act concludes nothing; under `ElectCut`, which asks the one reading: it concludes.
#[test]
fn a_host_that_states_no_consent_reads_an_agents_deputy_act_as_nothing() {
    let fx = fixture("agent_deputy.json");
    let mut law: SeatLaw = seat_law(&fx);
    law.early_close = seat::EarlyClose::Off;
    let windows = windows_of(fixture("seat.json").at("windows"));
    let table = |w: &String| windows.get(w).cloned();
    let case = fx.at("cases").arr().iter().find(|c| c.at("id").s() == "A03").expect("case A03");
    let refs: BTreeMap<String, String> =
        case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let rows = rows_with_refs(case.at("rows").arr(), &refs);
    let said = |spec: &dyn Fn(&[TRow]) -> bool| spec(&rows);
    let under_dict = said(&|rs: &[TRow]| {
        let spec = DictCut;
        let c = conclude(
            kept(rs, |_| true),
            |p| window::rule(p, &table, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
            None,
        );
        c.g.idx(&"a".to_string()).is_some_and(|i| c.concluded(i))
    });
    let under_elect = said(&|rs: &[TRow]| {
        let spec = ElectCut;
        let c = conclude(
            kept(rs, |_| true),
            |p| window::rule(p, &table, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
            None,
        );
        c.g.idx(&"a".to_string()).is_some_and(|i| c.concluded(i))
    });
    assert!(!under_dict, "a host that states no consent reading: the agent's deputy act concludes nothing");
    assert!(under_elect, "a host that asks the one reading: the act counts under its owner's grant");
}
