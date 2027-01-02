//! The head of a file's revision chain (`content::revision_head`: a `file:v1` names the revision it replaces in
//! `refs.prev`; who may extend a chain is a person), replayed from `models/causal_kernel/check_revision.py` (fixture
//! `revision.json`).

use crate::common;
use ciris_kernel::content::{revision_head, ContentRow, Kind, RevisionHead};
use ciris_kernel::withdraws::Parties;
use common::{fixture, report};
use std::collections::BTreeMap;

struct Rv {
    id: String,
    signer: String,
    prev: Vec<String>,
}

impl ContentRow for Rv {
    type Id = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn kind(&self) -> Kind {
        Kind::Content
    }
    fn signer(&self) -> &String {
        &self.signer
    }
    fn head(&self) -> Option<&String> {
        None
    }
    fn prev(&self) -> &[String] {
        &self.prev
    }
}

#[test]
fn revision_head_replay() {
    let fx = fixture("revision.json");
    let (mut n, mut bad) = (0, 0);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let rows: Vec<Rv> = case
            .at("rows")
            .arr()
            .iter()
            .map(|r| Rv {
                id: r.at("id").s().to_string(),
                signer: r.at("signer").s().to_string(),
                prev: r.at("prev").strs(),
            })
            .collect();
        let refs: Vec<&Rv> = rows.iter().collect();
        let persons: BTreeMap<String, String> =
            case.at("persons").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
        // the persons reading (the crate's own is `seat::Persons::voice`; the model hands the map)
        let one = |a: &String, b: &String| a == b || persons.get(a).is_some_and(|p| Some(p) == persons.get(b));
        let got = Parties::inert(|inert| {
            let who = Parties { same_author: &one, same_person: &one, ..*inert };
            revision_head(&refs, &case.at("chain").s().to_string(), &who)
        });
        let mut ids: Vec<String> = match &got {
            RevisionHead::Head(i) | RevisionHead::Waits(i) => vec![i.clone()],
            RevisionHead::Contested(s) => s.iter().cloned().collect(),
        };
        ids.insert(0, got.as_str().to_string());
        let want = case.at("want").strs();
        n += 1;
        if ids != want {
            bad += 1;
            eprintln!("{name}: {ids:?}, want {want:?}");
        }
    }
    report("a file's revision head (check_revision.py, content::revision_head)", n, bad);
    assert_eq!(bad, 0);
}
