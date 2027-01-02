//! **window**: a window as rows (KERNEL.md section 5; CC 2.7.5). `window.py`, the recount rule.
//!
//! A row opens a window; an answer names it; a receipt is the concluder's own holding of the opener, at its
//! own instant; a landing names that receipt, states its own instant and the outcome. "Inside the window"
//! is a relation between rows: in the past of the landing and not in the past of the receipt. The length is
//! the concluder's own two instants; no instant of one signer is compared with another's.
//!
//! A landing concludes iff its signer held the concluder's seat at the head the opener names, it names its
//! own receipt, and the outcome it states is the one the table gives over its own past. An answer
//! concurrent with the landing is **recounted**: it is counted with the landing's past, and the landing
//! stands only if the table still gives the outcome it stated (`Recount.dishonest_never_stands`,
//! `stands_is_table_over_all_not_late`). A row of a key whose seat over the object was ended counts only if
//! the ending row has it in its past, and a landing that does not stand says nothing against one that does.
//!
//! The two rejected rules (the landing voids concurrent answers; any concurrent answer contests it) are not
//! implemented; KERNEL.md runs them only as the reason.
//!
//! **A ballot** (CIRISConstitution#221) is an answer a [`How::MoreOfVoted`] clause reads: its value or its
//! `against` (the moderation fallback's `ballot:moderation_action`, `for` or `against`; the family is the
//! caller's). One ballot a person, folded as `ballot:moderator` is: agreeing ballots are one and disagreeing
//! ones say nothing ([`ops::one`], the fold every answer has here). A ballot its own signer withdrew (a
//! withdrawal row naming it, concluded by the seat rule) is no ballot ([`unwithdrawn`]); a withdrawal
//! concurrent with a landing is recounted with it, as an answer is. An answer that is no ballot is read as
//! before, withdrawn or not.
//!
//! **The landing** of every window is one family (CIRISConstitution#221, W1): the receipt is a `window:held`
//! row and the landing a `window:landed` row stating the outcome. The family names are the caller's table
//! entries: the crate reads a row's [`WinKind`], never its family, and checks no family. The
//! moderation fallback's landing is signed by any member at the opener's head; the overturn's by any member
//! there but the act's author (W2): a key no clause counts is no concluder, so where every counted clause of
//! the table is over [`Base::Others`] ([`author_apart`]) the opener's signer signs no receipt and no landing.
//!
//! A table whose concluder is `local` (the accord's halt, ruled 2026-11-28: each node's own fuse, with no landing)
//! has no receipt and no landing that concludes; its at-once counts are read as any table's (the halt's confirmation,
//! a strict majority of the standing holders). The node's own fuse, on its own clock, is the node's and is not read
//! here.

use crate::cut::CutSpec;
use crate::layers::{Concluded, Past};
use crate::ops;
use crate::seat::{
    self, members_in, members_in_scopes_with, persons, Act, Choice, CommunityKind, Obj, Policy, Refusal, ScopeClass,
    SeatKind, SeatLaw, SeatRow, Seats, AGENT,
};
use crate::Row;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::string::String;
use alloc::vec::Vec;

/// What a window row is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum WinKind {
    /// It opens a window. A row may be an act of the seat as well (an offer or an unseat that opens its own
    /// window: a moderator's lone removal of an agent's key): it then concludes only where the seat's rule
    /// concludes it too.
    Open,
    /// It answers one.
    Answer,
    /// The concluder's receipt of the opener. One that has a row of the target in its past, beyond what the
    /// opener has in its own, is no receipt, and a landing naming it concludes nothing.
    Receipt,
    /// The concluder's landing.
    Landing,
}

/// The fields a window reads.
pub trait WindowRow: SeatRow {
    /// An instant (the signer's own).
    type T: Ord + Copy + core::ops::Sub<Output = Self::T>;
    /// What the row is, if a window row.
    fn win_kind(&self) -> Option<WinKind>;
    /// An opener: the window's name in the table.
    fn window(&self) -> Option<&Self::Word> {
        None
    }
    /// An opener: the key it targets (an eviction's target).
    fn target_key(&self) -> Option<&Self::Key> {
        None
    }
    /// A landing: the receipt it names.
    fn receipt(&self) -> Option<&Self::Id> {
        None
    }
    /// A landing: does it come at least the window's length after its `receipt`? The adapter knows the length (the table
    /// of a self roster's window is fixed by the text, and its length is the adapter's); `None` where it does not. Read
    /// by [`self_roster_stands`]: where it answers, the answer is used; where it does not, the landing is read as having
    /// concluded by its count where the count was met over its own past, and by time where it was not.
    fn spans_window(&self, _receipt: &Self) -> Option<bool> {
        None
    }
    /// The signer's own instant (`asserted_at`), on EVERY row that states one, whatever its kind: a receipt and a landing
    /// are timed by it, and on a self roster's removal every row of the target is compared by it with the newest row of
    /// the target the receipt cites (a row that states none is a sign of life, and cited it gives no reference). The unit
    /// is the window length's.
    fn at(&self) -> Option<Self::T> {
        None
    }
    /// An adapter that does not fill this lets a later revocation undo finished decisions: without it a window reads no
    /// key-lane revocation row at all. A key-lane revocation row: the key it revokes and its stated moment
    /// (`revoked_after`; none stated is revoke-all), as [`crate::key_end::KeyEndRow::revocation`] returns it. A window's voices
    /// read it at the voice's own past only (R3b before D12): in the past, a key's rows before the stated moment stand,
    /// those at or after it are void, and with none stated every row of the key is void. Default: none.
    fn self_revocation(&self) -> Option<(&Self::Key, Option<Self::T>)> {
        None
    }
    /// An opener: the act it proposes, and the act's scope class (a lone eviction of a key: `remove`, `key`). Read
    /// only where the law binds acts ([`rule_bound`]): the acts table then names the policy row the window is of.
    fn proposes(&self) -> Option<(Act, ScopeClass)> {
        None
    }
    /// A waiting row, a receipt of any window (the held row of a lone removal): the rows it cites, and only there: on the wire `refs.also.cites`. `None` where it
    /// cites none, or where the caller supplies no accessor: the target's every row then counts, as before the held
    /// row could cite one. Of the rows cited, only the newest of the proposal's target is read (`newest_cited`).
    fn cited(&self) -> Option<&[Self::Id]> {
        None
    }
    /// The ids the row names under an ordinary parent role (a chain link, the rows a producer wants in its past) beside
    /// any other role: on the wire an id both cited and a parent appears once in `names`, so the producer says it here.
    /// Such an id stays a parent though it is cited or trusted. Default none.
    fn named_as_parent(&self) -> &[Self::Id] {
        &[]
    }
    /// On a CONTENT row (a message, a file placement, a reaction, an edit or a retraction of one): the ids it names under `refs.prev` and
    /// `refs.further_prev`, the earlier rows of its series. They are named for the fold and are no parents (CC 2.7.3): the row does not wait
    /// for them and they are not in its past. Stated on no other row: a row that is no content row names a predecessor as a parent. Default
    /// empty, which reads every such name as a parent, as before 0.22.3.
    fn content_prev(&self) -> &[Self::Id] {
        &[]
    }
    /// On a CONTENT row: the id it names under `refs.answers`, the message a reply or a reaction answers. No parent (CC 2.7.3). Not
    /// [`SeatRow::answers`], which is the proposal a membership acceptance answers and is a parent. Default `None`, which reads the name as a
    /// parent, as before 0.22.3.
    fn replies_to(&self) -> Option<&Self::Id> {
        None
    }
    /// On an `identity:occurrence` placed wider than a family or a room: the id it names under `refs.head`. Its reader is not owed the
    /// roster, so the head is no parent (CC 2.7.3); a further head is one. `None` on every other row. Default `None`, which reads the head
    /// as a parent, as before 0.22.3.
    fn wide_occurrence_head(&self) -> Option<&Self::Id> {
        None
    }
    /// A row that ends a seat, or a `membership:keeps` row, where the row states it by none of [`SeatKind::Unseat`], [`SeatRow::resigns`],
    /// [`SeatRow::key_revocation`], [`WindowRow::self_revocation`] or the policy `self_roster_evict`: the rows it names under
    /// `refs.trusted_through` are then no parents (CC 2.7.3). A `keeps` row has no kind of its own in the seat lane, so its row type says so
    /// here. Default `false`.
    fn ends_or_keeps(&self) -> bool {
        false
    }
}

/// Whether `id`, one of `r`'s names, is a parent of `r` ([`Row::is_parent`]), by the one reading of CC 2.7.3
/// ([`crate::naming::is_parent`]): every name is, except an id the row names only under one of the five namings that make no row wait:
///
/// - `refs.trusted_through` on a row that ends a seat, a key revocation or a `keeps` row ([`SeatRow::trusted_through`]): an unseat of any
///   scope, a resignation, a key revocation, a row of policy `self_roster_evict`, or a row that says [`WindowRow::ends_or_keeps`]. Before
///   0.22.3 only an end of a list was read so (an unseat of scope `self` or `key`, a key's own revocation, the policy): a removal from a
///   room's seat, a resignation and an owner's revocation of a key waited for the rows they hold good, which the text never asked.
/// - `refs.also.cites` on a waiting row (a [`WinKind::Receipt`], and only that: on any other row the ids of [`WindowRow::cited`] and of
///   [`SeatRow::cites`] are parents);
/// - `refs.prev` and `refs.further_prev` on a content row ([`WindowRow::content_prev`]);
/// - `refs.answers` on a content row ([`WindowRow::replies_to`]);
/// - `refs.head` on an `identity:occurrence` placed wider than a family or a room ([`WindowRow::wide_occurrence_head`]).
///
/// Such an id is a reference: nothing waits for it, and it is not in the row's past, so a row's conclusion reads only its own past and no
/// reader concludes otherwise for holding it. An id that is also a head, the target, the proposal an acceptance answers, a row it is `of`,
/// its object, or named by [`WindowRow::named_as_parent`], stays a parent; so does everything a landing names.
///
/// Whether the row is a removal from a device list is read from the row alone, since the kind of its object is its
/// founding row's and may not be held yet. A row that claims it gains nothing: the rows it does not wait for are read only as references,
/// and add authority only once held.
pub fn is_parent_of<R: WindowRow>(r: &R, id: &R::Id) -> bool {
    crate::naming::is_parent(namer_of(r), &roles_of(r, id))
}

/// The kind of row `r` for the rule of parents, from the facts it states. A landing is none of the four: its every name is a parent.
fn namer_of<R: WindowRow>(r: &R) -> crate::naming::Namer {
    if r.landing().is_some() {
        return crate::naming::Namer::default();
    }
    crate::naming::Namer {
        content: !r.content_prev().is_empty() || r.replies_to().is_some(),
        held_row: r.win_kind() == Some(WinKind::Receipt),
        ends_or_keeps: r.policy().is_some_and(|p| p.as_ref() == "self_roster_evict")
            || r.self_revocation().is_some()
            || r.key_revocation().is_some()
            || r.seat_kind() == SeatKind::Unseat
            || r.resigns()
            || r.ends_or_keeps(),
        wide_occurrence: r.wide_occurrence_head().is_some(),
    }
}

/// Every role row `r` names `id` under, from the fields it states.
fn roles_of<R: WindowRow>(r: &R, id: &R::Id) -> Vec<crate::naming::Role> {
    use crate::naming::Role;
    let mut roles = Vec::new();
    if r.content_prev().contains(id) {
        roles.push(Role::Prev);
    }
    if r.replies_to() == Some(id) {
        roles.push(Role::Answers);
    }
    if r.trusted_through().contains(id) {
        roles.push(Role::TrustedThrough);
    }
    if r.cited().is_some_and(|c| c.contains(id)) || r.cites().contains(id) {
        roles.push(Role::Cites);
    }
    if r.wide_occurrence_head() == Some(id) {
        roles.push(Role::Head);
    } else if r.head().contains(id) {
        roles.push(Role::FurtherHeads);
    }
    if r.target() == Some(id) {
        roles.push(Role::Target);
    }
    if r.answers() == Some(id)
        || r.of() == Some(id)
        || r.obj() == Some(Obj::Row(id.clone()))
        || r.named_as_parent().contains(id)
    {
        roles.push(Role::Other);
    }
    roles
}

/// How a clause counts.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum How {
    /// A strict majority of the keys counted.
    Strict,
    /// One voice.
    One,
    /// At least `max(least, ceil(num * n / den))`.
    AtLeast(u64, u64, u64),
    /// More than `num / den` of n.
    More(u64, u64),
    /// More than `num / den` of n, and never fewer than `least` voices (a strict majority with a floor).
    MoreAtLeast(u64, u64, u64),
    /// `MoreOfVoted(num, den, least, against)`: more than `num / den` of the keys of the base that voted, and
    /// never fewer than `least` voices. A key voted if it said the clause's value or `against`; a silent key
    /// is not counted over (the moderation fallback: "a strict majority of the members who voted, never fewer
    /// than two voices").
    MoreOfVoted(u64, u64, u64, String),
}

/// Which keys a clause counts over.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Base {
    /// The window's counted scope at the opener's head, less the agents there (every count of a room is by
    /// person: an AI agent's key, seated in [`AGENT`], is no voice and is not counted over).
    All,
    /// The same, less the opener's signer: out of the voices and out of the size counted over (the members'
    /// check: a strict majority of the members seated at the head the act names, the act's author apart).
    /// Where the opener is a moderator's lone removal of an agent's key, the key it removes is an agent's and
    /// so in no count, on every path: the count with no landing, a landing's, and the recount.
    Others,
    /// Another scope at the opener's head, less the agents there (in no count, for every scope), except in a
    /// clause one holder's act resolves ([`How::One`]), which reads an agent holder's act.
    Scope(String),
    /// The opener's signer alone: the proposer's own voice (its withdrawal of an open proposal).
    Opener,
    /// The base `active` above the base law's `k` (CIRISConstitution#221): the caller's stated count, the
    /// census's figure (CC 6.1.9), which the kernel takes and does not check. The voices are those of
    /// [`Base::All`]; the size counted over is the stated count where it is larger than the members
    /// [`Base::All`] reads, and never smaller (a caller cannot shrink a base below the members the rows seat).
    Stated(u64),
}

/// One clause of a window's table: if `value` is said by enough of `over`, the outcome is `out`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Clause {
    /// What a voice says.
    pub value: String,
    /// How many.
    pub how: How,
    /// Of whom.
    pub over: Base,
    /// The outcome.
    pub out: String,
}

/// A window's table (the policy row, the clauses read at once and at the close, and the default). A caller builds
/// one from its policy row with [`spec_from_policy`], or writes it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct WindowSpec<T> {
    /// The scope counted.
    pub counted: String,
    /// The scope of the concluder.
    pub concluder: String,
    /// The scope the opener's signer holds, where it is not the counted one (a duty holder's act that the
    /// members may lift opens its own window). `None`: the counted scope.
    pub opener: Option<String>,
    /// What the opener's signer says by opening.
    pub opener_says: Option<String>,
    /// Clauses that close the window at once.
    pub at_once: Vec<Clause>,
    /// The outcome when the target signed anything inside the window.
    pub silent: Option<String>,
    /// Clauses read at the close.
    pub at_close: Vec<Clause>,
    /// The outcome at the close otherwise.
    pub default: String,
    /// The joiner's own yes is a voice of the floor.
    pub target_votes: bool,
    /// The length, in the caller's instant units (the units of [`WindowRow::at`]): [`spec_from_policy`] states the
    /// table's `window_secs` (seconds) times its `ticks_per_second`.
    pub secs: T,
}

/// The outcome of a window.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Outcome {
    /// The opener is not held or did not conclude.
    None,
    /// No landing has concluded and the answers held meet no at-once count.
    Open,
    /// Two landings that stand state different outcomes, or none stands.
    Contested,
    /// The outcome the standing landings state, or, where no landing has concluded, the outcome of an at-once
    /// count the answers held meet (a count that is met needs no clock and no concluder).
    Landed(String),
}

type ObjOf<R> = Obj<<R as Row>::Id, <R as Row>::Key>;

/// The overturn's clause (CC 4.5.13, F2): more than half of the members less the act's author, never fewer than two
/// voices: [`seat::OVERTURN_NUM`], [`seat::OVERTURN_DEN`] and [`seat::OVERTURN_FLOOR`] read as a [`How`], the one
/// definition the seat's count ([`seat::overturn_needed`]) reads. A caller that writes the `moderation_overturn` window
/// itself, not from its policy row ([`spec_from_policy`]), takes its `how` here.
pub fn overturn_how() -> How {
    How::MoreAtLeast(seat::OVERTURN_NUM as u64, seat::OVERTURN_DEN as u64, seat::OVERTURN_FLOOR as u64)
}

/// The window tables, looked up by an opener's window name.
pub type Tables<'w, R> = dyn Fn(&<R as SeatRow>::Word) -> Option<WindowSpec<<R as WindowRow>::T>> + 'w;

/// The window table of a policy row, by family, for an opener over an object: what the acts table binds (the caller
/// builds each with [`spec_from_policy`]; the object, for the base `active` of its room).
/// The third argument is the scope the object's founding row seats (for a row whose count set names several seats,
/// `self+key`: [`spec_from_policy`]'s `seat`); `None` for a key object or one with no founding row held.
pub type Families<'w, R> = dyn Fn(&str, &ObjOf<R>, Option<&str>) -> Option<WindowSpec<<R as WindowRow>::T>> + 'w;

/// The family the acts table binds an opener to: the act it [`WindowRow::proposes`] over its object's kind, through
/// [`seat::policy_for`]. A `fixed` row names one family, and an opener that states another policy is bound to none; a
/// `row` row takes the policy the opener states, if it is one the act may take. A family of `&` (several counts at
/// once) is no window.
pub fn bound_family<'r, R: WindowRow + 'r>(
    law: &'r SeatLaw,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    o: &'r R,
) -> Option<&'r str> {
    let obj = o.obj()?;
    let kind = seat::kind_of(law, get, &obj)?;
    let (act, sc) = o.proposes()?;
    let (pols, choice) = seat::policy_for(law, act, sc, kind)?;
    let stated = o.policy().map(|w| w.as_ref());
    let name = match choice {
        Choice::Fixed if pols.len() == 1 && stated.is_none_or(|s| s == pols[0]) => pols[0].as_str(),
        Choice::Row => pols.iter().map(|p| p.as_str()).find(|p| Some(*p) == stated)?,
        _ => return None,
    };
    (!name.contains('&')).then_some(name)
}

/// Whether the target of opener `o` only assents to it ([`CutSpec::target_assents`]): asked of the window's name, and of the
/// policy row the acts table binds the opener to ([`bound_family`]), so an opener that states no window name, or one of the
/// host's own, is read by the act it proposes.
fn target_only_assents<'r, R: WindowRow + 'r, S: CutSpec<R>>(
    o: &'r R,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    law: &'r SeatLaw,
    spec: &S,
) -> bool {
    o.window().is_some_and(|n| spec.target_assents(n.as_ref()))
        || (law.acts.is_some() && bound_family(law, get, o).is_some_and(|f| spec.target_assents(f)))
}

/// Whether opener `o` opens one of the four windows the lock stops (CC 4.5.13; the Constitution session's answers of 2027-01-01 on CIRISConstitution#338,
/// answer 5): `default_content`, `default_standing`, `default_irreversible` and `community_invite`, by the window's name (before any `@`), or, where the law
/// binds acts, by the policy row the acts table binds the opener to. The others go on in a locked room: the members' fallback on a report, the members'
/// check on a holder's act (answer 4). `seat.py` `window_class`.
fn stopped_window<'r, R: WindowRow + 'r>(o: &'r R, get: &dyn Fn(&R::Id) -> Option<&'r R>, law: &'r SeatLaw) -> bool {
    const STOPPED: [&str; 4] = ["default_content", "default_standing", "default_irreversible", "community_invite"];
    let named = |n: &str| STOPPED.contains(&n.split('@').next().unwrap_or(""));
    o.window().is_some_and(|n| named(n.as_ref()))
        || (law.acts.is_some() && bound_family(law, get, o).is_some_and(named))
}

/// An opener's table: where the law binds acts and the caller gives the families, the family the acts table binds it
/// to ([`bound_family`]); otherwise the table its window name names.
fn table_of<'r, R: WindowRow + 'r>(
    o: &'r R,
    get: &dyn Fn(&R::Id) -> Option<&'r R>,
    law: &'r SeatLaw,
    windows: &Tables<'_, R>,
    families: Option<&Families<'_, R>>,
) -> Option<WindowSpec<R::T>> {
    let (name, mut w): (&str, WindowSpec<R::T>) = match (families, &law.acts) {
        (Some(f), Some(_)) => {
            let obj = o.obj()?;
            let founding = match &obj {
                Obj::Row(id) => get(id),
                Obj::Key(_) => None,
            };
            let fam = bound_family(law, get, o)?;
            (fam, f(fam, &obj, founding.and_then(|g| g.scope()).map(|w| w.as_ref()))?)
        }
        _ => {
            let n = o.window()?;
            (n.as_ref(), windows(n)?)
        }
    };
    // a self roster's lone-path window over a voice's roster (CC 3.1.3.2): the seat the object counts is `key`, read
    // from its founding row, in the counted scope and the concluder; over an agent's voice neither path runs
    if matches!(name, "self_roster_evict" | "self_roster_add") {
        if agent_voice_obj(o, get, law) {
            return None;
        }
        let keyed = match o.obj() {
            Some(Obj::Row(id)) => get(&id).is_some_and(|g| g.scope().is_some_and(|s| s.as_ref() == "key")),
            _ => false,
        };
        if keyed {
            for f in [&mut w.counted, &mut w.concluder] {
                if f == "self" {
                    *f = "key".into();
                }
            }
        }
    }
    Some(w)
}

struct Ctx<'x, R: WindowRow, S: CutSpec<R>, D> {
    rows: &'x [&'x R],
    past: &'x dyn Fn(&R::Id, &R::Id) -> bool,
    law: &'x SeatLaw,
    spec: &'x S,
    obj: ObjOf<R>,
    head: &'x [R::Id],
    /// Every counted signer of the opener ([`proposers`]): who is presented as its signer changes no answer.
    opener_signers: BTreeSet<R::Key>,
    /// The opener's own row: its voice's end is read at this row's past.
    opener_id: R::Id,
    w: &'x WindowSpec<D>,
    /// The policy row reads `target_voice: assent` ([`CutSpec::target_assents`]) for this window's opener.
    assents: bool,
    /// The opener is a family's membership proposal: the others a clause counts over leave out the proposer's PERSON.
    lone: bool,
    /// What the reading in hand has judged of a family's lone landings, for the member lists read here.
    judged: Option<&'x seat::LoneMemo<R::Id>>,
    cache: core::cell::RefCell<BTreeMap<String, BTreeSet<R::Key>>>,
    /// The keys the counts leave out ([`Ctx::live`]), read when first asked.
    dead: core::cell::OnceCell<BTreeSet<R::Key>>,
}

impl<'x, R: WindowRow, S: CutSpec<R>, D> Ctx<'x, R, S, D> {
    /// The holders of each scope over the opener's object at its head, read over `rows`.
    fn members_of(&self, rows: &[&R], scopes: &[&str]) -> Vec<BTreeSet<R::Key>> {
        members_in_scopes_with(rows, self.past, self.law, self.spec, &self.obj, self.head, scopes, self.judged)
    }

    fn members(&self, rows: &[&R], scope: &str) -> BTreeSet<R::Key> {
        self.members_of(rows, &[scope]).pop().unwrap_or_default()
    }

    /// `m` less the keys that revoked themselves in the past of the request, over a person's device list or a voice's list of room
    /// keys (`seat::list_revoked_in`, the one reading; CC 3.3.6.4): in no base and no voice.
    fn live(&self, mut m: BTreeSet<R::Key>) -> BTreeSet<R::Key> {
        let dead = self.dead.get_or_init(|| {
            let past: Vec<&R> = self.rows.iter().copied().filter(|q| (self.past)(q.id(), &self.opener_id)).collect();
            let get = |i: &R::Id| self.rows.iter().copied().find(|q| q.id() == i);
            seat::list_revoked_in(&past, &get, self.law, self.spec, &self.obj)
        });
        m.retain(|k| !dead.contains(k));
        m
    }

    /// The words a ballot says ([`ballot_words`]) and, where the cell is `assent`, the words that object (the clauses
    /// over `others`, in both vocabularies): an objection its signer withdrew is no answer.
    fn ballot_words(&self) -> BTreeSet<&str> {
        let mut out = ballot_words(self.w);
        if self.assents {
            for cl in self.w.at_once.iter().filter(|c| c.over == Base::Others) {
                out.insert(cl.value.as_str());
                match cl.value.as_str() {
                    "object" => out.insert("raised"),
                    "raised" => out.insert("object"),
                    _ => false,
                };
            }
        }
        out
    }

    /// `answers` less the answers of the removal's target that do not count under the cell `assent`: the target's
    /// assent is its one approving voice and nothing else it says counts, and a key that answers both ways says
    /// nothing.
    fn target_apart<'r>(&self, target: Option<&R::Key>, answers: &[&'r R]) -> Vec<&'r R> {
        let (true, Some(t)) = (self.assents, target) else { return answers.to_vec() };
        let yes = self.w.at_once.iter().find(|c| c.over == Base::All && c.out == "landed").map(|c| c.value.as_str());
        let cancel: BTreeSet<&str> =
            self.w.at_once.iter().filter(|c| c.over == Base::Others).map(|c| c.value.as_str()).collect();
        let word = |a: &R| says_of(a).map(|s| canon(self.w, s));
        let said: Vec<String> = answers.iter().copied().filter(|a| a.signer() == t).filter_map(word).collect();
        let both = yes.is_some_and(|y| said.iter().any(|s| s == y)) && said.iter().any(|s| cancel.contains(s.as_str()));
        answers
            .iter()
            .copied()
            .filter(|a| a.signer() != t || (!both && yes.is_some() && word(a).as_deref() == yes))
            .collect()
    }

    fn base(&self, b: &Base) -> BTreeSet<R::Key> {
        let (name, scope) = match b {
            Base::Opener => return self.opener_signers.clone(),
            Base::All | Base::Stated(_) => ("all", self.w.counted.as_str()),
            Base::Others => ("others", self.w.counted.as_str()),
            Base::Scope(s) => (s.as_str(), s.as_str()),
        };
        if let Some(m) = self.cache.borrow().get(name) {
            return m.clone();
        }
        let mut m = self.members(self.rows, scope);
        if scope != AGENT {
            // in no count: the agents at the head are out of the base and the voices for every scope a clause
            // reads, a named one (`moderate`) included. An agent's seat, a node's, and a seat that is an agent's place (the row
            // that gave it has the key's `agent` word in its past); over a list, a key whose place is a machine's: the same keys
            // a counted row leaves out (`seat.counted_keys`)
            let out = seat::uncounted_in_scope_with(
                self.rows,
                self.past,
                self.law,
                self.spec,
                &self.obj,
                self.head,
                scope,
                self.judged,
            );
            m = persons(m, &out);
        }
        m = self.live(m);
        if matches!(b, Base::Others) {
            for k in &self.opener_signers {
                m.remove(k);
            }
        }
        self.cache.borrow_mut().insert(name.into(), m.clone());
        m
    }

    /// The keys a clause one holder's act resolves ([`How::One`]) reads over `b`: for a named scope its
    /// holders, agents included (an agent acts under its seat by the acts one signature resolves); for any
    /// other base, [`Ctx::base`].
    fn held(&self, b: &Base) -> BTreeSet<R::Key> {
        let Base::Scope(s) = b else { return self.base(b) };
        let key = alloc::format!("held|{s}");
        if let Some(m) = self.cache.borrow().get(&key) {
            return m.clone();
        }
        // read at the head the opener names (CC 3.2 (iii), R3b, ruled 2026-12-17): a holder's laying down that the head does not
        // have in its past ends no answer it gave
        let at_head: Vec<&R> = self
            .rows
            .iter()
            .copied()
            .filter(|q| self.head.iter().any(|h| q.id() == h || (self.past)(q.id(), h)))
            .collect();
        let m = self.members(&at_head, s);
        self.cache.borrow_mut().insert(key, m.clone());
        m
    }

    /// Read every scope the table reads (and `extra`, returned) in one walk of the seats at the head, and keep
    /// them as [`Ctx::base`] would. A clause over a scope named `all` or `others` shares a name with
    /// [`Base::All`] or [`Base::Others`] in the cache, so then each is left to be read when first asked.
    fn prefill(&self, extra: Option<&str>) -> Option<BTreeSet<R::Key>> {
        let w = self.w;
        let named: Vec<&str> = w
            .at_once
            .iter()
            .chain(&w.at_close)
            .filter_map(|c| match &c.over {
                Base::Scope(s) => Some(s.as_str()),
                _ => None,
            })
            .collect();
        let read = |scope: &str| self.members(self.rows, scope);
        if named.iter().any(|s| *s == "all" || *s == "others") {
            return extra.map(read);
        }
        let mut scopes: Vec<&str> = alloc::vec![w.counted.as_str(), "moderate", AGENT];
        scopes.extend(named.iter().copied());
        scopes.extend(extra);
        // (each scope's holders, and the keys in no count of it: `seat.counted_keys`, in one walk)
        let mut sets = seat::seats_in_scopes_with(
            self.rows,
            self.past,
            self.law,
            self.spec,
            &self.obj,
            self.head,
            &scopes,
            self.judged,
            true,
        );
        let got = extra.and_then(|_| sets.pop()).map(|x| x.0);
        let mut cache = self.cache.borrow_mut();
        // a count of the room is by person: the agents at the head are no voice and not counted over. An agent's seat, a node's, and
        // a seat that is an agent's place; over a list, a key whose place is a machine's
        let agents = if w.counted == AGENT { BTreeSet::new() } else { sets[0].1.clone() };
        let all = self.live(persons(sets[0].0.clone(), &agents));
        let mut others = all.clone();
        for k in &self.opener_signers {
            others.remove(k);
        }
        cache.insert("others".into(), others);
        cache.insert("all".into(), all);
        for (scope, (set, out)) in scopes.iter().zip(sets).skip(1) {
            // a named scope's base leaves its agents out too; its holders, agents included, are what a clause
            // one holder's act resolves reads
            // (the holders a one-holder clause reads, `held|{scope}`, are read at the head by `held`, not here)
            let set = if *scope == AGENT { set } else { self.live(persons(set, &out)) };
            cache.insert((*scope).into(), set);
        }
        got
    }
}

/// Whether `q` ends a key's seat or record: an unseat, or the landing of a one-day removal (the opener is an unseat, or a
/// plain opening that evicts a key: [`SeatRow::evicts`]). A key's own key-lane revocation ([`WindowRow::self_revocation`])
/// is read apart ([`key_revoked_for`]).
fn is_end_row<R: WindowRow>(q: &R, by: &BTreeMap<&R::Id, &R>) -> bool {
    q.seat_kind() == SeatKind::Unseat
        || (q.win_kind() == Some(WinKind::Landing)
            && q.of()
                .and_then(|o| by.get(o))
                .is_some_and(|o| o.seat_kind() == SeatKind::Unseat || o.evicts().is_some()))
}

/// Whether the key that signed row `r` has revoked itself in the key lane, against its voice on `r`: only a revocation in
/// `r`'s past is read (R3b before D12: else anyone could undo a finished decision by revoking their own key afterwards). In
/// the past, with no moment stated the key's rows are void; with one, the rows before it stand, and a row at or after it, or
/// stating no instant, is void.
fn key_revoked_for<R: WindowRow>(r: &R, rows: &[&R], past: &dyn Fn(&R::Id, &R::Id) -> bool) -> bool {
    rows.iter().any(|e| match e.self_revocation() {
        // read at the row's past and nowhere else (R3b before D12): a later or a beside revocation takes no voice
        Some((k, bound)) if k == r.signer() && past(e.id(), r.id()) => match (bound, r.at()) {
            (Some(b), Some(t)) => t >= b,
            _ => true,
        },
        _ => false,
    })
}

/// The voice the signer of row `r` has on `r`: its person, the link read from every row held and the end at `r`'s own past
/// (R3b of PERSONS_AND_DEVICES.md); `Err(key)` for a key of no person. Over a count of keys (a device list, a voice's key
/// list) the key itself.
fn voice_at_row<R: WindowRow, S: CutSpec<R>>(
    r: &R,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Result<R::Key, R::Key> {
    voice_of_key_at_row(r, r.signer(), rows, past, law, spec, obj)
}

/// [`voice_at_row`] of key `k` as one of the signers of row `r` (a several-signed row: each signer's voice, read at `r`).
fn voice_of_key_at_row<R: WindowRow, S: CutSpec<R>>(
    r: &R,
    k: &R::Key,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> Result<R::Key, R::Key> {
    if key_revoked_for(r, rows, past) {
        return Err(k.clone());
    }
    let kv = spec.key_view().unwrap_or(crate::key_end::none());
    let by: BTreeMap<&R::Id, &R> = rows.iter().map(|q| (q.id(), *q)).collect();
    // (the ends of `k` itself alone: a list's later changes are built on the removals of other keys, [`seat::ends_of_key`])
    let get = |i: &R::Id| by.get(i).copied();
    let rs: Vec<&R> = rows
        .iter()
        .copied()
        .filter(|q| q.self_revocation().is_none() && (!seat::ends_of_key(&get, *q, k) || past(q.id(), r.id())))
        .collect();
    // a key that a row in `r`'s own past has seated in this room as a machine signs `r` as itself (`KEY_KIND.md` 5b): the seating is
    // read like an end, at the row's past and nowhere else, so a seating that arrives later takes no voice from a row already signed
    let near: Vec<&R> = rows.iter().copied().filter(|q| q.id() == r.id() || past(q.id(), r.id())).collect();
    let at_r = seat::Persons::over(&rs, law, spec, Some(obj), kv).seen(&near, law, spec, obj, Some(r));
    at_r.voice(k).ok_or_else(|| k.clone())
}

/// Row `r`'s signer signs it in room `obj` as a machine the room has seated ([`seat::machine_seated_in`] over `r`'s own past).
fn machine_signs<R: WindowRow, S: CutSpec<R>>(
    r: &R,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
) -> bool {
    let near: Vec<&R> = rows.iter().copied().filter(|q| q.id() == r.id() || past(q.id(), r.id())).collect();
    seat::machine_seated_in(&near, law, spec, obj, r.signer())
}

/// Whether the signer of row `r` is one of the seated `ms` of a count over `obj`: by key over a device list or a voice's key
/// list; by person over a room, where the seats are persons: any live device of a seated person ([`voice_at_row`]). A key
/// that counts as no person is no one there.
#[allow(clippy::too_many_arguments)]
fn seated<R: WindowRow, S: CutSpec<R>>(
    r: &R,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    ms: &BTreeSet<R::Key>,
    duty: &BTreeSet<R::Key>,
    obj: &ObjOf<R>,
) -> bool {
    let kv = spec.key_view().unwrap_or(crate::key_end::none());
    // (whose a seat is, is read at the row that gives it, as every count of the room reads it; whose voice the row is, a key the room has seated as a machine
    // among them, `voice_at_row` reads)
    let pl = seat::Persons::over(rows, law, spec, Some(obj), kv);
    if pl.keys() {
        return ms.contains(r.signer());
    }
    // a key the room has seated as a machine sits there by a duty it holds itself (`duty`, of the seats `ms`) and by no member's seat, also one that names it
    if machine_signs(r, rows, past, law, spec, obj) {
        return duty.contains(r.signer()) && voice_at_row(r, rows, past, law, spec, obj).is_ok();
    }
    match voice_at_row(r, rows, past, law, spec, obj) {
        Ok(me) => pl.base(ms).contains(&me),
        Err(_) => false,
    }
}

fn table_outcome<R: WindowRow, S: CutSpec<R>, D>(
    x: &Ctx<'_, R, S, D>,
    target: Option<&R::Key>,
    answers: &[&R],
    inside: &[&R],
    elapsed: bool,
) -> String {
    let w = x.w;
    // the key view: an answer counts only where its signer's signature on it counts by the end rule
    // (`CutSpec::key_view`; none: every answer counts)
    let kept: Vec<&R>;
    let answers: &[&R] = match x.spec.key_view() {
        Some(kv) => {
            kept = answers.iter().copied().filter(|a| kv.counts(a.id(), a.signer())).collect();
            &kept
        }
        None => answers,
    };
    // the cell `assent`: the removal's target answers by its assent alone
    let apart = x.target_apart(target, answers);
    let answers: &[&R] = &apart;
    // one member and one voice per person (ruled on CIRISConstitution#224): every base counted by person, each answer
    // read as its signer's person BEFORE the opener's withdrawal, a duty holder's act and the moot are read; a key
    // that counts as no person answers for nobody. A window over a self roster reads keys ([`seat::Persons`]).
    // The LINK from a device to its person is read from every row held, no end read there; the END of a voice's key is
    // read at the past of the row its voice is on (the answer's own, the opener's own), so a removal the row does not
    // have in its past takes no voice from it (PERSONS_AND_DEVICES.md, R3b).
    let by_id: BTreeMap<&R::Id, &R> = x.rows.iter().map(|q| (q.id(), *q)).collect();
    let is_end = |q: &R| is_end_row(q, &by_id);
    let kv = x.spec.key_view().unwrap_or(crate::key_end::none());
    let ends: Vec<&R> = x.rows.iter().copied().filter(|q| is_end(q)).collect();
    let links: Vec<&R> = x.rows.iter().copied().filter(|q| q.self_revocation().is_none()).collect();
    let get = |i: &R::Id| by_id.get(i).copied();
    // a key that a row has seated in this room as a machine signs here as itself, whatever list names it (`KEY_KIND.md` 5b;
    // [`seat::machine_seated_in`]). The seating is read like an end, at the past of the row the voice is on (`voice_on`), so an
    // answer signed before the seating stands. The bases are read as every count of the room reads them: whose a seat is, is read at the
    // row that gives it, by the list of keys, and no end after it changes that ([`seat::Persons::member`])
    let pp = seat::Persons::over(x.rows, x.law, x.spec, Some(&x.obj), kv);
    let at_row: core::cell::RefCell<BTreeMap<Vec<R::Id>, alloc::rc::Rc<seat::Persons<'_, R>>>> = Default::default();
    // the persons a voice of key `k` on row `rid` reads: every row held but the ends of `k` itself that the row does not have in its past
    let persons_at = |rid: &R::Id, k: &R::Key| -> alloc::rc::Rc<seat::Persons<'_, R>> {
        let unseen = ends.iter().filter(|e| seat::ends_of_key(&get, **e, k) && !(x.past)(e.id(), rid));
        let key: Vec<R::Id> = unseen.map(|e| e.id().clone()).collect();
        if let Some(h) = at_row.borrow().get(&key) {
            return h.clone();
        }
        let rs: Vec<&R> = links.iter().copied().filter(|q| !key.contains(q.id())).collect();
        let h = alloc::rc::Rc::new(seat::Persons::over(&rs, x.law, x.spec, Some(&x.obj), kv));
        at_row.borrow_mut().insert(key, h.clone());
        h
    };
    // the voice of key `k` on row `rid`: its person there, or the key itself where a row in `rid`'s own past has seated it in this
    // room as a machine ([`seat::machine_seated_in`])
    let seated_memo: core::cell::RefCell<BTreeMap<(R::Id, R::Key), bool>> = Default::default();
    let seated_at = |rid: &R::Id, k: &R::Key| -> bool {
        let key = (rid.clone(), k.clone());
        if let Some(b) = seated_memo.borrow().get(&key) {
            return *b;
        }
        let near: Vec<&R> = x.rows.iter().copied().filter(|q| q.id() == rid || (x.past)(q.id(), rid)).collect();
        let b = seat::machine_seated_in(&near, x.law, x.spec, &x.obj, k);
        seated_memo.borrow_mut().insert(key, b);
        b
    };
    // the answers of a key the room has seated as a machine: no voice of a count, and none of a member's; a duty it holds itself speaks
    let machines: BTreeSet<R::Key> =
        answers.iter().filter(|a| seated_at(a.id(), a.signer())).map(|a| a.signer().clone()).collect();
    let voice_on = |rid: &R::Id, k: &R::Key| -> Option<R::Key> {
        let at = persons_at(rid, k);
        let v = at.voice(k);
        // the author the row states, where `k` is its signer ([`SeatRow::author`]): whose it is then, `lists_at_row` says
        let stated = by_id.get(rid).filter(|r| !pp.keys() && r.signer() == k).and_then(|r| r.author());
        let itself = |v: R::Key| Some(v).filter(|v| stated.is_none_or(|a| a == v));
        match (v, stated) {
            (Some(v), _) if v == *k => itself(v),
            (Some(_), _) if seated_at(rid, k) => itself(k.clone()),
            (_, Some(a)) if a == k => {
                let near: Vec<&R> = x.rows.iter().copied().filter(|q| (x.past)(q.id(), rid)).collect();
                at.voice_naming(&seat::listed_by(&near, x.law, x.spec, k), k, a)
            }
            (_, Some(a)) => at.voice_naming(&seat::Listed::unasked(), k, a),
            (v, None) => v,
        }
    };
    // a family's lone admission: the others are the members but the PROPOSER'S PERSON, whichever of their keys signed the proposal
    // (CC 3.3.4, "any other member")
    let lone_others = |b: &Base| -> Option<BTreeSet<R::Key>> {
        if !(x.lone && *b == Base::Others) {
            return None;
        }
        let mut m = pp.base(&x.base(&Base::All));
        for k in &x.opener_signers {
            m.remove(&voice_on(&x.opener_id, k).unwrap_or_else(|| k.clone()));
        }
        Some(m)
    };
    let base = |b: &Base| lone_others(b).unwrap_or_else(|| pp.base(&x.base(b)));
    let held = |b: &Base| lone_others(b).unwrap_or_else(|| pp.base(&x.held(b)));
    let tv: BTreeSet<R::Key> =
        if w.target_votes { target.map(|t| pp.member(t)).into_iter().collect() } else { BTreeSet::new() };
    let mut voters = base(&Base::All);
    voters.extend(held(&Base::Scope("moderate".into())));
    voters.extend(tv.iter().cloned());
    // a key that revoked itself in the key lane has no voice on a row it signed at or after its stated moment (D12)
    let revoked_on = |rid: &R::Id| by_id.get(rid).is_some_and(|r| key_revoked_for(*r, x.rows, x.past));
    let opener_set: BTreeSet<R::Key> =
        x.opener_signers
            .iter()
            .map(|k| {
                if revoked_on(&x.opener_id) {
                    k.clone()
                } else {
                    voice_on(&x.opener_id, k).unwrap_or_else(|| k.clone())
                }
            })
            .collect();
    // every counted signer's signature is a yes; its proposer's withdrawal works only where exactly one counted voice signed
    // the proposal (with two or more, one signer's withdrawal does nothing)
    let counted_opener: BTreeSet<R::Key> = if opener_set.len() > 1 {
        opener_set.intersection(&base(&Base::All)).cloned().collect()
    } else {
        opener_set.clone()
    };
    let person = |a: &R| -> Option<R::Key> {
        if key_revoked_for(a, x.rows, x.past) {
            return None;
        }
        voice_on(a.id(), a.signer()).filter(|p| voters.contains(p))
    };
    // the proposer's withdrawal is its own voice on the opener's clause, and never replaces what it said by opening.
    // It is the opener's own: its signer read as the opener is (its person, or, a key of no person, the key itself
    // as no person), whether or not that person is a voter
    let own = |rid: &R::Id, k: &R::Key| -> Result<R::Key, R::Key> {
        if revoked_on(rid) {
            return Err(k.clone());
        }
        voice_on(rid, k).ok_or_else(|| k.clone())
    };
    let opener_own: BTreeSet<Result<R::Key, R::Key>> = x.opener_signers.iter().map(|k| own(&x.opener_id, k)).collect();
    // the person it was at its opener row, or the very key (it may have ended its key since: still its own)
    let is_wd = |a: &&R| {
        (opener_own.contains(&own(a.id(), a.signer())) || x.opener_signers.contains(a.signer()))
            && says_of(*a) == Some("withdraw")
    };
    let withdrawn = counted_opener.len() == 1 && answers.iter().any(is_wd);
    // a duty holder's single-signature answer (a value an at-once clause reads as one voice over a named scope,
    // said by a holder of that scope) is what that key said: a vote the same key also cast is moot
    let mut duty: BTreeMap<&str, &Base> = BTreeMap::new();
    for cl in &w.at_once {
        if cl.how == How::One && matches!(cl.over, Base::Scope(_)) {
            duty.insert(cl.value.as_str(), &cl.over);
        }
    }
    let duty_word = |a: &R| says_of(a).and_then(|s| duty.get(s).copied());
    let acted: BTreeSet<R::Key> = answers
        .iter()
        .copied()
        .filter(|a| !is_wd(a))
        .filter_map(|a| {
            let p = person(a)?;
            duty_word(a).is_some_and(|b| held(b).contains(&p)).then_some(p)
        })
        .collect();
    let moot = |a: &R| person(a).is_some_and(|p| acted.contains(&p)) && duty_word(a).is_none();
    // a voice that says two things says nothing
    let by = ops::group_by(answers.iter().copied().filter(|a| person(a).is_some() && !is_wd(a)), |a| {
        person(a).expect("a voter")
    });
    let mut said: BTreeMap<R::Key, String> = BTreeMap::new();
    for (s, rs) in by {
        let heard = rs.iter().filter(|a| !moot(a));
        if let Some(v) = ops::one(heard.filter_map(|a| says_of(*a).map(|v| canon(w, v)))) {
            said.insert(s, v);
        }
    }
    if let Some(o) = &w.opener_says {
        for k in &counted_opener {
            said.entry(k.clone()).or_insert_with(|| o.clone());
        }
    }
    // each voice of a count needs a key of its own ([`seat::own_key_each`]): for one answer, the persons that can each be given a different key from among those they gave
    // it by. The keys are the answers' own, and the opener's signers' for what their signature says
    let mut gave: Vec<(R::Key, String, R::Key)> = answers
        .iter()
        .copied()
        .filter(|a| !is_wd(a))
        .filter_map(|a| Some((person(a)?, canon(w, says_of(a)?), a.signer().clone())))
        .collect();
    if let Some(o) = &w.opener_says {
        let signed = x.opener_signers.iter().filter_map(|k| Some((own(&x.opener_id, k).ok()?, o.clone(), k.clone())));
        gave.extend(signed);
    }
    let voices_for = |value: &str, among: &dyn Fn(&R::Key) -> bool| -> usize {
        let mine: BTreeSet<&R::Key> =
            said.iter().filter(|(s, v)| v.as_str() == value && among(s)).map(|(s, _)| s).collect();
        let by_key =
            gave.iter().filter(|(s, v, _)| v == value && mine.contains(s)).map(|(s, _, k)| (s.clone(), k.clone()));
        let placed = seat::own_key_each(by_key);
        placed.len() + mine.iter().filter(|s| !gave.iter().any(|(q, v, _)| q == **s && v == value)).count()
    };
    let met = |cl: &Clause, floor: bool| {
        if cl.over == Base::Opener {
            return if cl.value == "withdraw" {
                withdrawn
            } else {
                opener_set.iter().any(|k| said.get(k) == Some(&cl.value))
            };
        }
        // a count (a fraction, a floor) leaves the agents out; a clause one holder's act resolves reads them
        let keys = if cl.how == How::One { held(&cl.over) } else { base(&cl.over) };
        let machine_out = cl.how != How::One || !matches!(cl.over, Base::Scope(_));
        let voice = |s: &R::Key| keys.contains(s) && !(machine_out && machines.contains(s));
        let yes = voices_for(&cl.value, &|s| voice(s) || (floor && tv.contains(s) && cl.value == "approve"));
        // CC 4.5.13: two comparisons (strictly more than a fraction, at least a fraction), each read by the
        // seat's count, with a floor in voices and a choice of base
        // every count is read in u128: a `usize` and a stated `u64` widen without loss, so no target (a
        // 32-bit one included) reads another count than a 64-bit one
        let y = yes as u128;
        let n = base_size(keys.len(), &cl.over);
        let more = |num, den, base| seat::met_wide(Some(Policy::Strict(num, den)), y, base, None);
        match &cl.how {
            &How::AtLeast(num, den, least) => {
                seat::met_wide(Some(Policy::AtLeast(num, den)), y, n, None) && y >= least as u128
            }
            &How::More(num, den) => more(num, den, n),
            &How::MoreAtLeast(num, den, least) => more(num, den, n) && y >= least as u128,
            How::MoreOfVoted(num, den, least, against) => {
                let no = voices_for(against, &|s| voice(s));
                more(*num, *den, y + no as u128) && y >= *least as u128
            }
            How::One => seat::met_wide(Some(Policy::One), y, n, None),
            How::Strict => more(1, 2, n),
        }
    };
    // two holders' acts that disagree resolve nothing (the ruling of 2026-11-28 on moderation_action: concurrent
    // moderator ballots `for` and `against` are contested, and the window runs on): a clause one holder's act resolves
    // over a named scope is read only where no other such clause over that scope, with another outcome, is met too
    let met_once: Vec<&Clause> = w.at_once.iter().filter(|cl| met(cl, false)).collect();
    let one_over = |cl: &Clause| cl.how == How::One && matches!(cl.over, Base::Scope(_));
    let disagree = |cl: &Clause| met_once.iter().any(|o| one_over(o) && o.over == cl.over && o.out != cl.out);
    for cl in met_once.iter().copied() {
        if !(one_over(cl) && disagree(cl)) {
            return cl.out.clone();
        }
    }
    if !elapsed {
        return "open".into();
    }
    if let (Some(s), Some(t)) = (&w.silent, target) {
        if inside.iter().any(|q| seat::signed_by(*q, t)) {
            return s.clone();
        }
    }
    for cl in &w.at_close {
        if met(cl, true) {
            return cl.out.clone();
        }
    }
    w.default.clone()
}

/// The size a clause counts over: the members its base reads, or for [`Base::Stated`] the stated count where it
/// is larger, never smaller. In `u128`, so that a stated count past `u32::MAX` is read whole on every target.
fn base_size(members: usize, over: &Base) -> u128 {
    let m = members as u128;
    match over {
        Base::Stated(s) => m.max(*s as u128),
        _ => m,
    }
}

/// Whether no clause of `w` counts the opener's signer: every counted clause (one not over [`Base::Opener`]) is
/// over [`Base::Others`], as the members' check is. The opener's signer is then no concluder of the window
/// (CIRISConstitution#221, W2: the overturn's landing is signed by any member but the act's author).
///
/// The assumption: a table every counted clause of which is over `others` is a judgment of its opener's
/// signer. It holds for the members' check because the act opens its own window, so the opener's signer is the
/// act's author. Nothing ties the opener to an act: a table over `others` whose opener is a proposer, and not
/// the subject, also leaves the opener's signer no concluder (the reference's `proposal@others` cases).
pub fn author_apart<T>(w: &WindowSpec<T>) -> bool {
    let mut over = w.at_once.iter().chain(&w.at_close).map(|c| &c.over).filter(|b| **b != Base::Opener).peekable();
    over.peek().is_some() && over.all(|b| *b == Base::Others)
}

/// The words a ballot says: the value and the `against` of each [`How::MoreOfVoted`] clause of `w`.
pub fn ballot_words<T>(w: &WindowSpec<T>) -> BTreeSet<&str> {
    let mut out = BTreeSet::new();
    for cl in w.at_once.iter().chain(&w.at_close) {
        if let How::MoreOfVoted(_, _, _, against) = &cl.how {
            out.insert(cl.value.as_str());
            out.insert(against.as_str());
        }
    }
    out
}

/// Each (row, signer) a withdrawal among `rows` names: a row `r` is withdrawn by its own signer iff
/// `(r.id(), r.signer())` is in the set. Pass concluded rows. The seat rule concludes a withdrawal by any
/// signer of the row it names, a cosigner included (and, for an offer, by a key it seats), so the match on the
/// signer is what makes it the row's own: a cosigner's withdrawal of a ballot withdraws nothing. The one
/// reading of a ballot's withdrawal: the window's ballots here, and any count of ballots of its own (an
/// election's) may read it. A withdrawal is read wherever it concludes, itself withdrawn or not: a withdrawn
/// ballot stays withdrawn, and the way back is a new ballot (CIRISConstitution#221, ruling C2).
pub fn own_withdrawals<'a, R: SeatRow + 'a>(
    rows: impl IntoIterator<Item = &'a R>,
) -> BTreeSet<(&'a R::Id, &'a R::Key)> {
    rows.into_iter()
        .filter(|w| w.seat_kind() == SeatKind::Withdraw)
        .filter_map(|w| w.target().map(|t| (t, w.signer())))
        .collect()
}

/// The rows of `answers` less each one saying a word of `words` that its own signer withdrew by a
/// withdrawal among `rows` (one ballot a person, folded as `ballot:moderator`: a withdrawn ballot is no
/// ballot; CC 2.4.1.1 rule 1). Pass the concluded rows: a withdrawal by another key withdraws nothing, even a
/// cosigner's, which concludes ([`own_withdrawals`] matches the signer). The
/// fold of the ballots left is [`ops::one`] per signer. Any caller folding ballots of its own (an election's)
/// may read its withdrawals here.
pub fn unwithdrawn<'r, R: SeatRow>(
    answers: Vec<&'r R>,
    rows: &[&R],
    words: &BTreeSet<&str>,
    says: impl Fn(&R) -> Option<&str>,
) -> Vec<&'r R> {
    unwithdrawn_by(answers, rows, words, says, &|w, a| w.signer() == a.signer())
}

/// **The answers that stand over the concluded set `c`**, as the window's own count reads them: each of `answers` but those saying a word of `words` that the party
/// who signed them took back, from any live device of a person, and never by a key the room has seated as a machine but on its own. For a host that shows the
/// ballots a count is taken of, or names them in a landing. [`unwithdrawn`] matches the signing key alone: it is for the ballots of an election a caller folds
/// by key. The reference is `window.unwithdrawn`.
pub fn unwithdrawn_in<'r, R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    answers: Vec<&'r R>,
    words: &BTreeSet<&str>,
    says: impl Fn(&R) -> Option<&str>,
) -> Vec<&'r R> {
    let rows: Vec<&R> = c.cs().iter().map(|&i| c.g.row(i)).collect();
    let past = |a: &R::Id, b: &R::Id| match (c.g.idx(a), c.g.idx(b)) {
        (Some(a), Some(b)) => c.g.in_past(a, b),
        _ => false,
    };
    unwithdrawn_by(answers, &rows, words, says, &|w, a| seat::same_author(&rows, &past, law, spec, w, a))
}

/// [`unwithdrawn`], `mine(w, a)` saying whether withdrawal `w` is by the party that signed answer `a`: in a room any live device of its person
/// ([`seat::same_author`]), and never a key the room has seated as a machine for a person's answer.
fn unwithdrawn_by<'r, R: SeatRow>(
    answers: Vec<&'r R>,
    rows: &[&R],
    words: &BTreeSet<&str>,
    says: impl Fn(&R) -> Option<&str>,
    mine: &dyn Fn(&R, &R) -> bool,
) -> Vec<&'r R> {
    answers
        .into_iter()
        .filter(|a| {
            let back = |w: &&R| w.seat_kind() == SeatKind::Withdraw && w.target() == Some(a.id()) && mine(w, a);
            !says(*a).is_some_and(|v| words.contains(v)) || !rows.iter().any(back)
        })
        .collect()
}

/// The seats `ms` of scope `scope` that are a duty's, which the very key that holds one uses; a member's or a founder's are a person's (`none`).
fn duties<'s, K>(scope: &str, ms: &'s BTreeSet<K>, none: &'s BTreeSet<K>) -> &'s BTreeSet<K> {
    if matches!(scope, "member" | "founder") {
        none
    } else {
        ms
    }
}

/// Row `q` is an answer to opener `o`: an answer row that names it, or the opener's own withdrawal of its row, which says `withdraw` ([`says_of`]), since "the
/// proposal is its own row" (CC 3.3.6.4, "The proposer's own withdrawal"). One by any other key "is no voice". The ONE place a window finds its answers. The
/// reference is `window.answers_of`.
fn answers_to<R: WindowRow>(q: &R, o: &R) -> bool {
    match q.win_kind() {
        Some(k) => k == WinKind::Answer && q.of() == Some(o.id()),
        None => q.seat_kind() == SeatKind::Withdraw && q.target() == Some(o.id()) && seat::signed_by(o, q.signer()),
    }
}

/// What answer `a` says ([`answers_to`]).
fn says_of<R: WindowRow>(a: &R) -> Option<&str> {
    if a.win_kind().is_none() && a.seat_kind() == SeatKind::Withdraw {
        return Some("withdraw");
    }
    a.says().map(|s| s.as_ref())
}

/// One vocabulary for the answers of a self roster's change: the counted path says `assent` and `raised`, a window's
/// table may say `approve` and `object`. A word is read as the table's own where the table holds its counterpart and
/// not the word itself; any other word, and any other table, is as said. A key that says both says one thing.
fn canon<T>(w: &WindowSpec<T>, s: &str) -> String {
    let has =
        |v: &str| w.at_once.iter().chain(&w.at_close).any(|c| c.value == v) || w.opener_says.as_deref() == Some(v);
    let to = match s {
        "assent" if has("approve") && !has("assent") => "approve",
        "raised" if has("object") && !has("raised") => "object",
        "approve" if has("assent") && !has("approve") => "assent",
        "object" if has("raised") && !has("object") => "raised",
        _ => s,
    };
    String::from(to)
}

/// The counted signers of an opener: every key that signed it, less the keys it is about (a newcomer's consenting
/// signature is no proposer's, nor is the target of a removal). Who is presented as the row's signer never changes it.
fn proposers<R: WindowRow>(o: &R) -> BTreeSet<R::Key> {
    let mut s = seat::signers(o);
    for k in o.to() {
        s.remove(k);
    }
    if let Some(t) = WindowRow::target_key(o) {
        s.remove(t);
    }
    if s.is_empty() {
        s.insert(o.signer().clone());
    }
    s
}

/// The answers that are voices: an approval that has the proposer's withdrawal in its past approves nothing.
fn voices_of<'r, R: WindowRow, T>(
    answers: Vec<&'r R>,
    opener: &BTreeSet<R::Key>,
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    w: &WindowSpec<T>,
) -> Vec<&'r R> {
    let says = |a: &R, v: &str| says_of(a).is_some_and(|s| canon(w, s) == canon(w, v));
    // a proposer's withdrawal is read only where exactly one counted voice signed the proposal
    let wd: Vec<&R::Id> = answers
        .iter()
        .filter(|a| opener.len() == 1 && opener.contains(a.signer()) && says(a, "withdraw"))
        .map(|a| a.id())
        .collect();
    // the approving word of the table: `approve`, or `assent` where the table says that and a withdrawal (a self roster's)
    let said = |v: &str| w.at_once.iter().any(|c| c.value == v);
    let word = if said("assent") && said("withdraw") && !said("approve") { "assent" } else { "approve" };
    let yes = |a: &R| says(a, word);
    answers.iter().copied().filter(|a| !(yes(a) && wd.iter().any(|w| past(w, a.id())))).collect()
}

/// The conclusion rule for a window row; `None` for a row that is not one (conclude it by the seat). An
/// opener that is also an offer or an unseat is concluded here by both rules. An answer is a window's by the row it
/// answers: one whose target is held and opens no window is not a window row (`None`, since 0.7.14), whatever
/// [`WindowRow::win_kind`] says of it, so a device's assent to a plain change of its person's list (CC 3.3.6.4) is
/// concluded by the seat; one whose target is not held concludes nothing.
pub fn rule<R: WindowRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    windows: &Tables<'_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Option<bool> {
    rule_why(p, windows, law, spec).map(|v| v.unwrap_or(false))
}

/// [`rule`], telling a window row that waits from one that concludes nothing ([`crate::Wait`]): `None` for a row
/// that is not a window row; `Some(Err(Wait(x)))` where it concludes nothing only for want of row `x`. A window row
/// reads its concluded ancestors, which no arrival changes, so it waits only where an opener that is an offer or
/// an unseat waits by the seat's rule ([`seat::seat_rule_why`]).
pub fn rule_why<R: WindowRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    windows: &Tables<'_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Option<Result<bool, crate::Wait<R::Id>>> {
    rule_with(p, windows, None, law, spec, true)
}

/// [`rule`], with each opener's table taken through the act binding where the law carries one (`law.acts`): the
/// policy row the acts table binds the act the opener proposes to, from `families` ([`bound_family`]); an opener
/// bound to no family concludes nothing. Where the law binds no act, the opener's window name, as [`rule`].
pub fn rule_bound<R: WindowRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    families: &Families<'_, R>,
    windows: &Tables<'_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Option<bool> {
    rule_with(p, windows, Some(families), law, spec, true).map(|v| v.unwrap_or(false))
}

/// [`rule_bound`], telling a window row that waits from one that concludes nothing, as [`rule_why`] does for
/// [`rule`]: `None` for a row that is not a window row; `Some(Err(Wait(x)))` where it concludes nothing only for want
/// of row `x`.
pub fn rule_bound_why<R: WindowRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    families: &Families<'_, R>,
    windows: &Tables<'_, R>,
    law: &SeatLaw,
    spec: &S,
) -> Option<Result<bool, crate::Wait<R::Id>>> {
    rule_with(p, windows, Some(families), law, spec, true)
}

/// [`rule`], with every scope the table reads walked at once (`prefill`) or each read when first asked (the
/// two must agree; this module's tests compare them).
fn rule_with<R: WindowRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    windows: &Tables<'_, R>,
    families: Option<&Families<'_, R>>,
    law: &SeatLaw,
    spec: &S,
    prefill: bool,
) -> Option<Result<bool, crate::Wait<R::Id>>> {
    let r = p.row();
    let k = r.win_kind()?;
    let rows: Vec<&R> = p.rows().collect();
    let past = |a: &R::Id, b: &R::Id| p.past(a, b);
    if k == WinKind::Open {
        let get = |i: &R::Id| p.get(i);
        let (Some(w), Some(obj)) = (table_of(r, &get, law, windows, families), r.obj()) else { return Some(Ok(false)) };
        // an act that opens its own window is validly made by the seat's rule too
        if matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat) {
            match seat::seat_rule_why(p, law, spec, &|_| true) {
                Ok(true) => {}
                Ok(false) => return Some(Ok(false)),
                Err(w) => return Some(Err(w)),
            }
        }
        // a duty holder's lone act (quarantine, slash, takedown) opens the members' overturn window on its own duty:
        // the seat rule has read that duty
        if seat::lone_act_duty(r.seat_kind()).is_some() {
            return Some(seat::seat_rule_why(p, law, spec, &|_| true));
        }
        // an opening names the newest counted changes over its object in its own past, and is counted there (H1)
        if !matches!(r.seat_kind(), SeatKind::Offer | SeatKind::Unseat)
            && seat::newer_landed_head_in_past(p, law, spec, &obj, r.head())
        {
            return Some(Ok(false));
        }
        // the scope that opens it: the table's `opener`, and where that is `moderate` the removing standing of the object's
        // kind (CC 4.5.13: `moderate` in a community, a member's seat in a family, which has no duty holder)
        let scope: &str = match w.opener.as_deref() {
            Some("moderate") => seat::removing_standing(law, &|i: &R::Id| p.get(i), &obj),
            Some(o) => o,
            None => &w.counted,
        };
        // a deputy's act opens the window on the seat it hangs from (CC 4.5.4: "A deputy does every act a holder does alone, within the scope of its
        // edge"): its signer holds no seat, so the opener's seat is asked of the act, as the seat rule asks it. `window.py` `rule`, MUTATION
        // `deputy_opener_unread`
        if w.opener.as_deref() == Some("moderate")
            && r.under_edge().is_some()
            && seat::deputy_act_counts(p, law, spec, r, &obj, r.head(), scope, None)
        {
            return Some(Ok(true));
        }
        let (ms, none) = (members_in(&rows, &past, law, spec, &obj, r.head(), scope), BTreeSet::new());
        // any counted signer of the opener seated there opens it: who is presented as its signer changes nothing (G2)
        let any = proposers(r).iter().any(|k| k != r.signer() && ms.contains(k))
            && seat::Persons::over(&rows, law, spec, Some(&obj), crate::key_end::none()).keys();
        return Some(Ok(any || seated(r, &rows, &past, law, spec, &ms, duties(scope, &ms, &none), &obj)));
    }
    let Some(o) = r.of().and_then(|o| p.get(o)) else { return Some(Ok(false)) };
    // CC 4.5.13, the lock: a receipt or a landing of one of the four windows the lock stops, with the lock in its causal
    // past, concludes nothing (`community_locked`): what was proposed before the room locked does not land after it. `seat.py` `window_class`
    if matches!(k, WinKind::Receipt | WinKind::Landing)
        && stopped_window(o, &|i: &R::Id| p.get(i), law)
        && seat::lock_stops_window(p, law, spec, r)
    {
        return Some(Ok(false));
    }
    // a family's lone admission (CC 3.3.4): the receipt and the landing of a membership proposal over a family are judged
    // with the kernel's own table, the proposer alone concluding; everything about a proposal over any other object, or where
    // the acts table has no such window, is as it was
    if lone_opener(o, &|i: &R::Id| p.get(i), law) {
        return Some(Ok(lone_rule(p, r, k, o, &rows, &past, law, spec)));
    }
    if o.win_kind() != Some(WinKind::Open) {
        // an answer to a held row that opens no window is no window row, and the caller's seat rule reads it: a
        // device's assent to a plain change of its person's list (CC 3.3.6.4) is told from an objection inside a
        // one-day request by the row it answers, whatever kind the adapter gave it
        if k == WinKind::Answer {
            return None;
        }
        return Some(Ok(false));
    }
    if k == WinKind::Answer {
        return Some(Ok(true)); // whether its voice counts is read against the roster at the opener's head
    }
    let get = |i: &R::Id| p.get(i);
    let (Some(w), Some(obj)) = (table_of(o, &get, law, windows, families), o.obj()) else { return Some(Ok(false)) };
    // a `local` concluder (the accord's halt, ruled 2026-11-28): each node reads its own close and signs nothing, so
    // no receipt and no landing of it concludes
    if w.concluder == "local" {
        return Some(Ok(false));
    }
    let x = Ctx {
        rows: &rows,
        past: &past,
        law,
        spec,
        obj: obj.clone(),
        head: o.head(),
        opener_signers: proposers(o),
        opener_id: o.id().clone(),
        w: &w,
        assents: target_only_assents(o, &get, law, spec),
        lone: false,
        judged: None,
        cache: Default::default(),
        dead: Default::default(),
    };
    let concluders = if prefill {
        x.prefill(Some(&w.concluder)).unwrap_or_default()
    } else {
        members_in(&rows, &past, law, spec, &obj, o.head(), &w.concluder)
    };
    let none = BTreeSet::new();
    if !seated(r, &rows, &past, law, spec, &concluders, duties(&w.concluder, &concluders, &none), &obj) {
        return Some(Ok(false));
    }
    // the author of the act, as a person with all its devices (a key alone over a count of keys)
    if author_apart(&w)
        && x.opener_signers.iter().any(|k| {
            voice_at_row(r, &rows, &past, law, spec, &obj) == voice_of_key_at_row(o, k, &rows, &past, law, spec, &obj)
        })
    {
        return Some(Ok(false)); // out of every count of the window, so no concluder of it
    }
    if k == WinKind::Receipt {
        // a receipt puts no row of the target before the window: none in its past that the opener's past does
        // not hold
        let Some(t) = WindowRow::target_key(o) else { return Some(Ok(true)) };
        let newest = newest_cited(Some(r), Some(t), |i| p.get(i)).stored();
        let cited = r.cited().unwrap_or(&[]);
        return Some(Ok(!rows.iter().any(|q| {
            seat::signed_by(*q, t)
                && q.id() != o.id()
                && !p.past(q.id(), o.id())
                && !cited.contains(q.id())
                && sign_of_life(*q, o, newest, &past)
        })));
    }
    let Some(rec) = r.receipt().and_then(|x| p.get(x)) else { return Some(Ok(false)) };
    if rec.win_kind() != Some(WinKind::Receipt) || rec.signer() != r.signer() || rec.of() != Some(o.id()) {
        return Some(Ok(false));
    }
    let answers: Vec<&R> = voices_of(
        unwithdrawn_by(
            rows.iter().copied().filter(|q| answers_to(*q, o)).collect(),
            &rows,
            &x.ballot_words(),
            says_of,
            &|w, a| seat::same_author(&rows, &past, law, spec, w, a),
        ),
        &x.opener_signers,
        &past,
        &w,
    );
    let newest = newest_cited(Some(rec), WindowRow::target_key(o), |i| p.get(i)).stored();
    let evicted = |i: &R::Id| p.get(i).and_then(|x| WindowRow::target_key(x).cloned());
    let inside: Vec<&R> = rows
        .iter()
        .copied()
        .filter(|q| q.id() != rec.id() && !p.past(q.id(), rec.id()))
        .filter(|q| {
            !WindowRow::target_key(o).is_some_and(|t| seat::signed_by(*q, t))
                || is_live(*q, o, rec, newest, &past, &evicted)
        })
        .collect();
    let elapsed = match (r.at(), rec.at()) {
        (Some(a), Some(b)) => a >= b && a - b >= w.secs,
        _ => false,
    };
    let got = table_outcome(&x, WindowRow::target_key(o), &answers, &inside, elapsed);
    Some(Ok(r.says().is_some_and(|s| s.as_ref() == got)))
}

/// The outcome of window `pid` under recount, given which rows count under the cut.
pub fn outcome<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    pid: usize,
    windows: &Tables<'_, R>,
    law: &SeatLaw,
    spec: &S,
    cut_counts: &dyn Fn(usize) -> bool,
) -> Outcome {
    let Some(w) = table_for(c, pid, windows, None, law) else { return Outcome::None };
    let secs = w.secs;
    let group = seat::group_void_held(c, law, spec);
    outcome_with(
        c,
        pid,
        w,
        &|l, r| {
            Some(match (l.at(), r.at()) {
                (Some(a), Some(b)) => a >= b && a - b >= secs,
                _ => false,
            })
        },
        law,
        spec,
        &|i| cut_counts(i) && !group.contains(&i),
        true,
    )
    .0
}

/// What the held row's citation says about the target's newest row: nothing (`NoRef`: it cites none, or a cited row of the
/// target has no instant: every other row of the target is a sign of life), or the newest cited row's instant, or that a row it
/// cites is not held (`Unheld`, V1, ruled 2026-12-16): its instant is unknown, and only an objection of the target counts, no
/// older row; it is a sign of life when the row arrives, as any late row is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Newest<T> {
    NoRef,
    Unheld,
    At(T),
}

impl<T> Newest<T> {
    /// A stored conclusion reads its own past alone, and cannot hold the cited row's instant: no reference there; V1 is
    /// the reading's.
    fn stored(self) -> Self {
        if matches!(self, Newest::Unheld) {
            Newest::NoRef
        } else {
            self
        }
    }
}

/// [`Newest`] of the held row `rec` over the proposal's target: the newest cited row of the target (`refs.also.cites`).
fn newest_cited<'x, R: WindowRow + 'x>(
    rec: Option<&R>,
    target: Option<&R::Key>,
    get: impl Fn(&R::Id) -> Option<&'x R>,
) -> Newest<R::T> {
    let (Some(rec), Some(target)) = (rec, target) else { return Newest::NoRef };
    let Some(cited) = rec.cited() else { return Newest::NoRef };
    if cited.iter().any(|i| get(i).is_none()) {
        return Newest::Unheld;
    }
    let mut newest: Option<R::T> = None;
    for i in cited {
        let Some(q) = get(i) else { continue };
        if !seat::signed_by(q, target) {
            continue;
        }
        let Some(a) = q.at() else { return Newest::NoRef };
        newest = Some(newest.map_or(a, |b| b.max(a)));
    }
    newest.map_or(Newest::NoRef, Newest::At)
}

/// Whether row `q` of the proposal's target is a sign of life against `newest`: a row that has the proposal in its past is
/// always one (it answers it, whatever its instant); otherwise a row with no instant is one, and a row is one only if its
/// instant is LATER than the newest cited (a tie is not). With no reference, every row is one. With a cited row unheld
/// ([`Newest::Unheld`]): only an objection.
fn sign_of_life<R: WindowRow>(q: &R, p: &R, newest: Newest<R::T>, past: &dyn Fn(&R::Id, &R::Id) -> bool) -> bool {
    if newest == Newest::Unheld {
        return (q.win_kind() == Some(WinKind::Answer) || q.seat_kind() == SeatKind::Answer)
            && q.says().is_some_and(|s| matches!(s.as_ref(), "raised" | "object"));
    }
    if past(p.id(), q.id()) {
        return true;
    }
    match (newest, q.at()) {
        (Newest::At(n), Some(a)) => a > n,
        _ => true,
    }
}

/// A row of the target in the recount (or in the stored conclusion of a landing) is a sign of life: the held row's own cited
/// rows never are (the asker knew them); a landing of the target that removes the held row's signer and is not in the held
/// row's past is one whatever time is cited (line 3, the narrow form, ruled 2026-12-16); every other row goes by
/// [`sign_of_life`].
fn is_live<R: WindowRow>(
    q: &R,
    o: &R,
    rec: &R,
    newest: Newest<R::T>,
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    evicted: &dyn Fn(&R::Id) -> Option<R::Key>,
) -> bool {
    if q.id() != rec.id() && !past(q.id(), rec.id()) && q.win_kind() == Some(WinKind::Landing) {
        let removes = q.of().and_then(evicted).as_ref() == Some(rec.signer());
        if removes {
            return true;
        }
    }
    if rec.cited().is_some_and(|c| c.contains(q.id())) {
        return false;
    }
    sign_of_life(q, o, newest, past)
}

/// The rows of a proposal's target that recount it: the target's sign of life inside the window. Any row of the
/// target concurrent with the landing (`conc`) that is a sign of life against the held row's cited newest row
/// ([`sign_of_life`]). The one place to change what counts.
fn target_signs<'x, R: WindowRow>(
    g: &'x crate::graph::Graph<'_, R>,
    conc: &[usize],
    p: &R,
    rec: Option<&R>,
) -> Vec<&'x R> {
    let Some(t) = WindowRow::target_key(p) else { return Vec::new() };
    let newest = newest_cited(rec, Some(t), |i| g.idx(i).map(|x| g.row(x)));
    let past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    let evicted = |i: &R::Id| g.idx(i).and_then(|x| WindowRow::target_key(g.row(x)).cloned());
    conc.iter()
        .map(|&r| g.row(r))
        .filter(|r| {
            seat::signed_by(*r, t)
                && match rec {
                    Some(rec) => is_live(*r, p, rec, newest, &past, &evicted),
                    None => sign_of_life(*r, p, newest, &past),
                }
        })
        .collect()
}

/// Whether landing `l` of window `pid` STANDS (CC 3.3.6.4, "Recount" and "The outcome"): the window's outcome under
/// recount is `landed`, and `l` is one of the landings that state it. A landing that does not stand ends nothing and
/// seats nothing: the target of an eviction stays seated and the key of an addition is not seated.
pub fn landing_stands<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    pid: usize,
    l: usize,
    windows: &Tables<'_, R>,
    law: &SeatLaw,
    spec: &S,
    cut_counts: &dyn Fn(usize) -> bool,
) -> bool {
    let Some(w) = table_for(c, pid, windows, None, law) else { return false };
    let secs = w.secs;
    stands_over(
        c,
        pid,
        l,
        w,
        &|l, r| {
            Some(match (l.at(), r.at()) {
                (Some(a), Some(b)) => a >= b && a - b >= secs,
                _ => false,
            })
        },
        law,
        spec,
        cut_counts,
    )
}

/// [`landing_stands`] over table `w` (any length type) and the caller's reading of "has elapsed".
#[allow(clippy::too_many_arguments)]
fn stands_over<R: WindowRow, S: CutSpec<R>, D>(
    c: &Concluded<'_, R>,
    pid: usize,
    l: usize,
    w: WindowSpec<D>,
    has_elapsed: &dyn Fn(&R, &R) -> Option<bool>,
    law: &SeatLaw,
    spec: &S,
    cut_counts: &dyn Fn(usize) -> bool,
) -> bool {
    match outcome_with(c, pid, w, has_elapsed, law, spec, cut_counts, true) {
        (Outcome::Landed(v), stood) => v == "landed" && stood.iter().any(|(i, s)| *i == l && *s == v),
        _ => false,
    }
}

/// Whether landing `l` of a self roster's lone-path window (`self_roster_evict`, `self_roster_add`: CC 3.3.6.4) stands:
/// [`landing_stands`] over those two windows' tables, which the text fixes (a strict majority of the roster approving
/// lands at once, the proposer counted; a strict majority of the others objecting refuses it; the proposer's own
/// withdrawal refuses; an eviction whose target signed inside the window is refused; otherwise it lands). A landing of
/// any other opener is read as it was: it stands. The window's length is
/// read through [`WindowRow::spans_window`]: a landing concluded only where its window had elapsed or its count was met over
/// its own past, and the recount adds rows, never a shorter window, so a landing that came early on a count that the recount
/// no longer meets does not stand. Where the adapter cannot say, the landing is read as having concluded by its count if the
/// count was met over its own past (the window has not passed), by time if it was not. A landing or receipt with no instant
/// has not elapsed, so the landing stands by its count alone. Over an agent's voice neither path runs (CC 3.1.3.2): no landing stands. It is what
/// [`CutSpec::landing_stands`] answers for [`seat::SeatCut`].
pub fn self_roster_stands<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    l: usize,
    cut_counts: &dyn Fn(usize) -> bool,
) -> bool {
    let g = &c.g;
    let lr = g.row(l);
    let Some(pid) = lr.of().and_then(|o| g.idx(o)) else { return true };
    let name = match g.row(pid).window() {
        Some(w) if w.as_ref() == "self_roster_evict" => true,
        Some(w) if w.as_ref() == "self_roster_add" => false,
        _ => return true,
    };
    let clause =
        |value: &str, how: How, over: Base, out: &str| Clause { value: value.into(), how, over, out: out.into() };
    // the seat the object counts: `self` over a person's roster, `key` over a voice's (CC 3.1.3.2), read from its founding row
    let seat = match g.row(pid).obj() {
        Some(Obj::Row(gid)) => {
            g.idx(&gid).and_then(|gi| g.row(gi).scope().map(|s| s.as_ref() == "key")).unwrap_or(false)
        }
        _ => false,
    };
    let seat: String = if seat { "key".into() } else { "self".into() };
    let get = |id: &R::Id| g.idx(id).map(|x| g.row(x));
    if agent_voice_obj(g.row(pid), &get, law) {
        return false;
    }
    let table: WindowSpec<()> = WindowSpec {
        counted: seat.clone(),
        concluder: seat,
        opener: None,
        opener_says: Some("approve".into()),
        at_once: alloc::vec![
            clause("approve", How::Strict, Base::All, "landed"),
            clause("withdraw", How::One, Base::Opener, "refused"),
            clause("object", How::Strict, Base::Others, "refused"),
        ],
        silent: name.then(|| "refused".into()),
        at_close: Vec::new(),
        default: "landed".into(),
        target_votes: false,
        secs: (),
    };
    stands_over(c, pid, l, table, &|l, r| l.spans_window(r), law, spec, cut_counts)
}

/// Whether the object of opener `o` is an agent's voice: its founding row is a voice's and states its key an agent's
/// (CC 3.1.3.2: neither path of a roster change runs over it).
fn agent_voice_obj<'r, R: WindowRow + 'r>(o: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>, law: &SeatLaw) -> bool {
    match o.obj() {
        Some(Obj::Row(id)) => get(&id)
            .is_some_and(|g| g.scope().is_some_and(|s| s.as_ref() == "key") && seat::agent_voice_founding(law, g)),
        _ => false,
    }
}

/// [`outcome`], with the opener's table taken through the act binding as [`rule_bound`] takes it.
pub fn outcome_bound<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    pid: usize,
    families: &Families<'_, R>,
    windows: &Tables<'_, R>,
    law: &SeatLaw,
    spec: &S,
    cut_counts: &dyn Fn(usize) -> bool,
) -> Outcome {
    let Some(w) = table_for(c, pid, windows, Some(families), law) else { return Outcome::None };
    let secs = w.secs;
    let group = seat::group_void_held(c, law, spec);
    outcome_with(
        c,
        pid,
        w,
        &|l, r| {
            Some(match (l.at(), r.at()) {
                (Some(a), Some(b)) => a >= b && a - b >= secs,
                _ => false,
            })
        },
        law,
        spec,
        &|i| cut_counts(i) && !group.contains(&i),
        true,
    )
    .0
}

/// The table of opener `pid` as [`outcome_with`] reads it: `None` where the opener is not held or has no table.
fn table_for<R: WindowRow>(
    c: &Concluded<'_, R>,
    pid: usize,
    windows: &Tables<'_, R>,
    families: Option<&Families<'_, R>>,
    law: &SeatLaw,
) -> Option<WindowSpec<R::T>> {
    let g = &c.g;
    if !c.concluded(pid) {
        return None;
    }
    let get = |i: &R::Id| g.idx(i).map(|x| g.row(x));
    table_of(g.row(pid), &get, law, windows, families)
}

/// The outcome of window `pid` under recount over its table `w` (the length's type is the caller's: the recount reads no
/// length but through `has_elapsed`, which says whether a landing and its receipt are a window apart (`None`: it cannot say,
/// and the landing is read as concluded by its count where that was met over its own past, by time where it was not);
/// a landing or receipt with no instant has not elapsed).
#[allow(clippy::too_many_arguments)]
fn outcome_with<R: WindowRow, S: CutSpec<R>, D>(
    c: &Concluded<'_, R>,
    pid: usize,
    w: WindowSpec<D>,
    has_elapsed: &dyn Fn(&R, &R) -> Option<bool>,
    law: &SeatLaw,
    spec: &S,
    cut_counts: &dyn Fn(usize) -> bool,
    prefill: bool,
) -> (Outcome, Vec<(usize, String)>) {
    outcome_core(c, pid, w, has_elapsed, law, spec, cut_counts, prefill, None)
}

/// [`outcome_with`]; `judged`, given by a family's lone admission alone: what is already judged of lone landings. Without it a landing or receipt with no [`WindowRow::at`] has not elapsed, whatever `has_elapsed`
/// says (every window but a family's lone admission, which reads its instants through [`SeatRow::asserted`] and has
/// `has_elapsed` say so, with no instant meaning not elapsed).
#[allow(clippy::too_many_arguments)]
fn outcome_core<R: WindowRow, S: CutSpec<R>, D>(
    c: &Concluded<'_, R>,
    pid: usize,
    w: WindowSpec<D>,
    has_elapsed: &dyn Fn(&R, &R) -> Option<bool>,
    law: &SeatLaw,
    spec: &S,
    cut_counts: &dyn Fn(usize) -> bool,
    prefill: bool,
    judged: Option<&seat::LoneMemo<R::Id>>,
) -> (Outcome, Vec<(usize, String)>) {
    let g = &c.g;
    if !c.concluded(pid) {
        return (Outcome::None, Vec::new());
    }
    let p = g.row(pid);
    let Some(obj) = p.obj() else { return (Outcome::None, Vec::new()) };
    let ls: Vec<usize> = c
        .cs()
        .iter()
        .copied()
        .filter(|&i| g.row(i).win_kind() == Some(WinKind::Landing) && g.row(i).of() == Some(p.id()))
        .collect();
    let rows: Vec<&R> = c.cs().iter().map(|&i| g.row(i)).collect();
    let past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    let x = Ctx {
        rows: &rows,
        past: &past,
        law,
        spec,
        obj: obj.clone(),
        head: p.head(),
        opener_signers: proposers(p),
        opener_id: p.id().clone(),
        w: &w,
        assents: target_only_assents(p, &|i: &R::Id| g.idx(i).map(|x| g.row(x)), law, spec),
        lone: p.seat_kind() == SeatKind::Proposal,
        judged,
        cache: Default::default(),
        dead: Default::default(),
    };
    if prefill {
        x.prefill(None);
    }
    // the rows that ended a seat over the object, with the keys each ended
    let mut gone: Vec<(BTreeSet<R::Key>, usize)> = Vec::new();
    for &u in c.cs() {
        let ur = g.row(u);
        // (a self roster's proposal that does not stand at the reading ended nothing: `seat::stands_alone`; `cut_counts` leaves out
        // the removals that would empty the list together)
        if ur.seat_kind() == SeatKind::Unseat
            && ur.obj().as_ref() == Some(&obj)
            && cut_counts(u)
            && seat::stands_alone(c, law, spec, u)
        {
            gone.push((ur.to().iter().cloned().collect(), u));
        }
    }
    let mut by: Option<BTreeMap<&R::Id, &R>> = None;
    for &wi in c.cs() {
        let wr = g.row(wi);
        if wr.seat_kind() != SeatKind::Withdraw {
            continue;
        }
        // a withdrawal that names a scope ends the signer's seat on the roster only where it ends its stay as a
        // member over the object (seat::stay_end): one naming a duty lays that seat down, and the key's voice
        // stands; the older presentation's founding seat of scope `duty` holds `member`, so laying it down ends
        // the stay; one naming `member` of an offer that seats no member ends nothing
        if wr.scope().is_some() {
            let by = by.get_or_insert_with(|| g.rows().iter().map(|r| (r.id(), *r)).collect());
            if seat::stay_end(law, by, wr, &|a| c.concluded_id(a.id()) && g.id_in_past(a.id(), wi)).as_ref()
                != Some(&obj)
            {
                continue;
            }
        }
        if let Some(o) = wr.target().and_then(|t| g.idx(t)).map(|t| g.row(t)) {
            if o.seat_kind() == SeatKind::Offer && o.obj().as_ref() == Some(&obj) {
                // nobody is gone unless the withdrawal ends that key's seat (`seat::withdrawal_ends`, the one reading)
                let by = &*by.get_or_insert_with(|| g.rows().iter().map(|r| (r.id(), *r)).collect());
                let sc: Option<&str> = o.scope().map(|s| s.as_ref());
                let eq = seat::duty_seat(law, by, o);
                let sg = seat::withdrawal_signs(c, law, spec, wr);
                let lv = seat::leaves_at(c, law, spec, wi, &sg);
                let ks: BTreeSet<R::Key> = o
                    .to()
                    .iter()
                    .filter(|k| seat::withdrawal_ends(c, law, spec, by, o, k, sc, wr, &sg, &lv, eq))
                    .cloned()
                    .collect();
                if !ks.is_empty() {
                    gone.push((ks, wi));
                }
            }
        }
    }
    let late_but = |r: usize, on: &BTreeSet<usize>| {
        gone.iter().any(|(ks, x)| !on.contains(x) && ks.contains(g.row(r).signer()) && !g.in_past(r, *x))
    };
    let late = |r: usize| late_but(r, &BTreeSet::new());
    // the voters that vote by a key of their own, a duty's or the target's: [`seated`]
    let mut duty_voters = x.held(&Base::Scope("moderate".into()));
    if w.target_votes {
        duty_voters.extend(WindowRow::target_key(p).cloned());
    }
    let mut voters = x.base(&Base::All);
    voters.extend(duty_voters.iter().cloned());
    // an answer is taken back by the party that signed it, from any live device of a person
    let taken_by = |w: &R, a: &R| seat::same_author(x.rows, x.past, law, spec, w, a);
    if ls.is_empty() {
        // no landing has concluded: a count that is met needs no clock and no concluder, so the table's at-once
        // outcome over the answers held is the outcome; short of it the window is open
        let held: Vec<&R> =
            c.cs().iter().copied().filter(|&r| answers_to(g.row(r), p) && !late(r)).map(|r| g.row(r)).collect();
        let counted: Vec<&R> = c.cs().iter().copied().filter(|&r| !late(r)).map(|r| g.row(r)).collect();
        let held = unwithdrawn_by(held, &counted, &x.ballot_words(), says_of, &taken_by);
        let got =
            table_outcome(&x, WindowRow::target_key(p), &voices_of(held, &x.opener_signers, &past, &w), &[], false);
        return (if got == "open" { Outcome::Open } else { Outcome::Landed(got) }, Vec::new());
    }
    let mut said: Vec<(usize, Option<String>)> = Vec::new();
    for l in g.frontier(&ls) {
        let lr = g.row(l);
        // a removal that is in force only through this landing silences nobody's answer to it (D8, D11b)
        let on = if gone.iter().any(|(_, x)| g.in_past(l, *x)) {
            seat::lost_with(c, law, spec, l, pid)
        } else {
            BTreeSet::new()
        };
        let conc: Vec<usize> = c.cs().iter().copied().filter(|&r| g.concurrent(r, l) && !late_but(r, &on)).collect();
        let ans: Vec<&R> = conc
            .iter()
            .map(|&r| g.row(r))
            .filter(|r| answers_to(*r, p) && seated(*r, x.rows, x.past, law, spec, &voters, &duty_voters, &x.obj))
            .collect();
        let Some(rec) = lr.receipt().and_then(|x| g.idx(x)) else {
            said.push((l, None));
            continue;
        };
        let tgt: Vec<&R> = if w.silent.is_some() { target_signs(g, &conc, p, Some(g.row(rec))) } else { Vec::new() };
        let mine: Vec<usize> = c.cs().iter().copied().filter(|&q| g.in_past(q, l)).collect();
        let tnew = newest_cited(Some(g.row(rec)), WindowRow::target_key(p), |i| g.idx(i).map(|x| g.row(x)));
        let tpast = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
            (Some(a), Some(b)) => g.in_past(a, b),
            _ => false,
        };
        let mut inside: Vec<&R> = mine
            .iter()
            .copied()
            .filter(|&q| q != rec && !g.in_past(q, rec))
            .map(|q| g.row(q))
            .filter(|q| {
                !WindowRow::target_key(p).is_some_and(|t| seat::signed_by(*q, t))
                    || is_live(*q, p, g.row(rec), tnew, &tpast, &|i: &R::Id| {
                        g.idx(i).and_then(|x| WindowRow::target_key(g.row(x)).cloned())
                    })
            })
            .collect();
        inside.extend(tgt.iter().copied());
        let in_past: Vec<&R> = mine.iter().map(|&q| g.row(q)).filter(|q| answers_to(*q, p)).collect();
        let mut answers = in_past.clone();
        answers.extend(ans);
        // a withdrawal of a ballot concurrent with the landing is recounted with it, as an answer is
        let wrows: Vec<&R> = mine.iter().chain(&conc).map(|&q| g.row(q)).collect();
        let answers = voices_of(
            unwithdrawn_by(answers, &wrows, &x.ballot_words(), says_of, &taken_by),
            &x.opener_signers,
            &past,
            &w,
        );
        // a landing or receipt with no instant has not elapsed; otherwise the caller says whether the window's length
        // has passed, and where it cannot, the landing concluded by its count (the day has not passed) where that count was
        // met over its own past, and by time (the day has passed) where it was not
        // (a family's lone admission reads its instants through `asserted`, not `at`: `judged` given, its `has_elapsed` says)
        let stated =
            if judged.is_none() { (lr.at().map(|_| ()), g.row(rec).at().map(|_| ())) } else { (Some(()), Some(())) };
        let elapsed = match stated {
            (Some(_), Some(_)) => match has_elapsed(lr, g.row(rec)) {
                Some(v) => v,
                None => {
                    let rows_past: Vec<&R> = mine.iter().map(|&q| g.row(q)).collect();
                    let seen = voices_of(
                        unwithdrawn_by(in_past, &rows_past, &x.ballot_words(), says_of, &taken_by),
                        &x.opener_signers,
                        &past,
                        &w,
                    );
                    table_outcome(&x, WindowRow::target_key(p), &seen, &[], false) != "landed"
                }
            },
            _ => false,
        };
        let again = table_outcome(&x, WindowRow::target_key(p), &answers, &inside, elapsed);
        let says = lr.says().map(|s| String::from(s.as_ref()));
        // a landing by the author's own other device is not in force at a reader that holds the link, though it concluded
        // before the link arrived (a link takes no conclusion back): the author, as a person with all its devices, is no
        // concluder of a judgment of its own act. The answer "not in force" is this outcome and its standing landings.
        let by_author = author_apart(&w)
            && p.seat_kind() != SeatKind::Proposal
            && voice_at_row(lr, x.rows, x.past, law, spec, &x.obj)
                == voice_at_row(p, x.rows, x.past, law, spec, &x.obj);
        said.push((l, if says.as_deref() == Some(again.as_str()) && !by_author { says } else { None }));
    }
    // a landing that does not stand is no voice against one that does
    let stood: Vec<(usize, String)> = said.iter().filter_map(|(l, s)| s.clone().map(|s| (*l, s))).collect();
    let standing: Vec<String> = stood.iter().map(|(_, s)| s.clone()).collect();
    match ops::one(standing) {
        Some(v) => (Outcome::Landed(v), stood),
        None => (Outcome::Contested, stood),
    }
}

// ---- a family's lone admission of a member whose keys are lost (CC 3.3.4, CC 3.3.6.4, CC 4.5.13) --------------------
//
// `family_lone_admit`, ruled 2026-12-25 (models/causal_kernel/FAMILY_LONE_ADMIT.md; the Python twin is `seat.family_lone_*`
// and `window.lone_admit_spec`): one member proposes a person, the person accepts, and after the family's window a landing
// seats the person as a member, unless another member objected. The opener is the family's membership proposal; the kernel
// builds the table itself ([`lone_table`]) and the caller supplies no table, no name and no length. The held row (a
// [`WinKind::Receipt`]) and the landing are the PROPOSER's alone, by any live device, the landing signed by the key that
// signed its held row. The window is read from the family record in force at the head the proposal names
// ([`SeatRow::lone_admit_window`]), at least 72 hours; instants are [`SeatRow::asserted`], in the law's ticks.

/// The table of a family's lone admission: counted and concluded by `member`; one objection by another member (`raised`) refuses
/// at once; with none the landing lands when the window has run. No silent clause, no clause at the close, and the proposal's
/// signer says nothing by proposing.
fn lone_table() -> WindowSpec<()> {
    WindowSpec {
        counted: "member".into(),
        concluder: "member".into(),
        opener: None,
        opener_says: None,
        at_once: alloc::vec![Clause {
            value: "raised".into(),
            how: How::One,
            over: Base::Others,
            out: "refused".into()
        }],
        silent: None,
        at_close: Vec::new(),
        default: "landed".into(),
        target_votes: false,
        secs: (),
    }
}

/// Whether `o` is a membership proposal over a family and the law has this window: with the acts bound, the row
/// (admit, member, family) lists `family_lone_admit` (else no such window: its receipts and landings conclude nothing); with
/// none bound, it is read.
fn lone_opener<'r, R: WindowRow + 'r>(o: &R, get: &dyn Fn(&R::Id) -> Option<&'r R>, law: &SeatLaw) -> bool {
    o.seat_kind() == SeatKind::Proposal
        && o.obj().is_some_and(|obj| seat::kind_of(law, get, &obj) == Some(CommunityKind::Family))
        && (law.acts.is_none()
            || seat::policy_for(law, Act::Admit, ScopeClass::Member, CommunityKind::Family)
                .is_some_and(|(pols, _)| pols.iter().any(|p| p == "family_lone_admit")))
}

/// Row `r` (a held row or a landing) is the proposer's: signed by a member seated at the head the proposal names, as the person
/// (any live device) that signed the proposal.
#[allow(clippy::too_many_arguments)]
fn lone_concluder<R: WindowRow, S: CutSpec<R>>(
    r: &R,
    o: &R,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
    obj: &ObjOf<R>,
    memo: &seat::LoneMemo<R::Id>,
) -> bool {
    let ms =
        members_in_scopes_with(rows, past, law, spec, obj, o.head(), &["member"], Some(memo)).pop().unwrap_or_default();
    seated(r, rows, past, law, spec, &ms, &BTreeSet::new(), obj)
        && voice_at_row(r, rows, past, law, spec, obj) == voice_at_row(o, rows, past, law, spec, obj)
}

/// The conclusion of a receipt, a landing or an answer of a lone admission `o` (a membership proposal over a family).
#[allow(clippy::too_many_arguments)]
fn lone_rule<R: WindowRow, S: CutSpec<R>>(
    p: &Past<'_, '_, R>,
    r: &R,
    k: WinKind,
    o: &R,
    rows: &[&R],
    past: &dyn Fn(&R::Id, &R::Id) -> bool,
    law: &SeatLaw,
    spec: &S,
) -> bool {
    if k == WinKind::Answer {
        return true; // whether its voice counts is read against the roster at the proposal's head
    }
    let Some(obj) = o.obj() else { return false };
    if k != WinKind::Receipt && k != WinKind::Landing {
        return false;
    }
    let memo = seat::LoneMemo::default();
    if !lone_concluder(r, o, rows, past, law, spec, &obj, &memo) {
        return false;
    }
    if k == WinKind::Receipt {
        return true; // a proposal has no target: no row of it to put before the window
    }
    let Some(rec) = r.receipt().and_then(|x| p.get(x)) else { return false };
    if rec.win_kind() != Some(WinKind::Receipt) || rec.signer() != r.signer() || rec.of() != Some(o.id()) {
        return false;
    }
    let w = lone_table();
    let signers = proposers(o);
    let x = Ctx {
        rows,
        past,
        law,
        spec,
        obj: obj.clone(),
        head: o.head(),
        opener_signers: signers,
        opener_id: o.id().clone(),
        w: &w,
        assents: false,
        lone: true,
        judged: Some(&memo),
        cache: Default::default(),
        dead: Default::default(),
    };
    // a withdrawn objection still stops the proposal: only a ballot is withdrawn, and this table has none
    let answers: Vec<&R> = voices_of(
        unwithdrawn_by(
            rows.iter().copied().filter(|q| answers_to(*q, o)).collect(),
            rows,
            &x.ballot_words(),
            says_of,
            &|w, a| seat::same_author(rows, past, law, spec, w, a),
        ),
        &x.opener_signers,
        past,
        &w,
    );
    let win = seat::lone_window_ticks(p.graph(), p.ancestors(), law, spec, o);
    let elapsed = seat::lone_elapsed(rec, r, win);
    let got = table_outcome(&x, None, &answers, &[], elapsed);
    r.says().is_some_and(|s| s.as_ref() == got)
}

/// Whether landing `l` of a family's lone admission STANDS (CC 3.3.4, CC 3.3.6.4 "Recount" and "The outcome"; CC 4.5.13): the
/// window's outcome under the recount is `landed` and `l` is one of the landings that state it, and no line of the page gives a
/// reason against it over the landing's own past. It is what [`CutSpec::family_lone_stands`] answers for
/// [`seat::SeatCut`]; a landing of any other opener does not stand here.
pub fn family_lone_stands<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    l: usize,
    memo: &seat::LoneMemo<R::Id>,
    cut_counts: &dyn Fn(usize) -> bool,
) -> bool {
    let g = &c.g;
    let Some(pid) = g.row(l).of().and_then(|o| g.idx(o)) else { return false };
    let o = g.row(pid);
    let get = |i: &R::Id| g.idx(i).map(|x| g.row(x));
    if !c.concluded(pid) || !lone_opener(o, &get, law) {
        return false;
    }
    // judged once per landing and view (the rows read): an earlier landing is judged over its own past, each landing of which is
    // judged over its own
    let mut view: Vec<(R::Id, bool)> = c.cs().iter().map(|&i| (g.row(i).id().clone(), cut_counts(i))).collect();
    view.sort();
    let id = g.row(l).id();
    if let Some(v) = memo.get(id, &view) {
        return v;
    }
    let (out, stood) = lone_outcome(c, pid, law, spec, memo, cut_counts);
    let lands =
        matches!(&out, Outcome::Landed(v) if v == "landed") && stood.iter().any(|(i, s)| *i == l && s == "landed");
    let got = lands && lone_reason(c, law, spec, pid, Some(l), memo).is_none();
    memo.put(id, view, got);
    got
}

/// The outcome of the window of lone admission `pid` under the recount, and the landings that state it and stand.
fn lone_outcome<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    pid: usize,
    law: &SeatLaw,
    spec: &S,
    judged: &seat::LoneMemo<R::Id>,
    cut_counts: &dyn Fn(usize) -> bool,
) -> (Outcome, Vec<(usize, String)>) {
    let win = seat::lone_window_ticks(&c.g, c.cs(), law, spec, c.g.row(pid));
    outcome_core(
        c,
        pid,
        lone_table(),
        &|landing, receipt| Some(seat::lone_elapsed(receipt, landing, win)),
        law,
        spec,
        cut_counts,
        true,
        Some(judged),
    )
}

/// Why a family's lone admission seats nobody (the page's lines 1 to 7, in its order): the token of the text where it has one.
/// The window itself (an objection, its length) is read by the outcome, not here.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum LoneReason {
    /// `not_a_proposal`: the row is no membership proposal of one person over a family, or its role is not the member
    /// role, or the subject is an agent's key, or its emitter is no member that counts (a founder under `founder_only`).
    NotAProposal,
    /// `invalid_expiry`: the proposal states no valid end ([`seat::proposal_expiry_valid`]).
    InvalidExpiry,
    /// `proposer_gone`: the proposer's seat ended by a counted removal or a resignation in the landing's past, or a counted
    /// removal of the proposer is beside the landing at the reader that holds it.
    ProposerGone,
    /// `already_member`: the person is a member in the landing's past.
    AlreadyMember,
    /// `no_acceptance`: no live acceptance of this proposal by the person.
    NoAcceptance,
    /// `not_concluder`: a landing or held row that is not the proposer's, or whose held row is not its signer's own.
    NotConcluder,
    /// `landing_not_standing`: a landing states `landed` and the window does not give it.
    LandingNotStanding,
    /// A refusal of the text's Admission (a decline, a reply conflict, a withdrawn acceptance, a role mismatch, the proposal
    /// withdrawn or at its end): its own token.
    Refused(Refusal),
}

impl LoneReason {
    /// The reason's token.
    pub fn as_str(self) -> &'static str {
        match self {
            LoneReason::NotAProposal => "not_a_proposal",
            LoneReason::InvalidExpiry => "invalid_expiry",
            LoneReason::ProposerGone => "proposer_gone",
            LoneReason::AlreadyMember => "already_member",
            LoneReason::NoAcceptance => "no_acceptance",
            LoneReason::NotConcluder => "not_concluder",
            LoneReason::LandingNotStanding => "landing_not_standing",
            LoneReason::Refused(r) => r.token(),
        }
    }
}

/// Why the lone admission of proposal `pi` seats nobody over its landing `landing`'s own causal past, or over every concluded
/// row where there is no landing: `None` where no line of the page stands against it. Lines 1 to 6 of the page, in its order;
/// the proposer's seat is the person's, read at the proposal's own past against the members of the landing's past.
pub(crate) fn lone_reason<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    pi: usize,
    landing: Option<usize>,
    memo: &seat::LoneMemo<R::Id>,
) -> Option<LoneReason> {
    let g = &c.g;
    let o = g.row(pi);
    let Some(obj) = o.obj() else { return Some(LoneReason::NotAProposal) };
    let rows: Vec<usize> = match landing {
        Some(l) => c.cs().iter().copied().filter(|&q| g.in_past(q, l)).collect(),
        None => c.cs().to_vec(),
    };
    let refs: Vec<&R> = rows.iter().map(|&q| g.row(q)).collect();
    let [k] = o.to() else { return Some(LoneReason::NotAProposal) };
    // only the member seat: a proposal stating another role lands nothing by the window
    if seat::role_of(o).is_some_and(|w| w.as_ref() != "member") {
        return Some(LoneReason::NotAProposal);
    }
    // the subject's kind is asked of the proposal, the row that would give the seat (`KEY_KIND.md` 4, 5a): its own `agent` word that
    // is the proposal or is in the proposal's past
    let placed_agent = rows
        .iter()
        .any(|&q| (q == pi || g.in_past(q, pi)) && seat::word_of(law, g.row(q)).is_some_and(|w| &w.0 == k && w.2));
    if placed_agent {
        return Some(LoneReason::NotAProposal);
    }
    if !seat::proposal_expiry_valid(law, o) {
        return Some(LoneReason::InvalidExpiry);
    }
    if !seat::proposal_vouched(g, &rows, law, spec, pi, o, &obj, Some(memo)) {
        return Some(LoneReason::NotAProposal);
    }
    let past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    let sc = seat::concluded_in(spec.order(), refs.iter().copied());
    let mem: BTreeSet<R::Key> = Seats::build_lone(&sc, law, spec, memo).holders("member", &obj, None);
    if !seated(o, &refs, &past, law, spec, &mem, &BTreeSet::new(), &obj) {
        return Some(LoneReason::ProposerGone);
    }
    if mem.contains(k) {
        return Some(LoneReason::AlreadyMember);
    }
    let pid = o.id();
    let accs = seat::live_replies(g, &rows, law, spec, k, pid, SeatKind::Accept);
    if accs.is_empty() {
        if !seat::live_replies(g, &rows, law, spec, k, pid, SeatKind::Decline).is_empty() {
            return Some(LoneReason::Refused(Refusal::Declined));
        }
        if refs.iter().any(|q| q.seat_kind() == SeatKind::Accept && q.answers() == Some(pid)) {
            return Some(LoneReason::Refused(Refusal::AcceptanceWithdrawn));
        }
        if seat::taken_back(g, &rows, law, spec, o) {
            return Some(LoneReason::Refused(Refusal::ProposalExpired));
        }
        return Some(LoneReason::NoAcceptance);
    }
    // the landing's own instant against the proposal's end; with no landing (or none stated) the proposal's own instant, so
    // the reading is of the rows as if one landed before the end
    let at = landing.and_then(|l| g.row(l).asserted()).or(o.asserted());
    let wid = landing.map_or(o.id(), |l| g.row(l).id());
    let mut why: Option<Refusal> = None;
    let mut accs: Vec<&R> = accs;
    accs.sort_by(|a, b| a.id().cmp(b.id()));
    for a in accs {
        // the acceptance restates the proposal's role (none is the member role)
        if role_word(a) != role_word(o) {
            why = why.or(Some(Refusal::AcceptanceMismatch));
            continue;
        }
        let facts = seat::Widening { obj: Some(obj.clone()), role: seat::role_of(o), at, id: wid, judged: Some(memo) };
        match seat::admission_over(g, &rows, law, spec, k, a, Some(facts)) {
            Ok(()) => return None,
            Err(e) => why = why.or(Some(e)),
        }
    }
    why.map(LoneReason::Refused)
}

/// The answer for a family's lone admission (the page's section 2): what the reader holding `c` can say of proposal `proposal`.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum LoneAdmission<I> {
    /// A landing that stands seats the person, no line of the page against it. The landing's id (the least, where several stand).
    Seats(I),
    /// An objection by another member refuses it at once (or a landing states `refused`, and stands).
    Refused,
    /// An objection concurrent with a landing, counted again with it: the landing does not stand and nothing is decided.
    Contested,
    /// The window has not run (or an instant is missing), with no objection and no reason against it.
    Pending,
    /// It concludes nothing, for every reader and every arrival order, for this reason.
    Nothing(LoneReason),
    /// A row it depends on is not held: retry when it is. Names the row waited for (the least of those named).
    Waits(I),
}

impl<I> LoneAdmission<I> {
    /// The answer's token: `seats`, `refused`, `contested`, `pending`, `nothing`, `waits`.
    pub fn as_str(&self) -> &'static str {
        match self {
            LoneAdmission::Seats(_) => "seats",
            LoneAdmission::Refused => "refused",
            LoneAdmission::Contested => "contested",
            LoneAdmission::Pending => "pending",
            LoneAdmission::Nothing(_) => "nothing",
            LoneAdmission::Waits(_) => "waits",
        }
    }

    /// The reason of a [`LoneAdmission::Nothing`].
    pub fn reason_why(&self) -> Option<&LoneReason> {
        match self {
            LoneAdmission::Nothing(r) => Some(r),
            _ => None,
        }
    }

    /// [`LoneAdmission::reason_why`] as the token string: one reading, two shapes.
    #[deprecated(note = "use LoneAdmission::reason_why: one reading, typed")]
    pub fn reason(&self) -> Option<&'static str> {
        self.reason_why().map(|r| r.as_str())
    }
}

/// Where the lone admission `proposal` stands over the concluded rows `c` (the page's section 2; the Python twin is
/// `seat.family_lone_state`). `waiting`: the rows offered and not held, each with the ids it lacks ([`crate::held::Held::lacks`]),
/// which is how the caller says what it cannot hold: a waiting row of this proposal (itself, a held row, a landing, an
/// objection) answers [`LoneAdmission::Waits`] with the least id it lacks. The first line that holds is the answer: a row not
/// held waits; no proposal here (or no such window in the law's acts table) is `Nothing(NotAProposal)`; a reason of lines 1 to
/// 6 over the least concluded landing's past (over every row, with none); an objection refuses, a concurrent one contests;
/// a landing that is not the proposer's, or has no held row of its own signer's, concludes nothing; the window not run
/// is pending; a landing that stands seats. Reading with no landing never seats: only a landing does.
pub fn lone_admission<R: WindowRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    proposal: &R::Id,
    waiting: &[(&R, Vec<R::Id>)],
) -> LoneAdmission<R::Id> {
    let g = &c.g;
    // the least id a waiting row lacks, whatever order the caller lists them in
    let first = |lacks: &Vec<R::Id>| lacks.iter().min().cloned().unwrap_or_else(|| proposal.clone());
    let mut waits: Vec<R::Id> = Vec::new();
    for (w, lacks) in waiting {
        if w.id() == proposal {
            return LoneAdmission::Waits(first(lacks));
        }
        if w.of() == Some(proposal) {
            waits.push(first(lacks));
        }
    }
    let Some(pi) = g.idx(proposal) else { return LoneAdmission::Waits(proposal.clone()) };
    if let Some(w) = waits.into_iter().min() {
        return LoneAdmission::Waits(w);
    }
    let o = g.row(pi);
    let get = |i: &R::Id| g.idx(i).map(|x| g.row(x));
    if !c.concluded(pi) || !lone_opener(o, &get, law) {
        return LoneAdmission::Nothing(LoneReason::NotAProposal);
    }
    let cut = crate::cut::Cut::new(c, spec);
    let counts = |i: usize| cut.counts(i);
    let memo = seat::LoneMemo::default();
    let ls: Vec<usize> = (0..g.rows().len())
        .filter(|&i| g.row(i).win_kind() == Some(WinKind::Landing) && g.row(i).of() == Some(proposal))
        .collect();
    let conc: Vec<usize> = ls.iter().copied().filter(|&i| c.concluded(i)).collect();
    let least = |xs: &[usize]| xs.iter().copied().min_by(|&a, &b| g.row(a).id().cmp(g.row(b).id()));
    let stands: Vec<usize> = conc
        .iter()
        .copied()
        .filter(|&l| {
            g.row(l).says().is_some_and(|s| s.as_ref() == "landed")
                && spec.family_lone_stands(c, law, l, &memo, &counts)
        })
        .collect();
    if let Some(l) = least(&stands) {
        // a counted removal of the proposer beside the landing (neither in the other's past): the landing counts at its own
        // head, and the person is not seated from the removal's head on, for a reader that holds it
        let q = Seats::new(c, law, spec, None);
        let rows: Vec<&R> = c.cs().iter().map(|&i| g.row(i)).collect();
        let kv = spec.key_view().unwrap_or(crate::key_end::none());
        let pl = seat::Persons::over(&rows, law, spec, Some(&obj_of(o)), kv);
        let me = |k: &R::Key| pl.voice(k).unwrap_or_else(|| k.clone());
        let who = me(o.signer());
        let beside = q.ended().iter().any(|(k, u, ob)| {
            Some(ob) == o.obj().as_ref()
                && g.row(*u).seat_kind() == SeatKind::Unseat
                && me(k) == who
                && g.concurrent(*u, l)
        });
        if beside {
            return LoneAdmission::Nothing(LoneReason::ProposerGone);
        }
        return LoneAdmission::Seats(g.row(l).id().clone());
    }
    if let Some(why) = lone_reason(c, law, spec, pi, least(&conc).or_else(|| least(&ls)), &memo) {
        return LoneAdmission::Nothing(why);
    }
    let (out, _) = lone_outcome(c, pi, law, spec, &memo, &counts);
    match &out {
        Outcome::Landed(v) if v == "refused" => return LoneAdmission::Refused,
        Outcome::Contested => return LoneAdmission::Contested,
        _ => {}
    }
    // a landing held and not concluded: the proposer's alone, by a held row of its own signer's, else it concludes nothing
    let all: Vec<&R> = g.rows().to_vec();
    let past = |a: &R::Id, b: &R::Id| match (g.idx(a), g.idx(b)) {
        (Some(a), Some(b)) => g.in_past(a, b),
        _ => false,
    };
    let obj = obj_of(o);
    for &l in ls.iter().filter(|&&l| !c.concluded(l)) {
        let lr = g.row(l);
        let rec = lr.receipt().and_then(|x| g.idx(x)).map(|x| g.row(x));
        let own = rec.is_some_and(|rc| {
            rc.win_kind() == Some(WinKind::Receipt) && rc.signer() == lr.signer() && rc.of() == Some(proposal)
        });
        if !own || !lone_concluder(lr, o, &all, &past, law, spec, &obj, &memo) {
            return LoneAdmission::Nothing(LoneReason::NotConcluder);
        }
    }
    let unheld_receipt = (0..all.len())
        .any(|i| g.row(i).win_kind() == Some(WinKind::Receipt) && g.row(i).of() == Some(proposal) && !c.concluded(i));
    if unheld_receipt {
        return LoneAdmission::Nothing(LoneReason::NotConcluder);
    }
    if matches!(&out, Outcome::Landed(v) if v == "landed") {
        return LoneAdmission::Nothing(LoneReason::LandingNotStanding);
    }
    LoneAdmission::Pending
}

/// The role a row states, none being the member role.
fn role_word<R: SeatRow>(x: &R) -> &str {
    x.role().map_or("member", |w| w.as_ref())
}

/// The proposal's object (a proposal that is none was answered before this is asked).
fn obj_of<R: WindowRow>(o: &R) -> ObjOf<R> {
    o.obj().expect("a proposal over a family names its object")
}

// ---- a window's table from its policy row -------------------------------------------------------------------

/// A typed rule cell of a policy row (`enact_rule`, `cancel_rule`, `floor_rule`): `{kind, num, den, count, roles,
/// choices}` as the table writes it, a field it leaves out `None` (or empty).
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct RuleCell {
    /// `fraction`, `strict_majority`, `strict_majority_of_others`, `one_of_n`, `voices`, `voices_or_roster`,
    /// `voted_majority`, `role_at`, `ranked_irv`, `protocol` or `none`.
    pub kind: String,
    /// A fraction's numerator.
    pub num: Option<u64>,
    /// A fraction's denominator.
    pub den: Option<u64>,
    /// A count of voices.
    pub count: Option<u64>,
    /// The roles of `role_at`.
    pub roles: Vec<String>,
    /// The choices of `ranked_irv`.
    pub choices: Option<u64>,
}

/// A cell of a policy row's `counted` object: its value and the section that states it.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Cell {
    /// The value (`unstated` where the text does not state it).
    pub value: String,
    /// The section, where the table cites one.
    pub cc_ref: Option<String>,
}

/// The `counted` object of a policy row (the table's `counted_columns`).
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct CountedCells {
    /// The role tokens counted, joined by `+`, less `-target`, `-proposer` or `-node`.
    pub count_set: Cell,
    /// `person` or `key`.
    pub voice: Cell,
    /// `signed`, `named`, `act` or `founding`.
    pub counted_at: Cell,
    /// `scrubs`, `objection` or `ballot`.
    pub voices: Cell,
    /// `yes`: a row of the target inside the window refuses it.
    pub target_silent: Cell,
    /// `adds`, `removes` or `no`.
    pub changes_set: Cell,
    /// `yes`: the target's own yes is a voice.
    pub target_voice: Cell,
}

/// A prose cell of a policy row (`enact`, `cancel`, `floor`): JSON `null`, a string, or a `{num, den}` fraction.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Stated {
    /// `null`.
    Null,
    /// A string.
    Text(String),
    /// `{num, den}`.
    Fraction(u64, u64),
}

/// A cell of words: a list (`["landed", "refused"]`), or one word (`—`, `unstated`).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Words {
    /// A list.
    Listed(Vec<String>),
    /// One word.
    Word(String),
}

impl Words {
    fn list(&self) -> &[String] {
        match self {
            Words::Listed(v) => v,
            Words::Word(_) => &[],
        }
    }
}

/// The `comparison` cell: how the enact, the cancel and the floor are met (`more_than` or `at_least` the fraction).
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Comparison {
    /// The enact's.
    pub enact: String,
    /// The cancel's.
    pub cancel: String,
    /// The floor's.
    pub floor: String,
}

/// One row of the governance policy table (the Constitution's `manifests/governance_policy.json`, `families`),
/// every field as the table carries it. The crate reads no JSON: the caller decodes the row into this, unchanged.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PolicyRow {
    /// The family.
    pub family: String,
    /// The sections.
    pub cc_ref: String,
    /// `two_path`, `mirror`, `cosigned`, `ranked` or `tally`.
    pub kind: String,
    /// The standing set, in words.
    pub standing_set: String,
    /// `standing` or `active`.
    pub base: String,
    /// The enact, in words or a fraction.
    pub enact: Stated,
    /// The cancel, in words or a fraction.
    pub cancel: Stated,
    /// The floor, in words or a fraction.
    pub floor: Stated,
    /// The enact, typed.
    pub enact_rule: RuleCell,
    /// The cancel, typed.
    pub cancel_rule: RuleCell,
    /// The floor, typed.
    pub floor_rule: RuleCell,
    /// The counted columns.
    pub counted: CountedCells,
    /// `base`, `others` or `—`.
    pub cancel_over: String,
    /// The text's description of the close with no count met (`default_at_close` is the leaf): carried, unread.
    pub at_window: String,
    /// Who signs the landing: a scope word of the count set (`-proposer`: any but the opener's signer), `local`
    /// (each node reads its own close and signs nothing), `none` (the row lands when its count is met).
    pub concluder: String,
    /// The scope whose act opens the window; `none`: nothing signed opens it.
    pub opener: String,
    /// What the opening act counts as: `approve`, `nothing` or `fires`.
    pub opener_says: String,
    /// The leaves a landing may state (`landed`, `refused`); `—` where the row has no window rows.
    pub outcome_words: Words,
    /// What an answer says: `assent` and `raised`, `for` and `against`, `cosign`, `ballot`.
    pub answer_words: Words,
    /// The leaf at the close with no count met.
    pub default_at_close: String,
    /// What `landed` means for the row (carried, read for no spec cell).
    pub landed_means: String,
    /// What `refused` means for the row (carried, read for no spec cell).
    pub refused_means: String,
    /// How the enact, the cancel and the floor are met.
    pub comparison: Comparison,
    /// The base, where the text states it as a number.
    pub stated_census: Option<u64>,
    /// The window's length.
    pub window_secs: u64,
    /// The window's class (a key of the table's `window_classes`).
    pub window_class: String,
    /// No instant landing.
    pub irreversible: bool,
    /// A floored, unopposed proposal lands at the close.
    pub reverse_path: bool,
    /// The corridor (a key of the table's `min_count`, for a row that has one).
    pub corridor: String,
    /// The models.
    pub model: Vec<String>,
    /// `default` or `normative`.
    pub status: String,
    /// The note.
    pub note: String,
}

/// The cells of the policy table every row is read with: `min_count` and `window_classes`.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct PolicyTable {
    /// The least voices, by corridor.
    pub min_count: BTreeMap<String, u64>,
    /// The length of each window class.
    pub window_classes: BTreeMap<String, u64>,
}

/// The base `active`, which the table states as a law and not a count (CC 4.5.13, `base_law`): the caller says which.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Active {
    /// The room has at most `base_law.k` members: the base is the members (`base(N) = N`).
    WithinK,
    /// The census's figure (CC 6.1.9), which the kernel takes and does not check ([`Base::Stated`]).
    Census(u64),
}

/// A fraction cell with both its numbers, the denominator not zero.
fn whole(rule: &RuleCell) -> bool {
    rule.num.is_some() && rule.den.is_some_and(|d| d > 0)
}

/// Why a cell stops a row giving a window's table. Ordered by its word and then the cell it names ([`Why::word`],
/// [`Why::other`]), as `window.py` orders its reasons, so the two lists of a row are the same list.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why {
    /// The cell reads `unstated`.
    Unstated,
    /// A value [`spec_from_policy`] does not read as a window.
    Unknown,
    /// The cell disagrees with another cell of the row (named).
    Disagrees(&'static str),
    /// The row carries no window (`window_secs` 0).
    NoWindow,
    /// The row's kind is a counted row, a ranked count or a tally, which no window table closes.
    NotAWindow,
    /// The row's close is each node's own and signs nothing (`concluder` `local`): no landing to judge.
    Local,
    /// The table has no column for what the table needs (named).
    NoCell(&'static str),
    /// The cell needs what the caller states and did not (named).
    Caller(&'static str),
}

impl Why {
    /// The reason's word, as `window.py` writes it.
    pub fn word(&self) -> &'static str {
        match self {
            Why::Unstated => "unstated",
            Why::Unknown => "unknown",
            Why::Disagrees(_) => "disagrees",
            Why::NoWindow => "no_window",
            Why::NotAWindow => "not_a_window",
            Why::Local => "local",
            Why::NoCell(_) => "no_cell",
            Why::Caller(_) => "caller",
        }
    }
    /// The other cell or the thing it names, where it names one.
    pub fn other(&self) -> Option<&'static str> {
        match self {
            Why::Disagrees(o) | Why::NoCell(o) | Why::Caller(o) => Some(o),
            _ => None,
        }
    }
}

impl PartialOrd for Why {
    fn partial_cmp(&self, o: &Self) -> Option<core::cmp::Ordering> {
        Some(self.cmp(o))
    }
}

impl Ord for Why {
    fn cmp(&self, o: &Self) -> core::cmp::Ordering {
        (self.word(), self.other().unwrap_or("")).cmp(&(o.word(), o.other().unwrap_or("")))
    }
}

/// A cell that stops a row giving a window's table, and why. Ordered by the cell, then the reason ([`Why`]'s order).
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct PolicyRefusal {
    /// The cell, as the table names it (`counted.voices`, `cancel_over`, ...).
    pub cell: &'static str,
    /// Why.
    pub why: Why,
}

impl PolicyRefusal {
    /// The refusal's token: the cause's word ([`Why::word`]).
    pub fn as_str(&self) -> &'static str {
        self.why.word()
    }
}

const NONE: &str = "\u{2014}";

/// The window table one row of the policy table gives, every cell read, nothing defaulted but where the
/// Constitution's text states it; or every cell that stops it, sorted and once each (the table names its cells; it
/// does not order them). `window.py`'s `spec_from_policy` is the same reading; ADOPTING.md lists each cell.
///
/// `active` is the base `active` where the row states no census; `seat`, where the count set names several seats
/// (`self+key`), the one the object seats; `ticks_per_second`, how many of the caller's instant units make a second
/// (`1000` for milliseconds, as the wire's `asserted_at`): the table's `window_secs` is seconds, and
/// [`WindowSpec::secs`] is in the caller's units, `window_secs * ticks_per_second` (refused `window_secs` `Unknown`
/// where that overflows `u64` or `T`). A `two_path` or `mirror` row gives a table:
/// - `counted.count_set`: the scope counted (the seat); `-proposer` counts the others ([`Base::Others`]).
/// - `concluder`: a scope word of the count set, the counted scope (`-proposer`: the opener's signer apart, by
///   [`author_apart`]); `local` is refused ([`Why::Local`]). `opener`: the counted scope ([`None`]) or another.
/// - `opener_says`: `approve`, the yes of `answer_words` (CC 3.1.9.2); `nothing`, no voice.
/// - `answer_words`: objection's `assent` and `raised`, or a ballot's `for` and `against`: the clauses' values.
/// - `outcome_words` (`landed`, `refused`): the clauses' leaves; `default_at_close`, the default.
/// - `comparison`: the enact, cancel and floor, `more_than` ([`How::MoreAtLeast`]; [`How::Strict`] for 1/2 with at
///   most one voice) or `at_least` ([`How::AtLeast`]).
/// - two_path: `enact_rule` at once (at the close where `irreversible`), at least `min_count` voices; `cancel_rule`
///   over `cancel_over`, at once on the self corridor (CC 3.3.6.4), at the close otherwise; `floor_rule` with
///   `reverse_path` at the close, left out where `default_at_close` is `landed` too; the self corridor's proposer's
///   withdrawal, `refused` at once (CC 3.3.6.4).
/// - mirror: a strict majority enact of the one answer word with the floor's voices, at once; a `role_at` enact (one
///   holder of the role, a ballot's words), as ruled 2026-11-28: the holder's `for` landed and `against` refused at
///   once over [`Base::Scope`] of the role, two that disagree resolving nothing.
/// - `counted.target_silent` `yes`: `silent` `refused`; `counted.target_voice` `yes`: `target_votes`.
/// - `base`, `stated_census`: the members; [`Base::Stated`] of the census; `active` as the caller says.
/// - `window_secs`, which `window_class` must give too.
///
/// Carried and read for no cell: `at_window`, `landed_means`, `refused_means`, `cc_ref`, `model`, `status`, `note`.
/// Ruled 2026-11-28: `accord_halt`'s concluder `local` (each node's own fuse, no landing: refused, [`Why::Local`]) and
/// opener_says `fires` (no confirming voice); a counted row at the window stays open (`at_window` `dropped` is a
/// storage note, read for nothing; a `cosigned` row is refused).
pub fn spec_from_policy<T: TryFrom<u64>>(
    row: &PolicyRow,
    table: &PolicyTable,
    active: Option<Active>,
    seat: Option<&str>,
    ticks_per_second: u64,
) -> Result<WindowSpec<T>, Vec<PolicyRefusal>> {
    let mut why: Vec<PolicyRefusal> = Vec::new();
    let mut no = |cell: &'static str, w: Why| why.push(PolicyRefusal { cell, why: w });
    let c = &row.counted;
    for (name, cell) in [
        ("counted.count_set", &c.count_set),
        ("counted.voice", &c.voice),
        ("counted.counted_at", &c.counted_at),
        ("counted.voices", &c.voices),
        ("counted.target_silent", &c.target_silent),
        ("counted.changes_set", &c.changes_set),
        ("counted.target_voice", &c.target_voice),
    ] {
        if cell.value == "unstated" {
            no(name, Why::Unstated);
        }
    }
    let aw_unstated = row.answer_words == Words::Word("unstated".into());
    for (name, unstated) in [
        ("concluder", row.concluder == "unstated"),
        ("opener", row.opener == "unstated"),
        ("opener_says", row.opener_says == "unstated"),
        ("answer_words", aw_unstated),
    ] {
        if unstated {
            no(name, Why::Unstated);
        }
    }
    match table.window_classes.get(&row.window_class) {
        None => no("window_class", Why::Unknown),
        Some(&s) if s != row.window_secs => no("window_secs", Why::Disagrees("window_class")),
        _ => {}
    }
    if row.window_secs == 0 {
        no("window_secs", Why::NoWindow);
    }
    for (cell, prose, rule, other) in [
        ("enact", &row.enact, &row.enact_rule, "enact_rule"),
        ("cancel", &row.cancel, &row.cancel_rule, "cancel_rule"),
        ("floor", &row.floor, &row.floor_rule, "floor_rule"),
    ] {
        let fits = match prose {
            Stated::Null => rule.kind == "none",
            Stated::Text(_) => rule.kind != "none",
            Stated::Fraction(n, d) => rule.kind == "fraction" && rule.num == Some(*n) && rule.den == Some(*d),
        };
        if !fits {
            no(cell, Why::Disagrees(other));
        }
    }
    let cmp = &row.comparison;
    for (cell, v) in
        [("comparison.enact", &cmp.enact), ("comparison.cancel", &cmp.cancel), ("comparison.floor", &cmp.floor)]
    {
        if v != "more_than" && v != "at_least" {
            no(cell, Why::Unknown);
        }
    }
    let mut toks = c.count_set.value.split('-');
    let incl: Vec<&str> = toks.next().unwrap_or("").split('+').collect();
    let excl: Vec<&str> = toks.collect();
    let less = row.standing_set.replace(',', " ").split_whitespace().any(|w| w == "less");
    if less == excl.is_empty() {
        no("counted.count_set", Why::Disagrees("standing_set"));
    }
    let kind = row.kind.as_str();
    match kind {
        "two_path" | "mirror" => {}
        "cosigned" | "ranked" | "tally" => no("kind", Why::NotAWindow),
        _ => no("kind", Why::Unknown),
    }
    if row.concluder == "local" {
        no("concluder", Why::Local);
    }
    if !matches!(kind, "two_path" | "mirror") || row.concluder == "local" {
        return Err(sorted(why));
    }
    // ---- a window: two_path or mirror
    let words: &[String] = row.outcome_words.list();
    if words.is_empty() || words.iter().any(|w| !matches!(w.as_str(), "held" | "landed" | "refused")) {
        no("outcome_words", Why::Unknown);
    }
    let has = |w: &str| words.iter().any(|x| x == w);
    let (landed_ok, refused_ok) = (has("landed"), has("refused"));
    let default = row.default_at_close.clone();
    if !has(&default) {
        no("default_at_close", Why::Disagrees("outcome_words"));
    }
    if incl.len() > 1 {
        match seat {
            None => no("counted.count_set", Why::Caller("the seat the object counts, of the count set")),
            Some(s) if !incl.contains(&s) => no("counted.count_set", Why::Disagrees("seat")),
            _ => {}
        }
    } else if seat.is_some_and(|s| s != incl[0]) {
        no("counted.count_set", Why::Disagrees("seat"));
    }
    let scope = String::from(seat.filter(|s| incl.contains(s)).unwrap_or(incl[0]));
    if excl.iter().any(|e| *e != "proposer") {
        no("counted.count_set", Why::Unknown);
    }
    let others = excl.contains(&"proposer");
    // a scope word of the count set, or all of them (`self+key`: the seat the object counts)
    let named = |w: &str| {
        let w = w.split('-').next().unwrap_or("");
        incl.contains(&w) || (incl.len() > 1 && w.split('+').eq(incl.iter().copied()))
    };
    if !named(&row.concluder) {
        no("concluder", Why::Unknown);
    }
    if row.concluder.ends_with("-proposer") != others {
        no("concluder", Why::Disagrees("counted.count_set"));
    }
    let opener = if named(&row.opener) { None } else { Some(row.opener.clone()) };
    if row.opener == "none" || row.opener == NONE {
        no("opener", Why::Unknown);
    }
    match c.voice.value.as_str() {
        "key" if row.corridor != "self" => no("counted.voice", Why::Disagrees("corridor")),
        "person" | "key" | "unstated" => {}
        _ => no("counted.voice", Why::Unknown),
    }
    if !matches!(c.counted_at.value.as_str(), "named" | "act" | "unstated") {
        no("counted.counted_at", Why::Unknown);
    }
    let aw: &[String] = row.answer_words.list();
    let all_in = |set: &[&str]| aw.iter().all(|w| set.contains(&w.as_str()));
    let (yes_w, no_w) = match c.voices.value.as_str() {
        "objection" if !aw.is_empty() && all_in(&["assent", "raised"]) => ("assent", "raised"),
        "ballot" if aw.len() == 2 && all_in(&["for", "against"]) && aw[0] != aw[1] => ("for", "against"),
        v => {
            if v != "unstated" {
                no("counted.voices", Why::Disagrees("answer_words"));
            }
            ("", "")
        }
    };
    let says = match row.opener_says.as_str() {
        "approve" => Some(String::from(yes_w)),
        "nothing" => None,
        _ => {
            no("opener_says", Why::Unknown);
            None
        }
    };
    let mut over = match (row.stated_census, row.base.as_str(), active) {
        (Some(n), _, a) => {
            if a.is_some() {
                no("base", Why::Disagrees("active"));
            }
            Base::Stated(n)
        }
        (None, "standing", a) => {
            if a.is_some() {
                no("base", Why::Disagrees("active"));
            }
            Base::All
        }
        (None, "active", None) => {
            no("base", Why::Caller("the census figure (CC 6.1.9), or within_k"));
            Base::All
        }
        (None, "active", Some(Active::WithinK)) => Base::All,
        (None, "active", Some(Active::Census(n))) => Base::Stated(n),
        _ => {
            no("base", Why::Unknown);
            Base::All
        }
    };
    if others {
        if over != Base::All {
            no("counted.count_set", Why::Disagrees("base"));
        }
        over = Base::Others;
    }
    let mc_ = table.min_count.get(&row.corridor).copied();
    let mut mc = || {
        if mc_.is_none() {
            no("corridor", Why::Unknown);
        }
        mc_.unwrap_or(0)
    };
    let mut leaf_no = Vec::new();
    let mut leaf = |w: &'static str| {
        if !has(w) {
            leaf_no.push(w);
        }
        String::from(w)
    };
    let clause = |value: &str, how: How, over: Base, out: String| Clause { value: value.into(), how, over, out };
    let frac = |n: u64, d: u64, comparison: &str, least: u64| match comparison {
        "more_than" if (n, d) == (1, 2) && least <= 1 => How::Strict,
        "more_than" if least > 0 => How::MoreAtLeast(n, d, least),
        "more_than" => How::More(n, d),
        _ => How::AtLeast(n, d, least),
    };
    let (er, cr, fr) = (&row.enact_rule, &row.cancel_rule, &row.floor_rule);
    let lone = row.corridor == "self";
    let (mut at_once, mut at_close) = (Vec::new(), Vec::new());
    let mut unknown: Vec<&'static str> = Vec::new();
    let mut disagree: Vec<(&'static str, &'static str)> = Vec::new();
    if kind == "two_path" {
        if er.kind != "fraction" || !whole(er) {
            unknown.push("enact_rule");
        }
        let m = mc();
        let enact =
            clause(yes_w, frac(er.num.unwrap_or(0), er.den.unwrap_or(0), &cmp.enact, m), over.clone(), leaf("landed"));
        if !row.irreversible {
            at_once.push(enact.clone());
        }
        if lone {
            at_once.push(clause("withdraw", How::One, Base::Opener, leaf("refused")));
        }
        let co = row.cancel_over.as_str();
        let cancel = match cr.kind.as_str() {
            "fraction" if !whole(cr) => {
                unknown.push("cancel_rule");
                None
            }
            "fraction" => {
                if co != "base" {
                    disagree.push(("cancel_over", "cancel_rule"));
                }
                let (n, d) = (cr.num.unwrap_or(0), cr.den.unwrap_or(0));
                Some(clause(no_w, frac(n, d, &cmp.cancel, m), over.clone(), leaf("refused")))
            }
            "strict_majority_of_others" => {
                if co != "others" {
                    disagree.push(("cancel_over", "cancel_rule"));
                } else if over != Base::All {
                    disagree.push(("cancel_over", "base"));
                }
                Some(clause(no_w, How::Strict, Base::Others, leaf("refused")))
            }
            "none" if co == NONE => None,
            _ => {
                unknown.push("cancel_rule");
                None
            }
        };
        if let Some(cl) = cancel {
            if lone {
                at_once.push(cl)
            } else {
                at_close.push(cl)
            }
        }
        if row.irreversible {
            at_close.push(enact);
        }
        if row.reverse_path {
            let floor = match fr.kind.as_str() {
                "fraction" if whole(fr) => Some(clause(
                    yes_w,
                    frac(fr.num.unwrap_or(0), fr.den.unwrap_or(0), &cmp.floor, m),
                    over.clone(),
                    leaf("landed"),
                )),
                "one_of_n" => Some(clause(yes_w, How::One, over.clone(), leaf("landed"))),
                "none" => None,
                _ => {
                    unknown.push("floor_rule");
                    None
                }
            };
            // a floor that gives the default is no clause
            if let (Some(f), false) = (floor, default == "landed") {
                at_close.push(f);
            }
        }
    } else {
        // a mirror: the act is in force and its window counts against it; the floor is the enact's least voices
        if cr.kind != "none" {
            unknown.push("cancel_rule");
        }
        match (er.kind.as_str(), fr.kind.as_str(), fr.count) {
            ("strict_majority", "voices", Some(k)) => {
                if aw.len() != 1 {
                    disagree.push(("answer_words", "enact_rule"));
                } else {
                    let how = if cmp.enact == "more_than" { How::MoreAtLeast(1, 2, k) } else { How::AtLeast(1, 2, k) };
                    at_once.push(clause(&aw[0], how, over.clone(), leaf("landed")));
                }
            }
            ("role_at", f, k) => {
                // the ruling of 2026-11-28 (moderation_action): a holder of the role resolves the window by its own
                // ballot, `for` landed and `against` refused, at once; two holders' ballots that disagree resolve
                // nothing (`table_outcome`) and the window runs on to the members' count
                match (er.roles.as_slice(), er.count, c.voices.value.as_str()) {
                    ([role], Some(1), "ballot") => {
                        at_once.push(clause(yes_w, How::One, Base::Scope(role.clone()), leaf("landed")));
                        at_once.push(clause(no_w, How::One, Base::Scope(role.clone()), leaf("refused")));
                    }
                    _ => unknown.push("enact_rule"),
                }
                match (f, k, c.voices.value.as_str()) {
                    ("voted_majority", Some(k), "ballot") => at_close.push(clause(
                        yes_w,
                        How::MoreOfVoted(1, 2, k, no_w.into()),
                        over.clone(),
                        leaf("landed"),
                    )),
                    _ => unknown.push("floor_rule"),
                }
            }
            _ => unknown.push("enact_rule"),
        }
    }
    let mut silent = None;
    if c.target_silent.value == "yes" {
        if c.changes_set.value != "removes" {
            disagree.push(("counted.target_silent", "counted.changes_set"));
        }
        silent = Some(leaf("refused"));
    }
    let tv = c.target_voice.value == "yes";
    if tv && c.changes_set.value != "adds" {
        disagree.push(("counted.target_voice", "counted.changes_set"));
    }
    // `assent`: the target of a removal approves it and only approves (read by the caller as [`CutSpec::target_assents`]);
    // on an adding row it disagrees with what the row changes
    if c.target_voice.value == "assent" && c.changes_set.value != "removes" {
        disagree.push(("counted.target_voice", "counted.changes_set"));
    }
    for w in leaf_no {
        no(
            "outcome_words",
            Why::Disagrees(if w == "landed" { "a clause's leaf landed" } else { "a clause's leaf refused" }),
        );
    }
    let _ = (landed_ok, refused_ok);
    for cell in unknown {
        no(cell, Why::Unknown);
    }
    for (cell, other) in disagree {
        no(cell, Why::Disagrees(other));
    }
    // the table states seconds; the rule compares the length with the caller's instants (`WindowRow::at`), so the
    // length is stated in the caller's units: seconds times ticks per second, refused where it overflows u64 or `T`
    let secs = row.window_secs.checked_mul(ticks_per_second).and_then(|t| T::try_from(t).ok());
    if secs.is_none() {
        no("window_secs", Why::Unknown);
    }
    let Some(secs) = secs.filter(|_| why.is_empty()) else { return Err(sorted(why)) };
    Ok(WindowSpec {
        counted: scope.clone(),
        concluder: scope,
        opener,
        opener_says: says,
        at_once,
        silent,
        at_close,
        default,
        target_votes: tv,
        secs,
    })
}

fn sorted(mut why: Vec<PolicyRefusal>) -> Vec<PolicyRefusal> {
    why.sort();
    why.dedup();
    why
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::layers::conclude;
    use crate::seat::{seat_rule, Conf};
    use alloc::vec;

    struct Lcg(u64);
    impl Lcg {
        fn next(&mut self, n: u64) -> u64 {
            self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            (self.0 >> 33) % n.max(1)
        }
    }

    /// The size a stated base counts over is read whole past `u32::MAX` (no truncation on a 32-bit target) and
    /// never below the members the rows seat.
    #[test]
    fn a_stated_base_is_read_whole_and_never_below_the_members() {
        let big = u32::MAX as u64 + 1;
        assert_eq!(base_size(13, &Base::Stated(big)), big as u128);
        assert_eq!(base_size(13, &Base::Stated(big + 13)), big as u128 + 13);
        assert_eq!(base_size(13, &Base::Stated(5)), 13);
        assert_eq!(base_size(13, &Base::All), 13);
        // nine approvals of thirteen members over a stated 2^32 meet no 2/3 count, nor over 2^32 + 13
        for s in [big, big + 13] {
            assert!(!seat::met_wide(Some(Policy::AtLeast(2, 3)), 9, base_size(13, &Base::Stated(s)), None));
        }
        assert!(seat::met_wide(Some(Policy::AtLeast(2, 3)), 9, base_size(13, &Base::Stated(5)), None));
    }

    #[derive(Clone, Debug)]
    struct W {
        id: u32,
        names: Vec<u32>,
        signer: u32,
        kind: SeatKind,
        to: Vec<u32>,
        cosigners: Vec<u32>,
        scope: Option<String>,
        obj: Option<Obj<u32, u32>>,
        conf: Option<Conf>,
        head: Vec<u32>,
        policy: Option<String>,
        of: Option<u32>,
        win: Option<WinKind>,
        window: Option<String>,
        says: Option<String>,
        receipt: Option<u32>,
        at: Option<i64>,
        target: Option<u32>,
    }

    impl W {
        fn new(id: u32, names: Vec<u32>, signer: u32) -> W {
            W {
                id,
                names,
                signer,
                kind: SeatKind::Other,
                to: vec![],
                cosigners: vec![],
                scope: None,
                obj: None,
                conf: None,
                head: vec![],
                policy: None,
                of: None,
                win: None,
                window: None,
                says: None,
                receipt: None,
                at: None,
                target: None,
            }
        }
    }

    impl Row for W {
        type Id = u32;
        type Key = u32;
        fn id(&self) -> &u32 {
            &self.id
        }
        fn names(&self) -> &[u32] {
            &self.names
        }
        fn signer(&self) -> &u32 {
            &self.signer
        }
    }

    impl SeatRow for W {
        fn duty_holders_carried(&self) -> bool {
            false
        }
        type Word = String;
        fn word(s: &'static str) -> String {
            s.into()
        }
        // an owner binding names its owner in `to`: that key is its author
        // an owner-binding's author; no other row here states one
        fn author(&self) -> Option<&u32> {
            SeatRow::scope(self).filter(|s| AsRef::<str>::as_ref(*s) == "owner").and_then(|_| self.to.first())
        }
        fn seat_kind(&self) -> SeatKind {
            self.kind
        }
        fn to(&self) -> &[u32] {
            &self.to
        }
        fn cosigners(&self) -> &[u32] {
            &self.cosigners
        }
        fn scope(&self) -> Option<&String> {
            self.scope.as_ref()
        }
        fn obj(&self) -> Option<Obj<u32, u32>> {
            self.obj.clone()
        }
        fn conf(&self) -> Option<Conf> {
            self.conf
        }
        fn head(&self) -> &[u32] {
            &self.head
        }
        fn policy(&self) -> Option<&String> {
            self.policy.as_ref()
        }
        fn of(&self) -> Option<&u32> {
            self.of.as_ref()
        }
        fn target(&self) -> Option<&u32> {
            self.target.as_ref()
        }
        fn says(&self) -> Option<&String> {
            self.says.as_ref()
        }
    }

    impl WindowRow for W {
        type T = i64;
        fn win_kind(&self) -> Option<WinKind> {
            self.win
        }
        fn window(&self) -> Option<&String> {
            self.window.as_ref()
        }
        fn receipt(&self) -> Option<&u32> {
            self.receipt.as_ref()
        }
        fn at(&self) -> Option<i64> {
            self.at
        }
    }

    struct NoCut;
    impl CutSpec<W> for NoCut {
        type Slot = u32;
        type Say = ();
        fn key_slot(&self, k: &u32) -> u32 {
            *k
        }
        fn on_slots(&self, r: &W) -> BTreeSet<u32> {
            core::iter::once(r.signer).collect()
        }
        fn cuts_of(&self, _r: &W) -> BTreeSet<u32> {
            BTreeSet::new()
        }
        fn says(&self, _r: &W) {}
    }

    const SCOPES: [&str; 5] = ["member", "moderate", "all", "others", "concl"];
    const OUTS: [&str; 3] = ["enact", "cancel", "open"];

    /// Clauses drawn from `g`, and from `h` (a second stream, so that `g` draws what it drew before) a clause
    /// counted over those who voted and a stated base, now and then one past 32 bits.
    fn clauses(g: &mut Lcg, h: &mut Lcg) -> Vec<Clause> {
        let mut out: Vec<Clause> = (0..g.next(3))
            .map(|_| Clause {
                value: if g.next(3) == 0 { "no".into() } else { "approve".into() },
                how: match g.next(4) {
                    0 => How::Strict,
                    1 => How::One,
                    2 => How::AtLeast(2, 3, 1),
                    _ => How::More(1, 2),
                },
                over: match g.next(6) {
                    0 => Base::All,
                    1 => Base::Others,
                    2 => Base::Scope("moderate".into()),
                    3 if g.next(3) == 0 => Base::Scope("all".into()),
                    4 if g.next(3) == 0 => Base::Scope("others".into()),
                    _ => Base::Scope("concl".into()),
                },
                out: OUTS[g.next(2) as usize].into(),
            })
            .collect();
        for cl in &mut out {
            if h.next(5) == 0 {
                cl.how =
                    How::MoreOfVoted(1, 2, h.next(3), if cl.value == "no" { "approve".into() } else { "no".into() });
            }
            if h.next(6) == 0 {
                cl.over = Base::Stated(if h.next(8) == 0 { (1u64 << 32) + h.next(9) } else { h.next(15) });
            }
        }
        out
    }

    /// A group with seats in five scopes (two named `all` and `others`), an opener at its version, answers
    /// (some withdrawn, by their signer or another key), the concluder's receipt and landings, under a generated
    /// table (some clauses counted over those who voted, some over a stated base): every conclusion and the outcome are
    /// the same whether the scopes the table reads are walked at once or each when first asked.
    #[test]
    fn prefilled_scopes_answer_as_scopes_read_when_asked() {
        // a roster seat over a group is placed by the founding record or a counted row: the members are seated by
        // the founding record, and the agent's key by the room's counted admission
        let mut law = SeatLaw::default();
        law.policy.insert("community_invite".into(), Policy::AtLeast(2, 3));
        // a check about counting: the room states no duty holder, and the lock would stop every admission in it
        law.lock = crate::seat::LockLaw::NotRead;
        let mut g = Lcg(3);
        let mut h = Lcg(17);
        let (mut cases, mut bad, mut landed, mut both) = (0usize, 0usize, 0usize, 0usize);
        for _ in 0..3_000 {
            let n = 2 + g.next(6) as u32;
            let mut f = W::new(0, vec![], 1);
            f.kind = SeatKind::Offer;
            f.to = vec![1];
            f.scope = Some("member".into());
            f.obj = Some(Obj::Row(0));
            f.conf = Some(Conf::Own);
            let mut rows = vec![f];
            let mut id = 10;
            for k in 1..=n {
                for sc in SCOPES {
                    if (sc == "member" && k == 1) || g.next(3) == 0 {
                        continue;
                    }
                    if sc == "member" {
                        // the founding record lists and is signed by the member (the draw order is as before)
                        rows[0].to.push(k);
                        rows[0].cosigners.push(k);
                        id += 1;
                        continue;
                    }
                    let mut o = W::new(id, vec![0], 1);
                    o.kind = SeatKind::Offer;
                    o.to = vec![k];
                    if k != 1 {
                        o.cosigners = vec![k];
                    }
                    o.scope = Some(sc.into());
                    o.obj = Some(Obj::Row(0));
                    o.conf = Some(Conf::Own);
                    rows.push(o);
                    id += 1;
                }
            }
            // the newest counted change over the room: the opener names it as its head (H1, H8: a head is a counted
            // change or the founding row, never a note)
            let mut newest = 0;
            // now and then the last key holds an agent's seat as well: every base leaves it out, read either way
            let mut agent_and_member = None;
            if (id + n).is_multiple_of(4) {
                let mut o = W::new(id, vec![0], 1);
                o.kind = SeatKind::Offer;
                o.to = vec![n];
                // the room's counted admission: every member signs it (key 1 is the signer), and the agent's own
                // signature is its consent
                o.cosigners = rows[0].to.iter().copied().filter(|&k| k != 1).chain([n]).collect();
                o.scope = Some(AGENT.into());
                o.obj = Some(Obj::Row(0));
                o.conf = Some(Conf::Group);
                o.head = vec![0];
                o.policy = Some("community_invite".into());
                newest = o.id;
                let seated_by_founding = rows[0].to.contains(&n);
                rows.push(o);
                // an agent's seat is never given to a key that holds a person's seat there (`KEY_KIND.md` 5k), so that admission
                // seats the last key only where the founding record does not. There the room then admits the same key as a member
                // too, naming the agent's admission as its head: the key holds both seats
                if !seated_by_founding {
                    let mut m = W::new(id + 1, vec![id], 1);
                    m.kind = SeatKind::Offer;
                    m.to = vec![n];
                    m.cosigners = rows[0].to.iter().copied().filter(|&k| k != 1).chain([n]).collect();
                    m.scope = Some("member".into());
                    m.obj = Some(Obj::Row(0));
                    m.conf = Some(Conf::Group);
                    m.head = vec![id];
                    m.policy = Some("community_invite".into());
                    newest = m.id;
                    agent_and_member = Some((id, m.id));
                    rows.push(m);
                }
            }
            let v = W::new(100, rows.iter().map(|r| r.id).collect(), 1);
            rows.push(v);
            let mut op = W::new(200, vec![100], 1 + g.next(n as u64) as u32);
            op.win = Some(WinKind::Open);
            op.window = Some("w".into());
            op.obj = Some(Obj::Row(0));
            op.head = vec![newest];
            rows.push(op);
            let mut answers = vec![];
            for j in 0..g.next(2 * n as u64) as u32 {
                let mut a = W::new(300 + j, vec![200], 1 + g.next(n as u64 + 1) as u32);
                a.win = Some(WinKind::Answer);
                a.of = Some(200);
                a.says = Some(if g.next(3) == 0 { "no".into() } else { "approve".into() });
                answers.push(a.id);
                // now and then its signer, or another key, withdraws it (drawn from `h`)
                let wd = (h.next(4) == 0).then(|| {
                    let by = if h.next(3) == 0 { 1 + h.next(n as u64) as u32 } else { a.signer };
                    let mut w = W::new(600 + j, vec![a.id], by);
                    w.kind = SeatKind::Withdraw;
                    w.target = Some(a.id);
                    w
                });
                rows.push(a);
                rows.extend(wd);
            }
            let c_key = 1 + g.next(n as u64) as u32;
            let mut rc = W::new(400, vec![200], c_key);
            rc.win = Some(WinKind::Receipt);
            rc.of = Some(200);
            rc.at = Some(0);
            rows.push(rc);
            for l in 0..1 + g.next(2) as u32 {
                let named: Vec<u32> = answers.iter().copied().filter(|_| g.next(2) == 0).collect();
                let mut ld = W::new(500 + l, [vec![400], named].concat(), c_key);
                ld.win = Some(WinKind::Landing);
                ld.of = Some(200);
                ld.receipt = Some(400);
                ld.at = Some(g.next(100) as i64);
                ld.says = Some(OUTS[g.next(3) as usize].into());
                rows.push(ld);
            }
            let spec = WindowSpec {
                counted: "member".into(),
                concluder: if g.next(2) == 0 { "concl".into() } else { "member".into() },
                opener: None,
                opener_says: if g.next(2) == 0 { Some("approve".into()) } else { None },
                at_once: clauses(&mut g, &mut h),
                silent: None,
                at_close: clauses(&mut g, &mut h),
                default: "cancel".into(),
                target_votes: false,
                secs: 50,
            };
            let tables = |w: &String| if w == "w" { Some(spec.clone()) } else { None };
            let concl = |prefill: bool| {
                conclude(
                    rows.iter(),
                    |p| match rule_with(p, &tables, None, &law, &NoCut, prefill) {
                        Some(v) => v.unwrap_or(false),
                        None => seat_rule(p, &law, &NoCut, &|_| true),
                    },
                    None,
                )
            };
            let (a, b) = (concl(true), concl(false));
            cases += 1;
            bad += (a.all() != b.all()) as usize;
            // (the two admissions of the last key both conclude: the worlds this check is for)
            both +=
                agent_and_member.is_some_and(|(o, m)| [o, m].iter().all(|i| a.concluded(a.g.idx(i).unwrap()))) as usize;
            let op = a.g.idx(&200).unwrap();
            let oa = outcome(&a, op, &tables, &law, &NoCut, &|_| true);
            let ob = {
                match table_for(&a, op, &tables, None, &law) {
                    None => Outcome::None,
                    Some(w) => {
                        let secs = w.secs;
                        outcome_with(
                            &a,
                            op,
                            w,
                            &|x, y| Some(matches!((x.at(), y.at()), (Some(a), Some(b)) if a >= b && a - b >= secs)),
                            &law,
                            &NoCut,
                            &|_| true,
                            false,
                        )
                        .0
                    }
                }
            };
            landed += matches!(oa, Outcome::Landed(_)) as usize;
            cases += 1;
            bad += (oa != ob) as usize;
        }
        assert!(landed > 300, "only {landed} windows landed");
        // without a key that holds a seat the base counts and an agent's seat beside it, a base that keeps the agents reads as one
        // that leaves them out, and this check would say nothing about it (it did not from 0.13.0, where the lock came in, to 0.17.0)
        assert!(both > 200, "the last key holds an agent's seat and a member's in only {both} worlds");
        assert_eq!(bad, 0, "{bad} of {cases} differ");
    }
}
