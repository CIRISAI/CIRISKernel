"""
location.py: location proofs (CC 3.3.3, family `location_proof:v1`; placement: subject-only, rule 1 only, descends `row`)
and the geographic admission of a community's members (CC 3.2, CC 0.8.2); the Rust twin is `location`
(`h3::contains`, `in_force`, `admits_member`, `rooms_containing`).

Inputs only: no clock (every instant is the caller's), no hashing, no crypto.

H3 containment is pure bit arithmetic on the 64-bit index (the H3 cell index layout):

    bit 63          reserved, 0
    bits 59-62      mode, 1 for a cell
    bits 56-58      reserved, 0 (mode-dependent; a cell sets none)
    bits 52-55      resolution 0..15
    bits 45-51      base cell 0..121
    3 bits each     digit for resolution 1..15, digit r at bits 3*(15-r) .. 3*(15-r)+2; a digit finer than the
                    resolution is 7, a digit at or below it is 0..6 (7 is no digit)

An index that is not a valid cell (wrong mode, a reserved bit set, a base cell past 121, a used digit 7, an unused digit
not 7) is REFUSED: `contains` is None. The parent of `cell` at resolution r keeps the base cell and digits 1..r, sets
digits r+1..15 to 7 and the resolution field to r. `contains(constraint, cell)` = both valid, constraint resolution <=
cell resolution, and parent(cell, constraint resolution) == constraint. This does not read the pentagon rule (a pentagon
base cell has no digit 1 after its leading zero digits): such an index is not a cell either, and this crate does not
refuse it; the caller's door does not mint one.

Rows (dicts): a proof `{kind: "location_proof", signer: the attester, subject: the member located, cell: the H3 index,
valid_until, asserted_at (the instant it states, if any)}`; a withdrawal `{kind: "location_withdraw", signer, target: the
proof}` (rule 1 only: the proof's signer, or a key of it as the caller reads the author: `withdraws.admits` with no
subjects, whose other rules read none); a roster version `{kind: "roster", asserted_at, cites: [proof ids], new: [the
members it adds]}`; a community record `{kind: "community", cell: the constraint cell or None}` (geographic when it has
one).

    in_force      the proof is held and concluded (else ("wait", id) when it is not held at all), states a `valid_until`
                  (required: none is not in force) with at < valid_until (half-open), is not before its own asserted
                  instant (at >= asserted_at when it states one), and has no admitted withdrawal (withdraws.admits, the
                  one reading) among the concluded rows. With `within` a row, only the withdrawals in that row's causal
                  past are read (the reading at a held row).
    admits_member the roster version `row` of a geographic community (constraint cell `cell`) concludes only if each NEW
                  member's proof is cited, and every cited proof naming that member is in force at the version's own
                  `asserted_at` (no clock; a version stating none admits nothing) and contained in `cell`. A cited proof
                  not held: ("wait", the least such id). Uncited or uncontained: False.
    rooms_containing  the ids of the community records presented whose constraint cell contains `cell`.

Planted breaks (MUT), each must change a case of check_location.py:
    parent_keeps_digit   parent leaves digit r+1 as it was
    parent_res_unset     parent leaves the resolution field as the child's
    contains_reversed    contains reads the constraint finer than the cell, not coarser
    mode_unread          an index of another mode is a cell
    reserved_unread      a reserved bit set is a cell
    base_unread          a base cell past 121 is a cell
    used7_unread         a used digit of 7 is a cell
    unused_unread        an unused digit that is not 7 is a cell
    withdraw_unread      a withdrawn proof stays in force
    expiry_inclusive_wrong   a proof is in force at its own `valid_until`
    before_asserted_unread   a proof is in force before its own asserted instant
    no_end_in_force      a proof stating no `valid_until` is in force
    withdraw_future_read     admits_member reads a withdrawal that is not in the version's past
    uncited_admits       a new member with no cited proof is admitted
    uncited_proof_other  a cited proof of another member stands for this one
    contained_unread     a proof outside the constraint cell admits
    in_force_unread      a lapsed or withdrawn proof admits
    cite_all_unread      one good cited proof admits though another cited proof of the member is bad
    wait_unread          a cited proof not held is read as uncited
    rooms_reversed       rooms_containing returns the rooms the cell contains
    rooms_ungeo          rooms_containing includes a community with no constraint cell
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import withdraws as WD  # noqa: E402

MUT = set()

MAX_BASE = 121


# ---- h3 --------------------------------------------------------------------------------------------------------
def resolution(h):
    """The resolution of a valid cell index, or None where `h` is no cell."""
    if not isinstance(h, int) or h < 0 or h >> 64:
        return None
    if "reserved_unread" not in MUT and ((h >> 63) & 1 or (h >> 56) & 7):
        return None
    if "mode_unread" not in MUT and (h >> 59) & 0xF != 1:
        return None
    res = (h >> 52) & 0xF
    if "base_unread" not in MUT and (h >> 45) & 0x7F > MAX_BASE:
        return None
    for r in range(1, 16):
        d = (h >> (3 * (15 - r))) & 7
        if r <= res and d == 7 and "used7_unread" not in MUT:
            return None
        if r > res and d != 7 and "unused_unread" not in MUT:
            return None
    return res


def parent(h, res):
    """The ancestor of the valid cell `h` at resolution `res` <= its own; None otherwise."""
    r = resolution(h)
    if r is None or not isinstance(res, int) or res < 0 or res > r:
        return None
    start = res + 1 if "parent_keeps_digit" not in MUT else res + 2
    low = 0
    for k in range(start, 16):
        low |= 7 << (3 * (15 - k))
    out = h | low
    if "parent_res_unset" not in MUT:
        out = (out & ~(0xF << 52)) | (res << 52)
    return out


def contains(constraint, cell):
    """True / False, or None where either index is not a valid cell."""
    cr, r = resolution(constraint), resolution(cell)
    if cr is None or r is None:
        return None
    if "contains_reversed" in MUT:
        return r <= cr and parent(constraint, r) == cell
    return cr <= r and parent(cell, cr) == constraint


# ---- rows ------------------------------------------------------------------------------------------------------
def proof(id, signer, subject, cell, valid_until, asserted_at=None):
    """A `location_proof:v1` by `signer` about `subject`: the H3 index `cell`, in force until `valid_until`."""
    return CK.row(id, "location_proof", signer, (), subject=subject, cell=cell, valid_until=valid_until,
                  asserted_at=asserted_at)


def withdraws(id, signer, target):
    """A `withdraws` of the proof `target`."""
    return CK.row(id, "location_withdraw", signer, (target,), target=target)


def roster(id, signer, new, cites, at, names=()):
    """A `group:roster` version adding the members `new`, citing the proofs `cites` under `refs.also.cites` (a field read
    by this arm; `names` are the rows the version names otherwise, the past it stands on)."""
    return CK.row(id, "roster", signer, tuple(names), new=tuple(new), cites=tuple(cites), asserted_at=at)


def community(id, signer, cell):
    """A community's record: `cell` is its geographic constraint (None: not a geographic community)."""
    return CK.row(id, "community", signer, (), cell=cell)


def _withdrawn(S, p, within):
    t = WD.row(p["id"], p["signer"])
    for w in S.Cs:
        if w["kind"] != "location_withdraw" or w.get("target") != p["id"]:
            continue
        if within is not None and "withdraw_future_read" not in MUT and w["id"] not in S.anc[within]:
            continue
        if WD.admits(WD.row(w["id"], w["signer"]), t, {})[0] == "admitted":
            return True
    return False


def in_force(S, pid, at, within=None):
    """True/False, or ("wait", pid) where the proof is not held. `within` a row id: read its causal past only."""
    p = S.by.get(pid)
    if p is None or p["kind"] != "location_proof":
        return ("wait", pid) if p is None else False
    if not S.C.get(pid):
        return False
    vu, va = p.get("valid_until"), p.get("asserted_at")
    if vu is None:
        if "no_end_in_force" not in MUT:
            return False
    elif ("expiry_inclusive_wrong" in MUT and not at <= vu) or ("expiry_inclusive_wrong" not in MUT and not at < vu):
        return False
    if va is not None and at < va and "before_asserted_unread" not in MUT:
        return False
    if "withdraw_unread" not in MUT and _withdrawn(S, p, within):
        return False
    return True


def admits_member(S, row, cell):
    """Whether the roster version `row` of the geographic community with constraint `cell` concludes as to its new
    members: True / False, or ("wait", id) on the least cited proof not held."""
    v = S.by.get(row)
    if v is None:
        return ("wait", row)
    held = [c for c in v.get("cites", ()) if c in S.by]
    missing = sorted(c for c in v.get("cites", ()) if c not in S.by)
    if missing and "wait_unread" not in MUT:
        return ("wait", missing[0])
    at = v.get("asserted_at")
    if at is None:
        return False
    for m in v.get("new", ()):
        mine = [c for c in held if S.by[c].get("subject") == m or "uncited_proof_other" in MUT]
        if not mine:
            if "uncited_admits" in MUT:
                continue
            return False
        oks = []
        for c in mine:
            ok = "in_force_unread" in MUT or in_force(S, c, at, row) is True
            ok = ok and ("contained_unread" in MUT or contains(cell, S.by[c].get("cell")) is True)
            oks.append(ok)
        if "cite_all_unread" in MUT:
            if not any(oks):
                return False
        elif not all(oks):
            return False
    return True


def rooms_containing(records, cell):
    """The ids of the community records whose constraint cell contains `cell` (sorted)."""
    out = []
    for r in records:
        k = r.get("cell")
        if k is None and "rooms_ungeo" not in MUT:
            continue
        if k is None:
            out.append(r["id"])
            continue
        got = contains(cell, k) if "rooms_reversed" in MUT else contains(k, cell)
        if got is True:
            out.append(r["id"])
    return sorted(out)
