#!/usr/bin/env python3
"""Descent from a bundle, and a counted withdrawal of a grant (root.py: Root.descends, Root.withdrawal_counts), CC 3.2 T6,
P3:85 ("A head the reader does not hold, or whose count is not met, makes the verdict wait, and an Invalid bundle is
no bundle of the lineage"), CC 4.2.1 (3) ("The holders end it by a `withdraws` of the grant row, counted by a strict
majority of the holders of the bundle in force. That row names in `refs.head` the head it acts from"), P3:145, P3:161.

Each case is held bundles (and revocations), a question and the answer; every one is run in EVERY order the bundles can
arrive in and must give one answer. The case that matters most: the prev chain stops at a bundle not held, and the
answer is a wait, never a "no". A planted break (a MUTATION of root.py) is caught when some case then gives another answer.
Run: python3 -I models/trust_root/check_root_descent.py
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import root as RT  # noqa: E402
import check_root as CR  # noqa: E402

B, RV = RT.bundle, RT.revoke
F = CR.F
H3, B0, nxt = CR.H3, CR.B0, CR.nxt
YES, NO, NOTHELD, UNMET = "yes", "no", "head_not_held", "count_not_met"
B1 = nxt("b1", "b0", H3 + ("h4",), ("h1", "h2"))
B2 = nxt("b2", "b1", ("h1", "h2", "h4"), ("h1", "h2", "h4"), version=2)
LIN = [B0, B1, B2]
FORK = [B0, nxt("s1", "b0", H3, ("h1", "h2")), nxt("s2", "b0", H3, ("h2", "h3"))]
JOIN = nxt("j", ("s1", "s2"), H3, ("h1", "h2", "h3"), version=2)
SHORT1 = nxt("b1", "b0", H3, ("h1",))                                       # one voice of three: the count is not met
SHORT2 = nxt("b2", "b1", H3, ("h1", "h2", "h3"), version=2)
BADV = nxt("b1", "b0", H3, ("h1", "h2"), version=5)                         # version_prev_mismatch: Invalid
BADV2 = nxt("b2", "b1", H3, ("h1", "h2", "h3"), version=2)

# (name, bundles, head, bundle, want)
DESCENT = [
    ("a head is its own bundle", LIN, "b1", "b1", YES),
    ("the bundle is on the head's prev chain, one step", LIN, "b1", "b0", YES),
    ("the bundle is on the head's prev chain, two steps", LIN, "b2", "b0", YES),
    ("the bundle is the head's predecessor", LIN, "b2", "b1", YES),
    ("an older head is not a descendant of a newer bundle", LIN, "b0", "b2", NO),
    ("a sibling of the bundle is no descendant of it", FORK, "s1", "s2", NO),
    ("a successor descends from the bundle it extends", FORK, "s1", "b0", YES),
    ("a join descends from each bundle it joins", FORK + [JOIN], "j", "s1", YES),
    ("a join descends from the other bundle it joins", FORK + [JOIN], "j", "s2", YES),
    ("a join descends from their common predecessor", FORK + [JOIN], "j", "b0", YES),
    ("a bundle that is not on the chain, a name no held bundle carries", LIN, "b2", "x9", NO),
    ("the head is not held: wait", LIN, "zz", "b0", NOTHELD),
    ("the head is not held and the bundle is not held either: wait", LIN, "zz", "yy", NOTHELD),
    ("the prev chain stops at a bundle not held (b1): wait, never No", [B0, B2], "b2", "b0", NOTHELD),
    ("the bundle asked about is the one not held: wait", [B0, B2], "b2", "b1", NOTHELD),
    ("a bundle two steps down is not held: wait", [B1, B2], "b2", "b0", NOTHELD),
    ("the head's first predecessor is not held (a first bundle absent): wait", [B1], "b1", "b0", NOTHELD),
    ("a join with one predecessor not held: wait, though the other is on the chain", [B0, FORK[1], JOIN], "j", "s1",
     NOTHELD),
    ("a join with one predecessor not held: wait for the bundle that is held too", [B0, FORK[1], JOIN], "j", "b0",
     NOTHELD),
    ("a head whose count is not met waits", [B0, SHORT1], "b1", "b0", UNMET),
    ("a head whose count is not met waits for itself too", [B0, SHORT1], "b1", "b1", UNMET),
    ("a head built on a bundle whose count is not met waits", [B0, SHORT1, SHORT2], "b2", "b0", UNMET),
    ("a first bundle of the lineage always counts for itself", [B0], "b0", "b0", YES),
    ("an Invalid head (a version that does not follow its predecessor) is no bundle of the lineage", [B0, BADV], "b1",
     "b0", NO),
    ("an Invalid head is none even for itself", [B0, BADV], "b1", "b1", NO),
    ("a head built on an Invalid bundle is none", [B0, BADV, BADV2], "b2", "b0", NO),
    ("a bundle void by S'' and T is no bundle of the lineage", CR.SFW, "s1", "b0", NO),
    ("a bundle void by S'' and T is none for itself", CR.SFW, "s1", "s1", NO),
    ("the bundle that stands beside a void one still descends", CR.SFW, "b2", "b0", YES),
]

GR, RD = RT.grant, RT.reader
G0 = [GR("g1", "b0", "k", "room", ("h1", "h2"))]                             # a grant naming b0
G1 = [GR("g1", "b1", "k", "room", ("h1", "h2", "h4"))]                       # a grant naming b1
GJ = [GR("g1", ("s1", "s2"), "k", "room", ("h1", "h2"))]                    # a grant naming two bundles
RD2 = RD(anchor="b0", acks=("b2",))                                         # heads (b2)
RD1 = RD(anchor="b0", acks=("b1",))                                         # heads (b2, sx): a sibling of b1 is a tip too
SX = nxt("sx", "b0", H3, ("h1", "h2"))                                      # a sibling of b1
OTHER = B("x0", "other", 0, H3, seats=("n1",))                               # another lineage's first bundle
COUNTS, WAITS, NOTHING = "counts", "waits", "nothing"

# (name, bundles, revokes, grants, reader, head, signers, want): want (answer, reason)
WITHDRAWAL = [
    ("counts: a strict majority of the holders of the head, the head in force", LIN, [], G0, RD2, "b2", ("h1", "h2"),
     (COUNTS, None)),
    ("counts: a head in the past of the bundle in force is on the line", LIN, [], G0, RD2, "b1", ("h1", "h2", "h3"),
     (COUNTS, None)),
    ("counts: the grant's own bundle is on the line and is a descendant of itself", LIN, [], G0, RD2, "b0", ("h1", "h2"),
     (COUNTS, None)),
    ("counts: counted over the holders of the bundle it names (b2's three, not b1's four)", LIN, [], G0, RD2, "b2",
     ("h1", "h4"), (COUNTS, None)),
    ("counts: tips that fold are on the line, each of them (a sibling of b1 beside b2)", LIN + [SX], [], G0, RD1, "sx",
     ("h1", "h2"), (COUNTS, None)),
    ("counts: tips that fold, the other tip", LIN + [SX], [], G0, RD1, "b2", ("h1", "h2"), (COUNTS, None)),
    ("counts: tips s1 and s2 of one bundle", FORK, [], G0, RD(anchor="b0", acks=("s1", "s2")), "s2", ("h2", "h3"),
     (COUNTS, None)),
    ("counts: a grant naming two bundles, a head descending from either", FORK + [JOIN], [], GJ,
     RD(anchor="b0", acks=("j",)), "j", ("h1", "h2"), (COUNTS, None)),
    ("counts: the head descends from the other bundle the grant names", FORK, [], GJ, RD(anchor="b0", acks=("s1", "s2")),
     "s2", ("h2", "h3"), (COUNTS, None)),
    ("nothing: short of a strict majority (an exact half)", LIN, [], G0, RD2, "b1", ("h1", "h2"),
     (NOTHING, "withdrawal_count_short")),
    ("nothing: one voice of three", [B0], [], G0, RD(anchor="b0"), "b0", ("h1",), (NOTHING, "withdrawal_count_short")),
    ("nothing: keys that hold no seat", LIN, [], G0, RD2, "b2", ("x1", "x2", "x3", "h1"),
     (NOTHING, "withdrawal_count_short")),
    ("nothing: a holder counts once however often it signs", [B0], [], G0, RD(anchor="b0"), "b0", ("h1", "h1", "h1"),
     (NOTHING, "withdrawal_count_short")),
    ("nothing: a holder whose key is revoked is no voice", [B0], [RV("h2")], G0, RD(anchor="b0"), "b0", ("h1", "h2"),
     (NOTHING, "withdrawal_count_short")),
    ("counts: a revoked holder leaves the base, the two live holders", [B0], [RV("h3")], G0, RD(anchor="b0"), "b0",
     ("h1", "h2"), (COUNTS, None)),
    ("nothing: a head the reader has replaced: a sibling of a successor it acknowledged", LIN + [SX], [], G0, RD2, "sx",
     ("h1", "h2"), (NOTHING, "withdrawal_not_in_line")),
    ("nothing: a head of another lineage", [B0, OTHER], [], G0, RD(anchor="b0"), "x0", ("h1", "h2", "h3"),
     (NOTHING, "withdrawal_not_from_grant_bundle")),
    ("nothing: a head older than the bundle the grant names", LIN, [], G1, RD2, "b0", ("h1", "h2", "h3"),
     (NOTHING, "withdrawal_not_from_grant_bundle")),
    ("nothing: a head void by S'' and T", CR.SFW, [], G0, RD(anchor="b0", acks=("b2",)), "s1", ("h1", "h2"),
     (NOTHING, "withdrawal_bundle_void")),
    ("nothing: an Invalid head", [B0, BADV], [], G0, RD(anchor="b0"), "b1", ("h1", "h2", "h3"),
     (NOTHING, "withdrawal_bundle_void")),
    ("waits: the head is not held", LIN, [], G0, RD2, "zz", ("h1", "h2", "h3"), (WAITS, "withdrawal_head_not_held")),
    ("waits: a predecessor its count needs is not held", [B0, B2], [], G0, RD(anchor="b0"), "b2", ("h1", "h2", "h4"),
     (WAITS, "withdrawal_head_not_held")),
    ("waits: the head's count is not met", [B0, SHORT1], [], G0, RD(anchor="b0"), "b1", ("h1", "h2", "h3"),
     (WAITS, "withdrawal_count_not_met")),
    ("waits: a head built on a bundle whose count is not met", [B0, SHORT1, SHORT2], [], G0, RD(anchor="b0"), "b2",
     ("h1", "h2", "h3"), (WAITS, "withdrawal_count_not_met")),
    ("waits: the reader's anchor is not held", LIN, [], G0, RD(anchor="zz"), "b2", ("h1", "h2"),
     (WAITS, "genesis_bundle_not_anchored")),
    ("waits: the grant is not held", LIN, [], [], RD2, "b2", ("h1", "h2"), (WAITS, "grant_unknown")),
]


DESCENT = [(n, CR.resign(bs), h, b, w) for n, bs, h, b, w in DESCENT]
WITHDRAWAL = [(n, CR.resign(bs), rv, gs, rd, h, sg, w) for n, bs, rv, gs, rd, h, sg, w in WITHDRAWAL]


def orders(bs):
    return itertools.permutations(bs)


def run():
    bad, n = [], 0
    for name, bs, head, bundle, want in DESCENT:
        for perm in orders(bs):
            n += 1
            got = RT.Root(list(perm)).descends(head, bundle)
            if got != want:
                bad.append("descends: %s: order %s: %s != %s" % (name, [b["id"] for b in perm], got, want)); break
    for name, bs, rv, gs, rd, head, signers, want in WITHDRAWAL:
        for perm in orders(bs):
            n += 1
            got = RT.Root(list(perm), rv, gs).withdrawal_counts("g1", head, list(signers), rd)
            if got != want:
                bad.append("withdrawal: %s: order %s: %s != %s" % (name, [b["id"] for b in perm], got, want)); break
    return bad, n


def fixture():
    """The cases for the crate (tests/root_descent.rs)."""
    return {"about": "descent from a bundle and a counted withdrawal of a grant (models/trust_root/check_root_descent.py, "
                     "root.py: descends, withdrawal_counts)",
            "descent": [{"name": name, "bundles": [CR.benc(b) for b in bs], "head": head, "bundle": bundle, "want": want}
                        for name, bs, head, bundle, want in DESCENT],
            "withdrawal": [{"name": name, "bundles": [CR.benc(b) for b in bs],
                            "revokes": [{"key": r["key"], "by": r["by"], "bound": r["bound"]} for r in rv],
                            "grants": [{"id": g["id"], "bundles": list(g["bundles"])} for g in gs], "reader": CR.renc(rd),
                            "head": head, "signers": list(signers), "want": [want[0], want[1]]}
                           for name, bs, rv, gs, rd, head, signers, want in WITHDRAWAL]}


PLANTS = ("descends_missing_is_no", "descends_unmet_is_no", "descends_invalid_waits", "descends_void_ok",
          "descends_by_names", "descends_self_no", "descends_head_unheld_no", "withdrawal_line_unread",
          "withdrawal_all_heads", "withdrawal_grant_bundle_unread", "withdrawal_waits_is_nothing",
          "withdrawal_unheld_is_nothing", "withdrawal_invalid_waits", "withdrawal_unanchored_nothing",
          "withdrawal_one_voice", "withdrawal_revoked_counts")


def main():
    bad, n = run()
    for b in bad: print(b)
    missed = []
    for p in PLANTS:
        RT.MUT.add(p)
        try:
            hit, _ = run()
        finally:
            RT.MUT.discard(p)
        print("  plant %-30s %s" % (p, ("caught by: " + hit[0][:90]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(p)
    ok = not bad and not missed
    print("RESULT: %s: %d checks (%d descent cases, %d withdrawal cases) over every arrival order, %d of %d planted breaks caught" % (
        "ok" if ok else "%d problems" % (len(bad) + len(missed)), n, len(DESCENT), len(WITHDRAWAL),
        len(PLANTS) - len(missed), len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
