//! **blind**: a row that carries in clear a member its family blinds is malformed, refused at the door (CC 2.6.1.10;
//! the refusal's name, [`Refusal::BlindMemberSealed`], is the Constitution's: `blind_member_sealed`).
//!
//! The table is the family model's `blind` column (the Constitution's `manifests/family_model.json`, CC 3.1), derived
//! and pinned with the placement table by `tools/family_placement.py` into [`BLIND`]: per family, the members a row of
//! it may not carry in clear ([`Blind::Members`]), or a gap ([`Blind::Undecided`]: the cell's value is null, its
//! erasure route unread). The reference is `models/causal_kernel/blind.py`, checked by `check_blind.py`;
//! `tests/blind.rs` replays its fixture.
//!
//! **The crate reads no payload.** The caller (the verifier's door, then the store) states, per member, how the row
//! carries it ([`BlindRow::carries`]): [`Carried::Absent`]; [`Carried::Blind`], minted as a disclosure, its digest
//! standing in `redacted_claim_keys` (CC 2.6.1.10); or [`Carried::Clear`]. Only a member carried in clear is refused;
//! absent and blind admit.
//!
//! * **Family.** The family is resolved by the placement table's one matcher ([`crate::audience::family_of`]): the
//!   pattern with the most literal segments decides, a `{name}` segment matching one segment. No pattern (or two that
//!   tie): [`Refusal::FamilyUnknown`].
//! * **A gap fails closed.** "An unread erasure route is not a known none": a family whose cell is a gap is read as
//!   blinding `body.note`, until the Constitution fills the cell (ruled 2026-12-01; as shipped). [`BLIND`] still
//!   records the gap as [`Blind::Undecided`], as the source states it; [`blinds`] returns it so, and [`admits`] reads
//!   it as [`GAP_READ`].
//!
//! **At the door.** Persist (and any verifier) calls [`admits`] from [`crate::held::HeldSpec::well_formed`]: a refused
//! row is [`crate::held::Refused::NotWellFormed`] and changes nothing.
//!
//! **The other side of the rule** (CC 2.6.1.10): "No fold, verdict or admission reads a member that can be blinded."
//! No function of this crate reads a row member the table lists; the rows it folds are read by their ids, signers and
//! references, and a blinded member is never among them.

use crate::audience::family_of;
pub use crate::audience::{Blind, BLIND};

/// The members a gap cell is read as blinding: an unread erasure route is not a known none (ruled 2026-12-01).
pub const GAP_READ: &[&str] = &["body.note"];

/// How a row carries one member its family blinds, as its caller states it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Carried {
    /// The row does not carry the member.
    Absent,
    /// The member is minted as a disclosure: its digest stands in `redacted_claim_keys` (CC 2.6.1.10).
    Blind,
    /// The member is carried in clear.
    Clear,
}

/// The caller's statement of a row: its family and how it carries a member. The crate reads no payload.
pub trait BlindRow {
    /// The row's family name.
    fn family(&self) -> &str;
    /// How the row carries `member` (e.g. `body.note`).
    fn carries(&self, member: &str) -> Carried;
}

/// Why a row is refused at the door.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// The row carries in clear a member its family blinds (CC 2.6.1.10).
    BlindMemberSealed,
    /// No family pattern matches the row's family (or two tie).
    FamilyUnknown,
}

impl Refusal {
    /// The refusal's name in the reference and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            Refusal::BlindMemberSealed => "blind_member_sealed",
            Refusal::FamilyUnknown => "family_unknown",
        }
    }
}

/// The door's answer, in the style of [`crate::audience::Placed`] without its undecided arm: a gap is read, not left
/// open.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Answer {
    /// The row carries no member its family blinds in clear.
    Admitted,
    /// The row is malformed: refused, and changes nothing.
    Refused(Refusal),
}

/// The members a cell is read as blinding: its own, or [`GAP_READ`] where it is a gap. The pinned table
/// (v1.0-rc23-pre10) has no gap cell left; the gap path stays for a future gap.
pub fn read(cell: Blind) -> &'static [&'static str] {
    match cell {
        Blind::Members(m) => m,
        Blind::Undecided => GAP_READ,
    }
}

/// The cell of the family pattern that decides `family`, as the table states it (a gap is [`Blind::Undecided`]);
/// `None` where no pattern matches or two tie. A gap is read as [`GAP_READ`] by [`admits`]: an unread erasure route
/// is not a known none (ruled 2026-12-01).
pub fn blinds(family: &str) -> Option<Blind> {
    let (pattern, _) = family_of(family)?;
    BLIND.iter().find(|(p, _)| p == pattern).map(|(_, b)| *b)
}

/// Whether a row may pass the door: refused where it carries in clear a member its family blinds, a gap cell read as
/// [`GAP_READ`]. Absent and blind-minted members admit. The caller states how each member is carried.
pub fn admits<R: BlindRow>(r: &R) -> Answer {
    let members = match blinds(r.family()) {
        None => return Answer::Refused(Refusal::FamilyUnknown),
        Some(cell) => read(cell),
    };
    if members.iter().any(|m| r.carries(m) == Carried::Clear) {
        Answer::Refused(Refusal::BlindMemberSealed)
    } else {
        Answer::Admitted
    }
}
