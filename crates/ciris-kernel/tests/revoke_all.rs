//! A revocation with no `revoked_after` is revoke-all (CC 2.4.1.1), against `models/causal_kernel/check_revoke_all.py`
//! (fixture `revoke_all.json`): `KeyEndRow::revocation` returns `(key, None)`, and `key_end::{live, ended, counts_by,
//! counts_for, revoked_at, record_in_force, bytes_retained}` read it, with the minimum across several revocations.

use crate::common;
use ciris_kernel::key_end::{
    bytes_retained, conclude_rule, counts_by, counts_for, ended, live, own_row, record_in_force, revoked_at,
    well_formed, EndRule,
};
use ciris_kernel::layers::{conclude, kept};
use common::*;
use std::collections::BTreeSet;

#[test]
fn revoke_all_cases() {
    let fx = fixture("revoke_all.json");
    let ceil = fx.at("ceil").i();
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("cases").arr() {
        let mut rows = rows_of(case.at("rows").arr());
        for r in rows.iter_mut() {
            if r.kind == "rec" {
                let typ = r.fs("typ").unwrap_or("").to_string();
                let room = r.f("room").is_some_and(|x| x.b());
                r.end = if typ == "user" || typ == "accord_holder" {
                    EndRule::Forbidden
                } else if (typ == "node" || typ == "agent") && !room {
                    EndRule::Required
                } else {
                    EndRule::Optional
                };
            }
        }
        let c = conclude(kept(&rows, |r| well_formed(r, ceil)), conclude_rule, None);
        for a in case.at("asks").arr() {
            let q = a.at("ask").arr();
            let want = a.at("want");
            let s = |i: usize| q[i].s().to_string();
            let row = |i: usize| c.g.idx(&s(i));
            let (got, ok): (String, bool) = match q[0].s() {
                "live" => (live(&c, &s(1), q[2].i()).to_string(), want.b() == live(&c, &s(1), q[2].i())),
                "ended" => (ended(&c, &s(1), q[2].i()).to_string(), want.b() == ended(&c, &s(1), q[2].i())),
                "counts" => {
                    let g = row(1).is_some_and(|i| counts_by(&c, i, &s(2)));
                    (g.to_string(), want.b() == g)
                }
                "counts_final" => {
                    let fin: BTreeSet<String> = q[3].str_set();
                    let g = row(1).is_some_and(|i| counts_for(&c, i, &s(2), None, &fin, &BTreeSet::new()));
                    (g.to_string(), want.b() == g)
                }
                "revoked" => {
                    let at = if q[2].is_null() { None } else { Some(q[2].i()) };
                    let g = revoked_at(&c, &s(1), at);
                    (g.to_string(), want.b() == g)
                }
                "in_force" => {
                    let g = record_in_force(&c, &s(1), q[2].i());
                    (g.to_string(), want.b() == g)
                }
                "bytes" => {
                    let g = sorted_ids(bytes_retained(&c, q[1].i()).iter().map(|&i| &c.g.row(i).id));
                    (format!("{g:?}"), g == want.strs())
                }
                other => panic!("ask {other}"),
            };
            n += 1;
            if !ok {
                bad += 1;
                eprintln!(
                    "{}: {:?} crate {got}",
                    case.at("name").s(),
                    q.iter().map(|x| format!("{x:?}")).collect::<Vec<_>>()
                );
            }
        }
    }
    report("a key's revocation with no revoked_after is revoke-all (check_revoke_all.py case table)", n, bad);
    assert_eq!(bad, 0);
}

/// The reader's own line reads revoke-all too (`key_end::own_row`): under a presented bound the key's row in the
/// revocation's past is its own row and the later one is not; under revoke-all neither is, though both are in its past.
#[test]
fn revoke_all_own_row() {
    let fx = fixture("revoke_all.json");
    let ceil = fx.at("ceil").i();
    let cases = fx.at("cases").arr();
    for (ci, want) in [(0usize, [true, false]), (1, [false, false])] {
        let mut rows = rows_of(cases[ci].at("rows").arr());
        for r in rows.iter_mut() {
            if r.kind == "rec" {
                r.end = EndRule::Required;
            }
        }
        let c = conclude(kept(&rows, |r| well_formed(r, ceil)), conclude_rule, None);
        let k = "K".to_string();
        for (id, w) in ["a1", "a2"].iter().zip(want) {
            let i = c.g.idx(&id.to_string()).expect("row");
            assert_eq!(own_row(&c, i, &k, &BTreeSet::new()), w, "{}: {id}", cases[ci].at("name").s());
        }
    }
}
