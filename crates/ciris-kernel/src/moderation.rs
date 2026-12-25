//! **Moderation readings** (CC 4.5.13, CC 4.5.5; Server #911 and #914; `models/causal_kernel/moderation.py`): what a
//! reported item is at the caller's instant, whether it is shown to one viewer, and the members' lift of a duty holder's
//! act as the standing route and the client's "N more objections needed" read it.
//!
//! Inputs only: no clock (every instant is the caller's), no hash, no crypto. The readings below take what the crate's
//! own lanes already conclude (the window lane's outcome, [`crate::seat::act_in_force`], [`crate::withdraws::taken_down`],
//! [`crate::seat::members_at`]) and add the one reading CC 4.5.13 states over them.
//!
//! **[`report_state`]**, the outcome of a report raised in the room (`content_class:reported`; "The proposal opens a
//! 48-hour participation window"). The five answers, in order:
//!
//! 1. [`ReportState::TakenDown`]: a duty holder's takedown notice under a legal basis stands ("A takedown notice under a
//!    legal basis is a third thing: duty-holder-signed, executed without a window"). It is read from
//!    [`crate::withdraws::taken_down`] (non-empty), takes no window and is not a vote.
//! 2. [`ReportState::Gated`] where a moderator's withhold stands (it is immediate: "a withhold is immediate"), or where
//!    the members' lift undid a withhold or a takedown inside its window: "An item restored by a lift returns
//!    consent-gated, behind the interstitial below, and is never restored to plain view." A lift is read as the flag
//!    [`Readings::lifted`] ([`LiftStanding::Lifted`], and the act it lifted no longer in force).
//! 3. [`ReportState::Open`] with no window: "a report filed privately with the duty holder opens no window".
//! 4. [`ReportState::Keep`] where a moderator's approve-to-keep is held (at once, at any point in the window: "A moderator
//!    acts unilaterally ... by a single signature, at any point in the window"), or the members' vote-to-keep carried
//!    ([`Vote::For`], `ballot:moderation_action`, the window lane).
//! 5. [`ReportState::Gated`] where the members' vote against carried: "When the members' vote goes against a reported
//!    item, the item is auto-hidden behind an active interstitial, and that vote never deletes it." **No tombstone on a
//!    vote against, and no later count reverses it** (a function of the readings, with no clock in it).
//! 6. [`ReportState::Open`] where the members' count is contested ([`Vote::Contested`]; CC 4.5.13, "How the fallback closes": "Two
//!    landings that stand and state different outcomes leave the proposal contested, and nothing changes: no tombstone is written and no
//!    gate is set."). It is read after a moderator's keep and after every gating reading above, and it keeps the report in plain view
//!    **at any time**: the close removes nothing from a contested report.
//! 7. [`ReportState::Gated`] where the window closed, votes were counted and nothing carried ([`Vote::Uncarried`]; the same paragraph:
//!    "Where votes were counted and nothing carries, the item is consent-gated as where `against` carries, and no tombstone is
//!    written. One counted vote is enough for this, though it is below the floor."). Before the close, [`ReportState::Open`].
//! 8. [`ReportState::Removed`] where the window closed with none of these, so with no vote counted: "Passive survival is impossible"; "for a report
//!    undefended no notice is signed, and each node reads the removal from the closed window; content does not
//!    survive". The close is `opened + window.secs` at the caller's `now` (the window lane's own reading: half-open,
//!    `now - opened >= secs`). Before it, [`ReportState::Open`].
//!
//! **[`held_for`]**, whether a viewer is shown an item (Server #911). The family `view_consent:{class}` is a self-report:
//! author and `sub` are the viewer, the item is under `refs.also.cites`, it is placed where the item is placed, and its
//! signer's withdrawal ends it. It "gates only that viewer's own reading and is no input to any fold": it enters no
//! count, and it passes no age gate (the crate reads none here). A [`ReportState::Gated`] item is [`Viewer::Held`] unless
//! the viewer's own live view-consent naming the item is held ([`Viewer::ShownByChoice`]); another person's consent never
//! counts. [`ReportState::Open`] and [`ReportState::Keep`] are [`Viewer::Shown`]. A [`ReportState::Removed`] or
//! [`ReportState::TakenDown`] item has nothing to show: [`Viewer::Held`], consent or none.
//!
//! **[`lift_standing`]** and **[`objections_missing`]**, the members' check (the policy row `moderation_overturn`): "The
//! act is lifted when a strict majority of the members seated at the head the act names, the act's author apart, has
//! objected within the 48-hour window ... An objection counts at a node only where the node first held it within the
//! freshness window `W` of its signed instant. Only a member seated at the head the act names counts ... The floor is two
//! voices. The author's own objection is no voice, and the author is not among the members the majority is taken of.
//! Short of that count when the window closes, the act stands." The count is [`crate::seat::group_count`] under
//! [`Policy::Lift`] (the one the seat lane reads), never a second count. The window is measured from the instant the
//! caller's node first held the act ("the clock of a window ... nodes may differ while it is open"): an objection first
//! held at or after `act_held + window.secs` is no voice.
//!
//! A pure function of the rows and instants presented; no arrival order is read.

use crate::layers::Concluded;
use crate::seat::{group_count, GroupCount, Policy};
use crate::window::{Outcome, WindowSpec};
use crate::withdraws::{self, Parties, WithdrawRow};
use crate::Row;
use alloc::collections::BTreeSet;
use alloc::string::{String, ToString};
use alloc::vec::Vec;
use core::ops::Sub;

/// The window outcome word of a landed count (`landed_means`: carried).
pub const LANDED: &str = "landed";

/// What a reported item is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ReportState {
    /// In plain view, the window open (or no window).
    Open,
    /// Kept on an affirmative keep-decision (a moderator's approve-to-keep, or the members' vote-to-keep).
    Keep,
    /// Retained, behind the consent gate: a vote against, a withhold, a restoration by a lift. Never deleted.
    Gated,
    /// The window closed undefended: removed, and the tombstone names the proposal. Content does not survive.
    Removed,
    /// A duty holder's takedown notice stands, executed without a window.
    TakenDown,
}

/// The members' count on a report, read as the window lane reads it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Vote {
    /// No vote was counted. A vote by a key off the roster the proposal names, and a person's disagreeing ballots, are no counted vote.
    None,
    /// At least one vote was counted and nothing carried: a tie, or a vote short of the floor. [`report_state`] gates the item once the
    /// window has closed, and never removes it.
    Uncarried,
    /// The vote to keep carried.
    For,
    /// The vote against carried.
    Against,
    /// Two landings that stand state different outcomes ([`Outcome::Contested`] on either count): the proposal is contested and nothing
    /// changes. [`report_state`] keeps the report open at any time, past the close too.
    Contested,
}

impl Vote {
    /// The vote from two window outcomes of the `moderation_action` count: `keep` over the proposal as the table reads it
    /// (the ballot word `for` carries, [`LANDED`]) and `against` over the same ballots with the two ballot words swapped.
    /// Both landed, or neither, is a count in which nothing carried (a strict majority of the voted is only one side's), and `counted` says
    /// which: `Some(false)` where NO vote was counted is [`Vote::None`], and the item is removed at the close; `Some(true)` where one was, or
    /// `None` where you cannot say, is [`Vote::Uncarried`]: an unstated fact never destroys an item. **Either count contested** is
    /// [`Vote::Contested`], whatever the other reads: the text does not say how a contested count and a landed one read together, and
    /// nothing-changes is the reading that writes no tombstone and sets no gate.
    pub fn read(keep: &Outcome, against: &Outcome, counted: Option<bool>) -> Vote {
        if matches!(keep, Outcome::Contested) || matches!(against, Outcome::Contested) {
            return Vote::Contested;
        }
        let landed = |o: &Outcome| matches!(o, Outcome::Landed(w) if w.as_str() == LANDED);
        match (landed(keep), landed(against)) {
            (true, false) => Vote::For,
            (false, true) => Vote::Against,
            _ if counted == Some(false) => Vote::None,
            _ => Vote::Uncarried,
        }
    }
}

/// What the caller's lanes conclude about one report.
#[derive(Clone, Copy, Debug)]
pub struct Readings<T> {
    /// The instant the report's window opened at the caller's node (its holding of the `content_class:reported` row
    /// raised in the room); `None` for a report filed privately with the duty holder, which opens no window.
    pub opened: Option<T>,
    /// A moderator's approve-to-keep is held ([`crate::seat::act_in_force`] over it).
    pub keep: bool,
    /// A moderator's withhold stands ([`crate::seat::act_in_force`]: concluded, live, not lifted).
    pub withhold: bool,
    /// The members' lift undid a withhold, or a takedown inside its window ([`lift_standing`] is [`LiftStanding::Lifted`]).
    pub lifted: bool,
    /// A duty holder's takedown notice under a legal basis stands ([`crate::withdraws::taken_down`] is not empty).
    pub taken_down: bool,
    /// The members' count ([`Vote::read`]).
    pub vote: Vote,
}

fn elapsed<T: Ord + Copy + Sub<Output = T>>(from: T, secs: T, now: T) -> bool {
    now >= from && now - from >= secs
}

/// What a report is at the caller's `now`, over the window's table `w` (`moderation_action`, [`crate::window::spec_from_policy`])
/// and the readings: see the module for the order and each sentence. A function of the readings and of `now` only to
/// close the window; a vote against, a withhold and a takedown do not change with `now`.
pub fn report_state<T: Ord + Copy + Sub<Output = T>>(w: &WindowSpec<T>, r: &Readings<T>, now: T) -> ReportState {
    if r.taken_down {
        return ReportState::TakenDown;
    }
    if r.withhold || r.lifted {
        return ReportState::Gated;
    }
    let Some(opened) = r.opened else { return ReportState::Open };
    if r.keep {
        return ReportState::Keep;
    }
    match r.vote {
        Vote::For => ReportState::Keep,
        Vote::Against => ReportState::Gated,
        Vote::Contested => ReportState::Open,
        Vote::Uncarried if elapsed(opened, w.secs, now) => ReportState::Gated,
        Vote::None if elapsed(opened, w.secs, now) => ReportState::Removed,
        Vote::Uncarried | Vote::None => ReportState::Open,
    }
}

/// What one viewer is shown.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Viewer {
    /// In plain view.
    Shown,
    /// Held back: behind the interstitial, or gone.
    Held,
    /// Behind the interstitial, and the viewer's own signed row chose to see it.
    ShownByChoice,
}

/// A row as [`held_for`] reads it: a `view_consent:{class}` row and a `withdraws` of one. Every default fails closed.
pub trait ModerationRow: Row {
    /// The row is a `view_consent:{class}`. Default: no.
    fn is_view_consent(&self) -> bool {
        false
    }
    /// On a view-consent: its `{class}`, the flag it answers (`reported`, `infohazard`). Default: none (answers none).
    fn view_class(&self) -> Option<&str> {
        None
    }
    /// On a view-consent: its `sub` (the viewer it is about). Default: none (counts for no one).
    fn view_sub(&self) -> Option<&Self::Key> {
        None
    }
    /// On a view-consent: the item it names under `refs.also.cites`. Default: none.
    fn view_cites(&self) -> &[Self::Id] {
        &[]
    }
    /// On a view-consent: it is placed where the item it cites is placed (the caller's [`crate::audience`] reading).
    /// Default: no.
    fn view_placed(&self) -> bool {
        false
    }
    /// On a `withdraws` of a view-consent: the row it withdraws. Default: none.
    fn view_withdraws(&self) -> Option<&Self::Id> {
        None
    }
    /// On a `content_class:{class}` flag (`SeatRow::content_flag`): its `{class}`. Default: none.
    fn flag_class(&self) -> Option<&str> {
        None
    }
    /// On a content flag: the item it is against. Default: none.
    fn flag_item(&self) -> Option<&Self::Id> {
        None
    }
    /// On a `withdraws` of a content flag: the row it withdraws. Default: none.
    fn flag_withdraws(&self) -> Option<&Self::Id> {
        None
    }
}

struct AsWithdraw<'a, R>(&'a R);

impl<R: ModerationRow> WithdrawRow for AsWithdraw<'_, R> {
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.0.id()
    }
    fn signer(&self) -> &R::Key {
        self.0.signer()
    }
}

// whether view-consent `p` has an admitted withdrawal among the concluded rows (rule 1: the consent names no subject to the
// withdrawal reading, so only the signer's own key ends it)
fn withdrawn<R: ModerationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    p: usize,
    flag: bool,
) -> bool {
    let pr = c.g.row(p);
    let past = |a: &R::Id, b: &R::Id| -> Result<bool, R::Id> {
        match (c.g.idx(a), c.g.idx(b)) {
            (Some(x), Some(y)) => Ok(c.g.in_past(x, y)),
            (None, _) => Err(a.clone()),
            (_, None) => Err(b.clone()),
        }
    };
    let no_key = |_: &R::Key| false;
    let no_pair = |_: &R::Key, _: &R::Key| false;
    let no_row = |_: &R::Key, _: &R::Key| -> Option<R::Id> { None };
    let no_id = |_: &R::Id| false;
    let no_owner = |_: &R::Id, _: &R::Key| -> Option<(R::Key, BTreeSet<R::Id>)> { None };
    let who = Parties {
        not_affiliation: &no_key,
        same_person: &no_pair,
        same_author,
        proxy_live: &no_row,
        delegate_live: &no_row,
        owner_recovery: &no_row,
        owner_at_head: &no_owner,
        competing: &no_key,
        kept: &no_id,
    };
    c.cs().iter().any(|&w| {
        let wr = c.g.row(w);
        (if flag { wr.flag_withdraws() } else { wr.view_withdraws() }) == Some(pr.id())
            && withdraws::admits(&AsWithdraw(wr), &AsWithdraw(pr), &past, &who).is_ok()
    })
}

/// Whether `viewer` has a live view-consent for `item` answering the flag `class`: a concluded `view_consent` whose signer
/// and `sub` are both the viewer, of that class, citing the item, placed where the item is placed, and not ended by an
/// admitted withdrawal of its signer. Another person's consent is never the viewer's.
pub fn consented<R: ModerationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    viewer: &R::Key,
    item: &R::Id,
    class: &str,
) -> bool {
    c.cs().iter().any(|&i| {
        let r = c.g.row(i);
        r.is_view_consent()
            && r.view_class() == Some(class)
            && r.signer() == viewer
            && r.view_sub() == Some(viewer)
            && r.view_cites().contains(item)
            && r.view_placed()
            && !withdrawn(c, same_author, i, false)
    })
}

/// What `viewer` is shown of an item in `state` (the flag `class` the gate answers: `reported` for a report): see the
/// module. Only a [`ReportState::Gated`] item is read against the viewer's consent.
pub fn held_for<R: ModerationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    state: ReportState,
    viewer: &R::Key,
    item: &R::Id,
    class: &str,
) -> Viewer {
    match state {
        ReportState::Open | ReportState::Keep => Viewer::Shown,
        ReportState::Removed | ReportState::TakenDown => Viewer::Held,
        ReportState::Gated if consented(c, same_author, viewer, item, class) => Viewer::ShownByChoice,
        ReportState::Gated => Viewer::Held,
    }
}

/// An objection (`objection:raised`) to a duty holder's act, as the caller's node holds it.
#[derive(Clone, Debug)]
pub struct Objection<K, T> {
    /// The signer.
    pub by: K,
    /// The instant it states for itself.
    pub signed: T,
    /// The instant the caller's node first held it.
    pub first_held: T,
}

/// Where the members' lift of an act stands.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LiftStanding {
    /// Not lifted: the act stands, and `open` says whether the window still is (objections can still arrive).
    Stands {
        /// The window has not closed at the caller's `now`.
        open: bool,
    },
    /// Lifted: a strict majority of the members seated at the act's head, its author apart, objected in time. Lifted for
    /// good (a later instant does not undo it).
    Lifted,
}

/// Whether the window of the act whose lift is read closes (CC 4.5.13, "The lift of an agent's removal").
///
/// The caller states it. **The default is [`WindowCloses::Yes`]**: a caller that states nothing keeps the close, as every act but one
/// reads it. Only the lift of a lone removal of an agent's key reads no window ("The re-seating row reads no window ... It concludes
/// whenever its objections meet the count"): there no objection is late, and the act stands open for ever. The freshness rule is not
/// touched by it: an objection first held more than `fresh` after it was signed still counts for nothing.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[non_exhaustive]
pub enum WindowCloses {
    /// The window closes at `act_held + secs`: an objection first held at or after it is no voice, and the act's `open` ends there.
    #[default]
    Yes,
    /// The act reads no window (the lift of an agent's removal): no objection is late, and the lift stays [`LiftStanding::Stands`] with
    /// `open: true` until the objections meet the count.
    No,
}

/// What the lift still needs.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Missing<K> {
    /// The voices still needed to carry the lift (`0` once it is carried). Where it is more than `unheard` holds, no lift
    /// is possible (the author one of two members; or the window closed).
    pub needed: usize,
    /// The members seated at the act's head, the author apart, whose objection does not count (they have not objected, or
    /// their objection was stale or late). Empty once the window closed.
    pub unheard: BTreeSet<K>,
}

/// The voices a lift needs of `base` members (the act's author apart): more than a half, never fewer than two
/// ([`Policy::Lift`]; the same count [`crate::seat::group_count`] reads).
pub fn voices_needed(base: usize) -> usize {
    crate::seat::overturn_needed(base)
}

fn window_open<T: Ord + Copy + Sub<Output = T>>(act_held: T, secs: T, now: T, closes: WindowCloses) -> bool {
    closes == WindowCloses::No || !elapsed(act_held, secs, now)
}

// the members of the lift's count: those seated at the act's head, the author apart
fn base_of<K: Ord + Clone>(members: &BTreeSet<K>, author: &K) -> BTreeSet<K> {
    members.iter().filter(|k| *k != author).cloned().collect()
}

// the voices: each member (the author apart) with an objection first held within `fresh` of its signed instant and
// before the window closed at the caller's node
fn voices_of<K: Ord + Clone, T: Ord + Copy + Sub<Output = T>>(
    base: &BTreeSet<K>,
    objections: &[Objection<K, T>],
    act_held: T,
    secs: T,
    fresh: T,
    closes: WindowCloses,
) -> BTreeSet<K> {
    objections
        .iter()
        .filter(|o| base.contains(&o.by))
        .filter(|o| o.first_held <= o.signed || o.first_held - o.signed <= fresh)
        .filter(|o| closes == WindowCloses::No || o.first_held < act_held || o.first_held - act_held < secs)
        .map(|o| o.by.clone())
        .collect()
}

/// Where the lift of the duty holder's act stands at the caller's `now`. `members`: the persons seated at the head the act
/// names ([`crate::seat::members_at`], less the agents); `author`: the act's author (apart: no voice, not counted over);
/// `objections`: every `objection:raised` row naming the act the node holds; `act_held`: the instant the node first held
/// the act (its window opens there); `window`: the table of `moderation_overturn` ([`crate::window::spec_from_policy`],
/// its `secs`); `fresh`: the freshness window `W`, in the same units. An objection by a non-member, the author, or one
/// first held later than `W` after it was signed counts for nothing; one signer counts once. `closes`: whether the act's window closes
/// ([`WindowCloses`]; pass [`WindowCloses::default`] to keep the close, and [`WindowCloses::No`] for the lift of a lone removal of an
/// agent's key, which reads no window).
#[allow(clippy::too_many_arguments)]
pub fn lift_standing<K: Ord + Clone, T: Ord + Copy + Sub<Output = T>>(
    members: &BTreeSet<K>,
    author: &K,
    objections: &[Objection<K, T>],
    act_held: T,
    window: &WindowSpec<T>,
    fresh: T,
    now: T,
    closes: WindowCloses,
) -> LiftStanding {
    let base = base_of(members, author);
    let voices = voices_of(&base, objections, act_held, window.secs, fresh, closes);
    let met = group_count(
        &GroupCount { policy: Some(Policy::Lift), offer: true, to: &[], members: &base, voices: &voices, need: None },
        |_| 1,
    )
    .unwrap_or(false);
    if met {
        LiftStanding::Lifted
    } else {
        LiftStanding::Stands { open: window_open(act_held, window.secs, now, closes) }
    }
}

/// What the lift of the act still needs ("N more objections needed"): the arguments are [`lift_standing`]'s. `needed` is
/// [`voices_needed`] of the base less the voices counted; `unheard` the members of the base with no counted objection while
/// the window is open, and none after it closed (with [`WindowCloses::No`] it never closes).
#[allow(clippy::too_many_arguments)]
pub fn objections_missing<K: Ord + Clone, T: Ord + Copy + Sub<Output = T>>(
    members: &BTreeSet<K>,
    author: &K,
    objections: &[Objection<K, T>],
    act_held: T,
    window: &WindowSpec<T>,
    fresh: T,
    now: T,
    closes: WindowCloses,
) -> Missing<K> {
    let base = base_of(members, author);
    let voices = voices_of(&base, objections, act_held, window.secs, fresh, closes);
    let needed = voices_needed(base.len()).saturating_sub(voices.len());
    let unheard = if window_open(act_held, window.secs, now, closes) {
        base.iter().filter(|k| !voices.contains(*k)).cloned().collect()
    } else {
        BTreeSet::new()
    };
    Missing { needed, unheard }
}

/// What an item is, from the concluded rows (CC 4.5.13, "A moderator's withhold").
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Item {
    /// No withhold stands, none was lifted and no vote went against it.
    Shown,
    /// After a lift or a vote against: consent-gated, never plain.
    Gated,
    /// Held by a withhold that stands.
    Held,
}

/// A withhold that stands: the flag row, its signer and its class.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Flag<I, K> {
    /// The flag row's id.
    pub id: I,
    /// Its signer.
    pub signer: K,
    /// Its `{class}`.
    pub class: String,
}

/// [`item_state`]'s answer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ItemRead<I, K> {
    /// Held, gated or shown.
    pub item: Item,
    /// Every withhold that stands, ascending by id: "the flag" for a single display is the first.
    pub flags: Vec<Flag<I, K>>,
    /// The classes a reader's own consent must answer: that of every withhold that stands or was lifted, and the report's where the vote gated
    /// the item.
    pub needs: Vec<String>,
}

/// What an item is (CC 4.5.13, "A moderator's withhold"). A WITHHOLD is a `content_class:{class}` row against the item
/// ([`ModerationRow::flag_item`]), signed by a holder of `moderate` at the head it names ([`crate::seat::content_withhold`]: a flag that names no
/// head, or whose signer holds no such duty there, is the proposal that opens the window, and no withhold). It is a lone act of that duty and
/// reads through the end rule (E1 to E8) as slash, takedown and quarantine do, with no carve-out. It ends by its signer's withdrawal
/// ([`ModerationRow::flag_withdraws`]), or by the members' lift (`moderation_overturn`). Another moderator's act does not end it (a second flag
/// is a second withhold) and a reconsideration row alone ends nothing. [`Item::Held`] while any withhold stands; [`Item::Gated`] after a lift or
/// where the members' `vote` gated it (never plain): it went against, or `window_closed` and votes were counted and nothing carried
/// ([`Vote::Uncarried`]); else [`Item::Shown`]. `window_closed`: the report's window has closed at the caller's instant. `report_class`: the class a vote against gates under
/// (`reported`). [`report_state`] is untouched; a host passes `withhold` to it as `item != Shown` where it wants one word. Persist passed
/// `withhold: false` until this read. `moderation.py`'s `item_state`.
#[allow(clippy::too_many_arguments)]
pub fn item_state<R, S>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    item: &R::Id,
    own: Option<&R::Key>,
    vote: Vote,
    window_closed: bool,
    report_class: &str,
) -> ItemRead<R::Id, R::Key>
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
{
    use crate::seat::{content_withhold, Withhold};
    let mut idx: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| {
            let r = c.g.row(i);
            r.content_flag() && r.flag_item() == Some(item)
        })
        .collect();
    idx.sort_by(|&a, &b| c.g.row(a).id().cmp(c.g.row(b).id()));
    let (mut stands, mut lifted): (Vec<usize>, Vec<usize>) = (Vec::new(), Vec::new());
    for i in idx {
        let w = content_withhold(c, law, spec, c.g.row(i).id(), own);
        if w == Withhold::No || withdrawn(c, same_author, i, true) {
            continue;
        }
        match w {
            Withhold::Stands => stands.push(i),
            Withhold::Lifted => lifted.push(i),
            _ => {}
        }
    }
    let class = |i: usize| c.g.row(i).flag_class().unwrap_or("").to_string();
    let against = vote == Vote::Against || (vote == Vote::Uncarried && window_closed);
    let state = if !stands.is_empty() {
        Item::Held
    } else if !lifted.is_empty() || against {
        Item::Gated
    } else {
        Item::Shown
    };
    let mut needs: BTreeSet<String> = stands.iter().chain(lifted.iter()).map(|&i| class(i)).collect();
    if against {
        needs.insert(report_class.to_string());
    }
    ItemRead {
        item: state,
        flags: stands
            .iter()
            .map(|&i| Flag { id: c.g.row(i).id().clone(), signer: c.g.row(i).signer().clone(), class: class(i) })
            .collect(),
        needs: needs.into_iter().collect(),
    }
}

/// What `viewer` is shown of an item whose read is `read`: a held or gated item only where the viewer's own standing `view_consent:{class}`
/// naming it answers the class of EVERY entry of [`ItemRead::needs`] ([`consented`]); a reader's consent serves that reader alone.
pub fn item_held_for<R: ModerationRow>(
    c: &Concluded<'_, R>,
    same_author: &dyn Fn(&R::Key, &R::Key) -> bool,
    read: &ItemRead<R::Id, R::Key>,
    viewer: &R::Key,
    item: &R::Id,
) -> Viewer {
    if read.item == Item::Shown {
        return Viewer::Shown;
    }
    if !read.needs.is_empty() && read.needs.iter().all(|k| consented(c, same_author, viewer, item, k)) {
        Viewer::ShownByChoice
    } else {
        Viewer::Held
    }
}
