"""
count_waits.py: the held answers a report's undefended reading waits for (COUNT_WAITS.md; CIRISKernel#250; CC 4.5.13 at rc27, CC 2.7.3, CC 2.6.1.7). The Rust twin is
`count_waits::waits_for` and `count_waits::outcome`.

The text (rc27, CC 4.5.13): an answer that waits for a row its reader does not hold is no counted vote and no decision. A report is not undefended while the reader holds
such an answer that its signer has not withdrawn. A ballot holds it off where the reader's held rows make its key a key of a person seated at the head the report names. A
decision holds it off where they make its key a key of a holder of `moderate` there, or of that holder's deputy. Where no vote was counted and such an answer is held, the report
has no outcome: no tombstone is written and no gate is set. The answer is counted once it concludes. A row by any other key makes no wait.

    waits_for(S, waiting, report)    the held answers the undefended reading waits for: the ids, ascending
    outcome(S, ..., waits)           `report_result`, except that where it reads `removed` (the undefended reading) and `waits` is not empty, the state is `no_outcome`

`S` is the concluded State of the kept rows; `waiting`: [(row, ids it lacks)], the rows held that were not kept (causal_kernel.arrive). A row is an ANSWER of the report where
it names it and is a ballot (kind `ballot`: a member's vote) or a decision (a `content_class:*` withhold or an `approve_keep`: a moderator's, or a deputy's that states the
edge it acts under, `under_edge`). The end of the wait is the answer's conclusion (it is then kept and counted) or its signer's withdrawal. No window ends it.

Planted breaks (MUT), each must change a case of check_count_waits.py:
    target_unread         an answer that names no report of the count is waited for
    ballot_any_key        a ballot holds the report off by any key
    decision_any_member   a decision holds it off by any member of the base, not a holder of `moderate`
    deputy_unread         a deputy's decision makes no wait
    stranger_waited       a key no held row links to a person seated there makes a wait
    removed_unread        a key the held rows list no more (evicted) still makes a wait
    withdrawn_unread      an answer its signer withdrew is still waited for
    withdrawn_any         a withdrawal by another key ends the wait
    state_removes         the state the report reads while an answer is held is `removed`, as today
    state_gates           the state is `gated`, a gate set for want of an outcome
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import moderation as M  # noqa: E402
import seat as ST  # noqa: E402

MUT = set()
WITHDRAWS = ("withdraw", "flag_withdraw", "withdraws")


def kind_of(w):
    """"ballot", "decision", or None: the row is no answer."""
    k = w["kind"]
    if k == "ballot":
        return "ballot"
    if k.startswith("content_class:") or k == "approve_keep":
        return "decision"
    return None


def _seated(S, report, scope):
    """The persons seated `scope` at the head the report names, read over the concluded rows in the report's own past."""
    r = S.by[report]
    P = [q for q in S.Cs if q["id"] in S.anc.get(report, ())]
    past = lambda a, b: a in S.anc.get(b, ()) or a == b
    return frozenset(ST.members_at(P, past, r.get("obj"), tuple(r.get("head") or ()), scope))


def _persons(S, persons):
    """The key set of each person: the keys the held rows make keys of it (its live keys; with `removed_unread`, every key ever listed)."""
    return [set(ST.person_keys_ever(S, p) if "removed_unread" in MUT else ST.person_keys(S, p)) for p in persons]


def withdrawn(S, waiting, w, persons):
    """The answer `w` has a held withdrawal by its signer (or by another live key of the same person)."""
    if "withdrawn_unread" in MUT:
        return False
    rows = list(S.rows) + [x for x, _ in waiting]
    for x in rows:
        if x["kind"] in WITHDRAWS and (x.get("target") == w["id"] or w["id"] in x["names"]):
            if x["signer"] == w["signer"] or "withdrawn_any" in MUT or any(x["signer"] in ks and w["signer"] in ks for ks in persons):
                return True
    return False


def waits_for(S, waiting, report):
    """The ids of the held answers of `report` that its undefended reading waits for, ascending."""
    if report not in S.by:
        return []
    members = _seated(S, report, "member")
    holders = _seated(S, report, "moderate")
    base_sets, holder_sets = _persons(S, members), _persons(S, holders)
    base_keys = set().union(*base_sets) if base_sets else set()
    holder_keys = set().union(*holder_sets) if holder_sets else set()
    out = []
    for w, _lacks in waiting:
        role = kind_of(w)
        if role is None or (report not in w["names"] and w.get("of") != report and "target_unread" not in MUT):
            continue
        k = w["signer"]
        if role == "ballot":
            voice = k in base_keys or "ballot_any_key" in MUT
        else:
            voice = k in (base_keys if "decision_any_member" in MUT else holder_keys)
            if not voice and w.get("under_edge") is not None and "deputy_unread" not in MUT:
                h = ST.deputy_holder(w, S.by)
                e = S.by.get(w["under_edge"])
                accepted = e is not None and any(q["kind"] == "accept" and q.get("of") == e["id"] and q["signer"] in e.get("to", ()) for q in S.Cs)
                voice = h is not None and h in holder_keys and accepted and k in e.get("to", ())
        if not voice and "stranger_waited" in MUT:
            voice = True
        if voice and not withdrawn(S, waiting, w, base_sets + holder_sets):
            out.append(w["id"])
    return sorted(out)


def outcome(S, item, item_room, report, r, secs, now, waits, own=None):
    """(word, state) of `M.report_result`, except that where the report reads `removed` (no vote counted, no decision answers: the undefended reading) and a held
    answer is waited for, it has no outcome: the state is `no_outcome`, no tombstone is written and no gate is set."""
    word, state = M.report_result(S, item, item_room, report, r, secs, now, own)
    if waits and state == "removed" and "state_removes" not in MUT:
        return ("waits", "gated") if "state_gates" in MUT else ("waits", "no_outcome")
    return word, state
