#!/usr/bin/env python3
"""
check_agent_holder.py: an agent's key as a HOLDER of a duty seat (CC 4.5.4 "An agent's key", "The authority set", "The holder's own statement"), in an ordinary room, a
private room and a public room. The deputy route is check_agent_deputy.py. DEPUTY_ACT.md, "An agent as a holder", states each rule with its sentence.

The agent AG has a first record of its own and an owner-binding to O (`o9`, no member of the room, unless a case says another). The room seats AG as an `agent` (by its
count); a duty holder confers a duty seat on it, alone where it is the lone holder (a conferral of `conf` self, cosigned by AG's own acceptance and the owner's
signature), or by the holders' count. The agent's lone acts name no edge.

    python3 -I check_agent_holder.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_agent_deputy as D  # noqa: E402
from check_agent_deputy import ST, WN, FX, CK, T, F, OBJ, AGENT, AGN, admit, act, ask, announced  # noqa: E402

CASES = []


def case(cid, name, rows, asks, rule, **kw):
    CASES.append((cid, name, rows, asks, rule, kw))


NM = ("rag", "bAG", "So9")                      # the agent's own record, its owner-binding, its owner's own list


class Room:
    """One kind of room: its rows, the second duty holder (the counted conferral needs two), a member the act is against, the host's facts."""

    def __init__(self, tag, base, second, target, seat_signers, facts):
        self.tag, self.base, self.second, self.target, self.signers, self.facts = tag, base, second, target, seat_signers, facts
        self.sag = admit("sag", "AG", seat_signers, ("g",), "agent")

    def lone(self, cid="cs", scope="slash", cos=("AG", "o9"), prev=None, seated=True):
        names = (("sag",) if seated else ("g",)) + NM + ((prev,) if prev else ())
        return ST.offer(cid, "p1" if self.tag != "priv" else "m1", "AG", scope, OBJ, "self", names, cosigners=cos)

    def counted(self, cid="cs", scope="slash", cos=None):
        cos = ("AG", "o9") if cos is None else cos
        return ST.offer(cid, self.signers[0], "AG", scope, OBJ, "group", ("sag",) + NM, head=("sag",), policy="duty_confer", counted="duty",
                        cosigners=(self.second,) + tuple(cos))

    def act(self, kind="quarantine:withhold", i="a", head=("cs",), names=("cs",), **kw):
        kw.setdefault("target", self.target)
        return act(kind, i, signer="AG", edge_id=None, head=head, names=tuple(names) + AGN + ("So9",), **kw)


def rooms():
    out = []
    ks = tuple("p%d" % i for i in range(1, 7))
    one = ST.found("g", "p1", ks, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",)}, cosigners=ks[1:])
    two = ST.found("g", "p1", ks, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",), "review": ("p6",)}, cosigners=ks[1:])
    out.append(Room("ord", [one, D.C1], "p6", "p4", ("p1", "p2", "p3", "p4"), None))
    out[-1].two = [two, D.C1]
    pk = D.PK
    pone = ST.found("g", "m1", pk, {"moderate": ("m1",), "slash": ("m1",), "takedown": ("m1",)}, cosigners=pk[1:], membership="private")
    ptwo = ST.found("g", "m1", pk, {"moderate": ("m1",), "slash": ("m1",), "takedown": ("m1",), "review": ("m2",)}, cosigners=pk[1:], membership="private")
    out.append(Room("priv", [pone, D.PC1], "m2", "q", ("m1", "m2", "m3"), None))
    out[-1].two = [ptwo, D.PC1]
    uone = ST.found("g", "p1", ks, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",)}, cosigners=ks[1:], cohort_subkind="public")
    utwo = ST.found("g", "p1", ks, {"moderate": ("p1",), "slash": ("p1",), "takedown": ("p1",), "review": ("p6",)}, cosigners=ks[1:], cohort_subkind="public")
    out.append(Room("pub", [uone, D.C1], "p6", "p4", ("p1", "p2", "p3", "p4"), announced("AG")))
    out[-1].two = [utwo, D.C1]
    return out


OK = [("c", "a", T), ("f", "a", T)]
NO = [("c", "a", F)]
for R in rooms():
    t, B, f = R.tag, R.base + AGENT, R.facts
    pre = {"ord": "H", "priv": "HP", "pub": "HU"}[t]
    lab = {"ord": "an ordinary room", "priv": "a private room", "pub": "a public room"}[t]
    kw = dict(facts=f) if f else {}
    n = [0]

    def c(name, rows, asks, rule, **k2):
        n[0] += 1
        case("%s%02d" % (pre, n[0]), "(%s) %s" % (lab, name), rows, asks, rule, **dict(kw, **k2))
    if True:
        c("the lone holder confers a duty seat on the seated agent, its own acceptance and the owner's signature on the conferral: the agent holds it, its lone act counts and is in force",
          B + [R.sag, R.lone(), R.act()], OK + [("stands", "AG", "slash", T)], "1")
        c("the owner signs the agent's acceptance instead (the conferral names the binding): the agent holds the seat",
          B + [R.sag, R.lone(cos=()), dict(ST.accept("ac", "AG", "cs", names=AGN), cosigners=("o9",)), R.act(names=("cs", "ac"))], [("stands", "AG", "slash", T), ("c", "a", T)], "1")
        c("no owner's signature: the agent holds nothing, its act counts for nothing", B + [R.sag, R.lone(cos=("AG",)), R.act()], NO + [("stands", "AG", "slash", F)], "1")
        c("no acceptance by the agent's key (the owner alone signs): nothing", B + [R.sag, R.lone(cos=("o9",)), R.act()], NO + [("stands", "AG", "slash", F)], "1")
        c("the agent holds no agent seat in the room: its duty seat has no membership condition, nothing", B + [R.lone(seated=False), R.act(head=("cs",))],
          NO + [("stands", "AG", "slash", F)], "1")
        c("the conferral is the holders' count (two duty holders, both sign, with the agent and its owner): the agent holds the seat",
          R.two + AGENT + [R.sag, R.counted(), R.act()], [("c", "cs", T), ("stands", "AG", "slash", T), ("c", "a", T)], "1")
        c("the same count with a single holder's signature: a lone holder's conferral made while two hold concludes nothing",
          R.two + AGENT + [R.sag, ST.offer("cs", R.signers[0], "AG", "slash", OBJ, "self", ("sag",) + NM, cosigners=("AG", "o9")), R.act()], [("c", "cs", F), ("stands", "AG", "slash", F)], "1")
        c("two persons hold besides the agent, and the agent's signature stands in for the second person's on a counted conferral: the agent is no voice, nothing",
          R.two + AGENT + [R.sag, R.counted(), ST.offer("cq", R.signers[0], R.signers[2], "slash", OBJ, "group", ("cs",), head=("cs",), policy="duty_confer", counted="duty",
                                                        cosigners=("AG", R.signers[2]))], [("c", "cq", F), ("stands", R.signers[2], "slash", F)], "3")
        # the agent as a holder: what it is in a count
        c("a person beside an agent holder is the lone holder: it confers alone (the agent is no voice in a conferral)",
          B + [R.sag, R.lone(), ST.offer("cq", R.signers[0], R.signers[1], "slash", OBJ, "self", ("cs",), cosigners=(R.signers[1],)),
               ST.accept("aq", R.signers[1], "cq")], [("c", "cq", T)], "3")
        c("the agent holder confers the seat on a member by itself: it is no holder of a count and no lone holder of a person's kind, nothing",
          B + [R.sag, R.lone(), ST.offer("cm", "AG", R.signers[1], "slash", OBJ, "self", ("cs",) + AGN, cosigners=(R.signers[1],))],
          [("stands", R.signers[1], "slash", F)], "3")
        c("the agent holds the seat and the person holder lays every duty down: the room is locked though the agent holds a duty seat (ASKED 1)",
          B + [R.sag, R.lone()] + [ST.withdraw("l%d" % i, R.signers[0], "g", ("cs",), scope=d) for i, d in enumerate(("moderate", "slash", "takedown"))],
          [("locked", T)], "3")
        # ends
        c("the owner's binding is withdrawn by the owner, in the act's past: the duty seat ends, the act counts for nothing",
          B + [R.sag, R.lone(), ST.withdraw("wb", "o9", "bAG", ("bAG",)), R.act(names=("cs", "wb"))], NO + [("stands", "AG", "slash", F)], "4")
        c("the binding withdrawn concurrent with the act: the act counts at its own head", B + [R.sag, R.lone(), ST.withdraw("wb", "o9", "bAG", ("bAG",)), R.act()],
          [("c", "a", T)], "4")
        c("the agent's key is revoked by itself, in the act's past: nothing", B + [R.sag, R.lone(), ST.R("rv", "revoke", "AG", ("rag",), key="AG"), R.act(names=("cs", "rv"))],
          NO, "4")
        c("the agent withdraws its own seat: the duty seat with it in its past ends", B + [R.sag, R.lone(), ST.withdraw("ws", "AG", "sag", ("sag", "cs")), R.act(names=("cs", "ws"))],
          NO + [("stands", "AG", "slash", F)], "4")
        lr = ST.unseat("rm", R.signers[0], "AG", "agent", OBJ, "group", ("cs",), head=("cs",), policy="community_remove", window="moderation_overturn")
        c("a moderator removes the agent's key alone: the agent seat ends and the duty seat with it (its membership condition)", B + [R.sag, R.lone(), lr, R.act(names=("cs", "rm"), head=("rm",))],
          NO + [("stands", "AG", "slash", F), ("roster", "AG", F)], "4")
        c("the seat states its own end, the held row and its landing in the act's past: the seat has ended",
          B + [R.sag, ST.offer("cs", R.signers[0], "AG", "slash", OBJ, "self", ("sag",) + NM, cosigners=("AG", "o9"), expires_at=100),
               ST.send_held("eh", R.second, "cs", 100, names=("cs",)), ST.send_land("el", R.second, "eh", 101, names=("eh",)), R.act(names=("cs", "el"))],
          NO + [("stands", "AG", "slash", F)], "4")
        c("the landing concurrent with the act: until the landing the seat stands",
          B + [R.sag, ST.offer("cs", R.signers[0], "AG", "slash", OBJ, "self", ("sag",) + NM, cosigners=("AG", "o9"), expires_at=100),
               ST.send_held("eh", R.second, "cs", 100, names=("cs",)), ST.send_land("el", R.second, "eh", 101, names=("eh",)), R.act()], [("c", "a", T)], "4")
        c("for comparison, a PERSON holds a conferred seat that states its end, the held row and its landing in the act's past: its act counts for nothing",
          R.base + [ST.offer("cs", R.signers[0], R.signers[2], "slash", OBJ, "self", ("g",), cosigners=(R.signers[2],), expires_at=100),
                    ST.send_held("eh", R.second, "cs", 100, names=("cs",)), ST.send_land("el", R.second, "eh", 101, names=("eh",)),
                    act("quarantine:withhold", "a", signer=R.signers[2], edge_id=None, head=("cs",), names=("cs", "el"), target=R.target)],
          NO + [("stands", R.signers[2], "slash", F)], "4")
        # the acts, each by the agent as holder
        c("a takedown notice under a conferred `takedown` seat: counts, in force, the content is taken down",
          B + [R.sag, R.lone(scope="takedown"), act("takedown_notice:dmca512", "a", signer="AG", edge_id=None, head=("cs",), names=("cs", "c1") + AGN + ("So9",), of="c1")], OK + [("down", T)], "2")
        c("a content withhold under a conferred `moderate` seat: the item is held",
          B + [R.sag, R.lone(scope="moderate"), act("content_class:harm", "a", signer="AG", edge_id=None, head=("cs",), names=("cs", "c1") + AGN + ("So9",), of="c1")],
          [("c", "a", T), ("item", "held")], "2")
        c("a keep under a conferred `moderate` seat counts",
          B + [R.sag, R.lone(scope="moderate"), dict(act("content_class:harm", "a", signer="AG", edge_id=None, head=("cs",), names=("cs", "c1") + AGN + ("So9",), of="c1"), kind="approve_keep")],
          [("keep", "a", T)], "2")
        c("a slashing verdict under a conferred `slash` seat counts", B + [R.sag, R.lone(), R.act("slashing:proven_rogue")], OK, "2")
        c("the same act of a key that holds no seat: nothing (no conferral)", B + [R.sag, act("quarantine:withhold", "a", signer="AG", edge_id=None, head=("sag",), names=("sag",) + AGN, target=R.target)],
          NO, "2")
    if t == "pub":
        case("HU90", "(a public room) the agent's key is not announced: the door refuses its seat and the conferral finds no agent seat, nothing",
             B + [R.sag, R.lone(), R.act()], NO + [("stands", "AG", "slash", F)], "1")

D.CASES_HOLDER = CASES
PLANTS = [(p, r) for p, r in (
    ("agent_duty_owner_unread", "an agent holds a duty by its owner's signature"), ("owner_acceptance_unread", "the owner may sign the agent's acceptance"),
    ("duty_no_member", "a duty seat needs the roster seat (the agent seat)"), ("agent_owner_end_unread", "the binding's end ends the duty seat"),
    ("lone_any", "a lone conferral needs the lone holder"), ("agent_by_seat_only", "an agent is known by its seat"),
    ("windows_beside_unread", "a seat's stated end that landed in the act's own past is read, whatever head the act names"))]


def main():
    problems, n_orders = [], 0
    for c in CASES:
        cid, name, rows, asks, rule, kw = c
        want = [a[-1] for a in asks]
        got = D.run_case(c)
        if got != want: problems.append("%s %s: got %s, expected %s" % (cid, name, got, want))
        for p in FX.orders(rows):
            n_orders += 1
            if D.run_case(c, arrive=True, rows=[rows[0]] + list(p)) != got:
                problems.append("%s: order %s differs" % (cid, [r["id"] for r in p])); break
    caught = 0
    for plant, rule in PLANTS:
        hit = [c[0] for c in CASES if D.run_case(c, plant) != [a[-1] for a in c[3]]]
        caught += bool(hit)
        print("  plant %-26s %-46s %s" % (plant, rule, "caught by %d: %s" % (len(hit), ",".join(hit[:5])) if hit else "NOT CAUGHT"))
    for p in problems: print(p)
    print("RESULT: %s: %d cases, %d arrival orders, %d of %d planted breaks caught" % ("ok" if not problems else "%d problems" % len(problems), len(CASES), n_orders, caught, len(PLANTS)))
    return 1 if problems or caught != len(PLANTS) else 0


def fixture(with_refs):
    return D.fixture(with_refs, CASES, "models/causal_kernel/check_agent_holder.py")


if __name__ == "__main__":
    sys.exit(main())
