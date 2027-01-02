#!/usr/bin/env python3
"""
check_half_binding.py: what a node that has no owner binding in force has in a room, in an audience and in a count (CC 3.2; CC 5.2).

A binding the node has not cosigned is held and in force for nobody (owner voice alone, or the node's voice alone, in either arrival
order); a node with no binding at all is the same. In each such world:
    a. no room rule reads the node as its named owner's: the owner reads answer none, the node is on no roster, it is no person, a row
       reaching the node only through its owner is not for it (`copy` route, `blob` receive);
    b. an unowned node has no standing in any room of its own: it is a member, a voice of a count and in a room's audience only where an
       explicit signed act seats the node itself (a `member` seat the node accepted), and an `addressed` row that names it is its own;
    c. a node's voice alone holds no row for the named owner's audience: not held, not parked.
Each world is read in every arrival order of its rows. `fixture()` is the table for the crate (tests/half_binding.rs).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import blob as BL  # noqa: E402
import causal_kernel as CK  # noqa: E402
import copy_row as CP  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

MUT = set()
RULE = lambda r, P, past: True if "half_concludes" in MUT else ST.seat_rule(r, P, past)
F = ST.found("f", "a", ["a", "b"], {"moderate": ("a",)}, cosigners=("b",))
REG = ST.offer("areg", "a", "a", "registered", "a", "self", ())
AT = CK.row("at", "note", "x", ("f",), head=("f",))
AT_SEATED = CK.row("at", "note", "x", ("f", "sn"), head=("sn",))
FULL = ST.offer("bd", "N", "a", "owner", "N", "self", (), cosigners=("a",))
OWNER_ONLY = ST.offer("bd", "a", "a", "owner", "N", "self", ())
NODE_ONLY = ST.offer("bd", "N", "a", "owner", "N", "self", ())
SEATED = ST.offer("sn", "a", "N", "member", "f", "group", ("f",), head=("f",), cosigners=("N", "a", "b"))
# a row for the owner's own audience (self scope of a), a row of the room, and one addressed to the node
SELF_A = CP.row("sa", "file:1", signer="a", scope="self")
ROOM_B = CP.row("rb", "file:1", signer="b", scope="community", room="f", names=["f"])
TO_N = CP.row("tn", "identity:occurrence", signer="a", scope="addressed", named=["N"])
BIG = 20000
FILE_A = dict(BL.file_row("fa", "d1", signer="a", scope="self"))
# name, rows, expected: owner, members of f, N a person, then the route words for SELF_A, ROOM_B and TO_N, and the bytes of FILE_A
WORLDS = [
    ("both voices: the owner owns the node and its audience reaches it", [F, REG, AT, FULL], "a", False, "hold", "hold", "hold", "go"),
    ("the owner's voice alone: held, in force for nobody", [F, REG, AT, OWNER_ONLY], None, False, "not_audience", "not_audience", "hold",
     "not_audience"),
    ("the node's voice alone: held, in force for nobody, nothing is held for the named owner's audience", [F, REG, AT, NODE_ONLY], None,
     False, "not_audience", "not_audience", "hold", "not_audience"),
    ("no binding at all: no standing in any room", [F, REG, AT], None, False, "not_audience", "not_audience", "hold", "not_audience"),
    ("an explicit member seat the node accepted: a member of the room, and not its owner's audience", [F, REG, SEATED, AT_SEATED], None, True,
     "not_audience", "hold", "hold", "not_audience"),
]


def answers(rows):
    S = CK.concluded(CK.kept(list(rows)), RULE)
    owner = ST.live_owner(S, "N")
    m = ST.members_at_row(S, "at", "f") if "at" in S.by else ("wait", "at")
    members = sorted(m) if not isinstance(m, tuple) else list(m)
    person = ST.person_of(S, "at", "N") if S.C.get("at") else None
    W = {"me": "N", "owners": {"N": owner} if owner else {}, "roster": {"f": members}}
    lk = CP.link(attributed="a", size=BIG)
    route = lambda row: CP.route(row, "me", CP.link(), W)[0]
    bytes_ = BL.may_receive([FILE_A], [BL.cust("c9", holder="a", scope="self")], {"a"}, "d1", lk, W)[0]
    return owner, members, person, route(SELF_A), route(ROOM_B), route(TO_N), bytes_


def problems(plant=None):
    MUT.clear()
    if plant:
        MUT.add(plant)
    try:
        bad = []
        for name, rows, owner, member, sa, rb, tn, by in WORLDS:
            for order in (rows, rows[::-1]):
                got = answers(order)
                want = (owner, None, False, sa, rb, tn, by)
                g = (got[0], None, got[2] is not None, got[3], got[4], got[5], got[6])
                if g != want or ("N" in got[1]) != member:
                    bad.append("%s: got %r, want owner %r member %r %s" % (name, got, owner, member, want[3:]))
        return bad
    finally:
        MUT.clear()


def fixture(with_refs):
    cases = []
    for name, rows, owner, member, sa, rb, tn, by in WORLDS:
        refs = {}
        cases.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "owner": owner, "member": member,
                      "self_a": sa, "room_b": rb, "to_n": tn, "bytes": by,
                      "files": {"self_a": SELF_A, "room_b": ROOM_B, "to_n": TO_N, "file_a": FILE_A}})
    return {"source": "models/causal_kernel/check_half_binding.py", "cases": cases,
            "custody": [BL.cust("c9", holder="a", scope="self")]}


PLANTS = ("half_concludes",)


def main():
    bad = problems()
    caught = 0
    for p in PLANTS:
        h = problems(p)
        caught += bool(h)
        print("  plant %-16s %s" % (p, "caught by %d" % len(h) if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % p)
    for b in bad:
        print(b)
    print("RESULT: %s: %d worlds, each in two orders, %d of %d planted breaks caught"
          % ("ok" if not bad else "%d problems" % len(bad), len(WORLDS), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
