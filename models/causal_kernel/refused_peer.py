"""
refused_peer.py: does a node take a row from a peer it refuses (REFUSED_PEER.md section 1; CC 3.4 "A node's refusal of a peer").
Two reads over the held rows: no clock, no arrival order. A row not taken is a statement about the node, never a verdict on the peer,
and a refusal changes no count (nothing here is read by a count).

    take(S, N, rid, facts)            -> ("taken",) | ("not_taken", refusal row id) | ("waits", row id)
                                         (waits: the row is not held, or a refusal row states no subject, see unstated; the flag `concluded`
                                          of the arriving row is read by line 2 alone)
    bytes_answer(S, N, digest, facts) -> ("taken",) | ("refused", refusal row id) | ("waits", id)        (1.4)
    returns_room_key(S, N, claim)     -> ("returns",) | ("refuses", refusal row id) | ("waits", "claim")  (1.5)
    yes_stands(S, N, person)          -> ("stands",) | ("ended", refusal row id)                          (1.5)

S is the concluded state (causal_kernel.State) of the rows the node holds; N the node's key. `facts` (the host's, the only facts that
are not rows): {"room_keys": {room key: person}} (a binding or an opened invitation says the room key is the person's; an absent key
is nobody's, and the value UNREAD says the host holds one it cannot read). Everything else is read from rows.

Host facts also: {"trusted": the keys of the host's own trust set (unset: nobody), used by knows() for line 5: the naming row's signer must be
KNOWN (a key of N's person, a device of its live contact, a key seated now in a room its person is in, a trusted key)}, and {"voices": {private room: the SET of voice keys of N's person in it}}: the binding "this voice is this person" is never a row and
nobody signs it (roomkey.py: "no kernel answer reads a binding"), so which voice is N's person's cannot be read from rows N holds. What
rows do give is each voice's room keys (its self roster of kind voice: seat.person_keys), so only the one voice name per room is a fact.
Where it is missing, a proposal into a private room whose named key no held row places is not read as "no request": it WAITS on
"voice:<room>". A node owned by a voice (owner_qualifies, room keys) has its room keys from rows alone. Rows read (the fields are the rows' own): a refusal is a `config:refused_peer` row (`family`), `subjects` (N,), `refused_peer` one
peer; an admission is a `config:admission` row with `refused_peers`; a row of a room names its `room` and its roster `head`; a row
that commits to bytes lists them in `commits`; a request is a `proposal` row (`to`) or an owner-binding with `for_key`.

Reads composed (nothing restated): seat.person_in over the row's own past ("a device of theirs"; not person_of, the vote-counting
read that also drops a key removed concurrently), seat.members_at_row ("seated at the head the row names"), seat.owner_at_rows'
reading of an owner (here with the several live owners kept, seat.Seats.owner_rows), seat.live_owner (N's own owner), seat.person_key
and seat.person_keys, withdraws.admits (whether a withdrawal stands), causal_kernel's S.anc (the past).

Absent facts: a row's owner read where the node has two live cosigned owner-bindings, one naming the peer, WAITS (and only where no
line of 1.3 takes the row); a host room-key fact that is UNREAD waits; no row committing to the bytes held waits; a room both are in
whose head is not held waits. Nothing absent is read as "taken" or as "refused" by default: the page's own defaults (a room key with no
binding is nobody's; a binding the node did not cosign is no binding) are the only quiet answers.

MUTATIONS (each must change a case of check_refused_peer.py):
    refusal_signer_unread, refusal_subject_unread, refusal_peer_unread, owner_past_unread, withdrawal_unread, withdraw_any_signer,
    owner_withdraw_unread, withdraw_lifts_all, later_refusal_lifts, admission_unread, admission_withdrawn_read, admission_replaced_read,
    signer_only, device_whole, device_person_unread, node_owner_unread, carrier_read, room_key_any, room_key_fact_unread,
    room_key_unread_taken, wait_unread, wait_over_line, one_sided_waits, line_room_unread, line_room_signer_only,
    line_room_head_unread, line_room_person_unread, line_ends_unread, line_keyrec_unread, line_roster_unread, line_binding_unread,
    line_names_unread, room_owner_unread, room_owner_any_key, knows_any_signer, knows_person_unread, knows_contact_unread, knows_room_unread, knows_trust_unread, knows_room_left_read, request_by_names, request_by_binding, request_room_unread, request_room_unheld, request_unread, voice_fact_unread, voice_rows_unread, request_wait_unread, other_voice_request, voice_set_first_only,
    unknown_key_request, self_key_request, bytes_any,
    bytes_none_refused, room_key_returned_unread, yes_unread, subject_unset_unread, unstated_any_signer, unstated_multi_unread, claim_unstated_unread, yes_unstated_unread, unconcluded_waits, line_ends_flag_unread
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import config as CF  # noqa: E402
import contact_end as CE  # noqa: E402
import seat as ST  # noqa: E402
import withdraws as WD  # noqa: E402

MUT = set()
UNREAD = "unread"
REFUSAL, ADMISSION = "config:refused_peer", "config:admission"
END_KINDS = ("withdraw", "revoke", "unseat")
END_FAMILIES = ("erasure", "takedown_notice")


# ---- reads over rows -----------------------------------------------------------------------------------------------
def _past(S, rid):
    return [q for q in S.Cs if q["id"] in S.anc[rid]]


def _person_at(S, rid, k):
    """The person key k is in row rid's OWN causal past (key_grant._person's read; a removal concurrent with the row is no part of
    it). MUTATION device_whole: the person over every row held; device_person_unread: a key is only itself."""
    if "device_person_unread" in MUT:
        return None
    if "device_whole" in MUT:
        return ST.person_in(list(S.Cs), k)
    return ST.person_in(_past(S, rid), k)


def _held_persons(S, rid, k):
    """The persons key k is a device of, as the refusal reads a PEER's key: a SET (a key on two persons' rosters is a device of both; the one-person
    answer of seat.person_in is None there), over every row HELD (any held row that seats k on a self roster). The removals of k
    (seat.key_evictions) are read against row rid's own past: a removal in it counts unless a later seat of that key is also in it
    (seat.reseated_before) and takes the key off the person of the roster it was removed from, and no other. A device is P's where it is seated
    on P's roster over every row held NOW (all removals and re-adds read), OR it was seated and no counting removal of it is in the row's past:
    naming the removal and leaving out the re-add does not help. MUTATIONS device_past_only
    (the row's own past alone), device_whole (no removal is set aside), device_person_unread (a key is only itself)."""
    if "device_person_unread" in MUT:
        return set()
    held = list(S.Cs)
    if "device_past_only" in MUT:
        return {ST.person_key(_past(S, rid), g) for g in ST.rosters_of(_past(S, rid), k)}
    if "device_whole" in MUT:
        return {ST.person_key(held, g) for g in ST.rosters_of(held, k)}
    evs = ST.key_evictions(S, k)
    counting = [e for e in evs if e["id"] in S.anc[rid] and ("readd_unread" in MUT or not ST.reseated_before(S, e, rid, k))]
    gone = {e["id"] for e in evs}
    was = [q for q in held if q["id"] not in gone]                                       # every removal set aside
    cut = {ST.person_key(held, e.get("obj")) for e in counting}                          # the persons a counting removal took the key off
    if "person_one_only" in MUT:                               # the one-person answer: None where two rosters seat the key
        p = ST.person_in(was, k)
        return set() if p is None else {p} - cut
    now = {ST.person_key(held, g) for g in ST.rosters_of(held, k)}                       # seated now, every removal and re-add read
    return now | ({ST.person_key(was, g) for g in ST.rosters_of(was, k)} - cut)


def _seated_now(S, k):
    """The persons that seat key k over every row held, every removal and re-add read (the first arm of _held_persons)."""
    held = list(S.Cs)
    return {ST.person_key(held, g) for g in ST.rosters_of(held, k)}


def _owners_all(S, node):
    """The distinct live cosigned owners of `node` over every row held (the several-owner reading, not seat.live_owner's one-or-none)."""
    cache = S.__dict__.setdefault("_owners_cache", {})
    if (node, None) not in cache:
        cache[(node, None)] = sorted({r["k"] for r in ST.Seats(S).owner_rows(node, None, live=True)})
    return cache[(node, None)]


def _owners_at(S, node, rid, own=False):
    """The distinct owners of `node` over its LIVE bindings that both sides stated, read in row rid's own past (the rows of the past
    ONLY: the row's own effect, a withdrawal of a binding for one, is not read in deciding whether to take it; seat.owner_at_rows reads
    the row itself too). `own`: the row itself is read as well where it is an owner-binding (its own statement says who owns its signer:
    a contact request from the peer's node is the peer's by its own binding). sorted. seat.owner_at_rows answers none where there are two;
    this keeps both."""
    cache = S.__dict__.setdefault("_owners_cache", {})
    self_row = own and rid in S.by and ST.is_binding(S.by[rid])
    if (node, rid, self_row) not in cache:
        keep = {q["id"] for q in S.Cs if q["id"] in S.anc[rid]} | ({rid} if self_row else set())
        G = CK.concluded(S.rows, lambda r, P, past: r["id"] in keep)
        cache[(node, rid, self_row)] = sorted({r["k"] for r in ST.Seats(G, gate=S).owner_rows(node, None, live=True)})
    return cache[(node, rid, self_row)]


def _room_owners(S, node, facts, P):
    """The owner classes of a node that are a room's (OWNERS.md; seat.owner_class): for each room a binding over `node` is of, the one owner of that room
    class (seat.Seats.owner_rows, room=g). -> ("yes",) where that one owner is a room key the host's room_keys gives to P; ("wait",) where the class has
    two owners and one of them is so; else None. A room binding the map gives to nobody changes nothing. MUTATIONS room_owner_unread (no room class is
    read), room_owner_any_key (a room key is the peer's whatever the map says), room_owner_first_class."""
    if "room_owner_unread" in MUT:
        return None
    cache = S.__dict__.setdefault("_room_owner_cache", {})
    key = (node,)
    if key not in cache:
        P0 = list(S.Cs)
        rooms = set()
        for q in S.Cs:
            if ST.is_binding(q) and q.get("obj") == node:
                for kk in q["to"]:
                    a = ST.binding_authored(S, {"offer": q["id"], "k": kk})
                    if a is not None and ST.owner_class(P0, a["k"]) != "GENERAL" and ST.owner_class(P0, a["k"]) != ST.GENERAL:
                        rooms.add(ST.owner_class(P0, a["k"])[1])
        out = {}
        for g in sorted(rooms, key=str):
            out[g] = sorted({r["k"] for r in ST.Seats(S).owner_rows(node, None, live=True, room=g)})
        cache[key] = out
    mine = lambda o: "room_owner_any_key" in MUT or (facts.get("room_keys") or {}).get(o) == P
    # every room class is read, and one that says yes decides: a class that waits beside it changes nothing, whichever room sorts first
    # (MUTATION room_owner_first_class: the first class that names a key of P's decides)
    hits = [len(os_) == 1 for os_ in cache[key].values() if any(mine(o) for o in os_)]
    if "room_owner_first_class" in MUT:
        hits = hits[:1]
    return None if not hits else ("yes",) if any(hits) else ("wait",)


def _is(S, rid, k, P):
    """key k is P's person's (or P) in row rid's past: k is P, a key of P's person there, or an owner-person that is P."""
    return k == P or P in _held_persons(S, rid, k)


def peer_of_signer(S, rid, k, P, facts, own=True):
    """'yes' | 'no' | 'wait' | ('maybe', owners): is the key k, as it signs row rid, P's: P itself, a key of P's person read in the row's
    own past, a node P's person owns, or a room key the host says is P's (1.2)."""
    if _is(S, rid, k, P):
        return "yes"
    rk = (facts.get("room_keys") or {}).get(k)
    if rk == UNREAD and "room_key_unread_taken" not in MUT:
        return "wait"
    if "room_key_any" in MUT and rk is None and not _held_persons(S, rid, k) and not _owners_at(S, k, rid):
        return "yes"
    if "room_key_fact_unread" not in MUT and rk is not None and rk != UNREAD and _is(S, rid, rk, P):
        return "yes"
    if "node_owner_unread" in MUT:
        return "no"
    owners = _owners_at(S, k, rid, own)
    ours = [o for o in owners if _is(S, rid, o, P)]
    ro = _room_owners(S, k, facts, P)
    if ro == ("yes",) and not ours:
        return "yes"
    if ro == ("wait",):
        return "wait"
    if "node_whole_unread" not in MUT:
        # P's node where P owns it in the row's own past OR over everything held (a node passed on, by a row that names the old binding,
        # is the new owner's: the whole reading then names no P, and a row that names neither binding is not P's)
        whole = _owners_all(S, k)
        wours = [o for o in whole if _is(S, rid, o, P)]
        if len(whole) == 1 and wours:
            return "yes"
        if len(whole) >= 2 and wours and "wait_unread" not in MUT and not ("wait_past_one_unread" in MUT and len(owners) == 1):
            return "wait"
    if "one_sided_waits" in MUT and not ours:
        halves = [q for q in S.rows if ST.is_binding(q) and q.get("obj") == k and any(_is(S, rid, x, P) for x in q["to"])]
        if halves:
            return "wait"
    if len(owners) == 1 and ours:
        return "yes"
    if len(owners) >= 2 and ours and "wait_unread" not in MUT:
        return "wait"
    return "no"


# ---- the refusals in force (1.1) --------------------------------------------------------------------------------------
def _owners_refused(S, rid, k, peers, own=True):
    """The wait of 1.2 is not one where every live owner of key k is a refused peer's: the row is from a refused peer either way."""
    owners = sorted(set(_owners_at(S, k, rid, own)) | set(_owners_all(S, k)))
    return len(owners) >= 2 and all(any(_is(S, rid, o, q) for q in peers) for o in owners)


def _signed_by_node_or_owner(S, N, q):
    """N signs q, or N's live owner does: the one owner read in q's own past, the signer a key of that person there."""
    if "refusal_signer_unread" in MUT:
        return True
    s = q["signer"]
    if s == N:
        return True
    owners = _owners_at(S, N, q["id"])
    if "owner_past_unread" in MUT:
        owners = _owners_at(S, N, max(S.by, key=lambda i: len(S.anc[i])))
    return len(owners) == 1 and (s == owners[0] or _person_at(S, q["id"], s) == owners[0])


def _about(q, N):
    return "refusal_subject_unread" in MUT or tuple(q.get("subjects", ())) == (N,)


def _withdrawn(S, N, t):
    """Some concluded withdrawal of row t stands: withdraws.admits (the signer, the node as the row's subject, a key of the same person
    read in the withdrawal's own past) or the node's live owner, read in the withdrawal's own past (withdraws.admits has no arm for an owner
    withdrawing a row its NODE signed: its rule 5 reaches an agent's rows only)."""
    if "withdrawal_unread" in MUT:
        return False
    for w in S.Cs:
        if w["kind"] != "withdraw" or w.get("target") != t["id"]:
            continue
        if "withdraw_revived" in MUT and _withdrawn(S, N, w):
            continue
        if "withdraw_any_signer" in MUT:
            return True
        keys = {w["signer"], t["signer"], N}
        wd = WD.row(w["id"], w["signer"])
        tr = WD.row(t["id"], t["signer"], subjects=(N,))
        got = WD.admits(wd, tr, {"persons": {k: _person_at(S, w["id"], k) for k in keys}})
        if got[0] == "admitted":
            return True
        if t["signer"] == N and "owner_withdraw_unread" not in MUT:
            owners = _owners_at(S, N, w["id"])
            if len(owners) == 1 and (w["signer"] == owners[0] or _person_at(S, w["id"], w["signer"]) == owners[0]):
                return True
    return False


ADM_KEY = "admission"


def admission_peers(S, N):
    """[(admission row id, peer)] in force: the kernel's own reading of a config leaf (config.config_value: rules 2, 3 and 5, the owner's
    row naming its owner-binding in its head, a withdrawal read by withdraws.admits), over the admission rows of the node bridged into the
    claim dialect (config.py rows: value the set of peers, `names` the admission and withdrawal rows in the row's own past). A contested
    leaf holds no refusal ("both count or neither"). MUTATIONS admission_slot_unread (every admission row signed by the node or its owner
    counts: no slot), admission_withdrawn_read (withdrawals not read), admission_replaced_read (a later row replaces nothing)."""
    adm = [q for q in S.Cs if q.get("family") == ADMISSION and _about(q, N) and _signed_by_node_or_owner(S, N, q)]
    if "admission_slot_unread" in MUT:
        return [(q["id"], p) for q in adm if "admission_unread" not in MUT for p in q.get("refused_peers", ())]
    ids = {q["id"] for q in adm}
    wd = [w for w in S.Cs if w["kind"] == "withdraw" and w.get("target") in ids and "admission_withdrawn_read" not in MUT]
    keep = ids | {w["id"] for w in wd}
    val = lambda q: "set:" + ",".join(sorted(q.get("refused_peers", ())))
    nm = lambda q: () if "admission_replaced_read" in MUT else tuple(sorted(i for i in S.anc[q["id"]] if i in keep))
    rows = [CF.row(q["id"], q["signer"], "config", ADM_KEY, nm(q), (N,), val(q), None, tuple(q.get("head", ()))) for q in adm]
    rows += [CF.row(w["id"], w["signer"], "withdraws", ADM_KEY, tuple(sorted(set(nm(w)) | {w["target"]})), (N,)) for w in wd]
    if not rows:
        return []
    o = ST.live_owner(S, N)
    keys = ({o} | set(ST.person_keys(S, o))) if o is not None else set()
    lb = ST.live_binding(S, N) if o is not None else None
    W = {"persons": {k: ST.person_in(list(S.Cs), k) for k in {q["signer"] for q in S.Cs} | {N}},
         "remove": {(k, N) for k in keys}, "bindings": {(o, N): set(lb["bindings"])} if lb else {}}
    got = CF.config_value(rows, ADM_KEY, W)
    if not got.startswith("value "):
        return []
    v = got[len("value "):]
    cands = [q["id"] for q in adm if val(q) == v]
    rid = min(i for i in cands if not any(i in S.anc[j] for j in cands if j != i))     # the row that speaks it: the latest
    return [(rid, p) for p in v[len("set:"):].split(",") if p]


def refusals(S, N):
    """(cached on S) see _refusals."""
    cache = S.__dict__.setdefault("_refusals_cache", {})
    if N not in cache:
        cache[N] = _refusals(S, N)
    return cache[N]


def _refusals(S, N):
    """The refusals in force: [(row id, peer)] sorted: a refusal row not withdrawn, or one peer of an admission set in force."""
    out = []
    for q in S.Cs:
        fam = q.get("family")
        if fam == REFUSAL:
            p = q.get("refused_peer")
            if "refusal_peer_unread" in MUT and isinstance(p, tuple) and p:
                p = p[0]                                           # a row naming several peers is read as naming the first
            if not isinstance(p, str):
                continue
            if not _about(q, N) or not _signed_by_node_or_owner(S, N, q) or _withdrawn(S, N, q):
                continue
            out.append((q["id"], p))
    if "admission_unread" not in MUT:
        out += admission_peers(S, N)
    if "withdraw_lifts_all" in MUT:
        gone = {p for q in S.Cs if q["kind"] == "withdraw" and q.get("target") in S.by and
                S.by[q["target"]].get("family") == REFUSAL and _withdrawn(S, N, S.by[q["target"]])
                for p in [S.by[q["target"]].get("refused_peer")]}
        out = [x for x in out if x[1] not in gone]
    if "later_refusal_lifts" in MUT:
        names = {n for q in S.Cs if q.get("family") == REFUSAL for n in q["names"]}
        out = [x for x in out if x[0] not in names]
    return sorted(out)


# ---- what is N's person, what is a request ----------------------------------------------------------------------------------
def voice_sets(facts):
    """The host's `voices` fact as {private room: frozenset of voice keys}: a SET per room (a person who started over has two voices
    there); a single key is read as a one-element set. A room with no entry is absent (its proposals wait on "voice:<room>"); an empty
    set is an entry: the node's person has no voice there. MUTATION voice_set_first_only: only the least key of a set is read."""
    out = {}
    for room, v in ((facts or {}).get("voices") or {}).items():
        ks = frozenset((v,)) if isinstance(v, str) else frozenset(v)
        out[room] = frozenset(sorted(ks)[:1]) if "voice_set_first_only" in MUT else ks
    return out


def n_keys(S, N, facts=None):
    """N and the keys of its person: its live owner, and the keys of the owner's person (seat.live_owner, seat.person_keys); and the voice
    of that person bound for each private room (the caller's fact) with the room keys the held rows seat on it."""
    cache = S.__dict__.setdefault("_nkeys_cache", {})
    if N not in cache:
        o = ST.live_owner(S, N)
        cache[N] = {N} | ({o} | set(ST.person_keys(S, o)) if o is not None else set())
    keys = set(cache[N])
    if "voice_fact_unread" not in MUT:
        for vs in voice_sets(facts).values():
            for v in vs:
                keys |= {v} | (set() if "voice_rows_unread" in MUT else set(ST.person_keys(S, v)))
    return keys


def _kinds(S, k):
    """The kinds of the self rosters (self, voice) that seat key k over the rows held."""
    return {ST.kind_of(S.by, g) for g in ST.rosters_of(list(S.Cs), k)}


def is_request(S, N, r, facts=None):
    """A row addressed to N's person that asks (section 1.3, the two requests only): an owner-binding whose `for_key` is a key of N's person,
    or a membership proposal naming a key of N's person. -> True | False | ("wait", what): a proposal into a private room that names a key
    no held row places as N's person's or as someone else's cannot be told: it waits on the voice binding or the key's roster, and is never
    read as no request. Where the room's founding row is not held, private or public cannot be told either: it waits on that row.
    MUTATIONS request_room_unheld (such a room is read as public, the reading until 0.11.1), request_room_unread (a public room is read as
    a private one)."""
    if "request_unread" in MUT:
        return False
    ks = n_keys(S, N, facts)
    if ST.is_binding(r):
        return r.get("for_key") in ks
    if r["kind"] != "proposal":
        return False
    pend = None
    for k in r.get("to", ()):
        if k in ks:
            return True
        kinds = _kinds(S, k)
        if "self" in kinds and "self_key_request" not in MUT:      # a key of a person's own roster that is not N's person's: someone else's
            continue
        if "self_key_request" in MUT:
            return True
        room = r.get("obj")
        if room not in S.by:                                        # its founding row is not held: private or public cannot be told
            if "request_room_unheld" not in MUT:
                pend = pend or ("wait", r["id"] if room is None else room)       # (a proposal stating no room waits on itself)
            continue
        if not ST.private_room(S.by, room) and "request_room_unread" not in MUT:
            continue                                                 # a public room names persons: not N's person's, no request
        v = voice_sets(facts).get(room) if "voice_fact_unread" not in MUT else None
        if v is None:
            pend = pend or ("wait", "voice:%s" % room)
        elif "voice" in kinds:                                       # a held voice that is not the bound one: someone else's
            if "other_voice_request" in MUT:
                return True
        else:
            pend = pend or ("wait", "voice_key:%s" % k)
    if "unknown_key_request" in MUT and pend and pend[1].startswith("voice_key"):
        return True
    if pend and "request_wait_unread" not in MUT:
        return pend
    return False


# ---- the lines of 1.3 -----------------------------------------------------------------------------------------------------
def _room(r):
    return r.get("room") or (r.get("kg") or {}).get("room") or (r.get("obj") if r["kind"] == "proposal" else None)


def line_room(S, N, r, facts=None):
    """1: a row of a room both are in: N's person seated there, and r's signer seated at the head r names. -> True | False | ('wait', id)"""
    if "line_room_unread" in MUT:
        return False
    room = _room(r)
    if room is None:
        return False
    m = ST.members_at_row(S, r["id"], room) if "line_room_head_unread" not in MUT else frozenset(ST.live_roster(S, room))
    if isinstance(m, tuple):
        return m
    if r["signer"] not in m and not (
            "line_room_device_unread" not in MUT and
            any(_held_persons(S, r["id"], x) & _held_persons(S, r["id"], r["signer"]) for x in m)):
        return False
    if "line_room_signer_only" in MUT:
        return True
    keys = n_keys(S, N, facts) if "line_room_person_unread" not in MUT else {N}
    return bool(keys & set(m))


def held_targets(S, r):
    """The held rows r ends: a withdrawal's target, a revocation's named head and the key's records, an eviction's seats, an erasure's or
    a takedown's target."""
    out = set()
    if r["kind"] == "withdraw":
        out.add(r.get("target"))
    elif r["kind"] == "revoke":
        out |= set(r.get("head", ())) | {q["id"] for q in S.Cs if q["kind"] == "rec" and q.get("key") == r.get("key")}
    elif r["kind"] == "unseat":
        out |= {q["id"] for q in S.Cs if q["kind"] == "offer" and q.get("obj") == r.get("obj") and q.get("scope") == r.get("scope")
                and set(q["to"]) & set(r["to"])}
    elif r.get("family") in END_FAMILIES:
        out.add(r.get("target"))
    return {t for t in out if t in S.by}


def line_ends(S, N, r):
    """2: r ends something N holds. Addressed or not. An end that has not concluded (a withdrawal, an unseat, a revocation, an erasure or a takedown
    that lacks voices or a past) ends nothing, so this line does not take it: the flag is read here and in no other line.
    MUTATION line_ends_flag_unread: an end that has not concluded ends what it names."""
    if "line_ends_unread" in MUT:
        return False
    if not S.C.get(r["id"]) and "line_ends_flag_unread" not in MUT:
        return False
    return bool(held_targets(S, r))


def _is_peer_rows(S, r, P, facts):
    """r is a row 'of' P: a key record of P or of a node P owns (the key of the record is P's); a roster row of P's self roster."""
    return peer_of_signer(S, r["id"], r.get("key", r["signer"]), P, facts, own=False) == "yes"


def line_keyrec_roster(S, N, r, P, facts):
    """3: r is a key record or a roster row of P or of a node P owns. Addressed or not."""
    if r["kind"] == "rec" and "line_keyrec_unread" not in MUT:
        if _is_peer_rows(S, r, P, facts):
            return True
    if "line_roster_unread" not in MUT and r["kind"] in ("offer", "unseat", "accept") and r.get("scope") != "owner":
        g = r.get("obj")
        if g in S.by and ST.kind_of(S.by, g) in ST.SELF_KINDS and ST.person_key(list(S.Cs), g) == P:
            return True
        if g is not None and g not in S.by and (g == P or peer_of_signer(S, r["id"], g, P, facts, own=False) == "yes"):
            return True
    return False


def line_binding(S, N, r, P, facts):
    """4: r is an owner-binding of P or of a node P owns, and no request to N's person."""
    if "line_binding_unread" in MUT or not ST.is_binding(r):
        return False
    rq = is_request(S, N, r, facts)
    if isinstance(rq, tuple):
        return rq
    if rq and "request_by_binding" not in MUT:
        return False
    a = None
    for k in r["to"]:
        if k in ST.signers(r):
            q = ST.binding_authored(S, {"offer": r["id"], "k": k})
            a = q["k"] if q else a
    return (a is not None and _is(S, r["id"], a, P)) or peer_of_signer(S, r["id"], r["obj"], P, facts, own=False) == "yes"


# ---- who the node KNOWS (CC 3.4, third round): the keys whose rows may name a row in ------------------------------------------------
def devices_of(S, x):
    """x and the keys of the person x is a key of (seat.person_in over the rows held, seat.person_keys); a key of no person is only itself."""
    p = ST.person_in(list(S.Cs), x)
    return {x} | ({p} | set(ST.person_keys(S, p)) if p is not None else set())


def known_person(S, N, facts=None):
    """Part Person: N and the keys of its person (its live owner and the owner's person's keys), and the voices the host binds (n_keys)."""
    return set() if "knows_person_unread" in MUT else set(n_keys(S, N, facts))


def known_contacts(S, N, facts=None):
    """Part Contacts: every signing key of each live contact of N's person (contact_end.contact: a live owner-binding by the person, addressed
    to C): C, and the keys of C's person."""
    if "knows_contact_unread" in MUT:
        return set()
    o = ST.live_owner(S, N)
    if o is None:
        return set()
    out = set()
    for C in sorted({q.get("for_key") for q in S.Cs if ST.is_binding(q) and q.get("for_key") is not None}):
        if CE.contact(S, o, C)[0] == "live":
            out |= devices_of(S, C)
    return out


def rooms_of(S):
    """The rooms held: founding rows of a community (not a self roster or a voice)."""
    return sorted(g["id"] for g in S.Cs if g["kind"] == "offer" and g.get("obj") == g["id"] and ST.kind_of(S.by, g["id"]) not in ST.SELF_KINDS
                  and ST.kind_of(S.by, g["id"]) is not None)


def known_room(S, N, room, facts=None):
    """Part Room(room): where N's person is seated now in the room, every key seated there now (member or agent: live_roster) and the keys of
    each one's person; a room it is not seated in gives nothing. MUTATION knows_room_left_read: a key that was ever named on the room counts."""
    if "knows_room_unread" in MUT:
        return set()
    nk = n_keys(S, N, facts)
    if not nk & {k for q in S.Cs if q.get("obj") == room or q["id"] == room for k in tuple(q.get("to", ()))}:
        return set()                                    # (cheap proof: a key that no row of the room names is not seated in it)
    mem = set(ST.live_roster(S, room))
    if "knows_room_left_read" in MUT:
        mem |= {k for q in S.Cs if q.get("obj") == room and q["kind"] == "offer" for k in q.get("to", ())}
    if not (n_keys(S, N, facts) & mem):
        return set()
    out = set()
    for x in mem:
        out |= devices_of(S, x)
    return out


def known_trusted(facts=None):
    """Part Trusted: the host's own set (facts["trusted"]); unset: nobody."""
    return set() if "knows_trust_unread" in MUT else set((facts or {}).get("trusted") or ())


def known_set(S, N, facts=None):
    return known_person(S, N, facts) | known_contacts(S, N, facts) | known_trusted(facts) | \
        set().union(set(), *(known_room(S, N, g, facts) for g in rooms_of(S)))


def knows(S, N, k, facts=None):
    """The node KNOWS key k: a key of its person (n_keys); a device of a live contact of that person; a key seated now, as a member or an agent,
    in a room its person is seated in, or a device of one so seated; or in the host's trust set. Over the rows held when it is asked.
    MUTATION knows_any_signer: every key."""
    return "knows_any_signer" in MUT or k in known_set(S, N, facts)


def line_named(S, N, r, memo, facts):
    """5: a row a held row NAMES, and r is no request to N's person. The naming row is any row HELD (never a batch that is arriving: a row
    not taken is not held) whose signer the node KNOWS (a row of several voices names by each: one known signer is enough). take() does not
    recurse here."""
    if "line_names_unread" in MUT:
        return False
    rq = is_request(S, N, r, facts)
    if isinstance(rq, tuple):
        return rq
    if rq and "request_by_names" not in MUT:
        return False
    ks = None
    for h in sorted(S.Cs, key=lambda x: x["id"]):
        if h["id"] != r["id"] and r["id"] in h["names"]:
            ks = known_set(S, N, facts) if ks is None else ks
            if "knows_any_signer" in MUT or any(x in ks for x in ST.signers(h)):
                return True
    return False


def _unset(q, N):
    """The row states no subject, or states several with this node among them (on the wire there is exactly one, so which is meant cannot be told).
    Several without this node: about others, ignored. MUTATION unstated_multi_unread: several subjects are never read as unset."""
    sub = tuple(q.get("subjects", ()))
    return not sub or (len(sub) > 1 and N in sub and "unstated_multi_unread" not in MUT)


def unstated(S, N, skip=None):
    """The least id of a held row of the two refusal families (`config:refused_peer`, `config:admission`) that states no subject (on the wire the
    row's `sub`) AND that could be a refusal in force here: signed by the node or by a key of its live owner (the signer test of 1.1). Else None.
    A refusal that does not say whom it is about may be about this node: it is not read as about another one. Where one is held, no row is taken
    until it is stated (take waits on it). `skip`: the row asked about (an arriving row is not held; it never waits on itself). A row signed by
    anybody else is ignored whatever it leaves out, as is a row that states a subject: one about ANOTHER node (a subject stated, not this node
    alone) stays ignored and never makes this node wait.
    MUTATIONS subject_unset_unread (such a row is ignored: the permissive answer), unstated_multi_unread, unstated_any_signer (a row of any signer counts)."""
    ids = unstated_all(S, N)
    ids = [i for i in ids if i != skip]
    return ids[0] if ids else None


def unstated_all(S, N):
    """The ids (sorted) of every held row that `unstated` reads: the gather keeps them in its prepared part."""
    if "subject_unset_unread" in MUT:
        return []
    return sorted(q["id"] for q in S.Cs if q.get("family") in (REFUSAL, ADMISSION) and _unset(q, N)
                  and ("unstated_any_signer" in MUT or _signed_by_node_or_owner(S, N, q)))


def take(S, N, rid, facts=None, memo=None):
    facts = facts or {}
    memo = {} if memo is None else memo
    if rid in memo:
        return memo[rid]
    r = S.by.get(rid)
    if r is None or ("unconcluded_waits" in MUT and not S.C.get(rid)):
        memo[rid] = ("waits", rid)
        return memo[rid]
    u = unstated(S, N, rid)
    if u is not None:
        memo[rid] = ("waits", u)
        return memo[rid]
    memo[rid] = _take(S, N, r, facts, memo)
    return memo[rid]


def _take(S, N, r, facts, memo):
    ref = refusals(S, N)
    if not ref:
        return ("taken",)
    rid = r["id"]
    s = r["signer"]
    # the peers the row is from, and those it may be from (a wait)
    froms, waits = [], []
    for p in sorted({p for _, p in ref}):
        if "signer_only" in MUT:
            st = "yes" if s == p else "no"
        else:
            st = peer_of_signer(S, rid, s, p, facts)
        if "carrier_read" in MUT and r.get("carrier") is not None and st == "no":
            st = peer_of_signer(S, rid, r["carrier"], p, facts)
        if st == "yes":
            froms.append(p)
        elif st == "wait":
            waits.append(p)
    for p in list(waits):
        if "wait_both_refused_unread" not in MUT and _owners_refused(S, rid, s, [q for _, q in ref]):
            waits.remove(p)
            froms.append(p)
    if not froms and not waits:
        return ("taken",)
    if "wait_over_line" in MUT and waits:
        return ("waits", rid)
    # lines independent of the peer
    lines = [line_room(S, N, r, facts), line_ends(S, N, r), line_named(S, N, r, memo, facts)]
    first_wait = next((x for x in lines if isinstance(x, tuple)), None)
    if any(x is True for x in lines):
        return ("taken",)

    pend = []

    def excused(p):
        if line_keyrec_roster(S, N, r, p, facts):
            return True
        b = line_binding(S, N, r, p, facts)
        if isinstance(b, tuple):
            pend.append(b)
            return False
        return b

    open_from = [p for p in froms if not excused(p)]
    open_wait = [p for p in waits if not excused(p)]
    if not open_from and not open_wait:
        return ("taken",)
    if first_wait is None and pend:
        first_wait = pend[0]
    # a line that waits and no line that takes: it waits, never not taken (MUTATION line_wait_unread)
    if first_wait is not None and "line_wait_unread" not in MUT:
        return ("waits", first_wait[1])
    if open_from:
        p = sorted(open_from)[0]
        return ("not_taken", min(i for i, q in ref if q == p))
    return ("waits", rid)


# ---- 1.4 and 1.5 ------------------------------------------------------------------------------------------------------------
def bytes_answer(S, N, digest, facts=None):
    """Bytes are refused only where every row that commits to them is not taken (1.4)."""
    facts = facts or {}
    rows = sorted(r["id"] for r in S.Cs if digest in r.get("commits", ()))
    if not rows:
        return ("waits", digest) if "bytes_none_refused" not in MUT else ("refused", "none")
    memo = {}
    got = [take(S, N, i, facts, memo) for i in rows]
    if "bytes_any" in MUT:
        bad = [g for g in got if g[0] == "not_taken"]
        if bad:
            return ("refused", bad[0][1])
    if any(g[0] == "taken" for g in got):
        return ("taken",)
    if any(g[0] == "waits" for g in got):
        return ("waits", min(g[1] for g in got if g[0] == "waits"))
    return ("refused", min(g[1] for g in got))


def returns_room_key(S, N, claim):
    """A sealed invitation that claims a person (the host's fact, the same as 1.2's room-key fact): N returns it no room key while a
    refusal of that person stands. `claim`: a person, None (it claims nobody) or UNREAD (the host cannot read the claim: it waits)."""
    if "room_key_returned_unread" in MUT:
        return ("returns",)
    u = unstated(S, N) if "claim_unstated_unread" not in MUT else None
    if u is not None:                                  # a refusal that states no subject may be about the claimed person: not returned yet
        return ("waits", u)
    if claim == UNREAD:
        return ("waits", "claim")
    if claim is None:
        return ("returns",)
    hit = [i for i, p in refusals(S, N) if p == claim]
    return ("refuses", min(hit)) if hit else ("returns",)


def yes_stands(S, N, person):
    """A yes to be shown an address, given to `person` by N's person (a fact on the devices, no row), ends while N refuses `person` (1.5)."""
    if "yes_unread" in MUT:
        return ("stands",)
    u = unstated(S, N) if "yes_unstated_unread" not in MUT else None
    if u is not None:
        return ("waits", u)
    hit = [i for i, p in refusals(S, N) if p == person]
    return ("ended", min(hit)) if hit else ("stands",)
