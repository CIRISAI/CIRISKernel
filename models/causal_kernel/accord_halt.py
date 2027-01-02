#!/usr/bin/env python3
"""The life of a halt (ACCORD_HALT.md H1 to H11; CC 4.2.1, 4.2.1.1, 4.2.1.3). One reading, `read`, over the rows held and the facts the node
recorded; it reads no clock and no arrival order.

rows       halts {id: signer}; lifecycle rows {id: (kind, halt, heads, voices)} with kind "confirmed" | "active", `heads` the bundles it is counted
           over, `voices` the keys whose statements are held
rosters    {bundle: the live holder keys it seats}; tips: the bundles in force at the reader; ident: a key's holder (a rotated key's own)
Facts      what the node recorded, and nothing else about the past:
  edge     {halt: held a live acceptance edge when the row was admitted}; unstated: it did
  latch    {halt: (elapsed since the latch, the fuse in force at the latch)}: the halt latched here. An elapsed not known is 0
  counted  {lifecycle row: the elapsed time of its halt when it was first counted}: once counted it stays counted; not known is 0"""

MUT = set()


class Facts:
    def __init__(self, edge=None, latch=None, counted=None):
        self.edge, self.latch, self.counted = dict(edge or {}), dict(latch or {}), dict(counted or {})


class World:
    def __init__(self, halts, life, rosters, tips, fuse=3, ident=None):
        self.halts, self.life, self.rosters, self.tips = halts, life, rosters, tuple(tips)
        # the charter's fuse: one number, or one for each bundle; where the bundles in force differ the longer is taken (Q7)
        self.fuse = (min if "shorter_fuse" in MUT else max)(fuse[b] for b in self.tips) if isinstance(fuse, dict) else fuse
        self.ident = (lambda k: (ident or {}).get(k, k))

    def holders(self, b):
        return {self.ident(k) for k in self.rosters[b]}


def majority(w, b, voices):
    """A strict majority of the holders bundle b seats, one voice a holder, and never fewer than two where it seats two (the root's floor)."""
    if "by_key" in MUT:
        hs, vs = set(w.rosters[b]), {k for k in voices if w.ident(k) in w.holders(b)}
    else:
        # a key counts where some bundle in force seats it: a key its holder has left everywhere is no voice
        hs = w.holders(b); vs = {w.ident(k) for k in voices if any(k in w.rosters[t] for t in w.tips)} & hs
    if "one_voice" in MUT: return bool(vs)
    return 2 * len(vs) > len(hs) and len(vs) >= min(2, len(hs))


def count_now(w, l):
    """A lifecycle row now: "counted", "short" (more statements wanted), "waits" (a bundle it names is not held) or "replaced" (it names bundles that
    are not the ones in force here). H6, H7: counted at every bundle in force."""
    _kind, _halt, heads, voices = w.life[l]
    if any(b not in w.rosters for b in heads): return "waits"
    if "head_unread" not in MUT and set(heads) != set(w.tips): return "replaced"
    at = any if "one_tip" in MUT else all
    return "counted" if at(majority(w, b, voices) for b in w.tips) else "short"


def names(w, l, h):
    return "any_target" in MUT or w.life[l][1] == h


def life_of(w, f, h, kind):
    """The elapsed times at which rows of `kind` naming halt h were counted (those kept, and those that count now)."""
    out = []
    now = f.latch.get(h, (0, 0))[0]
    for l in w.life:
        if w.life[l][0] != kind or not names(w, l, h): continue
        if l in f.counted and "recount" not in MUT: out.append(f.counted[l])
        elif count_now(w, l) == "counted": out.append(now)
    return out


def signer_holds(w, h):
    k = w.halts[h]
    return (all if "every_tip_fires" in MUT else any)(k in w.rosters[b] for b in w.tips)


def halt(w, f, h):
    """One halt: ("unreached",) ("waits",) ("latch",) ("stands", time left or None where confirmed) ("lapsed",) ("resumed",)."""
    if life_of(w, f, h, "active") and not ("resumption_held_unread" in MUT and h not in f.latch): return ("resumed",)
    if h not in f.latch:
        if f.edge.get(h, "edge_unstated_free" not in MUT) is False: return ("unreached",)
        if signer_holds(w, h) or "stranger_fires" in MUT: return ("latch",)
        return ("waits",)
    elapsed, fuse = f.latch[h]
    if "removed_unlatches" in MUT and not signer_holds(w, h): return ("waits",)
    if any(t < fuse or "late_confirms" in MUT for t in life_of(w, f, h, "confirmed")): return ("stands", None)
    if elapsed >= fuse: return ("lapsed",)
    return ("stands", fuse - elapsed)


def paused(w, f):
    """The act gate's question: the halts that stand, or are to latch now. Paused while there is one."""
    on = [h for h in sorted(w.halts) if halt(w, f, h)[0] in ("stands", "latch")]
    return tuple(on[:1] if "one_latch" in MUT and any(h in f.latch for h in on) else on)


def admission_why(state):
    """The act gate's question for one halt's state word, with the reason: `admission_halted` where the halt stands or is to latch now (the
    word `paused` reads), else None (CC 2.7.11: "the halt is latched" refuses the effect of an admitted unit)."""
    return "admission_halted" if state[0] in ("stands", "latch") else None


def record(w, f):
    """What a node writes down after each row or bundle it admits, from the kernel's own answers: the latches, and the rows counted. In a fixed point:
    a halt's latch first, so a row counted beside it is counted at that halt's time."""
    for h in w.halts:
        if halt(w, f, h) == ("latch",) and not ("one_latch" in MUT and any(halt(w, f, j)[0] == "stands" for j in f.latch if j != h)):
            f.latch[h] = (0, w.fuse)
    for l in w.life:
        if l not in f.counted and count_now(w, l) == "counted":
            f.counted[l] = f.latch.get(w.life[l][1], (0, 0))[0]
    return f


def tick(f, n=1):
    f.latch = {h: (e + n, fuse) for h, (e, fuse) in f.latch.items()}
    return f


# --- the notify and the drill (ACCORD_HALT.md H12, H13) -------------------------------------------------------------------------------------------
# invocation rows: {row id: (kind, signer key, invocation_id, nonce, valid_until, asserted_at)}: every fact is the row's own (CC 4.2.1.1 at rc26); no
# order of admission and no admission instant is read, so the answer is the same in every order a node holds the rows.
KIND, KEY, INV, NONCE, UNTIL, AT = range(6)


def replayed(rows):
    """H12 (CC 4.2.1.1, rc26): the ids of the notify and drill rows that are a second row. The row already held is one that the SAME KEY signed: another
    holder's row with the same id or nonce is a row of its own. Of two such rows the second is the one with the later `asserted_at`, and at a tie the one with
    the greater row id. It is a second row only where its `asserted_at` is before the other's `valid_until`. A row that is itself a second row opens no window.
    Before the re-pin the rule read any signer and the place of admission."""
    out, kept = set(), []
    for r in sorted(rows, key=(lambda r: r) if "order_by_id" in MUT else (lambda r: (rows[r][AT], _desc(r) if "tie_lesser_id" in MUT else r))):
        row = rows[r]
        if row[KIND] in ("notify", "drill") or "replay_halts" in MUT:
            def same(e):
                if "replay_any_kind" not in MUT and e[KIND] != row[KIND]: return False
                if "replay_any_key" in MUT: pass
                elif e[KEY] != row[KEY]: return False
                if "replay_id_only" in MUT: return e[INV] == row[INV]
                if "replay_nonce_only" in MUT: return e[NONCE] == row[NONCE]
                return e[INV] == row[INV] or e[NONCE] == row[NONCE]
            until = lambda e: (row if "second_window" in MUT else e)[UNTIL]
            if any(same(e) and ((row[AT] <= until(e) if "until_inclusive" in MUT else row[AT] < until(e)) or "replay_forever" in MUT) for e in kept):
                out.add(r)
                if "replay_chain" not in MUT: continue
        kept.append(row)
    return out


def _desc(r):
    """The id ordered the other way round (the planted tie that goes to the lesser id)."""
    return tuple(-ord(c) for c in r)


def drill_less(w, rows):
    """H13: the holders of the bundles in force that have no drill of their own key held, sorted. A drill counts for the holder whose key some bundle in
    force seats and signed it; a second row (H12), a notify and a key no bundle in force seats count for nobody."""
    gone = replayed(rows)     # no planted break reads it: a second row is of the same key as a kept one of the same kind, so it adds no holder (CC 4.2.1.1, rc26)
    bs = list(w.rosters) if "removed_holder_owes" in MUT else (w.tips[:1] if "one_tip_drill" in MUT else w.tips)
    ident = (lambda k: k) if "by_key_drill" in MUT else w.ident
    owed = {ident(k) for b in bs for k in w.rosters[b]}
    done = set()
    for r, row in rows.items():
        if r in gone or not (row[KIND] == "drill" or ("notify_counts" in MUT and row[KIND] == "notify")): continue
        if "left_key_counts" in MUT or any(row[KEY] in w.rosters[b] for b in bs):
            done.add(ident(row[KEY]))
    if "any_drill_clears" in MUT and done: return []
    return sorted(owed - done)
