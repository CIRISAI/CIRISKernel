#!/usr/bin/env python3
"""
check_planes.py: planes.py, which link a thing rides (CC 5.4.3).

  1. the named case table (CASES): each states the sentence of the text it reads, or says that it is Edge's input;
  2. a bounded sweep (family, whole size at every edge, shaping, frame limit) against an ORACLE written separately as a
     table of expected answers per shaping, not by the model's early returns;
  3. the planted breaks of planes.py, each of which must change a named case or a sweep world.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/planes.json).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import planes as PL  # noqa: E402

F = PL.SHAPED_FILE_MAX
L = PL.LARGE_ROW
FR = PL.FRAME_DEFAULT
# (name, family, size, shaping, frame_limit, want)
CASES = [
    ("none: one link, unshaped", "identity:occurrence", 300, "none", FR, "single"),
    ("none: no bound applies", "chat:message", F + 1, "none", FR, "single"),
    ("offering: an identity row rides the shaped link", "identity:occurrence", 300, "offering", FR, "row"),
    ("offering: a revocation rides the shaped link", "identity:occurrence_revocation", 300, "offering", FR, "row"),
    ("offering: a consent row rides the shaped link", "consent:state:{stance}", 300, "offering", FR, "row"),
    ("offering: an accord row rides the shaped link", "accord:lifecycle", 300, "offering", FR, "row"),
    ("offering: 64 KiB exactly is a row", "image:small", L, "offering", FR, "row"),
    ("offering: over 64 KiB is bulk", "image:small", L + 1, "offering", FR, "bulk"),
    ("offering: chat is bulk", "chat:message", 300, "offering", FR, "bulk"),
    ("offering: a file is bulk", "file:v1", 1000, "offering", FR, "bulk"),
    ("offering: a stream head is bulk (as shipped)", "stream:head", 300, "offering", FR, "bulk"),
    ("offering: an ack is bulk (as shipped)", "delivery_ack:abc123", 300, "offering", FR, "bulk"),
    ("offering: another stream row is a row", "stream:session", 300, "offering", FR, "row"),
    ("shaped-only: an identity row", "identity:occurrence", 300, "shaped_only", FR, "row"),
    ("shaped-only: chat is held too", "chat:message", 300, "shaped_only", FR, "row"),
    ("shaped-only: the row of a large file (no bytes, 900 encoded) rides as any row", "file:v1", 900, "shaped_only", FR,
     "row"),
    ("shaped-only: the row of a 16 KiB file with its bytes inline (16500 encoded) rides", "file:v1", 16500,
     "shaped_only", FR, "row"),
    ("shaped-only: a file row over 16 KiB encoded is a row, not too large", "file:v1", F + 1, "shaped_only", FR, "row"),
    ("shaped-only: an empty file row", "file:v1", 0, "shaped_only", FR, "row"),
    ("shaped-only: the text's refusal is of a file, not another row", "image:small", F + 1, "shaped_only", 10 ** 9,
     "row"),
    ("shaped-only: a non-file row of 40000 is a row, the file bound does not bind it", "image:small", 40000, "shaped_only", FR,
     "row"),
    ("offering: 16385 of a non-bulk family is a row", "image:small", 16385, "offering", FR, "row"),
    ("offering: 65537 of a non-bulk family is bulk", "image:small", 65537, "offering", FR, "bulk"),
    ("shaped-only: Edge's limit refuses another row", "image:small", FR + 1, "shaped_only", FR, "frame_limit"),
    ("shaped-only: Edge's limit, exactly, crosses", "image:small", FR, "shaped_only", FR, "row"),
    ("shaped-only: a stream head over Edge's limit", "stream:head", FR + 1, "shaped_only", FR, "frame_limit"),
    ("shaped-only: chat over Edge's limit", "chat:message", FR + 1, "shaped_only", FR, "frame_limit"),
    ("shaped-only: chat at Edge's limit", "chat:message", FR, "shaped_only", FR, "row"),
    ("shaped-only: a file row over Edge's limit is a row over the limit", "file:v1", FR + 1, "shaped_only", FR,
     "frame_limit"),
    ("shaped-only: a file row of 70000 against a 1500 limit is over the limit", "file:v1", 70000, "shaped_only", 1500,
     "frame_limit"),
    ("shaped-only: Edge's smaller limit binds a small row", "chat:message", 2000, "shaped_only", 1500, "frame_limit"),
    ("shaped-only: Edge's larger limit carries a larger row", "chat:message", 90000, "shaped_only", 10 ** 6, "row"),
    ("shaped-only: a consent row of any size within the limit", "consent:state:{stance}", F + 1, "shaped_only", FR,
     "row"),
    ("shaped-only: an ack", "delivery_ack:abc123", 300, "shaped_only", FR, "row"),
    ("shaped-only: an accord row", "accord:lifecycle", 300, "shaped_only", FR, "row"),
]
# (family, bulk, file)
FAMILIES = [
    ("chat:message", True, False), ("chat:", False, False), ("chat", False, False), ("file:v1", True, True),
    ("file:", False, False), ("file", False, False), ("stream:head", True, False), ("stream:head:v1", False, False),
    ("stream:chunk", False, False), ("delivery_ack:s1", True, False), ("delivery_ack", False, False),
    ("identity:occurrence", False, False), ("image:small", False, False), ("chatter:x", False, False),
    ("filesystem:x", False, False),
]
# (name, size = the file's declared whole size, shaping, want): the FETCH of a file's bytes (plane_bytes)
FETCHES = [
    ("fetch: none, one link", 20000, "none", "single"),
    ("fetch: shaped-only, a file of 16384 (its bytes ride in its row) answers row", F, "shaped_only", "row"),
    ("fetch: shaped-only, a file of 16385 is too large", F + 1, "shaped_only", "too_large"),
    ("fetch: shaped-only, 20000 is too large", 20000, "shaped_only", "too_large"),
    ("fetch: shaped-only, an empty size answers row", 0, "shaped_only", "row"),
    ("fetch: shaped-only, a huge file is too large", 10 ** 9, "shaped_only", "too_large"),
    ("fetch: offering, bulk", 20000, "offering", "bulk"),
    ("fetch: offering, a small size is still bulk", 100, "offering", "bulk"),
]
BLOBS = [("file:v1", True), ("provenance:build_manifest:linux-x86_64", True), ("provenance:file_manifest:linux-x86_64", True),
         ("agent_files:build:linux-x86_64", True), ("provenance:build_manifest:linux-x86_64:locale:en", False),
         ("provenance:build_manifest:", False), ("provenance:build_manifest", False), ("agent_files:chat:linux", False),
         ("custody:ack", False), ("chat:message", False), ("provenance:slsa:3", False)]
PLANTS = ["blob_family_file_only", "chat_not_bulk", "offering_size_unread", "shaped_file_unread", "frame_limit_ignored", "frame_limit_fixed",
          "file_prefix_loose", "too_large_any_family", "none_is_row", "head_not_bulk", "row_of_large_file_refused",
          "fetch_bound_inclusive", "fetch_offering_row"]


def oracle(family, size, shaping, frame_limit):
    is_file = family.startswith("file:") and len(family) > len("file:")
    is_bulk = (family.startswith("chat:") and len(family) > 5) or is_file or family == "stream:head" or \
        (family.startswith("delivery_ack:") and len(family) > 13)
    table = {
        "none": "single",
        "offering": "bulk" if (size > L or is_bulk) else "row",
        "shaped_only": "frame_limit" if size > frame_limit else "row",
    }
    return table[shaping]


def oracle_bytes(size, shaping):
    return {"none": "single", "offering": "bulk", "shaped_only": "too_large" if size > F else "row"}[shaping]


def sweep():
    fams = ["chat:message", "file:v1", "file:", "stream:head", "delivery_ack:x", "stream:session", "image:small",
            "identity:occurrence"]
    sizes = [0, 300, 1500, 1501, F - 1, F, F + 1, L, L + 1, FR - 1, FR, FR + 1, 10 ** 7]
    for f, z, sh, fl in itertools.product(fams, sizes, ("none", "offering", "shaped_only"), (1500, FR, 10 ** 9)):
        yield f, z, sh, fl


def problems_of_cases():
    bad = []
    for name, f, z, sh, fl, want in CASES:
        got = PL.plane(f, z, sh, fl)
        if got != want:
            bad.append("%s: got %s, want %s" % (name, got, want))
    for name, z, sh, want in FETCHES:
        got = PL.plane_bytes(z, sh)
        if got != want:
            bad.append("%s: got %s, want %s" % (name, got, want))
    for f, b, fi in FAMILIES:
        if (PL.bulk_family(f), PL.file_family(f)) != (b, fi):
            bad.append("family %s: got %s, want %s" % (f, (PL.bulk_family(f), PL.file_family(f)), (b, fi)))
    for f, want in BLOBS:
        if PL.blob_family(f) != want:
            bad.append("blob family %s: got %s, want %s" % (f, PL.blob_family(f), want))
    return bad


def sweep_problems(limit=3, first=False):
    bad, n = [], 0
    for z, sh in itertools.product([0, 300, F - 1, F, F + 1, L, L + 1, 10 ** 7], ("none", "offering", "shaped_only")):
        n += 1
        if PL.plane_bytes(z, sh) != oracle_bytes(z, sh):
            bad.append("sweep fetch %d %s: model %s, oracle %s" % (z, sh, PL.plane_bytes(z, sh), oracle_bytes(z, sh)))
            if first:
                return bad[:limit] + ["sweep: fetch world differs"]
    for f, z, sh, fl in sweep():
        n += 1
        got, want = PL.plane(f, z, sh, fl), oracle(f, z, sh, fl)
        if got != want:
            bad.append("sweep %s %d %s %d: model %s, oracle %s" % (f, z, sh, fl, got, want))
            if first:
                break
    return bad[:limit] + (["sweep: %d of %d worlds differ" % (len(bad), n)] if bad else [])


def misses(plant=None):
    PL.MUT.clear()
    if plant:
        PL.MUT.add(plant)
    try:
        hit = problems_of_cases()
        return hit or (sweep_problems(1, first=True) if plant else [])
    finally:
        PL.MUT.clear()


def fixture():
    return {"source": "models/causal_kernel/check_planes.py",
            "planes": [{"name": n, "family": f, "size": z, "shaping": sh, "frame_limit": fl, "want": w}
                       for n, f, z, sh, fl, w in CASES],
            "fetches": [{"name": n, "size": z, "shaping": sh, "want": w} for n, z, sh, w in FETCHES],
            "sweep": [{"family": f, "size": z, "shaping": sh, "frame_limit": fl, "want": PL.plane(f, z, sh, fl)}
                      for f, z, sh, fl in sweep()],
            "families": [{"family": f, "bulk": b, "file": fi} for f, b, fi in FAMILIES]}


def main():
    problems = problems_of_cases() + sweep_problems()
    caught = 0
    for p in PLANTS:
        h = misses(p)
        caught += bool(h)
        print("  plant %-22s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:100]) if h else "NOT CAUGHT"))
        if not h:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d fetches, %d families, %d sweep worlds, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(FETCHES), len(FAMILIES),
             sum(1 for _ in sweep()), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
