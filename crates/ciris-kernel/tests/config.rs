//! A config key is a slot (`config::config_value`) against `models/causal_kernel/check_config.py` (fixture `config.json`).

use crate::common;
use ciris_kernel::config::{config_value, ConfigValue};
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::withdraws::Parties;
use common::{fixture, report};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug)]
struct F {
    id: String,
    signer: String,
    kind: String,
    key: Option<String>,
    names: Vec<String>,
    subjects: Vec<String>,
    value: Option<String>,
    picks: Option<String>,
    head: Vec<String>,
}
impl ciris_kernel::Row for F {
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

#[test]
fn config_slot_replay() {
    let fx = fixture("config.json");
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let rows: Vec<F> = case
            .at("rows")
            .arr()
            .iter()
            .map(|r| F {
                id: r.at("id").s().to_string(),
                signer: r.at("signer").s().to_string(),
                kind: r.at("kind").s().to_string(),
                key: r.at("key").opt_s(),
                names: r.at("names").strs(),
                subjects: r.at("subjects").strs(),
                value: r.at("value").opt_s(),
                picks: r.at("picks").opt_s(),
                head: r.at("head").strs(),
            })
            .collect();
        let persons: BTreeMap<String, String> =
            case.at("persons").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let remove: Vec<(String, String)> = case
            .at("remove")
            .arr()
            .iter()
            .map(|p| {
                let p = p.strs();
                (p[0].clone(), p[1].clone())
            })
            .collect();
        let bindings: Vec<(String, String, BTreeSet<String>)> = case
            .at("bindings")
            .arr()
            .iter()
            .map(|b| (b.arr()[0].s().to_string(), b.arr()[1].s().to_string(), b.arr()[2].str_set()))
            .collect();
        let slot = case.at("slot").s().to_string();
        let cs = Concluded::with(Graph::new(rows.iter()), None);
        let all: Vec<usize> = (0..rows.len()).collect();
        let one = |a: &String, b: &String| a == b || persons.get(a).is_some_and(|p| Some(p) == persons.get(b));
        let not_aff = |_: &String| true;
        Parties::inert(|inert| {
            let who = Parties { not_affiliation: &not_aff, same_person: &one, same_author: &one, ..*inert };
            let got = config_value(
                &cs,
                &all,
                &slot,
                |r| r.key.clone(),
                |r| matches!(r.kind.as_str(), "recants" | "withdraws"),
                |r| r.kind == "withdraws",
                |r| r.subjects.clone(),
                &who,
                |r| r.picks.clone(),
                |r| r.value.clone().unwrap_or_default(),
                |a, b| remove.iter().any(|(x, y)| x == a && y == b),
                |r| r.head.as_slice(),
                |o, n| {
                    bindings
                        .iter()
                        .filter(|(x, y, _)| x == o && y == n)
                        .flat_map(|(_, _, ids)| ids.iter().cloned())
                        .collect()
                },
            );
            let got = match got {
                ConfigValue::None => "none".to_string(),
                ConfigValue::Contested => "contested".to_string(),
                ConfigValue::Value(v) => format!("value {v}"),
            };
            let want = case.at("want").s();
            n += 1;
            if got != want {
                bad += 1;
                eprintln!("{name}: {got}, want {want}");
            }
        });
    }
    report("a config key is a slot (check_config.py, config_value)", n, bad);
    assert_eq!(bad, 0);
}
