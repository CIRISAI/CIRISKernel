"""
claims.py: a signer's claim for a key, and who may end it (rust `derived::claims` and `derived::claims_withdrawn`).

Rows: {id, signer, kind, key, names, subjects}. Rows are grouped by (signer, key); a group's heads are the rows no other
row of the group has in its causal past (through the names of any row). One head stands, or ends the claim where it is
a `recants` or a `withdraws`; several are a split.

`claims_withdrawn` adds the withdrawal of a claim by another key (CC 2.4.1.1; the family model's `withdraws_by` for a
`config:{scope}` row is {attester, subject}): a `withdraws` row w of another signer that names claim row t joins t's
group where `withdraws.admits(w, t)` admits it (the one reading of who may withdraw), `subjects` being the keys the claim
row is about. A refusal, a wait or a row not held leaves the claim standing. It does not change which signer's claim wins.

Planted breaks (MUT), each must change a case of check_claims.py:
    subject_unread     a withdrawal of another signer never ends a claim (the reading before 0.6.8)
    any_signer         any other signer's withdrawal that names the claim ends it
    recant_foreign     another signer's `recants` ends a claim as its withdrawal does
    names_unread       a withdrawal of another signer ends every claim of the group's key, named or not
    foreign_withdraw_is_claim  an admitted withdrawal of another's claim also stays a claim in its own signer's group
                       (the reading before 0.6.9b: a node's value row concurrent with it was "two things")

An admitted withdrawal of another signer's claim ends that claim and is no claim of its own signer's: it leaves its own
signer's group for the key, unless it also names a row of that group.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import withdraws as WD  # noqa: E402

MUT = set()


def row(id, signer, kind, key=None, names=(), subjects=()):
    return {"id": id, "signer": signer, "kind": kind, "key": key, "names": tuple(names), "subjects": tuple(subjects)}


def past(rows):
    """id -> the ids in its causal past (through the names of any held row)."""
    by = {r["id"]: r for r in rows}
    memo = {}

    def up(i):
        if i not in memo:
            memo[i] = set()
            for n in by[i]["names"] if i in by else ():
                if n in by:
                    memo[i] |= {n} | up(n)
        return memo[i]
    return {r["id"]: up(r["id"]) for r in rows}


def claims(rows, W=None, withdrawn=False):
    """{(signer, key): "stands x" | "ended x" | "split x+y"}."""
    anc = past(rows)
    by = {r["id"]: r for r in rows}
    groups = {}
    for r in rows:
        if r["key"] is not None:
            groups.setdefault((r["signer"], r["key"]), []).append(r["id"])
    foreign = set()
    if withdrawn and "subject_unread" not in MUT:
        for w in rows:
            ends = w["kind"] == "withdraws" or ("recant_foreign" in MUT and w["kind"] == "recants")
            if not ends:
                continue
            for t in rows:
                if t["key"] is None or t["signer"] == w["signer"]:
                    continue
                if t["id"] not in w["names"] and "names_unread" not in MUT:
                    continue
                ok = "any_signer" in MUT or WD.admits(WD.row(w["id"], w["signer"]), WD.row(t["id"], t["signer"], t["subjects"]), W or {})[0] == "admitted"
                if ok and w["id"] not in groups.setdefault((t["signer"], t["key"]), []):
                    groups[(t["signer"], t["key"])].append(w["id"])
                if ok:
                    foreign.add(w["id"])
        for wid in sorted(foreign):
            w = by[wid]
            own_named = any(r["signer"] == w["signer"] and r["id"] != wid and r["key"] is not None and r["id"] in w["names"] for r in rows)
            g = groups.get((w["signer"], w["key"]))
            if "foreign_withdraw_is_claim" not in MUT and w["key"] is not None and not own_named and g is not None:
                g.remove(wid)
                if not g:
                    del groups[(w["signer"], w["key"])]
    out = {}
    for k, g in sorted(groups.items()):
        heads = sorted(i for i in g if not any(i in anc[j] for j in g if j != i))
        if len(heads) == 1:
            out[k] = ("ended " if by[heads[0]]["kind"] in ("recants", "withdraws") else "stands ") + heads[0]
        else:
            out[k] = "split " + "+".join(heads)
    return out
