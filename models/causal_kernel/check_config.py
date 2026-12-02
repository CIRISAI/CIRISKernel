#!/usr/bin/env python3
"""
check_config.py: a config key is a slot (config.py; rust `config::config_value`; CC 2.7.7 as ruled 2026-12-01).

The cases: a linear chain; concurrent nodes (contested; agreeing, one value); a concurrent owner and node that undo each
other (the owner settles by the removal test, rule 5) and that do not (contested: no rank); a later row naming both, by
either signer, deciding (rule 3) and a deciding row's pick; the node's withdrawal of its owner's row and the owner's next
row; a signer that says two things; rows of another slot. And the planted breaks of config.py.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes tests/fixtures/config.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import config as CF  # noqa: E402

R = CF.row
K = "n1/log"
PERSONS = {"N": "pN", "N2": "pN2", "O": "pO"}
BIND = {("O", "N"): {"nb"}}                  # the owner's one live owner-binding row of N
W = {"persons": PERSONS, "bindings": BIND}
WR = {"persons": PERSONS, "remove": {("O", "N"), ("O", "M")}, "owners": ("O",), "bindings": BIND}
WO = {"persons": PERSONS, "owners": ("O",), "bindings": BIND}
WM = {"persons": PERSONS, "remove": {("O", "N"), ("N", "O")}, "owners": ("O",), "bindings": BIND}
WB2 = {"persons": PERSONS, "bindings": {("O", "N"): {"nb", "nb2"}}}      # re-signed at room scope and federation
SUB = ("N",)
HD = ("nb",)                                   # the head an owner's row names: its owner-binding
O1 = R("o1", "O", "config", K, (), SUB, "a", None, HD)
N1 = R("n1", "N", "config", K, (), SUB, "b")
CASES = [
    # (name, rows, readings, want)
    ("no row holds nothing", [], W, "none"),
    ("one claim is the value", [O1], W, "value a"),
    ("a later row naming the earlier replaces it", [N1, R("n2", "N", "config", K, ("n1",), SUB, "c")], W, "value c"),
    ("two nodes concurrent, two values, are contested", [N1, R("m1", "M", "config", K, (), SUB, "c")], W, "contested"),
    ("two nodes concurrent, one value, hold it", [N1, R("m1", "M", "config", K, (), SUB, "b")], W, "value b"),
    ("owner and node concurrent that undo each other: the owner settles", [O1, N1], WR, "value a"),
    ("owner and node concurrent, the owner cannot remove the node: contested, no rank", [O1, N1], WO, "contested"),
    ("owner and node that remove each other: contested", [O1, N1], WM, "contested"),
    ("the owner settles against two nodes of two values", [O1, N1, R("m1", "M", "config", K, (), SUB, "c")], WR, "value a"),
    ("a later row of the owner naming both decides", [O1, N1, R("o2", "O", "config", K, ("o1", "n1"), SUB, "d", None, HD)], WO, "value d"),
    ("a later row of the node naming both decides against the owner", [O1, N1, R("n2", "N", "config", K, ("n1", "o1"), SUB, "e")], WR, "value e"),
    ("a deciding row speaks the claim it picks", [O1, N1, R("d", "O", "config", K, ("o1", "n1"), SUB, "x", "n1", HD)], WO, "value b"),
    ("a pick not in the row's past: the row is no claim, and the owner says two things", [O1, N1, R("d", "O", "config", K, (), SUB, "x", "n1", HD)], WO, "value b"),
    ("the node withdraws its owner's row", [O1, R("w", "N", "withdraws", K, ("o1",))], WR, "none"),
    ("the node's value row concurrent with its withdrawal of the owner's row keeps its claim",
     [O1, N1, R("w", "N", "withdraws", K, ("o1",))], WR, "value b"),
    ("the owner's next row after the withdrawal stands", [O1, R("w", "N", "withdraws", K, ("o1",)),
                                                          R("o2", "O", "config", K, ("w",), SUB, "f", None, HD)], WR, "value f"),
    ("a stranger's withdrawal ends nothing", [O1, R("w", "X", "withdraws", K, ("o1",))], WR, "value a"),
    ("a signer that says two things has no claim", [R("n1", "N", "config", K, (), SUB, "b"), R("n1b", "N", "config", K, (), SUB, "c"), R("o1", "O", "config", K, (), SUB, "a", None, HD)],
     WR, "value a"),
    ("a signer that says two things, alone, holds nothing", [R("n1", "N", "config", K, (), SUB, "b"), R("n1b", "N", "config", K, (), SUB, "c")], W, "none"),
    ("an owner's row naming no head concludes nothing (act_names_no_head)", [R("oh", "O", "config", K, (), SUB, "a")], WO, "none"),
    ("an owner's row naming a row that is not its owner-binding concludes nothing",
     [R("oh", "O", "config", K, (), SUB, "a", None, ("zz",))], WO, "none"),
    ("a refused owner's row contests nothing: the node's row stands", [R("oh", "O", "config", K, (), SUB, "a"), N1], WR, "value b"),
    ("an owner's row naming one of its several owner-binding rows counts",
     [R("o1", "O", "config", K, (), SUB, "a", None, ("nb2",))], WB2, "value a"),
    ("a node's own row names no head and counts", [N1], WO, "value b"),
    ("a withdrawal is not read for a head", [O1, R("w", "O", "withdraws", K, ("o1",))], WO, "none"),
    ("a withdrawal about the node, naming no head, is still read (no head is asked of it)",
     [O1, R("w", "O", "withdraws", K, ("o1",), SUB)], WO, "none"),
    ("a signer that owns no subject node is not read for a head (the signer rule is another door's)",
     [R("x1", "X", "config", K, (), SUB, "z")], WO, "value z"),
    ("another slot's row is not read", [O1, R("x1", "N", "config", "n1/other", (), SUB, "z")], WO, "value a"),
]
PLANTS = ("owner_ranks", "rule5_unread", "naming_both_unread", "subject_unread", "split_speaks", "owner_config_headless")


def got(rows, Wd):
    return CF.config_value(rows, K, Wd)


def check(plant=None):
    CF.MUT.clear()
    if plant:
        CF.MUT.add(plant)
    try:
        return ["%s: got %s, want %s" % (n, got(rows, Wd), want) for n, rows, Wd, want in CASES if got(rows, Wd) != want]
    finally:
        CF.MUT.clear()


def fixture():
    def enc(r):
        return dict(r, names=list(r["names"]), subjects=list(r["subjects"]), head=list(r["head"]))
    cases = [{"name": n, "rows": [enc(r) for r in rows], "persons": dict(Wd.get("persons") or {}),
              "bindings": sorted([[o, nd, sorted(ids)] for (o, nd), ids in (Wd.get("bindings") or {}).items()]),
              "remove": sorted([list(p) for p in Wd.get("remove", ())]), "slot": K, "want": want}
             for n, rows, Wd, want in CASES]
    return {"source": "models/causal_kernel/check_config.py", "cases": cases}


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-20s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
