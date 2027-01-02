#!/usr/bin/env python3
"""
check_recall_union.py: every counted unseat of a duty seat is read by the union of the two counts (CC 4.5.13: "A counted
withdrawal of a seat ends it where its voices meet either count, the members' recall or the duty holders' own, and it
states neither"): it ends the seat where its voices, at its own head, meet the duty holders' withdrawal count (CC 4.5.4)
or the members' recall count (CC 4.5.13). The `counted` the row states (`duty`, `member`, or none) narrows nothing, and
the row sits on BOTH lines (seat.union_bodies: the duty holders' and the members') for rule 4, head work and the tips.
CC 4.5.4: "The holder concerned is its person: no key of that person is a voice of the withdrawal, and that person is
not in its base" (the person case below).

At a fork (rule 4) the row is judged PER DOOR: it stands iff some door's count is met with that door's voices counted
on THAT door's line alone (seat.t_void, rescue; a standing on one line never carries a count on the other). The fork
cases are check_count_heads.py's (WT3, WR2: neither door survives, the row is void; WR1: only the recall door survives; WR3: only the duty door).

Each case is read in every arrival order of its rows above the founding one. Two things are compared across orders: what
stands, and the line the unseat sits on. Planted breaks, each of which must change a case: union_one_count (only the
stated or defaulted count is read), union_one_line (the row on one line), holder_by_key (the holder excluded from the
withdrawal count by key, not by person).

    python3 -I check_recall_union.py      exit 1 on any difference
"""
import contextlib
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_key_person as KP  # noqa: E402
import check_count_heads as H  # noqa: E402

CK = ST.CK
T, F = True, False
OBJ = "g"
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
BOTH = ("duty", "member")
MOD = lambda *ks: [(k, "moderate", T) for k in ks]
NOMOD = lambda *ks: [(k, "moderate", F) for k in ks]


def room(holders=("A", "B", "C"), n=5):
    ks = tuple("ABCDEFG"[:n])
    return ST.found("g", "A", ks, {"moderate": holders}, cosigners=ks[1:])


def un(i, signer, cosigners=(), target="A", heads=("g",), names=(), **kw):
    return ST.unseat(i, signer, target, "moderate", OBJ, "group", tuple(heads) + tuple(names), head=tuple(heads),
                     cosigners=tuple(cosigners), **kw)


def cs(i, signer, of, heads=("g",)):
    return ST.cosign(i, signer, of, tuple(heads))


# (name, rows, ends): whether the unseat "u" ends A's seat. Every one that ends it sits on both lines.
CASES = [
    ("(a) withdrawal count only: B, C of the other holders B, C (2 of 2); recall 2 of 4 is not enough",
     [room(), un("u", "B", "C")], T),
    ("(b) recall count only: B, D, E (3 of the 4 members less A); withdrawal 1 of 2 holders is not a majority",
     [room(), un("u", "B", "DE")], T),
    ("(c) both counts met: B, C, D, E", [room(), un("u", "B", "CDE")], T),
    ("(d) neither: B alone", [room(), un("u", "B")], F),
    ("(d2) neither: C and D (one holder of two, 2 of 4 members)", [room(), un("u", "C", "D")], F),
    ("(e) lone holder A: recall B, C, D ends it", [room(("A",)), un("u", "B", "CD")], T),
    ("(e2) lone holder A: a withdrawal-shaped row by the others (no other holder) B, C concludes nothing",
     [room(("A",)), un("u", "B", "C")], F),
    ("(e3) lone holder A: its own row alone (the holder concerned is no voice)", [room(("A",)), un("u", "A")], F),
    ("(g1) cosigns D, E arrive with the row: voices B, D, E, recall only",
     [room(), cs("kD", "D", "u"), cs("kE", "E", "u"), un("u", "B", "", names=("kD", "kE"))], T),
    ("(g2) cosign C: voices B, C, withdrawal only",
     [room(), cs("kC", "C", "u"), un("u", "B", "", names=("kC",))], T),
    ("(g3) cosigns C, D, E: both",
     [room(), cs("kC", "C", "u"), cs("kD", "D", "u"), cs("kE", "E", "u"), un("u", "B", "", names=("kC", "kD", "kE"))], T),
    ("(g4) a cosign naming the wrong head is no voice: C's cosign names no head, so B alone",
     [room(), ST.cosign("kC", "C", "u", ()), un("u", "B", "", names=("kC",))], F),
    ("(g5) two concurrent unseats of A: u1 by recall voices, u2 by withdrawal voices; each ends A, one end stands",
     [room(), un("u", "B", "DE"), un("u2", "B", "C")], T),
    # a stated `counted` narrows nothing (CC 4.5.13 "it states neither")
    ("(h1) states counted duty, meets only the recall (B, D, E): ends",
     [room(), un("u", "B", "DE", counted="duty")], T),
    ("(h2) states counted member, meets only the withdrawal (B, C): ends",
     [room(), un("u", "B", "C", counted="member")], T),
    ("(h3) states counted duty and duty_withdraw, meets only the recall: ends",
     [room(), un("u", "B", "DE", counted="duty", policy="duty_withdraw")], T),
    ("(h4) states counted member and moderator_recall, meets only the withdrawal: ends",
     [room(), un("u", "B", "C", counted="member", policy="moderator_recall")], T),
    ("(h5) states counted duty, meets neither (B alone): stands",
     [room(), un("u", "B", counted="duty")], F),
    ("(h6) states counted member, meets neither (C, D): stands",
     [room(), un("u", "C", "D", counted="member")], F),
]
# the cases the crate replays (check_recall.CASES carries them): (name, rows, [(key, scope, stands)])
RECALL_CASES = [("union: " + name, rows, NOMOD("A") if ends else MOD("A")) for name, rows, ends in CASES]

# the holder concerned is its person (CC 4.5.4): A's device a2 holds `moderate`; A (by another device), B and C sign:
# the withdrawal count leaves out A's person (no voice, not in the base), the recall is 2 of 3, not enough: it stands
PERSON = [
    ("(p1) the holder is its person: A, B, C sign the unseat of A's device a2: stands (neither count is met)",
     [KP.SA, KP.AA2, KP.FHD, KP.recall_a2(("A", "B", "C"))], F),
    ("(p2) B, C, D sign it: the recall is 3 of 3 others, ends", [KP.SA, KP.AA2, KP.FHD, KP.recall_a2(("B", "C", "D"))], T),
]

RECALL_CASES += [("union: " + name, rows, [("a2", "moderate", not ends)]) for name, rows, ends in PERSON]

# a door-less unseat concurrent with a member-line act (admission of F) and a duty-line act (conferral of moderate to D)
ADM = ST.offer("adm", "B", "F", "member", OBJ, "group", ("g",), head=("g",), policy="community_invite", counted="member",
               cosigners=("C", "D", "E", "F"))
CONF = ST.offer("cf", "B", "D", "moderate", OBJ, "group", ("g",), head=("g",), policy="duty_confer", counted="duty",
                cosigners=("C", "D"))
CONCURRENT = [
    ("(f1) unseat (withdrawal voices) beside a member-line admission (concurrent)", [room(), un("u", "B", "C"), ADM]),
    ("(f2) unseat (withdrawal voices) beside a duty-line conferral (concurrent)", [room(), un("u", "B", "C"), CONF]),
    ("(f3) unseat (recall voices) beside both", [room(), un("u", "B", "DE"), ADM, CONF]),
    ("(f4) unseat (both counts) beside both", [room(), un("u", "B", "CDE"), ADM, CONF]),
    ("(f6) unseat of A (voices B, C) beside the members' recall of B (voices A, C, D): each leans on the other's seat",
     [room(), un("u", "B", "C"), un("w", "A", "CD", target="B", counted="member", policy="moderator_recall")]),
    ("(f7) unseat of A (voices B, C) beside the duty holders' withdrawal of B (voices A, C)",
     [room(), un("u", "B", "C"), un("w", "A", "C", target="B", counted="duty", policy="duty_withdraw")]),
    ("(f8) unseat of A (recall voices B, D, E) beside the duty holders' withdrawal of B (voices A, C)",
     [room(), un("u", "B", "DE"), un("w", "A", "C", target="B", counted="duty", policy="duty_withdraw")]),
    ("(f5) an unseat beside a duty holder's conferral and a lone laying-down by C",
     [room(), un("u", "B", "C"), CONF, ST.withdraw("lc", "C", "g", ("g",), scope="moderate")]),
]
ASKS_F = [("A", "moderate", None), ("D", "moderate", None), ("F", "member", None), ("C", "moderate", None),
          ("B", "moderate", None)]
PLANTS = ("union_one_count", "union_one_line", "holder_by_key", "union_no_member_line", "union_no_duty_line")


@contextlib.contextmanager
def planted(plant):
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    try:
        yield
    finally:
        ST.MUT.clear(); ST.MUT |= saved


def read(rows, asks, order):
    S = CK.arrive([rows[0]] + list(order), RULE)
    Q = ST.Seats(S)
    ans = tuple(Q.stands(k, s, OBJ) for k, s, _ in asks)
    row = next((r for r in S.by.values() if r["id"] == "u"), None)
    line = ST.union_bodies(S, row) if row is not None and "u" in {c["id"] for c in S.Cs} else None
    return ans, line


def case_problems(plant=None):
    """The problems the cases show under `plant` (none: the plain run), and the reads made."""
    problems, n = [], 0
    asks = [("A", "moderate", None)]
    with planted(plant):
        for name, rows, ends in CASES:
            seen = set()
            for p in itertools.permutations(rows[1:]):
                n += 1
                seen.add(read(rows, asks, p))
            if len(seen) != 1:
                problems.append("%s: orders differ: %s" % (name, sorted(map(str, seen)))); continue
            (ans, line), = seen
            if ans[0] != (not ends): problems.append("%s: A stands %s, expected %s" % (name, ans[0], not ends))
            if ends and line != BOTH: problems.append("%s: line %s, expected %s" % (name, line, BOTH))
        # the fork cases (check_count_heads): WT3 (neither door survives) and WR1 (only the recall door survives)
        for c in H.CASES:
            if c[1].startswith(("WT3:", "WR1:", "WR2:", "WR3:")):
                n += 1
                got = H.read_case(c[0], c[2], c[3], c[4], c[5])
                if got != H.want(c[4], c[5], c[6]): problems.append("%s: got %s" % (c[1][:40], got))
        for name, rows, ends in PERSON:
            n += 1
            got = KP.concludes(rows, "r")
            if got != ends: problems.append("%s: concludes %s, expected %s" % (name, got, ends))
    return problems, n


def main():
    problems, n_reads = case_problems()
    table = {}
    for name, rows in CONCURRENT:
        seen = set()
        for p in itertools.permutations(rows[1:]):
            n_reads += 1
            seen.add(read(rows, ASKS_F, p)[0])
        if len(seen) != 1: problems.append("%s: orders differ: %s" % (name, sorted(map(str, seen))))
        print("  %s\n      A,D,F,C,B stand %s" % (name, sorted(seen)))
    caught = 0
    for plant in PLANTS:
        hit, _ = case_problems(plant)
        print("  plant %-18s %s" % (plant, "caught: %s" % hit[0][:70] if hit else "NOT CAUGHT"))
        if hit: caught += 1
        else: problems.append("plant %s not caught" % plant)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d reads, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES) + len(PERSON) + len(CONCURRENT),
             n_reads, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
