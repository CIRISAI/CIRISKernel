"""
epoch.py: a room's content epochs on day one, with no MLS (kernel 0.5.2, item F; the crate's `epoch` module).

A room's content opens by `key_grant:epoch:v1` rows (manifests/family_payloads_v2.cddl, `key-grant`): each carries
`community` (the room), `minter` and `epoch` (a uint), and wraps that epoch's key to one recipient. The minter is a
DEVICE: "On the epoch axis the sealer is the minter, which MUST be an active member occurrence at asserted_at"
(CC 3.3.2); an occurrence of a person, or a room key in a private room. The key is named (community, minter, epoch),
and its MINT is the set of grant rows sharing the three. A grant row here is a dict {id, community, minter, epoch,
names}; `past(a, b)` says whether row a is in the past of row b.

    next_epoch   "The epoch is the count of the writer's mint rows, and the writer's state is a fold over its own rows"
                 (CC 2.7.8): one more than the number of the minter's own mints of the room in the past given (its
                 distinct epochs), with `regular` False where the epochs held are not exactly 1..count (a gap, or a
                 number past the count): count + 1 and the greatest + 1 then differ, and count + 1 may name an epoch
                 already held. The answer follows the count; the irregular series is the store's to report. Two mints
                 under one number cannot be told from one mint's several rows here, and are not seen.
    mint_covers  every removal given is in the past of EVERY row of the mint (a later wrap of an old epoch's key to a
                 joiner does not make the epoch cover a removal its first rows did not have in their past).
    current      the minter's own mint of the room with the greatest epoch: its current key.
    seal_under   a writer seals under ITS OWN current mint, where that mint covers every removal it holds; None:
                 mint first (CC 4.4.3.22: "After a removal each minter whose current epoch key reached a departed
                 device rotates it before its next sealed write").

    seal_entitled  THE ANSWER A WRITER ASKS (0.16.1): its own current mint, where every key the mint was wrapped to is entitled now;
                 None: mint first. CC 4.4.3.10: "A rotation is due at a minter when its current epoch key was wrapped to a device
                 that is not entitled at the minter's head"; CC 4.4.3.22: "A mint reached a key exactly when a row of the mint
                 names that key in `recipient_key`". It reads who got the key and no row of anybody else, so nobody's row but the
                 minter's own can ask for a mint; seal_under reads the removals named to it, and whoever may write a row that is
                 named can ask again and again. A grant's `recipient` None (not known): not entitled.

The epoch rotates on a removal only, never on an admission (CC 4.4.3.10: a new member "is granted the current epoch's
key when a minter's roster gains them, and no earlier epoch's. The epoch rotates because of a removal and never because
of an admission"). The producer coalesces removals inside its window T, 2 s by default (CC 5.1), and that timing is
the producer's, not a rule here. The removals a writer's mint must cover are seat.room_removals of the room: the
room's roster removals (a resignation among them) and the evictions of devices from its members' self or voice rosters
("A device revoked from a member who stays is a removal for this purpose", CC 4.4.3.22).
"""


def _of(grants, community, minter=None):
    return [g for g in grants if g["community"] == community and (minter is None or g["minter"] == minter)]


def mints(grants, community):
    """The room's mints among `grants`: {(minter, epoch): [rows, by id]}."""
    out = {}
    for g in _of(grants, community):
        out.setdefault((g["minter"], g["epoch"]), []).append(g)
    return {k: sorted(v, key=lambda g: g["id"]) for k, v in out.items()}


def next_epoch(grants, community, minter, plant=None):
    """(epoch, regular): the count of the minter's own mints of the room among `grants` (a past), plus one; regular
    where the epochs held are exactly 1..count. PLANT next_any_minter: every minter's mints counted; next_by_greatest:
    the greatest epoch held plus one."""
    es = sorted({g["epoch"] for g in _of(grants, community, None if plant == "next_any_minter" else minter)})
    n = len(es) + 1
    if plant == "next_by_greatest": n = (es[-1] if es else 0) + 1
    return n, es == list(range(1, len(es) + 1))


def mint_covers(past, rows, removals, plant=None):
    """Every removal is in the past of every row of the mint (no rows: no mint, nothing covers). PLANT mint_any_row:
    in the past of any one row."""
    if not rows: return False
    if plant == "mint_any_row":
        return all(any(past(r, g["id"]) for g in rows) for r in removals)
    if plant == "mint_ignores_concurrent":
        return all(past(r, g["id"]) or not past(g["id"], r) for g in rows for r in removals)
    return all(past(r, g["id"]) for g in rows for r in removals)


def current(grants, community, minter):
    """The minter's own mint of the room with the greatest epoch, as (epoch, rows); None where it has none."""
    own = {e: rows for (m, e), rows in mints(grants, community).items() if m == minter}
    if not own: return None
    e = max(own)
    return e, own[e]


def seal_under(past, grants, community, minter, removals, plant=None):
    """The key writer `minter` seals under, as (minter, epoch): its own current mint where it covers `removals`, else
    None (mint first). PLANT seal_any_mint: any minter's mint that covers, the greatest (minter, epoch)."""
    if plant == "seal_any_mint":
        cov = [k for k, rows in sorted(mints(grants, community).items()) if mint_covers(past, rows, removals)]
        return cov[-1] if cov else None
    cur = current(grants, community, minter)
    if cur is None or not mint_covers(past, cur[1], removals, plant): return None
    return minter, cur[0]


def rotation_due(rows, entitled, plant=None):
    """Whether a mint's key was wrapped to a key not in `entitled`, or to one the row does not say (no rows: no mint, due). PLANTS
    due_first_row: its first row is read alone; due_unknown_ok: a recipient not known is entitled."""
    if not rows: return True
    if plant == "due_first_row": rows = rows[:1]
    if plant == "due_unknown_ok": rows = [g for g in rows if g.get("recipient") is not None]
    return any(g.get("recipient") is None or g["recipient"] not in entitled for g in rows)


def seal_entitled(grants, community, minter, entitled, plant=None):
    """The key writer `minter` seals under, as (minter, epoch), its current mint where no rotation of it is due, else None (mint first).
    PLANT seal_older_mint: the greatest of its mints that is not due, though a later one is."""
    if plant == "seal_older_mint":
        ok = [e for (m, e), rows in mints(grants, community).items() if m == minter and not rotation_due(rows, entitled)]
        return (minter, max(ok)) if ok else None
    cur = current(grants, community, minter)
    if cur is None or rotation_due(cur[1], entitled, plant): return None
    return minter, cur[0]
