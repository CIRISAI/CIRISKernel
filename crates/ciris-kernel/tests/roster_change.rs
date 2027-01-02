//! The kind of a concluded roster change (`seat::roster_change`, 0.5.2), replayed from
//! `models/causal_kernel/check_roster_change.py` (fixture `roster_change.json`): its hand-written cases (a community, a
//! partitioned room read by a reader whose line voids one side, a self roster's lone-path windows) and every set of its
//! community rows, and a member's own list with every way a device goes off it (0.16.1). Each case gives the rows that conclude (with no reader) and, for the case's reader, the change of
//! every row, the removals (`seat::roster_removals`, and `seat::room_removals` with its members' evicted devices) and
//! the roster the changes fold to.

use crate::common;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::seat::{
    for_reader, person_keys, room_removals, roster_change, roster_changes, roster_removals, Obj, RosterChange, Seats,
};
use common::{fixture, report, rows_with_refs, seat_law, DictCut, J};
use std::collections::{BTreeMap, BTreeSet};

fn want_of(j: &J) -> Option<RosterChange<String>> {
    if j.is_null() {
        return None;
    }
    let (a, d) = (j.at("admitted").str_set(), j.at("removed").str_set());
    Some(match j.at("kind").s() {
        "admission" => RosterChange::Admission(a),
        "removal" => RosterChange::Removal(d),
        "resignation" => RosterChange::Resignation(d.into_iter().next().expect("the resigner")),
        "both" => RosterChange::Both { admitted: a, removed: d },
        _ => RosterChange::Other,
    })
}

#[test]
fn roster_change_replay() {
    let fx = fixture("roster_change.json");
    let law = seat_law(&fx);
    let (mut cases, mut bad, mut in_rooms) = (0usize, 0usize, 0usize);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let flags: Vec<bool> = case.at("c").arr().iter().map(|x| x.b()).collect();
        let cc = Concluded::with(Graph::new(rows.iter()), Some(flags));
        let room = Obj::Row(case.at("obj").s().to_string());
        let reader = case.at("reader").opt_s();
        let (rc, rv) = for_reader(&cc, &law, &DictCut, reader.as_ref());
        let q = match &reader {
            Some(k) => Seats::for_reader(&rc, &law, &DictCut, k, &rv),
            None => Seats::new(&rc, &law, &DictCut, None),
        };
        let mut cmp = |ok: bool, what: String| {
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("{name}: {what}");
            }
        };
        for (id, w) in case.at("changes").obj() {
            let got = roster_change(&q, &room, id);
            let want = want_of(w);
            cmp(got == want, format!("{id}: got {got:?}, expected {want:?}"));
        }
        let removals = roster_removals(&q, &room);
        cmp(removals == case.at("removals").strs(), format!("removals {removals:?}"));
        let room_rm = room_removals(&q, &room);
        cmp(room_rm == case.at("room_removals").strs(), format!("the room's removals {room_rm:?}"));
        if let [r, want] = case.at("in_room").arr() {
            let got = room_removals(&q, &Obj::Row(r.s().to_string()));
            in_rooms += 1;
            cmp(got == want.strs(), format!("in room {}: the removals {got:?}", r.s()));
            // who a room's key may go to: the member's keys now, however each other one went off (epoch::seal_under_entitled)
            let keys = person_keys(&cc, &law, &DictCut, &"g1".to_string(), &ciris_kernel::seat::Place::Any);
            cmp(keys == case.at("keys_now").str_set(), format!("the member's keys now {keys:?}"));
        }
        // every change of the roster is reported once, by the row that makes it: the changes fold to the roster (approvals beside
        // each other that complete a count together are no one row's change: there the fixture says what they fold to)
        let mut fold: BTreeSet<String> = BTreeSet::new();
        for (_, ch) in roster_changes(&q, &room) {
            fold.extend(ch.admitted());
            let gone = ch.removed();
            fold.retain(|k| !gone.contains(k));
        }
        let fold: Vec<String> = fold.into_iter().collect();
        cmp(fold == case.at("roster").strs(), format!("the changes fold to {fold:?}"));
    }
    report("the kind of a roster change against check_roster_change.py", cases, bad);
    assert_eq!(bad, 0);
    assert!(in_rooms >= 40, "the member's lists asked of their room: {in_rooms}");
}
