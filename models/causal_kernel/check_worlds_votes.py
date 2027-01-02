#!/usr/bin/env python3
"""check_worlds_votes.py: every small world of one decision of a room, and the sentences that must hold in each (a reading of a window, window.py).

Part 3 of "When the scenes are enough" (ROADMAP.md), the second reading after check_worlds.py's "who a key is in a room". Rules: PERSONS_AND_DEVICES.md
R3b, R4, R5, R6 and KEY_IN_ROOM.md 2b. The cases of check_window_person.py are written by hand; here nobody chooses the worlds.

THE ROOM. g has three persons p1, p2, p3 (the room of check_window_person.py). p1 has a list with a second device, p1b. p2 opened one decision, `pz`, a
members' decision of the kind `moderation_fallback` (the members' ballot, no moderator). Each answer is a ballot, `for` or `against`.

THE EVENTS, each one row (the landing is two: its receipt and its landing):
    y1    p1 answers for                 y2    p2 answers for                y3    p3 answers for
    y1b   p1b (p1's device) answers for  n1b   p1b answers against            rm    p1's list removes p1b
    w1    p1 withdraws its answer y1     land  the receipt and the landing of the decision, saying `fallback`, naming the answers in its past as its voices

A WORLD is a set of at most N events together with every way their pasts can stand to each other, as check_worlds.py builds them (its `posets`): each
row's past is a choice of earlier rows, closed downwards, each world kept once. A row names its past, and nothing else. A withdrawal names the answer it
withdraws (a world without that answer in the past of the withdrawal is left out, and counted). Each world is read in several orders of arrival of its rows.

THE SENTENCES, each a comparison of two readings and never a table of answers ("without" is the same world with the event taken out, and what names it
taken out with it):
    1  one person, one voice: a second device of a person that says what the first says adds nothing (y1b beside y1, neither withdrawn): the world with and
       without y1b gives the same outcome
    2  two devices that disagree are no voice (R5): y1 and n1b together read as neither (no w1)
    3  an answer given before a device's removal stands (R3b): an answer of p1b that has no removal in its past, with and without the removal (rm), reads alike
       (where the landing has not the removal in its past; where it has, it is sentence 9)
    9  the same as 3 where the landing has the removal in its past and the answer does not: the answer is read at its own past, so it stands
    4  an answer given after the removal of that device, with the removal in its past, is no voice (R3b): with and without it reads alike
    5  a finished decision is not taken back by a later row: a row that has the landing in its past changes no outcome, with and without it. The rule names
       one withdrawal that takes a landing into account, a ballot's withdrawal concurrent with the landing (window.py: it is recounted with it). That is a row
       BESIDE the landing, so a later row of any kind is no exception
    6  the order of arrival: the outcome of the rows read in the order of the world, reversed, and in three shuffles is one
    7  the three readings of a decision (void, contest, recount) give one answer of the whole where no row is beside the landing (a landing is the last word)
       [asked only where the world has a landing and every other row has it in its past]
    8  a withdrawn answer is as if it were never given (R6): an answer of p1 and its withdrawal, the withdrawal not after the landing, taken out together,
       give the same answer to whether the decision stands (`fallback` or not: with the landing in the
       world the word for not standing is `contested` with the answer in it and `open` without it, a difference of word and no difference of the decision)

    python3 -I -B check_worlds_votes.py [N] [--part=k/m] [--no-plants] [--plant=a,b]      exit 1 on any sentence that fails. A planted break that no world catches is printed and is no failure of the file: its
sentences are about what must not change, and a break that only changes an answer is seen by the hand-written table of the reading
"""
import itertools
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_key_person as K  # noqa: E402
import check_window_person as CW  # noqa: E402
import check_worlds as W  # noqa: E402
import window as WN  # noqa: E402
ST = K.ST
CK = ST.CK

N_DEFAULT = 3
EVENTS = ("y1", "y2", "y3", "y1b", "n1b", "rm", "w1", "land")
NEEDS = {"w1": "y1"}            # a withdrawal names the answer it withdraws
ANSWERS = {"y1": ("p1", "for"), "y2": ("p2", "for"), "y3": ("p3", "for"), "y1b": ("p1b", "for"), "n1b": ("p1b", "against")}
ORDERS = 5


def worlds(n):
    got, left = [], 0
    for size in range(n + 1):
        for ev in itertools.combinations(EVENTS, size):
            for po in sorted(W.posets(ev)):
                d = dict(po)
                if all(NEEDS[e] in d[e] for e in d if e in NEEDS): got.append(po)
                else: left += 1
    return got, left


def ids(e):
    """The ids of the rows of event `e` that a row names: the removal is the row `eb` of check_window_person (it was named `rm`, an id no row has, so a row that had the
    removal in its past named a row nobody held and waited: sentences 3, 4 and 9 then read worlds whose rows did not conclude)."""
    return ("r", "Ld") if e == "land" else ("eb",) if e == "rm" else (e,)


def rows_of(po):
    """The rows of a world: the room's rows, the opener, and each event's row or rows, each naming its past."""
    d = dict(po); out = []
    for e, past in po:
        pn = tuple(i for x in past for i in ids(x))
        if e in ANSWERS:
            k, w = ANSWERS[e]; out.append(WN.answer(e, k, "pz", w, names=pn))
        elif e == "rm":
            out.append(dict(CW.E1B, names=tuple(CW.E1B["names"]) + pn))
        elif e == "w1":
            out.append(ST.withdraw("w1", "p1", "y1", names=pn))
        elif e == "land":
            voters = tuple(x for x in past if x in ANSWERS)
            out += [dict(WN.receipt("r", "p2", "pz", 0), names=("pz",) + pn), WN.landing("Ld", "p2", "pz", "r", "fallback", CW.D, voters + pn)]
    return [CW.ROOT[0]] * 0 + CW.ROOT + [WN.opener("pz", "p2", "moderation_fallback", "g", ("g",))] + out


def outcome(rows, order):
    q = list(rows)
    if order == 1: q = q[::-1]
    elif order > 1: q = random.Random(order).sample(q, len(q))
    ST.forget_memos()
    return str(WN.outcome(K.landed_state(q), "pz", "recount"))


def readings(po):
    """(the outcome in the world's own order, the set of outcomes over the orders)."""
    rows = rows_of(po); got = [outcome(rows, i) for i in range(ORDERS)]
    return got[0], set(got)


def past_of(po, e):
    return set(dict(po)[e])


def named_by_other(po, e, skip=()):
    """Whether a row other than the landing has e in its past (the landing names its voters and is rebuilt without e, so it is no obstacle to a comparison)."""
    return any(e in p for x, p in po if x not in (e, "land") + tuple(skip))


def like_for_like(po, e, other):
    """The landing names its voters and is rebuilt without e. The comparison without e is the same act of the room only where the landing does not
    name e and leave out `other`, the answer of the same person that e joins or meets."""
    if "land" not in dict(po): return True
    past = past_of(po, "land")
    return e not in past or other in past


def without(po, e):
    """The world with e taken out, and what has e in its past taken out with it only where e's own row is named as a thing (a landing's voters are rebuilt)."""
    return W.restrict(po, [x for x, _ in po if x != e])


def describe(po):
    return "; ".join("%s after %s" % (e, "+".join(p) or "-") for e, p in po) or "(no event)"


STATS = {"asked": 0}


def sentences(po):
    """Every failed sentence of a world: (number, why)."""
    bad = []
    own, orders = readings(po)
    ev = {e for e, _ in po}
    if len(orders) > 1: bad.append((6, "the outcome depends on the order of arrival: %s" % sorted(orders)))
    cache = {}

    def read(q):
        if q not in cache: cache[q] = readings(q)[0]
        return cache[q]

    if "y1b" in ev and "y1" in ev and "w1" not in ev and not named_by_other(po, "y1b") and like_for_like(po, "y1b", "y1"):
        STATS["asked"] += 1
        a = read(without(po, "y1b"))
        if a != own: bad.append((1, "y1b beside y1 changes the outcome: %s with, %s without" % (own, a)))
    if "y1" in ev and "n1b" in ev and "w1" not in ev and not named_by_other(po, "y1") and not named_by_other(po, "n1b") \
            and like_for_like(po, "y1", "n1b") and like_for_like(po, "n1b", "y1"):
        STATS["asked"] += 1
        a = read(without(without(po, "y1"), "n1b"))
        if a != own: bad.append((2, "y1 and n1b disagree and change the outcome: %s with, %s without both" % (own, a)))
    if "rm" in ev and not named_by_other(po, "rm"):
        for b in ("y1b", "n1b"):
            if b in ev and "rm" not in past_of(po, b) and not named_by_other(po, b):
                inland = "land" in ev and "rm" in past_of(po, "land")
                STATS["asked"] += 1
                a = read(without(po, "rm"))
                if a != own: bad.append((9 if inland else 3, "the removal of p1b%s changes the outcome of an answer given before it, that does not know of it (%s): %s with, %s without" % (
                    ", which the landing has in its past," if inland else "", b, own, a)))
    for b in ("y1b", "n1b"):
        if b in ev and "rm" in past_of(po, b) and not named_by_other(po, b):
            STATS["asked"] += 1
            a = read(without(po, b))
            if a != own: bad.append((4, "an answer of p1b after its removal (%s) changes the outcome: %s with, %s without" % (b, own, a)))
    if "land" in ev:
        for e in ev - {"land"}:
            if "land" in past_of(po, e) and not any(e in p for _, p in po):
                STATS["asked"] += 1
                a = read(without(po, e))
                if a != own: bad.append((5, "%s, a row with the landing in its past, changes the outcome: %s with, %s without" % (e, own, a)))
        if all("land" in past_of(po, e) for e in ev - {"land"}):
            STATS["asked"] += 1
            S = K.landed_state(rows_of(po))
            three = {h: str(WN.outcome(S, "pz", h)) for h in WN.RULES}
            if len(set(three.values())) > 1: bad.append((7, "the three readings of a decision that nothing is beside disagree: %s" % three))
    if "w1" in ev and "land" not in past_of(po, "w1") and not named_by_other(po, "w1") and not named_by_other(po, "y1", ("w1",)):
        STATS["asked"] += 1
        a = read(without(without(po, "w1"), "y1"))
        if (a == "fallback") != (own == "fallback"): bad.append((8, "an answer and its withdrawal, the withdrawal not after the landing, change whether the decision stands: %s with both, %s without both" % (own, a)))
    return bad


def run(n, part=None, baseline=None):
    ws, left = worlds(n); found, seen = {}, set(); count = 0
    k, m = part or (0, 1)
    for i, po in enumerate(ws):
        if i % m != k: continue
        count += 1
        for s, why in sentences(po):
            seen.add((s, po))
            if baseline is not None:
                if (s, po) not in baseline: return {s: (po, why)}, count, left, seen
            elif s not in found or len(po) < len(found[s][0]): found[s] = (po, why)
    return found, count, left, seen


PLANT_N = 4          # the planted breaks are looked for in the worlds of up to this many events (each break not caught reads them all)
PLANTS = ("seated_agent_speaks", "link_ends_all_read", "link_end_concurrent_read", "window_room_by_key", "list_ends_all_left_out", "plain_withdrawal_unread",
          "ballot_withdrawal_unread", "withdrawal_not_recounted", "withdrawal_id_only", "any_word_withdrawn", "holders_disagree_unread", "window_both_ways_unread",
          "answer_by_kind", "vote_beside_answer", "landing_only", "ballot_back_by_key")


def plants_of(argv):
    """All the planted breaks, or the ones named by --plant=a,b (so that the breaks can be read in parts, in several runs)."""
    for a in argv:
        if a.startswith("--plant="): return tuple(a[8:].split(","))
    return PLANTS


def part_arg(argv):
    for a in argv:
        if a.startswith("--part="):
            k, m = a[7:].split("/"); return int(k), int(m)
    return None


def main(argv):
    n = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else N_DEFAULT
    part = part_arg(argv); t0 = time.time()
    found, count, left, baseline = run(n, part)
    print("N = %d events; %d kinds of event; %d worlds read in %d orders; %d left out (a withdrawal whose past does not hold its answer)" % (
        n, len(EVENTS), count, ORDERS, left))
    bad = []
    for s in sorted(found):
        po, why = found[s]
        print("  SENTENCE %d FAILS in the smallest world found (%d events): %s" % (s, len(po), why))
        print("  world: %s" % describe(po)); bad.append("sentence %d" % s)
    if part:
        print("PART %d/%d: %d worlds, sentences failing: %s, %.0f s" % (part[0], part[1], count, sorted(found), time.time() - t0)); return 1 if bad else 0
    for s in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        print("  sentence %d %s" % (s, "FAILED in %d worlds" % sum(1 for b_ in baseline if b_[0] == s) if s in found else "ok"))
    print("  comparisons made: %d; %.0f s" % (STATS["asked"], time.time() - t0))
    caught = 0; missed = []
    for m in (() if "--no-plants" in argv else plants_of(argv)):
        mut = WN.MUT if (m in WN_PLANTS) else ST.MUT
        mut.add(m); ST.forget_memos(); t1 = time.time()
        try:
            f2 = None
            for nn in sorted({min(n, 2), min(n, PLANT_N)}):
                f2, _, _, _ = run(nn, None, baseline)
                if f2: break
        finally:
            mut.discard(m); ST.forget_memos()
        print("  plant %-28s %s (%.0fs)" % (m, ("caught in the worlds of up to %d events: sentence %d, world %s" % (nn, min(f2), describe(f2[min(f2)][0]))) if f2 else "NOT CAUGHT in the worlds of up to %d events" % nn, time.time() - t1))
        caught += bool(f2)
        if not f2: missed.append(m)
    if "--no-plants" not in argv: print("  not caught (no sentence of this file is about what they change): %s" % (", ".join(missed) or "none"))
    print("RESULT: %s: %d worlds, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems (%s)" % (len(bad), ", ".join(bad)), count, caught, len(plants_of(argv))))
    return 1 if bad else 0


def _in_window(m):
    """Whether a planted break is one of window.py's own switches (its MUT), else seat.py's (ST.MUT)."""
    import re
    return re.search(r'(?<![.\w])MUT\b', "") is None and ('"%s" in MUT' % m in WINDOW_SRC or '"%s" not in MUT' % m in WINDOW_SRC)


WINDOW_SRC = open(os.path.join(HERE, "window.py"), encoding="utf-8").read()
WN_PLANTS = {m for m in PLANTS if _in_window(m)}

if __name__ == "__main__":
    sys.exit(main(sys.argv))
