#!/usr/bin/env python3
"""
check_contact_end.py: has a contact ended (REFUSED_PEER.md section 2; contact_end.py).

  1. CASES: one per sentence of the page's section 2, over REAL rows built with the seat constructors (an owner-binding with both
     statements, a withdrawal, the owner's `key:revocation`). Where a row is to end a binding the case says what the seat model reads
     of the same rows (`seat`: node -> its live owner, read by seat.live_owner over the rows seat.seat_rule concludes), so that an end
     that is only a stand-in cannot pass: an effective end leaves the node unowned, a stranger's leaves its owner.
  2. Every case replayed in other row orders: the answer is the same.
  3. PROPERTY SWEEP over small worlds (two to three bindings of A to C, one to two ends, every shape of names in the first set, sampled
     in the second): the answer never depends on row order, and adding an end never turns Ended into Live.
  4. The planted breaks of contact_end.py, each caught by a named case.
`fixture(with_refs)` is the table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/contact_end.json).
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import contact_end as CE  # noqa: E402
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

ACC = lambda r, P, past: True


def conclude(rows, rule=ACC):
    return CK.concluded(CK.kept(list(rows)), rule)


# person k1 (A) with the devices k2 and k3; person t1 (another person); node keys n1..n4
S0 = ST.offer("S", "k1", ("k1",), "self", "@", "self")
A2 = ST.offer("a2", "k1", "k2", "self", "S", "group", ("S",), head=("S",), policy="self_roster_add", counted="self", cosigners=("k2",))
T0 = ST.offer("T", "t1", ("t1",), "self", "@", "self")
BASE = [S0, A2, T0]


def B(id, node="n1", to="k1", cosign=None, for_key="C", names=("S",), signer=None):
    """An owner-binding of `node` by person `to`, addressed to `for_key`: the node signs, the owner cosigns (both statements)."""
    return ST.offer(id, signer or node, to, "owner", node, "self", names, cosigners=(to,) if cosign is None else tuple(cosign),
                    for_key=for_key)


def WDR(id, signer, target, names=()):
    return ST.withdraw(id, signer, target, names=tuple(names))


def RV(id, signer, node, head, names=()):
    return CK.row(id, "revoke", signer, tuple(names) + tuple(head), key=node, ra=None, head=tuple(head))


def SELF_RV(id, ra, names=(), key="n1"):
    """A key's own revocation (revoke-all where ra is None, after instant ra otherwise); `names`: the rows of the key it has in its past."""
    return CK.row(id, "revoke", key, tuple(names), key=key, ra=ra)


def HF(row, *ends):
    """The row with the revocations the reader held it before (`held_first`, the reader's own fact)."""
    return dict(row, held_first=tuple(ends))


def AT(row, at):
    """The row with its own signed instant (key_end.instant)."""
    return dict(row, at=at)


def case(name, rows, want, seat=None, seat_at=None, **opts):
    return {"name": name, "rows": rows, "want": want, "seat": seat or {}, "seat_at": seat_at or {}, "opts": opts}


LIVE = lambda *b: ("live", tuple(b))
ENDED = lambda *e: ("ended", tuple(e))
NONE = ("none",)

CASES = [
    # 2: a contact is a live owner-binding by A addressed to C
    case("no binding: no contact", BASE, NONE),
    case("one owner-binding by A addressed to C: a live contact", BASE + [B("b1")], LIVE("b1"), seat={"n1": "k1"}),
    case("a binding addressed to another contact is no contact with C", BASE + [B("b1", for_key="D")], NONE),
    case("a binding with no addressee is no contact", BASE + [B("b1", for_key=None)], NONE),
    case("a binding of another person addressed to C is no contact of A", BASE + [B("b1", to="t1")], NONE, seat={"n1": "t1"}),
    case("a binding only the owner stated is no contact", BASE + [B("b1", signer="k1", cosign=())], NONE, seat={"n1": None}),
    case("a binding only the node stated is no contact", BASE + [B("b1", cosign=(), to="k1")], NONE, seat={"n1": None}),
    case("two bindings, one contact, both live", BASE + [B("b1"), B("b2", node="n2")], LIVE("b1", "b2"), seat={"n1": "k1", "n2": "k1"}),
    # 2.1: an end of b is its withdrawal or its owner's revocation
    case("a withdrawal by the node that signed the binding ends it", BASE + [B("b1"), WDR("w", "n1", "b1")], ENDED("w"),
         seat={"n1": None}),
    case("a withdrawal by the owner ends it", BASE + [B("b1"), WDR("w", "k1", "b1")], ENDED("w"), seat={"n1": None}),
    case("a withdrawal by a device of the owner ends it", BASE + [B("b1"), WDR("w", "k2", "b1", ("a2",))], ENDED("w"),
         seat={"n1": None}),
    case("a withdrawal by a stranger ends nothing", BASE + [B("b1"), WDR("w", "z", "b1")], LIVE("b1"), seat={"n1": "k1"}),
    case("a withdrawal by another person ends nothing", BASE + [B("b1"), WDR("w", "t1", "b1")], LIVE("b1"), seat={"n1": "k1"}),
    case("the owner's key:revocation naming b ends it", BASE + [B("b1"), RV("rv", "k1", "n1", ("b1",))], ENDED("rv"),
         seat={"n1": None}),
    case("a device of the owner revokes: it ends b", BASE + [B("b1"), RV("rv", "k2", "n1", ("b1",), ("a2",))], ENDED("rv"),
         seat={"n1": None}),
    case("a revocation signed by a stranger ends nothing", BASE + [B("b1"), RV("rv", "z", "n1", ("b1",))], LIVE("b1"), seat={"n1": "k1"}),
    case("a revocation signed by another person ends nothing", BASE + [B("b1"), RV("rv", "t1", "n1", ("b1",))], LIVE("b1"),
         seat={"n1": "k1"}),
    case("a revocation that names no binding ends nothing", BASE + [B("b1"), RV("rv", "k1", "n1", ())], LIVE("b1")),
    case("a revocation naming the binding of another node ends nothing here",
         BASE + [B("b1"), B("b2", node="n2"), RV("rv", "k1", "n2", ("b1",))], LIVE("b1", "b2"), seat={"n1": "k1"}),
    case("the withdrawal end, the revocation end and both", BASE + [B("b1"), WDR("w", "n1", "b1"), RV("rv", "k1", "n1", ("b1",))],
         ENDED("rv", "w"), seat={"n1": None}),
    case("the withdrawal end alone beside a revocation of nothing", BASE + [B("b1"), WDR("w", "k1", "b1"), RV("rv", "k1", "n1", ())],
         ENDED("w")),
    case("two withdrawals of one binding: both are named", BASE + [B("b1"), WDR("w1", "n1", "b1"), WDR("w2", "k1", "b1")],
         ENDED("w1", "w2")),
    # 2.2: an end ends every binding of A to C in its causal past
    case("an end ends the bindings of A to C in its past", BASE + [B("b1"), B("b2", node="n2"), WDR("w", "n2", "b2", ("b1",))],
         ENDED("w"), seat={"n2": None, "n1": "k1"}),
    case("an end in the past of a binding does not end it: a fresh contact",
         BASE + [B("b1"), WDR("w", "n1", "b1"), B("b2", node="n2", names=("S", "w"))], LIVE("b2"), seat={"n1": None, "n2": "k1"}),
    # 2.3 and 2.4 beside 2.2: before, after, concurrent
    case("a binding before the end is ended, one concurrent with it stands",
         BASE + [B("b1"), B("b2", node="n2"), B("b3", node="n3"), WDR("w", "n3", "b3", ("b1",))], LIVE("b2"),
         seat={"n3": None, "n2": "k1"}),
    case("a binding after the end stands, one before is ended, one concurrent stands",
         BASE + [B("b1"), B("b2", node="n2"), B("b3", node="n3"), WDR("w", "n3", "b3", ("b1",)),
                 B("b4", node="n4", names=("S", "w"))], LIVE("b2", "b4"), seat={"n3": None, "n4": "k1"}),
    case("a binding concurrent with the end stands until it is ended itself",
         BASE + [B("b1"), B("b2", node="n2"), WDR("w", "n1", "b1"), WDR("w2", "n2", "b2")], ENDED("w", "w2")),
    case("a revocation ends the bindings in its past too, and a concurrent one stands",
         BASE + [B("b1"), B("b2", node="n2"), B("b3", node="n3"), RV("rv", "k1", "n3", ("b3",), ("b1",))], LIVE("b2"),
         seat={"n3": None, "n2": "k1"}),
    case("a binding after the revocation stands", BASE + [B("b1"), RV("rv", "k1", "n1", ("b1",)), B("b2", node="n2", names=("S", "rv"))],
         LIVE("b2")),
    case("two ends in two directions: neither lifts the other", BASE + [B("b1"), B("b2", node="n2"), WDR("w1", "n1", "b1", ("b2",)),
                                                                       RV("rv", "k1", "n2", ("b2",), ("b1",))], ENDED("rv", "w1")),
    case("a second end leaves the contact ended", BASE + [B("b1"), WDR("w", "n1", "b1"), WDR("w2", "n1", "b1", ("w",))], ENDED("w", "w2")),
    # an end of a binding to another contact reaches only that contact
    case("an end of a binding to D ends no binding to C, though one is in its past",
         BASE + [B("b1"), B("d1", node="n4", for_key="D", names=("S", "b1")), WDR("w", "n4", "d1", ("b1",))], LIVE("b1")),
    case("an end of a binding to D leaves D ended, C live: two contacts held at once",
         BASE + [B("b1"), B("d1", node="n4", for_key="D"), WDR("w", "n4", "d1")], LIVE("b1")),
    # a binding is voided where either statement's key ended and the end does not let it stand (key_end.counts_by)
    case("6 node: the node's own revoke-all voids its binding", BASE + [AT(B("b1"), 2), SELF_RV("rva", None)], ENDED("rva"), seat={"n1": None}),
    case("6 node: revoke-all voids a binding in the revocation's own past too", BASE + [AT(B("b1"), 2), SELF_RV("rva", None, ("b1",))], ENDED("rva"),
         seat={"n1": None}),
    case("6 node: a revocation after an instant, the binding in its past before it: the binding stands",
         BASE + [AT(B("b1"), 2), SELF_RV("rva", 3, ("b1",))], LIVE("b1"), seat_at={("n1", 2): "k1"}),
    case("6 node: the same revocation, the binding signed at or after the instant: voided", BASE + [AT(B("b1"), 5), SELF_RV("rva", 3, ("b1",))],
         ENDED("rva"), seat_at={("n1", 5): None}),
    case("6 node: the same revocation, the binding not in its past (concurrent): voided by the cut",
         BASE + [AT(B("b1"), 2), SELF_RV("rva", 3)], ENDED("rva")),
    case("6 owner: the owner's own revoke-all voids the binding it stated", BASE + [AT(B("b1"), 2), SELF_RV("rvo", None, (), "k1")], ENDED("rvo"),
         seat={"n1": None}),
    case("6 owner: revoke-all voids it with the binding in the revocation's past", BASE + [AT(B("b1"), 2), SELF_RV("rvo", None, ("b1",), "k1")],
         ENDED("rvo"), seat={"n1": None}),
    case("6 owner: a revocation after an instant, the binding in its past before it: it stands",
         BASE + [AT(B("b1"), 2), SELF_RV("rvo", 3, ("b1",), "k1")], LIVE("b1"), seat_at={("n1", 2): "k1"}),
    case("6 owner: the same, the binding at or after the instant: voided", BASE + [AT(B("b1"), 5), SELF_RV("rvo", 3, ("b1",), "k1")], ENDED("rvo")),
    case("6 owner: the same, the binding not in its past (concurrent): voided by the cut", BASE + [AT(B("b1"), 2), SELF_RV("rvo", 3, (), "k1")],
         ENDED("rvo")),
    case("6 held first (owner): beside a bounded revocation, dated before the moment, held first by the reader: it stands",
         BASE + [HF(AT(B("b1"), 2), "rvo"), SELF_RV("rvo", 3, (), "k1")], LIVE("b1"), seat={"n1": "k1"}),
    case("6 held first (owner): beside a bounded revocation, dated before the moment, not held first: ended",
         BASE + [AT(B("b1"), 2), SELF_RV("rvo", 3, (), "k1")], ENDED("rvo"), seat={"n1": None}),
    case("6 held first (owner): beside a bounded revocation, held first, dated after the moment: ended",
         BASE + [HF(AT(B("b1"), 5), "rvo"), SELF_RV("rvo", 3, (), "k1")], ENDED("rvo"), seat={"n1": None}),
    case("6 held first (owner): held first under a revocation with no moment: ended",
         BASE + [HF(AT(B("b1"), 2), "rvo"), SELF_RV("rvo", None, (), "k1")], ENDED("rvo"), seat={"n1": None}),
    case("6 held first (owner): held before another revocation, not before this one: ended",
         BASE + [HF(AT(B("b1"), 2), "other"), SELF_RV("rvo", 3, (), "k1"), SELF_RV("other", 9, (), "k3")], ENDED("rvo"), seat={"n1": None}),
    case("6 held first (node): beside a bounded revocation, dated before the moment, held first: it stands",
         BASE + [HF(AT(B("b1"), 2), "rva"), SELF_RV("rva", 3)], LIVE("b1")),
    case("6 held first (node): beside a bounded revocation, held first, dated after the moment: ended",
         BASE + [HF(AT(B("b1"), 5), "rva"), SELF_RV("rva", 3)], ENDED("rva"), seat={"n1": None}),
    case("6 held first (node): held first under a revocation with no moment: ended",
         BASE + [HF(AT(B("b1"), 2), "rva"), SELF_RV("rva", None)], ENDED("rva"), seat={"n1": None}),
    # a rotation of a statement key is an end of it read by key_end.counts_by (the part the act rule does not read)
    case("7 rotation: the node key rotated, the binding not in the rotation's past: ended",
         BASE + [B("b1"), KE.rec("rot", "n9", 2, None, typ="node", succ_of="n1", at_old=1, sigs=("n1", "n9"))], ENDED("rot")),
    case("7 rotation: the node key rotated, the binding beside it and held first by the reader: it stands",
         BASE + [HF(B("b1"), "rot"), KE.rec("rot", "n9", 2, None, typ="node", succ_of="n1", at_old=1, sigs=("n1", "n9"))], LIVE("b1")),
    case("7 rotation: the node key rotated, the binding in the rotation's past: it stands",
         BASE + [B("b1"), KE.rec("rot", "n9", 2, None, typ="node", succ_of="n1", at_old=1, sigs=("n1", "n9"), names=("b1",))], LIVE("b1")),
    case("6 other device: a revocation of the owner key signed by another device of A ends nothing",
         BASE + [AT(B("b1"), 2), CK.row("rvx", "revoke", "k2", ("a2",), key="k1", ra=None)], LIVE("b1"), seat={"n1": "k1"}),
    case("6 other device: a device revoking itself does not end a binding the owner stated",
         BASE + [AT(B("b1"), 2), SELF_RV("rvd", None, ("a2",), "k2")], LIVE("b1"), seat={"n1": "k1"}),
    case("6 other device: a revocation of the node key signed by the owner is the owner's act on the binding, not the node's own end",
         BASE + [AT(B("b1"), 2), CK.row("rvy", "revoke", "k1", (), key="n1", ra=None)], LIVE("b1")),
    case("6 owner stated by a device: the device's own revoke-all voids the binding",
         BASE + [AT(ST.offer("b1", "n1", ("k2",), "owner", "n1", "self", ("S", "a2"), cosigners=("k2",), for_key="C", author="k1"), 2),
                 SELF_RV("rvd", None, ("a2",), "k2")], ENDED("rvd")),
    case("6 owner stated by a device: another device's revoke-all does not void it",
         BASE + [AT(ST.offer("b1", "n1", ("k2",), "owner", "n1", "self", ("S", "a2"), cosigners=("k2",), for_key="C", author="k1"), 2),
                 SELF_RV("rvo", None, (), "k1")], LIVE("b1")),
    case("6: one binding voided, one withdrawn, both ends named",
         BASE + [AT(B("b1"), 2), B("b2", node="n2"), SELF_RV("rva", None), WDR("w", "n2", "b2")], ENDED("rva", "w")),
    case("6: a voided binding beside a live one: the contact lives", BASE + [AT(B("b1"), 2), B("b2", node="n2"), SELF_RV("rva", None)], LIVE("b2")),
    # the wait: a delegation the past cannot place
    case("a withdrawal by a delegate whose row's place is not known waits",
         BASE + [B("b1"), WDR("w", "dg", "b1")], ("waits", "dgrow"),
         W={"delegates": {("n1", "dg"): "dgrow"}}),
    case("a withdrawal by a delegate whose row is in its past ends it",
         BASE + [B("b1"), WDR("w", "dg", "b1")], ENDED("w"), W={"delegates": {("n1", "dg"): "dgrow"}, "past": {("dgrow", "w"): True}}),
    case("a withdrawal by a delegate whose row is not in its past ends nothing",
         BASE + [B("b1"), WDR("w", "dg", "b1")], LIVE("b1"), W={"delegates": {("n1", "dg"): "dgrow"}, "past": {("dgrow", "w"): False}}),
    case("a wait on a withdrawal that could end only an ended binding is no wait",
         BASE + [B("b1"), WDR("w1", "n1", "b1"), WDR("w", "dg", "b1", ("w1",))], ENDED("w1"),
         W={"delegates": {("n1", "dg"): "dgrow"}}),
]
EXTRA_ASKS = {"two contacts": ("D", ENDED("w"), BASE + [B("b1"), B("d1", node="n4", for_key="D"), WDR("w", "n4", "d1")])}


def answer(case_, rows):
    S = conclude(rows)
    return CE.contact(S, "k1", "C", case_["opts"].get("W"))


def orders(rows):
    out = [list(rows), list(rows)[::-1]]
    if len(rows) > 2:
        out.append(list(rows[2:]) + list(rows[:2]))
    rnd = random.Random(len(rows) * 7 + 1)
    for _ in range(2):
        x = list(rows)
        rnd.shuffle(x)
        out.append(x)
    return out


def seat_problems(c):
    """What the seat model reads of the same rows: the end is real, not a stand-in."""
    bad = []
    S = conclude(c["rows"], ST.seat_rule)
    for (node, t), owner in c["seat_at"].items():
        got = ST.live_owner(S, node, t)
        if got != owner:
            bad.append("%s: seat reads the owner of %s at %s as %r, the case needs %r" % (c["name"], node, t, got, owner))
    for node, owner in c["seat"].items():
        got = ST.live_owner(S, node)
        if got != owner:
            bad.append("%s: seat reads the owner of %s as %r, the case needs %r" % (c["name"], node, got, owner))
    return bad


# The cases where the node KEY's own bounded revocation spares the binding (the cut) and seat.live_owner does not: its node arm reads
# key_revoked(node) before any binding, so a node whose key has any revocation owns nothing. The contact follows the one act rule for both
# statement keys; these two are the disagreement with the shipped seat reading, flagged in the RESULT line and never hidden.
NODE_ARM = ("6 node: a revocation after an instant, the binding in its past before it: the binding stands",
            "6 held first (node): beside a bounded revocation, dated before the moment, held first: it stands")
FLAGS = []


def agreement(c):
    """For a case of section 6 (a statement key's own revocation): per binding of A to C, whether the contact says it stands and whether
    seat.live_owner reads its node as A's. -> (agree, flagged), each a list of [node, the contact's answer]."""
    S = conclude(c["rows"])
    got = CE.contact(S, "k1", "C")
    live = set(got[1]) if got[0] == "live" else set()
    Ss = conclude(c["rows"], ST.seat_rule)
    agree, flag = [], []
    for b in CE.binding_rows(S, "k1", "C"):
        stands = b["id"] in live
        (agree if stands == (ST.live_owner(Ss, b["obj"]) == "k1") else flag).append([b["obj"], stands])
    return agree, flag


def agreement_problems():
    bad = []
    FLAGS.clear()
    for c in CASES:
        if not c["name"].startswith("6"):
            continue
        _, flag = agreement(c)
        if flag and c["name"] in NODE_ARM:
            FLAGS.append(c["name"])
        elif flag:
            bad.append("%s: contact_end and seat.live_owner disagree on %r" % (c["name"], flag))
    return bad


def problems_of_cases():
    bad = agreement_problems()
    for c in CASES:
        got = answer(c, c["rows"])
        if got != c["want"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["want"]))
        for o in orders(c["rows"]):
            g2 = answer(c, o)
            if g2 != got:
                bad.append("%s: order: %r then %r" % (c["name"], got, g2))
        bad += seat_problems(c)
    # two contacts of A held at once: the same rows asked of C and of D
    S = conclude(BASE + [B("b1"), B("d1", node="n4", for_key="D"), WDR("w", "n4", "d1")])
    got = (CE.contact(S, "k1", "C"), CE.contact(S, "k1", "D"))
    if got != (LIVE("b1"), ENDED("w")):
        bad.append("two contacts held at once: model %r" % (got,))
    return bad


# ---- property sweep -------------------------------------------------------------------------------------------------------
def world(nb, ends, edges):
    """nb bindings b1.., each by its node n1..; ends: [(type, target index)]; edges: for each row after the first, which earlier
    rows it names (a bit set over the rows before it)."""
    rows, ids = [], []
    for i in range(nb):
        nm = ("S",) + tuple(ids[j] for j in range(len(ids)) if edges[len(ids)] >> j & 1)
        rows.append(B("b%d" % (i + 1), node="n%d" % (i + 1), names=nm))
        ids.append("b%d" % (i + 1))
    for k, (typ, t) in enumerate(ends):
        names = tuple(ids[j] for j in range(len(ids)) if edges[len(ids)] >> j & 1 and ids[j] != "b%d" % (t + 1))
        eid = "e%d" % (k + 1)
        if typ == "w":
            rows.append(WDR(eid, "n%d" % (t + 1), "b%d" % (t + 1), names))
        else:
            rows.append(RV(eid, "k1", "n%d" % (t + 1), ("b%d" % (t + 1),), names))
        ids.append(eid)
    return rows


def sweep(limit3=500):
    bad, n = [], 0
    worlds = []
    for nb, ne in ((2, 2), (3, 2)):
        nrows = nb + ne
        specs = list(itertools.product(itertools.product("wr", range(nb)), repeat=ne))
        if nb == 3:
            rnd = random.Random(5)
            for _ in range(limit3):
                worlds.append((nb, [rnd.choice(specs[rnd.randrange(len(specs))]) for _ in range(ne)],
                               tuple(rnd.randrange(1 << i) for i in range(nrows))))
        else:
            for sp in specs:
                for ed in itertools.product(*[range(1 << i) for i in range(nrows)]):
                    worlds.append((nb, list(sp), ed))
    for nb, ends, edges in worlds:
        rows = world(nb, ends, edges)
        want = CE.contact(conclude(rows), "k1", "C")
        n += 1
        for o in orders(rows)[1:3]:
            if CE.contact(conclude(o), "k1", "C") != want:
                bad.append("sweep: order changed the answer: %r" % ([r["id"] for r in rows],))
                break
        if want[0] == "ended":
            for t in range(nb):
                for typ in "wr":
                    more = rows + [WDR("x", "n%d" % (t + 1), "b%d" % (t + 1), ()) if typ == "w" else
                                   RV("x", "k1", "n%d" % (t + 1), ("b%d" % (t + 1),), ())]
                    got = CE.contact(conclude(more), "k1", "C")
                    if got[0] != "ended":
                        bad.append("sweep: an added end turned Ended into %r (%r)" % (got, [r["id"] for r in rows]))
    sweep.n = n
    return bad


PLANTS = [
    ("withdraw_unread", "a withdrawal by the node that signed the binding ends it"),
    ("revocation_unread", "the owner's key:revocation naming b ends it"),
    ("revocation_any_signer", "a revocation signed by a stranger ends nothing"),
    ("withdraw_any_signer", "a withdrawal by a stranger ends nothing"),
    ("past_unread", "an end ends the bindings of A to C in its past"),
    ("concurrent_ends", "a binding before the end is ended, one concurrent with it stands"),
    ("later_ends", "an end in the past of a binding does not end it: a fresh contact"),
    ("half_binding_counts", "a binding only the owner stated is no contact"),
    ("any_author", "a binding of another person addressed to C is no contact of A"),
    ("other_contact_ended", "an end of a binding to D ends no binding to C, though one is in its past"),
    ("first_end_only", "the withdrawal end, the revocation end and both"),
    ("void_unread", "6 node: the node's own revoke-all voids its binding"),
    ("void_owner_unread", "6 owner: the owner's own revoke-all voids the binding it stated"),
    ("void_node_unread", "6 node: the node's own revoke-all voids its binding"),
    ("rotation_held_unread", "7 rotation: the node key rotated, the binding beside it and held first by the reader: it stands"),
    ("rotation_unread", "7 rotation: the node key rotated, the binding not in the rotation's past: ended"),
    ("held_first_unread", "6 held first (owner): beside a bounded revocation, dated before the moment, held first by the reader: it stands"),
    ("void_seat_reading", "6 node: the same revocation, the binding not in its past (concurrent): voided by the cut"),
    ("void_any_signer", "6 other device: a revocation of the owner key signed by another device of A ends nothing"),
    ("wait_unread", "a withdrawal by a delegate whose row's place is not known waits"),
]


def misses(plant=None):
    CE.MUT.clear()
    if plant:
        CE.MUT.add(plant)
    try:
        return problems_of_cases()
    finally:
        CE.MUT.clear()


def row_orders(ids):
    """The orders the crate's tests replay a case in: as written, reversed, rotated, and two shuffles."""
    rnd = random.Random(len(ids) * 7 + 1)
    out = [list(ids), list(ids)[::-1], list(ids[2:]) + list(ids[:2])]
    for _ in range(2):
        x = list(ids)
        rnd.shuffle(x)
        out.append(x)
    return out


def flat(w):
    return [w[0]] + [x for p in w[1:] for x in (p if isinstance(p, tuple) else (p,))]


def registered(rows):
    """The rows with a person's founding record stating `user`: the model reads a scenario without it as if it did (seat.present), the
    crate does not."""
    return [dict(r, identity=tuple(r.get("identity") or ()) + ("user",)) if ST.founds_itself(r) and r.get("scope") == "self"
            and "user" not in (r.get("identity") or ()) else r for r in rows]


def fixture(with_refs):
    cases = []
    for c in CASES:
        refs = {}
        wrows = with_refs(registered(c["rows"]), refs)
        cases.append({"name": c["name"], "rows": wrows, "refs": refs, "orders": row_orders([r["id"] for r in wrows]), "person": "k1", "contact": "C",
                      "delegates": [[list(k), v] for k, v in (c["opts"].get("W", {}).get("delegates") or {}).items()],
                      "past": [[list(k), v] for k, v in (c["opts"].get("W", {}).get("past") or {}).items()],
                      "agree": agreement(c)[0] if c["name"].startswith("6") else [],
                      "flag": agreement(c)[1] if c["name"].startswith("6") else [], "want": flat(c["want"])})
    # the same rows asked of another contact: two contacts of A held at once (the one check outside the case table)
    refs = {}
    rows = BASE + [B("b1"), B("d1", node="n4", for_key="D"), WDR("w", "n4", "d1")]
    wrows = with_refs(registered(rows), refs)
    cases.append({"name": "two contacts held at once: the same rows asked of D", "rows": wrows, "refs": refs,
                  "orders": row_orders([r["id"] for r in wrows]), "person": "k1", "contact": "D", "delegates": [], "past": [],
                  "agree": [], "flag": [], "want": flat(ENDED("w"))})
    return {"source": "models/causal_kernel/check_contact_end.py", "cases": cases}


def main():
    problems = problems_of_cases() + sweep()
    caught = 0
    for mut, case_ in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case_) or case_ in p for p in h)
        caught += killed
        print("  plant %-24s %s" % (mut, "caught by %d" % len(h) if killed else "NOT CAUGHT by %r" % case_))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case_))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases (each in %d row orders; %d with their ends checked against the seat model), %d sweep worlds, %d of %d planted breaks caught, %d bindings agree with seat.live_owner, %d flagged (its node arm)"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES) + 1, 5, sum(1 for c in CASES if c["seat"]), getattr(sweep, "n", 0), caught, len(PLANTS),
             sum(len(agreement(c)[0]) for c in CASES if c["name"].startswith("6")), len(FLAGS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
