#!/usr/bin/env python3
"""
check_file_bytes.py: the file-bytes answers of blob.py (FILE_BYTES.md; CC 3.1.3.3, CC 3.1.3.4, CC 6.1.5.3), and the planted breaks of them.

  1. CASES: each answer with its sentence (quoted in FILE_BYTES.md): whether a file row carries its bytes rightly (`carries_bytes_rule`),
     the node's own drop (`held_none`), the receipt this node signs for a held file row (`receipt_due`), and whether it owes a pull
     (`pull_owed`, `pulls_owed`);
  2. ORDERS: a case whose answer reads lists of rows (the rows held, the custody reports) is asked in EVERY order of them;
  3. PLANTS: each planted break of blob.py (its `MUT` switch), which must change at least one case.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/file_bytes.json).

    python3 -I check_file_bytes.py      exit 1 on any difference; the last line is RESULT: ok: N cases, K of K planted breaks caught
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import blob as BL  # noqa: E402
import check_blob as CB  # noqa: E402
import copy_row as CP  # noqa: E402

file_row, cust = BL.file_row, BL.cust
W0 = CB.cw()                                   # me; rooms r1 {me,bob,alice}, r2 {me,bob}; persons alice/alice2 = P
F = file_row("f1", "d1", signer="alice")        # everyone (federation)
RA = CB.RA                                      # room r1 {me,bob,alice}
RB = CB.RB                                      # room r2 {me,bob}, signer bob
SA = CB.SA                                      # alice's self row: not for this node
CITED = dict(file_row("m1", "d1", signer="alice"), carries_bytes=False)   # a row citing its blob by digest: its bytes are never in the row
CONSENT = dict(file_row("cs", "d1", signer="alice"), digest_kinds={"d1": "consent"})
BIG = dict(size=20000, whole=False, allowed=True, budget=True)
SMALLF = dict(BIG, size=100)
HOLD = ["me"]
PRE, REC = BL.PRE_RECORD, None
NODE = ("node_key",)


def w(**kw):
    return dict(W0, **kw)


def ok(b=True, ln=100):
    return {"len": ln, "matches": b}


CASES = []


def case(fn, name, want, **kw):
    CASES.append(dict(kw, fn=fn, name=name, want=want))


# ---- 1. does a file row carry its bytes rightly (CC 3.1.3.4)
REF = ["refused", "edition2_payload_invalid"]
case("rule", "a small file carries bytes that match: ok", ["ok"], size=100, bytes=ok())
case("rule", "a file of exactly 16,384 bytes carries its bytes: ok", ["ok"], size=16384, bytes=ok(True, 16384))
case("rule", "a file of exactly 16,384 bytes without bytes is refused (the bound is inclusive)", REF, size=16384, bytes=None)
case("rule", "a file of 16,385 bytes without bytes: ok", ["ok"], size=16385, bytes=None)
case("rule", "a file of 16,385 bytes that carries bytes is refused", REF, size=16385, bytes=ok(True, 16385))
case("rule", "a small file that omits its bytes is refused", REF, size=100, bytes=None)
case("rule", "a small file whose bytes are shorter than its size is refused", REF, size=100, bytes=ok(True, 99))
case("rule", "a small file whose bytes are longer than its size is refused", REF, size=100, bytes=ok(True, 101))
case("rule", "a small file whose bytes do not match the digest is refused", REF, size=100, bytes=ok(False, 100))
case("rule", "a large file whose bytes do not match is refused (it may not carry them at all)", REF, size=20000, bytes=ok(False, 20000))
case("rule", "an empty file carries zero bytes: ok", ["ok"], size=0, bytes=ok(True, 0))
case("rule", "an empty file that omits them is refused", REF, size=0, bytes=None)

# ---- the node's own drop: a `none` after its own `here` (CC 3.1.3.3)
HN = "the node's drop"


def none_case(name, custody, want, holders=HOLD, scope="federation", room=None):
    case("none", "%s: %s" % (HN, name), want, custody=custody, holders=holders, scope=scope, room=room)


none_case("a `none` after its own `here` drops", [cust("h1", instant=5), cust("n1", here=False, instant=10)], "n1")
none_case("a `none` with no `here` before it is `no copy` and drops nothing", [cust("n1", here=False, instant=10)], None)
none_case("a later `here` lifts the drop", [cust("h1", instant=5), cust("n1", here=False, instant=10), cust("h2", instant=15)], None)
none_case("a drop after a later `here` stands", [cust("h1", instant=5), cust("n1", here=False, instant=10), cust("h2", instant=15),
                                                  cust("n2", here=False, instant=20)], "n2")
none_case("on an equal instant the `none` wins", [cust("h1", instant=10), cust("n1", here=False, instant=10)], "n1")
none_case("a withdrawn `none` drops nothing", [cust("h1", instant=5), cust("n1", here=False, instant=10, withdrawn=True)], None)
none_case("a `none` under a key the node does not hold under drops nothing",
          [cust("h1", instant=5, holder="bob"), cust("n1", here=False, instant=10, holder="bob")], None)
none_case("a `none` at another scope drops nothing", [cust("h1", instant=5), cust("n1", here=False, instant=10, scope="community", room="r1")], None)
none_case("a `none` at another scope and in the same room (none) drops nothing",
          [cust("h1", instant=5), cust("n1", here=False, instant=10, scope="self")], None)
none_case("a `none` in another room drops nothing",
          [cust("h1", instant=5), cust("n1", here=False, instant=10, room="r2")], None)
none_case("a `none` ends the `here` of its own holder only",
          [cust("h1", instant=5, holder="me"), cust("n1", here=False, instant=10, holder="bob")], None, holders=["me", "bob"])
none_case("the least id of the drops", [cust("h1", instant=5), cust("n2", here=False, instant=10), cust("n1", here=False, instant=11)], "n1")
none_case("a `here` only: nothing dropped", [cust("h1", instant=5)], None)
none_case("no report at all", [], None)

# ---- which receipt this node signs (CC 3.1.3.3)


def receipt(name, b, files, want, copy="verified", seating=None, entries=REC, world=None, digest="d1"):
    case("receipt", "receipt: " + name, want, b=b["id"], files=files, entries=entries, copy=copy, seating=seating,
         w=world if world is not None else W0, digest=digest)


receipt("a clear scope, the bytes verify: `here`, signed under the node's key", F, [F], ["sign", "here", ["node_key"]])
receipt("a private room, the bytes verify: `here`, signed under the room's key", RA, [RA], ["sign", "here", ["room_key", "r1"]], seating="private")
receipt("a public room is a clear scope: `here` under the node's key", RA, [RA], ["sign", "here", ["node_key"]], seating="public")
receipt("a room row with no seating stated is a clear scope", RA, [RA], ["sign", "here", ["node_key"]])
receipt("the bytes are held and not yet verified: nothing to sign, a wait", F, [F], ["wait", "bytes_unverified"], copy="unverified")
receipt("a copy cut: `none`, under the node's key", F, [F], ["sign", "none", ["node_key"]], copy="cut")
receipt("no copy held: `none`", F, [F], ["sign", "none", ["node_key"]], copy="no_copy")
receipt("a private room, a copy cut: `none`, under the room's key", RA, [RA], ["sign", "none", ["room_key", "r1"]], copy="cut", seating="private")
receipt("a private room, no copy: `none` under the room's key", RA, [RA], ["sign", "none", ["room_key", "r1"]], copy="no_copy", seating="private")
receipt("a row withdrawn, the bytes still held: no `here`", F, [F], ["nothing", "withdrawn"], world=w(withdrawn={"f1": [("x", 1)]}))
receipt("a row withdrawn, the node cuts the bytes: `none`", F, [F], ["sign", "none", ["node_key"]], copy="cut", world=w(withdrawn={"f1": [("x", 1)]}))
receipt("a row taken down, the bytes still held: no `here`", F, [F], ["nothing", "taken_down"], world=w(taken_down={"f1": ["t1"]}))
receipt("a row taken down, no copy: `none`", F, [F], ["sign", "none", ["node_key"]], copy="no_copy", world=w(taken_down={"f1": ["t1"]}))
receipt("a row lapsed, the bytes held: no `here`", F, [F], ["nothing", "lapsed"], world=w(lapsed=["f1"]))
receipt("a row lapsed, the bytes cut: `none`", F, [F], ["sign", "none", ["node_key"]], copy="cut", world=w(lapsed=["f1"]))
receipt("a row the node is not in the audience of, the bytes held: nothing", SA, [SA], ["nothing", "not_audience"])
receipt("a row the node is not in the audience of, no copy: nothing (a denied node is no `none`)", SA, [SA], ["nothing", "not_audience"], copy="no_copy")
receipt("a row that waits on a row not held: a wait, nothing signed", F, [F], ["wait", "wait_row", "zz"], world=w(lacks={"f1": "zz"}))
receipt("a row that waits, the copy cut: the report waits for the content it names", F, [F], ["wait", "wait_row", "zz"], copy="cut", world=w(lacks={"f1": "zz"}))
receipt("the bytes came under a row whose audience holds the row's (recorded): `here`", RA, [RA], ["sign", "here", ["room_key", "r1"]],
        seating="private", entries=["ra"])
receipt("the bytes came under a row of another audience (recorded): `custody_not_for_audience`", RA, [RA, RB],
        ["wait", "custody_not_for_audience"], entries=["rb"])
receipt("held before the record, another row names the digest with another audience: `custody_not_for_audience`", RA, [RA, RB],
        ["wait", "custody_not_for_audience"])
receipt("held before the record, the other row waits on a row not held: a wait on it", RA, [RA, RB], ["wait", "wait_row", "zz"],
        world=w(lacks={"rb": "zz"}))
receipt("a consent row's bytes go only under a consent: `needs_consent`", CONSENT, [CONSENT], ["wait", "needs_consent"])
receipt("no custody check for a `none`: a cut copy is `none` though the audience is another", RA, [RA, RB], ["sign", "none", ["node_key"]], copy="cut")

# ---- a file row that is not in its room's content is no row the bytes are held under (CIRISConstitution#348, derived; CC 3.1.3.3 of rc27: "Neither is a file row that is not in its room's
# content"; rc26, CC 3.1.3.2: "A row that names a head at which the member did not sit belongs to no seat and is never in the room's content"): no `here`, and a wait
# "when a row that seats the signer arrives"; the bytes the node holds under another row of the same person, seated, are kept and offered under that row
RA2 = file_row("ra2", "d1", signer="alice2", scope="community", room="r1", names=["r1"])     # the same person's (alice2 is alice's), seated in r1
NIC = w(not_in_content=["ra"])
receipt("a file row whose signer has no seat at the head it names (never seated), the bytes verify: no `here`, a wait on the row itself", RA, [RA],
        ["wait", "wait_row", "ra"], world=NIC)
receipt("the same row, the seating row has arrived (the row is in the room's content): `here`", RA, [RA], ["sign", "here", ["node_key"]], world=w(not_in_content=[]))
receipt("the same row, the content's answer waits on a row not held: a wait on that row", RA, [RA], ["wait", "wait_row", "zz"], world=w(content_waits={"ra": "zz"}))
receipt("a private room: the row is not in the content: no `here` under the room's key either", RA, [RA], ["wait", "wait_row", "ra"], seating="private", world=NIC)
receipt("a row not in its room's content, the copy cut: the report waits for the content it names, as for a row that waits", RA, [RA], ["wait", "wait_row", "ra"],
        copy="cut", world=NIC)
receipt("a row not in its room's content and withdrawn: the row's own word, a withdrawn row is gone", RA, [RA], ["nothing", "withdrawn"],
        world=w(not_in_content=["ra"], withdrawn={"ra": [("x", 1)]}))
receipt("the same bytes under another row of the same person, seated: `here` under that row", RA2, [RA, RA2], ["sign", "here", ["node_key"]], world=NIC)
receipt("and the row that is not in the content still waits, the other row beside it", RA, [RA, RA2], ["wait", "wait_row", "ra"], world=NIC)
receipt("a row not in the content of another room is no matter here: a row of this room stands", RA, [RA], ["sign", "here", ["node_key"]], world=w(not_in_content=["rb"]))
case("route_row", "the ROW itself still goes to whoever may receive it: a row not in its room's content is offered to a peer in its audience", ["offer"],
     b="ra", files=[RA], w=w(not_in_content=["ra"]), peer="bob")
case("route_row", "the same row, asked for its bytes: the route of a row serves as before (the blob gates read the content, the row does not)", ["offer"],
     b="ra", files=[RA], w=w(not_in_content=["ra"]), peer="alice")

# ---- which held file rows this node still owes a pull for (CC 3.1.3.3, CC 6.1.5.3)


def pull(name, b, want, facts=BIG, custody=(), holders=HOLD, world=None):
    case("pull", "pull: " + name, want, b=b, custody=list(custody), holders=holders, facts=facts, w=world if world is not None else W0,
         digest="d1")


pull("a large file row held, the bytes not whole: owed", F, ["owed"])
pull("a small file has no blob", F, ["not_owed", "bytes_in_row"], facts=SMALLF)
pull("a file of exactly 16,384 bytes has no blob", F, ["not_owed", "bytes_in_row"], facts=dict(BIG, size=16384))
pull("a file of 16,385 bytes is a blob: owed", F, ["owed"], facts=dict(BIG, size=16385))
pull("a row that cites its blob by digest is a blob at any size: owed", CITED, ["owed"], facts=SMALLF)
pull("a withdrawn row: not owed", F, ["not_owed", "withdrawn"], world=w(withdrawn={"f1": [("x", 1)]}))
pull("a taken-down row: not owed", F, ["not_owed", "taken_down"], world=w(taken_down={"f1": ["t1"]}))
pull("a lapsed row: not owed", F, ["not_owed", "lapsed"], world=w(lapsed=["f1"]))
pull("a row the node is not in the audience of: not owed", SA, ["not_owed", "not_audience"])
pull("a row of a room the node is in: owed", RA, ["owed"])
pull("a row not in its room's content: a wait on the row itself, never owed until a row seats its signer", RA, ["wait", "wait_row", "ra"], world=NIC)
pull("a row not in its room's content and withdrawn: not owed", RA, ["not_owed", "withdrawn"], world=w(not_in_content=["ra"], withdrawn={"ra": [("x", 1)]}))
pull("a row that waits on a row not held is a wait, not a no", F, ["wait", "wait_row", "zz"], world=w(lacks={"f1": "zz"}))
pull("a small file that waits is still in its row", F, ["not_owed", "bytes_in_row"], facts=SMALLF, world=w(lacks={"f1": "zz"}))
pull("a cohort off the allow list: not owed", F, ["not_owed", "not_in_allow_list"], facts=dict(BIG, allowed=False))
pull("bytes held whole: not owed", F, ["not_owed", "bytes_whole"], facts=dict(BIG, whole=True))
pull("off the allow list and whole: the allow list first", F, ["not_owed", "not_in_allow_list"], facts=dict(BIG, allowed=False, whole=True))
pull("over the budget: a wait, never a no", F, ["wait", "over_budget"], facts=dict(BIG, budget=False))
pull("over the budget and whole: whole first", F, ["not_owed", "bytes_whole"], facts=dict(BIG, budget=False, whole=True))
pull("over the budget and off the allow list: the allow list first", F, ["not_owed", "not_in_allow_list"],
     facts=dict(BIG, budget=False, allowed=False))
pull("the node cut the bytes on purpose (`none` after its `here`): not owed", F, ["not_owed", "dropped_by_none"],
     custody=[cust("h1", instant=5), cust("n1", here=False, instant=10)])
pull("the node signed `none` for no copy, never `here`: still owed", F, ["owed"], custody=[cust("n1", here=False, instant=10)])
pull("a `here` after the `none`: owed again", F, ["owed"], custody=[cust("h1", instant=5), cust("n1", here=False, instant=10), cust("h2", instant=15)])
pull("a `none` at the row's own room only drops that row's", RA, ["owed"],
     custody=[cust("h1", instant=5), cust("n1", here=False, instant=10)])
pull("the drop in the row's own room: not owed", RA, ["not_owed", "dropped_by_none"], world=W0,
     custody=[cust("h1", instant=5, scope="community", room="r1"), cust("n1", here=False, instant=10, scope="community", room="r1")])
pull("a peer's `none` is not the node's drop: owed", F, ["owed"], custody=[cust("h1", instant=5, holder="bob"),
                                                                         cust("n1", here=False, instant=10, holder="bob")])
pull("a withdrawn `none` is no drop: owed", F, ["owed"], custody=[cust("h1", instant=5), cust("n1", here=False, instant=10, withdrawn=True)])
pull("a row withdrawn and dropped: the row's word first", F, ["not_owed", "withdrawn"], world=w(withdrawn={"f1": [("x", 1)]}),
     custody=[cust("h1", instant=5), cust("n1", here=False, instant=10)])

# ---- the list of rows owed (A44, E41)
ROWS_A = [(F, BIG), (dict(F, id="f2", digest="d2"), SMALLF), (dict(F, id="f3", digest="d3"), BIG),
          (dict(F, id="f4", digest="d4"), dict(BIG, budget=False)), (dict(F, id="f5", digest="d5"), dict(BIG, whole=True))]
ROWS_B = [(dict(F, id="f6", digest="d6"), BIG), (dict(F, id="f7", digest="d7"), dict(BIG, allowed=False)), (RA, BIG), (SA, BIG), (F, BIG)]
DROP_CUST = [cust("h1", instant=5, digest="d6"), cust("n1", here=False, instant=10, digest="d6")]
for r, f in ROWS_A + ROWS_B:
    r["digest_kinds"] = {r["digest"]: "file"}
case("pulls", "pulls: the rows owed are those large, standing, within budget and not whole", ["f1", "f3"],
     rows=[{"row": r, "facts": f} for r, f in ROWS_A], custody=[], holders=HOLD, w=w(lapsed=[]))
case("pulls", "pulls: a row withdrawn drops out of the list", ["f1"], rows=[{"row": r, "facts": f} for r, f in ROWS_A], custody=[],
     holders=HOLD, w=w(withdrawn={"f3": [("x", 1)]}))
case("pulls", "pulls: a dropped row, a cohort off the allow list and a row of another audience are left out", ["f1", "ra"],
     rows=[{"row": r, "facts": f} for r, f in ROWS_B], custody=DROP_CUST, holders=HOLD, w=W0)
case("pulls", "pulls: no row held, nothing owed", [], rows=[], custody=[], holders=HOLD, w=W0)


def run(c):
    fn = c["fn"]
    if fn == "rule":
        return list(BL.carries_bytes_rule(c["size"], c["bytes"]))
    if fn == "none":
        return BL.held_none(c["custody"], "d1", set(c["holders"]), c["scope"], c["room"])
    if fn == "receipt":
        files = c["files"]
        b = next(f for f in files if f["id"] == c["b"])
        hu = BL.PRE_RECORD if c["entries"] is None else BL.recorded([f for f in files if f["id"] in c["entries"]])
        return _jl(BL.receipt_due(b, files, hu, c["copy"], c["seating"], c["digest"], c["w"]))
    if fn == "route_row":
        f = next(f for f in c["files"] if f["id"] == c["b"])
        return [CP.route(f, ("peer", c["peer"]), CP.link(attributed=c["peer"]), c["w"])[0]]
    if fn == "pull":
        return _jl(BL.pull_owed(c["b"], c["custody"], set(c["holders"]), c["facts"], c["digest"], c["w"]))
    return BL.pulls_owed([(x["row"], x["facts"]) for x in c["rows"]], c["custody"], set(c["holders"]), c["w"])


def _jl(a):
    return [list(x) if isinstance(x, tuple) else x for x in a]


def _orders(c):
    """Every order of the lists the answer reads: the rows held and the custody reports (the answer must not depend on arrival)."""
    fn = c["fn"]
    if fn == "none" or fn == "pull":
        keys = ["custody"]
    elif fn == "receipt":
        keys = ["files"]
    elif fn == "pulls":
        keys = ["rows", "custody"]
    else:
        return
    lists = [list(itertools.permutations(c[k])) for k in keys]
    for combo in itertools.product(*lists):
        yield dict(c, **{k: list(v) for k, v in zip(keys, combo)})


def problems_of_cases():
    bad = []
    for c in CASES:
        got = run(c)
        if got != c["want"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["want"]))
            continue
        for d in _orders(c):
            if run(d) != c["want"]:
                bad.append("%s: another order of the rows answers %r, want %r" % (c["name"], run(d), c["want"]))
                break
    return bad


PLANTS = [
    ("rule_small_exclusive", "a file of exactly 16,384 bytes carries its bytes: ok"),
    ("rule_large_may_carry", "a file of 16,385 bytes that carries bytes is refused"),
    ("rule_small_may_omit", "a small file that omits its bytes is refused"),
    ("rule_length_unread", "a small file whose bytes are shorter than its size is refused"),
    ("rule_digest_unread", "a small file whose bytes do not match the digest is refused"),
    ("receipt_verify_unread", "receipt: the bytes are held and not yet verified: nothing to sign, a wait"),
    ("receipt_custody_unread", "receipt: the bytes came under a row of another audience (recorded): `custody_not_for_audience`"),
    ("receipt_none_unread", "receipt: a copy cut: `none`, under the node's key"),
    ("receipt_gone_here", "receipt: a row withdrawn, the bytes still held: no `here`"),
    ("receipt_gone_no_none", "receipt: a row withdrawn, the node cuts the bytes: `none`"),
    ("receipt_park_unread", "receipt: a row that waits on a row not held: a wait, nothing signed"),
    ("receipt_room_key_unread", "receipt: a private room, the bytes verify: `here`, signed under the room's key"),
    ("receipt_clear_room_key", "receipt: a public room is a clear scope: `here` under the node's key"),
    ("pull_in_row_unread", "pull: a small file has no blob"),
    ("pull_route_unread", "pull: a withdrawn row: not owed"),
    ("pull_park_is_no", "pull: a row that waits on a row not held is a wait, not a no"),
    ("pull_allow_unread", "pull: a cohort off the allow list: not owed"),
    ("pull_whole_unread", "pull: bytes held whole: not owed"),
    ("pull_none_unread", "pull: the node cut the bytes on purpose (`none` after its `here`): not owed"),
    ("pull_budget_unread", "pull: over the budget: a wait, never a no"),
    ("pull_budget_is_no", "pull: over the budget: a wait, never a no"),
    ("none_no_prior_here", "the node's drop: a `none` with no `here` before it is `no copy` and drops nothing"),
    ("none_later_here_ignored", "the node's drop: a later `here` lifts the drop"),
    ("none_withdrawn_counts", "the node's drop: a withdrawn `none` drops nothing"),
    ("none_other_holder", "the node's drop: a `none` under a key the node does not hold under drops nothing"),
    ("none_other_scope", "the node's drop: a `none` at another scope drops nothing"),
    ("content_unread", "receipt: a file row whose signer has no seat at the head it names (never seated), the bytes verify: no `here`, a wait on the row itself"),
    ("none_equal_here_wins", "the node's drop: on an equal instant the `none` wins"),
]


def misses(plant=None):
    for m in (BL.MUT, BL.PL.MUT, AU.MUT, CP.MUT):
        m.clear()
    if plant:
        BL.MUT.add(plant)
    try:
        return problems_of_cases()
    finally:
        for m in (BL.MUT, BL.PL.MUT, AU.MUT, CP.MUT):
            m.clear()


def fixture():
    return {"source": "models/causal_kernel/check_file_bytes.py", "cases": [dict(c) for c in CASES]}


def main():
    problems = problems_of_cases()
    caught = 0
    for mut, case_name in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case_name + ":") for p in h)
        caught += killed
        print("  plant %-26s %s" % (mut, "caught by %d, kills %r" % (len(h), case_name) if killed else "NOT CAUGHT by %r" % case_name))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case_name))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught,
                                                                    len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
