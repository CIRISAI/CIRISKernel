#!/usr/bin/env python3
"""check_worlds_reports.py: every small world of one item with reports, and the sentences that must hold in each (a reading of a report on an item,
moderation.py; rules in REPORTS.md).

Part 3 of "When the scenes are enough" (ROADMAP.md), the third reading after check_worlds.py ("who a key is in a room") and check_worlds_votes.py ("a
window"). The cases of check_reports.py are written by hand; here nobody chooses the worlds.

THE ROOM. g has four persons: p1 and p2 hold `moderate`, p3 and p4 are members. p3 posted the item c1. The window of a report is closed. The host's
facts, which are no row, vary in three STARTS: the members' count on the first report carried `for`, carried `against`, or there was none.

THE EVENTS, each one row that names its past and nothing else:
    rp    a report of c1 (by p3)                   rp2   a second report of c1
    f1    p1 withholds c1                           fw    p1 takes the withhold back (needs f1)
    ld    p1 lays `moderate` down                   k2    p2's approve-to-keep
    fs    p4 (no standing) withholds c1             sw    p4 takes f1 back (needs f1)
    sk    p4 approves to keep
A WORLD is a start and a set of at most N events with every way their pasts can stand to each other (check_worlds.py's `posets`), each kept once.
The host's facts are what a host reads from the rows: a moderator's keep that counts (`moderation.keep_counts`) is given to the report as its keep.

THE SENTENCES, each a comparison of two readings or of a world with itself; "without" is the same world with the event taken out, and what names it (a
withdrawal) taken out with it:
    1  the order of arrival changes no answer: the item and what each report makes of it, in the order of the world, reversed and in three shuffles, are one
    2  one reading for each report: where the item has one report, the report's state and the item's are one (R8), but for a withhold that answers no report
    3  an item nobody defends is removed: no row of a moderator, and no members' count, in a world with a report, and the item is removed
    4  an item a moderator keeps is kept: the keep counts, and no report has it in its past (such a report is a new matter, R10): the item is not removed
    5  a row of somebody with no standing changes nothing (fs, sw, sk): the world with and without it gives the same item and the same report states
    6  reports of one item are one matter: a second report that is beside the first and names nothing, with and without it, gives the same item
    7  the two moderators are alike: every row of p1 (f1, fw, ld) signed by p2 and every row of p2 (k2) by p1 gives the same answers

    python3 -I -B check_worlds_reports.py [N] [--part=k/m] [--no-plants] [--plant=a,b]      exit 1 on any sentence that fails. A planted break that no world catches is printed and is no failure of the file: its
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
import causal_kernel as CK  # noqa: E402
import check_moderation as CM  # noqa: E402
import check_reports as CR  # noqa: E402
import check_worlds as W  # noqa: E402
import moderation as M  # noqa: E402
import seat as ST  # noqa: E402
import window as WN  # noqa: E402

N_DEFAULT = 4
EVENTS = ("rp", "rp2", "f1", "fw", "ld", "k2", "fs", "sw", "sk")
NEEDS = {"fw": "f1", "sw": "f1"}
STRANGER = ("fs", "sw", "sk")
MODERATOR = ("f1", "fw", "ld", "k2")
STARTS = ("none", "for", "against")
ORDERS = 5
SECS, OPENED = CM.SECS, CM.OPENED
NOW = CR.CLOSED_NOW


def worlds(n):
    got, left = [], 0
    for size in range(n + 1):
        for ev in itertools.combinations(EVENTS, size):
            for po in sorted(W.posets(ev)):
                d = dict(po)
                if all(NEEDS[e] in d[e] for e in d if e in NEEDS): got.append(po)
                else: left += 1
    return got, left


SWAP = {"p1": "p2", "p2": "p1"}


def rows_of(po, swap=False):
    out = []
    who = (lambda k: SWAP.get(k, k)) if swap else (lambda k: k)
    for e, past in po:
        pn = tuple(past)
        if e in ("rp", "rp2"): out.append(CK.row(e, "report", "p3", ("g", "c1") + pn, of="c1", room="g"))
        elif e == "f1": out.append(CM.flag("f1", who("p1"), names=pn))
        elif e == "fs": out.append(CM.flag("fs", "p4", names=pn))
        elif e == "fw": out.append(CK.row("fw", "flag_withdraw", who("p1"), ("f1",) + pn, target="f1"))
        elif e == "sw": out.append(CK.row("sw", "flag_withdraw", "p4", ("f1",) + pn, target="f1"))
        elif e == "ld": out.append(ST.withdraw("ld", who("p1"), "g", ("g",) + pn, scope="moderate"))
        elif e == "k2": out.append(dict(CM.flag("k2", who("p2"), names=pn), kind="approve_keep"))
        elif e == "sk": out.append(dict(CM.flag("sk", "p4", names=pn), kind="approve_keep"))
    return CM.IW + out


def conclude(rows, order):
    q = list(rows)
    if order == 1: q = q[::-1]
    elif order > 1: q = random.Random(order).sample(q, len(q))
    rule = lambda r, P, past: True if r["kind"] in ("view_consent", "view_withdraw", "flag_withdraw", "report", "rlanding", "approve_keep") else WN.rule(r, P, past)
    ST.forget_memos()
    return CK.concluded(CK.kept(q), rule)


def host_reports(S, po, start):
    """What a host gives the reading: the reports (the first carries the members' count of the start), and a counted keep on the first."""
    ev = [e for e, _ in po]
    reps = [e for e in ("rp", "rp2") if e in ev]
    keeps = [k for k in ("k2", "sk") if k in ev and M.keep_counts(S, k)]
    out = []
    for i, r in enumerate(reps):
        d = {"opened": OPENED, "vote": start if i == 0 else "none"}
        if i == 0 and keeps: d.update(keep=True, keep_row=keeps[0])
        out.append((r, d))
    return out


def read(po, start, order=0, swap=False):
    """(the item's word and state, each report's (word, state))."""
    S = conclude(rows_of(po, swap), order)
    reps = host_reports(S, po, start)
    item = M.item_result(S, "c1", reps, SECS, NOW)
    each = [(rid,) + M._effective(S, "c1", rid, r, reps, SECS, NOW, None, False) for rid, r in reps]
    first = M.report_result(S, "c1", reps[0][0], reps[0][1], SECS, NOW) if reps else item
    return item, each, first


def without(po, e):
    return W.restrict(po, [x for x, _ in po if x != e and not (e == "f1" and x in ("fw", "sw"))])


def describe(start, po):
    return "vote %s; %s" % (start, "; ".join("%s after %s" % (e, "+".join(p) or "-") for e, p in po) or "(no event)")


STATS = {"asked": 0}


def sentences(start, po):
    bad = []
    ev = {e for e, _ in po}
    own = read(po, start)
    orders = {repr(read(po, start, i)[:2]) for i in range(1, ORDERS)} | {repr(own[:2])}
    if len(orders) > 1: bad.append((1, "the answer depends on the order of arrival: %s" % sorted(orders)))
    reps = [e for e in ("rp", "rp2") if e in ev]
    if len(reps) == 1:
        STATS["asked"] += 1
        item, first = own[0], own[2]
        if first[1] != item[1] and not (first[0] == "not_answered" and item[0] in ("standing", "lifted")):
            bad.append((2, "the report reads %s and the item %s" % (first, item)))
    if reps and start == "none" and not (ev & set(MODERATOR)):
        STATS["asked"] += 1
        if own[0][1] != "removed": bad.append((3, "nobody defends the item and it is %s" % (own[0],)))
    if reps and "k2" in ev:
        S = conclude(rows_of(po), 0)
        d = dict(po)
        if M.keep_counts(S, "k2") and not any("k2" in d[r] for r in reps):
            STATS["asked"] += 1
            if own[0][1] == "removed": bad.append((4, "a counted keep of a moderator and the item is removed: %s" % (own[0],)))
    if "rp2" in ev and "rp" in ev and not any("rp2" in p for x, p in po if x != "rp2") and not dict(po)["rp2"]:
        STATS["asked"] += 1
        a = read(without(po, "rp2"), start)
        if repr(a[0]) != repr(own[0]): bad.append((6, "a second report, concurrent and naming nothing, changes the item: %s with, %s without" % (own[0], a[0])))
    if reps:
        STATS["asked"] += 1
        a = read(po, start, 0, True)
        if repr(a[:2]) != repr(own[:2]): bad.append((7, "the moderators p1 and p2 swapped in every row of theirs changes the answer: %s, swapped %s" % (own[:2], a[:2])))
    for e in STRANGER:
        if e in ev and not any(e in p for x, p in po if x != e):
            STATS["asked"] += 1
            a = read(without(po, e), start)
            if repr(a[:2]) != repr(own[:2]): bad.append((5, "%s, a row of somebody with no standing, changes the answer: %s with, %s without" % (e, own[:2], a[:2])))
    return bad


def run(n, part=None, baseline=None):
    ws, left = worlds(n); found, seen = {}, set(); count = 0; k, m = part or (0, 1)
    for st in STARTS:
        for i, po in enumerate(ws):
            if i % m != k: continue
            count += 1
            for s, why in sentences(st, po):
                seen.add((s, st, po))
                if baseline is not None:
                    if (s, st, po) not in baseline: return {s: (st, po, why)}, count, left, seen
                elif s not in found or len(po) < len(found[s][1]): found[s] = (st, po, why)
    return found, count, left, seen


PLANT_N = 3          # the planted breaks are looked for in the worlds of up to this many events (each break not caught reads them all)
PLANTS = ("st:seated_agent_speaks", "lay_down_by_key", "seat_of_signer", "fallen_before_kept", "item_withhold_unread", "fallen_votes_unread", "out_keep_unread",
          "keep_as_act_in_force", "reseat_unread", "r10_no_inherit", "set_aside_answers", "keep_beats_against", "key_compare", "only_standing_read", "seat_end_gates",
          "late_withdrawal_keeps", "release_in_past_unread", "answered_votes_tallied", "withdrawn_lifted_shows", "out_shows", "cannot_say_removes")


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
    print("N = %d events; %d kinds of event; %d starts; %d worlds, each read in %d orders; %d left out (a withdrawal whose past does not hold the withhold)" % (
        n, len(EVENTS), len(STARTS), count, ORDERS, left))
    bad = []
    for s in sorted(found):
        st, po, why = found[s]
        print("  SENTENCE %d FAILS in the smallest world found (%d events): %s" % (s, len(po), why))
        print("  world: %s" % describe(st, po)); bad.append("sentence %d" % s)
    if part:
        print("PART %d/%d: %d worlds, sentences failing: %s, %.0f s" % (part[0], part[1], count, sorted(found), time.time() - t0)); return 1 if bad else 0
    for s in range(1, 8): print("  sentence %d %s" % (s, "FAILED in %d worlds" % sum(1 for b_ in baseline if b_[0] == s) if s in found else "ok"))
    print("  comparisons made: %d; %.0f s" % (STATS["asked"], time.time() - t0))
    caught = 0; missed = []
    for p in (() if "--no-plants" in argv else plants_of(argv)):
        mut, m = (ST.MUT, p[3:]) if p.startswith("st:") else (M.MUT, p)
        mut.add(m); ST.forget_memos(); t1 = time.time()
        try:
            f2 = None
            for nn in sorted({min(n, 2), min(n, PLANT_N)}):
                f2, _, _, _ = run(nn, None, baseline)
                if f2: break
        finally:
            mut.discard(m); ST.forget_memos()
        print("  plant %-26s %s (%.0fs)" % (p, ("caught in the worlds of up to %d events: sentence %d, world %s" % (nn, min(f2), describe(*f2[min(f2)][:2]))) if f2 else "NOT CAUGHT in the worlds of up to %d events" % nn, time.time() - t1))
        caught += bool(f2)
        if not f2: missed.append(p)
    if "--no-plants" not in argv: print("  not caught (no sentence of this file is about what they change): %s" % (", ".join(missed) or "none"))
    print("RESULT: %s: %d worlds, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems (%s)" % (len(bad), ", ".join(bad)), count, caught, len(plants_of(argv))))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
