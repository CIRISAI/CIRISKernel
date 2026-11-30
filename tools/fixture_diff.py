#!/usr/bin/env python3
"""fixture_diff.py: what a regeneration changed in the fixtures, case by case, matched by content (not by index).

For each fixture file that differs between a git revision and the working tree: its lists of cases are matched by
their rows (and name, where a case has one), and the script prints the cases removed, the cases added, and for each
case present in both the answer paths that changed (rows and refs apart). Other keys are compared whole.

    python3 tools/fixture_diff.py [REV]          REV defaults to HEAD; every fixture in tests/fixtures/
    python3 tools/fixture_diff.py REV seat.json  one fixture
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = "crates/ciris-kernel/tests/fixtures"
rev = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
names = sys.argv[2:] or sorted(f for f in os.listdir(os.path.join(ROOT, FIX)) if f.endswith(".json"))
SKIP = {"rows", "refs"}


def key(c):
    if isinstance(c, dict) and "rows" in c:
        return json.dumps([c.get("name"), c.get("rule"), c["rows"]], sort_keys=True)
    return json.dumps(c, sort_keys=True)


def label(c):
    if not isinstance(c, dict):
        return json.dumps(c)[:100]
    if c.get("name"):
        return c["name"][:110]
    ids = [r.get("id") for r in c.get("rows", [])]
    return "%s rows %s" % (c.get("rule", ""), " ".join(map(str, ids)))[:110]


def paths(a, b, p=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k in SKIP and not p:
                continue
            out += paths(a.get(k), b.get(k), p + "/" + str(k))
        return out
    return [] if a == b else [p or "/"]


for name in names:
    rel = FIX + "/" + name
    try:
        old = json.loads(subprocess.check_output(["git", "-C", ROOT, "show", "%s:%s" % (rev, rel)],
                                                 stderr=subprocess.DEVNULL))
    except subprocess.CalledProcessError:
        print("%s: new file" % name)
        continue
    new = json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
    if old == new:
        continue
    print("== %s" % name)
    for k in sorted(set(old) | set(new)) if isinstance(new, dict) else ["(top)"]:
        a, b = (old.get(k), new.get(k)) if isinstance(new, dict) else (old, new)
        if a == b:
            continue
        if isinstance(a, list) and isinstance(b, list):
            ka = {}
            for i, c in enumerate(a):
                ka.setdefault(key(c), []).append(i)
            kb = {}
            for i, c in enumerate(b):
                kb.setdefault(key(c), []).append(i)
            removed = [i for kk, ii in ka.items() if kk not in kb for i in ii]
            added = [i for kk, ii in kb.items() if kk not in ka for i in ii]
            changed = [(ka[kk][0], kb[kk][0]) for kk in ka if kk in kb and a[ka[kk][0]] != b[kb[kk][0]]]
            print("  %s: %d -> %d; %d removed, %d added, %d with answers changed" % (k, len(a), len(b), len(removed),
                                                                                  len(added), len(changed)))
            for i in removed:
                print("    - [%d] %s" % (i, label(a[i])))
            for i in added:
                print("    + [%d] %s" % (i, label(b[i])))
            for i, j in changed:
                print("    ~ [%d -> %d] %s: %s" % (i, j, label(a[i]), ", ".join(paths(a[i], b[j]))[:300]))
        else:
            print("  %s: changed" % k)
