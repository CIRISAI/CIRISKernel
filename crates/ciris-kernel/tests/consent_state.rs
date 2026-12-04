//! A party's stance toward a target, the per-party boundary fold (`consent_state::stance_fold`, `stance_fold_with_basis`) against
//! `models/causal_kernel/check_consent_state.py` (fixture `consent_state.json`).

mod common;
use ciris_kernel::consent_state::{stance_fold, stance_fold_with_basis, Basis, Stance, Word};
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use common::{fixture, report};
use std::collections::BTreeSet;

#[derive(Clone, Debug)]
struct S {
    id: String,
    party: String,
    at: Option<i64>,
    stance: String,
    names: Vec<String>,
    scope: Vec<String>,
}
impl ciris_kernel::Row for S {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn signer(&self) -> &String {
        &self.party // the party whose consent the row states
    }
}

#[test]
fn stance_fold_replay() {
    let fx = fixture("consent_state.json");
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let rows: Vec<S> = case
            .at("rows")
            .arr()
            .iter()
            .map(|r| S {
                id: r.at("id").s().to_string(),
                party: r.at("party").s().to_string(),
                at: if r.at("at").is_null() { None } else { Some(r.at("at").i()) },
                stance: r.at("stance").s().to_string(),
                names: r.at("names").strs(),
                scope: r.at("scope").strs(),
            })
            .collect();
        // the target's end rows the case names are rows of the graph too (a word this fold does not read)
        let mut rows = rows;
        for e in case.at("target_end").strs() {
            if !rows.iter().any(|r| r.id == e) {
                rows.push(S {
                    id: e.clone(),
                    party: String::new(),
                    at: None,
                    stance: "ended".to_string(),
                    names: Vec::new(),
                    scope: Vec::new(),
                });
            }
        }
        let cs = Concluded::with(Graph::new(rows.iter()), None);
        let all: Vec<usize> = (0..rows.len()).collect();
        let got = stance_fold(
            &cs,
            &all,
            &case.at("whose").s().to_string(),
            |r| r.party.clone(),
            |r| match r.stance.as_str() {
                "granted" => Word::Granted,
                "revoked" => Word::Revoked,
                _ => Word::Other,
            },
            |r| r.at,
            |r| r.scope.iter().cloned().collect::<BTreeSet<String>>(),
            case.at("target_ended").b(),
        );
        let idx = |id: &str| rows.iter().position(|r| r.id == id).expect("basis id is a row");
        let word = |r: &S| match r.stance.as_str() {
            "granted" => Word::Granted,
            "revoked" => Word::Revoked,
            _ => Word::Other,
        };
        let target_end: Vec<usize> = case.at("target_end").strs().iter().map(|e| idx(e)).collect();
        let (with, basis) = stance_fold_with_basis(
            &cs,
            &all,
            &case.at("whose").s().to_string(),
            |r| r.party.clone(),
            word,
            |r| r.at,
            |r| r.scope.iter().cloned().collect::<BTreeSet<String>>(),
            &target_end,
        );
        let mut want_basis: Vec<Basis<String>> = case
            .at("basis")
            .arr()
            .iter()
            .map(|b| Basis { row: idx(b.arr()[0].s()), scope: b.arr()[1].strs().into_iter().collect() })
            .collect();
        want_basis.sort_by_key(|b| b.row);
        if with != got || basis != want_basis {
            bad += 1;
            eprintln!("{name}: basis {basis:?} ({with:?}), want {want_basis:?} ({got:?})");
        }
        let got = match got {
            Stance::None => "none".to_string(),
            Stance::Revoked => "revoked".to_string(),
            Stance::Ended => "ended".to_string(),
            Stance::Granted(s) => format!("granted {}", s.into_iter().collect::<Vec<_>>().join(",")),
        };
        let want = case.at("want").s();
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("{name}: {got}, want {want}");
        }
    }
    report("a party's stance toward a target (check_consent_state.py, stance_fold)", n, bad);
    assert_eq!(bad, 0);
}
