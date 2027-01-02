//! The reasons of the yes-or-no functions, as the Constitution's tokens (`models/causal_kernel/check_token_reasons.py`, fixture `token_reasons.json`):
//! `key_end::well_formed_why` and `accord_halt::HaltState::admission_why`. The yes-or-no functions answer as before.

use crate::common;
use ciris_kernel::accord_halt::HaltState;
use ciris_kernel::key_end::{well_formed, well_formed_why, EndRule};
use common::*;

#[test]
fn token_reasons() {
    let fx = fixture("token_reasons.json");
    let ceil = fx.at("ceil").i();
    let required = fx.at("required").str_set();
    let forbidden = fx.at("forbidden").str_set();
    let (mut cases, mut bad) = (0, 0);
    for c in fx.at("records").arr() {
        let mut rows = rows_of(std::slice::from_ref(c.at("row")));
        let r = &mut rows[0];
        let typ = r.fs("typ").unwrap_or("").to_string();
        let room = r.f("room").is_some_and(|x| x.b());
        r.end = if forbidden.contains(&typ) {
            EndRule::Forbidden
        } else if required.contains(&typ) && !room {
            EndRule::Required
        } else {
            EndRule::Optional
        };
        let got = well_formed_why(&*r, ceil).err().map(|w| w.as_str());
        let want = c.at("want").opt_s();
        cases += 1;
        if got != want.as_deref() || well_formed(&*r, ceil) != want.is_none() {
            bad += 1;
            eprintln!("{}: {got:?}, want {want:?}", c.at("name").s());
        }
    }
    for h in fx.at("halts").arr() {
        let st = h.at("state").arr();
        let state = match st[0].s() {
            "unreached" => HaltState::Unreached,
            "waits" => HaltState::Waits,
            "latch" => HaltState::ToLatch,
            "stands" => HaltState::Stands(if st[1].is_null() { None } else { Some(st[1].i() as u64) }),
            "lapsed" => HaltState::Lapsed,
            "resumed" => HaltState::Resumed,
            w => panic!("state {w}"),
        };
        let got = state.admission_why().map(|w| w.as_str());
        let want = h.at("want").opt_s();
        cases += 1;
        if got != want.as_deref() || state.pauses() != want.is_some() {
            bad += 1;
            eprintln!("{state:?}: {got:?}, want {want:?}");
        }
    }
    report("the reasons of the yes-or-no functions (check_token_reasons.py)", cases, bad);
    assert_eq!(bad, 0);
}
