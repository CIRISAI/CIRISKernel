//! A party's stance toward a target, the per-party boundary fold (`consent_state::stance_fold`, `stance_fold_with_basis`) against
//! `models/causal_kernel/check_consent_state.py` (fixture `consent_state.json`).

use crate::common;
use ciris_kernel::consent_state::{
    consent_read, consent_read_why, joint, scope_covers, stance_fold, stance_fold_with_basis, Basis, NotGranted,
    Stance, Word,
};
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
    for_key_id: Option<String>,
    expired: bool,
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
                for_key_id: None,
                expired: false,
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
                    for_key_id: None,
                    expired: false,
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

#[test]
fn joint_replay() {
    let fx = fixture("consent_state.json");
    let (mut n, mut bad) = (0, 0);
    let word = |r: &S| match r.stance.as_str() {
        "granted" => Word::Granted,
        "revoked" => Word::Revoked,
        _ => Word::Other,
    };
    for case in fx.at("joint").arr() {
        let name = case.at("name").s();
        let all_rows: Vec<S> = case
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
                for_key_id: if r.at("for_key_id").is_null() { None } else { Some(r.at("for_key_id").s().to_string()) },
                expired: r.at("expired").b(),
            })
            .collect();
        // the caller's selection: party K's rows, and party O's only with for_key_id == K
        let rows: Vec<S> = all_rows
            .iter()
            .filter(|r| r.party == "K" || (r.party == "O" && r.for_key_id.as_deref() == Some("K")))
            .cloned()
            .collect();
        let cs = Concluded::with(Graph::new(rows.iter()), None);
        let idxs: Vec<usize> = (0..rows.len()).collect();
        let folds: Vec<(Stance<String>, Vec<Basis<String>>)> = ["K", "O"]
            .iter()
            .map(|who| {
                let (st, basis) = stance_fold_with_basis(
                    &cs,
                    &idxs,
                    &who.to_string(),
                    |r| r.party.clone(),
                    word,
                    |r| r.at,
                    |r| r.scope.iter().cloned().collect::<BTreeSet<String>>(),
                    &[],
                );
                // expiry is the caller's: drop the expired basis rows
                (st, basis.into_iter().filter(|b| !rows[b.row].expired).collect())
            })
            .collect();
        let got = joint(&folds, case.at("want_scope").s());
        let want: Option<Vec<usize>> = if case.at("want").is_null() {
            None
        } else {
            let mut v: Vec<usize> = case
                .at("want")
                .arr()
                .iter()
                .map(|i| rows.iter().position(|r| r.id == i.s()).expect("evidence id is a counted row"))
                .collect();
            v.sort_unstable();
            Some(v)
        };
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("{name}: {got:?}, want {want:?}");
        }
    }
    for c in fx.at("scopes").arr() {
        n += 1;
        if scope_covers(c.at("have").s(), c.at("want").s()) != c.at("covers").b() {
            bad += 1;
            eprintln!("scope_covers({}, {}) disagrees", c.at("have").s(), c.at("want").s());
        }
    }
    report("the joint consent reading and the consent-scope rule (check_consent_state.py, joint)", n, bad);
    assert_eq!(bad, 0);
}

#[derive(Clone, Debug)]
struct RR {
    id: String,
    signer: String,
    person: Option<String>,
    at: Option<i64>,
    stance: String,
    names: Vec<String>,
    scope: Vec<String>,
    expired: bool,
}
impl ciris_kernel::Row for RR {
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

/// `person` answers from the case data: the row's own `person` where the key is that row's signer.
struct CaseReading(Vec<RR>);
impl ciris_kernel::consent::Reading<String, String> for CaseReading {
    fn counts(&self, _row: &String, _key: &String) -> bool {
        true
    }
    fn person(&self, key: &String, row: &String, _inclusive: bool) -> Option<String> {
        self.0.iter().find(|r| &r.id == row && &r.signer == key).and_then(|r| r.person.clone())
    }
    fn owner(&self, _node: &String, _row: Option<&String>, _inclusive: bool) -> Option<String> {
        None
    }
}

#[test]
fn consent_read_replay() {
    let fx = fixture("consent_state.json");
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("read").arr() {
        let name = case.at("name").s();
        let rows: Vec<RR> = case
            .at("rows")
            .arr()
            .iter()
            .map(|r| RR {
                id: r.at("id").s().to_string(),
                signer: r.at("signer").s().to_string(),
                person: if r.at("person").is_null() { None } else { Some(r.at("person").s().to_string()) },
                at: if r.at("at").is_null() { None } else { Some(r.at("at").i()) },
                stance: r.at("stance").s().to_string(),
                names: r.at("names").strs(),
                scope: r.at("scope").strs(),
                expired: r.at("expired").b(),
            })
            .collect();
        let rd = CaseReading(rows.clone());
        let cs = Concluded::with(Graph::new(rows.iter()), None);
        let idxs: Vec<usize> = (0..rows.len()).collect();
        let principals: BTreeSet<String> = case.at("principals").strs().into_iter().collect();
        let end: Vec<usize> = case
            .at("target_end")
            .strs()
            .iter()
            .map(|i| rows.iter().position(|r| &r.id == i).expect("end id is a row"))
            .collect();
        let got = consent_read(
            &cs,
            &idxs,
            &principals,
            &rd,
            |r: &RR| match r.stance.as_str() {
                "granted" => Word::Granted,
                "revoked" => Word::Revoked,
                _ => Word::Other,
            },
            |r| r.at,
            |r| r.scope.iter().cloned().collect::<BTreeSet<String>>(),
            &end,
            |i| rows[i].expired,
            case.at("want_scope").s(),
        );
        let why = consent_read_why(
            &cs,
            &idxs,
            &principals,
            &rd,
            |r: &RR| match r.stance.as_str() {
                "granted" => Word::Granted,
                "revoked" => Word::Revoked,
                _ => Word::Other,
            },
            |r| r.at,
            |r| r.scope.iter().cloned().collect::<BTreeSet<String>>(),
            &end,
            |i| rows[i].expired,
            case.at("want_scope").s(),
        );
        let idx = |v: &common::J| -> Vec<usize> {
            let mut v: Vec<usize> = v
                .arr()
                .iter()
                .map(|i| rows.iter().position(|r| r.id == i.s()).expect("evidence id is a row"))
                .collect();
            v.sort_unstable();
            v
        };
        let w = case.at("why");
        let rs = w.at("rows");
        let want_why: Result<Vec<usize>, NotGranted> = match (w.at("reason").s(), rs.is_null()) {
            ("ok", _) => Ok(idx(rs)),
            ("ended", _) => Err(NotGranted::Ended),
            ("revoked", _) => Err(NotGranted::Revoked(idx(rs))),
            ("expired", _) => Err(NotGranted::Expired(idx(rs))),
            ("not_covered", _) => Err(NotGranted::NotCovered),
            ("none", _) => Err(NotGranted::None),
            (other, _) => panic!("{name}: unknown why {other}"),
        };
        if why != want_why {
            bad += 1;
            eprintln!("{name}: why {why:?}, want {want_why:?}");
        }
        let want: Option<Vec<usize>> = if case.at("want").is_null() {
            None
        } else {
            let mut v: Vec<usize> = case
                .at("want")
                .arr()
                .iter()
                .map(|i| rows.iter().position(|r| r.id == i.s()).expect("evidence id is a row"))
                .collect();
            v.sort_unstable();
            Some(v)
        };
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("{name}: {got:?}, want {want:?}");
        }
    }
    report("the consent read, a row's party is the person at that row (check_consent_state.py, consent_read)", n, bad);
    assert_eq!(bad, 0);
}
