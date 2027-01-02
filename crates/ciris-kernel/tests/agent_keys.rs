//! An agent with several keys (`AGENT_KEYS.md`, K1 to K13), replayed from `models/causal_kernel/check_agent_keys_seat.py` and
//! `check_agent_keys_rooms.py` (fixture `agent_keys.json`). Two parts. The flat cases ask the functions of `seat` over the rows held: whose a row of an added
//! key is (`agent_counts`) and which keys count as the agent at it (`agent_keys_at_row`); each in three arrival orders of the rows. The room cases are read
//! through the seat rule as an adopter does: an added key acts in a duty seat, accepts a conferred seat, removes another agent's key, signs in a count and is a
//! deputy; each asks what a row concludes, whether a deputy's act is in force, and what a key holds.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{
    self, agent_counts, agent_first_live, agent_keys_at_row, agent_live, seat_rule, AgentCount, Obj, SeatLaw, Seats,
};
use ciris_kernel::window::{self, WindowSpec};
use common::*;
use std::collections::BTreeMap;

fn person(k: &String) -> String {
    // the model's devices: o2 is a device of o
    if k == "o2" {
        "o".to_string()
    } else {
        k.clone()
    }
}

fn orders(rows: &[TRow]) -> Vec<Vec<TRow>> {
    let mut out = vec![rows.to_vec(), rows.iter().rev().cloned().collect()];
    let mut r = rows.to_vec();
    let n = r.len() / 2;
    r.rotate_left(n);
    out.push(r);
    out
}

#[test]
fn an_agent_with_several_keys_flat() {
    let fx = fixture("agent_keys.json");
    let law: SeatLaw = seat_law(&fx);
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("flat").arr() {
        let name = case.at("name").s().to_string();
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let ask = case.at("ask").s().to_string();
        let w = case.at("want").arr();
        let want: AgentCount<String, String> = match w[0].s() {
            "agent" => AgentCount::Agent(w[1].s().to_string()),
            "no" => AgentCount::No,
            _ => AgentCount::Wait(w[1].s().to_string()),
        };
        if let Some(J::Arr(at)) = case.get("live_at") {
            let held: Vec<&TRow> = rows.iter().collect();
            for t in at {
                let want: Vec<String> = t.arr()[1].strs();
                let got = agent_live(&law, &held, &"k".to_string(), t.arr()[0].i(), &person);
                cases += 1;
                if got != want {
                    bad += 1;
                    eprintln!("{name}: agent_live at {}: {got:?}, model {want:?}", t.arr()[0].i());
                }
            }
            continue;
        }
        let keys: Vec<String> = case.at("keys").strs();
        for rs in orders(&rows) {
            let held: Vec<&TRow> = rs.iter().collect();
            let got = agent_counts(&law, &held, &ask, &person);
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("{name}: agent_counts {got:?}, model {want:?}");
            }
            for (id, w) in case.at("words").obj() {
                let row = rs.iter().find(|r| &r.id == id).expect("an add row");
                let got = seat::word_of(&law, row).filter(|w| w.2).map(|w| w.0);
                cases += 1;
                if got != w.opt_s() {
                    bad += 1;
                    eprintln!("{name}: word_of {id}: {got:?}, model {:?}", w.opt_s());
                }
            }
            if let J::Arr(live) = case.at("live") {
                let live: Vec<String> = live.iter().map(|x| x.s().to_string()).collect();
                let got = agent_live(&law, &held, &"k".to_string(), 0, &person);
                cases += 1;
                if got != live {
                    bad += 1;
                    eprintln!("{name}: agent_live {got:?}, model {live:?}");
                }
            }
            cases += 1;
            if agent_first_live(&law, &held, &"a".to_string(), &person) != case.at("first_live").b() {
                bad += 1;
                eprintln!("{name}: agent_first_live");
            }
            let got: Vec<String> =
                agent_keys_at_row(&law, &held, &"a".to_string(), &ask, &person).into_iter().collect();
            cases += 1;
            if got != keys {
                bad += 1;
                eprintln!("{name}: agent_keys_at_row {got:?}, model {keys:?}");
            }
        }
    }
    report("an agent with several keys, flat (check_agent_keys_seat.py)", cases, bad);
    assert!(cases >= 200);
    assert_eq!(bad, 0);
}

#[test]
fn an_added_key_acts_as_its_agent_in_a_room() {
    let fx = fixture("agent_keys.json");
    let mut law: SeatLaw = seat_law(&fx);
    law.early_close = seat::EarlyClose::Off;
    let windows = windows_of(fixture("seat.json").at("windows"));
    let table = |w: &String| windows.get(w).cloned();
    let _: Option<WindowSpec<i64>> = windows.get("moderation_overturn").cloned();
    let room = Obj::Row("g".to_string());
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("rooms").arr() {
        let name = case.at("name").s().to_string();
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        // the reader holds every row: an end beside a row is read (K4)
        let held: Vec<TRow> = rows
            .iter()
            .filter(|r| matches!(r.kind.as_str(), "add" | "evict" | "withdraw" | "key_end" | "offer"))
            .cloned()
            .collect();
        HELD_ENDS.with(|h| h.set(Box::leak(held.into_boxed_slice())));
        for rs in orders(&rows) {
            // a deputy's act is bound by its owner's trace consent (D5): the host states the one reading of it, as the deputy tests do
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
                let want = a[a.len() - 1].b();
                match a[0].s() {
                    "f" => {
                        let id = a[1].s().to_string();
                        let got = c.g.idx(&id).is_some_and(|i| c.concluded(i))
                            && seat::act_in_force(&c, &law, &spec, &id, None);
                        cmp(got == want, format!("{id} in force: crate {got}, model {want}"));
                    }
                    "stands" => {
                        let got = q.stands(&a[1].s().to_string(), a[2].s(), &room, None);
                        cmp(got == want, format!("{} stands in {}: crate {got}, model {want}", a[1].s(), a[2].s()));
                    }
                    k => panic!("an ask {k}"),
                }
            }
        }
    }
    HELD_ENDS.with(|h| h.set(&[]));
    report("an added key acts as its agent in a room (check_agent_keys_rooms.py)", cases, bad);
    assert!(cases >= 200);
    assert_eq!(bad, 0);
}

/// An agent's row as the audience reads it: the family `chat:general` placed at `self`, with the owner the seat reading gives ([`AudienceRow::agent_owner`]).
struct ARow {
    id: String,
    signer: String,
    owner: Option<(String, bool)>,
}

impl ciris_kernel::audience::AudienceRow for ARow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &str {
        "chat:general"
    }
    fn scope(&self) -> &str {
        "self"
    }
    fn room(&self) -> Option<&String> {
        None
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn named(&self) -> &[String] {
        &[]
    }
    fn names(&self) -> &[String] {
        &[]
    }
    fn concluded(&self) -> bool {
        true
    }
    fn agent_owner(&self) -> Option<ciris_kernel::audience::AgentOwner<'_, String>> {
        self.owner.as_ref().map(|(o, e)| ciris_kernel::audience::AgentOwner { owner: o, ended: *e })
    }
}

#[test]
fn an_agents_row_is_placed_in_its_owners_self() {
    use ciris_kernel::audience::{place, Audience, Joins, PersonsOf, Placed};
    use std::collections::BTreeSet;
    let fx = fixture("agent_keys.json");
    let law: SeatLaw = seat_law(&fx);
    // the model's persons: o and its device o2 are one person P; n is the person N
    let voice = |k: &String| match k.as_str() {
        "o" | "o2" => Some("P".to_string()),
        "n" => Some("N".to_string()),
        _ => None,
    };
    let keys = |p: &String| -> BTreeSet<String> {
        match p.as_str() {
            "P" => ["o", "o2"].iter().map(|s| s.to_string()).collect(),
            "N" => ["n"].iter().map(|s| s.to_string()).collect(),
            _ => BTreeSet::new(),
        }
    };
    let persons = PersonsOf { voice: &voice, keys: &keys };
    let roster = |_: &String| BTreeSet::new();
    let joins = Joins { history: &|_| None, at_head: &|_, _| Ok(BTreeSet::new()) };
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("owner_rows").arr() {
        let name = case.at("name").s().to_string();
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let want_owner: Option<(String, bool)> = match case.at("owner") {
            J::Arr(a) => Some((a[0].s().to_string(), a[1].b())),
            _ => None,
        };
        let want_aud: BTreeSet<String> = case.at("audience").strs().into_iter().collect();
        for rs in orders(&rows) {
            let held: Vec<&TRow> = rs.iter().collect();
            let x = "x".to_string();
            let got = seat::agent_owner_at_row(&law, &held, &x, &person);
            cases += 1;
            if got != want_owner {
                bad += 1;
                eprintln!("{name}: owner {got:?}, model {want_owner:?}");
            }
            let signer = rs.iter().find(|r| r.id == x).unwrap().signer.clone();
            let row = ARow { id: x.clone(), signer, owner: got };
            let aud = match place(&row, &roster, &persons, &joins) {
                Placed::Placed(_, Audience::Keys(k)) => k,
                other => panic!("{name}: {other:?}"),
            };
            cases += 1;
            if aud != want_aud {
                bad += 1;
                eprintln!("{name}: audience {aud:?}, model {want_aud:?}");
            }
            // which nodes still get the row: `audience::receives`, the one reading, over each node and its live owner (AGENT_KEYS.md part 4)
            let audience = Audience::Keys(aud.clone());
            for (node, want) in case.at("nodes").obj() {
                let owner = fx.at("owner_nodes").at(node).s().to_string();
                let got = ciris_kernel::audience::receives(&audience, &node.to_string(), &persons, Some(&owner));
                cases += 1;
                if got != want.b() {
                    bad += 1;
                    eprintln!("{name}: node {node} gets it: {got}, model {}", want.b());
                }
            }
        }
    }
    report("an agent's row and its owner's self (check_agent_owner_row.py)", cases, bad);
    assert!(cases >= 60);
    assert_eq!(bad, 0);
}
