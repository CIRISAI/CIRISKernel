//! What a person owes and which key is owed which epoch (`epoch::grants_owed`, `owed::owed`) against `models/causal_kernel/check_owed.py`
//! (fixture `owed.json`). Each case is read with the rows and the keys asked in the order given and reversed.

use crate::common;
use ciris_kernel::epoch::{
    grants_owed, Archive, EpochGrant, GrantsOwed, KeyOwed, OwedGrant, VoiceKeys, EPOCH_KEY_RETENTION_MS,
};
use ciris_kernel::owed::{occurrences_owed, owed, BindingHeld, Device, Facts, GrantAsk, Held, Place};
use common::{fixture, report, J};
use std::collections::BTreeMap;

#[derive(Debug)]
struct Grant {
    id: String,
    community: String,
    minter: String,
    epoch: u64,
    recipient: Option<String>,
    signer: Option<String>,
    concluded: bool,
    waits: bool,
    at: i64,
}

impl EpochGrant for Grant {
    type Id = String;
    type Group = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn community(&self) -> &String {
        &self.community
    }
    fn minter(&self) -> &String {
        &self.minter
    }
    fn epoch(&self) -> u64 {
        self.epoch
    }
    fn recipient(&self) -> Option<&String> {
        self.recipient.as_ref()
    }
    fn signer(&self) -> Option<&String> {
        self.signer.as_ref()
    }
    fn concluded(&self) -> bool {
        self.concluded
    }
}

impl OwedGrant for Grant {
    fn asserted_at(&self) -> i64 {
        self.at
    }
    fn waits(&self) -> bool {
        self.waits
    }
}

fn grant(j: &J) -> Grant {
    Grant {
        id: j.at("id").s().to_string(),
        community: j.at("community").s().to_string(),
        minter: j.at("minter").s().to_string(),
        epoch: u64::try_from(j.at("epoch").i()).expect("epoch"),
        recipient: j.at("recipient").opt_s(),
        signer: j.at("signer").opt_s(),
        concluded: j.at("concluded").b(),
        waits: j.at("waits").b(),
        at: j.at("at").i(),
    }
}

fn roster(j: &J) -> Vec<VoiceKeys<String>> {
    j.arr().iter().map(|v| VoiceKeys { voice: v.at("voice").s().to_string(), keys: v.at("keys").strs() }).collect()
}

fn archive(j: &J) -> Archive {
    match j.s() {
        "rotate" => Archive::RotateForward,
        "retain" => Archive::Retain,
        other => panic!("archive {other}"),
    }
}

fn s(x: &str) -> J {
    J::Str(x.to_string())
}

fn ints(v: &[u64]) -> J {
    J::Arr(v.iter().map(|e| J::Int(i64::try_from(*e).expect("epoch"))).collect())
}

/// The crate's answer in the fixture's own shape.
fn show_grants(a: &GrantsOwed<String, String>) -> J {
    let answers = a
        .answers
        .iter()
        .map(|k| {
            let what = match &k.owed {
                KeyOwed::Owed(e) => J::Arr(vec![s("owed"), ints(e)]),
                KeyOwed::Nothing(why) => J::Arr(vec![s("nothing"), s(why.as_str())]),
            };
            J::Arr(vec![s(&k.voice), s(&k.key), what])
        })
        .collect();
    let mut m = BTreeMap::new();
    m.insert("rotate".to_string(), J::Bool(a.rotate));
    m.insert("current".to_string(), a.current.map_or(J::Null, |e| J::Int(i64::try_from(e).expect("epoch"))));
    m.insert("answers".to_string(), J::Arr(answers));
    m.insert("waits".to_string(), J::Arr(a.waits.iter().map(|w| s(w)).collect()));
    J::Obj(m)
}

fn devices(j: &J) -> Vec<Device<String>> {
    j.arr()
        .iter()
        .map(|d| Device { key: d.at("key").s().to_string(), first: d.at("first").b(), pair_row: d.at("pair").b() })
        .collect()
}

fn places(j: &J) -> Vec<Place<String, String>> {
    j.arr()
        .iter()
        .map(|p| Place { contact: p.at("contact").s().to_string(), binding: p.at("binding").s().to_string() })
        .collect()
}

fn held(j: &J) -> Vec<Held<String, String>> {
    j.arr()
        .iter()
        .map(|h| Held {
            device: h.at("device").s().to_string(),
            contact: h.at("contact").s().to_string(),
            half: h.at("half").opt_s(),
        })
        .collect()
}

fn show_occurrences(o: &ciris_kernel::owed::Occurrences<String, String>) -> J {
    let owed = o
        .owed
        .iter()
        .map(|r| {
            let mut m = BTreeMap::new();
            m.insert("device".to_string(), s(&r.device));
            m.insert("contact".to_string(), s(&r.contact));
            m.insert("binding".to_string(), s(&r.binding));
            m.insert("with".to_string(), r.with.as_ref().map_or(J::Null, |w| s(w)));
            J::Obj(m)
        })
        .collect();
    let mut m = BTreeMap::new();
    m.insert("owed".to_string(), J::Arr(owed));
    m.insert("waits".to_string(), J::Arr(o.waits.iter().map(|w| s(w)).collect()));
    J::Obj(m)
}

fn reversed<T: Clone>(v: &[T], rev: bool) -> Vec<T> {
    let mut out = v.to_vec();
    if rev {
        out.reverse();
    }
    out
}

#[test]
fn grants_owed_replay() {
    let fx = fixture("owed.json");
    assert_eq!(fx.at("retention_ms").i(), EPOCH_KEY_RETENTION_MS);
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("grants").arr() {
        let rows: Vec<Grant> = c.at("rows").arr().iter().map(grant).collect();
        let ro = roster(c.at("roster"));
        let targets: Vec<(String, String)> =
            c.at("targets").arr().iter().map(|t| (t.arr()[0].s().to_string(), t.arr()[1].s().to_string())).collect();
        for rev in [false, true] {
            n += 1;
            let mut refs: Vec<&Grant> = rows.iter().collect();
            if rev {
                refs.reverse();
            }
            let got = show_grants(&grants_owed(
                &refs,
                &"r".to_string(),
                &c.at("minter").s().to_string(),
                &ro,
                &reversed(&targets, rev),
                archive(c.at("archive")),
                c.at("now").i(),
            ));
            if &got != c.at("want") {
                bad += 1;
                eprintln!(
                    "{}: crate {got:?}, fixture {:?}{}",
                    c.at("name").s(),
                    c.at("want"),
                    if rev { " (reversed)" } else { "" }
                );
            }
        }
    }
    report("which epochs a key is owed (check_owed.py grants)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn occurrences_owed_replay() {
    let fx = fixture("owed.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("occurrences").arr() {
        for rev in [false, true] {
            n += 1;
            let got = show_occurrences(&occurrences_owed(
                &reversed(&devices(c.at("devices")), rev),
                &reversed(&places(c.at("places")), rev),
                &reversed(&held(c.at("held")), rev),
            ));
            if &got != c.at("want") {
                bad += 1;
                eprintln!(
                    "{}: crate {got:?}, fixture {:?}{}",
                    c.at("name").s(),
                    c.at("want"),
                    if rev { " (reversed)" } else { "" }
                );
            }
        }
    }
    report("the occurrences owed (check_owed.py occurrences)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn owed_replay() {
    let fx = fixture("owed.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("owed").arr() {
        let p = c.at("person");
        let rows: Vec<Vec<Grant>> =
            p.at("grants").arr().iter().map(|a| a.at("rows").arr().iter().map(grant).collect()).collect();
        n += 1;
        let asks: Vec<GrantAsk<'_, Grant>> = p
            .at("grants")
            .arr()
            .iter()
            .zip(&rows)
            .map(|(a, rs)| GrantAsk {
                community: a.at("community").s().to_string(),
                minter: a.at("minter").s().to_string(),
                archive: archive(a.at("archive")),
                rows: rs.iter().collect(),
                roster: roster(a.at("roster")),
            })
            .collect();
        let facts = Facts {
            now: p.at("now").i(),
            device_list: p.at("device_list").str_set(),
            devices: devices(p.at("devices")),
            places: places(p.at("places")),
            held: held(p.at("held")),
            grants: asks,
            nodes: p.get("nodes").map(|x| x.strs()).unwrap_or_default(),
            contacts: p.get("contacts").map(|x| x.strs()).unwrap_or_default(),
            bindings_held: p
                .get("bindings_held")
                .map(|x| {
                    x.arr()
                        .iter()
                        .map(|h| BindingHeld {
                            node: h.at("node").s().to_string(),
                            contact: h.at("contact").s().to_string(),
                        })
                        .collect()
                })
                .unwrap_or_default(),
        };
        let o = owed(&facts);
        let mut m = BTreeMap::new();
        m.insert("device_list".to_string(), J::Arr(o.device_list.iter().map(|x| s(x)).collect()));
        m.insert(
            "bindings".to_string(),
            J::Arr(
                o.bindings
                    .iter()
                    .map(|b| {
                        J::Obj(BTreeMap::from([
                            ("node".to_string(), s(&b.node)),
                            ("contact".to_string(), s(&b.contact)),
                        ]))
                    })
                    .collect(),
            ),
        );
        m.insert("occurrences".to_string(), show_occurrences(&o.occurrences));
        let eg = o
            .epoch_grants
            .iter()
            .map(|g| {
                let J::Obj(mut m) = show_grants(&g.answer) else { unreachable!() };
                m.insert("community".to_string(), s(&g.community));
                m.insert("minter".to_string(), s(&g.minter));
                J::Obj(m)
            })
            .collect();
        m.insert("epoch_grants".to_string(), J::Arr(eg));
        let got = J::Obj(m);
        if &got != c.at("want") {
            bad += 1;
            eprintln!("{}: crate {got:?}, fixture {:?}", c.at("name").s(), c.at("want"));
        }
    }
    report("what a person owes (check_owed.py owed)", n, bad);
    assert_eq!(bad, 0);
}
