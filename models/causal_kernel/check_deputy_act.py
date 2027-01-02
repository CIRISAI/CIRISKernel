#!/usr/bin/env python3
"""
check_deputy_act.py: a deputy's act counts under the seat it hangs from (CC 4.5.4, CC 4.5.5; issue 186 of the kernel). DEPUTY_ACT.md states
each rule with its sentence. The act states the edge it acts under (`under_edge`, the host's fact `SeatRow::under_edge`); the edge states the row
it hangs from (`under`). Every case is a hand-written answer, read in every arrival order of its rows above the first.

    python3 -I check_deputy_act.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_fixtures as FX
from election_fixtures import ST, CK, T, F, OBJ  # noqa: F401
import window as WN  # noqa: E402

FX.RULE = lambda r, P, past: WN.rule(r, P, past)
CASES = []


def case(cid, name, rows, asks, rule, **fl):
    CASES.append((cid, name, rows, asks, rule, fl))


KEYS = tuple("p%d" % i for i in range(1, 10))
# p1 holds `moderate`, `slash` and `takedown`; the rest are members, none holds a duty
G = ST.found("g", "p1", KEYS, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",)}, cosigners=KEYS[1:])
EDGE = lambda i="e1", signer="p1", to="p3", scope="slash", under="g", **kw: ST.offer(i, signer, to, scope, OBJ, "seat", (under,), under=under, **kw)
ACC = lambda i="ae", signer="p3", of="e1": ST.accept(i, signer, of)


def act(i="qw", signer="p3", edge="e1", kind="quarantine:withhold", target="p4", names=("ae",), **kw):
    """A lone act of `slash`; `edge` the row it acts under (None: it states none)."""
    kw = dict(kw, under_edge=edge) if edge is not None else kw
    return ST.R(i, kind, signer, ("g",) + tuple(names) + ((edge,) if edge else ()), obj=OBJ, head=("g",), window="moderation_overturn",
                target=target, **kw)


OK = [("qw", "concludes", T)]
NO = [("qw", "concludes", F)]
LAY = ST.withdraw("lay", "p1", "g", ("g",), scope="slash")             # the delegator lays down the seat the edge hangs from

# 1. a deputy's act counts
case("D01", "the deputy's act, under its accepted edge to the delegator's live seat, counts", [G, EDGE(), ACC(), act()], OK, "R1")
case("D02", "the same act stating no edge: the signer holds nothing, it concludes nothing", [G, EDGE(), ACC(), act(edge=None, names=("ae", "e1"))], NO, "R1")
case("D03", "the deputy is no holder: its seat is nobody's", [G, EDGE(), ACC()], [("p3", "slash", F)], "R1")
# 2. whose edge, what it covers
case("D04", "an act of another key than the edge's delegate counts for nothing", [G, EDGE(), ACC(), act(signer="p4", target="p5")], NO, "R2")
case("D05", "an edge the deputy never accepted: the act counts for nothing (two consents)", [G, EDGE(), act(names=())], NO, "R2")
case("D06", "an edge of another duty does not cover a `slash` act", [G, EDGE(scope="takedown"), ACC(), act()], NO, "R2")
# 3. the seat it hangs from is live at the head the act names
case("D07", "the delegator laid the seat down, the act with the lay-down in its past: deputy_under_not_held, it counts for nothing",
     [G, EDGE(), ACC(), LAY, act(names=("ae", "lay"))], NO, "R3")
case("D08", "the lay-down concurrent with the act: the seat is live at the head the act names, the act counts",
     [G, EDGE(), ACC(), LAY, act()], OK, "R3")
case("D09", "an edge under a seat that the delegator does not hold: the act counts for nothing",
     [G, EDGE(signer="p2"), ACC(), act()], NO, "R3")
# 4. the edge ends with its own withdrawal
case("D10", "the delegator withdraws the edge, the act with the withdrawal in its past: no count", [G, EDGE(), ACC(), ST.withdraw("wd", "p1", "e1", ("e1",)),
     act(names=("ae", "wd"))], NO, "R4")
case("D11", "the deputy withdraws its own edge: no count", [G, EDGE(), ACC(), ST.withdraw("wd", "p3", "e1", ("e1",)), act(names=("ae", "wd"))], NO, "R4")
case("D12", "the withdrawal concurrent with the act: the act counts at its own head", [G, EDGE(), ACC(), ST.withdraw("wd", "p1", "e1", ("e1",)), act()], OK, "R4")
# 5. a further delegation
E2 = lambda **kw: EDGE("e2", "p3", "p4", "slash", "e1", **kw)
A2 = ST.accept("af", "p4", "e2")
case("D13", "a further delegation of an edge that grants none: deputy_sub_delegation_not_granted",
     [G, EDGE(), ACC(), E2(), A2, act("qx", "p4", "e2", target="p5", names=("ae", "af"))], [("qx", "concludes", F)], "R5")
case("D14", "the same where the edge grants `sub`: the deputy's deputy acts",
     [G, EDGE(sub=True), ACC(), E2(), A2, act("qx", "p4", "e2", target="p5", names=("ae", "af"))], [("qx", "concludes", T)], "R5")
case("D15", "a hop wider than the edge it hangs from does not cover (attenuation)",
     [G, EDGE(sub=True, scope="slash"), ACC(), EDGE("e2", "p3", "p4", "duty", "e1"), A2, act("qx", "p4", "e2", target="p5", names=("ae", "af"))], [("qx", "concludes", F)], "R5")


def chain(n):
    """n edges: p1 -> p2? no: p1 -> p3, p3 -> p4, ... each carrying `sub`, each accepted; the act by the last delegate."""
    ks = ["p1"] + ["p%d" % i for i in range(3, 3 + n)]
    rows = [G]
    for i in range(n):
        rows += [EDGE("e%d" % (i + 1), ks[i], ks[i + 1], "slash", "g" if i == 0 else "e%d" % i, sub=True),
                 ST.accept("a%d" % (i + 1), ks[i + 1], "e%d" % (i + 1))]
    return rows + [act("qw", ks[-1], "e%d" % n, target="p2", names=tuple("a%d" % i for i in range(1, n + 1)))]


case("D16", "a chain of five edges counts", chain(5), OK, "R6")
case("D17", "a chain of six edges: deputy_depth_exceeded", chain(6), NO, "R6")
# 7. the end an edge's own row states closes as a seat's stated end does: a held row that names the edge, and its landing (answer 7)
EH = lambda at=100, signer="p2": ST.send_held("eh", signer, "e1", at, names=("e1",))
EL = lambda signer="p2": ST.send_land("el", signer, "eh", 101, names=("eh",))
case("D20", "the edge states an end; the held row at it and its landing in the act's past: the edge has ended, the act counts for nothing",
     [G, EDGE(expires_at=100), ACC(), EH(), EL(), act(names=("ae", "el"))], NO, "R7")
case("D21", "the landing concurrent with the act: until the landing the edge stands for every act", [G, EDGE(expires_at=100), ACC(), EH(), EL(), act()], OK, "R7")
case("D22", "a held row before the end has not run it: the edge stands", [G, EDGE(expires_at=100), ACC(), EH(at=99), EL(), act(names=("ae", "el"))], OK, "R7")
case("D23", "a landing by a key that is no member closes nothing", [G, EDGE(expires_at=100), ACC(), EH(signer="zz"), EL(signer="zz"), act(names=("ae", "el"))], OK, "R7")
# 8. what a deputy may not do: the seat's own acts (answer 8)
case("D24", "a deputy confers the duty on a member: it seats nobody", [G, EDGE(), ACC(), ST.offer("cf", "p3", "p5", "slash", OBJ, "seat", ("g", "e1"), under="e1"), ST.accept("ac5", "p5", "cf")],
     [("p5", "slash", F)], "R8")
case("D25", "a deputy lays the delegator's seat down: it ends nothing", [G, EDGE(), ACC(), ST.withdraw("ld", "p3", "g", ("g", "e1"), scope="slash")], [("p1", "slash", T)], "R8")
X = ST.offer("x", "p5", "p6", "slash", OBJ, "self", ("g",))          # a conferral by a key that holds nothing: it concludes nothing
case("D18", "an edge that hangs from a row that concluded nothing concludes nothing: its act counts for nothing",
     [G, X, EDGE(under="x"), ACC(), act()], NO, "R3")
case("D19", "an act of the delegator's own (no deputy) still counts as a holder's", [G, act("qw", "p1", None, names=())], OK, "R1")
LAYS = [ST.withdraw("l%d" % i, "p1", "g", ("g",), scope=d) for i, d in enumerate(("moderate", "slash", "takedown"))]
PLANTS = [(p, p, r) for p, r in (
    ("deputy_act_unread", "R1: a deputy's act counts"), ("deputy_signer_unread", "R2: the edge's delegate signs"),
    ("deputy_accept_unread", "R2: two consents"), ("deputy_scope_unread", "R2: the scope is covered, and attenuates"),
    ("deputy_seat_live_unread", "R3: the seat is live at the head"), ("deputy_withdrawal_unread", "R4: the edge ends by withdrawal"),
    ("deputy_sub_unread", "R5: sub_delegation is granted"), ("deputy_depth_unread", "R6: five edges at most"), ("deputy_edge_end_unread", "R7: an edge's stated end closes by a landing"))]


def extras():
    """A deputy holds no seat, so it keeps no room from locking: the delegator lays every duty down and the room is locked."""
    bad = []
    rows = [G, EDGE(), ACC()] + LAYS
    for plant, want in ((None, True), ("deputy_edge_seats", False)):
        with FX.planted(plant):
            ST.forget_memos()
            S = CK.concluded(CK.kept(list(rows)), FX.RULE)
            got = ST.room_locked(list(S.Cs), "g", S.by)
        if got != want: bad.append("the room with only a deputy left: locked %s with plant %s, expected %s" % (got, plant, want))
    print("host answers:", "ok, 2 answers (1 plant)" if not bad else "; ".join(bad))
    return 1 if bad else 0


def main():
    return FX.run(CASES, PLANTS, (), None, {}) or extras()


if __name__ == "__main__":
    sys.exit(main())
