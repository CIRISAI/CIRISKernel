"""
session_claim.py: the session claim, `session:claim:v1` (CC 3.1.3.1, final text), as a pure model.

The rule (final; quoted where the model leans on the words):

  Composition: the holder is "the earliest place ... A claim's place is its `claimed_at`, and a renewal keeps the
  place of the claim it renews." The holder at t is the live row with the minimum (place, signer), signer in string
  order; none if no live row.
  Rows: `id`, `signer`, `claimed_at`, `valid_until` (integers, seconds), optional `held_since`, optional `supersedes`
  (the id of the row it renews; a reader holds that row, or its stub, before this row concludes).
  Bound (from the row alone): valid_until - claimed_at <= 86400 and valid_until > claimed_at; else concludes nothing.
  Fresh claim: no held_since, no supersedes. Place = its own claimed_at.
  Renewal: "A row that carries `held_since` keeps that place or concludes nothing, `session_renewal_mismatch`. A
  claimant whose lease lapsed signs a fresh claim with no `held_since`." It keeps the place only where ALL hold:
  (a) same signer as the renewed row; (b) its claimed_at < the renewed row's valid_until; (c) its held_since is the
  renewed row's held_since, or that row's claimed_at where it carries none. Any of (a), (b), (c) failing concludes
  nothing and records the reason token `session_renewal_mismatch`. The renewed row must itself have concluded. A
  row with held_since and no supersedes, or supersedes and no held_since, concludes nothing, `session_renewal_mismatch`
  ("A row that carries `supersedes` without `held_since`, or `held_since` without `supersedes`, concludes nothing").
  "So does a row that supersedes a row which concluded nothing."
  "A reader drops only a claim row that concluded." "A stub is never dropped." 
  F1: "A superseded row stays live until its successor's `claimed_at`, never before." Row r is live at t iff
  claimed_at <= t < valid_until and no concluded renewal s of r (keeping a place) has s.claimed_at <= t.
  F5, F2: "A reader checks one hop. It drops a claim row only once that row has expired and no row superseding it is
  live, and it drops the oldest row of a chain first." Purge at the reader's t needs t >= valid_until, no held row
  superseding it live at t, and no held predecessor (the row's `supersedes` is not a held row).
  F3: "A dropped claim row leaves a stub of its id, its signer, `claimed_at`, `held_since` and `valid_until`, so a
  late renewal of it is judged as it would be where the row is held." A stub is the concluded predecessor for the
  one-hop check; a stub is never live and never a holder. Only concluded rows are purged (the text is silent on
  rows that concluded nothing; see the report).

A Reader holds rows, stubs, the conclusions drawn (id -> (kind, place); kind "fresh" or "renew"; monotone, kept
past a purge) and the mismatch reasons (id -> token). The place of a renewal is its own `held_since`; no chain is
walked.

PLANTS (MUT, a set of names; each skips or inverts one clause):
    same_signer_unread     skip (a)
    gap_unread             skip (b)
    held_since_unread      skip (c): trust the row's held_since
    bound_unread           skip the 86400 s bound (valid_until > claimed_at is still read)
    superseded_still_live  a superseded row stays live
    tie_by_highest         a tie in place goes to the highest signer
    chain_form             place = claimed_at of the first row of the chain, walking `supersedes` over HELD rows
    retroactive_supersede  (F1) a concluded renewal ends its predecessor at every instant, not from its claimed_at
    purge_any_order        (F2) a row may be dropped with a held predecessor (newest first)
    purge_no_stub          (F3) a dropped row leaves no stub
    purge_before_expiry    (F5) a row may be dropped whenever it is not live (before it begins, or superseded)
"""
MUT = set()
MAX_SPAN = 86400
MISMATCH = "session_renewal_mismatch"


def row(i, signer, claimed_at, valid_until, held_since=None, supersedes=None):
    r = {"id": i, "signer": signer, "claimed_at": claimed_at, "valid_until": valid_until}
    if held_since is not None: r["held_since"] = held_since
    if supersedes is not None: r["supersedes"] = supersedes
    return r


def bound_ok(r):
    if r["valid_until"] <= r["claimed_at"]: return False
    return "bound_unread" in MUT or r["valid_until"] - r["claimed_at"] <= MAX_SPAN


def stub_of(r):
    return {k: r.get(k) for k in ("id", "signer", "claimed_at", "held_since", "valid_until")}


class Reader:
    def __init__(self):
        self.held = {}          # id -> row
        self.stubs = {}         # id -> stub of a dropped row
        self.concluded = {}     # id -> (kind, place); monotone, kept past a purge
        self.reasons = {}       # id -> MISMATCH, for a renewal failing (a), (b) or (c)

    def copy(self):
        o = Reader()
        o.held, o.stubs = dict(self.held), dict(self.stubs)
        o.concluded, o.reasons = dict(self.concluded), dict(self.reasons)
        return o

    def _try(self, r):
        """(kind, place) the row concludes at this reader now, MISMATCH, or None (nothing, or waiting)."""
        if not bound_ok(r): return None
        hs, sup = r.get("held_since"), r.get("supersedes")
        if hs is None and sup is None: return "fresh", r["claimed_at"]
        if hs is None or sup is None: return MISMATCH                  # half a renewal (CC 3.1.3.1)
        p = self.held.get(sup) or self.stubs.get(sup)
        if p is not None and sup not in self.concluded and (sup in self.reasons or not bound_ok(p)):
            return MISMATCH                     # it supersedes a row which concluded nothing (CC 3.1.3.1)
        if p is None or sup not in self.concluded: return None          # absent or unconcluded: waits
        a = "same_signer_unread" in MUT or r["signer"] == p["signer"]
        b = "gap_unread" in MUT or r["claimed_at"] < p["valid_until"]
        pc = p.get("held_since")
        c = "held_since_unread" in MUT or hs == (p["claimed_at"] if pc is None else pc)
        if a and b and c: return "renew", hs
        return MISMATCH

    def receive(self, r):
        self.held[r["id"]] = r
        more = True
        while more:
            more = False
            for i in sorted(self.held):
                if i in self.concluded or i in self.reasons: continue
                got = self._try(self.held[i])
                if got == MISMATCH: self.reasons[i] = MISMATCH
                elif got: self.concluded[i] = got; more = True

    def superseded(self, i, t):
        retro = "retroactive_supersede" in MUT
        return any(self.concluded.get(j, ("",))[0] == "renew" and r.get("supersedes") == i
                   and (retro or r["claimed_at"] <= t) for j, r in self.held.items())

    def live(self, i, t):
        r = self.held.get(i)
        if r is None or i not in self.concluded: return False
        if not r["claimed_at"] <= t < r["valid_until"]: return False
        return "superseded_still_live" in MUT or not self.superseded(i, t)

    def place(self, i):
        kind, place = self.concluded[i]
        if "chain_form" in MUT and kind == "renew":
            r = self.held[i]
            while r.get("supersedes") in self.held: r = self.held[r["supersedes"]]
            return r["claimed_at"]
        return place

    def holder(self, t):
        """The signer holding at t (min by (place, signer)), or None. Stubs are never live."""
        live = [(self.place(i), self.held[i]["signer"]) for i in self.held if self.live(i, t)]
        if not live: return None
        best = min(p for p, _ in live)
        sig = [s for p, s in live if p == best]
        return max(sig) if "tie_by_highest" in MUT else min(sig)

    def purgeable(self, i, t):
        """May the reader drop row i at its t: concluded, expired, no superseding row live, oldest of its chain."""
        if i not in self.held or i not in self.concluded: return False
        r = self.held[i]
        if "purge_before_expiry" in MUT:
            if self.live(i, t): return False
        elif t < r["valid_until"]: return False
        if any(x.get("supersedes") == i and self.live(j, t) for j, x in self.held.items()): return False
        return "purge_any_order" in MUT or r.get("supersedes") not in self.held

    def purge(self, i, t):
        if not self.purgeable(i, t): raise ValueError("not purgeable: %s at %s" % (i, t))
        r = self.held.pop(i)
        if "purge_no_stub" not in MUT: self.stubs[i] = stub_of(r)


def reader_of(rows):
    rd = Reader()
    for r in rows: rd.receive(r)
    return rd
