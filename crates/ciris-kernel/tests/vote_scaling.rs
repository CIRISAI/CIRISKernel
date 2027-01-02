//! An election and the lock cost what their room's own rows cost (CC 4.5.13).
//!
//! A room of `n` persons whose one moderator lays the duty down; every person ballots (all first choice `m1`); `m1` signs the acceptance,
//! which the early close lets conclude with no landing; then `m1`, now the moderator, admits one more person (its proposal, the joiner's
//! acceptance and the counted offer: three rows the lock reads, each over a past in which the founding's holder has laid the duty down, so
//! no shortcut answers and the seats are read). The work is COUNTED at the row (how often a row's kind is read: the same on every machine,
//! the Ctx's work on its copied sub-sets included), for rooms of 2, 4, 8 and 16:
//! - with the lock read, no more than one and a half times the reads with the lock off, at every size;
//!   (what the room's own rows cost grows as it does without the lock: 4.1 times from 8 to 16 persons, the cost of the count, not the lock's).

use crate::common;
use ciris_kernel::layers::Past;
use ciris_kernel::seat::{conclude, EarlyClose, LockLaw, Obj, Seats};
use common::*;
use std::collections::BTreeMap;

fn room(n: usize) -> Vec<TRow> {
    let hex = format!("{:064x}", 7);
    let obj = format!("[-16,\"{hex}\"]");
    let m = |i: usize| format!("\"m{i}\"");
    let list = |f: &dyn Fn(usize) -> String| (0..n).map(f).collect::<Vec<_>>().join(",");
    let mut rows = vec![format!(
        "{{\"conf\":\"self\",\"consensus_protocol\":\"majority\",\"cosigners\":[{}],\"duty_holders\":[[\"moderate\",[\"m0\"]]],\
         \"family\":\"offer\",\"id\":\"g\",\"kind\":\"offer\",\"names\":[],\"obj\":{obj},\"on\":[{}],\"scope\":\"member\",\
         \"signer\":\"m0\",\"to\":[{}]}}",
        (1..n).map(m).collect::<Vec<_>>().join(","),
        list(&|i| format!("[\"seat\",\"m{i}\",\"member\",\"g\"]")),
        list(&m)
    )];
    rows.push("{\"family\":\"withdraw\",\"id\":\"lm\",\"kind\":\"withdraw\",\"names\":[\"g\"],\"scope\":\"moderate\",\"signer\":\"m0\",\"target\":\"g\"}".to_string());
    let e = "[\"election\",\"g\",[\"g\"]]";
    for i in 0..n {
        rows.push(format!(
            "{{\"family\":\"ballot\",\"id\":\"b{i}\",\"kind\":\"ballot\",\"names\":[\"lm\"],\"of\":{e},\"ranking\":[\"m1\"],\"signer\":\"m{i}\"}}"
        ));
    }
    let set = list(&|i| format!("\"b{i}\""));
    rows.push(format!(
        "{{\"conf\":\"group\",\"family\":\"offer\",\"head\":[\"g\"],\"id\":\"ec\",\"kind\":\"offer\",\"names\":[{set},\"lm\",\"g\"],\
         \"obj\":{obj},\"of\":{e},\"on\":[[\"seat\",\"m1\",\"moderate\",\"g\"]],\"policy\":\"moderator_election\",\"scope\":\"moderate\",\
         \"set\":[{set}],\"signer\":\"m1\",\"to\":[\"m1\"]}}"
    ));
    // the new moderator admits a person: proposal, the joiner's acceptance, the counted offer (every member cosigns), at the seating
    rows.push(format!(
        "{{\"asserted_at\":0,\"expires_at\":1000000,\"family\":\"proposal\",\"head\":[\"ec\"],\"id\":\"px\",\"kind\":\"proposal\",\"names\":[\"ec\"],\
         \"obj\":{obj},\"role\":null,\"signer\":\"m1\",\"to\":[\"x\"]}}"
    ));
    rows.push(format!(
        "{{\"answers\":\"px\",\"family\":\"accept\",\"id\":\"pax\",\"kind\":\"accept\",\"names\":[\"px\"],\"obj\":{obj},\"of\":null,\
         \"on\":[[\"seat\",\"x\",\"member\",\"g\"]],\"scope\":\"member\",\"signer\":\"x\"}}"
    ));
    rows.push(format!(
        "{{\"asserted_at\":1,\"conf\":\"group\",\"cosigners\":[{}],\"family\":\"offer\",\"head\":[\"ec\"],\"id\":\"ax\",\"kind\":\"offer\",\
         \"names\":[\"ec\",\"pax\"],\"obj\":{obj},\"on\":[[\"seat\",\"x\",\"member\",\"g\"]],\"policy\":\"community_invite\",\"scope\":\"member\",\
         \"signer\":\"m1\",\"to\":[\"x\"]}}",
        list(&m)
    ));
    let mut refs = BTreeMap::new();
    refs.insert(format!("-16|{hex}"), "g".to_string());
    rows_with_refs(parse(&format!("[{}]", rows.join(","))).arr(), &refs)
}

/// The reads of the whole conclusion with the lock read or not, and whether the winner is seated and the person admitted.
fn run(n: usize, lock: LockLaw) -> (u64, bool, bool) {
    let mut law = law_of(fixture("seat.json").at("law"));
    law.lock = lock;
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    law.early_close = EarlyClose::On;
    let spec = ElectCut;
    let rows = room(n);
    reset_row_reads();
    let c = conclude(rows.iter(), &law, &spec, &|_: &Past<'_, '_, TRow>| true, None);
    let reads = row_reads();
    let seats = Seats::new(&c, &law, &spec, None);
    let g = Obj::Row("g".to_string());
    (reads, seats.holders("duty", &g, None).contains("m1"), seats.holders("member", &g, None).contains("x"))
}

#[test]
fn an_election_and_the_lock_cost_what_their_rooms_rows_cost() {
    for n in [2usize, 4, 8, 16] {
        let ((off, seated_off, joined_off), (on, seated, joined)) = (run(n, LockLaw::NotRead), run(n, LockLaw::AsText));
        eprintln!(
            "vote_scaling: a room of {n:>2} persons, {:>3} rows: {off} reads with the lock off, {on} with it read",
            n + 6
        );
        assert!(
            seated && seated_off && joined && joined_off,
            "a room of {n}: the winner is seated and the person admitted (else this measures nothing)"
        );
        assert!(
            2 * on <= 3 * off,
            "a room of {n}: {on} reads with the lock read, more than one and a half times {off}"
        );
    }
}
