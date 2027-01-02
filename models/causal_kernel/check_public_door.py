#!/usr/bin/env python3
"""
check_public_door.py: the two places where the seat rule ASKS `public_rooms` (PUBLIC_ROOMS.md, section 5; CIRISConstitution#338):

  1. The joiner rule at the admission door (CC 4.4.3.6, rule P5). Where a joiner's consent to a roster seat is read, in a room
     whose FIRST record states `cohort_subkind: public`, it counts only from a key on a node whose owner is announced. The seat
     rule asks ONE function, `seat.public_consent`, which asks `public_rooms.acceptance_counts`; the facts about the key's node
     are the host's (`seat.JOINER_NODES`). Read at: the door (`seat.admission`: an acceptance) and the joiner's signature on the
     admission (`Seats.accepted`).
  2. The founding refusals. A founding record that states `membership: private` with `cohort_subkind: public` is refused,
     `membership_private_refused` (answer 5); a later version of a community's record that states another `cohort_subkind` than
     the first concludes nothing (answer 4). `seat.founding_refusal` asks `public_rooms.declaration_refused` (`seat.public_declaration`).

Every case is read in every arrival order of its rows. Planted breaks (MUT of seat.py and of public_rooms.py), each of which must
change a case:
    public_consent_unread, joiner_door_unread, joiner_signature_unread, declaration_pair_unread, declaration_later_unread,
    declaration_later_seating_read,
    and the breaks of public_rooms.py that the door reads: joiner_rule_private, joiner_any_node, joiner_self_binding,
    joiner_revoked, joiner_rule_unread, decl_pair_unread, decl_later_subkind_moves.

The crate replays the cases (tools/kernel_fixtures.py writes public_door.json; tests/public_door.rs reads it). A case marked
`model_only` is a scenario written before CC 3.1.3.2 Admission (a widening the joiner signs, with no acceptance: seat.PRESENT), which
the crate does not read.

    python3 -I check_public_door.py      exit 1 on any difference; the last line is RESULT: ok: N cases, K of K planted breaks caught
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import check_admission as ADM  # noqa: E402
import copy_row as CP  # noqa: E402
import public_rooms as PR  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
row = CP.row

# ---- the host's facts about the joiner's key `d`: the nodes it has an occurrence on, as `public_rooms.acceptance_counts` reads them
BIND = lambda scope: row("b1", "ownership:owner:node:v1", signer="n1", scope=scope, named=["d"])
ANNOUNCED = (["n1"], {"bindings": {"n1": BIND("federation")}, "owners": {"n1": "d"}})
AT_SELF = (["n1"], {"bindings": {"n1": BIND("self")}, "owners": {"n1": "d"}})
ENDED = (["n1"], {"bindings": {"n1": BIND("federation")}, "owners": {"n1": None}})
NO_BINDING = (["n1"], {"bindings": {}, "owners": {"n1": "d"}})
NO_NODE = ([], {})
NOT_STATED = None                   # the host states nothing


def host(facts):
    return None if facts is None else (lambda key: {"d": facts}.get(key, ((), {})))


# ---- the rooms: the founding record's first version
def room(**kw):
    return ST.found("g", "a", ("a", "b", "c"), {"moderate": ("a",)}, cosigners=("b", "c"), **kw)


G_PUBLIC = room(cohort_subkind="public")
G_PLAIN = room()
G_GEO = room(cohort_subkind="geographic")
G_PAIR = room(membership="private", cohort_subkind="public")
G_PRIVATE = room(membership="private")
G_PUBLIC_SEATING = room(membership="public", cohort_subkind="public")


def version(i="v2", **kw):
    """A later version of the room's record (scope `record`), signed by its three members."""
    return ST.offer(i, "a", (), "record", "g", "group", ("g",), head=("g",), policy=None, cosigners=("b", "c"), counted="member", **kw)


def join(g, *more):
    """The joiner d takes a seat: the member's proposal, d's acceptance, the widening that cites it (CC 3.1.3.2 Admission)."""
    return [g, ADM.prop(), ADM.ac(), ADM.widen("w", "d", ("g",), ("ac",), 50)] + list(more)


def legacy(g):
    """A widening the joiner d signs, with no acceptance: a scenario written before the two consents (seat.PRESENT reads it)."""
    return [g, ST.offer("w", "a", "d", "member", "g", "group", ("g",), head=("g",), policy=ADM.POL, cosigners=("b", "d"), asserted_at=50)]


# A founder `d` of the room is admitted to the AGENT seat by a widening it signs itself. The widening concludes (the key is active at the head, so no
# acceptance is asked of it), and it cites `d`'s acceptance of a proposal to the MEMBER seat, which accepts nothing of the agent seat (an acceptance is of
# the seat it names: `paired`). So the joiner's signature is the only consent there is for the agent seat. Where it counts the key holds the seat; in a
# public room it counts only from an announced key (`public_consent`: the agent seat is asked the joiner rule as the member seat is, `joiner_asked`), so a
# key no node announces holds no agent seat. `joiner_signature_unread` (the signature counts whatever the key) seats it.
G_PUBLIC_D = ST.found("g", "a", ("a", "b", "d"), {"moderate": ("a",)}, cosigners=("b", "d"), cohort_subkind="public")
G_PLAIN_D = ST.found("g", "a", ("a", "b", "d"), {"moderate": ("a",)}, cosigners=("b", "d"))
AGENT_SEAT = ST.offer("wa", "a", "d", "agent", "g", "group", ("g", "ac"), head=("g",), policy=ADM.POL, cosigners=("b", "d"), asserted_at=50)
AGENT_CITED = [ADM.prop(), ADM.ac(), AGENT_SEAT]

A_B_C = ["a", "b", "c"]
A_B_C_D = ["a", "b", "c", "d"]
# (name, rows, the host's facts, whether the widening `w` concludes, the keys of the room afterwards, model_only)
JOIN = [
    ("a public room: an acceptance from a key on a node with a federation-scope binding counts", join(G_PUBLIC), ANNOUNCED, True, A_B_C_D),
    ("a public room: a binding held at self does not", join(G_PUBLIC), AT_SELF, False, A_B_C),
    ("a public room: a binding that has ended does not", join(G_PUBLIC), ENDED, False, A_B_C),
    ("a public room: a node with no binding does not", join(G_PUBLIC), NO_BINDING, False, A_B_C),
    ("a public room: a key with no occurrence on a node does not", join(G_PUBLIC), NO_NODE, False, A_B_C),
    ("a public room: the host states nothing of the key, and none is known", join(G_PUBLIC), NOT_STATED, False, A_B_C),
    ("a public room seating identity keys by its record: the same", join(G_PUBLIC_SEATING), NO_NODE, False, A_B_C),
    ("a public room seating identity keys by its record, an announced key: counts", join(G_PUBLIC_SEATING), ANNOUNCED, True, A_B_C_D),
    ("a room with no subkind is as before, whatever the host states", join(G_PLAIN), NO_NODE, True, A_B_C_D),
    ("a room with no subkind is as before, the host stating nothing", join(G_PLAIN), NOT_STATED, True, A_B_C_D),
    ("a room of another subkind is as before", join(G_GEO), NO_NODE, True, A_B_C_D),
    ("a private room is as before", join(G_PRIVATE), NO_NODE, True, A_B_C_D),
    # who reads is the FIRST version's (answer 4): a later version moves nothing
    ("a later version that states public does not make a room public: it concludes nothing, the seat is as before",
     join(G_PLAIN, version(cohort_subkind="public")), NO_NODE, True, A_B_C_D),
    ("a room founded public stays public after a later version that states another subkind",
     join(G_PUBLIC, version(cohort_subkind="geographic")), NO_NODE, False, A_B_C),
    ("and an announced key counts there",
     join(G_PUBLIC, version(cohort_subkind="geographic")), ANNOUNCED, True, A_B_C_D),
    ("a later version that states the same subkind changes nothing", join(G_PUBLIC, version(cohort_subkind="public")), NO_NODE, False, A_B_C),
    # the joiner's signature on the admission, in a scenario with no acceptance
    ("a joiner's signature on the admission of a public room counts from an announced key", legacy(G_PUBLIC), ANNOUNCED, True, A_B_C_D),
    ("a joiner's signature on the admission of a public room does not count from an unannounced key (the widening seats nobody)", legacy(G_PUBLIC), NO_NODE, False, A_B_C),
    ("a joiner's signature on the admission of a room with no subkind counts as before", legacy(G_PLAIN), NO_NODE, True, A_B_C_D),
]
JOIN += [
    # (the keys that hold the agent seat afterwards is the sixth field)
    ("a public room: a member admitted to the agent seat by its own signature, which no acceptance of that seat backs: a key no node announces holds none",
     [G_PUBLIC_D] + AGENT_CITED, NO_NODE, True, ["a", "b", "d"], []),
    ("a public room: a binding held at self is no announcement for the agent seat either", [G_PUBLIC_D] + AGENT_CITED, AT_SELF, True, ["a", "b", "d"], []),
    ("a public room: the same from an announced key: the signature counts, the key holds the agent seat",
     [G_PUBLIC_D] + AGENT_CITED, ANNOUNCED, True, ["a", "b", "d"], ["d"]),
    ("a room with no subkind: the signature counts as before, whatever the host states", [G_PLAIN_D] + AGENT_CITED, NO_NODE, True, ["a", "b", "d"], ["d"]),
]
LEGACY = {n for n, rows, *_ in JOIN if n.startswith("a joiner's signature")}
# The acceptance that is not counted is KEPT: its row concludes, the widening that cites it concludes nothing, and the door names the reason
# `membership_acceptance_unannounced`, as `membership_acceptance_unresolved`, `_mismatch` and `_withdrawn` are (CC 3.1.3.2). "A row is never refused
# for what another row says" (CC 2.7.3): the names of the cases of JOIN whose key is not announced.
KEPT = {n for n, rows, facts, want, *_ in JOIN if not want and rows[1:2] and rows[1]["kind"] == "proposal"}

# A refused record seats nobody, so the door never reaches the joiner rule: every acceptance of a proposal of it is named `membership_proposal_unresolved`,
# whatever the host states of the key (the reason `public_consent_refused_counts` is no plant: see FINDINGS).
REFUSED_DOOR = [("a refused founding record: its proposal is unresolved, announced key or not", join(G_PAIR), facts) for facts in (ANNOUNCED, NO_NODE)]

# (name, rows, the record read, whether it concludes, the reading of the record)
REFUSED = "membership_private_refused"
LATER = ST.SUBKIND_AFTER_FOUNDING
FOUND = [
    ("a founding record that states private seating and a public reading is refused", [G_PAIR], "g", False, ("refused", REFUSED)),
    ("a founding record that states public seating and a public reading stands", [G_PUBLIC_SEATING], "g", True, ("stands", None)),
    ("a founding record that states a public reading and no seating stands", [G_PUBLIC], "g", True, ("stands", None)),
    ("a founding record that states private seating and no subkind stands", [G_PRIVATE], "g", True, ("stands", None)),
    ("a founding record that states private seating and another subkind stands", [room(membership="private", cohort_subkind="geographic")],
     "g", True, ("stands", None)),
    ("a later version of a refused record concludes nothing", [G_PAIR, version(cohort_subkind="public")], "v2", False, ("refused", REFUSED)),
    ("a later version that states another subkind concludes nothing (answer 4)", [G_PUBLIC, version(cohort_subkind="geographic")],
     "v2", False, ("refused", LATER)),
    ("a later version that states public for a room founded without it concludes nothing", [G_PLAIN, version(cohort_subkind="public")],
     "v2", False, ("refused", LATER)),
    ("a later version that states a subkind for a room founded with another concludes nothing", [G_GEO, version(cohort_subkind="pair")],
     "v2", False, ("refused", LATER)),
    ("a later version that states the same subkind concludes", [G_PUBLIC, version(cohort_subkind="public")], "v2", True, ("stands", None)),
    ("a later version that states no subkind concludes", [G_PUBLIC, version()], "v2", True, ("stands", None)),
    # the seating of a later version is not asked here (a change of answer for a room that is not public is not this rule's): as before
    ("a later version that states another seating and no subkind is read as before", [G_PLAIN, version(membership="private")], "v2", True, ("stands", None)),
    ("a later version that states another seating and the same subkind is read as before",
     [G_PUBLIC, version(membership="private", cohort_subkind="public")], "v2", True, ("stands", None)),
]

# A break nothing notices is a finding, and is reported (never dropped). `joiner_signature_unread` was one: the joiner's signature on the admission is
# asked too (`Seats.accepted`), and for a widening a key signs itself while it is ALREADY active at the head (no acceptance is asked of an active key)
# that signature is the only consent an agent seat has where no acceptance of that seat backs it. The AGENT seat is asked the joiner rule as the member seat is, so a member admitted to it by its own
# signature, from a key no node announces, holds no agent seat (the cases of JOIN with `wa`: no acceptance of the agent seat backs the signature); with the plant it does.
#
# `public_consent_refused_counts` (a refused record's consents count) can flip no answer, and its plant is taken out of tools/kernel_crate_plants.sh.
# The reason: `public_consent` answers `False` for a refused record (its FIRST record states `membership: private` with `cohort_subkind: public`) only
# when it is asked, and it is asked at two places. (1) The door, `admission`, asks it AFTER the vouch ("the proposal's emitter an active member at the head
# it names"): a refused record concludes nothing, so it seats nobody, so no member is active in its room and every proposal of it is
# `membership_proposal_unresolved` before the joiner rule is reached (the cases of FOUND and `REFUSED_DOOR` below). (2) `Seats.accepted`, for an offer
# that concludes over the room: an offer seats a key that is already active at its head (none is, in a refused room), or through an admitted acceptance (the
# door, which (1) never opens), or is a roster merge (`accepted` is true before the rule is asked) or carries a landing or a bundle (its scope is
# not `member` or `agent`, which `joiner_asked` reads). No input reaches the answer. This was also searched, not only argued: 3,822 histories of
# a refused record (a community's, a family's, one with no duty holders) with a proposal, an acceptance, a widening, an agent admission, a
# signature by the joiner, a roster merge and a founder's seat, in the host's two states (announced, not), gave the same conclusions, seats and
# door answers with and without the plant.
FINDINGS = []
PLANTS = [("seat", "public_consent_unread"), ("seat", "joiner_door_unread"), ("seat", "joiner_signature_unread"),
          ("seat", "declaration_pair_unread"), ("seat", "declaration_later_unread"), ("seat", "declaration_later_seating_read"),
          ("public_rooms", "joiner_rule_private"), ("public_rooms", "joiner_any_node"), ("public_rooms", "joiner_self_binding"),
          ("public_rooms", "joiner_revoked"), ("public_rooms", "joiner_rule_unread"), ("public_rooms", "decl_pair_unread"),
          ("public_rooms", "decl_later_subkind_moves")]


def concluded(rows, facts, present=False):
    """(the conclusion of each row in the order given, the state) with the host's facts of the key `d` (None: none stated)."""
    ST.PRESENT.append(present)
    ST.JOINER_NODES.append(host(facts))
    try:
        S = CK.concluded(CK.kept(list(rows)), lambda r, P, past: ST.seat_rule(r, P, past))
        S.agents = sorted(ST.Seats(S).holders("agent", "g"))     # the agent seat is asked the joiner rule too (`joiner_asked`)
        return {r["id"]: bool(S.C[r["id"]]) for r in S.rows}, sorted(ST.Seats(S).holders("member", "g")), S
    finally:
        ST.JOINER_NODES.pop()
        ST.PRESENT.pop()


def orders(rows):
    """Every arrival order of the rows (at most 5! = 120)."""
    return itertools.permutations(rows)


def door(rows, S):
    """The door's answer for each acceptance held: None, or the token (`widening_enabled`)."""
    P = list(S.Cs)
    past = lambda a, b: a in S.anc.get(b, ())
    return {r["id"]: ST.widening_enabled(P, past, r["id"], r["signer"]) for r in S.rows if r["kind"] == "accept" and r.get("answers")}


def problems():
    bad = []
    for name, rows, facts, want, members, *more in JOIN:
        seen = set()
        wid = "wa" if more else "w"
        for o in orders(rows):
            c, held, S = concluded(o, facts, present=name in LEGACY)
            seen.add((c[wid], tuple(held), tuple(sorted(c.items())), tuple(S.agents)))
            if name in KEPT and not (c["ac"] and door(rows, S).get("ac") == ST.UNANNOUNCED):
                bad.append("%s: the acceptance is not kept and named at the door: %r, %r" % (name, c, door(rows, S)))
        if {(w, h) for w, h, _, _ in seen} != {(want, tuple(members))}:
            bad.append("%s: read as %r, want %r" % (name, sorted({(w, h) for w, h, _, _ in seen}), (want, tuple(members))))
        if more and {a for *_, a in seen} != {tuple(more[0])}:
            bad.append("%s: the agent seat is held by %r, want %r" % (name, sorted({a for *_, a in seen}), tuple(more[0])))
        if len({x[2] for x in seen}) != 1:
            bad.append("%s: the conclusions differ with the arrival order" % name)
    for name, rows, facts in REFUSED_DOOR:
        got = set()
        for o in orders(rows):
            c, held, S = concluded(o, facts)
            got.add((tuple(sorted(c.items())), tuple(held), door(rows, S)["ac"]))
        if {(h, d) for _, h, d in got} != {((), "membership_proposal_unresolved")} or not all(not v for k, v in next(iter(got))[0] if k in ("g", "w")):
            bad.append("%s: read as %r" % (name, sorted(got)))
    for name, rows, rid, want, reading in FOUND:
        seen = set()
        for o in orders(rows):
            c, _held, _S = concluded(o, None)
            by = {r["id"]: r for r in rows}
            g = by[rid]
            P = [q for q in rows if q["id"] in g["names"]]
            how, why = ST.founding_reading(g, P)
            seen.add((c[rid], (how, why)))
        if seen != {(want, reading)}:
            bad.append("%s: read as %r, want %r" % (name, sorted(seen, key=repr), (want, reading)))
    return bad


def fixture(with_refs):
    """Each case: its rows, the host's facts of `d` as the crate reads them (`nodes`), the conclusion of each row, the keys of the room,
    the door's answer for each acceptance, and the reading of each record."""
    out = []
    for name, rows, facts, want, members, *more in JOIN:
        c, held, S = concluded(rows, facts, present=name in LEGACY)
        refs = {}
        nodes = []
        if facts is not None:
            ns, W = facts
            for n in ns:
                b = (W.get("bindings") or {}).get(n)
                if b is None:
                    continue
                p = AU.place(b, lambda room: (), CP._persons(W))
                nodes.append({"live": (W.get("owners") or {}).get(n) is not None, "binding": bool(AU.is_owner_binding(b)),
                              "placed": p[1] if p[0] == "placed" else None})
        out.append({"kind": "join", "name": name, "rows": with_refs(rows, refs), "refs": refs, "stated": facts is not None, "nodes": {"d": nodes},
                    "c": [c[r["id"]] for r in rows], "members": held, "want": want, "model_only": name in LEGACY,
                    "door": door(rows, S), **({"agents": S.agents} if more else {})})
    for name, rows, rid, want, reading in FOUND:
        c, _held, _S = concluded(rows, None)
        refs = {}
        by = {r["id"]: r for r in rows}
        g = by[rid]
        how, why = ST.founding_reading(g, [q for q in rows if q["id"] in g["names"]])
        out.append({"kind": "found", "name": name, "rows": with_refs(rows, refs), "refs": refs, "record": rid,
                    "c": [c[r["id"]] for r in rows], "want": want, "reading": why if how == ST.REFUSED_FOUNDING else how})
    return {"source": "models/causal_kernel/check_public_door.py", "cases": out}


def main():
    ST.MUT.clear()
    PR.MUT.clear()
    bad = problems()
    n = len(JOIN) + len(FOUND) + len(REFUSED_DOOR)
    caught = 0
    for mod, p in PLANTS:
        M = ST.MUT if mod == "seat" else PR.MUT
        M.clear()
        M.add(p)
        try:
            h = problems()
        finally:
            M.clear()
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:110]) if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % p)
    for mod, p in FINDINGS:
        M = ST.MUT if mod == "seat" else PR.MUT
        M.clear()
        M.add(p)
        try:
            h = problems()
        finally:
            M.clear()
        print("  finding %-24s %s" % (p, "caught by %d" % len(h) if h else "not noticed by any case (redundant with the door; see FINDINGS)"))
        if h:
            bad.append("finding %s is now caught: move it to PLANTS" % p)
    for b in bad:
        print(b)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
