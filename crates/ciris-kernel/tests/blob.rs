//! Differential (kernel 0.6.6): no byte of a blob moves without a receipt at its source (CC 3.1.3.3, CC 5.3.2). The
//! offer's and the receive's gates (`blob::may_offer`, `blob::may_receive`) and the receipt's held reading
//! (`blob::held_here`) against `models/causal_kernel/blob.py` (fixture `blob.json`, written by `check_blob.py`), and
//! the words of the answers by hand.
#![allow(clippy::type_complexity)]

mod common;
use ciris_kernel::audience::{AudienceRow, Joins, PersonsOf};
use ciris_kernel::blob::{held_here, may_offer, may_receive, CustodyRow, FileRow, Pending, Refusal, Verdict};
use ciris_kernel::copy::{Gone, LinkFacts, Readings, Sending};
use ciris_kernel::planes::LinkShaping;
use ciris_kernel::Wait;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

struct FRow {
    id: String,
    family: String,
    scope: String,
    room: Option<String>,
    signer: String,
    named: Vec<String>,
    names: Vec<String>,
    digest: String,
    redacted: Vec<String>,
    carries: bool,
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
    // a statement whose `redacted_claim_keys` holds the digest is the naming row (CC C18)
    fn names_digest(&self, d: &String) -> bool {
        self.digest == *d || self.redacted.contains(d)
    }
    fn carries_bytes(&self) -> bool {
        self.carries
    }
}

struct CRow {
    id: String,
    digest: String,
    here: bool,
    holder: String,
    scope: String,
    room: Option<String>,
    instant: i64,
    withdrawn: bool,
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
        self.here
    }
    fn holder(&self) -> &String {
        &self.holder
    }
    fn scope(&self) -> &str {
        &self.scope
    }
    fn room(&self) -> Option<&String> {
        self.room.as_ref()
    }
    fn instant(&self) -> &i64 {
        &self.instant
    }
    fn withdrawn(&self) -> bool {
        self.withdrawn
    }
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
        digest: j.at("digest").s().to_string(),
        redacted: j.get("redacted_claim_keys").map(|v| v.strs()).unwrap_or_default(),
        carries: j.get("carries_bytes").map(|v| v.b()).unwrap_or(true),
    }
}

fn crow(j: &J) -> CRow {
    CRow {
        id: j.at("id").s().to_string(),
        digest: j.at("digest").s().to_string(),
        here: j.at("here").b(),
        holder: j.at("holder").s().to_string(),
        scope: j.at("scope").s().to_string(),
        room: j.get("room").and_then(|v| v.opt_s()),
        instant: j.at("instant").i(),
        withdrawn: j.at("withdrawn").b(),
    }
}

fn strmap(j: Option<&J>) -> BTreeMap<String, String> {
    j.map(|o| o.obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()).unwrap_or_default()
}

fn listmap(j: Option<&J>) -> BTreeMap<String, BTreeSet<String>> {
    j.map(|o| o.obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect()).unwrap_or_default()
}

fn link_of(j: &J) -> LinkFacts<String> {
    LinkFacts {
        attributed: j.at("attributed").opt_s(),
        key_matches_row: j.at("key_matches_row").b(),
        announced: j.at("announced").b(),
        shaping: match j.at("shaping").s() {
            "none" => LinkShaping::None,
            "offering" => LinkShaping::Offering,
            "shaped_only" => LinkShaping::ShapedOnly { frame_limit: j.at("frame_limit").i() as u64 },
            other => panic!("shaping {other}"),
        },
        wants: ciris_kernel::copy::Want::Row,
        whole_size: j.at("size").i() as u64,
    }
}

// the verdict, written the way the model writes it: (word, the row waited on)
fn render(v: &Verdict<String>) -> (String, Option<String>) {
    match v {
        Verdict::Wait(Pending::Row(x)) => (v.word().to_string(), Some(x.clone())),
        other => (other.word().to_string(), None),
    }
}

#[test]
fn the_gates_of_a_blob() {
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let files: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
        let custody: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
        let (files, custody): (Vec<&FRow>, Vec<&CRow>) = (files.iter().collect(), custody.iter().collect());
        let w = case.at("w");
        let me = w.at("me").s().to_string();
        let roster = listmap(w.get("roster"));
        let withdrawn: BTreeMap<String, BTreeMap<String, u8>> = w
            .get("withdrawn")
            .map(|o| {
                o.obj()
                    .iter()
                    .map(|(k, v)| {
                        (
                            k.clone(),
                            v.arr().iter().map(|p| (p.arr()[0].s().to_string(), p.arr()[1].i() as u8)).collect(),
                        )
                    })
                    .collect()
            })
            .unwrap_or_default();
        let taken = listmap(w.get("taken_down"));
        let lacks = strmap(w.get("lacks"));

        let roster_of = |r: &String| roster.get(r).cloned().unwrap_or_default();
        let voice = |_: &String| -> Option<String> { None };
        let keys_of = |_: &String| BTreeSet::new();
        let person = PersonsOf { voice: &voice, keys: &keys_of };
        let history = |_: &String| None;
        let head = |_: &String, _: &String| -> Result<BTreeSet<String>, Wait<String>> { Ok(BTreeSet::new()) };
        let joins = Joins { history: &history, at_head: &head };
        let owner_of = |_: &String| -> Option<String> { None };
        let wd = |i: &String| -> Result<Option<Gone<String>>, Wait<String>> {
            Ok(withdrawn.get(i).map(|by| Gone { by: by.clone() }))
        };
        let td = |i: &String| -> Vec<String> { taken.get(i).map(|s| s.iter().cloned().collect()).unwrap_or_default() };
        let ts = |_: &String| -> Result<bool, Wait<String>> { Ok(true) };
        let lp = |_: &String| false;
        let lk = |r: &FRow| lacks.get(&r.id).map(|x| Wait(x.clone()));
        let no = |_: &String| false;
        let no_row = |_: &FRow| false;
        let sd = |_: &String, _: &FRow| Sending::NotReplicated;
        let rd = Readings::<FRow> {
            me: &me,
            roster: &roster_of,
            person: &person,
            joins: &joins,
            owner_of: &owner_of,
            withdrawn: &wd,
            taken_down: &td,
            takedown_settled: &ts,
            lapsed: &lp,
            lacks: &lk,
            trusted: &no,
            named_by_trusted: &no,
            required: &no_row,
            stranger_public: &no_row,
            sending: &sd,
        };
        let holding: BTreeSet<String> = case.at("holding").str_set();
        let digest = case.at("digest").s().to_string();
        let link = link_of(case.at("link"));
        let got = if case.at("side").s() == "offer" {
            let peer = case.at("peer").s().to_string();
            may_offer(
                files.as_slice(),
                custody.as_slice(),
                &peer,
                &holding,
                &digest,
                &link,
                case.at("bytes_held").b(),
                &rd,
            )
        } else {
            may_receive(files.as_slice(), custody.as_slice(), &holding, &digest, &link, &rd)
        };
        let got = render(&got);
        let want = (case.at("want").s().to_string(), case.at("row").opt_s());
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
        }
    }
    report("a blob moves only with a receipt at its source (check_blob.py case table)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_receipt_is_held() {
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("held").arr() {
        let rows: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
        let rows: Vec<&CRow> = rows.iter().collect();
        let holders = case.at("holders").str_set();
        let room = case.get("room").and_then(|v| v.opt_s());
        let got = held_here(rows.as_slice(), &"d1".to_string(), &holders, case.at("scope").s(), room.as_ref()).cloned();
        let want = case.at("want").opt_s();
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
        }
    }
    report("the receipt is held, not live (check_blob.py held readings)", n, bad);
    assert_eq!(bad, 0);
}

/// the tokens: one per distinct answer
#[test]
fn the_answers_have_words() {
    use ciris_kernel::planes::Refusal as P;
    let words = [
        (Refusal::BytesInRow, "bytes_in_row"),
        (Refusal::NoFileRow, "no_file_row"),
        (Refusal::UnsolicitedBlob, "unsolicited_blob"),
        (Refusal::BytesNotHeld, "bytes_not_held"),
        (Refusal::SenderNoReceipt, "sender_no_receipt"),
        (Refusal::Route("withdrawn"), "withdrawn"),
        (Refusal::Plane(P::TooLarge), "too_large"),
        (Refusal::Plane(P::ShapedFrameLimit), "shaped_frame_limit"),
    ];
    for (r, w) in words {
        assert_eq!(r.as_str(), w);
        assert_eq!(Verdict::<String>::Refuse(r).word(), w);
    }
    assert_eq!(Verdict::<String>::Go.word(), "go");
    assert_eq!(Pending::Row("x".to_string()).as_str(), "wait_row");
    assert_eq!(Verdict::<String>::Wait(Pending::OwnReceipt).word(), "own_receipt_pending");
}
