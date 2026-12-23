"""
study.py: the study record read (CC 3.1.12, on rc24 e1bd6b8; the crate's `study` module).

Four families, `study:statement`, `study:comparison`, `study:link` and `study:use` (a `scores` row, wire leaf `study:{kind}:v1`),
are read for each signer apart, by (`iss`, `dimension`, `record`): the rows of one signer on one such key are a GROUP. Within a
group a row replaces every row of the group that it has in its causal past (CC 2.7.7), and no instant decides. The group's heads
are the rows no other row of the group has in its past. ONE HEAD is the signer's record, or the record's END where that head is a
`recants` or a `withdraws`; TWO HEADS or more are no answer until a row names both. This is the rule the crate already reads for
`holon:claim` rows, `claims.claims` (`derived::claims`): it is called, not copied; the key is (dimension, record).

    read(rows)   {(signer, dimension, record): ("one", id) | ("ended", id) | ("no_answer", [ids])}, and the findings of the
                 head rows
    door(row)    the refusal of a ROW from the facts a decoder gives, or None

A row of another signer is in no group but its own and never voids or replaces a record, whatever it names (it may lie on the
path by which a row of the group has another in its past). A row naming a row of another group (another signer's, or the same
signer's other record) changes nothing there and is no refusal. A row waits for the rows it cites (CC 2.7.3) and for no blob: a
row is read whether or not its blob is held, and no rule reads a blob's content. The four findings of a node that checked a
blob it holds (`study_record_not_json`, `study_record_schema`, `study_record_fails`, `study_blob_not_the_rows`) are its own
report beside the row: carried, never a refusal, and they never change an answer.

The door, from facts (the order is this model's: family, score, record, evidence; the first that fails is named):
    study_row_family     the row is not a `scores` row of a study family (`wire_ok`, the decoder's, and the dimension is one of the four)
    study_row_score      a `study` row that is not a recant or a withdrawal states a score other than +1 or -1 (or none)
    study_row_record     `record` is absent or empty or longer than 128 bytes
    study_row_evidence   a row that is not a recant or a withdrawal holds no `evidence_refs` (its first is the record's digest)
What stays the decoder's: that every digest is a `hash-digest` of bytes and never hex, that the first digest is the record's
own, that one signature carries the row and that it names no head.

MUTATIONS (each must change a case of check_study.py):
    door_*                 the named door check is not read
    finding_refuses        a row with a finding is no row (its blob's report refuses the row)
    blob_waits             a row waits for its blob: it is read only where the blob is held
    recant_ends_nothing    a recants or withdraws head is the record, not its end
    cross_group_replaces   a row replaces a row of another group it names (the group is not read apart)
    instant_decides        of two heads the later instant wins
    key_without_record     the group is (iss, dimension): the record is not in the key
    key_without_signer     the group is (dimension, record): two signers share a group
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import claims as CL  # noqa: E402

MUT = set()
FAMILIES = ("study:statement", "study:comparison", "study:link", "study:use")
ENDS = ("recants", "withdraws")
MAX_RECORD = 128


def row(id, signer, dimension="study:statement", record="r1", act="plain", names=(), score=1, record_len=8, evidence=1,
        wire_ok=True, findings=(), blob="held", at=0):
    return {"id": id, "signer": signer, "dimension": dimension, "record": record, "act": act, "names": tuple(names),
            "score": score, "record_len": record_len, "evidence": evidence, "wire_ok": wire_ok, "findings": tuple(findings),
            "blob": blob, "at": at}


def family_of(d):
    return d in FAMILIES or (d.endswith(":v1") and d[:-3] in FAMILIES)


def door(r):
    """The token that refuses the ROW, or None. Findings and the blob are never read here."""
    if "door_family" not in MUT and not (r["wire_ok"] and family_of(r["dimension"])):
        return "study_row_family"
    acts = r["act"] in ("plain", "supersedes")
    if "door_score" not in MUT and acts and r["score"] not in (1, -1):
        return "study_row_score"
    n = r["record_len"]
    if "door_record" not in MUT and (n is None or n < 1 or n > MAX_RECORD):
        return "study_row_record"
    if "door_evidence" not in MUT and acts and r["evidence"] < 1:
        return "study_row_evidence"
    return None


def concluded(rows):
    """The rows read: held (passing the door, no finding refusing) and every row they name held and read. A blob is no name."""
    held = {r["id"]: r for r in rows if door(r) is None and not ("finding_refuses" in MUT and r["findings"])
            and not ("blob_waits" in MUT and r["blob"] != "held")}
    out = {}
    changed = True
    while changed:
        changed = False
        for i, r in held.items():
            if i not in out and all(n in out for n in r["names"]):
                out[i] = r
                changed = True
    return [out[i] for i in sorted(out)]


def read(rows):
    """{(signer, dimension, record): answer}, the answer by `claims.claims` over the rows read, key (dimension, record)."""
    cs = concluded(rows)
    by = {r["id"]: r for r in cs}
    crow = []
    for r in cs:
        key = (r["dimension"], None if "key_without_record" in MUT else r["record"])
        signer = "*" if "key_without_signer" in MUT else r["signer"]
        kind = "plain" if "recant_ends_nothing" in MUT and r["act"] in ENDS else r["act"]
        names = r["names"]
        crow.append(CL.row(r["id"], signer, kind, key, names))
    if "cross_group_replaces" in MUT:
        cs_by = {r["id"]: r for r in cs}
        # a row replaces what it names, in whatever group: the groups are merged by their names
        merged = {}
        for r in crow:
            merged[r["id"]] = dict(r, key=("*", "*"), signer="*")
        crow = list(merged.values())
    CL.MUT.clear()
    got = CL.claims(crow)
    out = {}
    for (signer, key), v in got.items():
        kind, ids = v.split(" ", 1)
        ids = ids.split("+")
        if "instant_decides" in MUT and kind == "split":
            ids = [max(ids, key=lambda i: (by[i]["at"], i))]
            kind = "ended" if by[ids[0]]["act"] in ENDS else "stands"
        word = {"stands": "one", "ended": "ended", "split": "no_answer"}[kind]
        sig = by[ids[0]]["signer"] if signer == "*" else signer
        out[(sig, key[0], key[1])] = (word, ids[0] if word != "no_answer" else ids,
                                      sorted((i, f) for i in ids for f in by[i]["findings"]))
    return out
