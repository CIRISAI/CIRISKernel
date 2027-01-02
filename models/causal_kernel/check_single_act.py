#!/usr/bin/env python3
"""
check_single_act.py: a count that one person's key alone met is read as a single act, and an end of that key that does not reach it leaves it without
authority (CC 2.6.1.7, "An eviction ends authority and not authorship"; PERSONS_AND_DEVICES.md R3d; the Constitution session's answers of 2027-01-01 on
issue #226). The rule, as seat.py reads it: single_acts_void (the rows), single_kind (which counts), count_person_keys (whose keys), single_count_keeps (the one
reading that asks the existing author_person_at, and through it what an eviction reaches), kept_by_reader (answer 3). Seats.single and Seats.stale hold the answer.

The world: P has three devices p1 (the first), p1b and p1c (S1, a1b, a1c); a removal of p1 by the other two (e1a) is the end. P founds a room g alone (lone founder
of a community, or a family of one) and the room's rows are signed by p1. A removal that "names nothing" has none of the room's rows in its past and
none in `trusted_through`. Q, R and T are keys of no list.

The single reading is read by the entry points alone (Seats(S), Seats(S, own=..): `roster`), as the crate reads it, and every case answers alike with it read in every Seats (`seat.SINGLE_GATE`).

Each case is a hand-written answer, read in the order given, in reverse and in seeded orders of arrival: one answer each.

    python3 -I check_single_act.py      exit 1 on any difference
"""
import contextlib
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test the count on a roster; the lock has its own checks
import window as WN  # noqa: E402
import check_acts_by_person as AP  # noqa: E402
import check_room_keys as CR  # noqa: E402
import check_family_lone_admit as FL  # noqa: E402
import check_charter as CC  # noqa: E402
import key_end as KE  # noqa: E402

CK = ST.CK
T, F = True, False
RULE = lambda r, P, past: WN.rule(r, P, past)
LN = ("a1c",)                                  # every row of the room names P's list, so that its devices are P's in its past

# ---- P's list, and the end -------------------------------------------------------------------------------------------------------------------
LIST = [AP.SP[1], AP.P1B, AP.P1C]              # p1, then p1b (added by p1 alone), p1c (added by p1 and p1b)
EV = AP.EVA                                    # P's first device p1 comes off the list, by p1b and p1c; it names the list and nothing of the room
P1D = AP.add("a1d", "S1", "p1d", ("p1", "p1b", "p1c"), ("a1c",))
EVB = AP.evict("e1", "S1", "p1", ("p1b", "p1c", "p1d"), ("a1d",))
EVC = dict(AP.evict("e2", "S1", "p1b", ("p1c", "p1d"), ("e1",)), names=("e1",))


def reach(ev, past=(), tt=()):
    """The removal `ev`, with `past` in its own past and `tt` in its `trusted_through`."""
    return dict(ev, names=tuple(ev["names"]) + tuple(past), tt=tuple(tt)) if tt else dict(ev, names=tuple(ev["names"]) + tuple(past))


# ---- the room ----------------------------------------------------------------------------------------------------------------------------------
G = ST.found("g", "p1", ("p1",), {}, names=LN)                            # P founds a community alone: every duty
G2 = ST.found("g", "p1", ("p1", "q"), {"moderate": ("p1",)}, cosigners=("q",), names=LN)     # P and Q found it; P alone holds moderate
G2B = ST.found("g", "p1", ("p1", "q"), {"moderate": ("p1", "q")}, cosigners=("q",), names=LN)     # P and Q found it, each holds moderate


def admit(i, who, signers, heads):
    r = CR.admit(i, who, signers, heads)
    return dict(r, names=tuple(r["names"]) + LN)


AQ = admit("aq", "q", ("p1",), ("g",))                   # P lets Q in, alone
AR = admit("ar", "r", ("p1", "q"), ("aq",))              # P and Q let R in
AT = admit("at", "t", ("p1",), ("g",))                   # P lets T in, alone, beside AQ
AQ2 = admit("aq2", "q", ("p1", "p1b"), ("g",))           # the same admission of Q, signed by two of P's devices
AQB = admit("aqb", "q", ("p1b",), ("g",))                # a new row: P's other device lets Q in, alone
AQ3 = admit("aq3", "q", ("p1", "p1b"), ("g",))
AR2 = admit("ar2", "r", ("p1", "q"), ("g",))              # founders P and Q let R in together
ACK = CK.row("ak", "ack", "q", ("aq",), room="g", head=("aq",))   # Q's acknowledgement of the admission of Q
ACK_AFTER = CK.row("ak2", "ack", "q", ("aq", "e1a"), room="g", head=("aq",))   # the same, with the removal in its past
CD = ST.offer("cd", "p1", "q", "moderate", "g", "group", ("g", "a1c"), head=("g",), cosigners=("q",), counted="duty", policy="duty_confer")   # P confers moderate on Q, alone

# a family of one: P is its only member and founder
FG = ST.found("g", "p1", ("p1",), {"founder": ("p1",)}, group_kind="family", family_key_id="FK", consensus_protocol="majority", names=LN)
FDIS = ST.offer("d", "p1", (), "record", "g", "group", ("g", "a1c"), head=("g",), dissolved_at=100, counted="member", cosigners=("p1",))     # P ends the room, alone
FREC = ST.offer("rc", "p1", (), "record", "g", "group", ("g", "a1c"), head=("g",), counted="member", cosigners=("p1",))                        # P changes the room's policy, alone


def fam_lone(founders):
    """P and Q are the family's members; P proposes R, R accepts, P holds and lands after the window, with no other yes."""
    f = ST.found("g", "p1", ("p1", "q"), {"founder": founders}, cosigners=("q",), group_kind="family", family_key_id="FK", consensus_protocol="majority", names=LN)
    return [f, FL.P("p", "p1", "r", names=LN), FL.AC("ac", "r", "p"), FL.H("h", "p1", "p", 0), FL.L("l", "p1", "p", "h", "landed", FL.W, names=("ac",) + LN)]


# a family under founder_only: P, its one founder, removes Q alone
FO = ST.found("g", "p1", ("p1", "q", "r"), {"founder": ("p1",)}, cosigners=("q", "r"), group_kind="family", family_key_id="FK", consensus_protocol="founder_only", names=LN)
FREM = ST.unseat("rm", "p1", "q", "member", "g", "group", ("g", "a1c"), head=("g",), policy=None, counted="founder")

# an affiliation with one officer, A, whose person has three devices; A appoints C an officer, the official O countersigning
SA = ST.offer("SA", "A", ("A",), "self", "@", "self")
LA = [SA, AP.add("aA2", "SA", "A2", ("A",), ("SA",)), AP.add("aA3", "SA", "A3", ("A", "A2"), ("aA2",))]
EA = AP.evict("eA", "SA", "A", ("A2", "A3"), ("aA3",))
nm = lambda r: dict(r, names=tuple(r["names"]) + ("aA3",))
AFF = [CC.OB, nm(CC.A1O), nm(CC.A1OB), nm(CC.AOCO)]

S = lambda k, sc, want, obj="g": ("seat", k, sc, obj, want)
V = lambda i, want: ("void", i, want)

def chain(n):
    """P changes the room's policy alone, then again on top of that, n times (a family of one, FG): each names the one before as its head, a single voice on each."""
    return [ST.offer("r%d" % i, "p1", (), "record", "g", "group", ("g", "a1c") if i == 1 else ("r%d" % (i - 1), "a1c"), head=("g",) if i == 1 else ("r%d" % (i - 1),),
                     counted="member", cosigners=("p1",)) for i in range(1, n + 1)]


CHAIN = chain(30)

# (name, rows, asks, the reader's key)
CASES = [
    # answer 0: the founding record is no such count
    ("P founds a room alone and P's first phone comes off P's list, the removal naming nothing of the room: the founding record stands, P keeps the seat and every duty",
     LIST + [G, EV], [S("p1", "member", T), S("p1", "moderate", T), V("g", F)], None),
    ("the same where two founded it, and P alone holds moderate", LIST + [G2, EV], [S("p1", "member", T), S("q", "member", T), S("p1", "moderate", T)], None),
    # the scenes
    ("scene 1: P founds alone, lets Q in alone, P and Q let R in, then the first phone comes off and the removal names nothing: P alone",
     LIST + [G, AQ, AR, EV], [S("p1", "member", T), S("q", "member", F), S("r", "member", F), V("aq", T), V("ar", T)], None),
    ("scene 2: the removal names the admission in `trusted_through`: P, Q, R",
     LIST + [G, AQ, AR, reach(EV, tt=("aq",))], [S("p1", "member", T), S("q", "member", T), S("r", "member", T), V("aq", F)], None),
    ("scene 2: it names a later row in `trusted_through`, and the later row's past holds the admission: P, Q, R",
     LIST + [G, AQ, AR, reach(EV, tt=("ar",))], [S("q", "member", T), S("r", "member", T)], None),
    ("scene 2: it has the admission in its own past: P, Q, R", LIST + [G, AQ, AR, reach(EV, past=("aq",))], [S("q", "member", T), S("r", "member", T)], None),
    ("scene 2: it has a later row in its own past: P, Q, R", LIST + [G, AQ, AR, reach(EV, past=("ar",))], [S("q", "member", T), S("r", "member", T)], None),
    ("scene 3: another phone of P signed the same admission row, and the removal names nothing: P, Q, R",
     LIST + [G, AQ2, admit("ar", "r", ("p1", "q"), ("aq2",)), EV], [S("p1", "member", T), S("q", "member", T), S("r", "member", T), V("aq2", F)], None),
    ("scene 4: a reader that had acknowledged the admission before the removal: P, Q, R, and a reader that had not reads scene 1",
     LIST + [G, AQ, AR, EV, ACK], [S("q", "member", T), S("r", "member", T)], "q"),
    ("scene 4: a reader that holds the acknowledgement and is no reader of its own (a reader that has no row of its own keeps nothing): P alone",
     LIST + [G, AQ, AR, EV, ACK], [S("q", "member", F), S("r", "member", F)], None),
    ("scene 4: a reader whose acknowledgement has the removal in its past keeps nothing: P alone",
     LIST + [G, AQ, AR, EV, ACK_AFTER], [S("q", "member", F), S("r", "member", F)], "q"),
    ("scene 5: the removal names the right admission, while the removed phone let T in beside it: P, Q, R, never T",
     LIST + [G, AQ, AR, AT, reach(EV, tt=("aq",))], [S("p1", "member", T), S("q", "member", T), S("r", "member", T), S("t", "member", F), V("at", T)], None),
    ("scene 6: two founders let R in together, and the phone comes off: P, Q, R (a count of two persons is no single act)",
     LIST + [G2B, AR2, EV], [S("p1", "member", T), S("q", "member", T), S("r", "member", T), V("ar2", F)], None),
    # answer 1: a count met by one person's key alone; the second live key of theirs on the row holds it
    ("both of P's devices signed the admission, and both came off the list, the removals naming nothing: no authority (no key of P keeps it)",
     LIST + [P1D, G, AQ2, EVB, EVC], [S("q", "member", F), V("aq2", T)], None),
    ("both signed it, one came off: the other keeps it", LIST + [P1D, G, AQ2, EVB], [S("q", "member", T), V("aq2", F)], None),
    # answer 2: what is built on it counts while it counts, and only the same row signed again brings it back
    ("scene 1 and P's other phone lets Q in again by a new row: Q is in by that row, and R, built on the first admission, is not",
     LIST + [G, AQ, AR, AQB, EV], [S("q", "member", T), S("r", "member", F), V("aq", T), V("ar", T), V("aqb", F)], None),
    ("scene 1 read after the same admission row is signed by the other phone too (scene 3): Q and R are in", LIST + [G, AQ2, admit("ar", "r", ("p1", "q"), ("aq2",)), EV],
     [S("q", "member", T), S("r", "member", T)], None),
    # answer 4: the other counts
    ("a lone moderator confers moderate on Q alone, and P's first phone comes off: Q holds no duty, P keeps its own",
     LIST + [G2, CD, EV], [S("q", "moderate", F), S("p1", "moderate", T), V("cd", T)], None),
    ("the removal names the conferral: Q holds moderate", LIST + [G2, CD, reach(EV, tt=("cd",))], [S("q", "moderate", T), V("cd", F)], None),
    ("P alone in a family ends it, and the phone comes off: the family stays (P is a member)", LIST + [FG, FDIS, EV], [S("p1", "member", T), V("d", T)], None),
    ("the removal names the end: the family is ended", LIST + [FG, FDIS, reach(EV, tt=("d",))], [S("p1", "member", F), V("d", F)], None),
    ("P alone in a family changes the room's policy, and the phone comes off: the change has no authority", LIST + [FG, FREC, EV], [V("rc", T)], None),
    ("the removal names the change: it counts", LIST + [FG, FREC, reach(EV, tt=("rc",))], [V("rc", F)], None),
    ("the one officer of an affiliation appoints an officer, the official countersigning, and the officer's first device comes off: no appointment",
     LA + AFF + [EA], [S("C", "member", F, "a1"), V("aoc", T)], None),
    ("the removal names the appointment: C is an officer", LA + AFF + [reach(EA, tt=("aoc",))], [S("C", "member", T, "a1"), V("aoc", F)], None),
    ("P, the one founder of a family, removes Q alone, and P's first phone comes off: Q is not removed", LIST + [FO, FREM, EV], [S("q", "member", T), S("p1", "member", T), V("rm", T)], None),
    ("the removal names Q's removal: Q is out", LIST + [FO, FREM, reach(EV, tt=("rm",))], [S("q", "member", F), V("rm", F)], None),
    # a family's lone admission that landed after its window, with no other yes
    ("scene 7: two founders, P lands R's admission after the day with no other yes, the removal names nothing: P, Q",
     LIST + fam_lone(("p1", "q")) + [EV], [S("p1", "member", T), S("q", "member", T), S("r", "member", F), V("l", T)], None),
    ("the removal has the landing in its past: P, Q, R", LIST + fam_lone(("p1", "q")) + [reach(EV, past=("l",))], [S("r", "member", T), V("l", F)], None),
    ("the removal names the landing: P, Q, R", LIST + fam_lone(("p1", "q")) + [reach(EV, tt=("l",))], [S("r", "member", T)], None),
    # a key's own revocation is an end too (the model's key_end.revocations; the crate reads it from the row's own facts)
    ("P's first phone alone lets Q in, then revokes itself with nothing of the room in the revocation's past: no authority",
     LIST + [G, AQ, AR, KE.revoke("rv", "p1", None, ("a1c",))], [S("p1", "member", T), S("q", "member", F), S("r", "member", F), V("aq", T)], None),
    ("the revocation has the admission in its past: Q and R are in", LIST + [G, AQ, AR, KE.revoke("rv", "p1", None, ("a1c", "ar"))], [S("q", "member", T), S("r", "member", T), V("aq", F)], None),
    ("the revocation names the admission in `trusted_through`: Q is in", LIST + [G, AQ, AR, dict(KE.revoke("rv", "p1", None, ("a1c",)), tt=("aq",))], [S("q", "member", T), V("aq", F)], None),
    ("another phone of P signed the admission too, and the first revokes itself: Q is in", LIST + [G, AQ2, KE.revoke("rv", "p1", None, ("a1c",))], [S("q", "member", T), V("aq2", F)], None),
    ("a rotation of P's first phone is no end of its voice here (as the model reads it): Q is in",
     LIST + [G, AQ, KE.rec("rot", "p9", 0, 1000, ("a1c",), typ="person", succ_of="p1")], [S("q", "member", T), V("aq", F)], None),
    # a long chain: thirty changes of a room's policy one on another (each names the one before as its head), P's phone alone on each
    ("thirty policy changes one on another, P's phone alone on each, the removal names nothing: none has authority",
     LIST + [FG] + CHAIN + [EV], [V("r1", T), V("r15", T), V("r30", T)], None),
    ("the removal names the last of them: every one counts", LIST + [FG] + CHAIN + [reach(EV, tt=("r30",))], [V("r1", F), V("r15", F), V("r30", F)], None),
    ("the removal names the middle one: the ones up to it count, the ones built on it after it do too (its own past holds the ones before; the ones after are built on it)",
     LIST + [FG] + CHAIN + [reach(EV, tt=("r15",))], [V("r1", F), V("r15", F), V("r16", T), V("r30", T)], None),
    # on a person's own list nothing changes: each key is a voice there
    ("P's first device added the second alone, and is removed by the others: the second is on the list", LIST + [EV], [S("p1b", "self", T, "S1"), S("p1c", "self", T, "S1"), S("p1", "self", F, "S1")], None),
]


@contextlib.contextmanager
def planted(plant):
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    try: yield
    finally:
        ST.MUT.clear(); ST.MUT |= saved


def answers(rows, asks, own=None, plant=None, arrive=False):
    with planted(plant):
        S_ = CK.arrive(list(rows), RULE) if arrive else CK.concluded(CK.kept(list(rows)), RULE)
        Q = ST.Seats(ST.reader_state(S_, own) if own else S_, own=own)
        return [(Q.stands(a[1], a[2], a[3]) if a[0] == "seat" else a[1] in Q.stale) for a in asks]


def orders(rows):
    tail = rows[1:]
    rnd = random.Random(len(tail))
    out = [tail, tail[::-1]]
    for _ in range(4):
        p = list(tail); rnd.shuffle(p); out.append(p)
    return out


PLANTS = ["single_act_unread", "single_founding_read", "single_by_key", "single_first_signer", "single_every_key", "single_live_unread",
          "single_built_unread", "single_reader_unread", "single_reader_after_end", "single_admission_unread", "single_duty_unread", "single_dissolve_unread",
          "single_record_unread", "single_officer_unread", "single_landing_unread", "single_removal_unread"]


def main():
    problems, n_orders = [], 0
    for name, rows, asks, own in CASES:
        want = [a[-1] if a[0] == "seat" else a[2] for a in asks]
        got = answers(rows, asks, own)
        if got != want: problems.append("%s: got %s, expected %s" % (name, got, want))
        # the single reading is read by the entry points alone (as the crate reads it, Seats::new and Seats::for_reader): an inner reading, a Seats built inside another reading
        # (roster=False), reads none, and the answers are alike with it read in every Seats (ST.SINGLE_GATE)
        ST.SINGLE_GATE[0] = False
        try: everywhere = answers(rows, asks, own)
        finally: ST.SINGLE_GATE[0] = True
        if everywhere != got: problems.append("%s: read in every Seats the answers are %s, at the entry points alone %s" % (name, everywhere, got))
        for p in orders(rows):
            n_orders += 1
            if answers([rows[0]] + list(p), asks, own, arrive=True) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in p])); break
    caught = 0
    for plant in PLANTS:
        hit = [name for name, rows, asks, own in CASES if answers(rows, asks, own, plant) != [a[-1] if a[0] == "seat" else a[2] for a in asks]]
        caught += bool(hit)
        print("  plant %-26s %s" % (plant, "caught by %d cases, first: %s" % (len(hit), hit[0][:70]) if hit else "NOT CAUGHT"))
        if not hit: problems.append("plant %s not caught" % plant)
    for p in problems: print(p)
    print("RESULT: %s: %d cases, %d orders, %d of %d planted breaks caught" % ("ok" if not problems else "%d problems" % len(problems), len(CASES), n_orders, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
