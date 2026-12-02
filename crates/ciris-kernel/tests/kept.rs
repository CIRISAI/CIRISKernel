//! The kept table and the signer's kept copy (`withdraws::kept`, `withdraws::read_cell`, `withdraws::keeps_copy`) against
//! `models/causal_kernel/check_kept.py` (fixture `kept.json`), and the pinned table's shape.

mod common;
use ciris_kernel::withdraws::{keeps_copy, kept, read_cell, Parties, WithdrawCell, WithdrawRow, KEPT};
use common::{fixture, report, J};
use std::collections::{BTreeMap, BTreeSet};

// a cell as the fixture writes it: null (a gap), a bool, or [[selector, bool]] (leaked: a test)
fn cell(j: &J) -> WithdrawCell {
    if j.is_null() {
        return WithdrawCell::Undecided;
    }
    if let J::Arr(arms) = j {
        let v: Vec<(&'static str, bool)> = arms
            .iter()
            .map(|a| (&*Box::leak(a.arr()[0].s().to_string().into_boxed_str()), a.arr()[1].b()))
            .collect();
        return WithdrawCell::PerSelector(Box::leak(v.into_boxed_slice()));
    }
    if j.b() {
        WithdrawCell::May
    } else {
        WithdrawCell::Barred
    }
}

struct CRow {
    id: String,
    signer: String,
    subjects: Vec<String>,
}
impl WithdrawRow for CRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn subjects(&self) -> &[String] {
        &self.subjects
    }
}

#[test]
fn kept_table() {
    let fx = fixture("kept.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("kept").arr() {
        let sels = c.at("selectors").strs();
        let want = c.at("want").b();
        // a case with its own cells reads them over the family's pattern; the pinned table otherwise
        let got = if c.at("cells").is_null() {
            kept(c.at("family").s(), &sels[..])
        } else {
            let fam = c.at("family").s();
            let pat = ciris_kernel::audience::family_of(fam).map(|f| f.0).unwrap_or("");
            let cells = c.at("cells").obj();
            match cells.get(pat) {
                Some(j) => read_cell(&cell(j), &sels[..]),
                None => true,
            }
        };
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("kept {}: crate {got}, fixture {want}", c.at("name").s());
        }
    }
    report("the kept table (check_kept.py case table)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn keeps_a_copy() {
    let fx = fixture("kept.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("copy").arr() {
        let t = c.at("t");
        let row = CRow {
            id: t.at("id").s().to_string(),
            signer: t.at("signer").s().to_string(),
            subjects: t.at("subjects").strs(),
        };
        let persons: BTreeMap<String, String> =
            c.at("persons").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let affiliations: BTreeSet<String> = c.at("affiliations").str_set();
        let same_person = |a: &String, b: &String| persons.contains_key(a) && persons.get(a) == persons.get(b);
        let same_author = |a: &String, b: &String| a == b || same_person(a, b);
        let not_affiliation = |k: &String| !affiliations.contains(k);
        let no_row = |_: &String, _: &String| -> Option<String> { None };
        let no_owner = |_: &String, _: &String| -> Option<(String, BTreeSet<String>)> { None };
        let no = |_: &String| false;
        let who = Parties {
            not_affiliation: &not_affiliation,
            same_person: &same_person,
            same_author: &same_author,
            proxy_live: &no_row,
            delegate_live: &no_row,
            owner_recovery: &no_row,
            owner_at_head: &no_owner,
            competing: &no,
            kept: &no,
        };
        let got = keeps_copy(&row, &c.at("node").s().to_string(), &who);
        n += 1;
        if got != c.at("want").b() {
            bad += 1;
            eprintln!("copy {}: crate {got}", c.at("name").s());
        }
    }
    report("a kept copy (check_kept.py case table)", n, bad);
    assert_eq!(bad, 0);
}

/// The pinned table: every family decided, a bool or per-selector cell with a `*` arm (no gap in the pinned model), each
/// family once.
#[test]
fn kept_table_shape() {
    let mut seen = BTreeSet::new();
    for (p, c) in KEPT {
        assert!(seen.insert(*p), "{p} twice");
        if let WithdrawCell::PerSelector(arms) = c {
            assert!(arms.iter().any(|(k, _)| *k == "*"), "{p}: a per-selector cell with no `*` arm");
        }
    }
    assert_eq!(KEPT.len(), ciris_kernel::audience::FAMILIES.len());
    let mut sorted: Vec<_> = KEPT.iter().map(|(p, _)| *p).collect();
    sorted.sort();
    assert_eq!(sorted, KEPT.iter().map(|(p, _)| *p).collect::<Vec<_>>());
}
