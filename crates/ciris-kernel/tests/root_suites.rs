//! The suites in force (`ciris_kernel::suites`, `Root::suites_in_force`, the two bundle refusals), replayed from
//! `models/trust_root/check_root_suites.py` (fixture `root_suites.json`): every case in every order its bundles can
//! arrive in, the refusals, and the door (CC 2.6.1.13, CC 3.2 T6).
//!
//! The fixture presents each bundle's charter name and its `suites` member apart; the test's charter word carries
//! both (the name and a deterministic encoding of the member), so equal charters mean equal suites, as the model
//! compares the whole charter. The member is also given as `suites`, which a recovery compares as written.

#![allow(deprecated)] // the string twins are held to the same answers as the typed ones: one reading, two shapes
use crate::common;
use ciris_kernel::root::{Reader, Revocation, Root, RootBundle, RootGrant};
use ciris_kernel::suites::{door, Alg, Kind, SuiteRefused, Suites, Why};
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
    iat: u64,
    recovery: Vec<(String, String)>,
    recovers: Option<(String, String)>,
    stmts: Vec<(String, u64)>,
    suites: Option<Suites>,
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
    fn suites(&self) -> Option<&Suites> {
        self.suites.as_ref()
    }
    fn recovery(&self) -> &[(String, String)] {
        &self.recovery
    }
    fn recovers(&self) -> Option<(&String, &String)> {
        self.recovers.as_ref().map(|(a, b)| (a, b))
    }
    fn iat(&self) -> u64 {
        self.iat
    }
    fn statements(&self) -> &[(String, u64)] {
        &self.stmts
    }
}

/// No row of the root's lane: the suites cases read bundles only.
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

fn suites_of(j: &J) -> Suites {
    Suites {
        signature: j.at("signature").arr().iter().map(|x| x.i()).collect(),
        key_exchange: j.at("key_exchange").strs().into_iter().collect(),
        digest: j.at("digest").arr().iter().map(|x| x.i()).collect(),
    }
}

/// The charter word: the charter's name, and beside it a deterministic encoding of its `suites` member (the sets are
/// ordered; an absent member is `None`), so two charters are equal only where their suites are equal too (CC 3.2 T6: a
/// regime is the whole charter, "compared as one value by its deterministic encoding").
fn charter_word(b: &J) -> String {
    let suites = b.get("suites").filter(|x| !x.is_null()).map(suites_of);
    format!("{}|suites:{suites:?}", b.at("charter").s())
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
            charter: charter_word(b),
            duties: b.at("duties").strs(),
            iat: b.at("iat").i() as u64,
            recovery: b.at("recovery").arr().iter().map(pair).collect(),
            recovers: b.get("recovers").filter(|x| !x.is_null()).map(pair),
            stmts: b.at("stmts").arr().iter().map(|s| (s.arr()[0].s().to_string(), s.arr()[1].i() as u64)).collect(),
            suites: b.get("suites").filter(|x| !x.is_null()).map(suites_of),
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

fn kind_of(s: &str) -> Kind {
    match s {
        "signature" => Kind::Signature,
        "key_exchange" => Kind::KeyExchange,
        "digest" => Kind::Digest,
        other => panic!("kind {other}"),
    }
}

#[test]
fn root_suites_replay() {
    let fx = fixture("root_suites.json");
    let revs: Vec<Revocation<String, String>> = Vec::new();
    let none: Vec<NoGrant> = Vec::new();
    let default = Suites::default_set();
    let (mut cases, mut bad) = (0, 0);
    // the default set is the table's: -70100; the two hybrid key exchanges; -16
    cases += 1;
    if suites_of(fx.at("default")) != default {
        bad += 1;
        eprintln!("root_suites: the default set is not the model's: {default:?}");
    }
    for c in fx.at("cases").arr() {
        let name = c.at("name").s();
        let want = suites_of(c.at("want"));
        let rd = reader(c.at("reader"));
        let bs = bundles(c.at("bundles"));
        let acks = rd.acks.clone();
        for p in perms(bs.len()) {
            let mut held: Vec<TB> = Vec::new();
            let mut pool: Vec<Option<TB>> = bundles(c.at("bundles")).into_iter().map(Some).collect();
            for k in &p {
                held.push(pool[*k].take().unwrap());
            }
            let root = Root::new(&held, &revs, &none);
            for rev in [false, true] {
                let mut r =
                    Reader { anchor: rd.anchor.clone(), thumbs: rd.thumbs.clone(), acks: acks.clone(), after: None };
                if rev {
                    r.acks.reverse();
                }
                cases += 1;
                let got = root.suites_in_force(&r, &default);
                if got != want {
                    bad += 1;
                    eprintln!("root_suites {name}: order {p:?} acks {:?}: got {got:?}", r.acks);
                    break;
                }
            }
        }
    }
    for c in fx.at("refusals").arr() {
        let name = c.at("name").s();
        let id = c.at("id").s().to_string();
        let want = c.get("want").filter(|w| !w.is_null()).map(|w| (w.arr()[0].s().to_string(), w.arr()[1].opt_s()));
        let n = c.at("bundles").arr().len();
        for p in perms(n) {
            let mut pool: Vec<Option<TB>> = bundles(c.at("bundles")).into_iter().map(Some).collect();
            let held: Vec<TB> = p.iter().map(|k| pool[*k].take().unwrap()).collect();
            let root = Root::new(&held, &revs, &none);
            cases += 1;
            let got = root.refusal(&id).map(|(n, d)| (n.to_string(), d.map(String::from)));
            if got != want {
                bad += 1;
                eprintln!("root_suites {name}: order {p:?}: got {got:?}");
                break;
            }
        }
    }
    for c in fx.at("doors").arr() {
        let name = c.at("name").s();
        let kind = kind_of(c.at("kind").s());
        let alg = c.at("alg");
        let alg = match alg {
            J::Int(i) => Alg::Cose(*i),
            other => Alg::Wrap(other.s()),
        };
        let want = c.at("want").arr();
        let want: Result<(), SuiteRefused> = if want[0].s() == "ok" {
            Ok(())
        } else {
            Err(SuiteRefused {
                kind: kind_of(want[1].s()),
                why: if want[2].s() == "not_in_force" { Why::NotInForce } else { Why::NotImplemented },
            })
        };
        cases += 1;
        let got = door(kind, alg, &suites_of(c.at("in_force")), &suites_of(c.at("implemented")));
        if got != want {
            bad += 1;
            eprintln!("root_suites door {name}: got {got:?}");
        }
    }
    report("the suites in force against check_root_suites.py", cases, bad);
    assert_eq!(bad, 0);
}
