//! Differential: a direct link, a dialled node and the rows a stranger needs (`models/causal_kernel/check_link.py`, fixture `link.json`), and which
//! room a room key is in (`audience::key_room_of_records`, the one reading). Every case of the scene file, and every admission set in every order of
//! its rows.

use crate::common::*;
use ciris_kernel::audience::{key_room_of_records, KeyRoom};
use ciris_kernel::contact_end::Contact;
use ciris_kernel::link::*;
use ciris_kernel::refused_peer::Yes;
use std::collections::{BTreeMap, BTreeSet};

fn w(s: &str) -> J {
    J::Str(s.to_string())
}
fn a(v: Vec<J>) -> J {
    J::Arr(v)
}
fn ws(v: &[String]) -> J {
    a(v.iter().map(|x| w(x)).collect())
}

fn read(j: &J) -> Read<String> {
    let v = j.arr();
    match v[0].s() {
        "holds" => Read::Holds,
        "absent" => Read::Absent,
        "waits" => Read::Waits(v[1].s().to_string()),
        x => panic!("read {x}"),
    }
}

fn show_word(s: &Show<String>) -> J {
    match s {
        Show::Yes(g) => a(vec![w("yes"), w(g.as_str())]),
        Show::No(NoShow::Refused(i)) => a(vec![w("no"), w("refused"), w(i)]),
        Show::No(NoShow::NoYes) => a(vec![w("no"), w("no_yes")]),
        Show::No(NoShow::RoomEnded) => a(vec![w("no"), w("room_ended")]),
        Show::Waits(v) => a(vec![w("waits"), ws(v)]),
    }
}

fn show_of(j: &J) -> Show<String> {
    let v = j.arr();
    match v[0].s() {
        "yes" => Show::Yes(match v[1].s() {
            "own_person" => Ground::OwnPerson,
            "person" => Ground::Person,
            "room" => Ground::Room,
            _ => Ground::Contact,
        }),
        "no" => Show::No(match v[1].s() {
            "refused" => NoShow::Refused(v[2].s().to_string()),
            "no_yes" => NoShow::NoYes,
            _ => NoShow::RoomEnded,
        }),
        _ => Show::Waits(v[1].strs()),
    }
}

fn show(inp: &J) -> J {
    let c = inp.at("contact").arr();
    let contact = match c[0].s() {
        "none" => Contact::None,
        "live" => Contact::Live(vec![]),
        "ended" => Contact::Ended(vec![]),
        _ => Contact::Waits(c[1].s().to_string()),
    };
    let r = inp.at("refusal").arr();
    let refusal = match r[0].s() {
        "stands" => Yes::Stands,
        "ended" => Yes::Ended(r[1].s().to_string()),
        _ => Yes::Waits(r[1].s().to_string()),
    };
    let yes = match inp.at("yes").s() {
        "none" => YesGiven::No,
        "person" => YesGiven::Person,
        _ => YesGiven::Room,
    };
    show_word(&may_show_address(&ShowFacts {
        yes,
        same_person: read(inp.at("same_person")),
        seat: read(inp.at("seat")),
        contact: &contact,
        refusal: &refusal,
    }))
}

fn direct(inp: &J) -> J {
    let v = inp.arr();
    let mine = show_of(&v[0]);
    let theirs = if v[1] == J::Null { None } else { Some(show_of(&v[1])) };
    match may_go_direct(&mine, theirs.as_ref()) {
        Link::Direct => a(vec![w("direct")]),
        Link::Forwarder(End::Mine) => a(vec![w("forwarder"), w("mine")]),
        Link::Forwarder(End::Theirs) => a(vec![w("forwarder"), w("theirs")]),
        Link::Waits(v) => a(vec![w("waits"), ws(&v)]),
    }
}

fn rd<T>(j: &J, f: impl Fn(&J) -> T) -> Result<T, Vec<String>> {
    let v = j.arr();
    if v[0].s() == "waits" {
        Err(v[1].strs())
    } else {
        Ok(f(&v[1]))
    }
}

fn answers(inp: &J) -> J {
    let f = AnswersFacts {
        same_key: inp.at("same_key").b(),
        key_is_node: rd(inp.at("key_is_node"), |x| if *x == J::Null { None } else { Some(x.b()) }),
        owns: rd(inp.at("owns"), |x| (x.arr()[0].b(), x.arr()[1].b())),
        held_owner: rd(inp.at("held_owner"), |x| {
            if *x == J::Null {
                None
            } else if x.arr()[0].s() == "same" {
                Some(HeldOwner::Same)
            } else {
                Some(HeldOwner::Other(x.arr()[1].s().to_string()))
            }
        }),
    };
    match answers_for(&f) {
        Answers::Yes(AnswersYes::SameKey) => a(vec![w("yes"), w("same_key")]),
        Answers::Yes(AnswersYes::Owned) => a(vec![w("yes"), w("owned")]),
        Answers::No(AnswersNo::NodeKey) => a(vec![w("no"), w("node_key")]),
        Answers::No(AnswersNo::NotAmongKnown) => a(vec![w("no"), w("not_among_known")]),
        Answers::No(AnswersNo::HeldAsAnothers(k)) => a(vec![w("no"), w("held_as_another"), w(&k)]),
        Answers::Waits(v) => a(vec![w("waits"), ws(&v)]),
        Answers::CannotSay => a(vec![w("cannot_say")]),
    }
}

fn room(inp: &J) -> J {
    let rooms: Vec<Option<String>> =
        inp.arr().iter().map(|x| if *x == J::Null { None } else { Some(x.s().to_string()) }).collect();
    let refs: Vec<Option<&String>> = rooms.iter().map(|x| x.as_ref()).collect();
    match key_room_of_records(&refs) {
        KeyRoom::Absent => a(vec![w("absent")]),
        KeyRoom::Room(r) => a(vec![w("room"), w(r)]),
        KeyRoom::RecordNotHeld => a(vec![w("not_held")]),
        KeyRoom::TwoRooms => a(vec![w("two_rooms")]),
    }
}

fn krec(j: &J) -> Option<KeyRecordFact<String>> {
    (*j != J::Null).then(|| KeyRecordFact { of: j.at("of").s().to_string(), signer: j.at("signer").s().to_string() })
}

fn wants(v: &[Want]) -> J {
    a(v.iter().map(|x| w(x.as_str())).collect())
}

fn dial(inp: &J) -> J {
    let node = inp.at("code_node").s().to_string();
    let rec = krec(inp.at("record"));
    let rt = inp.at("route");
    let route = (*rt != J::Null).then(|| RouteFact {
        signer: rt.at("signer").s().to_string(),
        subject: rt.at("subject").s().to_string(),
        transit: rt.at("transit").b(),
    });
    match dial_before_seal(&DialFacts {
        code_node: &node,
        hello_matches: inp.at("hello_matches").b(),
        record: rec.as_ref(),
        route: route.as_ref(),
    }) {
        Dialled::Proceeds { keyed_to } => a(vec![w("proceeds"), w(&keyed_to)]),
        Dialled::Refused(r) => a(vec![w("refused"), w(r.as_str())]),
        Dialled::Waits(v) => a(vec![w("waits"), wants(&v)]),
    }
}

fn owner(inp: &J) -> J {
    let (i, n) = (inp.at("identity").s().to_string(), inp.at("node").s().to_string());
    let rec = krec(inp.at("record"));
    let bs = inp.at("bindings");
    let voices: Option<Vec<VoiceFact<String>>> = (*bs != J::Null).then(|| {
        bs.arr()
            .iter()
            .map(|b| VoiceFact {
                binding: b.at("binding").b(),
                subject: b.at("subject").s().to_string(),
                author: b.at("author").s().to_string(),
                signer: b.at("signer").s().to_string(),
            })
            .collect()
    });
    match owner_rows(&i, &n, rec.as_ref(), voices.as_deref()) {
        Owned::Admitted => a(vec![w("admitted")]),
        Owned::Refused(r) => a(vec![w("refused"), w(r.as_str())]),
        Owned::Waits(v) => a(vec![w("waits"), wants(&v)]),
    }
}

fn set(inp: &J, order: &[String]) -> J {
    let rows: BTreeMap<String, SetRow<String, String>> = order
        .iter()
        .map(|k| {
            let r = inp.at("rows").at(k);
            (k.clone(), SetRow { names: r.at("names").strs(), signers: r.at("signers").strs() })
        })
        .collect();
    let recs: BTreeMap<String, Vec<String>> =
        inp.at("records").obj().iter().map(|(k, v)| (k.clone(), v.strs())).collect();
    let held: BTreeSet<String> = inp.at("held").strs().into_iter().collect();
    let route = inp.at("route").s().to_string();
    let row = |x: &String| rows.get(x).cloned();
    let records = |k: &String| recs.get(k).cloned().unwrap_or_default();
    match admission_set(&SetFacts { route: &route, row: &row, records: &records, held: &held }) {
        Admission::Cyclic(x) => a(vec![w("cyclic"), w(&x)]),
        Admission::Set { order, lacks } => a(vec![
            w("set"),
            ws(&order),
            a(lacks
                .iter()
                .map(|l| match l {
                    Lack::Row(x) => a(vec![w("row"), w(x)]),
                    Lack::Record(k) => a(vec![w("record"), w(k)]),
                })
                .collect()),
        ]),
    }
}

fn permutations(v: &[String]) -> Vec<Vec<String>> {
    if v.len() <= 1 {
        return vec![v.to_vec()];
    }
    let mut out = Vec::new();
    for i in 0..v.len() {
        let mut rest = v.to_vec();
        let x = rest.remove(i);
        for mut p in permutations(&rest) {
            p.insert(0, x.clone());
            out.push(p);
        }
    }
    out
}

#[test]
fn link_cases() {
    let fx = fixture("link.json");
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("cases").arr() {
        let (inp, want) = (case.at("in"), case.at("want"));
        let fname = case.at("fn").s();
        let mut gots = vec![match fname {
            "show" => show(inp),
            "direct" => direct(inp),
            "answers" => answers(inp),
            "room" => room(inp),
            "dial" => dial(inp),
            "owner" => owner(inp),
            "owner_step" => J::Bool(owner_step(if inp.s() == "user" { CodeKind::User } else { CodeKind::Node })),
            "set" => set(inp, &inp.at("rows").obj().keys().cloned().collect::<Vec<_>>()),
            x => panic!("fn {x}"),
        }];
        if fname == "set" {
            let keys: Vec<String> = inp.at("rows").obj().keys().cloned().collect();
            if keys.len() <= 5 {
                gots.extend(permutations(&keys).iter().map(|p| set(inp, p)));
            }
        }
        n += 1;
        if gots.iter().any(|g| g != want) {
            bad += 1;
            eprintln!("  {}: {:?} wanted {:?}", case.at("name").s(), gots.iter().find(|g| *g != want), want);
        }
    }
    report("a direct link, a dialled node, the rows a stranger needs (check_link.py)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn refusal_tokens_are_the_texts() {
    let all = [
        (CodeRefusal::NodeKeyMismatch, "code_node_key_mismatch"),
        (CodeRefusal::RouteSignerMismatch, "code_route_signer_mismatch"),
        (CodeRefusal::RouteCarriesNoTransitKey, "code_route_carries_no_transit_key"),
        (CodeRefusal::OwnerMismatch, "code_owner_mismatch"),
        (CodeRefusal::OwnerBindingNotForNode, "code_owner_binding_not_for_node"),
    ];
    for (r, t) in all {
        assert_eq!(r.as_str(), t);
    }
}
