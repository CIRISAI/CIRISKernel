#!/usr/bin/env python3
"""An agent's row and its owner's self (AGENT_KEYS.md part 3; derived 2027-01-02, CIRISConstitution#338): a row of an agent placed at `self` is placed in the self of the owner whose
binding is in the row's own past, never a later owner's, and once that binding has ended the agent's key is no longer among those the row is for. The owner is asked of the seat
model (`seat.agent_owner_at_row`, which asks `agent_keys_at_row` who a key signs as at the row), the audience of `audience.place` from the fact the row states (`agent_owner`).
What the agent's node does with copies it holds is not said, and nothing here concludes on it.

Each case: rows of the seat model (check_agent_keys.py's vocabulary), the row asked (`x`), the owner the seat model gives, and the audience `place` gives. Every case in every order
of its rows. Planted breaks: seat.py's agent_owner_past_unread, agent_owner_two_unread, agent_owner_end_in_past_unread; audience.py's agent_owner_unread, agent_end_unread,
agent_owner_person_unread.

    python3 -I check_agent_owner_row.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_agent_keys as C  # noqa: E402
import check_agent_keys_seat as CS  # noqa: E402
import seat as ST  # noqa: E402
import audience as AU  # noqa: E402

R, x, unbind, add, bind, rec = C.R, C.x, C.unbind, C.add, C.bind, C.rec
# the owners' person: o and its device o2 are one person `P`; n is another person; the agent's own key has none
VOICE = {"o": "P", "o2": "P", "n": "N"}
KEYS = {"P": {"o", "o2"}, "N": {"n"}}
PERSON = AU.Persons(lambda k: VOICE.get(k), lambda p: KEYS.get(p, set()))
ROSTER = lambda room: set()
SELF_FAMILY = "stream:head"


def row_of(rows, who="x"):
    """The audience row for `who`: a row of the family `self`-placed, with the fact the seat model gives."""
    P = CS.seat_rows(rows)
    q = next(r for r in rows if r["id"] == who)
    ao = ST.agent_owner_at_row(P, who, C.M.person)
    r = {"id": who, "family": "chat:general", "scope": "self", "signer": q["by"], "room": None, "named": [], "names": list(q.get("names", ())), "concluded": True}
    if ao is not None: r["agent_owner"] = ao
    return r, ao


def asked(rows, who="x"):
    r, ao = row_of(rows, who)
    pl = AU.place(r, ROSTER, PERSON)
    return ao, (pl[2] if pl[0] == "placed" else pl)


A_ROW = lambda by="a", *names: x("x", "t", *names, by=by)
FIRST = [C.RA, C.T]
N2 = bind("n2", "n", names=("ra", "ub"))                       # the new owner's binding, after the old one's end
UB = unbind("ub", "o", "t", "x")                                # the old owner's withdrawal, with the row in its past
UBL = unbind("ub", "o", "t")                                    # the same, beside the row
CASES = [
    ("the agent's own row under a standing binding: the owner's self, its person's keys and the agent", FIRST + [A_ROW()], ("o", False), {"a", "o", "o2"}),
    ("no binding in the row's past: as before, the signer alone", FIRST + [x("x", "ra", by="a")], None, {"a"}),
    ("the binding's end is held beside the row: the agent's key is no longer among those the row is for", FIRST + [A_ROW(), UBL], ("o", True), {"o", "o2"}),
    ("the binding's end has the row in its past: the same", FIRST + [A_ROW(), UB], ("o", True), {"o", "o2"}),
    ("the binding's end is in the row's own past: no owner stands there, the signer alone", FIRST + [UBL, x("x", "ra", "ub", by="a")], None, {"a"}),
    ("a new owner binds after the end: the row stays in the former owner's self, the new owner is not in its audience",
     FIRST + [A_ROW(), UB, N2], ("o", True), {"o", "o2"}),
    ("an added key signs the row, its add in the row's past: the agent's row", FIRST + [C.D, x("x", "d", "t")], ("o", False), {"k", "o", "o2"}),
    ("an added key signs it, its add not in the row's past: nobody's agent", FIRST + [C.D, x("x", "t")], None, {"k"}),
    ("two owners' bindings in the row's past: the agent has no owner there", FIRST + [bind("t2", "n", names=("ra",)), x("x", "t", "t2", by="a")], None, {"a"}),
    ("the binding lacks the agent's cosign: no owner", [C.RA, bind("t", "o", cosign=False), A_ROW()], None, {"a"}),
    ("a key that is no agent's signs: as before", FIRST + [x("x", "t", by="z")], None, {"z"}),
]


# Which nodes the row still reaches (AGENT_KEYS.md part 4): `audience.receives` over the audience above, the one reading of whether a node gets a row. The nodes: the former
# owner's (`nf`, live owner `o`), the new owner's (`nn`, live owner `n`), and the agent's own (`na`, live owner `a`). One want per case, in the order of CASES.
NODES = {"nf": "o", "nn": "n", "na": "a"}
NODE_WANT = [
    {"nf": True, "nn": False, "na": True},      # the standing binding: the owner's nodes and the agent's
    {"nf": False, "nn": False, "na": True},     # no binding: the signer's own
    {"nf": True, "nn": False, "na": False},     # the end held beside the row: the agent's node no longer gets it
    {"nf": True, "nn": False, "na": False},
    {"nf": False, "nn": False, "na": True},
    {"nf": True, "nn": False, "na": False},     # a new owner binds after the end: the new owner's nodes never get the former owner's row
    {"nf": True, "nn": False, "na": False},     # an added key's row: the agent's first key's node is not the row's signer
    {"nf": False, "nn": False, "na": False},
    {"nf": False, "nn": False, "na": True},
    {"nf": False, "nn": False, "na": True},
    {"nf": False, "nn": False, "na": False},
]
assert len(NODE_WANT) == len(CASES)


def reaches(aud, node):
    return AU.receives(aud, node, PERSON, NODES[node])


def problems():
    bad = []
    for name, rows, want_owner, want_aud in CASES:
        for order in [rows, rows[::-1], rows[1:] + rows[:1]]:
            ao, aud = asked(order)
            if ao != want_owner: bad.append((name, "owner", ao, want_owner))
            if aud != frozenset(want_aud): bad.append((name, "audience", aud, frozenset(want_aud)))
            if isinstance(aud, frozenset):
                for node, w in NODE_WANT[[c[0] for c in CASES].index(name)].items():
                    if reaches(aud, node) != w: bad.append((name, "node " + node, reaches(aud, node), w))
    return bad


PLANTS = (ST, ("agent_owner_past_unread", "agent_owner_two_unread", "agent_owner_end_in_past_unread")), (AU, ("agent_owner_unread", "agent_end_unread", "agent_owner_person_unread"))


def fixture(with_refs):
    assert not problems()
    out = []
    for name, rows, want_owner, want_aud in CASES:
        P = CS.seat_rows(rows)
        refs = {}
        out.append({"name": name, "rows": CS.stated(with_refs(P, refs)), "refs": refs, "ask": "x", "owner": list(want_owner) if want_owner else None,
                    "audience": sorted(want_aud), "nodes": NODE_WANT[len(out)]})
    return {"source": "models/causal_kernel/check_agent_owner_row.py", "node_owners": NODES, "cases": out}


def main():
    bad = problems()
    for b in bad[:20]: print("DIFF", b)
    missed = n = 0
    for mod, names in PLANTS:
        for p in names:
            n += 1
            mod.MUT.add(p)
            try: hit = problems()
            finally: mod.MUT.discard(p)
            print("  plant %-28s %s" % (p, "caught: " + hit[0][0] if hit else "NOT CAUGHT"))
            missed += not hit
    print("RESULT: %s: %d cases in 3 orders, %d of %d planted breaks caught" % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES), n - missed, n))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
