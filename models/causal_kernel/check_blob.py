#!/usr/bin/env python3
"""
check_blob.py: blob.py, no byte of a blob moves without a receipt at its source (CC 3.1.3.3, CC 5.3.2).

  1. the named case table (CASES): each gate of the offer and of the receive, both sides, the receipt's held reading
     (an expired-but-held receipt counts; a later `none`, another scope, a key outside the holding set, a withdrawn
     report do not), the 16 KiB boundary, several file rows;
  2. the receipt's own readings (HELD): held_here over lists of custody rows;
  3. the planted breaks of blob.py, each paired with a case that must change.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/blob.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import blob as BL  # noqa: E402
import copy_row as CP  # noqa: E402

file_row, cust, link = BL.file_row, BL.cust, CP.link
BIG = 20000
F = file_row("f1", "d1", signer="alice")
ROOMF = file_row("f2", "d1", signer="alice", scope="community", room="r1", names=["r1"])
R1 = {"r1": ["me", "bob", "alice"]}
OFF = link(attributed="bob", size=BIG)                      # an offering link, a large file
RCV = link(attributed="alice", size=BIG)
ME = {"me": "me"}
HAVE = cust("c1")
NODE = {"me"}


def W(**kw):
    return dict(ME, **kw)


def offer(name, files, custody, want, row=None, holding=NODE, lk=OFF, held=True, w=None, peer="bob", digest="d1"):
    return {"name": name, "side": "offer", "files": files, "custody": custody, "peer": peer, "holding": sorted(holding),
            "digest": digest, "link": lk, "bytes_held": held, "w": w if w is not None else W(), "want": want,
            "row": row}


def receive(name, files, custody, want, row=None, holding=("alice",), lk=RCV, w=None, digest="d1"):
    return {"name": name, "side": "receive", "files": files, "custody": custody, "peer": None,
            "holding": sorted(holding), "digest": digest, "link": lk, "bytes_held": True,
            "w": w if w is not None else W(), "want": want, "row": row}


THEIRS = cust("c2", holder="alice")
# a statement that is no file of that blob (its own digest is another): its `redacted_claim_keys` holds the blob's digest
# (CC C18), so it is the naming row. The caller presents it as a file row of the gate (`FileRow`)
STMT = dict(file_row("s1", "d9", signer="alice"), redacted_claim_keys=["d1"])
# a row that cites its blob by digest (a file-tree manifest's, CC 3.1.2.1): its bytes are never in the row (CC 5.3.2)
CITED = dict(file_row("m1", "d1", signer="alice"), carries_bytes=False)
SMALLK = link(attributed="bob", size=100)
SMALLR = link(attributed="alice", size=100)
CASES = [
    # the offer
    offer("offer: a held own receipt, the file standing, the bytes held", [F], [HAVE], "go"),
    offer("offer: no own receipt waits on its signing", [F], [], "own_receipt_pending"),
    offer("offer: an expired-but-held own receipt is Go", [F], [cust("c1", instant=1)], "go"),
    offer("offer: a later none ends the receipt", [F], [HAVE, cust("n1", here=False, instant=11)],
          "own_receipt_pending"),
    offer("offer: a none at the same instant wins", [F], [HAVE, cust("n1", here=False, instant=10)],
          "own_receipt_pending"),
    offer("offer: an earlier none ends nothing", [F], [HAVE, cust("n1", here=False, instant=9)], "go"),
    offer("offer: a withdrawn none ends nothing", [F], [HAVE, cust("n1", here=False, instant=11, withdrawn=True)],
          "go"),
    offer("offer: a none by another holder ends nothing", [F], [HAVE, cust("n1", here=False, instant=11, holder="x")],
          "go"),
    offer("offer: a withdrawn receipt is none", [F], [cust("c1", withdrawn=True)], "own_receipt_pending"),
    offer("offer: a receipt at another scope is no receipt", [F], [cust("c1", scope="community")],
          "own_receipt_pending"),
    offer("offer: a receipt for another digest is no receipt", [F], [cust("c1", digest="d2")], "own_receipt_pending"),
    offer("offer: a receipt under a key outside the holding set", [F], [cust("c1", holder="x")], "own_receipt_pending"),
    offer("offer: a private room, the room key's receipt", [ROOMF],
          [cust("c1", holder="roomkey", scope="community", room="r1")], "go", holding={"roomkey"}, w=W(roster=R1)),
    offer("offer: a private room, a receipt under the node key", [ROOMF],
          [cust("c1", holder="me", scope="community", room="r1")], "own_receipt_pending", holding={"roomkey"},
          w=W(roster=R1)),
    offer("offer: a private room, the receipt of another room", [ROOMF],
          [cust("c1", holder="roomkey", scope="community", room="r9")], "own_receipt_pending", holding={"roomkey"},
          w=W(roster=R1)),
    offer("offer: the bytes are not held", [F], [HAVE], "bytes_not_held", held=False),
    offer("offer: the bytes not held outrank a missing receipt", [F], [], "bytes_not_held", held=False),
    offer("offer: a withdrawn file", [F], [HAVE], "withdrawn", w=W(withdrawn={"f1": [("w1", 1)]})),
    offer("offer: a taken-down file", [F], [HAVE], "taken_down", w=W(taken_down={"f1": ["t1"]})),
    offer("offer: a peer outside the audience", [ROOMF], [cust("c1", scope="community", room="r1")], "not_audience",
          w=W(roster={"r1": ["alice"]})),
    offer("offer: a file row that names an unheld row parks", [F], [HAVE], "wait_row", row="x9",
          w=W(lacks={"f1": "x9"})),
    offer("offer: no file row", [], [HAVE], "no_file_row"),
    offer("offer: a file row of another digest is no file row", [file_row("f9", "d2", signer="alice")], [HAVE],
          "no_file_row"),
    offer("offer: a large file on a shaped-only link", [F], [HAVE], "too_large",
          lk=link(attributed="bob", size=BIG, shaping="shaped_only")),
    offer("offer: a stranger link is not in the audience", [ROOMF], [cust("c1", scope="community", room="r1")],
          "not_audience", lk=link(attributed=None, size=BIG), w=W(roster=R1)),
    # a statement whose redacted_claim_keys holds the digest names it (CC C18)
    offer("offer: a statement naming the digest in redacted_claim_keys is the naming row", [STMT], [HAVE], "go"),
    offer("offer: a statement names only the digests it holds", [STMT], [HAVE], "no_file_row", digest="d2"),
    receive("receive: a statement naming the digest in redacted_claim_keys is the naming row", [STMT], [THEIRS], "go"),
    # the 16 KiB boundary, both sides
    offer("offer: a file of 16,384 bytes has no blob", [F], [HAVE], "bytes_in_row", lk=link(attributed="bob", size=16384)),
    offer("offer: a file of 16,385 bytes proceeds", [F], [HAVE], "go", lk=link(attributed="bob", size=16385)),
    offer("offer: bytes_in_row comes before the file row", [], [], "bytes_in_row", lk=link(attributed="bob", size=1)),
    receive("receive: a file of 16,384 bytes has no blob", [F], [THEIRS], "bytes_in_row",
            lk=link(attributed="alice", size=16384)),
    receive("receive: a file of 16,385 bytes proceeds", [F], [THEIRS], "go", lk=link(attributed="alice", size=16385)),
    # a row that cites its blob by digest carries no bytes: the blob is a blob at any size (CC 5.3.2, CC 3.1.3.4)
    offer("offer: a small blob, one file row naming it, is in its row", [F], [HAVE], "bytes_in_row", lk=SMALLK),
    receive("receive: a small blob, one file row naming it, is in its row", [F], [THEIRS], "bytes_in_row", lk=SMALLR),
    offer("offer: a small blob cited only by a non-carrying row is Go", [CITED], [HAVE], "go", lk=SMALLK),
    receive("receive: a small blob cited only by a non-carrying row proceeds", [CITED], [THEIRS], "go", lk=SMALLR),
    receive("receive: a small cited blob proceeds to the sender's receipt", [CITED], [], "sender_no_receipt", lk=SMALLR),
    offer("offer: a small cited blob proceeds to the bytes held", [CITED], [HAVE], "bytes_not_held", lk=SMALLK, held=False),
    offer("offer: a small blob, a carrying and a non-carrying row, is in its row", [F, CITED], [HAVE], "bytes_in_row",
          lk=SMALLK),
    receive("receive: a small blob, a carrying and a non-carrying row, is in its row", [F, CITED], [THEIRS],
            "bytes_in_row", lk=SMALLR),
    offer("offer: a large blob with a non-carrying row is as a large blob", [CITED], [HAVE], "go"),
    receive("receive: a large blob with a non-carrying row is as a large blob", [CITED], [THEIRS], "go"),
    # two file rows
    offer("offer: two rows, one withdrawn, one standing", [F, file_row("f0", "d1", signer="alice")], [HAVE], "go",
          w=W(withdrawn={"f0": [("w1", 1)]})),
    offer("offer: two rows, both withdrawn, the least id's word", [F, file_row("f0", "d1", signer="alice")], [HAVE],
          "taken_down", w=W(taken_down={"f0": ["t1"]}, withdrawn={"f1": [("w1", 1)]})),
    offer("offer: two rows, one parked, one withdrawn: waits on the parked", [F, file_row("f0", "d1", signer="alice")],
          [HAVE], "wait_row", row="x1", w=W(lacks={"f1": "x1"}, withdrawn={"f0": [("w1", 1)]})),
    offer("offer: two rows parked, the least parked id", [F, file_row("f0", "d1", signer="alice")], [HAVE],
          "wait_row", row="x1", w=W(lacks={"f1": "x1", "f0": "x2"})),
    # the receive
    receive("receive: Go", [F], [THEIRS], "go"),
    receive("receive: an expired-but-held sender receipt is Go", [F], [cust("c2", holder="alice", instant=1)], "go"),
    receive("receive: no file row asked for it", [], [THEIRS], "unsolicited_blob"),
    receive("receive: the sender has no receipt, a refusal not a wait", [F], [], "sender_no_receipt"),
    receive("receive: the sender's receipt is withdrawn", [F], [cust("c2", holder="alice", withdrawn=True)],
            "sender_no_receipt"),
    receive("receive: a later none by the sender", [F], [THEIRS, cust("n2", here=False, holder="alice", instant=11)],
            "sender_no_receipt"),
    receive("receive: the receipt is the receiver's own, not the sender's", [F], [HAVE], "sender_no_receipt"),
    receive("receive: the sender's receipt at another scope", [F], [cust("c2", holder="alice", scope="community")],
            "sender_no_receipt"),
    receive("receive: the sender's receipt under its node key in a private room", [ROOMF],
            [cust("c2", holder="alice", scope="community", room="r1")], "sender_no_receipt", holding=("roomkey",),
            w=W(roster=R1)),
    receive("receive: a private room, the room key's receipt", [ROOMF],
            [cust("c2", holder="roomkey", scope="community", room="r1")], "go", holding=("roomkey",), w=W(roster=R1)),
    receive("receive: a room the receiver is not in", [ROOMF], [cust("c2", holder="alice", scope="community", room="r1")],
            "not_audience", w=W(roster={"r1": ["alice"]})),
    receive("receive: a withdrawn file", [F], [THEIRS], "withdrawn", w=W(withdrawn={"f1": [("w1", 1)]})),
    receive("receive: a file row that waits on a row", [F], [THEIRS], "wait_row", row="x9", w=W(lacks={"f1": "x9"})),
    receive("receive: a shaped-only link, a 20,000-byte file", [F], [THEIRS], "too_large",
            lk=link(attributed="alice", size=BIG, shaping="shaped_only")),
    receive("receive: two rows, one withdrawn, one standing", [F, file_row("f0", "d1", signer="alice")], [THEIRS], "go",
            w=W(withdrawn={"f0": [("w1", 1)]})),
]

# the receipt's own reading: (name, custody, holders, scope, room, want id)
HELD = [
    ("held: one here", [cust("a")], {"me"}, "federation", None, "a"),
    ("held: the least id of two", [cust("b"), cust("a")], {"me"}, "federation", None, "a"),
    ("held: an old here, no window", [cust("a", instant=-10 ** 9)], {"me"}, "federation", None, "a"),
    ("held: a none after", [cust("a"), cust("n", here=False, instant=11)], {"me"}, "federation", None, None),
    ("held: a none at the same instant", [cust("a"), cust("n", here=False, instant=10)], {"me"}, "federation", None, None),
    ("held: a here after the none", [cust("a", instant=12), cust("n", here=False, instant=11)], {"me"}, "federation",
     None, "a"),
    ("held: a withdrawn none", [cust("a"), cust("n", here=False, instant=11, withdrawn=True)], {"me"}, "federation",
     None, "a"),
    ("held: a withdrawn here", [cust("a", withdrawn=True)], {"me"}, "federation", None, None),
    ("held: another scope", [cust("a")], {"me"}, "community", None, None),
    ("held: another room", [cust("a", room="r1")], {"me"}, "federation", None, None),
    ("held: a key outside the holding set", [cust("a")], {"x"}, "federation", None, None),
    ("held: a none by another holder", [cust("a"), cust("n", here=False, instant=11, holder="x")], {"me"}, "federation",
     None, "a"),
    ("held: a none of another digest", [cust("a"), cust("n", digest="d2", here=False, instant=11)], {"me"}, "federation",
     None, "a"),
    ("held: a none at another scope", [cust("a"), cust("n", here=False, instant=11, scope="community")], {"me"},
     "federation", None, "a"),
]

# (mutation, the case that kills it)
PLANTS = [
    ("no_receipt_offered", "offer: no own receipt waits on its signing"),
    ("receive_no_sender_receipt", "receive: the sender has no receipt, a refusal not a wait"),
    ("withdrawn_receipt_counts", "offer: a withdrawn receipt is none"),
    ("later_none_ignored", "offer: a later none ends the receipt"),
    ("other_scope_receipt", "offer: a receipt at another scope is no receipt"),
    ("node_key_in_room", "offer: a private room, a receipt under the node key"),
    ("small_file_blob", "offer: a file of 16,384 bytes has no blob"),
    ("receive_wait", "receive: the sender has no receipt, a refusal not a wait"),
    ("bytes_in_row_ignores_carrier", "offer: a small blob cited only by a non-carrying row is Go"),
    ("redacted_unread", "offer: a statement naming the digest in redacted_claim_keys is the naming row"),
]


def run(c):
    if c["side"] == "offer":
        return BL.may_offer(c["files"], c["custody"], c["peer"], set(c["holding"]), c["digest"], c["link"],
                            c["bytes_held"], c["w"])
    return BL.may_receive(c["files"], c["custody"], set(c["holding"]), c["digest"], c["link"], c["w"])


def problems_of_cases():
    bad = []
    for c in CASES:
        got = run(c)
        if got != (c["want"], c["row"]):
            bad.append("%s: model %r, want %r" % (c["name"], got, (c["want"], c["row"])))
    for n, cu, hold, scope, room, want in HELD:
        got = BL.held_here(cu, "d1", hold, scope, room)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    return bad


def misses(plant=None):
    BL.MUT.clear()
    if plant:
        BL.MUT.add(plant)
    try:
        return problems_of_cases()
    finally:
        BL.MUT.clear()


def fixture():
    cases = [{k: c[k] for k in ("name", "side", "files", "custody", "peer", "holding", "digest", "link", "bytes_held",
                                 "w", "want", "row")} for c in CASES]
    held = [{"name": n, "custody": cu, "holders": sorted(h), "scope": s, "room": r, "want": w}
            for n, cu, h, s, r, w in HELD]
    return {"source": "models/causal_kernel/check_blob.py", "cases": cases, "held": held}


def main():
    problems = problems_of_cases()
    caught = 0
    for mut, case in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") for p in h)
        caught += killed
        print("  plant %-26s %s" % (mut, "caught by %d, kills %r" % (len(h), case) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d held readings, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(HELD), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
