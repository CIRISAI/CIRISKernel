//! Differential: where a row that states no `cohort_scope` is placed (CC 2.6.1.11), against
//! `models/causal_kernel/root_placement.py` (fixture `root_placement.json`, written by `check_root_placement.py`)
//! through `audience::placement_of` and `audience::place`. The cases are the model's own: an accord row first, a
//! stated scope read as stated, a key record or seat binding stating none (waits, or federation under a Valid bundle),
//! any other family stating none (Invalid); the worlds are held sets of RootPlacement.tla's universe, each row read over
//! the genesis input its held bundles give it.

use crate::common;
use ciris_kernel::audience::{
    is_accord_row, place, AudienceRow, Genesis, Joins, Needs, PersonsOf, Placed, Reading, BUNDLE_NAMED_FAMILIES,
};
use common::*;
use std::collections::BTreeSet;

struct PRow {
    id: String,
    family: String,
    stated: Option<String>,
    genesis: Genesis,
    signer: String,
}

impl AudienceRow for PRow {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn family(&self) -> &str {
        &self.family
    }
    fn scope(&self) -> &str {
        self.stated.as_deref().unwrap_or("self")
    }
    fn stated_scope(&self) -> Option<&str> {
        self.stated.as_deref()
    }
    fn genesis(&self) -> Genesis {
        self.genesis
    }
    fn room(&self) -> Option<&String> {
        None
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn named(&self) -> &[String] {
        &[]
    }
    fn names(&self) -> &[String] {
        &[]
    }
    fn concluded(&self) -> bool {
        true
    }
}

fn row(family: &str, stated: Option<&str>, genesis: &str) -> PRow {
    PRow {
        id: "x".into(),
        family: family.into(),
        stated: stated.map(|s| s.to_string()),
        genesis: match genesis {
            "valid" => Genesis::Valid,
            "held" => Genesis::Held,
            "absent" => Genesis::Absent,
            g => panic!("a genesis the fixture does not write: {g}"),
        },
        signer: "a".into(),
    }
}

// a reading in the fixture's form
fn enc(r: Reading<'_>) -> Vec<String> {
    match r {
        Reading::At(s) => vec!["at".into(), s.into()],
        Reading::Wait(Needs::GenesisBundle) => vec!["wait".into()],
        Reading::Invalid => vec!["invalid".into()],
    }
}

fn want(j: &J) -> Vec<String> {
    j.strs()
}

#[test]
fn placement_of_cases_and_worlds() {
    let fx = fixture("root_placement.json");
    let (mut n, mut bad) = (0, 0);
    // no rooms, no persons, no member changes: only the stated-nothing reading is asked of `place`
    let no_room = |_: &String| BTreeSet::<String>::new();
    let vo = |_: &String| None::<String>;
    let pk = |_: &String| BTreeSet::<String>::new();
    let person = PersonsOf { voice: &vo, keys: &pk };
    let joins = Joins { history: &|_| None, at_head: &|_, _| Ok(BTreeSet::new()) };
    for c in fx.at("cases").arr() {
        let r = row(c.at("family").s(), c.at("stated").opt_s().as_deref(), c.at("genesis").s());
        let got = enc(ciris_kernel::audience::placement_of(&r, r.genesis));
        // the refusal's detail, where it carries one (`edition2_payload_invalid`: `cohort_scope`)
        let detail = match place(&r, &no_room, &person, &joins) {
            Placed::Refused(x) => x.detail().map(String::from),
            _ => None,
        };
        n += 1;
        // a row the reading finds Invalid is refused at the door with the detail `cohort_scope` (CC 2.1); any other
        // row carries no such detail here
        let invalid = want(c.at("answer")) == ["invalid"];
        if invalid != (detail.as_deref() == Some("cohort_scope")) {
            bad += 1;
            eprintln!("place {} {}: the detail is {detail:?}", c.at("family").s(), c.at("genesis").s());
        }
        if got != want(c.at("answer")) {
            bad += 1;
            eprintln!("{}: got {got:?}, want {:?}", c.at("name").s(), want(c.at("answer")));
        }
    }
    for w in fx.at("worlds").arr() {
        for c in w.at("rows").arr() {
            let r = row(c.at("family").s(), c.at("stated").opt_s().as_deref(), c.at("genesis").s());
            let got = enc(ciris_kernel::audience::placement_of(&r, r.genesis));
            n += 1;
            if got != want(c.at("answer")) {
                bad += 1;
                eprintln!("{} / {}: got {got:?}, want {:?}", w.at("name").s(), c.at("id").s(), want(c.at("answer")));
            }
        }
    }
    report("a row that states no placement (root_placement.py)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn place_reads_an_unplaced_row() {
    let fx = fixture("root_placement.json");
    let no_room = |_: &String| BTreeSet::new();
    let voice = |_: &String| None;
    let keys = |_: &String| BTreeSet::new();
    let person = PersonsOf { voice: &voice, keys: &keys };
    let joins = Joins { history: &|_| None, at_head: &|_, _| Ok(BTreeSet::new()) };
    let (mut n, mut bad) = (0, 0);
    for c in fx.at("wired").arr() {
        let r = row(c.at("family").s(), None, c.at("genesis").s());
        let got: Vec<String> = match place(&r, &no_room, &person, &joins) {
            Placed::Placed(p, _) => vec!["placed".into(), p.word().into()],
            Placed::WaitBundle => vec!["wait".into(), "genesis_bundle".into()],
            Placed::Refused(x) => vec!["refused".into(), x.as_str().into()],
            other => panic!("an answer the fixture does not write: {other:?}"),
        };
        n += 1;
        if got != want(c.at("answer")) {
            bad += 1;
            eprintln!(
                "place {} {}: got {got:?}, want {:?}",
                c.at("family").s(),
                c.at("genesis").s(),
                want(c.at("answer"))
            );
        }
    }
    report("place over a row that states no placement (audience.py rule 8)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_defaults_and_the_families() {
    // an implementer that does not present absence: `stated_scope` is `Some(scope())`, and nothing moves
    struct Plain(String);
    impl AudienceRow for Plain {
        type Id = String;
        type Key = String;
        fn id(&self) -> &String {
            &self.0
        }
        fn family(&self) -> &str {
            "chat:msg"
        }
        fn scope(&self) -> &str {
            "community"
        }
        fn room(&self) -> Option<&String> {
            None
        }
        fn signer(&self) -> &String {
            &self.0
        }
        fn named(&self) -> &[String] {
            &[]
        }
        fn names(&self) -> &[String] {
            &[]
        }
        fn concluded(&self) -> bool {
            true
        }
    }
    let p = Plain("p".into());
    assert_eq!(p.stated_scope(), Some("community"));
    assert_eq!(p.genesis(), Genesis::Absent);
    assert_eq!(ciris_kernel::audience::placement_of(&p, Genesis::Absent), Reading::At("community"));
    assert_eq!(BUNDLE_NAMED_FAMILIES, &["key:record", "identity:occurrence"]);
    assert!(is_accord_row("accord:invoke:constitutional:h1") && is_accord_row("accord:lifecycle"));
    assert!(
        is_accord_row("accord:lifecycle:renewal") && !is_accord_row("accord:other") && !is_accord_row("accord:invoke")
    );
}
