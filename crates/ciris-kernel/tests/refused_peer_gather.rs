//! Differential (kernel 0.12): the gather for a refused peer (CC 3.4) against `models/causal_kernel/check_refused_peer_gather.py` (fixture
//! `refused_peer_gather.json`, written by the model's own `fixture()`): for each case (the cases of `check_refused_peer.py` and random worlds, a few
//! with a row held and not readable or absent), every round of `prepare`, of each part of the known set and of the arriving row: the questions asked
//! (as a set: the order of a round is not the answer's), the ids that answered each, the rows unreadable beside them, the past questions and their
//! answers, and the final answer. The crate gives each round's answers from the fixture's rows, in the order recorded, and asks again.

use crate::common;
use ciris_kernel::refused_peer::{Claim, Facts, RoomKey, Take, WaitOn};
use ciris_kernel::refused_peer_gather::{
    claim, known, prepare, step, touched_by, touched_by_part, yes, Gather, Got, Held, KnownPart, PastAnswer, Prepared,
    Question,
};
use ciris_kernel::seat::Obj;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

type Q = Question<String, String>;

// a name as the fixture writes it: a room's group id is "G.<room>", any other name is an identity key
fn name_of(s: &str) -> Obj<String, String> {
    if s.starts_with("G.") {
        Obj::Row(s.to_string())
    } else {
        Obj::Key(s.to_string())
    }
}

fn question_of(j: &J) -> Q {
    let a = j.arr();
    let x = |i: usize| a[i].s().to_string();
    match a[0].s() {
        "Refusals" => Question::Refusals(x(1)),
        "Row" => Question::Row(x(1)),
        "Ends" => Question::Ends(x(1)),
        "Owners" => Question::Owners(x(1)),
        "Seats" => Question::Seats(x(1)),
        "Roster" => Question::Roster(name_of(&x(1))),
        "RoomRoster" => Question::RoomRoster(name_of(&x(1))),
        "NamersIn" => Question::NamersIn(x(1)),
        "IsNamed" => Question::IsNamed(x(1)),
        "KeyRows" => Question::KeyRows(x(1)),
        "Contacts" => Question::Contacts(x(1)),
        k => panic!("question {k}"),
    }
}

// a question written as the fixture writes it (a name is its string; the roles and families of a vote question are the file's header)
fn render(q: &Q) -> Vec<String> {
    let nm = |o: &Obj<String, String>| match o {
        Obj::Row(i) | Obj::Key(i) => i.clone(),
    };
    let v = |k: &str, x: String| vec![k.to_string(), x];
    match q {
        Question::Refusals(k) => v("Refusals", k.clone()),
        Question::Row(i) => v("Row", i.clone()),
        Question::Ends(i) => v("Ends", i.clone()),
        Question::Owners(k) => v("Owners", k.clone()),
        Question::Seats(k) => v("Seats", k.clone()),
        Question::Roster(n) => v("Roster", nm(n)),
        Question::RoomRoster(n) => v("RoomRoster", nm(n)),
        Question::NamersIn(i) => vec!["NamersIn".into(), i.clone(), "@roles".into(), "@families".into()],
        Question::IsNamed(i) => v("IsNamed", i.clone()),
        Question::KeyRows(k) => v("KeyRows", k.clone()),
        Question::Contacts(k) => v("Contacts", k.clone()),
        _ => v("other", String::new()),
    }
}

fn facts_of(case: &J) -> Facts<String, String> {
    let mut f: Facts<String, String> = Facts::default();
    let mut map: BTreeMap<String, RoomKey<String>> = BTreeMap::new();
    for e in case.at("room_keys").arr() {
        let (k, v) = (e.arr()[0].s().to_string(), e.arr()[1].s().to_string());
        map.insert(k, if v == "unread" { RoomKey::Unread } else { RoomKey::Person(v) });
    }
    f.room_keys = Some(map);
    for e in case.at("voices").arr() {
        f.voices.insert(e.arr()[0].s().to_string(), e.arr()[1].str_set());
    }
    f.trusted = case.at("trusted").str_set();
    f
}

// a wait as the model writes it
fn wait_word(w: &WaitOn<String, String, String>) -> String {
    match w {
        WaitOn::Row(i) => i.clone(),
        WaitOn::Voice(r) => format!("voice:{r}"),
        WaitOn::VoiceKey(k) => format!("voice_key:{k}"),
        WaitOn::Commit(d) => d.clone(),
        WaitOn::Claim => "claim".to_string(),
        WaitOn::RoomKeys => "room_keys".to_string(),
        _ => "other".to_string(),
    }
}

fn take_word(t: &Take<String, String, String>) -> Vec<String> {
    let s = |x: &str| x.to_string();
    match t {
        Take::Taken => vec![s("taken")],
        Take::NotTaken(i) => vec![s("not_taken"), i.clone()],
        Take::Waits(w) => vec![s("waits"), wait_word(w)],
        _ => vec![s("other")],
    }
}

// what one round asks, as the fixture records it
struct Round<'j> {
    j: &'j J,
    // the ids of the case's rows
    ids: BTreeSet<String>,
}

// the model's step asks Seats, KeyRows and Owners of an object it cannot tell is a row or a key (a plain string): where it is a row id of the case
// the crate, which types the object, asks nothing (nothing is a key by that name: the answer is empty)
fn model_only(q: &J, ids: &BTreeSet<String>) -> bool {
    let a = q.arr();
    matches!(a[0].s(), "Seats" | "KeyRows" | "Owners") && ids.contains(a[1].s())
}

// the same of a question the crate asks, so that the two sets are compared over the same questions (a case may use one word for a key and a row)
fn ids_named(q: &[String], ids: &BTreeSet<String>) -> bool {
    matches!(q[0].as_str(), "Seats" | "KeyRows" | "Owners") && ids.contains(&q[1])
}

// the questions of a round as a set, and its past questions as `row -> the others` (each as a set)
fn asked(
    ids: &BTreeSet<String>,
    qs: &[Q],
    pasts: &[ciris_kernel::refused_peer_gather::PastQuestion<String>],
) -> (BTreeSet<Vec<String>>, BTreeMap<String, BTreeSet<String>>) {
    (
        qs.iter().map(render).filter(|q| !ids_named(q, ids)).collect(),
        pasts.iter().map(|p| (p.row.clone(), p.others.iter().cloned().collect())).collect(),
    )
}

impl Round<'_> {
    fn want(&self) -> (BTreeSet<Vec<String>>, BTreeMap<String, BTreeSet<String>>) {
        let qs = self.j.at("questions").arr().iter().filter(|q| !model_only(q, &self.ids)).map(|q| q.strs()).collect();
        let pasts = self
            .j
            .get("pasts")
            .map(|p| p.arr().iter().map(|e| (e.arr()[0].s().to_string(), e.arr()[1].str_set())).collect())
            .unwrap_or_default();
        (qs, pasts)
    }

    // the answers the store gave, applied to `got`; `rows` are the case's rows, `conc` the ids that concluded
    fn give<'r>(&self, got: &mut Got<'r, TRow>, rows: &'r [TRow], conc: &BTreeSet<String>) {
        let qs = self.j.at("questions").arr();
        let ans = self.j.at("answers").arr();
        let unr = self.j.get("unreadable").map(|u| u.arr().to_vec());
        for (n, q) in qs.iter().enumerate() {
            let q = question_of(q);
            let ids = ans[n].arr();
            if let Question::IsNamed(i) = &q {
                got.give_named(i.clone(), !ids.is_empty());
                continue;
            }
            let held = ids
                .iter()
                .map(|id| {
                    let row = rows.iter().find(|r| r.id == id.s()).unwrap_or_else(|| panic!("row {}", id.s()));
                    Held { row, concluded: conc.contains(&row.id) }
                })
                .collect();
            let unreadable = unr
                .as_ref()
                .map(|u| {
                    u[n].arr().iter().map(|e| (e.arr()[0].s().to_string(), e.arr()[1].str_set())).collect::<Vec<_>>()
                })
                .unwrap_or_default();
            got.give(q, held, unreadable);
        }
        if let Some(ps) = self.j.get("pasts") {
            for e in ps.arr() {
                let (b, others, answers) = (e.arr()[0].s().to_string(), e.arr()[1].strs(), e.arr()[2].arr());
                for (a, v) in others.iter().zip(answers) {
                    let v = match v {
                        J::Str(w) if w == "yes" => PastAnswer::Yes,
                        J::Str(_) => PastAnswer::No,
                        other => PastAnswer::Waits(other.arr()[1].s().to_string()),
                    };
                    got.give_past(b.clone(), a.clone(), v);
                }
            }
        }
    }
}

// the loop a store runs over the recorded rounds: `call` is one gather step; the recorded rounds are asked in order. -> the result of the call that
// is not an Ask, or None where a round differed (reported)
#[allow(clippy::too_many_arguments)]
fn replay<'r, T>(
    name: &str,
    what: &str,
    rounds: &[J],
    got: &mut Got<'r, TRow>,
    rows: &'r [TRow],
    conc: &BTreeSet<String>,
    mut call: impl FnMut(&Got<'r, TRow>) -> Gather<T, String, String>,
    bad: &mut usize,
) -> Option<Gather<T, String, String>> {
    for (n, rd) in rounds.iter().enumerate() {
        let round = Round { j: rd, ids: rows.iter().map(|r| r.id.clone()).collect() };
        match call(got) {
            Gather::Ask { questions, pasts } => {
                if asked(&round.ids, &questions, &pasts) != round.want() {
                    *bad += 1;
                    eprintln!(
                        "  {name}: {what} round {n}: crate asks {:?}, model {:?}",
                        asked(&round.ids, &questions, &pasts),
                        round.want()
                    );
                    return None;
                }
            }
            other => {
                *bad += 1;
                eprintln!("  {name}: {what} round {n}: crate answers where the model asks");
                return Some(other);
            }
        }
        round.give(got, rows, conc);
    }
    // the model has its answer here: a step that still asks reads more than it needs, or never ends
    let last = call(got);
    if let Gather::Ask { questions, pasts } = &last {
        *bad += 1;
        eprintln!("  {name}: {what}: the model answers and the crate still asks {questions:?} {pasts:?}");
    }
    Some(last)
}

#[test]
fn the_gather_is_the_full_readings() {
    let fx = fixture("refused_peer_gather.json");
    let law = seat_law(&fx);
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let conc: BTreeSet<String> = case.at("concluded").str_set();
        let node = case.at("node").s().to_string();
        let facts = facts_of(case);
        // the prepared part
        let mut prep: Got<TRow> = Got::new();
        let pr = case.at("prepare");
        let ready = replay(
            name,
            "prepare",
            pr.at("rounds").arr(),
            &mut prep,
            &rows,
            &conc,
            |g| prepare(&node, &facts, g, &law, &DictCut),
            &mut bad,
        );
        n += 1;
        let prepared: Option<Prepared<String, String>> = match ready {
            Some(Gather::Done(p)) => {
                let got: Vec<Vec<String>> = p.refusals.iter().map(|(i, q)| vec![i.clone(), q.clone()]).collect();
                let want: Vec<Vec<String>> = pr.at("refusals").arr().iter().map(|e| e.strs()).collect();
                if got != want {
                    bad += 1;
                    eprintln!("  {name}: refusals {got:?}, model {want:?}");
                }
                Some(p)
            }
            Some(Gather::Waits(x)) => {
                if pr.at("waits").opt_s().as_deref() != Some(x.as_str()) {
                    bad += 1;
                    eprintln!("  {name}: prepare waits on {x}, model {:?}", pr.at("waits"));
                }
                None
            }
            _ => None,
        };
        // each part of the known set
        for (key, part) in case.at("parts").obj() {
            let kp = match key.split_once('/') {
                None if key == "Person" => KnownPart::Person,
                None if key == "Contacts" => KnownPart::Contacts,
                None => KnownPart::Trusted,
                Some((_, g)) => KnownPart::Room(g.to_string()),
            };
            let mut g: Got<TRow> = Got::new();
            let res = replay(
                name,
                key,
                part.at("rounds").arr(),
                &mut g,
                &rows,
                &conc,
                |g| known(&kp, &node, &facts, g, &law, &DictCut),
                &mut bad,
            );
            n += 1;
            if let Some(Gather::Done(set)) = res {
                if set != part.at("set").str_set() {
                    bad += 1;
                    eprintln!("  {name}: known {key}: crate {set:?}, model {:?}", part.at("set").str_set());
                }
            }
        }
        // the arriving row
        if let Some(st) = case.get("step") {
            let arriving = rows.iter().find(|r| r.id == case.at("arriving").s()).expect("the arriving row");
            let concluded = conc.contains(&arriving.id);
            let res = replay(
                name,
                "step",
                st.at("rounds").arr(),
                &mut prep,
                &rows,
                &conc,
                |g| step(&node, arriving, concluded, &facts, g, &law, &DictCut, None),
                &mut bad,
            );
            n += 1;
            if let Some(Gather::Done(t)) = &res {
                if take_word(t) != st.at("answer").strs() {
                    bad += 1;
                    eprintln!("  {name}: answer {:?}, model {:?}", take_word(t), st.at("answer").strs());
                }
            }
            // a kept prepared part gives the same answer as one read from the answers
            if let (Some(p), Some(Gather::Done(t))) = (&prepared, &res) {
                if let Gather::Done(t2) = step(&node, arriving, concluded, &facts, &prep, &law, &DictCut, Some(p)) {
                    if take_word(&t2) != take_word(t) {
                        bad += 1;
                        eprintln!(
                            "  {name}: a kept prepared part answers {:?}, read from the answers {:?}",
                            take_word(&t2),
                            take_word(t)
                        );
                    }
                }
            }
        }
    }
    report("the gather is the full reading's (check_refused_peer_gather.py)", n, bad);
    assert_eq!(bad, 0);
}

// 1.5 from the prepared part alone, and the questions a landed row touches
#[test]
fn the_prepared_part_answers_the_claim_and_the_yes() {
    let fx = fixture("refused_peer_gather.json");
    let law = seat_law(&fx);
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr().iter().take(40) {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let conc: BTreeSet<String> = case.at("concluded").str_set();
        let node = case.at("node").s().to_string();
        let facts = facts_of(case);
        let mut got: Got<TRow> = Got::new();
        let mut scratch = 0usize;
        let ready = replay(
            case.at("name").s(),
            "prepare",
            case.at("prepare").at("rounds").arr(),
            &mut got,
            &rows,
            &conc,
            |g| prepare(&node, &facts, g, &law, &DictCut),
            &mut scratch,
        );
        let Some(Gather::Done(p)) = ready else { continue };
        for (_, peer) in &p.refusals {
            n += 1;
            let c = claim(&node, &facts, &got, &law, &DictCut, &Claim::Person(peer.clone()));
            let y = yes(&node, &facts, &got, &law, &DictCut, peer);
            if !matches!(c, Gather::Done(ciris_kernel::refused_peer::RoomKeyAnswer::Refuses(_)))
                || !matches!(y, Gather::Done(ciris_kernel::refused_peer::Yes::Ended(_)))
            {
                bad += 1;
                eprintln!("  {}: a refused peer's claim or yes is not refused", case.at("name").s());
            }
        }
        // a landed row touches the questions it names: a refusal row touches Refusals(node)
        for r in rows.iter().filter(|r| r.family.as_deref() == Some("config:refused_peer")) {
            n += 1;
            if !touched_by::<TRow>(&Question::Refusals(node.clone()), r)
                || touched_by_part::<TRow>(&KnownPart::Trusted, r)
            {
                bad += 1;
                eprintln!("  {}: a refusal row does not touch Refusals(node)", case.at("name").s());
            }
        }
    }
    report("the prepared part answers 1.5 and says what a row touches", n, bad);
    assert_eq!(bad, 0);
}

// 1.4: bytes are refused only where every row that commits to them is not taken
#[test]
fn bytes_are_refused_only_where_every_committing_row_is_not_taken() {
    use ciris_kernel::refused_peer::Bytes;
    use ciris_kernel::refused_peer_gather::bytes_of;
    type T = Take<String, String, String>;
    let d = "d1".to_string();
    let m = |v: Vec<(&str, T)>| -> BTreeMap<String, T> { v.into_iter().map(|(k, t)| (k.to_string(), t)).collect() };
    let nt = |i: &str| Take::NotTaken(i.to_string());
    let w = |i: &str| Take::Waits(WaitOn::Row(i.to_string()));
    assert_eq!(bytes_of::<TRow>(&d, &m(vec![])), Bytes::Waits(WaitOn::Commit(d.clone())));
    assert_eq!(bytes_of::<TRow>(&d, &m(vec![("a", nt("r2")), ("b", Take::Taken)])), Bytes::Taken);
    assert_eq!(
        bytes_of::<TRow>(&d, &m(vec![("a", nt("r1")), ("b", w("x")), ("c", w("w"))])),
        Bytes::Waits(WaitOn::Row("w".into()))
    );
    assert_eq!(bytes_of::<TRow>(&d, &m(vec![("a", nt("r2")), ("b", nt("r1"))])), Bytes::Refused("r1".into()));
}

// A question's answer is the rows the store's index returns. Over the fixture's own stores (the rounds of every case are the model's store's answers),
// a row in an answer is a row whose removal changes it: `touched_by` must say so for each question kind. (A row that LANDS is the same row seen the
// other way: it enters the answer it is in.)
#[test]
fn a_row_in_an_answer_touches_its_question() {
    let fx = fixture("refused_peer_gather.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let mut rounds: Vec<&J> = case.at("prepare").at("rounds").arr().iter().collect();
        for part in case.at("parts").obj().values() {
            rounds.extend(part.at("rounds").arr());
        }
        if let Some(st) = case.get("step") {
            rounds.extend(st.at("rounds").arr());
        }
        for rd in rounds {
            for (q, ids) in rd.at("questions").arr().iter().zip(rd.at("answers").arr()) {
                let q = question_of(q);
                if matches!(q, Question::IsNamed(_)) {
                    continue; // yes or no, not rows: its answer rests on the known set (see the next test)
                }
                for id in ids.arr() {
                    let row = rows.iter().find(|r| r.id == id.s()).unwrap_or_else(|| panic!("row {}", id.s()));
                    n += 1;
                    if !touched_by::<TRow>(&q, row) {
                        bad += 1;
                        eprintln!(
                            "  {}: {:?} is in the answer to {:?} and does not touch it",
                            case.at("name").s(),
                            row.id,
                            render(&q)
                        );
                    }
                }
            }
        }
    }
    report("a row in an answer touches its question", n, bad);
    assert_eq!(bad, 0);
}

// Each part of the known set, read by the full reading over a store: remove each row in turn; where the set changes, `touched_by_part` must say the
// row may change it, and `IsNamed` (which rests on the known set) must be touched by it too.
#[test]
fn a_row_that_changes_the_known_set_touches_every_part() {
    use ciris_kernel::graph::Graph;
    use ciris_kernel::layers::Concluded;
    use ciris_kernel::refused_peer::Reader;
    let fx = fixture("refused_peer_gather.json");
    let law = seat_law(&fx);
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let all = rows_with_refs(case.at("rows").arr(), &refs);
        let conc: BTreeSet<String> = case.at("concluded").str_set();
        let node = case.at("node").s().to_string();
        let facts = facts_of(case);
        // the store: every row but the arriving one (it is not held)
        let store: Vec<&TRow> = all.iter().filter(|r| r.id != case.at("arriving").s()).collect();
        let read = |without: Option<&str>| -> (BTreeSet<String>, BTreeSet<String>, BTreeSet<String>) {
            let rs: Vec<&TRow> = store.iter().copied().filter(|r| Some(r.id.as_str()) != without).collect();
            let flags: Vec<bool> = rs.iter().map(|r| conc.contains(&r.id)).collect();
            let c = Concluded::with(Graph::new(rs.iter().copied()), Some(flags));
            let rd = Reader::new(&c, &law, &DictCut, &node, &facts);
            let person = rd.known_person();
            let contacts = rd.known_contacts();
            let mut rooms = BTreeSet::new();
            for r in &rs {
                if ciris_kernel::seat::SeatRow::obj(*r) == Some(Obj::Row(r.id.clone())) {
                    rooms.extend(rd.known_room(&r.id));
                }
            }
            (person, contacts, rooms)
        };
        let full = read(None);
        // a row that no other row names (a row that lands, or is erased, later than every row that names it: a row in the middle of a chain is no
        // landing, its successors would be held without it)
        let named: BTreeSet<&String> = store.iter().flat_map(|r| r.names.iter()).collect();
        for r in store.iter().filter(|r| !named.contains(&r.id)).take(60) {
            // the caller's own set: no row changes it
            n += 1;
            if touched_by_part::<TRow>(&KnownPart::Trusted, r) {
                bad += 1;
                eprintln!("  {}: {} touches the caller's own trust set", case.at("name").s(), r.id);
            }
            let less = read(Some(&r.id));
            for (part, changed) in [
                (KnownPart::Person, full.0 != less.0),
                (KnownPart::Contacts, full.1 != less.1),
                (KnownPart::Room("any".to_string()), full.2 != less.2),
            ] {
                if changed {
                    n += 1;
                    if !touched_by_part::<TRow>(&part, r) || !touched_by::<TRow>(&Question::IsNamed("x".to_string()), r)
                    {
                        bad += 1;
                        eprintln!(
                            "  {}: removing {} changes the known set ({part:?}) and it does not touch it",
                            case.at("name").s(),
                            r.id
                        );
                    }
                }
            }
        }
    }
    report("a row that changes the known set touches every part", n, bad);
    assert_eq!(bad, 0);
}

// ---- a store of its own: the gather over every row as the arriving one ------------------------------------------------------------
//
// The recorded rounds replay the model's path. This store answers every question kind from a list of rows with code of its own (not the crate's
// `touched_by`), answers the past exactly (with the rows that link a yes), holds the arriving row out, runs `prepare` and `step` to the end and
// compares with `Reader::take` over the full set. Each row of each case of `refused_peer.json` and of each store of `refused_peer_gather.json`
// is the arriving row in turn, once with the case's facts, once with every fact unset (never Taken where the full reading with the facts says not
// taken or waits).
mod own_store {
    use super::*;
    use ciris_kernel::graph::Graph;
    use ciris_kernel::layers::{conclude, kept, Concluded};
    use ciris_kernel::refused_peer::{Reader, RefusedPeerRow};
    use ciris_kernel::seat::{kind_of, seat_rule, CommunityKind, SeatKind, SeatLaw, SeatRow as _};

    const ROSTER: [&str; 7] = ["offer", "unseat", "proposal", "open", "accept", "decline", "resignation"];
    const VOTES: [&str; 7] = ["answer", "cosign", "decline", "accept", "landing", "receipt", "ballot"];

    fn binding(r: &TRow) -> bool {
        r.kind == "offer" && r.scope.as_deref() == Some("owner")
    }

    fn name_str(o: &Obj<String, String>) -> &str {
        match o {
            Obj::Row(i) | Obj::Key(i) => i,
        }
    }

    pub struct Store<'r> {
        rows: Vec<&'r TRow>,
        conc: BTreeSet<String>,
        known: BTreeSet<String>,
        law: &'r SeatLaw,
    }

    impl<'r> Store<'r> {
        // the store: every row but the arriving one; `known`: the keys the node knows over them, with the host's facts
        pub fn new(
            all: &[&'r TRow],
            conc: &BTreeSet<String>,
            arriving: &str,
            node: &String,
            facts: &Facts<String, String>,
            law: &'r SeatLaw,
        ) -> Self {
            let rows: Vec<&'r TRow> = all.iter().copied().filter(|r| r.id != arriving).collect();
            let flags: Vec<bool> = rows.iter().map(|r| conc.contains(&r.id)).collect();
            let c = Concluded::with(Graph::new(rows.iter().copied()), Some(flags));
            let rd = Reader::new(&c, law, &DictCut, node, facts);
            let keys: BTreeSet<&String> =
                rows.iter().flat_map(|r| std::iter::once(&r.signer).chain(&r.cosigners).chain(&r.to)).collect();
            let known = keys.into_iter().filter(|k| rd.knows(k)).cloned().collect();
            Store { rows, conc: conc.clone(), known, law }
        }

        fn held(&self, r: &'r TRow) -> Held<'r, TRow> {
            Held { row: r, concluded: self.conc.contains(&r.id) }
        }

        fn pick(&self, f: impl Fn(&TRow) -> bool) -> Vec<Held<'r, TRow>> {
            self.rows.iter().copied().filter(|r| f(r)).map(|r| self.held(r)).collect()
        }

        pub fn is_named(&self, id: &str) -> bool {
            self.rows.iter().any(|h| {
                h.id != id
                    && self.conc.contains(&h.id)
                    && h.names.iter().any(|n| n == id)
                    && std::iter::once(&h.signer).chain(&h.cosigners).any(|k| self.known.contains(k))
            })
        }

        pub fn ask(&self, q: &Q) -> Vec<Held<'r, TRow>> {
            let get = |i: &String| self.rows.iter().copied().find(|r| &r.id == i);
            let group = |r: &TRow| match r.m.get("group") {
                Some(J::Str(g)) => Some(g.clone()),
                _ => None,
            };
            match q {
                Question::Refusals(n) => self.pick(|r| {
                    matches!(r.family.as_deref(), Some("config:refused_peer") | Some("config:admission"))
                        // the contract: a refusal row that states no subject is given beside them (no index by subject finds it)
                        && (r.subjects.contains(n) || r.subjects.is_empty())
                }),
                Question::Row(i) => self.pick(|r| &r.id == i),
                Question::Ends(i) => self.pick(|r| r.kind == "withdraw" && r.target.as_ref() == Some(i)),
                Question::Owners(k) => self.pick(|r| binding(r) && r.obj == Some(Obj::Key(k.clone()))),
                Question::Seats(k) => self.pick(|r| {
                    matches!(r.kind.as_str(), "offer" | "unseat")
                        && !binding(r)
                        && (r.to.contains(k) || r.obj == Some(Obj::Key(k.clone())))
                        && (r.scope.as_deref() == Some("registered")
                            || r.obj.as_ref().is_some_and(|o| {
                                matches!(
                                    kind_of(self.law, &get, o),
                                    Some(CommunityKind::SelfRoster) | Some(CommunityKind::Voice)
                                )
                            }))
                }),
                Question::Roster(n) | Question::RoomRoster(n) => {
                    self.pick(|r| ROSTER.contains(&r.kind.as_str()) && group(r).as_deref() == Some(name_str(n)))
                }
                Question::Contacts(k) => self.pick(|r| binding(r) && r.to.contains(k) && r.for_key.is_some()),
                Question::NamersIn(i) => self.pick(|r| {
                    VOTES.contains(&r.kind.as_str()) && (r.of.as_ref() == Some(i) || r.answers.as_ref() == Some(i))
                }),
                Question::KeyRows(k) => self.pick(|r| {
                    matches!(r.kind.as_str(), "rec" | "revoke")
                        && (r.fs("key") == Some(k.as_str()) || r.fs("succ_of") == Some(k.as_str()))
                }),
                _ => Vec::new(),
            }
        }
    }

    // the gather, run to its end against the store; `all` holds every row, the arriving one too
    #[allow(clippy::too_many_arguments)]
    fn gather<'r>(
        store: &Store<'r>,
        all: &[&'r TRow],
        full: &Graph<'r, TRow>,
        node: &String,
        row: &'r TRow,
        concluded: bool,
        facts: &Facts<String, String>,
        law: &SeatLaw,
    ) -> Take<String, String, String> {
        let at = |id: &str| all.iter().position(|r| r.id == id).expect("a row of the store");
        let mut got: Got<TRow> = Got::new();
        for _ in 0..80 {
            match step(node, row, concluded, facts, &got, law, &DictCut, None) {
                Gather::Done(t) => return t,
                Gather::Ask { questions, pasts } => {
                    for q in questions {
                        if let Question::IsNamed(i) = &q {
                            got.give_named(i.clone(), store.is_named(i));
                        } else {
                            let rows = store.ask(&q);
                            got.give(q, rows, Vec::new());
                        }
                    }
                    for p in pasts {
                        for a in &p.others {
                            let yes = full.in_past(at(a), at(&p.row));
                            got.give_past(p.row.clone(), a.clone(), if yes { PastAnswer::Yes } else { PastAnswer::No });
                        }
                    }
                }
                Gather::Waits(x) => return Take::Waits(WaitOn::Row(x)),
                _ => panic!("a gather answer"),
            }
        }
        panic!("the gather does not end");
    }

    // the questions the node's own part rests on, over the whole store
    fn rests<'r>(
        store: &Store<'r>,
        all: &[&'r TRow],
        full: &Graph<'r, TRow>,
        node: &String,
        facts: &Facts<String, String>,
        law: &SeatLaw,
    ) -> BTreeSet<Q> {
        let at = |id: &str| all.iter().position(|r| r.id == id).expect("a row of the store");
        let mut got: Got<TRow> = Got::new();
        for _ in 0..80 {
            match prepare(node, facts, &got, law, &DictCut) {
                Gather::Done(p) => return p.rests_on,
                Gather::Ask { questions, pasts } => {
                    for q in questions {
                        let rows = store.ask(&q);
                        got.give(q, rows, Vec::new());
                    }
                    for p in pasts {
                        for a in &p.others {
                            let yes = full.in_past(at(a), at(&p.row));
                            got.give_past(p.row.clone(), a.clone(), if yes { PastAnswer::Yes } else { PastAnswer::No });
                        }
                    }
                }
                _ => return BTreeSet::new(),
            }
        }
        panic!("prepare does not end");
    }

    // the full reading names a wait on a room not held by the founding row's id, the gather by the group id the row states
    fn named(t: Take<String, String, String>, row: &TRow) -> Take<String, String, String> {
        match (&t, row.row_room(), row.roster_name()) {
            (Take::Waits(WaitOn::Row(x)), Some(Obj::Row(room)), Some(Obj::Row(g))) if *x == room => {
                Take::Waits(WaitOn::Row(g))
            }
            _ => t,
        }
    }

    fn concluded_of<'a>(rows: &'a [TRow], law: &SeatLaw) -> Concluded<'a, TRow> {
        conclude(
            kept(rows, |_| true),
            |p| match p.row().seat_kind() {
                SeatKind::Withdraw => true,
                _ => seat_rule(p, law, &DictCut, &|_| true),
            },
            None,
        )
    }

    // every row as the arriving one: -> (runs, differences)
    fn over(
        name: &str,
        all: &[&TRow],
        conc: &BTreeSet<String>,
        node: &String,
        facts: &Facts<String, String>,
        law: &SeatLaw,
        cap: usize,
    ) -> (usize, usize) {
        let flags: Vec<bool> = all.iter().map(|r| conc.contains(&r.id)).collect();
        let fullc = Concluded::with(Graph::new(all.iter().copied()), Some(flags));
        let rd = Reader::new(&fullc, law, &DictCut, node, facts);
        let stride = all.len().div_ceil(cap).max(1);
        let unset: Facts<String, String> = Facts::default();
        let (mut n, mut bad) = (0usize, 0usize);
        // the rows the node's own part rests on (a refusal, a binding of the node, a change of its person's roster): one that is only arriving is not
        // read yet, while the full reading over the whole set reads it. No other row may differ
        let whole = Store::new(all, conc, "", node, facts, law);
        let own = rests(&whole, all, &fullc.g, node, facts, law);
        for row in all.iter().copied().step_by(stride) {
            if own.iter().any(|q| touched_by(q, row)) {
                continue;
            }
            let want = named(rd.take(&row.id), row);
            let concluded = conc.contains(&row.id);
            for (how, f) in [("facts", facts), ("unset", &unset)] {
                let store = Store::new(all, conc, &row.id, node, f, law);
                let got = named(gather(&store, all, &fullc.g, node, row, concluded, f, law), row);
                n += 1;
                let differs = if how == "facts" { got != want } else { got == Take::Taken && want != Take::Taken };
                // two answers that rightly differ. The keys the node knows are read from the rows HELD, and the arriving row is not held: where it
                // would itself change them (the landing that removes a device), the whole set reads a later state. And a key the rows place as one
                // person's device, that only the host says is also another's room key: with no fact there is nothing left to wait for
                let known_moves = store.known != whole.known;
                let host_only = how == "unset" && name.contains("a device of p1 that the host binds to p4");
                if differs && !known_moves && !host_only {
                    bad += 1;
                    eprintln!(
                        "  {name}: row {} ({how}): gather {:?}, full reading {:?}",
                        row.id,
                        take_word(&got),
                        take_word(&want)
                    );
                }
            }
        }
        (n, bad)
    }

    #[test]
    fn the_gather_over_a_store_of_its_own_is_the_full_reading() {
        let law = seat_law(&fixture("refused_peer_gather.json"));
        let (mut n, mut bad) = (0usize, 0usize);
        // the cases of check_refused_peer.py: concluded as the full reading's own test concludes them
        let fx = fixture("refused_peer.json");
        for case in fx.at("cases").arr() {
            let refs: BTreeMap<String, String> =
                case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let rows = rows_with_refs(case.at("rows").arr(), &refs);
            let c0 = concluded_of(&rows, &law);
            let all: Vec<&TRow> = (0..c0.g.len()).map(|i| c0.g.row(i)).collect();
            let conc: BTreeSet<String> =
                (0..c0.g.len()).filter(|&i| c0.concluded(i)).map(|i| c0.g.row(i).id.clone()).collect();
            let (a, b) =
                over(case.at("name").s(), &all, &conc, &case.at("node").s().to_string(), &facts_of(case), &law, 40);
            n += a;
            bad += b;
        }
        // the stores of check_refused_peer_gather.py
        let fx = fixture("refused_peer_gather.json");
        for case in fx.at("cases").arr() {
            let refs: BTreeMap<String, String> =
                case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let rows = rows_with_refs(case.at("rows").arr(), &refs);
            let all: Vec<&TRow> = rows.iter().collect();
            let (a, b) = over(
                case.at("name").s(),
                &all,
                &case.at("concluded").str_set(),
                &case.at("node").s().to_string(),
                &facts_of(case),
                &law,
                25,
            );
            n += a;
            bad += b;
        }
        report("the gather over a store of its own is the full reading (every row as the arriving one)", n, bad);
        assert_eq!(bad, 0);
    }

    // one gather function run to its end against the store
    fn drive<'r, T>(
        store: &Store<'r>,
        all: &[&'r TRow],
        full: &Graph<'r, TRow>,
        call: impl Fn(&Got<'r, TRow>) -> Gather<T, String, String>,
    ) -> Option<T> {
        let at = |id: &str| all.iter().position(|r| r.id == id).expect("a row of the store");
        let mut got: Got<TRow> = Got::new();
        for _ in 0..80 {
            match call(&got) {
                Gather::Done(t) => return Some(t),
                Gather::Ask { questions, pasts } => {
                    for q in questions {
                        if let Question::IsNamed(i) = &q {
                            got.give_named(i.clone(), store.is_named(i));
                        } else {
                            let rows = store.ask(&q);
                            got.give(q, rows, Vec::new());
                        }
                    }
                    for p in pasts {
                        for a in &p.others {
                            let yes = full.in_past(at(a), at(&p.row));
                            got.give_past(p.row.clone(), a.clone(), if yes { PastAnswer::Yes } else { PastAnswer::No });
                        }
                    }
                }
                _ => return None,
            }
        }
        panic!("the gather does not end");
    }

    // an adapter that does not say which roster a device's change is on: the step, the prepared part and the known set wait or answer as they do
    // with the name; none of them answers something else
    #[test]
    fn a_roster_change_that_does_not_name_its_roster_waits() {
        let law = seat_law(&fixture("refused_peer_gather.json"));
        let (mut n, mut bad, mut waited) = (0usize, 0usize, [0usize; 3]);
        let fx = fixture("refused_peer_gather.json");
        for case in fx.at("cases").arr() {
            let name = case.at("name").s();
            let refs: BTreeMap<String, String> =
                case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let rows = rows_with_refs(case.at("rows").arr(), &refs);
            let mut bare = rows.clone();
            for r in &mut bare {
                if matches!(r.m.get("group"), Some(J::Str(g)) if !g.starts_with("G.")) {
                    r.m.remove("group");
                }
            }
            let conc = case.at("concluded").str_set();
            let node = case.at("node").s().to_string();
            let facts = facts_of(case);
            let (named_rows, bare_rows): (Vec<&TRow>, Vec<&TRow>) = (rows.iter().collect(), bare.iter().collect());
            let full = Graph::new(rows.iter());
            let full_bare = Graph::new(bare.iter());
            let mut judge = |what: usize, with: Option<String>, without: Option<String>| {
                n += 1;
                match (&with, &without) {
                    (_, None) => waited[what] += usize::from(with.is_some()),
                    (a, b) if a == b => {}
                    _ => {
                        bad += 1;
                        eprintln!("  {name}: part {what}: named {with:?}, not named {without:?}");
                    }
                }
            };
            let (a, b) = (
                Store::new(&named_rows, &conc, "", &node, &facts, &law),
                Store::new(&bare_rows, &conc, "", &node, &facts, &law),
            );
            judge(
                0,
                drive(&a, &named_rows, &full, |g| prepare(&node, &facts, g, &law, &DictCut))
                    .map(|p| format!("{:?}", p.refusals)),
                drive(&b, &bare_rows, &full_bare, |g| prepare(&node, &facts, g, &law, &DictCut))
                    .map(|p| format!("{:?}", p.refusals)),
            );
            for part in [KnownPart::Person, KnownPart::Contacts] {
                judge(
                    1,
                    drive(&a, &named_rows, &full, |g| known(&part, &node, &facts, g, &law, &DictCut))
                        .map(|k| format!("{k:?}")),
                    drive(&b, &bare_rows, &full_bare, |g| known(&part, &node, &facts, g, &law, &DictCut))
                        .map(|k| format!("{k:?}")),
                );
            }
            if case.get("step").is_some() {
                let id = case.at("arriving").s();
                let c = conc.contains(id);
                let (a, b) = (
                    Store::new(&named_rows, &conc, id, &node, &facts, &law),
                    Store::new(&bare_rows, &conc, id, &node, &facts, &law),
                );
                let (ra, rb) = (rows.iter().find(|r| r.id == id).unwrap(), bare.iter().find(|r| r.id == id).unwrap());
                let word = |t: Take<String, String, String>| match t {
                    Take::Waits(_) => None,
                    t => Some(format!("{:?}", take_word(&t))),
                };
                judge(
                    2,
                    word(gather(&a, &named_rows, &full, &node, ra, c, &facts, &law)),
                    word(gather(&b, &bare_rows, &full_bare, &node, rb, c, &facts, &law)),
                );
            }
        }
        report("a roster change that does not name its roster waits, and answers nothing else", n, bad);
        assert_eq!(bad, 0);
        assert!(waited.iter().all(|w| *w > 0), "each part waits somewhere: {waited:?}");
    }
}
