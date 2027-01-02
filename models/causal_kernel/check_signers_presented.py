#!/usr/bin/env python3
"""
check_signers_presented.py: a row several keys signed reads the same whichever of them is presented as its signer, and one
signer of a counted row cannot undo it alone (rules page F3, F4, D14).

The rules checked, each as cases with the answer stated (check_key_person.SP_FX, which the crate reads too), each case in
every order its rows arrive in:
  S1  a row of the target is any row the target signed, as signer or cosigner (its sign of life, in the receipt rule, in the
      recount, and in the rows read for silence);
  S2  a proposal signed by several: every counted signer's signature is a yes; its proposer's withdrawal works only where
      exactly one counted voice signed it; wherever the opener is left out of a count, all its counted signers are;
  S3  a withdrawal before the joiner accepts ends the offer only where the withdrawer is its lone conferrer (the one reading,
      `off_ended`): a count's signer, a cosigner, a key with no standing end nothing;
  S4  the recount makes nobody gone by a withdrawal unless it ends that key's seat (the same function);
  S5  a counted admission's joiner consent is read from every signer of the row, not from the cosigners alone;
  S7  the proposal a joiner's acceptance names is its proposer's, whichever key a store presents as the admission's signer
      (#224: a key that is no member, or whose key ended, presented as signer must not stand for the proposer).
And the planted breaks of the model (seat.MUT), each of which must change one of these answers.
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_key_person as K  # noqa: E402
import check_acts as A  # noqa: E402
import check_trust_rows as T  # noqa: E402

ST, CK = K.ST, K.CK
PLANTS = ["sign_of_life_signer", "proposer_is_signer", "withdraw_any_signer", "withdraw_before_any_signer",
          "gone_any_withdrawal", "present_cosigners_only", "present_proposer_signer", "added_signer_counts", "batch_signers_as_presented"]


def orders(rows):
    """Every order of the rows after the first (all of them where there are six or fewer, else 24 seeded shuffles)."""
    head, tail = list(rows[:1]), list(rows[1:])
    if len(tail) <= 6:
        for p in itertools.permutations(tail):
            yield head + list(p)
    else:
        rnd = random.Random(7)
        for _ in range(24):
            t = list(tail)
            rnd.shuffle(t)
            yield head + t


def admission(pres):
    """A counted admission of X to the room, X one of its signers (consenting), with the rows `present` gives it."""
    r = A.grp("r", "offer", "X", "member", None, signer=pres[0], cosigners=tuple(pres[1]))
    rows = list(ST.present([A.GM4, r]))
    S = CK.concluded(CK.kept(rows), lambda q, P, past: ST.seat_rule(q, P, past))
    return sorted(ST.Seats(S).holders("member", "g")), bool(S.C.get("r")), sorted(x["id"] for x in rows if "~" in x["id"])


def problems_cases():
    out = []
    for c in K.SP_FX:
        name, rows, want = c[0], c[1], c[-1]
        for o in orders(rows):
            got = K.landed_fx((name, o) + tuple(c[2:]))
            if got != want:
                out.append("%s: reads %s, expected %s" % (name, got, want))
                break
    return out


def problems_admission():
    out = []
    for pres in (("A", ("B", "C", "X")), ("X", ("A", "B", "C")), ("B", ("X", "A", "C"))):
        got = admission(pres)
        if got != (["A", "B", "C", "D", "X"], True, ["pa~r~X", "pp~r~X"]):
            out.append("S5 a counted admission signed by the joiner (%s presented): %s" % (pres[0], got))
    return out


def problems_proposer():
    """S7: the admission of X is the same whichever of its keys is presented as its signer; the acceptance names the
    proposal `prop` of member B. Presented with Q (no member) as signer, the proposer is still B."""
    out = []
    for signer, cos in (("A", ("B", "C", "Q")), ("Q", ("A", "B", "C")), ("C", ("A", "B", "Q"))):
        note = CK.row("prop", "note", "B", ("g",))
        acc = ST.accept("acc", "X", None, ("prop",), scope="member", obj="g")
        r = A.grp("r", "offer", "X", "member", None, signer=signer, cosigners=cos, cites=("acc",))
        S = CK.concluded(CK.kept(list(ST.present([A.GM4, note, acc, r]))), lambda q, P, past: ST.seat_rule(q, P, past))
        got = (bool(S.C.get("r")), sorted(ST.Seats(S).holders("member", "g")))
        if got != (True, ["A", "B", "C", "D", "X"]):
            out.append("S7 the proposal is B's, %s presented as the signer: %s" % (signer, got))
    return out


BATCH = ("r97 B5", "B12 control", "r97 seat B4", "r99 k3", "r99 k4")


def problems_batch():
    """S6: a stranger's signature on one row of a batch changes nothing (the batch is formed from the signers with standing)."""
    out = []
    for c in T.CASES + T.SEATED:
        if not c[0].startswith(BATCH) or "a stranger signs" in c[0]: continue
        seated = c in T.SEATED
        read = (lambda x: T.seated_answers(x)) if seated else (lambda x: T.answers(x)[0])
        base = read(c)
        for rid in ("syb", "dde"):
            rows = [dict(r, cosigners=tuple(r.get("cosigners", ())) + ("ZZ",)) if r["id"] == rid else r for r in c[1]]
            if rows == c[1]: continue
            got = read((c[0], rows) + tuple(c[2:]))
            if got != base:
                out.append("S6 %s: a stranger's signature on %s changes the answer %s to %s" % (c[0][:60], rid, base, got))
    return out


def check(plant=None):
    if plant:
        ST.MUT.add(plant)
    try:
        return problems_cases() + problems_admission() + problems_proposer() + problems_batch()
    finally:
        if plant:
            ST.MUT.discard(plant)


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-28s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(K.SP_FX) + 6, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
