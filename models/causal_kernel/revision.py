"""
revision.py: the head of a file's revision chain (rust `content::revision_head`).

Rows: {id, signer, prev}, content rows; `prev` the ids a `file:v1` names as the revision it replaces (a rename, a
replacement and a move each ride it). `persons` maps a key to its person. A row r is a revision of its predecessor p
(an id in r.prev) only where r's signer is a key of p's author (the same person: `withdraws.same_author`, rule 1's
reading): a row by another person that names p is NOT a revision of p's chain; it is ignored for the head and begins a
chain of its own. The chain of a member is the rows joined by revision edges, walked both ways. Its heads are the
members no held revision of the chain succeeds: one head is the answer, several are contested (both or neither, none
picked), and a row naming all of them in `prev` is a successor of each, so the one head. A `prev` not held on any member
of the chain makes the answer wait on the least such id, before anything else; a member not held waits on itself.

Answers: ("head", id) | ("contested", ids) | ("waits", id).

Planted breaks (MUT), each must change a case of check_revision.py:
    key_not_person     the same signing key extends a chain, two keys of one person do not
    any_person         any signer extends a chain (the person is unread)
    contested_picked   of several heads the least id is the head
    wait_unread        a prev that is not held is ignored
    first_prev_only    only the first of a row's `prev` is a predecessor (a merge names one branch)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

MUT = set()


def row(id, signer, prev=()):
    return {"id": id, "signer": signer, "prev": tuple(prev)}


def revision_head(rows, chain, persons):
    by = {r["id"]: r for r in rows}
    if chain not in by:
        return ("waits", chain)

    def author(a, b):
        if "any_person" in MUT:
            return True
        if "key_not_person" in MUT:
            return a == b
        return a == b or (persons.get(a) is not None and persons.get(a) == persons.get(b))

    def preds(r):
        return r["prev"][:1] if "first_prev_only" in MUT else r["prev"]

    def edge(r, p):
        return p["id"] in preds(r) and author(p["signer"], r["signer"])

    members, todo, missing = set(), [chain], []
    while todo:
        i = todo.pop()
        if i in members:
            continue
        members.add(i)
        r = by[i]
        for p in preds(r):
            if p not in by:
                missing.append(p)
            elif edge(r, by[p]):
                todo.append(p)
        todo += [s["id"] for s in rows if edge(s, r)]
    if missing and "wait_unread" not in MUT:
        return ("waits", min(missing))
    heads = sorted(i for i in members if not any(edge(by[j], by[i]) for j in members))
    if len(heads) == 1 or ("contested_picked" in MUT and heads):
        return ("head", heads[0])
    return ("contested", tuple(heads))
