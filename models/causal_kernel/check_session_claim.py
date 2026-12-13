#!/usr/bin/env python3
"""
check_session_claim.py: the session claim `session:claim:v1` (CC 3.1.3.1; session_claim.py).

Part 1. Named cases: rows, the conclusions drawn (which rows conclude something), and the holder at named instants.
Some answers differ by GAP_AS_FRESH; the checker runs both values and reports the cases where the two differ.
Part 2. Order-freeness: for every permutation of arrival (all up to 6 rows; else 400 sampled, seed 1) the conclusions
and the holder at every probe instant are the same. (Rows that wait for their predecessor conclude when it arrives.)
Part 3. Purge below a chain: reader A holds a chain of three renewals and a rival; reader B concluded the second row and
purged the first (retention allows it: the first is superseded by a row that is itself superseded). Both read the same
holder at every probe. The chain form (place = claimed_at of the first row of the HELD chain) diverges here.
Part 4. Purge safety: in every case, dropping any one purgeable row at any probe instant leaves the holder at every
later instant unchanged (cases marked KNOWN are Finding F2's and are asserted to diverge in Part 5, not swept here).
Part 5. Findings: places where the rule as written does not hold what a reader would expect; each is asserted to
reproduce, so a change in the rule that fixes one shows up here. They are reported, not changed:
    F1  retro   a superseded row is dead at every instant, so a reader holding the renewal sees no incumbent before the
                renewal's claimed_at (and a rival there holds), a reader without the renewal sees the incumbent.
    F2  revive  a renewal that SHORTENS the claim (its valid_until before its predecessor's) and expires: purged first,
                the predecessor is live again; purged after the predecessor, nothing is. Retention is order-dependent.
    F3  late    a sibling renewal of a purged row arriving late waits at the reader that purged it and concludes at a
                reader that kept the row: the same arrived rows, different holders for good.
    F5  future   a row not yet claimed at the reader's t is "not live", so retention lets the reader drop it before it
                begins (swept from instants at or after every claimed_at).
    F4  resurrect (GAP_AS_FRESH only) a gap row keeps the old held_since, so its renewal must carry it (c) and takes
                the OLD place: the claim lost in the gap is regained one row later, over rivals who took it.

Planted breaks (session_claim.py's MUT): same_signer_unread, gap_unread, held_since_unread, bound_unread,
superseded_still_live, tie_by_highest, chain_form.

    python3 -I check_session_claim.py      exit 1 on any difference
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import session_claim as SC  # noqa: E402

R = SC.row
D = 86400

# (name, rows, {t: holder} (a (default, gap) pair where GAP_AS_FRESH differs), concluded ids (same pair form), tag)
A1, A2, A3 = (R("A1", "A", 0, 80000), R("A2", "A", 70000, 150000, 0, "A1"), R("A3", "A", 140000, 220000, 0, "A2"))
CASES = [
    ("a fresh claim alone", [R("a", "A", 0, 1000)], {-1: None, 0: "A", 999: "A", 1000: None}, {"a"}, ""),
    ("two fresh claims: earliest wins", [R("b", "B", 0, 1000), R("a", "A", 10, 1000)],
     {5: "B", 20: "B", 1000: None}, {"a", "b"}, ""),
    ("a tie on claimed_at: lowest signer", [R("b", "B", 5, 100), R("a", "A", 5, 100)], {10: "A"}, {"a", "b"}, ""),
    ("a renewal keeps its place and beats a rival's later fresh claim past the first row's valid_until",
     [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("B", "B", 1000, 2000)],
     {500: None, 950: "A", 1500: "A", 1950: "B", 2000: None}, {"A1", "A2", "B"}, ""),
    ("a renewal past first+24h still holds (chain of three), over a rival claimed between",
     [A1, A2, A3, R("B", "B", 100000, 180000)],
     {50000: None, 100000: "B", 145000: "A", 160000: "A", 200000: "A", 220000: None}, {"A1", "A2", "A3", "B"}, ""),
    ("early release: a shorter renewal ends the claim at its own valid_until",
     [R("A1", "A", 0, 1000), R("A2", "A", 100, 200, 0, "A1")], {50: None, 150: "A", 500: None}, {"A1", "A2"}, "KNOWN"),
    ("a rival's row superseding the incumbent's row (fails a) concludes nothing; the incumbent holds",
     [R("A1", "A", 0, 1000), R("B2", "B", 500, 1500, 0, "A1")], {700: "A", 1200: None}, {"A1"}, ""),
    ("a gap renewal (fails b): nothing by default, a fresh claim with its own place under GAP_AS_FRESH",
     [R("A1", "A", 0, 1000), R("A2", "A", 1000, 2000, 0, "A1"), R("B", "B", 1200, 2200)],
     {500: "A", 1100: (None, "A"), 1500: ("B", "A"), 2100: "B"}, ({"A1", "B"}, {"A1", "A2", "B"}), ""),
    ("a gap renewal against an earlier rival: the rival holds after the first row either way",
     [R("A1", "A", 0, 1000), R("A2", "A", 1000, 2000, 0, "A1"), R("B", "B", 500, 2500)],
     {700: "A", 1500: "B"}, ({"A1", "B"}, {"A1", "A2", "B"}), ""),
    ("a mismatched held_since (fails c, backdated) concludes nothing",
     [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, -500, "A1"), R("B", "B", 300, 1800)],
     {500: "A", 1200: "B"}, {"A1", "B"}, ""),
    ("held_since without supersedes, and supersedes without held_since, conclude nothing",
     [R("A1", "A", 0, 1000), R("A2", "A", 500, 1500, None, "A1"), R("Y", "Y", 0, 100, 3)],
     {50: "A", 700: "A", 1200: None}, {"A1"}, ""),
    ("two renewals of one row by the same signer carry one place",
     [R("A1", "A", 0, 1000), R("A2a", "A", 900, 1900, 0, "A1"), R("A2b", "A", 950, 2100, 0, "A1"),
      R("B", "B", 1500, 2500)], {500: None, 1000: "A", 2000: "A", 2200: "B"}, {"A1", "A2a", "A2b", "B"}, ""),
    ("a backdated fresh claim within 24 h beats an incumbent in its first 24 h",
     [R("A", "A", 1000, 5000), R("B", "B", -5000, 60000)], {2000: "B", 61000: None}, {"A", "B"}, ""),
    ("a fresh claim backdated over 24 h is dead after claimed_at + 86400; a longer one concludes nothing",
     [R("A", "A", 1000, 80000), R("C1", "C", -100000, -100000 + D), R("C2", "C", -100000, 100000)],
     {-100000: "C", -13601: "C", -13600: None, 2000: "A"}, {"A", "C1"}, ""),
    ("a renewal whose predecessor is not held waits", [R("A2", "A", 900, 1900, 0, "A1")], {950: None}, set(), ""),
    ("a renewal of a row that concluded nothing (over the bound) concludes nothing",
     [R("A1", "A", 0, 100000), R("A2", "A", 50000, 60000, 0, "A1")], {55000: None}, set(), ""),
    ("a gap row's renewal takes the old place (GAP_AS_FRESH only; Finding F4)",
     [R("A1", "A", 0, 1000), R("G", "A", 1200, 2200, 0, "A1"), R("G2", "A", 2000, 3000, 0, "G"),
      R("B", "B", 1100, 3000)], {1300: "B", 2500: ("B", "A")}, ({"A1", "B"}, {"A1", "B", "G", "G2"}), ""),
    ("seven rows, mixed: chain, a rival fresh claim, a rival supersede, a stray held_since, an over-long claim",
     [A1, A2, A3, R("C", "C", 60000, 146000), R("X", "X", 100, 500, 0, "A1"), R("Y", "Y", 10, 20, 3),
      R("Z", "Z", 0, 200000)], {10: None, 100000: "C", 145000: "A", 150000: "A"}, {"A1", "A2", "A3", "C"}, ""),
]
CHAIN = [A1, A2, A3, R("C", "C", 60000, 146000)]
CHAIN_PROBES = [10, 75000, 100000, 140000, 145000, 146000, 150000, 200000]


def pick(v, gap):
    return v[1 if gap else 0] if isinstance(v, tuple) else v


def probes_of(rows, extra=()):
    ts = set(extra)
    for r in rows:
        for k in ("claimed_at", "valid_until"): ts |= {r[k] - 1, r[k], r[k] + 1}
    return sorted(ts)


def orders(rows, rng):
    n = len(rows)
    if n <= 6:
        yield from itertools.permutations(rows)
    else:
        for _ in range(400):
            p = list(rows); rng.shuffle(p); yield p


def check_cases(gap):
    bad = []
    for name, rows, exp, conc, _ in CASES:
        rd = SC.reader_of(rows)
        for t, h in exp.items():
            if rd.holder(t) != pick(h, gap): bad.append(("case", "%s: t=%s got %s want %s" % (name, t, rd.holder(t), pick(h, gap))))
        want = pick(conc, gap) if isinstance(conc, tuple) else conc
        if set(rd.concluded) != want: bad.append(("case", "%s: concluded %s want %s" % (name, sorted(rd.concluded), sorted(want))))
    return bad


def check_order_free():
    bad, rng = [], random.Random(1)
    for name, rows, *_ in CASES:
        ts = probes_of(rows)
        ref = None
        for p in orders(rows, rng):
            rd = SC.reader_of(p)
            got = (dict(rd.concluded), [rd.holder(t) for t in ts])
            if ref is None: ref = got
            elif got != ref: bad.append(("order_free", name)); break
    return bad


def check_chain_purge():
    bad = []
    rng = random.Random(1)
    full = SC.reader_of(CHAIN)
    for p in orders(CHAIN, rng):
        b = SC.reader_of(p)
        if not b.purgeable("A1", 145000) or b.purgeable("A2", 145000): bad.append(("purge_below_chain", "retention answer")); break
        b.purge("A1", 145000)
        if b.concluded != full.concluded or [b.holder(t) for t in CHAIN_PROBES] != [full.holder(t) for t in CHAIN_PROBES]:
            bad.append(("purge_below_chain", "holders differ after purging A1: %s vs %s" % (
                [b.holder(t) for t in CHAIN_PROBES], [full.holder(t) for t in CHAIN_PROBES]))); break
    return bad


def check_purge_safety():
    bad = []
    for name, rows, _, _, tag in CASES:
        if tag == "KNOWN": continue
        full = SC.reader_of(rows)
        ts = probes_of(rows)
        for now in ts:
            if now < max(r["claimed_at"] for r in rows): continue      # (a purge before a claim starts: Finding F5)
            for i in sorted(full.held):
                if not full.purgeable(i, now): continue
                rd = full.copy(); rd.purge(i, now)
                for t in ts:
                    if t >= now and rd.holder(t) != full.holder(t):
                        bad.append(("purge_safe", "%s: drop %s at %s, t=%s" % (name, i, now, t)))
    return bad


def findings(gap):
    """Each finding's reproduction: (id, reproduced)."""
    out = []
    # F1: a reader holding the renewal sees no incumbent before its claimed_at; a rival there holds
    rows = [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("B", "B", 400, 1500)]
    out.append(("F1 retro", SC.reader_of(rows[:1] + rows[2:]).holder(500) == "A" and SC.reader_of(rows).holder(500) == "B"))
    # F2: a shortening renewal, expired; purge the renewal first and the predecessor revives
    p, s = R("P", "A", 0, 1000), R("S", "A", 100, 200, 0, "P")
    x, y = SC.reader_of([p, s]), SC.reader_of([p, s])
    x.purge("S", 300)
    y.purge("P", 300); y.purge("S", 300)
    out.append(("F2 revive", x.holder(300) == "A" and y.holder(300) is None and SC.reader_of([p, s]).holder(300) is None))
    # F3: a late sibling renewal of a purged row
    a1, a2, a3 = R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("A3", "A", 1800, 2800, 0, "A2")
    late = R("A2x", "A", 950, 5000, 0, "A1")
    ra, rb = SC.reader_of([a1, a2, a3]), SC.reader_of([a1, a2, a3])
    rb.purge("A1", 2000)
    ra.receive(late); rb.receive(late)
    out.append(("F3 late", ra.holder(4000) == "A" and rb.holder(4000) is None))
    # F4: a gap row's renewal regains the old place over a rival who took it (GAP_AS_FRESH only)
    c = [R("A1", "A", 0, 1000), R("G", "A", 1200, 2200, 0, "A1"), R("G2", "A", 2000, 3000, 0, "G"), R("B", "B", 1100, 3000)]
    out.append(("F4 resurrect", (SC.reader_of(c).holder(2500) == "A") if gap else (SC.reader_of(c).holder(2500) == "B")))
    # F5: a future-dated row is purgeable before it starts
    out.append(("F5 future", SC.reader_of([R("f", "A", 1000, 2000)]).purgeable("f", 500)))
    return out


def check(plant=None, gap=False):
    SC.MUT = {plant} if plant else set()
    SC.GAP_AS_FRESH = gap
    try:
        return check_cases(gap) + check_order_free() + check_chain_purge() + check_purge_safety()
    finally:
        SC.MUT = set()


PLANTS = ("same_signer_unread", "gap_unread", "held_since_unread", "bound_unread", "superseded_still_live",
          "tie_by_highest", "chain_form")


def main():
    fails, lines = 0, []
    for gap in (False, True):
        SC.MUT, SC.GAP_AS_FRESH = set(), gap
        problems = check(None, gap)
        for p, where in problems[:20]: print("GAP_AS_FRESH=%s %s: %s" % (gap, p, where))
        caught = 0
        for plant in PLANTS:
            b = check(plant, gap)
            caught += bool(b)
            print("  GAP_AS_FRESH=%-5s plant %-22s %s (%s)" % (gap, plant, "caught" if b else "NOT CAUGHT",
                                                              ", ".join(sorted({p for p, _ in b}))))
            if not b: problems.append(("plant", plant))
        SC.MUT, SC.GAP_AS_FRESH = set(), gap
        for fid, ok in findings(gap):
            print("  GAP_AS_FRESH=%-5s finding %-14s %s" % (gap, fid, "reproduced" if ok else "NOT REPRODUCED"))
            if not ok: problems.append(("finding", fid))
        lines.append("RESULT: %s: GAP_AS_FRESH=%s: %d cases, order-free over permutations, purge below a chain, "
                     "purge safety, 5 findings; %d of %d planted breaks caught"
                     % ("ok" if not problems else "FAIL", gap, len(CASES), caught, len(PLANTS)))
        fails += bool(problems)
    # where the two flag values differ
    diff = []
    for name, rows, exp, conc, _ in CASES:
        SC.MUT = set()
        SC.GAP_AS_FRESH = False; r0 = SC.reader_of(rows)
        SC.GAP_AS_FRESH = True; r1 = SC.reader_of(rows)
        ts = probes_of(rows)
        d = [t for t in ts if r0.holder(t) != r1.holder(t)]
        if d or set(r0.concluded) != set(r1.concluded): diff.append((name, d[:3]))
    SC.GAP_AS_FRESH = False
    print("cases where GAP_AS_FRESH False and True differ: %d" % len(diff))
    for name, d in diff: print("  - %s (holders differ at t=%s)" % (name, d))
    for l in lines: print(l)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
