"""
epoch.py: a room's content epochs on day one, with no MLS (kernel 0.5.2, item F; the crate's `epoch` module).

A room's content opens by `key_grant:epoch:v1` rows (manifests/family_payloads_v2.cddl, `key-grant`): each carries
`community` (the room), `minter` (an identity: the person, or the voice in a private room) and `epoch` (a uint), and
wraps that epoch's key to one recipient. The MINT of (community, minter, epoch) is the set of grant rows sharing the
three. A grant row here is a dict {id, community, minter, epoch, names}; `past(a, b)` says whether row a is in the
past of row b.

    next_epoch   one greater than the greatest epoch among the room's mints of that minter in the past given (1 where
                 there is none): a function of a past, not of arrival order. None where the greatest is 2**64 - 1.
    mint_covers  every removal given is in the past of EVERY row of the mint (a later wrap of an old epoch's key to a
                 joiner does not make the epoch cover a removal its first rows did not have in their past).
    covering     the held mints of the room that cover the removals given; none means: mint first.
    seal_row     among rows of one (community, minter, epoch) the writer holds, the one with the least row id: two keys
                 may share the three (one minter's two devices), both stand, the writer seals under that one and a
                 reader tries each.

The epoch rotates on a removal only, never on an admission (CC 4.4.3.10: "The epoch rotates because of a removal and
never because of an admission. That epoch is the minter's content epoch"; an MLS group's stream epoch is another); an
admission wraps the current epoch's key to the joiner's occurrences (CC 4.4.3.4).
After a removal each minter rotates before its next sealed write (CC 4.4.3.5, CC 4.4.3.22); the producer coalesces
removals inside its window T, 2 s by default (CC 5.1), and that timing is the producer's, not a rule here. The
removals a writer's mint must cover are seat.roster_removals of the room (a resignation among them).
"""

U64_MAX = 2 ** 64 - 1


def _of(grants, community, minter=None):
    return [g for g in grants if g["community"] == community and (minter is None or g["minter"] == minter)]


def mints(grants, community):
    """The room's mints among `grants`: {(minter, epoch): [rows, by id]}."""
    out = {}
    for g in _of(grants, community):
        out.setdefault((g["minter"], g["epoch"]), []).append(g)
    return {k: sorted(v, key=lambda g: g["id"]) for k, v in out.items()}


def next_epoch(grants, community, minter, plant=None):
    """One greater than the greatest epoch of the minter's mints of the room among `grants` (a past); 1 where none;
    None where the greatest is U64_MAX (no epoch follows). PLANT next_any_minter: every minter's epochs read."""
    es = [g["epoch"] for g in _of(grants, community, None if plant == "next_any_minter" else minter)]
    if not es: return 1
    top = max(es)
    return None if top >= U64_MAX else top + 1


def mint_covers(past, rows, removals, plant=None):
    """Every removal is in the past of every row of the mint (no rows: no mint, nothing covers). PLANT mint_any_row:
    in the past of any one row."""
    if not rows: return False
    if plant == "mint_any_row":
        return all(any(past(r, g["id"]) for g in rows) for r in removals)
    return all(past(r, g["id"]) for g in rows for r in removals)


def covering(past, grants, community, removals, plant=None):
    """The room's mints among `grants` that cover `removals`, as [(minter, epoch)] in order; [] means mint first."""
    return [k for k, rows in sorted(mints(grants, community).items()) if mint_covers(past, rows, removals, plant)]


def seal_row(rows, plant=None):
    """The row with the least id among `rows` (one (community, minter, epoch) the writer holds); None where none.
    PLANT seal_greatest: the greatest."""
    if not rows: return None
    return (max if plant == "seal_greatest" else min)(rows, key=lambda g: g["id"])
