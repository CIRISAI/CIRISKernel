//! What a reading keeps of the lists it has read (`seat::RosterMemo`, 0.16.1) changes no answer and stops the cost of one-day changes
//! built on one another from multiplying. The worlds are `roster_change.json`'s: a member's list with every way a device goes off it, and
//! the random ones nobody chose.

mod common;
use ciris_kernel::cut::{CutSpec, WithRosters};
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::seat::{room_removals, roster_changes, Obj, RosterMemo, SeatLaw, Seats};
use common::{fixture, report, rows_with_refs, seat_law, DictCut, TRow, J};
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};

/// A host's spec that keeps nothing between two landings and takes no memo (`landing_stands_in` left at its default): each landing
/// it is asked about is judged from the start. With `takes`, it takes the memo it is handed. It counts the asks.
struct Asked {
    n: Cell<usize>,
    takes: bool,
}

impl CutSpec<TRow> for Asked {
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
        law: &SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        self.n.set(self.n.get() + 1);
        ciris_kernel::window::self_roster_stands(c, law, self, l, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &Concluded<'_, TRow>,
        law: &SeatLaw,
        l: usize,
        memo: &RosterMemo<String, String>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        if !self.takes {
            return self.landing_stands(c, law, l, cut_counts);
        }
        self.n.set(self.n.get() + 1);
        ciris_kernel::window::self_roster_stands(c, law, &WithRosters::new(self, memo), l, cut_counts)
    }
}

type Answers = (BTreeSet<String>, Vec<String>, Vec<(String, String)>);

fn answers<S: CutSpec<TRow>>(c: &Concluded<'_, TRow>, law: &SeatLaw, spec: &S, room: &str) -> Answers {
    let q = Seats::new(c, law, spec, None);
    let (list, room) = (Obj::Row("S".to_string()), Obj::Row(room.to_string()));
    let mut on = BTreeSet::new();
    for scope in ["self", "key"] {
        on.extend(q.holders(scope, &list, None));
    }
    let ch = roster_changes(&q, &list).into_iter().map(|(i, c)| (i, format!("{c:?}"))).collect();
    (on, room_removals(&q, &room), ch)
}

#[test]
fn what_is_kept_changes_no_answer() {
    let fx = fixture("roster_change.json");
    let law = seat_law(&fx);
    let (mut cases, mut bad, mut asked) = (0usize, 0usize, 0usize);
    for case in fx.at("cases").arr() {
        let [room, _] = case.at("in_room").arr() else { continue };
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        // three landings built on each other are slow where each is judged from the start: two tell the two apart
        if rows.iter().filter(|r| r.kind == "landing").count() > 2 {
            continue;
        }
        let flags: Vec<bool> = case.at("c").arr().iter().map(|x| x.b()).collect();
        let c = Concluded::with(Graph::new(rows.iter()), Some(flags));
        let forgets = Asked { n: Cell::new(0), takes: false };
        let want = answers(&c, &law, &forgets, room.s());
        asked += forgets.n.get();
        let memo = RosterMemo::default();
        let shared = WithRosters::new(&DictCut, &memo);
        // one memo for two readings of the same rows, and one made by the reading itself
        for got in [
            answers(&c, &law, &shared, room.s()),
            answers(&c, &law, &shared, room.s()),
            answers(&c, &law, &DictCut, room.s()),
        ] {
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("{}: {got:?}, with nothing kept {want:?}", case.at("name").s());
            }
        }
    }
    report("the lists read once against nothing kept (seat::RosterMemo)", cases, bad);
    assert_eq!(bad, 0);
    assert!(cases >= 300 && asked > 400, "{cases} readings, {asked} landings judged");
}

/// One-day changes each built on the one before: a list of `n` of them is read by judging each landing in few views, not in as many as
/// there are ways down the chain. Before 0.16.1 each further change made a reading 20 to 30 times as long.
#[test]
fn one_day_changes_built_on_one_another_do_not_multiply() {
    let fx = fixture("roster_change.json");
    let law = seat_law(&fx);
    let mut asks: BTreeMap<i64, usize> = BTreeMap::new();
    for case in fx.at("chains").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let c = Concluded::with(Graph::new(rows.iter()), None);
        let spec = Asked { n: Cell::new(0), takes: true };
        let (on, _, _) = answers(&c, &law, &spec, "rm1");
        assert_eq!(on.into_iter().collect::<Vec<_>>(), case.at("holds").strs());
        asks.insert(case.at("n").i(), spec.n.get());
    }
    eprintln!("landings judged by the length of the chain: {asks:?}");
    assert!(asks.len() >= 6 && asks[&6] <= 8 * asks[&3], "{asks:?}");
}
