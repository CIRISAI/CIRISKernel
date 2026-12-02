"""
consent_state.py: a subject's stance toward a target (CC 3.3.1, `consent:state:{stance}`); the Rust twin is
`consent_state::stance_fold`.

`consent:scope:{kind}` is not a row: it is the `scope` member of a `consent:state:granted` row. Rows: {id, names, stance
("granted" | "revoked" | other), scope (a set), picks}, the concluded stance rows of one subject on one target.

    winners by causal past   only the frontier (no other stance row in its past) speaks; a row with a pick speaks the picked
                             row's stance and scope. "revoked overrides prior granted" is the causal case.
    concurrent kinds         a granted and a revoked on the frontier: neither counts (rule 2), so no grant counts: "none"
                             (restrictive with no "most restrictive wins")
    concurrent grants        both count: "granted" with the union of their scopes
    a later row naming both  has both in its past, so it is the frontier (rule 3)
    the target's own end     `target_ended`: the subject's withdrawal of the target ends the target itself (CC 2.4.1.1 rule 2):
                             "ended", whatever the stances say
    other stance words       no consent: "none"
The answer: "none", "granted s1,s2", "revoked", "ended".

Planted breaks (MUT), each must change a case of check_consent_state.py:
    restrictive_rank      a revoked on the frontier wins over a concurrent granted (a rank on stances)
    concurrent_counts     a granted on the frontier counts beside a concurrent revoked
    target_withdraw_unread  the target's end is not read: the stances speak as if it stood
"""
MUT = set()


def row(id, stance, names=(), scope=(), picks=None):
    return {"id": id, "stance": stance, "names": tuple(names), "scope": tuple(scope), "picks": picks}


def _past(rows):
    by = {r["id"]: r for r in rows}
    memo = {}

    def up(i):
        if i not in memo:
            memo[i] = set()
            for n in by[i]["names"]:
                if n in by:
                    memo[i] |= {n} | up(n)
        return memo[i]
    return {r["id"]: up(r["id"]) for r in rows}


def stance_fold(rows, target_ended=False):
    if target_ended and "target_withdraw_unread" not in MUT:
        return "ended"
    anc = _past(rows)
    by = {r["id"]: r for r in rows}
    ok = [r["id"] for r in rows if r["picks"] is None or r["picks"] in anc[r["id"]]]
    front = [i for i in ok if not any(i in anc[j] for j in ok if j != i)]
    spoken = [by[by[i]["picks"]] if by[i]["picks"] is not None else by[i] for i in front]
    words = {r["stance"] if r["stance"] in ("granted", "revoked") else "other" for r in spoken}
    if "restrictive_rank" in MUT and "revoked" in words:
        words = {"revoked"}
    if "concurrent_counts" in MUT and "granted" in words:
        words = {"granted"}
    if words == {"granted"}:
        return "granted " + ",".join(sorted({s for r in spoken if r["stance"] == "granted" for s in r["scope"]}))
    if words == {"revoked"}:
        return "revoked"
    return "none"
