//! **A config key is a slot** (CC 2.7.7 as ruled 2026-12-01: "A config key is a slot: one node, one leaf."): which
//! value of a `config:{scope}` key a node holds, read over concluded rows. `models/causal_kernel/config.py`.
//!
//! The rules are the six of CC 2.7.7, and nothing here ranks a signer, an arrival or an id.
//!
//! - **Each signer's claim** is [`derived::claims_withdrawn`], the one reading: a signer's later row replaces its
//!   earlier only by naming it; a signer's own withdrawal ends its claim, and so does a withdrawal by the node the
//!   row is about (CC 2.4.1.1, [`crate::withdraws::admits`]; the family model lets the subject withdraw its owner's config
//!   row); a signer who says two things (rows none of which has the others in its past) has no claim for the key.
//! - **Rules 2 and 3** are [`derived::slot`], the one reading: "The same kind on one slot: both count or neither does",
//!   and "A row that names both may decide between them". The claims that stand are the candidates; only the frontier
//!   speaks, so a later row that has both in its past (and says its own value, or [`derived::slot`]'s `picks` one)
//!   decides; two concurrent claims of one value agree, of two values contest.
//! - **Rule 5** settles a contest where the voices are not alike: "A voice that the other cannot remove settles them."
//!   The owner can end the node's binding and the node cannot end the owner, so the owner's row settles a contest
//!   between them. It is a removal test and no rank: the caller's `can_remove(a, b)` says key `a` can end key `b`'s
//!   standing (the seat lane's owner reading: the owner of a node removes that node), and a voice settles only where
//!   it is removable by no voice that speaks another value and some voice that speaks is removable. Two nodes, or two
//!   voices that remove each other, leave it contested. [`derived::counts`] reads a removal that is a row; this is
//!   the power to remove, which is no row, so it is a parameter and not a second reading of the rows.
//!
//! **An owner's row names its head** (CC 2.4.1.1: "A row signed in exercise of a standing names the head it is at, in
//! `refs.head`... Where one row between two keys is the whole record, as an owner-binding is, that row is the head. A row
//! that exercises a standing and names no head concludes nothing, `act_names_no_head`"; CC 3.4.5: "An owner's row about
//! its node is signed under the owner-binding and names it in `refs.head`"; "A node's own row exercises no standing and
//! names no head"). A claim row signed by a key that is not its subject, where that key is the owner of a subject node
//! (the caller's `binding(owner, node)`: the live owner-binding rows, [`crate::seat::live_binding`]), and whose `head`
//! names none of those binding rows, is refused [`ACT_NAMES_NO_HEAD`] ([`names_no_head`]): it concludes nothing, so it
//! is no claim and contests nothing. A node's own row, and a withdrawal, are not read for a head. Any one of the
//! owner's several live binding rows of the node (the same owner's row re-signed at room scope and at federation) is
//! the head; naming them all is the as-shipped trace and is not required here.
//!
//! The answer is [`ConfigValue`]: one value, [`ConfigValue::Contested`] (both or neither: nothing is held, and
//! persist's `Undecided` is this), or [`ConfigValue::None`]. It is a function of the concluded rows and of
//! `can_remove`; a concurrent row arriving may turn a value into a contest, as it does for every slot (the row is a
//! claim the reader had not held), and no clock is read.

use crate::derived::{self, Claim};
use crate::layers::Concluded;
use crate::withdraws::Parties;
use crate::Row;
use alloc::collections::BTreeSet;
use alloc::vec::Vec;

/// The refusal of an owner's config row that names no owner-binding as its head (CC 2.4.1.1).
pub const ACT_NAMES_NO_HEAD: &str = "act_names_no_head";

/// Why an owner's config row is refused ([`names_no_head_why`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why {
    /// `act_names_no_head` (CC 2.4.1.1): [`ACT_NAMES_NO_HEAD`].
    ActNamesNoHead,
}

impl Why {
    /// The token.
    pub fn as_str(self) -> &'static str {
        match self {
            Why::ActNamesNoHead => ACT_NAMES_NO_HEAD, // CC 2.4.1.1
        }
    }
}

/// Whether the claim row `r` is refused [`ACT_NAMES_NO_HEAD`]: its signer is not among its `subjects` (a node's own
/// self-report names no head), the signer owns a subject node (`binding(owner, node)` is not empty for one of them),
/// and `head` (the row's `refs.head`) names none of those owner-binding rows. The reason, where it is refused.
pub fn names_no_head_why<R: Row>(
    r: &R,
    subjects: &[R::Key],
    head: &[R::Id],
    binding: impl Fn(&R::Key, &R::Key) -> BTreeSet<R::Id>,
) -> Option<Why> {
    if subjects.contains(r.signer()) {
        return None;
    }
    let bound: BTreeSet<R::Id> = subjects.iter().flat_map(|n| binding(r.signer(), n)).collect();
    (!bound.is_empty() && !head.iter().any(|h| bound.contains(h))).then_some(Why::ActNamesNoHead)
}

/// Whether the claim row `r` is refused [`ACT_NAMES_NO_HEAD`]: [`names_no_head_why`] says so. One reading, two shapes.
pub fn names_no_head<R: Row>(
    r: &R,
    subjects: &[R::Key],
    head: &[R::Id],
    binding: impl Fn(&R::Key, &R::Key) -> BTreeSet<R::Id>,
) -> bool {
    names_no_head_why(r, subjects, head, binding).is_some()
}

/// What a config key holds on a node.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ConfigValue<V> {
    /// No claim stands for the key.
    None,
    /// The one value the slot holds.
    Value(V),
    /// Two values are spoken by voices neither of which settles the other: both count or neither does, so none.
    Contested,
}

/// The value of the slot `want` (a node and a config key, as `slot_key` names them), over `rows` (every row the
/// caller holds that may bear on it: claims and withdrawals, other slots' rows too).
///
/// - `slot_key(r)`: the slot a row speaks to (a claim's, a withdrawal's own signer's: see [`derived::claims`]).
/// - `ends(r)`: the row ends a claim (a `recants` or a `withdraws`); `is_withdrawal(r)`: it is a `withdraws`, which
///   the node a claim is about may also sign; `subjects(r)`: the keys a claim is about (the node); `who`: the
///   readings of the parties, as for any withdrawal ([`derived::claims_withdrawn`]).
/// - `picks(r)`: the claim a deciding row speaks for ([`derived::slot`]); `value(r)`: the value a claim states.
/// - `can_remove(a, b)`: key `a` can end `b`'s standing on the node (rule 5), the caller's.
/// - `head(r)`: the row's `refs.head`; `binding(owner, node)`: the live owner-binding rows of `owner` over `node` (empty
///   where `owner` is not its owner): an owner's claim naming none of them is refused ([`names_no_head`]).
#[allow(clippy::too_many_arguments)]
pub fn config_value<R: Row, S: Ord + Clone, V: Ord + Clone>(
    c: &Concluded<'_, R>,
    rows: &[usize],
    want: &S,
    slot_key: impl Fn(&R) -> Option<S>,
    ends: impl Fn(&R) -> bool,
    is_withdrawal: impl Fn(&R) -> bool,
    subjects: impl Fn(&R) -> Vec<R::Key>,
    who: &Parties<'_, R::Key, R::Id>,
    picks: impl Fn(&R) -> Option<R::Id>,
    value: impl Fn(&R) -> V,
    can_remove: impl Fn(&R::Key, &R::Key) -> bool,
    head: impl Fn(&R) -> &[R::Id],
    binding: impl Fn(&R::Key, &R::Key) -> BTreeSet<R::Id>,
) -> ConfigValue<V> {
    let held: Vec<usize> = rows
        .iter()
        .copied()
        .filter(|&i| c.concluded(i))
        .filter(|&i| {
            let r = c.g.row(i);
            ends(r) || slot_key(r).is_none() || !names_no_head(r, &subjects(r), head(r), &binding)
        })
        .collect();
    let mut cands: Vec<usize> = derived::claims_withdrawn(c, &held, &slot_key, ends, is_withdrawal, subjects, who)
        .into_iter()
        .filter(|((_, k), _)| k == want)
        .filter_map(|(_, claim)| match claim {
            Claim::Stands(i) => Some(i),
            Claim::Ended(_) | Claim::Split(_) => None,
        })
        .collect();
    cands.sort_unstable();
    let spoken = derived::slot_spoken(c, &cands, picks, &value);
    let values: BTreeSet<&V> = spoken.iter().map(|(_, v)| v).collect();
    match values.len() {
        0 => return ConfigValue::None,
        1 => return ConfigValue::Value(spoken[0].1.clone()),
        _ => {}
    }
    // rule 5: the voices no voice of another value can remove
    let unremovable: Vec<&(usize, V)> = spoken
        .iter()
        .filter(|(i, v)| !spoken.iter().any(|(j, w)| w != v && can_remove(c.g.row(*j).signer(), c.g.row(*i).signer())))
        .collect();
    let settled: BTreeSet<&V> = unremovable.iter().map(|(_, v)| v).collect();
    match settled.len() {
        1 if unremovable.len() < spoken.len() => ConfigValue::Value(unremovable[0].1.clone()),
        _ => ConfigValue::Contested,
    }
}
