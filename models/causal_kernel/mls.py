"""
mls.py: the leaves of a room's MLS group (CC 5.1, CC 5.4.4, `mls:leaf_vouch`); the Rust twin is `mls`
(`leaf_vouch_live`, `members_at`, `delta`).

MLS keys only addressing and live call media. A leaf is a seated member's DEVICE key, never a node key ("People, not
infrastructure, join a room"; "A node key is never a leaf"); its door is the `mls:leaf_vouch` check. A leaf ends when
its device key's occurrence is revoked, its seat ends, or its vouch lapses or is withdrawn.

Rows (dicts): a vouch `{kind: "leaf_vouch", signer: the device key, member: its author (the person), room, valid_from,
valid_until}` (the entry's blinded `leaf_key` and `suite` are the door's, read from the presentation, not here); a
withdrawal `{kind: "leaf_withdraw", signer, target: the vouch}`. Read over the CONCLUDED rows only.

    live vouch    concluded, for the room asked, its term covering the instant (`valid_from <= t < valid_until`, both
                  required: a vouch stating no end, or no instant to read it at, is not live), its device key one of the
                  member's live keys (seat.person_keys: "under a key that is not the member's" is `leaf_vouch_not_by_member`),
                  the device key not revoked (seat.key_revoked, the one reading), not withdrawn (withdraws.admits, the one
                  reading: rule 1 the signer, rule 2 the member the vouch names), not superseded: a later vouch of the same
                  device for the same room that has it in its causal past replaces it, and a newer vouch that is itself
                  withdrawn or lapsed still replaces it (fail closed; no instant decides). Two concurrent vouches of one
                  device are BOTH live and both are reported: no rank.
    members_at    the leaves at a roster head: the device keys with a live vouch whose member is seated at that head
                  (seat.members_at_row, by person: seat.as_persons), read over the head row's own concluded past and at
                  the head row's own `asserted_at`; never a node key (a key holding a `node` seat over the room, whether
                  as member or as device).
    delta         the leaves added and removed between two heads; from None is the empty group.

Planted breaks (MUT), each must change a case of check_mls.py:
    node_leaf               a node key is a leaf
    vouch_unread            every device of every seated member is a leaf: no vouch read
    revocation_unread       a revoked device key stays a leaf
    withdraw_unread         a withdrawn vouch stays live
    supersede_unread        a superseded vouch stays live
    term_unread             a lapsed (or not yet begun) vouch stays live
    seat_unread             a member not seated at the head keeps its devices as leaves
    not_by_member_unread    a vouch under a key that is not the member's counts
    delta_drops_removal     delta reports no removal
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import seat as ST  # noqa: E402
import withdraws as WD  # noqa: E402

MUT = set()


def vouch(id, device, member, room, vf, vu, names=()):
    """An `mls:leaf_vouch` by `device` for `member` in `room`, in force from `vf` until `vu`."""
    return CK.row(id, "leaf_vouch", device, tuple(names), member=member, room=room, valid_from=vf, valid_until=vu)


def withdraws(id, signer, target, names=()):
    """A `withdraws` of the vouch `target`."""
    return CK.row(id, "leaf_withdraw", signer, tuple(names) + ((target,) if target not in names else ()), target=target)


def _sub(S, row):
    """The concluded past of `row`, as a state of its own."""
    P = [q for q in S.Cs if q["id"] in S.anc[row]]
    return CK.State(P, {q["id"]: True for q in P})


def _withdrawn(S, v):
    t = WD.row(v["id"], v["signer"], subjects=(v["member"],) if v.get("member") is not None else ())
    return any(w["kind"] == "leaf_withdraw" and w.get("target") == v["id"]
               and WD.admits(WD.row(w["id"], w["signer"]), t, {})[0] == "admitted" for w in S.Cs)


def _live(S, room, roster, t):
    """{device: ids of its live vouches} over the concluded state S, for the members `roster` counts as, at `t`."""
    if t is None:
        return {}
    P = list(S.Cs)
    persons = ST.as_persons(roster, P)
    nodes = frozenset() if "node_leaf" in MUT else ST.Seats(S).holders(ST.NODE, room)
    vs = [q for q in P if q["kind"] == "leaf_vouch" and q.get("room") == room]
    keys, out = {}, {}
    for v in vs:
        m, d = v.get("member"), v["signer"]
        if m is None or (m not in persons and "seat_unread" not in MUT) or m in nodes or d in nodes:
            continue
        vf, vu = v.get("valid_from"), v.get("valid_until")
        if "term_unread" not in MUT and (vf is None or vu is None or not (vf <= t < vu)):
            continue
        if "not_by_member_unread" not in MUT:
            if m not in keys:
                if "revocation_unread" in MUT:
                    ST.MUT.add("person_end_unread")
                try:
                    keys[m] = ST.person_keys(S, m)
                finally:
                    ST.MUT.discard("person_end_unread")
            if d not in keys[m]:
                continue
        if "revocation_unread" not in MUT and ST.key_revoked(P, d, t):
            continue
        if "withdraw_unread" not in MUT and _withdrawn(S, v):
            continue
        if "supersede_unread" not in MUT and any(w["id"] != v["id"] and w["signer"] == d and v["id"] in S.anc[w["id"]]
                                                 for w in vs):
            continue
        out.setdefault(d, set()).add(v["id"])
    return out


def leaf_vouch_live(S, room, device, t):
    """The live vouches of `device` for `room` at instant `t`, over the whole concluded set S (sorted ids)."""
    return sorted(_live(S, room, ST.live_roster(S, room), t).get(device, ()))


def members_at(S, room, row):
    """The leaves of `room` at the roster head of the held row `row`: a sorted list of device keys, or ("wait", id)."""
    roster = ST.members_at_row(S, row, room)
    if isinstance(roster, tuple):
        return roster
    sub = _sub(S, row)
    t = S.by[row].get("asserted_at")
    if "vouch_unread" in MUT:
        P = list(sub.Cs)
        nodes = ST.Seats(sub).holders(ST.NODE, room)
        return sorted({d for p in ST.as_persons(roster, P) for d in ST.person_keys(sub, p)} - set(nodes))
    return sorted(_live(sub, room, roster, t))


def delta(S, room, frm, to):
    """(adds, removes) between two heads, each sorted; `frm` None is the empty group; ("wait", id) as members_at."""
    b = members_at(S, room, to)
    if isinstance(b, tuple):
        return b
    a = []
    if frm is not None:
        a = members_at(S, room, frm)
        if isinstance(a, tuple):
            return a
    adds, removes = sorted(set(b) - set(a)), sorted(set(a) - set(b))
    if "delta_drops_removal" in MUT:
        removes = []
    return (adds, removes)
