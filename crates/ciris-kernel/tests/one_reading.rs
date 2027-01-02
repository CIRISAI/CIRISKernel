//! **One function answers who a key is in a room, and every other place asks it** (`models/causal_kernel/KEY_IN_ROOM.md` 7). This test reads the SOURCE of the
//! crate. On 2026-12-31 eight gaps were found in one fix, because eighty functions each worked out for themselves whose key a signature is; the reference
//! model has the same guard (`check_one_reading.py`).
//!
//! A reading in a room goes through `Persons::of_row` (the persons of a row of a room), `signs_on` or `signs_row` (who signed a row) or `Persons::vote`
//! (a vote on a row of its own): each takes the room, and the author a row states, from the row. What builds a person map by hand, or looks up a machine's
//! seat itself, is on the list below with its reason. A line of the list that no code needs any more fails too, so the list cannot go stale.

use std::collections::BTreeMap;

/// What maps a key to a person by the lists of keys alone, or looks up a machine's seat.
const BY_HAND: &[&str] = &[
    "Persons::over(",
    "Persons::over_in(",
    "Persons::over_placed(",
    "person_set_over(",
    "persons_of(",
    "machine_seated_in(",
    "machine_seated_keys(",
];

/// (file, function): why it does so itself.
const LISTED: &[(&str, &str, &str)] = &[
    ("mls.rs", "seated_of", "the base by the list, and a machine's leaf by its own seat: the one split of a roster"),
    (
        "mls.rs",
        "refusals_in",
        "whether the room has seated the key, for a leaf a person's vouch asks for (`live_in` and the door ask it)",
    ),
    ("seat.rs", "person_set_over", "what the lists say a key signs as: `signs_on` holds it to the room"),
    ("seat.rs", "signs_on", "THE answer to who signed a row"),
    ("seat.rs", "signs_machine", "its half for a machine, asked of the row's own room"),
    ("seat.rs", "machine_seated_in", "THE answer to whether a room has seated a key as a machine"),
    ("seat.rs", "seen", "THE constructor of a reading in a room"),
    ("seat.rs", "person_by_list", "whose a seat is: a base is read by the list"),
    (
        "seat.rs",
        "seats_read",
        "whose seats a leaving ends (`leaves`, THE answer to it): whose a seat is, as a base reads it",
    ),
    ("seat.rs", "act_target_persons", "whom an act is against: the keys it names, not its signer"),
    ("seat.rs", "countersigners_held", "the links a reader holds: `seen` holds them to the act's own past"),
    ("seat.rs", "withdrawal_signs", "a row about a list of keys, read by that list alone"),
    ("seat.rs", "signs_by_past", "a row's own past with no link beside it: `signs_row` holds it to the room"),
    ("seat.rs", "act_signs_in", "the same for an act: `signs_row` holds it to the room"),
    ("seat.rs", "act_signs_held", "the links a reader holds beside an act: a machine's act is answered before it"),
    ("seat.rs", "author_party_at", "the author of a grant or a vouch: `signs_row` holds it to the room"),
    ("seat.rs", "withdrawal_by_parts", "the signer of the row taken back, at that row: a machine's is asked first"),
    ("seat.rs", "binding_author", "an owner's binding of a node is no room's row"),
    ("seat.rs", "binding_voice", "the same"),
    ("seat.rs", "act_person", "the same"),
    ("seat.rs", "own_key_live", "whether a key that two lists hold is live: about the lists"),
    ("seat.rs", "lists_holding", "about the lists"),
    ("seat.rs", "listed_by", "about the lists"),
    ("seat.rs", "person_keys", "a person's keys: about the lists"),
    (
        "seat.rs",
        "room_key_recipients",
        "who is given a room's key: the persons of the room's own place (ONE_LIST.md point 3, step e)",
    ),
    ("seat.rs", "linked_keys", "what links an identity's keys: about the lists"),
    ("seat.rs", "persons_of", "for a host: the persons behind keys, by the lists"),
    ("seat.rs", "statement_voice_at", "for a host: what a statement's key speaks for, in no room"),
    ("seat.rs", "quorum_read", "a person's own list counts keys"),
    ("seat.rs", "count_under", "a lift's voices, each read at its own row before they are counted"),
    ("seat.rs", "seat_rule_with", "whether the key that begins a list is on another's: about the lists"),
    ("seat/vote.rs", "holder_stands", "whether a holder has a key left: about the lists"),
    (
        "seat/vote/count.rs",
        "closing_landings",
        "the persons of the electorate: `vote_of` reads each vote at its own row",
    ),
    ("seat/vote/count.rs", "election_rows", "the same"),
    ("seat/vote/count.rs", "valid_acceptance", "the same"),
    ("seat/vote/count.rs", "seat_end_rows", "which rows an acceptance must have seen, read wide: no answer"),
    (
        "window.rs",
        "voice_of_key_at_row",
        "the links held and the ends in the row's past: `seen` holds them to the room",
    ),
    ("window.rs", "machine_signs", "the row's own past, in a window"),
    ("window.rs", "seated", "the base by the list: the voice is `voice_at_row`'s"),
    ("window.rs", "table_outcome", "the same voices, kept per answer, and the bases by the list"),
    ("window.rs", "rule_with", "only whether the window counts keys"),
    ("window.rs", "lone_admission", "whether a removal beside the landing removed its proposer: by the list"),
];

/// The calls of [`BY_HAND`] in `text`, by the function they stand in. Comments and the unit tests at the end of a file are no code of it.
fn calls(text: &str) -> BTreeMap<String, Vec<String>> {
    let mut out: BTreeMap<String, Vec<String>> = BTreeMap::new();
    let mut at = String::from("(none)");
    for line in text.lines() {
        if line.starts_with("mod tests") {
            break;
        }
        let code = line.trim_start();
        if code.starts_with("//") {
            continue;
        }
        let mut head = code;
        for p in ["pub(crate) ", "pub(super) ", "pub(in crate::seat) ", "pub "] {
            head = head.strip_prefix(p).unwrap_or(head);
        }
        if let Some(rest) = head.strip_prefix("fn ") {
            at = rest.chars().take_while(|c| c.is_alphanumeric() || *c == '_').collect();
        }
        for h in BY_HAND {
            // (the function's own definition is no call of it)
            if code.contains(h)
                && !head.starts_with(&format!("fn {h}"))
                && !head.starts_with(&format!("fn {}<", &h[..h.len() - 1]))
            {
                out.entry(at.clone()).or_default().push((*h).to_string());
            }
        }
    }
    out
}

fn sources(dir: &std::path::Path, out: &mut Vec<std::path::PathBuf>) {
    for e in std::fs::read_dir(dir).unwrap().filter_map(|e| e.ok()) {
        let p = e.path();
        if p.is_dir() {
            sources(&p, out);
        } else if p.extension().is_some_and(|x| x == "rs") {
            out.push(p);
        }
    }
}

#[test]
fn who_a_key_is_in_a_room_is_answered_in_one_place() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let (mut files, mut problems, mut used) = (Vec::new(), Vec::new(), Vec::new());
    sources(&root, &mut files);
    files.sort();
    for f in &files {
        let name = f.strip_prefix(&root).unwrap().to_string_lossy().replace('\\', "/");
        for (func, what) in calls(&std::fs::read_to_string(f).unwrap()) {
            match LISTED.iter().position(|(file, x, _)| *file == name && *x == func) {
                Some(i) => used.push(i),
                None => problems.push(format!("{name}: {func} reads a key by hand ({})", what.join(" "))),
            }
        }
    }
    for (i, (file, func, _)) in LISTED.iter().enumerate() {
        if !used.contains(&i) {
            problems.push(format!("{file}: {func} is on the list and makes no such call"));
        }
    }
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems.join("\n"));
    assert!(files.len() > 20, "the crate's source was not found");
}

/// The guard itself: a function that maps a key by hand is found, in a comment it is not.
#[test]
fn a_hand_made_reading_is_found() {
    let found = calls("fn a() {\n    // Persons::over(rows)\n}\npub fn b() {\n    let p = Persons::over(rows);\n}\nmod tests {\n    fn c() { Persons::over(rows) }\n}\n");
    assert_eq!(found.keys().collect::<Vec<_>>(), ["b"]);
}
