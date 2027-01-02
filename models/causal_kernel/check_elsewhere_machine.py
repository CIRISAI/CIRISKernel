#!/usr/bin/env python3
"""
check_elsewhere_machine.py: `seat.rep_of`'s rule for a key elsewhere, in a count (ONE_LIST.md section 10). With a place read and the key elsewhere (its lists are in other places), a key that
two persons' lists name and that the room has seated as a machine is not taken for the machine's own by that test alone. Asked: does the rule decide an answer? Every world of
check_key_in_room.py (273 worlds of machines, lists and counts) is read with a voice placed in its room `g` (so that the room's counts read by place, `seat.voiced_room`), once with the rule
and once with the rule off (`seat.elsewhere` answers False to `rep_of`, and to nobody else). The answers (each row that concludes, each seat) must be the same, and the rule must be reached (a key
elsewhere, named by two lists) in some worlds, or the comparison shows nothing.

    python3 -I check_elsewhere_machine.py      exit 1 on any answer that differs, or if the rule is never reached; one RESULT line
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
import check_key_in_room as KR  # noqa: E402
import check_key_person as KP  # noqa: E402

VZ = KP.voice_in("vz", ["zz1"], "g")
ORIG = ST.elsewhere
OFF = [False]
REACHED = set()
CUR = [None]


def elsewhere(P, k):
    r = ORIG(P, k)
    if sys._getframe(1).f_code.co_name == "rep_of" and r and len(ST._named_anywhere(P, k)) > 1:
        REACHED.add(CUR[0])
        if OFF[0]: return False
    return r


def answers(rows, concl, seats):
    S, Q = KR.read(list(rows) + VZ)
    return [bool(S.C.get(i)) for i in concl] + [a[0] in Q.holders(a[1], "g") for a in seats if isinstance(a, tuple)]


def main():
    ST.elsewhere = elsewhere
    diff, n = [], 0
    for name, rows, concl, seats in KR.CASES:
        CUR[0] = name
        got = []
        for off in (False, True):
            OFF[0] = off
            got.append(answers(rows, concl, seats))
        OFF[0] = False
        n += 1
        if got[0] != got[1]: diff.append(name)
    for d in diff: print("  differs:", d[:120])
    bad = diff + ([] if REACHED else ["the rule is never reached"])
    print("RESULT: %s: %d worlds read with and without the rule, the rule reached in %d of them, %d answers differ" % ("ok" if not bad else "%d problems" % len(bad), n, len(REACHED), len(diff)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
