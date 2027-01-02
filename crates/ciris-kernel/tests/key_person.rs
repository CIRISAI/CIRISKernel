//! Differential: a key's person at a row (`seat::person_at`), against `models/causal_kernel/check_key_person.py`
//! (fixture `key_person.json`): each case's rows concluded under the seat rule, the person read at the row `at`.

use crate::common;
use ciris_kernel::cut::{Cut, CutSpec};
use ciris_kernel::key_end::KeyView;
use ciris_kernel::layers::{conclude, kept};
use ciris_kernel::seat::{
    author_person_at, author_revoker_at, key_evicted_at, nodes_of, person_at, person_keys, quorum_standing, seat_rule,
    self_roster_ends, stands, statement_voice_at, Obj, Quorum, Seats, StatementVoice,
};
use ciris_kernel::window::{self, Outcome};
use common::*;
use std::collections::{BTreeMap, BTreeSet};

#[test]
fn a_key_to_its_person_at_a_row() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let key = case.at("key").s().to_string();
        let want = case.at("person").opt_s().map(Obj::Key);
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let i = c.g.idx(&"at".to_string()).expect("the row asked at");
            let got = person_at(&c, i, &law, &DictCut, &key, &ciris_kernel::seat::Place::Any);
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: got {got:?}, expected {want:?}", case.at("name").s());
            }
        }
    }
    report("a key's person at a row (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// What a statement speaks for given the identity it signed as (`seat::statement_voice_at`), against check_key_person.py's
/// SV group: a party, or one of `kid_not_of_iss`, `seated_key_signs_as_itself`, `own_row`, `no_voice`.
#[test]
fn what_a_statement_speaks_for() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("statements").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let rid = case.at("row").s().to_string();
        let (kid, iss) = (case.at("kid").s().to_string(), case.at("iss").s().to_string());
        let own = case.at("own_row").b();
        let tag = case.at("tag").s().to_string();
        let party = case.at("party").opt_s().map(|x| x.to_string());
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let i = c.g.idx(&rid).expect("the row asked at");
            let got = statement_voice_at(&c, i, &law, &DictCut, &kid, &iss, own).expect("the row concluded");
            let got_party = match &got {
                StatementVoice::SpeaksFor(p) => Some(p.clone()),
                _ => None,
            };
            cases += 1;
            if got.as_str() != tag || got_party != party {
                bad += 1;
                eprintln!("  {}: got {got:?}, expected {tag} {party:?}", case.at("name").s());
            }
        }
    }
    report("what a statement speaks for (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// M10.5, M10.6: the party of a row a key AUTHORED (`seat::author_person_at`): the person, unless an end of the key's voice
/// the reader holds (a landed eviction, a revocation) does not reach the row (its ancestors, or `trusted_through`).
#[test]
fn the_party_of_an_authored_row() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("author").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let key = case.at("key").s().to_string();
        let rid = case.at("row").s().to_string();
        let want = case.at("person").opt_s().map(|x| x.to_string());
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let i = c.g.idx(&rid).expect("the row asked at");
            let got = author_person_at(&c, i, &law, &DictCut, &key);
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: got {got:?}, expected {want:?}", case.at("name").s());
            }
        }
    }
    report("the party of an authored row (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// M10.6': a consent revocation an ended key authored keeps the voice read in its own past (`seat::author_revoker_at`).
#[test]
fn the_party_of_a_revocation_an_ended_key_authored() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("revoker").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let key = case.at("key").s().to_string();
        let rid = case.at("row").s().to_string();
        let want = case.at("person").opt_s().map(|x| x.to_string());
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let i = c.g.idx(&rid).expect("the row asked at");
            let got = author_revoker_at(&c, i, &law, &DictCut, &key);
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: got {got:?}, expected {want:?}", case.at("name").s());
            }
        }
    }
    report("the party of an ended key's revocation (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_count_is_over_persons() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("counts").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let rid = case.at("row").s().to_string();
        let want = case.at("concludes").b();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            // a self roster's counted change concludes as a proposal; it stands where its count is met at the reading
            // (quorum_standing, the 0.6.12 quorum path), the reading of "concludes" the fixture records
            let got = c.g.idx(&rid).is_some_and(|i| stands(&c, &law, &DictCut, i));
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: concluded {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("a count over persons (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// The opener's own withdrawal (the review r78k): a window table entry of the fixture's own that reads the opener's
/// withdrawal over a member count; an opener whose key revoked itself (a key of no person) still withdraws as itself,
/// with no voter needed, as `window.py` reads it.
#[test]
fn the_openers_own_withdrawal() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("window_cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let want = case.at("outcome").s().to_string();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
                None,
            );
            let cut = Cut::new(&c, &spec);
            let i = c.g.idx(&case.at("opener").s().to_string()).expect("the opener");
            let got = match window::outcome(&c, i, &tables, &law, &spec, &|j| cut.counts(j)) {
                Outcome::None => "none".to_string(),
                Outcome::Open => "open".to_string(),
                Outcome::Contested => "contested".to_string(),
                Outcome::Landed(s) => s,
            };
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: got {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("the opener's own withdrawal (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// The keys a row reaches, for persist (the node set = audiences ∘ person_keys ∘ nodes_of): a person's live keys
/// (`seat::person_keys`) and an owner's nodes (`seat::nodes_of`) over the concluded set, against `seat.person_keys`
/// and `seat.nodes_of` (fixture sections `person_keys` and `nodes_of`), the rows as listed and in reverse.
#[test]
fn a_persons_keys_and_an_owners_nodes() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for (section, who, what) in [("person_keys", "person", "keys"), ("nodes_of", "owner", "nodes")] {
        for case in fx.at(section).arr() {
            let refs: BTreeMap<String, String> =
                case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
            let rows = rows_with_refs(case.at("rows").arr(), &refs);
            let k = case.at(who).s().to_string();
            let want: BTreeSet<String> = case.at(what).strs().into_iter().collect();
            for reversed in [false, true] {
                let mut rs = rows.clone();
                if reversed {
                    rs.reverse();
                }
                let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
                let got = if section == "person_keys" {
                    person_keys(&c, &law, &DictCut, &k, &ciris_kernel::seat::Place::Any)
                } else {
                    nodes_of(&c, &law, &DictCut, &k)
                };
                cases += 1;
                if got != want {
                    bad += 1;
                    eprintln!("  {section} {}: got {got:?}, expected {want:?}", case.at("name").s());
                }
            }
        }
    }
    report("a person's keys and an owner's nodes (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// A self roster's answers (0.6.12, CC 3.3.6.4, the quorum path): each case of `check_key_person.py`'s `ANSWER_CASES`
/// reads a proposal's standing at the current reading (`quorum_standing`: landed, refused, open, or no change), in
/// either arrival order. The answers are bounded causally (an answer whose own past holds the met count is ignored); a
/// key that answers both ways says nothing; an occurrence of a key already seated is no roster change.
#[test]
fn a_self_roster_change_stands_by_its_answers() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("answers").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let rid = case.at("row").s().to_string();
        let want = case.at("standing").s().to_string();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let got = match c.g.idx(&rid) {
                Some(i) if c.concluded(i) => match quorum_standing(&c, &law, &DictCut, None, i) {
                    Quorum::Landed => "landed",
                    Quorum::Refused => "refused",
                    Quorum::Open => "open",
                    Quorum::NoChange => "nochange",
                },
                _ => "unconcluded",
            };
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: standing {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("a self roster change stands by its answers (check_key_person.py)", cases, bad);
    assert!(cases > 0);
    assert_eq!(bad, 0);
}

/// A node's reception (`audience::receives`, 0.5.7): over each world of `check_key_person.py` (persons with devices,
/// a device that revoked itself, a key of two persons, an agent, nodes with two owners, a revoked owner, a node owned
/// by a device, a node that revoked itself, a node owned by a node), every key as a node and every key as a one-key
/// audience: `receives` with `seat::live_owner` equals the `owner_self`/`nodes_of` composition over the crate's own
/// persons, and both equal the reference's table (fixture section `receives`); `Everyone` reaches every node, and a
/// many-key audience reaches a node exactly when one of its keys does. Then the named cases (`receives_cases`).
#[test]
fn a_nodes_reception_is_the_owner_self_composition() {
    use ciris_kernel::audience::{owner_self, receives, Audience, PersonsOf};
    use ciris_kernel::seat::{live_owner, Persons};
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    let worlds = fx.at("receives").arr();
    let one = |k: &String| Audience::Keys(BTreeSet::from([k.clone()]));
    for (wi, world) in worlds.iter().enumerate() {
        let refs: BTreeMap<String, String> =
            world.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(world.at("rows").arr(), &refs);
        let table: BTreeMap<String, BTreeSet<String>> =
            world.at("receives").obj().iter().map(|(n, ks)| (n.clone(), ks.str_set())).collect();
        let keys: Vec<String> = table.keys().cloned().collect();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let held: Vec<&TRow> = c.cs().iter().map(|&i| c.g.row(i)).collect();
            let pp = Persons::over(&held, &law, &DictCut, None, ciris_kernel::key_end::none());
            let voice = |k: &String| pp.voice(k);
            let pkeys = |p: &String| person_keys(&c, &law, &DictCut, p, &ciris_kernel::seat::Place::Any);
            let person = PersonsOf { voice: &voice, keys: &pkeys };
            let nodes = |k: &String| nodes_of(&c, &law, &DictCut, k);
            let selves: BTreeMap<&String, BTreeSet<String>> =
                keys.iter().map(|k| (k, owner_self(k, &person, &nodes))).collect();
            for n in &keys {
                let o = live_owner(&c, &law, &DictCut, n);
                let got: BTreeSet<String> =
                    keys.iter().filter(|k| receives(&one(k), n, &person, o.as_ref())).cloned().collect();
                let comp: BTreeSet<String> = keys.iter().filter(|k| selves[k].contains(n)).cloned().collect();
                cases += 1;
                if got != comp || got != table[n] {
                    bad += 1;
                    eprintln!(
                        "  {} node {n}: receives for {got:?}, the composition {comp:?}, the reference {:?}",
                        world.at("name").s(),
                        table[n]
                    );
                }
                cases += 1;
                if !receives(&Audience::Everyone, n, &person, o.as_ref()) {
                    bad += 1;
                    eprintln!("  {} node {n}: Everyone not received", world.at("name").s());
                }
                // every pair of keys: received exactly when one of them is
                for (i, a) in keys.iter().enumerate() {
                    for b in &keys[i + 1..] {
                        let ab = Audience::Keys(BTreeSet::from([a.clone(), b.clone()]));
                        cases += 1;
                        if receives(&ab, n, &person, o.as_ref()) != (got.contains(a) || got.contains(b)) {
                            bad += 1;
                            eprintln!("  {} node {n}: the audience {{{a}, {b}}} differs", world.at("name").s());
                        }
                    }
                }
            }
            for case in fx.at("receives_cases").arr().iter().filter(|x| x.at("world").i() as usize == wi) {
                let n = case.at("node").s().to_string();
                let a = Audience::Keys(case.at("audience").str_set());
                let o = live_owner(&c, &law, &DictCut, &n);
                cases += 1;
                if receives(&a, &n, &person, o.as_ref()) != case.at("receives").b() {
                    bad += 1;
                    eprintln!("  {}: expected {}", case.at("name").s(), case.at("receives").b());
                }
            }
        }
    }
    report("a node's reception, the owner_self composition (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

/// A key view given as a table: every (row, key) signature counts but those listed (the fixture's `uncounted`).
struct TableView(BTreeSet<(String, String)>);

impl KeyView<String, String> for TableView {
    fn counts(&self, row: &String, key: &String) -> bool {
        !self.0.contains(&(row.clone(), key.clone()))
    }
}

/// DictCut, with a key view.
struct KeyCut<'k> {
    kv: Option<&'k dyn KeyView<String, String>>,
}

impl CutSpec<TRow> for KeyCut<'_> {
    type Slot = J;
    type Say = J;
    common::elect_hooks!();
    fn key_slot(&self, k: &String) -> J {
        DictCut.key_slot(k)
    }
    fn on_slots(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.on_slots(r)
    }
    fn cuts_of(&self, r: &TRow) -> BTreeSet<J> {
        DictCut.cuts_of(r)
    }
    fn says(&self, r: &TRow) -> J {
        DictCut.says(r)
    }
    fn need(&self, r: &TRow) -> usize {
        DictCut.need(r)
    }
    fn rejects(&self, r: &TRow) -> Vec<String> {
        DictCut.rejects(r)
    }
    fn is_voice_for(&self, cosign: &TRow, cut: &TRow) -> bool {
        DictCut.is_voice_for(cosign, cut)
    }
    fn key_view(&self) -> Option<&dyn KeyView<String, String>> {
        self.kv
    }
}

/// K1 on the person line (check_key_person.py's KV_LINE_CASES, fixture section `line_key_view`): the reader's own
/// rows seed its roster line only where its key's signature counts by the key view the spec carries. A thief's row
/// with p4's revoked key reaches the rival S1r: with the view (the table not counting p4 on it) p4's line takes up S1
/// and the admission concludes for p4; with no view, the thief's row seeds the line and p4 waits.
#[test]
fn the_person_line_reads_the_key_view() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("line_key_view").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let reader = case.at("reader").s().to_string();
        let rid = case.at("row").s().to_string();
        let want = case.at("concludes").b();
        let table = case.get("uncounted").filter(|u| !matches!(u, J::Null)).map(|u| {
            TableView(u.arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].s().to_string())).collect())
        });
        let spec = KeyCut { kv: table.as_ref().map(|t| t as &dyn KeyView<String, String>) };
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &spec, &|_| true), None);
            let (rc, _) = ciris_kernel::seat::for_reader(&c, &law, &spec, Some(&reader));
            let got = rc.g.idx(&rid).is_some_and(|i| stands(&rc, &law, &spec, i));
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: concluded {got}, expected {want}", case.at("name").s());
            }
        }
    }
    report("the person line reads the key view (check_key_person.py)", cases, bad);
    assert!(cases > 0);
    assert_eq!(bad, 0);
}

/// A landed lone-path eviction of a self roster is an end of the key everywhere the roster's ends are read
/// (`landed_evictions`, the one reading `Seats`, the key's ends and rule 4 share): a row of the evicted key before the
/// landing and in its past, concurrent with it, and after it, each read by `person_at`, `author_person_at`,
/// `statement_voice_at`, `person_keys` and a count; two evictions of each other, and a landing that says `refused`.
/// The rows conclude under the window rule (`landed_windows`), as the model's `landed_state` reads them.
#[test]
fn a_landed_lone_eviction_is_an_end_everywhere() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let windows = windows_of(fx.at("landed_windows"));
    let tables = |w: &String| windows.get(w).cloned();
    let spec = DictCut;
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("landed").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let read = case.at("read").s().to_string();
        let rid = case.at("row").opt_s();
        let key = case.at("key").opt_s().unwrap_or_default();
        let iss = case.at("iss").opt_s().unwrap_or_default();
        let own = case.at("own_row").b();
        let want = case.at("want");
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(
                kept(&rs, |_| true),
                |p| window::rule(p, &tables, &law, &spec).unwrap_or_else(|| seat_rule(p, &law, &spec, &|_| true)),
                None,
            );
            let at = rid.as_ref().map(|r| c.g.idx(r).expect("the row asked at"));
            let (got, expected): (String, String) = match read.as_str() {
                "person_at" => (
                    format!("{:?}", person_at(&c, at.unwrap(), &law, &spec, &key, &ciris_kernel::seat::Place::Any)),
                    format!("{:?}", want.opt_s().map(Obj::<String, _>::Key)),
                ),
                "author" => (
                    format!("{:?}", author_person_at(&c, at.unwrap(), &law, &spec, &key)),
                    format!("{:?}", want.opt_s()),
                ),
                "person_keys" => (
                    format!(
                        "{:?}",
                        person_keys(&c, &law, &spec, &key, &ciris_kernel::seat::Place::Any)
                            .into_iter()
                            .collect::<Vec<_>>()
                    ),
                    format!("{:?}", want.strs()),
                ),
                "stands" => (format!("{}", stands(&c, &law, &spec, at.unwrap())), format!("{}", want.b())),
                // CC 3.3.6.4: the key is ended for the row asked at (seat::key_evicted_at)
                "evicted_at" => (
                    format!("{}", key_evicted_at(&c, &law, &spec, rid.as_ref().expect("the row asked at"), &key)),
                    format!("{}", want.b()),
                ),
                "tips" => {
                    let q = Seats::new(&c, &law, &spec, None);
                    let mut ids: Vec<String> =
                        q.tips(&Obj::Row(key.clone())).into_iter().map(|i| c.g.row(i).id.clone()).collect();
                    ids.sort();
                    (format!("{:?}", ids), format!("{:?}", want.strs()))
                }
                "holders" => {
                    let q = Seats::new(&c, &law, &spec, None);
                    (
                        format!("{:?}", q.holders(&iss, &Obj::Row(key.clone()), None).into_iter().collect::<Vec<_>>()),
                        format!("{:?}", want.strs()),
                    )
                }
                "roster_ends" => (
                    format!("{:?}", self_roster_ends(&c, &law, &spec).into_iter().collect::<Vec<_>>()),
                    format!("{:?}", want.strs()),
                ),
                "voice" => {
                    let v = statement_voice_at(&c, at.unwrap(), &law, &spec, &key, &iss, own).expect("concluded");
                    let party = match &v {
                        StatementVoice::SpeaksFor(p) => Some(p.clone()),
                        _ => None,
                    };
                    (
                        format!("{} {:?}", v.as_str(), party),
                        format!("{} {:?}", want.arr()[0].s(), want.arr()[1].opt_s()),
                    )
                }
                other => panic!("unknown read {other}"),
            };
            cases += 1;
            if got != expected {
                bad += 1;
                eprintln!("  {}: got {got}, expected {expected}", case.at("name").s());
            }
        }
    }
    report("a landed lone eviction is an end everywhere (check_key_person.py)", cases, bad);
    assert_eq!(bad, 0);
}

// ---- one head per key (CC 2.4.1.1, CC 3.3.6.4, CC 3.1.3.2; the ruling of 2026-12-18): readings no fixture case asks directly ----

const HEAD_A: &str = "1111111111111111111111111111111111111111111111111111111111111111";
const HEAD_B: &str = "2222222222222222222222222222222222222222222222222222222222222222";

fn head_rows(extra: &[&str]) -> Vec<TRow> {
    let refs: BTreeMap<String, String> = [(format!("-16|{HEAD_A}"), "S"), (format!("-16|{HEAD_B}"), "S2")]
        .into_iter()
        .map(|(a, b)| (a.to_string(), b.to_string()))
        .collect();
    let founding = |id: &str, h: &str| {
        format!(
            r#"{{"id":"{id}","kind":"offer","signer":"k1","to":["k1"],"scope":"self","conf":"self","obj":[-16,"{h}"],"names":[],"on":[["seat","k1","self","{id}"]]}}"#
        )
    };
    let change = |id: &str, kind: &str, to: &str, by: &str, head: &str, policy: &str| {
        let cuts = if kind == "unseat" {
            format!(r#","cuts":[["seat","{to}","self","S2"]],"says":"out""#)
        } else {
            String::new()
        };
        format!(
            r#"{{"id":"{id}","kind":"{kind}","signer":"k1","to":["{to}"],"cosigners":[{by}],"scope":"self","conf":"group","policy":"{policy}","counted":"self","head":["{head}"],"names":["{head}"],"obj":[-16,"{HEAD_B}"],"on":[["seat","{to}","self","S2"]]{cuts}}}"#
        )
    };
    let mut all = vec![founding("S", HEAD_A), founding("S2", HEAD_B)];
    all.push(change("b3", "offer", "k3", r#""k3""#, "S2", "self_roster_add"));
    all.push(change("a2", "offer", "k2", r#""k3","k2""#, "b3", "self_roster_add"));
    all.extend(extra.iter().map(|s| s.to_string()));
    all.iter().map(|t| TRow::new(&parse(t), &refs)).collect()
}

/// An eviction that names the second record of a key's founding is over the key's one roster: it takes the key out of a seat
/// granted under that record. The same rows with the eviction naming the first record answer alike (the deciding test).
#[test]
fn an_eviction_naming_the_second_record_is_over_the_one_head() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let ev = r#"{"id":"e2","kind":"unseat","signer":"k1","to":["k3"],"cosigners":["k2"],"scope":"self","conf":"group","policy":"self_roster_evict","counted":"self","head":["a2"],"names":["a2"],"obj":[-16,"2222222222222222222222222222222222222222222222222222222222222222"],"cuts":[["seat","k3","self","S2"]],"says":"out","on":[["seat","k3","self","S2"]]}"#;
    let at = r#"{"id":"at","kind":"note","signer":"x","names":["e2","S"]}"#;
    let rows = head_rows(&[ev, at]);
    let c = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
    let i = c.g.idx(&"at".to_string()).expect("the row asked at");
    assert_eq!(person_at(&c, i, &law, &DictCut, &"k3".to_string(), &ciris_kernel::seat::Place::Any), None);
    assert_eq!(
        person_at(&c, i, &law, &DictCut, &"k2".to_string(), &ciris_kernel::seat::Place::Any),
        Some(Obj::Key("k1".to_string()))
    );
}

/// Asking for the second record's holders is asking for the head's; the second record has no tips of its own.
#[test]
fn the_second_record_is_asked_as_the_head() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let at = r#"{"id":"at","kind":"note","signer":"x","names":["a2"]}"#;
    let rows = head_rows(&[at]);
    let c = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
    let q = Seats::new(&c, &law, &DictCut, None);
    let (s, s2) = (Obj::Row("S".to_string()), Obj::Row("S2".to_string()));
    let want: BTreeSet<String> = ["k1", "k2", "k3"].into_iter().map(String::from).collect();
    assert_eq!(q.holders("self", &s, None), want);
    assert_eq!(q.holders("self", &s2, None), want);
    assert!(q.tips(&s2).is_empty());
    assert!(!q.tips(&s).is_empty());
}

/// A voice's records of two rooms are two heads: a device of one room has no standing in the other (CC 3.1.3.2), with both
/// records in the row's past.
#[test]
fn a_voice_keeps_its_rooms_apart_with_both_records_held() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let case = fx
        .at("cases")
        .arr()
        .iter()
        .find(|c| c.at("name").s().starts_with("one key, two rooms: both records named"))
        .expect("the case");
    let refs: BTreeMap<String, String> =
        case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let rows = rows_with_refs(case.at("rows").arr(), &refs);
    let c = conclude(kept(&rows, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
    let q = Seats::new(&c, &law, &DictCut, None);
    let set = |ks: &[&str]| -> BTreeSet<String> { ks.iter().map(|k| k.to_string()).collect() };
    assert_eq!(q.holders("key", &Obj::Row("vG".to_string()), None), set(&["rk:a0", "rk:a1"]));
    assert_eq!(q.holders("key", &Obj::Row("vH".to_string()), None), set(&["rk:a0", "rk:b1"]));
}

/// A voice is an agent's where EVERY first record of it that is read says so (`KEY_KIND.md` 5d; check_key_person.py): of two first
/// records, one that is no word of the first key is enough for a person's list. The add under the record that says agent has only that
/// record in its own past and concludes nothing, with the other record held or not. The add under the other record concludes, and
/// stands with the record that says agent held beside it.
#[test]
fn a_voice_is_an_agents_where_every_first_record_says_so() {
    let fx = fixture("key_person.json");
    let law = law_of(fx.at("law"));
    let case = fx
        .at("cases")
        .arr()
        .iter()
        .find(|c| {
            c.at("name")
                .s()
                .starts_with("same-room records disagreeing on agent typing, the first typed: the voice has")
        })
        .expect("the case");
    let refs: BTreeMap<String, String> =
        case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let rows = rows_with_refs(case.at("rows").arr(), &refs);
    let pick = |ids: &[&str]| -> Vec<&TRow> { rows.iter().filter(|r| ids.contains(&r.id.as_str())).collect() };
    let concluded = |set: &[&TRow], id: &str| {
        let c = conclude(set.iter().copied(), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
        c.concluded_id(&id.to_string())
    };
    // `vA` says agent, `vB` does not. The add under `vA`: nothing, alone and with the other record held
    assert!(!concluded(&pick(&["vA", "vA+1"]), "vA+1"));
    assert!(!concluded(&pick(&["vA", "vA+1", "vB"]), "vA+1"));
    // the add under `vB`: concluded, alone and with the record that says agent held
    assert!(concluded(&pick(&["vB", "vB+1"]), "vB+1"));
    assert!(concluded(&pick(&["vA", "vB", "vB+1"]), "vB+1"));
    // and it stands there: the room key is on the voice's list
    let set = pick(&["vA", "vB", "vB+1"]);
    let c = conclude(set.iter().copied(), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
    let q = Seats::new(&c, &law, &DictCut, None);
    assert!(q.holders("key", &Obj::Row("vB".to_string()), None).contains("rk:b1"));
}

/// Which keys are a person's, read FOR A READER (CC 3.3.6.4, `READER_KEYS.md`): `seat::person_keys_for` with a reader, and the persons `audience` reads
/// (`Persons::over_read`), against `check_reader_keys.py` (fixture `reader_keys.json`), the rows as listed and in reverse. With no reader the answer is
/// `seat::person_keys`'s, the answer of today.
#[test]
fn a_persons_keys_read_for_a_reader() {
    use ciris_kernel::seat::{person_keys_for, Persons, Place};
    let fx = fixture("reader_keys.json");
    let law = seat_law(&fx);
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let person = case.at("person").s().to_string();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            for r in case.at("readers").arr() {
                let reader = r.at("reader").opt_s();
                let want: BTreeSet<String> = r.at("keys").strs().into_iter().collect();
                let got = person_keys_for(&c, &law, &DictCut, &person, &Place::Any, reader.as_ref());
                cases += 1;
                if got != want {
                    bad += 1;
                    eprintln!("{}: reader {reader:?}: {got:?}, model {want:?}", case.at("name").s());
                }
                // the persons the audience reads: the voice of each key of the person is the person
                let pp = Persons::over_read(
                    &c,
                    &law,
                    &DictCut,
                    None,
                    ciris_kernel::key_end::none(),
                    &Place::Any,
                    reader.as_ref(),
                );
                for k in &want {
                    cases += 1;
                    if pp.voice(k).as_ref() != Some(&person) && k != &person {
                        bad += 1;
                        eprintln!("{}: reader {reader:?}: the voice of {k} is not {person}", case.at("name").s());
                    }
                }
            }
        }
    }
    report("a person's keys read for a reader (check_reader_keys.py)", cases, bad);
    assert!(cases >= 60);
    assert_eq!(bad, 0);
}

/// A COUNT reads each voice in its own row's past, where that row's acknowledgement of the changes in its past voids what a reader that kept a removal voids
/// (`seat::ballot_void`), and for the reader asking (`for_reader`): CIRISConstitution#338 on CIRISKernel#232, `READER_KEYS.md` (Counts), `check_reader_keys.py`
/// (fixture `reader_keys.json`, `counts` and `elections`), the rows as listed and in reverse. An election reads no reader (CC 4.5.13).
#[test]
fn a_count_reads_a_voice_in_its_own_past_and_for_a_reader() {
    let fx = fixture("reader_keys.json");
    let law = seat_law(&fx);
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("counts").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let rid = case.at("row").s().to_string();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            for r in case.at("readers").arr() {
                let reader = r.at("reader").opt_s();
                let want = r.at("met").b();
                let (rc, _) = ciris_kernel::seat::for_reader(&c, &law, &DictCut, reader.as_ref());
                let got = rc.g.idx(&rid).is_some_and(|i| stands(&rc, &law, &DictCut, i));
                cases += 1;
                if got != want {
                    bad += 1;
                    eprintln!("  {}: reader {reader:?}: concluded {got}, model {want}", case.at("name").s());
                }
            }
        }
    }
    for case in fx.at("elections").arr() {
        let refs: BTreeMap<String, String> =
            case.at("refs").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        let rows = rows_with_refs(case.at("rows").arr(), &refs);
        let rid = case.at("row").s().to_string();
        let want = case.at("met").b();
        for reversed in [false, true] {
            let mut rs = rows.clone();
            if reversed {
                rs.reverse();
            }
            let c = conclude(kept(&rs, |_| true), |p| seat_rule(p, &law, &DictCut, &|_| true), None);
            let got = c.g.idx(&rid).is_some_and(|i| stands(&c, &law, &DictCut, i));
            cases += 1;
            if got != want {
                bad += 1;
                eprintln!("  {}: concluded {got}, model {want}", case.at("name").s());
            }
        }
    }
    report("a count reads a voice in its own past and for a reader (check_reader_keys.py)", cases, bad);
    assert!(cases >= 40);
    assert_eq!(bad, 0);
}
