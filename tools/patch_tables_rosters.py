#!/usr/bin/env python3
"""patch_tables_rosters.py: recompute tables.json's `rosters` (check_rosters' worlds under roster.py's rule, the
acts table off, as kernel_fixtures.table_cases writes them) and write ONLY that list back, leaving the file's other
keys as the full generator wrote them (its `law` and `windows` carry tables other generators register first, which a
run of table_cases alone does not reproduce). Prints the indices that changed. Runs in about 9 s.

    python3 tools/patch_tables_rosters.py           write
    python3 tools/patch_tables_rosters.py --check   compare only
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import kernel_fixtures as KF  # noqa: E402
import seat as ST  # noqa: E402

path = os.path.join(ROOT, "crates", "ciris-kernel", "tests", "fixtures", "tables.json")
text = open(path, encoding="utf-8").read()
have = json.loads(text)
assert json.dumps(have, sort_keys=True, separators=(",", ":")) + "\n" == text, "tables.json does not round-trip"
with ST.binding(False):
    got = json.loads(json.dumps(KF.table_cases(), sort_keys=True))["rosters"]
assert len(got) == len(have["rosters"]), "the worlds differ in number: regenerate with kernel_fixtures.py"
moved = [i for i, (a, b) in enumerate(zip(got, have["rosters"])) if a != b]
print("tables.json rosters: %d worlds, %d moved: %s" % (len(got), len(moved), moved))
if "--check" not in sys.argv and moved:
    have["rosters"] = got
    open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(have, sort_keys=True, separators=(",", ":")) + "\n")
    print("written")
