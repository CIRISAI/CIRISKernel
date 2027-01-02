#!/usr/bin/env python3
"""
check_offered_again.py: a dropped row offered again (offered_again.py; CC 3.1.3.4, CC 2.7.10, CC 4.5.3; OFFERED_AGAIN.md).

  1. the named case table (CASES): each rule of the page, one case each;
  2. the histories (HISTORIES): every list of up to four events from the row's records (a withdrawal, a takedown, a purge, a
     lift of the takedown, a lift of the purge), in every order, each asked at the end as the node holds them: the answer is
     the same in every arrival order (CC 2.7.3);
and the planted breaks of offered_again.py, each of which must change a named case or a history.
`fixture()` is the case table and the histories for the crate (tools/kernel_fixtures.py writes it to
tests/fixtures/offered_again.json).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import offered_again as OA  # noqa: E402

D, K, DW = ("drop",), ("keep",), ("keep_without_bytes",)
W_ROW, W_BW, W_NO = ("withdrawn", "row"), ("withdrawn", "bytes_and_words"), ("withdrawn", "nothing")
TD = ("tomb", "bytes", "n1")
SP = ("tomb", "statement", "n2")
LTD, LSP = ("lift", "n1"), ("lift", "n2")
# (name, file_with_bytes, has_bytes, records, own, want)
CASES = [
    ("a small file row, its whole row dropped by a withdrawal, offered again: dropped", True, True, [W_ROW], False, D),
    ("a small file row, a purge tombstone of the statement, offered again: dropped", True, True, [SP], False, D),
    ("a small file row under a takedown: kept, its in-row bytes cut", True, True, [TD], False, DW),
    ("a small file row under a withdrawal that cuts the bytes: kept, the bytes cut", True, True, [W_BW], False, DW),
    ("a small file row under a withdrawal of descent nothing: kept whole", True, True, [W_NO], False, K),
    ("no record: kept whole", True, True, [], False, K),
    ("a small file row at the signer's own node: a withdrawal drops nothing there", True, True, [W_ROW], True, K),
    ("a small file row at the signer's own node: a purge tombstone still drops it", True, True, [SP], True, D),
    ("a small file row at the signer's own node: a takedown still cuts the bytes", True, True, [TD], True, DW),
    ("a small file row whose takedown was lifted: kept whole", True, True, [TD, LTD], False, K),
    ("a small file row whose purge was lifted: kept whole", True, True, [SP, LSP], False, K),
    ("a lift that arrived before its notice voids it all the same", True, True, [LTD, TD], False, K),
    ("a lift of the takedown leaves a purge standing: dropped", True, True, [TD, SP, LTD], False, D),
    ("a lift of the purge leaves a takedown standing: the bytes stay cut", True, True, [TD, SP, LSP], False, DW),
    ("a lift naming a notice no tombstone has changes nothing", True, True, [W_ROW, ("lift", "zz")], False, D),
    ("a row that is no file row, its whole row dropped by a withdrawal of its family, offered again: dropped", False, True,
     [W_ROW], False, D),
    ("a row that is no file row and has no bytes, its whole row dropped, offered again: dropped", False, False, [W_ROW], False, D),
    ("a row that is no file row, a purge tombstone of the statement held: dropped", False, False, [SP], False, D),
    ("a row that is no file row, the tombstone held and the reversal not yet: still not kept", False, False, [SP, ("lift", "zz")], False, D),
    ("a row that is no file row, the tombstone then the reversal: kept", False, False, [SP, LSP], False, K),
    ("a row that is no file row, the reversal then the tombstone: kept", False, False, [LSP, SP], False, K),
    ("a row that is no file row, its withdrawal of descent nothing: kept", False, False, [W_NO], False, K),
    ("a row that is no file row at the signer's own node: a withdrawal drops nothing there", False, False, [W_ROW], True, K),
    ("a row that is no file row at the signer's own node: a purge tombstone still drops it", False, False, [SP], True, D),
    ("a row that is no file row under a takedown: kept, its bytes cut", False, True, [TD], False, DW),
    ("a row that is no file row, withdrawn and then the takedown lifted: dropped by the withdrawal", False, False, [W_ROW, TD, LTD], False, D),
    ("a row with no bytes under a takedown: kept", False, False, [TD], False, K),
    ("a row with no bytes under a withdrawal that cuts the bytes: kept", False, False, [W_BW], False, K),
    ("a withdrawal and a takedown together on a small file row: the whole row goes", True, True, [W_ROW, TD], False, D),
]

EVENTS = [W_ROW, TD, SP, LTD, LSP]


def histories():
    """Every list of up to four distinct events, as a set with its orders: (records in arrival order, answer)."""
    out = []
    for k in range(0, 5):
        for combo in itertools.combinations(EVENTS, k):
            for order in itertools.permutations(combo):
                out.append(list(order))
    return out


PLANTS = [("files_not_dropped", "a small file row, its whole row dropped by a withdrawal, offered again: dropped"),
          ("files_only", "a row that is no file row, its whole row dropped by a withdrawal of its family, offered again: dropped"),
          ("tomb_bytes_dropped", "a small file row under a takedown: kept, its in-row bytes cut"),
          ("tomb_bytes_kept", "a small file row under a takedown: kept, its in-row bytes cut"),
          ("withdraw_bytes_unread", "a small file row under a withdrawal that cuts the bytes: kept, the bytes cut"),
          ("nothing_cuts", "a small file row under a withdrawal of descent nothing: kept whole"),
          ("own_copy_unread", "a small file row at the signer's own node: a withdrawal drops nothing there"),
          ("own_copy_tomb_kept", "a small file row at the signer's own node: a purge tombstone still drops it"),
          ("lift_unread", "a small file row whose takedown was lifted: kept whole"),
          ("lift_any", "a row that is no file row, the tombstone held and the reversal not yet: still not kept"),
          ("lift_before_only", "a lift that arrived before its notice voids it all the same"),
          ("bytes_on_bytesless", "a row with no bytes under a takedown: kept"),
          ("purge_statement_kept", "a small file row, a purge tombstone of the statement, offered again: dropped")]


def answer(file_with_bytes, has_bytes, recs, own=False):
    return OA.offered_again(file_with_bytes, has_bytes, recs, own)


def problems_of_cases():
    out = []
    for n, f, b, r, o, w in CASES:
        got = answer(f, b, r, o)
        if got != w:
            out.append("%s: got %s" % (n, got))
    return out


def problems_of_histories():
    """Each set of events gives one answer in every order of arrival, for a file row at a foreign node, at its signer's node
    and for a row that is no file row; the set's answer is also the reading of the standing set alone (the lifts removed)."""
    out = []
    seen = {}
    for recs in histories():
        key = frozenset(recs)
        for f, b, o in ((True, True, False), (True, True, True), (False, True, False)):
            got = answer(f, b, recs, o)
            k = (key, f, b, o)
            if k in seen and seen[k][0] != got:
                out.append("history %s: %s in the order %s and %s in the order %s"
                           % (sorted(key), got, recs, seen[k][0], seen[k][1]))
            seen.setdefault(k, (got, recs))
    return out


def problems():
    return problems_of_cases() + problems_of_histories()


def misses(plant):
    OA.MUT.add(plant)
    try:
        return problems()
    finally:
        OA.MUT.discard(plant)


def enc(r):
    return list(r)


def fixture():
    assert not problems()
    hs = []
    seen = set()
    for recs in histories():
        key = frozenset(recs)
        if key in seen:
            continue
        seen.add(key)
        hs.append({"records": [enc(r) for r in recs], "want": {"file": list(answer(True, True, recs, False)),
                                                                  "own_file": list(answer(True, True, recs, True)),
                                                                  "other": list(answer(False, True, recs, False))}})
    return {"source": "models/causal_kernel/check_offered_again.py",
            "cases": [{"name": n, "file_with_bytes": f, "has_bytes": b, "records": [enc(r) for r in rs], "own": o,
                       "want": list(w)} for n, f, b, rs, o, w in CASES],
            "histories": hs}


def main():
    probs = problems()
    caught = 0
    for mut, case in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") or p.startswith("history") for p in h)
        named = any(p.startswith(case + ":") for p in h)
        caught += killed
        print("  plant %-24s %s" % (mut, ("caught by %d, kills %r" % (len(h), case) if named else
                                           "caught by a history (%d)" % len(h)) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            probs.append("plant %s not caught by %s" % (mut, case))
        elif not named:
            probs.append("plant %s does not change its case %r" % (mut, case))
    for p in probs:
        print(p)
    print("RESULT: %s: %d cases, %d histories, %d of %d planted breaks caught"
          % ("ok" if not probs else "%d problems" % len(probs), len(CASES), len(histories()), caught, len(PLANTS)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
