"""
erasure.py: may a row be erased (CC 4.5.3, CC 4.5.5, CC 2.4.1.1, CC 2.7.10; the persist K18 and K19 asks, ruled by the
Constitution 2026-12-01). The Rust twin is `erasure::may_erase`, `erasure::ERASURE_ROUTE` and `erasure::purge_counted`.

THE ROUTE (K19). The family model's `erasure_route` cell per family, pinned by tools/family_placement.py as
`erasure::ERASURE_ROUTE`: the words that lead its value (or each item of a list value): `purge` (a steward purge on a cosigned
notice), `dsar` (a producer's `withdraws` and its tombstone; a dsar family is purge too), `none` (an accountability record or
a row never stored: unpurgeable). A gap or a word outside the vocabulary is undecided, and fails closed. LEGAL HOLD IS NO
ROUTE (CC 2.7.10: purge never drops an accountability or legal-hold record): a cell's `legal_hold: none in code` text is a
note, never a word; the hold is a freeze the routes read (below).

WHAT A WITHDRAWAL DROPS (act a; the Constitution's ruling 2026-12-01): read from the family model's `descends_on_withdrawal`
column (CC 6.1.5 N5), pinned as `erasure::DESCENDS_ON_WITHDRAWAL`, NEVER from the route: what a holder other than the signer
drops when a row of the family is withdrawn. `bytes_and_words`: the row's bytes-plane objects (disclosures, blob), the
statement kept ("erase", "bytes"); `row`: the whole row, its disclosures with it, the withdrawal kept as the record ("erase",
"row"); `nothing`: nothing ("keeps"): standing changes only. It is independent of the route (a route-`none` family reads its
cell the same way); a gap or unknown value refuses ("refuse", "descent_undecided"). The signer's own copy (keeps_copy of the
`node` presented) keeps everything ("keeps"). The CC 2.7.10 keep-list outranks the descent: `kept_elsewhere` (the caller's
property of the record, as legal hold is; a bool, or blob.kept_by_other_row's answer with its reason, kept unless it is `goes`) refuses ("refuse", "kept_elsewhere"), for a notice and a purge too; a legal hold
waits as before, and a record that is both refuses first.

THREE ACTS (K18), each a way an erasure is asked of a row `row`, at a PLANE: `statement` (the row, its claim) or `bytes` (a
disclosure of it, a copy served):
    ("withdraws", w, W)    (a) an admitted `withdraws` of the row (withdraws.admits, rules 0 to 5, over the readings W). Its
                           reach is the family's descent cell, whatever the plane asked. A refused withdrawal's reason is its
                           own: kept, not_admitted, or the delegation row to wait on
    ("takedown", notices)  (b) a duty-holder's `takedown_notice` in force on a live chain bearing `takedown` (CC 4.5.5; the
                           ids withdraws.taken_down reads through seat.act_in_force; none: refused). It reaches the BYTES
                           plane only: a room's takedown holder may erase a disclosure of a row in that room, never the
                           statement
    ("purge", counted)     (c) a `steward_purge`: a `takedown_notice` with that basis, counted at a strict majority over the
                           holders of the bundle in force, naming that bundle in `refs.head` (accord holders, no claimant;
                           CC 3.3.2): `counted` is root.purge_counts' answer, None where it counts, else the root's reason.
                           Any plane
The route gates (b) and (c) only: `none`, undecided and an unknown family refuse them; `purge`, `dsar` and a list admit them.

LEGAL HOLD (`held`, the caller's property of the record, CC 2.7.10, CC 4.4.3.12): an erasure that would otherwise reach a held
record WAITS and drops nothing: ("wait", "legal_hold") with the token `hard_case:legal_hold_violation_attempt` the caller
records when it was asked to drop anyway. It waits only where the erasure would stand: a refused act refuses, held or not.

may_erase(row, act, plane, held, cells=None, node=None, kept_elsewhere=False, descents=None) -> one of
    ("erase", plane)           the erasure stands at that plane (a withdrawal: "bytes" or "row")
    ("keeps",)                 the act stands and drops nothing (descent `nothing`, or the signer's own copy)
    ("wait", "legal_hold")     it would stand, and the record is held
    ("wait", row id)           the withdrawal waits on a delegation row the past cannot place (withdraws.admits)
    ("refuse", reason)         reason: route_none, route_undecided, family_unknown, descent_undecided, kept_elsewhere,
                               not_admitted, kept, no_takedown, plane_not_reached, purge_not_counted:<root reason>

Planted breaks (MUT), each must change a case of check_erasure.py:
    undecided_erases       an undecided route erases
    none_erases            a `none` route erases
    unknown_erases         a family no pattern matches erases
    route_gates_withdrawal a withdrawal is gated by the route (none and undecided refuse it; purge-only refuses it)
    descends_unread        a withdrawal drops the bytes of every family, whatever its cell
    descent_gap_erases     an undecided descent drops the row
    nothing_drops          a `nothing` family drops the bytes
    own_copy_unread        the signer's own copy is dropped too
    kept_elsewhere_unread  a record another section keeps is erased
    kept_goes_reads_kept   a `kept_elsewhere` reason that says `goes` refuses
    withdraw_unread        a withdrawal of the row is not read: nothing admits it
    withdraw_any           any withdrawal erases (the admits reading is not asked)
    takedown_any_plane     a takedown notice reaches the statement plane too
    takedown_unforced      a takedown with no notice in force erases
    purge_uncounted        a steward purge erases though the root does not count it
    purge_bytes_only       a steward purge reaches the bytes plane only
    held_ignored           a held record is erased
    held_refuses           a held record is refused, not waited
    held_before_refusal    a held record waits even where the act would be refused
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import withdraws as WD  # noqa: E402

MUT = set()
TOKEN = "hard_case:legal_hold_violation_attempt"
STATEMENT, BYTES = "statement", "bytes"
ROUTES = {"purge", "dsar", "none"}
CELLS = {f["family"]: f.get("erasure") for f in AU.TABLE["families"]}
DESCENTS = {f["family"]: f.get("descends") for f in AU.TABLE["families"]}


def route(family, cells=None):
    """The family's route: a sorted tuple of words (purge, dsar / none), "undecided" for a gap, "unknown" for no family."""
    pat = AU.family_of(family) if family is not None else None
    if pat is None or pat == AU.AMBIGUOUS:
        return "unknown"
    cell = (CELLS if cells is None else cells).get(pat)
    if cell is None:
        return "undecided"
    return tuple(sorted(cell))


def descent(family, descents=None):
    """"bytes_and_words" | "row" | "nothing" | "undecided" (a gap) | "unknown" (no family)."""
    pat = AU.family_of(family) if family is not None else None
    if pat is None or pat == AU.AMBIGUOUS:
        return "unknown"
    return (DESCENTS if descents is None else descents).get(pat) or "undecided"


def reach(d):
    """What a withdrawal of a row of descent cell `d` drops (erasure::reach)."""
    return {"bytes_and_words": ("erase", BYTES), "row": ("erase", "row"), "nothing": ("keeps",)}.get(
        d, ("refuse", "descent_undecided"))


def is_kept(kept_elsewhere):
    """The caller's `kept_elsewhere`: a bool, or blob.kept_by_other_row's answer with its reason (("goes",) | ("kept", id) |
    ("kept_unstated", id)): kept unless it is `goes`. The refusal is the same word whichever row keeps it; the reason is the store's to count.
    MUTATION kept_goes_reads_kept (an answer that is a non-empty tuple is kept, `goes` too)."""
    if isinstance(kept_elsewhere, (tuple, list)):
        return True if "kept_goes_reads_kept" in MUT and kept_elsewhere else kept_elsewhere[0] != "goes"
    return bool(kept_elsewhere)


def _withdrawal(row, act, held, node, kept_elsewhere, cells, descents):
    d = descent(row.get("family"), descents)
    if "route_gates_withdrawal" in MUT:
        r = route(row.get("family"), cells)
        if r in ("unknown", "undecided", ("none",)) or r == ("purge",):
            return ("refuse", "route_none")
    if d == "unknown":
        return ("refuse", "family_unknown")
    if d == "undecided" and "descent_gap_erases" not in MUT:
        return ("refuse", "descent_undecided")
    if "withdraw_unread" in MUT:
        return ("refuse", "not_admitted")
    _, w, W = act
    a = ("admitted",) if "withdraw_any" in MUT else WD.admits(w, row, W)
    if a[0] == "wait":
        return ("wait", a[1])
    if a[0] != "admitted":
        return ("refuse", "kept" if a[0] == "kept" else "not_admitted")
    if "descends_unread" in MUT:
        d = "bytes_and_words"
    if d == "nothing" and "nothing_drops" not in MUT:
        return ("keeps",)
    if node is not None and "own_copy_unread" not in MUT and WD.keeps_copy(row, node, W):
        return ("keeps",)
    reach = "row" if d in ("row", "undecided") else BYTES
    if "nothing_drops" in MUT and d == "nothing":
        reach = BYTES
    if is_kept(kept_elsewhere) and "kept_elsewhere_unread" not in MUT:
        return ("refuse", "kept_elsewhere")
    if held and "held_ignored" not in MUT:
        return ("refuse", "legal_hold") if "held_refuses" in MUT else ("wait", "legal_hold")
    return ("erase", reach)


def may_erase(row, act, plane, held, cells=None, node=None, kept_elsewhere=False, descents=None):
    if "held_before_refusal" in MUT and held:
        return ("wait", "legal_hold")
    if act[0] == "withdraws":
        return _withdrawal(row, act, held, node, kept_elsewhere, cells, descents)
    r = route(row.get("family"), cells)
    if r == "unknown" and "unknown_erases" not in MUT:
        return ("refuse", "family_unknown")
    if r == "undecided" and "undecided_erases" not in MUT:
        return ("refuse", "route_undecided")
    if r == ("none",) and "none_erases" not in MUT:
        return ("refuse", "route_none")
    kind = act[0]
    out = None
    if kind == "takedown":
        if not act[1] and "takedown_unforced" not in MUT:
            return ("refuse", "no_takedown")
        if plane != BYTES and "takedown_any_plane" not in MUT:
            return ("refuse", "plane_not_reached")
        out = plane
    elif kind == "purge":
        if act[1] is not None and "purge_uncounted" not in MUT:
            return ("refuse", "purge_not_counted:%s" % act[1])
        if "purge_bytes_only" in MUT and plane != BYTES:
            return ("refuse", "plane_not_reached")
        out = plane
    else:
        return ("refuse", "not_admitted")
    if is_kept(kept_elsewhere) and "kept_elsewhere_unread" not in MUT:
        return ("refuse", "kept_elsewhere")
    if held and "held_ignored" not in MUT:
        return ("refuse", "legal_hold") if "held_refuses" in MUT else ("wait", "legal_hold")
    return ("erase", out)
