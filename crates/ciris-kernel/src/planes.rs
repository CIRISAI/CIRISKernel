//! **planes**: which link a thing rides (CC 5.4.3, "Two planes"; "Who holds shaped links, and what rides them"), and
//! the shaped link's constants. [`plane`] is the whole rule; Edge supplies the [`LinkShaping`] of the link and retires
//! its own copy of it.
//!
//! The rule, by what was agreed on the link ([`LinkShaping`]):
//! - [`LinkShaping::None`]: no shaping was agreed, so there is ONE link and everything rides it, unshaped
//!   ([`Plane::Single`]): no plane is chosen, and no bound applies.
//! - [`LinkShaping::Offering`]: both ends offer shaping and neither asks for it. Two links may stand, and "every
//!   other pair's chat and bulk cross one direct unshaped link even where a shaped link exists between them, no cover
//!   having been promised to an offering pair": a row of a [`BULK_FAMILIES`] family, and anything of more than 64 KiB
//!   ([`LARGE_ROW_BYTES`]) by its whole size, rides the unshaped link ([`Plane::Bulk`]); every other row (identity,
//!   consent and accord rows among them) rides the shaped link ([`Plane::Row`]).
//! - [`LinkShaping::ShapedOnly`]: either end is shaped-only (it asks for shaping, as the Anonymous Tier requires):
//!   everything rides the shaped link ([`Plane::Row`]), chat and files and a stream's head too: a shaped-only member
//!   must still hold them. The text's refusal is of a FILE: "Large is more than 16 KiB"
//!   ([`SHAPED_FILE_MAX_BYTES`]) by the file's whole size, and such a file never crosses it, whole or in chunks
//!   ([`Refusal::TooLarge`], "This file is too large to access over shaped links"),
//!   and a failed bulk dial never falls back onto shaped frames. It is of the file families (`file:{version}`) and of
//!   a byte fetch, which is asked under the family of what is fetched with its declared size. The text says nothing
//!   of another row over a bound; that is Edge's transport limit, not the text's rule: Edge supplies it as the link's
//!   own `frame_limit` ([`LinkShaping::ShapedOnly`], [`Refusal::ShapedFrameLimit`]), and the crate holds no number
//!   for it.
//!   "No call, no stream" on a shaped-only link concerns live media and a stream's bytes: Edge refuses a call and live
//!   media before it asks, and a stream's bytes are fetched by digest or stream id, their declared size the
//!   `whole_size` asked here. The `stream:head` row itself is a row.
//!
//! `whole_size` is the statement's length for a row, and the declared size for a byte fetch (the file's whole size
//! for a file: a chunk of a large file is as large as the file). For a `file:{version}` row it is the file's declared
//! whole size (its `size`), whether or not its bytes ride inline in the row (the Constitution is adding an optional
//! in-row bytes member to `file:v1` for files within the bound); for any other row, the statement's length.
//!
//! This is a separate module, not part of [`crate::tables`]: that module reads the acts and policy tables into the
//! seat law, and these are constants and one classification of the transport tier, so they merge apart from the
//! lanes that edit it.
//!
//! The constants are the Constitution's `constants.tsv` at pin 13e13bf, row by row.

/// The shaped frame, in bytes, before the link's E1 seal (`constants.tsv` row `shaped_frame_bytes`, CC 5.4.3, settled
/// from C073): "1,400 bytes before the E1 seal, or the link's channel MDU where smaller; one constant for the
/// fleet". The link's smaller channel MDU is the caller's to take.
pub const SHAPED_FRAME_BYTES: u32 = 1_400;

/// The largest file, by its whole size, that crosses a shaped link: 16 KiB (16,384 bytes) by the file's whole size,
/// ruled 2026-12-01 ahead of the Constitution's text ("Large is more than 16 KiB"); `constants.tsv` row
/// `shaped_file_max_bytes` to follow. More than that never crosses a shaped link (a file family or a byte fetch over
/// it is [`Refusal::TooLarge`]); it is used for that refusal only, never for another row.
pub const SHAPED_FILE_MAX_BYTES: u64 = 16_384;

/// An offering pair's row of more than 64 KiB (65,536 bytes) by its whole size rides the unshaped link (CC 5.3,
/// unchanged).
pub const LARGE_ROW_BYTES: u64 = 65_536;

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
    ShapedOnly {
        /// The largest row, by its whole size in bytes, that Edge's shaped link carries: EDGE's transport limit, an
        /// input Edge supplies per link, NOT a rule of the Constitution's text (CC 5.4.3 bounds a FILE by its whole
        /// size, [`SHAPED_FILE_MAX_BYTES`], and says nothing of another row). A row of another family over it is
        /// [`Refusal::ShapedFrameLimit`]; a file over [`SHAPED_FILE_MAX_BYTES`] is [`Refusal::TooLarge`] first.
        /// `u64::MAX` states no limit.
        frame_limit: u64,
    },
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

/// A thing the link cannot carry, by name.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// A file of more than [`SHAPED_FILE_MAX_BYTES`] by its whole size on a shaped-only link (CC 5.4.3, "A large
    /// file never crosses a shaped link"): "This file is too large to access over shaped links". Of the file families
    /// only, and of a byte fetch asked under the family of what is fetched with its declared size.
    TooLarge,
    /// Another row, of more than the link's `frame_limit` ([`LinkShaping::ShapedOnly`]), on a shaped-only link:
    /// Edge's transport limit, which Edge supplies, NOT a rule of the Constitution's text, which says nothing of a
    /// non-file row over a bound.
    ShapedFrameLimit,
}

impl Refusal {
    /// The served string of the refusal.
    pub fn as_str(&self) -> &'static str {
        match self {
            Refusal::TooLarge => "This file is too large to access over shaped links",
            Refusal::ShapedFrameLimit => "This row is too large to carry over shaped links",
        }
    }
}

/// The families whose rows cross the unshaped link between two offering nodes, one explicit list, for 0.6:
/// - `chat:*`: chat (CC 5.4.3, "Who holds shaped links, and what rides them": "every other pair's chat and bulk cross
///   one direct unshaped link"; the claims' semantics at CC 3.3.11);
/// - `file:{version}`: a file, wire `file:v1` (CC 5.4.3, the same sentence and "A large file never crosses a shaped
///   link"; the row at CC 3.3.13);
/// - `stream:head`: a stream's signed head, as shipped (Edge's File class); the text is silent;
/// - `delivery_ack:{stream_id}`: a subscriber's acknowledgement under a stream, as shipped (Edge's File class); the
///   text is silent.
///
/// The text names only chat and files; the last two are Edge's classes as shipped, which Edge and persist both use
/// (persist's serving order, `FEED_CLASSES`, stays persist's). A pattern matches a
/// family name by [`bulk_family`]: `*` as the last segment is any rest, `{name}` as the last segment is any non-empty
/// rest, other segments equal.
pub const BULK_FAMILIES: [&str; 4] = ["chat:*", "file:{version}", "stream:head", "delivery_ack:{stream_id}"];

/// Whether the wire name `family` matches the registry pattern `pat`.
fn matches_pattern(pat: &str, family: &str) -> bool {
    let (head, last) = pat.rsplit_once(':').unwrap_or(("", pat));
    if last == "*" || last.starts_with('{') {
        family.strip_prefix(head).and_then(|r| r.strip_prefix(':')).is_some_and(|rest| !rest.is_empty())
    } else {
        family == pat
    }
}

/// Whether `family` (a wire name such as `file:v1`, `stream:head`, `chat:message`) is one of [`BULK_FAMILIES`].
pub fn bulk_family(family: &str) -> bool {
    BULK_FAMILIES.iter().any(|pat| matches_pattern(pat, family))
}

/// Whether `family` is a file family, `file:{version}`: the one the text's refusal of a large file is of.
pub fn file_family(family: &str) -> bool {
    matches_pattern("file:{version}", family)
}

/// The link a row of `family` whose whole size is `whole_size` bytes rides on a link of this `link` shaping, or the
/// refusal by name. The module's documentation states the rule.
pub fn plane(family: &str, whole_size: u64, link: LinkShaping) -> Result<Plane, Refusal> {
    match link {
        LinkShaping::None => Ok(Plane::Single),
        LinkShaping::Offering => {
            Ok(if whole_size > LARGE_ROW_BYTES || bulk_family(family) { Plane::Bulk } else { Plane::Row })
        }
        LinkShaping::ShapedOnly { .. } if whole_size > SHAPED_FILE_MAX_BYTES && file_family(family) => {
            Err(Refusal::TooLarge)
        }
        LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit => Err(Refusal::ShapedFrameLimit),
        LinkShaping::ShapedOnly { .. } => Ok(Plane::Row),
    }
}
