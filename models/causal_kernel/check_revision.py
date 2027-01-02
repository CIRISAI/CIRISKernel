#!/usr/bin/env python3
"""
check_revision.py: the head of a file's revision chain (revision.py; rust `content::revision_head`): linear chains read
from any member, a fork contested and a merge healing it, a row by another person ignored (K11: who may extend a chain
is a person, not a signing key), a missing predecessor waits. And the planted breaks of revision.py.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes tests/fixtures/revision.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import revision as RV  # noqa: E402

R = RV.row
PERSONS = {"A": "pA", "A2": "pA", "B": "pB"}
LIN = [R("a", "A"), R("b", "A", ("a",)), R("c", "A", ("b",))]
FORK = [R("a", "A"), R("b1", "A", ("a",)), R("b2", "A", ("a",))]
CASES = [
    # (name, rows, a member of the chain, want)
    ("a lone file is its own head", [R("a", "A")], "a", ("head", "a")),
    ("a linear chain, read from its root", LIN, "a", ("head", "c")),
    ("a linear chain, read from the middle", LIN, "b", ("head", "c")),
    ("a linear chain, read from its head", LIN, "c", ("head", "c")),
    ("the chain, in the other listing order", LIN[::-1], "a", ("head", "c")),
    ("two concurrent successors of one predecessor are contested", FORK, "a", ("contested", ("b1", "b2"))),
    ("a contested chain read from a branch", FORK, "b2", ("contested", ("b1", "b2"))),
    ("a row naming both branches heals it", FORK + [R("m", "A", ("b1", "b2"))], "a", ("head", "m")),
    ("a merge by another key of the person heals it", FORK + [R("m", "A2", ("b1", "b2"))], "b1", ("head", "m")),
    ("a merge by another person heals nothing", FORK + [R("m", "B", ("b1", "b2"))], "a", ("contested", ("b1", "b2"))),
    ("another key of the same person extends the chain", LIN + [R("d", "A2", ("c",))], "a", ("head", "d")),
    ("another person's successor is no revision: ignored for the head", LIN + [R("x", "B", ("c",))], "a", ("head", "c")),
    ("another person's successor begins a chain of its own", LIN + [R("x", "B", ("c",))], "x", ("head", "x")),
    ("another person's successor does not contest", LIN + [R("x", "B", ("b",))], "a", ("head", "c")),
    ("a predecessor not held: the chain waits on it", [R("b", "A", ("a",))], "b", ("waits", "a")),
    ("the least missing predecessor of several", [R("b", "A", ("z", "q"))], "b", ("waits", "q")),
    ("a missing predecessor waits before a fork reads", FORK + [R("b3", "A", ("a", "q"))], "a", ("waits", "q")),
    ("the row asked is not held", LIN, "zz", ("waits", "zz")),
    ("a merge listing its predecessors in either order", FORK + [R("m", "A", ("b2", "b1"))], "b1", ("head", "m")),
]
PLANTS = ("key_not_person", "any_person", "contested_picked", "wait_unread", "first_prev_only")


def check(plant=None):
    RV.MUT.clear()
    if plant:
        RV.MUT.add(plant)
    try:
        return ["%s: got %s" % (n, RV.revision_head(rows, c, PERSONS)) for n, rows, c, want in CASES
                if RV.revision_head(rows, c, PERSONS) != want]
    finally:
        RV.MUT.clear()


def fixture():
    def ans(a):
        return [a[0]] + (list(a[1]) if isinstance(a[1], tuple) else [a[1]])
    cases = [{"name": n, "rows": [dict(r, prev=list(r["prev"])) for r in rows], "chain": c, "persons": PERSONS,
              "want": ans(RV.revision_head(rows, c, PERSONS))} for n, rows, c, want in CASES]
    return {"source": "models/causal_kernel/check_revision.py", "cases": cases}


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-18s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
