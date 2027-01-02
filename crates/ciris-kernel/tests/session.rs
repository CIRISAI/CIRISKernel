//! Which occurrence holds a session (`session::holder`) against `models/causal_kernel/check_session.py` (fixture `session.json`).

use crate::common;
use ciris_kernel::session::{holder, Holder, SessionRow, SESSION_CLAIM_MAX_MS};
use common::{fixture, report, J};

struct Claim {
    id: String,
    signer: String,
    subject: String,
    keyed: bool,
    claimed_at: i64,
    valid_until: Option<i64>,
    held_since: Option<i64>,
    supersedes: Option<String>,
}
impl SessionRow for Claim {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn subject(&self) -> &String {
        &self.subject
    }
    fn has_key_members(&self) -> bool {
        self.keyed
    }
    fn claimed_at(&self) -> i64 {
        self.claimed_at
    }
    fn valid_until(&self) -> Option<i64> {
        self.valid_until
    }
    fn held_since(&self) -> Option<i64> {
        self.held_since
    }
    fn supersedes(&self) -> Option<&String> {
        self.supersedes.as_ref()
    }
}

fn opt_i(j: &J) -> Option<i64> {
    if j.is_null() {
        None
    } else {
        Some(j.i())
    }
}

fn claim(j: &J) -> Claim {
    Claim {
        id: j.at("id").s().to_string(),
        signer: j.at("signer").s().to_string(),
        subject: j.at("subject").s().to_string(),
        keyed: !j.at("community").is_null() && !j.at("session").is_null(),
        claimed_at: j.at("claimed_at").i(),
        valid_until: opt_i(j.at("valid_until")),
        held_since: opt_i(j.at("held_since")),
        supersedes: j.at("supersedes").opt_s(),
    }
}

fn word(h: Holder<String, String>) -> Vec<String> {
    match h {
        Holder::Holder { key, claim, place } => vec!["holder".into(), key, claim, place.to_string()],
        Holder::Unclaimed => vec!["none".into()],
        Holder::Waits(ids) => {
            let mut v = vec!["wait".to_string()];
            v.extend(ids);
            v
        }
    }
}

fn want(j: &J) -> Vec<String> {
    j.arr()
        .iter()
        .flat_map(|x| match x {
            J::Arr(v) => v.iter().map(|y| y.s().to_string()).collect::<Vec<_>>(),
            J::Int(i) => vec![i.to_string()],
            other => vec![other.s().to_string()],
        })
        .collect()
}

#[test]
fn session_holder_replay() {
    let fx = fixture("session.json");
    assert_eq!(fx.at("max_ms").i(), SESSION_CLAIM_MAX_MS);
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("cases").arr() {
        let mut rows: Vec<Claim> = c.at("claims").arr().iter().map(claim).collect();
        let now = c.at("now").i();
        for rev in [false, true] {
            if rev {
                rows.reverse();
            }
            n += 1;
            let got = word(holder(&rows, now));
            if got != want(c.at("want")) {
                bad += 1;
                eprintln!(
                    "{}: crate {got:?}, fixture {:?}{}",
                    c.at("name").s(),
                    want(c.at("want")),
                    if rev { " (reversed)" } else { "" }
                );
            }
        }
    }
    report("which occurrence holds a session (check_session.py)", n, bad);
    assert_eq!(bad, 0);
}
