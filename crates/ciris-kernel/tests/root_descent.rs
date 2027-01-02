//! Descent from a bundle (`Root::descends`) and a counted withdrawal of a grant (`Root::withdrawal_counts`), replayed
//! from `models/trust_root/check_root_descent.py` (fixture `root_descent.json`): every case in every order its bundles
//! can arrive in (P3:85, CC 4.2.1 (3), CC 3.2 T6). The case that matters most: the prev chain stops at a bundle that is
//! not held, and the answer is a wait, never a "no".

use crate::common;
use ciris_kernel::root::{Descent, Reader, Revocation, Root, RootBundle, RootGrant, WithdrawalCount};
use common::{fixture, report, J};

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

/// No row of the root's lane: these cases read bundles only.
struct NoGrant;

impl ciris_kernel::Row for NoGrant {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        unreachable!()
    }
    fn names(&self) -> &[String] {
        unreachable!()
    }
    fn signer(&self) -> &String {
        unreachable!()
    }
}

impl RootGrant for NoGrant {
    type Word = String;
    fn is_grant(&self) -> bool {
        false
    }
    fn bundles(&self) -> &[String] {
        unreachable!()
    }
    fn to(&self) -> &String {
        unreachable!()
    }
    fn scope(&self) -> &String {
        unreachable!()
    }
    fn signers(&self) -> &[String] {
        unreachable!()
    }
    fn duty(&self) -> &String {
        unreachable!()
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

/// Every order of `0..n`.
fn perms(n: usize) -> Vec<Vec<usize>> {
    fn go(rest: &mut Vec<usize>, cur: &mut Vec<usize>, out: &mut Vec<Vec<usize>>) {
        if rest.is_empty() {
            out.push(cur.clone());
            return;
        }
        for k in 0..rest.len() {
            let x = rest.remove(k);
            cur.push(x);
            go(rest, cur, out);
            cur.pop();
            rest.insert(k, x);
        }
    }
    let mut out = Vec::new();
    go(&mut (0..n).collect(), &mut Vec::new(), &mut out);
    out
}

fn descent_word(d: Descent) -> &'static str {
    match d {
        Descent::Yes => "yes",
        Descent::No => "no",
        Descent::HeadNotHeld => "head_not_held",
        Descent::CountNotMet => "count_not_met",
    }
}

#[test]
fn descent_from_a_bundle() {
    let fx = fixture("root_descent.json");
    let revs: Vec<Revocation<String, String>> = Vec::new();
    let none: Vec<NoGrant> = Vec::new();
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("descent").arr() {
        let (head, bundle) = (c.at("head").s().to_string(), c.at("bundle").s().to_string());
        for p in perms(bundles(c.at("bundles")).len()) {
            n += 1;
            let mut pool: Vec<Option<TB>> = bundles(c.at("bundles")).into_iter().map(Some).collect();
            let held: Vec<TB> = p.iter().map(|&i| pool[i].take().unwrap()).collect();
            let got = descent_word(Root::new(&held, &revs, &none).descends(&head, &bundle));
            if got != c.at("want").s() {
                bad += 1;
                eprintln!("descends {}: order {p:?}: got {got}, want {}", c.at("name").s(), c.at("want").s());
                break;
            }
        }
    }
    report("descent from a bundle (check_root_descent.py)", n, bad);
    assert_eq!(bad, 0);
}

/// A root grant row stating only the bundles it names (the withdrawal cases read nothing else of it).
struct TGrant {
    id: String,
    names: Vec<String>,
    bundles: Vec<String>,
    to: String,
    scope: String,
    signers: Vec<String>,
    duty: String,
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
        &self.to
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
}

fn reader(j: &J) -> Reader<String, String> {
    Reader {
        anchor: j.get("anchor").and_then(|a| a.opt_s()),
        thumbs: j.get("thumbs").filter(|t| !t.is_null()).map(|t| t.str_set()),
        acks: j.at("acks").strs(),
        after: None,
    }
}

fn withdrawal_word(w: WithdrawalCount) -> (&'static str, Option<&'static str>) {
    match w {
        WithdrawalCount::Counts => ("counts", None),
        WithdrawalCount::Waits(r) => ("waits", Some(r)),
        WithdrawalCount::Nothing(r) => ("nothing", Some(r)),
    }
}

#[test]
fn a_counted_withdrawal_of_a_grant() {
    let fx = fixture("root_descent.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("withdrawal").arr() {
        let head = c.at("head").s().to_string();
        let signers = c.at("signers").strs();
        let rd = reader(c.at("reader"));
        let revs: Vec<Revocation<String, String>> = c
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
        let gs: Vec<TGrant> = c
            .at("grants")
            .arr()
            .iter()
            .map(|g| TGrant {
                id: g.at("id").s().into(),
                names: Vec::new(),
                bundles: g.at("bundles").strs(),
                to: "k".into(),
                scope: "room".into(),
                signers: Vec::new(),
                duty: "infra".into(),
            })
            .collect();
        let want = c.at("want").arr();
        let want: (String, Option<String>) = (want[0].s().to_string(), want[1].opt_s());
        for p in perms(bundles(c.at("bundles")).len()) {
            n += 1;
            let mut pool: Vec<Option<TB>> = bundles(c.at("bundles")).into_iter().map(Some).collect();
            let held: Vec<TB> = p.iter().map(|&i| pool[i].take().unwrap()).collect();
            let (a, r) = withdrawal_word(Root::new(&held, &revs, &gs).withdrawal_counts(
                &"g1".to_string(),
                &head,
                &signers,
                &rd,
            ));
            if (a.to_string(), r.map(String::from)) != want {
                bad += 1;
                eprintln!("withdrawal {}: order {p:?}: got {a} {r:?}, want {want:?}", c.at("name").s());
                break;
            }
        }
    }
    report("a counted withdrawal of a grant (check_root_descent.py)", n, bad);
    assert_eq!(bad, 0);
}

/// A grant row that states only its duty: the defaulted `scopes` and `projects` read from it.
struct OneGrant {
    duty: String,
}

impl ciris_kernel::Row for OneGrant {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        unreachable!()
    }
    fn names(&self) -> &[String] {
        unreachable!()
    }
    fn signer(&self) -> &String {
        unreachable!()
    }
}

impl RootGrant for OneGrant {
    type Word = String;
    fn is_grant(&self) -> bool {
        true
    }
    fn bundles(&self) -> &[String] {
        unreachable!()
    }
    fn to(&self) -> &String {
        unreachable!()
    }
    fn scope(&self) -> &String {
        unreachable!()
    }
    fn signers(&self) -> &[String] {
        unreachable!()
    }
    fn duty(&self) -> &String {
        &self.duty
    }
}

#[test]
fn a_grants_scopes_and_projects_default() {
    // additive in 0.9.0: a grant that states one duty carries that one scope token and no `projects`
    let g = OneGrant { duty: "infra:attest:provenance:build_manifest".to_string() };
    let ok = g.scopes() == ["infra:attest:provenance:build_manifest".to_string()].as_slice() && g.projects().is_none();
    report("a grant's scopes and projects default (hand-written)", 2, if ok { 0 } else { 1 });
    assert!(ok);
}
