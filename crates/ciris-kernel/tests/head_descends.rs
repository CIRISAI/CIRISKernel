//! `Root::head_descends` (`ciris_kernel::root`), replayed from `models/trust_root/check_head_descends.py` (fixture
//! `head_descends.json`): whether a build-manifest row's head is the bundle its pipeline's grant names or a later
//! bundle of the lineage (CC 3.1.2.1), over held subsets of every template, each head asked against each grant's
//! bundles. The bundle adapter is `root.rs`'s, as the fixture's bundles are `root.json`'s.

mod common;
use ciris_kernel::root::{HeadDescends, Revocation, Root, RootBundle, RootGrant};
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

/// No lane rows: the answer reads bundles and revocations only.
struct NoG(String);

impl ciris_kernel::Row for NoG {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.0
    }
    fn names(&self) -> &[String] {
        &[]
    }
    fn signer(&self) -> &String {
        &self.0
    }
}

impl RootGrant for NoG {
    type Word = String;
    fn is_grant(&self) -> bool {
        false
    }
    fn bundles(&self) -> &[String] {
        &[]
    }
    fn to(&self) -> &String {
        &self.0
    }
    fn scope(&self) -> &String {
        &self.0
    }
    fn signers(&self) -> &[String] {
        &[]
    }
    fn duty(&self) -> &String {
        &self.0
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

/// The answer as the fixture spells it: `["stands"]`, `["refused"]`, `["waits", id]` or `["voices", id]`.
fn spell(a: &HeadDescends<String>) -> Vec<String> {
    match a {
        HeadDescends::Stands => vec!["stands".into()],
        HeadDescends::OtherHead => vec!["refused".into()],
        HeadDescends::Waits(w) => vec!["waits".into(), w.0.clone()],
        HeadDescends::WaitsVoices(i) => vec!["voices".into(), i.clone()],
        _ => vec!["unknown".into()],
    }
}

#[test]
fn head_descends_replay() {
    let fx = fixture("head_descends.json");
    let (mut cases, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let bs = bundles(c.at("bundles"));
        let revs: Vec<Revocation<String, String>> = c
            .at("revokes")
            .arr()
            .iter()
            .map(|r| Revocation {
                key: r.at("key").s().into(),
                by: r.get("by").and_then(|b| b.opt_s()).unwrap_or_else(|| r.at("key").s().into()),
                bound: r.get("bound").and_then(|b| b.opt_s()),
            })
            .collect();
        let gs: Vec<NoG> = Vec::new();
        let root = Root::new(&bs, &revs, &gs);
        for a in c.at("asks").arr() {
            cases += 1;
            let got = spell(&root.head_descends(&a.at("m").s().to_string(), &a.at("gs").strs()));
            let want = a.at("answer").strs();
            if got != want {
                bad += 1;
                eprintln!("head_descends {} m {} gs {:?}: got {got:?}, want {want:?}", c.at("name").s(), a.at("m").s(), a.at("gs").strs());
            }
        }
    }
    report("a manifest's head against its grant's bundles (check_head_descends.py)", cases, bad);
    assert!(cases > 0);
    assert_eq!(bad, 0);
}
