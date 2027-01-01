//! Differential: moderation readings (`moderation::report_state`, `moderation::Vote::read`, `moderation::held_for`,
//! `moderation::lift_standing`, `moderation::objections_missing`), against `models/causal_kernel/check_moderation.py`
//! (fixture `moderation.json`). A viewer's case reads rows concluded by the accept-all rule, as listed and reversed.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::moderation::{
    held_for, lift_standing, objections_missing, report_state, voices_needed, LiftStanding, ModerationRow, Objection,
    Readings, ReportState, ReportWord, Viewer, Vote, WindowCloses,
};
use ciris_kernel::seat::{group_count, GroupCount, Policy};
use ciris_kernel::window::{Outcome, WindowSpec};
use common::*;
use std::collections::BTreeSet;

// a view-consent as the model's dicts state it: `sub`, `flag`, `cites`, `placed`; a withdrawal's `target`
impl ModerationRow for TRow {
    fn is_view_consent(&self) -> bool {
        self.kind == "view_consent"
    }
    fn view_class(&self) -> Option<&str> {
        if self.kind == "view_consent" {
            self.fs("flag")
        } else {
            None
        }
    }
    fn view_sub(&self) -> Option<&String> {
        match self.m.get("sub") {
            Some(J::Str(s)) if self.kind == "view_consent" => Some(s),
            _ => None,
        }
    }
    fn view_cites(&self) -> &[String] {
        if self.kind == "view_consent" {
            &self.cites
        } else {
            &[]
        }
    }
    fn view_placed(&self) -> bool {
        self.kind == "view_consent" && matches!(self.m.get("placed"), Some(J::Bool(true)))
    }
    fn view_withdraws(&self) -> Option<&String> {
        if self.kind == "view_withdraw" {
            self.target.as_ref()
        } else {
            None
        }
    }
    fn flag_class(&self) -> Option<&str> {
        self.kind.strip_prefix("content_class:")
    }
    fn flag_item(&self) -> Option<&String> {
        match self.m.get("of") {
            Some(J::Str(s)) if self.kind.starts_with("content_class:") => Some(s),
            _ => None,
        }
    }
    fn landing_of(&self) -> Option<&String> {
        if self.kind == "rlanding" {
            self.of.as_ref()
        } else {
            None
        }
    }
    fn flag_withdraws(&self) -> Option<&String> {
        if self.kind == "flag_withdraw" {
            self.target.as_ref()
        } else {
            None
        }
    }
}

fn spec(secs: i64) -> WindowSpec<i64> {
    WindowSpec {
        counted: "member".into(),
        concluder: "member".into(),
        opener: None,
        opener_says: None,
        at_once: vec![],
        silent: None,
        at_close: vec![],
        default: "refused".into(),
        target_votes: false,
        secs,
    }
}

fn outcome(s: &str) -> Outcome {
    match s {
        "open" => Outcome::Open,
        "contested" => Outcome::Contested,
        "none" => Outcome::None,
        w => Outcome::Landed(w.to_string()),
    }
}

fn vote_word(v: Vote) -> &'static str {
    match v {
        Vote::None => "none",
        Vote::Uncarried => "uncarried",
        Vote::For => "for",
        Vote::Against => "against",
        Vote::Contested => "contested",
    }
}

// the fixture's word for a vote
fn vote_of(w: &str) -> Vote {
    match w {
        "for" => Vote::For,
        "against" => Vote::Against,
        "contested" => Vote::Contested,
        "uncarried" => Vote::Uncarried,
        "none" => Vote::None,
        x => panic!("a vote {x}"),
    }
}

// a lift case's statement of whether the act's window closes: written only where the model's case states it, and left out it keeps the close
fn closes_of(case: &J) -> WindowCloses {
    match case.get("closes") {
        Some(v) if !v.is_null() && !v.b() => WindowCloses::No,
        _ => WindowCloses::default(),
    }
}

fn state_word(s: ReportState) -> &'static str {
    match s {
        ReportState::Open => "open",
        ReportState::Keep => "keep",
        ReportState::Gated => "gated",
        ReportState::Removed => "removed",
        ReportState::TakenDown => "taken_down",
    }
}

fn state_of(s: &str) -> ReportState {
    match s {
        "open" => ReportState::Open,
        "keep" => ReportState::Keep,
        "gated" => ReportState::Gated,
        "removed" => ReportState::Removed,
        "taken_down" => ReportState::TakenDown,
        x => panic!("a state {x}"),
    }
}

fn viewer_word(v: Viewer) -> &'static str {
    match v {
        Viewer::Shown => "shown",
        Viewer::Held => "held",
        Viewer::ShownByChoice => "shown_by_choice",
    }
}

fn same(a: &String, b: &String) -> bool {
    a == b
}

fn objections(case: &J) -> Vec<Objection<String, i64>> {
    case.at("objections")
        .arr()
        .iter()
        .map(|o| {
            let o = o.arr();
            Objection { by: o[0].s().to_string(), first_held: o[1].i(), after_release: o[2].b() }
        })
        .collect()
}

#[test]
fn the_vote_from_two_window_outcomes() {
    let fx = fixture("moderation.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("vote").arr() {
        // written only where the model's case states it
        let counted = case.get("counted").filter(|v| !v.is_null()).map(|v| v.b());
        let got = vote_word(Vote::read(&outcome(case.at("keep").s()), &outcome(case.at("against").s()), counted));
        cases += 1;
        if got != case.at("want").s() {
            bad += 1;
            eprintln!("  {}: got {got:?}", case.at("name").s());
        }
    }
    report("the vote from two window outcomes (check_moderation.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_reports_state_at_an_instant() {
    let fx = fixture("moderation.json");
    let w = spec(fx.at("secs").i());
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("report").arr() {
        let r = case.at("readings");
        let mut readings = Readings::new(
            if r.at("opened").is_null() { None } else { Some(r.at("opened").i()) },
            vote_of(r.at("vote").s()),
        );
        readings.keep = r.at("keep").b();
        readings.taken_down = r.at("taken_down").b();
        readings.word = if r.at("withhold").b() {
            ReportWord::Standing
        } else if r.at("lifted").b() {
            ReportWord::Lifted
        } else {
            ReportWord::NotAnswered
        };
        let got = state_word(report_state(&w, &readings, case.at("now").i()));
        cases += 1;
        if got != case.at("want").s() {
            bad += 1;
            eprintln!("  {}: got {got:?}", case.at("name").s());
        }
    }
    report("a report's state at an instant (check_moderation.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn what_a_viewer_is_shown() {
    let fx = fixture("moderation.json");
    let (item, flag) = (fx.at("item").s().to_string(), fx.at("flag").s().to_string());
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("viewer").arr() {
        for reversed in [false, true] {
            let refs: std::collections::BTreeMap<String, String> =
                case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |_| true, None);
            let got = viewer_word(held_for(
                &c,
                &same,
                state_of(case.at("state").s()),
                &case.at("viewer").s().to_string(),
                &item,
                &flag,
            ));
            cases += 1;
            if got != case.at("want").s() {
                bad += 1;
                eprintln!("  {}: got {got:?}", case.at("name").s());
            }
        }
    }
    report("what a viewer is shown (check_moderation.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_members_lift_standing() {
    let fx = fixture("moderation.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("lift").arr() {
        let members: BTreeSet<String> = case.at("members").str_set();
        let got = lift_standing(
            &members,
            &case.at("author").s().to_string(),
            &objections(case),
            case.at("act_held").i(),
            &spec(case.at("secs").i()),
            case.at("now").i(),
            closes_of(case),
        );
        let want = case.at("want").arr();
        let ok = match got {
            LiftStanding::Lifted => want.len() == 1 && want[0].s() == "lifted",
            LiftStanding::Stands { open } => want.len() == 2 && want[0].s() == "stands" && want[1].b() == open,
        };
        cases += 1;
        if !ok {
            bad += 1;
            eprintln!("  {}: got {got:?}", case.at("name").s());
        }
    }
    report("the members' lift standing (check_moderation.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_objections_missing() {
    let fx = fixture("moderation.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("missing").arr() {
        let members: BTreeSet<String> = case.at("members").str_set();
        let got = objections_missing(
            &members,
            &case.at("author").s().to_string(),
            &objections(case),
            case.at("act_held").i(),
            &spec(case.at("secs").i()),
            case.at("now").i(),
            closes_of(case),
        );
        let want = case.at("want").arr();
        let ok = got.needed as i64 == want[0].i() && got.unheard == want[1].str_set();
        cases += 1;
        if !ok {
            bad += 1;
            eprintln!("  {}: got {got:?}", case.at("name").s());
        }
    }
    report("the objections missing (check_moderation.py)", cases, bad);
    assert_eq!(bad, 0);
}

// the voices a lift needs are the seat lane's own count (`seat::group_count` under `Policy::Lift`): more than a half,
// never fewer than two
#[test]
fn voices_needed_is_the_seat_lanes_lift_count() {
    for n in 0u32..30 {
        let members: BTreeSet<u32> = (0..n).collect();
        for y in 0..=n {
            let voices: BTreeSet<u32> = (0..y).collect();
            let got = group_count(
                &GroupCount {
                    policy: Some(Policy::Lift),
                    offer: true,
                    to: &[],
                    members: &members,
                    voices: &voices,
                    need: None,
                },
                |_| 1,
            );
            assert_eq!(got, Some(y as usize >= voices_needed(n as usize)), "{y} voices of {n}");
        }
    }
}

/// The moderator's content withhold (CC 4.5.13): what an item is and what a reader is shown, over rows the model concluded.
#[test]
fn what_an_item_is() {
    use ciris_kernel::graph::Graph;
    use ciris_kernel::layers::Concluded;
    use ciris_kernel::moderation::{item_held_for, item_state, Item, ItemReport};
    use ciris_kernel::Row;
    let fx = fixture("moderation.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("items").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let vote = vote_of(case.at("vote").s());
            let item = "c1".to_string();
            // the model's item cases state the item-level vote and whether the window closed: one report, opened at 0
            let w = spec(fx.at("secs").i());
            let reports: Vec<ItemReport<String, i64>> = if vote == Vote::None {
                Vec::new()
            } else {
                vec![ItemReport::new("rp".to_string(), Readings::new(Some(0), vote))]
            };
            let now = if case.at("window_closed").b() { fx.at("secs").i() } else { 0 };
            let read =
                item_state(&c, &law, &DictCut, &item, &"g".to_string(), None, &reports, &w, now, false, "reported");
            let word = match read.item {
                Item::Held => "held",
                Item::Gated => "gated",
                Item::Shown => "shown",
                Item::Removed => "removed",
                Item::TakenDown => "taken_down",
                _ => "other",
            };
            let flags: Vec<(String, String, String)> =
                read.flags.iter().map(|f| (f.id.clone(), f.signer.clone(), f.class.clone())).collect();
            let want = case.at("want");
            let want_flags: Vec<(String, String, String)> = want
                .at("flags")
                .arr()
                .iter()
                .map(|f| (f.arr()[0].s().to_string(), f.arr()[1].s().to_string(), f.arr()[2].s().to_string()))
                .collect();
            n += 1;
            let mut ok = word == want.at("item").s() && flags == want_flags && read.needs == want.at("needs").strs();
            for v in case.at("viewers").arr() {
                let viewer = v.arr()[0].s().to_string();
                let got = viewer_word(item_held_for(&c, &same, &read, &viewer, &item));
                ok &= got == v.arr()[1].s();
            }
            if !ok {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {word} {flags:?} {:?}", case.at("name").s(), read.needs);
            }
        }
    }
    report("what an item is under a moderator's withhold (check_moderation.py items)", n, bad);
    assert_eq!(bad, 0);
}

/// What an item is over its reports (CC 4.5.13, `REPORTS.md` R1 to R12): `check_reports.py`'s cases, rows as the model concluded them, in both orders.
#[test]
fn what_a_report_is_after_a_withhold() {
    use ciris_kernel::graph::Graph;
    use ciris_kernel::layers::Concluded;
    use ciris_kernel::moderation::{item_state, report_word, Item, ItemReport};
    use ciris_kernel::Row;
    let fx = fixture("moderation.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("reports").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let secs = case.at("secs").i();
            let w = spec(secs);
            let now = case.at("now").i();
            let cannot = case.at("cannot_say").b();
            let own = if case.at("own").is_null() { None } else { Some(case.at("own").s().to_string()) };
            let reports: Vec<ItemReport<String, i64>> = case
                .at("reports")
                .arr()
                .iter()
                .map(|r| {
                    let mut rd = Readings::new(
                        if r.at("opened").is_null() { None } else { Some(r.at("opened").i()) },
                        vote_of(r.at("vote").s()),
                    );
                    rd.keep = r.at("keep").b();
                    let mut ir = ItemReport::new(r.at("id").s().to_string(), rd);
                    ir.landings = r.at("landings").strs();
                    ir.keep_rows = r.at("keep_rows").strs();
                    ir
                })
                .collect();
            let item = "c1".to_string();
            let room = case.at("item_room").s().to_string();
            let read =
                item_state(&c, &law, &DictCut, &item, &room, own.as_ref(), &reports, &w, now, cannot, "reported");
            let word = match report_word(
                &c,
                &law,
                &DictCut,
                &item,
                &room,
                reports.first().map(|r| &r.id),
                own.as_ref(),
                cannot,
            ) {
                ReportWord::NotAnswered => "not_answered",
                ReportWord::Standing => "standing",
                ReportWord::TakenBack => "taken_back",
                ReportWord::Lifted => "lifted",
                ReportWord::OutOfForce => "out_of_force",
                ReportWord::CannotSay => "cannot_say",
                _ => "other",
            };
            let item_word = match read.item {
                Item::Held => "held",
                Item::Gated => "gated",
                Item::Shown => "shown",
                Item::Removed => "removed",
                Item::TakenDown => "taken_down",
                _ => "other",
            };
            // what each flag is by itself (`seat::content_withhold`)
            for (id, want) in case.at("withholds").obj() {
                let got = match ciris_kernel::seat::content_withhold(&c, &law, &DictCut, id, own.as_ref()) {
                    ciris_kernel::seat::Withhold::No => "no",
                    ciris_kernel::seat::Withhold::Stands => "stands",
                    ciris_kernel::seat::Withhold::Lifted => "lifted",
                    ciris_kernel::seat::Withhold::Out => "out",
                };
                n += 1;
                if got != want.s() {
                    bad += 1;
                    eprintln!("  {}: the flag {id} reads {got}, the model {}", case.at("name").s(), want.s());
                }
            }
            n += 1;
            if item_word != case.at("want_item").s() || word != case.at("want_word").s() {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {item_word} {word}", case.at("name").s());
            }
        }
    }
    // R11: a moderator's approve-to-keep counts by the cases a withhold does, and does not fall with its signer's seat
    for case in fx.at("keeps").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let own = if case.at("own").is_null() { None } else { Some(case.at("own").s().to_string()) };
            let got = ciris_kernel::moderation::keep_counts(
                &c,
                &law,
                &DictCut,
                &"k1".to_string(),
                &case.at("item_room").s().to_string(),
                own.as_ref(),
            );
            n += 1;
            if got != case.at("want").b() {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {got}", case.at("name").s());
            }
        }
    }
    // #180: an objection that has the withhold's counting withdrawal in its own past is after the release of the act
    for case in fx.at("releases").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let own = if case.at("own").is_null() { None } else { Some(case.at("own").s().to_string()) };
            let got = ciris_kernel::moderation::objection_after_release(
                &c,
                &law,
                &DictCut,
                &"f1".to_string(),
                &"o2".to_string(),
                own.as_ref(),
            );
            n += 1;
            if got != case.at("want").b() {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {got}", case.at("name").s());
            }
        }
    }
    // the report by itself after a withhold fell: another moderator's keep keeps it
    let mut fell = Readings::new(Some(0i64), Vote::None);
    fell.word = ReportWord::OutOfForce;
    fell.keep = true;
    n += 1;
    if state_word(report_state(&spec(10), &fell, 20)) != "keep" {
        bad += 1;
    }
    report("what a report is after a withhold (check_reports.py)", n, bad);
    assert!(n > 0);
    assert_eq!(bad, 0);
}

/// The item with the members' lifts the host counted, and what each report makes of it (`moderation::item_answer`, 0.16.2), against
/// `check_reports.py`'s ANSWERS, in both orders. With no lift it reads the item as `item_state` does.
#[test]
fn what_each_report_makes_of_the_item() {
    use ciris_kernel::graph::Graph;
    use ciris_kernel::layers::Concluded;
    use ciris_kernel::moderation::{item_answer, item_state, Item, ItemReport};
    use ciris_kernel::Row;
    let word = |i: Item| match i {
        Item::Held => "held",
        Item::Gated => "gated",
        Item::Shown => "shown",
        Item::Removed => "removed",
        Item::TakenDown => "taken_down",
        _ => "other",
    };
    let fx = fixture("moderation.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad, mut with_lift) = (0usize, 0usize, 0usize);
    for case in fx.at("item_answers").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let w = spec(case.at("secs").i());
            let now = case.at("now").i();
            let own = case.at("own").opt_s();
            let reports: Vec<ItemReport<String, i64>> = case
                .at("reports")
                .arr()
                .iter()
                .map(|r| {
                    let mut rd = Readings::new(Some(r.at("opened").i()), vote_of(r.at("vote").s()));
                    rd.keep = r.at("keep").b();
                    rd.taken_down = r.at("taken_down").b();
                    let mut ir = ItemReport::new(r.at("id").s().to_string(), rd);
                    ir.landings = r.at("landings").strs();
                    ir.keep_rows = r.at("keep_rows").strs();
                    ir
                })
                .collect();
            let item = "c1".to_string();
            let lifts = case.at("lifted").obj();
            let lifted = |f: &String| lifts.iter().find(|(k, _)| *k == f).map(|(_, v)| v.strs());
            let got = item_answer(
                &c,
                &law,
                &DictCut,
                &item,
                &case.at("item_room").s().to_string(),
                own.as_ref(),
                &reports,
                &w,
                now,
                false,
                "reported",
                &lifted,
            );
            let each: Vec<String> = got.reports.iter().map(|r| word(r.item).to_string()).collect();
            let name = case.at("name").s();
            n += 1;
            let withheld = if case.at("want_withheld").is_null() { None } else { Some(case.at("want_withheld").i()) };
            if word(got.read.item) != case.at("want_item").s()
                || each != case.at("want_each").strs()
                || got.read.withheld_secs != withheld
            {
                bad += 1;
                eprintln!("  {name}: the item {:?}, each report {each:?}", got.read.item);
            }
            // a report whose opener does not count is left out of the answer (#178); the others are in the order given
            let counted: Vec<&String> = reports
                .iter()
                .map(|r| &r.id)
                .filter(|id| ciris_kernel::moderation::report_counts(&c, id))
                .collect();
            assert!(got.reports.iter().map(|r| &r.id).eq(counted.into_iter()), "{name}: the counted reports, in the order given");
            if lifts.is_empty() {
                let plain = item_state(
                    &c,
                    &law,
                    &DictCut,
                    &item,
                    &case.at("item_room").s().to_string(),
                    own.as_ref(),
                    &reports,
                    &w,
                    now,
                    false,
                    "reported",
                );
                assert_eq!(plain, got.read, "{name}");
            } else {
                with_lift += 1;
            }
        }
    }
    report("what each report makes of the item (check_reports.py)", n, bad);
    assert_eq!(bad, 0);
    assert!(n >= 26 && with_lift >= 14, "{n} answers, {with_lift} with a lift");
}

/// The one answer for whether a duty holder's act is in force, the members' lift by objections included (`moderation::in_force`, #208), against
/// `check_act_in_force.py`'s cases (fixture `moderation.json`, `in_force`), in both orders.
#[test]
fn whether_a_duty_holders_act_is_in_force() {
    use ciris_kernel::graph::Graph;
    use ciris_kernel::layers::Concluded;
    use ciris_kernel::moderation::{in_force, LiftFacts};
    use ciris_kernel::Row;
    let fx = fixture("moderation.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("in_force").arr() {
        for reversed in [false, true] {
            let refs = case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let done = case.at("concluded").str_set();
            let g = Graph::new(rows.iter());
            let flags: Vec<bool> = (0..g.len()).map(|i| done.contains(Row::id(g.row(i)))).collect();
            let c = Concluded::with(g, Some(flags));
            let act = case.at("act").s().to_string();
            let facts: Option<LiftFacts<String, i64>> = case.get("lift").map(|l| LiftFacts {
                members: l.at("members").str_set(),
                author: l.at("author").s().to_string(),
                objections: l
                    .at("objections")
                    .arr()
                    .iter()
                    .map(|o| {
                        let o = o.arr();
                        Objection { by: o[0].s().to_string(), first_held: o[1].i(), after_release: o[2].b() }
                    })
                    .collect(),
                act_held: l.at("act_held").i(),
                window: spec(l.at("secs").i()),
                now: l.at("now").i(),
                closes: WindowCloses::default(),
            });
            let got = in_force(&c, &law, &DictCut, &act, None, &|_: &String| facts.clone());
            n += 1;
            if got != case.at("want").b() {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {got}", case.at("name").s());
            }
        }
    }
    report("whether a duty holder's act is in force (check_act_in_force.py)", n, bad);
    assert!(n > 0);
    assert_eq!(bad, 0);
}
