#!/usr/bin/env python3
"""
check_window_person.py: a finished members' decision survives the later removal of a voter's device (R3b of
PERSONS_AND_DEVICES.md; window.table_outcome over persons).

The rule. The END of a voter's key is read at the past of the row its voice is on: for an answer its own past, for the
opener's voice the opener's. The LINK from a device to its person is read from everything the reader holds, and no end is
read there; a base's members are folded over that link. A removal the row does not have in its past takes no voice from it.

    python3 -I check_window_person.py     the cases in every order, the planted breaks; exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_key_person as K  # noqa: E402
import window as WN  # noqa: E402

ST, SP = K.ST, K.SP
CK = ST.CK
A1B, A1C = K.P1B, K.P1C
G = ST.offer("g", "p1", ("p1", "p2", "p3"), "member", "@", "self", ("a1c", "S2", "S3"), cosigners=("p2", "p3"))
GH = ST.offer("gh", "p1", ("p1", "p2", "p3"), "holder", "@", "self", ("a1c", "S2", "S3"), cosigners=("p2", "p3"))
ROOT = [SP[1], SP[2], SP[3], A1B, A1C, G, GH]
D = WN.secs("moderation_fallback")


def halt(voters, opener="p3"):
    """A decision met at once, no landing: the halt's confirmation by a strict majority of the holders (halt_fuse)."""
    return [WN.opener("pz", opener, "halt_fuse", "gh", ("gh",))] + [WN.answer(i, k, "pz", "confirm") for i, k in voters]


def decision(opener="p2", voters=(("vp1", "p1", "for"), ("vp2", "p2", "for")), landed=True):
    p = WN.opener("pz", opener, "moderation_fallback", "g", ("g",))
    rows = [p] + [WN.answer(i, k, "pz", w) for i, k, w in voters]
    if landed:
        rows += [WN.receipt("r", opener, "pz", 0),
                 WN.landing("Ld", opener, "pz", "r", "fallback", D, tuple(i for i, _, _ in voters))]
    return rows


def room(opener="p2", rec="p2", land="p2", voters=(("vp1", "p1", "for"), ("vp2", "p2", "for")), opens=(), holds=(), lands=()):
    """The decision with each act by a signer of its own: the opener, the waiting row, the landing; `opens`, `holds`, `lands`
    name rows the act names too (a removal in its past)."""
    p = dict(WN.opener("pz", opener, "moderation_fallback", "g", ("g",) + tuple(opens)))
    r = WN.receipt("r", rec, "pz", 0)
    r = dict(r, names=tuple(r["names"]) + tuple(holds))
    L = WN.landing("Ld", land, "pz", "r", "fallback", D, tuple(i for i, _, _ in voters) + tuple(lands))
    return [p, r, L] + [WN.answer(i, k, "pz", w) for i, k, w in voters]


# A room of its own whose founding record seats p1's second device beside the three persons and has that device's own `agent` record in its past: a
# machine's place (KEY_KIND.md 5a), so there the device signs as itself and no act of it is p1's (5b). (At the founding, since the fixture is made
# with the lock read, and a room with no moderator admits nobody.)
R1B = ST.offer("r1b", "p1b", "p1b", "registered", "p1b", "self", identity=("agent",))
GA = ST.offer("ga", "p1", ("p1", "p2", "p3", "p1b"), "member", "@", "self", ("a1c", "S2", "S3", "r1b"), cosigners=("p2", "p3", "p1b"))
def seated(rows):
    """The same rows over that room."""
    return [R1B, GA] + [dict(r, obj="ga", head=("ga",), names=tuple("ga" if n == "g" else n for n in r["names"])) if r.get("head") == ("g",) else r
                        for r in rows]


X = decision()
E1 = K.evict("e", "S1", "p1", ("p1b", "p1c"), ("a1c",))                              # the first phone removed
E1B = K.evict("eb", "S1", "p1b", ("p1", "p1c"), ("a1c",))                             # the second phone removed
REV = CK.row("rvk", "revoke", "p1", ("S1",), key="p1", ra=5)                           # p1 revokes its own key
FB = "fallback"
NOT = "not fallback"      # the decision does not stand: contested or still open, whichever the table gives
# (name, rows, the outcome of the decision `pz`)
CASES = [
    ("members decide, p1 votes on the first phone", X, FB),
    ("the phone removed later, the decision in the removal's past", X + [dict(E1, names=tuple(E1["names"]) + ("Ld",))], FB),
    ("the phone removed beside, the removal not naming it", X + [E1], FB),
    ("the phone removed beside, the removal naming the decision as trusted", X + [dict(E1, tt=("Ld",))], FB),
    ("the second phone votes, and is removed later", decision(voters=(("vp1b", "p1b", "for"), ("vp2", "p2", "for")))
     + [dict(E1B, names=tuple(E1B["names"]) + ("Ld",))], FB),
    ("the second phone votes, and is removed beside", decision(voters=(("vp1b", "p1b", "for"), ("vp2", "p2", "for")))
     + [E1B], FB),
    ("the removal before the vote and named in it: the first phone has no voice, one voice of three",
     [E1] + decision(voters=(("vp1", "p1", "for"), ("vp2", "p2", "for"))) and
     [E1] + [dict(r, names=tuple(r["names"]) + ("e",)) if r["id"] == "vp1" else r for r in X], NOT),
    ("the opener's device removed later", decision(opener="p1", voters=(("vp1", "p1", "for"), ("vp2", "p2", "for")))
     + [dict(E1, names=tuple(E1["names"]) + ("Ld",))], FB),
    ("a device that revoked itself, the revocation after the vote", X + [dict(REV, names=("S1", "Ld"))], FB),
    ("a device that revoked itself before its vote: no voice",
     [REV] + [dict(r, names=tuple(r["names"]) + ("rvk",)) if r["id"] == "vp1" else r for r in X], NOT),
    ("two devices of one person answer the same: one voice, two of three",
     decision(voters=(("vp1", "p1", "for"), ("vp1b", "p1b", "for"), ("vp2", "p2", "for"))), FB),
    ("two devices of one person answer differently: no voice from them, one of three",
     decision(voters=(("vp1", "p1", "for"), ("vp1b", "p1b", "against"), ("vp2", "p2", "for"))), NOT),
    ("met at once, no landing: two of three confirm, the first phone among them", halt((("c1", "p1"), ("c2", "p2"))), "confirmed"),
    ("met at once, no landing, the first phone removed later and the removal naming its answer",
     halt((("c1", "p1"), ("c2", "p2"))) + [dict(E1, names=tuple(E1["names"]) + ("c1", "c2"))], "confirmed"),
    ("met at once, no landing, the first phone removed beside", halt((("c1", "p1"), ("c2", "p2"))) + [E1], "confirmed"),
    ("met at once, no landing, the answer after the removal that names the phone: no voice from it",
     [E1] + halt((("c1", "p1"), ("c3", "p3"))) and
     [dict(E1, names=tuple(E1["names"]))] + [WN.opener("pz", "p2", "halt_fuse", "gh", ("gh", "e")), dict(WN.answer("c1", "p1", "pz", "confirm"), names=("e",))], NOT),
    # in a ROOM any live device of a seated person opens, holds and lands (the link from what is held, the end at the row's past)
    ("the second device opens", room(opener="p1b"), FB),
    ("the second device holds the waiting row and lands", room(rec="p1b", land="p1b"), FB),
    ("the second device opens, and it has an agent's place in the room: no member opens, nothing", seated(room(opener="p1b")), NOT),
    ("the second device, in an agent's place, holds the waiting row and lands: no member concludes, nothing", seated(room(rec="p1b", land="p1b")), NOT),
    ("and p1 opens, holds and lands under the first key beside that seat", seated(room(opener="p1", rec="p1", land="p1")), FB),
    ("the second device lands the first device's hold: the same key signs both, or nothing", room(rec="p1", land="p1b"), NOT),
    ("the waiting row by one device and the landing by another of one person: nothing", room(rec="p1b", land="p1c"), NOT),
    ("a removed device opens, the removal beside", room(opener="p1b") + [E1B], FB),
    ("a removed device opens, the removal in the opener's past", room(opener="p1b", opens=("eb",)) + [E1B], NOT),
    ("a removed device holds the waiting row, the removal beside", room(rec="p1b", land="p1b") + [E1B], FB),
    ("a removed device holds, the removal in the waiting row's past", room(rec="p1b", land="p1b", holds=("eb",)) + [E1B], NOT),
    ("a removed device lands, the removal beside", room(rec="p1b", land="p1b") + [E1B], FB),
    ("a removed device lands, the removal in the landing's past", room(rec="p1b", land="p1b", lands=("eb",)) + [E1B], NOT),
]
# a one-day removal whose request is a plain opening (kind open, with a target), landed by a device of the same person
def lone_open(names=()):
    op = dict(WN.opener("opx", "p1c", "self_roster_evict", "S1", ("a1c",), target="p1b"), names=("S1",) + tuple(names))
    return [op, WN.receipt("rx", "p1c", "opx", 0), WN.landing("LX", "p1c", "opx", "rx", "landed", EW, ())]


EW = WN.secs("self_roster_evict")
V1B = (("vp1b", "p1b", "for"), ("vp2", "p2", "for"))
VOTED_AFTER = [WN.answer("vp1b", "p1b", "pz", "for", ("pz", "LX")), WN.answer("vp2", "p2", "pz", "for")]
H = lambda rows, ans: [r for r in rows if r["kind"] != "answer"] + ans
def stamped(rows, i, at):
    return [dict(r, at=at) if r["id"] == i else r for r in rows]
RV2 = CK.row("rvk2", "revoke", "p2", ("gh",), key="p2", ra=5)
RV3 = CK.row("rvk3", "revoke", "p3", ("gh",), key="p3", ra=5)
RVN = CK.row("rvkn", "revoke", "p1", ("S1",), key="p1", ra=None)
NC = "!confirmed"
def vote_rows(extra_names=(), at=3):
    r = room(voters=(("vp1", "p1", "for"), ("vp2", "p2", "for")))
    return [dict(x, names=tuple(x["names"]) + tuple(extra_names), at=at) if x["id"] == "vp1" else x for x in r]
CASES += [
    ("a one-day removal (a plain opening) landed later, naming the decision: the vote counts",
     room(voters=V1B) + lone_open(("Ld",)), FB),
    ("a one-day removal (a plain opening) in the vote's past: no voice", room(voters=V1B, opens=("LX",)) + lone_open(), NOT),
    ("the key revokes itself later with a stated moment, not in the vote's past: the vote counts", vote_rows() + [REV], FB),
    ("the revocation with a stated moment in the vote's past, the vote before it (D12): the vote counts",
     vote_rows(("rvk",), at=3) + [REV], FB),
    ("the revocation with a stated moment in the vote's past, the vote after it: no voice",
     vote_rows(("rvk",), at=7) + [REV], NOT),
    ("the revocation stating a moment, in the vote's past, the vote stating no instant: void", vote_rows(("rvk",), at=None) + [REV], NOT),
    ("the revocation stating no moment, in the vote's past: void", vote_rows(("rvkn",)) + [RVN], NOT),
    ("the revocation stating no moment, later and beside: not in the vote's past, the vote counts (R3b before D12)", vote_rows() + [RVN], FB),
    ("the revocation stating a moment, beside, the vote after the moment: not in the past, the vote counts", vote_rows(at=7) + [REV], FB),
    ("base size: two holders revoke later, beside: still three holders, one confirm is not a majority",
     halt((("c1", "p1"),)) + [RV2, RV3], NC),
    ("base size: two holders revoke later, two confirm: confirmed", halt((("c1", "p1"), ("c2", "p2"))) + [RV3], "confirmed"),
]
SEEDS = range(8)


def outcome(rows, order):
    q = ROOT + rows
    if order == 1:
        q = q[::-1]
    elif order > 1:
        q = random.Random(order).sample(q, len(q))
    return str(WN.outcome(K.landed_state(q), "pz", "recount"))


def check(mut=()):
    problems = []
    ST.MUT.clear(); ST.MUT.update(m for m in mut if not m.startswith("window_"))
    WN.MUT.clear(); WN.MUT.update(m for m in mut if m.startswith("window_"))
    try:
        for name, rows, want in CASES:
            got = {outcome(rows, i) for i in SEEDS}
            neg = want == NOT or want.startswith("!")
            val = FB if want == NOT else want.lstrip("!")
            if (neg and (val in got or len(got) > 1)) or (not neg and got != {want}):
                problems.append("%s: got %s, want %s" % (name, sorted(got), want))
    finally:
        ST.MUT.clear(); WN.MUT.clear()
    return problems


# p1 takes one phone off their list and adds another after that: the new one is heard on a row that names nothing of the list ("A device added today can therefore
# sign a row written yesterday", CC 2.6.1.7). The list's next change is built on the removal of the other key, so a reading of the new one's place keeps that removal
NEW = K.add("a1d", "S1", "p1d", ("p1", "p1c"), ("eb",))
NEW2 = K.evict("ed", "S1", "p1d", ("p1", "p1c"), ("a1d",))
DV = (("vp1d", "p1d", "for"), ("vp2", "p2", "for"))
DEC = room(voters=DV, lands=("a1d",))                 # (the landing knows the list; the vote does not)
CASES += [
    ("the phone that replaced a removed one votes, and its row names nothing of the list: p1's voice", [E1B, NEW] + DEC, FB),
    ("the same, and that phone is removed beside the vote", [E1B, NEW, NEW2] + DEC, FB),
    ("the same, and the vote knows of the removal: no voice", [E1B, NEW, NEW2] + [dict(r, names=tuple(r["names"]) + ("ed",)) if r["id"] == "vp1d" else r for r in DEC], NOT),
]
PLANTS = ("list_ends_all_left_out", "seated_agent_speaks", "link_ends_all_read", "link_end_concurrent_read", "window_room_by_key", "link_revocation_moment_unread", "link_revocation_outside_past")


def main():
    bad = check()
    caught = 0
    for m in PLANTS:
        if check((m,)):
            caught += 1
        else:
            bad.append("planted break %s is not caught" % m)
    for b in bad:
        print(b)
    print("RESULT: %s: %d cases in %d orders, %d of %d planted breaks caught" % (
        "ok" if not bad else "%d problems" % len(bad), len(CASES), len(SEEDS), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
