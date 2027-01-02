#!/usr/bin/env python3
"""
check_agent_consent.py: an agent acts in a room under its owner's trace consent (agent_consent.py; AGENT_CONSENT.md; CC 4.5.4, CC 3.3.1).

Hand-written answers over REAL rows built with the seat constructors: a family, a community and a self room, an agent seated by the persons'
count, an owner's self roster with devices (and the counted removal of one), a node, a person member. Every case is read as one batch and in
other arrival orders of its rows (the answer is the same), and every planted break of agent_consent.py (MUT) is run over the whole table and
must change at least one answer.

    python3 -I check_agent_consent.py      exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import agent_consent as AC  # noqa: E402
import seat as ST  # noqa: E402
import window as WN  # noqa: E402

G, GRANT, COMMONS = "g", AC.GRANT, AC.COMMONS


def RULE(r, P, past):
    return True if r["kind"] in ("note", "withdraw", "recant", "rec", "revoke", "accept", "add") else WN.rule(r, P, past)


def conclude(rows):
    return CK.concluded(CK.kept(list(rows)), RULE)


def admit(i, room, who, signers, heads):
    return ST.offer(i, signers[0], who, "agent", room, "group", tuple(heads), head=tuple(heads), policy="community_invite",
                    cosigners=tuple(signers[1:]) + ((who,) if who not in signers else ()))


# ---- the world ---------------------------------------------------------------------------------------------------------------
# the owner O: self roster OS (genesis o1), o2, o3, and the counted removal of o2
OS = ST.offer("OS", "o1", ("o1",), "self", "@", "self", identity=("user",))
OA2 = ST.offer("oa2", "o1", "o2", "self", "OS", "group", ("OS",), head=("OS",), policy="self_roster_add", counted="self", cosigners=("o2",))
OA3 = ST.offer("oa3", "o1", "o3", "self", "OS", "group", ("oa2",), head=("oa2",), policy="self_roster_add", counted="self",
               cosigners=("o3", "o2"))
ORM = ST.unseat("orm", "o1", "o2", "self", "OS", "group", ("oa3", "w1"), head=("oa3",), policy="self_roster_evict", counted="self",
                cosigners=("o3",))     # after the revocation w1 that o2 signs
# rooms: g a community, gf a family, each founded by the person p1, who seats the agent AG
FG = ST.found("g", "p1", ("p1",), {"moderate": ("p1",)})
FF = ST.found("gf", "p1", ("p1",), {"founder": ("p1",)}, group_kind="family", family_key_id="FK", consensus_protocol="founder_only")
AG_G = admit("ag", "g", "AG", ("p1",), ("g",))
AG_F = ST.offer("agf", "p1", "AG", "agent", "gf", "group", ("gf",), head=("gf",), cosigners=("AG",), counted="founder")
# the owner bindings (CC 3.2: each states the owned key's own signature): the agent AG and the nodes N, N2 are the person O's
RAG = ST.offer("rag", "AG", "AG", "registered", "AG", "self", identity=("agent",))
BAG = ST.offer("bAG", "AG", "o1", "owner", "AG", "self", ("rag", "OS"), cosigners=("o1",))
BN = ST.offer("bN", "N", "o1", "owner", "N", "self", ("OS",), cosigners=("o1",))
BN2 = ST.offer("bN2", "N2", "o1", "owner", "N2", "self", ("OS",), cosigners=("o1",))
BASE = [OS, OA2, OA3, FG, FF, AG_G, AG_F, RAG, BAG, BN, BN2]
BIND = {"N": "bN", "N2": "bN2", "Z": "bZ", "Nq": "bNq"}      # the binding a node's grant names, in its own past
ROS = ("OS",)                      # an owner row's past: o1 is the person
ROS3 = ("OS", "oa2", "oa3")        # o2 and o3 are devices of the person
ROSE = ROS3 + ("orm",)             # o2 removed


def A(id, past=(), cites=(), room="g", family="chat:message", head=None, signer="AG", **kw):
    """A row of the agent AG under its seat in room `room`."""
    seat = {"g": "ag", "gf": "agf"}.get(room, "ag")
    if head not in (None, "unset"): kw["head"] = tuple(head)        # the heads the row names (a tuple)
    kw.setdefault("head", (seat,))
    names = tuple(dict.fromkeys((kw["head"][0], "bAG") + tuple(past) + tuple(cites)))      # a cited row is a parent: in names
    r = CK.row(id, "note", signer, names, family=family, room=room, cites=tuple(cites), **kw)
    if head == "unset":
        r.pop("head")
    return r


def gr(id, signer="N", past=(), subjects=("N", "o1", "AG"), placed=G, attested="N", **kw):
    return CK.row(id, "note", signer, tuple(dict.fromkeys(tuple(past) + ROS + ((BIND[attested],) if attested in BIND else ()))), family=GRANT, attested=attested, subjects=tuple(subjects), placed=placed, **kw)


def wd(id, signer, target, past=(), kind="withdraw", **kw):
    return CK.row(id, "note", signer, (target,) + tuple(past), family=GRANT, verb="withdraws" if kind == "withdraw" else "recants",
                  targets=(target,), **kw)


def ow(id, past=ROS, **kw):          # an owner-authored grant
    return gr(id, "o1", past, **kw)


T = "OK"
CASES = []


def case(name, rows, want, raw=False):
    """raw: the rows are read as held with a parent that is not (a reader before `kept`), so a cited row not held can be asked."""
    CASES.append((name, list(rows), want, raw))


g1 = gr("g1")
w1 = wd("w1", "N", "g1")
case("grant then act", [g1, A("a", ("g1",), ("g1",))], {"a": ("acts", "g1")})
case("an owner-authored grant, the owner's key", [ow("g1"), A("a", ("g1",), ("g1",))], {"a": ("acts", "g1")})
case("a grant placed in the Commons", [gr("g1", placed=COMMONS), A("a", ("g1",), ("g1",))], {"a": ("acts", "g1")})
case("no grant named", [g1, A("a", ("g1",), ())], {"a": ("nothing", "no_grant")})
case("a cited row that is no grant", [CK.row("n1", "note", "N", family="chat:message"), A("a", ("n1",), ("n1",))],
     {"a": ("nothing", "no_grant")})
case("the grant is not held: waits on it", [A("a", (), ("gX",))], {"a": ("waits", "gX")}, raw=True)
case("a cited row not held waits though the grant is held", [g1, A("a", ("g1",), ("g1", "zz"))], {"a": ("waits", "zz")}, raw=True)
case("a cited row not held waits before a revocation is read", [g1, w1, A("a", ("g1", "w1"), ("g1", "zz"))], {"a": ("waits", "zz")}, raw=True)
case("a row whose past names a row not held waits on it (no cite)", [g1, A("a", ("g1", "yy"), ("g1",))], {"a": ("waits", "yy")}, raw=True)
case("a grant for another agent", [gr("g1", subjects=("N", "o1", "AG2")), A("a", ("g1",), ("g1",))], {"a": ("nothing", "not_named")})
case("two grants cited, one stands and one is placed in another room: a row that names a grant placed anywhere else concludes nothing",
     [gr("g1"), gr("g3", placed="g2"), A("a", ("g1", "g3"), ("g1", "g3"))], {"a": ("nothing", "placed_elsewhere")})
case("a grant placed in another room", [gr("g1", placed="g2"), A("a", ("g1",), ("g1",))], {"a": ("nothing", "placed_elsewhere")})
case("a grant placed in a room that is not this one, in the family", [gr("g1", placed=G), A("a", ("g1",), ("g1",), room="gf")],
     {"a": ("nothing", "placed_elsewhere")})
case("a grant placed in the family room", [gr("g1", placed="gf"), A("a", ("g1",), ("g1",), room="gf")], {"a": ("acts", "g1")})
case("a grant signed by a key that is neither the node nor an owner", [gr("g1", "Z"), A("a", ("g1",), ("g1",))],
     {"a": ("nothing", "grant_author")})
case("a grant signed by the agent's own key is no grant", [gr("g1", "AG"), A("a", ("g1",), ("g1",))], {"a": ("nothing", "grant_author")})
# revocations
w1 = wd("w1", "N", "g1")
case("revoked in the past, unanswered", [g1, w1, A("a", ("g1", "w1"), ("g1",))], {"a": ("nothing", "revoked")})
case("revoked but not in the past: stands", [g1, w1, A("a", ("g1",), ("g1",))], {"a": ("acts", "g1")})
case("a recants is a revocation too", [g1, wd("w1", "N", "g1", kind="recant"), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("nothing", "revoked")})
og = ow("g1", ROS3)                                         # the owner's grant: the attester is the owner's person
case("ruled: the owner recants the owner's grant: a revocation", [og, wd("w1", "o1", "g1", ROS3, kind="recant"), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("nothing", "revoked")})
case("ruled: another device of the owner recants it: a revocation (the attester is the person)",
     [og, wd("w1", "o2", "g1", ROS3, kind="recant"), A("a", ("g1", "w1"), ("g1",))], {"a": ("nothing", "revoked")})
case("ruled: the node recants the owner's grant: no revocation", [og, wd("w1", "N", "g1", kind="recant"), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("acts", "g1")})
case("ruled: the agent's key recants the owner's grant: no revocation", [og, wd("w1", "AG", "g1", kind="recant"), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("acts", "g1")})
case("ruled: the node withdraws the owner's grant: a revocation", [og, wd("w1", "N", "g1"), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("nothing", "revoked")})
case("ruled: the agent's key withdraws the owner's grant: a revocation", [og, wd("w1", "AG", "g1"), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("nothing", "revoked")})
case("ruled: the owner withdraws the owner's grant: a revocation", [og, wd("w1", "o1", "g1", ROS3), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("nothing", "revoked")})
case("ruled: two cited grants, one standing and one revoked: the revocation stops the row",
     [gr("g1"), gr("g2"), wd("w2", "N", "g2"), A("a", ("g1", "g2", "w2"), ("g1", "g2"))], {"a": ("nothing", "revoked")})
case("ruled: two cited grants, the revoked one answered: acts under the first that stands",
     [gr("g1"), gr("g2"), wd("w2", "N", "g2"), gr("g3", "N", ("w2",)), A("a", ("g1", "g2", "w2", "g3"), ("g1", "g2"))], {"a": ("acts", "g1")})
case("a stranger's withdrawal ends nothing", [g1, wd("w1", "Z", "g1"), A("a", ("g1", "w1"), ("g1",))], {"a": ("acts", "g1")})
case("the owner revokes: the node's later grant does not answer it",
     [g1, wd("w1", "o1", "g1", ROS), gr("g2", "N", ("w1",)), A("a", ("g2", "w1", "g1"), ("g2",))], {"a": ("nothing", "revoked")})
case("the node revokes: the owner's grant does not answer it",
     [g1, w1, ow("g2", ROS + ("w1",)), A("a", ("g2", "w1", "g1"), ("g2",))], {"a": ("nothing", "revoked")})
case("the node revokes and answers for itself",
     [g1, w1, gr("g2", "N", ("w1",)), A("a", ("g2", "w1", "g1"), ("g2",))], {"a": ("acts", "g2")})
case("the owner revokes and answers for itself",
     [g1, wd("w1", "o1", "g1", ROS), ow("g2", ROS + ("w1",)), A("a", ("g2", "w1", "g1"), ("g2",))], {"a": ("acts", "g2")})
G5 = gr("g2", "o1", ("w1",), subjects=("N5", "o1", "AG"), attested="N5")      # the owner signs it for a node that is not the owner's
case("the owner revokes, and signs a grant for a node with no owner: it does not count, so it answers nothing",
     [g1, wd("w1", "o1", "g1", ROS), G5, A("a", ("g1", "g2", "w1"), ("g1",))], {"a": ("nothing", "revoked")})
case("the agent revokes and the node answers: not answered",
     [g1, wd("w1", "AG", "g1"), gr("g2", "N", ("w1",)), A("a", ("g2", "w1", "g1"), ("g2",))], {"a": ("nothing", "revoked")})
case("the agent revokes and answers with its own grant: lifts its own, the node's grant it cites stands",
     [g1, wd("w1", "AG", "g1"), gr("g2", "AG", ("w1",)), A("a", ("g1", "g2", "w1"), ("g1",))], {"a": ("acts", "g1")})
case("the agent's own grant is not the grant it can cite",
     [g1, wd("w1", "AG", "g1"), gr("g2", "AG", ("w1",)), A("a", ("g1", "g2", "w1"), ("g2",))], {"a": ("nothing", "grant_author")})
case("two concurrent grants, one revoked: the revocation silences the agent",
     [g1, gr("g2"), w1, A("a", ("g1", "g2", "w1"), ("g2",))], {"a": ("nothing", "revoked")})
case("a new grant that does not have the revocation in its past does not answer it",
     [g1, w1, gr("g2", "N", ("g1",)), A("a", ("g1", "g2", "w1"), ("g2",))], {"a": ("nothing", "revoked")})
case("revoked, regranted, revoked again",
     [g1, w1, gr("g2", "N", ("w1",)), wd("w2", "N", "g2"), A("a", ("g2", "w2", "w1", "g1"), ("g2",))], {"a": ("nothing", "revoked")})
case("revoked, regranted, revoked again, regranted",
     [g1, w1, gr("g2", "N", ("w1",)), wd("w2", "N", "g2"), gr("g3", "N", ("w2",)), A("a", ("g3", "w2", "g2", "w1", "g1"), ("g3",))],
     {"a": ("acts", "g3")})
case("revoked twice, a regrant that names only the first revocation",
     [g1, w1, wd("w2", "N", "g1", ("w1",)), gr("g2", "N", ("w1",)), A("a", ("g2", "w2", "w1", "g1"), ("g2",))], {"a": ("nothing", "revoked")})
case("a withdrawn revocation still revokes: a grant naming only the revocation does not answer",
     [g1, w1, wd("wv", "N", "w1"), gr("g2", "N", ("w1",)), A("a", ("g2", "wv", "w1", "g1"), ("g2",))], {"a": ("nothing", "revoked")})
case("a grant that names the withdrawal answers",
     [g1, w1, wd("wv", "N", "w1"), gr("g2", "N", ("wv",)), A("a", ("g2", "wv", "w1", "g1"), ("g2",))], {"a": ("acts", "g2")})
case("a withdrawal of the revocation by another party is not admitted: the revocation is answered by its own party's grant",
     [g1, w1, wd("wv", "o1", "w1", ROS), gr("g2", "N", ("w1",)), A("a", ("g2", "wv", "w1", "g1"), ("g2",))], {"a": ("acts", "g2")})
case("an agent on two nodes: one node's grant revoked silences it until that node answers",
     [g1, gr("gB", "N2", subjects=("N2", "o1", "AG"), attested="N2"), wd("wB", "N2", "gB"), A("a", ("g1", "gB", "wB"), ("g1",))],
     {"a": ("nothing", "revoked")})
case("... and the other node's grant it cites stands once that node answers",
     [g1, gr("gB", "N2", subjects=("N2", "o1", "AG"), attested="N2"), wd("wB", "N2", "gB"),
      gr("gB2", "N2", ("wB",), subjects=("N2", "o1", "AG"), attested="N2"), A("a", ("g1", "gB", "wB", "gB2"), ("g1",))],
     {"a": ("acts", "g1")})
case("two grants cited: the one that stands acts", [g1, gr("g2"), w1, A("a", ("g1", "g2", "w1"), ("g1", "g2"))], {"a": ("nothing", "revoked")})
case("two grants cited, one for another agent: the other stands",
     [g1, gr("g2", subjects=("N", "o1", "AG2")), A("a", ("g1", "g2"), ("g2", "g1"))], {"a": ("acts", "g1")})
# strangers and owners (CC 3.3.1, CC 4.5.4): a grant counts for K only where the node's owner at the grant is K's owner
ZS = ST.offer("ZS", "z1", ("z1",), "self", "@", "self", identity=("user",))                                    # the stranger person Z
BZ = ST.offer("bZ", "Z", "z1", "owner", "Z", "self", ("ZS",), cosigners=("z1",))            # Z's node, owned by z1
SG = gr("sg", "Z", ("ZS",), subjects=("Z", "z1", "AG"), attested="Z")                       # Z's node grants, naming our agent
SW = wd("sw", "Z", "sg", ("ZS",))                                                           # Z withdraws its own grant
CLAIM = ST.offer("claim", "z1", "z1", "owner", "AG", "self", ("ZS",))                       # z1 alone claims to own AG: no signature of AG's
SGC = gr("sgc", "Z", ("claim", "ZS"), subjects=("Z", "z1", "AG"), attested="Z")
STRANGERS = [ZS, BZ, SG, SW, CLAIM, SGC]
case("a stranger's node grants naming our agent: no grant to act under (not_owner)", [ZS, BZ, SG, A("a", ("sg",), ("sg",))],
     {"a": ("nothing", "not_owner")})
case("a stranger's grant whose node binding is not in its past: not_owner, and no wait",
     [CK.row("sgx", "note", "Z", (), family=GRANT, attested="Z", subjects=("Z", "z1", "AG"), placed=G), A("a", ("sgx",), ("sgx",))],
     {"a": ("nothing", "not_owner")})
case("a node of ours with no binding at its grant: not_owner",
     [gr("g5", "N5", subjects=("N5", "o1", "AG"), attested="N5"), A("a", ("g5",), ("g5",))], {"a": ("nothing", "not_owner")})
case("our grant stands though the stranger withdrew its own grant, and the withdrawal is in the row's past",
     [g1, ZS, BZ, SG, SW, A("a", ("g1", "sw"), ("g1",))], {"a": ("acts", "g1")})
case("our grant stands, a stranger's cited beside it is no grant", [g1, ZS, BZ, SG, A("a", ("g1", "sg"), ("g1", "sg"))],
     {"a": ("acts", "g1")})
case("a stranger's withdrawal of our grant ends nothing", [g1, ZS, wd("zw", "Z", "g1", ("ZS",)), A("a", ("g1", "zw"), ("g1",))],
     {"a": ("acts", "g1")})
case("a binding that only the stranger signs concludes nothing: our agent's owner is still ours",
     [g1, ZS, BZ, CLAIM, SGC, A("a", ("g1", "claim", "sgc"), ("g1",)), A("b", ("sgc", "claim"), ("sgc",))],
     {"a": ("acts", "g1"), "b": ("nothing", "not_owner")})
QS = ST.offer("QS", "q1", ("q1",), "self", "@", "self", identity=("user",))                                    # a new owner person Q
ORV = ST.unseat("orv", "o1", "o1", "owner", "AG", "seat", ("bAG",), under="bAG")           # O ends its binding of AG
BAG2 = ST.offer("bAG2", "AG", "q1", "owner", "AG", "self", ("rag", "orv", "QS"), cosigners=("q1",))
BNQ = ST.offer("bNq", "Nq", "q1", "owner", "Nq", "self", ("QS",), cosigners=("q1",))        # Q's node
GQ = gr("gq", "Nq", ("QS",), subjects=("Nq", "q1", "AG"), attested="Nq")
OWN = [g1, QS, ORV, BAG2, BNQ, GQ]
case("K changes owner: a row from before stands; later rows are not under the old owner's grant; the new owner's grant counts",
     OWN + [A("a1", ("g1",), ("g1",)), A("a2", ("g1", "orv", "bAG2"), ("g1",)), A("a3", ("g1", "orv"), ("g1",)),
            A("a4", ("gq", "bAG2"), ("gq",)), A("a5", ("gq",), ("gq",))],
     {"a1": ("acts", "g1"), "a2": ("nothing", "not_owner"), "a3": ("nothing", "not_owner"), "a4": ("acts", "gq"),
      "a5": ("nothing", "not_owner")})
BAG3 = ST.offer("bAG3", "AG", "q1", "owner", "AG", "self", ("rag", "QS"), cosigners=("q1",))     # a second owner beside O
case("two owners of K: no one owner reads, so no grant counts (not_owner)", [g1, QS, BAG3, A("a", ("g1", "bAG3"), ("g1",))],
     {"a": ("nothing", "not_owner")})
# A private room: everyone speaks by a room key. The owner is the voice of p1r, the node's room key n1r and the agent's room key a1r are
# owned by p1r through in-room bindings; the agent is seated as an agent (pga), or as a member whose voice is marked an agent's (pgm)
def voices(room):
    """The room keys of a private room: each a voice whose founding record states its room (OWNERS.md rule 2)."""
    return (ST.offer("VPR", "p1r", ("p1r",), "key", "@", "self", room=room), ST.offer("VQR", "q1r", ("q1r",), "key", "@", "self", room=room),
            ST.offer("VAR", "a1r", ("a1r",), "key", "@", "self", identity=("agent",), room=room))


VA, VM = voices("pga"), voices("pgm")
PGA = ST.found("pga", "p1r", ("p1r", "q1r"), {"moderate": ("p1r",)}, cosigners=("q1r",), names=("VPR", "VQR"), membership="private")
PAG = ST.offer("pag", "p1r", "a1r", "agent", "pga", "group", ("pga", "VAR"), head=("pga",), policy="community_invite", cosigners=("q1r", "a1r"))
PGM = ST.found("pgm", "p1r", ("p1r", "q1r", "a1r"), {"moderate": ("p1r",)}, cosigners=("q1r", "a1r"), names=("VPR", "VQR", "VAR"),
               membership="private")


def private(room, head):
    bn = ST.offer("pbn", "n1r", "p1r", "owner", "n1r", "self", ("VPR", room), cosigners=("p1r",))
    ba = ST.offer("pba", "a1r", "p1r", "owner", "a1r", "self", ("VPR", "VAR", room), cosigners=("p1r",))
    g = CK.row("pg1", "note", "p1r", ("pbn", "pba"), family=GRANT, attested="n1r", subjects=("n1r", "p1r", "a1r"), placed=room)
    act = lambda i, cites, more=(): CK.row(i, "note", "a1r", (head, "pba") + tuple(cites) + tuple(more), family="chat:message", room=room,
                                           head=(head,), cites=tuple(cites))
    return bn, ba, g, act


PRA, PRM = private("pga", "pag"), private("pgm", "pgm")
PRIV_A, PRIV_M = [*VA, PGA, PAG, *PRA[:3]], [*VM, PGM, *PRM[:3]]
case("private room, room keys: the owner's room key owns the node's and the agent's, and grants: acts; citing none: nothing",
     PRIV_A + [PRA[3]("a", ("pg1",)), PRA[3]("b", ())], {"a": ("acts", "pg1"), "b": ("nothing", "no_grant")})
case("private room, the agent's voice seated as a member: the rule binds it all the same",
     PRIV_M + [PRM[3]("a", ("pg1",)), PRM[3]("b", ())], {"a": ("acts", "pg1"), "b": ("nothing", "no_grant")})
case("private room, the owner's room key withdraws the grant: the agent is silent there",
     PRIV_M + [CK.row("pw", "note", "p1r", ("pg1",), family=GRANT, verb="withdraws", targets=("pg1",)), PRM[3]("a", ("pg1",), ("pw",))],
     {"a": ("nothing", "revoked")})
case("two nodes of one owner: either node's revocation stops the agent (the second node's grant counts)",
     [g1, gr("gB", "N2", subjects=("N2", "o1", "AG"), attested="N2"), wd("wB", "N2", "gB"), A("a", ("g1", "gB", "wB"), ("g1",))],
     {"a": ("nothing", "revoked")})
AG9 = admit("ag9", "g", "AG9", ("p1",), ("g",))
case("K has no owner-binding held at all: waits on it (no permissive answer)",
     [AG9, g1, CK.row("n9", "note", "AG9", ("ag9", "g1"), family="chat:message", room=G, head=("ag9",), cites=("g1",))],
     {"n9": ("waits", "owner:AG9")})
ORVN = ST.unseat("orvn", "o1", "o1", "owner", "N", "seat", ("bN",), under="bN")          # O ends its binding of the node N ...
BNQ2 = ST.offer("bNq2", "N", "q1", "owner", "N", "self", ("orvn", "QS"), cosigners=("q1",))   # ... and Q owns N
case("the node changes owner after the grant: the grant stands, read at the grant (a later transfer neither admits nor un-admits it)",
     [g1, QS, ORVN, BNQ2, A("a", ("g1",), ("g1",)), A("b", ("g1", "orvn", "bNq2"), ("g1",))], {"a": ("acts", "g1"), "b": ("acts", "g1")})
# Owners by class (OWNERS.md): a node's public key bound by the person (general) and by a room key in each private room. A grant placed at a
# private room asks both owners IN that room; any other grant asks the general ones.
def vc(i, key, room):
    return ST.offer(i, key, (key,), "key", "@", "self", room=room)


CX = [vc("VPX", "px", "pgx"), vc("VQX", "qx", "pgx"), vc("VPY", "py", "pgy"), vc("VQY", "qy", "pgy"),
      ST.found("pgx", "px", ("px", "qx"), {"moderate": ("px",)}, cosigners=("qx",), names=("VPX", "VQX"), membership="private"),
      ST.found("pgy", "py", ("py", "qy"), {"moderate": ("py",)}, cosigners=("qy",), names=("VPY", "VQY"), membership="private"),
      ST.offer("pagx", "px", "AG", "agent", "pgx", "group", ("pgx",), head=("pgx",), policy="community_invite", cosigners=("qx", "AG")),
      ST.offer("bAGx", "AG", "px", "owner", "AG", "self", ("rag", "VPX", "pgx"), cosigners=("px",)),         # AG's owner in room pgx
      ST.offer("rag2", "AG2x", "AG2x", "registered", "AG2x", "self", identity=("agent",)),
      ST.offer("b2g", "AG2x", "o1", "owner", "AG2x", "self", ("rag2", "OS"), cosigners=("o1",)),             # AG2x: a general owner only
      ST.offer("pag2", "px", "AG2x", "agent", "pgx", "group", ("pgx",), head=("pgx",), policy="community_invite", cosigners=("qx", "AG2x"))]


def nb(i, node, owner, past=()):
    """A binding of `node` by `owner` (the owner's own signature on it)."""
    return ST.offer(i, node, owner, "owner", node, "self", tuple(past), cosigners=(owner,))


GEN = [nb("b3g", "N3", "o1", ("OS",)), nb("b4g", "N4", "o1", ("OS", "b4x"))]
ROOM = [nb("b3x", "N3", "px", ("VPX", "pgx")), nb("b3xg", "N3", "px", ("VPX", "pgx", "b3g")), nb("b3y", "N3", "py", ("VPY", "pgy")),
        nb("b4x", "N4", "px", ("VPX", "pgx"))]
for r in ROOM[1:2]:
    pass


def gk(i, node, placed, past, subjects=None):
    return CK.row(i, "note", node, tuple(past), family=GRANT, attested=node, subjects=subjects or (node, "o1", "AG"), placed=placed)


def AX(i, cites, signer="AG", head="pagx", room="pgx"):
    return CK.row(i, "note", signer, tuple(dict.fromkeys((head, "bAG", "bAGx") + tuple(cites))), family="chat:message", room=room,
                  head=(head,), cites=tuple(cites))


W = CX + [g for g in GEN if g["id"] == "b3g"] + [ROOM[0]]            # N3 bound generally (b3g) and in pgx (b3x), independently
case("a node bound by the person and by a room key: its general grant counts (both bindings in the grant's past)",
     W + [gk("gk1", "N3", G, ("b3g", "b3x")), A("a", ("gk1",), ("gk1",))], {"a": ("acts", "gk1")})
case("... in the other order of naming (the room binding names the general one)",
     CX + [GEN[0], ROOM[1], gk("gk2", "N3", G, ("b3g", "b3xg")), A("a", ("gk2",), ("gk2",))], {"a": ("acts", "gk2")})
case("... the general binding naming the room one",
     CX + [ROOM[3], GEN[1], gk("gk2", "N4", G, ("b4g", "b4x")), A("a", ("gk2",), ("gk2",))], {"a": ("acts", "gk2")})
case("a second private room's binding in the grant's past has no effect",
     W + [ROOM[2], gk("gk3", "N3", G, ("b3g", "b3x", "b3y")), A("a", ("gk3",), ("gk3",))], {"a": ("acts", "gk3")})
case("a general grant placed in the Commons while the node also has a room binding: general",
     W + [gk("gk4", "N3", COMMONS, ("b3g", "b3x")), A("a", ("gk4",), ("gk4",))], {"a": ("acts", "gk4")})
case("a grant placed at the private room asks the owners in it: the node's room binding and the agent's",
     W + [gk("gk6", "N3", "pgx", ("b3g", "b3x")), AX("x", ("gk6",))], {"x": ("acts", "gk6")})
case("a grant placed at the private room but signed under the general owner only does not count there",
     CX + [gk("gk5", "N", "pgx", ("bN",)), AX("x", ("gk5",))], {"x": ("nothing", "not_owner")})
case("a grant placed at the private room, the agent has a general owner and no room one: not_owner, no wait",
     W + [gk("gk7", "N3", "pgx", ("b3g", "b3x"), (("N3", "o1", "AG2x"))),
          CK.row("y", "note", "AG2x", ("pag2", "b2g", "gk7"), family="chat:message", room="pgx", head=("pag2",), cites=("gk7",))],
     {"y": ("nothing", "not_owner")})
# the order of reasons: seat, then a missing fact or row, then revoked, then no grant
case("revoked beats no grant: the owner revoked and the row cites nothing",
     [g1, wd("w1", "o1", "g1", ROS), A("a", ("g1", "w1"), ())], {"a": ("nothing", "revoked")})
case("a missing fact beats revoked", [gr("g1", placed=None), wd("w1", "N", "g1"), A("a", ("g1", "w1"), ("g1",))],
     {"a": ("waits", "fact:placed:g1")})
case("not seated beats everything: a revoked grant, a missing row", [g1, w1, CK.row("p", "note", "K9", ("g", "g1", "w1"), family="chat:message",
                                                                                         room=G, head=("g",), cites=("g1",))],
     {"p": ("not_bound", "no_agent_seat")})
# persons and devices
case("the owner changes a device between grant and revocation: the revocation is the owner's",
     [ow("g1", ROS), wd("w1", "o2", "g1", ROS3), A("a", ("g1", "w1") + ROS3, ("g1",))], {"a": ("nothing", "revoked")})
case("the owner revokes with a device later removed, no regrant: still revoked",
     [ORM, ow("g1", ROS), wd("w1", "o2", "g1", ROS3), A("a", ("g1", "w1") + ROSE, ("g1",))], {"a": ("nothing", "revoked")})
case("the owner revokes with a device later removed, regrants with another: acts",
     [ORM, ow("g1", ROS), wd("w1", "o2", "g1", ROS3), ow("g2", ROSE + ("w1",)), A("a", ("g2", "w1", "g1") + ROSE, ("g2",))],
     {"a": ("acts", "g2")})
# instants are never read
case("a revocation dated later than the act but in its past still revokes",
     [g1.copy() | {"at": 5}, w1.copy() | {"at": 20}, A("a", ("g1", "w1"), ("g1",), at=9)], {"a": ("nothing", "revoked")})
case("a revocation dated before the grant but causally after it still revokes",
     [g1.copy() | {"at": 5}, w1.copy() | {"at": 1}, A("a", ("g1", "w1"), ("g1",), at=9)], {"a": ("nothing", "revoked")})
case("a regrant dated after the revocation that does not have it in its past does not answer",
     [g1, w1.copy() | {"at": 3}, gr("g2", "N", ("g1",), at=30), A("a", ("g1", "g2", "w1"), ("g2",), at=40)], {"a": ("nothing", "revoked")})
case("a regrant that names the revocation answers though dated before it",
     [g1, w1.copy() | {"at": 20}, gr("g2", "N", ("w1",), at=10), A("a", ("g1", "g2", "w1"), ("g2",), at=40)], {"a": ("acts", "g2")})
# the room, the seat
case("a row at self scope is not bound", [A("a", (), (), room="OS", head=("ag",))], {"a": ("not_bound", "self")})
case("a row in a family is bound", [gr("g1", placed="gf"), A("a", ("g1",), ("g1",), room="gf")], {"a": ("acts", "g1")})
case("a row in a family with no grant", [A("a", (), (), room="gf")], {"a": ("nothing", "no_grant")})
case("a row in a community with no grant", [A("a", (), ())], {"a": ("nothing", "no_grant")})
case("a person's key in the same room is not bound",
     [CK.row("p", "note", "p1", ("g",), family="chat:message", room=G, head=("g",), cites=())], {"p": ("not_bound", "no_agent_seat")})
case("a key with no seat in the room is not bound",
     [CK.row("p", "note", "K9", ("g",), family="chat:message", room=G, head=("g",), cites=())], {"p": ("not_bound", "no_agent_seat")})
case("the agent's key seated in another room only is not bound here",
     [CK.row("p", "note", "AG", ("g", "agf"), family="chat:message", room="gf", head=("g",), cites=())],
     {"p": ("not_bound", "no_agent_seat")})
# the exceptions (exact registry families, AGENT_CONSENT.md section 3)
def X(id, family, signer="AG", past=(), **kw):
    return CK.row(id, "note", signer, ("ag",) + tuple(past), family=family, room=G, head=("ag",), cites=(), **kw)


XO = X("xo", "chat:message")
PO = CK.row("po", "note", "p1", ("g",), family="chat:message", room=G, head=("g",), cites=())      # a person's row
ACC = ST.accept("acc", "AG", "ag")
ACC.update(room=G, head=("ag",), cites=(), family="seat:acceptance")
OPP = ST.offer("opp", "p1", "p2", "member", "g", "group", ("g",), head=("g",), cosigners=("p2",))     # an offer seating another
ACC2 = ST.accept("acc2", "AG", "opp", names=("ag",))
ACC2.update(room=G, head=("ag",), cites=(), family="seat:acceptance")
WX = ST.withdraw("wx", "AG", "ag")
WX.update(room=G, head=("ag",), cites=(), family="seat:withdrawal")
WOWN = X("wown", "chat:message", past=("xo",), verb="withdraws", targets=("xo",))                      # its own row
WOTH = X("woth", "chat:message", past=("po",), verb="withdraws", targets=("po",))                      # someone else's row
WREC = X("wrec", "chat:message", past=("po",), verb="recants", targets=("po",))
WGR = X("wgr", GRANT, past=("g1",), verb="withdraws", targets=("g1",))                                  # a grant naming it: its consent
EXC = [("acceptance", [ACC], "acc"), ("withdrawal: its seat", [WX], "wx"), ("withdrawal: its own row", [XO, WOWN], "wown"),
       ("withdrawal: a grant naming it", [g1, WGR], "wgr"),
       ("withdrawal: membership:resignation", [X("res", "membership:resignation", resigns=True)], "res"),
       ("acceptance: membership:acceptance of an offer seating it", [X("macc", "membership:acceptance", targets=("ag",), past=("ag",))], "macc"),
       ("key_rows", [X("k1", "key:record", about="AG")], "k1"), ("key_rows", [X("k2", "key:revocation", about="AG")], "k2"),
       ("key_rows", [X("k6", "identity:occurrence", identity_key_id="AG")], "k6"),
       ("key_rows", [X("k7", "identity:occurrence_revocation", identity_key_id="V9", agent_voice="V9")], "k7"),
       ("deferral", [X("d1", "deferral:request")], "d1"), ("capacity", [X("cp1", "capacity:composite")], "cp1"),
       ("capacity", [X("cp2", "capacity:relay_delivery")], "cp2"),
       ("delivery", [X("dl1", "delivery_ack:s1")], "dl1"), ("delivery", [X("dl2", "custody:ack")], "dl2"),
       ("view_consent", [X("v1", "view_consent:reported")], "v1"), ("view_consent", [X("v2", "view_consent:other")], "v2")] + [
    ("consent_rows", [X("c%d" % i, f)], "c%d" % i) for i, f in enumerate(
        ("consent:state:granted", "consent:state:revoked", "consent:state:expired", "consent:stream:temporary", "consent:deletion_sla:7",
         "consent:deletion_complete", "consent:decay:1", "consent:partnership_grant", "consent:partnership_accept", "consent:scope:analyze",
         "consent:replication:v1", GRANT))] + [
    ("encryption", [X("m%d" % i, f)], "m%d" % i) for i, f in enumerate(
        ("mls:leaf_vouch", "mls:key_package", "mls:commit", "mls:welcome", "key_grant:content", "key_grant:epoch", "key_grant:stream"))]
for nm, rws, rid in EXC:
    name = nm.split(":")[0]
    case("an exception: " + nm + (" (" + rws[-1]["family"] + ")" if name not in ("withdrawal", "acceptance") else ""), rws,
         {rid: ("not_bound", name)})
# a resignation ends the member's own stay and names no target: the named rows are not read (MUTATION resignation_bound:
# read as a withdrawal of the first row it names). Found by search: a resignation whose first name is a person's row
RES_PO = CK.row("respo", "note", "AG", ("po", "ag"), family="membership:resignation", room=G, head=("ag",), cites=(), resigns=True)
RES_G = CK.row("resg", "note", "AG", ("g", "ag"), family="membership:resignation", room=G, head=("ag",), cites=(), resigns=True)
case("a resignation that names a person's row first is the member's own stay: not bound", [PO, RES_PO], {"respo": ("not_bound", "withdrawal")})
case("a resignation that names the room's founding row first is the same", [RES_G], {"resg": ("not_bound", "withdrawal")})
case("an acceptance by its wire name of another's seat is bound", [OPP, X("macc2", "membership:acceptance", targets=("opp",), past=("opp",))],
     {"macc2": ("nothing", "no_grant")})
case("identity rows about another identity are bound", [X("k8", "identity:occurrence", identity_key_id="K9")], {"k8": ("nothing", "no_grant")})
case("identity rows with no stated identity wait", [X("k9", "identity:occurrence")], {"k9": ("waits", "fact:identity_key_id:k9")})
case("a deferral response is bound", [X("d2", "deferral:response:approved")], {"d2": ("nothing", "no_grant")})
case("an unregistered consent family is bound", [X("c9", "consent:other")], {"c9": ("nothing", "no_grant")})
case("a withdrawal of someone else's row is bound", [PO, WOTH], {"woth": ("nothing", "no_grant")})
case("a recant of someone else's row is bound", [PO, WREC], {"wrec": ("nothing", "no_grant")})
case("an acceptance of another's seat is bound", [OPP, ACC2], {"acc2": ("nothing", "no_grant")})
case("key rows about another key are bound", [X("k3", "key:record", about="K9")], {"k3": ("nothing", "no_grant")})
case("key rows with no stated subject wait", [X("k4", "key:record")], {"k4": ("waits", "fact:about:k4")})
case("a row of kind rec whose family is not a key family is bound",
     [CK.row("k5", "rec", "AG", ("ag",), family="chat:message", room=G, head=("ag",), cites=(), succ_of=None)], {"k5": ("nothing", "no_grant")})
case("a withdrawal of a row not held waits on it", [X("wm", "chat:message", past=("nothing_here",), verb="withdraws", targets=("nothing_here",))],
     {"wm": ("waits", "nothing_here")}, raw=True)
case("a withdrawal of a row not held, by a key with no agent seat: it waits on the row before the seat is read",
     [X("wm2", "chat:message", signer="K9", past=("nothing_here",), verb="withdraws", targets=("nothing_here",))],
     {"wm2": ("waits", "nothing_here")}, raw=True)
for fam in ("delivery:relay", "act:ack", "rendezvous:route", "mls:other", "some:family"):
    case("a family ruled bound or unlisted is bound: " + fam, [X("u1", fam)], {"u1": ("nothing", "no_grant")})
case("a row beside the exceptions is bound: a chat message with the same room and seat", [XO], {"xo": ("nothing", "no_grant")})
# an unstated fact is never permissive
case("family unstated: waits on it", [A("a", (), (), family="unknown")], {"a": ("waits", "fact:family:a")})
case("family absent: waits on it", [A("a", (), (), family=None)], {"a": ("waits", "fact:family:a")})
case("room unstated: waits on it", [A("a", (), (), room=None)], {"a": ("waits", "fact:room:a")})
case("room not held: waits on it", [A("a", (), (), room="gZ")], {"a": ("waits", "gZ")})
case("roster head unstated: waits on it", [g1, A("a", ("g1",), ("g1",), head="unset")], {"a": ("waits", "fact:head:a")})
case("the grant's placement unstated: waits on it", [gr("g1", placed=None), A("a", ("g1",), ("g1",))], {"a": ("waits", "fact:placed:g1")})
case("an unstated placement beside a standing grant: waits, since a grant placed elsewhere would void the row",
     [gr("g1", placed=None), gr("g2"), A("a", ("g1", "g2"), ("g1", "g2"))], {"a": ("waits", "fact:placed:g1")})
case("an unstated placement beside a standing grant that is revoked: revoked (the fact cannot change it)",
     [gr("g1", placed=None), gr("g2"), wd("w2", "N", "g2"), A("a", ("g1", "g2", "w2"), ("g1", "g2"))], {"a": ("nothing", "revoked")})
case("a withdrawal of the agent's seat at self scope: not bound by the room first", [A("a", (), (), room="OS")],
     {"a": ("not_bound", "self")})


PLANTS = ["self_bound", "no_seat_bound", "person_seat", "family_unset_acts", "room_unset_not_bound", "head_unset_acts", "membership_wire_unread",
          "placed_unset_ok", "unheld_past_read", "exempt_by_kind", "exempt_unplaced", "accept_any", "withdraw_any", "key_rows_any",
          "order_revoked_first", "class_unread", "class_room_always", "owner_unread", "not_owner_revokes", "kowner_at_head", "node_owner_at_head", "kowner_none_permissive", "kowner_unconcluded", "may_wait_any_gap", "order_grant_first", "removed_unread", "no_cite_acts", "subject_unread", "author_unread", "placed_any",
          "placed_room_only", "revocation_unread", "revoked_any_time", "revoked_dated", "revoke_cited_only", "revoke_any_signer",
          "revoke_by_key", "revoke_party_at_act", "answer_any_party", "answer_unnamed", "answer_dated", "withdrawn_unread",
          "recant_any_party", "grants_independent", "misplaced_beside_ok", "member_seat_free", "removal_by_held_word", "withdraw_other_party", "first_grant_only", "resignation_bound", "consent_by_signer"] + ["exempt_unread:" + e[0] for e in AC.EXEMPT] + [
    "exempt_unread:acceptance", "exempt_unread:withdrawal"]
PLANTS = list(dict.fromkeys(PLANTS))


_MEMO = {}


def build(rows, raw=False):
    """The state of the rows (memoised: no planted break touches the seat model, only agent_consent)."""
    key = (tuple(id(r) for r in rows), raw)
    if key not in _MEMO:
        _MEMO[key] = CK.State(list(rows), {r["id"]: True for r in rows}) if raw else conclude(rows)
    return _MEMO[key]


def check_all(rows, want, raw=False):
    S = build(rows, raw)
    return {rid: AC.acts_under(S, rid) for rid in want}


def orders(rows, seed):
    rnd = random.Random(seed)
    out = [list(rows), list(reversed(rows))]
    for _ in range(3):
        x = list(rows)
        rnd.shuffle(x)
        out.append(x)
    return out


# may_act: (name, rows, key, room, heads, want)
MAY = []


def may(name, rows, want, k="AG", room=G, heads=("ag",), raw=False):
    MAY.append((name, list(rows), k, room, heads, want, raw))


REM = ST.unseat("xr", "p1", "AG", "agent", "g", "group", ("ag",), head=("ag",), policy="community_remove", window="moderation_overturn")
# an ADDED key of the agent acts in the room under the agent's seat (CC 3.3.6, "What an added key signs (normative)": "What the key signs is the agent's wherever a rule asks whose a
# row is, and the key needs no owner-binding of its own"; "a seat, a consent or a removal that names the agent reaches every key that signs as it"; AGENT_KEYS.md K11): the seat, the
# owner, the grants, the revocations and the removal read are the AGENT'S, whoever signs. MUTATION consent_by_signer: they are read for the signing key.
DAK = ST.R("dAK", "add", "o1", ("rag", "bAG"), agent="AG", key="AK", cls="agent", own=True, binding="bAG", head="rag")
def AK(id, past=(), cites=(), **kw):
    return A(id, ("dAK",) + tuple(past), cites, signer="AK", **kw)
case("an added key acts under the agent's seat, the owner's grant cited and in force: acts (the consent is the agent's)", [g1, DAK, AK("a", ("g1",), ("g1",))], {"a": ("acts", "g1")})
case("the same, the first key (the control)", [g1, DAK, A("a", ("g1",), ("g1",))], {"a": ("acts", "g1")})
case("an added key, no grant cited: nothing (no_grant), as for the first key", [g1, DAK, AK("a", ("g1",), ())], {"a": ("nothing", "no_grant")})
case("the first key, no grant cited (the control of the one above)", [g1, DAK, A("a", ("g1",), ())], {"a": ("nothing", "no_grant")})
case("an added key, the grant revoked in the act's past: nothing (revoked), as for the first key", [g1, w1, DAK, AK("a", ("g1", "w1"), ("g1",))], {"a": ("nothing", "revoked")})
case("the first key, the grant revoked in the act's past (the control of the one above)", [g1, w1, DAK, A("a", ("g1", "w1"), ("g1",))], {"a": ("nothing", "revoked")})
case("an added key, the grant placed in another room: nothing (placed_elsewhere), as for the first key", [gr("g1", placed="g2"), DAK, AK("a", ("g1",), ("g1",))],
     {"a": ("nothing", "placed_elsewhere")})
case("an added key, a grant for another agent: nothing (not_named), as for the first key", [gr("g1", subjects=("N", "o1", "AG2")), DAK, AK("a", ("g1",), ("g1",))],
     {"a": ("nothing", "not_named")})
case("an added key, the owner changed in the act's past and the old owner's grant cited: nothing (not_owner), as for the first key",
     OWN + [DAK, AK("a", ("g1", "orv", "bAG2", "dAK"), ("g1",))], {"a": ("nothing", "not_owner")})
case("an added key of the agent that the room removed: the act is read as the agent's, a removed agent speaks on through no other key (no_agent_seat)",
     [g1, DAK, REM, AK("a", ("g1", "xr"), ("g1",), head=("xr",))], {"a": ("not_bound", "no_agent_seat")})
case("the first key of the agent that the room removed (the control of the one above)", [g1, DAK, REM, A("a", ("g1", "xr"), ("g1",), head=("xr",))],
     {"a": ("not_bound", "no_agent_seat")})
case("a key whose add is not in the act's past is the key itself: no agent's seat (no_agent_seat)", [g1, DAK, A("a", ("g1",), ("g1",), signer="AK")],
     {"a": ("not_bound", "no_agent_seat")})
# an add whose owner-binding is not held: whose the row is waits on it (AGENT_KEYS.md K4: "Waiting is never counting"), so the act waits for that row and is not read as the key itself
DAKW = ST.R("dAKw", "add", "o1", ("rag", "bX"), agent="AG", key="AK", cls="agent", own=True, binding="bX", head="rag")
case("an added key whose add names a binding not yet held: the act waits for that row (it is not read as the key itself)",
     [g1, DAKW, A("a", ("dAKw", "g1"), ("g1",), signer="AK")], {"a": ("waits", "bX")}, raw=True)
case("a key that is no agent's key, the add not held: no agent's seat", [g1, A("a", ("g1",), ("g1",), signer="AK")], {"a": ("not_bound", "no_agent_seat")})
may("a standing grant", [g1], ("yes", ["g1"]))
may("two grants stand", [g1, gr("g2")], ("yes", ["g1", "g2"]))
may("a grant in the Commons", [gr("g1", placed=COMMONS)], ("yes", ["g1"]))
may("a grant placed elsewhere", [gr("g1", placed="g2")], ("no_grant",))
may("no grant held", [], ("no_grant",))
may("a grant for another agent", [gr("g1", subjects=("N", "o1", "AG2"))], ("no_grant",))
may("a grant by a stranger", [gr("g1", "Z")], ("no_grant",))
may("a key with no seat", [g1], ("not_seated",), k="K9")
may("a person's key is no agent's seat", [g1], ("not_seated",), k="p1")
# an agent whose only word is its owner-binding's target_kind, admitted as a member. Its seat is an agent's PLACE where the admission has that
# word in its past (KEY_KIND.md 5a): then it is asked for a grant as an agent. An admission that does not name the word seats a person, whatever
# is held beside it, and the room ends such a seat by its count
BAB = ST.offer("bAB", "AB", "o1", "owner", "AB", "self", ("OS",), cosigners=("o1",), target_kind="agent")
BABW = ST.withdraw("bABw", "o1", "bAB", ("bAB",))
MEM = lambda i, k, names=(): ST.offer(i, "p1", k, "member", "g", "group", ("g",) + tuple(names), head=("g",), policy="community_invite",
                                      cosigners=(k,))
# a second person PB, and AB's removal from its member's seat by the room's count (p1 and PB), at the heads of both admissions
PBM = MEM("pbm", "PB")
ABX = ST.unseat("abx", "p1", "AB", "member", "g", "group", ("abm", "pbm"), head=("abm", "pbm"), policy="community_remove", cosigners=("PB",))
may("an agent known only by its owner-binding, admitted as a member by a row that names the binding, is asked for a grant as an agent",
    [BAB, MEM("abm", "AB", ("bAB",))], ("no_grant",), k="AB", heads=("abm",))
may("the same with the binding withdrawn: still asked", [BAB, BABW, MEM("abm", "AB", ("bAB",))], ("no_grant",), k="AB", heads=("abm",))
may("the admission does not name the binding: a person's seat, whatever is held", [BAB, MEM("abm", "AB")], ("not_seated",), k="AB", heads=("abm",))
may("an agent seated as a member by a row that names its binding, removed by the room's count: the removal is named",
    [BAB, PBM, MEM("abm", "AB", ("bAB",)), ABX], ("removed", "abx"), k="AB", heads=("abx",))
may("a key seated as a person, with a binding that is only held, removed by the room's count: no agent's seat was ended",
    [BAB, PBM, MEM("abm", "AB"), ABX], ("not_seated",), k="AB", heads=("abx",))
may("a person admitted the same way is not asked", [MEM("pbm", "PB")], ("not_seated",), k="PB", heads=("pbm",))
may("control, the key typed by nothing: read as a person", [MEM("abm", "AB")], ("not_seated",), k="AB", heads=("abm",))
may("the family room, a grant placed in the room", [gr("g1", placed="gf")], ("yes", ["g1"]), room="gf", heads=("agf",))
may("the family room, a grant placed in the community", [g1], ("no_grant",), room="gf", heads=("agf",))
may("removed by a moderator's lone removal", [g1, REM], ("removed", "xr"), heads=("xr",))
may("removed, and a revoked grant: removed first", [g1, w1, REM], ("removed", "xr"), heads=("xr",))
PXR = ST.unseat("pxr", "p1r", "a1r", "member", "pgm", "group", ("pgm",), head=("pgm",), policy="community_remove", cosigners=("q1r",))
may("an agent seated as a member, removed: the removal is named", PRIV_M + [PXR], ("removed", "pxr"), k="a1r", room="pgm", heads=("pxr",))
may("revoked by the owner, whose later grant is for a node with no owner: not answered", [g1, wd("w1", "o1", "g1", ROS), G5],
    ("revoked", ("P", "o1"), "w1"))
may("revoked by the node", [g1, w1], ("revoked", ("U", "N"), "w1"))
may("revoked by the owner", [g1, wd("w1", "o1", "g1", ROS)], ("revoked", ("P", "o1"), "w1"))
may("two parties each withdrew the grant, unanswered: the revocation of the least row id is named, whatever the order of arrival",
    [gr("g1"), wd("w9", "o1", "g1"), wd("w3", "N", "g1")], ("revoked", ("U", "N"), "w3"))
may("revoked by the agent", [g1, wd("w1", "AG", "g1")], ("revoked", ("U", "AG"), "w1"))
may("revoked and answered by the same party", [g1, w1, gr("g2", "N", ("w1",))], ("yes", ["g1", "g2"]))
may("revoked by the owner, answered by the node only", [g1, wd("w1", "o1", "g1", ROS), gr("g2", "N", ("w1",))],
    ("revoked", ("P", "o1"), "w1"))
may("two nodes, one revoked", [g1, gr("gB", "N2", subjects=("N2", "o1", "AG"), attested="N2"), wd("wB", "N2", "gB")],
    ("revoked", ("U", "N2"), "wB"))
may("a withdrawn revocation, a grant naming only it", [g1, w1, wd("wv", "N", "w1"), gr("g2", "N", ("w1",))],
    ("revoked", ("U", "N"), "wv"))
may("a grant's placement unstated, none else", [gr("g1", placed=None)], ("waits", "fact:placed:g1"))
may("a grant's placement unstated beside a standing one", [gr("g1", placed=None), gr("g2")], ("yes", ["g2"]))
may("the agent's own row names a row not held: nobody's wait", [g1, A("a", ("g1", "yy"), ("g1",))], ("yes", ["g1"]), raw=True)
may("a missing row in a grant's past waits before revoked", [g1, w1, CK.row("gy", "note", "N", ("yy", "bN", "OS"), family=GRANT, attested="N",
                                                                             subjects=("N", "o1", "AG"), placed=G)], ("waits", "yy"), raw=True)
may("a gap in a revocation's past waits", [g1, CK.row("w9", "note", "N", ("g1", "wgap"), family=GRANT, verb="withdraws", targets=("g1",))],
    ("waits", "wgap"), raw=True)
may("a gap elsewhere does not hide a revocation", [g1, w1, A("a", ("g1", "yy"), ("g1",))], ("revoked", ("U", "N"), "w1"), raw=True)
may("revoked beats no grant", [gr("g1", subjects=("N", "o1", "AG")), wd("w1", "N", "g1"), gr("g2", subjects=("N", "o1", "AG2"))],
    ("revoked", ("U", "N"), "w1"))
may("a stranger's grant naming our agent counts for nobody", [ZS, BZ, SG], ("no_grant",))
may("a stranger's own withdrawal changes nothing", [g1, ZS, BZ, SG, SW], ("yes", ["g1"]))
may("a stranger's gap is nobody's wait", [g1, CK.row("zg", "note", "Z", ("zgap",), family="chat:message")], ("yes", ["g1"]), raw=True)
may("a stranger's grant with a gap in its past is nobody's wait", [g1, CK.row("zg", "note", "Z", ("zgap", "bZ"), family=GRANT, attested="Z",
                                                                               subjects=("Z", "z1", "AG"), placed=G)],
    ("yes", ["g1"]), raw=True)
may("a gap in a grant of ours waits on it", [CK.row("gx", "note", "N", ("bx", "bN", "OS"), family=GRANT, attested="N",
                                                    subjects=("N", "o1", "AG"), placed=G)], ("waits", "bx"), raw=True)
may("a gap in the roster rows waits on it", [g1, CK.row("h2", "note", "p1", ("ag", "rgap"), family="chat:message")], ("yes", ["g1"]), raw=True)
may("the node changes owner after the grant: the grant still counts", [g1, QS, ORVN, BNQ2], ("yes", ["g1"]))
may("a node bound generally and in a room: its general grant counts", W + [gk("gk1", "N3", G, ("b3g", "b3x"))], ("yes", ["gk1"]))
may("a grant at the private room signed under the general owner only", CX + [gk("gk5", "N", "pgx", ("bN",))], ("no_grant",),
    room="pgx", heads=("pagx",))
may("a grant at the private room, owners in the room", W + [gk("gk6", "N3", "pgx", ("b3g", "b3x"))], ("yes", ["gk6"]), room="pgx", heads=("pagx",))
may("K changes owner: the old owner's grant no longer counts", [g1, QS, ORV, BAG2], ("no_grant",))
may("K changes owner: the new owner's node grant counts", [g1, QS, ORV, BAG2, BNQ, GQ], ("yes", ["gq"]))
may("two owners of K: no grant counts", [g1, QS, BAG3], ("no_grant",))
may("K has no owner-binding held: waits on it", [AG9, g1], ("waits", "owner:AG9"), k="AG9", heads=("ag9",))
may("after a device change the owner's revocation is the owner's", [ORM, ow("g1", ROS), wd("w1", "o2", "g1", ROS3)],
    ("revoked", ("P", "o1"), "w1"))


def run_may():
    bad = []
    for name, rows, k, room, heads, want, raw in MAY:
        for i, o in enumerate(orders(BASE + rows, name)):
            got = AC.may_act(build(o, raw), k, room, heads)
            if got != want:
                bad.append("may_act: %s (order %d): want %s, got %s" % (name, i, want, got))
    return bad


GAPROWS = [CK.row("zg", "note", "Z", ("zgap",), family="chat:message"),
           CK.row("zgg", "note", "Z", ("zgap", "bZ", "ZS"), family=GRANT, attested="Z", subjects=("Z", "z1", "AG"), placed=G)]


_PROBES = {}


def run_property():
    """acts_under and may_act agree over every world, and strangers change nothing for K.
    (1) a row that has every row held in its past and cites a grant acts exactly where may_act lists that grant; where may_act says no, no
        citation acts; a seat answer is the seat answer.
    (2) the same worlds with strangers' rows added (a stranger node's grant naming K and its withdrawal, a claim to own K that K did not
        sign), and again with strangers' rows that name a row not held: may_act and the acts_under of a row whose past is the world's own
        rows give the same answers. No row signed only by strangers changes any answer for K."""
    bad, n = [], 0
    worlds = [(name, BASE + rows) for name, rows, _, raw in CASES if not raw] + [(name, BASE + rows) for name, rows, _, _, _, raw_ in
                                                                                  [(m[0], m[1], 0, 0, 0, m[6]) for m in MAY] if not raw_]
    sid = {r["id"] for r in STRANGERS + GAPROWS}
    for name, rows in worlds:
        ids = [r["id"] for r in rows]
        grants = [r["id"] for r in rows if r.get("family") == GRANT and r.get("subjects")]
        variants = [] if sid & set(ids) else [("strangers", STRANGERS, False), ("stranger gaps", STRANGERS + GAPROWS, True)]
        for room, seat in ((G, "ag"), ("gf", "agf")):
            heads = (seat,)
            for cited in [()] + [(g,) for g in grants]:
                probe = _PROBES.setdefault((tuple(ids), room, cited), CK.row("probe", "note", "AG", tuple(ids), family="chat:message", room=room,
                                                                       head=heads, cites=cited))         # one object: the state memo keys on it
                S = build(rows + [probe])
                au, ma = AC.acts_under(S, "probe"), AC.may_act(S, "AG", room, heads)
                n += 1
                acts = au[0] == "acts" and au[1] is not None
                listed = ma[0] == "yes" and cited and cited[0] in ma[1]
                if acts != bool(listed):
                    bad.append("agree: %s %s cites %s: acts_under %s, may_act %s" % (name, room, cited, au, ma))
                if ma[0] in ("not_seated", "removed") and au != ("not_bound", "no_agent_seat"):
                    bad.append("agree: %s %s: may_act %s but acts_under %s" % (name, room, ma, au))
                if ma[0] == "revoked" and au[0] not in ("nothing", "waits"):
                    bad.append("agree: %s %s: may_act %s but acts_under %s" % (name, room, ma, au))
                if room != G or cited not in ((), tuple(grants[:1])):
                    continue
                for vname, extra, gap in variants:           # strangers change nothing for K
                    allrows = rows + extra + [probe]
                    S2 = _gap_state(allrows) if gap else build(allrows)
                    au2, ma2 = AC.acts_under(S2, "probe"), AC.may_act(S2, "AG", room, heads)
                    n += 1
                    if (au2, ma2) != (au, ma):
                        bad.append("strangers: %s + %s %s: acts_under %s -> %s, may_act %s -> %s" % (name, vname, cited, au, au2, ma, ma2))
    return bad, n


_GAPMEMO = {}


def _gap_state(rows):
    """The concluded state of rows held with a parent that is not (no `kept` filter): strangers' gaps."""
    key = tuple(id(r) for r in rows)
    if key not in _GAPMEMO:
        _GAPMEMO[key] = CK.concluded(list(rows), RULE)
    return _GAPMEMO[key]


def run():
    bad, n = [], 0
    for name, rows, want, raw in CASES:
        full = BASE + rows
        for k, o in enumerate(orders(full, name)):
            n += 1
            got = check_all(o, want, raw)
            if got != want:
                bad.append("%s (order %d): want %s, got %s" % (name, k, want, got))
    bad += run_may()
    pb, pn = run_property()
    return bad + pb, n + pn + len(MAY)


def _enc(x):
    if isinstance(x, dict):
        return {k: _enc(v) for k, v in x.items()}
    if isinstance(x, (tuple, list, set, frozenset)):
        return [_enc(v) for v in (sorted(x) if isinstance(x, (set, frozenset)) else x)]
    return x


def fixture():
    """The case table for the crate: every case and every may_act case with its expected answer, over the rows as the crate reads them.
    `base` is the world every case adds its rows to; `raw` says the rows are read as held with a parent that is not."""
    return {"source": "models/causal_kernel/check_agent_consent.py", "base": _enc(BASE),
            "cases": [{"name": n, "rows": _enc(rows), "raw": raw, "want": _enc(want)} for n, rows, want, raw in CASES],
            "may_act": [{"name": n, "rows": _enc(rows), "raw": raw, "key": k, "room": room, "heads": list(heads), "want": _enc(want)}
                        for n, rows, k, room, heads, want, raw in MAY]}


def main():
    bad, n = run()
    for b in bad:
        print("DIFF:", b)
    caught, missed = 0, []
    for p in PLANTS:
        AC.MUT.clear()
        AC.MUT.add(p)
        b, _ = run()
        AC.MUT.clear()
        if b:
            caught += 1
        else:
            missed.append(p)
    for p in missed:
        print("NOT CAUGHT:", p)
    print("RESULT: %s: %d cases + %d may_act cases (%d reads, cases in 5 row orders, plus the acts_under/may_act agreement over every world), "
          "%d of %d planted breaks caught" % ("agent_consent", len(CASES), len(MAY), n, caught, len(PLANTS)))
    sys.exit(1 if bad or missed else 0)


if __name__ == "__main__":
    main()
