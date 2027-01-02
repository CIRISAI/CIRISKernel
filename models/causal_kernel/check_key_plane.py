#!/usr/bin/env python3
"""
check_key_plane.py: key_plane.py, one function for each question of what a node hands and takes on the key plane
(KEY_PLANE.md), and the planted breaks of it.

  1. CASES: the named cases of each function with the answer each must give (the text's, quoted in KEY_PLANE.md);
  2. ORDERS: where the order in which rows arrive could matter (the closure of the required set, the first frame), every
     arrival order of the case's rows gives the one answer;
  3. PLANTS: each planted break of key_plane.py, which must change at least one case.

    python3 -I check_key_plane.py      exit 1 on any difference; the last line is RESULT: ok: N cases, K of K planted breaks caught
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import key_plane as KP  # noqa: E402


def row(i, fam, signer, named=()):
    return {"id": i, "family": fam, "signer": signer, "named": list(named)}


REC = "key:record"
REV = "key:revocation"
OCC = "identity:occurrence"
OCCREV = "identity:occurrence_revocation"
OWN = "ownership:owner:node:v1"
CHAT = "chat:msg"
HALT = "accord:invoke:constitutional:h"
NOTIFY = "accord:invoke:notify:n"
LIFE = "accord:lifecycle"

# ---- the seat readings of a world: person pa owns n1 (by her device key a1); her live keys are a1 and a2; her nodes n1 and n2
S1 = {"owner": {"n1": "a1", "n2": "a1"}, "person": {"a1": "pa", "a2": "pa", "bd": "pb"},
      "keys": {"pa": ["a1", "a2"], "pb": ["bd"]}, "nodes": {"pa": ["n1", "n2"], "pb": ["bn"]}}
S_NOOWNER = {"owner": {}, "person": {}, "keys": {}, "nodes": {}}
S_NODEPERSON = {"owner": {}, "person": {"n9": "pb"}, "keys": {"pb": ["bd"]}, "nodes": {"pb": ["bn"]}}
S_OWNERONLY = {"owner": {"n1": "o1"}, "person": {}, "keys": {}, "nodes": {}}      # an owner that is no device of any person
S_TWO = {"owner": {"n1": "a1"}, "person": {"n1": "pc", "a1": "pa"}, "keys": {"pa": ["a1"], "pc": ["c1"]},
         "nodes": {"pa": ["n1"], "pc": ["cn"]}}

REQ = {"people": ["pa"], "keys": ["a1", "a2"], "nodes": ["n1", "n2"], "holds": None}      # what the peer holds is not known: every revocation is required (as before K3)
REQK = {"people": ["pa"], "keys": ["a1", "a2"], "nodes": ["n1", "n2"], "holds": []}     # known: it holds nothing
NOREQ = {"people": [], "keys": ["n9"], "holds": []}
NOREQU = {"people": [], "keys": ["n9"], "holds": None}
# a peer that holds the record of the key "rk", a row the key "sk" signed and a row that names the key "nk" (K3, a fact about the peer)
HOLDS = {"people": [], "keys": ["n9"], "holds": ["rk", "sk", "nk"]}
PEER = "peer"
SEAT = "serve_seat"
EVERY = ["everyone"]

CASES = []


def case(name, fn, args, want):
    CASES.append((name, fn, args, want))


# ---- 1. required_identities (A53)
case("req: the node, its live owner, the person, the person's live keys and nodes", "required_identities", ["n1", S1],
     {"people": ["pa"], "keys": ["a1", "a2"], "nodes": ["n1", "n2"], "holds": None})
case("req: a node with no owner and no person requires itself alone", "required_identities", ["n9", S_NOOWNER],
     {"people": [], "keys": [], "nodes": ["n9"], "holds": None})
case("req: a live owner that is no device of a person is required", "required_identities", ["n1", S_OWNERONLY],
     {"people": [], "keys": ["o1"], "nodes": ["n1"], "holds": None})
case("req: a node's own key that acts for a person brings the person", "required_identities", ["n9", S_NODEPERSON],
     {"people": ["pb"], "keys": ["bd"], "nodes": ["bn", "n9"], "holds": None})
case("req: the person of the node and the person of its owner are both read", "required_identities", ["n1", S_TWO],
     {"people": ["pa", "pc"], "keys": ["a1", "c1"], "nodes": ["cn", "n1"], "holds": None})

# ---- required_row (copy's `required`)
case("row: a key record naming a required key is required", "required_row", [row("k1", REC, "n1", ["n1"]), REQ], True)
case("row: a key record of a stranger is not", "required_row", [row("k2", REC, "s", ["s"]), REQ], False)
# K3 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338): a revocation is required only of a peer that holds the
# key's record, a row the key signed, or a row that names it
case("row: a revocation of a key the peer holds a record of is required", "required_row", [row("v1", REV, "s", ["rk"]), HOLDS], True)
case("row: a revocation of a key the peer holds a row of, signed by it, is required", "required_row", [row("v1", REV, "s", ["sk"]), HOLDS], True)
case("row: a revocation of a key a row the peer holds names is required", "required_row", [row("v1", REV, "s", ["nk"]), HOLDS], True)
case("row: a revocation of a key the peer holds nothing of is not required", "required_row", [row("v1", REV, "s", ["s"]), HOLDS], False)
case("row: a revocation naming a required identity is not required for that alone", "required_row", [row("v1", REV, "s", ["n1"]), REQK], False)
case("row: an occurrence revocation is a revocation, required of a holder", "required_row", [row("v2", OCCREV, "s", ["rk"]), HOLDS], True)
case("row: an occurrence revocation of a key nothing is held of is not required", "required_row", [row("v2", OCCREV, "s", ["s"]), REQK], False)
case("row: an occurrence naming the person is required", "required_row", [row("o1", OCC, "s", ["pa"]), REQ], True)
# K2: the key plane is the key record, the occurrence and the revocation; an owner-binding is not of it
# CC 5.2 (rc27): two sets, and neither holds the other: a list key with its record and occurrence, a node with its record and binding
case("row: an owner-binding naming a node of the person is off the key plane but still required (K8)", "required_row", [row("w1", OWN, "s", ["n2"]), REQ], True)
case("row: an owner-binding naming a key of the person's list is not required (a list key is owed its record and occurrence)", "required_row", [row("w1", OWN, "s", ["a2"]), REQ], False)
case("row: an occurrence naming a key of the person's list is required", "required_row", [row("o5", OCC, "s", ["a2"]), REQ], True)
case("row: an occurrence naming a node of the person is not required (a node is owed its record and binding)", "required_row", [row("o6", OCC, "s", ["n2"]), REQ], False)
case("row: a key record naming a key of the person's list is required", "required_row", [row("k8", REC, "s", ["a2"]), REQ], True)
case("row: a key record naming a node of the person is required", "required_row", [row("k9", REC, "s", ["n2"]), REQ], True)
case("row: an owner-binding naming no required key is not required", "required_row", [row("w2", OWN, "s", ["zz"]), REQ], False)
case("row: a key record naming a node of the person is required (K8)", "required_row", [row("k9", REC, "s", ["n2"]), REQ], True)
case("row: a row off the key plane is left to its audience", "required_row", [row("c1", CHAT, "s", ["n1"]), REQ], False)
case("row: the signer alone makes no row required", "required_row", [row("k3", REC, "a1", ["s"]), REQ], False)
case("row: identity:canonical_binding is off the key plane", "required_row", [row("i1", "identity:canonical_binding", "s", ["n1"]), REQ], False)
case("row: a family that only shares a prefix is off the key plane", "required_row", [row("i2", "key:other", "s", ["n1"]), REQ], False)
case("row: a key record with a version tail is the key plane", "required_row", [row("i3", "key:record:v1", "s", ["n1"]), REQ], True)

# ---- 2. moves_unasked (B15, B17)
case("mv: to a serve seat a key row placed for everyone moves", "moves_unasked", [row("k1", REC, "s", ["s"]), EVERY, SEAT, NOREQ, False], ["moves", "serve_seat"])
case("mv: to another node it moves where it names a required identity", "moves_unasked", [row("k1", REC, "s", ["n1"]), EVERY, PEER, REQ, False], ["moves", "required"])
case("mv: a key row that names none of them waits on a pull", "moves_unasked", [row("k2", REC, "s", ["s"]), EVERY, PEER, REQ, False], ["not_required"])
case("mv: a federation-scope row is not moved because of its tier", "moves_unasked", [row("k2", OCC, "s", ["s"]), EVERY, PEER, NOREQ, False], ["not_required"])
case("mv: a revocation moves to a peer that holds the key's record", "moves_unasked", [row("v1", REV, "s", ["rk"]), EVERY, PEER, HOLDS, False], ["moves", "revocation"])
case("mv: an occurrence revocation moves to a peer that holds a row the key signed", "moves_unasked", [row("v2", OCCREV, "s", ["sk"]), EVERY, PEER, HOLDS, False], ["moves", "revocation"])
case("mv: a revocation does not move unasked to a peer that holds nothing of the key", "moves_unasked", [row("v1", REV, "s", ["s"]), EVERY, PEER, NOREQ, False], ["not_required"])
case("mv: an occurrence revocation does not move unasked to a peer that holds nothing of the key", "moves_unasked", [row("v2", OCCREV, "s", ["s"]), EVERY, PEER, REQK, False], ["not_required"])
# K3, the default: what the peer holds, not stated (`None`), requires every revocation, as before; a stated set narrows
case("row: where what the peer holds is not known, every revocation is required", "required_row", [row("v1", REV, "s", ["s"]), NOREQU], True)
case("row: where what the peer holds is not known, an occurrence revocation is required", "required_row", [row("v2", OCCREV, "s", ["s"]), REQ], True)
case("row: where the peer is known to hold nothing, a revocation is not required", "required_row", [row("v1", REV, "s", ["s"]), NOREQ], False)
case("mv: where what the peer holds is not known, a revocation moves", "moves_unasked", [row("v1", REV, "s", ["s"]), EVERY, PEER, NOREQU, False], ["moves", "revocation"])
case("req: what the peer holds, stated as a set, is carried", "required_identities", ["n9", dict(S_NOOWNER, holds=["rk"])], {"people": [], "keys": [], "nodes": ["n9"], "holds": ["rk"]})
case("req: what the peer holds, stated as nothing, is a known empty set", "required_identities", ["n9", dict(S_NOOWNER, holds=[])], {"people": [], "keys": [], "nodes": ["n9"], "holds": []})
case("mv: a revocation asked for moves", "moves_unasked", [row("v1", REV, "s", ["s"]), EVERY, PEER, NOREQ, True], ["moves", "asked"])
case("mv: a row asked for moves", "moves_unasked", [row("k2", REC, "s", ["s"]), EVERY, PEER, REQ, True], ["moves", "asked"])
case("mv: a row placed for keys is the audience's", "moves_unasked", [row("k1", REC, "s", ["n1"]), ["keys", ["n1"]], PEER, REQ, False], ["by_audience", "audience"])
case("mv: a row off the key plane is the audience's", "moves_unasked", [row("c1", CHAT, "s", ["s"]), EVERY, PEER, NOREQ, False], ["by_audience", "off_plane"])
case("mv: a placement that waits on a row is a wait", "moves_unasked", [row("k1", REC, "s", ["s"]), ["wait", "h1"], PEER, NOREQ, False], ["wait", "h1"])
case("mv: a row that states no scope waits on a bundle", "moves_unasked", [row("o1", OCC, "s", ["s"]), ["wait_bundle"], PEER, NOREQ, False], ["wait_bundle"])
case("mv: a family the table does not place concludes nothing", "moves_unasked", [row("o2", OCC, "s", ["n1"]), ["undecided", "identity:x"], PEER, REQ, False], ["unplaced", "undecided"])
case("mv: a refused placement concludes nothing", "moves_unasked", [row("o3", OCC, "s", ["n1"]), ["refused", "placement_not_allowed"], SEAT, REQ, False], ["unplaced", "placement_not_allowed"])
case("mv: an owner-binding is the audience's, off the key plane", "moves_unasked", [row("w1", OWN, "s", ["a2"]), EVERY, PEER, REQ, False], ["by_audience", "off_plane"])
case("mv: identity:canonical_binding is the audience's, off the key plane", "moves_unasked", [row("i1", "identity:canonical_binding", "s", ["n1"]), EVERY, PEER, REQ, False], ["by_audience", "off_plane"])
case("mv: a serve seat is not narrowed for a revocation either", "moves_unasked", [row("v1", REV, "s", ["s"]), EVERY, SEAT, NOREQ, False], ["moves", "serve_seat"])

# ---- 3. signer_joins (B18)
case("join: the signer of a row that moved joins", "signer_joins", [row("k1", REC, "s", ["n1"]), REQ], ["s"])
case("join: a signer already required does not join again", "signer_joins", [row("k1", REC, "a1", ["n1"]), REQ], [])
# K5 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338): the signer's rows join; another party a row names does not
case("join: a row naming the person brings its signer and no party it names", "signer_joins", [row("c1", OCC, "s", ["pa", "x", "y"]), REQ], ["s"])
case("join: a row naming only a key brings no other party", "signer_joins", [row("k1", REC, "s", ["n1", "x"]), REQ], ["s"])
case("join: a party already required is not added, a party not required is not either", "signer_joins", [row("c1", OCC, "s", ["pa", "n2", "x"]), REQ], ["s"])
case("join: a signer that names itself is added once", "signer_joins", [row("c2", OCC, "s", ["pa", "s"]), REQ], ["s"])
case("join: a consent that names a contact brings the signer, not the contact", "signer_joins", [row("c3", OCC, "s", ["pa", "contact"]), REQ], ["s"])

# ---- closure: the required set grows as rows move, every arrival order
CL = [row("r1", OCC, "a", ["n1"]), row("r2", REC, "a", ["a"]), row("r3", REC, "b", ["a"]), row("r4", REC, "b", ["b"]),
      row("r5", REC, "c", ["c"])]
CL_PLACED = {r["id"]: EVERY for r in CL}
for k, order in enumerate(itertools.permutations(CL)):
    case("closure: arrival order %d (the chain r4 <- r3 <- r2 <- r1 and a row that never moves)" % k, "moved_closure",
         [list(order), CL_PLACED, PEER, {"people": [], "keys": ["n1"], "holds": []}, []],
         [["r1", "r2", "r3", "r4"], {"people": [], "keys": ["a", "b", "n1"], "nodes": [], "holds": ["a", "b", "n1"]}])
CL2 = [row("r1", REC, "s", ["s"]), row("r2", REC, "t", ["s"])]
for k, order in enumerate(itertools.permutations(CL2)):
    case("closure: a row asked for brings its signer, in order %d" % k, "moved_closure",
         [list(order), {r["id"]: EVERY for r in CL2}, PEER, {"people": [], "keys": ["n1"], "holds": []}, ["r1"]],
         [["r1", "r2"], {"people": [], "keys": ["n1", "s", "t"], "nodes": [], "holds": ["s", "t"]}])
# K3: a row that moved is a row the peer holds: a revocation of its signer (or of a key it names) then moves with it
# an unknown set stays unknown: a row that moved adds to a known set only
case("closure: what the peer holds, not known, stays not known", "moved_closure", [[row("r1", REC, "s", ["n1"])], {"r1": EVERY}, PEER, {"people": [], "keys": ["n1"], "holds": None}, []],
     [["r1"], {"people": [], "keys": ["n1", "s"], "nodes": [], "holds": None}])
CL3 = [row("r1", REC, "s", ["n1"]), row("v1", REV, "x", ["s"]), row("v2", REV, "x", ["zz"])]
for k, order in enumerate(itertools.permutations(CL3)):
    case("closure: a revocation of the signer of a row that moved moves after it, in order %d" % k, "moved_closure",
         [list(order), {r["id"]: EVERY for r in CL3}, PEER, {"people": [], "keys": ["n1"], "holds": []}, []],
         [["r1", "v1"], {"people": [], "keys": ["n1", "s", "x"], "nodes": [], "holds": ["n1", "s", "x"]}])

# ---- 4. first_frame (A59, B48)


def B(i, counts=True, prev=(), cites=()):
    return {"kind": "bundle", "id": i, "counts": counts, "prev": list(prev),
            "cites": [{"id": c, "shape": s} for c, s in cites]}


def R(i, fam, names=()):
    return {"kind": "row", "id": i, "family": fam, "names": list(names)}


FRAME = [B("bB", True, [], [("kr1", "record"), ("bd1", "binding"), ("oth", "other")]),
         B("bA", True, ["bB"], [("kr2", "record"), ("kr1", "record"), ("bd2", "binding")]),
         B("bC", False, ["bA"], [("kr3", "record")]),
         R("h9", HALT), R("h1", HALT, ["h9"]),
         R("a9", LIFE), R("a1", NOTIFY, ["a9"]),
         R("x1", CHAT)]
FRAME_WANT = {"items": [["bB", "bundle", 0], ["bA", "bundle", 0], ["h9", "halt", 0], ["h1", "halt", 0],
                        ["kr1", "record", 1], ["bd1", "binding", 1], ["kr2", "record", 1], ["bd2", "binding", 1],
                        ["a9", "accord", 1], ["a1", "accord", 1]],
              "left_out": [["bC", "uncounted"], ["oth", "cited_other"], ["x1", "not_accord"]]}
FRAME_SMALL = [FRAME[0], FRAME[1], FRAME[3], FRAME[4]]
SMALL_WANT = {"items": [["bB", "bundle", 0], ["bA", "bundle", 0], ["h9", "halt", 0], ["h1", "halt", 0],
                        ["kr1", "record", 1], ["bd1", "binding", 1], ["kr2", "record", 1], ["bd2", "binding", 1]],
              "left_out": [["oth", "cited_other"]]}
case("frame: rank 0 the counted bundles then the halts, rank 1 what the bundles cite then the accord's rows", "first_frame", [FRAME], FRAME_WANT)
for k, order in enumerate(itertools.permutations(FRAME_SMALL)):
    case("frame: the same answer in arrival order %d" % k, "first_frame", [list(order)], SMALL_WANT)
TIE = [B("b2"), B("b1"), R("a2", LIFE), R("a1", LIFE)]
for k, order in enumerate(itertools.permutations(TIE)):
    case("frame: independent items are ordered by id, order %d" % k, "first_frame", [list(order)],
         {"items": [["b1", "bundle", 0], ["b2", "bundle", 0], ["a1", "accord", 1], ["a2", "accord", 1]], "left_out": []})
case("frame: a bundle that does not count is left out with the rows only it cites", "first_frame",
     [[B("b1", False, [], [("kr1", "record")]), B("b2", True, [], [("kr2", "record")])]],
     {"items": [["b2", "bundle", 0], ["kr2", "record", 1]], "left_out": [["b1", "uncounted"]]})
case("frame: a row that a counted bundle and an uncounted one cite is handed once, for the counted", "first_frame",
     [[B("b1", False, [], [("kr1", "record")]), B("b2", True, [], [("kr1", "record")])]],
     {"items": [["b2", "bundle", 0], ["kr1", "record", 1]], "left_out": [["b1", "uncounted"]]})
case("frame: a row cited twice is handed once, at its first", "first_frame",
     [[B("b1", True, [], [("kr1", "record")]), B("b2", True, ["b1"], [("kr1", "record"), ("kr2", "record")])]],
     {"items": [["b1", "bundle", 0], ["b2", "bundle", 0], ["kr1", "record", 1], ["kr2", "record", 1]], "left_out": []})
case("frame: nothing held is nothing handed", "first_frame", [[]], {"items": [], "left_out": []})
case("frame: a halt is rank 0 before any record", "first_frame",
     [[B("b1", True, [], [("kr1", "record")]), R("h1", HALT)]],
     {"items": [["b1", "bundle", 0], ["h1", "halt", 0], ["kr1", "record", 1]], "left_out": []})

# ---- 5. lists_missing (B47)


def P(person, claim, owed, named, held, key_wait=()):
    return {"person": person, "claim": claim, "owed": list(owed), "named": list(named), "held": list(held), "key_wait": list(key_wait)}


case("lists: a person with a claim and a row named but not held is asked for", "lists_missing",
     [[P("pa", True, ["o1"], ["o1", "o2"], ["o1"])]], [{"person": "pa", "lacks": ["o2"], "waiting": []}])
case("lists: a held row that waits on a key is nothing to ask", "lists_missing",
     [[P("pa", True, ["o1"], ["o1"], ["o1"], ["o1"])]], [{"person": "pa", "lacks": [], "waiting": ["o1"]}])
case("lists: a person that gave this node nothing is never a person here", "lists_missing",
     [[P("pe", False, ["o1"], ["o1", "o2"], ["o1"])]], [])
case("lists: a complete list is left out", "lists_missing", [[P("pa", True, ["o1"], ["o1"], ["o1"])]], [])
case("lists: persons in person order", "lists_missing",
     [[P("pb", True, [], ["o9"], []), P("pa", True, [], ["o2"], [])]],
     [{"person": "pa", "lacks": ["o2"], "waiting": []}, {"person": "pb", "lacks": ["o9"], "waiting": []}])
case("lists: only an owed row that waits is said to wait", "lists_missing",
     [[P("pa", True, ["o1"], ["o1"], ["o1", "o9"], ["o1", "o9"])]], [{"person": "pa", "lacks": [], "waiting": ["o1"]}])
case("lists: a wait and a lack of one person are both said", "lists_missing",
     [[P("pa", True, ["o1"], ["o1", "o3"], ["o1"], ["o1"])]], [{"person": "pa", "lacks": ["o3"], "waiting": ["o1"]}])

# ---- 6. wants_disclosure_set (B30)


def F(**k):
    f = {"blind": True, "holds_set": False, "withdrawal": "none", "tombstone": False, "placed": ["everyone"], "receives": True}
    f.update(k)
    return f


case("set: a row that commits to a blind digest, no set held, for this node, wants one", "wants_disclosure_set", [F()], ["wants"])
case("set: a row that commits to no blind digest wants none", "wants_disclosure_set", [F(blind=False)], ["not_blind"])
case("set: a node that holds the set wants none", "wants_disclosure_set", [F(holds_set=True)], ["has_set"])
case("set: a withdrawal in force ends the want", "wants_disclosure_set", [F(withdrawal="admitted")], ["withdrawn"])
case("set: a withdrawal that cannot be read yet waits", "wants_disclosure_set", [F(withdrawal=["wait", "d1"])], ["wait", "d1"])
case("set: a tombstone ends the want", "wants_disclosure_set", [F(tombstone=True)], ["tombstoned"])
# K7 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328)
case("set: a row of self wants a set where this node is granted the set's key", "wants_disclosure_set", [F(placed=["keys", "self"], receives=True, granted=True)], ["wants"])
case("set: a row of a family wants a set where this node is granted the set's key", "wants_disclosure_set", [F(placed=["keys", "family"], receives=True, granted=True)], ["wants"])
case("set: a row of self wants a set where the node is granted the key though its audience is read as not naming it", "wants_disclosure_set", [F(placed=["keys", "self"], receives=False, granted=True)], ["wants"])
case("set: a row of a family that this node is not granted the key of wants none", "wants_disclosure_set", [F(placed=["keys", "family"], receives=True, granted=False)], ["self_or_family"])
case("set: a notice against the row ends the want: no set is kept", "wants_disclosure_set", [F(notice=True)], ["noticed"])
case("set: a withdrawal outranks a notice", "wants_disclosure_set", [F(notice=True, withdrawal="admitted")], ["withdrawn"])
case("set: a set of 16,384 bytes is wanted with its row", "wants_disclosure_set", [F(set_bytes=16384)], ["wants"])
case("set: a set of 16,385 bytes is custody's", "wants_disclosure_set", [F(set_bytes=16385)], ["custody"])
case("set: a set of no stated size is wanted as before", "wants_disclosure_set", [F(set_bytes=None)], ["wants"])
case("set: a reader wants the set of every row it holds, asked or not (no fact of a request is read)", "wants_disclosure_set", [F(placed=["keys", "room"], receives=True)], ["wants"])
case("set: a large set of a holder that is not a reader is sent none", "wants_disclosure_set", [F(placed=["keys", "room"], receives=False, set_bytes=99999)], ["not_audience"])
case("set: a row of self is not asked for where this node is not granted the key", "wants_disclosure_set", [F(placed=["keys", "self"], receives=True)], ["self_or_family"])
case("set: a row of a family is not asked for", "wants_disclosure_set", [F(placed=["keys", "family"], receives=True)], ["self_or_family"])
case("set: a holder that is not a reader is sent none", "wants_disclosure_set", [F(placed=["keys", "room"], receives=False)], ["not_audience"])
case("set: a row of a room this node is in wants one", "wants_disclosure_set", [F(placed=["keys", "room"], receives=True)], ["wants"])
case("set: a placement that waits on a row waits", "wants_disclosure_set", [F(placed=["wait", "h1"])], ["wait", "h1"])
case("set: a row that states no scope waits on a bundle", "wants_disclosure_set", [F(placed=["wait_bundle"])], ["wait_bundle"])
case("set: a row with no placement concludes nothing", "wants_disclosure_set", [F(placed=["unplaced", "undecided"])], ["unplaced", "undecided"])
case("set: a withdrawal outranks a tombstone wait", "wants_disclosure_set", [F(withdrawal="admitted", tombstone=True)], ["withdrawn"])

FN = {
    "required_identities": lambda a: KP.required_identities(*a),
    "required_row": lambda a: KP.required_row(*a),
    "moves_unasked": lambda a: KP.moves_unasked(*a),
    "signer_joins": lambda a: KP.signer_joins(*a),
    "moved_closure": lambda a: KP.moved_closure(*a),
    "first_frame": lambda a: KP.first_frame(*a),
    "lists_missing": lambda a: KP.lists_missing(*a),
    "wants_disclosure_set": lambda a: KP.wants_disclosure_set(*a),
}


def _enc(v):
    if isinstance(v, (tuple, list)):
        return [_enc(x) for x in v]
    if isinstance(v, (set, frozenset)):
        return sorted((_enc(x) for x in v), key=repr)
    if isinstance(v, dict):
        return {str(k): _enc(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}
    return v


def problems():
    bad = []
    for n, fn, args, want in CASES:
        got = _enc(FN[fn](args))
        if got != _enc(want):
            bad.append("%s: model %r, want %r" % (n, got, want))
    return bad


def fixture():
    KP.MUT.clear()
    return {"source": "models/causal_kernel/check_key_plane.py",
            "cases": [{"name": n, "fn": fn, "args": _enc(a), "want": _enc(w)} for n, fn, a, w in CASES]}


PLANTS = [
    "plane_key_only", "plane_prefixes", "rr_binding_unread", "rr_record_unread", "rr_binding_of_keys", "rr_occurrence_of_nodes", "req_sets_merged",
    "req_no_self", "req_no_owner", "req_no_person", "req_no_person_keys", "req_no_person_nodes", "req_owner_person_unread",
    "rr_off_plane", "rr_revocation_all", "rr_revocation_holds_unread", "rr_signer_counts", "rr_people_only",
    "mv_off_plane_narrowed", "mv_keys_as_everyone", "mv_wait_as_no", "mv_bundle_as_everyone", "mv_undecided_as_everyone",
    "mv_seat_narrowed", "mv_revocation_everyone", "mv_asked_ignored", "mv_everyone_moves",
    "join_no_signer", "join_named_people", "join_known_again",
    "closure_once", "closure_holds_unread", "closure_unknown_known", "rr_unknown_narrows",
    "fr_arrival_order", "fr_uncounted_in", "fr_cites_of_uncounted", "fr_halt_rank1", "fr_records_rank0", "fr_bindings_first",
    "fr_cited_twice", "fr_other_cited_in", "fr_any_family", "fr_no_tie_by_id", "fr_halt_by_id",
    "lm_no_claim_gate", "lm_waiting_asked", "lm_held_asked", "lm_complete_listed", "lm_unordered", "lm_owed_unread", "lm_wait_any",
    "ds_blind_unread", "ds_has_unread", "ds_withdrawn_unread", "ds_withdrawal_wait_as_none", "ds_tombstone_unread",
    "ds_self_family_wanted", "ds_notice_unread", "ds_granted_unread", "ds_size_unread", "ds_audience_unread", "ds_placement_wait_as_no",
]


def main():
    KP.MUT.clear()
    bad = problems()
    n = len(CASES)
    caught = 0
    for p in PLANTS:
        KP.MUT.clear()
        KP.MUT.add(p)
        try:
            h = problems()
        finally:
            KP.MUT.clear()
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:100]) if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % p)
    for b in bad:
        print(b)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok", n, caught, len(PLANTS)) if not bad else
          "RESULT: %d problems: %d cases, %d of %d planted breaks caught" % (len(bad), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
