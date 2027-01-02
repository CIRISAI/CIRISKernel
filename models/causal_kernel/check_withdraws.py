#!/usr/bin/env python3
"""
check_withdraws.py: who may withdraw a row (withdraws.py; CC 2.4.1.1, rules 0 to 4).

Three checks:
  1. the named case table (CASES): rules 0 to 4, the kept list, the suspended proxy, the wait, the lowest rule, the
     stranger and the owner of a content row's author (no owner arm, Q2);
  2. a bounded sweep (every signer, every flag of the readings, every state of the past of three delegations) against
     an ORACLE written separately (a candidate list read once, not the model's loop);
  3. the takedown: for every case of check_lone_acts.py, a takedown notice is a takedown of its content exactly where
     seat.act_in_force reads it in force;
and the planted breaks of withdraws.py, each of which must change a named case.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/withdraws.json).
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import withdraws as WD  # noqa: E402

R = WD.row
H = "canonical:sha256:aa"
PERSONS = {"A": "pA", "A2": "pA", "S": "pS", "S2": "pS"}
T = R("t", "A", ("S", H))
BASE_N = 36288          # the original sweep's size (the rest of sweep() is the owner arm and recovery)
ADM, KEPT, NOTADM = "admitted", "kept", ("not_admitted",)


def adm(rule, t="t"):
    return ("admitted", t, rule)


def W(**kw):
    kw.setdefault("persons", PERSONS)
    return kw


PAST_T = {("dp", "w"): True, ("da", "w"): True, ("ds", "w"): True}
PROXY = {(H, "P"): "dp"}
DELEG = {("A", "D"): "da", ("S", "D"): "ds"}

CASES = [
    # (name, w, t, readings, want)
    ("rule 1: the key that signed it", R("w", "A"), T, W(), adm(1)),
    ("rule 1: another key of its author's person", R("w", "A2"), T, W(), adm(1)),
    ("a stranger's withdraws is not admitted", R("w", "X"), T, W(), NOTADM),
    ("rule 2: a key it names in subject_key_ids", R("w", "S"), T, W(), adm(2)),
    ("rule 2: another key of the named party's person", R("w", "S2"), T, W(), adm(2)),
    ("rule 2: an affiliation's key it names is barred", R("w", "S"), T, W(affiliations=("S",)), NOTADM),
    ("rule 2: a kept row: the named party may not", R("w", "S"), T, W(kept=("t",)), ("kept",)),
    ("the kept list never bars the author", R("w", "A"), T, W(kept=("t",)), adm(1)),
    # the family model's kept cell (0.6.10, `subject_may_withdraw`: withdraws::kept) is read beside the caller's kept ids
    ("kept table: a named party may not withdraw a row of a family the model keeps (act:ack)",
     R("w", "S"), R("t", "A", ("S", H), family="act:ack"), W(), ("kept",)),
    ("kept table: a named party may withdraw a row of a family the model lets the subject withdraw (chat:general)",
     R("w", "S"), R("t", "A", ("S", H), family="chat:general"), W(), adm(2)),
    ("a leaf vouch (CC 5.1): the key that signed it withdraws it", R("w", "A"), R("t", "A", ("S",), family="mls:leaf_vouch"), W(), adm(1)),
    ("a leaf vouch: the member it names, by a key that did not sign it, does not",
     R("w", "S"), R("t", "A", ("S",), family="mls:leaf_vouch"), W(), ("not_admitted",)),
    ("a leaf vouch: another key of its signer's person does not",
     R("w", "A2"), R("t", "A", ("S",), family="mls:leaf_vouch"), W(persons={"A2": "A"}), ("not_admitted",)),
    ("a leaf vouch: a delegate of its signer does not",
     R("w", "P"), R("t", "A", ("S",), family="mls:leaf_vouch"), W(delegates={("A", "P"): "d"}, past={("d", "w"): True}), ("not_admitted",)),
    ("kept table: the author withdraws a row of a kept family",
     R("w", "A"), R("t", "A", ("S", H), family="act:ack"), W(), adm(1)),
    ("kept table: a per-selector family, the counted arm (admission:unit act=group): kept",
     R("w", "S"), R("t", "A", ("S",), family="admission:unit", selectors=("act=group",)), W(), ("kept",)),
    ("kept table: a per-selector family, no selector presented: kept (unresolvable, fail closed)",
     R("w", "S"), R("t", "A", ("S",), family="admission:unit"), W(), ("kept",)),
    ("kept table: a per-selector family, another arm (the `*` arm lets the subject withdraw)",
     R("w", "S"), R("t", "A", ("S",), family="admission:unit", selectors=("act=person",)), W(), adm(2)),
    # rc26 re-pin (CC 2.4.1.1, 3.1.3): a roster row the subject names is withdrawn by the named party where the act is its own
    ("kept table: group:roster, the act is the named party's own: not kept (CC 2.4.1.1)",
     R("w", "S"), R("t", "A", ("S",), family="group:roster", selectors=("act=own",)), W(), adm(2)),
    ("kept table: group:roster, no act presented: kept (unresolvable, fail closed)",
     R("w", "S"), R("t", "A", ("S",), family="group:roster"), W(), ("kept",)),
    # CC 3.3.6.4: only the key that signed an answer withdraws it
    ("kept table: objection:{state}, a named party may not withdraw an answer (CC 3.3.6.4)",
     R("w", "S"), R("t", "A", ("S",), family="objection:assent:v1"), W(), ("kept",)),
    ("kept table: objection:{state}, the signer of the answer withdraws it",
     R("w", "A"), R("t", "A", ("S",), family="objection:assent:v1"), W(), adm(1)),
    ("kept table: a family no pattern matches is kept (fail closed)",
     R("w", "S"), R("t", "A", ("S",), family="no_such_family:x:y:z:w"), W(), ("kept",)),
    ("rule 3: a proxy with a live delegation chain to the hash, in w's past",
     R("w", "P"), T, W(proxies=PROXY, past=PAST_T), adm(3)),
    ("rule 3: the delegation is not in w's past: not admitted",
     R("w", "P"), T, W(proxies=PROXY, past={("dp", "w"): False}), NOTADM),
    ("rule 3: the past cannot tell where the delegation stands: the answer waits on it",
     R("w", "P"), T, W(proxies=PROXY, past={}), ("wait", "dp")),
    ("rule 3: suspended while two bindings for the hash compete (CC 3.3.14, Q3)",
     R("w", "P"), T, W(proxies=PROXY, past=PAST_T, competing=(H,)), NOTADM),
    ("rule 3: a kept row: the proxy may not", R("w", "P"), T, W(proxies=PROXY, past=PAST_T, kept=("t",)), ("kept",)),
    ("rule 3: no delegation, no proxy", R("w", "P"), T, W(), NOTADM),
    ("rule 4: a delegate of the author", R("w", "D"), T, W(delegates={("A", "D"): "da"}, past=PAST_T), adm(4)),
    ("rule 4: a delegate of a named party", R("w", "D"), T, W(delegates={("S", "D"): "ds"}, past=PAST_T), adm(4)),
    ("rule 4: the kept list binds a delegate of a named party as it binds the party",
     R("w", "D"), T, W(delegates={("S", "D"): "ds"}, past=PAST_T, kept=("t",)), ("kept",)),
    ("rule 4: the author's delegate is not barred by the kept list, as the author is not",
     R("w", "D"), T, W(delegates={("A", "D"): "da"}, past=PAST_T, kept=("t",)), adm(4)),
    ("rule 4: a delegate of a stranger is no party", R("w", "D"), T, W(delegates={("X", "D"): "dx"}, past={("dx", "w"): True}),
     NOTADM),
    ("rule 4: a delegate of an affiliation named in the row: nobody acts for it",
     R("w", "D"), T, W(delegates={("S", "D"): "ds"}, past=PAST_T, affiliations=("S",)), NOTADM),
    ("rule 4: a delegation the past cannot place, on a kept row, still waits where nothing else decides",
     R("w", "D"), T, W(delegates={("S", "D"): "ds"}, past={}, kept=("t",)), ("wait", "ds")),
    ("rule 0: a cosigned row is not withdrawn by its author alone", R("w", "A"), dict(T, cosigned=True), W(), NOTADM),
    ("rule 0: nor by a subject", R("w", "S"), dict(T, cosigned=True), W(), NOTADM),
    ("rule 0: the quorum withdraws it", R("w", "Q", quorum=True), dict(T, cosigned=True), W(), adm(0)),
    ("rule 4, owner-binding recovery (TEXT + as shipped): a delegate holding owner_binding_recovery with a WA finding, against a live owner-binding",
     R("w", "D"), R("t", "A", ("S",), owner_binding=True), W(recoveries={("A", "D"): "dr"}, past={("dr", "w"): True}), adm(4)),
    ("owner-binding recovery is read only against an owner-binding row",
     R("w", "D"), T, W(recoveries={("A", "D"): "dr"}, past={("dr", "w"): True}), NOTADM),
    ("owner-binding recovery not presented (no scope or no WA finding): fails closed",
     R("w", "D"), R("t", "A", ("S",), owner_binding=True), W(past={("dr", "w"): True}), NOTADM),
    ("a canonical_binding admits nothing (CC 3.3.14): the signer bound to the hash the row names is no party",
     R("w", "B"), T, W(bindings={"B": H}), NOTADM),
    ("which rule: the lowest that admits it (the author is also named)", R("w", "A"), R("t", "A", ("A",)), W(), adm(1)),
    ("rule 5 (rc23): the owner of the agent key that signed t; its head names the binding, in t's past",
     R("w", "O", head="b"), R("t", "A", agent=True), W(owner_at_head={("b", "A"): ("O", ("b",))}, past={("b", "t"): True}),
     adm(5)),
    ("rule 5: a trace of the agent is withdrawn by its owner too",
     R("w", "O", head="b"), R("tr", "A", agent=True), W(owner_at_head={("b", "A"): ("O", ("b",))}, past={("b", "tr"): True}),
     adm(5, "tr")),
    ("rule 5: a binding the withdrawal does not name in its head is no arm",
     R("w", "O", head="h"), R("t", "A", agent=True), W(owner_at_head={("b", "A"): ("O", ("b",))}, past={("b", "t"): True}),
     NOTADM),
    ("rule 5: the head names another row than the binding it reads: no arm",
     R("w", "O", head="h"), R("t", "A", agent=True), W(owner_at_head={("h", "A"): ("O", ("b",))}, past={("b", "t"): True}),
     NOTADM),
    ("rule 5: a binding ended before t (not live at the head, no owner there) reaches nothing the agent signed after",
     R("w", "O", head="b"), R("t", "A", agent=True), W(past={("b", "t"): True}), NOTADM),
    ("rule 5: a later owner does not reach rows signed before its binding (the binding is not in t's past)",
     R("w", "O2", head="b2"), R("t", "A", agent=True),
     W(owner_at_head={("b2", "A"): ("O2", ("b2",))}, past={("b2", "t"): False}), NOTADM),
    ("rule 5: two owners at the head: nobody (the caller's reading gives none)",
     R("w", "O", head="b"), R("t", "A", agent=True), W(past={("b", "t"): True}), NOTADM),
    ("rule 5: where the past cannot tell whether the binding is in t's past, the answer waits on it",
     R("w", "O", head="b"), R("t", "A", agent=True), W(owner_at_head={("b", "A"): ("O", ("b",))}, past={}), ("wait", "b")),
    ("rule 5: a cosigned t is out of its reach (rule 0)",
     R("w", "O", head="b"), R("t", "A", agent=True, cosigned=True),
     W(owner_at_head={("b", "A"): ("O", ("b",))}, past={("b", "t"): True}), NOTADM),
    ("rule 5: the kept list binds it no more than it binds rule 1 (the text): a kept t is still the owner's to withdraw",
     R("w", "O", head="b"), R("t", "A", agent=True), W(owner_at_head={("b", "A"): ("O", ("b",))}, past={("b", "t"): True},
                                                       kept=("t",)), adm(5)),
    ("rule 5: t signed by a node key is not reached (it is no agent)",
     R("w", "O", head="b"), R("t", "A"), W(owner_at_head={("b", "A"): ("O", ("b",))}, past={("b", "t"): True}), NOTADM),
    ("rule 5: a key that is not the owner is no party",
     R("w", "X", head="b"), R("t", "A", agent=True), W(owner_at_head={("b", "A"): ("O", ("b",))}, past={("b", "t"): True}),
     NOTADM),
    ("rule 5: the owner has two live rows (room scope and federation); the head names either: admitted (F2)",
     R("w", "O", head="b2"), R("t", "A", agent=True),
     W(owner_at_head={("b2", "A"): ("O", ("b", "b2"))}, past={("b2", "t"): True}), adm(5)),
    ("rule 5: the head names the other of the owner's two rows: admitted (F2)",
     R("w", "O", head="b"), R("t", "A", agent=True),
     W(owner_at_head={("b", "A"): ("O", ("b", "b2"))}, past={("b", "t"): True}), adm(5)),
    ("rule 5: the head is neither of the owner's rows: no arm (F2)",
     R("w", "O", head="h"), R("t", "A", agent=True),
     W(owner_at_head={("h", "A"): ("O", ("b", "b2"))}, past={("h", "t"): True}), NOTADM),
    ("wait: the least id among several pending rows (F11), rule 4 and rule 5 pending alike",
     R("w", "O", head="b"), R("t", "A", agent=True),
     W(owner_at_head={("b", "A"): ("O", ("b",))}, delegates={("A", "O"): "a0"}, past={}), ("wait", "a0")),
    ("wait: the least id among several pending rows (F11), the binding the least",
     R("w", "O", head="a"), R("t", "A", agent=True),
     W(owner_at_head={("a", "A"): ("O", ("a",))}, delegates={("A", "O"): "z9"}, past={}), ("wait", "a")),
    ("owner-binding recovery: the wait names the least pending row among the author's and a named party's",
     R("w", "D"), R("t", "A", ("S",), owner_binding=True),
     W(recoveries={("A", "D"): "r2", ("S", "D"): "r1"}, past={}), ("wait", "r1")),
]

PLANTS = ("stranger_admitted", "leaf_vouch_by_person", "owner_node_reached", "owner_past_unread", "owner_head_unnamed", "owner_signer_unread", "owner_kept_bars",
          "owner_arm_unread", "quorum_open", "rule0_any_cosigner", "person_unread",
          "affiliation_read", "kept_unread", "kept_binds_author", "kept_unbinds_delegate", "proxy_unread",
          "proxy_competing_unread", "delegate_unread", "delegate_past_unread", "wait_unread", "rule_highest",
          "delegate_of_stranger", "takedown_unforced", "binding_admits", "recovery_unscoped",
          "table_kept_unread")


# ---- the oracle: the candidates read once -------------------------------------------------------------------
def oracle(w, t, Wd):
    s, subj = w["signer"], t["subjects"]
    group = lambda k: (Wd.get("persons") or {}).get(k, k)
    aff, comp = Wd.get("affiliations") or (), Wd.get("competing") or ()
    prox, dele, past = Wd.get("proxies") or {}, Wd.get("delegates") or {}, Wd.get("past") or {}
    if t["cosigned"]:
        return adm(0, t["id"]) if w["quorum"] else NOTADM
    cands = []                                  # (rule, delegation id or None, bound by the kept list)
    if group(t["signer"]) == group(s):
        cands.append((1, None, False))
    if s not in aff and any(group(n) == group(s) for n in subj):
        cands.append((2, None, True))
    cands += [(3, prox[(n, s)], True) for n in subj if n not in comp and (n, s) in prox]
    rec = Wd.get("recoveries") or {}
    if t.get("owner_binding"):
        cands += [(4, rec[(f, s)], f != t["signer"]) for f in (t["signer"],) + tuple(n for n in subj if n not in aff)
                  if (f, s) in rec]
    oh = (Wd.get("owner_at_head") or {}).get((w.get("head"), t["signer"]))
    if oh and t["agent"] and oh[0] == s and w["head"] in oh[1]:
        cands.append((5, w["head"], False))
    if (t["signer"], s) in dele:
        cands.append((4, dele[(t["signer"], s)], False))
    cands += [(4, dele[(n, s)], True) for n in subj if n not in aff and (n, s) in dele]
    kept = t["id"] in (Wd.get("kept") or ())
    pk = lambda c: (c[1], t["id"]) if c[0] == 5 else (c[1], w["id"])
    live = [c for c in cands if c[1] is None or past.get(pk(c)) is True]
    free = [c for c in live if not (c[2] and kept)]
    if free:
        return adm(min(c[0] for c in free), t["id"])
    if live:
        return ("kept",)
    pending = [c[1] for c in cands if c[1] is not None and pk(c) not in past]
    return ("wait", min(pending)) if pending else NOTADM


def sweep():
    """Every signer, flag and past state of a small world: (w, t, readings) triples. The first BASE_N are the
    original world (rules 0 to 4); the rest add the owner arm (rule 5: `owner_at_head` as a set of rows, the
    withdrawal's head, `T.agent`) and owner-binding recovery (`recoveries`, `T.owner_binding`)."""
    out = []
    pasts = list(itertools.product((True, False, None), repeat=3))
    for sig, (cos, quo), kept, comp, aff, px, da, ds, ps in itertools.product(
            ("A", "A2", "S", "S2", "P", "D", "X"), ((False, False), (True, False), (True, True)), (False, True),
            (False, True), (False, True), (False, True), (False, True), (False, True), pasts):
        W_ = {"persons": PERSONS, "affiliations": ("S",) if aff else (), "competing": (H,) if comp else (),
              "kept": ("t",) if kept else (), "proxies": PROXY if px else {},
              "delegates": {k: v for k, v, on in ((("A", "D"), "da", da), (("S", "D"), "ds", ds)) if on},
              "past": {(d, "w"): v for d, v in zip(("dp", "da", "ds"), ps) if v is not None}}
        out.append((R("w", sig, quorum=quo), dict(T, cosigned=cos), W_))
    assert len(out) == BASE_N
    owners = (None, ("O", ("b",)), ("O", ("b", "b2")))
    for sig, (cos, quo), kept, aff, head, oah, agent, ob, rec, ps in itertools.product(
            ("A", "S", "D", "O", "X"), ((False, False), (True, False), (True, True)), (False, True), (False, True),
            (None, "b", "b2"), owners, (False, True), (False, True), (False, True),
            itertools.product((True, False, None), repeat=3)):
        W_ = {"persons": PERSONS, "affiliations": ("S",) if aff else (), "kept": ("t",) if kept else (),
              "owner_at_head": {(h, "A"): oah for h in ("b", "b2")} if oah else {},
              "recoveries": {("A", "D"): "dr", ("S", "D"): "ds"} if rec else {},
              "delegates": {("A", "O"): "da"},
              "past": {k: v for k, v in zip((("b", "t"), ("b2", "t"), ("dr", "w")), ps) if v is not None}}
        if rec:
            W_["past"].update({("ds", "w"): True} if ps[2] else {})
        if ps[2] is not None:
            W_["past"][("da", "w")] = ps[2]
        out.append((R("w", sig, quorum=quo, head=head), dict(T, cosigned=cos, agent=agent, owner_binding=ob), W_))
    return out


def sweep_problems():
    bad = []
    for w, t, Wd in sweep():
        got, want = WD.admits(w, t, Wd), oracle(w, t, Wd)
        if got != want:
            bad.append("sweep %s %s %s: model %s, oracle %s" % (w, t["cosigned"], Wd, got, want))
            if len(bad) > 3:
                break
    return bad


def takedown_problems():
    import check_lone_acts as LA
    CK = LA.CK
    bad, n = [], 0
    for name, rows, concl, force in LA.CASES:
        S = CK.concluded(CK.kept(list(rows)), LA.RULE)
        for a in sorted(force):
            r = S.by.get(a)
            if r is None or LA.ST.family(r) != "takedown_notice" or not r.get("of"):
                continue
            n += 1
            if (a in WD.taken_down(S, r["of"])) != force[a]:
                bad.append("%s: takedown %s: taken_down %s, in force %s" % (name, a, WD.taken_down(S, r["of"]), force[a]))
    if not n:
        bad.append("no takedown case read")
    return bad


def misses(plant=None):
    saved = set(WD.MUT)
    if plant:
        WD.MUT.add(plant)
    try:
        hit = ["%s: got %s" % (name, WD.admits(w, t, Wd)) for name, w, t, Wd, want in CASES
               if WD.admits(w, t, Wd) != want]
        if plant == "takedown_unforced":
            hit += takedown_problems()
        return hit
    finally:
        WD.MUT.clear()
        WD.MUT |= saved


def fixture():
    """The case table for the crate: each case's rows and readings (as lists), and the model's answer; and a sample of
    the sweep (every 53rd triple)."""
    def enc(w, t, Wd):
        return {"w": dict(w, subjects=list(w["subjects"])), "t": dict(t, subjects=list(t["subjects"])),
                "persons": dict(Wd.get("persons") or {}), "affiliations": list(Wd.get("affiliations") or ()),
                "proxies": [[h, s, d] for (h, s), d in sorted((Wd.get("proxies") or {}).items())],
                "delegates": [[f, s, d] for (f, s), d in sorted((Wd.get("delegates") or {}).items())],
                "recoveries": [[f, s, d] for (f, s), d in sorted((Wd.get("recoveries") or {}).items())],
                "owner_at_head": [[h, a, o, sorted(b)] for (h, a), (o, b) in sorted((Wd.get("owner_at_head") or {}).items())],
                "competing": list(Wd.get("competing") or ()), "kept": list(Wd.get("kept") or ()),
                "past": [[d, w_, v] for (d, w_), v in sorted((Wd.get("past") or {}).items())]}
    cases = [dict(enc(w, t, Wd), name=name, want=list(WD.admits(w, t, Wd))) for name, w, t, Wd, _ in CASES]
    cases += [dict(enc(w, t, Wd), name="sweep %d" % i, want=list(WD.admits(w, t, Wd)))
              for i, (w, t, Wd) in enumerate(sweep()) if i % (53 if i < BASE_N else 401) == 0]
    return {"source": "models/causal_kernel/check_withdraws.py", "cases": cases}


def main():
    problems = ["%s: got %s" % (n, WD.admits(w, t, Wd)) for n, w, t, Wd, want in CASES if WD.admits(w, t, Wd) != want]
    problems += sweep_problems() + takedown_problems()
    caught = 0
    for p in PLANTS:
        h = misses(p)
        caught += bool(h)
        print("  plant %-24s %s" % (p, "caught by %d cases, first: %s" % (len(h), h[0][:120]) if h else "NOT CAUGHT"))
        if not h:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d sweep worlds, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(sweep()), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
