//! **planes**: which link a thing rides (CC 5.4.3, "Two planes"; "Who holds shaped links, and what rides them"), and
//! the shaped link's constants. [`plane`] is the whole rule; Edge supplies the [`LinkShaping`] of the link and retires
//! its own copy of it.
//!
//! The rule, by what was agreed on the link ([`LinkShaping`]):
//! - [`LinkShaping::None`]: no shaping was agreed, so there is ONE link and everything rides it, unshaped
//!   ([`Plane::Single`]): no plane is chosen, and no bound applies.
//! - [`LinkShaping::Offering`]: both ends offer shaping and neither asks for it. Two links may stand, and "every
//!   other pair's chat and bulk cross one direct unshaped link even where a shaped link exists between them, no cover
//!   having been promised to an offering pair": chat (`chat:*`) and files (`file:*`) ride the unshaped link
//!   ([`Plane::Bulk`]), as does anything of more than 64 KiB by its whole size; every other row (identity, consent
//!   and accord rows among them) rides the shaped link ([`Plane::Row`]).
//! - [`LinkShaping::ShapedOnly`]: either end is shaped-only (it asks for shaping, as the Anonymous Tier requires):
//!   everything rides the shaped link ([`Plane::Row`]), chat and files too. A thing of more than 64 KiB by its whole
//!   size never crosses it, whole or in chunks: [`Refusal::TooLarge`], "This file is too large to access over shaped
//!   links", and a failed bulk dial never falls back onto shaped frames. A peer in anonymous mode carries no stream
//!   and no call: a `stream:*` row is [`Refusal::NoStream`], and a call is no row and is refused by the caller
//!   before it asks.
//!
//! `whole_size` is the file's whole size for a file (a chunk of a large file is as large as the file), and the
//! statement's length for a row.
//!
//! This is a separate module, not part of [`crate::tables`]: that module reads the acts and policy tables into the
//! seat law, and these are two constants and one classification of the transport tier, so they merge apart from the
//! lanes that edit it.
//!
//! The constants are the Constitution's `constants.tsv` at pin 13e13bf, row by row.

/// The shaped frame, in bytes, before the link's E1 seal (`constants.tsv` row `shaped_frame_bytes`, CC 5.4.3, settled
/// from C073): "1,400 bytes before the E1 seal, or the link's channel MDU where smaller; one constant for the
/// fleet". The link's smaller channel MDU is the caller's to take.
pub const SHAPED_FRAME_BYTES: u32 = 1_400;

/// The largest file, by its whole size, that crosses a shaped link (`constants.tsv` row `shaped_file_max_bytes`, CC
/// 5.4.3, settled from C078): "64 KiB (65,536 bytes) by the file's whole size; more than that never crosses a shaped
/// link".
pub const SHAPED_FILE_MAX_BYTES: u64 = 65_536;

/// The shaped links a node holds (`constants.tsv` row `shaped_link_bound`, CC 5.4.3, settled from C076): "8 shaped
/// links per node, each at its class's full rate; `seat` links outside the eight".
pub const SHAPED_LINK_BOUND: u32 = 8;

/// What was agreed on a link, which Edge supplies per link.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LinkShaping {
    /// No shaping was agreed on this link: one link, everything rides it unshaped.
    None,
    /// Both ends offer shaping and neither asks: chat and files ride the unshaped link, the other rows the shaped one.
    Offering,
    /// Either end is shaped-only: everything is shaped, a large file is refused, and there is no stream and no call.
    ShapedOnly,
}

/// The link a thing rides.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Plane {
    /// The row plane: the shaped link.
    Row,
    /// The bulk plane: the unshaped link beside a shaped one, which makes no shaping claim.
    Bulk,
    /// The only link: no shaping was agreed ([`LinkShaping::None`]), so there is no choice of plane, and everything
    /// rides it unshaped.
    Single,
}

/// A thing the link cannot carry, by name (CC 5.4.3).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// More than [`SHAPED_FILE_MAX_BYTES`] by its whole size on a shaped-only link: "This file is too large to access
    /// over shaped links".
    TooLarge,
    /// A stream on a shaped-only link: a peer in anonymous mode carries no stream and no call.
    NoStream,
}

impl Refusal {
    /// The served string of the refusal.
    pub fn as_str(&self) -> &'static str {
        match self {
            Refusal::TooLarge => "This file is too large to access over shaped links",
            Refusal::NoStream => "A shaped-only link carries no stream and no call",
        }
    }
}

/// Whether `family` is a chat row (`chat:*`) or a file row (`file:*`).
fn is_chat_or_file(family: &str) -> bool {
    family.starts_with("chat:") || family.starts_with("file:")
}

/// The link a row of `family` whose whole size is `whole_size` bytes rides on a link of this `link` shaping, or the
/// refusal by name. The module's documentation states the rule.
pub fn plane(family: &str, whole_size: u64, link: LinkShaping) -> Result<Plane, Refusal> {
    match link {
        LinkShaping::None => Ok(Plane::Single),
        LinkShaping::Offering => {
            Ok(if whole_size > SHAPED_FILE_MAX_BYTES || is_chat_or_file(family) { Plane::Bulk } else { Plane::Row })
        }
        LinkShaping::ShapedOnly => {
            if family.starts_with("stream:") {
                Err(Refusal::NoStream)
            } else if whole_size > SHAPED_FILE_MAX_BYTES {
                Err(Refusal::TooLarge)
            } else {
                Ok(Plane::Row)
            }
        }
    }
}
