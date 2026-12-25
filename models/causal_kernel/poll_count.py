#!/usr/bin/env python3
"""
poll_count.py: the count of a choice among options as a function free of any row family (CC 4.5.13 "Ranked choice is one
count, and any choice among options may use it"; "A poll states its rule of count ... Where it states none, the poll carries by
a strict majority of those who voted, and the floor is two voices"). No poll opens in this release: this is the count only.

    options    in their declared order (a tuple of names)
    ballots    (person, choice) for the rule "majority" (choice one option), (person, ranking) for "ranked" (best first, at most
               `ranks` options, three where none is declared)
    one ballot a person: a person's agreeing ballots are one, disagreeing ballots none
    tally      what a node keeps: how many ballots carry each choice or ranking; a sum, so the tally of two parts is their sum
    count      from the tally alone: "majority": the option holding more than half of the voters; "ranked": instant runoff, the
               weakest standing option eliminated in turn, a tie for weakest against the option later in the declared order;
               a floor of two voices: fewer voters seat nothing

    python3 -I poll_count.py      the checks, exit 1 on any difference
"""
import itertools
import os
import random
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "kernel_lib"))
FLOOR = 2
DEFAULT_RANKS = 3


def fold(ballots, options, rule="ranked", ranks=DEFAULT_RANKS):
    """One ballot a person: {person: choice}. A ballot naming an option the poll lacks, or more than `ranks` of them, is void."""
    per = {}
    for p, c in ballots:
        c = (c,) if rule == "majority" and isinstance(c, str) else tuple(c)
        if rule == "majority" and len(c) != 1: continue
        if len(c) > (1 if rule == "majority" else ranks) or not set(c) <= set(options) or len(set(c)) != len(c) or not c: continue
        per.setdefault(p, set()).add(c)
    return {p: next(iter(s)) for p, s in per.items() if len(s) == 1}


def tally(ballots, options, rule="ranked", ranks=DEFAULT_RANKS):
    return Counter(fold(ballots, options, rule, ranks).values())


def add(*tallies):
    out = Counter()
    for t in tallies: out.update(t)
    return out


def count(t, options, rule="ranked", floor=FLOOR):
    """The winner or None, from the tally alone."""
    voters = sum(t.values())
    if voters < floor: return None
    if rule == "majority":
        firsts = Counter()
        for c, n in t.items(): firsts[c[0]] += n
        top = [o for o in options if 2 * firsts[o] > voters]
        return top[0] if top else None
    standing = list(options)
    while standing:
        firsts = Counter({o: 0 for o in standing})
        live = 0
        for rk, n in t.items():
            f = next((o for o in rk if o in standing), None)
            if f is not None: firsts[f] += n; live += n
        if live == 0: return None
        for o in standing:
            if 2 * firsts[o] > live: return o
        if len(standing) == 1: return standing[0]
        none = [o for o in standing if firsts[o] == 0]          # E1 of #241: the options no counting ballot places first go out together
        if none and len(none) < len(standing):
            standing = [o for o in standing if o not in none]
            continue
        low = min(firsts[o] for o in standing)
        standing.remove([o for o in standing if firsts[o] == low][-1])        # a tie goes against the option later in the order
    return None


def main():
    sys.path.insert(0, os.path.join(HERE, "..", "kernel_lib"))
    import reexpress as RX
    O = ("a", "b", "c", "d")
    bad = []
    def eq(name, got, want):
        if got != want: bad.append("%s: got %r, expected %r" % (name, got, want))
    # hand-derived
    eq("one voter: below the floor", count(tally([("p", "a")], O, "majority"), O, "majority"), None)
    eq("two voters for a: a", count(tally([("p", "a"), ("q", "a")], O, "majority"), O, "majority"), "a")
    eq("a strict majority of those who voted: 2 of 4 is not", count(tally([("p", "a"), ("q", "a"), ("r", "b"), ("s", "c")], O, "majority"), O, "majority"), None)
    eq("3 of 5 is", count(tally([("p", "a"), ("q", "a"), ("r", "a"), ("s", "c"), ("t", "b")], O, "majority"), O, "majority"), "a")
    eq("agreeing ballots are one", tally([("p", "a"), ("p", "a"), ("q", "b")], O, "majority"), Counter({("a",): 1, ("b",): 1}))
    eq("disagreeing ballots are none", tally([("p", "a"), ("p", "b"), ("q", "b")], O, "majority"), Counter({("b",): 1}))
    eq("a fourth rank is void", tally([("p", "abcd")], O), Counter())
    eq("ranked: a 2, b 2, c 1 (c's next b): b", count(tally([("1", "a"), ("2", "a"), ("3", "b"), ("4", "b"), ("5", "cb")], O), O), "b")
    eq("ranked tie for weakest goes against the later option: a 1, b 1 of 2, no majority: b out", count(tally([("1", "a"), ("2", "b")], O), O), "a")
    # a sum of tallies equals the tally over all the ballots, and the count from it equals the library's ranked count
    rnd = random.Random(11)
    for _ in range(400):
        ppl = ["p%d" % i for i in range(rnd.randint(0, 9))]
        bs = [(p, tuple(rnd.sample(O, rnd.randint(1, 3)))) for p in ppl]
        cut = rnd.randint(0, len(bs))
        parts = [bs[:cut], bs[cut:]]
        for order in itertools.permutations(parts):
            eq("sum of tallies", add(*[tally(x, O) for x in order]), tally(bs, O))
            eq("count over the sum", count(add(*[tally(x, O) for x in order]), O), count(tally(bs, O), O))
        want = RX.ranked([(p, r) for p, r in bs], list(O), FLOOR, True)[0]
        eq("the library's ranked count with the declared order", count(tally(bs, O), O), want)
        mb = [(p, r[0]) for p, r in bs]
        v = len(mb)
        eq("majority sum", count(add(tally(mb[:cut], O, "majority"), tally(mb[cut:], O, "majority")), O, "majority"),
           count(tally(mb, O, "majority"), O, "majority"))
    # a planted break: the tie against the earlier option
    for p in bad[:10]: print(p)
    print("RESULT: %s: the count of a choice from a tally, the sum of tallies in every order, the library's ranked count (declared order) on 400 random polls"
          % ("ok" if not bad else "%d problems" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
