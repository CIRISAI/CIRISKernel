//! **manifest**: does this manifest row stand (kernel 0.9.0; CC 3.1.2.1 "Build manifests", CC 4.2.1, CC 4.5.5,
//! CC 2.7.7, CC 2.4.1.1; rules page `models/causal_kernel/MANIFEST_STANDING.md`; reference
//! `models/causal_kernel/manifest.py`, `judge`).
//!
//! One reader, one manifest row `m`, the rows the reader holds. [`stands`] answers one of three things:
//!
//! * [`Verdict::Stands`]: every line below holds. [`Answer::blob_checked`] says whether the descriptor check was
//!   made: a build or tree row stands without its blob, and no host reads that as bytes verified.
//! * [`Verdict::Refused`]: a row the reader holds is the wrong one (P3:159). The token is a line of the verdict
//!   table; the row is `m` or, for a build that composes, the cited row that failed (P3:198).
//! * [`Verdict::Waits`]: nothing held is wrong and something needed is not held, or not yet counted.
//!
//! A wait is never a pass and never a refusal. The answer is a function of the held set: no arrival order, no clock,
//! no bytes. The crate decodes nothing: the facts that need bytes are the caller's ([`Blob`]), and so is every
//! answer another module already gives (a grant's count, an acceptance's owner, whether a withdrawal stands,
//! whether a head descends from a bundle): they come in through [`View`], never recomputed here.
//!
//! # The lines, in the order they are named (the first that fails is named)
//!
//! * **Blob** (section 6; before the rows' own lines): the digest or length does not match, the blob fails its own
//!   format (the codec's token passes through), project, version or target do not match. The first failure is named
//!   in that order. A blob not held: an approval waits on it, a build or tree row stands with `blob_checked` false.
//!   A blob held but not compared is the same as not held.
//! * **4.1 the row's own slot**: withdrawn (a standing withdrawal of `m`, CC 2.4); superseded (a `supersedes` of
//!   `m` by the same signer, from any slot; another signer's concludes nothing); equivocation (another held row of
//!   the slot, not withdrawn, that differs in its descriptor, where neither supersedes the other, directly or
//!   through held rows; an approval's slot is the signer, the blob's project and version, and the family's target,
//!   and it waits until both blobs are held). These three refuse even while the grant waits.
//! * **3 the grant judged**: the grant is the one `m`'s own `stands_on` acceptance names. No `stands_on`, or a held
//!   row that is no acceptance: `build_row_stands_on_nothing`. Not held: a wait on it. No other grant of the signer
//!   is tried.
//! * **4.2 the grant**: 4 grantee is the signer; 5 in role (a grant with `projects` whose scope token is neither
//!   `infra:attest` nor below it is out of role); 6 a scope token covers the family token ([`crate::seat::covers`],
//!   the directional rule of CC 4.5.5); 7 the project is listed (an approval's is the blob's); 8 the grant is not
//!   withdrawn, or `m` has a clean receipt; 9 the count: short or no voice, or not resolved at the reader's heads, is
//!   a wait.
//! * **4.3 the head**: descent from any one bundle the grant names is enough; a head not held or a count not met
//!   waits.
//! * **4.4 the owner's answer**: 12 contested, 13 declined (a decline by any other key is no decline), 14 the
//!   acceptance's shape and withdrawal, 15 `owner_of`, 16 a re-binding of the acceptance's binding with no receipt.
//! * **4.5 builds that compose**: each cited manifest row is judged the same way under its own signer's grant; a
//!   cited row not held waits; one that fails names that row and that line.
//!
//! # Refuse and wait together (section 5)
//!
//! A refusal decided from held rows is given even where another part waits. Among refusals, the order above. With no
//! refusal, every wait is listed. A part the caller bounds ([`Part`], `complete` false) waits and never turns into
//! stands or refused; the two lines that read an absence of receipts (8 and 16) wait under a bounded receipts part.
//!
//! # [`Answer::signer_granted`]
//!
//! Lines 4 to 9 of 4.2 for the grant section 3 reaches, whatever the verdict: [`Granted::Yes`] where they all hold,
//! [`Granted::No`] where section 3 refuses or one of lines 4 to 8 fails, [`Granted::Waits`] otherwise. It does not
//! depend on the slot, on cited rows, or on the blob (but for an approval's project, which is the blob's).
//!
//! Not read: lapse (P3:112; CC 2.4.1.1), which is about time, and the boot statement and `attestation:*` rows.

use crate::root::{Identity, Reader, Root, RootBundle, RootGrant, WithdrawalCount};
use crate::seat::covers;
use crate::withdraws::Parties;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::format;
use alloc::string::String;
use alloc::vec::Vec;
use core::cell::RefCell;
use core::fmt::Debug;

/// The four kinds of manifest row, by family.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// A build manifest, `provenance:build_manifest:{target}`.
    Build,
    /// A file-tree manifest, `provenance:file_manifest:{target}`.
    Tree,
    /// An approval, `agent_files:build:{target}`.
    Approval,
    /// An installer, `agent_files:installer:{platform}` (CC 3.1.2.1 "An installer"; kernel 0.11.0): its payload, its standing and its verdicts are the
    /// approval's. The blob it cites lists exactly one file ([`Blob::Held::files`]); its `evidence_refs` are two different digests, the tree blob's
    /// first and the installer's own; it cites at least one manifest row.
    Installer,
}

impl Kind {
    /// The family token the grant's scope must cover, under `infra:attest:`.
    pub fn family(self) -> &'static str {
        match self {
            Kind::Build => "provenance:build_manifest",
            Kind::Tree => "provenance:file_manifest",
            Kind::Approval => "agent_files:build",
            Kind::Installer => "agent_files:installer",
        }
    }
}

/// A part of what the caller presents (section 2). A caller that bounds one says so, and the answer waits on it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Part {
    /// Every held row of the slot.
    Slot,
    /// Every held `withdraws` and `supersedes` naming a row of the slot.
    Withdrawals,
    /// The grants whose `sub` is the signer, with every voice, withdrawal and bundle.
    Grants,
    /// Every acceptance and decline answering those grants, and every withdrawal of one.
    Answers,
    /// The owner-bindings of the signer's key and their re-bindings.
    Bindings,
    /// The receipts of `m` (CC 2.4.1.1).
    Receipts,
}

impl Part {
    /// Every part.
    pub const ALL: [Part; 6] =
        [Part::Slot, Part::Withdrawals, Part::Grants, Part::Answers, Part::Bindings, Part::Receipts];
    fn bound(self) -> WaitPart {
        match self {
            Part::Slot => WaitPart::BoundSlot,
            Part::Withdrawals => WaitPart::BoundWithdrawals,
            Part::Grants => WaitPart::BoundGrants,
            Part::Answers => WaitPart::BoundAnswers,
            Part::Bindings => WaitPart::BoundBindings,
            Part::Receipts => WaitPart::BoundReceipts,
        }
    }
}

/// What an answer waits on. The variants are declared in the order of their [`as_str`](WaitPart::as_str) words, so
/// that the derived order is the order of the words.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum WaitPart {
    /// The acceptance `m` stands on is not held.
    Acceptance,
    /// The owner-binding an acceptance cites is not held.
    Binding,
    /// An approval's blob (or a peer approval's) is not held, or held and not compared.
    Blob,
    /// The answers part is bounded.
    BoundAnswers,
    /// The bindings part is bounded.
    BoundBindings,
    /// The grants part is bounded.
    BoundGrants,
    /// The receipts part is bounded.
    BoundReceipts,
    /// The slot part is bounded.
    BoundSlot,
    /// The withdrawals part is bounded.
    BoundWithdrawals,
    /// A cited row is not held, or waits, or is met again on the walk.
    Cited,
    /// The grant the acceptance names is not held.
    Grant,
    /// The grant's count is short, or it has no voice yet.
    GrantCount,
    /// The grant does not resolve at the reader's heads (its voices or its scope are not in force).
    GrantResolve,
    /// A held withdrawal of the grant waits: its head is not held, or its count is not met.
    GrantWithdrawal,
    /// The row's head is not held, or its count is not met.
    Head,
    /// A causal past cannot tell until this row is held (the receipt-aware ends of lines 8 and 16).
    Past,
    /// The row asked about is not held.
    Row,
    /// A held withdrawal of the row cannot yet be decided.
    Withdrawal,
}

impl WaitPart {
    /// The word of the wait.
    pub fn as_str(self) -> &'static str {
        match self {
            WaitPart::Acceptance => "acceptance",
            WaitPart::Binding => "binding",
            WaitPart::Blob => "blob",
            WaitPart::BoundAnswers => "bound:answers",
            WaitPart::BoundBindings => "bound:bindings",
            WaitPart::BoundGrants => "bound:grants",
            WaitPart::BoundReceipts => "bound:receipts",
            WaitPart::BoundSlot => "bound:slot",
            WaitPart::BoundWithdrawals => "bound:withdrawals",
            WaitPart::Cited => "cited",
            WaitPart::Grant => "grant",
            WaitPart::GrantCount => "grant_count",
            WaitPart::GrantResolve => "grant_resolve",
            WaitPart::GrantWithdrawal => "grant_withdrawal",
            WaitPart::Head => "head",
            WaitPart::Past => "past",
            WaitPart::Row => "row",
            WaitPart::Withdrawal => "withdrawal",
        }
    }
}

/// One wait: the part and the id it names (the row, grant, acceptance or head that is missing or not counted).
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Waiting<I> {
    /// What kind of wait.
    pub part: WaitPart,
    /// The id it names.
    pub id: I,
}

/// A refusal's token: a line of the verdict table, or the codec's own token for a blob that fails its format.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Token {
    /// A standing withdrawal of the row is held.
    Withdrawn,
    /// A `supersedes` of the row by the same signer is held.
    Superseded,
    /// Another row of the slot differs and neither supersedes the other.
    Equivocation,
    /// The row names no acceptance to stand on.
    StandsOnNothing,
    /// The grant's `sub` is not the row's signer.
    OtherGrantee,
    /// The grant carries `projects` and a scope token outside `infra:attest`.
    OutOfRole,
    /// No scope token of the grant covers the row's family.
    ScopeNotGranted,
    /// The grant does not list the row's project.
    ProjectNotGranted,
    /// A counted withdrawal of the grant is held and the row has no clean receipt.
    GrantWithdrawn,
    /// The row's head descends from no bundle the grant names.
    OtherHead,
    /// The owner's acceptance and decline both stand.
    Contested,
    /// The owner's decline stands.
    Declined,
    /// The acceptance answers another grant. Never produced by [`stands`]: the grant judged is the one the acceptance
    /// answers (section 3).
    AcceptanceOtherGrant,
    /// The acceptance's `sub` is another key.
    AcceptanceOtherGrantee,
    /// The acceptance is signed by the grantee.
    AcceptanceByGrantee,
    /// The acceptance is not signed by the owner.
    AcceptanceNotByOwner,
    /// The acceptance is placed at another scope.
    AcceptanceOtherScope,
    /// A standing withdrawal of the acceptance is held.
    AcceptanceWithdrawn,
    /// The acceptance rests on no owner-binding of the grantee, or on one that is ended.
    AcceptanceOtherBinding,
    /// The binding the acceptance rests on is of another key.
    OwnerBindingOtherKey,
    /// The grantee has no owner.
    GranteeHasNoOwner,
    /// The row's descriptor disagrees with its blob.
    DescriptorMismatch,
    /// The row's payload is invalid at the door: an installer that cites no manifest row (`edition2_payload_invalid`).
    PayloadInvalid,
    /// The installer's blob lists no file (`file_manifest_empty_files`; normally it arrives as the codec's token).
    EmptyFiles,
    /// The blob fails its own format: the codec's token, passed through.
    Codec(&'static str),
}

impl Token {
    /// The token's word (the verdict table's, exactly).
    pub fn as_str(self) -> &'static str {
        match self {
            Token::Withdrawn => "build_manifest_withdrawn",
            Token::Superseded => "build_manifest_superseded",
            Token::Equivocation => "build_manifest_equivocation",
            Token::StandsOnNothing => "build_row_stands_on_nothing",
            Token::OtherGrantee => "grant_other_grantee",
            Token::OutOfRole => "pipeline_grant_out_of_role",
            Token::ScopeNotGranted => "build_manifest_scope_not_granted",
            Token::ProjectNotGranted => "build_manifest_project_not_granted",
            Token::GrantWithdrawn => "grant_withdrawn",
            Token::OtherHead => "build_row_other_head",
            Token::Contested => "grant_contested",
            Token::Declined => "grant_declined",
            Token::AcceptanceOtherGrant => "acceptance_other_grant",
            Token::AcceptanceOtherGrantee => "acceptance_other_grantee",
            Token::AcceptanceByGrantee => "acceptance_by_grantee",
            Token::AcceptanceNotByOwner => "acceptance_not_by_owner",
            Token::AcceptanceOtherScope => "acceptance_other_scope",
            Token::AcceptanceWithdrawn => "acceptance_withdrawn",
            Token::AcceptanceOtherBinding => "acceptance_other_binding",
            Token::OwnerBindingOtherKey => "owner_binding_other_key",
            Token::GranteeHasNoOwner => "grantee_has_no_owner",
            Token::DescriptorMismatch => "build_manifest_descriptor_mismatch",
            Token::PayloadInvalid => "edition2_payload_invalid",
            Token::EmptyFiles => "file_manifest_empty_files",
            Token::Codec(t) => t,
        }
    }
}

/// A grant's count at the reader (`Root::grant_in_force` and its reasons), taken as given.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Count {
    /// A strict majority of the holders in force at the reader's heads.
    Met,
    /// Short of a strict majority.
    Short,
    /// No voice yet.
    NoVoice,
    /// The voices are not in force at this reader.
    VoicesNotInForce,
    /// The scope is not in force at this reader.
    ScopeNotInForce,
    /// The grant does not resolve at this reader for a reason that names a bundle: a bundle the grant names is not
    /// held, or is no bundle of the lineage (`grant_bundle_void`); the reader's anchor is not held
    /// (`genesis_bundle_not_anchored`); the bundles it names are not an antichain (`grant_bundles_not_antichain`).
    /// Not counted at this reader: a wait.
    BundleNotHeld,
}

/// A grant's count at the reader, from [`Root::grant_in_force`](crate::root::Root::grant_in_force)'s answer. `None`:
/// the grant is not held (`grant_unknown`), so the answer waits on the grant. `Ok(())` is [`Count::Met`]; each
/// refusal is its own value: `grant_count_short` is [`Count::Short`] (the count cannot tell a short count from none
/// yet), `grant_voices_not_in_force`, `grant_scope_not_in_force`; `grant_bundle_void`,
/// `genesis_bundle_not_anchored` and `grant_bundles_not_antichain` are [`Count::BundleNotHeld`], the unresolved wait.
/// A reason this function does not know is read as that wait too, never as a count met. `root.py` has no twin; the
/// table is `models/causal_kernel/manifest.py` `count_of`.
pub fn count_of_why(r: Result<(), crate::root::Why>) -> Option<Count> {
    use crate::root::Why;
    match r {
        Ok(()) => Some(Count::Met),
        Err(Why::GrantUnknown) => None,
        Err(Why::GrantCountShort) => Some(Count::Short),
        Err(Why::GrantVoicesNotInForce) => Some(Count::VoicesNotInForce),
        Err(Why::GrantScopeNotInForce) => Some(Count::ScopeNotInForce),
        Err(Why::GenesisBundleNotAnchored) | Err(Why::GrantBundleVoid) => Some(Count::BundleNotHeld),
        // no verdict line: bundles a grant names that are not an antichain (an ancestor of a named bundle is no tip,
        // CC 2.6.1.9, CC 2.7.8) leave the grant uncounted at this reader: the unresolved wait
        Err(Why::GrantBundlesNotAntichain) => Some(Count::BundleNotHeld),
        Err(_) => Some(Count::BundleNotHeld),
    }
}

/// [`count_of_why`] over the token string a reader held: one reading, two shapes. A token that is none of the reasons is
/// read as the unresolved wait too.
#[deprecated(note = "use count_of_why: one reading, typed")]
pub fn count_of(r: Result<(), crate::root::Reason>) -> Option<Count> {
    match r {
        Ok(()) => count_of_why(Ok(())),
        Err(s) => match crate::root::Why::parse(s) {
            Some(w) => count_of_why(Err(w)),
            None => Some(Count::BundleNotHeld),
        },
    }
}

/// What the held withdrawals of a grant make of its end for one reader: [`GrantEnd::Counted`] where one counts,
/// else [`GrantEnd::Waits`] where one waits, else [`GrantEnd::None`] (a withdrawal that counts nothing here concludes
/// nothing). The twin of `manifest.py`'s `grant_end`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum GrantEnd {
    /// No held withdrawal counts or waits.
    None,
    /// A held withdrawal counts: `Grant::withdrawn`.
    Counted,
    /// One waits and none counts: `Grant::withdrawal_waits`.
    Waits,
}

/// [`GrantEnd`] of the answers of [`Root::withdrawal_counts`](crate::root::Root::withdrawal_counts) over every held
/// withdrawal of one grant.
pub fn grant_end(answers: &[crate::root::WithdrawalCount]) -> GrantEnd {
    use crate::root::WithdrawalCount as W;
    if answers.iter().any(|a| matches!(a, W::Counts)) {
        GrantEnd::Counted
    } else if answers.iter().any(|a| matches!(a, W::Waits(_))) {
        GrantEnd::Waits
    } else {
        GrantEnd::None
    }
}

/// Whether a head descends from a bundle the grant names: [`Root::descends`](crate::root::Root::descends).
pub use crate::root::Descent;

/// Whether a held withdrawal of a row stands (`withdraws::admits`, CC 2.4, rule 5 included).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Withdrawal {
    /// It stands.
    Stands,
    /// It stands under no rule: it concludes nothing.
    No,
    /// It cannot yet be decided.
    Waits,
}

/// What [`withdraws::admits`](crate::withdraws::admits) says of one held withdrawal, as the answer reads it: admitted by a
/// rule of CC 2.4.1.1 is [`Withdrawal::Stands`]; [`Refusal::NotAdmitted`](crate::withdraws::Refusal::NotAdmitted) is
/// [`Withdrawal::No`]; [`Refusal::Wait`](crate::withdraws::Refusal::Wait) is [`Withdrawal::Waits`];
/// [`Refusal::Kept`](crate::withdraws::Refusal::Kept) ("only a rule the kept list bars would admit it") is
/// [`Withdrawal::No`]: none of the three manifest families is kept (`provenance:build_manifest:{target}`,
/// `provenance:file_manifest:{target}`, `agent_files:{kind}:{platform_or_target}` are `WithdrawCell::May`;
/// `tests/manifest.rs` asserts it), so `Kept` cannot arise for a manifest row, and a withdrawal of a reply
/// (`membership:acceptance`, `membership:decline`) is read as `No` where it is barred. The twin of `manifest.py`
/// `withdrawal_of`.
pub fn withdrawal_of<I>(r: &Result<crate::withdraws::Admitted<I>, crate::withdraws::Refusal<I>>) -> Withdrawal {
    use crate::withdraws::Refusal;
    match r {
        Ok(_) => Withdrawal::Stands,
        Err(Refusal::NotAdmitted) | Err(Refusal::Kept) => Withdrawal::No,
        Err(Refusal::Wait(_)) => Withdrawal::Waits,
    }
}

/// What the caller says of a row's blob (section 6): raw facts, never a verdict. The crate decodes nothing and hashes
/// nothing; it compares what the caller read with what the row states ([`ManifestRow::manifest_size`],
/// [`ManifestRow::manifest_hash`], [`ManifestRow::evidence_refs`], the row's project, version and target).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Blob {
    /// The blob is not held.
    NotHeld,
    /// The blob is held and the host did not read it (no length, no digest, no decode): the descriptor check is not made
    /// (`blob_checked` false); an approval waits on it.
    Unread,
    /// The blob is held and the host read it.
    Held {
        /// Its length in bytes. A build or tree row's `manifest_size` must equal it (P3:85: a fetcher checks size before
        /// hashing). An approval's row carries no length: it is not compared.
        len: u64,
        /// Its digest. A build or tree row's `manifest_hash` must equal it; an approval's must be among its
        /// `evidence_refs` (P3:196).
        digest: Vec<u8>,
        /// The codec's token where the blob fails its own format (P3:91-104), else none; passed through.
        codec: Option<&'static str>,
        /// The blob's project: a build or tree row's own must equal it (P3:114); an approval's project is the blob's.
        project: Option<String>,
        /// The blob's version (likewise).
        version: Option<String>,
        /// The blob's target: it must equal the target of the row's family (P3:114, P3:196).
        target: Option<String>,
        /// How many files the blob lists. Read for an INSTALLER only: exactly one; 0 is `file_manifest_empty_files`, several is
        /// `build_manifest_descriptor_mismatch`, and `None` (not read) is as a blob not read (the row waits), unless `codec` states a fault. The other kinds do not read it.
        files: Option<u64>,
        /// The SHA-256 the blob's one entry states for the file (read for an installer only). `None` where the blob lists exactly one: not read, the row
        /// waits as for a blob not read. Where it lists none or several there is no such digest: leave `None`, the row is refused by its count.
        /// An installer whose second `evidence_refs` digest equals it is the whole file; a different one is a chunk manifest's digest ([`installer_form`]).
        file_digest: Option<Vec<u8>>,
    },
}

/// What of an acceptance's shape is a fact of its row, taken as given: [`replies`] computes whether its `sub` is the
/// grantee, and its placement (`acceptance_other_scope`) is the caller's (CC 3.1.2.1: placement is the producer's duty
/// and audience's reading). `acceptance_other_grant` is not a value: the grant judged is the one the acceptance
/// answers (section 3), so it cannot arise. The acceptance signed by the grantee, and the one not signed by the owner,
/// come from [`OwnerOf`] (`standing::owner_of`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Shape {
    /// Well formed for this grant.
    Ok,
    /// Its `sub` is another key than the grantee.
    OtherGrantee,
    /// Placed at another scope than `federation`.
    OtherScope,
}

/// `standing::owner_of` for an acceptance (with `standing::answers`' two owners and the identity of a person's key), taken
/// as given: [`owner_of_from`] and [`owner_of_identity`] give it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum OwnerOf {
    /// The acceptance rests on the grantee's owner-binding.
    Ok,
    /// The grantee's own key signed it (`acceptance_by_grantee`).
    ByGrantee,
    /// It cites no owner-binding, or two, or a row that is no binding, or the binding is ended.
    OtherBinding,
    /// The binding it cites names no key, or another key than the grantee's.
    OtherKey,
    /// Its signer is not the owner the cited binding names (`acceptance_not_by_owner`).
    NotByOwner,
    /// The grantee has no owner: two live owners, or a person's key (`grantee_has_no_owner`).
    NoOwner,
    /// A cited binding is not held.
    BindingNotHeld,
}

impl OwnerOf {
    /// The word the model and the fixtures use.
    pub fn as_str(self) -> &'static str {
        match self {
            OwnerOf::Ok => "ok",
            OwnerOf::ByGrantee => "acceptance_by_grantee",
            OwnerOf::OtherBinding => "acceptance_other_binding",
            OwnerOf::OtherKey => "owner_binding_other_key",
            OwnerOf::NotByOwner => "acceptance_not_by_owner",
            OwnerOf::NoOwner => "grantee_has_no_owner",
            OwnerOf::BindingNotHeld => "binding_not_held",
        }
    }
}

/// [`OwnerOf`] from `standing::answers`' answer for the manifest row taken as an act: it stands on an acceptance whose
/// owner is read (`Ok`); the acceptance is signed by the grantee, cites no binding, a binding of another key, or one
/// ended, or is not signed by the binding's owner; the node has two live owners (`NoOwner`); or a row is not held
/// (`BindingNotHeld`). `Err` is a reason that is no answer about the owner but about what the row stands on
/// (`no_acceptance`, `names_binding`, `not_an_acceptance`, `not_the_grantee`, the deputy reasons): `build_row_stands_on_nothing`
/// and the lines before. `models/causal_kernel/manifest.py` `owner_of_value`.
pub fn owner_of_from<I, K>(a: &crate::standing::Answer<I, K>) -> Result<OwnerOf, crate::standing::Nobody> {
    use crate::standing::{Answer as A, Nobody as N};
    match a {
        A::Stands(_) => Ok(OwnerOf::Ok),
        A::Undecided(_) => Ok(OwnerOf::BindingNotHeld),
        A::Nobody(N::AcceptanceByGrantee) => Ok(OwnerOf::ByGrantee),
        A::Nobody(N::AcceptanceOtherBinding) => Ok(OwnerOf::OtherBinding),
        A::Nobody(N::OwnerBindingOtherKey) => Ok(OwnerOf::OtherKey),
        A::Nobody(N::AcceptanceNotByOwner) => Ok(OwnerOf::NotByOwner),
        A::Nobody(N::TwoOwners) => Ok(OwnerOf::NoOwner),
        A::Nobody(n) => Err(*n),
    }
}

/// [`OwnerOf::NoOwner`] where the grantee's key is a person's (identity type `user` and not `node`: no owner-binding
/// binds it, "A pipeline with no owner has no acceptance, and its grant confers nothing", CC 3.1.2.1), else
/// [`OwnerOf::Ok`] (no answer yet about its acceptance). `manifest.py` `owner_of_identity`.
pub fn owner_of_identity(id: &crate::root::Identity) -> OwnerOf {
    if id.user && !id.node {
        OwnerOf::NoOwner
    } else {
        OwnerOf::Ok
    }
}

/// A held reply of an owner (a decline of a grant, or the acceptance's own signer and sub) with every held withdrawal of
/// it as `withdraws::admits` gives it.
#[derive(Clone, Debug)]
pub struct Reply<K> {
    /// The key that signed it.
    pub signer: K,
    /// One entry per held `withdraws` of it.
    pub withdrawals: Vec<Withdrawal>,
}

/// The reply facts of lines 12 to 14, from [`replies`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Replies {
    /// The acceptance's `sub` is not the grantee (`acceptance_other_grantee`, P3:151).
    pub other_grantee: bool,
    /// A withdrawal of the acceptance stands (`acceptance_withdrawn`, P3:152).
    pub withdrawn: bool,
    /// No withdrawal of the acceptance stands and one waits.
    pub withdrawal_waits: bool,
    /// Per held decline of the grant, in the order given.
    pub declines: Vec<Decline>,
}

/// The reply facts of lines 12 to 14 from rows (CC 3.1.3.2, CC 2.7.7 rule 6; P3:146, P3:147, P3:151, P3:152, P3:163).
/// `grantee`: the grant's grantee. `acceptance_sub` and `acceptance_withdrawals`: the acceptance's `sub` and every held
/// withdrawal of it as [`withdraws::admits`](crate::withdraws::admits) gives it (who may withdraw is its rule's, rule 1:
/// the author's own keys). `owner`: the key that owns the grantee's key by the binding the acceptance cites
/// (`standing::owner_of`'s binding, held, live, of the grantee's key): none where there is none, and then no decline is
/// by the owner. A decline by any other key is no decline (P3:163): it is given with `by_owner` false and read by
/// nothing. A reply stands where no held withdrawal of it stands and none waits; with one that waits and none that
/// stands it is neither standing nor gone. Contested and declined (an acceptance and a decline by the same owner that
/// both stand: neither counts; a withdrawal of one ends the difference) are read from these facts by [`stands`]. The
/// twin of `manifest.py` `replies`.
pub fn replies<K: PartialEq>(
    grantee: &K,
    acceptance_sub: &K,
    acceptance_withdrawals: &[Withdrawal],
    owner: Option<&K>,
    declines: &[Reply<K>],
) -> Replies {
    let stands = |ws: &[Withdrawal]| ws.contains(&Withdrawal::Stands);
    let waits = |ws: &[Withdrawal]| ws.contains(&Withdrawal::Waits) && !stands(ws);
    Replies {
        other_grantee: acceptance_sub != grantee,
        withdrawn: stands(acceptance_withdrawals),
        withdrawal_waits: waits(acceptance_withdrawals),
        declines: declines
            .iter()
            .map(|d| Decline {
                by_owner: owner.is_some_and(|o| *o == d.signer),
                stands: !stands(&d.withdrawals) && !d.withdrawals.contains(&Withdrawal::Waits),
                waits: waits(&d.withdrawals),
            })
            .collect(),
    }
}

/// Lines 8 and 16 of a manifest row, by the conferral-end rules: [`ends`].
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RowEnds<I> {
    /// The row is not made under the grant: a counted end of the grant has the row's own head behind it, or the row names it,
    /// or the only receipt of the row is not clean (line 8).
    pub grant_withdrawn: bool,
    /// The same of the owner's binding: it was re-bound, and the row is in force for nobody unless the owner receipted it
    /// cleanly (line 16).
    pub rebound: bool,
    /// The row the past cannot tell without: the facts above are not yet known.
    pub waits_on: Option<I>,
}

/// Lines 8 and 16 from rows, by the conferral-end rules E1 to E8 (CC 2.4.1.1, P3:110, P3:161: "a manifest's row counts at
/// its own head and is in force only under a clean receipt of it"; CC ruled 2026-12-22 that this is the text's reading of
/// "clean": a receipt that has the end in its past is not clean; a row signed after the end is not made under the grant; an
/// end from an older head than one in its own past concludes nothing, so the row stands). The manifest row is an act
/// ([`crate::standing::Kind::Act`], `head` its `refs.head`, `on` the acceptance it stands on); the grant's counted
/// withdrawals are [`crate::standing::Kind::GrantEnd`] rows presented with the rows they name, so that E1 is applied here (by
/// `standing::answers`, through `conferral::answers`) and not by [`Root::withdrawal_counts`](crate::root::Root::withdrawal_counts),
/// which only counts; receipts are [`crate::standing::Kind::Receipt`]. The grant is ended for the row where the rule under
/// the grant is `NamesEnd`, `LaterHead`, `OneSay` or `Forward`; the binding likewise under its own record (a re-binding is
/// its end, only its owner receipts). A row that stands on nothing is answered by other lines (`(false, false)`); a row
/// the past cannot place says which row it waits on. Where several ends are held any one of them ends the row.
/// The twin of `check_manifest_ends.py` `ends_model`.
pub fn ends<R: crate::standing::StandingRow, P: crate::conferral::Past<R::Id>>(
    rows: &[&R],
    act: &R::Id,
    grant: &crate::conferral::Standing<'_, R::Id, R::Key>,
    past: &P,
) -> Result<RowEnds<R::Id>, crate::conferral::Refused<R::Id>> {
    let got = crate::standing::answers(rows, grant, past)?;
    Ok(ends_of(&got, act))
}

/// [`ends`] from the answers `standing::answers` already gave for every act.
pub fn ends_of<I: Ord + Clone, K>(got: &crate::standing::Answers<I, K>, act: &I) -> RowEnds<I> {
    use crate::conferral::Rule;
    use crate::standing::Answer as Got;
    let ended = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::OneSay | Rule::Forward);
    match got.get(act) {
        Some(Got::Stands(s)) => {
            RowEnds { grant_withdrawn: ended(s.grant.rule), rebound: ended(s.under.rule), waits_on: None }
        }
        Some(Got::Undecided(i)) => RowEnds { grant_withdrawn: false, rebound: false, waits_on: Some(i.clone()) },
        _ => RowEnds { grant_withdrawn: false, rebound: false, waits_on: None },
    }
}

/// A held acceptance of a grant.
#[derive(Clone, Debug)]
pub struct Acceptance<I> {
    /// The grant it answers.
    pub answers: I,
    /// Its shape.
    pub shape: Shape,
    /// Its owner.
    pub owner_of: OwnerOf,
    /// A standing withdrawal of it is held.
    pub withdrawn: bool,
    /// A re-binding of its binding is held.
    pub rebound: bool,
    /// No withdrawal of it stands and one waits (`withdraws::admits` cannot yet tell): a wait.
    pub withdrawal_waits: bool,
}

/// A held decline of a grant.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Decline {
    /// Signed by the grantee's owner (a decline by any other key is no decline, P3:163).
    pub by_owner: bool,
    /// No standing withdrawal of it is held and none waits.
    pub stands: bool,
    /// No withdrawal of it stands and one waits: neither standing nor gone, a wait.
    pub waits: bool,
}

/// A held grant whose `sub` is the signer.
#[derive(Clone, Debug)]
pub struct Grant<I, K> {
    /// The grantee.
    pub sub: K,
    /// Its scope tokens.
    pub scope: Vec<String>,
    /// The projects it lists, if it carries `projects`.
    pub projects: Option<Vec<String>>,
    /// The bundles it names.
    pub bundles: Vec<I>,
    /// A counted withdrawal of the grant is held ([`Root::withdrawal_counts`](crate::root::Root::withdrawal_counts)
    /// is `Counts` for one).
    pub withdrawn: bool,
    /// A held withdrawal of the grant waits (`Waits`: its head is not held or its count is not met, or the reader's
    /// anchor is not held): the grant's answer stands as it was, with a wait ([`grant_end`]).
    pub withdrawal_waits: bool,
    /// Its count at the reader.
    pub count: Count,
}

/// A manifest row, as the answer reads it.
pub trait ManifestRow {
    /// The row's digest.
    type Id: Ord + Clone + Debug;
    /// A key.
    type Key: Ord + Clone + Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// Which family it is of.
    fn kind(&self) -> Kind;
    /// Its signer.
    fn signer(&self) -> &Self::Key;
    /// Its project (an approval's is its blob's: none here).
    fn project(&self) -> Option<&str>;
    /// Its version (an approval's is its blob's: none here).
    fn version(&self) -> Option<&str>;
    /// Its target (the family's).
    fn target(&self) -> &str;
    /// The bundle it names, `refs.head`.
    fn head(&self) -> Self::Id;
    /// `refs.also.stands_on`, the acceptance it stands on.
    fn stands_on(&self) -> Option<Self::Id>;
    /// `refs.also.cites`.
    fn cites(&self) -> Vec<Self::Id>;
    /// The row it supersedes, if it is a `supersedes`.
    fn supersedes(&self) -> Option<Self::Id>;
    /// Whether the two rows agree in the descriptor two rows of a slot must agree on: the build descriptor, the
    /// tree's, or an approval's cited blob.
    fn same_descriptor(&self, other: &Self) -> bool;
    /// A build or tree row's `build.manifest_size`: the blob's length in bytes (an approval's: 0, not read).
    fn manifest_size(&self) -> u64;
    /// A build or tree row's `build.manifest_hash`: the blob's digest (an approval's: empty, not read).
    fn manifest_hash(&self) -> &[u8];
    /// An approval's `evidence_refs`: the digests of the blobs it cites; the blob it cites is among them (a build or
    /// tree row's: not read).
    fn evidence_refs(&self) -> Vec<&[u8]>;
}

type Id<V> = <<V as View>::Row as ManifestRow>::Id;
type Key<V> = <<V as View>::Row as ManifestRow>::Key;

/// The held set and the facts the answer takes as given (section 2).
pub trait View: Sized {
    /// The row type.
    type Row: ManifestRow;
    /// A held manifest row.
    fn row(&self, id: &Id<Self>) -> Option<&Self::Row>;
    /// Every held manifest row that may share `m`'s slot (the same signer and family at least; the answer filters
    /// signer, kind, target, project and version itself). No cap.
    fn slot_rows(&self, m: &Self::Row) -> Vec<&Self::Row>;
    /// Every held manifest row whose `supersedes` names `id`, from any slot.
    fn superseders(&self, id: &Id<Self>) -> Vec<&Self::Row>;
    /// Whether `id` is a held row that is no manifest row.
    fn held_other(&self, id: &Id<Self>) -> bool;
    /// Whether the caller presents the whole of a part.
    fn complete(&self, part: Part) -> bool;
    /// One entry per held `withdraws` of the row.
    fn withdrawals(&self, id: &Id<Self>) -> Vec<Withdrawal>;
    /// The caller's facts of the row's blob.
    fn blob(&self, id: &Id<Self>) -> Blob;
    /// A held acceptance.
    /// The acceptance `aid` as the row `m` stands on it: its owner is read with `m` as the act ([`owner_of_from`]).
    fn acceptance(&self, m: &Id<Self>, aid: &Id<Self>) -> Option<Acceptance<Id<Self>>>;
    /// A held grant as the row `m` is under it: whether a counted end of it ends `m` ([`ends`]) is `m`'s.
    fn grant(&self, m: &Id<Self>, gid: &Id<Self>) -> Option<Grant<Id<Self>, Key<Self>>>;
    /// Every held decline of the grant, as the row `m` reads the owner.
    fn declines(&self, m: &Id<Self>, grant: &Id<Self>) -> Vec<Decline>;
    /// The rows the facts above could not be told without (a causal past that cannot tell until a row is held): a wait
    /// on each (`WaitPart::Past`). Default: none.
    fn waits_on(&self, _m: &Id<Self>) -> Vec<Id<Self>> {
        Vec::new()
    }
    /// Whether `head` descends from `bundle`.
    fn descent(&self, head: &Id<Self>, bundle: &Id<Self>) -> Descent;
}

/// What the answer says about the signer's grant.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Granted {
    /// Lines 4 to 9 of 4.2 all hold for the grant reached.
    Yes,
    /// Section 3 refuses, or one of lines 4 to 8 fails.
    No,
    /// Neither: something needed is not held or not yet counted.
    Waits,
}

/// The verdict.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Verdict<I> {
    /// Every line holds.
    Stands,
    /// A held row is the wrong one.
    Refused {
        /// The row that failed: the row asked about, or a cited row.
        row: I,
        /// The line.
        token: Token,
        /// For equivocation, the lowest id of the rows it differs from; for superseded, the lowest id of the
        /// superseding rows (of the row in `row`).
        other: Option<I>,
    },
    /// Nothing held is wrong; these are needed. Sorted.
    Waits(Vec<Waiting<I>>),
}

/// The answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Answer<I> {
    /// Stands, refused or waits.
    pub verdict: Verdict<I>,
    /// The caller said the blob is held and compared (for a row that composes, every cited row's too).
    pub blob_checked: bool,
    /// The signer's grant, as lines 4 to 9 read it, whatever the verdict.
    pub signer_granted: Granted,
    /// The grant judged, where section 3 reaches one.
    pub grant: Option<I>,
    /// The acceptance judged, where section 3 reaches one.
    pub acceptance: Option<I>,
    /// The row this row supersedes, if it is a `supersedes`.
    pub supersedes: Option<I>,
}

// ranks: the line numbers of the page, times ten, with the stands_on line between 3 and 4
const BLOB: u8 = 0;
const WITHDRAWN: u8 = 10;
const SUPERSEDED: u8 = 20;
const EQUIVOCATION: u8 = 30;
const NOTHING: u8 = 35;
const GRANTEE: u8 = 40;
const ROLE: u8 = 50;
const SCOPE: u8 = 60;
const PROJECT: u8 = 70;
const GRANT_WITHDRAWN: u8 = 80;
const HEAD: u8 = 100;
const CONTESTED: u8 = 120;
const DECLINED: u8 = 130;
const ANSWER: u8 = 140;
const OWNER: u8 = 150;
const REBOUND: u8 = 160;
const CITED: u8 = 170;

struct Found<I> {
    rank: u8,
    row: I,
    token: Token,
    other: Option<I>,
}

struct Walk<I> {
    refs: Vec<Found<I>>,
    waits: BTreeSet<Waiting<I>>,
}

impl<I: Ord + Clone> Walk<I> {
    fn refuse(&mut self, rank: u8, row: &I, token: Token, other: Option<I>) {
        self.refs.push(Found { rank, row: row.clone(), token, other });
    }
    fn wait(&mut self, part: WaitPart, id: &I) {
        self.waits.insert(Waiting { part, id: id.clone() });
    }
}

fn grade(sg: &mut Granted, to: Granted) {
    match to {
        Granted::No => *sg = Granted::No,
        Granted::Waits => {
            if *sg == Granted::Yes {
                *sg = Granted::Waits;
            }
        }
        Granted::Yes => {}
    }
}

/// A token is in role where it is `infra:attest` or below it (CC 4.2.1 bound 1; line 5).
fn in_role(token: &str) -> bool {
    token == "infra:attest" || token.starts_with("infra:attest:")
}

/// Whether a standing withdrawal is held, and whether one waits (4.1, line 1).
fn withdrawn<V: View>(view: &V, id: &Id<V>) -> (bool, bool) {
    let ws = view.withdrawals(id);
    (ws.contains(&Withdrawal::Stands), ws.contains(&Withdrawal::Waits))
}

/// Whether `from` supersedes `to`, directly or through held rows.
fn reaches<V: View>(view: &V, from: &Id<V>, to: &Id<V>) -> bool {
    let mut seen: Vec<Id<V>> = Vec::new();
    let mut cur = view.row(from);
    while let Some(r) = cur {
        if seen.contains(r.id()) {
            return false;
        }
        seen.push(r.id().clone());
        match r.supersedes() {
            None => return false,
            Some(n) => {
                if &n == to {
                    return true;
                }
                cur = view.row(&n);
            }
        }
    }
    false
}

/// The kinds whose project and version are their blob's, and that wait without it: an approval and an installer (the installer's payload,
/// standing and verdicts are the approval's).
fn blobbed(k: Kind) -> bool {
    matches!(k, Kind::Approval | Kind::Installer)
}

/// The blob a row is judged by: the view's, and for an installer whose file count the host did not state, a blob held and not read (it waits,
/// `blob_checked` is false, and it gives no project or version). `manifest.py`'s `_blob`.
fn blob_of<V: View>(view: &V, m: &V::Row) -> Blob {
    effective(m.kind(), view.blob(m.id()))
}

// an installer's blob that states no file count, or lists one file and states no SHA-256 of it, is read as a blob held and not read. A blob that
// lists none or several has no one entry to state, and one that fails its format (`codec`) lists nothing to count: both are refused, never a wait
fn effective(kind: Kind, blob: Blob) -> Blob {
    let unread = match &blob {
        Blob::Held { codec: Some(_), .. } => false,
        Blob::Held { files: None, .. } => true,
        Blob::Held { files: Some(1), file_digest: None, .. } => true,
        _ => false,
    };
    if unread && kind == Kind::Installer {
        Blob::Unread
    } else {
        blob
    }
}

/// What an installer's SECOND `evidence_refs` digest is (CC 3.1.2.1).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum InstallerForm {
    /// It is the SHA-256 the tree blob's one entry states: the whole file.
    Whole,
    /// It is another: a chunk manifest's digest (version 1, CC 3.1.3.4). The joined bytes' SHA-256 is then compared with the entry's at arrival
    /// ([`crate::blob::installer_arrived`], the host's fact); bytes that differ are refused and the row stands.
    ChunkManifest,
    /// The blob is not held, not read, or states no file count or no entry digest: the row waits, and nothing can be told.
    Unread,
}

/// The form of installer `m`'s second digest against the blob the host read. `manifest.py`'s `installer_form`.
pub fn installer_form<R: ManifestRow>(m: &R, blob: &Blob) -> InstallerForm {
    let er = m.evidence_refs();
    match effective(m.kind(), blob.clone()) {
        Blob::Held { file_digest: Some(d), .. } if er.len() == 2 => {
            if er[1] == d.as_slice() {
                InstallerForm::Whole
            } else {
                InstallerForm::ChunkManifest
            }
        }
        _ => InstallerForm::Unread,
    }
}

/// The project and version the row is judged under: its own, or an approval's or installer's blob's.
fn project_version<R: ManifestRow>(m: &R, blob: &Blob) -> (Option<String>, Option<String>) {
    if blobbed(m.kind()) {
        match blob {
            Blob::Held { project, version, .. } => (project.clone(), version.clone()),
            Blob::NotHeld | Blob::Unread => (None, None),
        }
    } else {
        (m.project().map(String::from), m.version().map(String::from))
    }
}

/// Section 6: the blob. The facts the caller read are compared with the row, in the text's order (P3:85 "a fetcher checks
/// size before hashing", P3:114, P3:196); the first failure is named. A build or tree row: the length, then the digest, then
/// the codec's token (passed through), then project, version and target. An approval: its digest among its
/// `evidence_refs`, then the codec's token, then the blob's target against its own (its project and version are the
/// blob's). The disagreements of a descriptor are all `build_manifest_descriptor_mismatch`.
fn blob_lines<R: ManifestRow>(m: &R, blob: &Blob, w: &mut Walk<R::Id>) {
    let mid = m.id();
    if m.kind() == Kind::Installer {
        // row-only facts, refused from the held row whatever the blob: no cites at all is the door's refusal; `evidence_refs` is a SEQUENCE of exactly
        // two different digests (the tree blob's, then the installer's own)
        if m.cites().is_empty() {
            w.refuse(BLOB, mid, Token::PayloadInvalid, None);
        }
        let er = m.evidence_refs();
        if er.len() != 2 || er[0] == er[1] {
            w.refuse(BLOB, mid, Token::PayloadInvalid, None);
        }
    }
    match blob {
        Blob::NotHeld | Blob::Unread => {
            if blobbed(m.kind()) {
                w.wait(WaitPart::Blob, mid);
            }
        }
        Blob::Held { len, digest, codec, project, version, target, files, .. } => {
            if blobbed(m.kind()) {
                let er = m.evidence_refs();
                // an installer's blob digest is the FIRST of its two; an approval's is among its refs
                let in_refs = if m.kind() == Kind::Installer {
                    er.first().is_some_and(|d| *d == digest.as_slice())
                } else {
                    er.contains(&digest.as_slice())
                };
                if !in_refs {
                    w.refuse(BLOB, mid, Token::DescriptorMismatch, None);
                } else if let Some(t) = *codec {
                    w.refuse(BLOB, mid, Token::Codec(t), None);
                } else if m.kind() == Kind::Installer && *files != Some(1) {
                    w.refuse(
                        BLOB,
                        mid,
                        if *files == Some(0) { Token::EmptyFiles } else { Token::DescriptorMismatch },
                        None,
                    );
                } else if target.as_deref() != Some(m.target()) {
                    w.refuse(BLOB, mid, Token::DescriptorMismatch, None);
                }
            } else if *len != m.manifest_size() || digest.as_slice() != m.manifest_hash() {
                w.refuse(BLOB, mid, Token::DescriptorMismatch, None);
            } else if let Some(t) = *codec {
                w.refuse(BLOB, mid, Token::Codec(t), None);
            } else if project.as_deref() != m.project()
                || version.as_deref() != m.version()
                || target.as_deref() != Some(m.target())
            {
                w.refuse(BLOB, mid, Token::DescriptorMismatch, None);
            }
        }
    }
}

/// 4.1, lines 1 to 3: withdrawn, superseded, equivocation.
fn slot_lines<V: View>(
    view: &V,
    m: &V::Row,
    blob: &Blob,
    proj: &Option<String>,
    ver: &Option<String>,
    w: &mut Walk<Id<V>>,
) {
    let mid = m.id();
    let kind = m.kind();
    // line 1
    let (wd, wdw) = withdrawn(view, mid);
    if wd {
        w.refuse(WITHDRAWN, mid, Token::Withdrawn, None);
    } else if wdw {
        w.wait(WaitPart::Withdrawal, mid);
    }
    // line 2: the same signer, from any slot; the lowest superseding id is named
    let by = view.superseders(mid).into_iter().filter(|s| s.signer() == m.signer()).map(|s| s.id().clone()).min();
    if let Some(o) = by {
        w.refuse(SUPERSEDED, mid, Token::Superseded, Some(o));
    }
    // line 3: peers in id order; the first that conflicts is named
    let mut peers = view.slot_rows(m);
    peers.sort_by(|a, b| a.id().cmp(b.id()));
    for p in peers {
        if p.id() == mid {
            continue;
        }
        if p.kind() != kind || p.signer() != m.signer() || p.target() != m.target() {
            continue;
        }
        if p.same_descriptor(m) {
            continue;
        }
        if withdrawn(view, p.id()).0 {
            continue;
        }
        if blobbed(kind) {
            // an approval's or installer's slot is the blob's project and version: both blobs must be held (CC 10)
            if matches!(blob, Blob::NotHeld | Blob::Unread) {
                continue;
            }
            match blob_of(view, p) {
                Blob::NotHeld | Blob::Unread => {
                    w.wait(WaitPart::Blob, p.id());
                    continue;
                }
                Blob::Held { project, version, .. } => {
                    if (&project, &version) != (proj, ver) {
                        continue;
                    }
                }
            }
        } else if (p.project().map(String::from), p.version().map(String::from)) != (proj.clone(), ver.clone()) {
            continue;
        }
        if reaches(view, p.id(), mid) || reaches(view, mid, p.id()) {
            continue;
        }
        w.refuse(EQUIVOCATION, mid, Token::Equivocation, Some(p.id().clone()));
        break;
    }
}

#[allow(clippy::too_many_arguments)]
/// Lines 4 to 16 for the grant and acceptance section 3 reached. Returns what `signer_granted` reads (lines 4 to 9).
fn grant_lines<V: View>(
    view: &V,
    m: &V::Row,
    proj: &Option<String>,
    gid: &Id<V>,
    g: &Grant<Id<V>, Key<V>>,
    aid: &Id<V>,
    a: &Acceptance<Id<V>>,
    w: &mut Walk<Id<V>>,
) -> Granted {
    let mid = m.id();
    let kind = m.kind();
    let mut sg = Granted::Yes;
    // 4 the grantee is the signer
    if g.sub != *m.signer() {
        w.refuse(GRANTEE, mid, Token::OtherGrantee, None);
        grade(&mut sg, Granted::No);
    }
    // 5 in role: a grant with `projects` and a token that is not infra:attest or below it
    if g.projects.is_some() && g.scope.iter().any(|t| !in_role(t)) {
        w.refuse(ROLE, mid, Token::OutOfRole, None);
        grade(&mut sg, Granted::No);
    }
    // 6 scope: a token of the grant covers the family token (the directional rule)
    let want = format!("infra:attest:{}", kind.family());
    if !g.scope.iter().any(|t| covers(t, &want)) {
        w.refuse(SCOPE, mid, Token::ScopeNotGranted, None);
        grade(&mut sg, Granted::No);
    }
    // 7 the project is listed; an approval's is the blob's, and unknown until its blob is held
    match proj {
        None => grade(&mut sg, Granted::Waits),
        Some(p) => {
            let listed = match &g.projects {
                Some(ps) => ps.iter().any(|x| x == p),
                None => false,
            };
            if !listed {
                w.refuse(PROJECT, mid, Token::ProjectNotGranted, None);
                grade(&mut sg, Granted::No);
            }
        }
    }
    // 8 a counted withdrawal of the grant ends it for m (the fact is receipt-aware: `ends`); with receipts bounded it waits
    if g.withdrawn {
        if !view.complete(Part::Receipts) {
            w.wait(WaitPart::BoundReceipts, mid);
            grade(&mut sg, Granted::Waits);
        } else {
            w.refuse(GRANT_WITHDRAWN, mid, Token::GrantWithdrawn, None);
            grade(&mut sg, Granted::No);
        }
    }
    // 8b a held withdrawal of the grant that waits (its head not held or not counted): the grant's answer stands as it
    // was, with a wait
    if g.withdrawal_waits {
        w.wait(WaitPart::GrantWithdrawal, gid);
        grade(&mut sg, Granted::Waits);
    }
    // 9 the count is a wait, never a refusal
    match g.count {
        Count::Met => {}
        Count::Short | Count::NoVoice => {
            grade(&mut sg, Granted::Waits);
            w.wait(WaitPart::GrantCount, gid);
        }
        Count::VoicesNotInForce | Count::ScopeNotInForce | Count::BundleNotHeld => {
            grade(&mut sg, Granted::Waits);
            w.wait(WaitPart::GrantResolve, gid);
        }
    }
    if !view.complete(Part::Grants) {
        grade(&mut sg, Granted::Waits);
    }
    // 10, 11 the head: descent from any one bundle the grant names is enough
    let head = m.head();
    let res: Vec<Descent> = g.bundles.iter().map(|b| view.descent(&head, b)).collect();
    if res.contains(&Descent::Yes) {
    } else if res.iter().any(|d| matches!(d, Descent::HeadNotHeld | Descent::CountNotMet)) {
        w.wait(WaitPart::Head, &head);
    } else {
        w.refuse(HEAD, mid, Token::OtherHead, None);
    }
    // 12, 13 the owner's decline (a decline by any other key is no decline)
    let decs = view.declines(mid, gid);
    let decided = decs.iter().any(|d| d.by_owner && d.stands);
    if decs.iter().any(|d| d.by_owner && d.waits && !d.stands) {
        w.wait(WaitPart::Withdrawal, gid);
    }
    let valid = a.shape == Shape::Ok && a.owner_of == OwnerOf::Ok;
    if decided {
        if valid && !a.withdrawn {
            w.refuse(CONTESTED, mid, Token::Contested, None);
        } else {
            w.refuse(DECLINED, mid, Token::Declined, None);
        }
    }
    // 14 in the table's order: the acceptance's sub, the grantee's own signature and the owner (from owner_of), its
    // placement, its withdrawal
    if a.shape == Shape::OtherGrantee {
        w.refuse(ANSWER, mid, Token::AcceptanceOtherGrantee, None);
    }
    match a.owner_of {
        OwnerOf::ByGrantee => w.refuse(ANSWER, mid, Token::AcceptanceByGrantee, None),
        OwnerOf::NotByOwner => w.refuse(ANSWER, mid, Token::AcceptanceNotByOwner, None),
        _ => {}
    }
    if a.shape == Shape::OtherScope {
        w.refuse(ANSWER, mid, Token::AcceptanceOtherScope, None);
    }
    if a.withdrawn {
        w.refuse(ANSWER, mid, Token::AcceptanceWithdrawn, None);
    } else if a.withdrawal_waits {
        w.wait(WaitPart::Withdrawal, aid);
    }
    // 15 the owner of the grantee's key, as the acceptance cites it
    match a.owner_of {
        OwnerOf::Ok | OwnerOf::ByGrantee | OwnerOf::NotByOwner => {}
        OwnerOf::BindingNotHeld => w.wait(WaitPart::Binding, aid),
        OwnerOf::OtherBinding => w.refuse(OWNER, mid, Token::AcceptanceOtherBinding, None),
        OwnerOf::OtherKey => w.refuse(OWNER, mid, Token::OwnerBindingOtherKey, None),
        OwnerOf::NoOwner => w.refuse(OWNER, mid, Token::GranteeHasNoOwner, None),
    }
    // 16 a re-binding of the acceptance's binding ends m (the fact is receipt-aware: `ends`); receipts bounded waits
    if a.rebound {
        if !view.complete(Part::Receipts) {
            w.wait(WaitPart::BoundReceipts, mid);
        } else {
            w.refuse(REBOUND, mid, Token::AcceptanceOtherBinding, None);
        }
    }
    sg
}

fn judge<V: View>(mid: &Id<V>, view: &V, seen: &[Id<V>]) -> Answer<Id<V>> {
    let Some(m) = view.row(mid) else {
        return Answer {
            verdict: Verdict::Waits(Vec::from([Waiting { part: WaitPart::Row, id: mid.clone() }])),
            blob_checked: false,
            signer_granted: Granted::Waits,
            grant: None,
            acceptance: None,
            supersedes: None,
        };
    };
    let mut w: Walk<Id<V>> = Walk { refs: Vec::new(), waits: BTreeSet::new() };
    // section 2: a bounded part waits
    for p in Part::ALL {
        if !view.complete(p) {
            w.wait(p.bound(), mid);
        }
    }
    // section 6: the blob
    let blob = blob_of(view, m);
    let mut checked = matches!(blob, Blob::Held { .. });
    blob_lines(m, &blob, &mut w);
    let (proj, ver) = project_version(m, &blob);
    // 4.1
    slot_lines(view, m, &blob, &proj, &ver, &mut w);
    // section 3: the grant the row reaches by its own names
    let mut granted = Granted::Waits;
    let (mut grant, mut acceptance) = (None, None);
    match m.stands_on() {
        None => {
            w.refuse(NOTHING, mid, Token::StandsOnNothing, None);
            granted = Granted::No;
        }
        Some(sid) => match view.acceptance(mid, &sid) {
            None => {
                if view.row(&sid).is_some() || view.held_other(&sid) {
                    w.refuse(NOTHING, mid, Token::StandsOnNothing, None);
                    granted = Granted::No;
                } else {
                    w.wait(WaitPart::Acceptance, &sid);
                }
            }
            Some(a) => match view.grant(mid, &a.answers) {
                None => w.wait(WaitPart::Grant, &a.answers),
                Some(g) => {
                    grant = Some(a.answers.clone());
                    acceptance = Some(sid.clone());
                    granted = grant_lines(view, m, &proj, &a.answers, &g, &sid, &a, &mut w);
                }
            },
        },
    }
    // the rows the facts above could not be told without
    for r in view.waits_on(mid) {
        w.wait(WaitPart::Past, &r);
    }
    // 4.5: each cited manifest row, judged the same way
    let mut cites = m.cites();
    cites.sort();
    cites.dedup();
    for cid in cites {
        if &cid == mid || seen.contains(&cid) {
            w.wait(WaitPart::Cited, &cid);
        } else if view.row(&cid).is_some() {
            let mut deeper: Vec<Id<V>> = seen.to_vec();
            deeper.push(mid.clone());
            let sub = judge(&cid, view, &deeper);
            checked = checked && sub.blob_checked;
            match sub.verdict {
                Verdict::Refused { row, token, other } => w.refuse(CITED, &row, token, other),
                Verdict::Waits(_) => w.wait(WaitPart::Cited, &cid),
                Verdict::Stands => {}
            }
        } else if !view.held_other(&cid) {
            w.wait(WaitPart::Cited, &cid);
        }
    }
    // section 5: a refusal from held rows is given though another part waits; the first in the page's order
    w.refs.sort_by_key(|f| f.rank);
    let verdict = match w.refs.into_iter().next() {
        Some(f) => Verdict::Refused { row: f.row, token: f.token, other: f.other },
        None if !w.waits.is_empty() => Verdict::Waits(w.waits.into_iter().collect()),
        None => Verdict::Stands,
    };
    Answer { verdict, blob_checked: checked, signer_granted: granted, grant, acceptance, supersedes: m.supersedes() }
}

/// Does the manifest row `m` stand for this reader. A function of the held set and the facts the view gives; if `m`
/// itself is not held the answer waits on it.
pub fn stands<V: View>(m: &Id<V>, view: &V) -> Answer<Id<V>> {
    judge(m, view, &[])
}

// ---- the adapter: one call for a host ------------------------------------------------------------------------------

type RId<R> = <R as ManifestRow>::Id;
type RKey<R> = <R as ManifestRow>::Key;

/// A held row, as the adapter reads it: one row type that the host implements [`ManifestRow`],
/// [`StandingRow`](crate::standing::StandingRow) and [`WithdrawRow`](crate::withdraws::WithdrawRow) for, with the same `Id`
/// and `Key`, plus the five facts below that no other trait asks. This is the minimal combined bound: a withdrawal is
/// judged by [`withdraws::admits`](crate::withdraws::admits), which takes the withdrawal and its target as one row type, and
/// the target is a manifest row, an acceptance or a decline, so they cannot be three types.
///
/// Where two traits ask the same fact under one name the adapter reads each with its trait's path (`ManifestRow::id(r)`):
/// `id`, `signer`, `head` (a manifest row's `refs.head`, a standing act's head: the same; a withdrawal's `refs.head`, the
/// head it acts from: another row), and `kind` (the family of a manifest row; what a row is to a standing). A manifest row is
/// presented to `standing` as [`Kind::Act`](crate::standing::Kind::Act) (its `head` is its `refs.head`, its `on` the
/// acceptance it stands on); a grant's withdrawal as `Kind::GrantEnd` (with the `head` it acts from); an acceptance as
/// `Kind::Acceptance`; an owner-binding or a re-binding as `Kind::Binding`; a receipt as `Kind::Receipt`; the bundles of the
/// grant's lineage as `Kind::Bundle`.
pub trait HeldRow:
    ManifestRow
    + crate::standing::StandingRow<Id = <Self as ManifestRow>::Id, Key = <Self as ManifestRow>::Key>
    + crate::withdraws::WithdrawRow<Id = <Self as ManifestRow>::Id, Key = <Self as ManifestRow>::Key>
{
    /// The row is a manifest row (a build manifest, a file-tree manifest or an approval): only then are the
    /// [`ManifestRow`] facts read.
    fn is_manifest(&self) -> bool;
    /// On a `withdraws`: the row it retracts (`refs.target`).
    fn withdraws(&self) -> Option<&RId<Self>>;
    /// The row is an owner's `membership:decline` of a grant.
    fn is_decline(&self) -> bool;
    /// On an acceptance or a decline: its `sub`, the grantee.
    fn sub(&self) -> Option<&RKey<Self>>;
    /// On an acceptance or a decline: the grant it answers (`refs.answers`).
    fn answers(&self) -> Option<&RId<Self>>;
    /// On a withdrawal of a grant: every voice it holds (its signer and each later cosignature): the keys the count reads
    /// ([`Root::withdrawal_counts`]). Default: none, and the signer is the one voice.
    fn voices(&self) -> Vec<&RKey<Self>> {
        Vec::new()
    }
}

#[derive(Clone)]
struct Chain<I, K> {
    owner_of: OwnerOf,
    owner: Option<K>,
    ends: RowEnds<I>,
}

/// Everything a host presents, and the one call it makes: [`stands_held`]. It implements [`View`] by the kernel's own
/// functions: the grant's count by `Root::grant_in_force` ([`count_of`]); a withdrawal of the grant by
/// `Root::withdrawal_counts` ([`grant_end`]); descent by `Root::descends`; the owner by `standing::owner_of` and
/// `standing::answers` ([`owner_of_from`], [`owner_of_identity`]); lines 8 and 16 by `standing::answers` ([`ends`]); a
/// withdrawal of a row by `withdraws::admits` ([`withdrawal_of`]); the replies by [`replies`]. The host supplies rows, the
/// root, the reader, and facts that need bytes or a store: the blob ([`Blob`]), where an acceptance is placed, which part it
/// presents whole. The row is `m`'s chain as one slice: its manifest rows (and every row they cite), the acceptances,
/// declines, bindings, receipts and withdrawals of the signer's grants.
pub struct Held<'a, R, B, G>
where
    R: HeldRow,
    B: RootBundle<Id = RId<R>, Key = RKey<R>>,
    G: RootGrant<Id = RId<R>, Key = RKey<R>, Word = B::Word>,
{
    rows: &'a [R],
    root: &'a Root<'a, B, G>,
    reader: &'a Reader<RId<R>, RKey<R>>,
    identity: &'a dyn Fn(&RKey<R>) -> Identity,
    past: &'a dyn Fn(&RId<R>, &RId<R>) -> Result<bool, RId<R>>,
    parties: &'a Parties<'a, RKey<R>, RId<R>>,
    conferrer: &'a dyn Fn(&RKey<R>) -> bool,
    misplaced: &'a dyn Fn(&RId<R>) -> bool,
    blobs: &'a dyn Fn(&RId<R>) -> Blob,
    complete: &'a dyn Fn(Part) -> bool,
    cache: RefCell<BTreeMap<RId<R>, Option<Chain<RId<R>, RKey<R>>>>>,
}

impl<'a, R, B, G> Held<'a, R, B, G>
where
    R: HeldRow,
    B: RootBundle<Id = RId<R>, Key = RKey<R>>,
    G: RootGrant<Id = RId<R>, Key = RKey<R>, Word = B::Word>,
{
    /// What a host presents.
    ///
    /// * `rows`: every held row of the chain (see [`Held`]).
    /// * `root`, `reader`: the trust root and the reader's own anchor and acknowledgements.
    /// * `identity`: a key's identity type, from the store's key record (a person's key has no owner).
    /// * `past`: whether the first row is in the causal past of the second, by what rows name (`Err(id)`: the row to hold
    ///   to tell).
    /// * `parties`: the readings `withdraws::admits` takes.
    /// * `conferrer`: whether a key is on the conferring side of the grant (a holder of the bundle it names: whose receipt
    ///   keeps a row under the grant).
    /// * `misplaced`: whether an acceptance is not placed at `federation` (the producer's duty, read by audience).
    /// * `blobs`: a manifest row's blob, as raw facts.
    /// * `complete`: whether the caller presents the whole of a part.
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        rows: &'a [R],
        root: &'a Root<'a, B, G>,
        reader: &'a Reader<RId<R>, RKey<R>>,
        identity: &'a dyn Fn(&RKey<R>) -> Identity,
        past: &'a dyn Fn(&RId<R>, &RId<R>) -> Result<bool, RId<R>>,
        parties: &'a Parties<'a, RKey<R>, RId<R>>,
        conferrer: &'a dyn Fn(&RKey<R>) -> bool,
        misplaced: &'a dyn Fn(&RId<R>) -> bool,
        blobs: &'a dyn Fn(&RId<R>) -> Blob,
        complete: &'a dyn Fn(Part) -> bool,
    ) -> Self {
        Held {
            rows,
            root,
            reader,
            identity,
            past,
            parties,
            conferrer,
            misplaced,
            blobs,
            complete,
            cache: RefCell::new(BTreeMap::new()),
        }
    }

    fn manifest(&self, id: &RId<R>) -> Option<&R> {
        self.rows.iter().find(|r| r.is_manifest() && ManifestRow::id(*r) == id)
    }

    fn acceptance_row(&self, aid: &RId<R>) -> Option<&R> {
        self.rows.iter().find(|r| {
            !r.is_manifest()
                && crate::standing::StandingRow::kind(*r) == crate::standing::Kind::Acceptance
                && crate::standing::StandingRow::id(*r) == aid
        })
    }

    // the withdrawals of grant `gid`, grouped by the head they act from, each group counted at that head: the ids of the
    // rows of the groups that count, and every group's answer
    fn counted_ends(&self, gid: &RId<R>) -> (BTreeSet<RId<R>>, Vec<WithdrawalCount>) {
        use crate::withdraws::WithdrawRow;
        let ws: Vec<&R> = self.rows.iter().filter(|w| w.withdraws() == Some(gid)).collect();
        let mut heads: Vec<&RId<R>> = ws.iter().filter_map(|w| WithdrawRow::head(*w)).collect();
        heads.sort();
        heads.dedup();
        let (mut counted, mut answers) = (BTreeSet::new(), Vec::new());
        for h in heads {
            let group: Vec<&&R> = ws.iter().filter(|w| WithdrawRow::head(**w) == Some(h)).collect();
            let signers: Vec<RKey<R>> = group
                .iter()
                .flat_map(|w| match w.voices() {
                    v if v.is_empty() => Vec::from([WithdrawRow::signer(**w).clone()]),
                    v => v.into_iter().cloned().collect(),
                })
                .collect();
            let a = self.root.withdrawal_counts(gid, h, &signers, self.reader);
            if a == WithdrawalCount::Counts {
                for w in &group {
                    counted.insert(WithdrawRow::id(**w).clone());
                }
            }
            answers.push(a);
        }
        (counted, answers)
    }

    // what `standing::answers` says of `m` as an act: the owner of the grantee's key, and lines 8 and 16; cached
    fn chain(&self, m: &RId<R>) -> Option<Chain<RId<R>, RKey<R>>> {
        if let Some(c) = self.cache.borrow().get(m) {
            return c.clone();
        }
        let c = self.chain_of(m);
        self.cache.borrow_mut().insert(m.clone(), c.clone());
        c
    }

    fn chain_of(&self, m: &RId<R>) -> Option<Chain<RId<R>, RKey<R>>> {
        use crate::conferral::{Role, Standing, Who, DEPUTY_DEPTH};
        use crate::standing::{Answer as Got, Kind as SKind, StandingRow};
        let mrow = self.manifest(m)?;
        let sid = ManifestRow::stands_on(mrow)?;
        let acc = self.acceptance_row(&sid)?;
        let gid = acc.answers()?.clone();
        let grantee = self.root.grant(&gid)?.to().clone();
        let (counted, _) = self.counted_ends(&gid);
        // the rows of one node under one grant (`standing::answers` reads a binding of the node to another owner as a rival):
        // a binding of another node that the acceptance does not cite is not among them; a withdrawal that does not count is
        // no end of the grant
        let mut cited: Vec<&RId<R>> = StandingRow::cites(acc).map(|c| c.iter().collect()).unwrap_or_default();
        cited.extend(StandingRow::on(acc));
        let rows: Vec<&R> = self
            .rows
            .iter()
            .filter(|r| match StandingRow::kind(*r) {
                SKind::GrantEnd => counted.contains(StandingRow::id(*r)),
                SKind::Binding => {
                    StandingRow::node(*r).is_none_or(|n| *n == grantee) || cited.contains(&StandingRow::id(*r))
                }
                _ => true,
            })
            .collect();
        let role = |k: &RKey<R>| {
            if *k == grantee {
                Role::Grantee
            } else if (self.conferrer)(k) {
                Role::Conferrer
            } else {
                Role::Other
            }
        };
        let st = Standing {
            role: &role,
            other_standing: false,
            who: Who::ConferrerOnly,
            reader_acks: &self.reader.acks,
            deputy_depth: DEPUTY_DEPTH,
        };
        let unread = |i: &RId<R>| Chain {
            owner_of: OwnerOf::Ok,
            owner: None,
            ends: RowEnds { grant_withdrawn: false, rebound: false, waits_on: Some(i.clone()) },
        };
        // a counted withdrawal the caller does not present as an end of the grant is not passed over: a wait on it
        if let Some(w) = rows
            .iter()
            .find(|r| counted.contains(StandingRow::id(**r)) && !matches!(StandingRow::kind(**r), SKind::GrantEnd))
        {
            return Some(unread(StandingRow::id(*w)));
        }
        Some(match crate::standing::answers(&rows, &st, &self.past) {
            // no answer for the row (it is not presented as an act): a wait, never read as in force
            Ok(got) if !got.contains_key(m) => unread(m),
            Ok(got) => Chain {
                owner_of: got.get(m).and_then(|a| owner_of_from(a).ok()).unwrap_or(OwnerOf::Ok),
                owner: match got.get(m) {
                    Some(Got::Stands(s)) => Some(s.owner.clone()),
                    _ => None,
                },
                ends: ends_of(&got, m),
            },
            // the ends could not be read: a wait, never read as in force
            Err(crate::conferral::Refused::SeveralEnds(e, _)) => unread(&e),
        })
    }
}

impl<R, B, G> View for Held<'_, R, B, G>
where
    R: HeldRow,
    B: RootBundle<Id = RId<R>, Key = RKey<R>>,
    G: RootGrant<Id = RId<R>, Key = RKey<R>, Word = B::Word>,
{
    type Row = R;

    fn row(&self, id: &RId<R>) -> Option<&R> {
        self.manifest(id)
    }

    fn slot_rows(&self, _m: &R) -> Vec<&R> {
        self.rows.iter().filter(|r| r.is_manifest()).collect()
    }

    fn superseders(&self, id: &RId<R>) -> Vec<&R> {
        self.rows.iter().filter(|r| r.is_manifest() && ManifestRow::supersedes(*r).as_ref() == Some(id)).collect()
    }

    fn held_other(&self, id: &RId<R>) -> bool {
        self.rows.iter().any(|r| !r.is_manifest() && crate::standing::StandingRow::id(r) == id)
    }

    fn complete(&self, part: Part) -> bool {
        (self.complete)(part)
    }

    fn withdrawals(&self, id: &RId<R>) -> Vec<Withdrawal> {
        use crate::withdraws::{admits, WithdrawRow};
        let Some(t) = self.rows.iter().find(|r| WithdrawRow::id(*r) == id) else { return Vec::new() };
        self.rows
            .iter()
            .filter(|w| w.withdraws() == Some(id))
            .map(|w| withdrawal_of(&admits(w, t, &self.past, self.parties)))
            .collect()
    }

    fn blob(&self, id: &RId<R>) -> Blob {
        (self.blobs)(id)
    }

    fn acceptance(&self, m: &RId<R>, aid: &RId<R>) -> Option<Acceptance<RId<R>>> {
        let a = self.acceptance_row(aid)?;
        let gid = a.answers()?.clone();
        let Some(g) = self.root.grant(&gid) else {
            // the grant is not held: the judge waits on it and reads nothing of the acceptance
            return Some(Acceptance {
                answers: gid,
                shape: Shape::Ok,
                owner_of: OwnerOf::Ok,
                withdrawn: false,
                rebound: false,
                withdrawal_waits: false,
            });
        };
        let grantee = g.to();
        let sub = a.sub();
        let rp = replies(grantee, sub.unwrap_or(grantee), &self.withdrawals(aid), None, &[]);
        let chain = self.chain(m);
        let shape = if rp.other_grantee || sub.is_none() {
            Shape::OtherGrantee
        } else if (self.misplaced)(aid) {
            Shape::OtherScope
        } else {
            Shape::Ok
        };
        let owner_of = if owner_of_identity(&(self.identity)(grantee)) == OwnerOf::NoOwner {
            OwnerOf::NoOwner
        } else {
            chain.as_ref().map_or(OwnerOf::Ok, |c| c.owner_of)
        };
        Some(Acceptance {
            answers: gid,
            shape,
            owner_of,
            withdrawn: rp.withdrawn,
            rebound: chain.as_ref().is_some_and(|c| c.ends.rebound),
            withdrawal_waits: rp.withdrawal_waits,
        })
    }

    fn grant(&self, m: &RId<R>, gid: &RId<R>) -> Option<Grant<RId<R>, RKey<R>>> {
        let g = self.root.grant(gid)?;
        let count = count_of_why(self.root.grant_in_force_why(gid, self.reader))?;
        let (_, answers) = self.counted_ends(gid);
        Some(Grant {
            sub: g.to().clone(),
            scope: g.scopes().iter().map(|w| String::from(AsRef::<str>::as_ref(w))).collect(),
            projects: g.projects().map(|p| p.to_vec()),
            bundles: g.bundles().to_vec(),
            withdrawn: self.chain(m).is_some_and(|c| c.ends.grant_withdrawn),
            withdrawal_waits: grant_end(&answers) == GrantEnd::Waits,
            count,
        })
    }

    fn declines(&self, m: &RId<R>, grant: &RId<R>) -> Vec<Decline> {
        use crate::withdraws::WithdrawRow;
        let Some(g) = self.root.grant(grant) else { return Vec::new() };
        let owner = self.chain(m).and_then(|c| c.owner);
        let decs: Vec<Reply<RKey<R>>> = self
            .rows
            .iter()
            .filter(|r| r.is_decline() && r.answers() == Some(grant))
            .map(|r| Reply {
                signer: WithdrawRow::signer(r).clone(),
                withdrawals: self.withdrawals(WithdrawRow::id(r)),
            })
            .collect();
        replies(g.to(), g.to(), &[], owner.as_ref(), &decs).declines
    }

    fn waits_on(&self, m: &RId<R>) -> Vec<RId<R>> {
        self.chain(m).and_then(|c| c.ends.waits_on).into_iter().collect()
    }

    fn descent(&self, head: &RId<R>, bundle: &RId<R>) -> Descent {
        self.root.descends(head, bundle)
    }
}

/// The one call a host makes: does the manifest row `m` stand, over everything it holds ([`Held`]).
pub fn stands_held<R, B, G>(m: &RId<R>, held: &Held<'_, R, B, G>) -> Answer<RId<R>>
where
    R: HeldRow,
    B: RootBundle<Id = RId<R>, Key = RKey<R>>,
    G: RootGrant<Id = RId<R>, Key = RKey<R>, Word = B::Word>,
{
    stands(m, held)
}
