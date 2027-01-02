//! The relays of the Anonymous Tier (`ciris_kernel::onion`), held to `models/causal_kernel/check_onion.py` (fixture `onion.json`): each
//! case of the model is replayed through the crate function that answers it, with the same facts, and the answers are compared. The
//! route row in force is `route::Answer` as the case states it; the owner is a fact of the case.

use crate::common::{fixture, report, J};
use ciris_kernel::onion::*;
use ciris_kernel::route::Answer;
use std::collections::BTreeSet;

fn st(s: &str) -> J {
    J::Str(s.to_string())
}

fn list(v: &[&str]) -> J {
    J::Arr(v.iter().map(|s| st(s)).collect())
}

fn strs(v: &BTreeSet<String>) -> J {
    J::Arr(v.iter().map(|s| st(s)).collect())
}

fn set(j: &J) -> BTreeSet<String> {
    j.str_set()
}

fn route(j: &J) -> Answer<String> {
    let a = j.arr();
    match a[0].s() {
        "in_force" => Answer::InForce(a[1].s().to_string()),
        "pinned" => Answer::Pinned(a[1].s().to_string()),
        "undecided" => Answer::Undecided(a[1].s().to_string()),
        "contested" => Answer::Contested(a[1].str_set()),
        "none" => Answer::None,
        x => panic!("a route {x}"),
    }
}

fn hop(j: &J) -> Option<HopKey> {
    if j.is_null() {
        None
    } else {
        Some(HopKey { ml_kem_reuse: j.at("ml_kem_reuse").b(), x25519_reuse: j.at("x25519_reuse").b() })
    }
}

fn layers3(l: &[BTreeSet<String>; 3]) -> J {
    J::Arr(l.iter().map(strs).collect())
}

fn deal_of(j: &J) -> Deal<String> {
    let l = j.at("layers").arr();
    Deal {
        period: j.at("period").i() as u64,
        layers: [set(&l[0]), set(&l[1]), set(&l[2])],
        withheld: set(j.at("withheld")),
    }
}

fn deal_j(d: &Deal<String>) -> J {
    let mut m = std::collections::BTreeMap::new();
    m.insert("period".to_string(), J::Int(d.period as i64));
    m.insert("layers".to_string(), layers3(&d.layers));
    m.insert("withheld".to_string(), strs(&d.withheld));
    J::Obj(m)
}

fn device(j: &J) -> Device {
    match j {
        J::Str(s) if s == "fixed" => Device::Fixed,
        _ => Device::Phone { wifi: j.at("wifi").b(), charging: j.at("charging").b(), metered: j.at("metered").b() },
    }
}

fn answer(f: &str, a: &[J]) -> J {
    match f {
        "hop_key_valid" => match hop_key_valid(hop(&a[0])) {
            HopKeyState::Valid => list(&["valid"]),
            HopKeyState::Absent => list(&["absent"]),
            HopKeyState::Refused(r) => list(&["refused", r.as_str()]),
        },
        "route_state" => match route_state(&route(&a[0]), a[1].b()) {
            RouteState::Live => st("live"),
            RouteState::Seat => st("seat"),
            RouteState::Unannounced => st("unannounced"),
            RouteState::None => st("none"),
            RouteState::Wait(i) => J::Arr(vec![st("wait"), st(&i)]),
        },
        "placed" => {
            let n = &a[0];
            let r = route(n.at("route"));
            let owner = n.at("owner").opt_s();
            let node = Node {
                route: &r,
                announced: n.at("announced").b(),
                hop: hop(n.at("hop")),
                opt_out: n.at("opt_out").b(),
                anonymous: n.at("anonymous").b(),
                owner: owner.as_ref(),
                lineage_accepted: n.at("lineage").b(),
            };
            let p = placed(&node);
            let pj = match p.placed {
                Placed::Relay => st("relay"),
                Placed::Not(w) => list(&["not", w.as_str()]),
                Placed::Wait(i) => J::Arr(vec![st("wait"), st(&i)]),
            };
            J::Arr(vec![pj, J::Arr(p.reports.iter().map(|r| st(r.as_str())).collect())])
        }
        "relays_now" => {
            let setting = match a[2].s() {
                "default" => Setting::Default,
                "on" => Setting::On,
                "opted_out" => Setting::OptedOut,
                x => panic!("a setting {x}"),
            };
            match relays_now(hop(&a[0]), a[1].b(), setting, device(&a[3])) {
                Ok(()) => list(&["relays"]),
                Err(e) => list(&["not", e.as_str()]),
            }
        }
        "deal" => {
            let listed: Vec<Listed<String>> = a[1]
                .arr()
                .iter()
                .map(|r| Listed {
                    node: r.at("node").s().to_string(),
                    owner: r.at("owner").opt_s(),
                    rank: r.at("rank").i() as u64,
                    placed: r.at("placed").b(),
                })
                .collect();
            deal_j(&deal(a[0].i() as u64, &listed))
        }
        "period_of" => J::Int(period_of(a[0].i() as u64) as i64),
        "walk" => {
            let guard = a.get(4).and_then(|g| g.opt_s());
            layers3(&walk(&deal_of(&a[0]), &a[1].s().to_string(), &set(&a[2]), &set(&a[3]), guard.as_ref()))
        }
        "guards" => {
            let with_layers = |m: &std::collections::BTreeMap<String, usize>| {
                J::Arr(m.iter().map(|(n, l)| J::Arr(vec![J::Str(n.clone()), J::Int(*l as i64)])).collect())
            };
            match guards(&deal_of(&a[0]), &set(&a[1]), &a[2].s().to_string(), &set(&a[3]), &set(&a[4])) {
                Guards::Contacts(s) => J::Arr(vec![st("contacts"), with_layers(&s)]),
                Guards::Seats(s) => J::Arr(vec![st("seats"), with_layers(&s)]),
            }
        }
        "cover_exit" => strs(&cover_exit(&set(&a[0]), &a[1].s().to_string())),
        "availability" => {
            let v = availability(&deal_of(&a[0]), &set(&a[1]));
            let n = |x: &[usize; 3]| J::Arr(x.iter().map(|i| J::Int(*i as i64)).collect());
            J::Arr(vec![st(v.unavailable.map_or("available", |u| u.as_str())), n(&v.dealt), n(&v.answering)])
        }
        "transit_route" => {
            let key = match a[2].s() {
                "node" => KeyType::Node,
                "other" => KeyType::Other,
                "disagree" => KeyType::Disagree,
                x => panic!("a key type {x}"),
            };
            match transit_route(&route(&a[0]), &a[1].s().to_string(), key) {
                Transit::Is => list(&["is"]),
                Transit::IsNot => list(&["is_not"]),
                Transit::WaitRoute(i) => J::Arr(vec![st("wait_route"), st(&i)]),
                Transit::WaitRecords => list(&["wait_records"]),
            }
        }
        "referral_listed" => match referral_listed(&route(&a[0]), a[1].b()) {
            Referral::Listed => list(&["listed"]),
            Referral::Not => list(&["not"]),
            Referral::Wait(i) => J::Arr(vec![st("wait"), st(&i)]),
        },
        "exit_accepts" => {
            let i = &a[0];
            let item = match i.at("kind").s() {
                "key_record" => ExitItem::KeyRecord {
                    identity_type: match i.at("identity_type").s() {
                        "rendezvous" => IdentityType::Rendezvous,
                        "pseudonym" => IdentityType::Pseudonym,
                        _ => IdentityType::Other,
                    },
                    as_identity: i.at("as_identity").b(),
                },
                "rendezvous_route" => ExitItem::RendezvousRoute { seat: i.at("seat").b() },
                "cover" => ExitItem::Cover,
                _ => ExitItem::Other,
            };
            match exit_accepts(item) {
                Exit::Refused => list(&["refused", NOT_AN_IDENTITY]),
                e => list(&[e.as_str()]),
            }
        }
        x => panic!("a function {x}"),
    }
}

#[test]
fn the_relays_of_the_tier() {
    let fx = fixture("onion.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for c in fx.at("cases").arr() {
        n += 1;
        let f = c.at("fn").s();
        let got = answer(f, c.at("args").arr());
        let want = c.at("want");
        if &got != want {
            bad += 1;
            eprintln!("{} ({f}): got {got:?}, want {want:?}", c.at("name").s());
        }
    }
    report("the relays of the Anonymous Tier (check_onion.py)", n, bad);
    assert_eq!(bad, 0);
}

/// The refusals and reports are typed and carry the text's tokens.
#[test]
fn the_tokens() {
    assert_eq!(HopKeyRefusal::MlKem768Reuse.as_str(), "onion_hop_ml_kem_768_reuse");
    assert_eq!(HopKeyRefusal::X25519Reuse.as_str(), "onion_hop_x25519_reuse");
    assert_eq!(SeatReport::OptedOut.as_str(), "seat_opted_out");
    assert_eq!(SeatReport::WithoutHopKey.as_str(), "seat_without_hop_key");
    assert_eq!(Unavailable::Floor.as_str(), "onion_tier_unavailable_floor");
    assert_eq!(Unavailable::Liveness.as_str(), "onion_tier_unavailable_liveness");
    assert_eq!(NOT_AN_IDENTITY, "federation_rendezvous_key_not_an_identity");
}

#[test]
fn the_tag_of_the_layer_deal_is_25_bytes() {
    assert_eq!(LAYER_DEAL_TAG.len(), 25);
    assert_eq!(&LAYER_DEAL_TAG[..], b"ciris:onion:layer-deal:v1");
}

#[test]
fn a_period_is_3600_seconds_from_the_epoch() {
    assert_eq!(PERIOD_SECS, 3600);
    assert_eq!(period_of(0), 0);
    assert_eq!(period_of(3599), 0);
    assert_eq!(period_of(3600), 1);
}
