//! File bytes (`ciris_kernel::blob`: `carries_bytes_rule`, `held_none`, `receipt_due`, `pull_owed`, `pulls_owed`), held to
//! `models/causal_kernel/check_file_bytes.py` (fixture `file_bytes.json`; rules page `models/causal_kernel/FILE_BYTES.md`): each case of the
//! model is replayed through the crate function that answers it, with the same facts, and the answers are compared. The lists a case reads (the
//! rows held, the custody reports) are replayed in six arrival orders.
#![allow(clippy::type_complexity)]

use crate::common::{fixture, orders, report, J};
use ciris_kernel::audience::{AudienceRow, Joins, PersonsOf};
use ciris_kernel::blob::{
    carries_bytes_rule, held_none, pull_owed, pulls_owed, receipt_due, BytesRule, CarriedBytes, CopyHeld, CustodyRow,
    DigestKind, FileRow, HeldUnder, Owed, PullFacts, PullWait, ReceiptDue, SignedUnder, SMALL_FILE_MAX_BYTES,
};
use ciris_kernel::copy::{self, Gone, LinkFacts, Party, Readings, Route, Sending, Want};
use ciris_kernel::planes::LinkShaping;
use ciris_kernel::public_rooms::Seating;
use ciris_kernel::Wait;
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

#[derive(Clone)]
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
    // `not_in_content`: the rows that are not in their room's content; `content_waits`: a row the past cannot tell for until the row it maps to is held
    let not_in: BTreeSet<String> = w.get("not_in_content").map(|v| v.str_set()).unwrap_or_default();
    let content_waits = strmap(w.get("content_waits"));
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
    let ic = |i: &String| -> Result<bool, Wait<String>> {
        match content_waits.get(i) {
            Some(x) => Err(Wait(x.clone())),
            None => Ok(!not_in.contains(i)),
        }
    };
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

// every answer as a flat list of words, the way the model's answer is flattened
fn flat(j: &J) -> Vec<String> {
    match j {
        J::Null => vec![],
        J::Str(s) => vec![s.clone()],
        J::Arr(v) => v.iter().flat_map(flat).collect(),
        other => panic!("not an answer: {other:?}"),
    }
}

fn rule_words(a: &BytesRule) -> Vec<String> {
    match a {
        BytesRule::Ok => vec!["ok".into()],
        BytesRule::Refused(r) => vec!["refused".into(), r.as_str().into()],
        _ => panic!("a new answer"),
    }
}

fn receipt_words(a: &ReceiptDue<String>) -> Vec<String> {
    match a {
        ReceiptDue::Sign(s, SignedUnder::NodeKey) => vec!["sign".into(), s.as_str().into(), "node_key".into()],
        ReceiptDue::Sign(s, SignedUnder::RoomKey(r)) => {
            vec!["sign".into(), s.as_str().into(), "room_key".into(), r.clone()]
        }
        ReceiptDue::Wait(ciris_kernel::blob::Pending::Row(x)) => vec!["wait".into(), "wait_row".into(), x.clone()],
        ReceiptDue::Wait(p) => vec!["wait".into(), p.as_str().into()],
        ReceiptDue::BytesUnverified => vec!["wait".into(), "bytes_unverified".into()],
        ReceiptDue::Nothing(w) => vec!["nothing".into(), (*w).into()],
        _ => panic!("a new answer"),
    }
}

fn owed_words(a: &Owed<String>) -> Vec<String> {
    match a {
        Owed::Owed => vec!["owed".into()],
        Owed::Wait(PullWait::Row(x)) => vec!["wait".into(), "wait_row".into(), x.clone()],
        Owed::Wait(PullWait::OverBudget) => vec!["wait".into(), "over_budget".into()],
        Owed::Not(n) => vec!["not_owed".into(), n.as_str().into()],
        _ => panic!("a new answer"),
    }
}

fn facts_of(j: &J) -> PullFacts {
    PullFacts {
        size: j.at("size").i() as u64,
        whole: j.at("whole").b(),
        allowed: j.at("allowed").b(),
        within_budget: j.at("budget").b(),
    }
}

fn copy_of(w: &str) -> CopyHeld {
    match w {
        "no_copy" => CopyHeld::NoCopy,
        "unverified" => CopyHeld::Unverified,
        "verified" => CopyHeld::Verified,
        "cut" => CopyHeld::Cut,
        other => panic!("copy {other}"),
    }
}

fn seating_of(j: &J) -> Option<Seating> {
    match j.opt_s().as_deref() {
        None => None,
        Some("private") => Some(Seating::Private),
        Some("public") => Some(Seating::Public),
        Some(other) => panic!("seating {other}"),
    }
}

#[test]
fn the_small_file_bound_is_the_texts_number() {
    assert_eq!(SMALL_FILE_MAX_BYTES, 16_384);
}

/// CC 3.1.3.3, CC 3.1.3.4, CC 6.1.5.3: what a file row carries, the receipt a node signs, the pulls it owes
#[test]
fn file_bytes() {
    let fx = fixture("file_bytes.json");
    let (mut n, mut bad) = (0usize, 0usize);
    let note = |name: &str, got: &dyn std::fmt::Debug, want: &dyn std::fmt::Debug, bad: &mut usize| {
        *bad += 1;
        eprintln!("  {name}: crate {got:?}, model {want:?}");
    };
    for case in fx.at("cases").arr() {
        let name = case.at("name").s().to_string();
        let want = flat(case.at("want"));
        match case.at("fn").s() {
            "rule" => {
                n += 1;
                let bytes = case.at("bytes").get("len").map(|_| CarriedBytes {
                    len: case.at("bytes").at("len").i() as u64,
                    matches_digest: case.at("bytes").at("matches").b(),
                });
                let got = rule_words(&carries_bytes_rule(case.at("size").i() as u64, bytes));
                if got != want {
                    note(&name, &got, &want, &mut bad);
                }
            }
            "none" => {
                let holders: BTreeSet<String> = case.at("holders").str_set();
                let room = case.at("room").opt_s();
                let scope = case.at("scope").s().to_string();
                let rows: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
                let digest = "d1".to_string();
                for o in orders(&rows) {
                    n += 1;
                    let refs: Vec<&CRow> = o.iter().collect();
                    let got: Vec<String> =
                        held_none(&refs, &digest, &holders, &scope, room.as_ref()).cloned().into_iter().collect();
                    if got != want {
                        note(&name, &got, &want, &mut bad);
                    }
                }
            }
            "receipt" => {
                let rows: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
                let digest = case.at("digest").s().to_string();
                let copy = copy_of(case.at("copy").s());
                let seating = seating_of(case.at("seating"));
                for o in orders(&rows) {
                    n += 1;
                    let files: Vec<&FRow> = o.iter().collect();
                    let b = files.iter().copied().find(|f| f.id == case.at("b").s()).unwrap();
                    let got = with_readings(case.at("w"), |rd| {
                        if case.at("entries").is_null() {
                            receipt_due(b, &files, HeldUnder::PreRecord, copy, seating, &digest, rd)
                        } else {
                            let entries = pick(&files, case.at("entries"));
                            receipt_due(b, &files, HeldUnder::Recorded(&entries), copy, seating, &digest, rd)
                        }
                    });
                    if receipt_words(&got) != want {
                        note(&name, &receipt_words(&got), &want, &mut bad);
                    }
                }
            }
            // the ROW's own route for a peer (`copy::route`, not the blob gates): a row not in its room's content still goes to whoever may receive it
            "route_row" => {
                n += 1;
                let rows: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
                let b = rows.iter().find(|f| f.id == case.at("b").s()).unwrap();
                let peer = case.at("peer").s().to_string();
                let link = LinkFacts {
                    attributed: Some(peer.clone()),
                    key_matches_row: true,
                    announced: true,
                    shaping: LinkShaping::Offering,
                    wants: Want::Row,
                    whole_size: 0,
                };
                let got = with_readings(case.at("w"), |rd| match copy::route(b, &Party::Peer(peer.clone()), &link, rd).0 {
                    Route::Offer => vec!["offer".to_string()],
                    Route::Serve => vec!["serve".to_string()],
                    other => vec![format!("{other:?}")],
                });
                if got != want {
                    note(&name, &got, &want, &mut bad);
                }
            }
            "pull" => {
                let b = frow(case.at("b"));
                let holders: BTreeSet<String> = case.at("holders").str_set();
                let facts = facts_of(case.at("facts"));
                let rows: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
                for o in orders(&rows) {
                    n += 1;
                    let refs: Vec<&CRow> = o.iter().collect();
                    let got = with_readings(case.at("w"), |rd| pull_owed(&b, &refs, &holders, &facts, rd));
                    if owed_words(&got) != want {
                        note(&name, &owed_words(&got), &want, &mut bad);
                    }
                }
            }
            "pulls" => {
                let holders: BTreeSet<String> = case.at("holders").str_set();
                let held: Vec<(FRow, PullFacts)> =
                    case.at("rows").arr().iter().map(|r| (frow(r.at("row")), facts_of(r.at("facts")))).collect();
                let rows: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
                for oh in orders(&held) {
                    for oc in orders(&rows) {
                        n += 1;
                        let refs: Vec<&CRow> = oc.iter().collect();
                        let pairs: Vec<(&FRow, PullFacts)> = oh.iter().map(|(r, f)| (r, *f)).collect();
                        let got: Vec<String> =
                            with_readings(case.at("w"), |rd| pulls_owed(&pairs, &refs, &holders, rd))
                                .into_iter()
                                .cloned()
                                .collect();
                        if got != want {
                            note(&name, &got, &want, &mut bad);
                        }
                    }
                }
            }
            other => panic!("fn {other}"),
        }
    }
    report("file bytes: what a row carries, the receipt a node signs, the pulls it owes (check_file_bytes.py)", n, bad);
    assert_eq!(bad, 0);
}

/// `content::in_content`: the one reading of "in its room's content" that the blob gates ask (CIRISConstitution#348, derived): a row that names a head at which
/// its signer does not sit ([`Rule::NoSeat`]) is not, one that is counted and not in force (retracted) is not, a row the past cannot tell for waits, and a row that
/// is no content row is not judged.
#[test]
fn in_content_reads_the_answers() {
    use ciris_kernel::content::{in_content, Answer, Answers, Judged, Rule};
    let j = |counted, in_force, rule| Answer::Judged(Judged { counted, in_force, rule, admitted: None });
    let mut a: Answers<String> = BTreeMap::new();
    a.insert("in".into(), j(true, true, Rule::NoEnd));
    a.insert("noseat".into(), j(false, false, Rule::NoSeat));
    a.insert("retracted".into(), j(true, false, Rule::Retracted));
    a.insert("late".into(), Answer::Undecided("zz".into()));
    assert_eq!(in_content(&a, &"in".to_string()), Ok(true));
    assert_eq!(in_content(&a, &"noseat".to_string()), Ok(false));
    assert_eq!(in_content(&a, &"retracted".to_string()), Ok(false));
    assert_eq!(in_content(&a, &"late".to_string()), Err(Wait("zz".to_string())));
    assert_eq!(in_content(&a, &"not a content row".to_string()), Ok(true));
}
