#!/usr/bin/env python3
"""
check_mls.py: the leaves of a room's MLS group (mls.py; rust `mls::leaf_vouch_live`, `mls::members_at`, `mls::delta`;
CC 5.1, CC 5.4.4).

Part 1  members_at: the leaves at a roster head (three devices three leaves; a node key never a leaf; an unvouched device;
        a revoked device; a withdrawn vouch (by the device, by the member, by a stranger); a superseded vouch; a lapsed
        and a not-yet-begun vouch; a vouch under a key that is not the member's; a vouch for another room; a removed
        member's and a resigned member's devices; a head the member is not yet seated at; a vouch not in the head's past;
        a head that waits; a head that states no instant).
Part 2  leaf_vouch_live: the live vouches of one device in one room at an instant (superseded, concurrent: both, lapsed,
        withdrawn, the member no longer seated).
Part 3  delta: leaves added and removed between two heads (from None = the empty group; a revocation, a resignation, a
        lapse).
Part 4  planted breaks (mls.MUT), each of which must change a case's answer.

Every case is read over rows concluded by the accept-all rule (the seats read what the rows say), in both arrival orders.

    python3 -I check_mls.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import mls as M  # noqa: E402

REV = [False]


def conclude(rows):
    rows = list(rows)
    return CK.concluded(CK.kept(rows[::-1] if REV[0] else rows), lambda r, P, past: True)


def found(i, k):
    return ST.offer(i, k, (k,), "self", "@", "self")


def add(i, roster, k, signers, heads):
    return ST.offer(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add",
                    counted="self", cosigners=tuple(signers[1:]) + (k,))


def head(i, names, h, at=5):
    """A row naming `names`, standing on the roster head(s) `h`, stating the instant `at`."""
    return CK.row(i, "note", "a", tuple(names), head=tuple(h), asserted_at=at)


F = ST.found("f", "a", ["a", "b"], cosigners=("b",))                          # the room f
ADDP = ST.offer("addp", "a", "p1", "member", "f", "group", ("f",), head=("f",), cosigners=("p1", "a", "b"))   # p1 seated
S = found("S", "p1")                                                          # p1's self roster
# (each add is signed by a strict majority of the roster at its head: the self roster's count is read at the reading, 0.6.12)
A1, A2, A3 = (add("a1", "S", "d1", ("p1",), ("S",)), add("a2", "S", "d2", ("p1", "d1"), ("a1",)),
              add("a3", "S", "d3", ("p1", "d1"), ("a2",)))
BASE = [F, ADDP, S, A1, A2, A3]
BN = ("addp", "a3")
# (M10: a device-signed vouch names, as `refs.also.voice`, the newest head of its person's key roster that seats the device:
# a3 seats d1, d2 and d3, so the Commit reader finds the member-to-device link in the vouch's own past)
V1, V2, V3 = (M.vouch("v1", "d1", "p1", "f", 0, 10, ("a3",)), M.vouch("v2", "d2", "p1", "f", 0, 10, ("a3",)),
              M.vouch("v3", "d3", "p1", "f", 0, 10, ("a3",)))
ALL3 = [V1, V2, V3]
N3 = head("n", BN + ("v1", "v2", "v3"), ("addp",))
INF = ST.offer("i", "a", ("a",), "founder", "@", "self", cohort_subkind="infrastructure")
ADDIN = ST.offer("addin", "a", "nn", "node", "i", "group", ("i",), head=("i",), cosigners=("nn", "a"))
RESIGN = ST.withdraw("wp", "p1", "addp", ("addp",))
SB = found("Sb", "b")                                                          # b's own list of keys, with b alone
OFFD1 = ST.unseat("offd1", "b", "d1", "self", "Sb", "group", ("Sb",), head=("Sb",), policy="self_roster_evict", counted="self")
ADDD2 = ST.offer("addd2", "a", "d2", "member", "f", "group", ("f", "a3"), head=("f",), cosigners=("d2", "a", "b"))     # the room seats d2, p1's second device
EV2 = ST.unseat("ev2", "p1", "d2", "self", "S", "group", ("a3",), head=("a3",), policy="self_roster_evict", counted="self", cosigners=("d1", "d2"))
RESIGND = ST.resignation("wd", "d1", "f", ("addp",), ("a3",))                 # p1 leaves under a second device, whose place on p1's list is in the row's past
WITHD = ST.withdraw("wa", "d1", "addp", ("addp", "a3"))                       # the same, as the withdrawal of the admission
REMOVE = ST.unseat("x", "a", "p1", "member", "f", "group", ("addp",), head=("addp",), policy="community_remove",
                   cosigners=("b",))
# d3's revocation names the rows it holds good, `trusted_through` (M10.6): the vouch v3, which the revocation does not have in its past
RV3 = dict(KE.revoke("rv3", "d3", 3, names=("a3",)), tt=("v3",))

EV3 = ST.unseat("ev3", "p1", "d3", "self", "S", "group", ("a3",), head=("a3",), policy="self_roster_evict", counted="self",
                cosigners=("d1", "d2"))
RET3 = add("ret3", "S", "d3", ("p1", "d1"), ("ev3",))
EV3B = ST.unseat("ev3b", "p1", "d3", "self", "S", "group", ("ret3",), head=("ret3",), policy="self_roster_evict", counted="self",
                 cosigners=("d1", "d2"))
A4 = add("a4", "S", "d4", ("p1", "d1"), ("ev3",))

# (name, rows, row, room, want): want a sorted list of device keys, or ["wait", id]
# A machine's seat is the key's own (CC 4.5.4: an agent's key is seated "in a scope of its own"; CC 3.1.4: "the signer is the member whose leaf it
# is"). The room's count seats the agent's key AG. A person x, who holds no seat in f, put AG on x's own list (the add names no record of AG)
# and has a second device dx
ADDAG = ST.offer("addag", "a", "AG", "agent", "f", "group", ("f",), head=("f",), cosigners=("AG", "b"))
SX = found("SX", "x")
AX, ADX = add("ax", "SX", "AG", ("x",), ("SX",)), add("adx", "SX", "dx", ("x", "AG"), ("ax",))
ADDX = ST.offer("addx", "a", "x", "member", "f", "group", ("addag",), head=("addag",), cosigners=("x", "b"))      # x seated as a member too
XW = [F, ADDAG, SX, AX, ADX]
VAG = M.vouch("vag", "AG", "AG", "f", 0, 10, ("addag",))          # the agent's own vouch, under its own name
VDX = M.vouch("vdx", "dx", "x", "f", 0, 10, ("adx",))             # x's device, under x's name
VAGX = M.vouch("vagx", "AG", "x", "f", 0, 10, ("adx",))           # the agent's key, as x's device
XE = ST.unseat("xe", "a", "AG", "agent", "f", "group", ("addx",), head=("addx",), cosigners=("b", "x"))      # the room removes the agent; x stays a member
VAGE = M.vouch("vage", "AG", "AG", "f", 0, 10, ("addag",))        # its own vouch, from before its removal
ADDZA = ST.offer("addza", "a", "zz", "agent", "f", "group", ("addag",), head=("addag",), cosigners=("b", "zz"))          # a key on no list: an agent's seat ...
ADDZM = ST.offer("addzm", "a", "zz", "member", "f", "group", ("addza",), head=("addza",), cosigners=("b", "zz"))         # ... and a member's seat
ZE = ST.unseat("ze", "a", "zz", "agent", "f", "group", ("addzm",), head=("addzm",), cosigners=("b",))                    # the agent's seat ended
VZ = M.vouch("vz", "zz", "zz", "f", 0, 10, ("addza",))
# a node's key nn on a person's list, in an infrastructure community where that person holds no seat
SY = found("SY", "y")
AY, ADY = add("ay", "SY", "nn", ("y",), ("SY",)), add("ady", "SY", "dy", ("y", "nn"), ("ay",))
MEMBERS = [
    ("a person with three vouched devices has three leaves", BASE + ALL3 + [N3], "n", "f", ["d1", "d2", "d3"]),
    ("an agent's key that a person's list also names holds its own leaf, by its own vouch under its own name",
     XW + [VAG, head("n", ("addag", "adx", "vag"), ("addag",))], "n", "f", ["AG"]),
    ("the person whose list names it holds no seat there and is read in by nothing: their device is no leaf",
     XW + [VDX, head("n", ("addag", "adx", "vdx"), ("addag",))], "n", "f", []),
    ("nor is the agent's key a leaf as that person's device", XW + [VAGX, head("n", ("addag", "adx", "vagx"), ("addag",))], "n", "f", []),
    ("where that person is a member too: their device is a leaf by their own seat, the agent's key by its own",
     XW + [ADDX, VAG, VDX, head("n", ("addx", "adx", "vag", "vdx"), ("addx",))], "n", "f", ["AG", "dx"]),
    ("the agent's key is no device of that member there: vouched as theirs, no leaf",
     XW + [ADDX, VAGX, VDX, head("n", ("addx", "adx", "vagx", "vdx"), ("addx",))], "n", "f", ["dx"]),
    ("the room has removed the agent, and the member whose list names it stays: the key gets no leaf as their device",
     XW + [ADDX, XE, VAGX, VDX, head("n", ("xe", "adx", "vagx", "vdx"), ("xe",))], "n", "f", ["dx"]),
    ("nor by its own earlier vouch", XW + [ADDX, XE, VAGE, VDX, head("n", ("xe", "adx", "vage", "vdx"), ("xe",))], "n", "f", ["dx"]),
    ("a key with an agent's and a member's seat has one leaf, its own", [F, ADDAG, ADDZA, ADDZM, VZ, head("n", ("addzm", "vz"), ("addzm",))], "n", "f", ["zz"]),
    ("once the agent's seat has ended it is owed nothing new there, though the member's seat names it",
     [F, ADDAG, ADDZA, ADDZM, ZE, VZ, head("n", ("ze", "vz"), ("ze",))], "n", "f", []),
    ("no person is read in by a node's seat: a node's key on a person's list gives that person's device no leaf",
     [INF, ADDIN, SY, AY, ADY, M.vouch("vdy", "dy", "y", "i", 0, 10, ("ady",)), head("n7", ("addin", "ady", "vdy"), ("addin",))], "n7", "i", []),
    ("a node key is never a leaf, though it vouches for itself", [INF, ADDIN, M.vouch("vn", "nn", "nn", "i", 0, 10),
                                                                   head("n7", ("addin", "vn"), ("addin",))],
     "n7", "i", []),
    ("an unvouched device is no leaf", BASE + [V1, V2, head("n", BN + ("v1", "v2"), ("addp",))], "n", "f", ["d1", "d2"]),
    ("the person's own key, unvouched, is no leaf", BASE + [head("n", BN, ("addp",))], "n", "f", []),
    ("a device key revoked in the head's past is no leaf", BASE + ALL3 + [RV3, head("n", BN + ("v1", "v2", "v3", "rv3"),
                                                                                      ("addp",))], "n", "f", ["d1", "d2"]),
    ("a revocation not in the head's past leaves it a leaf", BASE + ALL3 + [RV3, N3], "n", "f", ["d1", "d2", "d3"]),
    ("a vouch withdrawn by its device is gone", BASE + ALL3 + [M.withdraws("w2", "d2", "v2"),
                                                                head("n", BN + ("v1", "v2", "v3", "w2"), ("addp",))],
     "n", "f", ["d1", "d3"]),
    ("a withdrawal by the member's first key, which did not sign the vouch, ends nothing (CC 5.1)", BASE + ALL3 + [M.withdraws("w2", "p1", "v2"),
                                                                  head("n", BN + ("v1", "v2", "v3", "w2"), ("addp",))],
     "n", "f", ["d1", "d2", "d3"]),
    ("a withdrawal by a stranger is not admitted", BASE + ALL3 + [M.withdraws("w2", "z", "v2"),
                                                                   head("n", BN + ("v1", "v2", "v3", "w2"), ("addp",))],
     "n", "f", ["d1", "d2", "d3"]),
    ("a withdrawal not in the head's past is not read", BASE + ALL3 + [M.withdraws("w2", "d2", "v2"), N3], "n", "f",
     ["d1", "d2", "d3"]),
    ("a vouch superseded by a newer one that is withdrawn leaves no leaf (fail closed)",
     BASE + [V1, M.vouch("v1b", "d1", "p1", "f", 0, 10, ("v1",)), M.withdraws("w1b", "d1", "v1b"),
             head("n", BN + ("v1b", "w1b"), ("addp",))], "n", "f", []),
    ("a vouch superseded by a newer live one is one leaf", BASE + [V1, M.vouch("v1b", "d1", "p1", "f", 0, 10, ("v1",)),
                                                                  head("n", BN + ("v1b",), ("addp",))], "n", "f", ["d1"]),
    ("a lapsed vouch is no leaf", BASE + [V1, M.vouch("v2", "d2", "p1", "f", 0, 4), head("n", BN + ("v1", "v2"), ("addp",))],
     "n", "f", ["d1"]),
    ("a vouch not yet begun is no leaf", BASE + [V1, M.vouch("v2", "d2", "p1", "f", 6, 10),
                                                  head("n", BN + ("v1", "v2"), ("addp",))], "n", "f", ["d1"]),
    ("a vouch stating no end is no leaf", BASE + [V1, M.vouch("v2", "d2", "p1", "f", 0, None),
                                                   head("n", BN + ("v1", "v2"), ("addp",))], "n", "f", ["d1"]),
    ("a vouch under a key that is not the member's is no leaf", BASE + [V1, M.vouch("vz", "z", "p1", "f", 0, 10),
                                                                       head("n", BN + ("v1", "vz"), ("addp",))],
     "n", "f", ["d1"]),
    ("a vouch for another room is no leaf here", BASE + [V1, M.vouch("v2", "d2", "p1", "g", 0, 10),
                                                          head("n", BN + ("v1", "v2"), ("addp",))], "n", "f", ["d1"]),
    ("a member who resigned, the resignation in the head's past, has no leaves",
     BASE + ALL3 + [RESIGN, head("n", BN + ("v1", "v2", "v3", "wp"), ("addp",))], "n", "f", []),
    ("a member who resigned under a second device has none either", BASE + ALL3 + [RESIGND, head("n", BN + ("v1", "v2", "v3", "wd"), ("addp",))], "n", "f", []),
    ("nor one who withdrew the admission under a second device", BASE + ALL3 + [WITHD, head("n", BN + ("v1", "v2", "v3", "wa"), ("addp",))], "n", "f", []),
    ("a member removed, the removal the head: its devices leave",
     BASE + ALL3 + [REMOVE, head("n", BN + ("v1", "v2", "v3", "x"), ("x",))], "n", "f", []),
    ("a head the member is not yet seated at has none of its devices", BASE + ALL3 + [head("n", BN + ("v1", "v2", "v3"),
                                                                                           ("f",))], "n", "f", []),
    ("a vouch not in the head's past is not read", BASE + ALL3 + [head("n", BN, ("addp",))], "n", "f", []),
    # CC 3.3.6.4 (a device added back): d3 evicted (ev3), added back (ret3); a vouch stands only with the return in its own past
    ("a device added back: a vouch naming the return is a leaf",
     BASE + [EV3, RET3, M.vouch("vr", "d3", "p1", "f", 0, 10, ("ret3",)), head("n", BN + ("ev3", "ret3", "vr"), ("addp",))],
     "n", "f", ["d3"]),
    ("a device added back: a vouch of the same key without the return in its past is no leaf",
     BASE + [EV3, RET3, M.vouch("vr", "d3", "p1", "f", 0, 10, ("a3",)), head("n", BN + ("ev3", "ret3", "vr"), ("addp",))],
     "n", "f", []),
    ("a device added back: the vouch from before the eviction stays ended",
     BASE + [V3, EV3, RET3, head("n", BN + ("v3", "ev3", "ret3"), ("addp",))], "n", "f", []),
    ("a device added back with a NEW key: its vouch needs no return",
     BASE + [EV3, A4, M.vouch("v4", "d4", "p1", "f", 0, 10, ("a4",)), head("n", BN + ("ev3", "a4", "v4"), ("addp",))], "n", "f", ["d4"]),
    ("a device evicted again after the return: a vouch naming only the first return is no leaf",
     BASE + [EV3, RET3, EV3B, M.vouch("vr", "d3", "p1", "f", 0, 10, ("ret3",)), head("n", BN + ("ev3", "ret3", "ev3b", "vr"), ("addp",))],
     "n", "f", []),
    # the list of ANOTHER person removes d1, which it never named ("The roster that seats it revokes it", CC 2.4.1.1): nothing ends for d1
    ("a list that never named d1 removes it: d1 keeps its leaf", BASE + ALL3 + [SB, OFFD1, head("n", BN + ("v1", "v2", "v3", "offd1"), ("addp",))], "n", "f",
     ["d1", "d2", "d3"]),
    # the room seated p1 by the device d2, and p1's list has removed d2 since: the seat is p1's as before, for the devices p1 still has
    ("a person whose seat names a device that their list removed since: their other devices are leaves, that one is not",
     [F, ADDD2, S, A1, A2, A3, EV2] + ALL3 + [head("n", ("addd2", "a3", "ev2", "v1", "v2", "v3"), ("addd2",))], "n", "f", ["d1", "d3"]),
    ("a head naming a head not held waits on it", BASE + ALL3 + [head("n", BN + ("v1",), ("zz",))], "n", "f", ["wait", "zz"]),
    ("a head row not held waits on it", BASE + ALL3, "nx", "f", ["wait", "nx"]),
    ("a head stating no instant reads no term: no leaf", BASE + ALL3 + [CK.row("n", "note", "a", BN + ("v1", "v2", "v3"),
                                                                              head=("addp",))], "n", "f", []),
]

# (name, rows, room, device, t, want ids)
VNOW = BASE + [CK.row("nw", "note", "a", ("addp", "a3"), head=("addp",))]
LIVE = [
    ("one live vouch", VNOW + [V1], "f", "d1", 5, ["v1"]),
    ("at its end: none (half-open)", VNOW + [V1], "f", "d1", 10, []),
    ("before its start: none", VNOW + [M.vouch("v1", "d1", "p1", "f", 6, 10)], "f", "d1", 5, []),
    ("at its start: live", VNOW + [M.vouch("v1", "d1", "p1", "f", 6, 10)], "f", "d1", 6, ["v1"]),
    ("a newer vouch with the older in its past replaces it", VNOW + [V1, M.vouch("v1b", "d1", "p1", "f", 0, 10, ("v1",))],
     "f", "d1", 5, ["v1b"]),
    ("a newer vouch that is withdrawn still replaces it", VNOW + [V1, M.vouch("v1b", "d1", "p1", "f", 0, 10, ("v1",)),
                                                                M.withdraws("w1b", "d1", "v1b")], "f", "d1", 5, []),
    ("two concurrent vouches of one device: both live, none picked", VNOW + [V1, M.vouch("v1c", "d1", "p1", "f", 0, 10)],
     "f", "d1", 5, ["v1", "v1c"]),
    ("a withdrawn vouch is not live", VNOW + [V1, M.withdraws("w1", "d1", "v1")], "f", "d1", 5, []),
    ("a revoked device key has none", VNOW + [V1, KE.revoke("rv1", "d1", 3, names=("a1",))], "f", "d1", 5, []),
    ("another device's vouch is not this device's", VNOW + [V1], "f", "d2", 5, []),
    ("the member's person not seated in the room: none", [F, S, A1, A2, A3, V1], "f", "d1", 5, []),
    ("a vouch for another room", VNOW + [M.vouch("v1", "d1", "p1", "g", 0, 10)], "f", "d1", 5, []),
]

# (name, rows, room, from, to, (adds, removes)) or want ["wait", id]
N0 = head("n0", BN + ("v1", "v2", "v3"), ("addp",))
NRV = head("nrv", BN + ("v1", "v2", "v3", "rv3"), ("addp",))
NLATE = head("nlate", BN + ("v1", "v2", "v3"), ("addp",), 12)
DELTA = [
    ("from the empty group: every leaf is added", BASE + ALL3 + [N0], "f", None, "n0", (["d1", "d2", "d3"], [])),
    ("no change: nothing", BASE + ALL3 + [N0, head("n0b", BN + ("v1", "v2", "v3"), ("addp",), 6)], "f", "n0", "n0b", ([], [])),
    ("a device revoked between the heads is removed", BASE + ALL3 + [N0, RV3, NRV], "f", "n0", "nrv", ([], ["d3"])),
    ("a member's resignation removes every device",
     BASE + ALL3 + [N0, RESIGN, head("nr", BN + ("v1", "v2", "v3", "wp"), ("addp",))], "f", "n0", "nr", ([], ["d1", "d2", "d3"])),
    ("a vouch that lapses between the heads is removed", BASE + [V1, V2, M.vouch("v3", "d3", "p1", "f", 0, 8),
                                                                  head("n0", BN + ("v1", "v2", "v3"), ("addp",)),
                                                                  head("nl", BN + ("v1", "v2", "v3"), ("addp",), 9)],
     "f", "n0", "nl", ([], ["d3"])),
    ("a device vouched between the heads is added", BASE + [V1, V2, head("n1", BN + ("v1", "v2"), ("addp",)), V3,
                                                             head("n2", BN + ("v1", "v2", "v3"), ("addp",))],
     "f", "n1", "n2", (["d3"], [])),
    ("a withdrawn vouch between the heads is removed", BASE + ALL3 + [N0, M.withdraws("w2", "d2", "v2"),
                                                                       head("nw", BN + ("v1", "v2", "v3", "w2"), ("addp",))],
     "f", "n0", "nw", ([], ["d2"])),
    ("a to head not held waits on it", BASE + ALL3 + [N0], "f", "n0", "nx", ["wait", "nx"]),
    ("a from head not held waits on it", BASE + ALL3 + [N0], "f", "nx", "n0", ["wait", "nx"]),
]


def run(fn, rows, *a):
    r = fn(conclude(rows), *a)
    return list(r) if isinstance(r, tuple) and r and r[0] == "wait" else r


def answers():
    out = []
    for _, rows, row, room, _ in MEMBERS:
        out.append(M.members_at(conclude(rows), room, row))
    for _, rows, room, dev, t, _ in LIVE:
        out.append(M.leaf_vouch_live(conclude(rows), room, dev, t))
    for _, rows, room, a, b, _ in DELTA:
        r = M.delta(conclude(rows), room, a, b)
        out.append(r)
    for p in planned():
        out.append(p[5])
    return out


def wants():
    return [list(w) if not isinstance(w, tuple) or w[0] == "wait" else w for w in
            [c[-1] for c in MEMBERS] + [c[-1] for c in LIVE] + [c[-1] for c in DELTA] + [p[6] for p in planned()]]


def norm(x):
    if isinstance(x, tuple) and x and x[0] == "wait":
        return ["wait", x[1]]
    if isinstance(x, tuple):
        return [list(x[0]), list(x[1])]
    return list(x)


def problems():
    out = []
    REV[0] = False
    fwd = [norm(a) for a in answers()]
    REV[0] = True
    try:
        if [norm(a) for a in answers()] != fwd:
            out.append("ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    names = [c[0] for c in MEMBERS] + [c[0] for c in LIVE] + [c[0] for c in DELTA] + ["planned: " + p[0] for p in planned()]
    for n, g, w in zip(names, fwd, [norm(w) for w in wants()]):
        if g != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    return out


# a room whose roster has two or three newest changes beside each other: what a Commit that settles them will read (CIRISKernel#217)
ADDQ = ST.offer("addq", "a", "q1", "member", "f", "group", ("f",), head=("f",), cosigners=("q1", "a", "b"))             # q1 is admitted beside p1
ADDA2 = ST.offer("adda2", "a", "AG2", "agent", "f", "group", ("f",), head=("f",), cosigners=("AG2", "a", "b"))           # and an agent beside them
OUTP = ST.unseat("outp", "a", "p1", "member", "f", "group", ("addp",), head=("addp",), policy="community_remove", cosigners=("b",))    # p1 is removed again
RESB = ST.resignation("rb", "b", "f", ("addp",))                                                                        # b leaves
def settles(names, h):
    """A row that names `h` as its heads, and `names` besides."""
    return head("n", tuple(h) + tuple(names), h)


SEVERAL = [
    ("two admissions beside each other: both are seated", BASE + [ADDQ, settles(("a3",), ("addp", "addq"))], "n", "f", None),
    ("and an agent's beside them: its own name", BASE + [ADDQ, ADDA2, settles(("a3",), ("addp", "addq", "adda2"))], "n", "f", None),
    ("a leaving is named besides the two heads", BASE + [ADDQ, RESB, settles(("a3", "rb"), ("addp", "addq"))], "n", "f", None),
    ("the same leaving, held and not named", BASE + [ADDQ, RESB, settles(("a3",), ("addp", "addq"))], "n", "f", None),
    ("a leaving under a second device is named", BASE + [ADDQ, RESIGND, settles(("wd",), ("addp", "addq"))], "n", "f", None),
    ("a removal beside an admission", BASE + [ADDQ, OUTP, settles(("a3",), ("outp", "addq"))], "n", "f", None),
    ("the same, and the earlier head is named too", BASE + [ADDQ, OUTP, settles(("a3",), ("outp", "addq", "addp"))], "n", "f", None),
    ("an agent that a person's list names, and the person, beside each other",
     XW[:1] + XW[2:] + [ADDAG, dict(ADDX, head=("f",), names=("f",)), settles(("adx",), ("addag", "addx"))], "n", "f", None),
    ("one of the heads is not held", BASE + [ADDQ, settles(("a3",), ("addq", "zz"))], "n", "f", None),
]


def planned():
    """Who is seated, asked before the row is there (mls.seated_before), for every case of MEMBERS: the same rows less the one that asks, its heads, and the other
    rows it names. Each with what the placed row gives: the keys of the roster it reads, as persons and agents."""
    out = []
    for (name, rows, row, room, _) in MEMBERS + SEVERAL:
        r = next((q for q in rows if q["id"] == row), None)
        if r is None: continue                                      # (a case of a row that is not held: nothing asks)
        heads, names = tuple(r["head"]), tuple(n for n in r["names"] if n not in r["head"])
        S1, S0 = conclude(rows), conclude([q for q in rows if q["id"] != row])
        roster = ST.members_at_row(S1, row, room) if row in S1.by else ("wait", min(i for i in heads + names if i not in S1.by))
        if isinstance(roster, tuple): want = roster
        else:
            p, a, _ = M._seated(M._sub(S1, row), room, roster)
            want = (sorted(p), sorted(a))
        out.append((name, [q for q in rows if q["id"] != row], room, heads, names, M.seated_before(S0, room, heads, names), want))
    return out


PLANTS = ["ended_machine_leaf", "machine_seat_by_list", "node_leaf", "vouch_unread", "revocation_unread", "withdraw_unread", "supersede_unread", "term_unread",
          "seat_unread", "not_by_member_unread", "delta_drops_removal", "evicted_by_whole_key",
          "seated_by_heads_alone", "s:signed_over_head_rows", "s:stranger_evicts", "s:seat_goes_with_key"]                                         # `s:`: a planted break of seat.py


def main():
    bad = problems()
    for p in bad:
        print("DIFF", p)
    base = [norm(a) for a in answers()]
    missed = 0
    for name in PLANTS:
        mut, m = (ST.MUT, name[2:]) if name.startswith("s:") else (M.MUT, name)
        mut.add(m)
        try:
            caught = [norm(a) for a in answers()] != base
        finally:
            mut.discard(m)
        print("  plant %-26s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    n = len(MEMBERS) + len(LIVE) + len(DELTA) + len(planned())
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), n, len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


def fixture(with_refs):
    """The fixture `mls.json`: each case's rows (objects written as references by `with_refs`), question and answer."""
    def enc(rows):
        refs = {}
        return with_refs(rows, refs), refs
    out = {"members": [], "vouch_live": [], "delta": []}
    for (name, rows, row, room, want) in MEMBERS:
        r, refs = enc(rows)
        out["members"].append({"name": name, "rows": r, "refs": refs, "row": row, "room": room, "want": want})
    for (name, rows, room, dev, t, want) in LIVE:
        r, refs = enc(rows)
        out["vouch_live"].append({"name": name, "rows": r, "refs": refs, "room": room, "device": dev, "t": t, "want": want})
    for (name, rows, room, a, b, want) in DELTA:
        r, refs = enc(rows)
        w = ["wait", want[1]] if want[0] == "wait" else [want[0], want[1]]
        out["delta"].append({"name": name, "rows": r, "refs": refs, "room": room, "from": a, "to": b,
                             "wait": want[0] == "wait", "want": w})
    out["planned"] = []
    for (name, rows, room, heads, names, _, want) in planned():
        r, refs = enc(rows)
        wait = bool(want) and want[0] == "wait"
        out["planned"].append({"name": name, "rows": r, "refs": refs, "room": room, "heads": list(heads), "names": list(names), "wait": wait,
                               "want": ["wait", want[1]] if wait else [want[0], want[1]]})
    return out


if __name__ == "__main__":
    sys.exit(main())
