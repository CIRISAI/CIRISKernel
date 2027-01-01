//! Differential (kernel 0.10.0): does a node take a row from a peer it refuses (CC 3.4) against
//! `models/causal_kernel/check_refused_peer.py` (fixture `refused_peer.json`): the refusals in force, a row from the peer (a device, a node
//! it owns, a room key the host binds), the five lines still taken, the two requests, bytes, a room key returned and a yes to be shown an
//! address. Every case is replayed in the fixture's row orders, and again with every host fact left at its default, where no answer may turn
//! NotTaken into Taken. A prepared reader answers every row as a fresh one does.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::refused_peer::{Bytes, Claim, Facts, Reader, RoomKey, RoomKeyAnswer, Take, WaitOn, Yes};
use ciris_kernel::seat::{seat_rule, SeatKind, SeatRow as _};
use common::*;
use std::collections::BTreeMap;

type W = WaitOn<String, String, String>;

fn wait(w: &W) -> String {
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
        Take::Waits(w) => vec![s("waits"), wait(w)],
        _ => vec![s("other")],
    }
}

fn in_order(rows: &[TRow], order: &[String]) -> Vec<TRow> {
    order.iter().map(|id| rows.iter().find(|r| &r.id == id).unwrap_or_else(|| panic!("row {id}")).clone()).collect()
}

// one ask of a reader, written as the model writes the answer
fn ask(rd: &Reader<'_, '_, TRow, DictCut>, a: &[String]) -> Vec<String> {
    let s = |x: &str| x.to_string();
    match a[0].as_str() {
        "take" => take_word(&rd.take(&a[1])),
        "bytes" => match rd.bytes(&a[1]) {
            Bytes::Taken => vec![s("taken")],
            Bytes::Refused(i) => vec![s("refused"), i],
            Bytes::Waits(w) => vec![s("waits"), wait(&w)],
            _ => vec![s("other")],
        },
        "claim" => {
            let claim = match a.get(1).map(|x| x.as_str()) {
                None | Some("") => Claim::Nobody,
                Some("unread") => Claim::Unread,
                Some(p) => Claim::Person(p.to_string()),
            };
            match rd.room_key(&claim) {
                RoomKeyAnswer::Returns => vec![s("returns")],
                RoomKeyAnswer::Refuses(i) => vec![s("refuses"), i],
                RoomKeyAnswer::WaitsOnClaim => vec![s("waits"), s("claim")],
                RoomKeyAnswer::Waits(i) => vec![s("waits"), i],
                _ => vec![s("other")],
            }
        }
        _ => match rd.yes(&a[1]) {
            Yes::Stands => vec![s("stands")],
            Yes::Ended(i) => vec![s("ended"), i],
            Yes::Waits(i) => vec![s("waits"), i],
            _ => vec![s("other")],
        },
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
        // a room's voices are a set: one key is written as a string, several as a list
        f.voices.insert(e.arr()[0].s().to_string(), e.arr()[1].str_set());
    }
    // the host's own trust set, where the case states one (line 5: a row named by a held row of a key the node trusts)
    if let Some(t) = case.get("trusted") {
        f.trusted = t.str_set();
    }
    f
}

// the model's ask: ["take", row] or [kind, argument]; a null argument is no claim
fn ask_of(case: &J) -> Vec<String> {
    let a = case.at("ask").arr();
    let mut out = vec![a[0].s().to_string()];
    if let Some(x) = a.get(1) {
        if let Some(s) = x.opt_s() {
            out.push(s);
        }
    }
    out
}

fn concluded<'a>(rows: &'a [TRow], law: &ciris_kernel::seat::SeatLaw) -> ciris_kernel::layers::Concluded<'a, TRow> {
    conclude(
        kept(rows, |_| true),
        |p| match p.row().seat_kind() {
            // a withdrawal concludes as a row: whether it stands is the reading of who may withdraw (the model's own rule)
            SeatKind::Withdraw => true,
            _ => seat_rule(p, law, &DictCut, &|_| true),
        },
        None,
    )
}

#[test]
fn a_node_takes_or_refuses_a_row_from_a_peer() {
    let fx = fixture("refused_peer.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let facts = facts_of(case);
        let node = case.at("node").s().to_string();
        let a = ask_of(case);
        let want = case.at("want").strs();
        for order in case.at("orders").arr() {
            let rs = in_order(&rows, &order.strs());
            let c = concluded(&rs, &law);
            let rd = Reader::new(&c, &law, &DictCut, &node, &facts);
            let got = ask(&rd, &a);
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report("a node takes or refuses a row from a peer (check_refused_peer.py)", n, bad);
    assert_eq!(bad, 0);
}

// every host fact left at its default (no room-key map, no voice bound): where the model says NotTaken or refused, the crate never says taken
#[test]
fn an_unset_fact_never_turns_not_taken_into_taken() {
    let fx = fixture("refused_peer.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    let unset: Facts<String, String> = Facts::default();
    for case in fx.at("cases").arr() {
        let want = case.at("want").strs();
        if !matches!(want[0].as_str(), "not_taken" | "refused" | "refuses" | "ended" | "waits") {
            continue;
        }
        // the one exception: held rows seat this key as a person's device, and only the host says it is also another person's room
        // key. The rows answer whose key it is, so nothing is left to wait for
        if case.at("name").s().contains("a device of p1 that the host binds to p4") {
            continue;
        }
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let c = concluded(&rows, &law);
        let rd = Reader::new(&c, &law, &DictCut, &case.at("node").s().to_string(), &unset);
        let got = ask(&rd, &ask_of(case));
        n += 1;
        if got[0] == "taken" || got[0] == "returns" || got[0] == "stands" {
            bad += 1;
            eprintln!("  {}: with no fact supplied the crate says {got:?}, the model {want:?}", case.at("name").s());
        }
    }
    report("an unset host fact never turns a refusal into a yes", n, bad);
    assert_eq!(bad, 0);
}

// a reader built once answers every row of its set as a reader built for that row alone does, whatever the order it is asked in
#[test]
fn a_prepared_reader_and_a_fresh_one_answer_alike() {
    let fx = fixture("refused_peer.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        if case.at("ask").arr()[0].s() != "take" {
            continue;
        }
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let facts = facts_of(case);
        let node = case.at("node").s().to_string();
        let c = concluded(&rows, &law);
        let prepared = Reader::new(&c, &law, &DictCut, &node, &facts);
        let mut ids: Vec<String> = c.cs().iter().map(|&i| c.g.row(i).id.clone()).collect();
        ids.sort();
        ids.reverse();
        for id in ids {
            let fresh = Reader::new(&c, &law, &DictCut, &node, &facts);
            n += 1;
            if prepared.take(&id) != fresh.take(&id) {
                bad += 1;
                eprintln!(
                    "  {}: row {id}: prepared {:?}, fresh {:?}",
                    case.at("name").s(),
                    prepared.take(&id),
                    fresh.take(&id)
                );
            }
        }
    }
    report("a prepared reader and a fresh one answer alike", n, bad);
    assert_eq!(bad, 0);
}

// with no refusal in force every row is taken and the graph is not walked: the answer is the same for a row the set does not hold only by waiting
#[test]
fn with_no_refusal_in_force_every_held_row_is_taken() {
    let fx = fixture("refused_peer.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows: Vec<TRow> = rows_with_refs(case.at("rows").arr(), &refs)
            .into_iter()
            .filter(|r| !matches!(r.family.as_deref(), Some("config:refused_peer") | Some("config:admission")))
            .collect();
        let c = concluded(&rows, &law);
        let facts: Facts<String, String> = Facts::default();
        let rd = Reader::new(&c, &law, &DictCut, &case.at("node").s().to_string(), &facts);
        assert!(rd.refusals().is_empty());
        for &i in c.cs() {
            n += 1;
            if rd.take(&c.g.row(i).id) != Take::Taken {
                bad += 1;
            }
        }
    }
    report("with no refusal in force every held row is taken", n, bad);
    assert_eq!(bad, 0);
}
