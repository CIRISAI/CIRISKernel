//! Differential: location proofs and geographic admission (`location::h3`, `location::in_force`,
//! `location::admits_member`, `location::rooms_containing`), against `models/causal_kernel/check_location.py` (fixture
//! `location.json`). Every case's rows are concluded by the accept-all rule, each read as listed and reversed. A cell is
//! written in the fixture as hex (an index can have bit 63 set).

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::location::{admits_member, h3, in_force, rooms_containing, GeographicRoom, LocationRow};
use common::*;
use std::collections::BTreeMap;

fn cell_of(s: &str) -> u64 {
    u64::from_str_radix(s, 16).unwrap()
}

fn opt_cell(j: &J) -> Option<u64> {
    j.opt_s().map(|s| cell_of(&s))
}

// the proof as the model's dicts state it: `subject`, `cell` (hex), `valid_until`, `asserted_at`; a withdrawal's `target`;
// a roster version's `cites` and `asserted_at`
impl LocationRow for TRow {
    type T = i64;
    fn is_location_proof(&self) -> bool {
        self.kind == "location_proof"
    }
    fn proof_subject(&self) -> Option<&String> {
        match self.m.get("subject") {
            Some(J::Str(s)) if self.kind == "location_proof" => Some(s),
            _ => None,
        }
    }
    fn proof_cell(&self) -> Option<u64> {
        if self.kind == "location_proof" {
            self.fs("cell").map(cell_of)
        } else {
            None
        }
    }
    fn proof_from(&self) -> Option<i64> {
        if self.kind == "location_proof" {
            self.fi("asserted_at")
        } else {
            None
        }
    }
    fn proof_until(&self) -> Option<i64> {
        self.fi("valid_until")
    }
    fn proof_withdraws(&self) -> Option<&String> {
        if self.kind == "location_withdraw" {
            self.target.as_ref()
        } else {
            None
        }
    }
    fn version_instant(&self) -> Option<i64> {
        if self.kind == "roster" {
            self.fi("asserted_at")
        } else {
            None
        }
    }
    fn version_cites(&self) -> &[String] {
        if self.kind == "roster" {
            &self.cites
        } else {
            &[]
        }
    }
}

impl GeographicRoom for TRow {
    fn geographic_cell(&self) -> Option<u64> {
        if self.kind == "community" {
            self.fs("cell").map(cell_of)
        } else {
            None
        }
    }
}

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

fn same(a: &String, b: &String) -> bool {
    a == b
}

fn opt_bool(j: &J) -> Option<bool> {
    if j.is_null() {
        None
    } else {
        Some(j.b())
    }
}

#[test]
fn h3_containment_and_parents() {
    let fx = fixture("location.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("contains").arr() {
        let got = h3::contains(cell_of(case.at("constraint").s()), cell_of(case.at("cell").s()));
        cases += 1;
        if got != opt_bool(case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}", case.at("name").s());
        }
    }
    for case in fx.at("parent").arr() {
        let got = h3::parent(cell_of(case.at("cell").s()), case.at("res").i() as u8);
        cases += 1;
        if got != opt_cell(case.at("want")) {
            bad += 1;
            eprintln!("  {}: got {got:?}", case.at("name").s());
        }
    }
    report("H3 containment and parents (check_location.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_location_proof_in_force() {
    let fx = fixture("location.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("in_force").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got = in_force(&c, &same, &case.at("proof").s().to_string(), &case.at("at").i());
            let ok = match &got {
                Ok(b) => !case.at("wait").b() && *b == case.at("want").b(),
                Err(w) => case.at("wait").b() && case.at("wait_on").s() == w.0,
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {}: got {got:?}", case.at("name").s());
            }
        }
    }
    report("a location proof in force (check_location.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn geographic_admission_of_a_roster_version() {
    let fx = fixture("location.json");
    let constraint = cell_of(fx.at("constraint").s());
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("admits").arr() {
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
            if reversed {
                rows.reverse();
            }
            let row = case.at("row").s().to_string();
            // the members the version adds, as the seat lane reads them: its `new` field
            let new: Vec<String> =
                rows.iter().find(|r| r.id == row).and_then(|r| r.f("new")).map(|n| n.strs()).unwrap_or_default();
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got = admits_member(&c, &same, &row, constraint, &new);
            let ok = match &got {
                Ok(b) => !case.at("wait").b() && *b == case.at("want").b(),
                Err(w) => case.at("wait").b() && case.at("wait_on").s() == w.0,
            };
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("  {}: got {got:?}", case.at("name").s());
            }
        }
    }
    report("geographic admission of a roster version (check_location.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_rooms_containing_a_cell() {
    let fx = fixture("location.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("rooms").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let got: Vec<String> = rooms_containing(rows.iter(), cell_of(case.at("cell").s())).into_iter().collect();
        cases += 1;
        if got != case.at("want").strs() {
            bad += 1;
            eprintln!("  {}: got {got:?}", case.at("name").s());
        }
    }
    report("the rooms containing a cell (check_location.py)", cases, bad);
    assert_eq!(bad, 0);
}
