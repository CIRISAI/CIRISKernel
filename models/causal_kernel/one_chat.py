"""
one_chat.py: which of two persons' rooms of two is "the chat" (ONE_CHAT.md; proofs/TwoRoom.lean; the crate's `one_chat` module).

    chat(S, a, b, facts) -> {"chat": room id | None, "rooms": [...], "open": [room ids], "unread": [(room id, (what is missing, ...))],
                             "half": [...]}

S is the concluded state (causal_kernel.State) of the rows the reader holds; a and b the two PERSONS (identity keys, the key a person is
named by: seat.person_key). `facts` (the host's, the only facts that are not rows): {"voices": {room: {person: voice}}}: in a PRIVATE room
the person behind a room key is no row (roomkey.py: no kernel answer reads a binding), so which voice of the room is a's, and which is b's,
is the host's fact, as in refused_peer. An unset one makes the room UNREAD, never "not in it".

The rule (TwoRoom.lean `chat`, proved): among the rooms of two both persons are seated in NOW, the one whose founding row is dated last, then
the greatest room id. No invitation, no clock, no arrival order and no mark is an input.
  * a room of two is a fact of its FOUNDING row (its first version states `cohort_subkind: pair`, CC 3.2; for a room founded before that member existed the host's bridge `pair_before`; nothing else makes a room one: a room that shrank to two is not);
  * the date is the founding row's own stated one (`asserted_at`), never an admission or arrival time of the reader;
  * a person is seated in a room where a LIVE key of theirs (not revoked, not evicted: the kernel's own reading, no instant) is on the room's live roster now (seat.live_roster: every removal, resignation and
    seating again is read); the person of a key is read over the held rows (refused_peer._seated_now), and in a private room the person's voice
    is the fact above;
  * `rooms`: every room of two both persons are or were seated in (a client shows the messages of all of them); `half`: the rooms of two only
    one of them is in now (to write in before there is a chat), by room id; `open`: the rooms that can still displace the choice: a held room of
    two founded later than the chat (any, where there is no chat) that cannot be read yet, and `unread` names what each lacks (the founding row
    not concluded; a voice; a date; two founding rows for the one room: the rival rooms are never picked between).
A room of two in which a third person is seated NOW is no candidate (TwoRoom's `Full`: what is written to the one must never be read by another): it stays in `rooms`, and `third` names it with the keys. A key whose person cannot be told (a key of no roster, in a private room a key whose voice the host did not state as the pair's) counts as possibly a third: the room is unread (`("person", room, key)`) and open, never the chat. While a room is in `open`, a host founds no new room for the pair and accepts no invitation into one (a new room is founded last and would be the chat for good).

MUTATIONS (each must change a case of check_one_chat.py):
    pair_unread (a room of two is any room both are in), pair_host_only, subkind_other_host, pair_later_read, pair_bridge_always, later_unread (the earlier founding wins), id_unread (the least id wins a tie),
    id_first (the id before the date), left_unread (a leaver still counts as seated), stated_unread (the date read is the node's own admission order),
    third_unread, third_unplaced_out, revoked_unread (a revoked key still seats its person), device_unread (a person is in only by their identity key, not a device), unread_in (an unreadable room is quietly out of `open`),
    voice_unread (a private room's voices are not read: the room is out), rival_picked (of two founding rows for one room the first is read),
    half_unread (a room only one is in is not named), ever_live_only (`rooms` forgets a room when the device seated in it ends), rooms_now_only (`rooms` lists only rooms both are seated in now), open_all (every
    unread room is open), open_earlier (an unread room founded earlier than the choice is open), date_unread_quiet (a room with no stated date
    is read as dated 0)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import refused_peer as RP  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()


def is_two(S, q):
    """A founding row is a room of two where ITS first version states `cohort_subkind: pair` (CC 3.2 "Canonical `cohort_subkind: pair`"; a later version
    changes nothing); where it states another value it is not, whatever the host says; where it states none at all, the host's bridge `pair_before` (a
    room founded before that member existed: the host's own record, not the Constitution's reading) is asked. MUTATIONS pair_host_only (only the host's
    fact is read), subkind_other_host (the host's fact overrides another value), pair_later_read (a later row of the room that states `pair` counts),
    pair_bridge_always (the host's fact is asked though the row states a value)."""
    sub = q.get("cohort_subkind")
    if "pair_host_only" in MUT:
        return q.get("pair_before") is True
    if "pair_later_read" in MUT and sub is None and any(x.get("obj") == q["id"] and x["id"] != q["id"] and x.get("cohort_subkind") == "pair" for x in S.rows):
        return True
    if sub == "pair" and "pair_bridge_always" not in MUT:
        return True
    if sub is None or "subkind_other_host" in MUT or "pair_bridge_always" in MUT:
        return q.get("pair_before") is True
    return False


def founding_of_two(S):
    """The held founding rows that are a room of two ([`is_two`]), by declared room (the row's `group_id`, else its own id): {room: [rows]}."""
    out = {}
    for q in S.rows:
        if q["kind"] == "offer" and q.get("obj") == q["id"] and (is_two(S, q) or "pair_unread" in MUT):
            out.setdefault(q.get("group_id") or q["id"], []).append(q)
    return out


def _name(S, room, person, facts):
    """The name `person` carries on the room's roster: themself, and in a private room the voice the host binds to them (None: unset)."""
    if "voice_unread" not in MUT and ST.private_room(S.by, room):
        return ((facts or {}).get("voices") or {}).get(room, {}).get(person)
    return person


def _keys_of(S, name):
    """Whether a key seats `name` on a self roster (RP._seated_now): the roster of an identity or of a voice."""
    if "revoked_unread" in MUT:
        return lambda k: k == name or k in ST.person_keys_ever(S, name)
    if "device_unread" in MUT:
        return lambda k: k == name
    return lambda k: name in RP._seated_now(S, k)


def seated(S, room, person, facts):
    """True | False | ("unread", what): a key of `person` is on the room's live roster now."""
    name = _name(S, room, person, facts)
    if name is None:
        return ("unread", ("voice", room, person))
    roster = ST.Seats(S).roster(room) if "revoked_unread" in MUT else ST.live_roster(S, room)
    if "left_unread" in MUT:
        roster = frozenset(k for q in S.Cs if q["kind"] == "offer" and q.get("obj") == room for k in q["to"])
    return any(_keys_of(S, name)(k) for k in sorted(roster))


def others(S, room, a, b, facts):
    """The keys on the room's live roster that are not a's or b's, as ("third", [keys]) where a person other than the pair is seated NOW, or
    ("unread", [keys]) where the person of a key cannot be told (a key of no roster, a key of the pair's and another's, or in a private room a key
    whose voice the host did not state as the pair's): possibly a third. None where every key is the pair's. TwoRoom's `Full`: no third person is seated.
    MUTATIONS third_unread (a third person is not read), third_unplaced_out (a key whose person cannot be told is not a third)."""
    if "third_unread" in MUT:
        return None
    private = ST.private_room(S.by, room)
    mine = {n for n in (_name(S, room, a, facts), _name(S, room, b, facts)) if n is not None}
    third, unsure = [], []
    for k in sorted(ST.live_roster(S, room)):
        ps = RP._seated_now(S, k)
        if private:
            # a voice stated as the pair's is the pair's; any other room key is not placed
            if ps & mine and not (ps - mine):
                continue
            unsure.append(k)
        elif ps and ps <= {a, b}:
            continue
        elif ps and not (ps & {a, b}):
            third.append(k)
        else:
            unsure.append(k)
    if third:
        return ("third", third)
    if unsure and "third_unplaced_out" not in MUT:
        return ("unread", unsure)
    return None


def ever(S, room, person, facts):
    """True | False | ("unread", what): the person is or was seated: a concluded seat of a key of theirs over the room, whatever came after: a key since
    revoked or taken off the person's own roster stays theirs here (seat.person_keys_ever), so the end of a device hides no room. MUTATION ever_live_only."""
    name = _name(S, room, person, facts)
    if name is None:
        return ("unread", ("voice", room, person))
    keys = frozenset(k for q in S.Cs for k in q.get("to", ()) if _keys_of(S, name)(k)) if "ever_live_only" in MUT else ST.person_keys_ever(S, name)
    return any(k in keys for q in S.Cs if q["kind"] == "offer" and q.get("obj") == room and q.get("scope") == "member" for k in q["to"])


def _date(q):
    if "stated_unread" in MUT:
        return len(q["names"])                       # a stand-in for the reader's own admission order
    d = q.get("asserted_at")
    return (0 if "date_unread_quiet" in MUT and d is None else d)


def _key(q):
    d = _date(q)
    if "id_first" in MUT:
        return (q["id"], d)
    if "id_unread" in MUT:
        return (d, "")
    return (d, q["id"])


def _after(k, chat_key):
    """Whether a room with order key k (date None: unknown) could displace a choice with key `chat_key` (None: no choice)."""
    if chat_key is None or k[0] is None:
        return True
    if "open_earlier" in MUT:
        return True
    return k > chat_key


def chat(S, a, b, facts=None):
    rooms, half, cands, unread, third = [], [], [], [], []
    for room, qs in sorted(founding_of_two(S).items()):
        if len(qs) > 1 and "rival_picked" not in MUT:
            unread.append((room, (("rivals", tuple(sorted(q["id"] for q in qs))),), None))
            continue
        q = qs[0] if "rival_picked" not in MUT else sorted(qs, key=lambda x: x["id"])[0]
        room = q["id"]                                    # the room's object: its founding row (a declared group_id only groups rivals)
        if not S.C.get(q["id"]):
            unread.append((room, (("founding", q["id"]),), _key(q)))
            continue
        sa, sb = seated(S, room, a, facts), seated(S, room, b, facts)
        miss = [x[1] for x in (sa, sb) if isinstance(x, tuple)]
        if miss:
            # an unread voice: the room is open only where the other person is not known to be out of it
            if sa is not False and sb is not False:
                unread.append((room, tuple(sorted(miss)), _key(q)))
            continue
        ea, eb = ever(S, room, a, facts), ever(S, room, b, facts)
        if (sa and sb) if "rooms_now_only" in MUT else (ea is True and eb is True):
            rooms.append(room)
        oth = others(S, room, a, b, facts) if (sa and sb) else None
        if oth and oth[0] == "third":
            third.append((room, tuple(oth[1])))
        elif oth:
            unread.append((room, tuple(("person", room, k) for k in oth[1]), _key(q)))
        elif sa and sb:
            if _date(q) is None:
                unread.append((room, (("date", q["id"]),), _key(q)))
            else:
                cands.append((_key(q), room))
        elif (sa or sb) and "half_unread" not in MUT:
            half.append(room)
    cands.sort()
    pick = (cands[0] if "later_unread" in MUT else cands[-1]) if cands else None
    if "id_unread" in MUT and cands:                       # the least id wins a tie of dates
        pick = min((c for c in cands if c[0][0] == cands[-1][0][0]), key=lambda c: c[1])
    ck = None if pick is None else pick[0]
    if "unread_in" in MUT:
        unread = []
    out_open = sorted(r for r, _, k in unread if "open_all" in MUT or k is None or _after(k, ck))
    return {"chat": None if pick is None else pick[1], "rooms": sorted(set(rooms)), "open": out_open,
            "unread": sorted((r, m) for r, m, _ in unread), "half": sorted(half), "third": sorted(third)}
