//! The planes (CC 5.4.3) and the shaped link's constants (`constants.tsv` at pin 13e13bf): hand-written cases, each
//! stating the sentence of the text it reads.

mod common;
use ciris_kernel::planes::{
    plane, LinkShaping, Plane, Refusal, SHAPED_FILE_MAX_BYTES, SHAPED_FRAME_BYTES, SHAPED_LINK_BOUND,
};
use common::report;

#[test]
fn planes_and_constants() {
    use LinkShaping::{None as NoShaping, Offering, ShapedOnly};
    use Plane::{Bulk, Row, Single};
    assert_eq!((SHAPED_FRAME_BYTES, SHAPED_FILE_MAX_BYTES, SHAPED_LINK_BOUND), (1_400, 65_536, 8));
    let big = SHAPED_FILE_MAX_BYTES + 1;
    type Want = Result<Plane, Refusal>;
    // (family, whole size, link shaping, answer)
    let cases: [(&str, u64, LinkShaping, Want); 22] = [
        ("identity:occurrence", 300, NoShaping, Ok(Single)),
        ("chat:message", big, NoShaping, Ok(Single)),
        ("identity:occurrence", 300, Offering, Ok(Row)),
        ("identity:occurrence_revocation", 300, Offering, Ok(Row)),
        ("consent:state:{stance}", 300, Offering, Ok(Row)),
        ("accord:lifecycle", 300, Offering, Ok(Row)),
        ("image:small", SHAPED_FILE_MAX_BYTES, Offering, Ok(Row)),
        ("image:small", big, Offering, Ok(Bulk)),
        ("chat:message", 300, Offering, Ok(Bulk)),
        ("file:v1", 1_000, Offering, Ok(Bulk)),
        ("file:v1", big, Offering, Ok(Bulk)),
        ("identity:occurrence", 300, ShapedOnly, Ok(Row)),
        ("chat:message", 300, ShapedOnly, Ok(Row)),
        ("file:v1", SHAPED_FILE_MAX_BYTES, ShapedOnly, Ok(Row)),
        ("file:v1", big, ShapedOnly, Err(Refusal::TooLarge)),
        ("image:small", big, ShapedOnly, Err(Refusal::TooLarge)),
        ("stream:session", 300, ShapedOnly, Err(Refusal::NoStream)),
        ("stream:session", 300, Offering, Ok(Bulk)),
        ("stream:session", 300, NoShaping, Ok(Single)),
        ("accord:lifecycle", 300, ShapedOnly, Ok(Row)),
        ("consent:state:{stance}", big, ShapedOnly, Err(Refusal::TooLarge)),
        ("file:v1", 0, ShapedOnly, Ok(Row)),
    ];
    let (mut n, mut bad) = (0, 0);
    for (family, size, link, want) in cases {
        n += 1;
        let got = plane(family, size, link);
        if got != want {
            bad += 1;
            eprintln!("plane {family} {size} {link:?}: got {got:?}, want {want:?}");
        }
    }
    assert!(Refusal::TooLarge.as_str().contains("too large to access over shaped links"));
    report("the two planes (CC 5.4.3, hand-written cases)", n, bad);
    assert_eq!(bad, 0);
}
