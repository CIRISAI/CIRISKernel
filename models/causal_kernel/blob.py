"""
blob.py: NO BYTE OF A BLOB MOVES WITHOUT A RECEIPT AT ITS SOURCE (kernel 0.6.6; CC 3.1.3.3, CC 5.3.2: "CIRIS has no
concept of a blob without a receipt"). The Rust twin is `blob::may_offer`, `blob::may_receive` and `blob::held_here`.

The receipt is a `custody:ack:v1` row with custody_state `here`, HELD, not live (the owner's ruling, 2026-12-01: the
row's 72-hour freshness is a display reading, not a gate; no clock is read). A custody row is a dict: id, digest, here
(False: `none`), holder (the signing key), scope, room, instant (the signer's), withdrawn. A `here` counts if it is
held, not withdrawn, at the content's scope and room, under one of the holding keys, and no `none` by the same holder
for the same digest at the same scope and room (not withdrawn itself) has an instant at or after it (equal: the
`none` wins). A file row is copy_row's row dict plus `digest`.

verdict = (word, row): word is "go", "wait_row" (row: the id waited on), "own_receipt_pending", or a refusal token
    bytes_in_row | no_file_row | unsolicited_blob | bytes_not_held | sender_no_receipt | too_large |
    shaped_frame_limit (the token stays; a fetch is judged by plane_bytes and meets no frame limit) | the deciding
    row's route word (withdrawn, taken_down, lapsed, unplaced, not_audience, no_consent; the plane's refusal is its
    own word, too_large, on both sides)
may_offer(files, custody, peer, holding, digest, link, bytes_held, W):
    0 a file of at most 16,384 bytes has no blob, where no row names the digest or a row naming it carries_bytes (default True; a row
      citing its blob by digest, as a file-tree manifest's, does not) -> bytes_in_row
    1 copy_row.route(file, ("peer", peer), link with wants=bytes) -> serve (Go to gate 2), park (wait_row), else the
      route's word; several rows: Go if any serves, else the least parked id, else the least-id row's word; none:
      no_file_row
    2 bytes not held locally -> bytes_not_held
    3 no held `here` of the sender's own at the content's scope -> own_receipt_pending (a wait)
may_receive(files, custody, from_holding, digest, link, W):
    0 as above; 1 route(file, "me") -> hold (park: wait_row; none: unsolicited_blob; else the route's word);
    2 no held `here` by `from` at the content's scope -> sender_no_receipt (a refusal); 3 planes.plane_bytes(declared size, shaping) refuses ->
    too_large. `size` is the file's declared whole size on both gates.

Planted breaks (MUT), each must change a case of check_blob.py:
    no_receipt_offered       the offer ignores the sender's own receipt
    receive_no_sender_receipt the receive ignores the sender's receipt
    withdrawn_receipt_counts a withdrawn receipt counts
    later_none_ignored       a later `none` does not end the `here`
    other_scope_receipt      a `here` at another scope or room counts
    node_key_in_room         a receipt under a key outside the holding set counts
    small_file_blob          a file of at most 16,384 bytes is asked as a blob
    bytes_in_row_ignores_carrier a small blob is held to be in its row whether or not a row carries bytes (size alone)
    receive_wait             sender_no_receipt is answered as a wait
    redacted_unread          a statement's `redacted_claim_keys` does not name the digest (only a file row's own digest)

A file row is any row the caller presents as naming a blob: `FileRow::names_digest` is its own digest, and a statement
(`redacted_claim_keys`, CC C18: the claim keys the statement redacted, the blob's digest among them) is the naming row too;
every gate reads through it.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import copy_row as CP  # noqa: E402
import planes as PL  # noqa: E402
import audience as AU  # noqa: E402

MUT = set()
SMALL = PL.SHAPED_FILE_MAX


def held_here(custody, digest, holders, scope, room):
    """The least id of the receipts that count, or None."""
    def at(c):
        return c["digest"] == digest and (("other_scope_receipt" in MUT) or (c["scope"] == scope and c["room"] == room))

    def ended(h):
        return "later_none_ignored" not in MUT and any(
            not n["here"] and not n["withdrawn"] and at(n) and n["holder"] == h["holder"] and
            n["instant"] >= h["instant"] for n in custody)
    ok = [c["id"] for c in custody
          if c["here"] and (not c["withdrawn"] or "withdrawn_receipt_counts" in MUT) and at(c)
          and (c["holder"] in holders or "node_key_in_room" in MUT) and not ended(c)]
    return min(ok) if ok else None


def _word(outcome):
    w = outcome.split(":")[0]
    # the plane's refusal keeps the plane's own word, as on the receiving side
    return w[len("refused_"):] if w.startswith("refused_") else w


def names_digest(f, digest):
    """Whether row f names `digest` as its blob (the Rust `FileRow::names_digest`; CC C18): a file row by its own digest,
    and a statement whose `redacted_claim_keys` holds the digest is the naming row too. MUTATION redacted_unread."""
    return f["digest"] == digest or ("redacted_unread" not in MUT and digest in f.get("redacted_claim_keys", ()))


FILE, OWN, CONSENT = "file", "own", "consent"


def kind_of(f, digest):
    """The stated kind per (row, digest), the caller's fact (`digest_kinds`: {digest: kind}; never derived from a family or a field here), one of
    FILE (the row names the blob as a file or as evidence, `evidence_refs`: a file row, a manifest, a `holon:claim` naming blobs; CC 6.1.5: a row
    serves each blob it names to its audience), OWN (the digest is of the row's own content that travels apart from it: the words of a message,
    a disclosure of a row; "served under the row they came with, by the rule of that row's family alone", CC 3.1.3 and 3.1.5) or CONSENT (own
    content that goes to a peer only under a consent naming the peer: a trace's body). None where unstated: gives nothing, takes nothing.
    MUTATION kind_unstated_is_file (an unstated row is a file row)."""
    k = f.get("digest_kinds", {}).get(digest)
    if k is None and "kind_unstated_is_file" in MUT and "digest_kinds" not in f:
        return FILE
    return k


def installer_of(f, digest):
    """The installer facts of file row f where it is an installer row (`agent_files:installer:{platform}`) and `digest` is its OWN bytes or one of
    its chunks (the second digest of its evidence_refs, or a chunk its chunk manifest lists): {"tree": the tree blob's digest (the first of its
    evidence_refs), "entry": the size the tree blob's one entry states, None until that blob is held and checked}. None otherwise. These are the
    host's facts, stated on the row: `installer` {tree, own, entry, chunks}."""
    i = f.get("installer")
    if i is None or not PL.installer_family(f["family"]) or "installer_unread" in MUT:
        return None
    return i if digest == i["own"] or digest in (i.get("chunks") or ()) else None


def installer_size(files, digest):
    """("declared",) | ("wait", tree digest) | None: for a digest some installer row names as its own bytes (or a chunk), the size the tree blob's one
    entry states is its declared size once that blob is held and checked; until then the fetch WAITS on the tree blob's digest and never goes ahead
    as undeclared (CC 3.1.2.1; an approval's own rule is unchanged: its blob not held is undeclared). MUTATIONS installer_undeclared (an unknown
    entry reads as an undeclared size), installer_entry_unread (the entry is never read as declaring)."""
    rows = sorted((f for f in files if names_digest(f, digest) and installer_of(f, digest) is not None), key=lambda f: f["id"])
    if not rows:
        return None
    if any(installer_of(f, digest).get("entry") is not None for f in rows) and "installer_entry_unread" not in MUT:
        return ("declared",)
    if "installer_undeclared" in MUT:
        return None
    return ("wait", installer_of(rows[0], digest)["tree"], rows[0]["id"])


def declared(files, digest):
    """Whether the blob's size is declared (CC 2.6.1.4): some row naming it is one of the three that declare one (file, the
    build manifest, the tree manifest; an approval uses the held tree row's size, so it is declared where that row is among the
    naming rows). No row naming it at all reads as declared (as before 0.9). Every other family that cites a blob declares none:
    the fetch is attempted, and the bound is enforced on arrival (`arrived`). MUTATION declared_any_family reads every row as
    declaring a size."""
    naming = [f for f in files if names_digest(f, digest) and not PL.custody_family(f["family"])]
    return not naming or any(PL.sized_family(f["family"]) or "declared_any_family" in MUT
                             or (installer_of(f, digest) or {}).get("entry") is not None for f in naming)


def in_row(files, digest, lk):
    """Gate 0 (the Rust `in_row`): small, and no row names the digest or a row naming it carries its bytes (CC 5.3.2, CC 3.1.3.4).
    A blob whose size no row declares is never small (such a family carries no bytes in its row)."""
    if not declared(files, digest) and "undeclared_in_row" not in MUT:
        return False
    if lk["size"] > SMALL:
        return False
    if "bytes_in_row_ignores_carrier" in MUT:
        return True
    naming = [f for f in files if names_digest(f, digest) and not PL.custody_family(f["family"])]
    return not naming or any(f.get("carries_bytes", True) for f in naming)


def _route(f, party, lk, W, **kw):
    """`copy_row.route` for a file row a blob gate reads, and the rule of CIRISConstitution#348 (rc27, CC 3.1.3.3: "Neither is a file row that is not in its room's
    content"; derived, the steward may overturn it): a row that is not in its room's content (`W["not_in_content"]`, the ids, or `W["content_waits"]`, an id to the row its answer waits on; the host states it as
    `content.in_content` reads it: the signer has no seat at the head the row names, CC 3.1.3.2) is no row the bytes are held under, so a row the route would hold,
    serve or offer WAITS on itself ("park:" and its id: the node asks again when a row that seats the signer arrives, as for a row that waits on a bundle). A row the
    route discards or parks on another row keeps that word: a withdrawn row is gone whether or not it is in the content. The route of the ROW itself (`copy_row`)
    is not changed: "The row itself still goes to whoever may receive it". MUTATION content_unread: the row is read as in its room's content."""
    out = CP.route(f, party, lk, W, **kw)
    if "content_unread" not in MUT and out[0].split(":")[0] in ("hold", "hold_evictable", "serve", "offer"):
        waits = W.get("content_waits", {})          # the content answer waits on a row: that row
        if f["id"] in waits:
            return ("park:" + waits[f["id"]],) + tuple(out[1:])
        if f["id"] in W.get("not_in_content", ()):
            return ("park:" + f["id"],) + tuple(out[1:])
    return out


def _ruled(files, digest, party, lk, W, wanted, serves=None):
    # a custody row's digest is another row's blob, never a route to bytes: it is no naming row of the gate (CC 2.6.1.4)
    # `serves` (the quarantine's, 0.11.0): a row it says does not serve is still HELD and read by every other gate, but is no route to the bytes
    rows = sorted((f for f in files if names_digest(f, digest)
                   and ("custody_serves" in MUT or not PL.custody_family(f["family"]))
                   and (serves is None or serves(f["id"]))), key=lambda f: f["id"])
    if not rows:
        return ("none",)
    decl = declared(files, digest)
    answers = [(f, _route(f, party, lk, W, named=True, declared=decl)[0]) for f in rows]
    for f, o in answers:
        if wanted(o):
            return ("on", f)
    parked = sorted(o.split(":", 1)[1] for _, o in answers if o.startswith("park:"))
    if parked:
        return ("wait", parked[0])
    return ("no", _word(answers[0][1]))


PRE_RECORD = ("pre",)


def recorded(entries):
    """The caller's fact (RECORDED form): the rows the bytes were received under, one entry per (digest, row) at each byte-landing
    door since the record started."""
    return ("recorded", list(entries))


def custody_for(b, held_under, files, digest, W):
    """WHEN A NODE MAY SAY IT HOLDS A BLOB FOR ROW B (CC 3.1.3.3). A node may sign a `here` for B, and so offer
    B's blob, only where it holds the bytes under SOME row whose audience contains B's audience, or under rows whose author is B's
    signer. -> ("allowed",) | ("not_for_audience",) | ("wait", row).
    `held_under` (a caller's fact, per digest, one of two forms): ("recorded", entries): the rows the bytes were received under;
    some entry whose audience contains B's, or authored by B's signer, allows it; an entry that is withdrawn, taken down or lapsed
    is no entry, and an entry whose own placement is refused, undecided or waits is skipped. PRE_RECORD: the blob was held before the
    record started: EVERY held row naming the digest (`files`, those not gone) has an audience that contains B's, or EVERY one is
    authored by B's signer (the blob counts as received under the narrowest); a row whose placement waits on a row not held makes the
    answer that wait; one whose placement is refused or undecided does not qualify. B's own row may be an entry. What B's signer
    itself holds is the producer's duty: no door check. MUTATIONS custody_any_pre (pre-record: some row, not every), custody_every_rec
    (recorded: every entry, not some), custody_unread (always allowed), custody_gone_counts (a withdrawn entry counts),
    custody_unplaced_counts (an unplaced entry qualifies), custody_wait_unread, plus contains_* of audience.py and authored_*.
    THE KIND OF THE ROW (CC 3.1.3, CC 3.1.5, CC 6.1.5; `kind_of`, each row's stated fact per digest). -> also ("needs_consent",).
      B FILE: as above, but only FILE entries count (an OWN, CONSENT or unstated entry is no entry, by audience or by author:
      custody_nonfile_entry_counts); in the recorded form the FILE entries still count on their own. PRE_RECORD: every live held row naming the digest
      must be a FILE row that qualifies, so one of another kind (or unstated) means no custody (custody_pre_nonfile_ignored: it is left out).
      B OWN: custody for that SAME row only, under its own audience (it must be placed): recorded, B itself is among the entries
      (custody_own_any_entry: any FILE entry with the audience serves it); pre-record, every live held row naming the digest is B itself
      (custody_own_pre_others: the other rows are left out).
      B CONSENT: ("needs_consent",), whatever the audience and the entries: the store asks the consent (consent.may_send), not the audience
      (custody_consent_allowed: read as OWN; custody_consent_unread: read as not_for_audience).
      B unstated: not_for_audience (custody_unstated_b_allowed: read as a file).
    `files` must hold EVERY held row naming the digest, trace, message and disclosure rows included, each stating `digest_kinds`."""
    if "custody_unread" in MUT:
        return ("allowed",)
    kb = kind_of(b, digest)
    if kb is None:
        if "custody_unstated_b_allowed" not in MUT:
            return ("not_for_audience",)
        kb = FILE
    if kb == CONSENT:
        if "custody_consent_allowed" in MUT:
            kb = OWN
        elif "custody_consent_unread" in MUT:
            return ("not_for_audience",)
        else:
            return ("needs_consent",)
    pb = CP.audience_of(b, W)
    if pb[0] != "placed":
        return ("not_for_audience",)
    person = CP._persons(W)
    if kb == OWN:
        if held_under[0] == "recorded":
            if "custody_own_any_entry" in MUT:
                return ("allowed",) if any(kind_of(e, digest) == FILE and CP.audience_of(e, W)[0] == "placed"
                                            and AU.contains(CP.audience_of(e, W)[1], pb[1], person) for e in held_under[1]) \
                    or any(e["id"] == b["id"] for e in held_under[1]) else ("not_for_audience",)
            return ("allowed",) if any(e["id"] == b["id"] for e in held_under[1]) else ("not_for_audience",)
        rows = [f for f in files if names_digest(f, digest) and not PL.custody_family(f["family"]) and CP.audience_of(f, W)[0] != "gone"]
        if "custody_own_pre_others" in MUT:
            rows = [f for f in rows if f["id"] == b["id"]]
        return ("allowed",) if rows and all(f["id"] == b["id"] for f in rows) else ("not_for_audience",)

    def ok(e):
        st = CP.audience_of(e, W)
        if kind_of(e, digest) != FILE and "custody_nonfile_entry_counts" not in MUT:
            return (st if st[0] == "gone" else ("nonfile",)), False
        if st[0] == "gone" and "custody_gone_counts" in MUT:
            st = ("placed", EVERYONE_ALL)
        if st[0] == "unplaced" and "custody_unplaced_counts" in MUT:
            st = ("placed", EVERYONE_ALL)
        return st, (st[0] == "placed" and (AU.contains(st[1], pb[1], person) or _author(e, b, person)))
    if held_under[0] == "recorded":
        qs = [ok(e) for e in held_under[1]]
        some = [q for st, q in qs if st[0] == "placed"]
        if "custody_every_rec" in MUT:
            return ("allowed",) if some and all(some) else ("not_for_audience",)
        return ("allowed",) if any(some) else ("not_for_audience",)
    rows = sorted((f for f in files if names_digest(f, digest) and not PL.custody_family(f["family"])), key=lambda f: f["id"])
    sts = [(f,) + ok(f) for f in rows]
    live = [(f, st, q) for f, st, q in sts if st[0] != "gone"]
    if any(st[0] == "nonfile" for f, st, q in live) and "custody_pre_nonfile_ignored" not in MUT:
        return ("not_for_audience",)         # a held row carries the digest otherwise than as a file: the blob counts as received under it
    live = [(f, st, q) for f, st, q in live if st[0] != "nonfile"]
    waits = sorted(st[1] for f, st, q in live if st[0] == "wait")
    if waits and "custody_wait_unread" not in MUT:
        return ("wait", waits[0])
    contains_all = all(AU.contains(st[1], pb[1], person) if st[0] == "placed" else False for f, st, q in live)
    authored_all = all(st[0] == "placed" and _author(f, b, person) for f, st, q in live)
    if "custody_any_pre" in MUT:
        return ("allowed",) if any(q for f, st, q in live) else ("not_for_audience",)
    return ("allowed",) if live and (contains_all or authored_all) else ("not_for_audience",)


def _author(e, b, person):
    if "authored_unread" in MUT:
        return False
    if "authored_any_signer" in MUT or e["signer"] == b["signer"]:
        return True
    return person.same(e["signer"], b["signer"])


EVERYONE_ALL = AU.EVERYONE


def kept_by_other_row(a_id, files, digest, held_under, W):
    """Whether the blob is KEPT by another row when row A is withdrawn (rule 3): some other row B that names the digest and is not gone
    (withdrawn, taken down or lapsed). KEEPING AND OFFERING ARE TWO QUESTIONS: a row's own bytes are never destroyed on another's word.
      B OWN or CONSENT (placed, or its placement waits: nothing is destroyed on a guess; one refused or undecided keeps nothing) keeps its
      own bytes: recorded, where B is among the entries that have lost A; pre-record, always, whatever other rows name the digest.
      B unstated: keeps (we do not know that it may go), pre-record, and recorded where it is among the entries.
      B FILE: recorded: its custody (`custody_for`) over the entries that have lost A (a custody that waits keeps, though only the pre-record form can wait, and there a placed row keeps already); a row that has not
      concluded keeps nothing. PRE-RECORD: it keeps whenever it is placed, whatever other rows name the digest: before the record we cannot tell
      what the bytes came under, and destroying cannot be undone; OFFERING stays closed by `custody_for`. THE COST: pre-record only, a member
      who names my file's digest in a file row of their own can keep the bytes on nodes after I withdraw my row (as with one such row before);
      with a record it cannot happen unless the bytes also came under theirs.
    Where A is not a FILE row (OWN, CONSENT or unstated) pre-record, A is still among the rows naming the digest that custody reads: the bytes
    were held under it as no file, so another's file row cannot keep them by being left alone (the withdrawal of a trace row lets its bytes
    go, though a stranger's file row names the digest). -> ANSWER WITH ITS REASON, so a store can count what it did not erase: ("goes",) | ("kept", id of the keeper, the least id of those that keep it by a stated
    kind or by custody) | ("kept_unstated", id of the least row that keeps it only because it did not state its kind). A stated keeper wins over an
    unstated one (MUTATIONS kept_unstated_wins, kept_reason_greatest). MUTATIONS kept_unread (any other row keeps it), kept_keeps_a (A stays among the
    entries), kept_wait_keeps, kept_own_needs_custody (an OWN or CONSENT row keeps by `custody_for`, as a file row does), kept_own_unplaced_keeps,
    kept_own_wait_drops, kept_own_rec_any (recorded: an OWN or CONSENT row keeps without being among the entries), kept_unstated_drops,
    kept_a_nonfile_left_out (A, not a file, is left out of the pre-record rows), kept_pre_file_custody (pre-record, a file row keeps by its custody, not by being placed),
    kept_pre_file_unplaced_keeps (pre-record, a file row that is placed nowhere keeps)."""
    rest = files if "kept_keeps_a" in MUT else [f for f in files if f["id"] != a_id]
    hu = held_under if held_under[0] != "recorded" or "kept_keeps_a" in MUT else \
        ("recorded", [e for e in held_under[1] if e["id"] != a_id])
    a = next((f for f in files if f["id"] == a_id), None)
    a_nonfile = a is not None and held_under[0] != "recorded" and kind_of(a, digest) != FILE and "kept_a_nonfile_left_out" not in MUT
    entry_ids = {e["id"] for e in hu[1]} if hu[0] == "recorded" else None
    stated, unstated = [], []
    for b in sorted(rest, key=lambda f: f["id"]):
        if not names_digest(b, digest) or PL.custody_family(b["family"]):
            continue
        st = CP.audience_of(b, W)
        if st[0] == "gone":
            continue
        kb = kind_of(b, digest)
        among = entry_ids is None or b["id"] in entry_ids or "kept_own_rec_any" in MUT
        if kb in (OWN, CONSENT) and "kept_own_needs_custody" not in MUT:
            if st[0] == "wait" and "kept_own_wait_drops" in MUT:
                continue
            if (st[0] in ("placed", "wait") or "kept_own_unplaced_keeps" in MUT) and among:
                stated.append(b["id"])
            continue
        if kb is None and "kept_unstated_drops" not in MUT and "kept_unread" not in MUT:
            if among:
                unstated.append(b["id"])
            continue
        if "kept_wait_keeps" in MUT and st[0] == "wait":
            stated.append(b["id"])
            continue                                         # PLANT: a row that has not concluded keeps the blob
        if a_nonfile and "kept_unread" not in MUT:
            continue                                         # the bytes were also held under A as no file: no file row's custody keeps them
        if entry_ids is None and kb == FILE and (st[0] == "placed" or "kept_pre_file_unplaced_keeps" in MUT) and "kept_pre_file_custody" not in MUT:
            stated.append(b["id"])
            continue
        c = custody_for(b, hu, rest, digest, W)[0]
        if "kept_unread" in MUT or c == "allowed" or c == "wait":
            stated.append(b["id"])                           # a custody that waits on another row's placement keeps: nothing is destroyed on a guess
    if "kept_unstated_wins" in MUT and unstated:
        return ("kept_unstated", unstated[0])
    if stated:
        return ("kept", stated[0] if "kept_reason_greatest" not in MUT else stated[-1])
    if unstated:
        return ("kept_unstated", unstated[0])
    return ("goes",)


def may_offer(files, custody, peer, holding, digest, lk, bytes_held, W, held_under=PRE_RECORD, serves=None):
    """The offer gates (CC 3.1.3.3): 0 the bytes are in the row; 1 the route (a row that serves, the route's word wins where none
    does); 2 the bytes are held; 2b custody (CC 3.1.3.3): the node may hold the bytes for a row that serves
    (`custody_for`), else `custody_not_for_audience` (a wait), or the wait of a row not held; 3 the node's own receipt for that row.
    MUTATIONS custody_before_bytes (2b before 2), receipt_before_custody (3 before 2b), custody_over_route (custody read where no
    row serves)."""
    if in_row(files, digest, lk) and "small_file_blob" not in MUT:
        return ("bytes_in_row", None)
    lk = dict(lk, wants="bytes")
    r = _ruled(files, digest, ("peer", peer), lk, W, lambda o: o == "serve", serves)
    if r[0] == "none":
        return ("no_file_row", None)
    if r[0] == "wait":
        return ("wait_row", r[1])
    if r[0] == "no" and "custody_over_route" not in MUT:
        return (r[1], None)
    w = installer_size(files, digest)
    if w and w[0] == "wait":
        return ("wait_tree_blob", w[2])
    serving = sorted((g for g in files if names_digest(g, digest) and not PL.custody_family(g["family"])
                      and (serves is None or serves(g["id"]))
                      and _route(g, ("peer", peer), lk, W, named=True, declared=declared(files, digest))[0] == "serve"),
                     key=lambda g: g["id"])

    def receipt(g):
        if "no_receipt_offered" not in MUT and held_here(custody, digest, holding, g["scope"], g["room"]) is None:
            return ("own_receipt_pending", None)
        return None
    g = None
    if "custody_before_bytes" in MUT:
        g, bad = _custody_pick(serving, held_under, files, digest, W)
        if bad:
            return bad
    if not bytes_held:
        return ("bytes_not_held", None)
    if "receipt_before_custody" in MUT and serving:
        w = receipt(serving[0])
        if w:
            return w
    if g is None:
        g, bad = _custody_pick(serving, held_under, files, digest, W)
        if bad:
            return bad
    w = receipt(g)
    return w if w else ("go", None)


def _custody_pick(serving, held_under, files, digest, W):
    """The serving row with custody, else the wait of one, else the consent word where every serving row is a CONSENT row (the store asks the
    consent, not the audience), else custody_not_for_audience."""
    cs = [(g, custody_for(g, held_under, files, digest, W)) for g in serving]
    allowed = [g for g, c in cs if c[0] == "allowed"]
    if allowed:
        return allowed[0], None
    waits = sorted(c[1] for g, c in cs if c[0] == "wait")
    if waits:
        return None, ("wait_row", waits[0])
    if cs and all(c[0] == "needs_consent" for g, c in cs):
        return None, ("needs_consent", None)
    return None, ("custody_not_for_audience", None)


def live_holders(custody, digest, scope, room, party, lk, W):
    """THE HOLDERS TO ASK for a blob's bytes (CC 3.1.3.3, the freshness paragraph; CC 5.3.2.1): the holders in force for `digest` at
    `scope` and `room` (the conditions of `held_here`: a `here` held, not withdrawn, with no `none` of the same holder at the same or a
    later instant), less the reports that have LAPSED (`lapsed`: more than 72 hours after the report's own instant), which read as
    unknown, never as `none`, and only those whose `here` the ASKING `party` may read: each custody row is placed as the gates place a
    row and asked for the party. ADVICE for choosing whom to ask: it never decides whether bytes may be offered or kept (the gates read no
    clock: "Neither gate below reads a clock"). MUTATIONS live_lapsed_counts (a lapsed `here` is listed), live_lapsed_ends (a lapsed
    `none` ends a `here`), live_audience_unread (every holder is listed), live_withdrawn_listed."""
    def at(c):
        return c["digest"] == digest and c["scope"] == scope and c["room"] == room
    rows = [c for c in custody if "live_lapsed_counts" in MUT or not c.get("lapsed")]
    out = []
    for h in sorted({c["holder"] for c in rows}):
        mine = [c for c in rows if c["holder"] == h and at(c)]
        noned = [n for n in (custody if "live_lapsed_ends" in MUT else mine) if not n["here"] and not n["withdrawn"] and at(n)
                 and n["holder"] == h]
        live = [c for c in mine if c["here"] and (not c["withdrawn"] or "live_withdrawn_listed" in MUT)
                and not any(n["instant"] >= c["instant"] for n in noned)]
        readable = [c for c in live if "live_audience_unread" in MUT
                    or CP.route(c, party, lk, W)[0].split(":")[0] in ("hold", "hold_evictable", "offer")]
        if readable:
            out.append(h)
    return out


def may_receive(files, custody, from_holding, digest, lk, W):
    if in_row(files, digest, lk) and "small_file_blob" not in MUT:
        return ("bytes_in_row", None)
    r = _ruled(files, digest, "me", lk, W, lambda o: o.startswith("hold"))
    if r[0] == "none":
        return ("unsolicited_blob", None)
    if r[0] == "wait":
        return ("wait_row", r[1])
    if r[0] == "no":
        return (r[1], None)
    f = r[1]
    w = installer_size(files, digest)
    if w and w[0] == "wait":
        return ("wait_tree_blob", w[2])
    if "receive_no_sender_receipt" not in MUT and held_here(custody, digest, from_holding, f["scope"], f["room"]) is None:
        return ("own_receipt_pending" if "receive_wait" in MUT else "sender_no_receipt", None)
    # the receive is a FETCH of bytes: the declared size, planes.plane_bytes (no frame limit applies to it)
    # an undeclared size is attempted on the row plane and its bound enforced on arrival (arrived)
    p = PL.plane_bytes(lk["size"], lk["shaping"]) if declared(files, digest) else PL.plane_bytes_undeclared(lk["shaping"])
    if p == "too_large":
        return ("too_large", None)
    return ("go", None)


def arrived_for(files, custody, from_holding, digest, lk, W, length, digest_ok, ceiling=None):
    """THE BYTES ARRIVED, the kernel's receive answer asked again at arrival: where `may_receive` is not `go` (the row is by now
    withdrawn, taken down, lapsed, or no longer for this node) the bytes are not kept: ("failed", "no_longer_admitted"); else `arrived`.
    MUTATION arrival_row_unread: the row is not asked again."""
    if "arrival_row_unread" not in MUT and may_receive(files, custody, from_holding, digest, lk, W)[0] != "go":
        return ("failed", "no_longer_admitted")
    return arrived(lk["shaping"], length, digest_ok, ceiling)


MIN_CEILING = 1048576                  # CC 2.6.1.6: the ceiling is local and MUST NOT be below 1 MiB


def installer_bytes(entry, length=None, sha_ok=True, chunk_sizes=None, total_size=None, joined_len=None):
    """THE INSTALLER'S BYTES ARRIVED (CC 3.1.2.1): the length and SHA-256 the tree blob's entry states, checked before the bytes are served or run.
    -> ("ok",) | ("mismatch",) | ("wait_tree_blob",). Bytes that disagree are no installer, `build_manifest_descriptor_mismatch` about the BYTES: the
    row stands. Whole: `length` and `sha_ok`. Chunked (`chunk_sizes`: the sizes the chunk manifest states for its chunks): their sum must not exceed
    the entry's size, the manifest's `total_size` and the joined length must be the entry's size, and the joined SHA-256 the entry's. `entry` None:
    the tree blob is not held, nothing can be told. MUTATIONS installer_total_unread, installer_joined_unread, installer_sum_unread,
    installer_sha_unread, installer_length_unread."""
    if entry is None:
        return ("wait_tree_blob",)
    if chunk_sizes is None:
        if length != entry and "installer_length_unread" not in MUT:
            return ("mismatch",)
    else:
        if sum(chunk_sizes) > entry and "installer_sum_unread" not in MUT:
            return ("mismatch",)
        if total_size != entry and "installer_total_unread" not in MUT:
            return ("mismatch",)
        if joined_len != entry and "installer_joined_unread" not in MUT:
            return ("mismatch",)
    if not sha_ok and "installer_sha_unread" not in MUT:
        return ("mismatch",)
    return ("ok",)


def arrived(shaping, length, digest_ok, ceiling=None):
    """THE BYTES ARRIVED (CC 2.6.1.4, CC 5.3.2.11, CC 2.6.1.6, CC 5.4.3): their length, and whether their digest matched. A fetch that
    goes over its bound or whose digest does not match is a FAILED FETCH, never a refusal of the row: the row stays held and
    unrefused. -> ("ok",) | ("failed", "too_large") | ("failed", "over_ceiling") | ("failed", "digest_mismatch").
    `ceiling`: None for a blob whose size a row declares (its size was checked before the pull); else the receiver's LOCAL finite
    ceiling on the octets it buffers (CC 5.3.2.11: "A blob cited only by a bare evidence_refs[] string has no declared size, and a
    consumer fetching it enforces the cap of CC 2.6.1.6 instead"; CC 2.6.1.6: the ceiling is local, MUST NOT be below 1 MiB, SHOULD be
    published). A ceiling below 1 MiB is read as 1 MiB (the text's floor; a caller error that cannot loosen the text). On a
    shaped-only link a blob of more than 16 KiB cannot cross, for a declared size and an undeclared one alike, and that bound comes
    first; an unshaped link's bound is the ceiling (none for a declared size). The bound is read before the digest (a transfer over it
    is cut off). The served word of too_large is the existing "This file is too large to access over shaped links"; a retry on an
    unshaped link is allowed; a consumer MUST NOT invent a size field. MUTATIONS arrived_bound_unread, arrived_digest_unread,
    arrived_bound_unshaped, arrived_digest_first, arrived_ceiling_unread, arrived_ceiling_unclamped, arrived_ceiling_on_declared."""
    over = length > SMALL and (shaping == "shaped_only" or "arrived_bound_unshaped" in MUT)
    if "arrived_digest_first" in MUT and not digest_ok:
        return ("failed", "digest_mismatch")
    if over and "arrived_bound_unread" not in MUT:
        return ("failed", "too_large")
    if ceiling is None and "arrived_ceiling_on_declared" in MUT:
        ceiling = MIN_CEILING
    if ceiling is not None and "arrived_ceiling_unread" not in MUT:
        c = ceiling if "arrived_ceiling_unclamped" in MUT else max(ceiling, MIN_CEILING)
        if length > c:
            return ("failed", "over_ceiling")
    if not digest_ok and "arrived_digest_unread" not in MUT:
        return ("failed", "digest_mismatch")
    return ("ok",)


def file_row(id, digest, **kw):
    r = CP.row(id, "file:1", **kw)
    r["digest"] = digest
    r["digest_kinds"] = {digest: FILE}       # a file row states that it names its digest as a file
    return r


def cust(id, digest="d1", here=True, holder="me", scope="federation", room=None, instant=10, withdrawn=False, lapsed=False):
    """A `custody:ack` report, as the gates read it and as a row (`family`, `signer`, `names`, `named`) placed at the content's scope.
    `lapsed`: the caller's instant is more than 72 hours after the report's own instant (CC 3.1.3.3, freshness)."""
    return {"id": id, "digest": digest, "here": here, "holder": holder, "scope": scope, "room": room,
            "instant": instant, "withdrawn": withdrawn, "lapsed": lapsed, "family": "custody:ack", "signer": holder,
            "names": () if room is None else (room,), "named": ()}


# ---------------------------------------------------------------------------------------------------------------------------------
# FILE BYTES (FILE_BYTES.md; CC 3.1.3.3, CC 3.1.3.4, CC 6.1.5.3): what a file row carries, the receipt a node signs, the pulls it owes.
# Planted breaks (MUT), each must change a case of check_file_bytes.py:
#   rule_small_exclusive     a file of exactly 16,384 bytes is large (the bound is exclusive)
#   rule_large_may_carry     a larger file may carry bytes
#   rule_small_may_omit      a small file may omit them
#   rule_length_unread       the length of `bytes` is not compared with `size`
#   rule_digest_unread       the digest match is not read
#   receipt_verify_unread    `here` is due before the bytes verify
#   receipt_custody_unread   `here` is due whatever custody says
#   receipt_none_unread      a cut or missing copy signs no `none` (it waits)
#   receipt_gone_here        a row withdrawn, taken down or lapsed is signed `here`
#   receipt_gone_no_none     a row withdrawn, taken down or lapsed signs no `none`
#   receipt_park_unread      a row that waits on a row not held is read as held
#   receipt_room_key_unread  a private room's receipt is signed under the node key
#   receipt_clear_room_key   a clear scope's receipt is signed under a room key
#   pull_in_row_unread       a small file is owed
#   pull_route_unread        a row withdrawn, taken down, lapsed or not for the node is owed
#   pull_park_is_no          a row not held is a final no
#   pull_allow_unread        the allow list is not read
#   pull_whole_unread        bytes held whole are owed again
#   pull_none_unread         the node's own drop is not read
#   pull_budget_unread       the budget is not read
#   pull_budget_is_no        a row over the budget is a final no
#   none_no_prior_here       a `none` with no `here` before it drops the pull
#   none_later_here_ignored  a `here` after the `none` does not lift the drop
#   none_withdrawn_counts    a withdrawn `none` drops
#   none_other_holder        a `none` under a key the node does not hold under drops
#   none_other_scope         a `none` at another scope or room drops
#   none_equal_here_wins     on an equal instant the `here` wins over the `none`
# ---------------------------------------------------------------------------------------------------------------------------------
SMALL_FILE_MAX = 16384   # CC 3.1.3.4: a file of at most this size carries its bytes in its row


def is_small(size):
    """A file of at most 16,384 bytes (CC 3.1.3.4). The one function every gate reads. MUTATION rule_small_exclusive."""
    return size < SMALL_FILE_MAX if "rule_small_exclusive" in MUT else size <= SMALL_FILE_MAX


REFUSED_PAYLOAD = "edition2_payload_invalid"


def carries_bytes_rule(size, bytes_):
    """DOES A FILE ROW CARRY ITS BYTES RIGHTLY (CC 3.1.3.4). `bytes_`: None (the row has no `bytes` member) or {"len": the member's length,
    "matches": its SHA-256 equals the digest (the host's fact)}. -> ("ok",) | ("refused", "edition2_payload_invalid")."""
    small = is_small(size)
    if bytes_ is None:
        return ("refused", REFUSED_PAYLOAD) if small and "rule_small_may_omit" not in MUT else ("ok",)
    if not small and "rule_large_may_carry" not in MUT:
        return ("refused", REFUSED_PAYLOAD)
    if bytes_["len"] != size and "rule_length_unread" not in MUT:
        return ("refused", REFUSED_PAYLOAD)
    if not bytes_["matches"] and "rule_digest_unread" not in MUT:
        return ("refused", REFUSED_PAYLOAD)
    return ("ok",)


def held_none(custody, digest, holders, scope, room):
    """The least id of the node's own `none` that DROPS the bytes, or None (CC 3.1.3.3: "It signs `none` when it cuts the bytes"): a `none` not
    withdrawn, under one of the holding keys, for the digest at the scope and room, that ends an earlier `here` of the same holder (the `here`
    at an instant not after it; equal: the `none` wins, as in `held_here`) and is not lifted by a `here` of the same holder at a later
    instant. A `none` with no `here` before it is "node responsive, no copy" and drops nothing (as built; the text does not say)."""
    def at(c):
        return c["digest"] == digest and (("none_other_scope" in MUT) or (c["scope"] == scope and c["room"] == room))
    mine = [c for c in custody if at(c) and (c["holder"] in holders or "none_other_holder" in MUT)
            and (not c["withdrawn"] or (not c["here"] and "none_withdrawn_counts" in MUT))]
    ok = []
    for n in mine:
        if n["here"]:
            continue
        hs = [c for c in mine if c["here"] and c["holder"] == n["holder"]]
        before = any(h["instant"] < n["instant"] or (h["instant"] == n["instant"] and "none_equal_here_wins" not in MUT) for h in hs)
        later = any(h["instant"] > n["instant"] for h in hs) and "none_later_here_ignored" not in MUT
        if (before or "none_no_prior_here" in MUT) and not later:
            ok.append(n["id"])
    return min(ok) if ok else None


NO_COPY, UNVERIFIED, VERIFIED, CUT = "no_copy", "unverified", "verified", "cut"
GONE_WORDS = ("withdrawn", "taken_down", "lapsed")


def _standing(b, W):
    """The route of row b for this node, as the receive gate asks it (`copy_row.route`, party me): ("park", row) | ("hold",) | ("no", word)."""
    o = _route(b, "me", CP.link(), W, named=True, declared=True)[0]
    if o.startswith("park:") and "receipt_park_unread" not in MUT:
        return ("park", o.split(":", 1)[1])
    if o.startswith("hold") or o.startswith("park:"):
        return ("hold",)
    return ("no", _word(o))


def receipt_due(b, files, held_under, copy, seating, digest, W):
    """WHICH RECEIPT THIS NODE SIGNS FOR A HELD FILE ROW B (CC 3.1.3.3). `copy`: NO_COPY, UNVERIFIED (bytes held, the digest not yet checked),
    VERIFIED or CUT (the host's facts). `seating`: None (a clear scope) or "private" (a private room: `public_rooms.seating_of`).
    -> ("sign", "here" | "none", ("node_key",) | ("room_key", room)) | ("wait", word[, row]) | ("nothing", word).
    1 b waits on a row not held: ("wait", "wait_row", row). 2 b is no row for this node: `none` is still due for a row withdrawn, taken
    down or lapsed where the bytes are cut or there is no copy; else ("nothing", the route's word). 3 cut or no copy: `none`. 4 unverified: ("wait",
    "bytes_unverified"). 5 verified: `custody_for`: allowed -> `here`; a wait on a row -> ("wait", "wait_row", row); `custody_not_for_audience`; `needs_consent`.
    The key: the room's in a private room (b has a room), else the node's."""
    st = _standing(b, W)
    if st[0] == "park":
        return ("wait", "wait_row", st[1])
    key = ("room_key", b["room"]) if (seating == "private" and b.get("room") is not None and "receipt_room_key_unread" not in MUT) \
        else (("room_key", b["room"]) if "receipt_clear_room_key" in MUT and b.get("room") is not None else ("node_key",))
    dropped = copy in (CUT, NO_COPY)
    if st[0] == "no":
        if st[1] in GONE_WORDS and dropped and "receipt_gone_no_none" not in MUT:
            return ("sign", "none", key)
        if st[1] in GONE_WORDS and "receipt_gone_here" in MUT and copy == VERIFIED:
            return ("sign", "here", key)
        return ("nothing", st[1])
    if dropped:
        return ("wait", "bytes_unverified") if "receipt_none_unread" in MUT else ("sign", "none", key)
    if copy == UNVERIFIED and "receipt_verify_unread" not in MUT:
        return ("wait", "bytes_unverified")
    if "receipt_custody_unread" in MUT:
        return ("sign", "here", key)
    c = custody_for(b, held_under, files, digest, W)
    if c[0] == "allowed":
        return ("sign", "here", key)
    if c[0] == "wait":
        return ("wait", "wait_row", c[1])
    return ("wait", "custody_not_for_audience" if c[0] == "not_for_audience" else "needs_consent")


def pull_owed(b, custody, holders, facts, digest, W):
    """WHETHER THIS NODE STILL OWES A PULL FOR HELD FILE ROW B (CC 3.1.3.3, CC 6.1.5.3). `facts`: {"size": the row's size, "whole": the bytes
    are held whole and verified, "allowed": the cohort is on the node's allow list, "budget": the row is within the node's budget} (the host's).
    -> ("owed",) | ("wait", "wait_row", row) | ("wait", "over_budget") | ("not_owed", word), word one of bytes_in_row, withdrawn, taken_down, lapsed,
    not_audience, unplaced, not_in_allow_list, bytes_whole, dropped_by_none. In order: a small file is in its row; the row stands (route, party me);
    the allow list; the bytes are not whole; the node has not dropped them by its own `none`; the budget."""
    if is_small(facts["size"]) and b.get("carries_bytes", True) and "pull_in_row_unread" not in MUT:
        return ("not_owed", "bytes_in_row")
    st = _standing(b, W)
    if st[0] == "park":
        return ("not_owed", "wait_row") if "pull_park_is_no" in MUT else ("wait", "wait_row", st[1])
    if st[0] == "no" and "pull_route_unread" not in MUT:
        return ("not_owed", st[1])
    if not facts["allowed"] and "pull_allow_unread" not in MUT:
        return ("not_owed", "not_in_allow_list")
    if facts["whole"] and "pull_whole_unread" not in MUT:
        return ("not_owed", "bytes_whole")
    if "pull_none_unread" not in MUT and held_none(custody, digest, holders, b["scope"], b["room"]) is not None:
        return ("not_owed", "dropped_by_none")
    if not facts["budget"] and "pull_budget_unread" not in MUT:
        return ("not_owed", "over_budget") if "pull_budget_is_no" in MUT else ("wait", "over_budget")
    return ("owed",)


def pulls_owed(rows, custody, holders, W):
    """THE HELD FILE ROWS THIS NODE STILL OWES A PULL FOR: the ids of the rows `pull_owed` answers owed, ascending. `rows`: [(row, facts)]."""
    return sorted(b["id"] for b, f in rows if pull_owed(b, custody, holders, f, b["digest"], W) == ("owed",))
