//! Who takes a withhold back, and whose voice an objection is (CIRISKernel#248, #249), against `check_moderation_voices.py` (fixture `moderation_voices.json`): each
//! case's rows, as the model concludes them, read by `moderation::item_state`. The withhold is its person's act, read at the act; its withdrawal counts where its
//! signer, read at the withdrawal's own row, is that person (CC 2.6.1.7).

use crate::common;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::moderation::{item_state, Item};
use ciris_kernel::window::WindowSpec;
use common::*;
use std::collections::BTreeMap;

#[test]
fn who_takes_a_withhold_back() {
    let fx = fixture("moderation_voices.json");
    let mut law = seat_law(&fx);
    law.early_close = ciris_kernel::seat::EarlyClose::Off;
    let windows = windows_of(fixture("seat.json").at("windows"));
    let overturn: WindowSpec<i64> = windows.get("moderation_overturn").cloned().expect("the overturn window");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        for reversed in [false, true] {
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            let mut flags: Vec<bool> = case.at("c").arr().iter().map(|x| x.b()).collect();
            if reversed {
                rows.reverse();
                flags.reverse();
            }
            let c = Concluded::with(Graph::new(rows.iter()), Some(flags));
            let read = item_state::<_, _, i64>(
                &c,
                &law,
                &ElectCut,
                &"c1".to_string(),
                &"g".to_string(),
                None,
                &[],
                &overturn,
                0,
                false,
                "reported",
            );
            let got = match read.item {
                Item::Held => "held",
                Item::Shown => "shown",
                _ => "other",
            };
            cases += 1;
            if got != case.at("item").s() {
                bad += 1;
                eprintln!("{}: the item is {got}, the model says {}", case.at("name").s(), case.at("item").s());
            }
        }
    }
    // the lay-down of a seat is compared by the person AT the row (`seat::seat_ends`): the held rows that end the seat of A's first key
    for case in fx.at("ends").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let flags: Vec<bool> = case.at("c").arr().iter().map(|x| x.b()).collect();
        let c = Concluded::with(Graph::new(rows.iter()), Some(flags));
        let obj = ciris_kernel::seat::Obj::Row("g".to_string());
        let q = ciris_kernel::seat::Seats::new(&c, &law, &ElectCut, None);
        let pp = ciris_kernel::seat::persons_over(&c, &law, &ElectCut, &obj);
        let ends = ciris_kernel::seat::seat_ends(&c, &law, &q, &pp, &"p1".to_string(), &obj);
        let got: Vec<String> =
            ends.iter().map(|&i| ciris_kernel::Row::id(c.g.row(i)).clone()).filter(|i| i == "ld").collect();
        cases += 1;
        if got != case.at("ld").strs() {
            bad += 1;
            eprintln!("{}: seat ends {got:?}, the model says {:?}", case.at("name").s(), case.at("ld").strs());
        }
    }
    // the members' lift read from the rows (CIRISKernel#249): `lift_facts`, each objection's person read as a ballot's voice is
    use ciris_kernel::moderation::{lift_facts, lift_standing, LiftStanding, WindowCloses};
    let objects = |case: &J| {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let flags: Vec<bool> = case.at("c").arr().iter().map(|x| x.b()).collect();
        (rows, flags)
    };
    let mut secs = overturn.clone();
    secs.secs = 172800;
    let facts = |c: &Concluded<'_, common::TRow>| {
        lift_facts(c, &law, &ElectCut, &"f1".to_string(), None, &secs, 10i64, WindowCloses::Yes, &|_| Some(1i64))
    };
    for case in fx.at("voices").arr() {
        let (rows, flags) = objects(case);
        let c = Concluded::with(Graph::new(rows.iter()), Some(flags));
        let got: Vec<String> = {
            let mut v: Vec<String> =
                facts(&c).map(|f| f.objections.iter().map(|o| o.by.clone()).collect()).unwrap_or_default();
            v.sort();
            v.dedup();
            v
        };
        cases += 1;
        if got != case.at("voices").strs() {
            bad += 1;
            eprintln!(
                "voice: {}: the objections count for {got:?}, the model says {:?}",
                case.at("name").s(),
                case.at("voices").strs()
            );
        }
        // the same devices' BALLOTS read the same way (`election_now` voted)
        let b = case.at("ballot");
        let refs: BTreeMap<String, String> =
            b.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let brows = rows_with_refs(b.at("rows").arr(), &refs);
        let bflags: Vec<bool> = b.at("c").arr().iter().map(|x| x.b()).collect();
        let bc = Concluded::with(Graph::new(brows.iter()), Some(bflags));
        let voted: Vec<String> =
            ciris_kernel::seat::election_now(&bc, &law, &ElectCut, &ciris_kernel::seat::Obj::Row("g".to_string()))
                .map(|d| d.voted.into_iter().filter(|k| k == "p2").collect())
                .unwrap_or_default();
        cases += 1;
        if voted != b.at("voted").strs().into_iter().filter(|k| k == "p2").collect::<Vec<_>>() || voted != got {
            bad += 1;
            eprintln!("ballot: {}: the ballot's voice is {voted:?}, the objection's {got:?}", case.at("name").s());
        }
    }
    for case in fx.at("lifts").arr() {
        let (rows, flags) = objects(case);
        let c = Concluded::with(Graph::new(rows.iter()), Some(flags));
        let got = facts(&c)
            .map(|f| lift_standing(&f.members, &f.author, &f.objections, f.act_held, &f.window, f.now, f.closes));
        let want = match case.at("standing").arr()[0].s() {
            "lifted" => LiftStanding::Lifted,
            _ => LiftStanding::Stands { open: case.at("standing").arr()[1].b() },
        };
        cases += 1;
        if got != Some(want) {
            bad += 1;
            eprintln!("lift: {}: {got:?}, the model says {want:?}", case.at("name").s());
        }
    }
    report("who takes a withhold back (check_moderation_voices.py)", cases, bad);
    assert_eq!(bad, 0);
    assert!(cases >= 20);
}
