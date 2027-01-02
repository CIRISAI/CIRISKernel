//! Differential (kernel 0.9.0): does a manifest row stand, END TO END from rows: the adapter `manifest::Held` and its one call
//! `stands_held`, against `models/causal_kernel/check_manifest_rows.py` (fixture `manifest_rows.json`). A world is bundles,
//! grants, a reader and rows (manifest rows, acceptances, owner-bindings, declines, receipts, withdrawals); the model produces
//! every fact by the real function that is its source and judges the answer; the crate does the same through its own
//! `Root::grant_in_force`, `Root::descends`, `Root::withdrawal_counts`, `standing::answers`, `withdraws::admits` and `replies`.
//! Each world is replayed with its rows as listed, reversed and rotated, and every answer must be the model's.

use crate::common;
use ciris_kernel::manifest::{stands_held, Answer, Blob, Held, HeldRow, Kind, ManifestRow, Part, Verdict};
use ciris_kernel::root::{Identity, Reader, Revocation, Root, RootBundle, RootGrant};
use ciris_kernel::standing::{Kind as SKind, StandingRow};
use ciris_kernel::withdraws::{Parties, WithdrawRow};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

// ---- the rows ---------------------------------------------------------------------------------------------------------
struct HRow {
    id: String,
    kind: String,
    signer: String,
    names: Vec<String>,
    on: Option<String>,
    head: Option<String>,
    owner: Option<String>,
    node: Option<String>,
    cites: Option<Vec<String>>,
    withdraws: Option<String>,
    answers: Option<String>,
    sub: Option<String>,
    voices: Vec<String>,
    mkind: String,
    project: Option<String>,
    version: Option<String>,
    target: String,
    stands_on: Option<String>,
    mcites: Vec<String>,
    desc: String,
    supersedes: Option<String>,
    manifest_size: u64,
    manifest_hash: Vec<u8>,
    evidence_refs: Vec<Vec<u8>>,
}

fn hrow(j: &J) -> HRow {
    let opt = |k: &str| j.get(k).and_then(|v| v.opt_s());
    HRow {
        id: j.at("id").s().into(),
        kind: j.at("kind").s().into(),
        signer: j.at("signer").s().into(),
        names: j.get("names").map(|x| x.strs()).unwrap_or_default(),
        on: opt("on"),
        head: opt("head"),
        owner: opt("owner"),
        node: opt("node"),
        cites: j.get("cites").filter(|x| !x.is_null()).map(|x| x.strs()),
        withdraws: opt("withdraws"),
        answers: opt("answers"),
        sub: opt("sub"),
        voices: j.get("voices").filter(|x| !x.is_null()).map(|x| x.strs()).unwrap_or_default(),
        mkind: opt("mkind").unwrap_or_default(),
        project: opt("project"),
        version: opt("version"),
        target: opt("target").unwrap_or_default(),
        stands_on: opt("stands_on"),
        mcites: j.get("mcites").map(|x| x.strs()).unwrap_or_default(),
        desc: opt("desc").unwrap_or_default(),
        supersedes: opt("supersedes"),
        manifest_size: j.get("manifest_size").map(|x| x.i() as u64).unwrap_or(0),
        manifest_hash: opt("manifest_hash").unwrap_or_default().into_bytes(),
        evidence_refs: j
            .get("evidence_refs")
            .map(|x| x.strs())
            .unwrap_or_default()
            .into_iter()
            .map(String::into_bytes)
            .collect(),
    }
}

impl ManifestRow for HRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> Kind {
        match self.mkind.as_str() {
            "build" => Kind::Build,
            "tree" => Kind::Tree,
            "installer" => Kind::Installer,
            _ => Kind::Approval,
        }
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
        self.head.clone().unwrap_or_default()
    }
    fn stands_on(&self) -> Option<String> {
        self.stands_on.clone()
    }
    fn cites(&self) -> Vec<String> {
        self.mcites.clone()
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

impl StandingRow for HRow {
    type Id = String;
    type Key = String;
    // these rows are the model's `check_manifest_rows.py` cases, in which every binding is one the key cosigned
    fn cosigned_by_key(&self) -> bool {
        true
    }
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> SKind {
        match self.kind.as_str() {
            "manifest" => SKind::Act,
            "binding" => SKind::Binding,
            "acceptance" => SKind::Acceptance,
            "end" => SKind::GrantEnd,
            "receipt" => SKind::Receipt,
            "bundle" => SKind::Bundle,
            _ => SKind::Other,
        }
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn head(&self) -> Option<&String> {
        self.head.as_ref()
    }
    fn on(&self) -> Option<&String> {
        if self.kind == "manifest" {
            self.stands_on.as_ref()
        } else {
            self.on.as_ref()
        }
    }
    fn owner(&self) -> Option<&String> {
        self.owner.as_ref()
    }
    fn cites(&self) -> Option<&[String]> {
        self.cites.as_deref()
    }
    fn node(&self) -> Option<&String> {
        self.node.as_ref()
    }
}

impl WithdrawRow for HRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn head(&self) -> Option<&String> {
        self.head.as_ref()
    }
}

impl HeldRow for HRow {
    fn is_manifest(&self) -> bool {
        self.kind == "manifest"
    }
    fn withdraws(&self) -> Option<&String> {
        self.withdraws.as_ref()
    }
    fn is_decline(&self) -> bool {
        self.kind == "decline"
    }
    fn sub(&self) -> Option<&String> {
        self.sub.as_ref()
    }
    fn answers(&self) -> Option<&String> {
        self.answers.as_ref()
    }
    fn voices(&self) -> Vec<&String> {
        self.voices.iter().collect()
    }
}

// ---- the root ---------------------------------------------------------------------------------------------------------
struct TB {
    id: String,
    family: String,
    version: u64,
    prev: Vec<String>,
    holders: Vec<String>,
    seats: Vec<String>,
    charter: String,
    duties: Vec<String>,
    sub: Vec<String>,
    names: Vec<String>,
    iat: u64,
    recovery: Vec<(String, String)>,
    recovers: Option<(String, String)>,
    rotates: Vec<(String, String)>,
    stmts: Vec<(String, u64)>,
    settles: Option<String>,
}

impl RootBundle for TB {
    type Id = String;
    type Key = String;
    type Word = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &String {
        &self.family
    }
    fn version(&self) -> u64 {
        self.version
    }
    fn prev(&self) -> &[String] {
        &self.prev
    }
    fn holders(&self) -> &[String] {
        &self.holders
    }
    fn seats(&self) -> &[String] {
        &self.seats
    }
    fn charter(&self) -> &String {
        &self.charter
    }
    fn duties(&self) -> &[String] {
        &self.duties
    }
    fn sub_delegation(&self) -> &[String] {
        &self.sub
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn recovery(&self) -> &[(String, String)] {
        &self.recovery
    }
    fn settles(&self) -> Option<&String> {
        self.settles.as_ref()
    }
    fn recovers(&self) -> Option<(&String, &String)> {
        self.recovers.as_ref().map(|(a, b)| (a, b))
    }
    fn rotates(&self) -> &[(String, String)] {
        &self.rotates
    }
    fn iat(&self) -> u64 {
        self.iat
    }
    fn statements(&self) -> &[(String, u64)] {
        &self.stmts
    }
}

struct TGrant {
    id: String,
    names: Vec<String>,
    bundles: Vec<String>,
    to: String,
    scope: String,
    signers: Vec<String>,
    duty: String,
    scopes: Vec<String>,
    projects: Option<Vec<String>>,
}

impl ciris_kernel::Row for TGrant {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn signer(&self) -> &String {
        self.signers.first().unwrap_or(&self.to)
    }
}

impl RootGrant for TGrant {
    type Word = String;
    fn is_grant(&self) -> bool {
        true
    }
    fn bundles(&self) -> &[String] {
        &self.bundles
    }
    fn to(&self) -> &String {
        &self.to
    }
    fn scope(&self) -> &String {
        &self.scope
    }
    fn signers(&self) -> &[String] {
        &self.signers
    }
    fn duty(&self) -> &String {
        &self.duty
    }
    fn scopes(&self) -> &[String] {
        &self.scopes
    }
    fn projects(&self) -> Option<&[String]> {
        self.projects.as_deref()
    }
}

fn pair(j: &J) -> (String, String) {
    let a = j.arr();
    (a[0].s().to_string(), a[1].s().to_string())
}

fn bundles(j: &J) -> Vec<TB> {
    j.arr()
        .iter()
        .map(|b| TB {
            id: b.at("id").s().into(),
            family: b.at("family").s().into(),
            version: b.at("version").i() as u64,
            prev: b.at("prev").strs(),
            holders: b.at("holders").strs(),
            seats: b.at("seats").strs(),
            charter: b.at("charter").s().into(),
            duties: b.at("duties").strs(),
            sub: b.get("sub_delegation").filter(|x| !x.is_null()).map(|x| x.strs()).unwrap_or_default(),
            names: b.get("names").filter(|x| !x.is_null()).map(|x| x.strs()).unwrap_or_default(),
            iat: b.at("iat").i() as u64,
            recovery: b.at("recovery").arr().iter().map(pair).collect(),
            recovers: b.get("recovers").filter(|x| !x.is_null()).map(pair),
            rotates: b
                .get("rotates")
                .filter(|x| !x.is_null())
                .map(|x| x.arr().iter().map(pair).collect())
                .unwrap_or_default(),
            stmts: b.at("stmts").arr().iter().map(|s| (s.arr()[0].s().to_string(), s.arr()[1].i() as u64)).collect(),
            settles: b.get("settles").and_then(|x| x.opt_s()),
        })
        .collect()
}

fn grants(j: &J) -> Vec<TGrant> {
    j.arr()
        .iter()
        .map(|g| TGrant {
            id: g.at("id").s().into(),
            names: g.get("names").map(|x| x.strs()).unwrap_or_default(),
            bundles: g.at("bundles").strs(),
            to: g.at("to").s().into(),
            scope: g.at("scope").s().into(),
            signers: g.at("signers").strs(),
            duty: g.at("duty").s().into(),
            scopes: g.at("scopes").strs(),
            projects: if g.at("projects").is_null() { None } else { Some(g.at("projects").strs()) },
        })
        .collect()
}

fn reader(j: &J) -> Reader<String, String> {
    Reader {
        anchor: j.get("anchor").and_then(|a| a.opt_s()),
        thumbs: j.get("thumbs").filter(|t| !t.is_null()).map(|t| t.str_set()),
        acks: j.at("acks").strs(),
        after: None,
    }
}

fn blob_of(j: &J) -> Blob {
    if j.is_null() {
        return Blob::NotHeld;
    }
    if matches!(j.get("read"), Some(J::Bool(false))) {
        return Blob::Unread;
    }
    Blob::Held {
        len: j.at("len").i() as u64,
        digest: j.at("digest").s().as_bytes().to_vec(),
        codec: j.get("codec").and_then(|f| f.opt_s()).map(|s| &*Box::leak(s.into_boxed_str())),
        project: j.get("project").and_then(|f| f.opt_s()),
        version: j.get("version").and_then(|f| f.opt_s()),
        target: j.get("target").and_then(|f| f.opt_s()),
        files: None,
        file_digest: None,
    }
}

/// The causal past by what the held rows name.
fn in_past(by: &BTreeMap<&str, &HRow>, a: &str, b: &str) -> Result<bool, String> {
    let (mut todo, mut seen) = (vec![b], BTreeSet::new());
    while let Some(x) = todo.pop() {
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
    Ok(false)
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
    let g = format!("{:?}", a.signer_granted);
    format!(
        "{answer} row={row:?} token={token:?} other={other:?} waits={waits:?} blob_checked={} signer_granted={g} grant={:?} acceptance={:?} supersedes={:?}",
        a.blob_checked, a.grant, a.acceptance, a.supersedes
    )
}

fn render_want(w: &J) -> String {
    let waits: Vec<(String, String)> =
        w.at("waits").arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].s().to_string())).collect();
    let g = match w.at("signer_granted").s() {
        "yes" => "Yes",
        "no" => "No",
        _ => "Waits",
    };
    format!(
        "{} row={:?} token={:?} other={:?} waits={waits:?} blob_checked={} signer_granted={g} grant={:?} acceptance={:?} supersedes={:?}",
        w.at("answer").s(),
        w.at("row").opt_s(),
        w.at("token").opt_s(),
        w.at("other").opt_s(),
        w.at("blob_checked").b(),
        w.at("grant").opt_s(),
        w.at("acceptance").opt_s(),
        w.at("supersedes").opt_s()
    )
}

#[test]
fn does_a_manifest_row_stand_from_rows() {
    let fx = fixture("manifest_rows.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let w = c.at("world");
        let bs = bundles(w.at("bundles"));
        let revs: Vec<Revocation<String, String>> = w
            .at("revokes")
            .arr()
            .iter()
            .map(|r| Revocation {
                key: r.at("key").s().into(),
                by: r.at("by").s().into(),
                bound: r.get("bound").and_then(|b| b.opt_s()),
                past: r.get("past").map(|p| p.strs()).unwrap_or_default(),
                acknowledged_first: r.get("acknowledged_first").map(|p| p.strs()).unwrap_or_default(),
            })
            .collect();
        let gs = grants(w.at("grants"));
        let root = Root::new(&bs, &revs, &gs);
        let rd = reader(w.at("reader"));
        let mut rows: Vec<HRow> = w.at("rows").arr().iter().map(hrow).collect();
        // the bundles of the lineage are rows too (`Kind::Bundle`, naming the bundles they extend)
        for b in &bs {
            rows.push(HRow {
                id: b.id.clone(),
                kind: "bundle".into(),
                signer: "count".into(),
                names: b.prev.clone(),
                on: None,
                head: None,
                owner: None,
                node: None,
                cites: None,
                withdraws: None,
                answers: None,
                sub: None,
                voices: Vec::new(),
                mkind: String::new(),
                project: None,
                version: None,
                target: String::new(),
                stands_on: None,
                mcites: Vec::new(),
                desc: String::new(),
                supersedes: None,
                manifest_size: 0,
                manifest_hash: Vec::new(),
                evidence_refs: Vec::new(),
            });
        }
        let identity: BTreeMap<String, Identity> = w
            .at("identity")
            .obj()
            .iter()
            .map(|(k, v)| {
                let v = v.strs();
                (k.clone(), Identity { user: v.contains(&"user".to_string()), node: v.contains(&"node".to_string()) })
            })
            .collect();
        let conferrers = w.at("conferrers").str_set();
        let misplaced = w.at("misplaced").str_set();
        let blobs: BTreeMap<String, Blob> = w.at("blobs").obj().iter().map(|(k, v)| (k.clone(), blob_of(v))).collect();
        let incomplete: BTreeSet<String> = match w.get("complete") {
            Some(J::Obj(m)) => m.iter().filter(|(_, v)| matches!(v, J::Bool(false))).map(|(k, _)| k.clone()).collect(),
            _ => BTreeSet::new(),
        };
        let parties = {
            fn not_aff(_: &String) -> bool {
                true
            }
            fn same_p(_: &String, _: &String) -> bool {
                false
            }
            fn same_a(a: &String, b: &String) -> bool {
                a == b
            }
            fn no_row(_: &String, _: &String) -> Option<String> {
                None
            }
            fn no_owner(_: &String, _: &String) -> Option<(String, BTreeSet<String>)> {
                None
            }
            fn no_k(_: &String) -> bool {
                false
            }
            fn no_i(_: &String) -> bool {
                false
            }
            Parties {
                not_affiliation: &not_aff,
                same_person: &same_p,
                same_author: &same_a,
                proxy_live: &no_row,
                delegate_live: &no_row,
                owner_recovery: &no_row,
                owner_at_head: &no_owner,
                competing: &no_k,
                kept: &no_i,
            }
        };
        let want = render_want(c.at("want"));
        let mid = c.at("mid").s().to_string();
        let n_rows = rows.len();
        let mut order: Vec<Vec<usize>> = vec![(0..n_rows).collect(), (0..n_rows).rev().collect()];
        order.push((0..n_rows).map(|i| (i + 1) % n_rows.max(1)).collect());
        // the last pass: a caller whose past says every row is in its own past gets the same answers
        order.push((0..n_rows).collect());
        let last = order.len() - 1;
        for (pass, o) in order.into_iter().enumerate() {
            n += 1;
            let ordered: Vec<HRow> = {
                let mut pool: Vec<Option<HRow>> = rows_clone(&rows).into_iter().map(Some).collect();
                o.iter().map(|&i| pool[i].take().unwrap()).collect()
            };
            let by: BTreeMap<&str, &HRow> = ordered.iter().map(|r| (r.id.as_str(), r)).collect();
            let past = |a: &String, b: &String| if pass == last && a == b { Ok(true) } else { in_past(&by, a, b) };
            let ident = |k: &String| identity.get(k).copied().unwrap_or(Identity { user: false, node: true });
            let conf = |k: &String| conferrers.contains(k);
            let misp = |id: &String| misplaced.contains(id);
            let blob = |id: &String| blobs.get(id).cloned().unwrap_or(Blob::NotHeld);
            let comp = |p: Part| {
                !incomplete.contains(match p {
                    Part::Slot => "slot",
                    Part::Withdrawals => "withdrawals",
                    Part::Grants => "grants",
                    Part::Answers => "answers",
                    Part::Bindings => "bindings",
                    Part::Receipts => "receipts",
                })
            };
            let held = Held::new(&ordered, &root, &rd, &ident, &past, &parties, &conf, &misp, &blob, &comp);
            let got = render(&stands_held(&mid, &held));
            if got != want {
                bad += 1;
                if bad <= 20 {
                    eprintln!("{}: got\n  {got}\nwant\n  {want}", c.at("name").s());
                }
                break;
            }
        }
    }
    report("does a manifest row stand, from rows (check_manifest_rows.py)", n, bad);
    assert_eq!(bad, 0);
}

fn rows_clone(rows: &[HRow]) -> Vec<HRow> {
    rows.iter()
        .map(|r| HRow {
            id: r.id.clone(),
            kind: r.kind.clone(),
            signer: r.signer.clone(),
            names: r.names.clone(),
            on: r.on.clone(),
            head: r.head.clone(),
            owner: r.owner.clone(),
            node: r.node.clone(),
            cites: r.cites.clone(),
            withdraws: r.withdraws.clone(),
            answers: r.answers.clone(),
            sub: r.sub.clone(),
            voices: r.voices.clone(),
            mkind: r.mkind.clone(),
            project: r.project.clone(),
            version: r.version.clone(),
            target: r.target.clone(),
            stands_on: r.stands_on.clone(),
            mcites: r.mcites.clone(),
            desc: r.desc.clone(),
            supersedes: r.supersedes.clone(),
            manifest_size: r.manifest_size,
            manifest_hash: r.manifest_hash.clone(),
            evidence_refs: r.evidence_refs.clone(),
        })
        .collect()
}
