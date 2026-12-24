"""
contact_end.py: has a contact ended (REFUSED_PEER.md section 2; CC 2.6.8 "A contact kept from a code", CC 2.4.1.1 "Who may revoke a
key"). One answer over the rows; no instant, no arrival order.

A contact of person A with C is a live owner-binding by A addressed to C: an `offer` of scope `owner` whose payload carries `for_key`
(the wire's `for_key_id`), that both statements make (the node's and the owner's: a half binding is in force for nobody, as
check_half_binding.py has it) and whose author is A (seat.binding_authored: the author's own statement, or a key of the author's
person read in the binding's own past).

    contact(S, A, C, W=None) -> ("none",) | ("live", (binding ids)) | ("ended", (end row ids)) | ("waits", row id)

An END of binding b (the page's 2.1) is
    a withdrawal of b that withdraws.admits admits (the signer's own, the owner's by person, any of their devices), or
    the owner's `key:revocation` of the node that names b in `refs.head` (seat.owner_revoked: the owner or a key of the owner's
    person read in the revocation's own past; a revocation signed by any other key ends nothing).
The end ends b and every binding of A to C in the end's own causal past (2.2). A binding that has the end in its own past is a fresh
contact (2.3: the end is not in its past's complement, so it is not reached), and a binding concurrent with the end stands (2.4: it is
neither named nor in the past). The contact is live while any binding stands (2.5); where none stands and some end stood, it is
ended and the answer names every end row that ended a binding.

Where a fact is absent: `withdraws.admits` answers ("wait", id) where a delegation's place in the withdrawal's past is not known
(the caller's `W["delegates"]` and `W["past"]`); the answer is then ("waits", id) where that withdrawal could end a binding that
would otherwise stand, and never a quiet "live".

MUTATIONS (each must change a case of check_contact_end.py):
    withdraw_unread        a withdrawal is no end
    revocation_unread      the owner's revocation is no end
    revocation_any_signer  any signer's revocation of the node is an end (key_revocation_no_standing unread)
    withdraw_any_signer    any withdrawal that names b is an end (admits unread)
    past_unread            an end ends only the binding it names (2.2 unread)
    concurrent_ends        an end ends a binding concurrent with it
    later_ends             an end ends a binding that has the end in its own past
    half_binding_counts    a binding only one side stated is a contact
    any_author             a binding of another person addressed to C is a contact of A
    other_contact_ended    an end of a binding of A to D ends the bindings of A to C in its past too
    first_end_only         the contact is ended by the first end only (a second end changes nothing)
    void_unread, void_owner_unread, void_node_unread, void_seat_reading, void_any_signer, held_first_unread, rotation_unread   (see voided)
    wait_unread            a withdrawal that admits waits on is no end and no wait
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402
import withdraws as WD  # noqa: E402

MUT = set()


def _past_rows(S, rid):
    return [q for q in S.Cs if q["id"] in S.anc[rid]]


def _author(S, q):
    """The author of binding row q, or None (seat.binding_authored over each statement of the row)."""
    for k in q["to"]:
        if k in ST.signers(q):
            r = ST.binding_authored(S, {"offer": q["id"], "k": k})
            if r is not None:
                return r["k"]
    return None


def _both_statements(q):
    return q.get("obj") in ST.signers(q) and any(k in ST.signers(q) for k in q["to"])


def binding_rows(S, A, C):
    """The concluded owner-bindings by A addressed to C (their rows), sorted by id."""
    out = []
    for q in S.Cs:
        if not ST.is_binding(q) or q.get("for_key") != C:
            continue
        if not _both_statements(q) and "half_binding_counts" not in MUT:
            continue
        a = _author(S, q) if "any_author" not in MUT else q["to"][0]
        if a == A or "any_author" in MUT:
            out.append(q)
    return sorted(out, key=lambda q: q["id"])


def _persons_at(S, w, keys):
    """key -> person, each read in the withdrawal's OWN causal past (seat.person_in)."""
    P = _past_rows(S, w["id"])
    return {k: ST.person_in(P, k) for k in keys}


def _withdrawal_end(S, w, b, Wx):
    """('end',) | ('no',) | ('wait', id) for withdrawal w of binding row b: withdraws.admits over the readings of w's own past."""
    if "withdraw_any_signer" in MUT:
        return ("end",)
    t = WD.row(b["id"], b["signer"], subjects=tuple(dict.fromkeys(tuple(b["to"]) + (b.get("author"), b["obj"]))), owner_binding=True)
    wd = WD.row(w["id"], w["signer"])
    W = {"persons": _persons_at(S, w, set(t["subjects"]) | {w["signer"], b["signer"]})}
    for key in ("delegates", "past", "recoveries", "proxies"):
        if Wx and key in Wx:
            W[key] = Wx[key]
    got = WD.admits(wd, t, W)
    if got[0] == "admitted":
        return ("end",)
    if got[0] == "wait":
        return ("wait", got[1])
    return ("no",)


class _Sub:
    """The concluded rows with the revocations that do not name `q` set aside, so that seat.owner_revoked reads the one row q."""

    def __init__(self, S, q):
        self.Cs = [x for x in S.Cs if x["kind"] != "revoke" or x["id"] == q["id"]]
        self.anc = S.anc
        self.by = S.by
        self.C = S.C


def _revocation_end(S, q, b, A):
    """The row q is the owner's revocation of b's node naming b in its head (seat.owner_revoked, read for q alone)."""
    if q.get("key") != b["obj"] or b["id"] not in q.get("head", ()):
        return False
    if "revocation_any_signer" in MUT:
        return True
    return ST.owner_revoked(_Sub(S, q), b["obj"], {"offer": b["id"], "k": A})


def ends_of(S, A, C, Wx=None):
    """-> (ends, waits): ends is [(end id, the binding ids it ends)], waits [(the row waited on, the binding ids the end would end)]."""
    bs = binding_rows(S, A, C)
    ids = {b["id"] for b in bs}
    ends, waits = [], []
    # bindings of A to anyone, for the "other contact" mutation
    for e in sorted(S.Cs, key=lambda x: x["id"]):
        kind = e["kind"]
        if kind == "withdraw" and "withdraw_unread" not in MUT and e.get("target") in ids:
            b = S.by[e["target"]]
            st = _withdrawal_end(S, e, b, Wx)
            if st[0] == "wait" and "wait_unread" in MUT:
                continue
            tgt = e["target"]
            mode = st
        elif kind == "revoke" and "revocation_unread" not in MUT:
            hit = [b for b in bs if _revocation_end(S, e, b, A)]
            if not hit:
                continue
            tgt = hit[0]["id"]
            mode = ("end",)
        else:
            continue
        reach = _reach(S, e, tgt, bs)
        if kind == "revoke":
            reach |= {b["id"] for b in bs if _revocation_end(S, e, b, A)}
        if mode[0] == "end":
            ends.append((e["id"], reach))
        elif mode[0] == "wait":
            waits.append((mode[1], reach))
    return ends, waits


def _reach(S, e, tgt, bs):
    """The bindings the end e ends: the one it names and every binding in its causal past (2.2); with the plants, concurrent or later ones."""
    out = {tgt}
    if "past_unread" in MUT:
        return out
    for b in bs:
        if b["id"] in S.anc[e["id"]]:
            out.add(b["id"])
        elif "concurrent_ends" in MUT and S.concurrent(b["id"], e["id"]):
            out.add(b["id"])
        elif "later_ends" in MUT and e["id"] in S.anc[b["id"]]:
            out.add(b["id"])
    return out


def statement_keys(b):
    """The two statements of a binding: the node's key (the owned key, which signs) and the owner's statement key (the key of `to` that signed
    or cosigned: the owner's own key or a device of it)."""
    return [b["obj"]] + [k for k in b["to"] if k in ST.signers(b)]


def voided(S, b):
    """A binding is voided where either of its two statements' keys has revoked itself and the ONE act rule does not hold the binding up
    (seat.revoked_after_act, as seat.live_owner reads the owner's statement key since 0.9.1; CC 2.4.1.1 "An end is a cut"): under a
    revocation that states a moment, the binding stands where the revocation has it in its past and its own instant is before the moment, or
    where the reader held it first and it is dated before the moment (`held_first` on the binding: the ids of the revocations it was held before); under a revocation with no
    moment it never stands. An instant alone holds nothing up. The rule is read for BOTH statement keys, the node's and the owner's. A
    rotation of the key is a further end of it, read as key_end.counts_by reads it (the rotation must have the binding in its past), or the reader
    held the binding first (CC 2.4.1.1: a rotation states no moment, and is read as any end). Only the key's OWN revocation is an end: a revocation of the key signed by another device ends nothing.
    -> the end rows that void it, or [].
    MUTATIONS void_unread, void_owner_unread (the owner's statement key unread), void_node_unread (the node's unread), void_seat_reading (the
    seat model's key_revoked at the binding's instant: the causal past unread), void_any_signer (any row revoking the key ends it),
    held_first_unread (a binding the reader held first is read as not), rotation_unread (a rotation of the key is no end), rotation_held_unread (a binding held before a rotation falls beside it: the reading of 0.10)."""
    if "void_unread" in MUT:
        return []
    keys = statement_keys(b)
    if "void_owner_unread" in MUT:
        keys = keys[:1]
    if "void_node_unread" in MUT:
        keys = keys[1:]
    pst = lambda x, y: x in S.anc.get(y, ())
    out = set()
    for k in keys:
        if "void_seat_reading" in MUT:
            if ST.key_revoked(list(S.Cs), k, b.get("at")):
                out |= {e["id"] for e in KE.revocations(S, k)}
            continue
        if "void_any_signer" in MUT:
            out |= {e["id"] for e in S.Cs if e["kind"] == "revoke" and e.get("key") == k}
            continue
        act = dict(b, signer=k)
        if "held_first_unread" in MUT:
            act["held_first"] = ()
        for e in KE.key_ends(S, k):
            if e["kind"] == "revoke":
                if ST.revoked_after_act(e, act, pst, S.by) is False:
                    out.add(e["id"])
            elif e["kind"] == "rec" and "rotation_unread" not in MUT and not KE.stands(S, b["id"], e) \
                    and ("rotation_held_unread" in MUT or e["id"] not in b.get("held_first", ())):
                out.add(e["id"])
    return sorted(out)


def contact(S, A, C, W=None):
    bs = binding_rows(S, A, C)
    if not bs:
        return ("none",)
    ends, waits = ends_of(S, A, C, W)
    if "first_end_only" in MUT:
        ends = ends[:1]
    if "other_contact_ended" in MUT:
        for q in S.Cs:
            if q["kind"] == "withdraw" and q.get("target") in S.by and ST.is_binding(S.by[q["target"]]) \
                    and S.by[q["target"]].get("for_key") != C and q["target"] not in {b["id"] for b in bs}:
                ends.append((q["id"], {b["id"] for b in bs if b["id"] in S.anc[q["id"]]}))
    for b in bs:
        ends += [(i, {b["id"]}) for i in voided(S, b)]
    ended = set()
    for _, r in ends:
        ended |= r
    live = sorted(b["id"] for b in bs if b["id"] not in ended)
    pending = sorted(i for i, r in waits if set(live) & r)
    if pending:
        return ("waits", pending[0])
    if live:
        return ("live", tuple(live))
    return ("ended", tuple(sorted({i for i, _ in ends})))
