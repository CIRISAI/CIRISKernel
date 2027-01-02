//! Differential (kernel 0.9.0, CC 3.2, CC 5.2): what a node that has no owner binding in force has in a room, an audience and a
//! count, against `models/causal_kernel/check_half_binding.py` (fixture `half_binding.json`). A binding the node has not cosigned
//! (the owner's voice alone, or the node's alone, in either arrival order) is held and in force for nobody; the owner reads answer none,
//! the node is on no roster and no person, a row that reaches it only through its owner is not for it (`copy::route`, `blob::may_receive`),
//! and only an explicit signed act (a member seat the node accepted, an addressed row naming it) gives it standing of its own.
#![allow(clippy::type_complexity)]

use crate::common;
use ciris_kernel::audience::{AudienceRow, Joins, PersonsOf};
use ciris_kernel::blob::{may_receive, CustodyRow, DigestKind, FileRow};
use ciris_kernel::copy::{route, Gone, LinkFacts, Party, Readings, Route, Sending};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::planes::LinkShaping;
use ciris_kernel::seat::{live_owner, members_at_row, person_at, seat_rule, Obj};
use ciris_kernel::Wait;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone)]
struct FRow {
    id: String,
    family: String,
    scope: String,
    room: Option<String>,
    signer: String,
    named: Vec<String>,
    names: Vec<String>,
    digest: String,
    kinds: std::collections::BTreeMap<String, String>,
}

impl AudienceRow for FRow {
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
        true
    }
}

impl FileRow for FRow {
    type Digest = String;
    fn digest(&self) -> &String {
        &self.digest
    }
    fn digest_kind(&self, d: &String) -> Option<DigestKind> {
        match self.kinds.get(d).map(String::as_str) {
            Some("file") => Some(DigestKind::File),
            Some("own") => Some(DigestKind::Own),
            Some("consent") => Some(DigestKind::Consent),
            _ => None,
        }
    }
}

struct CRow {
    id: String,
    digest: String,
    holder: String,
    scope: String,
}

impl CustodyRow for CRow {
    type Id = String;
    type Key = String;
    type Digest = String;
    type T = i64;
    fn id(&self) -> &String {
        &self.id
    }
    fn digest(&self) -> &String {
        &self.digest
    }
    fn here(&self) -> bool {
        true
    }
    fn holder(&self) -> &String {
        &self.holder
    }
    fn scope(&self) -> &str {
        &self.scope
    }
    fn room(&self) -> Option<&String> {
        None
    }
    fn instant(&self) -> &i64 {
        &10
    }
    fn withdrawn(&self) -> bool {
        false
    }
    fn lapsed(&self) -> bool {
        false
    }
}

// the kinds a row states for the digests it names (`digest_kinds`: {digest: kind}); a row that states none states nothing
fn kinds_of(j: &J) -> std::collections::BTreeMap<String, String> {
    j.get("digest_kinds")
        .filter(|v| !v.is_null())
        .map(|v| v.obj().iter().map(|(k, w)| (k.clone(), w.s().to_string())).collect())
        .unwrap_or_default()
}

fn frow(j: &J) -> FRow {
    FRow {
        id: j.at("id").s().to_string(),
        family: j.at("family").s().to_string(),
        scope: j.at("scope").s().to_string(),
        room: j.get("room").and_then(|v| v.opt_s()),
        signer: j.at("signer").s().to_string(),
        named: j.at("named").strs(),
        names: j.at("names").strs(),
        digest: j.get("digest").and_then(|v| v.opt_s()).unwrap_or_default(),
        kinds: kinds_of(j),
    }
}

// the readings of a node `me` whose live owner is `owner`, with the roster of room `f`
fn with_node<T>(
    me: &str,
    owner: Option<&String>,
    members: &BTreeSet<String>,
    f: impl FnOnce(&Readings<'_, FRow>) -> T,
) -> T {
    let me = me.to_string();
    let roster = |_: &String| members.clone();
    let voice = |_: &String| -> Option<String> { None };
    let keys_of = |_: &String| BTreeSet::new();
    let person = PersonsOf { voice: &voice, keys: &keys_of };
    let history = |_: &String| None;
    let head = |_: &String, _: &String| -> Result<BTreeSet<String>, Wait<String>> { Ok(BTreeSet::new()) };
    let joins = Joins { history: &history, at_head: &head };
    let owner_of = |k: &String| -> Option<String> {
        if *k == me {
            owner.cloned()
        } else {
            None
        }
    };
    let wd = |_: &String| -> Result<Option<Gone<String>>, Wait<String>> { Ok(None) };
    let td = |_: &String| -> Vec<String> { Vec::new() };
    let ts = |_: &String| -> Result<bool, Wait<String>> { Ok(true) };
    let lp = |_: &String| false;
    let lk = |_: &FRow| None;
    let no = |_: &String| false;
    let no_row = |_: &FRow| false;
    let sd = |_: &String, _: &FRow| Sending::NotReplicated;
    let rd = Readings::<FRow> {
        me: &me,
        roster: &roster,
        person: &person,
        joins: &joins,
        owner_of: &owner_of,
        withdrawn: &wd,
        taken_down: &td,
        takedown_settled: &ts,
        in_content: &|_| Ok(true),
        lapsed: &lp,
        lacks: &lk,
        trusted: &no,
        named_by_trusted: &no,
        required: &no_row,
        stranger_public: &no_row,
        sending: &sd,
    };
    f(&rd)
}

fn word(r: &Route<String>) -> String {
    match r {
        Route::Hold(_) => "hold".into(),
        Route::Discard(why) => why.as_str().into(),
        other => format!("{other:?}"),
    }
}

#[test]
fn a_node_with_no_binding_in_force_has_no_standing() {
    let fx = fixture("half_binding.json");
    let law = law_of(fixture("owner_lane.json").at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        for reversed in [false, true] {
            let refs: BTreeMap<String, String> =
                case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let mut rows = rows_with_refs(case.at("rows").arr(), &refs);
            if reversed {
                rows.reverse();
            }
            let c = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let node = "N".to_string();
            let owner = live_owner(&c, &law, &DictCut, &node);
            let members =
                members_at_row(&c, &law, &DictCut, &"at".to_string(), &Obj::Row("f".to_string())).unwrap_or_default();
            let person =
                c.g.idx(&"at".to_string())
                    .and_then(|i| person_at(&c, i, &law, &DictCut, &node, &ciris_kernel::seat::Place::Any));
            let fl = case.at("files");
            let route_of = |k: &str| {
                let row = frow(fl.at(k));
                with_node("N", owner.as_ref(), &members, |rd| {
                    let link = LinkFacts {
                        attributed: None,
                        key_matches_row: true,
                        announced: true,
                        shaping: LinkShaping::Offering,
                        wants: ciris_kernel::copy::Want::Row,
                        whole_size: 0,
                    };
                    word(&route(&row, &Party::Me, &link, rd).0)
                })
            };
            let file = frow(fl.at("file_a"));
            let cust = CRow { id: "c9".into(), digest: "d1".into(), holder: "a".into(), scope: "self".into() };
            let holding: BTreeSet<String> = ["a".to_string()].into();
            let bytes = with_node("N", owner.as_ref(), &members, |rd| {
                let link = LinkFacts {
                    attributed: Some("a".into()),
                    key_matches_row: true,
                    announced: true,
                    shaping: LinkShaping::Offering,
                    wants: ciris_kernel::copy::Want::Row,
                    whole_size: 20000,
                };
                may_receive(&[&file], &[&cust], &holding, &"d1".to_string(), &link, rd).word().to_string()
            });
            let got = (
                owner.clone(),
                members.contains("N"),
                person.is_some(),
                route_of("self_a"),
                route_of("room_b"),
                route_of("to_n"),
                bytes,
            );
            let want = (
                case.at("owner").opt_s(),
                case.at("member").b(),
                false,
                case.at("self_a").s().to_string(),
                case.at("room_b").s().to_string(),
                case.at("to_n").s().to_string(),
                case.at("bytes").s().to_string(),
            );
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("  {} (reversed {reversed}): crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report("a node with no binding in force has no standing of its own (check_half_binding.py)", n, bad);
    assert_eq!(bad, 0);
}
