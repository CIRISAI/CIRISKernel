"""
route_row.py: THE ROUTE ROW IN FORCE FOR A NODE KEY (CC 3.3.6.2, CC 5.3.4). A reference: from the rows a node
holds that bear on one node key, which of that key's `transport_destination` bindings is in force, if any.

The rule, as the Constitution's maintainer stated it to the kernel (2026-11-29; there is no model of it in the
Constitution: the statement is the rule, and the cases below are its model):

    The route row in force for a node key: over that key's `identity:occurrence` rows carrying
    `transport_destination`. A row superseded by its signer's `supersedes` is replaced; a withdrawn one is gone;
    exactly one unreplaced row is in force; two unreplaced rows neither of which has the other in its past are
    CONTESTED and none is in force until a row names both; none unreplaced is none. A pinned seat's binding is
    the one the bundle in force cites, whatever else is held.

Where the pinned text (v1.0-rc23-pre2) backs each clause:
    the binding is an `identity:occurrence` row carrying `transport_destination`, authored and signed by the
        identity it binds: CC 3.3.6.2 (part_3 lines 1991, 2005-2013); its members, part_2 lines 1179-1190
    a supersession: `refs.target`, "the occurrence this one supersedes", part_2 line 1122; rotation "is a new
        `identity_occurrence` `supersedes`-ing the prior", part_3 line 1999; the resolver reads "the occurrence
        is non-superseded + within `valid_until`", part_3 line 1997; `supersedes` replaces "a prior one by the
        same attester", part_2 line 321
    a withdrawal: CC 2.4.1.1, part_2 lines 332-336 (who may withdraw: the rule table, 358-364); an occurrence's
        eviction "is a `withdraws` against the `identity_occurrence` row ... landing under CC 3.3.6.4", part_3
        line 1959
    concurrent: "two rows where neither names the other, directly or through other rows", CC 2.7.2, part_2
        line 1807; "a row that names both may decide between them", CC 2.7.7 rule 3, part_2 line 1897; the same
        shape for one signer's claims, "a row replaces every row of the group that it has in its causal past",
        part_3 line 849
    a row of or by another key: "a row signed by or about another key is refused and never stored", CC 5.3.3.10
        E1 step 7, part_5 line 689
    an ended key: "a row lapses when its signer's key has ended and no row that has not lapsed names it",
        CC 2.4.1.1, part_2 line 411
    a pinned seat: "every row the bundle seats stands in `refs.also` under `cites`, by row id ... the
        `transport_destination` binding of each seat", whose `identity_key_id` and `occurrence_key_id` are the
        seat's identity reference, CC 2.6.1.11, part_2 line 1413; "the bundle names, by row id in `refs`, each
        seated serve node's signed `transport_destination` binding", CC 5.3.4, part_5 line 782; a seat's transit key "is first the one its
        binding in the genesis bundle carries, and it moves only by `transport:canonical_rebind`", CC 3.3.6.2,
        part_3 line 2003; bundle verification "never [checks] its age", part_5 line 794

How this reference reads the rule. Points 1 to 8 carry the Constitution's rulings of 2026-11-30 on the eight
points the statement left open (Q1 to Q8): six as first read here (Q1, Q2, Q3, Q5, Q6, Q8), two sharpened (Q4,
Q7). Each is marked "ruled 2026-11-30".

1. The rows read are the node key's own bindings: kind `route` (a binding) or `supersedes` (a binding that
   supersedes `target`) that binds the node key (`of`) and carries the node key's own statement among its voices
   (`voices`: every key whose verified statement is on the row, the signer included). Q4, ruled 2026-11-30: a
   binding of K is read only where K's own statement is on it (CC 3.2, part_3 line 1124: "a remote party cannot
   sign a binding onto an unclaimed node's `key_id`"; the occurrence's second voice is the occurrence key's own
   statement, part_2 line 1107, part_3 line 1957). So a binding signed alone by another occurrence of the same
   identity binds nothing for K, and one that also carries K's statement is K's binding. A row K signs binding
   another key is not K's route (CC 5.3.3.10 E1 step 7).
2. REPLACED: a binding of the key that is in the past of another binding of the key (that row names it, directly
   or through other rows) is replaced, and no instant decides. A supersession names its target, so it replaces
   it; a row that names both rows of a contest replaces both, which is "until a row names both". Q1 and Q2, ruled
   2026-11-30: by causal past, no `supersedes` needed (CC 3.1.11, part_3 line 849: "a row replaces every row of
   the group that it has in its causal past, and no instant decides"). A binding that is itself withdrawn or past
   its end still replaces what it names: a withdrawal reaches forward only (CC 2.4.1.1). Q5, ruled 2026-11-30.
3. GONE: a binding with an admitted withdrawal (`withdraws`, `target`) held is gone. Admitted: signed by a voice
   of the binding (its signer, rule 1; the node key, its subject, rule 2), or one the caller says concludes
   (`concludes`: an eviction landed under the self roster's count, a delegate under rule 4). Any other withdrawal
   is not read. A withdrawal of a withdrawal restores nothing. Q3, ruled 2026-11-30.
4. A binding past its own stated end (`expired`: its `valid_until` at or before the caller's present, CC 3.3.6.2
   (3)) is never in force and contests nothing. Q6, ruled 2026-11-30.
5. THE KEY'S END, from the key lane (`key_state`): `live`; `lapsed` (its records' `valid_until` passed, and no
   revocation): its rows lapse and none is in force, except a pinned seat (the bundle names the row, so it does
   not lapse, CC 2.4.1.1, part_2 line 411); `revoked` (its own revocation, which alone makes an end final,
   CC 2.4.1.1, part_2 line 413): none, pinned or not. Q7, ruled 2026-11-30.
6. Over what remains unreplaced: none is NONE, exactly one is IN FORCE, two or more are CONTESTED (they are then
   pairwise concurrent: a pair with one in the other's past has one replaced).
7. PINNED: where the caller passes the row in force for this seat, that row is the answer whatever else is held
   (PINNED), not read against its age, its supersessions or its withdrawal. Not held, the answer waits for it
   (UNDECIDED). A cited row that is not a binding of the key is NONE (bundle verification refuses such a bundle,
   CC 5.3.4). Q8, ruled 2026-11-30: the caller passes the binding the bundle in force cites, replaced by the
   newest `transport:canonical_rebind` that concluded over that bundle's holders. 0.6: the pin is of two kinds,
   `cited` (that binding, which must be a binding of the key) and `rebind` (the re-bind: a holders' counted row
   with no statement by the node, so it is no binding and `binds` is not asked; held is all that is read, else
   UNDECIDED with it). Which re-bind is the newest, and that it counted over the bundle in force, is the root's
   answer (`trust_root/root.py`, `pinned`).
8. UNDECIDED: where the caller's past cannot tell whether a binding is in another's past, the answer waits on
   the row it names. A binding a held row names directly is read from the row and never asked of the past. A row known to be in another's past
   never has that other in its own, so nothing below it is asked for: with r5 superseding r4, both held, r5 is in force though r3 is not held.
9. EVICTION (the Constitution's ruling of 2026-11-30, for 0.5.6): "an eviction is a `withdraws` against the
   `identity_occurrence` row" (CC 3.3.6, part_3 line 1959), and "a key binds only through an occurrence not
   evicted. An occurrence is evicted only by an eviction that has concluded" (CC 2.6.1.7, part_2 line 1326). The
   wire eviction (`identity:occurrence_revocation`) names the occurrence by its key (`occurrence_key_id`, its
   `sub`) and names no binding row, so it is read as it is: kind `evicts`, `of` the occurrence key it evicts. A
   CONCLUDED eviction of the node key (`concludes`, the self roster's answer) ends every binding of the key that
   does not have the eviction in its past; a binding with the eviction in its past is not reached by it. Read so:
   - a binding concurrent with the eviction is ended: it is a binding of the occurrence the eviction ends (CC 2.7.7:
     a removed key's row concurrent with the removal "is not in force from the removal's head on", part_2 line
     1904; the self roster's model, "a merge of a tip that evicted a key and one that did not: the key stays
     evicted", part_3 line 2173; the content and seat lanes cut a removed key's row "not in the removal's past");
   - an eviction whose conclusion the self roster's lane cannot tell yet (`waits`, the row it waits on) makes the
     answer UNDECIDED with that row wherever it reaches a binding that would otherwise be unreplaced;
   - the key's own revocation of its occurrence (an `evicts` row it signs itself) needs no conclusion: it "retires
     its transport self-occurrence and evicts nothing" (CC 3.3.6.4, part_3 line 2101), so it ends the bindings it
     reaches as a concluded eviction does;
   - an eviction of the key under any identity ends every binding of the key: the evicted key stays live only as
     a bare key, and a bare key binds nothing (part_2 line 1326);
   - a pinned seat's binding stands against every eviction (ruled 2026-11-30): a serve seat is a node key with its
     own node identity, so no person's self-roster eviction reaches it; it moves only by a later bundle or a
     counted `transport:canonical_rebind`; it stops serving where its owner-binding is withdrawn
     (`serve_seat_owner_unannounced`, another answer than its route); only the node key's own revocation ends it
     (point 5);
   - a device occurrence re-added after its eviction: a binding with the eviction in its past is not reached by
     it, and counts (ruled 2026-11-30);
   - THE GENESIS PAIR, never again (ruled 2026-11-30): an eviction of the pair (`pair`: its `identity_key_id`
     equals its `occurrence_key_id`, "the genesis key's eviction is an `identity_occurrence` revocation of the
     pair (fedID, fedID)", CC 3.3.6.4, part_3 line 2101) signed by another key and concluded ends every binding
     of the key, those with the eviction in their past included: "an evicted genesis key is not re-established by
     a later assertion of the pair". Not over-cut: the key's own revocation of its pair "retires its transport
     self-occurrence and evicts nothing", so it ends the bindings it reaches and a later binding counts; and "a
     revocation of the pair that carries no roster-door vote does not evict" (one not concluded ends nothing);
   - the genesis pair's final eviction reaches only the bindings under the evicted genesis identity (ruled
     2026-11-30: the bar "not re-established by a later assertion of the pair" is of the pair (fedID, fedID)): a
     binding whose `identity` is the key, or is not stated (fail closed). A binding under another identity X (the
     same node key added as a device under X) is X's roster's to end: the eviction reaches it by the ordinary rule,
     so one with the eviction in its past stands (a concluded add under X after the eviction binds), and one
     concurrent with it is ended. That last is more than the text, never less (a named limit: CC 3.3.6.4 has one
     roster's eviction end only the seats under its own identity; X restores the route by a later concluded add);
   - the earlier presentation, a `withdraws` of each reached binding with `concludes` true, gives the same answer
     (check_route_row.py, derived_alike).

The answer: ("in_force", id) | ("contested", ids) | ("none",) | ("pinned", id) | ("undecided", id).

    python3 -I route_row.py      run the case table; exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True

N, X = "N", "X"      # N: the node key asked about; X: another key
BINDS = ("route", "supersedes")
OWNED = "owner_binding"   # an owner-binding of a node key (CC 3.2): no route, read only by ever_bound
MUT = set()          # planted breaks, switched on by check_route_row.py (PLANTS)


def row(id, kind, signer=N, of=None, target=None, names=(), expired=False, concludes=False, cosigners=(),
        waits=None, pair=False, identity=None, self_scoped=False):
    """A row as the reference reads it. A binding binds `of` (its signer's own key by default); a supersession
    and a withdrawal name their target. `voices`: the signer and each cosigner (a further verified statement
    over the same payload). `identity`: on a binding, the identity it is an occurrence of (its `identity_key_id`),
    or None where the caller does not say. `self_scoped`: on a binding, its scope (`cohort_scope`) is `self`, the key's
    own roster: such a binding announces nothing (`ever_bound`). An owner-binding (`owner_binding`) binds the node `of`
    (its signer by default: the node's statement and its owner's are on the one row) and states its scope the same way."""
    names = tuple(names)
    if target is not None and target not in names:
        names = (target,) + names
    if of is None and (kind in BINDS or kind == OWNED):
        of = signer
    voices = [signer] + [k for k in cosigners if k != signer]
    out = {"id": id, "kind": kind, "signer": signer, "of": of, "target": target, "names": list(names),
           "expired": expired, "concludes": concludes, "voices": voices}
    if kind in BINDS and identity is not None:
        out["identity"] = identity
    if (kind in BINDS or kind == OWNED) and self_scoped:
        out["self_scoped"] = True
    if kind == "evicts":
        out["waits"] = waits
        if pair:
            out["pair"] = True
    return out


def route(id, names=(), **kw):
    return row(id, "route", names=names, **kw)


def sup(id, target, names=(), **kw):
    return row(id, "supersedes", target=target, names=names, **kw)


def wd(id, target, signer=N, **kw):
    return row(id, "withdraws", signer=signer, target=target, **kw)


def other(id, names=(), signer=N):
    return row(id, "other", signer=signer, names=names)


def ob(id, names=(), **kw):
    """An owner-binding of a node key (the signer's by default), its owner a cosigner where one is given."""
    return row(id, OWNED, names=names, **kw)


def ev(id, key, names=(), signer=X, concludes=True, waits=None, pair=False):
    """An eviction of the occurrence of `key` (`identity:occurrence_revocation`, `of` = its `occurrence_key_id`):
    concluded, not, or waiting on the row `waits` for its conclusion; `pair`: of the genesis pair (its
    `identity_key_id` is the same key)."""
    return row(id, "evicts", signer=signer, of=key, names=names, concludes=concludes, waits=waits, pair=pair)


class Need(Exception):
    """The past cannot tell until the caller holds this row."""

    def __init__(self, id):
        super().__init__(id)
        self.id = id


def past_of(rows, hidden=None):
    """The causal past by what the held rows name. A walk that reaches `hidden` (a row the caller does not hold)
    cannot tell, and raises Need with it, unless it finds the answer."""
    by = {r["id"]: r for r in rows}

    def in_past(a, b):
        todo, seen, need = [b], set(), None
        while todo:
            x = todo.pop()
            if x == hidden:
                need = x
                continue
            r = by.get(x)
            if r is None:
                continue
            for n in r["names"]:
                if n == a:
                    return True
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        if need is not None:
            raise Need(need)
        return False
    return in_past


KEY_STATES = ("live", "lapsed", "revoked")


def binds(r, key):
    """A binding of the key: a route row or a supersession binding the key, with the key's own statement on it."""
    if r["kind"] not in BINDS:
        return False
    if "foreign_read" in MUT:                               # MUTATION: a row of the key without its statement binds
        return r["of"] == key
    if "cosigner_unread" in MUT:                            # MUTATION: only the signer's statement is read
        return r["signer"] == key and r["of"] == key
    return key in r["voices"] and r["of"] == key


def scan(rows, key, past_arg=None, extra=frozenset()):
    """THE ONE WALK of what replaces what (points 2 to 6, 8, 9): over the binding rows given, each binding's standing, the row the answer waits on, and the bindings left.
    `extra`: bindings replaced from elsewhere (another placement's `refs.target`, route_place.py). Returns (need, left, status, maybe), `status` from each binding's id to
    ("gone",), ("expired",), ("replaced",), ("left",), ("maybe", row: an eviction may end it, the row that tells) or ("unknown", row: the past cannot tell)."""
    held = {r["id"]: r for r in rows}
    raw = past_arg or past_of(rows)

    def past(a, b):
        # a row is never in the past of a row it has in its own: where the walk below `b` meets a row not held, but `a` is known to have `b` in its
        # past, the answer is known (point 8; MUTATION order_unread: it asks for the row not held)
        try:
            return raw(a, b)
        except Need:
            if "order_unread" not in MUT and a in held:
                try:
                    if b in held[a]["names"] or raw(b, a):
                        return False
                except Need:
                    pass
            raise
    bs = [r for r in rows if binds(r, key)]
    by = {r["id"]: r for r in bs}

    def admitted(w):
        t = by.get(w["target"])
        if t is None:
            return False
        if "withdraw_any" in MUT:                           # MUTATION: any withdrawal is read
            return True
        return w["signer"] in t["voices"] or (w["concludes"] and "concludes_unread" not in MUT)
    gone = {w["target"] for w in rows if w["kind"] == "withdraws" and admitted(w)}
    if "withdrawn_stands" in MUT:                           # MUTATION: a withdrawal takes nothing out
        gone = set()

    # point 9: an eviction of the key ends every binding that does not have it in its past. `maybe`: a binding an
    # eviction may end, with the row that tells (the eviction's conclusion waits on it, or the past cannot tell);
    # it matters only where nothing replaces the binding
    left, need, maybe = set(), None, {}
    for e in rows:
        if e["kind"] != "evicts" or e["of"] != key or "eviction_unread" in MUT:   # MUTATION eviction_unread
            continue
        own = e["signer"] == key and "own_revocation_unread" not in MUT      # MUTATION own_revocation_unread
        waits = e["waits"] if "waits_unread" not in MUT else None          # MUTATION waits_unread
        if not own and waits is None and not (e["concludes"] or "unconcluded_eviction_read" in MUT):
            continue
        # the genesis pair evicted by another key: final, whatever comes later, for a binding under the evicted
        # genesis identity (or one that does not say). MUTATIONS pair_not_final (never final), own_pair_final (the
        # key's own pair revocation final too), pair_blanket (final for a binding under another identity too)
        final = e.get("pair", False) and (not own or "own_pair_final" in MUT) and "pair_not_final" not in MUT
        for b in bs:
            under_pair = b.get("identity") in (None, key) or "pair_blanket" in MUT
            try:
                if final and under_pair:
                    pass
                elif "eviction_cuts_later" not in MUT and past(e["id"], b["id"]):   # MUTATION eviction_cuts_later
                    continue
                elif "concurrent_spared" in MUT and not past(b["id"], e["id"]):    # MUTATION concurrent_spared
                    continue
            except Need as x:
                maybe.setdefault(b["id"], x.id)
                continue
            if own or waits is None:
                gone.add(b["id"])
            else:
                maybe.setdefault(b["id"], waits)

    def named(u, v):
        if u["id"] in v["names"]:
            return True
        if "past_unread" in MUT:
            return False
        return past(u["id"], v["id"])

    def replaced(u):
        need = None
        for v in bs:
            if v["id"] == u["id"]:
                continue
            if "past_unread" in MUT and not (v["kind"] == "supersedes" and v["target"] == u["id"]):
                # MUTATION past_unread: only a supersession's target is replaced
                continue
            if "replacer_must_stand" in MUT and (v["id"] in gone or v["expired"]):
                # MUTATION replacer_must_stand: a withdrawn or ended binding replaces nothing
                continue
            try:
                if named(u, v):
                    return True
            except Need as e:
                need = need if need is not None else e.id
        if need is not None:
            raise Need(need)
        return False

    status = {}
    for u in bs:
        if u["id"] in gone:
            status[u["id"]] = ("gone",)
            continue
        if u["expired"] and "expired_counts" not in MUT:   # MUTATION expired_counts
            status[u["id"]] = ("expired",)
            continue
        if u["id"] in extra:                              # replaced from another placement, by name (`refs.target`)
            status[u["id"]] = ("replaced",)
            continue
        try:
            if not replaced(u):
                if u["id"] in maybe:
                    need = need if need is not None else maybe[u["id"]]
                    status[u["id"]] = ("maybe", maybe[u["id"]])
                else:
                    left.add(u["id"])
                    status[u["id"]] = ("left",)
            else:
                status[u["id"]] = ("replaced",)
        except Need as e:
            need = need if need is not None else e.id
            status[u["id"]] = ("unknown", e.id)
    return need, left, status, maybe


def answer(rows, key=N, key_state="live", pinned=None, past=None, pin_kind="cited", extra=frozenset()):
    """The route row in force for `key` over `rows` (module docstring, points 1 to 8). `pinned` is the seat's
    binding in force, `pin_kind` "cited" (the row the bundle cites: it must be a binding of the key) or "rebind"
    (a `transport:canonical_rebind` that replaced it: a holders' counted row with no statement by the node, no
    binding, so it is read as held and not as a binding)."""
    assert key_state in KEY_STATES, key_state
    held = {r["id"]: r for r in rows}
    if key_state == "revoked" and "revocation_as_lapse" not in MUT:   # MUTATION: a revocation read as a lapse
        return ("none",)
    if pinned is not None and "pinned_unread" not in MUT:   # MUTATION pinned_unread: the bundle's row not read
        p = held.get(pinned)
        if p is None:
            return ("undecided", pinned)
        if pin_kind == "rebind" and "rebind_must_bind" not in MUT:   # MUTATION rebind_must_bind: read as a binding
            return ("pinned", pinned)
        if "eviction_beats_pin" in MUT and any(e["kind"] == "evicts" and e["of"] == key and e["concludes"]
                                               for e in rows):   # MUTATION: an eviction ends a pinned seat
            return ("none",)
        return ("pinned", pinned) if binds(p, key) else ("none",)
    if key_state != "live" and "key_end_unread" not in MUT:  # MUTATION key_end_unread
        return ("none",)
    need, left, _, _ = scan(rows, key, past, extra)
    if need is not None:
        return ("undecided", need)
    if len(left) > 1 and "contest_least" not in MUT:        # MUTATION contest_least: the least id is in force
        return ("contested", sorted(left))
    if left:
        return ("in_force", min(left))
    return ("none",)


def ever_bound(rows, key=N):
    """The key was EVER bound (CC 5.4.6 item 1: an identity is anonymous "from its first run or never ... no later act
    unlearns them"; ruled 2026-12-13): the caller holds any binding of the key, read exactly as `answer` reads one
    (`binds`: a route or supersession row that binds the key and carries the key's own statement), at any scope except
    `self`. A withdrawn, superseded, ended, past-its-end or evicted binding counts: the key announced, and its end is
    no unannouncing. A binding at scope `self` does not count. The key's own state is not read.
    AN OWNER-BINDING COUNTS THE SAME WAY (CC 5.4.6 "An announcement is a binding"; ruled 2026-12-17): a row that is an
    owner-binding of the key (`of`), carries the key's own statement, and is at any scope except `self`, whether it is
    live, withdrawn, re-bound or revoked, and whether or not its owner's statement concludes: it showed the node as its
    person's to whoever held it. The owner's key is not bound by it (it is not the row's `of`).
    MUTATIONS ever_bound_in_force_only (the key's route in force: a binding that ended is forgotten),
    ever_bound_self_counts (a self-scoped binding counts), ever_bound_foreign_read (a row of the key without its own
    statement counts), ever_bound_owner_binding_unread (an owner-binding is not read), ever_bound_owner_counts (an
    owner-binding binds every key with a statement on it, its owner too)."""
    if "ever_bound_in_force_only" in MUT:
        return answer(rows, key=key)[0] in ("in_force", "contested", "pinned")
    for r in rows:
        kinds = BINDS if "ever_bound_owner_binding_unread" in MUT else BINDS + (OWNED,)
        if "ever_bound_foreign_read" in MUT:
            if r["kind"] in kinds and r["of"] == key and not (r.get("self_scoped") and "ever_bound_self_counts" not in MUT):
                return True
            continue
        mine = binds(r, key) or (r["kind"] == OWNED and r["kind"] in kinds and key in r["voices"]
                                 and (r["of"] == key or "ever_bound_owner_counts" in MUT))
        if mine and (not r.get("self_scoped") or "ever_bound_self_counts" in MUT):
            return True
    return False


def linked_bound(rows, key, step):
    """Some key L other than `key`, in the closure from `key` under the links `step` (a function from a key to the keys
    one step from it: the seat lane's `linked_keys`: its owners by an owner-binding live or ended, the keys of a self
    roster it is or was seated in, the keys of its person), has `ever_bound(L)` (CC 5.4.6 item 1: "a fresh user key and
    node key with no self roster shared with, and no row linking it to, any announced identity of the person"; ruled
    2026-12-13). Each key is visited once and the closure is followed to its end: a node under an agent under a person
    reaches the person. A statement signed under both keys is no link: `step` does not give it.
    MUTATIONS linked_bound_one_hop (only the keys one step from `key`), linked_bound_key_counts (`key` itself counts
    where it is bound)."""
    seen, todo = {key}, [key]
    if "linked_bound_key_counts" in MUT and ever_bound(rows, key):
        return True
    while todo:
        x = todo.pop()
        for l in sorted(step(x)):
            if l in seen:
                continue
            seen.add(l)
            if ever_bound(rows, l):
                return True
            if "linked_bound_one_hop" not in MUT:
                todo.append(l)
    return False


A, B, C, D = "A", "B", "C", "D"
U, V, W = "U", "V", "W"      # other keys: an owner, an agent, a person
# (name, about, rows, params, answer)
CASES = [
    ("none_held", "no binding of the key: none", [], {}, ("none",)),
    ("one_route", "one binding: in force", [route(A)], {}, ("in_force", A)),
    ("rotation", "a supersession replaces its target (CC 3.3.6.2: rotation is a new occurrence superseding the prior)",
     [route(A), sup(B, A)], {}, ("in_force", B)),
    ("rotation_chain", "a chain of supersessions: the last", [route(A), sup(B, A), sup(C, B)], {}, ("in_force", C)),
    ("withdrawn_only", "the signer's withdrawal: gone, none", [route(A), wd(D, A)], {}, ("none",)),
    ("withdrawn_after_rotation", "the new binding withdrawn: its target stays replaced (Q5)",
     [route(A), sup(B, A), wd(D, B)], {}, ("none",)),
    ("two_concurrent", "two bindings, neither in the other's past: contested",
     [route(A), route(B)], {}, ("contested", [A, B])),
    ("three_concurrent", "three: contested, all three", [route(A), route(B), route(C)], {}, ("contested", [A, B, C])),
    ("names_both", "a binding naming both rows of a contest settles it", [route(A), route(B), route(C, (A, B))], {},
     ("in_force", C)),
    ("names_both_by_supersedes", "a supersession of one that names the other settles it",
     [route(A), route(B), sup(C, A, (B,))], {}, ("in_force", C)),
    ("half_settled", "a supersession of one of two: the other and it contest",
     [route(A), route(B), sup(C, A)], {}, ("contested", [B, C])),
    ("later_names_earlier", "a later binding naming an earlier one without supersedes replaces it (Q2, ruled "
     "2026-11-30: by causal past, CC 3.1.11)",
     [route(A), route(B, (A,))], {}, ("in_force", B)),
    ("replaced_through_another_row", "an earlier binding in a later one's past through another row is replaced",
     [route(A), other(D, (A,)), route(B, (D,))], {}, ("in_force", B)),
    ("contest_one_withdrawn", "a contest with one withdrawn: the other is in force",
     [route(A), route(B), wd(D, B)], {}, ("in_force", A)),
    ("other_signer_route", "a binding of the key without the key's own statement is not read (Q4, ruled "
     "2026-11-30)", [route(A, signer=X, of=N)], {}, ("none",)),
    ("other_occurrence_alone", "a supersession signed alone by another occurrence of the same identity binds "
     "nothing for the key (Q4, ruled 2026-11-30: CC 3.2, a remote party cannot sign a binding onto the key)",
     [route(A), sup(B, A, signer=X, of=N)], {}, ("in_force", A)),
    ("cosigned_by_the_node", "a binding another occurrence signs and the key's own statement is on is the key's "
     "(Q4, ruled 2026-11-30: the occurrence key's own statement is the second voice)",
     [route(A), sup(B, A, signer=X, of=N, cosigners=(N,))], {}, ("in_force", B)),
    ("withdrawn_by_a_voice", "a withdrawal by the binding's signer, another occurrence, takes it out (rule 1)",
     [route(A, signer=X, of=N, cosigners=(N,)), wd(D, A, signer=X)], {}, ("none",)),
    ("other_signer_supersedes", "another key's supersession replaces nothing",
     [route(A), sup(B, A, signer=X, of=N)], {}, ("in_force", A)),
    ("other_signer_withdraws", "another key's withdrawal, not said to conclude, is not read (Q3)",
     [route(A), wd(D, A, signer=X)], {}, ("in_force", A)),
    ("eviction_withdraws", "a withdrawal by another key that concludes (an eviction landed) takes the row out",
     [route(A), wd(D, A, signer=X, concludes=True)], {}, ("none",)),
    ("route_for_another_key", "a binding the key signs for another key is not the key's route",
     [route(A, of=X)], {}, ("none",)),
    ("expired_alone", "a binding past its own end: none (Q6)", [route(A, expired=True)], {}, ("none",)),
    ("expired_rotation", "a supersession past its end still replaces its target: none (Q5, Q6)",
     [route(A), sup(B, A, expired=True)], {}, ("none",)),
    ("expired_contestant", "a binding past its end contests nothing", [route(A), route(B, expired=True)], {},
     ("in_force", A)),
    ("key_lapsed", "the node key's records lapsed: its rows lapse, none (Q7, ruled 2026-11-30)", [route(A)],
     {"key_state": "lapsed"}, ("none",)),
    ("key_revoked", "the node key revoked itself: none (Q7, ruled 2026-11-30)", [route(A)],
     {"key_state": "revoked"}, ("none",)),
    ("pinned_held", "a pinned seat: the bundle's row, whatever else is held",
     [route(A), sup(B, A), route(C)], {"pinned": A}, ("pinned", A)),
    ("pinned_withdrawn", "a pinned seat's row withdrawn by the seat: still the bundle's",
     [route(A), wd(D, A)], {"pinned": A}, ("pinned", A)),
    ("pinned_not_held", "the bundle's row not held: wait for it", [route(B)], {"pinned": A}, ("undecided", A)),
    ("pinned_foreign", "the bundle cites a row without the seat's own statement: none",
     [route(A, signer=X, of=N)], {"pinned": A}, ("none",)),
    ("pinned_key_lapsed", "a pinned seat's row is named by the bundle, so it does not lapse (Q7, ruled "
     "2026-11-30)", [route(A)], {"key_state": "lapsed", "pinned": A}, ("pinned", A)),
    ("pinned_key_revoked", "a pinned seat's key revoked itself: none, the revocation is final (Q7, ruled "
     "2026-11-30)", [route(A)], {"key_state": "revoked", "pinned": A}, ("none",)),
    ("pinned_expired", "bundle verification never reads a seeded row's age", [route(A, expired=True)],
     {"pinned": A}, ("pinned", A)),
    ("withdrawal_of_withdrawal", "a withdrawal of a withdrawal restores nothing",
     [route(A), wd(D, A), wd(C, D)], {}, ("none",)),
    ("supersede_unheld_target", "a supersession whose target is not held: in force",
     [sup(B, "Z")], {}, ("in_force", B)),
    ("other_row_inert", "another row of the key naming its binding replaces nothing",
     [route(A), other(D, (A,))], {}, ("in_force", A)),
    ("owner_binding_no_route", "an owner-binding of the key is no route", [ob(A)], {}, ("none",)),
    ("owner_binding_inert", "an owner-binding naming the key's binding replaces nothing",
     [route(A), ob(D, (A,))], {}, ("in_force", A)),
    ("withdraws_foreign_binding", "a withdrawal of a row that is no binding of the key reads nothing",
     [route(A, signer=X, of=N), wd(D, A)], {}, ("none",)),
    ("contest_settled_later", "a contest, then a supersession of one naming the other",
     [route(A), route(B), sup(C, B, (A,)), route(D, signer=X, of=N)], {}, ("in_force", C)),
    # point 9: eviction (the ruling of 2026-11-30)
    ("evicted_route", "a concluded eviction of the key's occurrence ends its binding (CC 2.6.1.7: a key binds only "
     "through an occurrence not evicted)", [route(A), ev("E", N, (A,))], {}, ("none",)),
    ("concurrent_binding_ended", "a binding concurrent with the eviction is ended too: it is of the evicted "
     "occurrence (CC 2.7.7)", [route(A), route(B, (A,)), ev("E", N, (A,))], {}, ("none",)),
    ("new_binding_after_eviction", "a device occurrence re-added: a binding with the eviction in its past is not "
     "reached by it (ruled 2026-11-30)", [route(A), ev("E", N, (A,)), route(B, ("E",))], {}, ("in_force", B)),
    ("eviction_ends_both_sides", "a contest: one in the eviction's past, one concurrent; a later binding stands",
     [route(A), route(B), ev("E", N, (A,)), route(C, ("E",))], {}, ("in_force", C)),
    ("eviction_not_concluded", "an eviction that has not concluded ends nothing",
     [route(A), ev("E", N, (A,), concludes=False)], {}, ("in_force", A)),
    ("eviction_undecided", "an eviction whose conclusion waits: undecided, naming the row it waits on",
     [route(A), ev("E", N, (A,), concludes=False, waits="L")], {}, ("undecided", "L")),
    ("own_revocation_retires", "the key's own revocation of its occurrence retires its binding with no count "
     "(CC 3.3.6.4: it retires its transport self-occurrence)",
     [route(A), ev("E", N, (A,), signer=N, concludes=False)], {}, ("none",)),
    ("eviction_of_another_key", "an eviction of another key's occurrence ends nothing here",
     [route(A), ev("E", X, (A,))], {}, ("in_force", A)),
    ("pinned_rebind", "a pinned seat replaced by a counted re-bind: the re-bind is the answer, it is no binding of "
     "the key and carries no statement by the node (ruled 2026-11-30, Q8; CC 3.1.1 transport:canonical_rebind)",
     [route(A), other(D, (A,), signer=X)], {"pinned": D, "pin_kind": "rebind"}, ("pinned", D)),
    ("pinned_rebind_not_held", "the re-bind's row not held: wait for it",
     [route(A)], {"pinned": D, "pin_kind": "rebind"}, ("undecided", D)),
    ("pinned_rebind_key_lapsed", "a re-bound seat does not lapse either",
     [route(A), other(D, (A,), signer=X)], {"key_state": "lapsed", "pinned": D, "pin_kind": "rebind"},
     ("pinned", D)),
    ("pinned_rebind_key_revoked", "a re-bound seat's key revoked itself: none",
     [route(A), other(D, (A,), signer=X)], {"key_state": "revoked", "pinned": D, "pin_kind": "rebind"},
     ("none",)),
    ("pinned_evicted", "a pinned seat's binding stands against an eviction of its key (ruled 2026-11-30: no "
     "person's self-roster eviction reaches a serve seat's node key)",
     [route(A), ev("E", N, (A,))], {"pinned": A}, ("pinned", A)),
    ("genesis_pair_never_again", "the genesis pair evicted by another key and concluded: a later binding does not "
     "count (ruled 2026-11-30; CC 3.3.6.4: not re-established by a later assertion of the pair)",
     [route(A), ev("E", N, (A,), pair=True), route(B, ("E",))], {}, ("none",)),
    ("genesis_pair_waits", "the genesis pair's eviction waiting on its conclusion: a later binding waits too",
     [route(A), ev("E", N, (A,), concludes=False, waits="L", pair=True), route(B, ("E",))], {}, ("undecided", "L")),
    ("genesis_pair_not_concluded", "a revocation of the pair with no roster-door vote does not evict (CC 3.3.6.4)",
     [route(A), ev("E", N, (A,), concludes=False, pair=True)], {}, ("in_force", A)),
    ("own_pair_revocation_not_final", "the key's own revocation of its pair retires the routes it reaches and is "
     "not final: a later binding counts (ruled 2026-11-30; CC 3.3.6.4: it evicts nothing)",
     [route(A), ev("E", N, (A,), signer=N, concludes=False, pair=True), route(B, ("E",))], {}, ("in_force", B)),
    ("genesis_pair_later_add_under_another_identity", "the genesis pair evicted, then a concluded add of the key "
     "under another identity X with the eviction in its past: the route is live (ruled 2026-11-30: the bar is of "
     "the pair; a seat X's roster gave the key is X's to end)",
     [route(A), ev("E", N, (A,), pair=True), route(B, ("E",), signer=X, of=N, cosigners=(N,), identity=X)], {},
     ("in_force", B)),
    ("genesis_pair_later_binding_own_identity", "the genesis pair evicted, then a binding under the key's own "
     "identity: it stays ended (CC 3.3.6.4: not re-established by a later assertion of the pair)",
     [route(A), ev("E", N, (A,), pair=True), route(B, ("E",), identity=N)], {}, ("none",)),
    ("genesis_pair_later_binding_identity_unstated", "the genesis pair evicted, then a supersession whose identity "
     "the caller does not state: read as the pair's, it stays ended (fail closed)",
     [route(A), ev("E", N, (A,), pair=True), sup(B, A, ("E",))], {}, ("none",)),
    ("genesis_pair_concurrent_under_another_identity", "a binding under another identity X concurrent with the "
     "genesis pair's eviction is ended (a named limit: more than the text, never less; X restores the route by a "
     "later concluded add)",
     [route(A), ev("E", N, (A,), pair=True), route(B, (A,), signer=X, of=N, cosigners=(N,), identity=X)], {},
     ("none",)),
    ("genesis_pair_restored_under_another_identity", "after the limit: X's later concluded add, the eviction and "
     "the concurrent binding in its past, is in force",
     [route(A), ev("E", N, (A,), pair=True), route(B, (A,), signer=X, of=N, cosigners=(N,), identity=X),
      route(C, ("E", B), signer=X, of=N, cosigners=(N,), identity=X)], {}, ("in_force", C)),
    ("pinned_genesis_pair_evicted", "a pinned seat's binding stands even against the genesis pair's eviction: only "
     "the key's own revocation ends it (ruled 2026-11-30)",
     [route(A), ev("E", N, (A,), pair=True)], {"pinned": A}, ("pinned", A)),
]


# ever_bound: (name, about, rows, expected)
EVER = [
    ("unbound", "no binding of the key: never bound", [], False),
    ("live_binding", "a binding at a scope that is not `self`: bound", [route(A)], True),
    ("withdrawn_binding", "a withdrawn binding still counts: the key announced", [route(A), wd(D, A)], True),
    ("superseded_binding", "a superseded binding counts", [route(A), sup(B, A)], True),
    ("withdrawn_replacement", "a binding replaced by one that was then withdrawn counts", [route(A), sup(B, A), wd(D, B)],
     True),
    ("ended_binding", "a binding past its own end counts", [route(A, expired=True)], True),
    ("evicted_binding", "a binding its occurrence's eviction ended counts", [route(A), ev("E", N, (A,))], True),
    ("self_scoped_only", "a binding at scope `self` does not count", [route(A, self_scoped=True)], False),
    ("self_scoped_withdrawn", "nor does a withdrawn one", [route(A, self_scoped=True), wd(D, A)], False),
    ("group_scoped_beside_self", "a binding at another scope beside a self-scoped one: bound",
     [route(A, self_scoped=True), route(B)], True),
    ("self_scoped_supersedes_group", "a self-scoped supersession of a group binding: the group binding counts",
     [route(A), sup(B, A, self_scoped=True)], True),
    ("group_supersedes_self_scoped", "a group binding superseding a self-scoped one: bound",
     [route(A, self_scoped=True), sup(B, A)], True),
    ("other_signer_alone", "a binding of the key without the key's own statement is no binding of it",
     [route(A, signer=X, of=N)], False),
    ("cosigned_by_the_node", "one that carries the key's own statement is", [route(A, signer=X, of=N, cosigners=(N,))],
     True),
    ("binding_of_another_key", "a binding of another key is none of this key's", [route(A, of=X)], False),
    ("withdrawal_alone", "a withdrawal naming nothing held binds nothing", [wd(D, "Z")], False),
    ("owner_binding", "an owner-binding of the key at a scope that is not `self`, no route row held: bound", [ob(A)], True),
    ("owner_binding_self_scoped", "an owner-binding at scope `self` does not count", [ob(A, self_scoped=True)], False),
    ("owner_binding_withdrawn", "a withdrawn owner-binding still counts", [ob(A), wd(D, A)], True),
    ("owner_binding_other_signer", "an owner-binding of the key without the key's own statement counts for nothing",
     [ob(A, signer=X, of=N)], False),
    ("owner_binding_cosigned_by_the_node", "one that carries the key's own statement counts",
     [ob(A, signer=X, of=N, cosigners=(N,))], True),
    ("owner_binding_owner_side", "the owner's key is not bound by the binding of its node",
     [ob(A, signer=X, of=X, cosigners=(N,))], False),
    ("owner_binding_self_beside_route_self", "a fresh identity: its route and its owner-binding both at scope `self`",
     [route(A, self_scoped=True), ob(B, self_scoped=True)], False),
    ("owner_binding_group_beside_route_self", "an owner-binding at a room's scope beside a self-scoped route: bound",
     [route(A, self_scoped=True), ob(B)], True),
]

# linked_bound: (name, about, rows, links, expected). `links`: the keys one step from each key (the seat lane's
# `linked_keys`, given here as a table); the key asked about is N. U owns N, V is an agent, W a person.
LINKED = [
    ("no_links", "a key with no link: false, whatever is bound elsewhere", [route(A, signer=U, of=U)], {}, False),
    ("owner_bound", "a key linked to a key that was bound: true", [route(A, signer=U, of=U)], {N: [U]}, True),
    ("owner_bound_then_withdrawn", "the linked key's binding withdrawn: still true",
     [route(A, signer=U, of=U), wd(D, A, signer=U)], {N: [U]}, True),
    ("owner_unbound", "a linked key never bound: false", [], {N: [U]}, False),
    ("owner_self_scoped", "a linked key bound at scope `self` only: false",
     [route(A, signer=U, of=U, self_scoped=True)], {N: [U]}, False),
    ("owner_group_scoped", "a linked key bound at a group scope: true", [route(A, signer=U, of=U)], {N: [U]}, True),
    ("chain_of_two", "a node under an agent under a person reaches the person",
     [route(A, signer=W, of=W)], {N: [V], V: [W]}, True),
    ("chain_of_two_unbound", "the same chain with no one bound: false", [], {N: [V], V: [W]}, False),
    ("chain_middle_bound", "a bound key in the middle of the chain is reached", [route(A, signer=V, of=V)],
     {N: [V], V: [W]}, True),
    ("loop", "a closure that loops visits each key once and ends: false", [], {N: [V], V: [N, W], W: [V]}, False),
    ("loop_bound", "and reaches a bound key beyond the loop", [route(A, signer=W, of=W)], {N: [V], V: [N, W], W: [V]}, True),
    ("key_itself_bound", "the key's own binding is not a link: only another key counts", [route(A)], {}, False),
    ("key_itself_linked_to_itself", "a key linked to itself is no other key", [route(A)], {N: [N]}, False),
    ("key_bound_linked_unbound", "the key bound, its linked key not: false", [route(A)], {N: [U]}, False),
    ("fresh_anonymous", "a fresh identity: its node key linked only to its user key, bound at scope `self` alone",
     [route(A, signer=U, of=U, self_scoped=True), route(B, self_scoped=True)], {N: [U], U: []}, False),
    ("announced_person_linked", "a node key whose owner's person announced: true",
     [route(A, signer=W, of=W)], {N: [U], U: [W]}, True),
    ("unreached_bound_key", "a bound key nothing reaches: false", [route(A, signer=W, of=W)], {N: [U], U: []}, False),
    ("no_statement_by_the_linked_key", "a binding of the linked key without its own statement: false",
     [route(A, signer=X, of=U)], {N: [U]}, False),
    ("sibling_node_owner_binding", "a person's second node: the first holds only its owner-binding, no route row: true",
     [ob(A, signer=W, of=W, cosigners=(U,))], {N: [U], U: [N, W], W: [U]}, True),
    ("sibling_node_owner_binding_self", "the first node's owner-binding at scope `self` alone: false",
     [ob(A, signer=W, of=W, cosigners=(U,), self_scoped=True)], {N: [U], U: [N, W], W: [U]}, False),
    ("sibling_node_owner_binding_withdrawn", "the first node's owner-binding withdrawn: still true",
     [ob(A, signer=W, of=W, cosigners=(U,)), wd(D, A, signer=U)], {N: [U], U: [N, W], W: [U]}, True),
    ("own_owner_binding_no_link", "the key's own owner-binding is not a link's: only another key counts",
     [ob(A, cosigners=(U,))], {N: [U], U: [N]}, False),
]


def orders(rows, cap=120):
    """Arrival orders of the rows: every permutation up to `cap` (the answer is a function of the set)."""
    out = []
    for p in itertools.permutations(rows):
        out.append([r["id"] for r in p])
        if len(out) >= cap:
            break
    return out


def show(a):
    return list(a)


def check_cases():
    """Every case: the reference gives the hand-written answer, in every arrival order up to the cap."""
    problems = []
    for name, about, rows, params, want in CASES:
        got = answer(rows, **params)
        if got != want:
            problems.append("%s: expected %s, reference %s" % (name, want, got))
        by = {r["id"]: r for r in rows}
        for o in orders(rows):
            if answer([by[i] for i in o], **params) != got:
                problems.append("%s: order %s differs" % (name, o))
    for name, about, rows, want in EVER:
        if ever_bound(rows) != want:
            problems.append("ever_bound %s: expected %s, reference %s" % (name, want, ever_bound(rows)))
        by = {r["id"]: r for r in rows}
        for o in orders(rows):
            if ever_bound([by[i] for i in o]) != want:
                problems.append("ever_bound %s: order %s differs" % (name, o))
    for name, about, rows, links, want in LINKED:
        got = linked_bound(rows, N, lambda k, links=links: links.get(k, ()))
        if got != want:
            problems.append("linked_bound %s: expected %s, reference %s" % (name, want, got))
    return len(CASES) + len(EVER) + len(LINKED), problems


def enc_answer(a):
    """An answer as the fixture writes it: its kind and its ids."""
    kind = a[0]
    ids = [] if kind == "none" else (list(a[1]) if kind == "contested" else [a[1]])
    return {"kind": kind, "ids": ids}


def fixture():
    """The case table as the crate's tests/route.rs replays it."""
    _, problems = check_cases()
    assert not problems, problems
    cases = []
    for name, about, rows, params, want in CASES:
        rev = [r["id"] for r in reversed(rows)]
        cases.append({"name": name, "about": about, "rows": rows, "key": N,
                      "key_state": params.get("key_state", "live"), "pinned": params.get("pinned"),
                      "pin_kind": params.get("pin_kind", "cited"),
                      "orders": [rev], "answer": enc_answer(answer(rows, **params))})
    return {"about": "the route row in force for a node key (CC 3.3.6.2, CC 5.3.4): the rule as the "
                     "Constitution's maintainer stated it on 2026-11-29, with the Constitution's rulings of "
                     "2026-11-30 on Q1 to Q8 (route_row.py). Generated from models/causal_kernel/route_row.py; "
                     "checked by check_route_row.py",
            "roles": {N: "the node key asked about", X: "another key"},
            "row": "kind route | supersedes | withdraws | evicts | other; signer; of (the key a binding binds; "
                   "on an eviction, the occurrence key it evicts); target (a supersession's or a withdrawal's); "
                   "names (every row it names, the target among them); expired (past its own valid_until at the "
                   "caller's present); concludes (a withdrawal by another key that the caller says is admitted; "
                   "an eviction the self roster concluded); voices (the signer and every cosigner: each key whose "
                   "verified statement is on the row); waits (on an eviction only: the row its conclusion waits "
                   "on, or null); pair (on an eviction only, present and true where it is of the genesis pair: its "
                   "identity_key_id equal to its occurrence_key_id); identity (on a binding only, present where "
                   "stated: the identity it is an occurrence of, its identity_key_id; absent, the caller does not "
                   "say, read as the genesis pair's); self_scoped (on a binding only, present and true where its scope is "
                   "`self`: read only by ever_bound); ever_bound and linked_bound: cases of the two readings, each "
                   "with its rows, the key asked about, and for linked_bound the keys one step from each key",
            "key_state": "live | lapsed (its records' valid_until passed) | revoked (its own revocation)",
            "answer": "kind in_force | contested | none | pinned | undecided, with its ids",
            "ever_bound": [{"name": name, "rows": rows, "key": N, "answer": want} for name, _, rows, want in EVER],
            "linked_bound": [{"name": name, "rows": rows, "key": N, "links": {k: list(v) for k, v in links.items()},
                              "answer": want} for name, _, rows, links, want in LINKED],
            "cases": cases}


def main():
    n, problems = check_cases()
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases" % ("ok" if not problems else "%d problems" % len(problems), n))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
