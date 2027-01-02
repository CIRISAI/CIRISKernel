//! An adopter's own `CutSpec` that forgets to answer the election gets rooms that can never elect, with no word (the defaults fail closed).
//! `seat::election_wiring` is the check an adopter runs once through its own spec: this test shows it names exactly what a spec leaves out.

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept, Past};
use ciris_kernel::seat::{election_wiring, seat_rule, EarlyClose, LockLaw, Obj};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

/// A spec that answers nothing of the election: DictCut's readings and none of the three answers.
struct Unwired;

impl CutSpec<TRow> for Unwired {
    type Slot = J;
    type Say = J;
    fn landing_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::self_roster_stands(c, law, self, l, cut_counts)
    }
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn rejects(&self, r: &TRow) -> Vec<String> {
        DictCut.rejects(r)
    }
    fn is_voice_for(&self, cosign: &TRow, cut: &TRow) -> bool {
        DictCut.is_voice_for(cosign, cut)
    }
}

fn world() -> Vec<TRow> {
    let (h1, h2) = (format!("{:064x}", 1), format!("{:064x}", 2));
    let e = "[\"election\",\"g\",[\"g\"]]";
    let room = |id: &str, hex: &str, holder: &str, others: &[&str]| {
        let mut all = vec![holder];
        all.extend(others);
        let on = all.iter().map(|k| format!("[\"seat\",\"{k}\",\"member\",\"{id}\"]")).collect::<Vec<_>>().join(",");
        let to = all.iter().map(|k| format!("\"{k}\"")).collect::<Vec<_>>().join(",");
        let co = others.iter().map(|k| format!("\"{k}\"")).collect::<Vec<_>>().join(",");
        format!("{{\"conf\":\"self\",\"consensus_protocol\":\"majority\",\"cosigners\":[{co}],\"duty_holders\":[[\"moderate\",[\"{holder}\"]]],\"family\":\"offer\",\"id\":\"{id}\",\"kind\":\"offer\",\"names\":[],\"obj\":[-16,\"{hex}\"],\"on\":[{on}],\"scope\":\"member\",\"signer\":\"{holder}\",\"to\":[{to}]}}")
    };
    let rows = [
        room("g", &h1, "a0", &["a1"]),
        room("h", &h2, "c0", &["c1"]),
        "{\"family\":\"withdraw\",\"id\":\"lm\",\"kind\":\"withdraw\",\"names\":[\"g\"],\"scope\":\"moderate\",\"signer\":\"a0\",\"target\":\"g\"}".to_string(),
        format!("{{\"family\":\"ballot\",\"id\":\"b0\",\"kind\":\"ballot\",\"names\":[\"lm\"],\"of\":{e},\"ranking\":[\"a1\"],\"signer\":\"a0\"}}"),
        format!("{{\"family\":\"ballot\",\"id\":\"b1\",\"kind\":\"ballot\",\"names\":[\"lm\"],\"of\":{e},\"ranking\":[\"a1\"],\"signer\":\"a1\"}}"),
        format!("{{\"conf\":\"group\",\"family\":\"offer\",\"head\":[\"g\"],\"id\":\"ec\",\"kind\":\"offer\",\"names\":[\"b0\",\"b1\",\"lm\",\"g\"],\"obj\":[-16,\"{h1}\"],\"of\":{e},\"on\":[[\"seat\",\"a1\",\"moderate\",\"g\"]],\"policy\":\"moderator_election\",\"scope\":\"moderate\",\"set\":[\"b0\",\"b1\"],\"signer\":\"a1\",\"to\":[\"a1\"]}}"),
    ];
    let mut refs = BTreeMap::new();
    refs.insert(format!("-16|{h1}"), "g".to_string());
    refs.insert(format!("-16|{h2}"), "h".to_string());
    rows_with_refs(parse(&format!("[{}]", rows.join(","))).arr(), &refs)
}

#[test]
fn a_spec_that_answers_nothing_of_the_election_is_named() {
    let mut law = law_of(fixture("seat.json").at("law"));
    law.lock = LockLaw::AsText;
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    law.early_close = EarlyClose::On;
    let rows = world();
    // the wired spec concludes the acceptance: the world is a real one
    let wired = ElectCut;
    let c = conclude(kept(&rows, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &wired, &|_| true), None);
    let ec = c.g.idx(&"ec".to_string()).unwrap();
    assert!(c.concluded(ec), "the acceptance concludes under a wired spec");
    let (locked, open) = (Obj::Row("g".to_string()), Obj::Row("h".to_string()));
    assert_eq!(election_wiring(&c, &law, &wired, ec, &locked, &open), Vec::<&str>::new());
    // the unwired spec, over what it concludes itself: the acceptance concludes nothing, the silent failure the check is for
    let cu = conclude(kept(&rows, |_| true), |p: &Past<'_, '_, TRow>| seat_rule(p, &law, &Unwired, &|_| true), None);
    let ecu = cu.g.idx(&"ec".to_string()).unwrap();
    assert!(!cu.concluded(ecu));
    assert_eq!(
        election_wiring(&cu, &law, &Unwired, ecu, &locked, &open),
        vec!["election_counts", "election_stands", "room_locked"]
    );
}
