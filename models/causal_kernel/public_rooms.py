"""
public_rooms.py: public rooms (ROADMAP step 4; PUBLIC_ROOMS.md is the rules page and has the quotations).

One function for each question. A question a private room already answers is answered by the function that answers it
there, and this module calls it; it adds only what a public room changes:

    reads(rec, later)                         who reads a room's content: "anyone" | "roster" | ("undecided", token)
    ask_row(rec, later, row, asker, serving, W)    the answer to a request for a row, with its token (row None: the node holds none)
    may_read(rec, later, row, asker, serving, W)   may this asker read this row of the room (asked at node `serving`): ask_row's yes or no
    serves(rec, later, row, serving, W)       may the node `serving` serve this row of the room to anyone who asks
    pushed_to(rec, later, row, peer, lk, W)   what a node does with the row for a peer: CP.route's answer
    acceptance_counts(rec, later, key, nodes, W)   does the joiner's acceptance count (the joiner rule)
    live_listings(rows, room)                 the live listing rows of a room (more than one may stand)
    listing_shown(rows, room, trust)          the live listings shown to a reader
    is_item(rec, row, W)                      is this row an item of the room
    reply_shown(author, trust, reads_rooms)   is an outside reply shown to a reader
    viewer_link(rec, later, serving_is_member, leg)   what a viewer's link to a stream of the room is
    holding(rec, later, holder_node, W)       where a holding claim is placed, and whether it counts
    public_seat(rec, later, S, own, assessors) may a person take a seat in the room: the band as their own node reads it (age.band_of)
    stream_grant(rec, later, rows, gid, axis) does a key grant stand (a viewer is granted none)
    publisher_allowed(rec, later, publisher_in_roster)    may this key bind a stream as its publisher
    leave_forces_rotation(rec, later, who)    does this leaving force a new key
    declaration_refused(rec, later_version)   is a record's declaration refused

Calls, not copies. `seat.private_room` reads a room's seating (the founding row alone); `audience.place` places a row
and gives its audience; `audience.receives` says whether a node is in an audience; `copy_row.route` says what a node does
with a row for a party; `key_grant.concludes` answers a key grant (its leg 2, the seat, is the one leg a viewer is
excused). Nothing here reads a roster, a person or an owner by itself: the caller's W does (as check_copy.py's).

A record `rec` is a dict: id, kind ("community" | "infrastructure" | "designated" | "self" | "family"), membership
("private" | "public" | None: not stated), cohort_subkind (str | None). `later` is a list of later versions, each a dict
that states the fields it states. `cohort_subkind` is read from the first version only; a later version that states
another concludes nothing. A record with `membership: private` and `cohort_subkind: public` is refused. Both are the
Constitution session's answers of 2027-01-01 on CIRISConstitution#338 (PUBLIC_ROOMS.md, section 4).

Planted breaks (MUT), each must change a case of check_public_rooms.py; the list is PLANTS there.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import age as AGE  # noqa: E402
import audience as AU  # noqa: E402
import copy_row as CP  # noqa: E402
import key_grant as KG  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()
ANYONE, ROSTER = "anyone", "roster"
NOT_PUBLISHER = "av_binding_publisher_not_member"
PRIVATE_REFUSED = "membership_private_refused"
NOT_A_COMMUNITY = "membership_not_a_community"
DESIGNATED = ("infrastructure", "designated")
# The text's names (rc26), each with what it IS (PUBLIC_ROOMS.md, section 2):
BAND_NOT_ADULT = "public_seat_band_not_adult"     # CC 3.4.13: a REPORT to the person's own surface alone; no row is made, nothing is refused (CC 2.7.3)
NOT_A_MEMBER = "public_room_not_a_member_node"    # CC 3.2: a REFUSAL of the request: "A node outside the roster serves the room's rows to nobody"
NOT_PLACED = "public_room_row_not_placed"         # CC 3.2: a REFUSAL of the request; a member's node "gives the same answer for a row it does not hold"
NOT_HELD = ("not_held",)                          # a member's node tells an asker the roster seats that it holds no such row: NO refusal, and no token (the text names none; the answer P3 of the Constitution's session, 2027-01-02)
NOT_AUDIENCE = "not_audience"                     # a room read by its roster: the kernel's own word, as before
ROSTER_NOT_PLACED = "not_placed"                  # a room read by its roster: the kernel's own word, as before
VIEWER_LEGS = ("ask", "send", "relay")


def _by(rec):
    """The founding row of a room as seat.py holds one, so that seat.private_room reads it."""
    g = {"id": rec["id"], "kind": "offer", "obj": rec["id"]}
    if rec.get("membership") is not None:
        g["membership"] = rec["membership"]
    return {rec["id"]: g}


def membership_of(rec, later=()):
    """How the roster is seated, by the founding record alone ("private" only where it says so; absent reads public):
    "A room is private or public by its founding record, and no record change moves it between the two" (CC 3.1.3.2).
    MUTATION membership_latest: the newest version that states a membership."""
    if "membership_latest" in MUT:
        for v in reversed(list(later)):
            if v.get("membership") is not None:
                return v["membership"]
    return "private" if ST.private_room(_by(rec), rec["id"]) else "public"


def reads(rec, later=()):
    """Who reads the content: "anyone" where the founding record states `cohort_subkind: public`, else "roster"
    (an infrastructure room's own plaintext reading is not this page's). `cohort_subkind` "is read from the first version
    only, for every subkind"; "a later version that states another concludes nothing" (answer 4). A record that states
    `membership: private` and `cohort_subkind: public` is refused, `membership_private_refused` (answer 5): the room is
    ("refused", token), and a caller reads it as nobody's. A later version's `membership` is read by nobody
    (membership_of). MUTATIONS reads_pair_defaulted (the pair reads as public), reads_later_subkind (a later subkind wins),
    reads_subkind_unread (the subkind is not read: every room is the roster's)."""
    if "reads_subkind_unread" in MUT:
        return ROSTER
    sub = rec.get("cohort_subkind")
    if "reads_later_subkind" in MUT:
        for v in reversed(list(later)):
            if v.get("cohort_subkind") is not None:
                sub = v["cohort_subkind"]
                break
    if sub != "public":
        return ROSTER
    if membership_of(rec, later) == "private" and "reads_pair_defaulted" not in MUT:
        return ("refused", PRIVATE_REFUSED)
    return ANYONE


def _roster(W):
    r = W.get("roster") or {}
    return lambda room: r.get(room, ())


def _placement(row, W):
    return AU.place(row, _roster(W), CP._persons(W))


def _member_node(room, node, W):
    """A node whose owner is on the room's roster (the caller's owners and roster)."""
    o = (W.get("owners") or {}).get(node)
    return o is not None and o in (W.get("roster") or {}).get(room, ())


def in_room(rec, row, W):
    """A row the room holds: `audience.place` places it in the room (`targeted_room`) and it names the room. It takes in every
    kind of row placed there (content, roster, votes, acknowledgements, removals); a report filed privately with a duty
    holder is placed at `self` and is no row of the room (answer 8)."""
    p = _placement(row, W)
    return p[0] == "placed" and p[1] == "targeted_room" and row.get("room") == rec["id"]


def serves(rec, later, row, serving, W):
    """True | False | ("refused", token). Whether the node `serving` serves a row of the room to anyone who asks: only a node
    whose owner is on the roster does ("Being in an audience permits serving a row", CC 2.7.5; the audience is the roster's
    nodes, answer 7). A node that is not a member's keeps what it read for its own reading, and serves nobody, whether it
    holds the row (`W["held"]`: {node: [row ids]}) or not. `row` None: the row asked for is one the node does not hold.
    MUTATIONS read_ask_any_node (the node asked need not be a member's), serve_any_holder (a node that holds the row serves it)."""
    if "read_ask_any_node" in MUT:
        return True
    held = row is not None and row["id"] in (W.get("held") or {}).get(serving, ())
    return _member_node(rec["id"], serving, W) or (held and "serve_any_holder" in MUT)


def seated(rec, asker, W):
    """Whether the roster seats the asker: the asker's own key is on the room's roster, or the owner of the node that asks is (`_member_node`'s reading of an owner).
    The host's fact (`W["roster"]`, `W["owners"]`)."""
    roster = (W.get("roster") or {}).get(rec["id"], ())
    return asker in roster or (W.get("owners") or {}).get(asker) in roster and (W.get("owners") or {}).get(asker) is not None


def ask_row(rec, later, row, asker, serving, W):
    """The answer to a request for a row of the room, asked of the node `serving`: ("read", "on_ask") | ("read", "audience") |
    ("refused", token) | ("not_held",) (an asker the roster seats, told that a member's node holds no such row: no refusal, no token). `row` None: the row asked for is one the node does not hold.

    A row of a public room (every row `audience.place` places in the room, answer 8) is read by anyone who asks a member's node
    ("A non-member ... may read the content and the roster by asking a member's node", CC 3.2; "the only plaintext bodies at
    community scope are ... a `public` room's", CC 4.4.3.4); any other row, and every row of another reading, is read as now:
    by the keys of its audience (`audience.receives`).

    The two refusals of a request, both of the request and neither of a row (CC 3.2): a node outside the roster refuses it,
    `public_room_not_a_member_node` ("A node outside the roster serves the room's rows to nobody"); a member's node asked for
    a row that is not placed in the room refuses it, `public_room_row_not_placed`, and "gives the same answer for a row it does
    not hold", "an answer that tells a held row from an unknown one tells a stranger of a row placed elsewhere". So, in a public
    room, a row that is unplaced, placed elsewhere, or not held, asked by one outside its audience, is answered the one way by a
    member's node and the one way by any other node: it does not say which of the three it is. An asker who IS in the audience
    of a row placed elsewhere reads it as before. A room read by its roster keeps its own words (`not_placed`, `not_audience`).
    MUTATIONS read_public_no_ask (a public row is read by no one outside the audience), read_every_row (every row of the room's
    family, whatever its placement, is read by anyone), read_content_only (only the content and the roster are read on ask),
    elsewhere_told_apart (a member's node answers a held row placed elsewhere with `not_audience`), unheld_told_apart (a member's
    node answers a row it does not hold with `not_audience`), unplaced_told_apart (a member's node answers an unplaced row with the
    roster's `not_placed`), node_told_apart (a node outside the roster answers a row placed elsewhere with `not_audience`), other_audience_told_apart (a member's node tells a seated asker of a room read by its roster the row it holds for another audience is not theirs: `not_audience`), public_seated_told_not_held (a public room's member node tells a seated asker of a row it does not hold `not_held`, not `public_room_row_not_placed`)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return ("refused", rd[1])
    member = serves(rec, later, row, serving, W)
    public = rd == ANYONE

    def stranger(told_apart):
        """What a request for a row that is not the room's is answered, where the asker is outside its audience."""
        if not public:
            return ("refused", NOT_AUDIENCE)
        if member:
            return ("refused", told_apart if told_apart else NOT_PLACED)
        return ("refused", NOT_A_MEMBER)
    if row is None:
        # a member's node (a public room's, and a room read by its roster's) asked by an asker the roster SEATS for a row it does not hold says that it holds no such row, and that is no refusal (P3 of the
        # Constitution's session, 2027-01-02, CIRISConstitution#338, derived; the steward may overturn it, #328): "A member told that they are not in the audience
        # would read it as their removal", so `not_audience` is no answer to them. An asker the roster does not seat gets the one answer as before. MUTATIONS
        # seated_told_refused (as before), unseated_told_not_held (any asker)
        if member and ("unseated_told_not_held" in MUT or (seated(rec, asker, W) and "seated_told_refused" not in MUT and (not public or "public_seated_told_not_held" in MUT))): return NOT_HELD
        return stranger(NOT_AUDIENCE if "unheld_told_apart" in MUT else None)
    p = _placement(row, W)
    if p[0] != "placed":
        if not public:
            return ("refused", ROSTER_NOT_PLACED)
        return stranger(ROSTER_NOT_PLACED if "unplaced_told_apart" in MUT else None)
    inr = in_room(rec, row, W)
    if "read_every_row" in MUT:
        inr = row.get("room") == rec["id"]
    if "read_content_only" in MUT and not row["family"].startswith(("chat:", "group:")):
        inr = False
    if public and inr and "read_public_no_ask" not in MUT:
        return ("read", "on_ask") if member else ("refused", NOT_A_MEMBER)
    owners = W.get("owners") or {}
    if AU.receives(p[2], asker, CP._persons(W), owners.get(asker)):
        return ("read", "audience")
    if "elsewhere_told_apart" in MUT and public and member:
        return ("refused", NOT_AUDIENCE)
    if "node_told_apart" in MUT and public and not member:
        return ("refused", NOT_AUDIENCE)
    # ONE ANSWER (the Constitution's session, 2027-01-02, CIRISConstitution#338, derived): "A seated asker gets one answer for a row the node does not hold and for a
    # row it holds for another audience." In a room read by its roster that answer is the one for a row not held (`not_held`), so a member is not told of an
    # audience that holds the row; in a public room it is `public_room_row_not_placed` for every asker (above). MUTATION other_audience_told_apart
    if member and not public and seated(rec, asker, W) and "other_audience_told_apart" not in MUT:
        return NOT_HELD
    return stranger(None)


def may_read(rec, later, row, asker, serving, W):
    """True | False | ("refused", token): `ask_row`'s answer as a yes or no. A record whose declaration is refused is read by
    nobody, and says so (("refused", token))."""
    a = ask_row(rec, later, row, asker, serving, W)
    if a[0] == "read":
        return True
    return a if a[0] == "refused" and a[1] == PRIVATE_REFUSED else False


def pushed_to(rec, later, row, peer, lk, W):
    """What a node does with the row for a peer, the outcome of `copy_row.route`: a public room pushes to the roster's
    nodes and to no other ("nothing is pushed to a node whose owner has not joined", CC 3.2), so it is the private
    answer. MUTATION push_public_to_all (a public room's row is offered to any node that asks)."""
    rd = reads(rec, later)
    out = CP.route(row, ("peer", peer), lk, W)[0]
    if "push_public_to_all" in MUT and rd == ANYONE and out == "not_audience" and row.get("room") == rec["id"]:
        return "offer"
    return out


def acceptance_counts(rec, later, key, nodes, W):
    """Whether the joiner's acceptance counts. A private room has no such rule. A public room: "a joiner's acceptance
    counts only from a key whose occurrence sits on a node with a live federation-scope owner-binding" (CC 4.4.3.6). W:
    `nodes`: the nodes the key has an occurrence on; `bindings` {node: the owner-binding row}; `owners` {node: its live
    owner, None where the binding or the node ended}. The binding's scope is read by `audience.place`: the commons is
    the federation. MUTATIONS joiner_rule_private (the rule reaches a private room), joiner_any_node (no binding is
    read), joiner_self_binding (a binding at `self` counts), joiner_revoked (a binding that ended counts),
    joiner_rule_unread (the rule is not read at all)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return rd
    if "joiner_rule_unread" in MUT or (rd != ANYONE and "joiner_rule_private" not in MUT):
        return True
    for n in nodes:
        b = (W.get("bindings") or {}).get(n)
        live = (W.get("owners") or {}).get(n) is not None or "joiner_revoked" in MUT
        if "joiner_any_node" in MUT:
            return True
        if b is None or not live or not AU.is_owner_binding(b):
            continue
        p = AU.place(b, lambda room: (), CP._persons(W))
        if p[0] == "placed" and (p[1] == "commons" or ("joiner_self_binding" in MUT and p[1] == "self_collective")):
            return True
    return False


def _names(x):
    """A `supersedes` is one row id or a list of ids (a listing that names both of two settles them)."""
    return {x} if isinstance(x, str) else set(x or ())


def live_listings(rows, room):
    """The live listing rows of a room, sorted by id: a `community:listing` row of the room, signed while its signer held
    the duty (`duty`), not withdrawn, and named by no later listing of the room as its `supersedes` ("one live row per
    community", CC 3.1.1 `community:listing`). Two listings that neither supersedes both stand, and a later listing that
    names both settles it (answer 6): "A reader is shown each only through a regard for that very row" (CC 3.2), so nothing
    picks one. MUTATIONS listing_superseded_live (a superseded row is live), listing_withdrawn_live, listing_no_duty (a row
    signed by a key that never held the duty is live), listing_pick_one (only the first of two is live)."""
    ls = [r for r in rows if r["family"] == "community:listing" and r.get("room") == room]
    sup = set()
    for r in ls:
        sup |= _names(r.get("supersedes"))
    live = [r for r in ls
            if (r["id"] not in sup or "listing_superseded_live" in MUT)
            and (not r.get("withdrawn") or "listing_withdrawn_live" in MUT)
            and (r.get("duty") or "listing_no_duty" in MUT)]
    live.sort(key=lambda r: r["id"])
    return live[:1] if "listing_pick_one" in MUT else live


def listing_shown(rows, room, trust):
    """The ids of the live listings of the room shown to a reader whose trust set is `trust`, sorted (empty: the room is
    listed for nobody): "A node lists a room for a reader only where a key in that reader's trust set holds a positive
    `regard:room` row, placed at federation scope, on that room's listing" (CC 3.2). The regard row names a live listing row
    by its id, and shows that row only. MUTATIONS regard_outside_trust (any key's row), regard_stale (a row naming an earlier
    listing counts), regard_not_federation (a row at another scope counts), regard_negative (a negative row counts),
    regard_withdrawn (a withdrawn row counts), regard_any_room (a row about another kind of subject counts)."""
    shown = []
    every = {x["id"] for x in rows if x["family"] == "community:listing"}
    for L in live_listings(rows, room):
        for r in rows:
            if not r["family"].startswith("regard:"):
                continue
            if r["family"] != "regard:room" and "regard_any_room" not in MUT:
                continue
            if r["signer"] not in trust and "regard_outside_trust" not in MUT:
                continue
            if not r.get("positive") and "regard_negative" not in MUT:
                continue
            if r.get("withdrawn") and "regard_withdrawn" not in MUT:
                continue
            names = set(r.get("names", ()))
            if L["id"] not in names and not ("regard_stale" in MUT and names & every):
                continue
            p = AU.place(r, lambda rm: (), CP._persons({}))
            if p[0] != "placed" or (p[1] != "commons" and "regard_not_federation" not in MUT):
                continue
            shown.append(L["id"])
            break
    return shown


def is_item(rec, row, W):
    """Whether a row is an item of the room: "An item of a public room is a content row at `cohort_scope: community` with
    the room's `community_id`, authored by a member" (CC 3.2), as a private room's is (`content::answers` reads the content
    rows of members). A non-member's reply is its own federation-scope row: it "holds no seat and is no item of the
    room". Placement is `audience.place`'s. MUTATIONS item_any_signer (a non-member's row in the room counts),
    item_any_scope (a member's row at federation scope naming the room counts)."""
    p = _placement(row, W)
    if p[0] != "placed":
        return False
    member = row["signer"] in (W.get("roster") or {}).get(rec["id"], ()) or "item_any_signer" in MUT
    placed = (p[1] == "targeted_room" and row.get("room") == rec["id"]) or \
        ("item_any_scope" in MUT and rec["id"] in row.get("names", ()))
    return bool(member and placed)


def reply_shown(author, trust, reads_rooms=(), W=None):
    """Whether an outside reply (a non-member's row naming an item) is shown to a reader: "A reader is shown it only where
    its author is in the reader's trust set", and "A key enters a reader's view only through an edge of the reader's trust
    set or a seat in a room the reader reads" (CC 3.2). `reads_rooms`: the rooms the reader reads; W's roster says who is
    seated there. MUTATIONS reply_shown_to_all, reply_trust_unread (a seat in a room read is the only way in)."""
    if "reply_shown_to_all" in MUT:
        return True
    if author in trust and "reply_trust_unread" not in MUT:
        return True
    roster = (W or {}).get("roster") or {}
    return any(author in roster.get(r, ()) for r in reads_rooms)


def viewer_link(rec, later, serving_is_member, leg):
    """What a viewer's link to a live stream of a public room is (answer 1): its own request to a member's node, answered
    downstream only. "A public room's stream is signed by its publisher and is not sealed"; no grant is made to a viewer;
    "an inbound link from a non-member is closed" (CC 5.3.3.5) is said of the members' call legs. `leg`: "ask" (the viewer
    asks a node), "send" (the viewer sends media up), "relay" (the node relays the viewer's frames to anyone). Returns
    ("served_down",) | ("closed",) | ("not_asked",) (a room that is not public has no viewer with no seat).
    MUTATIONS viewer_ask_any_node (a node of an outsider answers), viewer_sends_media (a viewer's media is taken),
    viewer_relayed (a viewer's frames are relayed)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return rd
    if rd != ANYONE:
        return ("not_asked",)
    if leg == "ask":
        return ("served_down",) if serving_is_member or "viewer_ask_any_node" in MUT else ("closed",)
    if leg == "send":
        return ("served_down",) if "viewer_sends_media" in MUT else ("closed",)
    return ("served_down",) if "viewer_relayed" in MUT else ("closed",)


def holding(rec, later, holder_node, W):
    """Where a holding claim (`custody:ack`) for an item of the room is placed, and whether it counts: ("federation", True)
    | ("federation", False) | ("refused", token). "The roster's nodes hold the bytes, and the holding claims are placed at
    federation scope" (answer 2): a reader outside finds a member's node to ask by them. "There is no non-member holder of
    community bytes" stands: a claim counts only from a node whose owner is on the roster. A room that is not public places
    its claims at the room's scope, as before (`audience.place` of a claim at community scope). The claim's placement is
    `audience.place`'s. MUTATIONS holding_in_room (a public room's claims are placed at the room's scope), holding_any_node
    (a claim counts from any node)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return rd
    scope = "federation" if rd == ANYONE and "holding_in_room" not in MUT else "community"
    claim = CP.row("h", "custody:ack", signer=holder_node, scope=scope, room=rec["id"] if scope == "community" else None)
    p = _placement(claim, W)
    where = "federation" if p[0] == "placed" and p[1] == "commons" else "room"
    return where, _member_node(rec["id"], holder_node, W) or "holding_any_node" in MUT


def public_seat(rec, later, S, own, assessors=()):
    """("seat",) | ("reported", BAND_NOT_ADULT): whether the person `own` may take a seat in the room, asked on their own node.
    "A person's own node signs an acceptance of a public room's seat only where their band reads `adult` (CC 3.4.11), and their
    own declaration is enough. Where it does not, the node signs none and reports `public_seat_band_not_adult` to that person's
    own surface alone" (CC 3.4.13). "A person is placed in a band ... by that reading and by no single entry." So the seat is
    open where the reading is `adult`, at any level; "any `adult` entry" is not the rule.

    It asks ONE function, `age.public_seat_ok`, which asks `age.band_of`, and works no band out. It is not the duty seat's bar
    (`age.bars_duty_seat`: "it reads every minor entry held, and only an assured `adult` entry lifts it"): the two differ.
    The answer is a REPORT, not a refusal: "A signer that declines to sign makes no row, and nothing is refused" (CC 2.7.3).
    A room read by its roster asks nothing here. How a guardian speaks for a ward with several guardians is not read here.
    MUTATIONS seat_no_entry_ok (a person with no entry takes the seat), seat_any_adult_entry (any `adult` entry held lets the
    person in, whatever the reading), seat_private_asked (a room read by its roster asks too), seat_as_refusal (the answer is
    a refusal of a row)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return rd
    if rd != ANYONE and "seat_private_asked" not in MUT:
        return ("seat",)
    own_rows = [r for r in S.Cs if r["kind"] == "age" and r["subject"] == own]
    if AGE.public_seat_ok(S, own, assessors) \
            or ("seat_no_entry_ok" in MUT and not own_rows) \
            or ("seat_any_adult_entry" in MUT and any(r["band"] == "adult" for r in own_rows)):
        return ("seat",)
    return ("refused", BAND_NOT_ADULT) if "seat_as_refusal" in MUT else ("reported", BAND_NOT_ADULT)


def stream_grant(rec, later, rows, gid, axis, complete=True):
    """Whether a key grant stands: the private answer, `key_grant.concludes`, for every axis and every recipient. A public
    room's stream "is not sealed" and a viewer is granted no key (answer 1: "so no grant is made to a viewer, and your
    refusal of a grant to a non-member stays right"); a recipient with no seat is refused, `key_grant_recipient_not_seat`.
    MUTATION stream_viewer_granted (the seat leg is excused for axis `stream` of a public room)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return rd
    ans = KG.concludes(rows, gid, complete=complete)
    if "stream_viewer_granted" in MUT and rd == ANYONE and axis == "stream" and ans == ("concludes_nothing", KG.NOT_SEAT):
        return ("concludes", "no_seat")
    return ans


def publisher_allowed(rec, later, publisher_in_roster):
    """May a key bind a stream of a public room as its publisher: "The publisher of a stream there MUST be a member seated
    on the room's roster. A binding by a key that is not is refused, `av_binding_publisher_not_member`" (CC 5.1).
    ("allowed",) | ("refused", token). MUTATION publisher_any (no member is asked for)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return rd
    if rd != ANYONE:
        return ("not_asked",)        # a gated room has no viewer without a seat: its streams are the room's
    if publisher_in_roster or "publisher_any" in MUT:
        return ("allowed",)
    return ("refused", NOT_PUBLISHER)


def leave_forces_rotation(rec, later, who):
    """Whether a leaving forces a new key. `who`: "viewer" (leaves a stream: holds no leaf) or "member" (removed from the
    roster). "For such streams a viewer's leaving MUST NOT force rotation"; "Rotation-on-removal remains MANDATORY for every
    gated roster" (CC 5.1). A viewer of a stream of a room that is not public is no viewer: it has a seat, so it is a member.
    MUTATIONS viewer_leave_rotates, member_leave_free (a member's removal forces nothing in a public room)."""
    rd = reads(rec, later)
    if isinstance(rd, tuple):
        return rd
    if who == "viewer":
        return "viewer_leave_rotates" in MUT or rd != ANYONE
    return "member_leave_free" not in MUT or rd != ANYONE


def declaration_refused(rec, later_version=False):
    """A record's declaration: ("refused", token) | ("concludes_nothing",) | ("ok",).
    An `infrastructure` community and a designated body "MUST declare `public`"; "One that declares `private` is refused, at
    its founding and at a later version, `membership_private_refused`". A `self` room and a `family` "carry no `membership`"
    and a record of either that carries it "is refused, `membership_not_a_community`". "A later version of its record that
    states another `membership` concludes nothing", and so does a later version that states another `cohort_subkind`
    (answer 4: read from the first version only). A record that states `membership: private` and `cohort_subkind: public`
    is refused, `membership_private_refused` (answer 5). `rec` is the version read; `later_version` is True where it is not the
    founding record (`founding_membership` and `founding_subkind` are the founding record's, for the comparison). MUTATIONS
    decl_private_unread, decl_later_unread, decl_not_community_unread, decl_later_moves (a later version's other membership
    is accepted), decl_later_subkind_moves (a later version's other subkind is accepted), decl_pair_unread (the pair stands)."""
    kind, mem = rec.get("kind", "community"), rec.get("membership")
    if kind in DESIGNATED and mem == "private" and "decl_private_unread" not in MUT \
            and (not later_version or "decl_later_unread" not in MUT):
        return ("refused", PRIVATE_REFUSED)
    if kind in ("self", "family") and mem is not None and "decl_not_community_unread" not in MUT:
        return ("refused", NOT_A_COMMUNITY)
    if later_version and mem is not None and mem != (rec.get("founding_membership") or "public") \
            and "decl_later_moves" not in MUT:
        return ("concludes_nothing",)
    sub = rec.get("cohort_subkind")
    if later_version and sub is not None and sub != rec.get("founding_subkind") \
            and "decl_later_subkind_moves" not in MUT:
        return ("concludes_nothing",)
    founding_mem = rec.get("founding_membership") if later_version else mem
    founding_sub = rec.get("founding_subkind") if later_version else sub
    if founding_sub == "public" and founding_mem == "private" and "decl_pair_unread" not in MUT:
        return ("refused", PRIVATE_REFUSED)
    return ("ok",)
