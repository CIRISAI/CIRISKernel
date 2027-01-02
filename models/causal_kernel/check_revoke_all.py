#!/usr/bin/env python3
"""
check_revoke_all.py: a key's revocation with no `revoked_after` is REVOKE-ALL (key_end.py; rust `key_end::KeyEndRow::revocation`
returns `(key, Option<T>)`, `key_end::Reach`; CC 2.4.1.1: "Absent member = revoke-all", "every row the key signed is then
void", the voices of settled and acknowledged acts apart, "a later revocation MAY lower it and MUST NOT raise it ... the effective bound is the minimum `revoked_after` across
all of them, absent-member sorting as negative infinity").

The cases: a presented bound answers as before (no answer moves); an absent bound voids every row of the key, those in the
revocation's past included, and the key is never live; a reader's final count or taken-up line keeps nothing the key
signed alone under revoke-all, and a voice in a count stands in the revocation's past or in a final count; with several revocations the bound is the minimum, an absent one the least, and a later one never raises it
(either id order); the bytes kept under a revoke-all (the revocation and its past).
And the planted breaks of key_end.py (and seat.py's revoked_after_unread), each of which must change a case.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/revoke_all.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

rec, att, revoke = KE.rec, KE.att, KE.revoke
P = rec("pK", "K", 0, 9)
A1 = att("a1", "K", 2, "pK")
A2 = att("a2", "K", 6, "pK")
BASE = [P, A1, A2]
BOTH = ("a1", "a2")

# (name, rows, [(ask, want)]); an ask is (kind, ...):
#   live key now | ended key now | counts row key | counts_final row key [final ids] | revoked key at (None: no instant)
#   in_force record now | bytes now
CASES = [
    ("a presented bound answers as before: ra 4, the row at 2 in its past counts, the row at 6 does not",
     BASE + [revoke("v", "K", 4, names=BOTH)],
     [(("counts", "a1", "K"), True), (("counts", "a2", "K"), False), (("live", "K", 3), True), (("live", "K", 4), False),
      (("ended", "K", 3), False), (("ended", "K", 4), True), (("revoked", "K", 3), False), (("revoked", "K", 4), True),
      (("revoked", "K", None), True), (("in_force", "pK", 3), True), (("in_force", "pK", 5), False)]),
    ("an absent revoked_after is revoke-all: no row of the key counts, though both are in the revocation's past",
     BASE + [revoke("v", "K", None, names=BOTH)],
     [(("counts", "a1", "K"), False), (("counts", "a2", "K"), False)]),
    ("and the key is never live, at any instant",
     BASE + [revoke("v", "K", None, names=BOTH)],
     [(("live", "K", 0), False), (("live", "K", 3), False), (("ended", "K", 0), True), (("ended", "K", 3), True),
      (("in_force", "pK", 0), False), (("in_force", "pK", 3), False)]),
    ("and it has revoked itself at every instant, and with none",
     BASE + [revoke("v", "K", None, names=BOTH)],
     [(("revoked", "K", 0), True), (("revoked", "K", 5), True), (("revoked", "K", None), True)]),
    ("revoke-all keeps the revocation and its past, and nothing else of the key",
     BASE + [rec("pF", "F", 0, 9), att("f1", "F", 3, "pF"), revoke("v", "K", None, names=("a1",))],
     [(("bytes", 3), ["a1", "f1", "pF", "pK", "v"])]),
    ("a final count keeps a late row against a presented bound",
     BASE + [revoke("v", "K", 4, names=("a1",))],
     [(("counts", "a2", "K"), False), (("counts_final", "a2", "K", ["a2"]), True)]),
    ("but keeps nothing signed alone against revoke-all",
     BASE + [revoke("v", "K", None, names=("a1",))],
     [(("counts", "a1", "K"), False), (("counts_final", "a2", "K", ["a2"]), False)]),
    ("a voice in a count, beside it: a final count keeps it, in the revocation's past it stands, and otherwise it falls",
     BASE + [ST.cosign("c1", "K", "x"), ST.cosign("c2", "K", "x"), revoke("v", "K", None, names=("c1",))],
     [(("counts", "c1", "K"), True), (("counts", "c2", "K"), False), (("counts_final", "c2", "K", ["c2"]), True)]),
    ("several revocations, one absent: the bound is the least, so revoke-all",
     BASE + [revoke("v1", "K", 9, names=("a1",)), revoke("v2", "K", None, names=BOTH)],
     [(("counts", "a1", "K"), False), (("live", "K", 0), False), (("revoked", "K", 0), True)]),
    ("the absent one first by id: the same",
     BASE + [revoke("v1", "K", None, names=BOTH), revoke("v2", "K", 9, names=("a1",))],
     [(("counts", "a1", "K"), False), (("live", "K", 0), False), (("ended", "K", 0), True)]),
    ("a later revocation lowers the bound: 9 then 5",
     BASE + [revoke("v1", "K", 9, names=BOTH), revoke("v2", "K", 5, names=BOTH)],
     [(("live", "K", 4), True), (("live", "K", 5), False), (("live", "K", 8), False), (("counts", "a2", "K"), False),
      (("revoked", "K", 4), False), (("revoked", "K", 5), True)]),
    ("and never raises it: 5 then 9, the bound is still 5",
     BASE + [revoke("v1", "K", 5, names=BOTH), revoke("v2", "K", 9, names=BOTH)],
     [(("live", "K", 4), True), (("live", "K", 5), False), (("live", "K", 8), False), (("counts", "a2", "K"), False),
      (("revoked", "K", 4), False), (("revoked", "K", 5), True), (("counts", "a1", "K"), True)]),
]
PLANTS = ("revoke_all_unread", "revoke_bound_last", "revoke_all_past_counts", "revoke_all_own_line",
          "revoked_after_unread")


def ask(rows, a):
    S = KE.state(rows)
    k = a[0]
    if k == "live":
        return KE.live(S, a[1], a[2])
    if k == "ended":
        return KE.ended(S, a[1], a[2])
    if k == "counts":
        return KE.counts_by(S, a[1], a[2])
    if k == "counts_final":
        return KE.counts_by(S, a[1], a[2], None, frozenset(a[3]))
    if k == "revoked":
        return ST.key_revoked(list(S.Cs), a[1], a[2])
    if k == "in_force":
        return KE.record_in_force(S, a[1], a[2])
    if k == "bytes":
        return sorted(KE.bytes_retained(S, a[1]))
    raise ValueError(k)


def check(plant=None):
    KE.MUT.clear()
    ST.MUT.discard("revoked_after_unread")
    if plant == "revoked_after_unread":
        ST.MUT.add(plant)
    elif plant:
        KE.MUT.add(plant)
    try:
        return ["%s: %s got %r" % (n, a, ask(rows, a)) for n, rows, asks in CASES for a, want in asks
                if ask(rows, a) != want]
    finally:
        KE.MUT.clear()
        ST.MUT.discard("revoked_after_unread")


def fixture():
    cases = []
    for n, rows, asks in CASES:
        cases.append({"name": n, "rows": [{k: _enc(v) for k, v in r.items()} for r in rows],
                      "asks": [{"ask": list(a), "want": ask(rows, a)} for a, _ in asks]})
    return {"source": "models/causal_kernel/check_revoke_all.py", "ceil": KE.CEIL, "cases": cases}


def _enc(v):
    if isinstance(v, (set, frozenset)):
        return sorted(v)
    if isinstance(v, tuple):
        return [_enc(x) for x in v]
    return v


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-24s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    n = sum(len(a) for _, _, a in CASES)
    print("RESULT: %s: %d asks in %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), n, len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
