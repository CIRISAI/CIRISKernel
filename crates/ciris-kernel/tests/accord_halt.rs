//! The life of a halt (`ciris_kernel::accord_halt`), held to `models/causal_kernel/check_accord_halt.py` (fixture `accord_halt.json`): its cases, and a
//! node that admits six events in every order and records what the kernel tells it after each.
//!
//! Also CIRISVerify's latch sequences (`verifys_latch_sequences`), vendored unchanged from `tests/vectors/`, from CIRISVerify tag `v27.4.1`
//! (commit 6f30946882a14d326061d44d8bdebf8428284b21), directory `src/ciris-verify-core/tests/vectors/accord_halt/`:
//! - `verify_accord_halt_v2.json` is `accord_halt_v2.json`, SHA-256 a70536271ee3d19af4390c4c603e17a4cba54fa18449d6296d3696f6756e9581:
//!   13 latch sequences (`latch`) and the rows they name (`invocations`, `lifecycles`);
//! - `verify_accord_halt_latch_v3.json` is `accord_halt_latch_v3.json`, SHA-256 fcd23f838b40e65bf43c0fdc5873730d2a83fe2eda11b06cf74b435df7666607:
//!   17 latch sequences, whose steps name rows of the v2 file by case id.
//!
//! Re-vendor by copying the files again; never edit them here (`VECTORS.md`).
//!
//! What the replay does not express, and what it bends to express:
//! - the two steps of `notify_and_drill_never_latch` (v2) apply a notify and a drill. The kernel is handed no such row (H11: they pause nothing), so
//!   these steps are not asked of it; the sequence's checks (not paused) are;
//! - Verify reads each row under its own roster. The two sequences that apply `halt_rotated_a1_seated` (v2 `rotated_holder_halt_fires`, v3
//!   `halts_admitted_together_lapse_after_one_fuse`) run here at two sibling bundles in force, one seating A1's rotated key, so that both keys fire;
//! - a stored latch (`start_latch`, three v3 sequences) is read as the facts a host records: the halt held with its latch and elapsed time, and a held
//!   resumption as the resumption row held and counted at 0. Verify's boot id and checkpoint are not kernel facts;
//! - Verify's outcome words (paused, confirmed, resumed, unchanged) are not kernel answers: the test takes them from the state of the halt before and
//!   after. `standing` is compared as a set, since Verify lists the halts in the order it was handed them and the kernel in the order of their ids;
//! - time is read in whole seconds rounded down, from the reading at which the halt latched.

use crate::common;
use ciris_kernel::accord_halt::replayed;
use ciris_kernel::accord_halt::{
    Count, HaltState, Halts, HeldHalt, Invocation, InvocationKind, Latch, Lifecycle, LifecycleRow, Record,
};
use ciris_kernel::root::{Reader, Root, RootBundle, RootGrant, HALT_FUSE_SECS};
use common::{fixture, parse, report, J};
use std::collections::BTreeMap;

type S = String;

#[derive(Clone)]
pub(crate) struct B {
    id: S,
    fam: S,
    version: u64,
    prev: Vec<S>,
    holders: Vec<S>,
    charter: S,
    recovery: Vec<(S, S)>,
    rotates: Vec<(S, S)>,
    stmts: Vec<(S, u64)>,
    fuse: Option<u64>,
}

impl RootBundle for B {
    type Id = S;
    type Key = S;
    type Word = S;
    fn id(&self) -> &S {
        &self.id
    }
    fn family(&self) -> &S {
        &self.fam
    }
    fn version(&self) -> u64 {
        self.version
    }
    fn prev(&self) -> &[S] {
        &self.prev
    }
    fn holders(&self) -> &[S] {
        &self.holders
    }
    fn seats(&self) -> &[S] {
        &[]
    }
    fn charter(&self) -> &S {
        &self.charter
    }
    fn duties(&self) -> &[S] {
        &[]
    }
    fn recovery(&self) -> &[(S, S)] {
        &self.recovery
    }
    fn recovers(&self) -> Option<(&S, &S)> {
        None
    }
    fn rotates(&self) -> &[(S, S)] {
        &self.rotates
    }
    fn iat(&self) -> u64 {
        0
    }
    fn statements(&self) -> &[(S, u64)] {
        &self.stmts
    }
    fn halt_fuse_secs(&self) -> Option<u64> {
        self.fuse
    }
}

// no row of the root's lane is held here
pub(crate) struct NoGrant;
impl ciris_kernel::Row for NoGrant {
    type Id = S;
    type Key = S;
    fn id(&self) -> &S {
        unreachable!()
    }
    fn names(&self) -> &[S] {
        &[]
    }
    fn signer(&self) -> &S {
        unreachable!()
    }
}
impl RootGrant for NoGrant {
    type Word = S;
    fn is_grant(&self) -> bool {
        false
    }
    fn bundles(&self) -> &[S] {
        &[]
    }
    fn to(&self) -> &S {
        unreachable!()
    }
    fn scope(&self) -> &S {
        unreachable!()
    }
    fn signers(&self) -> &[S] {
        &[]
    }
    fn duty(&self) -> &S {
        unreachable!()
    }
}

fn bundle(
    id: &str,
    prev: &[S],
    holders: &[S],
    signers: &[S],
    rotates: Vec<(S, S)>,
    version: u64,
    fuse: Option<u64>,
) -> B {
    B {
        id: id.into(),
        fam: "fam".into(),
        version,
        prev: prev.to_vec(),
        holders: holders.to_vec(),
        charter: "c".into(),
        recovery: holders.iter().map(|h| (h.clone(), format!("r:{h}"))).collect(),
        rotates,
        stmts: signers.iter().map(|k| (k.clone(), 0)).collect(),
        fuse,
    }
}

// the bundles of a case: [prev, holders, signers, rotations, id], each after the ones it extends
pub(crate) fn bundles(j: &J, fuse: u64) -> Vec<B> {
    let mut out: Vec<B> = Vec::new();
    for b in j.arr() {
        let a = b.arr();
        let prev = a[0].strs();
        let version =
            prev.iter().filter_map(|p| out.iter().find(|x| x.id == *p)).map(|x| x.version + 1).max().unwrap_or(0);
        let rot = a[3].arr().iter().map(|r| (r.arr()[0].s().into(), r.arr()[1].s().into())).collect();
        out.push(bundle(a[4].s(), &prev, &a[1].strs(), &a[2].strs(), rot, version, Some(fuse)));
    }
    out
}

pub(crate) fn reader(tips: &[S]) -> Reader<S, S> {
    let acks = if tips.len() > 1 { tips.to_vec() } else { Vec::new() };
    let after = (tips.len() > 1).then(|| tips.iter().map(|_| Vec::new()).collect());
    Reader { anchor: Some("b1".into()), thumbs: None, acks, after }
}

fn kind(w: &str) -> Lifecycle {
    match w {
        "confirmed" => Lifecycle::Confirmed,
        "active" => Lifecycle::Active,
        x => panic!("a lifecycle word {x}"),
    }
}

fn life(id: &str, a: &[J]) -> LifecycleRow<S, S> {
    LifecycleRow {
        id: id.into(),
        kind: kind(a[0].s()),
        halt: a[1].s().into(),
        heads: a[2].strs(),
        voices: a[3].strs(),
        counted: None,
    }
}

fn word(s: HaltState) -> (&'static str, Option<u64>) {
    match s {
        HaltState::Unreached => ("unreached", None),
        HaltState::Waits => ("waits", None),
        HaltState::ToLatch => ("latch", None),
        HaltState::Stands(t) => ("stands", t),
        HaltState::Lapsed => ("lapsed", None),
        HaltState::Resumed => ("resumed", None),
        x => panic!("{x:?}"),
    }
}

fn wanted(j: &J) -> (&str, Option<u64>) {
    let a = j.arr();
    (a[0].s(), (!a[1].is_null()).then(|| a[1].i() as u64))
}

#[test]
fn the_life_of_a_halt() {
    let fx = fixture("accord_halt.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let bs = bundles(c.at("bundles"), 3);
        let root: Root<'_, B, NoGrant> = Root::new(&bs, &[], &[]);
        let tips = c.at("tips").strs();
        let rd = reader(&tips);
        let mut at = root.heads(&rd).unwrap_or_default();
        at.sort();
        assert_eq!(at, tips, "{}: the bundles in force", c.at("name").s());
        let halts: Vec<HeldHalt<S, S>> = c
            .at("halts")
            .obj()
            .iter()
            .map(|(id, k)| HeldHalt {
                edge: c.at("edge").get(id).map(|e| e.b()),
                latch: c
                    .at("latch")
                    .get(id)
                    .map(|l| Latch { elapsed: l.arr()[0].i() as u64, fuse: l.arr()[1].i() as u64 }),
                ..HeldHalt::new(id.clone(), k.s().into())
            })
            .collect();
        let rows: Vec<LifecycleRow<S, S>> = c
            .at("life")
            .obj()
            .iter()
            .map(|(id, a)| LifecycleRow { counted: c.at("counted").get(id).map(|e| e.i() as u64), ..life(id, a.arr()) })
            .collect();
        let got = Halts::new(&root, &rd, &halts, &rows).state(&"h1".into()).map(word);
        n += 1;
        if got != Some(wanted(c.at("want"))) {
            bad += 1;
            eprintln!("{}: got {got:?}", c.at("name").s());
        }
    }
    for l in fx.at("lives").arr() {
        let mut bs =
            vec![bundle("b1", &[], &["a", "b", "c"].map(S::from), &["a", "b", "c"].map(S::from), vec![], 0, Some(2))];
        let mut halts: Vec<HeldHalt<S, S>> = Vec::new();
        let mut rows: Vec<LifecycleRow<S, S>> = Vec::new();
        let rd = reader(&["b1".to_string()]);
        for (e, want) in l.at("order").strs().iter().zip(l.at("steps").arr()) {
            let row = |id: &str, k, v: [&str; 2]| LifecycleRow {
                id: id.into(),
                kind: k,
                halt: "h1".to_string(),
                heads: vec!["b1".into()],
                voices: v.map(S::from).to_vec(),
                counted: None,
            };
            match e.as_str() {
                "H1" => halts.push(HeldHalt::new("h1".into(), "a".into())),
                "H2" => halts.push(HeldHalt::new("h2".into(), "b".into())),
                "C" => rows.push(row("c", Lifecycle::Confirmed, ["a", "b"])),
                "R" => rows.push(row("r", Lifecycle::Active, ["b", "c"])),
                "B" => bs.push(bundle(
                    "b2",
                    &["b1".into()],
                    &["a", "b", "d"].map(S::from),
                    &["a", "b", "c", "d"].map(S::from),
                    vec![],
                    1,
                    Some(2),
                )),
                "T" => halts.iter_mut().filter_map(|h| h.latch.as_mut()).for_each(|t| t.elapsed += 1),
                x => panic!("an event {x}"),
            }
            let root: Root<'_, B, NoGrant> = Root::new(&bs, &[], &[]);
            let rec = Halts::new(&root, &rd, &halts, &rows).record();
            for (id, t) in rec.latches {
                halts.iter_mut().find(|h| h.id == id).expect("held").latch = Some(t);
            }
            for (id, t) in rec.counted {
                rows.iter_mut().find(|r| r.id == id).expect("held").counted = Some(t);
            }
            let now = Halts::new(&root, &rd, &halts, &rows);
            for (h, w) in want.obj() {
                n += 1;
                let got = now.state(h).map(word);
                let on = now.paused().iter().any(|(i, _)| i == h);
                if got != Some(wanted(w)) || on != matches!(wanted(w).0, "stands" | "latch") {
                    bad += 1;
                    eprintln!("{:?} at {e}: {h}: got {got:?}", l.at("order").strs());
                }
            }
        }
    }
    report("the life of a halt (check_accord_halt.py)", n, bad);
    assert_eq!(bad, 0);
}

/// The word a gathering screen shows: how a lifecycle row's count stands; and the fuse where the charters state none, or differ at a fork.
#[test]
fn a_count_and_a_fuse() {
    let abc = ["a", "b", "c"].map(S::from);
    let g = bundle("b1", &[], &abc, &abc, vec![], 0, None);
    let rd = reader(&["b1".to_string()]);
    let count = |heads: &[&str], voices: &[&str]| {
        let bs = [g.clone()];
        let root: Root<'_, B, NoGrant> = Root::new(&bs, &[], &[]);
        assert_eq!(root.halt_fuse_secs(&rd), HALT_FUSE_SECS);
        let l = LifecycleRow {
            id: "l".to_string(),
            kind: Lifecycle::Active,
            halt: "h".into(),
            heads: heads.iter().map(|x| x.to_string()).collect(),
            voices: voices.iter().map(|x| x.to_string()).collect(),
            counted: None,
        };
        Halts::new(&root, &rd, &[], &[]).count(&l)
    };
    assert_eq!(count(&["b1"], &["a", "b"]), Count::Counted);
    assert_eq!(count(&["b1"], &["a", "a"]), Count::Short);
    assert_eq!(count(&["b1"], &["a", "x"]), Count::Short);
    assert_eq!(count(&["b9"], &["a", "b"]), Count::Waits);
    assert_eq!(count(&[], &["a", "b"]), Count::Replaced);
    // siblings with two fuses: the longer
    let r = bundle(
        "r",
        &["b1".into()],
        &["a", "bx", "c"].map(S::from),
        &["b", "c"].map(S::from),
        vec![("b".into(), "bx".into())],
        1,
        Some(2),
    );
    let s = bundle("s", &["b1".into()], &abc, &["a", "c"].map(S::from), vec![], 1, Some(5));
    let bs = [g, r, s];
    let root: Root<'_, B, NoGrant> = Root::new(&bs, &[], &[]);
    let rd = reader(&["r".to_string(), "s".to_string()]);
    assert_eq!(root.halt_fuse_secs(&rd), 5);
    let halts = [HeldHalt::new("h".to_string(), "bx".to_string())];
    assert_eq!(
        Halts::new(&root, &rd, &halts, &[]).record().latches,
        vec![("h".to_string(), Latch { elapsed: 0, fuse: 5 })]
    );
    // a reader that anchors no bundle held: the halt waits, and is not lost
    let none = Reader { anchor: Some("zz".to_string()), thumbs: None, acks: vec![], after: None };
    assert_eq!(Halts::new(&root, &none, &halts, &[]).state(&"h".into()), Some(HaltState::Waits));
}

fn invocations(rows: &J) -> Vec<Invocation<S, S, S>> {
    rows.obj()
        .iter()
        .map(|(id, a)| {
            let a = a.arr();
            Invocation {
                id: id.clone(),
                kind: match a[0].s() {
                    "notify" => InvocationKind::Notify,
                    "drill" => InvocationKind::Drill,
                    "constitutional" => InvocationKind::Constitutional,
                    x => panic!("a kind {x}"),
                },
                signer: a[1].s().into(),
                invocation_id: a[2].s().into(),
                nonce: a[3].s().into(),
                valid_until: a[4].i() as u64,
                asserted_at: a[5].i() as u64,
            }
        })
        .collect()
}

/// H12 and H13 (`check_accord_halt.py`): a second notify or drill row, and the holders of the bundles in force with no drill.
#[test]
fn the_notify_and_the_drill() {
    let fx = fixture("accord_halt.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("replays").arr() {
        // the answer is the same in every order the rows are held in: as listed, reversed, and with each row first in turn
        let rows = invocations(c.at("rows"));
        let mut orders = vec![rows.clone(), rows.iter().rev().cloned().collect()];
        for i in 1..rows.len() {
            orders.push(rows.iter().cycle().skip(i).take(rows.len()).cloned().collect());
        }
        for o in orders {
            n += 1;
            let got: Vec<S> = replayed(&o).into_iter().collect();
            if got != c.at("want").strs() {
                bad += 1;
                eprintln!("{}: got {got:?}", c.at("name").s());
            }
        }
    }
    for c in fx.at("owed").arr() {
        n += 1;
        let bs = bundles(c.at("bundles"), 3);
        let root: Root<'_, B, NoGrant> = Root::new(&bs, &[], &[]);
        let rd = reader(&c.at("tips").strs());
        let got = Halts::new(&root, &rd, &[], &[]).drill_less(&invocations(c.at("rows")));
        if got != c.at("want").strs() {
            bad += 1;
            eprintln!("{}: got {got:?}", c.at("name").s());
        }
    }
    report("the notify and the drill (check_accord_halt.py)", n, bad);
    assert_eq!(bad, 0);
}

// ---- CIRISVerify's latch sequences ---------------------------------------------------------------------------------------------------------------
// A step is `apply` (a row of the v2 file, by case id, at a reading of the node's monotonic clock in ms; Verify's outcome: paused, confirmed, resumed
// or unchanged) or `check` (a later reading: whether the agents are paused, and in v3 which halts stand). The kernel reads no clock and no order, so
// this test is the host: it keeps the elapsed seconds of each latch (whole seconds, rounded down, from the reading of the latch), presents each row
// once, stores what `record` says, and takes Verify's outcome word from the state of the halt the row names before and after.

/// The steps of v2's latch sequences whose filed answers are the earlier rule's (CC 4.2.1.1 at rc25: each halt latches by itself; a held resumption
/// keeps its halt from latching whatever `valid_until` says). The same seven Verify's own replay records: `(sequence, step, the answer now)`.
const MOVED: [(&str, usize, &str); 7] = [
    ("second_halt_does_not_reset_fuse", 1, "paused"),
    ("second_halt_does_not_reset_fuse", 2, "true"),
    ("resumption_held_then_halt_at_valid_until", 1, "unchanged"),
    ("resumption_held_then_halt_at_valid_until", 2, "false"),
    ("resumption_held_then_halt_within_valid_until", 1, "unchanged"),
    ("resumption_held_then_halt_within_valid_until", 2, "false"),
    ("resumption_held_then_halt_within_valid_until", 3, "unchanged"),
];

/// The fuse of Verify's rosters (`halt_fuse_secs`), in seconds.
const FUSE: u64 = 3600;

fn vendored(name: &str) -> J {
    let path = format!("{}/tests/vectors/{}", env!("CARGO_MANIFEST_DIR"), name);
    parse(&std::fs::read_to_string(&path).unwrap_or_else(|e| panic!("{path}: {e}")))
}

/// Verify's key seeds, as the names this test gives the keys: A1, B1, C1 of the genesis roster, and A1's rotated key.
fn vkey(seed: i64) -> S {
    match seed {
        1 => "A1",
        2 => "B1",
        3 => "C1",
        11 => "A1r",
        x => panic!("a key seed {x}"),
    }
    .to_string()
}

/// A row of the v2 file by case id, from its invocations or its lifecycles.
fn vrow<'a>(v2: &'a J, case: &str) -> &'a J {
    ["invocations", "lifecycles"]
        .iter()
        .flat_map(|sec| v2.at(sec).arr().iter())
        .find(|c| c.at("id").s() == case)
        .unwrap_or_else(|| panic!("no row {case}"))
}

/// A row id as Verify writes it in a stored latch, a list of 32 bytes, as hex.
fn hex_of(bytes: &J) -> String {
    bytes.arr().iter().map(|b| format!("{:02x}", b.i())).collect()
}

struct Node<'a> {
    v2: &'a J,
    bs: Vec<B>,
    tips: Vec<S>,
    halts: Vec<HeldHalt<S, S>>,
    rows: Vec<LifecycleRow<S, S>>,
    /// the reading of the clock, in ms, at which each latched halt latched
    latched_at: BTreeMap<S, u64>,
    now: u64,
    /// steps that present no row to the kernel (a notify, a drill)
    unread: usize,
}

impl<'a> Node<'a> {
    /// One bundle, or (`fork`) two siblings in force, one of which rotates A1 to A1r: a halt under A1r's key is a holder's only where a bundle in force
    /// seats that key. Verify reads each row under its own roster, so the sequence that applies a halt of the rotated key needs both.
    fn new(v2: &'a J, fork: bool) -> Self {
        let abc = ["A1", "B1", "C1"].map(S::from);
        let mut bs = vec![bundle("b1", &[], &abc, &abc, vec![], 0, Some(FUSE))];
        let mut tips = vec!["b1".to_string()];
        if fork {
            let ac = ["A1", "C1"].map(S::from);
            bs.push(bundle(
                "r",
                &["b1".into()],
                &["A1r", "B1", "C1"].map(S::from),
                &ac,
                vec![("A1".into(), "A1r".into())],
                1,
                Some(FUSE),
            ));
            bs.push(bundle("s", &["b1".into()], &abc, &ac, vec![], 1, Some(FUSE)));
            tips = vec!["r".to_string(), "s".to_string()];
        }
        Node { v2, bs, tips, halts: Vec::new(), rows: Vec::new(), latched_at: BTreeMap::new(), now: 0, unread: 0 }
    }

    fn with<T>(&self, f: impl FnOnce(&Halts<'_, '_, B, NoGrant>) -> T) -> T {
        let root: Root<'_, B, NoGrant> = Root::new(&self.bs, &[], &[]);
        let rd = reader(&self.tips);
        f(&Halts::new(&root, &rd, &self.halts, &self.rows))
    }

    /// The elapsed seconds of every latched halt at the reading `ms`.
    fn advance(&mut self, ms: u64) {
        self.now = ms;
        for h in &mut self.halts {
            if let (Some(l), Some(t)) = (h.latch.as_mut(), self.latched_at.get(&h.id)) {
                l.elapsed = ms.saturating_sub(*t) / 1000;
            }
        }
    }

    /// Store what the kernel says to write down.
    fn record(&mut self) -> Record<S> {
        let rec = self.with(|h| h.record());
        for (id, t) in &rec.latches {
            self.halts.iter_mut().find(|h| h.id == *id).expect("held").latch = Some(*t);
            self.latched_at.insert(id.clone(), self.now);
        }
        for (id, t) in &rec.counted {
            self.rows.iter_mut().find(|r| r.id == *id).expect("held").counted = Some(*t);
        }
        rec
    }

    /// The stored latch a sequence starts from (`start_latch`).
    fn start(&mut self, st: &J) {
        if let Some(h) = st.get("halt").filter(|h| !h.is_null()) {
            assert!(!h.at("confirmed").b(), "a stored confirmed latch is not replayed here");
            let at = st.at("checkpoint").at("monotonic_ms").i() as u64;
            let (elapsed_ms, row) = (h.at("elapsed_ms").i() as u64, hex_of(h.at("halt_row")));
            let case = self.case_of_halt(&row);
            let signer = vkey(vrow(self.v2, &case).at("statement").at("key_seed").i());
            let mut held = HeldHalt::new(case.clone(), signer);
            held.latch = Some(Latch { elapsed: elapsed_ms / 1000, fuse: FUSE });
            self.halts.push(held);
            self.latched_at.insert(case, at.saturating_sub(elapsed_ms));
        }
        for row in st.get("held_resumptions").map_or(&[][..], |x| x.arr()) {
            // Verify stores the id of the halt a counted resumption names; the kernel is handed the resumption, counted at 0
            let halt = self.case_of_halt(&hex_of(row));
            let case = self
                .v2
                .at("lifecycles")
                .arr()
                .iter()
                .find(|c| c.at("expect").s() == "valid" && c.at("kind").s() == "active" && c.at("halt").s() == halt)
                .map(|c| c.at("id").s().to_string())
                .expect("a valid resumption of that halt");
            let mut l = self.life_row(&case);
            l.counted = Some(0);
            self.rows.push(l);
        }
    }

    fn case_of_halt(&self, row_id_hex: &str) -> S {
        self.v2
            .at("invocations")
            .arr()
            .iter()
            .find(|c| c.at("row_id_hex").s() == row_id_hex)
            .map(|c| c.at("id").s().to_string())
            .expect("a halt row of that id")
    }

    fn life_row(&self, case: &str) -> LifecycleRow<S, S> {
        let c = vrow(self.v2, case);
        let voices = c
            .at("counted")
            .arr()
            .iter()
            .map(|i| vkey(c.at("statements").arr()[i.i() as usize].at("key_seed").i()))
            .collect();
        LifecycleRow {
            id: case.to_string(),
            kind: kind(c.at("kind").s()),
            halt: c.at("halt").s().to_string(),
            heads: self.tips.clone(),
            voices,
            counted: None,
        }
    }

    /// Present a row, as Verify's `apply_forward` does; the answer is Verify's word for what it did.
    fn apply(&mut self, case: &str, ms: u64) -> &'static str {
        self.advance(ms);
        let c = vrow(self.v2, case);
        match c.at("kind").s() {
            // the kernel is handed no notify and no drill: they pause nothing (H11), so there is nothing to ask
            "notify" | "drill" => {
                self.unread += 1;
                "unchanged"
            }
            "constitutional" => {
                if self.halts.iter().any(|h| h.id == case) {
                    return "unchanged";
                }
                let signer = vkey(c.at("statement").at("key_seed").i());
                self.halts.push(HeldHalt::new(case.to_string(), signer));
                let rec = self.record();
                if rec.latches.iter().any(|(i, _)| i == case) {
                    "paused"
                } else {
                    "unchanged"
                }
            }
            _ => {
                if self.rows.iter().any(|l| l.id == case) {
                    return "unchanged";
                }
                let l = self.life_row(case);
                let before = self.with(|h| h.state(&l.halt));
                let kind = l.kind;
                self.rows.push(l);
                let rec = self.record();
                let counted = rec.counted.iter().any(|(i, _)| i == case);
                match (counted, kind, before) {
                    (true, Lifecycle::Active, Some(s)) if s.pauses() => "resumed",
                    (true, Lifecycle::Confirmed, Some(HaltState::Stands(Some(_)))) => "confirmed",
                    _ => "unchanged",
                }
            }
        }
    }

    /// Whether the agents are paused at the reading `ms`, and the halts that stand, sorted.
    fn check(&mut self, ms: u64) -> (bool, Vec<S>) {
        self.advance(ms);
        let mut on: Vec<S> = self.with(|h| h.paused()).into_iter().map(|(i, _)| i).collect();
        on.sort();
        (!on.is_empty(), on)
    }
}

/// CIRISVerify's latch sequences: the 13 of its v2 file and the 17 of its v3 file, each driven through `Halts` step by step.
#[test]
fn verifys_latch_sequences() {
    let v2 = vendored("verify_accord_halt_v2.json");
    let v3 = vendored("verify_accord_halt_latch_v3.json");
    assert_eq!(v3.at("rows").s(), "accord_halt_v2.json");
    assert_eq!(v3.at("halt_fuse_secs").i() as u64, FUSE);
    assert_eq!(v2.at("rosters").at("genesis").at("halt_fuse_secs").i() as u64, FUSE);
    assert_eq!(v2.at("latch").arr().len(), 13);
    assert_eq!(v3.at("latch").arr().len(), 17);
    let (mut n, mut bad, mut unread) = (0, 0, 0);
    for (file, seqs) in [("v2", v2.at("latch")), ("v3", v3.at("latch"))] {
        for seq in seqs.arr() {
            let sid = seq.at("id").s();
            let fork =
                seq.at("steps").arr().iter().any(|s| s.get("apply").is_some_and(|a| a.s() == "halt_rotated_a1_seated"));
            let mut node = Node::new(&v2, fork);
            if let Some(st) = seq.get("start_latch") {
                node.start(st);
            }
            for (k, step) in seq.at("steps").arr().iter().enumerate() {
                n += 1;
                let moved = MOVED.iter().find(|(s, i, _)| file == "v2" && *s == sid && *i == k).map(|m| m.2);
                if let Some(case) = step.get("apply") {
                    let got = node.apply(case.s(), step.at("at_ms").i() as u64);
                    let want = moved.unwrap_or_else(|| step.at("outcome").s());
                    if got != want {
                        bad += 1;
                        eprintln!("{file} {sid} step {k}: {} gave {got}, wanted {want}", case.s());
                    }
                } else {
                    let ms = step.at("check").i() as u64;
                    let (on, standing) = node.check(ms);
                    let want = moved.map_or_else(|| step.at("paused").b(), |m| m == "true");
                    if on != want {
                        bad += 1;
                        eprintln!("{file} {sid} step {k}: at {ms} paused {on}, wanted {want}");
                    }
                    if let Some(w) = step.get("standing") {
                        let mut w = w.strs();
                        w.sort();
                        if standing != w {
                            bad += 1;
                            eprintln!("{file} {sid} step {k}: at {ms} standing {standing:?}, wanted {w:?}");
                        }
                    }
                }
            }
            unread += node.unread;
        }
    }
    eprintln!("{unread} steps present a notify or a drill, which the kernel is not handed");
    report("Verify's latch sequences (verify_accord_halt_v2.json, verify_accord_halt_latch_v3.json)", n, bad);
    assert_eq!(bad, 0);
}
