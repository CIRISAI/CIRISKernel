#!/usr/bin/env python3
"""
check_manifest_ends.py: lines 8 and 16 of MANIFEST_STANDING.md (a counted withdrawal of the grant, a re-binding of the
acceptance's binding), read by the kernel's conferral-end rules: the manifest row is an act counted at its own head and in
force by the rules E1 to E8 of conferral_end, as `standing::answers` reads it (check_conferral_two.chain_answers); the
grant is ended for the row where the rule under the grant is E4.names_end, E3.later_head, E3.one_say or E2.forward, and the
binding likewise under its own record (`under`). CC ruled (2026-12-22) that this IS the text's reading of "a clean
receipt of it" (CC 2.4.1.1): a receipt that has the end in its past is not clean; a row signed after the end is not made
under the grant; an end from an older head than one in its own past concludes nothing (E1), so the row stands. E1 is
applied by `standing::answers` (conferral::answers) to the End row wherever it is presented, with its own past from the
rows it names; `Root::withdrawal_counts` only counts the withdrawal. The page's earlier FLAT reading (a counted end is held
and no receipt by the conferring side) is kept here only as a planted break.

Over every small world of one row, its grant's end, its receipts and a re-binding: the model's `ends_model` is compared
with chain_answers and must differ from it nowhere; the flat reading, put in its place, must (and is caught). The named
cases are the four causes CC ruled and the cases of the page.
`fixture()` is `ends_model` over every world, for the crate (tests/manifest_ends.rs replays it through manifest::ends).
    python3 -I models/causal_kernel/check_manifest_ends.py
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_conferral_two as CT  # noqa: E402

ROLE = CT.ROLE                          # the count confers, N holds the grant
ENDED = ("E4.names_end", "E3.later_head", "E3.one_say", "E2.forward")


def world(head="G0", g1=False, eg=None, eg_sees_g1=False, act_names_eg=False, b1=False, act_names_b1=False,
          qg=None, qb=None, acks=()):
    """The rows of one world. head: the bundle version the act names; g1: a second bundle version G1 (naming G0);
    eg: the version the grant's end names (None: no end); eg_sees_g1: the end names G1 beside its head (E1: stale);
    act_names_eg / act_names_b1: the act names the end / the re-binding (so it is in the act's past); b1: a re-binding
    of B0 to O2; qg: the count's receipt of the act (None, "plain", "sees_eg": it names the end); qb: the first owner's
    receipt (None, "plain", "sees_b1"); acks: the versions the reader acknowledged."""
    rows = [{"id": "G0", "kind": "bundle", "signer": "count", "names": []}]
    if g1:
        rows.append({"id": "G1", "kind": "bundle", "signer": "count", "names": ["G0"]})
    rows.append({"id": "B0", "kind": "binding", "half": False, "signer": "N", "node": "N", "names": [], "owner": "O1", "on": None})
    if b1:
        rows.append({"id": "B1", "kind": "binding", "half": False, "signer": "N", "node": "N", "names": ["B0"], "owner": "O2",
                     "on": "B0"})
    rows.append({"id": "A0", "kind": "acceptance", "signer": "O1", "names": ["B0"], "on": "B0", "cites": ["B0"]})
    if eg is not None:
        names = [eg] + (["G1"] if eg_sees_g1 and eg != "G1" and g1 else [])
        rows.append({"id": "EG", "kind": "end", "signer": "count", "names": names, "head": eg})
    names = [head, "A0"] + (["EG"] if act_names_eg and eg is not None else []) + (["B1"] if act_names_b1 and b1 else [])
    rows.append({"id": "x1", "kind": "act", "signer": "N", "names": names, "head": head, "on": "A0"})
    if qg:
        rows.append({"id": "qg", "kind": "receipt", "signer": "count", "on": "x1",
                     "names": ["x1"] + (["EG"] if qg == "sees_eg" and eg is not None else [])})
    if qb:
        rows.append({"id": "qb", "kind": "receipt", "signer": "O1", "on": "x1",
                     "names": ["x1"] + (["B1"] if qb == "sees_b1" and b1 else [])})
    return rows, tuple(acks)


def worlds():
    for g1, head, eg, sees, act_eg, b1, act_b1, qg, qb in itertools.product(
            (False, True), ("G0", "G1"), (None, "G0", "G1"), (False, True), (False, True), (False, True), (False, True),
            (None, "plain", "sees_eg"), (None, "plain", "sees_b1")):
        if not g1 and "G1" in (head, eg): continue
        if eg is None and (sees or act_eg or qg == "sees_eg"): continue
        if not g1 and sees: continue
        if not b1 and (act_b1 or qb == "sees_b1"): continue
        for acks in ((), ("G1",)) if g1 else ((),):
            yield dict(head=head, g1=g1, eg=eg, eg_sees_g1=sees, act_names_eg=act_eg, b1=b1, act_names_b1=act_b1,
                       qg=qg, qb=qb, acks=acks)


MUT = set()


def flat(rows):
    """The page's earlier flat reading, a PLANTED BREAK only (ends_flat_reading): a counted end of the grant is held and no
    receipt of the row by the conferring side; a re-binding of the binding is held and no receipt by its owner."""
    def receipted(by):
        return any(r["kind"] == "receipt" and r.get("on") == "x1" and by(r["signer"]) for r in rows)
    gw = any(r["kind"] == "end" for r in rows) and not receipted(lambda k: ROLE.get(k) == CT.CE.CONFERRER)
    rb = any(r["kind"] == "binding" and r.get("on") == "B0" for r in rows) and not receipted(lambda k: k == "O1")
    return bool(gw), bool(rb)


def by_answers(rows, acks):
    """((grant_withdrawn, rebound), (grant rule, binding rule)) from standing::answers (chain_answers), None where the row
    stands on nothing."""
    a = CT.chain_answers(rows, reader_acks=acks)["x1"]
    if a["reason"] != "stands": return None
    return (a["grant"] in ENDED, a["under"] in ENDED), (a["grant"], a["under"])


def ends_model(rows, acks):
    """The function the crate's manifest::ends mirrors: (grant_withdrawn, rebound) for the row x1, from the conferral-end
    rules of the act under the grant and under its binding; (False, False) where the row stands on nothing (other lines
    name that)."""
    if "ends_flat_reading" in MUT: return flat(rows)
    a = by_answers(rows, acks)
    if a is None: return (False, False)
    g, u = a[1]
    if "ends_one_say_unread" in MUT and g == "E3.one_say": g = "no_end"
    if "ends_forward_unread" in MUT and g == "E2.forward": g = "no_end"
    return (g in ENDED, u in ENDED)


def describe(p):
    return ", ".join("%s=%s" % (k, v) for k, v in p.items() if v not in (None, False, ()))


CASES = [
    # (name, world params, (grant_withdrawn, rebound))
    ("no end, no re-binding: stands", dict(), (False, False)),
    ("a counted end, no receipt: grant_withdrawn", dict(eg="G0"), (True, False)),
    ("a counted end and the count's receipt: not withdrawn", dict(eg="G0", qg="plain"), (False, False)),
    ("a counted end and the owner's receipt: the owner is not the grant's conferrer, still withdrawn", dict(eg="G0", qb="plain"),
     (True, False)),
    ("a re-binding, no receipt: the binding is replaced", dict(b1=True), (False, True)),
    ("a re-binding and the owner's receipt: not replaced", dict(b1=True, qb="plain"), (False, False)),
    ("a re-binding and the count's receipt: the count does not receipt under a binding", dict(b1=True, qg="plain"),
     (False, True)),
    ("an end and a re-binding, the count's receipt keeps only the grant side", dict(eg="G0", b1=True, qg="plain"),
     (False, True)),
    ("an end and a re-binding, the owner's receipt keeps only the binding side", dict(eg="G0", b1=True, qb="plain"),
     (True, False)),
    # CC's ruling of 2026-12-22: the kernel's reading is the text's
    ("a receipt that has the end in its past is not clean", dict(eg="G0", qg="sees_eg"), (True, False)),
    ("a row signed after the end (it names it) is not made under the grant, a receipt notwithstanding",
     dict(eg="G0", act_names_eg=True, qg="plain"), (True, False)),
    ("an end from an older head than one in its own past concludes nothing (E1): the row stands",
     dict(g1=True, eg="G0", eg_sees_g1=True), (False, False)),
    ("a receipt that has the re-binding in its past is not clean", dict(b1=True, qb="sees_b1"), (False, True)),
    ("a row signed after the re-binding (it names it) is not made under the binding, a receipt notwithstanding",
     dict(b1=True, act_names_b1=True, qb="plain"), (False, True)),
    ("a row at a head after the end's head, the count's receipt concurrent with the end: one say, not in force",
     dict(g1=True, head="G1", eg="G0", qg="plain"), (True, False)),
]
PLANTS = ("ends_flat_reading", "ends_one_say_unread", "ends_forward_unread")


def problems():
    bad = []
    for name, p, want in CASES:
        rows, acks = world(**p)
        if ends_model(rows, acks) != want:
            bad.append("%s: got %s want %s" % (name, ends_model(rows, acks), want))
    n = 0
    for p in worlds():
        rows, acks = world(**p)
        a = by_answers(rows, acks)
        if a is None: continue
        n += 1
        if ends_model(rows, acks) != a[0]:
            bad.append("world %s: ends_model %s, standing::answers %s" % (describe(p), ends_model(rows, acks), a[0]))
    return bad


def misses(plant):
    MUT.clear(); MUT.add(plant)
    try:
        return problems()
    finally:
        MUT.clear()


def fixture():
    out = []
    for p in worlds():
        rows, acks = world(**p)
        out.append({"name": describe(p) or "bare", "rows": rows, "acks": list(acks),
                    "want": list(ends_model(rows, acks))})
    return {"about": "lines 8 and 16 of a manifest row by the conferral-end rules (manifest::ends over standing::answers); "
                     "check_manifest_ends.py", "worlds": out}


def main():
    bad = problems()
    caught = 0
    for p in PLANTS:
        h = misses(p)
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:90]) if h else "NOT CAUGHT"))
        if not h: bad.append("plant %s not caught" % p)
    flat_diffs = 0
    for p in worlds():
        rows, acks = world(**p)
        a = by_answers(rows, acks)
        if a is not None and flat(rows) != a[0]: flat_diffs += 1
    for b in bad[:20]: print(b)
    n = sum(1 for p in worlds() if by_answers(*world(**p)) is not None)
    print("RESULT: %s: %d named cases, %d worlds against standing::answers with 0 differences, %d of %d planted breaks caught "
          "(the flat reading differs in %d of the worlds)" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), n,
                                                              caught, len(PLANTS), flat_diffs))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
