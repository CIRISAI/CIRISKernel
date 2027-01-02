//! Differential: a landing by the author's own second device (`window::outcome`), against
//! `models/causal_kernel/check_author_device.py` (fixture `author_device.json`). The landing concluded before the link
//! arrived stays concluded (a link takes no conclusion back), and is not in force at a reader that holds the link: the
//! outcome is `contested`, not the outcome the landing states. THAT outcome is the reader-level answer; a caller asks
//! it before anything that cannot be undone.

use crate::common;
use ciris_kernel::cut::{Cut, CutSpec};
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{seat_rule, Links, SeatLaw};
use ciris_kernel::window::{self, Outcome};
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

fn read_with<'a>(
    rows: &'a [TRow],
    law: &SeatLaw,
    tables: &'a dyn Fn(&String) -> Option<ciris_kernel::window::WindowSpec<i64>>,
) -> (Concluded<'a, TRow>, Concluded<'a, TRow>) {
    let none = Linked { links: None };
    let first = conclude(
        kept(rows, |_| true),
        |p| window::rule(p, tables, law, &none).unwrap_or_else(|| seat_rule(p, law, &none, &|_| true)),
        None,
    );
    let links = Links::of(&first);
    let spec = Linked { links: Some(&links) };
    let c = conclude(
        kept(rows, |_| true),
        |p| {
            links.rule(p, true, |p| {
                window::rule(p, tables, law, &spec).unwrap_or_else(|| seat_rule(p, law, &spec, &|_| true))
            })
        },
        None,
    );
    (first, c)
}

#[test]
fn a_landing_by_the_authors_other_device_is_not_in_force() {
    let fx = fixture("author_device.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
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
            let (_, c) = read_with(&rs, &law, &tables);
            let links = Links::of(&c);
            let spec = Linked { links: Some(&links) };
            let cut = Cut::new(&c, &spec);
            let i = c.g.idx(&case.at("opener").s().to_string()).expect("the opener");
            let got = match window::outcome(&c, i, &tables, &law, &spec, &|j| cut.counts(j)) {
                Outcome::None => "none".to_string(),
                Outcome::Open => "open".to_string(),
                Outcome::Contested => "contested".to_string(),
                Outcome::Landed(s) => s,
            };
            cases += 1;
            if got != case.at("outcome").s() {
                bad += 1;
                eprintln!("  {}: outcome {got}, expected {}", case.at("name").s(), case.at("outcome").s());
            }
        }
    }
    report("a landing by the author's other device (check_author_device.py)", cases, bad);
    assert_eq!(bad, 0);
}
