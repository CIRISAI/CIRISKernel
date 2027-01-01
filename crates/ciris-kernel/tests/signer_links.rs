//! Who is presented as a counted row's signer changes no answer (G2), read the way an adopter reads: the window rule first, the
//! seat rule for the rest, with the device links of a first pass (`seat::Links`). Against `kernel_fixtures.py`'s
//! `signer_links_cases` (fixture `signer_links.json`).

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{author_person_at, seat_rule, Links, SeatLaw};
use ciris_kernel::window;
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

#[test]
fn the_presented_signer_changes_nothing_through_links() {
    let fx = fixture("signer_links.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let rid = case.at("row").s().to_string();
        let key = case.at("key").s().to_string();
        let removal = case.at("removal").s().to_string();
        let want = case.at("want").opt_s();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let none = Linked { links: None };
            let c0 = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &tables, &law, &none).unwrap_or_else(|| seat_rule(p, &law, &none, &|_| true)),
                None,
            );
            let links = Links::of(&c0);
            let spec = Linked { links: Some(&links) };
            let c = conclude(
                kept(&rs, |_| true),
                |p| {
                    links.rule(p, true, |p| {
                        window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true))
                    })
                },
                None,
            );
            let x = c.g.idx(&removal).map(|i| c.concluded(i));
            let got = author_person_at(&c, c.g.idx(&rid).unwrap(), &law, &spec, &key);
            n += 1;
            if got != want || x != Some(true) {
                bad += 1;
                eprintln!(
                    "  {} (reversed {reversed}): removal concluded {x:?}, author {got:?}, expected {want:?}",
                    case.at("name").s()
                );
            }
        }
    }
    println!("the presented signer through links: {n} readings, {bad} disagreements");
    assert!(n > 0);
    assert_eq!(bad, 0);
}
