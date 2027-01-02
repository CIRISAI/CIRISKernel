//! What a node hands and takes on the key plane (`ciris_kernel::key_plane`), held to `models/causal_kernel/check_key_plane.py` (fixture
//! `key_plane.json`): each case of the model is replayed through the crate function that answers it, with the same facts, and the answers are
//! compared. The facts a host reads (the owner of a node, the person of a key, a row's placement, whether a bundle counts, the owed list) come
//! from the case.
#![allow(clippy::type_complexity)]

use crate::common::{fixture, report, J};
use ciris_kernel::audience::{Audience, AudienceRow, PersonsOf, Placed, Placement, Refusal};
use ciris_kernel::key_plane::*;
use ciris_kernel::Wait;
use std::collections::{BTreeMap, BTreeSet};

struct TRow {
    id: String,
    family: String,
    signer: String,
    named: Vec<String>,
}

impl AudienceRow for TRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &str {
        &self.family
    }
    fn scope(&self) -> &str {
        "federation"
    }
    fn room(&self) -> Option<&String> {
        None
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn named(&self) -> &[String] {
        &self.named
    }
    fn names(&self) -> &[String] {
        &[]
    }
    fn concluded(&self) -> bool {
        true
    }
}

fn trow(j: &J) -> TRow {
    TRow {
        id: j.at("id").s().to_string(),
        family: j.at("family").s().to_string(),
        signer: j.at("signer").s().to_string(),
        named: j.at("named").strs(),
    }
}

fn st(s: &str) -> J {
    J::Str(s.to_string())
}

fn list(v: &[&str]) -> J {
    J::Arr(v.iter().map(|s| st(s)).collect())
}

fn strs(v: impl IntoIterator<Item = String>) -> J {
    J::Arr(v.into_iter().map(J::Str).collect())
}

fn refusal(token: &str) -> Refusal {
    [
        Refusal::FamilyUnknown,
        Refusal::ScopeUnknown,
        Refusal::PlacementNotAllowed,
        Refusal::NamedOutsideAudience,
        Refusal::NoRoom,
        Refusal::FamilyAmbiguous,
    ]
    .into_iter()
    .find(|r| r.as_str() == token)
    .unwrap_or_else(|| panic!("a refusal {token}"))
}

/// A placement as the model states it.
fn placed_of(j: &J) -> Placed<String, String> {
    let a = j.arr();
    match a[0].s() {
        "everyone" => Placed::Placed(Placement::Commons, Audience::Everyone),
        "keys" => match &a[1] {
            J::Arr(_) => Placed::Placed(Placement::Addressed, Audience::Keys(a[1].str_set())),
            k => Placed::Placed(
                match k.s() {
                    "self" => Placement::SelfCollective,
                    "family" => Placement::TargetedFamily,
                    "room" => Placement::TargetedRoom,
                    x => panic!("a placement {x}"),
                },
                Audience::Keys(BTreeSet::new()),
            ),
        },
        "wait" => Placed::Wait(Wait(a[1].s().to_string())),
        "wait_bundle" => Placed::WaitBundle,
        "undecided" => Placed::Undecided("undecided"),
        "refused" => Placed::Refused(refusal(a[1].s())),
        "unplaced" => {
            if a[1].s() == "undecided" {
                Placed::Undecided("undecided")
            } else {
                Placed::Refused(refusal(a[1].s()))
            }
        }
        x => panic!("a placement {x}"),
    }
}

fn holds_of(j: Option<&J>) -> PeerHolds<String> {
    match j {
        Some(h) if !h.is_null() => PeerHolds::Keys(h.str_set()),
        _ => PeerHolds::Unknown,
    }
}

fn req_of(j: &J) -> Required<String> {
    Required {
        people: j.at("people").str_set(),
        keys: j.at("keys").str_set(),
        nodes: j.get("nodes").map(|n| n.str_set()).unwrap_or_default(),
        holds: holds_of(j.get("holds")),
    }
}

fn req_j(r: &Required<String>) -> J {
    J::Obj(BTreeMap::from([
        ("people".to_string(), strs(r.people.iter().cloned())),
        ("keys".to_string(), strs(r.keys.iter().cloned())),
        ("nodes".to_string(), strs(r.nodes.iter().cloned())),
        (
            "holds".to_string(),
            match &r.holds {
                PeerHolds::Unknown => J::Null,
                PeerHolds::Keys(k) => strs(k.iter().cloned()),
            },
        ),
    ]))
}

fn peer_of(j: &J) -> Peer {
    match j.s() {
        "serve_seat" => Peer::ServeSeat,
        "peer" => Peer::Other,
        x => panic!("a peer {x}"),
    }
}

fn unasked_j(u: Unasked<String>) -> J {
    match u {
        Unasked::Moves(b) => list(&["moves", b.as_str()]),
        Unasked::NotRequired => list(&["not_required"]),
        Unasked::ByAudience(Why::OffPlane) => list(&["by_audience", "off_plane"]),
        Unasked::ByAudience(Why::Audience) => list(&["by_audience", "audience"]),
        Unasked::Wait(Wait(i)) => J::Arr(vec![st("wait"), J::Str(i)]),
        Unasked::WaitBundle => list(&["wait_bundle"]),
        Unasked::Unplaced(w) => list(&["unplaced", w]),
        _ => panic!("an answer this test does not know"),
    }
}

fn map_of(j: &J, k: &str, key: &str) -> Option<J> {
    j.get(k).and_then(|m| m.get(key)).cloned()
}

fn answer(f: &str, a: &[J]) -> J {
    match f {
        "required_identities" => {
            let node = a[0].s().to_string();
            let w = &a[1];
            let owner = |n: &String| map_of(w, "owner", n).and_then(|o| o.opt_s());
            let voice = |k: &String| map_of(w, "person", k).and_then(|o| o.opt_s());
            let keys = |p: &String| map_of(w, "keys", p).map(|x| x.str_set()).unwrap_or_default();
            let nodes = |p: &String| map_of(w, "nodes", p).map(|x| x.str_set()).unwrap_or_default();
            let person = PersonsOf { voice: &voice, keys: &keys };
            let s = SeatReadings { owner_of: &owner, person: &person, nodes_of: &nodes };
            req_j(&required_identities(&node, &s, holds_of(w.get("holds"))))
        }
        "required_row" => J::Bool(required_row(&trow(&a[0]), &req_of(&a[1]))),
        "moves_unasked" => {
            unasked_j(moves_unasked(&trow(&a[0]), &placed_of(&a[1]), peer_of(&a[2]), &req_of(&a[3]), a[4].b()))
        }
        "signer_joins" => strs(signer_joins(&trow(&a[0]), &req_of(&a[1]))),
        "moved_closure" => {
            let rows: Vec<TRow> = a[0].arr().iter().map(trow).collect();
            let placed = |r: &TRow| placed_of(a[1].at(&r.id));
            let asked_ids = a[4].str_set();
            let asked = |i: &String| asked_ids.contains(i);
            let (moved, req) = moved_closure(&rows, &placed, peer_of(&a[2]), &req_of(&a[3]), &asked);
            J::Arr(vec![strs(moved), req_j(&req)])
        }
        "first_frame" => {
            let families: Vec<String> =
                a[0].arr().iter().map(|h| h.get("family").map(|f| f.s().to_string()).unwrap_or_default()).collect();
            let held: Vec<Held<'_, String>> = a[0]
                .arr()
                .iter()
                .zip(families.iter())
                .map(|(h, fam)| match h.at("kind").s() {
                    "bundle" => Held::Bundle {
                        id: h.at("id").s().to_string(),
                        counts: h.at("counts").b(),
                        prev: h.at("prev").strs(),
                        cites: h
                            .at("cites")
                            .arr()
                            .iter()
                            .map(|c| Cite {
                                id: c.at("id").s().to_string(),
                                shape: match c.at("shape").s() {
                                    "record" => CiteShape::Record,
                                    "binding" => CiteShape::Binding,
                                    "other" => CiteShape::Other,
                                    x => panic!("a shape {x}"),
                                },
                            })
                            .collect(),
                    },
                    "row" => Held::Row { id: h.at("id").s().to_string(), family: fam, names: h.at("names").strs() },
                    x => panic!("a held {x}"),
                })
                .collect();
            let fr = first_frame(&held);
            J::Obj(BTreeMap::from([
                (
                    "items".to_string(),
                    J::Arr(
                        fr.items
                            .iter()
                            .map(|h| J::Arr(vec![J::Str(h.id.clone()), st(h.kind.as_str()), J::Int(h.rank as i64)]))
                            .collect(),
                    ),
                ),
                (
                    "left_out".to_string(),
                    J::Arr(fr.left_out.iter().map(|(i, w)| J::Arr(vec![J::Str(i.clone()), st(w.as_str())])).collect()),
                ),
            ]))
        }
        "lists_missing" => {
            let ps: Vec<PersonList<String, String>> = a[0]
                .arr()
                .iter()
                .map(|p| PersonList {
                    person: p.at("person").s().to_string(),
                    claim: p.at("claim").b(),
                    owed: p.at("owed").str_set(),
                    named: p.at("named").str_set(),
                    held: p.at("held").str_set(),
                    key_wait: p.at("key_wait").str_set(),
                })
                .collect();
            J::Arr(
                lists_missing(&ps)
                    .into_iter()
                    .map(|m| {
                        J::Obj(BTreeMap::from([
                            ("person".to_string(), J::Str(m.person)),
                            ("lacks".to_string(), strs(m.lacks)),
                            ("waiting".to_string(), strs(m.waiting)),
                        ]))
                    })
                    .collect(),
            )
        }
        "wants_disclosure_set" => {
            let f = &a[0];
            let placed = placed_of(f.at("placed"));
            let withdrawal = match f.at("withdrawal") {
                J::Str(s) if s == "admitted" => Ok(true),
                J::Str(_) => Ok(false),
                w => Err(Wait(w.arr()[1].s().to_string())),
            };
            let facts = SetFacts {
                blind: f.at("blind").b(),
                holds_set: f.at("holds_set").b(),
                withdrawal,
                tombstone: f.at("tombstone").b(),
                placed: &placed,
                receives: f.at("receives").b(),
                notice: f.get("notice").is_some_and(|b| b.b()),
                granted: f.get("granted").is_some_and(|b| b.b()),
                set_bytes: f.get("set_bytes").filter(|b| !b.is_null()).map(|b| b.i() as u64),
            };
            match wants_disclosure_set(&facts) {
                SetWant::Wants => list(&["wants"]),
                SetWant::NotBlind => list(&["not_blind"]),
                SetWant::HasSet => list(&["has_set"]),
                SetWant::Withdrawn => list(&["withdrawn"]),
                SetWant::Tombstoned => list(&["tombstoned"]),
                SetWant::Noticed => list(&["noticed"]),
                SetWant::Custody => list(&["custody"]),
                SetWant::SelfOrFamily => list(&["self_or_family"]),
                SetWant::NotAudience => list(&["not_audience"]),
                SetWant::Wait(Wait(i)) => J::Arr(vec![st("wait"), J::Str(i)]),
                SetWant::WaitBundle => list(&["wait_bundle"]),
                SetWant::Unplaced(w) => list(&["unplaced", w]),
                _ => panic!("an answer this test does not know"),
            }
        }
        x => panic!("a function {x}"),
    }
}

#[test]
fn what_a_node_hands_and_takes_on_the_key_plane() {
    let fx = fixture("key_plane.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for c in fx.at("cases").arr() {
        n += 1;
        let f = c.at("fn").s();
        let got = answer(f, c.at("args").arr());
        let want = c.at("want");
        if &got != want {
            bad += 1;
            eprintln!("{} ({f}): got {got:?}, want {want:?}", c.at("name").s());
        }
    }
    report("what a node hands and takes on the key plane (check_key_plane.py)", n, bad);
    assert_eq!(bad, 0);
}

/// The words of the answers are the model's, and no refusal token is served (a wait is not a refusal).
#[test]
fn the_words() {
    assert_eq!(Basis::ServeSeat.as_str(), "serve_seat");
    assert_eq!(Basis::Revocation.as_str(), "revocation");
    assert_eq!(Basis::Asked.as_str(), "asked");
    assert_eq!(Basis::Required.as_str(), "required");
    assert_eq!(Kind::Halt.as_str(), "halt");
    assert_eq!(LeftOut::Uncounted.as_str(), "uncounted");
    assert!(on_key_plane("key:record") && on_key_plane("identity:occurrence") && on_key_plane("key:revocation"));
    assert!(on_key_plane("identity:occurrence_revocation") && on_key_plane("key:record:v1"));
    assert!(
        !on_key_plane("ownership:owner:node:v1")
            && !on_key_plane("identity:canonical_binding")
            && !on_key_plane("chat:msg")
    );
    assert!(!on_key_plane("key:") && !on_key_plane("key") && !on_key_plane("key:other"));
    assert!(is_revocation("key:revocation") && !is_revocation("key:record"));
}

/// Every arrival order of the rows gives one answer (a wider sweep than the scene file's own orders).
#[test]
fn every_arrival_order() {
    let row = |i: &str, fam: &str, s: &str, n: &[&str]| TRow {
        id: i.to_string(),
        family: fam.to_string(),
        signer: s.to_string(),
        named: n.iter().map(|x| x.to_string()).collect(),
    };
    let rows = vec![
        row("r1", "identity:occurrence", "a", &["n1"]),
        row("r2", "key:record", "a", &["a"]),
        row("r3", "key:record", "b", &["a"]),
        row("r4", "key:record", "b", &["b"]),
        row("r5", "key:record", "c", &["c"]),
    ];
    let req = Required {
        nodes: BTreeSet::new(),
        people: BTreeSet::new(),
        keys: BTreeSet::from(["n1".to_string()]),
        holds: PeerHolds::Keys(BTreeSet::new()),
    };
    let placed = |_: &TRow| Placed::Placed(Placement::Commons, Audience::Everyone);
    let asked = |_: &String| false;
    let base = moved_closure(&rows, &placed, Peer::Other, &req, &asked);
    assert_eq!(base.0.len(), 4);
    for o in crate::common::orders(&rows.iter().map(|r| r.id.clone()).collect::<Vec<_>>()) {
        let v: Vec<TRow> = o.iter().map(|i| trow_of(&rows, i)).collect();
        assert_eq!(moved_closure(&v, &placed, Peer::Other, &req, &asked), base);
    }
}

fn trow_of(rows: &[TRow], id: &str) -> TRow {
    let r = rows.iter().find(|r| r.id == id).unwrap();
    TRow { id: r.id.clone(), family: r.family.clone(), signer: r.signer.clone(), named: r.named.clone() }
}
