#!/usr/bin/env python3
"""
check_takedown_reach.py: which rows a takedown notice reaches, and what its basis requires of a holder (withdraws.takedowns; seat.basis_requires; CC 4.5.3,
"The same bytes in two rooms" and "Withhold windows and reversal"; rules page TAKEDOWN.md; #190).

A notice in force counts for every row of the room it is placed in that commits to the bytes its content row commits to, later rows included, and for no row of
another room. The answer carries what the notice's basis requires: destroy on receipt, or withhold for the basis's window and then delete.

Planted breaks (withdraws.MUT, seat.MUT), each of which must change a case's answer:
    reach_any_room        a notice of another room reaches a row
    reach_only_named      no row but the one the notice names
    reach_cut_all         every digest of the reached row is cut, not the shared ones
    takedown_unforced     a notice that is not in force counts
    st:requires_all_destroy  every basis reads destroy on receipt

    python3 -I check_takedown_reach.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_lone_acts as LA  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import withdraws as WD  # noqa: E402

CK = LA.CK
DAY = 86400
DIG = lambda i, room, k, *d: CK.row(i, "post", k, (room,), room=room, digests=tuple(d))
C1 = DIG("c1", "g", "p3", "d1")
TD = lambda basis="dmca512", signer="p1": LA.act("td", "takedown_notice:" + basis, signer, names=("c1",), of="c1")
G2 = ST.found("g2", "q1", ("q1", "q2", "q3"), {"moderate": ("q1",), "takedown": ("q1",), "review": ("q2",)}, cosigners=("q2", "q3"))
BASE = [LA.G, C1]
# (name, rows, the row asked, the want: [(notice id, requires, cut)])
CASES = [
    ("the notice reaches the row it names", BASE + [TD()], "c1", [("td", ("withhold", 10 * DAY), ["d1"])]),
    ("a later row of the room that commits to the same bytes is reached: cut at the notice's own basis",
     BASE + [TD(), DIG("c5", "g", "p4", "d1")], "c5", [("td", ("withhold", 10 * DAY), ["d1"])]),
    ("a row of the room that commits to other bytes is not reached", BASE + [TD(), DIG("c6", "g", "p4", "d2")], "c6", []),
    ("a row of another room that commits to the same bytes is not reached", BASE + [TD(), G2, DIG("c7", "g2", "q3", "d1")], "c7", []),
    ("a row that commits to the shared bytes and to others: only the shared bytes are cut", BASE + [TD(), DIG("c8", "g", "p4", "d1", "d3")], "c8",
     [("td", ("withhold", 10 * DAY), ["d1"])]),
    ("a row that states no digests is reached only where the notice names it", BASE + [TD(), DIG("c9", "g", "p4")], "c9", []),
    ("a notice of a key holding no takedown duty concludes nothing and reaches no row", BASE + [TD(signer="p3"), DIG("c5", "g", "p4", "d1")], "c5", []),
    ("a notice out of force (its signer laid the duty down after it) reaches nothing", BASE + [TD(), LA.LAY, DIG("c5", "g", "p4", "d1")], "c5", []),
    ("an immediate-removal basis: destroy on receipt", BASE + [TD("ncmec_csam"), DIG("c5", "g", "p4", "d1")], "c5", [("td", ("destroy",), ["d1"])]),
    ("the windows of the other bases: dsa_article16 14 days", BASE + [TD("dsa_article16")], "c1", [("td", ("withhold", 14 * DAY), ["d1"])]),
    ("osa_illegal_content 14 days", BASE + [TD("osa_illegal_content")], "c1", [("td", ("withhold", 14 * DAY), ["d1"])]),
    ("community_standards 30 days", BASE + [TD("community_standards")], "c1", [("td", ("withhold", 30 * DAY), ["d1"])]),
    ("a basis outside the closed set: the kernel cannot say", BASE + [TD("legal_order")], "c1", [("td", ("unknown",), ["d1"])]),
]
PLANTS = ("reach_any_room", "reach_only_named", "reach_cut_all", "takedown_unforced", "st:requires_all_destroy")


def read(rows, row, order):
    S = CK.concluded(CK.kept(list(order(rows))), LA.RULE)
    return [(t["id"], t["requires"], t["cut"]) for t in WD.takedowns(S, row)]


def misses(plant=None):
    hit = []
    mut, name = (ST.MUT, plant[3:]) if plant and plant.startswith("st:") else (WD.MUT, plant)
    if plant:
        mut.add(name)
    try:
        for n, rows, row, want in CASES:
            for order in (lambda r: r, lambda r: r[::-1]):
                if read(rows, row, order) != want:
                    hit.append("%s: got %s" % (n, read(rows, row, order)))
                    break
    finally:
        if plant:
            mut.discard(name)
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
    # the table of bases read once: the two halves are the table's
    if sorted(ST.IMMEDIATE_BASES + ST.WITHHOLD_BASES) != sorted(ST.BASES):
        problems.append("IMMEDIATE_BASES and WITHHOLD_BASES are not the table's two halves")
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


def fixture(with_refs):
    """The scene file `takedown_reach.json`: every case's rows, the row asked and the model's answer."""
    out = []
    for n, rows, row, want in CASES:
        refs = {}
        S = CK.concluded(CK.kept(list(rows)), LA.RULE)
        out.append({"name": n, "rows": with_refs(rows, refs), "refs": refs, "concluded": sorted(r["id"] for r in rows if S.C.get(r["id"])), "row": row,
                    "want": [{"id": i, "requires": list(rq), "cut": c} for i, rq, c in want]})
    return {"cases": out}


if __name__ == "__main__":
    sys.exit(main())
