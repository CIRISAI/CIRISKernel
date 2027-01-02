//! K29: what a store may drop beneath its own checkpoint (`head::drops`, `head::may_drop`), against every case
//! `models/causal_kernel/check_retain.py` runs over `purge.py`'s histories (fixture `retain.json`).

use crate::common;
use ciris_kernel::head::{drops, may_drop, Entry, Kind, Reading, Retain};
use common::*;
use std::collections::BTreeMap;

type E = Entry<String, String, i64>;

#[test]
fn retain_cases() {
    let fx = fixture("retain.json");
    let (mut cases, mut bad, mut stubs) = (0, 0, 0);
    for c in fx.arr() {
        let reading = if c.at("reading").s() == "broad" { Reading::Broad } else { Reading::Narrow };
        let own = c.at("own").s().to_string();
        let name = format!("{} [{}] {}", c.at("name").s(), c.at("reading").s(), c.at("label").s());
        let store: BTreeMap<String, E> =
            c.at("rows").arr().iter().map(|r| (r.at("id").s().to_string(), head_entry(r))).collect();
        let ck = c.at("ck");
        let ck = Entry::new(
            ck.at("id").s().to_string(),
            Kind::Other,
            ck.at("signer").s().to_string(),
            ck.at("names").strs(),
        );
        let got = drops(&store, own.clone(), c.at("now").i(), reading, &ck);
        cases += 1;
        if got.len() != store.len() {
            bad += 1;
            eprintln!("{name}: answers for {} rows of {}", got.len(), store.len());
        }
        for (id, w) in c.at("want").obj() {
            cases += 1;
            let ok = match (&got[id], w) {
                (Retain::Keep, J::Str(s)) => s == "keep",
                (Retain::Stub(e), J::Obj(_)) => {
                    stubs += 1;
                    let w = w.at("stub");
                    e.stub && e.names == w.at("names").strs() && e.concl == w.at("concl").b()
                }
                _ => false,
            };
            if !ok {
                bad += 1;
                eprintln!("{name}: {id}: {:?} against {w:?}", got[id]);
            }
            // the one-row answer is the same
            cases += 1;
            if may_drop(&store, own.clone(), c.at("now").i(), reading, &ck, id) != got[id] {
                bad += 1;
                eprintln!("{name}: {id}: may_drop differs from drops");
            }
        }
    }
    eprintln!("  rows answered Stub: {stubs}");
    report("what a store may drop beneath its own checkpoint (check_retain.py)", cases, bad);
    assert_eq!(bad, 0);
}
