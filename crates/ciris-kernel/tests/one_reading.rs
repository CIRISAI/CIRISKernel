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
        "persons_of_seats",
        "THE answer to whose a seat is (`KEY_IN_ROOM.md` 13): the lists are read from their own rows, and a seat's person at the row that gives it",
    ),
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

/// The functions that read the stated key of a live seat (`r.k`), each with what it does with it. A seat's stated name is not a person: where a seat names a further key of a
/// person's list it is that person's seat ("A person's seat is the seat of the person whose list gave the key that place, unless the row's past has the eviction that ends it",
/// CC 4.5.4), so no code compares that name with a person's key by itself; the ones that do hand it to the one reading (`Persons::member`, [`persons_of_seats`]) are
/// the first group. The rest answer by name, each for its reason. A read that is on no line of this list fails, so a new comparison has to be looked at, and a line that
/// no code needs any more fails too.
const SEAT_NAMES: &[(&str, &str, &str)] = &[
    // by whose the seat is
    ("seat.rs", "member", "a duty seat follows the folded roster: its holder by whose the seat is (`whose_seat`), or the agent fold by name"),
    ("seat.rs", "stands_as", "whose a seat is, asked by the caller's `Persons::member`: the remover's standing"),
    ("seat.rs", "removal_in_force", "the remover's standing: each seat by whose it is (`Persons::member` of x's own past), never by its stated name"),
    // by name: the seats of a name, for a caller that asks a name
    ("seat.rs", "stands", "the host's ask: does this key stand in this scope (hosts write the first key of a list)"),
    ("seat.rs", "holders", "the names of the seats of a scope: the caller reads them by person (`Persons::base`, `acts_by`)"),
    ("seat.rs", "kinds_of", "a seat's kinds, asked of a name: the row that gives it says"),
    ("seat.rs", "stands_within", "the host's ask by key, at a time"),
    ("seat.rs", "stands_at_instant", "the host's ask by key, at an instant"),
    ("seat.rs", "holders_at", "the names of the seats covered at an instant"),
    ("seat.rs", "common_of", "the names of the seats of one tip, for the fold"),
    ("seat.rs", "line_seats", "the names of the seats of one line, for the fold"),
    ("seat.rs", "one", "the one name a scope has, for a scope that has one holder"),
    ("seat.rs", "roster_keys", "a roster split into its persons and its machines, by name (a machine's seat is its name's)"),
    ("seat.rs", "changes_of", "the names a roster row adds and takes off: a roster is a set of names"),
    ("seat.rs", "contested_out", "the names a counted removal cuts, for the voices it takes"),
    // by name, machines and owners: a machine's seat and an owner's are the key's own
    ("seat.rs", "agent_keys", "an agent's or a node's key: a machine is its own name"),
    ("seat.rs", "agent_places", "a machine's place: the name"),
    ("seat.rs", "deferral_seat", "an agent's seat of a key: a machine is its own name"),
    ("seat.rs", "owner_rows_by", "an owner-binding names the owner's key (its statement key), no room's duty seat"),
    ("seat.rs", "owner_confers", "an owner's seat over a key's object: the owner's own key"),
    ("seat.rs", "ender", "a node's or key's owner who steps down: the owner's own key"),
];

/// The stated keys of live seats read in `text` (`r.k`, `x.k`, `rec.k`), by the function they stand in.
fn seat_key_reads(text: &str) -> BTreeMap<String, usize> {
    let mut out: BTreeMap<String, usize> = BTreeMap::new();
    let mut at = String::from("(none)");
    for line in text.lines() {
        if line.starts_with("mod tests") {
            break;
        }
        let code = line.trim_start();
        if code.starts_with("//") {
            continue;
        }
        let code = code.split("//").next().unwrap_or(code);
        let mut head = code;
        for p in ["pub(crate) ", "pub(super) ", "pub(in crate::seat) ", "pub "] {
            head = head.strip_prefix(p).unwrap_or(head);
        }
        if let Some(rest) = head.strip_prefix("fn ") {
            at = rest.chars().take_while(|c| c.is_alphanumeric() || *c == '_').collect();
        }
        for who in ["r.k", "x.k", "rec.k"] {
            let mut from = 0;
            while let Some(i) = code[from..].find(who) {
                let (b, e) = (from + i, from + i + who.len());
                let before_ok =
                    code[..b].chars().next_back().is_none_or(|c| !(c.is_alphanumeric() || c == '_' || c == '.'));
                let after_ok = code[e..].chars().next().is_none_or(|c| !(c.is_alphanumeric() || c == '_'));
                if before_ok && after_ok {
                    *out.entry(at.clone()).or_default() += 1;
                }
                from = e;
            }
        }
    }
    out
}

#[test]
fn a_seats_stated_name_is_no_person() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let (mut files, mut problems, mut used) = (Vec::new(), Vec::new(), Vec::new());
    sources(&root, &mut files);
    files.sort();
    for f in &files {
        let name = f.strip_prefix(&root).unwrap().to_string_lossy().replace('\\', "/");
        for (func, n) in seat_key_reads(&std::fs::read_to_string(f).unwrap()) {
            match SEAT_NAMES.iter().position(|(file, x, _)| *file == name && *x == func) {
                Some(i) => used.push(i),
                None => problems.push(format!("{name}: {func} reads the stated key of a seat {n} time(s): a seat that names a further key of a person's list is that person's")),
            }
        }
    }
    for (i, (file, func, _)) in SEAT_NAMES.iter().enumerate() {
        if !used.contains(&i) {
            problems.push(format!("{file}: {func} is on the list and reads no seat's stated key"));
        }
    }
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems.join("\n"));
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

/// The guard itself: a comparison of a seat's stated key is found, in a comment it is not.
#[test]
fn a_comparison_of_a_seats_stated_name_is_found() {
    let found = seat_key_reads("fn a() {\n    // r.k == m\n}\npub fn b() {\n    rs.iter().filter(|r| r.k == m);\n    let t = x.kind;\n}\nmod tests {\n    fn c() { r.k }\n}\n");
    assert_eq!(found.into_iter().collect::<Vec<_>>(), [("b".to_string(), 1)]);
}

/// The times the body of `fn <name>` in `src` reads the signer of the acting row `r` (`r.signer()`), comments left out.
fn signer_reads(src: &str, name: &str) -> usize {
    let Some(at) = src.find(&format!("fn {name}")) else { return 0 };
    let body = &src[at..];
    let end = body.find("\n}\n").unwrap_or(body.len());
    body[..end].lines().filter(|l| !l.trim_start().starts_with("//")).map(|l| l.matches("r.signer()").count()).sum()
}

/// An agent's consent is read for THE AGENT THE SIGNER SIGNS AS at the row ([`ciris_kernel::seat::agent_counts`]; CC 3.3.6, "What an added key signs": "the key needs no
/// owner-binding of its own"), never for the signing key: `acts_under_in` reads the acting row's signer once, as the answer of a key that is no added key.
#[test]
fn an_agents_consent_is_read_for_the_agent_the_signer_signs_as() {
    let src =
        std::fs::read_to_string(std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src/agent_consent.rs")).unwrap();
    assert_eq!(
        signer_reads(&src, "acts_under_in"),
        1,
        "acts_under_in reads the signer of the row beside the one answer of whose the row is (as the key that is no added key)"
    );
    assert!(src.contains("cx.signs_as(i)"), "acts_under_in no longer asks whose the row is");
}

/// The guard itself: a consent read for the row's signer is found (the control), a comment is not.
#[test]
fn a_consent_read_for_the_signer_is_found() {
    let bad =
        "fn acts_under_in() {\n    // r.signer() in a comment\n    let k = r.signer();\n    let s = r.signer();\n}\n";
    assert_eq!(signer_reads(bad, "acts_under_in"), 2);
}

/// Rule 4 (CIRISKernel#245): an election's answer is read over the changes the room's roster takes for every reader. Each of these functions asks `taken`, the one set;
/// one that reads the rows it is given directly reads a change the seats set aside.
const ELECTION_READERS: &[(&str, &str)] = &[
    ("seat/vote/count.rs", "now"),
    ("seat/vote/count.rs", "acceptance_view_why"),
    ("seat/vote/count.rs", "valid_acceptance"),
    ("seat/vote.rs", "election_id"),
    ("seat/vote.rs", "duty_holders"),
];

/// The functions of `text` that do not ask `self.taken(` in their body.
fn without_taken(text: &str, names: &[&str]) -> Vec<String> {
    let mut out = Vec::new();
    for name in names {
        let head = format!("fn {name}");
        let Some(at) = text.find(&head) else {
            out.push(format!("{name}: not found"));
            continue;
        };
        let body = &text[at..];
        let end = body[1..].find("\n    pub").or_else(|| body[1..].find("\n    fn ")).map_or(body.len(), |e| e + 1);
        if !body[..end].contains("self.taken(") {
            out.push((*name).to_string());
        }
    }
    out
}

#[test]
fn an_elections_answer_is_read_over_the_changes_the_roster_takes() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let mut problems = Vec::new();
    for (file, func) in ELECTION_READERS {
        let text = std::fs::read_to_string(root.join(file)).unwrap();
        for f in without_taken(&text, &[func]) {
            problems.push(format!("{file}: {f} reads an election's rows and does not ask `taken`"));
        }
    }
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems.join("\n"));
}

/// The guard itself: a function that reads the rows it is given is found, one that asks `taken` is not.
#[test]
fn an_election_read_over_the_concluded_rows_is_found() {
    let text = "    fn a(&self) {\n        let t = self.taken(p);\n    }\n    pub(super) fn b(&self) {\n        let t = p;\n    }\n";
    assert_eq!(without_taken(text, &["a", "b"]), ["b".to_string()]);
}

/// The functions of `text` that read a person's keys and the nodes together (`person_keys(` beside `nodes_of(`), each by the function it stands in. Comments and the unit
/// tests at the end of a file are no code of it.
fn composed_by_parts(text: &str) -> Vec<String> {
    let mut seen: BTreeMap<String, (bool, bool)> = BTreeMap::new();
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
        let e = seen.entry(at.clone()).or_default();
        // (the definitions are no calls)
        e.0 |= code.contains("person_keys(") && !head.starts_with("fn person_keys");
        e.1 |= code.contains("nodes_of(") && !head.starts_with("fn nodes_of");
    }
    seen.into_iter().filter(|(_, (a, b))| *a && *b).map(|x| x.0).collect()
}

/// **Who is given a room's key is ONE answer** (`ONE_LIST.md` point 3): only `room_key_recipients` composes a person's keys with the nodes. A caller that needs a part
/// the function does not give widens the function.
#[test]
fn who_is_given_a_rooms_key_is_not_composed_by_parts() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let (mut files, mut problems) = (Vec::new(), Vec::new());
    sources(&root, &mut files);
    files.sort();
    let mut found = false;
    for f in &files {
        let name = f.strip_prefix(&root).unwrap().to_string_lossy().replace('\\', "/");
        for func in composed_by_parts(&std::fs::read_to_string(f).unwrap()) {
            if (name.as_str(), func.as_str()) == ("seat.rs", "room_key_recipients") {
                found = true;
            } else {
                problems.push(format!(
                    "{name}: {func} composes a person's keys with the nodes by parts; ask room_key_recipients"
                ));
            }
        }
    }
    assert!(found, "room_key_recipients was not found composing the set");
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems.join("\n"));
}

/// The guard itself: a composition by parts is found, in a comment it is not.
#[test]
fn a_composition_by_parts_is_found() {
    let found = composed_by_parts(
        "fn a() {\n    // person_keys(c); nodes_of(c)\n}\nfn b() {\n    let k = person_keys(c);\n    let n = nodes_of(c);\n}\nmod tests {\n    fn c() { person_keys(x); nodes_of(x) }\n}\n",
    );
    assert_eq!(found, ["b"]);
}

/// What reads a person's lists in NO place (`Place::Any`: every list of a key together, as before `ONE_LIST.md`): each is listed with its reason, and a caller that HAS a room
/// passes that room's place (`count_place` / `room_place`), since each record stands in its own place and a roster is read from where the row is placed.
const PLACE_ANY: &[(&str, &str, &str)] = &[
    ("agent_consent.rs", "person", "the party of a consent row: a person's keys read together (ONE_LIST.md 8)"),
    ("agent_consent.rs", "person_fn", "whose a row is, for the agent's added keys: read together (ONE_LIST.md 8)"),
    ("kept_tests.rs", "read_lists", "a test's own reading of the lists"),
    ("kept_tests.rs", "the_cases_of_the_fixtures_are_read_the_same_kept_or_not", "the same"),
    ("refused_peer.rs", "admission_peers", "who a refusal is owed to: delivery, every list ever held"),
    ("refused_peer.rs", "compute_n_keys", "who a refusal is owed to: delivery"),
    ("refused_peer.rs", "devices_of", "who a refusal is owed to: delivery"),
    ("refused_peer_gather.rs", "unreadable_wait", "who a refusal is owed to: delivery"),
    ("seat.rs", "act_signs_in", "the keys a row's signer signs as: the row's own past, in no room (R3)"),
    ("seat.rs", "acts_for_in", "the same, for a person's acts"),
    ("seat.rs", "core_base", "the base of a reading before a place is chosen: the place is chosen by its callers"),
    ("seat.rs", "in_place", "the place test itself: where no place is asked, every list is read"),
    ("seat.rs", "linked_keys", "what links an identity's keys: about the lists, in no room"),
    ("seat.rs", "name_for", "what a producer writes for a key: asked before any room (CIRISKernel#241)"),
    ("seat.rs", "over", "`Persons::over`: the form that reads every list together; a caller with a room uses `of_row` or `over_in` with the room's place"),
    ("seat.rs", "person_in_all", "a person read over every row held, in no room"),
    ("seat.rs", "person_in_past", "a key's person in a row's past, in no room"),
    ("seat.rs", "persons_in_past", "the persons of a row's past, in no room"),
    ("seat.rs", "rosters_by_key", "the rosters of every key together: the form that takes no place (`rosters_by_key_in` takes one)"),
    ("seat.rs", "rosters_less_ends", "the same, less the key's ends"),
    ("seat/vote.rs", "keys_standing", "the keys a person's count stands on: a count (READER_KEYS.md, Asked)"),
];

#[test]
fn a_reading_in_no_place_is_listed() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let (mut files, mut problems, mut used) = (Vec::new(), Vec::new(), Vec::new());
    sources(&root, &mut files);
    files.sort();
    for f in &files {
        let name = f.strip_prefix(&root).unwrap().to_string_lossy().replace('\\', "/");
        for (func, _) in calls_of(&std::fs::read_to_string(f).unwrap(), &["Place::Any"]) {
            match PLACE_ANY.iter().position(|(file, x, _)| *file == name && *x == func) {
                Some(i) => used.push(i),
                None => problems.push(format!("{name}: {func} reads in no place (`Place::Any`): pass the room's place, or list it with its reason")),
            }
        }
    }
    for (i, (file, func, _)) in PLACE_ANY.iter().enumerate() {
        if !used.contains(&i) {
            problems.push(format!("{file}: {func} is on the list and reads in no place no more"));
        }
    }
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems.join("\n"));
}
