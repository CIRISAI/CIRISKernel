#!/usr/bin/env python3
"""
check_epoch.py: a room's content epochs on day one, with no MLS (epoch.py; the crate's `epoch` module).

Part 1. Cases, each a hand-written answer over a few rows: the next epoch of a minter (a device) in a room, the count
of its own mints plus one with whether its series is regular (CC 2.7.8; the same in every order of the rows), and the
key a writer seals under: its own current mint where that covers every removal it holds, else none (mint first;
CC 4.4.3.22).

Part 2. Writers that follow the duty, over every history to a bound. One room; its members start as a, w1 and w2, two
writing devices, each its own minter, and c and d may join. A history is a chain of rows, each naming the one before:
an admission of a key not seated, a removal of a seated key other than a writer, or a write by w1 or by w2. At a write
the writer seals under its own current mint where it covers every removal held (epoch.seal_under); where it does not,
it mints epoch.next_epoch, one grant row to each member, first. At an admission each writer with a key wraps its current
key to the joiner: one grant row of that epoch, naming the admission (an admission never rotates). Properties:
    forward     no write after a removal of k (k not admitted again since) is sealed under a key granted to k: once a
                member leaves, later content is under a key that member was never granted (CC 5.1, CC 4.4.3.22)
    no_spare    a writer mints exactly where it has no key yet or a removal is held since its own last mint: the epoch
                rotates on a removal and never on an admission (CC 4.4.3.10)
    regular     every writer's series is 1..n: the count and the greatest agree
    own         a writer seals under its own key only (CC 3.3.2: the sealer is the minter)
    order_free  every answer of Part 1 is the same with the grant rows in reverse order

Each history is played twice: the writers ask seal_under over the removals they hold, and seal_entitled over who got the key (CC 4.4.3.10,
CC 4.4.3.22; there `no_spare` is: a mint exactly where the current key reached a key that is no member now).

Planted breaks (epoch.py's `plant`):
    due_first_row     only the first row of a mint is read for whom its key reached
    due_unknown_ok    a recipient the row does not say is read as entitled
    seal_older_mint   a writer goes back to an older epoch that nobody left
    mint_any_row      a mint covers a removal in the past of any one of its rows: the joiner's wrap of an old epoch makes
                      it cover a removal its first rows did not have, and a writer seals under a key the removed member
                      holds
    next_any_minter   the next epoch counted over every minter's mints of the room
    next_by_greatest  the next epoch read as the greatest held plus one, not the count
    seal_any_mint     a writer seals under another minter's covering key

The crate replays Part 1 (tools/kernel_fixtures.py writes epoch.json; tests/epoch.rs).

    python3 -I check_epoch.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import epoch as EP  # noqa: E402

ROOM = "g"


def row(i, names=()):
    return {"id": i, "names": tuple(names)}


def grant(i, minter, epoch, names=(), community=ROOM, to=None):
    return {"id": i, "names": tuple(names), "community": community, "minter": minter, "epoch": epoch, "recipient": to}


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

# (name, rows, removals, {minter: (next epoch, regular)}, {minter: the key it seals under, or None: mint first})
CASES = [
    ("nothing minted: mint first, epoch 1", [H0], [], {"w": (1, True)}, {"w": None}),
    ("one mint, no removal held: the writer seals under it; the next epoch is 2",
     [H0] + G1, [], {"w": (2, True)}, {"w": ("w", 1)}),
    ("a removal concurrent with the mint: not in its past, so mint first", [H0] + G1 + [row("r1", ("h0",))], ["r1"],
     {"w": (2, True)}, {"w": None}),
    ("a removal after the mint: mint first", [H0] + G1 + [R1_AFTER], ["r1"], {"w": (2, True)}, {"w": None}),
    ("the mint after the removal covers it; the next epoch is 3", [H0] + G1 + [R1_AFTER] + G2, ["r1"],
     {"w": (3, True)}, {"w": ("w", 2)}),
    ("the joiner's wrap of epoch 1 names the removal; epoch 1's first rows do not: epoch 1 does not cover it",
     [H0] + G1 + [R1_AFTER, AD, G1D], ["r1"], {"w": (2, True)}, {"w": None}),
    ("another minter's epochs and another room's are not this minter's; v's series (5 alone) is irregular",
     [H0, grant("g1", "w", 1, ("h0",)), grant("v5", "v", 5, ("h0",)), grant("h9", "w", 9, ("h0",), community="h")],
     [], {"w": (2, True), "v": (2, False), "u": (1, True)}, {"w": ("w", 1), "v": ("v", 5), "u": None}),
    ("a removal v's mint covers and w's does not: w mints first, it never seals under v's key",
     [H0, grant("w1", "w", 1, ("h0",)), row("r1", ("w1",)), grant("v1", "v", 1, ("r1",))], ["r1"],
     {"w": (2, True), "v": (2, True)}, {"w": None, "v": ("v", 1)}),
    ("two removals: a mint after one only does not cover both", [H0] + G1 + [row("r1", ("g1a", "g1b")),
     row("r2", ("g1a", "g1b")), grant("g2a", "w", 2, ("r1",))], ["r1", "r2"], {"w": (3, True)}, {"w": None}),
    ("a removal of the minter concurrent with its mint: the mint does not cover it, the writer mints first (CC 3.3.2, out of "
     "force from the eviction's head on)", [H0, grant("g1a", "w", 1, ("h0",)), row("ev", ("h0",))], ["ev"], {"w": (2, True)},
     {"w": None}),
    ("a removal in a mint's own past is covered", [H0, row("ev", ("h0",)), grant("g1a", "w", 1, ("ev",))], ["ev"], {"w": (2, True)},
     {"w": ("w", 1)}),
    ("a gap in w's series (1 and 3): the next epoch follows the count (3, a number held), reported irregular; its "
     "current key is epoch 3", [H0, grant("a1", "w", 1, ("h0",)), grant("a3", "w", 3, ("a1",))], [],
     {"w": (3, False)}, {"w": ("w", 3)}),
]


def W(i, minter, epoch, to, community=ROOM):
    return grant(i, minter, epoch, ("h0",), community, to)


def F(i, signer, to, ok=True, epoch=1, minter="w"):
    """A row of `minter`'s mint signed by another key: a forward (ok), or a row that concluded nothing."""
    return dict(W(i, minter, epoch, to), signer=signer, concluded=ok)


# who got the key (CC 4.4.3.10, 4.4.3.22): (name, grants, the keys entitled now, {minter: the key it seals under, or None: mint first})
E1 = [W("g1a", "w", 1, "a"), W("g1b", "w", 1, "b")]
ENTITLED = [
    ("nothing minted: mint first", [], "abw", {"w": None}),
    ("every key it was wrapped to is entitled: no rotation", E1, "abw", {"w": ("w", 1)}),
    ("b is not entitled any more: mint first", E1, "aw", {"w": None}),
    ("the last row's key is the one not entitled", E1, "bw", {"w": None}),
    ("the next epoch reached the entitled keys only", E1 + [W("g2a", "w", 2, "a")], "aw", {"w": ("w", 2)}),
    ("a key that is entitled again: nothing is due (it holds what it was given while it was)", E1, "abw", {"w": ("w", 1)}),
    ("a key that joined has no row yet: an admission never rotates", E1, "abcw", {"w": ("w", 1)}),
    ("a wrap of the epoch to a later joiner that has left since: the epoch reached it", E1 + [W("g1c", "w", 1, "c")], "abw", {"w": None}),
    ("a recipient the row does not say: mint first", E1 + [W("g1c", "w", 1, None)], "abw", {"w": None}),
    ("the greatest epoch is the one read: an older one that nobody left is no key to go back to",
     [W("g1a", "w", 1, "a"), W("g2a", "w", 2, "a"), W("g2b", "w", 2, "b")], "aw", {"w": None}),
    ("another minter's wrap and another room's say nothing of this one's",
     E1 + [W("v1", "v", 1, "x"), W("h1", "w", 7, "x", community="h")], "abwv", {"w": ("w", 1), "v": None}),
    # a key that was passed on (CC 3.3.2, "A holder forwards a key to its own voice"): a row of the mint by another signer
    ("the minter itself is not entitled any more: mint first", E1, "ab", {"w": None}),
    ("b passed the key on to its other device c, and both are there", E1 + [F("f1", "b", "c")], "abcw", {"w": ("w", 1)}),
    ("... and c is off the list now: it has the key, mint first", E1 + [F("f1", "b", "c")], "abw", {"w": None}),
    ("... and on by c to d, which is off: mint first", E1 + [F("f1", "b", "c"), F("f2", "c", "d")], "abcw", {"w": None}),
    ("c, who never had the key as far as the rows say, names an outsider in w's mint: the row concludes nothing and is no row of it",
     E1 + [F("f1", "c", "z", ok=False)], "abcw", {"w": ("w", 1)}),
    ("... and names an epoch w never minted: w's current key is still its own", E1 + [F("f1", "c", "a", ok=False, epoch=9)], "abcw", {"w": ("w", 1)}),
    ("the minter's own row counts though it concluded nothing: it wrapped the key", E1 + [dict(W("g1z", "w", 1, "z"), signer="w", concluded=False)],
     "abw", {"w": None}),
    ("a device that is off writes a row of w's current mint, which reached only entitled keys: nothing is due",
     [W("g2a", "w", 2, "a"), F("f1", "b", "z", epoch=2)], "aw", {"w": ("w", 2)}),
    ("a device that is off names a later epoch in w's name, and the row concluded in its own past: w's current mint is still its own",
     E1 + [F("f1", "b2", "a", epoch=9)], "abw", {"w": ("w", 1)}),
    ("... and where w's own is due, it mints once: the next is its current one", E1 + [F("f1", "b2", "a", epoch=9), W("g2a", "w", 2, "a")], "aw", {"w": ("w", 2)}),
    ("only rows by devices that are off are held of the mint: whom it reached is not known, mint first", [F("f1", "b", "a")], "aw", {"w": None}),
]


def answer(rows, removals, minters, plant=None, reverse=False):
    grants = [r for r in rows if "epoch" in r]
    if reverse: grants = grants[::-1]
    past = past_of(rows)
    nxt = {m: EP.next_epoch(grants, ROOM, m, plant) for m in minters}
    seal = {m: EP.seal_under(past, grants, ROOM, m, removals, plant) for m in minters}
    return nxt, seal


def check_cases(plant=None):
    bad = []
    for name, rows, removals, nxt, seal in CASES:
        ms = sorted(set(nxt) | set(seal))
        got = answer(rows, removals, ms, plant)
        if got != ({m: nxt[m] for m in ms}, {m: seal[m] for m in ms}): bad.append(("case", "%s: got %s" % (name, got)))
        if answer(rows, removals, ms, plant, reverse=True) != got: bad.append(("order_free", name))
    for name, gs, keys, seal in ENTITLED:
        got = {m: EP.seal_entitled(gs, ROOM, m, set(keys), plant) for m in seal}
        if got != seal: bad.append(("case", "%s: got %s" % (name, got)))
        if {m: EP.seal_entitled(gs[::-1], ROOM, m, set(keys), plant) for m in seal} != got: bad.append(("order_free", name))
    return bad


WRITERS = ("w1", "w2")
START = ("a",) + WRITERS
OTHERS = ("c", "d")
BOUND = 6


def histories(n=BOUND):
    """Every history of up to n events from the start: ("add", k), ("rm", k), ("write", w)."""
    def go(h, members):
        yield h
        if len(h) == n: return
        for k in ("a",) + OTHERS:
            if k not in members: yield from go(h + [("add", k)], members | {k})
        for k in sorted(members - set(WRITERS)):
            yield from go(h + [("rm", k)], members - {k})
        for w in WRITERS:
            yield from go(h + [("write", w)], members)
    yield from go([], frozenset(START))


def run(h, plant=None, by_recipient=False):
    """Play history h with each writer following the duty: the problems found (property names). `by_recipient`: a writer asks
    seal_entitled over the members it holds; else seal_under over the removals."""
    rows, grants, removals = [row("h0")], [], []
    holds = {}                 # (minter, epoch) -> the keys granted it
    members, gone = set(START), {}      # gone: k -> the removal row of its last end, while it stays out
    current = {}               # writer -> its current epoch
    due = {w: True for w in WRITERS}     # no key yet, or a removal held since its own last mint
    bad = []
    last = "h0"

    def add(r):
        nonlocal last
        rows.append(r)
        last = r["id"]
    for n, ev in enumerate(h, 1):
        if ev[0] == "add":
            k = ev[1]
            members.add(k); gone.pop(k, None)
            add(row("e%d" % n, (last,)))
            for w in WRITERS:                  # each writer with a key wraps its current key to the joiner
                if w in current:
                    add(grant("g%s.%d.%s.%d" % (w, current[w], k, n), w, current[w], (last,), to=k))
                    grants.append(rows[-1])
                    holds[(w, current[w])].add(k)
        elif ev[0] == "rm":
            k = ev[1]
            members.discard(k)
            add(row("e%d" % n, (last,)))
            removals.append(last); gone[k] = last
            for w in WRITERS: due[w] = True
        else:
            w = ev[1]
            if by_recipient:
                key = EP.seal_entitled(grants, ROOM, w, members, plant)
                due[w] = w not in current or not holds[(w, current[w])] <= members
            else:
                key = EP.seal_under(past_of(rows), grants, ROOM, w, removals, plant)
            minted = key is None
            if minted:
                e, regular = EP.next_epoch(grants, ROOM, w, plant)
                if not regular: bad.append("regular")
                head = last
                for k in sorted(members):
                    g = grant("g%s.%d.%s" % (w, e, k), w, e, (head,), to=k)
                    grants.append(g); rows.append(g)
                    holds.setdefault((w, e), set()).add(k)
                last = rows[-1]["id"]
                add(row("e%d" % n, tuple(g["id"] for g in rows if g.get("minter") == w and g.get("epoch") == e)))
                key = (w, e)
            else:
                add(row("e%d" % n, (last,)))
            if minted != due[w]: bad.append("no_spare")
            due[w] = False
            if key[0] == w: current[w] = key[1]
            else: bad.append("own")             # (a writer seals under its own key only)
            for k in gone:
                if k in holds.get(key, ()): bad.append("forward")
    return bad


def reached(plant=None):
    """Part 3: every set of up to four rows of one mint over the minter w and the devices a, b, c of one voice, every set of entitled keys:
    a rotation is due exactly where a key that has the mint's key is not entitled, and no further row by a key that is not entitled changes the
    answer. Who has the key: the minter, and each key a row names whose signer has it."""
    ks, bad, n = "wabc", [], 0
    pool = [(s, t) for s in ks for t in ks if s != t and t != "w"]
    def have(rows):
        h = {"w"}
        while True:
            more = {t for s, t in rows if s in h} - h
            if not more: return h
            h |= more
    def due(rows, ent):
        h = have(rows)
        gs = [dict(W("r%s%s" % x, "w", 1, x[1]), signer=x[0], concluded=x[0] in h) for x in rows]
        return EP.seal_entitled(gs, ROOM, "w", ent, plant) is None
    for k in range(1, 5):
        for rows in itertools.combinations(pool, k):
            if not any(s == "w" for s, _ in rows): continue        # the minter's own rows are held (the case above: none is, due)
            h = have(rows)
            for m in range(16):
                ent = {x for i, x in enumerate(ks) if m >> i & 1}
                n += 1
                got = due(rows, ent)
                if got != bool(h - ent): bad.append(("reached", "%s entitled %s: due %s" % (rows, sorted(ent), got)))
                if not got and any(due(rows + (x,), ent) for x in pool if x[0] not in ent and x not in rows):
                    bad.append(("asked_by_removed", "%s entitled %s" % (rows, sorted(ent))))
    return n, bad


def check(plant=None):
    problems = check_cases(plant) + reached(plant)[1]
    n = 0
    for h in histories():
        n += 1
        for p in sorted(set(run(h, plant)) | set(run(h, plant, by_recipient=True))):
            problems.append((p, " ".join("-".join(e) for e in h)))
    return n, problems


def fixture():
    """Part 1 for the crate (tests/epoch.rs): each case's rows, the removals held and the answers."""
    out = []
    for name, rows, removals, nxt, seal in CASES:
        out.append({"name": name, "community": ROOM,
                    "rows": [{"id": r["id"], "names": list(r["names"]),
                              "grant": None if "epoch" not in r else
                              {"community": r["community"], "minter": r["minter"], "epoch": r["epoch"]}} for r in rows],
                    "removals": list(removals),
                    "next": {m: {"epoch": e, "regular": reg} for m, (e, reg) in nxt.items()},
                    "seal": {m: None if k is None else list(k) for m, k in seal.items()}})
    reach = [{"name": name, "community": ROOM, "entitled": sorted(keys), "seal": {m: None if k is None else list(k) for m, k in seal.items()},
              "grants": [{f: g[f] for f in ("id", "community", "minter", "epoch", "recipient")} | {"signer": g.get("signer"), "concluded": g.get("concluded", True)} for g in gs]} for name, gs, keys, seal in ENTITLED]
    return {"cases": out, "entitled": reach}


PLANTS = ("mint_any_row", "next_any_minter", "next_by_greatest", "seal_any_mint", "mint_ignores_concurrent",
          "due_first_row", "due_unknown_ok", "seal_older_mint",
          "due_minter_unread", "due_forward_unread", "due_removed_signer_read", "stranger_rows_read", "current_any_signer")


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
    print("RESULT: %s: %d cases, %d histories to %d events, %d sets of a mint's rows with who may have it, 7 properties; %d of %d planted breaks caught"
          % ("ok" if not problems else "FAIL", len(CASES) + len(ENTITLED), n, BOUND, reached()[0], caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
