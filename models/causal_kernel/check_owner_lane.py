#!/usr/bin/env python3
"""
check_owner_lane.py: the owner binding row, an owner's conferral of a scope, the members at a row's own head, a seat
under an authored conferral, live holders, and a key record's life (kernel 0.6, lane A; persist items 5, 6, 7, P12(e),
P14).

    O1  live_binding: the live owner of a node and EVERY binding row that seats it (CC 2.4.1.1, CC 3.4.7.3: several rows
        of one owner are one owner, none picked; two owners are none).
    O2  owner_confers: the live owner's `self:delegates_to` bearing the scope, with the delegate's own acceptance (CC
        2.6.1.9); the scope matches exactly ; an owner's delegation to itself confers nothing (Q7).
    O3  members_at_row: the roster at the row's own head: members, agents, and in an infrastructure community nodes.
    O4  a conferral naming no `under` stands on any live standing of its signer that authorises it (CC 2.4.1.1
        "Another standing", ruled Q21; CONFERRAL_END E7).
    O5  live_holders: Seats.holders less the keys that revoked themselves.
    O9  owner_at_rows, one_owner: the owner read in each trace's own causal past (T1; CC 2.4.1.1 rule 5; CC 3.1.8.1); only
        the person-registration gate is read from the whole set beside the cut (T1 clarification, 2026-12-04).
    O6  a key record's life: record_in_force, revocation_in_force, greatest_end (CC 2.4.1.1 "A key's own end").

Every case is read over rows concluded by the accept-all rule (the seats read what the rows say; the door is not under
test). Each rule has a planted break, which must change a case's answer.

    python3 -I check_owner_lane.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)


REV = [False]    # the rows presented in reverse arrival order (every answer must be the same in both orders)


def conclude(rows):
    rows = list(rows)
    return CK.concluded(CK.kept(rows[::-1] if REV[0] else rows), lambda r, P, past: True)


def bind(i, node, owner, **kw):
    return ST.offer(i, node, owner, "owner", node, "self", (), cosigners=(owner,), **kw)


def deleg(i, owner, to, scope, accepted=True, **kw):
    """The owner's `self:delegates_to` bearing `scope` to `to`: an offer of `scope` over the owner's key, the
    delegate's cosignature its own statement (CC 2.6.1.9)."""
    return ST.offer(i, owner, to, scope, owner, "self", (), cosigners=(to,) if accepted else (), **kw)


def rec_(i, k, names=()):
    return ST.offer(i, k, k, "registered", k, "self", tuple(names))


def rv_(i, k, names):
    return ST.unseat(i, k, k, "registered", k, "self", tuple(names))


NB = bind("nb1", "n1", "o1")
# O1: (name, rows, node, t, expect): expect None | ("o1", "nb1") | ["several", ids]
OB = [
    ("one binding row", [NB], "n1", None, {"owner": "o1", "bindings": ["nb1"]}),
    ("a binding re-signed twice for one owner: one owner, both rows, no pick", [bind("nb1a", "n1", "o1"),
                                                                              bind("nb1b", "n1", "o1")],
     "n1", None, {"owner": "o1", "bindings": ["nb1a", "nb1b"]}),
    ("a re-binding to another owner is the one row", [NB, ST.offer("nrb", "n1", "o2", "owner", "n1", "self", ("nb1",),
                                                                  cosigners=("o2",))], "n1", None,
     {"owner": "o2", "bindings": ["nrb"]}),
    ("two owners are none", [bind("a", "n1", "o1"), bind("b", "n1", "o2")], "n1", None, None),
    ("a withdrawn binding is none", [NB, ST.withdraw("w", "o1", "nb1", ("nb1",))], "n1", None, None),
    ("a node with no binding", [NB], "n9", None, None),
    ("a node that revoked itself is none", [NB, rec_("nrec", "n1", ("nb1",)), rv_("nrv", "n1", ("nrec",))], "n1", None, None),
    ("the binding row at an instant inside its term", [bind("nbt", "n1", "o1", asserted_at=5, expires_at=10)], "n1", 7,
     {"owner": "o1", "bindings": ["nbt"]}),
    ("and at its end: none", [bind("nbt", "n1", "o1", asserted_at=5, expires_at=10)], "n1", 10, None),
    # F4: a key-lane revocation takes effect at its revoked_after; the owner and node readings read the one bound
    ("a node's key-lane revocation after the instant: still live at it", [NB, KE.revoke("nv", "n1", 12)], "n1", 7,
     {"owner": "o1", "bindings": ["nb1"]}),
    ("and at its revoked_after: none", [NB, KE.revoke("nv", "n1", 12)], "n1", 12, None),
    ("and with no instant: none", [NB, KE.revoke("nv", "n1", 12)], "n1", None, None),
    ("the owner's key-lane revocation after the instant: the owner still owns at it", [NB, KE.revoke("ov", "o1", 12)], "n1", 7,
     {"owner": "o1", "bindings": ["nb1"]}),
    ("and at its revoked_after: none", [NB, KE.revoke("ov", "o1", 12)], "n1", 12, None),
    ("a seat-lane revocation states no bound: none at any instant", [NB, rec_("nrec", "n1", ("nb1",)),
                                                                 rv_("nrv", "n1", ("nrec",))], "n1", 7, None),
]
# O10: the OWNER's revocation of the node key (CC 2.4.1.1 "Who may revoke a key", ruled 2026-12-13; #114). It names the
# binding it ends in its head, is signed by a live key of the owner's person (read in its own past), ends that binding only,
# leaves the node key live (its `revoked_after` is ignored), and a stranger's concludes nothing here. Kept apart from O1
# (not written to the fixture): (name, rows, node, t, expect live_binding, expect node key revoked at t)
def orv(i, signer, head=("nb1",), ra=None, names=("nb1",)):
    return CK.row(i, "revoke", signer, names, key="n1", ra=ra, head=tuple(head))


PER = ST.offer("per", "o1", ("o1",), "self", "@", "self")           # the owner's person: self roster founded by o1
PERB = ST.offer("perb", "o1", "o1b", "self", "per", "group", ("per",), head=("per",), policy="self_roster_add", counted="self",
                cosigners=("o1b",))                                  # its key o1b, added by the roster's own count
PERC = ST.offer("perc", "o1", "o1c", "self", "per", "group", ("perb",), head=("perb",), policy="self_roster_add", counted="self",
                cosigners=("o1b", "o1c"))                             # its key o1c, added by the count of o1 and o1b
EVB = ST.unseat("evb", "o1", "o1b", "self", "per", "group", ("perc",), head=("perc",), policy="self_roster_evict",
                counted="self", cosigners=("o1c",))                   # o1b evicted by the count of o1 and o1c


def authored(i, node, kid, author, names=(), cos=None, **kw):
    """An owner-binding whose owner statement is `kid`'s and whose payload `author` is `author` (None: states none)."""
    return ST.offer(i, node, kid, "owner", node, "self", tuple(names), cosigners=(kid,) if cos is None else tuple(cos),
                    author=author, **kw)


# O11: the owner of a binding is its payload `author` (CC 2.6.1.3: "An authored family's payload carries `author`, the `iss`
# of the one who authors the row"; CC 2.6.1.7: "A statement's key MUST be a key of its `iss`"). It seats only where its owner
# statement is the author's key or a key of the author's person read in the binding's own past; otherwise it concludes
# nothing. The only voices of a binding are the node key, the owner (the author, or a key of its person) and, where an
# affiliation cosigns, that count's voices: any other presented cosigner is no voice of it, and its withdrawal ends nothing.
NBX = authored("nbx", "n1", "o1", "o1", cos=("o1", "x"))                  # a stray cosigner x beside the owner
OB += [
    ("O11: the statement is the author's key: the owner is the author", [authored("nba", "n1", "o1", "o1")], "n1", None,
     {"owner": "o1", "bindings": ["nba"]}),
    ("O11: the statement is a later key of the author's person: the owner is the author",
     [PER, PERB, authored("nbk", "n1", "o1b", "o1", ("perb",))], "n1", None, {"owner": "o1", "bindings": ["nbk"]}),
    ("O11: the statement is another person's key: the binding concludes nothing",
     [PER, PERB, authored("nbz", "n1", "z", "o1", ("perb",))], "n1", None, None),
    ("O11: a key of the author's person that is not so in the binding's own past: it seats, the link read from everything held (R3)",
     [PER, PERB, authored("nbc", "n1", "o1b", "o1")], "n1", None, {"owner": "o1", "bindings": ["nbc"]}),
    ("O11: no author: the binding concludes nothing", [authored("nbn", "n1", "o1", None)], "n1", None, None),
    ("O11: a binding naming a stray cosigner, and that cosigner's withdrawal of it: the binding stands",
     [NBX, ST.withdraw("w", "x", "nbx", ("nbx",))], "n1", None, {"owner": "o1", "bindings": ["nbx"]}),
    ("O11: the same withdrawal signed by the author: it ends", [NBX, ST.withdraw("w", "o1", "nbx", ("nbx",))], "n1", None,
     None),
    ("O11: the same withdrawal signed by the author's later key: it ends",
     [PER, PERB, authored("nb1", "n1", "o1", "o1", ("perb",)), ST.withdraw("w", "o1b", "nb1", ("nb1", "perb"))], "n1", None,
     None),
    ("O11: the same withdrawal signed by the node key: it ends", [NBX, ST.withdraw("w", "n1", "nbx", ("nbx",))], "n1", None,
     None),
    ("O11: the same withdrawal signed by a stranger to it: the binding stands",
     [authored("nb1", "n1", "o1", "o1"), ST.withdraw("w", "z", "nb1", ("nb1",))], "n1", None,
     {"owner": "o1", "bindings": ["nb1"]}),
]
# O13: a binding concludes only where the party its statement's key speaks for, read in the binding's own past, is the one
# its `author` names (CC 2.6.1.3, CC 3.2, CC 4.4.3); a key that is its own author is asked the same.
def reg13(i, k, names=()):
    return ST.offer(i, k, k, "registered", k, "self", tuple(names), identity=("user",))
RGX13 = reg13("rgx", "o1")                                   # X's own user registration
RGK13 = reg13("rgk", "o1b", ("perb",))                       # the later key's own user record, after it is seated under X
RGL13 = reg13("rgl", "o1b")                                  # the later key's user record, its past holding no seating
PERK13 = ST.offer("perk", "o1b", ("o1b",), "self", "@", "self", identity=("user",))   # its own user record as a self roster founding
PERKS13 = ST.offer("perks", "o1b", ("o1b",), "self", "@", "self", ("perb",), identity=("user",))   # the same, the seating in its past
OB += [
    ("O13: the statement is the author and its own party in the binding's past: the owner is the author",
     [reg13("rg", "o1"), authored("nb1", "n1", "o1", "o1", ("rg",))], "n1", None, {"owner": "o1", "bindings": ["nb1"]}),
    ("O13: the statement is a later key of the author's person seating in the binding's past: the owner is the author",
     [PER, PERB, RGX13, authored("nbx", "n1", "o1b", "o1", ("perb",))], "n1", None, {"owner": "o1", "bindings": ["nbx"]}),
    ("O13: the statement is a later key of person X, its author, seating in the binding's past: the party is X, not the author",
     [PER, PERB, RGX13, RGK13, authored("nbk", "n2", "o1b", "o1b", ("perb", "rgk"))], "n2", None, None),
    ("O13: the same where that key's own user record is a self roster founding whose own past holds no seating: it founds, "
     "the key is then of two persons and speaks for no one, no owner",
     [PER, PERB, RGX13, PERK13, authored("nbk", "n2", "o1b", "o1b", ("perb", "perk"))], "n2", None, None),
    ("O13: the same founding with the seating in its own past: it founds nothing, the key speaks for X, no owner",
     [PER, PERB, RGX13, PERKS13, authored("nbk", "n2", "o1b", "o1b", ("perb", "perks"))], "n2", None, None),
    ("O13: the same key as its author, the seating not read at the binding's own past: its own party, the owner is the key",
     [PER, PERB, RGL13, authored("nbl", "n2", "o1b", "o1b", ("rgl",))], "n2", None, {"owner": "o1b", "bindings": ["nbl"]}),
    ("O13: one node bound by X and by X's later key as itself: the owner is X, the one binding",
     [PER, PERB, RGX13, RGK13, authored("b1", "n1", "o1", "o1", ("rgx",)),
      authored("b2", "n1", "o1b", "o1b", ("perb", "rgk"))], "n1", None, {"owner": "o1", "bindings": ["b1"]}),
]
OR = [
    ("the owner's revocation naming the binding: no owner, the node key still live", [NB, orv("rv", "o1")], "n1", None,
     None, False),
    ("signed by another live key of the owner's person: no owner", [PER, PERB, NB, orv("rv", "o1b", names=("nb1", "perb"))], "n1", None, None, False),
    ("a stranger's revocation naming the binding ends nothing here", [NB, orv("rv", "z")], "n1", None,
     {"owner": "o1", "bindings": ["nb1"]}, False),
    ("a revocation naming no head: still the owner", [NB, orv("rv", "o1", head=())], "n1", None,
     {"owner": "o1", "bindings": ["nb1"]}, False),
    ("a revocation naming another row: still the owner", [NB, CK.row("nx", "note", "o1", ()), orv("rv", "o1", head=("nx",))],
     "n1", None, {"owner": "o1", "bindings": ["nb1"]}, False),
    ("a new first binding with the revocation in its past: the new owner", [NB, orv("rv", "o1"),
     ST.offer("nb2", "n1", "o2", "owner", "n1", "self", ("rv",), cosigners=("o2",))], "n1", None,
     {"owner": "o2", "bindings": ["nb2"]}, False),
    ("a concurrent first binding: the revocation ends the old one only, the new owner stands", [NB, orv("rv", "o1"),
     bind("nb3", "n1", "o2")], "n1", None, {"owner": "o2", "bindings": ["nb3"]}, False),
    ("it ends the binding it names only: the owner's other binding stands", [NB, bind("nb1b", "n1", "o1"), orv("rv", "o1")],
     "n1", None, {"owner": "o1", "bindings": ["nb1b"]}, False),
    ("a revoked_after on it is ignored: no owner, the node live at every instant", [NB, orv("rv", "o1", ra=12)], "n1", 7,
     None, False),
    ("and at its revoked_after", [NB, orv("rv", "o1", ra=12)], "n1", 12, None, False),
    ("and with no instant", [NB, orv("rv", "o1", ra=12)], "n1", None, None, False),
]
# O2: (name, rows, node, caller, scope, t, expect)
D1 = deleg("d1", "o1", "x", "secrets:reader")
OC = [
    ("the delegate holding the exact scope", [NB, D1], "n1", "x", "secrets:reader", None, {"owner": "o1", "offers": ["d1"]}),
    ("a held secrets covers a wanted secrets:reader (TEXT, CC 4.5.5)", [NB, deleg("d1", "o1", "x", "secrets")], "n1", "x",
     "secrets:reader", None, {"owner": "o1", "offers": ["d1"]}),
    ("a held secrets does not cover a wanted secretsx (the colon boundary)", [NB, deleg("d1", "o1", "x", "secrets")], "n1",
     "x", "secretsx", None, None),
    ("two delegations covering the wanted scope: both named, none picked", [NB, deleg("d1", "o1", "x", "secrets"),
                                                                           deleg("d4", "o1", "x", "secrets:reader")],
     "n1", "x", "secrets:reader", None, {"owner": "o1", "offers": ["d1", "d4"]}),
    ("a held secrets is the wanted secrets", [NB, deleg("d1", "o1", "x", "secrets")], "n1", "x", "secrets", None,
     {"owner": "o1", "offers": ["d1"]}),
    ("a held secrets:reader does not cover the wanted secrets (directional)", [NB, D1], "n1", "x", "secrets", None, None),
    ("an owner's delegation to its own key confers nothing (Q7)", [NB, deleg("d2", "o1", "o1", "secrets")], "n1", "o1",
     "secrets", None, None),
    ("a delegation the delegate has not stated (no acceptance) seats nothing", [NB, deleg("d1", "o1", "x", "secrets:reader",
                                                                                           accepted=False)],
     "n1", "x", "secrets:reader", None, None),
    ("another caller", [NB, D1], "n1", "y", "secrets:reader", None, None),
    ("a node whose owner is not the delegator", [NB, deleg("d3", "o2", "x", "secrets:reader")], "n1", "x",
     "secrets:reader", None, None),
    ("two bindings of the one owner: it still confers", [bind("nb1a", "n1", "o1"), bind("nb1b", "n1", "o1"), D1], "n1",
     "x", "secrets:reader", None, {"owner": "o1", "offers": ["d1"]}),
    ("two owners: none confers", [bind("nb1a", "n1", "o1"), bind("nb1b", "n1", "o2"), D1], "n1", "x", "secrets:reader",
     None, None),
    ("a delegation inside its term", [NB, deleg("d1", "o1", "x", "secrets", asserted_at=5, expires_at=10)], "n1", "x",
     "secrets", 7, {"owner": "o1", "offers": ["d1"]}),
    ("and at its end", [NB, deleg("d1", "o1", "x", "secrets", asserted_at=5, expires_at=10)], "n1", "x", "secrets", 10,
     None),
    ("and before it", [NB, deleg("d1", "o1", "x", "secrets", asserted_at=5, expires_at=10)], "n1", "x", "secrets", 3,
     None),
]
# O3: (name, rows, row, room, expect): expect a sorted list of keys, or ["wait", id]
F = ST.found("f", "a", ["a", "b"], cosigners=("b",))
ADD = ST.offer("add", "a", "c", "member", "f", "group", ("f",), head=("f",), cosigners=("c", "a", "b"))
N3 = CK.row("n3", "note", "a", ("f",), head=("f",))
N4 = CK.row("n4", "note", "a", ("f", "add"), head=("add",))
ADDAG = ST.offer("addag", "a", "g", "agent", "f", "group", ("f",), head=("f",), cosigners=("g", "a", "b"))
ADDN = ST.offer("addn", "a", "nn", "node", "f", "group", ("f",), head=("f",), cosigners=("nn", "a", "b"))
INF = ST.offer("i", "a", ("a",), "founder", "@", "self", cohort_subkind="infrastructure")
ADDIN = ST.offer("addin", "a", "nn", "node", "i", "group", ("i",), head=("i",), cosigners=("nn", "a"))
MA = [
    ("an agent seat is on the roster (TEXT, CC 4.5.13)", [F, ADDAG, CK.row("n6", "note", "a", ("f", "addag"), head=("addag",))],
     "n6", "f", ["a", "b", "g"]),
    ("a node seat in a community is not", [F, ADDN, CK.row("n6", "note", "a", ("f", "addn"), head=("addn",))], "n6", "f",
     ["a", "b"]),
    ("a node seat in an infrastructure community is (CC 4.4.3.19, as shipped)",
     [INF, ADDIN, CK.row("n7", "note", "a", ("i", "addin"), head=("addin",))], "n7", "i", ["a", "nn"]),
    ("a row naming the founding head: its members", [F, ADD, N3], "n3", "f", ["a", "b"]),
    ("a row naming the change as its head: the member it seats too", [F, ADD, N4], "n4", "f", ["a", "b", "c"]),
    ("a row naming a head that is not held waits on it", [F, CK.row("n5", "note", "a", ("f",), head=("zz",))], "n5", "f",
     ["wait", "zz"]),
    ("a row not held waits on it", [F], "nx", "f", ["wait", "nx"]),
    # F7: the roster less the keys that revoked themselves in the row's own past
    ("a member revoked in the row's past is off its roster", [F, ADD, rec_("crec", "c"), rv_("crv", "c", ("crec", "add")),
                                                              CK.row("n8", "note", "a", ("f", "add", "crv"), head=("add",))],
     "n8", "f", ["a", "b"]),
    ("one revoked elsewhere, not in its past, is still on it", [F, ADD, rec_("crec", "c"), rv_("crv", "c", ("crec",)), N4],
     "n4", "f", ["a", "b", "c"]),
]
# O4: (name, rows, scope, obj, expect holders)
AU = ST.offer("au", "o1", "x", "operator", "n1", "seat", (), cosigners=("x",))
AUZ = ST.offer("auz", "z", "x", "operator", "n1", "seat", (), cosigners=("x",))
AU4 = [
    ("a conferral naming no under stands on its signer's live standing", [NB, AU], "operator", "n1", ["x"]),
    ("the signer holding no standing that authorises it confers nothing", [NB, AUZ], "operator", "n1", []),
    ("two standings of the signer both authorise it: it stands (not refused)", [bind("nb1a", "n1", "o1"),
                                                                              bind("nb1b", "n1", "o1"), AU],
     "operator", "n1", ["x"]),
    ("one standing's end leaves it standing on the other",
     [bind("nb1a", "n1", "o1"), bind("nb1b", "n1", "o1"), AU, ST.withdraw("w", "o1", "nb1a", ("nb1a",))],
     "operator", "n1", ["x"]),
    ("the end of the only standing ends it", [NB, AU, ST.withdraw("w", "o1", "nb1", ("nb1",))], "operator", "n1", []),
]
# O5: (name, rows, scope, obj, live holders)
LH = [
    ("a holder that revoked itself is no live holder", [F, rec_("brec", "b"), rv_("brv", "b", ("brec", "f"))], "member", "f",
     ["a"]),
    ("no revocation: every holder", [F], "member", "f", ["a", "b"]),
]
# O7: live_roster: (name, rows, room, live roster)
LR = [
    ("no revocation: the whole roster, members and agents", [F, ADDAG], "f", ["a", "b", "g"]),
    ("a member that revoked itself is off the roster", [F, rec_("brec", "b"), rv_("brv", "b", ("brec", "f"))], "f", ["a"]),
    ("an agent that revoked itself is off it", [F, ADDAG, rec_("grec", "g"), rv_("grv", "g", ("grec", "addag"))], "f",
     ["a", "b"]),
    ("a key-lane revocation takes a member off it", [F, KE.revoke("bv", "b", 5)], "f", ["a"]),
    ("a node in an infrastructure community is on it", [INF, ADDIN], "i", ["a", "nn"]),
]
# O8: a root-qualified query: (name, rows, scope, obj, root, holders). A seat under an authored conferral stands on
# every standing that authorises it, so a query rooted at any of them sees it (F3, Q21)
NB2 = ST.offer("nb1c", "n9", "o1", "owner", "n1", "self", (), cosigners=("o1",))
AR = [
    ("a seat on two standings is seen from either root", [NB, NB2, AU], "operator", "n1", "n1", ["x"]),
    ("and from the other", [NB, NB2, AU], "operator", "n1", "n9", ["x"]),
    ("from a root it does not stand on: none", [NB, NB2, AU], "operator", "n1", "zz", []),
    ("one standing ended: only the other's root sees it", [NB, NB2, AU, ST.withdraw("w", "o1", "nb1", ("nb1",))],
     "operator", "n1", "n1", []),
    ("and the other's root still does", [NB, NB2, AU, ST.withdraw("w", "o1", "nb1", ("nb1",))], "operator", "n1", "n9", ["x"]),
]
# O9: the owner at a row's own causal past (Constitution T1; CC 2.4.1.1 rule 5; CC 3.1.8.1). Agent K; W1 binds it (b1);
# trace t1 names b1 as its head; W1 withdraws (w1); t2 names the withdrawal and no head (no live binding, so none to
# name); W2 binds K (b2, W2's own cosignature its acceptance) with the withdrawal in its past; t3 and t3b name b2.
# The binding names NO row, as on the wire (WIRE_MAP 4): the owners' person registrations (RG1, RG2: the key's own
# `registered` offer typed `user`) are rows of the set, in no trace's past; the owner reading's person gate reads them from
# the whole set a reader holds, beside the row's cut (T1 clarification, 2026-12-04). These cases state their own rows, so
# they are read with the presentation (seat.present) off, which would name the registration from the binding.
W1B = bind("b1", "K", "W1")
W1W = ST.withdraw("w1", "W1", "b1", ("b1",))
W2B = ST.offer("b2", "K", "W2", "owner", "K", "self", ("w1",), cosigners=("W2",))
def trace(i, names, head): return CK.row(i, "trace:complete", "K", names, head=head)
T1, T2, T3, T3B = trace("t1", ("b1",), ("b1",)), trace("t2", ("w1",), ()), trace("t3", ("b2",), ("b2",)), trace("t3b", ("b2",), ("b2",))
RG1 = ST.offer("rg1", "W1", "W1", "registered", "W1", "self", identity=("user",))
RG2 = ST.offer("rg2", "W2", "W2", "registered", "W2", "self", identity=("user",))
CHG = [W1B, T1, W1W, T2, W2B, T3, T3B, RG1, RG2]
# the gate (O9.reg_a): the same rows with and without the registration; (O9.reg_end): an end read only in the row's past
TW = trace("t4", ("b1", "v1"), ("b1",))        # names the owner's revocation: in its past
REV1 = KE.revoke("v1", "W1", 12)
B1, B2 = {"owner": "W1", "bindings": ["b1"]}, {"owner": "W2", "bindings": ["b2"]}
# (name, rows, at_rows, expect per row)
OW = [
    ("each trace reads the owner its own past names", CHG, ["t1", "t2", "t3"], [B1, None, B2]),
    ("a row not held reads none", CHG, ["t1", "zz"], [B1, None]),
    ("the binding row itself reads its own binding", CHG, ["b1", "w1", "b2"], [B1, None, B2]),
    # O9.reg_a: the registration is read from the whole set a reader holds, beside each row's cut
    ("reg_a: the reader holds the registration: the trace reads the owner", [W1B, T1, RG1], ["t1"], [B1]),
    ("reg_a: the reader without it: none", [W1B, T1], ["t1"], [None]),
    ("reg_a: the same reader with it added reads the same owner", [W1B, T1, RG1], ["t1", "b1"], [B1, B1]),
    # O9.reg_end: an end is read only in the row's own past
    ("reg_end: the owner's revocation concluded in the set, not in the trace's past: still the owner",
     [W1B, T1, RG1, REV1], ["t1"], [B1]),
    ("reg_end: the same revocation in the trace's past: none", [W1B, TW, RG1, REV1], ["t4"], [None]),
    ("reg_end: held registration, the binding withdrawn in the set but not in the past: still the owner",
     [W1B, T1, RG1, W1W], ["t1"], [B1]),
]
# (name, rows, ids, expect): ("ok", o) | ("no_rows",) | ("no_owner", id) | ("two", a, b)
OO = [
    ("one trace under W1", CHG, ["t1"], ("ok", "W1")),
    ("a trace before and one after the change: two owners", CHG, ["t1", "t3"], ("two", "W1", "W2")),
    ("in the other order", CHG, ["t3", "t1"], ("two", "W2", "W1")),
    ("a trace reading no owner", CHG, ["t2"], ("no_owner", "t2")),
    ("no traces", CHG, [], ("no_rows",)),
    ("two traces under W2", CHG, ["t3", "t3b"], ("ok", "W2")),
    ("a row with no owner is named before the split", CHG, ["t1", "t3", "t2"], ("no_owner", "t2")),
    ("reg_a: a reader holding the registration: the trace names the owner", [W1B, T1, RG1], ["t1"], ("ok", "W1")),
    ("reg_a: a reader without it: no owner", [W1B, T1], ["t1"], ("no_owner", "t1")),
    ("reg_a: that reader with the registration added: the same owner as the first", [W1B, T1, RG1], ["t1", "b1"],
     ("ok", "W1")),
    ("reg_end: the revocation held but in no trace's past: one owner", [W1B, T1, trace("u1", ("b1",), ("b1",)), RG1, REV1],
     ["t1", "u1"], ("ok", "W1")),
    ("two traces under W1, the withdrawal held but in neither past", [W1B, trace("u1", ("b1",), ("b1",)),
                                                                       trace("u2", ("b1",), ("b1",)), W1W, RG1],
     ["u1", "u2"], ("ok", "W1")),
]
# O10 at rows: the owner's revocation in a trace's own past ends the binding for that trace; one without it there reads
# the owner (T1; a revocation held but outside the past changes nothing). Own rows, the presentation off (as O9).
ORV = CK.row("orv", "revoke", "W1", ("b1",), key="K", ra=None, head=("b1",))
TIN, TOUT = trace("tin", ("b1", "orv"), ("b1",)), trace("tout", ("b1",), ("b1",))
OA = [
    ("the owner's revocation in the trace's past: none", [W1B, RG1, ORV, TIN], ["tin"], [None]),
    ("a trace without it in its past: the owner", [W1B, RG1, ORV, TOUT], ["tout"], [B1]),
    ("both traces in one set: each reads its own past", [W1B, RG1, ORV, TIN, TOUT], ["tin", "tout"], [None, B1]),
]
# O12: linked_keys, the keys one step from a key by which an identity is announced (CC 5.4.6): its owners by an owner-binding,
# live or ended; every key of a self roster it is or was seated in, evicted keys included; every key of its person; every
# key it owns or owned by an owner-binding (an identity is announced where one of its nodes is). A statement signed under
# two keys is no link. (name, rows, key, linked keys)
NB2 = bind("nb2", "n2", "o1")
NRB = ST.offer("nrb", "n1", "o2", "owner", "n1", "self", ("nb1",), cosigners=("o2",))
LK = [
    ("an owner by a live binding", [NB], "n1", ["o1"]),
    ("an owner by a withdrawn binding", [NB, ST.withdraw("w", "o1", "nb1", ("nb1",))], "n1", ["o1"]),
    ("an owner by a binding re-bound to another owner: both", [NB, ST.offer("nrb", "n1", "o2", "owner", "n1", "self", ("nb1",),
                                                                             cosigners=("o2",))], "n1", ["o1", "o2"]),
    ("an owner by a binding its owner revoked", [NB, orv("rv", "o1")], "n1", ["o1"]),
    ("the owner is the binding's author, not the statement's key", [PER, PERB, authored("nbk", "n1", "o1b", "o1", ("perb",))],
     "n1", ["o1"]),
    ("a binding that concludes nothing links no one", [PER, PERB, authored("nbz", "n1", "z", "o1", ("perb",))], "n1", []),
    ("an owner reaches the node it bound", [NB], "o1", ["n1"]),
    ("an owner reaches a node whose binding it withdrew", [NB, ST.withdraw("w", "o1", "nb1", ("nb1",))], "o1", ["n1"]),
    ("an owner reaches a node whose binding it revoked", [NB, orv("rv", "o1")], "o1", ["n1"]),
    ("an owner reaches every node it bound", [NB, NB2], "o1", ["n1", "n2"]),
    ("a node reaches its owner in one step, and no sibling node", [NB, NB2], "n1", ["o1"]),
    ("a node re-bound to another owner: the first owner still reaches it", [NB, NRB], "o1", ["n1"]),
    ("and so does the second", [NB, NRB], "o2", ["n1"]),
    ("the node's owner is the binding's author: the author reaches it", [PER, PERB, authored("nbk", "n1", "o1b", "o1", ("perb",))],
     "o1", ["n1", "o1b"]),
    ("and the statement's key reaches it only through its person", [PER, PERB, authored("nbk", "n1", "o1b", "o1", ("perb",))],
     "o1b", ["o1"]),
    ("a binding that concludes nothing gives its named owner no node", [PER, PERB, authored("nbz", "n1", "z", "o1", ("perb",))],
     "o1", ["o1b"]),
    ("a key of a self roster: its mates", [PER, PERB], "o1", ["o1b"]),
    ("and from the added key", [PER, PERB], "o1b", ["o1"]),
    ("an evicted key of the roster is still a mate", [PER, PERB, PERC, EVB], "o1", ["o1b", "o1c"]),
    ("and the evicted key reaches the roster", [PER, PERB, PERC, EVB], "o1b", ["o1", "o1c"]),
    ("a key of no roster and no binding", [PER, PERB], "zz", []),
    ("a statement signed under two keys is no link", [CK.row("sx", "note", "n1", (), cosigners=("u9",))], "n1", []),
]


def closure(S, key):
    """Every key the links reach from `key`, followed to their end, each key once (route_row.linked_bound's walk)."""
    seen, todo = {key}, [key]
    while todo:
        for l in sorted(ST.linked_keys(S, todo.pop())):
            if l not in seen:
                seen.add(l); todo.append(l)
    return sorted(seen - {key})


# O12, followed to its end: a node reaches its owner, the owner's person, and every node any key of that person bound
# (CC 5.4.6 item 1: "no row linking it to, any announced identity of the person"). (name, rows, key, every key reached)
NBD = bind("nbd", "n3", "o1b")                                        # a node bound by the person's second key
STR = bind("nbs", "n9", "s9")                                         # a stranger's node
LKC = [
    ("a person's second node reaches their first", [NB, NB2], "n2", ["n1", "o1"]),
    ("and the first reaches the second", [NB, NB2], "n1", ["n2", "o1"]),
    ("a node bound by another key of the person reaches the first key's node", [PER, PERB, NB, NBD], "n3",
     ["n1", "o1", "o1b"]),
    ("a first node whose binding was withdrawn is still reached", [NB, NB2, ST.withdraw("w", "o1", "nb1", ("nb1",))], "n2",
     ["n1", "o1"]),
    ("a node re-bound to a second owner reaches the first owner's other node", [NB, NB2, NRB], "n1", ["n2", "o1", "o2"]),
    ("a stranger's node is not reached", [NB, NB2, STR], "n2", ["n1", "o1"]),
    ("and reaches none of them", [NB, NB2, STR], "n9", ["s9"]),
    ("a key that only cosigned a statement reaches nothing", [NB, NB2, CK.row("sx", "note", "n1", (), cosigners=("u9",))],
     "u9", []),
]


def ans_lk():
    return [sorted(ST.linked_keys(conclude(rows), key)) for _, rows, key, _ in LK]


def ans_lkc():
    return [closure(conclude(rows), key) for _, rows, key, _ in LKC]


# O6: key record life: (name, rows, checks): ("rec", id, now, bool) | ("rv", id, bool) | ("end", key, value)
PA, R2 = KE.rec("pA", "A", 0, 10), KE.rec("r2", "A", 5, 14, names=("pA",))
VR = KE.revoke("v", "A", 12)
KL = [
    ("a record covers its term, half-open", [PA], [("rec", "pA", 0, True), ("rec", "pA", 9, True), ("rec", "pA", 10, False),
                                                  ("rec", "nope", 1, False)]),
    ("a record not yet begun", [KE.rec("pB", "B", 4, 9)], [("rec", "pB", 3, False), ("rec", "pB", 4, True)]),
    ("a key's own revocation takes effect at its revoked_after", [PA, R2, VR],
     [("rec", "r2", 11, True), ("rec", "r2", 12, False), ("rec", "pA", 9, True)]),
    ("a revocation never lapses", [PA, VR], [("rv", "v", True), ("rv", "pA", False), ("rv", "nope", False)]),
    ("a revocation of A signed by another key (its owner's) is no revocation in force (CC 2.4.1.1, #114)",
     [PA, CK.row("vo", "revoke", "B", (), key="A", ra=12)], [("rv", "vo", False), ("rec", "pA", 9, True)]),
    ("the greatest end of a key's records", [PA, R2], [("end", "A", 14), ("end", "B", None)]),
    ("a record stating no end leaves no greatest end", [KE.rec("pU", "U", 0, None, typ="pseudonym")], [("end", "U", None)]),
]


def ans_ow():
    ST.PRESENT.append(False)
    try:
        return [ST.owner_at_rows(conclude(rows), "K", ids) for _, rows, ids, _ in OW]
    finally:
        ST.PRESENT.pop()


def ans_oo():
    ST.PRESENT.append(False)
    try:
        return [ST.one_owner(conclude(rows), "K", ids) for _, rows, ids, _ in OO]
    finally:
        ST.PRESENT.pop()


def kstate(rows):
    return KE.state(rows)


def ans_ob():
    out = []
    for name, rows, node, t, _ in OB:
        r = ST.live_binding(conclude(rows), node, t)
        out.append(r)
    return out


def ans_or():
    out = []
    for _, rows, node, t, _, _ in OR:
        S = conclude(rows)
        out.append((ST.live_binding(S, node, t), ST.key_revoked(list(S.Cs), node, t)))
    return out


def ans_oa():
    ST.PRESENT.append(False)
    try:
        return [ST.owner_at_rows(conclude(rows), "K", ids) for _, rows, ids, _ in OA]
    finally:
        ST.PRESENT.pop()


def ans_oc():
    return [ST.owner_confers(conclude(rows), n, c, s, t) for _, rows, n, c, s, t, _ in OC]


def ans_ma():
    out = []
    for _, rows, row, room, _ in MA:
        r = ST.members_at_row(conclude(rows), row, room)
        out.append(list(r) if isinstance(r, tuple) else sorted(r))
    return out


def ans_au():
    return [sorted(ST.Seats(conclude(rows)).holders(sc, o)) for _, rows, sc, o, _ in AU4]


def ans_lh():
    return [sorted(ST.live_holders(conclude(rows), sc, o)) for _, rows, sc, o, _ in LH]


def ans_lr():
    return [sorted(ST.live_roster(conclude(rows), room)) for _, rows, room, _ in LR]


def ans_ar():
    return [sorted(ST.Seats(conclude(rows)).holders(sc, o, root)) for _, rows, sc, o, root, _ in AR]


def ans_kl():
    out = []
    for _, rows, checks in KL:
        S = kstate(rows)
        for c in checks:
            if c[0] == "rec": out.append(KE.record_in_force(S, c[1], c[2]))
            elif c[0] == "rv": out.append(KE.revocation_in_force(S, c[1]))
            else: out.append(KE.greatest_end(S, c[1]))
    return out


def want_kl():
    return [c[-1] for _, _, checks in KL for c in checks]


# O13: a binding the owned key has not cosigned is not in force and starts no wait. Read over the seat rule (a row is concluded
# only where its signers are the ones its kind needs): the owner's person registration, then a binding of node N to owner O.
HB_RULE = lambda r, P, past: ST.seat_rule(r, P, past)
HB_REG = ST.offer("oreg", "O", "O", "registered", "O", "self", ())
HB = [
    ("both voices: the node signs, the owner cosigns: O owns N", [HB_REG, ST.offer("b", "N", "O", "owner", "N", "self", (),
                                                                                    cosigners=("O",))], "O"),
    ("the owner's voice alone (the node has not cosigned): no owner", [HB_REG, ST.offer("b", "O", "O", "owner", "N", "self", ())],
     None),
    ("the owner's voice alone, the owner cosigning itself: no owner", [HB_REG, ST.offer("b", "O", "O", "owner", "N", "self", (),
                                                                                         cosigners=("O",))], None),
    ("the node's voice alone (the owner has not cosigned): no owner", [HB_REG, ST.offer("b", "N", "O", "owner", "N", "self", ())],
     None),
]


# O14: an owner binding that names a group (`on_behalf_of`): an affiliation's binding is a steward's; one naming a held group of another kind
# concludes nothing for any reading (no owner, no rival, no re-binding of any row); one naming a group not held counts for nothing yet
HG_REG = [ST.offer("o1reg", "O1", "O1", "registered", "O1", "self", ()), ST.offer("o2reg", "O2", "O2", "registered", "O2", "self", ())]
HG_AFF = ST.found("aff", "p1", ("p1", "p2"), cosigners=("p2",), declared_cohort="affiliations")
HG_ROOM = ST.found("grp", "p1", ("p1", "p2"), cosigners=("p2",))


def _hb(i, owner, names=(), **kw):
    return ST.offer(i, "N", owner, "owner", "N", "self", tuple(names), cosigners=(owner,), **kw)


HG = [
    ("a binding naming an affiliation is the steward's: O1 owns N", HG_REG + [HG_AFF, _hb("b0", "O1", on_behalf_of="aff")], "O1"),
    ("a binding naming a held group that is no affiliation concludes nothing: no owner", HG_REG + [HG_ROOM, _hb("b0", "O1", on_behalf_of="grp")], None),
    ("a binding naming a group not held counts for nothing yet: no owner", HG_REG + [_hb("b0", "O1", on_behalf_of="zz")], None),
    ("a re-binding that names a group that is no affiliation replaces nothing: O1 still owns",
     HG_REG + [HG_ROOM, _hb("b0", "O1"), _hb("b1", "O2", names=("b0",), on_behalf_of="grp")], "O1"),
    ("a re-binding that names an affiliation re-binds: O2 owns", HG_REG + [HG_AFF, _hb("b0", "O1"),
                                                                        _hb("b1", "O2", names=("b0",), on_behalf_of="aff")], "O2"),
    ("a concurrent binding to another owner that names a group that is no affiliation is no rival: O1 owns",
     HG_REG + [HG_ROOM, _hb("b0", "O1"), _hb("b1", "O2", on_behalf_of="grp")], "O1"),
    ("a concurrent binding to another owner that names an affiliation is a rival: two owners is none",
     HG_REG + [HG_AFF, _hb("b0", "O1"), _hb("b1", "O2", on_behalf_of="aff")], None),
]


def ans_hg():
    out = []
    for _, rows, _ in HG:
        S = conclude(rows)
        out.append((ST.Seats(S).owner("N"), ST.live_owner(S, "N")))
    return out


def problems_hg():
    return ["O14 %s: got %r, want %r" % (n, g, (w, w)) for (n, _, w), g in zip(HG, ans_hg()) if g != (w, w)]


def ans_hb():
    out = []
    for _, rows, _ in HB:
        S = CK.concluded(CK.kept(list(rows)), HB_RULE)
        ids = [r["id"] for r in rows]
        out.append((ST.Seats(S).owner("N"), ST.live_owner(S, "N"), ST.live_binding(S, "N") is not None,
                    sorted(ST.nodes_of(S, "O")), any(x is not None for x in ST.owner_at_rows(S, "N", ids)), S.C.get("b")))
    return out


def problems_hb():
    bad = []
    for (n, _, owner), g in zip(HB, ans_hb()):
        want = (owner, owner, owner is not None, ["N"] if owner else [], owner is not None)
        if g[:5] != want:
            bad.append("O13 %s: got %r, want %r" % (n, g, want))
    return bad


def problems():
    out = []
    REV[0] = False
    fwd = everything()
    REV[0] = True
    try:
        if everything() != fwd: out.append("ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for (n, *_, w), g in zip(OB, ans_ob()):
        if g != w: out.append("O1 %s: got %r, want %r" % (n, g, w))
    for (n, _, _, _, w1, w2), g in zip(OR, ans_or()):
        if g != (w1, w2): out.append("O10 %s: got %r, want %r" % (n, g, (w1, w2)))
    for (n, *_, w), g in zip(OA, ans_oa()):
        if g != w: out.append("O10 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(OC, ans_oc()):
        if g != w: out.append("O2 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(MA, ans_ma()):
        if g != w: out.append("O3 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(AU4, ans_au()):
        if g != w: out.append("O4 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(LH, ans_lh()):
        if g != w: out.append("O5 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(LR, ans_lr()):
        if g != w: out.append("O7 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(AR, ans_ar()):
        if g != w: out.append("O8 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(OW, ans_ow()):
        if g != w: out.append("O9 %s: got %r, want %r" % (n, g, w))
    for (n, *_, w), g in zip(OO, ans_oo()):
        if g != w: out.append("O9 %s: got %r, want %r" % (n, g, w))
    for g, w in zip(ans_kl(), want_kl()):
        if g != w: out.append("O6: got %r, want %r" % (g, w))
    for (n, _, _, w), g in zip(LK, ans_lk()):
        if g != w: out.append("O12 %s: got %r, want %r" % (n, g, w))
    for (n, _, _, w), g in zip(LKC, ans_lkc()):
        if g != w: out.append("O12 %s: got %r, want %r" % (n, g, w))
    return out + problems_hb() + problems_hg()


def everything():
    return (ans_ob(), ans_or(), ans_oa(), ans_oc(), ans_ma(), ans_au(), ans_lh(), ans_lr(), ans_ar(), ans_kl(), ans_ow(), ans_oo(), ans_lk(), ans_lkc(), ans_hg(), ans_hb())


PLANTS = [(ST, "binding_picks_least"), (ST, "owner_confers_exact"), (ST, "owner_confers_reversed"),
          (ST, "owner_confers_self"), (ST, "members_at_row_self"), (ST, "members_at_row_member_only"),
          (ST, "members_at_row_nodes_anywhere"), (ST, "authored_unread"), (ST, "authored_one_standing"),
          (ST, "live_holders_unread"), (ST, "revoked_after_unread"), (ST, "live_roster_unread"),
          (ST, "members_at_row_revoked_unread"), (ST, "authored_root_least"), (KE, "record_revocation_unread"), (KE, "greatest_end_least"),
          (ST, "owner_read_at_head"), (ST, "owner_split_unseen"), (ST, "gate_in_past_only"), (ST, "gate_reads_end_whole"),
          (ST, "owner_revocation_unread"), (ST, "owner_revocation_any_binding"), (ST, "binding_owner_from_kid"),
          (ST, "binding_author_unchecked"), (ST, "binding_author_own_party_unread"), (ST, "binding_stray_cosigner"), (ST, "link_owner_live_only"),
          (ST, "link_roster_live_only"), (ST, "link_both_signed"), (ST, "link_owned_unread"), (ST, "link_owned_live_only"), (ST, "behalf_unread")]


def main():
    bad = problems()
    for p in bad: print("DIFF", p)
    base = everything()
    missed = 0
    for mod, name in PLANTS:
        mod.MUT.add(name)
        try:
            caught = everything() != base
        finally:
            mod.MUT.discard(name)
        print("%-30s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    n = len(OB) + len(OR) + len(OA) + len(OC) + len(MA) + len(AU4) + len(LH) + len(LR) + len(AR) + len(want_kl()) + len(OW) + len(OO) + len(LK)
    print("check_owner_lane: %d cases, %d disagreements, %d plants not caught" % (n, len(bad), missed))
    return 1 if bad or missed else 0


def fixture(with_refs, key_end_enc):
    """The fixture `owner_lane.json`: each case's rows (written as references by `with_refs`), its question and the
    reference's answer."""
    def rows_of(rows):
        refs = {}
        enc = with_refs(rows, refs)
        return enc, refs
    out = {"binding": [], "confers": [], "members_at_row": [], "authored": [], "live_holders": [], "key_life": [],
           "live_roster": [], "rooted": [], "owner_at_rows": [], "one_owner": [], "owner_revoke": [], "linked_keys": [], "linked_closure": []}
    for (name, rows, node, t, want) in OB:
        r, refs = rows_of(rows)
        out["binding"].append({"name": name, "rows": r, "refs": refs, "node": node, "t": t, "want": want})
    for (name, rows, w) in HG:
        r, refs = rows_of(rows)
        lb = ST.live_binding(conclude(rows), "N")
        out["binding"].append({"name": name, "rows": r, "refs": refs, "node": "N", "t": None,
                               "want": None if lb is None else {"owner": lb["owner"], "bindings": lb["bindings"]}})
    for (name, rows, node, caller, scope, t, want) in OC:
        r, refs = rows_of(rows)
        out["confers"].append({"name": name, "rows": r, "refs": refs, "node": node, "caller": caller, "scope": scope,
                               "t": t, "want": want})
    for (name, rows, row, room, want) in MA:
        r, refs = rows_of(rows)
        out["members_at_row"].append({"name": name, "rows": r, "refs": refs, "row": row, "room": room, "want": want})
    for (name, rows, sc, o, want) in AU4:
        r, refs = rows_of(rows)
        out["authored"].append({"name": name, "rows": r, "refs": refs, "scope": sc, "obj": o, "want": want})
    for (name, rows, sc, o, want) in LH:
        r, refs = rows_of(rows)
        out["live_holders"].append({"name": name, "rows": r, "refs": refs, "scope": sc, "obj": o, "want": want})
    for (name, rows, room, want) in LR:
        r, refs = rows_of(rows)
        out["live_roster"].append({"name": name, "rows": r, "refs": refs, "room": room, "want": want})
    for (name, rows, node, t, want, revoked) in OR:     # O10: the owner's revocation (live_binding, node key revoked_at)
        r, refs = rows_of(rows)
        out["owner_revoke"].append({"name": name, "rows": r, "refs": refs, "node": node, "t": t, "want": want,
                                    "revoked": revoked})
    for (name, rows, sc, o, root, want) in AR:
        r, refs = rows_of(rows)
        out["rooted"].append({"name": name, "rows": r, "refs": refs, "scope": sc, "obj": o, "root": root, "want": want})
    ST.PRESENT.append(False)       # the O9 cases state their own rows: the binding names no registration row
    try:
        for (name, rows, ids, want) in OW:
            r, refs = rows_of(rows)
            out["owner_at_rows"].append({"name": name, "rows": r, "refs": refs, "node": "K", "at": ids, "want": want})
        for (name, rows, ids, want) in OA:    # O10 at rows: replayed with owner_at_rows beside O9
            r, refs = rows_of(rows)
            out["owner_at_rows"].append({"name": name, "rows": r, "refs": refs, "node": "K", "at": ids, "want": want})
        for (name, rows, ids, want) in OO:
            r, refs = rows_of(rows)
            out["one_owner"].append({"name": name, "rows": r, "refs": refs, "node": "K", "at": ids, "want": list(want)})
    finally:
        ST.PRESENT.pop()
    for (name, rows, key, want) in LK:      # O12: linked_keys
        r, refs = rows_of(rows)
        out["linked_keys"].append({"name": name, "rows": r, "refs": refs, "key": key, "want": want})
    for (name, rows, key, want) in LKC:     # O12, followed to its end
        r, refs = rows_of(rows)
        out["linked_closure"].append({"name": name, "rows": r, "refs": refs, "key": key, "want": want})
    for (name, rows, checks) in KL:
        r, refs = rows_of(rows)
        out["key_life"].append({"name": name, "rows": r, "refs": refs, "checks": [list(c) for c in checks]})
    return out


if __name__ == "__main__":
    sys.exit(main())
