//! One row that needs two standings: a root grant and an owner binding (CC 3.1.2.1; `models/tla/CONFERRAL_END.md`
//! section J, its reading `acc`).
//!
//! A node that is its owner's by an owner binding and holds a duty by a root grant signs an act. The act names
//! the bundle version in force (its head) and the owner's acceptance of the grant it stands on. The acceptance
//! cites the owner binding it is made under (N7, CC Part 3: `refs.also.cites`, exactly one row, live; checked by
//! [`owner_of`]). A re-binding names the binding before it and ends it, and the new owner's acts need a new
//! acceptance.
//!
//! [`answers`] follows those names and judges each act twice with [`conferral::answers`]: once under the grant
//! (the bundle versions as heads, the grant's end as the end) and once under the binding its acceptance stands on
//! (the binding as the only head, a re-binding of it as the end). It joins the two bit by bit: the act
//! **counts** for the binding's owner when it counts under both, and is **in force** when it is in force under
//! both. An act that names a binding row itself, or the bundle alone, stands on no acceptance and counts for
//! nobody. Where the node has two live owners (a binding to another owner held, neither re-binding the other,
//! and that one not re-bound in the act's past) it has none, and the act counts for nobody.
//!
//! The past is the caller's ([`Past`]), read as the rows name it. An act that names the first owner's
//! acceptance and reaches a re-binding through another row it names (its signer's previous act) has that end in
//! its past, and does not count under the binding the re-binding ended (E4).
//!
//! The reference is `chain_answers` in `models/causal_kernel/check_conferral_two.py`; `tests/conferral_two.rs`
//! replays its case table (`tests/fixtures/conferral_two.json`) through this module. Cases only: no run of
//! every state compares the crate with the reference, and no proof covers it.
//!
//! A deputy's act ([`StandingRow::via`]) stands on its deputy edge, the node's own act that names the owner's
//! acceptance; it names none itself. It is judged in both records with its edges, by conferral's own deputy
//! walk (E6: depth, sub-delegation, upstream): it counts for the binding's owner where it and its edges count
//! under the grant and under the binding, and is in force likewise, so a re-binding reaches it as it reaches
//! the edge, and under the binding only its owner receipts. Two owners is none for the edge and every act under it.
//!
//! An act standing directly on an acceptance (a root edge, the node's own act) counts only where its signer is
//! the grant's grantee ([`Role::Grantee`]): a deputy that names the acceptance itself stands on nothing
//! ([`Nobody::NotTheGrantee`]). The binding names no node, so the grant's grantee is the node read here.
//!
//! The seat lane reads a root grant's acceptance through [`owner_of`] ([`crate::seat::root_reading`]): the one reading.
//!
//! Not read here: a receipt by a co-holder of the binding (only the binding's owner receipts under it). The
//! caller presents the rows of one node under one grant.

use crate::conferral::{self, ConferralRow, Judged, Past, Refused, Role, Who};
use alloc::collections::{BTreeMap, BTreeSet};
use alloc::vec::Vec;
use core::fmt::Debug;

/// What a row is to the grant and the bindings.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// A version of the bundle the grant is counted under: a head of the grant.
    Bundle,
    /// An owner binding. One that re-binds the node names the binding before it ([`StandingRow::on`]) and ends
    /// it.
    Binding,
    /// An owner's acceptance of the grant, naming the binding it is made under ([`StandingRow::on`]).
    Acceptance,
    /// An act under the grant, naming its bundle version ([`StandingRow::head`]) and the acceptance it stands
    /// on ([`StandingRow::on`]).
    Act,
    /// The end of the grant, naming its bundle version ([`StandingRow::head`]).
    GrantEnd,
    /// A clean acknowledgement of one act ([`StandingRow::on`]): the conferrer's side keeps it under the grant,
    /// the binding's owner keeps it under the binding.
    Receipt,
    /// A removal of a key.
    Removal,
    /// Any other row. It is not read, and it may still carry the past.
    Other,
}

/// The group an owner binding names in `on_behalf_of` (CC 3.4, "A key held for an organisation"), with the kind the kernel's own
/// reading gives its founding record ([`crate::seat::kind_of`]).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum OnBehalf<'a, I> {
    /// No group named: the binding is a personal steward's.
    None,
    /// The named group is held and is an affiliation: the binding binds the steward. The affiliation answers alongside once its
    /// count is met, and until then the binding binds the steward alone; for who owns the key the steward answers in both cases,
    /// and the count never makes that answer wait.
    Affiliation,
    /// The named group is held and is no affiliation: the binding is admitted and concludes nothing
    /// ([`NOT_AN_AFFILIATION`]); it is no owner-binding for any reading.
    NotAffiliation,
    /// The named group's founding record is not held: the reading waits on it.
    NotHeld(&'a I),
}

/// The host passes `seat::kind_of`'s answer for the named group (see [`StandingRow::on_behalf`]), never its own judgment; [`crate::seat::root_reading`]
/// and the seat lane's owner reads compute it themselves from the rows they hold.
///
/// `owner_binding_not_an_affiliation`: the detail beside a verdict that rests on a binding naming a group that is no affiliation.
/// The verdict's own token is [`Nobody::AcceptanceOtherBinding`].
pub const NOT_AN_AFFILIATION: &str = "owner_binding_not_an_affiliation";

/// A row as this module reads it. The caller has verified and decoded it.
pub trait StandingRow {
    /// The row's digest.
    type Id: Ord + Clone + Debug;
    /// A key id.
    type Key: Ord + Clone + Debug;
    /// The row's own digest.
    fn id(&self) -> &Self::Id;
    /// What the row is.
    fn kind(&self) -> Kind;
    /// The key that signed it.
    fn signer(&self) -> &Self::Key;
    /// The bundle version an act or the grant's end names. `None` on any other row.
    fn head(&self) -> Option<&Self::Id>;
    /// The one row this row is made on: for an act, the row it stands on (an acceptance, if it is to count);
    /// for an acceptance, the owner binding it cites (N7, CC Part 3 "The owner's acceptance": `refs.also.cites`,
    /// checked by [`owner_of`]); for a binding, the binding it re-binds; for a receipt, the act.
    fn on(&self) -> Option<&Self::Id>;
    /// On an acceptance: every row its `refs.also.cites` names, where the caller presents them; exactly one may stand
    /// (two is refused, [`Nobody::AcceptanceOtherBinding`]). Default `None`: the acceptance cites [`StandingRow::on`] alone.
    fn cites(&self) -> Option<&[Self::Id]> {
        None
    }
    /// On a binding: the key it binds (the node), its CWT `sub`. A cited binding that names none, or a key that is not
    /// the grant's grantee, stands for nothing (r99 A4). Default `None`.
    fn node(&self) -> Option<&Self::Key> {
        None
    }
    /// On a binding: the owner it binds the node to.
    fn owner(&self) -> Option<&Self::Key> {
        None
    }
    /// The key a removal removes.
    fn target(&self) -> Option<&Self::Key> {
        None
    }
    /// On the grant's end by a count: it lifts the receipts of single co-holders and of the receipter.
    fn lifts(&self) -> bool {
        false
    }
    /// On a deputy's act: the deputy edge it stands on, itself an act (the node's own, which names the owner's
    /// acceptance, or a deputy's onward edge). A deputy's act names no acceptance: it stands where the root of
    /// its edges stands. Default `None`: the node's own act.
    fn via(&self) -> Option<&Self::Id> {
        None
    }
    /// On a binding: the group it names in `on_behalf_of`, with its kind from the kernel's own reading of that group's founding
    /// record ([`crate::seat::kind_of`]: `Some(Affiliation)` is [`OnBehalf::Affiliation`], another kind is
    /// [`OnBehalf::NotAffiliation`], `None` is [`OnBehalf::NotHeld`]). Default [`OnBehalf::None`]: a personal steward's binding.
    fn on_behalf(&self) -> OnBehalf<'_, Self::Id> {
        OnBehalf::None
    }
    /// On a binding: the key it binds has cosigned it (the owned key's own signature, beside the owner's). A binding presented as a row
    /// with this false is held and no binding in force: an acceptance citing it is [`Nobody::AcceptanceOtherBinding`], it is never a
    /// live owner or a rival, it re-binds nothing, and nothing waits on it. A host STATES it for every row it presents (no default, since 0.20.0: an unset
    /// fact read as "the node signed"; the reference is `check_conferral_two.half_of`). A row that is no binding is not asked.
    fn cosigned_by_key(&self) -> bool;
    /// On a deputy edge: the deputy may deputize onward ([`conferral::ConferralRow::sub_delegation`]).
    fn sub_delegation(&self) -> bool {
        false
    }
}

/// Why an act stands on no acceptance and counts for nobody.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Nobody {
    /// It names the bundle alone.
    NoAcceptance,
    /// It names a binding row itself.
    NamesBinding,
    /// The row it names is neither an acceptance nor a binding.
    NotAnAcceptance,
    /// `acceptance_by_grantee` (CC 3.1.2.1: "The pipeline's own key MUST NOT sign the acceptance"): the acceptance is signed
    /// by the grantee's own key ([`Role::Grantee`]). It is named first, before [`Nobody::AcceptanceOtherBinding`]: a
    /// grantee's key is no owner of itself, and the reading says so by name.
    AcceptanceByGrantee,
    /// `acceptance_other_binding` (N7, the text's refusal; P3:155): the acceptance it names cites no owner-binding, or
    /// cites two, or the row it cites is no binding, or the binding is ended (a re-binding of it in the acceptance's
    /// past: it does not follow the owner's newer binding). A cited binding not held is no refusal: the act waits
    /// naming it ([`Answer::Undecided`]). Until 0.9.0 this also named the next two.
    AcceptanceOtherBinding,
    /// `owner_binding_other_key` (P3:153): the owner-binding the acceptance rests on names no key, or another key than
    /// the grantee's (r99 A4: one naming none is refused, not passed).
    OwnerBindingOtherKey,
    /// `acceptance_not_by_owner` (P3:149): the acceptance's signer is not the owner the cited binding names.
    AcceptanceNotByOwner,
    /// An act standing directly on an acceptance (a root edge) signed by a key that is not the grant's grantee
    /// ([`Role::Grantee`] under the grant's `role`): a deputy that names the acceptance itself.
    NotTheGrantee,
    /// The deputy edge it names (`via`) is a held row that is no act.
    EdgeNotAnAct,
    /// Its chain of deputy edges is longer than the deputy depth allows, by more than one hop.
    TooDeep,
    /// The node has two live owners, so none (CC 3.2: "two owners is none"; `seat::Seats::one`): a binding
    /// of it to another owner is held, neither re-binds the other (one in the other's past without re-binding it
    /// is still live), and no re-binding of that one is in the act's past.
    TwoOwners,
}

impl Nobody {
    /// The reason's name in `models/causal_kernel/check_conferral_two.py` and the fixture.
    pub fn as_str(self) -> &'static str {
        match self {
            Nobody::NoAcceptance => "no_acceptance",
            Nobody::NamesBinding => "names_binding",
            Nobody::NotAnAcceptance => "not_an_acceptance",
            Nobody::AcceptanceByGrantee => "acceptance_by_grantee",
            Nobody::AcceptanceOtherBinding => "acceptance_other_binding",
            Nobody::OwnerBindingOtherKey => "owner_binding_other_key",
            Nobody::AcceptanceNotByOwner => "acceptance_not_by_owner",
            Nobody::NotTheGrantee => "not_the_grantee",
            Nobody::EdgeNotAnAct => "edge_not_an_act",
            Nobody::TooDeep => "too_deep",
            Nobody::TwoOwners => "two_owners",
        }
    }
}

/// An act that stands on an owner's acceptance: what the two records conclude.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Stands<I, K> {
    /// The binding its acceptance names: the stint it is judged under.
    pub binding: I,
    /// That binding's owner. The bits below are for this owner; for any other owner both are false.
    pub owner: K,
    /// It counts under the grant and under the binding.
    pub counted: bool,
    /// It is in force under the grant and under the binding.
    pub in_force: bool,
    /// What the grant's record concludes, with the rule that decides.
    pub grant: Judged,
    /// What the binding's record concludes, with the rule that decides.
    pub under: Judged,
}

/// The answer for one act.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Answer<I, K> {
    /// It stands on an owner's acceptance, and the rows decide it.
    Stands(Stands<I, K>),
    /// It stands on no acceptance: it counts for nobody and is in force for nobody.
    Nobody(Nobody),
    /// The rows cannot tell until this row is held: a row the act or its acceptance names, or one the
    /// caller's past needs.
    Undecided(I),
}

/// The answer for every act, by the act's id.
pub type Answers<I, K> = BTreeMap<I, Answer<I, K>>;

/// What [`answers`] returns: the answers, or why none is given.
pub type Outcome<I, K> = Result<Answers<I, K>, Refused<I>>;

// A row as one record reads it.
struct As<'a, R: StandingRow> {
    row: &'a R,
    kind: conferral::Kind,
    head: Option<&'a R::Id>,
}

impl<R: StandingRow> ConferralRow for As<'_, R> {
    type Id = R::Id;
    type Key = R::Key;
    fn id(&self) -> &R::Id {
        self.row.id()
    }
    fn kind(&self) -> conferral::Kind {
        self.kind
    }
    fn signer(&self) -> &R::Key {
        self.row.signer()
    }
    fn head(&self) -> Option<&R::Id> {
        self.head
    }
    fn of(&self) -> Option<&R::Id> {
        (self.kind == conferral::Kind::Receipt).then(|| self.row.on()).flatten()
    }
    fn target(&self) -> Option<&R::Key> {
        self.row.target()
    }
    fn lifts(&self) -> bool {
        self.kind == conferral::Kind::End && self.row.kind() == Kind::GrantEnd && self.row.lifts()
    }
    // a deputy's act and its edges, read by conferral's own deputy walk (E6) in both records
    fn via(&self) -> Option<&R::Id> {
        (self.kind == conferral::Kind::Act).then(|| self.row.via()).flatten()
    }
    fn sub_delegation(&self) -> bool {
        self.kind == conferral::Kind::Act && self.row.sub_delegation()
    }
}

/// [`conferral::answers`] where several ends of one standing are held (two counted withdrawals of a grant, two re-bindings of
/// one binding): each end is read on its own, the others as rows of no kind, and an act is ended where any one of them ends
/// it. A further end never lifts an earlier one. The rule named is the ending one, by the least end id; an act no end puts
/// out of force waits where any reading waits. `check_conferral_two.each_end`.
fn each_end<R: StandingRow, P: Past<R::Id>>(
    rows: &[As<'_, R>],
    standing: &conferral::Standing<'_, R::Id, R::Key>,
    past: &P,
) -> Result<conferral::Answers<R::Id>, Refused<R::Id>> {
    use conferral::{Answer as One, Rule};
    let mut ends: Vec<&R::Id> = rows.iter().filter(|r| r.kind == conferral::Kind::End).map(|r| r.row.id()).collect();
    ends.sort();
    if ends.len() < 2 {
        return conferral::answers(&rows.iter().collect::<Vec<_>>(), standing, past);
    }
    let mut out: conferral::Answers<R::Id> = BTreeMap::new();
    let ending = |r: Rule| matches!(r, Rule::NamesEnd | Rule::LaterHead | Rule::OneSay | Rule::Forward);
    for e in ends {
        let one: Vec<As<'_, R>> = rows
            .iter()
            .map(|r| {
                let other = r.kind == conferral::Kind::End && r.row.id() != e;
                As { row: r.row, kind: if other { conferral::Kind::Other } else { r.kind }, head: r.head }
            })
            .collect();
        for (x, a) in conferral::answers(&one.iter().collect::<Vec<_>>(), standing, past)? {
            let joined = match (out.remove(&x), a) {
                (None, a) => a,
                (Some(One::Judged(p)), One::Judged(q)) => {
                    let rank = |j: &Judged| (j.in_force, !ending(j.rule), j.counted);
                    let first = if rank(&q) < rank(&p) { q } else { p };
                    One::Judged(Judged { counted: p.counted && q.counted, in_force: p.in_force && q.in_force, ..first })
                }
                (Some(One::Judged(j)), u) | (Some(u), One::Judged(j)) => {
                    if j.in_force {
                        u
                    } else {
                        One::Judged(j)
                    }
                }
                (Some(u), _) => u,
            };
            out.insert(x, joined);
        }
    }
    Ok(out)
}

/// The validator of the owner binding acceptance `a` cites (N7, CC Part 3 "The owner's acceptance": an owner's
/// acceptance names the binding it is made under in `refs.also.cites`): signed by a key that is not the grantee's own
/// ([`Nobody::AcceptanceByGrantee`], named first), exactly one cited row ([`StandingRow::cites`],
/// else [`StandingRow::on`]) that is an owner binding ([`Nobody::AcceptanceOtherBinding`]), of the grant's grantee's key
/// ([`StandingRow::node`], [`Nobody::OwnerBindingOtherKey`]), whose owner signed `a` ([`Nobody::AcceptanceNotByOwner`]),
/// and live at `a` (no re-binding of it in `a`'s past, [`Nobody::AcceptanceOtherBinding`]). `Ok(Ok(b))`: the
/// binding; `Ok(Err(why))`: it stands for nothing; `Err(id)`: the row to fetch (a cited binding not held waits,
/// naming it: never "no grant", never a pass). `index`: the held rows by id; `rows`: the held rows, for the
/// re-bindings. A re-binding after `a` ends its stint under the binding record, and the acceptance does not follow
/// the owner's newer binding. The reference is `owner_of` in `models/causal_kernel/check_conferral_two.py`.
pub fn owner_of<'a, R: StandingRow, P: Past<R::Id>>(
    a: &R,
    index: &BTreeMap<&R::Id, &'a R>,
    rows: &[&'a R],
    past: &P,
    grant: &conferral::Standing<'_, R::Id, R::Key>,
) -> Result<Result<&'a R, Nobody>, R::Id> {
    // the grantee's own key signs no acceptance of its grant: named first (CC 3.1.2.1)
    if (grant.role)(a.signer()) == Role::Grantee {
        return Ok(Err(Nobody::AcceptanceByGrantee));
    }
    let one = a.on().map(core::slice::from_ref);
    let cites: &[R::Id] = a.cites().or(one).unwrap_or(&[]);
    let b = match cites {
        [] => return Ok(Err(Nobody::AcceptanceOtherBinding)),
        [b] => b,
        _ => return Ok(Err(Nobody::AcceptanceOtherBinding)),
    };
    let b = index.get(b).copied().ok_or_else(|| b.clone())?;
    if b.kind() != Kind::Binding {
        return Ok(Err(Nobody::AcceptanceOtherBinding));
    }
    // a binding the key has not cosigned is held and in force for nobody
    if !b.cosigned_by_key() {
        return Ok(Err(Nobody::AcceptanceOtherBinding));
    }
    // a binding naming a group: not held waits on it; held and no affiliation concludes nothing
    match b.on_behalf() {
        OnBehalf::NotHeld(g) => return Err(g.clone()),
        OnBehalf::NotAffiliation => return Ok(Err(Nobody::AcceptanceOtherBinding)),
        OnBehalf::None | OnBehalf::Affiliation => {}
    }
    // the binding names the key it binds (its CWT sub), and it is the grantee: one naming none is refused (r99 A4)
    if !b.node().is_some_and(|n| (grant.role)(n) == Role::Grantee) {
        return Ok(Err(Nobody::OwnerBindingOtherKey));
    }
    if b.owner() != Some(a.signer()) {
        return Ok(Err(Nobody::AcceptanceNotByOwner));
    }
    for e in rows.iter().filter(|e| e.kind() == Kind::Binding && e.on() == Some(b.id())) {
        if past.in_past(e.id(), a.id())? {
            return Ok(Err(Nobody::AcceptanceOtherBinding));
        }
    }
    Ok(Ok(b))
}

// where an act stands: its root edge (itself, for the node's own act) and the binding that edge's acceptance
// stands on (derived, [`owner_of`]), why it stands on none, or the row to fetch. `index`: the rows by id; `cap`:
// the deputy depth
fn stands_on<'a, R: StandingRow, P: Past<R::Id>>(
    x: &'a R,
    index: &BTreeMap<&R::Id, &'a R>,
    rows: &[&'a R],
    past: &P,
    cap: usize,
    grant: &conferral::Standing<'_, R::Id, R::Key>,
) -> Result<Result<(&'a R, &'a R), Nobody>, R::Id> {
    let held = |i: &R::Id| index.get(i).copied().ok_or_else(|| i.clone());
    let x = match root_edge(x, index, cap)? {
        Ok(x) => x,
        Err(why) => return Ok(Err(why)),
    };
    let Some(on) = x.on() else { return Ok(Err(Nobody::NoAcceptance)) };
    let a = held(on)?;
    match a.kind() {
        Kind::Acceptance => {}
        Kind::Binding => return Ok(Err(Nobody::NamesBinding)),
        _ => return Ok(Err(Nobody::NotAnAcceptance)),
    }
    // N7: the binding it cites, checked
    let b = match owner_of(a, index, rows, past, grant)? {
        Ok(b) => b,
        Err(why) => return Ok(Err(why)),
    };
    // a root edge (an act standing directly on an acceptance) is the grantee's own act: any other key's
    // root-shaped act stands on nothing
    if (grant.role)(x.signer()) != Role::Grantee {
        return Ok(Err(Nobody::NotTheGrantee));
    }
    Ok(Ok((x, b)))
}

// the node's own act a deputy's act stands on: its edges (`via`) followed to one that has none, at most
// `cap + 1` hops (further down conferral's E6.depth counts nothing anyway); why it stands on none (an edge that
// is a held row and no act, a cycle of edges, a chain past the cap); or the edge to fetch
fn root_edge<'a, R: StandingRow>(
    x: &'a R,
    index: &BTreeMap<&R::Id, &'a R>,
    cap: usize,
) -> Result<Result<&'a R, Nobody>, R::Id> {
    let mut at = x;
    let mut seen: BTreeSet<&R::Id> = core::iter::once(x.id()).collect();
    let mut hops = 0usize;
    while let Some(v) = at.via() {
        let Some(e) = index.get(v).copied() else { return Err(v.clone()) };
        if e.kind() != Kind::Act {
            return Ok(Err(Nobody::EdgeNotAnAct));
        }
        if seen.contains(v) {
            return Ok(Err(Nobody::NoAcceptance));
        }
        hops += 1;
        if hops > cap + 1 {
            return Ok(Err(Nobody::TooDeep));
        }
        seen.insert(v);
        at = e;
    }
    Ok(Ok(at))
}

// `c` is `b`, or re-binds `b` through a chain of re-bindings (`on`), among the rows held
fn rebinds<R: StandingRow>(c: &R, b: &R, rows: &[&R]) -> bool {
    let mut at = Some(c);
    for _ in 0..=rows.len() {
        let Some(r) = at else { return false };
        if r.id() == b.id() {
            return true;
        }
        at = r.on().and_then(|o| rows.iter().copied().find(|q| q.id() == o && q.kind() == Kind::Binding));
    }
    false
}

// two owners is none: a binding of the node to another owner than `b`'s is held, neither re-binding the other
// (one in the other's past without re-binding it is still live), and no re-binding of it is in act `x`'s past.
// Several live bindings to the same owner are one owner.
fn two_owners<R: StandingRow, P: Past<R::Id>>(x: &R, b: &R, rows: &[&R], past: &P) -> Result<bool, R::Id> {
    for c in rows.iter().filter(|c| c.kind() == Kind::Binding && c.id() != b.id() && c.owner() != b.owner()) {
        if rebinds(*c, b, rows) || rebinds(b, *c, rows) {
            continue; // one ends the other: a stint, not a rival
        }
        // whether a binding naming a group not held is a rival cannot be told until the group's record is held
        if let OnBehalf::NotHeld(g) = c.on_behalf() {
            return Err(g.clone());
        }
        let mut ended = false;
        for e in rows.iter().filter(|e| e.kind() == Kind::Binding && e.on() == Some(c.id())) {
            if past.in_past(e.id(), x.id())? {
                ended = true;
                break;
            }
        }
        if !ended {
            return Ok(true);
        }
    }
    Ok(false)
}

/// For every act among `rows`: the binding it stands under and that binding's owner, whether it counts and is
/// in force for that owner, and the rule that decides under each record; or why it counts for nobody; or the
/// row that must be held to tell.
///
/// `rows` are the rows the caller holds that bear on one node's duty under one root grant: the bundle
/// versions, the node's bindings and re-bindings, the owners' acceptances of the grant, the node's acts, the
/// grant's end if one is held, receipts and key removals. `grant` is the grant's standing as
/// [`conferral::answers`] takes it: who each key is to the grant, and the bundle versions the reader has
/// acknowledged. Under a binding the binding's owner is the conferrer and nobody else receipts.
///
/// `past` is asked only about ids of these rows, and never whether a row is in its own past (it is not). Where several ends
/// of the grant, or several re-bindings of one binding, are held, each is read on its own and any one of them ends the act.
pub fn answers<R: StandingRow, P: Past<R::Id>>(
    rows: &[&R],
    grant: &conferral::Standing<'_, R::Id, R::Key>,
    past: &P,
) -> Outcome<R::Id, R::Key> {
    // a binding naming a group that is no affiliation concludes nothing: it is no owner, no rival, and no re-binding of any row. It
    // stays among the rows by id, so that an acceptance citing it is refused by name
    let all = rows;
    // a row is not in its own past, whatever the caller's function says of it
    let past = &|a: &R::Id, b: &R::Id| if a == b { Ok(false) } else { past.in_past(a, b) };
    let live: Vec<&R> = rows.iter().copied().filter(|r| !is_dead(*r)).collect();
    let rows = live.as_slice();
    let acts: Vec<&R> = rows.iter().copied().filter(|r| r.kind() == Kind::Act).collect();
    let mut out = BTreeMap::new();
    // the binding each act stands under
    let mut at: Vec<(&R, &R)> = Vec::new();
    // the rows by id, so that each act's walk to its root edge is at most `deputy_depth + 1` lookups
    let mut index: BTreeMap<&R::Id, &R> = BTreeMap::new();
    for &r in all {
        index.entry(r.id()).or_insert(r);
    }
    for &x in &acts {
        match stands_on(x, &index, rows, past, grant.deputy_depth, grant) {
            // two owners is none for the edge, and so for every act under it
            Ok(Ok((e, b))) => match two_owners(e, b, rows, past) {
                Ok(false) => at.push((x, b)),
                Ok(true) => drop(out.insert(x.id().clone(), Answer::Nobody(Nobody::TwoOwners))),
                Err(i) => drop(out.insert(x.id().clone(), Answer::Undecided(i))),
            },
            Ok(Err(why)) => drop(out.insert(x.id().clone(), Answer::Nobody(why))),
            Err(i) => drop(out.insert(x.id().clone(), Answer::Undecided(i))),
        }
    }
    // the grant's record: the bundle versions are its heads
    let as_grant: Vec<As<'_, R>> = rows
        .iter()
        .map(|&row| {
            let (kind, head) = match row.kind() {
                Kind::Bundle => (conferral::Kind::Head, None),
                Kind::Act => (conferral::Kind::Act, row.head()),
                Kind::GrantEnd => (conferral::Kind::End, row.head()),
                Kind::Receipt => (conferral::Kind::Receipt, None),
                Kind::Removal => (conferral::Kind::Removal, None),
                Kind::Binding | Kind::Acceptance | Kind::Other => (conferral::Kind::Other, None),
            };
            As { row, kind, head }
        })
        .collect();
    let under_grant = each_end(&as_grant, grant, past)?;
    // each binding's record: the binding is its only head, a re-binding of it its end, its owner the conferrer
    let bindings: BTreeSet<&R::Id> = at.iter().map(|(_, b)| b.id()).collect();
    for bid in bindings {
        let mine: BTreeSet<&R::Id> = at.iter().filter(|(_, b)| b.id() == bid).map(|(x, _)| x.id()).collect();
        let owner = at.iter().find(|(_, b)| b.id() == bid).and_then(|(_, b)| b.owner());
        let as_stint: Vec<As<'_, R>> = rows
            .iter()
            .map(|&row| {
                let (kind, head) = match row.kind() {
                    Kind::Binding if row.id() == bid => (conferral::Kind::Head, None),
                    Kind::Binding if row.on() == Some(bid) => (conferral::Kind::End, Some(bid)),
                    Kind::Act if mine.contains(row.id()) => (conferral::Kind::Act, Some(bid)),
                    Kind::Receipt => (conferral::Kind::Receipt, None),
                    Kind::Removal => (conferral::Kind::Removal, None),
                    _ => (conferral::Kind::Other, None),
                };
                As { row, kind, head }
            })
            .collect();
        let role = |k: &R::Key| if Some(k) == owner { Role::Conferrer } else { Role::Other };
        let stint = conferral::Standing {
            role: &role,
            other_standing: false,
            who: Who::ConferrerOnly,
            reader_acks: &[],
            deputy_depth: grant.deputy_depth,
        };
        let under_binding = each_end(&as_stint, &stint, past)?;
        for (x, b) in at.iter().filter(|(_, b)| b.id() == bid) {
            let a = match (under_grant.get(x.id()), under_binding.get(x.id()), owner) {
                (Some(conferral::Answer::Judged(g)), Some(conferral::Answer::Judged(u)), Some(o)) => {
                    Answer::Stands(Stands {
                        binding: b.id().clone(),
                        owner: o.clone(),
                        counted: g.counted && u.counted,
                        in_force: g.in_force && u.in_force,
                        grant: *g,
                        under: *u,
                    })
                }
                (Some(conferral::Answer::Undecided(i)), _, _) | (_, Some(conferral::Answer::Undecided(i)), _) => {
                    Answer::Undecided(i.clone())
                }
                // every act is in both records, and a binding an act stands under has an owner
                _ => continue,
            };
            out.insert(x.id().clone(), a);
        }
    }
    Ok(out)
}

// a binding that names a group that is no affiliation
fn is_dead<R: StandingRow>(r: &R) -> bool {
    r.kind() == Kind::Binding && (r.on_behalf() == OnBehalf::NotAffiliation || !r.cosigned_by_key())
}

/// A detail beside an answer `Nobody(AcceptanceOtherBinding)` ([`detail_why`]).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Detail {
    /// `owner_binding_not_an_affiliation` (CC 3.2): the binding names a group that is no affiliation.
    NotAnAffiliation,
}

impl Detail {
    /// The token ([`NOT_AN_AFFILIATION`]).
    pub fn as_str(self) -> &'static str {
        match self {
            Detail::NotAnAffiliation => NOT_AN_AFFILIATION, // CC 3.2
        }
    }
}

/// The detail beside an answer `Nobody(AcceptanceOtherBinding)` for `act`: [`NOT_AN_AFFILIATION`] where the binding its acceptance
/// cites names a group that is no affiliation, else `None`. `index`: the rows by id.
pub fn detail_why<R: StandingRow>(act: &R, index: &BTreeMap<&R::Id, &R>) -> Option<Detail> {
    let Ok(Ok(root)) = root_edge(act, index, 64) else { return None };
    let a = index.get(root.on()?).copied()?;
    let one = a.on().map(core::slice::from_ref);
    let cites: &[R::Id] = a.cites().or(one).unwrap_or(&[]);
    let [b] = cites else { return None };
    index
        .get(b)
        .copied()
        .filter(|b| b.kind() == Kind::Binding && b.cosigned_by_key() && b.on_behalf() == OnBehalf::NotAffiliation)
        .map(|_| Detail::NotAnAffiliation)
}

/// [`detail_why`] as the token string: one reading, two shapes.
#[deprecated(note = "use detail_why: one reading, typed")]
pub fn detail<R: StandingRow>(act: &R, index: &BTreeMap<&R::Id, &R>) -> Option<&'static str> {
    detail_why(act, index).map(Detail::as_str)
}
