#!/usr/bin/env python3
"""
check_claims.py: a signer's claim and who may end it (claims.py; rust `derived::claims_withdrawn`).

The cases: the subject of a config row (the node it is about) withdraws its owner's row through `withdraws.admits`
(rule 2: a key the row names, by person, no affiliation); a stranger, a recants, a withdrawal naming another row and an
affiliation's key do not; the owner's later claim naming the withdrawal stands. And the planted breaks of claims.py.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes tests/fixtures/claims_withdrawn.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import claims as CL  # noqa: E402

R = CL.row
PERSONS = {"N": "pN", "N2": "pN", "O": "pO"}
A1 = R("a1", "O", "scores", "K", (), ("N",))
W = {"persons": PERSONS}
CASES = [
    # (name, rows, readings, want)
    ("the claim of the owner stands", [A1], W, {("O", "K"): "stands a1"}),
    ("the subject withdraws its owner's config row", [A1, R("w", "N", "withdraws", "K", ("a1",))], W,
     {("O", "K"): "ended w"}),
    ("another key of the subject's person withdraws it", [A1, R("w", "N2", "withdraws", "K", ("a1",))], W,
     {("O", "K"): "ended w"}),
    ("a stranger's withdrawal ends nothing", [A1, R("w", "X", "withdraws", "K", ("a1",))], W,
     {("O", "K"): "stands a1", ("X", "K"): "ended w"}),
    ("the subject's recants ends nothing of another's", [A1, R("w", "N", "recants", "K", ("a1",))], W,
     {("O", "K"): "stands a1", ("N", "K"): "ended w"}),
    ("a withdrawal naming another row ends nothing", [A1, R("b", "O", "scores", "L", (), ("N",)), R("w", "N", "withdraws", "K", ("b",))], W,
     {("O", "K"): "stands a1", ("O", "L"): "ended w"}),
    ("a subject that is an affiliation's key withdraws nothing", [A1, R("w", "N", "withdraws", "K", ("a1",))],
     {"persons": PERSONS, "affiliations": ("N",)}, {("O", "K"): "stands a1", ("N", "K"): "ended w"}),
    ("the owner's later claim naming the withdrawal stands",
     [A1, R("w", "N", "withdraws", "K", ("a1",)), R("a2", "O", "scores", "K", ("w",), ("N",))], W,
     {("O", "K"): "stands a2"}),
    ("the owner's own withdrawal still ends it", [A1, R("w", "O", "withdraws", "K", ("a1",))], W, {("O", "K"): "ended w"}),
    ("the subject withdraws one of two concurrent rows: the other still speaks",
     [A1, R("a2", "O", "scores", "K", (), ("N",)), R("w", "N", "withdraws", "K", ("a1",))], W,
     {("O", "K"): "split a2+w"}),
    ("the node's value row concurrent with its withdrawal of the owner's row keeps its claim",
     [A1, R("n1", "N", "scores", "K", (), ("N",)), R("w", "N", "withdraws", "K", ("a1",))], W,
     {("O", "K"): "ended w", ("N", "K"): "stands n1"}),
    ("a withdrawal naming the owner's row and its own value row is the node's own head",
     [A1, R("n1", "N", "scores", "K", (), ("N",)), R("w", "N", "withdraws", "K", ("a1", "n1"))], W,
     {("O", "K"): "ended w", ("N", "K"): "ended w"}),
]
PLANTS = ("subject_unread", "any_signer", "recant_foreign", "names_unread", "foreign_withdraw_is_claim")


def got(rows, Wd, withdrawn=True):
    return {k: v for k, v in CL.claims(rows, Wd, withdrawn).items()}


def check(plant=None):
    CL.MUT.clear()
    if plant:
        CL.MUT.add(plant)
    try:
        return ["%s: got %s" % (n, got(rows, Wd)) for n, rows, Wd, want in CASES if got(rows, Wd) != want]
    finally:
        CL.MUT.clear()


def fixture():
    def enc(r):
        return dict(r, names=list(r["names"]), subjects=list(r["subjects"]))
    cases = [{"name": n, "rows": [enc(r) for r in rows], "persons": dict(Wd.get("persons") or {}),
              "affiliations": list(Wd.get("affiliations") or ()),
              "want": [[s, k, v] for (s, k), v in sorted(got(rows, Wd).items())]} for n, rows, Wd, want in CASES]
    return {"source": "models/causal_kernel/check_claims.py", "cases": cases}


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-18s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
