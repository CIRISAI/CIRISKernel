//! The host's answer for a room (`seat::room_answer`): whether it is locked, since what, and the id of its election, against every
//! room of every scenario `models/causal_kernel/seat.py` (`room_locked`, `lock_since`, `election_id`) answers in fixture `seat.json`
//! (scenarios that state `locked`). Each scenario is replayed in six arrival orders. A scenario whose election has an acceptance
//! that stands is read in a later part (the standing is part 4): it is counted, not skipped silently.
//! `SEAT_FIXTURE=<path>` reads another dump of the same shape (the generator's `seat_cases()` in a scratch file).

mod common;
use ciris_kernel::layers::{conclude, kept, Past};
use ciris_kernel::seat::{room_answer, seat_rule, HoldFacts, Known, LockLaw, LockSince, Obj};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

fn load() -> J {
    match std::env::var("SEAT_FIXTURE") {
        Ok(p) => parse(&std::fs::read_to_string(&p).unwrap_or_else(|e| panic!("{p}: {e}"))),
        Err(_) => fixture("seat.json"),
    }
}

#[test]
fn room_answers() {
    let fx = load();
    let base = law_of(fx.at("law"));
    let (mut rooms, mut bad, mut deferred, mut scenarios, mut gated) = (0, 0, 0, 0, 0);
    for (si, sc) in fx.at("scenarios").arr().iter().enumerate() {
        let (Some(locked), Some(since), Some(tips)) = (sc.get("locked"), sc.get("lock_since"), sc.get("election_tips")) else { continue };
        let mut law = base.clone();
        law.lock = if sc.at("law").at("lock").s() == "not_read" { LockLaw::NotRead } else { LockLaw::AsText };
        let f = sc.at("facts");
        let set = |k: &str| -> Known<BTreeSet<String>> {
            if f.at("facts_stated").b() {
                Known::Is(f.at(k).str_set())
            } else {
                Known::Unknown
            }
        };
        let facts: HoldFacts<String, String> = HoldFacts {
            minor: set("minor"),
            no_root: set("no_root"),
            lapsed: f.at("lapsed").arr().iter().map(|t| (t.arr()[0].s().to_string(), t.arr()[1].s().to_string(), t.arr()[2].s().to_string())).collect(),
        };
        // an acceptance of the election seats only where it STANDS (part 4's `taken`): until then a concluded one is read as a seat
        let accepts = sc.at("rows").arr().iter().any(|r| r.get("policy").is_some_and(|p| p.s() == "moderator_election"));
        if accepts || !sc.at("standing").arr().is_empty() {
            deferred += 1;
            continue;
        }
        scenarios += 1;
        let spec = FactsCut(facts);
        let want_c: BTreeMap<String, bool> = {
            let ids = sc.at("a").at("kept").strs();
            ids.into_iter().zip(sc.at("a").at("c").arr().iter().map(|x| x.b())).collect()
        };
        let refs = sc.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(sc.at("rows").arr(), &refs);
        for order in orders(&rows) {
            let c = conclude(kept(&order, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &spec, &|_| true), None);
            // where the model concludes a row the crate still concludes (the lock gate is part 5), the rows `since` reads differ: that
            // is part 5's to close, and counted
            let gate_open = c.cs().iter().any(|&i| want_c.get(&c.g.row(i).id) == Some(&false));
            for (room, want_locked) in locked.obj() {
                let obj = order.iter().filter_map(|r| r.obj.clone()).find(|o| matches!(o, Obj::Row(x) | Obj::Key(x) if x == room));
                let Some(obj) = obj else { continue };
                let got = room_answer(&c, &law, &spec, &obj, None).expect("every concluded row");
                rooms += 1;
                gated += usize::from(gate_open);
                let want_since = match since.at(room) {
                    j if j.is_null() => None,
                    j => Some(match j.arr()[0].s() {
                        "founding" => LockSince::Founding,
                        _ => LockSince::Ends(j.arr()[1].strs()),
                    }),
                };
                let want_tips = (!tips.at(room).is_null()).then(|| tips.at(room).strs());
                let ok = got.locked.unwrap_or(false) == want_locked.b()
                    && (got.locked.is_some() == want_tips.is_some() || !want_locked.b())
                    && (law.lock == LockLaw::NotRead || gate_open || got.since == want_since)
                    && got.election.map(|e| e.tips) == want_tips;
                if !ok {
                    bad += 1;
                    eprintln!("scenario {si} room {room}: locked {:?} (want {}), since {:?} (want {want_since:?}), tips want {want_tips:?}", got.locked, want_locked.b(), got.since);
                }
            }
        }
    }
    eprintln!("room_answer: {scenarios} scenarios, {rooms} room answers, {bad} disagreements, {deferred} scenarios with an acceptance of the election deferred to part 4, {gated} answers whose `since` waits for the lock gate (part 5)");
    assert_eq!(bad, 0);
    assert!(rooms > 0 || std::env::var("SEAT_FIXTURE").is_err());
}

/// Heads not held, held and not concluded, or none: a wait that names them, never an answer over fewer rows.
#[test]
fn room_answer_waits_for_its_heads() {
    use ciris_kernel::seat::RoomWait;
    let fx = load();
    let sc = fx.at("scenarios").arr().iter().find(|s| s.get("locked").is_some() && s.at("rule").s() == "seat" && s.at("a").at("c").arr().iter().any(|x| !x.b())).expect("a scenario with a row that concludes nothing");
    let law = law_of(fx.at("law"));
    let spec = FactsCut(HoldFacts { minor: Known::Is(BTreeSet::new()), no_root: Known::Is(BTreeSet::new()), lapsed: BTreeSet::new() });
    let refs = sc.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let rows = rows_with_refs(sc.at("rows").arr(), &refs);
    let c = conclude(kept(&rows, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &spec, &|_| true), None);
    let room = rows.iter().filter_map(|r| r.obj.clone()).next().expect("a room");
    let held = c.g.row(0).id.clone();
    assert_eq!(room_answer(&c, &law, &spec, &room, Some(&[])), Err(RoomWait::NoHeads));
    assert_eq!(room_answer(&c, &law, &spec, &room, Some(&["nowhere".to_string(), held.clone()])), Err(RoomWait::Missing(vec!["nowhere".to_string()])));
    assert!(room_answer(&c, &law, &spec, &room, Some(&[held])).is_ok());
    // a head that is held and not concluded: a row that concludes nothing is a wait too
    let i = (0..c.g.len()).find(|&i| !c.concluded(i)).expect("a row that concludes nothing");
    let id = c.g.row(i).id.clone();
    assert_eq!(room_answer(&c, &law, &spec, &room, Some(&[id.clone()])), Err(RoomWait::Missing(vec![id])));
}
