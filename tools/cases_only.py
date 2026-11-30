#!/usr/bin/env python3
"""cases_only.py: the case answers of a reference check whose whole run (plants, arrival orders) is long, against the
answers the check states, without the plants or the orders. Each run stays short; a slice of the cases may be named.

    python3 tools/cases_only.py count_heads [START STOP]    check_count_heads.py CASES (read_case against want)
    python3 tools/cases_only.py attacks [START STOP]        attacks.py TESTS (each test's facts)
"""
import os
import sys
import time

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "causal_kernel")
sys.path.insert(0, HERE)

which = sys.argv[1]
lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0
hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
t0, bad, n = time.time(), 0, 0
if which == "count_heads":
    import check_count_heads as CH
    for i, (rule, name, rows, own, concl, holds, stale) in enumerate(CH.CASES):
        if not lo <= i < hi:
            continue
        n += 1
        got = CH.read_case(rule, rows, own, concl, holds)
        if got != CH.want(concl, holds, stale):
            bad += 1
            print("DIFFERS %d %s %s\n   got  %s\n   want %s" % (i, rule, name[:110], got, CH.want(concl, holds, stale)))
elif which == "key_person":
    import check_key_person as KP
    CK, ST, ELW = KP.CK, KP.ST, KP.ELW
    lists = [
        ("CASES", KP.CASES, lambda c: KP.answer(c[1], c[2]), 3),
        ("COUNT_CASES", KP.COUNT_CASES, lambda c: KP.concludes(c[1], c[2]), 3),
        ("R74_CASES", KP.R74_CASES, lambda c: bool(CK.concluded(CK.kept(list(ELW.opened(c[1]))), c[4]).C.get(c[2])), 3),
        ("WINDOW_CASES", KP.WINDOW_CASES, lambda c: KP.window_outcome(c[1]), 2),
        ("BALLOT_CASES", KP.BALLOT_CASES, lambda c: KP.concludes(c[1], c[2]), 3),
        ("R78K_CASES", KP.R78K_CASES, lambda c: KP.ag_held(c[1]), 2),
        ("LATENT_CASES", KP.LATENT_CASES, lambda c: KP.latent_outcome(c[1]), 2),
        ("PERSON_KEYS_CASES", KP.PERSON_KEYS_CASES, lambda c: sorted(ST.person_keys(KP.concluded_set(c[1]), c[2])), 3),
        ("NODES_CASES", KP.NODES_CASES, lambda c: sorted(ST.nodes_of(KP.concluded_set(c[1]), c[2])), 3),
        ("LANDED_CASES", KP.LANDED_CASES, lambda c: c[2](KP.landed_state(c[1])), 3),
        ("LINE_CASES", KP.LINE_CASES, lambda c: KP.line_concludes(c[1], c[2], c[3]), 4),
        ("KV_LINE_CASES", KP.KV_LINE_CASES, lambda c: KP.line_concludes(c[1], c[2], c[3], c[5]), 4),
    ]
    i = -1
    for lname, cases, ans, w in lists:
        for c in cases:
            i += 1
            if not lo <= i < hi:
                continue
            n += 1
            got = ans(c)
            if got != c[w]:
                bad += 1
                print("DIFFERS %d %s %s: got %r, want %r" % (i, lname, c[0][:110], got, c[w]))
elif which == "key_view":
    import check_key_view as KV
    i = -1
    for name, rule, sr, kr, view, v, c in KV.CASES:
        i += 1
        if not lo <= i < hi:
            continue
        n += 1
        gv, gc = KV.answer(rule, sr, kr, view)
        if gc != c or (v is not None and gv != v):
            bad += 1
            print("DIFFERS %d CASES %s: got %s, want %s" % (i, name[:120], (sorted(gv) if gv else gv, gc),
                                                          (sorted(v) if v else v, c)))
    for name, sr, kr, view, probe, want in KV.LONE:
        i += 1
        if not lo <= i < hi:
            continue
        n += 1
        got = KV.lone_answer(sr, kr, view, probe)
        if got != want:
            bad += 1
            print("DIFFERS %d LONE %s: got %s, want %s" % (i, name[:120], got, want))
    for name, rule, sr, kr, reader, probe, seat, want in KV.CUT:
        i += 1
        if not lo <= i < hi:
            continue
        n += 1
        got = KV.cut_answer(rule, sr, kr, reader, probe, seat)[0]
        if got != want:
            bad += 1
            print("DIFFERS %d CUT %s: got %s, want %s" % (i, name[:120], got, want))
elif which == "attacks":
    import attacks as A
    tests = sorted(A.TESTS, key=lambda x: x[0])
    for i, t in enumerate(tests):
        if not lo <= i < hi:
            continue
        n += 1
        out = A.run_test(t) if hasattr(A, "run_test") else None
        print(i, t[:2], out)
else:
    raise SystemExit("unknown check %r" % which)
print("%s %d..%d: %d cases, %d differ, %.1f s" % (which, lo, min(hi, lo + n), n, bad, time.time() - t0))
