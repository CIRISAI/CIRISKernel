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
        "THE answer to whose a seat is (`KEY_IN_ROOM.md` 12): the lists are read from their own rows, and a seat's person at the row that gives it",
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
    ("seat.rs", "person_keys", "a person's keys: about the lists"),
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

/// The guard itself: a comparison of a seat's stated key is found, in a comment it is not.
#[test]
fn a_comparison_of_a_seats_stated_name_is_found() {
    let found = seat_key_reads("fn a() {\n    // r.k == m\n}\npub fn b() {\n    rs.iter().filter(|r| r.k == m);\n    let t = x.kind;\n}\nmod tests {\n    fn c() { r.k }\n}\n");
    assert_eq!(found.into_iter().collect::<Vec<_>>(), [("b".to_string(), 1)]);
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

/// **One function answers whether a name is a parent of the row that names it** (`models/causal_kernel/HELD.md`; CC 2.7.3): `naming::is_parent`.
/// A problem for each place of `text` (file `name`) that decides it beside: an `fn is_parent` of a row type that asks neither `is_parent_of` nor
/// `naming::is_parent`, an `is_parent_of` that does not ask `naming::is_parent`, and a call of `.is_parent(` outside `parents`.
fn parent_reads(name: &str, text: &str) -> Vec<String> {
    let mut out = Vec::new();
    let code: String = text.lines().filter(|l| !l.trim_start().starts_with("//")).collect::<Vec<_>>().join("\n");
    let body = |at: usize| -> &str {
        let rest = &code[at..];
        let open = rest.find('{').unwrap_or(0);
        let (mut depth, mut end) = (0i32, rest.len());
        for (i, c) in rest[open..].char_indices() {
            match c {
                '{' => depth += 1,
                '}' => {
                    depth -= 1;
                    if depth == 0 {
                        end = open + i;
                        break;
                    }
                }
                _ => {}
            }
        }
        &rest[open..end]
    };
    for (at, _) in code.match_indices("fn is_parent(") {
        let b = body(at);
        let the_rule = name == "src/naming.rs";
        let the_default = name == "src/lib.rs" && b.replace(['{', ' ', '\n'], "") == "true";
        if !the_rule && !the_default && !b.contains("is_parent_of(") && !b.contains("naming::is_parent(") {
            out.push(format!("{name}: an `is_parent` decides which names are parents itself"));
        }
    }
    for (at, _) in code.match_indices("fn is_parent_of") {
        if !body(at).contains("naming::is_parent(") {
            out.push(format!("{name}: `is_parent_of` does not ask `naming::is_parent`"));
        }
    }
    for (at, _) in code.match_indices(".is_parent(") {
        let before = &code[..at];
        let f = before.rfind("fn ").map(|i| before[i + 3..].split(['(', '<']).next().unwrap_or("")).unwrap_or("");
        if !(name == "src/lib.rs" && f == "parents") {
            out.push(format!("{name}: `{f}` asks a row's `is_parent` itself: ask `parents`"));
        }
    }
    out
}

#[test]
fn whether_a_name_is_a_parent_is_answered_in_one_place() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
    let (mut files, mut problems, mut rules) = (Vec::new(), Vec::new(), 0);
    sources(&root.join("src"), &mut files);
    sources(&root.join("tests"), &mut files);
    files.sort();
    for f in &files {
        let name = f.strip_prefix(root).unwrap().to_string_lossy().replace('\\', "/");
        if name == "tests/one_reading.rs" {
            continue;
        }
        let text = std::fs::read_to_string(f).unwrap();
        rules += text.matches("pub fn is_parent(namer: Namer").count();
        problems.extend(parent_reads(&name, &text));
    }
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems.join("\n"));
    assert_eq!(rules, 1, "the one rule of parents (`naming::is_parent`) was not found once");
}

/// The guard itself: a row type that decides its parents by hand is found, and so is an `is_parent_of` that asks nobody; one that asks is not.
#[test]
fn a_hand_made_rule_of_parents_is_found() {
    let by_hand =
        "impl Row for X {\n    fn is_parent(&self, id: &u32) -> bool {\n        !self.trusted.contains(id)\n    }\n}\n";
    let asks = "impl Row for X {\n    fn is_parent(&self, id: &u32) -> bool {\n        ciris_kernel::window::is_parent_of(self, id)\n    }\n}\n";
    let lone =
        "pub fn is_parent_of<R: WindowRow>(r: &R, id: &R::Id) -> bool {\n    !r.trusted_through().contains(id)\n}\n";
    let caller = "fn mine<R: Row>(r: &R) -> usize {\n    r.names().iter().filter(|n| r.is_parent(n)).count()\n}\n";
    assert_eq!(parent_reads("tests/x.rs", by_hand).len(), 1);
    assert_eq!(parent_reads("tests/x.rs", asks).len(), 0);
    assert_eq!(parent_reads("src/window.rs", lone).len(), 1);
    assert_eq!(parent_reads("src/x.rs", caller).len(), 1);
}

/// What `acceptance_on_rest` does itself beside asking the acceptance's own rule: the names of the counting it would do by hand.
fn rest_reads(text: &str) -> Vec<String> {
    let Some(at) = text.find("fn acceptance_on_rest") else {
        return vec!["no function acceptance_on_rest".to_string()];
    };
    let rest = &text[at..];
    let body = &rest[..rest.find("\n}\n").unwrap_or(rest.len())];
    let mut out = Vec::new();
    if !body.contains("election_counts(") {
        out.push("it does not ask `election_counts`".to_string());
    }
    for own in ["election_rows(", "election_folded(", "acceptance_view", "members_at", "ranked", "runoff"] {
        if body.contains(own) {
            out.push(format!("it reads `{own}` itself"));
        }
    }
    out
}

/// **An acceptance on a reader's line is read by the acceptance's own rule** (`ELECTION.md`): `seat::acceptance_on_rest` leaves the reader's void
/// changes out and asks `CutSpec::election_counts`; it counts nothing itself.
#[test]
fn an_acceptance_on_the_rest_is_read_by_its_own_rule() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src");
    let problems = rest_reads(&std::fs::read_to_string(root.join("seat.rs")).unwrap());
    assert!(problems.is_empty(), "{problems:?}");
    // the guard itself: a reading that counts by hand is found
    let by_hand = "pub fn acceptance_on_rest() -> Option<bool> {\n    let er = cx.election_rows(a, p);\n    Some(ranked(er) == me)\n}\n";
    assert_eq!(rest_reads(by_hand).len(), 3);
}
