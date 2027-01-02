"""
held_answer.py: "is this row kept", for one row over the rows a host has stored (rust `held::kept_of`; HELD.md; CC 2.7.3).

A row is kept where every parent it names is stored and kept, all the way back (layer 1, causal_kernel.kept). This is that answer for a host that
keeps no bit of its own: it walks parents only (window.parents_of, the one reading of which names are parents), reads each stored row once, and stops
past a bound.

    kept_of(row, lookup, bound) -> ("kept",) | ("waits", id) | ("bound",)

`lookup(id)` gives the stored row with that id, or None. `waits` names the least id, at any depth, that a row of the walk names as a parent and the
host has not stored. Rows that name each other in a ring are never kept (ids are digests, so no stored rows do): where no id is lacking, `waits` names
the least id of the rows of the walk that are not kept. `bound`: the walk would read more than `bound` stored rows; the host waits and says nothing
of the row. Cost: one lookup for each id in the row's past, once each.

Planted breaks (MUT), each must change a case of check_held_answer.py:
    one_step_only      only the row's own parents are read: a stored parent that itself lacks a row is taken as kept
    every_name_walked  every name is walked, not the parents only
    first_lack         the first id found lacking is named, not the least
    bound_unread       the bound is not read
    ring_kept          a row in a ring of names is kept
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import window as WN  # noqa: E402

MUT = set()


def kept_of(row, lookup, bound):
    names_of = (lambda r: r["names"]) if "every_name_walked" in MUT else WN.parents_of
    seen, lacking, first = {}, set(), []          # seen: id -> the parents of each stored row read (the asked row under its own id)
    seen[row["id"]] = tuple(dict.fromkeys(names_of(row)))
    todo, read = list(seen[row["id"]]), 0
    while todo:
        n = todo.pop()
        if n in seen or n in lacking:
            continue
        r = lookup(n)
        if r is None:
            lacking.add(n); first.append(n)
            continue
        read += 1
        if read > bound and "bound_unread" not in MUT:
            return ("bound",)
        seen[n] = tuple(dict.fromkeys(names_of(r)))
        if "one_step_only" not in MUT:
            todo.extend(seen[n])
    if lacking:
        return ("waits", first[0] if "first_lack" in MUT else min(lacking))
    # no id is lacking: the rows of the walk are kept unless they name each other in a ring (the least fixed point)
    kept, changed = set(), True
    while changed:
        changed = False
        for i, ps in seen.items():
            if i not in kept and all(p in kept for p in ps):
                kept.add(i); changed = True
    if row["id"] in kept or "ring_kept" in MUT:
        return ("kept",)
    return ("waits", min(i for i in seen if i not in kept))
