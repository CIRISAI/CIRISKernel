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
# the two rooms are private rooms of their own, founded by a key of no list here (a voice's `room` names a row, as a room is one)
RC = ST.found("C", "z1", ("z1",), {}, membership="private")
RD = ST.found("D", "z1", ("z1",), {}, membership="private")
WORLD_A = [S, A2, RC, RD] + VC
WORLD_B = [RC, RD] + VC + VD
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
    return ST.person_of(S_, "at", k, place)


def keys_of(rows, place, person):
    S_ = CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE)
    return sorted(ST.person_keys(S_, person, place))


def problems():
    out = []
    for name, rows, place, reps, keys in CASES:
        for k, want in reps.items():
            got = rep(rows, place, k)
            if got != want: out.append("world %s, place %s: rep(%s) is %s, the text says %s" % (name, place or "outside", k, got, want))
        got = keys_of(rows, place, "k1")
        if got != keys: out.append("world %s, place %s: keys(k1) are %s, the text says %s" % (name, place or "outside", got, keys))
    return out


# POINT 2, a count: a private room C seats the voices of m1, m2, m3 (each a room key of its own); m1 also begins a self, with a device s2 that its list
# names. The admission of q signed by s2 and m2 is counted over the voices: s2 has no standing in the room, so it is no voice of m1 and the count has one
# voice of three. (Read with every list together, s2 spoke for m1 in the room.) Signed by m1 and m2, or by m2 and m3, it concludes.
import check_room_keys as CR  # noqa: E402
SELF = [KP.found("S", "m1"), KP.add("s2", "S", "s2", ("m1",), ("S",))]
GP = ST.found("g", "m1", ("m1", "m2", "m3"), {"moderate": ("m1",)}, cosigners=("m2", "m3"), membership="private")
VOICES = KP.voice_in("vm1", ["m1"], "g") + KP.voice_in("vm2", ["m2"], "g") + KP.voice_in("vm3", ["m3"], "g")


def admission(signers):
    a = CR.admit("aq", "q", signers, ("g",))
    return dict(a, names=tuple(a["names"]) + ("s2", "vm1", "vm2", "vm3"))


COUNT = [("signed by the self's device and one voice: one voice of three", ("s2", "m2"), False),
         ("signed by the voice's own key and another: two of three", ("m1", "m2"), True),
         ("signed by two voices: two of three", ("m2", "m3"), True)]


def count_problems(plant=None):
    out = []
    if plant: ST.MUT.add(plant)
    try:
        for name, signers, want in COUNT:
            rows = [GP] + SELF + VOICES + [admission(signers)]
            got = bool(CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE).C.get("aq"))
            if got != want: out.append("count in a private room, %s: concludes %s, the text says %s" % (name, got, want))
    finally: ST.MUT.discard(plant)
    return out


# POINT 3, who is given the room's key: one answer per room (seat.room_key_recipients)
TSELF = [KP.found("T", "m2"), KP.add("t2", "T", "t2", ("m2",), ("T",))]
GH = ST.found("h", "m1", ("m1", "m2"), {"moderate": ("m1",)}, cosigners=("m2",))
GP2 = ST.found("g", "m1", ("m1", "m2"), {"moderate": ("m1",)}, cosigners=("m2",), membership="private")
VP = KP.voice_in("vm1", ["m1", "m1b"], "g") + KP.voice_in("vm2", ["m2", "m2b"], "g")
VH = KP.voice_in("vh", ["m1", "m1h"], "g")                         # a voice of m1 placed in room g, which room h is not
B1, B2 = KP.bind("nb1", "n1", "m1"), KP.bind("nb2", "n2", "m1")
ALLOWS = lambda node, room: node != "n2"                             # the owner's allow list names the room for n1 and not for n2
AGENTS = lambda node: ["ag1"] if node == "n1" else []               # n1 serves `self` with an agent
RECIPIENTS = [
    ("a private room: the room keys of the voices placed in it; the self's device and every other list left out", [GP2] + SELF + TSELF + VP, "g", {},
     ["m1", "m1b", "m2", "m2b"]),
    ("an ordinary room: the keys of the identities' own lists; a voice's key of another room left out", [GH, GP2] + SELF + TSELF + VH, "h", {},
     ["m1", "m2", "s2", "t2"]),
    ("an ordinary room, nodes of the identity's key: the node whose owner's allow list does not name the room is left out", [GH] + SELF + TSELF + [B1, B2], "h",
     {"allows": ALLOWS, "agents_on": AGENTS}, ["m1", "m2", "n1", "s2", "t2"]),
    ("the person's own room (`self`): the keys of its list, its nodes the allow list names, and the agents on them that serve it", SELF + [B1, B2], "S",
     {"allows": ALLOWS, "agents_on": AGENTS}, ["ag1", "m1", "n1", "s2"]),
]


def recipient_problems(plant=None):
    out = []
    if plant: ST.MUT.add(plant)
    try:
        for name, rows, room, kw, want in RECIPIENTS:
            got = ST.room_key_recipients(CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE), room, **kw)
            if got != want: out.append("given the room's key, %s: %s, the text says %s" % (name, got, want))
    finally: ST.MUT.discard(plant)
    return out


# (planted break, the point it breaks): each must change an answer above
PLANTS = [("place_unread", "point 1"), ("elsewhere_unread", "point 1"), ("count_place_unread", "point 2"), ("recipients_by_parts", "point 3"),
          ("recipients_nodes_unfiltered", "point 3"), ("recipients_agents_everywhere", "point 3")]


def all_problems(plant=None):
    if plant: ST.MUT.add(plant)
    try: return problems() + count_problems() + recipient_problems()
    finally: ST.MUT.discard(plant)


# PINS: where `rep_of`'s rule for a key elsewhere (a key that two lists name, read as a machine of the room) could decide an answer that is NOT a count. The rule is
# gated on a place being read (`PLACE[-1] is not ANY`), and a place is read only by `count_persons`, `person_keys`, `person_of` and `room_key_recipients`: every other reading
# (a lone act, whose a seat is, an authored row, a statement's voice, a removal's subject, a key grant, a Commit's members) reads no place, so the rule cannot decide there.
# The cases state that: a key of a self and a voice (world A), a key of voices in two rooms (world B), read by the authored-row and the statement readings, with no place.
def author_read(rows, k):
    S_ = CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE)
    return ST.author_person_at(S_, "at", k)


def statement_read(rows, kid, iss):
    S_ = CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE)
    anc = S_.anc["at"]
    return ST.statement_voice([q for q in S_.Cs if q["id"] in anc or q["id"] == "at"], kid, iss, False)


PIN_WORLDS = [("A", WORLD_A + [READ_A], ["k1", "k2", "c1"]), ("B", WORLD_B + [READ_B], ["k1", "c1", "d1"])]


def pins(with_refs):
    out = []
    for name, rows, keys in PIN_WORLDS:
        for k in keys:
            refs = {}
            out.append({"name": "world %s, the party of a row authored by %s" % (name, k), "rows": with_refs(rows, refs), "refs": refs, "kind": "author", "row": "at", "key": k,
                        "iss": None, "want": author_read(rows, k), "tag": None})
            refs = {}
            tag, party = statement_read(rows, k, "k1")
            out.append({"name": "world %s, what a statement of %s as k1 speaks for" % (name, k), "rows": with_refs(rows, refs), "refs": refs, "kind": "statement", "row": "at", "key": k,
                        "iss": "k1", "want": party, "tag": tag})
    return out


def fixture(with_refs):
    """The cases for the crate (tools/kernel_fixtures.py writes them to tests/fixtures/one_list.json): `reads` (each of the two worlds read in a place: the person a
    key speaks for, and the live keys of k1), `counts` (an admission counted in a private room) and `recipients` (who is given a room's key, with the host's two
    facts as data: the nodes whose owner's allow list does not name the room, and the agents on each node). A place is a room's id, or null for outside."""
    reads, counts, recipients = [], [], []
    for name, rows, place, reps, keys in CASES:
        refs = {}
        assert rep_problems(name, rows, place, reps, keys) == [], name
        reads.append({"name": "world %s, place %s" % (name, place or "outside"), "rows": with_refs(rows, refs), "refs": refs, "place": place, "reps": reps,
                      "person": "k1", "keys": keys})
    for name, signers, want in COUNT:
        refs = {}
        rows = [GP] + SELF + VOICES + [admission(signers)]
        got = bool(CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE).C.get("aq"))
        assert got == want, name
        counts.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "row": "aq", "concludes": want})
    for name, rows, room, kw, want in RECIPIENTS:
        refs = {}
        got = ST.room_key_recipients(CK.concluded(CK.kept(list(ELW.opened(rows))), KP.RULE), room, **kw)
        assert got == want, name
        recipients.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "room": room, "allows": "allows" in kw,
                           "not_allowed": ["n2"] if "allows" in kw else [], "agents": {"n1": ["ag1"]} if "agents_on" in kw else {}, "want": want})
    return {"source": "models/causal_kernel/check_one_list.py", "reads": reads, "counts": counts, "recipients": recipients, "pins": pins(with_refs)}


def rep_problems(name, rows, place, reps, keys):
    out = []
    for k, want in reps.items():
        got = rep(rows, place, k)
        if got != want: out.append((k, got, want))
    if keys_of(rows, place, "k1") != keys: out.append(("keys", keys_of(rows, place, "k1"), keys))
    return out


def main():
    bad = all_problems()
    caught = 0
    for plant, point in PLANTS:
        if all_problems(plant): caught += 1
        else: bad.append("plant %s (%s) is not caught" % (plant, point))
    for b in bad: print(b)
    n = sum(len(c[3]) + 1 for c in CASES) + len(COUNT) + len(RECIPIENTS)
    print("RESULT: %s: %d readings, %d of %d planted breaks caught" % ("ok" if not bad else "%d differ" % len(bad), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
