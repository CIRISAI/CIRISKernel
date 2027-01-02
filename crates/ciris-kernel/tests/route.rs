//! Differential: the route row in force for a node key, against `models/causal_kernel/route_row.py` (fixture
//! `route_row.json`, its case table) and every history of up to three rows `check_route_row.py` builds (fixture
//! `route_row_worlds.json`): the answer, with the rows listed as given, reversed and in each order the fixture
//! gives; then a pinned seat and an ended key over every history, an eviction presented as it was before 0.5.6 (a
//! withdrawal of each binding it reaches), and what a past that cannot tell does.

use crate::common;
use ciris_kernel::route::{
    candidates, ever_bound, in_force, in_force_at, linked_bound, may_try, Answer, Candidate, KeyState, Kind, Pin,
    RouteRow,
};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum K {
    Route,
    Supersedes,
    Withdraws,
    Evicts,
    Rebind,
    OwnerBinding,
    Other,
}

#[derive(Clone, Debug)]
struct RRow {
    id: String,
    kind: K,
    signer: String,
    of: Option<String>,
    target: Option<String>,
    names: Vec<String>,
    expired: bool,
    concludes: bool,
    voices: Vec<String>,
    waits: Option<String>,
    pair: bool,
    identity: Option<String>,
    self_scoped: bool,
    place: Option<String>,
    dest: Option<String>,
    beside: Vec<String>,
    at: Option<i64>,
}

impl RouteRow for RRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn voices(&self) -> &[String] {
        &self.voices
    }
    fn of(&self) -> Option<&String> {
        self.of.as_ref()
    }
    fn kind(&self) -> Kind<&String> {
        let t = || self.target.as_ref().expect("a target");
        match self.kind {
            K::Route => Kind::Route,
            K::Supersedes => Kind::Supersedes(t()),
            K::Withdraws => Kind::Withdraws(t()),
            K::Evicts => Kind::Evicts,
            K::Rebind => Kind::Rebind,
            K::OwnerBinding => Kind::OwnerBinding,
            K::Other => Kind::Other,
        }
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn expired(&self) -> bool {
        self.expired
    }
    fn waits(&self) -> Option<&String> {
        self.waits.as_ref()
    }
    fn genesis_pair(&self) -> bool {
        self.pair
    }
    fn identity(&self) -> Option<&String> {
        self.identity.as_ref()
    }
    fn concludes(&self) -> bool {
        self.concludes
    }
    fn self_scoped(&self) -> bool {
        self.self_scoped
    }
    fn placement(&self) -> Option<&str> {
        self.place.as_deref()
    }
    fn destination(&self) -> Option<&str> {
        self.dest.as_deref()
    }
    fn beside(&self) -> &[String] {
        &self.beside
    }
    fn stated_at(&self) -> Option<i64> {
        self.at
    }
}

fn row(j: &J) -> RRow {
    RRow {
        id: j.at("id").s().to_string(),
        kind: match j.at("kind").s() {
            "route" => K::Route,
            "supersedes" => K::Supersedes,
            "withdraws" => K::Withdraws,
            "evicts" => K::Evicts,
            "rebind" => K::Rebind,
            "owner_binding" => K::OwnerBinding,
            "other" => K::Other,
            k => panic!("kind {k}"),
        },
        signer: j.at("signer").s().to_string(),
        of: j.at("of").opt_s(),
        target: j.at("target").opt_s(),
        names: j.at("names").strs(),
        expired: j.at("expired").b(),
        concludes: j.at("concludes").b(),
        voices: j.at("voices").strs(),
        waits: j.get("waits").and_then(|v| v.opt_s()),
        pair: j.get("pair").is_some_and(|v| v.b()),
        identity: j.get("identity").and_then(|v| v.opt_s()),
        self_scoped: j.get("self_scoped").is_some_and(|v| v.b()),
        place: j.get("place").and_then(|v| v.opt_s()),
        dest: j.get("dest").and_then(|v| v.opt_s()),
        beside: j.get("beside").map(|v| v.strs()).unwrap_or_default(),
        at: j.get("at").filter(|v| !matches!(v, J::Null)).map(|v| v.i()),
    }
}

/// The causal past by what the held rows name. `hidden` is a row the caller does not hold: a walk that reaches it
/// cannot tell, and says which row it needs.
fn in_past(by: &BTreeMap<&str, &RRow>, hidden: Option<&str>, a: &str, b: &str) -> Result<bool, String> {
    let (mut todo, mut seen, mut need) = (vec![b], BTreeSet::new(), None);
    while let Some(x) = todo.pop() {
        if Some(x) == hidden {
            need = Some(x.to_string());
            continue;
        }
        let Some(r) = by.get(x) else { continue };
        for n in &r.names {
            if n == a {
                return Ok(true);
            }
            if seen.insert(n.as_str()) {
                todo.push(n.as_str());
            }
        }
    }
    need.map_or(Ok(false), Err)
}

fn run(rows: &[&RRow], key: KeyState, pinned: Option<Pin<&String>>, hidden: Option<&str>) -> Answer<String> {
    let by: BTreeMap<&str, &RRow> = rows.iter().map(|r| (r.id.as_str(), *r)).collect();
    in_force(rows, &"N".to_string(), key, pinned, &|a: &String, b: &String| in_past(&by, hidden, a, b))
}

/// An answer as the fixture writes it: its kind and its ids.
fn enc(a: &Answer<String>) -> (String, Vec<String>) {
    let ids = match a {
        Answer::InForce(i) | Answer::Pinned(i) | Answer::Undecided(i) => vec![i.clone()],
        Answer::Contested(s) => s.iter().cloned().collect(),
        Answer::None => vec![],
    };
    (a.as_str().to_string(), ids)
}

fn state(s: &str) -> KeyState {
    match s {
        "live" => KeyState::Live,
        "lapsed" => KeyState::Lapsed,
        "revoked" => KeyState::Revoked,
        k => panic!("key state {k}"),
    }
}

fn want(j: &J) -> (String, Vec<String>) {
    (j.at("kind").s().to_string(), j.at("ids").strs())
}

fn worlds(fx: &J) -> Vec<(Vec<RRow>, &J)> {
    fx.at("worlds").arr().iter().map(|w| (w.at("rows").arr().iter().map(row).collect(), w)).collect()
}

#[test]
fn case_table() {
    let fx = fixture("route_row.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        assert_eq!(c.at("key").s(), "N");
        let rows: Vec<RRow> = c.at("rows").arr().iter().map(row).collect();
        let by: BTreeMap<&str, &RRow> = rows.iter().map(|r| (r.id.as_str(), r)).collect();
        let key = state(c.at("key_state").s());
        let pinned = c.at("pinned").opt_s();
        let rebind = c.get("pin_kind").is_some_and(|k| k.s() == "rebind");
        fn pin(rebind: bool, p: &String) -> Pin<&String> {
            if rebind {
                Pin::Rebind(p)
            } else {
                Pin::Cited(p)
            }
        }
        let w = want(c.at("answer"));
        let mut lists: Vec<Vec<&RRow>> = vec![rows.iter().collect(), rows.iter().rev().collect()];
        for o in c.at("orders").arr() {
            lists.push(o.strs().iter().map(|i| by[i.as_str()]).collect());
        }
        for list in lists {
            n += 1;
            let got = enc(&run(&list, key, pinned.as_ref().map(|p| pin(rebind, p)), None));
            if got != w {
                bad += 1;
                eprintln!("{}: got {got:?}, want {w:?}", c.at("name").s());
            }
        }
    }
    report("the route row in force (route_row.py case table)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn histories() {
    let fx = fixture("route_row_worlds.json");
    let (mut n, mut bad) = (0, 0);
    for (rows, w) in worlds(&fx) {
        let want = want(w.at("answer"));
        for list in [rows.iter().collect::<Vec<_>>(), rows.iter().rev().collect()] {
            n += 1;
            let got = enc(&run(&list, KeyState::Live, None, None));
            if got != want {
                bad += 1;
                if bad <= 5 {
                    eprintln!("got {got:?}, want {want:?}, rows {rows:?}");
                }
            }
        }
    }
    report("the route row in force, histories built row by row (check_route_row.py)", n, bad);
    assert_eq!(bad, 0);
}

/// A pinned seat's binding is the bundle's row whatever else is held, a lapsed key's rows lapse, and a revoked key
/// has no route, pinned or not (Q7, ruled 2026-11-30): over every history, with each binding of a row pinned under
/// each key state, and with the key lapsed and revoked unpinned.
#[test]
fn a_pinned_seat_and_an_ended_key() {
    let fx = fixture("route_row_worlds.json");
    let (mut n, mut bad) = (0, 0);
    for (rows, _) in worlds(&fx) {
        let list: Vec<&RRow> = rows.iter().collect();
        for st in [KeyState::Lapsed, KeyState::Revoked] {
            n += 1;
            if run(&list, st, None, None) != Answer::None {
                bad += 1;
            }
        }
        for p in rows.iter().filter(|r| matches!(r.kind, K::Route | K::Supersedes)) {
            let binds = p.voices.iter().any(|k| k.as_str() == "N") && p.of.as_deref() == Some("N");
            for st in [KeyState::Live, KeyState::Lapsed, KeyState::Revoked] {
                n += 1;
                let got = run(&list, st, Some(Pin::Cited(&p.id)), None);
                let want = if binds && st != KeyState::Revoked { Answer::Pinned(p.id.clone()) } else { Answer::None };
                if got != want {
                    bad += 1;
                    eprintln!("pinned {}: got {got:?}, want {want:?}, rows {rows:?}", p.id);
                }
            }
        }
        // the bundle's row not held: wait for it
        n += 1;
        if run(&list, KeyState::Live, Some(Pin::Cited(&"Z".to_string())), None) != Answer::Undecided("Z".to_string()) {
            bad += 1;
        }
    }
    report("the route row in force, a pinned seat and an ended key (check_route_row.py histories)", n, bad);
    assert_eq!(bad, 0);
}

/// A past that cannot tell gives no wrong bit: with any one row of a history not held and the past unable to tell
/// through it, the answer is undecided naming that row, or the answer over the rows held.
#[test]
fn a_past_that_cannot_tell() {
    let fx = fixture("route_row_worlds.json");
    let (mut n, mut bad, mut undecided) = (0, 0, 0);
    for (rows, _) in worlds(&fx) {
        for h in &rows {
            let held: Vec<&RRow> = rows.iter().filter(|r| r.id != h.id).collect();
            let (dark, plain) = (run(&held, KeyState::Live, None, Some(&h.id)), run(&held, KeyState::Live, None, None));
            n += 1;
            if matches!(&dark, Answer::Undecided(i) if *i == h.id) {
                undecided += 1;
            } else if dark != plain {
                bad += 1;
                eprintln!("without {}: {dark:?}, held: {plain:?}", h.id);
            }
        }
    }
    assert!(undecided > 0, "no history was undecided");
    report("the route row in force, one row not held (undecided, never a wrong bit)", n, bad);
    assert_eq!(bad, 0);
}

/// A chain r1 to r5, each superseding the one before, held in part (`check_route_row.py` `GAPS`): the newest row and the one it names are enough;
/// a reader that still holds an older row and not the rows between is undecided.
#[test]
fn a_chain_held_in_part() {
    let chain: Vec<RRow> = (1..=5)
        .map(|i| RRow {
            id: format!("r{i}"),
            kind: if i == 1 { K::Route } else { K::Supersedes },
            signer: "N".to_string(),
            of: Some("N".to_string()),
            target: (i > 1).then(|| format!("r{}", i - 1)),
            names: if i > 1 { vec![format!("r{}", i - 1)] } else { vec![] },
            expired: false,
            concludes: false,
            voices: vec!["N".to_string()],
            waits: None,
            pair: false,
            identity: None,
            self_scoped: false,
            place: None,
            dest: None,
            beside: Vec::new(),
            at: None,
        })
        .collect();
    let force = |i: &str| Answer::InForce(i.to_string());
    let fetch = |i: &str| Answer::Undecided(i.to_string());
    let mut n = 0;
    for (ids, want) in [
        (vec![5], force("r5")),
        (vec![4, 5], force("r5")),
        (vec![3, 4, 5], force("r5")),
        (vec![1, 5], fetch("r4")),
        (vec![1, 4, 5], fetch("r3")),
        (vec![1, 2, 3, 4, 5], force("r5")),
    ] {
        let mut held: Vec<&RRow> = ids.iter().map(|&i: &usize| &chain[i - 1]).collect();
        let by: BTreeMap<&str, &RRow> = held.iter().map(|r| (r.id.as_str(), *r)).collect();
        let past = |a: &String, b: &String| -> Result<bool, String> {
            let (mut todo, mut need) = (vec![b.clone()], None);
            while let Some(x) = todo.pop() {
                let Some(r) = by.get(x.as_str()) else {
                    need = need.or(Some(x));
                    continue;
                };
                if r.names.contains(a) {
                    return Ok(true);
                }
                todo.extend(r.names.iter().cloned());
            }
            need.map_or(Ok(false), Err)
        };
        for _ in 0..2 {
            held.reverse();
            n += 1;
            assert_eq!(in_force(&held, &"N".to_string(), KeyState::Live, None, &past), want, "held {ids:?}");
        }
    }
    report("the route row in force, a chain held in part (check_route_row.py GAPS)", n, 0);
}

/// The presentation before 0.5.6 gives the same answer: over every history holding an eviction that is read
/// without a wait, the eviction presented as another row, with a withdrawal said to conclude of each binding of N it
/// reaches (one without the eviction in its past; every one under the pair's identity or none stated, for the genesis
/// pair evicted by another key) where it is N's and concluded or N's own, gives the fixture's answer.
#[test]
fn an_eviction_presented_as_withdrawals() {
    let fx = fixture("route_row_worlds.json");
    let (mut n, mut bad) = (0, 0);
    for (rows, w) in worlds(&fx) {
        let Some(e) = rows.iter().find(|r| r.kind == K::Evicts && r.waits.is_none()) else { continue };
        let by: BTreeMap<&str, &RRow> = rows.iter().map(|r| (r.id.as_str(), r)).collect();
        let mut derived: Vec<RRow> = rows.iter().filter(|r| r.id != e.id).cloned().collect();
        derived.push(RRow { kind: K::Other, of: None, ..e.clone() });
        if e.of.as_deref() == Some("N") && (e.concludes || e.signer == "N") {
            for b in rows.iter().filter(|r| {
                matches!(r.kind, K::Route | K::Supersedes)
                    && r.of.as_deref() == Some("N")
                    && r.voices.iter().any(|k| k.as_str() == "N")
            }) {
                // the genesis pair evicted by another key reaches every binding under its identity (the key's, or
                // not stated), later ones included; one under another identity by the ordinary rule
                let fin = e.pair && e.signer != "N" && b.identity.as_deref().is_none_or(|i| i == "N");
                if fin || !in_past(&by, None, &e.id, &b.id).expect("held") {
                    derived.push(RRow {
                        id: format!("w{}", b.id),
                        kind: K::Withdraws,
                        signer: "X".to_string(),
                        of: None,
                        target: Some(b.id.clone()),
                        names: vec![b.id.clone()],
                        expired: false,
                        concludes: true,
                        voices: vec!["X".to_string()],
                        waits: None,
                        pair: false,
                        identity: None,
                        self_scoped: false,
                        place: None,
                        dest: None,
                        beside: Vec::new(),
                        at: None,
                    });
                }
            }
        }
        n += 1;
        let list: Vec<&RRow> = derived.iter().collect();
        let got = enc(&run(&list, KeyState::Live, None, None));
        let want = want(w.at("answer"));
        if got != want {
            bad += 1;
            eprintln!("derived {got:?}, want {want:?}, rows {rows:?}");
        }
    }
    assert!(n > 0, "no history holds an eviction");
    report("the route row in force, an eviction presented as withdrawals (check_route_row.py histories)", n, bad);
    assert_eq!(bad, 0);
}

/// A key ever bound (CC 5.4.6 item 1, ruled 2026-12-13): any binding of the key at a scope that is not `self`, ended or
/// not (`route_row.py` EVER, the fixture's `ever_bound`), in the rows as given and reversed.
#[test]
fn a_key_ever_bound() {
    let fx = fixture("route_row.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("ever_bound").arr() {
        let key = c.at("key").s().to_string();
        let rows: Vec<RRow> = c.at("rows").arr().iter().map(row).collect();
        let want = c.at("answer").b();
        for list in [rows.iter().collect::<Vec<_>>(), rows.iter().rev().collect()] {
            n += 1;
            if ever_bound(&list, &key) != want {
                bad += 1;
                eprintln!("{}: want {want}", c.at("name").s());
            }
        }
    }
    report("a key ever bound (route_row.py EVER)", n, bad);
    assert!(n > 0);
    assert_eq!(bad, 0);
}

/// A key linked to a key ever bound (CC 5.4.6 item 1, ruled 2026-12-13): the closure from the key under the links the
/// fixture gives, each key once, followed to its end (`route_row.py` LINKED, the fixture's `linked_bound`).
#[test]
fn a_key_linked_to_a_bound_key() {
    let fx = fixture("route_row.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("linked_bound").arr() {
        let key = c.at("key").s().to_string();
        let rows: Vec<RRow> = c.at("rows").arr().iter().map(row).collect();
        let links: BTreeMap<String, BTreeSet<String>> =
            c.at("links").obj().iter().map(|(k, v)| (k.clone(), v.strs().into_iter().collect())).collect();
        let step = |k: &String| links.get(k).cloned().unwrap_or_default();
        let want = c.at("answer").b();
        for list in [rows.iter().collect::<Vec<_>>(), rows.iter().rev().collect()] {
            n += 1;
            if linked_bound(&list, &key, &step) != want {
                bad += 1;
                eprintln!("{}: want {want}", c.at("name").s());
            }
        }
    }
    report("a key linked to a bound key (route_row.py LINKED)", n, bad);
    assert!(n > 0);
    assert_eq!(bad, 0);
}

// ---- which route, placement by placement, and what a reader dials (CC 3.3.6.2; `route_place.json`) -------------------------------------------------------------

type Cand = (String, Vec<String>, Vec<String>, Option<i64>);
type Placed = (Vec<(String, Vec<String>)>, Vec<Cand>, Vec<Cand>);

fn cands(c: &[Candidate<String, String>]) -> Vec<Cand> {
    c.iter().map(|x| (x.destination.clone(), x.beside.iter().cloned().collect(), x.rows.clone(), x.at)).collect()
}

fn want_cands(j: &J) -> Vec<Cand> {
    j.arr()
        .iter()
        .map(|x| {
            (
                x.at("dest").s().to_string(),
                x.at("beside").strs(),
                x.at("ids").strs(),
                x.get("at").filter(|v| !matches!(v, J::Null)).map(|v| v.i()),
            )
        })
        .collect()
}

/// Every reading of one held set: the route at each placement, the candidates and what may be tried.
fn placed(rows: &[&RRow], key: KeyState, pinned: Option<Pin<&String>>, places: &[&str]) -> Placed {
    let n = "N".to_string();
    let none = |_: &String, _: &String| Ok(false);
    let at = places.iter().map(|p| enc(&in_force_at(rows, &n, key, p))).collect();
    (at, cands(&candidates(rows, &n, key, pinned, &none)), cands(&may_try(rows, &n, key, pinned, &none)))
}

#[test]
fn a_route_is_read_placement_by_placement() {
    let fx = fixture("route_place.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let rows: Vec<RRow> = c.at("rows").arr().iter().map(row).collect();
        let key = state(c.at("key_state").s());
        let pinned = c.at("pinned").opt_s();
        let places: Vec<&str> = c.at("places").obj().keys().map(|k| k.as_str()).collect();
        let want_at: Vec<(String, Vec<String>)> = places.iter().map(|p| want(c.at("places").at(p))).collect();
        let mut lists: Vec<Vec<&RRow>> = vec![rows.iter().collect(), rows.iter().rev().collect()];
        let mut rot: Vec<&RRow> = rows.iter().collect();
        rot.rotate_left(rows.len() / 2);
        lists.push(rot);
        for list in lists {
            n += 1;
            let (at, cd, mt) = placed(&list, key, pinned.as_ref().map(Pin::Cited), &places);
            if at != want_at || cd != want_cands(c.at("candidates")) || mt != want_cands(c.at("may_try")) {
                bad += 1;
                eprintln!("{}: at {at:?} (model {want_at:?}), candidates {cd:?}, may try {mt:?}", c.at("name").s());
            }
        }
    }
    report("a route, placement by placement (check_route_place.py cases)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn every_small_world_is_read_placement_by_placement() {
    let fx = fixture("route_place.json");
    let (mut n, mut bad) = (0, 0);
    for w in fx.at("worlds").arr() {
        let rows: Vec<RRow> = w.at("rows").arr().iter().map(row).collect();
        for s in w.at("sets").arr() {
            let held: Vec<String> = s.at("held").strs();
            let list: Vec<&RRow> = rows.iter().filter(|r| held.contains(&r.id)).collect();
            let rev: Vec<&RRow> = list.iter().rev().copied().collect();
            for l in [list, rev] {
                n += 1;
                let (at, cd, mt) = placed(&l, KeyState::Live, None, &["P", "Q"]);
                if at != vec![want(s.at("P")), want(s.at("Q"))]
                    || cd != want_cands(s.at("candidates"))
                    || mt != want_cands(s.at("may_try"))
                {
                    bad += 1;
                    eprintln!("{held:?}: at {at:?}, candidates {cd:?}, may try {mt:?}");
                }
            }
        }
    }
    report("every small world of routes, placement by placement (check_route_place.py worlds)", n, bad);
    assert!(n >= 1000);
    assert_eq!(bad, 0);
}

/// "No second copy of the what-replaces-what walk": `behind` and `scan` are in `route.rs` alone, and no other source file reads a binding's `Supersedes` or walks the past of a route row.
#[test]
fn the_walk_of_what_replaces_what_is_one() {
    let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let mut files = vec![dir.clone()];
    let mut found: Vec<String> = Vec::new();
    while let Some(d) = files.pop() {
        for e in std::fs::read_dir(&d).unwrap() {
            let p = e.unwrap().path();
            if p.is_dir() {
                files.push(p);
            } else if p.extension().is_some_and(|x| x == "rs") {
                let text = std::fs::read_to_string(&p).unwrap();
                if text.contains("fn behind<")
                    || text.contains("fn scan<R: RouteRow")
                    || text.contains("Kind::Supersedes(")
                {
                    found.push(p.file_name().unwrap().to_string_lossy().to_string());
                }
            }
        }
    }
    found.sort();
    assert_eq!(found, vec!["route.rs".to_string()], "another file walks what replaces what");
}
