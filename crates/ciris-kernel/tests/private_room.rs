//! A private room as a store presents it (fixture `private_room.json`: Persist's generated rooms of 4, 6 and 8, 2026-12-25), its
//! answers those of kernel-v0.12.0, and its cost: a question over a room costs what its rows cost, not several times more for every
//! person who joined. Persist's path is walked: for each key grant, the room and that one grant are concluded without a key view,
//! the key view is built, they are concluded with it, and the grant is asked.
//!
//! The work is counted, not timed: how often a row's kind is read, the same on every machine. For two more people it may grow four
//! times at most. It grew 6.3 times from 4 people to 6 at kernel-v0.12.0, which read the persons behind the keys of one past again
//! for every row, and grows 3.1 and 2.3 times with what is read kept for the pass (`seat::RosterMemo`).

use crate::common;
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
    /// A withdrawal's target, a resignation, and the key a revocation row revokes (only the rows the variants below add).
    target: Option<String>,
    resigns: bool,
    revokes: Option<String>,
    /// An acceptance's offer.
    of: Option<String>,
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
    fn target(&self) -> Option<&String> {
        self.target.as_ref()
    }
    fn resigns(&self) -> bool {
        self.resigns
    }
    fn of(&self) -> Option<&String> {
        self.of.as_ref()
    }
    fn key_revocation(&self) -> Option<&String> {
        self.revokes.as_ref()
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
    fn revocation(&self) -> Option<(&String, Option<i64>)> {
        self.revokes.as_ref().map(|k| (k, Some(0)))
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
        // the fixture's voices name a room (`group`) that no row of the scene founds; they are seated in the room under test, so they are placed in it
        // (ONE_LIST.md point 1: a voice has standing in its one room only; read as placed in `group` they have none in this room)
        room: j.get("room").map(|_| room.clone()),
        private_room: j.get("private_room").is_some_and(|x| x.b()),
        record: j.at("record").b(),
        grant: j.get("grant").map(|g| {
            let g = g.arr();
            (g[0].s().into(), g[1].s().into(), g[2].i() as u64)
        }),
        grant_room: room.clone(),
        target: None,
        resigns: false,
        revokes: None,
        of: None,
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
    // the election and the lock, answered through the kernel as an adopter does (ADOPTING)
    fn election_counts(
        &self,
        c: &Concluded<'_, FRow>,
        law: &SeatLaw,
        ai: usize,
        p: &[usize],
        untaken: &BTreeSet<String>,
    ) -> bool {
        seat::election_counts(c, law, self, ai, p, untaken)
    }
    fn election_stands(
        &self,
        c: &Concluded<'_, FRow>,
        law: &SeatLaw,
        void: &BTreeSet<usize>,
        untaken: &BTreeSet<String>,
    ) -> Option<BTreeSet<usize>> {
        Some(seat::election_stands(c, law, self, void, untaken))
    }
    fn room_locked(
        &self,
        c: &Concluded<'_, FRow>,
        law: &SeatLaw,
        obj: &Obj<String, String>,
        untaken: &BTreeSet<String>,
    ) -> bool {
        seat::room_locked_in(c, law, self, obj, untaken)
    }
}

/// The law the rooms are read under: the lock READ as the text has it (a room with no duty holder is locked), the way a store reads it.
fn law() -> SeatLaw {
    let mut law = law_of(fixture("seat.json").at("law"));
    law.ticks_per_second = 1000;
    law.lock = seat::LockLaw::AsText;
    law.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    law.early_close = seat::EarlyClose::On;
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
                    let got: Vec<String> =
                        seat::person_keys(c, &law, spec, &k, &ciris_kernel::seat::Place::Any).into_iter().collect();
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

/// Three sets of the same rooms (`which`): as presented; one member has left and one device is revoked; the first moderator laid down and
/// another member holds the duty (conferred by the lone holder, accepted). The rows added are in the past of every row that comes after
/// the admission they follow (each names them), so every later question is asked over a past that holds them.
fn variant(room: &Obj<String, String>, rows: &[FRow], which: usize) -> Vec<FRow> {
    let blank = |id: &str, signer: &str, kind: SeatKind| FRow {
        id: id.into(),
        names: Vec::new(),
        signer: signer.into(),
        kind,
        to: Vec::new(),
        scope: None,
        obj: Some(room.clone()),
        conf: None,
        cosigners: Vec::new(),
        subjects: Vec::new(),
        head: Vec::new(),
        cites: Vec::new(),
        protocol: None,
        group_kind: None,
        group_id: None,
        policy: None,
        duty_holders: Vec::new(),
        answers: None,
        expires: None,
        asserted: Some(30_130),
        signing_key: true,
        room: None,
        private_room: false,
        record: false,
        grant: None,
        grant_room: room.clone(),
        target: None,
        resigns: false,
        revokes: None,
        of: None,
    };
    let founding = rows.iter().find(|r| r.private_room).expect("the room's founding record");
    let rid = founding.id.clone();
    let mod_key = founding.duty_holders[0].1[0].clone();
    // the admissions of the room, in the order the fixture has them: after which the added rows come
    let admits: Vec<&FRow> = rows
        .iter()
        .filter(|r| r.kind == SeatKind::Offer && r.conf == Some(Conf::Group) && r.obj.as_ref() == Some(room))
        .collect();
    let (first, last) = (admits[0], admits[admits.len() - 1]);
    let mut adds: Vec<FRow> = Vec::new();
    let after: &FRow;
    match which {
        0 => after = last,
        1 => {
            // the last admitted member leaves; a device key (a record of its own) is revoked
            let mut leave = blank("x_leave", &last.to[0], SeatKind::Withdraw);
            leave.resigns = true;
            leave.names = vec![last.id.clone()];
            leave.head = vec![last.id.clone()];
            let mut dev = blank("x_dev", "kdev", SeatKind::Other);
            dev.record = true;
            dev.obj = None;
            let mut revoke = blank("x_revoke", "kdev", SeatKind::Other);
            revoke.revokes = Some("kdev".into());
            revoke.obj = None;
            revoke.names = vec!["x_dev".into()];
            adds = vec![leave, dev, revoke];
            after = last;
        }
        _ => {
            // the first admitted member is conferred the duty by the lone holder, accepts; then the first moderator lays it down
            let other = first.to[0].clone();
            let mut conf = blank("x_conf", &mod_key, SeatKind::Offer);
            conf.conf = Some(Conf::Own);
            conf.scope = Some("moderate".into());
            conf.to = vec![other.clone()];
            conf.names = vec![first.id.clone()];
            let mut acc = blank("x_acc", &other, SeatKind::Accept);
            acc.of = Some("x_conf".into());
            acc.scope = Some("moderate".into());
            acc.names = vec!["x_conf".into()];
            let mut down = blank("x_down", &mod_key, SeatKind::Withdraw);
            down.target = Some(rid.clone());
            down.scope = Some("moderate".into());
            down.names = vec!["x_conf".into(), "x_acc".into()];
            adds = vec![conf, acc, down];
            after = first;
        }
    }
    let pos = rows.iter().position(|r| r.id == after.id).expect("the row the added rows follow");
    let tail = adds.last().map(|a| a.id.clone());
    let mut out: Vec<FRow> = Vec::new();
    for (i, r) in rows.iter().enumerate() {
        let mut r = clone_row(r);
        if i > pos && !r.record && (r.obj.as_ref() == Some(room) || r.grant.is_some()) {
            r.names.extend(tail.iter().cloned());
            // the row that followed the admission names the newest counted change as its head
            for h in r.head.iter_mut() {
                // the lone holder's conferral is a counted change of the room; a lay-down is none (it is read at the reader's line)
                if which == 2 && *h == after.id {
                    *h = "x_conf".into();
                }
            }
        }
        out.push(r);
    }
    // the added rows come in the order of the fixture after the row they follow
    let at = pos + 1;
    for (k, a) in adds.into_iter().enumerate() {
        out.insert(at + k, a);
    }
    out
}

fn clone_row(r: &FRow) -> FRow {
    FRow {
        id: r.id.clone(),
        names: r.names.clone(),
        signer: r.signer.clone(),
        kind: r.kind,
        to: r.to.clone(),
        scope: r.scope.clone(),
        obj: r.obj.clone(),
        conf: r.conf,
        cosigners: r.cosigners.clone(),
        subjects: r.subjects.clone(),
        head: r.head.clone(),
        cites: r.cites.clone(),
        protocol: r.protocol.clone(),
        group_kind: r.group_kind.clone(),
        group_id: r.group_id.clone(),
        policy: r.policy.clone(),
        duty_holders: r.duty_holders.clone(),
        answers: r.answers.clone(),
        expires: r.expires,
        asserted: r.asserted,
        signing_key: r.signing_key,
        room: r.room.clone(),
        private_room: r.private_room,
        record: r.record,
        grant: r.grant.clone(),
        grant_room: r.grant_room.clone(),
        target: r.target.clone(),
        resigns: r.resigns,
        revokes: r.revokes.clone(),
        of: r.of.clone(),
    }
}

/// The reads of one grant over a room's set, averaged over its grants, and the answers: with the lock read or not they must be the same.
fn grant_reads(rows: &[FRow], law: &SeatLaw) -> (u64, Vec<String>) {
    let base: Vec<&FRow> = rows.iter().filter(|r| r.grant.is_none()).collect();
    let grants: Vec<&FRow> = rows.iter().filter(|r| r.grant.is_some()).collect();
    READS.with(|c| c.set(0));
    let mut answers = Vec::new();
    for g in &grants {
        let set: Vec<&FRow> = base.iter().copied().chain([*g]).collect();
        let got = over(&set, law, |c, spec| {
            key_grant::concludes(c, law, spec, &g.id, &|_| Sealed::Refused, true, None, None)
        });
        answers.push(format!("{}: {got:?}", g.id));
    }
    (READS.with(|c| c.get()) / grants.len() as u64, answers)
}

/// What reading the lock costs a grant in a room where somebody has left, a device is revoked, or the first moderator laid down (CC 4.5.13).
/// The lock is read at every admission, removal and proposal of the room; a question that took the answer "not locked" without building
/// the seats costs nearly what it costs with the lock off; one that had to build them for every row cost six times as much (0.13, measured).
/// At every size: no more than one and a half times the reads with the lock off, for each set.
#[test]
fn reading_the_lock_costs_little_whoever_has_left() {
    let on = law();
    let mut off = law();
    off.lock = seat::LockLaw::NotRead;
    off.duty_adult = ciris_kernel::seat::AdultLaw::NotRead; // about something else; check_duty_adult.py asks it
    for which in 0..3usize {
        let mut last: Option<u64> = None;
        for (n, room, rows, _) in rooms() {
            let rows = variant(&room, &rows, which);
            let ((without, a_off), (with, a_on)) = (grant_reads(&rows, &off), grant_reads(&rows, &on));
            assert_eq!(a_off, a_on, "set {which}, {n} people: reading the lock changes an answer");
            eprintln!("    first answer: {}", a_on[0]);
            let concluding = a_on.iter().filter(|a| a.contains("Concludes(")).count();
            eprintln!("  set {which}, {n} people: {without} reads with the lock off, {with} with it read ({concluding} of {} grants conclude)", a_on.len());
            assert!(
                2 * with <= 3 * without,
                "set {which}, {n} people: {with} reads with the lock read, more than one and a half times {without}"
            );
            // the room's own cost grows as the existing test holds it (what it adds, not the lock's, is what this one measures)
            if let (Some(l), 0) = (last, which) {
                assert!(with < l * 4, "set {which}, {n} people: {with} reads a grant, two fewer {l}");
            }
            last = Some(with);
        }
    }
}

#[test]
#[ignore]
fn debug_variant() {
    let law = law();
    for (n, room, rows, _) in rooms().into_iter().take(1) {
        for which in 1..3 {
            let rows = variant(&room, &rows, which);
            let all: Vec<&FRow> = rows.iter().collect();
            over(&all, &law, |c, _| {
                let out: Vec<&String> = (0..c.g.len()).filter(|&i| !c.concluded(i)).map(|i| &c.g.row(i).id).collect();
                eprintln!("set {which} {n}: not concluded {out:?}");
            });
        }
    }
}
