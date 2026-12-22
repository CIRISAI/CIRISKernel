//! Differential (kernel 0.9.0): does a manifest row stand (`manifest::stands`) against
//! `models/causal_kernel/manifest.py` (fixture `manifest.json`, written by `check_manifest.py`): every named case
//! (CASES, CC's ten answers, the output fields), the row asked about not held, a deterministic sample of the sweep
//! worlds, and every world of builds that compose. The whole answer is compared: the verdict, the row and token
//! refused, `other`, the sorted waits, `blob_checked`, `signer_granted`, `grant`, `acceptance` and `supersedes`.
//! And the words of the answers, by hand.

mod common;
use ciris_kernel::manifest::{
    count_of, grant_end, owner_of_identity, replies, stands, Acceptance, Answer, Blob, Count, Decline, Descent, Grant,
    GrantEnd, Granted, Kind, ManifestRow, OwnerOf, Part, Replies, Reply, Shape, Token, Verdict, View, WaitPart,
    Withdrawal,
};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

struct MRow {
    id: String,
    kind: Kind,
    signer: String,
    project: Option<String>,
    version: Option<String>,
    target: String,
    head: String,
    stands_on: Option<String>,
    cites: Vec<String>,
    desc: String,
    supersedes: Option<String>,
    blob: Blob,
    manifest_size: u64,
    manifest_hash: Vec<u8>,
    evidence_refs: Vec<Vec<u8>>,
}

impl ManifestRow for MRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> Kind {
        self.kind
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn project(&self) -> Option<&str> {
        self.project.as_deref()
    }
    fn version(&self) -> Option<&str> {
        self.version.as_deref()
    }
    fn target(&self) -> &str {
        &self.target
    }
    fn head(&self) -> String {
        self.head.clone()
    }
    fn stands_on(&self) -> Option<String> {
        self.stands_on.clone()
    }
    fn cites(&self) -> Vec<String> {
        self.cites.clone()
    }
    fn supersedes(&self) -> Option<String> {
        self.supersedes.clone()
    }
    fn same_descriptor(&self, other: &Self) -> bool {
        self.desc == other.desc
    }
    fn manifest_size(&self) -> u64 {
        self.manifest_size
    }
    fn manifest_hash(&self) -> &[u8] {
        &self.manifest_hash
    }
    fn evidence_refs(&self) -> Vec<&[u8]> {
        self.evidence_refs.iter().map(|d| d.as_slice()).collect()
    }
}

struct World {
    rows: BTreeMap<String, MRow>,
    other: BTreeSet<String>,
    incomplete: BTreeSet<String>,
    waits_on: BTreeMap<String, Vec<String>>,
    withdraws: BTreeMap<String, Vec<Withdrawal>>,
    grants: BTreeMap<String, Grant<String, String>>,
    accs: BTreeMap<String, Acceptance<String>>,
    declines: BTreeMap<String, Vec<Decline>>,
    descent: BTreeMap<(String, String), Descent>,
}

impl View for World {
    type Row = MRow;
    fn row(&self, id: &String) -> Option<&MRow> {
        self.rows.get(id)
    }
    fn slot_rows(&self, m: &MRow) -> Vec<&MRow> {
        self.rows.values().filter(|r| r.kind == m.kind && r.signer == m.signer).collect()
    }
    fn superseders(&self, id: &String) -> Vec<&MRow> {
        self.rows.values().filter(|r| r.supersedes.as_ref() == Some(id)).collect()
    }
    fn held_other(&self, id: &String) -> bool {
        self.other.contains(id)
    }
    fn complete(&self, part: Part) -> bool {
        let name = match part {
            Part::Slot => "slot",
            Part::Withdrawals => "withdrawals",
            Part::Grants => "grants",
            Part::Answers => "answers",
            Part::Bindings => "bindings",
            Part::Receipts => "receipts",
        };
        !self.incomplete.contains(name)
    }
    fn waits_on(&self, m: &String) -> Vec<String> {
        self.waits_on.get(m).cloned().unwrap_or_default()
    }
    fn withdrawals(&self, id: &String) -> Vec<Withdrawal> {
        self.withdraws.get(id).cloned().unwrap_or_default()
    }
    fn blob(&self, id: &String) -> Blob {
        self.rows.get(id).map(|r| r.blob.clone()).unwrap_or(Blob::NotHeld)
    }
    fn acceptance(&self, _m: &String, id: &String) -> Option<Acceptance<String>> {
        self.accs.get(id).cloned()
    }
    fn grant(&self, _m: &String, id: &String) -> Option<Grant<String, String>> {
        self.grants.get(id).cloned()
    }
    fn declines(&self, _m: &String, grant: &String) -> Vec<Decline> {
        self.declines.get(grant).cloned().unwrap_or_default()
    }
    fn descent(&self, head: &String, bundle: &String) -> Descent {
        self.descent.get(&(head.clone(), bundle.clone())).copied().unwrap_or(Descent::HeadNotHeld)
    }
}

fn flag(j: &J, k: &str, default: bool) -> bool {
    match j.get(k) {
        Some(J::Bool(b)) => *b,
        _ => default,
    }
}

fn blob_of(j: &J) -> Blob {
    if j.is_null() {
        return Blob::NotHeld;
    }
    if !flag(j, "read", true) {
        return Blob::Unread;
    }
    Blob::Held {
        len: j.at("len").i() as u64,
        digest: j.at("digest").s().as_bytes().to_vec(),
        codec: j.get("codec").and_then(|f| f.opt_s()).map(|s| &*Box::leak(s.into_boxed_str())),
        project: j.get("project").and_then(|f| f.opt_s()),
        version: j.get("version").and_then(|f| f.opt_s()),
        target: j.get("target").and_then(|f| f.opt_s()),
    }
}

fn row_of(j: &J) -> MRow {
    MRow {
        id: j.at("id").s().to_string(),
        kind: match j.at("kind").s() {
            "build" => Kind::Build,
            "tree" => Kind::Tree,
            "approval" => Kind::Approval,
            k => panic!("kind {k}"),
        },
        signer: j.at("signer").s().to_string(),
        project: j.at("project").opt_s(),
        version: j.at("version").opt_s(),
        target: j.at("target").s().to_string(),
        head: j.at("head").s().to_string(),
        stands_on: j.at("stands_on").opt_s(),
        cites: j.at("cites").strs(),
        desc: j.at("desc").s().to_string(),
        supersedes: j.at("supersedes").opt_s(),
        blob: blob_of(j.at("blob")),
        manifest_size: j.get("manifest_size").map(|x| x.i() as u64).unwrap_or(0),
        manifest_hash: j.get("manifest_hash").and_then(|x| x.opt_s()).unwrap_or_default().into_bytes(),
        evidence_refs: j
            .get("evidence_refs")
            .map(|x| x.strs())
            .unwrap_or_default()
            .into_iter()
            .map(String::into_bytes)
            .collect(),
    }
}

fn world_of(j: &J) -> World {
    let rows = j.at("rows").arr().iter().map(row_of).map(|r| (r.id.clone(), r)).collect();
    let incomplete = match j.get("complete") {
        Some(J::Obj(m)) => m.iter().filter(|(_, v)| matches!(v, J::Bool(false))).map(|(k, _)| k.clone()).collect(),
        _ => BTreeSet::new(),
    };
    let withdraws = match j.get("withdraws") {
        Some(J::Obj(m)) => m
            .iter()
            .map(|(k, v)| {
                let ws = v
                    .arr()
                    .iter()
                    .map(|x| match x.s() {
                        "stands" => Withdrawal::Stands,
                        "no" => Withdrawal::No,
                        "waits" => Withdrawal::Waits,
                        w => panic!("withdrawal {w}"),
                    })
                    .collect();
                (k.clone(), ws)
            })
            .collect(),
        _ => BTreeMap::new(),
    };
    let grants = j
        .at("grants")
        .obj()
        .iter()
        .map(|(k, g)| {
            let count = match g.at("count").s() {
                "met" => Count::Met,
                "short" => Count::Short,
                "no_voice" => Count::NoVoice,
                "voices_not_in_force" => Count::VoicesNotInForce,
                "scope_not_in_force" => Count::ScopeNotInForce,
                "bundle_not_held" => Count::BundleNotHeld,
                c => panic!("count {c}"),
            };
            let projects = if g.at("projects").is_null() { None } else { Some(g.at("projects").strs()) };
            (
                k.clone(),
                Grant {
                    sub: g.at("sub").s().to_string(),
                    scope: g.at("scope").strs(),
                    projects,
                    bundles: g.at("bundles").strs(),
                    withdrawn: g.at("withdrawn").b(),
                    withdrawal_waits: flag(g, "withdrawal_waits", false),
                    count,
                },
            )
        })
        .collect();
    let accs = j
        .at("acceptances")
        .obj()
        .iter()
        .map(|(k, a)| {
            let shape = match a.at("shape").s() {
                "ok" => Shape::Ok,
                "acceptance_other_grantee" => Shape::OtherGrantee,
                "acceptance_other_scope" => Shape::OtherScope,
                s => panic!("shape {s}"),
            };
            let owner_of = match a.at("owner_of").s() {
                "ok" => OwnerOf::Ok,
                "acceptance_by_grantee" => OwnerOf::ByGrantee,
                "acceptance_other_binding" => OwnerOf::OtherBinding,
                "owner_binding_other_key" => OwnerOf::OtherKey,
                "acceptance_not_by_owner" => OwnerOf::NotByOwner,
                "grantee_has_no_owner" => OwnerOf::NoOwner,
                "binding_not_held" => OwnerOf::BindingNotHeld,
                s => panic!("owner_of {s}"),
            };
            (
                k.clone(),
                Acceptance {
                    answers: a.at("answers").s().to_string(),
                    shape,
                    owner_of,
                    withdrawn: a.at("withdrawn").b(),
                    rebound: a.at("rebound").b(),
                    withdrawal_waits: flag(a, "withdrawal_waits", false),
                },
            )
        })
        .collect();
    let declines = match j.get("declines") {
        Some(J::Obj(m)) => m
            .iter()
            .map(|(k, v)| {
                (
                    k.clone(),
                    v.arr()
                        .iter()
                        .map(|d| Decline {
                            by_owner: d.at("by_owner").b(),
                            stands: d.at("stands").b(),
                            waits: flag(d, "waits", false),
                        })
                        .collect(),
                )
            })
            .collect(),
        _ => BTreeMap::new(),
    };
    let descent = j
        .at("descent")
        .arr()
        .iter()
        .map(|t| {
            let t = t.arr();
            let d = match t[2].s() {
                "yes" => Descent::Yes,
                "no" => Descent::No,
                "head_not_held" => Descent::HeadNotHeld,
                "count_not_met" => Descent::CountNotMet,
                s => panic!("descent {s}"),
            };
            ((t[0].s().to_string(), t[1].s().to_string()), d)
        })
        .collect();
    World {
        rows,
        other: j.get("other").map(|o| o.str_set()).unwrap_or_default(),
        incomplete,
        waits_on: match j.get("waits_on") {
            Some(J::Obj(m)) => m.iter().map(|(k, v)| (k.clone(), v.strs())).collect(),
            _ => BTreeMap::new(),
        },
        withdraws,
        grants,
        accs,
        declines,
        descent,
    }
}

fn opt(o: &Option<String>) -> String {
    match o {
        Some(s) => format!("{s:?}"),
        None => "-".to_string(),
    }
}

fn granted(g: Granted) -> &'static str {
    match g {
        Granted::Yes => "yes",
        Granted::No => "no",
        Granted::Waits => "waits",
    }
}

fn render(a: &Answer<String>) -> String {
    let (answer, row, token, other, waits) = match &a.verdict {
        Verdict::Stands => ("stands", None, None, None, vec![]),
        Verdict::Refused { row, token, other } => {
            ("refused", Some(row.clone()), Some(token.as_str().to_string()), other.clone(), vec![])
        }
        Verdict::Waits(ws) => {
            ("waits", None, None, None, ws.iter().map(|w| (w.part.as_str().to_string(), w.id.clone())).collect())
        }
    };
    format!(
        "{answer} row={} token={} other={} waits={waits:?} blob_checked={} signer_granted={} grant={} acceptance={} supersedes={}",
        opt(&row),
        opt(&token),
        opt(&other),
        a.blob_checked,
        granted(a.signer_granted),
        opt(&a.grant),
        opt(&a.acceptance),
        opt(&a.supersedes)
    )
}

fn render_want(w: &J) -> String {
    let waits: Vec<(String, String)> =
        w.at("waits").arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].s().to_string())).collect();
    format!(
        "{} row={} token={} other={} waits={waits:?} blob_checked={} signer_granted={} grant={} acceptance={} supersedes={}",
        w.at("answer").s(),
        opt(&w.at("row").opt_s()),
        opt(&w.at("token").opt_s()),
        opt(&w.at("other").opt_s()),
        w.at("blob_checked").b(),
        w.at("signer_granted").s(),
        opt(&w.at("grant").opt_s()),
        opt(&w.at("acceptance").opt_s()),
        opt(&w.at("supersedes").opt_s())
    )
}

fn replay(list: &J, name: &str) {
    let (mut n, mut bad) = (0, 0);
    for c in list.arr() {
        n += 1;
        let world = world_of(c.at("world"));
        let got = render(&stands(&c.at("mid").s().to_string(), &world));
        let want = render_want(c.at("want"));
        if got != want {
            bad += 1;
            if bad <= 20 {
                eprintln!("{}: got\n  {got}\nwant\n  {want}", c.at("name").s());
            }
        }
    }
    report(name, n, bad);
    assert_eq!(bad, 0, "{name}");
}

#[test]
fn does_a_manifest_row_stand() {
    let f = fixture("manifest.json");
    replay(f.at("cases"), "does a manifest row stand (check_manifest.py case table)");
}

#[test]
fn does_a_manifest_row_stand_over_a_sample_of_worlds() {
    let f = fixture("manifest.json");
    replay(f.at("sweep"), "does a manifest row stand (check_manifest.py sweep sample)");
}

#[test]
fn builds_that_compose() {
    let f = fixture("manifest.json");
    replay(f.at("cites"), "does a manifest row stand, builds that compose (check_manifest.py cite worlds)");
}

#[test]
fn the_words_of_the_answers() {
    // the waits are sorted by their words: the order the variants are declared in is the order of the words
    let all = [
        WaitPart::Acceptance,
        WaitPart::Binding,
        WaitPart::Blob,
        WaitPart::BoundAnswers,
        WaitPart::BoundBindings,
        WaitPart::BoundGrants,
        WaitPart::BoundReceipts,
        WaitPart::BoundSlot,
        WaitPart::BoundWithdrawals,
        WaitPart::Cited,
        WaitPart::Grant,
        WaitPart::GrantCount,
        WaitPart::GrantResolve,
        WaitPart::GrantWithdrawal,
        WaitPart::Head,
        WaitPart::Past,
        WaitPart::Row,
        WaitPart::Withdrawal,
    ];
    let words: Vec<&str> = all.iter().map(|w| w.as_str()).collect();
    let mut sorted = words.clone();
    sorted.sort();
    assert_eq!(words, sorted, "the variants are declared in the order of their words");
    assert!(all.windows(2).all(|p| p[0] < p[1]), "the derived order is the order of the words");
    // the tokens are the verdict table's, exactly
    let tokens = [
        (Token::Withdrawn, "build_manifest_withdrawn"),
        (Token::Superseded, "build_manifest_superseded"),
        (Token::Equivocation, "build_manifest_equivocation"),
        (Token::StandsOnNothing, "build_row_stands_on_nothing"),
        (Token::OtherGrantee, "grant_other_grantee"),
        (Token::OutOfRole, "pipeline_grant_out_of_role"),
        (Token::ScopeNotGranted, "build_manifest_scope_not_granted"),
        (Token::ProjectNotGranted, "build_manifest_project_not_granted"),
        (Token::GrantWithdrawn, "grant_withdrawn"),
        (Token::OtherHead, "build_row_other_head"),
        (Token::Contested, "grant_contested"),
        (Token::Declined, "grant_declined"),
        (Token::AcceptanceOtherGrant, "acceptance_other_grant"),
        (Token::AcceptanceOtherGrantee, "acceptance_other_grantee"),
        (Token::AcceptanceByGrantee, "acceptance_by_grantee"),
        (Token::AcceptanceNotByOwner, "acceptance_not_by_owner"),
        (Token::AcceptanceOtherScope, "acceptance_other_scope"),
        (Token::AcceptanceWithdrawn, "acceptance_withdrawn"),
        (Token::AcceptanceOtherBinding, "acceptance_other_binding"),
        (Token::OwnerBindingOtherKey, "owner_binding_other_key"),
        (Token::GranteeHasNoOwner, "grantee_has_no_owner"),
        (Token::DescriptorMismatch, "build_manifest_descriptor_mismatch"),
        (Token::Codec("file_manifest_unsorted"), "file_manifest_unsorted"),
    ];
    let bad = tokens.iter().filter(|(t, w)| t.as_str() != *w).count();
    report("the words of a manifest answer (hand-written)", tokens.len() + all.len(), bad);
    assert_eq!(bad, 0);
    // the family tokens of the three kinds
    assert_eq!(Kind::Build.family(), "provenance:build_manifest");
    assert_eq!(Kind::Tree.family(), "provenance:file_manifest");
    assert_eq!(Kind::Approval.family(), "agent_files:build");
}

#[test]
fn a_grants_count_from_the_roots_answer() {
    // `count_of` maps `Root::grant_in_force`'s answer to the count input; the table is `manifest.py`'s `count_of`
    let f = fixture("manifest.json");
    let (mut n, mut bad) = (0, 0);
    for c in f.at("count_of").arr() {
        n += 1;
        let r: Result<(), &'static str> = match c.at("reason").opt_s() {
            None => Ok(()),
            Some(s) => Err(Box::leak(s.into_boxed_str())),
        };
        let want = match c.at("want").opt_s().as_deref() {
            None => None,
            Some("met") => Some(Count::Met),
            Some("short") => Some(Count::Short),
            Some("no_voice") => Some(Count::NoVoice),
            Some("voices_not_in_force") => Some(Count::VoicesNotInForce),
            Some("scope_not_in_force") => Some(Count::ScopeNotInForce),
            Some("bundle_not_held") => Some(Count::BundleNotHeld),
            Some(w) => panic!("count {w}"),
        };
        let got = count_of(r);
        if got != want {
            bad += 1;
            eprintln!("count_of {r:?}: got {got:?}, want {want:?}");
        }
    }
    report("a grant's count from the root's answer (check_manifest.py count_of)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_grants_end_from_its_withdrawals() {
    // `grant_end` over the answers of `Root::withdrawal_counts`; the table is `manifest.py`'s `grant_end`
    use ciris_kernel::root::WithdrawalCount as W;
    let f = fixture("manifest.json");
    let (mut n, mut bad) = (0, 0);
    for c in f.at("grant_end").arr() {
        n += 1;
        let answers: Vec<W> = c
            .at("answers")
            .strs()
            .iter()
            .map(|a| match a.as_str() {
                "counts" => W::Counts,
                "waits" => W::Waits("w"),
                "nothing" => W::Nothing("n"),
                other => panic!("answer {other}"),
            })
            .collect();
        let want = match c.at("want").s() {
            "counted" => GrantEnd::Counted,
            "waits" => GrantEnd::Waits,
            "none" => GrantEnd::None,
            other => panic!("end {other}"),
        };
        let got = grant_end(&answers);
        if got != want {
            bad += 1;
            eprintln!("grant_end {answers:?}: got {got:?}, want {want:?}");
        }
    }
    report("a grant's end from its withdrawals (check_manifest.py grant_end)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_replies_of_a_grant() {
    // lines 12 to 14 from rows: `replies`, against `manifest.py`'s `replies`
    let f = fixture("manifest.json");
    let ws = |j: &J| -> Vec<Withdrawal> {
        j.strs()
            .iter()
            .map(|w| match w.as_str() {
                "stands" => Withdrawal::Stands,
                "no" => Withdrawal::No,
                "waits" => Withdrawal::Waits,
                other => panic!("withdrawal {other}"),
            })
            .collect()
    };
    let (mut n, mut bad) = (0, 0);
    for c in f.at("replies").arr() {
        n += 1;
        let acc = c.at("acceptance");
        let owner = c.at("owner").opt_s();
        let decs: Vec<Reply<String>> = c
            .at("declines")
            .arr()
            .iter()
            .map(|d| Reply { signer: d.at("signer").s().to_string(), withdrawals: ws(d.at("withdrawals")) })
            .collect();
        let got = replies(
            &c.at("grantee").s().to_string(),
            &acc.at("sub").s().to_string(),
            &ws(acc.at("withdrawals")),
            owner.as_ref(),
            &decs,
        );
        let w = c.at("want");
        let want = Replies {
            other_grantee: w.at("other_grantee").b(),
            withdrawn: w.at("withdrawn").b(),
            withdrawal_waits: w.at("withdrawal_waits").b(),
            declines: w
                .at("declines")
                .arr()
                .iter()
                .map(|d| Decline {
                    by_owner: d.at("by_owner").b(),
                    stands: d.at("stands").b(),
                    waits: d.at("waits").b(),
                })
                .collect(),
        };
        if got != want {
            bad += 1;
            eprintln!("replies {}: got {got:?}, want {want:?}", c.at("name").s());
        }
    }
    report("the replies of a grant (check_manifest.py replies)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_owner_of_a_person_key() {
    use ciris_kernel::root::Identity;
    // identity user and not node: no owner-binding binds a person's key (CC 3.1.2.1)
    let cases = [
        (Identity { user: true, node: false }, OwnerOf::NoOwner),
        (Identity { user: false, node: true }, OwnerOf::Ok),
        (Identity { user: true, node: true }, OwnerOf::Ok),
        (Identity { user: false, node: false }, OwnerOf::Ok),
    ];
    let bad = cases.iter().filter(|(i, w)| owner_of_identity(i) != *w).count();
    report("the owner of a person's key (hand-written)", cases.len(), bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_withdrawal_as_the_answer_reads_it() {
    use ciris_kernel::manifest::withdrawal_of;
    use ciris_kernel::withdraws::{kept, Admitted, Refusal};
    // admits' answer -> the input
    let adm: Result<Admitted<u8>, Refusal<u8>> = Ok(Admitted { target: 1, rule: 1 });
    let cases = [
        (adm, Withdrawal::Stands),
        (Err(Refusal::NotAdmitted), Withdrawal::No),
        (Err(Refusal::Kept), Withdrawal::No),
        (Err(Refusal::Wait(7)), Withdrawal::Waits),
    ];
    let mut bad = cases.iter().filter(|(r, w)| withdrawal_of(r) != *w).count();
    // `Kept` cannot arise for a manifest row: none of the three families is kept, whatever selectors are presented
    let none: [&str; 0] = [];
    for family in [
        "provenance:build_manifest:linux-x86_64",
        "provenance:file_manifest:linux-x86_64",
        "agent_files:build:linux-x86_64",
    ] {
        if kept(family, &none) || kept(family, &["author=self"]) {
            bad += 1;
            eprintln!("{family} is kept");
        }
    }
    report("a withdrawal as the answer reads it (hand-written)", cases.len() + 3, bad);
    assert_eq!(bad, 0);
}
