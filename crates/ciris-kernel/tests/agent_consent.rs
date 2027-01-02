//! Differential (kernel 0.12): does an agent act in a room under its owner's trace consent (CC 4.5.4, CC 3.3.1) against
//! `models/causal_kernel/check_agent_consent.py` (fixture `agent_consent.json`): `acts_under` for a row (a grant stands, is revoked and
//! answered, is placed elsewhere or not stated; every exemption by its exact family; the verbs by their targets; an unstated fact waits;
//! a row or a cited row not held waits) and `may_act` for a key at a roster head. Every case is read in the fixture's row orders: the
//! answer is the same in each.

use crate::common;
use ciris_kernel::agent_consent::{
    acts_under, may_act, ActsUnder, AgentConsentRow, Exemption, Fact, GrantPlace, MayAct, Missing, NoConsent, NotBound,
    Verb,
};
use ciris_kernel::consent_state::Party;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::{conclude, kept, Concluded};
use ciris_kernel::seat::{seat_rule, Obj};
use ciris_kernel::window;
use common::*;
use std::collections::BTreeMap;

// what a row of the fixtures states for the agent-consent read: the model's own dict fields
impl AgentConsentRow for TRow {
    fn act_room(&self) -> Option<Obj<String, String>> {
        self.room.clone()
    }
    fn act_verb(&self) -> Option<Verb> {
        match self.m.get("verb") {
            Some(J::Str(v)) if v == "accepts" => Some(Verb::Accepts),
            Some(J::Str(v)) if v == "withdraws" => Some(Verb::Withdraws),
            Some(J::Str(v)) if v == "recants" => Some(Verb::Recants),
            _ => None,
        }
    }
    fn act_targets(&self) -> &[String] {
        &self.targets
    }
    fn grant_placed(&self) -> GrantPlace<String> {
        match self.m.get("placed") {
            Some(J::Str(p)) if p == "commons" => GrantPlace::Commons,
            Some(J::Str(p)) if !p.is_empty() && p != "unknown" => GrantPlace::Room(p.clone()),
            _ => GrantPlace::Unstated,
        }
    }
    fn grant_attested(&self) -> Option<&String> {
        self.stated_key("attested")
    }
    fn key_about(&self) -> Option<&String> {
        self.stated_key("about")
    }
    fn identity_key(&self) -> Option<&String> {
        self.stated_key("identity_key_id")
    }
    fn agent_voice(&self) -> Option<&String> {
        self.stated_key("agent_voice")
    }
}

trait Stated {
    fn stated_key(&self, k: &str) -> Option<&String>;
}
impl Stated for TRow {
    // a key the row states: a non-empty string; null, absent and "" state none
    fn stated_key(&self, k: &str) -> Option<&String> {
        match self.m.get(k) {
            Some(J::Str(s)) if !s.is_empty() => Some(s),
            _ => None,
        }
    }
}

struct Law {
    law: ciris_kernel::seat::SeatLaw,
    windows: BTreeMap<String, window::WindowSpec<i64>>,
}

fn law() -> Law {
    let fx = fixture("seat.json");
    Law { law: law_of(fx.at("law")), windows: windows_of(fx.at("windows")) }
}

// the model's rule: a note, a withdrawal, a recant, a key record, a revocation and an acceptance conclude; the rest as the window and the seat read them
fn concluded<'a>(rows: &'a [TRow], raw: bool, l: &Law) -> Concluded<'a, TRow> {
    if raw {
        // a reader before `kept`: every row is read as held, with the parent it names that is not
        return Concluded::with(Graph::new(rows.iter()), None);
    }
    conclude(
        kept(rows, |_| true),
        |p| {
            if matches!(p.row().kind.as_str(), "note" | "withdraw" | "recant" | "rec" | "revoke" | "accept") {
                return true;
            }
            match window::rule(p, &|w| l.windows.get(w).cloned(), &l.law, &DictCut) {
                Some(v) => v,
                None => seat_rule(p, &l.law, &DictCut, &|_| true),
            }
        },
        None,
    )
}

fn in_order(rows: &[TRow], order: &[String]) -> Vec<TRow> {
    order.iter().map(|id| rows.iter().find(|r| &r.id == id).unwrap_or_else(|| panic!("row {id}")).clone()).collect()
}

fn s(x: &str) -> J {
    J::Str(x.to_string())
}

fn missing(m: &Missing<String, String>) -> String {
    match m {
        Missing::Row(i) => i.clone(),
        Missing::Fact { fact, row } => {
            let name = match fact {
                Fact::Family => "family",
                Fact::Room => "room",
                Fact::Head => "head",
                Fact::Placed => "placed",
                Fact::About => "about",
                Fact::IdentityKeyId => "identity_key_id",
                _ => "other",
            };
            format!("fact:{name}:{row}")
        }
        Missing::Owner(k) => format!("owner:{k}"),
        _ => "other".to_string(),
    }
}

fn acts_word(a: &ActsUnder<String, String>) -> J {
    let pair = |w: &str, x: &str| J::Arr(vec![s(w), s(x)]);
    match a {
        ActsUnder::NotBound(NotBound::SelfRoom) => pair("not_bound", "self"),
        ActsUnder::NotBound(NotBound::NoAgentSeat) => pair("not_bound", "no_agent_seat"),
        ActsUnder::NotBound(NotBound::Exempt(e)) => pair(
            "not_bound",
            match e {
                Exemption::Acceptance => "acceptance",
                Exemption::Withdrawal => "withdrawal",
                Exemption::KeyRows => "key_rows",
                Exemption::ConsentRows => "consent_rows",
                Exemption::ViewConsent => "view_consent",
                Exemption::Encryption => "encryption",
                Exemption::Delivery => "delivery",
                Exemption::Deferral => "deferral",
                Exemption::Capacity => "capacity",
                _ => "other",
            },
        ),
        ActsUnder::Acts(g) => pair("acts", g),
        ActsUnder::Nothing(why) => pair(
            "nothing",
            match why {
                NoConsent::Revoked => "revoked",
                NoConsent::NoGrant => "no_grant",
                NoConsent::NotNamed => "not_named",
                NoConsent::GrantAuthor => "grant_author",
                NoConsent::NotOwner => "not_owner",
                NoConsent::PlacedElsewhere => "placed_elsewhere",
                _ => "other",
            },
        ),
        ActsUnder::Waits(m) => pair("waits", &missing(m)),
        _ => J::Arr(vec![s("other")]),
    }
}

fn may_word(a: &MayAct<String, String>) -> J {
    match a {
        MayAct::Yes(gs) => J::Arr(vec![s("yes"), J::Arr(gs.iter().map(|g| s(g)).collect())]),
        MayAct::NotSeated => J::Arr(vec![s("not_seated")]),
        MayAct::Removed(r) => J::Arr(vec![s("removed"), s(r)]),
        MayAct::Waits(m) => J::Arr(vec![s("waits"), s(&missing(m))]),
        MayAct::Revoked { party, row } => {
            let p = match party {
                Party::Person(k) => J::Arr(vec![s("P"), s(k)]),
                Party::Unresolved(k) => J::Arr(vec![s("U"), s(k)]),
            };
            J::Arr(vec![s("revoked"), p, s(row)])
        }
        MayAct::NoGrant => J::Arr(vec![s("no_grant")]),
        _ => J::Arr(vec![s("other")]),
    }
}

fn refs_of(case: &J) -> BTreeMap<String, String> {
    case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect()
}

#[test]
fn a_row_acts_under_a_consent() {
    let fx = fixture("agent_consent.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let raw = case.at("raw").b();
        for order in case.at("orders").arr() {
            let rs = in_order(&rows, &order.strs());
            let c = concluded(&rs, raw, &l);
            for (id, want) in case.at("want").obj() {
                let got = acts_word(&acts_under(&c, &l.law, &DictCut, id));
                n += 1;
                if &got != want {
                    bad += 1;
                    eprintln!("  {} ({id}): crate {got:?}, model {want:?}", case.at("name").s());
                }
            }
        }
    }
    report("a row acts under a consent (check_agent_consent.py)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_key_may_act_in_a_room() {
    let fx = fixture("agent_consent.json");
    let l = law();
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("may_act").arr() {
        let rows = rows_with_refs(case.at("rows").arr(), &refs_of(case));
        let raw = case.at("raw").b();
        let (key, room) = (case.at("key").s().to_string(), case.at("room").s().to_string());
        let heads = case.at("heads").strs();
        for order in case.at("orders").arr() {
            let rs = in_order(&rows, &order.strs());
            let c = concluded(&rs, raw, &l);
            let got = may_word(&may_act(&c, &l.law, &DictCut, &key, &room, &heads));
            n += 1;
            if &got != case.at("want") {
                bad += 1;
                eprintln!("  {}: crate {got:?}, model {:?}", case.at("name").s(), case.at("want"));
            }
        }
    }
    report("a key may act in a room (check_agent_consent.py)", n, bad);
    assert_eq!(bad, 0);
}
