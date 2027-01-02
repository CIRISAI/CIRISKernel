//! Differential (kernel 0.9.0): lines 8 and 16 of a manifest row by the conferral-end rules (`manifest::ends` over
//! `standing::answers`) against `models/causal_kernel/check_manifest_ends.py` `ends_model` (fixture `manifest_ends.json`)
//! over every small world of one row, its grant's end, its receipts and a re-binding, the rows as listed and reversed.
//! CC ruled (2026-12-22) that the kernel's reading is the text's: the page's earlier flat reading is a planted break of the
//! model, not a reading here.

use crate::common;
use ciris_kernel::conferral::{Role, Standing, Who, DEPUTY_DEPTH};
use ciris_kernel::manifest::ends;
use ciris_kernel::standing::{Kind, StandingRow};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug)]
struct SRow {
    id: String,
    kind: Kind,
    signer: String,
    names: Vec<String>,
    head: Option<String>,
    on: Option<String>,
    owner: Option<String>,
    via: Option<String>,
    sub_delegation: bool,
    // an acceptance's refs.also.cites, where the row states them (N7)
    cites: Option<Vec<String>>,
    // a binding's node, where the row states it
    node: Option<String>,
    // a binding the key has not cosigned
    half: bool,
}

impl StandingRow for SRow {
    type Id = String;
    type Key = String;
    fn cosigned_by_key(&self) -> bool {
        !self.half
    }
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> Kind {
        self.kind
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn head(&self) -> Option<&String> {
        self.head.as_ref()
    }
    fn on(&self) -> Option<&String> {
        self.on.as_ref()
    }
    fn owner(&self) -> Option<&String> {
        self.owner.as_ref()
    }
    fn via(&self) -> Option<&String> {
        self.via.as_ref()
    }
    fn sub_delegation(&self) -> bool {
        self.sub_delegation
    }
    fn cites(&self) -> Option<&[String]> {
        self.cites.as_deref()
    }
    fn node(&self) -> Option<&String> {
        self.node.as_ref()
    }
}

fn row(j: &J) -> SRow {
    let opt = |k: &str| j.get(k).and_then(|v| v.opt_s());
    SRow {
        id: j.at("id").s().to_string(),
        kind: match j.at("kind").s() {
            "bundle" => Kind::Bundle,
            "binding" => Kind::Binding,
            "acceptance" => Kind::Acceptance,
            "act" => Kind::Act,
            "end" => Kind::GrantEnd,
            "receipt" => Kind::Receipt,
            k => panic!("kind {k}"),
        },
        signer: j.at("signer").s().to_string(),
        names: j.at("names").strs(),
        head: opt("head"),
        on: opt("on"),
        owner: opt("owner"),
        via: opt("via"),
        sub_delegation: j.get("sub_delegation").is_some_and(|x| x.b()),
        cites: j.get("cites").map(|x| x.strs()),
        node: opt("node"),
        half: j.at("kind").s() == "binding" && j.at("half").b(), // stated for every binding (CIRISKernel#182)
    }
}

// who a key is to the grant: the count confers it, the node holds it
#[allow(clippy::ptr_arg)] // the key type is String
fn role(k: &String) -> Role {
    match k.as_str() {
        "count" => Role::Conferrer,
        "N" => Role::Grantee,
        _ => Role::Other,
    }
}

/// The causal past by what the held rows name. `hidden` is a row the caller does not hold: a walk that reaches
/// it cannot tell, and says which row it needs.
fn in_past(by: &BTreeMap<&str, &SRow>, hidden: Option<&str>, a: &str, b: &str) -> Result<bool, String> {
    let (mut todo, mut seen, mut need) = (vec![b], BTreeSet::new(), None);
    while let Some(x) = todo.pop() {
        if Some(x) == hidden {
            need = Some(x.to_string());
            continue;
        }
        let Some(r) = by.get(x) else { continue };
        for n in &r.names {
            if n == a {
                return Ok(true);
            }
            if seen.insert(n.as_str()) {
                todo.push(n.as_str());
            }
        }
    }
    need.map_or(Ok(false), Err)
}

#[test]
fn lines_8_and_16_by_the_conferral_end_rules() {
    let fx = fixture("manifest_ends.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("worlds").arr() {
        let rows: Vec<SRow> = c.at("rows").arr().iter().map(row).collect();
        let acks = c.at("acks").strs();
        let want = c.at("want").arr();
        for list in [rows.iter().collect::<Vec<_>>(), rows.iter().rev().collect()] {
            n += 1;
            let by: BTreeMap<&str, &SRow> = list.iter().map(|r| (r.id.as_str(), *r)).collect();
            let st = Standing {
                role: &role,
                other_standing: false,
                who: Who::All,
                reader_acks: &acks,
                deputy_depth: DEPUTY_DEPTH,
            };
            let got = ends(&list, &"x1".to_string(), &st, &|a: &String, b: &String| in_past(&by, None, a, b))
                .expect("one end");
            if (got.grant_withdrawn, got.rebound) != (want[0].b(), want[1].b()) || got.waits_on.is_some() {
                bad += 1;
                eprintln!("{}: got {got:?}, want {want:?}", c.at("name").s());
            }
        }
    }
    report("lines 8 and 16 by the conferral-end rules (check_manifest_ends.py)", n, bad);
    assert_eq!(bad, 0);
}
