#!/usr/bin/env python3
"""
check_kept.py: the kept list and the signer's kept copy (withdraws.py; CC 2.4.1.1 "the kept list" and "What the signer
keeps"; 0.6.10).

  1. `kept(family, selectors)`: the family model's `subject_may_withdraw` cell (pinned as `withdraws::KEPT`): a bool, a
     per-selector cell, a gap; fail closed (a gap, an unknown family, no selector presented, no arm and no `*` arm are kept);
  2. `keeps_copy(row, node, W)` (persist K25, CC C20): this node's copy is the signer's or a named party's own `self` copy,
     by person.
Each planted break of withdraws.py named below must change a case. The wiring into `admits` (a table-kept row bars rule 2) is
check_withdraws.py's. `fixture()` is the case table for the crate (tests/fixtures/kept.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import withdraws as WD  # noqa: E402

R = WD.row
# custom cells, on real family patterns: a gap, a conjunction arm, an alternatives arm with a placeholder, no `*` arm
CELLS = {"chat:*": None,
         "act:ack": [["act=group & leaf=x", False], ["*", True]],
         "admission:unit": [["leaf=a|b:{k}", False]],
         "key:record": [["act=group", False], ["act=person", True], ["*", True]]}
GAP, CONJ, ALTS, STAR = "chat:general", "act:ack", "admission:unit", "key:record"

# (name, family, selectors, cells or None for the pinned table, kept)
KEPT_CASES = [
    ("a family the model lets the subject withdraw", "chat:general", (), None, False),
    ("a family the model keeps", "act:ack", (), None, True),
    ("a bool cell reads no selector", "act:ack", ("act=person",), None, True),
    ("per-selector, the counted arm (act=group)", "admission:unit", ("act=group",), None, True),
    ("per-selector, another arm: the `*` arm lets the subject withdraw", "admission:unit", ("act=person",), None, False),
    ("per-selector, no selector presented: unresolvable, kept", "admission:unit", (), None, True),
    ("per-selector leaf alternatives (membership removal)", "membership:join", ("leaf=removal",), None, True),
    ("per-selector leaf alternatives (membership keeps)", "membership:join", ("leaf=keeps",), None, True),
    ("per-selector leaf alternatives (membership widening)", "membership:join", ("leaf=widening",), None, True),
    ("per-selector leaf, an arm the cell does not name: the `*` arm", "membership:join", ("leaf=narrowing",), None, False),
    ("a placeholder arm (leaf=lifecycle:{kind}) matches one segment", "accord:other", ("leaf=lifecycle:foo",), None, True),
    ("a placeholder arm does not match another leaf", "accord:other", ("leaf=other",), None, False),
    ("several selectors: kept if any resolves to kept", "membership:join", ("leaf=narrowing", "leaf=removal"), None, True),
    ("several selectors, none kept", "membership:join", ("leaf=narrowing", "leaf=other"), None, False),
    # rc26 re-pin. CC 2.4.1.1 and 3.1.3: a roster row is withdrawn by its own signer, whatever the act (was: kept)
    ("group:roster: a per-selector cell whose `*` arm lets the subject withdraw (CC 2.4.1.1)", "group:roster", ("act=own",), None, False),
    ("group:roster: no selector presented: unresolvable, kept (a host presents the act)", "group:roster", (), None, True),
    # CC 3.3.6.4: only the key that signed an answer withdraws it, so the family is on the kept list (was: may)
    ("objection:{state}: kept (only the signer of an answer withdraws it, CC 3.3.6.4)", "objection:assent:v1", (), None, True),
    ("a family no pattern matches is kept", "no_such_family:x:y:z:w", (), None, True),
    ("a gap in the cell is kept", GAP, (), CELLS, True),
    ("a conjunction arm needs every term", CONJ, ("act=group",), CELLS, False),
    ("a conjunction arm met", CONJ, ("act=group", "leaf=x"), CELLS, True),
    ("a per-selector cell with no `*` arm and no match is kept", ALTS, ("leaf=c",), CELLS, True),
    ("a `|` alternative with a placeholder met", ALTS, ("leaf=b:zz",), CELLS, True),
    ("the first arm names its bool (a false-valued arm kept, a true-valued arm not)", STAR, ("act=person",), CELLS, False),
    ("both a true and a false arm hit: kept", STAR, ("act=group", "act=person"), CELLS, True),
]

# keeps_copy: (name, target, node, readings, want). t is signed by A, names S and an affiliation's key Z
T = R("t", "A", ("S", "Z"))
WR = {"persons": {"A": "pA", "A2": "pA", "S": "pS", "S2": "pS"}, "affiliations": ("Z",)}
COPY_CASES = [
    ("the signer's own node", T, "A", WR, True),
    ("another key of the signer's person", T, "A2", WR, True),
    ("a key the target names", T, "S", WR, True),
    ("another key of a named party's person", T, "S2", WR, True),
    ("an affiliation's key it names is no party", T, "Z", WR, False),
    ("a stranger's node keeps no copy of the signer's", T, "X", WR, False),
]

PLANTS = [("table_gap_may", "a gap in the cell is kept"), ("table_star_unread", "a conjunction arm met"),
          ("table_any_selector", "both a true and a false arm hit: kept"),
          ("table_kept_unread", "a family the model keeps"),
          ("copy_person_unread", "another key of the signer's person"),
          ("copy_subject_unread", "a key the target names"), ("copy_any_node", "a stranger's node keeps no copy of the signer's"),
          ("copy_affiliation_read", "an affiliation's key it names is no party")]


def answers():
    k = [(n, f, s, c, WD.kept(f, s, c)) for n, f, s, c, _ in KEPT_CASES]
    c = [(n, t, node, W, WD.keeps_copy(t, node, W)) for n, t, node, W, _ in COPY_CASES]
    return k, c


def problems():
    k, c = answers()
    out = ["kept %s: got %s" % (n, got) for (n, _, _, _, got), (_, _, _, _, want) in zip(k, KEPT_CASES) if got != want]
    out += ["copy %s: got %s" % (n, got) for (n, _, _, _, got), (_, _, _, _, want) in zip(c, COPY_CASES) if got != want]
    return out


def caught(plant):
    WD.MUT.add(plant)
    try:
        return problems()
    finally:
        WD.MUT.discard(plant)


def fixture():
    assert not problems()
    return {"source": "models/causal_kernel/check_kept.py over data/family_placement.json",
            "kept": [{"name": n, "family": f, "selectors": list(s), "cells": c, "want": w}
                     for n, f, s, c, w in KEPT_CASES],
            "copy": [{"name": n, "t": dict(t, subjects=list(t["subjects"]), selectors=list(t["selectors"])), "node": node,
                      "persons": W["persons"], "affiliations": list(W["affiliations"]), "want": w}
                     for n, t, node, W, w in COPY_CASES]}


def main():
    probs = problems()
    n = 0
    for p, _ in PLANTS:
        got = caught(p)
        print("  plant %-22s %s" % (p, "caught by %d cases" % len(got) if got else "NOT CAUGHT"))
        if not got:
            probs.append("plant %s not caught" % p)
        n += bool(got)
    for p in probs:
        print(p)
    print("RESULT: %s: %d kept cases, %d copy cases, %d of %d planted breaks caught"
          % ("ok" if not probs else "%d problems" % len(probs), len(KEPT_CASES), len(COPY_CASES), n, len(PLANTS)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
