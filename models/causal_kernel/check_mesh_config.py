#!/usr/bin/env python3
"""MESH_CONFIG.md against mesh_config.py: named cases with answers written from the page, and planted breaks."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesh_config as M
import check_accord_halt as CA

HR = 3600 * 1000
G, nxt, ROT, SIB, TWO_KEYS = CA.G, CA.nxt, CA.ROT, CA.SIB, CA.TWO_KEYS
W = CA.W
PAGE, ROUND, CEIL, TRACE = "antientropy.page_limit", "antientropy.round_secs", "load.ceiling", "feature.trace_replication"
TARGET = "redundancy.target_holders"


def D(key, value, *voices, root="R1", heads=("b1",), at=0, target=None):
    """A durable row: the keys whose statements are held; `target`: the lasting row it replaces."""
    return (root, "durable", key, value, None, heads, voices, at * HR, None, target)


def X(key, target, *voices, root="R1", heads=("b1",), at=0):
    """A withdrawal of a lasting row: the keys whose statements are held."""
    return (root, "withdrawal", key, None, None, heads, voices, at * HR, None, target)


def E(key, value, signer="a", hours=1, at=0, root="R1", heads=("b1",)):
    """An emergency relief by one holder, valid for `hours` after `at` (hours)."""
    return (root, "emergency", key, value, signer, heads, (), at * HR, (at + hours) * HR, None)


def L(w=None, accepted=True, **more):
    out = {"R1": (w or W(), accepted)}
    out.update(more)
    return out


# (name, lineages, rows, now in hours, key, owner defaults, consumed keys, want (value, taken))
ALL = {PAGE, ROUND, CEIL, TRACE, TARGET, "feature.av_streams"}
SETTING = [
    ("nothing held: the owner's default", L(), {}, 0, PAGE, {}, ALL, (500, False)),
    ("two of three holders set a lower page limit", L(), {"d": D(PAGE, 100, "a", "b")}, 0, PAGE, {}, ALL, (100, True)),
    ("one holder of three is no majority: a durable row concludes nothing", L(), {"d": D(PAGE, 100, "a")}, 0, PAGE, {}, ALL, (500, False)),
    ("a value that lets more flow than the default concludes nothing", L(), {"d": D(PAGE, 1000, "a", "b")}, 0, PAGE, {}, ALL, (500, False)),
    ("a value equal to the default lets no more flow: it stands", L(), {"d": D(PAGE, 500, "a", "b")}, 0, PAGE, {}, ALL, (500, True)),
    ("where a lower value lets more flow, a lower value concludes nothing", L(), {"d": D(ROUND, 30, "a", "b")}, 0, ROUND, {}, ALL, (60, False)),
    ("where a lower value lets more flow, a higher value stands", L(), {"d": D(ROUND, 120, "a", "b")}, 0, ROUND, {}, ALL, (120, True)),
    ("the owner's own default is the flow a value is read against", L(), {"d": D(PAGE, 300, "a", "b")}, 0, PAGE, {PAGE: 200}, ALL, (200, False)),
    ("a value under the owner's own default stands", L(), {"d": D(PAGE, 100, "a", "b")}, 0, PAGE, {PAGE: 200}, ALL, (100, True)),
    ("a durable row over a replaced bundle concludes nothing",
     L(W(bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",))), {"d": D(PAGE, 100, "a", "b")}, 0, PAGE, {}, ALL, (500, False)),
    ("a durable row over the bundle in force stands",
     L(W(bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",))), {"d": D(PAGE, 100, "a", "b", heads=("b2",))}, 0, PAGE, {}, ALL, (100, True)),
    ("a durable row over a bundle not held waits",
     L(), {"d": D(PAGE, 100, "a", "b", heads=("b9",))}, 0, PAGE, {}, ALL, (500, False)),
    ("at a fork a majority at one tip only concludes nothing",
     L(W(bundles=CA.ONE_SIDE, tips=("r", "s2"))), {"d": D(PAGE, 100, "a", "bx", heads=("r", "s2"))}, 0, PAGE, {}, ALL, (500, False)),
    ("at a fork a majority at each tip stands",
     L(W(bundles=CA.ONE_SIDE, tips=("r", "s2"))), {"d": D(PAGE, 100, "a", "c", heads=("r", "s2"))}, 0, PAGE, {}, ALL, (100, True)),
    # emergency relief
    ("one holder's relief stands within its hour", L(), {"e": E(PAGE, 10)}, 0, PAGE, {}, ALL, (10, True)),
    ("a relief ends at its valid_until with no further row", L(), {"e": E(PAGE, 10)}, 1, PAGE, {}, ALL, (500, False)),
    ("a relief stands until the last instant before valid_until", L(), {"e": E(PAGE, 10, hours=72)}, 71, PAGE, {}, ALL, (10, True)),
    ("a relief of more than 72 hours concludes nothing", L(), {"e": E(PAGE, 10, hours=73)}, 0, PAGE, {}, ALL, (500, False)),
    ("a relief of exactly 72 hours stands", L(), {"e": E(PAGE, 10, hours=72)}, 0, PAGE, {}, ALL, (10, True)),
    ("a relief with no valid_until concludes nothing", L(), {"e": ("R1", "emergency", PAGE, 10, "a", ("b1",), (), 0, None, None)}, 0, PAGE, {}, ALL, (500, False)),
    ("a relief that ends before it was asserted concludes nothing", L(), {"e": E(PAGE, 10, hours=-1, at=5)}, 0, PAGE, {}, ALL, (500, False)),
    ("a relief by a key no bundle in force seats concludes nothing", L(), {"e": E(PAGE, 10, signer="x")}, 0, PAGE, {}, ALL, (500, False)),
    ("a relief by a rotated holder's new key stands", L(W(bundles=(G, CA.ROT), tips=("r",))), {"e": E(PAGE, 10, signer="bx", heads=("r",))}, 0, PAGE, {}, ALL, (10, True)),
    ("at a fork a holder of either tip relieves", L(W(bundles=TWO_KEYS, tips=("r", "s"))), {"e": E(PAGE, 10, signer="bx", heads=("r", "s"))}, 0, PAGE, {}, ALL, (10, True)),
    ("a relief that names a bundle not in force concludes nothing", L(W(bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",))), {"e": E(PAGE, 10)}, 0, PAGE, {}, ALL, (500, False)),
    ("a relief that lets more flow concludes nothing", L(), {"e": E(PAGE, 900)}, 0, PAGE, {}, ALL, (500, False)),
    ("a ceiling of zero is a halt: out of range, concludes nothing", L(), {"e": E(CEIL, 0)}, 0, CEIL, {}, ALL, (64, False)),
    ("a flag at zero is a pause, and stands", L(), {"e": E(TRACE, 0)}, 0, TRACE, {}, ALL, (0, True)),
    ("a value above the registry's range concludes nothing", L(), {"d": D(ROUND, 86401, "a", "b")}, 0, ROUND, {}, ALL, (60, False)),
    # a holder's second relief
    ("a holder's relief while their own earlier one is in force concludes nothing, the earlier stands",
     L(), {"e1": E(PAGE, 10, hours=10), "e2": E(PAGE, 20, at=5, hours=10)}, 6, PAGE, {}, ALL, (10, True)),
    ("after the earlier one ended a new one stands", L(), {"e1": E(PAGE, 10, hours=10), "e2": E(PAGE, 20, at=10, hours=10)}, 11, PAGE, {}, ALL, (20, True)),
    ("another holder's relief on the same key stands beside it", L(), {"e1": E(PAGE, 20, hours=10), "e2": E(PAGE, 10, signer="b", at=5, hours=10)}, 6, PAGE, {}, ALL, (10, True)),
    ("another key's relief by the same holder stands", L(), {"e1": E(PAGE, 10, hours=10), "e2": E(ROUND, 120, at=5, hours=10)}, 6, ROUND, {}, ALL, (120, True)),
    ("the same holder under a rotated key is the same holder", L(W(bundles=TWO_KEYS, tips=("r", "s"))),
     {"e1": E(PAGE, 20, signer="b", hours=10, heads=("r", "s")), "e2": E(PAGE, 10, signer="bx", at=5, hours=10, heads=("r", "s"))}, 6, PAGE, {}, ALL, (20, True)),
    ("a relief that concluded nothing is not in force: the next one stands",
     L(), {"e1": E(PAGE, 10, hours=72), "e2": E(PAGE, 20, at=10, hours=72), "e3": E(PAGE, 30, at=80, hours=10)}, 81, PAGE, {}, ALL, (30, True)),
    ("two reliefs asserted at one instant: neither is earlier, both stand, the more restrictive rules",
     L(), {"e1": E(PAGE, 20), "e2": E(PAGE, 10)}, 0, PAGE, {}, ALL, (10, True)),
    # a relief's head: the holder of the bundle it names (CC 4.2.1, answer 1)
    ("a relief by a holder of a sibling bundle in force that its head does not name concludes nothing",
     L(W(bundles=TWO_KEYS, tips=("r", "s"))), {"e": E(PAGE, 10, signer="bx", heads=("s",))}, 0, PAGE, {}, ALL, (500, False)),
    ("a relief by a holder of the sibling bundle it names stands",
     L(W(bundles=TWO_KEYS, tips=("r", "s"))), {"e": E(PAGE, 10, signer="bx", heads=("r",))}, 0, PAGE, {}, ALL, (10, True)),
    ("a relief that names a bundle not held waits", L(), {"e": E(PAGE, 10, heads=("b9",))}, 0, PAGE, {}, ALL, (500, False)),
    # the owner's default may sit above the range; the range binds the value (answers 7, 9)
    ("the owner's default above the range: a value in the range stands", L(), {"d": D(PAGE, 9000, "a", "b")}, 0, PAGE, {PAGE: 20000}, ALL, (9000, True)),
    ("the owner's default above the range: a value above the range concludes nothing", L(), {"d": D(PAGE, 15000, "a", "b")}, 0, PAGE, {PAGE: 20000}, ALL, (20000, False)),
    # a lasting row ends by a counted withdrawal, or is replaced by a lasting row that names it (CC 2.4.1.1 rule 0, answer 3)
    ("a counted withdrawal ends a lasting row", L(), {"d": D(PAGE, 100, "a", "b"), "x": X(PAGE, "d", "a", "c", at=1)}, 0, PAGE, {}, ALL, (500, False)),
    ("a withdrawal by one holder of three ends nothing", L(), {"d": D(PAGE, 100, "a", "b"), "x": X(PAGE, "d", "a", at=1)}, 0, PAGE, {}, ALL, (100, True)),
    ("a replacement that stands ends the row it names and rules alone",
     L(), {"d": D(PAGE, 100, "a", "b"), "n": D(PAGE, 300, "a", "b", at=1, target="d")}, 0, PAGE, {}, ALL, (300, True)),
    ("a replacement that is short ends nothing", L(), {"d": D(PAGE, 100, "a", "b"), "n": D(PAGE, 300, "a", at=1, target="d")}, 0, PAGE, {}, ALL, (100, True)),
    ("two lasting rows, neither naming the other, compose to the more restrictive",
     L(), {"d": D(PAGE, 100, "a", "b"), "n": D(PAGE, 300, "a", "b", at=1)}, 0, PAGE, {}, ALL, (100, True)),
    ("a withdrawal names a row of another key: it ends nothing",
     L(), {"d": D(PAGE, 100, "a", "b"), "x": X(ROUND, "d", "a", "c", at=1)}, 0, PAGE, {}, ALL, (100, True)),
    ("a withdrawal of a row of another root ends nothing",
     L(R2=(W(), True)), {"d": D(PAGE, 100, "a", "b"), "x": X(PAGE, "d", "a", "c", at=1, root="R2")}, 0, PAGE, {}, ALL, (100, True)),
    ("a withdrawal names a relief: the relief ends only at its valid_until",
     L(), {"e": E(PAGE, 10, hours=10), "x": X(PAGE, "e", "a", "c", at=1)}, 0, PAGE, {}, ALL, (10, True)),
    ("a withdrawn row whose withdrawal is itself withdrawn stays ended",
     L(), {"d": D(PAGE, 100, "a", "b"), "x": X(PAGE, "d", "a", "c", at=1), "y": X(PAGE, "x", "a", "c", at=2)}, 0, PAGE, {}, ALL, (500, False)),
    # more than one root
    ("two roots both accepted: the more restrictive value",
     L(R2=(W(), True)), {"x": D(PAGE, 400, "a", "b"), "y": D(PAGE, 100, "a", "b", root="R2")}, 0, PAGE, {}, ALL, (100, True)),
    ("two roots, the more restrictive one first in the list: the same answer",
     L(R2=(W(), True)), {"y": D(PAGE, 100, "a", "b", root="R2"), "x": D(PAGE, 400, "a", "b")}, 0, PAGE, {}, ALL, (100, True)),
    ("where a lower value lets more flow, the higher value is the more restrictive",
     L(R2=(W(), True)), {"x": D(ROUND, 90, "a", "b"), "y": D(ROUND, 300, "a", "b", root="R2")}, 0, ROUND, {}, ALL, (300, True)),
    ("a root the node's owner does not accept counts for nothing",
     L(R2=(W(), False)), {"y": D(PAGE, 100, "a", "b", root="R2")}, 0, PAGE, {}, ALL, (500, False)),
    ("a relief of one root and a durable row of another compose",
     L(R2=(W(), True)), {"e": E(PAGE, 50), "y": D(PAGE, 100, "a", "b", root="R2")}, 0, PAGE, {}, ALL, (50, True)),
    # the consumer
    ("a key this node has no consumer for: kept, nothing taken", L(), {"d": D(PAGE, 100, "a", "b")}, 0, PAGE, {}, ALL - {PAGE}, (500, False)),
    ("a key with no default stated anywhere: no value can be compared, nothing stands", L(), {"d": D(TARGET, 3, "a", "b")}, 0, TARGET, {}, ALL, (None, False)),
    ("a key with an owner's default: a value under it stands", L(), {"d": D(TARGET, 3, "a", "b")}, 0, TARGET, {TARGET: 5}, ALL, (3, True)),
]

# (name, lineages, rows, now in hours, owner, want: each row's state)
STATES = [
    ("a key outside the registry is refused at admission", L(), {"x": D("made.up", 1, "a", "b")}, 0, {}, {"x": "refused"}),
    ("a registry key is kept", L(), {"x": D(PAGE, 100, "a", "b")}, 0, {}, {"x": "stands"}),
    ("a relief of a root not accepted is unaccepted", L(accepted=False), {"x": E(PAGE, 10)}, 0, {}, {"x": "unaccepted"}),
    ("a relief past its end is expired", L(), {"x": E(PAGE, 10)}, 5, {}, {"x": "expired"}),
    ("a second relief by the holder is relieved_already",
     L(), {"e1": E(PAGE, 10, hours=10), "e2": E(PAGE, 20, at=5, hours=10)}, 0, {}, {"e1": "stands", "e2": "relieved_already"}),
    ("a relief by a stranger is not_holder", L(), {"x": E(PAGE, 10, signer="x")}, 0, {}, {"x": "not_holder"}),
    ("an overlong relief is ill_formed", L(), {"x": E(PAGE, 10, hours=100)}, 0, {}, {"x": "ill_formed"}),
    ("an expanding value is named", L(), {"x": D(PAGE, 900, "a", "b")}, 0, {}, {"x": "expands"}),
    ("a durable row over a bundle not held waits", L(), {"x": D(PAGE, 100, "a", "b", heads=("b9",))}, 0, {}, {"x": "waits"}),
    ("a relief over a bundle not held waits", L(), {"x": E(PAGE, 10, heads=("b9",))}, 0, {}, {"x": "waits"}),
    ("a relief over a bundle held and not in force is replaced",
     L(W(bundles=(G, nxt("b2", "a", "b", "d")), tips=("b2",))), {"x": E(PAGE, 10)}, 0, {}, {"x": "replaced"}),
    ("a withdrawn row is named ended", L(), {"d": D(PAGE, 100, "a", "b"), "x": X(PAGE, "d", "a", "c", at=1)}, 0, {}, {"d": "ended", "x": "stands"}),
    ("a range miss is kept and named", L(), {"x": D(CEIL, 0, "a", "b")}, 0, {}, {"x": "out_of_range"}),
    ("a short count is named", L(), {"x": D(PAGE, 100, "a")}, 0, {}, {"x": "short"}),
]

PLANTS = ("unknown_key_kept", "expand_unread", "ttl_unread", "range_unread", "edge_unread", "head_unread", "one_tip", "stranger_relieves",
          "head_unread_relief", "no_expiry", "other_holder_blocks", "tie_blocks", "void_in_force", "window_unread", "least_restrictive",
          "first_wins", "by_key_holder", "withdrawal_unread", "replace_unread", "target_any_key", "target_any_form", "withdraw_one_voice", "head_signer_unread", "unconsumed_taken", "unconsumed_applied")


def problems():
    bad = []
    for n, ls, rows, now, key, owner, cons, want in SETTING:
        got = M.setting(ls, rows, now * HR, key, owner, cons)
        if got != want: bad.append((n, got, want))
    for n, ls, rows, now, owner, want in STATES:
        got = M.states(ls, rows, now * HR, owner)
        if got != want: bad.append((n, got, want))
    return bad


def fixture():
    """What the crate's tests replay: each case as the model answers it (the wants above, which the check holds the model to)."""
    def lin(ls):
        return {r: {"bundles": [list(map(list, (b[1], b[2], b[3], b[4]))) + [b[0]] for b in w.bundles], "tips": list(w.tips), "accepted": a}
                for r, (w, a) in ls.items()}
    def row(r): return [x if not isinstance(x, tuple) else list(x) for x in r]
    s = [{"name": n, "lineages": lin(ls), "rows": {i: row(r) for i, r in rows.items()}, "now": now * HR, "key": key, "owner": owner,
          "consumes": sorted(cons), "want": list(want)} for n, ls, rows, now, key, owner, cons, want in SETTING]
    t = [{"name": n, "lineages": lin(ls), "rows": {i: row(r) for i, r in rows.items()}, "now": now * HR, "owner": owner, "want": want}
         for n, ls, rows, now, owner, want in STATES]
    return {"settings": s, "states": t}


def main():
    bad = problems()
    for b in bad[:12]: print("DIFF", b)
    missed = 0
    for p in PLANTS:
        M.MUT.add(p)
        try: hit = problems()
        finally: M.MUT.discard(p)
        print("  plant %-22s %s" % (p, "caught by %d: %s" % (len(hit), str(hit[0][:1])[:90]) if hit else "NOT CAUGHT"))
        missed += not hit
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(SETTING) + len(STATES), len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
