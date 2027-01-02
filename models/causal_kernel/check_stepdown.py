#!/usr/bin/env python3
"""
check_stepdown.py: a guardian's step-down (issue 229 of the kernel; CC 3.2 on a guardian's step-down, CC 3.4.13 Q7 rule 3). A step-down is the unseat
of the guardian's own owner-binding (`seat.py` `_ender`). The step-down of a second guardian whose binding has the first guardian's binding in its past
concludes: the owner reading's re-binding rule makes that guardian the one owner there. Two bindings that know nothing of each other are two live owners,
none, and a step-down that has both in its past concludes nothing (`check_rosters.py` K5). Every case is read in every arrival order.

    python3 -I check_stepdown.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_age as C  # noqa: E402

ST, CK, A = C.ST, C.CK, C.A
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
B2K = C.bind("b2", "G2", "M")                              # a binding that does not know of the first
SD = lambda who, b, names=None: ST.unseat("sd", who, who, "owner", "M", "seat", tuple(names or (b,)), under=b)
CASES = [
    ("T1", "the second guardian's binding names the first; the second steps down: the first stays (issue 229)", C.G12 + [C.B1, C.B2, C.stepdown("sd", "G2", "M", "b2")], True, ["G1"]),
    ("T2", "the first guardian steps down from the same two bindings: the second stays", C.G12 + [C.B1, C.B2, C.stepdown("sd", "G1", "M", "b1")], True, ["G2"]),
    ("T3", "two bindings that know nothing of each other; the second guardian steps down, naming its own binding alone: it concludes", C.G12 + [C.B1, B2K, C.stepdown("sd", "G2", "M", "b2")], True, ["G1"]),
    ("T4", "the same step-down naming both bindings: two live owners, none: it concludes nothing, both stay", C.G12 + [C.B1, B2K, SD("G2", "b2", ("b1", "b2"))], False, ["G1", "G2"]),
]
PLANTS = ["stepdown_rebinding_unread"]


def read(rows, plant=None):
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    try:
        ST.forget_memos()
        S = CK.concluded(CK.kept(list(rows)), RULE)
        return bool(S.C.get("sd")), A.guardians_of(S, "M")
    finally:
        ST.MUT.clear(); ST.MUT |= saved


def main():
    bad, n = [], 0
    for cid, name, rows, sd, gs in CASES:
        head, tail = rows[:-3], rows[-3:]       # the ward's and guardians' rows first, the two bindings and the step-down in every order
        for p in itertools.permutations(tail):
            n += 1
            got = read(head + list(p))
            if got != (sd, gs): bad.append("%s %s: got %s, expected %s" % (cid, name, got, (sd, gs))); break
    caught = 0
    for p in PLANTS:
        hit = [cid for cid, _, rows, sd, gs in CASES if read(rows, p) != (sd, gs)]
        if hit: caught += 1; print("  plant %-28s caught by %s" % (p, ",".join(hit)))
        else: bad.append("plant %s not caught" % p)
    for b in bad: print(b)
    print("RESULT: %s: %d cases, %d orders, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
