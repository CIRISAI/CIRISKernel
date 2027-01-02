//! A window's length the instant cannot hold is NOT elapsed (`lone_elapsed(.., None)`): a candidate's grace that overflows in the caller's
//! ticks never passes the candidate over, whatever the landing says. The same election with the record's default grace passes the silent
//! candidate over and seats the second choice; with a grace of 9.3e15 seconds at a thousand ticks a second (more than an i64 holds) it
//! does not, and the winner (the silent candidate) is not the one who signed.

use crate::common;
use ciris_kernel::layers::{conclude, kept, Past};
use ciris_kernel::seat::{seat_rule, EarlyClose, LockLaw, Obj, Seats};
use common::*;
use std::collections::BTreeMap;

fn world(grace: Option<i64>) -> Vec<TRow> {
    let hex = format!("{:064x}", 9);
    let obj = format!("[-16,\"{hex}\"]");
    let e = "[\"election\",\"g\",[\"g\"]]";
    let g_grace = grace.map(|s| format!(",\"election_grace_secs\":{s}")).unwrap_or_default();
    let rows = vec![
        format!("{{\"conf\":\"self\",\"consensus_protocol\":\"majority\",\"cosigners\":[\"m1\",\"m2\"],\"duty_holders\":[[\"moderate\",[\"m0\"]]],\"family\":\"offer\",\"id\":\"g\",\"kind\":\"offer\",\"names\":[],\"obj\":{obj},\"on\":[[\"seat\",\"m0\",\"member\",\"g\"],[\"seat\",\"m1\",\"member\",\"g\"],[\"seat\",\"m2\",\"member\",\"g\"]],\"scope\":\"member\",\"signer\":\"m0\",\"to\":[\"m0\",\"m1\",\"m2\"]{g_grace}}}"),
        "{\"family\":\"withdraw\",\"id\":\"lm\",\"kind\":\"withdraw\",\"names\":[\"g\"],\"scope\":\"moderate\",\"signer\":\"m0\",\"target\":\"g\"}".into(),
        format!("{{\"family\":\"ballot\",\"id\":\"b0\",\"kind\":\"ballot\",\"names\":[\"lm\"],\"of\":{e},\"ranking\":[\"m2\",\"m1\"],\"signer\":\"m0\"}}"),
        format!("{{\"family\":\"ballot\",\"id\":\"b1\",\"kind\":\"ballot\",\"names\":[\"lm\"],\"of\":{e},\"ranking\":[\"m2\",\"m1\"],\"signer\":\"m1\"}}"),
        format!("{{\"at\":0,\"cand\":null,\"eid\":{e},\"family\":\"ewin\",\"id\":\"wh\",\"kind\":\"ewin\",\"names\":[\"g\"],\"signer\":\"m1\"}}"),
        "{\"at\":86400000,\"eid\":null,\"family\":\"eland\",\"held\":\"wh\",\"id\":\"wl\",\"kind\":\"eland\",\"names\":[\"wh\"],\"signer\":\"m1\"}".into(),
        format!("{{\"at\":0,\"cand\":\"m2\",\"eid\":{e},\"family\":\"ewin\",\"id\":\"gh\",\"kind\":\"ewin\",\"names\":[\"g\"],\"signer\":\"m1\"}}"),
        "{\"at\":86400000,\"eid\":null,\"family\":\"eland\",\"held\":\"gh\",\"id\":\"gl\",\"kind\":\"eland\",\"names\":[\"gh\"],\"signer\":\"m1\"}".into(),
        format!("{{\"conf\":\"group\",\"family\":\"offer\",\"head\":[\"g\"],\"id\":\"ec\",\"kind\":\"offer\",\"names\":[\"b0\",\"b1\",\"lm\",\"g\",\"wl\",\"gl\"],\"obj\":{obj},\"of\":{e},\"on\":[[\"seat\",\"m1\",\"moderate\",\"g\"]],\"policy\":\"moderator_election\",\"scope\":\"moderate\",\"set\":[\"b0\",\"b1\"],\"signer\":\"m1\",\"to\":[\"m1\"]}}"),
    ];
    let mut refs = BTreeMap::new();
    refs.insert(format!("-16|{hex}"), "g".to_string());
    rows_with_refs(parse(&format!("[{}]", rows.join(","))).arr(), &refs)
}

fn seated(grace: Option<i64>) -> bool {
    let mut law = law_of(fixture("seat.json").at("law"));
    law.lock = LockLaw::AsText;
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    law.early_close = EarlyClose::Off;
    law.ticks_per_second = 1000;
    let spec = ElectCut;
    let rows = world(grace);
    let c = conclude(kept(&rows, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &spec, &|_| true), None);
    Seats::new(&c, &law, &spec, None).holders("duty", &Obj::Row("g".to_string()), None).contains("m1")
}

#[test]
fn a_grace_the_ticks_cannot_hold_passes_nobody_over() {
    assert!(seated(None), "with the default grace the silent candidate is passed over and the second choice is seated");
    assert!(seated(Some(86_400)), "a stated grace of a day is the same");
    assert!(
        !seated(Some(9_300_000_000_000_000)),
        "a grace that overflows in ticks never elapses: the silent candidate is not passed over"
    );
}
