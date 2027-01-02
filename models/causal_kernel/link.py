#!/usr/bin/env python3
"""
link.py: a direct link, and showing a node's address; whether a node answers for an identity key; which room a room key is in; a dialled node; the rows
a stranger needs to admit a node's route row. One function for each question of DIRECT_LINK.md; the crate's twin is `src/link.rs`.

Every input is JSON: a reading of the host is `["holds"]`, `["absent"]` or `["waits", id]`; a refusal (refused_peer's `Yes`) is `["stands"]`,
`["ended", id]` or `["waits", id]`; a contact (contact_end's `Contact`) is `["none"]`, `["live"]`, `["ended"]` or `["waits", id]`.
MUT is the set of planted breaks (named in DIRECT_LINK.md and check_link.py); each must change a case.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402

MUT = set()

NODE_KEY_MISMATCH = "code_node_key_mismatch"
ROUTE_SIGNER_MISMATCH = "code_route_signer_mismatch"
NO_TRANSIT = "code_route_carries_no_transit_key"
OWNER_MISMATCH = "code_owner_mismatch"
OWNER_BINDING_NOT_FOR_NODE = "code_owner_binding_not_for_node"


# ---- question 1: may this end show the address; may the link go direct (A30, F06) ---------------------------------------------------
def may_show_address(f):
    """D1-D9. `f`: yes ("none" | "person" | "room": the yes the node's person gave, a fact on its devices), same_person (a reading), seat (a reading:
    the peer's seat in the room a room yes was given for stands), contact (a Contact), refusal (refused_peer's Yes).
    MUTATIONS refusal_last: a ground is read before the refusal; refusal_wait_unread: a refusal that waits is read as standing; room_shared_counts:
    (a shared room, `f["shared_room"]`) is a yes; room_yes_outlives_seat: a room yes holds with the seat ended; contact_unread: a contact does not
    keep a room yes; wait_is_no: a wait is read as a no; wait_blocks_yes: a ground that waits hides another's yes; none_yes_counts: no yes given
    is read as a person's; same_person_unread: the node's own person's node needs a yes; ended_contact_keeps: an ended contact keeps a room yes;
    refusal_rows_lost: a refusal's answer names no row."""
    lacks = []
    ref = f["refusal"]
    if "refusal_last" not in MUT:
        if ref[0] == "ended":
            return ["no", "refused", ref[1]]
        if ref[0] == "waits" and "refusal_wait_unread" not in MUT:
            return ["waits", [ref[1]]]
    grounds = []
    sp = f["same_person"]
    if "same_person_unread" not in MUT:
        if sp[0] == "holds":
            grounds.append("own_person")
        elif sp[0] == "waits":
            lacks.append(sp[1])
    y = f["yes"]
    if y == "none" and "none_yes_counts" in MUT:
        y = "person"
    if y == "person":
        grounds.append("person")
    elif y == "room":
        seat, ct = f["seat"], f["contact"]
        contact_live = ct[0] == "live" or (ct[0] == "ended" and "ended_contact_keeps" in MUT)
        if "contact_unread" in MUT:
            contact_live = False
        if seat[0] == "holds" or "room_yes_outlives_seat" in MUT:
            grounds.append("room")
        elif contact_live:
            grounds.append("contact")
        else:
            if seat[0] == "waits":
                lacks.append(seat[1])
            if ct[0] == "waits" and "contact_unread" not in MUT:
                lacks.append(ct[1])
    if "room_shared_counts" in MUT and f.get("shared_room"):
        grounds.append("room")
    if "refusal_last" in MUT:
        if ref[0] == "ended":
            return ["no", "refused", ref[1]] if not grounds else ["yes", grounds[0]]
    if grounds and not ("wait_blocks_yes" in MUT and lacks):
        return ["yes", grounds[0]]
    if lacks:
        if "wait_is_no" in MUT:
            return ["no", "no_yes"]
        return ["waits", sorted(set(lacks))]
    return ["no", "room_ended" if f["yes"] == "room" else "no_yes"]


def may_go_direct(mine, theirs):
    """D8. `mine`: this end's answer (may_show_address); `theirs`: the peer end's answer as the host states it, or None (not stated).
    A no of either end keeps the link on its forwarder (this end named first); else a wait; else direct only where both say yes.
    MUTATIONS one_end_enough: this end alone decides; peer_unstated_yes: an unstated peer end is a yes."""
    if "one_end_enough" in MUT:
        return ["direct"] if mine[0] == "yes" else (["forwarder", "mine"] if mine[0] == "no" else ["waits", mine[1]])
    if mine[0] == "no":
        return ["forwarder", "mine"]
    if theirs is not None and theirs[0] == "no":
        return ["forwarder", "theirs"]
    lacks = []
    if mine[0] == "waits":
        lacks += mine[1]
    if theirs is None:
        if "peer_unstated_yes" in MUT:
            return ["direct"] if mine[0] == "yes" else ["waits", sorted(set(lacks))]
        return ["waits", sorted(set(lacks))]
    if theirs[0] == "waits":
        lacks += theirs[1]
    if mine[0] == "yes" and theirs[0] == "yes":
        return ["direct"]
    return ["waits", sorted(set(lacks))]


# ---- question 2: does this node answer for this identity key (A24) -----------------------------------------------------------------
def answers_for(f):
    """D9-D13. `f`: same_key (bool), key_is_node (read: ["ok", null|bool] or ["waits", [ids]]; null: no self-signed record of the key held),
    owns (read of [node is among the nodes of the key's person, the person's nodes are known]), held_owner (read of null | ["same"] | ["other", key]).
    MUTATIONS same_key_unread; no_record_is_no: no record is a no; node_key_unread: a node key is answered for by its person's nodes;
    owned_unread; held_as_another_unread; waits_is_cannot_say: a read that waits is `cannot_say`; known_nodes_unread: no known node of the person
    is a no as well; node_key_is_cannot_say."""
    if f["same_key"] and "same_key_unread" not in MUT:
        return ["yes", "same_key"]

    def wait(r):
        return ["cannot_say"] if "waits_is_cannot_say" in MUT else ["waits", sorted(r[1])]

    r = f["key_is_node"]
    if r[0] == "waits":
        return wait(r)
    if r[1] is None:
        return ["no", "not_among_known"] if "no_record_is_no" in MUT else ["cannot_say"]
    if r[1] is True and "node_key_unread" not in MUT:
        return ["cannot_say"] if "node_key_is_cannot_say" in MUT else ["no", "node_key"]
    r = f["owns"]
    if r[0] == "waits":
        return wait(r)
    owns, known = r[1]
    if owns and "owned_unread" not in MUT:
        return ["yes", "owned"]
    r = f["held_owner"]
    if r[0] == "waits":
        return wait(r)
    if r[1] is not None and r[1][0] == "other" and "held_as_another_unread" not in MUT:
        return ["no", "held_as_another", r[1][1]]
    if known or "known_nodes_unread" in MUT:
        return ["no", "not_among_known"]
    return ["cannot_say"]


# ---- question 3: which room a room key is in (A25) ---------------------------------------------------------------------------------
def room_of_key(rooms):
    """D14: audience.key_room_of_records, the one reading. `rooms`: the `room` of each held record of the key (null for a record with none)."""
    return list(AU.key_room_of_records(rooms))


# ---- question 4: a dialled node (A60, B40, B41) ------------------------------------------------------------------------------------
def dial_before_seal(f):
    """D15-D19. `f`: code_node, hello_matches (the fact: the plain hello's bytes are the code's node's), record (null | {of, signer}), route
    (null | {signer, subject, transit}). refused, waits (naming the row wanted) or proceeds (keyed to the code's node).
    MUTATIONS hello_unread; record_of_unread; record_signer_unread; route_signer_unread; route_subject_unread; transit_unread;
    wait_refuses: a row not yet held is refused; route_before_record: the route is checked first; keyed_any: the link is keyed to no one node."""
    n = f["code_node"]
    rec, rt = f["record"], f["route"]

    def record_bad():
        return rec is not None and ((rec["of"] != n and "record_of_unread" not in MUT) or (rec["signer"] != n and "record_signer_unread" not in MUT))

    def route_bad():
        return rt is not None and ((rt["signer"] != n and "route_signer_unread" not in MUT) or (rt["subject"] != n and "route_subject_unread" not in MUT))

    if not f["hello_matches"] and "hello_unread" not in MUT:
        return ["refused", NODE_KEY_MISMATCH]
    checks = [(record_bad, NODE_KEY_MISMATCH), (route_bad, ROUTE_SIGNER_MISMATCH),
              (lambda: rt is not None and not rt["transit"] and "transit_unread" not in MUT, NO_TRANSIT)]
    if "route_before_record" in MUT:
        checks = [checks[1], checks[2], checks[0]]
    for bad, token in checks:
        if bad():
            return ["refused", token]
    need = [w for w, row in (("key_record", rec), ("route", rt)) if row is None]
    if need:
        if "wait_refuses" in MUT:
            return ["refused", NODE_KEY_MISMATCH if "key_record" in need else ROUTE_SIGNER_MISMATCH]
        return ["waits", need]
    return ["proceeds", "any" if "keyed_any" in MUT else n]


def owner_step(kind):
    """D20: a `user` code has an owner step after the seal; a `node` code has none. MUTATION owner_step_always."""
    return kind == "user" or "owner_step_always" in MUT


def owner_rows(f):
    """D20. `f`: identity (the code's), node (the code's), record (null | {of, signer}: the owner's key record), bindings (null | [{binding, subject,
    author, signer}]: each voice of the owner binding). MUTATIONS owner_record_of_unread; owner_record_signer_unread; voice_kind_unread;
    voice_subject_unread; voice_author_unread; voice_signer_unread (a voice signed by a third key passes); no_identity_voice_ok: no voice by the
    identity passes; empty_bindings_admitted; wait_refuses."""
    i, n = f["identity"], f["node"]
    rec, bs = f["record"], f["bindings"]
    if rec is not None and ((rec["of"] != i and "owner_record_of_unread" not in MUT) or (rec["signer"] != i and "owner_record_signer_unread" not in MUT)):
        return ["refused", OWNER_MISMATCH]
    if bs is not None:
        for b in bs:
            ok = ((b["binding"] or "voice_kind_unread" in MUT) and (b["subject"] == n or "voice_subject_unread" in MUT)
                  and (b["author"] == i or "voice_author_unread" in MUT) and (b["signer"] in (i, n) or "voice_signer_unread" in MUT))
            if not ok:
                return ["refused", OWNER_BINDING_NOT_FOR_NODE]
        if not any(b["signer"] == i for b in bs) and "no_identity_voice_ok" not in MUT:
            if bs or "empty_bindings_admitted" not in MUT:
                return ["refused", OWNER_BINDING_NOT_FOR_NODE]
    need = [w for w, row in (("owner_record", rec), ("owner_binding", bs)) if row is None]
    if need:
        if "wait_refuses" in MUT:
            return ["refused", OWNER_MISMATCH]
        return ["waits", need]
    return ["admitted"]


# ---- question 5: the rows a stranger needs to admit a node's route row (F38) -----------------------------------------------------
def admission_set(f):
    """D22-D26. `f`: route (id), rows ({id: {names, signers}}: the rows held), records ({key: [ids of the key's records]}), held ([ids]: the receiver
    holds them). ["set", order, lacks] (lacks: ["row", id] or ["record", key], sorted) or ["cyclic", id].
    MUTATIONS records_unread: the signers' records are not gathered; names_unread; held_followed: what the receiver holds is followed and kept;
    route_first: the route goes first; ties_by_arrival: free rows go in the order given;
    lack_dropped: a row or record not held is not named; self_record_cycle: a record depends on itself."""
    rows, recs, held = f["rows"], f["records"], set(f["held"])
    route = f["route"]
    gathered, lacks, seen, stack = {}, set(), set(), [route]
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        if x in held and "held_followed" not in MUT:
            continue
        if x not in rows:
            if x not in held:
                lacks.add(("row", x))
            continue
        r = rows[x]
        deps = [] if "names_unread" in MUT else list(r["names"])
        if "records_unread" not in MUT:
            for k in r["signers"]:
                if x in recs.get(k, []) and "self_record_cycle" not in MUT:
                    continue            # a key's own record is proved by the key itself
                if recs.get(k):
                    deps += recs[k]
                else:
                    lacks.add(("record", k))
        gathered[x] = deps
        stack += [d for d in deps if not (d in held and "held_followed" not in MUT)]
    order, left = [], dict(gathered)
    while left:
        free = [x for x in left if all(d not in left for d in left[x]) and (x != route or len(left) == 1)]
        if "route_first" in MUT and route in left and all(d not in left for d in left[route]):
            free = [route]
        if not free:
            return ["cyclic", min(left)]
        x = free[0] if "ties_by_arrival" in MUT else min(free)
        order.append(x)
        del left[x]
    out_lacks = [] if "lack_dropped" in MUT else [list(t) for t in sorted(lacks)]
    return ["set", order, out_lacks]


def fixture_cases():
    """The cases of check_link.py, for the scene file."""
    import check_link as CL
    return CL.fixture()


if __name__ == "__main__":
    print("link.py is a model; run check_link.py")
