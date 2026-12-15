"""
copy_row.py: WHAT A NODE DOES WITH A ROW FOR A PARTY, and who is no stranger to whom (kernel 0.6: Edge's asks K1, K2 and C;
CC 5 "What moves to a peer", "What a node holds from a stranger", "Who carries what"; CC 2.1; CC 3.3.7; CC 2.4.1.1).
The Rust twin is `copy::route`, `copy::between` and `copy::owner_confers_reads`.

route(row, party, link, W) -> (outcome, reads); route_live(row, party, link, W, consent_rows, now): the same with the
grant as a fourth arm (see `_grant_arm`). `party` is "me" or ("peer", key). The outcome, a string:
    hold                 keep it (Keep::Bound)
    hold_evictable       keep it, a stranger's commons row no trusted row names: MAY be evicted at any time
    offer                send the row to the peer
    serve                send the file's bytes (Q14, pending: an answer of its own, apart from offer)
    park:X               hold it until row X arrives
    withdrawn:BY=RULE,.. every withdrawal in force retracts it, with the rule of CC 2.4.1.1, sorted by id (none picked)
    taken_down:ID,..     every SETTLED takedown notice in force, sorted (none picked); one that is not settled parks (F8)
    lapsed               it has lapsed
    unplaced:TOKEN       no placement (the audience refusal's token, or "undecided")
    not_audience         the party is not in its audience (nor is it required, for me)
    no_consent           a replication-class row has no grant to the peer (Q15, pending)
    refused_too_large    the bytes of a file of more than 16 KiB (its declared size) wanted on a shaped-only link (CC 5.4.3;
                         planes.plane_bytes, Refusal::TooLarge); the ROW of that file is not refused
    refused_shaped_frame_limit  a row (a file's too) of more than 64 KiB and 64 bytes there (Edge's limit; ShapedFrameLimit)
The gates, the first that fires deciding: gone (withdrawn, taken down, lapsed; a withdrawal that waits parks) ->
a row it names not held (park) -> placement -> me: audience or required, else not_audience; a peer: audience (an
attributed link: audience.receives over the peer's live owner; any other link: a stranger, only the stranger set
STRANGER, or what the caller marks public, that the audience holds) -> the plane -> consent (attributed only, Q15)
-> serve (the bytes of a file asked for) or offer.

The link (`link`, Edge's facts, never derived): attributed (a node key or None), key_matches_row, announced (read by
nothing in 0.6: the relay tier's), shaping ("none" | "offering" | "shaped_only"), frame_limit (EDGE's transport limit
for a row on a shaped-only link: an input, not the text's rule; the text's is the 16 KiB FILE bound), wants ("row" |
"bytes"), size: for wants "row" the row's ENCODED length, for "bytes" the file's declared whole size (`size`).
The readings (`W`, a dict, every key optional): roster {room: members}, persons {key: person}, owners {node: owner},
at_head {room: members at a row's own head}, withdrawn {id: [(by, rule), ...]}, withdraw_wait {id: row to wait on},
taken_down {id: [notices]}, unsettled [takedown ids the caller cannot call settled: park on the notice],
settle_wait {takedown id: row to wait on}, at_head_wait {room: row the head's members wait on}, lapsed [ids], lacks {id: row to wait on}, trusted [keys], named_by_trusted [ids],
required [ids], stranger_public [ids], replicated [ids], grants {(peer, id): grant id}, me.

reads: {"ids": [...], "keys": [...]}, sorted. What an answer depended on, so a caller re-asks exactly when a row it
read arrives or a row carrying a key it read arrives (K2): the row, the rows it names, its room, me, the peer, a
withdrawal, a takedown, a grant, a row waited on, a room read for a roster, a key read for a person or an owner.
The crate's fixture check asks that these are READ (a subset test), and that the named negatives are not.

between(t, a, b) -> (standing, reads): ("shared_room", room) | ("seat", binding row) | ("stranger",); a contact is
produced (AS SHIPPED, Q16; the text is silent, CC 5.4.6 uses the term): both directions' grants, named as a set. Readings `t`: rooms {key: [rooms]}, members {room: [keys]}, persons, owners,
seats {key: binding row}.

Planted breaks (MUT), each must change a case of check_copy.py:
    withdrawn_unread       a withdrawal is not read
    takedown_unread        a takedown is not read
    takedown_first         one takedown is named (the first listed), not all
    withdrawn_first        one withdrawal is named (the first listed), not all
    takedown_settled_unread an unsettled takedown is still a verdict (the bytes are cut on a lift to come)
    head_wait_unplaced     a head not held is Unplaced, a terminal verdict
    frame_limit_fixed      the shaped link's frame limit is the old constant, not the link's own
    lapsed_unread          a lapse is not read
    wait_unread            a row that lacks a name is not parked
    withdraw_wait_unread   a withdrawal that waits is read as none
    stranger_gets_audience an unattributed link gets what the audience holds, not only the stranger set
    key_mismatch_unread    a transit key that is not the route row's is still attributed
    attributed_other       a link attributed to another key counts as this peer
    stranger_consent       the stranger set is held to consent
    consent_unread         a replication-class row moves with no grant (Q15)
    plane_unread           the bytes of a large file cross a shaped-only link
    row_of_large_file_refused  the row of a large file is refused on a shaped-only link (0.6.4-0.6.6, the old reading)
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
    wb_first_admitted      withdrawn_by names one admitted withdrawal, not all
    wb_wait_wins           a withdrawal that waits beats one that is admitted
    wb_last_wait           the wait named is the last the iteration meets, not the first
    between_room_unread    a shared room is not read
    between_room_first     one shared room is named, not all
    between_member_only    a room both receive only through a person counts for neither
    between_seat_unread    a serve seat is no standing
    between_contact_one_side  one side's grant alone makes a contact (it is only a request)
    between_contact_unread  a mutual contact is no standing
    grant_arm_not_own_row   the grant arm moves a row the node did not sign
    grant_arm_superseded_moves  the grant arm reads a grant a later grant supersedes
    grant_arm_past_valid_until  the grant arm ignores the grant's valid_until
    grant_arm_inside_audience   a row inside the audience needs a grant too (route_live)
    grant_arm_steward_moves     a steward's grant naming the node moves its row (consent.may_send's steward arm)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import consent as CN  # noqa: E402

MUT = set()
EVERYONE = AU.EVERYONE
MAX_FILE = 16384
STRANGER = ("key:record", "key:revocation", "identity:occurrence", "identity:occurrence_revocation",
            "accord:invoke:constitutional:{halt_id}", "accord:invoke:drill:{drill_id}",
            "accord:invoke:notify:{notify_id}", "accord:lifecycle", "accord:lifecycle:{kind}")


FRAME_DEFAULT = 65600  # Edge's limit as a default input, not the file bound


class _HeadWait(Exception):
    pass


def link(attributed=None, key_matches_row=True, announced=True, shaping="offering", wants="row", size=0,
         frame_limit=FRAME_DEFAULT):
    return {"attributed": attributed, "key_matches_row": key_matches_row, "announced": announced,
            "shaping": shaping, "wants": wants, "size": size, "frame_limit": frame_limit}


def _persons(W):
    ps = W.get("persons") or {}
    return AU.Persons(lambda k: ps.get(k), lambda p: frozenset(k for k, v in ps.items() if v == p))


def _holds(a, k):
    return a == EVERYONE or k in a


def route(row, party, lk, W, live=None):
    """`live` None: the old route (consent read as the sending gate inside the audience). `live` {"rows": the held consent
    rows, "now": the sender's instant}: route_live, the grant read as the fourth arm and never inside the audience."""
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
            ids.update(b for b, _ in wd)
            wd = wd[:1] if "withdrawn_first" in MUT else wd
            return "withdrawn:" + ",".join("%s=%d" % (b, r) for b, r in sorted(wd))
        ww = (W.get("withdraw_wait") or {}).get(rid)
        if ww is not None and "withdraw_wait_unread" not in MUT:
            ids.add(ww)
            return "park:%s" % ww
        tds = (W.get("taken_down") or {}).get(rid) or []
        if tds and "takedown_unread" not in MUT:
            ids.update(tds)
            if "takedown_settled_unread" not in MUT:
                for t in tds:
                    sw = (W.get("settle_wait") or {}).get(t)
                    if sw is not None:
                        ids.add(sw)
                        return "park:%s" % sw
                    if t in (W.get("unsettled") or ()):
                        return "park:%s" % t
            return "taken_down:" + ",".join(sorted(tds[:1] if "takedown_first" in MUT else tds))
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

    head_wait = W.get("at_head_wait") or {}

    def rd_head(room, rid):
        if room in head_wait:
            ids.add(head_wait[room])
            raise _HeadWait(head_wait[room])
        return at_head.get(room, ())

    try:
        p = AU.place(row, rd_roster, person, {"history": lambda room: None, "past": lambda a, b: False,
                                              "at_head": rd_head})
    except _HeadWait as e:
        if "head_wait_unplaced" in MUT:
            return out("unplaced:head_not_held")
        return out("park:%s" % e.args[0])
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
    if not ok and live is not None and attributed:
        g = _grant_arm(row, peer, me, live, keys)
        if g is not None:
            ids.add(g)
            ok = True
    if not ok:
        return out("not_audience")
    big = lk["size"] > MAX_FILE
    is_file = row["family"].startswith("file:")
    # the plane per what is wanted: the fetch of a file's bytes by its declared size (planes.plane_bytes), anything else
    # as a row by its encoded length (planes.plane); the row of a large file is a small row (CC 3.1.3.4, pre10)
    fetch = lk["wants"] == "bytes" and is_file
    if lk["shaping"] == "shaped_only" and "plane_unread" not in MUT:
        if fetch or "row_of_large_file_refused" in MUT and is_file:
            if big:
                return out("refused_too_large")
        elif lk["size"] > (FRAME_DEFAULT if "frame_limit_fixed" in MUT else lk["frame_limit"]):
            return out("refused_shaped_frame_limit")
    if lk["shaping"] == "offering" and big and "plane_offering" in MUT:
        return out("refused_too_large")
    if live is not None:
        # the grant is read live: inside the audience it is never asked, so it refuses nothing there
        if "grant_arm_inside_audience" in MUT and attributed and receives(peer) and \
                _grant_arm(row, peer, me, live, keys) is None:
            return out("no_consent")
    elif attributed or "stranger_consent" in MUT:
        if row["id"] in (W.get("replicated") or ()) and "consent_unread" not in MUT:
            g = (W.get("grants") or {}).get((peer, row["id"]))
            if g is None:
                return out("no_consent")
            ids.add(g)
    if lk["wants"] == "bytes" and "serve_unread" not in MUT and \
            (is_file or "serve_any_family" in MUT):
        return out("serve")
    return out("offer")


def _grant_arm(row, peer, me, live, keys):
    """The grant under which the node `me` sends the peer a row outside its audience, or None (CC 3.3.7, CC 5.2): the
    row is the node's own (its signer), a live `consent:replication` grant to the peer covers its family or dimension
    (the newest of its signer to that peer, not withdrawn, inside its `valid_until` at the sender's `now`): the
    node's own grant with no for_key, or its owner's whose for_key names the node. A steward's grant moves nothing."""
    if row["signer"] != me and "grant_arm_not_own_row" not in MUT:
        return None
    S = live.get("S") or CN.state(live["rows"])
    live["S"] = S
    o = CN.owner(S, me)
    if o is not None:
        keys.add(o)
    now = -10 ** 18 if "grant_arm_past_valid_until" in MUT else live["now"]
    for cl in [row["family"]] + ([row["dimension"]] if row.get("dimension") else []):
        if "grant_arm_superseded_moves" in MUT:
            kv = CN.key_view(S)
            for p in sorted(CN.principals(S, me)):
                for g in sorted(S.Cs, key=lambda r: r["id"]):
                    if (g["kind"] == "grant" and g["signer"] == p and g["peer"] == peer and CN.covers(g["classes"], cl)
                            and CN.for_node(g, p, me) and CN.voice(S, g, kv) and CN.placed(S, g, kv)
                            and not CN.withdrawn(S, g, None, kv) and CN.in_term(g, now)):
                        return g["id"]
            continue
        if "grant_arm_steward_moves" in MUT:
            g = CN.may_send(S, me, peer, cl, next((r["id"] for r in reversed(live["rows"]) if r["kind"] == "note"), None), now)  # the steward arm reads at a row
            if g is not None:
                return g
            continue
        # the arm's own read: the node's grant with no for_key, or its owner's naming the node; a steward's moves nothing
        for p in sorted(CN.principals(S, me)):
            for g in CN.grants_in_force(S, p, None, now):
                if g["peer"] == peer and CN.covers(g["classes"], cl) and \
                        (g.get("for_key") is None if p == me else g.get("for_key") == me):
                    return g["id"]
    return None


def route_live(row, party, lk, W, consent_rows, now):
    """Route with the grant read live (the Rust twin is `copy::route_live`). A row moves to a peer where the peer
    requested it, it is required, or it is appropriate for the peer (the audience), OR a live `consent:replication`
    grant of the sender to the peer covers it and it is the sender's own row (the grant arm). Inside the audience
    no grant is read; placement never reads one. The readings `W` carry no `replicated` or `grants`."""
    return route(row, party, lk, W, {"rows": list(consent_rows), "now": now})


def withdrawn_by(ws):
    """The withdrawals in force against one row (`copy::withdrawn_by`), a fold of each withdrawal's own admission.
    `ws` is the caller's iteration, [(id, outcome)], outcome ("adm", rule) | ("wait", row) | ("no",). Every admitted one
    is named with its rule, sorted by id (none picked); where none is admitted the FIRST wait the iteration meets
    parks the row; else none. -> ("gone", [(id, rule), ...]) | ("wait", row) | ("none",)."""
    adm = [(i, o[1]) for i, o in ws if o[0] == "adm"]
    waits = [o[1] for _, o in ws if o[0] == "wait"]
    if "wb_first_admitted" in MUT:
        adm = adm[:1]
    if "wb_wait_wins" in MUT and waits:
        return ("wait", waits[0])
    if adm:
        return ("gone", sorted(adm))
    if waits:
        return ("wait", waits[-1] if "wb_last_wait" in MUT else waits[0])
    return ("none",)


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
    shared = []
    for room in rooms:
        ids.add(room)
        seen.append(room)
        aud = frozenset((t.get("members") or {}).get(room, ()))
        if "between_member_only" in MUT:
            both = a in aud and b in aud
        else:
            both = AU.receives(aud, a, person, owner_of(a)) and AU.receives(aud, b, person, owner_of(b))
        if both and "between_room_unread" not in MUT:
            shared.append(room)
    if shared:
        return ("shared_room", sorted(shared[:1] if "between_room_first" in MUT else shared)), \
            {"ids": sorted(ids), "keys": sorted(keys)}
    gr = t.get("grants") or {}
    ab, ba = gr.get("%s>%s" % (a, b)), gr.get("%s>%s" % (b, a))
    ids.update(g for g in (ab, ba) if g is not None)
    if "between_contact_unread" not in MUT and ((ab is not None and ba is not None) or
                                                 ("between_contact_one_side" in MUT and (ab or ba))):
        return ("contact", sorted(g for g in (ab, ba) if g is not None)), {"ids": sorted(ids), "keys": sorted(keys)}
    seats = t.get("seats") or {}
    if "between_seat_unread" not in MUT:
        have = sorted({seats[k] for k in (a, b) if seats.get(k) is not None})
        ids.update(have)
        if have:
            return ("seat", have), {"ids": sorted(ids), "keys": sorted(keys)}
    return ("stranger",), {"ids": sorted(ids), "keys": sorted(keys)}


def row(id, family, signer="s", scope="federation", room=None, named=(), names=(), **kw):
    r = {"id": id, "family": family, "scope": scope, "signer": signer, "room": room, "named": list(named),
         "names": list(names), "concluded": True}
    r.update(kw)
    return r
