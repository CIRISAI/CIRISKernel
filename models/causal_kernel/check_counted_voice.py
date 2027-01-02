#!/usr/bin/env python3
"""
check_counted_voice.py: a member's withdrawal of a counted conferral (CC 2.7.5, "Where a body places a duty"; issue 79 of the kernel).
COUNTED_VOICE.md states the rule with its sentence:

    "A count once met is final against its members: no member's later row lowers it, and only the holder's own withdrawal or a cut ends
    the duty. The members are those at the head the row names ..."

A room of three duty holders A, B, C; a counted conferral of `moderate` to D, cosigned by A and B (two of three); D's acceptance. B then
withdraws the row it cosigned. Every case is read in every arrival order of its rows above the first. What the text leaves open (a
withdrawal concurrent with the acceptance, when the count is met by no row the withdrawal names) is asked in COUNTED_VOICE.md, and is
not built here.

    python3 -I check_counted_voice.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_duty_seats as C  # noqa: E402

ST, T, F = C.ST, C.T, C.F
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test a count's end; the lock has its own checks (check_election.py)
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
G = C.G
MD = C.admit("md", "D", ("A", "B"), ("g",))
CD = C.confer("cd", "D", "moderate", ("A", "B"), ("md",), accepted=False)       # a counted conferral: A and B, two of three
AC = ST.accept("ac", "D", "cd")                                                  # D's own acceptance
W = lambda signer, names: ST.withdraw("w", signer, "cd", names)                   # a cosigner's (or another's) withdrawal of the conferral row
D_HOLDS = [("D", "moderate", T), ("B", "moderate", T)]
CASES = [
    ("V01", "control: the counted conferral and the acceptance seat D", [G, MD, CD, AC], D_HOLDS),
    ("V02", "B withdraws the conferral row it cosigned, concurrent with D's acceptance: the met count is final, D holds",
     [G, MD, CD, AC, W("B", ("cd",))], D_HOLDS),
    ("V03", "B's withdrawal after D's acceptance (it names it): D holds", [G, MD, CD, AC, W("B", ("cd", "ac"))], D_HOLDS),
    ("V04", "B's withdrawal with no acceptance held: D holds nothing (two consents, and the second is not there)",
     [G, MD, CD, W("B", ("cd",))], [("D", "moderate", F), ("B", "moderate", T)]),
    ("V05", "the holder's own withdrawal of its seat ends it (D signs the withdrawal of the conferral row)",
     [G, MD, CD, AC, ST.withdraw("w", "D", "cd", ("cd", "ac"))], [("D", "moderate", F)]),
]
PLANTS = ["counted_voice_withdraws"]


def run(rows, asks, plant=None):
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    try: return C.answers(rows, asks)
    finally: ST.MUT.clear(); ST.MUT |= saved


def orders(rows):
    return [rows[:1] + list(p) for p in itertools.permutations(rows[1:])]


def main():
    bad, n = [], 0
    for cid, name, rows, asks in CASES:
        want = [w for _, _, w in asks]
        for o in orders(rows):
            n += 1
            got = run(o, asks)
            if got != want:
                bad.append("%s %s: order %s got %s, expected %s" % (cid, name, [r["id"] for r in o[1:]], got, want)); break
    caught = 0
    for p in PLANTS:
        hit = [cid for cid, _, rows, asks in CASES if run(rows, asks, p) != [w for _, _, w in asks]]
        if hit: caught += 1; print("  plant %-26s caught by %s" % (p, ",".join(hit)))
        else: bad.append("plant %s not caught" % p)
    for b in bad: print(b)
    print("RESULT: %s: %d cases, %d orders, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
