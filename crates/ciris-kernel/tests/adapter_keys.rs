//! A guard on the fixture replay: every key a fixture row carries is read somewhere by the test adapter that
//! replays it. A row accessor with a default body (`None`, `false`) that the adapter never implements makes the
//! crate's rule unreachable while the Python reads the field, so the replay passes silently (`regime` was so,
//! until the binding's step 5). A key no adapter names fails here, and is then read, or listed in `IGNORED`.

use crate::common;
use common::{fixture, J};
use std::collections::BTreeSet;

/// Keys no rule reads by design: the model's own bookkeeping, carried for the reader of the fixture; `consent`, a
/// flag no rule reads (no flag on a row waives the seated key's acceptance: the cases carry it to show it waives
/// nothing); `family_key_id`, a family record's key, which nothing signs as (a family is keyless); `name`, a record's
/// metadata (an amendment the entrenchment allows); `device_label`, a device label a row's body states, which the
/// election's fork never reads as the signing key (the verified key is `SeatRow::signing_key`, `dev` here);
/// `typ`, the identity type a key record states, which no seat rule reads (a rotation is read by the key it succeeds).
const IGNORED: [&str; 7] = ["consent", "device_label", "family", "family_key_id", "id", "name", "typ"];

/// Keys no rule reads in one fixture, each with its reason: `of` on a room-content receipt
/// (`conferral_content.json`, `conferral_content_worlds.json`) names the content row it receipts, which its `names`
/// carry too (`conferral_content.receipt`). No rule reads `of`: a receipt keeps nothing, it is `Kind::Other` here,
/// and only the model's planted break `receipt_keeps` reads it.
/// (`of` is read where a rule reads it: a ballot's, a decline's or a seating's election, in `seat.json`.)
/// `cohort` in `key_person.json`: the scope a row is sent at, read by the placement rules (`tests/seat.rs`); the case carries it
/// to show that a device list's count does not read it.
const IGNORED_IN: [(&str, &[&str]); 3] =
    [("conferral_content.json", &["of"]), ("conferral_content_worlds.json", &["of"]), ("key_person.json", &["cohort"])];

/// Each fixture whose rows a crate rule reads, with the sources of the adapters that read them. (`tables.json`
/// replays recorded verdicts, not its rows.)
const FIXTURES: [(&str, &[&str]); 8] = [
    ("seat.json", &[include_str!("common/mod.rs"), include_str!("seat.rs")]),
    ("acts.json", &[include_str!("common/mod.rs"), include_str!("acts.rs")]),
    ("conferral_two.json", &[include_str!("conferral_two.rs")]),
    ("conferral_end.json", &[include_str!("conferral_end.rs")]),
    ("conferral_content.json", &[include_str!("content.rs")]),
    ("conferral_content_worlds.json", &[include_str!("content.rs")]),
    ("key_person.json", &[include_str!("common/mod.rs"), include_str!("key_person.rs")]),
    ("node_claims.json", &[include_str!("common/mod.rs"), include_str!("node_claims.rs")]),
];

/// The keys of every row in `j`: an object with an `id` and a `kind` (or `k`).
fn row_keys(j: &J, out: &mut BTreeSet<String>) {
    match j {
        J::Obj(m) => {
            if m.contains_key("id") && (m.contains_key("kind") || m.contains_key("k")) {
                out.extend(m.keys().cloned());
            }
            m.values().for_each(|v| row_keys(v, out));
        }
        J::Arr(a) => a.iter().for_each(|x| row_keys(x, out)),
        _ => {}
    }
}

#[test]
fn every_row_key_is_read_by_an_adapter() {
    for (f, readers) in FIXTURES {
        let mut keys = BTreeSet::new();
        row_keys(&fixture(f), &mut keys);
        let unread: Vec<&String> = keys
            .iter()
            .filter(|k| !IGNORED.contains(&k.as_str()))
            .filter(|k| !IGNORED_IN.iter().any(|(g, ks)| *g == f && ks.contains(&k.as_str())))
            .filter(|k| !readers.iter().any(|src| src.contains(&format!("\"{k}\""))))
            .collect();
        assert!(unread.is_empty(), "{f}: row keys no adapter reads: {unread:?}");
    }
}
