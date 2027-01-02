#!/usr/bin/env python3
"""
check_one_chat.py: which of two persons' rooms of two is the chat (ONE_CHAT.md; one_chat.py; proofs/TwoRoom.lean; the crate's `one_chat`).

  1. LEAN: the Python transcription of TwoRoom.lean's `chat` (`lean_chat`) is the definition the model is held to. With `--lean` the
     transcription itself is run against Lean over every subset of the small universe (needs `lean` and proofs/TwoRoom.lean).
  2. EXHAUSTIVE worlds: every subset of the facts founded / seat / over of two rooms (one founding date per room, two dates) and two
     persons, built as REAL rows (seat constructors), the model's answer equal to the Lean choice; and a second world with a second seating of
     each person in one room (seated again). Rooms with two founding rows are covered by their own cases (Lean reads them as two rooms, the
     model never picks between them).
  3. CASES: one per sentence of the page, over real rows, each with the seat reads it relies on asserted (`effects`: a roster).
  4. Every case replayed in other row orders.
  5. SWEEP: row order never matters; the choice moves only for chat_moves' two reasons (the chosen room stopped being full, or a later full room
     appeared).
  6. The planted breaks of one_chat.py, each caught by a named case.
`fixture(with_refs)` is the table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/one_chat.json).
"""
import itertools
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_lone_acts as LA  # noqa: E402
import one_chat as OC  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
RULE = LA.RULE
A, B = "a", "b"


# ---- the Lean definition (proofs/TwoRoom.lean), transcribed ----------------------------------------------------------------------
def lean_full(h, r, t):
    """TwoRoom.Full: founded, both seated, and no third person (p >= 2) seated."""
    seated = lambda p: any(f[0] == "seat" and f[1] == r and f[2] == p and ("over", r, p, f[3]) not in h for f in h)
    third = any(f[0] == "seat" and f[1] == r and f[2] >= 2 and ("over", r, f[2], f[3]) not in h for f in h)
    return ("founded", r, t) in h and seated(0) and seated(1) and not third


def lean_chat(h):
    """TwoRoom.chat: the last of the full rooms by (date, id); None where there is none."""
    cand = sorted((f[2], f[1]) for f in h if f[0] == "founded" and lean_full(h, f[1], f[2]))
    return cand[-1] if cand else None


# ---- the world -------------------------------------------------------------------------------------------------------------------
SA = ST.offer("SA", "a", ("a",), "self", "@", "self")
SB = ST.offer("SB", "b", ("b",), "self", "@", "self")
SC = ST.offer("SC", "c", ("c",), "self", "@", "self")
A2 = ST.offer("a2", "a", "a2", "self", "SA", "group", ("SA",), head=("SA",), policy="self_roster_add", counted="self", cosigners=("a2",))
PEOPLE = [SA, SB, SC, A2]


def room(r, t=10, two=True, **kw):
    """The founding row of room r, signed by a founder that is neither person (the founding seats nobody of the pair); `t` its own stated date."""
    kw = dict(kw)
    if t is not None:
        kw["asserted_at"] = t
    if two:
        kw["cohort_subkind"] = "pair"
    return ST.found(r, "F", ("F",), {"moderate": ("F",)}, **kw)


def seat(r, k, n="", head=None, names=()):
    """Key k seated in room r (a counted invitation, k cosigning); a second seating names its head (`head`) and what it follows (`names`)."""
    return ST.offer("s%s%s%s" % (r, k, n), "F", k, "member", r, "group", (r,) + tuple(names), head=(head or r,),
                    policy="community_invite", cosigners=(k,))


def over(r, k, n="", of=None):
    """Key k resigns from room r (it ends its stay at the head it names: the seat)."""
    return ST.resignation("o%s%s%s" % (r, k, n), k, r, (of or "s%s%s%s" % (r, k, n),))


def both(r, t=10, **kw):
    return [room(r, t, **kw), seat(r, A), seat(r, B)]


def conclude(rows):
    return CK.concluded(CK.kept(list(rows)), RULE)


def founders_out(rows):
    """The founder (key F, no person) leaves the room at once, so the roster holds the pair and whoever else is seated: a founding row seats its
    signer, and TwoRoom's facts seat nobody by founding."""
    return list(rows) + [ST.resignation("oF%s" % r["id"], "F", r["id"], (r["id"],)) for r in rows
                         if r["kind"] == "offer" and r.get("obj") == r["id"] and r["signer"] == "F" and tuple(r["to"]) == ("F",)]


def case(name, rows, want, facts=None, effects=(), model_only=False):
    return {"name": name, "rows": PEOPLE + founders_out(rows), "want": want, "facts": facts or {}, "effects": list(effects), "model_only": model_only}


def W(chat=None, rooms=(), open=(), half=(), unread=(), third=()):
    return {"chat": chat, "rooms": list(rooms), "open": list(open), "half": list(half), "unread": list(unread), "third": list(third)}


def ROSTER(r, *ks):
    return ("roster", r, sorted(ks))


PRIV = lambda r, t=30: ST.found(r, "F", ("F",), {"moderate": ("F",)}, asserted_at=t, cohort_subkind="pair", membership="private")


def VOICES(**rooms):
    return {"voices": rooms}


def private_world():
    import roomkey as RK
    va, _ = RK.voice_rows("vA", ["ra0", "ra1"])
    vb, _ = RK.voice_rows("vB", ["rb0"])
    return list(va) + list(vb)


def pseat(r, k):
    return ST.offer("sp%s%s" % (r, k), "F", k, "member", r, "group", (r,), head=(r,), policy="community_invite", cosigners=(k,))


X3 = ST.found("x2", "F", ("F", "a", "b"), {"moderate": ("F",)}, cosigners=("a", "b"), asserted_at=40, cohort_subkind="pair")      # a room founded with all three seated
XF = ST.resignation("oFx2", "F", "x2", ("x2",))                                                    # the founder leaves it
X3EV = ST.unseat("x2ev", "F", "b", "member", "x2", "group", ("x2",), head=("x2",), cosigners=("a",))   # b removed by a count of two
WITH_NAMES = lambda r, n: dict(r, names=tuple(r["names"]) + tuple(n))
R1, R2 = both("r1", 10), both("r2", 20)
FD_A, FD_B = dict(room("f1a", 10), group_id="rv"), dict(room("f1b", 20), group_id="rv")      # two founding rows declaring one room

CASES = [
    case("no room: no chat", [], W()),
    case("one room of two both are in: the chat", R1, W("r1", ["r1"])),
    case("a room both are in whose founding row does not state it is of two is no chat", [room("r1", 10, two=False), seat("r1", A), seat("r1", B)], W()),
    case("TwoRoom.two: of two rooms both are in, the one founded last", R1 + R2, W("r2", ["r1", "r2"])),
    case("start over: a room founded later, the old room still shown (rooms), the new one the chat",
         R1 + both("r0", 50), W("r0", ["r0", "r1"])),
    case("someone leaves the chat: the older room is the chat, the left room is still shown and is a half",
         R1 + R2 + [over("r2", A)], W("r1", ["r1", "r2"], half=["r2"]), effects=[ROSTER("r2", "b")]),
    case("a person removed by a count of two: the room is a half, the other room the chat",
         R1 + [X3, XF, X3EV], W("r1", ["r1", "x2"], half=["x2"]), effects=[ROSTER("x2", "a")]),
    case("a person who left and is seated again: the later room is the chat again",
         R1 + R2 + [over("r2", A), seat("r2", A, "2", head="sr2a", names=("or2a",))], W("r2", ["r1", "r2"]),
         effects=[ROSTER("r2", "a", "b")]),
    case("both leave the later room: it is no chat and no half", R1 + R2 + [over("r2", A), over("r2", B)], W("r1", ["r1", "r2"]),
         effects=[ROSTER("r2")]),
    case("a third person seated in the later room: it is no candidate (what is written to the one must not be read by another), the older room is the chat",
         R1 + R2 + [seat("r2", "c")], W("r1", ["r1", "r2"], third=[("r2", ("c",))]), effects=[ROSTER("r2", "a", "b", "c")]),
    case("the third person leaves: the later room is the chat again",
         R1 + R2 + [seat("r2", "c"), over("r2", "c")], W("r2", ["r1", "r2"]), effects=[ROSTER("r2", "a", "b")]),
    case("a third person in the older room only: the later room is the chat and the older stays shown", R1 + [seat("r1", "c")] + R2,
         W("r2", ["r1", "r2"], third=[("r1", ("c",))])),
    case("a key whose person cannot be told (no roster of it) counts as possibly a third: the room is open, never the chat",
         R1 + [room("r2", 20), seat("r2", A), seat("r2", B), seat("r2", "z")], W("r1", ["r1", "r2"], open=["r2"], unread=[("r2", (("person", "r2", "z"),))])),
    case("equal dates: the greater room id", both("ra", 20) + both("rb", 20), W("rb", ["ra", "rb"])),
    case("equal dates, the ids in the other order of writing", both("rb", 20) + both("ra", 20), W("rb", ["ra", "rb"])),
    case("the date is first: an earlier founding with the greater id loses", both("r9", 10) + both("r1", 20), W("r1", ["r1", "r9"])),
    case("the date is the founding row's own stated one, not what it names or when it arrived",
         [WITH_NAMES(room("r1", 10), ("SA", "SB", "SC")), seat("r1", A), seat("r1", B)] + R2, W("r2", ["r1", "r2"])),
    case("a room only one is in is a half: for writing before there is a chat, lowest id first",
         [room("r3", 10), seat("r3", A), room("r1", 20), seat("r1", A), room("r2", 30), seat("r2", B)], W(None, [], half=["r1", "r2", "r3"])),
    case("a room both were in and only one is in now is no chat and a half", R1 + [over("r1", B)], W(None, ["r1"], half=["r1"])),
    case("a device of a person seats the person: a seat by a device key counts", [room("r1", 10), seat("r1", "a2"), seat("r1", B)],
         W("r1", ["r1"]), effects=[ROSTER("r1", "a2", "b")]),
    case("a key that is nobody's seats nobody", [room("r1", 10), seat("r1", "z"), seat("r1", B)], W(None, [], half=["r1"])),
    case("a later room one of the two has left does not displace the chat and is not open", R1 + [room("r2", 20), seat("r2", A)],
         W("r1", ["r1"], half=["r2"])),
    # unread: a date, a voice, a founding row
    case("a later room whose founding row states no date cannot be ordered: it is open, never out",
         R1 + [room("r2", None), seat("r2", A), seat("r2", B)], W("r1", ["r1", "r2"], open=["r2"], unread=[("r2", (("date", "r2"),))])),
    case("a private room, the voices not given: unread, open where there is no chat",
         private_world() + [PRIV("pr"), pseat("pr", "ra0"), pseat("pr", "rb0")], W(None, [], open=["pr"], unread=[("pr", (("voice", "pr", "a"), ("voice", "pr", "b")))])),
    case("a private room, both voices given: the chat", private_world() + [PRIV("pr"), pseat("pr", "ra0"), pseat("pr", "rb0")],
         W("pr", ["pr"]), facts=VOICES(pr={"a": "ra0", "b": "rb0"})),
    case("two voices, the second stated by the host from its own fact (pair_with): the chat", private_world() + [PRIV("pr"), pseat("pr", "ra0"), pseat("pr", "rb0")],
         W("pr", ["pr"]), facts=VOICES(pr={"a": "ra0", "b": "rb0"})),
    case("a room whose second voice is not placed yet is open, the older free room is the chat",
         R1 + private_world() + [PRIV("pr"), pseat("pr", "ra0"), pseat("pr", "rb0")], W("r1", ["r1"], open=["pr"], unread=[("pr", (("voice", "pr", "a"), ("voice", "pr", "b")))])),
    case("the same once the voices are placed: the later room is the chat", R1 + private_world() + [PRIV("pr"), pseat("pr", "ra0"), pseat("pr", "rb0")],
         W("pr", ["pr", "r1"]), facts=VOICES(pr={"a": "ra0", "b": "rb0"})),
    case("a private room with a third voice that is not stated as the pair's: possibly a third, open, never the chat",
         private_world() + [ST.offer("vC", "rc0", ("rc0",), "key", "@", "self", room=__import__("roomkey").ROOM), PRIV("pr"), pseat("pr", "ra0"), pseat("pr", "rb0"), pseat("pr", "rc0")],
         W(None, ["pr"], open=["pr"], unread=[("pr", (("person", "pr", "rc0"),))]), facts=VOICES(pr={"a": "ra0", "b": "rb0"})),
    case("a private room, one voice given and in the room: the other's unread keeps it open",
         private_world() + [PRIV("pr"), pseat("pr", "ra0"), pseat("pr", "rb0")], W(None, [], open=["pr"], unread=[("pr", (("voice", "pr", "b"),))]),
         facts=VOICES(pr={"a": "ra0"})),
    case("a private room, one voice given and not in the room: the other's voice cannot make it full, it is a half",
         private_world() + [PRIV("pr"), pseat("pr", "rb0")], W(None, [], half=["pr"], unread=[]), facts=VOICES(pr={"a": "ra0", "b": "rb0"})),
    case("a private room, one voice given and not in the room, the other unset: out, not open",
         private_world() + [PRIV("pr"), pseat("pr", "rb0")], W(), facts=VOICES(pr={"a": "ra0"})),
    case("an unread private room founded earlier than the chat is unread and not open", R1 + [PRIV("pr", 5)] + private_world() + [pseat("pr", "ra0")],
         W("r1", ["r1"], unread=[("pr", (("voice", "pr", "b"),))]), facts=VOICES(pr={"a": "ra0"})),
    case("an unread private room founded later than the chat is open", R1 + private_world() + [PRIV("pr", 30), pseat("pr", "ra0"), pseat("pr", "rb0")],
         W("r1", ["r1"], open=["pr"], unread=[("pr", (("voice", "pr", "a"), ("voice", "pr", "b")))])),
    case("a private room: a voice bound to the person is the room keys the voice's roster seats", private_world() + [PRIV("pr"), pseat("pr", "rb0")],
         W(None, [], half=["pr"]), facts=VOICES(pr={"a": "ra0", "b": "rb0"})),
    case("a founding row held and not concluded: the room cannot be read, it is open (model only: a rule that fails the founding row)",
         R1 + both("r2", 20), W("r1", ["r1"], open=["r2"], unread=[("r2", (("founding", "r2"),))]), model_only=True),
]
CASES.append(case("two founding rows that claim one group id are two rows and no candidate: the group is contested and open, never the chat", [FD_A, FD_B, seat("f1a", A), seat("f1a", B)],
                  W(None, [], open=["rv"], unread=[("rv", (("rivals", ("f1a", "f1b")),))])))
CASES.append(case("two rows claiming one group id beside a clear room: the clear room is the chat, the contested group stays open",
                  [FD_A, FD_B] + R1, W("r1", ["r1"], open=["rv"], unread=[("rv", (("rivals", ("f1a", "f1b")),))])))
def RVK(i, k, names=()):
    """Key k's own revocation (revoke all)."""
    return CK.row(i, "revoke", k, tuple(names), key=k, ra=None)


BD = ST.offer("bd", "b", "b2", "self", "SB", "group", ("SB",), head=("SB",), policy="self_roster_add", counted="self", cosigners=("b2",))
CASES += [
    case("a person whose only live key in the last-founded room is revoked is not seated there: the older room is the chat",
         [BD] + R1 + [room("r2", 20), seat("r2", A), seat("r2", "b2"), RVK("rvb2", "b2", ("sr2b2", "bd"))],
         W("r1", ["r1", "r2"], half=["r2"]), effects=[ROSTER("r2", "a")]),
    case("a device seated in the last-founded room is taken off its person's own roster: that room is a half and is still shown",
         [BD] + R1 + [room("r2", 20), seat("r2", A), seat("r2", "b2"), ST.unseat("bdx", "b", "b2", "self", "SB", "group", ("bd", "sr2b2"), head=("bd",), policy="self_roster_evict", counted="self", cosigners=("b2",))],
         W("r1", ["r1", "r2"], half=["r2"])),
    case("the only live key of the other person in the older-dated room is revoked: the later room is the chat",
         [BD, room("r1", 10), seat("r1", A), seat("r1", "b2"), RVK("rvb2", "b2", ("sr1b2", "bd"))] + R2,
         W("r2", ["r1", "r2"], half=["r1"])),
    case("a person with two devices in the last room, one revoked, is still seated",
         [BD] + R1 + [room("r2", 20), seat("r2", A), seat("r2", B), seat("r2", "b2"), RVK("rvb2", "b2", ("sr2b2", "bd"))],
         W("r2", ["r1", "r2"])),
    case("start over with the same key and no row saying so: both rooms full, the one founded last is the chat",
         R1 + both("r7", 40), W("r7", ["r1", "r7"])),
]
# two devices of one person, unaware of each other: each reader's own answer, and the answer once they have exchanged rows
DEV_A = [room("r1", 10), seat("r1", A), seat("r1", B)]
DEV_B = [room("r2", 20), seat("r2", "a2"), seat("r2", B)]
CASES += [
    case("two devices unaware of each other: the first device holds only the first room", DEV_A, W("r1", ["r1"])),
    case("two devices unaware of each other: the second holds only the second room", DEV_B, W("r2", ["r2"])),
    case("two devices after they exchange rows: both read the later room, in any order", DEV_A + DEV_B, W("r2", ["r1", "r2"])),
]
def founded_as(r, t, **kw):
    """A room whose FIRST version (the founding row) carries `kw` (cohort_subkind, pair_before: the host's bridge), both persons seated."""
    return [ST.found(r, "F", ("F",), {"moderate": ("F",)}, asserted_at=t, **kw), seat(r, A), seat(r, B)]


LATER = lambda r, **kw: CK.row("v2" + r, "note", "F", (r,), obj=r, **kw)        # a later version of the community's record: no founding row
CASES += [
    case("pair stated by the founding row and the host says no: a room of two", founded_as("r1", 10, cohort_subkind="pair", pair_before=False), W("r1", ["r1"])),
    # the other value is one no rule reads (`geographic`, CC 3.2): with `public` the public room's door seats nobody in this room, so neither answer
    # could differ and the planted break subkind_other_host was not caught (found on 2027-01-02, on the tree of 0.20.0)
    case("another value stated and the host says yes: not a room of two", founded_as("r1", 10, cohort_subkind="geographic", pair_before=True), W()),
    case("none stated and the host's bridge says yes (a room founded before the member existed): a room of two", founded_as("r1", 10, pair_before=True), W("r1", ["r1"])),
    case("none stated and the host's bridge says no: not a room of two", founded_as("r1", 10, pair_before=False), W()),
    case("a later version states pair, the founding row none and the host no: no change", founded_as("r1", 10, pair_before=False) + [LATER("r1", cohort_subkind="pair")], W()),
    case("a later version drops or changes it: the first version stands, no change",
         founded_as("r1", 10, cohort_subkind="pair") + [LATER("r1", cohort_subkind="public")], W("r1", ["r1"])),
]
NAMES = [c["name"] for c in CASES]
assert len(NAMES) == len(set(NAMES)), "case names must be unique"


# ---- running -------------------------------------------------------------------------------------------------------------------
def answer(S, facts, a=A, b=B):
    got = OC.chat(S, a, b, facts)
    return {"chat": got["chat"], "rooms": got["rooms"], "open": got["open"], "half": got["half"], "unread": got["unread"], "third": got["third"]}


def orders(rows):
    tail = rows[1:]
    rnd = random.Random(len(rows) * 7 + 1)
    out = [[rows[0]] + tail[::-1], tail + [rows[0]]]
    for _ in range(3):
        p = list(tail)
        rnd.shuffle(p)
        out.append([rows[0]] + p)
    return out


def effect_problems(c, S):
    bad = []
    for e in c["effects"]:
        if e[0] == "roster":
            got = sorted(ST.live_roster(S, e[1]))
            if got != e[2]:
                bad.append("%s: seat reads roster of %s as %r, want %r" % (c["name"], e[1], got, e[2]))
    return bad


def problems_of_cases(plain=False):
    bad = []
    for c in CASES:
        S = conclude(c["rows"])
        if c["model_only"]:
            S.C[next(q["id"] for q in S.rows if q["id"] == "r2")] = False
            S.Cs = [r for r in S.rows if S.C.get(r["id"])]
        got = answer(S, c["facts"])
        if got != c["want"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["want"]))
        if plain:
            continue
        bad += effect_problems(c, S)
        if c["model_only"]:
            continue
        for o in orders(c["rows"]):
            g2 = answer(conclude(o), c["facts"])
            if g2 != got:
                bad.append("%s: order: %r then %r" % (c["name"], got, g2))
    return bad


# ---- the exhaustive worlds -----------------------------------------------------------------------------------------------------
def rows_of(h):
    """The real rows of a set of facts: ("founded", r, t), ("seat", r, p, n), ("over", r, p, n). A founding row is signed by a founder that
    seats nobody of the pair; a seating by the person's own key (p: 0 is a, 1 is b); a leaving is its resignation naming the seating; a second
    seating (n 1) follows the first and the leaving where those are held, and stands alone where not."""
    key = {0: A, 1: B, 2: "c"}
    rows = []
    for f in sorted(h):
        if f[0] == "founded":
            rows.append(room("r%d" % f[1], f[2]))
    held = {(f[1], f[2], f[3]) for f in h if f[0] == "seat"}
    gone = {(f[1], f[2], f[3]) for f in h if f[0] == "over" and (f[1], f[2], f[3]) in held}
    for (r, p, n) in sorted(held):
        k = key[p]
        if n == 0:
            rows.append(seat("r%d" % r, k))
        elif (r, p, 0) in held and (r, p, 0) in gone:
            rows.append(seat("r%d" % r, k, "2", head="sr%d%s" % (r, k), names=("or%d%s" % (r, k),)))
        else:
            rows.append(seat("r%d" % r, k, "2"))
    for (r, p, n) in sorted(gone):
        k = key[p]
        rows.append(over("r%d" % r, k) if n == 0 else over("r%d" % r, k, "2", of="sr%d%s2" % (r, k)))
    return PEOPLE + founders_out(rows)


def model_chat(h, shuffle=None):
    rows = rows_of(h)
    if shuffle is not None:
        rows = shuffle(rows)
    got = OC.chat(conclude(rows), A, B, None)["chat"]
    return None if got is None else got


def lean_name(h):
    c = lean_chat(h)
    return None if c is None else "r%d" % c[1]


def world_one():
    """Two rooms (ids 1 and 2), each founded at most once on date 1 or 2; seat and over of each person in each room (first seating)."""
    facts = [("seat", r, p, 0) for r in (1, 2) for p in (0, 1)] + [("over", r, p, 0) for r in (1, 2) for p in (0, 1)]
    for f1 in (None, 1, 2):
        for f2 in (None, 1, 2):
            fo = [("founded", r, t) for r, t in ((1, f1), (2, f2)) if t]
            for m in range(1 << len(facts)):
                yield frozenset(fo + [facts[i] for i in range(len(facts)) if m >> i & 1])


def world_two():
    """One room founded once, both persons: first and second seatings, and their leavings."""
    facts = [("seat", 1, p, n) for p in (0, 1) for n in (0, 1)] + [("over", 1, p, n) for p in (0, 1) for n in (0, 1)]
    for m in range(1 << len(facts)):
        h = frozenset([("founded", 1, 1)] + [facts[i] for i in range(len(facts)) if m >> i & 1])
        # not read as the Lean facts: a second seating that LEAVES while the first still stands. The seat model has one stay per key, and a
        # resignation ends it (the member leaves the room), so the two seatings are not independent facts there: see ONE_CHAT.md (the report)
        if any(("over", 1, p, 1) in h and ("seat", 1, p, 0) in h and ("over", 1, p, 0) not in h for p in (0, 1)):
            world_two.skipped += 1
            continue
        yield h


world_two.skipped = 0


def world_three():
    """Two rooms (1 founded on date 1, 2 on date 2), three persons: a seating and a leaving of each in each room (the third person is person 2)."""
    facts = [("seat", r, p, 0) for r in (1, 2) for p in (0, 1, 2)] + [("over", r, p, 0) for r in (1, 2) for p in (0, 1, 2)]
    for m in range(1 << len(facts)):
        yield frozenset([("founded", 1, 1), ("founded", 2, 2)] + [facts[i] for i in range(len(facts)) if m >> i & 1])


def exhaustive():
    bad, n = [], 0
    for gen in (world_one, world_two, world_three):
        for h in gen():
            n += 1
            want, got = lean_name(h), model_chat(h)
            if want != got:
                bad.append("exhaustive: Lean %r, model %r over %r" % (want, got, sorted(h)))
                if len(bad) > 5:
                    return bad, n
    return bad, n


def sweep(count=600):
    bad, rnd = [], random.Random(5)
    pool = list(world_one()) + rnd.sample(list(world_three()), 1500)
    facts_all = [("founded", r, t) for r in (1, 2) for t in (1, 2)] + [("seat", r, p, 0) for r in (1, 2) for p in (0, 1)] + \
                [("over", r, p, 0) for r in (1, 2) for p in (0, 1)] + [("seat", r, 2, 0) for r in (1, 2)] + [("over", r, 2, 0) for r in (1, 2)]
    moved = 0
    for i in range(count):
        h = rnd.choice(pool)
        base = model_chat(h)
        for o in range(2):
            sh = random.Random(i * 3 + o)
            if model_chat(h, lambda x: sh.sample(x, len(x))) != base:
                bad.append("sweep %d: row order changed the choice" % i)
        f = rnd.choice(facts_all)
        if f in h or (f[0] == "founded" and any(g[0] == "founded" and g[1] == f[1] for g in h)):
            continue
        h2 = h | {f}
        now = model_chat(h2)
        if now != base:
            moved += 1
            old = None if base is None else (next(g for g in h2 if g[0] == "founded" and "r%d" % g[1] == base))
            still = old is not None and lean_full(h2, old[1], old[2])
            later = [g for g in h2 if g[0] == "founded" and lean_full(h2, g[1], g[2]) and old is not None and (old[2], old[1]) <= (g[2], g[1]) and g != old]
            if old is not None and still and not later:
                bad.append("sweep %d: the choice moved from %s to %s with no reason (adding %r to %r)" % (i, base, now, f, sorted(h)))
            if old is None and now is None:
                bad.append("sweep %d: moved to nothing" % i)
    sweep.n, sweep.moved = count, moved
    return bad


LEAN_EVAL = """import TwoRoom
open TwoRoom TwoRoom.Fact
def U : List Fact := [founded 1 1, founded 2 2, seat 1 0 0, seat 1 1 0, seat 1 2 0, seat 2 0 0, seat 2 1 0, seat 2 2 0, over 1 0 0, over 1 1 0, over 1 2 0, over 2 0 0, over 2 1 0, over 2 2 0]
def sub (m : Nat) : List Fact := (List.range U.length).filterMap fun i => if (m / 2^i) % 2 == 1 then U[i]? else none
def show' (o : Option (Nat × Nat)) : String := match o with | none => "none" | some (t, r) => s!"{t} {r}"
def main : IO Unit := do
  for m in List.range (2^U.length) do IO.println s!"{m} {show' (chat (sub m))}"
"""


def lean_run():
    """The transcription `lean_chat` against Lean itself over the 16384 subsets of the universe of `world_three`: run only with --lean."""
    here = os.path.dirname(HERE)
    proofs = os.path.join(os.path.dirname(os.path.dirname(HERE)), "proofs")
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, LEAN_PATH=d)
        subprocess.run(["lean", "-M", "6000", "-T", "200000", "--root=" + proofs, "-o", os.path.join(d, "TwoRoom.olean"), os.path.join(proofs, "TwoRoom.lean")],
                       check=True, capture_output=True, env=env)
        with open(os.path.join(d, "Eval.lean"), "w") as f:
            f.write(LEAN_EVAL)
        out = subprocess.run(["lean", "--run", os.path.join(d, "Eval.lean")], check=True, capture_output=True, text=True, env=env).stdout.split("\n")
    U = [("founded", 1, 1), ("founded", 2, 2)] + [("seat", r, p, 0) for r in (1, 2) for p in (0, 1, 2)] + [("over", r, p, 0) for r in (1, 2) for p in (0, 1, 2)]
    bad = []
    for line in out:
        if not line.strip():
            continue
        m, rest = line.split(" ", 1)
        h = frozenset(U[i] for i in range(len(U)) if int(m) >> i & 1)
        want = rest.strip()
        c = lean_chat(h)
        got = "none" if c is None else "%d %d" % c
        if want != got:
            bad.append("transcription: Lean %s, transcription %s over %r" % (want, got, sorted(h)))
    return bad, len([x for x in out if x.strip()])


# ---- planted breaks ---------------------------------------------------------------------------------------------------------------
PLANTS = [
    ("pair_unread", "a room both are in whose founding row does not state it is of two is no chat"),
    ("later_unread", "TwoRoom.two: of two rooms both are in, the one founded last"),
    ("id_unread", "equal dates: the greater room id"),
    ("id_first", "the date is first: an earlier founding with the greater id loses"),
    ("left_unread", "someone leaves the chat: the older room is the chat, the left room is still shown and is a half"),
    ("stated_unread", "the date is the founding row's own stated one, not what it names or when it arrived"),
    ("third_unread", "a third person seated in the later room: it is no candidate (what is written to the one must not be read by another), the older room is the chat"),
    ("third_unplaced_out", "a key whose person cannot be told (no roster of it) counts as possibly a third: the room is open, never the chat"),
    ("pair_host_only", "pair stated by the founding row and the host says no: a room of two"),
    ("subkind_other_host", "another value stated and the host says yes: not a room of two"),
    ("pair_later_read", "a later version states pair, the founding row none and the host no: no change"),
    ("pair_bridge_always", "pair stated by the founding row and the host says no: a room of two"),
    ("revoked_unread", "a person whose only live key in the last-founded room is revoked is not seated there: the older room is the chat"),
    ("device_unread", "a device of a person seats the person: a seat by a device key counts"),
    ("unread_in", "a later room whose founding row states no date cannot be ordered: it is open, never out"),
    ("voice_unread", "a private room, both voices given: the chat"),
    ("rival_picked", "two founding rows that claim one group id are two rows and no candidate: the group is contested and open, never the chat"),
    ("half_unread", "a room only one is in is a half: for writing before there is a chat, lowest id first"),
    ("ever_live_only", "a device seated in the last-founded room is taken off its person's own roster: that room is a half and is still shown"),
    ("rooms_now_only", "a room both were in and only one is in now is no chat and a half"),
    ("open_all", "an unread private room founded earlier than the chat is unread and not open"),
    ("open_earlier", "an unread private room founded earlier than the chat is unread and not open"),
    ("date_unread_quiet", "a later room whose founding row states no date cannot be ordered: it is open, never out"),
]


def misses(plant):
    OC.MUT.clear()
    OC.MUT.add(plant)
    try:
        return problems_of_cases(plain=True) + exhaustive_small()
    finally:
        OC.MUT.clear()


def exhaustive_small():
    """A thin slice of the exhaustive world for the plants that only it can see."""
    bad = []
    rnd = random.Random(3)
    pool = list(world_one())
    for h in rnd.sample(pool, 150):
        if lean_name(h) != model_chat(h):
            bad.append("exhaustive: differs")
            break
    return bad


# ---- the crate's table --------------------------------------------------------------------------------------------------------------
def row_orders(ids):
    rnd = random.Random(len(ids) * 13 + 5)
    out = [list(ids), list(ids)[::-1], list(ids[2:]) + list(ids[:2])]
    for _ in range(2):
        x = list(ids)
        rnd.shuffle(x)
        out.append(x)
    return out


def flat_unread(u):
    out = []
    for room_, ms in u:
        flat = []
        for m in ms:
            flat.append([m[0]] + [x for p in m[1:] for x in (list(p) if isinstance(p, tuple) else [p])])
        out.append([room_, flat])
    return out


def fixture(with_refs):
    cases = []
    for c in CASES:
        if c["model_only"]:
            continue
        refs = {}
        wrows = with_refs([dict(r, iss=r["signer"]) for r in c["rows"]], refs)
        w = c["want"]
        cases.append({"name": c["name"], "rows": wrows, "refs": refs, "orders": row_orders([r["id"] for r in wrows]), "a": A, "b": B,
                      "voices": [[room_, p, v] for room_, m in (c["facts"].get("voices") or {}).items() for p, v in m.items()],
                      "chat": [w["chat"]] if w["chat"] else [], "rooms": w["rooms"], "open": w["open"], "half": w["half"],
                      "unread": flat_unread(w["unread"]), "third": [[r_, list(ks)] for r_, ks in w["third"]]})
    return {"source": "models/causal_kernel/check_one_chat.py", "cases": cases}


def main():
    problems = problems_of_cases()
    ex_bad, ex_n = exhaustive()
    problems += ex_bad
    problems += sweep()
    lean_n = 0
    if "--lean" in sys.argv:
        lb, lean_n = lean_run()
        problems += lb
    caught = 0
    for mut, case_ in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case_) or case_ in p for p in h)
        caught += killed
        print("  plant %-20s %s" % (mut, "caught by %d" % len(h) if killed else "NOT CAUGHT by %r" % case_))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case_))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases (each in other row orders, %d with their seat reads asserted), %d exhaustive worlds equal to the Lean choice%s, "
          "%d sweep worlds (the choice moved %d times, each for one of chat_moves' two reasons), %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), sum(1 for c in CASES if c["effects"]), ex_n,
             (", transcription equal to Lean over %d subsets" % lean_n) if lean_n else "", getattr(sweep, "n", 0), getattr(sweep, "moved", 0), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
