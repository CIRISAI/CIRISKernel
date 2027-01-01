//! The planes (CC 5.4.3) and the shaped link's constants (`constants.tsv` at pin 13e13bf): hand-written cases, each
//! stating the sentence of the text it reads, and the differential against `models/causal_kernel/planes.py` (fixture
//! `planes.json`, written by `check_planes.py`). Edge's frame limit is an input of the link, not a crate constant.

use crate::common;
use ciris_kernel::planes::{
    bulk_family, file_family, plane, plane_bytes, LinkShaping, Plane, Refusal, LARGE_ROW_BYTES, SHAPED_FILE_MAX_BYTES,
    SHAPED_FRAME_BYTES, SHAPED_LINK_BOUND,
};
use common::{fixture, report};

// Edge's frame limit as these cases state it: 64 KiB and 64 bytes (an input of the link, not the file bound)
const FRAME: u64 = 65_600;

#[test]
fn planes_and_constants() {
    use LinkShaping::{None as NoShaping, Offering};
    let shaped_only = LinkShaping::ShapedOnly { frame_limit: FRAME };
    use Plane::{Bulk, Row, Single};
    assert_eq!(
        (SHAPED_FRAME_BYTES, SHAPED_FILE_MAX_BYTES, LARGE_ROW_BYTES, SHAPED_LINK_BOUND),
        (1_400, 16_384, 65_536, 8)
    );
    let big = SHAPED_FILE_MAX_BYTES + 1;
    type Want = Result<Plane, Refusal>;
    // (family, whole size, link shaping, answer)
    let cases: [(&str, u64, LinkShaping, Want); 37] = [
        ("identity:occurrence", 300, NoShaping, Ok(Single)),
        ("chat:message", big, NoShaping, Ok(Single)),
        ("identity:occurrence", 300, Offering, Ok(Row)),
        ("identity:occurrence_revocation", 300, Offering, Ok(Row)),
        ("consent:state:{stance}", 300, Offering, Ok(Row)),
        ("accord:lifecycle", 300, Offering, Ok(Row)),
        ("image:small", LARGE_ROW_BYTES, Offering, Ok(Row)),
        ("image:small", LARGE_ROW_BYTES + 1, Offering, Ok(Bulk)),
        ("chat:message", 300, Offering, Ok(Bulk)),
        ("file:v1", 1_000, Offering, Ok(Bulk)),
        ("file:v1", LARGE_ROW_BYTES + 1, Offering, Ok(Bulk)),
        ("identity:occurrence", 300, shaped_only, Ok(Row)),
        ("chat:message", 300, shaped_only, Ok(Row)),
        // the row of a large file (no bytes, 900 encoded) and of a 16 KiB file with its bytes inline (16,500) are rows
        ("file:v1", 900, shaped_only, Ok(Row)),
        ("file:v1", 16_500, shaped_only, Ok(Row)),
        ("file:v1", big, shaped_only, Ok(Row)),
        ("image:small", big, shaped_only, Ok(Row)),
        ("image:small", FRAME, shaped_only, Ok(Row)),
        ("image:small", FRAME + 1, shaped_only, Err(Refusal::ShapedFrameLimit)),
        ("stream:head", FRAME + 1, shaped_only, Err(Refusal::ShapedFrameLimit)),
        ("stream:head", 300, shaped_only, Ok(Row)),
        ("stream:head", 300, Offering, Ok(Bulk)),
        ("stream:head", 300, NoShaping, Ok(Single)),
        ("accord:lifecycle", 300, shaped_only, Ok(Row)),
        ("consent:state:{stance}", big, shaped_only, Ok(Row)),
        ("file:v1", 0, shaped_only, Ok(Row)),
        ("delivery_ack:abc123", 300, Offering, Ok(Bulk)),
        ("delivery_ack:abc123", 300, shaped_only, Ok(Row)),
        ("chat:message", FRAME, shaped_only, Ok(Row)),
        ("chat:message", FRAME + 1, shaped_only, Err(Refusal::ShapedFrameLimit)),
        ("file:v1", FRAME, shaped_only, Ok(Row)),
        ("file:v1", FRAME + 1, shaped_only, Err(Refusal::ShapedFrameLimit)),
        ("stream:session", 300, Offering, Ok(Row)),
        ("file:v1", 16_384, shaped_only, Ok(Row)),
        ("image:small", 40_000, shaped_only, Ok(Row)),
        ("image:small", 16_385, Offering, Ok(Row)),
        ("image:small", 65_537, Offering, Ok(Bulk)),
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
    // the explicit list, matched by pattern: each of the four families, and none of its neighbours
    for (family, want) in [
        ("chat:message", true),
        ("chat:", false),
        ("chat", false),
        ("file:v1", true),
        ("file:", false),
        ("stream:head", true),
        ("stream:head:v1", false),
        ("stream:chunk", false),
        ("delivery_ack:s1", true),
        ("delivery_ack", false),
        ("identity:occurrence", false),
        ("image:small", false),
        ("chatter:x", false),
    ] {
        if bulk_family(family) != want {
            bad += 1;
            eprintln!("bulk_family {family}: want {want}");
        }
        n += 1;
    }
    // the fetch of a file's bytes, by its declared size (CC 3.1.3.4, CC 5.4.3, pre10)
    let fetches: [(u64, LinkShaping, Want); 9] = [
        (20_000, NoShaping, Ok(Single)),
        (SHAPED_FILE_MAX_BYTES, shaped_only, Ok(Row)),
        (big, shaped_only, Err(Refusal::TooLarge)),
        (20_000, shaped_only, Err(Refusal::TooLarge)),
        (0, shaped_only, Ok(Row)),
        (1_000_000_000, shaped_only, Err(Refusal::TooLarge)),
        (20_000, LinkShaping::ShapedOnly { frame_limit: u64::MAX }, Err(Refusal::TooLarge)),
        (20_000, Offering, Ok(Bulk)),
        (100, Offering, Ok(Bulk)),
    ];
    for (size, link, want) in fetches {
        n += 1;
        let got = plane_bytes(size, link);
        if got != want {
            bad += 1;
            eprintln!("plane_bytes {size} {link:?}: got {got:?}, want {want:?}");
        }
    }
    // Edge's limit is the link's own: a smaller one binds a small row, and never a file's row's size by the file bound
    let edge = |frame_limit| LinkShaping::ShapedOnly { frame_limit };
    n += 3;
    if plane("chat:message", 2_000, edge(1_500)) != Err(Refusal::ShapedFrameLimit) {
        bad += 1;
    }
    if plane("chat:message", 90_000, edge(u64::MAX)) != Ok(Row) {
        bad += 1;
    }
    if plane("file:v1", big, edge(u64::MAX)) != Ok(Row) {
        bad += 1;
    }
    assert!(Refusal::TooLarge.as_str().contains("too large to access over shaped links"));
    report("the two planes (CC 5.4.3, hand-written cases)", n, bad);
    assert_eq!(bad, 0);
}

fn shaping_of(word: &str, frame_limit: u64) -> LinkShaping {
    match word {
        "none" => LinkShaping::None,
        "offering" => LinkShaping::Offering,
        "shaped_only" => LinkShaping::ShapedOnly { frame_limit },
        other => panic!("shaping {other}"),
    }
}

fn word_of(a: Result<Plane, Refusal>) -> &'static str {
    match a {
        Ok(Plane::Single) => "single",
        Ok(Plane::Row) => "row",
        Ok(Plane::Bulk) => "bulk",
        Err(Refusal::TooLarge) => "too_large",
        Err(Refusal::ShapedFrameLimit) => "frame_limit",
    }
}

/// every case and sweep world of the model, and the family lists; Edge's frame limit is each case's own input
#[test]
fn the_planes_against_the_model() {
    let fx = fixture("planes.json");
    let (mut n, mut bad) = (0usize, 0usize);
    for case in fx.at("planes").arr().iter().chain(fx.at("sweep").arr().iter()) {
        let (family, size) = (case.at("family").s(), case.at("size").i() as u64);
        let link = shaping_of(case.at("shaping").s(), case.at("frame_limit").i() as u64);
        let got = word_of(plane(family, size, link));
        n += 1;
        if got != case.at("want").s() {
            bad += 1;
            eprintln!("  {family} {size} {link:?}: crate {got}, model {}", case.at("want").s());
        }
    }
    for f in fx.at("fetches").arr() {
        let link = shaping_of(f.at("shaping").s(), 0);
        let got = word_of(plane_bytes(f.at("size").i() as u64, link));
        n += 1;
        if got != f.at("want").s() {
            bad += 1;
            eprintln!("  fetch {} {link:?}: crate {got}, model {}", f.at("size").i(), f.at("want").s());
        }
    }
    for f in fx.at("families").arr() {
        let family = f.at("family").s();
        n += 1;
        if bulk_family(family) != f.at("bulk").b() || file_family(family) != f.at("file").b() {
            bad += 1;
            eprintln!("  family {family}: bulk {} file {}", bulk_family(family), file_family(family));
        }
    }
    report("the two planes against planes.py (check_planes.py)", n, bad);
    assert_eq!(bad, 0);
}
