//! Who may sign a row of a family (`signers::may_sign`, `signers::reads`) against
//! `models/causal_kernel/check_signers.py` (fixture `signers.json`), and the pinned table's shape.

use crate::common;
use ciris_kernel::signers::{
    location_door, may_sign, ownership_door, reads, score_door, Answer, Refusal, SignerCell, SignerFacts, SignerRule,
    Via, Who, SIGNER_RULE,
};
use common::{fixture, report, J};
use std::collections::BTreeSet;

struct Facts {
    seat: BTreeSet<String>,
    roster: bool,
    minter: bool,
    steward: bool,
    registered: bool,
    delegated: BTreeSet<String>,
}
impl SignerFacts for Facts {
    fn seat_role(&self, duty: &str) -> bool {
        self.seat.contains(duty)
    }
    fn roster_member(&self) -> bool {
        self.roster
    }
    fn minter(&self) -> bool {
        self.minter
    }
    fn steward(&self) -> bool {
        self.steward
    }
    fn registered(&self) -> bool {
        self.registered
    }
    fn delegated(&self, args: &str) -> bool {
        self.delegated.contains(args)
    }
}

fn facts(j: &J) -> Facts {
    let b = |k: &str| j.get(k).is_some_and(|v| v.b());
    Facts {
        seat: j.get("seat").map(|v| v.strs()).unwrap_or_default().into_iter().collect(),
        roster: b("roster"),
        minter: b("minter"),
        steward: b("steward"),
        registered: b("registered"),
        delegated: j.get("delegated").map(|v| v.strs()).unwrap_or_default().into_iter().collect(),
    }
}

fn leak(s: &str) -> &'static str {
    Box::leak(s.to_string().into_boxed_str())
}

fn cell(j: &J) -> SignerCell {
    if j.is_null() {
        return SignerCell::Undecided;
    }
    let who: Vec<Who> = j
        .at("who")
        .arr()
        .iter()
        .map(|w| {
            let w = w.strs();
            match w[0].as_str() {
                "self" => Who::SelfKey,
                "owner_of_subject" => Who::OwnerOfSubject,
                "seat_role" => Who::SeatRole(leak(&w[1])),
                "roster_member(at)" => Who::RosterMember,
                "minter" => Who::Minter,
                "steward" => Who::Steward,
                "any_registered" => Who::AnyRegistered,
                x => panic!("word {x}"),
            }
        })
        .collect();
    let via = match j.at("via").opt_s() {
        None => Via::None,
        Some(a) => Via::DelegatesTo(leak(&a)),
    };
    SignerCell::Rule(SignerRule { who: Box::leak(who.into_boxed_slice()), via, not_subject: j.at("not_subject").b() })
}

fn show(a: Answer) -> String {
    match a {
        Answer::Admitted => "admitted".into(),
        Answer::Refused(Refusal::FamilyUnknown) => "refused family_unknown".into(),
        Answer::Refused(Refusal::SignerIsSubject) => "refused signer_is_subject".into(),
        Answer::Refused(Refusal::NotTheSigner) => "refused not_the_signer".into(),
        Answer::Undecided(p) => format!("undecided {p}"),
    }
}

#[test]
fn may_sign_replay() {
    let fx = fixture("signers.json");
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let signer = case.at("signer").s().to_string();
        let subject = case.at("subject").opt_s();
        let owner = case.at("owner").opt_s();
        let f = facts(case.at("facts"));
        let got = match case.at("family").opt_s() {
            Some(fam) => may_sign(&fam, &signer, subject.as_ref(), owner.as_ref(), &f),
            None => reads("p", cell(case.at("cell")), &signer, subject.as_ref(), owner.as_ref(), &f),
        };
        let got = show(got);
        let want = case.at("want").s();
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("{name}: {got}, want {want}");
        }
    }
    report("who may sign a row of a family (check_signers.py case table)", n, bad);
    assert_eq!(bad, 0);
}

/// The pinned table: every family of the placement table has a signer cell, and a cell that is not a rule names no
/// word (fail closed).
#[test]
fn signer_table_covers_every_family() {
    assert_eq!(SIGNER_RULE.len(), ciris_kernel::audience::FAMILIES.len());
    for ((p, _), (q, _)) in SIGNER_RULE.iter().zip(ciris_kernel::audience::FAMILIES.iter()) {
        assert_eq!(p, q);
    }
    let rules = SIGNER_RULE.iter().filter(|(_, c)| matches!(c, SignerCell::Rule(_))).count();
    assert!(rules > 0 && rules < SIGNER_RULE.len());
}

fn shape_word(r: Result<(), ciris_kernel::signers::ShapeRefusal>) -> Vec<String> {
    match r {
        Ok(()) => vec!["ok".to_string()],
        Err(e) => vec!["refuse".to_string(), e.as_str().to_string()],
    }
}

/// One row's shape by family (`location_door`, `score_door`, `ownership_door`) against `check_row_shape.py` (fixture `row_shape.json`).
#[test]
fn row_shape_replay() {
    let fx = fixture("row_shape.json");
    let (mut n, mut bad) = (0, 0);
    assert_eq!(fx.at("bound").i() as u64, ciris_kernel::signers::LOCATION_PROOF_MAX_RESOLUTION);
    for c in fx.at("location").arr() {
        let name = |k: &str| c.at(k).opt_s();
        let (a, i, s) = (name("author"), name("iss"), name("sub"));
        let stated = if c.at("stated").is_null() { None } else { Some(c.at("stated").i() as u64) };
        let got = shape_word(location_door(c.at("cell_id").s(), stated, a.as_ref(), i.as_ref(), s.as_ref()));
        n += 1;
        if got != c.at("want").strs() {
            bad += 1;
            eprintln!("{}: crate {got:?}, fixture {:?}", c.at("name").s(), c.at("want").strs());
        }
    }
    for c in fx.at("score").arr() {
        let fam = c.at("family").opt_s();
        let got = shape_word(score_door(
            fam.as_deref(),
            c.at("is_score").b(),
            &c.at("signers").strs(),
            &c.at("subjects").strs(),
            c.at("cites_grant").b(),
        ));
        n += 1;
        if got != c.at("want").strs() {
            bad += 1;
            eprintln!("{}: crate {got:?}, fixture {:?}", c.at("name").s(), c.at("want").strs());
        }
    }
    for c in fx.at("ownership").arr() {
        let (fam, purpose, dim, scope) =
            (c.at("family").opt_s(), c.at("purpose").opt_s(), c.at("dimension").opt_s(), c.at("cohort_scope").opt_s());
        let got = shape_word(ownership_door(
            fam.as_deref(),
            c.at("row_type").s(),
            purpose.as_deref(),
            dim.as_deref(),
            scope.as_deref(),
        ));
        n += 1;
        if got != c.at("want").strs() {
            bad += 1;
            eprintln!("{}: crate {got:?}, fixture {:?}", c.at("name").s(), c.at("want").strs());
        }
    }
    report("one row's shape by family (check_row_shape.py)", n, bad);
    assert_eq!(bad, 0);
}
