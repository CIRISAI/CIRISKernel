//! The life of a halt (`ciris_kernel::accord_halt`), held to `models/causal_kernel/check_accord_halt.py` (fixture `accord_halt.json`): its cases, and a
//! node that admits six events in every order and records what the kernel tells it after each.

mod common;
use ciris_kernel::accord_halt::{Count, HaltState, Halts, HeldHalt, Latch, Lifecycle, LifecycleRow};
use ciris_kernel::root::{Reader, Root, RootBundle, RootGrant, HALT_FUSE_SECS};
use common::{fixture, report, J};

type S = String;

#[derive(Clone)]
struct B {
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
struct NoGrant;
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
fn bundles(j: &J, fuse: u64) -> Vec<B> {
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

fn reader(tips: &[S]) -> Reader<S, S> {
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

/// Verify's latch sequences (CIRISVerify v27.4.0, tests/vectors/accord_halt): the 17 of v3 as released, byte for byte, and the 13 of v2, three of which v3
/// replaced. The node here keeps what the kernel tells it to record and hands in whole seconds since the latch, rounded down.
#[test]
fn verifys_latch_sequences() {
    // what v3 changed: a second halt latches by itself; a resumption held before its halt stops it whenever the halt comes
    const MOVED: [&str; 3] = [
        "second_halt_does_not_reset_fuse",
        "resumption_held_then_halt_at_valid_until",
        "resumption_held_then_halt_within_valid_until",
    ];
    let read = |f: &str| {
        let p = format!("{}/tests/vectors/verify_{f}", env!("CARGO_MANIFEST_DIR"));
        common::parse(&std::fs::read_to_string(&p).unwrap_or_else(|e| panic!("{p}: {e}")))
    };
    let abc = ["a", "b", "c"].map(S::from);
    let (mut n, mut bad) = (0, 0);
    let mut moved: Vec<S> = Vec::new();
    for f in ["accord_halt_latch_v2.json", "accord_halt_latch_v3.json"] {
        let fx = read(f);
        let fuse = fx.at("halt_fuse_secs").i() as u64;
        for q in fx.at("latch").arr() {
            let id = q.at("id").s();
            let mut bs = vec![bundle("g", &[], &abc, &abc, vec![], 0, Some(fuse))];
            let rd = Reader { anchor: Some("g".to_string()), thumbs: None, acks: vec![], after: None };
            let mut halts: Vec<HeldHalt<S, S>> = Vec::new();
            let mut rows: Vec<LifecycleRow<S, S>> = Vec::new();
            // the clock reading at which each halt was latched, each statement counted
            let mut since: std::collections::BTreeMap<S, i64> = Default::default();
            let row = |i: &str| LifecycleRow {
                id: i.to_string(),
                kind: if i == "active_b1_c1" { Lifecycle::Active } else { Lifecycle::Confirmed },
                halt: "halt_constitutional_a1".to_string(),
                heads: vec!["g".into()],
                voices: if i == "active_b1_c1" { vec!["b".into(), "c".into()] } else { vec!["a".into(), "b".into()] },
                counted: None,
            };
            let start = q.get("start_latch");
            if let Some(h) = start.and_then(|s| s.get("halt")).filter(|h| !h.is_null()) {
                let at = start.expect("read").at("checkpoint").at("monotonic_ms").i();
                let k = "halt_constitutional_a1".to_string();
                let elapsed = h.at("elapsed_ms").i();
                since.insert(k.clone(), at - elapsed);
                halts.push(HeldHalt {
                    latch: Some(Latch { elapsed: elapsed as u64 / 1000, fuse }),
                    ..HeldHalt::new(k, "a".into())
                });
            }
            if start.and_then(|s| s.get("held_resumptions")).is_some_and(|r| !r.arr().is_empty()) {
                rows.push(row("active_b1_c1"));
            }
            for s in q.at("steps").arr() {
                let now = s.get("at_ms").or_else(|| s.get("check")).expect("a clock reading").i();
                let secs = |t: &i64| ((now - t) / 1000) as u64;
                for h in halts.iter_mut() {
                    if let Some(l) = h.latch.as_mut() {
                        l.elapsed = secs(&since[&h.id]);
                    }
                }
                for r in rows.iter_mut().filter(|r| r.counted.is_some()) {
                    r.counted = Some(secs(&since[&r.id]));
                }
                if let Some(a) = s.get("apply") {
                    match a.s() {
                        i @ ("halt_constitutional_a1" | "halt_constitutional_b1" | "halt_rotated_a1_seated") => {
                            let by = match i {
                                "halt_constitutional_a1" => "a",
                                "halt_constitutional_b1" => "b",
                                _ => "ar",
                            };
                            if !halts.iter().any(|h| h.id == i) {
                                halts.push(HeldHalt::new(i.to_string(), by.into()));
                            }
                            if by == "ar" && bs.len() == 1 {
                                let after = ["ar", "b", "c"].map(S::from);
                                bs.push(bundle(
                                    "g2",
                                    &["g".into()],
                                    &after,
                                    &["b".into(), "c".into()],
                                    vec![("a".into(), "ar".into())],
                                    1,
                                    Some(fuse),
                                ));
                            }
                        }
                        i @ ("active_b1_c1" | "confirmed_a1_b1") => {
                            if !rows.iter().any(|r| r.id == i) {
                                rows.push(row(i));
                            }
                        }
                        // a notify and a drill halt nothing: a host does not present them
                        "notify_b1" | "drill_c1" => {}
                        x => panic!("a row {x}"),
                    }
                }
                let root: Root<'_, B, NoGrant> = Root::new(&bs, &[], &[]);
                let rec = Halts::new(&root, &rd, &halts, &rows).record();
                for (i, l) in rec.latches {
                    since.insert(i.clone(), now);
                    halts.iter_mut().find(|h| h.id == i).expect("held").latch = Some(l);
                }
                for (i, l) in rec.counted {
                    since.insert(i.clone(), now - l as i64 * 1000);
                    rows.iter_mut().find(|r| r.id == i).expect("held").counted = Some(l);
                }
                let Some(want) = s.get("paused") else { continue };
                let mut on: Vec<S> =
                    Halts::new(&root, &rd, &halts, &rows).paused().into_iter().map(|(i, _)| i.clone()).collect();
                on.sort();
                let same = want.b() != on.is_empty()
                    && s.get("standing").is_none_or(|w| w.str_set().into_iter().eq(on.iter().cloned()));
                n += 1;
                if !same && f.contains("v2") && MOVED.contains(&id) {
                    moved.push(id.to_string());
                } else if !same {
                    bad += 1;
                    eprintln!("{f} {id} at {now}: got {on:?}, want {want:?}");
                }
            }
        }
    }
    moved.dedup();
    eprintln!("moved by v3: {moved:?}");
    report("Verify's latch sequences (v2 and v3)", n, bad);
    assert_eq!(bad, 0);
    assert_eq!(moved.len(), MOVED.len(), "v2 sequences that v3 replaced: {moved:?}");
}
