"""
onion.py: the relays of the Anonymous Tier (CC 5.4.6, CC 3.3.6.2). RELAYS.md is the rules page and has the quotations.

One function for each question:

    hop_key_valid(hop)                     is a hop key valid: ["valid"] | ["absent"] | ["refused", token]
    route_state(route, announced)          the route leg: "live" | "seat" | "unannounced" | "none" | ["wait", id]
    placed(node)                           may this node be a relay for the period, and what a seat is reported for
    relays_now(hop, seat, setting, device) does this node relay packets now
    deal(period, listed)                   the relays dealt to each layer, at most one per owner
    walk(deal, sender, aged, answering)    the candidates of each layer for a sender's route
    guards(deal, seats, sender, contacts, in_room)   the candidates for hop one
    cover_exit(reached, guard)             the exits a cover packet may take
    availability(deal, answering)          may anonymous mode be enabled
    transit_route(route, row, key_type)    is the node a transit identity whose route is this row (A55)
    referral_listed(route, announced)      is the node listed as a relay candidate for referral (E47)
    exit_accepts(item)                     what the exit may hand the store

The route answer is `route_row.py`'s, given as a fact: ["in_force", id] | ["pinned", id] | ["none"] | ["contested", [ids]] |
["undecided", id]. Nothing here reads a route row, an owner or a key's bytes: each is a fact the caller states, or the answer of
the function that reads it (route::in_force, seat::live_owner).

Planted breaks (MUT), each must change a case of check_onion.py; the list is PLANTS there.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
if HERE not in sys.path:
    sys.path.insert(0, HERE)

MUT = set()

MLKEM_REUSE = "onion_hop_ml_kem_768_reuse"
X25519_REUSE = "onion_hop_x25519_reuse"
SEAT_OPTED_OUT = "seat_opted_out"
SEAT_WITHOUT_HOP_KEY = "seat_without_hop_key"
TIER_FLOOR = "onion_tier_unavailable_floor"
TIER_LIVENESS = "onion_tier_unavailable_liveness"
NOT_AN_IDENTITY = "federation_rendezvous_key_not_an_identity"
FLOOR = 3          # relays dealt to a layer; and answering in a layer (constants.tsv: onion_layer_floor)
LAYERS = 3
PERIOD_SECS = 3600   # a period is 3,600 s, counted from 1970-01-01T00:00:00Z
LAYER_DEAL_TAG = b"ciris:onion:layer-deal:v1"   # 25 bytes


def period_of(unix_seconds):
    """The period of an instant: floor(unix_seconds / 3600). The ONE place for it."""
    return unix_seconds // (PERIOD_SECS + 1 if "period_secs_off" in MUT else PERIOD_SECS)


def rank(key_id, period):
    """The rank a host states for a relay: SHA-256 over the 25 bytes of the tag, then the key id as UTF-8 bytes, then the period
    as eight bytes big-endian; the rank is the first eight bytes of the digest read as a big-endian integer (RELAYS.md, R9).
    The kernel hashes nothing: this is what the host does, so the scene file carries ranks made this way."""
    h = hashlib.sha256()
    if "tag_dropped" not in MUT:
        h.update(LAYER_DEAL_TAG)
    h.update(key_id.encode("utf-8"))
    h.update(struct.pack("<Q" if "period_little_endian" in MUT else ">Q", period))
    return int.from_bytes(h.digest()[:8], "big")


def hop_key_valid(hop):
    """`hop` is None (no hop key carried) or {"ml_kem_reuse": bool, "x25519_reuse": bool}: whether each half equals a half of
    another key of the node (the host's comparison)."""
    if hop is None:
        return ["valid"] if "absent_valid" in MUT else ["absent"]
    ml, x = hop["ml_kem_reuse"], hop["x25519_reuse"]
    if "x25519_ignored" in MUT:
        x = False
    if "ml_kem_ignored" in MUT:
        ml = False
    if "both_second" in MUT and ml and x:
        return ["refused", X25519_REUSE]
    if ml:
        return ["refused", X25519_REUSE if "tokens_swapped" in MUT else MLKEM_REUSE]
    if x:
        return ["refused", MLKEM_REUSE if "tokens_swapped" in MUT else X25519_REUSE]
    return ["valid"]


def route_state(route, announced):
    kind = route[0]
    if kind == "undecided":
        return ["wait", route[1]] if "undecided_none" not in MUT else "none"
    if kind == "pinned":
        return "seat"
    if kind == "contested":
        return "live" if "contested_live" in MUT else "none"
    if kind == "none":
        return "none"
    if not announced and "unannounced_relays" not in MUT:
        return "unannounced"
    return "live"


def placed(node):
    """`node`: route, announced, hop, opt_out, anonymous, owner (None: no one owner), lineage (the owner's accepted lineage).
    Answers [placed, reports]: placed is "relay" | ["not", why] | ["wait", id]; reports are the seat's tokens."""
    st = route_state(node["route"], node["announced"])
    if isinstance(st, list):
        return [st, []]
    seat = st == "seat"
    hop = hop_key_valid(node["hop"])
    has_key = hop == ["valid"]
    reports = []
    if seat:
        if node["opt_out"] and "seat_marker_unreported" not in MUT:
            reports.append(SEAT_OPTED_OUT)
        if not has_key and "seat_no_key_unreported" not in MUT:
            reports.append(SEAT_WITHOUT_HOP_KEY)
        if "seat_one_report" in MUT and len(reports) > 1:
            reports = reports[:1]
    if node["anonymous"] and "anonymous_relays" not in MUT:
        return [["not", "anonymous"], reports]
    if st == "none":
        return [["not", "no_route"], reports]
    if st == "unannounced":
        return [["not", "unannounced"], reports]
    if hop[0] == "absent":
        return [["not", "no_hop_key"], reports]
    if hop[0] == "refused":
        return [["not", "hop_key_reused"], reports]
    if node["opt_out"] and "marker_ignored" not in MUT and not (seat and "seat_marker_ok" in MUT):
        return [["not", "opted_out"], reports]
    # R5 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): a seat does not
    # stand in place of an owner-binding; it is a node like any other here and is owner-bound under an accepted lineage
    if seat and "seat_in_place_of_owner" in MUT:
        return ["relay", reports]
    if node["owner"] is None and "unowned_relays" not in MUT:
        return [["not", "unowned"], reports]
    if not node["lineage"] and "lineage_ignored" not in MUT:
        return [["not", "lineage_not_accepted"], reports]
    return ["relay", reports]


def relays_now(hop, seat, setting, device):
    """`hop` as hop_key_valid's; `setting` "default" | "on" | "opted_out"; `device` "fixed" or
    {"wifi": bool, "charging": bool, "metered": bool}."""
    if "seat_skips_hop_key" in MUT and seat:
        return ["relays"]
    if hop_key_valid(hop) != ["valid"]:
        return ["not", "no_valid_hop_key"]
    if seat and "seat_reads_setting" not in MUT:
        return ["relays"]
    if setting == "opted_out":
        return ["not", "opted_out"]
    if setting == "on":
        return ["relays"]
    if device == "fixed" or "phone_always" in MUT:
        return ["relays"]
    ok = device["wifi"] and (device["charging"] or "phone_battery_ok" in MUT) and (not device["metered"] or "phone_metered_ok" in MUT)
    return ["relays"] if ok else ["not", "device_policy"]


def owner_keeps(group):
    """The relay of one owner that stays in the deal: the lower stated rank (derived by the Constitution's session: RELAYS.md R9).
    Equal ranks: the lower key. The ONE place to change for 'at most one relay per owner'."""
    if "owner_none_kept" in MUT:
        return None
    if "owner_higher" in MUT:
        return max(group, key=lambda r: (r["rank"], r["node"]))
    return min(group, key=lambda r: (r["rank"], r["node"]))


def layer_of(position):
    """The layer of the relay at this position of the ranking: round-robin over the three (as built: the retired model of
    formal/onion_layers; RELAYS.md R9). The ONE place to change for the layer deal."""
    return 0 if "all_layer_zero" in MUT else position % LAYERS


def deal(period, listed):
    """`listed`: {node, owner, rank, placed}. `placed`: placed() answered "relay". `rank`: the host's number for the relay in
    this period (the text's is H(key_id || period); the kernel hashes nothing)."""
    seen, rows = set(), []
    for r in listed:
        if r["node"] in seen or not r["placed"]:
            continue
        seen.add(r["node"])
        rows.append(r)
    withheld = set()
    by = {}
    for r in rows:
        if r["owner"] is not None:
            by.setdefault(r["owner"], []).append(r)
    for grp in by.values():
        if len(grp) > 1 and "owner_repeat_ignored" not in MUT:
            kept = owner_keeps(grp)
            withheld.update(r["node"] for r in grp if kept is None or r["node"] != kept["node"])
    dealt = sorted((r for r in rows if r["node"] not in withheld), key=lambda r: (-r["rank"] if "rank_reversed" in MUT else r["rank"], r["node"]))
    layers = [[] for _ in range(LAYERS)]
    for i, r in enumerate(dealt):
        layers[layer_of(i)].append(r["node"])
    return {"period": period, "layers": [sorted(l) for l in layers], "withheld": sorted(withheld)}


def layer_index(d, node):
    """The layer a relay is dealt to, or None where it is dealt to none."""
    for i, l in enumerate(d["layers"]):
        if node in l:
            return i
    return None


def walk(d, sender, aged, answering, guard=None):
    """`aged`: the owners old enough, a fact the host states. `constants.tsv` has no row for a least age, so until one exists
    a host states every owner as old enough; the walk never stops for want of an age (RELAYS.md R10).
    R8 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): a route has exactly
    three hops, one from each of three layers. With no `guard` stated, the candidates of each layer. With the guard of the route, the
    guard is the hop of the layer it is dealt to (that layer answers the guard alone), the two other hops come one from each of the two
    other layers, and no relay is two hops of one route; a guard dealt to no layer leaves no hop to draw.
    MUTATIONS guard_layer_open (the guard's layer is not fixed to the guard: the reading before R8), guard_layer_wrong (the guard is
    the hop of the first layer), guard_not_dealt_open (a guard dealt to no layer leaves the layers open)."""
    if guard is not None:
        gl = layer_index(d, guard)
        if "guard_layer_wrong" in MUT and gl is not None:
            gl = 0
        if gl is None and "guard_not_dealt_open" not in MUT:
            return [[], [], []]
        if gl is not None and "guard_layer_open" not in MUT:
            return [[guard] if i == gl else sorted(_candidates(l, sender, aged, answering, guard)) for i, l in enumerate(d["layers"])]
    return [sorted(_candidates(l, sender, aged, answering, None)) for l in d["layers"]]


def _candidates(l, sender, aged, answering, guard):
    """The relays of one layer a hop may be: never the sender, never the guard, of an aged owner, answering."""
    keep = []
    for n in l:
        if n == sender and "sender_kept" not in MUT:
            continue
        if n == guard:
            continue
        if n not in aged and "age_ignored" not in MUT:
            continue
        if n not in answering and "answering_ignored" not in MUT:
            continue
        keep.append(n)
    return keep


def guards(d, seats, sender, contacts, in_room):
    """Each candidate with the layer it is dealt to (R8): the guard is the hop of that layer, so the route's two other hops come from the
    two other layers. MUTATION guard_layer_unread (every candidate is said to be of layer 0: the reading before R8)."""
    dealt = set().union(*[set(l) for l in d["layers"]])

    def lay(n):
        return 0 if "guard_layer_unread" in MUT else layer_index(d, n)
    c = {n for n in contacts if n in dealt and (n != sender or "guard_sender" in MUT) and (n not in in_room or "guard_in_room" in MUT)}
    if c:
        return ["contacts", [[n, lay(n)] for n in sorted(c)]]
    if "no_last_resort" in MUT:
        return ["contacts", []]
    return ["seats", [[n, lay(n)] for n in sorted(n for n in seats if n in dealt and n != sender)]]


def cover_exit(reached, guard):
    return sorted(n for n in reached if n != guard or "cover_guard_kept" in MUT)


def availability(d, answering):
    dealt = [len(l) for l in d["layers"]]
    ans = [len([n for n in l if n in answering]) for l in d["layers"]]
    floor = FLOOR - 1 if "floor_two" in MUT else FLOOR
    if "liveness_first" in MUT and any(a < FLOOR for a in ans):
        return [TIER_LIVENESS, dealt, ans]
    if any(x < floor for x in dealt):
        return [TIER_FLOOR, dealt, ans]
    if any(a < FLOOR for a in ans) and "liveness_ignored" not in MUT:
        return [TIER_LIVENESS, dealt, ans]
    return ["available", dealt, ans]


def transit_route(route, row, key_type):
    """`key_type`: "node" | "other" | "disagree" (its records disagree)."""
    if route[0] == "undecided":
        return ["wait_route", route[1]]
    if key_type == "disagree":
        return ["wait_records"]
    if key_type != "node" and "type_ignored" not in MUT:
        return ["is_not"]
    if route[0] in ("in_force", "pinned") and (route[1] == row or "transit_any_row" in MUT):
        return ["is"]
    return ["is_not"]


def referral_listed(route, announced):
    st = route_state(route, announced)
    if isinstance(st, list):
        return st
    if st in ("live", "seat"):
        return ["listed"]
    return ["not"]


def exit_accepts(item):
    k = item["kind"]
    if k == "key_record":
        kinds = ("rendezvous",) if "pseudonym_allowed" in MUT else ("rendezvous", "pseudonym")
        if item["as_identity"] and item["identity_type"] in kinds:
            return ["refused", NOT_AN_IDENTITY]
        return ["store"]
    if k == "rendezvous_route":
        return ["store"] if item["seat"] or "route_no_seat_ok" in MUT else ["not_used"]
    if k == "cover":
        return ["store"] if "cover_stores" in MUT else ["nothing"]
    return ["store"]
