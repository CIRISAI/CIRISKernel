//! **blob**: no byte of a blob moves without a receipt at its source (CC 3.1.3.3, CC 5.3.2; kernel 0.6.6). "CIRIS has
//! no concept of a blob without a receipt" (ruled by the project owner; the sentence is the Constitution's, written
//! for CC 3.1.3.3 and CC 5.3.2).
//!
//! # The receipt
//!
//! The receipt is a `custody:ack:v1` row whose `custody_state` is `here` (CC 3.1.3.3), the holding claim of the mesh:
//! one report per device per blob. A holding claim is never a content binding: whether the blob may move is read from
//! the content's own (file) rows only, by [`crate::copy::route`].
//!
//! * **Held, not live.** A `here` counts if it is held, is not withdrawn, and is not ended by a later `none`. By the
//!   owner's ruling (2026-12-01) it is HELD, not live: the row's 72-hour freshness (CC 3.1.3.3 rule 5, CC 5.3.2.1) is
//!   a display reading, not a gate, and the crate reads no clock here.
//! * **Ended by a `none`.** A `none` by the same holder for the same digest at the same scope and room whose signer
//!   instant is not before the `here`'s ends it (a withdrawn `none` ends nothing). On an equal instant the `none`
//!   wins: fail closed.
//! * **Whose.** The holder is the key the report is signed under: the device's own key at a clear scope, the room key
//!   the holding node keeps for a private room (never its node key there). The caller says which keys are the
//!   sender's (or `from`'s) holding keys for this content.
//! * **Which scope.** A report at a scope other than the content's (its `cohort_scope` and room, read off the file
//!   row that decides) is no receipt (CC 3.1.3.3 rule 1).
//!
//! # [`may_offer`]: the sender's gate, before it offers or serves blob bytes
//!
//! The first gate that fails decides.
//!
//! 0. **Bytes in the row.** A file whose declared whole size is at most [`planes::SHAPED_FILE_MAX_BYTES`] has no blob:
//!    its bytes ride in its row, where no row names the digest or a file row naming it carries them
//!    ([`FileRow::carries_bytes`]; CC 5.3.2, CC 3.1.3.4). Refused [`Refusal::BytesInRow`], before anything else. A blob
//!    that a row cites by digest (a file-tree manifest's, CC 3.1.2.1) is a blob at any size: a small blob passes this
//!    gate only where some row names it and none of those rows carries bytes.
//! 1. **The content's own rows.** [`copy::route`] of a file row naming the digest ([`FileRow::names_digest`]: a file
//!    row's own digest, or a statement whose `redacted_claim_keys` holds it, CC C18), for the peer, over the link asking
//!    for [`Want::Bytes`]: it applies withdrawal, takedown, lapse, a missing row, placement, audience, the plane and
//!    consent. `Serve` passes; `Park(x)` is [`Pending::Row`]; `Discard` refuses with [`copy::Reason::as_str`]'s word.
//!    With several file rows, [`Verdict::Go`] if any serves, else wait on the least parked id, else refuse with the
//!    reason of the least-id row (nothing is ranked by arrival). No file row: [`Refusal::NoFileRow`].
//! 2. **The bytes are held locally** (Edge says): else [`Refusal::BytesNotHeld`].
//! 3. **The sender's own receipt**: a held `here` for the digest at the content's scope under one of the sender's
//!    holding keys; else [`Pending::OwnReceipt`] (a wait, never a refusal: the node signs the report first; a holder
//!    that keeps a blob signs `here` for it).
//!
//! # [`may_receive`]: the receiver's gate, before it pulls and again when the bytes arrive
//!
//! 0. As above: [`Refusal::BytesInRow`], where the declared size is small and no row names the digest or a row naming it carries bytes.
//! 1. **The receiver holds a standing file row** naming the digest and is in its audience: [`copy::route`] for
//!    [`Party::Me`] answering `Hold`. Several rows as above; `Park` waits on the row; no file row is
//!    [`Refusal::UnsolicitedBlob`]; `Discard` refuses with its reason.
//! 2. **The receiver holds a held `here` by `from`** (one of `from`'s holding keys, supplied by the caller) at the
//!    content's scope; else [`Refusal::SenderNoReceipt`]: a refusal, not a wait (nothing unverifiable is held; a
//!    sender whose report has not arrived offers again).
//! 3. **The plane allows it**: [`planes::plane_bytes`] of the file's declared whole size and the link's shaping (it is a fetch of bytes); its `Err`
//!    refuses ([`Refusal::Plane`]).
//!
//! `link.whole_size` is the file's DECLARED whole size (its `size` member) on both gates, never an encoded length.
//!
//! # Who supplies what
//!
//! EDGE supplies the peer's proven key and node ([`LinkFacts`]), the link's shaping, the digest and declared whole
//! size, whether the bytes are held locally, and the instants of nothing: the crate reads no clock. PERSIST supplies
//! the file rows, the custody rows (decoded), the [`Readings`] and the holding keys. Edge calls [`may_offer`] before
//! a Have or serve of a blob frame, [`may_receive`] before a pull is asked and again when the bytes arrive; a
//! [`Verdict::Wait`] is re-asked when its row lands (or after the node signs its own `here`), never counted as a
//! refusal.
//!
//! **Edge builds and signs no row.** After the bytes verify against the digest (the full-SHA check, CC 5.3.2.11:
//! Edge's), the receiver's own `here` report, the receipt of the transfer, which lets it offer in turn, is produced by
//! persist (or the host through persist), never by Edge. At `self` or `family` scope no holding claim is emitted
//! outside the cohort (CC 5.2); the audience gate already confines the offer there.
//!
//! The reference is `models/causal_kernel/blob.py`, checked by `check_blob.py`; `tests/blob.rs` replays its fixture.

use crate::audience::AudienceRow;
use crate::copy::{self, LinkFacts, Party, Readings, Route, Want};
use crate::planes;
use crate::Wait;
use alloc::collections::BTreeSet;
use alloc::vec::Vec;

/// A row of a family that cites its blob by digest, as the gates read it: `file:{version}`,
/// `provenance:build_manifest:{target}`, `provenance:file_manifest:{target}` or `agent_files:build:{target}` (CC 2.6.1.4),
/// presented under its own family. It is an audience row that names the digest of its blob; only a `file:{version}`
/// row carries bytes ([`FileRow::carries_bytes`]).
pub trait FileRow: AudienceRow {
    /// A blob's digest.
    type Digest: Ord;
    /// The digest of the blob the row describes.
    fn digest(&self) -> &Self::Digest;
    /// Whether this row names `d` as its blob: the naming row of the content (CC C18). By default its own
    /// [`FileRow::digest`]; a caller presenting a STATEMENT whose `redacted_claim_keys` holds the digest overrides it
    /// to say so (`self.digest() == d || redacted_claim_keys.contains(d)`). Every gate reads a row's digest through
    /// this and never through [`FileRow::digest`] alone, so such a statement is the row that decides.
    fn names_digest(&self, d: &Self::Digest) -> bool {
        self.digest() == d
    }
    /// Whether the row's family carries a blob of at most [`planes::SHAPED_FILE_MAX_BYTES`] in the row as `bytes`
    /// (CC 5.3.2, CC 3.1.3.4): a `file:{version}` row does (the default); a row that cites its blob by digest, such as a
    /// file-tree manifest's (CC 3.1.2.1), does not, at any size.
    fn carries_bytes(&self) -> bool {
        true
    }
}

/// A caller-decoded `custody:ack:v1` row.
pub trait CustodyRow {
    /// A row id, also a room's id; the same type as the file rows'.
    type Id: Ord + Clone;
    /// A key id; the same type as the file rows'.
    type Key: Ord + Clone;
    /// A blob's digest.
    type Digest: Ord;
    /// The signer's own instant.
    type T: Ord;
    /// The row's own id.
    fn id(&self) -> &Self::Id;
    /// The digest the report is of.
    fn digest(&self) -> &Self::Digest;
    /// `custody_state` is `here` (false: `none`).
    fn here(&self) -> bool;
    /// The key the report is signed under: its holder.
    fn holder(&self) -> &Self::Key;
    /// The report's cohort scope word, compared with the file row's [`AudienceRow::scope`].
    fn scope(&self) -> &str;
    /// The report's room, compared with the file row's [`AudienceRow::room`].
    fn room(&self) -> Option<&Self::Id>;
    /// The signer-stamped instant, which orders a `none` after a `here`.
    fn instant(&self) -> &Self::T;
    /// The caller's reading that the report is withdrawn (e.g. [`crate::withdraws::admits`]).
    fn withdrawn(&self) -> bool;
}

/// The held receipt for `digest` under one of `holders` at `scope` and `room`, if any: the least id of those that
/// count. A `here` counts if it is held, not withdrawn, at the scope and room, and no `none` by the same holder for
/// the same digest at the same scope and room (itself not withdrawn) has an instant at or after it (equal: the `none`
/// wins).
pub fn held_here<'a, C: CustodyRow>(
    rows: &[&'a C],
    digest: &C::Digest,
    holders: &BTreeSet<C::Key>,
    scope: &str,
    room: Option<&C::Id>,
) -> Option<&'a C::Id> {
    let at = |c: &C| c.digest() == digest && c.scope() == scope && c.room() == room;
    let ended = |h: &C| {
        rows.iter()
            .any(|n| !n.here() && !n.withdrawn() && at(n) && n.holder() == h.holder() && n.instant() >= h.instant())
    };
    rows.iter()
        .copied()
        .filter(|c| c.here() && !c.withdrawn() && at(c) && holders.contains(c.holder()) && !ended(c))
        .map(|c| c.id())
        .min()
}

/// A wait: what the gate is waiting on.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Pending<I> {
    /// A file row not held yet: ask again when it lands.
    Row(I),
    /// The sender's own `here` is not signed yet: ask again after it is.
    OwnReceipt,
}

impl<I> Pending<I> {
    /// The wait's token.
    pub fn as_str(&self) -> &'static str {
        match self {
            Pending::Row(_) => "wait_row",
            Pending::OwnReceipt => "own_receipt_pending",
        }
    }
}

/// Why a blob does not move.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// The file is of at most [`planes::SHAPED_FILE_MAX_BYTES`]: its bytes ride in its row.
    BytesInRow,
    /// No file row names the digest (the sender's side).
    NoFileRow,
    /// No file row names the digest (the receiver's side): nothing asked for it.
    UnsolicitedBlob,
    /// The bytes are not held locally.
    BytesNotHeld,
    /// No held `here` by the sender at the content's scope.
    SenderNoReceipt,
    /// The deciding file row's route discards it, with [`copy::Reason::as_str`]'s word.
    Route(&'static str),
    /// The link's plane refuses it.
    Plane(planes::Refusal),
}

impl Refusal {
    /// The refusal's token in the model and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            Refusal::BytesInRow => "bytes_in_row",
            Refusal::NoFileRow => "no_file_row",
            Refusal::UnsolicitedBlob => "unsolicited_blob",
            Refusal::BytesNotHeld => "bytes_not_held",
            Refusal::SenderNoReceipt => "sender_no_receipt",
            Refusal::Route(w) => w,
            Refusal::Plane(planes::Refusal::TooLarge) => "too_large",
            Refusal::Plane(planes::Refusal::ShapedFrameLimit) => "shaped_frame_limit",
        }
    }
}

/// The gate's answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Verdict<I> {
    /// The blob may move.
    Go,
    /// Not yet: ask again when the row lands, or the receipt is signed. Never a refusal.
    Wait(Pending<I>),
    /// It may not move.
    Refuse(Refusal),
}

impl<I> Verdict<I> {
    /// The answer's token in the model and the fixture.
    pub fn word(&self) -> &'static str {
        match self {
            Verdict::Go => "go",
            Verdict::Wait(p) => p.as_str(),
            Verdict::Refuse(r) => r.as_str(),
        }
    }
}

// what the file rows decide: the row that carries the content's scope, or a wait, or a refusal
enum Ruled<'a, R: AudienceRow> {
    On(&'a R),
    Wait(R::Id),
    No(Refusal),
}

// every row naming the digest answers; Go if any does, else the least parked id, else the least-id row's reason
fn ruled<'a, R: FileRow>(
    files: &[&'a R],
    digest: &R::Digest,
    party: &Party<R::Key>,
    link: &LinkFacts<R::Key>,
    rd: &Readings<'_, R>,
    want: impl Fn(&Route<R::Id>) -> bool,
) -> Option<Ruled<'a, R>> {
    let mut rows: Vec<&'a R> = files.iter().copied().filter(|f| f.names_digest(digest)).collect();
    rows.sort_by(|a, b| a.id().cmp(b.id()));
    let answers: Vec<(&'a R, Route<R::Id>)> =
        rows.into_iter().map(|f| (f, copy::route(f, party, link, rd).0)).collect();
    if let Some((f, _)) = answers.iter().find(|(_, r)| want(r)) {
        return Some(Ruled::On(*f));
    }
    let parked = answers.iter().filter_map(|(_, r)| if let Route::Park(Wait(x)) = r { Some(x) } else { None }).min();
    if let Some(x) = parked {
        return Some(Ruled::Wait(x.clone()));
    }
    answers.first().map(|(_, r)| match r {
        // the plane's refusal keeps the plane's own word, as on the receiving side
        Route::Discard(copy::Reason::Refused(p)) => Ruled::No(Refusal::Plane(*p)),
        Route::Discard(why) => Ruled::No(Refusal::Route(why.as_str())),
        // an answer that is neither the wanted one nor a discard: the row is not for this gate
        _ => Ruled::No(Refusal::Route("not_audience")),
    })
}

fn small(link: &LinkFacts<impl Ord>) -> bool {
    link.whole_size <= planes::SHAPED_FILE_MAX_BYTES
}

// gate 0: a small blob has no blob where no row names it, or a row naming it carries its bytes in the row; it passes
// only where some row names it and none of those carries bytes
fn in_row<R: FileRow>(files: &[&R], digest: &R::Digest, link: &LinkFacts<R::Key>) -> bool {
    small(link)
        && (!files.iter().any(|f| f.names_digest(digest))
            || files.iter().any(|f| f.names_digest(digest) && f.carries_bytes()))
}

/// The sender's gate before it offers or serves the bytes of the blob `digest` to `peer`. See the module for the
/// gates. `files` are the file rows the caller holds (every one naming the digest is read), `custody` its decoded
/// `custody:ack:v1` rows, `sender_holding` the keys the sender holds this content under (its own key at a clear scope,
/// the room key in a private room), `bytes_held` Edge's word that the bytes are held locally.
#[allow(clippy::too_many_arguments)]
pub fn may_offer<R, C>(
    files: &[&R],
    custody: &[&C],
    peer: &R::Key,
    sender_holding: &BTreeSet<R::Key>,
    digest: &R::Digest,
    link: &LinkFacts<R::Key>,
    bytes_held: bool,
    rd: &Readings<'_, R>,
) -> Verdict<R::Id>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    if in_row(files, digest, link) {
        return Verdict::Refuse(Refusal::BytesInRow);
    }
    let link = LinkFacts { wants: Want::Bytes, ..link.clone() };
    let f = match ruled(files, digest, &Party::Peer(peer.clone()), &link, rd, |r| matches!(r, Route::Serve)) {
        None => return Verdict::Refuse(Refusal::NoFileRow),
        Some(Ruled::Wait(x)) => return Verdict::Wait(Pending::Row(x)),
        Some(Ruled::No(w)) => return Verdict::Refuse(w),
        Some(Ruled::On(f)) => f,
    };
    if !bytes_held {
        return Verdict::Refuse(Refusal::BytesNotHeld);
    }
    if held_here(custody, digest, sender_holding, f.scope(), f.room()).is_none() {
        return Verdict::Wait(Pending::OwnReceipt);
    }
    Verdict::Go
}

/// The receiver's gate before it pulls the blob `digest` offered by `from`, and again when the bytes arrive.
/// `from_holding` are the keys `from` holds this content under.
pub fn may_receive<R, C>(
    files: &[&R],
    custody: &[&C],
    from_holding: &BTreeSet<R::Key>,
    digest: &R::Digest,
    link: &LinkFacts<R::Key>,
    rd: &Readings<'_, R>,
) -> Verdict<R::Id>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    if in_row(files, digest, link) {
        return Verdict::Refuse(Refusal::BytesInRow);
    }
    let f = match ruled(files, digest, &Party::Me, link, rd, |r| matches!(r, Route::Hold(_))) {
        None => return Verdict::Refuse(Refusal::UnsolicitedBlob),
        Some(Ruled::Wait(x)) => return Verdict::Wait(Pending::Row(x)),
        Some(Ruled::No(w)) => return Verdict::Refuse(w),
        Some(Ruled::On(f)) => f,
    };
    if held_here(custody, digest, from_holding, f.scope(), f.room()).is_none() {
        return Verdict::Refuse(Refusal::SenderNoReceipt);
    }
    match planes::plane_bytes(link.whole_size, link.shaping) {
        Ok(_) => Verdict::Go,
        Err(r) => Verdict::Refuse(Refusal::Plane(r)),
    }
}
