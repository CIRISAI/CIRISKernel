#!/usr/bin/env python3
"""ROUTE_PLACEMENT.md against route_place.py: a case for each sentence of CC 3.3.6.2 "Which route is in force" and "What a reader dials", every small world (two placements, up to four
route rows of one occurrence, one end, every set held) against the invariants, and planted breaks, each caught by a failing case.

    python3 -I check_route_place.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import route_row as RR  # noqa: E402
import route_place as RP  # noqa: E402

N, X = RR.N, RR.X
P, Q = "P", "Q"


def pr(id, place, names=(), dest=None, beside=(), at=0, target=None, **kw):
    """A route row at `place` (None: no `cohort_scope`); a supersession where `target` is given. The destination is its id unless stated."""
    r = RR.row(id, "supersedes" if target else "route", names=names, target=target, **kw)
    r.update(place=place, dest=dest or "d" + id, beside=tuple(beside), at=at)
    return r


def ev(id, names=(), concludes=True, waits=None, signer=X):
    return RR.ev(id, N, names=names, concludes=concludes, waits=waits, signer=signer)


def wd(id, target):
    return RR.wd(id, target)


# (name, rows, {placement: answer}, candidates as [(dest, ids)], may_try as [ids] or None not asked, params)
IF = lambda i: ("in_force", i)
NONE = ("none",)
CASES = [
    ("one row: in force at its placement, nothing at another", [pr("a", P)], {P: IF("a"), Q: NONE}, [("da", ["a"])], [], {}),
    ("a row replaces the row it names there, under refs.head as well", [pr("a", P), pr("b", P, ("a",))], {P: IF("b")}, [("db", ["b"])], [], {}),
    ("and each row those replace", [pr("a", P), pr("b", P, ("a",)), pr("c", P, ("b",))], {P: IF("c")}, [("dc", ["c"])], [], {}),
    ("two unreplaced rows there that each carry a route are contested", [pr("a", P), pr("b", P)], {P: ("contested", ["a", "b"])}, [], [("da", ["a"]), ("db", ["b"])], {}),
    ("a row there that names both settles it", [pr("a", P), pr("b", P), pr("c", P, ("a", "b"))], {P: IF("c")}, [("dc", ["c"])], [], {}),
    ("only one left settles it: a withdrawal of one", [pr("a", P), pr("b", P), wd("w", "a")], {P: IF("b")}, [("db", ["b"])], [], {}),
    ("naming a row at another placement replaces nothing", [pr("a", P), pr("b", Q, ("a",), at=5)], {P: IF("a"), Q: IF("b")}, [("db", ["b"]), ("da", ["a"])], [], {}),
    ("across placements a row replaces another where it supersedes it by name, under refs.target", [pr("a", P), pr("b", Q, ("a",), target="a")], {P: NONE, Q: IF("b")}, [("db", ["b"])], [], {}),
    ("a chain through another placement replaces nothing across it", [pr("a", P), pr("b", Q, ("a",)), pr("c", P, ("b",))], {P: ("contested", ["a", "c"]), Q: IF("b")}, [("db", ["b"])], [], {}),
    ("an older row held and not the rows between it and the newest: undecided until held", [pr("a", P), pr("e", P, ("d",))], {P: ("undecided", "d")}, [], [("da", ["a"]), ("de", ["e"])], {}),
    ("the newest and the one it names held, not the one that names: in force (CC 3.3.6.2; in_force since 0.15.0)", [pr("d", P, ("c",)), pr("e", P, ("d",))], {P: IF("e")}, [("de", ["e"])], [], {}),
    ("a supersession whose target is not held is not waited for: it may be another placement's", [pr("a", P), pr("b", P, ("z",), target="z")], {P: ("contested", ["a", "b"])}, [], [("da", ["a"]), ("db", ["b"])], {}),
    ("a row withdrawn is gone, and what it replaced stays replaced", [pr("a", P), pr("b", P, ("a",)), wd("w", "b")], {P: NONE}, [], [], {}),
    ("a row past its valid_until is gone, and what it replaced stays replaced", [pr("a", P), pr("b", P, ("a",), expired=True)], {P: NONE}, [], [], {}),
    ("a revocation of the key ends its route at every placement", [pr("a", P), pr("b", Q)], {P: NONE, Q: NONE}, [], [], {"key_state": "revoked"}),
    ("an eviction that has landed ends every route row without it in its past, at every placement", [pr("a", P), pr("b", Q), ev("e")], {P: NONE, Q: NONE}, [], [], {}),
    ("a row that has the eviction in its past stands", [pr("a", P), ev("e"), pr("b", P, ("e",))], {P: IF("b")}, [("db", ["b"])], [], {}),
    ("an eviction not landed ends nothing", [pr("a", P), ev("e", concludes=False)], {P: IF("a")}, [("da", ["a"])], [], {}),
    ("an eviction whose landing waits: undecided at each placement it may reach", [pr("a", P), pr("b", Q), ev("e", concludes=False, waits="z")], {P: ("undecided", "z"), Q: ("undecided", "z")}, [], [], {}),
    ("undecided at one placement holds back no other", [pr("a", P), pr("e", P, ("d",)), pr("b", Q)], {P: ("undecided", "d"), Q: IF("b")}, [("db", ["b"])], [], {}),
    ("contested at one placement holds back no other", [pr("a", P), pr("b", P), pr("c", Q)], {P: ("contested", ["a", "b"]), Q: IF("c")}, [("dc", ["c"])], [], {}),
    ("rows that state one destination and the same keys beside it are one candidate", [pr("a", P, dest="D", beside=("k",)), pr("b", Q, dest="D", beside=("k",))], {P: IF("a"), Q: IF("b")}, [("D", ["a", "b"])], [], {}),
    ("the same destination with other keys beside it is another candidate", [pr("a", P, dest="D", beside=("k",), at=1), pr("b", Q, dest="D", beside=("j",), at=2)], {P: IF("a"), Q: IF("b")}, [("D", ["b"]), ("D", ["a"])], [], {}),
    ("the candidate whose row states the latest instant comes first", [pr("a", P, at=5), pr("b", Q, at=9), pr("c", "R", at=7)], {P: IF("a"), Q: IF("b"), "R": IF("c")}, [("db", ["b"]), ("dc", ["c"]), ("da", ["a"])], [], {}),
    ("no instant puts one row in force over another at a placement", [pr("a", P, at=9), pr("b", P, at=1)], {P: ("contested", ["a", "b"])}, [], [("da", ["a"]), ("db", ["b"])], {}),
    ("where a route is undecided at one placement and none is in force at any: the rows it does not know to be replaced, under their own name", [pr("a", P), pr("e", P, ("d",), at=3)], {P: ("undecided", "d")}, [], [("de", ["e"]), ("da", ["a"])], {}),
    ("nothing may be tried where a route is in force at another placement", [pr("a", P), pr("b", P), pr("c", Q)], {P: ("contested", ["a", "b"]), Q: IF("c")}, [("dc", ["c"])], [], {}),
    ("a row an eviction it holds may end is not tried", [pr("a", P), pr("b", P), ev("e", concludes=False, waits="z")], {P: ("undecided", "z")}, [], [], {}),
    ("a row known to be replaced is not tried", [pr("a", P), pr("b", P, ("a",)), pr("c", P), pr("d", P, ("c",), target="c"), pr("f", P)], {P: ("contested", ["b", "d", "f"])}, [], [("db", ["b"]), ("dd", ["d"]), ("df", ["f"])], {}),
    ("a row that states no cohort_scope is placed nowhere", [pr("a", None)], {}, [], [], {}),
    ("and it is read at no placement beside a row that states one", [pr("a", P), pr("n", None)], {P: IF("a")}, [("da", ["a"])], [], {}),
    ("a seated serve node's route is read from its binding and from no placement", [pr("a", None)], {}, [("da", ["a"])], [], {"pinned": "a"}),
]
# placements asked of every case: those in the expected answers; pinned: the seat's binding


def run(rows, exp, params):
    kw = {k: v for k, v in params.items() if k != "pinned"}
    got = {p: RP.at_placement(rows, N, p, **kw) for p in exp}
    return got, RP.candidates(rows, N, pinned=params.get("pinned"), **kw), RP.may_try(rows, N, pinned=params.get("pinned"), **kw)


def fmt(c):
    return [(x["dest"], x["ids"]) for x in c]


def problems():
    bad = []
    for name, rows, exp, cand, mt, params in CASES:
        orders = [rows, rows[::-1]] + ([rows[1:] + rows[:1]] if len(rows) > 2 else [])
        for o in orders:
            got, c, m = run(o, exp, params)
            for p, a in exp.items():
                if got[p] != a:
                    bad.append((name, "placement " + p, got[p], a)); break
            if fmt(c) != cand: bad.append((name, "candidates", fmt(c), cand))
            if fmt(m) != mt: bad.append((name, "may_try", fmt(m), mt))
    return bad


# ---- the small worlds ----------------------------------------------------------------------------------------------------------------
def worlds():
    """Every world of up to four rows of one occurrence at two placements: each row names any earlier rows (and supersedes the first it names, or not), and one end."""
    out = []
    ids = ["r1", "r2", "r3", "r4"]
    for n in (2, 3, 4):
        for places in itertools.product((P, Q), repeat=n):
            names_opts = [[()]] + [[tuple(c) for k in range(len(ids[:i]) + 1) for c in itertools.combinations(ids[:i], k)] for i in range(1, n)]
            for names in itertools.product(*[names_opts[i] for i in range(n)]):
                for sup in (0, 1):
                    rows = []
                    for i in range(n):
                        t = names[i][0] if sup and names[i] else None
                        rows.append(pr(ids[i], places[i], names[i], target=t, at=i))
                    for end in (None, "ev", "evw", "wd"):
                        e = None
                        if end == "ev": e = ev("e")
                        elif end == "evw": e = ev("e", concludes=False, waits="z")
                        elif end == "wd": e = wd("w", ids[-1])
                        out.append(rows + ([e] if e else []))
    return out


def ancestors(rows, i, place):
    held = {r["id"]: r for r in rows}
    out, todo = set(), [i]
    while todo:
        x = todo.pop()
        r = held.get(x)
        if r is None or r.get("place") != place:
            continue
        for n in r["names"]:
            if n not in out:
                out.add(n); todo.append(n)
    return out


def world_problems(limit=None):
    bad, n = [], 0
    for rows in worlds()[:limit]:
        routes = [r for r in rows if r["kind"] in RR.BINDS]
        ends = [r for r in rows if r["kind"] not in RR.BINDS]
        for k in range(len(routes) + 1):
            for held in itertools.combinations(routes, k):
                held = list(held) + ends
                n += 1
                ans = {p: RP.at_placement(held, N, p) for p in (P, Q)}
                for p in (P, Q):
                    # an answer at one placement never depends on rows of another, except by `refs.target` (or an end): drop the other placement's rows that supersede nothing here
                    other = Q if p == P else P
                    mine = {r["id"] for r in held if r.get("place") == p}
                    drop = [r for r in held if r.get("place") == other and not (r["kind"] == "supersedes" and r["target"] in mine)]
                    if drop:
                        a2 = RP.at_placement([r for r in held if r not in drop], N, p)
                        # (holding a row of another placement can only settle a wait for it: the answer without it is the same or waits on exactly that row)
                        if a2 != ans[p] and not (a2[0] == "undecided" and a2[1] in {r["id"] for r in drop}):
                            bad.append(("independent", [r["id"] for r in held], p, ans[p], a2))
                    # more rows never turn a row X replaced into in force: holding one more route row
                    for extra in routes:
                        if extra in held: continue
                        more = RP.at_placement(held + [extra], N, p)
                        if ans[p][0] == "in_force" and more[0] == "in_force" and more[1] != ans[p][1]:
                            x = ans[p][1]
                            byid = {r["id"]: r for r in held + [extra]}
                            replaced = x in ancestors(held + [extra], more[1], p) or any(r["kind"] == "supersedes" and r["target"] == x for r in held + [extra]) or x in (
                                r.get("target") for r in held + [extra] if r["kind"] == "withdraws")
                            if not replaced: bad.append(("monotone", [r["id"] for r in held], extra["id"], ans[p], more))
                # undecided at one holds back no other: the candidates hold the other's route where it is in force
                c = {r for x in RP.candidates(held, N) for r in x["ids"]}
                for p in (P, Q):
                    if ans[p][0] == "in_force" and ans[p][1] not in c: bad.append(("candidate", [r["id"] for r in held], p, ans[p]))
    return bad, n


def enc_a(a):
    """An answer as the fixture writes it: its kind and its ids."""
    k = a[0]
    return {"kind": k, "ids": [] if k == "none" else list(a[1]) if k == "contested" else [a[1]]}


def enc_c(c):
    return [{"dest": x["dest"], "beside": list(x["beside"]), "ids": x["ids"], "at": x["at"]} for x in c]


def fixture():
    """The cases, and every world of up to three rows in every held set, for the crate (tests/route.rs, `route_place.json`)."""
    assert not problems() and not world_problems(0)[0]
    out = []
    for name, rows, exp, cand, mt, params in CASES:
        got, c, m = run(rows, exp, params)
        out.append({"name": name, "rows": rows, "key_state": params.get("key_state", "live"), "pinned": params.get("pinned"),
                    "places": {p: enc_a(a) for p, a in got.items()}, "candidates": enc_c(c), "may_try": enc_c(m)})
    sets = []
    for rows in worlds():
        if len([r for r in rows if r["kind"] in RR.BINDS]) > 3: continue
        routes = [r for r in rows if r["kind"] in RR.BINDS]
        ends = [r for r in rows if r["kind"] not in RR.BINDS]
        held_sets = []
        for k in range(len(routes) + 1):
            for held in itertools.combinations(routes, k):
                h = list(held) + ends
                held_sets.append({"held": [r["id"] for r in h], "P": enc_a(RP.at_placement(h, N, P)), "Q": enc_a(RP.at_placement(h, N, Q)),
                                  "candidates": enc_c(RP.candidates(h, N)), "may_try": enc_c(RP.may_try(h, N))})
        sets.append({"rows": rows, "sets": held_sets})
    return {"source": "models/causal_kernel/check_route_place.py", "cases": out, "worlds": sets}


PLANTS = ("placement_unread", "across_names", "target_unread", "contest_least", "undecided_blocks_all", "order_by_id", "same_dest_two", "may_try_while_in_force",
          "may_try_evicted", "may_try_replaced", "no_scope_read", "revoked_unread")
RR_PLANTS = ("expired_counts", "replacer_must_stand", "withdrawn_stands", "eviction_unread", "waits_unread")


def main():
    bad = problems()
    wb, n = world_problems()
    bad += wb
    for b in bad[:20]: print("DIFF", b)
    missed = 0
    for mod, names in ((RP, PLANTS), (RR, RR_PLANTS)):
        for p in names:
            mod.MUT.add(p)
            try: hit = problems() or world_problems(400)[0]
            finally: mod.MUT.discard(p)
            print("  plant %-24s %s" % (p, "caught: " + str(hit[0][0]) if hit else "NOT CAUGHT"))
            missed += not hit
    t = len(PLANTS) + len(RR_PLANTS)
    print("RESULT: %s: %d cases, %d worlds read in every held set, %d of %d planted breaks caught" % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES), n, t - missed, t))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
