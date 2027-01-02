#!/usr/bin/env python3
"""
check_blind.py: blind.py, a row that carries in clear a member its family blinds is malformed (CC 2.6.1.10).

  1. the named case table (CASES): a family that blinds body.note against each way a row carries it, a family that
     blinds nothing, a gap family (read as blinding body.note), an unknown family, a name that resolves through a
     placeholder pattern;
  2. a sweep over every family of the pinned table, a concrete name for each, with body.note absent, blind and clear,
     against an ORACLE written separately (the cell as the table states it, a gap read as body.note);
  3. the planted breaks of blind.py, each of which must change the named case that kills it.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/blind.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import audience as AU  # noqa: E402
import blind as BL  # noqa: E402

NOTE = "body.note"
ADMITTED, SEALED, UNKNOWN = "admitted", "blind_member_sealed", "family_unknown"
# (name, family, how body.note is carried, want); None carried: the member is not stated (absent)
CASES = [
    ("a deletion row carrying body.note in clear is refused", "consent:deletion_complete", "clear", SEALED),
    ("a deletion row carrying body.note minted as a disclosure is admitted", "consent:deletion_complete", "blind",
     ADMITTED),
    ("a deletion row carrying no body.note is admitted", "consent:deletion_complete", "absent", ADMITTED),
    ("a deletion row that does not state body.note is admitted", "consent:deletion_complete", None, ADMITTED),
    ("a placeholder family's clear note is refused", "consent:deletion_sla:30", "clear", SEALED),
    ("a placeholder family's blind note is admitted", "consent:deletion_sla:30", "blind", ADMITTED),
    ("a family that blinds nothing admits a clear note", "preserve_request", "clear", ADMITTED),
    ("a family that blinds nothing admits a blind note", "preserve_request", "blind", ADMITTED),
    ("a placeholder family that blinds nothing admits a clear note", "slashing:fine", "clear", ADMITTED),
    ("a family once a gap now states body.note", "act:ack", "clear", SEALED),
    ("an unknown family is refused", "no_such_family:x", "clear", UNKNOWN),
    ("an unknown family is refused whatever it carries", "no_such_family:x", "absent", UNKNOWN),
    ("a name resolves through a placeholder pattern", "accord:lifecycle:start", "clear", SEALED),
    ("a name resolves through a placeholder pattern, blind", "accord:lifecycle:start", "blind", ADMITTED),
]
# the pinned table has no gap cell (v1.0-rc23-pre10); the gap path is for a future gap, over a synthetic table: two
# cells made gaps, as check_audience.py does the Undecided path
SYNTH = dict(BL.BLIND, **{"act:ack": None, "window:{state}": None})
GAP_CASES = [
    ("a gap family's clear note is refused", "act:ack", "clear", SEALED),
    ("a gap family's blind note is admitted", "act:ack", "blind", ADMITTED),
    ("a gap family's absent note is admitted", "act:ack", "absent", ADMITTED),
    ("a placeholder gap family's clear note is refused", "window:open", "clear", SEALED),
    ("a gap does not blind its neighbour that blinds nothing", "preserve_request", "clear", ADMITTED),
]
# a gap cell, a cell of nothing and a cell of members, and the members each is read as blinding
READS = [None, [], ["body.note"], ["body.note", "body.other"]]
# a mutation, with the case that kills it
PLANTS = [
    ("clear_admitted", "a deletion row carrying body.note in clear is refused"),
    ("blind_refused", "a deletion row carrying body.note minted as a disclosure is admitted"),
    ("gap_admits", "a gap family's clear note is refused"),
    ("any_family", "a family that blinds nothing admits a clear note"),
]
# a name resolves to the cell of the pattern that decides it (the table's cell, None for a gap)
CELLS = ["consent:deletion_complete", "consent:deletion_sla:30", "preserve_request", "slashing:fine", "act:ack",
         "window:open", "accord:lifecycle:start", "no_such_family:x"]


def row(family, carried):
    return {"family": family, "carries": {} if carried is None else {NOTE: carried}}


def concrete(pattern):
    """A concrete name a pattern matches: each placeholder or final `*` is one segment."""
    return ":".join("zz" if (s.startswith("{") and s.endswith("}")) or s == "*" else s for s in pattern.split(":"))


def oracle(pattern, carried):
    """The expected answer, from the table's cell alone: a gap is read as body.note."""
    cell = next(f["blind"] for f in AU.TABLE["families"] if f["family"] == pattern)
    members = [NOTE] if cell is None else cell
    return SEALED if (NOTE in members and carried == "clear") else ADMITTED


def sweep():
    for f in AU.TABLE["families"]:
        for carried in ("absent", "blind", "clear"):
            yield f["family"], concrete(f["family"]), carried


def problems_of_cases():
    bad = []
    for name, fam, carried, want in CASES:
        got = BL.admits(row(fam, carried))
        if got != want:
            bad.append("%s: got %s, want %s" % (name, got, want))
    for name, fam, carried, want in GAP_CASES:
        got = BL.admits(row(fam, carried), SYNTH)
        if got != want:
            bad.append("%s: got %s, want %s" % (name, got, want))
    for cell in READS:
        want = [NOTE] if cell is None else list(cell)
        if BL.read(cell) != want:
            bad.append("read %s: got %s, want %s" % (cell, BL.read(cell), want))
    return bad


def sweep_problems(limit=3, first=False):
    bad, n = [], 0
    for pattern, name, carried in sweep():
        n += 1
        if AU.family_of(name) != pattern:
            bad.append("sweep %s: name %s resolves to %s" % (pattern, name, AU.family_of(name)))
            continue
        got, want = BL.admits(row(name, carried)), oracle(pattern, carried)
        if got != want:
            bad.append("sweep %s %s: model %s, oracle %s" % (pattern, carried, got, want))
            if first:
                break
    return bad[:limit] + (["sweep: %d of %d worlds differ" % (len(bad), n)] if bad else [])


def problems_of_cells():
    bad = []
    for fam in CELLS:
        pat = AU.family_of(fam)
        got = BL.blinds(fam)
        want = None if pat is None else (pat, next(f["blind"] for f in AU.TABLE["families"] if f["family"] == pat))
        if got != want:
            bad.append("cell %s: got %s, want %s" % (fam, got, want))
    return bad


def misses(plant=None):
    BL.MUT.clear()
    if plant:
        BL.MUT.add(plant)
    try:
        hit = problems_of_cases() + problems_of_cells()
        return hit or (sweep_problems(1, first=True) if plant else [])
    finally:
        BL.MUT.clear()


def cell_word(fam):
    b = BL.blinds(fam)
    return "unknown" if b is None else b[1]       # a list of members, or null for a gap


def fixture():
    return {"source": "models/causal_kernel/check_blind.py",
            "cases": [{"name": n, "family": f, "carries": row(f, c)["carries"], "want": w} for n, f, c, w in CASES],
            "sweep": [{"family": name, "carries": {NOTE: c}, "want": BL.admits(row(name, c))}
                      for _, name, c in sweep()],
            "reads": [{"cell": c, "members": BL.read(c)} for c in READS],
            "cells": [{"family": f, "cell": cell_word(f)} for f in CELLS]}


def main():
    problems = problems_of_cases() + problems_of_cells() + sweep_problems()
    caught = 0
    for mut, case in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") for p in h)
        caught += killed
        print("  plant %-16s %s" % (mut, "caught by %d, kills %r" % (len(h), case) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case))
    for p in problems:
        print(p)
    s = AU.TABLE["families"]
    print("RESULT: %s: %d cases, %d gap cases, %d families (%d blind body.note, %d blind nothing, %d gaps), %d sweep worlds, "
          "%d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(GAP_CASES), len(s),
             sum(1 for f in s if f["blind"] == [NOTE]), sum(1 for f in s if f["blind"] == []),
             sum(1 for f in s if f["blind"] is None), len(list(sweep())), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
