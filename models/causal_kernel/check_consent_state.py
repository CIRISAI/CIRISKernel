#!/usr/bin/env python3
"""
check_consent_state.py: a party's stance toward a target, the per-party boundary fold (consent_state.py; rust
`consent_state::stance_fold`, `stance_fold_with_basis`; CC 3.3.1, as the Constitution corrected it on 2026-12-01).

The cases: a grant; a revocation after it; a grant after a revocation that names it, and one that does not; revoking the
newest grant never resurrecting an older one; a grant at the boundary; concurrent grants (scopes unite) and a later grant
replacing an earlier by causal past; another party's grant not restoring, and another party's revocation not ending, a
party's consent; the latest of two revocations being the one a regrant names; a revocation stating no instant; the
target's own end; a stance word not read; and the basis of each (BASIS: the frontier grants with their own scopes, the frontier revocations, the end rows). And the planted breaks of consent_state.py.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes tests/fixtures/consent_state.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import consent_state as CS  # noqa: E402

R = CS.row
G1 = R("g1", "A", "granted", 1, (), ("a",))
RV = R("rv", "A", "revoked", 3, ("g1",))
CASES = [
    # (name, rows, whose, target_end (ids of the target's end rows), want)
    ("no row: no consent", [], "A", (), "none"),
    ("a grant", [G1], "A", (), "granted a"),
    ("a revocation after the grant revokes", [G1, RV], "A", (), "revoked"),
    ("a grant after the revocation, naming it, grants again",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",))], "A", (), "granted b"),
    ("a grant after the revocation that names nothing does not undo it",
     [G1, RV, R("g2", "A", "granted", 5, (), ("b",))], "A", (), "revoked"),
    ("a grant naming a grant, not the revocation, does not undo it",
     [G1, RV, R("g2", "A", "granted", 5, ("g1",), ("b",))], "A", (), "revoked"),
    ("revoking the newest grant never resurrects an older one",
     [G1, R("g2", "A", "granted", 2, (), ("b",)), R("rv", "A", "revoked", 3, ("g2",))], "A", (), "revoked"),
    ("a grant at the boundary is out, though it names the revocation",
     [G1, RV, R("g2", "A", "granted", 3, ("rv",), ("b",))], "A", (), "revoked"),
    ("a grant stating no instant after a revocation is out",
     [G1, RV, R("g2", "A", "granted", None, ("rv",), ("b",))], "A", (), "revoked"),
    ("a grant stating no instant with no revocation counts", [R("g0", "A", "granted", None, (), ("a",))], "A", (), "granted a"),
    ("a grant concurrent with a revocation that does not name it is out",
     [G1, R("rv", "A", "revoked", 3), R("g2", "A", "granted", 2, (), ("b",))], "A", (), "revoked"),
    ("two grants concurrent: both count, scopes unite", [G1, R("g2", "A", "granted", 2, (), ("b",))], "A", (), "granted a,b"),
    ("a later grant that has the earlier in its past replaces it",
     [G1, R("g2", "A", "granted", 2, ("g1",), ("b",))], "A", (), "granted b"),
    ("a grant naming a revocation and an older grant: the replacement stands",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("g3", "A", "granted", 6, ("g2",), ("c",))], "A", (), "granted c"),
    ("two revocations: the latest is the one a regrant names",
     [G1, RV, R("rv2", "A", "revoked", 6, ("rv",)), R("g2", "A", "granted", 7, ("rv2",), ("b",))], "A", (), "granted b"),
    ("a regrant naming only the earlier of two revocations does not undo",
     [G1, RV, R("rv2", "A", "revoked", 6, ("rv",)), R("g2", "A", "granted", 7, ("rv",), ("b",))], "A", (), "revoked"),
    ("a regrant with the older revocation in its past, concurrent with a newer one, is out",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("rv2", "A", "revoked", 4, ("g1",))], "A", (), "revoked"),
    ("a regrant with the latest revocation in its past, concurrent with an earlier one, is out too",
     [G1, RV, R("rv0", "A", "revoked", 2, ("g1",)), R("g2", "A", "granted", 5, ("rv",), ("b",))], "A", (), "revoked"),
    ("a regrant extending the regrant that named the revocation still counts",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("g3", "A", "granted", 6, ("g2",), ("c",))], "A", (), "granted c"),
    ("a revocation stating no instant: a grant naming it counts",
     [G1, R("rv", "A", "revoked", None, ("g1",)), R("g2", "A", "granted", 4, ("rv",), ("b",))], "A", (), "granted b"),
    ("a revocation stating no instant: a grant not naming it does not",
     [G1, R("rv", "A", "revoked", None, ("g1",)), R("g2", "A", "granted", 4, (), ("b",))], "A", (), "revoked"),
    ("another party's grant after the revocation does not restore it",
     [G1, RV, R("g9", "B", "granted", 5, ("rv",), ("z",))], "A", (), "revoked"),
    ("and is that party's own consent", [G1, RV, R("g9", "B", "granted", 5, ("rv",), ("z",))], "B", (), "granted z"),
    ("another party's revocation does not end this party's consent",
     [G1, R("rv9", "B", "revoked", 3, ("g1",))], "A", (), "granted a"),
    ("a party with no row", [G1], "B", (), "none"),
    ("the target ended: ended, whatever the stances", [G1], "A", ("e1",), "ended"),
    ("the target ended over a revocation: ended", [G1, RV], "A", ("e1",), "ended"),
    ("a stance word not read is no consent", [R("x", "A", "pending", 1)], "A", (), "none"),
    ("two concurrent grants with overlapping scopes: each keeps its own",
     [R("g1", "A", "granted", 1, (), ("a", "b")), R("g2", "A", "granted", 2, (), ("b", "c"))], "A", (), "granted a,b,c"),
    ("the target ended with two end rows: both are the basis", [G1], "A", ("e1", "e2"), "ended"),
    ("another party's later revocation is not this party's basis",
     [G1, RV, R("rv9", "B", "revoked", 4, ("rv",))], "A", (), "revoked"),
]
# the basis of every case: [(row id, scope)], sorted by id (the rows the stance rests on)
BASIS = {
    "no row: no consent": [],
    "a grant": [("g1", ("a",))],
    "a revocation after the grant revokes": [("rv", ())],
    "a grant after the revocation, naming it, grants again": [("g2", ("b",))],
    "a grant after the revocation that names nothing does not undo it": [("rv", ())],
    "a grant naming a grant, not the revocation, does not undo it": [("rv", ())],
    "revoking the newest grant never resurrects an older one": [("rv", ())],
    "a grant at the boundary is out, though it names the revocation": [("rv", ())],
    "a grant stating no instant after a revocation is out": [("rv", ())],
    "a grant stating no instant with no revocation counts": [("g0", ("a",))],
    "a grant concurrent with a revocation that does not name it is out": [("rv", ())],
    "two grants concurrent: both count, scopes unite": [("g1", ("a",)), ("g2", ("b",))],
    "a later grant that has the earlier in its past replaces it": [("g2", ("b",))],
    "a grant naming a revocation and an older grant: the replacement stands": [("g3", ("c",))],
    "two revocations: the latest is the one a regrant names": [("g2", ("b",))],
    "a regrant naming only the earlier of two revocations does not undo": [("rv2", ())],
    "a regrant with the older revocation in its past, concurrent with a newer one, is out": [("rv", ()), ("rv2", ())],
    "a regrant with the latest revocation in its past, concurrent with an earlier one, is out too":
        [("rv", ()), ("rv0", ())],
    "a regrant extending the regrant that named the revocation still counts": [("g3", ("c",))],
    "a revocation stating no instant: a grant naming it counts": [("g2", ("b",))],
    "a revocation stating no instant: a grant not naming it does not": [("rv", ())],
    "another party's grant after the revocation does not restore it": [("rv", ())],
    "and is that party's own consent": [("g9", ("z",))],
    "another party's revocation does not end this party's consent": [("g1", ("a",))],
    "a party with no row": [],
    "the target ended: ended, whatever the stances": [("e1", ())],
    "the target ended over a revocation: ended": [("e1", ())],
    "a stance word not read is no consent": [],
    "two concurrent grants with overlapping scopes: each keeps its own": [("g1", ("a", "b")), ("g2", ("b", "c"))],
    "the target ended with two end rows: both are the basis": [("e1", ()), ("e2", ())],
    "another party's later revocation is not this party's basis": [("rv", ())],
}
PLANTS = ("boundary_unread", "boundary_open", "unnamed_regrant_counts", "latest_revocation_only", "other_party_restores",
          "other_party_revokes", "target_withdraw_unread", "basis_all_grants", "basis_union_scope",
          "basis_all_revocations")


def check(plant=None):
    CS.MUT.clear()
    if plant:
        CS.MUT.add(plant)
    try:
        out = []
        for n, rows, who, te, want in CASES:
            got = CS.stance_fold(rows, who, bool(te))
            if got != want:
                out.append("%s: got %s, want %s" % (n, got, want))
            got, basis = CS.stance_fold_with_basis(rows, who, te)
            if (got, basis) != (want, BASIS[n]):
                out.append("%s: basis got %s %s, want %s %s" % (n, got, basis, want, BASIS[n]))
        return out
    finally:
        CS.MUT.clear()


def fixture():
    def enc(r):
        return dict(r, names=list(r["names"]), scope=list(r["scope"]))
    return {"source": "models/causal_kernel/check_consent_state.py",
            "cases": [{"name": n, "rows": [enc(r) for r in rows], "whose": who, "target_ended": bool(te),
                       "target_end": list(te), "want": CS.stance_fold(rows, who, bool(te)),
                       "basis": [[i, list(sc)] for i, sc in CS.stance_fold_with_basis(rows, who, te)[1]]} for n, rows, who, te, want in CASES]}


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-24s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
