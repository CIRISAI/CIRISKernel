#!/usr/bin/env python3
"""
check_node_claims.py: a person's nodes across their devices (PERSONS_AND_DEVICES.md R1, R2, R3, R3a; CC 2.4.1.1, 3.2).

    N1  claim     any live device of a person binds a node for the person (binding_authored): the link from device to person
                  is read from everything the reader holds, whether or not the binding names the device's place; a key that
                  only names the person as author, or is on another person's list, never links.
    N2  end       any live device ends the binding by revoking the node key (owner_revoked), the revocation naming the binding.
    N3  withdraw  any live device withdraws the binding (binding_voice).
    N4  removed   a removed device's revocation or withdrawal counts only where the removal has it in its past (R3): beside
                  the removal, or after it, it has no authority and the binding stands; the one function is seat.rep_for_act.
    N5  rooms     a voice's nodes: its FIRST room key removed, any live key of the voice still owns (owner_qualifies); a removed
                  key's binding is nobody's where the removal does not reach it (the end built before the link); an agent's
                  voice owns nothing.

Every case is read over rows concluded by the seat rule, in the arrival orders below (forward, reverse, ten shuffles); every
order gives one answer. Each rule has a planted break (seat.MUT) which must change a case's answer.

    python3 -I check_node_claims.py      exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import check_key_person as K  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

S1, P1B, P1C, EV1B = K.SP[1], K.P1B, K.P1C, K.EV1B


def bind(signer, names, author="p1", nid="nb"):
    """An owner-binding of the node `nd` signed by `signer` (the node cosigns by its own key), authored by `author`."""
    return dict(ST.offer(nid, "nd", signer, "owner", "nd", "self", tuple(names), cosigners=(signer,)), author=author)


def wd(signer, names=("nb",)):
    return ST.withdraw("w", signer, "nb", names)


def rv(signer, names):
    """The revocation of the node key `nd`, naming the binding it ends in its head."""
    return CK.row("rv", "revoke", signer, tuple(names), key="nd", ra=None, head=("nb",))


def removal_after(*ids):
    """p1b's eviction (by p1 and p1c) with the rows `ids` in its past."""
    return dict(EV1B, names=tuple(EV1B["names"]) + tuple(ids))


def orders(rows):
    yield list(rows)
    yield list(rows)[::-1]
    for i in range(10):
        yield random.Random(i).sample(list(rows), len(rows))


def read(rows, get, present):
    got = set()
    old = ST.PRESENT[-1]
    ST.PRESENT[-1] = present
    try:
        for q in orders(rows):
            got.add(get(ST.concluded_linked(CK.kept(list(q)), K.RULE_W)))
    finally:
        ST.PRESENT[-1] = old
    return got


class Reader:
    """What a case asks: `kind` is `owner` (live_owner, at the instant `t` when given), `owner_nodes` (the owner and p1's nodes),
    or `w_owner` (whether the withdrawal `w` concluded, and the owner); the fixture states it, the crate's test reads it so."""

    def __init__(self, kind, t=None):
        self.kind, self.t = kind, t

    def __call__(self, s):
        o = ST.live_owner(s, "nd", self.t) if self.t is not None else ST.live_owner(s, "nd")
        if self.kind == "owner":
            return o
        if self.kind == "nodes":
            return tuple(sorted(ST.nodes_of(s, "p1")))
        if self.kind == "owner_nodes":
            return (o, tuple(sorted(ST.nodes_of(s, "p1"))))
        return (s.C.get("w"), o)


owner = Reader("owner")
owner_nodes = Reader("owner_nodes")

R = [S1, P1B]                       # p1 and its second device p1b
R3 = [S1, P1B, P1C, EV1B]           # three keys, p1b evicted at head a1c
B = bind("p1", ("a1b",))
ONE = K.evict("f1", "S1", "p1", ("p1b", "p1"), ("a1b",)); ONE = dict(ONE, names=tuple(ONE["names"]) + ("nb",))      # p1's first key removed, the binding in its past
TWO = K.add("f2", "S1", "p1e", ("p1b",), ("f1",))                                                                     # a new device, added on top of that
THREE = K.evict("f3", "S1", "p1b", ("p1b", "p1e"), ("f2",))                                                           # and the other old one removed
B0 = bind("p1", ("S1",))
# (name, rows, reading, present, want)
PERSONS = [
    # N1 the claim
    ("N1.1 the first key claims", R + [bind("p1", ("S1",))], owner, True, "p1"),
    ("N1.2 the second device claims, its place in the binding's past", R + [bind("p1b", ("a1b",))], owner, True, "p1"),
    ("N1.3 the second device claims, the binding naming only the founding row: the link is from everything held", R + [bind("p1b", ("S1",))], owner, True, "p1"),
    ("N1.4 the same with a key that names p1 as author and is on nobody's list: it never links", R + [bind("zz", ("S1",))], owner, True, None),
    ("N1.5 a key of another person (p2) naming p1 as author: it never links", R + [K.SP[2], bind("p2", ("S1", "S2"))], owner, True, None),
    ("N1.6 a key listed by no row, its claimed name on the row alone, beside a real device's claim of another node",
     R + [bind("zz", ("S1", "a1b"))], Reader("nodes"), True, ()),
    # N3 the withdrawal, by every key
    ("N3.1 withdrawn by the first key", R + [B, wd("p1")], owner_nodes, True, (None, ())),
    ("N3.2 withdrawn by the second device", R + [B, wd("p1b")], owner_nodes, True, (None, ())),
    ("N3.3 withdrawn by the node", R + [B, wd("nd")], owner_nodes, True, (None, ())),
    ("N3.4 withdrawn by another person's key: nothing", R + [B, wd("p2")], owner_nodes, True, ("p1", ("nd",))),
    ("N3.4b the withdrawal of another person's key concludes nothing, a device's (place not named) concludes",
     R + [bind("p1b", ("S1",)), wd("p2")], Reader("w_owner"), True, (False, "p1")),
    ("N3.4c the same by the device p1b, its place not named in the withdrawal", R + [bind("p1b", ("S1",)), wd("p1b")],
     Reader("w_owner"), True, (True, None)),
    ("N3.5 bound by the second device, withdrawn by the first", R + [bind("p1b", ("a1b",)), wd("p1")], owner_nodes, True, (None, ())),
    ("N3.6 bound by p1 naming S1 only, withdrawn by p1b whose place is in nobody's past", R + [B0, wd("p1b", ("nb",))], owner_nodes, True, (None, ())),
    ("N3.6b the chain: bound by p1b, the place not named, withdrawn by p1b, the place not named: the link held, the binding ends",
     R + [bind("p1b", ("S1",)), wd("p1b")], owner_nodes, True, (None, ())),
    ("N3.7 re-bound after the withdrawal, naming it",
     R + [B0, wd("p1"), dict(ST.offer("nb2", "nd", "p1", "owner", "nd", "self", ("S1", "w"), cosigners=("p1",)), author="p1")],
     owner_nodes, True, ("p1", ("nd",))),
    ("N3.8 two bindings by p1, one withdrawn",
     R + [B0, dict(ST.offer("nb2", "nd", "p1", "owner", "nd", "self", ("S1",), cosigners=("p1",)), author="p1"), wd("p1")],
     owner_nodes, True, ("p1", ("nd",))),
    # N2 the end by the owner's revocation of the node key
    ("N2.1 the second device revokes the node key, its place named", R + [B, rv("p1b", ("nb", "a1b"))], owner, True, None),
    ("N2.2 the same, its place not named", R + [B, rv("p1b", ("nb",))], owner, True, None),
    ("N2.3 the first key revokes", R + [B, rv("p1", ("nb",))], owner, True, None),
    ("N2.4 a key on nobody's list revokes: nothing", R + [B, rv("zz", ("nb",))], owner, True, "p1"),
    ("N2.5 another person's key revokes: nothing", R + [B, K.SP[2], rv("p2", ("nb", "S2"))], owner, True, "p1"),
    ("N2.6 the revocation names no binding: it ends none", R + [B, CK.row("rv", "revoke", "p1b", ("nb",), key="nd", ra=None, head=())], owner, True, "p1"),
    # N4 a removed device
    ("N4.1 p1b revokes, its removal beside it (the revocation not in the removal's past): no authority",
     R3 + [B, rv("p1b", ("nb", "a1b", "a1c"))], owner, True, "p1"),
    ("N4.2 the removal has the revocation in its past: it stands", [S1, P1B, P1C, B, rv("p1b", ("nb", "a1b", "a1c")), removal_after("rv")],
     owner, True, None),
    ("N4.3 p1b revokes after its removal (the removal in the revocation's past): no authority",
     R3 + [B, rv("p1b", ("nb", "a1b", "a1c", "e1b"))], owner, True, "p1"),
    ("N4.4 p1b revokes, its place named, the removal beside: still no authority",
     R3 + [B, rv("p1b", ("nb", "a1b"))], owner, True, "p1"),
    ("N4.5 the live first key revokes beside the removal of p1b: it stands", R3 + [B, rv("p1", ("nb", "a1c"))], owner, True, None),
    ("N4.6 p1b withdraws, its removal beside: no effect", R3 + [B, wd("p1b", ("nb", "a1b", "a1c"))], owner_nodes, True, ("p1", ("nd",))),
    ("N4.7 the removal has the withdrawal in its past: it ends the binding",
     [S1, P1B, P1C, B, wd("p1b", ("nb", "a1b", "a1c")), removal_after("w")], owner_nodes, True, (None, ())),
    ("N4.8 p1b withdraws after its removal: no effect", R3 + [B, wd("p1b", ("nb", "a1b", "a1c", "e1b"))], owner_nodes, True, ("p1", ("nd",))),
    ("N4.9 p1b binds, its removal beside the binding: the binding is nobody's",
     R3 + [bind("p1b", ("a1b", "a1c"))], owner, True, None),
    ("N4.10 the removal has the binding in its past: it stands",
     [S1, P1B, P1C, bind("p1b", ("a1b", "a1c")), removal_after("nb")], owner, True, "p1"),
    # N7 the statement key's own revocation, read as a cut (CC 2.4.1.1 "An end is a cut")
    ("N7.1 p1b binds at 35, then revokes itself stating 40 and naming the binding: the binding stands",
     R + [dict(bind("p1b", ("a1b",)), at=35), K.KE.revoke("rvD", "p1b", 40, ("a1b", "nb"))], owner, True, "p1"),
    ("N7.1b the same revocation, the binding beside it: its instant alone does not hold it",
     R + [dict(bind("p1b", ("a1b",)), at=35), K.KE.revoke("rvD", "p1b", 40, ("a1b",))], owner, True, None),
    ("N7.1c the binding beside it, held before the revocation was: it stands",
     R + [dict(bind("p1b", ("a1b",)), at=35, held_first=("rvD",)), K.KE.revoke("rvD", "p1b", 40, ("a1b",))], owner, True, "p1"),
    ("N7.1d held first, the revocation stating no moment: it falls",
     R + [dict(bind("p1b", ("a1b",)), at=35, held_first=("rvD",)), K.KE.revoke("rvD", "p1b", None, ("a1b",))], owner, True, None),
    ("N7.1e held first, the revocation stating 25, before the binding: it falls",
     R + [dict(bind("p1b", ("a1b",)), at=35, held_first=("rvD",)), K.KE.revoke("rvD", "p1b", 25, ("a1b",))], owner, True, None),
    ("N7.2 the same stating 25, before the binding: it falls",
     R + [dict(bind("p1b", ("a1b",)), at=35), K.KE.revoke("rvD", "p1b", 25, ("a1b",))], owner, True, None),
    ("N7.3 the same stating no moment: it falls",
     R + [dict(bind("p1b", ("a1b",)), at=35), K.KE.revoke("rvD", "p1b", None, ("a1b",))], owner, True, None),
    ("N4.12 the same, the binding naming only the founding row (the link from everything held): it stands",
     R3[:-1] + [bind("p1b", ("S1",)), dict(EV1B, tt=("nb",))], owner, True, "p1"),
    # a list removes only a key it has had ("Three may revoke a key, and no other", CC 2.4.1.1)
    ("N4.13 beside the binding another person's list removes p1's first key, which it never named: p1 owns the node as before",
     R + [B, K.SP[2], ST.unseat("e2", "p2", "p1", "self", "S2", "group", ("S2",), head=("S2",), policy="self_roster_evict", counted="self")],
     owner_nodes, True, ("p1", ("nd",))),
    # a person who has replaced every device they had: the first key went, a new one came, and then the second went too
    ("N4.14 the one device left was added after a removal: the person is there, and owns the node",
     R + [B, ONE, TWO, THREE], owner_nodes, True, ("p1", ("nd",))),
    ("N4.11 the removal names the binding as trusted, beside it: it stands",
     R3[:-1] + [bind("p1b", ("a1b", "a1c")), dict(EV1B, tt=("nb",))], owner, True, "p1"),
]

# the room: a voice V named by its first room key w1, room keys w2 and w3 added, a node nd bound by a key of the voice
V = K.found("V", "w1", "key")


def vadd(i, k, sg, h):
    return ST.offer(i, sg[0], k, "key", "V", "group", (h,), head=(h,), policy="self_roster_add", counted="key",
                    cosigners=tuple(sg[1:]) + (k,))


a2, a3 = vadd("a2", "w2", ("w1",), "V"), vadd("a3", "w3", ("w1", "w2"), "a2")


def vev(k, sg, n=()):
    return ST.unseat("e", sg[0], k, "key", "V", "group", ("a3",) + tuple(n), head=("a3",), policy="self_roster_evict",
                     counted="key", cosigners=tuple(sg[1:]))


def vbind(signer, names=()):
    return dict(ST.offer("nb", "nd", signer, "owner", "nd", "self", tuple(names), cosigners=(signer,)), author="w1")


VB = [V, a2, a3]
voice_owner = Reader("owner")
ROOMS = [
    ("N5.1 the first key binds", VB + [vbind("w1")], voice_owner, "w1"),
    ("N5.2 the second key binds, its place not named", VB + [vbind("w2")], voice_owner, "w1"),
    ("N5.3 the second key binds, its place in its past", VB + [vbind("w2", ("a3",))], voice_owner, "w1"),
    ("N5.4 the first key binds, then is removed with the binding in the past: the voice's other keys own",
     VB + [vbind("w1"), vev("w1", ("w2", "w3"), ("nb",))], voice_owner, "w1"),
    ("N5.5 the second key binds, the first key removed", VB + [vbind("w2", ("a3",)), vev("w1", ("w2", "w3"))], voice_owner, "w1"),
    ("N5.6 the second key binds after the first's removal, naming it", VB + [vev("w1", ("w2", "w3")), vbind("w2", ("e",))],
     voice_owner, "w1"),
    ("N5.7 the second key removed, its binding beside the removal: nobody's",
     VB + [vbind("w2", ("a3",)), vev("w2", ("w1", "w3"))], voice_owner, None),
    ("N5.8 the second key removed first, then binds naming nothing: nobody's", VB + [vev("w2", ("w1", "w3")), vbind("w2")],
     voice_owner, None),
    ("N5.9 the second key removed first, then binds naming only its old place: nobody's",
     VB + [vev("w2", ("w1", "w3")), vbind("w2", ("a3",))], voice_owner, None),
    ("N5.10 the removal has the removed key's binding in its past: it stands",
     VB + [vbind("w2", ("a3",)), vev("w2", ("w1", "w3"), ("nb",))], voice_owner, "w1"),
    ("N5.11 an agent's voice (its first record says agent) owns nothing, whatever its keys",
     [dict(V, identity=("agent",)), a2, a3, vbind("w1")], voice_owner, None),
    ("N5.11b a person's voice whose first key has a separate agent record that the binding does not name: the voice owns (the kind of a key is "
     "asked of the row that places it)", VB + [ST.offer("rag", "w1", "w1", "registered", "w1", "self", identity=("agent",)), vbind("w1")], voice_owner, "w1"),
]

# N6: a person whose first key revoked itself (D12, row 7): the person is still there through its other devices; the
# statement key that revoked itself states no more from its moment on (none stated: all its own acts are void)
LAST = ("S1", "a1b", "a1c")


def rk(i, k, ra, names=()):
    return CK.row(i, "revoke", k, tuple(names), key=k, ra=ra)


def at(t):
    return Reader("owner", t)


PEOPLE = [S1, P1B, P1C]
for t in (7, 12, None):
    for ra in (12, None):
        void = ra is None or (t is not None and t >= ra) or t is None
        lab = "at %s, revoked_after %s: " % (t, ra)
        PERSONS += [
            ("N6.1 %sp1 bound, then p1 revoked itself, the revocation not naming it" % lab,
             PEOPLE + [bind("p1", LAST), rk("r1", "p1", ra, LAST)], at(t), True, None if void else "p1"),
            ("N6.2 %sp1 revoked itself, then p1b binds for p1, the revocation named" % lab,
             PEOPLE + [rk("r1", "p1", ra, LAST), bind("p1b", LAST + ("r1",))], at(t), True, "p1"),
            ("N6.3 %sthe same, the revocation not named" % lab,
             PEOPLE + [rk("r1", "p1", ra, LAST), bind("p1b", LAST)], at(t), True, "p1"),
            ("N6.4 %sp1b bound, then p1b revoked itself" % lab,
             # the revocation has the binding in its past and states a moment: the binding was stated before it and stands (CC 2.4.1.1,
             # ruled 2026-12-17); one stating no moment voids it
             PEOPLE + [bind("p1b", LAST), rk("r1", "p1b", ra, LAST + ("nb",))], at(t), True, None if ra is None else "p1"),
        ]
PERSONS += [
    ("N6.5 a lone key that revoked itself leaves no person", [bind("p1", ("S1",)), rk("r1", "p1", None, ("S1",))], at(None), True, None),
    ("N6.6 a binding by a removed device that the removal does not reach, the device its own author: nobody's",
     R3 + [bind("p1b", ("S1",), author="p1b")], owner, True, None),
]
# the room: a voice whose first key revoked itself, or whose keys all ended
rkv = lambda i, k, n: CK.row(i, "revoke", k, tuple(n), key=k, ra=None)
ROOMS += [
    ("N5.12 the first key revoked itself, the binding by the second key: the voice's other keys still own",
     VB + [vbind("w2", ("a3",)), rkv("r1", "w1", ("a3",))],
     voice_owner, "w1"),
    ("N5.12b the binding by the first key, which then revoked itself, no moment stated: void until a live key signs it again",
     VB + [vbind("w1", ("a3",)), rkv("r1", "w1", ("a3",))], voice_owner, None),
    ("N5.13 the first key evicted, the other two revoked themselves: no live key left, it owns nothing",
     VB + [vbind("w1", ("a3",)), vev("w1", ("w2", "w3"), ("nb",)), rkv("r2", "w2", ("a3", "e")), rkv("r3", "w3", ("a3", "e"))],
     voice_owner, None),
    ("N5.14 the same with one of the two still live: it owns",
     VB + [vbind("w1", ("a3",)), vev("w1", ("w2", "w3"), ("nb",)), rkv("r2", "w2", ("a3", "e"))], voice_owner, "w1"),
    ("N5.15 every key revoked itself: nothing",
     VB + [vbind("w1", ("a3",)), rkv("r1", "w1", ("a3",)), rkv("r2", "w2", ("a3",)), rkv("r3", "w3", ("a3",))], voice_owner, None),
]
# the room: a first room key that says it is an agent's after the voice was founded, on its list still or taken off it. A voice whose first record
# has no such word in its own past stays a person's voice (KEY_KIND.md 5d): its keys keep their nodes
# (each binding names the voice's first record, which is the first room key's own record: seat.present then gives that key no other record, and
# the voice owns by the room keys' own route, as a host's rows have it)
vag = lambda n=(): ST.offer("rag", "w1", "w1", "registered", "w1", "self", tuple(n), identity=("agent",))
ROOMS += [
    ("N5.16 the second key binds, the first key is removed and then says it is an agent's, naming the removal: the voice's other keys own",
     VB + [vbind("w2", ("a3", "V")), vev("w1", ("w2", "w3")), vag(("e",))], voice_owner, "w1"),
    ("N5.17 the same, the record naming nothing", VB + [vbind("w2", ("a3", "V")), vev("w1", ("w2", "w3")), vag()], voice_owner, "w1"),
    ("N5.18 the first key binds, is removed with the binding in the past, then says it is an agent's: the voice's other keys own",
     VB + [vbind("w1", ("V",)), vev("w1", ("w2", "w3"), ("nb",)), vag(("e",))], voice_owner, "w1"),
    ("N5.19 a first key still on the list says it is an agent's, and the second key binds: the voice was founded as a person's, and owns",
     VB + [vag(), vbind("w2", ("a3",))], voice_owner, "w1"),
]


def run(extra=()):
    out = []
    for n, rows, get, pres, want in PERSONS:
        out.append((n, read(rows, get, pres), {want}))
    for n, rows, get, want in ROOMS:
        out.append((n, read(rows, get, False), {want}))
    return out


def fixture(with_refs):
    """The fixture `node_claims.json`: each case's rows, what is asked and the answer, for the crate's differential test. The
    rows of a room case state no registration (`present` false: a voice's room keys own by their own route)."""
    out = []
    for n, rows, get, pres, want in PERSONS:
        out.append((n, rows, get, pres, want))
    for n, rows, get, want in ROOMS:
        out.append((n, rows, get, False, want))
    cases = []
    for n, rows, get, pres, want in out:
        refs = {}
        w = list(want) if isinstance(want, tuple) else want
        rows = ST.present(rows) if pres else rows         # the rows the owner rule needs (seat.present)
        # a person's genesis record says `user`: the founding row of its list is its registration (CC 3.2)
        rows = [dict(r, identity=tuple(r.get("identity") or ()) + ("user",)) if pres and ST.founds_itself(r) and r.get("scope") == "self"
                and "user" not in (r.get("identity") or ()) else r for r in rows]
        cases.append({"name": n, "rows": with_refs(rows, refs), "refs": refs, "kind": get.kind, "t": get.t, "present": pres,
                      "want": w})
    return {"cases": cases}


def problems():
    return ["%s: got %s, want %s" % (n, sorted(map(str, g)), sorted(map(str, w))) for n, g, w in run() if g != w]


PLANTS = ["stranger_evicts", "binding_key_end_by_now", "binding_end_past_only", "act_link_in_past_only", "act_end_unreached_unread", "binding_link_in_past_only", "owner_revoked_link_in_past_only",
          "binding_withdraw_ungated_in_rule", "links_unread", "act_link_unwired", "owner_voice_first_key_only", "person_live_first_key_only", "owner_agent_room_key"]


def main():
    bad = problems()
    for p in bad:
        print("DIFF", p)
    base = [sorted(map(str, g)) for _, g, _ in run()]
    caught = 0
    for m in PLANTS:
        ST.MUT.add(m)
        try:
            moved = [n for (n, g, _), b in zip(run(), base) if sorted(map(str, g)) != b]
        finally:
            ST.MUT.discard(m)
        caught += bool(moved)
        print("  plant %-34s %s" % (m, "caught (%s)" % moved[0][:40] if moved else "NOT CAUGHT"))
    n = len(PERSONS) + len(ROOMS)
    print("RESULT: %d problems: %d cases, %d of %d planted breaks caught" % (len(bad), n, caught, len(PLANTS)))
    return 1 if bad or caught != len(PLANTS) else 0


if __name__ == "__main__":
    sys.exit(main())
