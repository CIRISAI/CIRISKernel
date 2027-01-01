//! Emergency relief and lasting settings (`ciris_kernel::mesh_config`), held to `models/causal_kernel/check_mesh_config.py` (fixture `mesh_config.json`):
//! what stands at a node for a key, and the state of each row.

use crate::accord_halt::{bundles, reader, NoGrant, B};
use crate::common::{fixture, report, J};
use ciris_kernel::mesh_config::{Form, Lineage, Mesh, Row, State};
use ciris_kernel::root::Root;
use std::collections::{BTreeMap, BTreeSet};

type S = String;

fn state_word(s: State) -> &'static str {
    match s {
        State::Refused => "refused",
        State::Unaccepted => "unaccepted",
        State::OutOfRange => "out_of_range",
        State::Expands => "expands",
        State::Waits => "waits",
        State::Replaced => "replaced",
        State::Short => "short",
        State::NotHolder => "not_holder",
        State::IllFormed => "ill_formed",
        State::RelievedAlready => "relieved_already",
        State::Expired => "expired",
        State::Ended => "ended",
        State::Stands => "stands",
        x => panic!("{x:?}"),
    }
}

/// A row as the model holds it: [root, form, key, value, signer, heads, voices, asserted_at, valid_until].
fn rows(j: &J, roots: &[S]) -> Vec<Row<S, S>> {
    j.obj()
        .iter()
        .map(|(id, a)| {
            let a = a.arr();
            Row {
                id: id.clone(),
                root: roots.iter().position(|n| n == a[0].s()).expect("a root"),
                form: match a[1].s() {
                    "durable" => Form::Durable,
                    "emergency" => Form::Emergency,
                    "withdrawal" => Form::Withdrawal,
                    x => panic!("a form {x}"),
                },
                key: a[2].s().into(),
                value: if a[3].is_null() { 0 } else { a[3].i() },
                signer: (!a[4].is_null()).then(|| a[4].s().into()),
                heads: a[5].strs(),
                voices: a[6].strs(),
                asserted_at: a[7].i() as u64,
                valid_until: (!a[8].is_null()).then(|| a[8].i() as u64),
                target: (!a[9].is_null()).then(|| a[9].s().into()),
            }
        })
        .collect()
}

/// Runs `f` over the mesh a case describes.
fn with_mesh<R>(c: &J, f: impl FnOnce(&Mesh<'_, '_, B, NoGrant>) -> R) -> R {
    let names: Vec<S> = c.at("lineages").obj().keys().cloned().collect();
    let bs: Vec<Vec<B>> = names.iter().map(|n| bundles(c.at("lineages").at(n).at("bundles"), 3)).collect();
    let roots: Vec<Root<'_, B, NoGrant>> = bs.iter().map(|b| Root::new(b, &[], &[])).collect();
    let rds: Vec<_> = names.iter().map(|n| reader(&c.at("lineages").at(n).at("tips").strs())).collect();
    let ls: Vec<Lineage<'_, '_, B, NoGrant>> = names
        .iter()
        .enumerate()
        .map(|(i, n)| Lineage { root: &roots[i], rd: &rds[i], accepted: c.at("lineages").at(n).at("accepted").b() })
        .collect();
    let held = rows(c.at("rows"), &names);
    let owner: BTreeMap<S, i64> = c.at("owner").obj().iter().map(|(k, v)| (k.clone(), v.i())).collect();
    let consumes: BTreeSet<S> = c.get("consumes").map(|j| j.str_set()).unwrap_or_default();
    f(&Mesh { lineages: &ls, rows: &held, now: c.at("now").i() as u64, owner: &owner, consumes: &consumes })
}

#[test]
fn emergency_relief_and_lasting_settings() {
    let fx = fixture("mesh_config.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("settings").arr() {
        n += 1;
        let want = c.at("want").arr();
        let want = ((!want[0].is_null()).then(|| want[0].i()), want[1].b());
        let got = with_mesh(c, |m| m.setting(c.at("key").s()).map(|s| (s.value, s.taken)));
        if got != Some(want) {
            bad += 1;
            eprintln!("{}: got {got:?}", c.at("name").s());
        }
    }
    for c in fx.at("states").arr() {
        n += 1;
        let got: BTreeMap<S, S> =
            with_mesh(c, |m| m.states().into_iter().map(|(k, s)| (k, state_word(s).to_string())).collect());
        let want: BTreeMap<S, S> = c.at("want").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        if got != want {
            bad += 1;
            eprintln!("{}: got {got:?}", c.at("name").s());
        }
    }
    report("emergency relief and lasting settings (check_mesh_config.py)", n, bad);
    assert_eq!(bad, 0);
}

/// The registry is the closed table of the text: twelve keys, each range holding its own default, and a ceiling never starts at zero.
#[test]
fn the_closed_registry() {
    use ciris_kernel::mesh_config::{entry, REGISTRY};
    assert_eq!(REGISTRY.len(), 12);
    for en in REGISTRY {
        assert!(en.min.zip(en.max).map_or(true, |(lo, hi)| lo <= hi), "{}", en.key);
        if let Some(d) = en.owner_default {
            assert!(en.min.map_or(true, |lo| d >= lo) && en.max.map_or(true, |hi| d <= hi), "{}", en.key);
        }
    }
    assert_eq!(entry("load.ceiling").and_then(|e| e.min), Some(1));
    assert!(entry("made.up").is_none());
}
