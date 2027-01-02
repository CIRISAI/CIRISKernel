//! The age band and what reads it (`ciris_kernel::age`), held to `models/causal_kernel/check_age.py` (fixture `age.json`): each case as a scene, its
//! questions asked of the crate and answered as the model answers. Then the owner of issue #105 through the seat reading, and the rule that must stay true:
//! no count and no lock reads an age entry.

use crate::common::{fixture, report, rows_with_refs, DictCut, J};
use ciris_kernel::age::*;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::public_rooms::{Reading, Seat};
use ciris_kernel::seat::{SeatRow, Seats};
use std::collections::{BTreeMap, BTreeSet};

type S = String;
/// The guardians standing as a co-signature was signed: the ward, those live, and who each binding knew of.
type AsSigned = (S, BTreeSet<S>, BTreeMap<S, Vec<S>>);
const MAX: u64 = u64::MAX;

/// What a scene's node states: the keys that hold `assure:age`, whose person a key is, and the persons a guardian's binding stands over.
#[derive(Clone)]
struct Node {
    assessors: BTreeSet<S>,
    persons: BTreeMap<S, S>,
    wards: BTreeSet<S>,
}

impl Facts<S> for Node {
    fn is_assessor(&self, k: &S) -> bool {
        self.assessors.contains(k)
    }
    fn person_of(&self, k: &S) -> S {
        self.persons.get(k).cloned().unwrap_or_else(|| k.clone())
    }
    fn ward_stands(&self, p: &S) -> bool {
        self.wards.contains(p)
    }
}

/// What a scene holds, read from the fixture.
struct Scene {
    entries: Vec<Entry<S, S>>,
    withdrawals: Vec<Withdrawal<S, S>>,
    bindings: Vec<Binding<S, S>>,
    live: BTreeMap<S, BTreeSet<S>>,
    attests: Vec<Attest<S>>,
    /// Each co-signature with the view of the guardians standing as it was signed.
    cosigns: Vec<(Cosign<S, S>, Option<AsSigned>)>,
    kernel_owner: BTreeMap<S, bool>,
    node: Node,
}

fn scene(c: &J, assessors: &BTreeSet<S>) -> Scene {
    let entries = c
        .at("entries")
        .arr()
        .iter()
        .filter_map(|e| {
            let e = e.arr();
            // a level or a band the row does not state well is no entry (the model's `_counts`)
            Some(Entry {
                id: e[0].s().into(),
                signer: e[1].s().into(),
                subject: e[2].s().into(),
                level: Level::parse(e[3].s())?,
                band: Band::parse(e[4].s())?,
                at: e[5].i() as u64,
            })
        })
        .collect();
    let withdrawals = c
        .at("withdrawals")
        .arr()
        .iter()
        .map(|w| {
            let w = w.arr();
            Withdrawal { target: w[0].s().into(), signer: w[1].s().into(), at: w[2].i() as u64, recant: w[3].b() }
        })
        .collect();
    let bindings: Vec<Binding<S, S>> = c
        .at("bindings")
        .arr()
        .iter()
        .map(|b| Binding {
            id: b.at("id").s().into(),
            guardian: b.at("guardian").s().into(),
            ward: b.at("ward").s().into(),
            ward_says: b.at("ward_says").b(),
            adult_says: b.at("adult_says").b(),
            yes: b.at("yes").strs(),
            supersedes: b.at("supersedes").opt_s(),
            knew: b.at("knew").strs(),
        })
        .collect();
    let live: BTreeMap<S, BTreeSet<S>> =
        c.at("live").obj().iter().map(|(w, g)| (w.clone(), g.strs().into_iter().collect())).collect();
    let attests = c
        .at("attests")
        .arr()
        .iter()
        .map(|a| Attest {
            signer: a.at("signer").s().into(),
            ward: a.at("ward").s().into(),
            named: a.at("named").s().into(),
            displaced: a.at("displaced").s().into(),
            refuses: a.at("refuses").b(),
            withdrawn: a.at("withdrawn").b(),
        })
        .collect();
    let cosigns = c
        .at("cosigns")
        .arr()
        .iter()
        .map(|x| {
            let view = x.at("as_signed");
            let view = (!view.is_null()).then(|| {
                (
                    view.at("ward").s().to_string(),
                    view.at("live").strs().into_iter().collect::<BTreeSet<S>>(),
                    view.at("knew").obj().iter().map(|(b, g)| (b.clone(), g.strs())).collect::<BTreeMap<S, Vec<S>>>(),
                )
            });
            (
                Cosign { signer: x.at("signer").s().into(), act: x.at("act").s().into(), under: x.at("under").opt_s() },
                view,
            )
        })
        .collect();
    let kernel_owner = c.at("kernel_owner").obj().iter().map(|(k, v)| (k.clone(), v.b())).collect();
    let persons = c.at("persons").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    // a guardian's binding stands over a ward: the crate's own reading of the statements and the live owner-bindings
    let wards = live.iter().filter(|(w, l)| binding_stands(&bindings, l, w)).map(|(w, _)| w.clone()).collect();
    Scene {
        entries,
        withdrawals,
        bindings,
        live,
        attests,
        cosigns,
        kernel_owner,
        node: Node { assessors: assessors.clone(), persons, wards },
    }
}

/// What a question is answered: a yes or no, a word, or a list of keys.
#[derive(Debug, PartialEq)]
enum Got {
    B(bool),
    W(String),
    L(Vec<String>),
}

fn want_of(j: &J) -> Got {
    match j {
        J::Bool(b) => Got::B(*b),
        J::Str(s) => Got::W(s.clone()),
        J::Arr(v) => Got::L(v.iter().map(|x| x.s().to_string()).collect()),
        x => panic!("a want {x:?}"),
    }
}

fn word(b: Option<Band>) -> Got {
    Got::W(b.map_or("none", Band::as_str).into())
}

/// The band a court order's table reads: on the ward's own node (`band` absent) the reading of the ward's own band; else the band the node is given.
fn table(sc: &Scene, kw: &J, ward: &S) -> Band {
    let h = Held { entries: &sc.entries, withdrawals: &sc.withdrawals };
    match kw.get("band").map(|b| b.s()) {
        None | Some("own") => reading(band_of(&h, &sc.node, ward, MAX)),
        Some(b) => Band::parse(b).expect("a band"),
    }
}

fn guardians(sc: &Scene, ward: &S, tb: Band) -> Vec<S> {
    let empty = BTreeSet::new();
    guardians_of(&sc.bindings, sc.live.get(ward).unwrap_or(&empty), ward, &sc.attests, tb)
}

fn ask(sc: &Scene, a: &J) -> Got {
    let (args, kw) = (a.at("args").arr(), a.at("kw"));
    let s = |i: usize| -> S { args[i].s().to_string() };
    let empty = BTreeSet::new();
    let mut node = sc.node.clone();
    for k in kw.get("extra").map(|e| e.strs()).unwrap_or_default() {
        node.assessors.insert(k);
    }
    let h = Held { entries: &sc.entries, withdrawals: &sc.withdrawals };
    let f: &dyn Facts<S> = &node;
    let ok = |r: Result<(), Refusal>| Got::B(r.is_ok());
    match a.at("fn").s() {
        "band_of" => word(band_of(&h, f, &s(0), kw.get("t").map_or(MAX, |t| t.i() as u64))),
        "reading_of" => Got::W(reading(band_of(&h, f, &s(0), MAX)).as_str().into()),
        "placed_minor" => Got::B(placed_minor(&h, f, &s(0))),
        "assured_level" => Got::W(assured_level(&h, f, &s(0)).map_or("none", Level::as_str).into()),
        // the kernel's reading of an owner reads no age entry: the scene states it, and the crate has nothing to add on any other node
        "owner_qualifies" => Got::B(sc.kernel_owner[&s(0)]),
        "owner_qualifies_own" => {
            let o = s(0);
            ok(owner_qualifies_own(sc.kernel_owner[&o], placed_minor(&h, f, &f.person_of(&o))))
        }
        "announce_ok" => Got::B(announce_ok(&h, f, &args[0].strs())),
        "must_withdraw" => Got::B(must_withdraw(&h, f, &args[0].strs(), args[1].b())),
        "guardian_admitted" => ok(guardian_admitted(&sc.bindings, &s(0), &s(1))),
        "guardian_states_adult" => Got::B(guardian_states_adult(&h, f, &s(0), kw.get("hi").is_some_and(|x| x.b()))),
        "guardians_of" => Got::L(guardians(sc, &s(0), table(sc, kw, &s(0)))),
        "guardianship_counts" => Got::B(guardianship_counts(&h, f, &s(0))),
        "guardian_required" => Got::B(guardian_required(&h, f, &s(0))),
        "may_operate" => {
            let w = s(0);
            Got::B(may_operate(&h, f, &w, &guardians(sc, &w, table(sc, kw, &w))))
        }
        "contested" => {
            let w = s(0);
            Got::B(contested(sc.live.get(&w).unwrap_or(&empty), &w, &sc.attests, table(sc, kw, &w)))
        }
        "power_admitted" => {
            let w = s(0);
            let tb = table(sc, kw, &w);
            let c = contested(sc.live.get(&w).unwrap_or(&empty), &w, &sc.attests, tb);
            ok(power_admitted(&guardians(sc, &w, tb), c, &s(1)))
        }
        "cosigned" => {
            let (act, w) = (s(0), s(1));
            let tb = table(sc, kw, &w);
            let gs = guardians(sc, &w, tb);
            let contest = contested(sc.live.get(&w).unwrap_or(&empty), &w, &sc.attests, tb);
            let cs: Vec<Cosign<S, S>> = sc.cosigns.iter().map(|(c, _)| c.clone()).collect();
            // the guardians standing as a row signed it: the host's seat reading cut at that row, read by the crate's own `guardians_of`
            let standing = |c: &Cosign<S, S>| -> Vec<S> {
                let (_, view) = sc
                    .cosigns
                    .iter()
                    .find(|(x, _)| x.signer == c.signer && x.act == c.act && x.under == c.under)
                    .expect("a co-signature");
                let Some((ward, live, knew)) = view else { return Vec::new() };
                let bs: Vec<Binding<S, S>> = sc
                    .bindings
                    .iter()
                    .map(|b| Binding { knew: knew.get(&b.id).cloned().unwrap_or_default(), ..b.clone() })
                    .collect();
                guardians_of(&bs, live, ward, &sc.attests, tb)
            };
            let signers = cosigners(&sc.bindings, &w, &act, &cs, &standing);
            let reading = reading(band_of(&h, f, &w, MAX));
            ok(cosigned(
                if kw.get("band").is_some() { tb } else { reading },
                &gs,
                contest,
                &signers,
                kw.get("widening").is_some_and(|x| x.b()),
            ))
        }
        "protective_ok" => {
            let w = s(0);
            ok(protective_ok(&guardians(sc, &w, table(sc, kw, &w)), &s(1)))
        }
        "public_seat_ok" => ok(public_seat_ok(&h, f, &s(0))),
        // a public room's seat: the band as the person's own node reads it. The answer is a report, not a refusal of a row
        "public_seat" => Got::W(match public_seat(Reading::Anyone, &h, f, &s(0)) {
            Seat::Open => "seat".into(),
            Seat::BandNotAdult => Seat::BandNotAdult.token().expect("a token").into(),
        }),
        "public_speech_ok" => {
            let m = s(0);
            ok(public_speech_ok(&guardians(sc, &m, table(sc, kw, &m)), &s(1)))
        }
        "served_row_ok" => {
            let row = &args[0];
            let names = row.get("names_keys").map(|n| n.strs()).unwrap_or_default();
            let signer = row.get("signer").and_then(|x| x.opt_s()).unwrap_or_default();
            Got::B(served_row_ok(&signer, &names, row.get("band").is_some(), &s(1)))
        }
        "gate_open" => {
            let class = match s(1).as_str() {
                "general" => Class::General,
                "adult" => Class::Adult,
                _ => Class::Unknown,
            };
            ok(gate_open(
                &h,
                f,
                &s(0),
                class,
                Level::parse(kw.get("required").map_or("provider", |r| r.s())).expect("a level"),
            ))
        }
        "bars_duty_seat" => Got::B(bars_duty_seat(&h, f, &s(0))),
        "acceptance_takes_seat" => {
            let how = match s(1).as_str() {
                "conferral" => Seating::Conferral,
                "election" => Seating::Election,
                "founding" => Seating::Founding,
                _ => Seating::Other,
            };
            ok(acceptance_takes_seat(how, matches!(args[0].get("adult_stated"), Some(J::Bool(true)))))
        }
        x => panic!("a question {x}"),
    }
}

#[test]
fn the_age_band_and_what_reads_it() {
    let fx = fixture("age.json");
    let assessors: BTreeSet<S> = fx.at("assessors").strs().into_iter().collect();
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let sc = scene(c, &assessors);
        n += 1;
        let mut wrong = false;
        for a in c.at("asks").arr() {
            let (got, want) = (ask(&sc, a), want_of(a.at("want")));
            if got != want {
                wrong = true;
                eprintln!("{}: {} {:?} got {got:?}, want {want:?}", c.at("name").s(), a.at("fn").s(), a.at("args"));
            }
        }
        bad += wrong as usize;
    }
    report("the age band and what reads it (check_age.py)", n, bad);
    assert_eq!(bad, 0);
}

/// A room read by its roster asks nothing of the band at its seat (the seat rules are the seat module's): a person with no entry takes the seat there, and
/// the same person is reported `public_seat_band_not_adult` in a public room. The report is no refusal of a row: it is a token for the person's own surface.
#[test]
fn a_room_read_by_its_roster_asks_no_band() {
    let entries: Vec<Entry<S, S>> = Vec::new();
    let withdrawals: Vec<Withdrawal<S, S>> = Vec::new();
    let h = Held { entries: &entries, withdrawals: &withdrawals };
    let node = Node { assessors: BTreeSet::new(), persons: BTreeMap::new(), wards: BTreeSet::new() };
    let own = "t".to_string();
    assert_eq!(public_seat(Reading::Roster, &h, &node, &own), Seat::Open);
    assert_eq!(public_seat(Reading::Anyone, &h, &node, &own), Seat::BandNotAdult);
    assert_eq!(Seat::BandNotAdult.token(), Some("public_seat_band_not_adult"));
    assert_eq!(Seat::Open.token(), None);
}

/// The refusals have a token each, and no two share one.
#[test]
fn every_refusal_has_its_own_token() {
    use Refusal::*;
    let all = [
        OwnerInMinorBand,
        GuardianAdultUnstated,
        WardStatementMissing,
        StandingGuardianUnstated,
        NoAdultOnRecord,
        GateClosed,
        CosignMissing,
        WideningNeedsAll,
        WideningInContest,
        NotAGuardian,
        AcceptanceAdultUnstated,
    ];
    let tokens: BTreeSet<&str> = all.iter().map(|r| r.as_str()).collect();
    assert_eq!(tokens.len(), all.len());
    assert!(tokens.iter().all(|t| !t.is_empty() && t.chars().all(|c| c.is_ascii_lowercase() || c == '_')));
    // a band and a level name themselves back; the coarse token reads as under 13
    for b in [Band::Under13, Band::B13to15, Band::B16to17, Band::Adult] {
        assert_eq!(Band::parse(b.as_str()), Some(b));
    }
    assert_eq!(Band::parse("minor"), Some(Band::Under13));
    assert_eq!(Band::parse("teen"), None);
    for l in [Level::SelfDeclared, Level::Provider, Level::Government] {
        assert_eq!(Level::parse(l.as_str()), Some(l));
    }
}

/// Issue #105: an owner a row on record places in a minor band gives no binding. The host states it on the registration row of the owner
/// ([`SeatRow::registrant_in_minor_band`]); the default reads as before.
#[test]
fn an_owner_placed_in_a_minor_band_gives_no_binding() {
    let fx = fixture("owner_lane.json");
    let law = crate::common::law_of(fx.at("law"));
    let case = &fx.at("binding").arr()[0];
    let refs: BTreeMap<String, String> =
        case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let node = case.at("node").s().to_string();
    let mark = |minor: bool| -> Vec<J> {
        case.at("rows")
            .arr()
            .iter()
            .map(|r| match r {
                J::Obj(m) if m.get("scope").is_some_and(|s| s.s() == "registered") => {
                    let mut m = m.clone();
                    m.insert("minor_band".into(), J::Bool(minor));
                    J::Obj(m)
                }
                x => x.clone(),
            })
            .collect()
    };
    let (mut n, mut bad) = (0, 0);
    for (minor, want) in [(false, Some("o1")), (true, None)] {
        let rows = rows_with_refs(&mark(minor), &refs);
        assert_eq!(rows.iter().any(|r| r.registrant_in_minor_band()), minor);
        let c = conclude(kept(&rows, |_| true), |_| true, None);
        let got = Seats::new(&c, &law, &DictCut, None).owner(&node);
        n += 1;
        if got.as_deref() != want {
            bad += 1;
            eprintln!("an owner placed in a minor band ({minor}): got {got:?}, want {want:?}");
        }
    }
    // a row that states nothing reads as before: the default
    let plain = rows_with_refs(case.at("rows").arr(), &refs);
    assert!(plain.iter().all(|r| !r.registrant_in_minor_band()));
    report("an owner a row places in a minor band counts for nothing (issue 105)", n, bad);
    assert_eq!(bad, 0);
}

/// What must stay true (CC 3.2, CC 4.5.13): no count, no lock and no window reads an age entry. Nothing in the crate but this module reads it: no
/// code line of any other source names `age::`, and `seat.rs` states the band only as a fact the host passes (`registrant_in_minor_band`).
#[test]
fn no_count_and_no_lock_reads_an_age_entry() {
    fn walk(dir: &std::path::Path, out: &mut Vec<std::path::PathBuf>) {
        for e in std::fs::read_dir(dir).unwrap() {
            let p = e.unwrap().path();
            if p.is_dir() {
                walk(&p, out);
            } else if p.extension().is_some_and(|x| x == "rs") {
                out.push(p);
            }
        }
    }
    let mut files = Vec::new();
    walk(&std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src"), &mut files);
    assert!(files.len() > 40);
    let mut bad = Vec::new();
    for p in files {
        let name = p.file_name().unwrap().to_string_lossy().to_string();
        if name == "age.rs" {
            continue;
        }
        for (i, line) in std::fs::read_to_string(&p).unwrap().lines().enumerate() {
            let code = line.split("//").next().unwrap_or("");
            // the word `age` at a word boundary, followed by `::`, or the module declared or used by its path
            let word_age = code
                .match_indices("age::")
                .any(|(i, _)| !code[..i].ends_with(|c: char| c.is_alphanumeric() || c == '_'));
            let names_age = word_age
                || code.contains("crate::age")
                || code.contains("ciris_kernel::age")
                || code.trim_end().ends_with("mod age;");
            if names_age && !(name == "lib.rs" && code.trim() == "pub mod age;") {
                bad.push(format!("{}:{}: {}", p.display(), i + 1, line.trim()));
            }
        }
    }
    assert!(bad.is_empty(), "a source reads the age module: {bad:#?}");
}

/// Every reading of a person's band asks the one function: the module states no second copy of a band's order or a level's.
#[test]
fn the_band_order_is_the_ladders() {
    assert!(Band::Under13 < Band::B13to15 && Band::B13to15 < Band::B16to17 && Band::B16to17 < Band::Adult);
    assert!(Level::SelfDeclared < Level::Provider && Level::Provider < Level::Government);
}
