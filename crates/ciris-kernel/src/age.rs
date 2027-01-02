//! The age band, and what reads it (rules page `models/causal_kernel/AGE_BANDS.md`, model `age.py`, check `check_age.py`).
//!
//! **A band stays with its person** (CC 3.4.11): every age reading here is made on the person's own node, and no function reads the age
//! entry of another person. What other nodes read is the statements a row carries: the ward's own statement that its person is placed in a
//! minor band, the guardian's own statement that it is an adult, the acceptance's statement that its signer is an adult. Each function says, in
//! its first doc line, on whose node it is asked. **No count and no lock reads an age entry** (CC 3.2, CC 4.5.13): nothing in [`crate::seat`],
//! [`crate::window`] or [`crate::consent`] calls this module, and `tests/age.rs` holds that by reading their source.
//!
//! **What a host hands in.** The age entries its node holds ([`Entry`]) and their withdrawals ([`Withdrawal`]), in [`Held`]; the [`Facts`]: which
//! keys hold the duty `assure:age`, whose person a key is, and whether a guardian's binding stands over a person. For guardians, the
//! owner-bindings over a ward as [`Binding`]s (each with what it carries, and the guardians the seat reading holds live in its own past), the
//! guardians the seat reading holds live now, and the court's attestations ([`Attest`]). Every one of them has a default that reads as before
//! (no assessor, a key is its own person, no binding): a host that passes nothing reads no assured entry and no guardian.
//!
//! **Not decided.** Three points stay open (the rules page, "Asked"): which band a node other than the minor's own reads for a court order's
//! table (every function that reads the table takes the band as its `table` argument), the guardian's statement in a private room, and whose
//! word a guardian needs to speak for a ward in a public room ([`public_speech_ok`] takes any one standing guardian).
//!
//! **Not built here.** The seat rule that an acceptance of a conferred or elected duty seat states "adult" is [`acceptance_takes_seat`]'s
//! question; the crate's seat rule does not ask it yet, and the name of the member and of the refusal come with the `rc26` text. The owner
//! reading of issue #105 is [`owner_qualifies_own`] and the new [`crate::seat::SeatRow::registrant_in_minor_band`].

use alloc::collections::BTreeSet;
use alloc::vec::Vec;

/// The four bands, ordered by age: under 13, 13 to 15, 16 to 17, adult. The three below adult are the minor bands. The coarse token `minor` is read
/// as [`Band::Under13`] wherever a rule reads a sub-band ([`Band::parse`]; answer 8 (a)).
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Band {
    /// Under 13.
    Under13,
    /// 13 to 15.
    B13to15,
    /// 16 to 17.
    B16to17,
    /// 18 or older.
    Adult,
}

impl Band {
    /// The token of a band: `under_13`, `13_15`, `16_17`, `adult`.
    pub fn as_str(self) -> &'static str {
        match self {
            Band::Under13 => "under_13",
            Band::B13to15 => "13_15",
            Band::B16to17 => "16_17",
            Band::Adult => "adult",
        }
    }
    /// The band a token names; the coarse token `minor` is read as `under_13`. `None` for a word that is no band.
    pub fn parse(s: &str) -> Option<Band> {
        match s {
            "under_13" | "minor" => Some(Band::Under13),
            "13_15" => Some(Band::B13to15),
            "16_17" => Some(Band::B16to17),
            "adult" => Some(Band::Adult),
            _ => None,
        }
    }
    /// One of the three minor bands.
    pub fn is_minor(self) -> bool {
        self != Band::Adult
    }
}

/// The level an age entry stands on: `self` (the person's own word), `provider`, `government`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Level {
    /// The person's own declaration.
    SelfDeclared,
    /// A witness at the provider rung.
    Provider,
    /// A witness at the government rung.
    Government,
}

impl Level {
    /// The token of a level: `self`, `provider`, `government`.
    pub fn as_str(self) -> &'static str {
        match self {
            Level::SelfDeclared => "self",
            Level::Provider => "provider",
            Level::Government => "government",
        }
    }
    /// The level a token names; `None` for a word that is no level (`self` is no value of an assured entry's level, so a host gives this function the
    /// whole word and reads `None` for a malformed one).
    pub fn parse(s: &str) -> Option<Level> {
        match s {
            "self" => Some(Level::SelfDeclared),
            "provider" => Some(Level::Provider),
            "government" => Some(Level::Government),
            _ => None,
        }
    }
}

/// An age entry: a row of kind `age` about `subject`.
#[derive(Clone, Debug)]
pub struct Entry<K, I> {
    /// The row's id.
    pub id: I,
    /// The key that signed it.
    pub signer: K,
    /// The key of the person it is about.
    pub subject: K,
    /// The level it states.
    pub level: Level,
    /// The band it states.
    pub band: Band,
    /// Its `asserted_at`.
    pub at: u64,
}

/// A withdrawal of an age entry, or its recant.
#[derive(Clone, Debug)]
pub struct Withdrawal<K, I> {
    /// The entry it takes back.
    pub target: I,
    /// The key that signed it.
    pub signer: K,
    /// Its `asserted_at`.
    pub at: u64,
    /// A recant (read as its author's withdrawal: answer 17), not a withdrawal.
    pub recant: bool,
}

/// The age entries a node holds and their withdrawals.
#[derive(Clone, Copy, Debug)]
pub struct Held<'a, K, I> {
    /// The entries held.
    pub entries: &'a [Entry<K, I>],
    /// The withdrawals and recants held.
    pub withdrawals: &'a [Withdrawal<K, I>],
}

/// What a host states that no row does. Each method has a default that reads as before the age band was read: no key holds `assure:age`, a key is
/// its own person, and no guardian's binding stands.
pub trait Facts<K: Clone> {
    /// Whether `key` holds the duty `assure:age` under a root the reader trusts. Default `false`: no witness entry counts.
    fn is_assessor(&self, _key: &K) -> bool {
        false
    }
    /// The person a key is (the one person map: `consent::person_over`). Default: the key itself.
    fn person_of(&self, key: &K) -> K {
        key.clone()
    }
    /// Whether a guardian's binding stands over `person`: while one does, the person's own `adult` raises nothing (answer 3). [`binding_stands`] reads it
    /// over the bindings a host holds. Default `false`.
    fn ward_stands(&self, _person: &K) -> bool {
        false
    }
}

/// A host that states nothing: every default.
#[derive(Clone, Copy, Debug, Default)]
pub struct NoFacts;

impl<K: Clone> Facts<K> for NoFacts {}

const FOREVER: u64 = u64::MAX;

/// Whether an entry counts at all. The self rung: its signer acts for the subject. The witness rungs: its signer holds `assure:age` and is not the
/// subject. An entry the host could not read a level or band of is not passed.
fn counts<K: Ord + Clone, I>(f: &dyn Facts<K>, r: &Entry<K, I>) -> bool {
    let sg = f.person_of(&r.signer);
    match r.level {
        Level::SelfDeclared => sg == r.subject,
        _ => f.is_assessor(&r.signer) && sg != r.subject && r.signer != r.subject,
    }
}

/// Whether a withdrawal of `r` dated at or before `t` is held and counts. A withdrawal counts where `r`'s author signed it, or its subject, but nothing
/// the subject signs raises the reading: the subject's withdrawal of an assessor's minor entry leaves it lowering (answer 5). A recant counts where `r`'s
/// author signed it, and is read as that author's withdrawal (answer 17).
fn retracted<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, r: &Entry<K, I>, t: u64) -> bool {
    h.withdrawals.iter().filter(|x| x.target == r.id && x.at <= t).any(|x| {
        let sg = f.person_of(&x.signer);
        sg == f.person_of(&r.signer) || (!x.recant && sg == r.subject && r.band == Band::Adult)
    })
}

/// The entries about `own` that count, stand at `t` and are not taken back: the rows the band is read over.
fn held_rows<'a, K: Ord + Clone, I: Ord>(
    h: &Held<'a, K, I>,
    f: &dyn Facts<K>,
    own: &K,
    t: u64,
) -> Vec<&'a Entry<K, I>> {
    h.entries.iter().filter(|r| &r.subject == own && counts(f, r) && r.at <= t && !retracted(h, f, r, t)).collect()
}

/// Each signer's one current row: the newest by its date; at one instant the younger band, also between two entries of one signer (answer 4; the TLA+
/// models took the lowest id, and the lowest id only makes the pick repeatable here). The signer is the person for the self rung and the signing key
/// for a witness.
fn current<'a, K: Ord + Clone, I: Ord>(f: &dyn Facts<K>, rows: &[&'a Entry<K, I>]) -> Vec<&'a Entry<K, I>> {
    let who = |r: &Entry<K, I>| {
        (r.level, if r.level == Level::SelfDeclared { f.person_of(&r.signer) } else { r.signer.clone() })
    };
    let mut keys: Vec<(Level, K)> = rows.iter().map(|r| who(r)).collect();
    keys.sort();
    keys.dedup();
    keys.into_iter()
        .filter_map(|w| {
            let mine: Vec<&&Entry<K, I>> = rows.iter().filter(|r| who(r) == w).collect();
            let m = mine.iter().map(|r| r.at).max()?;
            mine.into_iter().filter(|r| r.at == m).min_by(|a, b| (a.band, &a.id).cmp(&(b.band, &b.id))).copied()
        })
        .collect()
}

/// Among the current rows of the highest level on record: the row with the later date stands, at one instant the younger band (answer 9: the highest
/// level decides, whatever the dates).
fn witness_row<'a, K: Ord + Clone, I: Ord>(cur: &[&'a Entry<K, I>]) -> Option<&'a Entry<K, I>> {
    let wit: Vec<&Entry<K, I>> = cur.iter().copied().filter(|r| r.level != Level::SelfDeclared).collect();
    let top = wit.iter().map(|r| r.level).max()?;
    let top: Vec<&Entry<K, I>> = wit.into_iter().filter(|r| r.level == top).collect();
    let stands_over = |r: &Entry<K, I>, q: &Entry<K, I>| if r.at != q.at { q.at < r.at } else { r.band <= q.band };
    let win: Vec<&Entry<K, I>> = top.iter().copied().filter(|r| top.iter().all(|q| stands_over(r, q))).collect();
    if win.is_empty() { top } else { win }.into_iter().min_by(|a, b| a.id.cmp(&b.id))
}

/// Asked on `own`'s own node: the band of `own` over the rows that node holds, read at the instant `t` (`u64::MAX`: the standing reading), or `None`
/// where no row places the person. The reference is `age.band_of`; the rules are R1 to R14 of the rules page. Each signer's newest entry stands
/// (answer 4); a witness row of a higher level outranks a lower one whatever the dates (9); the person's own younger declaration lowers the band
/// whenever it is made and never raises it (3 (a)); the person's own `adult` replaces their own older minor declaration (3 (b)) and with no witness
/// entry reads `adult` at the self level (the ruling of 2026-12-11), except while a guardian's binding stands ([`Facts::ward_stands`]): then it
/// raises nothing.
pub fn band_of<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, own: &K, t: u64) -> Option<Band> {
    let rows = held_rows(h, f, own, t);
    let cur = current(f, &rows);
    let wb = witness_row(&cur).map(|r| r.band);
    let sb = cur.iter().find(|r| r.level == Level::SelfDeclared).map(|r| r.band);
    if let Some(s) = sb {
        if s.is_minor() && wb.is_none_or(|w| s < w) {
            return Some(s);
        }
    }
    if wb.is_some() {
        return wb;
    }
    if sb == Some(Band::Adult) && !f.ward_stands(own) {
        return Some(Band::Adult);
    }
    None
}

/// What an absent entry, a declined answer and an unknown assurance are read as where a band is needed to decide what a person may do (CC 3.4.11,
/// CC 3.4.13 Q1 "Fail-secure"): the most protective band, [`Band::Under13`]. The reference is `age.reading`. It reads no entry.
pub fn reading(band: Option<Band>) -> Band {
    band.unwrap_or(Band::Under13)
}

/// Asked on `own`'s own node: a row on record places `own` in a minor band (CC 3.2). A person with no row is not one. It is also whether the ward's own
/// key states "minor" on a guardian's binding (answer 10): its node does so only where this is true, and a self-declared band is enough. The
/// reference is `age.placed_minor`.
pub fn placed_minor<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, own: &K) -> bool {
    band_of(h, f, own, FOREVER).is_some_and(Band::is_minor)
}

/// Asked on `own`'s own node: the level the reading stands on, or `None` where no row places the person. `SelfDeclared` where only the person's own
/// word stands. The reference is `age.assured_level`.
pub fn assured_level<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, own: &K) -> Option<Level> {
    let b = band_of(h, f, own, FOREVER)?;
    let rows = held_rows(h, f, own, FOREVER);
    let w = witness_row(&current(f, &rows));
    Some(match w {
        Some(w) if w.band == b => w.level,
        _ => Level::SelfDeclared,
    })
}

/// Why a function refused. Each has a token for a reply and a log.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Refusal {
    /// An owner a row on record places in a minor band counts for nothing (R15, issue #105). The name is provisional: the text has not named it.
    OwnerInMinorBand,
    /// A guardian's binding that carries no statement of the guardian's own key that it is an adult at the provider level.
    GuardianAdultUnstated,
    /// A first guardian's binding that carries no statement of the ward's own key that it is placed in a minor band.
    WardStatementMissing,
    /// A binding beside a standing guardian that lacks that guardian's statement.
    StandingGuardianUnstated,
    /// The asking node's person has no `adult` entry on record, so it signs no acceptance of a public room's seat (answer 12).
    NoAdultOnRecord,
    /// Adult content is behind a gate the reader's own node answers no.
    GateClosed,
    /// An act of a person under 16 has no standing guardian's co-signature.
    CosignMissing,
    /// A widening needs every standing guardian's co-signature.
    WideningNeedsAll,
    /// While a contest stands no widening counts.
    WideningInContest,
    /// The signer is not a standing guardian of the ward.
    NotAGuardian,
    /// An acceptance of a conferred or elected duty seat that does not state its signer is an adult takes no seat. The name is provisional: the
    /// member's name and the refusal's come with the `rc26` text.
    AcceptanceAdultUnstated,
}

impl Refusal {
    /// The token of a refusal.
    pub fn as_str(self) -> &'static str {
        match self {
            Refusal::OwnerInMinorBand => "owner_in_minor_band",
            Refusal::GuardianAdultUnstated => "guardian_adult_unstated",
            Refusal::WardStatementMissing => "ward_statement_missing",
            Refusal::StandingGuardianUnstated => "standing_guardian_unstated",
            Refusal::NoAdultOnRecord => "no_adult_on_record",
            Refusal::GateClosed => "gate_closed",
            Refusal::CosignMissing => "cosign_missing",
            Refusal::WideningNeedsAll => "widening_needs_all",
            Refusal::WideningInContest => "widening_in_contest",
            Refusal::NotAGuardian => "not_a_guardian",
            Refusal::AcceptanceAdultUnstated => "acceptance_adult_unstated",
        }
    }
}

// ---- an owner must be an adult (#105) ---------------------------------------------------------------------

/// Asked on the owner's own node: whether an owner qualifies (CC 3.2 "Who may be an owner"). `kernel_reads_owner` is the kernel's own reading
/// (`seat::Seats::owner_qualifies`: a registered, un-steward-bound person, or a room key), which is asked first and reads no age entry and may be
/// asked on any node; `own_placed_minor` is [`placed_minor`] of the owner's person. Every scope alike: there is no carve-out by scope. Where it is
/// refused the owner's node signs no cosignature of the binding. The reference is `age.owner_qualifies_own`. A host that reads the owner through the
/// seat module states the band through [`crate::seat::SeatRow::registrant_in_minor_band`] instead, and this function is its plain form.
pub fn owner_qualifies_own(kernel_reads_owner: bool, own_placed_minor: bool) -> Result<(), Refusal> {
    if kernel_reads_owner && !own_placed_minor {
        Ok(())
    } else {
        Err(Refusal::OwnerInMinorBand)
    }
}

// ---- a node that carries a minor is not announced ----------------------------------------------------------

/// Asked on the node that carries the occurrences of `carried` (the persons whose own node it is): whether it may carry a federation-scope
/// owner-binding (CC 3.2, CC 5.4.6). The owner's band is not read: it is another person's. The reference is `age.announce_ok`.
pub fn announce_ok<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, carried: &[K]) -> bool {
    !carried.iter().any(|p| placed_minor(h, f, p))
}

/// Asked on the node that carries `carried`: a federation-scope binding that stands (`standing`) is to be withdrawn, with no reason stated (CC 5.4.6).
/// Asked again on every arrival, so a withdrawal of the minor entry restores it. The reference is `age.must_withdraw`.
pub fn must_withdraw<K: Ord + Clone, I: Ord>(
    h: &Held<'_, K, I>,
    f: &dyn Facts<K>,
    carried: &[K],
    standing: bool,
) -> bool {
    standing && !announce_ok(h, f, carried)
}

// ---- guardians ----------------------------------------------------------------------------------------------

/// A guardian's binding over a ward: the kernel's owner-binding, with the statements it carries.
#[derive(Clone, Debug)]
pub struct Binding<K, I> {
    /// The binding's row id.
    pub id: I,
    /// The guardian: the owner it names.
    pub guardian: K,
    /// The ward.
    pub ward: K,
    /// The ward's own key states that its person is placed in a minor band.
    pub ward_says: bool,
    /// The guardian's own key states that it is an adult at the provider level.
    pub adult_says: bool,
    /// The standing guardians of its past who state they agree.
    pub yes: Vec<K>,
    /// The binding it replaces (`supersedes`, CC 2.4.1.1), if it carries one.
    pub supersedes: Option<I>,
    /// The guardians the seat reading holds live in the binding's own causal past, other than its own guardian. A host reads them with `Seats::holders`.
    pub knew: Vec<K>,
}

/// A court attestation of an order that names `named` as the ward's guardian in place of `displaced`.
#[derive(Clone, Debug)]
pub struct Attest<K> {
    /// The person that signed it.
    pub signer: K,
    /// The ward.
    pub ward: K,
    /// The guardian the order names.
    pub named: K,
    /// The guardian it displaces.
    pub displaced: K,
    /// The ward's attested refusal (16 to 17).
    pub refuses: bool,
    /// Its signer has withdrawn it.
    pub withdrawn: bool,
}

/// Asked on any node: whether the statements of a guardian's binding admit it (CC 3.2 `admit_user_steward_binding`), and no age entry is read, the
/// ward's or the guardian's (answers 10, 13, 14). The binding carries the guardian's own statement that it is an adult at the provider level; and
/// the ward's own statement, or, where a guardian already stands in its own past, the statement of every such guardian; or it carries a `supersedes`
/// (its own conditions are [`guardians_of`]'s). The reference is `age.guardian_admitted`.
pub fn guardian_admitted<K: Ord + Clone, I: Ord>(bs: &[Binding<K, I>], ward: &K, guardian: &K) -> Result<(), Refusal> {
    let mut why = Refusal::GuardianAdultUnstated;
    for b in bs.iter().filter(|b| &b.ward == ward && &b.guardian == guardian) {
        if !b.adult_says {
            continue;
        }
        if b.supersedes.is_some() {
            return Ok(());
        }
        let knew: Vec<&K> = b.knew.iter().filter(|p| *p != guardian).collect();
        if knew.is_empty() {
            if b.ward_says {
                return Ok(());
            }
            why = Refusal::WardStatementMissing;
        } else if knew.iter().all(|p| b.yes.contains(p)) {
            return Ok(());
        } else {
            why = Refusal::StandingGuardianUnstated;
        }
    }
    Err(why)
}

/// Asked on the guardian's own node (answer 13): whether that node states "adult" on its binding: its person's band reads adult at the provider
/// level, and at the government level for a high-impact power (export of the child's data, irreversible or financial actions, consenting on the
/// child's behalf, unlocking A3 or A4 capabilities: CC 3.4.13 Q3). The guardian's own `adult` states nothing. The reference is
/// `age.guardian_states_adult`.
pub fn guardian_states_adult<K: Ord + Clone, I: Ord>(
    h: &Held<'_, K, I>,
    f: &dyn Facts<K>,
    own: &K,
    high_impact: bool,
) -> bool {
    let need = if high_impact { Level::Government } else { Level::Provider };
    band_of(h, f, own, FOREVER) == Some(Band::Adult) && assured_level(h, f, own).is_some_and(|l| l >= need)
}

/// Whether a guardian's binding stands over `ward`: a live owner-binding (`live` the guardians the seat reading holds) whose statements admit it. A
/// host states it as [`Facts::ward_stands`]. It reads no age entry.
pub fn binding_stands<K: Ord + Clone, I: Ord>(bs: &[Binding<K, I>], live: &BTreeSet<K>, ward: &K) -> bool {
    bs.iter().any(|b| &b.ward == ward && live.contains(&b.guardian) && guardian_admitted(bs, ward, &b.guardian).is_ok())
}

/// Asked on the ward's own node, or on another node given the band (`table`: the reading of the ward's band, or the band that node is given, which the
/// text does not say: the rules page, "Asked" 1): whether a court's order is admitted, by the attestations of the people it binds. The named guardian
/// always attests with another. Under 13, or no band: the named and the displaced guardian; 13 to 15: the named and either the ward or the displaced;
/// 16 to 17: the named and the ward, or the named and the displaced unless the ward attested a refusal. The reference is `age.order_admitted`.
pub fn order_admitted<K: Ord + Clone>(ward: &K, named: &K, displaced: &K, table: Band, attests: &[Attest<K>]) -> bool {
    let mine: Vec<&Attest<K>> = attests
        .iter()
        .filter(|q| &q.ward == ward && &q.named == named && &q.displaced == displaced && !q.withdrawn)
        .collect();
    let who = |k: &K| mine.iter().any(|q| !q.refuses && &q.signer == k);
    let refused = mine.iter().any(|q| q.refuses && &q.signer == ward);
    match table {
        Band::Under13 => who(named) && who(displaced),
        Band::B13to15 => who(named) && (who(ward) || who(displaced)),
        Band::B16to17 => who(named) && (who(ward) || (who(displaced) && !refused)),
        Band::Adult => false,
    }
}

/// The ward's live guardians: the seat reading's live owner-bindings over `ward` (`live`), each admitted by its statements. Asked on any node, by
/// the statements the bindings carry; the ward's band is read only for a court order's table (`table`). A first guardian's binding counts with the
/// ward's statement (answer 10); two bindings that do not know of each other both count where each carries it (14); a binding that has standing
/// guardians in its own past counts only with the statement of every such guardian (14); a binding that carries a `supersedes` replaces once the guardian
/// it replaces has stepped down, whether or not that is in its past (15), or a court's order names it, and the order takes the guardian it names as
/// displaced and no other (16). A new guardian's signature alone displaces no one. The reference is `age.guardians_of`.
pub fn guardians_of<K: Ord + Clone, I: Ord + Clone>(
    bs: &[Binding<K, I>],
    live: &BTreeSet<K>,
    ward: &K,
    attests: &[Attest<K>],
    table: Band,
) -> Vec<K> {
    let mut orders: BTreeSet<(K, K)> = BTreeSet::new();
    for q in attests.iter().filter(|q| &q.ward == ward) {
        if order_admitted(ward, &q.named, &q.displaced, table, attests) {
            orders.insert((q.named.clone(), q.displaced.clone()));
        }
    }
    let mut mine: Vec<&Binding<K, I>> = bs.iter().filter(|b| &b.ward == ward).collect();
    mine.sort_by(|a, b| a.id.cmp(&b.id));
    let mut seated: BTreeSet<K> = BTreeSet::new();
    loop {
        let mut changed = false;
        for b in &mine {
            let g = &b.guardian;
            if seated.contains(g) || !b.adult_says {
                continue;
            }
            let named = orders.iter().any(|(n, _)| n == g);
            let ok = if let Some(old) = &b.supersedes {
                let old = mine.iter().find(|x| &x.id == old).map(|x| &x.guardian);
                named || old.is_some_and(|o| !live.contains(o))
            } else {
                let knew: Vec<&K> = b.knew.iter().filter(|p| *p != g).collect();
                if knew.is_empty() {
                    b.ward_says || named
                } else {
                    knew.iter().all(|p| seated.contains(*p) && b.yes.contains(p)) || named
                }
            };
            if ok {
                seated.insert(g.clone());
                changed = true;
            }
        }
        if !changed {
            break;
        }
    }
    seated
        .iter()
        .filter(|g| live.contains(*g) && !orders.iter().any(|(n, d)| d == *g && seated.contains(n)))
        .cloned()
        .collect()
}

/// Asked on the ward's own node (answer 6): a guardianship counts until the ward's band reads `adult` at a verified level (provider or government);
/// it counts again if that entry is withdrawn, for it is a standing reading of the rows held. The ward's own `adult` never ends it. A step-down, a
/// `withdraws` and an admitted order end it by [`guardians_of`]. The reference is `age.guardianship_counts`.
pub fn guardianship_counts<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, ward: &K) -> bool {
    !(band_of(h, f, ward, FOREVER) == Some(Band::Adult)
        && assured_level(h, f, ward).is_some_and(|l| l >= Level::Provider))
}

/// Asked on the ward's own node: a person a row on record places in a minor band must have a live adult steward (CC 3.2). A person with no row is not
/// one. The reference is `age.guardian_required`.
pub fn guardian_required<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, own: &K) -> bool {
    placed_minor(h, f, own)
}

/// Asked on the ward's own node: a minor left with no live steward-binding "is steward-less and MUST NOT operate until re-stewarded" (CC 3.2).
/// `guardians` is [`guardians_of`]. The reference is `age.may_operate`.
pub fn may_operate<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, own: &K, guardians: &[K]) -> bool {
    !guardian_required(h, f, own) || !guardians.is_empty()
}

/// Whether a guardianship is contested (CC 3.2 "A contested guardianship"): a held attestation of a court's order by a person the order binds (the
/// named, the displaced guardian, or the ward; the ward's own opens it at any band), not yet admitted, whose displaced guardian has not stepped down
/// (`live`). It ends when the guardian steps down, the order is admitted, or every attestation that opened it is withdrawn. Asked on the ward's own
/// node, or on another node given the band (`table`). The reference is `age.contested`.
pub fn contested<K: Ord + Clone>(live: &BTreeSet<K>, ward: &K, attests: &[Attest<K>], table: Band) -> bool {
    attests.iter().filter(|q| &q.ward == ward && !q.refuses && !q.withdrawn).any(|q| {
        (q.signer == q.named || q.signer == q.displaced || &q.signer == ward)
            && !order_admitted(ward, &q.named, &q.displaced, table, attests)
            && live.contains(&q.displaced)
    })
}

/// While a contest stands no new act of either guardian over the minor is admitted (CC 3.2). Only a standing guardian acts at all. `guardians` is
/// [`guardians_of`], `contest` is [`contested`]. Asked on the ward's own node, or on another node given the band. The reference is `age.power_admitted`.
pub fn power_admitted<K: Ord>(guardians: &[K], contest: bool, guardian: &K) -> Result<(), Refusal> {
    if guardians.contains(guardian) && !contest {
        Ok(())
    } else {
        Err(Refusal::NotAGuardian)
    }
}

// ---- co-signature ------------------------------------------------------------------------------------------------

/// A guardian's co-signature of an act (answer 2): a further statement over the act's own payload by a live key of a guardian, naming that
/// guardian's binding under `refs.also.under`.
#[derive(Clone, Debug)]
pub struct Cosign<K, I> {
    /// The guardian's key.
    pub signer: K,
    /// The act it covers.
    pub act: I,
    /// The binding it names under `refs.also.under`.
    pub under: Option<I>,
}

/// The guardians whose co-signature of `act` stands: a key that was a standing guardian of the ward when it signed (a later step-down does not void
/// it), which names that guardian's own binding under `refs.also.under`. `standing_as_signed` is [`guardians_of`] read as that row signed it (the seat
/// reading cut at the row); the host gives it. Asked on the ward's own node, or on another given the band. The reference is `age.cosigned`'s reading.
pub fn cosigners<K: Ord + Clone, I: Ord + Clone>(
    bs: &[Binding<K, I>],
    ward: &K,
    act: &I,
    cosigns: &[Cosign<K, I>],
    standing_as_signed: &dyn Fn(&Cosign<K, I>) -> Vec<K>,
) -> Vec<K> {
    let mut out: BTreeSet<K> = BTreeSet::new();
    for c in cosigns.iter().filter(|c| &c.act == act) {
        let named = c.under.as_ref().and_then(|u| bs.iter().find(|b| &b.id == u));
        if named.is_none_or(|u| &u.ward != ward || u.guardian != c.signer) {
            continue;
        }
        if standing_as_signed(c).contains(&c.signer) {
            out.insert(c.signer.clone());
        }
    }
    out.into_iter().collect()
}

/// Asked on the ward's own node (`reading`: [`reading`] of [`band_of`]), or on another node given the band: whether an act of the ward may stand at
/// community scope (CC 3.4.13 Q1, Q7). Under 16 needs a guardian's co-signature; one standing guardian's is enough for an act within the floor, and a
/// widening needs every standing guardian's. While a contest stands the co-signature of an act within the floor still counts, or the child would be cut
/// off; no widening does (answer 2). `guardians` is [`guardians_of`], `signers` is [`cosigners`]. The reference is `age.cosigned`.
pub fn cosigned<K: Ord>(
    reading: Band,
    guardians: &[K],
    contest: bool,
    signers: &[K],
    widening: bool,
) -> Result<(), Refusal> {
    if reading >= Band::B16to17 {
        return Ok(());
    }
    if widening {
        if contest {
            return Err(Refusal::WideningInContest);
        }
        return if !guardians.is_empty() && guardians.iter().all(|g| signers.contains(g)) {
            Ok(())
        } else {
            Err(Refusal::WideningNeedsAll)
        };
    }
    if signers.is_empty() {
        Err(Refusal::CosignMissing)
    } else {
        Ok(())
    }
}

/// Any single standing guardian may tighten scope, narrow capabilities or revoke exposure back to the strict floor (CC 3.4.13 Q7 rule 1). The
/// reference is `age.protective_ok`.
pub fn protective_ok<K: Ord>(guardians: &[K], signer: &K) -> Result<(), Refusal> {
    if guardians.contains(signer) {
        Ok(())
    } else {
        Err(Refusal::NotAGuardian)
    }
}

// ---- a minor in a public room --------------------------------------------------------------------------------------

/// Asked on the asking node's own person `own` (answer 12): whether that node may sign an acceptance of a public room's seat. A person a row places in a
/// minor band takes part only through a guardian's seat; a person with no row takes no seat either: their own node signs no acceptance until an `adult`
/// entry is on record, and their own declaration is enough for that. The reference is `age.public_seat_ok`.
pub fn public_seat_ok<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, own: &K) -> Result<(), Refusal> {
    if band_of(h, f, &f.person_of(own), FOREVER) == Some(Band::Adult) {
        Ok(())
    } else {
        Err(Refusal::NoAdultOnRecord)
    }
}

/// Whether a person may take a seat in a public room ([`crate::public_rooms::Seat`]): "A person's own node signs an acceptance of a public room's seat
/// only where their band reads `adult` ([CC 3.4.11]), and their own declaration is enough" (CC 3.4.13), and "A person is placed in a band ... by that
/// reading and by no single entry". So the seat is open where the reading is `adult`, at any level; "any `adult` entry" is not the rule. It is asked on the
/// person's own node and it ASKS [`public_seat_ok`], which asks [`band_of`], and works no band out. The answer is a REPORT (`public_seat_band_not_adult`,
/// to that person's own surface alone), not a refusal of a row: "A signer that declines to sign makes no row, and nothing is refused" (CC 2.7.3). The
/// duty seat's bar is a different and stricter rule ([`bars_duty_seat`]: it reads every minor entry held, and only an assured `adult` entry lifts it): the
/// two differ. A room read by its roster asks nothing here (the seat rules are [`crate::seat`]'s). How a guardian speaks for a ward with several guardians
/// is not read. The reference is `public_rooms.public_seat`; it lives here because no other source names this module.
pub fn public_seat<K: Ord + Clone, I: Ord>(
    reading: crate::public_rooms::Reading,
    h: &Held<'_, K, I>,
    f: &dyn Facts<K>,
    own: &K,
) -> crate::public_rooms::Seat {
    use crate::public_rooms::{Reading, Seat};
    if reading != Reading::Anyone || public_seat_ok(h, f, own).is_ok() {
        Seat::Open
    } else {
        Seat::BandNotAdult
    }
}

/// What the minor says in a public room is a row the guardian's key signs: the signer is a standing guardian of the minor, read by the statements of the
/// bindings. Whose word a guardian needs where there are several is open (the rules page, "Asked" 3): any one standing guardian's signature is taken.
/// The reference is `age.public_speech_ok`.
pub fn public_speech_ok<K: Ord>(guardians: &[K], signer: &K) -> Result<(), Refusal> {
    protective_ok(guardians, signer)
}

/// Asked on any node (it reads no age entry): a row a public room serves names neither the minor's key nor the minor's band. The reference is
/// `age.served_row_ok`.
pub fn served_row_ok<K: Ord>(signer: &K, names_keys: &[K], carries_band: bool, minor: &K) -> bool {
    !names_keys.contains(minor) && signer != minor && !carries_band
}

// ---- the gate on adult content ---------------------------------------------------------------------------------------

/// The class of a content's rating.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Class {
    /// Visible to everyone.
    General,
    /// Visible only to a viewer whose band is `adult` at a verified level.
    Adult,
    /// A class the gate does not know: never opened.
    Unknown,
}

/// Asked on the reader's own node: the gate on adult content (CC 3.4.11). `general` is visible to everyone; `adult` only to a reader whose band is `adult`
/// at the level the rating asks (`required`: `provider` or `government`). A person's own `adult` opens no gate that asks a verified level. It answers yes
/// or no and tells no band. The reference is `age.gate_open`.
pub fn gate_open<K: Ord + Clone, I: Ord>(
    h: &Held<'_, K, I>,
    f: &dyn Facts<K>,
    reader: &K,
    class: Class,
    required: Level,
) -> Result<(), Refusal> {
    match class {
        Class::General => Ok(()),
        Class::Unknown => Err(Refusal::GateClosed),
        Class::Adult => {
            if band_of(h, f, reader, FOREVER) == Some(Band::Adult)
                && assured_level(h, f, reader).is_some_and(|l| l >= required)
            {
                Ok(())
            } else {
                Err(Refusal::GateClosed)
            }
        }
    }
}

// ---- the bar on a duty seat, and what counts --------------------------------------------------------------------------

/// Asked on `own`'s own node (answer 11): whether the node bars a duty seat for its own person (CC 3.2, "A minor is a ward"). It bars where it holds a
/// minor-band entry about the person, assured or their own, live, retracted or replaced (answer 4), and holds no assured `adult` entry that stands (one
/// that was retracted or replaced does not); a self-declared `adult` lifts nothing. It also bars while the person's band reads minor. A node so barred signs
/// no acceptance of a duty seat. No count reads it. The reference is `age.bars_duty_seat`.
pub fn bars_duty_seat<K: Ord + Clone, I: Ord>(h: &Held<'_, K, I>, f: &dyn Facts<K>, own: &K) -> bool {
    if placed_minor(h, f, own) {
        return true;
    }
    let minors = h.entries.iter().any(|r| &r.subject == own && r.band.is_minor() && counts(f, r));
    let held = held_rows(h, f, own, FOREVER);
    let lifts = current(f, &held).iter().any(|r| r.band == Band::Adult && r.level != Level::SelfDeclared);
    minors && !lifts
}

/// How a row seats: what kind of acceptance.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Seating {
    /// An acceptance of a conferred duty seat.
    Conferral,
    /// An acceptance of an elected duty seat.
    Election,
    /// A founding record: no acceptance, and it states nothing.
    Founding,
    /// Any other row: not read for the statement.
    Other,
}

/// Asked on any node: whether an acceptance takes its seat. It reads the member in the row and no age entry. Whoever accepts a conferred or elected duty
/// seat states that they are an adult: one member, and no band; an acceptance without it takes no seat. A founding record is no acceptance. `states_adult` is
/// the member of the row. The crate's seat rule does not ask this yet: what it has to ask is written on the rules page (section 7, answer 1), and the name of
/// the member and of the refusal come with the `rc26` text. The reference is `age.acceptance_takes_seat`.
pub fn acceptance_takes_seat(how: Seating, states_adult: bool) -> Result<(), Refusal> {
    match how {
        Seating::Conferral | Seating::Election if !states_adult => Err(Refusal::AcceptanceAdultUnstated),
        _ => Ok(()),
    }
}
