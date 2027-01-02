#!/usr/bin/env python3
"""READER_KEYS.md against seat.py: which keys are a person's, read FOR A READER (CC 3.3.6.4: "A node acknowledges a change of a key roster once it is in force for that node"; a change that names an
earlier head "moves no reader that has acknowledged a later bind"). `seat.person_keys(S, person, place, reader)` and `audience.persons_over(S, reader)` read a list by the changes that reader has
acknowledged: its own signed rows acknowledge the changes in their past (reader_void, the reader's line). With no reader the lists read as the rows alone give them, as before.

Cases, each a hand-written answer read in every order of the rows (all orders up to six, else the reverse and forty shuffles):
  - a list whose devices were all added at the first record, with and without a reader: nothing differs
  - a first device taken off a list that names an early head and adds another alone: the reader that acknowledged the removal does not get the new key; a reader that holds no row of the line
    (acknowledges nothing) and a set that never held the removal get the answer of today
  - a later change that names all of today's heads, carried by two keys, brings the list to one head: every reader reads it alike

COUNTS (CIRISConstitution#338 on CIRISKernel#232, READER_KEYS.md "Counts"): a count reads each voice (1) in its own row's past, where that row's acknowledgement of the changes in its past voids what a
reader that kept a removal voids (seat.ballot_void), and (2) for the reader asking (seat.reader_state: the rows concluded again for it). With no reader stated it is (1) alone. The scene is pz's: a first device taken off, and
another key added alone by it at the early head, voting. Cases: the row's past holds the removal (nobody's, for every reader); it does not (the person's, and nobody's for a reader that kept the removal:
two nodes differ); pz taken off by the two keys left (nobody's); an election (no reader is read: CC 4.5.13); a count of keys (no person is read).

Planted breaks (seat.MUT / audience.MUT), each caught by a case: reader_keys_unread, reader_void_roster_unread, reader_audience_unread, ballot_ack_unread, reader_exclusion_unread.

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
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test the count on a roster; the lock has its own checks (check_election.py)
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


# ---- counts: pz's voice --------------------------------------------------------------------------------------------------------------------------------------------------------------------------
EV2 = K.evict("ev2", "S1", "pz", ("p1b", "p1c"), ("evg", "az"))      # pz taken off by the two keys left


def admit(i, signers, names):
    """The counted admission of a key z to the room `gc` (two thirds of four persons: three voices), signed by `signers` and naming `names` beside the room."""
    return ST.offer(i, signers[0], "z", "member", "gc", "group", ("gc",) + tuple(names), head=("gc",), policy="community_invite", cosigners=tuple(signers[1:]) + ("z",))


GCR = ST.offer("gc", "p1", ("p1", "p2", "p3", "p4"), "member", "@", "self", cosigners=("p2", "p3", "p4"), names=("a1b", "S2", "S3", "S4"))
COUNT_WORLD = [S1, K.SP[2], K.SP[3], K.SP[4], A1B, A1C, EVG, AZ, GCR]      # (pz taken off by the two keys left is a row of its own case: a reader that signed it has kept pz's addition)
READERS = (None, "zz", "p2", "p1b", "p1c", "pz")
# (name, the counted row, its names beside the room, its signers, {reader: met})
COUNT_CASES = [
    ("the row's past holds the removal and pz's addition: pz is nobody's, for every reader: two voices of three",
     ("evg", "az"), ("pz", "p2", "p3"), {None: False, "zz": False, "p2": False, "p1b": False, "p1c": False, "pz": False}),
    ("the row's past holds pz's addition and not the removal: pz is the person's; a reader that kept the removal reads it as nobody's (two nodes differ)",
     ("az",), ("pz", "p2", "p3"), {None: True, "zz": True, "p2": True, "p1b": False, "p1c": False, "pz": True}),
    ("the same row signed by p1's own key instead of pz: every reader alike",
     ("az",), ("p1", "p2", "p3"), {r: True for r in READERS}),
    ("pz taken off by the two keys left, and the row after that: pz is nobody's for every reader, the one whose own line is pz's addition too",
     ("ev2",), ("pz", "p2", "p3"), {None: False, "zz": False, "p2": False, "p1b": False, "p1c": False, "pz": False}),
]


# an election: D's list (a first key D, two devices d2 and d3, D taken off by them, and pz added alone by D at the early head); pz ranks C, and the room's other ballots tie B and C
ED, EA2 = K.found("ED", "D"), K.add("ead2", "ED", "d2", ("D",), ("ED",))
EA3 = K.add("ead3", "ED", "d3", ("D", "d2"), ("ead2",))
EEV = K.evict("eevg", "ED", "D", ("d2", "d3"), ("ead3",))
EAZ = K.add("eaz", "ED", "pz", ("D",), ("ED",))
EBAL = [K.EL.ballot(i, k, r, ("lm", "ead2")) for i, k, r in (("ba", "A", "B"), ("bb", "B", "B"), ("bc", "C", "C"), ("be", "E", "C"))]


def election_rows(names):
    return [ED, EA2, EA3, EEV, EAZ, dict(K.EL.G5, names=("ead2",)), K.EL.LM] + EBAL + [K.EL.ballot("bz", "pz", "C", names), K.EL.elect("ec", "C", ("ba", "bb", "bc", "be", "bz"))]


def election_met(names, reader):
    S = CK.concluded(CK.kept(list(K.ELW.opened(election_rows(names)))), K.RULE)
    P = [q for q in S.Cs if q["id"] in S.anc["ec"]]
    with ST.reading_as(S, reader):
        return bool(ST.election_count(S.by["ec"], P, lambda x, y: x in S.anc[y], {q["id"]: q for q in P}))


# a window: p2's list is the same shape (a first key p2, devices p2b and p2c, p2 taken off by them, pz2 added alone by p2 at the early head); p1 opens a proposal to the others, which p3 and pz2 refuse
# (two of three others, and never fewer than two)
B2B, B2C = K.add("b2b", "S2", "p2b", ("p2",), ("S2",)), K.add("b2c", "S2", "p2c", ("p2", "p2b"), ("b2b",))
EVP = K.evict("evp", "S2", "p2", ("p2b", "p2c"), ("b2c",))
AZ2 = K.add("az2", "S2", "pz2", ("p2",), ("S2",))
WIN_OPEN = K.WN.opener("op", "p1", "proposal@others", "gc", ("gc",))
# (name, the rows the objection of pz2 names beside the window, the outcome)
WINDOW_CASES = [
    ("a window: pz2's objection names the removal and pz2's addition: pz2 is nobody's, one voice of two is short", ("evp", "az2"), "open"),
    ("a window: pz2's objection names the addition and not the removal: pz2 is p2's, two of three others refuse", ("az2",), "refused"),
]


def window_rows(names):
    return list(COUNT_WORLD) + [B2B, B2C, EVP, AZ2, WIN_OPEN, K.WN.answer("o1", "pz2", "op", "object", ("op",) + tuple(names)), K.WN.answer("o2", "p3", "op", "object", ("op",))]


def window_met(names):
    return K.window_outcome(window_rows(names))


def count_met(rows, names, signers, reader):
    rows = list(rows) + ([EV2] if "ev2" in names else [])
    S = CK.concluded(CK.kept(rows + [admit("adm", signers, names)]), K.RULE)
    return bool(ST.reader_state(S, reader).C.get("adm"))            # the rows concluded again for the reader (reader_state): an admission stands for it or does not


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
    # counts: pz's voice, each reader
    for name, names, signers, want in COUNT_CASES:
        for rd, w in want.items():
            n += 1
            got = count_met(COUNT_WORLD, names, signers, rd)
            if got != w: bad.append((name, "count", rd, got, w))
    # an election reads no reader (CC 4.5.13), and its ballots are read in their own past: pz's ballot with the removal in its past is nobody's, without it the person's
    for names, w in ((("lm", "ead2", "eevg", "eaz"), False), (("lm", "ead2", "eaz"), True)):
        for rd in (None, "d2", "d3", "zz", "pz"):
            n += 1
            got = election_met(names, rd)
            if got != w: bad.append(("election", names, rd, got, w))
    for name, names, want in WINDOW_CASES:
        n += 1
        got = window_met(names)
        if got != want: bad.append((name, "window", got, want))
    # the audience's persons: the voice of a key for a reader, and the person's keys
    for name, rows, person, want in CASES:
        for rd, w in want.items():
            v, ks = voice_and_keys(rows, person, rd, "pz")
            if ks != w: bad.append((name, "audience keys", rd, sorted(ks), sorted(w)))
            if ("pz" in w) != (v == person): bad.append((name, "audience voice of pz", rd, v, "pz" in w))
    return bad, n


PLANTS = ((ST, ("reader_keys_unread", "reader_void_roster_unread", "ballot_ack_unread", "reader_exclusion_unread")), (AU, ("reader_audience_unread",)))


def scenes():
    """The worlds of the counts above, for the scene file of the seat rule (`seat.json`): (rows, the rule that reads them, the readers each is read for)."""
    out = []
    for name, names, signers, want in COUNT_CASES:
        out.append((list(COUNT_WORLD) + ([EV2] if "ev2" in names else []) + [admit("adm", signers, names)], "seat", tuple(r for r in want if r is not None)))
    for names in (("lm", "ead2", "eevg", "eaz"), ("lm", "ead2", "eaz")):
        out.append((list(K.ELW.opened(election_rows(names))), "seat", ()))
    for name, names, want in WINDOW_CASES:
        out.append((list(K.ELW.opened(window_rows(names))), "window", ()))
    return out


def fixture(with_refs):
    assert not problems()[0]
    out = []
    for name, rows, person, want in CASES:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "person": person,
                    "readers": [{"reader": rd, "keys": sorted(w)} for rd, w in want.items()]})
    counts = []
    for name, names, signers, want in COUNT_CASES:
        rows = list(COUNT_WORLD) + ([EV2] if "ev2" in names else []) + [admit("adm", signers, names)]
        refs = {}
        counts.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": "adm",
                       "readers": [{"reader": rd, "met": w} for rd, w in want.items()]})
    elections = []
    for names, w in ((("lm", "ead2", "eevg", "eaz"), False), (("lm", "ead2", "eaz"), True)):
        refs = {}
        rows = list(K.ELW.opened(election_rows(names)))
        elections.append({"name": "pz's ballot names %s: %s, for every reader" % (", ".join(names[1:]), "the person's" if w else "nobody's"),
                          "rows": with_refs(rows, refs), "refs": refs, "row": "ec", "met": w})
    return {"source": "models/causal_kernel/check_reader_keys.py", "cases": out, "counts": counts, "elections": elections}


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
