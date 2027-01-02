#!/usr/bin/env python3
"""A Commit of a leaf that has ended (MLS_ENDED_LEAF.md E1 to E10; CC 5.1; CIRISKernel#172), read over the readings of mls.py.

The verdict of a Commit: ("stands",), ("no",), ("wait", id) a row not held, ("unrealised", (ends)) held ends that no standing Commit realises.

Planted breaks (MUT), each must fail check_mls_ended.py:
    off                 the ends are not read (as shipped up to 0.16.0)
    no_past             an end in the Commit's own past makes it stale too: the one who came back never commits
    no_clean            a stale Commit realises the end of another leaf
    strike_all          a stale Commit falls though nobody has realised the end
    per_row             settled asks a realiser of every end the Commit lacks
    any_group           a Commit of another group of the room (a call) realises the end here
    seat_end_unread, device_end_unread, vouch_end_unread    that kind of end is no end
    other_room_end      a withdrawal of the device's vouch for another room is an end here
    own_end_named       a Commit that has its own sender's end in its past, and no return after it, stands
    built_on_own_end    what is built on such a Commit stands
    waiting_heads       a waiting Commit is a head
    waiting_spends      a waiting Commit spends
    starts_unread       a reader's starts are found without the ends (E9)
    start_line_read_on  the line of a reader's start is read on below the start"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mls as M  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()
_MEMO = {}


def _once(S, key, f):
    """A reading of mls.py or seat.py over S, found once: none of the planted breaks here changes it. S is kept, so its id is not used again."""
    k = (id(S),) + key
    if k not in _MEMO: _MEMO[k] = (S, f())
    return _MEMO[k][1]


def ends_of_leaf(S, room, commit):
    """E1: the ids of the held ends of the leaf that sent `commit`."""
    d, out = S.by[commit]["signer"], set()
    m = _once(S, ("voice", commit), lambda: ST.voice_at(S, commit, d)) or d
    if "seat_end_unread" not in MUT:
        out |= {i for i, ch in _once(S, ("changes", room), lambda: ST.roster_changes(ST.Seats(S), room)) if ch[0] in ("removal", "resignation", "both") and {m, d} & set(ch[2])}
    if "device_end_unread" not in MUT:
        out |= {e["id"] for e in _once(S, ("key", d), lambda: list(ST.key_evictions(S, d)) + ST.key_revocations(S, d))}
    if "vouch_end_unread" not in MUT:
        for v in S.Cs:
            if v["kind"] == "leaf_vouch" and v["signer"] == d and (v.get("room") == room or "other_room_end" in MUT):
                out |= {w["id"] for w in S.Cs if w["kind"] == "leaf_withdraw" and w.get("target") == v["id"] and M._withdrawn(S, v, {w["id"]})}
    return frozenset(out)


def sender_ended(S, room, commit):
    """E2b: the Commit's own past ends its sender's leaf, and no return after that end is there: the leaf is none that may be in a tree read at that past."""
    if "own_end_named" in MUT or not ends_of_leaf(S, room, commit) & S.anc[commit]: return False

    def leaves():
        sub = M._sub(S, commit)
        return M._live(sub, room, ST.live_roster(sub, room), S.by[commit].get("asserted_at"), V=S, commit=True)
    return S.by[commit]["signer"] not in _once(S, ("leaves", room, commit), leaves)


class Ended:
    """The group of one Commit, read once. `base`: what stands by the other rules (mls._Stands, or mls._StandsFrom for a reader with a start)."""

    def __init__(self, S, room, base):
        self.S, self.room, self.base, self._g = S, room, base, {}

    def group(self, i):
        """The room, gen and call of a Commit (E3)."""
        r = self.S.by[i]
        h = [self.S.by[x] for x in r.get("head") or () if x in self.S.by]
        return (tuple(sorted({x.get("obj") or x["id"] for x in h})), (r.get("mls") or {}).get("gen"), None if "any_group" in MUT else r.get("call"))

    def names(self, i):
        """The Commits it names that its line is read through; none at a start (E9)."""
        only = getattr(self.base, "only_start", None)
        return [] if only and only(i) and "start_line_read_on" not in MUT else [n for n in M._names(self.S.by[i]) if n in self.S.by]

    def line(self, i):
        out, todo = set(), [i]
        while todo:
            x = todo.pop()
            if x in out: continue
            out.add(x); todo += self.names(x)
        return out

    def read(self, i):
        g = self.group(i)
        if g not in self._g: self._g[g] = self._read(g)
        return self._g[g]

    def _read(self, g):
        """-> (kept Commits, {waiting Commit: the ends}). E7: from every Commit that stands by the other rules, down."""
        S = self.S
        St = {q["id"] for q in S.Cs if q["kind"] == "commit" and self.group(q["id"]) == g and self.base.stands(q["id"]) is True}
        if "off" in MUT: return St, {}
        own = {i for i in St if sender_ended(S, self.room, i)}
        St = {i for i in St if not (self.line(i) & own if "built_on_own_end" not in MUT else i in own)}
        past = lambda i: S.anc[i]
        lacks = {i: frozenset(e for e in ends_of_leaf(S, self.room, i) if "no_past" in MUT or e not in past(i)) for i in St}
        realises = {i: frozenset(e for q in St for e in lacks[q] if e in past(i)) if not lacks[i] or "no_clean" in MUT else frozenset() for i in St}
        done = frozenset().union(*realises.values()) if St else frozenset()
        if "strike_all" in MUT: done = frozenset().union(*lacks.values()) if St else frozenset()
        line, keep = {i: self.line(i) for i in St}, set(St)
        while True:
            def settled(i):
                over = lambda e: any(e in realises[r] and i in line[r] for r in keep)
                return all(map(over, lacks[i] & done)) if "per_row" in MUT else any(map(over, lacks[i]))
            nxt = {i for i in keep if all(n in keep for n in self.names(i)) and (not lacks[i] & done or settled(i))}
            if nxt == keep: break
            keep = nxt
        open_ = {i: lacks[i] - done if "per_row" in MUT else (lacks[i] if not lacks[i] & done else frozenset()) for i in keep}
        waits = {i: frozenset().union(*(open_[x] for x in line[i])) for i in keep}
        return keep, {i: w for i, w in waits.items() if w}

    def stands(self, i):
        """The verdict as mls.py says one: True, False, ("wait", id). A Commit that waits for an end does not stand (yet)."""
        v = self.verdict(i)
        return v if v[0] == "wait" else v[0] == "stands"

    def verdict(self, i):
        b = self.base.stands(i)
        if b is not True: return tuple(b) if isinstance(b, tuple) else ("no",)      # E8
        keep, waits = self.read(i)
        if i not in keep: return ("no",)
        return ("unrealised", tuple(sorted(waits[i]))) if i in waits else ("stands",)


def reader(S, room, me=None):
    return Ended(S, room, _once(S, ("base", room, me, "starts_unread" in MUT), lambda: M._Stands(S, room) if me is None else M._StandsFrom(S, room, me, None if "starts_unread" in MUT else Ended)))


def welcome_starts(S, room, me): return M.welcome_starts(S, room, me, Ended)


def branch_standing(S, room, commit, me=None): return reader(S, room, me).verdict(commit)


def heads(S, room, commits, me=None):
    """-> (the heads, as mls.commit_head says them over what stands; the tips of the lines that wait)."""
    E = reader(S, room, me)
    v = {i: E.verdict(i) for i in commits}
    word = {"stands": True, "no": False, "unrealised": True if "waiting_heads" in MUT else False}
    h = M._head(S, commits, lambda i: v[i] if v[i][0] == "wait" else word[v[i][0]], getattr(E.base, "only_start", lambda i: False))
    kept = [i for i in v if v[i][0] in ("stands", "unrealised")]
    named = {n for i in kept for n in E.names(i)}
    return h, tuple(sorted(i for i in kept if v[i][0] == "unrealised" and i not in named))


def spent_by(S, room, commits, package):
    """mls.key_package_spent_by over what stands here (E6)."""
    E, ok = reader(S, room), ("stands", "unrealised") if "waiting_spends" in MUT else ("stands",)
    return [i for i in M.key_package_spent_by(S, room, commits, package) if E.verdict(i)[0] in ok]
