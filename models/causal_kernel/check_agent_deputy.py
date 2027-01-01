#!/usr/bin/env python3
"""
check_agent_deputy.py: an agent's key as a moderator's DEPUTY, in an ordinary room, a private room and a public room (DEPUTY_ACT.md, "An agent as a deputy").

The moderator M holds `moderate`, `slash` and `takedown`; the deputy is an agent's key AG with a first record of its own, owned by a person O through an
owner-binding. M's edge names the seat it hangs from (`under`); AG accepts it with its own key; AG's act states that edge (`under_edge`). Every case is a
hand-written answer, read in every arrival order of its rows, and each planted break must change an answer.

An ask is a tuple whose last element is the answer:
    ("c", row, want)            the row concludes
    ("f", row, want)            the act is in force (seat.act_in_force: the end rule)
    ("item", want)              what the room's item c1 is: "held" or "shown" (moderation.item_state)
    ("keep", row, want)         a moderator's keep counts (moderation.keep_counts)
    ("down", want)              c1 is taken down (withdraws.taken_down)
    ("stands", key, scope, want)  the key holds the scope over the room
    ("locked", want)            the room is locked
    ("roster", key, want)       the key is on the room's roster (member or agent)
    ("lift", row, want)         the members' lift row concludes

    python3 -I check_agent_deputy.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
import window as WN  # noqa: E402
import moderation as M  # noqa: E402
import withdraws as WD  # noqa: E402
import election_fixtures as FX  # noqa: E402

CK = ST.CK
T, F = True, False
OBJ = "g"
FX.RULE = lambda r, P, past: WN.rule(r, P, past)
CASES = []


def case(cid, name, rows, asks, rule, **kw):
    CASES.append((cid, name, rows, asks, rule, kw))


# ---- the room ------------------------------------------------------------------------------------------------------------------
KEYS = tuple("p%d" % i for i in range(1, 7))
# p1 is M: it holds `moderate`, `slash` and `takedown`; p6 holds `review`; p2 to p6 are members; p3 posts the item c1
G = ST.found("g", "p1", KEYS, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",), "review": ("p6",)}, cosigners=KEYS[1:])
C1 = CK.row("c1", "post", "p3", ("g",), room="g")
BASE = [G, C1]


def owner_rows(o):
    """The agent's own record, its owner O's own list (a first record of O's own) and the owner-binding (CC 3.2): names the agent's key and O."""
    so = ST.offer("S" + o, o, (o,), "self", "@", "self", identity=("user",))
    rag = ST.offer("rag", "AG", "AG", "registered", "AG", "self", identity=("agent",))
    bag = ST.offer("bAG", "AG", o, "owner", "AG", "self", ("rag", "S" + o), cosigners=(o,))
    return [so, rag, bag]


def add_to_list(o, names=()):
    """AG's key also named on O's device list, by a row that names AG's own record `names` (KEY_KIND.md 5c: a machine's key there)."""
    return ST.offer("aAG", o, "AG", "self", "S" + o, "group", ("S" + o,) + tuple(names), head=("S" + o,), policy="self_roster_add", counted="self",
                    cosigners=("AG",))


AGENT = owner_rows("o9")                 # an owner who is no member of the room
AGN = ("rag", "bAG")                     # what every row of the agent names: its own record and the binding


def edge(scope="slash", i="e1", signer="p1", to="AG", under="g", **kw):
    """M's edge (or a further edge): a delegation of `scope` to `to`, hanging from the edge `under` (CC 4.5.5)."""
    return ST.offer(i, signer, to, scope, OBJ, "seat", (under,), under=under, **kw)


def acc(i="ae", signer="AG", of="e1", names=()):
    return ST.accept(i, signer, of, names=tuple(names) + (AGN if signer == "AG" else ()))


ACC_OF = {"e1": "ae", "e2": "af", "e3": "ag", "e4": "ah", "e5": "ai"}


def act(kind, i="a", signer="AG", edge_id="e1", head=("g",), names=(), accepted=True, **kw):
    """A lone act. The deputy's act states the edge it acts under (`under_edge`) and names it, its acceptance and its own records; a holder's names none."""
    dep = signer == "AG" and edge_id is not None
    kw = dict(kw, under_edge=edge_id) if dep else kw
    nm = tuple(head) + tuple(names) + ((edge_id,) + AGN + ((ACC_OF[edge_id],) if accepted else ()) if dep else ())
    return ST.R(i, kind, signer, nm, obj=OBJ, head=tuple(head), window="moderation_overturn", **kw)


def qw(i="a", **kw): return act("quarantine:withhold", i, target="p4", **kw)
def sp(i="a", **kw): return act("slashing:proven_rogue", i, target="p4", **kw)
def td(i="a", names=(), **kw): return act("takedown_notice:dmca512", i, names=("c1",) + tuple(names), of="c1", **kw)
def cw(i="a", names=(), **kw): return act("content_class:harm", i, names=("c1",) + tuple(names), of="c1", **kw)
def keep(i="a", names=(), **kw): return dict(act("content_class:harm", i, names=("c1",) + tuple(names), of="c1", **kw), kind="approve_keep")


# a second agent AG2 seated by the room's count: the moderator removes it alone
def admit(i, who, signers, heads, scope="member", joiner=True):
    return ST.offer(i, signers[0], who, scope, OBJ, "group", tuple(heads), head=tuple(heads), policy="community_invite",
                    cosigners=tuple(signers[1:]) + ((who,) if joiner else ()))


SEAT2 = admit("s2", "AG2", ("p1", "p2", "p3", "p4"), ("g",), "agent")
R2 = ST.offer("r2", "AG2", "AG2", "registered", "AG2", "self", identity=("agent",))


def rm(i="a", **kw):
    """The lone removal of ANOTHER agent's key, AG2: a counted unseat of its agent seat signed by one key (CC 4.5.13), naming the overturn's window."""
    dep = kw.get("edge_id", "e1") is not None and kw.get("signer", "AG") == "AG"
    e = kw.pop("edge_id", "e1")
    sg = kw.pop("signer", "AG")
    head = kw.pop("head", ("s2",))
    nm = tuple(head) + tuple(kw.pop("names", ())) + ((e,) + AGN + (ACC_OF[e],) if dep else ())
    extra = {"under_edge": e} if dep else {}
    return ST.unseat(i, sg, "AG2", "agent", OBJ, "group", nm, head=tuple(head), policy="community_remove", window="moderation_overturn", **extra)


# ---- reading --------------------------------------------------------------------------------------------------------------------
def state(rows, plant=None, arrive=False):
    with FX.planted(plant), FX.flags(early="off"):
        return FX.world(rows, arrive)


def ask(S, a):
    k = a[0]
    if k == "c": return bool(S.C.get(a[1]))
    if k == "f": return bool(S.C.get(a[1])) and bool(ST.act_in_force(S, a[1], None))
    if k == "item": return M.item_state(S, "c1", OBJ)["item"]
    if k == "keep": return bool(M.keep_counts(S, a[1], OBJ))
    if k == "down": return bool(WD.taken_down(S, "c1"))
    if k == "stands": return bool(ST.Seats(S).stands(a[1], a[2], OBJ))
    if k == "locked": return bool(ST.room_locked(list(S.Cs), OBJ, S.by))
    if k == "roster": return a[1] in ST.Seats(S).roster(OBJ)
    raise ValueError(k)


def answers(rows, asks, plant=None, arrive=False):
    with FX.planted(plant), FX.flags(early="off"):
        S = FX.world(rows, arrive)
        return [ask(S, a) for a in asks]


def run_case(c, plant=None, arrive=False, rows=None):
    cid, name, rws, asks, rule, kw = c
    return answers(rws if rows is None else rows, asks, plant, arrive)


# ---- 1. who the agent is in the room ----------------------------------------------------------------------------------------------
E_SL, ACC1 = edge("slash"), acc()
ALL = [("c", "a", T), ("f", "a", T)]
NONE = [("c", "a", F)]
# (a) the agent is seated in the room as an agent; the act names the head that seats it
SAG = admit("sag", "AG", ("p1", "p2", "p3", "p4"), ("g",), "agent")
case("A01", "(1a) the agent is seated in the room as an agent: its act under the edge counts and is in force",
     BASE + AGENT + [SAG, E_SL, ACC1, qw(head=("sag",), names=("sag",))], ALL + [("stands", "AG", "slash", F), ("roster", "AG", T)], "1a")
case("A02", "(1a) the same, and the seated agent is no holder: the seat the edge gives it is nobody's",
     BASE + AGENT + [SAG, E_SL, ACC1], [("stands", "AG", "slash", F), ("stands", "AG", "agent", T)], "1a")
# (b) the agent is no member at all: a deputy needs no membership
case("A03", "(1b) the agent is no member and holds no seat of any kind: its act under the edge counts (a deputy needs no membership)",
     BASE + AGENT + [E_SL, ACC1, qw()], ALL + [("roster", "AG", F)], "1b")
case("A04", "(1b) the same act stating no edge: the signer holds nothing, it concludes nothing", BASE + AGENT + [E_SL, ACC1, qw(edge_id=None, names=("e1", "ae"))],
     NONE, "1b")
case("A05", "(1b) a key with no record of its own, no owner and no edge of any kind signs the act: nothing", BASE + [qw(edge_id=None)], NONE, "1b")
# (c) the agent's key is also on its owner's device list (the act is the agent's own, under its edge: never the owner's, never nobody's)
for o, label in (("p1", "O is M itself"), ("p2", "O is another member"), ("o9", "O is no member")):
    own = owner_rows(o)
    lst = add_to_list(o, names=("rag",))
    rows = BASE + own + [lst]
    names = ("aAG",) + (("S" + o,) if o != "o9" else ())
    cid = "A06" + {"p1": "a", "p2": "b", "o9": "c"}[o]
    case(cid, "(1c) %s, and the agent's key is on O's list by a row that names its own record: the act under its edge counts" % label,
         rows + [E_SL, ACC1, qw(names=("aAG",))], ALL, "1c")
    case(cid + "n", "(1c) %s: the same act stating no edge counts for nothing: it is the agent's own, never read as O's" % label,
         rows + [E_SL, ACC1, qw(edge_id=None, names=("aAG", "rag", "bAG", "e1", "ae"), signer="AG")], NONE, "1c")
# the list names the key with no record of its own in the row's past: it is the person's device (KEY_IN_ROOM.md 2a, 1); the act is the person's
own1 = owner_rows("p1")
case("A06d", "(1c) O is M, AG is on M's list by a row that names no record, and the act names none: it is M's device and the act is M's own, with no edge",
     BASE + [own1[0], add_to_list("p1"), ST.R("a", "quarantine:withhold", "AG", ("g", "aAG", "Sp1"), obj=OBJ, head=("g",), window="moderation_overturn", target="p4")],
     [("c", "a", T)], "1c")
# 2. two consents
case("A07", "(2) the edge by M and the acceptance by the agent's own key: the act counts", BASE + AGENT + [E_SL, ACC1, qw()], ALL, "2")
case("A08", "(2) the acceptance signed by O's key, not the agent's: no acceptance of the agent's, the act counts for nothing",
     BASE + AGENT + [E_SL, ST.accept("ae", "o9", "e1"), qw(accepted=False, names=("ae",))], NONE, "2")
case("A09", "(2) no acceptance at all: nothing", BASE + AGENT + [E_SL, qw(accepted=False)], NONE, "2")
# 3. every act a moderator does alone (the agent has the three duties by three edges)
E3 = [edge("slash", "e1"), edge("takedown", "e2"), edge("moderate", "e3")]
AC3 = [acc("ae", of="e1"), acc("af", of="e2"), acc("ag", of="e3")]
D3 = BASE + AGENT + [SEAT2, R2] + E3 + AC3
case("A10", "(3) a quarantine withhold under a `slash` edge: counts, in force", D3 + [qw(edge_id="e1")], ALL, "3")
case("A11", "(3) a slashing verdict under a `slash` edge: counts, in force", D3 + [sp(edge_id="e1")], ALL, "3")
case("A12", "(3) a takedown notice under a `takedown` edge: counts, in force, the content is taken down",
     D3 + [td(edge_id="e2")], ALL + [("down", T)], "3")
case("A13", "(3) a content withhold under a `moderate` edge: the item is held", D3 + [cw(edge_id="e3")], [("c", "a", T), ("item", "held")], "3")
case("A14", "(3) a moderator's keep under a `moderate` edge counts", D3 + [keep(edge_id="e3")], [("keep", "a", T)], "3")
case("A15", "(3) a lone removal of ANOTHER agent's key under a `moderate` edge: it counts, in force, the key is out",
     D3 + [rm(edge_id="e3")], [("c", "a", T), ("f", "a", T), ("roster", "AG2", F)], "3")
QR = lambda signer="AG", names=(), **kw: act("quarantine:release", "r", signer=signer, target="a", names=("a",) + tuple(names), **kw)
case("A16", "(3) the deputy's release of its own withhold: the withhold is lifted", D3 + [qw(edge_id="e1"), QR(edge_id="e1")],
     [("c", "a", T), ("c", "r", T), ("f", "a", F)], "3")
# the same acts stating no edge: nothing
case("A17", "(3) the same quarantine, stating no edge: nothing", D3 + [qw(edge_id=None)], NONE, "3")
case("A18", "(3) the same takedown, stating no edge: nothing, and the content stands", D3 + [td(edge_id=None)], NONE + [("down", F)], "3")
case("A19", "(3) the same content withhold, stating no edge: the member's flag is a proposal, the item is shown", D3 + [cw(edge_id=None)], [("item", "shown")], "3")
case("A20", "(3) the same keep, stating no edge: does not count", D3 + [keep(edge_id=None)], [("keep", "a", F)], "3")
case("A21", "(3) the same lone removal, stating no edge: nothing", D3 + [rm(edge_id=None)], [("c", "a", F), ("roster", "AG2", T)], "3")
# an edge of another duty does not cover
case("A22", "(3) a quarantine under a `takedown` edge: not covered", D3 + [qw(edge_id="e2")], NONE, "3")
case("A23", "(3) a takedown under a `slash` edge: not covered", D3 + [td(edge_id="e1")], NONE + [("down", F)], "3")
case("A24", "(3) a content withhold under a `slash` edge: not covered, the item is shown", D3 + [cw(edge_id="e1")], [("item", "shown")], "3")
case("A25", "(3) a keep under a `takedown` edge: not covered", D3 + [keep(edge_id="e2")], [("keep", "a", F)], "3")
case("A26", "(3) a lone removal under a `slash` edge: not covered", D3 + [rm(edge_id="e1")], [("c", "a", F), ("roster", "AG2", T)], "3")

PLANTS = []


def main():
    problems, n_orders = [], 0
    for c in CASES:
        cid, name, rows, asks, rule, kw = c
        want = [a[-1] for a in asks]
        got = run_case(c)
        if got != want:
            problems.append("%s %s: got %s, expected %s" % (cid, name, got, want))
        for p in FX.orders(rows):
            n_orders += 1
            if run_case(c, arrive=True, rows=[rows[0]] + list(p)) != got:
                problems.append("%s: order %s differs" % (cid, [r["id"] for r in p]))
                break
    caught = 0
    for plant, rule in PLANTS:
        hit = [c[0] for c in CASES if run_case(c, plant) != [a[-1] for a in c[3]]]
        caught += bool(hit)
        print("  plant %-26s %-46s %s" % (plant, rule, "caught by %d: %s" % (len(hit), ",".join(hit[:5])) if hit else "NOT CAUGHT"))
        if not hit: problems.append("plant %s not caught" % plant)
    for p in problems: print(p)
    print("RESULT: %s: %d cases, %d arrival orders, %d of %d planted breaks caught" % ("ok" if not problems else "%d problems" % len(problems), len(CASES), n_orders, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
