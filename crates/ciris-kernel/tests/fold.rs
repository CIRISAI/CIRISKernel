//! The fold at tips (`Seats::tips_fold`; KERNEL.md section 7; `models/roster_fork/fold.py`), on cases the
//! Python seat model does not hold: tips that differ in policy. (Its cases of a head one key wrote, an outsider's
//! own admission under `open:self_admit`, are retired with the cut of open admission: the one-key counted change
//! left, a lone duty holder's own conferral, places a duty seat and no member, so it shows nothing of the members'
//! fold.)
//! The seat fixture (`tests/seat.rs`) carries the fold's other cases, from `attacks.py`.

use crate::common;
use ciris_kernel::cut::CutSpec;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{seat_rule, Conf, Obj, Policy, SeatKind, SeatLaw, SeatRow, Seats};
use ciris_kernel::Row;
use common::report;
use std::collections::BTreeSet;

#[derive(Clone, Debug, Default)]
struct K {
    id: String,
    names: Vec<String>,
    signer: String,
    kind: Option<SeatKind>,
    to: Vec<String>,
    cosigners: Vec<String>,
    conf: Option<Conf>,
    head: Vec<String>,
    policy: Option<String>,
    need: Option<usize>,
    regime: Option<String>,
    answers: Option<String>,
    expires: Option<i64>,
    asserted: Option<i64>,
}
impl Row for K {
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
impl SeatRow for K {
    fn duty_holders_carried(&self) -> bool {
        false
    }
    type Word = String;
    fn word(s: &'static str) -> String {
        s.into()
    }
    // an owner binding names its owner in `to`: that key is its author
    // an owner-binding's author; no other row here states one
    fn author(&self) -> Option<&String> {
        SeatRow::scope(self).filter(|s| AsRef::<str>::as_ref(*s) == "owner").and_then(|_| self.to.first())
    }
    fn seat_kind(&self) -> SeatKind {
        self.kind.unwrap_or(SeatKind::Other)
    }
    fn to(&self) -> &[String] {
        &self.to
    }
    fn scope(&self) -> Option<&String> {
        static M: std::sync::OnceLock<String> = std::sync::OnceLock::new();
        Some(M.get_or_init(|| "member".into()))
    }
    fn obj(&self) -> Option<Obj<String, String>> {
        Some(Obj::Row("g".into()))
    }
    fn conf(&self) -> Option<Conf> {
        self.conf
    }
    fn cosigners(&self) -> &[String] {
        &self.cosigners
    }
    fn head(&self) -> &[String] {
        &self.head
    }
    fn policy(&self) -> Option<&String> {
        self.policy.as_ref()
    }
    fn need(&self) -> Option<usize> {
        self.need
    }
    fn regime(&self) -> Option<&String> {
        self.regime.as_ref()
    }
    fn answers(&self) -> Option<&String> {
        self.answers.as_ref()
    }
    fn expires(&self) -> Option<i64> {
        self.expires
    }
    fn asserted(&self) -> Option<i64> {
        self.asserted
    }
}
struct Slots;
impl CutSpec<K> for Slots {
    type Slot = String;
    type Say = String;
    fn key_slot(&self, k: &String) -> String {
        format!("key|{k}")
    }
    fn on_slots(&self, r: &K) -> BTreeSet<String> {
        [self.key_slot(&r.signer)].into()
    }
    fn cuts_of(&self, _: &K) -> BTreeSet<String> {
        BTreeSet::new()
    }
    fn says(&self, r: &K) -> String {
        r.id.clone()
    }
}

fn s(v: &[&str]) -> Vec<String> {
    v.iter().map(|x| x.to_string()).collect()
}
/// The founding row of g, seating `members`.
fn found(members: &[&str]) -> K {
    let m = s(members);
    K {
        id: "g".into(),
        signer: m[0].clone(),
        kind: Some(SeatKind::Offer),
        to: m.clone(),
        cosigners: m[1..].to_vec(),
        conf: Some(Conf::Own),
        ..Default::default()
    }
}
/// A counted change on `heads`: it adds or removes `to`, signed by `signers` (a key it adds cosigns, as its yes).
fn change(id: &str, heads: &[&str], add: bool, to: &[&str], signers: &[&str], policy: &str, need: Option<usize>) -> K {
    let sg = s(signers);
    let mut co = sg[1..].to_vec();
    if add {
        co.extend(s(to));
    }
    K {
        id: id.into(),
        names: s(heads),
        signer: sg[0].clone(),
        kind: Some(if add { SeatKind::Offer } else { SeatKind::Unseat }),
        to: s(to),
        cosigners: co,
        conf: Some(Conf::Group),
        head: s(heads),
        policy: Some(policy.into()),
        need,
        ..Default::default()
    }
}
fn law() -> SeatLaw {
    // these worlds test the count on a roster; the lock has its own tests
    let mut law = SeatLaw {
        depth: 5,
        roster_seats: s(&["member"]),
        lock: ciris_kernel::seat::LockLaw::NotRead,
        early_close: ciris_kernel::seat::EarlyClose::On,
        duty_adult: ciris_kernel::seat::AdultLaw::NotRead,
        ..Default::default()
    };
    law.policy.insert("maj".into(), Policy::Strict(1, 2));
    law.policy.insert("three".into(), Policy::Declared);
    law
}
/// The rows CC 3.1.3.2 Admission asks of an addition (the model's `seat.present`): for each key an offer adds that
/// cosigned it, a proposal by the offer's own signer naming that key at the offer's heads, and the key's acceptance
/// answering it, which the offer cites and whose stated instant it states.
fn present(rows: &[K]) -> Vec<K> {
    let mut out = Vec::new();
    for r in rows {
        let mut r = r.clone();
        if r.kind == Some(SeatKind::Offer) && r.conf == Some(Conf::Group) {
            r.asserted = Some(1);
            for k in r.to.clone() {
                let (pid, aid) = (format!("pp~{}~{k}", r.id), format!("pa~{}~{k}", r.id));
                out.push(K {
                    id: pid.clone(),
                    names: r.head.clone(),
                    signer: r.signer.clone(),
                    kind: Some(SeatKind::Proposal),
                    to: vec![k.clone()],
                    head: r.head.clone(),
                    expires: Some(1_000_000_000),
                    asserted: Some(0),
                    ..Default::default()
                });
                out.push(K {
                    id: aid.clone(),
                    names: vec![pid.clone()],
                    signer: k.clone(),
                    kind: Some(SeatKind::Accept),
                    answers: Some(pid),
                    ..Default::default()
                });
                r.names.push(aid);
            }
        }
        out.push(r);
    }
    out
}
/// (the fold's members, the keys common to the tips, whether row `x` concluded)
fn read(rows: &[K], x: &str) -> (String, String, bool) {
    let law = law();
    let rows = &present(rows);
    let c = conclude(kept(rows, |_| true), |q| seat_rule(q, &law, &Slots, &|_| true), None);
    let seats = Seats::new(&c, &law, &Slots, None);
    let g = Obj::Row("g".to_string());
    let join = |m: BTreeSet<String>| m.into_iter().collect::<Vec<_>>().join("");
    let common = seats.tips_common("member", &g).map(join).unwrap_or_else(|| "one tip".into());
    let done = c.g.idx(&x.to_string()).is_some_and(|i| c.concluded(i));
    (join(seats.holders("member", &g, None)), common, done)
}

#[test]
fn the_fold_at_tips() {
    let mut n = 0;
    let mut t = |got: (String, String, bool), want: (&str, &str, bool), what: &str| {
        n += 1;
        assert_eq!((got.0.as_str(), got.1.as_str(), got.2), want, "{what}");
    };
    let g = found(&["a", "b", "c"]);
    let x1 = change("x1", &["g"], true, &["j"], &["a", "b"], "maj", None);
    let x2 = change("x2", &["g"], true, &["k"], &["a", "c"], "maj", None);
    t(
        read(&[g.clone(), x1.clone(), x2.clone()], "x2"),
        ("abcjk", "abc", true),
        "two additions of different members both seat",
    );
    let r2 = change("x2", &["g"], false, &["b"], &["a", "c"], "maj", None);
    t(
        read(&[g.clone(), x1.clone(), r2.clone()], "x2"),
        ("ac", "ac", true),
        "an addition that needed the voice of a member another tip removes waits",
    );
    let x3 = change("x1", &["g"], true, &["j"], &["a", "c"], "maj", None);
    t(
        read(&[g.clone(), x3, r2], "x2"),
        ("acj", "ac", true),
        "an addition and a removal of different members both take effect where the count holds without the removed voice",
    );
    let mut p2 = x2.clone();
    p2.regime = Some("two thirds".into());
    t(read(&[g, x1, p2], "x2"), ("abc", "abc", true), "tips that differ in policy wait: the common members");
    report("the fold at tips: tips that differ in policy", n, 0);
}
