#!/usr/bin/env python3
"""
check_lock_shortcut.py: the lock's sharper shortcut (seat._holder_untouched) never says "not locked" where the full reading says locked.

    python3 -I check_lock_shortcut.py      exit 1 on a difference or a plant not caught; one RESULT line

The shortcut is a sufficient condition that builds no seats: a duty holder of the founding, no agent, whose seat no row of the past can have
ended. It must agree with the reading that builds the seats (MUTATION shortcut_off) on every past of every row of every world of
check_election.py, check_election_close.py and the ordinary roster worlds of check_lock_worlds.py, with and without a moderator; and the
plant that reads no end (touched_unread) must differ from it somewhere.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_fixtures as FX  # noqa: E402
from election_fixtures import ST  # noqa: E402
import check_election as CE  # noqa: E402
import check_election_close as CC  # noqa: E402
import check_lock_worlds as LKW  # noqa: E402
import check_duty_seats as DS  # noqa: E402


# a conferral made at an older head beside a newer counted change (neither in the other's past) is void on the line: with both founding holders
# gone the room is locked, and the shortcut must not take the conferred holder as untouched
CONCURRENT = [DS.G2, DS.admit("md", "D", ("A", "B"), ("g",)), DS.admit("me", "E", ("A", "B"), ("md",)),
              DS.confer("cd", "D", "moderate", ("A", "B"), ("md",)), DS.LAY("la", "A", "duty", ("g", "me")), DS.LAY("lb", "B", "duty", ("g", "me"))]


def worlds():
    yield CONCURRENT, {}
    for mod in (CE, CC):
        for cid, _n, rows, _a, _r, fl in mod.CASES:
            if not cid.startswith("L"): yield rows, FX.text_lock(fl)
    for _n, rows, _a, *_ in DS.CASES:
        if rows: yield rows, {}
    for _n, rows, _a in LKW.WORLDS:
        if rows: yield rows, {}
        mem = LKW.member_only(rows) if rows else None
        if mem is not None: yield mem, {}


def readings(plant=None):
    out, fired = [], 0
    for rows, fl in worlds():
        with FX.planted(plant), FX.flags(**fl):
            S = FX.world(rows)
            by = {q["id"]: q for q in S.Cs}
            rooms = sorted({q["id"] for q in S.Cs if q["kind"] == "offer" and q.get("obj") == q["id"] and ST.kind_of(by, q["id"]) == "community"})
            for r in [None] + list(S.Cs):
                P = list(S.Cs) if r is None else [q for q in S.Cs if q["id"] in S.anc[r["id"]]]
                for room in rooms:
                    if room not in {q["id"] for q in P}: continue
                    ST.forget_memos()
                    out.append(ST.no_duty_holder(P, room))
    return out


def main():
    base = readings("shortcut_off")
    on = readings()
    bad = [i for i, (a, b) in enumerate(zip(base, on)) if a != b]
    plant = readings(("touched_unread",))
    hit = sum(1 for a, b in zip(base, plant) if a != b)
    conf = sum(1 for a, b in zip(base, readings(("conferral_unread",))) if a == b)
    conc = sum(1 for a, b in zip(base, readings(("conferral_concurrent_unread",))) if a != b)
    problems = []
    if not conc: problems.append("plant conferral_concurrent_unread changes no answer")
    if len(base) != len(on): problems.append("the readings differ in number")
    if bad: problems.append("the shortcut differs from the full reading in %d of %d pasts" % (len(bad), len(base)))
    if not hit: problems.append("plant touched_unread changes no answer")
    for p in problems: print(p)
    print("RESULT: %s: %d pasts read both ways, the plant touched_unread differs in %d, conferral_concurrent_unread in %d" % ("ok" if not problems else "%d problems" % len(problems), len(base), hit, conc))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
