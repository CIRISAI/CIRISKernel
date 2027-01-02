//! Differential: the seat, the reader's line, tips, members at a head and the window, against every scenario
//! `models/causal_kernel/attacks.py` concludes under the seat, window and route rules, and the window
//! adversary table of `window.py` (fixture `seat.json`).

use crate::common;
use ciris_kernel::cut::{Cut, Status};
use ciris_kernel::layers::{conclude, kept, Past};
use ciris_kernel::seat::{self, members_at, seat_rule, Obj, Policy, Root, SeatKind, SeatLaw, SeatRow, Seats};
use ciris_kernel::window::{self, Outcome, WindowSpec};
use ciris_kernel::withdraws;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

struct World {
    law: SeatLaw,
    windows: BTreeMap<String, WindowSpec<i64>>,
}

impl World {
    fn rule(&self, name: &str, p: &Past<'_, '_, TRow>) -> bool {
        let r = p.row();
        let spec = ElectCut;
        match name {
            "window" => {
                let why = window::rule_why(p, &|w| self.windows.get(w).cloned(), &self.law, &spec);
                if let Some(v) = window::rule(p, &|w| self.windows.get(w).cloned(), &self.law, &spec) {
                    // no window row of the fixtures reads past its concluded ancestors: none waits
                    assert_eq!(why, Some(Ok(v)), "window::rule_why disagrees with window::rule");
                    return v;
                }
                assert_eq!(why, None);
                let v = seat_rule(p, &self.law, &spec, &|_| true);
                assert_eq!(ciris_kernel::seat::seat_rule_why(p, &self.law, &spec, &|_| true), Ok(v));
                v
            }
            "route" => {
                if matches!(r.kind.as_str(), "msg" | "ack") {
                    if r.kind == "ack" && !p.rows().any(|q| Some(&q.id) == r.of.as_ref() && q.kind == "msg") {
                        return false;
                    }
                    let Some(room) = r.room.clone() else { return false };
                    return members_at(p, &self.law, &spec, &room, &r.head, "member").contains(&r.signer);
                }
                seat_rule(p, &self.law, &spec, &|_| true)
            }
            // a `membership:keeps` row is presented as no kind the seat rule reads: its host answers it by `seat::keeps_counts`
            _ => seat_rule(p, &self.law, &spec, &|q| r.kind != "keeps" || seat::keeps_counts(q, &self.law, &spec)),
        }
    }
}

fn obj_s(o: &Obj<String, String>) -> J {
    match o {
        Obj::Row(s) | Obj::Key(s) => J::Str(s.clone()),
    }
}

fn status_word(s: Status) -> &'static str {
    match s {
        Status::Counts => "counts",
        Status::Contested => "contested",
        Status::Void => "void",
        Status::ConcludesNothing => "concludes nothing",
    }
}

fn outcome_word(o: &Outcome) -> String {
    match o {
        Outcome::None => "none".into(),
        Outcome::Open => "open".into(),
        Outcome::Contested => "contested".into(),
        Outcome::Landed(s) => s.clone(),
    }
}

/// The object the model names `s`, as the rows' own references typed it.
fn obj_named(rows: &[TRow], s: &str) -> Obj<String, String> {
    rows.iter()
        .filter_map(|r| r.obj.clone())
        .find(|o| matches!(o, Obj::Row(x) | Obj::Key(x) if x == s))
        .expect("an object some row names")
}

#[test]
fn seat_scenarios() {
    let fx = fixture("seat.json");
    let w = World { law: law_of(fx.at("law")), windows: windows_of(fx.at("windows")) };
    assert!(fx.at("problems").arr().is_empty());
    let (mut cases, mut bad) = (0, 0);
    let mut by_rule: BTreeMap<String, (usize, usize)> = BTreeMap::new();
    for (si, sc) in fx.at("scenarios").arr().iter().enumerate() {
        let name = sc.at("rule").s().to_string();
        let refs: BTreeMap<String, String> =
            sc.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(sc.at("rows").arr(), &refs);
        let a = sc.at("a");
        // a scenario read under another law carries it: the table of what a seat holds (`holds`), the lock and the early close
        let mut own = World { law: w.law.clone(), windows: w.windows.clone() };
        if let Some(h) = sc.get("holds") {
            own.law.holds = h.obj().iter().map(|(k, v)| (k.clone(), v.strs())).collect();
        }
        if let Some(l) = sc.get("law") {
            own.law.lock = if l.at("lock").s() == "not_read" { seat::LockLaw::NotRead } else { seat::LockLaw::AsText };
            own.law.duty_adult = adult_of(l);
            own.law.early_close =
                if l.at("early_close").s() == "off" { seat::EarlyClose::Off } else { seat::EarlyClose::On };
        }
        let own_law = Some(own);
        let w = own_law.as_ref().unwrap_or(&w);
        let c = conclude(kept(&rows, |_| true), |p| w.rule(&name, p), None);
        let mut cmp = |ok: bool, what: String| {
            cases += 1;
            let e = by_rule.entry(name.clone()).or_default();
            e.0 += 1;
            if !ok {
                bad += 1;
                e.1 += 1;
                eprintln!("scenario {si} ({name}): {what}");
            }
        };
        let kept_ids: Vec<String> = c.g.rows().iter().map(|r| r.id.clone()).collect();
        cmp(kept_ids == a.at("kept").strs(), "kept".into());
        let want_c: Vec<bool> = a.at("c").arr().iter().map(|x| x.b()).collect();
        for (i, w) in want_c.iter().enumerate() {
            cmp(c.concluded(i) == *w, format!("concluded {}", c.g.row(i).id));
        }
        let spec = ElectCut;
        let cut = Cut::new(&c, &spec);
        for (i, ws) in a.at("cut").arr().iter().enumerate() {
            cmp(status_word(cut.status(i)) == ws.s(), format!("cut status {}", c.g.row(i).id));
        }
        for (reader, rd) in a.at("readers").obj() {
            let own = if reader == "-" { None } else { Some(reader.clone()) };
            // a reader's roster is read over the rows as they conclude for it (the ruling of 2026-11-27); a reader with
            // no row holds the rows too (the concurrent founders' amendments it holds, C2)
            let (rc, rv) = ciris_kernel::seat::for_reader(&c, &w.law, &spec, own.as_ref());
            let q = match &own {
                Some(k) => Seats::for_reader(&rc, &w.law, &spec, k, &rv),
                None => Seats::new(&rc, &w.law, &spec, None),
            };
            let got: BTreeSet<J> = q
                .recs()
                .iter()
                .map(|r| {
                    J::Arr(vec![
                        J::Str(r.offer.clone()),
                        J::Str(r.k.clone()),
                        J::Str(r.scope.clone()),
                        obj_s(&r.obj),
                        J::Int(r.depth as i64),
                        match &r.root {
                            Root::Key(k) => J::Str(k.clone()),
                            Root::Group(o) => J::Arr(vec![J::Str("group".into()), obj_s(o)]),
                        },
                    ])
                })
                .collect();
            let want: BTreeSet<J> = rd.at("recs").arr().iter().cloned().collect();
            cmp(got == want, format!("live seats for reader {reader}: crate {got:?}, fixture {want:?}"));
            let stale = sorted_ids(q.stale().iter().map(|&i| &c.g.row(i).id));
            let want_stale = rd.at("stale").strs();
            cmp(stale == want_stale, format!("stale for reader {reader}: crate {stale:?}, fixture {want_stale:?}"));
            for (o, h) in rd.at("holders").obj() {
                let ob = obj_named(&rows, o);
                cmp(sorted_ids(&q.holders("member", &ob, None)) == h.strs(), format!("members of {o} for {reader}"));
                cmp(
                    sorted_ids(&q.holders("duty", &ob, None)) == rd.at("duty").at(o).strs(),
                    format!("duty holders of {o} for {reader}"),
                );
                // the whole roster: members and agents (CC 4.5.13)
                cmp(sorted_ids(&q.roster(&ob)) == rd.at("roster").at(o).strs(), format!("roster of {o} for {reader}"));
                let tips = sorted_ids(q.tips(&ob).iter().map(|&i| &c.g.row(i).id));
                let want_tips = rd.at("tips").at(o).strs();
                cmp(tips == want_tips, format!("tips of {o} for {reader}: crate {tips:?}, fixture {want_tips:?}"));
            }
        }
        // the standing a scenario asks for by name (check_duty_seats.py's cases)
        if let Some(asks) = sc.get("stands") {
            let (rc, _) = ciris_kernel::seat::for_reader(&c, &w.law, &spec, None);
            let q = Seats::new(&rc, &w.law, &spec, None);
            for ask in asks.arr() {
                let (k, s, o, want) = (ask.arr()[0].s(), ask.arr()[1].s(), ask.arr()[2].s(), ask.arr()[3].b());
                let got = q.stands(&k.to_string(), s, &obj_named(&rows, o), None);
                cmp(got == want, format!("{k} stands in {s} over {o}"));
            }
        }
        // an election's close, asked by name (check_election.py's CLOSE_CASES)
        // whether an act is in force, asked by name (check_lone_acts.py's CASES)
        if let Some(fs) = sc.get("in_force") {
            for f in fs.arr() {
                let f = f.arr();
                let (a, want) = (f[0].s(), f[1].b());
                let got = seat::act_in_force(&c, &w.law, &spec, &a.to_string(), None);
                cmp(got == want, format!("{a} in force"));
                // a takedown notice in force is a takedown of the content row it is of (`withdraws::taken_down`)
                if let Some(i) = c.g.idx(&a.to_string()) {
                    let r = c.g.row(i);
                    if let (SeatKind::TakedownNotice, Some(of)) = (r.seat_kind(), r.of()) {
                        let held = withdraws::taken_down(&c, &w.law, &spec, of, None, &|_: &String| {
                            None::<ciris_kernel::moderation::LiftFacts<String, i64>>
                        });
                        assert_eq!(held.contains(&a.to_string()), got, "{a} taken down");
                    }
                }
            }
        }
        // the members at the heads a caller names, asked of a row's own past (check_count_heads.py's MEMBERS): by that
        // row's past (`seat::members_at`) and by its concluded rows (`seat::members_in`), which read the same
        if let Some(ms) = sc.get("members") {
            for m in ms.arr() {
                let m = m.arr();
                let (at, o, heads, scope, want) = (m[0].s().to_string(), m[1].s(), m[2].strs(), m[3].s(), m[4].strs());
                let i = c.g.idx(&at).expect("the asking row");
                let anc: Vec<usize> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, i)).collect();
                let p = Past::new(&c.g, i, &anc);
                let ob = obj_named(&rows, o);
                let got = sorted_ids(&members_at(&p, &w.law, &spec, &ob, &heads, scope));
                cmp(got == want, format!("members_at {heads:?} in {scope} over {o}: crate {got:?}, fixture {want:?}"));
                let mine: Vec<&TRow> = anc.iter().map(|&q| c.g.row(q)).collect();
                let past = |a: &String, b: &String| match (c.g.idx(a), c.g.idx(b)) {
                    (Some(a), Some(b)) => c.g.in_past(a, b),
                    _ => false,
                };
                let got = sorted_ids(&seat::members_in(&mine, &past, &w.law, &spec, &ob, &heads, scope));
                cmp(got == want, format!("members_in {heads:?} in {scope} over {o}: crate {got:?}, fixture {want:?}"));
            }
        }
        // who is a founder at a row, asked by name (check_acts.py's FOUNDERS)
        if let Some(fs) = sc.get("founder") {
            for f in fs.arr() {
                let f = f.arr();
                let (k, o, at, want) = (f[0].s(), f[1].s(), f[2].s(), f[3].b());
                let got = seat::is_founder(&c, &w.law, &spec, &k.to_string(), &obj_named(&rows, o), &at.to_string());
                cmp(got == want, format!("{k} a founder of {o} at {at}"));
            }
        }
        for (pid, want) in a.at("windows").obj() {
            let i = c.g.idx(pid).unwrap();
            let got = window::outcome(&c, i, &|x| w.windows.get(x).cloned(), &w.law, &spec, &|j| cut.counts(j));
            cmp(
                outcome_word(&got) == want.s(),
                format!("window {pid}: crate {}, fixture {}", outcome_word(&got), want.s()),
            );
        }
    }
    for (k, (n, b)) in &by_rule {
        eprintln!("  rule {k}: {n} answers, {b} differ");
    }
    eprintln!(
        "  scenarios: {}; concluded under rules the fixture does not carry: {}",
        fx.at("scenarios").arr().len(),
        fx.at("skipped_other_rules").i()
    );
    report("seat, line, tips, window (attacks.py and window.py scenarios)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn covers_and_met() {
    assert!(seat::covers("infra", "infra:attest"));
    assert!(!seat::covers("infra", "infrastructure"));
    assert!(seat::met(Some(Policy::Strict(1, 2)), 2, 3, None));
    assert!(!seat::met(Some(Policy::Strict(1, 2)), 1, 2, None));
    assert!(seat::met(Some(Policy::AtLeast(2, 3)), 2, 3, None));
    assert!(!seat::met(Some(Policy::AtLeast(2, 3)), 0, 0, None));
}

#[test]
fn a_reference_is_typed_by_its_form() {
    use ciris_kernel::seat::Reference;
    let d = [7u8; 32];
    let row = |b: &[u8]| b.len();
    let key = |t: &str| t.len();
    let ok_key = "urn:ietf:params:oauth:ckt:sha-256:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
    assert_eq!(Obj::from_reference(Reference::Digest { alg: -16, digest: &d }, row, key), Some(Obj::Row(32)));
    assert_eq!(Obj::from_reference(Reference::Text(ok_key), row, key), Some(Obj::Key(ok_key.len())));
    assert_eq!(Obj::<usize, usize>::from_reference(Reference::Digest { alg: -44, digest: &d }, row, key), None);
    assert_eq!(Obj::<usize, usize>::from_reference(Reference::Digest { alg: -16, digest: &d[..31] }, row, key), None);
    assert_eq!(Obj::<usize, usize>::from_reference(Reference::Text("g"), row, key), None);
    assert_eq!(Obj::<usize, usize>::from_reference(Reference::Text(&ok_key[..ok_key.len() - 1]), row, key), None);
    assert_eq!(Obj::<usize, usize>::from_reference(Reference::Text(&ok_key.replace('A', "+")), row, key), None);
}

/// A moderator's chain of lone removals, each naming the one before as its head (fixture `chain`, 32 of them):
/// concluded and read in polynomial time. Before the members at a head were kept for the builds below a build,
/// each removal re-read every earlier one, about six times the work per row.
#[test]
fn a_chain_of_lone_removals_is_read_in_time() {
    let fx = fixture("seat.json");
    let w = World { law: law_of(fx.at("law")), windows: windows_of(fx.at("windows")) };
    let ch = fx.at("chain");
    let refs: BTreeMap<String, String> =
        ch.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let rows = rows_with_refs(ch.at("rows").arr(), &refs);
    let t = std::time::Instant::now();
    let c = conclude(kept(&rows, |_| true), |p| w.rule("window", p), None);
    let want: Vec<bool> = ch.at("c").arr().iter().map(|x| x.b()).collect();
    assert_eq!((0..c.g.len()).map(|i| c.concluded(i)).collect::<Vec<_>>(), want);
    let q = Seats::new(&c, &w.law, &DictCut, None);
    assert_eq!(sorted_ids(&q.roster(&obj_named(&rows, "g"))), ch.at("roster").strs());
    let secs = t.elapsed().as_secs_f64();
    eprintln!("  a chain of {} lone removals: {secs:.2} s", ch.at("n").i());
    // a wall-clock bound against an exponential reading (the chain is polynomial: about 15 s on an idle machine, an
    // exponential one would not finish). 60 s leaves room for a loaded shared box (0.6.14 and 0.6.16 ran it at 23 to
    // 48 s at load averages of 20 to 30), while any blow-up still fails. The planted-break run
    // (tools/kernel_crate_plants.sh) sets KERNEL_NO_TIME_BOUND, since it runs many copies at once, and a plant must be
    // caught by a wrong answer, never by a slow machine
    if std::env::var_os("KERNEL_NO_TIME_BOUND").is_none() {
        assert!(secs < 60.0, "{secs:.1} s for the chain");
    }
}

/// A chain of counted rows, one on another, a single voice on each, and the end of that voice's key naming none of them (issue #226; fixture `single_chains`): every one is read as a
/// single act and has no authority, and the reading is polynomial in the chain.
fn read_single_chain(ch: &J, w: &World) -> f64 {
    let refs: BTreeMap<String, String> =
        ch.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let rows = rows_with_refs(ch.at("rows").arr(), &refs);
    let t = std::time::Instant::now();
    let c = conclude(kept(&rows, |_| true), |p| w.rule("window", p), None);
    let q = Seats::new(&c, &w.law, &DictCut, None);
    let stale = sorted_ids(q.stale().iter().map(|&i| &c.g.row(i).id));
    let mut want = ch.at("void").strs();
    want.sort();
    assert_eq!(stale, want, "a chain of {}: the rows with no authority", ch.at("n").i());
    t.elapsed().as_secs_f64()
}

#[test]
fn a_chain_of_single_acts_is_void_and_read_in_time() {
    let fx = fixture("seat.json");
    let w = World { law: law_of(fx.at("law")), windows: windows_of(fx.at("windows")) };
    let ch = &fx.at("single_chains").arr()[0];
    let secs = read_single_chain(ch, &w);
    eprintln!("  a chain of {} single acts: {secs:.2} s", ch.at("n").i());
    if std::env::var_os("KERNEL_NO_TIME_BOUND").is_none() {
        assert!(secs < 60.0, "{secs:.1} s for the chain");
    }
}

/// THE COST CASE: three hundred single acts one on another. Run it once with `cargo test --release --test seat a_long_chain_of_single_acts -- --ignored --nocapture` and
/// note the seconds it prints next to the thirty of the test above: the reading is polynomial if the three hundred take about a hundred times the thirty at most (the rows' pasts
/// grow with the chain, so the persons of each are built over a longer past; the memo of persons by past, `Persons::over_in`, is what keeps it from being a cube).
#[test]
#[ignore = "a cost case: run once and time it"]
fn a_long_chain_of_single_acts_is_read_in_time() {
    let fx = fixture("seat.json");
    let w = World { law: law_of(fx.at("law")), windows: windows_of(fx.at("windows")) };
    let ch = &fx.at("single_chains").arr()[1];
    let secs = read_single_chain(ch, &w);
    eprintln!("  a chain of {} single acts: {secs:.2} s", ch.at("n").i());
}
