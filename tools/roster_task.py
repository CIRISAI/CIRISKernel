#!/usr/bin/env python3
"""roster_task.py: run one task of models/causal_kernel/check_rosters.py (its TASKS) and compare its verdicts with
roster_expected.tsv, so the whole check can be run one short task at a time.

    python3 tools/roster_task.py TASK [TASK ...]      prints each verdict that differs from the expected table, and
                                                      every mutation NOT CAUGHT; exit 1 if any
"""
import os
import sys
import time

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "causal_kernel")
sys.path.insert(0, HERE)
import check_rosters as CR  # noqa: E402
import seat as ST  # noqa: E402

exp = {}
for line in open(os.path.join(HERE, "roster_expected.tsv"), encoding="utf-8"):
    if line.strip():
        i, p, v = line.rstrip("\n").split("\t")
        exp[(i, p)] = v
bad = 0
for name in sys.argv[1:]:
    t0 = time.time()
    with ST.binding(False):
        _, rows, _ = CR.task(name)
    for r in rows:
        want = exp.get((r["instance"], r["property"]))
        if want != r["verdict"]:
            bad += 1
            print("DIFFERS %s | %s | %s: got %s, expected %s" % (name, r["instance"], r["property"], r["verdict"], want))
        if r["mutation"] is not None and not r["caught"]:
            bad += 1
            print("NOT CAUGHT %s | %s | mutation %s" % (name, r["instance"], r["mutation"]))
    print("task %s: %d results, %.1f s" % (name, len(rows), time.time() - t0))
sys.exit(1 if bad else 0)
