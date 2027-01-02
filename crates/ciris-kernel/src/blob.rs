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
//!
//!    Then **custody** ([`custody_for`], CC 3.1.3.3): a node may say it holds the blob for a row, and so
//!    offer it, only where it holds the bytes under SOME row whose audience contains that row's audience
//!    ([`audience::contains`]), or under rows whose author is that row's signer (the same key or a seated key of the same
//!    person). Custody reads the kind each row states for the digest ([`FileRow::digest_kind`], [`DigestKind`]): only file rows count for a file row; a row's
//!    own content has custody for that row alone; a consent row's is [`Custody::NeedsConsent`]. Where no row that serves has custody: [`Pending::CustodyNotForAudience`], a wait
//!    ([`Pending::NeedsConsent`] where every row that serves is a consent row). Where no row would serve,
//!    the route's word of gate 1 stands. [`may_offer`] reads every row naming the digest as one held before the record
//!    ([`HeldUnder::PreRecord`]); [`may_offer_under`] takes the caller's fact.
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
//! # A blob whose size no row declares (0.9.0; CC 2.6.1.4, CC 5.4.3)
//!
//! A row's `evidence_refs` names the blobs it cites, served under the row's own family and audience; every row a caller presents as
//! naming the digest serves, `custody:{kind}` excepted (a custody row is no naming row of a gate: its digest serves only as the receipt
//! for another row's fetch). A size is declared only by `file:{version}`, the build manifest and the tree manifest
//! ([`planes::sized_family`]); an approval is declared where the held tree row that names the digest is among the rows presented;
//! otherwise the blob is undeclared: gate 0 never answers `bytes_in_row` for it, `link.whole_size` is not read, and the fetch is
//! attempted on the row plane ([`planes::plane_bytes_undeclared`]) with the bound enforced on arrival by [`arrived`], whose
//! [`FetchFailure`] is a failed fetch and never a refusal of the row.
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

use crate::audience::{self, Audience, AudienceRow, Placed};
use crate::copy::{self, LinkFacts, Party, Readings, Route, Want};
use crate::planes;
use crate::public_rooms::Seating;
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
    /// What the row says the digest `d` is to it: the caller's fact, never derived here from a family ([`DigestKind`]). `None`: the row
    /// states none, and it gives nothing and takes nothing (custody is not for its audience, and it keeps its bytes only because it did not
    /// say). **Required, with no default**: a row that left its kind unsaid must not read as a file row.
    fn digest_kind(&self, d: &Self::Digest) -> Option<DigestKind>;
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
    /// For an installer row (`agent_files:installer:{platform}`, CC 3.1.2.1): whether `d` is the installer's OWN bytes (the second digest of its
    /// `evidence_refs`) or a chunk its chunk manifest lists, and the size the tree blob's one entry states for them (`entry`): the host's fact,
    /// `None` until that tree blob is held and checked. Default `None`: not an installer, or `d` is not one of its bytes. Read only on a row of the
    /// installer family ([`planes::installer_family`]); a chunk is named by the row as any blob is ([`FileRow::names_digest`]).
    fn installer_bytes_of(&self, _d: &Self::Digest) -> Option<InstallerBytes> {
        None
    }
}

/// What a row says one digest it names is to it ([`FileRow::digest_kind`]): CC 6.1.5, a row serves each blob it names to its audience; CC 3.1.3
/// and CC 3.1.5, content that travels apart from its row is served under that row, by the rule of its family alone.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum DigestKind {
    /// The row names the blob as a file or as evidence (`evidence_refs`): a file row, a manifest, a `holon:claim` naming blobs.
    File,
    /// The digest is of the row's own content that travels apart from it (the words of a message, the disclosure of a row): served under
    /// that same row alone.
    Own,
    /// Own content that goes to a peer only under a consent naming the peer (a trace's body): custody is the consent's to say
    /// ([`Custody::NeedsConsent`]), not the audience's.
    Consent,
}

/// What an installer row says of the bytes it names as its own ([`FileRow::installer_bytes_of`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct InstallerBytes {
    /// The size the tree blob's one entry states: the declared size of the installer's bytes and of each chunk. `None` until that blob is held and checked.
    pub entry: Option<u64>,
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
    /// The report has lapsed: the caller's instant is more than 72 hours after the report's own instant (CC 3.1.3.3, the freshness
    /// paragraph: "live for 72 hours from its instant"; the edition-2 receipt carries no `expires_at` member, so a host derives it from its
    /// clock). A lapsed report reads as unknown, never as `none`. Read only by [`live_holders`], which is advice for choosing whom to ask
    /// (CC 5.3.2.1); NEVER by a gate: "Neither gate below reads a clock", so a lapsed `here` still counts at [`may_offer`] and
    /// [`may_receive`]. **Required** since 0.21.0: whoever asks [`live_holders`] states the 72 hours.
    fn lapsed(&self) -> bool;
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

/// THE HOLDERS TO ASK for a blob's bytes (CC 3.1.3.3, the freshness paragraph; CC 5.3.2.1): the holders in force for `digest` at `scope`
/// and `room` (the conditions of [`held_here`]: a `here` held, not withdrawn, with no `none` of the same holder at the same or a later
/// instant), less the reports that have lapsed ([`CustodyRow::lapsed`]), which read as unknown and never as `none`, and only those whose
/// `here` the ASKING `party` may read: each custody row is placed as the gates place a row ([`copy::route`], `Hold` or `Offer`) and asked
/// for the party. **Advice for choosing whom to ask**: it never decides whether bytes may be offered or kept; the gates read no clock
/// and are untouched by it. Ascending by key. `blob.py`'s `live_holders`.
pub fn live_holders<'a, C>(
    rows: &[&'a C],
    digest: &<C as CustodyRow>::Digest,
    scope: &str,
    room: Option<&<C as CustodyRow>::Id>,
    party: &Party<<C as CustodyRow>::Key>,
    link: &LinkFacts<<C as CustodyRow>::Key>,
    rd: &Readings<'_, C>,
) -> Vec<&'a <C as CustodyRow>::Key>
where
    C: CustodyRow + AudienceRow<Id = <C as CustodyRow>::Id, Key = <C as CustodyRow>::Key>,
{
    let at = |c: &C| {
        <C as CustodyRow>::digest(c) == digest
            && <C as CustodyRow>::scope(c) == scope
            && <C as CustodyRow>::room(c) == room
    };
    let fresh: Vec<&'a C> = rows.iter().copied().filter(|c| !c.lapsed()).collect();
    let holders: BTreeSet<&'a <C as CustodyRow>::Key> = fresh.iter().map(|c| c.holder()).collect();
    holders
        .into_iter()
        .filter(|h| {
            let mine: Vec<&&'a C> = fresh.iter().filter(|c| *c.holder() == **h && at(c)).collect();
            mine.iter().any(|c| {
                c.here()
                    && !c.withdrawn()
                    && !mine.iter().any(|n| !n.here() && !n.withdrawn() && n.instant() >= c.instant())
                    && matches!(copy::route(**c, party, link, rd).0, Route::Hold(_) | Route::Offer)
            })
        })
        .collect()
}

/// A wait: what the gate is waiting on.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Pending<I> {
    /// A file row not held yet: ask again when it lands.
    Row(I),
    /// The sender's own `here` is not signed yet: ask again after it is.
    OwnReceipt,
    /// The node holds the bytes, but under no row whose audience contains the audience of a row that serves, and under no
    /// row authored by that row's signer ([`custody_for`], CC 3.1.3.3): a wait, not a refusal of the
    /// row. Ask again when the bytes are received under such a row.
    CustodyNotForAudience,
    /// Every row that serves names the blob as its own content that goes only under a consent naming the peer ([`DigestKind::Consent`]):
    /// ask the consent, and ask again when it is given.
    NeedsConsent,
    /// The bytes are an installer's own (or a chunk of them) and the size its tree blob's entry states is not known: the tree blob is not held and checked yet
    /// (CC 3.1.2.1). The installer row's id: fetch the first digest of this row's `evidence_refs` (its tree blob). Never an undeclared fetch: ask again when that blob is held.
    TreeBlob(I),
}

impl<I> Pending<I> {
    /// The wait's token.
    pub fn as_str(&self) -> &'static str {
        match self {
            Pending::Row(_) => "wait_row",
            Pending::OwnReceipt => "own_receipt_pending",
            Pending::CustodyNotForAudience => "custody_not_for_audience",
            Pending::NeedsConsent => "needs_consent",
            Pending::TreeBlob(_) => "wait_tree_blob",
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

// [`copy::route_blob`] for a FILE row a blob gate reads, and the rule of CIRISConstitution#348 (derived; CC 3.1.3.3: "Neither is a file row that is not in its room's
// content"): a row that is not in its room's content ([`Readings::in_content`]: its signer has no seat at the head it names) is no row the bytes are held under, so a
// row the route would hold, serve or offer WAITS, on a row that seats the signer (the one its content answer waits on) or, where none is known, on itself (as a row
// waits on a bundle): the node asks again when such a row arrives. A row the route discards, or parks on another row, keeps that word: a withdrawn row is gone whether or
// not it is in the content. The route of the ROW ([`copy::route`]) is not changed: "The row itself still goes to whoever may receive it". `blob.py`'s `_route`.
fn route_held<R: FileRow>(
    row: &R,
    party: &Party<R::Key>,
    link: &LinkFacts<R::Key>,
    rd: &Readings<'_, R>,
    declared: bool,
) -> (Route<R::Id>, crate::held::Reads<R::Id, R::Key>) {
    let (route, reads) = copy::route_blob(row, party, link, rd, declared);
    if !matches!(route, Route::Hold(_) | Route::Serve | Route::Offer) {
        return (route, reads);
    }
    match (rd.in_content)(row.id()) {
        Ok(true) => (route, reads),
        Ok(false) => (Route::Park(Wait(row.id().clone())), reads),
        Err(w) => (Route::Park(w), reads),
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
    serves: &dyn Fn(&R::Id) -> bool,
) -> Option<Ruled<'a, R>> {
    // a custody row's digest is another row's blob, never a route to bytes: it is no naming row of a gate (CC 2.6.1.4). A row `serves` says
    // does not serve (a withheld one, CC 3.1.9.2) is still held and read by every other gate, and is no route to the bytes
    let mut rows: Vec<&'a R> = files.iter().copied().filter(|f| naming(*f, digest) && serves(f.id())).collect();
    rows.sort_by(|a, b| a.id().cmp(b.id()));
    let size_declared = declared(files, digest);
    let answers: Vec<(&'a R, Route<R::Id>)> =
        rows.into_iter().map(|f| (f, route_held(f, party, link, rd, size_declared).0)).collect();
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
    is_small(link.whole_size)
}

// a row that names the digest and is no custody row
fn naming<R: FileRow>(f: &R, digest: &R::Digest) -> bool {
    f.names_digest(digest) && !planes::custody_family(f.family())
}

// whether the blob's size is declared (CC 2.6.1.4): some row naming it is one of the three that declare one (`file`, the build
// manifest, the tree manifest; an approval uses the held tree row's size, so it is declared where that row is among the naming
// rows). No naming row at all reads as declared, as before 0.9. Every other family that cites a blob declares none: the fetch
// is attempted, and the bound is enforced on arrival ([`arrived`]). `blob.py`'s `declared`.
fn declared<R: FileRow>(files: &[&R], digest: &R::Digest) -> bool {
    let mut naming_rows = files.iter().filter(|f| naming(**f, digest)).peekable();
    naming_rows.peek().is_none()
        || naming_rows
            .any(|f| planes::sized_family(f.family()) || installer_of(*f, digest).is_some_and(|i| i.entry.is_some()))
}

// the installer facts of a row naming `digest` as the installer's own bytes (or a chunk): only a row of the installer family says so
fn installer_of<R: FileRow>(f: &R, digest: &R::Digest) -> Option<InstallerBytes> {
    if planes::installer_family(f.family()) {
        f.installer_bytes_of(digest)
    } else {
        None
    }
}

// the installer row a fetch of `digest` waits on: some row names it as an installer's own bytes (or a chunk) and none states the entry's size yet. The
// size is the one the tree blob's one entry states, read once that blob is held and checked; until then the fetch waits and is never undeclared.
// `blob.py`'s `installer_size`.
fn installer_wait<R: FileRow>(files: &[&R], digest: &R::Digest) -> Option<R::Id> {
    let mut rows: Vec<(&R, InstallerBytes)> = files
        .iter()
        .copied()
        .filter(|f| naming(*f, digest))
        .filter_map(|f| installer_of(f, digest).map(|i| (f, i)))
        .collect();
    if rows.is_empty() || rows.iter().any(|(_, i)| i.entry.is_some()) {
        return None;
    }
    rows.sort_by(|a, b| a.0.id().cmp(b.0.id()));
    rows.first().map(|(f, _)| f.id().clone())
}

// gate 0: a small blob has no blob where no row names it, or a row naming it carries its bytes in the row; it passes
// only where some row names it and none of those carries bytes
fn in_row<R: FileRow>(files: &[&R], digest: &R::Digest, link: &LinkFacts<R::Key>) -> bool {
    declared(files, digest)
        && small(link)
        && (!files.iter().any(|f| naming(*f, digest)) || files.iter().any(|f| naming(*f, digest) && f.carries_bytes()))
}

/// Where the bytes were received, the caller's fact per digest ([`custody_for`]); exactly one of the two forms.
pub enum HeldUnder<'a, R> {
    /// The rows the bytes were received under: one entry for each (digest, row) at each door where bytes land, since the
    /// record began. The rule asks for SOME entry.
    Recorded(&'a [&'a R]),
    /// The blob was held before the record began: the mark, and every held row naming the digest. The rule asks for EVERY
    /// such row. A blob held before the record and received again since is presented by its entries, as `Recorded`.
    PreRecord,
}

impl<R> Clone for HeldUnder<'_, R> {
    fn clone(&self) -> Self {
        *self
    }
}

impl<R> Copy for HeldUnder<'_, R> {}

/// The answer of [`custody_for`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Custody<I> {
    /// The node may say it holds the blob for the row.
    Allowed,
    /// It may not: no row the bytes are held under has the row's audience, and none is authored by its signer.
    NotForAudience,
    /// A row the placement of which waits is not held yet: ask again when it lands.
    Wait(I),
    /// The row's digest is its own content that goes only under a consent naming the peer ([`DigestKind::Consent`]), whatever the audience and
    /// the entries: the store asks the consent (`consent::may_send`), not the audience.
    NeedsConsent,
}

// what a row the bytes are held under is, as an entry
enum Entry<I, K> {
    Gone,
    Wait(I),
    Unplaced,
    Placed(Audience<K>),
}

// an entry row's state: withdrawn, taken down or lapsed is no entry; a row whose placement waits waits; one refused or undecided is
// unplaced; else its audience. The `Party::Me` reading of [`copy::route`], and [`audience::place`] for the audience.
fn entry_of<R: AudienceRow>(row: &R, rd: &Readings<'_, R>) -> Entry<R::Id, R::Key> {
    let link = LinkFacts {
        attributed: None,
        key_matches_row: false,
        announced: false,
        shaping: planes::LinkShaping::None,
        wants: Want::Row,
        whole_size: 0,
    };
    match copy::route(row, &Party::Me, &link, rd).0 {
        Route::Discard(copy::Reason::Withdrawn(_) | copy::Reason::TakenDown(_) | copy::Reason::Lapsed) => {
            return Entry::Gone
        }
        Route::Park(Wait(x)) => return Entry::Wait(x),
        Route::Discard(copy::Reason::Unplaced(_)) => return Entry::Unplaced,
        _ => {}
    }
    match audience::place(row, rd.roster, rd.person, rd.joins) {
        Placed::Placed(_, a) => Entry::Placed(a),
        Placed::Wait(Wait(x)) => Entry::Wait(x),
        Placed::WaitBundle => Entry::Wait(row.id().clone()),
        _ => Entry::Unplaced,
    }
}

// the row `e` is authored by `b`'s signer: the same key, or a seated key of the same person (never an agent's or a node's key
// the person owns, never a pseudonym's)
fn authored<R: AudienceRow>(e: &R, b: &R, rd: &Readings<'_, R>) -> bool {
    e.signer() == b.signer()
        || ((rd.person.voice)(b.signer()).is_some_and(|p| (rd.person.voice)(e.signer()).is_some_and(|q| p == q)))
}

/// WHEN A NODE MAY SAY IT HOLDS A BLOB FOR A ROW (CC 3.1.3.3): a node may sign a `here` for the row `b`,
/// and so offer its blob, only where it holds the bytes under SOME row whose audience contains `b`'s audience, or under rows
/// whose author is `b`'s signer (the same key or a seated key of the same person). What `b`'s signer itself holds is the
/// producer's duty: no door check.
///
/// `held_under`, the caller's fact per digest: [`HeldUnder::Recorded`]: some entry that has `b`'s audience, or is authored by
/// `b`'s signer, allows it; an entry withdrawn, taken down or lapsed is no entry, and one whose own placement is refused,
/// undecided or waits is skipped. [`HeldUnder::PreRecord`]: every held row of `files` naming the digest (a custody row is none,
/// and one withdrawn, taken down or lapsed is not among them) has `b`'s audience, or every one is authored by `b`'s signer; a
/// row whose placement waits on a row not held is the wait ([`Custody::Wait`], the least id); one refused or undecided does not
/// qualify. `b`'s own row may be an entry. `models/causal_kernel/blob.py`'s `custody_for`.
pub fn custody_for<R: FileRow>(
    b: &R,
    held_under: HeldUnder<'_, R>,
    files: &[&R],
    digest: &R::Digest,
    rd: &Readings<'_, R>,
) -> Custody<R::Id> {
    let kb = match b.digest_kind(digest) {
        None => return Custody::NotForAudience,
        Some(DigestKind::Consent) => return Custody::NeedsConsent,
        Some(k) => k,
    };
    let Entry::Placed(mine) = entry_of(b, rd) else { return Custody::NotForAudience };
    if kb == DigestKind::Own {
        // its own content: custody for that same row only, under its own audience
        let own = match held_under {
            HeldUnder::Recorded(entries) => entries.iter().any(|e| e.id() == b.id()),
            HeldUnder::PreRecord => {
                let live: Vec<&R> = files
                    .iter()
                    .copied()
                    .filter(|f| naming(*f, digest) && !matches!(entry_of(*f, rd), Entry::Gone))
                    .collect();
                !live.is_empty() && live.iter().all(|f| f.id() == b.id())
            }
        };
        return if own { Custody::Allowed } else { Custody::NotForAudience };
    }
    let has = |e: &R, a: &Audience<R::Key>| audience::contains(a, &mine, rd.person) || authored(e, b, rd);
    match held_under {
        HeldUnder::Recorded(entries) => {
            // only the rows that name the digest as a file count
            let some = entries.iter().any(|e| {
                e.digest_kind(digest) == Some(DigestKind::File)
                    && matches!(&entry_of(*e, rd), Entry::Placed(a) if has(e, a))
            });
            if some {
                Custody::Allowed
            } else {
                Custody::NotForAudience
            }
        }
        HeldUnder::PreRecord => {
            let mut rows: Vec<&R> = files.iter().copied().filter(|f| naming(*f, digest)).collect();
            rows.sort_by(|a, b| a.id().cmp(b.id()));
            let live: Vec<(&R, Entry<R::Id, R::Key>)> =
                rows.into_iter().map(|f| (f, entry_of(f, rd))).filter(|(_, e)| !matches!(e, Entry::Gone)).collect();
            // a held row that carries the digest otherwise than as a file (or states no kind) is a row the bytes were received under as no file
            if live.iter().any(|(f, _)| f.digest_kind(digest) != Some(DigestKind::File)) {
                return Custody::NotForAudience;
            }
            if let Some(x) = live.iter().filter_map(|(_, e)| if let Entry::Wait(x) = e { Some(x) } else { None }).min()
            {
                return Custody::Wait(x.clone());
            }
            let every_audience =
                live.iter().all(|(_, e)| matches!(e, Entry::Placed(a) if audience::contains(a, &mine, rd.person)));
            let every_author = live.iter().all(|(f, e)| matches!(e, Entry::Placed(_)) && authored(*f, b, rd));
            if !live.is_empty() && (every_audience || every_author) {
                Custody::Allowed
            } else {
                Custody::NotForAudience
            }
        }
    }
}

/// Why the blob stays or goes when a row is withdrawn: [`kept_by_other_row`].
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Kept<I> {
    /// No other row keeps it: the blob descends under the withdrawal.
    Goes,
    /// A row keeps it, by the kind it states or by its custody: the least id of those that do.
    ByRow(I),
    /// Kept only because a row did not state its kind (it may be a row that keeps its own bytes): that row, the least id. A stated keeper
    /// wins over it.
    Unstated(I),
}

impl<I> Kept<I> {
    /// Whether the blob is kept.
    pub fn is_kept(&self) -> bool {
        !matches!(self, Kept::Goes)
    }
}

/// Whether the blob is KEPT by another row when the row `withdrawn` is withdrawn (CC 3.1.3.3). **Keeping and offering are two questions**: a
/// row's own bytes are never destroyed on another row's word. Some other row naming the digest, not itself withdrawn, taken down or lapsed,
/// and:
/// * stating [`DigestKind::Own`] or [`DigestKind::Consent`]: keeps its own bytes where it is placed or its placement waits (one refused or
///   undecided keeps nothing). Recorded: where it is among the entries that have lost `withdrawn`; before the record: always.
/// * stating no kind: keeps (before the record; recorded, where it is among the entries): [`Kept::Unstated`].
/// * stating [`DigestKind::File`]: before the record, keeps whenever it is placed, whatever other rows name the digest (what the bytes came
///   under cannot be told, and destroying cannot be undone; offering stays closed by [`custody_for`]). Recorded: keeps where its custody
///   ([`custody_for`]) over the entries that have lost `withdrawn` is allowed, or waits on another row's placement. A row that has not concluded keeps nothing.
///   The cost: before the record only, a row of another member that names this file's digest can keep the bytes on a node after a row of
///   yours is withdrawn; with a record, only a row the bytes also came under keeps them.
///
/// Where `withdrawn` is not a file row (own, consent or unstated) and the form is [`HeldUnder::PreRecord`], no other file row keeps the bytes:
/// they were held under it as no file. The answer names the keeper, so a store can count what it did not erase; a keeper by a stated kind wins
/// over one that did not state it. `files` must hold every held row naming the digest, each stating its kind. It is the `kept_elsewhere` fact
/// of [`crate::erasure::may_erase`] (`kept_by_other_row(..).is_kept()`). `blob.py`'s `kept_by_other_row`.
pub fn kept_by_other_row<R: FileRow>(
    withdrawn: &R::Id,
    files: &[&R],
    digest: &R::Digest,
    held_under: HeldUnder<'_, R>,
    rd: &Readings<'_, R>,
) -> Kept<R::Id> {
    let rest: Vec<&R> = files.iter().copied().filter(|f| f.id() != withdrawn).collect();
    let entries: Vec<&R>;
    let hu = match held_under {
        HeldUnder::Recorded(es) => {
            entries = es.iter().copied().filter(|e| e.id() != withdrawn).collect();
            HeldUnder::Recorded(&entries)
        }
        HeldUnder::PreRecord => HeldUnder::PreRecord,
    };
    let a_nonfile = matches!(held_under, HeldUnder::PreRecord)
        && files.iter().any(|f| f.id() == withdrawn && f.digest_kind(digest) != Some(DigestKind::File));
    let among = |b: &R| match hu {
        HeldUnder::Recorded(es) => es.iter().any(|e| e.id() == b.id()),
        HeldUnder::PreRecord => true,
    };
    let mut others: Vec<&R> = rest.iter().copied().filter(|f| naming(*f, digest)).collect();
    others.sort_by(|a, b| a.id().cmp(b.id()));
    let (mut stated, mut unstated): (Vec<R::Id>, Vec<R::Id>) = (Vec::new(), Vec::new());
    for b in others {
        let st = entry_of(b, rd);
        if matches!(st, Entry::Gone) {
            continue;
        }
        match b.digest_kind(digest) {
            Some(DigestKind::Own | DigestKind::Consent) => {
                if matches!(st, Entry::Placed(_) | Entry::Wait(_)) && among(b) {
                    stated.push(b.id().clone());
                }
            }
            None => {
                if among(b) {
                    unstated.push(b.id().clone());
                }
            }
            Some(DigestKind::File) => {
                if a_nonfile {
                    continue; // the bytes were also held under it as no file: no file row's custody keeps them
                }
                // before the record we cannot tell what the bytes came under, and destroying cannot be undone: a placed file row keeps
                if matches!(hu, HeldUnder::PreRecord) && matches!(st, Entry::Placed(_)) {
                    stated.push(b.id().clone());
                    continue;
                }
                if matches!(custody_for(b, hu, &rest, digest, rd), Custody::Allowed | Custody::Wait(_)) {
                    stated.push(b.id().clone());
                }
            }
        }
    }
    match (stated.into_iter().next(), unstated.into_iter().next()) {
        (Some(k), _) => Kept::ByRow(k),
        (None, Some(u)) => Kept::Unstated(u),
        (None, None) => Kept::Goes,
    }
}

/// The sender's gate before it offers or serves the bytes of the blob `digest` to `peer`, the node holding the bytes as
/// [`HeldUnder::PreRecord`] ([`may_offer_under`]). See the module for the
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
    may_offer_under(files, custody, peer, sender_holding, digest, link, bytes_held, rd, HeldUnder::PreRecord)
}

/// [`may_offer`] with the caller's fact of where the bytes were received ([`HeldUnder`], per digest). Gates in order: 0
/// [`Refusal::BytesInRow`]; 1 the route (where no row serves, its word); 2 [`Refusal::BytesNotHeld`]; 2b custody
/// ([`custody_for`]) of the rows that serve: some has it, else [`Pending::Row`] where a row not held is the wait, else
/// [`Pending::CustodyNotForAudience`]; 3 the node's own receipt, for a row that has custody ([`Pending::OwnReceipt`]). A `here`
/// already signed for a row that fails custody makes no offer for it.
#[allow(clippy::too_many_arguments)]
pub fn may_offer_under<R, C>(
    files: &[&R],
    custody: &[&C],
    peer: &R::Key,
    sender_holding: &BTreeSet<R::Key>,
    digest: &R::Digest,
    link: &LinkFacts<R::Key>,
    bytes_held: bool,
    rd: &Readings<'_, R>,
    held_under: HeldUnder<'_, R>,
) -> Verdict<R::Id>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    may_offer_serving(files, custody, peer, sender_holding, digest, link, bytes_held, rd, held_under, &|_| true)
}

// [`may_offer_under`], with the rows `serves` says serve: the others stay among `files` (custody reads every held row that names the digest, and
// so does the size a row declares) and are no route to the bytes (CC 3.1.9.2; `models/causal_kernel/blob.py` `may_offer`'s `serves`)
#[allow(clippy::too_many_arguments)]
fn may_offer_serving<R, C>(
    files: &[&R],
    custody: &[&C],
    peer: &R::Key,
    sender_holding: &BTreeSet<R::Key>,
    digest: &R::Digest,
    link: &LinkFacts<R::Key>,
    bytes_held: bool,
    rd: &Readings<'_, R>,
    held_under: HeldUnder<'_, R>,
    serves: &dyn Fn(&R::Id) -> bool,
) -> Verdict<R::Id>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    if in_row(files, digest, link) {
        return Verdict::Refuse(Refusal::BytesInRow);
    }
    let link = LinkFacts { wants: Want::Bytes, ..link.clone() };
    match ruled(files, digest, &Party::Peer(peer.clone()), &link, rd, |r| matches!(r, Route::Serve), serves) {
        None => return Verdict::Refuse(Refusal::NoFileRow),
        Some(Ruled::Wait(x)) => return Verdict::Wait(Pending::Row(x)),
        Some(Ruled::No(w)) => return Verdict::Refuse(w),
        Some(Ruled::On(_)) => {}
    }
    if let Some(x) = installer_wait(files, digest) {
        return Verdict::Wait(Pending::TreeBlob(x));
    }
    if !bytes_held {
        return Verdict::Refuse(Refusal::BytesNotHeld);
    }
    // the rows that serve, each asked whether the node may hold the bytes for it
    let size_declared = declared(files, digest);
    let mut serving: Vec<&R> = files.iter().copied().filter(|f| naming(*f, digest) && serves(f.id())).collect();
    serving.sort_by(|a, b| a.id().cmp(b.id()));
    serving.retain(|f| {
        matches!(route_held(*f, &Party::Peer(peer.clone()), &link, rd, size_declared).0, Route::Serve)
    });
    let mut waits: Vec<R::Id> = Vec::new();
    let mut with_custody: Option<&R> = None;
    let (mut asked, mut consent) = (0usize, 0usize);
    for f in serving {
        asked += 1;
        match custody_for(f, held_under, files, digest, rd) {
            Custody::Allowed => {
                with_custody = Some(f);
                break;
            }
            Custody::Wait(x) => waits.push(x),
            Custody::NeedsConsent => consent += 1,
            Custody::NotForAudience => {}
        }
    }
    let Some(f) = with_custody else {
        return match waits.into_iter().min() {
            Some(x) => Verdict::Wait(Pending::Row(x)),
            // every row that serves is a consent row: the consent is asked, not the audience
            None if asked > 0 && consent == asked => Verdict::Wait(Pending::NeedsConsent),
            None => Verdict::Wait(Pending::CustodyNotForAudience),
        };
    };
    if held_here(custody, digest, sender_holding, f.scope(), f.room()).is_none() {
        return Verdict::Wait(Pending::OwnReceipt);
    }
    Verdict::Go
}

/// The answer of [`may_offer_unwithheld`].
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Offer<I> {
    /// Every row that names the blob is withheld by a standing quarantine (CC 3.1.9.2): the least marker. No byte moves.
    Withheld(I),
    /// The gates' verdict, with only the rows that are not withheld serving.
    Gates(Verdict<I>),
}

/// [`may_offer_under`] with a quarantine's withhold read (`models/causal_kernel/quarantine.py` `may_offer`; kernel 0.11.0; CC 3.1.9.2: a node "serves no
/// peer a row signed as the marker's subject in the group the marker is placed in, nor a blob that only such rows name"). `withheld` is the host's
/// [`crate::quarantine::Reader::withheld`] over its own placement. A blob is withheld where EVERY row that names it is: [`Offer::Withheld`]. Where
/// one waits and none is free the offer waits on that row ([`Pending::Row`]). Otherwise the gates run over ALL the held rows, a withheld row or one
/// whose placement waits still read by custody (CC 3.1.3.3: under the pre-record form custody reads every held row that names the digest, and a
/// withheld row is still read), and only the free rows SERVE: a quarantine never makes a file travel wider. No existing signature changes.
#[allow(clippy::too_many_arguments)]
pub fn may_offer_unwithheld<R, C>(
    files: &[&R],
    custody: &[&C],
    peer: &R::Key,
    sender_holding: &BTreeSet<R::Key>,
    digest: &R::Digest,
    link: &LinkFacts<R::Key>,
    bytes_held: bool,
    rd: &Readings<'_, R>,
    held_under: HeldUnder<'_, R>,
    withheld: &dyn Fn(&R::Id) -> crate::quarantine::Withheld<R::Id>,
) -> Offer<R::Id>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    use crate::quarantine::Withheld;
    let got: Vec<(&R::Id, Withheld<R::Id>)> =
        files.iter().copied().filter(|f| naming(*f, digest)).map(|f| (f.id(), withheld(f.id()))).collect();
    if !got.is_empty() && !got.iter().any(|(_, w)| matches!(w, Withheld::Free)) {
        if let Some(x) = got.iter().filter_map(|(_, w)| if let Withheld::Waits(x) = w { Some(x) } else { None }).min() {
            return Offer::Gates(Verdict::Wait(Pending::Row(x.clone())));
        }
        if let Some(m) =
            got.iter().filter_map(|(_, w)| if let Withheld::Withheld(m) = w { Some(m) } else { None }).min()
        {
            return Offer::Withheld(m.clone());
        }
    }
    let free = |id: &R::Id| got.iter().all(|(g, w)| *g != id || matches!(w, Withheld::Free));
    Offer::Gates(may_offer_serving(
        files,
        custody,
        peer,
        sender_holding,
        digest,
        link,
        bytes_held,
        rd,
        held_under,
        &free,
    ))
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
    let f = match ruled(files, digest, &Party::Me, link, rd, |r| matches!(r, Route::Hold(_)), &|_| true) {
        None => return Verdict::Refuse(Refusal::UnsolicitedBlob),
        Some(Ruled::Wait(x)) => return Verdict::Wait(Pending::Row(x)),
        Some(Ruled::No(w)) => return Verdict::Refuse(w),
        Some(Ruled::On(f)) => f,
    };
    if let Some(x) = installer_wait(files, digest) {
        return Verdict::Wait(Pending::TreeBlob(x));
    }
    if held_here(custody, digest, from_holding, f.scope(), f.room()).is_none() {
        return Verdict::Refuse(Refusal::SenderNoReceipt);
    }
    // an undeclared size is attempted on the row plane and its bound enforced on arrival ([`arrived`])
    if !declared(files, digest) {
        return Verdict::Go;
    }
    match planes::plane_bytes(link.whole_size, link.shaping) {
        Ok(_) => Verdict::Go,
        Err(r) => Verdict::Refuse(Refusal::Plane(r)),
    }
}

/// Why a fetch that was attempted failed. It is NEVER a refusal of the row: the row stays held and unrefused (CC 2.6.1.4, CC 5.4.3).
/// A separate type from [`Refusal`] (which is not `#[non_exhaustive]`): a refusal is the gate's answer before the pull, from what the
/// rows say; a failed fetch is what the transfer found.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum FetchFailure {
    /// The bytes went over the shaped link's bound: more than [`planes::SHAPED_FILE_MAX_BYTES`] on a shaped-only link, the same for an
    /// undeclared size as for a declared one. Its served word is the existing "This file is too large to access over shaped links"
    /// ([`planes::Refusal::TooLarge`]); a retry on an unshaped link is allowed.
    TooLarge,
    /// A blob no row declares a size for went over the receiver's own ceiling on the octets it buffers (CC 5.3.2.11, CC 2.6.1.6).
    OverCeiling,
    /// The bytes arrived whole and the row no longer admits them: asked again at arrival ([`arrived_for`]), the kernel's receive answer
    /// is not `Go` (the row is withdrawn, taken down, lapsed, or no longer for this node, or its sender no longer holds a receipt).
    /// "Permission at request time gives no right to keep the bytes": they are not kept, and are fetched again once the row reads.
    NoLongerAdmitted,
    /// The bytes arrived whole and their digest is not the one the row cites.
    DigestMismatch,
}

impl FetchFailure {
    /// The failure's token in the model and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            FetchFailure::TooLarge => "too_large",
            FetchFailure::OverCeiling => "over_ceiling",
            FetchFailure::DigestMismatch => "digest_mismatch",
            FetchFailure::NoLongerAdmitted => "no_longer_admitted",
        }
    }

    /// The served string: for [`FetchFailure::TooLarge`] the text's (CC 5.4.3); the others have none of their own.
    pub fn served(&self) -> Option<&'static str> {
        match self {
            FetchFailure::TooLarge => Some(planes::Refusal::TooLarge.as_str()),
            FetchFailure::OverCeiling | FetchFailure::DigestMismatch | FetchFailure::NoLongerAdmitted => None,
        }
    }
}

/// THE BYTES ARRIVED, with the kernel's own receive answer asked again AT ARRIVAL: [`may_receive`] over the rows and readings the caller
/// holds now, then [`arrived`]. Where the row is by then withdrawn, taken down, lapsed or no longer for this node (the answer is not
/// `Go`), the bytes are not kept: `Err(`[`FetchFailure::NoLongerAdmitted`]`)`, a failed fetch, never a kept blob, and the blob is fetched
/// again once the row reads. The caller supplies no verdict, so none can be presented wrong; an old caller of [`arrived`] is unchanged.
/// `blob.py`'s `arrived_for`.
#[allow(clippy::too_many_arguments)]
pub fn arrived_for<R, C>(
    files: &[&R],
    custody: &[&C],
    from_holding: &BTreeSet<R::Key>,
    digest: &R::Digest,
    link: &LinkFacts<R::Key>,
    rd: &Readings<'_, R>,
    length: u64,
    digest_matched: bool,
    ceiling: Option<u64>,
) -> Result<(), FetchFailure>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    if !matches!(may_receive(files, custody, from_holding, digest, link, rd), Verdict::Go) {
        return Err(FetchFailure::NoLongerAdmitted);
    }
    arrived(link.shaping, length, digest_matched, ceiling)
}

/// The least a receiver's ceiling on the octets it buffers may be: 1 MiB (CC 2.6.1.6: "The ceiling is local, MUST NOT be below 1 MiB").
pub const MIN_FETCH_CEILING: u64 = 1_048_576;

/// What the installer's bytes were when they arrived ([`installer_arrived`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum InstallerArrived {
    /// The bytes are the entry's.
    Ok,
    /// The bytes disagree with the entry: they are no installer, `build_manifest_descriptor_mismatch` about the BYTES. The row stands.
    Mismatch,
    /// The tree blob is not held and checked: the entry's size is not known, nothing can be told.
    WaitTreeBlob,
}

/// A chunked installer's facts as the host read them from the chunk manifest (version 1, CC 3.1.3.4) and the joined chunks.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Chunked {
    /// The size the manifest states for each chunk.
    pub chunk_sizes: Vec<u64>,
    /// The manifest's `total_size`.
    pub total_size: u64,
    /// The length of the chunks joined.
    pub joined_len: u64,
}

/// The installer's bytes at arrival (CC 3.1.2.1): their length and SHA-256 against the tree blob's entry, before they are served or run. `entry`: the
/// size the entry states (`None`: the tree blob is not held, [`InstallerArrived::WaitTreeBlob`]). Whole: `length` and `sha_matched`. Chunked
/// (`chunked`): the chunk sizes sum to no more than the entry's size, the manifest's `total_size` and the joined length are the entry's size, and the
/// joined SHA-256 matched. Bytes that disagree are no installer ([`InstallerArrived::Mismatch`]) and the row still stands. The host hashes and
/// counts; the crate compares. `blob.py`'s `installer_bytes`.
pub fn installer_arrived(
    entry: Option<u64>,
    length: u64,
    sha_matched: bool,
    chunked: Option<&Chunked>,
) -> InstallerArrived {
    let Some(entry) = entry else { return InstallerArrived::WaitTreeBlob };
    match chunked {
        None => {
            if length != entry {
                return InstallerArrived::Mismatch;
            }
        }
        Some(c) => {
            if c.chunk_sizes.iter().sum::<u64>() > entry || c.total_size != entry || c.joined_len != entry {
                return InstallerArrived::Mismatch;
            }
        }
    }
    if !sha_matched {
        return InstallerArrived::Mismatch;
    }
    InstallerArrived::Ok
}

/// THE BYTES ARRIVED (CC 2.6.1.4, CC 5.3.2.11, CC 2.6.1.6, CC 5.4.3), for a blob of ANY family: their `length`, and whether their digest
/// matched the one the row cites (`digest_matched`; the crate hashes nothing, the receiver does). `ceiling`: `None` where a row declares
/// the blob's size (it was checked before the pull); otherwise the receiver's LOCAL finite ceiling on the octets it buffers, which
/// CC 5.3.2.11 makes the bound of a blob cited only by a bare `evidence_refs[]` string ("a consumer fetching it enforces the cap of CC
/// 2.6.1.6 instead"; a consumer MUST NOT invent a size field). A ceiling below [`MIN_FETCH_CEILING`] is read as that floor, the text's.
/// On a shaped-only link more than 16 KiB cannot cross, for a declared size and an undeclared one alike, and that bound comes first; an
/// unshaped link's bound is the ceiling (none for a declared size). `Ok(())`: the fetch completed. `Err`: a FAILED FETCH, never a refusal
/// of the row. The bound is read before the digest (a transfer over it is cut off). `blob.py`'s `arrived`.
pub fn arrived(
    shaping: planes::LinkShaping,
    length: u64,
    digest_matched: bool,
    ceiling: Option<u64>,
) -> Result<(), FetchFailure> {
    if length > planes::SHAPED_FILE_MAX_BYTES && matches!(shaping, planes::LinkShaping::ShapedOnly { .. }) {
        return Err(FetchFailure::TooLarge);
    }
    if ceiling.is_some_and(|c| length > c.max(MIN_FETCH_CEILING)) {
        return Err(FetchFailure::OverCeiling);
    }
    if !digest_matched {
        return Err(FetchFailure::DigestMismatch);
    }
    Ok(())
}

// ---------------------------------------------------------------------------------------------------------------------------------
// File bytes (`models/causal_kernel/FILE_BYTES.md`; CC 3.1.3.3, CC 3.1.3.4, CC 6.1.5.3): what a file row carries, the receipt a node signs
// for it, and the pulls a node owes. The reference is `blob.py` (`carries_bytes_rule`, `held_none`, `receipt_due`, `pull_owed`, `pulls_owed`),
// checked by `check_file_bytes.py`; `tests/file_bytes.rs` replays its scene file. The kernel signs nothing and reads no clock: what it says
// is due, the host signs; an instant is the report's own.
// ---------------------------------------------------------------------------------------------------------------------------------

/// The size at or below which a file carries its bytes in its row, and above which it does not (CC 3.1.3.4: "A file whose whole size, `size`,
/// is at most 16,384 bytes MUST carry `bytes`, and a larger one MUST NOT"). The same number as [`planes::SHAPED_FILE_MAX_BYTES`] (CC 5.4.3,
/// `shaped_file_max_bytes`), which is the bound of a fetch on a shaped link: two rules that the text gives the one number. Read by [`is_small`] alone.
pub const SMALL_FILE_MAX_BYTES: u64 = 16_384;
const _: () = assert!(SMALL_FILE_MAX_BYTES == planes::SHAPED_FILE_MAX_BYTES);

/// Whether a file of this whole size is small: it carries its bytes in its row and has no blob (CC 3.1.3.4). The one function every gate reads.
pub fn is_small(size: u64) -> bool {
    size <= SMALL_FILE_MAX_BYTES
}

/// The `bytes` member of a file row, as a host states it (CC 3.1.3.4: "Every node checks, with no key, that the SHA-256 of `bytes` equals
/// `digest` and that its length equals `size`"). The host hashes; the kernel compares the length with the size.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CarriedBytes {
    /// The length of the member.
    pub len: u64,
    /// The SHA-256 of the member equals the row's `digest`: the host's fact.
    pub matches_digest: bool,
}

/// Why a file row's bytes are refused.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum BytesRefusal {
    /// A small file omits its bytes, a larger one carries them, or the bytes are not those the row names (CC 3.1.3.4).
    Edition2PayloadInvalid,
}

impl BytesRefusal {
    /// The text's token (`manifests/refusal_tokens.tsv`).
    pub fn as_str(&self) -> &'static str {
        match self {
            BytesRefusal::Edition2PayloadInvalid => "edition2_payload_invalid",
        }
    }
}

/// The answer of [`carries_bytes_rule`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum BytesRule {
    /// The row carries its bytes rightly.
    Ok,
    /// It does not.
    Refused(BytesRefusal),
}

impl BytesRule {
    /// The answer's word in the model and the fixture.
    pub fn word(&self) -> &'static str {
        match self {
            BytesRule::Ok => "ok",
            BytesRule::Refused(r) => r.as_str(),
        }
    }
}

/// DOES A FILE ROW CARRY ITS BYTES RIGHTLY (CC 3.1.3.4): a file of at most [`SMALL_FILE_MAX_BYTES`] carries `bytes`, and a larger one does not;
/// what it carries is as long as its `size` and is what its digest names. `bytes`: `None` where the row has no `bytes` member. A row of a
/// chunked file (it names a stream and carries no digest) is not asked (FILE_BYTES.md, question 2). `blob.py`'s `carries_bytes_rule`.
pub fn carries_bytes_rule(size: u64, bytes: Option<CarriedBytes>) -> BytesRule {
    let bad = BytesRule::Refused(BytesRefusal::Edition2PayloadInvalid);
    match bytes {
        None if is_small(size) => bad,
        None => BytesRule::Ok,
        Some(_) if !is_small(size) => bad,
        Some(b) if b.len != size || !b.matches_digest => bad,
        Some(_) => BytesRule::Ok,
    }
}

/// The least id of the node's own `none` that DROPS the bytes, if any (CC 3.1.3.3: "It signs `none` when it cuts the bytes"): a `none`, not
/// withdrawn, under one of the `holders`, for the digest at the scope and room, that ends an earlier `here` of the same holder (the `here` at an
/// instant not after it; on an equal instant the `none` wins, as in [`held_here`]) and is not lifted by a `here` of the same holder at a later
/// instant. A `none` with no `here` before it is "node responsive, no copy" (CC 3.1.3.3, rule 3) and drops nothing: as built, the text does not
/// say how the two are told apart (FILE_BYTES.md, question 1). `blob.py`'s `held_none`.
pub fn held_none<'a, C: CustodyRow>(
    rows: &[&'a C],
    digest: &C::Digest,
    holders: &BTreeSet<C::Key>,
    scope: &str,
    room: Option<&C::Id>,
) -> Option<&'a C::Id> {
    let mine: Vec<&'a C> = rows
        .iter()
        .copied()
        .filter(|c| {
            c.digest() == digest
                && c.scope() == scope
                && c.room() == room
                && holders.contains(c.holder())
                && !c.withdrawn()
        })
        .collect();
    mine.iter()
        .filter(|n| !n.here())
        .filter(|n| {
            let hs = || mine.iter().filter(|h| h.here() && h.holder() == n.holder());
            hs().any(|h| h.instant() <= n.instant()) && !hs().any(|h| h.instant() > n.instant())
        })
        .map(|n| n.id())
        .min()
}

/// What the host states of the node's copy of the bytes of a file row.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum CopyHeld {
    /// The node holds no copy.
    NoCopy,
    /// The bytes are held and their digest is not yet checked.
    Unverified,
    /// The bytes are held and verify against the digest (CC 5.3.2.11).
    Verified,
    /// The node cut the bytes.
    Cut,
}

/// A custody report's state.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum ReportState {
    /// `here`.
    Here,
    /// `none`.
    None,
}

impl ReportState {
    /// The report's `custody_state` word.
    pub fn as_str(&self) -> &'static str {
        match self {
            ReportState::Here => "here",
            ReportState::None => "none",
        }
    }
}

/// The key the host signs a report under (CC 3.1.3.3: "At a clear scope it is the device's own report, and in a private room it is the report
/// under the room key the node keeps for that room").
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum SignedUnder<I> {
    /// The device's own key.
    NodeKey,
    /// The key the node keeps for this room.
    RoomKey(I),
}

/// The answer of [`receipt_due`].
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum ReceiptDue<I> {
    /// The host signs this report, under this key.
    Sign(ReportState, SignedUnder<I>),
    /// Nothing to sign yet: ask again when the row lands ([`Pending::Row`]), or the node holds the bytes under a row of the audience
    /// ([`Pending::CustodyNotForAudience`]), or the consent is given ([`Pending::NeedsConsent`]).
    Wait(Pending<I>),
    /// The bytes are held and their digest is not checked yet: ask again when it is (as built, the text does not say the word).
    BytesUnverified,
    /// No report is due for the row: it is no row for this node (the route's word: `withdrawn`, `taken_down`, `lapsed`, `not_audience`,
    /// `unplaced`).
    Nothing(&'static str),
}

// what the route says of a row for this node: it stands, it waits on a row, or it is no row for the node with the route's word
enum Standing<I> {
    Hold,
    Park(I),
    No(&'static str),
}

fn standing<R: FileRow>(b: &R, rd: &Readings<'_, R>) -> Standing<R::Id> {
    // the node's own gate reads no link: the party is this node
    let link = LinkFacts {
        attributed: None,
        key_matches_row: false,
        announced: false,
        shaping: planes::LinkShaping::None,
        wants: Want::Row,
        whole_size: 0,
    };
    match route_held(b, &Party::Me, &link, rd, true).0 {
        Route::Park(Wait(x)) => Standing::Park(x),
        Route::Hold(_) => Standing::Hold,
        Route::Discard(why) => Standing::No(why.as_str()),
        _ => Standing::No("not_audience"),
    }
}

fn gone_word(w: &str) -> bool {
    matches!(w, "withdrawn" | "taken_down" | "lapsed")
}

/// WHICH RECEIPT THIS NODE SIGNS FOR A HELD FILE ROW `b` (CC 3.1.3.3, "No blob moves without a receipt"). `copy`: the host's fact of its bytes
/// ([`CopyHeld`]); `seating`: how the row's room is seated ([`crate::public_rooms::seating_of`]; `None` at a clear scope with no room), so that
/// a private room's receipt is signed under the room's key; `held_under` and `files` as [`custody_for`] reads them.
///
/// In order: a row that waits on a row not held is [`ReceiptDue::Wait`] on it, whatever the copy. A row that is no row for the node still
/// gets a `none` where it is withdrawn, taken down or lapsed and the node cut the bytes or holds no copy (it says so); otherwise
/// [`ReceiptDue::Nothing`] with the route's word. A cut or missing copy is `none`. Bytes held and not verified are
/// [`ReceiptDue::BytesUnverified`]. Bytes that verify are `here` where [`custody_for`] allows, else its wait. `blob.py`'s `receipt_due`.
pub fn receipt_due<R: FileRow>(
    b: &R,
    files: &[&R],
    held_under: HeldUnder<'_, R>,
    copy: CopyHeld,
    seating: Option<Seating>,
    digest: &R::Digest,
    rd: &Readings<'_, R>,
) -> ReceiptDue<R::Id> {
    let st = standing(b, rd);
    if let Standing::Park(x) = st {
        return ReceiptDue::Wait(Pending::Row(x));
    }
    let key = match (seating, b.room()) {
        (Some(Seating::Private), Some(room)) => SignedUnder::RoomKey(room.clone()),
        _ => SignedUnder::NodeKey,
    };
    let dropped = matches!(copy, CopyHeld::Cut | CopyHeld::NoCopy);
    if let Standing::No(w) = st {
        return if gone_word(w) && dropped { ReceiptDue::Sign(ReportState::None, key) } else { ReceiptDue::Nothing(w) };
    }
    if dropped {
        return ReceiptDue::Sign(ReportState::None, key);
    }
    if copy == CopyHeld::Unverified {
        return ReceiptDue::BytesUnverified;
    }
    match custody_for(b, held_under, files, digest, rd) {
        Custody::Allowed => ReceiptDue::Sign(ReportState::Here, key),
        Custody::Wait(x) => ReceiptDue::Wait(Pending::Row(x)),
        Custody::NotForAudience => ReceiptDue::Wait(Pending::CustodyNotForAudience),
        Custody::NeedsConsent => ReceiptDue::Wait(Pending::NeedsConsent),
    }
}

/// What a host states of a held file row for [`pull_owed`]. The kernel decides none of them: the size is the row's `size`; the allow list is the
/// owner's (`consent:replication`, `cohorts`, CC 6.1.5.3); the budget is a resource of the host.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PullFacts {
    /// The file's whole size, the row's `size` member.
    pub size: u64,
    /// The node holds the bytes whole and they verify.
    pub whole: bool,
    /// The row's cohort is on the node's allow list (CC 6.1.5.3: a node a cohort is denied on pulls nothing for it).
    pub allowed: bool,
    /// The pull is within the node's own budget (CC 6.1.5.3: "within its own budget").
    pub within_budget: bool,
}

/// Why no pull is owed: a final no.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum NotOwed {
    /// A small file has no blob: its bytes are in its row (the text's token).
    BytesInRow,
    /// The row is no row for the node, with the route's word.
    Route(&'static str),
    /// The row's cohort is not on the node's allow list.
    NotInAllowList,
    /// The bytes are whole here.
    BytesWhole,
    /// The node dropped the bytes on purpose: its own `none` after its own `here` ([`held_none`]).
    DroppedByNone,
}

impl NotOwed {
    /// The answer's word in the model and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            NotOwed::BytesInRow => "bytes_in_row",
            NotOwed::Route(w) => w,
            NotOwed::NotInAllowList => "not_in_allow_list",
            NotOwed::BytesWhole => "bytes_whole",
            NotOwed::DroppedByNone => "dropped_by_none",
        }
    }
}

/// What a pull waits on: not a no.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum PullWait<I> {
    /// A row not held yet: ask again when it lands.
    Row(I),
    /// The node is over its budget: ask again when the host's budget allows.
    OverBudget,
}

/// The answer of [`pull_owed`].
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Owed<I> {
    /// The node owes the pull of the bytes.
    Owed,
    /// Not yet decided: a wait, never a no.
    Wait(PullWait<I>),
    /// No pull is owed: a final no.
    Not(NotOwed),
}

/// WHETHER THIS NODE STILL OWES A PULL FOR HELD FILE ROW `b` (CC 3.1.3.3, CC 6.1.5.3: "every audience node holds the item, within its own
/// budget"). In order: a small file is in its row ([`NotOwed::BytesInRow`]); the row stands for the node ([`copy::route`], `Party::Me`: a row
/// not held is a wait, a row withdrawn, taken down, lapsed or of another audience a no); the cohort is on the allow list; the bytes are not
/// whole; the node has not dropped them by its own `none` ([`held_none`]); the budget (a wait, never a no). `blob.py`'s `pull_owed`.
pub fn pull_owed<R, C>(
    b: &R,
    custody: &[&C],
    holders: &BTreeSet<R::Key>,
    facts: &PullFacts,
    rd: &Readings<'_, R>,
) -> Owed<R::Id>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    if is_small(facts.size) && b.carries_bytes() {
        return Owed::Not(NotOwed::BytesInRow);
    }
    match standing(b, rd) {
        Standing::Park(x) => return Owed::Wait(PullWait::Row(x)),
        Standing::No(w) => return Owed::Not(NotOwed::Route(w)),
        Standing::Hold => {}
    }
    if !facts.allowed {
        return Owed::Not(NotOwed::NotInAllowList);
    }
    if facts.whole {
        return Owed::Not(NotOwed::BytesWhole);
    }
    if held_none(custody, b.digest(), holders, b.scope(), b.room()).is_some() {
        return Owed::Not(NotOwed::DroppedByNone);
    }
    if !facts.within_budget {
        return Owed::Wait(PullWait::OverBudget);
    }
    Owed::Owed
}

/// THE HELD FILE ROWS THIS NODE STILL OWES A PULL FOR: the ids of the rows [`pull_owed`] answers [`Owed::Owed`], ascending. `rows` are the held
/// file rows with the host's facts of each. Rows that wait are not listed: ask again when they land.
pub fn pulls_owed<'a, R, C>(
    rows: &[(&'a R, PullFacts)],
    custody: &[&C],
    holders: &BTreeSet<R::Key>,
    rd: &Readings<'_, R>,
) -> Vec<&'a R::Id>
where
    R: FileRow,
    C: CustodyRow<Id = R::Id, Key = R::Key, Digest = R::Digest>,
{
    let mut out: Vec<&'a R::Id> = rows
        .iter()
        .filter(|(b, f)| pull_owed(*b, custody, holders, f, rd) == Owed::Owed)
        .map(|(b, _)| b.id())
        .collect();
    out.sort();
    out
}
