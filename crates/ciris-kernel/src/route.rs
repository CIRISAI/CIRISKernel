//! The route row in force for a node key (CC 3.3.6.2, CC 5.3.4): which of a node key's own
//! `transport_destination` bindings a node dials and seals to, if any.
//!
//! The rule, as the Constitution's maintainer stated it to the kernel on 2026-11-29 (there is no model of it in
//! the Constitution: the statement is the rule, and the reference's cases are its model):
//!
//! > The route row in force for a node key: over that key's `identity:occurrence` rows carrying
//! > `transport_destination`. A row superseded by its signer's `supersedes` is replaced; a withdrawn one is gone;
//! > exactly one unreplaced row is in force; two unreplaced rows neither of which has the other in its past are
//! > CONTESTED and none is in force until a row names both; none unreplaced is none. A pinned seat's binding is
//! > the one the bundle in force cites, whatever else is held.
//!
//! [`in_force`] reads it so, with the Constitution's rulings of 2026-11-30 on the eight points the statement left
//! open (Q1 to Q8; ADOPTING.md, "The route row in force for a node key"):
//!
//! 1. **The rows read** are the node key's bindings: a [`Kind::Route`] or a [`Kind::Supersedes`] row that binds the
//!    node key ([`RouteRow::of`]) and carries the node key's own statement among its voices ([`RouteRow::voices`]).
//!    Q4, ruled 2026-11-30: a binding of K is read only where K's own statement is on it (CC 3.2: "a remote party
//!    cannot sign a binding onto an unclaimed node's `key_id`"; the occurrence's second voice is the occurrence
//!    key's own statement). A binding signed alone by another occurrence of the same identity binds nothing for K.
//! 2. **Replaced.** A binding in the past of another binding of the key is replaced, and no instant decides: a
//!    supersession names its target, so it replaces it; a binding that names both rows of a contest replaces both.
//!    Q1 and Q2, ruled 2026-11-30: by causal past, no `supersedes` needed (CC 3.1.11: "a row replaces every row of
//!    the group that it has in its causal past, and no instant decides"). A binding that is withdrawn or past its
//!    end still replaces what it names (Q5, ruled 2026-11-30).
//! 3. **Gone.** A binding with an admitted withdrawal ([`Kind::Withdraws`]) held is gone. Admitted where
//!    [`withdraws::admits`] admits it: signed by one of the binding's voices (its signer, CC 2.4.1.1 rule 1; the
//!    node key, its subject, rule 2), or one the caller says concludes ([`RouteRow::concludes`]: a delegate's under
//!    rule 4, or an eviction presented as a withdrawal). Any other is not read. A withdrawal of a withdrawal
//!    restores nothing (Q3, ruled 2026-11-30).
//! 4. A binding past its own stated end ([`RouteRow::expired`]) is never in force and contests nothing (Q6, ruled
//!    2026-11-30).
//! 5. **The key's end** ([`KeyState`], from the key lane). Q7, ruled 2026-11-30: a key ended by its own revocation
//!    has no route, pinned or not ([`Answer::None`]); a key whose records' `valid_until` lapsed has none either,
//!    except a pinned seat (the bundle names the row, so it does not lapse).
//! 6. Over the bindings left, unreplaced: none is [`Answer::None`], one is [`Answer::InForce`], two or more are
//!    [`Answer::Contested`] (pairwise concurrent).
//! 7. **A pinned seat**: where the caller passes the seat's binding in force (`pinned`), that row is the answer,
//!    [`Answer::Pinned`], whatever else is held: its age, a supersession and a withdrawal are not read. Not held,
//!    [`Answer::Undecided`] with it. A cited row that is not a binding of the key is [`Answer::None`]. Q8, ruled
//!    2026-11-30: `pinned` is the binding the bundle in force cites, replaced by the newest
//!    `transport:canonical_rebind` that concluded over that bundle's holders; the caller reads the re-bind.
//!    0.6 (API break): `pinned` is a [`Pin`], [`Pin::Cited`] (the binding the bundle cites, which must bind the
//!    key) or [`Pin::Rebind`] (a `transport:canonical_rebind`: a holders' counted row with no statement by the node,
//!    read as held, and no binding). A re-bind held is [`Answer::Pinned`] with its id, not held [`Answer::Undecided`]
//!    with it. Which re-bind, and that it counted, is `root::Root::pinned`'s answer.
//! 8. Where the caller's past cannot tell whether a binding is in another's past, [`Answer::Undecided`] with the
//!    row to fetch. A binding a held row names directly is read from the row and never asked of the past, and a row
//!    known to be in another's past never has that other in its own: with `r5` superseding `r4`, both held, `r5` is in
//!    force though the older `r3` is not held (0.15.0; before it the answer asked for `r3`).
//! 9. **Eviction** (the Constitution's ruling of 2026-11-30; 0.5.6). "An eviction is a `withdraws` against the
//!    `identity_occurrence` row" (CC 3.3.6), and "an occurrence is evicted only by an eviction that has
//!    concluded" (CC 2.6.1.7). The wire eviction (`identity:occurrence_revocation`) names the occurrence by its key
//!    and no binding row, so the crate reads it as it is: a [`Kind::Evicts`] row whose [`RouteRow::of`] is the
//!    occurrence key it evicts. A concluded eviction of the node key ([`RouteRow::concludes`], the self roster's
//!    answer) ends every binding of the key that does not have the eviction in its past: one concurrent with it
//!    is ended (CC 2.7.7: a removed key's row concurrent with the removal is not in force from the removal on),
//!    and one with the eviction in its past is not reached by it. The key's own revocation of its occurrence
//!    retires its binding with no count (CC 3.3.6.4). An eviction whose conclusion waits ([`RouteRow::waits`])
//!    makes the answer [`Answer::Undecided`] with the row it waits on, where it reaches a binding nothing replaces.
//!    Ruled 2026-11-30: a pinned seat's binding stands against every eviction (a serve seat is a node key with its
//!    own node identity, so no person's self-roster eviction reaches it; only the key's own revocation ends it,
//!    point 5); a device occurrence re-added after its eviction binds again (a binding with the eviction in its
//!    past is not reached by it); the genesis pair never again: an eviction of the pair
//!    ([`RouteRow::genesis_pair`]) signed by another key and concluded ends every binding of the key under the
//!    evicted genesis identity ([`RouteRow::identity`] the key, or not stated), those with it in their past
//!    included ("an evicted genesis key is not re-established by a later assertion of the pair"), while the key's
//!    own revocation of its pair "evicts nothing" and a later binding counts. A binding under another identity
//!    (the same key added as a device under X) is that roster's to end (ruled 2026-11-30): the eviction ends it
//!    by the ordinary rule, so one with the eviction in its past stands, and one concurrent with it is ended (more
//!    than the text, never less: a named limit; X restores the route by a later concluded add). The
//!    presentation before 0.5.6, a [`Kind::Withdraws`] of each reached binding with `concludes()` true, gives the
//!    same answer.
//!
//! No instant is compared and no arrival order is read: the answer is a function of the rows given, the key,
//! its [`KeyState`] and `pinned`.
//!
//! Beside it, two readings of whether a key ever announced (CC 5.4.6 item 1, ruled 2026-12-13): [`ever_bound`], whether
//! the caller holds any binding of the key at a scope that is not `self`, ended or not; and [`linked_bound`], whether a
//! key reached from it through the links of the seat lane (`seat::linked_keys`) is.
//!
//! The reference is `models/causal_kernel/route_row.py`, checked by `check_route_row.py` over every history to a
//! bound. `tests/route.rs` replays its case table (`tests/fixtures/route_row.json`) and its histories
//! (`route_row_worlds.json`) through this module.

use crate::conferral::{any3, Past};
use crate::withdraws::{self, Parties, WithdrawRow};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;
use core::fmt::Debug;

/// What a row is to a node key's route.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind<I> {
    /// An `identity:occurrence` row carrying `transport_destination`: a binding.
    Route,
    /// A binding that supersedes the row it names (`refs.target`).
    Supersedes(I),
    /// A withdrawal (`withdraws`) of the row it names.
    Withdraws(I),
    /// An eviction of an occurrence (`identity:occurrence_revocation`): its [`RouteRow::of`] is the occurrence key
    /// it evicts. Read where it has concluded ([`RouteRow::concludes`]), waits ([`RouteRow::waits`]), or the key
    /// signs it itself.
    Evicts,
    /// A `transport:canonical_rebind` of this seat: a holders' counted row (CC 3.1.1) with no statement by the node,
    /// and no occurrence. Its [`RouteRow::of`] is the seat key (its `sub`). It is no binding of the key, so it is
    /// never read among the key's bindings; it is read only as the pin ([`Pin::Rebind`]), where the caller has
    /// found it the newest re-bind that counted over the bundle in force (`root::Root::pinned`).
    Rebind,
    /// An owner-binding of a node key (CC 3.2): the one row that carries the node's statement and its owner's. Its
    /// [`RouteRow::of`] is the node key it binds. It is no route and is never read among the key's bindings: only
    /// [`ever_bound`] reads it, with its [`RouteRow::self_scoped`] (CC 5.4.6 "An announcement is a binding").
    OwnerBinding,
    /// Any other row. It is not read, except as the caller's past reads what it names.
    Other,
}

/// A pinned seat's binding in force (CC 5.3.4, CC 3.3.6.2), as the caller read it from the bundle in force.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Pin<I> {
    /// The binding the bundle in force cites. It must be a binding of the key ([`Answer::None`] where it is not).
    Cited(I),
    /// The newest `transport:canonical_rebind` that counted over that bundle's holders ([`Kind::Rebind`]; Q8, ruled
    /// 2026-11-30). It replaces the cited binding, and it is no binding of the key: it is read as held, nothing
    /// more.
    Rebind(I),
}

impl<I> Pin<I> {
    /// The pin by reference, to hand [`in_force`] one the caller holds.
    pub fn as_ref(&self) -> Pin<&I> {
        match self {
            Pin::Cited(i) => Pin::Cited(i),
            Pin::Rebind(i) => Pin::Rebind(i),
        }
    }
}

/// How the node key stands, from the key lane (`key_end`): the caller reads it at its present.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum KeyState {
    /// A record of the key covers the present, and it has not revoked itself.
    Live,
    /// No record of the key covers the present (its `valid_until` passed), and it has not revoked itself: its rows
    /// lapse, and only a pinned seat's binding stands.
    Lapsed,
    /// The key revoked itself: its end is final, and it has no route, pinned or not.
    Revoked,
}

/// A row as this module reads it. The caller has verified and decoded it.
pub trait RouteRow {
    /// The row's digest.
    type Id: Ord + Clone + Debug;
    /// A key id.
    type Key: Ord + Clone + Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// The key that signed it.
    fn signer(&self) -> &Self::Key;
    /// Every key whose verified statement is on the row, the signer included: on an occurrence, the attesting key
    /// and the occurrence key's own statement over the same payload. The signer alone where the caller does not
    /// say.
    fn voices(&self) -> &[Self::Key] {
        core::slice::from_ref(self.signer())
    }
    /// On a binding: the key whose address it binds (the occurrence's `occurrence_key_id`, its `sub`; on a node's
    /// own binding its `identity_key_id` too). On an eviction: the occurrence key it evicts (its `occurrence_key_id`,
    /// its `sub`). `None` on any other row.
    fn of(&self) -> Option<&Self::Key>;
    /// What the row is.
    fn kind(&self) -> Kind<&Self::Id>;
    /// The rows it names directly (its `refs`), a supersession's or a withdrawal's target among them.
    fn names(&self) -> &[Self::Id] {
        &[]
    }
    /// On a binding: its own stated end (`valid_until`) is at or before the caller's present. `false` where the
    /// caller does not say.
    fn expired(&self) -> bool {
        false
    }
    /// Only for a delegate and an eviction. On a withdrawal signed by a key that is not a voice of its target (one
    /// [`withdraws::admits`] does not admit): it is admitted and concludes (a delegate under CC 2.4.1.1 rule 4,
    /// which the caller reads; an eviction presented as a withdrawal). On an eviction: it has concluded
    /// under the self roster's count (the seat lane's answer, CC 3.3.6.4). `false` where the caller does not say.
    fn concludes(&self) -> bool {
        false
    }
    /// On an eviction whose conclusion the self roster's lane cannot tell yet: the row it waits on (that lane's
    /// `Wait`). Read before [`RouteRow::concludes`]. **Required** since 0.21.0, so an adapter cannot leave it
    /// unsaid: an adapter that never presents an eviction (`Kind::Evicts`) has no removal of a device in its reading at all.
    fn waits(&self) -> Option<&Self::Id>;
    /// On an eviction: it is of the genesis pair, its `identity_key_id` equal to its `occurrence_key_id` (CC 3.3.6.4:
    /// "the genesis key's eviction is an `identity_occurrence` revocation of the pair (fedID, fedID)"). Signed by
    /// another key and concluded, it is final for the bindings under the evicted genesis identity: it ends every
    /// binding of the key whose [`RouteRow::identity`] is the key or is not stated, those with it in their past
    /// included. A binding under another identity it ends by the ordinary rule (one with it in its past stands).
    /// **Required** since 0.21.0.
    fn genesis_pair(&self) -> bool;
    /// On a binding: the identity it is an occurrence of, its `identity_key_id`. Read only against a genesis pair's
    /// eviction ([`RouteRow::genesis_pair`]): a binding under another identity is that roster's to end. `None` is read
    /// as the evicted genesis identity (fail closed). **Required** since 0.21.0.
    fn identity(&self) -> Option<&Self::Key>;
    /// On a binding: its PLACEMENT, the row's `cohort_scope` with its `community_id` or `family_id` and its `for_key_id` (CC 3.3.6.2, CC 5.4.6), as one string the host
    /// makes of the three and compares by equality. `None` where the row states no `cohort_scope`: it is placed nowhere, and [`in_force_at`], [`candidates`] and [`may_try`]
    /// do not read it ([`in_force`] still does). Default `None`: a host that states no placement gets the answers of [`in_force`] alone.
    fn placement(&self) -> Option<&str> {
        None
    }
    /// On a binding: the destination it states (`transport_destination`), as a string the host compares by equality. Rows that state one destination and the
    /// same keys beside it ([`RouteRow::beside`]) are one candidate. Default `None`, read as the empty destination.
    fn destination(&self) -> Option<&str> {
        None
    }
    /// On a binding: the keys it states beside its destination. Default none.
    fn beside(&self) -> &[Self::Key] {
        &[]
    }
    /// On a binding: the instant it states. The latest is tried first; it puts no row in force over another. Default `None`.
    fn stated_at(&self) -> Option<i64> {
        None
    }
    /// On a binding or an owner-binding ([`Kind::OwnerBinding`]): its scope (`cohort_scope`) is `self`, the key's own
    /// roster. **Required**, so an adapter cannot leave it unsaid (a default would read a self-scoped binding as one that
    /// announces). Read only by [`ever_bound`]: a binding at scope `self` announces nothing; one at any other scope does.
    /// `false` on any other row.
    fn self_scoped(&self) -> bool;
}

/// The route row in force for a node key.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Answer<I> {
    /// This binding is in force.
    InForce(I),
    /// These bindings, two or more, none in the past of another, are each unreplaced: none is in force until a
    /// binding of the key names them all.
    Contested(BTreeSet<I>),
    /// No binding of the key is in force.
    None,
    /// The key holds a pinned seat, and this is its binding in force.
    Pinned(I),
    /// The answer cannot be told until the caller holds this row.
    Undecided(I),
}

impl<I> Answer<I> {
    /// The answer's name in `models/causal_kernel/route_row.py` and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            Answer::InForce(_) => "in_force",
            Answer::Contested(_) => "contested",
            Answer::None => "none",
            Answer::Pinned(_) => "pinned",
            Answer::Undecided(_) => "undecided",
        }
    }
}

// a route row as the one withdrawal reading sees it: the voices of a binding are the parties it names
struct AsWithdraw<'a, R>(&'a R);

impl<R: RouteRow> WithdrawRow for AsWithdraw<'_, R> {
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.0.id()
    }
    fn signer(&self) -> &R::Key {
        self.0.signer()
    }
    fn subjects(&self) -> &[R::Key] {
        self.0.voices()
    }
}

// a binding of the key: a route row or a supersession binding the key, with the key's own statement on it
fn binds<R: RouteRow>(r: &R, key: &R::Key) -> bool {
    matches!(r.kind(), Kind::Route | Kind::Supersedes(_)) && r.voices().contains(key) && r.of() == Some(key)
}

// `u` is in the past of `v`: named by it directly (a supersession's target is among its names), or in the
// caller's past
fn behind<R: RouteRow, P: Past<R::Id>>(past: &P, u: &R, v: &R) -> Result<bool, R::Id> {
    if v.names().contains(u.id()) || v.kind() == Kind::Supersedes(u.id()) {
        return Ok(true);
    }
    match past.in_past(u.id(), v.id()) {
        // a row is never in the past of a row it has in its own: where the walk below `v` meets a row not held, but `u` has `v` in its past, the
        // answer is known and nothing is fetched
        Err(_)
            if u.names().contains(v.id())
                || u.kind() == Kind::Supersedes(v.id())
                || past.in_past(v.id(), u.id()) == Ok(true) =>
        {
            Ok(false)
        }
        told => told,
    }
}

/// Whether `key` was ever bound (CC 5.4.6 item 1: an identity is anonymous "from its first run or never ... no later act
/// unlearns them"; the Constitution's ruling of 2026-12-13): `rows` hold any binding of the key, read exactly as
/// [`in_force`] reads one (a [`Kind::Route`] or [`Kind::Supersedes`] row that binds the key and carries the key's own
/// statement), at any scope but `self` ([`RouteRow::self_scoped`]). A withdrawn, superseded, ended, past-its-end or
/// evicted binding counts: the key announced, and an end is no unannouncing. A binding at scope `self` does not count.
/// The key's own state (revoked or lapsed) is not read: a revoked key still announced.
///
/// **An owner-binding counts the same way** (CC 5.4.6 "An announcement is a binding"; the Constitution's ruling of
/// 2026-12-17): a [`Kind::OwnerBinding`] row that binds the key ([`RouteRow::of`]), carries the key's own statement, and is
/// at any scope but `self`, whether it is live, withdrawn, re-bound or revoked, and whether or not its owner's statement
/// concludes: it showed the node as its person's to whoever held it. The owner's key is not bound by it. An adapter that
/// presents no owner-binding row gets the answer of the route bindings alone.
pub fn ever_bound<R: RouteRow>(rows: &[&R], key: &R::Key) -> bool {
    rows.iter().any(|r| (binds(*r, key) || owner_binding_of(*r, key)) && !r.self_scoped())
}

// an owner-binding of the key, with the key's own statement on it
fn owner_binding_of<R: RouteRow>(r: &R, key: &R::Key) -> bool {
    r.kind() == Kind::OwnerBinding && r.voices().contains(key) && r.of() == Some(key)
}

/// Whether some key other than `key`, in the closure from `key` under `links`, was ever bound ([`ever_bound`]; CC 5.4.6
/// item 1: "a fresh user key and node key with no self roster shared with, and no row linking it to, any announced
/// identity of the person"; ruled 2026-12-13). `links` gives the keys one step from a key: the seat lane's
/// `seat::linked_keys` (its owners by an owner-binding, live or ended; the keys of a self roster it is or was seated in;
/// the keys of its person; the keys it owns or owned). Each key is visited once and the closure is followed to its end,
/// so a node under an agent under a person reaches the person, and through the person every node any of the person's
/// keys bound. A statement signed under both keys is no link: `links` does not give it.
pub fn linked_bound<R: RouteRow>(rows: &[&R], key: &R::Key, links: &dyn Fn(&R::Key) -> BTreeSet<R::Key>) -> bool {
    let mut seen: BTreeSet<R::Key> = BTreeSet::new();
    seen.insert(key.clone());
    let mut todo: Vec<R::Key> = alloc::vec![key.clone()];
    while let Some(x) = todo.pop() {
        for l in links(&x) {
            if !seen.insert(l.clone()) {
                continue;
            }
            if ever_bound(rows, &l) {
                return true;
            }
            todo.push(l);
        }
    }
    false
}

/// The route row in force for the node key `key` over `rows`: the rows the caller holds that bear on that key's
/// route (its bindings, their withdrawals, and any other; a row without the key's own statement binds nothing).
///
/// `key_state` is how the node key stands at the caller's present ([`KeyState`]). `pinned` is the seat's binding
/// in force, where the key holds a pinned seat (CC 5.3.4): [`Pin::Cited`], the binding the bundle in force cites,
/// or [`Pin::Rebind`], the newest counted re-bind over that bundle's holders; the caller reads it
/// (`root::Root::pinned`). `past` is asked whether a binding is in the
/// past of another; where it cannot tell, the answer is [`Answer::Undecided`] with the row to fetch.
pub fn in_force<R: RouteRow, P: Past<R::Id>>(
    rows: &[&R],
    key: &R::Key,
    key_state: KeyState,
    pinned: Option<Pin<&R::Id>>,
    past: &P,
) -> Answer<R::Id> {
    if key_state == KeyState::Revoked {
        return Answer::None;
    }
    if let Some(pin) = pinned {
        let (p, rebind) = match pin {
            Pin::Cited(p) => (p, false),
            Pin::Rebind(p) => (p, true),
        };
        return match rows.iter().find(|r| r.id() == p) {
            // a re-bind is no binding of the key: it carries no statement by the node, so `binds` is not asked
            Some(r) if rebind || binds(*r, key) => Answer::Pinned(p.clone()),
            Some(_) => Answer::None,
            None => Answer::Undecided(p.clone()),
        };
    }
    if key_state != KeyState::Live {
        return Answer::None;
    }
    let sc = scan(rows, key, past, &BTreeSet::new());
    answer_of(sc)
}

fn answer_of<I: Ord + Clone>(sc: Scan<I>) -> Answer<I> {
    if let Some(i) = sc.need {
        return Answer::Undecided(i);
    }
    let mut unreplaced = sc.left;
    if unreplaced.len() > 1 {
        return Answer::Contested(unreplaced);
    }
    match unreplaced.pop_first() {
        Some(i) => Answer::InForce(i),
        None => Answer::None,
    }
}

/// What the walk finds of one binding ([`scan`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum Stand<I> {
    /// An admitted withdrawal, or an eviction, has taken it out.
    Gone,
    /// Past its own stated end.
    Expired,
    /// Some binding has it in its past (or another placement supersedes it by name).
    Replaced,
    /// Unreplaced.
    Left,
    /// An eviction may end it; the row that tells.
    Maybe(I),
    /// The past cannot tell whether it is replaced; the row to hold.
    Unknown(I),
}

/// What [`scan`] finds.
pub(crate) struct Scan<I> {
    /// The row the answer waits on.
    pub need: Option<I>,
    /// The bindings left, unreplaced.
    pub left: BTreeSet<I>,
    /// Each binding's standing.
    pub status: BTreeMap<I, Stand<I>>,
    /// The bindings a held eviction may end, with the row that tells.
    pub maybe: BTreeMap<I, I>,
}

/// THE ONE WALK of what replaces what (points 2 to 6, 8 and 9 above), over the rows given: each binding's standing, the row the answer waits on, and the bindings left.
/// [`in_force`] asks it over every row of the key with the caller's past; [`in_force_at`] asks it over the rows of one placement with that placement's past
/// ([`PlacedPast`]), and with `extra`, the bindings another placement supersedes by name. No other code walks it (`tests/route_place.rs` holds the source to it).
/// The reference is `route_row.scan`.
pub(crate) fn scan<R: RouteRow, P: Past<R::Id>>(
    rows: &[&R],
    key: &R::Key,
    past: &P,
    extra: &BTreeSet<R::Id>,
) -> Scan<R::Id> {
    let bindings: Vec<&R> = rows.iter().copied().filter(|r| binds(*r, key)).collect();
    let by: BTreeMap<&R::Id, &R> = bindings.iter().map(|r| (r.id(), *r)).collect();
    // the bindings an admitted withdrawal takes out: by a voice of the binding (`withdraws::admits`: its signer is
    // rule 1, the node key's own statement rule 2; no person or proxy is read here), or one the caller says concludes
    let same = |a: &R::Key, b: &R::Key| a == b;
    let every = |_: &R::Key| true;
    let no_key = |_: &R::Key| false;
    let no_id = |_: &R::Id| false;
    let no_row = |_: &R::Key, _: &R::Key| -> Option<R::Id> { None };
    let no_owner = |_: &R::Id, _: &R::Key| -> Option<(R::Key, BTreeSet<R::Id>)> { None };
    let who = Parties {
        not_affiliation: &every,
        same_person: &same,
        same_author: &same,
        proxy_live: &no_row,
        delegate_live: &no_row,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
        competing: &no_key,
        kept: &no_id,
    };
    let mut gone: BTreeSet<&R::Id> = rows
        .iter()
        .copied()
        .filter_map(|w| match w.kind() {
            Kind::Withdraws(t) => by
                .get(t)
                .copied()
                .filter(|x| w.concludes() || withdraws::admits(&AsWithdraw(w), &AsWithdraw(*x), past, &who).is_ok())
                .map(|x| x.id()),
            _ => None,
        })
        .collect();
    // an eviction of the key ends every binding that does not have it in its past. `maybe`: a binding an eviction
    // may end, with the row that tells (its conclusion waits on it, or the past cannot tell); it matters only
    // where nothing replaces the binding
    let mut maybe: BTreeMap<&R::Id, R::Id> = BTreeMap::new();
    for e in rows.iter().copied().filter(|e| e.kind() == Kind::Evicts && e.of() == Some(key)) {
        let own = e.signer() == key;
        let waits = e.waits();
        if !own && waits.is_none() && !e.concludes() {
            continue;
        }
        // the genesis pair evicted by another key: final, whatever comes later, for a binding under the evicted
        // genesis identity (or one that does not say); a binding under another identity is that roster's to end
        let fin = e.genesis_pair() && !own;
        for b in bindings.iter().copied() {
            let under_pair = b.identity().is_none_or(|i| i == key);
            let reach = if fin && under_pair { Ok(false) } else { behind(past, e, b) };
            let tells = match reach {
                Ok(true) => continue,
                Ok(false) => match waits {
                    Some(w) if !own => w.clone(),
                    _ => {
                        gone.insert(b.id());
                        continue;
                    }
                },
                Err(i) => i,
            };
            maybe.entry(b.id()).or_insert(tells);
        }
    }
    let mut left: BTreeSet<R::Id> = BTreeSet::new();
    let mut need: Option<R::Id> = None;
    let mut status: BTreeMap<R::Id, Stand<R::Id>> = BTreeMap::new();
    for u in bindings.iter().copied() {
        if gone.contains(u.id()) {
            status.insert(u.id().clone(), Stand::Gone);
            continue;
        }
        if u.expired() {
            status.insert(u.id().clone(), Stand::Expired);
            continue;
        }
        if extra.contains(u.id()) {
            status.insert(u.id().clone(), Stand::Replaced);
            continue;
        }
        // replaced by any binding of the key that has it in its past, whether that binding stands or not
        match any3(bindings.iter().copied().filter(|v| v.id() != u.id()), |v| behind(past, u, v)) {
            Ok(true) => {
                status.insert(u.id().clone(), Stand::Replaced);
            }
            Ok(false) => match maybe.get(u.id()) {
                Some(w) => {
                    need = need.or(Some(w.clone()));
                    status.insert(u.id().clone(), Stand::Maybe(w.clone()));
                }
                None => {
                    left.insert(u.id().clone());
                    status.insert(u.id().clone(), Stand::Left);
                }
            },
            Err(i) => {
                need = need.or(Some(i.clone()));
                status.insert(u.id().clone(), Stand::Unknown(i));
            }
        }
    }
    let maybe = maybe.into_iter().map(|(k, v)| (k.clone(), v)).collect();
    Scan { need, left, status, maybe }
}

/// The causal past as ONE placement reads it (CC 3.3.6.2): a binding there names a binding there and replaces it, and each that one replaces; a name that is another placement's,
/// or a row that is no binding of the key there, replaces nothing and is not walked through. A name not held is a row there the reader is owed: the walk waits for it
/// (CC 2.7.3), except a `refs.target` not held, which may be another placement's. The reference is `route_place._placed_past`.
pub struct PlacedPast<'a, R: RouteRow> {
    rows: &'a [&'a R],
    key: &'a R::Key,
    place: &'a str,
}

impl<R: RouteRow> PlacedPast<'_, R> {
    fn here(&self, r: &R) -> bool {
        binds(r, self.key) && r.placement() == Some(self.place)
    }
}

impl<R: RouteRow> Past<R::Id> for PlacedPast<'_, R> {
    fn in_past(&self, a: &R::Id, b: &R::Id) -> Result<bool, R::Id> {
        let held = |i: &R::Id| self.rows.iter().copied().find(|r| r.id() == i);
        let mut todo: Vec<&R::Id> = alloc::vec![b];
        let mut seen: BTreeSet<&R::Id> = BTreeSet::new();
        let mut need: Option<R::Id> = None;
        while let Some(x) = todo.pop() {
            let Some(r) = held(x) else { continue };
            if !self.here(r) {
                continue;
            }
            let target = match r.kind() {
                Kind::Supersedes(t) => Some(t),
                _ => None,
            };
            for n in r.names() {
                if n == a {
                    return Ok(true);
                }
                if held(n).is_none() {
                    if Some(n) != target {
                        need = need.or(Some(n.clone()));
                    }
                    continue;
                }
                if seen.insert(n) {
                    todo.push(n);
                }
            }
        }
        match need {
            Some(i) => Err(i),
            None => Ok(false),
        }
    }
}

/// The placements whose rows the reader holds for the node key: each binding of the key that states a placement.
pub fn placements<R: RouteRow>(rows: &[&R], key: &R::Key) -> BTreeSet<alloc::string::String> {
    rows.iter().filter(|r| binds(**r, key)).filter_map(|r| r.placement()).map(alloc::string::String::from).collect()
}

// the bindings at `place` that a binding at another placement supersedes by name (`refs.target`): the only way a row replaces across placements
fn replaced_from_elsewhere<R: RouteRow>(rows: &[&R], key: &R::Key, place: &str) -> BTreeSet<R::Id> {
    rows.iter()
        .copied()
        .filter(|r| binds(*r, key) && r.placement().is_some_and(|p| p != place))
        .filter_map(|r| match r.kind() {
            Kind::Supersedes(t) => Some(t.clone()),
            _ => None,
        })
        .filter(|t| rows.iter().any(|x| x.id() == t && binds(*x, key) && x.placement() == Some(place)))
        .collect()
}

fn scan_at<R: RouteRow>(rows: &[&R], key: &R::Key, place: &str) -> Scan<R::Id> {
    // the rows there: the bindings at this placement, and every row that is no binding of the key (the withdrawals and the evictions)
    let at: Vec<&R> = rows.iter().copied().filter(|r| !binds(*r, key) || r.placement() == Some(place)).collect();
    // (a name held at another placement is held: it is no wait, and it replaces nothing)
    let past = PlacedPast { rows, key, place };
    scan(&at, key, &past, &replaced_from_elsewhere(rows, key, place))
}

/// The route in force at ONE placement (CC 3.3.6.2 "Which route is in force"): the rows of the node's own occurrence there, read by the one walk ([`scan`]) with that placement's
/// past ([`PlacedPast`]): a row replaces each row there it names, `refs.head` included, and each row those replace; across placements a row replaces another only by
/// `refs.target`; a withdrawn row or one past its `valid_until` is gone and what it replaced stays replaced; a revocation of the key ends the route at every placement ([`KeyState::Revoked`]);
/// a landed eviction ends each route row that does not have it in its past, at every placement. [`Answer::InForce`], [`Answer::Contested`], [`Answer::Undecided`] with the row to hold, or
/// [`Answer::None`]. A seat has no placement: its route is [`in_force`] with the pin. The reference is `route_place.at_placement`.
pub fn in_force_at<R: RouteRow>(rows: &[&R], key: &R::Key, key_state: KeyState, place: &str) -> Answer<R::Id> {
    if key_state != KeyState::Live {
        return Answer::None;
    }
    answer_of(scan_at(rows, key, place))
}

/// One destination a reader may dial, with the keys stated beside it: the rows that state both are one candidate ([`candidates`], [`may_try`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Candidate<I, K> {
    /// The destination the rows state.
    pub destination: alloc::string::String,
    /// The keys stated beside it.
    pub beside: BTreeSet<K>,
    /// The rows that state both, ascending.
    pub rows: Vec<I>,
    /// The latest instant any of them states.
    pub at: Option<i64>,
}

fn group<R: RouteRow>(rows: &[&R], ids: &[R::Id]) -> Vec<Candidate<R::Id, R::Key>> {
    let mut groups: BTreeMap<(alloc::string::String, BTreeSet<R::Key>), (Vec<R::Id>, Option<i64>)> = BTreeMap::new();
    for i in ids {
        let Some(r) = rows.iter().find(|r| r.id() == i) else { continue };
        let k = (r.destination().unwrap_or("").into(), r.beside().iter().cloned().collect());
        let e = groups.entry(k).or_default();
        e.0.push(i.clone());
        e.1 = e.1.max(r.stated_at());
    }
    let mut out: Vec<Candidate<R::Id, R::Key>> = groups
        .into_iter()
        .map(|((destination, beside), (mut rows, at))| {
            rows.sort();
            rows.dedup();
            Candidate { destination, beside, rows, at }
        })
        .collect();
    // the latest stated instant first; that order decides only which is tried first
    out.sort_by(|a, b| {
        b.at.cmp(&a.at).then_with(|| a.destination.cmp(&b.destination)).then_with(|| a.beside.cmp(&b.beside))
    });
    out
}

/// **A reader's candidates for a node** (CC 3.3.6.2 "What a reader dials"): the routes in force at the placements whose rows it holds, one candidate for the rows that state one
/// destination and the same keys beside it, the latest stated instant first. `pinned`: a seated serve node's route is read from the binding the bundle in force names
/// and the re-binds counted on it, and from no placement: one candidate. A placement that is undecided or contested holds back no other. The loop that tries them ("stop after four,
/// then begin with those not tried") is the host's: it asks this for the whole list. The reference is `route_place.candidates`.
pub fn candidates<R: RouteRow, P: Past<R::Id>>(
    rows: &[&R],
    key: &R::Key,
    key_state: KeyState,
    pinned: Option<Pin<&R::Id>>,
    past: &P,
) -> Vec<Candidate<R::Id, R::Key>> {
    if pinned.is_some() {
        return match in_force(rows, key, key_state, pinned, past) {
            Answer::Pinned(i) => group(rows, &[i]),
            _ => Vec::new(),
        };
    }
    let ids: Vec<R::Id> = placements(rows, key)
        .iter()
        .filter_map(|p| match in_force_at(rows, key, key_state, p) {
            Answer::InForce(i) => Some(i),
            _ => None,
        })
        .collect();
    group(rows, &ids)
}

/// **What a reader MAY still try** where it has no route for the node because a route at some placement is undecided or contested and none is in force at any: the rows there that it
/// does not know to be replaced, under their own name (they are not in force, and the handshake puts none in force), in the order of [`candidates`], leaving out every row a held eviction
/// may end. Nothing where a route is in force at some placement, where the key is revoked or lapsed, or for a seated serve node. The reference is `route_place.may_try`.
pub fn may_try<R: RouteRow, P: Past<R::Id>>(
    rows: &[&R],
    key: &R::Key,
    key_state: KeyState,
    pinned: Option<Pin<&R::Id>>,
    past: &P,
) -> Vec<Candidate<R::Id, R::Key>> {
    if pinned.is_some() || key_state != KeyState::Live || !candidates(rows, key, key_state, None, past).is_empty() {
        return Vec::new();
    }
    let mut ids: Vec<R::Id> = Vec::new();
    for p in placements(rows, key) {
        if !matches!(in_force_at(rows, key, key_state, &p), Answer::Undecided(_) | Answer::Contested(_)) {
            continue;
        }
        let sc = scan_at(rows, key, &p);
        for (i, st) in &sc.status {
            if matches!(st, Stand::Left | Stand::Unknown(_)) && !sc.maybe.contains_key(i) {
                ids.push(i.clone());
            }
        }
    }
    group(rows, &ids)
}
