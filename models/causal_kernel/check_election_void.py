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


def check(name, rows, fl, out):
    """The property over one world; appends to `out` the problems and the counts."""
    with FX.flags(**dict({"early": "on"}, **fl)):
        S = concluded(rows)
        tag, d = ST.election_now(S, OBJ)
        out["worlds"] += 1
        if tag != "open": out["notopen"] += 1; return
        votes = [ballot("b" + k, k, "C" if "C" in d["electorate"] else sorted(d["electorate"])[0], of=d["id"], names=tuple(r["id"] for r in rows if r["id"].startswith("l"))) for k in sorted(d["electorate"])]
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


# AN ACCEPTANCE ON A READER'S LINE (ELECTION.md; CC 2.7.8, CC 4.5.13). Until 0.22.2 a reader whose own line leaves out one of the heads the
# acceptance names read the acceptance as set aside for itself; six generated worlds of three changes showed it. The rule: the line decides which
# heads count, never whether the acceptance does. These six now seat the winner for every reader (neither set-aside case holds in any of them:
# every ballot is for one candidate, so the count on the rest gives the same signer).
SIX = ('generated k1:AB@g k2:ABC@g k3:ABC@k1', 'generated k1:AB@g k2:ABC@k1 k3:ABC@g', 'generated k1:ABC@g k2:AB@g k3:ABC@k2',
       'generated k1:ABC@g k2:ABC@g k3:ABC@k1', 'generated k1:ABC@g k2:ABC@g k3:ABC@k2', 'generated k1:ABC@g k2:ABC@k1 k3:ABC@g')
# the worked case: k1 admits D and k2 admits E, both over g; k3 admits F over k1. F's line (it cosigns k3) holds k2 void: k2's head g is strictly
# behind k3's head k1. The acceptance names k2 and k3.
WORKED = [("k1", "D", "AB", ("g",)), ("k2", "E", "ABC", ("g",)), ("k3", "F", "ABC", ("k1",))]
# (name, the ballot of each of A..F, the reader, who holds the duty for that reader)
LINE_CASES = [
    ("the worked case: F holds k2 void; on k3 the roster has no E, whose ballot counts for nothing; the count still gives C: F reads C", "CCCCCC", "F", ("C",)),
    ("the worked case for the reader with no line: unchanged", "CCCCCC", None, ("C",)),
    ("the worked case for E, whose line holds nothing void: unchanged", "CCCCCC", "E", ("C",)),
    ("case 2: B wins by E's ballot (B 3 of 6, C 2, F 1); on the heads left E is no member and B and C tie: set aside for F", "BBCCBF", "F", ()),
    ("the same for the reader with no line: B", "BBCCBF", None, ("B",)),
    ("the same for A: B", "BBCCBF", "A", ("B",)),
    ("B wins without E's ballot too: F reads B", "BBCBBC", "F", ("B",)),
]


def line_world(votes_for):
    """(the concluded rows with the acceptance built from the answer, the acceptance) of the worked room, each of A..F voting as `votes_for` says."""
    rows = world(WORKED)
    S = concluded(rows)
    tag, d = ST.election_now(S, OBJ)
    votes = [ballot("b" + k, k, c, of=d["id"], names=tuple(r["id"] for r in rows if r["id"].startswith("l"))) for k, c in zip("ABCDEF", votes_for)]
    tag, d = ST.election_now(concluded(rows + votes), OBJ)
    a = CN.built(d, d["winner"])
    return concluded(rows + votes + [a]), a


def line_problems(plant=None):
    out = []
    with FX.planted(plant), FX.flags(early="on"):
        made = {}
        for name, votes_for, rd, want in LINE_CASES:
            if votes_for not in made: made[votes_for] = line_world(votes_for)
            S2, a = made[votes_for]
            got = tuple(sorted(holder(S2, rd)))
            if got != want: out.append("%s: the holders for reader %s are %r, expected %r" % (name, rd, got, want))
        # the function itself, with the changes a reader holds void stated: the two set-aside cases, and no case
        S2, a = made["CCCCCC"]
        for name, void, want in (("no head void: it stands", (), True), ("k2 void, k3 left: the count on k3 gives C", ("k2",), True),
                                 ("k1 and k3 void, k2 left: the count on k2 gives C", ("k1", "k3"), True),
                                 ("case 1: every head it names is void: set aside", ("k2", "k3"), False),
                                 ("case 1: every change void: set aside", ("k1", "k2", "k3"), False)):
            got = ST.acceptance_on_rest(S2, a, frozenset(void))
            if got != want: out.append("acceptance_on_rest, %s: %r, expected %r" % (name, got, want))
        S2, a = made["BBCCBF"]
        for name, void, want in (("case 2: k2 void: the count on k3 gives nobody", ("k2",), False), ("no head void: B", (), True)):
            got = ST.acceptance_on_rest(S2, a, frozenset(void))
            if got != want: out.append("acceptance_on_rest, %s: %r, expected %r" % (name, got, want))
        if ST.acceptance_on_rest(S2, S2.by["k1"], frozenset()) is not None: out.append("acceptance_on_rest answers for a row that is no acceptance")
    return out


def six_world(name):
    """One of the six rooms, every person voting C, with the acceptance built from the answer."""
    rows = dict(worlds())[name]
    d = ST.election_now(concluded(rows), OBJ)[1]
    votes = [ballot("b" + k, k, "C", of=d["id"], names=tuple(r["id"] for r in rows if r["id"].startswith("l"))) for k in sorted(d["electorate"])]
    d = ST.election_now(concluded(rows + votes), OBJ)[1]
    return concluded(rows + votes + [CN.built(d, d["winner"])])


def fixture(with_refs):
    """For the crate (tests/election_now.rs): the line cases and the six rooms, each with who holds the duty for each reader asked, and the function's
    own cases (the acceptance, the changes stated void, the answer)."""
    readers, fn = [], []
    with FX.flags(early="on"):
        made = {}
        def add(name, S2, rds):
            refs = {}
            readers.append({"name": name, "rows": with_refs(S2.rows, refs), "refs": refs, "c": [bool(S2.C.get(r["id"])) for r in S2.rows],
                            "readers": [[rd, sorted(holder(S2, rd))] for rd in rds]})
            return readers[-1]
        for votes_for in sorted({v for _n, v, _r, _w in LINE_CASES}):
            S2, a = line_world(votes_for)
            made[votes_for] = add("the worked room, the ballots of A to F: " + votes_for, S2, [None] + list("ABCDEF"))
            voids = {"CCCCCC": [(), ("k2",), ("k1", "k3"), ("k2", "k3"), ("k1", "k2", "k3")], "BBCCBF": [(), ("k2",)]}.get(votes_for, [()])
            made[votes_for]["on_rest"] = [[a["id"], list(v), ST.acceptance_on_rest(S2, a, frozenset(v))] for v in voids] + [["k1", [], None]]
        for name in SIX:
            S2 = six_world(name)
            add("one of the six rooms of 0.22.2: " + name, S2, [None] + sorted({r["signer"] for r in S2.rows if r["kind"] in ("ack", "ballot", "offer", "withdraw")}))
    return {"about": "read under seat.json's law", "lock": "text", "early_close": "on", "cases": readers}


LINE_PLANTS = ("acceptance_any_void_head", "acceptance_rest_every_head", "acceptance_rest_unasked", "acceptance_all_void_seats")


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
    for b in base["line"]: print("a reader's line sets the acceptance aside:", b[:250])
    if base["line"]: base["bad"].append("a reader's own line sets an acceptance aside in %d worlds: %s" % (len(base["line"]), base["line"][:3]))
    lp = line_problems()
    for b in lp: print(b[:300])
    base["bad"] += lp
    for p in LINE_PLANTS:
        got = line_problems(p)
        missed += not got
        print("  plant %-36s %s" % (p, "caught: %d line cases" % len(got) if got else "NOT CAUGHT"))
    ok = not base["bad"] and not missed
    print("RESULT: %s: %d worlds, %d open with a winner and the close, %d acceptances built, %d concluded, %d seated for every reader, %d leave the room unlocked with a holder; "
          "%d line cases; %d of %d planted breaks caught" % ("ok" if ok else "problems", base["worlds"], base["answers"], base["built"], base["concludes"], base["seated"],
                                                               base["unlocked"], len(LINE_CASES) + 8, len(PLANTS) + len(LINE_PLANTS) - missed, len(PLANTS) + len(LINE_PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
