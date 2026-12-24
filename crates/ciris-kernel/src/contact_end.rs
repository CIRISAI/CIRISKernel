//! Has a contact ended (CC 2.6.8 "A contact kept from a code"; CC 2.4.1.1 "Who may revoke a key"; kernel 0.10.0).
//! `models/causal_kernel/contact_end.py`, checked by `check_contact_end.py`.
//!
//! A contact of person A with C is a live owner-binding by A addressed to C: an `offer` of scope `owner` whose payload carries
//! `for_key_id` ([`ContactRow::for_key`]), that both statements make (the node's, and the owner's: a half binding is in force for
//! nobody) and whose author is A (`seat::Seats::binding_author`: the author's own statement, or a key of the author's person read in
//! the binding's own past). [`contact`] answers [`Contact::Live`] with the bindings that stand, [`Contact::Ended`] with the end rows,
//! [`Contact::None`] where no such binding is held, or [`Contact::Waits`].
//!
//! **An end** of binding `b` is a withdrawal of `b` that [`withdraws::admits`] admits (the signer's own, the owner's by person, any
//! of their devices, a delegate), or the owner's `key:revocation` of the node that names `b` in `refs.head`
//! (`seat::Seats::owner_revoked`). The end ends `b` and every binding of A to C in the end's own causal past (2.2); a binding that has
//! the end in its own past is a fresh contact (2.3), and one concurrent with the end stands until it is ended itself (2.4). The
//! contact is live while any binding stands (2.5). No instant is read.
//!
//! **A binding is voided** where either of its two statements' keys (the node's, and the owner's statement key: A or a device of A) has
//! revoked itself and the ONE act rule does not hold the binding up (`seat::voiding_revocations`: the rule [`seat::live_owner`] reads the
//! owner's statement key by since 0.9.1, CC 2.4.1.1 "An end is a cut"). Under a revocation that states a moment the binding stands where the
//! revocation has it in its past and its own instant is before the moment ([`SeatRow::revocation_spares`]), or where the reader held it
//! first ([`SeatRow::held_first`]) and that instant is before the moment too; under one with no moment it never stands. An instant alone holds nothing up. The rule is read for BOTH
//! statement keys. A rotation of the key is a further end of it, read as any end that states no moment (0.11.0): the binding stands
//! where the rotation has it in its past, or where the reader held it first ([`SeatRow::held_first`]). A revocation of the key signed by another device ends nothing. The end rows are named among the end rows.
//! **Where `contact` and the shipped seat reading differ**: [`seat::live_owner`] reads the NODE key by [`key_end::revoked_at`] before any
//! binding, so a node whose key has any revocation owns nothing; `contact` reads the node key by the act rule too, as ruled. A binding the cut
//! holds up under a bounded revocation of the node key (in its past, dated before the moment, or held first) stands here and not to `live_owner`.
//! For the owner's statement key the two agree in every case of `check_contact_end.py`.
//!
//! **A fact absent.** A withdrawal whose standing waits on a delegation the past cannot place ([`withdraws::Refusal::Wait`]) answers
//! [`Contact::Waits`] where it could end a binding that would otherwise stand; never a quiet live.
//!
//! Cost: one [`seat::Seats`] build, then a walk of the concluded rows once. A host that asks about many contacts of one person builds
//! no more than this per call; the rows of the answer are not cached across calls, so there is nothing to rebuild.

use crate::cut::CutSpec;
use crate::key_end::{self, KeyEndRow, Reach};
use crate::layers::Concluded;
use crate::seat::{self, Obj, SeatKind, SeatLaw, SeatRow, Seats};
use crate::withdraws::{self, Parties, Refusal, WithdrawRow};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// A row as the contact read sees it: the seat's and the key lane's reads, and the field an owner-binding addressed to one contact
/// carries.
pub trait ContactRow: SeatRow + KeyEndRow {
    /// On an owner-binding: the wire's `for_key_id`, the contact it is addressed to. `None` where the row states none, so a binding
    /// that states none is no contact of anyone.
    fn for_key(&self) -> Option<&Self::Key> {
        None
    }
}

/// What the host knows of delegations a withdrawal rests on (rule 4 of CC 2.4.1.1): each is the host's reading and no row of this
/// read. The default is empty, which admits no delegate.
#[derive(Clone, Debug)]
pub struct Delegations<I, K> {
    /// `(from, signer)`: the live `delegates_to` row from `from` to `signer`, scope `consent_revocation`.
    pub delegates: BTreeMap<(K, K), I>,
    /// `(delegation row, withdrawal)`: whether the delegation is in the withdrawal's past. A pair not here cannot be told: the
    /// answer waits on the delegation row.
    pub placed: BTreeMap<(I, I), bool>,
}

impl<I, K> Default for Delegations<I, K> {
    fn default() -> Self {
        Delegations { delegates: BTreeMap::new(), placed: BTreeMap::new() }
    }
}

/// Whether a contact stands.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Contact<I> {
    /// No owner-binding by A addressed to C is held.
    None,
    /// The bindings that stand, sorted.
    Live(Vec<I>),
    /// Every binding is ended: the end rows (withdrawals and revocations), sorted.
    Ended(Vec<I>),
    /// A withdrawal that could end a binding that would otherwise stand waits on this row.
    Waits(I),
}

/// A withdrawal row and its target as [`withdraws::admits`] reads them.
pub(crate) struct AsWithdraw<'a, R: ContactRow> {
    pub(crate) r: &'a R,
    pub(crate) subjects: Vec<R::Key>,
    pub(crate) binding: bool,
}

impl<R: ContactRow> WithdrawRow for AsWithdraw<'_, R> {
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.r.id()
    }
    fn signer(&self) -> &R::Key {
        self.r.signer()
    }
    fn subjects(&self) -> &[R::Key] {
        &self.subjects
    }
    fn owner_binding(&self) -> bool {
        self.binding
    }
}

struct Binding<R: ContactRow> {
    i: usize,
    node: R::Key,
    statements: Vec<R::Key>,
    subjects: Vec<R::Key>,
}

fn bindings<R: ContactRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    seats: &Seats<'_, '_, R, S>,
    a: &R::Key,
    with: &R::Key,
) -> Vec<Binding<R>> {
    let mut out: Vec<Binding<R>> = Vec::new();
    for i in c.cs().iter().copied() {
        let r = c.g.row(i);
        if r.seat_kind() != SeatKind::Offer
            || r.scope().is_none_or(|w| w.as_ref() != "owner")
            || r.for_key() != Some(with)
        {
            continue;
        }
        let Some(Obj::Key(node)) = r.obj() else { continue };
        let signed = seat::signers(r);
        let stated: Vec<R::Key> = r.to().iter().filter(|k| signed.contains(*k)).cloned().collect();
        // both statements: the node's and the owner's (a binding only one side stated is in force for nobody)
        if !signed.contains(&node) || stated.is_empty() {
            continue;
        }
        let Some(author) = stated.iter().find_map(|k| seats.binding_author(r.id(), k)) else { continue };
        if &author != a {
            continue;
        }
        let mut statements = alloc::vec![node.clone()];
        statements.extend(stated.iter().cloned());
        let mut subjects: Vec<R::Key> = Vec::new();
        for k in r.to().iter().cloned().chain([author, node.clone()]) {
            if !subjects.contains(&k) {
                subjects.push(k);
            }
        }
        out.push(Binding { i, node, statements, subjects });
    }
    out.sort_by(|x, y| c.g.row(x.i).id().cmp(c.g.row(y.i).id()));
    out
}

// the rows that end binding `bi` through its statement key `k`: the key's own revocations that void it by the ONE act rule
// ([`seat::voiding_revocations`], as [`seat::live_owner`] reads the owner's statement key), and a rotation of the key that does not have the
// binding in its past and that the reader did not hold the binding before (CC 2.4.1.1: a rotation states no moment, and is read as any
// end: a person who renews a key has not left their contacts)
fn ends_of_key<R: ContactRow>(c: &Concluded<'_, R>, bi: usize, k: &R::Key) -> Vec<usize> {
    let mut out = seat::voiding_revocations(c, bi, k);
    for (e, reach) in key_end::key_ends(c, k, &BTreeSet::new()) {
        if matches!(reach, Reach::Past)
            && c.g.row(e).record().is_some()
            && !c.g.in_past(bi, e)
            && !c.g.row(bi).held_first(c.g.row(e))
        {
            out.push(e);
        }
    }
    out
}

/// A withdrawal's standing: whether [`withdraws::admits`] admits it.
pub(crate) enum Standing<I> {
    /// Admitted.
    Ends,
    /// The past cannot place a delegation row: it waits on it.
    Waits(I),
    /// Not admitted (or only a rule the kept list bars).
    No,
}

/// Whether withdrawal `wi` (graph index) of row `ti` (a target that names `subjects`; `binding`: an owner-binding) is admitted
/// ([`withdraws::admits`]), the parties read in the withdrawal's own causal past ([`seat::person_in_past`]).
#[allow(clippy::too_many_arguments)]
pub(crate) fn withdrawal_standing<R: ContactRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    wi: usize,
    ti: usize,
    subjects: Vec<R::Key>,
    binding: bool,
    deleg: &Delegations<R::Id, R::Key>,
) -> Standing<R::Id> {
    let (w, t) = (c.g.row(wi), c.g.row(ti));
    let person = |k: &R::Key| seat::person_in_past(c, wi, law, spec, k);
    let same_person = |x: &R::Key, y: &R::Key| match (person(x), person(y)) {
        (Some(p), Some(q)) => p == q,
        _ => false,
    };
    let same_author = |x: &R::Key, y: &R::Key| x == y || same_person(x, y);
    let not_affiliation = |_: &R::Key| true;
    let no_pair_row = |_: &R::Key, _: &R::Key| -> Option<R::Id> { None };
    let delegate_live = |from: &R::Key, signer: &R::Key| deleg.delegates.get(&(from.clone(), signer.clone())).cloned();
    let no_owner = |_: &R::Id, _: &R::Key| -> Option<(R::Key, BTreeSet<R::Id>)> { None };
    let no_key = |_: &R::Key| false;
    let no_id = |_: &R::Id| false;
    let who = Parties {
        not_affiliation: &not_affiliation,
        same_person: &same_person,
        same_author: &same_author,
        proxy_live: &no_pair_row,
        delegate_live: &delegate_live,
        owner_recovery: &no_pair_row,
        owner_at_head: &no_owner,
        competing: &no_key,
        kept: &no_id,
    };
    let past = |x: &R::Id, y: &R::Id| -> Result<bool, R::Id> {
        match (c.g.idx(x), c.g.idx(y)) {
            (Some(p), Some(q)) => Ok(c.g.in_past(p, q)),
            _ => deleg.placed.get(&(x.clone(), y.clone())).copied().ok_or_else(|| x.clone()),
        }
    };
    let wa = AsWithdraw { r: w, subjects: Vec::new(), binding: false };
    let ta = AsWithdraw { r: t, subjects, binding };
    match withdraws::admits(&wa, &ta, &past, &who) {
        Ok(_) => Standing::Ends,
        Err(Refusal::Wait(x)) => Standing::Waits(x),
        Err(_) => Standing::No,
    }
}

/// Whether person `a` has a live contact with `with`, over the concluded rows `c`. `deleg`: the host's delegations (empty by default).
pub fn contact<R: ContactRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    a: &R::Key,
    with: &R::Key,
    deleg: &Delegations<R::Id, R::Key>,
) -> Contact<R::Id> {
    let seats = Seats::new(c, law, spec, None);
    let bs = bindings(c, &seats, a, with);
    if bs.is_empty() {
        return Contact::None;
    }
    // each end: its row and the bindings (graph indices) it ends
    let mut ends: Vec<(R::Id, BTreeSet<usize>)> = Vec::new();
    let mut waits: Vec<(R::Id, BTreeSet<usize>)> = Vec::new();
    let reach = |e: usize, named: &[usize]| -> BTreeSet<usize> {
        let mut out: BTreeSet<usize> = named.iter().copied().collect();
        out.extend(bs.iter().map(|b| b.i).filter(|&bi| c.g.in_past(bi, e)));
        out
    };
    let mut rows: Vec<usize> = c.cs().to_vec();
    rows.sort_by(|&x, &y| c.g.row(x).id().cmp(c.g.row(y).id()));
    for e in rows {
        let er = c.g.row(e);
        if er.seat_kind() == SeatKind::Withdraw {
            if let Some(b) = er.target().and_then(|t| bs.iter().find(|b| c.g.row(b.i).id() == t)) {
                match withdrawal_standing(c, law, spec, e, b.i, b.subjects.clone(), true, deleg) {
                    Standing::Ends => ends.push((er.id().clone(), reach(e, &[b.i]))),
                    Standing::Waits(x) => waits.push((x, reach(e, &[b.i]))),
                    Standing::No => {}
                }
            }
        }
        if let Some(node) = er.key_revocation() {
            let hit: Vec<usize> = bs
                .iter()
                .filter(|b| {
                    &b.node == node
                        && er.head().contains(c.g.row(b.i).id())
                        && seats.owner_revoked(&[e], a, c.g.row(b.i).id())
                })
                .map(|b| b.i)
                .collect();
            if !hit.is_empty() {
                ends.push((er.id().clone(), reach(e, &hit)));
            }
        }
    }
    // a binding whose statement key's own end does not let it stand is voided; the revocation rows are its ends
    for b in &bs {
        for k in &b.statements {
            for e in ends_of_key(c, b.i, k) {
                ends.push((c.g.row(e).id().clone(), core::iter::once(b.i).collect()));
            }
        }
    }
    let ended: BTreeSet<usize> = ends.iter().flat_map(|(_, r)| r.iter().copied()).collect();
    let live: Vec<usize> = bs.iter().map(|b| b.i).filter(|i| !ended.contains(i)).collect();
    if let Some(w) = waits.iter().filter(|(_, r)| live.iter().any(|i| r.contains(i))).map(|(x, _)| x).min() {
        return Contact::Waits(w.clone());
    }
    if !live.is_empty() {
        let mut ids: Vec<R::Id> = live.iter().map(|&i| c.g.row(i).id().clone()).collect();
        ids.sort();
        return Contact::Live(ids);
    }
    let mut ids: Vec<R::Id> = ends.into_iter().map(|(e, _)| e).collect();
    ids.sort();
    ids.dedup();
    Contact::Ended(ids)
}
