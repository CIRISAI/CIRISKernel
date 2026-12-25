//! The lock's shortcuts answer "not locked" only where the reading that builds the seats does (`seat::room_locked_in` against
//! `seat::room_locked_in_full`), on every past of every row of every scenario of `seat.json`, for every community in it: a shortcut that
//! unlocked a room the full reading locks would let a moderator-less room go on. The model holds the same of its own shortcut
//! (`check_lock_shortcut.py`).

mod common;
use ciris_kernel::layers::{conclude, kept, Past};
use ciris_kernel::seat::{room_locked_in, room_locked_in_full, seat_rule, EarlyClose, HoldFacts, Known, LockLaw, Obj};
use common::*;
use std::collections::BTreeSet;

#[test]
fn the_shortcuts_never_unlock_what_the_seats_lock() {
    let fx = fixture("seat.json");
    let base = law_of(fx.at("law"));
    let (mut pasts, mut bad, mut unlocked) = (0, 0, 0);
    for (si, sc) in fx.at("scenarios").arr().iter().enumerate() {
        if sc.at("rule").s() != "seat" {
            continue;
        }
        let mut law = base.clone();
        law.lock = LockLaw::AsText;
        law.early_close = if sc.at("law").at("early_close").s() == "off" { EarlyClose::Off } else { EarlyClose::On };
        if let Some(h) = sc.get("holds") {
            law.holds = h.obj().iter().map(|(k, v)| (k.clone(), v.strs())).collect();
        }
        let f = sc.get("facts");
        let set = |k: &str| match f {
            Some(f) if f.at("facts_stated").b() => Known::Is(f.at(k).str_set()),
            Some(_) => Known::Unknown,
            None => Known::Is(BTreeSet::new()),
        };
        let lapsed = f.map_or_else(BTreeSet::new, |f| {
            f.at("lapsed").arr().iter().map(|t| (t.arr()[0].s().to_string(), t.arr()[1].s().to_string(), t.arr()[2].s().to_string())).collect()
        });
        let spec = FactsCut(HoldFacts { minor: set("minor"), no_root: set("no_root"), lapsed });
        let refs = sc.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(sc.at("rows").arr(), &refs);
        let c = conclude(kept(&rows, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &spec, &|_| true), None);
        let rooms: BTreeSet<String> = (0..c.g.len()).filter(|&i| c.concluded(i)).filter_map(|i| match c.g.row(i).obj.clone() {
            Some(Obj::Row(r)) => Some(r),
            _ => None,
        }).collect();
        for room in rooms {
            let obj = Obj::Row(room);
            for i in (0..c.g.len()).filter(|&i| c.concluded(i)) {
                let past: Vec<usize> = c.cs().iter().copied().filter(|&q| c.g.in_past(q, i)).collect();
                let sub = ciris_kernel::layers::Concluded::with(ciris_kernel::graph::Graph::with_order(past.iter().map(|&q| c.g.row(q)), c.g.order().iter().map(|(b, a)| (b, a))), None);
                let (fast, full) = (room_locked_in(&sub, &law, &spec, &obj, &BTreeSet::new()), room_locked_in_full(&sub, &law, &spec, &obj, &BTreeSet::new()));
                pasts += 1;
                unlocked += usize::from(!full);
                if fast != full {
                    bad += 1;
                    eprintln!("scenario {si} past of {}: shortcut {fast}, seats {full}", c.g.row(i).id);
                }
            }
        }
    }
    eprintln!("vote_shortcut: {pasts} pasts read both ways ({unlocked} not locked), {bad} differ");
    report("the lock's shortcuts against the seats", pasts, bad);
    assert_eq!(bad, 0);
}
