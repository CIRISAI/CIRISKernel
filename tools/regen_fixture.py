#!/usr/bin/env python3
"""regen_fixture.py: rewrite ONE fixture whose generator is short and reads no other generator's state, as
kernel_fixtures.py would write it, and say which of its top-level lists changed and how (entries added, removed,
changed). For a fixture whose whole file the full generator writes the same way.

    python3 tools/regen_fixture.py acts          (acts_cases: acts.json)
    python3 tools/regen_fixture.py roster_merge  (check_roster_merge.fixture: roster_merge.json)
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kernel_fixtures as KF  # noqa: E402

GENS = {"acts": KF.acts_cases,
        "roster_merge": lambda: __import__("check_roster_merge").fixture(KF.with_refs)}
name = sys.argv[1]
rel = "crates/ciris-kernel/tests/fixtures/%s.json" % name
out = {}
KF.dump(name + ".json", GENS[name](), out)
open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="\n").write(out[name + ".json"])
old = json.loads(subprocess.check_output(["git", "-C", ROOT, "show", "HEAD:" + rel]))
new = json.loads(out[name + ".json"])
for k in sorted(set(old) | set(new)):
    a, b = old.get(k), new.get(k)
    if a == b:
        continue
    if isinstance(a, list) and isinstance(b, list):
        print("%s: %d -> %d entries; %d added, %d removed" % (
            k, len(a), len(b), sum(x not in a for x in b), sum(x not in b for x in a)))
        for x in b:
            if x not in a:
                print("  + %s" % (x.get("name") if isinstance(x, dict) else x,))
        for x in a:
            if x not in b:
                print("  - %s" % (x.get("name") if isinstance(x, dict) else x,))
    else:
        print("%s: changed" % k)
