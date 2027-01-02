//! Differential (kernel 0.6.6): no byte of a blob moves without a receipt at its source (CC 3.1.3.3, CC 5.3.2). The
//! offer's and the receive's gates (`blob::may_offer`, `blob::may_receive`) and the receipt's held reading
//! (`blob::held_here`) against `models/causal_kernel/blob.py` (fixture `blob.json`, written by `check_blob.py`), and
//! the words of the answers by hand.
#![allow(clippy::type_complexity)]

use crate::common;
use ciris_kernel::audience::{contains, Audience, AudienceRow, Joins, PersonsOf};
use ciris_kernel::blob::{
    arrived, arrived_for, custody_for, held_here, kept_by_other_row, may_offer, may_offer_under, may_receive, Custody,
    CustodyRow, DigestKind, FileRow, HeldUnder, Kept, Pending, Refusal, Verdict,
};
use ciris_kernel::copy::{Gone, LinkFacts, Party, Readings, Sending};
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
    kinds: std::collections::BTreeMap<String, String>,
    redacted: Vec<String>,
    carries: bool,
    inst: Option<(String, Option<u64>, Vec<String>)>,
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
    fn digest_kind(&self, d: &String) -> Option<DigestKind> {
        match self.kinds.get(d).map(String::as_str) {
            Some("file") => Some(DigestKind::File),
            Some("own") => Some(DigestKind::Own),
            Some("consent") => Some(DigestKind::Consent),
            _ => None,
        }
    }
    // an installer row's own bytes, or a chunk its manifest lists: the host's fact (the fixture's `installer`)
    fn installer_bytes_of(&self, d: &String) -> Option<ciris_kernel::blob::InstallerBytes> {
        let (own, entry, chunks) = self.inst.as_ref()?;
        (d == own || chunks.contains(d)).then_some(ciris_kernel::blob::InstallerBytes { entry: *entry })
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
    lapsed: bool,
    names: Vec<String>,
}

// a custody report is a row of the family `custody:ack`, placed at the content's scope and room, signed by its holder
impl AudienceRow for CRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &str {
        "custody:ack"
    }
    fn scope(&self) -> &str {
        &self.scope
    }
    fn room(&self) -> Option<&String> {
        self.room.as_ref()
    }
    fn signer(&self) -> &String {
        &self.holder
    }
    fn named(&self) -> &[String] {
        &[]
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn concluded(&self) -> bool {
        true
    }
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
    fn lapsed(&self) -> bool {
        self.lapsed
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
        digest: j.at("digest").s().to_string(),
        kinds: kinds_of(j),
        redacted: j.get("redacted_claim_keys").map(|v| v.strs()).unwrap_or_default(),
        carries: j.get("carries_bytes").map(|v| v.b()).unwrap_or(true),
        inst: j.get("installer").filter(|v| !v.is_null()).map(|i| {
            (
                i.at("own").s().to_string(),
                i.get("entry").filter(|x| !x.is_null()).map(|x| x.i() as u64),
                i.get("chunks").filter(|x| !x.is_null()).map(|x| x.strs()).unwrap_or_default(),
            )
        }),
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
        lapsed: j.get("lapsed").is_some_and(|v| v.b()),
        names: j.get("names").map(|v| v.strs()).unwrap_or_default(),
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
        Verdict::Wait(Pending::Row(x)) | Verdict::Wait(Pending::TreeBlob(x)) => (v.word().to_string(), Some(x.clone())),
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
        // the rows not in their room's content, and the row a content answer waits on (CIRISConstitution#348): a fact of the world
        let not_in: BTreeSet<String> = w.get("not_in_content").map(|v| v.str_set()).unwrap_or_default();
        let content_waits = strmap(w.get("content_waits"));
        let ic = |i: &String| -> Result<bool, Wait<String>> {
            match content_waits.get(i) {
                Some(x) => Err(Wait(x.clone())),
                None => Ok(!not_in.contains(i)),
            }
        };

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
            in_content: &ic,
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

#[test]
fn families_that_declare_no_size() {
    use ciris_kernel::planes::{
        approval_family, blob_family, custody_family, plane_bytes_undeclared, sized_family, Plane,
    };
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for c in fx.at("families").arr() {
        n += 1;
        let f = c.at("family").s();
        let got = (blob_family(f), sized_family(f), custody_family(f), approval_family(f));
        let want = (c.at("blob").b(), c.at("sized").b(), c.at("custody").b(), c.at("approval").b());
        if got != want {
            bad += 1;
            eprintln!("family {f}: got {got:?}, want {want:?}");
        }
    }
    for c in fx.at("undeclared").arr() {
        n += 1;
        let (shaping, want) = (c.at("shaping").s(), c.at("want").s());
        let link = match shaping {
            "none" => LinkShaping::None,
            "offering" => LinkShaping::Offering,
            _ => LinkShaping::ShapedOnly { frame_limit: 65_600 },
        };
        let got = match plane_bytes_undeclared(link) {
            Plane::Single => "single",
            Plane::Row => "row",
            Plane::Bulk => "bulk",
        };
        if got != want {
            bad += 1;
            eprintln!("undeclared {shaping}: got {got}, want {want}");
        }
    }
    for c in fx.at("arrived").arr() {
        n += 1;
        let link = match c.at("shaping").s() {
            "none" => LinkShaping::None,
            "offering" => LinkShaping::Offering,
            _ => LinkShaping::ShapedOnly { frame_limit: 65_600 },
        };
        let ceiling = c.get("ceiling").filter(|x| !x.is_null()).map(|x| x.i() as u64);
        let got: Vec<String> = match arrived(link, c.at("length").i() as u64, c.at("digest_ok").b(), ceiling) {
            Ok(()) => vec!["ok".to_string()],
            Err(f) => vec!["failed".to_string(), f.as_str().to_string()],
        };
        let want = c.at("want").strs();
        if got != want {
            bad += 1;
            eprintln!("{}: got {got:?}, want {want:?}", c.at("name").s());
        }
    }
    for c in fx.at("installer_bytes").arr() {
        use ciris_kernel::blob::{installer_arrived, Chunked, InstallerArrived};
        n += 1;
        let u = |k: &str| c.get(k).filter(|x| !x.is_null()).map(|x| x.i() as u64);
        let chunked = c.get("chunk_sizes").filter(|x| !x.is_null()).map(|cs| Chunked {
            chunk_sizes: cs.arr().iter().map(|x| x.i() as u64).collect(),
            total_size: u("total_size").unwrap_or(u64::MAX),
            joined_len: u("joined_len").unwrap_or(u64::MAX),
        });
        let got = match installer_arrived(u("entry"), u("length").unwrap_or(0), c.at("sha_ok").b(), chunked.as_ref()) {
            InstallerArrived::Ok => "ok",
            InstallerArrived::Mismatch => "mismatch",
            InstallerArrived::WaitTreeBlob => "wait_tree_blob",
            _ => "other",
        };
        if vec![got.to_string()] != c.at("want").strs() {
            bad += 1;
            eprintln!("{}: got {got}, want {:?}", c.at("name").s(), c.at("want").strs());
        }
    }
    assert_eq!(Pending::TreeBlob("x".to_string()).as_str(), "wait_tree_blob");
    report(
        "families that declare no size, the plane of an undeclared fetch, and the bytes arrived (check_blob.py)",
        n,
        bad,
    );
    assert_eq!(bad, 0);
}

// the readings of a fixture world `w` (roster, persons, withdrawn, taken_down, lapsed, lacks), handed to `f`
fn with_readings<T>(w: &J, f: impl FnOnce(&Readings<'_, FRow>) -> T) -> T {
    let me = w.at("me").s().to_string();
    let roster = listmap(w.get("roster"));
    let persons = strmap(w.get("persons"));
    let withdrawn: BTreeMap<String, BTreeMap<String, u8>> = w
        .get("withdrawn")
        .map(|o| {
            o.obj()
                .iter()
                .map(|(k, v)| {
                    (k.clone(), v.arr().iter().map(|p| (p.arr()[0].s().to_string(), p.arr()[1].i() as u8)).collect())
                })
                .collect()
        })
        .unwrap_or_default();
    let taken = listmap(w.get("taken_down"));
    let lapsed: BTreeSet<String> = w.get("lapsed").map(|v| v.str_set()).unwrap_or_default();
    let lacks = strmap(w.get("lacks"));
    // the rows not in their room's content, and the row a content answer waits on (CIRISConstitution#348): a fact of the world
    let not_in: BTreeSet<String> = w.get("not_in_content").map(|v| v.str_set()).unwrap_or_default();
    let content_waits = strmap(w.get("content_waits"));
    let ic = |i: &String| -> Result<bool, Wait<String>> {
        match content_waits.get(i) {
            Some(x) => Err(Wait(x.clone())),
            None => Ok(!not_in.contains(i)),
        }
    };
    let roster_of = |r: &String| roster.get(r).cloned().unwrap_or_default();
    let voice = |k: &String| -> Option<String> { persons.get(k).cloned() };
    let keys_of =
        |p: &String| -> BTreeSet<String> { persons.iter().filter(|(_, v)| *v == p).map(|(k, _)| k.clone()).collect() };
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
    let lp = |i: &String| lapsed.contains(i);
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
        in_content: &ic,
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

// the rows with these ids among `files`
fn pick<'a>(files: &[&'a FRow], ids: &J) -> Vec<&'a FRow> {
    let ids = ids.strs();
    files.iter().copied().filter(|f| ids.contains(&f.id)).collect()
}

fn custody_word(c: &Custody<String>) -> (String, Option<String>) {
    match c {
        Custody::Allowed => ("allowed".into(), None),
        Custody::NotForAudience => ("not_for_audience".into(), None),
        Custody::Wait(x) => ("wait".into(), Some(x.clone())),
        Custody::NeedsConsent => ("needs_consent".into(), None),
    }
}

/// CC 3.1.3.3: when a node may say it holds a blob for a row
#[test]
fn custody_of_a_blob() {
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("custody").arr() {
        let rows: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
        let files: Vec<&FRow> = rows.iter().collect();
        let b = files.iter().copied().find(|f| f.id == case.at("b").s()).unwrap();
        let digest = "d1".to_string();
        let got = with_readings(case.at("w"), |rd| {
            if case.at("entries").is_null() {
                custody_for(b, HeldUnder::PreRecord, &files, &digest, rd)
            } else {
                let entries = pick(&files, case.at("entries"));
                custody_for(b, HeldUnder::Recorded(&entries), &files, &digest, rd)
            }
        });
        let want = case.at("want");
        let want = match want {
            J::Arr(a) => ("wait".to_string(), Some(a[1].s().to_string())),
            other => (other.s().to_string(), None),
        };
        n += 1;
        if custody_word(&got) != want {
            bad += 1;
            eprintln!("  {}: crate {:?}, model {want:?}", case.at("name").s(), custody_word(&got));
        }
    }
    report("a node holds a blob for a row only under a row with its audience (check_blob.py custody)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn an_audience_contains_another() {
    let fx = fixture("blob.json");
    let persons = strmap(Some(fx.at("persons")));
    let voice = |k: &String| -> Option<String> { persons.get(k).cloned() };
    let keys_of =
        |p: &String| -> BTreeSet<String> { persons.iter().filter(|(_, v)| *v == p).map(|(k, _)| k.clone()).collect() };
    let person = PersonsOf { voice: &voice, keys: &keys_of };
    let aud = |j: &J| match j {
        J::Str(_) => Audience::Everyone,
        _ => Audience::Keys(j.str_set()),
    };
    let (mut n, mut bad) = (0usize, 0usize);
    for c in fx.at("contains").arr() {
        n += 1;
        let got = contains(&aud(c.at("a")), &aud(c.at("b")), &person);
        if got != c.at("want").b() {
            bad += 1;
            eprintln!("  {}: crate {got}", c.at("name").s());
        }
    }
    report("an audience contains another (check_blob.py contains)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_blob_kept_by_another_row() {
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("kept").arr() {
        let rows: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
        let files: Vec<&FRow> = rows.iter().collect();
        let digest = "d1".to_string();
        let gone = case.at("withdrawn").s().to_string();
        let got = with_readings(case.at("w"), |rd| {
            if case.at("entries").is_null() {
                kept_by_other_row(&gone, &files, &digest, HeldUnder::PreRecord, rd)
            } else {
                let entries = pick(&files, case.at("entries"));
                kept_by_other_row(&gone, &files, &digest, HeldUnder::Recorded(&entries), rd)
            }
        });
        n += 1;
        let word = match &got {
            Kept::Goes => vec!["goes".to_string()],
            Kept::ByRow(r) => vec!["kept".to_string(), r.clone()],
            Kept::Unstated(r) => vec!["kept_unstated".to_string(), r.clone()],
            _ => vec!["other".to_string()],
        };
        // a case states the reason only where it is the point of the case (`why` is null otherwise)
        let why_differs = !case.at("why").is_null() && word != case.at("why").strs();
        if got.is_kept() != case.at("want").b() || why_differs {
            bad += 1;
            eprintln!("  {}: crate {word:?}, model {:?}", case.at("name").s(), case.at("why").strs());
        }
    }
    report("a blob is kept by another row only where it has custody (check_blob.py kept)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_offer_reads_custody() {
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("offer_custody").arr() {
        let rows: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
        let files: Vec<&FRow> = rows.iter().collect();
        let crows: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
        let custody: Vec<&CRow> = crows.iter().collect();
        let link = LinkFacts {
            attributed: Some("bob".to_string()),
            key_matches_row: true,
            announced: true,
            shaping: LinkShaping::Offering,
            wants: ciris_kernel::copy::Want::Row,
            whole_size: 20000,
        };
        let holding: BTreeSet<String> = ["me".to_string()].into();
        let digest = "d1".to_string();
        let peer = "bob".to_string();
        let got = with_readings(case.at("w"), |rd| {
            if case.at("entries").is_null() {
                may_offer(
                    files.as_slice(),
                    custody.as_slice(),
                    &peer,
                    &holding,
                    &digest,
                    &link,
                    case.at("bytes_held").b(),
                    rd,
                )
            } else {
                let entries = pick(&files, case.at("entries"));
                may_offer_under(
                    files.as_slice(),
                    custody.as_slice(),
                    &peer,
                    &holding,
                    &digest,
                    &link,
                    case.at("bytes_held").b(),
                    rd,
                    HeldUnder::Recorded(&entries),
                )
            }
        });
        let got = render(&got);
        let want = (case.at("want").s().to_string(), case.at("row").opt_s());
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
        }
    }
    report("the offer reads custody before the node's own receipt (check_blob.py offer_custody)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn custody_has_words() {
    assert_eq!(Pending::<String>::CustodyNotForAudience.as_str(), "custody_not_for_audience");
    assert_eq!(Verdict::<String>::Wait(Pending::CustodyNotForAudience).word(), "custody_not_for_audience");
    assert_eq!(Verdict::<String>::Wait(Pending::NeedsConsent).word(), "needs_consent");
}

/// `copy::route_blob`: a row presented as naming the blob asked for serves over a link that wants bytes, `custody:{kind}` excepted
/// (that is a row, offered as a row).
#[test]
fn a_row_naming_a_blob_serves_unless_it_is_a_custody_row() {
    use ciris_kernel::copy::{route_blob, Party, Route, Want};
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("route_blob").arr() {
        let row = frow(case.at("row"));
        let link = LinkFacts {
            attributed: Some("bob".to_string()),
            key_matches_row: true,
            announced: true,
            shaping: LinkShaping::Offering,
            wants: Want::Bytes,
            whole_size: 20000,
        };
        let got = with_readings(case.at("w"), |rd| {
            match route_blob(&row, &Party::Peer("bob".to_string()), &link, rd, true).0 {
                Route::Serve => "serve".to_string(),
                Route::Offer => "offer".to_string(),
                other => format!("{other:?}"),
            }
        });
        n += 1;
        if got != case.at("want").s() {
            bad += 1;
            eprintln!("  {}: crate {got}, model {}", case.at("name").s(), case.at("want").s());
        }
    }
    report("a row naming a blob serves, a custody row does not (check_blob.py route_blob)", n, bad);
    assert_eq!(bad, 0);
}

/// `copy::route_blob` on a shaped-only link for the bytes of a blob of more than 16 KiB: a size a row declares is refused at once, a
/// size no row declares is not (the fetch is attempted; its bound is met on arrival). The reference is `copy_row.route` with `declared`
/// (check_blob.py ROUTE_BOUND; the break `undeclared_bound_up_front`).
#[test]
fn a_blob_of_no_declared_size_meets_no_bound_up_front() {
    use ciris_kernel::copy::{route_blob, Party, Reason, Route, Want};
    use ciris_kernel::planes::Refusal;
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("route_bound").arr() {
        let row = frow(case.at("row"));
        let link = LinkFacts {
            attributed: Some("bob".to_string()),
            key_matches_row: true,
            announced: true,
            shaping: LinkShaping::ShapedOnly { frame_limit: 65_600 },
            wants: Want::Bytes,
            whole_size: 20000,
        };
        let declared = case.at("declared").b();
        let got = with_readings(case.at("w"), |rd| {
            match route_blob(&row, &Party::Peer("bob".to_string()), &link, rd, declared).0 {
                Route::Serve => "serve".to_string(),
                Route::Offer => "offer".to_string(),
                Route::Discard(Reason::Refused(Refusal::TooLarge)) => "refused_too_large".to_string(),
                other => format!("{other:?}"),
            }
        });
        n += 1;
        if got != case.at("want").s() {
            bad += 1;
            eprintln!("  {}: crate {got}, model {}", case.at("name").s(), case.at("want").s());
        }
    }
    report("a blob of no declared size meets no bound up front (check_blob.py route_bound)", n, bad);
    assert_eq!(bad, 0);
}

/// A registry PATTERN string and its concrete form are read alike by every reading of a family the blob gates and the route make.
#[test]
fn a_pattern_and_its_concrete_family_read_alike() {
    use ciris_kernel::audience::family_of;
    use ciris_kernel::planes::{approval_family, blob_family, custody_family, plane, sized_family};
    let reads = |f: &str| {
        (
            blob_family(f),
            sized_family(f),
            custody_family(f),
            approval_family(f),
            format!("{:?}", plane(f, 100, LinkShaping::Offering)),
            format!("{:?}", plane(f, 70000, LinkShaping::Offering)),
            format!("{:?}", plane(f, 100, LinkShaping::None)),
            family_of(f).map(|x| x.0),
        )
    };
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for c in fx.at("pairs").arr() {
        n += 1;
        let (p, k) = (c.at("pattern").s(), c.at("concrete").s());
        if (reads(p) == reads(k)) != c.at("same").b() {
            bad += 1;
            eprintln!("{p} and {k}: {:?} against {:?}", reads(p), reads(k));
        }
    }
    report("a pattern and its concrete family read alike (check_blob.py pairs)", n, bad);
    assert_eq!(bad, 0);
}

/// The kernel's receive answer asked again at arrival: where the row no longer admits the bytes they are not kept.
#[test]
fn arrival_is_asked_again() {
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("arrived_for").arr() {
        let rows: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
        let files: Vec<&FRow> = rows.iter().collect();
        let crows: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
        let custody: Vec<&CRow> = crows.iter().collect();
        let link = link_of(case.at("link"));
        let holding: BTreeSet<String> = ["alice".to_string()].into();
        let ceiling = if case.at("ceiling").is_null() { None } else { Some(case.at("ceiling").i() as u64) };
        let got = with_readings(case.at("w"), |rd| {
            arrived_for(
                files.as_slice(),
                custody.as_slice(),
                &holding,
                &"d1".to_string(),
                &link,
                rd,
                case.at("length").i() as u64,
                case.at("digest_ok").b(),
                ceiling,
            )
        });
        let got: Vec<String> = match got {
            Ok(()) => vec!["ok".into()],
            Err(f) => vec!["failed".into(), f.as_str().into()],
        };
        n += 1;
        if got != case.at("want").strs() {
            bad += 1;
            eprintln!("  {}: crate {got:?}, model {:?}", case.at("name").s(), case.at("want").strs());
        }
    }
    report("arrival is asked again: the row admits the bytes or they are not kept (check_blob.py arrived_for)", n, bad);
    assert_eq!(bad, 0);
}

/// The holders to ask (CC 3.1.3.3 freshness, CC 5.3.2.1): advice, read through `live_holders`; the gates never read it.
#[test]
fn the_holders_to_ask() {
    use ciris_kernel::blob::live_holders;
    let fx = fixture("blob.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("live").arr() {
        let rows: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
        let refs: Vec<&CRow> = rows.iter().collect();
        let party = match case.at("party").at("kind").s() {
            "me" => Party::Me,
            _ => Party::Peer(case.at("party").at("key").s().to_string()),
        };
        let attributed = match &party {
            Party::Peer(k) => Some(k.clone()),
            _ => None,
        };
        let link = LinkFacts {
            attributed,
            key_matches_row: true,
            announced: true,
            shaping: LinkShaping::Offering,
            wants: ciris_kernel::copy::Want::Row,
            whole_size: 0,
        };
        let members: BTreeSet<String> = ["me", "bob", "alice"].iter().map(|s| s.to_string()).collect();
        let room = case.at("room").opt_s();
        let got: Vec<String> = with_node_blob(&members, |rd| {
            live_holders(&refs, &"d1".to_string(), case.at("scope").s(), room.as_ref(), &party, &link, rd)
                .into_iter()
                .cloned()
                .collect()
        });
        n += 1;
        if got != case.at("want").strs() {
            bad += 1;
            eprintln!("  {}: crate {got:?}, model {:?}", case.at("name").s(), case.at("want").strs());
        }
    }
    report("the holders to ask are advice (check_blob.py live)", n, bad);
    assert_eq!(bad, 0);
}

// readings of node `me` over the roster of room r1 `members`, over custody rows as rows
fn with_node_blob<T>(members: &BTreeSet<String>, f: impl FnOnce(&Readings<'_, CRow>) -> T) -> T {
    let me = "me".to_string();
    let roster = |_: &String| members.clone();
    let voice = |_: &String| -> Option<String> { None };
    let keys_of = |_: &String| BTreeSet::new();
    let person = PersonsOf { voice: &voice, keys: &keys_of };
    let history = |_: &String| None;
    let head = |_: &String, _: &String| -> Result<BTreeSet<String>, Wait<String>> { Ok(BTreeSet::new()) };
    let joins = Joins { history: &history, at_head: &head };
    let owner_of = |_: &String| -> Option<String> { None };
    let wd = |_: &String| -> Result<Option<Gone<String>>, Wait<String>> { Ok(None) };
    let td = |_: &String| -> Vec<String> { Vec::new() };
    let ts = |_: &String| -> Result<bool, Wait<String>> { Ok(true) };
    let lp = |_: &String| false;
    let lk = |_: &CRow| None;
    let no = |_: &String| false;
    let no_row = |_: &CRow| false;
    let sd = |_: &String, _: &CRow| Sending::NotReplicated;
    let rd = Readings::<CRow> {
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
