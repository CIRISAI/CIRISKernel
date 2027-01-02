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


def act(kind, i="a", signer="AG", edge_id="e1", head=("g",), names=(), accepted=True, as_deputy=None, **kw):
    """A lone act. The deputy's act states the edge it acts under (`under_edge`) and names it, its acceptance and its own records; a holder's names none."""
    dep = (signer == "AG" if as_deputy is None else as_deputy) and edge_id is not None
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
    if k == "lift": return bool(S.C.get(a[1]))
    if k == "voted": return a[1] in ST.election_now(S, OBJ)[1]["voted"]
    raise ValueError(k)


import contextlib  # noqa: E402
import copy_row as CP  # noqa: E402


@contextlib.contextmanager
def planted(plant):
    """A planted break: a name of seat.MUT, or `wn:` a name of window.MUT."""
    if plant and plant.startswith("wn:"):
        WN.MUT.add(plant[3:])
        try:
            yield
        finally:
            WN.MUT.discard(plant[3:])
    else:
        with FX.planted(plant):
            yield


def announced(key, node="n1"):
    """The host's facts of `key`: a node it has an occurrence on, whose owner is announced (federation scope; public_rooms.acceptance_counts)."""
    b = CP.row("b1", "ownership:owner:node:v1", signer=node, scope="federation", named=[key])
    return (key, ([node], {"bindings": {node: b}, "owners": {node: key}}))


def answers(rows, asks, plant=None, arrive=False, facts=None):
    """`facts`: (key, the host's facts of it) for a public room's door, or None (the host states nothing)."""
    ST.JOINER_NODES.append(None if facts is None else (lambda k: facts[1] if k == facts[0] else ((), {})))
    try:
        with planted(plant), FX.flags(early="off"):
            S = FX.world(rows, arrive)
            return [ask(S, a) for a in asks]
    finally:
        ST.JOINER_NODES.pop()


def run_case(c, plant=None, arrive=False, rows=None):
    cid, name, rws, asks, rule, kw = c
    return answers(rws if rows is None else rows, asks, plant, arrive, kw.get("facts"))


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
# the act's signer must be the edge's delegate: the agent's own key. Not O's key (the agent's acts are its own rows, never the user's), not another member's
case("A06e", "(1) O's own key signs an act that states the agent's edge: it is not the edge's delegate, nothing (the agent's rows are its own, never the user's)",
     BASE + AGENT + [E_SL, ACC1, qw(signer="o9", as_deputy=True)], NONE, "1")
case("A06f", "(1) another member's key signs an act that states the agent's edge: nothing", BASE + AGENT + [E_SL, ACC1, qw(signer="p2", as_deputy=True)], NONE, "1")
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


# ---- 4. what the deputy is not ----------------------------------------------------------------------------------------------------
# a room whose one duty holder is p1 (no other holder), so that the lay-down locks it
ONE = ST.found("g", "p1", KEYS, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",)}, cosigners=KEYS[1:])
LAYS = [ST.withdraw("l%d" % i, "p1", "g", ("g",), scope=d) for i, d in enumerate(("moderate", "slash", "takedown"))]
LAYN = tuple(l["id"] for l in LAYS)
ON = [ONE, C1] + AGENT + [E_SL, ACC1]
case("A30", "(4) M lays every duty down: the room is locked, though the agent holds an edge (it keeps no room from locking)", ON + LAYS, [("locked", T)], "4")
case("A31", "(4) the agent's act with M's lay-down of `slash` in its past: deputy_under_not_held, nothing", ON + [LAYS[1], qw(names=("l1",))], NONE, "4")
case("A32", "(4) the lay-down concurrent with the act: the act counts at its own head", ON + [LAYS[1], qw()], [("c", "a", T)], "4")
case("A33", "(4) M lays down all three, the act has them in its past: nothing (the room is locked, and the seat is not live)", ON + LAYS + [qw(names=LAYN)], NONE, "4")
# an election ballot: the agent is no voice
EL = FX.room(5)
EEDGE = ST.offer("e1", "A", "AG", "moderate", "g", "seat", ("g",), under="g")
case("A34", "(4) a ballot in the election of a moderator by the agent whose edge hangs from the seat that was laid down: no voice, it is not counted",
     [EL, FX.LM, EEDGE, ST.accept("ae", "AG", "e1", names=AGN), FX.ballot("bx", "AG", ("B",), names=("lm", "e1", "ae")), FX.ballot("bb", "B", ("C",))] + owner_rows("o9"),
     [("voted", "AG", F), ("voted", "B", T)], "4")
case("A35", "(4) the ballot of a member is a voice", [EL, FX.LM, FX.ballot("bx", "B", ("B",))], [("voted", "B", T)], "4")
# accept, lay down, confer
case("A36", "(4) the agent confers `slash` on a member under its edge: it seats nobody", BASE + AGENT + [E_SL, ACC1,
     ST.offer("cf", "AG", "p5", "slash", OBJ, "seat", ("g", "e1") + AGN, under="e1"), ST.accept("ac5", "p5", "cf")], [("stands", "p5", "slash", F)], "4")
case("A37", "(4) the agent lays the seat down (a withdrawal of M's founding seat): it ends nothing, M still holds", BASE + AGENT + [E_SL, ACC1,
     ST.withdraw("ld", "AG", "g", ("g", "e1", "rag", "bAG"), scope="slash")], [("stands", "p1", "slash", T)], "4")
case("A38", "(4) the agent accepts the seat M confers on another member: that acceptance is nobody's, the member holds nothing",
     BASE + AGENT + [E_SL, ACC1, ST.offer("cf", "p1", "p5", "slash", OBJ, "seat", ("g",), under="g"), ST.accept("ac5", "AG", "cf", names=AGN)],
     [("stands", "p5", "slash", F)], "4")
# a further edge
E2A = edge("slash", "e2", "AG", "p4", "e1")
A2A = ST.accept("af", "p4", "e2")


def hop(sub):
    return BASE + AGENT + [edge("slash", sub=sub), ACC1, E2A, A2A, ST.R("a", "quarantine:withhold", "p4", ("g", "e2", "e1", "ae", "af", "rag", "bAG"), obj=OBJ, head=("g",),
                                                                      window="moderation_overturn", target="p5", under_edge="e2")]


case("A39", "(4) the agent appoints a further deputy under an edge that grants `sub_delegation`: the second deputy's act counts", hop(True), [("c", "a", T)], "4")
case("A40", "(4) the same under an edge that grants none: deputy_sub_delegation_not_granted, nothing", hop(False), [("c", "a", F)], "4")

# the end of M's seat after the act: the act counts at its own head and is out of force from the end on (E2), unless a clean receipt keeps it
LATE = ST.withdraw("late", "p1", "g", ("g", "a"), scope="slash")
case("A51", "(4) M lays `slash` down after the agent's act (the act in the lay-down's past): the act counts, and is out of force from there (the end rule)",
     BASE + AGENT + [E_SL, ACC1, qw(), LATE], [("c", "a", T), ("f", "a", F)], "4")
case("A52", "(4) the same where another holder of `slash` receipts the act first: it stays in force",
     [ST.found("g", "p1", KEYS, {"moderate": ("p1",), "slash": ("p1", "p2"), "takedown": ("p1",)}, cosigners=KEYS[1:]), C1] + AGENT + [E_SL, ACC1, qw(),
      CK.row("rk", "ack", "p2", ("a",), of="a"), LATE], [("c", "a", T), ("f", "a", T)], "4")
case("A53", "(4) M lays `moderate` down after the agent's keep: the keep goes on counting (a keep is no act in force)",
     BASE + AGENT + [edge("moderate"), ACC1, keep(), ST.withdraw("late", "p1", "g", ("g", "a"), scope="moderate")], [("keep", "a", T)], "4")
# an end of M's seat concurrent with the agent's release or keep cuts it, as it cuts a holder's (the act stands on M's seat)
LCON = ST.withdraw("lc", "p1", "g", ("g",), scope="slash")
case("A54", "(4) the agent withholds, then releases its own withhold; M lays `slash` down concurrent with the release: the release is cut, the withhold goes on",
     BASE + AGENT + [E_SL, ACC1, qw(), QR(edge_id="e1"), LCON], [("c", "r", T), ("f", "r", F)], "4")
case("A55", "(4) the agent's keep concurrent with M's lay-down of `moderate`: it does not count, as a holder's does not",
     BASE + AGENT + [edge("moderate"), ACC1, keep(), ST.withdraw("lc", "p1", "g", ("g",), scope="moderate")], [("keep", "a", F)], "4")
# ---- 5. the members' check on the agent's act --------------------------------------------------------------------------------------
def small(n):
    ks = tuple("p%d" % i for i in range(1, n + 1))
    return ST.found("g", "p1", ks, {"moderate": ("p1",), "slash": ("p1",)}, cosigners=ks[1:])


def lifted(n, who, ob, withdraw_by=None):
    """A room of n members; `who` (AG under its edge, or p1 itself) quarantines the last one; `ob` object; a lift names them."""
    tgt = "p%d" % n
    a = act("quarantine:withhold", "a", signer=who, edge_id="e1" if who == "AG" else None, target=tgt)
    os_ = [WN.answer("o" + k, k, "a", "object") for k in ob]
    lf = ST.offer("lf", "p2", (), "act", OBJ, "group", ("a",) + tuple("o" + k for k in ob) + ("g",), head=("g",), cites=("a",), policy="moderation_overturn", cosigners=())
    return [small(n)] + (AGENT + [edge("slash"), ACC1] if who == "AG" else []) + [a] + os_ + [lf]


for cid, n, ob, want, txt in (
        ("A41", 3, ("p2", "p3"), T, "a room of three, the two others object: two of three, lifted"),
        ("A42", 3, ("p1", "p2"), T, "a room of three, M and one other object: two of three, lifted (the author is the agent, no member, so M counts: ASKED 1)"),
        ("A43", 3, ("p2",), F, "a room of three, one objection: the floor of two is not met"),
        ("A44", 5, ("p1", "p2", "p3"), T, "a room of five, M and two others object: three of five, lifted (ASKED 1)"),
        ("A45", 5, ("p2", "p3", "p4"), T, "a room of five, three others object: lifted"),
        ("A46", 5, ("p2", "p3"), F, "a room of five, two objections: two of five, not lifted"),
        ("A47", 5, ("p1", "p2"), F, "a room of five, M and one other: two of five, not lifted")):
    case(cid, "(5) " + txt, lifted(n, "AG", ob), [("lift", "lf", want), ("f", "a", not want)], "5")
# the same objections against M's own act (M the author, apart): the counts differ where M objects
case("A48", "(5) the same act signed by M itself: a room of three, M and one other object: M's is no voice, not lifted", lifted(3, "p1", ("p1", "p2")), [("lift", "lf", F)], "5")
case("A49", "(5) the same act signed by M itself: a room of five, M and two others object: two of four, not lifted", lifted(5, "p1", ("p1", "p2", "p3")), [("lift", "lf", F)], "5")
# the agent's objection is no voice: M's act, the agent objects with one member
case("A50", "(5) the agent's objection to M's act is no voice: one member and the agent object in a room of three, not lifted",
     [small(3)] + AGENT + [act("quarantine:withhold", "a", signer="p1", edge_id=None, target="p3"), WN.answer("op2", "p2", "a", "object"),
                           dict(WN.answer("oAG", "AG", "a", "object"), names=("a", "rag", "bAG")),
                           ST.offer("lf", "p2", (), "act", OBJ, "group", ("a", "op2", "oAG", "g"), head=("g",), cites=("a",), policy="moderation_overturn", cosigners=())],
     [("lift", "lf", F)], "4")

# ---- 6. ends ----------------------------------------------------------------------------------------------------------------------
W1 = lambda signer="p1", names=(): ST.withdraw("wd", signer, "e1", ("e1",) + tuple(names))
case("A60", "(6) M withdraws the edge, the withdrawal in the act's past: nothing", BASE + AGENT + [E_SL, ACC1, W1(), qw(names=("wd",))], NONE, "6")
case("A61", "(6) the withdrawal concurrent with the act: the act counts at its own head", BASE + AGENT + [E_SL, ACC1, W1(), qw()], [("c", "a", T)], "6")
case("A62", "(6) the agent withdraws its own edge, in the act's past: nothing", BASE + AGENT + [E_SL, ACC1, W1("AG", AGN), qw(names=("wd",))], NONE, "6")
case("A63", "(6) O's key (not the agent's, not M's) withdraws the edge: it ends nothing", BASE + AGENT + [E_SL, ACC1, W1("o9"), qw(names=("wd",))], [("c", "a", T)], "6")
EH = lambda at=100, signer="p2": ST.send_held("eh", signer, "e1", at, names=("e1",))
EL_ = lambda signer="p2": ST.send_land("el", signer, "eh", 101, names=("eh",))
EX = BASE + AGENT + [edge("slash", expires_at=100), ACC1]
case("A64", "(6) the edge states an end, the held row and its landing in the act's past: the edge has ended, nothing", EX + [EH(), EL_(), qw(names=("el",))], NONE, "6")
case("A65", "(6) the landing concurrent with the act: until the landing the edge stands", EX + [EH(), EL_(), qw()], [("c", "a", T)], "6")
# M's seat ends each way
MW = lambda rows: BASE + AGENT + [E_SL, ACC1] + rows
case("A66", "(6) M lays down `slash`, in the act's past: nothing", MW([LAYS[1], qw(names=("l1",))]), NONE, "6")
RES = ST.resignation("rs", "p1", "g", ("g",))
case("A67", "(6) M resigns from the room (its stay ends), in the act's past: its seat is over, nothing", MW([RES, qw(names=("rs",))]), NONE, "6")
case("A68", "(6) the resignation concurrent with the act: counts", MW([RES, qw()]), [("c", "a", T)], "6")
XM = FX.remove("xm", "p1", ("p2", "p3", "p4", "p5"), ("g",))
case("A69", "(6) the room's count removes M, in the act's past: its seat is over, nothing", MW([XM, qw(names=("xm",), head=("xm",))]), NONE, "6")
RVA = ST.R("rv", "revoke", "AG", ("rag",), key="AG")
case("A70", "(6) the agent's key is revoked, the revocation in the act's past: nothing",
     MW([RVA, qw(names=("rv",))]), NONE + [("f", "a", F)], "6")
RVH = ST.R("rvh", "revoke", "p1", ("g",), key="p1")
case("A70h", "(6) for comparison, M's own key is revoked, the revocation in a lone act's past: the holder's act concludes nothing either (model and crate agree since the holder lane)",
     BASE + [RVH, act("quarantine:withhold", "a", signer="p1", edge_id=None, target="p4", names=("rvh",))], NONE + [("f", "a", F)], "6")
case("A71", "(6) the revocation concurrent with the act: counts", MW([RVA, qw()]), [("c", "a", T)], "6")
case("A72", "(6) O withdraws the owner-binding of the agent, in the act's past: the edge stands, the act counts (ASKED 2)",
     MW([ST.withdraw("wb", "o9", "bAG", ("bAG",)), qw(names=("wb",))]), [("c", "a", T)], "6")
# a moderator removes the agent's seated key alone: the edge, which needs no membership, stands on (ASKED 3)
LR = ST.unseat("rmA", "p1", "AG", "agent", OBJ, "group", ("sag",), head=("sag",), policy="community_remove", window="moderation_overturn")
case("A73", "(6) the agent is seated, M removes its key alone, the removal in the act's past: the edge stands, the act counts (ASKED 3)",
     BASE + AGENT + [SAG, E_SL, ACC1, LR, qw(head=("rmA",), names=("rmA",))], [("c", "a", T), ("roster", "AG", F)], "6")
case("A74", "(6) the removal of the agent's key concurrent with its act: counts", BASE + AGENT + [SAG, E_SL, ACC1, LR, qw(head=("sag",), names=("sag",))], [("c", "a", T)], "6")
# the agent removes its OWN key (a lone removal of itself, under its edge) (ASKED 4)
S_ME = ST.unseat("rmS", "AG", "AG", "agent", OBJ, "group", ("sag", "e3", "rag", "bAG", "ag"), head=("sag",), policy="community_remove", window="moderation_overturn", under_edge="e3")
case("A75", "(6) the agent, under a `moderate` edge, removes its own seated key by a lone removal: it counts and its seat is gone (pinned; ASKED 4)",
     BASE + AGENT + [SAG, edge("moderate", "e3"), acc("ag", of="e3"), S_ME], [("c", "rmS", T), ("roster", "AG", F)], "6")

# ---- 8. a chain through a person ------------------------------------------------------------------------------------------------------
def chain(sub, scope2="slash"):
    e1 = edge("slash", "e1", "p1", "p2", "g", sub=sub)
    e2 = edge(scope2, "e2", "p2", "AG", "e1")
    a = ST.R("a", "quarantine:withhold", "AG", ("g", "e2", "e1", "ae", "af", "rag", "bAG"), obj=OBJ, head=("g",), window="moderation_overturn", target="p4", under_edge="e2")
    return BASE + AGENT + [e1, ST.accept("ae", "p2", "e1"), e2, acc("af", of="e2"), a]


case("A80", "(8) M appoints the person p2 with `sub_delegation`, p2 appoints the agent: the agent's act counts", chain(True), ALL, "8")
case("A81", "(8) the same without `sub_delegation`: deputy_sub_delegation_not_granted, nothing", chain(False), NONE, "8")
case("A82", "(8) p2's edge to the agent wider than M's edge to p2: nothing (attenuation)", chain(True, "moderate"), NONE, "8")


# ---- 7. the owner's trace consent (agent_consent.py) ---------------------------------------------------------------------------------
# The text: "An agent's key acts under its seat in a room only under a consent to share its traces" (CC 4.5.4). A deputy that holds no seat in the room acts under
# no seat of its own there, so the consent is not asked of it (`not_bound`, `no_agent_seat`); a deputy that is also seated is bound like any seated agent's row.
# These cases are the model's alone (the crate's agent_consent reads no deputy: it asks the row's signer's seat, as here).
import agent_consent as AC  # noqa: E402
GRANT_ROW = CK.row("gr", "note", "N", ("g", "S" + "o9", "bN"), family=AC.GRANT, attested="N", subjects=("N", "o9", "AG"), placed="g")
BN = ST.offer("bN", "N", "o9", "owner", "N", "self", ("S" + "o9",), cosigners=("o9",))


def consent_row(cites=(), head=("g",), names=()):
    """The agent's deputy act as a row of the room that the consent rule reads: it names its room and the roster head, and cites the grant it acts under."""
    return dict(act("quarantine:withhold", "a", target="p4", head=head, names=tuple(names) + tuple(cites)), room="g", cites=tuple(cites))


CONSENT = []
CONSENT.append(("C01", "(7) an agent that holds no seat in the room acts as a deputy: its row is not bound by the consent (no seat to act under)",
                BASE + AGENT + [E_SL, ACC1, consent_row()], ("not_bound", "no_agent_seat")))
CONSENT.append(("C02", "(7) the agent is also seated and names no grant: the row concludes nothing for the consent (ASKED 5)",
                BASE + AGENT + [SAG, E_SL, ACC1, consent_row(head=("sag",), names=("sag",))], ("nothing", "no_grant")))
CONSENT.append(("C03", "(7) the agent is also seated and cites a grant of its owner's node: the row acts under it (ASKED 5)",
                BASE + AGENT + [SAG, BN, GRANT_ROW, E_SL, ACC1, consent_row(("gr",), head=("sag",), names=("sag", "bN"))], ("acts", "gr")))


def consent_answers():
    out = []
    for cid, name, rows, want in CONSENT:
        S = FX.world(rows)
        out.append((cid, name, AC.acts_under(S, "a"), want))
    return out


# ---- 9. a private room ----------------------------------------------------------------------------------------------------------------
# a private room: the roster seats room keys; m1 holds `moderate`, `slash` and `takedown`, m2 to m4 and q are members
PK = ("m1", "m2", "m3", "m4", "q")
PRIV = ST.found("g", "m1", PK, {"moderate": ("m1",), "slash": ("m1",), "takedown": ("m1",)}, cosigners=PK[1:], membership="private")
PC1 = CK.row("c1", "post", "q", ("g",), room="g")
PB = [PRIV, PC1]
PSAG = admit("sag", "AG", ("m1", "m2", "m3"), ("g",), "agent")


def pedge(scope="slash", i="e1", **kw): return edge(scope, i, signer="m1", **kw)


def pact(kind, i="a", **kw):
    r = act(kind, i, **kw)
    return r


def pqw(i="a", **kw): return act("quarantine:withhold", i, target="q", **kw)


PE, PA = pedge(), ACC1
case("P01", "(9) a private room, the agent seated as an agent (a voice of its own): its act under M's edge counts, in force",
     PB + AGENT + [PSAG, PE, PA, pqw(head=("sag",), names=("sag",))], ALL + [("roster", "AG", T)], "9")
case("P02", "(9) the agent holds no seat in the room: its act counts all the same", PB + AGENT + [PE, PA, pqw()], ALL + [("roster", "AG", F)], "9")
case("P03", "(9) the same act stating no edge: nothing", PB + AGENT + [PE, PA, pqw(edge_id=None)], NONE, "9")
case("P04", "(9) the acceptance signed by O's key: nothing", PB + AGENT + [PE, ST.accept("ae", "o9", "e1"), pqw(accepted=False, names=("ae",))], NONE, "9")
PE3 = [pedge("slash", "e1"), pedge("takedown", "e2"), pedge("moderate", "e3")]
PAC3 = [acc("ae", of="e1"), acc("af", of="e2"), acc("ag", of="e3")]
P3 = PB + AGENT + PE3 + PAC3
case("P05", "(9) a takedown notice in a private room: counts, the content is taken down", P3 + [td(edge_id="e2")], ALL + [("down", T)], "9")
case("P06", "(9) a content withhold in a private room: the item is held", P3 + [cw(edge_id="e3")], [("c", "a", T), ("item", "held")], "9")
case("P07", "(9) a keep in a private room counts", P3 + [keep(edge_id="e3")], [("keep", "a", T)], "9")
PSEAT2 = admit("s2", "AG2", ("m1", "m2", "m3"), ("g",), "agent")
case("P08", "(9) a lone removal of another agent's room key in a private room: counts", P3 + [PSEAT2, R2, rm(edge_id="e3")], [("c", "a", T), ("f", "a", T), ("roster", "AG2", F)], "9")
case("P09", "(9) a takedown under a `slash` edge: not covered", P3 + [td(edge_id="e1")], NONE + [("down", F)], "9")
PONE = ST.found("g", "m1", PK, {"moderate": ("m1",), "slash": ("m1",), "takedown": ("m1",)}, cosigners=PK[1:], membership="private")
PLAYS = [ST.withdraw("l%d" % i, "m1", "g", ("g",), scope=d) for i, d in enumerate(("moderate", "slash", "takedown"))]
PON = [PONE, PC1] + AGENT + [PE, PA]
case("P10", "(9) M lays every duty down: the private room is locked though the agent holds an edge", PON + PLAYS, [("locked", T)], "9")
case("P11", "(9) the lay-down in the act's past: nothing", PON + [PLAYS[1], pqw(names=("l1",))], NONE, "9")
case("P12", "(9) the lay-down concurrent with the act: the act counts", PON + [PLAYS[1], pqw()], [("c", "a", T)], "9")
case("P13", "(9) M withdraws the edge, in the act's past: nothing", PB + AGENT + [PE, PA, ST.withdraw("wd", "m1", "e1", ("e1",)), pqw(names=("wd",))], NONE, "9")
case("P14", "(9) the withdrawal concurrent with the act: counts", PB + AGENT + [PE, PA, ST.withdraw("wd", "m1", "e1", ("e1",)), pqw()], [("c", "a", T)], "9")
case("P15", "(9) the agent's act in a private room states ITS EDGE in `refs.also.under` and nothing else there: an agent's row is no node's row, so no owner-binding is named "
     "in the same set (ASKED 6 is about a node as the deputy)", PB + AGENT + [PE, PA, pqw()], [("c", "a", T)], "9")

# ---- 10. a public room ------------------------------------------------------------------------------------------------------------------
PUB = ST.found("g", "p1", KEYS, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",)}, cosigners=KEYS[1:], cohort_subkind="public")
UB = [PUB, C1]
UPSAG = admit("sag", "AG", ("p1", "p2", "p3", "p4"), ("g",), "agent")
UE = edge("slash")
ANN = announced("AG")
case("U01", "(10) a public room, the agent holds no seat and the host states nothing of its key: the door is asked of a joiner's acceptance of a SEAT only, so its act under the edge counts",
     UB + AGENT + [UE, ACC1, qw()], ALL + [("roster", "AG", F)], "10")
case("U02", "(10) the agent takes an agent's seat from a key that is not announced: the seat is refused (the door), the edge and its act count",
     UB + AGENT + [UPSAG, UE, ACC1, qw()], ALL + [("roster", "AG", F)], "10")
case("U03", "(10) the agent takes an agent's seat from an announced key: seated, and its act counts",
     UB + AGENT + [UPSAG, UE, ACC1, qw(head=("sag",), names=("sag",))], ALL + [("roster", "AG", T)], "10", facts=ANN)
case("U04", "(10) the agent is no seat-holder and announced: its act counts (an announcement is not asked of a deputy)", UB + AGENT + [UE, ACC1, qw()], ALL + [("roster", "AG", F)], "10", facts=ANN)
case("U05", "(10) the same act stating no edge: nothing", UB + AGENT + [UE, ACC1, qw(edge_id=None)], NONE, "10")
case("U06", "(10) the acceptance signed by O's key: nothing", UB + AGENT + [UE, ST.accept("ae", "o9", "e1"), qw(accepted=False, names=("ae",))], NONE, "10")
UE3 = [edge("slash", "e1"), edge("takedown", "e2"), edge("moderate", "e3")]
U3 = UB + AGENT + UE3 + PAC3
case("U07", "(10) a takedown notice in a public room: counts, the content is taken down", U3 + [td(edge_id="e2")], ALL + [("down", T)], "10")
case("U08", "(10) a content withhold in a public room: the item is held", U3 + [cw(edge_id="e3")], [("c", "a", T), ("item", "held")], "10")
case("U09", "(10) a keep in a public room counts", U3 + [keep(edge_id="e3")], [("keep", "a", T)], "10")
USEAT2 = admit("s2", "AG2", ("p1", "p2", "p3", "p4"), ("g",), "agent")
case("U10", "(10) a lone removal of another agent's key in a public room (the other agent announced): counts, the key is out",
     U3 + [USEAT2, R2, rm(edge_id="e3")], [("c", "a", T), ("f", "a", T), ("roster", "AG2", F)], "10", facts=("AG2", announced("AG2")[1]))
UONE = ST.found("g", "p1", KEYS, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",)}, cosigners=KEYS[1:], cohort_subkind="public")
UON = [UONE, C1] + AGENT + [UE, ACC1]
case("U11", "(10) M lays every duty down: the public room is locked though the agent holds an edge", UON + LAYS, [("locked", T)], "10")
case("U12", "(10) the lay-down in the act's past: nothing", UON + [LAYS[1], qw(names=("l1",))], NONE, "10")
case("U13", "(10) the lay-down concurrent with the act: counts", UON + [LAYS[1], qw()], [("c", "a", T)], "10")
case("U14", "(10) M withdraws the edge, in the act's past: nothing", UB + AGENT + [UE, ACC1, W1(), qw(names=("wd",))], NONE, "10")
case("U15", "(10) the withdrawal concurrent with the act: counts", UB + AGENT + [UE, ACC1, W1(), qw()], [("c", "a", T)], "10")
PLANTS = [(p, r) for p, r in (
    ("deputy_act_unread", "R1 no deputy's act counts"), ("deputy_signer_unread", "R2 the edge's delegate signs (the agent's own key)"),
    ("deputy_accept_unread", "R2 the acceptance is the agent's own"), ("deputy_scope_unread", "R3 the edge covers the duty"),
    ("deputy_seat_live_unread", "R4 the seat is live at the head"), ("deputy_withdrawal_unread", "R6 an edge ends by withdrawal"),
    ("deputy_sub_unread", "R8 sub_delegation is granted"), ("deputy_edge_end_unread", "R6 an edge's stated end"),
    ("deputy_edge_seats", "R4 the agent keeps no room from locking"), ("deputy_force_unread", "M1 a deputy's act stands on the seat it hangs from"),
    ("deputy_edge_recount", "M2 an edge is not re-counted on growth"), ("wn:deputy_opener_unread", "M3 a deputy's act opens the window"),
    ("agent_speaks", "R1c a machine's place on a list is its own"),
    ("remover_by_key", "M1 the keys an act stands on are read by person"),
    ("lone_act_by_key", "R3 a lone act's holder is read by person"), ("lone_act_end_unread", "M1 the end rule is read"),
    ("withhold_duty_unread", "R3 a content flag needs the duty"))]


def consent_problems():
    bad = []
    for cid, name, got, want in consent_answers():
        if got != want: bad.append("%s %s: got %s, expected %s" % (cid, name, got, want))
    return bad


CREATE_ONLY = ("voted",)          # asks the crate does not compute (the election's count of ballots): model only


def fixture(with_refs, cases=None, source="models/causal_kernel/check_agent_deputy.py"):
    """Each case: its rows, the host's facts of the key the door asks about (`nodes`), the model's answer to each ask the crate computes
    (`asks`: [kind, args..., answer]) and the conclusion of every row (`c`). The crate replays them (tests/agent_deputy.rs)."""
    import audience as AU
    out = []
    for cid, name, rows, asks, rule, kw in (CASES if cases is None else cases):
        refs = {}
        facts = kw.get("facts")
        nodes = {}
        if facts is not None:
            key, (ns, W) = facts
            lst = []
            for n in ns:
                b = (W.get("bindings") or {}).get(n)
                if b is None:
                    continue
                pl = AU.place(b, lambda room: (), CP._persons(W))
                lst.append({"live": (W.get("owners") or {}).get(n) is not None, "binding": bool(AU.is_owner_binding(b)),
                            "placed": pl[1] if pl[0] == "placed" else None})
            nodes[key] = lst
        got = run_case((cid, name, rows, asks, rule, kw))
        with FX.planted(None), FX.flags(early="off"):
            ST.JOINER_NODES.append(None if facts is None else (lambda k, f=facts: f[1] if k == f[0] else ((), {})))
            try:
                S = FX.world(rows)
                c = {} if kw.get("skip_c") else {r["id"]: bool(S.C.get(r["id"])) for r in rows}
            finally:
                ST.JOINER_NODES.pop()
        out.append({"id": cid, "name": name, "rule": rule, "rows": with_refs(rows, refs), "refs": refs, "nodes": nodes, "c": c,
                    "asks": [list(a[:-1]) + [g] for a, g in zip(asks, got) if a[0] not in CREATE_ONLY and not (kw.get("skip_c") and a[0] == "c")]})
    return {"source": source, "cases": out}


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
    problems += consent_problems()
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
