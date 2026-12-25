//! A private room as a store presents it (fixture `private_room.json`: Persist's generated rooms of 4, 6 and 8, 2026-12-25), its
//! answers those of kernel-v0.12.0, and its cost: a question over a room costs what its rows cost, not several times more for every
//! person who joined. Persist's path is walked: for each key grant, the room and that one grant are concluded without a key view,
//! the key view is built, they are concluded with it, and the grant is asked.
//!
//! The work is counted, not timed: how often a row's kind is read, the same on every machine. For two more people it may grow four
//! times at most. It grew 6.3 times from 4 people to 6 at kernel-v0.12.0, which read the persons behind the keys of one past again
//! for every row, and grows 3.1 and 2.3 times with what is read kept for the pass (`seat::RosterMemo`).

mod common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::key_end::{conclude_rule_with_seat, EndRule, KeyEndRow, KeyReading, KeyView, Record};
use ciris_kernel::key_grant::{self, Axis, By, GrantFacts, KeyGrant, KeyGrantRow, Sealed};
use ciris_kernel::layers::{conclude as conclude_layers, Concluded};
use ciris_kernel::seat::{self, Conf, Obj, SeatCut, SeatKind, SeatLaw, SeatRow, SeatSay, SeatSlot, Seats};
use ciris_kernel::window::{WinKind, WindowRow};
use ciris_kernel::Row;
use common::{fixture, law_of, J};
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};
use std::time::Instant;

thread_local! {
    /// How many times a row's kind was read: the work done, the same on every machine.
    static READS: Cell<u64> = const { Cell::new(0) };
}

/// A row of the fixture.
struct FRow {
    id: String,
    names: Vec<String>,
    signer: String,
    kind: SeatKind,
    to: Vec<String>,
    scope: Option<String>,
    obj: Option<Obj<String, String>>,
    conf: Option<Conf>,
    cosigners: Vec<String>,
    subjects: Vec<String>,
    head: Vec<String>,
    cites: Vec<String>,
    protocol: Option<String>,
    group_kind: Option<String>,
    group_id: Option<String>,
    policy: Option<String>,
    duty_holders: Vec<(String, Vec<String>)>,
    answers: Option<String>,
    expires: Option<i64>,
    asserted: Option<i64>,
    signing_key: bool,
    room: Option<Obj<String, String>>,
    private_room: bool,
    record: bool,
    grant: Option<(String, String, u64)>,
    grant_room: Obj<String, String>,
}

impl Row for FRow {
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

impl SeatRow for FRow {
    type Word = String;
    fn seat_kind(&self) -> SeatKind {
        READS.with(|c| c.set(c.get() + 1));
        self.kind
    }
    fn word(s: &'static str) -> String {
        s.into()
    }
    fn author(&self) -> Option<&String> {
        None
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
    fn conf(&self) -> Option<Conf> {
        self.conf
    }
    fn cosigners(&self) -> &[String] {
        &self.cosigners
    }
    fn subjects(&self) -> &[String] {
        &self.subjects
    }
    fn head(&self) -> &[String] {
        &self.head
    }
    fn cites(&self) -> &[String] {
        &self.cites
    }
    fn consensus_protocol(&self) -> Option<&String> {
        self.protocol.as_ref()
    }
    fn group_kind(&self) -> Option<&String> {
        self.group_kind.as_ref()
    }
    fn group_id(&self) -> Option<&String> {
        self.group_id.as_ref()
    }
    fn policy(&self) -> Option<&String> {
        self.policy.as_ref()
    }
    fn duty_holders(&self) -> &[(String, Vec<String>)] {
        &self.duty_holders
    }
    fn duty_holders_carried(&self) -> bool {
        !self.duty_holders.is_empty()
    }
    fn answers(&self) -> Option<&String> {
        self.answers.as_ref()
    }
    fn expires(&self) -> Option<i64> {
        self.expires
    }
    fn asserted(&self) -> Option<i64> {
        self.asserted
    }
    fn signing_key(&self) -> Option<&String> {
        self.signing_key.then_some(&self.signer)
    }
    fn room(&self) -> Option<Obj<String, String>> {
        self.room.clone()
    }
    fn private_room(&self) -> bool {
        self.private_room
    }
}

impl WindowRow for FRow {
    type T = i64;
    fn win_kind(&self) -> Option<WinKind> {
        None
    }
    fn at(&self) -> Option<i64> {
        self.asserted
    }
    fn named_as_parent(&self) -> &[String] {
        &self.names
    }
}

impl KeyEndRow for FRow {
    type T = i64;
    fn record(&self) -> Option<Record<'_, String, i64>> {
        self.record.then(|| Record {
            key: &self.signer,
            from: self.asserted.unwrap_or(0),
            until: None,
            succ_of: None,
            at_old: None,
            sigs: std::slice::from_ref(&self.signer),
            end: EndRule::Forbidden,
        })
    }
    fn instant(&self) -> Option<i64> {
        self.asserted
    }
    fn cosigned_by(&self) -> &[String] {
        &self.cosigners
    }
}

impl KeyGrantRow for FRow {
    type Digest = String;
    fn grant(&self) -> Option<GrantFacts<'_, Self>> {
        self.grant.as_ref().map(|(k, m, epoch)| GrantFacts {
            axis: Axis::Epoch,
            sub: Some(k),
            recipient_key: Some(k),
            owner: Some(&self.grant_room),
            room: Some(&self.grant_room),
            minter: Some(m),
            epoch: *epoch,
            at_rest: None,
            cites: &[],
        })
    }
}

fn obj(j: &J) -> Obj<String, String> {
    match j.get("row") {
        Some(r) => Obj::Row(r.s().into()),
        None => Obj::Key(j.at("key").s().into()),
    }
}

fn row(j: &J, room: &Obj<String, String>) -> FRow {
    let s = |f: &str| j.get(f).map(|x| x.s().to_string());
    let v = |f: &str| j.get(f).map_or(Vec::new(), |x| x.strs());
    // a field the reader below does not know would be a fact left out
    let known = [
        "id",
        "names",
        "signer",
        "seat_kind",
        "to",
        "scope",
        "obj",
        "conf",
        "cosigners",
        "subjects",
        "head",
        "cites",
        "consensus_protocol",
        "group_kind",
        "group_id",
        "policy",
        "duty_holders",
        "answers",
        "expires",
        "asserted",
        "signing_key",
        "room",
        "private_room",
        "record",
        "grant",
    ];
    for k in j.obj().keys() {
        assert!(known.contains(&k.as_str()), "a field not read: {k}");
    }
    FRow {
        id: j.at("id").s().into(),
        names: v("names"),
        signer: j.at("signer").s().into(),
        kind: match j.at("seat_kind").s() {
            "Offer" => SeatKind::Offer,
            "Proposal" => SeatKind::Proposal,
            "Accept" => SeatKind::Accept,
            "Other" => SeatKind::Other,
            x => panic!("seat kind {x}"),
        },
        to: v("to"),
        scope: s("scope"),
        obj: j.get("obj").map(obj),
        conf: s("conf").map(|c| match c.as_str() {
            "Own" => Conf::Own,
            "Group" => Conf::Group,
            x => panic!("conf {x}"),
        }),
        cosigners: v("cosigners"),
        subjects: v("subjects"),
        head: v("head"),
        cites: v("cites"),
        protocol: s("consensus_protocol"),
        group_kind: s("group_kind"),
        group_id: s("group_id"),
        policy: s("policy"),
        duty_holders: j
            .get("duty_holders")
            .map_or(Vec::new(), |d| d.arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].strs())).collect()),
        answers: s("answers"),
        expires: j.get("expires").map(|x| x.i()),
        asserted: j.get("asserted").map(|x| x.i()),
        signing_key: j.at("signing_key").b(),
        room: j.get("room").map(obj),
        private_room: j.get("private_room").is_some_and(|x| x.b()),
        record: j.at("record").b(),
        grant: j.get("grant").map(|g| {
            let g = g.arr();
            (g[0].s().into(), g[1].s().into(), g[2].i() as u64)
        }),
        grant_room: room.clone(),
    }
}

/// [`SeatCut`] with a key view.
struct Keyed<'k>(Option<&'k dyn KeyView<String, String>>);

impl CutSpec<FRow> for Keyed<'_> {
    type Slot = SeatSlot<String, String>;
    type Say = SeatSay<String, String>;
    fn key_slot(&self, k: &String) -> Self::Slot {
        CutSpec::<FRow>::key_slot(&SeatCut, k)
    }
    fn on_slots(&self, r: &FRow) -> BTreeSet<Self::Slot> {
        SeatCut.on_slots(r)
    }
    fn cuts_of(&self, r: &FRow) -> BTreeSet<Self::Slot> {
        SeatCut.cuts_of(r)
    }
    fn says(&self, r: &FRow) -> Self::Say {
        SeatCut.says(r)
    }
    fn need(&self, r: &FRow) -> usize {
        SeatCut.need(r)
    }
    fn is_voice_for(&self, cosign: &FRow, cut: &FRow) -> bool {
        SeatCut.is_voice_for(cosign, cut)
    }
    fn landing_stands(&self, c: &Concluded<'_, FRow>, law: &SeatLaw, l: usize, n: &dyn Fn(usize) -> bool) -> bool {
        SeatCut.landing_stands(c, law, l, n)
    }
    fn key_view(&self) -> Option<&dyn KeyView<String, String>> {
        self.0
    }
}

fn law() -> SeatLaw {
    let mut law = law_of(fixture("seat.json").at("law"));
    law.ticks_per_second = 1000;
    law
}

/// The two conclusions a store makes of a set (without the key view, then with it), and `ask` over the second.
fn over<T>(rows: &[&FRow], law: &SeatLaw, ask: impl FnOnce(&Concluded<'_, FRow>, &Keyed<'_>) -> T) -> T {
    let first = seat::conclude(rows.iter().copied(), law, &Keyed(None), &|_| true, None);
    let roster = seat::self_roster_ends(&first, law, &Keyed(None));
    let lane = conclude_layers(rows.iter().copied(), |p| conclude_rule_with_seat(p), None);
    let view = KeyReading { c: &lane, reader: None, final_: BTreeSet::new(), roster };
    let spec = Keyed(Some(&view));
    let c = seat::conclude(rows.iter().copied(), law, &spec, &|_| true, None);
    ask(&c, &spec)
}

/// How many people, the room, its rows, and the answers the fixture states.
type Room = (usize, Obj<String, String>, Vec<FRow>, BTreeMap<String, J>);

fn rooms() -> Vec<Room> {
    let fx = fixture("private_room.json");
    let mut out = Vec::new();
    for r in fx.at("rooms").arr() {
        let room = Obj::Row(r.at("room").s().to_string());
        let rows: Vec<FRow> = r.at("rows").arr().iter().map(|x| row(x, &room)).collect();
        out.push((r.at("people").i() as usize, room, rows, r.at("answers").obj().clone()));
    }
    out
}

/// Every answer the fixture states, over the whole room, in three row orders.
#[test]
fn the_rooms_answers_are_those_of_0_12_0() {
    let law = law();
    for (n, room, rows, want) in rooms() {
        for order in 0..3usize {
            let mut rs: Vec<&FRow> = rows.iter().collect();
            match order {
                1 => rs.reverse(),
                2 => rs.rotate_left(rows.len() / 3),
                _ => {}
            }
            over(&rs, &law, |c, spec| {
                let out: Vec<&String> = (0..c.g.len()).filter(|&i| !c.concluded(i)).map(|i| &c.g.row(i).id).collect();
                assert!(out.is_empty() && c.g.len() == rows.len(), "{n} people: not concluded: {out:?}");
                let seats = Seats::new(c, &law, spec, None);
                let got: Vec<String> = seats.roster(&room).into_iter().collect();
                let mut w = want["roster"].strs();
                w.sort();
                assert_eq!(got, w, "{n} people: the roster");
                assert!(seat::room_removals(&seats, &room).is_empty(), "{n} people: nobody was removed");
                for x in want["roster_change"].arr() {
                    let got = format!("{:?}", seat::roster_change(&seats, &room, &x.arr()[0].s().to_string()));
                    assert_eq!(got, x.arr()[1].s(), "{n} people: what {} does to the roster", x.arr()[0].s());
                }
                for x in want["person_keys"].arr() {
                    let k = x.arr()[0].s().to_string();
                    let got: Vec<String> = seat::person_keys(c, &law, spec, &k).into_iter().collect();
                    assert_eq!(got, x.arr()[1].strs(), "{n} people: the keys of {k}'s person");
                }
            });
        }
    }
}

/// Every grant asked over ONE set, the room and all its grants: the same answers as over the room and that grant alone (a store
/// may present every row it holds, and need not make a set for each question).
#[test]
fn the_grants_of_a_room_may_be_asked_over_one_set() {
    let law = law();
    for (n, _, rows, _) in rooms() {
        let all: Vec<&FRow> = rows.iter().collect();
        over(&all, &law, |c, spec| {
            for g in rows.iter().filter(|r| r.grant.is_some()) {
                let got = key_grant::concludes(c, &law, spec, &g.id, &|_| Sealed::Refused, true, None, None);
                assert_eq!(got, KeyGrant::Concludes(By::Sealer), "{n} people: grant {}", g.id);
            }
        });
    }
}

/// Every grant asked over the room and that one grant, as a store asks: the answers, and the work from one size to the next.
#[test]
fn a_grant_costs_what_the_rooms_rows_cost() {
    let law = law();
    let mut last: Option<u64> = None;
    for (n, _, rows, want) in rooms() {
        let base: Vec<&FRow> = rows.iter().filter(|r| r.grant.is_none()).collect();
        let grants: Vec<&FRow> = rows.iter().filter(|r| r.grant.is_some()).collect();
        assert_eq!(grants.len(), want["grants_conclude"].i() as usize);
        READS.with(|c| c.set(0));
        let t0 = Instant::now();
        for g in &grants {
            let set: Vec<&FRow> = base.iter().copied().chain([*g]).collect();
            let got = over(&set, &law, |c, spec| {
                key_grant::concludes(c, &law, spec, &g.id, &|_| Sealed::Refused, true, None, None)
            });
            assert_eq!(got, KeyGrant::Concludes(By::Sealer), "{n} people: grant {}", g.id);
        }
        let each = READS.with(|c| c.get()) / grants.len() as u64;
        let time = t0.elapsed() / grants.len() as u32;
        eprintln!("  {n} people, {} rows and one grant: {each} reads, {time:?} a grant", base.len());
        if let Some(l) = last {
            assert!(each < l * 4, "{n} people: {each} reads a grant, two fewer {l}");
        }
        last = Some(each);
    }
}
