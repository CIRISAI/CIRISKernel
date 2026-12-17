//! **Location proofs and geographic admission** (CC 3.3.3, family `location_proof:v1`; CC 3.2, CC 0.8.2):
//! `models/causal_kernel/location.py`. Placement of the family: subject-only, rule 1 only, descends `row`.
//!
//! Inputs only: no clock (every instant is the caller's), no hashing, no crypto. This crate reads a proof's `cell` as the
//! 64-bit H3 index the caller verified and decoded; it never reads a coordinate.
//!
//! - **[`h3`]** is the containment of cells, computed by the crate as bit arithmetic on the index: [`h3::resolution`]
//!   (None where the index is no cell), [`h3::parent`], [`h3::contains`]. An index that is not a valid cell is refused
//!   (`None`), and a refused index is contained in nothing and contains nothing.
//! - **[`in_force`]** (persist K37): a proof is in force at the caller's instant `at` iff it states a `valid_until` with
//!   `at < valid_until` (half-open; a proof stating none is not in force, the text requires one), `at` is not before its
//!   own asserted instant where it states one, and it is not withdrawn by its attester: an admitted `withdraws`
//!   ([`crate::withdraws::admits`], the one reading) among the concluded rows. The family's placement is rule 1 only, so
//!   the proof names no subject to the withdrawal reading (its subject withdraws nothing here), and only the key
//!   `same_author` says is the proof's signer's withdraws. `Err(Wait(id))` where the proof is not held.
//! - **[`admits_member`]** (persist K39): a `group:roster` version of a `geographic` community concludes only if each NEW
//!   member's proof is cited under the version's `refs.also.cites`, in force at the version's own `asserted_at`, and
//!   contained in the community's constraint cell. Uncited or uncontained is `Ok(false)`: the version concludes nothing.
//!   A cited proof not held is `Err(Wait(least id))` (a version that names it is not kept until it is held; this covers
//!   a cite the version carries without naming). **Every** cited proof that names a new member must be in force and
//!   contained, and at least one must be cited: a member with one good proof and one lapsed or uncontained proof cited
//!   is not admitted (fail closed; the proposer drops the bad cite). A version stating no instant admits nothing. Only
//!   the withdrawals in the version's own causal past are read (a withdrawal the version did not see is not read there).
//!   As shipped: not as an arm of the seat lane. The seat lane concludes roster versions without a community kind that
//!   reads a constraint cell, so this is the pure check the caller applies to a version the seat lane has concluded,
//!   with the members the version adds (the difference of its roster and its heads', as the seat lane reads them).
//! - **[`rooms_containing`]** (persist K40): the ids of the geographic community records presented whose constraint cell
//!   contains a cell.
//!
//! Read as a function of the concluded rows and the caller's instant; no arrival order is read.

use crate::layers::Concluded;
use crate::withdraws::{self, Parties, WithdrawRow};
use crate::{covers_at, Row, Wait};
use alloc::collections::BTreeSet;

/// H3 cell containment, bit arithmetic on the 64-bit index (the H3 cell index layout): bit 63 reserved (0); bits 59-62 the
/// mode (1 for a cell); bits 56-58 reserved (0); bits 52-55 the resolution; bits 45-51 the base cell (0..=121); then a
/// 3-bit digit for each resolution 1..=15, digit `r` at bits `3 * (15 - r)`; a digit finer than the resolution is 7, a
/// digit at or below it is 0..=6. The pentagon rule (no digit 1 after the leading zeros of a pentagon base cell) is not
/// read: the caller's door does not mint such an index.
pub mod h3 {
    const MAX_BASE: u64 = 121;

    /// The resolution of `h` where it is a valid cell index; `None` where it is not (wrong mode, a reserved bit set, a
    /// base cell past 121, a used digit of 7, an unused digit that is not 7).
    pub fn resolution(h: u64) -> Option<u8> {
        if (h >> 63) & 1 != 0 || (h >> 56) & 7 != 0 || (h >> 59) & 0xF != 1 {
            return None;
        }
        let res = ((h >> 52) & 0xF) as u8;
        if (h >> 45) & 0x7F > MAX_BASE {
            return None;
        }
        for r in 1..=15u8 {
            let d = (h >> (3 * (15 - r))) & 7;
            if (r <= res) == (d == 7) {
                return None;
            }
        }
        Some(res)
    }

    /// The ancestor of the valid cell `h` at resolution `res`, not finer than `h`'s own: the base cell and digits
    /// 1..=res kept, digits res+1..=15 set to 7 and the resolution field set to `res`. `None` where `h` is no cell or
    /// `res` is finer than it.
    pub fn parent(h: u64, res: u8) -> Option<u64> {
        let r = resolution(h)?;
        if res > r {
            return None;
        }
        let low = (1u64 << (3 * (15 - res as u32))) - 1;
        Some(((h | low) & !(0xFu64 << 52)) | ((res as u64) << 52))
    }

    /// Whether `constraint` contains `cell`: the constraint's resolution is not finer than the cell's and the cell's
    /// parent at it is the constraint. `None` where either index is no cell (refused).
    pub fn contains(constraint: u64, cell: u64) -> Option<bool> {
        let cr = resolution(constraint)?;
        let r = resolution(cell)?;
        Some(cr <= r && parent(cell, cr) == Some(constraint))
    }
}

/// A row as this module reads it: a location proof, a withdrawal of one, a `group:roster` version. Every default fails
/// closed: a row that does not say is no proof, and a proof that does not say its cell or its end is not in force.
pub trait LocationRow: Row {
    /// The caller's instant, in any one unit the caller uses throughout.
    type T: Ord + Copy;
    /// The row is a `location_proof:v1`. Default: no.
    fn is_location_proof(&self) -> bool {
        false
    }
    /// On a proof: the member it locates (its subject). Default: none.
    fn proof_subject(&self) -> Option<&Self::Key> {
        None
    }
    /// On a proof: the H3 cell index it states. Default: none (never contained).
    fn proof_cell(&self) -> Option<u64> {
        None
    }
    /// On a proof: the instant it states for itself (it is not in force before it), where it states one.
    fn proof_from(&self) -> Option<Self::T> {
        None
    }
    /// On a proof: `valid_until`, required. Default: none (not in force).
    fn proof_until(&self) -> Option<Self::T> {
        None
    }
    /// On a `withdraws` of a proof: the proof it withdraws. Default: none.
    fn proof_withdraws(&self) -> Option<&Self::Id> {
        None
    }
    /// On a roster version: its own `asserted_at`, the instant its proofs are read at. Default: none.
    fn version_instant(&self) -> Option<Self::T> {
        None
    }
    /// On a roster version: the proofs it cites under `refs.also.cites`. Default: none.
    fn version_cites(&self) -> &[Self::Id] {
        &[]
    }
}

/// A geographic community's record as [`rooms_containing`] reads it.
pub trait GeographicRoom: Row {
    /// The community is `geographic`: the H3 cell that constrains its members' locations. Default: none (not a
    /// geographic community; it is in no room of this reading).
    fn geographic_cell(&self) -> Option<u64> {
        None
    }
}

// a proof and its withdrawal as the one withdrawal reading sees them: the proof names no subject (rule 1 only)
struct AsWithdraw<'a, R>(&'a R);

impl<R: LocationRow> WithdrawRow for AsWithdraw<'_, R> {
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.0.id()
    }
    fn signer(&self) -> &R::Key {
        self.0.signer()
    }
}

// whether proof `p` has an admitted withdrawal among the concluded rows (only those in the past of row `within`)
fn withdrawn<R: LocationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    p: usize,
    within: Option<usize>,
) -> bool {
    let pr = c.g.row(p);
    let past = |a: &R::Id, b: &R::Id| -> Result<bool, R::Id> {
        match (c.g.idx(a), c.g.idx(b)) {
            (Some(x), Some(y)) => Ok(c.g.in_past(x, y)),
            (None, _) => Err(a.clone()),
            (_, None) => Err(b.clone()),
        }
    };
    let no_key = |_: &R::Key| false;
    let no_pair = |_: &R::Key, _: &R::Key| false;
    let no_row = |_: &R::Key, _: &R::Key| -> Option<R::Id> { None };
    let no_id = |_: &R::Id| false;
    let no_owner = |_: &R::Id, _: &R::Key| -> Option<(R::Key, BTreeSet<R::Id>)> { None };
    let who = Parties {
        not_affiliation: &no_key,
        same_person: &no_pair,
        same_author,
        proxy_live: &no_row,
        delegate_live: &no_row,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
        competing: &no_key,
        kept: &no_id,
    };
    c.cs().iter().any(|&w| {
        let wr = c.g.row(w);
        wr.proof_withdraws() == Some(pr.id())
            && within.is_none_or(|v| c.g.in_past(w, v))
            && withdraws::admits(&AsWithdraw(wr), &AsWithdraw(pr), &past, &who).is_ok()
    })
}

fn in_force_at<R: LocationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    proof: &R::Id,
    at: &R::T,
    within: Option<usize>,
) -> Result<bool, Wait<R::Id>> {
    let p = c.g.idx(proof).ok_or_else(|| Wait(proof.clone()))?;
    let r = c.g.row(p);
    if !r.is_location_proof() || !c.concluded(p) {
        return Ok(false);
    }
    let Some(until) = r.proof_until() else { return Ok(false) };
    Ok(covers_at(r.proof_from(), Some(until), at) && !withdrawn(c, same_author, p, within))
}

/// Whether the location proof `proof` is in force at the instant `at` the caller reads, over the concluded set `c`: it
/// states a `valid_until` with `at < valid_until`, `at` is not before its own stated instant, and no admitted
/// `withdraws` of it is concluded (rule 1 only: the key `same_author` reads as its signer's). `Err(Wait(proof))` where
/// the proof is not held. A row that is no proof, or is not concluded, is not in force. The reference is
/// `location.in_force`.
pub fn in_force<R: LocationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    proof: &R::Id,
    at: &R::T,
) -> Result<bool, Wait<R::Id>> {
    in_force_at(c, same_author, proof, at, None)
}

/// Whether the `group:roster` version `version` of the geographic community whose constraint cell is `cell` concludes as
/// to the members it adds, `new_members`: each one's proof is cited under the version's `refs.also.cites`, and every
/// cited proof naming it is in force at the version's own instant ([`LocationRow::version_instant`]; a version stating
/// none admits nothing) and contained in `cell` ([`h3::contains`]; a cell that is no cell is not contained). A version
/// adding no member concludes. `Ok(false)` concludes nothing; `Err(Wait(x))` where a cited proof is not held (the least
/// such id) or the version is not. The reference is `location.admits_member`.
pub fn admits_member<R: LocationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    version: &R::Id,
    cell: u64,
    new_members: &[R::Key],
) -> Result<bool, Wait<R::Id>> {
    let vi = c.g.idx(version).ok_or_else(|| Wait(version.clone()))?;
    let v = c.g.row(vi);
    if let Some(missing) = v.version_cites().iter().filter(|i| c.g.idx(i).is_none()).min() {
        return Err(Wait(missing.clone()));
    }
    let Some(at) = v.version_instant() else { return Ok(false) };
    for m in new_members {
        let mut cited = false;
        for id in v.version_cites() {
            let pi = c.g.idx(id).ok_or_else(|| Wait(id.clone()))?;
            let p = c.g.row(pi);
            if p.proof_subject() != Some(m) {
                continue;
            }
            cited = true;
            let contained = p.proof_cell().and_then(|x| h3::contains(cell, x)) == Some(true);
            if !contained || !in_force_at(c, same_author, id, &at, Some(vi))? {
                return Ok(false);
            }
        }
        if !cited {
            return Ok(false);
        }
    }
    Ok(true)
}

/// The ids of the geographic community records presented whose constraint cell contains `cell` (persist K40). A record
/// that is not geographic ([`GeographicRoom::geographic_cell`] none), or whose cell is no cell, is in no room; a `cell`
/// that is no cell is in none. The reference is `location.rooms_containing`.
pub fn rooms_containing<'a, R: GeographicRoom + 'a>(
    records: impl IntoIterator<Item = &'a R>,
    cell: u64,
) -> BTreeSet<R::Id> {
    records
        .into_iter()
        .filter(|r| r.geographic_cell().and_then(|k| h3::contains(k, cell)) == Some(true))
        .map(|r| r.id().clone())
        .collect()
}
