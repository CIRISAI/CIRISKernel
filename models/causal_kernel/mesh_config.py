#!/usr/bin/env python3
"""Mesh configuration: emergency relief and lasting settings (MESH_CONFIG.md; CC 4.2.1 rules (1) to (3), "Keys and values"). One reading, `setting`,
over the rows held, the roots the node's owner accepted, and the facts the host supplies. It reads no clock: `now` is the host's, in the unit of
`valid_until`.

lineages   {root: (World, accepted)}: each root's bundles (accord_halt.World: rosters, tips in force, holder identity), and whether an acceptance
           edge this node reads accepts the root
rows       {id: (root, form, key, value, signer, heads, voices, asserted_at, valid_until, target)}; form "durable" | "emergency" | "withdrawal";
           a durable row has `voices` (the keys whose statements are held) and no signer, and may name a `target` durable row it replaces; a
           withdrawal has `voices` and a `target` and no value; an emergency row has `signer` (one holder) and a `valid_until`
registry   REGISTRY: {key: (min, max, owner_default, more_flow)}; None marks a cell the text leaves unstated
owner      {key: the node owner's default} where the owner set one; else the registry's
consumes   the keys this node holds a consumer processor for"""
import accord_halt as H

MUT = set()

# the closed key registry: CC 4.2.1 rule (2), constitution/mesh_config_keys.tsv at rc26. (min, max, owner_default, more_flow)
REGISTRY = {
    "antientropy.round_secs": (1, 86400, 60, "lower"),
    "antientropy.page_limit": (1, 10000, 500, "higher"),
    "feature.trace_replication": (0, 1, 1, "higher"),
    "feature.av_streams": (0, 1, 1, "higher"),
    "load.ceiling": (1, 4096, 64, "higher"),
    "backpressure.summary_only": (0, 1, 0, "lower"),
    "redundancy.target_holders": (1, 4096, None, "higher"),
    "redundancy.min_viable_holders": (1, 4096, None, "higher"),
    "shaping.rho": (1, 100, 50, "higher"),
    "shaping.window_secs": (1, 86400, 600, "higher"),
    "onion.cap_factor": (1, None, 2, "higher"),
    "onion.mix_mean_delay_ms": (0, 60000, 2000, "lower"),
}
TTL_MS = 259200 * 1000       # mesh_config_emergency_ttl_secs, 72 h
ROOT, FORM, KEY, VALUE, SIGNER, HEADS, VOICES, ASSERTED, UNTIL, TARGET = range(10)


def admission(r):
    """Whether the door keeps the row: a key outside the closed registry is refused (rule (2)); any other well-formed row is kept."""
    return "refused" if r[KEY] not in REGISTRY and "unknown_key_kept" not in MUT else "kept"


def default_of(key, owner):
    """The node owner's default for the key: the owner's own where set, else the registry's. None where neither states one."""
    d = owner.get(key, REGISTRY[key][2])
    return d


def no_more_flow(key, value, default):
    """A value lets no more flow than the default (rule (1)). Where the default is unstated, nothing can be compared: no."""
    if default is None: return "expand_unread" in MUT
    if "expand_unread" in MUT: return True
    more = REGISTRY[key][3]
    return value <= default if more == "higher" else value >= default


def in_range(key, value):
    lo, hi = REGISTRY[key][:2]
    return (lo is None or value >= lo) and (hi is None or value <= hi)


def wellformed_relief(r):
    """An emergency row states a `valid_until` later than its `asserted_at` and at most 72 h after it."""
    u = r[UNTIL]
    if u is None: return False
    if "ttl_unread" in MUT: return True
    return r[ASSERTED] < u <= r[ASSERTED] + TTL_MS


def states(lineages, rows, now, owner):
    """Each row's state at this node: "stands", or the reason it concludes nothing (or is refused). The host passes `now`; the rule that a holder's
    relief on a key, while the same holder's earlier relief there was in force, concludes nothing is read in the order of `asserted_at`."""
    out = {}
    for r in sorted(rows, key=lambda r: (rows[r][ASSERTED], r)):
        out[r] = _state(lineages, rows, r, now, owner, out)
    return ended(rows, out)


def ended(rows, st):
    """M10: a lasting row that a withdrawal, or a lasting row that names it as its target, ends, where that row stands by its own count. The target is a
    lasting row of the same root and key. An end once counted is not undone by a later row that ends the row that ended it."""
    out = dict(st)
    for r, row in rows.items():
        if st[r] != "stands" or row[TARGET] is None: continue
        if row[FORM] == "withdrawal" and "withdrawal_unread" in MUT: continue
        if row[FORM] == "durable" and "replace_unread" in MUT: continue
        t = rows.get(row[TARGET])
        if t is None or t[FORM] != "durable" and "target_any_form" not in MUT: continue
        if "target_any_key" not in MUT and (t[ROOT], t[KEY]) != (row[ROOT], row[KEY]): continue
        if out[row[TARGET]] == "stands": out[row[TARGET]] = "ended"
    return out


def _state(lineages, rows, r, now, owner, done):
    row = rows[r]
    if admission(row) == "refused": return "refused"
    if row[KEY] not in REGISTRY: return "stands"      # only where the break keeps a row the door refuses
    root, (w, accepted) = row[ROOT], lineages[row[ROOT]]
    if not accepted and "edge_unread" not in MUT: return "unaccepted"
    key = row[KEY]
    if row[FORM] != "withdrawal":
        if not in_range(key, row[VALUE]) and "range_unread" not in MUT: return "out_of_range"
        if not no_more_flow(key, row[VALUE], default_of(key, owner)): return "expands"
    if row[FORM] in ("durable", "withdrawal"):
        if any(b not in w.rosters for b in row[HEADS]): return "waits"
        if set(row[HEADS]) != set(w.tips) and "head_unread" not in MUT: return "replaced"
        at = any if "one_tip" in MUT else all
        if row[FORM] == "withdrawal" and "withdraw_one_voice" in MUT: return "stands" if row[VOICES] else "short"
        if not at(H.majority(w, b, row[VOICES]) for b in w.tips): return "short"
        return "stands"
    # emergency relief: one holder's row
    if any(b not in w.rosters for b in row[HEADS]) and "head_unread_relief" not in MUT: return "waits"
    if "head_unread_relief" not in MUT and not set(row[HEADS]) & set(w.tips): return "replaced"
    at_heads = w.tips if "head_signer_unread" in MUT else [b for b in row[HEADS] if b in w.tips]
    if not any(row[SIGNER] in w.rosters[b] for b in at_heads) and "stranger_relieves" not in MUT: return "not_holder"
    if not wellformed_relief(row): return "ill_formed"
    who = (lambda k: k) if "by_key_holder" in MUT else w.ident
    me = who(row[SIGNER])
    for q, e in rows.items():
        if q == r or e[FORM] != "emergency" or e[ROOT] != root or e[KEY] != key: continue
        if "other_holder_blocks" not in MUT and who(e[SIGNER]) != me: continue
        earlier = e[ASSERTED] <= row[ASSERTED] if "tie_blocks" in MUT else e[ASSERTED] < row[ASSERTED]
        if not earlier: continue
        if "void_in_force" not in MUT and done.get(q) not in ("stands", "expired"): continue
        if "void_in_force" in MUT and q not in done: continue
        if row[ASSERTED] < e[UNTIL] or "window_unread" in MUT: return "relieved_already"
    if now >= row[UNTIL] and "no_expiry" not in MUT: return "expired"
    return "stands"


def setting(lineages, rows, now, key, owner, consumes):
    """What stands at this node for the key: (value, taken). The most restrictive of the rows that stand, across the roots; the owner's default
    where none stands. `taken` is False where the node holds no consumer for the key (rule (2): it must not report the relief as taken)."""
    st = states(lineages, rows, now, owner)
    d = default_of(key, owner)
    vals = [rows[r][VALUE] for r in rows if st[r] == "stands" and rows[r][KEY] == key and rows[r][FORM] != "withdrawal"]
    if not vals: return (d, False)
    more = REGISTRY[key][3]
    pick = (max if more == "higher" else min) if "least_restrictive" in MUT else (min if more == "higher" else max)
    v = vals[0] if "first_wins" in MUT else pick(vals)
    taken = key in consumes or "unconsumed_taken" in MUT
    if not taken and "unconsumed_applied" not in MUT: return (d, False)
    return (v, taken)
