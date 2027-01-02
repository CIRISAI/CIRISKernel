//! Differential: an agent's identity amendments and the profile chain they derive, against
//! `models/causal_kernel/amendment.py` (fixture `amendment.json`, its case table) and every history of up to two
//! amendments `check_amendment.py` builds over its pool of responses (fixture `amendment_worlds.json`): every
//! amendment's answer, the chain, its digests and the state, with the rows as given and reversed. Then the seat
//! lane's reading the module is given, `seat::deferral_seat_at`, over seat rows: the conferrer, the person in the
//! unscoped seat, an agent handed the answering, a domain seat, a seat the agent placed itself, and a seat read at a
//! head before and after its withdrawal.

use crate::common;
use ciris_kernel::amendment::{profile, AmendmentRow, Answer, Kind, Profile, State, PROFILE_TAG};
use ciris_kernel::cut::CutSpec;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::seat::{deferral_seat_at, Conf, DeferralSeat, Obj, SeatKind, SeatRow};
use ciris_kernel::tables::seat_law_text;
use ciris_kernel::Row;
use common::*;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug)]
struct ARow {
    id: String,
    kind: Kind,
    signer: String,
    subject: Option<String>,
    digest: Option<String>,
    authorized_by: Option<String>,
    prev: Option<String>,
    approved: bool,
    head: Option<String>,
    domain: Option<String>,
    unlicensed: bool,
}

impl AmendmentRow for ARow {
    type Id = String;
    type Key = String;
    type Digest = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> Kind {
        self.kind
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn subject(&self) -> Option<&String> {
        self.subject.as_ref()
    }
    fn digest(&self) -> Option<&String> {
        self.digest.as_ref()
    }
    fn authorized_by(&self) -> Option<&String> {
        self.authorized_by.as_ref()
    }
    fn prev(&self) -> Option<&String> {
        self.prev.as_ref()
    }
    fn approved(&self) -> bool {
        self.approved
    }
    fn head(&self) -> Option<&String> {
        self.head.as_ref()
    }
    fn domain(&self) -> Option<&str> {
        self.domain.as_deref()
    }
    fn unlicensed(&self) -> bool {
        self.unlicensed
    }
}

fn opt(j: &J, k: &str) -> Option<String> {
    j.get(k).and_then(|v| v.opt_s())
}

fn row(j: &J) -> ARow {
    let kind = match j.at("kind").s() {
        "amendment" => Kind::Amendment,
        "response" => Kind::Response,
        "other" => Kind::Other,
        k => panic!("kind {k}"),
    };
    ARow {
        id: j.at("id").s().to_string(),
        kind,
        signer: opt(j, "signer").unwrap_or_default(),
        subject: opt(j, "subject"),
        digest: opt(j, "digest"),
        authorized_by: opt(j, "authorized_by"),
        prev: opt(j, "prev"),
        approved: opt(j, "outcome").as_deref() == Some("approved"),
        head: opt(j, "head"),
        domain: opt(j, "domain"),
        unlicensed: j.get("unlicensed").is_some_and(|v| v.b()),
    }
}

/// The fixture's seat table read as the seat lane's answer: `seats[head][key]`, a domain seat answering only its
/// own domain; a head absent is not held.
type Table = BTreeMap<String, BTreeMap<String, String>>;

fn table(j: &J) -> Table {
    j.obj()
        .iter()
        .map(|(h, ks)| (h.clone(), ks.obj().iter().map(|(k, c)| (k.clone(), c.s().to_string())).collect()))
        .collect()
}

fn seat_in(t: &Table, head: &String, k: &String, domain: Option<&str>) -> Result<DeferralSeat, String> {
    let at = t.get(head).ok_or_else(|| head.clone())?;
    Ok(match at.get(k).map(String::as_str) {
        Some("conferrer") => DeferralSeat::Conferrer,
        Some("unscoped") => DeferralSeat::Unscoped,
        Some("handed") => DeferralSeat::Handed,
        Some(d) if d.strip_prefix("domain:").is_some_and(|d| Some(d) == domain) => DeferralSeat::Domain,
        _ => DeferralSeat::Unseated,
    })
}

/// An answer as the fixture writes it: the state, the row to fetch, the chain, its digests, and per amendment its
/// answer and why.
type Enc = (String, Option<String>, Vec<String>, Vec<String>, Vec<(String, String, Option<String>)>);

fn enc(p: &Profile<String, String>) -> Enc {
    let fetch = match &p.state {
        State::Undecided(i) => Some(i.clone()),
        _ => None,
    };
    let rows = p
        .rows
        .iter()
        .map(|(i, a)| {
            let why = match a {
                Answer::Refused(w) => Some(w.as_str().to_string()),
                Answer::Waits(x) => Some(x.clone()),
                _ => None,
            };
            (i.clone(), a.as_str().to_string(), why)
        })
        .collect();
    (p.state.as_str().to_string(), fetch, p.chain.clone(), p.digests.clone(), rows)
}

fn want(j: &J) -> Enc {
    let rows = j
        .at("rows")
        .obj()
        .iter()
        .map(|(i, v)| (i.clone(), v.at("answer").s().to_string(), v.at("why").opt_s()))
        .collect();
    (j.at("state").s().to_string(), j.at("fetch").opt_s(), j.at("chain").strs(), j.at("digests").strs(), rows)
}

fn run(rows: &[&ARow], agent: &str, t: &Table) -> Profile<String, String> {
    profile(rows, &agent.to_string(), &|h: &String, k: &String, d: Option<&str>| seat_in(t, h, k, d))
}

#[test]
fn case_table() {
    let fx = fixture("amendment.json");
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let rows: Vec<ARow> = c.at("rows").arr().iter().map(row).collect();
        let t = table(c.at("seats"));
        let w = want(c.at("answer"));
        for list in [rows.iter().collect::<Vec<_>>(), rows.iter().rev().collect()] {
            n += 1;
            let got = enc(&run(&list, c.at("agent").s(), &t));
            if got != w {
                bad += 1;
                eprintln!("{}: got {got:?}, want {w:?}", c.at("name").s());
            }
        }
    }
    report("an agent's identity amendments (amendment.py case table)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn histories() {
    let fx = fixture("amendment_worlds.json");
    let pool: Vec<ARow> = fx.at("pool").arr().iter().map(row).collect();
    let t = table(fx.at("seats"));
    let agent = fx.at("agent").s();
    let (mut n, mut bad) = (0, 0);
    for w in fx.at("worlds").arr() {
        let mut rows = pool.clone();
        rows.extend(w.at("amendments").arr().iter().map(row));
        let want = want(w.at("answer"));
        for list in [rows.iter().collect::<Vec<_>>(), rows.iter().rev().collect()] {
            n += 1;
            let got = enc(&run(&list, agent, &t));
            if got != want {
                bad += 1;
                if bad <= 5 {
                    eprintln!("got {got:?}, want {want:?}");
                }
            }
        }
    }
    report("an agent's identity amendments, histories (check_amendment.py)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_tag() {
    assert_eq!(PROFILE_TAG, "CEG-profile/2");
}

// ---- the seat lane's reading: seat::deferral_seat_at over seat rows ------------------------------------------
#[derive(Clone, Debug, Default)]
struct SR {
    id: String,
    names: Vec<String>,
    signer: String,
    kind: Option<SeatKind>,
    to: Vec<String>,
    cosigners: Vec<String>,
    scope: Option<String>,
    obj: Option<Obj<String, String>>,
    conf: Option<Conf>,
    under: Option<String>,
    sub: bool,
    target: Option<String>,
    agent: bool,
    user: bool,
}

impl Row for SR {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn names(&self) -> &[String] {
        &self.names
    }
    fn signer(&self) -> &String {
        &self.signer
    }
}

impl SeatRow for SR {
    fn duty_holders_carried(&self) -> bool {
        false
    }
    type Word = String;
    fn word(s: &'static str) -> String {
        s.into()
    }
    // an owner binding names its owner in `to`: that key is its author
    fn author(&self) -> Option<&String> {
        self.to.first()
    }
    fn seat_kind(&self) -> SeatKind {
        self.kind.unwrap_or(SeatKind::Other)
    }
    fn to(&self) -> &[String] {
        &self.to
    }
    fn scope(&self) -> Option<&String> {
        self.scope.as_ref()
    }
    fn obj(&self) -> Option<Obj<String, String>> {
        self.obj.clone()
    }
    fn conf(&self) -> Option<Conf> {
        self.conf
    }
    fn under(&self) -> Option<&String> {
        self.under.as_ref()
    }
    fn cosigners(&self) -> &[String] {
        &self.cosigners
    }
    fn sub(&self) -> bool {
        self.sub
    }
    fn target(&self) -> Option<&String> {
        self.target.as_ref()
    }
    fn agent_registration(&self) -> bool {
        self.agent
    }
    fn user_registration(&self) -> bool {
        self.user
    }
}

struct Plain;
impl CutSpec<SR> for Plain {
    type Slot = String;
    type Say = String;
    fn key_slot(&self, k: &String) -> String {
        format!("key:{k}")
    }
    fn on_slots(&self, r: &SR) -> BTreeSet<String> {
        BTreeSet::from([self.key_slot(&r.signer)])
    }
    fn cuts_of(&self, _r: &SR) -> BTreeSet<String> {
        BTreeSet::new()
    }
    fn says(&self, r: &SR) -> String {
        r.id.clone()
    }
}

fn s(x: &str) -> String {
    x.to_string()
}

/// An offer of `scope` over the agent's key `A` to `to` (who cosigns it: its own consent), signed by `by`.
#[allow(clippy::too_many_arguments)]
fn offer(id: &str, names: &[&str], by: &str, to: &str, scope: &str, conf: Conf, under: Option<&str>, sub: bool) -> SR {
    SR {
        id: s(id),
        names: names.iter().map(|x| s(x)).collect(),
        signer: s(by),
        kind: Some(SeatKind::Offer),
        to: vec![s(to)],
        cosigners: vec![s(to)],
        scope: Some(s(scope)),
        obj: Some(Obj::Key(s("A"))),
        conf: Some(conf),
        under: under.map(s),
        sub,
        ..SR::default()
    }
}

/// The steward S's own `user` registration: the owner reading asks the owner to be a person over the rows it reads
/// (the wire binding names no row, so a reading at a head needs it in the head's past: the binding here names it).
fn steward_registration() -> SR {
    let mut r = offer("sreg", &[], "S", "S", "registered", Conf::Own, None, false);
    r.obj = Some(Obj::Key(s("S")));
    r.user = true;
    r
}

#[test]
fn deferral_seat_over_seat_rows() {
    // the agent A's owner binding to its steward S; S seats the person P (with sub-delegation), P hands the
    // answering to the agent G; S seats D in the medical domain; S seats the agent G2 directly; A seats Y itself;
    // then S withdraws P's seat
    let mut g2 = offer("g2reg", &[], "G2", "G2", "registered", Conf::Own, None, false);
    g2.obj = Some(Obj::Key(s("G2")));
    g2.agent = true;
    let rows = [
        steward_registration(),
        offer("own", &["sreg"], "A", "S", "owner", Conf::Own, None, false),
        offer("wP", &["own"], "S", "P", "resolve_deferral", Conf::Seat, Some("own"), true),
        offer("wG", &["wP"], "P", "G", "resolve_deferral", Conf::Seat, Some("wP"), false),
        offer("wD", &["own"], "S", "D", "resolve_deferral:medical", Conf::Seat, Some("own"), false),
        g2,
        offer("wG2", &["own", "g2reg"], "S", "G2", "resolve_deferral", Conf::Seat, Some("own"), false),
        offer("wY", &[], "A", "Y", "resolve_deferral", Conf::Own, None, false),
        SR {
            id: s("end"),
            names: vec![s("wP"), s("wG"), s("wD"), s("wG2"), s("wY")],
            signer: s("S"),
            kind: Some(SeatKind::Withdraw),
            target: Some(s("wP")),
            ..SR::default()
        },
    ];
    let c = Concluded::with(Graph::new(rows.iter()), None);
    let law = seat_law_text();
    let at = |head: &str, k: &str, d: Option<&str>| deferral_seat_at(&c, &law, &Plain, &s(head), &s("A"), &s(k), d);
    use DeferralSeat::*;
    // at P's seating: the conferrer, the person; nobody else yet
    assert_eq!(at("wP", "S", None), Some(Conferrer));
    assert_eq!(at("wP", "P", None), Some(Unscoped));
    assert_eq!(at("wP", "G", None), Some(Unseated));
    assert_eq!(at("own", "P", None), Some(Unseated), "read at a head before the seat: unseated");
    // at the hand-off: G answers, by a chain from the conferrer, and is no person seated by it
    assert_eq!(at("wG", "G", None), Some(Handed));
    assert_eq!(at("wG", "P", Some("medical")), Some(Unscoped), "the unscoped seat answers any domain");
    // the domain seat answers its domain only
    assert_eq!(at("wD", "D", Some("medical")), Some(Domain));
    assert_eq!(at("wD", "D", Some("legal")), Some(Unseated));
    assert_eq!(at("wD", "D", None), Some(Unseated));
    // an agent seated directly by the conferrer answers, and never approves
    assert_eq!(at("wG2", "G2", None), Some(Handed));
    // a seat the agent's own key placed seats nobody over its deferrals
    assert_eq!(at("wY", "Y", None), Some(Unseated));
    assert_eq!(at("wY", "A", None), Some(Unseated));
    // after S withdraws P's seat, P is unseated there and G's chain through it is gone
    assert_eq!(at("end", "P", None), Some(Unseated));
    assert_eq!(at("end", "G", None), Some(Unseated));
    assert_eq!(at("end", "S", None), Some(Conferrer));
    // a head not held: the reading waits
    assert_eq!(at("nowhere", "S", None), None);
    assert!(Conferrer.approves() && Unscoped.approves());
    assert!(!Handed.approves() && !Domain.approves() && !Unseated.approves());
    assert!(Handed.answers() && Domain.answers() && !Unseated.answers());
}

/// The kind of the holder of a deferral seat is asked of the row that conferred the seat (`KEY_KIND.md` 4): an agent's where that row has
/// the key's own `agent` word in its past, which answers and never approves. A word the key signs after the seat was conferred changes
/// nothing in the seat, whether the key has ended itself by then or not: the conferrer ends such a seat by withdrawing it.
#[test]
fn deferral_seat_of_a_key_that_says_agent() {
    let list = || {
        let mut sp = offer("SP", &[], "P", "P", "self", Conf::Own, None, false);
        sp.obj = Some(Obj::Row(s("SP")));
        sp
    };
    let record = |names: &[&str]| {
        let mut pa = offer("pag", names, "P", "P", "registered", Conf::Own, None, false);
        pa.obj = Some(Obj::Key(s("P")));
        pa.agent = true;
        pa
    };
    // `names`: what the conferral of P's seat names beside the binding and P's list
    let base = |names: &[&str]| {
        let mut refs = vec!["own", "SP"];
        refs.extend_from_slice(names);
        vec![
            steward_registration(),
            offer("own", &["sreg"], "A", "S", "owner", Conf::Own, None, false),
            list(),
            offer("wP", &refs, "S", "P", "resolve_deferral", Conf::Seat, Some("own"), true),
        ]
    };
    let law = seat_law_text();
    let seat_of_p = |rows: &[SR], head: &str| {
        let c = Concluded::with(Graph::new(rows.iter()), None);
        deferral_seat_at(&c, &law, &Plain, &s(head), &s("A"), &s("P"), None)
    };
    let domain =
        |names: &[&str]| offer("wD", names, "S", "D", "resolve_deferral:medical", Conf::Seat, Some("own"), false);
    use DeferralSeat::*;
    // the key ends itself, then signs a record of itself that says agent: nothing changes in the seat
    let mut ended = base(&[]);
    ended.push(SR {
        id: s("rvP"),
        names: vec![s("wP")],
        signer: s("P"),
        kind: Some(SeatKind::Unseat),
        to: vec![s("P")],
        scope: Some(s("registered")),
        obj: Some(Obj::Key(s("P"))),
        conf: Some(Conf::Own),
        ..SR::default()
    });
    ended.push(record(&["rvP"]));
    ended.push(domain(&["wP", "pag"]));
    assert_eq!(seat_of_p(&ended, "wD"), Some(Unscoped), "a record after the key's end takes nothing from the person");
    // the same record while the key is live, signed after the seat was conferred: the seat was given to a person, and stays one
    let mut later = base(&[]);
    later.push(record(&["wP"]));
    later.push(domain(&["wP", "pag"]));
    assert_eq!(
        seat_of_p(&later, "wD"),
        Some(Unscoped),
        "a word signed after the conferral changes nothing in the seat"
    );
    // the record held and not named by the conferral: a person's seat all the same
    let mut held = base(&[]);
    held.insert(3, record(&["SP"]));
    held.push(domain(&["wP", "pag"]));
    assert_eq!(
        seat_of_p(&held, "wD"),
        Some(Unscoped),
        "a word the conferral does not have in its past changes nothing"
    );
    // the conferral has the key's agent record in its past: an agent's seat, which answers and never approves
    let mut placed = base(&["pag"]);
    placed.insert(3, record(&["SP"]));
    placed.push(domain(&["wP"]));
    assert_eq!(
        seat_of_p(&placed, "wD"),
        Some(Handed),
        "a seat conferred by a row with the key's agent word in its past is an agent's"
    );
    // with no such record: the person
    let mut plain = base(&[]);
    plain.push(domain(&["wP"]));
    assert_eq!(seat_of_p(&plain, "wD"), Some(Unscoped));
}

#[test]
fn deferral_seat_drives_the_profile() {
    // the seat lane's reading, given to the profile as its Seated: P approves at wP and not after its withdrawal
    let rows = [
        steward_registration(),
        offer("own", &["sreg"], "A", "S", "owner", Conf::Own, None, false),
        offer("wP", &["own"], "S", "P", "resolve_deferral", Conf::Seat, Some("own"), false),
        SR {
            id: s("end"),
            names: vec![s("wP")],
            signer: s("S"),
            kind: Some(SeatKind::Withdraw),
            target: Some(s("wP")),
            ..SR::default()
        },
    ];
    let c = Concluded::with(Graph::new(rows.iter()), None);
    let law = seat_law_text();
    let seats = |h: &String, k: &String, d: Option<&str>| {
        deferral_seat_at(&c, &law, &Plain, h, &s("A"), k, d).ok_or_else(|| h.clone())
    };
    let resp = |id: &str, head: &str| ARow {
        id: s(id),
        kind: Kind::Response,
        signer: s("P"),
        subject: Some(s("A")),
        digest: Some(s("d0")),
        authorized_by: None,
        prev: None,
        approved: true,
        head: Some(s(head)),
        domain: None,
        unlicensed: false,
    };
    let amend = |id: &str, by: &str| ARow {
        id: s(id),
        kind: Kind::Amendment,
        signer: s("Aocc"),
        subject: Some(s("A")),
        digest: Some(s("d0")),
        authorized_by: Some(s(by)),
        prev: None,
        approved: false,
        head: None,
        domain: None,
        unlicensed: false,
    };
    let (r1, a1) = (resp("r1", "wP"), amend("a1", "r1"));
    let p = profile(&[&r1, &a1], &s("A"), &seats);
    assert_eq!((p.state.clone(), p.chain.clone(), p.digests.clone()), (State::Anchored, vec![s("a1")], vec![s("d0")]));
    let (r2, a2) = (resp("r2", "end"), amend("a2", "r2"));
    let p = profile(&[&r2, &a2], &s("A"), &seats);
    assert_eq!(p.state, State::Unanchored);
    assert_eq!(p.rows[&s("a2")], Answer::Refused(ciris_kernel::amendment::Why::Unauthorized));
    let (r3, a3) = (resp("r3", "later"), amend("a3", "r3"));
    let p = profile(&[&r3, &a3], &s("A"), &seats);
    assert_eq!(p.state, State::Undecided(s("later")));
}
