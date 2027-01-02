"""
key_grant.py: does a key grant conclude (CC 3.3.2; the crate's `key_grant` module). One answer over the rows, composed of the
seat model's reads (seat.py: members_at_row, person_of, author_person_at) and the key lane's end rule (key_end.py: counts_by).

A key grant is a `key_grant:{axis}:v1` row, axis `epoch`, `content` or `stream`. Its facts, `row["kg"]`: dimension, sub (the
voice the key is wrapped to), recipient_key, owner, room (None: `self`), minter and epoch/community (the epoch axis), at_rest
(the sealed digest, the content axis), cites (the grants a forward cites); the row's `signer` and `cosigners` are its proven keys.

    concludes(S, gid, ...) -> ("concludes", "sealer") | ("concludes", "forward", id) | ("concludes_nothing", token) |
                              ("waits", ("row", id) | ("sealing", digest) | ("incomplete",)) | ("not_a_grant",)

"A grant whose signer is not its sealer is admitted and concludes nothing" (CC 3.3.2): the row is kept and fills no slot; the
answer is never a refusal. The legs, in order: shape (a row that is no key grant is `not_a_grant`); 2 the voice is seated
(`key_grant_recipient_not_seat`); 3 the recipient key is the voice's at the row (`key_grant_key_not_of_voice`); 4 a proven key
speaks for the sealer AND counts by the end rule (`key_grant_signer_not_sealer`); 5 (epoch only) a forward: the row cites a grant
of the same mint to the same voice that concludes, directly or through cited forwards, and a proven key speaks for the voice and
counts: it stands where SOME cited chain concludes and falls only where every cited chain falls. A visited set bounds the chains;
where the host says its presentation is not `complete`, a chain that cannot be followed WAITS, never falls.

    in_force_at(S, gid, at, removals)   lane A (CC 3.3.2, rule 4): the grant concludes at its own head; it is out of force from the
                                        head of a roster eviction of the SIGNER that is concurrent with it, for any act standing at a
                                        row that has that eviction in its past. `removals`: the rows that evict the signing key.

MUTATIONS (each must change a case of check_key_grant.py):
    seat_unread, minter_seat_ended_unread (a minter whose place on its person's list ended still mints), seat_key_unread (a seat that names a further key of the voice's list seats nobody), key_of_voice_unread, author_fallback_unread, sealer_unread, end_unread (lane B), end_any_key (every proven key must
    count), forward_unread, forward_every_chain (a forward stands only where every chain concludes), forward_first_chain,
    forward_end_unread, placement_stated (content: the sealing row's stated scope), sealing_wait_unread, recipient_eviction_ends
    (lane A reads the recipient), concurrent_unread (any eviction in the past ends), past_ends (an eviction in the grant's past
    ends it), minter_unread (epoch minter not seated), mint_any (a forward of another mint), voice_any (a forward to another voice).
    A grant that names several roster heads (GRANT_HEADS.md; `_roster`): first_head_only, all_tips_in_past, members_union,
    ancestor_refused, dup_refused, and unheld_head_skipped (planted in check_key_grant.conclude).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()
NOT_SEAT, NOT_VOICE, NOT_SEALER = "key_grant_recipient_not_seat", "key_grant_key_not_of_voice", "key_grant_signer_not_sealer"


def grant(id, signer, axis, sub, recipient_key, owner=None, room=None, minter=None, epoch=1, at_rest=None, cites=(), head=(),
          cosigners=(), names=(), shape=True):
    kg = {"dimension": "key_grant:%s:v1" % axis if shape else "chat:message", "sub": sub, "recipient_key": recipient_key,
          "owner": owner, "room": room, "minter": minter, "epoch": epoch, "at_rest": at_rest, "cites": tuple(cites)}
    nm = tuple(names) + tuple(cites) + tuple(head)
    return {"id": id, "kind": "note", "signer": signer, "names": nm, "family": "note", "head": tuple(head),
            "cosigners": tuple(cosigners), "kg": kg}


def sealing(id, signer, digest, names=(), head=()):
    return {"id": id, "kind": "note", "signer": signer, "names": tuple(names) + tuple(head), "family": "note",
            "head": tuple(head), "seals": digest}


def _person(S, rid, k):
    """The person key k is in row rid's OWN causal past (CC 3.3.2: "The seat is read in the row's own causal past, so a seat that
    ends after the grant leaves the grant standing"). An eviction concurrent with the row is no part of that past: the grant counts
    at its own head, and what the eviction puts out of force is read by in_force_at. MUTATION concurrent_eviction_cuts: the
    person as a vote is counted (rule 4: a concurrent eviction cuts)."""
    if "concurrent_eviction_cuts" in MUT:
        return ST.person_of(S, rid, k)
    if not S.C.get(rid):
        return None
    return ST.person_in([q for q in S.Cs if q["id"] in S.anc[rid]], k)


def _same(S, at, k, x):
    """k is x or a key of x (its person): the person k counts as at the row, the voice x counts as or is."""
    if k == x:
        return True
    p = _person(S, at, k)
    return p is not None and (p == x or p == _person(S, at, x))




def _wait_id(S, x):
    """The row a row not read waits on: the first name it has that is not held; the row itself where it is not among the rows read
    (a row that names one not held is not kept, so the caller has only the row to ask for again)."""
    r = S.by.get(x)
    missing = sorted(n for n in (r["names"] if r else ()) if n not in S.by)
    return missing[0] if missing else x


def _proven(r):
    return (r["signer"],) + tuple(r.get("cosigners", ()))


def _roster(S, at, room):
    """The keys on the room's roster at the heads the row `at` names (all of them, the model's `head`): ST.members_at_row, which
    folds several heads (CC 2.7.8). ('wait', id) where a head is not held. The planted breaks (GRANT_HEADS.md) read the heads another way:
    first_head_only (only the first named), all_tips_in_past (every roster tip in the row's past, the named heads unread),
    members_union (the union of each head's own roster), ancestor_refused (a named head that is an ancestor of another makes the grant
    read no roster), dup_refused (so does a name that repeats). unheld_head_skipped (a name not held is dropped from the rows before
    they are kept) is planted in check_key_grant.conclude, since a row that names a row not held is not kept at all."""
    r = S.by.get(at)
    heads = tuple(r.get("head", ())) if r is not None else ()
    if r is None or len(heads) < 1 or not MUT & HEAD_PLANTS:
        return ST.members_at_row(S, at, room)

    def read(hs):
        saved = r["head"]
        r["head"] = tuple(hs)
        try:
            return ST.members_at_row(S, at, room)
        finally:
            r["head"] = saved
    if "first_head_only" in MUT:
        return read(heads[:1])
    if "dup_refused" in MUT and len(set(heads)) != len(heads):
        return frozenset()
    if "ancestor_refused" in MUT and any(a != b and a in S.anc.get(b, ()) for a in heads for b in heads):
        return frozenset()
    if "all_tips_in_past" in MUT:
        acts = [q["id"] for q in S.Cs if q["kind"] in ("offer", "unseat") and q.get("obj") == room and q["id"] in S.anc[at]
                and (q.get("conf") == "group" or q["id"] == room)]
        tips = [a for a in acts if not any(a in S.anc[b] for b in acts if b != a)]
        return read(tips or heads)
    if "members_union" in MUT:
        out = set()
        for h in heads:
            m = read([h])
            if isinstance(m, tuple):
                return m
            out |= m
        return frozenset(out)
    return ST.members_at_row(S, at, room)


HEAD_PLANTS = {"first_head_only", "unheld_head_skipped", "dup_refused", "ancestor_refused", "all_tips_in_past", "members_union"}


def _seated(S, at, room, k):
    """The key k is on the room's roster at row `at`, or (room None, at `self`) is read by the caller. ('wait', id) passes up."""
    m = _roster(S, at, room)
    if isinstance(m, tuple):
        return m
    return k in m


def _voice_seated(S, at, room, k):
    """Leg 2 at a room: the voice k is seated at row `at`. The roster is the keys its seats name; a seat that names a further key of a
    person's list is that person's seat (CC 4.5.4, "A seat that names a further key of a person's list": "A person's seat is the seat
    of the person whose list gave the key that place, unless the row's past has the eviction that ends it"), so the voice is seated
    where a seat names it, or names a key that the list the row's past holds gives to it: seat.as_persons, the one reading of whose
    seat a key's is (the MLS members and every count read it). MUTATION seat_key_unread: only the keys the seats name (0.19.1)."""
    m = _roster(S, at, room)
    if isinstance(m, tuple):
        return m
    if k in m or "seat_key_unread" in MUT:
        return k in m
    return k in ST.as_persons(m, [q for q in S.Cs if q["id"] in S.anc[at]], room)


def _live_in_seat(S, at, room, m):
    """The key m, which the roster holds, is a live key of the seat it holds at row `at`: the seat is its own, or it is the person's and m
    is a key of that person's list in the row's own past. "The evicted key gives no voice for the seat and is owed nothing by it" (CC 4.5.4):
    a device its person took off the list is no "active member occurrence" (CC 3.3.2) and mints nothing, though the seat stays the person's.
    MUTATION minter_seat_ended_unread: the roster's key mints whatever has become of its place."""
    x = ST.as_persons(frozenset({m}), [q for q in S.Cs if q["id"] in S.anc[at]], room)
    return x == {m} or _person(S, at, m) in x


def _speaks(S, gid, at, r, g, placed):
    """Leg 4: the proven keys that speak for the sealer, or ('wait', ...), or None where the axis names none. -> list of keys."""
    axis = g["dimension"].split(":")[1]
    pk = _proven(r)
    if axis == "epoch":
        m = g["minter"]
        if "minter_unread" not in MUT:
            if g["room"] is not None:
                s = _seated(S, at, g["room"], m)
                if isinstance(s, tuple):
                    return ("wait", ("row", s[1]))
                if s and "minter_seat_ended_unread" not in MUT and not _live_in_seat(S, at, g["room"], m):
                    return []       # the seat is a person's and the minter's place on that person's list has ended
                if not s:
                    # a minter the roster does not hold under its own key: a live key there of a person or voice it does hold ("an active
                    # member occurrence", CC 3.3.2), which signs its own grants: no other key of the voice speaks in its name, so one that is
                    # off the list writes none for it. (A mint under the voice's own name is signed by any key of the voice.) MUTATIONS
                    # minter_roster_key_only (0.16.1); minter_sibling_signs
                    p = _person(S, at, m)
                    if "minter_roster_key_only" in MUT or p is None or _voice_seated(S, at, g["room"], p) is not True:
                        return []
                    return [k for k in pk if k == m or ("minter_sibling_signs" in MUT and _same(S, at, k, m))]
            elif m != g["owner"]:
                return []
        return [k for k in pk if _same(S, at, k, m)]
    if axis == "content":
        rows = sorted((x for x in S.Cs if x.get("seals") == g["at_rest"]), key=lambda x: x["id"])
        if not rows:
            return ("wait", ("sealing", g["at_rest"]))
        out, wait = [], None
        for s in rows:
            writer = _person(S, s["id"], s["signer"]) or s["signer"]
            pl = placed.get(s["id"], ("refused",))
            if "placement_stated" in MUT:
                pl = ("placed", s.get("scope_room"))
            if pl[0] == "wait":
                wait = wait or ("row", pl[1])
                continue
            fam = pl[1] if pl[0] == "placed" else None
            if g["owner"] == writer or (fam is not None and g["owner"] == fam):
                out += [k for k in pk if _same(S, at, k, writer) and k not in out]
        if not out and wait:
            return ("wait", wait)
        return out
    # stream
    o = g["owner"]
    ok = [k for k in pk if _same(S, at, k, o)]
    if not ok and g["room"] is not None and o == g["room"]:
        m = _roster(S, at, g["room"])
        if isinstance(m, tuple):
            return ("wait", ("row", m[1]))
        ok = [k for k in pk if any(_same(S, at, k, x) for x in m)]
    return ok


def _by_sealer(S, gid, at, placed, reader=None):
    """Legs 2 to 4 of the grant row `gid`, read at row `at`. -> ('ok', [keys that speak and count]) | ('nothing', token) | ('wait', w)."""
    r = S.by[gid]
    g = r["kg"]
    if "seat_unread" not in MUT:
        if g["room"] is None:
            if g["owner"] != g["sub"]:
                return ("nothing", NOT_SEAT)
        else:
            s = _voice_seated(S, gid, g["room"], g["sub"])
            if isinstance(s, tuple):
                return ("wait", ("row", s[1]))
            if not s:
                return ("nothing", NOT_SEAT)
    if "key_of_voice_unread" not in MUT:
        p = _person(S, gid, g["recipient_key"])
        ok = p == g["sub"]
        if not ok and p is None and g["recipient_key"] == g["sub"] and "author_fallback_unread" not in MUT:
            ok = ST.author_person_at(S, gid, g["recipient_key"]) == g["recipient_key"]
        if not ok:
            return ("nothing", NOT_VOICE)
    if "sealer_unread" in MUT:
        return ("ok", list(_proven(r)))
    sp = _speaks(S, gid, at, r, g, placed)
    if isinstance(sp, tuple):
        return ("wait", sp[1])
    if not sp:
        return ("nothing", NOT_SEALER)
    if "end_unread" in MUT:
        return ("ok", sp)
    counting = [k for k in sp if KE.counts_by(S, gid, k, reader)]
    if "end_any_key" in MUT and len(counting) != len(sp):
        counting = []
    if not counting:
        return ("nothing", NOT_SEALER)
    return ("ok", counting)


def concludes(S, gid, placed=None, complete=True, at=None, reader=None):
    placed = placed or {}
    at = at or gid
    r = S.by.get(gid)
    if r is None or not S.C.get(gid):
        return ("waits", ("row", _wait_id(S, gid)))
    g = r.get("kg")
    if g is None or not g["dimension"].startswith("key_grant:") or g.get("recipient_key") is None:
        return ("not_a_grant",)
    res = _by_sealer(S, gid, at, placed, reader)
    if res[0] == "ok":
        return ("concludes", "sealer")
    if res[0] == "wait":
        return ("waits", res[1])
    if g["dimension"].split(":")[1] != "epoch" or "forward_unread" in MUT or (res[1] != NOT_SEALER and "forward_any_leg" not in MUT):
        return ("concludes_nothing", res[1])
    return _forward(S, gid, placed, complete, at, reader)


def _forward(S, gid, placed, complete, at, reader):
    r = S.by[gid]
    g = r["kg"]
    voice_keys = [k for k in _proven(r) if _same(S, at, k, g["sub"]) and (
        "forward_end_unread" in MUT or KE.counts_by(S, gid, k, reader))]
    if not voice_keys:
        return ("concludes_nothing", NOT_SEALER)
    visited = {gid}
    waits = []

    def chain(x):
        """-> the id of a grant concluding by the sealer that x's chain reaches, or None; collects waits."""
        rx = S.by[x]
        out = None
        for c in (rx["kg"]["cites"][:1] if "forward_first_chain" in MUT else rx["kg"]["cites"]):
            if c in visited:
                continue
            visited.add(c)
            if c not in S.by or not S.C.get(c):
                waits.append(("row", _wait_id(S, c)))
                continue
            gc = S.by[c].get("kg")
            if gc is None:
                continue
            same_mint = gc["dimension"].split(":")[1] == "epoch" and (
                "mint_any" in MUT or (gc["room"], gc["minter"], gc["epoch"]) == (g["room"], g["minter"], g["epoch"]))
            if not same_mint or (gc["sub"] != g["sub"] and "voice_any" not in MUT):
                continue
            direct = _by_sealer(S, c, c, placed, reader)
            if direct[0] == "ok":
                if out is None:
                    out = c
                continue
            if direct[0] == "wait":
                waits.append(direct[1])
            # a cited forward: its own voice key counts, and its chain stands
            vk = [k for k in _proven(S.by[c]) if _same(S, c, k, gc["sub"]) and (
                "forward_end_unread" in MUT or KE.counts_by(S, c, k, reader))]
            if vk:
                via = chain(c)
                if via is not None and out is None:
                    out = via
        return out
    got = chain(gid)
    if "forward_every_chain" in MUT and got is not None:
        for c in r["kg"]["cites"]:
            if c in S.by and S.by[c].get("kg") is not None:
                d = _by_sealer(S, c, c, placed, reader)
                if d[0] != "ok" and chain(c) is None:
                    got = None
    if got is not None:
        return ("concludes", "forward", got)
    if waits:
        return ("waits", sorted(set(map(repr, waits)))[0] and waits[0])
    if not complete:
        return ("waits", ("incomplete",))
    return ("concludes_nothing", NOT_SEALER)


def in_force_at(S, gid, at, removals):
    """Lane A. False where a row of `removals` (evicting the signing key) is concurrent with the grant and in the past of `at`."""
    for e in removals:
        if e not in S.by:
            continue
        if "past_ends" in MUT and e in S.anc[gid]:
            return False
        if "concurrent_unread" in MUT:
            if e in S.anc[at]:
                return False
            continue
        if e in S.anc[at] and S.concurrent(e, gid):
            return False
    return True
