//! Differential: the link from a device to its person, read beside a row's own past (`seat::Links`), against
//! `models/causal_kernel/check_links.py` (fixture `links.json`: the named cases, and random rooms whose links arrive in
//! stages). The spec borrows its links from outside, as an adapter's does.

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{seat_rule, Links, SeatLaw};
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

fn read<'a>(rows: &'a [TRow], law: &SeatLaw) -> (Concluded<'a, TRow>, Concluded<'a, TRow>) {
    let none = Linked { links: None };
    let first = conclude(kept(rows, |_| true), |p| seat_rule(p, law, &none, &|_| true), None);
    let links = Links::of(&first);
    let spec = Linked { links: Some(&links) };
    let c = conclude(kept(rows, |_| true), |p| links.rule(p, true, |p| seat_rule(p, law, &spec, &|_| true)), None);
    (first, c)
}

fn ids(c: &Concluded<'_, TRow>) -> BTreeSet<String> {
    c.cs().iter().map(|&i| ciris_kernel::Row::id(c.g.row(i)).clone()).collect()
}

#[test]
fn a_link_held_beside_the_row_counts_and_takes_nothing() {
    let fx = fixture("links.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad, mut gained) = (0usize, 0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let want: BTreeSet<String> = case.at("concluded").arr().iter().map(|x| x.s().to_string()).collect();
        let asked: BTreeSet<String> = case.at("asked").arr().iter().map(|x| x.s().to_string()).collect();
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
            let (first, c) = read(&rs, &law);
            // the helper adds the proposals and acceptances a wire room has: only the model's own rows are compared
            let (a, b) = (&ids(&first) & &asked, &ids(&c) & &asked);
            cases += 1;
            gained += b.difference(&a).count();
            if b != want || !a.is_subset(&b) {
                bad += 1;
                eprintln!(
                    "  {}: not expected {:?}, missing {:?}, taken {:?}",
                    case.at("name").s(),
                    b.difference(&want).collect::<Vec<_>>(),
                    want.difference(&b).collect::<Vec<_>>(),
                    a.difference(&b).collect::<Vec<_>>()
                );
            }
        }
    }
    println!("links: {cases} readings, {gained} conclusions a link added, {bad} differences");
    assert!(cases > 1000 && gained > 0);
    assert_eq!(bad, 0);
}
