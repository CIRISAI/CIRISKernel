//! The two planes (CC 5.4.3) and the shaped link's constants (`constants.tsv` at pin 13e13bf): hand-written cases,
//! each stating the sentence of the text it reads.

mod common;
use ciris_kernel::planes::{plane, plane_for, Plane, SHAPED_FILE_MAX_BYTES, SHAPED_FRAME_BYTES, SHAPED_LINK_BOUND};
use common::report;

#[test]
fn planes_and_constants() {
    use Plane::{Bulk, Row};
    assert_eq!((SHAPED_FRAME_BYTES, SHAPED_FILE_MAX_BYTES, SHAPED_LINK_BOUND), (1_400, 65_536, 8));
    let big = SHAPED_FILE_MAX_BYTES + 1;
    // (family, whole size, shaped-only end, plane)
    let cases: [(&str, u64, bool, Plane); 14] = [
        ("identity:occurrence", 300, false, Row),
        ("identity:occurrence_revocation", 300, false, Row),
        ("consent:state:{stance}", 300, false, Row),
        ("post:{kind}", 4_096, false, Row),
        ("chat:message", 300, false, Bulk),
        ("file:v1", 1_000, false, Bulk),
        ("file:v1", SHAPED_FILE_MAX_BYTES, false, Bulk),
        ("chat:message", 300, true, Row),
        ("file:v1", SHAPED_FILE_MAX_BYTES, true, Row),
        ("file:v1", big, true, Bulk),
        ("file:v1", big, false, Bulk),
        ("image:small", SHAPED_FILE_MAX_BYTES, false, Row),
        ("image:small", big, false, Bulk),
        ("identity:occurrence", big, true, Bulk),
    ];
    let (mut n, mut bad) = (0, 0);
    for (family, size, only, want) in cases {
        n += 1;
        let got = plane_for(family, size, only);
        if got != want || (!only && plane(family, size) != want) {
            bad += 1;
            eprintln!("plane {family} {size} shaped_only {only}: got {got:?}, want {want:?}");
        }
    }
    report("the two planes (CC 5.4.3, hand-written cases)", n, bad);
    assert_eq!(bad, 0);
}
