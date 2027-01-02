#!/usr/bin/env python3
"""
check_onion.py: onion.py, one function for each question of the relays of the Anonymous Tier (RELAYS.md), and the planted
breaks of it.

  1. CASES: the named cases of each function, with the answer each must give (the text's, quoted in RELAYS.md). A case that
     reads a set of rows (the deal) is asked in every order of the rows.
  2. PLANTS: each planted break of onion.py (a MUT switch), which must change at least one case.
  3. --quotes <constitution>: each quotation of RELAYS.md is at rc26, word for word.

    python3 -I check_onion.py      exit 1 on any difference; the last line is RESULT: ok: N cases, K of K planted breaks caught
"""
import glob
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import onion as R  # noqa: E402

OK = {"ml_kem_reuse": False, "x25519_reuse": False}
ML = {"ml_kem_reuse": True, "x25519_reuse": False}
X = {"ml_kem_reuse": False, "x25519_reuse": True}
BOTH = {"ml_kem_reuse": True, "x25519_reuse": True}
IN = ["in_force", "b1"]
PIN = ["pinned", "b9"]


def node(**kw):
    n = {"route": IN, "announced": True, "hop": OK, "opt_out": False, "anonymous": False, "owner": "o1", "lineage": True}
    n.update(kw)
    return n


def rl(node_, rank, owner=None, placed=True):
    return {"node": node_, "owner": owner if owner is not None else "own_" + node_, "rank": rank, "placed": placed}


CASES = []   # (name, fn, args, want)


def case(name, fn, args, want):
    CASES.append((name, fn, args, want))


# ---- 1. the hop key
case("hop key: no half reused is valid", "hop_key_valid", [OK], ["valid"])
case("hop key: the first half reused is refused under the first half's token", "hop_key_valid", [ML], ["refused", R.MLKEM_REUSE])
case("hop key: the second half reused is refused under the second half's token", "hop_key_valid", [X], ["refused", R.X25519_REUSE])
case("hop key: both halves reused is named by the first half (as built, Q6)", "hop_key_valid", [BOTH], ["refused", R.MLKEM_REUSE])
case("hop key: no hop key carried is no key, and no reuse", "hop_key_valid", [None], ["absent"])

# ---- the route leg
case("route: a route in force and announced is live", "route_state", [IN, True], "live")
case("route: in force and not announced is not announced", "route_state", [IN, False], "unannounced")
case("route: a pinned seat is a seat", "route_state", [PIN, False], "seat")
case("route: none is none", "route_state", [["none"], True], "none")
case("route: contested is none until a row names both", "route_state", [["contested", ["b1", "b2"]], True], "none")
case("route: undecided waits for its row", "route_state", [["undecided", "b7"], True], ["wait", "b7"])

# ---- 2. may this node be a relay
case("placed: an announced owned node with a valid hop key is a relay", "placed", [node()], ["relay", []])
case("placed: a node in anonymous mode is not", "placed", [node(anonymous=True)], [["not", "anonymous"], []])
case("placed: an unowned node is not", "placed", [node(owner=None)], [["not", "unowned"], []])
case("placed: an owner's lineage that is not the accepted one is not", "placed", [node(lineage=False)], [["not", "lineage_not_accepted"], []])
case("placed: a node that did not announce is not", "placed", [node(announced=False)], [["not", "unannounced"], []])
case("placed: a node with no route in force is not", "placed", [node(route=["none"])], [["not", "no_route"], []])
case("placed: a contested route is not", "placed", [node(route=["contested", ["b1", "b2"]])], [["not", "no_route"], []])
case("placed: a route that waits waits", "placed", [node(route=["undecided", "b3"])], [["wait", "b3"], []])
case("placed: no hop key is simply not placed", "placed", [node(hop=None)], [["not", "no_hop_key"], []])
case("placed: a hop key that reuses a half is not", "placed", [node(hop=X)], [["not", "hop_key_reused"], []])
case("placed: a node with the marker is not", "placed", [node(opt_out=True)], [["not", "opted_out"], []])
case("placed: the marker takes a node out though its key is valid", "placed", [node(opt_out=True, hop=OK, owner="o2")], [["not", "opted_out"], []])
# R5 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): a seat is a node like any other here
case("placed: a seat with a valid hop key, owner-bound under the accepted lineage, is a relay", "placed", [node(route=PIN)], ["relay", []])
case("placed: a seat with no owner-binding is not: its seat does not stand in place of one", "placed", [node(route=PIN, owner=None)], [["not", "unowned"], []])
case("placed: a seat whose owner's lineage is not the accepted one is not", "placed", [node(route=PIN, lineage=False)], [["not", "lineage_not_accepted"], []])
case("placed: an unowned seat that did not announce is not a relay either", "placed", [node(route=PIN, owner=None, lineage=False, announced=False)], [["not", "unowned"], []])
case("placed: a seat with no hop key is reported seat_without_hop_key", "placed",
     [node(route=PIN, hop=None)], [["not", "no_hop_key"], [R.SEAT_WITHOUT_HOP_KEY]])
case("placed: a seat whose hop key reuses a half is reported seat_without_hop_key", "placed",
     [node(route=PIN, hop=ML)], [["not", "hop_key_reused"], [R.SEAT_WITHOUT_HOP_KEY]])
case("placed: a seat with the marker is reported seat_opted_out", "placed",
     [node(route=PIN, opt_out=True)], [["not", "opted_out"], [R.SEAT_OPTED_OUT]])
case("placed: a seat with the marker and no key is reported for both, in this order", "placed",
     [node(route=PIN, opt_out=True, hop=None)], [["not", "no_hop_key"], [R.SEAT_OPTED_OUT, R.SEAT_WITHOUT_HOP_KEY]])
case("placed: a node that is no seat is reported nothing for a missing key", "placed", [node(hop=None)], [["not", "no_hop_key"], []])

# ---- 3. does this node relay now
PH = lambda w, c, m: {"wifi": w, "charging": c, "metered": m}  # noqa: E731
case("now: no valid hop key first, whatever else", "relays_now", [None, False, "on", "fixed"], ["not", "no_valid_hop_key"])
case("now: a reused half is no valid hop key", "relays_now", [X, False, "on", "fixed"], ["not", "no_valid_hop_key"])
case("now: a seat with no hop key does not relay", "relays_now", [None, True, "default", "fixed"], ["not", "no_valid_hop_key"])
case("now: a seat always, whatever the owner's setting", "relays_now", [OK, True, "opted_out", PH(False, False, True)], ["relays"])
case("now: an owner who opted out does not relay", "relays_now", [OK, False, "opted_out", "fixed"], ["not", "opted_out"])
case("now: an owner who turned it on relays on a phone on battery", "relays_now", [OK, False, "on", PH(False, False, True)], ["relays"])
case("now: by default a fixed node relays", "relays_now", [OK, False, "default", "fixed"], ["relays"])
case("now: by default a phone on Wi-Fi while charging relays", "relays_now", [OK, False, "default", PH(True, True, False)], ["relays"])
case("now: by default a phone on battery does not", "relays_now", [OK, False, "default", PH(True, False, False)], ["not", "device_policy"])
case("now: by default a phone off Wi-Fi does not", "relays_now", [OK, False, "default", PH(False, True, False)], ["not", "device_policy"])
case("now: by default a phone on a metered connection does not (constants.tsv phone_relay_default)", "relays_now", [OK, False, "default", PH(True, True, True)], ["not", "device_policy"])

# ---- 4. the deal, asked in every order of the rows. Ranked 1..9: the ranking is dealt round-robin over the three layers.
DEAL_ROWS = [rl("n%d" % i, i) for i in range(1, 10)]
DEAL_CASES = [
    ("deal: the relays ranked, round-robin over the three layers", DEAL_ROWS,
     {"period": 7, "layers": [["n1", "n4", "n7"], ["n2", "n5", "n8"], ["n3", "n6", "n9"]], "withheld": []}),
    ("deal: the rank decides, not the key", [rl("z", 1), rl("y", 2), rl("x", 3), rl("w", 4)],
     {"period": 7, "layers": [["w", "z"], ["y"], ["x"]], "withheld": []}),
    ("deal: equal ranks are told apart by the key", [rl("b", 5), rl("a", 5), rl("c", 5)],
     {"period": 7, "layers": [["a"], ["b"], ["c"]], "withheld": []}),
    ("deal: a relay not placed is not dealt", [rl("a1", 1), rl("a2", 2, placed=False)],
     {"period": 7, "layers": [["a1"], [], []], "withheld": []}),
    ("deal: two relays of one owner: the lower rank stays (derived by the Constitution's session)", [rl("a1", 3, "p"), rl("a2", 1, "p"), rl("a3", 2)],
     {"period": 7, "layers": [["a2"], ["a3"], []], "withheld": ["a1"]}),
    ("deal: the rule reaches across layers: three relays of one owner, one stays", [rl("a1", 1, "p"), rl("a2", 2, "p"), rl("a3", 3, "p"), rl("b1", 4)],
     {"period": 7, "layers": [["a1"], ["b1"], []], "withheld": ["a2", "a3"]}),
    ("deal: two relays of one owner with one rank: the lower key stays", [rl("a2", 1, "p"), rl("a1", 1, "p")],
     {"period": 7, "layers": [["a1"], [], []], "withheld": ["a2"]}),
    ("deal: a relay stated twice is one relay", [rl("a1", 1, "p"), rl("a1", 1, "p")],
     {"period": 7, "layers": [["a1"], [], []], "withheld": []}),
    ("deal: a relay whose owner is not named is its own owner (a seat)", [dict(rl("s1", 1), owner=None), dict(rl("s2", 2), owner=None)],
     {"period": 7, "layers": [["s1"], ["s2"], []], "withheld": []}),
]
for _n, _rows, _want in DEAL_CASES:
    for _i, _perm in enumerate(itertools.permutations(_rows)):
        if _i >= 24:
            break
        case(_n + ("" if _i == 0 else " (order %d)" % _i), "deal", [7, list(_perm)], _want)

# ---- the period, and the ranks a host states (RELAYS.md R9): the host hashes; the scene carries ranks made that way
case("period: the instant 0 is period 0", "period_of", [0], 0)
case("period: the last second of the first hour is period 0", "period_of", [3599], 0)
case("period: 3,600 s is period 1", "period_of", [3600], 1)
case("period: a later instant", "period_of", [1798848000], 499680)
# SHA-256 over the 25 bytes of the tag, the key id as UTF-8, the period as eight bytes big-endian; the first eight bytes, as a number
RANK_VECTORS = [("n1", 7, 0x044737B0319A6BB6), ("n2", 7, 0x01CFFF60E4CE0086), ("n3", 7, 0x944069AB849221DD),
                ("n4", 7, 0x2DD461046B683A9E), ("n5", 7, 0xBDFCE09697D53070), ("n6", 7, 0x02C90ED0D75DE0AA)]
HROWS = [rl(k, R.rank(k, p)) for k, p, _r in RANK_VECTORS]
for _i, _perm in enumerate(itertools.permutations(HROWS)):
    if _i >= 12:
        break
    case("deal: relays ranked by the hash of tag, key and period" + ("" if _i == 0 else " (order %d)" % _i), "deal", [7, list(_perm)],
         {"period": 7, "layers": [["n2", "n4"], ["n3", "n6"], ["n1", "n5"]], "withheld": []})
# two relays of one owner take turns by period: the lower rank of the period stays
for _p, _keep, _out in ((7, "r1", "r2"), (10, "r2", "r1")):
    _rows = [rl(k, R.rank(k, _p), "own") for k in ("r1", "r2")]
    for _i, _perm in enumerate(itertools.permutations(_rows)):
        case("deal: two relays of one owner take turns by period (period %d keeps %s)%s" % (_p, _keep, "" if _i == 0 else " (order 1)"), "deal",
             [_p, list(_perm)], {"period": _p, "layers": [[_keep], [], []], "withheld": [_out]})

D = {"period": 7, "layers": [["a1", "a2", "a3", "a4"], ["b1", "b2", "b3"], ["c1", "c2", "c3"]], "withheld": []}
D_THIN = {"period": 7, "layers": [["a1", "a2", "a3"], ["b1", "b2"], ["c1", "c2", "c3"]], "withheld": []}
ALL = ["a1", "a2", "a3", "a4", "b1", "b2", "b3", "c1", "c2", "c3"]
# ---- 4. the walk
case("walk: the dealt relays that answer, each layer", "walk", [D, "me", ALL, ALL], [["a1", "a2", "a3", "a4"], ["b1", "b2", "b3"], ["c1", "c2", "c3"]])
case("walk: never the sender itself", "walk", [D, "a2", ALL, ALL], [["a1", "a3", "a4"], ["b1", "b2", "b3"], ["c1", "c2", "c3"]])
case("walk: a relay that does not answer is left out", "walk", [D, "me", ALL, ["a1", "a2", "b1", "c1"]], [["a1", "a2"], ["b1"], ["c1"]])
case("walk: an owner not aged is left out", "walk", [D, "me", ["a1", "b1", "c1"], ALL], [["a1"], ["b1"], ["c1"]])
case("walk: with every owner stated as aged (no least age exists), no relay is left out for age", "walk", [D, "me", ALL, ALL],
     [["a1", "a2", "a3", "a4"], ["b1", "b2", "b3"], ["c1", "c2", "c3"]])
case("walk: a relay not dealt is never a candidate, though it answers", "walk", [D, "me", ALL + ["z9"], ALL + ["z9"]],
     [["a1", "a2", "a3", "a4"], ["b1", "b2", "b3"], ["c1", "c2", "c3"]])
# R8: with the guard of the route, its layer answers the guard alone, and the two other hops come one from each of the two other layers
case("walk: with a guard of layer 0, that layer is the guard alone and the others are the candidates", "walk", [D, "me", ALL, ALL, "a2"],
     [["a2"], ["b1", "b2", "b3"], ["c1", "c2", "c3"]])
case("walk: with a guard of layer 1, that layer is the guard alone", "walk", [D, "me", ALL, ALL, "b3"], [["a1", "a2", "a3", "a4"], ["b3"], ["c1", "c2", "c3"]])
case("walk: with a guard of layer 2, that layer is the guard alone", "walk", [D, "me", ALL, ALL, "c1"], [["a1", "a2", "a3", "a4"], ["b1", "b2", "b3"], ["c1"]])
case("walk: the guard need not answer or be aged to be the hop of its layer", "walk", [D, "me", ["b1"], ["b1"], "a1"], [["a1"], ["b1"], []])
case("walk: a guard dealt to no layer leaves no hop to draw", "walk", [D, "me", ALL + ["z9"], ALL + ["z9"], "z9"], [[], [], []])
case("walk: the sender is never a hop, whatever the guard", "walk", [D, "b1", ALL, ALL, "a2"], [["a2"], ["b2", "b3"], ["c1", "c2", "c3"]])
# ---- the guard
case("guards: the consented contacts that are relays, each with the layer it is dealt to", "guards", [D, ["s1"], "me", ["a1", "b2", "x9"], []], ["contacts", [["a1", 0], ["b2", 1]]])
case("guards: not a contact in a room the route serves", "guards", [D, ["a4"], "me", ["a1", "b2"], ["a1"]], ["contacts", [["b2", 1]]])
case("guards: not the sender", "guards", [D, ["a4"], "a1", ["a1", "b2"], []], ["contacts", [["b2", 1]]])
case("guards: with no such contact, a seat", "guards", [D, ["a4", "c1", "z1"], "me", ["x9"], []], ["seats", [["a4", 0], ["c1", 2]]])
case("guards: with every contact in the room, a seat", "guards", [D, ["a4"], "me", ["a1"], ["a1"]], ["seats", [["a4", 0]]])
case("guards: a contact of the last layer is said to be of it", "guards", [D, [], "me", ["c3"], []], ["contacts", [["c3", 2]]])
# ---- the cover exit
case("cover exit: the exits the routes reach, never the guard", "cover_exit", [["c1", "c2", "c3"], "c2"], ["c1", "c3"])
case("cover exit: a guard that is no exit leaves them all", "cover_exit", [["c1", "c2"], "a1"], ["c1", "c2"])

# ---- 5. may anonymous mode be enabled
case("availability: three dealt and three answering in each layer", "availability", [D, ALL], ["available", [4, 3, 3], [4, 3, 3]])
case("availability: fewer than three dealt to a layer is the floor", "availability", [D_THIN, ALL], [R.TIER_FLOOR, [3, 2, 3], [3, 2, 3]])
case("availability: two dealt to a layer is the floor, not the liveness", "availability", [D_THIN, ["a1"]], [R.TIER_FLOOR, [3, 2, 3], [1, 0, 0]])
case("availability: three dealt and two answering in a layer is the liveness", "availability", [D, ["a1", "a2", "a3", "b1", "b2", "c1", "c2", "c3"]],
     [R.TIER_LIVENESS, [4, 3, 3], [3, 2, 3]])
case("availability: a relay answering and not dealt counts for nothing", "availability", [D, ["a1", "a2", "a3", "b1", "b2", "c1", "c2", "z9", "z8"]],
     [R.TIER_LIVENESS, [4, 3, 3], [3, 2, 2]])
case("availability: three dealt to each layer and exactly three answering", "availability", [D, ["a1", "a2", "a3", "b1", "b2", "b3", "c1", "c2", "c3"]],
     ["available", [4, 3, 3], [3, 3, 3]])

# ---- 6. a transit identity, and referral
case("transit: the node's route is this row", "transit_route", [IN, "b1", "node"], ["is"])
case("transit: a seat's pinned row is its route", "transit_route", [PIN, "b9", "node"], ["is"])
case("transit: another row is in force", "transit_route", [IN, "b2", "node"], ["is_not"])
case("transit: no route in force is none", "transit_route", [["none"], "b1", "node"], ["is_not"])
case("transit: a key that is not of type node", "transit_route", [IN, "b1", "other"], ["is_not"])
case("transit: records that disagree wait", "transit_route", [IN, "b1", "disagree"], ["wait_records"])
case("transit: a route that waits waits", "transit_route", [["undecided", "b5"], "b1", "node"], ["wait_route", "b5"])
case("referral: a route in force and announced is listed", "referral_listed", [IN, True], ["listed"])
case("referral: not announced is not", "referral_listed", [IN, False], ["not"])
case("referral: a seat is listed", "referral_listed", [PIN, False], ["listed"])
case("referral: contested is not", "referral_listed", [["contested", ["b1", "b2"]], True], ["not"])
case("referral: a route that waits waits", "referral_listed", [["undecided", "b5"], True], ["wait", "b5"])

# ---- 7. the exit
KR = lambda t, a: {"kind": "key_record", "identity_type": t, "as_identity": a}  # noqa: E731
case("exit: a rendezvous key offered as an identity is refused", "exit_accepts", [KR("rendezvous", True)], ["refused", R.NOT_AN_IDENTITY])
case("exit: a pseudonym key offered as an identity is refused (as built, Q7)", "exit_accepts", [KR("pseudonym", True)], ["refused", R.NOT_AN_IDENTITY])
case("exit: the same record read as the row's own key is kept", "exit_accepts", [KR("rendezvous", False)], ["store"])
case("exit: a node key offered as an identity is kept", "exit_accepts", [KR("node", True)], ["store"])
case("exit: a route whose node holds a serve seat is kept", "exit_accepts", [{"kind": "rendezvous_route", "seat": True}], ["store"])
case("exit: a route whose node holds no serve seat is not used", "exit_accepts", [{"kind": "rendezvous_route", "seat": False}], ["not_used"])
case("exit: a cover packet hands the store nothing", "exit_accepts", [{"kind": "cover"}], ["nothing"])

# the planted breaks of onion.py (a MUT switch each)
PLANTS = [
    "tokens_swapped", "both_second", "x25519_ignored", "ml_kem_ignored", "absent_valid", "undecided_none", "contested_live", "unannounced_relays",
    "anonymous_relays", "unowned_relays", "lineage_ignored", "marker_ignored", "seat_marker_ok", "seat_in_place_of_owner", "guard_layer_open", "guard_layer_wrong", "guard_not_dealt_open", "guard_layer_unread", "seat_marker_unreported",
    "seat_no_key_unreported", "seat_one_report", "seat_skips_hop_key", "seat_reads_setting", "phone_always", "phone_battery_ok", "phone_metered_ok",
    "owner_repeat_ignored", "owner_higher", "owner_none_kept", "all_layer_zero", "rank_reversed", "sender_kept", "age_ignored", "answering_ignored", "guard_sender", "guard_in_room", "no_last_resort",
    "cover_guard_kept", "floor_two", "liveness_first", "liveness_ignored", "type_ignored", "transit_any_row", "pseudonym_allowed",
    "route_no_seat_ok", "cover_stores", "period_secs_off", "tag_dropped", "period_little_endian",
]


def answers():
    return [R.__dict__[fn](*args) for _n, fn, args, _w in CASES] + [R.rank(k, p) for k, p, _r in RANK_VECTORS]


def problems():
    R.MUT.clear()
    bad = []
    for n, fn, args, want in CASES:
        got = R.__dict__[fn](*args)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for k, p, want in RANK_VECTORS:
        if R.rank(k, p) != want:
            bad.append("rank of %s for period %d: model %#x, want %#x" % (k, p, R.rank(k, p), want))
    if len(R.LAYER_DEAL_TAG) != 25:
        bad.append("the tag is not 25 bytes")
    return bad


def quotes(constitution):
    txt = "".join(open(f).read() for f in glob.glob(os.path.join(constitution, "constitution", "part_*.md")))
    txt += open(os.path.join(constitution, "manifests", "refusal_tokens.tsv")).read()
    txt += open(os.path.join(constitution, "constitution", "constants.tsv")).read()
    bad = []
    n = 0
    for line in open(os.path.join(HERE, "RELAYS.md")):
        if line.startswith("> "):
            n += 1
            if line[2:].rstrip("\n") not in txt:
                bad.append("not at rc26: " + line[2:].strip())
    return n, bad


def fixture():
    R.MUT.clear()
    return {"cases": [{"name": n, "fn": fn, "args": args, "want": want} for n, fn, args, want in CASES]}


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--quotes":
        n, bad = quotes(sys.argv[2])
        print("\n".join(bad))
        print("RESULT: %s: %d quotations" % ("FAIL" if bad else "ok", n))
        return 1 if bad else 0
    bad = problems()
    for b in bad:
        print(b)
    base = answers()
    caught = 0
    for m in PLANTS:
        R.MUT.clear()
        R.MUT.add(m)
        if answers() != base:
            caught += 1
        else:
            print("planted break not caught:", m)
    R.MUT.clear()
    ok = not bad and caught == len(PLANTS)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if ok else "FAIL", len(CASES), caught, len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
