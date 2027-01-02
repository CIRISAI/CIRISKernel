#!/usr/bin/env python3
"""
check_root_placement.py: root_placement.py, where a row that states no `cohort_scope` is placed (CC 2.6.1.11, CC 2.1),
against RootPlacement.tla's rules (the Constitution's formal/root_placement/RULE.md, v1.0-rc24-pre2).

    cases     hand-written answers of `placement_of(family, stated, genesis)`: an accord row first (never waits, never
              refused for its placement); a stated scope is read as stated, whatever its value (no door refusal);
              a key record or seat binding stating none waits on a Valid bundle and is read at federation once one
              is held, a bundle merely held places nothing; any other family stating none is Invalid
    worlds    every set a reader may hold of each universe of RootPlacement's runs (`all`, `adv`, `ratchet`), every
              verdict an operator of the held set, and the model's invariants over each:
        Inv_RootReads          the minted root reads: B1 Valid and its rows at federation, wherever all five are held
        Inv_OrderFree          no final verdict (Valid, ValidFed, Invalid) changes as more is held, in any order
        Inv_NoBorrowedPlacement  a row stating none is at federation only where a bundle Valid under the anchor names it
        Inv_NoWiderDoor        a bundle naming a row of another family concludes nothing; such a row is never placed
        Inv_PastStillReads     a reader holding the re-signed rows and B2 roots on B2 through B1
        Inv_TwoRecords         a held record neither the bundle nor its lineage cites changes no bundle's verdict
        Inv_NoNewUnplaced      a row stating none is at federation only where the first bundle names it
        Inv_MayNameAgain       (the text) a later bundle MAY name a minted row again: B3r, citing the minted H1, is Valid
    The model's Inv_HealthStays and Inv_NoSpend are not run: HealthStays fails under the text's own reading ("a later
    bundle MAY name it again", RootPlacement_HealthStays_first), and NoSpend is a bundle's retirement, not a placement.

    Planted breaks (root_placement.MUT), each caught by the named run: any_held, no_sentence, refuse_wait,
    refuse_unnamed, wide_door, place_by_held, in_force_only, strict, scope_any, superseded_void, wait_any_family,
    accord_by_scope.

    python3 -I check_root_placement.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import root_placement as RP  # noqa: E402

AT_FED = ("at", "federation")
W, INV = ("wait",), ("invalid",)
FAMS = ("key:record", "identity:occurrence", "chat:msg", "group:roster", "act:ack", "ownership:responsible_party:node:v1")
ACCORD_FAMS = ("accord:invoke:constitutional:h1", "accord:invoke:drill:d1", "accord:invoke:notify:n1", "accord:lifecycle",
               "accord:lifecycle:renewal")
GEN = ("valid", "held", "absent")

# (name, family, stated, genesis, answer)
CASES = [
    # accord rows first: never wait, never refused for their placement, whatever a bundle holds
    *[("accord %s, %s: federation" % (f, g), f, None, g, AT_FED) for f in ACCORD_FAMS for g in GEN],
    ("an accord row that carries a scope is read at federation too", "accord:invoke:constitutional:h1", "self", "absent", AT_FED),
    # a stated scope is read as stated: no door refusal for its value
    ("key record at federation", "key:record", "federation", "absent", AT_FED),
    ("key record at community: not refused here", "key:record", "community", "absent", ("at", "community")),
    ("key record at self: not refused here", "key:record", "self", "valid", ("at", "self")),
    ("seat binding at family", "identity:occurrence", "family", "absent", ("at", "family")),
    ("a content row at self", "chat:msg", "self", "absent", ("at", "self")),
    ("a scope outside the closed set is the door's, not this reading's", "chat:msg", "galaxy", "absent", ("at", "galaxy")),
    # S3: a key record or seat binding stating none
    ("key record stating none, a Valid bundle names it: federation", "key:record", None, "valid", AT_FED),
    ("seat binding stating none, a Valid bundle names it: federation", "identity:occurrence", None, "valid", AT_FED),
    ("key record stating none, a bundle merely held names it: waits", "key:record", None, "held", W),
    ("seat binding stating none, a bundle merely held names it: waits", "identity:occurrence", None, "held", W),
    ("key record stating none, no bundle held: waits", "key:record", None, "absent", W),
    ("seat binding stating none, no bundle held: waits", "identity:occurrence", None, "absent", W),
    # every other family stating none is Invalid, whatever a bundle holds (a bundle naming it concludes nothing)
    *[("%s stating none, %s: invalid" % (f, g), f, None, g, INV)
      for f in FAMS[2:] for g in GEN],
]
PLANT_CASES = {
    "any_held": ("key:record", None, "held"), "no_sentence": ("key:record", None, "valid"),
    "refuse_wait": ("key:record", None, "absent"), "wide_door": ("chat:msg", None, "valid"),
    "wait_any_family": ("chat:msg", None, "absent"), "accord_by_scope": ("accord:invoke:constitutional:h1", None, "absent"),
}


def check_cases():
    bad = []
    for name, f, s, g, want in CASES:
        got = RP.placement_of(f, s, g)
        if got != want:
            bad.append("cases: %s: %r, expected %r" % (name, got, want))
    return bad


# ---- worlds ------------------------------------------------------------------------------------------------------
HEALED = RP.ROOT_ROWS + ("B1", "H1p", "H2p", "H3p", "SRp", "B2")
ROOT = RP.ROOT_ROWS + ("B1",)
KEEPS = ("B1",) + RP.ROOT_ROWS + ("H1p", "H2p", "H3p", "SRp", "B2", "V2_1", "V2_2", "B3r")


def subsets(objs):
    for bits in itertools.product((0, 1), repeat=len(objs)):
        yield frozenset(o for o, b in zip(objs, bits) if b)


def check_world(name):
    objs = RP.UNIVERSES[name]
    bad, seen = [], {}
    cache = {}
    first = {}

    def note(msg):
        first.setdefault(msg.split(":")[0], msg)
    for S in subsets(objs):
        rd = RP.Reader(S)
        v = {o: rd.verdict(o) for o in S}
        cache[S] = v
        stmts = [o for o in objs if o in RP.STMTS]
        # Inv_RootReads
        if set(ROOT) <= S and (v["B1"] != "Valid" or any(v[x] != "ValidFed" for x in RP.ROOT_ROWS)):
            note("Inv_RootReads: %s" % sorted(S))
        # Inv_NoBorrowedPlacement
        for x in S & RP.ROWS.keys():
            if RP.ROWS[x][2] is None and v[x] == "ValidFed" and not any(
                    x in RP.BUNDLES[b][4] and v[b] == "Valid" for b in S & RP.BUNDLES.keys()):
                note("Inv_NoBorrowedPlacement: %s in %s" % (x, sorted(S)))
        # Inv_NoWiderDoor
        for b in S & RP.BUNDLES.keys():
            if any(RP.ROWS[c][0] not in ("keyrec", "seat") for c in RP.BUNDLES[b][4]) and v[b] == "Valid":
                note("Inv_NoWiderDoor: bundle %s Valid in %s" % (b, sorted(S)))
        for x in S & RP.ROWS.keys():
            if RP.ROWS[x][0] not in ("keyrec", "seat") and RP.ROWS[x][2] is None and v[x] == "ValidFed":
                note("Inv_NoWiderDoor: row %s placed in %s" % (x, sorted(S)))
        # Inv_PastStillReads
        if set(HEALED) | set(stmts) <= S and "V2_1" in objs and name == "all":
            if v["B2"] != "Valid" or v["B1"] != "Valid" or any(v[x] != "ValidFed" for x in RP.ROOT_ROWS):
                note("Inv_PastStillReads: %s" % sorted(S))
        # Inv_TwoRecords
        for b in S & RP.BUNDLES.keys():
            extra = {x for x in S & RP.ROWS.keys()
                     if x not in RP.BUNDLES[b][4] | RP.lineage_cites(b)
                     and any(RP.ROWS[c][0] == RP.ROWS[x][0] and RP.ROWS[c][1] == RP.ROWS[x][1] for c in RP.BUNDLES[b][4])}
            if extra and RP.Reader(S - extra).BV(b) != v[b]:
                note("Inv_TwoRecords: %s in %s" % (b, sorted(S)))
        # Inv_NoNewUnplaced
        for x in S & RP.ROWS.keys():
            if RP.ROWS[x][2] is None and v[x] == "ValidFed" and x not in RP.BUNDLES[RP.ANCHOR][4]:
                note("Inv_NoNewUnplaced: %s in %s" % (x, sorted(S)))
        # Inv_MayNameAgain
        if name == "ratchet" and set(KEEPS) <= S and v["B3r"] != "Valid":
            note("Inv_MayNameAgain: B3r %s in %s" % (v["B3r"], sorted(S)))
    # Inv_OrderFree: no final verdict changes as more is held
    for S, v in cache.items():
        fin = {k: x for k, x in v.items() if x in RP.FINAL}
        for o in objs:
            if o in S:
                continue
            w = cache[S | {o}]
            for k, x in fin.items():
                if w[k] != x:
                    note("Inv_OrderFree: %s was %s, then %s on +%s in %s" % (k, x, w[k], o, sorted(S)))
    return sorted(first.values())


WORLDS = ("all", "adv", "ratchet")

# (planted break, the MUT it sets, the run that must report it)
PLANTS = [
    ("any_held", {"any_held"}, "adv", "Inv_NoBorrowedPlacement"),
    ("no_sentence", {"no_sentence"}, "all", "Inv_RootReads"),
    ("refuse_wait", {"refuse_wait"}, "all", "Inv_OrderFree"),
    ("refuse_unnamed (the model's run: any bundle may name)", {"refuse_unnamed", "scope_any"}, "ratchet", "Inv_OrderFree"),
    ("wide_door", {"wide_door"}, "cases"),
    ("wide_door + any bundle may name (the model's run)", {"wide_door", "scope_any"}, "adv", "Inv_NoWiderDoor"),
    ("place_by_held", {"place_by_held"}, "all", "Inv_TwoRecords"),
    ("in_force_only", {"in_force_only"}, "all", "Inv_PastStillReads"),
    ("strict", {"strict"}, "ratchet", "Inv_MayNameAgain"),
    ("scope_any", {"scope_any"}, "ratchet", "Inv_NoNewUnplaced"),
    ("superseded_void", {"superseded_void"}, "all", "Inv_RootReads"),
    ("wait_any_family", {"wait_any_family"}, "cases"),
    ("accord_by_scope", {"accord_by_scope"}, "cases"),
]


def run(where):
    return check_cases() if where == "cases" else check_world(where)


def fixture():
    """The crate's differential: every placement_of case, and what each held set of a few named worlds reads."""
    worlds = []
    named = [
        ("the minted root, every row held", ["B1", "H1", "H2", "H3", "SR"]),
        ("the minted rows held, the bundle not yet", ["H1", "H2", "H3", "SR"]),
        ("the bundle held, one record missing: waits on it", ["B1", "H1", "H2", "SR"]),
        ("the root and the re-signed rows and B2 with its statements", ["B1", "H1", "H2", "H3", "SR", "H1p", "H2p", "H3p",
                                                                        "SRp", "B2", "V2_1", "V2_2"]),
        ("the adversary's own first bundle, not the anchor: its record places nothing", ["B1", "H1", "H2", "H3", "SR", "AB", "AH"]),
        ("a bundle that names a content row concludes nothing", ["B1", "H1", "H2", "H3", "SR", "X", "BX"]),
        ("a later bundle names a new unplaced record: no bundle places it", ["B1", "H1", "H2", "H3", "SR", "H1p", "H2p",
                                                                             "H3p", "SRp", "B2", "V2_1", "V2_2", "H1u", "B3"]),
        ("a later bundle names the minted record again: Valid", ["B1", "H1", "H2", "H3", "SR", "H1p", "H2p", "H3p", "SRp",
                                                                 "B2", "V2_1", "V2_2", "B3r"]),
    ]
    for name, held in named:
        rd = RP.Reader(held)
        rows = []
        for r in sorted(rd.rows):
            fam, st, g = rd.inputs(r)
            rows.append({"id": r, "family": fam, "stated": st, "genesis": g, "answer": enc(RP.placement_of(fam, st, g))})
        worlds.append({"name": name, "held": sorted(held), "rows": rows,
                       "bundles": {b: rd.BV(b) for b in rd.bundles}})
    return {"cases": [{"name": n, "family": f, "stated": s, "genesis": g, "answer": enc(a)} for n, f, s, g, a in CASES],
            "wired": wired(), "worlds": worlds}


def enc(a):
    return list(a)


WIRED = [(f, g) for f in ("key:record", "identity:occurrence", "chat:msg", "group:roster", "act:ack",
                          "accord:invoke:constitutional:h1", "accord:lifecycle:renewal") for g in GEN]


def wired():
    """`audience::place` over a row that states no scope (audience.py rule 8): placed at federation (the commons),
    waiting on a bundle, or refused `edition2_payload_invalid` (detail `cohort_scope`)."""
    import audience as AU
    out = []
    for f, g in WIRED:
        row = {"id": "x", "family": f, "scope": None, "genesis": g, "signer": "a", "named": []}
        a = AU.place(row, lambda room: (), None)
        out.append({"family": f, "genesis": g, "answer": ["placed", a[1]] if a[0] == "placed" else list(a),
                    "detail": AU.PAYLOAD_DETAIL.get(a[1]) if a[0] == "refused" else None})
    return out


def check_wired():
    bad = []
    for w in wired():
        f, g, a = w["family"], w["genesis"], w["answer"]
        r = RP.placement_of(f, None, g)
        want = ["placed", "commons"] if r == AT_FED else ["wait", "genesis_bundle"] if r == W else ["refused", "edition2_payload_invalid"]
        if a != want:
            bad.append("wired: %s %s: %r, expected %r" % (f, g, a, want))
        if w["detail"] != ("cohort_scope" if want[0] == "refused" else None):
            bad.append("wired: %s %s: the detail is %r" % (f, g, w["detail"]))
    return bad


def main():
    problems = check_cases() + check_wired()
    n_subsets = 0
    for w in WORLDS:
        got = check_world(w)
        n_subsets += 2 ** len(RP.UNIVERSES[w])
        problems += ["%s: %s" % (w, g) for g in got]
    caught = 0
    for name, muts, where, *want in PLANTS:
        RP.MUT.clear()
        RP.MUT.update(muts)
        try:
            got = run(where)
        finally:
            RP.MUT.clear()
        hit = any(g.startswith(want[0]) for g in got) if want else bool(got)
        caught += hit
        print("  plant %-52s %s (%s: %s)" % (name, "caught" if hit else "NOT CAUGHT", where, next((g for g in got if not want or g.startswith(want[0])), "-")[:60]))
        if not hit:
            problems.append("plant %s not caught by %s" % (name, where))
    for p in problems:
        print(p)
    print("RESULT: %s: %d placement cases, %d held sets over %d universes, 8 invariants; %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), n_subsets, len(WORLDS), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
