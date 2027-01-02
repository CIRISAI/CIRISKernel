#!/usr/bin/env python3
"""
check_presenter.py: who presents a founding row of a room or a family changes no answer (CC 4.5.4, "What the five lines give": a
founding record seats the duty holders it names, each by their own signature on it; CC 3.1.3.2: the record is the signatures on it).

Every signer of a several-founder founding row signs the same statement, so any of them may present it: the row's `signer` is the one
who sent it, and the others are its cosigners. A person's or a voice's key list is not of this kind (a self roster's genesis key is
its own). The check takes every case of check_duty_seats.py (the duty seats), check_lone_acts.py (a duty holder's lone acts) and
check_election.py (the election and the lock) that has a several-founder founding row, writes the row again with each other signer as
its presenter (the same statements, the other signers as cosigners) and reads the case again: the answers are the same. About 760
swaps.

Planted break (seat.MUT), which must change an answer:
    founding_presenter_read   a founding row is its presenter's alone: the other signers are seated in nothing

    python3 -I check_presenter.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_duty_seats as D  # noqa: E402
import check_lone_acts as L  # noqa: E402
import check_election as E  # noqa: E402
from election_fixtures import ST  # noqa: E402


def presenters(rows):
    """Every other signer of a several-founder founding row of a room or family as its presenter, the same statements: (the
    presenter, the rows with the founding row written again)."""
    for i, g in enumerate(rows):
        if g["kind"] == "offer" and g.get("obj") == g["id"] and g.get("cosigners") \
                and ST.kind_of({g["id"]: g}, g["id"]) not in ST.SELF_KINDS:
            everyone = (g["signer"],) + tuple(g["cosigners"])
            for k in g["cosigners"]:
                yield k, list(rows[:i]) + [dict(g, signer=k, cosigners=tuple(x for x in everyone if x != k))] + list(rows[i + 1:])


def swaps(plant=None):
    """(the swaps made, the swaps that read differently, the first of those)."""
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    n, bad, first = 0, 0, None
    try:
        for c in D.CASES:
            name, rows, asks = c[0], c[1], c[2]
            tab = c[3] if len(c) > 3 else None
            base = D.answers(rows, asks, tab)
            for k, r in presenters(rows):
                n += 1
                if D.answers(r, asks, tab) != base:
                    bad += 1; first = first or ("duty seats", k, name)
        for name, rows, concl, force in L.CASES:
            base = L.answer(rows, concl, force)
            for k, r in presenters(rows):
                n += 1
                if L.answer(r, concl, force) != base:
                    bad += 1; first = first or ("lone acts", k, name)
        for c in E.CASES:
            rows = c["rows"] if isinstance(c, dict) else c[2]
            base = E.run_case(c)
            for k, r in presenters(rows):
                n += 1
                if E.run_case(c, rows=r) != base:
                    bad += 1; first = first or ("election", k, str(c[0] if not isinstance(c, dict) else c.get("id")))
    finally:
        ST.MUT.clear(); ST.MUT |= saved
    return n, bad, first


def main():
    n, bad, first = swaps()
    if bad: print("  differs: %s %s %s" % first)
    n2, bad2, first2 = swaps("founding_presenter_read")
    print("  plant founding_presenter_read  %s" % ("caught by %d of %d swaps, first: %s" % (bad2, n2, first2[2][:90]) if bad2 else "NOT CAUGHT"))
    ok = not bad and bad2 > 0 and n > 0
    print("RESULT: %s: %d swaps of a founding row's presenter, %d differ; %d of 1 planted breaks caught"
          % ("ok" if ok else "problems", n, bad, int(bad2 > 0)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
