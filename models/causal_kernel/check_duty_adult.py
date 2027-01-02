#!/usr/bin/env python3
"""
check_duty_adult.py: a person's acceptance of a conferred or elected duty seat states `adult` (CC 4.5.4, "The holder's own statement"; DUTY_ADULT.md).

    "A person's acceptance of a conferred or elected duty seat states `adult`: their own word that they are an adult, and no band. An acceptance by a person that
    does not state it takes no duty seat, `duty_acceptance_adult_unstated`. The person accepts again, stating it, and the conferral stands meanwhile. ... A founding
    record is no acceptance and states none, and neither does an agent's acceptance, which its owner signs."
    "A person accepts a seat conferred under line (iv) by an acceptance row that answers the conferral, since that row states `adult`, and an election's seat by its
    acceptance row. An agent's key accepts a conferred seat as any delegate does." (CC 4.5.4, "The authority set")
    "A person takes a duty seat by the row alone, since a second statement adds no member and the row states `adult`." (CC 2.6.1.9)

Each case is read in every arrival order of its rows (a fixed sample where there are many). What it asks: whom the seat stands for (`stands`), whether the room is
locked, and THE ACCEPTANCES OWED (`Seats.acceptances_owed`): (the conferral or election row, the duty, the person who must sign).

    python3 -I check_duty_adult.py      exit 1 on any difference
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_duty_seats as C  # noqa: E402
import check_agent_seat as AS  # noqa: E402
import check_election_now as N  # noqa: E402
import election_fixtures as FX  # noqa: E402

ST, EW, CK = C.ST, C.EW, C.CK
T, F = True, False
ST.LAW_ADULT[0] = "asked"
ST.LAW_LOCK[0] = "not_read"
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
CASES = []


def case(cid, name, rows, holds, owed, locked=None, law="not_read"):
    """`holds`: (key, duty, whether it stands); `owed`: the acceptances owed, (row, duty, person); `locked`: whether the room is locked (read under the text's lock)."""
    CASES.append((cid, name, rows, holds, tuple(owed), locked, law))


G, MD = C.G, C.MD
G1 = ST.found("g", "A", ("A", "B"), {"moderate": ("A",)}, cosigners=("B",))
MD1 = C.admit("md", "D", ("A", "B"), ("g",))
CD2 = C.confer("cd", "D", "moderate", ("A", "B"), ("md",), accepted=True)       # form 1: the holder's second signature on the conferral
CD0 = C.confer("cd", "D", "moderate", ("A", "B"), ("md",), accepted=False)      # the conferral alone
ACU = ST.accept("ac", "D", "cd")                                                   # form 2: a row of the holder's own that accepts it, stating nothing
ACS = ST.accept("ac", "D", "cd", adult=True)                                       # ... stating `adult`
AC2 = ST.accept("ac2", "D", "cd", adult=True)
D_ON, D_OFF = [("D", "moderate", T)], [("D", "moderate", F)]
OWED = [("cd", "moderate", "D")]

case("U01", "control: the founders hold without any acceptance (a founding record is no acceptance and states none)", [G], [("A", "moderate", T)], [])
case("U02", "form 1 alone, the second signature: no duty seat, and the acceptance is owed", [G, MD, CD2], D_OFF, OWED)
case("U03", "form 2 stating nothing: no duty seat, owed", [G, MD, CD0, ACU], D_OFF, OWED)
case("U04", "form 2 stating adult: the seat stands, nothing is owed", [G, MD, CD0, ACS], D_ON, [])
case("U05", "form 1, then a row that states adult: the seat stands", [G, MD, CD2, ACS], D_ON, [])
case("U06", "an unstated row, then a stated one (another row): the seat stands", [G, MD, CD0, ACU, AC2], D_ON, [])
case("U07", "the stated acceptance, then the holder's own withdrawal of the conferral: no seat, nothing owed",
     [G, MD, CD0, ACS, ST.withdraw("w", "D", "cd", ("cd", "ac"))], D_OFF, [])
case("U09", "the holder leaves the room (withdraws its member seat): the conferral is not owed",
     [G, MD, CD2, ST.withdraw("wd", "D", "md", ("cd",))], D_OFF, [])
# (the conferrers' withdrawal: a lone conferrer's, before the acceptance, read as every acceptance reads it)
W1C = ST.withdraw("wc", "A", "cd", ("cd",))
CL = C.confer("cd", "D", "moderate", ("A",), ("md",), accepted=False)
case("U08", "a lone conferral withdrawn by its conferrer before the stated acceptance (which has the withdrawal in its past): nothing stands, nothing is owed",
     [G1, MD1, CL, W1C, dict(ACS, names=("cd", "wc"))], D_OFF, [])
case("U10", "a conferral that is a member seat: read as before (an acceptance that states nothing seats the member)",
     [G, C.admit("mx", "X", ("A", "B"), ("g",))], [("X", "member", T)], [])
# an election's seat: its acceptance row states adult, or takes no seat
_w = [FX.room(3), FX.LM, N.B("A", "B"), N.B("B", "B")] + FX.WIN
with FX.flags(**FX.text_lock({"early": "off"})):
    ST.forget_memos()
    _d = ST.election_now(N.concluded(_w), FX.OBJ)[1]
EA = lambda adult: dict(N.built(_d, "B", "ea"), **({"adult": True} if adult else {}))
ELEC = [("B", "moderate", T)]
case("U11", "an elected seat whose acceptance row states adult: B holds", _w + [EA(True)], ELEC, [], locked=False, law="text")
case("U12", "the same acceptance stating nothing: B takes no seat, the room stays locked, and the acceptance is owed", _w + [EA(False)], [("B", "moderate", F)],
     [("ea", "moderate", "B")], locked=True, law="text")
# the lock: a room whose only moderator laid the duty down after conferring it
LA = ST.withdraw("la", "A", "g", ("g", "cd"), scope="moderate")
L1 = lambda acc: [G1, MD1, C.confer("cd", "D", "moderate", ("A",), ("md",), accepted=not acc or acc == [ACU])] + acc + [LA]
case("U13", "A confers alone and lays the duty down: D has not accepted again, so the room has no holder (locked)", L1([]), [("D", "moderate", F)], OWED, locked=True, law="text")
case("U14", "the same where D's acceptance states nothing: still locked", L1([ACU]), [("D", "moderate", F)], OWED, locked=True, law="text")
case("U15", "the same where D accepts again, stating adult: D holds, the room is not locked", L1([ACS]), D_ON, [], locked=False, law="text")
G3 = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C"))
L2 = lambda acc: [G3, MD1, C.admit("me", "E", ("A", "B"), ("g",)), C.confer("cd", "D", "moderate", ("A",), ("md",), accepted=True),
                  C.confer("ce", "E", "moderate", ("A",), ("md",), accepted=True)] + acc + [dict(LA, names=("g", "cd", "ce"))]
case("U16", "two conferred, A lays down, only D accepts again stating adult: the room is not locked; E's acceptance is owed",
     L2([ACS]), [("D", "moderate", T), ("E", "moderate", F)], [("ce", "moderate", "E")], locked=False, law="text")
# an agent: no adult is asked of its acceptance (its owner signs)
case("U17", "an agent conferred a duty seat, the second statement and its owner's signature: it holds, nothing is owed (no adult asked)",
     AS.W3R, [("AG", "review", T)], [])
case("U18", "an agent conferred a duty seat and accepting by a row its owner signs, stating nothing: it holds, nothing is owed",
     AS.W3 + [AS.CRA, ST.accept("acr", "AG", "cr", ("cr", "oag")) | {"cosigners": ("OW",)}], [("AG", "review", T)], [])

PLANTS = [
    ("duty_adult_unread", "the rule is never asked: every acceptance seats"),
    ("duty_adult_second_signature", "a second signature on a conferral takes a duty seat"),
    ("duty_adult_row_unread", "an acceptance row that states nothing takes the seat"),
    ("duty_adult_election_unread", "an election's acceptance that states nothing seats the winner"),
    ("duty_adult_agent_asked", "an agent's acceptance is asked for adult too"),
    ("duty_adult_founding_asked", "a founding record is asked for adult too"),
]


def read(rows, law, arrive):
    with C.planted(None):
        ST.LAW_LOCK.append(law)
        try:
            ST.forget_memos()
            with FX.flags(**({"early": "off"})):
                S = CK.arrive(EW.opened(list(rows)), RULE) if arrive else CK.concluded(CK.kept(list(EW.opened(rows))), RULE)
            Q = ST.Seats(S)
            return tuple(Q.stands(k, s, C.OBJ) for k, s, _ in CASE_ASKS[0]), Q.acceptances_owed(C.OBJ), ST.room_locked(list(S.Cs), C.OBJ)
        finally:
            ST.LAW_LOCK.pop()


CASE_ASKS = [None]


def answer(cid, rows, holds, law, plant=None, arrive=False):
    CASE_ASKS[0] = holds
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    try: return read(rows, law, arrive)
    finally: ST.MUT.clear(); ST.MUT |= saved


def orders(rows):
    tail = rows[1:]
    if len(tail) <= 5: return [list(p) for p in itertools.permutations(tail)]
    rnd = random.Random(len(tail))
    return [list(tail), list(tail)[::-1]] + [rnd.sample(tail, len(tail)) for _ in range(40)]


def main():
    bad, n = [], 0
    for cid, name, rows, holds, owed, locked, law in CASES:
        want = tuple(w for _, _, w in holds)
        got = answer(cid, rows, holds, law)
        if got[0] != want: bad.append("%s %s: stands %s, expected %s" % (cid, name, got[0], want))
        if got[1] != owed: bad.append("%s %s: owed %s, expected %s" % (cid, name, got[1], owed))
        if locked is not None and got[2] != locked: bad.append("%s %s: locked %s, expected %s" % (cid, name, got[2], locked))
        off = answer(cid, rows, holds, law, "shortcut_off")         # the lock's shortcut and the full reading say the same (_holder_untouched asks the same predicate)
        if off != got: bad.append("%s %s: the lock's shortcut reads %s, the full reading %s" % (cid, name, got, off))
        for o in orders(rows):
            n += 1
            g = answer(cid, [rows[0]] + o, holds, law, arrive=True)
            if g != got:
                bad.append("%s %s: order %s reads %s, the batch %s" % (cid, name, [r["id"] for r in o], g, got)); break
    caught = 0
    for plant, what in PLANTS:
        hit = [cid for cid, name, rows, holds, owed, locked, law in CASES
               if answer(cid, rows, holds, law, plant) != answer(cid, rows, holds, law)]
        caught += bool(hit)
        print("  plant %-30s %s" % (plant, "caught by %s" % ",".join(hit[:4]) if hit else "NOT CAUGHT"))
        if not hit: bad.append("planted break %s not caught" % plant)
    for b in bad: print(b)
    print("RESULT: %s: %d cases, %d orders, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
