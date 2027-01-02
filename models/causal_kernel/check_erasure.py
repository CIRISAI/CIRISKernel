#!/usr/bin/env python3
"""
check_erasure.py: may a row be erased (erasure.py; CC 6.1.5 N5, CC 4.5.3, CC 4.5.5, CC 2.4.1.1, CC 2.7.10; 0.6.10).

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
# one family per descent value: bytes_and_words (approach), row (accord:human_dignity), nothing (accord:invoke:constitutional);
# route none with `row` (hard_case), route none with `nothing` (key:revocation), an undecided route with `row` (view_consent:{class}),
# a dsar and purge list with `row` whose cell keeps (detection:hash_chain_integrity)
PU, ROW, NOTH, NOROW, NONOTH, UN, DS = ("approach:g1", "accord:human_dignity", "accord:invoke:constitutional:h1",
                                        "hard_case:x", "key:revocation", "view_consent:x", "detection:hash_chain_integrity")
BO = "trace:x:v1"
# a name of each family whose `descends_on_withdrawal` cell is `bytes_and_words` where a withdrawn row of it once went whole
STATEMENT_KEPT = ("accord:x", "accord:lifecycle", "admission:unit", "agent_files:k:p", "census:expected_active",
                  "evidence:s:k:c:p", "hardware_custody:p", "holon:claim", "holon:stake", "ledger:checkpoint:u:1",
                  "ledger:head:u:1", "ledger:promotion:1", "licensure:a", "mesh_config:k", "provenance:build_manifest:t",
                  "provenance:build_manifest:t:locale:en", "provenance:file_manifest:t", "session:k", "settlement:x")
PERSONS = {"A": "pA", "A2": "pA"}
S, B, RW = "statement", "bytes", "row"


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
X = {"node": "X"}                      # a stranger's node (the default case is a node that is no copy of the signer's)
OWN = {"node": "A"}                    # the signer's own node
# (name, row, act, plane, held, want[, extra]); extra: node, kept_elsewhere
CASES = [
    ("purge route: a steward purge erases the statement", t(PU), SP, S, False, ("erase", S)),
    ("purge route: a steward purge erases the bytes", t(PU), SP, B, False, ("erase", B)),
    ("purge route: a takedown erases the bytes (a disclosure)", t(PU), TD, B, False, ("erase", B)),
    ("purge route: a takedown never erases the statement", t(PU), TD, S, False, ("refuse", "plane_not_reached")),
    ("purge route: no takedown in force erases nothing", t(PU), NOTD, B, False, ("refuse", "no_takedown")),
    ("purge route: a steward purge the root does not count: short of a majority", t(PU), ("purge", SHORT), S, False,
     ("refuse", "purge_not_counted:rebind_count_short")),
    ("purge route: a steward purge naming a bundle not in force", t(PU), ("purge", NOHEAD), S, False,
     ("refuse", "purge_not_counted:purge_head_not_in_force")),
    # a withdrawal: what it drops is the descent cell, whatever the route (purge-only routes here)
    ("descent bytes_and_words: a withdrawal drops the bytes, the statement kept", t(PU), wdr("A"), S, False,
     ("erase", B), X),
    ("descent row: a withdrawal drops the whole row", t(ROW), wdr("A"), S, False, ("erase", RW), X),
    ("descent nothing: a withdrawal drops nothing", t(NOTH), wdr("A"), S, False, ("keeps",), X),
    ("descent nothing: a withdrawn MLS commit stays", t("mls:commit"), wdr("A"), S, False, ("keeps",), X),
    ("descent nothing: a withdrawn MLS key package stays", t("mls:key_package"), wdr("A"), S, False, ("keeps",), X),
    ("descent nothing: a withdrawn MLS leaf vouch stays", t("mls:leaf_vouch"), wdr("A"), S, False, ("keeps",), X),
    ("descent nothing: a withdrawn MLS welcome stays", t("mls:welcome"), wdr("A"), S, False, ("keeps",), X),
] + [
    # the families whose withdrawn row keeps its statement (a holder drops the bytes-plane objects only): a name of each
    ("descent bytes_and_words: a withdrawn %s row keeps its statement" % n, t(n), wdr("A"), S, False, ("erase", B), X)
    for n in STATEMENT_KEPT
] + [
    ("descent: the plane asked of a withdrawal changes nothing", t(PU), wdr("A"), B, False, ("erase", B), X),
    ("descent row: another key of the author's person", t(ROW), wdr("A2"), S, False, ("erase", RW), X),
    ("descent: a stranger's withdrawal is not admitted", t(ROW), wdr("Z"), S, False, ("refuse", "not_admitted"), X),
    ("descent: a named party's withdrawal of a kept family is kept", t(DS, ("N",)), wdr("N"), S, False,
     ("refuse", "kept"), X),
    ("descent: a delegation the past cannot place: wait on that row", t(ROW),
     wdr("D", W(delegates={("A", "D"): "da"}, past={})), S, False, ("wait", "da"), X),
    ("descent: a delegation in the past admits", t(ROW),
     wdr("D", W(delegates={("A", "D"): "da"}, past=PAST)), S, False, ("erase", RW), X),
    ("descent: the signer's own copy is exempt (row)", t(ROW), wdr("A"), S, False, ("keeps",), OWN),
    ("descent: the signer's own copy is exempt (bytes_and_words)", t(PU), wdr("A"), S, False, ("keeps",), OWN),
    ("descent: another key of the signer's person keeps its own copy", t(ROW), wdr("A"), S, False, ("keeps",),
     {"node": "A2"}),
    ("route none with descent row: a withdrawal drops the whole row, the route not read", t(NOROW), wdr("A"), S,
     False, ("erase", RW), X),
    ("route none with descent nothing: a withdrawal drops nothing", t(NONOTH), wdr("A"), S, False, ("keeps",), X),
    ("an undecided route with descent row: a withdrawal drops the whole row", t(UN), wdr("A"), S, False,
     ("erase", RW), X),
    # CC 2.7.10 (rc26): a private room's widening names the duty holder's receipt and waits for it: the acknowledgement's
    # withdrawal drops nothing (the route is still undecided); before the re-pin its descent was `row`
    ("act:ack: a withdrawal drops nothing (CC 2.7.10)", t("act:ack"), wdr("A"), S, False, ("keeps",), X),
    # CC 2.4.1.1 (rc26): an observation result is purged by a steward purge (the route was undecided)
    ("observation:result: a steward purge erases the statement (CC 2.4.1.1)", t("observation:result:k"), SP, S, False,
     ("erase", S)),
    ("a dsar and purge list with descent bytes_and_words: bytes", t(BO), wdr("A"), S, False, ("erase", B), X),
    ("a withdrawal of a family no pattern matches refuses", t("no_such_family:x:y:z:w"), wdr("A"), S, False,
     ("refuse", "family_unknown"), X),
    ("a withdrawal over a record another section keeps drops nothing (CC 2.7.10)", t(ROW), wdr("A"), S, False,
     ("refuse", "kept_elsewhere"), dict(X, kept_elsewhere=True)),
    ("a notice over a record another section keeps drops nothing", t(PU), TD, B, False,
     ("refuse", "kept_elsewhere"), {"kept_elsewhere": True}),
    ("a steward purge over a record another section keeps drops nothing", t(PU), SP, S, False,
     ("refuse", "kept_elsewhere"), {"kept_elsewhere": True}),
    ("a record that is held and kept elsewhere refuses first", t(PU), SP, S, True, ("refuse", "kept_elsewhere"),
     {"kept_elsewhere": True}),
    ("a withdrawal over a record a row keeps, with its reason (kept, naming the row): drops nothing", t(ROW), wdr("A"), S, False,
     ("refuse", "kept_elsewhere"), dict(X, kept_elsewhere=("kept", "f2"))),
    ("a withdrawal over a record kept only because a row did not state its kind: drops nothing", t(ROW), wdr("A"), S, False,
     ("refuse", "kept_elsewhere"), dict(X, kept_elsewhere=("kept_unstated", "u1"))),
    ("a notice over a record kept with its reason refuses too", t(PU), TD, B, False, ("refuse", "kept_elsewhere"),
     {"kept_elsewhere": ("kept", "f2")}),
    ("a withdrawal where the keeper's answer is goes erases as with no keeper", t(ROW), wdr("A"), S, False, ("erase", "row"),
     dict(X, kept_elsewhere=("goes",))),
    ("a withdrawal of a nothing family keeps even where another section keeps it", t(NOTH), wdr("A"), S, False,
     ("keeps",), dict(X, kept_elsewhere=True)),
    ("a dsar and purge list: a takedown erases the bytes", t(DS), TD, B, False, ("erase", B)),
    ("a dsar and purge list: a steward purge erases the statement", t(DS), SP, S, False, ("erase", S)),
    ("route none: a steward purge refuses", t(NONOTH), SP, S, False, ("refuse", "route_none")),
    ("route none: a takedown refuses", t(NONOTH), TD, B, False, ("refuse", "route_none")),
    ("route undecided (a gap): a steward purge refuses", t(UN), SP, S, False, ("refuse", "route_undecided")),
    ("route undecided (a gap): a takedown refuses", t(UN), TD, B, False, ("refuse", "route_undecided")),
    ("a family no pattern matches refuses", t("no_such_family:x:y:z:w"), SP, S, False, ("refuse", "family_unknown")),
    ("a row that names no family refuses", R("t", "A"), SP, S, False, ("refuse", "family_unknown")),
    ("held: a steward purge waits and drops nothing", t(PU), SP, S, True, ("wait", "legal_hold")),
    ("held: a takedown of the bytes waits", t(PU), TD, B, True, ("wait", "legal_hold")),
    ("held: an admitted withdrawal waits", t(ROW), wdr("A"), S, True, ("wait", "legal_hold"), X),
    ("held: a withdrawal of a nothing family drops nothing, so keeps", t(NOTH), wdr("A"), S, True, ("keeps",), X),
    ("held: a route none refuses, it does not wait", t(NONOTH), SP, S, True, ("refuse", "route_none")),
    ("held: a takedown of the statement refuses, it does not wait", t(PU), TD, S, True,
     ("refuse", "plane_not_reached")),
    ("held: a withdrawal not admitted refuses, it does not wait", t(ROW), wdr("Z"), S, True,
     ("refuse", "not_admitted"), X),
    ("held: a steward purge not counted refuses, it does not wait", t(PU), ("purge", SHORT), S, True,
     ("refuse", "purge_not_counted:rebind_count_short")),
    ("held: a withdrawal waiting on a delegation waits on that row", t(ROW),
     wdr("D", W(delegates={("A", "D"): "da"}, past={})), S, True, ("wait", "da"), X),
]

# the reach of each descent cell, and the undecided path over a synthetic table (the pinned model has no gap)
SYNTH_DESCENTS = dict(ER.DESCENTS, **{"approach:{goal_id}": None})
REACH_CASES = [("bytes_and_words", ("erase", B)), ("row", ("erase", RW)), ("nothing", ("keeps",)),
               ("undecided", ("refuse", "descent_undecided"))]

PLANTS = [("undecided_erases", "route undecided (a gap): a steward purge refuses"),
          ("none_erases", "route none: a steward purge refuses"),
          ("purge_bytes_only", "purge route: a steward purge erases the statement"),
          ("unknown_erases", "a family no pattern matches refuses"),
          ("route_gates_withdrawal", "route none with descent row: a withdrawal drops the whole row, the route not read"),
          ("descends_unread", "descent row: a withdrawal drops the whole row"),
          ("descent_gap_erases", "synthetic"),
          ("nothing_drops", "descent nothing: a withdrawal drops nothing"),
          ("own_copy_unread", "descent: the signer's own copy is exempt (row)"),
          ("kept_elsewhere_unread", "a withdrawal over a record another section keeps drops nothing (CC 2.7.10)"),
          ("kept_goes_reads_kept", "a withdrawal where the keeper's answer is goes erases as with no keeper"),
          ("withdraw_unread", "descent row: another key of the author's person"),
          ("withdraw_any", "descent: a stranger's withdrawal is not admitted"),
          ("takedown_any_plane", "purge route: a takedown never erases the statement"),
          ("takedown_unforced", "purge route: no takedown in force erases nothing"),
          ("purge_uncounted", "purge route: a steward purge the root does not count: short of a majority"),
          ("held_ignored", "held: a steward purge waits and drops nothing"),
          ("held_refuses", "held: a steward purge waits and drops nothing"),
          ("held_before_refusal", "held: a route none refuses, it does not wait")]


def answer(row, act, plane, held, extra=None):
    e = extra or {}
    return ER.may_erase(row, act, plane, held, None, e.get("node"), e.get("kept_elsewhere", False))


def synth():
    """The undecided path: approach:{goal_id} made a gap in the descent column."""
    r = ER.may_erase(t(PU), wdr("A"), S, False, None, "X", False, SYNTH_DESCENTS)
    return [] if r == ("refuse", "descent_undecided") else ["synthetic: a gap descent gives %s" % (r,)]


def problems_of_cases():
    out = []
    for c in CASES:
        n, r, a, p, h, w = c[:6]
        got = answer(r, a, p, h, c[6] if len(c) > 6 else None)
        if got != w:
            out.append("%s: got %s" % (n, got))
    return out + synth()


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
    drop = {f["family"]: f["descends"] for f in AU.TABLE["families"]}
    for row in model["rows"]:
        v = (row.get("descends_on_withdrawal") or {}).get("value")
        want = v if v in ("bytes_and_words", "row", "nothing") else None
        if drop.get(row["family"]) != want:
            out.append("table: %s descends %s, pinned %s" % (row["family"], v, drop.get(row["family"])))
    out += ["reach %s: got %s" % (d, ER.reach(d)) for d, w in REACH_CASES if ER.reach(d) != w]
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
            "table": [{"family": f["family"], "routes": f["erasure"], "descends": f["descends"]}
                      for f in AU.TABLE["families"]],
            "reach": [{"descent": d, "want": list(w)} for d, w in REACH_CASES],
            "cases": [{"name": c[0], "t": dict(c[1], subjects=list(c[1]["subjects"]), selectors=list(c[1]["selectors"])),
                       "act": enc_act(c[2]), "plane": c[3], "held": c[4], "want": list(c[5]),
                       "node": (c[6] if len(c) > 6 else {}).get("node"),
                       "kept_elsewhere": (c[6] if len(c) > 6 else {}).get("kept_elsewhere", False)} for c in CASES]}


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
