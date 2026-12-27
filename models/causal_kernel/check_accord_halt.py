#!/usr/bin/env python3
"""ACCORD_HALT.md against accord_halt.py: named cases, a node that runs every order of a small world, planted breaks."""
import itertools
import sys

import accord_halt as M

R3 = {"b1": ("a", "b", "c")}
FORK = {"b1": ("a", "b", "c"), "s1": ("a", "b", "c", "d"), "s2": ("a", "b", "e")}
C = lambda *v, h="h1", heads=("b1",): {"c": ("confirmed", h, heads, v)}
A = lambda *v, h="h1", heads=("b1",): {"r": ("active", h, heads, v)}
F = M.Facts
L = lambda e=0, h="h1", fuse=3: {h: (e, fuse)}
W = lambda halts=None, life=None, rosters=R3, tips=("b1",), **kw: M.World(halts or {"h1": "a"}, life or {}, rosters, tips, **kw)
CASES = [
    ("one holder's halt latches", W(), F(), ("latch",)),
    ("the edge unstated: reached", W(), F(edge={}), ("latch",)),
    ("no edge when it was admitted: not reached", W(), F(edge={"h1": False}), ("unreached",)),
    ("a signer no bundle held seats: waits", W({"h1": "x"}), F(), ("waits",)),
    ("a rotated holder's halt under the old key latches", W({"h1": "a0"}, ident={"a0": "a"}), F(), ("latch",)),
    ("latched, time left", W(), F(latch=L(1)), ("stands", 2)),
    ("latched, the fuse has run", W(), F(latch=L(3)), ("lapsed",)),
    ("latched, its holder removed since", W(rosters={"b2": ("b", "c")}, tips=("b2",)), F(latch=L(1)), ("stands", 2)),
    ("the fuse in force at the latch is the one that runs", W(fuse=9), F(latch=L(3)), ("lapsed",)),
    ("confirmed by two of three", W(life=C("a", "b")), F(latch=L(1)), ("stands", None)),
    ("a confirmation by the firer alone", W(life=C("a")), F(latch=L(1)), ("stands", 2)),
    ("the halt row is no voice: one other holder does not confirm", W(life=C("b")), F(latch=L(1)), ("stands", 2)),
    ("one holder under two keys is one voice", W(life=C("a", "a0"), ident={"a0": "a"}), F(latch=L(1)), ("stands", 2)),
    ("confirmed in time, long after", W(life=C("a", "b")), F(latch=L(99), counted={"c": 2}), ("stands", None)),
    ("a confirmation after the fuse confirms nothing", W(life=C("a", "b")), F(latch=L(4)), ("lapsed",)),
    ("a confirmation counted late confirms nothing", W(life=C("a", "b")), F(latch=L(9), counted={"c": 3}), ("lapsed",)),
    ("a confirmation of another halt", W({"h1": "a", "h2": "b"}, C("a", "b", h="h2")), F(latch=L(1)), ("stands", 2)),
    ("confirmed, then the roster changed", W(life=C("a", "b"), rosters=dict(R3, b2=("c", "d", "e")), tips=("b2",)), F(latch=L(9), counted={"c": 1}),
     ("stands", None)),
    ("a confirmation over a replaced bundle", W(life=C("a", "b"), rosters=dict(R3, b2=("a", "b", "d")), tips=("b2",)), F(latch=L(1)), ("stands", 2)),
    ("a confirmation over a bundle not held waits", W(life=C("a", "b", heads=("b9",))), F(latch=L(1)), ("stands", 2)),
    ("resumed by two of three, unconfirmed", W(life=A("b", "c")), F(latch=L(1)), ("resumed",)),
    ("resumed, though confirmed", W(life=dict(C("a", "b"), **A("b", "c"))), F(latch=L(9), counted={"c": 1}), ("resumed",)),
    ("one holder resumes nothing", W(life=A("a")), F(latch=L(1)), ("stands", 2)),
    ("a resumption of another halt", W({"h1": "a", "h2": "b"}, A("a", "b", h="h2")), F(latch=L(1)), ("stands", 2)),
    ("a resumption held before its halt: it never latches", W(life=A("b", "c")), F(), ("resumed",)),
    ("resumed, then the roster changed: it stays resumed", W(life=A("b", "c"), rosters=dict(R3, b2=("a", "d", "e")), tips=("b2",)),
     F(latch=L(1), counted={"r": 1}), ("resumed",)),
    # two bundles in force: a halt fires for a holder of either, a majority is asked at each
    ("at a fork a holder of one side fires", W({"h1": "e"}, rosters=FORK, tips=("s1", "s2")), F(), ("latch",)),
    ("at a fork a majority at each side resumes", W(life=A("a", "b", "c", heads=("s1", "s2")), rosters=FORK, tips=("s1", "s2")), F(latch=L(1)), ("resumed",)),
    ("at a fork a majority of one side resumes nothing", W(life=A("a", "b", heads=("s1", "s2")), rosters=FORK, tips=("s1", "s2")), F(latch=L(1)),
     ("stands", 2)),
]


def run(order, ident=None):
    """A node that admits the events of `order` one by one, records what the kernel tells it after each, and is asked at the end."""
    w, f = M.World({}, {}, {"b1": ("a", "b", "c")}, ("b1",), 2, ident), F()
    trace = []
    for e in order:
        if e == "tick": M.tick(f)
        elif e[0] == "halt": w.halts = dict(w.halts, **{e[1]: e[2]})
        elif e[0] == "life": w.life = dict(w.life, **{e[1]: e[2]})
        elif e[0] == "bundle": w.rosters, w.tips = dict(w.rosters, **{e[1]: e[2]}), (e[1],)
        M.record(w, f)
        trace.append((e, M.paused(w, f), {h: M.halt(w, f, h) for h in w.halts}))
    return trace


H1, H2, H4 = ("halt", "h1", "a"), ("halt", "h2", "b"), ("halt", "h4", "d")
CON, RES = ("life", "c", ("confirmed", "h1", ("b1",), ("a", "b"))), ("life", "r", ("active", "h1", ("b1",), ("b", "c")))
B2 = ("bundle", "b2", ("a", "b", "d"))


def orders():
    """Over every order: with no time passing the rows alone decide; a halt nobody resumed is never lost; a lone halt never outlives its fuse."""
    bad, n = [], 0
    for rows in ((H1, H2, CON, RES), (H1, H2, RES), (H1, CON), (H1, H2, CON)):
        ends = set()
        for o in itertools.permutations(rows):
            n += 1
            t = run(o + ("tick", "tick", "tick"))
            ends.add((t[-4][1], t[-1][1]))
        if len(ends) != 1: bad.append(("order", rows, ends))
    for o in set(itertools.permutations((H1, H2, H4, CON, RES, B2, "tick", "tick"))):
        n += 1
        seen, age = set(), {}
        for e, on, each in run(o):
            if e == "tick": age = {h: k + 1 for h, k in age.items()}
            for h in each:
                if each[h][0] in ("stands", "latch"): age.setdefault(h, 0)
            for h, (word, *_r) in each.items():
                if h in ("h2", "h4") and h in age and age[h] < 2 and h not in on: bad.append(("lost", h, o))
                if h in ("h2", "h4") and age.get(h, 0) >= 2 and h in on: bad.append(("outlives its fuse", h, o))
                if h == "h1" and RES in o[:o.index(e) + 1] and B2 not in o[:o.index(RES)] and word == "stands" and e != "tick": bad.append(("resumed and stands", o))
            seen.add(e)
        last = each
        if o.index(H4) > o.index(B2) and "h4" not in age: bad.append(("a seated holder's halt never latched", o))
        if o.index(H4) < o.index(B2) and "h4" not in age: bad.append(("a halt that came before its bundle never latched", o))
        # what counted before the roster changed is kept after it
        if o.index(H1) < o.index(B2) and o.index(CON) < o.index(B2) < o.index(RES) and "tick" not in o[:o.index(CON)] and last["h1"] != ("stands", None):
            bad.append(("a confirmation was lost with the roster change", o, last["h1"]))
    return bad, n


def problems():
    bad = [(n, M.halt(w, f, "h1"), want) for n, w, f, want in CASES if M.halt(w, f, "h1") != want]
    more, n = orders()
    return bad + more, n


PLANTS = ("by_key", "one_voice", "head_unread", "one_tip", "any_target", "recount", "every_tip_fires", "resumption_held_unread", "edge_unstated_free",
          "stranger_fires", "removed_unlatches", "late_confirms", "one_latch")


def main():
    bad, n = problems()
    for b in bad[:12]: print("DIFF", b)
    missed = 0
    for p in PLANTS:
        M.MUT.add(p)
        try: hit = problems()[0]
        finally: M.MUT.discard(p)
        print("  plant %-24s %s" % (p, "caught by %d: %s" % (len(hit), str(hit[0][:1])[:90]) if hit else "NOT CAUGHT"))
        missed += not hit
    print("RESULT: %s: %d cases, %d orders of a node's life, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES), n, len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
