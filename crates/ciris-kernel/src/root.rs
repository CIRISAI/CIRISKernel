//! The trust root's fork fold (persist's item 15; the model is `models/trust_root/root.py`, its cases
//! `check_root.py`, replayed by `tests/root.rs`).
//!
//! A root is the lineage of a genesis bundle, named by its family key id. A bundle is a signed object, not a row:
//! the store presents it as a [`RootBundle`], its signatures already checked, and the kernel reads the count, the
//! heads, the fold at tips, the bundles in force for one reader, and the root grants counted over them.
//!
//! - **The count.** The first bundle is counted over every holder it lists; a later one over a strict majority of
//!   its predecessor's live holders; a join (two predecessors) over a strict majority of the live holders common to
//!   them. A statement whose iat disagrees with the payload's is Invalid on its own, and the bundle is counted on the
//!   rest. A key revoked with no bound leaves the live holders; a statement on a bundle that is not at or before its
//!   key's bound does not count. A holder's own key recovery (a bundle under its recovery key changing only its own
//!   seat) concludes on that key alone; one changing another seat concludes nothing
//!   (`recovery_changes_other_seat`), nor does a spent commitment.
//!   A key counts as revoked only through its OWN revocation row (`Revocation::by == key`, 0.6.13, CC 2.6.1.11): a
//!   revocation of K that another key signed takes K out of no base and voids no statement of K, as in the key lane
//!   (`key_end`). A LATER bundle also needs, per predecessor it names, at least `min(2, seats)` voices in that
//!   predecessor's base (`seats` the holders it LISTS, live or not), beside the strict majority: a lineage worn down
//!   to one live holder concludes no later bundle (CC 4.5.13, "one voice never decides who is in a room, whatever
//!   the size"; no carve-out for honest revocation). A predecessor listing one holder passes on that voice. The
//!   first bundle is not subject to the floor.
//! - **The suites in force.** [`Root::suites_in_force`] reads the charters' `suites` members over the heads as
//!   [`Root::scope_in_force`] reads the duties (CC 2.6.1.13; see [`crate::suites`]).
//! - **The heads.** `version` is the predecessor's plus one (a join: the greater plus one) and `family` is its: a
//!   consistency check, never ranked. A later bundle is a counted change of the holders' roster, and S'' and T at
//!   the fork point apply to it as to a roster change. Two recoveries of one seat, neither in the other's past, are
//!   contested: neither replaces the seat until a bundle names both.
//! - **The fold.** Several tips' holders and seats are the guarded fold (CC 2.7.8); tips whose charters differ (the
//!   whole charter, compared as one value) do not fold, and the holders and seats are those common to them. The
//!   holders are folded BY IDENTITY (0.5.2): a signed routine rotation of a holder's key is no removal of that holder,
//!   so beside an open sibling bundle keeping the old key the holder is in force under both keys until a bundle
//!   names both, and grants are counted by holder ([`Root::holder_at`]).
//! - **In force**, per reader: its anchor names its first bundle (else `genesis_bundle_not_anchored`); the bundles
//!   in force: its line starts at the newest bundle it acknowledged, else its anchor; a counted bundle that descends
//!   from the line (or is a sibling of one on it) is a tip with no acknowledgement of its own (CC 3.2 T6, CC 2.7.9,
//!   CC 3.3.4); several tips are folded.
//! - **Floor on every root majority** (0.6.13): a grant's and a re-bind's count, and a grant's standing at a reader,
//!   also need `min(2, seats)` distinct voices (`seats` the fold's holders before `live()`). A halt and a holder's own
//!   recovery are outside it.
//! - **Grants.** A grant exists where it is counted at a strict majority over the live holders of the bundles it
//!   names (their fold where several), under charters carrying its duty, naming the newest bundles in its signers'
//!   own past. It resolves for a reader while its bundle is in the reader's lineage
//!   and the scope in force there (what every tip carries) still carries the duty.
//! - **A seat's pinned binding** (0.6). A `transport:canonical_rebind` counts at the head it names, over that
//!   bundle's holders ([`Root::rebind_counts`]); [`Root::pinned`] gives the binding the bundle cites or the re-bind in
//!   force. A reader with no acknowledgements is at its anchor: persist builds `Reader { anchor, thumbs, acks: vec![],
//!   after: None }` from its trust edge, not no reader.
//!
//! - **A revocation's bound** is `revoked_after` alone ([`Revocation`]): the minimum across a key's revocations, and
//!   never against the lineage's first bundle.
//!
//! The costs, stated: a recovery concurrent with an amend that changes the charter leaves the recovering holder no
//! seat in force until a bundle names both tips (it gives a holder majority nothing it lacks: the same majority
//! could remove that holder by an amend). Two joins of the same tips under different charters, neither in the
//! other's past, are contested: neither stands, a reader keeps the tips they tried to join, and a bundle naming
//! every one settles them, counted over those tips' common holders. Two successors of one bundle, and two joins
//! under the same charter, fold as tips: concurrent successors are not contested.
//!
//! The residual, stated: a holder's statement over a sibling bundle is not ordered against its grant, so it is not read; a grant on one tip is judged by the rows in its own past. It can matter only where that
//! holder's voice is the deciding one of an exact majority, and the statement and the grant are held evidence the
//! other holders can cite when they name both tips.
//!
//! Receipts, equivocation records and fork-attempt records move no head and are not read here.

use crate::conferral::Past;
use crate::route::Pin;
use crate::suites::Suites;
use crate::Wait;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;
use core::cell::RefCell;

/// A predecessor's count: `n` voices in its base of `base` keys is a strict majority AND at least `min(2, seats)`
/// voices, `seats` the distinct holders it lists, live or not (CC 2.6.1.11, 4.5.13: one voice never decides who is in
/// a room, whatever the size). Applied to a later bundle only, per named predecessor. `root.py`'s `meets`.
/// `floor` is false only for a bounded settler's count over its reduced base (see `root.py`'s `meets(floor=False)`).
fn floor_met<K: Ord>(n: usize, base: usize, listed: &[K], floor: bool) -> bool {
    let seats = listed.iter().collect::<BTreeSet<_>>().len();
    2 * n > base && (!floor || n >= core::cmp::min(2, seats))
}

/// Two slices of equal length hold the same members, in any order (a bundle's holders, seats, recovery commitments
/// and predecessors are sets on the wire: no order is asked of a store, 0.5.1). `root.py`'s `_same`.
fn same_set<T: Ord>(a: &[T], b: &[T]) -> bool {
    a.len() == b.len() && a.iter().collect::<BTreeSet<&T>>() == b.iter().collect::<BTreeSet<&T>>()
}

/// The fuse where a charter states none, in seconds: 24 hours (CC 4.2.1.1).
pub const HALT_FUSE_SECS: u64 = 86_400;

/// A genesis bundle (`ceg-genesis-bundle/2`) as the store presents it, its statements' signatures checked.
pub trait RootBundle {
    /// A bundle's id (and the family key id's type).
    type Id: Ord + Clone;
    /// A key: a holder, a seat, a recovery key.
    type Key: Ord + Clone;
    /// A charter, compared as one value, and a duty it carries.
    type Word: Ord + Clone + AsRef<str>;
    /// The bundle's id.
    fn id(&self) -> &Self::Id;
    /// The family key id: the lineage's name.
    fn family(&self) -> &Self::Id;
    /// The version: the predecessor's plus one.
    fn version(&self) -> u64;
    /// The bundles it extends: none (a first bundle), one, or two (a join).
    fn prev(&self) -> &[Self::Id];
    /// The holders.
    fn holders(&self) -> &[Self::Key];
    /// The seats (serve_nodes).
    fn seats(&self) -> &[Self::Key];
    /// The charter, whole.
    fn charter(&self) -> &Self::Word;
    /// The duties the charter carries (its scope).
    fn duties(&self) -> &[Self::Word];
    /// The charter's `suites` member (CC 2.6.1.13 "Suites in force"): the signature, key exchange and digest suites it
    /// names, or None where the member is absent (the default set is then in force,
    /// [`Suites::default_set`]). A member with a kind that has no suite is `genesis_bundle_schema`
    /// ([`Suites::well_formed`]); the store presents a kind missing from the member as empty, and refuses another
    /// member itself. A recovery that changes it is `recovery_changes_other_seat`. Default: absent (additive: 0.8.0).
    /// `root.py`'s `suites_of`.
    fn suites(&self) -> Option<&Suites> {
        None
    }
    /// The charter's `halt_fuse_secs`: how long a halt one holder signed stands unconfirmed. Default: absent, which means
    /// [`HALT_FUSE_SECS`] (CC 4.2.1.1).
    fn halt_fuse_secs(&self) -> Option<u64> {
        None
    }
    /// The duties for which the charter carries sub_delegation.
    fn sub_delegation(&self) -> &[Self::Word] {
        &[]
    }
    /// The bundles it names besides those it extends (rule 3: a bundle at a head naming two siblings decides).
    fn names(&self) -> &[Self::Id] {
        &[]
    }
    /// The recovery commitments: (holder, its recovery key), keys exactly the holders.
    fn recovery(&self) -> &[(Self::Key, Self::Key)];
    /// For a settler at a head: the one contested sibling there it names as the one that stands
    /// ([`Root::bounded_settler`]). Default: none.
    fn settles(&self) -> Option<&Self::Id> {
        None
    }
    /// For a holder's own key recovery: (the holder, its new key).
    fn recovers(&self) -> Option<(&Self::Key, &Self::Key)>;
    /// The holders' routine rotations by an ordinary counted bundle, each (its old key, its new key); a bundle may
    /// rotate several holders (CC 2.6.1.11, "Which key a later bundle seats": a later bundle may seat a holder at a
    /// new key where that holder's statement under its current key counts in it, said of each holder). 0.6: a SET (it
    /// was one pair, `Option`; API break). Each old key is LEFT: no later bundle seats a holder at it
    /// ([`Root::counted`], `holder_key_retired`). Each pair is read on its own, only where its old key signs the bundle
    /// and the pair has the shape of one (the old key a predecessor seats and this bundle does not, the new key this
    /// bundle seats and no predecessor does): a malformed pair links no keys and the others still count. So read, a
    /// rotation is no removal of the holder (rules 5 and 6, the fold: 0.5.2). Caller duty: present a pair only where
    /// the bundle's `holders` entry, the holder's identity reference, is unchanged and only its cited key record moves
    /// (the new key's record is of the holder's `iss`); the kernel sees keys, not identity references. Default: none.
    fn rotates(&self) -> &[(Self::Key, Self::Key)] {
        &[]
    }
    /// The payload's iat.
    fn iat(&self) -> u64;
    /// The statements over the payload: (key, the iat it states), signatures checked by the store.
    fn statements(&self) -> &[(Self::Key, u64)];
}

/// A row of the root's lane, as the store presents it: a root grant (counted over the holders of the bundles it
/// names), or an acceptance edge (whose attached_head_digest names a bundle). The kernel reads each grant's own
/// causal past through these rows' names ([`crate::graph::Graph`]), so the bundles a grant's signers had seen are
/// derived from rows, never stated: a bundle is in a row's past only by being named there. For a row that is no
/// grant, the grant accessors are not read.
pub trait RootGrant: crate::Row {
    /// A duty, as the bundles' words (read as text where a seat names the grant's duty: [`RootView::seat_grant`]).
    type Word: Ord + Clone + AsRef<str>;
    /// The row is a root grant (else an acceptance edge, or another row of the lane).
    fn is_grant(&self) -> bool;
    /// For an acceptance edge: the bundle its attached_head_digest names.
    fn attached_head(&self) -> Option<&Self::Id> {
        None
    }
    /// For a later cosignature of a grant (under the grant's own family and row id, CC 3.3.4): the grant it
    /// cosigns. Its signer ([`crate::Row::signer`]) is the voice it adds.
    fn cosigns(&self) -> Option<&Self::Id> {
        None
    }
    /// The row is a holder's halt (CC 4.2.1): one holder's row that counts nobody, its signer
    /// ([`crate::Row::signer`]) the holder. Default: not a halt.
    fn halts(&self) -> bool {
        false
    }
    /// For a receipt of a root's act (CC 2.7.5, family `act:ack`): the acts it acknowledges, bundles or grants, by id; its signer
    /// ([`crate::Row::signer`]) is the member that gives it. The kernel reads no more of it: its placement, its past and the cuts
    /// of its signer are the host's to hold (it states only receipts that are). Default: none, and no act is then settled
    /// (`Root::settled_over`). The reference is `root.receipt`.
    fn acknowledges(&self) -> &[Self::Id] {
        &[]
    }
    /// The host's fact t for an act (CC 2.7.5: "receipts are held from n - t + 1 of the n members at its head, where t can cut it"):
    /// this row states that `t` voices can cut the act it names. No text states it for a root's act, so the kernel guesses none: an
    /// act with no such row is settled by nothing. Default: none. The reference is `root.cut_t`.
    fn cut_threshold(&self) -> Option<(&Self::Id, usize)> {
        None
    }
    /// The bundles a grant names, and is counted over: one, or several.
    fn bundles(&self) -> &[Self::Id];
    /// The key a grant names.
    fn to(&self) -> &Self::Key;
    /// The room a grant's scope names.
    fn scope(&self) -> &Self::Id;
    /// A grant's signers.
    fn signers(&self) -> &[Self::Key];
    /// The duty a grant grants, which the bundles' charters must carry.
    fn duty(&self) -> &Self::Word;
    /// Every scope token the grant carries (a pipeline's grant may carry several, P3:83, P3:196; CC 4.2.1). Default:
    /// the one [`duty`](RootGrant::duty) (additive: 0.9.0).
    fn scopes(&self) -> &[Self::Word] {
        core::slice::from_ref(self.duty())
    }
    /// The projects a grant lists, if it carries `projects` (P3:108): none where it carries none. Default: none
    /// (additive: 0.9.0).
    fn projects(&self) -> Option<&[alloc::string::String]> {
        None
    }
}

/// A revocation of a holder's key: `bound` the last bundle its statements are good on (None: no bound).
///
/// The bound comes from the revocation's `revoked_after` ALONE (CC 2.4.1.1: absent member = revoke-all; a later
/// revocation may lower it, never raise it; with several revocations of a key the effective bound is the minimum,
/// which the crate reads as: a statement counts only on a bundle at or before every bound presented). The
/// revocation's `trusted_through` bounds nothing today, so the store must not present it as `bound` (ruled
/// 2026-11-30, Q20). A key revoked with no bound leaves the live holders and unmakes nothing; a bound never unmakes
/// the lineage's first bundle (CC 2.6.1.11, "The first bundle's count stands").
///
/// A revocation reads only through the key's OWN row (0.6.13, CC 2.6.1.11): one with `by != key` takes `key` out of
/// no base and its bound voids nothing, as in the key lane (`key_end`: a key ends only by its own rows). A later
/// bundle's count also holds a floor of `min(2, seats)` voices per predecessor (CC 4.5.13, "one voice never decides
/// who is in a room, whatever the size"), so revoking holders down to one live voice lets that voice conclude nothing.
#[derive(Clone, Debug)]
pub struct Revocation<I, K> {
    /// The key revoked.
    pub key: K,
    /// The key that signed the revocation row. Only `by == key` counts (CC 2.6.1.11): the store presents the
    /// signer, the kernel does not guess it. Breaking change in 0.6.13: callers building a `Revocation` pass it, or
    /// use [`Revocation::own`] for a self-signed one.
    pub by: K,
    /// The bound: the last bundle of the lineage the key's statements are good on, chosen by the store from
    /// `revoked_after` (a bundle whose payload `iat` is not after it); `None` where the revocation states none.
    pub bound: Option<I>,
    /// The bundles the revocation row has in its own causal past. A key's statement over a bundle in it stands against
    /// this revocation, bounded or not (CC 2.4.1.1: "Its voice on any other counted row stands only where the
    /// revocation has that row in its past, or a settled act was counted over it"); the settled-act half is not read.
    /// Empty where the store gives none: nothing is spared. The reference is `root.revoke(..., past=)`.
    pub past: Vec<I>,
    /// The bundles whose act the READER acknowledged by a row of its own that has no such revocation in its own past (CC
    /// 2.4.1.1: "An act a reader acknowledged keeps all three for that reader"). A bundle the reader merely held first is NOT
    /// among them: "Holding a counted row first spares no voice on it." A fact of the store that holds the reader's rows;
    /// empty where it gives none. The reference is `root.revoke(..., acknowledged_first=)`.
    pub acknowledged_first: Vec<I>,
}

impl<I, K: Clone> Revocation<I, K> {
    /// A self-signed revocation: `by` is `key`, with no past given.
    pub fn own(key: K, bound: Option<I>) -> Self {
        Self { by: key.clone(), key, bound, past: Vec::new(), acknowledged_first: Vec::new() }
    }
}

/// A reader: its anchor (a first bundle's id, or the holders' thumbprints) and the bundles it acknowledged
/// (acceptance edges with attached_head_digest).
#[derive(Clone, Debug)]
pub struct Reader<I: Ord, K: Ord> {
    /// A first bundle's id.
    pub anchor: Option<I>,
    /// The holders' thumbprints.
    pub thumbs: Option<BTreeSet<K>>,
    /// The bundle each of its acknowledgement rows acknowledges, in a causal order (no row before one in its past).
    pub acks: Vec<I>,
    /// Per acknowledgement row, the positions in `acks` of the reader's earlier rows its own causal past names (a
    /// person's devices sign concurrently: two rows neither naming the other). None: one chain, each row with every
    /// earlier one in its past.
    pub after: Option<Vec<Vec<usize>>>,
}

impl<I: Ord, K: Ord> Reader<I, K> {
    /// Per acknowledgement row, the positions of the reader's rows in its own causal past (closed).
    pub fn ack_pasts(&self) -> Vec<BTreeSet<usize>> {
        let mut out: Vec<BTreeSet<usize>> = Vec::new();
        for i in 0..self.acks.len() {
            let direct: Vec<usize> = match &self.after {
                None => (0..i).collect(),
                Some(a) => a.get(i).cloned().unwrap_or_default(),
            };
            let mut got = BTreeSet::new();
            for j in direct.into_iter().filter(|&j| j < i) {
                got.insert(j);
                got.extend(out[j].iter().copied());
            }
            out.push(got);
        }
        out
    }
}

/// Whether a head descends from a bundle (P3:85): [`Root::descends`]. `root.py`'s `descends`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Descent {
    /// The head is the bundle, or the bundle is on its prev chain, and the head is held, counted and not void.
    Yes,
    /// The head is held and counted and is neither the bundle nor a descendant of it, or the head is Invalid (void by
    /// S'' and T, refused on a ground no later row lifts, or built on one): no bundle of the lineage.
    No,
    /// The head is not held, or a predecessor its count needs is not held: a wait, never a `No`.
    HeadNotHeld,
    /// The head is held and its count is not met (and it is not Invalid): a wait.
    CountNotMet,
}

/// What a `withdraws` of a grant is for a reader (CC 4.2.1 (3)): [`Root::withdrawal_counts`]. `root.py`'s `withdrawal_counts`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WithdrawalCount {
    /// It counts: the grant is ended at the head it names.
    Counts,
    /// It cannot be told yet (the reason): the grant's answer stands as it was, with a wait.
    Waits(Reason),
    /// It counts nothing here (the reason).
    Nothing(Reason),
}

// what a bundle is to a reader deciding descent: `root.py`'s `descend_status`
#[derive(Clone, Copy, PartialEq, Eq)]
enum Standing {
    Ok,
    Waiting,
    Unmet,
    Invalid,
}

/// Why a bundle or a grant does not stand.
pub type Reason = &'static str;

/// Why a bundle or a grant does not stand, as a type: [`Why::as_str`] is the token the strings of this module have always
/// been (`Reason`). Each variant is `the token`; the text's own tokens (`refusal_tokens.tsv`) are marked in `REFUSALS.md`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Why {
    /// `genesis_bundle_malformed`.
    GenesisBundleMalformed,
    /// `genesis_bundle_count_unmet`.
    GenesisBundleCountUnmet,
    /// `genesis_bundle_schema`.
    GenesisBundleSchema,
    /// `genesis_bundle_prev_not_valid`.
    GenesisBundlePrevNotValid,
    /// `genesis_bundle_not_anchored`.
    GenesisBundleNotAnchored,
    /// `genesis_join_contested`.
    GenesisJoinContested,
    /// `void`.
    Void,
    /// `cycle`.
    Cycle,
    /// `unknown`.
    Unknown,
    /// `waiting`.
    Waiting,
    /// `version_prev_mismatch`.
    VersionPrevMismatch,
    /// `further_prev_not_newest`.
    FurtherPrevNotNewest,
    /// `holder_key_retired`.
    HolderKeyRetired,
    /// `family_key_id_changed`.
    FamilyKeyIdChanged,
    /// `recovery_commitments_not_holders`.
    RecoveryCommitmentsNotHolders,
    /// `recovery_changes_other_seat`.
    RecoveryChangesOtherSeat,
    /// `recovery_commitment_mismatch`.
    RecoveryCommitmentMismatch,
    /// `recovery_commitment_spent`.
    RecoveryCommitmentSpent,
    /// `recovery_behind_head`.
    RecoveryBehindHead,
    /// `grant_unknown`.
    GrantUnknown,
    /// `grant_bundle_void`.
    GrantBundleVoid,
    /// `grant_bundles_not_antichain`.
    GrantBundlesNotAntichain,
    /// `grant_count_short`.
    GrantCountShort,
    /// `grant_voices_not_in_force`.
    GrantVoicesNotInForce,
    /// `grant_scope_not_in_force`.
    GrantScopeNotInForce,
    /// `halt_unknown`.
    HaltUnknown,
    /// `halt_signer_not_in_force`.
    HaltSignerNotInForce,
    /// `withdrawal_head_not_held`.
    WithdrawalHeadNotHeld,
    /// `withdrawal_count_not_met`.
    WithdrawalCountNotMet,
    /// `withdrawal_bundle_void`.
    WithdrawalBundleVoid,
    /// `withdrawal_not_from_grant_bundle`.
    WithdrawalNotFromGrantBundle,
    /// `withdrawal_not_in_line`.
    WithdrawalNotInLine,
    /// `withdrawal_count_short`.
    WithdrawalCountShort,
    /// `rebind_bundle_void`.
    RebindBundleVoid,
    /// `rebind_bundle_not_in_line`.
    RebindBundleNotInLine,
    /// `rebind_count_short`.
    RebindCountShort,
    /// `grant_scope_not_this_room`.
    GrantScopeNotThisRoom,
    /// `grant_identity_not_user`.
    GrantIdentityNotUser,
    /// `grant_duty_not_this_seat`.
    GrantDutyNotThisSeat,
    /// `grantee_has_no_owner`.
    GranteeHasNoOwner,
    /// `no_root_read`.
    NoRootRead,
}

impl Why {
    /// Every reason, in the order of the type.
    pub const ALL: [Why; 41] = [
        Why::GenesisBundleMalformed,
        Why::GenesisBundleCountUnmet,
        Why::GenesisBundleSchema,
        Why::GenesisBundlePrevNotValid,
        Why::GenesisBundleNotAnchored,
        Why::GenesisJoinContested,
        Why::Void,
        Why::Cycle,
        Why::Unknown,
        Why::Waiting,
        Why::VersionPrevMismatch,
        Why::FurtherPrevNotNewest,
        Why::HolderKeyRetired,
        Why::FamilyKeyIdChanged,
        Why::RecoveryCommitmentsNotHolders,
        Why::RecoveryChangesOtherSeat,
        Why::RecoveryCommitmentMismatch,
        Why::RecoveryCommitmentSpent,
        Why::RecoveryBehindHead,
        Why::GrantUnknown,
        Why::GrantBundleVoid,
        Why::GrantBundlesNotAntichain,
        Why::GrantCountShort,
        Why::GrantVoicesNotInForce,
        Why::GrantScopeNotInForce,
        Why::HaltUnknown,
        Why::HaltSignerNotInForce,
        Why::WithdrawalHeadNotHeld,
        Why::WithdrawalCountNotMet,
        Why::WithdrawalBundleVoid,
        Why::WithdrawalNotFromGrantBundle,
        Why::WithdrawalNotInLine,
        Why::WithdrawalCountShort,
        Why::RebindBundleVoid,
        Why::RebindBundleNotInLine,
        Why::RebindCountShort,
        Why::GrantScopeNotThisRoom,
        Why::GrantIdentityNotUser,
        Why::GrantDutyNotThisSeat,
        Why::GranteeHasNoOwner,
        Why::NoRootRead,
    ];

    /// The token, exactly the string [`Reason`] carried.
    pub fn as_str(self) -> &'static str {
        match self {
            Why::GenesisBundleMalformed => "genesis_bundle_malformed",
            Why::GenesisBundleCountUnmet => "genesis_bundle_count_unmet",
            Why::GenesisBundleSchema => "genesis_bundle_schema",
            Why::GenesisBundlePrevNotValid => "genesis_bundle_prev_not_valid",
            Why::GenesisBundleNotAnchored => "genesis_bundle_not_anchored",
            Why::GenesisJoinContested => "genesis_join_contested",
            Why::Void => "void",
            Why::Cycle => "cycle",
            Why::Unknown => "unknown",
            Why::Waiting => "waiting",
            Why::VersionPrevMismatch => "version_prev_mismatch",
            Why::FurtherPrevNotNewest => "further_prev_not_newest",
            Why::HolderKeyRetired => "holder_key_retired",
            Why::FamilyKeyIdChanged => "family_key_id_changed",
            Why::RecoveryCommitmentsNotHolders => "recovery_commitments_not_holders",
            Why::RecoveryChangesOtherSeat => "recovery_changes_other_seat",
            Why::RecoveryCommitmentMismatch => "recovery_commitment_mismatch",
            Why::RecoveryCommitmentSpent => "recovery_commitment_spent",
            Why::RecoveryBehindHead => "recovery_behind_head",
            Why::GrantUnknown => "grant_unknown",
            Why::GrantBundleVoid => "grant_bundle_void",
            Why::GrantBundlesNotAntichain => "grant_bundles_not_antichain",
            Why::GrantCountShort => "grant_count_short",
            Why::GrantVoicesNotInForce => "grant_voices_not_in_force",
            Why::GrantScopeNotInForce => "grant_scope_not_in_force",
            Why::HaltUnknown => "halt_unknown",
            Why::HaltSignerNotInForce => "halt_signer_not_in_force",
            Why::WithdrawalHeadNotHeld => "withdrawal_head_not_held",
            Why::WithdrawalCountNotMet => "withdrawal_count_not_met",
            Why::WithdrawalBundleVoid => "withdrawal_bundle_void",
            Why::WithdrawalNotFromGrantBundle => "withdrawal_not_from_grant_bundle",
            Why::WithdrawalNotInLine => "withdrawal_not_in_line",
            Why::WithdrawalCountShort => "withdrawal_count_short",
            Why::RebindBundleVoid => "rebind_bundle_void",
            Why::RebindBundleNotInLine => "rebind_bundle_not_in_line",
            Why::RebindCountShort => "rebind_count_short",
            Why::GrantScopeNotThisRoom => "grant_scope_not_this_room",
            Why::GrantIdentityNotUser => "grant_identity_not_user",
            Why::GrantDutyNotThisSeat => "grant_duty_not_this_seat",
            Why::GranteeHasNoOwner => "grantee_has_no_owner",
            Why::NoRootRead => "no_root_read",
        }
    }

    /// The reason a token names; `None` for a word that is none.
    pub fn parse(s: &str) -> Option<Why> {
        match s {
            "genesis_bundle_malformed" => Some(Why::GenesisBundleMalformed),
            "genesis_bundle_count_unmet" => Some(Why::GenesisBundleCountUnmet),
            "genesis_bundle_schema" => Some(Why::GenesisBundleSchema),
            "genesis_bundle_prev_not_valid" => Some(Why::GenesisBundlePrevNotValid),
            "genesis_bundle_not_anchored" => Some(Why::GenesisBundleNotAnchored),
            "genesis_join_contested" => Some(Why::GenesisJoinContested),
            "void" => Some(Why::Void),
            "cycle" => Some(Why::Cycle),
            "unknown" => Some(Why::Unknown),
            "waiting" => Some(Why::Waiting),
            "version_prev_mismatch" => Some(Why::VersionPrevMismatch),
            "further_prev_not_newest" => Some(Why::FurtherPrevNotNewest),
            "holder_key_retired" => Some(Why::HolderKeyRetired),
            "family_key_id_changed" => Some(Why::FamilyKeyIdChanged),
            "recovery_commitments_not_holders" => Some(Why::RecoveryCommitmentsNotHolders),
            "recovery_changes_other_seat" => Some(Why::RecoveryChangesOtherSeat),
            "recovery_commitment_mismatch" => Some(Why::RecoveryCommitmentMismatch),
            "recovery_commitment_spent" => Some(Why::RecoveryCommitmentSpent),
            "recovery_behind_head" => Some(Why::RecoveryBehindHead),
            "grant_unknown" => Some(Why::GrantUnknown),
            "grant_bundle_void" => Some(Why::GrantBundleVoid),
            "grant_bundles_not_antichain" => Some(Why::GrantBundlesNotAntichain),
            "grant_count_short" => Some(Why::GrantCountShort),
            "grant_voices_not_in_force" => Some(Why::GrantVoicesNotInForce),
            "grant_scope_not_in_force" => Some(Why::GrantScopeNotInForce),
            "halt_unknown" => Some(Why::HaltUnknown),
            "halt_signer_not_in_force" => Some(Why::HaltSignerNotInForce),
            "withdrawal_head_not_held" => Some(Why::WithdrawalHeadNotHeld),
            "withdrawal_count_not_met" => Some(Why::WithdrawalCountNotMet),
            "withdrawal_bundle_void" => Some(Why::WithdrawalBundleVoid),
            "withdrawal_not_from_grant_bundle" => Some(Why::WithdrawalNotFromGrantBundle),
            "withdrawal_not_in_line" => Some(Why::WithdrawalNotInLine),
            "withdrawal_count_short" => Some(Why::WithdrawalCountShort),
            "rebind_bundle_void" => Some(Why::RebindBundleVoid),
            "rebind_bundle_not_in_line" => Some(Why::RebindBundleNotInLine),
            "rebind_count_short" => Some(Why::RebindCountShort),
            "grant_scope_not_this_room" => Some(Why::GrantScopeNotThisRoom),
            "grant_identity_not_user" => Some(Why::GrantIdentityNotUser),
            "grant_duty_not_this_seat" => Some(Why::GrantDutyNotThisSeat),
            "grantee_has_no_owner" => Some(Why::GranteeHasNoOwner),
            "no_root_read" => Some(Why::NoRootRead),
            _ => None,
        }
    }

    /// The refusal a detail is a detail of (the Constitution's token table, `manifests/refusal_tokens.tsv`, and CC
    /// 2.6.1.11's table of a malformed bundle's details); `None` for a refusal name.
    pub fn refusal_of(self) -> Option<Why> {
        match self {
            // further_prev_not_newest: a detail, as CIRISVerify returns it (the Constitution's commit after rc23-next
            // 0e80f21; that table still lists it as a refusal of its own: re-pin the table at the tag)
            Why::VersionPrevMismatch
            | Why::FurtherPrevNotNewest
            | Why::HolderKeyRetired
            | Why::FamilyKeyIdChanged
            | Why::RecoveryCommitmentsNotHolders
            | Why::RecoveryChangesOtherSeat => Some(Why::GenesisBundleMalformed),
            Why::RecoveryCommitmentMismatch | Why::RecoveryCommitmentSpent => Some(Why::GenesisBundleCountUnmet),
            _ => None,
        }
    }
}

/// The refusal a detail is a detail of, as a string: [`Why::refusal_of`] read from the token.
#[deprecated(note = "use Why::refusal_of: one reading, typed")]
pub fn detail_of(d: Reason) -> Option<Reason> {
    Why::parse(d)?.refusal_of().map(Why::as_str)
}

/// One root: its bundles, revocations, and the rows of its lane (grants and acceptance edges).
pub struct Root<'a, B: RootBundle, G: RootGrant> {
    by: BTreeMap<&'a B::Id, &'a B>,
    order: Vec<&'a B::Id>,
    revs: &'a [Revocation<B::Id, B::Key>],
    grants: BTreeMap<&'a B::Id, &'a G>,
    // the receipts of the root's acts and the host's t per act (CC 2.7.5)
    receipts: Vec<&'a G>,
    cut_of: BTreeMap<&'a B::Id, usize>,
    lane: crate::graph::Graph<'a, G>,
    // the owner maps: from every concluded bundle (read once the counts are done), and per bundle being counted, from
    // the concluded bundles in its own past (review-53's r116 K2: a row that concludes nothing merges no keys)
    own_all: RefCell<Option<BTreeMap<B::Key, B::Key>>>,
    own_at: RefCell<BTreeMap<B::Id, BTreeMap<B::Key, B::Key>>>,
    past_memo: RefCell<BTreeMap<B::Id, BTreeSet<B::Id>>>,
    counted_memo: RefCell<BTreeMap<B::Id, Result<(), Why>>>,
    void_memo: RefCell<Option<(BTreeSet<B::Id>, BTreeSet<B::Id>)>>,
}

impl<'a, B, G> Root<'a, B, G>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    /// A root over these bundles, revocations, and rows of its lane (grants and acceptance edges).
    pub fn new(bundles: &'a [B], revs: &'a [Revocation<B::Id, B::Key>], grants: &'a [G]) -> Self {
        Root {
            by: bundles.iter().map(|b| (b.id(), b)).collect(),
            order: bundles.iter().map(|b| b.id()).collect(),
            revs,
            grants: grants.iter().filter(|g| g.is_grant()).map(|g| (g.id(), g)).collect(),
            receipts: grants.iter().filter(|g| !g.acknowledges().is_empty()).collect(),
            cut_of: grants.iter().filter_map(|g| g.cut_threshold()).collect(),
            lane: crate::graph::Graph::new(grants.iter()),
            own_all: RefCell::new(None),
            own_at: RefCell::new(BTreeMap::new()),
            past_memo: RefCell::new(BTreeMap::new()),
            counted_memo: RefCell::new(BTreeMap::new()),
            void_memo: RefCell::new(None),
        }
    }

    /// The union of a holder's keys from the CONCLUDED recoveries among `ids` (the holder, the key it seats and its
    /// recovery key) and the CONCLUDED rotations among them that the old key signs; and, for the bundle being counted
    /// (`own_rotation`), its own rotation where the old key signs it (it cannot wait on its own conclusion).
    fn owner_map(&self, ids: &BTreeSet<B::Id>, own_rotation: Option<&B::Id>) -> BTreeMap<B::Key, B::Key> {
        let mut own: BTreeMap<B::Key, B::Key> = BTreeMap::new();
        fn find<K: Ord + Clone>(own: &BTreeMap<K, K>, k: &K) -> K {
            let mut k = k.clone();
            while let Some(n) = own.get(&k) {
                if *n == k {
                    break;
                }
                k = n.clone();
            }
            k
        }
        let union = |own: &mut BTreeMap<B::Key, B::Key>, a: &B::Key, b: &B::Key| {
            let (ra, rb) = (find(own, a), find(own, b));
            if ra != rb {
                let (lo, hi) = if ra < rb { (ra, rb) } else { (rb, ra) };
                own.insert(hi, lo);
            }
        };
        for i in self.order.iter().copied() {
            if !ids.contains(i) || self.counted_why(i).is_err() {
                continue;
            }
            let Some(b) = self.b(i) else { continue };
            if let Some((h, new)) = b.recovers() {
                if let Some(p) = b.prev().first().filter(|_| b.prev().len() == 1).and_then(|x| self.b(x)) {
                    let rk = Self::commitment(p, h);
                    for k in [Some(new.clone()), rk].into_iter().flatten() {
                        union(&mut own, h, &k);
                    }
                }
            }
            for (old, new) in self.signed_rotations(b) {
                union(&mut own, old, new);
            }
        }
        for (old, new) in own_rotation.and_then(|i| self.b(i)).map(|r| self.signed_rotations(r)).unwrap_or_default() {
            union(&mut own, old, new);
        }
        own
    }

    fn b(&self, i: &B::Id) -> Option<&'a B> {
        self.by.get(i).copied()
    }

    // ---- the lineage --------------------------------------------------------------------------------------
    /// The bundles in i's past (by prev), not i.
    pub fn past(&self, i: &B::Id) -> BTreeSet<B::Id> {
        if let Some(p) = self.past_memo.borrow().get(i) {
            return p.clone();
        }
        let mut out = BTreeSet::new();
        if let Some(b) = self.b(i) {
            for p in b.prev() {
                if self.by.contains_key(p) {
                    out.insert(p.clone());
                    out.extend(self.past(p));
                }
            }
        }
        self.past_memo.borrow_mut().insert(i.clone(), out.clone());
        out
    }

    fn line(&self, i: &B::Id) -> BTreeSet<B::Id> {
        let mut l = self.past(i);
        l.insert(i.clone());
        l
    }

    fn in_past(&self, a: &B::Id, b: &B::Id) -> bool {
        self.past(b).contains(a)
    }

    // ---- the count ----------------------------------------------------------------------------------------
    /// The revocations that count: a key's own rows (`by == key`, CC 2.6.1.11). A foreign one counts for nothing.
    fn own_revs(&self) -> impl Iterator<Item = &Revocation<B::Id, B::Key>> {
        self.revs.iter().filter(|r| r.by == r.key)
    }

    fn unbounded(&self) -> BTreeSet<B::Key> {
        self.own_revs().filter(|r| r.bound.is_none()).map(|r| r.key.clone()).collect()
    }

    /// The revocation row `r` has bundle `b` in its own past: a statement over `b` stands against that end (CC 2.4.1.1).
    /// The reference is `root.Root.spared`.
    fn spared(&self, r: &Revocation<B::Id, B::Key>, b: &B) -> bool {
        r.past.contains(b.id()) || r.acknowledged_first.contains(b.id())
    }

    /// A settled act was counted over bundle `b` (CC 2.4.1.1: "or a settled act was counted over it"): a counted bundle built on
    /// `b`, or a grant that names `b` and is counted over the holders of the bundles it names, each of them counted, with receipts
    /// held from n - t + 1 of the n members at `b` ([`Root::settled`]). The reference is `root.Root.settled_over`.
    fn settled_over(&self, b: &B) -> bool {
        if matches!(self.counted_memo.borrow().get(b.id()), Some(Err(Why::Cycle))) {
            return false; // `b` is being counted right now: an act over it cannot be asked yet
        }
        let built = self.order.iter().filter_map(|i| self.b(i)).any(|c| {
            if !c.prev().contains(b.id()) {
                return false;
            }
            // one being counted right now is no act yet (its answer would be asked of itself)
            let mid = matches!(self.counted_memo.borrow().get(c.id()), Some(Err(Why::Cycle)));
            !mid && self.counted_why(c.id()).is_ok()
                && self.settled(c.id(), &c.statements().iter().map(|(k, _)| k.clone()).collect::<BTreeSet<_>>(), b)
        });
        built
            || self.grants.values().any(|g| {
                g.bundles().contains(b.id())
                    && g.bundles().iter().all(|n| self.counted_why(n).is_ok())
                    && self.counted_over(g.signers(), g.bundles())
                    && self.settled(g.id(), &g.signers().iter().cloned().collect(), b)
            })
    }

    /// `act` is settled at `head`: receipts held from n - t + 1 of the n members at the head, t the host's fact
    /// ([`RootGrant::cut_threshold`]; none: not settled). The members are the holders `head` seats that are not ended; a holder
    /// is counted once (owner class), and a receipt by a signer of the act (`signed`) keeps nothing (CC 2.7.5, CC 2.7.3). The
    /// reference is `root.Root.settled`.
    fn settled(&self, act: &B::Id, signed: &BTreeSet<B::Key>, head: &B) -> bool {
        let Some(&t) = self.cut_of.get(act) else { return false };
        let members = self.live(head.holders().iter().cloned());
        let n = members.len();
        if t < 1 || t > n {
            return false;
        }
        let out = self.owners(signed.iter());
        let got: BTreeSet<B::Key> = self
            .receipts
            .iter()
            .filter(|r| {
                r.acknowledges().contains(act) && members.contains(r.signer()) && !out.contains(&self.owner(r.signer()))
            })
            .map(|r| self.owner(r.signer()))
            .collect();
        got.len() > n - t
    }

    /// Key `k` is out of the holders the count of `b` is taken over: revoked with no bound, and its statement on `b` (among
    /// `voices`, those of `b`) is not a voice that stands (every such revocation spares `b`). "A voice that stands counts in that
    /// row's count, and its holder is among those the count is taken over" (CC 2.4.1.1). The reference is `root.Root.ended_at`.
    fn ended_in(&self, k: &B::Key, b: &B, voices: &BTreeSet<B::Key>, settled: bool) -> bool {
        self.unbounded().contains(k)
            && !(voices.contains(k)
                && self
                    .own_revs()
                    .filter(|r| &r.key == k && r.bound.is_none())
                    .all(|r| self.spared(r, b) || (settled && self.settled_over(b))))
    }

    /// [`Root::live`], for the count of `b`: a holder whose voice on `b` stands stays among those the count is taken over.
    /// The reference is `root.Root.live_at`.
    fn live_at(&self, hs: impl IntoIterator<Item = B::Key>, b: &B) -> BTreeSet<B::Key> {
        let v = self.voices(b);
        hs.into_iter().filter(|k| !self.ended_in(k, b, &v, false)).collect()
    }

    /// The keys whose statement on `b` counts as the holder's say: [`Root::voices`], less a key that is out of the holders
    /// `b`'s count is taken over. Read by rule 6's double signers as the count reads it. The reference is
    /// `root.Root.counting_voices`.
    fn counting_voices(&self, b: &B, settled: bool) -> BTreeSet<B::Key> {
        let v = self.voices_s(b, settled);
        if b.prev().is_empty() {
            return v;
        }
        v.iter().filter(|k| !self.ended_in(k, b, &v, settled)).cloned().collect()
    }

    fn live(&self, hs: impl IntoIterator<Item = B::Key>) -> BTreeSet<B::Key> {
        let un = self.unbounded();
        hs.into_iter().filter(|k| !un.contains(k)).collect()
    }

    /// The keys whose statement on b counts: iat agreeing, not voided by a bound.
    fn voices(&self, b: &B) -> BTreeSet<B::Key> {
        self.voices_s(b, false)
    }

    /// [`Root::voices`]; with `settled`, a settled act counted over `b` spares as well ([`Root::settled_over`]), for every
    /// reader. The reference is `root.Root.voices(b, settled)`.
    fn voices_s(&self, b: &B, settled: bool) -> BTreeSet<B::Key> {
        let mut out = BTreeSet::new();
        for (k, iat) in b.statements() {
            if *iat != b.iat() {
                continue; // Invalid on its own
            }
            // the effective bound is the minimum across a key's revocations (CC 2.4.1.1, `revoked_after`): the
            // statement counts only on a bundle at or before every bound. The first bundle's count stands against
            // any bound (CC 2.6.1.11)
            // a revocation that has b in its own past spares the statement, bounded or not (CC 2.4.1.1)
            let first = b.prev().is_empty();
            let stands = self.own_revs().filter(|r| &r.key == k).filter_map(|r| r.bound.as_ref().map(|x| (r, x))).all(
                |(r, x)| {
                    (self.by.contains_key(x) && self.line(x).contains(b.id()))
                        || self.spared(r, b)
                        || (settled && self.settled_over(b))
                },
            );
            if !first && !stands {
                continue; // after the bound
            }
            out.insert(k.clone());
        }
        out
    }

    /// Why b is Invalid or waits, by the text's tokens (CC 2.6.1.11, CC 3.2), or None: a refusal name, or a detail
    /// ([`detail_of`]), which [`Root::counted`] reports under its refusal name and [`Root::refusal`] gives apart.
    fn inconsistency(&self, b: &B) -> Option<Why> {
        let ps: Vec<&B> = b.prev().iter().filter_map(|p| self.b(p)).collect();
        if ps.len() != b.prev().len() {
            return Some(Why::Waiting); // one not held: the verdict Waiting, no token ([`Root::waits_on`])
        }
        let rk: BTreeSet<&B::Key> = b.recovery().iter().map(|(h, _)| h).collect();
        let hk: BTreeSet<&B::Key> = b.holders().iter().collect();
        if rk != hk {
            return Some(Why::RecoveryCommitmentsNotHolders); // a detail of genesis_bundle_malformed
        }
        // CC 2.6.1.13: a `suites` member with a kind that has no suite is a schema fault, whatever it extends
        if b.suites().is_some_and(|s| !s.well_formed()) {
            return Some(Why::GenesisBundleSchema);
        }
        if ps.is_empty() {
            return None;
        }
        let top = ps.iter().map(|p| p.version()).max().unwrap_or(0);
        if b.version() != top + 1 {
            return Some(Why::VersionPrevMismatch);
        }
        if !ps.iter().all(|p| p.family() == b.family()) {
            return Some(Why::FamilyKeyIdChanged);
        }
        if ps.len() >= 2 {
            // the join's wire: refs.prev is the greatest version, least id among equals; refs.further_prev the
            // rest; a named predecessor in the lineage past of another is Invalid
            let first = ps.iter().min_by(|x, y| (y.version(), x.id()).cmp(&(x.version(), y.id())));
            if first.map(|q| q.id()) != Some(&b.prev()[0]) {
                return Some(Why::VersionPrevMismatch);
            }
            if b.prev().iter().any(|a| b.prev().iter().any(|c| self.in_past(a, c))) {
                return Some(Why::FurtherPrevNotNewest);
            }
        }
        // a join inherits the union of its branches, and any later bundle reads its predecessors' lines: a key retired
        // by a counted recovery or left by a routine rotation on any of them stays so; seating a holder at it is
        // Invalid, holder_key_retired. The holder comes back only under a new key
        let retired = self.retired(b.prev());
        let left = self.left(b.prev());
        if b.holders().iter().any(|k| retired.contains(k) || left.contains(k)) {
            return Some(Why::HolderKeyRetired);
        }
        None
    }

    /// The keys retired across the branches of `prevs`: every key a recovery in their lines rotated out. A join
    /// inherits the union, and revives nothing.
    fn retired(&self, prevs: &[B::Id]) -> BTreeSet<B::Key> {
        let mut out = BTreeSet::new();
        for p in prevs {
            for x in self.line(p) {
                if let Some((h, _)) = self.b(&x).and_then(|q| q.recovers()) {
                    out.insert(h.clone());
                }
            }
        }
        out
    }

    /// The recovery commitments spent across the branches of `prevs`: for each recovery in their lines, the
    /// commitment its predecessor carried for the holder it recovers.
    fn spent(&self, prevs: &[B::Id]) -> BTreeSet<B::Key> {
        let mut out = BTreeSet::new();
        for p in prevs {
            for x in self.line(p) {
                let Some(q) = self.b(&x) else { continue };
                let Some((h, _)) = q.recovers() else { continue };
                if q.prev().len() != 1 {
                    continue;
                }
                if let Some(c) = self.b(&q.prev()[0]).and_then(|pq| Self::commitment(pq, h)) {
                    out.insert(c);
                }
            }
        }
        out
    }

    /// `b`'s routine rotations where the old key signs `b`: the one reading of [`RootBundle::rotates`], for the owner
    /// map and for the keys left (review-53's K5: a removal declaring a rotation without the old key's statement
    /// leaves no key). Each pair is read alone: a malformed one links no keys and the others still count.
    fn signed_rotations<'b>(&self, b: &'b B) -> Vec<(&'b B::Key, &'b B::Key)> {
        let voices = self.voices(b);
        b.rotates()
            .iter()
            .map(|(old, new)| (old, new))
            .filter(|(old, _)| voices.contains(*old))
            .filter(|r| self.rotation_shaped(b, *r))
            .collect()
    }

    /// A rotation has the shape of one (0.5.2, CIRISKernel#63): the old key a predecessor seats and `b` does not, the
    /// new key `b` seats and no predecessor does. A declared rotation onto a key a predecessor already seats (another
    /// holder's) is a removal, and links no keys.
    fn rotation_shaped(&self, b: &B, (old, new): (&B::Key, &B::Key)) -> bool {
        let ps: Vec<&B> = b.prev().iter().filter_map(|p| self.b(p)).collect();
        old != new
            && !b.holders().contains(old)
            && b.holders().contains(new)
            && ps.iter().any(|p| p.holders().contains(old))
            && !ps.iter().any(|p| p.holders().contains(new))
    }

    /// One of `b`'s signed rotations moves holder `k` (under the key `k`) to a new key: `b` keeps that holder, it does
    /// not remove it (CC 2.6.1.11: a later bundle seats a holder at a new key where the holder's statement under its
    /// current key counts in it).
    fn rotates_holder(&self, b: &B, k: &B::Key) -> bool {
        self.signed_rotations(b).into_iter().any(|(old, _)| old == k)
    }

    /// The fold's holder identity at `tips`: keys are one holder where a signed rotation of a concluded bundle on the
    /// tips' lines links them (routine rotations only; a recovery keeps its own reading in the fold). The map from a
    /// key toward its holder's least key ([`Root::find_in`]).
    /// `recoveries`: a counted recovery on the lines links the key it replaces and the key it seats as well; only the
    /// common holders of tips whose charters differ ask for it ([`Root::fold`]: "A holder that one tip recovered is
    /// common too", CC 3.2 T6). The reference is `root.Root.holder_ident(recoveries=...)`.
    fn holder_ident(&self, tips: &[B::Id]) -> BTreeMap<B::Key, B::Key> {
        self.holder_ident_with(tips, false)
    }

    fn holder_ident_with(&self, tips: &[B::Id], recoveries: bool) -> BTreeMap<B::Key, B::Key> {
        let lines: BTreeSet<B::Id> = tips.iter().flat_map(|t| self.line(t)).collect();
        let mut own: BTreeMap<B::Key, B::Key> = BTreeMap::new();
        for i in self.order.iter().copied() {
            if !lines.contains(i) || self.counted_why(i).is_err() {
                continue;
            }
            let mut links = self.b(i).map(|b| self.signed_rotations(b)).unwrap_or_default();
            if recoveries {
                links.extend(self.b(i).and_then(|b| b.recovers()));
            }
            for (old, new) in links {
                let (ra, rb) = (Self::find_in(&own, old), Self::find_in(&own, new));
                if ra != rb {
                    let (lo, hi) = if ra < rb { (ra, rb) } else { (rb, ra) };
                    own.insert(hi, lo);
                }
            }
        }
        own
    }

    /// The voices among `held` (the holders in force at `tips`, as keys) are a strict majority of them, counted by
    /// holder: the keys of one holder ([`Root::holder_ident`]) are one (0.5.2). Wherever the text counts a strict
    /// majority of a root's holders, the count also needs `min(2, seats)` distinct voices (CC 2.6.1.11, 4.5.13; 0.6.13
    /// ruling): `seats` the keys the fold LISTS before `live()` (counted by holder), never derived from `held`.
    fn majority<'k>(
        &self,
        voices: impl IntoIterator<Item = &'k B::Key>,
        held: &BTreeSet<B::Key>,
        seats: &BTreeSet<B::Key>,
        tips: &[B::Id],
    ) -> bool
    where
        B::Key: 'k,
    {
        let idn = self.holder_ident_with(tips, true);
        let hs: BTreeSet<B::Key> = held.iter().map(|k| Self::find_in(&idn, k)).collect();
        let vs: BTreeSet<B::Key> =
            voices.into_iter().filter(|k| held.contains(*k)).map(|k| Self::find_in(&idn, k)).collect();
        let listed: BTreeSet<B::Key> = seats.iter().map(|k| Self::find_in(&idn, k)).collect();
        2 * vs.len() > hs.len() && vs.len() >= core::cmp::min(2, listed.len())
    }

    /// The holder a key is at `tips`, as the fold and the grant counts read it: its holder's least key, linked by the
    /// signed rotations of the concluded bundles on the tips' lines (0.5.2). Beside an open sibling bundle a holder
    /// one tip rotated is in force under two keys ([`Root::in_force`]); a caller counting holders counts these.
    pub fn holder_at(&self, k: &B::Key, tips: &[B::Id]) -> B::Key {
        Self::find_in(&self.holder_ident_with(tips, true), k)
    }

    /// The keys a routine rotation left across the branches of `prevs`: each key a bundle in their lines rotated a
    /// holder away from ([`RootBundle::rotates`]).
    fn left(&self, prevs: &[B::Id]) -> BTreeSet<B::Key> {
        let mut out = BTreeSet::new();
        for p in prevs {
            for x in self.line(p) {
                for (old, _) in self.b(&x).map(|q| self.signed_rotations(q)).unwrap_or_default() {
                    out.insert(old.clone());
                }
            }
        }
        out
    }

    /// b's count on `voices`: one predecessor, a strict majority of its live holders; a JOIN, a strict majority of
    /// EACH named predecessor's live holders, each voice a key that predecessor seats under the same key, less the
    /// keys retired across its branches, whatever the charters. `within`: only these holders (the fold's).
    fn meets(&self, b: &B, voices: &BTreeSet<B::Key>, within: Option<&BTreeSet<B::Key>>) -> bool {
        self.meets_with(b, voices, within, None, true)
    }

    /// [`Root::meets`], with `consent` the voices read for the holders that must sign `b` (default: `voices`).
    fn meets_with(
        &self,
        b: &B,
        voices: &BTreeSet<B::Key>,
        within: Option<&BTreeSet<B::Key>>,
        consent: Option<&BTreeSet<B::Key>>,
        floor: bool,
    ) -> bool {
        let cv = consent.unwrap_or(voices);
        let prevs = b.prev();
        if prevs.is_empty() {
            return false;
        }
        let gone = if prevs.len() >= 2 { self.retired(prevs) } else { BTreeSet::new() };
        prevs.iter().all(|p| {
            let Some(q) = self.b(p) else { return false };
            let base: BTreeSet<B::Key> = self
                .live_at(q.holders().iter().cloned(), b)
                .into_iter()
                .filter(|k| !gone.contains(k) && within.is_none_or(|w| w.contains(k)))
                .collect();
            floor_met(voices.intersection(&base).count(), base.len(), q.holders(), floor)
            // each holder a later bundle adds signs it too, as does each holder whose recovery commitment it changes (CC
            // 2.6.1.11, "How a bundle is counted"; a join reads it over each predecessor)
            // a bounded settler adds nobody: it states nothing of its own and names which contested sibling stands, whose
            // added holders consented by signing it; it needs exactly its own count (the Constitution's ruling)
        }) && (self.bounded_settler(b) || self.join_signers(b).iter().all(|(_, ks)| ks.iter().any(|k| cv.contains(k))))
    }

    /// The holders of later bundle `b` that must sign it beside its predecessors' majorities, each with the keys its
    /// statement may be under (CC 2.6.1.11, "How a bundle is counted": "Each holder it adds signs it too, as does each
    /// holder whose recovery commitment it changes", for every later bundle; a join reads both over each predecessor):
    /// a holder no named predecessor seats, under its own key; a holder whose recovery commitment in `b` differs from
    /// the one any named predecessor seating it carries, under a key some predecessor seats it at and no recovery in
    /// `b`'s branches retired. So after a recovery on one branch, a join carries the recovered holder's voice. In
    /// `b`'s holder order. A recovery is the exception to the count, and is never read here.
    pub fn join_signers(&self, b: &B) -> Vec<(B::Key, BTreeSet<B::Key>)> {
        let prevs = b.prev();
        let gone = self.retired(prevs);
        let mut out = Vec::new();
        for h in b.holders() {
            let at: Vec<(&B, &B::Key)> = prevs
                .iter()
                .filter_map(|p| self.b(p))
                .flat_map(|p| {
                    p.holders()
                        .iter()
                        .filter(|k| self.owner_at(k, b.id()) == self.owner_at(h, b.id()))
                        .map(move |k| (p, k))
                })
                .collect();
            if at.is_empty() {
                out.push((h.clone(), BTreeSet::from([h.clone()])));
            } else if at.iter().any(|(p, k)| Self::commitment(p, k) != Self::commitment(b, h)) {
                out.push((h.clone(), at.iter().map(|(_, k)| (*k).clone()).filter(|k| !gone.contains(k)).collect()));
            }
        }
        out
    }

    /// A join contested by a rival: a concluded join of the same predecessors under another charter, neither in
    /// the other's past. Joins that do not fold with each other may not both stand. Two successors of one bundle
    /// are no joins and fold as tips; two joins under the same charter fold as any tips do.
    fn contested_join(&self, i: &B::Id) -> bool {
        let Some(b) = self.b(i) else { return false };
        if b.prev().len() < 2 || self.counted_why(i).is_err() {
            return false;
        }
        let ps: BTreeSet<&B::Id> = b.prev().iter().collect();
        self.by.values().any(|x| {
            x.id() != i
                && x.prev().len() >= 2
                && x.prev().iter().collect::<BTreeSet<_>>() == ps
                && x.charter() != b.charter()
                && !self.in_past(x.id(), i)
                && !self.in_past(i, x.id())
                && self.counted_why(x.id()).is_ok()
        })
    }

    /// The live holders whose statements on b are voices: its predecessor's; a join's, each named predecessor's
    /// (the union, less the keys retired across its branches; its count is per predecessor, `meets`).
    fn base(&self, b: &B) -> BTreeSet<B::Key> {
        let ps: Vec<&B> = b.prev().iter().filter_map(|p| self.b(p)).collect();
        match ps.len() {
            0 => BTreeSet::new(),
            1 => self.live_at(ps[0].holders().iter().cloned(), b),
            _ => {
                let gone = self.retired(b.prev());
                self.live_at(ps.iter().flat_map(|p| p.holders().iter().cloned()), b)
                    .into_iter()
                    .filter(|k| !gone.contains(k))
                    .collect()
            }
        }
    }

    fn commitment(p: &B, h: &B::Key) -> Option<B::Key> {
        p.recovery().iter().find(|(x, _)| x == h).map(|(_, r)| r.clone())
    }

    /// A holder's own key recovery: None where b is none.
    fn recovery_ok(&self, b: &B) -> Option<Result<(), Why>> {
        let (h, new) = b.recovers()?;
        if b.prev().len() != 1 {
            return Some(Err(Why::RecoveryChangesOtherSeat));
        }
        let p = self.b(&b.prev()[0])?;
        let Some(rk) = Self::commitment(p, h) else { return Some(Err(Why::RecoveryCommitmentMismatch)) };
        if !b.statements().iter().any(|(k, iat)| *k == rk && *iat == b.iat()) {
            return Some(Err(Why::RecoveryCommitmentMismatch));
        }
        // a recovery behind a bundle its holder signed (as a holder, under either key; `behind`: its prev strictly in
        // the past of what that bundle extends, so a sibling on the same predecessor is a fork, both valid) concludes
        // nothing
        let behind_head = self.by.values().any(|x| {
            x.id() != b.id()
                && !self.in_past(b.id(), x.id())
                && x.recovers().is_none()
                && self.behind(b, x)
                && x.statements().iter().any(|(k, _)| self.owner_at(k, b.id()) == self.owner_at(h, b.id()))
        });
        if behind_head {
            return Some(Err(Why::RecoveryBehindHead));
        }
        let want: Vec<B::Key> = p.holders().iter().map(|k| if k == h { new.clone() } else { k.clone() }).collect();
        let others = |r: &[(B::Key, B::Key)], skip: &B::Key| -> BTreeSet<(B::Key, B::Key)> {
            r.iter().filter(|(k, _)| k != skip).cloned().collect()
        };
        // compared as sets (0.5.1): no order is asked of a store
        let same = same_set(b.holders(), &want)
            && same_set(b.seats(), p.seats())
            && b.charter() == p.charter()
            && b.suites() == p.suites()
            && others(b.recovery(), new) == others(p.recovery(), h);
        if !same {
            return Some(Err(Why::RecoveryChangesOtherSeat));
        }
        for x in self.past(b.id()) {
            let q = self.b(&x)?;
            if let Some((qh, _)) = q.recovers() {
                if self.b(&q.prev()[0]).and_then(|qp| Self::commitment(qp, qh)).as_ref() == Some(&rk) {
                    return Some(Err(Why::RecoveryCommitmentSpent));
                }
            }
        }
        Some(Ok(()))
    }

    /// The bundle's own count, its predecessors concluded; refused, the refusal NAME (the detail, where the token
    /// table gives the refusal one, is [`Root::refusal`]'s).
    pub fn counted_why(&self, i: &B::Id) -> Result<(), Why> {
        self.counted_raw(i).map_err(|why| why.refusal_of().unwrap_or(why))
    }

    /// [`Root::counted_why`] as the token string: one reading, two shapes.
    #[deprecated(note = "use Root::counted_why: one reading, typed")]
    pub fn counted(&self, i: &B::Id) -> Result<(), Reason> {
        self.counted_why(i).map_err(Why::as_str)
    }

    /// The predecessors bundle `i` names that are not held: it is Waiting on them (CC 2.6.1.11, the order of
    /// verification, step 3). Empty where it waits on none; [`Root::counted`] gives `waiting` (the verdict, no token).
    pub fn waits_on(&self, i: &B::Id) -> Vec<B::Id> {
        self.b(i).map(|b| b.prev().iter().filter(|p| self.b(p).is_none()).cloned().collect()).unwrap_or_default()
    }

    /// None where bundle `i` counts; else its refusal name and its detail, the detail None where the refusal carries
    /// none: a malformed bundle's (`genesis_bundle_malformed`, `version_prev_mismatch`), a recovery's statement that
    /// does not count (`genesis_bundle_count_unmet`, `recovery_commitment_mismatch`), as the Constitution's token
    /// table names them; `further_prev_not_newest` and `holder_key_retired` are details of the malformed bundle.
    pub fn refusal_why(&self, i: &B::Id) -> Option<(Why, Option<Why>)> {
        let why = self.counted_raw(i).err()?;
        Some(match why.refusal_of() {
            Some(name) => (name, Some(why)),
            None => (why, None),
        })
    }

    /// [`Root::refusal_why`] as the token strings: one reading, two shapes.
    #[deprecated(note = "use Root::refusal_why: one reading, typed")]
    pub fn refusal(&self, i: &B::Id) -> Option<(Reason, Option<Reason>)> {
        self.refusal_why(i).map(|(n, d)| (n.as_str(), d.map(Why::as_str)))
    }

    fn counted_raw(&self, i: &B::Id) -> Result<(), Why> {
        if let Some(c) = self.counted_memo.borrow().get(i) {
            return *c;
        }
        self.counted_memo.borrow_mut().insert(i.clone(), Err(Why::Cycle));
        let out = match self.b(i) {
            None => Err(Why::Unknown),
            Some(b) => self.counted_of(b),
        };
        self.counted_memo.borrow_mut().insert(i.clone(), out);
        out
    }

    fn counted_of(&self, b: &B) -> Result<(), Why> {
        if let Some(why) = self.inconsistency(b) {
            return Err(why);
        }
        if b.prev().iter().any(|p| self.counted_why(p).is_err()) {
            return Err(Why::GenesisBundlePrevNotValid);
        }
        let v = self.voices(b);
        if b.prev().is_empty() {
            let all = !b.holders().is_empty() && b.holders().iter().all(|k| v.contains(k));
            return if all { Ok(()) } else { Err(Why::GenesisBundleCountUnmet) };
        }
        if let Some(r) = self.recovery_ok(b) {
            return r;
        }
        // a recovery commitment spent on any branch stays so: a later bundle (a join included) carrying it for a holder
        // concludes nothing, genesis_bundle_count_unmet with the detail recovery_commitment_spent
        let spent = self.spent(b.prev());
        if b.recovery().iter().any(|(_, c)| spent.contains(c)) {
            return Err(Why::RecoveryCommitmentSpent);
        }
        if self.bounded_settler(b) {
            // the bounded settler (the ruling on the genesis stall): counted over the head's holders who have a say
            // there, rule 6's double signers at that head (over the siblings it names) out of the base for this one
            // count, by strict majority of them. Each sibling it can choose was already signed by a strict
            // majority, so the reduced base only decides which majority-signed bundle stands, and a holder cannot be
            // made a double signer against its will. Every holder double-signed: an empty base, nothing settles.
            // Its target must be one of the CONTESTED siblings at that head that concluded on its own count, else it
            // concludes nothing (a target that did not conclude would wipe the head).
            let kids = self.head_successors(b.prev());
            let target = b.settles().and_then(|x| kids.iter().copied().find(|k| k.id() == x));
            let Some(x) = target else { return Err(Why::GenesisBundleCountUnmet) };
            if !kids.iter().any(|c| self.siblings(x, c) && (self.cuts_kept(x, c) || self.cuts_kept(c, x))) {
                return Err(Why::GenesisBundleCountUnmet);
            }
            // the double signers at that head, over every successor there that concluded (one base per head: two
            // settlers toward different siblings cannot both conclude, whatever order they are read in)
            let ds = self.double_signers_at(&kids, Some(b.id()));
            let p: BTreeSet<B::Id> = b.prev().iter().cloned().collect();
            let none = BTreeSet::new();
            let mut d: BTreeSet<B::Key> = ds.get(&p).unwrap_or(&none).clone();
            d.extend(self.settler_double_signers(b.prev(), Some(b.id())));
            let head = self.b(&b.prev()[0]).map(|h| h.holders().to_vec()).unwrap_or_default();
            let base: BTreeSet<B::Key> =
                self.live(head).into_iter().filter(|k| !d.contains(&self.owner_at(k, b.id()))).collect();
            return if !base.is_empty() && self.meets_with(b, &v, Some(&base), None, false) {
                Ok(())
            } else {
                Err(Why::GenesisBundleCountUnmet)
            };
        }
        if self.meets(b, &v, None) {
            Ok(())
        } else {
            Err(Why::GenesisBundleCountUnmet)
        }
    }

    /// Rule 6 read over settlers: the holders (owner classes) that signed two bounded settlers at head `prev` naming
    /// different siblings. Such a holder has no say in settling that head: both its settler signatures count for
    /// nothing.
    /// The successors at head `prev` that concluded on their own count, settlers apart, in id order.
    fn head_successors(&self, prev: &[B::Id]) -> Vec<&'a B> {
        self.by
            .values()
            .copied()
            .filter(|x| same_set(x.prev(), prev) && !self.bounded_settler(x) && self.counted_why(x.id()).is_ok())
            .collect()
    }

    fn settler_double_signers(&self, prev: &[B::Id], at: Option<&B::Id>) -> BTreeSet<B::Key> {
        let ss: Vec<&B> =
            self.by.values().copied().filter(|x| same_set(x.prev(), prev) && self.bounded_settler(x)).collect();
        let mut out = BTreeSet::new();
        for a in &ss {
            for c in &ss {
                if a.settles() != c.settles() {
                    let oc: BTreeSet<B::Key> = self.voices(c).iter().map(|k| self.owner_opt(k, at)).collect();
                    out.extend(self.voices(a).iter().map(|k| self.owner_opt(k, at)).filter(|k| oc.contains(k)));
                }
            }
        }
        out
    }

    /// A settler at a head that names one contested sibling there ([`RootBundle::settles`]) as the one that stands
    /// and states nothing of its own: its holders, seats, charter and recovery commitments are that sibling's. One
    /// stating anything else is counted over the full base, as any bundle is.
    pub fn bounded_settler(&self, b: &B) -> bool {
        let Some(x) = b.settles().and_then(|x| self.b(x)) else { return false };
        // it states something of its own: holders, seats, charter or recovery commitments not the sibling's
        // compared as sets (0.5.1): no order is asked of a store
        let states = !same_set(x.holders(), b.holders())
            || !same_set(x.seats(), b.seats())
            || x.charter() != b.charter()
            || !same_set(x.recovery(), b.recovery());
        b.prev().len() == 1 && same_set(x.prev(), b.prev()) && b.names().contains(x.id()) && !states
    }

    fn concluded(&self) -> Vec<&'a B> {
        self.order.iter().filter(|i| self.counted_why(i).is_ok()).filter_map(|i| self.b(i)).collect()
    }

    // ---- S'' and T on a forked bundle ----------------------------------------------------------------------
    /// b is behind c: every bundle b extends is strictly in the past of a bundle c extends, b not in c's past.
    fn behind(&self, b: &B, c: &B) -> bool {
        if c.id() == b.id() || self.in_past(b.id(), c.id()) || b.prev().is_empty() {
            return false;
        }
        let mut cp: BTreeSet<B::Id> = BTreeSet::new();
        for p in c.prev() {
            cp.extend(self.line(p));
        }
        b.prev().iter().all(|p| cp.contains(p) && !c.prev().contains(p))
    }

    /// The holder a key speaks for: a holder's key, its recovery key, and the key a recovery or a rotation seats are
    /// one voice, read from every concluded bundle (once the counts are done).
    fn owner(&self, k: &B::Key) -> B::Key {
        if self.own_all.borrow().is_none() {
            let ids: BTreeSet<B::Id> = self.concluded().into_iter().map(|b| b.id().clone()).collect();
            let m = self.owner_map(&ids, None);
            *self.own_all.borrow_mut() = Some(m);
        }
        let g = self.own_all.borrow();
        Self::find_in(g.as_ref().expect("just built"), k)
    }

    /// [`Root::owner`] as bundle `at` reads it while it is counted: from the concluded bundles in its own past, and
    /// its own rotation where the old key signs it.
    fn owner_at(&self, k: &B::Key, at: &B::Id) -> B::Key {
        if !self.own_at.borrow().contains_key(at) {
            let m = self.owner_map(&self.past(at), Some(at));
            self.own_at.borrow_mut().insert(at.clone(), m);
        }
        let g = self.own_at.borrow();
        Self::find_in(&g[at], k)
    }

    /// [`Root::owner_at`] where `at` is given, [`Root::owner`] otherwise.
    fn owner_opt(&self, k: &B::Key, at: Option<&B::Id>) -> B::Key {
        match at {
            Some(a) => self.owner_at(k, a),
            None => self.owner(k),
        }
    }

    fn find_in(own: &BTreeMap<B::Key, B::Key>, k: &B::Key) -> B::Key {
        let mut k = k.clone();
        while let Some(n) = own.get(&k) {
            if *n == k {
                break;
            }
            k = n.clone();
        }
        k
    }

    fn owners<'k>(&self, ks: impl IntoIterator<Item = &'k B::Key>) -> BTreeSet<B::Key>
    where
        B::Key: 'k,
    {
        ks.into_iter().map(|k| self.owner(k)).collect()
    }

    /// b's counted voices, as the holders they speak for: a recovery's is the recovering holder.
    fn voices_of(&self, b: &B) -> BTreeSet<B::Key> {
        if let Some((h, _)) = b.recovers() {
            return BTreeSet::from([self.owner(h)]);
        }
        let base: BTreeSet<B::Key> =
            if b.prev().is_empty() { b.holders().iter().cloned().collect() } else { self.base(b) };
        self.owners(self.voices(b).intersection(&base))
    }

    /// Why bundle `i` is void, where it is: `genesis_join_contested` for a join a rival under another charter
    /// contests (the text's report token, CC 3.2), `void` otherwise; None where it is not void.
    pub fn void_why(&self, i: &B::Id) -> Option<Why> {
        if !self.void().contains(i) {
            return None;
        }
        Some(if self.contested_join(i) { Why::GenesisJoinContested } else { Why::Void })
    }

    /// [`Root::void_why`] as the token string: one reading, two shapes.
    #[deprecated(note = "use Root::void_why: one reading, typed")]
    pub fn void_reason(&self, i: &B::Id) -> Option<Reason> {
        self.void_why(i).map(Why::as_str)
    }

    /// S'' and T: the bundles void (and contested recoveries).
    pub fn void(&self) -> BTreeSet<B::Id> {
        self.void_and_contested().0
    }

    /// The void, and of it the contested bundles (a forked join's joins, a double recovery's recoveries), which
    /// leave a reader that acknowledged them at the bundles they extend.
    fn void_and_contested(&self) -> (BTreeSet<B::Id>, BTreeSet<B::Id>) {
        if let Some(v) = self.void_memo.borrow().as_ref() {
            return v.clone();
        }
        let v = self.void_of();
        *self.void_memo.borrow_mut() = Some(v.clone());
        v
    }

    /// Built on: void, but a join: a join is judged by its own count (a strict majority of each named predecessor's
    /// live holders) and its payload states its holders, seats and charter outright, so a void predecessor it names
    /// does not stop it and is not revived.
    fn close(&self, cs: &[&'a B], tv: &mut BTreeSet<B::Id>) {
        loop {
            let mut changed = false;
            for c in cs {
                if tv.contains(c.id()) || !c.prev().iter().any(|p| tv.contains(p)) {
                    continue;
                }
                if c.prev().len() >= 2 {
                    continue; // a join is judged by its own count, and heals the fork
                }
                tv.insert(c.id().clone());
                changed = true;
            }
            if !changed {
                break;
            }
        }
    }

    fn void_of(&self) -> (BTreeSet<B::Id>, BTreeSet<B::Id>) {
        let mut contest: BTreeSet<B::Id> = BTreeSet::new();
        let cs = self.concluded();
        let forked = |b: &B| {
            let first = b.prev().is_empty(); // a recovery is no exemption
                                             // a bounded settler states nothing of its own: it decides its head, and is no fork of the lines on it
            if first || self.bounded_settler(b) {
                return false;
            }
            let v = self.voices_of(b);
            !v.is_empty()
                && v.iter().all(|k| cs.iter().any(|c| self.owners(&self.voices(c)).contains(k) && self.behind(b, c)))
        };
        let out: Vec<&B> = cs.iter().copied().filter(|b| forked(b)).collect();
        let mut tv: BTreeSet<B::Id> = BTreeSet::new();
        for b in &out {
            let i = b.id();
            let mem = self.owners(&self.base(b));
            let beh: Vec<&B> = cs.iter().copied().filter(|c| self.behind(b, c)).collect();
            let fp = self.line(&b.prev()[0]);
            let mut chain: BTreeSet<B::Id> = BTreeSet::new();
            let mut todo: Vec<B::Id> = beh.iter().map(|c| c.id().clone()).collect();
            while let Some(x) = todo.pop() {
                if chain.contains(&x) || fp.contains(&x) || !self.by.contains_key(&x) {
                    continue;
                }
                todo.extend(self.b(&x).map(|q| q.prev().to_vec()).unwrap_or_default());
                chain.insert(x);
            }
            let mut km: BTreeSet<B::Key> = BTreeSet::new();
            let mut ko: BTreeSet<B::Key> = BTreeSet::new();
            for c in &cs {
                let pc = self.past(c.id());
                let mine = (c.id() == i || pc.contains(i)) && !beh.iter().any(|x| pc.contains(x.id()));
                let other = c.id() != i
                    && !pc.contains(i)
                    && (chain.contains(c.id()) || beh.iter().any(|x| pc.contains(x.id())));
                let vs: BTreeSet<B::Key> = self.voices_of(c).intersection(&mem).cloned().collect();
                if mine {
                    km.extend(vs);
                } else if other {
                    ko.extend(vs);
                }
            }
            if ko.difference(&km).count() > km.difference(&ko).count() {
                tv.insert(i.clone());
            }
        }
        self.close(&cs, &mut tv);
        // two recoveries of one seat, neither in the other's past: settled by T between them (of the live holders at
        // their predecessor, those who built only on one recovery's line); short of the most, void; a tie at the
        // most is contested, and neither replaces the seat until a bundle names both
        let recs: Vec<&B> = cs.iter().copied().filter(|c| c.recovers().is_some() && !tv.contains(c.id())).collect();
        let seat = |c: &B| (c.prev()[0].clone(), c.recovers().map(|(h, _)| h.clone()));
        let mut groups: BTreeMap<(B::Id, Option<B::Key>), BTreeSet<B::Id>> = BTreeMap::new();
        for c in &recs {
            let rivals: Vec<B::Id> = recs
                .iter()
                .filter(|x| {
                    x.id() != c.id()
                        && seat(x) == seat(c)
                        && !self.in_past(x.id(), c.id())
                        && !self.in_past(c.id(), x.id())
                })
                .map(|x| x.id().clone())
                .collect();
            if !rivals.is_empty() {
                let g = groups.entry(seat(c)).or_default();
                g.extend(rivals);
                g.insert(c.id().clone());
            }
        }
        for ((pv, _), g) in &groups {
            if cs.iter().any(|c| !tv.contains(c.id()) && g.is_subset(&self.past(c.id()))) {
                continue; // a bundle names both
            }
            let mem = self.owners(&self.live(self.b(pv).map(|b| b.holders().to_vec()).unwrap_or_default()));
            let mut side: BTreeMap<B::Id, BTreeSet<B::Key>> = BTreeMap::new();
            for r in g {
                let mut ks = BTreeSet::new();
                for x in &cs {
                    let line = self.line(x.id());
                    if line.contains(r) && !g.iter().any(|q| q != r && line.contains(q)) {
                        ks.extend(self.voices_of(x).intersection(&mem).cloned());
                    }
                }
                side.insert(r.clone(), ks);
            }
            let only: BTreeMap<B::Id, usize> = g
                .iter()
                .map(|r| {
                    let others: BTreeSet<B::Key> =
                        g.iter().filter(|q| *q != r).flat_map(|q| side[q].iter().cloned()).collect();
                    (r.clone(), side[r].difference(&others).count())
                })
                .collect();
            let top = only.values().copied().max().unwrap_or(0);
            let tied: BTreeSet<B::Id> = g.iter().filter(|r| only[*r] == top).cloned().collect();
            for r in g {
                if only[r] < top {
                    tv.insert(r.clone()); // short of the most: void
                }
            }
            if tied.len() < 2 {
                continue;
            }
            for c in &cs {
                let line = self.line(c.id());
                if !line.is_disjoint(&tied) && !tied.is_subset(&line) {
                    tv.insert(c.id().clone());
                    if tied.contains(c.id()) {
                        contest.insert(c.id().clone());
                    }
                }
            }
        }
        self.close(&cs, &mut tv);
        // a forked join: joins of the same tips under different charters are contested, neither stands, and a reader
        // keeps the tips they tried to join; a bundle naming every one settles them (counted over those tips' fold,
        // own count, each named join's majority); one built on some and not all is void with them
        let mut jgroups: BTreeMap<BTreeSet<B::Id>, BTreeSet<B::Id>> = BTreeMap::new();
        for c in &cs {
            if self.contested_join(c.id()) {
                jgroups.entry(c.prev().iter().cloned().collect()).or_default().insert(c.id().clone());
            }
        }
        loop {
            let mut changed = false;
            for g in jgroups.values() {
                if cs.iter().any(|c| !tv.contains(c.id()) && g.is_subset(&self.past(c.id()))) {
                    continue; // settled
                }
                for c in &cs {
                    let line = self.line(c.id());
                    if !tv.contains(c.id()) && !line.is_disjoint(g) && (g.contains(c.id()) || !g.is_subset(&line)) {
                        tv.insert(c.id().clone());
                        changed = true;
                        if g.contains(c.id()) {
                            contest.insert(c.id().clone());
                        }
                    }
                }
            }
            if !changed {
                break;
            }
        }
        self.close(&cs, &mut tv);
        (tv, contest)
    }

    // ---- for one reader ----------------------------------------------------------------------------------
    fn valid(&self) -> Vec<&'a B> {
        let v = self.void();
        self.concluded().into_iter().filter(|b| !v.contains(b.id())).collect()
    }

    /// The reader's first bundle; None: `genesis_bundle_not_anchored`. Its anchor by id names that first bundle;
    /// by the holders' thumbprints, the one first bundle whose holders they are: two or more that match give
    /// neither (CIRISVerify v23.8.0).
    pub fn first(&self, rd: &Reader<B::Id, B::Key>) -> Option<B::Id> {
        let firsts: Vec<&B::Id> = self.valid().into_iter().filter(|b| b.prev().is_empty()).map(|b| b.id()).collect();
        if let Some(a) = rd.anchor.as_ref().filter(|a| firsts.contains(a)) {
            return Some(a.clone());
        }
        let t = rd.thumbs.as_ref()?;
        let m: Vec<&B::Id> = firsts
            .into_iter()
            .filter(|i| self.b(i).is_some_and(|b| b.holders().iter().cloned().collect::<BTreeSet<_>>() == *t))
            .collect();
        (m.len() == 1).then(|| m[0].clone())
    }

    /// The reader's own line, and the bundles void for the reader by it. Its acknowledgements are its own rows, each
    /// later one with the earlier ones in its past ([`Reader::acks`], in that causal order); an acknowledgement
    /// settles only if the acknowledged bundle counts over that acknowledgement row's OWN PAST (the bundle's past, the
    /// reader's earlier acknowledgement rows and the line they drew). The void: every bundle behind ANY settled
    /// bundle, a settled one included, and every bundle built on one but a join (a join is behind an acknowledged c only where every predecessor it names is
    /// strictly in the past of c's heads; a void predecessor it names does not stop it). Acknowledging never
    /// revives.
    pub fn reader_line(&self, rd: &Reader<B::Id, B::Key>) -> (Vec<B::Id>, BTreeSet<B::Id>) {
        let valid: BTreeSet<B::Id> = self.valid().into_iter().map(|b| b.id().clone()).collect();
        // each row judged over its OWN causal past; two concurrent rows (a person's two devices) each without the
        // other, and the reader's line drawn over their union
        let pasts = rd.ack_pasts();
        let mut won: BTreeMap<usize, B::Id> = BTreeMap::new();
        // what the bundles settled at `rows` close among `ids`: each closes what is behind it, a bundle settled by a
        // row not in its own row's past apart (a row closes nothing a row concurrent with it settled, so depth between
        // a person's two devices decides nothing)
        let closes = |won: &BTreeMap<usize, B::Id>, rows: &mut dyn Iterator<Item = usize>, ids: &BTreeSet<B::Id>| {
            let mut out = BTreeSet::new();
            for j in rows {
                let Some(a) = won.get(&j) else { continue };
                // a concurrent row's settled bundle and its whole line: the line it settled onto
                let keep: BTreeSet<B::Id> = won
                    .iter()
                    .filter(|(m, _)| **m != j && !pasts[j].contains(*m))
                    .flat_map(|(_, x)| self.line(x))
                    .collect();
                out.extend(self.rv_of(core::slice::from_ref(a), ids, &keep));
            }
            out
        };
        for (i, a) in rd.acks.iter().enumerate() {
            if !valid.contains(a) {
                continue;
            }
            let mut seen: BTreeSet<B::Id> = self.line(a).into_iter().collect();
            for &j in &pasts[i] {
                if valid.contains(&rd.acks[j]) {
                    seen.extend(self.line(&rd.acks[j]));
                }
            }
            let pool: BTreeSet<B::Id> = seen.intersection(&valid).cloned().collect();
            let rv = closes(&won, &mut pasts[i].iter().copied(), &pool);
            let rest: Vec<B::Id> = pool.iter().filter(|x| !rv.contains(*x)).cloned().collect();
            if !rv.contains(a) && !self.contested(&rest).contains(a) {
                won.insert(i, a.clone()); // it counts over its own acknowledgement row's past: it settles
            }
        }
        let settled: Vec<B::Id> = won.values().cloned().collect();
        let out = closes(&won, &mut won.keys().copied(), &valid);
        (settled, out)
    }

    /// The bundles of `ids` behind any of the bundles `settled`, and every bundle built on one but a join; `keep`
    /// (bundles a concurrent row of the reader settled) apart.
    fn rv_of(&self, settled: &[B::Id], ids: &BTreeSet<B::Id>, keep: &BTreeSet<B::Id>) -> BTreeSet<B::Id> {
        // A bounded settler states nothing of its own and decides its head: a line closes it exactly when the sibling
        // it names is one that line holds void. So it rescues a stalled reader and never overturns a reader that
        // already settled past the contest.
        let st: BTreeSet<B::Id> =
            ids.iter().filter(|i| self.b(i).is_some_and(|b| self.bounded_settler(b))).cloned().collect();
        let mut rest: BTreeSet<B::Id> = ids.difference(&st).cloned().collect();
        rest.extend(st.iter().filter_map(|i| self.b(i).and_then(|b| b.settles()).cloned()));
        let mut out: BTreeSet<B::Id> = rest
            .iter()
            .filter(|i| {
                !keep.contains(*i)
                    && self
                        .b(i)
                        .is_some_and(|bi| settled.iter().any(|a| self.b(a).is_some_and(|ba| self.behind(bi, ba))))
            })
            .cloned()
            .collect();
        loop {
            let mut changed = false;
            for i in &rest {
                if out.contains(i) || keep.contains(i) {
                    continue;
                }
                if self.b(i).is_some_and(|b| b.prev().len() < 2 && b.prev().iter().any(|p| out.contains(p))) {
                    out.insert(i.clone());
                    changed = true;
                }
            }
            if !changed {
                break;
            }
        }
        for i in &st {
            if self.b(i).and_then(|b| b.settles()).is_some_and(|x| out.contains(x)) {
                out.insert(i.clone());
            }
        }
        out.intersection(ids).cloned().collect()
    }

    /// The bundles in force for the reader: its line starts at the newest it acknowledged (read by its line), else its
    /// anchor, and a counted bundle that descends from the line, or is a sibling of one on it, is a tip with no
    /// acknowledgement (CC 3.2 T6, CC 2.7.9, CC 3.3.4). Acknowledgement rows close what is behind them and admit
    /// nothing ahead. None: `genesis_bundle_not_anchored`.
    pub fn heads(&self, rd: &Reader<B::Id, B::Key>) -> Option<Vec<B::Id>> {
        let f = self.first(rd)?;
        let (accepted, rv) = self.reader_line(rd);
        let base = self.lineage_base(rd)?;
        // rules 5 and 6 over what the reader's line leaves (a row void by the line is no input to them)
        let ct = self.contested(&base);
        let held: BTreeSet<B::Id> = base.into_iter().filter(|i| !ct.contains(i)).collect();
        let mut acked: BTreeSet<B::Id> = held.iter().filter(|i| accepted.contains(*i)).cloned().collect();
        // a bundle the reader acknowledged that does not count for it (contested, or held void by its own line)
        // leaves it at the bundles it extends, and so on down
        let mut down = self.void_and_contested().1;
        down.extend(ct.iter().cloned());
        down.extend(rd.acks.iter().filter(|a| rv.contains(*a)).cloned());
        let mut todo: Vec<B::Id> = rd.acks.iter().filter(|i| down.contains(*i)).cloned().collect();
        while let Some(x) = todo.pop() {
            for p in self.b(&x).map(|b| b.prev().to_vec()).unwrap_or_default() {
                if held.contains(&p) {
                    acked.insert(p);
                } else if down.contains(&p) {
                    todo.push(p);
                }
            }
        }
        // The reader's line starts at the bundles it acknowledged, else its anchor. A held, counted bundle that
        // descends from the line moves the head with no acknowledgement of its own, and so does a sibling of a bundle
        // on the line, counted on a predecessor that bundle is counted on (a sibling is behind no line). A bundle
        // behind the line is void for the reader already and is not held. CC 3.2 T6 "What moves the head", CC 2.7.9,
        // CC 3.3.4.
        let mut line: BTreeSet<B::Id> = if acked.is_empty() { BTreeSet::from([f]) } else { acked };
        loop {
            let mut grew = false;
            for i in &held {
                if line.contains(i) {
                    continue;
                }
                let Some(b) = self.b(i) else { continue };
                let moves = b.prev().iter().any(|p| line.contains(p))
                    || line.iter().filter_map(|j| self.b(j)).any(|j| b.prev().iter().any(|p| j.prev().contains(p)));
                if moves {
                    line.insert(i.clone());
                    grew = true;
                }
            }
            if !grew {
                break;
            }
        }
        let acked = line;
        // a bounded settler is no head of its own: the reader is at the sibling it names
        let acked: BTreeSet<B::Id> = acked
            .into_iter()
            .map(|i| match self.b(&i) {
                Some(b) if self.bounded_settler(b) => b.settles().cloned().unwrap_or(i),
                _ => i,
            })
            .collect();
        Some(acked.iter().filter(|i| !acked.iter().any(|j| self.in_past(i, j))).cloned().collect())
    }

    /// The bundles of the reader's anchored lineage its line does not hold void: the input to rules 5 and 6.
    fn lineage_base(&self, rd: &Reader<B::Id, B::Key>) -> Option<Vec<B::Id>> {
        let f = self.first(rd)?;
        let (_, rv) = self.reader_line(rd);
        Some(
            self.valid()
                .into_iter()
                .map(|b| b.id().clone())
                .filter(|i| (*i == f || self.in_past(&f, i)) && !rv.contains(i))
                .collect(),
        )
    }

    /// RULE 6's double signers, per head: the head (a successor's prev, as a set) to the holders (owner classes, so
    /// under either key) that signed two successors of it, one cutting a holder the other keeps, neither naming the
    /// other; over the bundles `bs` a reader holds.
    fn double_signers(&self, bs: &[&B]) -> BTreeMap<BTreeSet<B::Id>, BTreeSet<B::Key>> {
        self.double_signers_at(bs, None)
    }

    /// [`Root::double_signers`], with the owners read as bundle `at` reads them while it is counted.
    fn double_signers_at(&self, bs: &[&B], at: Option<&B::Id>) -> BTreeMap<BTreeSet<B::Id>, BTreeSet<B::Key>> {
        let mut out: BTreeMap<BTreeSet<B::Id>, BTreeSet<B::Key>> = BTreeMap::new();
        for b in bs {
            for c in bs {
                if self.siblings(b, c) && (self.cuts_kept(b, c) || self.cuts_kept(c, b)) {
                    // the holder is the voice, under its key or its recovery key
                    let oc: BTreeSet<B::Key> =
                        self.counting_voices(c, at.is_none()).iter().map(|k| self.owner_opt(k, at)).collect();
                    let ks: Vec<B::Key> = self
                        .counting_voices(b, at.is_none())
                        .iter()
                        .map(|k| self.owner_opt(k, at))
                        .filter(|k| oc.contains(k))
                        .collect();
                    out.entry(b.prev().iter().cloned().collect()).or_default().extend(ks);
                }
                // a holder's two rotations at one head (the Constitution's ruling, 0.5.2): siblings each rotating the
                // same old key to a different new key are no cut (the holders by identity are the same), but the
                // holder signed both: it is a double signer at that head (owner class, so under any of its keys), and
                // the others who signed both are not (they cut nobody)
                for ((ob, nb), (oc, nc)) in self
                    .signed_rotations(b)
                    .into_iter()
                    .flat_map(|rb| self.signed_rotations(c).into_iter().map(move |rc| (rb, rc)))
                {
                    if ob == oc && nb != nc && self.siblings(b, c) {
                        out.entry(b.prev().iter().cloned().collect()).or_default().insert(self.owner_opt(ob, at));
                    }
                }
            }
        }
        out
    }

    /// The holders (owner classes) with no say in any count at the reader's heads in force: rule 6's double signers
    /// at those heads, over what the reader holds. Only at that head: at a later head where the signer did not
    /// double-sign, it counts as any holder (nothing is carried forward as a mark on the key).
    pub fn no_say(&self, rd: &Reader<B::Id, B::Key>) -> BTreeSet<B::Key> {
        let (Some(hs), Some(base)) = (self.heads(rd), self.lineage_base(rd)) else { return BTreeSet::new() };
        let hs: BTreeSet<B::Id> = hs.into_iter().collect();
        let bs: Vec<&B> = base.iter().filter_map(|i| self.b(i)).collect();
        // at that head: the reader is at it, or at two or more of its successors that no bundle has joined (heads in
        // force whose prev is that head: the 0.5.2 ruling, "until a bundle names both tips"; one successor in force,
        // a settler's or a line's, has decided the head for the reader)
        let at = |p: &BTreeSet<B::Id>| {
            p.is_subset(&hs)
                || hs
                    .iter()
                    .filter(|h| self.b(h).is_some_and(|b| b.prev().iter().cloned().collect::<BTreeSet<_>>() == *p))
                    .count()
                    >= 2
        };
        self.double_signers(&bs).into_iter().filter(|(p, _)| at(p)).flat_map(|(_, ks)| ks).collect()
    }

    /// b and c extend the same bundles, neither in the other's past, and neither names the other.
    fn siblings(&self, b: &B, c: &B) -> bool {
        b.id() != c.id()
            && !b.prev().is_empty()
            && b.prev().iter().collect::<BTreeSet<_>>() == c.prev().iter().collect::<BTreeSet<_>>()
            && !self.in_past(b.id(), c.id())
            && !self.in_past(c.id(), b.id())
            && !c.names().contains(b.id())
            && !b.names().contains(c.id())
    }

    /// b removes holder k: a predecessor seats k, and b does not, under k or under the key b's own signed rotation
    /// moves it to (a rotation is no removal, 0.5.2).
    fn removes(&self, b: &B, k: &B::Key) -> bool {
        !b.holders().contains(k)
            && !self.rotates_holder(b, k)
            && b.prev().iter().any(|p| self.b(p).is_some_and(|q| q.holders().contains(k)))
    }

    /// c keeps holder k: under k, or under the key c's own signed rotation moves it to.
    /// With `key_only` the KEY `k` alone, which a rotation does not keep: read where the bundle that removes `k` is a
    /// recovery of it (CC 3.2 T6 One say, "another successor that keeps that key"). The reference is `root.Root._keeps`.
    fn keeps(&self, c: &B, k: &B::Key, key_only: bool) -> bool {
        c.holders().contains(k) || (!key_only && self.rotates_holder(c, k))
    }

    fn cuts_kept(&self, b: &B, c: &B) -> bool {
        let recovers = |k: &B::Key| b.recovers().is_some_and(|(h, _)| h == k);
        self.b(&b.prev()[0])
            .is_some_and(|p| p.holders().iter().any(|k| self.removes(b, k) && self.keeps(c, k, recovers(k))))
    }

    /// Of the bundles `ids`, the ones that do not count. RULE 6: on one slot at one head, a voice that acknowledged
    /// an act and voted to cut it, in two rows neither of which names the other, has no say there and stays among the
    /// holders the count is over (a key that signed two siblings, one cutting a holder the other keeps). RULE 5:
    /// siblings that each remove a holder whose voice the other needs are contested; one-sided, the dependent one
    /// falls. And every bundle built on one but a join. RULE 3: a bundle at that head naming both decides.
    pub fn contested(&self, ids: &[B::Id]) -> BTreeSet<B::Id> {
        // a total order: nothing may depend on the order the caller lists the bundles in
        let ids: Vec<B::Id> = ids.iter().cloned().collect::<BTreeSet<_>>().into_iter().collect();
        let ids = &ids[..];
        let bs: Vec<&'a B> = ids.iter().filter_map(|i| self.b(i)).filter(|b| !b.prev().is_empty()).collect();
        let mut out: BTreeSet<B::Id> = BTreeSet::new();
        let mut no: BTreeMap<B::Id, BTreeSet<B::Key>> = BTreeMap::new();
        // rule 6: a double signer at a head has no say in ANY count at that head: the two successors it signed, a
        // third, and a rule-3 bundle naming both
        let ds = self.double_signers(&bs);
        let none = BTreeSet::new();
        for b in &bs {
            if self.bounded_settler(b) {
                no.insert(b.id().clone(), BTreeSet::new()); // counted by its own rule
                continue;
            }
            let p: BTreeSet<B::Id> = b.prev().iter().cloned().collect();
            let d = ds.get(&p).unwrap_or(&none);
            let ks: BTreeSet<B::Key> = self.voices(b).into_iter().filter(|k| d.contains(&self.owner(k))).collect();
            if !ks.is_empty() {
                let v: BTreeSet<B::Key> = self.voices(b).difference(&ks).cloned().collect();
                // a double signer's statement under the old key of b's OWN rotation of it stays its consent to its
                // own seat (no say in the count, but the seat change is its own: the 0.5.2 ruling on two rotations
                // of one holder)
                let mut cons = v.clone();
                for (old, _) in self.signed_rotations(b).into_iter().filter(|(old, _)| ks.contains(*old)) {
                    cons.insert(old.clone());
                }
                if b.recovers().is_some() || !self.meets_with(b, &v, None, Some(&cons), true) {
                    out.insert(b.id().clone());
                }
            }
            no.insert(b.id().clone(), ks);
        }
        // rule 5
        let live: Vec<&'a B> =
            bs.iter().copied().filter(|b| !out.contains(b.id()) && !self.bounded_settler(b)).collect();
        let needs = |y: &B, k: &B::Key| {
            let v: BTreeSet<B::Key> = self.voices(y).difference(&no[y.id()]).cloned().collect();
            let mut less = v.clone();
            less.remove(k);
            v.contains(k) && self.meets(y, &v, None) && !self.meets(y, &less, None)
        };
        let mut dep: Vec<B::Id> = Vec::new();
        for x in &live {
            for y in &live {
                if self.siblings(x, y)
                    && self.b(&x.prev()[0]).is_some_and(|p| {
                        p.holders().iter().any(|k| {
                            // a recovery takes the KEY of a holder, and the holder stays: the voice a sibling's own
                            // rotation of that holder asks of it is no voice the recovery removes (the reference is
                            // `root.Root.contested`, rule 5)
                            let recovers = x.recovers().is_some_and(|(h, _)| h == k);
                            self.removes(x, k) && needs(y, k) && !(recovers && self.rotates_holder(y, k))
                        })
                    })
                {
                    dep.push(y.id().clone());
                }
            }
        }
        out.extend(dep);
        // a bounded settler held (it concluded) decides its head: the sibling it names stands, the others at that head
        // fall (and what is built on them)
        for b in &bs {
            if !self.bounded_settler(b) || out.contains(b.id()) {
                continue;
            }
            let Some(x) = b.settles().and_then(|x| self.b(x)) else { continue };
            out.remove(x.id());
            for c in &bs {
                if c.id() != x.id() && c.id() != b.id() && self.siblings(x, c) && !self.bounded_settler(c) {
                    out.insert(c.id().clone());
                }
            }
        }
        loop {
            let mut changed = false;
            for i in ids {
                if out.contains(i) {
                    continue;
                }
                if let Some(b) = self.b(i) {
                    if b.prev().len() < 2 && b.prev().iter().any(|p| out.contains(p)) {
                        out.insert(i.clone());
                        changed = true;
                    }
                }
            }
            if !changed {
                break;
            }
        }
        out
    }

    /// (holders, seats) in force for the reader, as keys; None: `genesis_bundle_not_anchored`. At unjoined tips a
    /// holder one tip rotated is there under both keys; count holders with [`Root::holder_at`].
    pub fn in_force(&self, rd: &Reader<B::Id, B::Key>) -> Option<(BTreeSet<B::Key>, BTreeSet<B::Key>)> {
        let hs = self.heads(rd)?;
        Some(self.fold(&hs))
    }

    // ---- the fold ----------------------------------------------------------------------------------------
    /// The holders and seats at the tips: one tip, its own; several, the guarded fold; charters differing, those
    /// common to them.
    pub fn fold(&self, tips: &[B::Id]) -> (BTreeSet<B::Key>, BTreeSet<B::Key>) {
        let bs: Vec<&B> = tips.iter().filter_map(|t| self.b(t)).collect();
        let set = |x: &[B::Key]| x.iter().cloned().collect::<BTreeSet<B::Key>>();
        if bs.len() == 1 {
            return (set(bs[0].holders()), set(bs[0].seats()));
        }
        let common = |f: &dyn Fn(&B) -> &[B::Key]| {
            let mut it = bs.iter();
            let mut c = it.next().map(|b| set(f(b))).unwrap_or_default();
            for b in it {
                c = c.intersection(&set(f(b))).cloned().collect();
            }
            c
        };
        let holders: &dyn Fn(&B) -> &[B::Key] = &holders_of::<B>;
        let seats: &dyn Fn(&B) -> &[B::Key] = &seats_of::<B>;
        // the holders common to the tips BY IDENTITY (0.5.2, CIRISKernel#63): a holder every tip seats, under
        // whichever key each seats it at, so a holder one tip rotated is common beside a sibling keeping the old key,
        // under both keys (each is the key a bundle in force seats it at) until a bundle names both
        let idn = self.holder_ident(tips);
        let ch: BTreeSet<B::Key> = bs
            .iter()
            .flat_map(|b| b.holders().iter())
            .filter(|k| {
                let h = Self::find_in(&idn, k);
                bs.iter().all(|c| c.holders().iter().any(|j| Self::find_in(&idn, j) == h))
            })
            .cloned()
            .collect();
        let cs = common(seats);
        let charters: BTreeSet<&B::Word> = bs.iter().map(|b| b.charter()).collect();
        if charters.len() > 1 {
            // tips whose charters differ do not fold: the holders common to them by identity, a holder one tip
            // RECOVERED common too and in force under the recovered key, the key the recovery retired out (CC 3.2 T6).
            // The reference is the differing-regime branch of `root.Root.fold`
            let (idr, gone) = (self.holder_ident_with(tips, true), self.retired(tips));
            let ch: BTreeSet<B::Key> = bs
                .iter()
                .flat_map(|b| b.holders().iter())
                .filter(|k| {
                    let h = Self::find_in(&idr, k);
                    !gone.contains(*k) && bs.iter().all(|c| c.holders().iter().any(|j| Self::find_in(&idr, j) == h))
                })
                .cloned()
                .collect();
            return (ch, cs);
        }
        let h = self.fold_field(tips, holders, &ch, None);
        let s = self.fold_field(tips, seats, &cs, Some(&h));
        (h, s)
    }

    fn adding(&self, t: &B::Id, k: &B::Key, field: &dyn Fn(&B) -> &[B::Key]) -> Vec<B::Id> {
        self.line(t)
            .into_iter()
            .filter(|i| {
                self.b(i).is_some_and(|b| {
                    field(b).contains(k)
                        && (b.prev().is_empty()
                            || b.prev().iter().all(|p| self.b(p).is_some_and(|q| !field(q).contains(k))))
                })
            })
            .collect()
    }

    fn removals(&self, t: &B::Id, k: &B::Key, field: &dyn Fn(&B) -> &[B::Key]) -> Vec<B::Id> {
        self.line(t)
            .into_iter()
            .filter(|i| {
                self.b(i).is_some_and(|b| {
                    !b.prev().is_empty()
                        && !field(b).contains(k)
                        && b.prev().iter().any(|p| self.b(p).is_some_and(|q| field(q).contains(k)))
                })
            })
            .collect()
    }

    fn fold_field(
        &self,
        tips: &[B::Id],
        field: &dyn Fn(&B) -> &[B::Key],
        common: &BTreeSet<B::Key>,
        holders: Option<&BTreeSet<B::Key>>,
    ) -> BTreeSet<B::Key> {
        let at = |t: &B::Id, k: &B::Key| self.b(t).is_some_and(|b| field(b).contains(k));
        let rotates = holders.is_none(); // the holders' field; seats are no seats a recovery rotates
        let union: BTreeSet<B::Key> =
            tips.iter().filter_map(|t| self.b(t)).flat_map(|b| field(b).iter().cloned()).collect();
        let survives = |k: &B::Key| {
            tips.iter().filter(|t| at(t, k)).any(|t| {
                let a = self
                    .adding(t, k, field)
                    .into_iter()
                    .max_by(|x, y| (self.b(x).map(|b| b.version()), x).cmp(&(self.b(y).map(|b| b.version()), y)));
                // a recovery is a rotation of an existing seat, not an addition (CC 2.6.1.11): the key it seats is in
                // only where the holder's seat itself is in
                let rot = a
                    .as_ref()
                    .and_then(|a| self.b(a))
                    .and_then(|q| q.recovers())
                    .filter(|(_, n)| *n == k && rotates)
                    .map(|(h, _)| h.clone());
                // so is a routine rotation (0.5.2): the key a signed rotation seats is in only where the holder itself
                // is in, so a tip that REALLY removes the holder (by a bundle that neither rotates nor recovers it)
                // takes the rotated key out
                let srot = a
                    .as_ref()
                    .and_then(|a| self.b(a))
                    .and_then(|q| self.signed_rotations(q).into_iter().find(|(_, n)| *n == k && rotates))
                    .map(|(o, _)| o.clone());
                tips.iter().filter(|t2| !at(t2, k)).all(|t2| {
                    srot.as_ref().is_none_or(|old| {
                        self.removals(t2, old, field).iter().all(|r| {
                            self.b(r).is_some_and(|q| q.recovers().is_some() || self.rotates_holder(q, old))
                                || a.as_ref().is_some_and(|a| self.in_past(r, a))
                        })
                    }) && self.removals(t2, k, field).iter().all(|r| a.as_ref().is_some_and(|a| self.in_past(r, a)))
                        && rot.as_ref().is_none_or(|h| {
                            self.removals(t2, h, field).iter().all(|r| {
                                self.b(r).and_then(|q| q.recovers()).is_some_and(|(rh, _)| rh == h)
                                    || a.as_ref().is_some_and(|a| self.in_past(r, a))
                            })
                        })
                })
            })
        };
        let cand: Vec<B::Key> = union.iter().filter(|k| !common.contains(*k) && survives(k)).cloned().collect();
        let mut f = common.clone();
        let mut h = holders.cloned().unwrap_or_else(|| common.clone());
        loop {
            let mut changed = false;
            for k in &cand {
                if f.contains(k) {
                    continue;
                }
                let ok = tips.iter().filter(|t| at(t, k)).all(|t| {
                    self.adding(t, k, field).iter().filter_map(|a| self.b(a)).all(|b| {
                        if b.prev().is_empty() || b.recovers().is_some_and(|(_, n)| n == k) {
                            return true; // a first bundle; its own recovery
                        }
                        self.meets(b, &self.voices(b), Some(&h))
                    })
                });
                if ok {
                    f.insert(k.clone());
                    if holders.is_none() {
                        h.insert(k.clone());
                    }
                    changed = true;
                }
            }
            if !changed {
                break;
            }
        }
        f
    }

    // ---- grants ------------------------------------------------------------------------------------------
    /// A grant EXISTS: counted at a strict majority over the live holders of the bundles it names (one: its
    /// holders; several: their fold, the common holders where the charters differ), those bundles concluded and not
    /// void, their charters carrying its duty; and it names the newest bundles in its signers' own past.
    pub fn grant_row(&self, gid: &B::Id) -> bool {
        let Some(g) = self.grants.get(gid) else { return false };
        let valid: BTreeSet<&B::Id> = self.valid().into_iter().map(|b| b.id()).collect();
        let named = g.bundles();
        if named.is_empty() || named.iter().any(|n| !valid.contains(n)) {
            return false;
        }
        if !self.antichain(named) {
            return false;
        }
        if named.iter().any(|n| self.b(n).is_none_or(|b| !carries(b.duties(), g.duty()))) {
            return false;
        }
        let lines: BTreeSet<B::Id> = named.iter().flat_map(|n| self.line(n)).collect();
        if self.seen_of(gid).iter().any(|x| !lines.contains(x)) {
            return false; // the head rule
        }
        self.counted_over(g.signers(), named)
    }

    /// `signers` are a strict majority of the live holders of the bundles `named` (their fold where several), counted
    /// over holders, not keys (0.5.2): a holder seated under two keys at unjoined tips is one. The count of a grant
    /// ([`Root::grant_row`]) and of a canonical re-bind ([`Root::rebind_counts`]).
    fn counted_over(&self, signers: &[B::Key], named: &[B::Id]) -> bool {
        let listed = self.fold(named).0;
        let base = self.live(listed.clone());
        self.majority(signers, &base, &listed, named)
    }

    /// The bundles a grant names are an antichain: none in another's past.
    fn antichain(&self, named: &[B::Id]) -> bool {
        !named.iter().any(|a| named.iter().any(|b| self.in_past(a, b)))
    }

    /// The bundles a grant's signers had seen, derived from the rows in the grant row's own causal past: those
    /// acknowledged there (acceptance edges' attached_head_digest) and those earlier grants name. A named bundle
    /// brings its whole prev chain, so the head rule reads the bundle itself.
    pub fn seen_of(&self, gid: &B::Id) -> BTreeSet<B::Id> {
        let Some(i) = self.lane.idx(gid) else { return BTreeSet::new() };
        let mut out = BTreeSet::new();
        for p in self.lane.past(i, false) {
            let r = self.lane.row(p);
            if let Some(h) = r.attached_head() {
                out.insert(h.clone());
            } else if r.is_grant() {
                out.extend(r.bundles().iter().cloned());
            }
        }
        out
    }

    /// Every voice a grant holds: its own signers (its issuance, which its existence is counted on over the bundles
    /// it names) and the signers of the cosignatures of it held since. A retired key is no voice where it is not in
    /// force; a recovered holder cosigns again under its new key.
    pub fn grant_voices(&self, gid: &B::Id) -> BTreeSet<B::Key> {
        let Some(g) = self.grants.get(gid) else { return BTreeSet::new() };
        let mut out: BTreeSet<B::Key> = g.signers().iter().cloned().collect();
        for i in 0..self.lane.len() {
            let r = self.lane.row(i);
            if r.cosigns() == Some(gid) {
                out.insert(r.signer().clone());
            }
        }
        out
    }

    /// Whether the scope in force at the reader carries sub_delegation for the grant's duty (what every bundle in
    /// force carries); None: the grant does not resolve for this reader.
    pub fn sub_delegation(&self, gid: &B::Id, rd: &Reader<B::Id, B::Key>) -> Option<bool> {
        self.grant_in_force_why(gid, rd).ok()?;
        let g = self.grants.get(gid)?;
        let hs = self.heads(rd)?;
        Some(hs.iter().all(|h| self.b(h).is_some_and(|b| carries(b.sub_delegation(), g.duty()))))
    }

    /// The duties the reader's bundles in force carry: what every head's charter carries.
    pub fn scope_in_force(&self, rd: &Reader<B::Id, B::Key>) -> BTreeSet<B::Word> {
        let Some(hs) = self.heads(rd) else { return BTreeSet::new() };
        let mut out: Option<BTreeSet<B::Word>> = None;
        for h in &hs {
            let d: BTreeSet<B::Word> = self.b(h).map(|b| b.duties().iter().cloned().collect()).unwrap_or_default();
            out = Some(match out {
                None => d,
                Some(o) => o.intersection(&d).cloned().collect(),
            });
        }
        out.unwrap_or_default()
    }

    /// The suites in force for the reader (CC 2.6.1.13, CC 3.2 T6; `root.py`'s `Root.suites_in_force`): one bundle in
    /// force, its `suites`, or `default` where it has no member; several tips (a criss-cross included), the suites
    /// EVERY tip names, an absent member read as `default`, as [`Root::scope_in_force`] takes the duties every head
    /// carries. Never a wait and never one tip chosen: a suite one tip adds is not in force until a join names the
    /// tips, one a tip retires is out at once, and where the tips share no suite of a kind none of that kind is in
    /// force until a join. A contested join reads as [`Root::heads`] reads it: the tips held before the joins. No
    /// bundle in force (`genesis_bundle_not_anchored`): the default set (CC 2.1, CC 2.6.1.13: "Absent means the suites
    /// this document names"); the root's authority (holders, seats, grants) still fails closed for that reader.
    /// `default` is [`Suites::default_set`] unless the caller holds another.
    pub fn suites_in_force(&self, rd: &Reader<B::Id, B::Key>, default: &Suites) -> Suites {
        let Some(hs) = self.heads(rd) else { return default.clone() };
        let mut out: Option<Suites> = None;
        for h in &hs {
            let s: Suites = self.b(h).and_then(|b| b.suites().cloned()).unwrap_or_else(|| default.clone());
            out = Some(match out {
                None => s,
                Some(o) => o.common(&s),
            });
        }
        out.unwrap_or_default()
    }

    /// The grant exists and resolves for the reader only while its voices are a strict majority of the holders in
    /// force at that reader (the fold at unjoined tips, the common holders where charters differ; live, under the
    /// same key) and the scope in force there carries its duty. A grant lapses when enough of its signers leave,
    /// and is re-issued.
    pub fn grant_in_force_why(&self, gid: &B::Id, rd: &Reader<B::Id, B::Key>) -> Result<(), Why> {
        let Some(g) = self.grants.get(gid) else { return Err(Why::GrantUnknown) };
        let hs = self.heads(rd).ok_or(Why::GenesisBundleNotAnchored)?;
        let valid: BTreeSet<&B::Id> = self.valid().into_iter().map(|b| b.id()).collect();
        if g.bundles().iter().any(|n| !valid.contains(n)) {
            return Err(Why::GrantBundleVoid);
        }
        if !self.antichain(g.bundles()) {
            return Err(Why::GrantBundlesNotAntichain);
        }
        if !self.grant_row(gid) {
            return Err(Why::GrantCountShort);
        }
        // (i) its voices (its issuance and every cosignature since) are a strict majority of ALL the holders in force
        // at this reader (live, under the same key)
        // rule 6: a double signer at the reader's head has no say in a count there, under either key
        let listed = self.fold(&hs).0;
        let held = self.live(listed.clone());
        let ns = self.no_say(rd);
        let voices: Vec<B::Key> =
            self.grant_voices(gid).into_iter().filter(|k| held.contains(k) && !ns.contains(&self.owner(k))).collect();
        // counted over holders, not keys (0.5.2): a holder in force under two keys at unjoined tips is one
        if !self.majority(&voices, &held, &listed, &hs) {
            return Err(Why::GrantVoicesNotInForce);
        }
        if !hs.iter().all(|h| self.b(h).is_some_and(|b| carries(b.duties(), g.duty()))) {
            return Err(Why::GrantScopeNotInForce);
        }
        Ok(())
    }

    /// [`Root::grant_in_force_why`] as the token string: one reading, two shapes.
    #[deprecated(note = "use Root::grant_in_force_why: one reading, typed")]
    pub fn grant_in_force(&self, gid: &B::Id, rd: &Reader<B::Id, B::Key>) -> Result<(), Reason> {
        self.grant_in_force_why(gid, rd).map_err(Why::as_str)
    }

    /// The live holder keys of any bundle in force for the reader: who may fire a halt there. Beside an open sibling, a holder
    /// only one of the bundles seats is among them (CC 4.2.1.1, ruled 2026-12-27: a missed halt cannot be recovered, and a
    /// wrong one costs one fuse); the counts read [`Root::fold`], the holders common to them.
    pub(crate) fn halters(&self, hs: &[B::Id]) -> BTreeSet<B::Key> {
        self.live(hs.iter().flat_map(|t| self.fold(core::slice::from_ref(t)).0))
    }

    /// Each live holder key of the bundles in force `hs` ([`Root::halters`]), with the holder it speaks for (the keys of one holder are one, as in
    /// [`Root::majority_at_each`]). The answer to "whose key is this, and who is owed a drill" (CC 4.2.1.1, H13).
    pub(crate) fn halter_holders(&self, hs: &[B::Id]) -> BTreeMap<B::Key, B::Key> {
        let idn = self.holder_ident(hs);
        self.halters(hs).into_iter().map(|k| (k.clone(), Self::find_in(&idn, &k))).collect()
    }

    /// The key fires a halt for the reader at the heads `hs`: a live holder of any bundle in force, or a double signer there.
    pub(crate) fn fires(&self, k: &B::Key, hs: &[B::Id], rd: &Reader<B::Id, B::Key>) -> bool {
        let held = self.halters(hs);
        held.contains(k) || self.double_signer_key(k, hs, &held, rd)
    }

    /// The voices are a strict majority at EVERY bundle in force `hs` of the holders it seats, one voice a holder, with the floor
    /// of two (CC 4.2.1.3, 2.6.1.11): the count of a halt's confirmation or resumption. A holder a sibling rotated is one holder under
    /// either key; a double signer has no say.
    pub(crate) fn majority_at_each(&self, voices: &[B::Key], hs: &[B::Id], rd: &Reader<B::Id, B::Key>) -> bool {
        let (idn, ns, held) = (self.holder_ident(hs), self.no_say(rd), self.halters(hs));
        let who = |k: &B::Key| Self::find_in(&idn, k);
        let vs: BTreeSet<B::Key> =
            voices.iter().filter(|k| held.contains(*k) && !ns.contains(&self.owner(k))).map(&who).collect();
        !hs.is_empty()
            && hs.iter().all(|t| {
                let listed = self.fold(core::slice::from_ref(t)).0;
                let seats: BTreeSet<B::Key> = listed.iter().map(&who).collect();
                let live: BTreeSet<B::Key> = self.live(listed).iter().map(&who).collect();
                let n = vs.intersection(&live).count();
                2 * n > live.len() && n >= core::cmp::min(2, seats.len())
            })
    }

    /// The fuse in force for the reader, in seconds: `halt_fuse_secs` of the charter of the bundle in force, 86400 where it states none;
    /// where sibling bundles state different ones, the longest (CC 4.2.1.1). A halt runs the one in force when it latches.
    pub fn halt_fuse_secs(&self, rd: &Reader<B::Id, B::Key>) -> u64 {
        let hs = self.heads(rd).unwrap_or_default();
        let of = |t: &B::Id| self.b(t).and_then(|b| b.halt_fuse_secs()).unwrap_or(HALT_FUSE_SECS);
        hs.iter().map(of).max().unwrap_or(HALT_FUSE_SECS)
    }

    /// Whether the bundle `i` is held.
    pub(crate) fn holds(&self, i: &B::Id) -> bool {
        self.by.contains_key(i)
    }

    /// A halt halts for the reader where its signer is a live holder of any bundle in force there, under a key that bundle
    /// seats it at: beside an open sibling, a holder one tip rotated halts under either key (0.5.2). A halt counts
    /// nobody, so a double signer's halt at that head still halts, under any of its keys there (the old key and the
    /// keys its two rotations seat: `double_signer_key`): losing a say never removes the stop.
    pub fn halt_in_force_why(&self, hid: &B::Id, rd: &Reader<B::Id, B::Key>) -> Result<(), Why> {
        let h = self.lane.idx(hid).map(|i| self.lane.row(i)).filter(|r| r.halts()).ok_or(Why::HaltUnknown)?;
        let hs = self.heads(rd).ok_or(Why::GenesisBundleNotAnchored)?;
        if !self.fires(h.signer(), &hs, rd) {
            return Err(Why::HaltSignerNotInForce);
        }
        Ok(())
    }

    /// [`Root::halt_in_force_why`] as the token string: one reading, two shapes.
    #[deprecated(note = "use Root::halt_in_force_why: one reading, typed")]
    pub fn halt_in_force(&self, hid: &B::Id, rd: &Reader<B::Id, B::Key>) -> Result<(), Reason> {
        self.halt_in_force_why(hid, rd).map_err(Why::as_str)
    }

    /// A double signer at the reader's head halts under ANY of its keys there (the 0.5.2 ruling: the old key and both
    /// keys its two rotations seat): `k` is live, a key some bundle on the lines of the heads in force seats, its holder
    /// (owner class) has no say at that head, and that holder is in force.
    fn double_signer_key(&self, k: &B::Key, hs: &[B::Id], held: &BTreeSet<B::Key>, rd: &Reader<B::Id, B::Key>) -> bool {
        if self.live([k.clone()]).is_empty() {
            return false;
        }
        let o = self.owner(k);
        if !self.no_say(rd).contains(&o) || !held.iter().any(|j| self.owner(j) == o) {
            return false;
        }
        hs.iter().any(|t| self.line(t).iter().any(|x| self.b(x).is_some_and(|b| b.holders().contains(k))))
    }

    /// The row [`grant_in_force`](Root::grant_in_force) waits on for the reader, where it refuses the grant for a
    /// row not held: the grant itself (`grant_unknown`, and no row of that id in the lane), the reader's anchor
    /// (`genesis_bundle_not_anchored`, and no bundle of that id), or the first bundle the grant names that is not
    /// held (`grant_bundle_void`). None where the grant is in force, or refused with every row it reads held (a
    /// row held and void, a count short): that refusal stands until a held row changes, not on an arrival it names.
    /// In the order `grant_in_force` reads them, so the row named is the one its own refusal is about.
    pub fn grant_waits(&self, gid: &B::Id, rd: &Reader<B::Id, B::Key>) -> Option<B::Id> {
        let Some(g) = self.grants.get(gid) else {
            return self.lane.idx(gid).is_none().then(|| gid.clone());
        };
        if self.heads(rd).is_none() {
            return rd.anchor.as_ref().filter(|a| self.b(a).is_none()).cloned();
        }
        let valid: BTreeSet<&B::Id> = self.valid().into_iter().map(|b| b.id()).collect();
        match g.bundles().iter().find(|n| !valid.contains(n)) {
            Some(n) if self.b(n).is_none() => Some(n.clone()),
            _ => None,
        }
    }

    /// The grant of this id, whether or not it stands.
    pub fn grant(&self, gid: &B::Id) -> Option<&'a G> {
        self.grants.get(gid).copied()
    }

    // ---- descent, and a counted withdrawal of a grant (0.9) -----------------------------------------------
    // what bundle `i` is to a reader that must decide descent from it; `path` guards a cycle of names
    fn descend_standing(&self, i: &B::Id, path: &mut Vec<B::Id>) -> Standing {
        let Some(b) = self.b(i) else { return Standing::Waiting };
        if path.contains(i) {
            return Standing::Invalid;
        }
        match self.counted_why(i) {
            Ok(()) => {
                if self.void().contains(i) {
                    Standing::Invalid
                } else {
                    Standing::Ok
                }
            }
            Err(Why::Waiting) => Standing::Waiting,
            Err(Why::GenesisBundlePrevNotValid) => {
                path.push(i.clone());
                let sts: Vec<Standing> = b.prev().iter().map(|p| self.descend_standing(p, path)).collect();
                path.pop();
                for w in [Standing::Invalid, Standing::Waiting, Standing::Unmet] {
                    if sts.contains(&w) {
                        return w;
                    }
                }
                Standing::Invalid
            }
            Err(Why::GenesisBundleCountUnmet) => Standing::Unmet,
            Err(_) => Standing::Invalid,
        }
    }

    /// Whether `head` is `bundle` or descends from it, for a manifest row that names `head` under a grant that names
    /// `bundle` (P3:85: "Descent from any one of them is enough. A head the reader does not hold, or whose count is
    /// not met, makes the verdict wait, and an Invalid bundle is no bundle of the lineage").
    ///
    /// [`Descent::Yes`]: `head` is the bundle, or the bundle is on `head`'s prev chain, and `head` is held, counted and
    /// not void. [`Descent::HeadNotHeld`]: `head`, or a predecessor its count needs, is not held; [`Root::past`] stops
    /// at a predecessor that is not held, so a bare `past(head).contains(bundle)` would answer No where the truth is a
    /// wait, and this reads the count first. [`Descent::CountNotMet`]: `head` is held and its count is not met
    /// (`genesis_bundle_count_unmet`, a predecessor's included) and nothing on the chain is Invalid.
    /// [`Descent::No`]: `head` is Invalid, or counted and neither the bundle nor a descendant of it. `bundle` is a name
    /// and need not be held. Reads no reader: the grant's count at the reader is [`Root::grant_in_force`]. `root.py`'s
    /// `descends`.
    pub fn descends(&self, head: &B::Id, bundle: &B::Id) -> Descent {
        if self.b(head).is_none() {
            return Descent::HeadNotHeld;
        }
        match self.descend_standing(head, &mut Vec::new()) {
            Standing::Waiting => Descent::HeadNotHeld,
            Standing::Unmet => Descent::CountNotMet,
            Standing::Invalid => Descent::No,
            Standing::Ok => {
                if head == bundle || self.past(head).contains(bundle) {
                    Descent::Yes
                } else {
                    Descent::No
                }
            }
        }
    }

    /// What a `withdraws` of grant `gid` that names `head` in `refs.head`, signed by `signers`, is for `reader`
    /// (CC 4.2.1 (3): "The holders end it by a `withdraws` of the grant row, counted by a strict majority of the holders
    /// of the bundle in force. That row names in `refs.head` the head it acts from"; CC 3.1.2.1; P3:145, P3:161; ruled
    /// 2026-12-22). It is counted as the grant is: a strict majority of the holders of the bundle it names (the grant's
    /// own count, [`Root::grant_row`]: live holders of the fold at the head, holders not keys, with the floor of
    /// `min(2, seats)` voices), AND that bundle is in force at this reader by the grant's own rule for its head: the
    /// grant's bundle (any it names) or a descendant of it ([`Root::descends`]), on the reader's line, that is one of
    /// the bundles in force or in the past of one (tips that fold, CC 2.7.8, are each on the line).
    ///
    /// * [`WithdrawalCount::Waits`]: the grant is not held (`grant_unknown`), the reader's anchor is not held
    ///   (`genesis_bundle_not_anchored`), the head is not held or a predecessor its count needs is not
    ///   (`withdrawal_head_not_held`), or its count is not met (`withdrawal_count_not_met`). `grant_withdrawn` is not yet
    ///   named, and the grant's answer stands as it was, with a wait.
    /// * [`WithdrawalCount::Nothing`]: it counts nothing here: the head is Invalid (`withdrawal_bundle_void`), is no
    ///   descendant of a bundle the grant names, another lineage's or older than the grant's
    ///   (`withdrawal_not_from_grant_bundle`), is not on the reader's line, a sibling of a successor the reader
    ///   acknowledged (`withdrawal_not_in_line`), or the signers are short (`withdrawal_count_short`).
    ///
    /// It is [`Root::rebind_counts`] with two differences: the head must descend from a bundle the grant names, and a
    /// head is on the line where it is one in force or in the past of one (`rebind_counts` asks that it be at or before
    /// EVERY head in force, which a tip that folds would fail). `root.py`'s `withdrawal_counts`.
    pub fn withdrawal_counts(
        &self,
        gid: &B::Id,
        head: &B::Id,
        signers: &[B::Key],
        rd: &Reader<B::Id, B::Key>,
    ) -> WithdrawalCount {
        let Some(g) = self.grants.get(gid) else { return WithdrawalCount::Waits(Why::GrantUnknown.as_str()) };
        if self.b(head).is_none() {
            return WithdrawalCount::Waits(Why::WithdrawalHeadNotHeld.as_str());
        }
        let standing = self.descend_standing(head, &mut Vec::new());
        match standing {
            Standing::Waiting => return WithdrawalCount::Waits(Why::WithdrawalHeadNotHeld.as_str()),
            Standing::Unmet => return WithdrawalCount::Waits(Why::WithdrawalCountNotMet.as_str()),
            Standing::Invalid => return WithdrawalCount::Nothing(Why::WithdrawalBundleVoid.as_str()),
            Standing::Ok => {}
        }
        let Some(hs) = self.heads(rd) else { return WithdrawalCount::Waits(Why::GenesisBundleNotAnchored.as_str()) };
        if !g.bundles().iter().any(|n| self.descends(head, n) == Descent::Yes) {
            return WithdrawalCount::Nothing(Why::WithdrawalNotFromGrantBundle.as_str());
        }
        if !hs.iter().any(|h| h == head || self.past(h).contains(head)) {
            return WithdrawalCount::Nothing(Why::WithdrawalNotInLine.as_str());
        }
        if self.counted_over(signers, core::slice::from_ref(head)) {
            WithdrawalCount::Counts
        } else {
            WithdrawalCount::Nothing(Why::WithdrawalCountShort.as_str())
        }
    }

    // ---- a seat's pinned binding: the canonical re-bind (0.6) ---------------------------------------------
    /// A `transport:canonical_rebind` COUNTS (CC 3.1.1: "counted at a strict majority of the holders of the bundle
    /// ... over `refs.head` naming that bundle") at the head it names (`rebind_head`; Q18, derived 2026-11-30: an act
    /// counts at the head it names, CC 2.2). The head is a valid bundle on the reader's line, a head in force or in
    /// the past of every head in force; `signers` are a strict majority of its holders, the grant's own count
    /// ([`Root::grant_row`]). It need not be the bundle in force: a later bundle that names no new keys for the seat
    /// leaves the re-bind standing ([`Root::pinned`]). No statement by the node and no occurrence.
    ///
    /// Reasons: `genesis_bundle_not_anchored`, `rebind_bundle_void`, `rebind_bundle_not_in_line`,
    /// `rebind_count_short`.
    pub fn rebind_counts_why(
        &self,
        rebind_head: &B::Id,
        signers: &[B::Key],
        rd: &Reader<B::Id, B::Key>,
    ) -> Result<(), Why> {
        let hs = self.heads(rd).ok_or(Why::GenesisBundleNotAnchored)?;
        if !self.valid().iter().any(|b| b.id() == rebind_head) {
            return Err(Why::RebindBundleVoid);
        }
        if !hs.iter().all(|h| h == rebind_head || self.past(h).contains(rebind_head)) {
            return Err(Why::RebindBundleNotInLine);
        }
        if !self.counted_over(signers, core::slice::from_ref(rebind_head)) {
            return Err(Why::RebindCountShort);
        }
        Ok(())
    }

    /// [`Root::rebind_counts_why`] as the token string: one reading, two shapes.
    #[deprecated(note = "use Root::rebind_counts_why: one reading, typed")]
    pub fn rebind_counts(
        &self,
        rebind_head: &B::Id,
        signers: &[B::Key],
        rd: &Reader<B::Id, B::Key>,
    ) -> Result<(), Reason> {
        self.rebind_counts_why(rebind_head, signers, rd).map_err(Why::as_str)
    }

    /// A counted re-bind over `head` stands under every later bundle on the reader's line (`hs`, the heads in force)
    /// that seats the same node and names no new transit keys for it; a later bundle that names keys for the seat
    /// (`renames`, the caller's reading: the crate sees no transit key) supersedes it (Q18; CC 3.3.6.2).
    fn rebind_stands(&self, head: &B::Id, seat: &B::Key, hs: &[B::Id], renames: &impl Fn(&B::Id) -> bool) -> bool {
        self.valid()
            .iter()
            .filter(|x| x.id() != head && self.past(x.id()).contains(head))
            .filter(|x| hs.iter().any(|h| h == x.id() || self.past(h).contains(x.id())))
            .all(|x| x.seats().contains(seat) && !renames(x.id()))
    }

    /// The seat's pinned binding for the reader (CC 3.3.6.2, CC 5.3.4; ruled 2026-11-30 Q8, with Q18 and Q19
    /// derived readings, Eric's to overturn): [`Pin::Cited`] the binding the bundle in force cites, or
    /// [`Pin::Rebind`] the re-bind in force.
    ///
    /// `rebinds` are the seat's `transport:canonical_rebind` rows as `(id, refs.head, signers)`. A re-bind is in play
    /// where it counted at its head ([`Root::rebind_counts`]) and stands (no later bundle on
    /// the line names new keys for the seat, `renames`, or drops the seat). Among those, the newest is the single one with
    /// every other in its past (`past`). Otherwise the in-play re-binds are contested (CC 2.7.7 rule 2: both count or
    /// neither), a chain with a concurrent re-bind included; what stays in force is what stood before the contest: the
    /// latest re-bind that every in-play re-bind has in its past, or else the cited binding. A later re-bind naming both decides (rule 3). `seat` is the seat's node key.
    ///
    /// `renames(bundle)` is persist's reading, presented like `RouteRow::genesis_pair`: byte equality of two public
    /// key fields in decoded payloads, the bundle's transit and onion-hop keys for the seat against those of the route
    /// row in force. The crate sees no transit key and does no comparison of its own.
    ///
    /// Waits: the reader's anchor not held, a re-bind's head not held, or the row `past` cannot tell. Where the
    /// reader is anchored nowhere, the cited binding.
    pub fn pinned<P: Past<B::Id>>(
        &self,
        rd: &Reader<B::Id, B::Key>,
        seat: &B::Key,
        cited: &B::Id,
        rebinds: &[(B::Id, B::Id, Vec<B::Key>)],
        renames: &impl Fn(&B::Id) -> bool,
        past: &P,
    ) -> Result<Pin<B::Id>, Wait<B::Id>> {
        let Some(hs) = self.heads(rd) else {
            return match rd.anchor.as_ref().filter(|a| self.b(a).is_none()) {
                Some(a) => Err(Wait(a.clone())),
                None => Ok(Pin::Cited(cited.clone())),
            };
        };
        let mut sorted: Vec<&(B::Id, B::Id, Vec<B::Key>)> = rebinds.iter().collect();
        sorted.sort_by(|a, b| a.0.cmp(&b.0));
        if let Some((_, h, _)) = sorted.iter().find(|r| self.b(&r.1).is_none()) {
            return Err(Wait(h.clone()));
        }
        let play: Vec<&B::Id> = sorted
            .iter()
            .filter(|(_, h, sg)| self.rebind_counts_why(h, sg, rd).is_ok() && self.rebind_stands(h, seat, &hs, renames))
            .map(|r| &r.0)
            .collect();
        let n = play.len();
        let mut behind: Vec<Vec<bool>> = Vec::with_capacity(n);
        for a in &play {
            let mut row = Vec::with_capacity(n);
            for b in &play {
                row.push(a != b && past.in_past(a, b).map_err(Wait)?);
            }
            behind.push(row);
        }
        // The winner: the one in-play re-bind that every other has in its past (Q19). Else what stood before every
        // contested one: the latest re-bind that every other in play has in its past. Else the cited binding.
        let all_after = |c: usize| (0..n).all(|o| o == c || behind[c][o]);
        let all_before = |c: usize| (0..n).all(|o| o == c || behind[o][c]);
        if let Some(w) = (0..n).find(|&c| all_before(c)) {
            return Ok(Pin::Rebind(play[w].clone()));
        }
        let before: Vec<usize> = (0..n).filter(|&c| all_after(c)).collect();
        let latest: Vec<usize> =
            before.iter().copied().filter(|&c| !before.iter().any(|&o| o != c && behind[c][o])).collect();
        if let [only] = latest[..] {
            return Ok(Pin::Rebind(play[only].clone()));
        }
        Ok(Pin::Cited(cited.clone()))
    }
}

fn holders_of<B: RootBundle>(b: &B) -> &[B::Key] {
    b.holders()
}

fn seats_of<B: RootBundle>(b: &B) -> &[B::Key] {
    b.seats()
}

/// A key's identity type, as the store's key record states it (a fact about a key, not a rule over rows).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Identity {
    /// The type includes `user`.
    pub user: bool,
    /// The type includes `node`.
    pub node: bool,
}

/// The trust root as one node reads it: the kernel's [`RootView`] over a [`Root`], for the seat rule's stalled
/// recovery. The store supplies only the reader (its anchor and acknowledgements) and each key's identity type; the
/// grant's resolution, its room scope and the identity rule are the kernel's.
pub struct RootReading<'r, 'a, B: RootBundle, G: RootGrant> {
    /// The root.
    pub root: &'r Root<'a, B, G>,
    /// This node, as a reader of it.
    pub reader: Reader<B::Id, B::Key>,
    /// A key's identity type, from the store's key record.
    pub identity: &'r dyn Fn(&B::Key) -> Identity,
}

impl<B, G> RootReading<'_, '_, B, G>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    /// [`RootView::recovery_grant`], typed: one reading, two shapes.
    pub fn recovery_grant_why(&self, grant: &B::Id, room: &crate::seat::Obj<B::Id, B::Key>) -> Result<B::Key, Why> {
        self.root.grant_in_force_why(grant, &self.reader)?;
        let g = self.root.grant(grant).ok_or(Why::GrantUnknown)?;
        if *room != crate::seat::Obj::Row(g.scope().clone()) {
            return Err(Why::GrantScopeNotThisRoom);
        }
        let id = (self.identity)(g.to());
        if !id.user || id.node {
            return Err(Why::GrantIdentityNotUser);
        }
        Ok(g.to().clone())
    }

    /// [`RootView::seat_grant`], typed: one reading, two shapes.
    pub fn seat_grant_why(
        &self,
        grant: &B::Id,
        room: &crate::seat::Obj<B::Id, B::Key>,
        duty: &str,
    ) -> Result<B::Key, Why> {
        self.root.grant_in_force_why(grant, &self.reader)?;
        let g = self.root.grant(grant).ok_or(Why::GrantUnknown)?;
        if *room != crate::seat::Obj::Row(g.scope().clone()) {
            return Err(Why::GrantScopeNotThisRoom);
        }
        if g.duty().as_ref() != duty {
            return Err(Why::GrantDutyNotThisSeat);
        }
        // CC 3.1.2.1: "A pipeline's key is a `node` or an `agent` key, because its grant needs an owner's acceptance and
        // an owner-binding binds only those": a person's key has no owner, so its grant has no acceptance and confers
        // nothing
        let id = (self.identity)(g.to());
        if id.user && !id.node {
            return Err(Why::GranteeHasNoOwner);
        }
        Ok(g.to().clone())
    }
}

impl<B, G> RootView<B::Id, B::Key, crate::seat::Obj<B::Id, B::Key>> for RootReading<'_, '_, B, G>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    fn recovery_grant(&self, grant: &B::Id, room: &crate::seat::Obj<B::Id, B::Key>) -> Result<B::Key, Reason> {
        self.recovery_grant_why(grant, room).map_err(Why::as_str)
    }

    fn sub_delegation(&self, grant: &B::Id) -> Option<bool> {
        self.root.sub_delegation(grant, &self.reader)
    }

    fn waits_on(&self, grant: &B::Id) -> Option<B::Id> {
        self.root.grant_waits(grant, &self.reader)
    }

    fn seat_grant(&self, grant: &B::Id, room: &crate::seat::Obj<B::Id, B::Key>, duty: &str) -> Result<B::Key, Reason> {
        self.seat_grant_why(grant, room, duty).map_err(Why::as_str)
    }
}

/// What the seat rule asks of the trust root a node reads, for a stalled recovery
/// ([`crate::seat::recovery_verdict`]): the key a grant names, where the grant resolves for this node, names this
/// room in its scope, and names a key whose identity type includes `user` and excludes `node`. The kernel's
/// implementation is [`RootReading`].
pub trait RootView<I, K, O> {
    /// The key grant `grant` names for room `room`, or why it does not stand: `grant_unknown`,
    /// `genesis_bundle_not_anchored`, `grant_bundle_void`, `grant_count_short`, `grant_voices_not_in_force`,
    /// `grant_scope_not_in_force`, `grant_scope_not_this_room`, `grant_identity_not_user`.
    fn recovery_grant(&self, grant: &I, room: &O) -> Result<K, Reason>;
    /// The row a refusal of grant `grant` waits on: one this reading reads and does not hold (the grant, the
    /// reader's anchor, a bundle the grant names; [`Root::grant_waits`]). None: the refusal, if any, is about rows
    /// held. Default: none.
    fn waits_on(&self, _grant: &I) -> Option<I> {
        None
    }
    /// Whether the charter in force at this node carries sub_delegation for the grant's duty (the delegation
    /// gate's question for a chain from a root grant); None: the grant does not resolve here, or no root is read.
    fn sub_delegation(&self, _grant: &I) -> Option<bool> {
        None
    }
    /// The key a root grant seats in room `room` for duty `duty` (the seat a root grant gives, cross-object rest 5),
    /// where the grant resolves here, names this room and this duty, and names a key an owner-binding can bind (not a
    /// person's: `grantee_has_no_owner`); or why not. The seat lane reads the grant's acceptance beside it, through the
    /// standing reading ([`crate::standing::owner_of`]). Default: no root is read.
    fn seat_grant(&self, _grant: &I, _room: &O, _duty: &str) -> Result<K, Reason> {
        Err(Why::NoRootRead.as_str())
    }
}

/// A set of duties (a charter's scope, or its sub_delegation) carries `duty`: one of them covers it, by the directional
/// rule of [`crate::seat::covers`] (CC 3.2 T6: "that bundle's charter covers it"; CC 4.5.5: a parent token satisfies a
/// check for its child, and a child never satisfies a check for its parent). `root.py`'s `carries`.
fn carries<W: AsRef<str>>(held: &[W], duty: &W) -> bool {
    held.iter().any(|d| crate::seat::covers(d.as_ref(), duty.as_ref()))
}
