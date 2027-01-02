//! Shared by the differential tests: a JSON reader (the crate has no dependencies, and neither do its tests),
//! and a row that reads its fields the way the Python models read their dicts.
#![allow(dead_code)]

pub mod eager;

use ciris_kernel::cut::CutSpec;
use ciris_kernel::head::{Duty, Entry, Kind};
use ciris_kernel::key_end::{EndRule, KeyEndRow, Record};
use ciris_kernel::mls::LeafVouchRow;
use ciris_kernel::seat::{is_identity_reference, Conf, Fact, Obj, Reference, SeatKind, SeatRow};
use ciris_kernel::window::{WinKind, WindowRow};
use ciris_kernel::Row;
use std::collections::{BTreeMap, BTreeSet};

// ---- JSON --------------------------------------------------------------------------------------------------
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum J {
    Null,
    Bool(bool),
    Int(i64),
    Str(String),
    Arr(Vec<J>),
    Obj(BTreeMap<String, J>),
}

impl J {
    pub fn get(&self, k: &str) -> Option<&J> {
        match self {
            J::Obj(m) => m.get(k),
            _ => None,
        }
    }
    pub fn at(&self, k: &str) -> &J {
        self.get(k).unwrap_or_else(|| panic!("no field {k}"))
    }
    pub fn arr(&self) -> &[J] {
        match self {
            J::Arr(v) => v,
            J::Null => &[],
            _ => panic!("not an array: {self:?}"),
        }
    }
    pub fn obj(&self) -> &BTreeMap<String, J> {
        match self {
            J::Obj(m) => m,
            _ => panic!("not an object"),
        }
    }
    pub fn s(&self) -> &str {
        match self {
            J::Str(s) => s,
            _ => panic!("not a string: {self:?}"),
        }
    }
    pub fn i(&self) -> i64 {
        match self {
            J::Int(i) => *i,
            _ => panic!("not an int: {self:?}"),
        }
    }
    pub fn b(&self) -> bool {
        match self {
            J::Bool(b) => *b,
            _ => panic!("not a bool: {self:?}"),
        }
    }
    pub fn is_null(&self) -> bool {
        matches!(self, J::Null)
    }
    pub fn opt_s(&self) -> Option<String> {
        match self {
            J::Null => None,
            J::Str(s) => Some(s.clone()),
            _ => panic!("not a string: {self:?}"),
        }
    }
    /// A string or a list of strings, as a list.
    pub fn strs(&self) -> Vec<String> {
        match self {
            J::Null => vec![],
            J::Str(s) => vec![s.clone()],
            J::Arr(v) => v.iter().map(|x| x.s().to_string()).collect(),
            _ => panic!("not strings: {self:?}"),
        }
    }
    pub fn str_set(&self) -> BTreeSet<String> {
        self.strs().into_iter().collect()
    }
}

pub fn parse(text: &str) -> J {
    let b = text.as_bytes();
    let mut i = 0;
    let v = value(b, &mut i);
    ws(b, &mut i);
    assert_eq!(i, b.len(), "trailing data");
    v
}

fn ws(b: &[u8], i: &mut usize) {
    while *i < b.len() && (b[*i] as char).is_ascii_whitespace() {
        *i += 1;
    }
}

fn value(b: &[u8], i: &mut usize) -> J {
    ws(b, i);
    match b[*i] {
        b'{' => {
            *i += 1;
            let mut m = BTreeMap::new();
            ws(b, i);
            if b[*i] == b'}' {
                *i += 1;
                return J::Obj(m);
            }
            loop {
                ws(b, i);
                let k = match value(b, i) {
                    J::Str(s) => s,
                    _ => panic!("key"),
                };
                ws(b, i);
                assert_eq!(b[*i], b':');
                *i += 1;
                let v = value(b, i);
                m.insert(k, v);
                ws(b, i);
                match b[*i] {
                    b',' => *i += 1,
                    b'}' => {
                        *i += 1;
                        return J::Obj(m);
                    }
                    c => panic!("object: {}", c as char),
                }
            }
        }
        b'[' => {
            *i += 1;
            let mut v = Vec::new();
            ws(b, i);
            if b[*i] == b']' {
                *i += 1;
                return J::Arr(v);
            }
            loop {
                v.push(value(b, i));
                ws(b, i);
                match b[*i] {
                    b',' => *i += 1,
                    b']' => {
                        *i += 1;
                        return J::Arr(v);
                    }
                    c => panic!("array: {}", c as char),
                }
            }
        }
        b'"' => {
            *i += 1;
            let mut s = String::new();
            loop {
                let c = b[*i];
                *i += 1;
                match c {
                    b'"' => return J::Str(s),
                    b'\\' => {
                        let e = b[*i];
                        *i += 1;
                        match e {
                            b'n' => s.push('\n'),
                            b't' => s.push('\t'),
                            b'"' => s.push('"'),
                            b'\\' => s.push('\\'),
                            b'/' => s.push('/'),
                            b'u' => {
                                let h = std::str::from_utf8(&b[*i..*i + 4]).unwrap();
                                *i += 4;
                                s.push(char::from_u32(u32::from_str_radix(h, 16).unwrap()).unwrap_or('?'));
                            }
                            _ => panic!("escape"),
                        }
                    }
                    _ => {
                        // copy one UTF-8 scalar
                        let start = *i - 1;
                        let mut end = *i;
                        while end < b.len() && (b[end] & 0xC0) == 0x80 {
                            end += 1;
                        }
                        s.push_str(std::str::from_utf8(&b[start..end]).unwrap());
                        *i = end;
                    }
                }
            }
        }
        b't' => {
            *i += 4;
            J::Bool(true)
        }
        b'f' => {
            *i += 5;
            J::Bool(false)
        }
        b'n' => {
            *i += 4;
            J::Null
        }
        _ => {
            let start = *i;
            while *i < b.len() && (b[*i] == b'-' || b[*i].is_ascii_digit()) {
                *i += 1;
            }
            let t = std::str::from_utf8(&b[start..*i]).unwrap();
            // a number over i64 (a rank made by a hash) is read as u64 and carried in the same bits; `.i() as u64` gives it back
            J::Int(t.parse::<i64>().unwrap_or_else(|_| t.parse::<u64>().unwrap() as i64))
        }
    }
}

/// An entry of `purge.json` (`purge.py`'s row dicts) as a `head::Entry`.
pub fn head_entry(j: &J) -> Entry<String, String, i64> {
    let kind = match j.at("kind").s() {
        "seat" => Kind::Seat,
        "act" => Kind::Act,
        "ack" => Kind::Ack,
        "rack" => Kind::ReaderAck,
        "cut" => Kind::Cut,
        "open" => Kind::Open,
        "answer" => Kind::Answer,
        _ => Kind::Other,
    };
    let mut e = Entry::new(j.at("id").s().to_string(), kind, j.at("signer").s().to_string(), j.at("names").strs());
    e.head = j.get("head").and_then(|h| h.opt_s());
    e.of = j.get("of").and_then(|h| h.opt_s());
    e.members = j.get("members").map(|m| m.strs()).unwrap_or_default();
    e.q = j.get("q").map_or(0, |q| q.i() as usize);
    e.sigs = j.get("sigs").map(|m| m.strs()).unwrap_or_default();
    e.length = j.get("length").map(|x| x.i());
    e.receipt = j.get("receipt").map(|x| x.i());
    e.delete = j.get("delete").is_some_and(|x| x.b());
    e.duty = j
        .get("duty")
        .map(|d| d.strs())
        .unwrap_or_default()
        .iter()
        .map(|d| match d.as_str() {
            "accountability" => Duty::Accountability,
            "pinned" => Duty::Pinned,
            "hold" => Duty::Hold,
            "floor" => Duty::Floor,
            "owed" => Duty::Owed,
            "preserve" => Duty::Preserve,
            x => panic!("duty {x}"),
        })
        .collect();
    e
}

pub fn fixture(name: &str) -> J {
    let path = format!("{}/tests/fixtures/{}", env!("CARGO_MANIFEST_DIR"), name);
    parse(&std::fs::read_to_string(&path).unwrap_or_else(|e| panic!("{path}: {e}")))
}

/// One line per conformance run, read by check.sh (`tools/kernel_conformance.sh`). The line is one write under
/// the stderr lock, and starts on a line of its own: libtest's "test ... " prefix, written to stdout without a
/// newline, can then neither split it nor stand in front of it.
/// The rows in six arrival orders: as written, reversed, and four fixed shuffles (the same on every run).
pub fn orders<T: Clone>(rows: &[T]) -> Vec<Vec<T>> {
    let mut out = vec![rows.to_vec(), rows.iter().rev().cloned().collect()];
    let mut x: u64 = 0x9E37_79B9_7F4A_7C15 ^ (rows.len() as u64).wrapping_mul(7919);
    for _ in 0..4 {
        let mut v = rows.to_vec();
        for i in (1..v.len()).rev() {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            v.swap(i, (x % (i as u64 + 1)) as usize);
        }
        out.push(v);
    }
    out
}

pub fn report(name: &str, cases: usize, bad: usize) {
    use std::io::Write;
    let line = format!("\nconformance {name}: {cases} cases, {bad} disagreements\n");
    let _ = std::io::stderr().lock().write_all(line.as_bytes());
}

// ---- a row read as the Python models read their dicts -----------------------------------------------------
#[derive(Clone, Debug)]
pub struct TRow {
    pub m: BTreeMap<String, J>,
    pub id: String,
    pub names: Vec<String>,
    pub signer: String,
    pub kind: String,
    pub to: Vec<String>,
    pub author: Option<String>,
    /// Whom each cosigner signs as, by key (`SeatRow::cosigner_author`).
    pub authors: std::collections::BTreeMap<String, String>,
    pub cosigners: Vec<String>,
    pub identity: Vec<String>,
    pub subjects: Vec<String>,
    pub head: Vec<String>,
    pub options: Vec<String>,
    pub ranking: Vec<String>,
    pub duties: Vec<String>,
    /// A founding record's `duty_holders`: (duty, keys) pairs.
    pub duty_holders: Vec<(String, Vec<String>)>,
    /// A roster merge's `duty_seats`: (duty, keys) pairs.
    /// A roster merge's `members`.
    pub merge_members: Vec<String>,
    /// A record's `weights` (a weighted protocol's): (key, whole-number weight) pairs.
    pub weights: Vec<(String, u64)>,
    /// A community's record: its `licence_classes`, (class, legal_weight) pairs, where the row states them.
    pub licence_classes: Option<Vec<(String, bool)>>,
    pub sigs: Vec<String>,
    pub obj: Option<Obj<String, String>>,
    pub over: Option<Obj<String, String>>,
    pub room: Option<Obj<String, String>>,
    pub scope: Option<String>,
    pub policy: Option<String>,
    pub consensus_protocol: Option<String>,
    pub regime: Option<String>,
    pub cohort_subkind: Option<String>,
    pub group_kind: Option<String>,
    pub official: Option<String>,
    pub family_param: Option<String>,
    pub outcome: Option<String>,
    pub overseen_by: Option<String>,
    pub declared_cohort: Option<String>,
    /// An acceptance edge row's `bears`, `dst`, `on_behalf` and `trust_classes`; a licence's `authority` and
    /// `licence_class`. An object field written as a plain name (not a reference) is read as absent.
    pub bears: Option<String>,
    pub dst: Option<Obj<String, String>>,
    pub on_behalf: Option<Obj<String, String>>,
    pub on_behalf_of: Option<Obj<String, String>>,
    pub trust_classes: Option<Vec<String>>,
    pub authority: Option<Obj<String, String>>,
    pub licence_class: Option<String>,
    pub bundle: Option<String>,
    pub group_id: Option<String>,
    pub role: Option<String>,
    pub admission_quorum_basis: Option<String>,
    pub counted: Option<String>,
    pub of: Option<String>,
    /// The election a ballot, a decline, an acceptance or a window row names (`of` or `eid` as the model's
    /// ("election", room, tips)), an acceptance's `set`, a grace's `cand` and a landing's `held`.
    pub election: Option<ciris_kernel::seat::ElectionId<String, String>>,
    pub set: Vec<String>,
    pub win_cand: Option<String>,
    pub win_held: Option<String>,
    /// A held row of a seat's end: the seating row it names (the model's `seat`).
    pub win_seat: Option<String>,
    /// A deputy's act: the edge it acts under (the model's `under_edge`).
    pub under_edge: Option<String>,
    /// A membership acceptance's or decline's proposal (`refs.answers`).
    pub answers: Option<String>,
    pub target: Option<String>,
    pub content: Option<String>,
    pub cites: Vec<String>,
    /// The digests of the bytes the row commits to (`SeatRow::commits_to`), where the scene states them.
    pub digests: Vec<String>,
    /// A Commit's `prev`, `further` (`refs.further_prev`) and the `leaves` of its tree (mls).
    pub prev: Option<String>,
    pub further: Vec<String>,
    /// An end's `trusted_through` (`tt`): the rows it holds good (M10.5).
    pub trusted: Vec<String>,
    /// The key revocations the reader held this row before (`held_first`).
    pub first: Vec<String>,
    /// The ids the row names as an ordinary parent beside citing or trusting them (`parents`).
    pub parents: Vec<String>,
    pub leaves: Option<Vec<String>>,
    pub under: Option<String>,
    pub window: Option<String>,
    pub says: Option<String>,
    pub receipt: Option<String>,
    pub end: EndRule,
    /// A key grant's facts (`kg`), and the digest a row sealed (`seals`).
    pub kg: Option<Kg>,
    pub seals: Option<String>,
    /// The refused-peer and contact reads' fields: the row's `family`, the peers it names (`refused_peer`, one, or `refused_peers`), the
    /// digests it commits to (`commits`) and the contact an owner-binding is addressed to (`for_key`).
    pub family: Option<String>,
    pub peers: Vec<String>,
    /// The ids the row names as `refs.prev` and `refs.further_prev` and in no other role (the model's `series_prev`; the gather's `prev_names`); empty where it states none.
    pub series_prev: Vec<String>,
    /// What the first records held of a key the row seats say (`held_kinds`: key, kinds).
    pub held_kinds: BTreeMap<String, (bool, bool)>,
    /// An owner-binding's `target_kind` (`node`, `agent`; anything else types nobody).
    pub target_kind: Option<String>,
    pub commits: Vec<String>,
    pub for_key: Option<String>,
    /// The record's `policy` member as one comparable word (the Debug of its sorted map): the model's `record_policy`.
    pub record_policy: Option<String>,
    /// What a withdrawal, a recant or an acceptance is of (the agent-consent read): the model's `targets`, else its `target`, else its `of`,
    /// else the first id the row names.
    pub targets: Vec<String>,
}

/// A key grant's fields, as `key_grant.py` writes them.
#[derive(Clone, Debug)]
pub struct Kg {
    pub axis: ciris_kernel::key_grant::Axis,
    pub sub: Option<String>,
    pub recipient_key: Option<String>,
    pub owner: Option<Obj<String, String>>,
    pub room: Option<Obj<String, String>>,
    pub minter: Option<String>,
    pub epoch: u64,
    pub at_rest: Option<String>,
    pub cites: Vec<String>,
}

impl PartialEq for TRow {
    fn eq(&self, o: &Self) -> bool {
        self.m == o.m
    }
}

fn opt(m: &BTreeMap<String, J>, k: &str) -> Option<String> {
    match m.get(k) {
        None | Some(J::Null) => None,
        Some(J::Str(s)) => Some(s.clone()),
        Some(J::Int(i)) => Some(i.to_string()),
        Some(x) => panic!("field {k}: {x:?}"),
    }
}

fn strs(m: &BTreeMap<String, J>, k: &str) -> Vec<String> {
    m.get(k).map(|x| x.strs()).unwrap_or_default()
}

impl TRow {
    /// `refs`: what each reference of the fixture stands for in the model's own names. Whether an object is a
    /// row or a key is read from the form of its reference alone (`Obj::from_reference`).
    pub fn new(j: &J, refs: &BTreeMap<String, String>) -> TRow {
        let m = j.obj().clone();
        let o = |k: &str| -> Option<Obj<String, String>> {
            let v = m.get(k)?;
            match v {
                J::Null => None,
                J::Arr(a) => {
                    let hex = a[1].s();
                    let bytes: Vec<u8> =
                        (0..hex.len() / 2).map(|i| u8::from_str_radix(&hex[2 * i..2 * i + 2], 16).unwrap()).collect();
                    let r = Reference::Digest { alg: a[0].i(), digest: &bytes };
                    let name = refs[&format!("{}|{}", a[0].i(), hex)].clone();
                    Some(
                        Obj::from_reference(r, |_| name.clone(), |t| t.to_string())
                            .expect("a reference of a known form"),
                    )
                }
                J::Str(t) => Some(
                    Obj::from_reference(Reference::Text(t), |_| String::new(), |t| refs[t].clone())
                        .unwrap_or_else(|| panic!("{k}: {t:?} is not a reference")),
                ),
                J::Bool(_) => None,
                x => panic!("{k}: {x:?}"),
            }
        };
        // an object field a fixture may write as a plain name: read only where it is a reference
        let ol = |k: &str| -> Option<Obj<String, String>> {
            match m.get(k) {
                Some(J::Arr(_)) => o(k),
                Some(J::Str(t)) if is_identity_reference(t) => o(k),
                _ => None,
            }
        };
        let election = [m.get("of"), m.get("eid")].into_iter().flatten().find_map(|j| match j {
            J::Arr(a) if a.len() == 3 && matches!(&a[0], J::Str(w) if w == "election") => {
                Some(ciris_kernel::seat::ElectionId { room: Obj::Row(a[1].s().to_string()), tips: a[2].strs() })
            }
            _ => None,
        });
        TRow {
            id: m["id"].s().to_string(),
            names: strs(&m, "names"),
            signer: opt(&m, "signer").unwrap_or_default(),
            kind: opt(&m, "kind").unwrap_or_default(),
            to: strs(&m, "to"),
            // an owner-binding's payload `author` (the model's `author`; null or absent states none)
            author: opt(&m, "author"),
            authors: m.get("authors").map(|v| v.obj().iter().map(|(k, a)| (k.clone(), a.s().to_string())).collect()).unwrap_or_default(),
            cosigners: strs(&m, "cosigners"),
            identity: strs(&m, "identity"),
            subjects: strs(&m, "subjects"),
            head: strs(&m, "head"),
            options: strs(&m, "options"),
            ranking: strs(&m, "ranking"),
            duties: strs(&m, "duties"),
            duty_holders: m
                .get("duty_holders")
                .map(|x| x.arr().iter().map(|e| (e.arr()[0].s().to_string(), e.arr()[1].strs())).collect())
                .unwrap_or_default(),
            merge_members: strs(&m, "members"),
            weights: m
                .get("weights")
                .filter(|x| matches!(x, J::Arr(_)))
                .map(|x| x.arr().iter().map(|e| (e.arr()[0].s().to_string(), e.arr()[1].i() as u64)).collect())
                .unwrap_or_default(),
            licence_classes: m
                .get("licence_classes")
                .filter(|x| matches!(x, J::Arr(_)))
                .map(|x| x.arr().iter().map(|e| (e.arr()[0].s().to_string(), e.arr()[1].b())).collect()),
            sigs: strs(&m, "sigs"),
            obj: o("obj"),
            over: o("over"),
            room: o("room"),
            scope: opt(&m, "scope"),
            policy: opt(&m, "policy"),
            consensus_protocol: opt(&m, "consensus_protocol"),
            regime: opt(&m, "regime"),
            cohort_subkind: opt(&m, "cohort_subkind"),
            group_kind: opt(&m, "group_kind"),
            official: opt(&m, "official"),
            family_param: m
                .get("kind")
                .and_then(|k| k.opt_s())
                .and_then(|k| k.split_once(':').map(|(_, p)| p.to_string()))
                .filter(|p| !p.is_empty()),
            outcome: opt(&m, "outcome"),
            overseen_by: opt(&m, "overseen_by"),
            declared_cohort: opt(&m, "declared_cohort"),
            bears: opt(&m, "bears"),
            dst: ol("dst"),
            on_behalf: ol("on_behalf"),
            on_behalf_of: ol("on_behalf_of"),
            trust_classes: m.get("trust_classes").filter(|x| matches!(x, J::Arr(_))).map(|x| x.strs()),
            authority: ol("authority"),
            licence_class: opt(&m, "licence_class"),
            bundle: opt(&m, "bundle"),
            group_id: opt(&m, "group_id"),
            role: opt(&m, "role"),
            admission_quorum_basis: opt(&m, "admission_quorum_basis"),
            counted: opt(&m, "counted"),
            of: if matches!(m.get("of"), Some(J::Arr(_))) { None } else { opt(&m, "of") },
            election,
            set: strs(&m, "set"),
            win_cand: if matches!(m.get("cand"), Some(J::Str(_))) { opt(&m, "cand") } else { None },
            win_held: if matches!(m.get("held"), Some(J::Str(_))) { opt(&m, "held") } else { None },
            win_seat: if matches!(m.get("seat"), Some(J::Str(_))) { opt(&m, "seat") } else { None },
            under_edge: if matches!(m.get("under_edge"), Some(J::Str(_))) { opt(&m, "under_edge") } else { None },
            // a self roster's vote (the model's `answer` row over a roster) answers the proposal its `of` names
            answers: opt(&m, "answers").or_else(|| {
                let vote = matches!(m.get("kind"), Some(J::Str(k)) if k == "answer")
                    && m.contains_key("obj")
                    && matches!(m.get("says"), Some(J::Str(w)) if matches!(w.as_str(), "assent" | "raised" | "withdraw"));
                if vote {
                    opt(&m, "of")
                } else {
                    None
                }
            }),
            target: if m.get("target").is_some_and(|t| matches!(t, J::Str(_))) { opt(&m, "target") } else { None },
            content: opt(&m, "content"),
            cites: strs(&m, "cites"),
            digests: strs(&m, "digests"),
            prev: opt(&m, "prev"),
            further: strs(&m, "further"),
            trusted: strs(&m, "tt"),
            first: strs(&m, "held_first"),
            parents: strs(&m, "parents"),
            leaves: m.get("leaves").filter(|x| matches!(x, J::Arr(_))).map(|x| x.strs()),
            under: opt(&m, "under"),
            window: opt(&m, "window"),
            says: if m.get("says").is_some_and(|t| matches!(t, J::Str(_))) { opt(&m, "says") } else { None },
            receipt: opt(&m, "receipt"),
            end: EndRule::Optional,
            kg: m.get("kg").filter(|x| matches!(x, J::Obj(_))).map(|k| {
                let obj = |name: &str, row: bool| {
                    k.get(name).and_then(|v| v.opt_s()).map(|v| if row { Obj::Row(v) } else { Obj::Key(v) })
                };
                let dim = k.at("dimension").s().to_string();
                Kg {
                    axis: match dim.split(':').nth(1) {
                        Some("epoch") => ciris_kernel::key_grant::Axis::Epoch,
                        Some("content") => ciris_kernel::key_grant::Axis::Content,
                        _ => ciris_kernel::key_grant::Axis::Stream,
                    },
                    sub: k.get("sub").and_then(|v| v.opt_s()),
                    recipient_key: k.get("recipient_key").and_then(|v| v.opt_s()),
                    owner: obj("owner", k.at("owner_row").b()),
                    room: obj("room", true),
                    minter: k.get("minter").and_then(|v| v.opt_s()),
                    epoch: k.at("epoch").i() as u64,
                    at_rest: k.get("at_rest").and_then(|v| v.opt_s()),
                    cites: k.at("cites").strs(),
                }
            }),
            seals: opt(&m, "seals"),
            family: opt(&m, "family"),
            peers: match m.get("refused_peer") {
                Some(J::Str(p)) => vec![p.clone()],
                Some(J::Arr(a)) => a.iter().map(|x| x.s().to_string()).collect(),
                _ => strs(&m, "refused_peers"),
            },
            series_prev: strs(&m, "series_prev"),
            held_kinds: m.get("held_kinds").filter(|x| matches!(x, J::Arr(_))).map_or_else(BTreeMap::new, |x| {
                x.arr()
                    .iter()
                    .map(|e| {
                        let ks = e.arr()[1].strs();
                        (e.arr()[0].s().to_string(), (ks.iter().any(|k| k == "node"), ks.iter().any(|k| k == "agent")))
                    })
                    .collect()
            }),
            target_kind: opt(&m, "target_kind"),
            commits: strs(&m, "commits"),
            for_key: opt(&m, "for_key"),
            record_policy: match m.get("record_policy") {
                None | Some(J::Null) => None,
                Some(j) => Some(format!("{j:?}")),
            },
            targets: match m.get("targets") {
                Some(J::Arr(a)) if !a.is_empty() => a.iter().map(|x| x.s().to_string()).collect(),
                _ => match (m.get("target"), m.get("of")) {
                    (Some(J::Str(t)), _) | (_, Some(J::Str(t))) => vec![t.clone()],
                    _ => strs(&m, "names").into_iter().take(1).collect(),
                },
            },
            m,
        }
    }
    pub fn f(&self, k: &str) -> Option<&J> {
        match self.m.get(k) {
            None | Some(J::Null) => None,
            x => x,
        }
    }
    pub fn fs(&self, k: &str) -> Option<&str> {
        self.f(k).map(|x| x.s())
    }
    pub fn fi(&self, k: &str) -> Option<i64> {
        self.f(k).map(|x| x.i())
    }
    /// The row lists member `name` under `unread`: the adapter does not read it (a regime member, CC 2.7.8).
    pub fn unread(&self, name: &str) -> bool {
        self.m.get("unread").is_some_and(|u| u.arr().iter().any(|x| matches!(x, J::Str(s) if s == name)))
    }
}

pub fn rows_of(js: &[J]) -> Vec<TRow> {
    rows_with_refs(js, &BTreeMap::new())
}

pub fn rows_with_refs(js: &[J], refs: &BTreeMap<String, String>) -> Vec<TRow> {
    js.iter().map(|j| TRow::new(j, refs)).collect()
}

impl Row for TRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn is_parent(&self, id: &String) -> bool {
        ciris_kernel::window::is_parent_of(self, id)
    }
}

thread_local! {
    /// How many times a row's kind was read through the row (the work done, the same on every machine): `reset_row_reads`, `row_reads`.
    static ROW_READS: std::cell::Cell<u64> = const { std::cell::Cell::new(0) };
}

pub fn reset_row_reads() {
    ROW_READS.with(|c| c.set(0));
}

pub fn row_reads() -> u64 {
    ROW_READS.with(|c| c.get())
}

impl SeatRow for TRow {
    type Word = String;
    fn word(s: &'static str) -> String {
        s.into()
    }
    // an agent's added keys (`AGENT_KEYS.md`): the model's `add`, `evict` and `revoke` rows
    fn agent_add(&self) -> Option<ciris_kernel::seat::AgentAdd<'_, String, String>> {
        if self.kind != "add" {
            return None;
        }
        let s = |k: &str| match self.m.get(k) {
            Some(J::Str(x)) => Some(x),
            _ => None,
        };
        Some(ciris_kernel::seat::AgentAdd {
            agent: s("agent")?,
            key: s("key")?,
            class_agent: self.fs("cls") == Some("agent"),
            own: self.f("own").is_some_and(|x| x.b()),
            binding: s("binding")?,
            head: s("head"),
            until: self.fi("until"),
        })
    }
    fn agent_evict(&self) -> Option<ciris_kernel::seat::AgentEvict<'_, String, String>> {
        if self.kind != "evict" {
            return None;
        }
        let s = |k: &str| match self.m.get(k) {
            Some(J::Str(x)) => Some(x),
            _ => None,
        };
        Some(ciris_kernel::seat::AgentEvict { agent: s("agent")?, key: s("key")?, trusted_through: &self.trusted })
    }
    fn key_end_through(&self) -> Option<(&String, &[String])> {
        match (self.kind.as_str(), self.m.get("key")) {
            ("key_end", Some(J::Str(k))) => Some((k, &self.trusted)),
            _ => None,
        }
    }
    fn agent_cosigned(&self) -> bool {
        self.f("cosigned").is_some_and(|x| x.b())
    }
    fn stated_until(&self) -> Option<i64> {
        self.fi("until")
    }
    fn seat_kind(&self) -> SeatKind {
        ROW_READS.with(|c| c.set(c.get() + 1));
        match self.kind.as_str() {
            "offer" => SeatKind::Offer,
            "accept" => SeatKind::Accept,
            "withdraw" => SeatKind::Withdraw,
            "unseat" => SeatKind::Unseat,
            "cosign" => SeatKind::Cosign,
            "ballot" => SeatKind::Ballot,
            "decline" => SeatKind::Decline,
            // the registered families: the kind before its parameter
            k if k.split(':').next() == Some("quarantine") => SeatKind::Quarantine,
            k if k.split(':').next() == Some("slashing") => SeatKind::Slashing,
            k if k.split(':').next() == Some("takedown_notice") => SeatKind::TakedownNotice,
            k if k.split(':').next() == Some("reconsideration") => SeatKind::Reconsideration,
            k if k.starts_with("accord:invoke:constitutional:") => SeatKind::Halt,
            "accord:lifecycle:confirmed" => SeatKind::HaltConfirmed,
            "ack" => SeatKind::Ack,
            "ewin" => SeatKind::WindowHeld,
            "eland" => SeatKind::WindowLanded,
            "proposal" => SeatKind::Proposal,
            // a self roster's vote on a proposal (objection:assent / objection:raised, CC 3.3.6.4), or its proposer's `withdraw`: the model's
            // `answer` over a roster, `obj` the roster's identity key; a window's answer (no `obj`) stays Other
            "answer"
                if self.m.contains_key("obj")
                    && self.says.as_deref().is_some_and(|s| matches!(s, "assent" | "raised" | "withdraw")) =>
            {
                SeatKind::Answer
            }
            // an objection in a window is presented as a voice for the row it answers (seat::lift_voices)
            "answer" if self.says.as_deref() == Some("object") => SeatKind::Cosign,
            _ => SeatKind::Other,
        }
    }
    fn author(&self) -> Option<&String> {
        self.author.as_ref()
    }
    fn cosigner_author(&self, k: &String) -> Option<&String> {
        self.authors.get(k)
    }
    fn to(&self) -> &[String] {
        &self.to
    }
    fn scope(&self) -> Option<&String> {
        self.scope.as_ref()
    }
    fn obj(&self) -> Option<Obj<String, String>> {
        self.obj.clone()
    }
    // the test's model of the verified signing key: `dev`, the room key whose signature the door checked
    // (roomkey.by_dev); the row body's own `device_label` is never read
    fn signing_key(&self) -> Option<&String> {
        match self.m.get("dev") {
            Some(J::Str(d)) => Some(d),
            _ => None,
        }
    }
    fn conf(&self) -> Option<Conf> {
        match self.fs("conf") {
            Some("self") => Some(Conf::Own),
            Some("seat") => Some(Conf::Seat),
            Some("root") => Some(Conf::Root),
            Some("group") => Some(Conf::Group),
            _ => None,
        }
    }
    fn under(&self) -> Option<&String> {
        self.under.as_ref()
    }
    fn rotates(&self) -> Option<(&String, &String)> {
        match (self.kind.as_str(), self.m.get("succ_of"), self.m.get("key")) {
            ("rec", Some(J::Str(old)), Some(J::Str(new))) => Some((old, new)),
            _ => None,
        }
    }
    fn cosigners(&self) -> &[String] {
        &self.cosigners
    }
    fn subjects(&self) -> &[String] {
        &self.subjects
    }
    fn sub(&self) -> bool {
        self.f("sub").is_some_and(|x| x.b())
    }
    fn trusted_through(&self) -> &[String] {
        &self.trusted
    }
    fn head(&self) -> &[String] {
        &self.head
    }
    // the key a `revoke` row revokes, whoever signed it (the same as `KeyEndRow::revocation`'s first element)
    fn key_revocation(&self) -> Option<&String> {
        KeyEndRow::revocation(self).map(|(k, _)| k)
    }
    fn revocation_spares(&self, act: &Self, act_in_past: bool) -> bool {
        match KeyEndRow::revocation(self).and_then(|(_, ra)| ra) {
            None => false,
            Some(ra) => act.fi("at").map_or(act_in_past, |t| t < ra),
        }
    }
    fn revocation_bounded(&self) -> bool {
        KeyEndRow::revocation(self).is_some_and(|(_, ra)| ra.is_some())
    }
    fn held_first(&self, end: &Self) -> bool {
        self.first.contains(&end.id)
    }
    fn lifts(&self) -> bool {
        self.f("lifts").is_some_and(|x| x.b())
    }
    fn policy(&self) -> Option<&String> {
        self.policy.as_ref()
    }
    fn consensus_protocol(&self) -> Option<&String> {
        self.consensus_protocol.as_ref()
    }
    fn cohort_subkind(&self) -> Option<&String> {
        self.cohort_subkind.as_ref()
    }
    fn group_kind(&self) -> Option<&String> {
        self.group_kind.as_ref()
    }
    fn official(&self) -> Option<&String> {
        self.official.as_ref()
    }
    fn family_param(&self) -> Option<&String> {
        self.family_param.as_ref()
    }
    fn outcome(&self) -> Option<&String> {
        self.outcome.as_ref()
    }
    fn agent_registration(&self) -> bool {
        self.identity.iter().any(|i| i == "agent")
    }
    fn node_registration(&self) -> bool {
        self.identity.iter().any(|i| i == "node")
    }
    fn held_kinds(&self, key: &String) -> Option<(bool, bool)> {
        self.held_kinds.get(key).copied()
    }
    fn target_kind(&self) -> Option<ciris_kernel::seat::MachineKind> {
        match self.target_kind.as_deref() {
            Some("node") => Some(ciris_kernel::seat::MachineKind::Node),
            Some("agent") => Some(ciris_kernel::seat::MachineKind::Agent),
            _ => None,
        }
    }
    // `user` among the identity types: {user, accord_holder} qualifies, {accord_holder} alone does not (Q17)
    fn user_registration(&self) -> bool {
        self.identity.iter().any(|i| i == "user")
    }
    // the registration row a scene marks `minor_band`: the person's own node places them in a minor band (`age::placed_minor`; issue #105)
    fn registrant_in_minor_band(&self) -> bool {
        self.m.get("minor_band").is_some_and(|j| j.b())
    }
    fn answers(&self) -> Option<&String> {
        self.answers.as_ref()
    }
    fn expires(&self) -> Option<i64> {
        self.fi("expires_at")
    }
    // an election's window rows state their instants as `at`, in seconds (the model's), the others as `asserted_at`
    fn asserted(&self) -> Option<i64> {
        self.fi("asserted_at").or_else(|| {
            if matches!(self.kind.as_str(), "ewin" | "eland") {
                self.fi("at")
            } else {
                None
            }
        })
    }
    fn election_grace_secs(&self) -> Option<u64> {
        self.fi("election_grace_secs").and_then(|x| u64::try_from(x).ok())
    }
    /// A family record's `lone_admit_window_secs`: a number is read as stated; absent or any other value (a string, a
    /// boolean) states none. A row that says `lone_unread` is read by an adapter that does not read the field (the trait's
    /// default), which the tests use to show that an unset fact never gives a window.
    fn lone_admit_window(&self) -> ciris_kernel::seat::LoneWindow {
        use ciris_kernel::seat::LoneWindow;
        if matches!(self.m.get("lone_unread"), Some(J::Bool(true))) {
            return LoneWindow::Unread;
        }
        match self.m.get("lone_admit_window_secs") {
            Some(J::Int(n)) if *n >= 0 => LoneWindow::Secs(*n as u64),
            _ => LoneWindow::Unstated,
        }
    }
    fn resigns(&self) -> bool {
        self.kind == "withdraw"
            && self.target.is_none()
            && self.m.get("resigns").is_some_and(|x| matches!(x, J::Bool(true)))
    }
    fn edge_body(&self) -> Option<Obj<String, String>> {
        match self.kind.as_str() {
            "delegates_to" => self.on_behalf.clone(),
            "licensure" => self.authority.clone(),
            _ => None,
        }
    }
    fn target_key(&self) -> Option<&String> {
        self.target.as_ref()
    }
    fn overseen_by(&self) -> Option<&String> {
        self.overseen_by.as_ref()
    }
    fn bundle(&self) -> Option<&String> {
        self.bundle.as_ref()
    }
    fn group_id(&self) -> Option<&String> {
        self.group_id.as_ref()
    }
    fn role(&self) -> Option<&String> {
        self.role.as_ref()
    }
    fn admission_quorum_basis(&self) -> Option<&String> {
        self.admission_quorum_basis.as_ref()
    }
    fn protocol_entrenched(&self) -> Option<bool> {
        self.f("consensus_protocol_entrenched").map(|x| x.b())
    }
    fn dissolves(&self) -> bool {
        self.f("dissolved_at").is_some()
    }
    fn regime(&self) -> Option<&String> {
        self.regime.as_ref()
    }
    fn counted(&self) -> Option<&String> {
        self.counted.as_ref()
    }
    fn over(&self) -> Option<Obj<String, String>> {
        self.over.clone()
    }
    fn need(&self) -> Option<usize> {
        self.fi("need").map(|n| n as usize)
    }
    fn of(&self) -> Option<&String> {
        self.of.as_ref()
    }
    fn election_id(&self) -> Option<ciris_kernel::seat::ElectionId<String, String>> {
        self.election.clone()
    }
    fn set(&self) -> &[String] {
        &self.set
    }
    fn window_cand(&self) -> Option<&String> {
        self.win_cand.as_ref()
    }
    fn window_held(&self) -> Option<&String> {
        self.win_held.as_ref()
    }
    fn window_seat(&self) -> Option<&String> {
        self.win_seat.as_ref()
    }
    fn under_edge(&self) -> Option<&String> {
        self.under_edge.as_ref()
    }
    fn cites(&self) -> &[String] {
        &self.cites
    }
    fn commits_to(&self) -> &[String] {
        &self.digests
    }
    fn detection(&self) -> bool {
        self.kind.starts_with("detection")
    }
    fn target(&self) -> Option<&String> {
        self.target.as_ref()
    }
    fn says(&self) -> Option<&String> {
        self.says.as_ref()
    }
    fn content(&self) -> Option<&String> {
        self.content.as_ref()
    }
    fn duties(&self) -> &[String] {
        &self.duties
    }
    fn weights(&self) -> &[(String, u64)] {
        &self.weights
    }
    fn duty_holders(&self) -> &[(String, Vec<String>)] {
        &self.duty_holders
    }
    fn duty_holders_carried(&self) -> bool {
        // the row's JSON carries the member (even `[]`) or it does not: the older presentation has none
        self.m.get("duty_holders").is_some_and(|x| !matches!(x, J::Null))
    }
    fn merge(&self) -> bool {
        self.m.get("merge").is_some_and(|x| matches!(x, J::Bool(true)))
    }
    fn merge_members(&self) -> &[String] {
        &self.merge_members
    }
    fn options(&self) -> &[String] {
        &self.options
    }
    fn ranking(&self) -> &[String] {
        &self.ranking
    }
    fn room(&self) -> Option<Obj<String, String>> {
        self.room.clone()
    }
    fn states_adult(&self) -> bool {
        self.m.get("adult").is_some_and(|x| matches!(x, J::Bool(true)))
    }
    fn private_room(&self) -> bool {
        self.fs("membership") == Some("private")
    }
    /// The members a tip's regime compares (CC 2.7.8), as the model's `regime_fields` reads a row: a member the row lists under
    /// `unread` is not read by this adapter ([`Fact::Unread`], the trait's default); one it does not state is absent.
    fn regime_entrenched(&self) -> Fact<bool> {
        match self.f("consensus_protocol_entrenched") {
            _ if self.unread("entrenched") => Fact::Unread,
            Some(x) => Fact::Stated(x.b()),
            None => Fact::Unstated,
        }
    }
    fn regime_policy(&self) -> Fact<&String> {
        match &self.record_policy {
            _ if self.unread("policy") => Fact::Unread,
            Some(w) => Fact::Stated(w),
            None => Fact::Unstated,
        }
    }
    fn regime_membership(&self) -> Fact<bool> {
        match self.fs("membership") {
            _ if self.unread("membership") => Fact::Unread,
            Some(m) => Fact::Stated(m == "private"),
            None => Fact::Unstated,
        }
    }
    fn licence_classes(&self) -> Option<&[(String, bool)]> {
        self.licence_classes.as_deref()
    }
    fn declared_cohort(&self) -> Option<&String> {
        self.declared_cohort.as_ref()
    }
    fn on_behalf_of(&self) -> Option<Obj<String, String>> {
        self.on_behalf_of.clone()
    }
    fn content_flag(&self) -> bool {
        self.kind.starts_with("content_class:")
    }
    fn landing(&self) -> Option<(&String, &String)> {
        READS.with(|c| c.set(c.get() + 1));
        if self.kind == "landing" {
            self.of.as_ref().zip(self.says.as_ref())
        } else {
            None
        }
    }
    fn evicts(&self) -> Option<&String> {
        match (self.kind.as_str(), self.window.as_deref()) {
            ("open", Some("self_roster_evict")) => self.target.as_ref(),
            // the one presentation: an eviction `Unseat` that also opens its window
            ("unseat", Some("self_roster_evict")) if self.to.len() == 1 => self.to.first(),
            _ => None,
        }
    }
    fn adds(&self) -> Option<&[String]> {
        (matches!(self.kind.as_str(), "open" | "offer") && self.window.as_deref() == Some("self_roster_add"))
            .then_some(self.to.as_slice())
    }
}

impl ciris_kernel::trust_rows::TrustRow for TRow {
    fn is_delegates_to(&self) -> bool {
        self.kind == "delegates_to"
    }
    fn bears(&self) -> Option<&String> {
        self.bears.as_ref()
    }
    fn accepts_dst(&self) -> Option<Obj<String, String>> {
        self.dst.clone()
    }
    fn on_behalf(&self) -> Option<Obj<String, String>> {
        self.on_behalf.clone()
    }
    fn trust_classes(&self) -> Option<&[String]> {
        self.trust_classes.as_deref()
    }
    fn trust_depth(&self) -> Option<i64> {
        self.fi("trust_depth")
    }
    fn licence_authority(&self) -> Option<Obj<String, String>> {
        self.authority.clone()
    }
    fn licence_class(&self) -> Option<&String> {
        self.licence_class.as_ref()
    }
}

/// A row's own stated instants: `asserted_at`, and its end (a record's `dissolves_at`, read by `charter` against the
/// caller's instant; an offer's `expires_at`, a license seat's term, read by `trust_rows`).
impl ciris_kernel::Dated for TRow {
    type Instant = i64;
    fn asserted_at(&self) -> Option<i64> {
        self.fi("asserted_at")
    }
    fn valid_until(&self) -> Option<i64> {
        self.fi("dissolves_at").or_else(|| self.fi("expires_at"))
    }
}

impl WindowRow for TRow {
    type T = i64;
    fn win_kind(&self) -> Option<WinKind> {
        match self.kind.as_str() {
            "open" => Some(WinKind::Open),
            // an act that names a window opens it (a moderator's lone removal of an agent's key)
            "unseat" if self.window.is_some() => Some(WinKind::Open),
            // a duty holder's lone act opens the members' overturn window
            k if self.window.is_some()
                && matches!(k.split(':').next(), Some("quarantine" | "slashing" | "takedown_notice")) =>
            {
                Some(WinKind::Open)
            }
            // an offer that names a window opens it too (a stalled room's recovery widening, in the bound path's wait)
            "offer" if self.window.is_some() => Some(WinKind::Open),
            "answer" => Some(WinKind::Answer),
            "receipt" => Some(WinKind::Receipt),
            "landing" => Some(WinKind::Landing),
            _ => None,
        }
    }
    fn window(&self) -> Option<&String> {
        self.window.as_ref()
    }
    fn target_key(&self) -> Option<&String> {
        match self.kind.as_str() {
            "open" => self.target.as_ref(),
            "unseat" if self.window.as_deref() == Some("self_roster_evict") && self.to.len() == 1 => self.to.first(),
            _ => None,
        }
    }
    fn proposes(&self) -> Option<(ciris_kernel::seat::Act, ciris_kernel::seat::ScopeClass)> {
        let a = self.m.get("proposes")?.arr();
        Some((ciris_kernel::seat::Act::from_word(a[0].s())?, ciris_kernel::seat::ScopeClass::from_word(a[1].s())?))
    }
    fn receipt(&self) -> Option<&String> {
        self.receipt.as_ref()
    }
    fn at(&self) -> Option<i64> {
        self.fi("at")
    }
    fn named_as_parent(&self) -> &[String] {
        &self.parents
    }
    fn self_revocation(&self) -> Option<(&String, Option<i64>)> {
        ciris_kernel::key_end::KeyEndRow::revocation(self)
    }
    fn cited(&self) -> Option<&[String]> {
        if self.kind == "receipt" && !self.cites.is_empty() {
            Some(&self.cites)
        } else {
            None
        }
    }
    // the window's real length, which a landing row of the fixtures states (`window_secs`): the model's `window.elapsed`.
    // A landing that states none (or a receipt with no instant) leaves it to the crate's own reading
    fn spans_window(&self, receipt: &Self) -> Option<bool> {
        let (secs, a, b) = (self.fi("window_secs")?, self.fi("at")?, receipt.fi("at")?);
        Some(a >= b && a - b >= secs)
    }
}

impl KeyEndRow for TRow {
    type T = i64;
    fn record(&self) -> Option<Record<'_, String, i64>> {
        // a key record: a `rec` row, or a row of another kind marked `record` that carries a key record too (a genesis
        // key's first key:record presented as its self roster's founding row, one crate row in both lanes)
        if self.kind != "rec" && !self.f("record").is_some_and(|x| x.b()) {
            return None;
        }
        Some(Record {
            key: match self.m.get("key") {
                Some(J::Str(_)) => self.m_key(),
                _ => &self.signer,
            },
            from: self.fi("vf").unwrap(),
            until: self.fi("vu"),
            succ_of: self.succ_of(),
            at_old: self.fi("at_old"),
            sigs: &self.sigs,
            end: self.end,
        })
    }
    fn statement(&self) -> Option<(i64, &String)> {
        match self.kind.as_str() {
            "att" | "edge" => Some((self.fi("at").unwrap(), self.cover())),
            _ => None,
        }
    }
    fn instant(&self) -> Option<i64> {
        self.fi("at")
    }
    fn roster_end(&self) -> Option<&String> {
        (self.kind == "unseat" && self.to.len() == 1).then(|| &self.to[0])
    }
    fn cosigned_by(&self) -> &[String] {
        &self.cosigners
    }
    fn revocation(&self) -> Option<(&String, Option<i64>)> {
        if self.kind == "revoke" {
            // no `ra` (null or absent) is revoke-all
            Some((self.m_key(), self.fi("ra")))
        } else {
            None
        }
    }
}

impl TRow {
    fn m_key(&self) -> &String {
        match self.m.get("key") {
            Some(J::Str(s)) => s,
            _ => panic!("key"),
        }
    }
    fn succ_of(&self) -> Option<&String> {
        match self.m.get("succ_of") {
            Some(J::Str(s)) => Some(s),
            _ => None,
        }
    }
    fn cover(&self) -> &String {
        match self.m.get("cover") {
            Some(J::Str(s)) => s,
            _ => panic!("cover"),
        }
    }
}

/// The cut as `cut.py` reads a row's dict fields.
pub struct DictCut;

thread_local! {
    /// The rows the reader holds beside a row's own past that end an agent's added key (`CutSpec::held_agent_ends`), set by a case that states them.
    pub static HELD_ENDS: std::cell::Cell<&'static [TRow]> = const { std::cell::Cell::new(&[]) };
}

thread_local! {
    /// The host's facts of a joiner's key (`public_door.json`): the nodes it has an occurrence on that hold an owner-binding, per key. What
    /// [`DictCut`] answers to `joiner_nodes`; a key with none stated has none. A test sets it for a case and clears it (the thread is the test's).
    pub static JOINER_NODES: std::cell::RefCell<BTreeMap<String, Vec<ciris_kernel::public_rooms::JoinerNode>>> =
        const { std::cell::RefCell::new(BTreeMap::new()) };
}

impl CutSpec<TRow> for DictCut {
    type Slot = J;
    type Say = J;
    fn held_agent_ends(&self) -> &[TRow] {
        HELD_ENDS.with(|h| h.get())
    }
    fn joiner_nodes(&self, key: &String) -> Vec<ciris_kernel::public_rooms::JoinerNode> {
        JOINER_NODES.with(|m| m.borrow().get(key).cloned().unwrap_or_default())
    }
    /// The policy row, and the names check_rosters.py gives its windows of that row.
    fn target_assents(&self, policy: &str) -> bool {
        matches!(policy, "self_roster_evict" | "L:self_evict" | "L:voice_evict")
    }
    fn landing_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::self_roster_stands(c, law, self, l, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::RosterMemo<String, String>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::self_roster_stands(
            c,
            law,
            &ciris_kernel::cut::WithRosters::new(self, memo),
            l,
            cut_counts,
        )
    }
    fn family_lone_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::LoneMemo<String>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::family_lone_stands(c, law, self, l, memo, cut_counts)
    }
    fn election_counts(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        ai: usize,
        p: &[usize],
        untaken: &BTreeSet<String>,
    ) -> bool {
        ciris_kernel::seat::election_counts(c, law, self, ai, p, untaken)
    }
    fn election_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        void: &BTreeSet<usize>,
        untaken: &BTreeSet<String>,
    ) -> Option<BTreeSet<usize>> {
        Some(ciris_kernel::seat::election_stands(c, law, self, void, untaken))
    }
    fn room_locked(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        obj: &Obj<String, String>,
        untaken: &BTreeSet<String>,
    ) -> bool {
        ciris_kernel::seat::room_locked_in(c, law, self, obj, untaken)
    }
    fn key_slot(&self, k: &String) -> J {
        J::Arr(vec![J::Str("key".into()), J::Str(k.clone())])
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        let mut s = BTreeSet::new();
        s.insert(self.key_slot(&r.signer));
        if let Some(x) = r.f("slot") {
            s.insert(x.clone());
        }
        if let Some(on) = r.f("on") {
            s.extend(on.arr().iter().cloned());
        }
        s
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        let mut s: BTreeSet<J> = r.f("cuts").map(|c| c.arr().iter().cloned().collect()).unwrap_or_default();
        if let Some(k) = r.fs("removes") {
            s.insert(self.key_slot(&k.to_string()));
        }
        if r.kind == "decider" {
            if let Some(x) = r.f("slot") {
                s.insert(x.clone());
            }
        }
        s
    }
    fn says(&self, r: &TRow) -> J {
        if let Some(x) = r.m.get("says") {
            return x.clone();
        }
        if let Some(x) = r.m.get("picks") {
            return x.clone();
        }
        if r.f("removes").is_some() {
            return J::Str("out".into());
        }
        J::Str(r.id.clone())
    }
    fn need(&self, r: &TRow) -> usize {
        r.fi("need").map_or(1, |n| n as usize)
    }
    fn rejects(&self, r: &TRow) -> Vec<String> {
        r.f("rejects").map(|x| x.strs()).unwrap_or_default()
    }
    fn is_voice_for(&self, cosign: &TRow, cut: &TRow) -> bool {
        cosign.kind == "cosign" && cosign.f("of") == cut.f("content")
    }
}

/// [`DictCut`] with the policy cell `counted.target_voice` of `self_roster_evict` stated: `true` reads `assent`, `false`
/// reads `no` (today's reading, exactly as [`DictCut`]).
pub struct CellCut(pub bool);

impl CutSpec<TRow> for CellCut {
    type Slot = J;
    type Say = J;
    fn landing_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::self_roster_stands(c, law, self, l, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::RosterMemo<String, String>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::self_roster_stands(
            c,
            law,
            &ciris_kernel::cut::WithRosters::new(self, memo),
            l,
            cut_counts,
        )
    }
    fn family_lone_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::LoneMemo<String>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::family_lone_stands(c, law, self, l, memo, cut_counts)
    }
    fn target_assents(&self, policy: &str) -> bool {
        self.0 && policy == "self_roster_evict"
    }
    fn election_counts(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        ai: usize,
        p: &[usize],
        untaken: &BTreeSet<String>,
    ) -> bool {
        ciris_kernel::seat::election_counts(c, law, self, ai, p, untaken)
    }
    fn election_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        void: &BTreeSet<usize>,
        untaken: &BTreeSet<String>,
    ) -> Option<BTreeSet<usize>> {
        Some(ciris_kernel::seat::election_stands(c, law, self, void, untaken))
    }
    fn room_locked(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        obj: &Obj<String, String>,
        untaken: &BTreeSet<String>,
    ) -> bool {
        ciris_kernel::seat::room_locked_in(c, law, self, obj, untaken)
    }
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn rejects(&self, r: &TRow) -> Vec<String> {
        DictCut.rejects(r)
    }
    fn is_voice_for(&self, cosign: &TRow, cut: &TRow) -> bool {
        DictCut.is_voice_for(cosign, cut)
    }
}

/// [`DictCut`] answering the election and the lock through the kernel, as an adopter does (ADOPTING).
pub struct ElectCut;

impl CutSpec<TRow> for ElectCut {
    type Slot = J;
    type Say = J;
    // the ends the reader holds beside a row (an agent's added key, K4): delegated, as every method is
    fn held_agent_ends(&self) -> &[TRow] {
        DictCut.held_agent_ends()
    }
    // the host's facts of a joiner's key (a public room's door): delegated as every method is, or a room read under this wrapper asks the door of nobody
    fn joiner_nodes(&self, key: &String) -> Vec<ciris_kernel::public_rooms::JoinerNode> {
        DictCut.joiner_nodes(key)
    }
    // an agent's deputy act is bound by its owner's trace consent (D5): the one reading of an agent's consent, asked as a deputy's
    fn deputy_consent(
        &self,
        past: &ciris_kernel::layers::Past<'_, '_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
    ) -> Option<bool> {
        Some(ciris_kernel::agent_consent::deputy_acts_under(past, law, self))
    }
    fn landing_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::self_roster_stands(c, law, self, l, cut_counts)
    }
    fn landing_stands_in(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::RosterMemo<String, String>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::self_roster_stands(
            c,
            law,
            &ciris_kernel::cut::WithRosters::new(self, memo),
            l,
            cut_counts,
        )
    }
    fn family_lone_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        l: usize,
        memo: &ciris_kernel::seat::LoneMemo<String>,
        cut_counts: &dyn Fn(usize) -> bool,
    ) -> bool {
        ciris_kernel::window::family_lone_stands(c, law, self, l, memo, cut_counts)
    }
    fn target_assents(&self, policy: &str) -> bool {
        DictCut.target_assents(policy)
    }
    fn election_counts(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        ai: usize,
        p: &[usize],
        untaken: &BTreeSet<String>,
    ) -> bool {
        ciris_kernel::seat::election_counts(c, law, self, ai, p, untaken)
    }
    fn election_stands(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        void: &BTreeSet<usize>,
        untaken: &BTreeSet<String>,
    ) -> Option<BTreeSet<usize>> {
        Some(ciris_kernel::seat::election_stands(c, law, self, void, untaken))
    }
    fn room_locked(
        &self,
        c: &ciris_kernel::layers::Concluded<'_, TRow>,
        law: &ciris_kernel::seat::SeatLaw,
        obj: &Obj<String, String>,
        untaken: &BTreeSet<String>,
    ) -> bool {
        ciris_kernel::seat::room_locked_in(c, law, self, obj, untaken)
    }
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn rejects(&self, r: &TRow) -> Vec<String> {
        DictCut.rejects(r)
    }
    fn is_voice_for(&self, cosign: &TRow, cut: &TRow) -> bool {
        DictCut.is_voice_for(cosign, cut)
    }
}

pub fn sorted_ids<'a>(it: impl IntoIterator<Item = &'a String>) -> Vec<String> {
    let mut v: Vec<String> = it.into_iter().cloned().collect();
    v.sort();
    v
}

// ---- the tables a fixture carries ---------------------------------------------------------------------
use ciris_kernel::seat::{Over, Policy, SeatLaw};
use ciris_kernel::window::{Base, Clause, How, WindowSpec};

/// The lock a fixture states (`lock`: `text` or `not_read`), refused where it states none.
pub fn lock_of(j: &J) -> ciris_kernel::seat::LockLaw {
    match j.get("lock").map(|l| l.s()) {
        Some("text") => ciris_kernel::seat::LockLaw::AsText,
        Some("not_read") => ciris_kernel::seat::LockLaw::NotRead,
        other => panic!("a fixture must state its lock (text or not_read), not {other:?}: regenerate it with tools/kernel_fixtures.py"),
    }
}

/// The duty-seat statement a fixture states (`duty_adult`: `asked`); a fixture that states none reads as not read.
pub fn adult_of(j: &J) -> ciris_kernel::seat::AdultLaw {
    match j.get("duty_adult").map(|l| l.s()) {
        Some("asked") => ciris_kernel::seat::AdultLaw::Asked,
        Some("not_read") | None => ciris_kernel::seat::AdultLaw::NotRead,
        other => panic!("a fixture states its duty_adult as asked or not_read, not {other:?}: regenerate it with tools/kernel_fixtures.py"),
    }
}

/// The early close a fixture states (`early_close`: `on` or `off`), refused where it states none.
pub fn early_of(j: &J) -> ciris_kernel::seat::EarlyClose {
    match j.get("early_close").map(|l| l.s()) {
        Some("on") => ciris_kernel::seat::EarlyClose::On,
        Some("off") => ciris_kernel::seat::EarlyClose::Off,
        other => panic!("a fixture must state its early close (on or off), not {other:?}: regenerate it with tools/kernel_fixtures.py"),
    }
}

/// The law a fixture without a `law` section of its own is replayed under: the tables of `seat.json`'s law (the acts, the policies, the
/// duties) with the lock and the early close THE FIXTURE states, never the base law's.
pub fn seat_law(fx: &J) -> SeatLaw {
    let mut law = law_of(fixture("seat.json").at("law"));
    law.lock = lock_of(fx);
    law.early_close = early_of(fx);
    law.duty_adult = adult_of(fx);
    law
}

/// The law of a fixture's own `law` section. It STATES the lock and the early close it was made under (the generator writes both from the
/// check's own statement): a fixture that does not is refused here, never read under a default (CC 4.5.13).
pub fn law_of(j: &J) -> SeatLaw {
    let mut law = SeatLaw {
        duties: j.at("duties").strs(),
        final_scopes: j.at("final").strs(),
        roster_seats: j.at("roster_seats").strs(),
        depth: j.at("depth").i() as usize,
        removal_floor: j.get("removal_floor").map_or(0, |x| x.i() as usize),
        // the reference model's instants are seconds (`seat.DAY_SECONDS`); the wire's are milliseconds
        ticks_per_second: 1,
        ..Default::default()
    };
    // the lock and the early close the fixture was made under: stated, or the fixture is refused
    law.lock = lock_of(j);
    law.early_close = early_of(j);
    law.duty_adult = adult_of(j);
    for (k, v) in j.at("holds").obj() {
        law.holds.insert(k.clone(), v.strs());
    }
    for (k, v) in j.at("ends").obj() {
        law.ends.insert(k.clone(), v.strs());
    }
    for (k, v) in j.at("confers").obj() {
        let a = v.arr();
        let over = if a[1].s() == "same" { Over::Same } else { Over::Holder };
        law.confers.insert(k.clone(), (a[0].strs(), over));
    }
    for (k, v) in j.at("policy").obj() {
        let a = v.arr();
        let (num, den) = (a[1].i() as u64, a[2].i() as u64);
        let p = match a[0].s() {
            "atleast" => Policy::AtLeast(num, den),
            "strict" => Policy::Strict(num, den),
            "strictfloor" => Policy::StrictFloor(num, den, a[3].i() as u64),
            "recall" => Policy::Recall(num, den, a[3].i() as u64),
            "one" => Policy::One,
            "declared" => Policy::Declared,
            "protocol" => Policy::Protocol,
            "ranked" => Policy::Ranked,
            "duty" if k == "duty_confer" => Policy::DutyConfer,
            "duty" if k == "duty_withdraw" => Policy::DutyWithdraw,
            "lift" => Policy::Lift,
            _ => Policy::NotACount,
        };
        law.policy.insert(k.clone(), p);
    }
    acts_of(j, &mut law);
    law
}

/// The acts table and the kinds table a law carries (`acts`, `kinds`), where it carries them.
pub fn acts_of(j: &J, law: &mut SeatLaw) {
    use ciris_kernel::seat::{Act, ActRule, Choice, CommunityKind as ObjKind, ScopeClass};
    if let Some(a) = j.get("acts") {
        law.acts = Some(
            a.arr()
                .iter()
                .map(|r| {
                    let r = r.arr();
                    ActRule {
                        act: Act::from_word(r[0].s()).expect("an act the table names"),
                        scope: ScopeClass::from_word(r[1].s()).expect("a scope class"),
                        kind: ObjKind::from_word(r[2].s()).expect("a kind"),
                        policies: r[3].strs(),
                        choice: Choice::from_word(r[4].s()).expect("a choice"),
                    }
                })
                .collect(),
        );
    }
    if let Some(k) = j.get("kinds") {
        for (sc, kd) in k.obj() {
            law.kinds.insert(sc.clone(), ObjKind::from_word(kd.s()).expect("a kind"));
        }
    }
}

pub fn windows_of(j: &J) -> BTreeMap<String, WindowSpec<i64>> {
    let clauses = |a: &J| -> Vec<Clause> {
        a.arr()
            .iter()
            .map(|c| {
                let c = c.arr();
                Clause {
                    value: c[0].s().into(),
                    how: match &c[1] {
                        J::Str(h) if h == "one" => How::One,
                        J::Str(_) => How::Strict,
                        J::Arr(t) if t[0].s() == "atleast" => {
                            How::AtLeast(t[1].i() as u64, t[2].i() as u64, t[3].i() as u64)
                        }
                        J::Arr(t) if t[0].s() == "voted" => {
                            How::MoreOfVoted(t[1].i() as u64, t[2].i() as u64, t[3].i() as u64, t[4].s().into())
                        }
                        J::Arr(t) if t[3].i() > 0 => {
                            How::MoreAtLeast(t[1].i() as u64, t[2].i() as u64, t[3].i() as u64)
                        }
                        J::Arr(t) => How::More(t[1].i() as u64, t[2].i() as u64),
                        x => panic!("clause {x:?}"),
                    },
                    over: match &c[2] {
                        J::Arr(t) if t[0].s() == "stated" => Base::Stated(t[1].i() as u64),
                        x => match x.s() {
                            "all" => Base::All,
                            "others" => Base::Others,
                            "opener" => Base::Opener,
                            s => Base::Scope(s.into()),
                        },
                    },
                    out: c[3].s().into(),
                }
            })
            .collect()
    };
    j.obj()
        .iter()
        .map(|(k, w)| {
            (
                k.clone(),
                WindowSpec {
                    counted: w.at("counted").s().into(),
                    concluder: w.at("concluder").s().into(),
                    opener: w.get("opener").and_then(|x| x.opt_s()),
                    opener_says: w.at("opener_says").opt_s(),
                    at_once: clauses(w.at("at_once")),
                    silent: w.at("silent").opt_s(),
                    at_close: clauses(w.at("at_close")),
                    default: w.at("default").s().into(),
                    target_votes: w.get("target_votes").is_some_and(|x| x.b()),
                    secs: w.at("secs").i(),
                },
            )
        })
        .collect()
}

// the vouch as the model's dicts state it: `member`, `room`, `valid_from`, `valid_until`; a withdrawal's `target`
impl LeafVouchRow for TRow {
    fn is_leaf_vouch(&self) -> bool {
        self.kind == "leaf_vouch"
    }
    fn vouch_member(&self) -> Option<&String> {
        match self.m.get("member") {
            Some(J::Str(s)) if self.kind == "leaf_vouch" => Some(s),
            _ => None,
        }
    }
    fn vouch_room(&self) -> Option<Obj<String, String>> {
        if self.kind == "leaf_vouch" {
            self.room.clone()
        } else {
            None
        }
    }
    fn vouch_from(&self) -> Option<<TRow as KeyEndRow>::T> {
        self.fi("valid_from")
    }
    fn vouch_until(&self) -> Option<<TRow as KeyEndRow>::T> {
        self.fi("valid_until")
    }
    fn vouch_withdraws(&self) -> Option<&String> {
        if self.kind == "leaf_withdraw" {
            self.target.as_ref()
        } else {
            None
        }
    }
    fn vouch_suite(&self) -> Option<u64> {
        match self.m.get("suite") {
            Some(J::Int(i)) if self.kind == "leaf_vouch" => Some(*i as u64),
            _ => None,
        }
    }
}

impl ciris_kernel::key_grant::KeyGrantRow for TRow {
    type Digest = String;
    fn grant(&self) -> Option<ciris_kernel::key_grant::GrantFacts<'_, Self>> {
        let k = self.kg.as_ref()?;
        // the shape is the door's: a row whose dimension does not start `key_grant:` is no key grant
        let dim = self.m.get("kg")?.at("dimension").s();
        if !dim.starts_with("key_grant:") {
            return None;
        }
        Some(ciris_kernel::key_grant::GrantFacts {
            axis: k.axis,
            sub: k.sub.as_ref(),
            recipient_key: k.recipient_key.as_ref(),
            owner: k.owner.as_ref(),
            room: k.room.as_ref(),
            minter: k.minter.as_ref(),
            epoch: k.epoch,
            at_rest: k.at_rest.as_ref(),
            cites: &k.cites,
        })
    }
    fn seals(&self) -> Option<&String> {
        self.seals.as_ref()
    }
}

impl ciris_kernel::contact_end::ContactRow for TRow {
    fn for_key(&self) -> Option<&String> {
        self.for_key.as_ref()
    }
}

impl ciris_kernel::refused_peer::RefusedPeerRow for TRow {
    type Digest = String;
    fn family(&self) -> Option<&str> {
        self.family.as_deref()
    }
    fn peers(&self) -> &[String] {
        &self.peers
    }
    fn commits(&self) -> &[String] {
        &self.commits
    }
    fn prev_names(&self) -> &[String] {
        &self.series_prev
    }
    // a content row: a plain note that is no refusal, admission, erasure or takedown (the model's `is_content`)
    fn is_content(&self) -> bool {
        self.kind == "note"
            && !matches!(
                self.family.as_deref(),
                Some("config:refused_peer" | "config:admission" | "erasure" | "takedown_notice")
            )
    }
    // a room row's room: its `room`, a key grant's, or the group a proposal invites into
    fn row_room(&self) -> Option<Obj<String, String>> {
        self.room.clone().or_else(|| self.kg.as_ref().and_then(|k| k.room.clone())).or_else(|| {
            if self.kind == "proposal" {
                self.obj.clone()
            } else {
                None
            }
        })
    }
    // the fixtures' `group`: a room's group id is written "G.<room>"; any other name is an identity key
    fn roster_name(&self) -> Option<Obj<String, String>> {
        match self.m.get("group") {
            Some(J::Str(g)) if g.starts_with("G.") => Some(Obj::Row(g.clone())),
            Some(J::Str(g)) => Some(Obj::Key(g.clone())),
            _ => None,
        }
    }
    fn row_kinds(&self) -> ciris_kernel::refused_peer::RowKinds {
        self.kinds_of_row()
    }
}

// what the gather reads of a row: the name of the roster it is on (the fixtures' `group`: a self's or voice's identity key, or a room's group id, a
// row id of the fixture) and whether it is a change of a roster or a vote on one
impl TRow {
    fn kinds_of_row(&self) -> ciris_kernel::refused_peer::RowKinds {
        use ciris_kernel::refused_peer::RowKinds;
        let k = self.kind.as_str();
        let change = matches!(k, "offer" | "unseat" | "proposal" | "open" | "resignation" | "accept" | "decline");
        let vote = matches!(k, "answer" | "cosign" | "decline" | "accept" | "landing" | "receipt" | "ballot");
        RowKinds { roster_change: change, vote }
    }
}

impl ciris_kernel::quarantine::QuarantineRow for TRow {
    // a row of the quarantine fixtures states its issuer (`iss`); one that states none is a fault of the fixture, never "someone else"
    fn issuer(&self) -> &String {
        match self.m.get("iss") {
            Some(J::Str(s)) => s,
            _ => panic!("row {} states no issuer", self.id),
        }
    }
    fn family_name(&self) -> Option<&str> {
        self.family.as_deref()
    }
}

impl ciris_kernel::one_chat::OneChatRow for TRow {
    // the host's bridge: a founding row of the one-chat fixtures that states no `cohort_subkind` says `pair_before`; one that says none is not of two
    fn pair_before(&self) -> bool {
        matches!(self.m.get("pair_before"), Some(J::Bool(true)))
    }
}

thread_local! {
    /// How many times [`TRow::landing`] was read on this thread: the work a reading did, the same on every machine.
    pub static READS: std::cell::Cell<u64> = const { std::cell::Cell::new(0) };
}

/// The three answers of the election and the lock an adopter's own `CutSpec` gives through the kernel (ADOPTING): a spec in a test that
/// names its own row type's readings pastes them, else a room reads as locked and no acceptance concludes (the defaults fail closed).
#[allow(unused_macros)]
macro_rules! elect_hooks {
    () => {
        fn election_counts(
            &self,
            c: &ciris_kernel::layers::Concluded<'_, crate::common::TRow>,
            law: &ciris_kernel::seat::SeatLaw,
            ai: usize,
            p: &[usize],
            untaken: &std::collections::BTreeSet<String>,
        ) -> bool {
            ciris_kernel::seat::election_counts(c, law, self, ai, p, untaken)
        }
        fn election_stands(
            &self,
            c: &ciris_kernel::layers::Concluded<'_, crate::common::TRow>,
            law: &ciris_kernel::seat::SeatLaw,
            void: &std::collections::BTreeSet<usize>,
            untaken: &std::collections::BTreeSet<String>,
        ) -> Option<std::collections::BTreeSet<usize>> {
            Some(ciris_kernel::seat::election_stands(c, law, self, void, untaken))
        }
        fn room_locked(
            &self,
            c: &ciris_kernel::layers::Concluded<'_, crate::common::TRow>,
            law: &ciris_kernel::seat::SeatLaw,
            obj: &ciris_kernel::seat::Obj<String, String>,
            untaken: &std::collections::BTreeSet<String>,
        ) -> bool {
            ciris_kernel::seat::room_locked_in(c, law, self, obj, untaken)
        }
    };
}
#[allow(unused_imports)]
pub(crate) use elect_hooks;

// what a row of the fixtures states for the agent-consent read: the model's own dict fields
impl ciris_kernel::agent_consent::AgentConsentRow for TRow {
    fn act_room(&self) -> Option<Obj<String, String>> {
        self.room.clone()
    }
    fn act_verb(&self) -> Option<ciris_kernel::agent_consent::Verb> {
        match self.m.get("verb") {
            Some(J::Str(v)) if v == "accepts" => Some(ciris_kernel::agent_consent::Verb::Accepts),
            Some(J::Str(v)) if v == "withdraws" => Some(ciris_kernel::agent_consent::Verb::Withdraws),
            Some(J::Str(v)) if v == "recants" => Some(ciris_kernel::agent_consent::Verb::Recants),
            _ => None,
        }
    }
    fn act_targets(&self) -> &[String] {
        &self.targets
    }
    fn grant_placed(&self) -> ciris_kernel::agent_consent::GrantPlace<String> {
        match self.m.get("placed") {
            Some(J::Str(p)) if p == "commons" => ciris_kernel::agent_consent::GrantPlace::Commons,
            Some(J::Str(p)) if !p.is_empty() && p != "unknown" => {
                ciris_kernel::agent_consent::GrantPlace::Room(p.clone())
            }
            _ => ciris_kernel::agent_consent::GrantPlace::Unstated,
        }
    }
    fn grant_attested(&self) -> Option<&String> {
        self.stated_key("attested")
    }
    fn key_about(&self) -> Option<&String> {
        self.stated_key("about")
    }
    fn identity_key(&self) -> Option<&String> {
        self.stated_key("identity_key_id")
    }
    fn agent_voice(&self) -> Option<&String> {
        self.stated_key("agent_voice")
    }
}

pub trait Stated {
    fn stated_key(&self, k: &str) -> Option<&String>;
}
impl Stated for TRow {
    // a key the row states: a non-empty string; null, absent and "" state none
    fn stated_key(&self, k: &str) -> Option<&String> {
        match self.m.get(k) {
            Some(J::Str(s)) if !s.is_empty() => Some(s),
            _ => None,
        }
    }
}
