//! **tables**: the seat law's table cells from the Constitution's tables (`seat.py`'s `law_from_tables`).
//!
//! The caller decodes the acts table (`governance_policy_acts.tsv`) into [`ActsRow`]s and the governance policy table
//! into [`PolicyRow`]s and [`ProtocolRow`]s, unchanged; [`law_from_tables`] gives the [`SeatLaw`] cells those tables
//! state: `policy`, `acts` and `removal_floor`, over the cells the text states and no table carries ([`seat_law_text`]:
//! duties, holds, confers, ends, final scopes, roster seats, depth, kinds), so the caller authors no cell of the law.
//! The crate embeds no table and parses none. A window's table from its row is [`crate::window::spec_from_policy`].

use crate::seat::{Act, ActRule, Choice, CommunityKind, Policy, ScopeClass, SeatLaw};
use crate::window::PolicyRow;
use alloc::string::String;
use alloc::vec::Vec;

/// One row of the acts table, its columns as the table writes them.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct ActsRow {
    /// `act`.
    pub act: String,
    /// `scope`: the scope class.
    pub scope: String,
    /// `community_kind`.
    pub community_kind: String,
    /// `policy`: the rows the act may take, joined by `|`; rows joined by `&` must all be met.
    pub policy: String,
    /// `choice`: `fixed` or `row`.
    pub choice: String,
    /// `cc_ref`: carried, no law cell.
    pub cc_ref: String,
}

/// One protocol kind of the policy table's `protocols.kinds`: its `kind` and its `rule` (the other columns state the
/// removal and the votes by set size, which the seat reads from [`crate::seat::RoomProtocol`], not from this).
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct ProtocolRow {
    /// `founder_only`, `unanimous`, `majority`, `quorum:{m}/{n}`, `weighted:{rubric}`.
    pub kind: String,
    /// `role_at:founder:1`, `all`, `strict_majority`, `voices:{m}`, `weight:{rubric}`.
    pub rule: String,
}

/// Why a cell stops the tables giving the law.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LawWhy {
    /// A word the law does not read.
    Unknown,
    /// A second acts row for one act, scope and kind.
    Duplicate,
    /// A policy the acts table names that the policy table has no row for.
    NoRow,
    /// Two cells of a row disagree.
    Disagrees,
    /// The cell reads `unstated`: the family is held shut ([`held_shut`]).
    Unstated,
}

impl LawWhy {
    /// The cause's token: the crate's own words; the policy table is the text's input, and it names no token for a
    /// cell it cannot read.
    pub fn as_str(self) -> &'static str {
        match self {
            LawWhy::Unknown => "unknown",
            LawWhy::Duplicate => "duplicate",
            LawWhy::NoRow => "no_policy_row",
            LawWhy::Disagrees => "disagrees",
            LawWhy::Unstated => "unstated",
        }
    }
}

/// A cell that stops the tables giving the law: the table (`policy`, `protocols`, `acts`), the row (a family, a
/// protocol kind, or `act|scope|kind`), the cell, and why.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LawRefusal {
    /// `policy`, `protocols` or `acts`.
    pub table: &'static str,
    /// The row.
    pub row: String,
    /// The cell.
    pub cell: &'static str,
    /// Why.
    pub why: LawWhy,
}

impl LawRefusal {
    /// The refusal's token: the cause's ([`LawWhy::as_str`]).
    pub fn as_str(&self) -> &'static str {
        self.why.as_str()
    }
}

/// The families whose counted voices the Constitution has ruled, though the table leaves their `voice` or
/// `counted_at` unstated: `affiliation_member_action` (one officer and one eligible outside key, the countersigned
/// path) and `cosigned_act` (the body's deciding seats under its declared protocol, as persons).
const VOICES_RULED: [&str; 2] = ["affiliation_member_action", "cosigned_act"];

/// The families the seat law holds shut in 0.5.0, each with the unstated cell that holds it: a row whose
/// `counted.voice` or `counted.counted_at` is `unstated` and whose voices no ruling states (`custodian_replace`). Its
/// count is [`Policy::NotACount`] in [`law_from_tables`], so an act bound to it concludes nothing.
pub fn held_shut(families: &[PolicyRow]) -> Vec<LawRefusal> {
    let mut out = Vec::new();
    for f in families.iter().filter(|f| !VOICES_RULED.contains(&f.family.as_str())) {
        for (cell, c) in [("counted.voice", &f.counted.voice), ("counted.counted_at", &f.counted.counted_at)] {
            if c.value == "unstated" {
                out.push(LawRefusal { table: "policy", row: f.family.clone(), cell, why: LawWhy::Unstated });
            }
        }
    }
    out
}

/// The [`SeatLaw`] cells the Constitution's text states and no table carries, at this pin: one fixed value for every
/// adopter (the reference's `models/causal_kernel/seat.py` constants, which every fixture's law carries). The table
/// cells (`policy`, `acts`, `removal_floor`) are left empty: [`law_from_tables`] fills those and starts from this, so
/// a caller builds the whole law with no table of its own.
/// - `depth` 5: a delegation chain is at most five links (CC 3.4.7).
/// - `duties`: `moderate`, `review`, `slash`, `takedown` (CC 4.5.4).
/// - `holds`: a duty seat holds `member` and every duty at zero hops; a founder (an infrastructure community's
///   operator, CC 3.2 T7) holds `member`; an owner holds `steward`.
/// - `confers`: the duty holders confer `duty` and each duty over the same object (CC 4.5.4); an owner confers
///   `resolve_deferral` (CC 4.3, a seat over its agent's deferrals; `resolve_deferral:{domain}` by narrowing),
///   `infra:attest`, `operator`; a self confers `resolve_deferral`, `takedown`, `author`, `custodian`, `operator`; a
///   trust root confers `attest`, `infra:attest`, `assure:age`, `assure:capacity`, `infra:attest_assurance`,
///   `infra:detect` over its holder's own key (CC 3.4.7).
/// - `ends`: an owner ends its own owner seat (CC 2.4.1.1: the owner's revocation ends the owner-binding).
/// - `final_scopes`: `registered`, `member`, `agent` (CC 2.4.1.1: a revocation is never withdrawn; CC 3.1.3.2: a
///   removed room key is not seated again).
/// - `roster_seats`: `member`, `agent`, `node` (the seats the roster's own count places, CC 3.1.3.2, CC 3.3.4).
/// - `kinds`: a founding row of scope `member` or `duty` founds a community, `holder` the accord, `self` a self
///   roster, `key` a voice's roster of room keys (pin 85750784's kind `voice`).
pub fn seat_law_text() -> SeatLaw {
    use crate::seat::Over;
    let v = |xs: &[&str]| xs.iter().map(|x| String::from(*x)).collect::<Vec<String>>();
    let duties = ["moderate", "review", "slash", "takedown"];
    let mut law = SeatLaw { duties: v(&duties), depth: 5, ticks_per_second: 1000, ..SeatLaw::default() };
    law.holds.insert("duty".into(), v(&["member", "moderate", "review", "slash", "takedown"]));
    law.holds.insert("founder".into(), v(&["member"]));
    law.holds.insert("owner".into(), v(&["steward"]));
    law.confers.insert("duty".into(), (v(&["duty", "moderate", "review", "slash", "takedown"]), Over::Same));
    law.confers.insert("owner".into(), (v(&["resolve_deferral", "infra:attest", "operator"]), Over::Same));
    law.confers
        .insert("self".into(), (v(&["resolve_deferral", "takedown", "author", "custodian", "operator"]), Over::Same));
    law.confers.insert(
        "root".into(),
        (
            v(&["attest", "infra:attest", "assure:age", "assure:capacity", "infra:attest_assurance", "infra:detect"]),
            Over::Holder,
        ),
    );
    law.ends.insert("owner".into(), v(&["owner"]));
    law.final_scopes = v(&["registered", "member", "agent"]);
    law.roster_seats = v(&["member", "agent", "node"]);
    for (scope, kind) in [
        ("member", CommunityKind::Community),
        ("duty", CommunityKind::Community),
        ("holder", CommunityKind::Accord),
        ("self", CommunityKind::SelfRoster),
        ("key", CommunityKind::Voice),
    ] {
        law.kinds.insert(scope.into(), kind);
    }
    law
}

/// The count CC states for a family whose enact cell is not its seat count: CC 4.5.4 (iv) for `duty_confer` and
/// `duty_withdraw` (over the duty holders, the other duty holders); CC 4.5.13 for `moderation_overturn` (the members'
/// check as a counted row).
fn stated_count(family: &str) -> Option<Policy> {
    match family {
        "duty_confer" => Some(Policy::DutyConfer),
        "duty_withdraw" => Some(Policy::DutyWithdraw),
        "moderation_overturn" => Some(Policy::Lift),
        _ => None,
    }
}

/// The whole [`SeatLaw`]: the cells the text states ([`seat_law_text`]) and the cells the tables state; or every cell
/// that stops the tables.
///
/// - `policy`, per family: [`Policy::NotACount`] for a family [`held_shut`]; otherwise its `enact_rule` as the
///   reference reads it: a fraction n/d with n < d strictly more than the fraction ([`Policy::Strict`]`(n, d)`;
///   CC 4.5.13: "Enact is met by strictly more than its fraction of the base", the table's decider
///   `enact_votes = n * base // d + 1`), n/n the whole set ([`Policy::AtLeast`]`(n, n)`); `strict_majority`
///   [`Policy::Strict`]`(1, 2)`; `one_of_n` one;
///   `protocol` the room's declared protocol; `ranked_irv` the ranked tally; any other not a count. `duty_confer`,
///   `duty_withdraw` and `moderation_overturn` take the count the text states ([`Policy::DutyConfer`],
///   [`Policy::DutyWithdraw`], [`Policy::Lift`]); `moderator_recall` is [`Policy::Recall`] of its enact fraction and
///   its floor's voices (CC 4.5.13: "more than two thirds of the standing roster ... The floor is two voices");
///   `accord_halt` is [`Policy::Strict`]`(1, 2)` of its cancel cell (its act is the confirmation, ruled 2026-11-28).
/// - `policy`, per protocol, `P:{kind}` (the kind's word before `:`): `strict_majority`, `all` (unanimous),
///   `voices:{m}` (declared: the record's m), `weight:{rubric}` (weighted), `role_at:founder:1` (one).
/// - `acts`: one [`ActRule`] per acts row, each word read by its `from_word`; a policy name must be a family.
/// - `removal_floor`: `community_remove`'s `floor_rule` voices.
pub fn law_from_tables(
    acts: &[ActsRow],
    families: &[PolicyRow],
    protocols: &[ProtocolRow],
) -> Result<SeatLaw, Vec<LawRefusal>> {
    let mut why = Vec::new();
    let mut no = |table: &'static str, row: &str, cell: &'static str, w: LawWhy| {
        why.push(LawRefusal { table, row: row.into(), cell, why: w })
    };
    // the whole law: the text's cells ([`seat_law_text`]), then the cells the tables state
    let mut law = seat_law_text();
    let shut: Vec<String> = held_shut(families).into_iter().map(|r| r.row).collect();
    for f in families {
        let e = &f.enact_rule;
        let p = if shut.contains(&f.family) {
            Policy::NotACount // held shut: no count until the table states its voice
        } else if let Some(p) = stated_count(&f.family) {
            p
        } else if f.family == "accord_halt" {
            // the ruling of 2026-11-28: the act bound to accord_halt is halt_confirm, counted by its cancel cell (`more
            // than 1/2 confirms`), not its enact (`1/N fires`)
            if f.cancel_rule.kind != "strict_majority" {
                no("policy", &f.family, "cancel_rule", LawWhy::Disagrees);
                continue;
            }
            Policy::Strict(1, 2)
        } else if f.family == "moderator_recall" {
            let fl = &f.floor_rule;
            match (e.kind.as_str(), e.num, e.den, fl.kind.as_str(), fl.count) {
                ("fraction", Some(n), Some(d), "voices", Some(c)) => Policy::Recall(n, d, c),
                _ => {
                    no("policy", &f.family, "floor_rule", LawWhy::Disagrees);
                    continue;
                }
            }
        } else {
            match (e.kind.as_str(), e.num, e.den) {
                // strictly more than the fraction; n/n is every member (the decider's votes() reads n >= d so)
                ("fraction", Some(n), Some(d)) if n < d => Policy::Strict(n, d),
                ("fraction", Some(n), Some(d)) => Policy::AtLeast(n, d),
                ("strict_majority", ..) => Policy::Strict(1, 2),
                ("one_of_n", ..) => Policy::One,
                ("protocol", ..) => Policy::Protocol,
                ("ranked_irv", ..) => Policy::Ranked,
                _ => Policy::NotACount,
            }
        };
        law.policy.insert(f.family.clone(), p);
    }
    for p in protocols {
        let name = alloc::format!("P:{}", p.kind.split(':').next().unwrap_or(""));
        let got = match p.rule.as_str() {
            "strict_majority" => Some(Policy::Strict(1, 2)),
            "all" => Some(Policy::Unanimous),
            "role_at:founder:1" => Some(Policy::One),
            r if r.starts_with("voices:") => Some(Policy::Declared),
            r if r.starts_with("weight:") => Some(Policy::Weighted),
            _ => None,
        };
        match got {
            Some(g) => {
                law.policy.insert(name, g);
            }
            None => no("protocols", &p.kind, "rule", LawWhy::Unknown),
        }
    }
    let mut rules = Vec::new();
    let mut seen: Vec<(&str, &str, &str)> = Vec::new();
    for a in acts {
        let key = alloc::format!("{}|{}|{}", a.act, a.scope, a.community_kind);
        let act = Act::from_word(&a.act);
        let scope = ScopeClass::from_word(&a.scope);
        let kind = CommunityKind::from_word(&a.community_kind);
        let choice = Choice::from_word(&a.choice);
        for (cell, ok) in [
            ("act", act.is_some()),
            ("scope", scope.is_some()),
            ("community_kind", kind.is_some()),
            ("choice", choice.is_some()),
        ] {
            if !ok {
                no("acts", &key, cell, LawWhy::Unknown);
            }
        }
        let k = (a.act.as_str(), a.scope.as_str(), a.community_kind.as_str());
        if seen.contains(&k) {
            no("acts", &key, "act", LawWhy::Duplicate);
        }
        seen.push(k);
        let policies: Vec<String> = a.policy.split('|').map(String::from).collect();
        for p in &policies {
            for q in p.split('&') {
                if !families.iter().any(|f| f.family == q) {
                    no("acts", &key, "policy", LawWhy::NoRow);
                }
            }
        }
        if let (Some(act), Some(scope), Some(kind), Some(choice)) = (act, scope, kind, choice) {
            rules.push(ActRule { act, scope, kind, policies, choice });
        }
    }
    law.acts = Some(rules);
    let rf = families.iter().find(|f| f.family == "community_remove").map(|f| &f.floor_rule);
    match rf {
        Some(r) if r.kind == "voices" && r.count.is_some() => law.removal_floor = r.count.unwrap_or(0) as usize,
        _ => no("policy", "community_remove", "floor_rule", LawWhy::Unknown),
    }
    if why.is_empty() {
        Ok(law)
    } else {
        Err(why)
    }
}
