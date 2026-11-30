#!/usr/bin/env python3
"""
check_retract.py: the one "retracted" answer for an authored row of any family (retract.py; CC 2.4.1.1, the serving
cut). Checked four ways.

    every world   every family class of the pinned table (the distinct cells retract.standing_of gives its 189
                  families) x every target (subjects among a person S, an agent G, an affiliation A, a hash H;
                  counted or not; an act under a declared class or not or undecided) x every single withdrawal
                  (signer and path: the producer's key P or its party's second key P2, the named person's keys
                  S and S2, the agent G, the affiliation A, a stranger X, X as rule-3 proxy for H, X as rule-4
                  delegate of P, S or A; withdraws or recants; lone, met, short or undecided count; key standing,
                  cut or undecided; carrying a finding or not; placed in T's room or another). Each answer meets the clauses below, each stated
                  apart from retract.py from its source. And every pair of withdrawals from a smaller pool, for
                  the clauses over several.
    case table    CASES: hand-written answers, one per clause and per reason.
    agreement     the content lane (conferral_content.py, rule 11 and W.retracted): for every content row of every
                  case of its table, with that lane's own cut (key_cuts) as each retraction's `stands`, this
                  answer is Yes wherever the lane's rule is W.retracted, and never Yes where the lane counts the
                  row in force or forward (no_end, T.held_good, E2.forward). Rows an earlier rule decides
                  (no_seat, K.key_removed, E4.names_end, E3.later_head) are not compared: the lane decides them
                  before any retraction, and the serving answer may still be Yes.
    plants        each planted break in retract.MUT is caught (PLANTS).

The clauses (every world):
    C1 never        a family never withdrawn is never Yes                          CC 2.4.1.1 "Never withdrawn"
    C2 counted      a counted T is Yes only by a counted withdrawal that concludes CC 2.4.1.1 rule 0
    C3 authored     a counted withdrawal is never Yes over an authored T           rules 1-4 name single keys
    C4 producer     a lone withdraws for itself by a key of T's signer's party, standing, over a withdrawn
                    authored family, is Yes                                       rule 1; Standing.lean mayWithdraw
    C5 kept         on a kept-list family only the producer path is Yes            Standing.lean
                    duty_record_is_contest_only; WithdrawsAdmission.tla Inv_AntiGoodhart (controller)
    C6 affiliation  a withdrawal whose only matching subject is an affiliation, off the producer path, is not
                    Yes                                                           Standing.lean affiliation_never_retracts
    C7 authority    an act under a declared class is Yes only on the producer path Standing.lean
                    authority_act_is_contest_only
    C8 recants      a recants is Yes only from T's signer's party acting for itself  CC 2.4.1.1 "Only the signer recants"
    C9 cut          a withdrawal whose key is cut is never Yes; one undecided is never Yes  the rulings for 0.5.2
    C10 named       a lone withdraws for itself (or by proxy or delegate) by the party of a named person or agent,
                    standing, over an authored peer family, no class act, adjudicated where needed, is Yes
                                                                                  Standing.lean person_retracts_peer_speech;
                                                                                  Inv_SubjectRouteOrdinary; the rulings (by person; an agent)
    C11 stranger    a stranger acting for itself is never Yes                      CC 2.4.1.1 (no rule admits it)
    C12 trace       a delegate never withdraws a family kept as its signer's record CC 2.4.1.1 "A trace"
    C13 gate        a named-path withdrawal of a gated family without a finding is not Yes  CC 3.2 the recovery gate
    C14 undecided   Undecided only where some input is undecided, naming it
    C15 descends    Yes carries the family's descends cell                          CC 6.1.5 N5, the table
    C16 room        a withdrawal placed in another room than T's is never Yes      the content lane's rule 10
    (pairs)
    P1 any one      a pair is Yes where either withdrawal alone is                  CC 2.4.1.1 "Any one named party is enough"
    P2 order        the answer does not depend on the order the withdrawals are listed in
    P3 grows        a further withdrawal never takes a Yes away

    python3 -I check_retract.py               exit 1 on any difference
    python3 -I check_retract.py --fixture     print the fixture (crates/ciris-kernel/tests/fixtures/retract.json)
"""
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retract as R  # noqa: E402

PARTY = {"P": "p", "P2": "p", "S": "s", "S2": "s", "G": "g", "X": "x"}
RD = {"same_person": lambda a, b: a in PARTY and PARTY.get(a) == PARTY.get(b),
      "not_affiliation": lambda k: k != "A"}
ROLES = {"P": "the key that signed T", "P2": "a second key of T's signer's party", "S": "a person T names",
         "S2": "a second key of that person", "G": "an agent's key T names (a keyed agent retracts)",
         "A": "an affiliation's key (an affiliation withdraws no statement about itself)",
         "X": "a stranger: no key T names, no key of its signer", "H": "a canonical hash T names (a party with no key)"}

SUBJECTS = ((), ("S",), ("G",), ("A",), ("H",), ("S", "A"))
AUTHORITY = (False, True, "?rec")
PATHS = (("P", ("own",)), ("P2", ("own",)), ("S", ("own",)), ("S2", ("own",)), ("G", ("own",)), ("A", ("own",)),
         ("X", ("own",)), ("X", ("proxy", "H")), ("X", ("delegate", "P")), ("X", ("delegate", "S")),
         ("X", ("delegate", "A")))
COUNTS = ("lone", "met", "short", "?cnt")
STANDS = (True, False, "?key")


def classes():
    _, t = R.table()
    seen = {}
    for fam, c in sorted(t.items()):
        seen.setdefault(tuple(sorted(c.items())), fam)
    return [(fam, dict(k)) for k, fam in sorted(seen.items(), key=lambda x: x[1])]


def targets(cls):
    for fam, c in cls:
        for subj, counted, auth in itertools.product(SUBJECTS, (False, True), AUTHORITY):
            yield {"id": "T", "family_name": fam, "family": c, "signer": "P", "subjects": list(subj),
                   "counted": counted, "authority": auth}


def withdrawals(prefix="w"):
    n = 0
    for (signer, acting), rec, count, stands, adj, wt in itertools.product(PATHS, (False, True), COUNTS, STANDS,
                                                                           (False, True), (True, False)):
        n += 1
        yield {"id": "%s%04d" % (prefix, n), "signer": signer, "acting": acting, "recants": rec, "count": count,
               "stands": stands, "adjudicated": adj, "with_target": wt}


def producer_path(t, w):
    p = w["signer"] if w["acting"][0] == "own" else w["acting"][1]
    return w["acting"][0] in ("own", "delegate") and PARTY.get(p) == PARTY.get(t["signer"])


def clauses(t, w, a):
    """The clauses one answer `a` of target t over the single withdrawal w meets; a list of broken names."""
    bad = []
    fam = t["family"]
    yes = "yes" in a
    lone = w["count"] == "lone"
    prod = producer_path(t, w)
    own = w["acting"][0] == "own"
    if not fam["withdrawn"] and yes:
        bad.append("C1 never")
    if t["counted"] and yes and w["count"] != "met":
        bad.append("C2 counted")
    if not t["counted"] and yes and not lone:
        bad.append("C3 authored")
    if (fam["withdrawn"] and not t["counted"] and lone and not w["recants"] and own and prod
            and w["stands"] is True and w["with_target"] and not yes):
        bad.append("C4 producer")
    if not fam["subject_may"] and yes and not t["counted"] and not prod:
        bad.append("C5 kept")
    p = w["signer"] if own else w["acting"][1]
    mine = [s for s in t["subjects"] if s == p or (w["acting"][0] != "proxy" and PARTY.get(s) is not None
                                                     and PARTY.get(s) == PARTY.get(p))]
    if mine and all(s == "A" for s in mine) and yes and not prod and not t["counted"]:
        bad.append("C6 affiliation")
    if t["authority"] is True and yes and not prod and not t["counted"]:
        bad.append("C7 authority")
    if w["recants"] and yes and not (own and prod):
        bad.append("C8 recants")
    if w["stands"] is not True and yes and not (t["counted"] and w["count"] == "met"):
        bad.append("C9 cut")
    named_ok = mine and any(s != "A" for s in mine)
    if (fam["withdrawn"] and fam["subject_may"] and not t["counted"] and lone and not w["recants"] and named_ok
            and not prod and t["authority"] is False and w["stands"] is True and w["with_target"]
            and (w["adjudicated"] or not fam["adjudicated"]) and not yes):
        bad.append("C10 named")
    if w["signer"] == "X" and own and lone and yes:
        bad.append("C11 stranger")
    if fam["signer_only"] and w["acting"][0] == "delegate" and not t["counted"] and yes:
        bad.append("C12 trace")
    if fam["adjudicated"] and not prod and not w["adjudicated"] and yes and not t["counted"]:
        bad.append("C13 gate")
    if "undecided" in a:
        pend = {x[1:] for x in (w["count"], w["stands"], t["authority"]) if R._undecided(x)}
        if a["undecided"] not in pend:
            bad.append("C14 undecided")
    if yes and a["yes"]["descends"] != fam["descends"]:
        bad.append("C15 descends")
    if yes and not w["with_target"]:
        bad.append("C16 room")
    return bad


def every_world(stop_at_first=False):
    """(runs, problems) over every class, target and single withdrawal, and every pair from a smaller pool."""
    cls = classes()
    ws = list(withdrawals())
    problems, runs = [], 0
    for t in targets(cls):
        for w in ws:
            a = R.retracted(t, [w], RD)
            runs += 1
            for b in clauses(t, w, a):
                problems.append((b, t["family_name"], t["subjects"], t["counted"], t["authority"], w, a))
                if stop_at_first:
                    return runs, problems
    # pairs: a pool of one withdrawal per reason-giving shape, over every class and target
    pool = [w for w in ws if w["adjudicated"] is False and w["with_target"] and w["count"] in ("lone", "met") and w["stands"] in (True, False, "?key")
            and not (w["recants"] and w["acting"][0] != "own")]
    pool = pool[::3]
    for t in targets(cls):
        if t["authority"] == "?rec":
            continue
        single = {w["id"]: R.retracted(t, [w], RD) for w in pool}
        for w1, w2 in itertools.combinations(pool, 2):
            a = R.retracted(t, [w1, w2], RD)
            runs += 1
            if a != R.retracted(t, [w2, w1], RD):
                problems.append(("P2 order", t["family_name"], w1["id"], w2["id"]))
            if ("yes" in single[w1["id"]] or "yes" in single[w2["id"]]) and "yes" not in a:
                problems.append(("P1 any one", t["family_name"], w1["id"], w2["id"]))
                problems.append(("P3 grows", t["family_name"], w1["id"], w2["id"]))
            if problems and stop_at_first:
                return runs, problems
    return runs, problems


# --- the case table -------------------------------------------------------------------------------------------

def fam(name):
    _, t = R.table()
    return t[name]


def T(family, subjects=(), counted=False, authority=False, signer="P", id="T"):
    return {"id": id, "family_name": family, "family": fam(family), "signer": signer, "subjects": list(subjects),
            "counted": counted, "authority": authority}


def W(id, signer, acting=("own",), recants=False, count="lone", stands=True, adjudicated=False, with_target=True):
    return {"id": id, "signer": signer, "acting": acting, "recants": recants, "count": count, "stands": stands,
            "adjudicated": adjudicated, "with_target": with_target}


Y = lambda by, d: {"yes": {"by": by, "descends": d}}
N = lambda r: {"no": r}
U = lambda i: {"undecided": i}

CASES = [
    ("unwithdrawn", "no withdrawal names the row", T("chat:*", ["S"]), [], N("unwithdrawn")),
    ("producer_withdraws", "the producer withdraws its own chat row: bytes and words descend",
     T("chat:*", ["S"]), [W("w1", "P")], Y("w1", "bytes_and_words")),
    ("producer_second_key", "another live key of the producer's party withdraws it (rule 1 by person)",
     T("chat:*"), [W("w1", "P2")], Y("w1", "bytes_and_words")),
    ("producer_recants", "the producer recants its row: a recants retracts as a withdraws does",
     T("vote:{contribution_id}"), [W("w1", "P", recants=True)], Y("w1", "row")),
    ("producer_on_kept_list", "the producer always may: a detection finding withdrawn by its detector",
     T("detection:{detector}", ["S"]), [W("w1", "P")], Y("w1", "row")),
    ("producer_trace", "a trace withdrawn by the key that signed it",
     T("trace:{form}:{version}", ["S"]), [W("w1", "P")], Y("w1", "bytes_and_words")),
    ("delegate_of_producer", "a delegate of the producer withdraws a chat row (rule 4, the caller's)",
     T("chat:*"), [W("w1", "X", ("delegate", "P"))], Y("w1", "bytes_and_words")),
    ("delegate_trace", "no delegate withdraws a trace: only the key that signed it (its owner does not)",
     T("trace:{form}:{version}"), [W("w1", "X", ("delegate", "P"))], N("signer_only")),
    ("delegate_recants", "a delegate does not recant: only the signer says T was false",
     T("chat:*"), [W("w1", "X", ("delegate", "P"), recants=True)], N("recants_not_signer")),
    ("named_person", "between peers the person named retracts",
     T("chat:*", ["S"]), [W("w1", "S")], Y("w1", "bytes_and_words")),
    ("named_second_key", "the person named retracts from another of its keys (by person)",
     T("chat:*", ["S"]), [W("w1", "S2")], Y("w1", "bytes_and_words")),
    ("named_agent", "a keyed agent named in a row retracts it",
     T("regard:{subject_kind}", ["G"]), [W("w1", "G")], Y("w1", "row")),
    ("named_affiliation", "an affiliation withdraws no statement about itself",
     T("regard:{subject_kind}", ["A"]), [W("w1", "A")], N("affiliation")),
    ("named_affiliation_delegate", "nor does anyone acting for it",
     T("regard:{subject_kind}", ["A"]), [W("w1", "X", ("delegate", "A"))], N("affiliation")),
    ("named_recants", "a named party does not recant",
     T("chat:*", ["S"]), [W("w1", "S", recants=True)], N("recants_not_signer")),
    ("stranger", "no rule admits a stranger", T("chat:*", ["S"]), [W("w1", "X")], N("not_named")),
    ("kept_capacity", "a capacity finding about the subject: contest only",
     T("capacity:{factor}", ["S"]), [W("w1", "S")], N("kept_list")),
    ("kept_detection", "a detection finding: contest only",
     T("detection:{detector}", ["G"]), [W("w1", "G")], N("kept_list")),
    ("kept_licensure", "a licence: the licensee's path is reconsideration",
     T("licensure:{authority_id}", ["S"]), [W("w1", "S")], N("kept_list")),
    ("kept_moderation", "a duty-holder's record: contest only",
     T("moderation:{allegation_type}", ["S"]), [W("w1", "S")], N("kept_list")),
    ("kept_trace_named", "a person named in a trace withdraws consent, not the trace",
     T("trace:{form}:{version}", ["S"]), [W("w1", "S")], N("kept_list")),
    ("kept_proxy", "a proxy reaches no row on the kept list",
     T("detection:{detector}", ["H"]), [W("w1", "X", ("proxy", "H"))], N("kept_list")),
    ("proxy_named_hash", "a proxy for a party named by canonical hash retracts its peer row (rule 3)",
     T("chat:*", ["H"]), [W("w1", "X", ("proxy", "H"))], Y("w1", "bytes_and_words")),
    ("authority_act", "an act under a declared legal-weight class: contest only",
     T("vote:{contribution_id}", ["S"], authority=True), [W("w1", "S")], N("authority_act")),
    ("authority_waits", "the record that decides the class is not held: the withdrawal waits",
     T("vote:{contribution_id}", ["S"], authority="?rec"), [W("w1", "S")], U("rec")),
    ("authority_producer", "the body itself withdraws its act",
     T("vote:{contribution_id}", ["S"], authority=True), [W("w1", "P")], Y("w1", "row")),
    ("never_key_revocation", "a key revocation is withdrawn by nobody, its revoker included",
     T("key:revocation"), [W("w1", "P")], N("never_withdrawn")),
    ("never_entity_revocation", "an entity revocation is never withdrawn",
     T("revocation:{entity_type}:{reason}", ["S"]), [W("w1", "P")], N("never_withdrawn")),
    ("never_key_grant", "a key grant: a withdraws naming it concludes nothing",
     T("key_grant:{axis}", ["S"]), [W("w1", "P")], N("never_withdrawn")),
    ("never_receipt", "a receipt is never withdrawn", T("act:ack"), [W("w1", "P")], N("never_withdrawn")),
    ("never_occurrence_revocation", "an occurrence revocation is never withdrawn",
     T("identity:occurrence_revocation"), [W("w1", "P")], N("never_withdrawn")),
    ("never_window", "a window's held row and landing are never withdrawn",
     T("window:{state}"), [W("w1", "P")], N("never_withdrawn")),
    ("counted_lone_producer", "a counted row: no single signer undoes a quorum's act",
     T("membership:{stage}", ["S"], counted=True), [W("w1", "P")], N("counted_needs_count")),
    ("counted_lone_subject", "nor a subject", T("membership:{stage}", ["S"], counted=True), [W("w1", "S")],
     N("counted_needs_count")),
    ("counted_by_count", "a counted withdraws that concludes retracts a counted row (rule 0)",
     T("membership:{stage}", ["S"], counted=True), [W("w1", "P", count="met")], Y("w1", "nothing")),
    ("counted_short", "a counted withdraws that does not conclude retracts nothing",
     T("group:roster", counted=True), [W("w1", "P", count="short")], N("counted_needs_count")),
    ("counted_undecided", "whether the count concludes cannot be told without a row",
     T("group:roster", counted=True), [W("w1", "P", count="?c1")], U("c1")),
    ("counted_recants", "a quorum recanting: the sources do not say (open; not read)",
     T("group:roster", counted=True), [W("w1", "P", count="met", recants=True)], N("recants_counted")),
    ("count_on_authored", "a counted withdraws of a row one party authors is not rule 0",
     T("chat:*"), [W("w1", "P", count="met")], N("count_on_authored")),
    ("other_room", "a retraction placed in another room than its target's is not read there",
     T("chat:*", ["S"]), [W("w1", "P", with_target=False)], N("other_room")),
    ("key_cut", "an evicted key does not retract", T("chat:*", ["S"]), [W("w1", "S2", stands=False)],
     N("key_cut")),
    ("key_undecided", "whether the key stands cannot be told without a row",
     T("chat:*", ["S"]), [W("w1", "S", stands="?k1")], U("k1")),
    ("any_one_named", "any one named party is enough",
     T("chat:*", ["S", "G"]), [W("w1", "X"), W("w2", "G")], Y("w2", "bytes_and_words")),
    ("least_yes", "two withdrawals retract it: the least one is named",
     T("chat:*", ["S"]), [W("w2", "P"), W("w1", "S")], Y("w1", "bytes_and_words")),
    ("yes_beats_undecided", "a withdrawal that retracts decides, whatever another waits on",
     T("chat:*", ["S"]), [W("w1", "S", stands="?k1"), W("w2", "P")], Y("w2", "bytes_and_words")),
    ("least_reason", "no withdrawal retracts: the least one's reason",
     T("chat:*", ["S"]), [W("w2", "S", stands=False), W("w1", "X")], N("not_named")),
    ("ownership_gate", "a named node withdrawing its owner-binding needs a quorum finding",
     T("ownership:{relation}:{target_kind}:{version}", ["G"]), [W("w1", "G")], N("needs_adjudication")),
    ("ownership_adjudicated", "with the finding cited it retracts the binding",
     T("ownership:{relation}:{target_kind}:{version}", ["G"]), [W("w1", "G", adjudicated=True)], Y("w1", "nothing")),
    ("ownership_owner", "the owner withdraws its own binding (rule 1, no gate)",
     T("ownership:{relation}:{target_kind}:{version}", ["G"]), [W("w1", "P")], Y("w1", "nothing")),
]


def check_cases():
    problems = []
    for name, about, t, ws, want in CASES:
        got = R.retracted(t, ws, RD)
        if got != want:
            problems.append("%s: expected %s, got %s" % (name, want, got))
    reasons = {w["no"] for *_, w in CASES if "no" in w}
    for r in R.REASONS:
        if r not in reasons:
            problems.append("no case gives the reason %s" % r)
    return problems


# --- agreement with the content lane --------------------------------------------------------------------------

def content_agreement():
    """[(case, row, lane rule, inputs, this answer)] over the content lane's case table, and the problems."""
    import conferral_content as CN
    chat = fam("chat:*")
    rd = {"same_person": lambda a, b: CN.PARTY_OF.get(a) is not None and CN.PARTY_OF.get(a) == CN.PARTY_OF.get(b),
          "not_affiliation": lambda k: k not in CN.AFFILIATIONS and k != CN.COUNT}
    out, problems = [], []
    for c in CN.CASES:
        name, about, rows, params, want = c[:5]
        lane = CN.answers(rows, **params)
        cuts = CN.key_cuts(rows)
        scuts = {}
        for r in rows:
            s = r["signer"]
            if r["kind"] == "act" and r.get("compose") == "retract" and s not in CN.KEYS and s not in scuts:
                scuts[s] = CN.key_cuts(rows, CN.keys_of(s)) if CN.keys_of(s) else set()
        by = {r["id"]: r for r in rows}
        for x, ans in sorted(lane.items()):
            r = by[x]
            # the target: a content row of the member (peer speech, chat:*), one party's
            t = {"id": x, "family_name": "chat:*", "family": chat, "signer": r["signer"],
                 "subjects": list(r.get("subject_key_ids", ())), "counted": False, "authority": False}
            ws = []
            for q in rows:
                if q["kind"] != "act" or q.get("compose") != "retract" or q.get("target") != x:
                    continue
                s = q["signer"]
                cut = cuts if s in CN.KEYS else scuts.get(s, set())
                ws.append({"id": q["id"], "signer": s, "acting": ("own",), "recants": False, "count": "lone",
                           "stands": q["id"] not in cut, "adjudicated": False,
                           # the lane reads a retraction in the target's room only (its rule 10)
                           "with_target": q.get("room") == r.get("room")})
            a = R.retracted(t, ws, rd)
            rule = ans["rule"]
            out.append({"case": name, "row": x, "rule": rule, "target": t, "withdrawals": ws, "answer": a})
            if rule == "W.retracted" and "yes" not in a:
                problems.append("content %s %s: the lane retracts it, this answer %s" % (name, x, a))
            if rule in ("no_end", "T.held_good", "E2.forward") and "yes" in a:
                problems.append("content %s %s: the lane gives %s, this answer %s" % (name, x, rule, a))
    return out, problems


# --- plants ---------------------------------------------------------------------------------------------------

PLANTS = [
    ("never_withdrawn_unread", "never_key_revocation"),
    ("counted_by_lone", "counted_lone_subject"),
    ("producer_on_counted", "counted_lone_producer"),     # the Standing.lean reading: k == producer before rule 0
    ("count_on_authored_read", "count_on_authored"),
    ("counted_recants_read", "counted_recants"),
    ("producer_by_key", "producer_second_key"),
    ("delegate_trace", "delegate_trace"),
    ("recants_by_named", "named_recants"),
    ("by_key", "named_second_key"),
    ("affiliation_read", "named_affiliation"),
    ("kept_list_unread", "kept_capacity"),
    ("proxy_kept", "kept_proxy"),
    ("authority_unread", "authority_act"),
    ("adjudication_unread", "ownership_gate"),
    ("cut_read", "key_cut"),
    ("other_room_read", "other_room"),
    ("undecided_as_yes", "key_undecided"),
    ("first_only", "any_one_named"),
]


def plants():
    """[(mutation, caught by the case, caught by every world)]."""
    out = []
    for m, case in PLANTS:
        R.MUT.clear()
        R.MUT.add(m)
        try:
            c = next(x for x in CASES if x[0] == case)
            by_case = R.retracted(c[2], c[3], RD) != c[4]
            _, probs = every_world(stop_at_first=True)
            out.append((m, case, by_case, bool(probs)))
        finally:
            R.MUT.clear()
    return out


def fixture():
    sha, tab = R.table()
    assert sha == R.TABLE_SHA256, sha
    cases = [{"name": n, "about": a, "target": t, "withdrawals": ws, "answer": R.retracted(t, ws, RD)}
             for n, a, t, ws, _ in CASES]
    agree, probs = content_agreement()
    assert not probs, probs
    return {"about": "one retracted answer for an authored row of any family (CC 2.4.1.1, the serving cut): "
                     "generated from models/causal_kernel/retract.py, checked by check_retract.py. tests/retract.rs "
                     "replays it through retract::retracted, and checks the crate's FAMILIES table against "
                     "`families`",
            "source": {"path": "data/family_model.json", "sha256": sha},
            "never": R.NEVER, "adjudicated": R.ADJUDICATED, "reasons": list(R.REASONS),
            "families": tab, "roles": ROLES, "party": PARTY, "affiliations": ["A"],
            "cases": cases,
            "content_agreement": {"about": "every content row of conferral_content.py's case table, with that "
                                           "lane's own cut as each retraction's `stands`, and the lane's rule",
                                  "party": dict(__import__("conferral_content").PARTY_OF),
                                  # no party: an affiliation's key, and the room's count
                                  "affiliations": list(__import__("conferral_content").AFFILIATIONS)
                                  + [__import__("conferral_content").COUNT],
                                  "rows": agree}}


def main():
    if "--fixture" in sys.argv:
        print(json.dumps(fixture(), indent=1, sort_keys=True, default=list))
        return 0
    problems = check_cases()
    runs, wp = every_world()
    problems += ["%s: %s" % (p[0], p[1:]) for p in wp[:20]]
    agree, ap = content_agreement()
    problems += ap
    pl = plants()
    for m, case, by_case, by_world in pl:
        if not by_case:
            problems.append("plant %s: the case %s does not catch it" % (m, case))
    for p in problems:
        print("problem:", p)
    caught_world = sum(1 for p in pl if p[3])
    print("check_retract: %d cases, %d worlds (%d problems), %d content rows agree, %d/%d plants caught by their "
          "case, %d by every world" % (len(CASES), runs, len(wp), len(agree), sum(1 for p in pl if p[2]), len(pl),
                                       caught_world))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
