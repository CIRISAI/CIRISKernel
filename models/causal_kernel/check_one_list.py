#!/usr/bin/env python3
"""
check_one_list.py: one list per reading (ONE_LIST.md, CIRISKernel#230). The two worlds of the page, each read in a private room, in another,
and outside every room, with the answers written from the text before any code. A reading is `rep` (the person a key speaks for, seat.person_of
read in a place) and `keys` (the live keys of a person, seat.person_keys in a place).

    python3 -I check_one_list.py      exit 1 on any difference; one RESULT line
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
import check_key_person as KP  # noqa: E402
import election_worlds as ELW  # noqa: E402

CK = ST.CK
OUT = None                                  # the place "outside every private room"
NONE = None

S = KP.found("S", "k1")
A2 = KP.add("a2", "S", "k2", ("k1",), ("S",))
VC = KP.voice_in("vC", ["k1", "c1"], "C")
VD = KP.voice_in("vD", ["k1", "d1"], "D")
AT = lambda *n: KP.at(n)
WORLD_A = [S, A2] + VC
WORLD_B = VC + VD
READ_A = AT("a2", "vC+1")
READ_B = AT("vC+1", "vD+1")

# (name, rows, the row read at, place, key, rep, keys of k1)   -- the answers of ONE_LIST.md section 4
CASES = []
def world(name, rows, at_row, table):
    for place, reps, keys in table:
        CASES.append((name, rows + [at_row], place, reps, keys))
world("A", WORLD_A, READ_A, [
    ("C", {"k1": "k1", "k2": NONE, "c1": "k1"}, ["c1", "k1"]),
    ("D", {"k1": NONE, "k2": NONE, "c1": NONE}, []),
    (OUT, {"k1": "k1", "k2": "k1", "c1": NONE}, ["k1", "k2"]),
])
world("B", WORLD_B, READ_B, [
    ("C", {"k1": "k1", "c1": "k1", "d1": NONE}, ["c1", "k1"]),
    ("D", {"k1": "k1", "c1": NONE, "d1": "k1"}, ["d1", "k1"]),
    (OUT, {"k1": NONE, "c1": NONE, "d1": NONE}, []),
])


def rep(rows, place, k):
    S_ = CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE)
    if hasattr(ST, "in_place"):
        with ST.in_place(place): return ST.person_of(S_, "at", k)
    return ST.person_of(S_, "at", k)


def keys_of(rows, place, person):
    S_ = CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE)
    if hasattr(ST, "in_place"): return sorted(ST.person_keys(S_, person, place))
    return sorted(ST.person_keys(S_, person))


def problems():
    out = []
    for name, rows, place, reps, keys in CASES:
        for k, want in reps.items():
            got = rep(rows, place, k)
            if got != want: out.append("world %s, place %s: rep(%s) is %s, the text says %s" % (name, place or "outside", k, got, want))
        got = keys_of(rows, place, "k1")
        if got != keys: out.append("world %s, place %s: keys(k1) are %s, the text says %s" % (name, place or "outside", got, keys))
    return out


def main():
    bad = problems()
    for b in bad: print(b)
    n = sum(len(c[3]) + 1 for c in CASES)
    print("RESULT: %s: %d readings of the two worlds" % ("ok" if not bad else "%d differ" % len(bad), n))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
