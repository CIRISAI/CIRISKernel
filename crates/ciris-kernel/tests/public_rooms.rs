//! Public rooms (`ciris_kernel::public_rooms`), held to `models/causal_kernel/check_public_rooms.py` (fixture `public_rooms.json`): each
//! case of the model is replayed through the crate function that answers it, with the same facts, and the answers are compared. The facts a
//! host reads (the roster, the owner of a node, a trust set, a binding's life) come from the case; a row's placement is `audience::place`.
//! Two questions have no function here because their answer is the private one (see the module's doc): a push (`copy::route`) and a key
//! grant to a viewer (`key_grant::concludes`), held by `tests/copy.rs` and `tests/key_grant.rs`.
#![allow(clippy::type_complexity)]

use crate::common::{fixture, report, J};
use ciris_kernel::audience::{is_owner_binding, place, AudienceRow, Joins, PersonsOf, Placed, Placement};
use ciris_kernel::public_rooms::*;
use std::collections::{BTreeMap, BTreeSet};

struct CRow {
    id: String,
    family: String,
    scope: String,
    room: Option<String>,
    signer: String,
    named: Vec<String>,
    names: Vec<String>,
    concluded: bool,
}

impl AudienceRow for CRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &str {
        &self.family
    }
    fn scope(&self) -> &str {
        &self.scope
    }
    fn room(&self) -> Option<&String> {
        self.room.as_ref()
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn named(&self) -> &[String] {
        &self.named
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn concluded(&self) -> bool {
        self.concluded
    }
}

fn crow(j: &J) -> CRow {
    CRow {
        id: j.at("id").s().to_string(),
        family: j.at("family").s().to_string(),
        scope: j.get("scope").and_then(|v| v.opt_s()).unwrap_or_else(|| "federation".into()),
        room: j.get("room").and_then(|v| v.opt_s()),
        signer: j.at("signer").s().to_string(),
        named: j.get("named").map(|v| v.strs()).unwrap_or_default(),
        names: j.get("names").map(|v| v.strs()).unwrap_or_default(),
        concluded: j.get("concluded").is_none_or(|v| v.b()),
    }
}

/// A version of a record, owning its subkind.
struct V {
    kind: Kind,
    membership: Option<Seating>,
    sub: Option<String>,
}

impl V {
    fn of(j: &J, kind: Kind) -> V {
        V {
            kind,
            membership: j.get("membership").and_then(|m| m.opt_s()).map(|m| seating(&m)),
            sub: j.get("cohort_subkind").and_then(|m| m.opt_s()),
        }
    }
    fn v(&self) -> Version<'_> {
        Version { kind: self.kind, membership: self.membership, cohort_subkind: self.sub.as_deref() }
    }
}

fn seating(s: &str) -> Seating {
    match s {
        "private" => Seating::Private,
        "public" => Seating::Public,
        x => panic!("a membership {x}"),
    }
}

fn kind_of(j: &J) -> Kind {
    match j.get("kind").and_then(|k| k.opt_s()).as_deref().unwrap_or("community") {
        "community" => Kind::Community,
        "infrastructure" => Kind::Infrastructure,
        "designated" => Kind::Designated,
        "self" => Kind::SelfRoom,
        "family" => Kind::Family,
        x => panic!("a kind {x}"),
    }
}

/// The record and its later versions, as the host states them (a later version has the record's kind).
fn versions(rec: &J, later: &J) -> (V, Vec<V>) {
    let k = kind_of(rec);
    (V::of(rec, k), later.arr().iter().map(|l| V::of(l, k)).collect())
}

fn st(s: &str) -> J {
    J::Str(s.to_string())
}

fn list(v: &[&str]) -> J {
    J::Arr(v.iter().map(|s| st(s)).collect())
}

fn refused(e: DeclarationRefusal) -> J {
    list(&["refused", e.as_str()])
}

fn w_roster(w: &J, room: &str) -> BTreeSet<String> {
    w.get("roster").and_then(|r| r.get(room)).map(|r| r.str_set()).unwrap_or_default()
}

fn w_owner(w: &J, node: &str) -> Option<String> {
    w.get("owners").and_then(|o| o.get(node)).and_then(|o| o.opt_s())
}

/// `audience::place` for a row over a world with this roster and no persons.
fn placed(row: &CRow, w: &J) -> Placed<String, String> {
    let roster = |r: &String| w_roster(w, r);
    let voice = |_: &String| None;
    let keys = |_: &String| BTreeSet::new();
    let person = PersonsOf { voice: &voice, keys: &keys };
    let history = |_: &String| None;
    let head = |_: &String, _: &String| Ok(BTreeSet::new());
    let joins = Joins { history: &history, at_head: &head };
    place(row, &roster, &person, &joins)
}

fn placement_of(p: &Placed<String, String>) -> Option<Placement> {
    match p {
        Placed::Placed(x, _) => Some(*x),
        _ => None,
    }
}

fn empty_w() -> J {
    J::Obj(BTreeMap::new())
}

/// What the crate answers for a case, written the way the model's answer is.
fn answer(fn_name: &str, a: &[J]) -> J {
    let w_arg = |i: usize| a.get(i).cloned().unwrap_or_else(empty_w);
    match fn_name {
        "reads" | "membership_of" | "declaration_refused" => {
            let (rec, later) = if fn_name == "declaration_refused" {
                (&a[0], &J::Null)
            } else {
                (&a[0], a.get(1).unwrap_or(&J::Null))
            };
            let (f, l) = versions(rec, later);
            let lv: Vec<Version<'_>> = l.iter().map(|x| x.v()).collect();
            match fn_name {
                "reads" => match reads(&f.v(), &lv) {
                    Ok(r) => st(r.as_str()),
                    Err(e) => refused(e),
                },
                "membership_of" => st(if seating_of(&f.v(), &lv) == Seating::Private { "private" } else { "public" }),
                _ => {
                    let later_version = a.get(1).is_some_and(|x| x.b());
                    let founding = later_version.then(|| {
                        let mut j = std::collections::BTreeMap::new();
                        if let Some(m) = a[0].get("founding_membership").filter(|m| !m.is_null()) {
                            j.insert("membership".to_string(), m.clone());
                        }
                        if let Some(m) = a[0].get("founding_subkind").filter(|m| !m.is_null()) {
                            j.insert("cohort_subkind".to_string(), m.clone());
                        }
                        V::of(&J::Obj(j), f.kind)
                    });
                    match declaration(&f.v(), founding.as_ref().map(|x| x.v()).as_ref()) {
                        Declared::Stands => list(&["ok"]),
                        Declared::ConcludesNothing => list(&["concludes_nothing"]),
                        Declared::Refused(e) => refused(e),
                    }
                }
            }
        }
        "live_listings" | "listing_shown" => {
            let room = a[1].s();
            let rows: Vec<&J> = a[0].arr().iter().collect();
            let listings: Vec<Listing<String>> = rows
                .iter()
                .filter(|r| r.at("family").s() == "community:listing" && r.at("room").opt_s().as_deref() == Some(room))
                .map(|r| Listing {
                    id: r.at("id").s().to_string(),
                    supersedes: r.get("supersedes").map(|s| s.strs()).unwrap_or_default(),
                    duty: r.get("duty").is_some_and(|d| d.b()),
                    withdrawn: r.get("withdrawn").is_some_and(|d| d.b()),
                })
                .collect();
            let ids = |v: Vec<String>| J::Arr(v.iter().map(|s| st(s)).collect());
            if fn_name == "live_listings" {
                return ids(live_listings(&listings));
            }
            let regards: Vec<Regard<String, String>> = rows
                .iter()
                .filter(|r| r.at("family").s().starts_with("regard:"))
                .map(|r| Regard {
                    signer: r.at("signer").s().to_string(),
                    positive: r.get("positive").is_some_and(|d| d.b()),
                    withdrawn: r.get("withdrawn").is_some_and(|d| d.b()),
                    about_room: r.at("family").s() == "regard:room",
                    at_federation: placement_of(&placed(&crow(r), &empty_w())) == Some(Placement::Commons),
                    names: r.get("names").map(|s| s.strs()).unwrap_or_default(),
                })
                .collect();
            ids(listing_shown(&listings, &regards, &a[2].str_set()))
        }
        "reply_shown" => {
            let w = w_arg(3);
            let rosters: Vec<BTreeSet<String>> =
                a.get(2).map(|r| r.arr().iter().map(|x| w_roster(&w, x.s())).collect()).unwrap_or_default();
            let refs: Vec<&BTreeSet<String>> = rosters.iter().collect();
            J::Bool(reply_shown(&a[0].s().to_string(), &a[1].str_set(), &refs))
        }
        "is_item" => {
            let (room, row, w) = (a[0].at("id").s().to_string(), crow(&a[1]), &a[2]);
            J::Bool(is_item(&room, &row, &placed(&row, w), w_roster(w, &room).contains(&row.signer)))
        }
        _ => {
            let (f, l) = versions(&a[0], &a[1]);
            let lv: Vec<Version<'_>> = l.iter().map(|x| x.v()).collect();
            let room = a[0].at("id").s().to_string();
            let reading = match reads(&f.v(), &lv) {
                Ok(r) => r,
                Err(e) => return refused(e),
            };
            match fn_name {
                "serves" | "may_read" | "ask_row" => {
                    // `ask_row`'s row is null where the node holds no such row
                    let row = (!a[2].is_null()).then(|| crow(&a[2]));
                    let w = a.last().unwrap();
                    let roster = w_roster(w, &room);
                    let serving = a[if fn_name == "serves" { 3 } else { 4 }].s();
                    let held = row.as_ref().is_some_and(|r| {
                        w.get("held").and_then(|h| h.get(serving)).is_some_and(|h| h.strs().contains(&r.id))
                    });
                    let node_serves = serves(&roster, w_owner(w, serving).as_ref(), held);
                    if fn_name == "serves" {
                        return J::Bool(node_serves.is_ok());
                    }
                    let asker = a[3].s().to_string();
                    let owner = w_owner(w, &asker);
                    let voice = |_: &String| None;
                    let keys = |_: &String| BTreeSet::new();
                    let person = PersonsOf { voice: &voice, keys: &keys };
                    let p = row.as_ref().map(|r| placed(r, w));
                    let seated_ = seated(&roster, &asker, owner.as_ref());
                    let who = Asker { key: &asker, owner: owner.as_ref(), person: &person, seated: seated_ };
                    let got = ask_row(reading, &room, row.as_ref().zip(p.as_ref()), &who, node_serves.is_ok());
                    if fn_name == "ask_row" {
                        return match got {
                            Read::OnAsk => list(&["read", "on_ask"]),
                            Read::ByAudience => list(&["read", "audience"]),
                            Read::No(why) => list(&["refused", why.as_str()]),
                            Read::NotHeld => list(&["not_held"]),
                        };
                    }
                    // `may_read` is `ask_row` for a row the node holds
                    let held_got =
                        may_read(reading, &room, row.as_ref().unwrap(), p.as_ref().unwrap(), &who, node_serves.is_ok());
                    assert_eq!(got, held_got);
                    J::Bool(matches!(got, Read::OnAsk | Read::ByAudience))
                }
                "acceptance_counts" => {
                    let w = &a[4];
                    let nodes: Vec<JoinerNode> = a[3]
                        .arr()
                        .iter()
                        .filter_map(|n| {
                            let b = w.get("bindings").and_then(|b| b.get(n.s())).filter(|b| !b.is_null())?;
                            let row = crow(b);
                            Some(JoinerNode {
                                live: w_owner(w, n.s()).is_some(),
                                owner_binding: is_owner_binding(&row),
                                placed: placement_of(&placed(&row, &empty_w())),
                            })
                        })
                        .collect();
                    J::Bool(acceptance_counts(reading, &nodes) == Acceptance::Counts)
                }
                "viewer_link" => {
                    let leg = match a[3].s() {
                        "ask" => ViewerLeg::Ask,
                        "send" => ViewerLeg::Send,
                        "relay" => ViewerLeg::Relay,
                        x => panic!("a leg {x}"),
                    };
                    list(&[viewer_link(reading, a[2].b(), leg).as_str()])
                }
                "holding" => {
                    let w = &a[3];
                    let on = w_owner(w, a[2].s()).is_some_and(|o| w_roster(w, &room).contains(&o));
                    let h = holding(reading, on);
                    J::Arr(vec![
                        st(if h.placement == Placement::Commons { "federation" } else { "room" }),
                        J::Bool(h.counts),
                    ])
                }
                "publisher_allowed" => match publisher_allowed(reading, a[2].b()) {
                    Publisher::NotAsked => list(&["not_asked"]),
                    Publisher::Allowed => list(&["allowed"]),
                    Publisher::NotMember => list(&["refused", Publisher::NotMember.as_str()]),
                },
                "leave_forces_rotation" => {
                    let who = if a[2].s() == "viewer" { Leaver::Viewer } else { Leaver::Member };
                    J::Bool(leave_forces_rotation(reading, who))
                }
                x => panic!("a function {x}"),
            }
        }
    }
}

/// The model's answer, in the form `answer` writes: a list of rows (`live_listings`) is the list of their ids.
fn want_of(fn_name: &str, want: &J) -> J {
    if fn_name == "live_listings" {
        J::Arr(want.arr().iter().map(|r| st(r.at("id").s())).collect())
    } else {
        want.clone()
    }
}

#[test]
fn a_public_room() {
    let fx = fixture("public_rooms.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for c in fx.at("cases").arr() {
        n += 1;
        let f = c.at("fn").s();
        let got = answer(f, c.at("args").arr());
        let want = want_of(f, c.at("want"));
        if got != want {
            bad += 1;
            eprintln!("{} ({f}): got {got:?}, want {want:?}", c.at("name").s());
        }
    }
    report("public rooms (check_public_rooms.py)", n, bad);
    assert_eq!(bad, 0);
}

/// The refusals are typed and carry the model's tokens.
#[test]
fn the_tokens() {
    assert_eq!(DeclarationRefusal::PrivateRefused.as_str(), "membership_private_refused");
    assert_eq!(DeclarationRefusal::NotACommunity.as_str(), "membership_not_a_community");
    assert_eq!(Publisher::NotMember.as_str(), "av_binding_publisher_not_member");
    // the text's four names (rc26), each with what it is
    assert_eq!(Seat::BandNotAdult.token(), Some("public_seat_band_not_adult")); // a report to the person's own surface, no refusal of a row
    assert_eq!(Seat::Open.token(), None);
    assert_eq!(NotServed::NotAMembersNode.as_str(), "public_room_not_a_member_node"); // a refusal of the request
    assert_eq!(NotRead::NotAMembersNode.as_str(), "public_room_not_a_member_node");
    assert_eq!(NotRead::PublicRoomRowNotPlaced.as_str(), "public_room_row_not_placed"); // a refusal of the request
    assert_eq!(Acceptance::Unannounced.as_str(), "membership_acceptance_unannounced"); // not counted: the row is kept

    // a room read by its roster keeps its own words, as before
    assert_eq!(NotRead::NotPlaced.as_str(), "not_placed");
    assert_eq!(NotRead::NotAudience.as_str(), "not_audience");
}

/// ONE ANSWER (CIRISConstitution#338, derived): a row the node holds for another audience is answered as a row it does not hold, for every asker it is
/// not read by, in either reading, at a member's node and at another. No answer to an asker tells the two apart.
#[test]
fn no_answer_tells_a_row_held_for_another_audience_from_one_not_held() {
    let row = CRow {
        id: "a3".into(),
        family: "ownership:owner:node:v1".into(),
        scope: "addressed".into(),
        room: Some("r".into()),
        signer: "alice".into(),
        named: vec!["alice".into()],
        names: vec![],
        concluded: true,
    };
    let room = "r".to_string();
    let placed = Placed::Placed(Placement::Addressed, ciris_kernel::audience::Audience::Keys(BTreeSet::from(["alice".to_string()])));
    let voice = |_: &String| None;
    let keys = |_: &String| BTreeSet::new();
    let person = PersonsOf { voice: &voice, keys: &keys };
    let asker_key = "bob".to_string();
    let mut n = 0;
    for reading in [Reading::Anyone, Reading::Roster] {
        for node_serves in [true, false] {
            for seated in [true, false] {
                let asker = Asker { key: &asker_key, owner: None, person: &person, seated };
                let held = ask_row(reading, &room, Some((&row, &placed)), &asker, node_serves);
                let none = ask_row::<CRow>(reading, &room, None, &asker, node_serves);
                assert_eq!(held, none, "{reading:?} served {node_serves} seated {seated}");
                n += 1;
            }
        }
    }
    assert_eq!(n, 8);
    // and the one answer of a public room is the text's token, for a seated asker too
    let asker = Asker { key: &asker_key, owner: None, person: &person, seated: true };
    assert_eq!(ask_row::<CRow>(Reading::Anyone, &room, None, &asker, true), Read::No(NotRead::PublicRoomRowNotPlaced));
    assert_eq!(ask_row::<CRow>(Reading::Roster, &room, None, &asker, true), Read::NotHeld);
}
