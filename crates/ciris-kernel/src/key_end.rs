//! A key's own end (KERNEL.md section 5, "Two notions of time"; CC 2.7.5): `key_end.py`.
//!
//! A key record states its own end (`valid_until`), read from the record alone. A key is live while one of
//! its own records covers now and it has not revoked itself; no row of another key enters that reading
//! (`KeyEnd.lean`). A renewal is a further record of the same key that names its earlier record, and counts
//! whenever it was signed. A rotation names the old key's record and carries the old key's signature. A row
//! of an ended key that no live row has in its past lapses and counts in no answer. A revocation never lapses.
//!
//! The only instants compared are one key's own. Nothing is ranked by an instant or a digest.

use crate::graph::Bits;
use crate::layers::{Concluded, Past};
use crate::seat::{SeatKind, SeatRow};
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// Whether a record must, must not, or may state an end. The caller reads it from the record alone: CC
/// 2.4.1.1 requires one for a `node` or `agent` key outside a private room, and forbids one for a person's
/// own key and an accord holder's.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum EndRule {
    /// The record must state an end.
    Required,
    /// The record must not state one.
    Forbidden,
    /// It may.
    Optional,
}

/// The fields of a key's records and statements.
pub trait KeyEndRow: Row {
    /// An instant, in any one unit the caller uses throughout.
    type T: Ord + Copy + core::ops::Sub<Output = Self::T>;
    /// For a key record: the key, its from, its until, the old key (rotation), the old key's instant, the
    /// signatures carried and whether an end is required.
    fn record(&self) -> Option<Record<'_, Self::Key, Self::T>> {
        None
    }
    /// For a statement (an attestation or an edge): its instant and the record it names as its cover.
    fn statement(&self) -> Option<(Self::T, &Self::Id)> {
        None
    }
    /// For a revocation: the key and its `revoked_after`, `None` where the revocation states none. An absent
    /// `revoked_after` is REVOKE-ALL (CC 2.4.1.1: "Absent member = revoke-all", "every row the key signed is then
    /// void"): no row the key signed alone counts, in the revocation's past or not, and the key is never live; a voice in a
    /// count stands in the revocation's past or in an act that is settled or acknowledged ([`counts_for`]). Where a key
    /// carries several revocations the effective bound is their minimum, an absent one sorting as negative infinity
    /// (a later revocation may lower the bound and never raise it): the key lane's revocation reading and [`ends`] read every revocation
    /// held, so no revocation raises what another lowered. An adapter that cannot state an absent bound presented a
    /// number for every revocation, which answers as before.
    fn revocation(&self) -> Option<(&Self::Key, Option<Self::T>)> {
        None
    }
    /// The row's own signed instant, where it states one: a statement's, or a seat row's (read by [`counts`] and
    /// [`counts_by`] against a self-revocation's `revoked_after`). A row stating no instant is judged by its past
    /// alone: the `revoked_after` reaches only rows that state one. **Default: a statement's instant only**, so a
    /// caller presenting seat rows to a [`KeyReading`] overrides this to give each row its signed instant (the
    /// model, `key_end.instant`, reads every row's `at`, as the crate's test adapter does); left at the default, a
    /// seat row is cut by a revocation only where it is not in the revocation's past.
    fn instant(&self) -> Option<Self::T> {
        self.statement().map(|s| s.0)
    }
    /// For a counted removal of one key (the act a person's self roster evicts a key by, or voids a rotation by):
    /// the key it removes. Only an id of [`KeyReading::roster`] (the roster's own concluded acts,
    /// [`crate::seat::self_roster_ends`]) is read. Default: none.
    fn roster_end(&self) -> Option<&Self::Key> {
        None
    }
    /// The keys whose signatures a row carries beside its signer's (a seat row's cosigners): with the signer, the
    /// keys whose own line the row is on (a reader's own rows, [`counts_for`]). Default: none.
    fn cosigned_by(&self) -> &[Self::Key] {
        &[]
    }
}

/// A key record, as [`KeyEndRow::record`] gives it.
#[derive(Clone, Copy, Debug)]
pub struct Record<'r, K, T> {
    /// The key.
    pub key: &'r K,
    /// Its own signed instant.
    pub from: T,
    /// Its stated end, if any.
    pub until: Option<T>,
    /// For a rotation, the old key.
    pub succ_of: Option<&'r K>,
    /// For a rotation, the old key's own instant on it.
    pub at_old: Option<T>,
    /// The keys whose signatures it carries.
    pub sigs: &'r [K],
    /// Whether it must, may or must not state an end.
    pub end: EndRule,
}

/// Why a key record is refused at its door ([`well_formed_why`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WellFormedWhy {
    /// `key_record_out_of_window`: the record omits an end it must state, carries one it must not, or its end is over the ceiling (CC 2.6.1.8).
    OutOfWindow,
    /// `end_not_after_start`: its end is at or before its start (an equal end covers nothing, CC 2.6.2). The crate's own word.
    EndNotAfterStart,
    /// `signature_missing`: the record's own key, or a rotation's old key, is not among the signers. The crate's own word.
    SignatureMissing,
}

impl WellFormedWhy {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            WellFormedWhy::OutOfWindow => "key_record_out_of_window",
            WellFormedWhy::EndNotAfterStart => "end_not_after_start",
            WellFormedWhy::SignatureMissing => "signature_missing",
        }
    }
}

/// The door for a key record, read from the row alone, with the reason it is refused: the end it must or must not state and `until - from <= ceil`
/// (`key_record_out_of_window`), `from < until` (an equal end covers nothing, CC 2.6.2), and a rotation carrying the old key's signature beside the
/// new key's. The first break in that order of the checks is the one named. The text gives no order among them.
pub fn well_formed_why<R: KeyEndRow>(r: &R, ceil: R::T) -> Result<(), WellFormedWhy> {
    let Some(x) = r.record() else { return Ok(()) };
    match x.until {
        None => {
            if x.end == EndRule::Required {
                Err(WellFormedWhy::OutOfWindow)
            } else {
                Ok(())
            }
        }
        Some(u) => {
            if x.end == EndRule::Forbidden {
                return Err(WellFormedWhy::OutOfWindow);
            }
            if x.from >= u {
                return Err(WellFormedWhy::EndNotAfterStart);
            }
            if u - x.from > ceil {
                return Err(WellFormedWhy::OutOfWindow);
            }
            if let Some(old) = x.succ_of {
                if !x.sigs.contains(old) {
                    return Err(WellFormedWhy::SignatureMissing);
                }
            }
            if x.sigs.contains(x.key) {
                Ok(())
            } else {
                Err(WellFormedWhy::SignatureMissing)
            }
        }
    }
}

/// The door for a key record, read from the row alone: the end it must or must not state, `from < until` (an
/// equal end covers nothing, CC 2.6.2),
/// `until - from <= ceil`, and a rotation carrying the old key's signature beside the new key's.
/// One reading: [`well_formed_why`] names the break.
pub fn well_formed<R: KeyEndRow>(r: &R, ceil: R::T) -> bool {
    well_formed_why(r, ceil).is_ok()
}

/// The conclusion rule: a first record concludes; a renewal concludes when it names its own key's record;
/// a rotation when the old key's instant on it lies inside the old record it names; a statement when its
/// signer's instant lies inside the record it names. It never reads now.
pub fn conclude_rule<R: KeyEndRow>(p: &Past<'_, '_, R>) -> bool {
    let r = p.row();
    let prev: Vec<&R> = r.names().iter().filter_map(|n| p.get(n)).filter(|q| q.record().is_some()).collect();
    if let Some(x) = r.record() {
        match x.succ_of {
            None => {
                if r.names().is_empty() {
                    return true;
                }
                prev.first().is_some_and(|q| q.record().unwrap().key == x.key)
            }
            // the plain end rule (r114 TR2): a rotation is a row by the old key, so one with that key's own revocation
            // in its past is not the key's and concludes nothing (the seat lane's form: [`conclude_rule_with_seat`]).
            // A revocation NOT in its past is the retired-key rule's ([`ends`])
            Some(old) => {
                let g = p.graph();
                let revoked = p.ancestors().iter().any(|&i| {
                    let q = g.row(i);
                    q.signer() == old && q.revocation().is_some_and(|(rk, _)| rk == old)
                });
                !revoked
                    && prev.first().is_some_and(|q| {
                        let o = q.record().unwrap();
                        o.key == old && x.at_old.is_some_and(|a| crate::covers_at(Some(o.from), o.until, &a))
                    })
            }
        }
    } else if let Some((at, cover)) = r.statement() {
        match p.get(cover).and_then(|c| c.record()) {
            Some(c) => c.key == r.signer() && crate::covers_at(Some(c.from), c.until, &at),
            None => false,
        }
    } else {
        true
    }
}

/// [`conclude_rule`] for a store that holds the seat lane too: a rotation of `k` with `k`'s registered self-unseat
/// ([`crate::seat::registered_self_unseat`]) in its past concludes nothing either (r114 TR2). Like [`conclude_rule`] it
/// HOLDS every other row: the key view judges a signature on a seat row against the key's ends, whatever the seat lane
/// concludes, and the seat lane's revocation is read by its own shape (the key's lone act, [`crate::seat::registered_ends`]).
/// `key_end.RULE`.
pub fn conclude_rule_with_seat<R: KeyEndRow + SeatRow>(p: &Past<'_, '_, R>) -> bool {
    let r = p.row();
    if let Some(old) = r.record().and_then(|x| x.succ_of) {
        let g = p.graph();
        if p.ancestors().iter().any(|&i| crate::seat::registered_self_unseat(g.row(i), old)) {
            return false;
        }
    }
    conclude_rule(p)
}

/// The key records of `k` that state an end for it (the reference is `key_end.recs`). A record that states `user` or `accord_holder`
/// ([`EndRule::Forbidden`]) and has a machine's record of the same key ([`EndRule::Required`]: `node` or `agent`) in its OWN past states
/// no end and gives the key no term (`KEY_KIND.md` 5h; the Constitution's reading of 2026-12-30 of CC 8.3.4 "A key's kind across its
/// records"): it is skipped by [`live`], [`ended`] and [`greatest_end`]. Every other record of the key covers as its own bytes say,
/// whatever else is held and in whatever order the records came.
fn records<'c, R: KeyEndRow>(c: &'c Concluded<'_, R>, k: &R::Key) -> impl Iterator<Item = Record<'c, R::Key, R::T>> + 'c
where
    R::Key: 'c,
{
    let all: Vec<(usize, Record<'c, R::Key, R::T>)> =
        c.cs().iter().filter_map(|&i| c.g.row(i).record().map(|x| (i, x))).filter(|(_, x)| x.key == k).collect();
    let machine: Vec<usize> = all.iter().filter(|(_, x)| x.end == EndRule::Required).map(|&(i, _)| i).collect();
    all.into_iter()
        .filter(move |(i, x)| !(x.end == EndRule::Forbidden && machine.iter().any(|&m| c.g.in_past(m, *i))))
        .map(|(_, x)| x)
}

/// Whether key `k` has revoked itself by `now`: some self-revocation states no `revoked_after` (revoke-all, negative
/// infinity) or states one at or before `now`. That is the minimum of the bounds read against `now`: a later
/// revocation may lower the bound and never raise it.
fn revoked_by<R: KeyEndRow>(c: &Concluded<'_, R>, k: &R::Key, now: R::T) -> bool {
    c.cs().iter().any(|&i| {
        let r = c.g.row(i);
        r.signer() == k && r.revocation().is_some_and(|(rk, a)| rk == k && a.is_none_or(|a| now >= a))
    })
}

/// Whether key `k` is live at `now`: one of its own concluded records covers now, and it has not revoked
/// itself by now.
pub fn live<R: KeyEndRow>(c: &Concluded<'_, R>, k: &R::Key, now: R::T) -> bool {
    if revoked_by(c, k, now) {
        return false;
    }
    records(c, k).any(|x| crate::covers_at(Some(x.from), x.until, &now))
}

/// Whether key `k` has ended at `now`: no record of it states an end after now, or it revoked itself by now.
/// A record not yet begun is not ended.
pub fn ended<R: KeyEndRow>(c: &Concluded<'_, R>, k: &R::Key, now: R::T) -> bool {
    if revoked_by(c, k, now) {
        return true;
    }
    records(c, k).all(|x| x.until.is_some_and(|u| u <= now))
}

/// Whether concluded row `i` counts, by THE END RULE every count reads: a statement of key `k` counts only where it
/// is in the causal past of each of `k`'s own ends (its self-revocations, where also its own instant is before the
/// `revoked_after` `k` stated; and each rotation naming `k`'s record: a rotated holder speaks under its new key).
/// With no such end, a concluded statement counts: its instant inside the record it names is the holder's word,
/// bounded below by its own past (the licence term's residual and caller duty). Whether a live row cites it is
/// never read: a count reads no anchor (only content may be anchored by others' rows). A row that is no statement
/// counts where it concluded.
pub fn counts<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, i: usize) -> bool {
    if !c.all().get(i).copied().unwrap_or(false) {
        return false;
    }
    let r = c.g.row(i);
    if r.statement().is_none() {
        return true;
    }
    counts_with(c, i, r.signer(), &[], &BTreeSet::new(), &BTreeSet::new())
}

/// THE END RULE for key `k`'s signature on concluded row `i` (a statement, or a seat row `k` signed or cosigned, held
/// in one causal order with `k`'s key lane), read with no reader's line: [`counts_for`] with none.
pub fn counts_by<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, i: usize, k: &R::Key) -> bool {
    counts_with(c, i, k, &[], &BTreeSet::new(), &BTreeSet::new())
}

/// Whether rotation `rot` (a concluded record rotating a key) is VOIDED by the person's self roster (T3): an id of
/// `roster` (the roster's own concluded acts) that removes the rotated-to key and cites the rotation (names it,
/// refs.also.cites). Voided, the rotation is no end of the old key and its successor does not stand; the old key is
/// restored exactly as it was (voiding is not removal). In a fork the roster's act names the one it voids. A one-key
/// roster cannot void (the residual).
pub fn voided<R: KeyEndRow>(c: &Concluded<'_, R>, rot: usize, roster: &BTreeSet<R::Id>) -> bool {
    let r = c.g.row(rot);
    let Some(x) = r.record() else { return false };
    roster.iter().filter_map(|e| c.g.idx(e)).any(|e| {
        let q = c.g.row(e);
        q.roster_end() == Some(x.key) && q.names().contains(r.id())
    })
}

/// The self roster's voids of a rotation of `k` (ids of `roster`, as [`voided`] reads them) where a revocation of `k`
/// (either form) is held: together they are `k`'s end against every later rotation of `k` that does not have the void
/// in its past (TR1v2, ruled on r118). `key_end.closing_voids`.
pub fn closing_voids<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, k: &R::Key, roster: &BTreeSet<R::Id>) -> Vec<usize> {
    let revoked = c.cs().iter().any(|&q| {
        let r = c.g.row(q);
        (r.signer() == k && r.revocation().is_some_and(|(rk, _)| rk == k)) || crate::seat::registered_self_unseat(r, k)
    });
    if !revoked {
        return Vec::new();
    }
    let rots: Vec<usize> =
        c.cs().iter().copied().filter(|&e| c.g.row(e).record().is_some_and(|x| x.succ_of == Some(k))).collect();
    roster
        .iter()
        .filter_map(|e| c.g.idx(e))
        .filter(|&e| {
            let q = c.g.row(e);
            rots.iter().any(|&r| {
                let rr = c.g.row(r);
                rr.record().is_some_and(|x| q.roster_end() == Some(x.key)) && q.names().contains(rr.id())
            })
        })
        .collect()
}

/// How an end of a key reaches the statements the key signed ([`ends`], [`key_ends`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reach<T> {
    /// A rotation, the roster's void of a rotation, or a seat-lane revocation: judged by the end's causal past alone.
    Past,
    /// A key-lane revocation stating `revoked_after`: a row counts where it is in the end's past and, where it states
    /// an instant, that instant is before this one.
    After(T),
    /// A key-lane revocation stating no `revoked_after`: REVOKE-ALL (CC 2.4.1.1). No row the key signed alone
    /// counts, in the revocation's past or not, and neither the reader's own line nor a final count keeps one; a voice in a
    /// count stands in its past, in a final count, or in an act the reader acknowledged.
    All,
}

/// Whether a revocation of key `k` (either form) is an end of `k` against `k`'s unvoided rotations `rots` (the
/// Constitution's ruling (1) on r114): none while a rotation stands, in the revocation's past or concurrent with it,
/// so the key's history counts. A rotation with the revocation in ITS past concludes nothing ([`conclude_rule`]), so
/// it is not among `rots`; the remedy the other way is the self roster's [`voided`]. `key_end.revocation_stands`.
pub fn revocation_stands(rots: &[usize]) -> bool {
    rots.is_empty()
}

/// Key `k`'s ends, as rows of `c`, each with how far back it reaches ([`Reach`]): its LIVENESS (G33:
/// only the key's own acts end it):
/// - its self-revocations, none while a rotation of `k` stands ([`revocation_stands`], ruled (1) on r114);
/// - every concluded rotation naming `k`'s record not [`voided`] by the person's self roster. Two rotations of one
///   key are a FORK of the key: both are ends of the old key, and neither successor stands until the self roster's
///   count settles which (voids one);
/// - for a rotated-to key, the roster's act voiding the rotation to it: its rows fall by the cut rule like any
///   ended key's.
///
/// An eviction from the person's self roster is NOT an end here: it ends the key AS A KEY OF THAT PERSON (G33), read
/// by the person map at each count's voices ([`crate::seat::Persons`], [`crate::seat::person_at`]), and a row the
/// key signs as itself is read as any unowned key's. The caller presents the person's self-roster rows.
///
/// The residual, stated: a person with ONE key (a self roster of one), whose key is stolen, cannot be told from the
/// thief: the thief can rotate or revoke it as the owner could, and no roster can void a rotation.
pub fn ends<R: KeyEndRow + SeatRow>(
    c: &Concluded<'_, R>,
    k: &R::Key,
    roster: &BTreeSet<R::Id>,
) -> Vec<(usize, Reach<R::T>)> {
    let mut rots: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&e| c.g.row(e).record().is_some_and(|x| x.succ_of == Some(k)) && !voided(c, e, roster))
        .collect();
    // TR1v2 (ruled on r118): once the roster has voided a rotation of k and a revocation of k is held, the void and
    // the revocation are k's end: a rotation of k without that void in its past retires nothing
    let closing = closing_voids(c, k, roster);
    rots.retain(|&r| closing.iter().all(|&v| c.g.in_past(v, r)));
    let mut out: Vec<(usize, Reach<R::T>)> = rots.iter().map(|&e| (e, Reach::Past)).collect();
    for &e in c.cs() {
        let q = c.g.row(e);
        if let Some((rk, ra)) = q.revocation() {
            if rk == k && q.signer() == k && revocation_stands(&rots) {
                out.push((e, ra.map_or(Reach::All, Reach::After)));
            }
        }
    }
    // the roster's void of a rotation to k ends k
    for e in roster.iter().filter_map(|e| c.g.idx(e)) {
        let q = c.g.row(e);
        if q.roster_end() == Some(k)
            && q.names()
                .iter()
                .filter_map(|n| c.g.idx(n))
                .any(|n| c.g.row(n).record().is_some_and(|x| x.succ_of.is_some() && x.key == k))
        {
            out.push((e, Reach::Past));
        }
    }
    out
}

/// Whether row `q` is key `k`'s revocation in the seat lane: an unseat of `k`'s `registered` seat over `k`, by `k`.
pub use crate::seat::registered_self_unseat;

/// THE ONE SET OF ENDS OF KEY `k`, for every reader of a key's ends (a count's voices and every signature the key
/// view reads; the person map's "a key of the person", through [`KeyView::revoked`]; a reader's own rows): the key
/// lane's ends ([`ends`]: its self-revocations, its unvoided rotations, the roster's void of a rotation to it) and
/// each CONCLUDED unseat of `k`'s `registered` seat by `k` itself (the seat lane's revocation; one that concluded
/// nothing ends nothing). r106 K1r, PG1, U2. `key_end.key_ends`.
pub fn key_ends<R: KeyEndRow + SeatRow>(
    c: &Concluded<'_, R>,
    k: &R::Key,
    roster: &BTreeSet<R::Id>,
) -> Vec<(usize, Reach<R::T>)> {
    let mut out = ends(c, k, roster);
    // the seat lane's revocation ordered against k's rotations by the same rule (r110 RK2, r114): revocation_stands
    let rots: Vec<usize> =
        out.iter().map(|&(e, _)| e).filter(|&e| c.g.row(e).record().is_some_and(|x| x.succ_of == Some(k))).collect();
    for e in crate::seat::registered_ends(c, k, &|_| revocation_stands(&rots)) {
        if !out.iter().any(|&(x, _)| x == e) {
            out.push((e, Reach::Past));
        }
    }
    out
}

/// THE ONE READING OF "key `k` has revoked itself" over the concluded set `c`, in either lane (the revocations among
/// [`key_ends`]: a key-lane revocation, a concluded seat-lane unseat of `k`'s `registered` seat), at the instant `at`
/// the caller reads. A key-lane revocation takes effect at its own `revoked_after` (CC 2.4.1.1: "A key's own end"):
/// at an instant before it the key is still live ([`live`], [`record_in_force`] read the same bound); a seat-lane
/// revocation states none and takes effect from the first. With `at` `None` (no instant: a reading of the whole set)
/// any revocation counts. A rotation that stands in the way of a revocation ([`revocation_stands`]) leaves none; the
/// roster's voids and rotations are not revocations. Every owner and holder reading in [`crate::seat`]
/// ([`crate::seat::live_owner`], [`crate::seat::live_binding_at`], [`crate::seat::live_holders`],
/// [`crate::seat::nodes_of`], [`crate::seat::live_roster`]) reads this and nothing else. `key_end.revoked_at`.
pub fn revoked_at<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, k: &R::Key, at: Option<R::T>) -> bool {
    key_ends(c, k, &BTreeSet::new()).into_iter().any(|(e, bound)| {
        let r = c.g.row(e);
        match r.revocation() {
            Some(_) => at.is_none_or(|t| match bound {
                Reach::After(a) => t >= a,
                _ => true,
            }),
            None => registered_self_unseat(r, k),
        }
    })
}

/// Whether key `k` has revoked itself in either lane among the concluded rows `rows` of `c` (read over those rows
/// alone, as the person map reads a count's past): [`revoked_at`] over them, with no instant. Rotations and the
/// roster's voids are the roster's to settle. `key_end.revocations`.
pub fn revoked_in<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, k: &R::Key, rows: &[usize]) -> bool {
    let sub = Concluded::with(c.g.sub(rows.iter().map(|&i| c.g.row(i))), None);
    revoked_at(&sub, k, None)
}

/// The keys of `ks` that have revoked themselves among the concluded rows `rows` of `c` ([`revoked_in`] for each, the
/// rows' graph built once). What [`crate::seat::members_at_row`] reads at a row's own past.
pub fn revoked_among<R: KeyEndRow + SeatRow>(
    c: &Concluded<'_, R>,
    ks: &BTreeSet<R::Key>,
    rows: &[usize],
) -> BTreeSet<R::Key> {
    let sub = Concluded::with(c.g.sub(rows.iter().map(|&i| c.g.row(i))), None);
    ks.iter().filter(|k| revoked_at(&sub, k, None)).cloned().collect()
}

/// THE END RULE read for a reader (A KEY END IS A CUT, CC 2.4.1.1): key `k`'s signature on concluded row `i` counts
/// where, against each of `k`'s ends `e`, (a) `i` is in `e`'s past (and, where `e` states a moment and `i` states an
/// instant, `i`'s is before it); or (b), for the reader:
/// * a VOICE in a count (`i` is a row a group counts, a cosignature, a ballot, a decline, an answer, a landing) under
///   the key's OWN revocation only as part of a counted ACT the reader acknowledged before it held `e`: a row the reader
///   signed over the act's object is the act, or has it in its past, without `e` there (CC 2.7.8: "An acknowledgement of
///   a head keeps each counted act in that head's past that the reader did not already hold void"). Neither a stated
///   moment nor holding the voice first spares it;
/// * a voice under any other end (a rotation, the roster's void) where the reader took it up: one of its own rows
///   ([`own_row`]) is `i` or has `i` in its past, without `e` there;
/// * a row the key signed ALONE (a key grant, a consent, an attestation, a withdrawal) where the reader held it before
///   it held `e`, taken up as above or by the store's word ([`crate::seat::SeatRow::held_first`], asked with the
///   revocation or rotation as `end`), and, where `e` states a moment, `i`'s own instant is before it (a row that states
///   none then stands only in `e`'s past);
///
/// or (c) `i` is part of a count FINAL BY ACKNOWLEDGEMENT (`final_`, the ids of the counts with n - t + 1 clean
/// receipts, [`crate::seat::final_by_ack`]): that count, or a row it names, and only a voice valid when cast: never one
/// whose end `e` is in the final count's own past. A final act is not reopened by a later cut. A revocation that states
/// no moment voids every row signed alone, whatever the reader held; a voice, an accepted seat and a founding record keep
/// (a), (b) and (c) under it. `roster`: the self roster's concluded acts ([`ends`]). No cite
/// is read.
///
/// The cost, stated: nobody can tell the thief from the owner, so a thief's vote in an act a reader acknowledged before
/// holding the end stands for that reader, and one in a final count stands for everyone; the remedy is the members'
/// later count reversing the act. Readers can differ on a count not yet final until receipts or a later count settle
/// it. A newcomer (a reader with no row) reads the plain cut and the final counts. Caller duty: an honest rotation or
/// revocation names the key's last rows.
pub fn counts_for<R: KeyEndRow + SeatRow>(
    c: &Concluded<'_, R>,
    i: usize,
    k: &R::Key,
    reader: Option<&R::Key>,
    final_: &BTreeSet<R::Id>,
    roster: &BTreeSet<R::Id>,
) -> bool {
    let own: Vec<usize> = match reader {
        Some(o) => (0..c.g.len()).filter(|&a| own_row(c, a, o, roster)).collect(),
        None => Vec::new(),
    };
    counts_with(c, i, k, &own, final_, roster)
}

// how an end `e` of a key reads row `x` by its kind, where it does: the key's own revocation
// ([`crate::seat::revoked_row_stands`]), and a rotation, which replaces the key and takes back no founding record or accepted
// seat it signed (R3a); `None`: the plain end rule
fn read_by_kind<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, e: usize, x: usize) -> Option<bool> {
    if let Some(old) = c.g.row(e).record().and_then(|q| q.succ_of) {
        let xr = c.g.row(x);
        let seat = matches!(crate::seat::key_row_class(c, xr), Some(crate::seat::KeyRowClass::Seat));
        return (seat && crate::seat::signed_by(xr, old)).then_some(true);
    }
    crate::seat::revoked_row_stands(c, e, x)
}

// the plain end rule, limb (a): row `x` is in end `e`'s past (and, where both state an instant, before it)
// (a revoke-all end, [`Reach::All`], keeps no row the key signed alone; a voice in its past stands, or leaving the moment out would
// unmake what a count settled)
fn before<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, x: usize, e: usize, ra: Reach<R::T>) -> bool {
    // a key's own revocation reads a device-list row, a founding record and an accepted seat by kind (D12, R3a)
    if let Some(v) = read_by_kind(c, e, x) {
        return v;
    }
    match ra {
        Reach::All => crate::seat::is_voice_row(c.g.row(x)) && c.g.in_past(x, e),
        Reach::Past => c.g.in_past(x, e),
        Reach::After(a) => c.g.in_past(x, e) && c.g.row(x).instant().is_none_or(|t| t < a),
    }
}

/// THE READER'S OWN ROW, one definition for every reader's line (limb (b) of [`counts_for`], and the line
/// `seat::takes_up` reads): row `a` is reader `own`'s where
/// (i) `own` signed it itself, concluded or not; or
/// (ii) it is a CONCLUDED seat row (an offer or an unseat) of which `own` is a voice by [`crate::seat::voices`]
///      (a cosigner, or the signer of a cosign row it names);
/// (iii) and never because a row claims `own` as a cosigner on any other row (a note included: r101 R2);
/// (iv) each only where `own`'s key stands at it, by the key-end cut over the key's one set of ends (ruled): the row
///      is in the PAST of each of [`key_ends`] of `own` (the key lane's revocations, rotations and roster voids, and a
///      concluded `registered` unseat of `own` by `own`; the plain end rule). A row concurrent with the key's end, or
///      after it, is no row of its line (r97 K1); an honest revocation names its last honest rows, so they stay in.
/// Limb (b) reads these rows per row against each end, with no ordering; any order rule is the person lane's, on
/// top. The body is [`crate::seat::own_row`]; this lane reads the key's own ends for it. The reference is
/// `key_end.own_row`.
pub fn own_row<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, a: usize, own: &R::Key, roster: &BTreeSet<R::Id>) -> bool {
    // the one definition is seat's ([`crate::seat::own_row`]); the key's own ends are this lane's to read
    let es = key_ends(c, own, roster); // the key's ONE set of ends: both revocation forms, a retired key's none
    crate::seat::own_row(c, a, own, &|a| es.iter().all(|&(e, ra)| before(c, a, e, ra)))
}

// THE ACT A READER ACKNOWLEDGED (CC 2.7.8): one of the counted rows `acts` is, or is in the past of, one of the reader's own
// rows `own` over the act's object, without the end `e` there. What the reader held void then stays void: with `e` in the
// acknowledgement's past nothing is kept against `e`, and an act void there for another reason is void with this voice
// counted too, since that is the reading it had. The reference is `key_end.kept_by_ack`.
fn kept_by_ack<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, acts: &[usize], e: usize, own: &[usize]) -> bool {
    let get = |i: &R::Id| c.g.idx(i).map(|j| c.g.row(j));
    let over = |i: usize| crate::seat::object_of(c.g.row(i), &get);
    own.iter()
        .filter(|&&a| !c.g.in_past(e, a))
        .any(|&a| acts.iter().any(|&f| (f == a || c.g.in_past(f, a)) && over(f).is_some_and(|o| over(a) == Some(o))))
}

// THE END RULE over the reader's own rows `own` ([`own_row`]): `k`'s signature on concluded row `i` stands against
// each of `k`'s ends by limb (a), (b) or (c) of [`counts_for`]
fn counts_with<R: KeyEndRow + SeatRow>(
    c: &Concluded<'_, R>,
    i: usize,
    k: &R::Key,
    own: &[usize],
    final_: &BTreeSet<R::Id>,
    roster: &BTreeSet<R::Id>,
) -> bool {
    if !c.all().get(i).copied().unwrap_or(false) {
        return false;
    }
    let r = c.g.row(i);
    // the final counts this row is part of: the count itself, a row it names, or a founding record or an accepted seat in its
    // past (R3a: the seats it was counted over)
    let seat = matches!(crate::seat::key_row_class(c, r), Some(crate::seat::KeyRowClass::Seat));
    let part_of = |fi: usize| fi == i || c.g.row(fi).names().contains(r.id()) || (seat && c.g.in_past(i, fi));
    let finals: Vec<usize> = final_.iter().filter_map(|f| c.g.idx(f)).filter(|&fi| part_of(fi)).collect();
    let voice = crate::seat::is_voice_row(r);
    // the counted rows this row is part of
    let parts = || -> Vec<usize> {
        c.cs().iter().copied().filter(|&f| crate::seat::is_counted_row(c.g.row(f)) && part_of(f)).collect()
    };
    key_ends(c, k, roster).into_iter().all(|(e, ra)| {
        // a key's own revocation reads some rows by kind ([`crate::seat::revoked_row_stands`]); revoke-all voids every other
        // row of the key: neither the reader's own line nor a final count keeps one
        if let Some(v) = read_by_kind(c, e, i) {
            return v;
        }
        let taken_up = || own.iter().any(|&a| (a == i || c.g.in_past(i, a)) && !c.g.in_past(e, a));
        let for_reader = || {
            let er = c.g.row(e);
            if voice || seat {
                // the key's own revocation, in either lane, spares no voice: only the act the reader acknowledged
                let revoked = er.revocation().is_some_and(|(q, _)| q == er.signer())
                    || crate::seat::registered_self_unseat(er, k);
                return if revoked { kept_by_ack(c, &parts(), e, own) } else { taken_up() };
            }
            // a row signed alone: held before the end, and dated before a stated moment. The store's word is not asked
            // of an acknowledgement: whether an act is final is one answer for every reader
            let ends_key = er.revocation().is_some() || er.record().is_some();
            let first = r.seat_kind() != SeatKind::Ack && ends_key && r.held_first(er);
            (first || taken_up())
                && match ra {
                    Reach::After(a) => r.instant().is_some_and(|t| t < a),
                    _ => true,
                }
        };
        (ra != Reach::All || voice || seat)
            && (before(c, i, e, ra) || for_reader() || finals.iter().any(|&fi| !c.g.in_past(e, fi)))
    })
}

/// What a count asks of the key lane at its voices step ([`crate::cut::CutSpec::key_view`]): whether key `key`'s
/// signature on row `row` counts by the end rule. A store with key records MUST supply one; with none (the
/// default), every voice counts, which is only for a caller with no key lane.
pub trait KeyView<I, K> {
    /// Whether `key`'s signature on `row` counts ([`counts_by`]). A row the view does not hold counts nothing.
    fn counts(&self, row: &I, key: &K) -> bool;
    /// Whether `key` has revoked itself, in either lane, among the rows `past` (a count's past, as the person map
    /// reads it: [`revoked_in`]). Default: never (a caller with no key lane).
    fn revoked(&self, key: &K, past: &[I]) -> bool {
        let _ = (key, past);
        false
    }
}

/// The key view of an adopter with NO key lane ([`none`]): every voice counts and no key is revoked. Passing it gives
/// up key-lane revocations, so a key's own revocation in its key lane ends nothing it reads (ADOPTING); a store with
/// key records passes its [`KeyReading`].
pub struct NoKeyLane;

impl<I, K> KeyView<I, K> for NoKeyLane {
    fn counts(&self, _row: &I, _key: &K) -> bool {
        true
    }
}

/// The named key view for a caller with no key lane, `KeyView::none()` in the ADOPTING sense: [`NoKeyLane`].
pub fn none<'a, I, K>() -> &'a dyn KeyView<I, K> {
    &NoKeyLane
}

/// The kernel's [`KeyView`]: [`counts_by`] over one [`Concluded`] of the seat and key lanes in one causal order,
/// concluded by [`conclude_rule`], which the caller builds from its store.
pub struct KeyReading<'c, 'a, R: KeyEndRow> {
    /// The key lane and the seat rows, in one causal order.
    pub c: &'c Concluded<'a, R>,
    /// The reader whose line it reads ([`counts_for`] (b)); `None`: no reader's line. A store builds one per reader
    /// and passes it in the spec it gives [`crate::seat::for_reader`] and [`crate::seat::Seats::for_reader`].
    pub reader: Option<R::Key>,
    /// The counts final by acknowledgement ([`crate::seat::final_by_ack`], read over the rows as they concluded with
    /// no key view: a final act is not reopened by a later cut).
    pub final_: BTreeSet<R::Id>,
    /// The self roster's acts concluded under that roster's own count rule (the seat's reading, with no key view):
    /// the roster ends [`ends`] reads.
    pub roster: BTreeSet<R::Id>,
}

impl<R: KeyEndRow + SeatRow> KeyView<R::Id, R::Key> for KeyReading<'_, '_, R> {
    fn counts(&self, row: &R::Id, key: &R::Key) -> bool {
        self.c.g.idx(row).is_some_and(|i| counts_for(self.c, i, key, self.reader.as_ref(), &self.final_, &self.roster))
    }
    fn revoked(&self, key: &R::Key, past: &[R::Id]) -> bool {
        let rows: Vec<usize> = past.iter().filter_map(|i| self.c.g.idx(i)).filter(|&i| self.c.concluded(i)).collect();
        revoked_in(self.c, key, &rows)
    }
}

/// The rows whose STUB is kept for good at `now` (digest, names, the fields a count reads, the conclusion): every
/// row a count reads ([`counts`]), every row whose bytes are kept ([`bytes_retained`]), and everything in their
/// past. Storage only: a count reads [`counts`], never this.
pub fn retained<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, now: R::T) -> BTreeSet<usize> {
    keep(c, now, true)
}

/// The rows whose BYTES are kept at `now`: every concluded row of a key that has not ended, every revocation and
/// rotation, and everything in their past (what a live row names). A row a count reads that is not among them (an
/// expired key's in-time vote, its count settled) keeps only its stub ([`retained`]), as the purge keeps a settled
/// act's stub.
pub fn bytes_retained<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, now: R::T) -> BTreeSet<usize> {
    keep(c, now, false)
}

fn keep<R: KeyEndRow + SeatRow>(c: &Concluded<'_, R>, now: R::T, stubs: bool) -> BTreeSet<usize> {
    // `ended` for every key at once: its earliest self-revocation, and whether every record of it ends by now
    let mut rev: BTreeMap<&R::Key, R::T> = BTreeMap::new();
    let mut revoke_all: BTreeSet<&R::Key> = BTreeSet::new();
    let mut open: BTreeSet<&R::Key> = BTreeSet::new();
    for &i in c.cs() {
        let r = c.g.row(i);
        if let Some((rk, a)) = r.revocation() {
            if rk == r.signer() {
                match a {
                    Some(a) => {
                        rev.entry(rk).and_modify(|x| *x = core::cmp::min(*x, a)).or_insert(a);
                    }
                    None => {
                        revoke_all.insert(rk);
                    }
                }
            }
        }
        if let Some(x) = r.record() {
            if x.until.is_none_or(|u| u > now) {
                open.insert(x.key);
            }
        }
    }
    let ended = |k: &R::Key| revoke_all.contains(k) || rev.get(k).is_some_and(|a| now >= *a) || !open.contains(k);
    // the seeds and everything in their past, by one walk down what rows name
    let mut b = Bits::new(c.g.len());
    let mut todo: Vec<usize> = Vec::new();
    for &i in c.cs() {
        let r = c.g.row(i);
        let seed = r.revocation().is_some()
            || r.record().is_some_and(|x| x.succ_of.is_some())
            || (stubs && r.statement().is_some() && counts(c, i))
            || !ended(r.record().map(|x| x.key).unwrap_or(r.signer()));
        if seed && !b.has(i) {
            b.set(i);
            todo.push(i);
            while let Some(x) = todo.pop() {
                for &p in c.g.named(x) {
                    if !b.has(p) {
                        b.set(p);
                        todo.push(p);
                    }
                }
            }
        }
    }
    b.iter().collect()
}

/// [`live`] **at a held row** (0.3): at the instant row `at` states ([`crate::Dated`]), never a clock. `None`
/// when `at` is not held or states no instant. The `now` form is a node-local reading (CC 2.7.9): for serving
/// and display, not for a verdict.
pub fn live_at<R: KeyEndRow + crate::Dated<Instant = <R as KeyEndRow>::T>>(
    c: &Concluded<'_, R>,
    k: &R::Key,
    at: &R::Id,
) -> Option<bool> {
    Some(live(c, k, c.g.instant_of(at)?))
}

/// [`ended`] at the instant row `at` states; `None` when `at` is not held or states no instant.
pub fn ended_at<R: KeyEndRow + crate::Dated<Instant = <R as KeyEndRow>::T>>(
    c: &Concluded<'_, R>,
    k: &R::Key,
    at: &R::Id,
) -> Option<bool> {
    Some(ended(c, k, c.g.instant_of(at)?))
}

/// [`retained`] at the instant row `at` states; `None` when `at` is not held or states no instant.
pub fn retained_at<R: KeyEndRow + SeatRow + crate::Dated<Instant = <R as KeyEndRow>::T>>(
    c: &Concluded<'_, R>,
    at: &R::Id,
) -> Option<BTreeSet<usize>> {
    Some(retained(c, c.g.instant_of(at)?))
}

/// The successor of key `k`: the one key the frontier of its concluded rotations (among `ret`, when given) not
/// [`voided`] by the self roster (`roster`, its concluded acts) names. Two keys spoken leave it empty. The reference
/// is `key_end.successor`.
pub fn successor<R: KeyEndRow + SeatRow>(
    c: &Concluded<'_, R>,
    k: &R::Key,
    ret: Option<&BTreeSet<usize>>,
    roster: &BTreeSet<R::Id>,
) -> Option<R::Key> {
    let closing = closing_voids(c, k, roster); // TR1v2: a rotation without the closing void names no successor
    let rots: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| c.g.row(i).record().is_some_and(|x| x.succ_of == Some(k)))
        .filter(|i| ret.is_none_or(|s| s.contains(i)))
        .filter(|&i| !voided(c, i, roster))
        .filter(|&i| closing.iter().all(|&v| c.g.in_past(v, i)))
        .collect();
    let keys: BTreeSet<R::Key> =
        c.g.frontier(&rots).into_iter().map(|i| c.g.row(i).record().unwrap().key.clone()).collect();
    if keys.len() == 1 {
        keys.into_iter().next()
    } else {
        None
    }
}

/// The first key of the rotation chain `k` descends from: "A stored secret MUST be named by the identity reference of
/// the first key of the peer's occurrence: the key from which the key that signs the handshake descends by concluded
/// rotations." "A reader MAY refuse a session where the rows it holds do not show that descent, or show no route in
/// force for the signing key." Each step back reads the concluded rotations into the key (among `ret`, when given;
/// renewals are none): with one predecessor the step stands only where [`successor`] of it is the key (not voided by
/// the self roster, the closing-void rule, no fork). A key no rotation enters is its own first key. `None` where the
/// rows do not show one descent (fail closed): two predecessors, a held rotation into a key that is not its
/// predecessor's successor, a cycle. The reference is `key_end.first_key`.
pub fn first_key<R: KeyEndRow + SeatRow>(
    c: &Concluded<'_, R>,
    k: &R::Key,
    ret: Option<&BTreeSet<usize>>,
    roster: &BTreeSet<R::Id>,
) -> Option<R::Key> {
    let mut seen: BTreeSet<R::Key> = BTreeSet::new();
    let mut k = k.clone();
    loop {
        if !seen.insert(k.clone()) {
            return None;
        }
        let preds: BTreeSet<R::Key> = c
            .cs()
            .iter()
            .copied()
            .filter(|i| ret.is_none_or(|s| s.contains(i)))
            .filter_map(|i| c.g.row(i).record())
            .filter(|x| x.key == &k)
            .filter_map(|x| x.succ_of.cloned())
            .collect();
        let Some(p) = preds.iter().next().cloned() else { return Some(k) };
        if preds.len() > 1 {
            return None;
        }
        let stands = successor(c, &p, ret, roster).as_ref() == Some(&k);
        if !stands {
            return None;
        }
        k = p;
    }
}

/// Whether the key record `id` is in force at `now` (a key's record life, CC 2.4.1.1 "A key's own end": "A key is
/// live at an instant when one of its records covers that instant and its own revocation has not taken effect by
/// then"): the record is concluded, covers `now` ([`crate::covers_at`] over its own `from` and `until`), and its key
/// has not revoked itself by `now`. `false` for a row that is not held, not concluded, or not a key record. A record
/// of a key is in force by this one reading, never "kept" ([`retained`] is storage only). The reference is
/// `key_end.record_in_force`.
pub fn record_in_force<R: KeyEndRow>(c: &Concluded<'_, R>, id: &R::Id, now: R::T) -> bool {
    let Some(i) = c.g.idx(id).filter(|&i| c.cs().contains(&i)) else { return false };
    let Some(x) = c.g.row(i).record() else { return false };
    crate::covers_at(Some(x.from), x.until, &now) && !revoked_by(c, x.key, now)
}

/// Whether the revocation row `id` is in force: it is concluded and it is a revocation SIGNED BY THE KEY IT REVOKES (CC
/// 2.4.1.1 "Who may revoke a key": only the key's own revocation ends its liveness; its owner's ends one binding and is
/// not a revocation in this sense, [`crate::seat::Seats::owner`]). A revocation never lapses (CC 2.4.1.1: "A revocation
/// never lapses"): it has no instant at which it stops, so there is no `now`. `false` for a row that is not held, not
/// concluded, no revocation, or one signed by another key. The reference is `key_end.revocation_in_force`.
pub fn revocation_in_force<R: KeyEndRow>(c: &Concluded<'_, R>, id: &R::Id) -> bool {
    c.g.idx(id).is_some_and(|i| {
        let r = c.g.row(i);
        c.cs().contains(&i) && r.revocation().is_some_and(|(k, _)| k == r.signer())
    })
}

/// The latest end among key `k`'s live (concluded) records: the greatest `valid_until` they state. `None` where `k`
/// has no record, or where one of its records states no end (the key then has no greatest end, it is open: a caller
/// that must tell the two apart reads [`live`]). No revocation is read: the revocation is its own reading
/// (`revoked_by`, [`revocation_in_force`]). The reference is `key_end.greatest_end`.
pub fn greatest_end<R: KeyEndRow>(c: &Concluded<'_, R>, k: &R::Key) -> Option<R::T> {
    let mut best: Option<R::T> = None;
    for x in records(c, k) {
        let u = x.until?;
        best = Some(best.map_or(u, |b| b.max(u)));
    }
    best
}
