#!/usr/bin/env python3
"""
check_public_rooms.py: public_rooms.py, one function for each question of a public room (PUBLIC_ROOMS.md), and the
planted breaks of it.

  1. CASES: the named cases of each function, with the answer each must give (the text's, quoted in PUBLIC_ROOMS.md);
     the listing cases are asked in both orders of the rows;
  2. SWEEP: every room kind (public, private) x every node (two members' nodes, a node of an outsider) x the rows of a
     room x the asker and the node asked. Two sentences must hold in every world: a row is pushed only to a node whose
     owner is on the roster (the model of TLA+ `PublicRooms.tla`, Inv_NoServeToNonMember), and a row of a private room is
     read by no key outside its audience (whoever is asked);
     The SEAT cases are check_age.py's (the band as the person's own node reads it, ten entries-on-the-node cases among them): each is
     asked here of `public_rooms.public_seat`, which asks `age.public_seat_ok` and works no band out.
  3. PLANTS: each planted break of public_rooms.py, which must change at least one case or world.

    python3 -I check_public_rooms.py      exit 1 on any difference; the last line is RESULT: ok: N cases, K of K planted breaks caught
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import check_age as CA  # noqa: E402
import check_key_grant as CG  # noqa: E402
import copy_row as CP  # noqa: E402
import key_grant as KG  # noqa: E402
import public_rooms as PR  # noqa: E402
import seat as ST  # noqa: E402

row, link = CP.row, CP.link
PUB = {"id": "r1", "kind": "community", "membership": "public", "cohort_subkind": "public"}
PRIV = {"id": "r2", "kind": "community", "membership": "private", "cohort_subkind": None}
PAIR = {"id": "r3", "kind": "community", "membership": "private", "cohort_subkind": "public"}
W = {"roster": {"r1": ["alice", "bob"], "r2": ["alice", "bob"], "r3": ["alice"]},
     "owners": {"n_alice": "alice", "n_bob": "bob", "n_eve": "eve"},
     "held": {"n_eve": ["p1", "v1"]}}                                        # a node of an outsider that has read two rows
POST = row("p1", "chat:msg", signer="alice", scope="community", room="r1", names=["r1"])
POST2 = row("p2", "chat:msg", signer="alice", scope="community", room="r2", names=["r2"])
ROSTER = row("ro1", "group:roster", signer="alice", scope="community", room="r1")
VOTE = row("v1", "vote:c1", signer="bob", scope="community", room="r1", names=["r1"])
REMOVAL = row("m1", "moderation:removal", signer="alice", scope="community", room="r1", names=["r1"])
REPORT = row("rp1", "duty:report", signer="eve", scope="self", room="r1", named=["alice"], names=["r1"])   # filed privately with a duty holder
ADDR2 = row("a3", "ownership:owner:node:v1", signer="alice", scope="addressed", room="r2", named=["alice"])   # a private room's row, held for another audience
ADDR = row("a1", "ownership:owner:node:v1", signer="alice", scope="addressed", room="r1", named=["alice"])
EVE_POST = row("e1", "chat:msg", signer="eve", scope="community", room="r1", names=["r1"])
EVE_REPLY = row("e2", "topical_relation:replies_to", signer="eve", scope="federation", names=["p1"])
ALICE_FED = row("a2", "topical_relation:replies_to", signer="alice", scope="federation", names=["p1", "r1"])
ATT = lambda n: link(attributed=n)
STRANGER = link(attributed=None)

# ---- the joiner rule
BIND = lambda i, scope: row(i, "ownership:owner:node:v1", signer="k", scope=scope, named=["n"])
WJ = {"bindings": {"n1": BIND("b1", "federation"), "n2": BIND("b2", "self"), "n3": BIND("b3", "federation")},
      "owners": {"n1": "k", "n2": "k", "n3": None}}

# ---- the listing
L1 = row("L1", "community:listing", signer="m", room="r1", duty=True)
L2 = row("L2", "community:listing", signer="m", room="r1", duty=True, supersedes="L1")
L3 = row("L3", "community:listing", signer="m", room="r1", duty=True)
L4 = row("L4", "community:listing", signer="m", room="r1", duty=True, supersedes=["L1", "L3"])
LW = dict(L1, withdrawn=True)
LX = dict(L1, duty=False)
RG = lambda i, signer="t1", names=("L1",), **kw: dict(row(i, "regard:room", signer=signer, names=list(names)), positive=True, **kw)

# ---- a stream grant to a viewer
GS = CG.conclude(CG.BASE + [CG.G(sub="z", rk="z")])                                  # a viewer with no seat
GM = CG.conclude(CG.BASE + [CG.G(sub="b", rk="b")])                                  # a member
NS = ("concludes_nothing", KG.NOT_SEAT)

# (name, function returning the answer, the answer)
CASES = []


def case(name, fn, want):
    CASES.append((name, fn, want))


REF = ("refused", PR.PRIVATE_REFUSED)
# who reads
case("reads: a public room is read by anyone", lambda: PR.reads(PUB), "anyone")
case("reads: a private room is read by its roster", lambda: PR.reads(PRIV), "roster")
case("reads: a private seating with a public reading is refused (answer 5)", lambda: PR.reads(PAIR), REF)
case("reads: a later version that states another membership moves nothing",
     lambda: PR.reads(PUB, [{"membership": "private"}]), "anyone")
case("reads: a later version that states public does not make a private room public",
     lambda: PR.reads(PRIV, [{"membership": "public"}]), "roster")
case("reads: a later version that states another subkind concludes nothing (answer 4)",
     lambda: PR.reads(PUB, [{"cohort_subkind": "geographic"}]), "anyone")
case("reads: a later version that states public for a private room is not read as public (answer 4)",
     lambda: PR.reads(PRIV, [{"membership": "public", "cohort_subkind": "public"}]), "roster")
case("reads: a later version that states another subkind of a room read by its roster concludes nothing",
     lambda: PR.reads(dict(PRIV, cohort_subkind="geographic"), [{"cohort_subkind": "public"}]), "roster")
case("reads: a founding record with no membership reads public seating", lambda: PR.membership_of({"id": "x"}), "public")
# may read
case("read: a member's post is read by anyone who asks a member's node", lambda: PR.may_read(PUB, (), POST, "n_eve", "n_bob", W), True)
case("read: not by asking a node of an outsider", lambda: PR.may_read(PUB, (), POST, "n_eve", "n_eve", W), False)
case("read: the roster's own row, asked at a member's node", lambda: PR.may_read(PUB, (), ROSTER, "n_eve", "n_bob", W), True)
case("read: a row addressed to a key is not the room's to give", lambda: PR.may_read(PUB, (), ADDR, "n_eve", "n_bob", W), False)
case("read: a private room's row is read by a member's node", lambda: PR.may_read(PRIV, (), POST2, "n_bob", "n_bob", W), True)
case("read: not by an outsider, though it asks a member's node", lambda: PR.may_read(PRIV, (), POST2, "n_eve", "n_bob", W), False)
case("read: a refused record (private seating, public reading) is read by nobody", lambda: PR.may_read(PAIR, (), POST, "n_eve", "n_alice", W), REF)
# the answer to a request has its token (CC 3.2): a refusal of the request. A member's node gives the same answer for a row it does not hold
NP, NM, NA = ("refused", PR.NOT_PLACED), ("refused", PR.NOT_A_MEMBER), ("refused", PR.NOT_AUDIENCE)
UNKNOWN = row("u4", "bogus:thing", signer="alice", scope="community", room="r1", names=["r1"])             # a family no table knows: its placement is refused
ask = lambda rec, rw, asker, serving: PR.ask_row(rec, (), rw, asker, serving, W)
case("ask: a member's post, asked of a member's node", lambda: ask(PUB, POST, "n_eve", "n_bob"), ("read", "on_ask"))
case("ask: the same, asked of a node of an outsider: a refusal of the request, not a member's node", lambda: ask(PUB, POST, "n_eve", "n_eve"), NM)
case("ask: a row held and placed elsewhere (addressed to a key), asked by a stranger of a member's node", lambda: ask(PUB, ADDR, "n_eve", "n_bob"), NP)
case("ask: a row filed privately with a duty holder (placed at self), asked by a stranger of a member's node", lambda: ask(PUB, REPORT, "n_bob", "n_alice"), NP)
case("ask: a row whose placement is refused, asked by a stranger of a member's node", lambda: ask(PUB, UNKNOWN, "n_eve", "n_bob"), NP)
case("ask: a row the node does not hold: the same answer (CC 3.2)", lambda: ask(PUB, None, "n_eve", "n_bob"), NP)
# P3 (the Constitution's session, 2027-01-02, derived): an asker the roster seats is told that the member's node holds no such row, and that is no refusal
NH = PR.NOT_HELD
# ONE ANSWER (2027-01-02, CIRISConstitution#338, derived): "A seated asker gets one answer for a row the node does not hold and for a row it holds for another audience." In a
# public room it is `public_room_row_not_placed` "for every asker" (CC 3.2); in a room read by its roster it is the P3 answer, `not_held`: no refusal
case("ask: a row the node does not hold, asked by an asker the roster seats of a member's node in a public room: the one answer for every asker, `public_room_row_not_placed`", lambda: ask(PUB, None, "n_alice", "n_bob"), NP)
case("ask: the same, the asker another member's node: the same", lambda: ask(PUB, None, "n_bob", "n_alice"), NP)
case("ask: a row held for another audience, asked by an asker the roster seats of a member's node in a public room: the same answer as a row not held", lambda: ask(PUB, ADDR, "n_bob", "n_alice"), NP)
case("ask: a private room's row held for another audience, asked by an asker the roster seats: the answer for a row not held, `not_held`", lambda: ask(PRIV, ADDR2, "n_bob", "n_alice"), NH)
case("ask: the same asked by a key it is addressed to: read, as before", lambda: ask(PRIV, ADDR2, "n_alice", "n_bob"), ("read", "audience"))
case("ask: the same asked by one the roster does not seat: `not_audience`, as for a row not held", lambda: ask(PRIV, ADDR2, "n_eve", "n_bob"), NA)
case("ask: the same asked of a node of an outsider by a seated asker: that node's answer", lambda: ask(PRIV, ADDR2, "n_bob", "n_eve"), NA)
case("ask: the same for a room read by its roster: the member is told the node holds none, not that they are not in the audience (P3)", lambda: ask(PRIV, None, "n_bob", "n_alice"), NH)
case("ask: a room read by its roster, a row the node does not hold, the asker no member: not_audience, as before", lambda: ask(PRIV, None, "n_eve", "n_alice"), NA)
case("ask: a seated asker, a node of an outsider asked: not a member's node, so that node's one answer", lambda: ask(PUB, None, "n_alice", "n_eve"), NM)
case("ask: a seated asker, a row held and placed elsewhere: as before, the refusal of the request", lambda: ask(PUB, REPORT, "n_bob", "n_alice"), NP)
case("ask: a refused record, a seated asker: the record's refusal", lambda: ask(PAIR, None, "n_alice", "n_alice"), REF)
case("ask: a row the node does not hold, asked of a node of an outsider: the answer of that node", lambda: ask(PUB, None, "n_eve", "n_eve"), NM)
case("ask: a row held and placed elsewhere, asked of a node of an outsider: the same", lambda: ask(PUB, ADDR, "n_eve", "n_eve"), NM)
case("ask: a row whose placement is refused, asked of a node of an outsider: the same", lambda: ask(PUB, UNKNOWN, "n_eve", "n_eve"), NM)
case("ask: a row held and placed elsewhere, read by the key it is addressed to: as before", lambda: ask(PUB, ADDR, "n_alice", "n_bob"), ("read", "audience"))
case("ask: a private room's row, by a stranger: not the audience, as before", lambda: ask(PRIV, POST2, "n_eve", "n_bob"), NA)
case("ask: a private room, a row the node does not hold: the same, as before", lambda: ask(PRIV, None, "n_eve", "n_bob"), NA)
case("ask: a private room, a row whose placement is refused: as before", lambda: ask(PRIV, UNKNOWN, "n_eve", "n_bob"), ("refused", PR.ROSTER_NOT_PLACED))
case("ask: a refused record is read by nobody", lambda: ask(PAIR, POST, "n_eve", "n_alice"), REF)
case("ask: a refused record, a row not held: the same", lambda: ask(PAIR, None, "n_eve", "n_alice"), REF)
# answer 7: a node that is not a member's serves no row of the room, though it holds it
case("serve: a member's node serves the room's row", lambda: PR.serves(PUB, (), POST, "n_bob", W), True)
case("serve: a node of an outsider that holds the row does not", lambda: PR.serves(PUB, (), POST, "n_eve", W), False)
case("read: a row held by an outsider's node is not read by asking it", lambda: PR.may_read(PUB, (), POST, "n_bob", "n_eve", W), False)
# answer 8: every row placed in the room is read on ask; a report filed privately with a duty holder is no row of the room
case("read: a vote of the room is read on ask", lambda: PR.may_read(PUB, (), VOTE, "n_eve", "n_bob", W), True)
case("read: a removal of the room is read on ask", lambda: PR.may_read(PUB, (), REMOVAL, "n_eve", "n_bob", W), True)
case("read: a report filed privately with a duty holder is not read on ask", lambda: PR.may_read(PUB, (), REPORT, "n_bob", "n_alice", W), False)
case("read: a private room's vote is not read on ask", lambda: PR.may_read(PRIV, (), dict(VOTE, room="r2", names=["r2"]), "n_eve", "n_bob", W), False)
# pushed to
case("push: a member's node is offered the row", lambda: PR.pushed_to(PUB, (), POST, "n_bob", ATT("n_bob"), W), "offer")
case("push: a node whose owner has not joined is offered nothing", lambda: PR.pushed_to(PUB, (), POST, "n_eve", ATT("n_eve"), W), "not_audience")
case("push: nor a stranger's link", lambda: PR.pushed_to(PUB, (), POST, "n_eve", STRANGER, W), "not_audience")
case("push: a private room, the same", lambda: PR.pushed_to(PRIV, (), POST2, "n_eve", ATT("n_eve"), W), "not_audience")
case("push: a private room's member", lambda: PR.pushed_to(PRIV, (), POST2, "n_bob", ATT("n_bob"), W), "offer")
# the joiner rule
case("joiner: a key on a node with a federation-scope binding counts", lambda: PR.acceptance_counts(PUB, (), "k", ["n1"], WJ), True)
case("joiner: a binding held at self does not", lambda: PR.acceptance_counts(PUB, (), "k", ["n2"], WJ), False)
case("joiner: a binding that has ended does not", lambda: PR.acceptance_counts(PUB, (), "k", ["n3"], WJ), False)
case("joiner: a node with no binding does not", lambda: PR.acceptance_counts(PUB, (), "k", ["n9"], WJ), False)
case("joiner: no occurrence does not", lambda: PR.acceptance_counts(PUB, (), "k", [], WJ), False)
case("joiner: one node of several is enough", lambda: PR.acceptance_counts(PUB, (), "k", ["n2", "n1"], WJ), True)
case("joiner: a private room has no such rule", lambda: PR.acceptance_counts(PRIV, (), "k", ["n2"], WJ), True)
case("joiner: a refused record is not asked", lambda: PR.acceptance_counts(PAIR, (), "k", ["n1"], WJ), REF)
# the listing (both orders of the rows are asked below)
LISTING = [
    ("listing: one live row", [L1], "live", ["L1"]),
    ("listing: a rename is the live row", [L1, L2], "live", ["L2"]),
    ("listing: a withdrawn row is none", [LW], "live", []),
    ("listing: a row signed with no duty is none", [LX], "live", []),
    ("listing: two live rows both stand (answer 6)", [L1, L3], "live", ["L1", "L3"]),
    ("listing: a later listing that names both settles it (answer 6)", [L1, L3, L4], "live", ["L4"]),
    ("listing: a trusted key's regard lists it", [L1, RG("g1")], "shown", ["L1"]),
    ("listing: no regard lists it for nobody", [L1], "shown", []),
    ("listing: a regard by a key outside the trust set counts for nothing", [L1, RG("g1", signer="x9")], "shown", []),
    ("listing: a regard placed at self lists nothing", [L1, RG("g1", scope="self")], "shown", []),
    ("listing: a negative regard lists nothing", [L1, dict(RG("g1"), positive=False)], "shown", []),
    ("listing: a withdrawn regard lists nothing", [L1, RG("g1", withdrawn=True)], "shown", []),
    ("listing: a regard about another subject lists nothing", [L1, dict(RG("g1"), family="regard:person")], "shown", []),
    ("listing: a rename is listed for nobody until a trusted key signs one for it", [L1, L2, RG("g1")], "shown", []),
    ("listing: and is listed when one does", [L1, L2, RG("g1"), RG("g2", names=("L2",))], "shown", ["L2"]),
    ("listing: a withdrawn listing is listed for nobody", [LW, RG("g1")], "shown", []),
    ("listing: of two that stand, a reader is shown the one a trusted key regards (answer 6)", [L1, L3, RG("g1")], "shown", ["L1"]),
    ("listing: and both where it regards both", [L1, L3, RG("g1"), RG("g2", names=("L3",))], "shown", ["L1", "L3"]),
    ("listing: a regard of a settled listing lists nothing until one names the settling row", [L1, L3, L4, RG("g1")], "shown", []),
]
for _n, _rows, _what, _want in LISTING:
    for _i, _o in enumerate((_rows, _rows[::-1])):
        if _what == "live":
            case(_n + ("" if _i == 0 else " (rows reversed)"), (lambda o=_o: [r["id"] for r in PR.live_listings(o, "r1")]), _want)
        else:
            case(_n + ("" if _i == 0 else " (rows reversed)"), (lambda o=_o: PR.listing_shown(o, "r1", {"t1"})), _want)
case("listing: another room's listing is not this room's", lambda: PR.live_listings([L1], "r2"), [])
# items, the outside voice
case("item: a member's content row at the room's scope", lambda: PR.is_item(PUB, POST, W), True)
case("item: a non-member's row in the room is none", lambda: PR.is_item(PUB, EVE_POST, W), False)
case("item: a non-member's reply is none", lambda: PR.is_item(PUB, EVE_REPLY, W), False)
case("item: a member's reply at federation scope is none", lambda: PR.is_item(PUB, ALICE_FED, W), False)
case("item: a private room's content row is read as before", lambda: PR.is_item(PRIV, POST2, W), True)
case("reply: shown where its author is in the reader's trust set", lambda: PR.reply_shown("eve", {"eve"}), True)
case("reply: shown to nobody else", lambda: PR.reply_shown("eve", set()), False)
case("reply: shown where its author is seated in a room the reader reads", lambda: PR.reply_shown("alice", set(), ("r1",), W), True)
case("reply: not where the room is not read", lambda: PR.reply_shown("alice", set(), (), W), False)
# streams (answer 1): a viewer's link is its own request to a member's node; no grant is made to a viewer
case("stream: a viewer with no seat is granted no key, in a public room too", lambda: PR.stream_grant(PUB, (), GS, "g", "stream"), NS)
case("stream: a member is granted as before", lambda: PR.stream_grant(PUB, (), GM, "g", "stream"), ("concludes", "sealer"))
case("stream: in a private room it is refused, no seat", lambda: PR.stream_grant(PRIV, (), GS, "g", "stream"), NS)
case("stream: a refused record is not asked", lambda: PR.stream_grant(PAIR, (), GS, "g", "stream"), REF)
case("viewer: asks a member's node and is answered downstream", lambda: PR.viewer_link(PUB, (), True, "ask"), ("served_down",))
case("viewer: a node of an outsider does not answer", lambda: PR.viewer_link(PUB, (), False, "ask"), ("closed",))
case("viewer: its media is not taken", lambda: PR.viewer_link(PUB, (), True, "send"), ("closed",))
case("viewer: its frames are relayed to nobody", lambda: PR.viewer_link(PUB, (), True, "relay"), ("closed",))
case("viewer: a room that is not public has none", lambda: PR.viewer_link(PRIV, (), True, "ask"), ("not_asked",))
# holding claims (answer 2)
case("holding: a public room's claim is placed at federation scope and counts from a member's node", lambda: PR.holding(PUB, (), "n_bob", W), ("federation", True))
case("holding: and from no node of an outsider", lambda: PR.holding(PUB, (), "n_eve", W), ("federation", False))
case("holding: a private room's claim is placed at the room's scope", lambda: PR.holding(PRIV, (), "n_bob", W), ("room", True))
case("holding: and counts from no node of an outsider there too", lambda: PR.holding(PRIV, (), "n_eve", W), ("room", False))
# the seat: the band as the person's own node reads it (CC 3.4.13; CC 3.4.11), and no single entry. The cases are check_age.py's
# (`public_seat` asks), each asked of `public_rooms.public_seat`: "seat" or the report `public_seat_band_not_adult`
def seat_of(rows, own, room=None):
    ST.PRESENT.append(False)
    try:
        ans = PR.public_seat(PUB if room is None else room, (), CA.A.arrived(rows), own, CA.AS)
    finally:
        ST.PRESENT.pop()
    return ans


SEAT_CASES = [(n, rows, a.args[0], want) for n, rows, asks, _ in CA.CASES for a, want in asks if a.fn == "public_seat"]
for _n, _rows, _own, _want in SEAT_CASES:
    case("seat: " + _n, (lambda r=_rows, o=_own: seat_of(r, o)[-1]), _want)
    case("seat (a report, not a refusal): " + _n, (lambda r=_rows, o=_own: seat_of(r, o)[0]), "seat" if _want == "seat" else "reported")
case("seat: a room read by its roster asks nothing here", lambda: seat_of([CA.reg("T")], "T", PRIV), ("seat",))
case("seat: a refused record is not asked", lambda: seat_of([CA.me("s1", "T", "adult", 1)], "T", PAIR), REF)
case("publisher: a member", lambda: PR.publisher_allowed(PUB, (), True), ("allowed",))
case("publisher: a key that is not a member is refused", lambda: PR.publisher_allowed(PUB, (), False), ("refused", PR.NOT_PUBLISHER))
case("publisher: a room that is not public is not asked here", lambda: PR.publisher_allowed(PRIV, (), False), ("not_asked",))
case("rotation: a viewer who leaves forces none", lambda: PR.leave_forces_rotation(PUB, (), "viewer"), False)
case("rotation: a member removed forces one", lambda: PR.leave_forces_rotation(PUB, (), "member"), True)
case("rotation: in a gated room a leaving forces one", lambda: PR.leave_forces_rotation(PRIV, (), "viewer"), True)
# declarations
D = lambda *a: PR.declaration_refused(*a)   # looked up at each call, so the fixture records it
INF = {"kind": "infrastructure", "membership": "private"}
case("declare: an infrastructure community that declares private is refused", lambda: D(INF), ("refused", PR.PRIVATE_REFUSED))
case("declare: a designated body too", lambda: D({"kind": "designated", "membership": "private"}), ("refused", PR.PRIVATE_REFUSED))
case("declare: at a later version too", lambda: D(dict(INF, founding_membership="public"), True), ("refused", PR.PRIVATE_REFUSED))
case("declare: an infrastructure community that declares public stands", lambda: D({"kind": "infrastructure", "membership": "public"}), ("ok",))
case("declare: a private community stands", lambda: D({"kind": "community", "membership": "private"}), ("ok",))
case("declare: a self room that carries membership is refused", lambda: D({"kind": "self", "membership": "private"}), ("refused", PR.NOT_A_COMMUNITY))
case("declare: a family too", lambda: D({"kind": "family", "membership": "public"}), ("refused", PR.NOT_A_COMMUNITY))
case("declare: a family with none stands", lambda: D({"kind": "family"}), ("ok",))
case("declare: a later version that states another membership concludes nothing",
     lambda: D({"kind": "community", "membership": "public", "founding_membership": "private"}, True), ("concludes_nothing",))
case("declare: a private seating with a public reading is refused (answer 5)", lambda: D({"kind": "community", "membership": "private", "cohort_subkind": "public"}), ("refused", PR.PRIVATE_REFUSED))
case("declare: a public seating with a public reading stands", lambda: D({"kind": "community", "membership": "public", "cohort_subkind": "public"}), ("ok",))
case("declare: a later version that states another subkind concludes nothing (answer 4)",
     lambda: D({"kind": "community", "membership": "public", "cohort_subkind": "geographic", "founding_membership": "public", "founding_subkind": "public"}, True), ("concludes_nothing",))
case("declare: a later version that states the same subkind stands",
     lambda: D({"kind": "community", "membership": "public", "cohort_subkind": "public", "founding_membership": "public", "founding_subkind": "public"}, True), ("ok",))

# ---- the sweep
NODES = ("n_alice", "n_bob", "n_eve")
ROOMS = ((PUB, (POST, ROSTER, ADDR)), (PRIV, (POST2, ADDR2)))


def sweep():
    """(description, problem or None) for each world."""
    for (rec, rows), r, node, serving in itertools.product(ROOMS, range(3), NODES, NODES):
        if r >= len(rows):
            continue
        rw = rows[r]
        member = W["owners"][node] in W["roster"][rec["id"]]
        pushed = PR.pushed_to(rec, (), rw, node, ATT(node), W)
        bad = None
        if pushed == "offer" and not member:
            bad = "pushed to a node whose owner has not joined"
        asked = PR.may_read(rec, (), rw, node, serving, W)
        if rec is PUB and rw is ADDR and node == "n_eve":
            # a stranger's request: the answer for a held row placed elsewhere is the answer for a row not held, at every node
            if PR.ask_row(rec, (), rw, node, serving, W) != PR.ask_row(rec, (), None, node, serving, W):
                bad = "a request for a held row placed elsewhere is answered otherwise than a row not held"
        # ONE ANSWER: a row held for another audience is answered as a row not held, at every node, by every asker it is not read by
        if PR.ask_row(rec, (), rw, node, serving, W)[0] != "read" and not (rec is PUB and rw in (POST, ROSTER)):
            if PR.ask_row(rec, (), rw, node, serving, W) != PR.ask_row(rec, (), None, node, serving, W):
                bad = "a row held for another audience is answered otherwise than a row not held"
        if rec is PRIV and asked is True and not member:
            bad = "a private room's row read by an outsider"
        if rec is PUB and rw is ADDR and asked is True and not member:
            bad = "a row addressed to a key read by an outsider"
        yield "%s %s at %s asked of %s" % (rec["id"], rw["id"], node, serving), bad


def problems():
    bad = []
    for n, fn, want in CASES:
        got = fn()
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for d, b in sweep():
        if b:
            bad.append("%s: %s" % (d, b))
    return bad


# ---- what the crate's test replays: each case above, and each world of the sweep, as the model answers it. The function called, its
# arguments and its answer are recorded as the case runs. `stream_grant` (which is `key_grant.concludes`) and `pushed_to` (which is
# `copy_row.route`) are the private answers, held by the crate's own tests of those functions, and are not recorded.
RECORDED = ("reads", "membership_of", "declaration_refused", "serves", "ask_row", "may_read", "acceptance_counts", "live_listings",
            "listing_shown", "is_item", "reply_shown", "viewer_link", "holding", "publisher_allowed",
            "leave_forces_rotation")


def _enc(v):
    if isinstance(v, (tuple, list)):
        return [_enc(x) for x in v]
    if isinstance(v, (set, frozenset)):
        return sorted((_enc(x) for x in v), key=repr)
    if isinstance(v, dict):
        return {str(k): _enc(x) for k, x in sorted(v.items(), key=lambda kv: str(kv[0]))}
    return v


def fixture():
    PR.MUT.clear()
    log, name, depth = [], [""], [0]
    orig = {n: getattr(PR, n) for n in RECORDED}

    def wrap(n):
        def f(*a, **k):
            top = depth[0] == 0
            depth[0] += 1
            try:
                got = orig[n](*a, **k)
            finally:
                depth[0] -= 1
            if top:
                one = {"name": name[0], "fn": n, "args": _enc(a), "want": _enc(got)}
                if not any(x["fn"] == n and x["args"] == one["args"] for x in log):
                    log.append(one)
            return got
        return f
    for n in RECORDED:
        setattr(PR, n, wrap(n))
    try:
        for n, fn, _want in CASES:
            name[0] = n
            fn()
        name[0] = "sweep"
        for _ in sweep():
            pass
    finally:
        for n in RECORDED:
            setattr(PR, n, orig[n])
    return {"source": "models/causal_kernel/check_public_rooms.py", "cases": log}


PLANTS = ["membership_latest", "reads_pair_defaulted", "reads_later_subkind", "reads_subkind_unread",
          "seated_told_refused", "unseated_told_not_held", "read_ask_any_node", "serve_any_holder", "read_public_no_ask", "read_every_row", "read_content_only", "push_public_to_all",
          "joiner_rule_private", "joiner_any_node", "joiner_self_binding", "joiner_revoked", "joiner_rule_unread",
          "listing_superseded_live", "listing_withdrawn_live", "listing_no_duty", "listing_pick_one",
          "regard_outside_trust", "regard_stale", "regard_not_federation", "regard_negative", "regard_withdrawn", "regard_any_room",
          "item_any_signer", "item_any_scope", "reply_shown_to_all", "reply_trust_unread",
          "stream_viewer_granted", "viewer_ask_any_node", "viewer_sends_media", "viewer_relayed",
          "holding_in_room", "holding_any_node", "seat_no_entry_ok", "seat_any_adult_entry", "seat_private_asked", "seat_as_refusal", "publisher_any",
          "elsewhere_told_apart", "other_audience_told_apart", "public_seated_told_not_held", "unheld_told_apart", "unplaced_told_apart", "node_told_apart",
          "viewer_leave_rotates", "member_leave_free",
          "decl_private_unread", "decl_later_unread", "decl_not_community_unread", "decl_later_moves", "decl_later_subkind_moves", "decl_pair_unread"]


def main():
    PR.MUT.clear()
    bad = problems()
    n = len(CASES) + sum(1 for _ in sweep())
    caught = 0
    for p in PLANTS:
        PR.MUT.clear()
        PR.MUT.add(p)
        try:
            h = problems()
        finally:
            PR.MUT.clear()
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:100]) if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % p)
    for b in bad:
        print(b)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), n, caught, len(PLANTS))
          if not bad else "RESULT: %d problems: %d cases, %d of %d planted breaks caught" % (len(bad), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
