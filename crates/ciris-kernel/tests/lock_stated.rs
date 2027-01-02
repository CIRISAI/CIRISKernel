//! Every fixture states the lock and the early close it was made under (`lock`: `text` or `not_read`, `early_close`: `on` or `off`), and the
//! ones made under `not_read` are exactly the old count checks (CC 4.5.13): a replay that quietly read no lock proves nothing about the
//! lock. The generator (`tools/kernel_fixtures.py`, `GROUP_CHECKS`) takes both from each check module's own statement, never from what the
//! process held after importing the checks; the adapter (`common::law_of`, `common::seat_law`) refuses a fixture that states neither.

use crate::common;
use common::{parse, J};
use std::collections::BTreeSet;

/// The fixtures made under `not_read`, each with the reason. Each is a check about the COUNT on a roster, whose worlds have no moderator (the
/// check states `LAW_LOCK[0] = "not_read"` at its top; the lock has its own checks, `check_election.py` and `check_lock_worlds.py`).
const NOT_READ: &[(&str, &str)] = &[
    ("acts.json", "check_acts.py: the acts table over counted rows of a roster"),
    ("acts_person.json", "check_acts_by_person.py: who acts as whom, over a roster's counts"),
    ("duty_seat_device.json", "check_duty_seat_device.py: whose a duty seat is that names a person's device, over a roster's counts"),
    ("device_list.json", "check_key_person.py: a person's device list is a roster's count (with check_device_list.py)"),
    ("founding.json", "check_key_person.py: the founding of a roster by a person's keys"),
    ("founding_refusal.json", "check_duty_seats.py: the founding record's refusals, read at the count (its lock worlds state the lock themselves)"),
    ("key_end_counts.json", "check_key_view.py: which voice of a count the key lane lets stand"),
    ("key_person.json", "check_key_person.py: the person behind a key, in a roster's count (with check_named_rows.py)"),
    ("resignation.json", "check_resignation.py: a member's end of their stay, over a roster's count"),
    ("room_keys.json", "check_room_keys.py: the membership plane of a private room, a roster's count"),
    ("roster_change.json", "check_roster_change.py: the kind of a roster change"),
    ("roster_merge.json", "check_roster_merge.py: a roster merge's count on each tip"),
    ("signer_links.json", "check_key_person.py: the presented signer and the links of a count"),
    ("tables.json", "check_rosters.py: the tables of a roster's count"),
    ("window_bound.json", "check_acts.py (with check_policy_spec.py): a window's bound opener, a roster's counted act"),
    ("worlds.json", "check_worlds.py: who a key is in every small room, over a roster's counts"),
];

/// Fixtures that are not made by the generator or hold no roster, each with the reason (they state no lock).
const NO_ROSTER: &[(&str, &str)] = &[
    ("private_room.json", "Persist's generated rooms: tests/private_room.rs states its law by hand (the lock read as text)"),
    ("purge.json", "an array of the storage purge's cases: no roster"),
    ("retain.json", "an array of the retention's cases: no roster"),
    ("versions.json", "an array: line::versions over roster_fork's worlds, replayed under tables.json's law, which states not_read (check_count_heads.py)"),
    ("tla_door.json", "the reachable states of a door's wait over names (models/tla/Door.tla): no roster, no count"),
];

#[test]
fn every_fixture_states_its_lock_and_the_not_read_ones_are_the_count_checks() {
    let dir = format!("{}/tests/fixtures", env!("CARGO_MANIFEST_DIR"));
    let mut names: Vec<String> = std::fs::read_dir(&dir)
        .unwrap()
        .filter_map(|e| e.ok())
        .map(|e| e.file_name().to_string_lossy().to_string())
        .filter(|n| n.ends_with(".json"))
        .collect();
    names.sort();
    let (mut found, mut unstated): (BTreeSet<String>, Vec<String>) = (BTreeSet::new(), Vec::new());
    for n in names.iter().filter(|n| !NO_ROSTER.iter().any(|(x, _)| x == n)) {
        let j: J = parse(&std::fs::read_to_string(format!("{dir}/{n}")).unwrap());
        let (lock, early) = (j.get("lock").map(|x| x.s().to_string()), j.get("early_close").map(|x| x.s().to_string()));
        match (lock.as_deref(), early.as_deref()) {
            (Some("text" | "not_read"), Some("on" | "off")) => {}
            _ => unstated.push(n.clone()),
        }
        if !matches!(j.get("duty_adult").map(|x| x.s()), None | Some("asked" | "not_read")) {
            unstated.push(format!("{n} (duty_adult)"));
        }
        if lock.as_deref() == Some("not_read") {
            found.insert(n.clone());
        }
    }
    assert!(unstated.is_empty(), "fixtures that state no lock or no early close: {unstated:?}");
    let want: BTreeSet<String> = NOT_READ.iter().map(|(n, _)| n.to_string()).collect();
    assert_eq!(found, want, "the fixtures made under not_read are the listed count checks and nothing else");
}
