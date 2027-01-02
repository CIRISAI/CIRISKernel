#!/usr/bin/env python3
"""
check_refused_peer.py: does a node take a row from a peer it refuses (REFUSED_PEER.md section 1; refused_peer.py).

  1. CASES: one per sentence of the page's section 1 (1.1 refusals in force, 1.2 from the peer, 1.3 what is still taken, 1.4 bytes,
     1.5 what rests on it) and of its section 3, over REAL rows built with the seat constructors: a self roster with its devices
     (and the counted removal of one), a node's owner-binding with both statements, rooms, a counted eviction. Each case names the
     reads it relies on (`effects`) and the check asserts them over the rows seat.seat_rule concludes, so a removal, a binding or a
     seat that is only a stand-in cannot pass: the removed device reads as no person's, the binding reads as an owner, the room's
     roster at the head the row names has the key or lacks it.
  2. Every case replayed in other row orders: the answer is the same.
  3. A refusal changes no count: the same rows with and without the refusal rows give the same persons, owners and rosters.
  4. The planted breaks of refused_peer.py, each caught by a named case.
`fixture(with_refs)` is the table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/refused_peer.json).
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import key_end as KE  # noqa: E402
import key_grant as KG  # noqa: E402
import refused_peer as RP  # noqa: E402
import roomkey as RK  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

def RULE(r, P, past):
    """The seat model's own conclusion for the seat rows (offers, evictions, acceptances: a binding one side stated concludes nothing); a
    note, a withdrawal, a key record and a revocation conclude, so that the reading of who may withdraw is the model's, not the door's."""
    return True if r["kind"] in ("note", "withdraw", "rec", "revoke") else ST.seat_rule(r, P, past)
N = "N"
UNREAD = RP.UNREAD


def conclude(rows, rule=RULE):
    return CK.concluded(CK.kept(list(rows)), rule)


# ---- the world --------------------------------------------------------------------------------------------------------------
# node N, owned by person o1 (device o2); peer person p1 (devices p2, p3; a node X; the counted removal of p2); person t1
OS = ST.offer("OS", "o1", ("o1",), "self", "@", "self")
OA2 = ST.offer("oa2", "o1", "o2", "self", "OS", "group", ("OS",), head=("OS",), policy="self_roster_add", counted="self", cosigners=("o2",))
BN = ST.offer("bN", "N", "o1", "owner", "N", "self", ("OS",), cosigners=("o1",))
PS = ST.offer("PS", "p1", ("p1",), "self", "@", "self")
PA2 = ST.offer("pa2", "p1", "p2", "self", "PS", "group", ("PS",), head=("PS",), policy="self_roster_add", counted="self", cosigners=("p2",))
PA4 = ST.offer("pa4", "p1", "p3", "self", "PS", "group", ("pa2",), head=("pa2",), policy="self_roster_add", counted="self",
               cosigners=("p3", "p2"))
P4S = ST.offer("P4S", "p4", ("p4",), "self", "@", "self")
TS = ST.offer("TS", "t1", ("t1",), "self", "@", "self")
F = ST.found("f", "o1", ["o1", "p1"], {"moderate": ("o1",)}, cosigners=("p1",))                    # room f: o1 and p1
G = ST.found("g", "p1", ["p1", "z"], {"moderate": ("p1",)}, cosigners=("z",))                      # room g: p1 and z; o1 is not in it
F0 = ST.found("f0", "o1", ["o1"], {"moderate": ("o1",)})                                           # room f0: o1, then p1
ADD = ST.offer("addp", "o1", "p1", "member", "f0", "group", ("f0",), head=("f0",), cosigners=("p1", "o1"))
FX = ST.found("fx", "o1", ["o1", "X", "p1"], {"moderate": ("o1",)}, cosigners=("X", "p1"))         # room fx: o1, the peer's node X, p1
H = ST.found("H", "p1", ["p1", "z", "y"], {"moderate": ("p1",)}, cosigners=("z", "y"))             # room H: p1, z, y; o1 is not in it
BX = ST.offer("bX", "X", "p1", "owner", "X", "self", ("PS",), cosigners=("p1",))               # X is p1's node
BX2 = ST.offer("bX2", "X", "t1", "owner", "X", "self", ("TS",), cosigners=("t1",))             # and t1's, as a second owner
BXO = ST.offer("bXo", "X", "o1", "owner", "X", "self", ("OS",), cosigners=("o1",))             # and o1's
BXH = ST.offer("bXh", "p1", "p1", "owner", "X", "self", ("PS",))                                # only p1 stated it: in force for nobody
BX1 = ST.offer("bX1", "X", "p1", "owner", "X", "self", ("PS",), cosigners=("p1",))             # p1's binding again, re-signed
PRM = lambda names=(): ST.unseat("prm", "p1", "p2", "self", "PS", "group", ("pa4",) + tuple(names), head=("pa4",),
                                 policy="self_roster_evict", counted="self", cosigners=("p3",))
EVH = ST.unseat("ev", "p1", "z", "member", "H", "group", ("H",), head=("H",), cosigners=("y",))   # a counted eviction in room H
VK_ = ST.offer("VK", "kr", ("kr",), "key", "@", "self", room="prr")                                    # the node's room key in room prr
VXK = ST.offer("VXK", "xk", ("xk",), "key", "@", "self", room="prr")                                   # the peer's node's room key in prr
VXK2 = ST.offer("VXK2", "xk2", ("xk2",), "key", "@", "self", room="prr2")                              # ... and in a second room
VXK3 = ST.offer("VXK3", "xk3", ("xk3",), "key", "@", "self", room="prr")                               # a second voice of prr
VK2 = ST.offer("VK2", "kr2", ("kr2",), "key", "@", "self", room="prr2")
VK3 = ST.offer("VK3", "kr3", ("kr3",), "key", "@", "self", room="prr3")
RB_N = ST.offer("rbn", "N", "kr", "owner", "N", "self", ("VK", "bN"), cosigners=("kr",))
RB_N2 = ST.offer("rbn2", "N", "kr2", "owner", "N", "self", ("VK2", "bN"), cosigners=("kr2",))
RB_N3 = ST.offer("rbn3", "N", "kr3", "owner", "N", "self", ("VK3", "bN"), cosigners=("kr3",))
RB_X = ST.offer("rbx", "X", "xk", "owner", "X", "self", ("VXK",), cosigners=("xk",))
RB_X2 = ST.offer("rbx2", "X", "xk2", "owner", "X", "self", ("VXK2",), cosigners=("xk2",))
RB_X3 = ST.offer("rbx3", "X", "xk3", "owner", "X", "self", ("VXK3",), cosigners=("xk3",))
RN, RN2, RN3 = [VK_, RB_N], [VK2, RB_N2], [VK3, RB_N3]
RX, RX2, RX3 = [VXK, RB_X], [VXK2, RB_X2], [VXK3, RB_X3]
BC = ST.offer("bc", "Y", "o1", "owner", "Y", "self", ("OS",), cosigners=("o1",), for_key="t1")        # a contact of o1's person: t1
FT = ST.found("ft", "o1", ["o1", "t1"], {"moderate": ("o1",)}, cosigners=("t1",))                                          # a room o1 and t1 are in
BASE = [OS, OA2, BN, PS, PA2, PA4, P4S, TS, F, G, F0, ADD, H]
PAST = ("PS", "pa2", "pa4", "OS", "oa2", "bN", "TS")


def R(id, signer, past=PAST, extra=(), **kw):
    """A row of the peer or of anyone: a chat message that names the persons' rows (so each is in its past)."""
    kw.setdefault("family", "chat:message")
    return CK.row(id, "note", signer, tuple(past) + tuple(extra), **kw)


def RF(id, signer, peer, names=(), subjects=(N,)):
    return CK.row(id, "note", signer, tuple(names), family=RP.REFUSAL, subjects=tuple(subjects), refused_peer=peer)


def AD(id, signer, peers, names=(), subjects=(N,), head=()):
    return CK.row(id, "note", signer, tuple(names), family=RP.ADMISSION, subjects=tuple(subjects), refused_peers=tuple(peers), head=tuple(head))


def WDR(id, signer, target, names=()):
    return ST.withdraw(id, signer, target, names=tuple(names))


REF = RF("rf1", "N", "p1")
REF_O = RF("rf1", "o1", "p1", ("bN",))
REF_O2 = RF("rf1", "o1", "p1", ("bN", "rbn"))
BNL = ST.offer("bNl", "N", "o1", "owner", "N", "self", ("OS", "rbn"), cosigners=("o1",))


def BP(for_key=None, past=("PS",)):
    """An owner-binding of the peer's node X by p1, both sides stating it (the node signs, p1 cosigns), addressed to `for_key`."""
    return ST.offer("bP", "X", "p1", "owner", "X", "self", past, cosigners=("p1",), for_key=for_key)


def BR(for_key=None):
    """A re-binding of the node X, owned by p1 in its past, signed by X for t1."""
    return ST.offer("bXc", "X", "t1", "owner", "X", "self", ("TS", "bX"), cosigners=("t1",), for_key=for_key)


VN, HEAD_N = RK.voice_rows("vN", ["dN0", "dN1"])
VZ, HEAD_Z = RK.voice_rows("vZ", ["dZ0", "dZ1"])
PG = ST.found("pg", "p1", ["p1"], {"moderate": ("p1",)}, membership="private")                           # a private room
VM, HEAD_M = RK.voice_rows("vM", ["dM0", "dM1"])                                   # the same person's second voice (it started over)
VOICE_N = {"voices": {"pg": "dN0"}}                                                 # the binding: N's person's voice in room pg (never a row)


# a device of p1 that is also on t1's roster (both under the peer's control), and the re-adding of a removed device
TA = ST.offer("ta", "t1", "p2", "self", "TS", "group", ("TS",), head=("TS",), policy="self_roster_add", counted="self", cosigners=("p2",))
PRM2 = lambda: ST.unseat("prm2", "p1", "p2", "self", "PS", "group", ("rea",), head=("rea",), policy="self_roster_evict", counted="self",
                         cosigners=("p3",))                                                   # a second removal, after the re-add
READD = ST.offer("rea", "p1", "p2", "self", "PS", "group", ("prm",), head=("prm",), policy="self_roster_add", counted="self", cosigners=("p2", "p3"))


def PRV(to, extra=()):
    """A membership proposal from p1 into the private room pg, naming `to`."""
    return ST.proposal("pr", "p1", to, "pg", "pg", 9, names=tuple(extra))


def PRG(to, extra=()):
    """The same proposal into pg, naming as its head a held row of another room, g."""
    return ST.proposal("pr", "p1", to, "pg", "g", 9, names=tuple(extra))


# rows that have not concluded (they lack the voices the seat rules count): an eviction with no cosigner, a roster add with no policy
EVF_LACK = ST.unseat("evf", "p1", "o1", "member", "f", "group", ("f",), head=("f",), cosigners=())
EVZ_LACK = ST.unseat("evz", "t1", "z", "member", "H", "group", ("H",), head=("H",), cosigners=())
EVH_LACK = ST.unseat("evh", "p1", "y", "member", "H", "group", ("H",), head=("H",), cosigners=())
ADD_LACK = ST.offer("x1", "p1", "p5", "self", "PS", "group", ("pa4",), head=("pa4",), cosigners=())


def case(name, rows, rid, want, facts=None, effects=(), **kw):
    return {"name": name, "rows": BASE + list(rows), "rid": rid, "want": want, "facts": facts or {}, "effects": list(effects), **kw}


TAKEN = ("taken",)
NOT = lambda rf: ("not_taken", rf)
WAITS = lambda r: ("waits", r)
DEV_OF_P = ("person", "r", "p2", "p1")

CASES = [
    # ---- 1.1 the refusals in force
    case("no refusal: the peer's row is taken", [R("r", "p1")], "r", TAKEN),
    case("a refusal signed by the node: its peer's row is not taken", [REF, R("r", "p1")], "r", NOT("rf1")),
    case("a refusal signed by the node's live owner", [REF_O, R("r", "p1")], "r", NOT("rf1"), effects=[("owners", "rf1", "N", ["o1"])]),
    case("a refusal signed by a device of the live owner", [RF("rf1", "o2", "p1", ("bN", "oa2")), R("r", "p1")], "r", NOT("rf1"),
         effects=[("person", "rf1", "o2", "o1")]),
    case("a refusal signed by a stranger is no refusal", [RF("rf1", "z", "p1"), R("r", "p1")], "r", TAKEN),
    case("a refusal signed by another person is no refusal", [RF("rf1", "t1", "p1", ("TS",)), R("r", "p1")], "r", TAKEN),
    case("a refusal that names two peers is no refusal (the body carries exactly one)", [RF("rf1", "N", ("p1", "p4")), R("r", "p1")], "r", TAKEN),
    case("a refusal about another node is no refusal of this one", [RF("rf1", "N", "p1", subjects=("M",)), R("r", "p1")], "r", TAKEN),
    case("a refusal that names no peer refuses nobody", [RF("rf1", "N", None), R("r", "z")], "r", TAKEN),
    case("the owner's binding not in the refusal's own past: its signer is no owner there",
         [RF("rf1", "o1", "p1", ("OS",)), R("r", "p1")], "r", TAKEN, effects=[("owners", "rf1", "N", [])]),
    case("a refusal withdrawn by the node is lifted", [REF, WDR("w", "N", "rf1"), R("r", "p1", extra=("w",))], "r", TAKEN),
    case("a refusal the node signed, withdrawn by its owner, is lifted", [REF, WDR("w", "o1", "rf1", ("bN",)), R("r", "p1")], "r", TAKEN,
         effects=[("owners", "w", "N", ["o1"])]),
    case("a refusal the node signed, withdrawn by a device of its owner, is lifted",
         [REF, WDR("w", "o2", "rf1", ("bN", "oa2")), R("r", "p1")], "r", TAKEN, effects=[("person", "w", "o2", "o1")]),
    case("a refusal withdrawn by a stranger stands", [REF, WDR("w", "z", "rf1"), R("r", "p1")], "r", NOT("rf1")),
    case("a refusal withdrawn by a key of another person stands", [REF, WDR("w", "t1", "rf1", ("TS",)), R("r", "p1")], "r", NOT("rf1")),
    case("an owner whose binding is not in the withdrawal's own past does not lift the node's refusal",
         [REF, WDR("w", "o1", "rf1"), R("r", "p1")], "r", NOT("rf1"), effects=[("owners", "w", "N", [])]),
    case("a refusal the owner signed, withdrawn by the node as its subject, is lifted",
         [REF_O, WDR("w", "N", "rf1"), R("r", "p1")], "r", TAKEN),
    case("a refusal the owner signed, withdrawn by the owner, is lifted", [REF_O, WDR("w", "o1", "rf1"), R("r", "p1")], "r", TAKEN),
    case("a refusal the owner signed, withdrawn by a stranger, stands", [REF_O, WDR("w", "z", "rf1"), R("r", "p1")], "r", NOT("rf1")),
    case("two refusals of one peer, one withdrawn: the other stands", [REF, RF("rf2", "o1", "p1", ("bN",)), WDR("w", "N", "rf1"),
                                                                       R("r", "p1")], "r", NOT("rf2")),
    case("two refusals of one peer, both withdrawn: lifted", [REF, RF("rf2", "o1", "p1", ("bN",)), WDR("w", "N", "rf1"),
                                                              WDR("w2", "o1", "rf2"), R("r", "p1")], "r", TAKEN),
    case("two refusals of one peer, the second names the first: a second never lifts the first",
         [REF, RF("rf2", "N", "p1", ("rf1",)), R("r", "p1")], "r", NOT("rf1")),
    case("two refusals of two peers: the first peer's row", [REF, RF("rf2", "N", "p4"), R("r", "p1")], "r", NOT("rf1")),
    case("two refusals of two peers: the second peer's row", [REF, RF("rf2", "N", "p4"), R("r", "p4", ("P4S",))], "r", NOT("rf2")),
    case("two refusals of two peers: one withdrawn, the other still refused", [REF, RF("rf2", "N", "p4"), WDR("w", "N", "rf1"),
                                                                              R("r", "p4", ("P4S",))], "r", NOT("rf2")),
    case("two refusals of two peers: a third person's row is taken", [REF, RF("rf2", "N", "p4"), R("r", "t1", ("TS",))], "r", TAKEN),
    case("an admission's refused_peers set is one refusal of each peer: the first", [AD("ad1", "N", ("p1", "p4")), R("r", "p1")], "r",
         NOT("ad1")),
    case("an admission's refused_peers set is one refusal of each peer: the second",
         [AD("ad1", "N", ("p1", "p4")), R("r", "p4", ("P4S",))], "r", NOT("ad1")),
    case("an admission the node's owner signed", [AD("ad1", "o1", ("p1",), ("bN",), head=("bN",)), R("r", "p1")], "r", NOT("ad1")),
    case("an admission a stranger signed refuses nobody", [AD("ad1", "z", ("p1",)), R("r", "p1")], "r", TAKEN),
    case("an admission withdrawn: its refusals end with it", [AD("ad1", "N", ("p1",)), WDR("w", "N", "ad1"), R("r", "p1")], "r", TAKEN),
    case("an admission replaced by a later one that names it: its refusals end with it",
         [AD("ad1", "N", ("p1",)), AD("ad2", "N", ("p4",), ("ad1",)), R("r", "p1")], "r", TAKEN),
    case("an admission replaced by a later one: the later one's peer is refused",
         [AD("ad1", "N", ("p1",)), AD("ad2", "N", ("p4",), ("ad1",)), R("r", "p4", ("P4S",))], "r", NOT("ad2")),
    case("a withdrawn refusal beside an admission naming the peer: the admission still refuses",
         [REF, WDR("w", "N", "rf1"), AD("ad1", "N", ("p1",)), R("r", "p1")], "r", NOT("ad1")),
    # ---- 1.2 from the peer
    case("the signer is the peer's person", [REF, R("r", "p1")], "r", NOT("rf1")),
    case("the signer is a device of the peer's person", [REF, R("r", "p2")], "r", NOT("rf1"), effects=[DEV_OF_P]),
    case("a device removed (counted) before the row: the row is not the peer's", [REF, PRM(), R("r", "p2", extra=("prm",))], "r", TAKEN,
         effects=[("person", "r", "p2", None)]),
    case("a row in the past of the removal of its device is read as the peer's, and the removal that names it is a roster row the node takes: "
         "the row is needed (line 5)", [REF, R("r", "p2"), PRM(("r",))], "r", TAKEN, effects=[DEV_OF_P, ("person", "prm", "p2", "p1")]),
    case("a row concurrent with the removal of its device is the peer's", [REF, PRM(), R("r", "p2")], "r", NOT("rf1"),
         effects=[DEV_OF_P, ("person", "prm", "p2", "p1")]),
    case("the removal is real: a row after it, by the device that stayed, is still the peer's", [REF, PRM(), R("r", "p3", extra=("prm",))],
         "r", NOT("rf1"), effects=[("person", "r", "p3", "p1")]),
    case("a node the peer's person owns", [REF, BX, R("r", "X", ("PS", "bX"))], "r", NOT("rf1"), effects=[("owners", "r", "X", ["p1"])]),
    case("a node the peer owns by a binding held but not in the row's own past is the peer's (over all rows held)", [REF, BX, R("r", "X", ("PS",))],
         "r", NOT("rf1"), effects=[("owners", "r", "X", []), ("owners_all", "r", "X", ["p1"])]),
    case("a node no binding of the peer's is held for is not the peer's", [REF, R("r", "X", ("PS",))], "r", TAKEN, effects=[("owners_all", "r", "X", [])]),
    case("a node owned by the peer's person twice over (re-signed) has one owner", [REF, BX, BX1, R("r", "X", ("PS", "bX", "bX1"))],
         "r", NOT("rf1"), effects=[("owners", "r", "X", ["p1"])]),
    case("a node owned by another person is not the peer's", [REF, BX2, R("r", "X", ("TS", "bX2"))], "r", TAKEN,
         effects=[("owners", "r", "X", ["t1"])]),
    case("who carried the row is never read: a stranger's row carried by the peer", [REF, R("r", "z", carrier="p1")], "r", TAKEN),
    case("who carried the row is never read: the peer's row carried by the owner", [REF, R("r", "p1", carrier="o1")], "r", NOT("rf1")),
    case("a room key the host binds to the peer is the peer's", [REF, R("r", "rk")], "r", NOT("rf1"), facts={"room_keys": {"rk": "p1"}}),
    case("a room key with no binding is nobody's: its rows are taken", [REF, R("r", "rk")], "r", TAKEN),
    case("a room key bound to another person is not the peer's", [REF, R("r", "rk")], "r", TAKEN, facts={"room_keys": {"rk": "t1"}}),
    case("a room key the host holds a binding for and cannot read waits", [REF, R("r", "rk")], "r", WAITS("r"),
         facts={"room_keys": {"rk": UNREAD}}),
    case("a bound room key whose row is no row of a shared room is not taken", [REF, R("r", "rk", ("g",), room="g", head=("g",))], "r",
         NOT("rf1"), facts={"room_keys": {"rk": "p1"}}),
    case("a node with two live cosigned owner-bindings, one naming the peer: its row waits", [REF, BX, BX2, R("r", "X", ("PS", "TS", "bX", "bX2"))],
         "r", WAITS("r"), effects=[("owners", "r", "X", ["p1", "t1"])]),
    case("the same node, a row of a room both are in: the room line takes it, no wait",
         [REF, BX, BX2, FX, R("r", "X", ("PS", "TS", "bX", "bX2", "fx"), room="fx", head=("fx",))], "r", TAKEN,
         effects=[("owners", "r", "X", ["p1", "t1"]), ("members", "r", "fx", "X", True)]),
    case("the same node, a withdrawal of a held owner-binding: line 2 takes it, no wait",
         [REF, BX, BX2, WDR("wx", "X", "bX", ("bX2", "PS", "TS"))], "wx", TAKEN, effects=[("owners", "wx", "X", ["p1", "t1"])]),
    case("a node with one cosigned owner-binding and one that only the peer stated: no wait", [REF, BX2, BXH, R("r", "X", ("PS", "TS", "bX2", "bXh"))],
         "r", TAKEN, effects=[("owners", "r", "X", ["t1"])]),
    case("a node with only a binding the peer stated: not the peer's, no wait", [REF, BXH, R("r", "X", ("PS", "bXh"))], "r", TAKEN,
         effects=[("owners", "r", "X", [])]),
    case("a node with two owners, neither the peer: not the peer's, no wait", [REF, BX2, BXO, R("r", "X", ("TS", "OS", "bX2", "bXo"))],
         "r", TAKEN, effects=[("owners", "r", "X", ["o1", "t1"])]),
    # ---- 1.3 what is still taken
    case("1: a row of a room both are in", [REF, R("r", "p1", ("f",), room="f", head=("f",))], "r", TAKEN, effects=[("members", "r", "f", "p1", True),
                                                                                                        ("members", "r", "f", "o1", True)]),
    case("1: a row of a room the node's person is not in is not taken", [REF, R("r", "p1", ("g",), room="g", head=("g",))], "r", NOT("rf1"),
         effects=[("members", "r", "g", "o1", False), ("members", "r", "g", "p1", True)]),
    case("1: the signer not seated at the head the row names: not taken", [REF, R("r", "p1", ("f0",), room="f0", head=("f0",))], "r", NOT("rf1"),
         effects=[("members", "r", "f0", "p1", False)]),
    case("1: the signer seated at the head the row names: taken", [REF, R("r", "p1", ("addp",), room="f0", head=("addp",))], "r", TAKEN,
         effects=[("members", "r", "f0", "p1", True)]),
    case("1: a room key grant from the peer to the node in a shared room: taken",
         [REF, KG.grant("g1", "p1", "stream", "o1", "N", owner="p1", room="f", head=("f",), names=("PS",))], "g1", TAKEN,
         effects=[("members", "g1", "f", "p1", True), ("members", "g1", "f", "o1", True)]),
    case("1: a room key grant from the peer to the node outside a shared room: not taken",
         [REF, KG.grant("g1", "p1", "stream", "o1", "N", owner="p1", room="g", head=("g",), names=("PS",))], "g1", NOT("rf1")),
    case("1: a proposal into a room both are in: the room line comes first, it is taken",
         [REF, ST.proposal("pr", "p1", "o1", "f", "f", 9)], "pr", TAKEN, effects=[("members", "pr", "f", "o1", True)]),
    case("2: a withdrawal by the peer of a row the node holds", [REF, R("c", "N", ("bN",)), WDR("pw", "p1", "c", ("PS",))], "pw", TAKEN),
    case("2: an erasure of a held row", [REF, R("c", "N", ("bN",)), CK.row("er", "note", "p1", ("c", "PS"), family="erasure", target="c")],
         "er", TAKEN),
    case("2: a takedown of a held row", [REF, R("c", "N", ("bN",)), CK.row("tk", "note", "p1", ("c", "PS"), family="takedown_notice", target="c")],
         "tk", TAKEN),
    case("2: a revocation by the peer of its own key, ending a record the node holds",
         [REF, KE.rec("prec", "p1", 1, None, typ="user"), CK.row("rv", "revoke", "p1", ("prec", "PS"), key="p1", ra=None, head=())], "rv", TAKEN),
    case("2: a counted eviction of a seat the node holds",
         [REF, EVH, R("after", "z", ("ev",), room="H", head=("ev",))], "ev", TAKEN, effects=[("members", "after", "H", "z", False),
                                                                                         ("members", "after", "H", "p1", True)]),
    case("2: a plain row of the peer is no end", [REF, R("r", "p1")], "r", NOT("rf1")),
    case("3: a key record of the peer's device", [REF, KE.rec("rec2", "p2", 1, None, typ="user", names=("PS", "pa2"))], "rec2", TAKEN),
    case("3: a key record of a node the peer's person owns", [REF, BX, KE.rec("recx", "X", 1, 5, typ="node", names=("PS", "bX"))], "recx", TAKEN),
    case("3: a key record of a node nobody of the peer's owns is not the peer's", [REF, KE.rec("recx", "X", 1, 5, typ="node")], "recx", TAKEN),
    case("3: a roster row of the peer's own roster", [REF, ST.offer("pa5", "p1", "p5", "self", "PS", "group", ("pa4",), head=("pa4",),
                                                                 policy="self_roster_add", counted="self", cosigners=("p5", "p2"))],
         "pa5", TAKEN),
    case("4: an owner-binding of the peer's node, no request", [REF, BP()], "bP", TAKEN, effects=[("owners_own", "bP", "X", ["p1"])]),
    case("4: a node re-bound away from the peer by a binding naming the old one is no longer the peer's by its own binding",
         [REF, BX, BR()], "bXc", TAKEN, effects=[("owners", "bXc", "X", ["p1"]), ("owners_own", "bXc", "X", ["t1"])]),
    case("4: a request from a node with two live owners, one the peer: the wait is not lifted by line 4 or 5",
         [REF, BX, BX2, ST.proposal("pr", "X", "o1", "g", "g", 9, names=("PS", "TS", "bX", "bX2"))], "pr", WAITS("pr"),
         effects=[("owners", "pr", "X", ["p1", "t1"])]),
    case("4: an owner-binding addressed to another contact is no request", [REF, BP(for_key="q9")], "bP", TAKEN),
    case("4: an owner-binding addressed to the node, a contact request: not taken", [REF, BP(for_key="N")], "bP", NOT("rf1")),
    case("4: a contact request to the node's owner: not taken", [REF, BP(for_key="o1")], "bP", NOT("rf1")),
    case("4: a contact request to a device of the node's owner: not taken", [REF, BP(for_key="o2")], "bP", NOT("rf1")),

    case("5: a row the node holds names the peer's row", [REF, R("c0", "p1"), R("h", "N", ("bN",), extra=("c0",))], "c0", TAKEN),
    case("5: a row only the peer's own row names, the peer a stranger to the node: not taken",
         [RF("rf2", "N", "p4"), R("c0", "p4", ("P4S",)), R("c1", "p4", ("P4S",), extra=("c0",))], "c0", NOT("rf2"), effects=[("known", "p4", False)]),
    case("5: a row only the peer's own row names, the peer seated with the node's person in room f (known): taken",
         [REF, R("c0", "p1"), R("c1", "p1", extra=("c0",))], "c0", TAKEN, effects=[("known", "p1", True)]),
    case("5: a row a stranger's held row names: not taken (a stranger names nothing in)", [REF, R("c0", "p1"), R("h", "z", extra=("c0",))], "c0",
         NOT("rf1"), effects=[("known", "z", False)]),
    case("5: known, a key of the node's person (a device of its owner) names it in: taken",
         [REF, R("c0", "p1"), R("h", "o2", ("bN", "oa2"), extra=("c0",))], "c0", TAKEN, effects=[("known", "o2", True)]),
    case("5: known, a voice key the host binds to the node's person names it in: taken",
         [REF, R("c0", "p1"), PG, *VN, R("h", "dN1", ("pg",), extra=("c0",))], "c0", TAKEN, facts=VOICE_N, effects=[("known", "dN1", True)]),
    case("5: known, a key in the host's trust set names it in: taken",
         [REF, R("c0", "p1"), R("h", "z", extra=("c0",))], "c0", TAKEN, facts={"trusted": ["z"]}, effects=[("known", "z", True)]),
    case("5: known, a device of a live contact of the node's person names it in: taken",
         [REF, R("c0", "p1"), BC, R("h", "t1", ("TS",), extra=("c0",))], "c0", TAKEN, effects=[("contact", "o1", "t1", "live"), ("known", "t1", True)]),
    case("5: the same key, no contact: not taken", [REF, R("c0", "p1"), R("h", "t1", ("TS",), extra=("c0",))], "c0", NOT("rf1"),
         effects=[("known", "t1", False)]),
    case("5: known, a key seated now in a room the node's person is in names it in: taken",
         [REF, R("c0", "p1"), FT, R("h", "t1", ("TS", "ft"), extra=("c0",))], "c0", TAKEN, effects=[("known", "t1", True)]),
    case("5: a fresh key names the post: not taken", [REF, R("c0", "p1"), R("h", "fr", extra=("c0",))], "c0", NOT("rf1"), effects=[("known", "fr", False)]),
    case("5: the same fresh key, later seated in a room the node's person is in: taken",
         [REF, R("c0", "p1"), ST.found("fz", "o1", ["o1", "fr"], {"moderate": ("o1",)}, cosigners=("fr",)), R("h", "fr", ("fz",), extra=("c0",))], "c0", TAKEN,
         effects=[("known", "fr", True)]),
    case("5: the same fresh key, made a contact: taken",
         [REF, R("c0", "p1"), ST.offer("bcf", "Y", "o1", "owner", "Y", "self", ("OS",), cosigners=("o1",), for_key="fr"), R("h", "fr", extra=("c0",))],
         "c0", TAKEN, effects=[("known", "fr", True)]),
    case("5: a member who left the shared room no longer counts: not taken",
         [REF, R("c0", "p1"), ST.found("ft", "o1", ["o1", "t1", "y"], {"moderate": ("o1",)}, cosigners=("t1", "y")),
          ST.unseat("lv", "o1", "t1", "member", "ft", "group", ("ft",), head=("ft",), cosigners=("y",)),
          R("h", "t1", ("TS", "ft"), extra=("c0",))], "c0", NOT("rf1"), effects=[("known", "t1", False)]),
    case("5: a row of several voices names by each: one known voice is enough",
         [REF, R("c0", "p1"), R("h", "z", ("bN", "oa2"), extra=("c0",), cosigners=("o2",))], "c0", TAKEN),
    case("5: a row of several voices, none known: not taken",
         [REF, R("c0", "p1"), R("h", "z", extra=("c0",), cosigners=("t1",))], "c0", NOT("rf1")),
    case("5: a request a held row names is still not taken", [REF, ST.proposal("pr", "p1", "o1", "g", "g", 9), R("h", "N", ("bN",), extra=("pr",))],
         "pr", NOT("rf1"), effects=[("members", "pr", "g", "o1", False)]),
    case("5: a contact request a held row names is still not taken",
         [REF, BP(for_key="N"), R("h", "N", ("bN",), extra=("bP",))],
         "bP", NOT("rf1")),
    case("5: a proposal addressed to someone else is no request: a held row names it",
         [REF, ST.proposal("pr", "p1", "z", "g", "g", 9), R("h", "N", ("bN",), extra=("pr",))], "pr", TAKEN),
    case("an addressed row that is no request is taken only by a line: a proposal to someone else, named by nothing",
         [REF, ST.proposal("pr", "p1", "z", "g", "g", 9)], "pr", NOT("rf1")),
    case("a proposal outside any shared room, named by no held row", [REF, ST.proposal("pr", "p1", "o1", "g", "g", 9)], "pr", NOT("rf1")),
    # ---- faults 1 to 3 (the reading over every row held; the wait before the answer; the person seated)
    case("1: a device of the peer whose row names neither the roster nor its seat is still the peer's", [REF, R("r", "p2", ())], "r", NOT("rf1"),
         effects=[("person_held", "r", "p2", "p1")]),
    case("1: a row of a device whose removal does not name the row, concurrent with it: not taken", [REF, PRM(), R("r", "p2", ())], "r", NOT("rf1")),
    case("1: a row of a device whose removal is in the row's own past: taken", [REF, PRM(), R("r", "p2", (), extra=("prm", "pa4", "pa2", "PS"))],
         "r", TAKEN, effects=[("person", "r", "p2", None)]),
    case("1: a node the peer owns whose row names no binding is still the peer's", [REF, BX, R("r", "X", ())], "r", NOT("rf1")),
    case("1: a node passed on to another person by a binding that names the old one, row naming neither: not the peer's",
         [REF, BX, BR(), R("r", "X", ())], "r", TAKEN, effects=[("owners_all", "r", "X", ["t1"])]),
    case("1: the same node, the row naming the old binding in its own past: the peer's", [REF, BX, BR(), R("r", "X", ("PS", "bX"))], "r",
         NOT("rf1")),
    case("1: a node with two live owners over all rows held, one the peer, its row naming neither: it waits", [REF, BX, BX2, R("r", "X", ())],
         "r", WAITS("r"), effects=[("owners_all", "r", "X", ["p1", "t1"])]),
    case("1: a room key whose bound person's device row names no roster: still the peer's", [REF, R("r", "rk", ())], "r", NOT("rf1"),
         facts={"room_keys": {"rk": "p2"}}),
    case("2: line 1 cannot be read, the head is not held: it waits for the head, never not taken",
         [REF, R("r", "p1", ("f",), room="f", head=("zz",))], "r", WAITS("zz")),
    case("3: a device of a seated person posts in the room: taken",
         [REF, R("r", "p2", ("f", "PS", "pa2"), room="f", head=("f",))], "r", TAKEN, effects=[("members", "r", "f", "p2", False),
                                                                                           ("members", "r", "f", "p1", True)]),
    case("3: a device of a person who is not seated posts in the room: not taken",
         [REF, R("r", "p2", ("g", "PS", "pa2"), room="g", head=("g",))], "r", NOT("rf1")),
    case("5: a node with two live owners, both refused: not taken, not a wait",
         [REF, RF("rf2", "N", "t1"), BX, BX2, R("r", "X", ())], "r", NOT("rf1")),
    case("5: a row from two refused peers (a device of p1 that the host binds to p4), a roster row of p1: still from p4",
         [REF, RF("rf2", "N", "p4"), ST.offer("pa5", "p3", "p5", "self", "PS", "group", ("pa4",), head=("pa4",), policy="self_roster_add",
                                              counted="self", cosigners=("p5", "p2"))], "pa5", NOT("rf2"), facts={"room_keys": {"p3": "p4"}}),
    case("5: the same row from one refused peer only: the roster row is taken", [REF, ST.offer("pa5", "p3", "p5", "self", "PS", "group", ("pa4",),
                                                                                              head=("pa4",), policy="self_roster_add",
                                                                                              counted="self", cosigners=("p5", "p2"))],
         "pa5", TAKEN),
    case("4: an admission by the node and a concurrent one by its owner: the owner settles (the node's peer is lifted)",
         [AD("ad1", "N", ("p1",)), AD("ad2", "o1", ("p4",), ("bN",), head=("bN",)), R("r", "p1")], "r", TAKEN),
    case("4: an admission by the node and a concurrent one by its owner: the owner's peer is refused",
         [AD("ad1", "N", ("p1",)), AD("ad2", "o1", ("p4",), ("bN",), head=("bN",)), R("r", "p4", ("P4S",))], "r", NOT("ad2")),
    case("4: a later row of the owner naming both decides", [AD("ad1", "N", ("p1",)), AD("ad2", "o1", ("p4",), ("bN",), head=("bN",)),
                                                           AD("ad3", "o1", ("p1",), ("ad1", "ad2", "bN"), head=("bN",)), R("r", "p1")], "r", NOT("ad3")),
    case("4: a later row of the node naming both decides against the owner",
         [AD("ad1", "N", ("p1",)), AD("ad2", "o1", ("p4",), ("bN",), head=("bN",)), AD("ad3", "N", ("p5",), ("ad1", "ad2")), R("r", "p1")],
         "r", TAKEN),
    case("4: an owner's admission naming no owner-binding in its head refuses nobody", [AD("ad1", "o1", ("p1",), ("bN",)), R("r", "p1")], "r", TAKEN),
    case("8: a withdrawal of a withdrawal lifts nothing: the refusal stays withdrawn",
         [REF, WDR("w", "N", "rf1"), WDR("w2", "N", "w"), R("r", "p1")], "r", TAKEN),
    # ---- the set reading of a person, the wait over all rows, the device removed and added again
    case("A: a device of the peer that is also seated on another person's roster is still the peer's", [REF, TA, R("r", "p2", PAST + ("ta",))], "r",
         NOT("rf1"), effects=[("persons_held", "r", "p2", ["p1", "t1"]), ("person", "r", "p2", None)]),
    case("A: the same device in a room both are in: seated by any person it is a device of",
         [REF, TA, R("r", "p2", PAST + ("ta", "f"), room="f", head=("f",))], "r", TAKEN),
    case("A: the same device, a room the node's person is not in: not taken", [REF, TA, R("r", "p2", PAST + ("ta", "g"), room="g", head=("g",))], "r",
         NOT("rf1")),
    case("A: a room key bound to a person whose device sits on two rosters: still the peer's", [REF, TA, R("r", "rk", PAST + ("ta",))], "r", NOT("rf1"),
         facts={"room_keys": {"rk": "p2"}}),
    case("A: an owner that is a device of two persons, one the peer: the node is the peer's", [REF, TA, BX, R("r", "X", ("PS", "bX"))], "r", NOT("rf1")),
    case("B: a node with two live owners, P and Q, whose row names only Q's binding: it waits",
         [REF, BX, BX2, R("r", "X", ("TS", "bX2"))], "r", WAITS("r"), effects=[("owners", "r", "X", ["t1"]), ("owners_all", "r", "X", ["p1", "t1"])]),
    case("B: the same, P's binding ended by a withdrawal held beside the row (not in its past): the node has one owner, not the peer",
         [REF, BX, BX2, WDR("wbx", "X", "bX", ("PS",)), R("r", "X", ("TS", "bX2"))], "r", TAKEN, effects=[("owners_all", "r", "X", ["t1"])]),
    case("B: the same, P's binding ended in the row's own past: not the peer's",
         [REF, BX, BX2, WDR("wbx", "X", "bX", ("PS",)), R("r", "X", ("TS", "bX2", "wbx"))], "r", TAKEN),
    case("C: a device removed and added again, both in the row's past: the peer's", [REF, PRM(), READD, R("r", "p2", PAST + ("prm", "rea"))], "r",
         NOT("rf1"), effects=[("person", "r", "p2", "p1")]),
    case("C: the removal in the row's past, the re-add held but not in it: seated now, so the peer's",
         [REF, PRM(), READD, R("r", "p2", PAST + ("prm",))], "r", NOT("rf1"), effects=[("person", "r", "p2", None), ("persons_held", "r", "p2", ["p1"])]),
    case("C: the removal in the row's past and no re-add held: not the peer's", [REF, PRM(), R("r", "p2", PAST + ("prm",))], "r", TAKEN,
         effects=[("persons_held", "r", "p2", [])]),
    case("C: removed and not re-added, a row beside the removal: seated before, no counting removal in its past: the peer's",
         [REF, PRM(), R("r", "p2", PAST)], "r", NOT("rf1")),
    case("F2: a node whose binding to the peer is ended by a row held and not in the row's past: a row naming the old binding is the peer's",
         [REF, BX, WDR("wbx", "X", "bX", ("PS",)), R("r", "X", ("PS", "bX"))], "r", NOT("rf1"), effects=[("owners", "r", "X", ["p1"]), ("owners_all", "r", "X", [])]),
    case("F2: the same node, a row that names nothing: judged by the owner now, who is nobody's",
         [REF, BX, WDR("wbx", "X", "bX", ("PS",)), R("r", "X", ("PS",))], "r", TAKEN),
    case("F2: the same node, a row that names the end: not the peer's", [REF, BX, WDR("wbx", "X", "bX", ("PS",)), R("r", "X", ("PS", "bX", "wbx"))], "r", TAKEN),
    case("C: removed, added again, the row, then removed again by a removal beside it: the first removal is answered by the re-add in the row's past",
         [REF, PRM(), READD, PRM2(), R("r", "p2", PAST + ("prm", "rea")), R("a1", "z", PAST + ("prm",)), R("a2", "z", PAST + ("prm", "rea", "prm2"))],
         "r", NOT("rf1"), effects=[("person", "a1", "p2", None), ("person", "r", "p2", "p1"), ("person", "a2", "p2", None),
                                   ("persons_held", "r", "p2", ["p1"]), ("persons_now", "r", "p2", [])]),
    case("C: a device removed and added again, neither named: the peer's", [REF, PRM(), READD, R("r", "p2", PAST)], "r", NOT("rf1"),
         effects=[("person_held", "r", "p2", "p1")]),
    # ---- near misses of a request (section 1.3: the two requests are the whole list)
    case("near miss: an addressed room key grant outside a shared room, named by nothing: not taken",
         [REF, KG.grant("g1", "p1", "stream", "o1", "N", owner="p1", room="g", head=("g",), names=("PS",))], "g1", NOT("rf1")),
    case("near miss: an addressed room key grant outside a shared room, named by a held row: taken",
         [REF, KG.grant("g1", "p1", "stream", "o1", "N", owner="p1", room="g", head=("g",), names=("PS",)), R("h", "N", ("bN",), extra=("g1",))],
         "g1", TAKEN),
    case("near miss: an mls:welcome outside a shared room: not taken", [REF, R("w1", "p1", to=("o1",), family="mls:welcome")], "w1", NOT("rf1")),
    case("near miss: an mls:welcome named by a held row: taken",
         [REF, R("w1", "p1", to=("o1",), family="mls:welcome"), R("h", "N", ("bN",), extra=("w1",))], "w1", TAKEN),
    case("near miss: an mls:welcome of a room both are in: the room line", [REF, R("w1", "p1", ("f",), room="f", head=("f",), to=("o1",),
                                                                             family="mls:welcome")], "w1", TAKEN),
    case("near miss: a deferral:request outside a shared room: not taken", [REF, R("d1", "p1", to=("o1",), family="deferral:request")], "d1", NOT("rf1")),
    case("near miss: a deferral:request named by a held row: taken",
         [REF, R("d1", "p1", to=("o1",), family="deferral:request"), R("h", "N", ("bN",), extra=("d1",))], "d1", TAKEN),
    case("near miss: a deferral:request of a room both are in: the room line", [REF, R("d1", "p1", ("f",), room="f", head=("f",), to=("o1",),
                                                                                 family="deferral:request")], "d1", TAKEN),
    case("near miss: an addressed identity:occurrence is a roster row: taken", [REF, ST.offer("oc", "p1", "o1", "self", "PS", "group", ("pa4",),
                                                                                           head=("pa4",), policy="self_roster_add", counted="self",
                                                                                           cosigners=("o1", "p2"))], "oc", TAKEN),
    case("near miss: the revocation of an identity:occurrence is a roster row: taken",
         [REF, ST.unseat("oc2", "p1", "p3", "self", "PS", "group", ("pa4",), head=("pa4",), policy="self_roster_evict", counted="self",
                         cosigners=("p2",)), R("aft", "z", ("oc2",))], "oc2", TAKEN,
         effects=[("person", "aft", "p3", None), ("person", "oc2", "p3", "p1")]),
    case("request: an invitation to a private room naming a room key of the person's voice (rows + the binding fact): not taken",
         [REF, PG, *VN, PRV("dN1")], "pr", NOT("rf1"), facts=VOICE_N, effects=[("keys", "dN0", ["dN0", "dN1"])]),
    case("request: the same invitation, named by a held row, is still not taken",
         [REF, PG, *VN, PRV("dN1"), R("h", "N", ("bN",), extra=("pr",))], "pr", NOT("rf1"), facts=VOICE_N),
    case("request: no voice of the node's person is bound for the private room: the invitation waits on it",
         [REF, PG, *VN, PRV("dN1")], "pr", WAITS("voice:pg")),
    case("request: no voice bound, named by a held row: still waits, never taken by line 5",
         [REF, PG, *VN, PRV("dN1"), R("h", "N", ("bN",), extra=("pr",))], "pr", WAITS("voice:pg")),
    case("request: a key of another voice, held, is not the person's: no request, named by a held row, taken",
         [REF, PG, *VN, *VZ, PRV("dZ1"), R("h", "N", ("bN",), extra=("pr",))], "pr", TAKEN, facts=VOICE_N),
    case("request: a key of another voice, named by nothing: not taken", [REF, PG, *VN, *VZ, PRV("dZ1")], "pr", NOT("rf1"), facts=VOICE_N),
    case("request: a key of another person's self roster is no request: named by a held row, taken",
         [REF, PG, *VN, PRV("t1"), R("h", "N", ("bN",), extra=("pr",))], "pr", TAKEN, facts=VOICE_N, effects=[("person_held", "pr", "t1", "t1")]),
    case("request: a key no held roster seats, a voice bound: the invitation waits on that key",
         [REF, PG, *VN, PRV("dQ")], "pr", WAITS("voice_key:dQ"), facts=VOICE_N),
    # the room's founding row not held. A proposal names its head, so with the head not held the proposal itself waits; one whose head is a
    # held row of ANOTHER room concludes, and its room cannot be told private or public
    case("request: the room's founding row and the head not held: the proposal itself waits",
         [REF, *VN, PRV("dQ"), R("h", "N", ("bN",), extra=("pr",))], "pr", WAITS("pr"), facts=VOICE_N),
    case("request: the room's founding row is not held: the invitation waits on it, never taken by line 5",
         [REF, *VN, PRG("dQ"), R("h", "N", ("bN",), extra=("pr",))], "pr", WAITS("pg"), facts=VOICE_N),
    case("request: an invitation that states no room is never read as no request: it waits on itself",
         [REF, *VN, dict(PRG("dQ"), obj=None), R("h", "N", ("bN",), extra=("pr",))], "pr", WAITS("pr"), facts=VOICE_N),
    case("request: the room's founding row is not held, named by nothing: waits on it", [REF, *VN, PRG("dQ")], "pr", WAITS("pg"), facts=VOICE_N),
    case("request: the room's founding row is not held, the key is another voice's: waits on the room, not on the key",
         [REF, *VN, *VZ, PRG("dZ1"), R("h", "N", ("bN",), extra=("pr",))], "pr", WAITS("pg"), facts=VOICE_N),
    case("request: the room's founding row is not held, the key is the node's person's: a request, not taken",
         [REF, *VN, PRG("o1"), R("h", "N", ("bN",), extra=("pr",))], "pr", NOT("rf1"), facts=VOICE_N),
    case("request: the room's founding row is not held, the key is on another person's own roster: no request, named by a held row, taken",
         [REF, *VN, PRG("t1"), R("h", "N", ("bN",), extra=("pr",))], "pr", TAKEN, facts=VOICE_N),
    case("request: a node whose general owner is withdrawn and that a voice binds: the voice owns it in its room only, so the invitation waits on the voice",
         [REF, WDR("wbn", "o1", "bN", ("bN",)), PG, *VN, ST.offer("bV", "N", "dN0", "owner", "N", "self", (HEAD_N, "wbn"), cosigners=("dN0",)),
          PRV("dN1", extra=("bV",))], "pr", WAITS("voice:pg"), effects=[("live_owner", "N", None)]),
    case("request: a proposal into a public room naming a key no roster seats is no request", [REF, ST.proposal("pr", "p1", "zz", "g", "g", 9),
                                                                                                R("h", "N", ("bN",), extra=("pr",))], "pr", TAKEN),
    # ---- voices are a SET per private room (a person who started over has two)
    case("voices: a single key is a one-element set (the same as before)",
         [REF, PG, *VN, PRV("dN1")], "pr", NOT("rf1"), facts={"voices": {"pg": {"dN0"}}}, effects=[("keys", "dN0", ["dN0", "dN1"])]),
    case("voices: two voices, an invitation naming a room key of the first: a request, not taken",
         [REF, PG, *VN, *VM, PRV("dN1")], "pr", NOT("rf1"), facts={"voices": {"pg": {"dN0", "dM0"}}}),
    case("voices: two voices, an invitation naming a room key of the second: a request, not taken",
         [REF, PG, *VN, *VM, PRV("dM1")], "pr", NOT("rf1"), facts={"voices": {"pg": {"dN0", "dM0"}}},
         effects=[("keys", "dM0", ["dM0", "dM1"])]),
    case("voices: two voices, named by a held row, a key of the second: still not taken",
         [REF, PG, *VN, *VM, PRV("dM1"), R("h", "N", ("bN",), extra=("pr",))], "pr", NOT("rf1"),
         facts={"voices": {"pg": ["dN0", "dM0"]}}),
    case("voices: two voices, named by a held row, a key of the first: still not taken",
         [REF, PG, *VN, *VM, PRV("dN1"), R("h", "N", ("bN",), extra=("pr",))], "pr", NOT("rf1"), facts={"voices": {"pg": ["dN0", "dM0"]}}),
    case("voices: only the first of two voices is bound: a key of the second held voice is another voice's, named by a held row: taken",
         [REF, PG, *VN, *VM, PRV("dM1"), R("h", "N", ("bN",), extra=("pr",))], "pr", TAKEN, facts={"voices": {"pg": {"dN0"}}}),
    case("voices: an empty set is an entry (the node has no voice there): a held voice's key is another's, named by a held row: taken",
         [REF, PG, *VN, PRV("dN1"), R("h", "N", ("bN",), extra=("pr",))], "pr", TAKEN, facts={"voices": {"pg": set()}}),
    case("voices: an empty set, a key no held roster seats: waits on that key, not on the voice",
         [REF, PG, *VN, PRV("dQ")], "pr", WAITS("voice_key:dQ"), facts={"voices": {"pg": set()}}),
    case("voices: no entry for the room (another room has one): waits on the voice",
         [REF, PG, *VN, *VZ, PRV("dN1")], "pr", WAITS("voice:pg"), facts={"voices": {"other": {"dZ0"}}}),
    case("voices: two voices, a key of neither, no roster seats it: waits on that key",
         [REF, PG, *VN, *VM, PRV("dQ")], "pr", WAITS("voice_key:dQ"), facts={"voices": {"pg": {"dN0", "dM0"}}}),
    # ---- one key, several owner-bindings: the person's and a room key's (OWNERS.md; seat.owner_class)
    case("owners: the node bound by its person and by a room key: the owner's refusal is in force", [REF_O2, *RN, R("r", "p1")], "r", NOT("rf1"),
         effects=[("live_owner", "N", "o1")]),
    case("owners: the same, the refusal made before the room binding (it names the person's binding alone)", [REF_O, *RN, R("r", "p1")], "r", NOT("rf1"),
         effects=[("live_owner", "N", "o1")]),
    case("owners: a node-signed refusal, the node also bound in a room", [REF, *RN, R("r", "p1")], "r", NOT("rf1")),
    case("owners: the node bound in two rooms and by its person: still the person's", [REF_O2, *RN, *RN2, R("r", "p1")], "r", NOT("rf1"),
         effects=[("live_owner", "N", "o1")]),
    case("owners: the node bound in three rooms and by its person: still the person's", [REF_O2, *RN, *RN2, *RN3, R("r", "p1")], "r", NOT("rf1"),
         effects=[("live_owner", "N", "o1")]),
    case("owners: the person's binding arriving last (it names the room binding): the same", [REF_O2, *RN, dict(BNL), R("r", "p1")], "r", NOT("rf1")),
    case("owners: the person's binding withdrawn: a room binding never takes its place, the owner's refusal is no refusal",
         [RF("rf1", "o1", "p1", ("bN", "rbn", "wbn")), *RN, WDR("wbn", "o1", "bN", ("bN", "rbn")), R("r", "p1", extra=("wbn",))], "r", TAKEN),
    case("owners: the peer's node bound by its person and by a room key the host gives to the peer: the peer's", [REF, BX, *RX, R("r", "X", ("PS", "bX", "rbx"))],
         "r", NOT("rf1"), facts={"room_keys": {"xk": "p1"}}),
    case("owners: the peer's node known by a room binding alone, the room key the host gives to the peer: the peer's", [REF, *RX, R("r", "X", ("rbx",))],
         "r", NOT("rf1"), facts={"room_keys": {"xk": "p1"}}),
    case("owners: the same, the host gives the room key to nobody: its rows are taken", [REF, *RX, R("r", "X", ("rbx",))], "r", TAKEN),
    case("owners: the same, the host gives the room key to another person: taken", [REF, *RX, R("r", "X", ("rbx",))], "r", TAKEN, facts={"room_keys": {"xk": "t1"}}),
    case("owners: the peer's node bound in two rooms, one room key the peer's: the one owner of that class", [REF, *RX, *RX2, R("r", "X", ("rbx", "rbx2"))],
         "r", NOT("rf1"), facts={"room_keys": {"xk": "p1", "xk2": "t1"}}),
    case("owners: two voices of one class own the peer's node, one the peer's: it waits", [REF, *RX, *RX3, R("r", "X", ("rbx", "rbx3"))],
         "r", WAITS("r"), facts={"room_keys": {"xk": "p1"}}),
    case("owners: one room where two voices own the peer's node waits, another where the peer's room key alone owns it says yes: the peer's, whichever room sorts first",
         [REF, *RX, *RX3, *RX2, R("r", "X", ("rbx", "rbx3", "rbx2"))], "r", NOT("rf1"), facts={"room_keys": {"xk": "p1", "xk2": "p1"}}),
    case("owners: the peer's room key owns the node in its room, another person owns it outside rooms: the peer's (the one owner of a room class counts)",
         [REF, BX2, *RX, R("r", "X", ("TS", "bX2", "rbx"))], "r", NOT("rf1"), facts={"room_keys": {"xk": "p1"}}),
    # ---- a refusal row that states no subject (1.6): an unset fact is never the permissive answer
    case("unstated: a refusal that states no subject: a row of the peer waits on it (it may be about this node)",
         [RF("rf1", "N", "p1", subjects=()), R("r", "p1")], "r", WAITS("rf1")),
    case("unstated: the same, a row of someone never refused waits too (the refusal's peer is not read)",
         [RF("rf1", "N", "p1", subjects=()), R("r", "t1", ("TS",))], "r", WAITS("rf1")),
    case("unstated: an admission that states no subject waits too", [AD("ad1", "N", ("p1",), subjects=()), R("r", "p1")], "r", WAITS("ad1")),
    case("unstated: beside a refusal in force, a row waits on the one that states none", [REF, RF("rf0", "N", "p4", subjects=()), R("r", "p1")], "r",
         WAITS("rf0")),
    case("unstated: two that state none: the row waits on the least", [RF("rf3", "N", "p1", subjects=()), RF("rf2", "N", "p4", subjects=()),
                                                                     R("r", "p1")], "r", WAITS("rf2")),
    case("unstated: the row that states none, arriving, is not held: it does not wait on itself", [RF("rf1", "N", "p1", subjects=())], "rf1", TAKEN),
    case("unstated: one withdrawn by the node still waits (a withdrawal reads the subject it cannot read)",
         [RF("rf1", "N", "p1", subjects=()), WDR("w", "N", "rf1"), R("r", "p1", extra=("w",))], "r", WAITS("rf1")),
    case("unstated: a refusal that states no subject, signed by a stranger, is ignored whatever it leaves out",
         [RF("rf1", "z", "p1", subjects=()), R("r", "p1")], "r", TAKEN),
    case("unstated: the same, an admission signed by a stranger", [AD("ad1", "z", ("p1",), subjects=()), R("r", "p1")], "r", TAKEN),
    case("unstated: the same, beside a refusal in force: the peer's row is still not taken, no wait",
         [REF, RF("rf0", "z", "p4", subjects=()), R("r", "p1")], "r", NOT("rf1")),
    case("unstated: signed by the node's live owner it waits", [RF("rf1", "o1", "p1", ("bN",), subjects=()), R("r", "p1")], "r", WAITS("rf1")),
    case("unstated: signed by another person's key it is ignored", [RF("rf1", "t1", "p1", ("TS",), subjects=()), R("r", "p1")], "r", TAKEN),
    case("unstated: several subjects, this node among them (on the wire there is one), signed by the node: it waits",
         [RF("rf1", "N", "p1", subjects=(N, "M")), R("r", "p1")], "r", WAITS("rf1")),
    case("unstated: several subjects, this node not among them: about others, ignored", [RF("rf1", "N", "p1", subjects=("M", "Q")), R("r", "p1")], "r", TAKEN),
    case("unstated: several subjects, this node among them, signed by a stranger: ignored", [RF("rf1", "z", "p1", subjects=(N, "M")), R("r", "p1")], "r", TAKEN),
    case("unstated: an admission of several subjects, this node among them, signed by the node: it waits",
         [AD("ad1", "N", ("p1",), subjects=("M", N)), R("r", "p1")], "r", WAITS("ad1")),
    case("unstated: 1.5, a sealed invitation that claims a person waits while a refusal that states no subject is held",
         [RF("rf1", "N", "p1", subjects=())], ("claim", "p1"), WAITS("rf1")),
    case("unstated: 1.5, a yes waits while a refusal that states no subject is held", [RF("rf1", "N", "p1", subjects=())], ("yes", "t1"), WAITS("rf1")),
    case("unstated: 1.5, the one a stranger signed changes nothing: the claim returns, the yes stands",
         [RF("rf1", "z", "p1", subjects=())], ("claim", "p1"), ("returns",)),
    case("unstated: 1.5, the yes, the same", [RF("rf1", "z", "p1", subjects=())], ("yes", "p1"), ("stands",)),
    case("unstated: a refusal about another node (a subject stated) never makes this node wait: the row is taken",
         [RF("rf1", "N", "p1", subjects=("M",)), R("r", "p1")], "r", TAKEN),
    case("unstated: a refusal about another node beside this node's own: the other's peer is taken", [REF, RF("rf2", "N", "p4", subjects=("M",)),
                                                                                                R("r", "p4", ("P4S",))], "r", TAKEN),
    case("unstated: the same, the node's own peer is still not taken", [REF, RF("rf2", "N", "p4", subjects=("M",)), R("r", "p1")], "r", NOT("rf1")),
    case("unstated: an admission about another node never makes this node wait", [AD("ad1", "N", ("p1",), subjects=("M",)), R("r", "p1")], "r", TAKEN),
    # ---- the flag `concluded` of the arriving row (1.7): read by line 2 alone
    case("flag: no refusal in force: a row that has not concluded is taken", [EVF_LACK], "evf", TAKEN, effects=[("flag", "evf", False)]),
    case("flag: a refusal in force, a row of someone never refused that has not concluded: taken", [REF, EVZ_LACK], "evz", TAKEN,
         effects=[("flag", "evz", False)]),
    case("flag: a refusal in force, the peer's roster row that has not concluded: line 3 takes it", [REF, ADD_LACK], "x1", TAKEN,
         effects=[("flag", "x1", False)]),
    case("flag: a refusal in force, the peer's node's owner-binding that only the peer stated has not concluded: line 4 takes it", [REF, BXH], "bXh",
         TAKEN, effects=[("flag", "bXh", False)]),
    case("flag: an eviction by the peer of a seat the node holds that has not concluded ends nothing: line 2 does not take it",
         [REF, EVH_LACK], "evh", NOT("rf1"), effects=[("flag", "evh", False)]),
    case("flag: the same eviction, concluded: line 2 takes it", [REF, EVH], "ev", TAKEN, effects=[("flag", "ev", True)]),
    case("flag: a peer's row that has not concluded, named by a held row of the node: line 5 takes it",
         [REF, EVH_LACK, R("h", "N", ("bN",), extra=("evh",))], "evh", TAKEN, effects=[("flag", "evh", False)]),
    # ---- 1.4 bytes
    case("bytes: one of two citing rows is taken: the bytes are taken",
         [REF, R("ra", "p1", commits=("d1",)), R("rb", "z", commits=("d1",))], ("bytes", "d1"), TAKEN),
    case("bytes: every citing row not taken: refused", [REF, R("ra", "p1", commits=("d1",)), R("rb", "p2", commits=("d1",))], ("bytes", "d1"),
         ("refused", "rf1")),
    case("bytes: one citing row not taken, one waiting: they wait",
         [REF, R("ra", "p1", commits=("d1",)), R("rb", "rk", commits=("d1",))], ("bytes", "d1"), WAITS("rb"), facts={"room_keys": {"rk": UNREAD}}),
    case("bytes: a taken row beside a waiting one: taken", [REF, R("ra", "z", commits=("d1",)), R("rb", "rk", commits=("d1",))],
         ("bytes", "d1"), TAKEN, facts={"room_keys": {"rk": UNREAD}}),
    case("bytes: no row that commits to them is held: they wait", [REF, R("ra", "p1", commits=("d2",))], ("bytes", "d1"), WAITS("d1")),
    case("bytes: no refusal, bytes cited by the peer's row: taken", [R("ra", "p1", commits=("d1",))], ("bytes", "d1"), TAKEN),
    # ---- 1.5 what rests on it
    case("1.5: a sealed invitation that claims the refused peer gets no room key", [REF], ("claim", "p1"), ("refuses", "rf1")),
    case("1.5: a sealed invitation that claims another person gets one", [REF], ("claim", "t1"), ("returns",)),
    case("1.5: a sealed invitation that claims nobody gets one", [REF], ("claim", None), ("returns",)),
    case("1.5: a sealed invitation whose claim cannot be read waits", [REF], ("claim", UNREAD), ("waits", "claim")),
    case("1.5: the refusal withdrawn: a room key is returned", [REF, WDR("w", "N", "rf1")], ("claim", "p1"), ("returns",)),
    case("1.5: a yes to the refused peer ends while the refusal stands", [REF], ("yes", "p1"), ("ended", "rf1")),
    case("1.5: a yes to another person stands", [REF], ("yes", "t1"), ("stands",)),
    case("1.5: the refusal withdrawn: the yes stands again", [REF, WDR("w", "N", "rf1")], ("yes", "p1"), ("stands",)),
    case("1.5: a yes ends under an admission's set too", [AD("ad1", "N", ("p1",))], ("yes", "p1"), ("ended", "ad1")),
]
CASES = [c for c in CASES if c is not None]


def answer(c, rows):
    S = conclude(rows)
    rid = c["rid"]
    if isinstance(rid, tuple):
        kind, x = rid
        if kind == "bytes":
            return RP.bytes_answer(S, N, x, c["facts"])
        if kind == "claim":
            return RP.returns_room_key(S, N, x)
        return RP.yes_stands(S, N, x)
    return RP.take(S, N, rid, c["facts"])


def orders(rows):
    out = [list(rows), list(rows)[::-1]]
    rnd = random.Random(len(rows) * 13 + 5)
    for _ in range(3):
        x = list(rows)
        rnd.shuffle(x)
        out.append(x)
    return out


def effect_problems(c):
    """The rows are real: what the seat model reads of them, over the rows seat.seat_rule concludes."""
    bad = []
    S = conclude(c["rows"], ST.seat_rule)
    for e in c["effects"]:
        if e[0] == "person":
            _, rid, k, want = e
            got = ST.person_in([q for q in S.Cs if q["id"] in S.anc[rid]], k)
        elif e[0] == "person_held":
            _, rid, k, want = e
            got = sorted(RP._held_persons(S, rid, k))
            want = [] if want is None else [want]
        elif e[0] == "persons_now":
            _, rid, k, want = e
            got = sorted(RP._seated_now(S, k))
        elif e[0] == "persons_held":
            _, rid, k, want = e
            got = sorted(RP._held_persons(S, rid, k))
        elif e[0] == "flag":
            _, rid, want = e
            got = bool(S.C.get(rid))
        elif e[0] == "known":
            _, k, want = e
            got = RP.knows(S, N, k, c["facts"])
        elif e[0] == "contact":
            import contact_end as _CE
            _, A, Cc, want = e
            got = _CE.contact(S, A, Cc)[0]
        elif e[0] == "keys":
            _, v, want = e
            got = sorted(ST.person_keys(S, v))
        elif e[0] == "live_owner":
            _, node, want = e
            got = ST.live_owner(S, node)
        elif e[0] == "owners_all":
            _, rid, node, want = e
            got = RP._owners_all(S, node)
        elif e[0] in ("owners", "owners_own"):
            _, rid, node, want = e
            got = RP._owners_at(S, node, rid, e[0] == "owners_own")
        else:
            _, rid, room, k, has = e
            m = ST.members_at_row(S, rid, room)
            got = (k in m) if not isinstance(m, tuple) else m
            want = has
        if got != want:
            bad.append("%s: seat reads %r of %r, the case needs %r" % (c["name"], got, e, want))
    return bad


def count_problems():
    """A refusal changes no count: persons, owners and rosters over the same rows with and without the refusals."""
    bad = []
    rows = BASE + [BX, REF, RF("rf2", "o1", "p4", ("bN",)), AD("ad1", "N", ("p1",)), R("r", "p1", ("f", "bX", "PS", "bN"), room="f", head=("f",))]
    without = [r for r in rows if r.get("family") not in (RP.REFUSAL, RP.ADMISSION)]

    def reads(rs):
        S = conclude(rs, ST.seat_rule)
        P = list(S.Cs)
        return (sorted((k, ST.person_in(P, k)) for k in ("p1", "p2", "p3", "o1", "o2", "z")), ST.live_owner(S, "N"), ST.live_owner(S, "X"),
                sorted(ST.members_at_row(S, "r", "f")), sorted(ST.live_roster(S, "f")))
    if reads(rows) != reads(without):
        bad.append("a refusal changed a count: %r then %r" % (reads(without), reads(rows)))
    return bad


# ---- property sweep over small worlds --------------------------------------------------------------------------------------
SIGNERS = ("p1", "p2", "p3", "X", "z", "rk", "o1", "N", "t1")
PASTS = ("PS", "pa2", "pa4", "OS", "oa2", "bN", "bX", "bX2", "TS", "ta", "prm", "rea", "wbx")
REFUSALS = [REF, RF("rf2", "N", "p4"), AD("ad1", "N", ("p1", "t1")), RF("rf3", "o1", "t1", ("bN",)), WDR("w", "N", "rf1")]
SWEEP_FACTS = {"room_keys": {"rk": "p1"}}
ENDS = ("unseat", "withdraw", "revoke")
FLAGS = []


def sweep_world(rnd):
    """A world: the persons, a second device of p1 on another roster (ta), a removal of p2 and maybe its re-adding, a node X with one or two
    owners and maybe the end of one binding, five rows of random signers naming random rows (and earlier rows), some in rooms."""
    rows = list(BASE) + [BX]
    if rnd.random() < 0.5:
        rows.append(BX2)
    if rnd.random() < 0.4:
        rows.append(TA)
    if rnd.random() < 0.5:
        rows.append(PRM())
        if rnd.random() < 0.5:
            rows.append(READD)
    if rnd.random() < 0.3:
        rows.append(WDR("wbx", "X", "bX", ("PS",)))
    held = {r["id"] for r in rows}
    test = []
    for i in range(5):
        sg = rnd.choice(SIGNERS)
        pool = [x for x in PASTS if x in held]
        names = set(rnd.sample(pool, rnd.randrange(0, min(5, len(pool)) + 1))) | {t["id"] for t in test if rnd.random() < 0.3}
        kw = {}
        if rnd.random() < 0.4:
            room = rnd.choice(("f", "g", "f0"))
            kw = {"room": room, "head": (room if room != "f0" or rnd.random() < 0.5 else "addp",)}
            names |= set(kw["head"])
        test.append(R("t%d" % i, sg, tuple(sorted(names)), **kw))
    rf = [x for x in REFUSALS if rnd.random() < 0.5]
    if any(x["id"] == "w" for x in rf) and not any(x["id"] == "rf1" for x in rf):
        rf.append(REF)
    return rows, test, rf


def answers_all(rows, test, rf, order=None, only=None):
    allr = rows + rf + test
    if order is not None:
        allr = order(allr)
    S = conclude(allr)
    memo = {}
    return {t["id"]: RP.take(S, N, t["id"], SWEEP_FACTS, memo) for t in test if only in (None, t["id"])}, S


def sweep(count=500):
    """(a) row order never matters; (b) neither dropping nor adding a reference to a row already held turns not taken or waits into taken,
    except (i) an added reference that brings an end (an eviction, a withdrawal, a revocation) into the row's own past and (ii) a dropped
    reference to an owner-binding, which is how the row came to name P's now-ended ownership (ruled: such a row is P's by its own past, one
    that names nothing is judged by the owner now); (c) adding a refusal never turns not taken or waits into taken; (d) with no refusal in
    force everything is taken."""
    bad, rnd = [], random.Random(11)
    FLAGS.clear()
    for n in range(count):
        rows, test, rf = sweep_world(rnd)
        base, S = answers_all(rows, test, rf)
        for o in range(1):
            sh = random.Random(n * 3 + o)
            if answers_all(rows, test, rf, lambda x: sh.sample(x, len(x)))[0] != base:
                bad.append("sweep %d: row order changed an answer" % n)
        if not RP.refusals(S, N) and any(v != TAKEN for v in base.values()):
            bad.append("sweep %d: no refusal in force and a row is not taken: %r" % (n, base))
        extra = RF("rfx", "N", rnd.choice(("p1", "p4", "t1")))
        more = answers_all(rows, test, rf + [extra])[0]
        for t in test:
            if base[t["id"]][0] != "taken" and more[t["id"]][0] == "taken":
                bad.append("sweep %d: adding a refusal turned %r of %s into Taken" % (n, base[t["id"]], t["id"]))
        held_ids = [r["id"] for r in rows + rf]
        for i, t in enumerate(test):
            if base[t["id"]][0] == "taken" or rnd.random() < 0.4:
                continue
            earlier = held_ids + [x["id"] for x in test[:i]]
            loose = [x for x in t["names"] if x not in t.get("head", ())]
            variants = []
            if loose:
                variants.append(("dropping", rnd.choice(loose), tuple(x for x in t["names"] if x != loose[-1] and x != "~")))
                variants[-1] = ("dropping", loose[-1], tuple(x for x in t["names"] if x != loose[-1]))
            for h in rnd.sample([x for x in earlier if x not in t["names"]], min(2, len([x for x in earlier if x not in t["names"]]))):
                variants.append(("adding", h, tuple(sorted(set(t["names"]) | {h}))))
            for kind, h, names in variants:
                new = [dict(x, names=names) if x is t else x for x in test]
                got, S2 = answers_all(rows, new, rf, only=t["id"])
                got = got[t["id"]]
                if got[0] != "taken":
                    continue
                old_anc = S.anc[t["id"]]
                new_anc = S2.anc[t["id"]]
                gained = new_anc - old_anc
                lost = old_anc - new_anc
                if kind == "adding" and any(S2.by[x]["kind"] in ENDS for x in gained if x in S2.by):
                    continue
                if kind == "dropping" and any(x in S.by and ST.is_binding(S.by[x]) for x in lost):
                    continue            # the one exempt shape: a reference that put P's now-ended ownership in the row's past (F2, ruled)
                bad.append("sweep %d: %s a reference to %s turned %r of %s into Taken [%s signed %s names %s; held %s; refusals %s; test %s]"
                           % (n, kind, h, base[t["id"]], t["id"], t["id"], t["signer"], t["names"], [r["id"] for r in rows], [r["id"] for r in rf],
                              [(x["id"], x["signer"], x["names"], x.get("room")) for x in test]))
    sweep.n = count
    return bad


def problems_of_cases(plain=False):
    """`plain`: the cases in their own order only (a planted break is looked for in the one reading)."""
    bad = []
    for c in CASES:
        got = answer(c, c["rows"])
        if got != c["want"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["want"]))
        if plain:
            continue
        for o in orders(c["rows"]):
            g2 = answer(c, o)
            if g2 != got:
                bad.append("%s: order: %r then %r" % (c["name"], got, g2))
        bad += effect_problems(c)
    return bad if plain else bad + count_problems() + sweep()


PLANTS = [
    ("refusal_signer_unread", "a refusal signed by a stranger is no refusal"),
    ("refusal_subject_unread", "a refusal about another node is no refusal of this one"),
    ("refusal_peer_unread", "a refusal that names two peers is no refusal (the body carries exactly one)"),
    ("owner_past_unread", "the owner's binding not in the refusal's own past: its signer is no owner there"),
    ("withdrawal_unread", "a refusal withdrawn by the node is lifted"),
    ("withdraw_any_signer", "a refusal withdrawn by a stranger stands"),
    ("owner_withdraw_unread", "a refusal the node signed, withdrawn by its owner, is lifted"),
    ("withdraw_lifts_all", "two refusals of one peer, one withdrawn: the other stands"),
    ("later_refusal_lifts", "two refusals of one peer, the second names the first: a second never lifts the first"),
    ("admission_unread", "an admission's refused_peers set is one refusal of each peer: the first"),
    ("admission_withdrawn_read", "an admission withdrawn: its refusals end with it"),
    ("admission_replaced_read", "an admission replaced by a later one: the later one's peer is refused"),
    ("signer_only", "the signer is a device of the peer's person"),
    ("device_whole", "a row concurrent with the removal of its device is the peer's"),
    ("person_one_only", "A: a device of the peer that is also seated on another person's roster is still the peer's"),
    ("wait_past_one_unread", "B: a node with two live owners, P and Q, whose row names only Q's binding: it waits"),
    ("readd_unread", "C: removed, added again, the row, then removed again by a removal beside it: the first removal is answered by the re-add in the row's past"),
    ("device_past_only", "1: a device of the peer whose row names neither the roster nor its seat is still the peer's"),
    ("node_whole_unread", "1: a node the peer owns whose row names no binding is still the peer's"),
    ("line_room_device_unread", "3: a device of a seated person posts in the room: taken"),
    ("line_wait_unread", "2: line 1 cannot be read, the head is not held: it waits for the head, never not taken"),
    ("wait_both_refused_unread", "5: a node with two live owners, both refused: not taken, not a wait"),
    ("admission_slot_unread", "4: an admission by the node and a concurrent one by its owner: the owner settles (the node's peer is lifted)"),
    ("withdraw_revived", "8: a withdrawal of a withdrawal lifts nothing: the refusal stays withdrawn"),
    ("device_person_unread", "the signer is a device of the peer's person"),
    ("node_owner_unread", "a node the peer's person owns"),
    ("carrier_read", "who carried the row is never read: a stranger's row carried by the peer"),
    ("room_key_any", "a room key with no binding is nobody's: its rows are taken"),
    ("room_key_fact_unread", "a room key the host binds to the peer is the peer's"),
    ("room_key_unread_taken", "a room key the host holds a binding for and cannot read waits"),
    ("wait_unread", "a node with two live cosigned owner-bindings, one naming the peer: its row waits"),
    ("wait_over_line", "the same node, a row of a room both are in: the room line takes it, no wait"),
    ("one_sided_waits", "a node with one cosigned owner-binding and one that only the peer stated: no wait"),
    ("line_room_unread", "1: a row of a room both are in"),
    ("line_room_signer_only", "1: a row of a room the node's person is not in is not taken"),
    ("line_room_head_unread", "1: the signer not seated at the head the row names: not taken"),
    ("line_room_person_unread", "1: a row of a room both are in"),
    ("line_ends_unread", "2: a withdrawal by the peer of a row the node holds"),
    ("line_keyrec_unread", "3: a key record of the peer's device"),
    ("line_roster_unread", "3: a roster row of the peer's own roster"),
    ("line_binding_unread", "4: an owner-binding of the peer's node, no request"),
    ("line_names_unread", "5: a row the node holds names the peer's row"),
    ("room_owner_unread", "owners: the peer's node known by a room binding alone, the room key the host gives to the peer: the peer's"),
    ("room_owner_first_class", "owners: one room where two voices own the peer's node waits, another where the peer's room key alone owns it says yes: the peer's, whichever room sorts first"),
    ("room_owner_any_key", "owners: the same, the host gives the room key to nobody: its rows are taken"),
    ("seat:owner_classes_together", "owners: the node bound by its person and by a room key: the owner's refusal is in force"),
    ("seat:rebind_across_classes", "owners: the person's binding arriving last (it names the room binding): the same"),
    ("seat:owner_room_other_rooms", "owners: the peer's node bound in two rooms, one room key the peer's: the one owner of that class"),
    ("knows_any_signer", "5: a row a stranger's held row names: not taken (a stranger names nothing in)"),
    ("knows_person_unread", "5: known, a voice key the host binds to the node's person names it in: taken"),
    ("knows_trust_unread", "5: known, a key in the host's trust set names it in: taken"),
    ("knows_contact_unread", "5: known, a device of a live contact of the node's person names it in: taken"),
    ("knows_room_unread", "5: known, a key seated now in a room the node's person is in names it in: taken"),
    ("knows_room_left_read", "5: a member who left the shared room no longer counts: not taken"),
    ("request_by_names", "5: a request a held row names is still not taken"),
    ("request_by_binding", "4: an owner-binding addressed to the node, a contact request: not taken"),
    ("request_room_unheld", "request: the room's founding row is not held: the invitation waits on it, never taken by line 5"),
    ("request_room_unread", "request: a proposal into a public room naming a key no roster seats is no request"),
    ("request_unread", "4: a contact request to a device of the node's owner: not taken"),
    ("voice_fact_unread", "request: an invitation to a private room naming a room key of the person's voice (rows + the binding fact): not taken"),
    ("voice_rows_unread", "request: the same invitation, named by a held row, is still not taken"),
    ("voice_set_first_only", "voices: two voices, named by a held row, a key of the first: still not taken"),
    ("request_wait_unread", "request: no voice of the node's person is bound for the private room: the invitation waits on it"),
    ("other_voice_request", "request: a key of another voice, held, is not the person's: no request, named by a held row, taken"),
    ("unknown_key_request", "request: a key no held roster seats, a voice bound: the invitation waits on that key"),
    ("self_key_request", "request: a key of another person's self roster is no request: named by a held row, taken"),
    ("bytes_any", "bytes: one of two citing rows is taken: the bytes are taken"),
    ("bytes_none_refused", "bytes: no row that commits to them is held: they wait"),
    ("room_key_returned_unread", "1.5: a sealed invitation that claims the refused peer gets no room key"),
    ("yes_unread", "1.5: a yes to the refused peer ends while the refusal stands"),
    ("subject_unset_unread", "unstated: a refusal that states no subject: a row of the peer waits on it (it may be about this node)"),
    ("unstated_any_signer", "unstated: a refusal that states no subject, signed by a stranger, is ignored whatever it leaves out"),
    ("unstated_multi_unread", "unstated: several subjects, this node among them (on the wire there is one), signed by the node: it waits"),
    ("claim_unstated_unread", "unstated: 1.5, a sealed invitation that claims a person waits while a refusal that states no subject is held"),
    ("yes_unstated_unread", "unstated: 1.5, a yes waits while a refusal that states no subject is held"),
    ("unconcluded_waits", "flag: no refusal in force: a row that has not concluded is taken"),
    ("line_ends_flag_unread", "flag: an eviction by the peer of a seat the node holds that has not concluded ends nothing: line 2 does not take it"),
]


def misses(plant=None):
    RP.MUT.clear()
    if plant:
        (ST.MUT if plant.startswith("seat:") else RP.MUT).add(plant.replace("seat:", ""))      # "seat:<name>": a planted break of seat.py's owner reading
    try:
        return problems_of_cases(plain=True)
    finally:
        RP.MUT.clear()
        ST.MUT.discard(plant.replace("seat:", "") if plant else "")


def row_orders(ids):
    """The orders the crate's tests replay a case in: as written, reversed, rotated, and two shuffles (the ids, after the seat model's own rows
    are added to the case's)."""
    rnd = random.Random(len(ids) * 13 + 5)
    out = [list(ids), list(ids)[::-1], list(ids[2:]) + list(ids[:2])]
    for _ in range(2):
        x = list(ids)
        rnd.shuffle(x)
        out.append(x)
    return out


def flat(w):
    return [w[0]] + [x for p in w[1:] for x in (p if isinstance(p, tuple) else (p,))]


def fixture(with_refs):
    cases = []
    for c in CASES:
        refs = {}
        rid = c["rid"]
        # a key grant row says whether its owner is a row (the crate's adapter reads it); here an owner is a key
        marked = [dict(r, kg=dict(r["kg"], owner_row=False)) if "kg" in r else r for r in c["rows"]]
        # a person's founding record states `user`: the model reads a scenario without it as if it did (seat.present), the crate does not
        marked = [dict(r, identity=tuple(r.get("identity") or ()) + ("user",)) if ST.founds_itself(r) and r.get("scope") == "self"
                  and "user" not in (r.get("identity") or ()) else r for r in marked]
        wrows = with_refs(marked, refs)
        cases.append({"name": c["name"], "rows": wrows, "refs": refs, "orders": row_orders([r["id"] for r in wrows]), "node": N,
                      "ask": list(rid) if isinstance(rid, tuple) else ["take", rid],
                      "room_keys": [[k, v] for k, v in (c["facts"].get("room_keys") or {}).items()],
                      "voices": [[k, v if isinstance(v, str) else sorted(v)] for k, v in (c["facts"].get("voices") or {}).items()], "want": flat(c["want"])})
    return {"source": "models/causal_kernel/check_refused_peer.py", "cases": cases}


def main():
    problems = problems_of_cases()
    caught = 0
    plants = PLANTS
    for mut, case_ in plants:
        h = misses(mut)
        killed = any(p.startswith(case_) or case_ in p for p in h)
        caught += killed
        print("  plant %-26s %s" % (mut, "caught by %d" % len(h) if killed else "NOT CAUGHT by %r" % case_))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case_))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases (each in 5 row orders, %d with their seat reads asserted), no-count check, %d sweep worlds, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), sum(1 for c in CASES if c["effects"]), getattr(sweep, "n", 0), caught, len(plants)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
