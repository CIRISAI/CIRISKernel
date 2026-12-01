"""
copy_row.py: WHAT A NODE DOES WITH A ROW FOR A PARTY, and who is no stranger to whom (kernel 0.6: Edge's asks K1, K2 and C;
CC 5 "What moves to a peer", "What a node holds from a stranger", "Who carries what"; CC 2.1; CC 3.3.7; CC 2.4.1.1).
The Rust twin is `copy::route`, `copy::between` and `copy::owner_confers_reads`.

route(row, party, link, W) -> (outcome, reads). `party` is "me" or ("peer", key). The outcome, a string:
    hold                 keep it (Keep::Bound)
    hold_evictable       keep it, a stranger's commons row no trusted row names: MAY be evicted at any time
    offer                send the row to the peer
    serve                send the file's bytes (Q14, pending: an answer of its own, apart from offer)
    park:X               hold it until row X arrives
    withdrawn:BY:RULE    a withdrawal in force retracts it (BY, the rule of CC 2.4.1.1)
    taken_down:ID        a takedown notice in force (the least id)
    lapsed               it has lapsed
    unplaced:TOKEN       no placement (the audience refusal's token, or "undecided")
    not_audience         the party is not in its audience (nor is it required, for me)
    no_consent           a replication-class row has no grant to the peer (Q15, pending)
    refused_bulk_on_shaped   a file of more than 64 KiB on a shaped-only link (CC 5.4.3)
The gates, the first that fires deciding: gone (withdrawn, taken down, lapsed; a withdrawal that waits parks) ->
a row it names not held (park) -> placement -> me: audience or required, else not_audience; a peer: audience (an
attributed link: audience.receives over the peer's live owner; any other link: a stranger, only the stranger set
STRANGER, or what the caller marks public, that the audience holds) -> the plane -> consent (attributed only, Q15)
-> serve (the bytes of a file asked for) or offer.

The link (`link`, Edge's facts, never derived): attributed (a node key or None), key_matches_row, announced (read by
nothing in 0.6: the relay tier's), shaping ("none" | "offering" | "shaped_only"), wants ("row" | "bytes"), size.
The readings (`W`, a dict, every key optional): roster {room: members}, persons {key: person}, owners {node: owner},
at_head {room: members at a row's own head}, withdrawn {id: (by, rule)}, withdraw_wait {id: row to wait on},
taken_down {id: [notices]}, lapsed [ids], lacks {id: row to wait on}, trusted [keys], named_by_trusted [ids],
required [ids], stranger_public [ids], replicated [ids], grants {(peer, id): grant id}, me.

reads: {"ids": [...], "keys": [...]}, sorted. What an answer depended on, so a caller re-asks exactly when a row it
read arrives or a row carrying a key it read arrives (K2): the row, the rows it names, its room, me, the peer, a
withdrawal, a takedown, a grant, a row waited on, a room read for a roster, a key read for a person or an owner.
The crate's fixture check asks that these are READ (a subset test), and that the named negatives are not.

between(t, a, b) -> (standing, reads): ("shared_room", room) | ("seat", binding row) | ("stranger",); Contact is
reserved and never produced (Q16). Readings `t`: rooms {key: [rooms]}, members {room: [keys]}, persons, owners,
seats {key: binding row}.

Planted breaks (MUT), each must change a case of check_copy.py:
    withdrawn_unread       a withdrawal is not read
    takedown_unread        a takedown is not read
    takedown_greatest      the greatest takedown id is named, not the least
    lapsed_unread          a lapse is not read
    wait_unread            a row that lacks a name is not parked
    withdraw_wait_unread   a withdrawal that waits is read as none
    stranger_gets_audience an unattributed link gets what the audience holds, not only the stranger set
    key_mismatch_unread    a transit key that is not the route row's is still attributed
    attributed_other       a link attributed to another key counts as this peer
    stranger_consent       the stranger set is held to consent
    consent_unread         a replication-class row moves with no grant (Q15)
    plane_unread           a large file crosses a shaped-only link
    plane_offering         a large file is refused on an offering link
    serve_unread           the bytes asked for are offered as the row (Q14)
    serve_any_family       the bytes of a row that is no file are served
    owner_unread           a peer's owner is not read (a row for the owner is not for its node)
    hold_everyone_bound    a stranger's commons row is bound
    hold_required_unread   a required row outside the audience is discarded
    hold_trust_unread      a trusted signer's commons row is evictable
    reads_names_unread     the rows a row names are not read
    reads_room_unread      the room read for a roster is not read
    reads_key_unread       the peer's key is not read
    between_room_unread    a shared room is not read
    between_member_only    a room both receive only through a person counts for neither
    between_seat_unread    a serve seat is no standing
    between_contact         a contact is produced
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402

MUT = set()
EVERYONE = AU.EVERYONE
FILE_FAMILY = "file:{version}"
MAX_FILE = 65536
STRANGER = ("key:record", "key:revocation", "identity:occurrence", "identity:occurrence_revocation",
            "accord:invoke:constitutional:{halt_id}", "accord:invoke:drill:{drill_id}",
            "accord:invoke:notify:{notify_id}", "accord:lifecycle", "accord:lifecycle:{kind}")


def link(attributed=None, key_matches_row=True, announced=True, shaping="offering", wants="row", size=0):
    return {"attributed": attributed, "key_matches_row": key_matches_row, "announced": announced,
            "shaping": shaping, "wants": wants, "size": size}


def _persons(W):
    ps = W.get("persons") or {}
    return AU.Persons(lambda k: ps.get(k), lambda p: frozenset(k for k, v in ps.items() if v == p))


def _holds(a, k):
    return a == EVERYONE or k in a


def route(row, party, lk, W):
    ids, keys = set(), set()
    me = W.get("me", "me")
    ids.add(row["id"])
    if "reads_names_unread" not in MUT:
        ids.update(row.get("names", ()))
    if row.get("room") is not None and "reads_room_unread" not in MUT:
        ids.add(row["room"])
    keys.add(me)
    peer = party[1] if party != "me" else None
    if peer is not None and "reads_key_unread" not in MUT:
        keys.add(peer)

    def out(o):
        return o, {"ids": sorted(ids), "keys": sorted(keys)}

    def gone():
        rid = row["id"]
        wd = (W.get("withdrawn") or {}).get(rid)
        if wd is not None and "withdrawn_unread" not in MUT:
            ids.add(wd[0])
            return "withdrawn:%s:%d" % (wd[0], wd[1])
        ww = (W.get("withdraw_wait") or {}).get(rid)
        if ww is not None and "withdraw_wait_unread" not in MUT:
            ids.add(ww)
            return "park:%s" % ww
        tds = (W.get("taken_down") or {}).get(rid) or []
        if tds and "takedown_unread" not in MUT:
            ids.update(tds)
            return "taken_down:%s" % (max(tds) if "takedown_greatest" in MUT else min(tds))
        if rid in (W.get("lapsed") or ()) and "lapsed_unread" not in MUT:
            return "lapsed"
        return None

    def lacks():
        w = (W.get("lacks") or {}).get(row["id"])
        if w is not None and "wait_unread" not in MUT:
            ids.add(w)
            return "park:%s" % w
        return None

    early = gone() or lacks()
    if early:
        return out(early)
    person = _persons(W)
    owners = W.get("owners") or {}
    roster = W.get("roster") or {}
    at_head = W.get("at_head") or {}

    def rd_roster(room):
        if "reads_room_unread" not in MUT:
            ids.add(room)
        return roster.get(room, ())

    p = AU.place(row, rd_roster, person, {"history": lambda room: None, "past": lambda a, b: False,
                                          "at_head": lambda room, rid: at_head.get(room, ())})
    if p[0] == "refused":
        return out("unplaced:%s" % p[1])
    if p[0] == "undecided":
        return out("unplaced:undecided")
    aud = p[2]

    def owner_of(k):
        keys.add(k)
        o = owners.get(k)
        if o is not None:
            keys.add(o)
        return o

    def receives(k):
        return AU.receives(aud, k, person, None if "owner_unread" in MUT else owner_of(k))

    if party == "me":
        required = row["id"] in (W.get("required") or ())
        if receives(me) or (required and "hold_required_unread" not in MUT):
            if aud != EVERYONE or required:
                return out("hold")
            keys.add(row["signer"])
            trusted = row["signer"] in (W.get("trusted") or ()) and "hold_trust_unread" not in MUT
            if "hold_everyone_bound" in MUT or trusted or row["id"] in (W.get("named_by_trusted") or ()):
                return out("hold")
            return out("hold_evictable")
        return out("not_audience")
    a = lk["attributed"]
    attributed = (a == peer or "attributed_other" in MUT and a is not None) and \
        (lk["key_matches_row"] or "key_mismatch_unread" in MUT)
    if attributed:
        ok = receives(peer)
    else:
        fam = AU.family_of(row["family"])
        carried = fam in STRANGER or row["id"] in (W.get("stranger_public") or ())
        ok = _holds(aud, peer) and (carried or "stranger_gets_audience" in MUT)
    if not ok:
        return out("not_audience")
    big = lk["size"] > MAX_FILE
    if lk["shaping"] == "shaped_only" and big and "plane_unread" not in MUT:
        return out("refused_bulk_on_shaped")
    if lk["shaping"] == "offering" and big and "plane_offering" in MUT:
        return out("refused_bulk_on_shaped")
    if attributed or "stranger_consent" in MUT:
        if row["id"] in (W.get("replicated") or ()) and "consent_unread" not in MUT:
            g = (W.get("grants") or {}).get((peer, row["id"]))
            if g is None:
                return out("no_consent")
            ids.add(g)
    if lk["wants"] == "bytes" and "serve_unread" not in MUT and \
            (AU.family_of(row["family"]) == FILE_FAMILY or "serve_any_family" in MUT):
        return out("serve")
    return out("offer")


def between(t, a, b):
    ids, keys = set(), {a, b}
    ps = t.get("persons") or {}
    seen = []

    def voice(k):
        keys.add(k)
        return ps.get(k)

    person = AU.Persons(voice, lambda p: frozenset(k for k, v in ps.items() if v == p))
    owners = t.get("owners") or {}

    def owner_of(k):
        keys.add(k)
        o = owners.get(k)
        if o is not None:
            keys.add(o)
        return o

    rooms = sorted(set((t.get("rooms") or {}).get(a, ())) | set((t.get("rooms") or {}).get(b, ())))
    for room in rooms:
        ids.add(room)
        seen.append(room)
        aud = frozenset((t.get("members") or {}).get(room, ()))
        if "between_member_only" in MUT:
            both = a in aud and b in aud
        else:
            both = AU.receives(aud, a, person, owner_of(a)) and AU.receives(aud, b, person, owner_of(b))
        if both and "between_room_unread" not in MUT:
            return ("shared_room", room), {"ids": sorted(ids), "keys": sorted(keys)}
    seats = t.get("seats") or {}
    if "between_seat_unread" not in MUT:
        for k in (a, b):
            if seats.get(k) is not None:
                ids.add(seats[k])
                return ("seat", seats[k]), {"ids": sorted(ids), "keys": sorted(keys)}
    if "between_contact" in MUT and (t.get("contacts") or {}).get((a, b)):
        return ("contact", t["contacts"][(a, b)]), {"ids": sorted(ids), "keys": sorted(keys)}
    return ("stranger",), {"ids": sorted(ids), "keys": sorted(keys)}


def row(id, family, signer="s", scope="federation", room=None, named=(), names=(), **kw):
    r = {"id": id, "family": family, "scope": scope, "signer": signer, "room": room, "named": list(named),
         "names": list(names), "concluded": True}
    r.update(kw)
    return r
