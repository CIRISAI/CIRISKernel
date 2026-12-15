//! Differential (kernel 0.6, lane D): what a node does with a row for a party (`copy::route`), what the answer read,
//! and the standing between two node keys (`copy::between`), against `models/causal_kernel/copy_row.py` (fixture
//! `copy.json`, written by `check_copy.py`); and a conferral's reads (`copy::owner_confers_reads`) over the cases of
//! `owner_lane.json`. The reads are checked as a subset (what must be read, and what must not): the model names the
//! reads each gate is owed, and the crate may read more through `audience::place`.
#![allow(clippy::type_complexity)]
#![allow(deprecated)] // copy::route, deprecated for route_live, is still replayed over its own cases

mod common;
use ciris_kernel::audience::{AudienceRow, Joins, PersonsOf};
use ciris_kernel::copy::{
    between, owner_confers_reads, route, route_live, withdrawn_by, Gone, LinkFacts, Live, Party, Readings, Reason, Route,
    Sending, Standing, Ties, Want,
};
use ciris_kernel::consent::{self, ConsentRow, Kind, Reading};
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::planes::LinkShaping;
use ciris_kernel::seat::owner_confers;
use ciris_kernel::withdraws::{Parties, WithdrawRow};
use ciris_kernel::Wait;
use common::*;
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
    dimension: Option<String>,
}

// a consent row as route_live reads the grant arm (the fixture's `consent.rows`, check_consent.py's row json)
#[derive(Clone, Debug)]
struct GRow {
    id: String,
    kind: Kind,
    signer: String,
    names: Vec<String>,
    peer: Option<String>,
    classes: Vec<String>,
    at: Option<i64>,
    until: Option<i64>,
    of: Option<String>,
    federation: bool,
    for_key: Option<String>,
    announces: Option<String>,
    cites: Vec<String>,
}

impl ciris_kernel::Row for GRow {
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
}

impl ConsentRow for GRow {
    type Class = String;
    type T = i64;
    fn kind(&self) -> Kind {
        self.kind
    }
    fn peer(&self) -> Option<&String> {
        self.peer.as_ref()
    }
    fn classes(&self) -> &[String] {
        &self.classes
    }
    fn at(&self) -> Option<i64> {
        self.at
    }
    fn until(&self) -> Option<i64> {
        self.until
    }
    fn federation(&self) -> bool {
        self.federation
    }
    fn withdraws(&self) -> Option<&String> {
        self.of.as_ref()
    }
    fn for_key(&self) -> Option<&String> {
        self.for_key.as_ref()
    }
    fn announces(&self) -> Option<&String> {
        self.announces.as_ref()
    }
    fn cites(&self) -> &[String] {
        &self.cites
    }
}

fn opt_i(j: &J, k: &str) -> Option<i64> {
    j.get(k).filter(|v| !v.is_null()).map(|v| v.i())
}

fn grant_rule(p: &ciris_kernel::layers::Past<'_, '_, GRow>) -> bool {
    consent::conclude_rule(p)
}

fn grow(j: &J) -> GRow {
    let kind = match j.at("kind").s() {
        "grant" => Kind::Grant,
        "withdrawal" => Kind::Withdrawal,
        "announcement" => Kind::Announcement,
        _ => Kind::Other,
    };
    let grant = kind == Kind::Grant;
    GRow {
        id: j.at("id").s().to_string(),
        kind,
        signer: j.at("signer").s().to_string(),
        names: j.at("names").strs(),
        peer: if grant { j.get("peer").and_then(|v| v.opt_s()) } else { None },
        classes: if grant { j.get("classes").map(|v| v.strs()).unwrap_or_default() } else { vec![] },
        at: if grant { opt_i(j, "at") } else { None },
        until: if grant { opt_i(j, "until") } else { None },
        of: if kind == Kind::Withdrawal { j.get("of").and_then(|v| v.opt_s()) } else { None },
        federation: j.get("federation").is_none_or(|v| v.b()),
        for_key: if grant { j.get("for_key").and_then(|v| v.opt_s()) } else { None },
        announces: if kind == Kind::Announcement { j.get("announces").and_then(|v| v.opt_s()) } else { None },
        cites: if grant { j.get("cites").map(|v| v.strs()).unwrap_or_default() } else { vec![] },
    }
}

// the model's consent readings, carried in the fixture (consent.json's `Tables`)
struct Tables {
    voiced: BTreeSet<(String, String)>,
    persons: BTreeMap<String, String>,
    owners: BTreeMap<String, String>,
}

impl Reading<String, String> for Tables {
    fn counts(&self, row: &String, key: &String) -> bool {
        self.voiced.contains(&(row.clone(), key.clone()))
    }
    fn person(&self, key: &String, row: &String, inclusive: bool) -> Option<String> {
        self.persons.get(&format!("{key}|{row}|{}", u8::from(inclusive))).cloned()
    }
    fn owner(&self, node: &String, row: Option<&String>, inclusive: bool) -> Option<String> {
        let at = row.map_or(String::new(), |r| r.clone());
        self.owners.get(&format!("{node}|{at}|{}", u8::from(inclusive))).cloned()
    }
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
        scope: j.at("scope").s().to_string(),
        room: j.get("room").and_then(|v| v.opt_s()),
        signer: j.at("signer").s().to_string(),
        named: j.at("named").strs(),
        names: j.at("names").strs(),
        concluded: j.at("concluded").b(),
        dimension: j.get("dimension").and_then(|v| v.opt_s()),
    }
}

fn strmap(j: Option<&J>) -> BTreeMap<String, String> {
    j.map(|o| o.obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()).unwrap_or_default()
}

fn listmap(j: Option<&J>) -> BTreeMap<String, BTreeSet<String>> {
    j.map(|o| o.obj().iter().map(|(k, v)| (k.clone(), v.str_set())).collect()).unwrap_or_default()
}

fn set(j: Option<&J>) -> BTreeSet<String> {
    j.map(|v| v.str_set()).unwrap_or_default()
}

// the route's answer, written the way the model writes it
fn render(r: &Route<String>) -> String {
    match r {
        Route::Park(Wait(x)) => format!("park:{x}"),
        Route::Discard(Reason::Withdrawn(Gone { by })) => {
            let v: Vec<String> = by.iter().map(|(b, r)| format!("{b}={r}")).collect();
            format!("withdrawn:{}", v.join(","))
        }
        Route::Discard(Reason::TakenDown(t)) => {
            format!("taken_down:{}", t.iter().cloned().collect::<Vec<_>>().join(","))
        }
        Route::Discard(Reason::Unplaced(w)) => format!("unplaced:{w}"),
        other => other.word().to_string(),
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
        wants: if j.at("wants").s() == "bytes" { Want::Bytes } else { Want::Row },
        whole_size: j.at("size").i() as u64,
    }
}

#[test]
fn what_a_node_does_with_a_row() {
    let fx = fixture("copy.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("routes").arr().iter().chain(fx.at("live").arr()) {
        let row = crow(case.at("row"));
        let w = case.at("w");
        let me = w.at("me").s().to_string();
        let roster = listmap(w.get("roster"));
        let persons = strmap(w.get("persons"));
        let owners = strmap(w.get("owners"));
        let at_head = listmap(w.get("at_head"));
        let withdrawn: BTreeMap<String, BTreeMap<String, u8>> = w
            .get("withdrawn")
            .map(|o| {
                let pairs = |v: &J| -> BTreeMap<String, u8> {
                    v.arr().iter().map(|p| (p.arr()[0].s().to_string(), p.arr()[1].i() as u8)).collect()
                };
                o.obj().iter().map(|(k, v)| (k.clone(), pairs(v))).collect()
            })
            .unwrap_or_default();
        let withdraw_wait = strmap(w.get("withdraw_wait"));
        let taken = listmap(w.get("taken_down"));
        let (lapsed, trusted, named_by_trusted) =
            (set(w.get("lapsed")), set(w.get("trusted")), set(w.get("named_by_trusted")));
        let (required, public, replicated) =
            (set(w.get("required")), set(w.get("stranger_public")), set(w.get("replicated")));
        let lacks = strmap(w.get("lacks"));
        let grants: BTreeMap<(String, String), String> = w
            .get("grants")
            .map(|a| {
                a.arr()
                    .iter()
                    .map(|g| ((g.arr()[0].s().to_string(), g.arr()[1].s().to_string()), g.arr()[2].s().to_string()))
                    .collect()
            })
            .unwrap_or_default();

        let roster_of = |r: &String| roster.get(r).cloned().unwrap_or_default();
        let voice = |k: &String| persons.get(k).cloned();
        let keys_of = |p: &String| -> BTreeSet<String> {
            persons.iter().filter(|(_, v)| *v == p).map(|(k, _)| k.clone()).collect()
        };
        let person = PersonsOf { voice: &voice, keys: &keys_of };
        let history = |_: &String| None;
        let head_wait = strmap(w.get("at_head_wait"));
        let head = |room: &String, _: &String| match head_wait.get(room) {
            Some(x) => Err(Wait(x.clone())),
            None => Ok(at_head.get(room).cloned().unwrap_or_default()),
        };
        let joins = Joins { history: &history, at_head: &head };
        let owner_of = |k: &String| owners.get(k).cloned();
        let wd = |i: &String| match (withdrawn.get(i), withdraw_wait.get(i)) {
            (Some(by), _) => Ok(Some(Gone { by: by.clone() })),
            (None, Some(x)) => Err(Wait(x.clone())),
            (None, None) => Ok(None),
        };
        let td = |i: &String| -> Vec<String> { taken.get(i).map(|s| s.iter().cloned().collect()).unwrap_or_default() };
        let unsettled = set(w.get("unsettled"));
        let settle_wait = strmap(w.get("settle_wait"));
        let ts = |i: &String| match (settle_wait.get(i), unsettled.contains(i)) {
            (Some(x), _) => Err(Wait(x.clone())),
            (None, u) => Ok(!u),
        };
        let lp = |i: &String| lapsed.contains(i);
        let lk = |r: &CRow| lacks.get(&r.id).map(|x| Wait(x.clone()));
        let tr = |k: &String| trusted.contains(k);
        let nbt = |i: &String| named_by_trusted.contains(i);
        let rq = |r: &CRow| required.contains(&r.id);
        let sp = |r: &CRow| public.contains(&r.id);
        let sd = |p: &String, r: &CRow| {
            if !replicated.contains(&r.id) {
                Sending::NotReplicated
            } else {
                grants.get(&(p.clone(), r.id.clone())).cloned().map_or(Sending::NotGranted, Sending::Granted)
            }
        };
        let rd = Readings::<CRow> {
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
            trusted: &tr,
            named_by_trusted: &nbt,
            required: &rq,
            stranger_public: &sp,
            sending: &sd,
        };
        let party = match case.at("party").s() {
            "me" => Party::Me,
            p => Party::Peer(p.to_string()),
        };
        let (got, reads) = match case.get("consent") {
            // route_live: the grant read live as the fourth arm, over the model's consent rows and readings
            Some(cs) => {
                let rows: Vec<GRow> = cs.at("rows").arr().iter().map(grow).collect();
                let c = conclude(kept(&rows, |_| true), grant_rule, None);
                let pairs = |p: &J| (p.arr()[0].s().to_string(), p.arr()[1].s().to_string());
                let tables = Tables {
                    voiced: cs.at("voiced").arr().iter().map(pairs).collect(),
                    persons: strmap(cs.get("persons")),
                    owners: strmap(cs.get("owners")),
                };
                let dimension = |r: &CRow| r.dimension.clone();
                let live = Live { grants: &c, reading: &tables, now: opt_i(case, "now"), dimension: &dimension };
                route_live(&row, &party, &link_of(case.at("link")), &rd, &live)
            }
            None => route(&row, &party, &link_of(case.at("link")), &rd),
        };
        let got = render(&got);
        let want = case.at("want").s();
        let no_id = case.at("ids").strs().into_iter().filter(|i| !reads.reads_id(i)).collect::<Vec<_>>();
        let no_key = case.at("keys").strs().into_iter().filter(|k| !reads.reads_key(k)).collect::<Vec<_>>();
        let extra_id = case.at("no_ids").strs().into_iter().filter(|i| reads.reads_id(i)).collect::<Vec<_>>();
        let extra_key = case.at("no_keys").strs().into_iter().filter(|k| reads.reads_key(k)).collect::<Vec<_>>();
        n += 1;
        if got != want || !(no_id.is_empty() && no_key.is_empty() && extra_id.is_empty() && extra_key.is_empty()) {
            bad += 1;
            eprintln!(
                "  {}: crate {got}, model {want}; unread ids {no_id:?} keys {no_key:?}; read\
                 ids {extra_id:?} keys {extra_key:?}",
                case.at("name").s()
            );
        }
    }
    report("what a node does with a row for a party (check_copy.py case table)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_standing_between_two_keys() {
    let fx = fixture("copy.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("ties").arr() {
        let t = case.at("t");
        let rooms = listmap(t.get("rooms"));
        let members = listmap(t.get("members"));
        let persons = strmap(t.get("persons"));
        let owners = strmap(t.get("owners"));
        let seats = strmap(t.get("seats"));
        let grants = strmap(t.get("grants"));
        let rooms_of = |k: &String| rooms.get(k).cloned().unwrap_or_default();
        let members_of = |r: &String| members.get(r).cloned().unwrap_or_default();
        let voice = |k: &String| persons.get(k).cloned();
        let keys_of = |p: &String| -> BTreeSet<String> {
            persons.iter().filter(|(_, v)| *v == p).map(|(k, _)| k.clone()).collect()
        };
        let person = PersonsOf { voice: &voice, keys: &keys_of };
        let owner_of = |k: &String| owners.get(k).cloned();
        let seat_of = |k: &String| seats.get(k).cloned();
        let grant_to = |f: &String, to: &String| grants.get(&format!("{f}>{to}")).cloned();
        let ties = Ties {
            rooms_of: &rooms_of,
            members: &members_of,
            person: &person,
            owner_of: &owner_of,
            seat_of: &seat_of,
            grant_to: &grant_to,
        };
        let (a, b) = (case.at("a").s().to_string(), case.at("b").s().to_string());
        let (got, reads) = between(&ties, &a, &b);
        let got = match &got {
            Standing::SharedRoom(r) => ("shared_room", r.iter().cloned().collect::<Vec<_>>()),
            Standing::Contact(c) => ("contact", c.iter().cloned().collect::<Vec<_>>()),
            Standing::Seat(s) => ("seat", s.iter().cloned().collect::<Vec<_>>()),
            Standing::Stranger => ("stranger", vec![]),
        };
        let unread = case.at("ids").strs().iter().filter(|i| !reads.reads_id(i)).count()
            + case.at("keys").strs().iter().filter(|k| !reads.reads_key(k)).count();
        n += 1;
        let w = case.at("want").arr();
        let want = (w[0].s(), w.get(1).map(|x| x.strs()).unwrap_or_default());
        if got != want || unread != 0 {
            bad += 1;
            eprintln!("  {}: crate {got:?}, model {want:?}, {unread} unread", case.at("name").s());
        }
    }
    report("standing between two node keys (check_copy.py ties)", n, bad);
    assert_eq!(bad, 0);
}

/// `owner_confers_reads` answers as `owner_confers` does, and reads the two keys, and the owner and its offer where
/// there is one
#[test]
fn a_conferral_names_what_it_read() {
    let fx = fixture("owner_lane.json");
    let law = law_of(fx.at("law"));
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("confers").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let c = conclude(kept(&rows, |_| true), |_| true, None);
        let t = case.get("t").filter(|t| !t.is_null()).map(|t| t.i());
        let (node, caller) = (case.at("node").s().to_string(), case.at("caller").s().to_string());
        let plain = owner_confers(&c, &law, &DictCut, &node, &caller, case.at("scope").s(), t.as_ref());
        let (got, reads) = owner_confers_reads(&c, &law, &DictCut, &node, &caller, case.at("scope").s(), t.as_ref());
        let reads_ok = reads.reads_key(&node)
            && reads.reads_key(&caller)
            && got.as_ref().is_none_or(|g| reads.reads_key(&g.owner) && g.offers.iter().all(|o| reads.reads_id(o)))
            && (got.is_some() || (reads.ids().is_empty() && reads.keys().len() <= 2));
        n += 1;
        if got != plain || !reads_ok {
            bad += 1;
            eprintln!("  {}: got {got:?}, owner_confers {plain:?}, reads {reads:?}", case.at("name").s());
        }
    }
    report("a conferral's reads (owner_lane.json confers)", n, bad);
    assert_eq!(bad, 0);
}

/// the gates by hand: what the text says that the table above does not name
#[test]
fn the_outcomes_have_words() {
    assert_eq!(Route::<String>::Offer.word(), "offer");
    assert_eq!(Route::<String>::Serve.word(), "serve");
    assert_eq!(Reason::<String>::NoConsent.as_str(), "no_consent");
    assert_eq!(Reason::<String>::NotAudience.as_str(), "not_audience");
    assert_eq!(Reason::<String>::Lapsed.as_str(), "lapsed");
    assert!(Standing::<String>::Stranger.is_stranger());
}

struct WRow {
    id: String,
    signer: String,
    cosigned: bool,
    quorum: bool,
}

impl WithdrawRow for WRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn cosigned(&self) -> bool {
        self.cosigned
    }
    fn quorum(&self) -> bool {
        self.quorum
    }
}

fn wrow(id: &str, signer: &str, cosigned: bool, quorum: bool) -> WRow {
    WRow { id: id.to_string(), signer: signer.to_string(), cosigned, quorum }
}

/// the withdrawal in force: the lowest id of those admitted, none, or the row a withdrawal waits on
#[test]
fn a_withdrawal_in_force() {
    let (mut n, mut bad) = (0usize, 0usize);
    let in_past = |d: &String, _: &String| -> Result<bool, String> { Err(d.clone()) };
    let no = |_: &String| false;
    let none = |_: &String, _: &String| false;
    let delegate = |f: &String, s: &String| (f == "a" && s == "z").then(|| "d".to_string());
    let no_row = |_: &String, _: &String| -> Option<String> { None };
    let kept = |_: &String| false;
    let no_owner = |_: &String, _: &String| -> Option<(String, std::collections::BTreeSet<String>)> { None };
    let who = Parties {
        not_affiliation: &no,
        same_person: &none,
        same_author: &none,
        proxy_live: &no_row,
        delegate_live: &delegate,
        competing: &no,
        kept: &kept,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
    };
    let cosigned = wrow("t", "a", true, false);
    let plain = wrow("t", "a", false, false);
    let mut check =
        |name: &str, got: Result<Option<Gone<String>>, Wait<String>>, want: Result<Option<Vec<(&str, u8)>>, &str>| {
            let want = want
                .map(|o| o.map(|v| Gone { by: v.into_iter().map(|(b, r)| (b.to_string(), r)).collect() }))
                .map_err(|x| Wait(x.to_string()));
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("  {name}: got {got:?}, want {want:?}");
            }
        };
    let quorum = [wrow("w2", "q", false, true), wrow("w1", "q", false, true)];
    let both = Ok(Some(vec![("w1", 0), ("w2", 0)]));
    check("every one admitted, one order", withdrawn_by(&cosigned, &quorum, &in_past, &who), both.clone());
    let swapped = [wrow("w1", "q", false, true), wrow("w2", "q", false, true)];
    check("every one admitted, the other order", withdrawn_by(&cosigned, &swapped, &in_past, &who), both.clone());
    let lone = [wrow("w3", "q", false, false)];
    check("none admitted", withdrawn_by(&cosigned, &lone, &in_past, &who), Ok(None));
    let delegated = [wrow("w4", "z", false, false)];
    check("a delegation the past cannot place", withdrawn_by(&plain, &delegated, &in_past, &who), Err("d"));
    check("an admitted withdrawal wins over a wait", withdrawn_by(&cosigned, &quorum, &in_past, &who), both);
    report("a withdrawal in force against a row (copy::withdrawn_by, hand-written cases)", n, bad);
    assert_eq!(bad, 0);
}

/// `withdrawn_by` as a fold of each withdrawal's own admission (check_copy.py, `withdrawn_by`): every list of up to
/// three withdrawals, each admitted, not admitted or waiting on a delegation row, for a plain target and a cosigned
/// one; the withdrawals are rows whose `admits` answer is what the case states
#[test]
fn a_withdrawal_in_force_over_every_list() {
    let fx = fixture("copy.json");
    let (mut n, mut bad) = (0usize, 0usize);
    let in_past = |d: &String, _: &String| -> Result<bool, String> { Err(d.clone()) };
    let no = |_: &String| false;
    let none = |_: &String, _: &String| false;
    let author = |t: &String, s: &String| t == s;
    // a signer `z<n>` is a delegate of the author whose delegation row `d<n>` the past cannot place
    let delegate = |f: &String, s: &String| (f == "a" && s.starts_with('z')).then(|| format!("d{}", &s[1..]));
    let no_row = |_: &String, _: &String| -> Option<String> { None };
    let kept = |_: &String| false;
    let no_owner = |_: &String, _: &String| -> Option<(String, BTreeSet<String>)> { None };
    let who = Parties {
        not_affiliation: &no,
        same_person: &none,
        same_author: &author,
        proxy_live: &no_row,
        delegate_live: &delegate,
        competing: &no,
        kept: &kept,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
    };
    for case in fx.at("withdrawn_by").arr() {
        let cosigned = case.at("target").s() == "cosigned";
        let target = wrow("t", "a", cosigned, false);
        let ws: Vec<WRow> = case
            .at("ws")
            .arr()
            .iter()
            .map(|w| {
                let (id, o) = (w.arr()[0].s(), w.arr()[1].arr());
                match (o[0].s(), cosigned) {
                    ("adm", true) => wrow(id, "q", false, true),
                    ("adm", false) => wrow(id, "a", false, false),
                    ("wait", _) => wrow(id, &format!("z{}", &o[1].s()[1..]), false, false),
                    _ => wrow(id, "q", false, false),
                }
            })
            .collect();
        let got = withdrawn_by(&target, &ws, &in_past, &who);
        let want = case.at("want");
        let want: Result<Option<Gone<String>>, Wait<String>> = match want.at("k").s() {
            "gone" => Ok(Some(Gone {
                by: want.at("by").arr().iter().map(|p| (p.arr()[0].s().to_string(), p.arr()[1].i() as u8)).collect(),
            })),
            "wait" => Err(Wait(want.at("x").s().to_string())),
            _ => Ok(None),
        };
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("  {:?}: got {got:?}, want {want:?}", case.at("ws"));
        }
    }
    report("a withdrawal in force over every list (check_copy.py, withdrawn_by)", n, bad);
    assert_eq!(bad, 0);
}
