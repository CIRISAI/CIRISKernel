#!/usr/bin/env python3
"""
check_study.py: the study record read (CC 3.1.12; study.py, the crate's `study` module).

  1. CASES: each sentence of the section as a case (a group's heads; an end; two heads and the row that names both; no instant;
     another signer's rows; a ref to another group; the four families apart; a blob never waited for; findings carried);
  2. DOOR: the four refusals of a row from the facts a decoder supplies, and what is never a refusal;
  3. the sweep: every small world of a signer's group (acts, names), a row of another signer on the path, in every order of
     arrival and over every subset held, against an oracle written apart (set closure of the names, heads by definition);
  4. the planted breaks of study.py, each paired with a case that must change.
`fixture()` is the table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/study.json).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import study as ST  # noqa: E402

R = ST.row
K = lambda s, d="study:statement", r="r1": (s, d, r)


def one(i):
    return ("one", i, [])


def ended(i):
    return ("ended", i, [])


def split(*ids):
    return ("no_answer", sorted(ids), [])


CASES = [
    ("one row is the signer's record", [R("a", "s")], {K("s"): one("a")}),
    ("a row that names its earlier row replaces it", [R("a", "s"), R("b", "s", act="supersedes", names=["a"])], {K("s"): one("b")}),
    ("a replacement through a row between", [R("a", "s"), R("b", "s", names=["a"]), R("c", "s", names=["b"])], {K("s"): one("c")}),
    ("a recants that is the one head is the record's end", [R("a", "s"), R("b", "s", act="recants", names=["a"])], {K("s"): ended("b")}),
    ("a withdraws that is the one head is the record's end", [R("a", "s"), R("b", "s", act="withdraws", names=["a"])],
     {K("s"): ended("b")}),
    ("no row a recants replaced comes back", [R("a", "s"), R("b", "s", act="recants", names=["a"])], {K("s"): ended("b")}),
    ("a new row after an end names it and is the record", [R("a", "s"), R("b", "s", act="withdraws", names=["a"]),
                                                          R("c", "s", names=["b"])], {K("s"): one("c")}),
    ("two heads are no answer", [R("a", "s"), R("b", "s")], {K("s"): split("a", "b")}),
    ("two heads that both name an earlier row are no answer", [R("a", "s"), R("b", "s", names=["a"]), R("c", "s", names=["a"])],
     {K("s"): split("b", "c")}),
    ("three heads are no answer", [R("a", "s"), R("b", "s"), R("c", "s")], {K("s"): split("a", "b", "c")}),
    ("a row that names both heads is the one head", [R("a", "s"), R("b", "s"), R("c", "s", names=["a", "b"])], {K("s"): one("c")}),
    ("a recants that names both heads ends the record", [R("a", "s"), R("b", "s"), R("c", "s", act="recants", names=["a", "b"])],
     {K("s"): ended("c")}),
    ("a recants beside another head leaves two heads", [R("a", "s"), R("b", "s"), R("c", "s", act="recants", names=["a"])],
     {K("s"): split("b", "c")}),
    ("no instant decides between two heads", [R("a", "s", at=1), R("b", "s", at=9)], {K("s"): split("a", "b")}),
    ("a later instant does not replace an earlier row it does not name", [R("a", "s", at=9), R("b", "s", at=1, names=["a"])],
     {K("s"): one("b")}),
    ("another signer's row on the same key is a record of its own", [R("a", "s"), R("t1", "t")],
     {K("s"): one("a"), K("t"): one("t1")}),
    ("another signer's row naming the record never replaces it", [R("a", "s"), R("t1", "t", names=["a"])],
     {K("s"): one("a"), K("t"): one("t1")}),
    ("another signer's recants naming the record never ends it", [R("a", "s"), R("t1", "t", act="recants", names=["a"])],
     {K("s"): one("a"), K("t"): ended("t1")}),
    ("another signer's withdraws naming the record never ends it", [R("a", "s"), R("t1", "t", act="withdraws", names=["a"])],
     {K("s"): one("a"), K("t"): ended("t1")}),
    ("a row of another signer on the path puts the earlier row in the past", [R("a", "s"), R("t1", "t", names=["a"]),
                                                                          R("b", "s", names=["t1"])], {K("s"): one("b"), K("t"): one("t1")}),
    ("a ref to another record of the same signer has no effect", [R("a", "s"), R("b", "s", record="r2", names=["a"])],
     {K("s"): one("a"), K("s", r="r2"): one("b")}),
    ("a recants of another record acts in its own group only", [R("a", "s"), R("b", "s", record="r2", act="recants", names=["a"])],
     {K("s"): one("a"), K("s", r="r2"): ended("b")}),
    ("a ref to another record is no door refusal", [R("a", "s", record="r2"), R("b", "s", names=["a"])],
     {K("s", r="r2"): one("a"), K("s"): one("b")}),
    ("the four families are four groups", [R("a", "s", dimension="study:statement"), R("b", "s", dimension="study:comparison"),
                                           R("c", "s", dimension="study:link"), R("d", "s", dimension="study:use")],
     {K("s", "study:statement"): one("a"), K("s", "study:comparison"): one("b"), K("s", "study:link"): one("c"),
      K("s", "study:use"): one("d")}),
    ("a row waits for the rows it cites", [R("a", "s", names=["zz"])], {}),
    ("a row waits for a cited row the door refused", [R("a", "s", score=0), R("b", "s", names=["a"])], {}),
    ("a row waits for a cited row that waits", [R("a", "s", names=["zz"]), R("b", "s", names=["a"])], {}),
    ("a row whose blob is not held is read", [R("a", "s", blob="not_held")], {K("s"): one("a")}),
    ("a row whose blob is unreadable is read", [R("a", "s", blob="unreadable")], {K("s"): one("a")}),
    ("a row whose blob is not held is replaced by a row that names it", [R("a", "s", blob="not_held"), R("b", "s", names=["a"])],
     {K("s"): one("b")}),
    ("a finding is carried with the head", [R("a", "s", findings=["study_record_fails"])],
     {K("s"): ("one", "a", [("a", "study_record_fails")])}),
    ("every finding of a node's report is carried and no row is refused", [R("a", "s", findings=["study_record_not_json",
                                                                                                   "study_blob_not_the_rows"])],
     {K("s"): ("one", "a", [("a", "study_blob_not_the_rows"), ("a", "study_record_not_json")])}),
    ("a finding changes no answer: two heads, each with one", [R("a", "s", findings=["study_record_schema"]), R("b", "s")],
     {K("s"): ("no_answer", ["a", "b"], [("a", "study_record_schema")])}),
    ("a replaced row's finding is not carried", [R("a", "s", findings=["study_record_fails"]), R("b", "s", names=["a"])],
     {K("s"): one("b")}),
    ("an ended record carries the end row's findings", [R("a", "s"), R("b", "s", act="recants", names=["a"],
                                                                         findings=["study_record_schema"])],
     {K("s"): ("ended", "b", [("b", "study_record_schema")])}),
]

DOOR = [  # (name, facts, want): facts overrides of the row's defaults
    ("a well-formed statement passes", {}, None),
    ("a score of -1 passes", {"score": -1}, None),
    ("a row of another family is refused", {"dimension": "scores:x"}, "study_row_family"),
    ("a row the decoder says is not a scores row of the leaf is refused", {"wire_ok": False}, "study_row_family"),
    ("the wire leaf spelling passes", {"dimension": "study:link:v1"}, None),
    ("a score of 0 is refused", {"score": 0}, "study_row_score"),
    ("a score of 2 is refused", {"score": 2}, "study_row_score"),
    ("a row with no score is refused", {"score": None}, "study_row_score"),
    ("a recants with no score passes", {"act": "recants", "score": None, "evidence": 0}, None),
    ("a withdraws with no evidence passes", {"act": "withdraws", "score": None, "evidence": 0}, None),
    ("a supersedes is read as a statement", {"act": "supersedes", "score": 5}, "study_row_score"),
    ("a record of 128 bytes passes", {"record_len": 128}, None),
    ("a record of 129 bytes is refused", {"record_len": 129}, "study_row_record"),
    ("an empty record is refused", {"record_len": 0}, "study_row_record"),
    ("a row with no record is refused", {"record_len": None}, "study_row_record"),
    ("a recants with no record is refused", {"act": "recants", "record_len": None}, "study_row_record"),
    ("a row with no evidence_refs is refused", {"evidence": 0}, "study_row_evidence"),
    ("a row with one evidence ref passes", {"evidence": 1}, None),
    ("the family is read before the score", {"wire_ok": False, "score": 0}, "study_row_family"),
    ("the score is read before the record", {"score": 0, "record_len": 0}, "study_row_score"),
    ("the record is read before the evidence", {"record_len": 0, "evidence": 0}, "study_row_record"),
    ("a finding is no refusal", {"findings": ["study_record_fails"]}, None),
    ("a blob not held is no refusal", {"blob": "not_held"}, None),
]

PLANTS = [
    ("door_family", "door: a row of another family is refused"),
    ("door_score", "door: a score of 0 is refused"),
    ("door_record", "door: a record of 129 bytes is refused"),
    ("door_evidence", "door: a row with no evidence_refs is refused"),
    ("finding_refuses", "a finding is carried with the head"),
    ("blob_waits", "a row whose blob is not held is read"),
    ("recant_ends_nothing", "a recants that is the one head is the record's end"),
    ("cross_group_replaces", "a ref to another record of the same signer has no effect"),
    ("instant_decides", "no instant decides between two heads"),
    ("key_without_record", "a ref to another record of the same signer has no effect"),
    ("key_without_signer", "another signer's row on the same key is a record of its own"),
]


def got(rows):
    return ST.read(rows)


def problems_of_cases():
    bad = []
    for n, rows, want in CASES:
        g = got(rows)
        if {k: v for k, v in g.items()} != {k: (v[0], v[1], v[2]) for k, v in want.items()}:
            bad.append("%s: model %r, want %r" % (n, g, want))
    for n, facts, want in DOOR:
        r = R("a", "s", **facts)
        d = ST.door(r)
        if d != want:
            bad.append("door: %s: model %r, want %r" % (n, d, want))
    return bad + problems_of_sweep()


# the oracle, apart from the model: names closed by set union to a fixed point; the rows read by depth; heads by definition
def oracle(rows):
    ids = {r["id"] for r in rows}
    read = {}
    todo = [r for r in rows]
    for _ in range(len(rows) + 1):
        for r in todo:
            if r["id"] not in read and all(n in read for n in r["names"]):
                read[r["id"]] = r
    past = {i: set(read[i]["names"]) for i in read}
    for _ in range(len(read)):
        for i in past:
            for j in list(past[i]):
                past[i] |= past[j]
    groups = {}
    for i, r in read.items():
        groups.setdefault((r["signer"], r["dimension"], r["record"]), []).append(i)
    out = {}
    for k, g in groups.items():
        heads = sorted(i for i in g if all(i not in past[j] for j in g))
        if len(heads) == 1:
            out[k] = ("ended" if read[heads[0]]["act"] in ST.ENDS else "one", heads[0], [])
        else:
            out[k] = ("no_answer", heads, [])
    return out


def worlds():
    for bn in ((), ("a",)):
        for cn_ in itertools.chain.from_iterable(itertools.combinations(("a", "b", "x"), k) for k in range(4)):
            for xn in ((), ("a",), ("b",), ("a", "b")):
                for ca in ("plain", "recants", "withdraws"):
                    for ba in ("plain", "supersedes"):
                        yield [R("a", "s"), R("b", "s", act=ba, names=bn), R("c", "s", act=ca, names=cn_),
                               R("x", "t", names=xn), R("y", "s", record="r2", names=("a",))]


def problems_of_sweep():
    bad, n = [], 0
    for rows in worlds():
        subsets = itertools.chain.from_iterable(itertools.combinations(rows, k) for k in range(len(rows) + 1))
        for sub in subsets:
            sub = list(sub)
            want = oracle(sub)
            for order in (sub, list(reversed(sub))):
                g = got(order)
                n += 1
                if g != want:
                    bad.append("sweep: %s: model %r, oracle %r" % ([(r["id"], r["names"]) for r in order], g, want))
                    if len(bad) > 5:
                        return bad
    problems_of_sweep.worlds = n
    return bad


def misses(plant=None):
    ST.MUT.clear()
    if plant:
        ST.MUT.add(plant)
    try:
        return problems_of_cases()
    finally:
        ST.MUT.clear()


def fixture():
    def enc(r):
        return dict(r, names=list(r["names"]), findings=list(r["findings"]))
    return {"source": "models/causal_kernel/check_study.py",
            "cases": [{"name": n, "rows": [enc(r) for r in rows],
                       "want": [[k[0], k[1], k[2], v[0], v[1], [list(f) for f in v[2]]] for k, v in sorted(want.items())]}
                      for n, rows, want in CASES],
            "door": [{"name": n, "row": enc(R("a", "s", **facts)), "want": want} for n, facts, want in DOOR],
            "sample": [{"name": "sweep %d" % i, "rows": [enc(r) for r in rows],
                        "want": [[k[0], k[1], k[2], v[0], v[1], []] for k, v in sorted(oracle(rows).items())]}
                       for i, rows in enumerate(itertools.islice(worlds(), 0, None, 7))]}


def main():
    problems = problems_of_cases()
    caught = 0
    for mut, case in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") or p.startswith("door: " + case.split("door: ")[-1] + ":") or case in p for p in h)
        caught += killed
        print("  plant %-22s %s" % (mut, "caught by %d" % len(h) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d door cases, %d sweep reads, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(DOOR),
             getattr(problems_of_sweep, "worlds", 0), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
