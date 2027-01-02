//! Differential (kernel 0.11.0): which of two persons' rooms of two is the chat (`proofs/TwoRoom.lean`) against
//! `models/causal_kernel/check_one_chat.py` (fixture `one_chat.json`): the full room founded last, then the greatest id; start over; a leaving, a
//! removal, a seating again; a third person; equal dates; a device of a person; the halves; a private room's voices given, partly given, not given;
//! a date missing; two founding rows for one room; two devices that each hold one room. Every case in the fixture's row orders.
#![allow(clippy::type_complexity)]

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::one_chat::{chat, Facts, Missing};
use ciris_kernel::seat::seat_rule;
use ciris_kernel::window;
use common::*;
use std::collections::BTreeMap;

fn in_order(rows: &[TRow], order: &[String]) -> Vec<TRow> {
    order.iter().map(|id| rows.iter().find(|r| &r.id == id).unwrap_or_else(|| panic!("row {id}")).clone()).collect()
}

struct Law {
    law: ciris_kernel::seat::SeatLaw,
    windows: BTreeMap<String, window::WindowSpec<i64>>,
}

fn law() -> Law {
    let fx = fixture("seat.json");
    Law { law: law_of(fx.at("law")), windows: windows_of(fx.at("windows")) }
}

fn concluded<'a>(rows: &'a [TRow], l: &Law) -> ciris_kernel::layers::Concluded<'a, TRow> {
    conclude(
        kept(rows, |_| true),
        |p| match window::rule(p, &|w| l.windows.get(w).cloned(), &l.law, &DictCut) {
            Some(v) => v,
            None => seat_rule(p, &l.law, &DictCut, &|_| true),
        },
        None,
    )
}

fn facts_of(case: &J) -> Facts<String, String> {
    let mut f = Facts::new();
    for e in case.at("voices").arr() {
        let v = e.strs();
        f.voice(v[0].clone(), v[1].clone(), v[2].clone());
    }
    f
}

// the unread list in the fixture's flat form: [room, [[kind, args...]]]
fn unread_word(u: &[(String, Vec<Missing<String, String>>)]) -> Vec<(String, Vec<Vec<String>>)> {
    u.iter()
        .map(|(r, ms)| {
            let ms = ms
                .iter()
                .map(|m| match m {
                    Missing::Rivals(ids) => std::iter::once("rivals".to_string()).chain(ids.iter().cloned()).collect(),
                    Missing::Founding(x) => vec!["founding".to_string(), x.clone()],
                    Missing::Voice { room, person } => vec!["voice".to_string(), room.clone(), person.clone()],
                    Missing::Date(x) => vec!["date".to_string(), x.clone()],
                    Missing::Person { room, key } => vec!["person".to_string(), room.clone(), key.clone()],
                    _ => vec!["other".to_string()],
                })
                .collect();
            (r.clone(), ms)
        })
        .collect()
}

fn want_unread(case: &J) -> Vec<(String, Vec<Vec<String>>)> {
    case.at("unread")
        .arr()
        .iter()
        .map(|e| (e.arr()[0].s().to_string(), e.arr()[1].arr().iter().map(|m| m.strs()).collect()))
        .collect()
}

fn want_third(case: &J) -> Vec<(String, Vec<String>)> {
    case.at("third").arr().iter().map(|e| (e.arr()[0].s().to_string(), e.arr()[1].strs())).collect()
}

#[test]
fn which_room_is_the_chat() {
    let fx = fixture("one_chat.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let facts = facts_of(case);
        let (a, b) = (case.at("a").s().to_string(), case.at("b").s().to_string());
        for order in case.at("orders").arr() {
            let rs = in_order(&rows, &order.strs());
            let c = concluded(&rs, &l);
            let got = chat(&c, &l.law, &DictCut, &a, &b, &facts);
            n += 1;
            let same = got.chat.iter().cloned().collect::<Vec<_>>() == case.at("chat").strs()
                && got.rooms == case.at("rooms").strs()
                && got.open == case.at("open").strs()
                && got.half == case.at("half").strs()
                && unread_word(&got.unread) == want_unread(case)
                && got.third.iter().map(|(r, ks)| (r.clone(), ks.clone())).collect::<Vec<_>>() == want_third(case);
            if !same {
                bad += 1;
                eprintln!(
                    "  {}: crate chat {:?} rooms {:?} open {:?} half {:?} unread {:?}; model chat {:?} rooms {:?} open {:?} half {:?} unread {:?}",
                    case.at("name").s(),
                    got.chat,
                    got.rooms,
                    got.open,
                    got.half,
                    unread_word(&got.unread),
                    case.at("chat").strs(),
                    case.at("rooms").strs(),
                    case.at("open").strs(),
                    case.at("half").strs(),
                    want_unread(case)
                );
            }
        }
    }
    report("which of two persons' rooms of two is the chat (check_one_chat.py)", n, bad);
    assert_eq!(bad, 0);
}

// an unset voice never takes a private room out of the open ones, and never makes it the chat
#[test]
fn an_unread_voice_is_never_quietly_out() {
    let fx = fixture("one_chat.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        if !case.at("voices").arr().is_empty() {
            continue;
        }
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let (a, b) = (case.at("a").s().to_string(), case.at("b").s().to_string());
        let c = concluded(&rows, &l);
        let got = chat(&c, &l.law, &DictCut, &a, &b, &Facts::new());
        let voiceless: Vec<&String> = got
            .unread
            .iter()
            .filter(|(_, ms)| ms.iter().any(|m| matches!(m, Missing::Voice { .. })))
            .map(|(r, _)| r)
            .collect();
        for r in voiceless {
            n += 1;
            if got.chat.as_ref() == Some(r) || got.half.contains(r) || got.rooms.contains(r) {
                bad += 1;
                eprintln!("  {}: room {r} with no voice given is read as read", case.at("name").s());
            }
        }
    }
    report("an unread private-room voice never takes a room out of the open ones", n, bad);
    assert_eq!(bad, 0);
}
