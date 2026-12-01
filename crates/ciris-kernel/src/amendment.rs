//! An agent's identity amendments and the profile chain they derive (CC 3.1.5, CC 2.7.11, CC 4.3): which of the
//! agent's `identity_amendment:v1` rows count, why each other one does not, and the ordered digests of the chain.
//!
//! The text, at the Constitution's pin 13e13bf: part_3 line 503 (the `identity_amendment` row, its chain and its
//! admission), part_3 line 777 (`deferral:response:{outcome}`), part_4 line 372 (CC 4.3, Admission), part_4 line
//! 370 (an approval of an identity amendment "is not handed on: it is signed by the conferrer or by the person
//! holding the unscoped seat"), part_2 lines 2020 to 2022 (CC 2.7.11, Profile and The base link); the claims
//! CLM-identity-amendment-row, CLM-admission-profile and CLM-deferral-rows.
//!
//! [`profile`] reads it so, with the Constitution's rulings of 2026-12-01 on the fourteen points the lane raised
//! (ADOPTING.md, "An agent's identity amendments"):
//!
//! 1. **The rows read** are the [`Kind::Amendment`] rows whose subject is the agent's identity key, and the
//!    [`Kind::Response`] rows they cite ([`AmendmentRow::authorized_by`], the wire's `refs.also` cites). Who signs an
//!    amendment (the agent's occurrence key), and an amendment missing `amendment_digest` or `authorized_by`, are the
//!    door's (a schema fault); here a missing one fails closed.
//! 2. **The checks, in the text's order; the first that fails gives the reason** (ruled 2026-12-01):
//!    1. the cited response is held, else [`Answer::Waits`] with it (none cited: [`Why::Unauthorized`]);
//!    2. it is an approved response ([`AmendmentRow::approved`]) about this agent, else [`Why::Unauthorized`] (a
//!       cited row that is no such response included);
//!    3. its attester's seat at the head it names ([`AmendmentRow::head`], `refs.head`; no instant is read), by the
//!       caller's [`Seated`] (the seat lane's [`crate::seat::Seats::deferral_seat`] over the head's past,
//!       [`crate::seat::deferral_seat_at`]): a head not held waits on it; only [`DeferralSeat::Conferrer`] and
//!       [`DeferralSeat::Unscoped`] approve. An agent handed the answering ([`DeferralSeat::Handed`]), a domain seat
//!       ([`DeferralSeat::Domain`]), a response naming no head or one whose attester is unseated, and one whose seat
//!       row names a licensing authority the attester holds no licence from ([`AmendmentRow::unlicensed`]; never
//!       read for the conferrer, who answers under no seat row) are each [`Why::Unauthorized`] on the amendment. The
//!       response keeps its own `deferral_response_unseated` or `deferral_response_unlicensed` on its own row: two
//!       rows, two reasons. This module answers for the amendments only;
//!    4. the digest: the amendment's `amendment_digest` equals the response's, else [`Why::DigestMismatch`] (a
//!       response carrying none equals no digest).
//!
//!    Each is a reason on the held row, never a refusal of it.
//! 3. **The chain** over the authorised links: one base (no [`AmendmentRow::prev`]), then, link by link, the one
//!    authorised link naming the last. Two or more authorised links naming one predecessor are each
//!    [`Why::Contested`] (`profile_contested`) and the chain stops before them. Two or more bases are each
//!    [`Why::Contested`]: the chain is empty and the agent runs its shipped template alone (not an empty chain's
//!    digest, and not `profile_unanchored`; ruled 2026-12-01). No base: every authorised link is [`Why::Unanchored`]
//!    (`profile_unanchored`), no amendment counts and the shipped template alone runs.
//! 4. **A link off the chain.** An authorised link whose predecessor is not held waits on it ([`Answer::Waits`]). One
//!    whose predecessor is held and not counted, or beyond a fork, is [`Answer::Detached`]: not counted, with no
//!    reason (the text names no token; ruled 2026-12-01).
//! 5. **Undecided**: while a waiting amendment could join the chain or fork it (its `prev` none, or a counted link
//!    other than the fork already contested), the profile is [`State::Undecided`] with the least row to fetch.
//!
//! **The expected digest** is SHA-256 over the deterministic encoding of `["CEG-profile/2", d0, ..., dn]`
//! ([`PROFILE_TAG`]), the links' digests in chain order. The crate does no cryptography and no encoding: it returns
//! [`Profile::digests`], `d0` first, and the caller hashes. With no base the agent runs its shipped template and
//! counts no amendment; the caller compares nothing derived here. The base link's digest is the shipped template's
//! manifest digest; whether it is ([`Profile::digests`]`[0]` against the template) is the caller's check at load
//! (`profile_digest_mismatch`), not this module's.
//!
//! No instant is read and no arrival order: the answer is a function of the rows given, the agent and the seats.
//!
//! The reference is `models/causal_kernel/amendment.py`, checked by `check_amendment.py` over every history to a
//! bound. `tests/amendment.rs` replays its case table (`tests/fixtures/amendment.json`) and its histories
//! (`amendment_worlds.json`) through this module.

use crate::seat::DeferralSeat;
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;
use core::fmt::Debug;

/// The first element of the encoded list the expected profile digest is the SHA-256 of (CC 2.7.11):
/// `["CEG-profile/2", d0, ..., dn]`.
pub const PROFILE_TAG: &str = "CEG-profile/2";

/// What a row is to an agent's profile.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// An `identity_amendment:v1` row.
    Amendment,
    /// A `deferral:response:{outcome}:v1` row.
    Response,
    /// Any other row. It is not read.
    Other,
}

/// A row as this module reads it. The caller has verified and decoded it.
pub trait AmendmentRow {
    /// The row's digest.
    type Id: Ord + Clone + Debug;
    /// A key id.
    type Key: Ord + Clone + Debug;
    /// An `amendment_digest` (a `hash-digest`), compared by equality only.
    type Digest: Eq + Clone + Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// What the row is.
    fn kind(&self) -> Kind;
    /// The key that signed it: on a response, its attester.
    fn signer(&self) -> &Self::Key;
    /// On an amendment: the agent's identity key it is about. On a response: the deferring party.
    fn subject(&self) -> Option<&Self::Key>;
    /// `amendment_digest`: on an amendment (required), the digest of the applied amendment; on a response, the
    /// digest it approves, where it carries one. `None` where the row carries none.
    fn digest(&self) -> Option<&Self::Digest> {
        None
    }
    /// On an amendment: the response it cites (`authorized_by`, named in `refs.also`). `None` where it names none.
    fn authorized_by(&self) -> Option<&Self::Id> {
        None
    }
    /// On an amendment: the link it follows (`refs.prev`). `None` on the base link.
    fn prev(&self) -> Option<&Self::Id> {
        None
    }
    /// On a response: its outcome is `approved` (`deferral:response:approved:v1`). `false` where the caller does not
    /// say: a rejection.
    fn approved(&self) -> bool {
        false
    }
    /// On a response: the head it names (`refs.head`), at which its attester's seat is read. `None` where it names
    /// none.
    fn head(&self) -> Option<&Self::Id> {
        None
    }
    /// On a response: the domain the request it answers names, lowercased (CC 4.3, Domains). `None`: none.
    fn domain(&self) -> Option<&str> {
        None
    }
    /// On a response: the seat ROW its attester answers under names a licensing authority (CC 4.3, Licensure; a domain
    /// seat's, or the unscoped seat's where its row names one), and the attester holds no live licence from it at the
    /// head it names (the caller's reading of [`crate::trust_rows::read_licence`]). Not read for the conferrer, who
    /// answers under no seat row (ruled 2026-12-01). `false` where the caller does not say.
    fn unlicensed(&self) -> bool {
        false
    }
}

/// The caller's seat reading: who `attester` is over the agent's deferrals at the held row `head`, for a request
/// naming `domain`; `Err(x)` where the reading waits on row `x` (the head not held). The seat lane's
/// [`crate::seat::deferral_seat_at`] answers it: `|h, k, d| deferral_seat_at(&c, &law, &spec, h, agent, k,
/// d).ok_or_else(|| h.clone())`.
pub trait Seated<I, K> {
    /// The attester's seat at the head.
    fn seat(&self, head: &I, attester: &K, domain: Option<&str>) -> Result<DeferralSeat, I>;
}

impl<I, K, F: Fn(&I, &K, Option<&str>) -> Result<DeferralSeat, I>> Seated<I, K> for F {
    fn seat(&self, head: &I, attester: &K, domain: Option<&str>) -> Result<DeferralSeat, I> {
        self(head, attester, domain)
    }
}

/// Why an amendment does not count: the text's reason on the held row. [`Why::as_str`] is its token.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why {
    /// `identity_amendment_unauthorized`: no response cited; a cited row that is not an approved response about this
    /// agent; or a response whose attester, at the head it names, is not the conferrer and not the person in the
    /// unscoped seat, names no head, holds no seat (the response's own `deferral_response_unseated`), or lacks a
    /// licence its seat row requires (`deferral_response_unlicensed`). Those two stay the response's own reasons, on
    /// its own row: two rows, two reasons (ruled 2026-12-01).
    Unauthorized,
    /// `amendment_digest_mismatch`: the amendment's digest is not the one the response approves (a response carrying
    /// none equals no digest). Read last: an amendment unauthorised is that first.
    DigestMismatch,
    /// `profile_contested`: another authorised link names the same predecessor (or is a second base).
    Contested,
    /// `profile_unanchored`: no base link is authorised.
    Unanchored,
}

impl Why {
    /// The reason's token in the text, the reference and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            Why::Unauthorized => "identity_amendment_unauthorized",
            Why::DigestMismatch => "amendment_digest_mismatch",
            Why::Contested => "profile_contested",
            Why::Unanchored => "profile_unanchored",
        }
    }
}

/// One amendment of the agent.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Answer<I> {
    /// A link of the chain.
    Counted,
    /// It does not count, for this reason.
    Refused(Why),
    /// It waits on this row: the response it cites, the head that response names, or its predecessor.
    Waits(I),
    /// Authorised, but off the chain: its predecessor is not counted, or it lies beyond a fork.
    Detached,
}

impl<I> Answer<I> {
    /// The answer's name in the reference and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            Answer::Counted => "counted",
            Answer::Refused(_) => "refused",
            Answer::Waits(_) => "waits",
            Answer::Detached => "detached",
        }
    }
}

/// The profile's state.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum State<I> {
    /// A base link is counted; the chain runs to its end.
    Anchored,
    /// No base link is authorised: no amendment counts, the shipped template alone runs.
    Unanchored,
    /// The chain stops before two links naming one predecessor: it loads only to the fork. With two bases the chain
    /// is empty and the agent runs its shipped template alone (not an empty chain's digest, and not unanchored).
    Contested,
    /// A waiting amendment could join the chain or fork it: fetch this row and ask again.
    Undecided(I),
}

impl<I> State<I> {
    /// The state's name in the reference and the fixture.
    pub fn as_str(&self) -> &'static str {
        match self {
            State::Anchored => "anchored",
            State::Unanchored => "unanchored",
            State::Contested => "contested",
            State::Undecided(_) => "undecided",
        }
    }
}

/// An agent's profile, as its rows derive it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Profile<I, D> {
    /// Every amendment of the agent among the rows, by id.
    pub rows: BTreeMap<I, Answer<I>>,
    /// The counted links, base first.
    pub chain: Vec<I>,
    /// Their digests, `d0` first: the caller hashes the deterministic encoding of `[`[`PROFILE_TAG`]`, d0, ..., dn]`.
    pub digests: Vec<D>,
    /// The profile's state.
    pub state: State<I>,
}

// one amendment, before the chain: Ok(()) authorised, or its answer
fn admit<R: AmendmentRow, S: Seated<R::Id, R::Key>>(
    a: &R,
    by: &BTreeMap<&R::Id, &R>,
    agent: &R::Key,
    seats: &S,
) -> Result<(), Answer<R::Id>> {
    let no = |w| Err(Answer::Refused(w));
    // 1. the cited response held (a missing citation is a schema fault: fail closed)
    let Some(rid) = a.authorized_by() else { return no(Why::Unauthorized) };
    let Some(&r) = by.get(rid) else { return Err(Answer::Waits(rid.clone())) };
    // 2. an approved response about this agent
    if r.kind() != Kind::Response || !r.approved() || r.subject() != Some(agent) {
        return no(Why::Unauthorized);
    }
    // 3. its attester's seat at the head it names: the conferrer, or the person in the unscoped seat, licensed where
    // its seat row names a licensing authority (the conferrer answers under no seat row: never unlicensed). A response
    // not admitted keeps its own reason on its own row; on the amendment it is unauthorised (ruled 2026-12-01)
    let Some(head) = r.head() else { return no(Why::Unauthorized) };
    let seat = seats.seat(head, r.signer(), r.domain()).map_err(Answer::Waits)?;
    let unlicensed = seat != DeferralSeat::Conferrer && r.unlicensed();
    if !seat.approves() || unlicensed {
        return no(Why::Unauthorized);
    }
    // 4. the digest it approves
    if !matches!((a.digest(), r.digest()), (Some(x), Some(y)) if x == y) {
        return no(Why::DigestMismatch);
    }
    Ok(())
}

/// The profile `agent`'s amendments derive over `rows`: the rows the caller holds that bear on it (the agent's
/// `identity_amendment` rows, the `deferral:response` rows they cite, and any other). `seats` is the caller's seat
/// reading at a response's head ([`Seated`]). See the module's points 1 to 5.
pub fn profile<R: AmendmentRow, S: Seated<R::Id, R::Key>>(
    rows: &[&R],
    agent: &R::Key,
    seats: &S,
) -> Profile<R::Id, R::Digest> {
    let mut by: BTreeMap<&R::Id, &R> = BTreeMap::new();
    for &r in rows {
        by.entry(r.id()).or_insert(r);
    }
    // the agent's amendments, by id
    let mine: BTreeMap<&R::Id, &R> = by
        .iter()
        .filter(|(_, r)| r.kind() == Kind::Amendment && r.subject() == Some(agent))
        .map(|(i, r)| (*i, *r))
        .collect();
    let mut out: BTreeMap<R::Id, Answer<R::Id>> = BTreeMap::new();
    // the authorised links by the predecessor they name (None: a base), each list in id order
    let mut kids: BTreeMap<Option<&R::Id>, Vec<&R::Id>> = BTreeMap::new();
    for (&i, &a) in &mine {
        match admit(a, &by, agent, seats) {
            Ok(()) => match a.prev() {
                // a link whose predecessor is not held waits on it (ruled 2026-12-01)
                Some(p) if !by.contains_key(p) => {
                    out.insert(i.clone(), Answer::Waits(p.clone()));
                }
                p => kids.entry(p).or_default().push(i),
            },
            Err(x) => {
                out.insert(i.clone(), x);
            }
        }
    }
    // the chain: one base, then the one link naming the last; `fork` is where two or more name one predecessor
    // (Some(None): two bases)
    let mut chain: Vec<&R::Id> = Vec::new();
    let mut fork: Option<Option<&R::Id>> = None;
    let bases = kids.get(&None).map(Vec::as_slice).unwrap_or_default();
    let mut state = State::Anchored;
    if bases.is_empty() {
        state = State::Unanchored;
    } else if bases.len() > 1 {
        state = State::Contested;
        fork = Some(None);
    } else {
        chain.push(bases[0]);
        loop {
            let last = chain[chain.len() - 1];
            let next = kids.get(&Some(last)).map(Vec::as_slice).unwrap_or_default();
            if next.len() > 1 {
                state = State::Contested;
                fork = Some(Some(last));
                break;
            }
            let Some(&n) = next.first() else { break };
            if chain.contains(&n) {
                break; // a cycle of predecessors: the chain stops (unreachable from a base, kept total)
            }
            chain.push(n);
        }
    }
    let on: BTreeSet<&R::Id> = chain.iter().copied().collect();
    for (p, ks) in &kids {
        for &k in ks {
            let a = if on.contains(k) {
                Answer::Counted
            } else if state == State::Unanchored {
                Answer::Refused(Why::Unanchored)
            } else if fork == Some(*p) {
                Answer::Refused(Why::Contested)
            } else {
                Answer::Detached
            };
            out.insert(k.clone(), a);
        }
    }
    // a waiting amendment that could join the chain or fork it leaves the profile undecided
    let need = mine
        .values()
        .filter_map(|a| match out.get(a.id()) {
            Some(Answer::Waits(w)) => Some((a.prev(), w)),
            _ => None,
        })
        .filter(|(p, _)| match p {
            None => fork != Some(None),
            Some(p) => on.contains(p) && fork != Some(Some(*p)),
        })
        .map(|(_, w)| w)
        .min();
    if let Some(w) = need {
        state = State::Undecided(w.clone());
    }
    let digests = chain.iter().filter_map(|i| mine.get(i).and_then(|a| a.digest()).cloned()).collect();
    Profile { rows: out, chain: chain.into_iter().cloned().collect(), digests, state }
}
