#!/usr/bin/env python3
"""
check_row_shape.py: the shape of one row of a family (row_shape.py; CC 2.6.6.1, CC 3.3.3, CC 3.4.5, CC 2.4.1.2, CC 2.6.1.4;
ROW_SHAPE.md): the named cases of the three doors, the ownership row types against the vendored family model's `verbs`
cell, and the planted breaks of row_shape.py, each of which must change a named case.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/row_shape.json).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import location as L  # noqa: E402
import row_shape as RS  # noqa: E402

OK = ("ok",)
R7 = L.parent(0x8A2A1072B59FFFF, 7)     # a resolution-7 cell
R5 = 0x85283473FFFFFFF                  # resolution 5
R9 = 0x8928308280FFFFF                  # resolution 9
R10 = 0x8A2A1072B59FFFF                 # resolution 10


def hx(h):
    return "%015x" % h


A = "ciris:a"
# (name, cell_id, stated, author, iss, sub, want)
LOC = [
    ("a cell at resolution 7, stated 7, the subject's own: ok", hx(R7), 7, A, A, A, OK),
    ("a cell at resolution 5, stated 5: ok", hx(R5), 5, A, A, A, OK),
    ("a cell at resolution 9, stated 9: above the bound", hx(R9), 9, A, A, A, ("refuse", "location_resolution_above_bound")),
    ("a cell at resolution 10, stated 10: above the bound", hx(R10), 10, A, A, A, ("refuse", "location_resolution_above_bound")),
    ("a resolution-5 cell stated 6: the pair disagrees", hx(R5), 6, A, A, A, ("refuse", "location_resolution_mismatch")),
    ("a resolution-9 cell stated 7: the pair disagrees, the stated one is within the bound", hx(R9), 7, A, A, A,
     ("refuse", "location_resolution_mismatch")),
    ("no cell_resolution: refused", hx(R7), None, A, A, A, ("refuse", "location_resolution_absent")),
    ("upper-case hexadecimal: no cell", hx(R7).upper(), 7, A, A, A, ("refuse", "location_cell_malformed")),
    ("16 characters: no cell", "0" + hx(R7), 7, A, A, A, ("refuse", "location_cell_malformed")),
    ("14 characters: no cell", hx(R7)[1:], 7, A, A, A, ("refuse", "location_cell_malformed")),
    ("not hexadecimal: no cell", "zz" + hx(R7)[2:], 7, A, A, A, ("refuse", "location_cell_malformed")),
    ("15 hexadecimal characters that are no H3 cell (mode 0)", "000000000000000", 0, A, A, A, ("refuse", "location_cell_malformed")),
    ("the author is another key", hx(R7), 7, "ciris:b", A, A, ("refuse", "location_not_subjects_own")),
    ("the attester is another key", hx(R7), 7, A, "ciris:b", A, ("refuse", "location_not_subjects_own")),
    ("the subject is another key", hx(R7), 7, A, A, "ciris:b", ("refuse", "location_not_subjects_own")),
    ("no subject named", hx(R7), 7, A, A, None, ("refuse", "location_not_subjects_own")),
    ("no names at all", hx(R7), 7, None, None, None, ("refuse", "location_not_subjects_own")),
    ("a finer cell with a stranger's name: the bound is named first", hx(R9), 9, "ciris:b", A, A,
     ("refuse", "location_resolution_above_bound")),
]
# (name, family, is_score, signers, subjects, cites_grant, want)
SCO = [
    ("a capacity score about another key, naming its grant: ok", "capacity:composite", True, ["k1"], ["k2"], True, OK),
    ("a factor score: ok", "capacity:relay_delivery", True, ["k1"], ["k2"], True, OK),
    ("a signer that scores itself", "capacity:composite", True, ["k1"], ["k1"], True, ("refuse", "score_self")),
    ("one of several subjects is the signer's own key", "capacity:x", True, ["k1", "k9"], ["k2", "k9"], True,
     ("refuse", "score_self")),
    ("a score naming no grant", "capacity:composite", True, ["k1"], ["k2"], False, ("refuse", "score_no_grant_named")),
    ("a self score naming no grant: the self score is named first", "capacity:composite", True, ["k1"], ["k1"], False,
     ("refuse", "score_self")),
    ("a capacity row that is no score (a withdrawal) needs no grant", "capacity:composite", False, ["k1"], ["k2"], False, OK),
    ("a row of another family is not read here", "detection:hash_chain_integrity", True, ["k1"], ["k1"], False, OK),
    ("an assurance family is no capacity family", "capacity_assurance:reversible_pending:d:v1", True, ["k1"], ["k1"], False,
     OK),
    ("no family named", None, True, ["k1"], ["k1"], False, OK),
]
OWN = "ownership:responsible_party:node:v1"
# (name, family, row_type, purpose, dimension, cohort_scope, want)
OWNC = [
    ("an owner-binding: ok", OWN, "delegates_to", "owner_binding", OWN, "federation", OK),
    ("a supersession of the family: ok", OWN, "supersedes", None, OWN, "federation", OK),
    ("a withdrawal of the family: ok", OWN, "withdraws", None, OWN, "federation", OK),
    ("a score in the ownership family", OWN, "scores", None, OWN, "federation", ("refuse", "ownership_row_type_not_allowed")),
    ("a recantation in the ownership family", OWN, "recants", None, OWN, "federation",
     ("refuse", "ownership_row_type_not_allowed")),
    ("owner_binding under another family", "self:delegates_to", "delegates_to", "owner_binding", "x", "self",
     ("refuse", "owner_binding_outside_family")),
    ("owner_binding under no named family", None, "delegates_to", "owner_binding", "x", "self",
     ("refuse", "owner_binding_outside_family")),
    ("a delegation of the ownership family with another purpose", OWN, "delegates_to", "act_as_user", OWN, "federation",
     ("refuse", "ownership_purpose_not_owner_binding")),
    ("a delegation of the ownership family with no purpose", OWN, "delegates_to", None, OWN, "federation",
     ("refuse", "ownership_purpose_not_owner_binding")),
    ("another purpose under another family: ok", "self:delegates_to", "delegates_to", "act_as_user", "x", "self", OK),
    ("a root grant at federation: ok", "trust:confers:v1", "scores", None, "trust:confers:v1", "federation", OK),
    ("a root grant with no cohort_scope", "trust:confers:v1", "scores", None, "trust:confers:v1", None,
     ("refuse", "grant_unplaced")),
    ("a root grant at the community scope", "trust:confers:v1", "scores", None, "trust:confers:v1", "community",
     ("refuse", "grant_not_federation")),
    ("a row of another dimension needs no scope here", "trust:accepts:v1", "scores", None, "trust:accepts:v1", None, OK),
]

PLANTS = [("hex_unchecked", "upper-case hexadecimal: no cell"),
          ("stated_absent_passes", "no cell_resolution: refused"),
          ("bound_nine", "a cell at resolution 9, stated 9: above the bound"),
          ("bound_unread", "a cell at resolution 10, stated 10: above the bound"),
          ("decode_unread", "15 hexadecimal characters that are no H3 cell (mode 0)"),
          ("mismatch_unread", "a resolution-5 cell stated 6: the pair disagrees"),
          ("author_unread", "the author is another key"),
          ("iss_unread", "the attester is another key"),
          ("subject_absent_passes", "no names at all"),
          ("self_score_unread", "a signer that scores itself"),
          ("no_grant_passes", "a score naming no grant"),
          ("score_all_families", "a row of another family is not read here"),
          ("assurance_is_capacity", "an assurance family is no capacity family"),
          ("withdraws_read", "a capacity row that is no score (a withdrawal) needs no grant"),
          ("type_unread", "a score in the ownership family"),
          ("purpose_outside_unread", "owner_binding under another family"),
          ("purpose_inside_unread", "a delegation of the ownership family with another purpose"),
          ("grant_scope_absent", "a root grant with no cohort_scope"),
          ("grant_scope_any", "a root grant at the community scope")]


def cases():
    out = []
    for n, c, s, a, i, u, w in LOC:
        out.append((n, "location", RS.location_door(c, s, a, i, u), w))
    for n, f, sc, sg, su, g, w in SCO:
        out.append((n, "score", RS.score_door(f, sc, sg, su, g), w))
    for n, f, t, p, d, c, w in OWNC:
        out.append((n, "ownership", RS.ownership_door(f, t, p, d, c), w))
    return out


def problems_of_cases():
    return ["%s: got %s" % (n, got) for n, _, got, w in cases() if got != w]


def problems_of_table():
    """The ownership row types against the vendored family model's `verbs` cell, and the family patterns the doors name."""
    model = json.load(open(os.path.join(AU.ROOT, "data", "family_model.json"), encoding="utf-8"))
    verbs = {"attest": "scores", "authorize": "delegates_to", "replace": "supersedes", "withdraw": "withdraws",
             "recant": "recants"}
    row = [r for r in model["rows"] if r["family"] == RS.OWNERSHIP]
    if len(row) != 1:
        return ["table: the ownership family is not in the model once"]
    want = tuple(verbs[v] for v in row[0]["verbs"]["value"])
    out = [] if want == RS.OWNERSHIP_ROW_TYPES else ["table: verbs give %s, the door reads %s" % (want, RS.OWNERSHIP_ROW_TYPES)]
    for f in ("capacity:composite", "capacity:relay_delivery", "capacity:{factor}"):
        if f not in AU.FAMILIES:
            out.append("table: %s is not a family" % f)
    for f in ("location_proof:{version}", RS.OWNERSHIP):
        if f not in AU.FAMILIES:
            out.append("table: %s is not a family" % f)
    return out


def misses(plant):
    RS.MUT.add(plant)
    try:
        return problems_of_cases()
    finally:
        RS.MUT.discard(plant)


def fixture():
    assert not problems_of_cases() and not problems_of_table()
    enc = lambda w: list(w)  # noqa: E731
    return {"source": "models/causal_kernel/check_row_shape.py", "bound": RS.BOUND,
            "token": RS.TEXT_TOKENS,
            "location": [{"name": n, "cell_id": c, "stated": s, "author": a, "iss": i, "sub": u, "want": enc(w)}
                         for n, c, s, a, i, u, w in LOC],
            "score": [{"name": n, "family": f, "is_score": sc, "signers": sg, "subjects": su, "cites_grant": g,
                       "want": enc(w)} for n, f, sc, sg, su, g, w in SCO],
            "ownership": [{"name": n, "family": f, "row_type": t, "purpose": p, "dimension": d, "cohort_scope": c,
                           "want": enc(w)} for n, f, t, p, d, c, w in OWNC]}


def main():
    probs = problems_of_cases() + problems_of_table()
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
          % ("ok" if not probs else "%d problems" % len(probs), len(cases()), caught, len(PLANTS)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
