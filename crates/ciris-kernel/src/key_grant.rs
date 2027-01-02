//! Does a key grant conclude (CC 3.3.2; kernel 0.9.0). `models/causal_kernel/key_grant.py`.
//!
//! A key grant is a `key_grant:{axis}:v1` row (axis `epoch`, `content` or `stream`) that wraps a key to one recipient key of a
//! voice. [`concludes`] is the one answer, over the ROWS of one [`Concluded`] set (the host presents rows, not verdicts), from
//! the seat reads ([`seat::members_at_row`], the person read in the row's own causal past, [`seat::author_person_at`]) and the key lane's end rule
//! ([`key_end::counts_by`], [`key_end::counts_for`]).
//!
//! "A grant whose signer is not its sealer is admitted and concludes nothing" (CC 3.3.2): the row is kept and fills no slot. The
//! answer is [`KeyGrant::ConcludesNothing`] with the token of the leg, never a refusal. The legs, in order:
//!
//! 1. **Shape.** A row that is no key grant (no [`KeyGrantRow::grant`], or no recipient key or voice) is [`KeyGrant::NotAGrant`].
//! 2. **The voice is seated** (`key_grant_recipient_not_seat`): at `self`, the owner is the voice; at a room, the voice is on the
//!    roster at the grant's own head, or a key the roster holds is a further key of the voice's list (0.20.0; CC 4.5.4: a seat that
//!    names such a key is the voice's seat, read in the row's own past by [`seat::persons_in_past`]). A host names the VOICE (the
//!    person, by the first key of the list) in `sub` and the device's key in `recipient_key`, whichever of the two the seat names.
//! 3. **The recipient key is the voice's at the row** (`key_grant_key_not_of_voice`): the key's person in the row's own past is the voice, or
//!    where that answers nothing and the key is the voice, [`seat::author_person_at`] is the key.
//! 4. **A proven key speaks for the sealer and counts** (`key_grant_signer_not_sealer`). The proven keys are the signer and its
//!    cosigners. Epoch: the minter is on the roster at the row (at `self`, the owner) and a proven key is the minter or a key
//!    of its person; or, in a room (0.16.2), the minter is a live key there of a person or voice the roster holds under another key, and
//!    the proven key is the minter itself: a device mints under its own key, and no other device signs in its name. Content: a proven key is a key of the writer of a row that sealed `at_rest` (the sealing row's signer's person)
//!    and the owner is that writer or the family the sealing row is placed in (the host's `placed` reading, [`Sealed`]); no sealing
//!    row held waits ([`WaitOn::Sealing`]), its placement waiting waits, its placement refused speaks for no one. Stream: a proven
//!    key is a key of the owner, or where the owner is the room, of a seated member. ONE proven key that speaks and counts by
//!    the end rule is enough; an end that cuts the signing key's signature (a revoke-all, a stated bound, a rotation) leaves the
//!    grant concluding nothing.
//! 5. **A forward** (epoch only). Where leg 4 does not conclude, the row cites a grant of the same mint (room, minter, epoch) to the
//!    same voice that concludes by the sealer, directly or through cited forwards, and a proven key speaks for the voice and counts.
//!    It stands where SOME cited chain stands ([`By::Forward`] names that grant) and falls only where every chain falls. Chains are
//!    followed with a visited set, so no bound is needed. Where the host says its presentation is not `complete`, a chain that
//!    cannot be followed waits ([`WaitOn::Incomplete`]) and never falls.
//!
//! A grant not concluded, or naming a row not held, waits on that row. [`in_force_at`] is the seat lane's read (rule 4): a grant
//! concludes at its own head; it is out of force from the head of a roster eviction of its SIGNER that is concurrent with it, for any
//! act standing at a row that has that eviction in its past. An eviction after it ends nothing, one in its past is read by leg 4 (the signer has no seat there), and the
//! recipient's eviction ends nothing about the grant. `removals` are the rows that evict the signing key.

use crate::cut::CutSpec;
use crate::key_end::{self, KeyEndRow};
use crate::layers::Concluded;
use crate::seat::{self, Obj, SeatLaw, SeatRow};
use crate::Wait;
use alloc::collections::BTreeSet;
use alloc::vec::Vec;
use core::fmt::Debug;

type ObjOf<R> = Obj<<R as crate::Row>::Id, <R as crate::Row>::Key>;

/// `key_grant_recipient_not_seat`.
pub const RECIPIENT_NOT_SEAT: &str = "key_grant_recipient_not_seat";
/// `key_grant_key_not_of_voice`.
pub const KEY_NOT_OF_VOICE: &str = "key_grant_key_not_of_voice";
/// `key_grant_signer_not_sealer`.
pub const SIGNER_NOT_SEALER: &str = "key_grant_signer_not_sealer";

/// A key grant's axis.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Axis {
    /// `key_grant:epoch:v1`.
    Epoch,
    /// `key_grant:content:v1`.
    Content,
    /// `key_grant:stream:v1`.
    Stream,
}

/// The fields of a key grant the rules read.
pub struct GrantFacts<'a, R: KeyGrantRow + ?Sized> {
    /// The axis.
    pub axis: Axis,
    /// The voice the key is wrapped to (`sub`).
    pub sub: Option<&'a R::Key>,
    /// The key it is wrapped to (`recipient_key`).
    pub recipient_key: Option<&'a R::Key>,
    /// The owner (a key, or a room).
    pub owner: Option<&'a Obj<R::Id, R::Key>>,
    /// The room; `None` at `self`.
    pub room: Option<&'a Obj<R::Id, R::Key>>,
    /// The minter (epoch axis).
    pub minter: Option<&'a R::Key>,
    /// The epoch (epoch axis).
    pub epoch: u64,
    /// The sealed digest (content axis).
    pub at_rest: Option<&'a R::Digest>,
    /// The grants a forward cites.
    pub cites: &'a [R::Id],
}

/// A row as the key-grant read sees it.
pub trait KeyGrantRow: SeatRow + KeyEndRow {
    /// A digest of sealed content.
    type Digest: Ord + Clone + Debug;
    /// The row's facts as a key grant; `None`: it is no key grant.
    fn grant(&self) -> Option<GrantFacts<'_, Self>>;
    /// The `at_rest_sha256` this row sealed, where it sealed content.
    fn seals(&self) -> Option<&Self::Digest> {
        None
    }
}

/// How a grant concludes.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum By<I> {
    /// A proven key speaks for the sealer and counts.
    Sealer,
    /// A forward: the grant that concludes by the sealer its cited chain reaches.
    Forward(I),
}

/// What an answer waits on.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum WaitOn<I, D> {
    /// A row not held, or one not concluded: ask again when it is.
    Row(I),
    /// No row that sealed the digest is held.
    Sealing(D),
    /// The host's presentation of the chain is not complete.
    Incomplete,
}

/// The answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum KeyGrant<I, D> {
    /// The row is no key grant.
    NotAGrant,
    /// It concludes.
    Concludes(By<I>),
    /// It is admitted and concludes nothing, with the token of the leg.
    ConcludesNothing(&'static str),
    /// It waits.
    Waits(WaitOn<I, D>),
}

/// The host's placement answer for a sealing row (the kernel's own: [`crate::audience::place`]).
#[derive(Clone, Debug)]
pub enum Sealed<I, O> {
    /// Placed in this family or room.
    Placed(O),
    /// The placement waits on this row.
    Waits(I),
    /// The placement is refused.
    Refused,
}

/// A reader's own line and final counts ([`key_end::counts_for`]).
pub struct Reader<'a, I, K> {
    /// The reader's own key.
    pub own: Option<&'a K>,
    /// The counts final by acknowledgement.
    pub final_: &'a BTreeSet<I>,
    /// The person's self roster's concluded acts.
    pub roster: &'a BTreeSet<I>,
}

enum Res<I, D> {
    Ok,
    Nothing(&'static str),
    Wait(WaitOn<I, D>),
}

struct Ctx<'c, 'a, R: KeyGrantRow, S> {
    c: &'c Concluded<'a, R>,
    law: &'c SeatLaw,
    spec: &'c S,
    placed: &'c dyn Fn(&R::Id) -> Sealed<R::Id, ObjOf<R>>,
    reader: Option<&'c Reader<'c, R::Id, R::Key>>,
}

// the row a row not read waits on: the least name it has that is not held, else the row itself
fn wait_id<R: KeyGrantRow>(c: &Concluded<'_, R>, i: usize) -> R::Id {
    let r = c.g.row(i);
    r.names().iter().filter(|n| c.g.idx(n).is_none()).min().cloned().unwrap_or_else(|| r.id().clone())
}

impl<R: KeyGrantRow, S: CutSpec<R>> Ctx<'_, '_, R, S> {
    fn proven(&self, i: usize) -> Vec<R::Key> {
        let r = self.c.g.row(i);
        let mut v = alloc::vec![r.signer().clone()];
        v.extend(r.cosigned_by().iter().cloned());
        v
    }

    // k is x or a key of x's person, read at row `at`
    fn same(&self, at: usize, k: &R::Key, x: &R::Key) -> bool {
        if k == x {
            return true;
        }
        match seat::person_in_past(self.c, at, self.law, self.spec, k) {
            Some(p) => {
                p == Obj::Key(x.clone())
                    || Some(&p) == seat::person_in_past(self.c, at, self.law, self.spec, x).as_ref()
            }
            None => false,
        }
    }

    fn counts(&self, gi: usize, k: &R::Key) -> bool {
        match self.reader {
            Some(rd) => key_end::counts_for(self.c, gi, k, rd.own, rd.final_, rd.roster),
            None => key_end::counts_by(self.c, gi, k),
        }
    }

    fn members(&self, at: usize, room: &ObjOf<R>) -> Result<BTreeSet<R::Key>, R::Id> {
        let id = self.c.g.row(at).id();
        seat::members_at_row(self.c, self.law, self.spec, id, room).map_err(|Wait(x)| x)
    }

    // the voice `k` is seated at row `at`: the roster `m` holds it, or a key of it is a further key of the voice's list (`seat.as_persons` in the
    // row's own past). `model key_grant._voice_seated`
    fn voice_seated(&self, at: usize, room: &ObjOf<R>, m: &BTreeSet<R::Key>, k: &R::Key) -> bool {
        m.contains(k) || seat::persons_in_past(self.c, at, self.law, self.spec, room, m).contains(k)
    }

    // leg 4: the proven keys that speak for the sealer, read at row `at`
    fn speaks(&self, gi: usize, at: usize, g: &GrantFacts<'_, R>) -> Result<Vec<R::Key>, WaitOn<R::Id, R::Digest>> {
        let pk = self.proven(gi);
        match g.axis {
            Axis::Epoch => {
                let Some(m) = g.minter else { return Ok(Vec::new()) };
                match g.room {
                    Some(room) => {
                        let seated = self.members(at, room).map_err(WaitOn::Row)?;
                        if seated.contains(m) {
                            // the roster holds it; where that seat is a person's (a seat that names a further key of their list, CC 4.5.4) the
                            // key mints only while its place on that list stands: "The evicted key gives no voice for the seat and is owed nothing by
                            // it", and a key that is off the list is no "active member occurrence" (CC 3.3.2). `model key_grant._live_in_seat`
                            let mine = core::iter::once(m.clone()).collect::<BTreeSet<R::Key>>();
                            let x = seat::persons_in_past(self.c, at, self.law, self.spec, room, &mine);
                            let ours = x.len() == 1 && x.contains(m);
                            let listed = seat::person_in_past(self.c, at, self.law, self.spec, m)
                                .is_some_and(|p| matches!(&p, Obj::Key(p) if x.contains(p)));
                            if !ours && !listed {
                                return Ok(Vec::new());
                            }
                        } else {
                            // a minter the roster does not hold under its own key: a live key there of a person or voice it does
                            // hold ("an active member occurrence", CC 3.3.2), which signs its own grants. No other key of the voice
                            // speaks in its name, so one that is off the list writes none for it. The voice is seated as a grant's
                            // voice is (`voice_seated`)
                            let own = match seat::person_in_past(self.c, at, self.law, self.spec, m) {
                                Some(Obj::Key(p)) => self.voice_seated(at, room, &seated, &p),
                                _ => false,
                            };
                            return Ok(if own { pk.into_iter().filter(|k| k == m).collect() } else { Vec::new() });
                        }
                    }
                    None => {
                        if g.owner != Some(&Obj::Key(m.clone())) {
                            return Ok(Vec::new());
                        }
                    }
                }
                Ok(pk.into_iter().filter(|k| self.same(at, k, m)).collect())
            }
            Axis::Content => {
                let Some(d) = g.at_rest else { return Ok(Vec::new()) };
                let mut sealing: Vec<usize> =
                    self.c.cs().iter().copied().filter(|&i| self.c.g.row(i).seals() == Some(d)).collect();
                sealing.sort_by(|&a, &b| self.c.g.row(a).id().cmp(self.c.g.row(b).id()));
                if sealing.is_empty() {
                    return Err(WaitOn::Sealing(d.clone()));
                }
                let mut out: Vec<R::Key> = Vec::new();
                let mut wait: Option<R::Id> = None;
                for s in sealing {
                    let sr = self.c.g.row(s);
                    let writer = match seat::person_in_past(self.c, s, self.law, self.spec, sr.signer()) {
                        Some(Obj::Key(w)) => w,
                        _ => sr.signer().clone(),
                    };
                    let fam = match (self.placed)(sr.id()) {
                        Sealed::Waits(x) => {
                            wait = wait.or(Some(x));
                            continue;
                        }
                        Sealed::Placed(f) => Some(f),
                        Sealed::Refused => None,
                    };
                    let owner_ok =
                        g.owner == Some(&Obj::Key(writer.clone())) || (fam.is_some() && g.owner == fam.as_ref());
                    if owner_ok {
                        for k in &pk {
                            if self.same(at, k, &writer) && !out.contains(k) {
                                out.push(k.clone());
                            }
                        }
                    }
                }
                match (out.is_empty(), wait) {
                    (true, Some(x)) => Err(WaitOn::Row(x)),
                    _ => Ok(out),
                }
            }
            Axis::Stream => {
                let Some(o) = g.owner else { return Ok(Vec::new()) };
                let mut ok: Vec<R::Key> = match o {
                    Obj::Key(ok) => pk.iter().filter(|k| self.same(at, k, ok)).cloned().collect(),
                    Obj::Row(_) => Vec::new(),
                };
                if ok.is_empty() && g.room.is_some() && g.room == Some(o) {
                    let members = self.members(at, o).map_err(WaitOn::Row)?;
                    ok = pk.iter().filter(|k| members.iter().any(|m| self.same(at, k, m))).cloned().collect();
                }
                Ok(ok)
            }
        }
    }

    // legs 2 to 4 of grant row `gi`, the seat reads of leg 4 at row `at`
    fn by_sealer(&self, gi: usize, at: usize) -> Res<R::Id, R::Digest> {
        let r = self.c.g.row(gi);
        let Some(g) = r.grant() else { return Res::Nothing(SIGNER_NOT_SEALER) };
        let (Some(sub), Some(rk)) = (g.sub, g.recipient_key) else { return Res::Nothing(SIGNER_NOT_SEALER) };
        match g.room {
            None => {
                if g.owner != Some(&Obj::Key(sub.clone())) {
                    return Res::Nothing(RECIPIENT_NOT_SEAT);
                }
            }
            Some(room) => match self.members(gi, room) {
                Err(x) => return Res::Wait(WaitOn::Row(x)),
                Ok(m) => {
                    // a seat that names a further key of the voice's list is the voice's seat (CC 4.5.4). `model key_grant._voice_seated`
                    if !self.voice_seated(gi, room, &m, sub) {
                        return Res::Nothing(RECIPIENT_NOT_SEAT);
                    }
                }
            },
        }
        let p = seat::person_in_past(self.c, gi, self.law, self.spec, rk);
        let mut of_voice = p == Some(Obj::Key(sub.clone()));
        if !of_voice && p.is_none() && rk == sub {
            of_voice = seat::author_person_at(self.c, gi, self.law, self.spec, rk).as_ref() == Some(rk);
        }
        if !of_voice {
            return Res::Nothing(KEY_NOT_OF_VOICE);
        }
        match self.speaks(gi, at, &g) {
            Err(w) => Res::Wait(w),
            Ok(ks) if ks.is_empty() => Res::Nothing(SIGNER_NOT_SEALER),
            Ok(ks) => {
                if ks.iter().any(|k| self.counts(gi, k)) {
                    Res::Ok
                } else {
                    Res::Nothing(SIGNER_NOT_SEALER)
                }
            }
        }
    }

    fn voice_counts(&self, gi: usize, at: usize, sub: &R::Key) -> bool {
        self.proven(gi).iter().any(|k| self.same(at, k, sub) && self.counts(gi, k))
    }

    // leg 5: the first grant that concludes by the sealer which the chains cited from `x` reach
    fn chain(
        &self,
        x: usize,
        g: &GrantFacts<'_, R>,
        visited: &mut BTreeSet<usize>,
        waits: &mut Vec<WaitOn<R::Id, R::Digest>>,
    ) -> Option<usize> {
        let mut out = None;
        let fx = self.c.g.row(x).grant()?;
        for cid in fx.cites {
            let Some(ci) = self.c.g.idx(cid) else {
                waits.push(WaitOn::Row(cid.clone()));
                continue;
            };
            if !visited.insert(ci) {
                continue;
            }
            if !self.c.concluded(ci) {
                waits.push(WaitOn::Row(wait_id(self.c, ci)));
                continue;
            }
            let Some(gc) = self.c.g.row(ci).grant() else { continue };
            if gc.axis != Axis::Epoch
                || (gc.room, gc.minter, gc.epoch) != (g.room, g.minter, g.epoch)
                || gc.sub != g.sub
            {
                continue;
            }
            match self.by_sealer(ci, ci) {
                Res::Ok => {
                    out = out.or(Some(ci));
                    continue;
                }
                Res::Wait(w) => waits.push(w),
                Res::Nothing(_) => {}
            }
            if gc.sub.is_some_and(|s| self.voice_counts(ci, ci, s)) {
                if let Some(via) = self.chain(ci, g, visited, waits) {
                    out = out.or(Some(via));
                }
            }
        }
        out
    }
}

/// Does the key grant `gid` conclude. `placed`: the host's placement of a sealing row. `complete`: the host presented every
/// grant a chain can cite. `at`: the row the seat reads of leg 4 are made at (`None`: the grant's own row; a row that stands on the
/// grant reads the signer as seated there, [`in_force_at`]). `reader`: a reader's own line and final counts, or none.
#[allow(clippy::too_many_arguments)]
pub fn concludes<R, S>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    gid: &R::Id,
    placed: &dyn Fn(&R::Id) -> Sealed<R::Id, ObjOf<R>>,
    complete: bool,
    at: Option<&R::Id>,
    reader: Option<&Reader<'_, R::Id, R::Key>>,
) -> KeyGrant<R::Id, R::Digest>
where
    R: KeyGrantRow,
    S: CutSpec<R>,
{
    let Some(gi) = c.g.idx(gid) else { return KeyGrant::Waits(WaitOn::Row(gid.clone())) };
    if !c.concluded(gi) {
        return KeyGrant::Waits(WaitOn::Row(wait_id(c, gi)));
    }
    let ati = at.and_then(|a| c.g.idx(a)).unwrap_or(gi);
    let Some(g) = c.g.row(gi).grant() else { return KeyGrant::NotAGrant };
    let (Some(sub), Some(_)) = (g.sub, g.recipient_key) else { return KeyGrant::NotAGrant };
    // one memo of the device lists read, for every leg and every grant of a chain
    let own = seat::RosterMemo::default();
    let spec = &crate::cut::WithRosters::new(spec, &own);
    let cx = Ctx { c, law, spec, placed, reader };
    match cx.by_sealer(gi, ati) {
        Res::Ok => KeyGrant::Concludes(By::Sealer),
        Res::Wait(w) => KeyGrant::Waits(w),
        Res::Nothing(t) if g.axis != Axis::Epoch || t != SIGNER_NOT_SEALER => KeyGrant::ConcludesNothing(t),
        Res::Nothing(_) => {
            if !cx.voice_counts(gi, ati, sub) {
                return KeyGrant::ConcludesNothing(SIGNER_NOT_SEALER);
            }
            let mut visited: BTreeSet<usize> = BTreeSet::new();
            visited.insert(gi);
            let mut waits = Vec::new();
            if let Some(f) = cx.chain(gi, &g, &mut visited, &mut waits) {
                return KeyGrant::Concludes(By::Forward(c.g.row(f).id().clone()));
            }
            match waits.into_iter().next() {
                Some(w) => KeyGrant::Waits(w),
                None if !complete => KeyGrant::Waits(WaitOn::Incomplete),
                None => KeyGrant::ConcludesNothing(SIGNER_NOT_SEALER),
            }
        }
    }
}

/// Whether the concluded grant `gid` is in force for an act standing at row `at` (the seat lane, CC 3.3.2 rule 4): not where a row of
/// `removals` (the rows that evict the grant's signing key) is concurrent with the grant and in the past of `at`.
pub fn in_force_at<R: KeyGrantRow>(c: &Concluded<'_, R>, gid: &R::Id, at: &R::Id, removals: &[R::Id]) -> bool {
    let (Some(gi), Some(ai)) = (c.g.idx(gid), c.g.idx(at)) else { return true };
    !removals.iter().filter_map(|e| c.g.idx(e)).any(|ei| c.g.in_past(ei, ai) && c.g.concurrent(ei, gi))
}
