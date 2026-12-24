//! **planes**: which link a thing rides (CC 5.4.3, "Two planes"; "Who holds shaped links, and what rides them"), and
//! the shaped link's constants. [`plane`] is the whole rule; Edge supplies the [`LinkShaping`] of the link and retires
//! its own copy of it.
//!
//! The rule, by what was agreed on the link ([`LinkShaping`]). There are two questions, and they are asked apart:
//! [`plane`] is for a ROW and [`plane_bytes`] is for a FETCH of a file's (or a stream's) bytes (CC 3.1.3.4, CC 5.4.3,
//! Constitution v1.0-rc23-pre10: "The plane of a file's bytes is decided by the file's whole size, its `size` member,
//! never by the row's encoded length. The row of a large file carries no bytes and rides a shaped link as any row
//! does").
//! - [`LinkShaping::None`]: no shaping was agreed, so there is ONE link and everything rides it, unshaped
//!   ([`Plane::Single`]): no plane is chosen, and no bound applies.
//! - [`LinkShaping::Offering`]: both ends offer shaping and neither asks for it. Two links may stand, and "every
//!   other pair's chat and bulk cross one direct unshaped link even where a shaped link exists between them, no cover
//!   having been promised to an offering pair": a row of a [`BULK_FAMILIES`] family (a file row among them), and a row
//!   of more than 64 KiB ([`LARGE_ROW_BYTES`]) by its encoded length, rides the unshaped link ([`Plane::Bulk`]);
//!   every other row (identity, consent and accord rows among them) rides the shaped link ([`Plane::Row`]). The bytes
//!   of a file fetched ride the unshaped link ([`Plane::Bulk`]).
//! - [`LinkShaping::ShapedOnly`]: either end is shaped-only (it asks for shaping, as the Anonymous Tier requires):
//!   every ROW rides the shaped link ([`Plane::Row`]), chat and files and a stream's head too: a shaped-only member
//!   must still hold them, and the row of a large file is small (it carries no bytes), so it rides as any row does.
//!   The only bound on a row is Edge's transport limit, which Edge supplies as the link's own `frame_limit`
//!   ([`LinkShaping::ShapedOnly`], [`Refusal::ShapedFrameLimit`]); the crate holds no number for it. What the text
//!   refuses is the FETCH of a large file's bytes: "Large is more than 16 KiB" ([`SHAPED_FILE_MAX_BYTES`]) by the
//!   file's declared whole size, and such bytes never cross a shaped link, whole or in chunks ([`plane_bytes`],
//!   [`Refusal::TooLarge`], "This file is too large to access over shaped links"); a failed bulk dial never falls
//!   back onto shaped frames. A file of at most 16 KiB carries its bytes in its row and has no blob.
//!   "No call, no stream" on a shaped-only link concerns live media and a stream's bytes: Edge refuses a call and live
//!   media before it asks, and a stream's bytes are fetched by digest or stream id, their declared size the `size`
//!   asked of [`plane_bytes`]. The `stream:head` row itself is a row.
//!
//! The bytes of a blob are served under the own family of the row that cites it for four family patterns, `blob_family`
//! (CC 2.6.1.4); every other family's are not.
//!
//! `whole_size` of [`plane`] is the row's ENCODED length (a file row included: with its inline bytes when the file is
//! at most 16 KiB, without bytes when it is larger). The `size` of [`plane_bytes`] is the file's declared whole size
//! (its `size` member), never an encoded length: a chunk of a large file is as large as the file.
//!
//! This is a separate module, not part of [`crate::tables`]: that module reads the acts and policy tables into the
//! seat law, and these are constants and one classification of the transport tier, so they merge apart from the
//! lanes that edit it.
//!
//! The constants are the Constitution's `constants.tsv` at v1.0-rc23-pre10 (dccf056), row by row.

/// The shaped frame, in bytes, before the link's E1 seal (`constants.tsv` row `shaped_frame_bytes`, CC 5.4.3, settled
/// from C073): "1,400 bytes before the E1 seal, or the link's channel MDU where smaller; one constant for the
/// fleet". The link's smaller channel MDU is the caller's to take.
pub const SHAPED_FRAME_BYTES: u32 = 1_400;

/// The largest file, by its declared whole size (`size`), whose bytes cross a shaped link: 16 KiB (16,384 bytes)
/// (`constants.tsv` row `shaped_file_max_bytes`, CC 3.1.3.4, CC 5.4.3, v1.0-rc23-pre10: "Large is more than 16 KiB").
/// A file of at most that carries its bytes in its row and has no blob; the fetch of more than that on a shaped-only
/// link is [`Refusal::TooLarge`] ([`plane_bytes`]). It binds the fetch of a file's bytes only, never a row.
pub const SHAPED_FILE_MAX_BYTES: u64 = 16_384;

/// An offering pair's row of more than 64 KiB (65,536 bytes) by its encoded length rides the unshaped link
/// (`constants.tsv` row `large_row_bytes`, CC 5.3, v1.0-rc23-pre10).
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
    /// Either end is shaped-only: every row is shaped, the bytes of a large file are refused, and there is no stream
    /// and no call.
    ShapedOnly {
        /// The largest row, by its whole size in bytes, that Edge's shaped link carries: EDGE's transport limit, an
        /// input Edge supplies per link, NOT a rule of the Constitution's text (CC 5.4.3 bounds the bytes of a FILE by
        /// its whole size, [`SHAPED_FILE_MAX_BYTES`], and says nothing of a row). A row over it is
        /// [`Refusal::ShapedFrameLimit`]. `u64::MAX` states no limit.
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
    /// The fetch of the bytes of a file of more than [`SHAPED_FILE_MAX_BYTES`] by its declared whole size on a
    /// shaped-only link (CC 5.4.3, "A large file never crosses a shaped link"): "This file is too large to access over
    /// shaped links". Of [`plane_bytes`] only; the row of that file is not refused.
    TooLarge,
    /// A row of more than the link's `frame_limit` ([`LinkShaping::ShapedOnly`]) by its encoded length, on a
    /// shaped-only link: Edge's transport limit, which Edge supplies, NOT a rule of the Constitution's text.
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

/// Whether `family` is a file family, `file:{version}`: the one whose bytes are fetched by their declared size.
pub fn file_family(family: &str) -> bool {
    matches_pattern("file:{version}", family)
}

/// The families whose row cites a blob by digest and declares its size, so the blob's bytes are served under the row's
/// own family and audience (CC 2.6.1.4, CC 3.1.2.1). A pattern matches by exact segment count.
const BLOB_FAMILIES: [&str; 5] = [
    "file:{version}",
    "provenance:build_manifest:{target}",
    "provenance:file_manifest:{target}",
    "agent_files:build:{target}",
    "agent_files:installer:{platform}",
];

/// Whether the row of `family` cites its blob by digest and declares its size: the four `BLOB_FAMILIES` patterns
/// (CC 2.6.1.4, CC 3.1.2.1). The bytes of such a blob are served under the row's own family; no other family's are
/// (a `custody:{kind}` row's digest names another row's blob). A longer form such as
/// `provenance:build_manifest:{target}:locale:{lang_code}` is not in the set. `file:{version}` reads as
/// [`file_family`] does.
pub fn blob_family(family: &str) -> bool {
    file_family(family)
        || BLOB_FAMILIES[1..].iter().any(|pat| {
            matches_pattern(pat, family) && {
                let head = pat.rsplit_once(':').map_or("", |(h, _)| h);
                !family[head.len() + 1..].contains(':')
            }
        })
}

/// Whether `family` is `custody:{kind}`, every kind: a holding claim, never a route to bytes (CC 3.1.3.3, CC 2.6.1.4). Its
/// digest names another row's blob and serves only as the receipt for that row's fetch. `planes.py`'s
/// `custody_family`.
pub fn custody_family(family: &str) -> bool {
    matches_pattern("custody:{kind}", family)
}

/// Whether `family` is `agent_files:build:{target}`, an approval: it declares no size of its own; it uses the size of the
/// held tree row that names the same digest (CC 2.6.1.4). `planes.py`'s `approval_family`.
pub fn approval_family(family: &str) -> bool {
    matches_pattern("agent_files:build:{target}", family) && !family["agent_files:build:".len()..].contains(':')
}

/// Whether `family` is `agent_files:installer:{platform}`, an installer (CC 3.1.2.1): it declares no size of its own either; the size of its own
/// bytes is the one the tree blob's one entry states, and until that blob is held a fetch of them waits ([`crate::blob::Pending::TreeBlob`]).
/// `planes.py`'s `installer_family`.
pub fn installer_family(family: &str) -> bool {
    matches_pattern("agent_files:installer:{platform}", family)
        && !family["agent_files:installer:".len()..].contains(':')
}

/// Whether the row of `family` declares a size: `file:{version}` (`size`), the build manifest (`build.manifest_size`), the
/// tree manifest (`tree.manifest_size`) (CC 2.6.1.4). Every other family that cites a blob declares none. `planes.py`'s
/// `sized_family`.
pub fn sized_family(family: &str) -> bool {
    file_family(family)
        || BLOB_FAMILIES[1..3].iter().any(|pat| {
            matches_pattern(pat, family) && {
                let head = pat.rsplit_once(':').map_or("", |(h, _)| h);
                !family[head.len() + 1..].contains(':')
            }
        })
}

/// The link the FETCH of a blob's bytes rides where no row declares its size (every family but the sized three, CC 2.6.1.4):
/// the fetch is ATTEMPTED on the row plane and the bound is enforced on arrival ([`crate::blob::arrived`]), so nothing is
/// refused from a size that is not there. No shaping: [`Plane::Single`]; an offering pair: [`Plane::Bulk`] (its bound is the receiver's ceiling on arrival,
/// CC 5.3.2.11, CC 2.6.1.6); shaped-only: [`Plane::Row`]. `planes.py`'s `plane_bytes_undeclared`.
pub fn plane_bytes_undeclared(link: LinkShaping) -> Plane {
    match link {
        LinkShaping::None => Plane::Single,
        LinkShaping::Offering => Plane::Bulk,
        LinkShaping::ShapedOnly { .. } => Plane::Row,
    }
}

/// The link a ROW of `family` whose encoded length is `whole_size` bytes rides on a link of this `link` shaping, or
/// the refusal by name. A file row is a row: `whole_size` is its encoded length with its inline bytes (a file of at
/// most 16 KiB) or without bytes (a larger one), never the file's declared size. The module's documentation states
/// the rule.
pub fn plane(family: &str, whole_size: u64, link: LinkShaping) -> Result<Plane, Refusal> {
    match link {
        LinkShaping::None => Ok(Plane::Single),
        LinkShaping::Offering => {
            Ok(if whole_size > LARGE_ROW_BYTES || bulk_family(family) { Plane::Bulk } else { Plane::Row })
        }
        LinkShaping::ShapedOnly { frame_limit } if whole_size > frame_limit => Err(Refusal::ShapedFrameLimit),
        LinkShaping::ShapedOnly { .. } => Ok(Plane::Row),
    }
}

/// The link the FETCH of a file's (or a stream's) bytes rides, or the refusal by name. `size` is the file's declared
/// whole size (its `size` member), never an encoded length. On a shaped-only link more than
/// [`SHAPED_FILE_MAX_BYTES`] is [`Refusal::TooLarge`]; at or under it is [`Plane::Row`] (a file of that size carries
/// its bytes in its row, so no fetch occurs for it, but the answer is stated). An offering pair's fetch rides the
/// unshaped link ([`Plane::Bulk`]); with no shaping, the one link ([`Plane::Single`]).
pub fn plane_bytes(size: u64, link: LinkShaping) -> Result<Plane, Refusal> {
    match link {
        LinkShaping::None => Ok(Plane::Single),
        LinkShaping::Offering => Ok(Plane::Bulk),
        LinkShaping::ShapedOnly { .. } if size > SHAPED_FILE_MAX_BYTES => Err(Refusal::TooLarge),
        LinkShaping::ShapedOnly { .. } => Ok(Plane::Row),
    }
}
