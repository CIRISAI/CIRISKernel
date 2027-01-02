#!/usr/bin/env python3
"""READER_KEYS.md against seat.py: which keys are a person's, read FOR A READER (CC 3.3.6.4: "A node acknowledges a change of a key roster once it is in force for that node"; a change that names an
earlier head "moves no reader that has acknowledged a later bind"). `seat.person_keys(S, person, place, reader)` and `audience.persons_over(S, reader)` read a list by the changes that reader has
acknowledged: its own signed rows acknowledge the changes in their past (reader_void, the reader's line). With no reader the lists read as the rows alone give them, as before.

Cases, each a hand-written answer read in every order of the rows (all orders up to six, else the reverse and forty shuffles):
  - a list whose devices were all added at the first record, with and without a reader: nothing differs
  - a first device taken off a list that names an early head and adds another alone: the reader that acknowledged the removal does not get the new key; a reader that holds no row of the line
    (acknowledges nothing) and a set that never held the removal get the answer of today
  - a later change that names all of today's heads, carried by two keys, brings the list to one head: every reader reads it alike

Planted breaks (seat.MUT / audience.MUT), each caught by a case: reader_keys_unread, reader_void_roster_unread, reader_audience_unread.

    python3 -I check_reader_keys.py      exit 1 on any difference
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_key_person as K  # noqa: E402
import seat as ST  # noqa: E402
import audience as AU  # noqa: E402

CK = ST.CK
S1 = K.found("S1", "p1")
A1B = K.add("a1b", "S1", "p1b", ("p1", "p1b"), ("S1",))
A1C = K.add("a1c", "S1", "p1c", ("p1", "p1b"), ("a1b",))
EVG = K.evict("evg", "S1", "p1", ("p1b", "p1c"), ("a1c",))         # the first device is taken off, by two of the list's three keys
AZ = K.add("az", "S1", "pz", ("p1",), ("S1",))                      # and, off the list, adds another alone, naming the early head
C5 = K.add("c5", "S1", "pn", ("p1b", "p1c"), ("evg", "az"))        # a later change that names both heads, carried by two keys
F3 = ST.offer("F3", "q1", ("q1", "q2", "q3"), "self", "@", "self", cosigners=("q2", "q3"))   # a list whose devices were all added at the first record
LINE = [S1, A1B, A1C, EVG]
# (name, rows, person, {reader: keys}) ; reader None: the lists as the rows alone give them
CASES = [
    ("devices all added at the first record: a reader changes nothing", [F3], "q1", {None: {"q1", "q2", "q3"}, "q1": {"q1", "q2", "q3"}, "q2": {"q1", "q2", "q3"}, "zz": {"q1", "q2", "q3"}}),
    ("the line to the first device's removal, no other change held: every reader reads it alike", LINE, "p1", {None: {"p1b", "p1c"}, "p1b": {"p1b", "p1c"}, "p1c": {"p1b", "p1c"}, "zz": {"p1b", "p1c"}}),
    ("the removed first device adds another alone at an early head: today's answer, with no reader, lists it", LINE + [AZ], "p1", {None: {"p1b", "p1c", "pz"}}),
    ("the reader that signed the removal has acknowledged a later bind: the new key is none of the person's keys for it", LINE + [AZ], "p1", {"p1b": {"p1b", "p1c"}, "p1c": {"p1b", "p1c"}}),
    ("a reader that acknowledged nothing reads it as today", LINE + [AZ], "p1", {"zz": {"p1b", "p1c", "pz"}}),
    ("the reader whose own row is the early-head change reads its own line", LINE + [AZ], "p1", {"pz": {"p1", "pz"}, "p1": {"p1b", "p1c", "pz"}}),
    ("a set that never held the removal: every reader reads the answer of today", [S1, A1B, A1C, AZ], "p1", {None: {"p1", "p1b", "p1c", "pz"}, "zz": {"p1", "p1b", "p1c", "pz"}}),
    ("a later change that names all of today's heads, carried by two keys: one head, every reader alike", LINE + [AZ, C5], "p1",
     {None: {"p1b", "p1c", "pn", "pz"}, "p1b": {"p1b", "p1c", "pn", "pz"}, "p1c": {"p1b", "p1c", "pn", "pz"}, "zz": {"p1b", "p1c", "pn", "pz"}}),
]


def keys(rows, person, reader):
    return set(ST.person_keys(CK.concluded(CK.kept(list(rows)), K.RULE), person, reader=reader))


def voice_and_keys(rows, person, reader, probe):
    S = CK.concluded(CK.kept(list(rows)), K.RULE)
    pp = AU.persons_over(S, reader)
    return pp.voice(probe), set(pp.keys(person))


def orders(rows):
    if len(rows) <= 6: return [list(p) for p in itertools.permutations(rows)]
    rnd = random.Random(len(rows))
    out = [rows[::-1]]
    for _ in range(40):
        p = list(rows); rnd.shuffle(p); out.append(p)
    return out


def problems():
    bad, n = [], 0
    for name, rows, person, want in CASES:
        for rd, w in want.items():
            for o in orders(rows):
                n += 1
                got = keys(o, person, rd)
                if got != w: bad.append((name, rd, sorted(got), sorted(w))); break
    # the audience's persons: the voice of a key for a reader, and the person's keys
    for name, rows, person, want in CASES:
        for rd, w in want.items():
            v, ks = voice_and_keys(rows, person, rd, "pz")
            if ks != w: bad.append((name, "audience keys", rd, sorted(ks), sorted(w)))
            if ("pz" in w) != (v == person): bad.append((name, "audience voice of pz", rd, v, "pz" in w))
    return bad, n


PLANTS = ((ST, ("reader_keys_unread", "reader_void_roster_unread")), (AU, ("reader_audience_unread",)))


def fixture(with_refs):
    assert not problems()[0]
    out = []
    for name, rows, person, want in CASES:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "person": person,
                    "readers": [{"reader": rd, "keys": sorted(w)} for rd, w in want.items()]})
    return {"source": "models/causal_kernel/check_reader_keys.py", "cases": out}


def main():
    bad, n = problems()
    for b in bad[:20]: print("DIFF", b)
    missed = t = 0
    for mod, names in PLANTS:
        for p in names:
            t += 1
            mod.MUT.add(p)
            try: hit = problems()[0]
            finally: mod.MUT.discard(p)
            print("  plant %-26s %s" % (p, "caught: " + str(hit[0][0])[:70] if hit else "NOT CAUGHT"))
            missed += not hit
    print("RESULT: %s: %d cases, %d readings in every order, %d of %d planted breaks caught" % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES), n, t - missed, t))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
