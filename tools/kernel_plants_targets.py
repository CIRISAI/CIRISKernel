#!/usr/bin/env python3
"""
kernel_plants_targets.py: every planted break of tools/kernel_crate_plants.sh names text that is in the file it
plants into. The plants script finds a stale target only when it reaches that plant, a quarter of an hour in and
in one shard of four; this reads the script and the sources and takes a second.

    python3 -I tools/kernel_plants_targets.py     exit 1 if a plant's target is not in its file, if it is there more
                                                  than once and the plant is not listed below, or the script is not
                                                  valid bash (bash -n)

The plants script replaces the first place its target is found. A target that is in its file more than once breaks the
first of them, which need not be the place the plant is named for: "no reader exclusion" named seat::for_reader and
broke seat::roster_void, the first of three places with the same line, until 0.7.14. FIRST_OF_SEVERAL lists the plants
whose target is in its file more than once as of 0.7.14 (each breaks the first place); a plant not listed must name
text that is there once.
"""
import os
import shlex
import subprocess
import sys

FIRST_OF_SEVERAL = {
    "public door: a wrapped spec states no facts of the key (WithOrder)",
    "route: a binding without the key's own statement is read",
    "route: only the signer's statement is read (Q4)",
    "a duty count counts a holder whose resignation is in its past",
    "a recall read as a plain StrictFloor count",
    "an infrastructure community's M recomputed from the founders",
    "a stalled infrastructure room admits and removes",
    "voices counts a cosignature the row does not name",
    "a one-seat affiliation's removal decides without a countersign",
    "the root: a join naming a reader-void predecessor blocked",
    "the root: a rotation outlives the seat",
    "the root: a recovery grant's resolution unread",
    "the root: a recovery grant's room scope unread",
    "withdraws: a delegate of an affiliation acts",
    "seat: an evicted key of a roster is no mate",
    "root: a bound unmakes the first bundle",
    "planes: only a file row's bytes are served",
    "planes: no shaping agreed still picks a plane",
    "mls commit: a Commit stands on Commits it names that do not",
    "mls commit: a row that is not a Commit stands",
}
root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = 0
several = 0
n = 0
script = os.path.join(root, 'tools/kernel_crate_plants.sh')
syn = subprocess.run(['bash', '-n', script], capture_output=True, text=True)
if syn.returncode:
    print("NOT VALID BASH:", syn.stderr.strip())
lines=open(os.path.join(root,'tools/kernel_crate_plants.sh')).read().split('\n')
i=0
while i < len(lines):
    l=lines[i]
    if l.startswith('plant ') or l.startswith('plant_run '):
        buf=l
        while True:
            try: parts=shlex.split(buf); break
            except ValueError:
                i+=1; buf+='\n'+lines[i]
        name,f,old=parts[1],parts[2],parts[3]
        src=open(os.path.join(root,'crates/ciris-kernel',f)).read()
        n+=1
        if old not in src: bad+=1; print("MISSING:",name,"|",old[:90])
        elif src.count(old) > 1:
            several+=1
            if name not in FIRST_OF_SEVERAL: bad+=1; print("MORE THAN ONCE (%d):" % src.count(old),name,"|",old[:90])
    i+=1
# A plant below the script's last line (the test of caught against total) runs, but is in no count and cannot fail the script: found on
# 2027-01-02, where 42 plants had been appended after it. And a name in double quotes that holds a backtick is run by the shell as a command.
late = 0
summary = max((k for k, l in enumerate(lines) if l.startswith('[ $total -gt 0 ]')), default=None)
summaries = sum(1 for l in lines if l.startswith('[ $total -gt 0 ]'))
if summaries > 1:
    bad += 1; print("%d SUMMARY LINES: the script states its count once, on its last line" % summaries)
if summary is None:
    bad += 1; print("NO SUMMARY LINE: the script has no `[ $total -gt 0 ] && [ $caught -eq $total ]`")
else:
    late = sum(1 for l in lines[summary + 1:] if l.startswith('plant ') or l.startswith('plant_run '))
    if late: bad += 1; print("AFTER THE SUMMARY: %d plants below line %d are in no count" % (late, summary + 1))
ticks = [k + 1 for k, l in enumerate(lines) if (l.startswith('plant "') or l.startswith('plant_run "')) and '`' in l.split('"')[1]]
if ticks: bad += 1; print("BACKTICK IN A DOUBLE-QUOTED NAME: lines", ticks)
print("kernel_plants_targets: %d plants, %d with a target that is not in its file or is there more than once unlisted "
      "(%d listed break the first of several places)" % (n, bad, several))
if syn.returncode:
    print("kernel_plants_targets: the plants script is not valid bash; every plant after the error never runs")
sys.exit(1 if bad or syn.returncode else 0)
