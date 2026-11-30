#!/usr/bin/env python3
"""
check_epoch.py: a room's content epochs on day one, with no MLS (epoch.py; the crate's `epoch` module).

Part 1. Cases, each a hand-written answer over a few rows: the next epoch of a minter in a room (a function of a past:
the same in every order of the rows), the mints that cover the removals held (none: mint first), and the row a writer
seals under among one minter's two keys of one epoch (the least row id).

Part 2. A writer that follows the duty, over every history to a bound. One room, its writer w the one minter; the
members start as a, b and w, and c and d may join. A history is a chain of rows, each naming the one before: an
admission of a key not seated, a removal of a seated key other than w, or a write. At a write, w seals under the
greatest epoch among its own mints that cover every removal it holds (epoch.covering, epoch.seal_row); where none
covers, it mints epoch.next_epoch, one grant row to each member, first. At an admission, w wraps the key of its current
epoch to the joiner: one grant row of that epoch, naming the admission (an admission never rotates). Properties:
    forward     no write after a removal of k (k not admitted again since) is sealed under a key granted to k: once a
                member leaves, later content is under a key that member was never granted (CC 5.1, CC 4.4.3.22)
    no_spare    a write mints exactly where w has no epoch yet or a removal is held since its last mint: the epoch
                rotates on a removal and never on an admission (CC 4.4.3.10)
    order_free  every answer of Part 1's functions is the same with the grant rows in reverse order

Planted breaks (epoch.py's `plant`):
    mint_any_row     a mint covers a removal in the past of any one of its rows: the joiner's wrap of an old epoch
                     makes it cover a removal its first rows did not have, and w seals under a key the removed member
                     holds
    next_any_minter  the next epoch read over every minter's mints of the room
    seal_greatest    the greatest row id sealed under

The crate replays Part 1 (tools/kernel_fixtures.py writes epoch.json; tests/epoch.rs).

    python3 -I check_epoch.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import epoch as EP  # noqa: E402

ROOM = "g"


def row(i, names=()):
    return {"id": i, "names": tuple(names)}


def grant(i, minter, epoch, names=(), community=ROOM):
    return {"id": i, "names": tuple(names), "community": community, "minter": minter, "epoch": epoch}


def ancestors(rows):
    by = {r["id"]: r for r in rows}
    memo = {}

    def anc(i):
        if i not in memo:
            memo[i] = set()
            for n in by[i]["names"] if i in by else ():
                memo[i] |= {n} | anc(n)
        return memo[i]
    for r in rows: anc(r["id"])
    return memo


def past_of(rows):
    A = ancestors(rows)
    return lambda a, b: a in A.get(b, ())


H0 = row("h0")
G1 = [grant("g1a", "w", 1, ("h0",)), grant("g1b", "w", 1, ("h0",))]
R1_AFTER = row("r1", ("g1a", "g1b"))
G2 = [grant("g2a", "w", 2, ("r1",)), grant("g2b", "w", 2, ("r1",))]
# the joiner: d admitted after r1, and w's wrap of epoch 1's key to d names the admission
AD = row("ad", ("r1",))
G1D = grant("g1d", "w", 1, ("ad",))
# one minter's two devices minted epoch 2 each: two keys sharing (g, w, 2)
TWO = [grant("k2b", "w", 2, ("r1",)), grant("k2a", "w", 2, ("r1",))]

# (name, rows, removals, {minter: next epoch}, covering, {(minter, epoch): the row sealed under})
CASES = [
    ("nothing minted: mint first, epoch 1", [H0], [], {"w": 1}, [], {("w", 1): None}),
    ("one mint, no removal held: it covers; the next epoch is 2; the least row id is sealed under",
     [H0] + G1, [], {"w": 2}, [("w", 1)], {("w", 1): "g1a"}),
    ("a removal concurrent with the mint: not in its past, so mint first", [H0] + G1 + [row("r1", ("h0",))], ["r1"],
     {"w": 2}, [], {}),
    ("a removal after the mint: mint first", [H0] + G1 + [R1_AFTER], ["r1"], {"w": 2}, [], {}),
    ("the mint after the removal covers it; the next epoch is 3", [H0] + G1 + [R1_AFTER] + G2, ["r1"], {"w": 3},
     [("w", 2)], {("w", 2): "g2a"}),
    ("the joiner's wrap of epoch 1 names the removal; epoch 1's first rows do not: epoch 1 does not cover it",
     [H0] + G1 + [R1_AFTER, AD, G1D], ["r1"], {"w": 2}, [], {("w", 1): "g1a"}),
    ("one minter's two keys of epoch 2: both cover, the least row id is sealed under",
     [H0] + G1 + [R1_AFTER] + TWO, ["r1"], {"w": 3}, [("w", 2)], {("w", 2): "k2a"}),
    ("another minter's epochs and another room's are not this minter's",
     [H0, grant("g1", "w", 1, ("h0",)), grant("v5", "v", 5, ("h0",)), grant("h9", "w", 9, ("h0",), community="h")],
     [], {"w": 2, "v": 6, "u": 1}, [("v", 5), ("w", 1)], {("w", 1): "g1", ("v", 5): "v5"}),
    ("a removal one minter's mint covers and the other's does not",
     [H0, grant("w1", "w", 1, ("h0",)), row("r1", ("w1",)), grant("v2", "v", 2, ("r1",))], ["r1"], {"w": 2, "v": 3},
     [("v", 2)], {}),
    ("two removals: a mint after one only covers neither set", [H0] + G1 + [row("r1", ("g1a", "g1b")),
     row("r2", ("g1a", "g1b")), grant("g2a", "w", 2, ("r1",))], ["r1", "r2"], {"w": 3}, [], {}),
]


def answer(rows, removals, minters, seals, plant=None, reverse=False):
    grants = [r for r in rows if "epoch" in r]
    if reverse: grants = grants[::-1]
    past = past_of(rows)
    nxt = {m: EP.next_epoch(grants, ROOM, m, plant) for m in minters}
    cov = EP.covering(past, grants, ROOM, removals, plant)
    ms = EP.mints(grants, ROOM)
    seal = {k: (lambda s: s and s["id"])(EP.seal_row(ms.get(k, []), plant)) for k in seals}
    return nxt, cov, seal


def check_cases(plant=None):
    bad = []
    for name, rows, removals, nxt, cov, seal in CASES:
        got = answer(rows, removals, nxt, seal, plant)
        if got != (nxt, cov, seal): bad.append(("case", "%s: got %s" % (name, got)))
        if answer(rows, removals, nxt, seal, plant, reverse=True) != got: bad.append(("order_free", name))
    return bad


START = ("a", "b", "w")
OTHERS = ("c", "d")
BOUND = 6


def histories(n=BOUND):
    """Every history of up to n events from the start, as event lists: ("add", k), ("rm", k), ("write",)."""
    def go(h, members):
        yield h
        if len(h) == n: return
        for k in START + OTHERS:
            if k not in members: yield from go(h + [("add", k)], members | {k})
        for k in sorted(members - {"w"}):
            yield from go(h + [("rm", k)], members - {k})
        yield from go(h + [("write",)], members)
    yield from go([], frozenset(START))


def run(h, plant=None):
    """Play history h with writer w following the duty: the problems found (property names)."""
    rows, grants, removals = [row("h0")], [], []
    holds = {}                 # key -> the keys granted it
    members, gone = set(START), {}      # gone: k -> the removal row of its last end, while it stays out
    last = "h0"
    current = None             # w's current key: (minter, epoch, sealing row id)
    mints_since = True         # no epoch yet, or a removal held since the last mint
    bad = []
    n = 0

    def add(r):
        nonlocal last
        rows.append(r)
        last = r["id"]

    def mint():
        nonlocal current
        e = EP.next_epoch(grants, ROOM, "w", plant)
        ids = []
        for k in sorted(members):
            g = grant("g%d%s" % (e, k), "w", e, (last,))
            grants.append(g); rows.append(g); ids.append(g["id"])
            holds.setdefault(("w", e), set()).add(k)
        current = ("w", e)
        return ids
    for ev in h:
        n += 1
        if ev[0] == "add":
            k = ev[1]
            members.add(k); gone.pop(k, None)
            add(row("e%d" % n, (last,)))
            if current is not None:             # wrap the current epoch's key to the joiner
                g = grant("g%d%s_%d" % (current[1], k, n), "w", current[1], (last,))
                grants.append(g); add(g)
                holds[current].add(k)
        elif ev[0] == "rm":
            k = ev[1]
            members.discard(k)
            add(row("e%d" % n, (last,)))
            removals.append(last); gone[k] = last
            mints_since = True
        else:
            past = past_of(rows)
            cov = [e for (m, e) in EP.covering(past, grants, ROOM, removals, plant) if m == "w"]
            minted = not cov
            if minted:
                ids = mint()
                add(row("e%d" % n, tuple(ids)))
                key = current
            else:
                key = ("w", max(cov))
                if EP.seal_row(EP.mints(grants, ROOM)[key], plant) is None: bad.append("no_row")
                add(row("e%d" % n, (last,)))
            if minted != mints_since: bad.append("no_spare")
            mints_since = False
            current = key
            for k in gone:
                if k in holds.get(key, ()): bad.append("forward")
    return bad


def check(plant=None):
    problems = check_cases(plant)
    n = 0
    for h in histories():
        n += 1
        for p in sorted(set(run(h, plant))):
            problems.append((p, " ".join("-".join(e) for e in h)))
    return n, problems


def fixture():
    """Part 1 for the crate (tests/epoch.rs): each case's rows, the removals held and the answers."""
    out = []
    for name, rows, removals, nxt, cov, seal in CASES:
        out.append({"name": name, "community": ROOM,
                    "rows": [{"id": r["id"], "names": list(r["names"]),
                              "grant": None if "epoch" not in r else
                              {"community": r["community"], "minter": r["minter"], "epoch": r["epoch"]}} for r in rows],
                    "removals": list(removals), "next": dict(nxt), "covering": [list(k) for k in cov],
                    "seal": [{"minter": m, "epoch": e, "row": s} for (m, e), s in sorted(seal.items())]})
    return {"cases": out}


PLANTS = ("mint_any_row", "next_any_minter", "seal_greatest")


def main():
    n, problems = check()
    for p, where in problems[:20]:
        print("%s: %s" % (p, where))
    caught = 0
    for plant in PLANTS:
        _, b = check(plant)
        ok = bool(b)
        caught += ok
        print("  plant %-16s %s (%s)" % (plant, "caught" if ok else "NOT CAUGHT", ", ".join(sorted({p for p, _ in b}))))
        if not ok: problems.append(("plant", plant))
    print("RESULT: %s: %d cases, %d histories to %d events, 3 properties; %d of %d planted breaks caught"
          % ("ok" if not problems else "FAIL", len(CASES), n, BOUND, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
