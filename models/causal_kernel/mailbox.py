#!/usr/bin/env python3
"""The mailbox (MAILBOX.md; CC 5.4.6 item 6 and "Who carries what"): who may hold a sealed envelope for a peer that is away, for how long, and from
whom. Pure functions of the facts a host states; no clock (an instant is a number of seconds the host states).

world   {"seats": {node}, "announced": {node: owner}, "class": {node: class}, "members": {room: {person}}, "nodes_of": {person: {node}},
         "placed": {(room, node): "yes" | "no" | "waits"}}
scope   "federation" | ("room", room)
standing  copy::between's word: "stranger" | "shared_room" | "contact" | "seat"
kind    the sealed asks ASKS, or "scoped_body" (a scoped body, a room body, a live stream's chunk)"""

MUT = set()

RETENTION_SECS = 7200        # rendezvous_mailbox_retention_secs (constants.tsv at rc26)
SERVER_CLASS = ("server", "embedded", "service")
ASKS = ("device_join_request", "contact_request", "contact_acceptance", "invitation", "invitation_answer", "group_key_wrap")
KINDS = ASKS + ("scoped_body",)
STANDINGS = ("stranger", "shared_room", "contact", "seat")
TOKEN_UNANNOUNCED = "serve_seat_owner_unannounced"


def class_of(w, node):
    """The node's device_class, and `server` where no occurrence row is held (CC 3.3.7)."""
    c = w["class"].get(node)
    if c is None:
        return "phone" if "class_default_phone" in MUT else "server"
    return c


def always_on(w, node):
    c = class_of(w, node)
    if "laptop_always_on" in MUT and c == "laptop": return True
    if "agent_always_on" in MUT and c == "agent": return True
    return c in SERVER_CLASS


def candidates(w, room):
    """The nodes a live member of the room owns that are always-on (CC 5.4.6 item 6: "member-owned always-on")."""
    out = set()
    members = w["members"].get(room, set())
    if "room_any_owner" in MUT:
        every = set()
        for ns in w["nodes_of"].values(): every |= ns
        return {n for n in every if always_on(w, n)}
    for m in members:
        out |= {n for n in w["nodes_of"].get(m, set()) if always_on(w, n)}
    return out


def seat_serves(w, node):
    """A serve seat with an announced owner (CC 5.4.6: a seat with none does not serve)."""
    if node not in w["seats"]: return ("no", "not_serve_seat")
    if node not in w["announced"] and "seat_unannounced_holds" not in MUT: return ("no", TOKEN_UNANNOUNCED)
    return ("hold", False)


def may_hold(w, node, scope):
    """May this node hold an envelope for a recipient of this scope. ("hold", last_resort) | ("wait", why) | ("no", why)."""
    if class_of(w, node) == "phone" and "phone_holds" not in MUT:
        return ("no", "phone")
    if scope == "federation":
        if "federation_any_node" in MUT: return ("hold", False)
        return seat_serves(w, node)
    room = scope[1]
    cands = candidates(w, room)
    if not cands:
        if "no_last_resort" in MUT: return ("no", "not_member_owned_always_on")
        r = seat_serves(w, node)
        if r[0] == "hold": return ("hold", "last_resort_flag_unset" not in MUT)
        return r
    if "last_resort_with_member" in MUT and node in w["seats"] and node not in cands:
        return ("hold", True)
    if node not in cands: return ("no", "not_member_owned_always_on")
    chosen, waiting = set(), set()
    for c in sorted(cands):
        p = w["placed"].get((room, c), "no")
        if p == "yes": chosen.add(c)
        elif p == "waits": waiting.add(c)
    if "room_unplaced_holds" in MUT: return ("hold", False)
    mine = w["placed"].get((room, node), "no")
    if mine == "waits":
        return ("no", "mailbox_node_not_placed") if "wait_read_as_no" in MUT else ("wait", "room_consent_not_held")
    if mine != "yes": return ("no", "mailbox_node_not_placed")
    # M6 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): every always-on
    # member-owned node the room's replication consent places holds; two is what the rule asks and there is no cap
    if "cap_of_two" in MUT and len(chosen | waiting) > 2: return ("wait", "room_chose_more_than_two")
    return ("hold", False)


def hold_secs(ttl):
    """How long an envelope with this term is held, in seconds: the shorter of its term and the retention."""
    if "retention_unread" in MUT: return ttl
    if "term_unread" in MUT: return RETENTION_SECS
    if "longer_wins" in MUT: return max(ttl, RETENTION_SECS)
    if "retention_day" in MUT: return min(ttl, 86400)
    return min(ttl, RETENTION_SECS)


def held_until(received, ttl):
    return received + hold_secs(ttl)


def held_at(now, received, ttl):
    """Whether the envelope is still held at `now`: before the instant it is held until, and no longer at it."""
    u = held_until(received, ttl)
    return now <= u if "until_inclusive" in MUT else now < u


def may_hand_in(standing, kind):
    """What a peer of this standing may hand in (C31, and the carrier half of C38): "yes" | "no"."""
    if kind not in KINDS: raise ValueError(kind)
    if kind in ASKS:
        return "no" if "ask_refused" in MUT and kind == "group_key_wrap" else "yes"
    if standing == "stranger":
        return "yes" if "stranger_body" in MUT else "no"
    return "no" if "contact_body_refused" in MUT else "yes"


def may_hand_to(w, standing, node, scope, kind, direct=False):
    """May a sender hand an envelope of this kind to this peer to hold (C38): ("hand", last_resort) | ("wait", why) | ("no", why)."""
    if kind == "scoped_body" and direct and "direct_unread" not in MUT:
        return ("no", "direct_link_stands")
    h = may_hold(w, node, scope)
    if h[0] != "hold" and "forwarder_unheld" not in MUT: return h
    if may_hand_in(standing, kind) == "no" and "forwarder_stranger" not in MUT: return ("no", "stranger_scoped_body")
    return ("hand", h[1] if h[0] == "hold" else False)


# M7 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): the order of the
# forwarders is the text's and not the host's: a direct link first (rank 0, the link to the recipient itself, which is no peer of the
# list and is used before any), then a consented contact (a peer that has said yes: a contact or a room both receive), a peer of no
# standing after them, and a serve seat only as last resort.
RANK = {"contact": 1, "shared_room": 1, "stranger": 2, "seat": 3}


def forwarders_for(w, peers, scope, kind, direct=False):
    """The peers of [(node, standing)] a sender may hand an envelope to hold, in the text's order: [(node, answer)], each as may_hand_to
    answers it, by rank (RANK) and, within a rank, by node key; never by the order the peers are handed in. While a direct link stands no
    scoped body is handed to a forwarder (each answer is `no`). MUTATIONS order_given (the host's order), order_seat_first,
    order_contact_last, order_no_tie (ties kept in the order given)."""
    rank = dict(RANK)
    if "order_seat_first" in MUT: rank["seat"] = 0
    if "order_contact_last" in MUT: rank["contact"] = rank["shared_room"] = 4
    out = [(rank[s], n, may_hand_to(w, s, n, scope, kind, direct)) for n, s in peers]
    if "order_given" in MUT: return [(n, a) for _, n, a in out]
    if "order_no_tie" in MUT: out.sort(key=lambda t: t[0])
    else: out.sort(key=lambda t: (t[0], t[1]))
    return [(n, a) for _, n, a in out]
