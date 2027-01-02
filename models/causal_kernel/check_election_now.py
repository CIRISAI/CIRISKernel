#!/usr/bin/env python3
"""The election as it stands, for a member's node (seat.election_now, 0.16.2). Properties, over every world of check_election.py and
check_election_close.py, with the acceptances it holds and with each of them (and what is built on one) taken out:
  seats       an acceptance built from the answer ALONE (its head, its set as its set, its cites, one landing unless early), signed by the
              winner, concludes, stands and seats the winner, over all the rows held
  apart       ... and concludes over the rows it names and their pasts alone, with nothing else held
  agrees      where the world holds one acceptance that stands, the answer without it names the same winner, where it reads the same set at the
              same heads with nobody passed over (the world may hold a row the acceptance's signer did not)
  nobody      where the answer names no winner though a landing or the early close is there, no person's acceptance over that set stands
and the cases below, each a hand-written answer. Run: python3 -I models/causal_kernel/check_election_now.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import check_election as CE  # noqa: E402
import check_election_close as CC  # noqa: E402
import election_fixtures as FX  # noqa: E402
from election_fixtures import R, room, LM, E0, GEN, WIN, OBJ, ballot, decline, grace, held, land  # noqa: E402

ST, CK = FX.ST, FX.CK
B = lambda k, r, **kw: ballot("b" + k, k, r, **kw)
_cf = ST.offer("cf", "A", "C", "moderate", OBJ, "self", ("g",))
_vc = ST.accept("vc", "C", "cf")
_ends = [ST.withdraw("lA", "A", "g", ("vc", "cf"), scope="moderate"), ST.withdraw("lC", "C", "cf", ("vc", "lA"))]
E1 = FX.eid("cf")
# a duty seat whose own row states an end (CC 4.5.13): the held row at the end and its landing close it, and the election reads the landing as an end it names
_G5E = dict(FX.G5, expires_at=100)
_SH, _SL = ST.send_held("sh", "B", "g", 100, names=("g",)), ST.send_land("sl", "B", "sh", 101, names=("sh",))
# (name, rows, law, want: "why", or {field: value} of the answer)
CASES = [
    ("a room with a moderator has no election", [room(3)], {}, "not_locked"),
    ("a family has none", [ST.offer("g", "A", ("A", "B"), "member", "@", "self", cosigners=("B",), group_kind="family")], {}, None),
    ("nobody voted yet", [room(3), LM], {}, {"winner": None, "voted": "", "set": (), "cites": ("lm",), "head": ("g",), "floor": 2, "landings": ()}),
    ("one of three voted: short of the floor", [room(3), LM, B("A", "B")], {}, {"winner": None, "voted": "A", "set": ("bA",)}),
    ("two voted, the window open: a winner so far, no landing", [room(3), LM, B("A", "B"), B("B", "B"), held("wh")], {},
     {"winner": "B", "voted": "AB", "landings": (), "early": False, "windows": (("wh", None, ()),)}),
    ("... and landed", [room(3), LM, B("A", "B"), B("B", "B")] + WIN, {}, {"winner": "B", "landings": ("wl",), "windows": (("wh", None, ("wl",)),)}),
    ("everybody voted: no landing is needed", [room(2), LM, B("A", "B"), B("B", "B")], {"early": "on"}, {"winner": "B", "early": True, "landings": ()}),
    ("the winner declined: the next one", [room(3), LM, B("A", "BC"), B("B", "BC"), B("C", "C"), decline("dB", "B")] + WIN, {},
     {"winner": "C", "declined": "B", "set": ("bA", "bB", "bC", "dB")}),
    ("the winner's grace has landed with no acceptance: the next one", [room(3), LM, B("A", "BC"), B("B", "BC"), B("C", "C")] + WIN + grace("B"), {},
     {"winner": "C", "passed": "B", "windows": (("gh", "B", ("gl",)), ("wh", None, ("wl",)))}),
    ("a tie", [room(2), LM, B("A", "A"), B("B", "B")] + WIN, {}, {"winner": None, "voted": "AB"}),
    ("a conferral is the seating row: its acceptance is named beside it, and both ends", [room(3), _cf, _vc] + _ends +
     [B("A", "B", of=E1, names=("lC",)), B("B", "B", of=E1, names=("lC",))], {}, {"id": E1, "winner": "B", "head": ("cf",), "cites": ("lA", "lC", "vc")}),
    ("a stated end has run and landed: the room is locked, and the election names the landing as an end", [_G5E, _SH, _SL], {},
     {"id": ("election", "g", ("g",)), "cites": ("sl",), "head": ("g",), "winner": None}),
    ("a held row at the stated end and no landing: the seat stands, and there is no election", [_G5E, _SH], {}, "not_locked"),
    ("a room never seated: the founding record", [CE.MG3, ballot("b1", "p1", ("p2",), of=GEN, names=("g",)), ballot("b3", "p3", ("p2",), of=GEN, names=("g",))],
     {}, {"id": GEN, "winner": "p2", "head": ("g",), "cites": ()}),
    ("a ballot of an election that is over is no row of this one", [room(3), LM, B("A", "B"), ballot("bx", "B", "B", of=FX.eid("zz"))], {},
     {"set": ("bA",), "voted": "A"}),
]


def concluded(rows):
    ST.forget_memos()
    return CK.concluded(CK.kept(list(rows)), FX.RULE)


def norm(f, v):
    return "".join(sorted(v)) if f in ("voted", "declined", "passed", "electorate") else v


def built(d, k, i="now!"):
    """The acceptance of person k from the answer d and nothing else."""
    lands = () if d["early"] else d["landings"][:1]
    return ST.offer(i, k, k, "moderate", OBJ, "group", tuple(dict.fromkeys(d["set"] + d["head"] + d["cites"] + lands)), head=d["head"],
                    policy="moderator_election", of=d["id"], set=d["set"])


def stands(rows, i="now!"):
    S = concluded(rows)
    if not S.C.get(i): return False, False
    past = lambda a, b: a in S.anc.get(b, ())
    k = S.by[i]["to"][0]
    return True, i in ST.election_standing(S.Cs, past) and bool(ST.Seats(S).holders("moderate", OBJ) & {k})


def without(rows, i):
    """The rows less row i and every row built on it."""
    by = {r["id"]: r for r in rows}
    out = {i}
    while True:
        more = {r["id"] for r in rows if r["id"] not in out and set(r["names"]) & out}
        if not more: return [r for r in rows if r["id"] not in out]
        out |= more


def worlds():
    import check_election_void as EV      # the worlds with a change void by its own past (CIRISKernel#245), read alike
    for name, rows in EV.voted_worlds():
        yield name, rows, {"early": "on"}, None
    for mod in (CE, CC):
        for cid, name, rows, _asks, _rule, fl in mod.CASES:
            rows = FX.name_landings(rows)
            yield "%s %s" % (cid, name), rows, dict(fl), None
            for a in rows:
                if ST.is_election(a): yield "%s less %s" % (cid, a["id"]), without(rows, a["id"]), dict(fl), (rows, a)


def problems():
    bad, n, seated, agreed, none = [], 0, 0, 0, 0
    for name, rows, fl, want in CASES:
        with FX.flags(**dict({"early": "off"}, **fl)):
            tag, d = ST.election_now(concluded(rows), OBJ)
        if want is None or isinstance(want, str):
            if tag != "none" or (want and d != want): bad.append("case %s: %s %s" % (name, tag, d))
            continue
        got = {f: norm(f, d[f]) for f in want} if tag == "open" else d
        if got != want: bad.append("case %s: %s, expected %s" % (name, got, want))
    for name, rows, fl, was in worlds():
        with FX.flags(**FX.text_lock(fl) if "early" not in fl else fl):
            S = concluded(rows)
            tag, d = ST.election_now(S, OBJ)
            n += 1
            if tag != "open": continue
            ready = d["early"] or d["landings"]
            if d["winner"] is not None and ready:
                a = built(d, d["winner"])
                c, ok = stands(rows + [a])
                if not (c and ok): bad.append("seats %s: %s for %s (concludes %s, stands %s)" % (name, d["winner"], d, c, ok))
                need, by = set(), {r["id"]: r for r in rows}
                todo = [x for x in a["names"]]
                while todo:
                    x = todo.pop()
                    if x not in need and x in by: need.add(x); todo += list(by[x]["names"])
                if stands([r for r in rows if r["id"] in need] + [a]) != (True, True): bad.append("apart %s" % name)
                seated += 1
            elif ready:
                for k in sorted(d["electorate"]):
                    if stands(rows + [built(d, k)])[1]: bad.append("nobody %s: %s would stand" % (name, k))
                none += 1
            if was is not None:
                full, acc = was
                F = concluded(full)
                if F.C.get(acc["id"]) and ST.election_standing(F.Cs, lambda a, b: a in F.anc.get(b, ())) == {acc["id"]}:
                    if (d["set"], d["head"], d["passed"]) != (tuple(sorted(acc["set"])), tuple(sorted(acc["head"])), frozenset()): continue
                    agreed += 1
                    if d["winner"] != acc["to"][0]: bad.append("agrees %s: %s, the acceptance held seats %s" % (name, d["winner"], acc["to"][0]))
    return bad, n, seated, agreed, none


def fixture(with_refs):
    """Every world and case with its answer, for the crate (tests/election_now.rs), each with the law it is read under."""
    out = []
    pool = [("case: " + n, r, dict({"early": "off"}, **fl)) for n, r, fl, _w in CASES] + \
           [(n, r, FX.text_lock(fl) if "early" not in fl else fl) for n, r, fl, _was in worlds()]
    for name, rows, fl in pool:
        if any(name.startswith("L%d" % i) for i in range(10)): continue      # a private room's voices are keys that are also row ids: not a fixture shape
        with FX.flags(**fl):
            S = concluded(rows)
            tag, d = ST.election_now(S, OBJ)
        refs = {}
        ans = {"none": d} if tag == "none" else {
            "tips": list(d["id"][2]), "head": list(d["head"]), "set": list(d["set"]), "cites": list(d["cites"]), "electorate": sorted(d["electorate"]),
            "voted": sorted(d["voted"]), "declined": sorted(d["declined"]), "floor": d["floor"], "winner": d["winner"], "landings": list(d["landings"]),
            "early": d["early"], "passed": sorted(d["passed"]), "windows": [[h, c, list(ls)] for h, c, ls in d["windows"]]}
        out.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "c": [bool(S.C.get(r["id"])) for r in S.rows],
                    "lock": "text", "early_close": fl.get("early", "off"), "answer": ans})
    return {"about": "read under seat.json's law, each case with its own lock and early close", "cases": out}


PLANTS = ("seat_end_unnamed", "now_ends_unnamed", "now_accepts_unnamed", "now_ends_in_set", "now_passed_unread", "now_passed_unnamed", "now_floor_unread")


def main():
    bad, n, seated, agreed, none = problems()
    for b in bad[:25]: print(b[:420])
    missed = 0
    for p in PLANTS:
        ST.MUT.add(p)
        try: hit = problems()[0]
        finally: ST.MUT.discard(p)
        missed += not hit
        print("  plant %-20s %s" % (p, "caught by %d, first: %s" % (len(hit), hit[0][:80]) if hit else "NOT CAUGHT"))
    ok = not bad and not missed
    print("RESULT: %s: %d cases, %d worlds: %d acceptances built from the answer, %d winners the world itself seats, %d answers with no winner; "
          "%d of %d planted breaks caught" % ("ok" if ok else "problems", len(CASES), n, seated, agreed, none, len(PLANTS) - missed, len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
