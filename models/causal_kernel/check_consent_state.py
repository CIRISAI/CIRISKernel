#!/usr/bin/env python3
"""
check_consent_state.py: a subject's stance toward a target (consent_state.py; rust `consent_state::stance_fold`; CC 3.3.1).

The cases: a grant; a revoke with the grant in its past (the causal case); a grant after a revoke; concurrent granted and
revoked (neither counts: none); concurrent grants (both count, scopes unite); a later row naming both deciding either way;
a deciding row's pick; the target's own end; a stance word not read. And the planted breaks of consent_state.py.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes tests/fixtures/consent_state.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import consent_state as CS  # noqa: E402

R = CS.row
G1 = R("g1", "granted", (), ("a",))
V1 = R("v1", "revoked")
CASES = [
    # (name, rows, target_ended, want)
    ("no row: no consent", [], False, "none"),
    ("a grant", [G1], False, "granted a"),
    ("a revoke with the grant in its past revokes", [G1, R("v1", "revoked", ("g1",))], False, "revoked"),
    ("a grant after a revoke grants again", [G1, R("v1", "revoked", ("g1",)), R("g2", "granted", ("v1",), ("b",))], False, "granted b"),
    ("granted and revoked concurrent: neither counts", [G1, V1], False, "none"),
    ("two grants concurrent: both count, scopes unite", [G1, R("g2", "granted", (), ("b",))], False, "granted a,b"),
    ("two revokes concurrent: revoked", [V1, R("v2", "revoked")], False, "revoked"),
    ("a grant naming both of a concurrent pair decides", [G1, V1, R("g3", "granted", ("g1", "v1"), ("c",))], False, "granted c"),
    ("a revoke naming both of a concurrent pair decides", [G1, V1, R("v3", "revoked", ("g1", "v1"))], False, "revoked"),
    ("a deciding row speaks the stance it picks", [G1, V1, R("d", "granted", ("g1", "v1"), ("z",), "g1")], False, "granted a"),
    ("a grant concurrent with a revoke of a later chain: no consent", [G1, R("v1", "revoked", ("g1",)), R("g2", "granted", (), ("b",))], False, "none"),
    ("the target ended: ended, whatever the stances", [G1], True, "ended"),
    ("the target ended over a revoke: ended", [G1, R("v1", "revoked", ("g1",))], True, "ended"),
    ("a stance word not read is no consent", [R("x", "pending")], False, "none"),
]
PLANTS = ("restrictive_rank", "concurrent_counts", "target_withdraw_unread")


def check(plant=None):
    CS.MUT.clear()
    if plant:
        CS.MUT.add(plant)
    try:
        return ["%s: got %s, want %s" % (n, CS.stance_fold(rows, te), want) for n, rows, te, want in CASES
                if CS.stance_fold(rows, te) != want]
    finally:
        CS.MUT.clear()


def fixture():
    def enc(r):
        return dict(r, names=list(r["names"]), scope=list(r["scope"]))
    return {"source": "models/causal_kernel/check_consent_state.py",
            "cases": [{"name": n, "rows": [enc(r) for r in rows], "target_ended": te, "want": CS.stance_fold(rows, te)}
                      for n, rows, te, want in CASES]}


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
