//! Differential (kernel 0.9.0): the study record read (CC 3.1.12) against `models/causal_kernel/study.py` (fixture
//! `study.json`, written by `check_study.py`): the group read of the four families, the door of a row from facts, the findings
//! carried beside an answer.

use crate::common;
use ciris_kernel::graph::Graph;
use ciris_kernel::layers::Concluded;
use ciris_kernel::study::{door, read, Act, Answer, Finding, StudyRow};
use common::*;

struct SRow {
    id: String,
    signer: String,
    dimension: String,
    record: String,
    act: Act,
    names: Vec<String>,
    score: Option<i64>,
    record_len: Option<usize>,
    evidence: usize,
    wire_ok: bool,
    findings: Vec<Finding>,
}

impl ciris_kernel::Row for SRow {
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

impl StudyRow for SRow {
    fn dimension(&self) -> &str {
        &self.dimension
    }
    fn record(&self) -> &str {
        &self.record
    }
    fn act(&self) -> Act {
        self.act
    }
    fn wire_ok(&self) -> bool {
        self.wire_ok
    }
    fn score(&self) -> Option<i64> {
        self.score
    }
    fn record_len(&self) -> Option<usize> {
        self.record_len
    }
    fn evidence_count(&self) -> usize {
        self.evidence
    }
    fn findings(&self) -> &[Finding] {
        &self.findings
    }
}

fn srow(j: &J) -> SRow {
    SRow {
        id: j.at("id").s().to_string(),
        signer: j.at("signer").s().to_string(),
        dimension: j.at("dimension").s().to_string(),
        record: j.at("record").s().to_string(),
        act: match j.at("act").s() {
            "plain" => Act::Plain,
            "supersedes" => Act::Supersedes,
            "recants" => Act::Recants,
            "withdraws" => Act::Withdraws,
            other => panic!("act {other}"),
        },
        names: j.at("names").strs(),
        score: if j.at("score").is_null() { None } else { Some(j.at("score").i()) },
        record_len: if j.at("record_len").is_null() { None } else { Some(j.at("record_len").i() as usize) },
        evidence: j.at("evidence").i() as usize,
        wire_ok: j.at("wire_ok").b(),
        findings: j
            .at("findings")
            .strs()
            .iter()
            .map(|f| match f.as_str() {
                "study_record_not_json" => Finding::RecordNotJson,
                "study_record_schema" => Finding::RecordSchema,
                "study_record_fails" => Finding::RecordFails,
                "study_blob_not_the_rows" => Finding::BlobNotTheRows,
                other => panic!("finding {other}"),
            })
            .collect(),
    }
}

// the answers, written as the model writes them: [signer, dimension, record, word, ids (a string or a list), findings]
type Said = (String, String, String, String, Vec<String>, Vec<(String, String)>);

fn rendered(rows: &[SRow]) -> Vec<Said> {
    // the host holds no row the door refuses: a row naming one waits
    let held: Vec<&SRow> = rows.iter().filter(|r| door(*r).is_none()).collect();
    // a row concludes where every row it names is held and concluded (the caller presents the concluded set, as for `derived::claims`)
    let g = Graph::new(held.iter().copied());
    let mut done = vec![false; g.len()];
    while let Some(i) = (0..g.len())
        .find(|&i| !done[i] && ciris_kernel::Row::names(g.row(i)).iter().all(|n| g.idx(n).is_some_and(|j| done[j])))
    {
        done[i] = true;
    }
    let c = Concluded::with(g, Some(done));
    read(&c)
        .into_iter()
        .map(|((s, d, r), st)| {
            let (word, ids) = match st.answer {
                Answer::One(i) => ("one", vec![i]),
                Answer::Ended(i) => ("ended", vec![i]),
                Answer::NoAnswer(v) => ("no_answer", v),
            };
            let f = st.findings.into_iter().map(|(i, f)| (i, f.as_str().to_string())).collect();
            (s, d, r, word.to_string(), ids, f)
        })
        .collect()
}

fn wanted(j: &J) -> Vec<Said> {
    j.arr()
        .iter()
        .map(|w| {
            let w = w.arr();
            (
                w[0].s().to_string(),
                w[1].s().to_string(),
                w[2].s().to_string(),
                w[3].s().to_string(),
                w[4].strs(),
                w[5].arr().iter().map(|p| (p.arr()[0].s().to_string(), p.arr()[1].s().to_string())).collect(),
            )
        })
        .collect()
}

fn run(table: &str, label: &str) {
    let fx = fixture("study.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at(table).arr() {
        let rows: Vec<SRow> = case.at("rows").arr().iter().map(srow).collect();
        let want = wanted(case.at("want"));
        // every order of the rows reads the same
        let mut reversed: Vec<SRow> = case.at("rows").arr().iter().map(srow).collect();
        reversed.reverse();
        for r in [&rows, &reversed] {
            n += 1;
            let got = rendered(r);
            if got != want {
                bad += 1;
                eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
            }
        }
    }
    report(label, n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn a_study_record_is_read_by_its_group() {
    run("cases", "a study record is read by its group's heads (check_study.py cases)");
}

#[test]
fn a_study_group_in_every_small_world() {
    run("sample", "a study group over small worlds in two orders (check_study.py sweep sample)");
}

#[test]
fn the_door_of_a_study_row() {
    let fx = fixture("study.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("door").arr() {
        let r = srow(case.at("row"));
        let got = door(&r).map(|d| d.as_str().to_string());
        let want = case.at("want").opt_s();
        n += 1;
        if got != want {
            bad += 1;
            eprintln!("  {}: crate {got:?}, model {want:?}", case.at("name").s());
        }
    }
    report("a study row is refused from facts only (check_study.py door)", n, bad);
    assert_eq!(bad, 0);
}
