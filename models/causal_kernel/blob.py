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


def in_row(files, digest, lk):
    """Gate 0 (the Rust `in_row`): small, and no row names the digest or a row naming it carries its bytes (CC 5.3.2, CC 3.1.3.4)."""
    if lk["size"] > SMALL:
        return False
    if "bytes_in_row_ignores_carrier" in MUT:
        return True
    naming = [f for f in files if names_digest(f, digest)]
    return not naming or any(f.get("carries_bytes", True) for f in naming)


def _ruled(files, digest, party, lk, W, wanted):
    rows = sorted((f for f in files if names_digest(f, digest)), key=lambda f: f["id"])
    if not rows:
        return ("none",)
    answers = [(f, CP.route(f, party, lk, W)[0]) for f in rows]
    for f, o in answers:
        if wanted(o):
            return ("on", f)
    parked = sorted(o.split(":", 1)[1] for _, o in answers if o.startswith("park:"))
    if parked:
        return ("wait", parked[0])
    return ("no", _word(answers[0][1]))


def may_offer(files, custody, peer, holding, digest, lk, bytes_held, W):
    if in_row(files, digest, lk) and "small_file_blob" not in MUT:
        return ("bytes_in_row", None)
    lk = dict(lk, wants="bytes")
    r = _ruled(files, digest, ("peer", peer), lk, W, lambda o: o == "serve")
    if r[0] == "none":
        return ("no_file_row", None)
    if r[0] == "wait":
        return ("wait_row", r[1])
    if r[0] == "no":
        return (r[1], None)
    f = r[1]
    if not bytes_held:
        return ("bytes_not_held", None)
    if "no_receipt_offered" not in MUT and held_here(custody, digest, holding, f["scope"], f["room"]) is None:
        return ("own_receipt_pending", None)
    return ("go", None)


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
    if "receive_no_sender_receipt" not in MUT and held_here(custody, digest, from_holding, f["scope"], f["room"]) is None:
        return ("own_receipt_pending" if "receive_wait" in MUT else "sender_no_receipt", None)
    # the receive is a FETCH of bytes: the declared size, planes.plane_bytes (no frame limit applies to it)
    p = PL.plane_bytes(lk["size"], lk["shaping"])
    if p == "too_large":
        return ("too_large", None)
    return ("go", None)


def file_row(id, digest, **kw):
    r = CP.row(id, "file:1", **kw)
    r["digest"] = digest
    return r


def cust(id, digest="d1", here=True, holder="me", scope="federation", room=None, instant=10, withdrawn=False):
    return {"id": id, "digest": digest, "here": here, "holder": holder, "scope": scope, "room": room,
            "instant": instant, "withdrawn": withdrawn}
