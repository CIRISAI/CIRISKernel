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
//!    `ReportWord::Lifted` ([`LiftStanding::Lifted`], and the act it lifted no longer in force).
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
//! objected within the 48-hour window ... Only a member seated at the head the act names counts ... The floor is two
//! voices. The author's own objection is no voice, and the author is not among the members the majority is taken of.
//! Short of that count when the window closes, the act stands." The count is [`crate::seat::group_count`] under
//! [`Policy::Lift`] (the one the seat lane reads), never a second count. The window is measured from the instant the
//! caller's node first held the act ("the clock of a window ... nodes may differ while it is open"): an objection first
//! held at or after `act_held + window.secs` is no voice, and so is one that has the act's counting withdrawal in its own past
//! ([`objection_after_release`]). There is no freshness window (`v1.0-rc26` has no such sentence).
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
    /// The window closed undefended: removed, and the tombstone names the proposal. The item is held back at once; its bytes are kept withheld for
    /// [`removal_withheld_secs`] on the host's own clock, then deleted (#188).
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

/// What a report is, in the one reading both [`report_state`] and [`item_state`] use (`REPORTS.md` R8): whether a counting withhold answers it,
/// and how.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum ReportWord {
    /// No counting withhold answers it: the window and the votes read it.
    NotAnswered,
    /// A counting withhold stands: the item is held.
    Standing,
    /// The withhold was ended by its signer's withdrawal that counts: the item is shown again.
    TakenBack,
    /// The members lifted it: consent-gated, never plain again.
    Lifted,
    /// The withhold's signer's seat ended with no clean receipt: it no longer stands, so another moderator's keep or the votes are read (a keep, or
    /// `for` carried, keeps; else gated).
    OutOfForce,
    /// A reading waits or a fact is not given: gated, never removed.
    CannotSay,
}

/// What the caller's lanes conclude about one report. Build it with [`Readings::new`].
#[derive(Clone, Copy, Debug)]
#[non_exhaustive]
pub struct Readings<T> {
    /// The instant the report's window opened at the caller's node (its holding of the `content_class:reported` row
    /// raised in the room); `None` for a report filed privately with the duty holder, which opens no window.
    pub opened: Option<T>,
    /// A moderator's approve-to-keep is held and counts: [`keep_counts`] over it, never [`crate::seat::act_in_force`] (a keep signed before its signer's
    /// seat ended goes on counting, so an item a moderator kept is not removed because that moderator left).
    pub keep: bool,
    /// What a counting withhold makes of the report ([`report_word`]); [`ReportWord::NotAnswered`] where none answers it.
    pub word: ReportWord,
    /// A duty holder's takedown notice under a legal basis stands ([`crate::withdraws::taken_down`] is not empty).
    pub taken_down: bool,
    /// The members' count ([`Vote::read`]).
    pub vote: Vote,
}

impl<T> Readings<T> {
    /// A report opened at `opened` (`None`: filed privately) with the members' `vote`; no keep, no withhold, no takedown. Set the fields it
    /// answers.
    pub fn new(opened: Option<T>, vote: Vote) -> Self {
        Readings { opened, keep: false, word: ReportWord::NotAnswered, taken_down: false, vote }
    }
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
    match r.word {
        ReportWord::Standing | ReportWord::Lifted | ReportWord::CannotSay => return ReportState::Gated,
        ReportWord::TakenBack => return ReportState::Open,
        ReportWord::OutOfForce => {
            return if r.keep || r.vote == Vote::For { ReportState::Keep } else { ReportState::Gated };
        }
        ReportWord::NotAnswered => {}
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
    /// On the row where a report's ballots landed (the window's landing): the report it landed. Default: none.
    fn landing_of(&self) -> Option<&Self::Id> {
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
    /// The instant the caller's node first held it.
    pub first_held: T,
    /// It has, in its own past, a counting withdrawal of the withhold it objects to: it was signed knowing the act was over, and is no voice of the
    /// lift (#180). Fill it from [`objection_after_release`]; `false` where the act is no withhold, or where neither row has the other in its past.
    pub after_release: bool,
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
/// whenever its objections meet the count"): there no objection is late, and the act stands open for ever.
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

/// The members' lift of ONE duty holder's act, as the host counts it: [`lift_standing`]'s arguments for that act (0.20.0, #208). The host states them for the acts it
/// holds objections to; the kernel reads the count ([`in_force`]) and which acts the lift reaches ([`lift_reaches`]).
#[derive(Clone, Debug)]
pub struct LiftFacts<K, T> {
    /// The persons seated at the head the act names (the agents less).
    pub members: BTreeSet<K>,
    /// The act's author (apart).
    pub author: K,
    /// Every `objection:raised` row naming the act that the node holds.
    pub objections: Vec<Objection<K, T>>,
    /// The instant the node first held the act.
    pub act_held: T,
    /// The table of `moderation_overturn`.
    pub window: WindowSpec<T>,
    /// The caller's instant.
    pub now: T,
    /// Whether the act's window closes.
    pub closes: WindowCloses,
}

impl<K: Ord + Clone, T: Ord + Copy + Sub<Output = T>> LiftFacts<K, T> {
    /// Whether the members' lift stands ([`lift_standing`] says [`LiftStanding::Lifted`]).
    pub fn lifted(&self) -> bool {
        lift_standing(&self.members, &self.author, &self.objections, self.act_held, &self.window, self.now, self.closes)
            == LiftStanding::Lifted
    }
}

/// Whether the members' lift reaches act `r` at all (CC 4.5.13, "What no lift reaches": "A removal on an immediate-removal basis is not objectable"): a takedown notice
/// only on a basis that withholds first ([`crate::seat::liftable_basis`]); every other lone act has no basis and is reached. (A moderator's ruling on a report filed
/// privately, and a removal from the roster, are no lone act of a duty holder the kernel holds: a host presents no objection to them.) `moderation.py` `lift_reaches`.
pub fn lift_reaches<R: crate::seat::SeatRow>(r: &R) -> bool {
    crate::seat::liftable_basis(r)
}

/// THE ONE ANSWER: whether a duty holder's act is in force (0.20.0, #208): [`crate::seat::act_in_force`] (concluded, in force by the end rule, not lifted by a counted lift
/// row, a takedown not reversed) AND not lifted by the members' objections, which are no row and which [`LiftFacts`] counts. `lifts` gives, for an act, the facts of its
/// lift where the host holds objections to it; `None` where it holds none. A lift that does not reach the act ([`lift_reaches`]) reads nothing. `moderation.py` `in_force`.
pub fn in_force<R, S, T>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    act: &R::Id,
    own: Option<&R::Key>,
    lifts: &dyn Fn(&R::Id) -> Option<LiftFacts<R::Key, T>>,
) -> bool
where
    R: crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
    T: Ord + Copy + Sub<Output = T>,
{
    if !crate::seat::act_in_force(c, law, spec, act, own) {
        return false;
    }
    let Some(i) = c.g.idx(act) else { return false };
    !(lift_reaches(c.g.row(i)) && lifts(act).is_some_and(|f| f.lifted()))
}

/// What the lift still needs.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Missing<K> {
    /// The voices still needed to carry the lift (`0` once it is carried). Where it is more than `unheard` holds, no lift
    /// is possible (the author one of two members; or the window closed).
    pub needed: usize,
    /// The members seated at the act's head, the author apart, whose objection does not count (they have not objected, or
    /// their objection was late or after the release). Empty once the window closed.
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

// the voices: each member (the author apart) with an objection that is not after the release of the act and was first held before the window closed at
// the caller's node
fn voices_of<K: Ord + Clone, T: Ord + Copy + Sub<Output = T>>(
    base: &BTreeSet<K>,
    objections: &[Objection<K, T>],
    act_held: T,
    secs: T,
    closes: WindowCloses,
) -> BTreeSet<K> {
    objections
        .iter()
        .filter(|o| base.contains(&o.by))
        .filter(|o| !o.after_release)
        .filter(|o| closes == WindowCloses::No || o.first_held < act_held || o.first_held - act_held < secs)
        .map(|o| o.by.clone())
        .collect()
}

/// Where the lift of the duty holder's act stands at the caller's `now`. `members`: the persons seated at the head the act
/// names ([`crate::seat::members_at`], less the agents); `author`: the act's author (apart: no voice, not counted over);
/// `objections`: every `objection:raised` row naming the act the node holds; `act_held`: the instant the node first held
/// the act (its window opens there); `window`: the table of `moderation_overturn` ([`crate::window::spec_from_policy`],
/// its `secs`). An objection by a non-member, the author, or one that is after the release of the act ([`Objection::after_release`]) counts for
/// nothing; one signer counts once. There is no freshness window argument (0.20.0, #180): the Constitution no longer has the sentence. `closes`: whether the act's window closes
/// ([`WindowCloses`]; pass [`WindowCloses::default`] to keep the close, and [`WindowCloses::No`] for the lift of a lone removal of an
/// agent's key, which reads no window).
#[allow(clippy::too_many_arguments)]
pub fn lift_standing<K: Ord + Clone, T: Ord + Copy + Sub<Output = T>>(
    members: &BTreeSet<K>,
    author: &K,
    objections: &[Objection<K, T>],
    act_held: T,
    window: &WindowSpec<T>,
    now: T,
    closes: WindowCloses,
) -> LiftStanding {
    let base = base_of(members, author);
    let voices = voices_of(&base, objections, act_held, window.secs, closes);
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
    now: T,
    closes: WindowCloses,
) -> Missing<K> {
    let base = base_of(members, author);
    let voices = voices_of(&base, objections, act_held, window.secs, closes);
    let needed = voices_needed(base.len()).saturating_sub(voices.len());
    let unheard = if window_open(act_held, window.secs, now, closes) {
        base.iter().filter(|k| !voices.contains(*k)).cloned().collect()
    } else {
        BTreeSet::new()
    };
    Missing { needed, unheard }
}

/// What an item is, from the concluded rows (CC 4.5.13, "A moderator's withhold"; `REPORTS.md`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum Item {
    /// No withhold stands and nothing gates it.
    Shown,
    /// After a lift, a vote against or a withhold out of force: consent-gated, never plain.
    Gated,
    /// Held by a withhold that stands.
    Held,
    /// A report of it was undefended: no decision answered that report, no ballot was counted on it, and its window closed (R10). The item is held back at
    /// once and its bytes are NOT yet deleted: a host keeps them withheld for [`removal_withheld_secs`], on its own clock from the instant it executes the
    /// tombstone, and deletes them after (CC 4.5.13, "How the fallback closes"; `REPORTS.md` R19, #188). [`ItemRead::withheld_secs`] says it.
    Removed,
    /// A duty holder's takedown notice under a legal basis stands.
    TakenDown,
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
    /// The item.
    pub item: Item,
    /// Every withhold that stands, ascending by id: "the flag" for a single display is the first.
    pub flags: Vec<Flag<I, K>>,
    /// The classes a reader's own consent must answer: that of every withhold that stands or was lifted, and the report's where the vote gated
    /// the item.
    pub needs: Vec<String>,
    /// For an item that reads [`Item::Removed`]: how long the host keeps its bytes withheld before it deletes them ([`removal_withheld_secs`]), on its own clock from
    /// the instant it executes the tombstone. `None` for every other reading.
    pub withheld_secs: Option<i64>,
}

/// What one report makes of the item ([`item_answer`]), read with the decisions on the item's other reports (R10).
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct ReportRead<I> {
    /// The report row's id.
    pub id: I,
    /// What a counting withhold makes of it.
    pub word: ReportWord,
    /// What the item is by this report alone. A host deletes in the name of a report that reads [`Item::Removed`], and only where the item
    /// ([`ItemRead::item`]) is removed as well.
    pub item: Item,
}

/// [`item_answer`]'s answer.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct ItemAnswer<I, K> {
    /// The item over all its reports, as [`item_state`] reads it.
    pub read: ItemRead<I, K>,
    /// What each report makes of it, in the order given.
    pub reports: Vec<ReportRead<I>>,
}

/// The members' lifts the host counted: the flag's index and the objections the lift was counted over.
type LiftsBy<I> = [(usize, Vec<I>)];

/// One report of an item as the host reads it. Build it with [`ItemReport::new`]; `readings.word` is set by [`item_state`] (the host's value is ignored).
#[derive(Clone, Debug)]
#[non_exhaustive]
pub struct ItemReport<I, T> {
    /// The report row's id (the row `content_class:reported`, the window's opening).
    pub id: I,
    /// What the host's lanes conclude about it: the window's opening instant, a keep, a takedown, the vote.
    pub readings: Readings<T>,
    /// The rows where its ballots landed: several members may sign the landing of one count. A report that has ANY of them in its past has the count
    /// in its past and is a new matter as to it (R10), so state every one you hold; none stated: the count answers every other report.
    pub landings: Vec<I>,
    /// The moderators' keep rows on it: two moderators may each keep one report. Each keep is a decision of its own, so one answers another report
    /// unless ITS row is in that report's past; state every one you hold; none stated: the keep answers every other report.
    pub keep_rows: Vec<I>,
}

impl<I, T> ItemReport<I, T> {
    /// A report with no stated landings and no stated keep rows.
    pub fn new(id: I, readings: Readings<T>) -> Self {
        ItemReport { id, readings, landings: Vec::new(), keep_rows: Vec::new() }
    }
}

// Whether the row is placed in the room `room` (a duty holder acts for the room the duty is in; #177). The host hands in the item's room, and it is
// never read as "the same as the flag's".
fn over_room<R: crate::seat::SeatRow>(r: &R, room: &R::Id) -> bool {
    r.obj() == Some(crate::seat::Obj::Row(room.clone()))
}

// The content flags against `item` that are over the item's own room, ascending by id (`moderation.py` `withholds_of`).
fn flags_of<R: ModerationRow + crate::seat::SeatRow>(
    c: &Concluded<'_, R>,
    item: &R::Id,
    item_room: &R::Id,
) -> Vec<usize> {
    let mut idx: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| {
            let r = c.g.row(i);
            r.content_flag() && r.flag_item() == Some(item) && over_room(r, item_room)
        })
        .collect();
    idx.sort_by(|&a, &b| c.g.row(a).id().cmp(c.g.row(b).id()));
    idx
}

/// The withholds of an item that count at a reader, read once (the persons reading and the seat reading are built once per withhold, and an item with
/// no flag costs nothing): each flag's word and the rows that ended it. See [`withhold_reading`].
pub struct FlagReadings<R: Row> {
    /// `(flag index, its word, the indices of the rows that ended it)`, ascending by flag id.
    pub flags: Vec<(usize, ReportWord, Vec<usize>)>,
    _row: core::marker::PhantomData<R>,
}

/// Read the withholds of `item`, which is placed in `item_room`, over that room only ([`withhold_reading`] for each flag).
pub fn flag_readings<R, S>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    item: &R::Id,
    item_room: &R::Id,
    own: Option<&R::Key>,
) -> FlagReadings<R>
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
{
    let flags = flags_of(c, item, item_room)
        .into_iter()
        .filter_map(|fi| withhold_reading(c, law, spec, fi, own).map(|(w, ends)| (fi, w, ends)))
        .collect();
    FlagReadings { flags, _row: core::marker::PhantomData }
}

// The withdrawals of the withhold `fi` (its signer's person's, from any live device), and of those the ones that count (R4: by cases (a) and (c) of R1, read
// for the seat the withhold stood on). The one list `withhold_reading` reads for a keep and `objection_after_release` reads for the order.
// `moderation.py` `counting_withdrawals`.
#[allow(clippy::too_many_arguments)]
fn withdrawals_of<R, S>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    q: &crate::seat::Seats<'_, '_, R, S>,
    pp: &crate::seat::Persons<'_, R>,
    fi: usize,
    key: &R::Key,
    obj: &crate::seat::Obj<R::Id, R::Key>,
    own: Option<&R::Key>,
) -> (Vec<usize>, Vec<usize>)
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
{
    use crate::seat::{row_counts, withdrawal_is_its_persons};
    let f = c.g.row(fi);
    let ws: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&w| {
            let x = c.g.row(w);
            x.flag_withdraws() == Some(f.id()) && withdrawal_is_its_persons(c, law, q.spec(), w, fi)
        })
        .collect();
    let keeps: Vec<usize> = ws.iter().copied().filter(|&w| row_counts(c, law, q, pp, w, key, obj, own)).collect();
    (ws, keeps)
}

/// THE MEMBERS' LIFT READ FROM THE ROWS (CIRISKernel#249): [`LiftFacts`] for the act `act`, or `None` where the act is not held and concluded, names no room, or `first_held` gives
/// no instant for it. `first_held` is the host's instant for a row (the only fact left to it: instants are no row); `window`, `now` and `closes` are as [`lift_standing`] takes
/// them.
///
/// * [`LiftFacts::members`]: the persons seated at the act's head, the agents less, and the act's author apart (no voice, not counted over). Where a deputy acted, the holder
///   whose seat the act counts under is the author ([`crate::seat::act_author`]), the deputy too.
/// * [`LiftFacts::author`]: the first of the author's keys.
/// * [`LiftFacts::objections`]: each concluded `objection:raised` row naming the act (a cosignature whose `of` is the act), by the end rule, not taken back by its person, with
///   [`Objection::by`] the PERSON it counts for. It is read as every vote is, and as a ballot's voice is: `Persons::vote_own` ("A vote is read in the past of the row it is on. It
///   counts unless that row has the eviction in its past, so an eviction never changes a count made without it", CC 2.6.1.7), so a ballot and an objection from one device always
///   agree. One person objecting from two devices is one voice ([`lift_standing`] counts a person once). [`Objection::after_release`] is [`objection_after_release`].
///
/// `moderation.py` `lift_facts`.
#[allow(clippy::too_many_arguments)]
pub fn lift_facts<R, S, T>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    act: &R::Id,
    own: Option<&R::Key>,
    window: &WindowSpec<T>,
    now: T,
    closes: WindowCloses,
    first_held: &dyn Fn(&R::Id) -> Option<T>,
) -> Option<LiftFacts<R::Key, T>>
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
    T: Ord + Copy + Sub<Output = T>,
{
    let ai = c.g.idx(act)?;
    let act_held = first_held(act)?;
    let (members, author, voices) = crate::seat::lift_read(c, law, spec, ai)?;
    let mut objections = Vec::new();
    for (by, oi) in voices {
        let o = c.g.row(oi);
        let Some(held) = first_held(o.id()) else { continue };
        let after_release = objection_after_release(c, law, spec, act, o.id(), own);
        objections.push(Objection { by, first_held: held, after_release });
    }
    let author = author.first().cloned().unwrap_or_else(|| c.g.row(ai).signer().clone());
    Some(LiftFacts { members, author, objections, act_held, window: window.clone(), now, closes })
}

/// Whether the objection row `objection` has, in its own past, a counting withdrawal of the withhold `withhold` (#180; `REPORTS.md` R18): it was signed
/// knowing the withhold was over, and is no voice of its lift. Where neither has the other in its past there is no order, and the objection counts. What a
/// host fills [`Objection::after_release`] from. `moderation.py` `objection_after_release`.
pub fn objection_after_release<R, S>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    withhold: &R::Id,
    objection: &R::Id,
    own: Option<&R::Key>,
) -> bool
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
{
    let (Some(fi), Some(oi)) = (c.g.idx(withhold), c.g.idx(objection)) else { return false };
    let Some(obj) = c.g.row(fi).obj() else { return false };
    let q = crate::seat::Seats::new(c, law, spec, own);
    let pp = crate::seat::persons_over(c, law, spec, &obj);
    let key = crate::seat::seat_key(c, law, spec, fi, &obj);
    let (_, keeps) = withdrawals_of(c, law, &q, &pp, fi, &key, &obj, own);
    keeps.iter().any(|&w| c.g.in_past(w, oi))
}

/// What the content flag `fi` (an index) is, when it counts at this reader (`REPORTS.md` R1 to R6): `None` where it is no withhold or does not
/// count (as if not held), else its word and the rows (indices) that ended it (a withdrawal or a lift; the seat's end where it fell out of
/// force). A signer may always withdraw their own row: a withdrawal that is no keep still ends the withhold and reads as out of force. The
/// seat lane's own readings carry it: [`crate::seat::content_withhold`], [`crate::seat::lifts_of`], [`crate::seat::row_counts`],
/// [`crate::seat::lone_act_in_force`]; the seat and persons readings are built once here. `moderation.py` `withhold_reading`.
pub fn withhold_reading<R, S>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    fi: usize,
    own: Option<&R::Key>,
) -> Option<(ReportWord, Vec<usize>)>
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
{
    use crate::seat::{
        content_withhold, lifts_of, lone_act_in_force, persons_over, row_counts, seat_ends, seat_key, Seats, Withhold,
    };
    let g = &c.g;
    let f = g.row(fi);
    let obj = f.obj()?;
    if content_withhold(c, law, spec, f.id(), own) == Withhold::No {
        return None;
    }
    let q = Seats::new(c, law, spec, own);
    let pp = persons_over(c, law, spec, &obj);
    let key = seat_key(c, law, spec, fi, &obj);
    if !row_counts(c, law, &q, &pp, fi, &key, &obj, own) {
        return None;
    }
    let lifts = lifts_of(c, &q, f.id());
    let (ws, keeps) = withdrawals_of(c, law, &q, &pp, fi, &key, &obj, own);
    let late: Vec<usize> = ws.iter().copied().filter(|w| !keeps.contains(w)).collect();
    if !lifts.is_empty() {
        if keeps.iter().any(|&k| lifts.iter().any(|&l| g.in_past(k, l))) {
            return Some((ReportWord::TakenBack, keeps));
        }
        return Some((ReportWord::Lifted, lifts));
    }
    if !keeps.is_empty() {
        return Some((ReportWord::TakenBack, keeps));
    }
    if !late.is_empty() {
        return Some((ReportWord::OutOfForce, late));
    }
    if lone_act_in_force(c, law, spec, f.id(), own, "moderate") {
        Some((ReportWord::Standing, Vec::new()))
    } else {
        Some((ReportWord::OutOfForce, seat_ends(c, law, &q, &pp, &key, &obj)))
    }
}

/// Whether a moderator's approve-to-keep, the row `keep`, counts at this reader (CC 4.5.13; `REPORTS.md` R11, R15): it has concluded, it is placed in
/// `item_room`, the room of the item it keeps (the host hands it in), its signer held `moderate` over that room at the head it names, and it counts by the cases a withhold does ([`crate::seat::row_counts`]). It does not fall with its
/// signer's seat: one signed before the seat ended goes on counting, receipt or none. What [`Readings::keep`] is filled from. `moderation.py`
/// `keep_counts`.
pub fn keep_counts<R, S>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    keep: &R::Id,
    item_room: &R::Id,
    own: Option<&R::Key>,
) -> bool
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
{
    use crate::seat::{held_at_head, persons_over, row_counts, seat_key, Seats};
    let Some(i) = c.g.idx(keep) else { return false };
    let r = c.g.row(i);
    let Some(obj) = r.obj() else { return false };
    if !over_room(r, item_room) || !c.concluded(i) || !held_at_head(c, law, spec, i, &obj, "moderate") {
        return false;
    }
    let q = Seats::new(c, law, spec, own);
    let pp = persons_over(c, law, spec, &obj);
    row_counts(c, law, &q, &pp, i, &seat_key(c, law, spec, i, &obj), &obj, own)
}

/// The one word of a report (or of an item with no report: `report` `None`) from the withholds already read ([`flag_readings`]): see [`report_word`].
pub fn word_of<R: ModerationRow>(
    c: &Concluded<'_, R>,
    read: &FlagReadings<R>,
    report: Option<&R::Id>,
    cannot_say: bool,
) -> ReportWord {
    word_lifted(c, read, &[], report, cannot_say)
}

// [`word_of`], a new matter also where the report has every objection of a lift the host counted in its past (`moderation.py` `lift_named`)
fn word_lifted<R: ModerationRow>(
    c: &Concluded<'_, R>,
    read: &FlagReadings<R>,
    lifts: &LiftsBy<R::Id>,
    report: Option<&R::Id>,
    cannot_say: bool,
) -> ReportWord {
    if cannot_say {
        return ReportWord::CannotSay;
    }
    let ri = report.and_then(|r| c.g.idx(r));
    let mut words: Vec<ReportWord> = Vec::new();
    for (fi, word, ends) in &read.flags {
        if let Some(ri) = ri {
            let named =
                |by: &[R::Id]| !by.is_empty() && by.iter().all(|o| c.g.idx(o).is_some_and(|o| c.g.in_past(o, ri)));
            if ends.iter().any(|&e| c.g.in_past(e, ri)) || lifts.iter().any(|(f, by)| f == fi && named(by)) {
                continue;
            }
            if c.cs().iter().any(|&q| c.g.row(q).landing_of() == report && c.g.in_past(q, *fi)) {
                continue;
            }
        }
        words.push(*word);
    }
    // a withdrawal that counts is its signer's approve-to-keep, so it goes before a withhold that merely fell
    [ReportWord::Standing, ReportWord::Lifted, ReportWord::TakenBack, ReportWord::OutOfForce]
        .into_iter()
        .find(|w| words.contains(w))
        .unwrap_or(ReportWord::NotAnswered)
}

/// THE ONE READING of a report after a withhold (`REPORTS.md` R2, R7, R8, R9): the withholds of its item that count answer it, except where the
/// report has what ended the withhold in its past (a new matter), or its window's landing is in the withhold's past. `report` `None`: the item
/// with no report. `cannot_say`: the host cannot say (a reading waits or a fact is not given): [`ReportWord::CannotSay`], gated, never removed.
/// Priority where several withholds answer: standing, lifted, taken back, out of force. `moderation.py` `report_word`.
#[allow(clippy::too_many_arguments)]
pub fn report_word<R, S>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    item: &R::Id,
    item_room: &R::Id,
    report: Option<&R::Id>,
    own: Option<&R::Key>,
    cannot_say: bool,
) -> ReportWord
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
{
    word_of(c, &flag_readings(c, law, spec, item, item_room, own), report, cannot_say)
}

/// Whether the report row `report` counts (CC 4.5.13, "How the fallback closes"; `REPORTS.md` R16): it is held and it concluded, which the window lane
/// (`window::rule`) decides by its opener being a member seated at the head it names. A report that does not count is as if not held. `moderation.py`
/// `report_counts`.
pub fn report_counts<R: Row>(c: &Concluded<'_, R>, report: &R::Id) -> bool {
    c.g.idx(report).is_some_and(|i| c.concluded(i))
}

/// What an item is over ALL its reports (CC 4.5.13, `REPORTS.md` R1 to R10), from the concluded rows. Each report is read by [`report_word`] and, where no
/// withhold answers it, with the decisions of the item's other reports: a decision on one report (a moderator's keep, or a count of ballots,
/// whatever it carried) answers every other report that does not have it in its past; the ballots of a window a withhold answered were set aside
/// and answer nothing, except where the withhold fell out of force: then they are read and answer as any count does. Then: taken down first; a report a
/// withhold answers reads as [`ReportWord`] says (held, gated, shown), no ballots tallied beside it; else a moderator's keep shows it; else over the
/// counts, gated where one went against or, the window closed, was uncarried, otherwise shown (a contested count sets no gate); else removed once closed
/// and shown while open. After a fallen withhold it is shown only where a keep or a count kept it, and never removed. A withhold that stands holds the
/// item, and a lifted one gates it, also where it answers none of the reports (R12: their votes had landed before it was signed). The item is the worst
/// of these: taken down, removed, held, gated, shown. With no report it is read by its withholds alone. `window_closed` is read from `w` and `now`. `cannot_say`: a
/// fact the host does not give ([`ReportWord::CannotSay`]). `item_room`: the room the item is placed in, which the host hands in (a withhold and a keep count only
/// over it, R15). `report_class`: the class a vote against gates under (`reported`).
/// `moderation.py` `item_result`.
#[allow(clippy::too_many_arguments)]
pub fn item_state<R, S, T>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    item: &R::Id,
    item_room: &R::Id,
    own: Option<&R::Key>,
    reports: &[ItemReport<R::Id, T>],
    w: &WindowSpec<T>,
    now: T,
    cannot_say: bool,
    report_class: &str,
) -> ItemRead<R::Id, R::Key>
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
    T: Ord + Copy + Sub<Output = T>,
{
    item_answer(c, law, spec, item, item_room, own, reports, w, now, cannot_say, report_class, &|_| None).read
}

/// How long a host keeps the bytes of an item withheld once an undefended report has removed it, before it deletes them: the window of the basis
/// `community_standards` ([`crate::seat::BASES`]), on the host's own clock from the instant it executes the tombstone (CC 4.5.13, "How the fallback closes"; `REPORTS.md` R19,
/// #188). The reference is `moderation.removal_withheld`.
pub fn removal_withheld_secs() -> i64 {
    match crate::seat::basis_requires(Some("community_standards")) {
        crate::seat::Requires::WithholdThenDelete { secs } => secs,
        _ => unreachable!("the table of bases gives community_standards a window"),
    }
}

/// [`item_state`], with what EACH report makes of the item, and with the members' lifts that are no row (0.16.2).
///
/// `lifted`: asked of every withhold of the item, standing or not. `Some(objections)` where [`lift_standing`] says
/// [`LiftStanding::Lifted`] of it, with the ids of the objections it was counted over; `None` where it does not. That lift is a count over the
/// instants a node first held the objections, so the rows do not show it, and [`item_state`] alone would hold such an item, or show it plain
/// once the moderator withdrew the withhold. A withhold that counts and was lifted reads [`ReportWord::Lifted`] whatever its signer did with it
/// since: a count and a withdrawal have no order in the rows, and no arrival order is read (R5). A report that has every one of those
/// objections in its past is a new matter; an empty list makes none. `moderation.py` `item_answer`.
#[allow(clippy::too_many_arguments)]
pub fn item_answer<R, S, T>(
    c: &Concluded<'_, R>,
    law: &crate::seat::SeatLaw,
    spec: &S,
    item: &R::Id,
    item_room: &R::Id,
    own: Option<&R::Key>,
    reports: &[ItemReport<R::Id, T>],
    w: &WindowSpec<T>,
    now: T,
    cannot_say: bool,
    report_class: &str,
    lifted: &dyn Fn(&R::Id) -> Option<Vec<R::Id>>,
) -> ItemAnswer<R::Id, R::Key>
where
    R: ModerationRow + crate::seat::SeatRow,
    S: crate::cut::CutSpec<R>,
    T: Ord + Copy + Sub<Output = T>,
{
    // a report whose opener does not count is as if not held (#178; `moderation.py` `counted_reports`): left out here, so out of every reading below
    let kept: Vec<ItemReport<R::Id, T>> = reports.iter().filter(|r| report_counts(c, &r.id)).cloned().collect();
    let reports = &kept[..];
    let mut read = flag_readings(c, law, spec, item, item_room, own);
    let mut lifts: Vec<(usize, Vec<R::Id>)> = Vec::new();
    for (fi, word, ends) in &mut read.flags {
        if let Some(by) = lifted(c.g.row(*fi).id()) {
            *word = ReportWord::Lifted;
            ends.clear();
            lifts.push((*fi, by));
        }
    }
    let (mut stands, mut others): (Vec<usize>, Vec<usize>) = (Vec::new(), Vec::new());
    for (fi, word, _) in &read.flags {
        match word {
            ReportWord::Standing => stands.push(*fi),
            ReportWord::Lifted => others.push(*fi),
            _ => {}
        }
    }
    let words: Vec<ReportWord> =
        reports.iter().map(|r| word_lifted(c, &read, &lifts, Some(&r.id), cannot_say)).collect();
    // the row `d` of report `o` is in the past of report `k`, another report (`moderation.py` `_effective`)
    let in_past = |k: usize, o: usize, d: &R::Id| {
        k != o && matches!((c.g.idx(d), c.g.idx(&reports[k].id)), (Some(di), Some(ki)) if c.g.in_past(di, ki))
    };
    // a keep is a decision of its own: report `o`'s keeps answer `k` unless EVERY keep row is in `k`'s past (`keeps_answer`)
    let keeps_answer =
        |k: usize, o: usize| reports[o].keep_rows.is_empty() || !reports[o].keep_rows.iter().all(|d| in_past(k, o, d));
    // a count of ballots is one decision, whoever signed its landing: it answers `k` only where NONE of its landings is in `k`'s past (`count_answers`)
    let count_answers = |k: usize, o: usize| !reports[o].landings.iter().any(|d| in_past(k, o, d));
    let mut gated_by_votes = false;
    let mut states: Vec<Item> = Vec::new();
    for (k, r) in reports.iter().enumerate() {
        let st = if r.readings.taken_down {
            Item::TakenDown
        } else {
            match words[k] {
                ReportWord::Standing => Item::Held,
                ReportWord::Lifted | ReportWord::CannotSay => Item::Gated,
                ReportWord::TakenBack => Item::Shown,
                ReportWord::NotAnswered | ReportWord::OutOfForce => {
                    let fell = words[k] == ReportWord::OutOfForce;
                    let closed = r.readings.opened.is_some_and(|o| elapsed(o, w.secs, now));
                    // a moderator's keep answers whatever became of a withhold on its own report; the ballots of a window a withhold answered
                    // were set aside, unless that withhold fell
                    let counted = |o: usize| matches!(words[o], ReportWord::NotAnswered | ReportWord::OutOfForce);
                    if (0..reports.len()).any(|o| reports[o].readings.keep && keeps_answer(k, o)) {
                        Item::Shown
                    } else {
                        let votes: Vec<Vote> = (0..reports.len())
                            .filter(|&o| counted(o) && count_answers(k, o))
                            .map(|o| reports[o].readings.vote)
                            .filter(|v| *v != Vote::None)
                            .collect();
                        if votes.iter().any(|v| *v == Vote::Against || (*v == Vote::Uncarried && closed)) {
                            gated_by_votes = true;
                            Item::Gated
                        } else if fell && !votes.contains(&Vote::For) {
                            Item::Gated
                        } else if votes.is_empty() && closed {
                            Item::Removed
                        } else {
                            Item::Shown
                        }
                    }
                }
            }
        };
        states.push(st);
    }
    let each: Vec<ReportRead<R::Id>> = reports
        .iter()
        .zip(&words)
        .zip(&states)
        .map(|((r, &word), &item)| ReportRead { id: r.id.clone(), word, item })
        .collect();
    // R12: a withhold that counts holds the item while it stands and gates it once lifted, also where it answers no report
    if !cannot_say {
        if !stands.is_empty() {
            states.push(Item::Held);
        } else if !others.is_empty() {
            states.push(Item::Gated);
        }
    }
    let state = if reports.is_empty() {
        match word_of(c, &read, None, cannot_say) {
            ReportWord::Standing => Item::Held,
            ReportWord::Lifted | ReportWord::CannotSay => Item::Gated,
            _ => Item::Shown,
        }
    } else {
        [Item::TakenDown, Item::Removed, Item::Held, Item::Gated]
            .into_iter()
            .find(|s| states.contains(s))
            .unwrap_or(Item::Shown)
    };
    let class = |i: usize| c.g.row(i).flag_class().unwrap_or("").to_string();
    let mut needs: BTreeSet<String> = stands.iter().chain(others.iter()).map(|&i| class(i)).collect();
    if gated_by_votes {
        needs.insert(report_class.to_string());
    }
    let read = ItemRead {
        item: state,
        flags: stands
            .iter()
            .map(|&i| Flag { id: c.g.row(i).id().clone(), signer: c.g.row(i).signer().clone(), class: class(i) })
            .collect(),
        needs: needs.into_iter().collect(),
        withheld_secs: (state == Item::Removed).then(removal_withheld_secs),
    };
    ItemAnswer { read, reports: each }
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
    if matches!(read.item, Item::Removed | Item::TakenDown) {
        return Viewer::Held;
    }
    if !read.needs.is_empty() && read.needs.iter().all(|k| consented(c, same_author, viewer, item, k)) {
        Viewer::ShownByChoice
    } else {
        Viewer::Held
    }
}
