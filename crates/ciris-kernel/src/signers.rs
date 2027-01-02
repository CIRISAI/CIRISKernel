//! **Who may sign a row of a family** (CC 3.1, the family model's `signer_rule` column): [`may_sign`].
//! `models/causal_kernel/signers.py`.
//!
//! The table is the family model's `signer_rule` cell per family (the Constitution's `manifests/family_model.json`),
//! derived and pinned by `tools/family_placement.py` into `signers_table.rs` ([`SIGNER_RULE`]), beside the placement
//! table it is read with. A cell is `{who} x via {none | delegates_to(...)} x conditions`. The kernel reads exactly the
//! words the pinned model uses ([`Who`]); a cell that is prose, a gap, or holds any other word, `via` or condition is
//! [`SignerCell::Undecided`], and [`may_sign`] answers [`Answer::Undecided`] naming the family pattern: **never a
//! default, and never admitted**. An unrecognised word is therefore fail closed in the generator, and a family that no
//! pattern matches (or two tie on) is [`Refusal::FamilyUnknown`], as for [`crate::blind::admits`].
//!
//! The words, each a reading of facts the caller presents ([`SignerFacts`]; the crate reads no payload):
//!
//! | word | the signer may sign when |
//! |---|---|
//! | `self` | the row is about no other party: no subject, or the signer is the subject (the row's `attested_key_id` is its own key) |
//! | `owner_of_subject` (also written `owner_of_subject(for_key_id)`: the parenthesis names the payload member the subject is read from, the caller's) | the signer is the subject's one owner as the caller reads it (the seat lane's owner reading) |
//! | `seat_role(duty)` | the signer holds the seat for the duty (`holder`, `attest`, `moderate`, `wa`, `slash`, `takedown`, `serve`, `operator`, `infra:attest`) |
//! | `roster_member(at)` | the signer is on the roster at the row's own head |
//! | `minter` | the signer minted the content or stream (the pinned model has it only in a cell with another reading in prose, so that cell is undecided) |
//! | `steward` | the signer is the trust root's steward |
//! | `any_registered` | the signer is a registered key |
//!
//! A list of words is any of them. `via` `delegates_to(args)` also admits a delegate of such a signer where the caller
//! reads a live delegation for those arguments ([`SignerFacts::delegated`]); `none` admits none. The condition
//! `not_subject` refuses a signer that is the subject, a delegate included. `adult`, `capacitated` and `not_author`
//! are in the model's vocabulary and in no cell: a cell that used one would be undecided here.
//!
//! **`key:revocation`** (CC 2.4.1.1, "Who may revoke a key"; a table cell from `v1.0-rc24-pre2`: `self`,
//! `owner_of_subject`). Two things the cell does not say, and a caller must:
//!
//! - The cell is wider than the rule. The owner "names its binding in `refs.head` and ends that binding only": that
//!   is the seat lane's reading (`SeatRow::key_revocation`), not this module's. [`Answer::Admitted`] for an owner says
//!   only that the owner may sign such a row.
//! - [`Refusal::NotTheSigner`] for this family is not a refusal at admission. "A revocation signed by any other key
//!   revokes nothing: it concludes nothing, `key_revocation_no_standing`." The row is admitted and no lane reads it:
//!   the key lane reads only the key's own revocation, and the seat lane only the owner's of the binding it names.
//!
//! No ranking and no clock: the answer is a function of the family and the facts, and with every fact held it does
//! not change when another row arrives. A fact that needs rows (the owner, the seat, the roster, the delegation) is
//! the caller's reading, over its own concluded past.

use crate::audience::family_of;

#[rustfmt::skip]
#[path = "signers_table.rs"]
mod table;
pub use table::SIGNER_RULE;

/// One word of a cell's `who`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Who {
    /// `self`.
    SelfKey,
    /// `owner_of_subject`.
    OwnerOfSubject,
    /// `seat_role(duty)`.
    SeatRole(&'static str),
    /// `roster_member(at)`.
    RosterMember,
    /// `minter`.
    Minter,
    /// `steward`.
    Steward,
    /// `any_registered`.
    AnyRegistered,
}

/// A cell's `via`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Via {
    /// `none`.
    None,
    /// `delegates_to(args)`: the arguments as the model states them (scope, depth, term, caps), the caller's to read.
    DelegatesTo(&'static str),
}

/// A cell the kernel reads: any of `who`, by `via`, under the condition.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct SignerRule {
    /// Any of these words admits.
    pub who: &'static [Who],
    /// Whether a delegate also admits.
    pub via: Via,
    /// The `not_subject` condition: the signer is not the subject.
    pub not_subject: bool,
}

/// A family's `signer_rule` cell.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SignerCell {
    /// A cell the kernel reads.
    Rule(SignerRule),
    /// Prose, a gap, or a word outside the vocabulary: no default is taken.
    Undecided,
}

/// Why a signer is refused.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// No family pattern matches the name, or two tie on it.
    FamilyUnknown,
    /// The family's cell has `not_subject` and the signer is the subject.
    SignerIsSubject,
    /// No word of the cell admits the signer, and no delegation does.
    NotTheSigner,
}

impl Refusal {
    /// The refusal's token. `family_unknown` is the text's `namespace_family_unregistered` under the crate's name (a
    /// rename owed); the text names no token for the others. `key_revocation_no_standing` (CC 2.4.1.1) is the text's
    /// word for [`Refusal::NotTheSigner`] in the revocation family only, where it is no refusal at admission.
    pub fn as_str(self) -> &'static str {
        match self {
            Refusal::FamilyUnknown => "family_unknown", // CC 3.1.7
            Refusal::SignerIsSubject => "signer_is_subject",
            Refusal::NotTheSigner => "not_the_signer",
        }
    }
}

/// The answer of [`may_sign`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Answer {
    /// The signer may sign a row of the family.
    Admitted,
    /// It may not.
    Refused(Refusal),
    /// The family's cell is not one the kernel reads: the family pattern. Nothing is admitted.
    Undecided(&'static str),
}

impl Answer {
    /// The answer's token: `admitted`, `undecided`, or the refusal's ([`Refusal::as_str`]).
    pub fn as_str(&self) -> &'static str {
        match self {
            Answer::Admitted => "admitted",
            Answer::Refused(r) => r.as_str(),
            Answer::Undecided(_) => "undecided",
        }
    }
}

/// The facts about the signer the cell's words read, the caller's. The signer's identity against the subject and the
/// owner is read by [`may_sign`] from the keys it is given.
pub trait SignerFacts {
    /// The signer holds the seat for `duty`.
    fn seat_role(&self, duty: &str) -> bool;
    /// The signer is on the roster at the row's head.
    fn roster_member(&self) -> bool;
    /// The signer minted the content or stream.
    fn minter(&self) -> bool;
    /// The signer is the trust root's steward.
    fn steward(&self) -> bool;
    /// The signer is a registered key.
    fn registered(&self) -> bool;
    /// The signer is a live delegate for `delegates_to(args)` of a party that a word of the cell admits.
    fn delegated(&self, args: &str) -> bool;
}

/// Whether `signer` may sign a row of `family` about `subject` (the party the row is about, none for a row about no
/// one), whose owner is `owner_of_subject` as the caller reads it. See the module for each word.
pub fn may_sign<K: Eq>(
    family: &str,
    signer: &K,
    subject: Option<&K>,
    owner_of_subject: Option<&K>,
    facts: &impl SignerFacts,
) -> Answer {
    let Some((pattern, _)) = family_of(family) else { return Answer::Refused(Refusal::FamilyUnknown) };
    match SIGNER_RULE.iter().find(|(p, _)| p == pattern) {
        None => Answer::Refused(Refusal::FamilyUnknown),
        Some((p, cell)) => reads(p, *cell, signer, subject, owner_of_subject, facts),
    }
}

/// A cell read over the facts (the pattern names the family in an [`Answer::Undecided`]).
pub fn reads<K: Eq>(
    pattern: &'static str,
    cell: SignerCell,
    signer: &K,
    subject: Option<&K>,
    owner_of_subject: Option<&K>,
    facts: &impl SignerFacts,
) -> Answer {
    let SignerCell::Rule(rule) = cell else { return Answer::Undecided(pattern) };
    if rule.not_subject && subject == Some(signer) {
        return Answer::Refused(Refusal::SignerIsSubject);
    }
    let word = |w: &Who| match w {
        Who::SelfKey => subject.is_none_or(|s| s == signer),
        Who::OwnerOfSubject => owner_of_subject == Some(signer),
        Who::SeatRole(duty) => facts.seat_role(duty),
        Who::RosterMember => facts.roster_member(),
        Who::Minter => facts.minter(),
        Who::Steward => facts.steward(),
        Who::AnyRegistered => facts.registered(),
    };
    let delegated = matches!(rule.via, Via::DelegatesTo(a) if facts.delegated(a));
    if rule.who.iter().any(word) || delegated {
        Answer::Admitted
    } else {
        Answer::Refused(Refusal::NotTheSigner)
    }
}
