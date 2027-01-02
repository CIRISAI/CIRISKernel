#!/usr/bin/env python3
"""
check_reader_alike.py: the moderator election and the lock read alike on every node (CC 4.5.13, "One result on every node"), and an end
a holder signs of their own seat binds every reader (the ruling at pin rc24 0e67aeec, the recall paragraph: "An end a holder signs of their
own seat binds every reader that holds it, whatever head that reader has acknowledged, as a resignation does. A counted end is read at the
head it names, as any counted change is.").

    python3 -I check_reader_alike.py      exit 1 on a problem; one RESULT line

1. Cases. R acknowledges the newer head, A lays down naming the older one, D is elected at the newest head: R shows D, as all do (the
   reader's line used to read A's lay-down as behind it: A still moderator for R, no vacancy, the acceptance concluding nothing). And the
   guard: a lay-down by a key removed from the room before, at a head the reader acknowledged, changes nothing for any reader: the room
   stays unlocked, A holds, no acceptance concludes.
2. A property over every case of check_election.py and check_election_close.py, for every key that signs a row in it as a reader: the
   acceptances of the election that conclude are the same as for a reader with no line.
   And an acceptance behind the reader's line takes no part in the choice of the set that stands: two admissions fork, each side elects
   over four ballots, so no reader without a line shows a moderator; C, who acknowledged one side, shows the one that side elected.
3. A plant for each (own_end_behind_line; laydown_by_removed_vacates; stand_void_unread; reader_decides_lock for the property).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_fixtures as FX  # noqa: E402
from election_fixtures import ST, OBJ, room  # noqa: E402
import check_election as CE  # noqa: E402
import check_election_close as CC  # noqa: E402

CK = FX.CK


def ack(i, reader, head):
    return CK.row(i, "ack", reader, (head,), room=OBJ, head=(head,))


def shows(rows, reader, plant=None, **fl):
    """Who holds `moderate` over the room, for `reader` (None: no line): the keys of every row's `to`, asked one by one."""
    with FX.planted(plant), FX.flags(**FX.text_lock(fl)):
        S = FX.world(rows)
        Q = ST.Seats(S, own=reader) if reader else ST.Seats(S)
        keys = sorted({k for r in S.rows for k in r.get("to", ())} | {r["signer"] for r in S.rows})
        Sr = ST.reader_state(S, reader) if reader else S          # the rows as they conclude for the reader
        return tuple(k for k in keys if Q.stands(k, "moderate", OBJ)), tuple(sorted(r["id"] for r in Sr.Cs if ST.is_election(r)))


SG = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C"))
AD = FX.admit("ad", "D", ("A", "B"), ("g",))
AE = FX.admit("ae", "E", ("A", "B", "C"), ("ad",))                         # a newer counted head, at the one before
AK = ack("ak", "B", "ae")                                             # B acknowledges the newest
LM = ST.withdraw("lm", "A", "g", ("g",), scope="moderate")          # names the older head
BAL = [FX.ballot("b" + k, k, "D", names=("lm", "ae")) for k in "ABCDE"]
EC = FX.accept("ec", "D", tuple(b["id"] for b in BAL), head=("ae",), names=("ae", "lm"))
W2 = [SG, AD, AE, AK, LM] + BAL + [EC]
# the guard: C holds `moderate` with A, C is removed at a newer head which B acknowledges, then C lays down naming the older head
SG4 = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A", "C")}, cosigners=("B", "C"))
RMC = FX.remove("rm", "C", ("A", "B"), ("g",))
AX4 = FX.admit("ax", "E", ("A", "B"), ("rm",))
AK4 = ack("ak", "B", "ax")
LMC = ST.withdraw("lmC", "C", "g", ("g",), scope="moderate")
BAL4 = [FX.ballot("b" + k, k, "B", names=("lmC",)) for k in "ABE"]
EC4 = FX.accept("ec", "B", tuple(b["id"] for b in BAL4), head=("ax",), names=("ax", "lmC"))
W4 = [SG4, RMC, AX4, AK4, LMC] + BAL4 + [EC4]
# two admissions fork: C acknowledges D's, and B's election over E's side is behind C's line
SG3 = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C"))
LM3 = ST.withdraw("lm", "A", "g", ("g",), scope="moderate")
AX3 = FX.admit("ax", "D", ("A", "B"), ("g",))
AY3 = FX.admit("ay", "E", ("A", "B"), ("g",))
BALY = [FX.ballot("y" + k, k, "B", names=("lm", "ay")) for k in "ABCE"]
BALX = [FX.ballot("x" + k, k, "C", names=("lm", "ax")) for k in "ABCD"]
W3 = [SG3, LM3, AX3, AY3, ack("ak", "C", "ax")] + BALY + BALX + [
    FX.accept("ey", "B", tuple(b["id"] for b in BALY), head=("ay",), names=("ay", "lm")),
    FX.accept("ex", "C", tuple(b["id"] for b in BALX), head=("ax",), names=("ax", "lm"))]
CASES = [
    ("R1", "R acknowledges the newer head, A lays down naming the older one, D elected at the newest head: R shows D as every reader does", W2, ("B", None),
     (("D",), ("ec",))),
    ("R2", "a lay-down by a key removed before, at a head the reader acknowledged, changes nothing: A holds, no acceptance concludes", W4, ("B", None),
     (("A",), ())),
    ("R3", "two sides of a fork elect over sets of one size: C, who acknowledged one side, shows the one elected there", W3, ("C",),
     (("C",), ("ex", "ey"))),
    ("R4", "the same rows for a reader with no line, and for one of the same side who acknowledged nothing: two sets of one size, nobody", W3,
     (None, "D"), ((), ("ex", "ey"))),
]
PLANTS = [("own_end_behind_line", "R1"), ("laydown_by_removed_vacates", "R2"), ("stand_void_unread", "R3")]


def main():
    problems = []
    for cid, name, rows, readers, want in CASES:
        for rd in readers:
            got = shows(rows, rd, early="on")
            if got != want:
                problems.append("%s %s (reader %s): got %s, want %s" % (cid, name, rd, got, want))
    caught = 0
    for plant, cid in PLANTS:
        c = next(x for x in CASES if x[0] == cid)
        if any(shows(c[2], rd, plant, early="on") != c[4] for rd in c[3]): caught += 1
        else: problems.append("plant %s not caught by %s" % (plant, cid))
    # the property
    n = 0
    for mod in (CE, CC):
        for cid, _name, rows, asks, _rule, fl in mod.CASES:
            if cid.startswith("L"): continue
            base = shows(rows, None, **fl)[1]
            for rd in sorted({r["signer"] for r in rows if r["kind"] in ("ack", "ballot", "offer", "withdraw")}):
                n += 1
                got = shows(rows, rd, **fl)[1]
                if got != base: problems.append("property %s reader %s: %s, no line: %s" % (cid, rd, got, base))
    # the plants for the property: the reader's ends hidden alone change no verdict of the election (it reads alike); with the lock and the
    # acceptance reading the reader's ends too, they do
    base, alone, both = shows(W2, None, early="on")[1], shows(W2, "B", "own_end_behind_line", early="on")[1], shows(
        W2, "B", ("own_end_behind_line", "reader_decides_lock"), early="on")[1]
    if alone != base: problems.append("the reader's ends hidden alone changed the election: %s, %s" % (alone, base))
    if both == base: problems.append("plant reader_decides_lock changes nothing")
    caught += both != base
    for p in problems: print(p)
    print("RESULT: %s: %d cases, %d reader readings of the property, %d of %d planted breaks caught" % (
        "ok" if not problems else "%d problems" % len(problems), len(CASES), n, caught, len(PLANTS) + 1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
