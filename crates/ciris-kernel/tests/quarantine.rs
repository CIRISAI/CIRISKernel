//! Differential (kernel 0.11.0): what a standing quarantine withholds (CC 3.1.9.2) against `models/causal_kernel/check_quarantine.py` (fixture
//! `quarantine.json`): a withhold by a slash holder that stands, its release, the marker's own end, two markers of one subject, one subject marked
//! in one of two rooms, the subject's record, roster rows and markers (always free), a person's devices (covered) and a node it owns (not), a blob
//! named by withheld and free rows, a placement that waits. Every case in the fixture's row orders. The prepared reader answers every row as a fresh
//! one does, and with no withhold marker held it asks for no placement at all. The blob cases run under both held-under forms (pre-record and
//! recorded): a withheld row is still read by custody and serves nothing, so a quarantine never makes a file travel wider.
#![allow(clippy::type_complexity)]

use crate::common;
use ciris_kernel::audience::{self, AudienceRow, Joins, PersonsOf};
use ciris_kernel::blob::{may_offer_unwithheld, CustodyRow, DigestKind, FileRow, HeldUnder, Offer, Pending, Verdict};
use ciris_kernel::copy::{Gone, LinkFacts, Readings, Sending};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::planes::LinkShaping;
use ciris_kernel::quarantine::{group_of_placed, Group, Reader, Withheld};
use ciris_kernel::seat::{live_roster, members_at_row, seat_rule, Obj};
use ciris_kernel::window;
use ciris_kernel::Wait;
use common::*;
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};

// a row as audience::place reads it: the row's own cohort scope (`cohort_scope`: a seat row's `scope` is its seat's), its family, room and names
struct Placing<'a>(&'a TRow);

impl AudienceRow for Placing<'_> {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.0.id
    }
    fn family(&self) -> &str {
        self.0.family.as_deref().unwrap_or("")
    }
    fn scope(&self) -> &str {
        self.0.m.get("cohort_scope").and_then(|j| if let J::Str(s) = j { Some(s.as_str()) } else { None }).unwrap_or("")
    }
    fn stated_scope(&self) -> Option<&str> {
        self.0.m.get("cohort_scope").and_then(|j| if let J::Str(s) = j { Some(s.as_str()) } else { None })
    }
    fn room(&self) -> Option<&String> {
        match &self.0.room {
            Some(Obj::Row(x)) => Some(x),
            _ => None,
        }
    }
    fn signer(&self) -> &String {
        &self.0.signer
    }
    fn named(&self) -> &[String] {
        &[]
    }
    fn names(&self) -> &[String] {
        &self.0.names
    }
    fn concluded(&self) -> bool {
        true
    }
}

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

fn in_order(rows: &[TRow], order: &[String]) -> Vec<TRow> {
    order.iter().map(|id| rows.iter().find(|r| &r.id == id).unwrap_or_else(|| panic!("row {id}")).clone()).collect()
}

struct Law {
    law: ciris_kernel::seat::SeatLaw,
    windows: BTreeMap<String, window::WindowSpec<i64>>,
}

fn law() -> Law {
    let fx = fixture("seat.json");
    Law { law: law_of(fx.at("law")), windows: windows_of(fx.at("windows")) }
}

fn concluded<'a>(rows: &'a [TRow], l: &Law) -> ciris_kernel::layers::Concluded<'a, TRow> {
    conclude(
        kept(rows, |_| true),
        |p| match window::rule(p, &|w| l.windows.get(w).cloned(), &l.law, &DictCut) {
            Some(v) => v,
            None => seat_rule(p, &l.law, &DictCut, &|_| true),
        },
        None,
    )
}

// the row's group as the host reads it: audience::place over its own placement (the roster as it stands, the members at the head the row names)
fn placed_in<'a>(
    c: &'a ciris_kernel::layers::Concluded<'a, TRow>,
    l: &'a Law,
) -> impl Fn(&String) -> Group<String> + 'a {
    move |id: &String| {
        let Some(i) = c.g.idx(id) else { return Group::Waits(id.clone()) };
        let p = Placing(c.g.row(i));
        let roster = |room: &String| live_roster(c, &l.law, &DictCut, &Obj::Row(room.clone()));
        let voice = |_: &String| -> Option<String> { None };
        let keys = |_: &String| BTreeSet::new();
        let person = PersonsOf { voice: &voice, keys: &keys };
        let history = |_: &String| None;
        let head = |room: &String, rid: &String| members_at_row(c, &l.law, &DictCut, rid, &Obj::Row(room.clone()));
        let joins = Joins { history: &history, at_head: &head };
        let placed = audience::place(&p, &roster, &person, &joins);
        group_of_placed(&placed, p.room(), id)
    }
}

fn word(w: &Withheld<String>) -> Vec<String> {
    match w {
        Withheld::Free => vec!["free".to_string()],
        Withheld::Withheld(m) => vec!["withheld".to_string(), m.clone()],
        Withheld::Waits(x) => vec!["waits".to_string(), x.clone()],
        _ => vec!["other".to_string()],
    }
}

#[test]
fn what_a_quarantine_withholds() {
    let fx = fixture("quarantine.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        for order in case.at("orders").arr() {
            let rs = in_order(&rows, &order.strs());
            let c = concluded(&rs, &l);
            let placed = placed_in(&c, &l);
            let rd = Reader::new(&c, &l.law, &DictCut, None);
            for (id, want) in case.at("asks").obj() {
                let got = word(&rd.withheld(id, &placed));
                n += 1;
                if got != want.strs() {
                    bad += 1;
                    eprintln!("  {}: row {id}: crate {got:?}, model {:?}", case.at("name").s(), want.strs());
                }
            }
        }
    }
    report("what a quarantine withholds (check_quarantine.py)", n, bad);
    assert_eq!(bad, 0);
}

// a reader built once answers every row as one built for that row alone does, whatever the order it is asked in
#[test]
fn a_prepared_reader_and_a_fresh_one_answer_alike() {
    let fx = fixture("quarantine.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let c = concluded(&rows, &l);
        let placed = placed_in(&c, &l);
        let prepared = Reader::new(&c, &l.law, &DictCut, None);
        let mut ids: Vec<String> = c.cs().iter().map(|&i| c.g.row(i).id.clone()).collect();
        ids.sort();
        ids.reverse();
        for id in ids {
            let fresh = Reader::new(&c, &l.law, &DictCut, None);
            n += 1;
            if prepared.withheld(&id, &placed) != fresh.withheld(&id, &placed) {
                bad += 1;
                eprintln!(
                    "  {}: row {id}: prepared {:?}, fresh {:?}",
                    case.at("name").s(),
                    prepared.withheld(&id, &placed),
                    fresh.withheld(&id, &placed)
                );
            }
        }
    }
    report("a prepared quarantine reader and a fresh one answer alike", n, bad);
    assert_eq!(bad, 0);
}

// a group with no withhold marker answers by one lookup: no placement is asked, and every held row is free
#[test]
fn with_no_marker_no_placement_is_asked() {
    let fx = fixture("quarantine.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let rows: Vec<TRow> = rows_with_refs(case.at("rows").arr(), &refs_of(case))
            .into_iter()
            .filter(|r| !r.kind.starts_with("quarantine:"))
            .collect();
        let c = concluded(&rows, &l);
        let asked = Cell::new(0usize);
        let placed = |_: &String| -> Group<String> {
            asked.set(asked.get() + 1);
            Group::Nowhere
        };
        let rd = Reader::new(&c, &l.law, &DictCut, None);
        assert!(!rd.any());
        for &i in c.cs() {
            n += 1;
            if rd.withheld(&c.g.row(i).id, &placed) != Withheld::Free {
                bad += 1;
            }
        }
        if asked.get() != 0 {
            bad += 1;
            eprintln!("  {}: a placement was asked with no marker held", case.at("name").s());
        }
    }
    report("with no withhold marker held every row is free and none is placed", n, bad);
    assert_eq!(bad, 0);
}

// ---- the blob half -------------------------------------------------------------------------------------------------------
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
    here: bool,
    holder: String,
    scope: String,
    room: Option<String>,
    instant: i64,
    withdrawn: bool,
    lapsed: bool,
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
    }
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

fn offer_word(o: &Offer<String>) -> Vec<Option<String>> {
    let s = |x: &str| Some(x.to_string());
    match o {
        Offer::Withheld(m) => vec![s("withheld"), Some(m.clone())],
        Offer::Gates(Verdict::Wait(Pending::Row(x))) => vec![s("wait_row"), Some(x.clone())],
        Offer::Gates(v) => vec![s(v.word()), None],
        _ => vec![s("other"), None],
    }
}

#[test]
fn a_blob_only_withheld_rows_name_is_not_offered() {
    let fx = fixture("quarantine.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("blobs").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let files: Vec<FRow> = case.at("files").arr().iter().map(frow).collect();
        let custody: Vec<CRow> = case.at("custody").arr().iter().map(crow).collect();
        let (files, custody): (Vec<&FRow>, Vec<&CRow>) = (files.iter().collect(), custody.iter().collect());
        let w = case.at("w");
        let me = w.at("me").s().to_string();
        let roster: BTreeMap<String, BTreeSet<String>> =
            w.at("roster").obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect();
        let roster_of = |r: &String| roster.get(r).cloned().unwrap_or_default();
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
        let lk = |_: &FRow| None;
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
            in_content: &|_| Ok(true),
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
        let peer = case.at("peer").s().to_string();
        let want: Vec<Option<String>> = case.at("want").arr().iter().map(|x| x.opt_s()).collect();
        // the two held-under forms: null is the pre-record form (custody reads every held row that names the digest); a list is the rows the bytes
        // were received under (the recorded form)
        let entries: Vec<&FRow> = if matches!(case.at("entries"), J::Null) {
            Vec::new()
        } else {
            case.at("entries")
                .strs()
                .iter()
                .map(|i| *files.iter().find(|f| &f.id == i).expect("an entry that is a file row"))
                .collect()
        };
        let held_under =
            if matches!(case.at("entries"), J::Null) { HeldUnder::PreRecord } else { HeldUnder::Recorded(&entries) };
        for order in case.at("orders").arr() {
            let rs = in_order(&rows, &order.strs());
            let c = concluded(&rs, &l);
            let placed = placed_in(&c, &l);
            let q = Reader::new(&c, &l.law, &DictCut, None);
            let withheld = |id: &String| q.withheld(id, &placed);
            let got = offer_word(&may_offer_unwithheld(
                files.as_slice(),
                custody.as_slice(),
                &peer,
                &holding,
                &digest,
                &link,
                case.at("bytes_held").b(),
                &rd,
                held_under,
                &withheld,
            ));
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report("a blob only withheld rows name is not offered (check_quarantine.py blob half)", n, bad);
    assert_eq!(bad, 0);
}
