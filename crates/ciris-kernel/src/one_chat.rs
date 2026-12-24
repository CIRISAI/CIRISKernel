//! The one chat of two persons (kernel 0.11.0): which of their rooms of two is "the chat".
//! `models/causal_kernel/one_chat.py`, rules page `models/causal_kernel/ONE_CHAT.md`, proof `proofs/TwoRoom.lean` (`chat`, `chat_some`,
//! `chat_none`, `chat_same`, `chat_moves`, `chat_rises`, `one_room`, `noted`, `noted_one`), checked by `check_one_chat.py`.
//!
//! Among the rooms of two both PERSONS are seated in now, and nobody else, the chat is the one whose founding row is dated last, then the one with the greatest
//! room id. No invitation, no clock, no arrival order and no mark is an input.
//!
//! 1. **A room of two is a fact of its founding row**: its FIRST version states `cohort_subkind: pair` (CC 3.2, "Canonical `cohort_subkind: pair`";
//!    [`SeatRow::cohort_subkind`] of the founding row, a later version changes nothing). A founding row that states another value is not one; one that states
//!    none is asked of the host's bridge [`OneChatRow::pair_before`] (a room founded before that member existed: the host's own record, not the Constitution's
//!    reading). A room that shrank to two is not one.
//! 2. **The date is the founding row's own stated one** ([`SeatRow::asserted`]), never the time this reader admitted it.
//! 3. **Seated now**: a key of the person is on the room's live roster ([`seat::live_roster`]: every leaving, removal and seating again is read);
//!    the person of a key is the person whose self roster (or, in a private room, whose voice's roster) seats it. In a PRIVATE room the person
//!    behind a room key is no row: the host gives the voice of each person per room ([`Facts`]); where it is not given, the room is
//!    [`Missing::Voice`], never "not in it".
//! 4. The date first, then the id (a tie goes to the HIGHER founding row id).
//! 5. **No third person seated now** (TwoRoom's `Full`: what is written to the one must never be read by another): such a room is no candidate, stays in
//!    `rooms`, and is named in [`OneChat::third`]. A key whose person cannot be told (on no roster; in a private room not a voice stated as the pair's)
//!    counts as possibly a third: the room is [`Missing::Person`], in `open`, never the chat.
//!
//! [`OneChat`]: `chat` the choice; `rooms` every room of two both are or were seated in (a client shows the messages of all of them); `half` the
//! rooms only one of them is in now, lowest id first; `open` the held rooms of two that could still displace the choice (founded later than the
//! chat, any where there is none) and cannot be read yet; `unread` what each unread room lacks, the earlier ones too. Two founding rows
//! declaring one room ([`SeatRow::group_id`]) are never picked between ([`Missing::Rivals`]); a room with no stated date cannot be ordered
//! ([`Missing::Date`]). `rooms` reads whose key a seat was with no end (a key since revoked or taken off its person's roster stays theirs), so what was
//! written in a room is never hidden by the end of a device; `chat`, `half` and `third` read the live keys only.
//!
//! Cost: two self-roster maps over the concluded rows (the live one, and the one with no end), then a walk of the founding rows of two.

use crate::cut::CutSpec;
use crate::key_end::KeyEndRow;
use crate::layers::Concluded;
use crate::seat::{self, Obj, SeatKind, SeatLaw, SeatRow};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;

/// A row as the one-chat read sees it: the seat's and the key lane's reads, and whether a founding row states a room of two.
pub trait OneChatRow: SeatRow + KeyEndRow {
    /// The HOST'S BRIDGE, not the Constitution's reading: whether the host's own record says a room founded before `cohort_subkind: pair` existed is a room of
    /// two. It is asked only where the founding row states no `cohort_subkind` at all; a founding row that states `pair` is a room of two and one that
    /// states another value is not, whatever the host says. **Required, with no default**: an adapter that cannot say it must not read as "not of two".
    /// Read on a founding row only.
    fn pair_before(&self) -> bool;
}

/// What the host supplies: in a private room the voice of each person (no row says which voice is whose).
#[derive(Clone, Debug)]
pub struct Facts<I: Ord, K: Ord> {
    voices: BTreeMap<(I, K), K>,
}

impl<I: Ord, K: Ord> Facts<I, K> {
    /// No voice given.
    pub fn new() -> Self {
        Facts { voices: BTreeMap::new() }
    }
    /// The voice (its first room key, the name its roster carries) of `person` in private room `room`.
    pub fn voice(&mut self, room: I, person: K, voice: K) -> &mut Self {
        self.voices.insert((room, person), voice);
        self
    }
}

impl<I: Ord, K: Ord> Default for Facts<I, K> {
    fn default() -> Self {
        Self::new()
    }
}

/// What an unread room lacks.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[non_exhaustive]
pub enum Missing<I, K> {
    /// Two or more founding rows declare the one room: the rivals, never picked between.
    Rivals(Vec<I>),
    /// The founding row is held and not concluded.
    Founding(I),
    /// A private room: the voice of this person in it is not given.
    Voice {
        /// The room.
        room: I,
        /// The person whose voice is not given.
        person: K,
    },
    /// The founding row states no date: it cannot be ordered.
    Date(I),
    /// A key on the room's roster whose person cannot be told (it is on no roster, on the pair's and another's, or in a private room it is not a voice the
    /// host stated as the pair's): possibly a third person, so the room is open and never the chat.
    Person {
        /// The room.
        room: I,
        /// The key.
        key: K,
    },
}

/// Whether a founding row is a room of two: it states `pair`; or it states no `cohort_subkind` and the host's bridge says so.
fn is_two<R: OneChatRow>(r: &R) -> bool {
    match r.cohort_subkind().map(|w| w.as_ref()) {
        Some("pair") => true,
        None => r.pair_before(),
        Some(_) => false,
    }
}

/// The answer.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct OneChat<I, K> {
    /// The chat: the full room of two founded last, then by the greatest id. `None` where there is none.
    pub chat: Option<I>,
    /// Every room of two both are or were seated in, by id.
    pub rooms: Vec<I>,
    /// The rooms of two only one of them is in now, lowest id first.
    pub half: Vec<I>,
    /// The held rooms of two that can still displace the choice and cannot be read yet, by id. **While a room is in `open`, a host founds no new room for the pair and
    /// accepts no invitation into one**: a new room is founded last and would be the chat for good, so a proof that is only slow would leave a lasting duplicate. It may
    /// write to `chat` meanwhile if there is one.
    pub open: Vec<I>,
    /// Every room of two that cannot be read yet, by id, with what each lacks.
    pub unread: Vec<(I, Vec<Missing<I, K>>)>,
    /// The rooms of two both are in in which a third person is seated now, by id, with the keys of the third persons: no candidate (what is written to the one
    /// must never be read by another). They stay in `rooms`.
    pub third: Vec<(I, Vec<K>)>,
}

enum Seated<I, K> {
    Yes,
    No,
    Unread(Missing<I, K>),
}

/// Which of the rooms of two of persons `a` and `b` is their chat. See the module.
pub fn chat<R: OneChatRow, S: CutSpec<R>>(
    c: &Concluded<'_, R>,
    law: &SeatLaw,
    spec: &S,
    a: &R::Key,
    b: &R::Key,
    facts: &Facts<R::Id, R::Key>,
) -> OneChat<R::Id, R::Key> {
    // the founding rows of two, by the room they declare
    let mut by_room: BTreeMap<R::Id, Vec<usize>> = BTreeMap::new();
    for i in 0..c.g.len() {
        let r = c.g.row(i);
        if r.seat_kind() == SeatKind::Offer && seat::founding(r) && is_two(r) {
            by_room.entry(r.group_id().cloned().unwrap_or_else(|| r.id().clone())).or_default().push(i);
        }
    }
    let mut out = OneChat {
        chat: None,
        rooms: Vec::new(),
        half: Vec::new(),
        open: Vec::new(),
        unread: Vec::new(),
        third: Vec::new(),
    };
    if by_room.is_empty() {
        return out;
    }
    // the persons each key is on the roster of (the self rosters, and a voice's): one map for every room
    let held: Vec<&R> = c.cs().iter().map(|&i| c.g.row(i)).collect();
    let by_key = seat::rosters_by_key(&held, law, spec, &|_, _, _| true).0;
    let persons = |k: &R::Key| -> BTreeSet<R::Key> {
        by_key.get(k).map(|v| v.iter().map(|g| g.signer().clone()).collect()).unwrap_or_default()
    };
    // the same with no end read, as `seat::person_keys_ever`: whose key it ever was, for `rooms` only
    let unended: Vec<&R> =
        held.iter().copied().filter(|r| !matches!(r.seat_kind(), SeatKind::Unseat | SeatKind::Withdraw)).collect();
    let ever_by_key = seat::rosters_by_key(&unended, law, spec, &|_, _, _| true).0;
    let ever_of = |k: &R::Key, n: &R::Key| -> bool {
        k == n || ever_by_key.get(k).is_some_and(|v| v.iter().any(|g| g.signer() == n))
    };
    let name_of = |room: &R::Id, p: &R::Key, private: bool| -> Option<R::Key> {
        if private {
            facts.voices.get(&(room.clone(), p.clone())).cloned()
        } else {
            Some(p.clone())
        }
    };
    let mut cands: Vec<((i64, R::Id), R::Id)> = Vec::new();
    // unread rooms with their order key (None: cannot be ordered, so can always displace)
    let mut unread: Vec<(R::Id, Vec<Missing<R::Id, R::Key>>, Option<(i64, R::Id)>)> = Vec::new();
    for (declared, qs) in &by_room {
        if qs.len() > 1 {
            let mut ids: Vec<R::Id> = qs.iter().map(|&i| c.g.row(i).id().clone()).collect();
            ids.sort_unstable();
            unread.push((declared.clone(), alloc::vec![Missing::Rivals(ids)], None));
            continue;
        }
        let i = qs[0];
        let q = c.g.row(i);
        let room = q.id().clone();
        let key = q.asserted().map(|d| (d, room.clone()));
        if !c.concluded(i) {
            unread.push((room.clone(), alloc::vec![Missing::Founding(room)], key));
            continue;
        }
        let obj = Obj::Row(room.clone());
        let roster = seat::live_roster(c, law, spec, &obj);
        let private = q.private_room();
        let seated = |p: &R::Key| -> Seated<R::Id, R::Key> {
            match name_of(&room, p, private) {
                None => Seated::Unread(Missing::Voice { room: room.clone(), person: p.clone() }),
                Some(n) => {
                    if roster.iter().any(|k| persons(k).contains(&n)) {
                        Seated::Yes
                    } else {
                        Seated::No
                    }
                }
            }
        };
        let ever = |p: &R::Key| -> Seated<R::Id, R::Key> {
            match name_of(&room, p, private) {
                None => Seated::Unread(Missing::Voice { room: room.clone(), person: p.clone() }),
                Some(n) => {
                    let hit = held.iter().any(|r| {
                        r.seat_kind() == SeatKind::Offer
                            && r.obj() == Some(obj.clone())
                            && r.scope().is_some_and(|w| w.as_ref() == "member")
                            && r.to().iter().any(|k| ever_of(k, &n))
                    });
                    if hit {
                        Seated::Yes
                    } else {
                        Seated::No
                    }
                }
            }
        };
        let (sa, sb) = (seated(a), seated(b));
        let mut miss: Vec<Missing<R::Id, R::Key>> = Vec::new();
        for s in [&sa, &sb] {
            if let Seated::Unread(m) = s {
                miss.push(m.clone());
            }
        }
        if !miss.is_empty() {
            // an unread voice: the room is open only where the other person is not known to be out of it
            if !matches!(sa, Seated::No) && !matches!(sb, Seated::No) {
                miss.sort();
                unread.push((room, miss, key));
            }
            continue;
        }
        if matches!((ever(a), ever(b)), (Seated::Yes, Seated::Yes)) {
            out.rooms.push(room.clone());
        }
        // TwoRoom's `Full`: no third person is seated. A key whose person cannot be told counts as possibly a third.
        let both = matches!((&sa, &sb), (Seated::Yes, Seated::Yes));
        let mut definite: Vec<R::Key> = Vec::new();
        let mut unsure: Vec<R::Key> = Vec::new();
        if both {
            let mine: BTreeSet<R::Key> = [a, b].iter().filter_map(|p| name_of(&room, p, private)).collect();
            for k in roster.iter() {
                let ps = persons(k);
                if private {
                    if !ps.is_empty() && !ps.is_disjoint(&mine) && ps.is_subset(&mine) {
                        continue;
                    }
                    unsure.push(k.clone());
                } else if !ps.is_empty() && ps.iter().all(|p| p == a || p == b) {
                    continue;
                } else if !ps.is_empty() && ps.iter().all(|p| p != a && p != b) {
                    definite.push(k.clone());
                } else {
                    unsure.push(k.clone());
                }
            }
        }
        if !definite.is_empty() {
            out.third.push((room, definite));
            continue;
        }
        if !unsure.is_empty() {
            let miss = unsure.into_iter().map(|key| Missing::Person { room: room.clone(), key }).collect();
            unread.push((room, miss, key));
            continue;
        }
        match (sa, sb) {
            (Seated::Yes, Seated::Yes) => match key {
                Some(k) => cands.push((k, room)),
                None => unread.push((room.clone(), alloc::vec![Missing::Date(room)], None)),
            },
            (Seated::Yes, _) | (_, Seated::Yes) => out.half.push(room),
            _ => {}
        }
    }
    cands.sort();
    let pick = cands.last().cloned();
    let ck = pick.as_ref().map(|p| p.0.clone());
    out.chat = pick.map(|p| p.1);
    unread.sort_by(|x, y| x.0.cmp(&y.0));
    for (room, _, k) in &unread {
        let displaces = match (&ck, k) {
            (None, _) | (_, None) => true,
            (Some(ck), Some(k)) => k > ck,
        };
        if displaces {
            out.open.push(room.clone());
        }
    }
    out.unread = unread.into_iter().map(|(r, m, _)| (r, m)).collect();
    out.rooms.sort_unstable();
    out.rooms.dedup();
    out.half.sort_unstable();
    out
}
