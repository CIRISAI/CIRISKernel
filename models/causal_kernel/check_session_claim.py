#!/usr/bin/env python3
"""
check_session_claim.py: the session claim `session:claim:v1` (CC 3.1.3.1, final text; session_claim.py).

The final text, as the model reads it: the holder is "the earliest place ... A claim's place is its `claimed_at`, and a
renewal keeps the place of the claim it renews." "A row that carries `held_since` keeps that place or concludes
nothing, `session_renewal_mismatch`. A claimant whose lease lapsed signs a fresh claim with no `held_since`."
"A superseded row stays live until its successor's `claimed_at`, never before." "A reader checks one hop. It drops a
claim row only once that row has expired and no row superseding it is live, and it drops the oldest row of a chain
first." "A dropped claim row leaves a stub of its id, its signer, `claimed_at`, `held_since` and `valid_until`, so a
late renewal of it is judged as it would be where the row is held."

Part 1. Named cases: rows, the conclusions drawn, the rows recording `session_renewal_mismatch`, and the holder at
named instants (several are the former counterexamples of F1, F2, F3, F5, now with the convergent outcome).
Part 2. Order-freeness: for every permutation of arrival (all up to 6 rows; else 400 sampled, seed 1) the conclusions,
the mismatch reasons and the holder at every probe instant are the same.
Part 3. Purge below a chain: reader B purged the first row of a chain of renewals; same holders as the reader that
kept it. The chain form (place = claimed_at of the first row of the HELD chain) diverges here.
Part 4. Purge sweep (the main convergence claim): over arrival orders AND permitted purge sequences (seeded random
walks over each case: rows arrive one at a time, the reader's clock advances through the probe instants, any permitted
row may be dropped at the clock), a reader that ends with all the rows arrived has the same conclusions, the same
reasons, and the same holder at every probe at or after its last purge time as a reader that purged nothing.
Part 5. Properties (formerly findings, now holding), each with its former counterexample:
    F1  a superseded row stays live until its successor's claimed_at: readers with and without the renewal agree
        before it.
    F2  the oldest row of a chain is dropped first: a shortening renewal cannot be dropped ahead of its predecessor,
        so the predecessor never revives.
    F3  a stub keeps the dropped row's place for a late renewal: a late sibling is judged as at a holding reader.
    F5  a row is not dropped before it expires: a future-dated row stays.

Planted breaks (session_claim.py's MUT): same_signer_unread, gap_unread, held_since_unread, bound_unread,
superseded_still_live, tie_by_highest, chain_form, retroactive_supersede (F1), purge_any_order (F2),
purge_no_stub (F3), purge_before_expiry (F5).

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
MM = "session_renewal_mismatch"

# (name, rows, {t: holder}, concluded ids, ids recording session_renewal_mismatch)
A1, A2, A3 = (R("A1", "A", 0, 80000), R("A2", "A", 70000, 150000, 0, "A1"), R("A3", "A", 140000, 220000, 0, "A2"))
CASES = [
    ("a fresh claim alone", [R("a", "A", 0, 1000)], {-1: None, 0: "A", 999: "A", 1000: None}, {"a"}, set()),
    ("two fresh claims: earliest wins", [R("b", "B", 0, 1000), R("a", "A", 10, 1000)],
     {5: "B", 20: "B", 1000: None}, {"a", "b"}, set()),
    ("a tie on claimed_at: lowest signer", [R("b", "B", 5, 100), R("a", "A", 5, 100)], {10: "A"}, {"a", "b"}, set()),
    ("a renewal keeps its place and beats a rival's later fresh claim past the first row's valid_until (F1: A1 live before A2)",
     [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("B", "B", 1000, 2000)],
     {500: "A", 950: "A", 1500: "A", 1950: "B", 2000: None}, {"A1", "A2", "B"}, set()),
    ("a renewal past first+24h still holds (chain of three), over a rival claimed between (F1: A1, A2 live before their successors)",
     [A1, A2, A3, R("B", "B", 100000, 180000)],
     {50000: "A", 100000: "A", 145000: "A", 160000: "A", 200000: "A", 220000: None}, {"A1", "A2", "A3", "B"}, set()),
    ("early release: a shorter renewal ends the claim at its own valid_until (F1, F2: A1 live until A2, then none)",
     [R("A1", "A", 0, 1000), R("A2", "A", 100, 200, 0, "A1")], {50: "A", 150: "A", 500: None}, {"A1", "A2"}, set()),
    ("a rival's row superseding the incumbent's row (fails a) concludes nothing, records the mismatch; the incumbent holds",
     [R("A1", "A", 0, 1000), R("B2", "B", 500, 1500, 0, "A1")], {700: "A", 1200: None}, {"A1"}, {"B2"}),
    ("a gap renewal (fails b) concludes nothing and records the mismatch; the claimant must sign fresh (flag gone)",
     [R("A1", "A", 0, 1000), R("A2", "A", 1000, 2000, 0, "A1"), R("B", "B", 1200, 2200)],
     {500: "A", 1100: None, 1500: "B", 2100: "B"}, {"A1", "B"}, {"A2"}),
    ("a gap renewal against an earlier rival: the rival holds after the first row",
     [R("A1", "A", 0, 1000), R("A2", "A", 1000, 2000, 0, "A1"), R("B", "B", 500, 2500)],
     {700: "A", 1500: "B"}, {"A1", "B"}, {"A2"}),
    ("a mismatched held_since (fails c, backdated) concludes nothing and records the mismatch",
     [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, -500, "A1"), R("B", "B", 300, 1800)],
     {500: "A", 1200: "B"}, {"A1", "B"}, {"A2"}),
    ("held_since without supersedes, and supersedes without held_since, conclude nothing, session_renewal_mismatch",
     [R("A1", "A", 0, 1000), R("A2", "A", 500, 1500, None, "A1"), R("Y", "Y", 0, 100, 3)],
     {50: "A", 700: "A", 1200: None}, {"A1"}, {"A2", "Y"}),
    ("two renewals of one row by the same signer carry one place",
     [R("A1", "A", 0, 1000), R("A2a", "A", 900, 1900, 0, "A1"), R("A2b", "A", 950, 2100, 0, "A1"),
      R("B", "B", 1500, 2500)], {500: "A", 1000: "A", 2000: "A", 2200: "B"}, {"A1", "A2a", "A2b", "B"}, set()),
    ("a backdated fresh claim within 24 h beats an incumbent in its first 24 h",
     [R("A", "A", 1000, 5000), R("B", "B", -5000, 60000)], {2000: "B", 61000: None}, {"A", "B"}, set()),
    ("a fresh claim backdated over 24 h is dead after claimed_at + 86400; a longer one concludes nothing",
     [R("A", "A", 1000, 80000), R("C1", "C", -100000, -100000 + D), R("C2", "C", -100000, 100000)],
     {-100000: "C", -13601: "C", -13600: None, 2000: "A"}, {"A", "C1"}, set()),
    ("a renewal whose predecessor is not held waits", [R("A2", "A", 900, 1900, 0, "A1")], {950: None}, set(), set()),
    ("a renewal of a row that concluded nothing (over the bound) concludes nothing, session_renewal_mismatch",
     [R("A1", "A", 0, 100000), R("A2", "A", 50000, 60000, 0, "A1")], {55000: None}, set(), {"A2"}),
    ("a row renewing a gap row (flag gone: F4 no longer): the gap row concluded nothing, so its renewal is a mismatch too; the rival holds",
     [R("A1", "A", 0, 1000), R("G", "A", 1200, 2200, 0, "A1"), R("G2", "A", 2000, 3000, 0, "G"),
      R("B", "B", 1100, 3000)], {1300: "B", 2500: "B"}, {"A1", "B"}, {"G", "G2"}),
    ("seven rows, mixed: chain, a rival fresh claim, a rival supersede, a stray held_since, an over-long claim (F1: A2 holds at 100000)",
     [A1, A2, A3, R("C", "C", 60000, 146000), R("X", "X", 100, 500, 0, "A1"), R("Y", "Y", 10, 20, 3),
      R("Z", "Z", 0, 200000)], {10: "A", 100000: "A", 145000: "A", 150000: "A"}, {"A1", "A2", "A3", "C"}, {"X", "Y"}),
    ("a renewal of a row which concluded nothing (over the bound) concludes nothing, session_renewal_mismatch",
     [R("A1", "A", 0, 100000), R("A2", "A", 50, 1050, 0, "A1"), R("B", "B", 10, 2000)],
     {60: "B", 1500: "B"}, {"B"}, {"A2"}),
    ("a renewal of a mismatch row concludes nothing too",
     [R("A1", "A", 0, 1000), R("X", "X", 100, 1100, 0, "A1"), R("X2", "X", 500, 1500, 0, "X")],
     {50: "A", 1200: None}, {"A1"}, {"X", "X2"}),
    # the former counterexamples, now with the convergent outcome
    ("F1: a rival between the incumbent's claimed_at and the renewal's: the incumbent holds throughout",
     [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("B", "B", 400, 1500)],
     {500: "A", 950: "A", 1500: "A", 1950: None}, {"A1", "A2", "B"}, set()),
    ("F2: a shortening renewal, expired: the predecessor is superseded for good, nobody holds",
     [R("P", "A", 0, 1000), R("S", "A", 100, 200, 0, "P")], {50: "A", 150: "A", 300: None, 1000: None},
     {"P", "S"}, set()),
    ("F3: a late sibling renewal of a row a reader may have dropped (rival claims late)",
     [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("A3", "A", 1800, 2800, 0, "A2"),
      R("A2x", "A", 950, 5000, 0, "A1"), R("B", "B", 1500, 6000)],
     {500: "A", 2000: "A", 4000: "A", 5500: "B"}, {"A1", "A2", "A3", "A2x", "B"}, set()),
    ("F5: a future-dated row", [R("f", "A", 1000, 2000), R("g", "B", 0, 500)],
     {250: "B", 500: None, 1500: "A", 2000: None}, {"f", "g"}, set()),
]
CHAIN = [A1, A2, A3, R("C", "C", 60000, 146000)]
CHAIN_PROBES = [10, 75000, 100000, 140000, 145000, 146000, 150000, 200000]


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


def state(rd, ts):
    return (dict(rd.concluded), dict(rd.reasons), [rd.holder(t) for t in ts])


def check_cases():
    bad = []
    for name, rows, exp, conc, reasons in CASES:
        rd = SC.reader_of(rows)
        for t, h in exp.items():
            if rd.holder(t) != h: bad.append(("case", "%s: t=%s got %s want %s" % (name, t, rd.holder(t), h)))
        if set(rd.concluded) != conc: bad.append(("case", "%s: concluded %s want %s" % (name, sorted(rd.concluded), sorted(conc))))
        if set(rd.reasons) != reasons or set(rd.reasons.values()) - {MM}:
            bad.append(("case", "%s: mismatch rows %s want %s" % (name, sorted(rd.reasons), sorted(reasons))))
    return bad


def check_order_free():
    bad, rng = [], random.Random(1)
    for name, rows, *_ in CASES:
        ts = probes_of(rows)
        ref = None
        for p in orders(rows, rng):
            got = state(SC.reader_of(p), ts)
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
        late = [t for t in CHAIN_PROBES if t >= 145000]
        if b.concluded != full.concluded or [b.holder(t) for t in late] != [full.holder(t) for t in late]:
            bad.append(("purge_below_chain", "holders differ after purging A1: %s vs %s" % (
                [b.holder(t) for t in late], [full.holder(t) for t in late]))); break
    return bad


def walk(rows, order, ts, rng):
    """One reader: rows arrive in `order`; between arrivals the clock may advance and random permitted rows drop.
    Returns (reader, last purge time or None)."""
    rd, ci, last = SC.Reader(), 0, None
    def tick():
        nonlocal ci, last
        ci = min(len(ts) - 1, ci + rng.choice((0, 1, 1, 2, 4)))
        for _ in range(rng.choice((0, 1, 2, 5))):
            ok = [i for i in sorted(rd.held) if rd.purgeable(i, ts[ci])]
            if not ok: break
            rd.purge(rng.choice(ok), ts[ci]); last = ts[ci]
    for r in order:
        rd.receive(r)
        if rng.random() < 0.6: tick()
    for _ in range(4): tick()
    for _ in range(len(ts)):                       # run the clock to the end, dropping what is permitted
        if rng.random() < 0.5: tick()
    return rd, last


def check_purge_sweep(trials=150):
    bad = []
    for name, rows, *_ in CASES:
        ts = probes_of(rows)
        ref = state(SC.reader_of(rows), ts)
        rng = random.Random(7)
        for _ in range(trials):
            order = list(rows); rng.shuffle(order)
            rd, last = walk(rows, order, ts, rng)
            lo = ts[0] if last is None else last
            got = state(rd, ts)
            same = got[0] == ref[0] and got[1] == ref[1] and all(g == w for t, g, w in zip(ts, got[2], ref[2]) if t >= lo)
            if not same:
                bad.append(("purge_sweep", "%s: order %s, last purge %s" % (name, [r["id"] for r in order], last))); break
    return bad


def check_properties():
    bad = []
    def want(label, ok):
        if not ok: bad.append(("property", label))
    # F1: with and without the renewal, the incumbent holds before the renewal's claimed_at
    rows = [R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("B", "B", 400, 1500)]
    want("F1", SC.reader_of(rows[:1] + rows[2:]).holder(500) == "A" == SC.reader_of(rows).holder(500)
         and SC.reader_of(rows).holder(899) == "A")
    # F2: the shortening renewal cannot go before its predecessor; the predecessor never revives
    p, s = R("P", "A", 0, 1000), R("S", "A", 100, 200, 0, "P")
    x = SC.reader_of([s, p])
    ok = not x.purgeable("S", 300) and not x.purgeable("P", 300) and not x.purgeable("P", 999) and x.purgeable("P", 1000)
    if ok:
        x.purge("P", 1000); ok = x.purgeable("S", 1000) and x.holder(1000) is None
    want("F2", ok and SC.reader_of([p, s]).holder(300) is None)
    # F3: a late sibling renewal of a dropped row is judged as at a holding reader (and a late mismatch likewise)
    a1, a2, a3 = R("A1", "A", 0, 1000), R("A2", "A", 900, 1900, 0, "A1"), R("A3", "A", 1800, 2800, 0, "A2")
    late = [R("A2x", "A", 950, 5000, 0, "A1"), R("A2y", "A", 950, 5000, 7, "A1")]
    ra, rb = SC.reader_of([a1, a2, a3]), SC.reader_of([a1, a2, a3])
    want("F3 purge", rb.purgeable("A1", 2000))
    if rb.purgeable("A1", 2000): rb.purge("A1", 2000)
    for l in late: ra.receive(l); rb.receive(l)
    want("F3", ra.holder(4000) == "A" == rb.holder(4000) and ra.concluded == rb.concluded and ra.reasons == rb.reasons == {"A2y": MM}
         and rb.holder(2000) == ra.holder(2000))
    # F5: a future-dated row is not dropped before it expires
    f = SC.reader_of([R("f", "A", 1000, 2000)])
    want("F5", not f.purgeable("f", 500) and not f.purgeable("f", 1500) and not f.purgeable("f", 1999) and f.purgeable("f", 2000))
    return bad


def check(plant=None):
    SC.MUT = {plant} if plant else set()
    try:
        return check_cases() + check_order_free() + check_chain_purge() + check_purge_sweep() + check_properties()
    finally:
        SC.MUT = set()


PLANTS = ("same_signer_unread", "gap_unread", "held_since_unread", "bound_unread", "superseded_still_live",
          "tie_by_highest", "chain_form", "retroactive_supersede", "purge_any_order", "purge_no_stub",
          "purge_before_expiry")


def main():
    problems = check(None)
    for p, where in problems[:20]: print("%s: %s" % (p, where))
    caught = 0
    for plant in PLANTS:
        b = check(plant)
        caught += bool(b)
        print("  plant %-22s %s (%s)" % (plant, "caught" if b else "NOT CAUGHT", ", ".join(sorted({p for p, _ in b}))))
        if not b: problems.append(("plant", plant))
    print("RESULT: %s: %d cases, order-free over permutations, purge below a chain, purge sweep over arrival orders "
          "and purge sequences, 4 properties (F1 F2 F3 F5); %d of %d planted breaks caught"
          % ("ok" if not problems else "FAIL", len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
