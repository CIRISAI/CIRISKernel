#!/usr/bin/env python3
"""
check_held_answer.py: the five namings that make no row wait, and "is this row kept" over the rows a host has stored (HELD.md; CC 2.7.3).

Part 1. NAMINGS: for a row and an id it names, whether the id is a parent (window.parents_of, which asks window.naming_is_parent, the one
        reading): each of the five namings alone, each with a second role that makes it a parent again, and the same role on a row of
        another kind.
Part 2. CASES: kept_of for a row over a store: the five namings with the named row not stored (kept), a parent not stored (waits), a stored parent
        whose own parent is not stored (waits on the deeper id), two scenes a store asked for, the bound, a ring of names.
Part 3. The answer equals layer 1 (causal_kernel.kept) over the same rows, for every row of every case, in every arrival order (layer 1 reads no
        order; the orders are asked so that a reading that did would show).
Part 4. Plants (window.MUT and held_answer.MUT), each of which must change a case.

`fixture()` is what the crate replays (tests/held_answer.rs).
    python3 -I -B check_held_answer.py      exit 1 on any difference or uncaught plant
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402,F401  (sets the model's lock lists before window is read)
import window as WN  # noqa: E402
import held_answer as HA  # noqa: E402

CK = ST.CK


def R(i, kind, names=(), **kw):
    """A row as the wire carries it: `names` holds every id the row names under any role."""
    return CK.row(i, kind, "k", tuple(names), **kw)


X = R("x", "note")
# ---- Part 1: (name, row, id, is a parent)
NAMINGS = [
    # naming 1: prev and further_prev on a content row
    ("a content row's predecessor (prev): no parent", R("r", "note", ("x",), content_prev=("x",)), "x", False),
    ("a content row's two predecessors (prev, further_prev): the second is no parent", R("r", "note", ("w", "x"), content_prev=("w", "x")), "x", False),
    ("a predecessor a content row also names as its target: a parent", R("r", "note", ("x",), content_prev=("x",), target="x"), "x", True),
    ("a predecessor a content row also names as a head: a parent", R("r", "note", ("x",), content_prev=("x",), head=("x",)), "x", True),
    ("a row that is no content row names a predecessor: a parent", R("r", "version", ("x",)), "x", True),
    # naming 2: trusted_through on a row that ends a seat, a key revocation or a keeps row
    ("a removal from a room's seat holds a row good: no parent", R("r", "unseat", ("x",), scope="member", tt=("x",)), "x", False),
    ("a removal from a device list holds a row good: no parent", R("r", "unseat", ("x",), scope="self", tt=("x",)), "x", False),
    ("a resignation holds a row good: no parent", R("r", "withdraw", ("x",), resigns=True, tt=("x",)), "x", False),
    ("a key revocation holds a row good: no parent", R("r", "revoke", ("x",), tt=("x",), key="k"), "x", False),
    ("a keeps row's tip: no parent", R("r", "keeps", ("x",), tt=("x",)), "x", False),
    ("a row a host says ends a seat holds a row good: no parent", R("r", "note", ("x",), ends_or_keeps=True, tt=("x",)), "x", False),
    ("a trusted row a removal also names as a head: a parent", R("r", "unseat", ("x",), scope="member", tt=("x",), head=("x",)), "x", True),
    ("a trusted row a removal also names as its target: a parent", R("r", "unseat", ("x",), scope="member", tt=("x",), target="x"), "x", True),
    ("trusted_through on a row that ends nothing: a parent", R("r", "note", ("x",), tt=("x",)), "x", True),
    # naming 3: also.cites on a held row
    ("a held row of a window cites a row: no parent", R("r", "receipt", ("x",), cites=("x",)), "x", False),
    ("a cited row a held row also names as the row it is of: a parent", R("r", "receipt", ("x",), cites=("x",), of="x"), "x", True),
    ("cites on a row that is no held row: a parent", R("r", "note", ("x",), cites=("x",)), "x", True),
    ("a keeps row cites the end it extends: a parent", R("r", "keeps", ("x", "t"), cites=("x",), tt=("t",)), "x", True),
    ("a removal names a row as trusted and cites it: a parent", R("r", "unseat", ("x",), scope="self", tt=("x",), cites=("x",)), "x", True),
    # naming 4: head on an identity:occurrence placed wider than a family or a room
    ("a wide occurrence's head: no parent", R("r", "occurrence", ("x",), occ_head="x"), "x", False),
    ("a wide occurrence's further head: a parent", R("r", "occurrence", ("h", "x"), occ_head="h", head=("h", "x")), "x", True),
    ("a wide occurrence names its head as its target too: a parent", R("r", "occurrence", ("x",), occ_head="x", target="x"), "x", True),
    ("a head on any other row: a parent", R("r", "note", ("x",), head=("x",)), "x", True),
    # naming 5: answers on a content row
    ("a reply's message: no parent", R("r", "note", ("x",), replies_to="x"), "x", False),
    ("a reaction's message: no parent", R("r", "reaction", ("x",), replies_to="x"), "x", False),
    ("a reply that names its message as a head too: a parent", R("r", "note", ("x",), replies_to="x", head=("x",)), "x", True),
    ("a reply that is also a revision: neither the message nor the earlier version is a parent", R("r", "note", ("m", "x"), replies_to="m", content_prev=("x",)), "x", False),
    ("a reply's other name: a parent", R("r", "note", ("m", "x"), replies_to="m"), "x", True),
    # a landing's every name is a parent
    ("a landing names a cited row: a parent", R("r", "landing", ("x",), cites=("x",), tt=("x",)), "x", True),
]


def naming_problems():
    out = []
    for name, row, i, want in NAMINGS:
        got = i in WN.parents_of(row)
        if got != want:
            out.append("%s: parent %r, expected %r" % (name, got, want))
    return out, len(NAMINGS)


# ---- Part 2: (name, stored rows, the row asked, bound, want)
BIG = 1000
M, C = R("m", "note"), R("c", "receipt", ("m",), receipt="m")
F = R("f", "file", ("c",), head=("c",))
F1 = R("f1", "file")
F2 = R("f2", "file", ("f1",), content_prev=("f1",))
CHAIN = [R("a1", "note"), R("a2", "note", ("a1",)), R("a3", "note", ("a2",)), R("a4", "note", ("a3",))]
DEEP = [R("d1", "note", ("b1", "zz")), R("b1", "note", ("aa",)), R("d2", "note", ("d1",))]
RING = [R("p", "note", ("q",)), R("q", "note", ("p",)), R("s", "note", ("q",))]
CASES = [
    ("a row that names nothing is kept", [X], X, BIG, ("kept",)),
    ("a row whose parent is stored is kept", [X, R("r", "note", ("x",))], R("r", "note", ("x",)), BIG, ("kept",)),
    ("a row whose parent is not stored waits on it", [], R("r", "note", ("x",)), BIG, ("waits", "x")),
    ("a store's scene: a file row names a held row whose request is not stored: the file row waits on the request", [C], F, BIG, ("waits", "m")),
    ("the same once the request is stored: kept", [C, M], F, BIG, ("kept",)),
    ("a store's scene: a revised file whose earlier version is not stored does not wait", [], F2, BIG, ("kept",)),
    ("the same with the earlier version stored: kept", [F1], F2, BIG, ("kept",)),
    ("the least id lacking is named, at any depth", DEEP, DEEP[2], BIG, ("waits", "aa")),
    ("a chain read whole inside the bound", CHAIN, CHAIN[3], 3, ("kept",)),
    ("a chain longer than the bound: the host waits", CHAIN, CHAIN[3], 2, ("bound",)),
    ("a bound of nothing on a row that names nothing: kept", [], X, 0, ("kept",)),
    ("a bound of nothing on a row whose parent is stored: the host waits", [X], R("r", "note", ("x",)), 0, ("bound",)),
    ("a bound of nothing on a row whose parent is not stored: it waits on it", [], R("r", "note", ("x",)), 0, ("waits", "x")),
    ("rows that name each other in a ring are never kept", RING, RING[0], BIG, ("waits", "p")),
    ("a row behind a ring is never kept", RING, RING[2], BIG, ("waits", "p")),
] + [("kept without the named row: " + n, [], row, BIG, ("kept",)) for n, row, i, want in NAMINGS if not want and len(row["names"]) == 1] \
  + [("waits on the named row: " + n, [], row, BIG, ("waits", "x")) for n, row, i, want in NAMINGS if want and len(row["names"]) == 1]


def enc(a):
    return list(a)


def case_problems():
    out, n = [], 0
    for name, stored, row, bound, want in CASES:
        by = {r["id"]: r for r in stored}
        n += 1
        got = HA.kept_of(row, by.get, bound)
        if got != want:
            out.append("%s: %r, expected %r" % (name, got, want))
    return out, n


def layer_problems():
    """Part 3: kept_of says `kept` for a row exactly where layer 1 keeps it among the stored rows and the row itself."""
    out, n = [], 0
    for name, stored, row, bound, want in CASES:
        rows = stored + ([row] if all(r["id"] != row["id"] for r in stored) else [])
        by = {r["id"]: r for r in stored}
        for o in list(itertools.permutations(rows))[:24]:
            kept = {r["id"] for r in CK.kept(list(o))}
            for r in rows:
                n += 1
                got = HA.kept_of(r, by.get, BIG)
                if (got == ("kept",)) != (r["id"] in kept):
                    out.append("%s: row %s: kept_of %r, layer 1 keeps it: %r" % (name, r["id"], got, r["id"] in kept)); break
    return out, n


# ---- Part 5: a rule that reads a named row THROUGH THE PAST reads less once the name is no parent (CC 2.7.3: "not in the past of the row that
# names it, whether the reader holds it or not"). What an end of a key reaches (seat.end_reaches_in, R3 of PERSONS_AND_DEVICES.md) is the rows in
# the end's past, and the rows it names in `trusted_through` with what is in THEIR past. A trusted content row's earlier version is in its past
# only where the row names it as a parent: a row type that states `content_prev` states that it is not, and the end then reaches the tip alone.
# "A producer names beside it the rows behind it that it holds good" (rc26). (name, rows, end, row asked, reached)
T1 = R("t1", "note")
REACH = [
    ("an end holds a tip good: the tip is reached", [T1, R("t", "note", ("t1",)), R("e", "revoke", ("t",), tt=("t",), key="k")], "e", "t", True),
    ("the tip's earlier version, named as a parent (no content facts stated): reached through the tip's past",
     [T1, R("t", "note", ("t1",)), R("e", "revoke", ("t",), tt=("t",), key="k")], "e", "t1", True),
    ("the tip's earlier version, named under prev on a content row: not in the tip's past, so not reached",
     [T1, R("t", "note", ("t1",), content_prev=("t1",)), R("e", "revoke", ("t",), tt=("t",), key="k")], "e", "t1", False),
    ("the same, with the earlier version named by the end itself: reached",
     [T1, R("t", "note", ("t1",), content_prev=("t1",)), R("e", "revoke", ("t", "t1"), tt=("t", "t1"), key="k")], "e", "t1", True),
]


def reach_problems():
    out = []
    for name, rows, e, rid, want in REACH:
        by = {r["id"]: r for r in rows}
        past = lambda a, b: a in CK.ancestors(by, b)
        got = ST.end_reaches_in(by, past, by[e], rid, by[e]["tt"])
        if got != want:
            out.append("%s: reached %r, expected %r" % (name, got, want))
    return out, len(REACH)


def problems():
    a, n1 = naming_problems()
    b, n2 = case_problems()
    c, n3 = layer_problems()
    d, n4 = reach_problems()
    return a + b + c + d, n1 + n2 + n3 + n4


def fixture():
    return {"namings": [{"name": n, "row": row, "id": i, "parent": want} for n, row, i, want in NAMINGS],
            "cases": [{"name": n, "stored": stored, "row": row, "bound": bound, "want": enc(want)} for n, stored, row, bound, want in CASES]}


WINDOW_PLANTS = ("prev_is_parent", "answers_is_parent", "trusted_is_parent", "cites_is_parent", "occurrence_head_is_parent", "any_role_exempts",
                 "list_ends_only", "cites_on_every_row", "revoke_tt_waited", "references_are_parents")
OWN_PLANTS = ("one_step_only", "every_name_walked", "first_lack", "bound_unread", "ring_kept")


def main():
    bad, n = problems()
    for b in bad[:20]:
        print("DIFF", b)
    missed = 0
    for mut, plants in ((WN.MUT, WINDOW_PLANTS), (HA.MUT, OWN_PLANTS)):
        for p in plants:
            mut.add(p)
            try:
                hit = naming_problems()[0] + case_problems()[0] + reach_problems()[0]
            finally:
                mut.discard(p)
            print("plant %-28s %s" % (p, "changes a case" if hit else "NOT CAUGHT"))
            missed += not hit
    ok = not bad and not missed
    print("RESULT: %s: %d checks, %d differences, %d of %d plants caught" % ("ok" if ok else "FAILED", n, len(bad), len(WINDOW_PLANTS) + len(OWN_PLANTS) - missed,
                                                                           len(WINDOW_PLANTS) + len(OWN_PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
