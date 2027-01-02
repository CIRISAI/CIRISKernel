#!/usr/bin/env python3
"""The reader's line over a person's device list and a voice's list of room keys (CC 3.3.6.4: "A row naming a head of which
the reader has acknowledged a successor is a sibling. It is void for that reader, and never lands a change by a count over
that head"). On such a list a counted change beside one the reader has acknowledged, naming only heads in the past of that
change itself, is void for the reader; only a change IN FORCE draws the line (its count met over the rows held); an open,
refused or withdrawn proposal draws none. Every other object keeps the sibling-safe line (checkpoint.behind).

Each case: rows, the reader (None: no acknowledgement, a fresh reader), the keys the reader holds in the list's seat.
Run: python3 -I models/causal_kernel/check_self_line.py       exit 1 on any difference, an uncaught plant
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
sys.dont_write_bytecode = True
import check_key_person as K  # noqa: E402
import check_count_heads as CH  # noqa: E402
import checkpoint as CP  # noqa: E402
import window as WN  # noqa: E402

ST, CK = K.ST, K.CK
S0 = K.found("S", "g1")
b2 = K.add("b2", "S", "k2", ("g1",), ("S",))
t3 = K.add("t3", "S", "t", ("g1",), ("S",))                    # the key g1 alone seats at the founding head, beside b2
b3 = K.add("b3", "S", "k3", ("g1", "k2"), ("b2",))
b4 = K.add("b4", "S", "k4", ("g1", "k2"), ("b2",))             # a second honest addition at the same head, the same pair
w5 = K.add("w5", "S", "k5", ("k2", "k3"), ("b3",))             # two honest additions at one head, different pairs
w6 = K.add("w6", "S", "k6", ("g1", "k2"), ("b3",))
ev = K.evict("ev", "S", "k2", ("g1", "t"), ("b2", "t3"))       # g1 and the key it added remove k2, at both heads
ev2 = K.evict("ev2", "S", "k2", ("g1", "t"), ("t3",))          # at t's own head alone
rt = K.evict("rt", "S", "t", ("g1", "k2"), ("b2", "t3"))       # g1 and k2 remove t
rm = K.evict("rm", "S", "k2", ("g1", "k3"), ("b3",))           # the laptop g1 and the tablet k3 remove the stolen phone
p = K.add("p", "S", "t", ("k2",), ("b3",))                     # the phone's own proposal, alone: no count met
pe = K.evict("pe", "S", "g1", ("k2",), ("b3",))                # the phone's unapproved removal of the laptop
p2 = K.add("p2", "S", "t", ("k2", "k3"), ("b3",))              # approved: k3 helped it
rm2 = K.evict("rm2", "S", "k2", ("g1", "k3", "t"), ("p2",))         # the removal signed again at the newer head
q1 = K.add("q1", "S", "u1", ("k2",), ("b3",))                  # a chain of three proposals of one key, each alone
q2 = K.add("q2", "S", "u2", ("k2",), ("q1",))
q3 = K.add("q3", "S", "u3", ("k2",), ("q2",))
a = lambda i, k, h: dict(CH.ack(i, k, h), obj="S", room="S")


def holders(rows, own, slot="self", obj="S"):
    S = K.answer_state(rows)
    return tuple(sorted(ST.Seats(S, own=own).holders(slot, obj)))


# (name, rows, reader, the keys the reader holds); every case is read in every arrival order of its rows
CASES = [
    ("the key g1 alone seats beside k2's bind: a reader with no acknowledgement holds both", [S0, b2, t3], None, ("g1", "k2", "t")),
    ("a contact that acknowledged k2's bind: the sibling t is void, k2 stays", [S0, b2, t3, a("af", "f", "b2")], "f", ("g1", "k2")),
    ("the second device, which signed its own bind: t is void for it", [S0, b2, t3], "k2", ("g1", "k2")),
    ("g1 and t remove k2 at both heads: void for the contact", [S0, b2, t3, ev, a("af", "f", "b2")], "f", ("g1", "k2")),
    ("... and for k2 itself", [S0, b2, t3, ev, a("af", "f", "b2")], "k2", ("g1", "k2")),
    ("... a reader with no acknowledgement still reads the removal (the residual of CC 2.7.9)", [S0, b2, t3, ev], None, ("g1", "t")),
    ("g1 and t remove k2 at t's own head alone: void for the contact", [S0, b2, t3, ev2, a("af", "f", "b2")], "f", ("g1", "k2")),
    ("g1 and k2 remove t: the contact holds g1 and k2", [S0, b2, t3, rt, a("af", "f", "b2")], "f", ("g1", "k2")),
    ("three devices, k3 added above b2, t at the founding head: void for the contact", [S0, b2, b3, t3, a("af", "f", "b2")], "f",
     ("g1", "k2", "k3")),
    ("honest: two additions at one head by one pair, the reader acknowledged the first: both are in (D7b)",
     [S0, b2, b3, b4, a("af", "f", "b3")], "f", ("g1", "k2", "k3", "k4")),
    ("... and a reader that acknowledged neither holds both", [S0, b2, b3, b4], None, ("g1", "k2", "k3", "k4")),
    ("honest: additions by different pairs at one head, the reader acknowledged one: both are in (D7b)",
     [S0, b2, b3, w5, w6, a("af", "f", "w5")], "f", ("g1", "k2", "k3", "k5", "k6")),
    ("the removal beside an unapproved proposal that the node acknowledged: the proposal draws no line",
     [S0, b2, b3, p, rm, a("an", "n", "p")], "n", ("g1", "k3")),
    ("the removal beside an unapproved removal of the laptop, acknowledged: no line", [S0, b2, b3, pe, rm, a("an", "n", "pe")], "n",
     ("g1", "k3")),
    ("beside an approved change, acknowledged, at its own head: the removal two keys carry stands (D7b)",
     [S0, b2, b3, p2, rm, a("an", "n", "p2")], "n", ("g1", "k3", "t")),
    ("a row that adds a key already on the list, acknowledged, is no change and draws no line: k2's bind beside it stands",
     [S0, K.add("nc", "S", "g1", ("g1",), ("S",)), b2, a("an", "n", "nc")], "n", ("g1", "k2")),
    ("D15: one key's change and the one beside it, the reader marked both itself: both stay", [S0, b2, t3, a("m1", "n", "b2"), K.nm(a("m2", "n", "t3"), "m1")], "n",
     ("g1", "k2", "t")),
    ("... signed again at the newer head with a majority there, it lands", [S0, b2, b3, p2, rm2, a("an", "n", "p2")], "n",
     ("g1", "k3", "t")),
    ("a chain of three unapproved proposals of one key, the last acknowledged: the removal stands",
     [S0, b2, b3, q1, q2, q3, rm, a("an", "n", "q3")], "n", ("g1", "k3")),
    ("D16: the thief's key t at the founding head, then u on top of it: a reader with no acknowledgement holds both",
     [S0, b2, t3, K.add("u", "S", "tu", ("g1", "t"), ("t3",))], None, ("g1", "k2", "t", "tu")),
    ("D16: k2 and k3 added on two chains from the founding row: g1, k2, k3",
     [S0, b2, b3, K.add("b2x", "S", "k2", ("g1",), ("S",)), K.add("b3x", "S", "k3", ("g1", "k2"), ("b2x",))], None, ("g1", "k2", "k3")),
    ("D11: two additions at one head by different pairs: both in for a reader that acknowledged nothing",
     [S0, b2, b3, w5, w6], None, ("g1", "k2", "k3", "k5", "k6")),
    ("D15: two changes at one head, both acknowledged by separate rows: both stay in",
     [S0, b2, b3, b4, a("a1", "f", "b3"), a("a2", "f", "b4")], "f", ("g1", "k2", "k3", "k4")),
    ("D15: the second acknowledgement has the first in its past: both stay in",
     [S0, b2, b3, b4, a("a1", "f", "b3"), dict(a("a2", "f", "b4"), names=("a1", "b4"))], "f", ("g1", "k2", "k3", "k4")),
    ("D11: two one-day additions at one head, neither is in", [S0, b2] + K.lone_chg("t1", "g1", "self_roster_add", "kt", ("b2",))
     + K.lone_chg("t2", "k2", "self_roster_add", "ku", ("b2",)), None, ("g1", "k2")),
    ("the proposal acknowledged while open, then assented by k3 so that it lands: the removal beside it, two keys on it, stands (D7b)",
     [S0, b2, b3, p, rm, a("an", "n", "p"), K.ans("as", "k3", "p", "assent")], "n", ("g1", "k3", "t")),
]

# a lost first key g1 adds two keys of its own at the founding head beside k2's bind, and the three sign what comes after: none of the three
# is a key of the list for a reader that holds k2's bind, so they do not speak for each other (CC 2.7.8: a version is counted
# over "the newest counted versions among the heads it names"; CC 3.3.6.4: "A sibling is void for that reader")
_t1, _t2 = K.add("t1", "S", "u1", ("g1",), ("S",)), K.add("t2", "S", "u2", ("g1",), ("S",))
_ad = K.add("ad", "S", "u3", ("g1", "u1", "u2"), ("b2", "t1", "t2"))
_rk = K.evict("rk", "S", "k2", ("g1", "u1", "u2"), ("b2", "t1", "t2"))
for _nm, _d in (("add a third", _ad), ("remove k2", _rk)):
    CASES += [("two keys the first key added alone beside k2's bind, and the three %s, naming every head: void for a contact that marked k2" % _nm,
               [S0, b2, _t1, _t2, _d, a("m0", "f", "b2")], "f", ("g1", "k2")),
              ("... and for k2 itself, which signed its own bind", [S0, b2, _t1, _t2, _d], "k2", ("g1", "k2"))]
# ... while the owner's own devices repair such a list: each later one added again, naming every head, by all of them
_h3 = K.add("h3", "S", "k3", ("g1",), ("S",))
_again = [K.add("n2", "S", "k2", ("g1", "k2", "k3"), ("b2", "h3")), K.add("n3", "S", "k3", ("g1", "k2", "k3"), ("b2", "h3"))]
for _m in ("b2", "h3"):
    CASES.append(("a list whose devices were all added at the founding head, each added again by all of them: whole for a contact that marked %s" % _m,
                  [S0, b2, _h3] + _again + [a("m0", "f", _m)], "f", ("g1", "k2", "k3")))

# two changes at one head, a reader that marked none, the first, the second or both (D7, D15): an addition beside an addition,
# and an addition beside a removal of k3
d = K.add("d", "S", "kd", ("g1", "k2"), ("b3",))
f = K.add("f", "S", "kf", ("g1", "k2"), ("b3",))
ev3 = K.evict("ev3", "S", "k3", ("g1", "k2"), ("b3",))
for _nm, _x, _y, _wants in (
        ("two additions", d, f, (("g1", "k2", "k3", "kd", "kf"),) * 4),
        ("an addition and the removal of k3", d, ev3, (("g1", "k2", "kd"),) * 4)):
    for _w, _marks, _want in zip(("none", "the first", "the second", "both"),
                                 ([], [a("m1", "n", _x["id"])], [a("m2", "n", _y["id"])],
                                  [a("m1", "n", _x["id"]), a("m2", "n", _y["id"])]), _wants):
        CASES.append(("D7b, D15: %s at one head, the reader marked %s" % (_nm, _w), [S0, b2, b3, _x, _y] + _marks, "n", _want))

# a key that ended itself: a change with that end in its past is counted over the list less that key, which is no voice of it either (CC 3.3.6.4:
# "Both thresholds are counted over it, less each key whose own revocation is in the past of the change"). A change that does not have the end
# in its past counts the key, for every reader alike. The end is the seat lane's or the key lane's. (`holders` lists the seats: an ended key keeps
# its seat, and is no live key of the person: seat.person_keys.)
_end = lambda i, k, h, lane: (ST.unseat(i, k, k, "registered", k, "self", (h,)) if lane == "seat" else ST.R(i, "revoke", k, (h,), key=k, ra=None))
_cite = lambda r, *n: dict(r, names=tuple(r["names"]) + n)
_a3 = K.add("a3", "S", "k3", ("k2",), ("b2",))
_lone = K.lone_chg("w", "k2", "self_roster_add", "k4", ("b3",))
_no = dict(WN.answer("ob", "k3", "w", "raised", ("w",)), obj="S")          # k3 objects to the one-day request, in its window
for _ln in ("seat", "key"):
    _e2, _e3 = _end("ex", "g1", "b2", _ln), _end("ex", "g1", "b3", _ln)
    CASES += [("%s (%s lane)" % (_nm, _ln), _rows, _own, _want) for _nm, _rows, _own, _want in (
        ("ended: of two keys one ended itself, the other adds a key with the end in its past: it lands", [S0, b2, _e2, _cite(_a3, "ex")], None,
         ("g1", "k2", "k3")),
        ("ended: the same, the end not in its past: one of two, it does not land", [S0, b2, _e2, _a3], None, ("g1", "k2")),
        ("ended: of three keys, the ended one and another add a key: the ended key is no voice", [S0, b2, b3, _e3, _cite(K.add("b4", "S", "k4", ("g1", "k2"), ("b3",)), "ex")], None,
         ("g1", "k2", "k3")),
        ("ended: of three keys, the two that are left add a key", [S0, b2, b3, _e3, _cite(K.add("b4", "S", "k4", ("k2", "k3"), ("b3",)), "ex")], None, ("g1", "k2", "k3", "k4")),
        ("ended: of two keys, the one left asks to take itself off: no key would be left, so it stays",
         [S0, b2, _e2, _cite(K.evict("eo", "S", "k2", ("k2",), ("b2",)), "ex")], None, ("g1", "k2")),
        ("ended: of two keys, the one left takes the ended one off", [S0, b2, _e2, _cite(K.evict("eo", "S", "g1", ("k2",), ("b2",)), "ex")], None,
         ("k2",)),
        ("ended: k2 asks alone to add k4 and k3 objects: the one other key that is left, so it is refused",
         [S0, b2, b3, _e3, _cite(_lone[0], "ex")] + _lone[1:] + [_no], None, ("g1", "k2", "k3")),
        ("ended: the same, the end not in its past: one of two others, so it lands", [S0, b2, b3, _e3] + _lone + [_no],
         None, ("g1", "k2", "k3", "k4")),
        ("ended: a change one key alone carried because the other had ended is void beside an acknowledged one",
         [S0, b2, _e2, _cite(_a3, "ex"), K.add("a5", "S", "k5", ("g1", "k2"), ("b2",)), a("af", "f", "a5")], "f", ("g1", "k2", "k5")),
    )]
# an act that is not in force puts nothing behind it, at an older head either (CC 3.3.6.4: "A proposal that is open, refused or withdrawn is no
# successor, whoever acknowledged it"): a change at b2 beside b3, and an open request at b3 that the reader signed, answered or marked
_w = K.add("wo", "S", "kw", ("g1", "k2"), ("b2",))
_o3, _o2 = K.add("o3", "S", "t", ("k3",), ("b3",)), K.add("o2", "S", "t", ("k2",), ("b3",))
_all4 = ("g1", "k2", "k3", "kw")
CASES += [
    ("open request: the device that made it still holds the change beside its head", [S0, b2, b3, _w, _o3], "k3", _all4),
    ("open request: another reader that marked it does too", [S0, b2, b3, _w, _o3, a("am", "n", "o3")], "n", _all4),
    ("open request: the device that objected to it does too", [S0, b2, b3, _w, _o2, K.ans("ob", "k3", "o2", "raised")], "k3", _all4),
    ("open request: a reader that marked nothing holds the same", [S0, b2, b3, _w, _o3], None, _all4),
]

# WAITING: answers CC has ruled that this model does not give yet (built in acts-by-person: a removal beside an addition
# takes no vote from it, the vote judged at the past of its row; a lone addition of a device later removed follows the
# removal's reach). Not asserted; `python3 check_self_line.py --waiting` prints today's answers.
# the same voted by g1 and the removed key, and by g1 and k3: the vote is judged at the addition's own past (D11, R3b), so a
# removal beside it takes no vote from it
for _nm, _v in (("g1 and the removed k2", ("g1", "k2")), ("g1 and k3", ("g1", "k3"))):
    CASES.append(("D11, R3b: an addition voted by %s, beside the removal of k2: it stands" % _nm,
                  [S0, b2, b3, rm, K.add("d", "S", "kd", _v, ("b3",))], None, ("g1", "k3", "kd")))

# two removals at one head whose voters remove each other: both stand (D11), unless together they would empty the list (D9b)
_ra = K.evict("ra", "S", "k2", ("g1", "k3"), ("b3",))
_rb = K.evict("rb", "S", "g1", ("k2", "k3"), ("b3",))
CASES.append(("D11: two removals at one head whose voters remove each other: both stand, k3 alone holds",
              [S0, b2, b3, _ra, _rb], None, ("k3",)))

# WAITING: answers CC has ruled that this model does not give yet. Not asserted; `python3 check_self_line.py --waiting`
# prints today's answers.
_T = K.add("T", "S", "kt", ("g1",), ("S",))
_B = K.add("B", "S", "kb", ("g1",), ("S",))
_e1 = K.evict("e1", "S", "g1", ("k2", "k3"), ("b3",))
_e2 = K.evict("e2", "S", "k2", ("g1", "k3"), ("b3",))
_e3 = K.evict("e3", "S", "k3", ("g1", "k2"), ("b3",))
WAITING = [
    ("D9b (withdrawn-rows-modeller): three removals at one head, each with its own majority, that together would empty the list "
     "conclude nothing: expected g1, k2, k3",
     [S0, b2, b3, _e1, _e2, _e3], None, ("g1", "k2", "k3")),
    ("one device: g1 alone adds kt and kb at one head, kb removes g1 from a past with kb but not kt: kt is out (the row follows "
     "the removal's reach, R3b; acts-by-person): expected kb",
     [S0, _T, _B] + K.lone_chg("w", "kb", "self_roster_evict", "g1", ("B",)), None, ("kb",)),
]

# a voice's list of room keys reads the same line (scope `key`, the voice's founding row its own object)
import roomkey as RK  # noqa: E402

VA, _VH = RK.voice_rows("vA", ["d0", "d1"])
VT = ST.offer("vt", "d0", "t", "key", "vA", "group", ("vA",), head=("vA",), policy="self_roster_add", counted="key", cosigners=("t",))
VT2 = ST.offer("vt2", "d0", "t", "key", "vA", "group", ("vA+1",), head=("vA+1",), policy="self_roster_add", counted="key", cosigners=("t", "d1"))
va = lambda i, k, h: dict(CH.ack(i, k, h), obj="vA", room="vA")
VOICE_CASES = [
    ("a voice's list: d0 alone seats t beside d1's bind; a reader with no acknowledgement holds all", VA + [VT], None,
     ("d0", "d1", "t")),
    ("... a reader that acknowledged d1's bind: t is void for it", VA + [VT, va("af", "f", "vA+1")], "f", ("d0", "d1")),
    # an addition that has landed is taken back by nobody, here as on a person's list; a room key may lay down its own place (CC 3.1.3.2)
    ("a voice's list: d0 withdraws the landed addition of t, naming it alone: t stays", VA + [VT2, ST.withdraw("vw", "d0", "vt2", ("vt2",))], None, ("d0", "d1", "t")),
    ("... t withdraws it: its own place ends", VA + [VT2, ST.withdraw("vw", "t", "vt2", ("vt2",))], None, ("d0", "d1")),
]
# a room keeps the sibling-safe line: two admissions at one head, one acknowledged: both seat
RX = CH.admit("ax", "X", CH.FIVE, ("aG",))
RY = CH.admit("ay", "Y", CH.FIVE, ("aG",))
ROOM_CASES = [("a room: two admissions at one head, the reader acknowledged one: both seat (the sibling-safe line)",
               CH.ROOM + [RX, RY, CH.ack("ak", "R", "ax")], "R", frozenset("ABCDEFG") | {"X", "Y"})]


_D = K.add("D", "S", "d", ("g1", "k2"), ("b2",))                # a new phone, approved by both
_SW = K.evict("R", "S", "g1", ("k2",), ("b2",))                # the old phone off: the laptop asks, the phone says yes itself
_R1, _R2 = K.evict("r1", "S", "k2", ("g1", "k3"), ("b3",)), K.evict("r2", "S", "g1", ("k2", "k3"), ("b3",))
_x = K.add("x", "S", "k5", ("g1", "k2"), ("b3",))              # a further change on b3
_m = K.add("m", "S", "k6", ("g1", "k2", "k3"), ("x", "b4"))    # a later change that names both ends
_u = K.add("u", "S", "u", ("g1", "t"), ("t3",))
_tm = K.add("tm", "S", "u", ("g1", "t"), ("b2", "t3"))         # g1 and its own t name both ends
_six = [S0, b2, b3, K.add("c4", "S", "k4", ("g1", "k2"), ("b3",)), K.add("c5", "S", "k5", ("g1", "k2", "k3"), ("c4",)),
        K.add("c6", "S", "k6", ("g1", "k2", "k3"), ("c5",))]
_old = K.add("o", "S", "t", ("g1", "k2"), ("b3",))             # two lost devices of six, at the head where the list had three
# A reader whose node marks each change by itself as it comes into force (D15), in every order its rows may arrive:
# (name, rows, what it holds at the end, the rows that arrived first for the case to apply or None)
LIVE = [
    ("two additions at one head, one pair", [S0, b2, b3, b4], "g1 k2 k3 k4", None),
    ("two additions at one head, two pairs", [S0, b2, b3, w5, w6], "g1 k2 k3 k5 k6", None),
    ("a phone swap on a list of two", [S0, b2, _D, _SW, K.ans("y", "g1", "R", "assent")], "d k2", None),
    ("a phone swap on a list of three", [S0, b2, b3, K.add("D", "S", "d", ("g1", "k2"), ("b3",)), _R2], "d k2 k3", None),
    ("two removals that cross", [S0, b2, b3, _R1, _R2], "k3", None),
    ("the sibling comes after a further change, and a later change names both ends", [S0, b2, b3, b4, _x, _m], "g1 k2 k3 k4 k5 k6", None),
    ("a lost first key adds t alone at the founding head, k2 marked before", [S0, b2, t3], "g1 k2", ("b2", "t3")),
    ("... and then u, the two signing together", [S0, b2, t3, _u], "g1 k2", ("b2", "t3")),
    ("... and the two name both ends", [S0, b2, t3, _tm], "g1 k2", ("b2", "t3")),
    ("two lost devices of six add one at an old head, the list marked before", _six + [_old], "g1 k2 k3 k4 k5 k6", ("c4", "c5", "c6", "o")),
]


def live(order):
    """What the reader f holds after the rows arrived in `order`, its node marking each change in force for it, one by one."""
    held, marks, marked = [], [], set()
    for r in order:
        held.append(r)
        while True:
            S = K.answer_state(held + marks)
            stale = ST.Seats(S, own="f" if marks else None).stale
            new = [q["id"] for q in held if q["id"] not in marked and ST.self_roster_change(q) and ST.stands(S, q["id"]) and q["id"] not in stale]
            if not new: break
            marked.add(new[0]); marks.append(a("mark%d" % len(marks), "f", new[0]))
    return " ".join(holders(held + marks, "f"))


def arrivals(rows, first):
    """Every order in which the rows can arrive (each after the rows it names), the ids of `first` in that order among themselves."""
    ids = {r["id"] for r in rows}
    need = {r["id"]: {n for n in tuple(r["names"]) + tuple(r.get("head", ())) if n in ids and n != r["id"]} for r in rows}
    by = {r["id"]: r for r in rows}
    if first:
        for x, y in zip(first, first[1:]): need[y].add(x)
    def go(done):
        if len(done) == len(rows):
            yield [by[i] for i in done]; return
        for i in by:
            if i not in done and need[i] <= set(done): yield from go(done + [i])
    yield from go([])


def room_members(rows, own):
    S = K.answer_state(rows)
    return frozenset(ST.Seats(S, own=own).holders("member", "g"))


def orders(rows, n=24):
    return [[rows[0]] + list(o) for o in itertools.islice(itertools.permutations(rows[1:]), 0, n)]


PLANTS = ("contested_self_list", "fold_seated_base_self", "self_line_sibling_safe", "self_line_any_change", "line_not_sibling_safe", "device_list_recount", "marked_behind",
          "line_beside_one_key", "line_beside_void", "line_merge_unread", "line_merge_own_voice", "line_merge_sibling_voices",
          "list_revoked_unread", "window_list_revoked_unread", "empty_list_revoked_live", "beside_revoked_counted", "self_line_open_draws", "line_after_cut")


def problems():
    bad = []
    for name, rows, own, want in CASES:
        for o in orders(rows):
            if holders(o, own) != want:
                bad.append("%s: got %s, expected %s" % (name, holders(o, own), want)); break
    for name, rows, want, first in LIVE:
        got = {live(o) for o in arrivals(rows, first)}
        if got != {want}:
            bad.append("marked as they come, every order: %s: got %s, expected %s" % (name, sorted(got), want))
    for name, rows, own, want in VOICE_CASES:
        for o in orders(rows, 6):
            if holders(o, own, "key", "vA") != want:
                bad.append("%s: got %s, expected %s" % (name, holders(o, own, "key", "vA"), want)); break
    for name, rows, own, want in ROOM_CASES:
        for o in orders(rows, 6):
            if room_members(o, own) != want:
                bad.append("%s: got %s, expected %s" % (name, sorted(room_members(o, own)), sorted(want))); break
    return bad


def outcome(rows, pid):
    """What the window of one-day request `pid` says, as a host asks it (window.outcome), or None where the world has none."""
    S = K.answer_state(rows)
    return WN.outcome(S, pid, "recount") if S.C.get(pid) and S.by[pid].get("window") else None


def fixture(with_refs):
    """The cases for the crate (tests/self_line.rs): the rows with the ones that conclude, the reader, the seats it holds the list to have,
    the revocations in the key lane (which the crate reads through its key view) and, for a one-day request `w`, its window's outcome."""
    out = []
    for name, rows, own, want in CASES + VOICE_CASES:
        S = K.answer_state(rows)
        slot, obj = ("key", "vA") if (name, rows, own, want) in VOICE_CASES else ("self", "S")
        refs = {}
        out.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "reader": own, "slot": slot, "obj": obj,
                    "c": [bool(S.C.get(r["id"])) for r in S.rows], "holders": list(holders(rows, own, slot, obj)),
                    "revoked": [[r["id"], r["key"]] for r in S.rows if r["kind"] == "revoke"],
                    "outcome": outcome(rows, "w") if "w" in S.by else None})
    return {"about": "read under seat.json's law", "cases": out}


def main():
    if "--waiting" in sys.argv:
        for name, rows, own, want in WAITING:
            print("%s\n   today %s, ruled %s" % (name, holders(rows, own), want))
        return 0
    bad = problems()
    for b in bad: print("DIFFERENT:", b)
    missed = []
    for pl in PLANTS:
        CP.MUT.add(pl); ST.MUT.add(pl)
        try:
            hit = problems()
        finally:
            CP.MUT.discard(pl); ST.MUT.discard(pl)
        print("  plant %-24s %s" % (pl, ("caught by: " + hit[0][:90]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(pl)
    ok = not bad and not missed
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if ok else "problems",
          len(CASES) + len(LIVE) + len(VOICE_CASES) + len(ROOM_CASES), len(PLANTS) - len(missed), len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
