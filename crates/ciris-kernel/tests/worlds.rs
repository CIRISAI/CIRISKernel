//! Differential: every small room of three persons and one agent's key, against `models/causal_kernel/check_worlds.py` (fixture `worlds.json`). Nobody chose these
//! scenes: each is a set of events (admissions, leavings, removals, a lift, a change of a device list) with one of the pasts they can have, and the model holds ten
//! sentences on who a key is in a room over every one of them (`KEY_IN_ROOM.md` 8). Here the crate concludes the same rows as a host does, in two passes, and gives
//! the same answers: what concludes (four probe admissions by chosen signers among it), who holds which seat, the persons and the machines of the roster, and the
//! leaves of the call group. `KERNEL_WORLDS` names another file beside the fixture (a run over every world the model makes, which is too large to keep).

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::mls::members_at;
use ciris_kernel::seat::{seat_rule, Links, LockLaw, Obj, SeatLaw, Seats};
use ciris_kernel::window::{self, WindowSpec};
use ciris_kernel::withdraws::Parties;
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

/// A key is its own person, no delegation and no affiliation (as tests/mls.rs).
fn with_who<T>(f: impl FnOnce(&Parties<'_, String, String>) -> T) -> T {
    let same = |a: &String, b: &String| a == b;
    let every = |_: &String| true;
    let none = |_: &String| false;
    let no_row = |_: &String, _: &String| -> Option<String> { None };
    let no_owner = |_: &String, _: &String| -> Option<(String, BTreeSet<String>)> { None };
    f(&Parties {
        not_affiliation: &every,
        same_person: &same,
        same_author: &same,
        proxy_live: &no_row,
        delegate_live: &no_row,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
        competing: &none,
        kept: &none,
    })
}

fn read<'a>(rows: &'a [TRow], law: &SeatLaw, windows: &BTreeMap<String, WindowSpec<i64>>) -> Concluded<'a, TRow> {
    let none = Linked { links: None };
    let first = conclude(
        kept(rows, |_| true),
        |p| {
            window::rule(p, &|w| windows.get(w).cloned(), law, &none)
                .unwrap_or_else(|| seat_rule(p, law, &none, &|_| true))
        },
        None,
    );
    let links = Links::of(&first);
    let spec = Linked { links: Some(&links) };
    let rule = |p: &ciris_kernel::layers::Past<'_, '_, TRow>| {
        window::rule(p, &|w| windows.get(w).cloned(), law, &spec).unwrap_or_else(|| seat_rule(p, law, &spec, &|_| true))
    };
    conclude(kept(rows, |_| true), |p| links.rule(p, true, rule), None)
}

#[test]
fn every_small_room_reads_as_the_model_reads_it() {
    let seat = fixture("seat.json");
    let mut law = law_of(seat.at("law"));
    law.lock = LockLaw::NotRead; // who signs is under test, not the lock
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    let windows = windows_of(seat.at("windows"));
    let fx = fixture(&std::env::var("KERNEL_WORLDS").unwrap_or_else(|_| "worlds.json".into()));
    let (mut cases, mut bad) = (0usize, 0usize);
    let g = Obj::Row("g".to_string());
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let c = read(&rows, &law, &windows);
            let none = Linked { links: None };
            let q = Seats::new(&c, &law, &none, None);
            let asked = |id: &String| !id.contains('~'); // the rows a wire room has beside an admission are the test's own
            let concluded: Vec<String> = c
                .cs()
                .iter()
                .map(|&i| c.g.row(i).id.clone())
                .filter(asked)
                .collect::<BTreeSet<_>>()
                .into_iter()
                .collect();
            let holders = |s: &str| q.holders(s, &g, None).into_iter().collect::<Vec<String>>();
            let leaves = with_who(|who| members_at(&c, &law, &none, who, &g, &"nn".to_string()));
            let leaves: Vec<String> = leaves.expect("the note and its heads are held").into_iter().collect();
            let want = |k: &str| case.at(k).strs();
            for (what, got, want) in [
                ("what concludes", concluded, want("concluded")),
                ("the members", holders("member"), case.at("holders").at("member").strs()),
                ("the agents", holders("agent"), case.at("holders").at("agent").strs()),
                ("the moderators", holders("moderate"), case.at("holders").at("moderate").strs()),
                ("the persons of the roster", q.roster_keys(&g, false).into_iter().collect(), want("persons")),
                ("its machines", q.roster_keys(&g, true).into_iter().collect(), want("machines")),
                ("the leaves of the call group", leaves, want("leaves")),
            ] {
                cases += 1;
                if got != want {
                    bad += 1;
                    eprintln!("  {}: {what}: got {got:?}, want {want:?}", case.at("name").s());
                }
            }
        }
    }
    report("every small room of three persons and an agent's key (check_worlds.py)", cases, bad);
    assert!(cases > 4000, "only {cases} readings");
    assert_eq!(bad, 0);
}
