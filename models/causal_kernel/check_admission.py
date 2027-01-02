#!/usr/bin/env python3
"""
check_admission.py: admission of a member, the owner a person, a resignation's target, the rivals of two first key
records (CC 3.1.3.2 Admission, CC 3.2 "Who owns a key", the ruling that a resignation names no target; kernel 0.6, lane C).

A widening seats a key K not active in the group only if: (1) an admitted acceptance by K answers a proposal P for the
same group (and role), P's emitter an active member at the head P names (or a founder, where the group counts its
founders), P naming K and only K; (2) P was neither declined nor withdrawn; (3), (4) the widening is before P's
`expires_at`, both as the rows state them (no clock); (5) the acceptance is unspent. The acceptance is the second voice,
so one member's signature with it admits (no floor is added: an admission has none today).

An owner binding concludes on its own two statements (the wire binding names no row, so the owner's registration is
never in its past). "The owner must be a person" gates the owner READING (Seats.owner, owner_binding, live_owner and
the readings over them): the candidate owner has a concluded `user` registration among the rows READ
(`identity_type` containing `user`: {user, accord_holder} counts, {accord_holder} alone does not; the registered offer
or the founding of its self roster), is not itself steward-bound, or is a live room key; no band on record counts.
Monotone in the held rows: a registration arriving later can only make an owner qualify.

A resignation (a withdrawal naming no target and no scope) ends the member's stay at the head it names; where no stay
stands there it concludes nothing, and it never reaches back to an earlier stay.

Two concurrent first key records of one genesis key (P12(a)) are two founding rows under one declared group id: the
reference by that id answers rivals, never a pick (seat.group_of).

Properties, over every history of the bounded admission room (emitter, expiry, reply, withdrawal, spent):
    admits_iff_oracle   the widening concludes exactly where the separately written oracle says
    seats_iff_concludes the key is a member afterwards exactly where the widening concludes
Planted breaks (MUT names of seat.py), each caught by a history or a case:
    admission_unread, proposal_names_nobody, decline_unread, withdrawn_unread, expiry_unread, vouch_unread,
    spent_unread, owner_any_key, member_role_blocks, expiry_beats_accept, decline_not_terminal, joined_unread, withdraw_unread,
    reply_withdrawal_unread, expiry_required_unread, expiry_not_after_unread, expiry_cap_unread, asserted_missing_valid
(the first four are the shape rule: an `expires_at` required, after the proposal's `asserted_at`, at most 30 days later)

The crate replays the cases (tools/kernel_fixtures.py writes admission.json; tests/admission.rs reads it).

    python3 -I check_admission.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
POL = "community_invite"
G = ST.found("g", "a", ("a", "b", "c"), {"moderate": ("a",)}, cosigners=("b", "c"))   # a moderator holds the duty: the room is read with the lock (an ordinary room)
REMOVE = "community_remove"
GF = ST.found("g", "a", ("a", "b", "c"), {"founder": ("a",)}, cosigners=("b", "c"), group_kind="family", family_key_id="FK",
              consensus_protocol="founder_only")


def state(rows):
    ST.PRESENT.append(False)
    try: return _state(rows)
    finally: ST.PRESENT.pop()


def _state(rows):
    return CK.concluded(CK.kept(list(rows)), lambda r, P, past: ST.seat_rule(r, P, past))


def widen(i, who, heads, names, at, role=None, signers=("a", "b")):
    return ST.offer(i, signers[0], who, "member", "g", "group", tuple(heads) + tuple(names), head=tuple(heads),
                    policy=POL, cosigners=tuple(signers[1:]), asserted_at=at, role=role)


def fwiden(i, at, role=None):
    """A family's admission of d (founder_only: its founder counts, the member's acceptance cited)."""
    return ST.offer(i, "a", "d", "member", "g", "group", ("g", "ac"), head=("g",), asserted_at=at, role=role,
                    counted="founder")


def prop(i="p", emitter="a", to="d", head="g", expires=100, role=None, obj="g", asserted=0):
    return ST.proposal(i, emitter, to, obj, head, expires, role=role, asserted_at=asserted)


def ac(i="ac", who="d", p="p"):
    return ST.answer(i, who, p, "g")


def members(S):
    return sorted(ST.Seats(S).holders("member", "g"))


# ---- the hand-written cases: (name, rows, the widening whose answer is read, the keys the room holds afterwards) ------
def admission_cases():
    p, a_ = prop(), ac()
    W = widen("w", "d", ("g",), ("ac",), 50)
    out = [
        ("a vouched admission: proposal, acceptance, widening before its end", [G, p, a_, W]),
        ("a standing acceptance that answers no proposal admits no one", [G, ST.accept("ac", "d", None, scope="member", obj="g"), widen("w", "d", ("g",), ("ac",), 50)]),
        ("no acceptance cited: the key signed the widening itself, which is no consent here", [G, p, ST.offer("w", "a", "d", "member", "g", "group", ("g",), head=("g",), policy=POL, cosigners=("b", "d"), asserted_at=50)]),
        ("a proposal whose emitter is no member at the head it names", [G, prop(emitter="x"), a_, W]),
        ("a proposal naming nobody concludes nothing (no open door)", [G, prop(to=None), a_, W]),
        ("a proposal for another key than the acceptor", [G, prop(to="e"), a_, W]),
        ("a proposal for another group", [G, ST.found("h", "a", ("a", "b", "c"), {"moderate": ("a",)}, cosigners=("b", "c")), prop(obj="h"), a_, W]),
        ("the key declined the proposal and accepted it: both replies are contested", [G, p, a_, ST.decline("dc", "d", "p"), widen("w", "d", ("g",), ("ac", "dc"), 50)]),
        ("the emitter withdrew the proposal", [G, p, a_, ST.withdraw("wd", "a", "p", ("p",)), widen("w", "d", ("g",), ("ac", "wd"), 50)]),
        # CC 3.1.3.2 (#121): a widening is judged over its own causal past; K's withdrawal of one reply ends the difference
        ("the key's decline withdrawn by the key in the widening's past: it seats",
         [G, p, a_, ST.decline("dc", "d", "p"), ST.withdraw("wr", "d", "dc", ("dc",)), widen("w", "d", ("g",), ("ac", "wr"), 50)]),
        ("the key's decline withdrawn, the withdrawal outside the widening's past: both replies",
         [G, p, a_, ST.decline("dc", "d", "p"), ST.withdraw("wr", "d", "dc", ("dc",)), widen("w", "d", ("g",), ("ac", "dc"), 50)]),
        ("a stranger's withdrawal of the key's decline is none: both replies",
         [G, p, a_, ST.decline("dc", "d", "p"), ST.withdraw("wr", "z", "dc", ("dc",)), widen("w", "d", ("g",), ("ac", "dc", "wr"), 50)]),
        ("the key's acceptance withdrawn, its decline standing: declined",
         [G, p, a_, ST.decline("dc", "d", "p"), ST.withdraw("wr", "d", "ac", ("ac",)), widen("w", "d", ("g",), ("ac", "dc", "wr"), 50)]),
        ("the key's acceptance withdrawn, no decline: withdrawn (terminal)",
         [G, p, a_, ST.withdraw("wr", "d", "ac", ("ac",)), widen("w", "d", ("g",), ("ac", "wr"), 50)]),
        ("the widening after the proposal's end", [G, p, a_, widen("w", "d", ("g",), ("ac",), 150)]),
        ("the widening at the proposal's end", [G, p, a_, widen("w", "d", ("g",), ("ac",), 100)]),
        ("the widening states no instant", [G, p, a_, widen("w", "d", ("g",), ("ac",), None)]),
        ("the proposal states no end", [G, ST.proposal("p", "a", "d", "g", "g", None), a_, W]),
        ("the acceptance spent: a second widening in the same room cites it again",
         [G, p, a_, W, widen("w2", "d", ("w",), ("ac",), 60)]),
        ("a resigned member is not re-seated on the old acceptance",
         [G, p, a_, W, ST.resignation("rd", "d", "g", "w"), widen("w3", "d", ("w",), ("ac", "rd"), 70)]),
        ("a proposal's emitter removed after the head it names still vouches (read at that head, no instant)",
         [G, prop(emitter="c"), a_, ST.unseat("x", "a", "c", "member", "g", "group", ("g",), head=("g",), policy=REMOVE, cosigners=("b",)),
          widen("w", "d", ("x",), ("ac",), 50)]),
        ("an offer to a member already active needs no acceptance (a role change is no growth)", [G, ST.offer("w", "a", "b", "member", "g", "group", ("g",), head=("g",), policy=POL, cosigners=("c",), asserted_at=50)]),
        # `role: member` on a member-scope row is no role (the role equals the scope; Server's invite states it)
        ("a community's admission stating role member on proposal and widening, as with no role",
         [G, prop(role="member"), a_, widen("w", "d", ("g",), ("ac",), 50, role="member")]),
        ("a community's widening stating role member over a proposal stating none",
         [G, p, a_, widen("w", "d", ("g",), ("ac",), 50, role="member")]),
        ("a community's proposal stating role member, its widening none",
         [G, prop(role="member"), a_, W]),
        ("a family's admission stating role member on proposal and widening, as with no role",
         [GF, prop(role="member"), a_, fwiden("w", 50, role="member")]),
        ("a community's widening stating role founder concludes nothing",
         [G, p, a_, widen("w", "d", ("g",), ("ac",), 50, role="founder")]),
    ]
    return out


DAY = ST.DAY_SECONDS
BAD = ST.PROPOSAL_EXPIRY_INVALID


def expiry_cases():
    """CC 3.1.3.2 "Decline, withdrawal, expiry": "`expires_at` is REQUIRED on a proposal, after its `asserted_at` and at
    most 30 days later." (name, rows, the widening `w` concludes, the door's refusal of acceptance `ac`, the proposal's
    state at `now` 50 (or the case's), the reason proposal_expiry_reason gives, None if valid). A proposal that is not a
    valid one is never accepted, never widened and never waits: its answer is terminal, whatever the replies say."""
    a_ = ac()
    def one(name, pr, at=50, widening=True, extra=(), state_now=50, tok=None, st_expect=None):
        W = widen("w", "d", ("g",), ("ac",), at)
        rows = [G, pr, a_] + list(extra) + ([W] if widening else [])
        bad = ST.proposal_expiry_reason(pr)
        return (name, rows, bad is None and widening and tok is None, BAD if bad else None, bad)
    cases = []
    P = lambda **kw: prop(**kw)
    cases.append(one("the end exactly 30 days after the instant is valid", P(asserted=0, expires=30 * DAY)))
    cases.append(one("the end one second over 30 days is not valid", P(asserted=0, expires=30 * DAY + 1)))
    cases.append(one("30 days read from the proposal's own instant: valid", P(asserted=1000, expires=1000 + 30 * DAY), at=1500))
    cases.append(one("30 days and a second from the proposal's own instant: not valid", P(asserted=1000, expires=1001 + 30 * DAY), at=1500))
    cases.append(one("a year out: not valid, the widening seats nobody", P(asserted=0, expires=365 * DAY)))
    cases.append(one("the end one second after the instant is valid", P(asserted=1000, expires=1001), at=1000))
    cases.append(one("an end equal to the instant is not valid", P(asserted=1000, expires=1000), at=500))
    cases.append(one("an end before the instant is not valid", P(asserted=1000, expires=900), at=500))
    cases.append(one("no end stated is not valid", P(asserted=0, expires=None)))
    cases.append(one("no instant stated is not valid (a fact not given is a fact missing)", P(asserted=None, expires=100)))
    cases.append(one("neither stated is not valid", P(asserted=None, expires=None)))
    cases.append(one("a negative instant with a valid end after it", P(asserted=-100, expires=100), at=50))
    return cases



# ---- one key, several owner bindings: a person's and a room key's (OWNERS.md; the Constitution's answer of 2026-12-24) ------
# "A person's binding gives the owner outside rooms; in a room the owner is the room key bound there; two owners of one kind are none."
# Rooms r1, r2, r3 have a voice each (room keys p1r, p2r, p3r; r1 has a second voice's key p1s); `pu`, `pv` are voices that state
# no room. o1 is a person. (name, rows, general owner of N, {room: owner in room})
OS_ = ST.offer("OS", "o1", ("o1",), "self", "@", "self", identity=("user",))
V = lambda i, k, room: ST.offer(i, k, (k,), "key", "@", "self", **({"room": room} if room else {}))
V1, V1B, V2, V3, VU, VV = V("V1", "p1r", "r1"), V("V1B", "p1s", "r1"), V("V2", "p2r", "r2"), V("V3", "p3r", "r3"), V("VU", "pu", None), V("VV", "pv", None)
BIND = lambda i, owner, v=None, names=(), node="N": ST.offer(i, node, owner, "owner", node, "self", tuple(names) + ((v,) if v else ()), cosigners=(owner,))
BG, B1, B1B, B2, B3, BU, BV = (BIND("bg", "o1", "OS"), BIND("br1", "p1r", "V1"), BIND("br1b", "p1s", "V1B"), BIND("br2", "p2r", "V2"),
                                BIND("br3", "p3r", "V3"), BIND("bu", "pu", "VU"), BIND("bv", "pv", "VV"))
VOICES = [OS_, V1, V1B, V2, V3, VU, VV]
ALLN = lambda **kw: {"r1": None, "r2": None, "r3": None, None: None, **kw}
OWNER_CLASS_CASES = [
    ("the person's binding and one room's: the general owner is the person, the owner in that room its room key; other rooms none",
     VOICES + [BG, B1], "o1", ALLN(r1="p1r")),
    ("the same rows in the other order of naming (the room binding names the person's)", VOICES + [B1, dict(BG, names=("OS", "br1"))], "o1", ALLN(r1="p1r")),
    ("the person's binding after the room's, naming it: still two classes, neither ends the other", VOICES + [B1, dict(BG, names=("OS", "br1"))], "o1", ALLN(r1="p1r")),
    ("the room binding naming the person's binding: it re-binds nothing of the person's", VOICES + [BG, dict(B1, names=("V1", "bg"))], "o1", ALLN(r1="p1r")),
    ("the person's binding and bindings in three rooms: each room its own owner, the general the person", VOICES + [BG, B1, B2, B3], "o1",
     ALLN(r1="p1r", r2="p2r", r3="p3r")),
    ("the person's binding and bindings in two rooms", VOICES + [BG, B1, B2], "o1", ALLN(r1="p1r", r2="p2r")),
    ("a room binding alone (as before): a key that lives in one room only, the general answer is its room key", VOICES + [B1], "p1r", ALLN(r1="p1r")),
    ("bindings in two rooms and none by a person: no general owner (a key bound in two rooms), each room its own",
     VOICES + [B1, B2], None, ALLN(r1="p1r", r2="p2r")),
    ("bindings in three rooms and none by a person: no general owner", VOICES + [B1, B2, B3], None, ALLN(r1="p1r", r2="p2r", r3="p3r")),
    ("the person's binding withdrawn: a room binding never takes its place for the general question",
     VOICES + [BG, B1, ST.withdraw("wbg", "o1", "bg", ("bg",))], None, ALLN(r1="p1r")),
    ("two voices of one room both bind N: none in that room, and none in general", VOICES + [B1, B1B], None, ALLN()),
    ("the same beside the person's binding: the person is the general owner, the room has none", VOICES + [BG, B1, B1B], "o1", ALLN()),
    ("a room key's later binding in its own room re-binds within the class: p1s replaces p1r in r1",
     VOICES + [BG, B1, dict(B1B, names=("V1B", "br1"))], "o1", ALLN(r1="p1s")),
    ("one key seated in two voices of two rooms (V1 of r1 and V2x of r2, both seat p1r): the voice is the least row id, so r1, whatever the order of the rows",
     VOICES + [ST.offer("V2x", "p1r", ("p1r",), "key", "@", "self", room="r2"), BIND("bq", "p1r", "V2x")], "p1r", ALLN(r1="p1r")),
    ("voices stating no room are one class: one binding by such a voice reads in room None", VOICES + [BG, BU], "o1", {**ALLN(), None: "pu"}),
    ("two voices stating no room both bind: rivals, none", VOICES + [BG, BU, BV], "o1", {**ALLN(), None: None}),
    ("a room binding by a voice stating no room alone: the general owner is its room key", VOICES + [BU], "pu", {**ALLN(), None: "pu"}),
    ("a room key and a voice stating no room, none by a person: two classes, no general owner", VOICES + [B1, BU], None, {**ALLN(r1="p1r"), None: "pu"}),
]


def owner_class_answer(rows):
    S = state(rows)
    rooms = {"r1", "r2", "r3", None}
    got = {r: ST.live_owner_in(S, "N", r) for r in rooms}
    return ST.live_owner(S, "N"), got



def expiry_state_cases():
    """The proposal's state under the shape rule: (name, rows, proposal, now, token). `invalid` is terminal: it beats
    pending, accepted, declined, contested, withdrawn, expired and joined."""
    a_ = ac()
    bad = lambda **kw: prop(**dict(dict(asserted=0, expires=40 * DAY), **kw))
    ok = prop(asserted=0, expires=30 * DAY)
    dc = ST.decline("dc", "d", "p")
    wd = ST.withdraw("wd", "a", "p", ("p",))
    W = widen("w", "d", ("g",), ("ac",), 50)
    return [
        ("a valid proposal at 30 days: pending", [G, ok], "p", 50, "pending"),
        ("a valid proposal at 30 days: accepted", [G, ok, a_], "p", 50, "accepted"),
        ("a valid proposal at 30 days: expired at its end", [G, ok], "p", 30 * DAY, "expired"),
        ("invalid (too long): never pending", [G, bad()], "p", 50, "invalid"),
        ("invalid (too long): never accepted", [G, bad(), a_], "p", 50, "invalid"),
        ("invalid (too long): never joined", [G, bad(), a_, W], "p", 50, "invalid"),
        ("invalid (too long): a decline does not make it declined", [G, bad(), dc], "p", 50, "invalid"),
        ("invalid (too long): both replies are not contested", [G, bad(), a_, dc], "p", 50, "invalid"),
        ("invalid (too long): a withdrawal does not make it withdrawn", [G, bad(), wd], "p", 50, "invalid"),
        ("invalid (too long): past any time it is invalid, not expired", [G, bad()], "p", 50 * DAY, "invalid"),
        ("invalid (no instant): never pending", [G, bad(asserted=None, expires=100)], "p", 50, "invalid"),
        ("invalid (end not after the instant)", [G, bad(asserted=100, expires=100)], "p", 50, "invalid"),
        ("invalid (no end)", [G, bad(expires=None)], "p", 50, "invalid"),
        ("an invalid proposal's emitter who vouches for no one: not_a_proposal comes first", [G, bad(emitter="x")], "p", 50, "not_a_proposal"),
        ("an invalid proposal not held: waits", [G], "p", 50, "waits"),
    ]


def orders(rows):
    """The rows in the order given, reversed and rotated: the answer is independent of arrival order."""
    rows = list(rows)
    yield rows
    yield rows[::-1]
    for i in (1, len(rows) // 2):
        yield rows[i:] + rows[:i]


def state_cases():
    """An invitation's state (proposal_state): (name, rows, the proposal, now, token, the id it names or None). The
    proposal `p` ends at 100; `now` is the caller's instant."""
    p, a_ = prop(), ac()
    W = widen("w", "d", ("g",), ("ac",), 50)
    wb = widen("wb", "d", ("g",), ("ac",), 60, signers=("b", "c"))
    dc, wd = ST.decline("dc", "d", "p"), ST.withdraw("wd", "a", "p", ("p",))
    return [
        ("the proposal is not held", [G], "p", 50, "waits", "p"),
        ("the row is no proposal", [G, p], "g", 50, "not_a_proposal", None),
        ("a proposal whose emitter vouches for no one", [G, prop(emitter="x")], "p", 50, "not_a_proposal", None),
        ("open and before its end", [G, p], "p", 50, "pending", None),
        ("open one instant before its end", [G, p], "p", 99, "pending", None),
        ("open at its end: expired", [G, p], "p", 100, "expired", None),
        ("open after its end: expired", [G, p], "p", 500, "expired", None),
        # CC 3.1.3.2: an end is REQUIRED, so a proposal stating none is not valid (terminal), no longer an expired one
        ("a proposal stating no end: invalid", [G, ST.proposal("p", "a", "d", "g", "g", None)], "p", 0, "invalid", None),
        ("a reply of another key is none", [G, p, ST.answer("ace", "e", "p", "g")], "p", 50, "pending", None),
        ("accepted before its end", [G, p, a_], "p", 50, "accepted", "ac"),
        ("accepted, then time past its end: still accepted", [G, p, a_], "p", 500, "accepted", "ac"),
        ("declined before its end", [G, p, dc], "p", 50, "declined", None),
        ("declined, then time past its end: declined", [G, p, dc], "p", 500, "declined", None),
        ("both replies held: contested", [G, p, a_, dc], "p", 50, "contested", None),
        ("both replies held, past its end: contested", [G, p, a_, dc], "p", 500, "contested", None),
        ("withdrawn by its emitter", [G, p, wd], "p", 50, "withdrawn", None),
        # CC 3.1.3.2 (#121): a reply its key withdrew is not read
        ("decline withdrawn by its key, acceptance held: accepted", [G, p, a_, dc, ST.withdraw("wr", "d", "dc", ("dc",))], "p", 50, "accepted", "ac"),
        ("acceptance withdrawn by its key, decline held: declined", [G, p, a_, dc, ST.withdraw("wr", "d", "ac", ("ac",))], "p", 50, "declined", None),
        ("both replies withdrawn by their key: pending",
         [G, p, a_, dc, ST.withdraw("wr", "d", "ac", ("ac",)), ST.withdraw("wq", "d", "dc", ("dc",))], "p", 50, "pending", None),
        ("acceptance withdrawn by its key, no decline: pending", [G, p, a_, ST.withdraw("wr", "d", "ac", ("ac",))], "p", 50, "pending", None),
        ("a stranger's withdrawal of the decline is none: contested", [G, p, a_, dc, ST.withdraw("wz", "z", "dc", ("dc",))], "p", 50, "contested", None),
        ("a stranger's withdrawal is none", [G, p, ST.withdraw("wz", "z", "p", ("p",))], "p", 50, "pending", None),
        ("withdrawn after an acceptance", [G, p, a_, wd], "p", 50, "withdrawn", None),
        ("withdrawn beats a decline", [G, p, dc, wd], "p", 50, "withdrawn", None),
        ("withdrawn beats contested", [G, p, a_, dc, wd], "p", 50, "withdrawn", None),
        ("withdrawn past its end", [G, p, wd], "p", 500, "withdrawn", None),
        ("joined: a concluded widening seats the invitee", [G, p, a_, W], "p", 50, "joined", "w"),
        ("joined, then time past its end: joined", [G, p, a_, W], "p", 500, "joined", "w"),
        ("joined beats accepted (the acceptance it cites)", [G, p, a_, W], "p", 60, "joined", "w"),
        ("a withdrawal concurrent with the widening: joined, the join stands", [G, p, a_, W, wd], "p", 50, "joined", "w"),
        ("a widening after its end seats no one: accepted", [G, p, a_, widen("w", "d", ("g",), ("ac",), 150)], "p", 150, "accepted", "ac"),
        ("two concurrent widenings of one acceptance are contested: accepted, not joined", [G, p, a_, W, wb], "p", 50, "accepted", "ac"),
    ]


def lone_state_cases():
    """An invitation's state where a family's lone admission landed and stands (proposal_state, `joined`, the landing its row): the
    rows of check_family_lone_admit's case 1 (the window's own rows, which the crate's state fixture does not carry), and the same
    one second short of the window (the landing concludes nothing, so the invitation is accepted). MUTATION lone_joined_unread."""
    import check_family_lone_admit as FL
    return [
        ("a family's lone admission landed at the window: joined, by the landing", FL.lone(FL.W), "p", 50, "joined", "l"),
        ("the landing one second short of the window concludes nothing: accepted, by the acceptance", FL.lone(FL.W - 1), "p", 50, "accepted", "ac"),
    ]


def state_answer(rows, pid, now):
    S = state(rows)
    return ST.proposal_state(S, pid, now)


def contested_cases():
    """Two concurrent widenings spending one acceptance (Admission (5)): contested, neither seats its key, in both row
    orders; one with the other in its past is the spent acceptance; a row naming both decides. (name, rows, members)."""
    p, a_ = prop(), ac()
    w = widen("w", "d", ("g",), ("ac",), 50)
    wb = widen("wb", "d", ("g",), ("ac",), 60, signers=("b", "c"))
    p2, a2 = prop("p2", "a", "e"), ac("ac2", "e", "p2")
    decide = widen("wd2", "e", ("w", "wb"), ("ac2", "p2"), 70)
    rival = widen("wd3", "e", ("g",), ("ac2", "p2"), 71, signers=("b", "c"))      # spends ac2 too, concurrent with decide
    H2 = ST.found("h", "a", ("a", "b", "c"), {"moderate": ("a",)}, cosigners=("b", "c"))
    ph, ach = ST.proposal("ph", "a", "e", "h", "h", 100), ST.answer("ach", "e", "ph", "h")
    other = ST.offer("wh", "a", "e", "member", "h", "group", ("h", "w", "wb", "ach", "ph"), head=("h",), policy=POL,
                     cosigners=("b",), asserted_at=70)
    return [
        ("two concurrent widenings citing one acceptance are contested: neither seats", [G, p, a_, w, wb], ["a", "b", "c"]),
        ("the same rows in the other order", [G, p, a_, wb, w], ["a", "b", "c"]),
        ("a widening alone seats its key", [G, p, a_, w], ["a", "b", "c", "d"]),
        ("two widenings of one key by two acceptances of two proposals are not contested",
         [G, p, a_, w, prop("pb", "b", "d"), ac("acb", "d", "pb"), widen("wb", "d", ("g",), ("acb",), 60, signers=("b", "c"))],
         ["a", "b", "c", "d"]),
        ("a row naming both widenings decides: neither is contested from it on", [G, p, a_, w, wb, p2, a2, decide],
         ["a", "b", "c", "d", "e"]),
        # F9: the deciding row is over the SAME group, and is itself neither void nor contested
        ("a row of another group naming both widenings decides nothing", [G, p, a_, w, wb, H2, ph, ach, other], ["a", "b", "c"]),
        ("a deciding row that is itself contested decides nothing", [G, p, a_, w, wb, p2, a2, decide, rival],
         ["a", "b", "c"]),
        ("the same rows in the other order", [rival, decide, a2, p2, wb, w, a_, p, G], ["a", "b", "c"]),
    ]


def owner_cases():
    reg = lambda who, ident: ST.offer("r" + who, who, who, "registered", who, "self", identity=tuple(ident))
    # the wire binding names no row: the owner's registration is never in its past (`names` kept for the case text)
    bind = lambda i, node, owner, names: ST.offer(i, node, owner, "owner", node, "self", (), cosigners=(owner,))
    # a person's genesis record as the founding of its self roster: rows "r<key>" (id), signed by `signer`, `to` the key
    found = lambda who, signer, ident: ST.offer("r" + who, signer, who, "self", "@", "self", identity=tuple(ident))
    return [
        ("an owner with a user registration", [reg("o", ("user",)), bind("b", "n", "o", ("ro",))]),
        ("an owner with no registration", [bind("b", "n", "o", ())]),
        ("an owner whose identity type is accord_holder only", [reg("o", ("accord_holder",)), bind("b", "n", "o", ("ro",))]),
        ("an owner whose identity type is {user, accord_holder}", [reg("o", ("user", "accord_holder")), bind("b", "n", "o", ("ro",))]),
        ("an owner that is an agent", [reg("o", ("agent",)), bind("b", "n", "o", ("ro",))]),
        # the owner's ONLY person evidence is the founding of its self roster (a person's genesis `key:record`)
        ("an owner whose genesis record founds its self roster binds a node", [found("o", "o", ("user",)), bind("b", "n", "o", ("ro",))]),
        ("an owner whose genesis founding is listed after its binding", [bind("b", "n", "o", ("ro",)), found("o", "o", ("user",))]),
        ("a founding that is no user registration (agent-typed) owns nothing", [found("o", "o", ("agent",)), bind("b", "n", "o", ("ro",))]),
        ("the same agent-typed founding, the other order", [bind("b", "n", "o", ("ro",)), found("o", "o", ("agent",))]),
        ("a founding another key signed is no registration of the owner", [found("o", "x", ("user",)), bind("b", "n", "o", ("ro",))]),
        ("the same foreign founding, the other order", [bind("b", "n", "o", ("ro",)), found("o", "x", ("user",))]),
        ("an owner that is itself steward-bound",
         [reg("o", ("user",)), reg("s", ("user",)), bind("bo", "o", "s", ("ro", "rs")), bind("b", "n", "o", ("ro", "bo"))]),
        # the reading, not the row, asks the registration: it concludes before the registration arrives, owns once held
        ("a binding naming nothing listed before the owner's registered record", [bind("b", "n", "o", ()), reg("o", ("user",))]),
        ("the same binding listed before an accord_holder-only record", [bind("b", "n", "o", ()), reg("o", ("accord_holder",))]),
        ("the same binding listed before an agent record", [bind("b", "n", "o", ()), reg("o", ("agent",))]),
        ("an agent-typed owner: the binding concludes, the reading gives no owner", [bind("b", "n", "o", ()), reg("o", ("agent", "node"))]),
    ]


def owner_person_units():
    """owner_is_person read straight over a past (F13): (name, past rows, owner, want). The rule's own rows (a
    registration another key signed does not conclude) never put such a row in a past, so the reading is tested on its
    own: the registration is the owner key's own record; a withdrawal frees a steward-bound key only if admitted."""
    reg = lambda i, signer, who: ST.offer(i, signer, who, "registered", who, "self", identity=("user",))
    bo = ST.offer("bo", "o", "s", "owner", "o", "self", ("ro",), cosigners=("s",))
    found = lambda i, signer, ident: ST.offer(i, signer, "o", "self", "@", "self", identity=ident)   # a self roster's founding
    return [
        ("a user registration the owner key signed", [reg("ro", "o", "o")], "o", True),
        ("a user registration another key signed over it", [reg("ro", "x", "o")], "o", False),
        ("the founding of its self roster, user-typed, signed by the owner (no registered offer)", [found("ro", "o", ("user",))], "o", True),
        ("the founding, agent-typed", [found("ro", "o", ("agent",))], "o", False),
        ("the founding another key signed", [found("ro", "x", ("user",))], "o", False),
        ("the founding of another key's roster", [dict(found("ro", "o", ("user",)), to=("z",))], "o", False),
        ("a founding of a community scope is no self roster", [dict(found("ro", "o", ("user",)), scope="member")], "o", False),
        ("a voice's founding (scope key) is no person's registration: room keys own by route (b)",
         [ST.offer("ro", "o", "o", "key", "@", "self", identity=("user",))], "o", False),
        ("the founding, steward-bound", [found("ro", "o", ("user",)), bo], "o", False),
        ("steward-bound: a binding of the owner by itself to another", [reg("ro", "o", "o"), bo], "o", False),
        ("its own withdrawal of the binding frees it", [reg("ro", "o", "o"), bo, ST.withdraw("wo", "o", "bo", ("bo",))], "o", True),
        ("the steward's withdrawal frees it too", [reg("ro", "o", "o"), bo, ST.withdraw("ws", "s", "bo", ("bo",))], "o", True),
        ("a stranger's withdrawal is none: still bound", [reg("ro", "o", "o"), bo, ST.withdraw("wz", "z", "bo", ("bo",))], "o", False),
    ]


def owner_room_cases():
    """An owner binding in a private room, under room keys (CC 3.2): the owner is a room key with a live `key` seat in a
    voice that is no agent's. (name, rows)."""
    voice = lambda ident=(): ST.offer("vA", "d1", ("d1",), "key", "@", "self", identity=tuple(ident))
    bind = lambda names: ST.offer("b", "n", "d1", "owner", "n", "self", (), cosigners=("d1",))
    return [
        ("an in-room binding by a member's room key", [voice(), bind(("vA",))]),
        ("an in-room binding by an agent's room key", [voice(("agent",)), bind(("vA",))]),
        ("an in-room binding by a room key whose seat ended", [voice(), ST.withdraw("wv", "d1", "vA", ("vA",)), bind(("vA", "wv"))]),
        ("an in-room binding by a key in no voice roster", [bind(())]),
    ]


def resignation_cases():
    adm = [G, prop(), ac(), widen("w", "d", ("g",), ("ac",), 50)]
    return [
        ("a member resigns at the head that seats it", adm + [ST.resignation("r", "d", "g", "w")]),
        ("a resignation at a head before the stay: concludes nothing", adm + [ST.resignation("r", "d", "g", "g")]),
        ("a second resignation at the same head: no second end", adm + [ST.resignation("r", "d", "g", "w"), ST.resignation("r2", "d", "g", "w", ("r",))]),
        ("a founding member resigns", [G, ST.resignation("r", "a", "g", "g")]),
        ("a non-member resigns", [G, ST.resignation("r", "z", "g", "g")]),
        ("a resignation naming a scope concludes nothing", [G, dict(ST.resignation("r", "a", "g", "g"), scope="member")]),
        ("a resignation naming no head concludes nothing", [G, dict(ST.resignation("r", "a", "g", "g"), head=())]),
    ]


RIVALS = [
    ("two concurrent first key records of one genesis key: a reference by its id answers rivals, never a pick",
     [ST.offer("fa", "k1", "k1", "self", "@", "self", group_id="K"), ST.offer("fb", "k1", "k1", "self", "@", "self", group_id="K")], "K"),
    ("one first key record: the reference names it", [ST.offer("fa", "k1", "k1", "self", "@", "self", group_id="K")], "K"),
]


def contested_answer(name):
    for n, rows, want in contested_cases():
        if n == name:
            return rows, want


def case_answer(rows):
    S = state(rows)
    return {"c": [bool(S.C[r["id"]]) for r in S.rows], "members": members(S)}


def rival_answer(rows, gid):
    return ST.group_of(rows, gid)


# ---- the bounded rooms and the oracle ---------------------------------------------------------------------------------
def histories():
    for emitter, late, decl, wdr, spent in itertools.product(("a", "x"), (0, 1), (0, 1), (0, 1), (0, 1)):
        rows = [G, prop(emitter=emitter), ac()]
        names, heads = ["ac"], ("g",)
        if decl:
            rows.append(ST.decline("dc", "d", "p"))
            names.append("dc")
        if wdr:
            rows.append(ST.withdraw("wd", emitter, "p", ("p",)))
            names.append("wd")
        if spent:
            rows.append(widen("w0", "d", ("g",), ("ac",), 10))
            heads = ("w0",)
        rows.append(widen("w", "d", heads, names, 150 if late else 50))
        yield (emitter, late, decl, wdr, spent), rows


def oracle(h):
    emitter, late, decl, wdr, spent = h
    vouched = emitter == "a"
    first = vouched and not decl                      # the first widening (asserted 10, no role, withdrawal unread by it)
    ok = vouched and not decl and not wdr and not late
    return ok and not (spent and first)


def check(plant=None):
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    bad, n = [], 0
    try:
        for h, rows in histories():
            S = state(rows)
            got = bool(S.C["w"])
            n += 1
            if got != oracle(h): bad.append(("oracle", h, got))
            if (got or bool(S.C.get("w0"))) != ("d" in members(S)): bad.append(("seats", h))
        for name, rows, want in contested_cases():
            if case_answer(rows)["members"] != want: bad.append(("contested", name))
        for name, rows, pid, now, tok, who in state_cases() + lone_state_cases():
            if state_answer(rows, pid, now) != (tok, who): bad.append(("state", name, state_answer(rows, pid, now)))
        for name, rows, ok, door, reason in expiry_cases():
            for rs in orders(rows):
                S = state(rs)
                if bool(S.C["w"]) != ok: bad.append(("expiry widening", name))
                P = list(S.Cs)
                if ST.widening_enabled(P, lambda a, b, S=S: a in S.anc.get(b, ()), "ac", "d") not in (
                        (door,) if door else (None, "membership_acceptance_unresolved")): bad.append(("expiry door", name))
                if reason is not None and "d" in members(S): bad.append(("expiry seats", name))
                if ST.proposal_expiry_reason(next(r for r in rs if r["id"] == "p")) != reason: bad.append(("expiry reason", name))
        for name, rows, pid, now, tok in expiry_state_cases():
            for rs in orders(rows):
                if state_answer(rs, pid, now)[0] != tok: bad.append(("expiry state", name, state_answer(rs, pid, now)))
        for name, rows, gen, rm in OWNER_CLASS_CASES:
            for rs in orders(rows):
                if owner_class_answer(rs) != (gen, rm): bad.append(("owner class", name))
                if gen is not None and ("N" in ST.nodes_of(state(rs), gen)) != (gen == "o1" or gen == "p1r" or gen == "pu"):
                    bad.append(("nodes_of", name))
        for name, rows in admission_cases() + owner_cases() + owner_room_cases() + resignation_cases():
            if case_expected(name) is not None and case_answer(rows)["c"][-1] != case_expected(name): bad.append(("case", name))
            if name in OWNER and owner_of(rows) != OWNER[name]: bad.append(("owner", name, owner_of(rows)))
    finally:
        ST.MUT.clear(); ST.MUT.update(saved)
    return n, bad


# who owns node "n" in each owner case, the reading of the one owner reading over the rows held (the oracle: a table)
OWNER = {
    "an owner with a user registration": "o",
    "an owner with no registration": None,
    "an owner whose identity type is accord_holder only": None,
    "an owner whose identity type is {user, accord_holder}": "o",
    "an owner that is an agent": None,
    "an owner whose genesis record founds its self roster binds a node": "o",
    "an owner whose genesis founding is listed after its binding": "o",
    "a founding that is no user registration (agent-typed) owns nothing": None,
    "the same agent-typed founding, the other order": None,
    "a founding another key signed is no registration of the owner": None,
    "the same foreign founding, the other order": None,
    "an owner that is itself steward-bound": None,
    "a binding naming nothing listed before the owner's registered record": "o",
    "the same binding listed before an accord_holder-only record": None,
    "the same binding listed before an agent record": None,
    "an agent-typed owner: the binding concludes, the reading gives no owner": None,
    "an in-room binding by a member's room key": "d1",
    "an in-room binding by an agent's room key": None,
    "an in-room binding by a room key whose seat ended": None,
    "an in-room binding by a key in no voice roster": None,
}


def owner_of(rows):
    ST.PRESENT.append(False)       # the rows state their own registrations, or their absence
    try: return ST.Seats(state(rows)).owner("n")
    finally: ST.PRESENT.pop()


# what each hand-written case concludes for its last row (the widening, the binding or the resignation)
EXPECTED = {
    "a vouched admission: proposal, acceptance, widening before its end": True,
    "a standing acceptance that answers no proposal admits no one": False,
    "no acceptance cited: the key signed the widening itself, which is no consent here": False,
    "a proposal whose emitter is no member at the head it names": False,
    "a proposal naming nobody concludes nothing (no open door)": False,
    "a proposal for another key than the acceptor": False,
    "a proposal for another group": False,
    "the key declined the proposal and accepted it: both replies are contested": False,
    "the emitter withdrew the proposal": False,
    "the key's decline withdrawn by the key in the widening's past: it seats": True,
    "the key's decline withdrawn, the withdrawal outside the widening's past: both replies": False,
    "a stranger's withdrawal of the key's decline is none: both replies": False,
    "the key's acceptance withdrawn, its decline standing: declined": False,
    "the key's acceptance withdrawn, no decline: withdrawn (terminal)": False,
    "the widening after the proposal's end": False,
    "the widening at the proposal's end": False,
    "the widening states no instant": False,
    "the proposal states no end": False,
    "the acceptance spent: a second widening in the same room cites it again": False,
    "a resigned member is not re-seated on the old acceptance": False,
    "a proposal's emitter removed after the head it names still vouches (read at that head, no instant)": True,
    "an offer to a member already active needs no acceptance (a role change is no growth)": True,
    "a community's admission stating role member on proposal and widening, as with no role": True,
    "a community's widening stating role member over a proposal stating none": True,
    "a community's proposal stating role member, its widening none": True,
    "a family's admission stating role member on proposal and widening, as with no role": True,
    "a community's widening stating role founder concludes nothing": False,
    "an owner with a user registration": True,
    "an owner with no registration": True,
    "an owner whose identity type is accord_holder only": True,
    "an owner whose identity type is {user, accord_holder}": True,
    "an owner that is an agent": True,
    "an owner whose genesis record founds its self roster binds a node": True,
    "an owner whose genesis founding is listed after its binding": True,
    "a founding that is no user registration (agent-typed) owns nothing": True,
    "the same agent-typed founding, the other order": True,      # the last row is the founding (it concludes); the binding does not (main)
    "a founding another key signed is no registration of the owner": True,
    "the same foreign founding, the other order": True,
    "an owner that is itself steward-bound": True,
    "an in-room binding by a member's room key": True,
    "an in-room binding by an agent's room key": True,
    "an in-room binding by a room key whose seat ended": True,
    "an in-room binding by a key in no voice roster": True,
    "a binding naming nothing listed before the owner's registered record": True,
    "the same binding listed before an accord_holder-only record": True,
    "the same binding listed before an agent record": True,
    "an agent-typed owner: the binding concludes, the reading gives no owner": True,
    "a member resigns at the head that seats it": True,
    "a resignation at a head before the stay: concludes nothing": False,
    "a second resignation at the same head: no second end": False,
    "a founding member resigns": True,
    "a non-member resigns": False,
    "a resignation naming a scope concludes nothing": False,
    "a resignation naming no head concludes nothing": False,
}


def case_expected(name):
    return EXPECTED.get(name)


PLANTS = ("owner_founding_unread", "owner_voice_founding_read", "contested_decider_any_obj", "contested_decider_contested", "owner_registration_any_signer",
          "owner_withdrawal_any", "owner_room_key_unread", "owner_agent_room_key", "owner_seat_ends_unread", "contested_unread", "admission_unread", "proposal_names_nobody", "decline_unread", "withdrawn_unread", "expiry_unread",
          "vouch_unread", "spent_unread", "owner_any_key", "member_role_blocks", "list_row_held", "lone_joined_unread",
          "expiry_beats_accept", "decline_not_terminal", "joined_unread", "withdraw_unread",
          "reply_withdrawal_unread", "expiry_required_unread", "expiry_not_after_unread", "expiry_cap_unread",
          "asserted_missing_valid", "owner_classes_together", "owner_room_other_rooms", "owner_general_in_room",
          "rebind_across_classes", "owner_voice_first_row")


def main():
    n, bad = check()
    for b in bad: print("DIFFERENCE", b)
    for name, rows, want in contested_cases():
        if case_answer(rows)["members"] != want: bad.append(("contested", name, case_answer(rows)["members"]))
    for name, P, owner, want in owner_person_units():
        if ST.owner_is_person(P, owner) != want: bad.append(("owner_is_person", name))
    # the binding concludes on its own statements in every founding case, in either listing order (the reading is OWNER)
    for (name, rows), want in zip(owner_cases()[5:11], (True,) * 6):
        got = case_answer(rows)["c"][[r["id"] for r in state(rows).rows].index("b")]
        if got != want: bad.append(("founding binding", name, got))
    caught = 0
    for plant in PLANTS:
        _, hit = check(plant)
        if plant.startswith("owner_registration") or plant.startswith("owner_withdrawal") or plant in ("owner_founding_unread", "owner_voice_founding_read"):
            ST.MUT.add(plant)
            try: hit = [n for n, P, o, w in owner_person_units() if ST.owner_is_person(P, o) != w]
            finally: ST.MUT.discard(plant)
        caught += bool(hit)
        print("  plant %-22s %s" % (plant, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit: bad.append(("plant", plant))
    for name, rows, gid in RIVALS:
        got = rival_answer(rows, gid)
        want = ("rivals", ("fa", "fb")) if len(rows) == 2 else "fa"
        if got != want: bad.append(("rivals", name, got))
    print("RESULT: %s: %d histories, %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad else "%d problems" % len(bad), n,
             len(state_cases()) + len(expiry_cases()) + len(expiry_state_cases()) + len(OWNER_CLASS_CASES) + len(admission_cases()) + len(owner_cases()) + len(owner_room_cases()) + len(resignation_cases()) + len(RIVALS), caught, len(PLANTS)))
    return 1 if bad else 0


def fixture(with_refs):
    """The cases as a fixture: rows, which conclude, and the room's members; the rivals; the door's answers."""
    out = []
    for kind, cases in (("admission", admission_cases()), ("owner", owner_cases()), ("owner", owner_room_cases()), ("resignation", resignation_cases())):
        for name, rows in cases:
            refs = {}
            ans = case_answer(rows)
            out.append({"kind": kind, "name": name, "rows": with_refs(rows, refs), "refs": refs, "c": ans["c"],
                        "members": ans["members"], "want": EXPECTED[name], "ids": [r["id"] for r in state(rows).rows]})
            if kind == "owner": out[-1]["owner"] = owner_of(rows)      # the one owner reading of node n, None if none
    rivals = []
    for name, rows, want in contested_cases():
        refs = {}
        ans = case_answer(rows)
        out.append({"kind": "contested", "name": name, "rows": with_refs(rows, refs), "refs": refs, "c": ans["c"],
                    "members": ans["members"], "want": ans["c"][-1], "ids": [r["id"] for r in state(rows).rows],
                    "contested": sorted(list(pr) for pr in ST.Seats(state(rows)).contested)})
    for name, rows, gid in RIVALS:
        refs = {}
        got = rival_answer(rows, gid)
        rivals.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "id": gid,
                       "c": case_answer(rows)["c"], "rivals": list(got[1]) if isinstance(got, tuple) else None,
                       "group": got if isinstance(got, str) else None})
    # the door's answers over the first case's rows: each acceptance, as widening_enabled gives it
    door = []
    for name, rows in admission_cases():
        S = state(rows)
        P = list(S.Cs)
        past = lambda a, b, S=S: a in S.anc.get(b, ())
        for r in S.rows:
            if r["kind"] == "accept" and r.get("answers") is not None:
                door.append({"case": name, "acceptance": r["id"], "signer": r["signer"],
                             "refusal": ST.widening_enabled(P, past, r["id"], r["signer"])})
    states = []
    for name, rows, pid, now, tok, who in state_cases():
        refs = {}
        states.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "proposal": pid, "now": now,
                       "state": tok, "id": who})
    return {"cases": out, "rivals": rivals, "door": door, "states": states}


if __name__ == "__main__":
    sys.exit(main())
