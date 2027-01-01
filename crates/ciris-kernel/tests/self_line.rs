//! Who a reader holds a person's device list, or a voice's list of room keys, to seat (CC 3.3.6.4), against
//! `check_self_line.py`'s cases (0.16.2): the reader's line, a change counted less each key whose own revocation it has in its
//! past, in either lane, and an act that is not in force, which puts nothing behind it.

use crate::common;
use ciris_kernel::cut::{Cut, CutSpec};
use ciris_kernel::graph::Graph;
use ciris_kernel::key_end::KeyView;
use ciris_kernel::layers::Concluded;
use ciris_kernel::seat::{Obj, Seats};
use ciris_kernel::window::{self, Outcome};
use common::{fixture, report, rows_with_refs, seat_law, windows_of, DictCut, TRow, J};
use std::collections::{BTreeMap, BTreeSet};

/// The key lane's revocations of a case, each by its row: a key is revoked in a past that holds the row. Every signature counts.
struct Revoked(Vec<(String, String)>);

impl KeyView<String, String> for Revoked {
    fn counts(&self, _row: &String, _key: &String) -> bool {
        true
    }
    fn revoked(&self, key: &String, past: &[String]) -> bool {
        self.0.iter().any(|(row, k)| k == key && past.contains(row))
    }
}

/// DictCut with that key view.
struct Viewed(Revoked);

impl CutSpec<TRow> for Viewed {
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
    fn rejects(&self, r: &TRow) -> Vec<String> {
        DictCut.rejects(r)
    }
    fn is_voice_for(&self, cosign: &TRow, cut: &TRow) -> bool {
        DictCut.is_voice_for(cosign, cut)
    }
    fn target_assents(&self, policy: &str) -> bool {
        DictCut.target_assents(policy)
    }
    fn landing_stands(
        &self,
        c: &Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        window::self_roster_stands(c, law, self, l, cut_counts)
    }
    fn key_view(&self) -> Option<&dyn KeyView<String, String>> {
        Some(&self.0)
    }
}

#[test]
fn who_a_reader_holds_a_list_to_seat() {
    let fx = fixture("self_line.json");
    let law = seat_law(&fx);
    let windows = windows_of(fixture("key_person.json").at("landed_windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let (mut cases, mut bad, mut keyed, mut asked) = (0usize, 0usize, 0usize, 0usize);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let flags: Vec<bool> = case.at("c").arr().iter().map(|x| x.b()).collect();
        let c = Concluded::with(Graph::new(rows.iter()), Some(flags));
        let ends: Vec<(String, String)> =
            case.at("revoked").arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].s().to_string())).collect();
        keyed += usize::from(!ends.is_empty());
        let spec = Viewed(Revoked(ends));
        let reader = case.at("reader").opt_s();
        let q = Seats::new(&c, &law, &spec, reader.as_ref());
        let got: Vec<String> =
            q.holders(case.at("slot").s(), &Obj::Row(case.at("obj").s().to_string()), None).into_iter().collect();
        cases += 1;
        if got != case.at("holders").strs() {
            bad += 1;
            eprintln!("  {name}: holds {got:?}, expected {:?}", case.at("holders").strs());
        }
        if let Some(want) = case.at("outcome").opt_s() {
            let cut = Cut::new(&c, &spec);
            let i = c.g.idx(&"w".to_string()).expect("the request");
            let got = match window::outcome(&c, i, &tables, &law, &spec, &|j| cut.counts(j)) {
                Outcome::None => "none".to_string(),
                Outcome::Open => "open".to_string(),
                Outcome::Contested => "contested".to_string(),
                Outcome::Landed(s) => s,
            };
            cases += 1;
            asked += 1;
            if got != want {
                bad += 1;
                eprintln!("  {name}: the window says {got}, expected {want}");
            }
        }
    }
    report("who a reader holds a list to seat (check_self_line.py)", cases, bad);
    assert_eq!(bad, 0);
    assert!(cases >= 70 && keyed >= 9 && asked >= 4, "{cases} answers, {keyed} with the key lane, {asked} windows");
}
