#!/usr/bin/env python3
"""
check_act_in_force.py: whether a duty holder's act is in force, the members' lift by objections included (moderation.in_force; CC 4.5.13, "The members' check" and
"What no lift reaches"; rules page TAKEDOWN.md; #208).

One answer: the act is in force by the end rule, not lifted by a counted lift row and (a takedown) not reversed (`seat.act_in_force`), AND not lifted by the members'
objections, which are no row: the host states the facts of the count (`moderation.lift_standing`'s arguments) and the kernel reads it. A lift reaches every lone act but a
takedown on an immediate-removal basis ("A removal on an immediate-removal basis is not objectable"). `withdraws.takedowns` reads the same answer.

Planted breaks (moderation.MUT), each of which must change a case's answer:
    in_force_lift_unread   the members' lift by objections is not read
    lift_reaches_all       an immediate-removal takedown is lifted by objections too

    python3 -I check_act_in_force.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_lone_acts as LA  # noqa: E402
import moderation as M  # noqa: E402
import withdraws as WD  # noqa: E402

CK = LA.CK
SECS = 172800
ACT_HELD, NOW = 5000, 5100
PERSONS = {"p1", "p2", "p3", "p4"}                       # the persons seated at the head the act names; the author is p1
LIFT = lambda voices: (PERSONS, "p1", [(v, 5001) for v in voices], ACT_HELD, SECS, NOW)
TD = lambda basis="dmca512": LA.act("td", "takedown_notice:" + basis, "p1", names=("c1",), of="c1")
# (name, rows, act, the facts of the lift or None, want in force)
CASES = [
    ("a takedown, no objection held: in force", LA.W + [TD()], "td", None, True),
    ("two of the three others object: the members lifted it, not in force", LA.W + [TD()], "td", LIFT(("p2", "p3")), False),
    ("one of the three others: the lift stands short, in force", LA.W + [TD()], "td", LIFT(("p2",)), True),
    ("the author's own objection is no voice: two voices of the others are needed", LA.W + [TD()], "td", LIFT(("p1", "p2")), True),
    ("an immediate-removal basis is not objectable: the same count lifts nothing, in force", LA.W + [TD("ncmec_csam")], "td", LIFT(("p2", "p3")), True),
    ("a basis outside the closed set is not liftable either", LA.W + [TD("legal_order")], "td", LIFT(("p2", "p3")), True),
    ("a quarantine withhold lifted by the members' objections: not in force", LA.W + [LA.QW], "qw", LIFT(("p2", "p4")), False),
    ("a slashing verdict lifted by the members' objections: not in force", LA.W + [LA.SP], "sp", LIFT(("p2", "p4")), False),
    ("out of force by the end rule, no lift: not in force (the lift adds to that answer, it does not replace it)", LA.W + [TD(), LA.LAY], "td", None, False),
    ("lifted and out of force: not in force", LA.W + [TD(), LA.LAY], "td", LIFT(("p2", "p3")), False),
]
# what `taken_down` reads of the same notice: the ids of the notices that reach the content row
TAKEN = [(n, rows, "c1", lift, want) for n, rows, act, lift, want in CASES if act == "td"]
PLANTS = ("in_force_lift_unread", "lift_reaches_all")


def read(rows, act, lift):
    S = CK.concluded(CK.kept(list(rows)), LA.RULE)
    return M.in_force(S, act, None, lift)


def taken(rows, row, lift):
    S = CK.concluded(CK.kept(list(rows)), LA.RULE)
    return WD.taken_down(S, row, None, {"td": lift} if lift is not None else None) == ["td"]


def misses(plant=None):
    hit = []
    if plant:
        M.MUT.add(plant)
    try:
        for n, rows, act, lift, want in CASES:
            for order in (lambda r: r, lambda r: r[::-1]):
                if read(order(rows), act, lift) != want:
                    hit.append("%s: got %s" % (n, read(order(rows), act, lift)))
                    break
        for n, rows, row, lift, want in TAKEN:
            if taken(rows, row, lift) != want:
                hit.append("taken_down: %s: got %s" % (n, taken(rows, row, lift)))
    finally:
        M.MUT.discard(plant)
    return hit


def main():
    problems = misses()
    caught = 0
    for p in PLANTS:
        h = misses(p)
        caught += bool(h)
        print("  plant %-24s %s" % (p, "caught by %d cases, first: %s" % (len(h), h[0][:120]) if h else "NOT CAUGHT"))
        if not h:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not problems else "%d problems" % len(problems), len(CASES) + len(TAKEN), caught, len(PLANTS)))
    return 1 if problems else 0


def fixture(with_refs):
    """The cases for the crate: each case's rows, the act asked, the members' lift facts (the objections as [by, first_held, after_release]) and the model's answer."""
    out = []
    for n, rows, act, lift, want in CASES:
        refs = {}
        S = CK.concluded(CK.kept(list(rows)), LA.RULE)
        case = {"name": n, "rows": with_refs(rows, refs), "refs": refs, "concluded": sorted(r["id"] for r in rows if S.C.get(r["id"])), "act": act, "want": want}
        if lift is not None:
            members, author, objs, held, secs, now = lift
            case["lift"] = {"members": sorted(members), "author": author, "objections": [[b, h, False] for b, h in objs], "act_held": held, "secs": secs, "now": now}
        out.append(case)
    return {"cases": out}


if __name__ == "__main__":
    sys.exit(main())
