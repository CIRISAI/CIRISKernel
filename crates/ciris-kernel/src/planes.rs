//! **planes**: which of the two planes a thing rides (CC 5.4.3, "Two planes"), and the shaped link's constants.
//!
//! A shaped link carries rows: statements, posts, messages, reactions, the small images that fit the budget, the
//! identity and consent rows, and the control traffic of the planes. Bulk and live media, a file of more than 64 KiB
//! by its whole size, a stream, a call, ride unshaped links of their own, and the shaped plane's claim is never
//! extended to the bulk plane beside it. Between two offering nodes chat and files cross one direct unshaped link
//! even where a shaped link exists between them (no cover is promised to an offering pair); they ride a shaped link
//! only when one end of it is shaped-only ([`plane_for`]).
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

/// The plane a thing rides.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Plane {
    /// The row plane: it rides a shaped link.
    Row,
    /// The bulk plane: it rides an unshaped link of its own and makes no shaping claim.
    Bulk,
}

/// Whether `family` is a chat row (`chat:*`) or a file row (`file:{version}`): the two families whose carriage
/// between offering nodes is the unshaped link (CC 5.4.3, "Who holds shaped links, and what rides them").
fn is_chat_or_file(family: &str) -> bool {
    family.starts_with("chat:") || family.starts_with("file:")
}

/// The plane a row of `family` whose whole size is `whole_size` bytes rides between two offering nodes (CC 5.4.3,
/// "Two planes"): a file of more than [`SHAPED_FILE_MAX_BYTES`] by its whole size is [`Plane::Bulk`], whatever its
/// family; chat and file rows are [`Plane::Bulk`] (every other pair's chat and bulk cross one direct unshaped link);
/// every other row, the identity and consent rows among them, is [`Plane::Row`]. `whole_size` is the file's whole
/// size, not a chunk's: a chunk of a large file is as large as the file.
pub fn plane(family: &str, whole_size: u64) -> Plane {
    if whole_size > SHAPED_FILE_MAX_BYTES || is_chat_or_file(family) {
        Plane::Bulk
    } else {
        Plane::Row
    }
}

/// [`plane`], with `shaped_only` true where one end of the link is shaped-only (a node that asks for shaping, as the
/// Anonymous Tier requires): chat and files then ride the shaped link, and only a large file never does ("A large
/// file never crosses a shaped link", whole or in chunks; a shaped-only node refuses it by name).
pub fn plane_for(family: &str, whole_size: u64, shaped_only: bool) -> Plane {
    if shaped_only && whole_size <= SHAPED_FILE_MAX_BYTES {
        Plane::Row
    } else {
        plane(family, whole_size)
    }
}
