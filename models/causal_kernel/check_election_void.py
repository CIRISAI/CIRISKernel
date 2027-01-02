#!/usr/bin/env python3
"""
check_election_void.py: what `election_now` answers is read over the changes the room's roster takes for EVERY reader (CC 4.5.13, "One result on every
node"; ELECTION.md "The changes an election is read over"; CIRISKernel#245). The changes void by their own past (S'': self-forked, built on a void change
unless rescued) are the same for every reader, and the seats set them aside, so the election's heads, its seating rows, its id, its set, its cites and the
lock are read without them (`seat.taken`, THE one function). A reader's line decides nothing about an election (`_alike`).

THE PROPERTY, over every world below (each world is the changes of a room, then its moderators lay the duty down, then every person of the electorate
votes): where `election_now` answers `open` with a winner and the close is there (`early`), the acceptance built exactly from the answer (its head, set,
cites, signed by the winner) (1) concludes, (2) is taken by the seats: the winner holds the duty, for every reader (the reader with no line and each signer
of a row as a reader with its own line), (3) after it `election_now` answers `not_locked` and the room has a holder.

    python3 -I check_election_void.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import election_fixtures as FX  # noqa: E402
from election_fixtures import ST, OBJ, ballot  # noqa: E402
import check_election_now as CN  # noqa: E402

CK = FX.CK
SG = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A", "B")}, cosigners=("B", "C"))


def chg(i, k, signers, head):
    return FX.admit(i, k, signers, head)


def leave(rows):
    """Both moderators lay the duty down, each naming the changes held."""
    ids = tuple(r["id"] for r in rows)
    return [ST.withdraw("lA", "A", "g", ids, scope="moderate"), ST.withdraw("lB", "B", "g", ids, scope="moderate")]


# the changes of a world: (id, new key, signers, heads)
SCENES = {
    "the scene of #245: two changes over one head, one void": [("r1", "D", "AB", ("g",)), ("r2", "E", "ABC", ("r1",)), ("r3", "F", "AB", ("g",))],
    "two moderators each sign a change at once, one voice each side: neither is void": [("x", "D", "AC", ("g",)), ("y", "E", "BC", ("g",))],
    "the same with one voice more on one side: the other is void": [("x", "D", "AB", ("g",)), ("y", "E", "ABC", ("g",))],
    "a change over a void one, its voice one side only: rescued": [("r1", "D", "AB", ("g",)), ("r2", "E", "ABC", ("r1",)), ("r3", "F", "AB", ("g",)),
                                                                   ("r4", "G", "CDE", ("r3",))],
    "a change over a void one, built by the void side's voices: void with it": [("r1", "D", "AB", ("g",)), ("r2", "E", "ABC", ("r1",)),
                                                                             ("r3", "F", "AB", ("g",)), ("r4", "G", "ABF", ("r3",))],
    "no fork": [("r1", "D", "AB", ("g",)), ("r2", "E", "ABC", ("r1",))],
}


import check_duty_seats as DS  # noqa: E402

GC = ST.found("g", "A", ("A", "B", "C", "D"), {"moderate": ("A", "B", "C")}, cosigners=("B", "C", "D"))


def conferral_world(spec):
    """Conferrals of a duty to D by the holders' count (seating rows), then every holder lays every duty down: a seating row that is void is in the id."""
    scopes = {"c1": "review", "c2": "takedown", "c3": "slash"}
    cs = [DS.confer(i, "D", scopes[i], tuple(sg), h) for i, sg, h in spec]
    ids = tuple(c["id"] for c in cs)
    lays = [ST.withdraw("l" + k + "m", k, "g", ids, scope="moderate") for k in "ABC"] + [ST.withdraw("lD" + i, "D", i, ids, scope=scopes[i]) for i in ids]
    return [GC] + cs + lays


CONFERRALS = {
    "the scene of #245 as conferrals: two duty seats over one head by one signer set, one void (a void seating row): the id names the one that stands":
        [("c1", "AB", ("g",)), ("c2", "AB", ("g",)), ("c3", "ABC", ("c1",))],
    "the same, the void one the older side": [("c1", "AB", ("g",)), ("c2", "AB", ("g",)), ("c3", "ABC", ("c2",))],
}


def world(spec):
    rows = [SG] + [chg(i, k, tuple(s), h) for i, k, s, h in spec]
    return rows + leave(rows)


def concluded(rows):
    ST.forget_memos()
    return CK.concluded(CK.kept(list(rows)), FX.RULE)


def holder(S, reader=None):
    Q = ST.Seats(S, own=reader) if reader else ST.Seats(S)
    return Q.holders("moderate", OBJ)


def check(name, rows, fl, out, voted=False):
    """The property over one world; appends to `out` the problems and the counts."""
    with FX.flags(**dict({"early": "on"}, **fl)):
        S = concluded(rows)
        tag, d = ST.election_now(S, OBJ)
        out["worlds"] += 1
        if tag != "open": out["notopen"] += 1; return
        votes = [] if voted else [ballot("b" + k, k, "C" if "C" in d["electorate"] else sorted(d["electorate"])[0], of=d["id"], names=tuple(r["id"] for r in rows if r["id"].startswith("l"))) for k in sorted(d["electorate"])]
        S = concluded(rows + votes)
        tag, d = ST.election_now(S, OBJ)
        if tag != "open" or d["winner"] is None or not (d["early"] or d["landings"]): out["nowinner"] += 1; return
        out["answers"] += 1
        a = CN.built(d, d["winner"])
        R = rows + votes + [a]
        S2 = concluded(R)
        out["built"] += 1
        if not S2.C.get(a["id"]): out["bad"].append("%s: (1) the acceptance built from the answer does not conclude" % name); return
        out["concludes"] += 1
        if a["id"] not in ST.election_standing(S2.Cs, lambda x, y: x in S2.anc.get(y, ())):
            out["bad"].append("%s: (2) the acceptance does not stand over the concluded rows held" % name); return
        readers = [None] + sorted({r["signer"] for r in R if r["kind"] in ("ack", "ballot", "offer", "withdraw")})
        ok = True
        for rd in readers:
            if d["winner"] not in holder(S2, rd):
                # a reader with a line of its own that leaves out one of the heads the answer names sets the acceptance aside for itself (CC 2.7.8): a finding, below
                (out["bad"] if rd is None else out["line"]).append("%s: (2) the winner %s does not hold the duty for reader %s" % (name, d["winner"], rd)); ok = False; break
        if ok: out["seated"] += 1
        tag2, d2 = ST.election_now(S2, OBJ)
        if (tag2, d2) == ("none", "not_locked") and holder(S2):
            out["unlocked"] += 1
        else:
            out["bad"].append("%s: (3) after the acceptance election_now answers %s and the holders are %s" % (name, (tag2, d2 if tag2 == "none" else "open"), sorted(holder(S2))))


def worlds():
    for name, spec in SCENES.items():
        yield name, world(spec)
    for name, spec in CONFERRALS.items():
        yield name, conferral_world(spec)
    # every pair and triple of changes over the heads of a small room, each by every signer set of two or three of the members
    pool = [("k1", "D"), ("k2", "E"), ("k3", "F")]
    signer_sets = ("AB", "AC", "BC", "ABC") if True else ()
    heads_of = lambda i, ids: [("g",)] + [(x,) for x in ids[:i]]
    for n in (2, 3):
        for ss in itertools.product(signer_sets if n == 2 else ("AB", "ABC"), repeat=n):
            ids = ["k1", "k2", "k3"][:n]
            for hs in itertools.product(*[heads_of(i, ids) for i in range(n)]):
                spec = [(ids[i], pool[i][1], ss[i], hs[i]) for i in range(n)]
                yield "generated %s" % (" ".join("%s:%s@%s" % (i, s, "+".join(h)) for i, _k, s, h in spec)), world(spec)


# FURTHER FINDING (reported, not mended here): a reader whose own line leaves out one of the heads the answer names (a member admitted by one of two
# concurrent changes that the reader never acknowledged the other of) reads the acceptance as set aside for itself (Seats.stale, the reader's line, CC 2.7.8),
# so for that reader the winner holds nothing, though for every other reader, and with no line, it does. The smallest worlds have three changes.
LINE_FINDINGS = ('generated k1:AB@g k2:ABC@g k3:ABC@k1', 'generated k1:AB@g k2:ABC@k1 k3:ABC@g', 'generated k1:ABC@g k2:AB@g k3:ABC@k2',
                 'generated k1:ABC@g k2:ABC@g k3:ABC@k1', 'generated k1:ABC@g k2:ABC@g k3:ABC@k2', 'generated k1:ABC@g k2:ABC@k1 k3:ABC@g')


def earlier_election_world():
    """Piece 3: an acceptance of an EARLIER election that the seats set aside (check_election_close.py G21: it names a head older than the room's newest change): its own
    election is over and the room is still locked. What the answer is: the new election reads the newest change (`rm`) and names no void or stale head, its winner's acceptance (`ec2`)
    concludes and stands beside the older one, and B holds the duty for every reader. (A self-forked acceptance that is void by its own past is the same reading: `taken` drops it.)"""
    import check_election_close as CC
    g21 = next(c for c in CC.CASES if c[0] == "G21")
    return "a stale acceptance of an earlier election (G21): the new election's winner is seated", FX.name_landings(g21[2])


def voted_worlds():
    """The named worlds of the scene, and each with every person of its electorate voting for C (or the first): the worlds `check_election_now.py` reads too, and the crate replays."""
    for name, rows in list(worlds())[:len(SCENES) + len(CONFERRALS)]:
        yield "void scene: " + name, rows
        with FX.flags(early="on"):
            tag, d = ST.election_now(concluded(rows), OBJ)
            if tag != "open": continue
            votes = [ballot("b" + k, k, "C" if "C" in d["electorate"] else sorted(d["electorate"])[0], of=d["id"],
                            names=tuple(r["id"] for r in rows if r["id"].startswith("l"))) for k in sorted(d["electorate"])]
        yield "void scene, voted: " + name, rows + votes
        with FX.flags(early="on"):
            S = concluded(rows + votes)
            tag, d = ST.election_now(S, OBJ)
            if tag != "open" or d["winner"] is None: continue
            a = CN.built(d, d["winner"])
        yield "void scene, accepted: " + name, rows + votes + [a]


def run(plant=None, only_scenes=False):
    out = {"worlds": 0, "notopen": 0, "nowinner": 0, "answers": 0, "built": 0, "concludes": 0, "seated": 0, "unlocked": 0, "bad": [], "line": []}
    with FX.planted(plant):
        for name, rows in worlds():
            if only_scenes and name.startswith("generated"): continue
            check(name, rows, {}, out)
        nm, rw = earlier_election_world()
        check(nm, rw, {}, out, voted=True)
    return out


# (a place that reads the concluded rows is seen where the places below it read them too: the id is read inside the answer and inside the acceptance's view; the lock
# reads `seats_of`, whose own seats drop the same changes, so that place alone changes no answer: it is the one function's, and no plant can show it)
PLANTS = (("now_over_concluded", "id_over_concluded"), ("id_over_concluded", "now_over_concluded"), ("view_over_concluded", "id_over_concluded"), "early_over_concluded", "taken_void_unread")


def main():
    base = run()
    for b in base["bad"][:25]: print(b[:300])
    missed = 0
    for p in PLANTS:
        got = run(p, True)
        hit = bool(got["bad"])
        missed += not hit
        print("  plant %-36s %s" % ("+".join(p) if isinstance(p, tuple) else p, "caught: %d problems, %d of %d acceptances seated" % (len(got["bad"]), got["seated"], got["built"]) if hit else "NOT CAUGHT"))
    for b in base["line"]: print("FINDING (reader's line)", b[:250])
    if sorted(x.rsplit(": (2)", 1)[0] for x in base["line"]) != sorted(LINE_FINDINGS): base["bad"].append("the worlds where a reader's own line sets the acceptance aside changed: %s" % base["line"])
    ok = not base["bad"] and not missed
    print("RESULT: %s: %d worlds, %d open with a winner and the close, %d acceptances built, %d concluded, %d seated for every reader, %d leave the room unlocked with a holder; "
          "%d of %d planted breaks caught" % ("ok" if ok else "problems", base["worlds"], base["answers"], base["built"], base["concludes"], base["seated"], base["unlocked"],
                                              len(PLANTS) - missed, len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
