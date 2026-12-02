#!/usr/bin/env python3
"""
check_erasure.py: may a row be erased (erasure.py; CC 4.5.3, CC 4.5.5, CC 2.4.1.1, CC 2.7.10; 0.6.10).

  1. the TABLE: the pinned `erasure_route` column against the family model's own `closed` word (data/family_model.json),
     read separately: every family with a `closed` word has a route that names it (and `none` alone), every gap is
     undecided, and legal hold is no route (no family's cell reads it);
  2. the named case table (CASES): the three acts at each plane over each route, the legal-hold freeze;
and the planted breaks of erasure.py, each of which must change a named case.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/erasure.json).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import erasure as ER  # noqa: E402
import withdraws as WD  # noqa: E402

R = WD.row
PU, DS, NO, UN = "approach:g1", "detection:hash_chain_integrity", "key:revocation", "act:ack"
BO = "trace:x:v1"                                    # dsar and purge, a list
PERSONS = {"A": "pA", "A2": "pA"}
S, B = "statement", "bytes"


def W(**kw):
    kw.setdefault("persons", PERSONS)
    return kw


PAST = {("da", "w"): True}
OK, SHORT, NOHEAD = None, "rebind_count_short", "purge_head_not_in_force"


def t(family, subjects=()):
    return R("t", "A", subjects, family=family)


def wdr(signer, readings=None):
    return ("withdraws", R("w", signer), readings if readings is not None else W())


TD = ("takedown", ("td1",))
NOTD = ("takedown", ())
SP = ("purge", OK)
# (name, row, act, plane, held, want)
CASES = [
    ("purge route: a steward purge erases the statement", t(PU), SP, S, False, ("erase", S)),
    ("purge route: a steward purge erases the bytes", t(PU), SP, B, False, ("erase", B)),
    ("purge route: a takedown erases the bytes (a disclosure)", t(PU), TD, B, False, ("erase", B)),
    ("purge route: a takedown never erases the statement", t(PU), TD, S, False, ("refuse", "plane_not_reached")),
    ("purge route: no takedown in force erases nothing", t(PU), NOTD, B, False, ("refuse", "no_takedown")),
    ("purge route: a withdrawal is the producer's dsar, not read", t(PU), wdr("A"), S, False,
     ("refuse", "route_no_dsar")),
    ("purge route: a steward purge the root does not count: short of a majority", t(PU), ("purge", SHORT), S, False,
     ("refuse", "purge_not_counted:rebind_count_short")),
    ("purge route: a steward purge naming a bundle not in force", t(PU), ("purge", NOHEAD), S, False,
     ("refuse", "purge_not_counted:purge_head_not_in_force")),
    ("dsar route: the author's withdrawal erases the statement", t(DS), wdr("A"), S, False, ("erase", S)),
    ("dsar route: the author's withdrawal erases the bytes", t(DS), wdr("A"), B, False, ("erase", B)),
    ("dsar route: another key of the author's person", t(DS), wdr("A2"), S, False, ("erase", S)),
    ("dsar route: a stranger's withdrawal is not admitted", t(DS), wdr("X"), S, False, ("refuse", "not_admitted")),
    ("dsar route: a named party's withdrawal of a kept family is kept", t(DS, ("N",)), wdr("N"), S, False,
     ("refuse", "kept")),
    ("dsar route: a delegation the past cannot place: wait on that row", t(DS),
     wdr("D", W(delegates={("A", "D"): "da"}, past={})), S, False, ("wait", "da")),
    ("dsar route: a delegation in the past admits", t(DS),
     wdr("D", W(delegates={("A", "D"): "da"}, past=PAST)), S, False, ("erase", S)),
    ("dsar route: a takedown erases the bytes", t(DS), TD, B, False, ("erase", B)),
    ("dsar route: a takedown never erases the statement", t(DS), TD, S, False, ("refuse", "plane_not_reached")),
    ("dsar route: a steward purge erases the statement", t(DS), SP, S, False, ("erase", S)),
    ("a dsar and purge list: the author's withdrawal erases", t(BO), wdr("A"), S, False, ("erase", S)),
    ("a dsar and purge list: a steward purge erases", t(BO), SP, S, False, ("erase", S)),
    ("route none: a steward purge refuses", t(NO), SP, S, False, ("refuse", "route_none")),
    ("route none: a takedown refuses", t(NO), TD, B, False, ("refuse", "route_none")),
    ("route none: a withdrawal refuses", t(NO), wdr("A"), S, False, ("refuse", "route_none")),
    ("route undecided (a gap): a steward purge refuses", t(UN), SP, S, False, ("refuse", "route_undecided")),
    ("route undecided (a gap): a withdrawal refuses", t(UN), wdr("A"), S, False, ("refuse", "route_undecided")),
    ("a family no pattern matches refuses", t("no_such_family:x:y:z:w"), SP, S, False, ("refuse", "family_unknown")),
    ("a row that names no family refuses", R("t", "A"), SP, S, False, ("refuse", "family_unknown")),
    ("held: a steward purge waits and drops nothing", t(PU), SP, S, True, ("wait", "legal_hold")),
    ("held: a takedown of the bytes waits", t(PU), TD, B, True, ("wait", "legal_hold")),
    ("held: an admitted withdrawal waits", t(DS), wdr("A"), S, True, ("wait", "legal_hold")),
    ("held: a route none refuses, it does not wait", t(NO), SP, S, True, ("refuse", "route_none")),
    ("held: a takedown of the statement refuses, it does not wait", t(PU), TD, S, True,
     ("refuse", "plane_not_reached")),
    ("held: a withdrawal not admitted refuses, it does not wait", t(DS), wdr("X"), S, True,
     ("refuse", "not_admitted")),
    ("held: a steward purge not counted refuses, it does not wait", t(PU), ("purge", SHORT), S, True,
     ("refuse", "purge_not_counted:rebind_count_short")),
    ("held: a withdrawal waiting on a delegation waits on that row", t(DS),
     wdr("D", W(delegates={("A", "D"): "da"}, past={})), S, True, ("wait", "da")),
]

PLANTS = [("undecided_erases", "route undecided (a gap): a steward purge refuses"),
          ("none_erases", "route none: a steward purge refuses"),
          ("unknown_erases", "a family no pattern matches refuses"),
          ("purge_route_withdraws", "purge route: a withdrawal is the producer's dsar, not read"),
          ("withdraw_unread", "dsar route: the author's withdrawal erases the statement"),
          ("withdraw_any", "dsar route: a stranger's withdrawal is not admitted"),
          ("takedown_any_plane", "purge route: a takedown never erases the statement"),
          ("takedown_unforced", "purge route: no takedown in force erases nothing"),
          ("purge_uncounted", "purge route: a steward purge the root does not count: short of a majority"),
          ("held_ignored", "held: a steward purge waits and drops nothing"),
          ("held_refuses", "held: a steward purge waits and drops nothing"),
          ("held_before_refusal", "held: a route none refuses, it does not wait")]


def answer(row, act, plane, held, cells=None):
    return ER.may_erase(row, act, plane, held, cells)


def problems_of_cases():
    return ["%s: got %s" % (n, answer(r, a, p, h)) for n, r, a, p, h, w in CASES if answer(r, a, p, h) != w]


def problems_of_table():
    """The pinned column against the model's `closed` word, read from the vendored family model."""
    model = json.load(open(os.path.join(AU.ROOT, "data", "family_model.json"), encoding="utf-8"))
    out = []
    pinned = {f["family"]: f["erasure"] for f in AU.TABLE["families"]}
    for row in model["rows"]:
        cell = row.get("erasure_route") or {}
        closed, got = cell.get("closed"), pinned.get(row["family"])
        if closed is None:
            if got is not None:
                out.append("table: %s is a gap and reads %s" % (row["family"], got))
        elif got is None or closed not in got or (closed == "none") != (got == ["none"]):
            out.append("table: %s is closed %s and reads %s" % (row["family"], closed, got))
        if got and any(w not in ER.ROUTES for w in got):
            out.append("table: %s reads a word that is no route: %s" % (row["family"], got))
    if len(pinned) != len(model["rows"]):
        out.append("table: %d families pinned, %d in the model" % (len(pinned), len(model["rows"])))
    return out


def misses(plant):
    ER.MUT.add(plant)
    try:
        return problems_of_cases()
    finally:
        ER.MUT.discard(plant)


def enc_act(a):
    if a[0] == "withdraws":
        return {"kind": "withdraws", "w": dict(a[1], subjects=list(a[1]["subjects"]), selectors=list(a[1]["selectors"])),
                "persons": dict(a[2].get("persons") or {}), "affiliations": list(a[2].get("affiliations") or ()),
                "delegates": [[f, s, d] for (f, s), d in sorted((a[2].get("delegates") or {}).items())],
                "past": [[d, w, v] for (d, w), v in sorted((a[2].get("past") or {}).items())]}
    if a[0] == "takedown":
        return {"kind": "takedown", "notices": list(a[1])}
    return {"kind": "purge", "counted": a[1]}


def fixture():
    assert not problems_of_cases() and not problems_of_table()
    return {"source": "models/causal_kernel/check_erasure.py over data/family_placement.json", "token": ER.TOKEN,
            "table": [{"family": f["family"], "routes": f["erasure"]} for f in AU.TABLE["families"]],
            "cases": [{"name": n, "t": dict(r, subjects=list(r["subjects"]), selectors=list(r["selectors"])),
                       "act": enc_act(a), "plane": p, "held": h, "want": list(w)} for n, r, a, p, h, w in CASES]}


def main():
    probs = problems_of_cases() + problems_of_table()
    caught = 0
    for mut, case in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") for p in h)
        caught += killed
        print("  plant %-22s %s" % (mut, "caught by %d, kills %r" % (len(h), case) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            probs.append("plant %s not caught by %s" % (mut, case))
    for p in probs:
        print(p)
    routes = {}
    for f in AU.TABLE["families"]:
        k = "+".join(f["erasure"]) if f["erasure"] else "undecided"
        routes[k] = routes.get(k, 0) + 1
    print("RESULT: %s: %d cases, %d families (%s), %d of %d planted breaks caught"
          % ("ok" if not probs else "%d problems" % len(probs), len(CASES), len(AU.TABLE["families"]),
             ", ".join("%d %s" % (v, k) for k, v in sorted(routes.items())), caught, len(PLANTS)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
