//! A subject's stance toward a target (`consent_state::stance_fold`) against
//! `models/causal_kernel/check_consent_state.py` (fixture `consent_state.json`).

mod common;
use ciris_kernel::consent_state::{stance_fold, Stance, Word};
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use common::{fixture, report};
use std::collections::BTreeSet;

#[derive(Clone, Debug)]
struct S {
    id: String,
    stance: String,
    names: Vec<String>,
    scope: Vec<String>,
    picks: Option<String>,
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
        &self.id // one subject: the signer is no part of the fold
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
                stance: r.at("stance").s().to_string(),
                names: r.at("names").strs(),
                scope: r.at("scope").strs(),
                picks: r.at("picks").opt_s(),
            })
            .collect();
        let cs = Concluded::with(Graph::new(rows.iter()), None);
        let all: Vec<usize> = (0..rows.len()).collect();
        let got = stance_fold(
            &cs,
            &all,
            |r| match r.stance.as_str() {
                "granted" => Word::Granted,
                "revoked" => Word::Revoked,
                _ => Word::Other,
            },
            |r| r.scope.iter().cloned().collect::<BTreeSet<String>>(),
            |r| r.picks.clone(),
            case.at("target_ended").b(),
        );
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
    report("a subject's stance toward a target (check_consent_state.py, stance_fold)", n, bad);
    assert_eq!(bad, 0);
}
