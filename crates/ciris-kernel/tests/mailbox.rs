//! The mailbox (`ciris_kernel::mailbox`), held to `models/causal_kernel/check_mailbox.py` (fixture `mailbox.json`): who may hold a sealed envelope
//! for a peer that is away, for how long, and from whom.

use crate::common::{fixture, report, J};
use ciris_kernel::copy::Standing;
use ciris_kernel::mailbox::{
    forwarders_for, held_at, held_until, hold_secs, may_hand_in, may_hand_to, may_hold, Answer, Class, Facts, Kind,
    Naming, Scope, RENDEZVOUS_MAILBOX_RETENTION_SECS,
};
use std::collections::{BTreeMap, BTreeSet};

type S = String;

struct World {
    seats: BTreeSet<S>,
    announced: BTreeMap<S, S>,
    class: BTreeMap<S, S>,
    members: BTreeMap<S, BTreeSet<S>>,
    nodes_of: BTreeMap<S, BTreeSet<S>>,
    placed: BTreeMap<(S, S), S>,
}

fn sets(j: &J) -> BTreeMap<S, BTreeSet<S>> {
    j.obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect()
}

fn world(j: &J) -> World {
    World {
        seats: j.at("seats").str_set(),
        announced: j.at("announced").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect(),
        class: j.at("class").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect(),
        members: sets(j.at("members")),
        nodes_of: sets(j.at("nodes_of")),
        placed: j
            .at("placed")
            .arr()
            .iter()
            .map(|p| ((p.arr()[0].s().to_string(), p.arr()[1].s().to_string()), p.arr()[2].s().to_string()))
            .collect(),
    }
}

fn class_of(w: &str) -> Class {
    match w {
        "phone" => Class::Phone,
        "laptop" => Class::Laptop,
        "server" => Class::Server,
        "embedded" => Class::Embedded,
        "service" => Class::Service,
        "agent" => Class::Agent,
        x => panic!("a class {x}"),
    }
}

fn with_facts<T>(w: &World, f: impl FnOnce(&Facts<'_, S, S>) -> T) -> T {
    let seat = |n: &S| w.seats.contains(n);
    let owner = |n: &S| w.announced.get(n).cloned();
    let class = |n: &S| w.class.get(n).map(|c| class_of(c));
    let members = |r: &S| w.members.get(r).cloned().unwrap_or_default();
    let nodes_of = |p: &S| w.nodes_of.get(p).cloned().unwrap_or_default();
    let named = |r: &S, n: &S| match w.placed.get(&(r.clone(), n.clone())).map(|x| x.as_str()) {
        Some("yes") => Naming::Yes,
        Some("waits") => Naming::Waits,
        _ => Naming::No,
    };
    f(&Facts {
        seat: &seat,
        announced_owner: &owner,
        class: &class,
        members: &members,
        nodes_of: &nodes_of,
        named: &named,
    })
}

fn scope(j: &J) -> Scope<S> {
    match j {
        J::Str(s) if s == "federation" => Scope::Federation,
        J::Arr(a) if a.len() == 2 && a[0].s() == "room" => Scope::Room(a[1].s().to_string()),
        x => panic!("a scope {x:?}"),
    }
}

fn standing(w: &str) -> Standing<S> {
    match w {
        "stranger" => Standing::Stranger,
        "shared_room" => Standing::SharedRoom(BTreeSet::new()),
        "contact" => Standing::Contact(BTreeSet::new()),
        "seat" => Standing::Seat(BTreeSet::new()),
        x => panic!("a standing {x}"),
    }
}

fn kind(w: &str) -> Kind {
    match w {
        "device_join_request" => Kind::DeviceJoinRequest,
        "contact_request" => Kind::ContactRequest,
        "contact_acceptance" => Kind::ContactAcceptance,
        "invitation" => Kind::Invitation,
        "invitation_answer" => Kind::InvitationAnswer,
        "group_key_wrap" => Kind::GroupKeyWrap,
        "scoped_body" => Kind::ScopedBody,
        x => panic!("a kind {x}"),
    }
}

/// The answer as one word: `yes:<last_resort>`, `wait:<why>` or `no:<why>`.
fn word(a: Answer) -> String {
    match a {
        Answer::Yes { last_resort } => format!("yes:{last_resort}"),
        Answer::Wait(w) => format!("wait:{}", w.as_str()),
        Answer::No(r) => format!("no:{}", r.as_str()),
    }
}

/// The model's answer (`["hold" | "hand", last_resort]`, `["wait", why]`, `["no", why]`) as the same word.
fn want_word(j: &J) -> String {
    let a = j.arr();
    match a[0].s() {
        "hold" | "hand" => format!("yes:{}", a[1].b()),
        k => format!("{k}:{}", a[1].s()),
    }
}

#[test]
fn the_mailbox() {
    let fx = fixture("mailbox.json");
    let (mut n, mut bad) = (0, 0);
    let mut miss = |name: &str, got: String, want: String| {
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("{name}: got {got}, want {want}");
        }
    };
    assert_eq!(fx.at("retention_secs").i() as u64, RENDEZVOUS_MAILBOX_RETENTION_SECS);
    for c in fx.at("hold").arr() {
        let w = world(c.at("world"));
        let got = with_facts(&w, |f| may_hold(f, &c.at("node").s().to_string(), &scope(c.at("scope"))));
        miss(c.at("name").s(), word(got), want_word(c.at("want")));
    }
    for c in fx.at("secs").arr() {
        miss(c.at("name").s(), hold_secs(c.at("ttl").i() as u64).to_string(), c.at("want").i().to_string());
    }
    for c in fx.at("until").arr() {
        miss(
            c.at("name").s(),
            held_until(c.at("received").i() as u64, c.at("ttl").i() as u64).to_string(),
            c.at("want").i().to_string(),
        );
    }
    for c in fx.at("held").arr() {
        let got = held_at(c.at("now").i() as u64, c.at("received").i() as u64, c.at("ttl").i() as u64);
        miss(c.at("name").s(), got.to_string(), c.at("want").b().to_string());
    }
    for c in fx.at("hand_in").arr() {
        let got = match may_hand_in(&standing(c.at("standing").s()), kind(c.at("kind").s())) {
            Ok(()) => "yes".to_string(),
            Err(_) => "no".to_string(),
        };
        miss(c.at("name").s(), got, c.at("want").s().to_string());
    }
    for c in fx.at("hand_to").arr() {
        let w = world(c.at("world"));
        let got = with_facts(&w, |f| {
            may_hand_to(
                f,
                &standing(c.at("standing").s()),
                &c.at("node").s().to_string(),
                &scope(c.at("scope")),
                kind(c.at("kind").s()),
                c.at("direct").b(),
            )
        });
        miss(c.at("name").s(), word(got), want_word(c.at("want")));
    }
    for c in fx.at("forwarders").arr() {
        let w = world(c.at("world"));
        let peers: Vec<(S, Standing<S>)> =
            c.at("peers").arr().iter().map(|p| (p.arr()[0].s().to_string(), standing(p.arr()[1].s()))).collect();
        let got: Vec<(S, String)> = with_facts(&w, |f| {
            forwarders_for(f, &peers, &scope(c.at("scope")), kind(c.at("kind").s()), c.at("direct").b())
        })
        .into_iter()
        .map(|(k, a)| (k, word(a)))
        .collect();
        let want: Vec<(S, String)> =
            c.at("want").arr().iter().map(|p| (p.arr()[0].s().to_string(), want_word(&p.arr()[1]))).collect();
        miss(c.at("name").s(), format!("{got:?}"), format!("{want:?}"));
    }
    report("the mailbox (check_mailbox.py)", n, bad);
    assert_eq!(bad, 0);
}

/// The refusal the text names is its token, word for word (`manifests/refusal_tokens.tsv` at `rc26`).
#[test]
fn the_text_s_token() {
    use ciris_kernel::mailbox::Refusal;
    assert_eq!(Refusal::SeatOwnerUnannounced.as_str(), "serve_seat_owner_unannounced");
}
