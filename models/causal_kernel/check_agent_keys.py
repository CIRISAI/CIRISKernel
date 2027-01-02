#!/usr/bin/env python3
"""AGENT_KEYS.md against agent_keys.py: named cases, every downward-closed or gapped set of the two-owner world, planted breaks."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import agent_keys as M  # noqa: E402

R = lambda i, kind, by, names=(), **kw: dict(id=i, kind=kind, by=by, names=tuple(names), **kw)
rec = lambda i="ra", a="a", says="agent": R(i, "rec", a, key=a, says=says)
bind = lambda i, o, a="a", names=("ra",), leaf="agent", by=None, cosign=True, **kw: R(i, "bind", by or o, names, agent=a, owner=o, leaf=leaf, cosign=cosign, **kw)
add = lambda i, by, b, k="k", a="a", names=(), cls="agent", own=True, head="ra", **kw: R(
    i, "add", by, (head, b) + tuple(names), agent=a, key=k, cls=cls, own=own, binding=b, head=head, **kw)
x = lambda i, *names, by="k", **kw: R(i, "x", by, names, **kw)
evict = lambda i, by, *names, k="k", a="a", tt=(): R(i, "evict", by, names, agent=a, key=k, tt=tt)
unbind = lambda i, by, b, *names: R(i, "unbind", by, (b,) + names, binding=b)
revoke = lambda i, by, k, *names, tt=(): R(i, "revoke", by, names, key=k, tt=tt)

A, NO = ("agent", "a"), ("no",)
W = lambda i: ("wait", i)
RA, T = rec(), bind("t", "o")
D = add("d", "o", "t")
BASE = [RA, T, D]
RB, U, E2 = rec("rb", "b"), bind("u", "p", "b", ("rb",)), add("e", "p", "u", a="b", head="rb")
N = bind("n", "n", names=("ra", "ub"))                                # the new owner's binding, after the old one's end
# (name, rows, the row asked, whose it is, the standing adds of k now or None for not asked)
CASES = [
    ("a row of the added key", BASE + [x("x", "d")], A, ("d",)),
    ("a binding of leaf node, the agent's record says agent", [RA, bind("t", "o", leaf="node"), D, x("x", "d")], A, ("d",)),
    ("added from another device of the owner", [RA, T, add("d", "o2", "t"), x("x", "d")], A, ("d",)),
    ("no add in the row's past", BASE + [x("x", "ra")], NO, ("d",)),
    ("the add is authored by the agent's own key", [RA, T, add("d", "a", "t"), x("x", "d")], NO, ()),
    ("another class", [RA, T, add("d", "o", "t", cls="phone"), x("x", "d")], NO, ()),
    ("no class", [RA, T, add("d", "o", "t", cls=None), x("x", "d")], NO, ()),
    ("no statement by the added key", [RA, T, add("d", "o", "t", own=False), x("x", "d")], NO, ()),
    ("the binding lacks the agent's cosign: waits", [RA, bind("t", "o", cosign=False), D, x("x", "d")], W("t"), ()),
    ("the binding is not held: waits", [RA, D, x("x", "d")], W("t"), ()),
    ("the binding is held, lacks the agent's cosign, and the add does not name it: no wait", [RA, bind("t", "o", cosign=False), R("d", "add", "o", ("ra",), agent="a", key="k", cls="agent", own=True, binding="t", head="ra"), x("x", "d")], NO, ()),
    ("the add is not held: waits", [RA, T, x("x", "d")], W("d"), ()),
    ("the identity's own word is node alone", [rec(says="node"), bind("t", "o", leaf="node"), D, x("x", "d")], NO, ()),
    # K5: the first key's end
    ("the owner revokes the first key, under the binding: the added key goes on", BASE + [revoke("v", "o", "a", "t"), x("x", "d")], A, ("d",)),
    ("the first key revokes itself, naming the binding", BASE + [revoke("v", "a", "a", "ra", tt=("t",)), x("x", "d")], A, ("d",)),
    ("the first key revokes itself, naming nothing: the binding falls", BASE + [revoke("v", "a", "a", "ra"), x("x", "d")], NO, ()),
    # K4 to K7
    ("the added key revoked itself, the row named good", BASE + [x("x", "d"), revoke("v", "k", "k", "d", tt=("x",))], A, ()),
    ("the added key revoked itself, the row not reached", BASE + [x("x", "d"), revoke("v", "k", "k", "d")], NO, ()),
    ("a new owner: the row is in the past of the old binding's end", BASE + [x("x", "d"), unbind("ub", "o", "t", "x")], A, ()),
    ("a new owner: the row is concurrent with that end", BASE + [x("x", "d"), unbind("ub", "o", "t")], NO, ()),
    ("a new owner has added the key: a row between the end and the add never counts",
     BASE + [unbind("ub", "o", "t"), N, add("d2", "n", "n"), x("x", "d", "ub")], NO, ("d2",)),
    ("a new owner has added the key: a row on the new add", BASE + [unbind("ub", "o", "t"), N, add("d2", "n", "n"), x("x", "d2")], A, ("d2",)),
    ("the same owner binds again: the old add is ended", BASE + [unbind("ub", "o", "t"), bind("t2", "o", names=("ra", "ub")), x("x", "d", "t2")], NO, ()),
    ("a second binding of the same owner changes nothing", BASE + [bind("t2", "o", names=("ra", "t")), x("x", "d", "t2")], A, ("d",)),
    ("evicted, the row named good", BASE + [x("x", "d"), evict("ev", "o", "d", tt=("x",))], A, ()),
    ("evicted, the row not reached", BASE + [x("x", "d"), evict("ev", "o", "d")], NO, ()),
    ("an eviction by somebody who is no owner", BASE + [x("x", "d"), evict("ev", "z", "d")], A, ("d",)),
    ("evicted and added again: a row on the new add", BASE + [evict("ev", "o", "d"), add("d2", "o", "t", names=("ev",)), x("x", "d2")], A, ("d2",)),
    ("evicted and added again: a row between", BASE + [evict("ev", "o", "d"), add("d2", "o", "t", names=("ev",)), x("x", "d", "ev")], NO, ("d2",)),
    ("an add and an eviction, neither in the other's past", BASE + [evict("ev", "o", "t"), x("x", "d")], NO, ()),
    ("the owner's device that signed the add is ended and the end does not reach the add",
     [RA, T, add("d", "o2", "t"), revoke("v", "o2", "o2", "t"), x("x", "d")], NO, ()),
    # terms
    ("the add's term: a row before it", [RA, T, add("d", "o", "t", until=5), x("x", "d", at=4)], A, ("d",)),
    ("the add's term: a row at it", [RA, T, add("d", "o", "t", until=5), x("x", "d", at=5)], NO, ("d",)),
    ("the binding's stated end", [RA, bind("t", "o", until=5), D, x("x", "d", at=6)], NO, ("d",)),
    # K8: two agents
    ("two agents, both adds in the row's past", BASE + [RB, U, E2, x("x", "d", "e")], NO, ()),
    ("two agents, one add only in the row's past", BASE + [RB, U, E2, x("x", "d")], A, ()),
    ("two agents, the second's add ended in the row's past", BASE + [RB, U, E2, evict("ev", "p", "e", a="b"), x("x", "d", "ev")], A, ("d",)),
    ("two adds of one agent that do not know of each other: both named", BASE + [add("d2", "o", "t"), x("x", "d")], A, ("d", "d2")),
    ("an add that has the first in its past: the newer is named", BASE + [add("d2", "o", "t", names=("d",)), x("x", "d2")], A, ("d2",)),
]

# K13: z holds the first key too, cosigns a binding of its own and adds a key of its own
Z = bind("r", "z")
DZ = add("dz", "z", "r", k="kz")
XZ = x("xz", "dz", by="kz")
XT = x("x", "d")
WORLD = BASE + [XT, Z, DZ, XZ]
OWN = revoke("vo", "o", "a", "t")                                     # the owner's revocation, under its binding
RIVAL = revoke("vz", "z", "a", "r")                                   # the same act under the other binding
SELF = revoke("va", "a", "a", "ra", tt=("r",))                        # the first key's own, naming the other binding
TWO = [
    ("before the repair both adds count", WORLD, A, A),
    ("an add that has both bindings in its past adds nothing", BASE + [XT, Z, add("dz", "z", "r", k="kz", names=("t",)), XZ], A, NO),
    ("the owner's revocation: the other binding and its adds fall, the owner's stand", WORLD + [OWN], A, NO),
    ("only the other side's revocation: the owner's fall", WORLD + [RIVAL], NO, A),
    ("the first key's own revocation, naming the other binding: the owner's fall", WORLD + [SELF], NO, A),
    ("the owner's revocation beside the first key's own: nothing is left", WORLD + [OWN, SELF], NO, NO),
    ("the owner's revocation beside the other side's: nothing is left", WORLD + [OWN, RIVAL], NO, NO),
]


def asked(rows, who="x"):
    S = M.Held(rows)
    return M.counts(S, S.by[who])


def problems():
    bad = []
    for name, rows, want, now in CASES:
        got = asked(rows)
        if got != want: bad.append((name, got, want))
        got = M.live(M.Held(rows), "k")
        if now is not None and got != now: bad.append((name + " (now)", got, now))
    for name, rows, wt, wz in TWO:
        got = (asked(rows), asked(rows, "xz"))
        if got != (wt, wz): bad.append((name, got, (wt, wz)))
    if M.live(M.Held([RA, T, add("d", "o", "t", until=5)]), "k", 5): bad.append(("the add's term has passed", "live", "not"))
    S = M.Held(BASE + [OWN])
    if M.first_live(S, "a") or not M.live(S, "k"): bad.append(("the first key ended, the added one live", None, None))
    # with the owner's revocation held no row on the other binding counts and no key added under it is live, whatever else is held; and an
    # answer "agent" for a row on the owner's binding is lost only to an end that does not reach that binding
    allr, n = WORLD + [OWN, RIVAL, SELF], 0
    for m in range(1 << len(allr)):
        rows = [r for i, r in enumerate(allr) if m >> i & 1]
        ids = {r["id"] for r in rows}
        n += 1
        S = M.Held(rows)
        if {"vo", "t", "xz"} <= ids and M.counts(S, XZ)[0] == "agent": bad.append(("after the repair the other add counts", sorted(ids), None))
        if {"vo", "t"} <= ids and M.live(S, "kz"): bad.append(("after the repair the other key is live", sorted(ids), None))
        if {"ra", "t", "d", "x"} <= ids:
            fell = bool(ids & {"va"}) or {"vz", "r"} <= ids
            if (M.counts(S, XT) == A) == fell: bad.append(("the owner's add", sorted(ids), M.counts(S, XT)))
    return bad, n


PLANTS = ("tt_unread", "first_key_end_unread", "class_unread", "statement_unread", "any_author", "two_owners_unread", "ends_in_past_only",
          "terms_unread", "add_beside", "two_agents_unread", "binding_past_unread", "add_signer_end_unread", "evict_past_unread",
          "standing_unread", "live_ends_unread", "live_two_agents_unread")


def main():
    bad, n = problems()
    for b in bad[:20]: print("DIFF", b)
    missed = 0
    for p in PLANTS:
        M.MUT.add(p)
        try: hit = problems()[0]
        finally: M.MUT.discard(p)
        print("  plant %-22s %s" % (p, "caught: " + str(hit[0][0]) if hit else "NOT CAUGHT"))
        missed += not hit
    print("RESULT: %s: %d cases, %d sets of the two-owner world, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES) + len(TWO) + 2, n, len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
