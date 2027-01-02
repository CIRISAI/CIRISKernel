#!/usr/bin/env python3
"""
check_audience.py: audience.py, the placement and the audience of a row family by family (CC 3.4.5.1, CC 5.2),
over the family model's placement cells (data/family_placement.json).

    table        every family pattern of the table: a name built from it resolves to it (no other pattern ties
                 or wins), and in each cohort scope its row is placed with the scope's audience, refused, or
                 Undecided naming the family, as its cell says:
        default         a family on the default is placed in self, family, community and federation, and refused
                        `addressed`
        pinned          a family the CC table pins is placed exactly in the placements its cell names
        undecided       a family whose cell is not table data answers Undecided naming the family in every
                        scope: no default is taken (none at v1.0-rc23-pre10; the path stays for a future gap)
    cases        hand-written answers: the audience of each placement as keys; named_within; a targeted row
                 with no room; an unknown family; the copy rule (same room, same signer, signer in the audience,
                 concluded; a refused row carries nothing)

    key rows     (0.5.3) a key record or revocation whose caller presents key_room is placed by the presence of the
                 record's room, its scope word unread; with no key_room (the default) every answer is the one
                 before 0.5.3 (check_defaults)
    bundle       (0.5.3) a genesis bundle is placed at the commons (check_bundle), and a row any held bundle of the lineage
                 cites, marked by its caller, is placed there ahead of its family's cell

    Planted breaks (audience.MUT), each caught: follows_exact (a follows-same row inherits its followed row's audience), key_room_unread, key_room_any_family, key_unheld_commons,
    key_room_from_row, key_room_default_absent, producer_checked, producer_person_checked, occ_unowned_by_empty, occ_left_out_widens, occ_any_row, occ_owner_unread,
    occ_owner_person_unread, occ_owner_nodes_unread,
    key_records_widest, key_records_first_room,
    bundle_cite_unread, bundle_cite_after_cell, bundle_kept,
    undecided_defaulted, pinned_unread, named_within_unread, the copy
    rule's copy_any_carrier, copy_any_signer, copy_unconcluded, copy_off_roster and key_grant_carried, match_first,
    seats_not_within, seats_any_obj, named_within_current, history_unread and word_read (history_of), tie_first.
    copy_cross_room is not planted: a room row's carriage is bounded by its own room's roster, which already
    serves it, so a carrier of another room adds nothing observable.

    python3 -I check_audience.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import audience as AU  # noqa: E402

ROSTER = {"r1": ("a", "b", "c"), "r2": ("a", "e"), "r3": ("a", "b", "j")}
roster = lambda room: ROSTER.get(room, ())


def persons_rows():
    """The seat-model rows the cases' persons are read over: a's self roster seats a2 and seated a3, since evicted;
    t2 is a key of two persons (a's roster and x's). The crate builds its PersonsOf over the same rows."""
    import check_key_person as KP
    return [KP.found("SA", "a"), KP.add("aa2", "SA", "a2", ("a",), ("SA",)),
            KP.add("aa3", "SA", "a3", ("a", "a2"), ("aa2",)), KP.evict("ea3", "SA", "a3", ("a", "a2"), ("aa3",)),
            KP.add("at2", "SA", "t2", ("a", "a2"), ("ea3",)),
            KP.found("SX", "x"), KP.add("xt2", "SX", "t2", ("x",), ("SX",))]


def _persons_world():
    """The persons the cases read, as the seat model builds them (key-person's one persons function)."""
    import seat as ST
    CK = ST.CK
    return CK.concluded(CK.kept(persons_rows()), lambda r, P, past: ST.seat_rule(r, P, past))


person = AU.persons_over(_persons_world())
PERSON_KEYS = ("a", "a2", "a3", "t2", "x", "b", "c", "d", "e", "j", "k", "z", "M")
# the cohort scope words a generated row takes, one per placement
SCOPES = (("self", None), ("family", "r1"), ("community", "r1"), ("federation", None), ("addressed", None))


def row(i, family, scope, signer="a", room=None, named=(), names=(), concluded=True, kind=None, obj=None, to=(),
        history=None, seats=(), key_room=None, bundle_cited=False, recipient=None):
    """A row. `kind` "offer", "unseat" or "proposal", with `obj` and `to`, makes it a seat row: the keys it seats or removes
    are derived from it (audience.seats_of), never stated."""
    r = {"id": i, "family": family, "scope": scope, "signer": signer, "room": room, "named": list(named),
         "names": list(names), "concluded": concluded}
    if seats and not kind:                       # the earlier form (review scripts): a seat offer over its room
        kind, obj, to = "offer", room, seats
    if kind:
        r.update(kind=kind, obj=obj, to=list(to))
    if history:
        r["history_on_join"] = history
    if key_room is not None:
        r["key_room"] = list(key_room)
    if bundle_cited:
        r["bundle_cited"] = True
    if recipient is not None:
        r["recipient"] = recipient
    return r


def seat_row(i, kind, room, to, family="membership:invite", **kw):
    """A seat offer or unseat over `room`, naming the keys it seats or removes: by default of membership, a seat of
    the roster itself (a joiner, a removed key); ballot:moderator_acceptance seats a duty, a member only."""
    return row(i, family, "community", room=room, named=list(to), kind=kind, obj=room, to=to, **kw)


BALLOT = "ballot:moderator_acceptance"


def joins_of(w):
    """A case's joins: `joined` {room: {key: admitting row}}, `history` {room: the record's value}, `before` [[row,
    admitting row]]: the row is in the admitting row's past."""
    w = w or {}
    before = {tuple(p) for p in w.get("before", ())}
    at = w.get("at_head", {})
    return {"joined": lambda room, k: w.get("joined", {}).get(room, {}).get(k),
            "history": lambda room: w.get("history", {}).get(room),
            "past": lambda a, b: (a, b) in before,
            "at_head": lambda room, i: at.get(i, roster(room))}       # a case that states none: no member changed


def enc(a):
    if a[0] == "placed":
        return ["placed", a[1], AU.EVERYONE if a[2] == AU.EVERYONE else sorted(a[2])]
    return list(a)


P = lambda placement, keys: ["placed", placement, keys if keys == AU.EVERYONE else sorted(keys)]
REF = lambda t: ["refused", t]
UND = lambda f: ["undecided", f]
ROOM = sorted(ROSTER["r1"])

# (name, about, rows, {row: answer})
CASES = [
    ("default_room", "a chat row placed at the community: the roster and the key it names",
     [row("m", "chat:general", "community", room="r1", named=["b"])], {"m": P("targeted_room", ROOM)}),
    ("default_family", "the same family placed at a family: the family's roster",
     [row("m", "chat:general", "family", room="r1")], {"m": P("targeted_family", ROOM)}),
    ("default_self", "placed at self: the signer's own keys",
     [row("m", "chat:general", "self")], {"m": P("self_collective", ["a", "a2"])}),
    ("default_commons", "placed at the federation: everyone",
     [row("m", "chat:general", "federation")], {"m": P("commons", AU.EVERYONE)}),
    ("default_not_addressed", "a family on the default is not addressed: refused",
     [row("m", "chat:general", "addressed", named=["d"])], {"m": REF("placement_not_allowed")}),
    ("pinned_self", "device:label is pinned to self: placed there, refused at the community",
     [row("s", "device:label", "self"), row("t", "device:label", "community", room="r1")],
     {"s": P("self_collective", ["a", "a2"]), "t": REF("placement_not_allowed")}),
    ("pinned_room", "a moderator ballot is pinned to the room: refused at self",
     [row("s", "ballot:moderator", "self"), row("t", "ballot:moderator", "community", room="r1")],
     {"s": REF("placement_not_allowed"), "t": P("targeted_room", ROOM)}),
    ("pinned_addressed", "a member's census share is addressed: its audience is the keys it names and its signer",
     [row("s", "census:member:share", "addressed", named=["d"]), row("t", "census:member:share", "community", room="r1")],
     {"s": P("addressed", ["a", "d"]), "t": REF("placement_not_allowed")}),
    ("addressed_self_welcome", "a Welcome states self and names the joiner: placed addressed, held by the committer's own "
     "keys and the joiner alone (CC 5.1; \"an addressed row is, on the wire, a row that states `self` and names one recipient\")",
     [row("w", "mls:welcome", "self", named=["d"], recipient="d")], {"w": P("addressed", ["a", "a2", "d"])}),
    ("addressed_self_share", "a census share states self and names its recipient, not every key it names: self and the "
     "recipient", [row("s", "census:member:share", "self", named=["d", "x"], recipient="d"),
                   row("t", "census:share:ballot", "self", named=["x"], recipient="x")],
     {"s": P("addressed", ["a", "a2", "d"]), "t": P("addressed", ["a", "a2", "x"])}),
    ("addressed_self_no_recipient", "a row stating self of an addressed-only family that names no one recipient is refused",
     [row("w", "mls:welcome", "self", named=["d", "x"]), row("v", "census:member:share", "self")],
     {"w": REF("placement_not_allowed"), "v": REF("placement_not_allowed")}),
    ("addressed_self_keeps_self", "a family that allows self keeps self_collective, a recipient or not",
     [row("m", "chat:general", "self", named=["d"], recipient="d"), row("n", "device:label", "self", recipient="d")],
     {"m": P("self_collective", ["a", "a2", "d"]), "n": P("self_collective", ["a", "a2"])}),
    ("addressed_self_neither", "a row stating self of a family allowing neither self nor addressed is refused",
     [row("m", "ballot:moderator", "self", named=["d"], recipient="d")], {"m": REF("placement_not_allowed")}),
    ("pinned_commons", "a community listing is pinned to the commons",
     [row("s", "community:listing", "federation"), row("t", "community:listing", "family", room="r1")],
     {"s": P("commons", AU.EVERYONE), "t": REF("placement_not_allowed")}),
    ("pinned_subset", "a deferral request may be placed at self, a family or a room, not the commons",
     [row("s", "deferral:request", "federation"), row("t", "deferral:request", "family", room="r1")],
     {"s": REF("placement_not_allowed"), "t": P("targeted_family", ROOM)}),
    ("named_outside_audience", "a row at the community may name only keys within its audience: z is off the roster",
     [row("m", "chat:general", "community", room="r1", named=["z"])], {"m": REF("named_outside_audience")}),
    # a seat offer or unseat over the room: the keys a seat of the ROSTER seats or removes are within its audience
    # (ROSTER_SEAT_CASES, which wait until membership is stated); a seat of a DUTY (the moderator's acceptance)
    # seats a member at the row's own head, never an outsider (review r84)
    ("removal_names_removed_key", "the moderator's acceptance unseats c, a member at its head no longer on the "
     "roster: c is in its audience",
     [seat_row("x", "unseat", "r2", ["c"], family=BALLOT)],
     {"x": P("targeted_room", ["a", "c", "e"])}, {"at_head": {"x": ["a", "c", "e"]}}),
    ("duty_seat_outsider_refused", "the moderator's acceptance shaped as an offer to z, an outsider at its head: a "
     "duty seats a member, never an outsider, so z is held to named_within and the row is refused (review r84)",
     [seat_row("o", "offer", "r1", ["z"], family=BALLOT)], {"o": REF("named_outside_audience")}),
    ("non_roster_row_names_outsider", "a row that seats no one names z, off the roster: still refused",
     [row("m", "partner_role:member", "community", room="r1", named=["z"])], {"m": REF("named_outside_audience")}),
    ("roster_families_placed", "group:roster and membership are placed at the room (stated at d5d42bf): an offer "
     "of each seats j, who is in its audience",
     [seat_row("g", "offer", "r1", ["j"], family="group:roster"), seat_row("m", "offer", "r1", ["j"])],
     {"g": P("targeted_room", ROOM + ["j"]), "m": P("targeted_room", ROOM + ["j"])}),
    ("seats_not_person_level", "an identity:occurrence row shaped as an offer over r1 to z: a person-level row "
     "seats no key into a room's audience, so z is held to named_within (review r83, case o)",
     [row("o", "identity:occurrence", "community", room="r1", named=["z"], kind="offer", obj="r1", to=["z"])],
     {"o": REF("named_outside_audience")}),
    ("membership_acceptance_commons", "a grant's acceptance and its decline are placed outside a group: at the "
     "federation, in no room, for everyone (CC 3.1.2.1)",
     [row("ac", "membership:acceptance", "federation"), row("dc", "membership:decline", "federation")],
     {"ac": P("commons", AU.EVERYONE), "dc": P("commons", AU.EVERYONE)}),
    ("membership_other_stage_not_commons", "every other membership stage at the federation is refused: only a "
     "grant's acceptance and its decline are placed outside a group (CC 3.1.2.1)",
     [row("p", "membership:proposal", "federation"), row("w", "membership:widening", "federation"),
      row("r", "membership:removal", "federation"), row("s", "membership:resignation", "federation"),
      row("k", "membership:keeps", "federation")],
     {i: REF("placement_not_allowed") for i in "pwrsk"}),
    ("membership_acceptance_in_room", "an acceptance in a room is placed there as before",
     [row("ai", "membership:acceptance", "community", room="r1")], {"ai": P("targeted_room", ROOM)}),
    ("proposal_names_invitee", "a membership proposal over r1 by a member, to z (not a member at its head): the "
     "widening that admits z is pending, yet the members must hold the proposal to co-sign and z to accept, so z "
     "is within its audience",
     [row("pp", "membership:proposal", "community", room="r1", named=["z"], kind="proposal", obj="r1", to=["z"])],
     {"pp": P("targeted_room", ROOM + ["z"])}),
    ("proposal_only_a_seat_family", "a proposal shaped row in a chat family names z: chat is no seat family, so z "
     "is held to named_within and the row is refused",
     [row("pq", "chat:general", "community", room="r1", named=["z"], kind="proposal", obj="r1", to=["z"])],
     {"pq": REF("named_outside_audience")}),
    ("proposal_over_another_room", "a proposal over r2 placed in r1 names z: not over its own room, so z is held "
     "to named_within and the row is refused",
     [row("pr", "membership:proposal", "community", room="r1", named=["z"], kind="proposal", obj="r2", to=["z"])],
     {"pr": REF("named_outside_audience")}),
    ("seats_only_a_seat_family", "a chat row shaped as an offer over its room names j in `to`: chat is no seat "
     "family, so j is held to named_within and the row is refused (review r82, 5d)",
     [row("v", "chat:general", "community", room="r1", named=["j"], kind="offer", obj="r1", to=["j"])],
     {"v": REF("named_outside_audience")}),
    # history_on_join changes no audience (CC 4.4.3.16 as the Constitution corrected it): j, admitted to r3 by `adm`
    # after m, is SERVED m, sealed by keys it lacks: served is not readable. `full` acts only on a kept stream, the
    # caller's (history_of)
    ("history_from_join", "the record states nothing (from_join): j is served m, not keyed for it",
     [row("m", "chat:general", "community", room="r3")], {"m": P("targeted_room", ["a", "b", "j"])}, {"joined": {"r3": {"j": "adm"}}, "before": [["m", "adm"]]}),
    ("history_record_full", "the record states full: j is served m, and the room's tier still gives it no earlier "
     "key; full acts only on a kept stream",
     [row("m", "chat:general", "community", room="r3")], {"m": P("targeted_room", ["a", "b", "j"])}, {"joined": {"r3": {"j": "adm"}}, "before": [["m", "adm"]], "history": {"r3": "full"}}),
    ("history_record_from_join", "the record states from_join: j is served m, not keyed for it",
     [row("m", "chat:general", "community", room="r3")], {"m": P("targeted_room", ["a", "b", "j"])}, {"joined": {"r3": {"j": "adm"}}, "before": [["m", "adm"]], "history": {"r3": "from_join"}}),
    ("history_row_full", "the row states full, the record from_join: served alike; the row's own full is read only "
     "for a kept stream",
     [row("m", "chat:general", "community", room="r3", history="full")], {"m": P("targeted_room", ["a", "b", "j"])},
     {"joined": {"r3": {"j": "adm"}}, "before": [["m", "adm"]], "history": {"r3": "from_join"}}),
    ("history_join_concurrent", "j was admitted concurrently with m: served m",
     [row("m", "chat:general", "community", room="r3")], {"m": P("targeted_room", ["a", "b", "j"])}, {"joined": {"r3": {"j": "adm"}}, "before": []}),
    ("history_row_after_join", "m has j's admission in its past: served m",
     [row("m", "chat:general", "community", room="r3")], {"m": P("targeted_room", ["a", "b", "j"])},
     {"joined": {"r3": {"j": "adm"}}, "before": [["adm", "m"]]}),
    ("removed_later_owed_nothing", "c was removed from r2's roster after m: the roster as it stands does not list c, "
     "and c is owed nothing further",
     [row("m", "chat:general", "community", room="r2")], {"m": P("targeted_room", ["a", "e"])}),
    ("targeted_no_room", "a targeted row names its room",
     [row("m", "chat:general", "community")], {"m": REF("no_room")}),
    ("held_shut_family_placed", "preserve_request, Undecided before d5d42bf, is placed by its scope",
     [row("q", "preserve_request", "self")], {"q": P("self_collective", ["a", "a2"])}),
    # families the Constitution's placement lane stated (d103e60): undecided before it
    ("ack_placed", "an acknowledgement (act:ack) is placed by its scope: at the community, the roster",
     [row("k", "act:ack", "community", room="r1")], {"k": P("targeted_room", ROOM)}),
    ("window_not_commons", "a window row is placed at self, a family or a room, never the commons",
     [row("k", "window:open", "community", room="r1"), row("q", "window:open", "federation")],
     {"k": P("targeted_room", ROOM), "q": REF("placement_not_allowed")}),
    ("key_record_room_or_commons", "a key record is placed at a room or the commons, not at self",
     [row("k", "key:record", "federation"), row("q", "key:record", "self")],
     {"k": P("commons", AU.EVERYONE), "q": REF("placement_not_allowed")}),
    ("contribution_commons", "a contribution is pinned to the commons",
     [row("k", "contribution:person", "federation"), row("q", "contribution:person", "community", room="r1")],
     {"k": P("commons", AU.EVERYONE), "q": REF("placement_not_allowed")}),
    ("unknown_family", "a family no pattern matches is refused",
     [row("m", "nosuch:thing", "community", room="r1")], {"m": REF("family_unknown")}),
    ("most_literal_pattern", "accord:lifecycle is its own family, not accord:*",
     [row("m", "accord:lifecycle", "self"), row("n", "accord:other", "self")],
     {"m": P("self_collective", ["a", "a2"]), "n": P("self_collective", ["a", "a2"])}),
    # the copy rule (carried: the Constitution's proposal c). Carriage is of rows; served is not readable
    ("copy_same_room", "an addressed row of a, named by d's concluded row in r1: d is not its signer, so it is not "
     "carried (c.3) and stays with its addressees",
     [row("x", "census:member:share", "addressed", room="r1", named=["d"]),
      row("m", "chat:general", "community", signer="d", room="r1", names=["x"])],
     {"x": P("addressed", ["a", "d"]), "m": P("targeted_room", ["a", "b", "c", "d"])}),
    ("copy_signer_outside", "a's addressed row, named by a room row of a2 (a's person, so a carrier c.3 admits) that "
     "is not in the row's audience: the gate of CC 5.2, it carries nobody",
     [row("x", "census:member:share", "addressed", room="r1", named=["d"]),
      row("m", "chat:general", "community", signer="a2", room="r1", names=["x"])],
     {"x": P("addressed", ["a", "d"]), "m": P("targeted_room", ["a", "a2", "b", "c"])}),
    ("copy_author_carries", "the author's self row, named by its own concluded row in r1: carried to r1's roster",
     [row("s", "chat:general", "self"), row("m", "chat:general", "community", room="r1", names=["s"])],
     {"s": P("self_collective", ["a", "a2", "b", "c"]), "m": P("targeted_room", ROOM)}),
    ("copy_person_carries", "the self row named by a concluded room row of a2, a key of a's person: carried",
     [row("s", "chat:general", "self"), row("m", "chat:general", "community", signer="a2", room="r1", names=["s"])],
     {"s": P("self_collective", ["a", "a2", "b", "c"]), "m": P("targeted_room", ["a", "a2", "b", "c"])}),
    ("copy_evicted_device", "a3 was a device of a, evicted from a's key roster: person(a) is the current roster "
     "(a, a2), so a3's room row naming a's self row carries nothing",
     [row("s", "chat:general", "self"), row("m", "chat:general", "community", signer="a3", room="r1", names=["s"])],
     {"s": P("self_collective", ["a", "a2"]), "m": P("targeted_room", ["a", "a3", "b", "c"])}),
    # persons through the seat model's one persons function: t2 is a key of two persons (a's roster and x's), so it
    # counts as no person (seat.rep_of)
    ("self_row_of_a_key_of_no_person", "a self row by t2, a key of two persons: its own key, no person's keys",
     [row("s", "chat:general", "self", signer="t2")], {"s": P("self_collective", ["t2"])}),
    ("key_of_no_person_carries_nothing", "a's addressed row names t2; t2's concluded room row names it: t2 is no key "
     "of a's person, so it does not carry the row (c.3)",
     [row("x", "census:member:share", "addressed", room="r1", named=["t2"]),
      row("m", "chat:general", "community", signer="t2", room="r1", names=["x"])],
     {"x": P("addressed", ["a", "t2"]), "m": P("targeted_room", ["a", "b", "c", "t2"])}),
    ("copy_unconcluded", "a namer that does not conclude carries nobody",
     [row("s", "chat:general", "self"), row("m", "chat:general", "community", room="r1", names=["s"], concluded=False)],
     {"s": P("self_collective", ["a", "a2"]), "m": P("targeted_room", ROOM)}),
    ("copy_from_refused", "a refused namer carries nobody",
     [row("s", "chat:general", "self"), row("m", "chat:general", "community", room="r1", names=["s"], named=["z"])],
     {"s": P("self_collective", ["a", "a2"]), "m": REF("named_outside_audience")}),
    ("copy_chain", "a commons row by b names a's room row, which names a's self row: the self row reaches r1's "
     "roster by a's own row; the room row is carried only by a room row of its room, so b's commons row adds nothing",
     [row("s", "chat:general", "self"), row("m", "chat:general", "community", room="r1", names=["s"]),
      row("c", "chat:general", "federation", signer="b", room="r1", names=["m"])],
     {"s": P("self_collective", ["a", "a2", "b", "c"]), "m": P("targeted_room", ROOM), "c": P("commons", AU.EVERYONE)}),
    ("copy_not_off_roster", "a's room row in r2 names c (a member at its head, removed since) and a's self row: "
     "the self row reaches r2's current roster, not c (c.2: nothing reaches a key off the roster)",
     [row("s", "chat:general", "self"), row("m", "chat:general", "community", room="r2", named=["c"], names=["s"])],
     {"s": P("self_collective", ["a", "a2", "e"]), "m": P("targeted_room", ["a", "c", "e"])},
     {"at_head": {"m": ["a", "c", "e"]}}),
    ("key_grant_never_carried", "a key grant of a, at self, named by a's own room row: a key grant is never "
     "carried; it is served per its own placement (here a's keys and the key it names) and opened only by that key",
     [row("k", "key_grant:content", "self", named=["d"]),
      row("m", "chat:general", "community", room="r1", names=["k"])],
     {"k": P("self_collective", ["a", "a2", "d"]), "m": P("targeted_room", ROOM)}),
    # the joiner (review r79, leak.py): served the room's rows as they stand, sealed by keys it lacks
    ("copy_reply_from_join", "j joined r3 after m0 and m1; b's reply d names m1, which names m0: j is served all "
     "three, as a current member, and holds the older two as ciphertext",
     [row("m0", "chat:general", "community", room="r3"),
      row("m1", "chat:general", "community", signer="b", room="r3", names=["m0"]),
      row("d", "chat:general", "community", signer="b", room="r3", names=["m1"])],
     {"m0": P("targeted_room", ["a", "b", "j"]), "m1": P("targeted_room", ["a", "b", "j"]), "d": P("targeted_room", ["a", "b", "j"])},
     {"joined": {"r3": {"j": "adm"}}, "before": [["m0", "adm"], ["m1", "adm"], ["m0", "m1"], ["m0", "d"], ["m1", "d"],
                                                 ["adm", "d"]]}),
    ("copy_admission_from_join", "j's admission names m1, which names m0: j holds the rows its admission names",
     [row("m0", "chat:general", "community", room="r3"),
      row("m1", "chat:general", "community", signer="b", room="r3", names=["m0"]),
      dict(row("adm", "chat:general", "community", room="r3", named=["j"]), names=["m1"])],
     {"m0": P("targeted_room", ["a", "b", "j"]), "m1": P("targeted_room", ["a", "b", "j"]), "adm": P("targeted_room", ["a", "b", "j"])},
     {"joined": {"r3": {"j": "adm"}}, "before": [["m0", "adm"], ["m1", "adm"], ["m0", "m1"]]}),
    ("copy_removed_key", "the removal of c names its head g1: c gets the removal alone",
     [row("g0", "chat:general", "community", signer="e", room="r2"),
      row("g1", "chat:general", "community", room="r2", names=["g0"]),
      dict(seat_row("x", "unseat", "r2", ["c"], family=BALLOT), names=["g1"])],
     {"g0": P("targeted_room", ["a", "e"]), "g1": P("targeted_room", ["a", "e"]), "x": P("targeted_room", ["a", "c", "e"])},
     {"at_head": {"x": ["a", "c", "e"]}}),
    # review r79 (named.py): named_within is read at the row's own head
    ("named_at_own_head", "a names c while c sat in r2; c is removed later: the row stays placed (placement is "
     "monotone), and is owed the current roster and the key it names",
     [row("m", "chat:general", "community", room="r2", named=["c"])], {"m": P("targeted_room", ["a", "c", "e"])},
     {"at_head": {"m": ["a", "c", "e"]}}),
    ("named_outsider_joins_later", "a row naming j before j sat in r3 stays refused after j joins",
     [row("m", "chat:general", "community", room="r3", named=["j"])], {"m": REF("named_outside_audience")},
     {"at_head": {"m": ["a", "b"]}}),
]

# key rows (0.5.3, audience.py rule 5; CC 3.1.3): the caller presents `key_room`, the presence of the record's `room`
# (a revocation: of the revoked key's record), and the scope word is not read. A key record names its own key (`sub`,
# attesting = attested), its signer. The record states no cohort_scope: its rows here carry the empty scope word
KEY_CASES = [
    ("key_record_no_room_commons", "a key record that carries no room: placed at the commons (federation scope)",
     [row("k", "key:record", "", signer="k", named=["k"], key_room=("absent",))], {"k": P("commons", AU.EVERYONE)}),
    ("key_record_scope_word_not_read", "a key record presenting no room and stating the word self: the selector is "
     "the presence of room, not a scope word: the commons",
     [row("k", "key:record", "self", signer="k", named=["k"], key_room=("absent",))], {"k": P("commons", AU.EVERYONE)}),
    ("room_key_record_in_its_room", "a room key's record, for r1, by a member's room key b: placed in r1 (the row's "
     "own `room`, community_id, is absent: the record's `room` is read)",
     [row("k", "key:record", "", signer="b", named=["b"], key_room=("room", "r1"))], {"k": P("targeted_room", ROOM)}),
    ("room_key_record_at_a_room_scope_word", "a room key's record stating the word federation: placed in its room",
     [row("k", "key:record", "federation", signer="b", named=["b"], key_room=("room", "r1"))],
     {"k": P("targeted_room", ROOM)}),
    ("room_key_record_of_a_non_member", "a room key's record for r1 by j, a key off r1's roster at the record's own "
     "head: it names only its own key, its producer, which the named-party check does not reach (ruled 2026-11-30, "
     "CC 2.1, CC 3.1.3.2): placed in r1, served to r1's audience and j",
     [row("k", "key:record", "", signer="j", named=["j"], key_room=("room", "r1"))],
     {"k": P("targeted_room", ROOM + ["j"])}),
    ("room_key_record_naming_another", "the same record also naming z, a party off the roster at its head: the check "
     "reads z: refused",
     [row("k", "key:record", "", signer="j", named=["j", "z"], key_room=("room", "r1"))],
     {"k": REF("named_outside_audience")}),
    ("key_revocation_of_a_room_key", "a revocation of b's room key, whose record is placed in r1: placed in r1",
     [row("v", "key:revocation", "", signer="a", named=["b"], key_room=("room", "r1"))],
     {"v": P("targeted_room", ROOM)}),
    ("key_revocation_of_a_key", "a revocation of a key whose record carries no room: the commons",
     [row("v", "key:revocation", "", signer="a", named=["d"], key_room=("absent",))], {"v": P("commons", AU.EVERYONE)}),
    ("key_revocation_record_not_held", "a revocation whose revoked key's record is not held: where it is placed is "
     "not known: refused follows_not_held until the record is held",
     [row("v", "key:revocation", "", signer="a", named=["d"], key_room=("not_held",))], {"v": REF("follows_not_held")}),
    ("key_revocation_of_a_key_in_two_rooms", "a revocation of a key whose held records name two different rooms: "
     "refused follows_ambiguous (a room key MUST NOT be used in a second room)",
     [row("v", "key:revocation", "", signer="a", named=["b"], key_room=("two_rooms",))],
     {"v": REF("follows_ambiguous")}),
    ("key_room_on_another_family", "a chat row presenting key_room: not a key family, so it is not read; placed by "
     "its scope",
     [row("m", "chat:general", "community", room="r1", key_room=("absent",))], {"m": P("targeted_room", ROOM)}),
    ("key_record_no_key_room_by_scope", "a key record presenting no key_room (the default): placed by its scope word, "
     "as before 0.5.3: refused where it states none",
     [row("k", "key:record", "", signer="k", named=["k"])], {"k": REF("scope_unknown")}),
]


# rows a held genesis bundle of the lineage cites, the one in force or a superseded one (0.5.3, audience.py rule 6;
# CC 5.4.6; ruled 2026-11-30): marked by the caller, served to anyone ahead of the family's cell
BUNDLE_CASES = [
    ("bundle_holder_key_record", "a holder's key record the bundle in force cites, presented with no scope: the "
     "commons", [row("k", "key:record", "", signer="h", named=["h"], bundle_cited=True)],
     {"k": P("commons", AU.EVERYONE)}),
    ("bundle_seat_binding_at_self", "a seat's binding (an ownership row) placed at self, cited by the bundle in "
     "force: the commons, served to anyone",
     [row("o", "ownership:owner:node:v1", "self", named=["n"], bundle_cited=True)], {"o": P("commons", AU.EVERYONE)}),
    ("bundle_room_key_record", "a cited key record presenting a room in key_room: the bundle's cite decides first: "
     "the commons", [row("k", "key:record", "", signer="b", named=["b"], key_room=("room", "r1"), bundle_cited=True)],
     {"k": P("commons", AU.EVERYONE)}),
    ("bundle_cite_ahead_of_cell", "a cited row of a family whose cell takes self only (device:label): the cite is "
     "read ahead of the cell (the ruling's order), so its stated federation, which the cell refuses, is not read: the "
     "commons",
     [row("d", "device:label", "federation", bundle_cited=True)], {"d": P("commons", AU.EVERYONE)}),
    ("bundle_cite_unknown_family", "a cited row of a family no pattern matches: still refused",
     [row("x", "nosuch:thing", "federation", bundle_cited=True)], {"x": REF("family_unknown")}),
    ("bundle_superseded_cite", "a former holder's key record that only a superseded bundle the node holds cites: "
     "still public (a verifier follows prev back to the first bundle): the commons",
     [row("k", "key:record", "", signer="h0", named=["h0"], bundle_cited=True)], {"k": P("commons", AU.EVERYONE)}),
    ("bundle_uncited_binding", "the same binding cited by no held bundle (the default): placed at self",
     [row("o", "ownership:owner:node:v1", "self", named=["n"])], {"o": P("self_collective", ["a", "a2", "n"])}),
]


# an identity occurrence follows its bindings (0.5.4, audience.py rule 7; CC 5.4.6): (name, about, the owner the
# caller gives: UNOWNED or the live owner-binding rows, whether the table is the synthetic one where the ownership
# cell is undecided, the answer). A binding is signed by the node key it binds (its `sub`); k is the node, e and j two
# more nodes. The persons are the case table's (a's self roster seats a2)
OWN = "ownership:owner:node:v1"
B = lambda i, scope, room=None, signer="k": row(i, OWN, scope, signer=signer, room=room)
OCC_SYNTH = {"ownership:{relation}:{target_kind}:{version}": {"family": "ownership:{relation}:{target_kind}:{version}",
                                                             "allowed": None, "undecided": "gap: synthetic"}}
C = lambda *cs: ("cohorts", frozenset((p, AU.EVERYONE if k == AU.EVERYONE else frozenset(k)) for p, k in cs))
SELF_K = ("self_collective", AU.place(B("x", "self"), roster, person)[2])
OCCURRENCE = [
    ("occ_unowned", "a node known to have no owner: the commons", AU.UNOWNED, False, ("unowned",)),
    ("occ_no_binding_held", "an owned node whose binding is not held yet: no placement known, served to no one "
     "(never the commons)", [], False, C() + ([],)),
    ("occ_bound_at_self", "a node bound at self: the binding's own audience", [B("b1", "self")], False,
     C(SELF_K) + ([],)),
    ("occ_resigned_and_announced", "bound at self, re-signed in r1 and announced at the federation: three cohorts",
     [B("b1", "self"), B("b2", "community", room="r1"), B("b3", "federation")], False,
     C(SELF_K, ("targeted_room", ["a", "b", "c", "k"]), ("commons", AU.EVERYONE)) + ([],)),
    ("occ_person_union", "a person's own occurrence: the union over the bindings of every node the person owns (k at "
     "self, e re-signed in r2)", [B("b1", "self"), B("b4", "community", room="r2", signer="e")], False,
     C(SELF_K, ("targeted_room", ["a", "e"])) + ([],)),
    ("occ_seat_places_no_device", "a is seated in r1, its node bound at self only: the occurrence is not placed in "
     "r1 (a seat in a room places no device there)", [B("b1", "self")], False, C(SELF_K) + ([],)),
    ("occ_refused_binding_left_out", "one binding refused (a family scope with no room) and one at self: placed at "
     "self, the refused one left out, never a wider default",
     [B("b1", "self"), B("b5", "family")], False, C(SELF_K) + ([["b5", ["refused", "no_room"]]],)),
    ("occ_every_binding_refused", "every binding refused: no placement known, not the commons",
     [B("b5", "family")], False, C() + ([["b5", ["refused", "no_room"]]],)),
    ("occ_not_a_binding", "a chat row passed as a binding places nothing",
     [row("m", "chat:general", "federation"), B("b1", "self")], False,
     C(SELF_K) + ([["m", ["refused", "placement_not_allowed"]]],)),
    ("occ_undecided_binding", "over a synthetic table where the ownership cell is undecided: each binding is left "
     "out undecided and contributes nothing",
     [B("b1", "self"), B("b3", "federation")], True,
     C() + ([["b1", ["undecided", "ownership:{relation}:{target_kind}:{version}"]],
             ["b3", ["undecided", "ownership:{relation}:{target_kind}:{version}"]]],)),
]


# the owner's self (ruled 2026-11-30): the nodes each key owns, as the caller gives them from seat.nodes_of. a owns k
# and e; t2 (a key of no person) owns j
NODES = {"a": ["k", "e"], "t2": ["j"]}
nodes = lambda k: frozenset(NODES.get(k, ()))
BO = lambda i, scope, o, room=None, signer="k": dict(B(i, scope, room=room, signer=signer), binding_owner=o)
OWNER_SELF = [
    ("occ_self_is_the_owners_self", "k's binding at self, authored by a2 (a key of a's person): the owner's self, a's "
     "live keys (a, a2) and every node a owns (k, e)", [BO("b1", "self", "a2")],
     C(("self_collective", ["a", "a2", "e", "k"])) + ([],)),
    ("occ_owner_of_no_person", "k's binding at self authored by t2, a key of no person: t2 and the nodes t2 owns (j)",
     [BO("b1", "self", "t2")], C(("self_collective", ["j", "k", "t2"])) + ([],)),
    ("occ_owner_not_presented", "the same binding with no author presented: place's own audience, narrower, never "
     "wider", [B("b1", "self")], C(SELF_K) + ([],)),
    ("occ_owner_at_a_room", "a binding re-signed in r1 by its owner: the room's audience; the owner's self widens "
     "only a binding at self", [BO("b2", "community", "a2", room="r1")],
     C(("targeted_room", ["a", "b", "c", "k"])) + ([],)),
]


def occ_enc(a):
    if a[0] == "unowned":
        return ["unowned"]
    return ["cohorts", sorted([p, AU.EVERYONE if k == AU.EVERYONE else sorted(k)] for p, k in a[1]), a[2]]


def check_occurrence():
    problems = []
    for name, _, owner, synth, want in OCCURRENCE + [(n, ab, o, False, w) for n, ab, o, w in OWNER_SELF]:
        got = AU.place_occurrence(owner, roster, person, joins_of(None), OCC_SYNTH if synth else None, nodes)
        if occ_enc(got) != occ_enc(want):
            problems.append("occurrence: %s gives %s, want %s" % (name, occ_enc(got), occ_enc(want)))
    # who it is served to: everyone where unowned, the union of the cohorts, nobody where none is known
    for owner, want in ((AU.UNOWNED, AU.EVERYONE), ([], frozenset()),
                        ([B("b1", "self"), B("b2", "community", room="r1")], SELF_K[1] | {"a", "b", "c", "k"})):
        got = AU.occurrence_served(AU.place_occurrence(owner, roster, person, joins_of(None)))
        if got != want:
            problems.append("occurrence: served %s, want %s" % (got, want))
    return problems


# an in-room owner binding (0.6.10; persist K21; CC 3.1.3.2: a node's room key "is a key owned in the room by a member's
# room key, through the in-room owner-binding", and is "neither a voice nor a member"; CC 3.2 "The owner of a room key": the
# owner signs the binding under its room key). The binding names the key it owns, which is no member of the room: the owned
# key is within its audience (never held to named_within), and only that key. r1's members are a, b, c; n is a node room key
OWNED_CASES = [
    ("in_room_binding_owns_a_non_member", "an in-room owner binding signed by a (the owner's room key) names the node room "
     "key n it owns, which is no member of r1: n is within its audience, so it is placed, the roster and n",
     [dict(row("o", OWN, "community", room="r1", named=["n"]), owned_key="n")], {"o": P("targeted_room", ROOM + ["n"])}),
    ("in_room_binding_names_no_other_outsider", "the same binding naming another outsider z beside the key it owns: z is "
     "held to named_within, and the row is refused",
     [dict(row("o", OWN, "community", room="r1", named=["n", "z"]), owned_key="n")],
     {"o": REF("named_outside_audience")}),
    ("owned_key_only_for_an_owner_binding", "a chat row that presents an owned key is no binding: n is held to named_within, "
     "and the row is refused",
     [dict(row("m", "chat:general", "community", room="r1", named=["n"]), owned_key="n")],
     {"m": REF("named_outside_audience")}),
    ("owner_binding_no_owned_key_presented", "an owner binding that presents no owned key is read as before: n is held to "
     "named_within, and the row is refused",
     [row("o", OWN, "community", room="r1", named=["n"])], {"o": REF("named_outside_audience")}),
]


# the producer written as its person (0.5.4, ruled 2026-11-30): a row naming the person its signer counts as names
# its producer, outside the named-party check. At m's head r1's members are b and c only (a is not one)
PRODUCER_CASES = [
    ("producer_named_as_its_person", "a2, a key of a's person, names a in r1, a off the roster at the row's head: a "
     "is its producer's person, not read by the check: placed",
     [row("m", "chat:general", "community", signer="a2", room="r1", named=["a"])],
     {"m": P("targeted_room", ["a", "a2", "b", "c"])}, {"at_head": {"m": ["b", "c"]}}),
    ("another_signer_names_that_person", "b names a, off the roster at the row's head: a is a party, refused",
     [row("m", "chat:general", "community", signer="b", room="r1", named=["a"])],
     {"m": REF("named_outside_audience")}, {"at_head": {"m": ["b", "c"]}}),
    ("key_of_no_person_names_a_person", "t2, a key of two persons (no person), names a: a is a party, refused",
     [row("m", "chat:general", "community", signer="t2", room="r1", named=["a"])],
     {"m": REF("named_outside_audience")}, {"at_head": {"m": ["b", "c"]}}),
]


def check_bundle():
    """bundle(): a genesis bundle is placed at the commons."""
    return [] if AU.bundle() == ("placed", "commons", AU.EVERYONE) else ["bundle: %s" % (AU.bundle(),)]


# key_room_of_records: the store's reading behind a revocation's key_room over the held records of the revoked key
# (ruled 2026-11-30): (each record's room, the answer)
KEY_RECORDS = [([], ["not_held"]), ([None], ["absent"]), ([None, None], ["absent"]), (["r1"], ["room", "r1"]),
               ([None, "r1"], ["room", "r1"]), (["r1", None], ["room", "r1"]), (["r1", "r1"], ["room", "r1"]),
               (["r1", "r2"], ["two_rooms"]), ([None, "r2", "r1"], ["two_rooms"])]


def check_key_records():
    return ["key_records: %s gives %s, want %s" % (rs, AU.key_room_of_records(rs), w) for rs, w in KEY_RECORDS
            if list(AU.key_room_of_records(rs)) != w]


def check_defaults():
    """The default keeps every answer: each case of the case table before 0.5.3 (every case but KEY_CASES), its rows
    given `key_room` None explicitly, answers as it does with no `key_room` at all; and no such row presents one."""
    problems = []
    for name, _, rows, want, *w in cases_now():
        if name in {c[0] for c in KEY_CASES + BUNDLE_CASES + PRODUCER_CASES}:
            continue
        if any("key_room" in r or "bundle_cited" in r for r in rows):
            problems.append("defaults: %s presents key_room or bundle_cited" % name)
        j = joins_of(w[0] if w else None)
        bare = {i: enc(a) for i, a in AU.audiences(rows, roster, person, j).items()}
        none = {i: enc(a) for i, a in
                AU.audiences([dict(r, key_room=None, bundle_cited=False) for r in rows], roster, person, j).items()}
        if bare != none:
            problems.append("defaults: %s moves with key_room None" % name)
    return problems


# the seats of the ROSTER itself (membership, group:roster): placed once the Constitution states their cells; until
# then they answer Undecided and these cases wait (cases_now)
ROSTER_SEAT_FAMILY = "membership:{stage}"
ROSTER_SEAT_CASES = [
    ("admission_names_joiner", "a pending admission of j at the room names j, who is not on the roster yet: j is "
     "in its audience",
     [seat_row("v", "offer", "r1", ["j"], concluded=False)], {"v": P("targeted_room", ROOM + ["j"])}),
    ("seat_row_names_outsider", "the same admission also names z, a key it does not seat: refused",
     [dict(seat_row("v", "offer", "r1", ["j"]), named=["j", "z"])], {"v": REF("named_outside_audience")}),
    ("copy_unaccepted_outsider", "a concluded offer to z, never accepted, names its head h1: z gets the offer alone",
     [row("h0", "chat:general", "community", signer="c", room="r1"),
      row("h1", "chat:general", "community", signer="b", room="r1", names=["h0"]),
      dict(seat_row("o", "offer", "r1", ["z"]), names=["h1"])],
     {"h0": P("targeted_room", ROOM), "h1": P("targeted_room", ROOM), "o": P("targeted_room", ROOM + ["z"])}),
]

# seats_of over each kind of row: (row, the keys it seats). It reads no placement, so it runs at every pin
SEATS = [
    (seat_row("v", "offer", "r1", ["j"]), ["j"]),
    (seat_row("x", "unseat", "r1", ["c"], family="group:roster"), ["c"]),
    (seat_row("b", "offer", "r1", ["j"], family=BALLOT), ["j"]),
    (row("v", "membership:invite", "community", room="r1", named=["j"], kind="offer", obj="r9", to=["j"]), []),
    (row("v", "chat:general", "community", room="r1", named=["j"], kind="offer", obj="r1", to=["j"]), []),
    (row("v", "identity:occurrence", "community", room="r1", named=["j"], kind="offer", obj="r1", to=["j"]), []),
    (row("v", "membership:invite", "community", room="r1", named=["j"]), []),
]


def check_seats():
    problems = []
    for r, want in SEATS:
        got = sorted(AU.seats_of(r))
        if got != want:
            problems.append("seats: %s %s %s gives %s, want %s" % (r["family"], r.get("kind"), r.get("obj"), got, want))
    return problems


# family names that tie: two patterns matching one name with as many literal segments; a synthetic table, since
# the pinned table has none (tools/family_placement.py refuses one). (families, name, the answer of family_of)
TIES = [
    (["x:{a}", "{b}:y"], "x:y", AU.AMBIGUOUS),
    (["x:{a}", "{b}:y"], "x:z", "x:{a}"),
    (["x:*", "x:{a}"], "x:y", AU.AMBIGUOUS),
    (["x:*", "x:y"], "x:y", "x:y"),
    (["x:*", "x:{a}"], "x:y:z", "x:*"),
]

# (planted breaks switched on together, the case that catches them). The copy rule's three gates are planted with
# its bound lifted (copy_unbounded): under the bound they are not observable
PLANTS = [(("leaf_unread",), "membership_other_stage_not_commons"), (("leaf_any_placement",), "proposal_names_invitee"),
          (("undecided_defaulted",), "undecided"), (("pinned_unread",), "pinned_self"),
          (("addressed_self_refused",), "addressed_self_welcome"), (("recipient_unread",), "addressed_self_welcome"),
          (("any_family_addressed",), "addressed_self_neither"),
          (("named_within_unread",), "named_outside_audience"),
          (("copy_any_carrier",), "copy_same_room"), (("copy_any_signer",), "copy_signer_outside"),
          (("copy_unconcluded",), "copy_unconcluded"), (("copy_off_roster",), "copy_not_off_roster"),
          (("key_grant_carried",), "key_grant_never_carried"),
          (("match_first",), "table"), (("seats_not_within",), "admission_names_joiner"),
          (("seats_any_obj",), "seats"), (("duty_seats_outsider",), "duty_seat_outsider_refused"),
          (("seats_any_family",), "seats_only_a_seat_family"), (("proposal_not_named",), "proposal_names_invitee"),
          (("seats_person_level",), "seats_not_person_level"),
          (("named_within_current",), "named_at_own_head"),
          (("history_unread",), "history"), (("word_read",), "history"),
          (("tie_first",), "ties"), (("follows_unread",), "follow"), (("follows_exact",), "custody_receipt_by_a_named_outsider"),
          (("follows_untracked",), "custody_receipt_follows_carriage"), (("narrower_by_keys",), "follow"),
          (("follows_any_ref",), "custody_by_cites_is_not_named"),
          (("cites_any_family",), "duty_cites_its_permission_and_more"),
          (("binding_by_purpose",), "recogniser"),
          (("no_person_is_anyone",), "key_of_no_person_carries_nothing"),
          (("follows_unconcluded",), "custody_follows_an_unconcluded_row"),
          (("key_room_unread",), "key_record_no_room_commons"),
          (("key_room_any_family",), "key_room_on_another_family"),
          (("key_unheld_commons",), "key_revocation_record_not_held"),
          (("key_room_from_row",), "room_key_record_in_its_room"),
          (("key_room_default_absent",), "key_record_room_or_commons"),
          (("producer_checked",), "room_key_record_of_a_non_member"),
          (("producer_person_checked",), "producer_named_as_its_person"),
          (("occ_unowned_by_empty",), "occurrence"), (("occ_left_out_widens",), "occurrence"),
          (("occ_any_row",), "occurrence"), (("occ_owner_unread",), "occurrence"),
          (("occ_owner_person_unread",), "occurrence"), (("occ_owner_nodes_unread",), "occurrence"),
          (("key_records_widest",), "key_records"), (("key_records_first_room",), "key_records"),
          (("bundle_cite_unread",), "bundle_seat_binding_at_self"),
          (("bundle_cite_after_cell",), "bundle_cite_ahead_of_cell"),
          (("bundle_kept",), "bundle"),
          (("owned_unread",), "in_room_binding_owns_a_non_member"),
          (("owned_any_row",), "owned_key_only_for_an_owner_binding"),
          (("owned_all_named",), "in_room_binding_names_no_other_outsider")]


def generated():
    """Every family pattern in every cohort scope: (pattern, name, scope, room, answer)."""
    out = []
    for p in sorted(AU.FAMILIES):
        name = AU.instance(p)
        for scope, room in SCOPES:
            r = row("x", name, scope, room=room, named=["b"] if room else [])
            heads = dict(AU.NO_JOINS, at_head=lambda rm, i: roster(rm))     # the generated rows: no member changes
            out.append((p, name, scope, room, enc(AU.place(r, roster, person, heads))))
    return out


# regard:{subject_kind} (a reader's weight at self, a vouch at federation), new at d103e60. The table states it at the
# four scopes of the default (a cc-table cell naming all four), so it is placed at a family and a room too. Its cases
# run once the pinned table holds it.
REGARD = "regard:{subject_kind}"
REGARD_CASES = [
    ("regard_self", "a regard placed at self: the reader's own weight, its own keys",
     [row("g", "regard:person", "self")], {"g": P("self_collective", ["a", "a2"])}),
    ("regard_federation", "a regard placed at the federation: a vouch, for everyone",
     [row("g", "regard:person", "federation")], {"g": P("commons", AU.EVERYONE)}),
    ("regard_in_a_room", "the table states regard at a family and a room as well: placed there, the roster",
     [row("g", "regard:person", "community", room="r1"), row("h", "regard:person", "family", room="r1")],
     {"g": P("targeted_room", ROOM), "h": P("targeted_family", ROOM)}),
    ("regard_not_addressed", "regard is not addressed",
     [row("g", "regard:person", "addressed", named=["d"])], {"g": REF("placement_not_allowed")}),
]


# the owner-binding recogniser (CC 3.2; the Constitution's ruling for 0.5.1: the family alone): (row, a binding)
RECOGNISER = [
    ("an ownership row of a node", row("o", "ownership:responsible_party:node:v1", "self"), True),
    ("an ownership row of an agent", row("o", "ownership:responsible_party:agent:v1", "self"), True),
    ("a self:delegates_to row carrying the binding's purpose",
     dict(row("dl", "self:delegates_to", "self"), purpose="owner_binding"), False),
    ("a self:delegates_to row with no purpose", row("dl", "self:delegates_to", "self"), False),
]


def check_recogniser():
    """seat.owner_binding (through audience.is_owner_binding) over RECOGNISER."""
    return ["recogniser: %s: got %s" % (name, not want) for name, r, want in RECOGNISER
            if bool(AU.is_owner_binding(r)) != want]


def check_derivation():
    """tools/family_placement.py reads a cell pinned to a set of placements apart, self and federation (the CC
    table's words self_collective and commons), as exactly that set, in the table's order."""
    sys.path.insert(0, os.path.join(AU.ROOT, "tools"))
    import family_placement as FP
    problems = []
    cell = lambda v, **kw: {"placement": dict({"value": v, "source": "cc-table"}, **kw)}
    for v, want in ((["commons", "self_collective"], (["self_collective", "commons"], None)),
                    ("commons", (["commons"], None)),
                    (["self_collective", "nowhere"], (None, "cc-table: ['self_collective', 'nowhere']"))):
        if FP.placement_of(cell(v)) != want:
            problems.append("derivation: %s gives %s" % (v, FP.placement_of(cell(v))))
    if FP.placement_of(cell(None, rule="default")) != (list(AU.PLACEMENTS[:4]), None):
        problems.append("derivation: the default")
    # a code-sourced cell is never table data, even where its words are all placement words (the Constitution's
    # ruling: community:listing, group:roster and membership stay Undecided until the text states them)
    code = {"placement": {"value": ["targeted_family", "targeted_room"], "source": "code-v61",
                          "closed": "targeted_family | targeted_room"}}
    if FP.placement_of(code)[0] is not None:
        problems.append("derivation: a code-sourced cell is read as table data")
    # the generator refuses a table whose patterns tie on a name, and finds no tie in the pinned one
    if not FP.ties(["x:{a}", "{b}:y"]) or not FP.ties(["x:*", "x:{a}"]) or FP.ties(["x:*", "x:y"]):
        problems.append("derivation: the tie check")
    if set(AU.CITES_CLASS) != {f for f, r in AU.FOLLOWS_REF.items() if r == "cites"} or \
            not all(k is None or any(c == k for c in AU.CITED_AS.values()) for k in AU.CITES_CLASS.values()):
        problems.append("derivation: a cites class has no family in the table")
    import seat as ST
    if ST.OWNER_BINDING_FAMILY not in AU.FAMILIES:
        problems.append("derivation: the owner binding's family %s is not in the table" % ST.OWNER_BINDING_FAMILY)
    if ST.OWNER_BINDING_FAMILY in AU.FOLLOWS or ST.OWNER_BINDING_FAMILY in AU.FOLLOWS_REF:
        problems.append("derivation: the owner binding %s follows a row" % ST.OWNER_BINDING_FAMILY)
    if set(AU.FOLLOWS) != set(AU.FOLLOWS_REF):
        problems.append("derivation: the follows families %s have references %s" % (sorted(AU.FOLLOWS), sorted(AU.FOLLOWS_REF)))
    if AU.KEY_GRANT not in AU.FAMILIES:
        problems.append("derivation: the key grant family %s is not in the table" % AU.KEY_GRANT)
    if AU.SEAT_FAMILIES != {"ballot:moderator_acceptance", "group:roster", "membership:{stage}"}:
        problems.append("derivation: the seat families are %s" % sorted(AU.SEAT_FAMILIES))
    if FP.ties(list(AU.FAMILIES)):
        problems.append("derivation: the pinned table ties: %s" % FP.ties(list(AU.FAMILIES))[:3])
    return problems


# follow, the rule of a `follows` family, over answers stated directly (it reads no table, so it runs at every pin):
# (does the row name the row it follows, the row's own answer, the followed row's answer or None, rule, the result)
RM = ("placed", "targeted_room", frozenset("abc"))
FOLLOW = [
    (True, RM, RM, "same", RM),
    (True, RM, ("placed", "targeted_family", frozenset("abc")), "same", ("refused", "follows_mismatch")),
    (True, RM, ("placed", "targeted_room", frozenset("ae")), "same", ("refused", "follows_wider")),
    # same: the follower inherits the followed row's audience where its own lies within it (K16/K17)
    (True, RM, ("placed", "targeted_room", frozenset("abcd")), "same", ("placed", "targeted_room", frozenset("abcd"))),
    (True, ("placed", "targeted_room", frozenset("ab")), RM, "same", RM),
    (True, ("placed", "commons", AU.EVERYONE), RM, "same", ("refused", "follows_mismatch")),
    (True, ("placed", "commons", AU.EVERYONE), ("placed", "commons", AU.EVERYONE), "same", ("placed", "commons", AU.EVERYONE)),
    (True, ("placed", "self_collective", frozenset({"a", "a2"})), ("placed", "targeted_room", frozenset({"a", "a2", "b", "c"})),
     "narrower", ("placed", "self_collective", frozenset({"a", "a2"}))),
    (True, ("placed", "commons", AU.EVERYONE), RM, "narrower", ("refused", "follows_wider")),
    (True, RM, ("placed", "commons", AU.EVERYONE), "narrower", RM),
    (True, RM, ("refused", "named_outside_audience"), "same", ("refused", "follows_unplaced")),
    (True, RM, None, "same", ("refused", "follows_not_held")),
    # narrower is over persons: a's device a2 is off r1's roster, and a is on it, so a duty at self is within
    (True, ("placed", "self_collective", frozenset({"a", "a2"})), RM, "narrower",
     ("placed", "self_collective", frozenset({"a", "a2"}))),
    (True, ("placed", "self_collective", frozenset({"d"})), RM, "narrower", ("refused", "follows_wider")),
    (False, RM, RM, "same", ("refused", "follows_not_named")),
    (True, ("refused", "no_room"), RM, "same", ("refused", "no_room")),
]


def check_follow():
    problems = []
    for named, own, fol, rule, want in FOLLOW:
        r = row("f", "custody:blob", "community", room="r1")
        if named:
            r["evidence"] = "t"
        got = AU.follow(r, own, fol, rule, person)
        if got != want:
            problems.append("follow: %s %s against %s gives %s, want %s" % (rule, own, fol, got, want))
    return problems


# a follows family placed at the scope of the row it follows (the next table states custody, duty and stream:head
# with `follows`): these run once the pinned table carries the marker
FOLLOWS_CASES = [
    ("custody_follows_its_content", "a custody row of a blob in r1 follows the blob's own scope: placed with it",
     [row("b", "file:blob", "community", room="r1"),
      dict(row("c", "custody:blob", "community", room="r1", names=["b"]), evidence="b")],
     {"b": P("targeted_room", ROOM), "c": P("targeted_room", ROOM)}),
    ("custody_follows_an_unconcluded_row", "a custody row of a blob row that concludes nothing (it was refused at "
     "the door's rule), placed at the commons: the followed row is not held as a conclusion, refused",
     [row("b", "file:blob", "federation", concluded=False),
      dict(row("c", "custody:blob", "federation", names=["b"]), evidence="b")],
     {"b": P("commons", AU.EVERYONE), "c": REF("follows_not_held")}),
    ("custody_receipt_by_a_named_outsider", "a custody receipt of a file in r1 by k, a key the file names that is off "
     "the roster (its member at the file's head): the receipt's own audience is the roster and k, the file's is the "
     "roster, k and j; the receipt takes the file's whole audience (K16/K17: it reaches j too)",
     [dict(row("b", "file:blob", "community", room="r1", named=["k", "j"])),
      dict(row("c", "custody:blob", "community", signer="k", room="r1", names=["b"]), evidence="b")],
     {"b": P("targeted_room", ROOM + ["j", "k"]), "c": P("targeted_room", ROOM + ["j", "k"])},
     {"at_head": {"b": ["a", "b", "c", "j", "k"]}}),
    ("custody_receipt_follows_carriage", "a file at a's self naming k, carried to r1's roster by a's own room row "
     "naming it (c.3); k's receipt of it (at the file's self placement) reaches the roster too, tracking the file's "
     "audience as the copy rule widens it",
     [row("b", "file:blob", "self", named=["k"]),
      row("m", "chat:general", "community", room="r1", names=["b"]),
      dict(row("c", "custody:blob", "self", signer="k", names=["b"]), evidence="b")],
     {"b": P("self_collective", ROOM + ["a2", "k"]), "c": P("self_collective", ROOM + ["a2", "k"])}),
    ("custody_receipt_at_another_placement", "a custody receipt at the family's scope of a file in r1's community "
     "scope: another placement, refused",
     [row("b", "file:blob", "community", room="r1"),
      dict(row("c", "custody:blob", "family", room="r1", names=["b"]), evidence="b")],
     {"b": P("targeted_room", ROOM), "c": REF("follows_mismatch")}),
    ("custody_receipt_by_a_stranger", "a custody receipt of a file in r1 by z, a key off the file's audience: its "
     "signer is outside the followed row's audience, refused",
     [row("b", "file:blob", "community", room="r1"),
      dict(row("c", "custody:blob", "community", signer="z", room="r1", names=["b"]), evidence="b")],
     {"b": P("targeted_room", ROOM), "c": REF("follows_wider")}),
    ("custody_wider_than_its_content", "a custody row at the commons of a blob placed in r1: refused",
     [row("b", "file:blob", "community", room="r1"),
      dict(row("c", "custody:blob", "federation", names=["b"]), evidence="b")],
     {"b": P("targeted_room", ROOM), "c": REF("follows_mismatch")}),
    ("duty_within_its_permission", "a duty at the family r1 on a permission placed in room r1: its audience is "
     "within the permission's, placed",
     [row("p", "consent:state:granted", "community", room="r1"),
      dict(row("d", "duty:keep", "family", room="r1", names=["p"]), cites=["p"])],
     {"p": P("targeted_room", ROOM), "d": P("targeted_family", ROOM)}),
    ("duty_at_self_within_its_permission", "a duty at self on a permission in r1, by a, whose device a2 is off r1's "
     "roster: narrower is over persons, and a is on the roster, so it is within (the ruling)",
     [row("p", "consent:state:granted", "community", room="r1"),
      dict(row("d", "duty:keep", "self", names=["p"]), cites=["p"])],
     {"p": P("targeted_room", ROOM), "d": P("self_collective", ["a", "a2"])}),
    ("duty_at_self_of_an_outsider", "a duty at self by d, a person off r1's roster, on a permission in r1: refused",
     [row("p", "consent:state:granted", "community", room="r1"),
      dict(row("d", "duty:keep", "self", signer="d", names=["p"]), cites=["p"])],
     {"p": P("targeted_room", ROOM), "d": REF("follows_wider")}),
    ("duty_wider_than_its_permission", "a duty at the commons on a permission placed in r1: refused",
     [row("p", "consent:state:granted", "community", room="r1"),
      dict(row("d", "duty:keep", "federation", names=["p"]), cites=["p"])],
     {"p": P("targeted_room", ROOM), "d": REF("follows_wider")}),
    # G34: each family names the row it follows by its own reference
    ("stream_head_follows_its_stream", "a stream head follows the stream it heads, by its sub",
     [row("st", "chat:general", "community", room="r1"),
      dict(row("h", "stream:head", "community", room="r1", names=["st"]), stream="st")],
     {"st": P("targeted_room", ROOM), "h": P("targeted_room", ROOM)}),
    # ownership (CC 3.2): the owner binding IS the ownership row, recognised by its family alone (the Constitution's
    # ruling for 0.5.1): placed by its own scope, following nothing, whatever it cites; no mirror row
    ("owner_binding_in_a_room", "an owner binding at a room's scope is placed there by its own scope; a row it cites "
     "is not read",
     [row("ob", "consent:scope:own", "community", room="r1"),
      dict(row("o", "ownership:owner:key:v1", "community", room="r1", names=["ob"]), cites=["ob"])],
     {"ob": P("targeted_room", ROOM), "o": P("targeted_room", ROOM)}),
    ("owner_binding_placed_at_self", "the owner binding, an ownership row, is placed by its own scope and follows "
     "nothing",
     [row("o", "ownership:owner:key:v1", "self", named=["k"])],
     {"o": P("self_collective", ["a", "a2", "k"])}),
    ("owner_binding_at_the_federation", "an owner binding at the federation's scope: the commons",
     [row("o", "ownership:owner:key:v1", "federation", named=["k"])],
     {"o": P("commons", AU.EVERYONE)}),
    ("delegation_with_the_binding_purpose", "a self:delegates_to row carrying the binding's purpose is a delegation, "
     "placed as one (no binding: the recogniser reads the family alone)",
     [dict(row("dl", "self:delegates_to", "self", named=["k"]), purpose="owner_binding")],
     {"dl": P("self_collective", ["a", "a2", "k"])}),
    ("duty_cites_its_permission_and_more", "a duty cites its permission and an evidence row: the cited row of the "
     "right family is the followed row, the other is not read: placed",
     [row("p", "consent:state:granted", "community", room="r1"), row("ev", "chat:general", "community", room="r1"),
      dict(row("d", "duty:keep", "family", room="r1", names=["p", "ev"]), cites=["p", "ev"])],
     {"p": P("targeted_room", ROOM), "ev": P("targeted_room", ROOM), "d": P("targeted_family", ROOM)}),
    ("custody_by_cites_is_not_named", "a custody row names its content by evidence_refs; a cite of the blob row is "
     "not its reference: refused",
     [row("b", "file:blob", "community", room="r1"),
      dict(row("c", "custody:blob", "community", room="r1", names=["b"]), cites=["b"])],
     {"b": P("targeted_room", ROOM), "c": REF("follows_not_named")}),
    ("duty_citing_two_rows", "a duty that cites two rows names no one permission: refused",
     [row("p", "consent:state:granted", "community", room="r1"), row("p2", "consent:state:granted", "community", room="r1"),
      dict(row("d", "duty:keep", "family", room="r1", names=["p", "p2"]), cites=["p", "p2"])],
     {"p": P("targeted_room", ROOM), "p2": P("targeted_room", ROOM), "d": REF("follows_ambiguous")}),
    ("duty_on_a_consent_scope_row", "a consent:scope row is descriptive and confers nothing (CC 3.3.1): a duty that "
     "cites one names no permission: refused",
     [row("p", "consent:scope:read", "community", room="r1"),
      dict(row("d", "duty:keep", "family", room="r1", names=["p"]), cites=["p"])],
     {"p": P("targeted_room", ROOM), "d": REF("follows_not_named")}),
    ("stream_head_names_no_stream", "a stream head that names no stream it heads: refused",
     [row("h", "stream:head", "community", room="r1")], {"h": REF("follows_not_named")}),
]


# the Undecided path, over a synthetic table (the pinned one has no undecided family since d5d42bf): (row family,
# scope, the answer)
SYNTH = {"test:open": {"family": "test:open", "allowed": None, "undecided": "gap: no placement"},
         "test:open:{kind}": {"family": "test:open:{kind}", "allowed": None, "undecided": "gap: no placement"},
         "test:placed": {"family": "test:placed", "allowed": ["self_collective"], "undecided": None}}
UNDECIDED = [("test:open", "community", UND("test:open")), ("test:open:x", "self", UND("test:open:{kind}")),
             ("test:placed", "self", P("self_collective", ["a", "a2"])), ("test:none", "self", REF("family_unknown"))]


def check_undecided():
    problems = []
    for fam, scope, want in UNDECIDED:
        got = enc(AU.place(row("u", fam, scope, room="r1" if scope == "community" else None), roster, person,
                           AU.NO_JOINS, SYNTH))
        if got != want:
            problems.append("undecided: %s at %s gives %s, want %s" % (fam, scope, got, want))
    return problems


# history_of: the word a caller reads for a kept stream (it changes no audience). (row's word, record's word, answer)
HISTORY = [(None, None, "from_join"), ("full", None, "full"), (None, "full", "full"), ("from_join", "full", "from_join"),
           ("always", "full", "full"), ("always", None, "from_join"), (None, "sometimes", "from_join")]


def check_history():
    problems = []
    for rw, rec, want in HISTORY:
        r = row("m", "chat:general", "community", room="r3", history=rw)
        got = AU.history_of(r, dict(AU.NO_JOINS, history=lambda room: rec))
        if got != want:
            problems.append("history: row %s, record %s gives %s, want %s" % (rw, rec, got, want))
    return problems


def check_ties():
    problems = []
    for fams, name, want in TIES:
        got = AU.family_of(name, {f: None for f in fams})
        if got != want:
            problems.append("ties: %s over %s is %s, want %s" % (name, fams, got, want))
    return problems


def check_table():
    problems = []
    for p in sorted(AU.FAMILIES):
        name = AU.instance(p)
        try:
            got = AU.family_of(name)
        except AssertionError as e:
            problems.append("table: %s ties: %s" % (name, e))
            continue
        if got != p:
            problems.append("table: %s resolves to %s, not %s" % (name, got, p))
    for p, name, scope, room, a in generated():
        cell = AU.FAMILIES[p]
        placement = AU.SCOPE_PLACEMENT[scope]
        if cell["undecided"] is not None:
            want = UND(p)
        elif placement not in cell["allowed"] or AU.leaf_refused(p, name, placement):
            want = REF("placement_not_allowed")
        else:
            want = a if a[0] == "placed" and a[1] == placement else None
        if a != want:
            problems.append("table: %s at %s: %s" % (name, scope, a))
    return problems


def cases_now():
    """The case table, with the regard cases once the pinned table holds that family, the roster seat cases once
    its cell is stated, and the follows cases once the table carries the marker."""
    roster_seats = AU.FAMILIES.get(ROSTER_SEAT_FAMILY, {}).get("undecided") is None and ROSTER_SEAT_FAMILY in AU.FAMILIES
    follows = "custody:{kind}" in AU.FOLLOWS
    return CASES + (REGARD_CASES if REGARD in AU.FAMILIES else []) + (ROSTER_SEAT_CASES if roster_seats else []) \
        + (FOLLOWS_CASES if follows else []) + KEY_CASES + BUNDLE_CASES + PRODUCER_CASES + OWNED_CASES


def check_cases():
    problems = []
    for name, _, rows, want, *w in cases_now():
        got = {i: enc(a) for i, a in AU.audiences(rows, roster, person, joins_of(w[0] if w else None)).items()}
        for i, w in want.items():
            if got.get(i) != w:
                problems.append("%s: %s is %s, want %s" % (name, i, got.get(i), w))
    return problems


def fixture():
    """The fixture: the table's source, every generated answer and every case with its answers."""
    assert not check_table() and not check_cases()
    return {"about": "the placement and the audience (keys) of a row, family by family: models/causal_kernel/"
                     "audience.py over data/family_placement.json; checked by check_audience.py",
            "source": AU.TABLE["_source"], "roster": {k: list(v) for k, v in ROSTER.items()},
            "voice": {k: person.voice(k) for k in PERSON_KEYS},
            "person_keys": {p: sorted(person.keys(p)) for p in sorted({person.voice(k) for k in PERSON_KEYS} - {None})},
            "ties": [{"families": f, "name": n, "answer": a} for f, n, a in TIES],
            "history": [{"row": rw, "record": rec, "answer": a} for rw, rec, a in HISTORY],
            "seats": [{"row": r, "seats": w} for r, w in SEATS],
            "undecided": {"families": [[f, c["undecided"]] for f, c in SYNTH.items()],
                          "cases": [{"family": f, "scope": sc, "answer": w} for f, sc, w in UNDECIDED]},
            "bundle": enc(AU.bundle()),
            "occurrence": {"synthetic": [[f, c["undecided"]] for f, c in OCC_SYNTH.items()],
                           "cases": [{"name": n, "about": ab, "owner": o, "synthetic": sy, "answer": occ_enc(w),
                                      "served": (lambda v: v if v == AU.EVERYONE else sorted(v))(AU.occurrence_served(w))}
                                     for n, ab, o, sy, w in OCCURRENCE + [(n, ab, o, False, w)
                                                                          for n, ab, o, w in OWNER_SELF]],
                           "nodes": NODES},
            "key_records": [{"rooms": rs, "answer": w} for rs, w in KEY_RECORDS],
            "follow": [{"named": n, "own": enc(o), "followed": enc(f) if f else None, "rule": ru, "answer": enc(w)}
                       for n, o, f, ru, w in FOLLOW],
            "generated": [{"family": p, "name": n, "scope": s, "room": r, "answer": a} for p, n, s, r, a in generated()],
            "cases": [{"name": n, "about": ab, "rows": rows, "joins": w[0] if w else {},
                       "answers": {i: enc(a) for i, a in
                                   AU.audiences(rows, roster, person, joins_of(w[0] if w else None)).items()}}
                      for n, ab, rows, _, *w in cases_now()]}


def main():
    problems = check_table() + check_cases() + check_recogniser() + check_derivation() + check_ties() + check_history() + check_seats() + check_follow() + check_undecided() + check_defaults() + check_bundle() + check_key_records() + check_occurrence()
    if REGARD not in AU.FAMILIES:
        print("  %s is not in the pinned table yet: its %d cases wait for the re-pin" % (REGARD, len(REGARD_CASES)))
    caught = 0
    present = {c[0] for c in cases_now()} | {"table", "ties", "history", "seats", "follow", "undecided", "recogniser",
                                             "bundle", "key_records", "occurrence"}
    waiting = 0
    for muts, where in PLANTS:
        mut = "+".join(muts)
        if where not in present:
            waiting += 1
            print("  plant %-20s waits: its case %s runs once its family is stated" % (mut, where))
            continue
        AU.MUT.clear(); AU.MUT.update(muts)
        try:
            got = check_table() + check_cases() + check_recogniser() + check_ties() + check_history() + check_seats() + check_follow() + check_undecided() + check_bundle() + check_key_records() + check_occurrence()
        finally:
            AU.MUT.clear()
        hit = any(g.startswith(where + ":") for g in got)
        caught += hit
        print("  plant %-20s %s (%s)" % (mut, "caught" if hit else "NOT CAUGHT", where))
        if not hit:
            problems.append("plant %s not caught by %s" % (mut, where))
    s = AU.TABLE["_source"]
    for p in problems:
        print(p)
    print("RESULT: %s: %d families (%d on the default, %d pinned, %d undecided; %s %s%s), %d generated answers, "
          "%d cases; %d of %d planted breaks caught (%d wait)"
          % ("ok" if not problems else "%d problems" % len(problems), s["families"], s["on_the_default"],
             s["pinned_by_the_table"], s["undecided"], s["branch"], s["commit"][:7],
             ", provisional" if s.get("provisional") else "", len(generated()), len(cases_now()), caught, len(PLANTS) - waiting, waiting))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
