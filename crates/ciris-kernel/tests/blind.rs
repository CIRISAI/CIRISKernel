//! The blind rule (CC 2.6.1.10): hand-written cases, and the differential against `models/causal_kernel/blind.py`
//! (fixture `blind.json`, written by `check_blind.py`). The crate reads no payload: each row states how it carries
//! the member.

use crate::common;
use ciris_kernel::blind::{admits, blinds, read, Answer, Blind, BlindRow, Carried, Refusal, BLIND, GAP_READ};
use common::{fixture, report, J};

struct Row<'a> {
    family: &'a str,
    note: Carried,
}

impl BlindRow for Row<'_> {
    fn family(&self) -> &str {
        self.family
    }
    fn carries(&self, member: &str) -> Carried {
        if member == "body.note" {
            self.note
        } else {
            Carried::Absent
        }
    }
}

fn word(a: Answer) -> &'static str {
    match a {
        Answer::Admitted => "admitted",
        Answer::Refused(r) => r.as_str(),
    }
}

fn carried(w: &str) -> Carried {
    match w {
        "absent" => Carried::Absent,
        "blind" => Carried::Blind,
        "clear" => Carried::Clear,
        _ => panic!("carried {w}"),
    }
}

struct Fx<'a> {
    family: &'a str,
    carries: Vec<(String, Carried)>,
}

impl BlindRow for Fx<'_> {
    fn family(&self) -> &str {
        self.family
    }
    fn carries(&self, member: &str) -> Carried {
        self.carries.iter().find(|(m, _)| m == member).map_or(Carried::Absent, |(_, c)| *c)
    }
}

fn fx_row<'a>(c: &'a J) -> Fx<'a> {
    let carries = match c.at("carries") {
        J::Obj(m) => m.iter().map(|(k, v)| (k.clone(), carried(v.s()))).collect(),
        _ => Vec::new(),
    };
    Fx { family: c.at("family").s(), carries }
}

#[test]
fn the_blind_rule() {
    use Answer::{Admitted, Refused};
    // (family, how body.note is carried, answer)
    let cases = [
        ("consent:deletion_complete", Carried::Clear, Refused(Refusal::BlindMemberSealed)),
        ("consent:deletion_complete", Carried::Blind, Admitted),
        ("consent:deletion_complete", Carried::Absent, Admitted),
        ("consent:deletion_sla:30", Carried::Clear, Refused(Refusal::BlindMemberSealed)),
        ("preserve_request", Carried::Clear, Admitted),
        ("act:ack", Carried::Clear, Refused(Refusal::BlindMemberSealed)),
        ("act:ack", Carried::Blind, Admitted),
        ("window:open", Carried::Clear, Refused(Refusal::BlindMemberSealed)),
        ("no_such_family:x", Carried::Absent, Refused(Refusal::FamilyUnknown)),
        ("accord:lifecycle:start", Carried::Clear, Refused(Refusal::BlindMemberSealed)),
    ];
    let (mut n, mut bad) = (0, 0);
    for (family, note, want) in cases {
        n += 1;
        let got = admits(&Row { family, note });
        if got != want {
            bad += 1;
            eprintln!("admits {family} {note:?}: got {got:?}, want {want:?}");
        }
    }
    // the cells as the table states them: the pin has no gap; a gap, were there one, is read as body.note
    n += 3;
    for (family, want) in [
        ("act:ack", Some(Blind::Members(&["body.note"]))),
        ("preserve_request", Some(Blind::Members(&[]))),
        ("no_such_family:x", None),
    ] {
        if blinds(family) != want {
            bad += 1;
            eprintln!("blinds {family}: want {want:?}");
        }
    }
    assert_eq!(GAP_READ, &["body.note"]);
    assert_eq!(Refusal::BlindMemberSealed.as_str(), "blind_member_sealed");
    assert_eq!(Refusal::FamilyUnknown.as_str(), "family_unknown");
    assert_eq!(BLIND.iter().filter(|(_, b)| *b == Blind::Undecided).count(), 0);
    // the gap path, for a future gap: a gap cell is read as body.note, a cell of members as its own
    n += 3;
    for (cell, want) in [
        (Blind::Undecided, &["body.note"][..]),
        (Blind::Members(&[]), &[][..]),
        (Blind::Members(&["body.note", "body.other"]), &["body.note", "body.other"][..]),
    ] {
        if read(cell) != want {
            bad += 1;
            eprintln!("read {cell:?}: want {want:?}");
        }
    }
    report("the blind rule (CC 2.6.1.10, hand-written cases)", n, bad);
    assert_eq!(bad, 0);
}

#[test]
fn the_blind_rule_against_the_model() {
    let fx = fixture("blind.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr().iter().chain(fx.at("sweep").arr().iter()) {
        let row = fx_row(case);
        let got = word(admits(&row));
        n += 1;
        if got != case.at("want").s() {
            bad += 1;
            eprintln!("  {}: crate {got}, model {}", row.family, case.at("want").s());
        }
    }
    for c in fx.at("reads").arr() {
        let cell = match c.at("cell") {
            J::Null => Blind::Undecided,
            J::Arr(m) => Blind::Members(Box::leak(
                m.iter()
                    .map(|x| &*Box::leak(x.s().to_string().into_boxed_str()))
                    .collect::<Vec<&'static str>>()
                    .into_boxed_slice(),
            )),
            other => panic!("read cell {other:?}"),
        };
        let want: Vec<&str> = c.at("members").arr().iter().map(|x| x.s()).collect();
        n += 1;
        if read(cell) != want.as_slice() {
            bad += 1;
            eprintln!("  read {cell:?}: crate {:?}, model {want:?}", read(cell));
        }
    }
    for c in fx.at("cells").arr() {
        let family = c.at("family").s();
        let want = match c.at("cell") {
            J::Str(_) => None,
            J::Null => Some(Blind::Undecided),
            J::Arr(m) => Some(Blind::Members(Box::leak(
                m.iter()
                    .map(|x| &*Box::leak(x.s().to_string().into_boxed_str()))
                    .collect::<Vec<&'static str>>()
                    .into_boxed_slice(),
            ))),
            other => panic!("cell {other:?}"),
        };
        n += 1;
        if blinds(family) != want {
            bad += 1;
            eprintln!("  cell {family}: crate {:?}, model {want:?}", blinds(family));
        }
    }
    report("the blind rule against blind.py (check_blind.py)", n, bad);
    assert_eq!(bad, 0);
}
