#!/usr/bin/env python3
"""MLS_ENDED_LEAF.md against mls_ended.py: cases over real rows (the room of check_mls.py), every set of rows held of each line, small random groups against the
definition of the largest set, planted breaks."""
import itertools
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import causal_kernel as CK  # noqa: E402
import check_mls as MC  # noqa: E402
import mls as M  # noqa: E402
import mls_ended as E  # noqa: E402
import seat as ST  # noqa: E402

VA, VB = M.vouch("va", "a", "a", "f", 0, 99), M.vouch("vb", "b", "b", "f", 0, 99)
BASE = MC.BASE + [M.vouch("v%d" % i, "d%d" % i, "p1", "f", 0, 99, ("a3",)) for i in (1, 2, 3)] + [VA, VB]
N = ("addp", "a3")
ALL, NOP, NO3 = ("a", "b", "d1", "d2", "d3"), ("a", "b"), ("a", "b", "d1", "d2")
KPS = [CK.row(k, "key_package", "d2", ()) for k in ("k1", "k2")] + [CK.row("kb", "key_package", "b", ())]


def C(i, who, prev=None, also=(), leaves=ALL, head=("addp",), further=(), cites=(), **kw):
    """A Commit by `who`; it names its head, the Commits it extends and `also` (the ends it has seen)."""
    names = N + tuple(head) + tuple(x for x in (prev,) if x) + tuple(further) + tuple(cites) + tuple(also)
    return CK.row(i, "commit", who, tuple(dict.fromkeys(names)), room="f", head=tuple(head), prev=prev, further=tuple(further), cites=tuple(cites), leaves=leaves,
                  asserted_at=5, digest=0, **kw)


# a further room key that leaves by its own withdrawal (KEY_IN_ROOM.md section 12; CC 3.1.3.2: "Its seat in the voice is ended by the voice's own count or by the
# key's own withdrawal"): p1's roster is a voice (scope `key`), d3 a further key of it, and d3 withdraws its own key:record (C) or the occurrence that seats it (B).
# VOICE replaces the rows S, a1 to a3 (the rows are kept by id)
VOICE = [ST.offer("S", "p1", ("p1",), "key", "@", "self")] + [
    ST.offer(i, sg[0], k, "key", "S", "group", (h,), head=(h,), policy="self_roster_add", counted="key", cosigners=tuple(sg[1:]) + (k,))
    for i, k, sg, h in (("a1", "d1", ("p1",), "S"), ("a2", "d2", ("p1", "d1"), "a1"), ("a3", "d3", ("p1", "d1"), "a2"))] + [
    ST.offer("rec3", "d3", "d3", "registered", "d3", "self")]
KLW = ST.withdraw("klw", "d3", "rec3", ("rec3", "a3"))
KLW_B = ST.withdraw("klwb", "d3", "a3", ("a3",))
# the ends: p1 removed from the room (X), p1 resigning (R), d3 taken off its person's list (EV), d3's key revoked (RV), d3's vouch withdrawn (WV)
X, R, EV, RV, WV = MC.REMOVE, ST.resignation("res", "p1", "f", "addp"), dict(MC.EV3, tt=("v3", "v3g")), MC.RV3, M.withdraws("wv", "d3", "v3")
BACK = ST.offer("back", "a", "p1", "member", "f", "group", ("x",), head=("x",), cosigners=("p1", "a", "b"))
VBACK = M.vouch("v3b", "d3", "p1", "f", 0, 99, ("a3", "v3", "back"))
X2 = ST.unseat("x2", "a", "p1", "member", "f", "group", ("back",), head=("back",), policy="community_remove", cosigners=("b",))
OTHER = [M.vouch("v3g", "d3", "p1", "g", 0, 99, ("a3",)), M.withdraws("wg", "d3", "v3g")]

P0, P1 = C("p0", "d3"), C("p1c", "a", "p0")
LINE = [P0, P1]
WB, VB2 = M.withdraws("wb", "b", "vb"), M.vouch("vb2", "b", "b", "f", 0, 99)      # b withdraws its vouch and gives another
CALL = dict(mls={"gen": 1, "suite": M.S0})
QCALL = "71" * 32                                                                             # a call id, as the 64 hex digits of its bytes


def r_of(end, i="r", prev="p1c", who="a", **kw):
    """The Commit of a member that realises `end`, on the head the end leaves."""
    room = end["id"] in ("x", "res")
    return C(i, who, prev, (end["id"],) + tuple(kw.pop("also2", ())), NOP if room else NO3, ("x",) if end["id"] == "x" else ("addp",), **kw)


ST_, NO = ("stands",), ("no",)
W = lambda *e: ("unrealised", e)
CASES = []
for nm, end, pre in (("removed", X, []), ("resigned", R, []), ("its key off the list", EV, []), ("its key revoked", RV, []), ("its vouch withdrawn", WV, []),
                     ("a voice key withdrew its own record", KLW, VOICE), ("a voice key withdrew the occurrence that seats it", KLW_B, VOICE)):
    e = end["id"]
    CASES += [
        ("%s: nobody has realised it: the line that device made waits, its tip can be extended" % nm, pre + LINE + [end], {"p0": W(e), "p1c": W(e)}, ("empty",), ("p1c",)),
        ("%s and realised: the line stands beneath, what it sends beside is out" % nm,
         pre + LINE + [end, r_of(end), C("x1", "d3", "p1c", cites=("k1",)), C("x2", "d3", "x1"), C("x0", "d3")],
         {"p0": ST_, "p1c": ST_, "r": ST_, "x1": NO, "x2": NO, "x0": NO}, ("one", "r"), ()),
        ("%s: a deciding Commit it makes for itself is out" % nm, pre + LINE + [end, r_of(end), C("x1", "d3", "p1c"), C("xd", "d3", "x1", further=("r",))],
         {"x1": NO, "xd": NO, "r": ST_}, ("one", "r"), ()),
        ("%s: it names its own end and takes itself out of the tree: nothing it sent is saved, nor is what is built on it" % nm,
         pre + LINE + [end, r_of(end), C("x1", "d3", "p1c", cites=("k1",)), r_of(end, "xd", "x1", "d3", further=("r",)), C("y", "b", "xd", (e,), NOP if end in (X, R) else NO3, ("x",) if end is X else ("addp",))],
         {"r": ST_, "x1": NO, "xd": NO, "y": NO}, ("one", "r"), ()),
        ("%s: a member that realised it above the late Commit makes that Commit history" % nm,
         pre + LINE + [end, C("x1", "d3", "p1c"), r_of(end), r_of(end, "rz", "x1", "b")], {"x1": ST_, "r": ST_, "rz": ST_}, ("fork", ["r", "rz"]), ()),
    ]
CASES += [
    ("another member's Commit is untouched by the end", [C("c1", "a"), X], {"c1": ST_}, ("one", "c1"), ()),
    ("another device of the same person is untouched by the end of this one", [C("c1", "d1"), EV], {"c1": ST_}, ("one", "c1"), ()),
    ("every device of a person removed from the room has ended", [C("c1", "d1"), X], {"c1": W("x")}, ("empty",), ("c1",)),
    ("a withdrawal of its vouch for another room is no end here", LINE + OTHER, {"p0": ST_, "p1c": ST_}, ("one", "p1c"), ()),
    ("removed and let in again: its Commit has the removal in its past, and stands",
     LINE + [X, r_of(X), BACK, VBACK, C("ra", "a", "r", head=("back",), also=("x", "v3b"), leaves=("a", "b", "d3")),
             C("cb", "d3", "ra", head=("back",), also=("x", "v3b"), leaves=("a", "b", "d3"))],
     {"p0": ST_, "r": ST_, "ra": ST_, "cb": ST_}, ("one", "cb"), ()),
    ("removed again: only what it sent since its return waits",
     LINE + [X, r_of(X), BACK, VBACK, C("ra", "a", "r", head=("back",), also=("x", "v3b"), leaves=("a", "b", "d3")),
             C("cb", "d3", "ra", head=("back",), also=("x", "v3b"), leaves=("a", "b", "d3")), X2],
     {"p0": ST_, "r": ST_, "ra": ST_, "cb": W("x2")}, ("one", "ra"), ("cb",)),
    ("a second end that comes after the first was realised unsettles nothing", LINE + [EV, r_of(EV), C("n", "b", "r", ("ev3",), NO3), WV],
     {"p0": ST_, "p1c": ST_, "r": ST_, "n": ST_}, ("one", "n"), ()),
    ("a KeyPackage named by a Commit that waits or is out is not spent", LINE + [X, C("x1", "d3", "p1c", cites=("k1",))], {"x1": W("x")}, ("empty",), ("x1",)),
    ("a device taken off its person's list by a row that does not name its vouch: the other members' Commits that carry its leaf stand",
     [C("g1", "a"), C("g2", "b", "g1"), MC.EV3], {"g1": ST_, "g2": ST_}, ("one", "g2"), ()),
    ("and the next Commit takes the leaf out: one that has the end in its past and keeps it does not stand",
     [C("g1", "a"), MC.EV3, C("g2", "b", "g1", ("ev3",), NO3), C("g3", "b", "g1", ("ev3",))], {"g1": ST_, "g2": ST_, "g3": NO}, ("one", "g2"), ()),
    ("its own Commits wait, whether or not the row names its vouch", LINE + [MC.EV3], {"p0": W("ev3"), "p1c": W("ev3")}, ("empty",), ("p1c",)),
    ("the same for a revocation that does not name the vouch", [C("g1", "a"), dict(MC.RV3, tt=())], {"g1": ST_}, ("one", "g1"), ()),
    ("what is built on a Commit that names its own sender's end realises nothing: the line below still waits",
     LINE + [X, r_of(X, "xd", "p1c", "d3"), r_of(X, "y", "xd", "b")], {"p0": W("x"), "p1c": W("x"), "xd": NO, "y": NO}, ("empty",), ("p1c",)),
    ("two ended devices strike nothing with each other's ends", [C("pe", "d3"), C("p2", "a", "pe"), EV, dict(ST.unseat("ev2", "p1", "d2", "self", "S", "group", ("a3",),
     head=("a3",), policy="self_roster_evict", counted="self", cosigners=("d1", "d3")), tt=("v2",)), C("xd", "d2", also=("ev3",), leaves=NO3)],
     {"pe": W("ev3"), "p2": W("ev3"), "xd": W("ev2")}, ("empty",), ("p2", "xd")),
    ("a missing row comes first", LINE + [X, C("x1", "d3", "zz")], {"x1": ("wait", "x1")}, None, None),
    ("a call of the room is a group of its own: a Commit there realises nothing here",
     [dict(MC.F, **CALL), dict(MC.ADDP, **CALL), C("g0", "d3", **CALL), dict(X, **CALL), C("k0", "a", also=("x",), head=("x",), leaves=NOP, call=QCALL, **CALL)], {"g0": W("x"), "k0": ST_}, None, None),
]

# E9, a reader that starts from a Welcome: b, added by p1c (by a, on top of the ended device's p0, whose tree b does not hold), or by q (by the ended device itself)
WEL = lambda i, by, c: CK.row(i, "welcome", by, (c,), sub="b", cites=c)
P0N, ADDS, WA = C("p0", "d3", leaves=None), C("p1c", "a", "p0", cites=("kb",)), WEL("wa", "a", "p1c")
Q, WQ = C("q", "d3", cites=("kb",)), WEL("wq", "d3", "q")
JOINER = [P0N, ADDS, WA, X]
R0 = r_of(X, "r0", None)                             # the end realised on another branch, from the group's first Commit
JR = r_of(X, "jr", "p1c", "b")                       # the joiner realises the end itself, on its start
# (name, rows, reader, {commit: verdict}, head, waiting tips, its starts)
FROM = [
    ("a member in good standing adds b on top of the ended device's Commit, then the end arrives: b's start stands", JOINER, "b", {"p1c": ST_}, ("one", "p1c"), (), {"p1c"}),
    ("the same rows for a member that has every tree: the line waits", [P0, ADDS, WA, X], None, {"p0": W("x"), "p1c": W("x")}, ("empty",), ("p1c",), None),
    ("a member realises the end on b's start: b goes on there", JOINER + [r_of(X)], "b", {"p1c": ST_, "r": ST_}, ("one", "r"), (), {"p1c"}),
    ("the end is realised on another branch: b's start still stands for b, beside it", JOINER + [R0], "b", {"p1c": ST_, "r0": ST_}, ("fork", ["p1c", "r0"]), (), {"p1c"}),
    ("then b realises the end on its start: b's line stands for b", JOINER + [R0, JR], "b", {"p1c": ST_, "jr": ST_}, ("fork", ["jr", "r0"]), (), {"p1c"}),
    ("and for every member: b's Commit settles the line beneath", [P0, ADDS, WA, X, R0, JR], None, {"p0": ST_, "p1c": ST_, "jr": ST_, "r0": ST_}, ("fork", ["jr", "r0"]), (), None),
    ("the ended device itself added b: b's start waits for the end to be realised, and stays a start", [Q, WQ, X], "b", {"q": W("x")}, ("empty",), ("q",), {"q"}),
    ("realised on b's start: it stands", [Q, WQ, X, r_of(X, "r", "q")], "b", {"q": ST_, "r": ST_}, ("one", "r"), (), {"q"}),
    ("realised elsewhere: b's start does not stand, and b asks again", [Q, WQ, X, R0], "b", {"q": NO, "r0": ST_}, ("one", "r0"), (), {"q"}),
    ("a withdrawal of b's vouch is an ask; an ended device's Commit that names it does not answer it: b starts at the member's Commit",
     [C("g0", "b"), WB, VB2, C("xa", "d3", "g0", ("wb",), cites=("kb",), leaves=NO3 + ("d3",)), X, r_of(X, "r1", "g0", also2=("wb",)), dict(C("y", "a", None, ("wb", "x", "r1"), NOP, ("x",), cites=("kb",)), prev="gone"), WEL("wy", "a", "y")],
     "b", {"xa": NO, "y": ST_}, None, None, {"y"}),
]


def conclude(rows):
    ids = {}
    for q in BASE + KPS + list(rows): ids[q["id"]] = q
    return CK.concluded(CK.kept(list(ids.values())), lambda r, P, past: True)


_S = {}
def state(key, rows):
    if key not in _S: _S[key] = conclude(rows)
    return _S[key]


def over_rows():
    bad = []
    for nm, rows, want, head, tips in CASES:
        S = state(nm, rows)
        for i, w in want.items():
            got = E.branch_standing(S, "f", i)
            if got != w: bad.append((nm, i, got, w))
        if head is not None:
            cs = [q["id"] for q in rows if q["kind"] == "commit"]
            got = E.heads(S, "f", cs)
            if got != (head, tips): bad.append((nm, "heads", got, (head, tips)))
            for k in ("k1",):
                spent = E.spent_by(S, "f", cs, k)
                ok = [i for i in cs if k in S.by[i]["cites"] and (want.get(i) == ST_)]
                if spent != ok: bad.append((nm, "spent", spent, ok))
    for nm, rows, me, want, head, tips, starts in FROM:
        S, me = state(nm, rows), me and (me,)
        for i, w in want.items():
            got = E.branch_standing(S, "f", i, me)
            if got != w: bad.append((nm, i, got, w))
        if head is not None:
            got = E.heads(S, "f", [q["id"] for q in rows if q["kind"] == "commit"], me)
            if got != (head, tips): bad.append((nm, "heads", got, (head, tips)))
        if me and set(E.welcome_starts(S, "f", me)) != starts: bad.append((nm, "starts", E.welcome_starts(S, "f", me), starts))
    # E10: with no end held every Commit reads as before
    S = state("no end", [q for q in CASES[1][1] if q["id"] != "x" and q["id"] != "r"])
    for i in ("p0", "p1c", "x1", "x2", "x0"):
        if E.branch_standing(S, "f", i) != ST_ or M.branch_standing(S, "f", i) is not True: bad.append(("no end held", i))
    return bad



def random_groups(n=120, seed=11):
    """Small groups of real rows for the crate: senders in and out of standing, ends seen or not, a removal and a return, a fork here and there."""
    rnd, out = random.Random(seed), []
    for k in range(n):
        back = rnd.random() < .3
        ends = [X, BACK, VBACK] + ([X2] if rnd.random() < .5 else []) if back else rnd.sample([X, R, EV, RV, WV], rnd.randrange(1, 4))
        rows, ids, kp = [], [], ["k1", "k2"]
        for i in range(rnd.randrange(3, 8)):
            prev = rnd.choice(ids) if ids and rnd.random() < .85 else None
            further = tuple(q for q in rnd.sample(ids, min(len(ids), 1)) if q != prev) if prev and rnd.random() < .25 else ()
            also = tuple(e["id"] for e in ends if rnd.random() < .3)
            who = rnd.choice(("a", "b", "d3", "d3", "d1", "d2"))
            cites = (rnd.choice(kp),) if rnd.random() < .2 else ()
            rows.append(C("c%d" % i, who, prev, also, ("a",) if rnd.random() < .93 else ALL, further=further, cites=cites)); ids.append("c%d" % i)
        out.append(("random group %d" % k, rows + ends, None))
    return out


def fixture(with_refs):
    """`mls_ended.json`: every case above, for the crate (tests/mls_commit.rs). A verdict is true, false, ["wait", id] or ["unrealised", [ends]]."""
    def say(v):
        if len(v) == 1: return v[0] == "stands"
        return [v[0], list(v[1]) if isinstance(v[1], tuple) else v[1]]
    out = []
    for nm, rows, me in [(c[0], c[1], None) for c in CASES] + [(c[0], c[1], c[2]) for c in FROM] + [("no end is held", [q for q in CASES[1][1] if q["id"] not in ("x", "r")], None)] + random_groups():
        ids = {q["id"]: q for q in BASE + KPS + list(rows)}
        S, refs, my = state("fx " + nm, rows), {}, me and (me,)
        cs = [q["id"] for q in rows if q["kind"] == "commit"]
        h, tips = E.heads(S, "f", cs, my)
        out.append({"name": nm, "rows": with_refs(list(ids.values()), refs), "refs": refs, "room": "f", "me": list(my or ()), "commits": cs,
                    "verdicts": {i: say(E.branch_standing(S, "f", i, my)) for i in cs}, "head": [h[0]] + [list(x) if isinstance(x, (list, tuple)) else x for x in h[1:]],
                    "waiting": {t: list(E.branch_standing(S, "f", t, my)[1]) for t in tips},
                    "starts": sorted(E.welcome_starts(S, "f", my)) if my else [], "spent": {k: E.spent_by(S, "f", cs, k) for k in ("k1", "k2", "kb")}})
    return out


class Toy(E.Ended):
    """A group given by its sets: {commit: (names, sender, past)}, the ends of each leaf; every Commit stands by the other rules."""
    class _S: pass
    def __init__(self, cs, ends):
        self.S = Toy._S(); self.S.Cs = [{"id": i, "kind": "commit"} for i in cs]; self.S.anc = {i: c[2] for i, c in cs.items()}
        self.cs, self.ends, self.room, self.base = cs, ends, "f", self
        self._g = {}
    def stands(self, i): return True
    def group(self, i): return 0
    def names(self, i): return list(self.cs[i][0])


def toy_read(t):
    was, E.ends_of_leaf = E.ends_of_leaf, lambda S, room, i: frozenset(e for e, d in t.ends.items() if d == t.cs[i][1])
    so, E.sender_ended = E.sender_ended, lambda S, room, i: False
    try: return t.read("c0")
    finally: E.ends_of_leaf, E.sender_ended = was, so


def by_definition(t):
    """E4 to E7 said again, over every subset: the largest set of Commits that keeps what it names and settles or has unrealised what is stale."""
    ids = list(t.cs)
    lacks = {i: {e for e, d in t.ends.items() if d == t.cs[i][1] and e not in t.cs[i][2]} for i in ids}
    real = lambda r, e: e in t.cs[r][2] and not lacks[r]
    done = {e for e in t.ends if any(real(r, e) for r in ids)}
    fits = []
    for n in range(len(ids) + 1):
        for T in itertools.combinations(ids, n):
            T = set(T)
            sett = {i for i in T if any(real(r, e) and i in t.line(r) for r in T for e in lacks[i])}
            if all(set(t.names(i)) <= T and (not lacks[i] & done or i in sett) for i in T): fits.append((T, sett))
    T, sett = max(fits, key=lambda x: len(x[0]))
    if not all(U <= T for U, _ in fits): return None
    return T, {i for i in T if any(lacks[x] and x not in sett for x in t.line(i))}


def toys(n=1500, seed=7):
    rnd, bad = random.Random(seed), []
    for k in range(n):
        ends = {"e%d" % i: "dxy"[rnd.randrange(3)] for i in range(rnd.randrange(1, 4))}
        cs = {}
        for i in range(rnd.randrange(2, 7)):
            names = tuple(rnd.sample(sorted(cs), min(len(cs), rnd.choice((0, 1, 1, 1, 2)))))
            past = set(names) | {e for e in ends if rnd.random() < .25}
            for m in names: past |= cs[m][2]
            cs["c%d" % i] = (names, "ab" [rnd.randrange(2)] if rnd.random() < .5 else "dxy"[rnd.randrange(3)], frozenset(past))
        t = Toy(cs, ends)
        keep, waits = toy_read(t)
        if by_definition(t) != (keep, set(waits)): bad.append(("group %d" % k, cs, ends))
    return bad, n


PLANTS = ("off", "no_past", "no_clean", "strike_all", "per_row", "any_group", "seat_end_unread", "device_end_unread", "vouch_end_unread", "other_room_end",
          "own_end_named", "built_on_own_end", "waiting_heads", "waiting_spends", "starts_unread", "start_line_read_on")


def model_plants():
    """Breaks of mls.py that these cases catch: the readings found once are dropped before and after."""
    out = []
    for p in ("link_ends_held",):
        M.MUT.add(p); E._MEMO.clear()
        try: out.append((p, over_rows()))
        finally: M.MUT.discard(p); E._MEMO.clear()
    # seat.py: a room key's own withdrawal is no end of its leaf (own_end_unread), or its withdrawal of its own record is none (own_record_unread)
    for p in ("own_end_unread", "own_record_unread"):
        ST.MUT.add(p); E._MEMO.clear()
        try: out.append((p, over_rows()))
        finally: ST.MUT.discard(p); E._MEMO.clear()
    return out


def main():
    bad = over_rows(); more, n = toys()
    for b in (bad + more)[:14]: print("DIFF", b)
    missed = 0
    for p in PLANTS:
        E.MUT.add(p)
        try: hit = over_rows()
        finally: E.MUT.discard(p)
        print("  plant %-20s %s" % (p, "caught by %d: %s" % (len(hit), str(hit[0][:2])[:110]) if hit else "NOT CAUGHT")); missed += not hit
    for p, hit in model_plants():
        print("  plant %-20s %s" % (p, "caught by %d: %s" % (len(hit), str(hit[0][:2])[:110]) if hit else "NOT CAUGHT")); missed += not hit
    bad += more
    print("RESULT: %s: %d cases, %d random groups against the definition, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES) + len(FROM), n, len(PLANTS) + 3 - missed, len(PLANTS) + 3))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
