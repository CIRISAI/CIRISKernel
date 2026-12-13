#!/usr/bin/env python3
"""
check_recall_union.py: a counted unseat of a duty seat that states no `counted` (RECALL_UNION, seat.py): under "by_count"
and "both_lines" it ends the seat where its voices meet the duty holders' withdrawal count (CC 4.5.4) OR the members' recall
count (CC 4.5.13), each over the row's own head; None reads it as the members' recall alone (today).

Each case is read in every arrival order of its rows above the founding one, under each setting. Two things are compared
across orders: what stands (the answers) and the line the unseat sits on (seat.union_bodies, under "by_count" the duty
holders' where the withdrawal count is met, else the members'). Expected answers are stated per setting.

    python3 -I check_recall_union.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402

CK = ST.CK
T, F = True, False
OBJ = "g"
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
NOMOD = lambda *ks: [(k, "moderate", F) for k in ks]
MOD = lambda *ks: [(k, "moderate", T) for k in ks]


def room(holders=("A", "B", "C"), n=5):
    ks = tuple("ABCDEFG"[:n])
    return ST.found("g", "A", ks, {"moderate": holders}, cosigners=ks[1:])


def un(i, signer, cosigners=(), target="A", heads=("g",), names=(), **kw):
    return ST.unseat(i, signer, target, "moderate", OBJ, "group", tuple(heads) + tuple(names), head=tuple(heads),
                     cosigners=tuple(cosigners), **kw)


def cs(i, signer, of, heads=("g",)):
    return ST.cosign(i, signer, of, tuple(heads))


# (name, rows, asks, ends) ends: per setting whether the unseat "u" ends A's seat; line: expected union_bodies of "u" per
# setting where it concludes (None = not asserted)
ENDS = lambda none, bc, bl: {None: none, "by_count": bc, "both_lines": bl}
CASES = [
    ("(a) withdrawal count only: B, C of the other holders B, C (2 of 2); recall 2 of 4 is not enough",
     [room(), un("u", "B", "C")], ENDS(F, T, T), {"by_count": ("duty",), "both_lines": ("duty", "member")}),
    ("(b) recall count only: B, D, E (3 of the 4 members less A); withdrawal 1 of 2 holders is not a majority",
     [room(), un("u", "B", "DE")], ENDS(T, T, T), {"by_count": ("member",), "both_lines": ("duty", "member")}),
    ("(c) both counts met: B, C, D, E",
     [room(), un("u", "B", "CDE")], ENDS(T, T, T), {"by_count": ("duty",), "both_lines": ("duty", "member")}),
    ("(d) neither: B alone",
     [room(), un("u", "B")], ENDS(F, F, F), None),
    ("(d2) neither: C and D (one holder of two, 2 of 4 members)",
     [room(), un("u", "C", "D")], ENDS(F, F, F), None),
    ("(e) lone holder A: recall B, C, D ends it",
     [room(("A",)), un("u", "B", "CD")], ENDS(T, T, T), {"by_count": ("member",), "both_lines": ("duty", "member")}),
    ("(e2) lone holder A: a withdrawal-shaped row by the others (no other holder) B, C concludes nothing",
     [room(("A",)), un("u", "B", "C")], ENDS(F, F, F), None),
    ("(e3) lone holder A: its own row alone (the holder concerned is no voice)",
     [room(("A",)), un("u", "A")], ENDS(F, F, F), None),
    ("(g1) cosigns D, E arrive with the row: voices B, D, E, recall only",
     [room(), cs("kD", "D", "u"), cs("kE", "E", "u"), un("u", "B", "", names=("kD", "kE"))],
     ENDS(T, T, T), {"by_count": ("member",), "both_lines": ("duty", "member")}),
    ("(g2) cosign C: voices B, C, withdrawal only",
     [room(), cs("kC", "C", "u"), un("u", "B", "", names=("kC",))],
     ENDS(F, T, T), {"by_count": ("duty",), "both_lines": ("duty", "member")}),
    ("(g3) cosigns C, D, E: both",
     [room(), cs("kC", "C", "u"), cs("kD", "D", "u"), cs("kE", "E", "u"), un("u", "B", "", names=("kC", "kD", "kE"))],
     ENDS(T, T, T), {"by_count": ("duty",), "both_lines": ("duty", "member")}),
    ("(g4) a cosign naming the wrong head is no voice: C's cosign names no head, so B alone",
     [room(), ST.cosign("kC", "C", "u", ()), un("u", "B", "", names=("kC",))], ENDS(F, F, F), None),
    ("(g5) two concurrent unseats of A: u1 by recall voices, u2 by withdrawal voices; each ends A, one end stands",
     [room(), un("u", "B", "DE"), un("u2", "B", "C")], ENDS(T, T, T), None),
]

# (f) a door-less unseat concurrent with a member-line act (admission of F) and a duty-line act (conferral of moderate to D)
ADM = ST.offer("adm", "B", "F", "member", OBJ, "group", ("g",), head=("g",), policy="community_invite", counted="member",
               cosigners=("C", "D", "E", "F"))
CONF = ST.offer("cf", "B", "D", "moderate", OBJ, "group", ("g",), head=("g",), policy="duty_confer", counted="duty",
                cosigners=("C", "D"))
CONCURRENT = [
    ("(f1) door-less unseat (withdrawal voices) beside a member-line admission (concurrent)",
     [room(), un("u", "B", "C"), ADM]),
    ("(f2) door-less unseat (withdrawal voices) beside a duty-line conferral (concurrent)",
     [room(), un("u", "B", "C"), CONF]),
    ("(f3) door-less unseat (recall voices) beside both",
     [room(), un("u", "B", "DE"), ADM, CONF]),
    ("(f4) door-less unseat (both counts) beside both",
     [room(), un("u", "B", "CDE"), ADM, CONF]),
    ("(f6) door-less unseat of A (voices B, C) beside the members' recall of B (voices A, C, D): each leans on the other's seat",
     [room(), un("u", "B", "C"), un("w", "A", "CD", target="B", counted="member", policy="moderator_recall")]),
    ("(f7) door-less unseat of A (voices B, C) beside the duty holders' withdrawal of B (voices A, C)",
     [room(), un("u", "B", "C"), un("w", "A", "C", target="B", counted="duty", policy="duty_withdraw")]),
    ("(f8) door-less unseat of A (recall voices B, D, E) beside the duty holders' withdrawal of B (voices A, C)",
     [room(), un("u", "B", "DE"), un("w", "A", "C", target="B", counted="duty", policy="duty_withdraw")]),
    ("(f5) a door-less unseat beside a duty holder's conferral and a lone laying-down by C",
     [room(), un("u", "B", "C"), CONF, ST.withdraw("lc", "C", "g", ("g",), scope="moderate")]),
]
ASKS_F = [("A", "moderate", None), ("D", "moderate", None), ("F", "member", None), ("C", "moderate", None),
          ("B", "moderate", None)]


def read(rows, asks, order, mode):
    ST.RECALL_UNION = mode
    S = CK.arrive([rows[0]] + list(order), RULE)
    Q = ST.Seats(S)
    ans = tuple(Q.stands(k, s, OBJ) for k, s, _ in asks)
    row = next((r for r in S.by.values() if r["id"] == "u"), None) if hasattr(S, "by") else None
    line = ST.union_bodies(S, row) if row is not None and "u" in {c["id"] for c in S.Cs} else None
    return ans, line


def main():
    problems, n_reads = [], 0
    asks = [("A", "moderate", None)]
    for name, rows, ends, lines in CASES:
        for mode in (None, "by_count", "both_lines"):
            seen = set()
            for p in itertools.permutations(rows[1:]):
                n_reads += 1
                seen.add(read(rows, asks, p, mode))
            if len(seen) != 1:
                problems.append("%s [%s]: orders differ: %s" % (name, mode, sorted(map(str, seen))))
                continue
            (ans, line), = seen
            if ans[0] != (not ends[mode]):
                problems.append("%s [%s]: A stands %s, expected %s" % (name, mode, ans[0], not ends[mode]))
            if lines and mode in lines and ends[mode] and line != lines[mode]:
                problems.append("%s [%s]: line %s, expected %s" % (name, mode, line, lines[mode]))
    # (f): no stated expectation beyond order-freeness within a setting; the answers are printed per setting
    table = {}
    for name, rows in CONCURRENT:
        for mode in (None, "by_count", "both_lines"):
            seen = set()
            for p in itertools.permutations(rows[1:]):
                n_reads += 1
                seen.add(read(rows, ASKS_F, p, mode)[0])
            if len(seen) != 1:
                problems.append("%s [%s]: orders differ: %s" % (name, mode, sorted(map(str, seen))))
            table[(name, mode)] = sorted(seen)
        print("  %s" % name)
        for mode in (None, "by_count", "both_lines"):
            print("      %-10s A,D,F,C,B stand %s" % (mode, table[(name, mode)]))
    ST.RECALL_UNION = None
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d reads" % ("ok" if not problems else "%d problems" % len(problems),
                                               len(CASES) + len(CONCURRENT), n_reads))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
