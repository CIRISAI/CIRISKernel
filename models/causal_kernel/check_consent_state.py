#!/usr/bin/env python3
"""
check_consent_state.py: a party's stance toward a target, the per-party boundary fold (consent_state.py; rust
`consent_state::stance_fold`; CC 3.3.1, as the Constitution corrected it on 2026-12-01).

The cases: a grant; a revocation after it; a grant after a revocation that names it, and one that does not; revoking the
newest grant never resurrecting an older one; a grant at the boundary; concurrent grants (scopes unite) and a later grant
replacing an earlier by causal past; another party's grant not restoring, and another party's revocation not ending, a
party's consent; the latest of two revocations being the one a regrant names; a revocation stating no instant; the
target's own end; a stance word not read. And the planted breaks of consent_state.py.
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
    # (name, rows, whose, target_ended, want)
    ("no row: no consent", [], "A", False, "none"),
    ("a grant", [G1], "A", False, "granted a"),
    ("a revocation after the grant revokes", [G1, RV], "A", False, "revoked"),
    ("a grant after the revocation, naming it, grants again",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",))], "A", False, "granted b"),
    ("a grant after the revocation that names nothing does not undo it",
     [G1, RV, R("g2", "A", "granted", 5, (), ("b",))], "A", False, "revoked"),
    ("a grant naming a grant, not the revocation, does not undo it",
     [G1, RV, R("g2", "A", "granted", 5, ("g1",), ("b",))], "A", False, "revoked"),
    ("revoking the newest grant never resurrects an older one",
     [G1, R("g2", "A", "granted", 2, (), ("b",)), R("rv", "A", "revoked", 3, ("g2",))], "A", False, "revoked"),
    ("a grant at the boundary is out, though it names the revocation",
     [G1, RV, R("g2", "A", "granted", 3, ("rv",), ("b",))], "A", False, "revoked"),
    ("a grant stating no instant after a revocation is out",
     [G1, RV, R("g2", "A", "granted", None, ("rv",), ("b",))], "A", False, "revoked"),
    ("a grant stating no instant with no revocation counts", [R("g0", "A", "granted", None, (), ("a",))], "A", False, "granted a"),
    ("a grant concurrent with a revocation that does not name it is out",
     [G1, R("rv", "A", "revoked", 3), R("g2", "A", "granted", 2, (), ("b",))], "A", False, "revoked"),
    ("two grants concurrent: both count, scopes unite", [G1, R("g2", "A", "granted", 2, (), ("b",))], "A", False, "granted a,b"),
    ("a later grant that has the earlier in its past replaces it",
     [G1, R("g2", "A", "granted", 2, ("g1",), ("b",))], "A", False, "granted b"),
    ("a grant naming a revocation and an older grant: the replacement stands",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("g3", "A", "granted", 6, ("g2",), ("c",))], "A", False, "granted c"),
    ("two revocations: the latest is the one a regrant names",
     [G1, RV, R("rv2", "A", "revoked", 6, ("rv",)), R("g2", "A", "granted", 7, ("rv2",), ("b",))], "A", False, "granted b"),
    ("a regrant naming only the earlier of two revocations does not undo",
     [G1, RV, R("rv2", "A", "revoked", 6, ("rv",)), R("g2", "A", "granted", 7, ("rv",), ("b",))], "A", False, "revoked"),
    ("a regrant with the older revocation in its past, concurrent with a newer one, is out",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("rv2", "A", "revoked", 4, ("g1",))], "A", False, "revoked"),
    ("a regrant with the latest revocation in its past, concurrent with an earlier one, is out too",
     [G1, RV, R("rv0", "A", "revoked", 2, ("g1",)), R("g2", "A", "granted", 5, ("rv",), ("b",))], "A", False, "revoked"),
    ("a regrant extending the regrant that named the revocation still counts",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("g3", "A", "granted", 6, ("g2",), ("c",))], "A", False, "granted c"),
    ("a revocation stating no instant: a grant naming it counts",
     [G1, R("rv", "A", "revoked", None, ("g1",)), R("g2", "A", "granted", 4, ("rv",), ("b",))], "A", False, "granted b"),
    ("a revocation stating no instant: a grant not naming it does not",
     [G1, R("rv", "A", "revoked", None, ("g1",)), R("g2", "A", "granted", 4, (), ("b",))], "A", False, "revoked"),
    ("another party's grant after the revocation does not restore it",
     [G1, RV, R("g9", "B", "granted", 5, ("rv",), ("z",))], "A", False, "revoked"),
    ("and is that party's own consent", [G1, RV, R("g9", "B", "granted", 5, ("rv",), ("z",))], "B", False, "granted z"),
    ("another party's revocation does not end this party's consent",
     [G1, R("rv9", "B", "revoked", 3, ("g1",))], "A", False, "granted a"),
    ("a party with no row", [G1], "B", False, "none"),
    ("the target ended: ended, whatever the stances", [G1], "A", True, "ended"),
    ("the target ended over a revocation: ended", [G1, RV], "A", True, "ended"),
    ("a stance word not read is no consent", [R("x", "A", "pending", 1)], "A", False, "none"),
]
PLANTS = ("boundary_unread", "boundary_open", "unnamed_regrant_counts", "latest_revocation_only", "other_party_restores",
          "other_party_revokes", "target_withdraw_unread")


def check(plant=None):
    CS.MUT.clear()
    if plant:
        CS.MUT.add(plant)
    try:
        return ["%s: got %s, want %s" % (n, CS.stance_fold(rows, who, te), want) for n, rows, who, te, want in CASES
                if CS.stance_fold(rows, who, te) != want]
    finally:
        CS.MUT.clear()


def fixture():
    def enc(r):
        return dict(r, names=list(r["names"]), scope=list(r["scope"]))
    return {"source": "models/causal_kernel/check_consent_state.py",
            "cases": [{"name": n, "rows": [enc(r) for r in rows], "whose": who, "target_ended": te,
                       "want": CS.stance_fold(rows, who, te)} for n, rows, who, te, want in CASES]}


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
