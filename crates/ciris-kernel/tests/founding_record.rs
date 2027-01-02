//! persist's day-one shape for a person (0.5.1, review-48 r120): a genesis key's FIRST `key:record` presented as ONE
//! crate row in both lanes, `KeyEndRow::record()` and its self roster's founding row (an `Offer`, scope `self`, over its
//! own row id, `Conf::Own`, signer and `to` the genesis key). A device added by a counted `identity:occurrence` and then
//! revoked, in the key lane and, separately, in the seat lane. One Concluded, each row by its own lane's rule and the
//! founding record by both; the person readings and the key view read alike, but for `person_at`, which reads no
//! key-lane revocation (stated). And the two conditions: a renewal record presented as a founding offer is the same
//! genesis head as the first record (0.8.1); no `registered` offer is needed for a key's
//! seat-lane revocation to read.

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::key_end::{conclude_rule_with_seat, KeyReading, KeyView};
use ciris_kernel::layers::{conclude, kept, Concluded, Past};
use ciris_kernel::seat::{person_at, person_keys, seat_rule, Obj, Persons, SeatLaw};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

struct KeyCut<'k> {
    kv: Option<&'k dyn KeyView<String, String>>,
}

impl CutSpec<TRow> for KeyCut<'_> {
    type Slot = J;
    type Say = J;
    common::elect_hooks!();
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
    fn key_view(&self) -> Option<&dyn KeyView<String, String>> {
        self.kv
    }
}

const HG: &str = "1111111111111111111111111111111111111111111111111111111111111111";
const HG2: &str = "2222222222222222222222222222222222222222222222222222222222222222";
const UD: &str = "urn:ietf:params:oauth:ckt:sha-256:q8gG-E__caqt4L0986SU5AJaT1Z0NiIAPYWzGh8E-1M";
const UG: &str = "urn:ietf:params:oauth:ckt:sha-256:YhHiWmf2mgcaT42wT4CP1FMN8GJRQ_B_LLxKjVBCVQQ";

fn refs() -> BTreeMap<String, String> {
    [(format!("-16|{HG}"), "rg"), (format!("-16|{HG2}"), "rg2"), (UD.to_string(), "D"), (UG.to_string(), "G")]
        .into_iter()
        .map(|(a, b)| (a, b.to_string()))
        .collect()
}

/// The genesis key G's first key:record as its self roster's founding row; a device D added by the roster's count; a
/// row of D's naming its addition.
fn base() -> Vec<String> {
    vec![
        format!(
            r#"{{"id":"rg","kind":"offer","record":true,"key":"G","vf":0,"sigs":["G"],"signer":"G","to":["G"],"scope":"self","conf":"self","obj":[-16,"{HG}"],"names":[],"on":[["seat","G","self","rg"]]}}"#
        ),
        format!(
            r#"{{"id":"ad","kind":"offer","signer":"G","to":["D"],"cosigners":["D"],"scope":"self","conf":"group","policy":"self_roster_add","counted":"self","head":["rg"],"names":["rg"],"obj":[-16,"{HG}"],"on":[["seat","D","self","rg"]]}}"#
        ),
        r#"{"id":"n1","kind":"note","signer":"D","names":["ad"]}"#.to_string(),
    ]
}

fn rows(extra: &[String]) -> Vec<TRow> {
    let rf = refs();
    base().iter().chain(extra).map(|t| TRow::new(&parse(t), &rf)).collect()
}

const KEY_KINDS: [&str; 4] = ["rec", "att", "edge", "revoke"];

/// One Concluded: the key lane by key_end's rule, every other row by the seat rule, a row in both lanes (the founding
/// record) by both. `key_only`: every row by key_end's rule alone (the wrong set for the person readings).
fn concluded<'r>(rs: &'r [TRow], law: &SeatLaw, key_only: bool) -> Concluded<'r, TRow> {
    conclude(
        kept(rs, |_| true),
        |p: &Past<'_, 'r, TRow>| {
            let r = p.row();
            let key = KEY_KINDS.contains(&r.kind.as_str()) || r.f("record").is_some_and(|x| x.b());
            let seat = !KEY_KINDS.contains(&r.kind.as_str());
            if key_only {
                return conclude_rule_with_seat(p);
            }
            (!key || conclude_rule_with_seat(p)) && (!seat || seat_rule(p, law, &DictCut, &|_| true))
        },
        None,
    )
}

struct Got {
    keys: BTreeSet<String>,
    voice_d: Option<String>,
    voice_g: Option<String>,
    at_d: Option<Obj<String, String>>,
    at_g: Option<Obj<String, String>>,
    counts: Vec<bool>,
}

fn read(extra: &[String], at: &str, counted: &[(&str, &str)], key_only: bool) -> (Got, Vec<(String, bool)>) {
    let law = law_of(fixture("key_person.json").at("law"));
    let rs = rows(extra);
    let c = concluded(&rs, &law, key_only);
    let kv = KeyReading { c: &c, reader: None, final_: BTreeSet::new(), roster: BTreeSet::new() };
    let spec = KeyCut { kv: Some(&kv) };
    let all: Vec<&TRow> = c.cs().iter().map(|&i| c.g.row(i)).collect();
    let pp = Persons::over(&all, &law, &spec, None, &kv);
    let i = c.g.idx(&at.to_string()).expect("the row asked at");
    let got = Got {
        keys: person_keys(&c, &law, &spec, &"G".to_string(), &ciris_kernel::seat::Place::Any),
        voice_d: pp.voice(&"D".to_string()),
        voice_g: pp.voice(&"G".to_string()),
        at_d: person_at(&c, i, &law, &spec, &"D".to_string(), &ciris_kernel::seat::Place::Any),
        at_g: person_at(&c, i, &law, &spec, &"G".to_string(), &ciris_kernel::seat::Place::Any),
        counts: counted.iter().map(|(r, k)| kv.counts(&r.to_string(), &k.to_string())).collect(),
    };
    let concl = rs.iter().map(|r| (r.id.clone(), c.g.idx(&r.id).is_some_and(|j| c.concluded(j)))).collect();
    (got, concl)
}

fn set(ks: &[&str]) -> BTreeSet<String> {
    ks.iter().map(|k| k.to_string()).collect()
}

fn g() -> Option<Obj<String, String>> {
    Some(Obj::Key("G".to_string()))
}

#[test]
fn the_genesis_record_is_the_founding_row() {
    let (x, concl) =
        read(&[r#"{"id":"at","kind":"note","signer":"x","names":["n1"]}"#.to_string()], "at", &[("n1", "D")], false);
    assert!(concl.iter().all(|(_, c)| *c), "every row concludes: {concl:?}");
    assert_eq!(x.keys, set(&["G", "D"]));
    assert_eq!((x.voice_d.as_deref(), x.voice_g.as_deref()), (Some("G"), Some("G")));
    assert_eq!((x.at_d, x.at_g), (g(), g()));
    assert_eq!(x.counts, vec![true]);
}

#[test]
fn a_device_revoked_in_the_key_lane() {
    let extra = [
        r#"{"id":"rvD","kind":"revoke","signer":"D","key":"D","ra":5,"names":["n1"]}"#.to_string(),
        r#"{"id":"n2","kind":"note","signer":"D","names":["rvD"]}"#.to_string(),
        r#"{"id":"at","kind":"note","signer":"x","names":["n2"]}"#.to_string(),
    ];
    let (x, concl) = read(&extra, "at", &[("n1", "D"), ("n2", "D")], false);
    assert!(concl.iter().all(|(_, c)| *c), "every row concludes: {concl:?}");
    assert_eq!(x.keys, set(&["G"]));
    assert_eq!((x.voice_d, x.voice_g.as_deref()), (None, Some("G")));
    // THE LIMIT, stated (0.5.1): person_at reads no key view, so after a key-lane revocation it alone still answers
    // D's person (its revocation test is the seat lane's, revoked_itself). Pair it with the key view's counts; never
    // read person_at alone as "a live key". After the seat-lane form all four agree (the next case)
    assert_eq!((x.at_d, x.at_g), (g(), g()));
    assert_eq!(x.counts, vec![true, false]);
}

#[test]
fn a_device_revoked_in_the_seat_lane_with_no_registered_offer() {
    let extra = [
        format!(
            r#"{{"id":"ruD","kind":"unseat","signer":"D","to":["D"],"scope":"registered","conf":"self","obj":"{UD}","names":["n1"],"cuts":[["seat","D","registered","D"]],"says":"out"}}"#
        ),
        r#"{"id":"n2","kind":"note","signer":"D","names":["ruD"]}"#.to_string(),
        r#"{"id":"at","kind":"note","signer":"x","names":["n2"]}"#.to_string(),
    ];
    let (x, concl) = read(&extra, "at", &[("n1", "D"), ("n2", "D")], false);
    assert!(concl.iter().all(|(_, c)| *c), "every row concludes, the unseat with no registered offer held: {concl:?}");
    assert_eq!(x.keys, set(&["G"]));
    assert_eq!((x.voice_d, x.voice_g.as_deref()), (None, Some("G")));
    assert_eq!((x.at_d, x.at_g), (None, g()));
    assert_eq!(x.counts, vec![true, false]);
}

#[test]
fn the_genesis_key_revoked_in_the_seat_lane_with_no_registered_offer() {
    let extra = [
        format!(
            r#"{{"id":"ruG","kind":"unseat","signer":"G","to":["G"],"scope":"registered","conf":"self","obj":"{UG}","names":["n1"],"cuts":[["seat","G","registered","G"]],"says":"out"}}"#
        ),
        r#"{"id":"at","kind":"note","signer":"x","names":["ruG"]}"#.to_string(),
    ];
    let (x, concl) = read(&extra, "at", &[], false);
    assert!(concl.iter().all(|(_, c)| *c), "{concl:?}");
    // the name outlives a revoked genesis key (CC 3.3.6.4): its device is still the person's, and the revoked key itself
    // speaks for no one
    assert_eq!(x.keys, set(&["D"]));
    assert_eq!((x.voice_d.as_deref(), x.voice_g), (Some("G"), None));
    assert_eq!(x.at_g, None);
}

fn renewal() -> String {
    format!(
        r#"{{"id":"rg2","kind":"offer","record":true,"key":"G","vf":0,"sigs":["G"],"signer":"G","to":["G"],"scope":"self","conf":"self","obj":[-16,"{HG2}"],"names":["rg"],"on":[["seat","G","self","rg2"]]}}"#
    )
}

// Every founding record of one key, first or renewal, is its genesis head (0.8.1, the Constitution's reading of
// 2026-12-18): a roster reading, not a merge of rows. The renewal concludes, and the person reads as with the first
// record alone. Before 0.8.1 a renewal presented as a founding offer concluded nothing under the seat rule, and under
// the key rule alone it broke the person.

#[test]
fn a_renewal_presented_as_a_founding_offer_is_the_same_genesis_head() {
    let extra = [renewal(), r#"{"id":"at","kind":"note","signer":"x","names":["n1","rg2"]}"#.to_string()];
    let (x, concl) = read(&extra, "at", &[], false);
    assert_eq!(concl.iter().find(|(i, _)| i == "rg2").map(|x| x.1), Some(true), "{concl:?}");
    assert_eq!(x.keys, set(&["G", "D"]));
    assert_eq!(x.voice_d.as_deref(), Some("G"));
}

#[test]
fn concluded_by_the_key_rule_alone_the_renewal_keeps_the_person() {
    let extra = [renewal(), r#"{"id":"at","kind":"note","signer":"x","names":["n1","rg2"]}"#.to_string()];
    let (x, concl) = read(&extra, "at", &[], true);
    assert_eq!(concl.iter().find(|(i, _)| i == "rg2").map(|x| x.1), Some(true), "{concl:?}");
    assert_eq!(x.keys, set(&["G", "D"]));
    assert_eq!(x.voice_d.as_deref(), Some("G"));
}

#[test]
fn concluded_by_the_key_rule_alone_a_failed_add_seats_its_device() {
    // an addition of E signed by X, no key of the roster: its count is not met. Since 0.6.12 (CC 3.3.6.4) a self roster's
    // change concludes as a PROPOSAL whatever its count and stands only where the quorum reading says it landed
    // (`quorum_standing`), so under the seat rule `ae` concludes and seats no one (the person's keys are unchanged)
    let add = format!(
        r#"{{"id":"ae","kind":"offer","signer":"X","to":["E"],"cosigners":["E"],"scope":"self","conf":"group","policy":"self_roster_add","counted":"self","head":["ad"],"names":["ad"],"obj":[-16,"{HG}"],"on":[["seat","E","self","rg"]]}}"#
    );
    let extra = [add, r#"{"id":"at","kind":"note","signer":"x","names":["n1","ae"]}"#.to_string()];
    let (x, concl) = read(&extra, "at", &[], false);
    assert_eq!(concl.iter().find(|(i, _)| i == "ae").map(|x| x.1), Some(true), "{concl:?}");
    assert_eq!(x.keys, set(&["G", "D"]), "the proposal has not landed, so E is seated nowhere");
    let (y, concl) = read(&extra, "at", &[], true);
    assert_eq!(concl.iter().find(|(i, _)| i == "ae").map(|x| x.1), Some(true), "{concl:?}");
    // under the key rule alone the add still concludes, and since 0.6.12 the seats are gated on the quorum reading too
    // (`Seats` marks an unlanded self-roster change stale), so a failed add seats its device under neither rule
    assert_eq!(y.keys, set(&["G", "D"]));
}
