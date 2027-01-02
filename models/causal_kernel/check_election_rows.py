#!/usr/bin/env python3
"""
check_election_rows.py: this model read against the rules author's own small model of the election's rows
(CIRISConstitution formal/moderator_election/election_rows.py at 53f85465, CC 4.5.13, CC 4.5.4; expected answers E1 to E9).

The author's model takes a room of one to three persons and, for it, who left, each person's ranking or none, one ballot
that names another election, one decline placed before, beside or after the acceptance, and one row the acceptance's set leaves
out; it says whom the count seats. Here each such world is written as rows (a founding record, the last holder's lay-down, the
resignations, the ballots, the decline, the window by A, and one acceptance by each person in turn over the set), read by the
seat rule, and the person the rows seat must be the one the author's model seats, and nobody where it seats nobody.

All 2,893 worlds of rooms of one and two persons are read, and a fixed sample of the 1,613 of three (seed 7). A world whose
omitted row is a ballot that names another election is skipped: that row is no row of the election, which the author's model
does not tell from an omitted one. The functions `subsets`, `irv`, `count`, `seat` and `worlds` below are the author's, as
they stand there, apart from the planted errors (a world is read with none).

    python3 -I check_election_rows.py      exit 1 on any difference
"""
import itertools
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import election_fixtures as FX  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
from election_fixtures import E0, room, LM, window, eid, answers  # noqa: E402

# ---- the author's model (transcribed) ----------------------------------------------------------------------------------
def subsets(xs, upto=None):
    xs = list(xs)
    upto = len(xs) if upto is None else upto
    return map(frozenset, itertools.chain.from_iterable(itertools.combinations(xs, k) for k in range(upto + 1)))


def irv(bs, cands):
    """Instant runoff; a tie for weakest seats nobody."""
    cands = set(cands)
    while cands:
        tops, n = {}, 0
        for r in bs:
            r = [c for c in r if c in cands]
            if r:
                tops[r[0]] = tops.get(r[0], 0) + 1
                n += 1
        if n == 0:
            return None
        for c, v in tops.items():
            if 2 * v > n:
                return c
        low = min(tops.get(c, 0) for c in cands)
        weakest = [c for c in cands if tops.get(c, 0) == low]
        if len(weakest) != 1:
            return None
        cands -= set(weakest)
    return None


def count(w, plant=None):
    """Who the count over the acceptance's set yields, or None. Ballots: p -> (ranks, names_this_id)."""
    roster, ballots, left, declined, omitted = w
    live = roster if plant == 'leaver_votes' else roster - left
    struck = {p for p, rel in declined.items() if rel == 'before'}
    if plant == 'decline_lost':
        struck = set()
    voters = live - (struck if plant == 'decliner_no_vote' else set())
    bs = [tuple(r for r in ranks if r in live) for p, (ranks, same) in ballots.items()
          if p in voters and p != omitted and (same or plant == 'any_id')]
    n = len(roster) if plant == 'floor_named' else len(roster - left)
    floor = 2 if plant == 'floor_two' else min(2, n)
    if n == 0 or len(bs) < max(floor, 1):
        return None
    return irv(bs, live - struck)


def seat(w, plant=None):
    roster, ballots, left, declined, omitted = w
    if omitted is not None and plant != 'omit_ok':
        return None                                   # E8: the set is not closed over its past
    win = count(w, plant)
    if win is None:
        return None
    rel = declined.get(win)
    if rel == 'concurrent' and plant != 'concurrent_seats':
        return None                                   # contested: neither counts
    return win                                        # rel == 'after' concludes nothing (unless planted)


def worlds(maxn=3):
    for n in range(1, maxn + 1):
        roster = frozenset(range(n))
        rank_opts = [None] + [r for k in (1, 2) for r in itertools.permutations(range(n), k)]
        for left in subsets(roster, n - 1):
            for ranks in itertools.product(rank_opts, repeat=n):
                for other in [None] + [p for p in range(n) if ranks[p]]:
                    ballots = {p: (r, p != other) for p, r in enumerate(ranks) if r}
                    for dec in subsets(roster, 1):
                        for rel in (('before', 'concurrent', 'after') if dec else (None,)):
                            for omitted in [None] + list(ballots):
                                yield (roster, ballots, left, {p: rel for p in dec}, omitted)


# ---- this model, over the same world -------------------------------------------------------------------------------------
def rows_of(w, cand):
    """The world as rows, with `cand` signing the acceptance (persons 0, 1, 2 are keys A, B, C)."""
    roster, ballots, left, declined, omitted = w
    ks = "ABC"[:len(roster)]
    rows = [room(len(roster)), LM]
    for p in sorted(left):
        rows.append(ST.resignation("r" + ks[p], ks[p], "g", ("g",), names=("lm",)))
    bids = {}
    for p, (ranks, same) in sorted(ballots.items()):
        b = FX.ballot("b" + ks[p], ks[p], tuple(ks[r] for r in ranks), of=E0 if same else eid("zz"))
        rows.append(b)
        bids[p] = b["id"]
    sset = [bids[p] for p, (ranks, same) in sorted(ballots.items()) if same] + ["r" + ks[p] for p in sorted(left)]
    extra = ()
    for p, rel in declined.items():
        d = FX.decline("d" + ks[p], ks[p], names=("lm",) if rel != "after" else ("acc",))
        rows.append(d)
        if rel == "before": sset.append(d["id"])
    if omitted is not None:
        sset = [i for i in sset if i != bids[omitted]]
        extra = (bids[omitted],)
    return rows + [FX.accept("acc", ks[cand], tuple(sset), extra=extra)] + window()


def seated(w):
    ks = "ABC"[:len(w[0])]
    return [c for c in sorted(w[0]) if answers(rows_of(w, c), [(ks[c], "moderate", True)])[0]]


def main():
    t0 = time.time()
    problems, n = [], 0
    small = [w for w in worlds(2)]
    big = [w for w in worlds(3) if len(w[0]) == 3]
    sample = random.Random(7).sample(big, 2000)
    for w in small + sample:
        roster, ballots, left, declined, omitted = w
        if omitted is not None and not ballots[omitted][1]: continue
        n += 1
        want = seat(w)
        got = seated(w)
        if got != ([] if want is None else [want]):
            problems.append("author %s, rows %s: %s" % (want, got, w))
    for p in problems[:20]:
        print(p)
    print("RESULT: %s: %d worlds of rooms of one to three persons, the author's model and the rows agree on each (%.0fs)"
          % ("ok" if not problems else "%d problems" % len(problems), n, time.time() - t0))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
