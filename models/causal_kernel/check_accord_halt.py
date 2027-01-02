#!/usr/bin/env python3
"""ACCORD_HALT.md against accord_halt.py: named cases, a node that runs every order of a small world, planted breaks."""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import accord_halt as M

# the bundles of the cases: (id, the bundles it extends, the holders it seats, who signs it, the rotations it states)
G = ("b1", (), ("a", "b", "c"), ("a", "b", "c"), ())
nxt = lambda i, *hs: (i, ("b1",), hs, tuple(sorted({"a", "b", "c"} | set(hs))), ())      # a holder added signs too
# at a fork: r rotates b to bx, s keeps b; s2 follows s and removes b
ROT = ("r", ("b1",), ("a", "bx", "c"), ("b", "c"), (("b", "bx"),))
SIB = ("s", ("b1",), ("a", "b", "c"), ("a", "c"), ())
CUT = ("s2", ("s",), ("a", "c"), ("a", "c"), ())
ROT3 = ROT[:3] + (("a", "b", "c"),) + ROT[4:]
TWO_KEYS, ONE_SIDE = (G, ROT, SIB), (G, ROT3, SIB, CUT)
C = lambda *v, h="h1", heads=("b1",): {"c": ("confirmed", h, heads, v)}
A = lambda *v, h="h1", heads=("b1",): {"r": ("active", h, heads, v)}
F = M.Facts
L = lambda e=0, h="h1", fuse=3: {h: (e, fuse)}
def W(halts=None, life=None, bundles=(G,), tips=("b1",), **kw):
    ident = {new: old for b in bundles for old, new in b[4]}
    w = M.World(halts or {"h1": "a"}, life or {}, {b[0]: b[2] for b in bundles}, tips, ident=ident, **kw)
    w.bundles = bundles
    return w


CASES = [
    ("one holder's halt latches", W(), F(), ("latch",)),
    ("the edge unstated: reached", W(), F(edge={}), ("latch",)),
    ("no edge when it was admitted: not reached", W(), F(edge={"h1": False}), ("unreached",)),
    ("a signer no bundle held seats: waits", W({"h1": "x"}), F(), ("waits",)),
    ("a rotated holder's halt under the key it left waits", W({"h1": "b"}, bundles=(G, ROT), tips=("r",)), F(), ("waits",)),
    ("a rotated holder's halt under its new key latches", W({"h1": "bx"}, bundles=(G, ROT), tips=("r",)), F(), ("latch",)),
    ("latched, time left", W(), F(latch=L(1)), ("stands", 2)),
    ("latched, the fuse has run", W(), F(latch=L(3)), ("lapsed",)),
    ("lapsed long ago, its record kept, asked again", W(), F(latch=L(900)), ("lapsed",)),
    ("resumed long ago, its record and the resumption kept", W(life=A("a", "b")), F(latch=L(900), counted={"r": 1}), ("resumed",)),
    ("latched, its holder removed since", W(bundles=(G, nxt("b2", "b", "c")), tips=("b2",)), F(latch=L(1)), ("stands", 2)),
    ("the fuse in force at the latch is the one that runs", W(fuse=9), F(latch=L(3)), ("lapsed",)),
    ("confirmed by two of three", W(life=C("a", "b")), F(latch=L(1)), ("stands", None)),
    ("a confirmation by the firer alone", W(life=C("a")), F(latch=L(1)), ("stands", 2)),
    ("the halt row is no voice: one other holder does not confirm", W(life=C("b")), F(latch=L(1)), ("stands", 2)),
    ("at a fork one holder under two keys is one voice", W(life=C("b", "bx", heads=("r", "s")), bundles=TWO_KEYS, tips=("r", "s")), F(latch=L(1)),
     ("stands", 2)),
    ("at a fork two holders, one under the key of one side only", W(life=C("a", "bx", heads=("r", "s")), bundles=TWO_KEYS, tips=("r", "s")), F(latch=L(1)),
     ("stands", None)),
    ("confirmed in time, long after", W(life=C("a", "b")), F(latch=L(99), counted={"c": 2}), ("stands", None)),
    ("a confirmation after the fuse confirms nothing", W(life=C("a", "b")), F(latch=L(4)), ("lapsed",)),
    ("a confirmation counted late confirms nothing", W(life=C("a", "b")), F(latch=L(9), counted={"c": 3}), ("lapsed",)),
    ("a confirmation of another halt", W({"h1": "a", "h2": "b"}, C("a", "b", h="h2")), F(latch=L(1)), ("stands", 2)),
    ("confirmed, then the roster changed", W(life=C("a", "b"), bundles=(G, nxt("b2", "a", "c", "d")), tips=("b2",)), F(latch=L(9), counted={"c": 1}),
     ("stands", None)),
    ("a confirmation over a replaced bundle", W(life=C("a", "b"), bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",)), F(latch=L(1)), ("stands", 2)),
    ("a confirmation over a bundle not held waits", W(life=C("a", "b", heads=("b9",))), F(latch=L(1)), ("stands", 2)),
    ("resumed by two of three, unconfirmed", W(life=A("b", "c")), F(latch=L(1)), ("resumed",)),
    ("resumed, though confirmed", W(life=dict(C("a", "b"), **A("b", "c"))), F(latch=L(9), counted={"c": 1}), ("resumed",)),
    ("one holder resumes nothing", W(life=A("a")), F(latch=L(1)), ("stands", 2)),
    ("a resumption of another halt", W({"h1": "a", "h2": "b"}, A("a", "b", h="h2")), F(latch=L(1)), ("stands", 2)),
    ("a confirmation held before its halt: it confirms the halt when it latches", W(life=C("a", "b")), F(latch=L(0)), ("stands", None)),
    ("a confirmation counted before its halt came, long after", W(life=C("a", "b")), F(latch=L(50), counted={"c": 0}), ("stands", None)),
    ("a resumption held before its halt: it never latches", W(life=A("b", "c")), F(), ("resumed",)),
    ("resumed, then the roster changed: it stays resumed", W(life=A("b", "c"), bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",)),
     F(latch=L(1), counted={"r": 1}), ("resumed",)),
    # two bundles in force: a halt fires for a holder of either, a majority is asked at each
    ("at a fork a holder of one side fires", W({"h1": "bx"}, bundles=ONE_SIDE, tips=("r", "s2")), F(), ("latch",)),
    ("at a fork a majority at each side resumes", W(life=A("a", "c", heads=("r", "s2")), bundles=ONE_SIDE, tips=("r", "s2")), F(latch=L(1)), ("resumed",)),
    ("at a fork a majority of one side resumes nothing", W(life=A("a", "bx", heads=("r", "s2")), bundles=ONE_SIDE, tips=("r", "s2")), F(latch=L(1)),
     ("stands", 2)),
    ("at a fork a row that names one side only is not counted", W(life=A("a", "c", heads=("r",)), bundles=ONE_SIDE, tips=("r", "s2")), F(latch=L(1)),
     ("stands", 2)),
]


# --- H12, H13: a second notify or drill, and the holders with no drill. Expected answers written from the page before the first run. -----------------
# a row: (kind, key, invocation_id, nonce, valid_until, asserted_at). CC 4.2.1.1 at rc26: the same key only; the second is the later asserted_at, a tie goes to the
# greater id; a second row only where its asserted_at is BEFORE the other's valid_until. Every case is asked in every order the rows may be held in.
def Rw(kind, key="a", inv="i1", nonce="n1", until=100, at=10): return (kind, key, inv, nonce, until, at)
REPLAY = [
    ("one drill is kept", {"d1": Rw("drill")}, set()),
    ("same invocation_id, other nonce: the second is replayed", {"d1": Rw("drill"), "d2": Rw("drill", nonce="n2", at=20)}, {"d2"}),
    ("same nonce, other invocation_id: the second is replayed", {"d1": Rw("drill"), "d2": Rw("drill", inv="i2", at=20)}, {"d2"}),
    ("neither shared: both kept", {"d1": Rw("drill"), "d2": Rw("drill", inv="i2", nonce="n2", at=20)}, set()),
    ("a second notify is replayed as a drill is", {"n1": Rw("notify"), "n2": Rw("notify", at=20)}, {"n2"}),
    ("a notify and a drill that share an id are two kinds: both kept", {"d1": Rw("drill"), "n1": Rw("notify", at=20)}, set()),
    ("asserted at the last instant of valid_until: a row of its own (was replayed before rc26)", {"d1": Rw("drill"), "d2": Rw("drill", at=100)}, set()),
    ("asserted one instant before valid_until: replayed", {"d1": Rw("drill"), "d2": Rw("drill", at=99)}, {"d2"}),
    ("asserted one instant after valid_until: kept", {"d1": Rw("drill"), "d2": Rw("drill", at=101)}, set()),
    ("the window is the earlier row's: the later row's valid_until is no window", {"d1": Rw("drill"), "d2": Rw("drill", until=5000, at=150)}, set()),
    ("the earlier row's window holds though the later row's is short", {"d1": Rw("drill", until=1000), "d2": Rw("drill", until=20, at=50)}, {"d2"}),
    ("the second is the later asserted_at, not the lesser id", {"z": Rw("drill"), "a": Rw("drill", at=20)}, {"a"}),
    ("the second is the later asserted_at, whatever the id: the greater id asserted first is the first", {"a": Rw("drill", at=20), "z": Rw("drill")}, {"a"}),
    ("a tie in asserted_at: the greater row id is the second", {"d1": Rw("drill"), "d2": Rw("drill")}, {"d2"}),
    ("a tie in asserted_at: the lesser row id is the first, read in any order", {"d9": Rw("drill", at=50), "d5": Rw("drill", at=50)}, {"d9"}),
    ("a row of another key with the same id is a row of its own", {"d1": Rw("drill"), "d2": Rw("drill", key="b", at=20)}, set()),
    ("another key's row with the same nonce is a row of its own, and the key's own second row is still a second row",
     {"d1": Rw("drill"), "x1": Rw("drill", key="b", at=15), "d2": Rw("drill", at=20)}, {"d2"}),
    ("two holders copy one id at the same instant: neither is a second row", {"d1": Rw("drill", key="a"), "d2": Rw("drill", key="b")}, set()),
    ("two halts that share an id and a nonce are two halts: never replayed",
     {"h1": Rw("constitutional"), "h2": Rw("constitutional", at=20)}, set()),
    ("a halt that shares an id with a notify is no second row", {"n1": Rw("notify"), "h1": Rw("constitutional", at=20)}, set()),
    ("a second row opens no window: a third after the first has lapsed is kept",
     {"d1": Rw("drill"), "d2": Rw("drill", until=500, at=50), "d3": Rw("drill", at=120)}, {"d2"}),
    ("a third within the first's window is replayed too",
     {"d1": Rw("drill"), "d2": Rw("drill", until=500, at=50), "d3": Rw("drill", at=60)}, {"d2", "d3"}),
    ("a kept second row that follows a lapsed window opens its own",
     {"d1": Rw("drill"), "d2": Rw("drill", until=500, at=120), "d3": Rw("drill", at=130)}, {"d3"}),
]
DR = lambda key, **kw: Rw("drill", key, **kw)
OWED = [
    ("no drill held: all three owe", W(), {}, ["a", "b", "c"]),
    ("one holder's drill", W(), {"d1": DR("a")}, ["b", "c"]),
    ("all three drilled", W(), {"d1": DR("a"), "d2": DR("b", inv="i2", nonce="n2"), "d3": DR("c", inv="i3", nonce="n3")}, []),
    ("two drills of one holder are one holder", W(), {"d1": DR("a"), "d2": DR("a", inv="i2", nonce="n2")}, ["b", "c"]),
    ("a notify is no drill", W(), {"n1": Rw("notify", "a")}, ["a", "b", "c"]),
    ("a drill of a key no bundle seats counts for nobody", W(), {"d1": DR("x")}, ["a", "b", "c"]),
    ("a second drill of the same key is no drill: it copies its own id", W(), {"d1": DR("a"), "d2": DR("a", at=20)}, ["b", "c"]),
    ("another holder's drill with a copied id is a drill of its own (rc26)", W(), {"d1": DR("a"), "d2": DR("b", at=20)}, ["c"]),
    ("a drill after the first's window is a drill", W(), {"d1": DR("a"), "d2": DR("b", at=500)}, ["c"]),
    ("a rotated holder drills under its new key", W(bundles=(G, ROT), tips=("r",)), {"d1": DR("bx")}, ["a", "c"]),
    ("a rotated holder's drill under the key it left is no drill of its key", W(bundles=(G, ROT), tips=("r",)), {"d1": DR("b")}, ["a", "b", "c"]),
    ("at a fork the key either side seats counts, and the holder is one", W(bundles=TWO_KEYS, tips=("r", "s")),
     {"d1": DR("b"), "d2": DR("bx", inv="i2", nonce="n2")}, ["a", "c"]),
    ("at a fork a drill under the key only the second tip seats counts", W(bundles=TWO_KEYS, tips=("r", "s")), {"d1": DR("b")}, ["a", "c"]),
    ("at a fork a drill under the key only the first tip seats counts", W(bundles=TWO_KEYS, tips=("s", "r")), {"d1": DR("bx")}, ["a", "c"]),
    ("a holder removed by the bundle in force owes nothing", W(bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",)), {"d1": DR("a")}, ["b", "d"]),
    ("a drill of a removed holder counts for nobody", W(bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",)), {"d1": DR("c")}, ["a", "b", "d"]),
    ("a holder who drilled and stays keeps the drill when a bundle follows", W(bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",)), {"d1": DR("b")}, ["a", "d"]),
]


def held_in_orders(rows):
    """The rows held in every order (a case has at most four rows)."""
    import itertools
    return [{r: rows[r] for r in p} for p in itertools.permutations(rows)]


def replays():
    bad = [(n, sorted(M.replayed(o)), sorted(want)) for n, rows, want in REPLAY for o in held_in_orders(rows) if M.replayed(o) != want]
    return bad + [(n, M.drill_less(w, rows), want) for n, w, rows, want in OWED if M.drill_less(w, rows) != want]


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


def fuses():
    w = W(bundles=TWO_KEYS, tips=("r", "s"), fuse={"r": 2, "s": 5})
    f = M.record(w, F())
    return [] if f.latch == {"h1": (0, 5)} else [("sibling charters: the longer fuse", f.latch, 5)]


def problems():
    bad = [(n, M.halt(w, f, "h1"), want) for n, w, f, want in CASES if M.halt(w, f, "h1") != want]
    more, n = orders()
    return bad + more + fuses() + replays(), n


def fixture():
    """What the crate's tests replay: the cases, and a node's life over every order of six events, each step's answer."""
    word = lambda s: [s[0], s[1] if len(s) > 1 else None]
    cases = [{"name": n, "bundles": [list(map(list, (b[1], b[2], b[3], b[4]))) + [b[0]] for b in w.bundles], "tips": list(w.tips), "halts": w.halts,
              "life": {l: [k, h, list(hs), list(v)] for l, (k, h, hs, v) in w.life.items()}, "edge": f.edge, "latch": f.latch, "counted": f.counted,
              "want": word(want)} for n, w, f, want in CASES]
    ev = {"H1": H1, "H2": H2, "C": CON, "R": RES, "B": B2, "T": "tick"}
    lives = [{"order": list(o), "steps": [{h: word(s) for h, s in each.items()} for _e, _on, each in run([ev[k] for k in o])]}
             for o in itertools.permutations(ev)]
    enc = lambda w: [list(map(list, (b[1], b[2], b[3], b[4]))) + [b[0]] for b in w.bundles]
    replays = [{"name": n, "rows": {r: list(v) for r, v in rows.items()}, "want": sorted(want)} for n, rows, want in REPLAY]
    owed = [{"name": n, "bundles": enc(w), "tips": list(w.tips), "rows": {r: list(v) for r, v in rows.items()}, "want": want} for n, w, rows, want in OWED]
    return {"cases": cases, "lives": lives, "replays": replays, "owed": owed}


PLANTS = ("by_key", "one_voice", "head_unread", "one_tip", "any_target", "recount", "every_tip_fires", "resumption_held_unread", "edge_unstated_free",
          "stranger_fires", "removed_unlatches", "late_confirms", "one_latch",
          "shorter_fuse",
          "replay_any_kind", "replay_forever", "replay_id_only", "replay_nonce_only", "replay_chain", "replay_halts", "order_by_id", "second_window",
          "replay_any_key", "tie_lesser_id", "until_inclusive", "notify_counts", "any_drill_clears", "by_key_drill", "one_tip_drill", "left_key_counts",
          "removed_holder_owes")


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
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES) + 1 + len(REPLAY) + len(OWED), n, len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
