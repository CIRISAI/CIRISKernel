#!/usr/bin/env python3
"""Whether a build-manifest row's head descends from the bundle its pipeline's grant names (CC 3.1.2.1).

    the row      a build-manifest row M, signed by a pipeline's key, names in refs.head a bundle m. The pipeline's
                 grant G names a bundle g (a grant may name several: an antichain, `gs`).
    the rule     "That bundle is the one the pipeline's grant names or a later bundle of the same lineage. A row whose
                 head is on another lineage, or is older than the grant's, is refused, build_row_other_head."
    the answer   head_descends(root, m, gs), by what the reader holds and nothing of the reader's own line:
                 Stands     m is held and counted, and m is a bundle gs names or has one in its past by prev.
                 Refused    every bundle behind m is held, and m is neither a bundle gs names nor a descendant of one
                            (build_row_other_head). The bundles behind m are fixed by their prev, so no later row
                            changes it; whether m counts does not enter.
                 Waits      a named bundle is not held: m itself; or, where descent is not yet shown, a bundle behind
                            m; or, where descent is shown but m cannot count for want of one, that bundle.
                 Waits for voices
                            m is held, every bundle behind it is held, it descends, and it is short of voices. The
                            wait names m itself, marked "voices": the answer is (waits, m, "voices").
                 Invalid    a bundle at or behind m is Invalid (version_prev_mismatch and the like): it can never
                            count and is no bundle of the lineage, so m is Refused, build_row_other_head.
                 Several    a grant that names several bundles (an antichain): m descends from ANY one of them.
    what it reads  the held bundles, their prev, and `counted` (which reads the held revocations). It does not read the
                 reader's acknowledgements, the reader's line, or whether m is void by it: two readers holding the same
                 rows get the same answer.
    the row stands  for a reader only where the answer is Stands AND grant_in_force(G, reader) holds. The grant is
                 judged at the reader's own heads: its voices and scope there. m adds no voice and no scope.

MUT holds planted breaks, switched on by check_head_descends.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import root as RT  # noqa: E402

MUT = set()
STANDS, REFUSED, WAITS, VOID = "stands", "refused", "waits", "void"


def named_behind(R, m):
    """Every bundle id behind m by prev, through the held bundles; ids not held are returned as named, and stop the walk."""
    out, todo = set(), list(R.by[m]["prev"])
    while todo:
        x = todo.pop()
        if x in out: continue
        out.add(x)
        if x in R.by: todo.extend(R.by[x]["prev"])
    return out


def invalid_behind(R, m):
    """A held bundle at or behind m that is Invalid on its own: a refusal other than waiting (CC 2.6.1.11)."""
    return any(x in R.by and R.inconsistency(R.by[x]) not in (None, "waiting") for x in named_behind(R, m) | {m})


def head_descends(R, m, gs, rd=None):
    """(answer, bundle): the bundle a wait names, or None. `rd` is read only by a planted break."""
    gs = frozenset(gs)
    if m not in R.by:
        return (REFUSED, None) if "missing_as_no_descent" in MUT else (WAITS, m)
    behind = named_behind(R, m)
    if invalid_behind(R, m): return (REFUSED, None)
    missing = sorted(x for x in behind if x not in R.by)
    if "sibling_as_descendant" in MUT:
        shown = m in gs or any(TABLE[-1][g]["family"] == R.by[m]["family"]
                               and R.by[m]["version"] >= TABLE[-1][g]["version"] for g in gs)
    elif "descent_from_all" in MUT:
        shown = bool(gs) and all(g == m or g in behind for g in gs)
    else:
        shown = m in gs or bool(gs & behind)
    if shown:
        if R.counted(m)[0]:
            if "ack_required" in MUT and m not in (rd["acks"] if rd else ()): return (WAITS, m)
            return (STANDS, None)
        return (WAITS, missing[0]) if missing else (WAITS, m, "voices")
    if missing:
        return (REFUSED, None) if "missing_as_no_descent" in MUT else (WAITS, missing[0])
    return (REFUSED, None)


def head_descends_plus(R, m, gs, rd):
    """D+: D, and m is not void by the reader's line."""
    a = head_descends(R, m, gs, rd)
    if a[0] == STANDS and m in R.reader_void(rd): return (VOID, None)
    return a


def grant_at_m(R, gid, m):
    """A planted break: the grant's voices and duty judged at m's holders and charter."""
    g = R.grants[gid]
    b = R.by[m]
    H = R.live(b["holders"])
    return R.majority(R.grant_voices(gid), H, (m,), frozenset(b["holders"])) and g["duty"] in RT.duties(b["charter"])


def stands_for(R, rd, m, G, plus=False):
    """The manifest standing for the reader: the answer Stands AND the grant in force at the reader's own heads."""
    gs = R.grants[G]["bundles"] if G in R.grants else ()
    a = (head_descends_plus if plus else head_descends)(R, m, gs, rd)
    if a[0] != STANDS: return False
    if "grant_at_m" in MUT: return bool(R.grants.get(G)) and grant_at_m(R, G, m)
    return R.grant_in_force(G, rd)[0]


TABLE = [{}]          # every bundle of the world, by id; read only by a planted break
