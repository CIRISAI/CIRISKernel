//! Who may withdraw a row (CC 2.4.1.1, the table of rules 0 to 4): the one reading every lane folds onto.
//!
//! Before this module three copies read it and disagreed: [`crate::consent::may_withdraw`], the rule-1 and rule-2
//! reading inside [`crate::content::answers_named`], and the `gone` filter of [`crate::route::in_force`]. Each now
//! calls [`admits`]. What differs is only what each lane adds on top (consent's owner arms, ruled A3; route's
//! delegate and eviction presentations), and each says so where it adds it.
//!
//! [`admits`] asks, of a withdrawal `w` and its target `t`, over the caller's past, which rule admits it, as the
//! text says it:
//!
//! * **Rule 0**, the quorum of `t`'s family: `t` is cosigned ([`WithdrawRow::cosigned`]). Rules 1 to 4 do not reach
//!   it, and `w` is admitted only where the caller says it concluded as that quorum ([`WithdrawRow::quorum`]).
//!   Fail closed: no other row admits.
//! * **Rule 1**, the key that signed `t`: [`Parties::same_author`], any key of the author as the caller reads it.
//!   A vouch for a leaf (`mls:leaf_vouch`, told by [`WithdrawRow::family`]) is withdrawn by the key that signed it alone
//!   (CC 5.1), and rules 2 to 4 do not reach it.
//! * **Rule 2**, a key `t` names in `subject_key_ids`: matched by person ([`Parties::same_person`]), an
//!   affiliation barred ([`Parties::not_affiliation`]); `t` not on the kept list.
//! * **Rule 3**, a proxy for a party `t` names by canonical hash: [`Parties::proxy_live`], a live `delegates_to`
//!   chain to the hash with scope `consent_revocation`, in `w`'s past; `t` not kept; not suspended.
//! * **Rule 4**, a delegate of anyone in rules 1 to 3: [`Parties::delegate_live`], a live `delegates_to` from them
//!   with scope `consent_revocation` (Q1) in `w`'s past; the kept list binds the delegate as it binds them.
//!
//! **The kept list** ([`Parties::kept`]) bars rules 2 to 4 and a delegate of a party under 2 or 3; it never bars
//! the author (rule 1) or the author's delegate ("the kept list binds the delegate as it binds them"). A target on
//! the list that only a barred rule would admit is [`Refusal::Kept`].
//!
//! **Rule 3's suspension** (CC 3.3.14, Q3, pending the Constitution's ruling): a proxy for a hash is suspended while
//! two `identity:canonical_binding` rows for that hash by different keys are held ([`Parties::competing`]). The
//! default built is the fail-closed reading: any such pair suspends every proxy for the hash. **Q4**, pending: the
//! proxy's own `delegates_to` row stands for "established out of band"; no further row is read. **Q1**, pending: the
//! delegation of rule 4 must itself bear scope `consent_revocation` (what [`Parties::delegate_live`] answers on).
//! **Rule 5, the owner's withdrawal** ([`OWNER`]; CC 2.4.1.1 rule 5, Eric's ruling 2026-12-01; rc23): the owner of the
//! `agent` key that signed `T`, where the withdrawal names in `refs.head` an owner-binding of that key by its own
//! signer, the binding is in `T`'s own past, and at that head the signer is the key's one live owner and the only
//! granter in force ([`Parties::owner_at_head`]). It reaches every row rule 1 reaches, traces included;
//! one owner's act,
//! no count; no live binding or two owners is nobody; rule 0 keeps a cosigned row out; **the kept list binds it no more
//! than it binds rule 1** (the text: not barred); a named party still contests and may keep its copy. A node's rows are
//! not reached, and no delegation of it is built under rule 4 (both unruled). Consent keeps its own A3 owner arm.
//!
//! **Owner-binding recovery** (TEXT + as shipped, CC 3.2; persist v61 `ownership_reclaim.rs`): against a live
//! owner-binding ([`WithdrawRow::owner_binding`]), rule 4 also admits a delegate whose `delegates_to` bears scope
//! `owner_binding_recovery` plus a `wa_adjudication_ref` to a concluded WA finding ([`Parties::owner_recovery`]).
//! The ordinary rule 4 (scope `consent_revocation`) stands beside it; nothing presented, nothing admitted.
//!
//! **A canonical binding admits nothing** (CC 3.3.14, CC 2.3.2.2: "not an admission rule"). Persist shipped
//! `identity:canonical_binding` as direct rule-2 authority; the text wins. No path here admits by a binding: rule 3
//! admits by the proxy's `delegates_to`, and bindings are read only by [`Parties::competing`], to suspend it.
//!
//! **Waiting.** A delegation row that the past cannot place relative to `w` makes the answer [`Refusal::Wait`] with
//! the row to fetch, where no rule admits; a rule that admits wins over a wait. [`Refusal::NotAdmitted`] is the
//! Constitution's `federation_withdraws_not_admitted`. Where several rows are pending, the wait names the LEAST id.
//!
//! **Which rule admitted it.** [`Admitted`] names the row retracted and the rule (0 to 4), which CC 2.4.1.1 says a
//! substrate SHOULD record; [`crate::content::answers_named`] carries it on the retraction's answer.
//!
//! **What the signer keeps (Q5).** A named party's withdrawal takes the row out of every audience, but the signer
//! MAY keep the withdrawn row and its `withdraws` together at `cohort_scope` `self`, and so may a named party that
//! held it. A host's byte cut on a withdrawal (a node's own storage choice) NEVER reaches that self-kept copy: the cut
//! is of the row's served audience copies, and the copy at scope `self` is the signer's own, served to nobody and
//! counted toward no score, standing or grant. A deletion DUTY does reach it: the keep "gives way to every duty to
//! delete" (CC 2.4.1.1, "What the signer keeps"): a committed deletion window (D1), a decay protocol, or a legal duty.
//! A takedown is different: a moderator never `withdraws` a member's content (the member's words
//! are theirs to take back), it issues a `takedown_notice` (CC 4.5.3, CC 4.5.5), which is a tombstone, and a
//! tombstone cuts bytes. [`taken_down`] reads which takedown notices are in force against a content row, by
//! [`crate::seat::act_in_force`]; the host's byte cut follows the takedown, not the withdrawal.
//!
//! Gaps, named: a proxy's own delegate (a rule-4 delegate of a rule-3 party) is read only through the chain
//! [`Parties::proxy_live`] reports; a trace's "only the signer withdraws" and the kept list's classes are the
//! caller's ([`Parties::same_author`], [`Parties::kept`]).
//!
//! **The kept table** (0.6.10; [`KEPT`], [`kept`]). The kept list is the family model's `subject_may_withdraw` cell,
//! derived and pinned by `tools/family_placement.py` into `kept_table.rs`: a family's cell is `May` (a named party's
//! withdrawal reaches a row of it), `Barred` (it never does), a per-selector cell (arms by selector, `*` the rest), or
//! `Undecided` (a gap). [`kept`] answers for a row's family and the selectors it presents ([`WithdrawRow::selectors`]:
//! `act=group`, `leaf=lifecycle:foo`): **fail closed**, a gap, an unknown or tied family, a per-selector cell with no
//! selector presented, and a selector no arm and no `*` arm names are all kept. An arm's key is a conjunction `a & b` of
//! terms `name=alt|alt`; a `{x}` in an alternative matches one `:` segment. Of several selectors a row is kept if ANY
//! resolves to kept. [`admits`] reads the table beside [`Parties::kept`]: either bars rules 2 to 4, never the author. A
//! row whose [`WithdrawRow::family`] is `None` (the default) reads the caller's list alone, as before.
//!
//! **A kept copy** ([`keeps_copy`]; persist K25, CC C20): a node's copy of a row is the signer's or a named party's own
//! `self` copy where the node's key is the signer, a key of the signer's person ([`Parties::same_author`]), a key the row
//! names or a key of a named party's person ([`Parties::same_person`]; an affiliation's key is no party). That copy keeps
//! its disclosures and serves them to no one; any other node's copy is not the signer's to keep.
//!
//! The reference is `models/causal_kernel/withdraws.py`, checked by `check_withdraws.py`; `tests/withdraws.rs`
//! replays its case table (`tests/fixtures/withdraws.json`).

use crate::conferral::Past;
use crate::cut::CutSpec;
use crate::layers::Concluded;
use crate::seat::{self, SeatKind, SeatLaw, SeatRow};
use alloc::collections::BTreeSet;
use alloc::string::String;
use alloc::vec::Vec;
use core::fmt::Debug;

use crate::audience::family_of;

#[rustfmt::skip]
#[path = "kept_table.rs"]
mod table;
pub use table::KEPT;

/// A family's `subject_may_withdraw` cell (the family model, CC 2.4.1.1).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WithdrawCell {
    /// True: a named party's withdrawal reaches a row of the family (not kept).
    May,
    /// False: it never does (kept).
    Barred,
    /// Per selector: arms `(selector, may)` in the model's order, `*` the rest.
    PerSelector(&'static [(&'static str, bool)]),
    /// A gap: no default is taken, and the row is kept.
    Undecided,
}

/// Whether one `name=alt|alt` term of an arm matches a presented selector.
fn term_matches<S: AsRef<str>>(term: &str, selectors: &[S]) -> bool {
    let (name, alts) = term.trim().split_once('=').unwrap_or((term.trim(), ""));
    selectors.iter().any(|sel| {
        let (n, v) = sel.as_ref().split_once('=').unwrap_or((sel.as_ref(), ""));
        n == name
            && alts.split('|').any(|alt| {
                let (mut a, mut b) = (alt.split(':'), v.split(':'));
                loop {
                    match (a.next(), b.next()) {
                        (None, None) => break true,
                        (Some(x), Some(y)) if x == y || (x.starts_with('{') && x.ends_with('}')) => {}
                        _ => break false,
                    }
                }
            })
    })
}

/// Whether the cell bars a named party's withdrawal of a row presenting `selectors` (see the module): true is kept.
pub fn read_cell<S: AsRef<str>>(cell: &WithdrawCell, selectors: &[S]) -> bool {
    match cell {
        WithdrawCell::May => false,
        WithdrawCell::Barred | WithdrawCell::Undecided => true,
        WithdrawCell::PerSelector(arms) => {
            if selectors.is_empty() {
                return true;
            }
            let hits: Vec<bool> = arms
                .iter()
                .filter(|(k, _)| *k != "*" && k.split(" & ").all(|t| term_matches(t, selectors)))
                .map(|(_, b)| *b)
                .collect();
            if !hits.is_empty() {
                return hits.iter().any(|may| !may);
            }
            arms.iter().find(|(k, _)| *k == "*").is_none_or(|(_, may)| !may)
        }
    }
}

/// Whether the family model keeps a row of `family` presenting `selectors`: a named party's withdrawal of it is barred
/// (rules 2 to 4; never the author's). Fail closed: an unknown or tied family is kept. See the module.
pub fn kept<S: AsRef<str>>(family: &str, selectors: &[S]) -> bool {
    match family_of(family).and_then(|(p, _)| KEPT.iter().find(|(q, _)| q == p)) {
        None => true,
        Some((_, cell)) => read_cell(cell, selectors),
    }
}

/// Whether `node`'s copy of `row` is the signer's or a named party's own `self` copy (persist K25, CC C20): see the
/// module. It keeps its disclosures and serves them to no one.
pub fn keeps_copy<R: WithdrawRow>(row: &R, node: &R::Key, who: &Parties<'_, R::Key, R::Id>) -> bool {
    (who.same_author)(row.signer(), node)
        || row.subjects().iter().any(|n| (who.not_affiliation)(n) && (n == node || (who.same_author)(n, node)))
}

/// The family of a vouch for a leaf: only the key that signed one withdraws it (CC 5.1).
pub(crate) const LEAF_VOUCH: &str = "mls:leaf_vouch";

/// A row as [`admits`] reads it, the withdrawal or its target. The caller has verified and decoded it.
pub trait WithdrawRow {
    /// The row's digest.
    type Id: Ord + Clone + Debug;
    /// A key id.
    type Key: Ord + Clone + Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// The key that signed it.
    fn signer(&self) -> &Self::Key;
    /// On a target: the keys it names in `subject_key_ids`, a key or a canonical hash. Empty where the caller does
    /// not say.
    fn subjects(&self) -> &[Self::Key] {
        &[]
    }
    /// On a target: it carries `additional_scrubs[]` (CC 2.4, rule 0). `false` where the caller does not say.
    fn cosigned(&self) -> bool {
        false
    }
    /// On a withdrawal: it is cosigned under the target's `consensus_protocol` and concluded as that quorum (rule
    /// 0), the caller's reading of the quorum. `false` where the caller does not say.
    fn quorum(&self) -> bool {
        false
    }
    /// On a target: its signer is an `agent` key, the caller's agent reading (`registered_agents`); a node's rows are
    /// never reached by rule 5. `false` where the caller does not say.
    fn agent(&self) -> bool {
        false
    }
    /// On a withdrawal: the head it names in `refs.head`. `None` where the caller does not say (rule 5 admits nothing).
    fn head(&self) -> Option<&Self::Id> {
        None
    }
    /// On a target: it is a live owner-binding (CC 3.2), the row rule 4's recovery path reaches
    /// ([`Parties::owner_recovery`]).
    /// `false` where the caller does not say.
    fn owner_binding(&self) -> bool {
        false
    }
    /// On a target: its family name, read for the kept table ([`kept`]). `None` where the caller does not say: only
    /// [`Parties::kept`] bars, and a vouch for a leaf (`mls:leaf_vouch`) is not told apart.
    fn family(&self) -> Option<&str> {
        None
    }
    /// On a target: the selectors it presents for a per-selector kept cell (`act=group`, `leaf=lifecycle:foo`). Empty
    /// where the caller does not say.
    fn selectors(&self) -> &[alloc::string::String] {
        &[]
    }
}

/// The rule number of the owner's withdrawal: CC 2.4.1.1 rule 5 (Eric's ruling 2026-12-01; rc23), as shipped in
/// persist v51.0.0 `admission.rs`.
pub const OWNER: u8 = 5;

/// Who the parties of a withdrawal are: the caller's readings, over `w`'s past.
pub struct Parties<'a, K, I> {
    /// The key is not an affiliation's (CC 2.4.1.1: an affiliation withdraws no statement about itself), nor the
    /// room's count's. This is no personhood test: a person's key passes, and so does a keyed agent's (an agent
    /// named in peer speech retracts it). `false` bars the key's withdrawals under rules 2 and 4.
    pub not_affiliation: &'a dyn Fn(&K) -> bool,
    /// The two keys are keys of one party (a person, or an agent): the party a row names by one key withdraws by
    /// the other. Rule 2 only.  Read a device as for rule 1, at the withdrawal row ([`crate::seat::author_person_at`]).
    pub same_person: &'a dyn Fn(&K, &K) -> bool,
    /// Rule 1: the second key (the withdrawal's signer) is a key of the first's author (the target's signer). The
    /// key itself, and any other key of the member, as the caller reads the member: a device by who it signed for AT the
    /// withdrawal row ([`crate::seat::author_person_at`]), never by the member's live keys, so a device that ended itself
    /// after the withdrawal still withdrew for its member.
    pub same_author: &'a dyn Fn(&K, &K) -> bool,
    /// Rule 3: `proxy_live(hash, signer)` is the live `delegates_to` row from the canonical hash (a subject the row
    /// names) to the signer whose scope includes `consent_revocation`, over the caller's reading; `None` for none.
    pub proxy_live: &'a dyn Fn(&K, &K) -> Option<I>,
    /// Rule 4: `delegate_live(from, signer)` is the live `delegates_to` row from `from` (the author, or a named
    /// party) to the signer bearing scope `consent_revocation` (Q1); `None` for none.
    pub delegate_live: &'a dyn Fn(&K, &K) -> Option<I>,
    /// Rule 4 against a live owner-binding, **TEXT + as shipped** (CC 3.2 owner-binding recovery; persist v61
    /// `ownership_reclaim.rs`): `owner_recovery(from, signer)` is the live `delegates_to` row from `from` (the author,
    /// or a named party) to the signer whose scope is `owner_binding_recovery` AND that carries a `wa_adjudication_ref`
    /// to a concluded WA finding; the caller reads both. Read only where the target is an owner-binding
    /// ([`WithdrawRow::owner_binding`]), beside the ordinary rule 4 (scope `consent_revocation`). `None` for none,
    /// which fails closed until presented.
    pub owner_recovery: &'a dyn Fn(&K, &K) -> Option<I>,
    /// **Rule 5, the owner's withdrawal** ([`OWNER`]; CC 2.4.1.1 rule 5, Eric's ruling 2026-12-01; rc23):
    /// `owner_at_head(head, agent)` is the agent key's one live owner at the withdrawal's `refs.head` and EVERY live
    /// binding row of it there (one owner may hold several, say a room scope and a federation one), where that owner
    /// is the only granter in force: the caller reads it over the head's concluded past, as
    /// [`crate::seat::live_binding_at`] reads a binding at a row and never now, and passes its answer as it is (no
    /// second walk, no row picked). `None` for no live binding, two distinct owners or several granters. [`admits`]
    /// admits where the target's signer is an agent key ([`WithdrawRow::agent`]), the head is one of those rows
    /// ([`WithdrawRow::head`]), the owner is the signer and the head is in the target's own past. One owner's act; no
    /// delegation of it under rule 4 (unruled).
    pub owner_at_head: &'a dyn Fn(&I, &K) -> Option<(K, BTreeSet<I>)>,
    /// Rule 3's suspension (CC 3.3.14, Q3): two `identity:canonical_binding` rows for this hash by different keys
    /// are held. A proxy for a competing hash admits nothing.
    pub competing: &'a dyn Fn(&K) -> bool,
    /// The target is on the kept list (CC 2.4.1.1): it carries a class that a named party, a proxy or a delegate
    /// may not withdraw. The author is never barred.
    pub kept: &'a dyn Fn(&I) -> bool,
}

impl<K, I> Parties<'_, K, I> {
    /// Runs `f` over parties that read nothing: no key is an affiliation's, no two keys one party's, no author's
    /// other key, no proxy, no delegate, nothing competing and nothing kept. [`admits`] under it admits nothing
    /// but a quorum (rule 0); a caller that reads rule 1 itself (as [`crate::content::answers`] does) gets that
    /// rule from its own `same_author`.
    pub fn inert<T>(f: impl FnOnce(&Parties<'_, K, I>) -> T) -> T {
        let no = |_: &K| false;
        let none = |_: &K, _: &K| false;
        let no_row = |_: &K, _: &K| -> Option<I> { None };
        let no_id = |_: &I| false;
        let no_owner = |_: &I, _: &K| -> Option<(K, BTreeSet<I>)> { None };
        f(&Parties {
            not_affiliation: &no,
            same_person: &none,
            same_author: &none,
            proxy_live: &no_row,
            delegate_live: &no_row,
            owner_recovery: &no_row,
            owner_at_head: &no_owner,
            competing: &no,
            kept: &no_id,
        })
    }
}

/// A withdrawal that is admitted: the row it retracts and the rule that admitted it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Admitted<I> {
    /// The row the withdrawal retracts.
    pub target: I,
    /// The rule of CC 2.4.1.1's table that admitted it, 0 to 4 (the lowest that does).
    pub rule: u8,
}

/// Why a withdrawal is not admitted.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Refusal<I> {
    /// No rule admits it: `federation_withdraws_not_admitted`.
    NotAdmitted,
    /// The past cannot tell until the caller holds this row.
    Wait(I),
    /// Only a rule the kept list bars would admit it.
    Kept,
}

impl<I> Refusal<I> {
    /// The refusal's name in `models/causal_kernel/withdraws.py` and the fixture, and the reason reported for
    /// [`Refusal::NotAdmitted`] (`federation_withdraws_not_admitted`).
    pub fn as_str(&self) -> &'static str {
        match self {
            Refusal::NotAdmitted => "federation_withdraws_not_admitted",
            Refusal::Wait(_) => "wait",
            Refusal::Kept => "kept",
        }
    }
}

/// Notes a row the past cannot place: the answer waits on the least such row (F11; `withdraws.py` the same).
fn note_wait<I: Ord>(wait: &mut Option<I>, i: I) {
    if wait.as_ref().is_none_or(|w| i < *w) {
        *wait = Some(i);
    }
}

/// Whether the withdrawal `w` of `target` is admitted, and by which rule (CC 2.4.1.1), over `p`, the caller's
/// past. See the module for each rule and what the caller's readings are.
pub fn admits<R: WithdrawRow, P: Past<R::Id>>(
    w: &R,
    target: &R,
    p: &P,
    who: &Parties<'_, R::Key, R::Id>,
) -> Result<Admitted<R::Id>, Refusal<R::Id>> {
    let admitted = |rule| Ok(Admitted { target: target.id().clone(), rule });
    if target.cosigned() {
        return if w.quorum() { admitted(0) } else { Err(Refusal::NotAdmitted) };
    }
    let s = w.signer();
    // CC 5.1: a vouch for a leaf is withdrawn by the key that signed it, and by no other key, its person's included
    if target.family() == Some(LEAF_VOUCH) {
        return if s == target.signer() { admitted(1) } else { Err(Refusal::NotAdmitted) };
    }
    if (who.same_author)(target.signer(), s) {
        return admitted(1);
    }
    let kept = (who.kept)(target.id()) || target.family().is_some_and(|f| self::kept(f, target.selectors()));
    let mut barred = false;
    // the rows the past cannot place; the answer waits on the LEAST (deterministic, whatever order the rules read in)
    let mut wait: Option<R::Id> = None;
    let subjects = target.subjects();
    // rule 2: a key the target names, by person, no affiliation
    if (who.not_affiliation)(s) && subjects.iter().any(|n| n == s || (who.same_person)(n, s)) {
        if kept {
            barred = true;
        } else {
            return admitted(2);
        }
    }
    // a delegation row counts where it is in `w`'s past; where the past cannot tell, the answer waits
    let mut live = |d: Option<R::Id>| -> bool {
        let Some(d) = d else { return false };
        match p.in_past(&d, w.id()) {
            Ok(b) => b,
            Err(i) => {
                note_wait(&mut wait, i);
                false
            }
        }
    };
    // rule 3: a proxy for a hash the target names, not suspended
    for n in subjects.iter().filter(|n| !(who.competing)(*n)) {
        if live((who.proxy_live)(n, s)) {
            if kept {
                barred = true;
            } else {
                return admitted(3);
            }
        }
    }
    // rule 4: a delegate of the author (the kept list never binds the author, so nor the delegate), or of a named
    // party (the kept list binds the delegate as it binds the party; an affiliation's own id is nobody's to act for)
    if live((who.delegate_live)(target.signer(), s)) {
        return admitted(4);
    }
    if target.owner_binding() {
        // TEXT + as shipped: the recovery delegate of the author or of a named party, WA finding presented
        if live((who.owner_recovery)(target.signer(), s)) {
            return admitted(4);
        }
        for n in subjects.iter().filter(|n| (who.not_affiliation)(*n)) {
            if live((who.owner_recovery)(n, s)) {
                if kept {
                    barred = true;
                } else {
                    return admitted(4);
                }
            }
        }
    }
    for n in subjects.iter().filter(|n| (who.not_affiliation)(*n)) {
        if live((who.delegate_live)(n, s)) {
            if kept {
                barred = true;
            } else {
                return admitted(4);
            }
        }
    }
    // rule 5: the owner of the agent key that signed the target, the head naming its binding, in the target's past
    if let (true, Some(h)) = (target.agent(), w.head()) {
        if let Some((o, rows)) = (who.owner_at_head)(h, target.signer()) {
            if o == *s && rows.contains(h) {
                match p.in_past(h, target.id()) {
                    Ok(true) => return admitted(OWNER),
                    Ok(false) => {}
                    Err(i) => note_wait(&mut wait, i),
                }
            }
        }
    }
    match (barred, wait) {
        (true, _) => Err(Refusal::Kept),
        (false, Some(i)) => Err(Refusal::Wait(i)),
        (false, None) => Err(Refusal::NotAdmitted),
    }
}

/// A takedown notice in force that reaches a row, with what its basis requires and the digests it cuts.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct TakenDown<I> {
    /// The notice's id.
    pub id: I,
    /// What the notice's basis requires of a holder ([`seat::basis_requires`]).
    pub requires: seat::Requires,
    /// The digests of the row that the notice cuts: every digest the row commits to that the notice's content row commits to; all of the row's own where the
    /// notice names it.
    pub cut: Vec<String>,
}

/// The takedown notices in force that reach row `row` (CC 4.5.3, "The same bytes in two rooms": "A duty holder's notice counts for every row of the room it is
/// placed in that commits to the bytes it names, and for no row of another room"; #190), ascending by id: the notice that names the row (`of`), and a notice
/// placed in the row's room whose content row commits to a digest the row commits to ([`SeatRow::commits_to`]), later rows included: what rows a host holds
/// decides, and no arrival order is read. Each carries what its basis requires ([`seat::basis_requires`]). A row that is not held is reached only by the
/// notice that names it. The Python twin is `withdraws.takedowns`.
pub fn takedowns<R, S, T>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    row: &R::Id,
    own: Option<&R::Key>,
    lifts: &dyn Fn(&R::Id) -> Option<crate::moderation::LiftFacts<R::Key, T>>,
) -> Vec<TakenDown<R::Id>>
where
    R: SeatRow,
    S: CutSpec<R>,
    T: Ord + Copy + core::ops::Sub<Output = T>,
{
    let x = c.g.idx(row).map(|i| c.g.row(i));
    let mut out: Vec<TakenDown<R::Id>> = Vec::new();
    for n in c.cs().iter().copied().map(|i| c.g.row(i)) {
        if n.seat_kind() != SeatKind::TakedownNotice || !crate::moderation::in_force(c, law, spec, n.id(), own, lifts) {
            continue;
        }
        let named = n.of() == Some(row);
        let source = n.of().and_then(|o| c.g.idx(o)).map(|o| c.g.row(o));
        let cut: Vec<String> = match (x, source) {
            (Some(x), _) if named => x.commits_to().to_vec(),
            (Some(x), Some(s)) if n.obj().is_some() && n.obj() == x.room().or(x.obj()) => {
                x.commits_to().iter().filter(|d| s.commits_to().contains(d)).cloned().collect()
            }
            _ => Vec::new(),
        };
        if named || !cut.is_empty() {
            out.push(TakenDown {
                id: n.id().clone(),
                requires: seat::basis_requires(n.family_param().map(|w| w.as_ref())),
                cut,
            });
        }
    }
    out.sort_by(|a, b| a.id.cmp(&b.id));
    out
}

/// The takedown notices in force against content row `content`, by id: the held, concluded
/// [`SeatKind::TakedownNotice`] rows whose [`SeatRow::of`] is the row, that [`seat::act_in_force`] reads in force
/// (concluded, its signer's standing live, not reconsidered, not lifted). A moderator never `withdraws` a member's
/// row; it takes it down (CC 4.5.3, CC 4.5.5), and a host cuts the bytes of a row for which this is not empty.
/// That cut does not reach a self-kept copy of a `withdraws` (module, Q5): a takedown is a tombstone.
pub fn taken_down<R, S, T>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    content: &R::Id,
    own: Option<&R::Key>,
    lifts: &dyn Fn(&R::Id) -> Option<crate::moderation::LiftFacts<R::Key, T>>,
) -> Vec<R::Id>
where
    R: SeatRow,
    S: CutSpec<R>,
    T: Ord + Copy + core::ops::Sub<Output = T>,
{
    takedowns(c, law, spec, content, own, lifts).into_iter().map(|t| t.id).collect()
}
