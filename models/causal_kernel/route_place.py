"""
route_place.py: WHICH ROUTE IS IN FORCE, PLACEMENT BY PLACEMENT, AND WHAT A READER DIALS (CC 3.3.6.2 "Which route is in force" and "What a reader dials", CC 5.4.6). ROUTE_PLACEMENT.md
is the rules page with the text's sentences. It reads `route_row.scan`, the one walk of what replaces what, over the rows of ONE placement; it adds no second walk.

A route row is a `route_row` binding row (route or supersedes) with: `place` (its placement: its `cohort_scope` with its `community_id` or `family_id` and its `for_key_id`, one value here;
None where it states no `cohort_scope`), `dest` (the destination it states), `beside` (the keys stated beside it), `at` (the instant it states).

    at_placement(rows, key, place, ...)   -> ("in_force", id) | ("contested", ids) | ("undecided", row) | ("none",)
    candidates(rows, key, ...)            -> the routes in force at the placements whose rows are held: [(dest, beside, ids, at)], latest stated instant first
    may_try(rows, key, ...)               -> where no route is in force at any placement: the rows that MAY BE TRIED, under their own name, in the same order

    python3 -I route_place.py             run the small worlds' invariants
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import route_row as RR  # noqa: E402

MUT = set()          # planted breaks, switched on by check_route_place.py
N = RR.N


def _binds(r, key):
    return RR.binds(r, key) and (r.get("place") is not None or "no_scope_read" in MUT)


def placements(rows, key):
    """The placements whose rows the reader holds (a row that states no `cohort_scope` is placed nowhere: as built, ROUTE_PLACEMENT.md)."""
    return sorted({r.get("place") for r in rows if _binds(r, key)}, key=repr)


def _target_of(r):
    return r["target"] if r["kind"] == "supersedes" else None


def _replaced_from_elsewhere(rows, key, place):
    """The bindings at `place` that a binding at ANOTHER placement supersedes by name (`refs.target`): the only way a row replaces across placements."""
    if "target_unread" in MUT:
        return frozenset()
    at = {r["id"]: r for r in rows if _binds(r, key)}
    return frozenset(r["target"] for r in at.values()
                     if r["kind"] == "supersedes" and r["target"] in at and at[r["target"]].get("place") == place and r.get("place") != place)


def _placed_past(rows, key, place):
    """The causal past as ONE placement reads it: a binding names a binding there and replaces it, and what that one names, and so on; a name that is another placement's, or a row that
    is no binding, replaces nothing, and is not walked through. A name not held may be a row there: the walk waits for it (CC 2.7.3: the rows there have one audience). A `refs.target`
    not held is not waited for: it may be another placement's, whose rows this reader is not owed. MUTATION across_names: a name at another placement replaces too."""
    held = {r["id"]: r for r in rows}

    def in_past(a, b):
        todo, seen, need = [b], set(), None
        while todo:
            x = todo.pop()
            r = held.get(x)
            if r is None or not (_binds(r, key) and (r.get("place") == place or "across_names" in MUT)):
                continue
            for n in r["names"]:
                if n == a:
                    return True
                t = _target_of(r)
                if n not in held:
                    if n != t:                      # a head not held: a row there the reader is owed (an unheld target may be elsewhere)
                        need = need if need is not None else n
                    continue
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        if need is not None:
            raise RR.Need(need)
        return False
    return in_past


def _scan(rows, key, place, key_state="live"):
    at = [r for r in rows if not RR.binds(r, key) or r.get("place") == place or "placement_unread" in MUT]
    return RR.scan(at, key, _placed_past(rows, key, place) if "placement_unread" not in MUT else None, _replaced_from_elsewhere(rows, key, place))


def at_placement(rows, key=N, place=None, key_state="live"):
    """The route in force at one placement: ("in_force", id), ("contested", ids), ("undecided", row), ("none",). A revocation of the key ends its route at every placement
    (`key_state` revoked); a key whose records lapsed has none. An eviction that has landed ends each route row of the occurrence that does not have it in its past, at every placement
    (route_row.scan reads it over the rows there)."""
    if key_state == "revoked" and "revoked_unread" in MUT:       # MUTATION revoked_unread: a revocation of the key ends no route
        key_state = "live"
    if key_state != "live":
        return ("none",)
    need, left, _, _ = _scan(rows, key, place, key_state)
    if need is not None:
        return ("undecided", need)
    if len(left) > 1 and "contest_least" not in MUT:
        return ("contested", sorted(left))
    if left:
        return ("in_force", min(left))
    return ("none",)


def _order(cands):
    if "order_by_id" in MUT:
        return sorted(cands, key=lambda c: (c["ids"], c["dest"]))
    return sorted(cands, key=lambda c: (-c["at"], repr(c["dest"]), repr(c["beside"])))


def _group(rows, ids):
    """Rows that state one destination and the same keys beside it are one candidate; its instant is the latest of its rows."""
    by = {r["id"]: r for r in rows}
    groups = {}
    for i in ids:
        r = by[i]
        k = (r["dest"], tuple(sorted(r["beside"])))
        if "same_dest_two" in MUT:
            k += (i,)
        groups.setdefault(k, []).append(i)
    return _order([{"dest": k[0], "beside": k[1], "ids": sorted(v), "at": max(by[i]["at"] for i in v)} for k, v in groups.items()])


def candidates(rows, key=N, key_state="live", pinned=None):
    """A reader's candidates for the node: the routes in force at the placements whose rows it holds, ordered by the latest stated instant (the order decides only which is tried
    first). A seated serve node's route is the binding the bundle names, from no placement (`pinned`): one candidate. An undecided or contested placement holds back no other
    (MUTATION undecided_blocks_all). The host's loop (stop after four, begin again with those not tried) is not here."""
    if pinned is not None:
        a = RR.answer(rows, key=key, key_state=key_state, pinned=pinned)
        return _group(rows, [a[1]]) if a[0] == "pinned" and a[1] in {r["id"] for r in rows} else []
    ids, blocked = [], False
    for p in placements(rows, key):
        a = at_placement(rows, key, p, key_state)
        if a[0] == "in_force":
            ids.append(a[1])
        elif a[0] in ("undecided", "contested"):
            blocked = True
    if blocked and "undecided_blocks_all" in MUT:
        return []
    return _group(rows, ids)


def may_try(rows, key=N, key_state="live", pinned=None):
    """Where the reader has no route for the node because a route at some placement is undecided or contested (and none is in force at any): the rows it MAY still dial, under their
    own name (never "in force"): at each such placement the rows it does not know to be replaced, left out where a held eviction may end them, in the order of `candidates`. Nothing where a
    route is in force somewhere (MUTATION may_try_while_in_force), where the key is revoked or lapsed, and nothing for a seated serve node."""
    if pinned is not None or key_state != "live":
        return []
    if candidates(rows, key, key_state) and "may_try_while_in_force" not in MUT:
        return []
    ids = []
    for p in placements(rows, key):
        a = at_placement(rows, key, p, key_state)
        if a[0] not in ("undecided", "contested") and "may_try_all" not in MUT:
            continue
        _, _, status, maybe = _scan(rows, key, p, key_state)
        for i, st in status.items():
            ok = st[0] in ("left", "unknown") or (st[0] == "replaced" and "may_try_replaced" in MUT) or (st[0] == "maybe" and "may_try_evicted" in MUT)
            if "may_try_evicted" not in MUT and i in maybe:
                ok = False
            if ok and st[0] != "gone":
                ids.append(i)
    return _group(rows, ids)
