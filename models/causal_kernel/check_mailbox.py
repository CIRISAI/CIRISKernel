#!/usr/bin/env python3
"""check_mailbox.py: mailbox.py, one function for each question of the mailbox (MAILBOX.md), and the planted breaks of it.

  1. CASES: the named cases of each function with the answer each must give (the text's, quoted in MAILBOX.md);
  2. ORDERS: the room's consent rows (three nodes named by three grants) in every order they arrive, and every set of them held: the answer for a set does not
     depend on the order it was held in, and while a grant's row is not yet held the answer is a wait and not a no;
  3. PLANTS: each planted break of mailbox.py, which must change at least one case.

    python3 -I check_mailbox.py      exit 1 on any difference; the last line is RESULT: ok: N cases, K of K planted breaks caught
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import mailbox as MB  # noqa: E402  (the model's own, beside this file)

assert MB.__file__.startswith(HERE), MB.__file__


def W(seats=(), announced=None, cls=None, members=None, nodes_of=None, placed=None):
    return {"seats": set(seats), "announced": dict(announced or {}), "class": dict(cls or {}),
            "members": {r: set(v) for r, v in (members or {}).items()},
            "nodes_of": {p: set(v) for p, v in (nodes_of or {}).items()},
            "placed": dict(placed or {})}


# the world the cases share: a seat with an owner, a seat with none, a seat that is a phone, and two rooms
BASE = dict(
    seats=("s1", "s2", "ps"),
    announced={"s1": "os", "ps": "os", "h1": "alice"},                   # s2 has no live owner-binding at federation scope
    cls={"s1": "server", "s2": "server", "ps": "phone", "h1": "server", "h2": "embedded", "h3": "service", "lap": "laptop", "ph": "phone",
         "ag": "agent", "x1": "server", "h4": "server"},                  # nc has no occurrence row
    members={"r1": ("alice", "bob"), "r2": ("erin",), "r3": ("alice", "bob", "carol"), "r4": ("erin", "frank")},
    nodes_of={"alice": ("h1", "h2", "lap", "ph", "ag"), "bob": ("h3", "nc"), "carol": ("h4",), "dave": ("x1",), "erin": ("ph2", "lap2"), "frank": ()},
)
BASE["cls"].update({"ph2": "phone", "lap2": "laptop", "nc": None})
BASE["cls"] = {k: v for k, v in BASE["cls"].items() if v is not None}


def base(**more):
    kw = dict(BASE)
    placed = dict(BASE.get("placed", {}))
    placed.update(more.pop("placed", {}))
    kw.update(more)
    kw["placed"] = placed
    return W(**kw)


def P(room, *yes, waits=()):
    d = {(room, n): "yes" for n in yes}
    d.update({(room, n): "waits" for n in waits})
    return d


FED = "federation"
R1, R2, R3, R4 = ("room", "r1"), ("room", "r2"), ("room", "r3"), ("room", "r4")
H = ("hold", False)
LAST = ("hold", True)


def N(why): return ("no", why)
def WAIT(why): return ("wait", why)


# (name, world, node, scope, want)
HOLD = [
    ("federation: a serve seat with an announced owner holds", base(), "s1", FED, H),
    ("federation: a node that is no serve seat does not", base(), "h1", FED, N("not_serve_seat")),
    ("federation: an always-on member's node that is no seat does not", base(), "h3", FED, N("not_serve_seat")),
    ("federation: a serve seat with no announced owner is refused with the text's token", base(), "s2", FED, N("serve_seat_owner_unannounced")),
    ("a phone is never a mailbox, though it is a serve seat", base(), "ps", FED, N("phone")),
    ("a phone is never a mailbox, at federation scope", base(), "ph", FED, N("phone")),
    ("a phone is never a mailbox, for a room whose member owns it", base(placed=P("r1", "ph")), "ph", R1, N("phone")),
    ("room: a member's server, placed by the room's consent, holds", base(placed=P("r1", "h1")), "h1", R1, H),
    ("room: a member's embedded node, placed, holds", base(placed=P("r1", "h2")), "h2", R1, H),
    ("room: a member's service node, placed, holds", base(placed=P("r1", "h3")), "h3", R1, H),
    ("room: a server with no occurrence row is `server`, and holds when placed", base(placed=P("r1", "nc")), "nc", R1, H),
    ("room: two nodes named by the room both hold (the first)", base(placed=P("r1", "h1", "h3")), "h1", R1, H),
    ("room: two nodes named by the room both hold (the second)", base(placed=P("r1", "h1", "h3")), "h3", R1, H),
    ("room: a member's server the room's consent does not name is refused", base(placed=P("r1", "h1")), "h2", R1, N("mailbox_node_not_placed")),
    ("room: a member's server with no placement at all is refused", base(), "h1", R1, N("mailbox_node_not_placed")),
    ("room: a laptop of a member is not always-on, though placed", base(placed=P("r1", "h1", "lap")), "lap", R1, N("not_member_owned_always_on")),
    ("room: an agent is in neither class and is not always-on", base(placed=P("r1", "h1", "ag")), "ag", R1, N("not_member_owned_always_on")),
    ("room: an always-on node owned by a person outside the room is refused", base(placed=P("r1", "h1", "x1")), "x1", R1, N("not_member_owned_always_on")),
    ("room: a member's node of another room is refused", base(placed=P("r1", "h1")), "h4", R1, N("not_member_owned_always_on")),
    ("room: the consent is not yet held: a wait, not a no", base(placed=P("r1", waits=("h1",))), "h1", R1, WAIT("room_consent_not_held")),
    ("room: the consent is held: the wait is over", base(placed=P("r1", "h1")), "h1", R1, H),
    ("room: a wait on one node does not make the other's answer a no", base(placed=P("r1", "h1", waits=("h3",))), "h1", R1, H),
    # M1 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338): every always-on member-owned node the room's consent places holds; no cap of two
    ("room: three nodes named, each holds (the first)", base(placed=P("r3", "h1", "h3", "h4")), "h1", R3, H),
    ("room: three nodes named, each holds (the third)", base(placed=P("r3", "h1", "h3", "h4")), "h4", R3, H),
    ("room: two named and a third grant not yet held: the named hold, no wait", base(placed=P("r3", "h1", "h3", waits=("h4",))), "h1", R3, H),
    ("room: two named and a third grant not yet held: the third waits for its own row", base(placed=P("r3", "h1", "h3", waits=("h4",))), "h4", R3, WAIT("room_consent_not_held")),
    ("room: three nodes owned, two named: each holds", base(placed=P("r3", "h1", "h4")), "h4", R3, H),
    ("room: a node named that no member owns is no one of the three", base(placed=P("r3", "h1", "h3", "x1")), "h1", R3, H),
    ("room with no always-on member: a serve seat holds, as last resort", base(), "s1", R2, LAST),
    ("room with no always-on member: a seat with no announced owner does not", base(), "s2", R2, N("serve_seat_owner_unannounced")),
    ("room with no always-on member: a seat that is a phone does not", base(), "ps", R2, N("phone")),
    ("room with no always-on member: a node that is no seat does not", base(), "h1", R2, N("not_serve_seat")),
    ("room with no always-on member: its own phone and laptop do not", base(), "lap2", R2, N("not_serve_seat")),
    ("room with an always-on member: a seat is no last resort and is refused", base(placed=P("r1", "h1")), "s1", R1, N("not_member_owned_always_on")),
    ("room with an always-on member not yet named: a seat is still no last resort", base(), "s1", R1, N("not_member_owned_always_on")),
    ("a room with no member at all has no always-on member: a seat is its last resort", base(), "s1", ("room", "r0"), LAST),
    ("a seat of the federation that is also a member's server holds a room only where placed", base(members={"r5": ("alice",)}, placed=P("r5", "h1")), "h1", ("room", "r5"), H),
]

# (name, ttl, want)
SECS = [
    ("a term under the retention is held whole", 600, 600),
    ("a term of the retention is held whole", 7200, 7200),
    ("a term over the retention is held for the retention", 7201, 7200),
    ("a term of a day is held for the retention", 86400, 7200),
    ("a term of nothing is held for nothing", 0, 0),
    ("a term of one second is held for one second", 1, 1),
]
# (name, received, ttl, want)
UNTIL = [
    ("received at 1000, term 600: until 1600", 1000, 600, 1600),
    ("received at 1000, a long term: until the retention after", 1000, 100000, 8200),
    ("received at 0, term of the retention: until 7200", 0, 7200, 7200),
]
# (name, now, received, ttl, want)
HELD = [
    ("held at once", 1000, 1000, 600, True),
    ("held the second before the end", 1599, 1000, 600, True),
    ("gone at the instant it is held until", 1600, 1000, 600, False),
    ("gone after", 1700, 1000, 600, False),
    ("a long term is gone at the retention", 8200, 1000, 100000, False),
    ("a long term is held the second before the retention", 8199, 1000, 100000, True),
]
# (name, standing, kind, want)
HANDIN = [(f"a stranger hands in {k}", "stranger", k, "yes") for k in MB.ASKS] + [
    ("a stranger hands in no scoped body (a room body, a scoped body, a stream's chunk)", "stranger", "scoped_body", "no"),
    ("a peer of a shared room hands in a scoped body", "shared_room", "scoped_body", "yes"),
    ("a consent contact hands in a scoped body", "contact", "scoped_body", "yes"),
    ("a serve seat hands in a scoped body", "seat", "scoped_body", "yes"),
    ("a contact hands in a sealed ask", "contact", "invitation", "yes"),
    ("a serve seat hands in a sealed ask", "seat", "contact_request", "yes"),
]
# (name, world, standing, node, scope, kind, direct, want)
HAND = [
    ("a sealed ask to a seat that holds federation mail: hand", base(), "seat", "s1", FED, "contact_request", False, ("hand", False)),
    ("a sealed ask to a seat the sender does not know (a stranger link) is still handed", base(), "stranger", "s1", FED, "contact_request", False, ("hand", False)),
    ("a scoped body to a seat: hand (as last resort a serve seat carries it)", base(), "seat", "s1", R2, "scoped_body", False, ("hand", True)),
    ("a scoped body to a stranger that would hold is refused", base(), "stranger", "s1", R2, "scoped_body", False, N("stranger_scoped_body")),
    ("a scoped body to a room's placed node through a shared room: hand", base(placed=P("r1", "h1")), "shared_room", "h1", R1, "scoped_body", False, ("hand", False)),
    ("a scoped body to a node that may not hold: the refusal of the hold", base(), "contact", "h1", R1, "scoped_body", False, N("mailbox_node_not_placed")),
    ("a scoped body to a node whose consent is not held: a wait", base(placed=P("r1", waits=("h1",))), "shared_room", "h1", R1, "scoped_body", False, WAIT("room_consent_not_held")),
    ("a scoped body while a direct link stands: none", base(placed=P("r1", "h1")), "shared_room", "h1", R1, "scoped_body", True, N("direct_link_stands")),
    ("a sealed ask while a direct link stands is not a scoped body: handed", base(), "seat", "s1", FED, "invitation", True, ("hand", False)),
    ("a sealed ask to a phone is refused", base(), "contact", "ph", FED, "invitation", False, N("phone")),
]
# (name, world, peers, scope, kind, direct, want [(node, answer)] in the text's order, M7: a consented contact, then a peer of no standing, a serve seat last; ties by node key)
FWD = [
    ("who a sender hands a federation ask to: the contact first, the seats that serve last", base(), [("s1", "seat"), ("s2", "seat"), ("ps", "seat"), ("h1", "contact")], FED, "invitation", False,
     [("h1", N("not_serve_seat")), ("ps", N("phone")), ("s1", ("hand", False)), ("s2", N("serve_seat_owner_unannounced"))]),
    ("who a sender hands a room's body to: the named nodes, not a stranger", base(placed=P("r1", "h1", "h3")), [("h1", "shared_room"), ("h3", "stranger"), ("h2", "contact")], R1,
     "scoped_body", False, [("h1", ("hand", False)), ("h2", N("mailbox_node_not_placed")), ("h3", N("stranger_scoped_body"))]),
    ("a room with no always-on member: a seat as last resort, after a contact", base(), [("s1", "seat"), ("h1", "contact")], R2, "scoped_body", False,
     [("h1", N("not_serve_seat")), ("s1", ("hand", True))]),
    ("a room's body while a direct link stands: handed to none", base(placed=P("r1", "h1", "h3")), [("h1", "shared_room"), ("h3", "contact")], R1, "scoped_body", True,
     [("h1", N("direct_link_stands")), ("h3", N("direct_link_stands"))]),
    ("a sealed ask while a direct link stands is not a scoped body: the forwarders are named, in order", base(), [("s1", "seat"), ("h1", "contact")], FED, "invitation", True,
     [("h1", N("not_serve_seat")), ("s1", ("hand", False))]),
    ("a serve seat is last though it is handed in first, and a room body goes to the member's node before it", base(placed=P("r1", "h1", "h3")),
     [("s1", "seat"), ("h3", "contact"), ("h1", "shared_room")], R1, "scoped_body", False,
     [("h1", ("hand", False)), ("h3", ("hand", False)), ("s1", N("not_member_owned_always_on"))]),
    ("peers of one rank are in the order of their keys, whichever order they are handed in", base(placed=P("r1", "h1", "h3")), [("h3", "contact"), ("h1", "contact")], R1, "scoped_body", False,
     [("h1", ("hand", False)), ("h3", ("hand", False))]),
    ("a stranger is after a contact and before a seat for a sealed ask", base(), [("s1", "seat"), ("h3", "stranger"), ("h1", "contact")], FED, "invitation", False,
     [("h1", N("not_serve_seat")), ("h3", N("not_serve_seat")), ("s1", ("hand", False))]),
    ("no peers: none", base(), [], FED, "invitation", False, []),
]

ORDER_NODES = ("h1", "h3", "h4")     # named, if held, by the grants of room r3


def orders():
    """The three grants of room r3 in every order they arrive. A grant held is a node placed; one not yet held is no placement. The answer for the set held
    depends on the set and not on the order; the same set reached by different orders answers the same."""
    cases, bad = [], []
    for perm in itertools.permutations(ORDER_NODES):
        held = []
        for i in range(len(perm) + 1):
            held = list(perm[:i])
            w = base(placed=P("r3", *held))
            for node in ORDER_NODES:
                # written from the page, not from the model: a node the consent names holds, however many are named; one not named is refused
                if node not in held: want = N("mailbox_node_not_placed")
                else: want = H
                got = MB.may_hold(w, node, R3)
                if got != want: bad.append(("order", perm, held, node, got, want))
                cases.append(("r3 held %s asked %s" % (sorted(held), node), sorted(held), node, want))
    seen, uniq = set(), []
    for c in cases:
        k = (tuple(c[1]), c[2])
        if k not in seen:
            seen.add(k)
            uniq.append(c)
    return uniq, bad


def problems():
    bad = []
    for n, w, node, scope, want in HOLD:
        got = MB.may_hold(w, node, scope)
        if got != want: bad.append((n, got, want))
    for n, ttl, want in SECS:
        got = MB.hold_secs(ttl)
        if got != want: bad.append((n, got, want))
    for n, rec, ttl, want in UNTIL:
        got = MB.held_until(rec, ttl)
        if got != want: bad.append((n, got, want))
    for n, now, rec, ttl, want in HELD:
        got = MB.held_at(now, rec, ttl)
        if got != want: bad.append((n, got, want))
    for n, st, kind, want in HANDIN:
        got = MB.may_hand_in(st, kind)
        if got != want: bad.append((n, got, want))
    for n, w, st, node, scope, kind, direct, want in HAND:
        got = MB.may_hand_to(w, st, node, scope, kind, direct)
        if got != want: bad.append((n, got, want))
    for n, w, peers, scope, kind, direct, want in FWD:
        got = MB.forwarders_for(w, peers, scope, kind, direct)
        if got != want: bad.append((n, got, want))
    ords, ob = orders()
    bad += ob
    # the retention is the text's number
    if MB.RETENTION_SECS != 7200: bad.append(("retention", MB.RETENTION_SECS, 7200))
    return bad


PLANTS = ["phone_holds", "federation_any_node", "seat_unannounced_holds", "class_default_phone", "laptop_always_on", "agent_always_on", "room_any_owner",
          "no_last_resort", "last_resort_flag_unset", "last_resort_with_member", "room_unplaced_holds", "wait_read_as_no", "cap_of_two",
          "retention_unread", "term_unread", "longer_wins", "retention_day", "until_inclusive", "ask_refused", "stranger_body",
          "contact_body_refused", "direct_unread", "forwarder_unheld", "forwarder_stranger",
          "order_given", "order_seat_first", "order_contact_last", "order_no_tie"]


def world_json(w):
    return {"seats": sorted(w["seats"]), "announced": dict(sorted(w["announced"].items())), "class": dict(sorted(w["class"].items())),
            "members": {r: sorted(v) for r, v in sorted(w["members"].items())}, "nodes_of": {p: sorted(v) for p, v in sorted(w["nodes_of"].items())},
            "placed": sorted([r, n, v] for (r, n), v in w["placed"].items())}


def scope_json(s): return s if s == "federation" else ["room", s[1]]
def ans(a): return list(a) if isinstance(a, tuple) else a


def fixture():
    """What the crate's tests replay: each case as the model answers it (the wants above, which the check holds the model to)."""
    ords, _ = orders()
    return {
        "hold": [{"name": n, "world": world_json(w), "node": node, "scope": scope_json(sc), "want": ans(want)} for n, w, node, sc, want in HOLD]
                + [{"name": "order: " + n, "world": world_json(base(placed=P("r3", *held))), "node": node, "scope": ["room", "r3"], "want": ans(want)}
                   for n, held, node, want in ords],
        "secs": [{"name": n, "ttl": t, "want": want} for n, t, want in SECS],
        "until": [{"name": n, "received": r, "ttl": t, "want": want} for n, r, t, want in UNTIL],
        "held": [{"name": n, "now": now, "received": r, "ttl": t, "want": want} for n, now, r, t, want in HELD],
        "hand_in": [{"name": n, "standing": st, "kind": k, "want": want} for n, st, k, want in HANDIN],
        "hand_to": [{"name": n, "world": world_json(w), "standing": st, "node": node, "scope": scope_json(sc), "kind": k, "direct": d, "want": ans(want)}
                    for n, w, st, node, sc, k, d, want in HAND],
        "forwarders": [{"name": n, "world": world_json(w), "peers": [list(p) for p in peers], "scope": scope_json(sc), "kind": k, "direct": d,
                        "want": [[k2, ans(v)] for k2, v in want]} for n, w, peers, sc, k, d, want in FWD],
        "retention_secs": MB.RETENTION_SECS,
    }


def count():
    return len(HOLD) + len(orders()[0]) + len(SECS) + len(UNTIL) + len(HELD) + len(HANDIN) + len(HAND) + len(FWD)


def main():
    MB.MUT.clear()
    bad = problems()
    caught = 0
    for p in PLANTS:
        MB.MUT.clear()
        MB.MUT.add(p)
        try:
            h = problems()
        finally:
            MB.MUT.clear()
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught by %d, first: %s" % (len(h), str(h[0])[:100]) if h else "NOT CAUGHT"))
        if not h: bad.append("plant %s not caught" % p)
    for b in bad: print(b)
    print("RESULT: ok: %d cases, %d of %d planted breaks caught" % (count(), caught, len(PLANTS)) if not bad
          else "RESULT: %d problems: %d cases, %d of %d planted breaks caught" % (len(bad), count(), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
