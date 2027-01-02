#!/usr/bin/env python3
"""
check_link.py: link.py, one function for each question of DIRECT_LINK.md, and the planted breaks of it.

  1. CASES: each with the answer the text gives (the sentence is in DIRECT_LINK.md; `why` names the rule);
  2. ORDERS: the rows of every admission-set case given in every order of arrival (the answer never changes);
     a reading that waits and then arrives never turns a final no into a yes;
  3. PLANTS: each planted break (a MUT of link.py), which must change at least one case.

    python3 -I check_link.py      exit 1 on any difference; the last line is ok: N cases, K of K planted breaks caught
`fixture()` is the table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/link.json).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import link as L  # noqa: E402

H, A, W = ["holds"], ["absent"], lambda i: ["waits", i]
ST, EN, WT = ["stands"], lambda i: ["ended", i], lambda i: ["waits", i]
CN, CL, CE = ["none"], ["live"], ["ended"]


def show(yes="none", same=A, seat=A, contact=CN, refusal=ST, shared=False):
    return {"yes": yes, "same_person": same, "seat": seat, "contact": contact, "refusal": refusal, "shared_room": shared}


def ans(same_key=False, node=["ok", False], owns=["ok", [False, False]], held=["ok", None]):
    return {"same_key": same_key, "key_is_node": node, "owns": owns, "held_owner": held}


def rec(of="N", signer="N"):
    return {"of": of, "signer": signer}


def route(signer="N", subject="N", transit=True):
    return {"signer": signer, "subject": subject, "transit": transit}


def dial(hello=True, record=None, rt=None, node="N"):
    return {"code_node": node, "hello_matches": hello, "record": record, "route": rt}


def voice(binding=True, subject="N", author="U", signer="U"):
    return {"binding": binding, "subject": subject, "author": author, "signer": signer}


def own(record=None, bindings=None):
    return {"identity": "U", "node": "N", "record": record, "bindings": bindings}


def row(names=(), signers=()):
    return {"names": list(names), "signers": list(signers)}


def aset(route="R", rows=None, records=None, held=()):
    return {"route": route, "rows": rows or {}, "records": records or {}, "held": list(held)}


# the standard world of a route: R (signed by node key N) names H (the roster head), which names G; records: rN (of N, self-signed), rU (of U, self-signed)
STD = {"R": row(["H"], ["N"]), "H": row(["G"], ["U"]), "G": row([], ["U"]), "rN": row([], ["N"]), "rU": row([], ["U"])}
RECS = {"N": ["rN"], "U": ["rU"]}

CASES = [
    # ---- question 1 ----
    ("show", "a person's yes to a person shows the address", show("person"), ["yes", "person"], "D3"),
    ("show", "no yes given: no", show("none"), ["no", "no_yes"], "D3"),
    ("show", "the acceptance row held is a yes: the host states it, the kernel reads no row", show("person"), ["yes", "person"], "D2a"),
    ("show", "no yes held and none from another device of the same person: no address, the link stays on its forwarder", show("none"), ["no", "no_yes"], "D2a"),
    ("show", "a yes that only the other person's node states is none: the host states none, and no address is shown", show("none", same=A), ["no", "no_yes"], "D2a"),
    ("show", "a node of the node's own person needs no yes", show("none", same=H), ["yes", "own_person"], "D3"),
    ("show", "a shared room alone is no yes", show("none", shared=True), ["no", "no_yes"], "D4"),
    ("show", "a yes for a room, the peer's seat standing", show("room", seat=H), ["yes", "room"], "D5"),
    ("show", "a yes for a room ends with the seat", show("room", seat=A), ["no", "room_ended"], "D5"),
    ("show", "a yes for a room survives the seat where the two are contacts", show("room", seat=A, contact=CL), ["yes", "contact"], "D5"),
    ("show", "an ended contact keeps nothing", show("room", seat=A, contact=CE), ["no", "room_ended"], "D5"),
    ("show", "a seat not yet read is a wait", show("room", seat=W("s1")), ["waits", ["s1"]], "D7"),
    ("show", "a contact not yet read is a wait", show("room", seat=A, contact=WT("c1")), ["waits", ["c1"]], "D7"),
    ("show", "a seat and a contact that wait name both", show("room", seat=W("s1"), contact=WT("c1")), ["waits", ["c1", "s1"]], "D7"),
    ("show", "a contact holding wins over a seat that waits", show("room", seat=W("s1"), contact=CL), ["yes", "contact"], "D7"),
    ("show", "the owner of the peer not yet read waits, and a person's yes wins", show("person", same=W("o1")), ["yes", "person"], "D7"),
    ("show", "the node's own person not yet read, no yes: a wait", show("none", same=W("o1")), ["waits", ["o1"]], "D7"),
    ("show", "a refusal that stands ends a person's yes", show("person", refusal=EN("x1")), ["no", "refused", "x1"], "D6"),
    ("show", "a refusal ends the own person's node too (as built)", show("none", same=H, refusal=EN("x1")), ["no", "refused", "x1"], "D6"),
    ("show", "a refusal that waits is a wait, never a yes", show("person", refusal=WT("x2")), ["waits", ["x2"]], "D6"),
    ("show", "a refusal lifted gives the yes back", show("person", refusal=ST), ["yes", "person"], "D6"),
    ("show", "a refusal ends a room yes", show("room", seat=H, refusal=EN("x1")), ["no", "refused", "x1"], "D6"),
    ("direct", "both ends yes: direct", [["yes", "person"], ["yes", "person"]], ["direct"], "D8"),
    ("direct", "the peer says no: the forwarder", [["yes", "person"], ["no", "no_yes"]], ["forwarder", "theirs"], "D8"),
    ("direct", "this end knows of no yes though the peer's node says yes: the forwarder", [["no", "no_yes"], ["yes", "person"]], ["forwarder", "mine"], "D2a"),
    ("direct", "this end says no: the forwarder", [["no", "no_yes"], ["yes", "person"]], ["forwarder", "mine"], "D8"),
    ("direct", "the peer end not stated: a wait", [["yes", "person"], None], ["waits", []], "D8"),
    ("direct", "a wait of the peer end", [["yes", "person"], ["waits", ["p1"]]], ["waits", ["p1"]], "D8"),
    ("direct", "a no beats a wait", [["waits", ["a1"]], ["no", "no_yes"]], ["forwarder", "theirs"], "D8"),
    ("direct", "waits of both ends name both", [["waits", ["a1"]], ["waits", ["p1"]]], ["waits", ["a1", "p1"]], "D8"),
    # ---- question 2 ----
    ("answers", "the same key", ans(same_key=True), ["yes", "same_key"], "D9"),
    ("answers", "a node the key's person owns", ans(owns=["ok", [True, True]]), ["yes", "owned"], "D10"),
    ("answers", "a node held as another person's", ans(owns=["ok", [False, True]], held=["ok", ["other", "P2"]]), ["no", "held_as_another", "P2"], "D11"),
    ("answers", "a node held as the same person's, none of its known", ans(owns=["ok", [False, False]], held=["ok", ["same"]]), ["cannot_say"], "D13"),
    ("answers", "a node key is answered for by that node alone", ans(node=["ok", True], owns=["ok", [True, True]]), ["no", "node_key"], "D12"),
    ("answers", "no record of the key held: cannot say", ans(node=["ok", None]), ["cannot_say"], "D13"),
    ("answers", "a row missing in the record read: a wait", ans(node=["waits", ["k1"]]), ["waits", ["k1"]], "D13"),
    ("answers", "a row missing in the owned read: a wait", ans(owns=["waits", ["o1"]]), ["waits", ["o1"]], "D13"),
    ("answers", "a row missing in the holder read: a wait", ans(held=["waits", ["b1"]]), ["waits", ["b1"]], "D13"),
    ("answers", "other nodes of the person known, this one none of theirs: no", ans(owns=["ok", [False, True]]), ["no", "not_among_known"], "D13"),
    ("answers", "unknown: nothing held says", ans(), ["cannot_say"], "D13"),
    # ---- question 3 ----
    ("room", "a record with a room", [["r1"]][0], ["room", "r1"], "D14"),
    ("room", "a record with no room: not a room key", [None], ["absent"], "D14"),
    ("room", "no record held: a wait for it", [], ["not_held"], "D14"),
    ("room", "two rooms: a room key in a second room", ["r1", "r2"], ["two_rooms"], "D14"),
    ("room", "a record with a room and one with none: the narrower", ["r1", None], ["room", "r1"], "D14"),
    # ---- question 4 ----
    ("dial", "a node's own key record and route row", dial(True, rec(), route()), ["proceeds", "N"], "D16,D19"),
    ("dial", "the hello is not the code's node", dial(False, rec(), route()), ["refused", "code_node_key_mismatch"], "D17"),
    ("dial", "a key record of another key", dial(True, rec(of="M"), route()), ["refused", "code_node_key_mismatch"], "D17"),
    ("dial", "a key record signed by another key", dial(True, rec(signer="M"), route()), ["refused", "code_node_key_mismatch"], "D17"),
    ("dial", "a route row signed by another key", dial(True, rec(), route(signer="M")), ["refused", "code_route_signer_mismatch"], "D17"),
    ("dial", "a route row about another key", dial(True, rec(), route(subject="M")), ["refused", "code_route_signer_mismatch"], "D17"),
    ("dial", "a route row with no transit key", dial(True, rec(), route(transit=False)), ["refused", "code_route_carries_no_transit_key"], "D17"),
    ("dial", "the record's token comes first", dial(True, rec(of="M"), route(signer="M", transit=False)), ["refused", "code_node_key_mismatch"], "D17"),
    ("dial", "the route's mismatch before its missing transit key", dial(True, rec(), route(signer="M", transit=False)), ["refused", "code_route_signer_mismatch"], "D17"),
    ("dial", "the key record not yet held: a wait", dial(True, None, route()), ["waits", ["key_record"]], "D18"),
    ("dial", "the route row not yet held: a wait", dial(True, rec(), None), ["waits", ["route"]], "D18"),
    ("dial", "nothing held yet: a wait for both", dial(True, None, None), ["waits", ["key_record", "route"]], "D18"),
    ("dial", "a wrong row held is refused though the other waits", dial(True, rec(of="M"), None), ["refused", "code_node_key_mismatch"], "D17"),
    ("dial", "a wrong route is refused though the record waits", dial(True, None, route(signer="M")), ["refused", "code_route_signer_mismatch"], "D17"),
    ("owner_step", "a user code has an owner step", "user", True, "D20"),
    ("owner_step", "a node code has none", "node", False, "D20"),
    ("owner", "the owner's record and binding of the node", own(rec("U", "U"), [voice()]), ["admitted"], "D20"),
    ("owner", "the owner's record and a voice by the node too", own(rec("U", "U"), [voice(), voice(signer="N")]), ["admitted"], "D20"),
    ("owner", "a key record of another identity", own(rec("V", "V"), [voice()]), ["refused", "code_owner_mismatch"], "D20"),
    ("owner", "a key record of another identity, signed by the code's identity", own(rec("V", "U"), [voice()]), ["refused", "code_owner_mismatch"], "D20"),
    ("owner", "a key record signed by another key", own(rec("U", "V"), [voice()]), ["refused", "code_owner_mismatch"], "D20"),
    ("owner", "a voice that is no owner binding", own(rec("U", "U"), [voice(binding=False)]), ["refused", "code_owner_binding_not_for_node"], "D20"),
    ("owner", "a binding of another node", own(rec("U", "U"), [voice(subject="M")]), ["refused", "code_owner_binding_not_for_node"], "D20"),
    ("owner", "a binding by another author", own(rec("U", "U"), [voice(author="V")]), ["refused", "code_owner_binding_not_for_node"], "D20"),
    ("owner", "a voice signed by a third key", own(rec("U", "U"), [voice(), voice(signer="V")]), ["refused", "code_owner_binding_not_for_node"], "D20"),
    ("owner", "no voice by the identity", own(rec("U", "U"), [voice(signer="N")]), ["refused", "code_owner_binding_not_for_node"], "D20"),
    ("owner", "a binding list that arrived empty", own(rec("U", "U"), []), ["refused", "code_owner_binding_not_for_node"], "D20"),
    ("owner", "the bindings not yet held: a wait", own(rec("U", "U"), None), ["waits", ["owner_binding"]], "D20"),
    ("owner", "the record not yet held: a wait", own(None, [voice()]), ["waits", ["owner_record"]], "D20"),
    ("owner", "a wrong record is refused though the bindings wait", own(rec("V", "V"), None), ["refused", "code_owner_mismatch"], "D20"),
    # ---- question 5 ----
    ("set", "the route row, what it names and every signer's record, the route last",
     aset("R", STD, RECS), ["set", ["rN", "rU", "G", "H", "R"], []], "D22,D23"),
    ("set", "what the receiver holds is dropped and not followed",
     aset("R", STD, RECS, held=["H", "rU"]), ["set", ["rN", "R"], [] ], "D24"),
    ("set", "a row not held is a lack",
     aset("R", {k: v for k, v in STD.items() if k != "G"}, RECS), ["set", ["rN", "rU", "H", "R"], [["row", "G"]]], "D25"),
    ("set", "a key with no record held is a lack of its record",
     aset("R", STD, {"N": ["rN"]}), ["set", ["G", "H", "rN", "R"], [["record", "U"]]], "D25"),
    ("set", "a record signed by another key brings that key's record",
     aset("R", {"R": row([], ["N"]), "rN": row([], ["D"]), "rD": row([], ["D"])}, {"N": ["rN"], "D": ["rD"]}), ["set", ["rD", "rN", "R"], []], "D22"),
    ("set", "two records of one key (a rotation) are both gathered",
     aset("R", {"R": row([], ["N"]), "rN": row([], ["N"]), "rN2": row(["rN"], ["N"])}, {"N": ["rN", "rN2"]}), ["set", ["rN", "rN2", "R"], []], "D22"),
    ("set", "rows that name one another: cyclic",
     aset("R", {"R": row(["A"], []), "A": row(["B"], []), "B": row(["A"], [])}, {}), ["cyclic", "A"], "D23"),
    ("set", "a row that names the route row cannot be ordered before it",
     aset("R", {"R": row(["A"], []), "A": row(["R"], [])}, {}), ["cyclic", "A"], "D23"),
    ("set", "the route row alone", aset("R", {"R": row([], [])}, {}), ["set", ["R"], []], "D23"),
    ("set", "the route row not held", aset("R", {}, {}), ["set", [], [["row", "R"]]], "D25"),
    ("set", "the route row held by the receiver", aset("R", STD, RECS, held=["R"]), ["set", [], []], "D24"),
]


def run(fn, inp):
    if fn == "show":
        return L.may_show_address(inp)
    if fn == "direct":
        return L.may_go_direct(*inp)
    if fn == "answers":
        return L.answers_for(inp)
    if fn == "room":
        return L.room_of_key(inp)
    if fn == "dial":
        return L.dial_before_seal(inp)
    if fn == "owner_step":
        return L.owner_step(inp)
    if fn == "owner":
        return L.owner_rows(inp)
    if fn == "set":
        return L.admission_set(inp)
    raise KeyError(fn)


def reorder(inp, rows_perm):
    d = dict(inp)
    d["rows"] = {k: inp["rows"][k] for k in rows_perm}
    return d


def diffs():
    bad = []
    for fn, name, inp, want, why in CASES:
        got = run(fn, inp)
        if got != want:
            bad.append((fn, name, got, want))
        if fn == "set" and len(inp["rows"]) <= 5:
            for perm in itertools.permutations(inp["rows"]):
                if run(fn, reorder(inp, perm)) != want:
                    bad.append((fn, name + " (order %s)" % ",".join(perm), run(fn, reorder(inp, perm)), want))
                    break
    return bad


PLANTS = """refusal_last refusal_wait_unread room_shared_counts room_yes_outlives_seat contact_unread wait_is_no wait_blocks_yes none_yes_counts
same_person_unread ended_contact_keeps one_end_enough peer_unstated_yes same_key_unread no_record_is_no node_key_unread owned_unread
held_as_another_unread waits_is_cannot_say known_nodes_unread node_key_is_cannot_say hello_unread record_of_unread record_signer_unread
route_signer_unread route_subject_unread transit_unread wait_refuses route_before_record keyed_any owner_step_always owner_record_of_unread
owner_record_signer_unread voice_kind_unread voice_subject_unread voice_author_unread voice_signer_unread no_identity_voice_ok empty_bindings_admitted
records_unread names_unread held_followed ties_by_arrival lack_dropped self_record_cycle""".split()


def fixture():
    return {"cases": [{"fn": fn, "name": name, "in": inp, "want": want, "why": why} for fn, name, inp, want, why in CASES]}


def main():
    bad = diffs()
    for b in bad:
        print("DIFF", b)
    if bad:
        print("FAIL: %d differences" % len(bad))
        return 1
    caught = 0
    for m in PLANTS:
        L.MUT.clear()
        L.MUT.add(m)
        if diffs():
            caught += 1
        else:
            print("NOT CAUGHT:", m)
        L.MUT.clear()
    print("ok: %d cases, %d of %d planted breaks caught" % (len(CASES), caught, len(PLANTS)))
    return 0 if caught == len(PLANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
