"""
offered_again.py: a dropped row offered again (CC 3.1.3.4 "Erasing a small file", CC 2.7.10, CC 4.5.3). The Rust twin is
`erasure::offered_again`. The rules page is OFFERED_AGAIN.md.

A node is offered a row. Its held records say the row, or its bytes, were dropped. `offered_again` answers:
    ("drop",)               a row whose whole row a standing record dropped (any row that goes whole, not files only): not kept, a deletion duty
    ("keep_without_bytes",) the row is kept and its bytes are not (a tombstone of the bytes plane, or a withdrawal that cuts them)
    ("keep",)               kept whole

THE RECORDS (`Rec`, what stands for the node, as the host states them):
    ("withdrawn", descent)  an admitted withdrawal of the row; `descent` is the family's cell: "row", "bytes_and_words",
                            "nothing" (erasure.reach)
    ("tomb", plane, id)     a tombstone naming the row: `plane` "bytes" (a duty-holder's takedown) or "statement" (a steward
                            purge reaches any plane); `id` is the notice it executes
    ("lift", id)            a counted reversal naming the notice `id`: the tombstone of that notice no longer stands

`standing(records)` is a function of the set: a lift voids the notice it names whether it came before or after.

Planted breaks (MUT), each must change a case of check_offered_again.py:
    files_not_dropped      a file row whose whole row went is kept
    files_only             only a file row whose whole row went is dropped (the narrower reading: a row that is no file row is kept)
    tomb_bytes_dropped     a takedown of the bytes plane drops the whole row
    tomb_bytes_kept        a tombstone of the bytes plane leaves the bytes
    withdraw_bytes_unread  a withdrawal of descent bytes_and_words leaves the bytes
    nothing_cuts           a withdrawal of descent nothing cuts the bytes
    own_copy_unread        the signer's own node is dropped by a withdrawal
    own_copy_tomb_kept     a tombstone spares the signer's own node
    lift_unread            a lifted tombstone still stands
    lift_any               a reversal of another notice lifts this tombstone
    lift_before_only       a lift voids only a notice that arrived before it (order matters)
    bytes_on_bytesless     a row that carries no bytes answers keep_without_bytes
    purge_statement_kept   a purge tombstone of the statement plane does not drop the whole row
"""
MUT = set()


def standing(recs):
    """The records that stand: a tombstone whose notice no lift names. `recs` is a list in ARRIVAL order (the mutation
    lift_before_only reads it)."""
    out = []
    for i, r in enumerate(recs):
        if r[0] == "tomb":
            lifted = [j for j, q in enumerate(recs) if q[0] == "lift" and q[1] == r[2]]
            if "lift_unread" in MUT:
                lifted = []
            if "lift_any" in MUT:
                lifted = [j for j, q in enumerate(recs) if q[0] == "lift"]
            if "lift_before_only" in MUT:
                lifted = [j for j in lifted if j > i]
            if lifted:
                continue
        if r[0] != "lift":
            out.append(r)
    return out


def offered_again(file_with_bytes, has_bytes, recs, own=False):
    """`file_with_bytes`: the row is a file row that carries its bytes (CC 3.1.3.4: at most 16,384 bytes); it is no longer read: every row
    that goes whole is dropped (derived by the Constitution's session: OFFERED_AGAIN.md). `has_bytes`: the row
    has bytes-plane objects that a cut reaches (a file row with bytes, a disclosure, a blob). `own`: this node is the signer's own."""
    whole = False
    cut = False
    for r in standing(recs):
        if r[0] == "withdrawn":
            d = r[1]
            if own and "own_copy_unread" not in MUT:
                continue
            if d == "row":
                whole = True
            elif d == "bytes_and_words" and "withdraw_bytes_unread" not in MUT:
                cut = True
            elif d == "nothing" and "nothing_cuts" in MUT:
                cut = True
        elif r[0] == "tomb":
            if own and "own_copy_tomb_kept" in MUT:
                continue
            if r[1] == "statement" and "purge_statement_kept" not in MUT:
                whole = True
            elif r[1] == "bytes":
                if "tomb_bytes_dropped" in MUT:
                    whole = True
                elif "tomb_bytes_kept" not in MUT:
                    cut = True
    if whole and (file_with_bytes or "files_only" not in MUT) and "files_not_dropped" not in MUT:
        return ("drop",)
    if (cut or whole) and (has_bytes or "bytes_on_bytesless" in MUT):
        return ("keep_without_bytes",)
    return ("keep",)
