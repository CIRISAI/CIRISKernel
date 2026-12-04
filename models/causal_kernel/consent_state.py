"""
consent_state.py: a party's stance toward a target (CC 3.3.1, `consent:state:{stance}`; `consent:community_trust`'s fold);
the Rust twin is `consent_state::stance_fold` (and `stance_fold_with_basis`). The boundary fold, CC 3.3.1 as the Constitution corrected it on
2026-12-01 (it replaces the 0.6.9 fold by causal-past frontier, which was wrong).

    Each party's consent is its own, and each party's rows are folded apart from every other party's. A `withdraws` /
    `recants` is a boundary, not a deletion: a party's latest admitted revocation's `asserted_at` is that party's `R`. That
    party's own grants with `asserted_at <= R` are out of the fold, whichever row the revocation named, so revoking the
    newest grant never resurrects an older one. A party's revocation ends that party's consent, and only that party's own
    later grant, naming the revocation it follows, undoes it. A grant by another party does not restore it. ... no grant
    means no consent. `consent:state:*` rows on one subject use the same boundary fold.

Rows: {id, names, party (the signer: whose consent it is), stance ("granted" | "revoked" | other), at (its `asserted_at`,
None where it states none), scope (a set)}, the concluded rows of one subject (one target); a row's stance "revoked" is a
`consent:state:revoked` row or an admitted `withdraws` / `recants` of one of the party's grants (the caller presents it so).
`consent:scope:{kind}` is admitted and read by nothing (CC 3.3.1: descriptive, it confers nothing): not a row of this fold.

For the party `whose`:
    revocations   the party's rows stating "revoked"; R is the greatest `at` among them; the latest are those at R (a
                  revocation stating no instant is a latest one and leaves R unbounded: fail closed)
    a grant       counts when the party has no revocation, or when EVERY admitted revocation of the party is in its
                  causal past, directly or through the chain of rows it extends ("naming the revocation it follows"; a
                  regrant concurrent with a newer revocation is out, though it has an older one in its past), and its own `at` is after R (a grant at or before R is out; one stating no instant, with R
                  stated, is out)
    several       the counting grants' frontier by causal past speaks (a grant with another counting grant in its past is
                  replaced, CC 3.5.1; concurrent grants both count), their scopes uniting
    answer        "granted s1,s2" | "revoked" (the party revoked and no grant counts) | "none" (no grant, no revocation)
                  | "ended" (the target itself has ended: CC 2.4.1.1 rule 2, whatever the stances say)
    basis         `stance_fold_with_basis` answers the same stance and the rows it rests on, as evidence (CC 3.4.5
                  `evidence_refs`): the frontier counting grants each with its own scope, or the frontier of the party's
                  revocations (no scope), or the target's end rows (no scope); none for "none". It names no row that
                  decides between grants. Sorted by row id.
    other words   a row of another stance word is not read; another party's rows are not read

Planted breaks (MUT), each must change a case of check_consent_state.py:
    boundary_unread          only a grant in a revocation's causal past is out (the boundary by `at` unread): the older
                             grant a revocation did not name is resurrected
    boundary_open            a grant stated at R counts (the boundary is `<`, not `<=`)
    unnamed_regrant_counts   a later grant that names no revocation counts
    latest_revocation_only   the old reading: a grant with one latest revocation in its past counts, though another is
                             concurrent with it
    other_party_restores     another party's grant counts in this party's fold
    other_party_revokes      another party's revocation ends this party's grants
    target_withdraw_unread   the target's end is not read: the stances speak as if it stood
    basis_all_grants         the basis lists every counting grant, not only the frontier
    basis_union_scope        each basis row carries the union scope instead of its own
    basis_all_revocations    the basis lists every revocation of the party, not only the frontier
    joint_revoke_ignored     a Revoked party does not block the joint reading
    joint_any_scope          any Granted party counts, whatever the scope of its basis rows
    scope_prefix_bare        a narrow grant covers a bare want (have startswith want)
    scope_colon_rule         the trailing-colon rule (consent::covers_class) is used for a scope: a bare `analyze`
                             grant does not cover `analyze:capacity`

The joint reading of a `capacity:*` row (Constitution C1.1, 2026-12-04; rust `consent_state::joint`): each party is folded
apart (`stance_fold_with_basis`); granted where at least one Granted party has a basis row whose scope covers the want and
no party is Revoked or Ended (any standing revoke wins; None neither grants nor blocks). The caller drops expired basis
rows first and selects the rows (an owner's row counts toward K only with for_key_id == K). The scope rule (C1.3) is
segment narrowing, `seat::covers`: `analyze` covers `analyze:capacity`, not the reverse (rust `scope_covers`).

Whose consent a row states (Constitution C1.8, ruling of 2026-12-04; rust `consent_state::Party`, `party_of`, `consent_read`):
    (a) a row's party is the person its signer speaks for AT THAT ROW (`Reading::person(signer, row, true)`): a self's roster
        keys are one party; never the signer key, never the person read at the head (the owner revokes with roster key A, A is
        evicted, the same self grants with key B naming it: Granted)
    (b) a grant whose signer resolves to no person at that row counts for no one
    (c) a revoke whose signer resolves to no person at that row BLOCKS; it stands until that same key grants again naming it
        (a per-key fold) or the revoke is withdrawn; even then that key's grant grants nothing, it only lifts its own block
`consent_read` is the one reading a capacity row's consent calls. A case row carries `signer`, `person` (what person()
answers at that row, or None) and `person_at_head` (used ONLY by the party_head_read plant). More plants: party_head_read,
party_signer_key, unresolved_grant_counts, unresolved_revoke_ignored, outsider_party.

`consent_read_why` (rust `consent_state::consent_read_why`, `NotGranted`) answers the reading with the reason it did not
grant: ("ok", rows), ("ended", None), ("revoked", the union of the Revoked folds' basis rows), ("expired", the expired
covering rows), ("not_covered", None), ("none", None); `consent_read` is it. Plants why_expired_as_none,
why_revoked_rows_wrong.

A withdrawn revocation (C1.9, Constitution ruling): a revoke later withdrawn still sets its party's boundary, at the later
of its own instant and the withdrawal's; only the party's own later grant undoes it, a withdrawal never does. The caller
MUST NOT drop a withdrawn revoke: it presents it unchanged (stance "revoked" at its own instant) and presents the
`withdraws` / `recants` row that targets it ALSO as stance "revoked", at the withdrawal's instant, naming the revoke. The
fold needs no change; a grant must name the WITHDRAWAL (a grant naming only the revocation does not have the withdrawal in
its past and stays out). Plant withdrawn_revoke_dropped (the caller drops a revoke that a later revoked row names).
"""
MUT = set()


def row(id, party, stance, at=None, names=(), scope=()):
    return {"id": id, "party": party, "stance": stance, "at": at, "names": tuple(names), "scope": tuple(scope)}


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


def stance_fold(rows, whose, target_ended=False):
    return _fold(rows, whose, target_ended)[0]


def stance_fold_with_basis(rows, whose, target_end=()):
    stance, basis = _fold(rows, whose, bool(target_end))
    if stance == "ended":
        return stance, sorted((i, ()) for i in set(target_end))
    return stance, basis


def _fold(rows, whose, target_ended):
    if target_ended and "target_withdraw_unread" not in MUT:
        return "ended", []
    anc = _past(rows)
    revs = [r for r in rows if r["stance"] == "revoked" and (r["party"] == whose or "other_party_revokes" in MUT)]
    if "withdrawn_revoke_dropped" in MUT:      # a caller that deletes a revoke some later revoked row names (C1.9 forbids it)
        named = {n for r in rows if r["stance"] == "revoked" for n in r["names"]}
        revs = [r for r in revs if r["id"] not in named]
    grants = [r for r in rows if r["stance"] == "granted" and (r["party"] == whose or "other_party_restores" in MUT)]
    if not revs:
        counting = grants
    else:
        ats = [r["at"] for r in revs]
        bound = None if any(a is None for a in ats) else max(ats)
        latest = {r["id"] for r in revs if r["at"] is None or r["at"] == bound}
        allrevs = {r["id"] for r in revs}
        counting = []
        for g in grants:
            if "boundary_unread" in MUT:         # only a grant in a revocation's causal past is out
                if not any(g["id"] in anc[v["id"]] for v in revs):
                    counting.append(g)
                continue
            if bound is None:
                after = True
            elif g["at"] is None:
                after = False
            else:
                after = g["at"] >= bound if "boundary_open" in MUT else g["at"] > bound
            if "latest_revocation_only" in MUT:        # the old reading: one latest revocation in its past is enough
                named = bool(anc[g["id"]] & latest)
            else:                                      # every admitted revocation of the party is in its past
                named = allrevs <= anc[g["id"]]
            named = named or "unnamed_regrant_counts" in MUT
            if after and named:
                counting.append(g)
    if not counting:
        if not revs:
            return "none", []
        front = revs if "basis_all_revocations" in MUT else [
            v for v in revs if not any(v["id"] in anc[w["id"]] for w in revs if w is not v)]
        return "revoked", sorted((v["id"], ()) for v in front)
    front = [g for g in counting if not any(g["id"] in anc[h["id"]] for h in counting if h is not g)]
    union = tuple(sorted({s for g in front for s in g["scope"]}))
    shown = counting if "basis_all_grants" in MUT else front
    basis = sorted((g["id"], union if "basis_union_scope" in MUT else tuple(sorted(g["scope"]))) for g in shown)
    return "granted " + ",".join(union), basis


def scope_covers(have, want):
    """The consent-scope vocabulary's covers (C1.3): seat::covers, segment narrowing."""
    if "scope_colon_rule" in MUT:
        return have == want or (have.endswith(":") and want.startswith(have))
    if "scope_prefix_bare" in MUT:
        return have.startswith(want)
    return have == want or (len(want) > len(have) and want.startswith(have) and want[len(have)] == ":")


def joint(folds, want):
    """folds: each party's stance_fold_with_basis result (stance, [(row id, scope tuple)]). None, or the sorted row ids."""
    if "joint_revoke_ignored" not in MUT and any(st in ("revoked", "ended") for st, _ in folds):
        return None
    if "joint_revoke_ignored" in MUT and any(st == "ended" for st, _ in folds):
        return None
    rows = set()
    for st, basis in folds:
        if not st.startswith("granted"):
            continue
        for i, sc in basis:
            if "joint_any_scope" in MUT or any(scope_covers(t, want) for t in sc):
                rows.add(i)
    return sorted(rows) if rows else None


def party_of(person_at_row, signer):
    """("P", person) where the person at the row resolves, else ("U", signer)."""
    return ("P", person_at_row) if person_at_row is not None else ("U", signer)


def _party(r):
    if "party_signer_key" in MUT:
        return ("P", r["signer"])
    if "party_head_read" in MUT:
        return party_of(r["person_at_head"], r["signer"])
    return party_of(r["person"], r["signer"])


def consent_read_why(rows, principals, want, target_end=(), expired=()):
    """Same args as consent_read. ("ok", sorted evidence ids) or (reason, rows or None): "ended" None; "revoked" the union of
    the Revoked folds' basis rows; "expired" the expired covering rows; "not_covered" None; "none" None.
    Precedence: ended, revoked, ok (an unexpired covering row), expired, not_covered, none."""
    pr = [dict(r, party=_party(r)) for r in rows]
    who = [("P", p) for p in principals]
    if "outsider_party" in MUT:
        who += sorted({r["party"] for r in pr if r["party"][0] == "P"} - set(who))
    for r in pr:
        if r["party"][0] == "U" and r["party"] not in who:
            if ("unresolved_grant_counts" in MUT and r["stance"] in ("granted", "revoked")) or (
                    r["stance"] == "revoked" and "unresolved_revoke_ignored" not in MUT):
                who.append(r["party"])
    folds = []   # (is a person, stance, basis) with expired rows still in
    for w in who:
        st, basis = stance_fold_with_basis(pr, w, target_end)
        if w[0] == "U" and "unresolved_grant_counts" not in MUT and st not in ("revoked", "ended"):
            st, basis = "none", []
        folds.append((w[0] == "P" or "unresolved_grant_counts" in MUT, st, basis))
    if any(st == "ended" for _, st, _ in folds):
        return "ended", None
    if "joint_revoke_ignored" not in MUT and any(st == "revoked" for _, st, _ in folds):
        if "why_revoked_rows_wrong" in MUT:
            return "revoked", []
        return "revoked", sorted({i for _, st, b in folds if st == "revoked" for i, _ in b})
    granted, live, dead = False, set(), set()
    for person, st, basis in folds:
        if not (person and st.startswith("granted")):
            continue
        granted = True
        for i, sc in basis:
            if "joint_any_scope" in MUT or any(scope_covers(t, want) for t in sc):
                (dead if i in expired else live).add(i)
    if live:
        return "ok", sorted(live)
    if dead:
        return ("none", None) if "why_expired_as_none" in MUT else ("expired", sorted(dead))
    return ("not_covered", None) if granted else ("none", None)


def consent_read(rows, principals, want, target_end=(), expired=()):
    """rows: dicts with id, signer, person, person_at_head, stance, at, names, scope. None, or the sorted evidence ids."""
    why, ids = consent_read_why(rows, principals, want, target_end, expired)
    return ids if why == "ok" else None
