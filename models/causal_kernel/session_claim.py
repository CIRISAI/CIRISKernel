"""
session_claim.py: the session claim, `session:claim:v1` (CC 3.1.3.1, ruled 2026-12-13), as a pure model.

The rule, as relayed:

  Rows: each claim row has `id`, `signer` (the claiming occurrence key; "lowest" is string order), `claimed_at` and
  `valid_until` (integers, seconds), optional `held_since`, optional `supersedes` (the id of the row it supersedes;
  that row is in its causal past, so a reader holds it before this row concludes).
  Bound (from the row alone): valid_until - claimed_at <= 86400 and valid_until > claimed_at; otherwise the row
  concludes nothing.
  Fresh claim: no held_since, no supersedes. Place = its own claimed_at.
  Renewal: a row with `supersedes` naming a claim row. It keeps the place only where ALL hold: (a) its signer is the
  superseded row's signer; (b) its own claimed_at < the superseded row's valid_until; (c) its held_since is the
  superseded row's held_since, or that row's claimed_at where it carries none. It also requires the superseded row
  itself to have concluded (a valid claim or valid renewal). Then place = held_since. A renewal failing (a) or (c), or
  naming an unconcluded or absent predecessor, concludes nothing. Failing only (b): GAP_AS_FRESH (default False:
  concludes nothing; True: a fresh claim with place = its own claimed_at). A row with held_since and no supersedes, or
  supersedes and no held_since, concludes nothing.
  Liveness at instant t: a concluded row is live at t iff claimed_at <= t < valid_until and no concluded row that
  supersedes it (and keeps a place) is held. (A superseded row is no longer live itself; its successor carries the
  place.)
  Holder at t: among live rows, the minimum by (place, signer). None if no live row.
  Retention: a reader MAY drop a claim row once no live (at its t) row supersedes it AND it is not live itself. A
  reader's held set is the arrived rows minus the purged; a row whose `supersedes` names a row the reader no longer
  holds but had concluded keeps its conclusion (concluded is monotone). A row ARRIVING after its predecessor was
  purged, or never held, waits: a row concludes only when its predecessor is held and concluded at that reader.

A Reader holds rows and the conclusions drawn (id -> (kind, place); kind "fresh", "renew" or "gap"). The place of a
renewal is its own `held_since`, stored at conclusion; no chain is walked.

PLANTS (MUT, a set of names; each skips or inverts one clause):
    same_signer_unread     skip (a)
    gap_unread             skip (b)
    held_since_unread      skip (c): trust the row's held_since
    bound_unread           skip the 86400 s bound (valid_until > claimed_at is still read)
    superseded_still_live  a superseded row stays live
    tie_by_highest         a tie in place goes to the highest signer
    chain_form             place = claimed_at of the first row of the chain, walking `supersedes` over HELD rows
"""
MUT = set()
GAP_AS_FRESH = False
MAX_SPAN = 86400


def row(i, signer, claimed_at, valid_until, held_since=None, supersedes=None):
    r = {"id": i, "signer": signer, "claimed_at": claimed_at, "valid_until": valid_until}
    if held_since is not None: r["held_since"] = held_since
    if supersedes is not None: r["supersedes"] = supersedes
    return r


def bound_ok(r):
    if r["valid_until"] <= r["claimed_at"]: return False
    return "bound_unread" in MUT or r["valid_until"] - r["claimed_at"] <= MAX_SPAN


class Reader:
    def __init__(self):
        self.held = {}          # id -> row
        self.concluded = {}     # id -> (kind, place); monotone, kept past a purge

    def copy(self):
        o = Reader()
        o.held, o.concluded = dict(self.held), dict(self.concluded)
        return o

    def _try(self, r):
        """(kind, place) the row concludes at this reader now, or None (nothing, or waiting)."""
        if not bound_ok(r): return None
        hs, sup = r.get("held_since"), r.get("supersedes")
        if hs is None and sup is None: return "fresh", r["claimed_at"]
        if hs is None or sup is None: return None
        p = self.held.get(sup)
        if p is None or sup not in self.concluded: return None          # absent, purged or unconcluded: waits
        a = "same_signer_unread" in MUT or r["signer"] == p["signer"]
        b = "gap_unread" in MUT or r["claimed_at"] < p["valid_until"]
        pc = p.get("held_since")
        c = "held_since_unread" in MUT or hs == (p["claimed_at"] if pc is None else pc)
        if a and b and c: return "renew", hs
        if a and c and GAP_AS_FRESH: return "gap", r["claimed_at"]
        return None

    def receive(self, r):
        self.held[r["id"]] = r
        more = True
        while more:
            more = False
            for i in sorted(self.held):
                if i not in self.concluded:
                    got = self._try(self.held[i])
                    if got: self.concluded[i] = got; more = True

    def superseded(self, i):
        return any(self.concluded.get(j, ("",))[0] == "renew" and r.get("supersedes") == i
                   for j, r in self.held.items())

    def live(self, i, t):
        r = self.held.get(i)
        if r is None or i not in self.concluded: return False
        if not r["claimed_at"] <= t < r["valid_until"]: return False
        return "superseded_still_live" in MUT or not self.superseded(i)

    def place(self, i):
        kind, place = self.concluded[i]
        if "chain_form" in MUT and kind == "renew":
            r = self.held[i]
            while r.get("supersedes") in self.held: r = self.held[r["supersedes"]]
            return r["claimed_at"]
        return place

    def holder(self, t):
        """The signer holding at t (min by (place, signer)), or None."""
        live = [(self.place(i), self.held[i]["signer"]) for i in self.held if self.live(i, t)]
        if not live: return None
        best = min(p for p, _ in live)
        sig = [s for p, s in live if p == best]
        return max(sig) if "tie_by_highest" in MUT else min(sig)

    def purgeable(self, i, t):
        """May the reader drop row i at its t: concluded, not live, and no live row supersedes it."""
        if i not in self.held or i not in self.concluded or self.live(i, t): return False
        return not any(r.get("supersedes") == i and self.live(j, t) for j, r in self.held.items())

    def purge(self, i, t):
        if not self.purgeable(i, t): raise ValueError("not purgeable: %s at %s" % (i, t))
        del self.held[i]


def reader_of(rows):
    rd = Reader()
    for r in rows: rd.receive(r)
    return rd
