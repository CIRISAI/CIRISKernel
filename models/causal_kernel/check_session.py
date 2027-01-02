#!/usr/bin/env python3
"""
check_session.py: which occurrence holds a session (session.py; CC 3.1.3.1; SESSION_HOLDER.md): the named cases, each read with
the claims in both orders (the answer is the same), and the planted breaks of session.py, each of which must change a case.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/session.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import session as SS  # noqa: E402

S = 1000
DAY = 86400 * S


def c(i, signer, claimed, until, held=None, sup=None, subject=None, community="c", session="s"):
    return {"id": i, "signer": signer, "subject": subject or signer, "community": community, "session": session,
            "claimed_at": claimed, "valid_until": until, "held_since": held, "supersedes": sup}


NONE = ("none",)
# (name, claims, now, want)
CASES = [
    ("one live claim holds", [c("a1", "A", 0, 100 * S)], 50 * S, ("holder", "A", "a1", 0)),
    ("no claim: unclaimed", [], 50 * S, NONE),
    ("a lapsed claim holds nothing", [c("a1", "A", 0, 100 * S)], 100 * S, NONE),
    ("the end is half-open: live the instant before it", [c("a1", "A", 0, 100 * S)], 100 * S - 1, ("holder", "A", "a1", 0)),
    ("the earliest place holds", [c("b1", "B", 10 * S, 100 * S), c("a1", "A", 20 * S, 100 * S)], 50 * S,
     ("holder", "B", "b1", 10 * S)),
    ("a tie goes to the lowest key", [c("b1", "B", 10 * S, 100 * S), c("a1", "A", 10 * S, 100 * S)], 50 * S,
     ("holder", "A", "a1", 10 * S)),
    ("a tie of three goes to the lowest key", [c("c1", "C", 5, 100 * S), c("a1", "A", 5, 100 * S), c("b1", "B", 5, 100 * S)],
     50 * S, ("holder", "A", "a1", 5)),
    ("a lease of exactly a day folds", [c("a1", "A", 0, DAY)], 50 * S, ("holder", "A", "a1", 0)),
    ("a lease a millisecond over a day is out of the window: the later claim holds",
     [c("a1", "A", 0, DAY + 1), c("b1", "B", 10 * S, 100 * S)], 50 * S, ("holder", "B", "b1", 10 * S)),
    ("a lease far over a day is out of the window", [c("a1", "A", 0, 400 * DAY)], 50 * S, NONE),
    ("a claim that ends where it begins is out of the window", [c("a1", "A", 10 * S, 10 * S)], 5 * S, NONE),
    ("a claim that ends before it begins is out of the window", [c("a1", "A", 10 * S, 5 * S)], 1 * S, NONE),
    ("a renewal of a claim that ends before it begins concludes nothing",
     [c("a1", "A", 10 * S, 5 * S), c("a2", "A", 3 * S, 100 * S, held=10 * S, sup="a1")], 50 * S, NONE),
    ("a claim with no valid_until is no claim", [c("a1", "A", 0, None)], 50 * S, NONE),
    ("a row about another occurrence is no claim of it", [c("a1", "A", 0, 100 * S, subject="B")], 50 * S, NONE),
    ("a row with no session_id is no claim", [c("a1", "A", 0, 100 * S, session=None)], 50 * S, NONE),
    ("a row with no community_id is no claim", [c("a1", "A", 0, 100 * S, community=None)], 50 * S, NONE),
    ("a renewal keeps its claim's place: the earlier claimant still holds",
     [c("a1", "A", 0, 100 * S), c("b1", "B", 50 * S, 300 * S), c("a2", "A", 90 * S, 190 * S, held=0, sup="a1")], 120 * S,
     ("holder", "A", "a2", 0)),
    ("a fresh claim after a lapse takes a new place: the other holds",
     [c("a1", "A", 0, 100 * S), c("b1", "B", 50 * S, 300 * S), c("a2", "A", 110 * S, 190 * S)], 120 * S,
     ("holder", "B", "b1", 50 * S)),
    ("before the renewal begins, the superseded claim holds", [c("a1", "A", 0, 100 * S), c("a2", "A", 60 * S, 160 * S, held=0, sup="a1")],
     50 * S, ("holder", "A", "a1", 0)),
    ("once the renewal begins, it holds", [c("a1", "A", 0, 100 * S), c("a2", "A", 60 * S, 160 * S, held=0, sup="a1")],
     70 * S, ("holder", "A", "a2", 0)),
    ("a chain of renewals keeps the first place",
     [c("a1", "A", 0, 100 * S), c("a2", "A", 60 * S, 160 * S, held=0, sup="a1"),
      c("a3", "A", 120 * S, 220 * S, held=0, sup="a2"), c("b1", "B", 30 * S, 400 * S)], 200 * S, ("holder", "A", "a3", 0)),
    ("a renewal with no held_since concludes nothing: the claim lapses to the other",
     [c("a1", "A", 0, 100 * S), c("b1", "B", 95 * S, 300 * S), c("a2", "A", 90 * S, 190 * S, sup="a1")], 120 * S,
     ("holder", "B", "b1", 95 * S)),
    ("a claim not yet begun does not hold", [c("a1", "A", 60 * S, 160 * S)], 50 * S, NONE),
    ("a held_since with no supersedes concludes nothing",
     [c("a1", "A", 0, 100 * S), c("a2", "A", 90 * S, 190 * S, held=0)], 120 * S, NONE),
    ("a renewal by another key concludes nothing",
     [c("a1", "A", 0, 100 * S), c("b2", "B", 90 * S, 190 * S, held=0, sup="a1")], 120 * S, NONE),
    ("a renewal after the superseded claim ended concludes nothing",
     [c("a1", "A", 0, 100 * S), c("a2", "A", 100 * S, 190 * S, held=0, sup="a1")], 120 * S, NONE),
    ("a held_since that is not the claim's place concludes nothing",
     [c("a1", "A", 0, 100 * S), c("a2", "A", 90 * S, 190 * S, held=10 * S, sup="a1")], 120 * S, NONE),
    ("a renewal of a renewal names the first place, not the renewal's own",
     [c("a1", "A", 0, 100 * S), c("a2", "A", 60 * S, 160 * S, held=0, sup="a1"),
      c("a3", "A", 120 * S, 220 * S, held=60 * S, sup="a2")], 200 * S, NONE),
    ("a renewal of a claim that concluded nothing concludes nothing",
     [c("a1", "A", 0, 2 * DAY), c("a2", "A", 90 * S, 190 * S, held=0, sup="a1")], 120 * S, NONE),
    ("a renewal of a row not held waits", [c("a2", "A", 90 * S, 190 * S, held=0, sup="a1")], 120 * S, ("wait", ["a1"])),
    ("a wait is no pass: another live claim does not decide while a renewal waits",
     [c("b1", "B", 50 * S, 300 * S), c("a2", "A", 90 * S, 190 * S, held=0, sup="a1")], 120 * S, ("wait", ["a1"])),
]

PLANTS = [("lease_unread", "a lease a millisecond over a day is out of the window: the later claim holds"),
          ("lease_inclusive", "a lease of exactly a day folds"),
          ("lease_backwards", "a renewal of a claim that ends before it begins concludes nothing"),
          ("valid_until_optional", "a claim with no valid_until is no claim"),
          ("self_report_unread", "a row about another occurrence is no claim of it"),
          ("latest_wins", "the earliest place holds"),
          ("tie_highest", "a tie goes to the lowest key"),
          ("tie_arrival", "a tie goes to the lowest key"),
          ("held_since_unread", "a renewal keeps its claim's place: the earlier claimant still holds"),
          ("renewal_signer_unread", "a renewal by another key concludes nothing"),
          ("renewal_window_unread", "a renewal after the superseded claim ended concludes nothing"),
          ("held_mismatch_unread", "a held_since that is not the claim's place concludes nothing"),
          ("held_alone_folds", "a held_since with no supersedes concludes nothing"),
          ("supersedes_alone_folds", "a renewal with no held_since concludes nothing: the claim lapses to the other"),
          ("nothing_renews", "a renewal of a claim that concluded nothing concludes nothing"),
          ("superseded_immortal", "once the renewal begins, it holds"),
          ("future_live", "a claim not yet begun does not hold"),
          ("stale_unread", "a lapsed claim holds nothing"),
          ("wait_is_pass", "a renewal of a row not held waits")]


def problems():
    out = []
    for n, cl, now, w in CASES:
        for rev in (False, True):
            got = SS.holder(list(reversed(cl)) if rev else cl, now)
            if got != w:
                out.append("%s: got %s%s" % (n, got, " (claims reversed)" if rev else ""))
    return out


def misses(plant):
    SS.MUT.add(plant)
    try:
        return problems()
    finally:
        SS.MUT.discard(plant)


def fixture():
    assert not problems()
    return {"source": "models/causal_kernel/check_session.py", "max_ms": SS.MAX_MS,
            "cases": [{"name": n, "claims": cl, "now": now, "want": [list(x) if isinstance(x, tuple) else x for x in w]}
                      for n, cl, now, w in CASES]}


def main():
    probs = problems()
    caught = 0
    for mut, case in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") for p in h)
        caught += killed
        print("  plant %-24s %s" % (mut, "caught by %d, kills %r" % (len(h), case) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            probs.append("plant %s not caught by %s" % (mut, case))
    for p in probs:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not probs else "%d problems" % len(probs), len(CASES), caught, len(PLANTS)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
