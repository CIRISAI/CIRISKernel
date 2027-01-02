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
    ("seat.rs", "person_keys_for", "a person's keys, for a reader or for none: about the lists"),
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
    calls_of(text, BY_HAND)
}

/// The calls of `needles` in `text`, by the function they stand in (as [`calls`]).
fn calls_of(text: &str, needles: &[&str]) -> BTreeMap<String, Vec<String>> {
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
        for h in needles {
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

/// The method names of the block that begins at `from` in `text` (a trait or an impl): each line `    fn name` up to the block's closing brace.
fn methods(text: &str, from: usize) -> Vec<String> {
    let mut out = Vec::new();
    for line in text[from..].lines().skip(1) {
        if line == "}" {
            break;
        }
        if let Some(rest) = line.strip_prefix("    fn ") {
            out.push(rest.split(['(', '<']).next().unwrap_or("").to_string());
        }
    }
    out
}

/// The methods of `CutSpec` that each spec in `text` wrapping another leaves to the trait's default, as "Wrapper: method".
fn unforwarded(text: &str) -> Vec<String> {
    let Some(at) = text.find("pub trait CutSpec") else { return vec!["the trait was not found".to_string()] };
    let of_trait = methods(text, at);
    let mut out = Vec::new();
    for (i, _) in text.match_indices("\nimpl<") {
        let head = text[i + 1..].lines().next().unwrap_or("");
        let Some(j) = head.find("CutSpec<R> for ") else { continue };
        let name: String = head[j + 15..].chars().take_while(|c| c.is_alphanumeric() || *c == '_').collect();
        let have = methods(text, i + 1);
        out.extend(of_trait.iter().filter(|m| !have.contains(m)).map(|m| format!("{name}: {m}")));
    }
    out
}

/// A spec that wraps a host's spec states every fact as the host does: it names each method of `CutSpec`, the defaulted ones too. A method it
/// left out would answer the trait's default, which is the closed answer for some facts and the open one for others, whatever the host stated.
#[test]
fn a_wrapping_spec_names_every_method_of_the_trait() {
    let text = std::fs::read_to_string(std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src/cut.rs")).unwrap();
    let left = unforwarded(&text);
    assert!(left.is_empty(), "left to the trait's default:\n{}", left.join("\n"));
    assert!(text.matches("CutSpec<R> for ").count() >= 3, "the wrapping specs were not found");
}

/// The guard itself: a wrapper that leaves one method out is found.
#[test]
fn a_method_left_to_the_default_is_found() {
    let text = "pub trait CutSpec<R> {\n    fn a(&self);\n    fn b(&self) {\n    }\n}\nimpl<R, S: CutSpec<R>> CutSpec<R> for Wrap<'_, S> {\n    fn a(&self) {\n    }\n}\n";
    assert_eq!(unforwarded(text), ["Wrap: b"]);
}

/// What asks a person's keys and states no reader (`models/causal_kernel/READER_KEYS.md`, CC 3.3.6.4): each is asked of the lists as the rows alone give them, with its reason. A place that
/// asks a person's keys for a reader's own surface states the reader (`person_keys_for`, `Persons::over_read`).
const READER_UNSTATED: &[(&str, &str, &str)] = &[
    ("kept_tests.rs", "read_lists", "a test's own reading of the lists, no reader's surface"),
    ("kept_tests.rs", "the_cases_of_the_fixtures_are_read_the_same_kept_or_not", "the same"),
    ("mls.rs", "refusals_in", "the keys a room's own places name: the room's lists, as the rows give them"),
    ("mls.rs", "committer_duty", "a device of a person in the door's own past: the lists, as the rows give them"),
    ("refused_peer.rs", "admission_peers", "who a refusal is owed to: delivery, read over every list ever held"),
    ("refused_peer.rs", "devices_of", "who a refusal is owed to: delivery"),
    ("refused_peer.rs", "compute_n_keys", "who a refusal is owed to: delivery"),
    ("refused_peer_gather.rs", "unreadable_wait", "who a refusal is owed to: delivery"),
    ("seat.rs", "single_acts_void", "the keys of a person in a count of acts: a count (READER_KEYS.md, Asked)"),
    ("seat.rs", "room_key_recipients", "who is given a room's key: a count of the room (READER_KEYS.md, Asked)"),
    ("seat.rs", "linked_keys", "what links an identity's keys: about the lists"),
    ("seat/vote.rs", "keys_standing", "the keys a person's count stands on: a count (READER_KEYS.md, Asked)"),
];

#[test]
fn a_persons_keys_asked_with_no_reader_are_listed() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let (mut files, mut problems, mut used) = (Vec::new(), Vec::new(), Vec::new());
    sources(&root, &mut files);
    files.sort();
    for f in &files {
        let name = f.strip_prefix(&root).unwrap().to_string_lossy().replace('\\', "/");
        for (func, what) in calls_of(&std::fs::read_to_string(f).unwrap(), &["person_keys("]) {
            match READER_UNSTATED.iter().position(|(file, x, _)| *file == name && *x == func) {
                Some(i) => used.push(i),
                None => {
                    problems.push(format!("{name}: {func} asks a person's keys with no reader ({})", what.join(" ")))
                }
            }
        }
    }
    for (i, (file, func, _)) in READER_UNSTATED.iter().enumerate() {
        if !used.contains(&i) {
            problems.push(format!("{file}: {func} is on the list and makes no such call"));
        }
    }
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems.join("\n"));
}
