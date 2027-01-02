//! Criterion 6 of the 1.0 freeze (ROADMAP.md section 9): every refusal a typed token. Every type that serves a refusal
//! token has a test here: each variant's `as_str` is a token of the Constitution's list (`evidence/refusal_tokens.tsv`,
//! read by `tools/refusal_tokens.py`) or a token the crate names as its own (`evidence/crate_own_tokens.tsv`: by token,
//! or by type `module::Type`), and no two variants of a type serve one token unless the type says they are one reading.

use std::collections::BTreeSet;
use std::path::Path;

fn read(name: &str) -> Vec<Vec<String>> {
    let p = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").join(name);
    let s = std::fs::read_to_string(&p).unwrap_or_else(|e| panic!("{}: {e}", p.display()));
    s.lines().skip(1).map(|l| l.split('\t').map(str::to_string).collect()).collect()
}

/// Whether `token`, served by type `ty` (`module::Type`), is the text's or the crate's own.
pub fn allowed(ty: &str, token: &str) -> bool {
    let listed: BTreeSet<String> = read("evidence/refusal_tokens.tsv").into_iter().map(|r| r[0].clone()).collect();
    if listed.contains(token) {
        return true;
    }
    read("evidence/crate_own_tokens.tsv").iter().any(|r| r[0] == token || r[0] == ty)
}

/// Every token of `tokens` is allowed for `ty`; the tokens of the type differ unless `repeats` says otherwise.
pub fn every(ty: &str, tokens: &[&str], repeats: bool) {
    for t in tokens {
        assert!(
            allowed(ty, t),
            "{ty} serves `{t}`: not in the Constitution's list and not in evidence/crate_own_tokens.tsv"
        );
    }
    if !repeats {
        let set: BTreeSet<&&str> = tokens.iter().collect();
        assert_eq!(set.len(), tokens.len(), "{ty}: two variants serve one token");
    }
}

#[test]
fn the_tokens_of_the_typed_no_token_enums_are_named() {
    use ciris_kernel::{consent_state, held, held_view, ops, seat, signers, suites, tables, trust_rows, window};
    every(
        "consent_state::NotGranted",
        &[
            consent_state::NotGranted::Ended.as_str(),
            consent_state::NotGranted::Revoked(vec![]).as_str(),
            consent_state::NotGranted::Expired(vec![]).as_str(),
            consent_state::NotGranted::NotCovered.as_str(),
            consent_state::NotGranted::None.as_str(),
        ],
        false,
    );
    every("held::Refused", &[held::Refused::Duplicate.as_str(), held::Refused::NotWellFormed.as_str()], false);
    let m = held::Mismatch { prefix: 0, id: Some(1u32), what: "kept" };
    assert_eq!(m.as_str(), "kept");
    every(
        "held_view::CheckpointError",
        &[
            held_view::CheckpointError::<u32>::Version(1).as_str(),
            held_view::CheckpointError::<u32>::NotCanonical.as_str(),
            held_view::CheckpointError::<u32>::Truncated.as_str(),
            held_view::CheckpointError::<u32>::Missing(1).as_str(),
            held_view::CheckpointError::<u32>::Differs(1).as_str(),
        ],
        false,
    );
    every("ops::Tie", &[ops::Tie.as_str()], false);
    every(
        "seat::OwnerSplit",
        &[
            seat::OwnerSplit::<u32>::NoRows.as_str(),
            seat::OwnerSplit::<u32>::NoOwner(0).as_str(),
            seat::OwnerSplit::<u32>::Two(1, 2).as_str(),
        ],
        false,
    );
    every("seat::Rivals", &[seat::Rivals::<u32>(vec![1, 2]).as_str()], false);
    every(
        "seat::Liveness",
        &[seat::Liveness::Live.as_str(), seat::Liveness::Stalled { active: 1, m: 2 }.as_str()],
        false,
    );
    every(
        "seat::vote::RoomWait",
        &[seat::RoomWait::<u32>::NoHeads.as_str(), seat::RoomWait::<u32>::Missing(vec![1]).as_str()],
        false,
    );
    every("seat::vote::NoElection", &[seat::NoElection::NoCommunity.as_str(), seat::NoElection::NotLocked.as_str()], false);
    every(
        "signers::Refusal",
        &[
            signers::Refusal::FamilyUnknown.as_str(),
            signers::Refusal::SignerIsSubject.as_str(),
            signers::Refusal::NotTheSigner.as_str(),
        ],
        false,
    );
    every(
        "signers::Answer",
        &[
            signers::Answer::Admitted.as_str(),
            signers::Answer::Refused(signers::Refusal::NotTheSigner).as_str(),
            signers::Answer::Undecided("x").as_str(),
        ],
        false,
    );
    let sr = suites::SuiteRefused { kind: suites::Kind::Signature, why: suites::Why::NotInForce };
    assert_eq!(sr.as_str(), "suite_refused");
    every(
        "tables::LawWhy",
        &[
            tables::LawWhy::Unknown.as_str(),
            tables::LawWhy::Duplicate.as_str(),
            tables::LawWhy::NoRow.as_str(),
            tables::LawWhy::Disagrees.as_str(),
            tables::LawWhy::Unstated.as_str(),
        ],
        false,
    );
    let lr = tables::LawRefusal { table: "policy", row: String::new(), cell: "x", why: tables::LawWhy::Unstated };
    assert_eq!(lr.as_str(), "unstated");
    for u in [
        trust_rows::Unhonoured::NotHeld,
        trust_rows::Unhonoured::ClassNotTrusted,
        trust_rows::Unhonoured::Standing(trust_rows::NOT_AUTHORITY),
        trust_rows::Unhonoured::NotReached,
        trust_rows::Unhonoured::Lapsed,
    ] {
        assert_eq!(u.as_str(), u.word());
        assert!(allowed("trust_rows::Unhonoured", u.as_str()), "{}", u.as_str());
    }
    let pr = window::PolicyRefusal { cell: "cancel_over", why: window::Why::Local };
    assert_eq!(pr.as_str(), "local");
}
