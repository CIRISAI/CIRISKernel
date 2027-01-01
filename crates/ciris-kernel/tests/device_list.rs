//! Which rows of a person's device list a peer is owed (`seat::device_list_owed`), against
//! `models/causal_kernel/check_device_list.py` (fixture `device_list.json`): the founding rows, every change in force with
//! its request, waiting rows, landings and answers (a late objection too), the key records and each key's own revocation, and a
//! row of the list that a returned row cites; a request still open, a private cited row and another person's rows never.
//! Delivery only: no count reads it.

use crate::common;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{device_list_owed, seat_rule};
use ciris_kernel::window;
use common::*;
use std::collections::BTreeMap;

#[test]
fn the_device_list_rows_a_peer_is_owed() {
    let fx = fixture("device_list.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let person = case.at("person").s().to_string();
        let received: Vec<String> = case.at("received").strs();
        let want: Vec<String> = case.at("owed").strs();
        for order in 0..4usize {
            let mut rs = rows.clone();
            match order {
                1 => rs.reverse(),
                2 => {
                    let n = rs.len() / 3;
                    rs.rotate_left(n)
                }
                3 => {
                    let n = rs.len() / 3;
                    rs.rotate_right(n)
                }
                _ => {}
            }
            let c = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
                None,
            );
            let got: Vec<String> = device_list_owed(&c, &law, &spec, &person, &received).into_iter().collect();
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: owed {:?}, expected {:?}", case.at("name").s(), got, want);
            }
        }
    }
    report("the device list rows owed (check_device_list.py)", cases, bad);
    assert_eq!(bad, 0);
}
