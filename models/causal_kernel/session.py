"""
session.py: which occurrence of a self holds a session (CC 3.1.3.1 `session:*`; constant `session_claim_max_secs` 86,400).
The Rust twin is `session::holder`. The rules page is SESSION_HOLDER.md.

A claim is a dict: id, signer (the claiming occurrence), subject (the occurrence the row is about), community, session,
claimed_at, valid_until, held_since, supersedes (each None where the row carries none). Instants are milliseconds. The
rows handed in are those of ONE (community, session): the caller keys them.

holder(claims, now) -> one of
    ("holder", key, claim id, place)   the occurrence that holds the session, by the claim that says so, and its place
    ("none",)                          unclaimed: nobody acts (no weak claim exists)
    ("wait", [ids])                    a renewal names a row not held: nothing is said until it is

`folded(claims)` is each claim's standing: ("concludes", place), ("nothing", reason) or ("wait", id).
reasons: not_a_claim (a member of the key missing, valid_until absent, or the row is not its own occurrence's),
session_claim_out_of_window, session_renewal_mismatch.

Planted breaks (MUT), each must change a case of check_session.py:
    lease_unread            a lease of any length folds
    lease_inclusive         a lease of exactly the bound is refused
    lease_backwards         claimed_at not before valid_until folds
    valid_until_optional    a claim with no valid_until folds
    self_report_unread      a row about another occurrence folds
    latest_wins             the latest place holds
    tie_highest             the highest key wins a tie
    tie_arrival             the first row in arrival order wins a tie
    held_since_unread       a renewal takes its own claimed_at as its place
    renewal_signer_unread   a renewal by another key keeps the place
    renewal_window_unread   a renewal after the superseded row's end keeps the place
    held_mismatch_unread    a held_since that is not the superseded row's place keeps it
    held_alone_folds        held_since with no supersedes folds
    supersedes_alone_folds  supersedes with no held_since folds (as a fresh claim)
    nothing_renews          a renewal of a row that concluded nothing folds
    superseded_immortal     a superseded row stays live to its own end after its successor begins
    future_live             a claim not yet begun holds
    stale_unread            the horizon is not read
    wait_is_pass            a renewal of a row not held is read as a fresh claim
"""
MUT = set()
MAX_MS = 86_400 * 1000


def refuse(why):
    return ("nothing", why)


def folded(claims):
    by = {c["id"]: c for c in claims}
    memo = {}

    def fold(c, stack=()):
        i = c["id"]
        if i in memo:
            return memo[i]
        if i in stack:
            return refuse("session_renewal_mismatch")
        if any(c.get(k) is None for k in ("community", "session", "claimed_at")) or (
                c.get("valid_until") is None and "valid_until_optional" not in MUT):
            r = refuse("not_a_claim")
        elif c["subject"] != c["signer"] and "self_report_unread" not in MUT:
            r = refuse("not_a_claim")
        else:
            r = _lease(c)
            if r is None:
                r = _renewal(c, stack + (i,))
        memo[i] = r
        return r

    def _lease(c):
        cl, vu = c["claimed_at"], c.get("valid_until")
        if vu is None:
            return None
        if "lease_unread" in MUT:
            return None
        if cl >= vu and "lease_backwards" not in MUT:
            return refuse("session_claim_out_of_window")
        over = (vu - cl) >= MAX_MS if "lease_inclusive" in MUT else (vu - cl) > MAX_MS
        return refuse("session_claim_out_of_window") if over else None

    def _renewal(c, stack):
        hs, sup = c.get("held_since"), c.get("supersedes")
        if hs is None and sup is None:
            return ("concludes", c["claimed_at"])
        if sup is None:
            return ("concludes", c["claimed_at"]) if "held_alone_folds" in MUT else refuse("session_renewal_mismatch")
        if hs is None:
            return ("concludes", c["claimed_at"]) if "supersedes_alone_folds" in MUT else refuse("session_renewal_mismatch")
        old = by.get(sup)
        if old is None:
            return ("wait", sup) if "wait_is_pass" not in MUT else ("concludes", c["claimed_at"])
        o = fold(old, stack)
        if o[0] == "wait":
            return o
        if o[0] != "concludes" and "nothing_renews" not in MUT:
            return refuse("session_renewal_mismatch")
        if c["signer"] != old["signer"] and "renewal_signer_unread" not in MUT:
            return refuse("session_renewal_mismatch")
        if c["claimed_at"] >= old["valid_until"] and "renewal_window_unread" not in MUT:
            return refuse("session_renewal_mismatch")
        want = old.get("held_since") if old.get("held_since") is not None else old["claimed_at"]
        if hs != want and "held_mismatch_unread" not in MUT:
            return refuse("session_renewal_mismatch")
        return ("concludes", c["claimed_at"] if "held_since_unread" in MUT else hs)

    return {c["id"]: fold(c) for c in claims}


def holder(claims, now):
    f = folded(claims)
    waits = sorted(str(v[1]) for v in f.values() if v[0] == "wait")
    if waits:
        return ("wait", waits)
    by = {c["id"]: c for c in claims}
    live = []
    for i, v in f.items():
        if v[0] != "concludes":
            continue
        c = by[i]
        if c["valid_until"] is not None and now >= c["valid_until"] and "stale_unread" not in MUT:
            continue
        if c["claimed_at"] > now and "future_live" not in MUT:
            continue                       # a lease runs forward from its claim: it holds from `claimed_at`
        # a superseded row stays live until its successor's claimed_at, never before, and not after
        if "superseded_immortal" not in MUT:
            succ = [d["claimed_at"] for d in claims if d.get("supersedes") == i and f[d["id"]][0] == "concludes"]
            if succ and now >= min(succ):
                continue
        live.append((v[1], c["signer"], i, c))
    if not live:
        return ("none",)
    if "latest_wins" in MUT:
        live.sort(key=lambda x: (-x[0], x[1]))
    elif "tie_highest" in MUT:
        live.sort(key=lambda x: (x[0], [-ord(ch) for ch in str(x[1])]))
    elif "tie_arrival" in MUT:
        live.sort(key=lambda x: x[0])      # a stable sort: a tie keeps the order the rows came in
    else:
        live.sort(key=lambda x: (x[0], x[1]))
    place, key, cid, _ = live[0]
    return ("holder", key, cid, place)
