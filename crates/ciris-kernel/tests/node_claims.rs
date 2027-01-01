//! Differential: a person's nodes across their devices (R1 to R3 of PERSONS_AND_DEVICES.md; CC 2.4.1.1, CC 3.2): any live
//! device claims a node for the person, ends the binding by revoking the node key, or withdraws it; a removed device's act
//! counts only where the removal has it in its past; a voice's nodes stay owned while any key of the voice lives. Against
//! `models/causal_kernel/check_node_claims.py` (fixture `node_claims.json`), each case read in three arrival orders, the rows
//! concluded with the device links the reader holds (`seat::Links`), as an adapter reads them.

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{live_binding_at, live_owner, nodes_of, seat_rule, Links, SeatLaw};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// [`DictCut`] with links: an adapter's wrapper, which stores the links it is given for as long as it lives.
struct Linked<'a> {
    links: Option<&'a Links<'a, TRow>>,
}

impl CutSpec<TRow> for Linked<'_> {
    type Slot = J;
    type Say = J;
    common::elect_hooks!();
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn landing_stands(&self, c: &Concluded<'_, TRow>, law: &SeatLaw, l: usize, counts: &dyn Fn(usize) -> bool) -> bool {
        DictCut.landing_stands(c, law, l, counts)
    }
    fn family_lone_stands(
        &self,
        c: &Concluded<'_, TRow>,
        law: &SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::LoneMemo<String>,
        counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        DictCut.family_lone_stands(c, law, l, memo, counts)
    }
    fn links(&self) -> Option<&Links<'_, TRow>> {
        self.links
    }
}

fn opt(x: Option<String>) -> J {
    x.map_or(J::Null, J::Str)
}

#[test]
fn a_persons_nodes_across_their_devices() {
    let fx = fixture("node_claims.json");
    let law = law_of(fx.at("law"));
    let node = "nd".to_string();
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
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
            let none = Linked { links: None };
            let first = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &none, &|_| true), None);
            let links = Links::of(&first);
            let spec = Linked { links: Some(&links) };
            let c =
                conclude(kept(&rs, |_| true), |p| links.rule(p, true, |p| seat_rule(p, &law, &spec, &|_| true)), None);
            let owner = match case.at("t") {
                t if t.is_null() => live_owner(&c, &law, &spec, &node),
                t => live_binding_at(&c, &law, &spec, &node, &t.i()).map(|x| x.0),
            };
            let nodes: Vec<String> = nodes_of(&c, &law, &spec, &"p1".to_string()).into_iter().collect();
            let got = match case.at("kind").s() {
                "owner" => opt(owner),
                "nodes" => J::Arr(nodes.into_iter().map(J::Str).collect()),
                "owner_nodes" => J::Arr(vec![opt(owner), J::Arr(nodes.into_iter().map(J::Str).collect())]),
                _ => {
                    let w = c.g.idx(&"w".to_string()).is_some_and(|i| c.concluded(i));
                    J::Arr(vec![J::Bool(w), opt(owner)])
                }
            };
            cases += 1;
            if &got != case.at("want") {
                bad += 1;
                eprintln!("  {} (order {order}): got {got:?}, want {:?}", case.at("name").s(), case.at("want"));
            }
        }
    }
    report("a person's nodes across their devices (check_node_claims.py)", cases, bad);
    assert!(cases > 200);
    assert_eq!(bad, 0);
}
