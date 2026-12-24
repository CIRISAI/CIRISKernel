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
# the families that cite a blob and declare no size (CC 2.6.1.4): their bytes are served under the row's own family and audience
HC = dict(file_row("h1", "d1", signer="alice"), family="holon:claim", carries_bytes=False)
HS = dict(file_row("h2", "d1", signer="alice"), family="holon:stake", carries_bytes=False)
CU = dict(file_row("u1", "d1", signer="alice"), family="custody:ack", carries_bytes=False)
TREE = dict(file_row("t1", "d1", signer="alice"), family="provenance:file_manifest:linux", carries_bytes=False)
APPR = dict(file_row("a1", "d1", signer="alice"), family="agent_files:build:linux", carries_bytes=False)
# an installer row (CC 3.1.2.1): its own bytes are the second of its evidence_refs (digest d2), the tree blob the first (d1); `entry` is the size the
# tree blob's one entry states (the host's fact: None until that blob is held and checked), `chunks` the chunk manifest's list where chunked
def inst(entry, chunks=None, i="i1", **kw):
    return dict(file_row(i, "d2", signer="alice"), family="agent_files:installer:linux", carries_bytes=False,
                installer={"tree": "d1", "own": "d2", "entry": entry, "chunks": chunks}, redacted_claim_keys=list(chunks or ()), **kw)


HAVE2 = cust("c3", digest="d2")
STUDY = [dict(file_row("st%d" % i, "d1", signer="alice"), family=f, carries_bytes=False)
         for i, f in enumerate(("study:statement", "study:comparison", "study:link", "study:use"))]
HCMANY = dict(HC, id="h3", digest="d9", redacted_claim_keys=["d1", "d2"])       # one row citing three blobs
SHP_O = link(attributed="bob", size=BIG, shaping="shaped_only")
SHP_R = link(attributed="alice", size=BIG, shaping="shaped_only")
UNS_R = link(attributed="alice", size=BIG, shaping="none")
CASES = [
    # the installer's fetch (CC 3.1.2.1, CC 5.3.2.11): the size of its own bytes is the tree blob's entry's, and until that blob is held a fetch WAITS
    receive("receive: an installer's own bytes, the tree blob not held: the fetch waits on the tree blob, never undeclared", [inst(None)], [],
            "wait_tree_blob", row="i1", digest="d2", lk=UNS_R),
    receive("receive: the same on a shaped-only link: it waits, it is not refused up front", [inst(None)], [], "wait_tree_blob", row="i1",
            digest="d2", lk=SHP_R),
    receive("receive: an installer's own bytes, the entry's size known: declared, so a large one meets the shaped bound",
            [inst(30000)], [cust("c4", digest="d2", holder="alice")], "too_large", digest="d2", lk=SHP_R),
    receive("receive: an installer's own bytes, the entry's size known, an unshaped link: go", [inst(30000)],
            [cust("c4", digest="d2", holder="alice")], "go", digest="d2", lk=UNS_R),
    receive("receive: a chunk the chunk manifest lists waits on the tree blob as the bytes do", [inst(None, ["k1", "k2"])], [], "wait_tree_blob",
            row="i1", digest="k1", lk=UNS_R),
    receive("receive: a chunk, the entry's size known: declared", [inst(30000, ["k1", "k2"])], [cust("c5", digest="k1", holder="alice")],
            "go", digest="k1", lk=UNS_R),
    receive("receive: an approval's own rule is unchanged: its blob not held is undeclared, attempted on a shaped-only link",
            [dict(APPR, id="a2", digest="d2")], [cust("c4", digest="d2", holder="alice")], "go", digest="d2", lk=SHP_R),
    offer("offer: an installer's own bytes, the tree blob not held: the fetch waits on it", [inst(None)], [HAVE2], "wait_tree_blob",
          row="i1", digest="d2"),
    offer("offer: an installer's own bytes, the entry's size known: go", [inst(30000)], [HAVE2], "go", digest="d2"),
    offer("offer: the tree blob an installer cites is its tree row's, declared by it where held", [inst(None), TREE], [HAVE], "go", digest="d1"),
    offer("offer: an installer, the tree blob not held and no route (withdrawn): the route's word wins over the wait",
          [inst(None)], [HAVE2], "withdrawn", digest="d2", w=W(withdrawn={"i1": [("x", 1)]})),
    # families that declare no size, and the rule that serves them
    offer("offer: a holon:claim row serves its blob under its own family (no size declared)", [HC], [HAVE], "go"),
    offer("offer: a holon:stake row serves its blob", [HS], [HAVE], "go"),
    # the four study families (CC 3.1.12) cite their record blob and declare no size: served under the general rule
    offer("offer: a study:statement row serves its record blob under its own family", [STUDY[0]], [HAVE], "go"),
    offer("offer: a study:comparison row serves its record blob", [STUDY[1]], [HAVE], "go"),
    offer("offer: a study:link row serves its record blob", [STUDY[2]], [HAVE], "go"),
    offer("offer: a study:use row serves its record blob", [STUDY[3]], [HAVE], "go"),
    offer("offer: a study row's blob on a shaped-only link is attempted, never refused up front", [STUDY[0]], [HAVE], "go",
          lk=SHP_O),
    offer("offer: a study row is not refused for a blob its node does not hold: the bytes are not held, a refusal of the fetch only",
          [STUDY[0]], [HAVE], "bytes_not_held", held=False),
    receive("receive: a study:statement row is held, the sender has its receipt: go", [STUDY[0]], [THEIRS], "go", lk=SHP_R),
    offer("offer: an undeclared size on a shaped-only link is attempted, never refused up front", [HC], [HAVE], "go", lk=SHP_O),
    offer("offer: a declared size over 16 KiB on a shaped-only link is too large (the file's, unchanged)", [F], [HAVE],
          "too_large", lk=SHP_O),
    offer("offer: a custody row names the digest: it is no route to bytes", [CU], [HAVE], "no_file_row"),
    offer("offer: a custody row and a holon row name one digest: the holon row serves", [CU, HC], [HAVE], "go"),
    offer("offer: two families cite one digest, one in the party's audience is enough", [HC, HS], [HAVE], "go"),
    offer("offer: an approval alone (its tree row not held): undeclared, attempted on a shaped-only link", [APPR], [HAVE],
          "go", lk=SHP_O),
    offer("offer: an approval beside the held tree row: the tree row's size is declared, over 16 KiB is too large",
          [APPR, TREE], [HAVE], "too_large", lk=SHP_O),
    offer("offer: a small undeclared blob is not in its row (such a family carries no bytes in its row)",
          [dict(HC, carries_bytes=True)], [HAVE], "go", lk=SMALLK),
    offer("offer: one row citing several blobs serves each digest alone (the second)", [HCMANY], [cust("c3", "d2")], "go",
          digest="d2"),
    offer("offer: ... and a digest it does not cite has no file row", [HCMANY], [HAVE], "no_file_row", digest="d3"),
    receive("receive: a holon:claim row is held, the sender has its receipt, undeclared size on a shaped-only link: go",
            [HC], [THEIRS], "go", lk=SHP_R),
    receive("receive: a declared size over 16 KiB on a shaped-only link is too large", [F], [THEIRS], "too_large", lk=SHP_R),
    receive("receive: a custody row is no file row of the receive", [CU], [THEIRS], "unsolicited_blob"),
    receive("receive: an undeclared size on an unshaped link: the gate refuses nothing (the ceiling is enforced on arrival)", [HC], [THEIRS], "go", lk=UNS_R),
    # a `none` is owed at the cut (CC 3.1.3.3 rule 4: a device ends its own report by re-acknowledging `none`): a reader that holds the
    # withdrawal answers withdrawn before it reads custody; one that lacks it reads the stale `here` until the `none`
    offer("offer: a reader that holds the withdrawal answers withdrawn, before any custody", [F], [HAVE], "withdrawn",
          w=W(withdrawn={"f1": [("x", 1)]})),
    offer("offer: a reader that lacks the withdrawal reads the stale here until the none: go", [F], [HAVE], "go"),
    offer("offer: the node's none at the cut, the withdrawal not held: the offer waits on its own receipt", [F],
          [HAVE, cust("n3", here=False, instant=11)], "own_receipt_pending"),
    receive("receive: a reader that holds the sender's none and not the withdrawal: the sender has no receipt, a refusal",
            [F], [THEIRS, cust("n4", holder="alice", here=False, instant=11)], "sender_no_receipt"),
    receive("receive: a reader that holds the withdrawal answers withdrawn before the sender's receipt", [F], [THEIRS], "withdrawn",
            w=W(withdrawn={"f1": [("x", 1)]})),
    # the gates read no clock (CC 3.1.3.3: "Neither gate below reads a clock"): a lapsed here still counts (live_holders is advice)
    offer("offer: a lapsed here still counts: the gates read no clock", [F], [cust("c1", lapsed=True)], "go"),
    receive("receive: a lapsed here of the sender still counts: the gates read no clock", [F], [cust("c2", holder="alice", lapsed=True)],
            "go"),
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
    ("declared_any_family", "offer: an undeclared size on a shaped-only link is attempted, never refused up front"),
    ("undeclared_in_row", "offer: a small undeclared blob is not in its row (such a family carries no bytes in its row)"),
    ("custody_serves", "offer: a custody row names the digest: it is no route to bytes"),
    ("installer_undeclared", "receive: an installer's own bytes, the tree blob not held: the fetch waits on the tree blob, never undeclared"),
    ("installer_entry_unread", "receive: an installer's own bytes, the entry's size known: declared, so a large one meets the shaped bound"),
    ("installer_unread", "receive: a chunk the chunk manifest lists waits on the tree blob as the bytes do"),
    ("custody_serves", "route_blob: a custody row naming the digest does not serve: it is a row, offered as a row"),
]
# the installer's bytes at arrival (CC 3.1.2.1): (name, entry size, length, sha_ok, chunk sizes, total_size, joined length, want); the bytes that disagree with
# the tree blob's entry are no installer (`build_manifest_descriptor_mismatch` about the BYTES), and the row still stands
INSTALLER_BYTES = [
    ("installer bytes: the tree blob not held: nothing can be told, it waits", None, 100, True, None, None, None, ("wait_tree_blob",)),
    ("installer bytes: the length and the SHA-256 are the entry's", 100, 100, True, None, None, None, ("ok",)),
    ("installer bytes: another length is no installer", 100, 99, True, None, None, None, ("mismatch",)),
    ("installer bytes: another SHA-256 is no installer", 100, 100, False, None, None, None, ("mismatch",)),
    ("installer bytes: chunked, the chunks sum to the entry's size, the total and the joined length agree", 100, None, True, [60, 40], 100, 100, ("ok",)),
    ("installer bytes: chunked, the chunks sum to less than the entry's size", 100, None, True, [60, 30], 100, 100, ("ok",)),
    ("installer bytes: chunked, the chunks sum to more than the entry's size", 100, None, True, [60, 50], 100, 100, ("mismatch",)),
    ("installer bytes: chunked, the chunk manifest's total_size differs", 100, None, True, [60, 40], 90, 100, ("mismatch",)),
    ("installer bytes: chunked, the joined length differs", 100, None, True, [60, 40], 100, 99, ("mismatch",)),
    ("installer bytes: chunked, the joined SHA-256 differs", 100, None, False, [60, 40], 100, 100, ("mismatch",)),
]
INSTALLER_BYTES_PLANTS = [
    ("installer_length_unread", "installer bytes: another length is no installer"),
    ("installer_sha_unread", "installer bytes: another SHA-256 is no installer"),
    ("installer_sum_unread", "installer bytes: chunked, the chunks sum to more than the entry's size"),
    ("installer_total_unread", "installer bytes: chunked, the chunk manifest's total_size differs"),
    ("installer_joined_unread", "installer bytes: chunked, the joined length differs"),
]
# the planes and the arrival (planes.py, blob.arrived): (name, ...) tables replayed by the crate
FAMILIES2 = [  # (family, blob_family [0.8.4's four], sized [declares a size], custody, approval)
    ("file:v1", True, True, False, False), ("provenance:build_manifest:linux", True, True, False, False),
    ("provenance:file_manifest:linux", True, True, False, False), ("agent_files:build:linux", True, False, False, True),
    ("provenance:build_manifest:linux:locale:en", False, False, False, False), ("holon:claim", False, False, False, False),
    ("holon:stake", False, False, False, False), ("study:statement", False, False, False, False),
    ("study:comparison", False, False, False, False), ("study:link", False, False, False, False),
    ("study:use", False, False, False, False), ("takedown_notice", False, False, False, False),
    ("mls:commit", False, False, False, False), ("scores:x", False, False, False, False),
    ("custody:ack", False, False, True, False), ("custody:ack:v1", False, False, True, False),
    ("chat:message", False, False, False, False), ("custody:", False, False, False, False),
    # the registry's PATTERN strings read as their concrete forms do (a host may present either)
    ("provenance:build_manifest:{target}", True, True, False, False), ("provenance:file_manifest:{target}", True, True, False, False),
    ("agent_files:build:{target}", True, False, False, True), ("file:{version}", True, True, False, False),
    ("custody:{kind}", False, False, True, False),
    ("agent_files:installer:linux", True, False, False, False), ("agent_files:installer:{platform}", True, False, False, False),
    ("agent_files:installer:linux:x", False, False, False, False),
]
# (pattern, concrete): every reading of a family the blob gates and the route make answers alike for both forms
PAIRS = [("provenance:build_manifest:{target}", "provenance:build_manifest:linux-x86_64"),
         ("provenance:file_manifest:{target}", "provenance:file_manifest:linux-x86_64"),
         ("agent_files:build:{target}", "agent_files:build:linux-x86_64"), ("file:{version}", "file:v1"),
         ("custody:{kind}", "custody:ack"), ("study:statement", "study:statement"), ("study:comparison", "study:comparison"),
         ("study:link", "study:link"), ("study:use", "study:use")]


def family_reads(f):
    return [BL.PL.blob_family(f), BL.PL.sized_family(f), BL.PL.custody_family(f), BL.PL.approval_family(f),
            BL.PL.plane(f, 100, "offering"), BL.PL.plane(f, 70000, "offering"), BL.PL.plane(f, 100, "none"),
            AU.family_of(f)]
UNDECLARED = [("none", "single"), ("offering", "bulk"), ("shaped_only", "row")]
ARRIVED = [  # (name, shaping, length, digest_ok, ceiling [None: a declared size], want)
    ("arrived: 16 KiB exactly on a shaped-only link crosses", "shaped_only", 16384, True, None, ("ok",)),
    ("arrived: over 16 KiB on a shaped-only link is a failed fetch, too large", "shaped_only", 16385, True, None,
     ("failed", "too_large")),
    ("arrived: over 16 KiB on an offering pair, a declared size: no further bound", "offering", 10 ** 9, True, None, ("ok",)),
    ("arrived: over 16 KiB on an unshaped link, a declared size: no further bound", "none", 10 ** 9, True, None, ("ok",)),
    ("arrived: a digest that does not match is a failed fetch", "offering", 100, False, None, ("failed", "digest_mismatch")),
    ("arrived: the bound is read before the digest", "shaped_only", 20000, False, None, ("failed", "too_large")),
    ("arrived: a small blob whose digest matches", "shaped_only", 100, True, None, ("ok",)),
    ("arrived: an undeclared size on an offering pair is bound by the receiver's ceiling (1 MiB exactly crosses)", "offering",
     1048576, True, 1048576, ("ok",)),
    ("arrived: an undeclared size over the ceiling is a failed fetch, over the ceiling", "offering", 1048577, True, 1048576,
     ("failed", "over_ceiling")),
    ("arrived: an undeclared size on an unshaped link over a larger ceiling", "none", 5000000, True, 4000000,
     ("failed", "over_ceiling")),
    ("arrived: a ceiling below 1 MiB is read as 1 MiB (the text's floor)", "offering", 500000, True, 100, ("ok",)),
    ("arrived: a ceiling below 1 MiB still refuses over 1 MiB", "offering", 1048577, True, 100, ("failed", "over_ceiling")),
    ("arrived: on a shaped-only link the 16 KiB bound comes before the ceiling", "shaped_only", 20000, True, 50000000,
     ("failed", "too_large")),
    ("arrived: over the ceiling and a digest mismatch: the ceiling is read first", "offering", 2000000, False, 1048576,
     ("failed", "over_ceiling")),
    ("arrived: under the ceiling with a digest mismatch", "offering", 1000, False, 1048576, ("failed", "digest_mismatch")),
]
# the receive answer asked again at arrival: (name, files, custody, w, link, length, digest_ok, ceiling, want)
CR = cust("c5", holder="alice", scope="community", room="r1")
ARRIVED_FOR = [
    ("arrived_for: the row still admits the bytes: kept", [F], [THEIRS], W(), RCV, 30000, True, None, ("ok",)),
    ("arrived_for: the row is by now withdrawn: not kept", [F], [THEIRS], W(withdrawn={"f1": [("x", 1)]}), RCV, 30000, True, None,
     ("failed", "no_longer_admitted")),
    ("arrived_for: the row is by now taken down: not kept", [F], [THEIRS], W(taken_down={"f1": ["t1"]}), RCV, 30000, True, None,
     ("failed", "no_longer_admitted")),
    ("arrived_for: the row has lapsed: not kept", [F], [THEIRS], W(lapsed=["f1"]), RCV, 30000, True, None,
     ("failed", "no_longer_admitted")),
    ("arrived_for: the row is by now no longer for this node: not kept", [ROOMF], [CR], W(roster={"r1": ["bob", "alice"]}), RCV, 30000,
     True, None, ("failed", "no_longer_admitted")),
    ("arrived_for: the row is for this node: kept", [ROOMF], [CR], W(roster=R1), RCV, 30000, True, None, ("ok",)),
    ("arrived_for: the sender's receipt has ended: not kept", [F], [THEIRS, cust("n9", holder="alice", here=False, instant=11)], W(), RCV,
     30000, True, None, ("failed", "no_longer_admitted")),
    ("arrived_for: the row admits them and the digest does not match: a failed fetch of its own kind", [F], [THEIRS], W(), RCV, 30000,
     False, None, ("failed", "digest_mismatch")),
    ("arrived_for: the row admits them (no size declared) and they are over the shaped link's bound", [HC], [THEIRS], W(), SHP_R, 30000, True,
     None,
     ("failed", "too_large")),
]
# the holders to ask (live_holders): (name, custody, scope, room, party, link, w, want). ADVICE: the gates are untouched by it.
LP_BOB, LP_ZED, LP_ME = ("peer", "bob"), ("peer", "zed"), "me"
LW = W(roster=R1)
LK = lambda p: link(attributed=p[1] if isinstance(p, tuple) else None)
CC = lambda i, **kw: cust(i, **dict({"holder": "alice", "scope": "community", "room": "r1"}, **kw))
LIVE = [
    ("live: a held here of a holder the asking party may read is listed", [CC("c1")], "community", "r1", LP_BOB, ["alice"]),
    ("live: several holders, ascending", [CC("c1", holder="carol"), CC("c2", holder="alice")], "community", "r1", LP_BOB,
     ["alice", "carol"]),
    ("live: a lapsed here reads unknown: not listed", [CC("c1", lapsed=True)], "community", "r1", LP_BOB, []),
    ("live: a lapsed here beside a fresh one of the same holder: listed", [CC("c1", lapsed=True), CC("c2", instant=20)], "community", "r1",
     LP_BOB, ["alice"]),
    ("live: a none at a later instant ends the here: not listed", [CC("c1"), CC("n1", here=False, instant=11)], "community", "r1", LP_BOB,
     []),
    ("live: a none at the same instant ends the here", [CC("c1"), CC("n1", here=False, instant=10)], "community", "r1", LP_BOB, []),
    ("live: a lapsed none is unknown, never a none: the here stands", [CC("c1"), CC("n1", here=False, instant=11, lapsed=True)],
     "community", "r1", LP_BOB, ["alice"]),
    ("live: a none of another holder ends nothing", [CC("c1"), CC("n1", here=False, instant=11, holder="carol")], "community", "r1",
     LP_BOB, ["alice"]),
    ("live: a withdrawn here is not listed", [CC("c1", withdrawn=True)], "community", "r1", LP_BOB, []),
    ("live: a here of another room is not listed", [CC("c1", room="r2")], "community", "r1", LP_BOB, []),
    ("live: a here of another digest is not listed", [CC("c1", digest="d2")], "community", "r1", LP_BOB, []),
    ("live: a here of another scope is not listed", [cust("c1", holder="alice")], "community", "r1", LP_BOB, []),
    ("live: a party outside the report's audience is listed none of its holders", [CC("c1")], "community", "r1", LP_ZED, []),
    ("live: the node itself reads the reports of its own room", [CC("c1")], "community", "r1", LP_ME, ["alice"]),
    ("live: a federation report is the holder directory, read by any party", [cust("c1", holder="alice")], "federation", None, LP_ZED,
     ["alice"]),
]
LIVE_PLANTS = [("live_lapsed_counts", "live: a lapsed here reads unknown: not listed"),
               ("live_lapsed_ends", "live: a lapsed none is unknown, never a none: the here stands"),
               ("live_audience_unread", "live: a party outside the report's audience is listed none of its holders"),
               ("live_withdrawn_listed", "live: a withdrawn here is not listed")]
ARRIVED_FOR_PLANTS = [("arrival_row_unread", "arrived_for: the row is by now withdrawn: not kept")]
ARRIVED_PLANTS = [("arrived_ceiling_unread", "arrived: an undeclared size over the ceiling is a failed fetch, over the ceiling"),
                  ("arrived_ceiling_unclamped", "arrived: a ceiling below 1 MiB is read as 1 MiB (the text's floor)"),
                  ("arrived_ceiling_on_declared", "arrived: over 16 KiB on an offering pair, a declared size: no further bound"),
                  ("sized_family_wide", "family agent_files:build:linux"),
                  ("undeclared_too_large", "undeclared shaped_only"),
                  ("arrived_bound_unread", "arrived: over 16 KiB on a shaped-only link is a failed fetch, too large"),
                  ("arrived_digest_unread", "arrived: a digest that does not match is a failed fetch"),
                  ("arrived_bound_unshaped", "arrived: over 16 KiB on an offering pair, a declared size: no further bound"),
                  ("arrived_digest_first", "arrived: the bound is read before the digest")]

# ---- custody (CC 3.1.3.3): when a node may say it holds a blob for a row --------------------------
import itertools  # noqa: E402
import audience as AU  # noqa: E402

CW = {"me": "me", "roster": {"r1": ["me", "bob", "alice"], "r2": ["me", "bob"], "r3": ["me", "bob", "alice", "carol"]},
      "persons": {"alice": "P", "alice2": "P", "bob": "B"}}
PERS = {"alice": "P", "alice2": "P", "bob": "B"}
# the rows: f1 everyone; ra room r1 {me,bob,alice}; rb room r2 {me,bob}; r3 room r3 (signer alice2); sa alice's self row {alice,alice2};
# sb bob's self row {bob}; sag an agent's self row (the agent's key has no person); spz a pseudonym's self row; ad addressed, unplaced
FED = file_row("f1", "d1", signer="alice")
RA = file_row("ra", "d1", signer="alice", scope="community", room="r1", names=["r1"])
RB = file_row("rb", "d1", signer="bob", scope="community", room="r2", names=["r2"])
R3 = file_row("r3", "d1", signer="alice2", scope="community", room="r3", names=["r3"])
SA = file_row("sa", "d1", signer="alice", scope="self")
SB = file_row("sb", "d1", signer="bob", scope="self")
SAG = file_row("sag", "d1", signer="ag", scope="self")
SPZ = file_row("spz", "d1", signer="pz", scope="self")
AD = file_row("ad", "d1", signer="alice", scope="addressed", names=["bob"])
RWT = file_row("rw", "d1", signer="alice", scope="community", room="r1", names=["r1"])
MWT = dict(file_row("mw", "d1", signer="alice", scope="community", room="r1", names=["r1"]), family="provenance:build_manifest:linux",
           carries_bytes=False)
CUS = dict(file_row("cu", "d1", signer="alice"), family="custody:ack", carries_bytes=False)


def cw(**kw):
    return dict(CW, **kw)


def cust_case(name, files, entries, b, want, w=None):
    """`entries`: None (pre-record: the mark and every held row naming the digest) or the ids of the rows the bytes were received
    under (each is one of `files`); `b`: the id of the row asked about; want: "allowed", "not_for_audience" or ["wait", id]."""
    return {"name": name, "files": files, "entries": entries, "b": b, "w": w if w is not None else cw(), "want": want}


CUSTODY = [
    cust_case("custody: an everyone row the bytes landed under has the audience of any row", [FED, RB], ["f1"], "rb", "allowed"),
    cust_case("custody: a room row whose roster contains the audience", [RA, RB], ["ra"], "rb", "allowed"),
    cust_case("custody: B's own row may be the entry", [RB], ["rb"], "rb", "allowed"),
    cust_case("custody: a self row does not contain a room's audience", [SA, RB], ["sa"], "rb", "not_for_audience"),
    cust_case("custody: some entry is enough (recorded form)", [SA, RA, RB], ["sa", "ra"], "rb", "allowed"),
    cust_case("custody: no entry, no custody", [RB], [], "rb", "not_for_audience"),
    cust_case("custody: pre-record, the mark and only B's row held", [RB], None, "rb", "allowed"),
    cust_case("custody: pre-record, every held row has the audience", [RA, RB], None, "rb", "allowed"),
    cust_case("custody: pre-record, one held row without the audience is the narrowest", [SA, RB], None, "rb", "not_for_audience"),
    cust_case("custody: pre-record and re-received since is read by its entries only (the entry has the audience)", [SA, RA, RB],
              ["ra"], "rb", "allowed"),
    cust_case("custody: pre-record and re-received since is read by its entries only (the entry lacks it)", [SA, RA, RB],
              ["sa"], "rb", "not_for_audience"),
    cust_case("custody: a row authored by B's signer counts without the audience", [SB, RB], ["sb"], "rb", "allowed"),
    cust_case("custody: a row authored by another key of B's signer's person counts", [SA, R3], ["sa"], "r3", "allowed"),
    cust_case("custody: an agent's key is not the author", [SAG, R3], ["sag"], "r3", "not_for_audience"),
    cust_case("custody: a pseudonym's key is not its person's", [SPZ, R3], ["spz"], "r3", "not_for_audience"),
    cust_case("custody: pre-record, every row authored by B's signer", [SB, RB], None, "rb", "allowed"),
    cust_case("custody: pre-record, authored by B's signer for some rows only", [SB, SA, RB], None, "rb", "not_for_audience"),
    cust_case("custody: a key counts as reached where a key of its person is in the audience", [SA, R3], ["r3"], "r3", "allowed"),
    cust_case("custody: a withdrawn entry is no entry", [RA, RB], ["ra"], "rb", "not_for_audience",
              w=cw(withdrawn={"ra": [("x", 1)]})),
    cust_case("custody: a taken-down entry is no entry", [RA, RB], ["ra"], "rb", "not_for_audience",
              w=cw(taken_down={"ra": ["t1"]})),
    cust_case("custody: a lapsed entry is no entry", [RA, RB], ["ra"], "rb", "not_for_audience", w=cw(lapsed=["ra"])),
    cust_case("custody: pre-record, a withdrawn row is not among the held rows", [SA, RB], None, "rb", "allowed",
              w=cw(withdrawn={"sa": [("x", 1)]})),
    cust_case("custody: an entry whose placement is refused or undecided is skipped (recorded form)", [AD, SA, RB], ["ad", "sa"], "rb",
              "not_for_audience"),
    cust_case("custody: an unplaced entry does not qualify and another entry does", [AD, RA, RB], ["ad", "ra"], "rb", "allowed"),
    cust_case("custody: pre-record, a held row that is unplaced does not qualify", [AD, RB], None, "rb", "not_for_audience"),
    cust_case("custody: an entry whose placement waits is skipped (recorded form)", [RWT, RB], ["rw"], "rb", "not_for_audience",
              w=cw(lacks={"rw": "m1"})),
    cust_case("custody: an entry whose placement waits is skipped and another qualifies", [RWT, RA, RB], ["rw", "ra"], "rb", "allowed",
              w=cw(lacks={"rw": "m1"})),
    cust_case("custody: pre-record, two held rows wait: the least row waited on is named", [RWT, MWT, RB], None, "rb", ["wait", "m1"],
              cw(lacks={"mw": "m2", "rw": "m1"})),
    cust_case("custody: pre-record, a held row whose placement waits is the wait", [RWT, RB], None, "rb", ["wait", "m1"],
              w=cw(lacks={"rw": "m1"})),
    cust_case("custody: a custody row naming the digest is no held row", [CUS, RB], None, "rb", "allowed"),
    cust_case("custody: the row asked about is not placed", [AD], ["ad"], "ad", "not_for_audience"),
]

CONTAINS = [  # (name, a, b, want): "E" everyone, else a list of keys; the persons are PERS
    ("contains: everyone contains everyone", "E", "E", True),
    ("contains: everyone contains a set of keys", "E", ["x"], True),
    ("contains: no set of keys contains everyone", ["x", "y"], "E", False),
    ("contains: a superset contains", ["x", "y"], ["x"], True),
    ("contains: a subset does not contain", ["x"], ["x", "y"], False),
    ("contains: an empty audience is contained by any", ["x"], [], True),
    ("contains: an empty audience is contained by an empty one", [], [], True),
    ("contains: an empty set does not contain a key", [], ["x"], False),
    ("contains: a key counts as reached by a key of its person", ["alice"], ["alice2"], True),
    ("contains: both directions of a person's keys", ["alice2"], ["alice"], True),
    ("contains: every key of b must be reached", ["alice2"], ["alice", "bob"], False),
    ("contains: another person's key does not reach", ["bob"], ["alice"], False),
    ("contains: a pseudonym's key is not its person's", ["alice"], ["pz"], False),
    ("contains: an agent's key is not its owner's", ["alice"], ["ag"], False),
]
KEPT = [  # (name, files, entries [None: pre-record], withdrawn id, want)
    ("kept: another row whose audience contains B's keeps it, entries without the withdrawn row", [RA, RB], ["ra", "rb"], "ra", True),
    ("kept: the withdrawn row's entry does not give another row custody", [FED, RB], ["f1"], "f1", False),
    ("kept: a row that is its own entry keeps it", [FED, RA], ["f1", "ra"], "f1", True),
    ("kept: a withdrawn row keeps nothing", [RA, RB], ["ra", "rb"], "ra", True),
    ("kept: no other row", [RA], ["ra"], "ra", False),
    ("kept: pre-record, the withdrawn row alone keeps nothing", [RA], None, "ra", False),
    ("kept: pre-record, every other held row has the audience", [FED, RB], None, "f1", True),
    ("kept: pre-record, a narrower held row is among the held rows", [FED, RB, SA], None, "f1", False),
    ("kept: the other row is withdrawn itself", [RA, RB], ["ra", "rb"], "ra", False),
    ("kept: a file row that has not concluded (it waits) has no custody and keeps nothing", [RA, RWT], ["ra", "rw"], "ra", False),
    ("kept: a manifest row that has not concluded keeps nothing, as a file row does", [RA, MWT], ["ra", "mw"], "ra", False),
    ("kept: a row that has concluded keeps it where the one beside it waits", [RA, RB, RWT], ["ra", "rb", "rw"], "ra", True),
]
KEPT_W = {"kept: a file row that has not concluded (it waits) has no custody and keeps nothing": cw(lacks={"rw": "m1"}),
          "kept: a manifest row that has not concluded keeps nothing, as a file row does": cw(lacks={"mw": "m1"}),
          "kept: a row that has concluded keeps it where the one beside it waits": cw(lacks={"rw": "m1"}),
          "kept: the other row is withdrawn itself": cw(withdrawn={"rb": [("x", 1)]})}

HR2 = cust("c3", scope="community", room="r2")
OFFER_C = [  # (name, files, custody, entries, held, want, row)
    ("offer: the node holds the bytes only under a narrower row: custody_not_for_audience", [RB, SA], [HR2], None, True,
     "custody_not_for_audience", None),
    ("offer: a receipt already signed does not make the offer for a row without custody", [RB, SA], [HR2], None, True,
     "custody_not_for_audience", None),
    ("offer: bytes_not_held is read before custody", [RB, SA], [HR2], None, False, "bytes_not_held", None),
    ("offer: custody is read before the node's own receipt", [RB, SA], [], None, True, "custody_not_for_audience", None),
    ("offer: with custody and no receipt the own receipt waits", [RB], [], None, True, "own_receipt_pending", None),
    ("offer: custody and a receipt is Go", [RB], [HR2], None, True, "go", None),
    ("offer: where no row serves the route's word wins", [SA], [HR2], None, True, "not_audience", None),
    ("offer: a recorded entry under a row with the audience", [RB, SA], [HR2], ["rb"], True, "go", None),
    ("offer: a recorded entry under a narrower row only", [RB, SA], [HR2], ["sa"], True, "custody_not_for_audience", None),
    ("offer: a row not held is the wait of the offer", [RB, RWT], [HR2], None, True, "wait_row", "m1"),
]
OFFER_W = {"offer: a row not held is the wait of the offer": cw(lacks={"rw": "m1"})}

CPLANTS = [
    ("custody_any_pre", "custody: pre-record, one held row without the audience is the narrowest"),
    ("custody_every_rec", "custody: some entry is enough (recorded form)"),
    ("custody_unread", "custody: no entry, no custody"),
    ("custody_gone_counts", "custody: a withdrawn entry is no entry"),
    ("custody_unplaced_counts", "custody: an entry whose placement is refused or undecided is skipped (recorded form)"),
    ("custody_wait_unread", "custody: pre-record, a held row whose placement waits is the wait"),
    ("authored_unread", "custody: a row authored by B's signer counts without the audience"),
    ("authored_any_signer", "custody: an agent's key is not the author"),
    ("contains_reversed", "contains: a subset does not contain"),
    ("contains_person_unread", "contains: a key counts as reached by a key of its person"),
    ("contains_everyone_in_keys", "contains: no set of keys contains everyone"),
    ("contains_empty_not", "contains: an empty audience is contained by any"),
    ("kept_unread", "kept: the withdrawn row's entry does not give another row custody"),
    ("kept_keeps_a", "kept: the withdrawn row's entry does not give another row custody"),
    ("kept_wait_keeps", "kept: a file row that has not concluded (it waits) has no custody and keeps nothing"),
    ("custody_before_bytes", "offer: bytes_not_held is read before custody"),
    ("receipt_before_custody", "offer: custody is read before the node's own receipt"),
    ("custody_over_route", "offer: where no row serves the route's word wins"),
]

# the sweep's oracle, a table of what each pool row is to B = rb: (status, audience contains B's, authored by B's signer)
POOL = {"f1": ("ok", True, False), "ra": ("ok", True, False), "sa": ("ok", False, False), "sb": ("ok", False, True),
        "ad": ("unplaced", False, False), "rw": ("wait", False, False), "rg": ("gone", True, False)}
POOLROWS = {"f1": FED, "ra": RA, "sa": SA, "sb": SB, "ad": AD, "rw": RWT, "rg": dict(RA, id="rg")}
POOLW = cw(lacks={"rw": "m1"}, withdrawn={"rg": [("x", 1)]})


def oracle(pre, ids):
    """B = rb (aud {me,bob}, signer bob). Recorded: some entry placed with the audience or authored. Pre-record: the held rows are
    `ids` and rb; a wait among the live ones is the wait; else every one has the audience, or every one is authored."""
    if not pre:
        return "allowed" if any(POOL[i][0] == "ok" and (POOL[i][1] or POOL[i][2]) for i in ids) else "not_for_audience"
    live = [POOL[i] for i in ids if POOL[i][0] != "gone"] + [("ok", True, True)]
    if any(t[0] == "wait" for t in live):
        return ["wait", "m1"]
    if all(t[0] == "ok" and t[1] for t in live) or all(t[0] == "ok" and t[2] for t in live):
        return "allowed"
    return "not_for_audience"


def _by_id(files, ids):
    return [f for f in files if f["id"] in ids]


def custody_run(c):
    files = c["files"]
    hu = BL.PRE_RECORD if c["entries"] is None else BL.recorded(_by_id(files, c["entries"]))
    b = [f for f in files if f["id"] == c["b"]][0]
    r = BL.custody_for(b, hu, files, "d1", c["w"])
    return list(r) if r[0] == "wait" else r[0]


def _persons_of(m):
    return AU.Persons(lambda k: m.get(k), lambda p: frozenset(k for k, v in m.items() if v == p))


def contains_run(a, b):
    f = lambda x: AU.EVERYONE if x == "E" else frozenset(x)
    return AU.contains(f(a), f(b), _persons_of(PERS))


def kept_run(files, entries, a_id, w=None):
    hu = BL.PRE_RECORD if entries is None else BL.recorded(_by_id(files, entries))
    return BL.kept_by_other_row(a_id, files, "d1", hu, w if w is not None else cw())


def offer_c_run(files, custody, entries, held, w):
    hu = BL.PRE_RECORD if entries is None else BL.recorded(_by_id(files, entries))
    return BL.may_offer(files, custody, "bob", NODE, "d1", OFF, held, w, hu)


def problems_of_custody():
    bad = []
    for c in CUSTODY:
        got = custody_run(c)
        if got != c["want"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["want"]))
    for n, a, b, want in CONTAINS:
        got = contains_run(a, b)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for n, files, ent, aid, want in KEPT:
        got = kept_run(files, ent, aid, KEPT_W.get(n))
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for n, files, cu, ent, held, want, row in OFFER_C:
        got = offer_c_run(files, cu, ent, held, OFFER_W.get(n, cw()))
        if got != (want, row):
            bad.append("%s: model %r, want %r" % (n, got, (want, row)))
    # the sweep against the oracle; every order of the entries and of the held rows gives the same answer
    for pre in (False, True):
        for k in range(len(POOL) + 1):
            for ids in itertools.combinations(sorted(POOL), k):
                want = oracle(pre, ids)
                files = [RB] + [POOLROWS[i] for i in ids]
                for perm in (list(ids), list(reversed(ids))):
                    fl = [RB] + [POOLROWS[i] for i in perm]
                    hu = BL.PRE_RECORD if pre else BL.recorded([POOLROWS[i] for i in perm])
                    r = BL.custody_for(RB, hu, fl, "d1", POOLW)
                    got = list(r) if r[0] == "wait" else r[0]
                    if got != want:
                        bad.append("custody sweep: %s %s: model %r, oracle %r" % ("pre" if pre else "recorded", perm, got, want))
    return bad


# copy.route_blob (a row presented as naming the blob asked for): it serves over a link that wants bytes, `custody:{kind}` excepted
ROUTE_BLOB = [
    ("a file row naming the blob serves", F, "serve"),
    ("a holon row naming the blob serves", HC, "serve"),
    ("a study row naming the blob serves", STUDY[0], "serve"),
    ("a custody row naming the digest does not serve: it is a row, offered as a row", CU, "offer"),
]


def route_blob_run(row):
    return CP.route(row, ("peer", "bob"), dict(OFF, wants="bytes"), W(), named=True, declared=True)[0]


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
    for n, sh, ln, ok, ce, want in ARRIVED:
        got = BL.arrived(sh, ln, ok, ce)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for n, entry, ln, ok, cs, tot, joined, want in INSTALLER_BYTES:
        got = BL.installer_bytes(entry, ln, ok, cs, tot, joined)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for sh, want in UNDECLARED:
        if BL.PL.plane_bytes_undeclared(sh) != want:
            bad.append("undeclared %s: model %r, want %r" % (sh, BL.PL.plane_bytes_undeclared(sh), want))
    for fam, b, sz, cu, ap in FAMILIES2:
        got = (BL.PL.blob_family(fam), BL.PL.sized_family(fam), BL.PL.custody_family(fam), BL.PL.approval_family(fam))
        if got != (b, sz, cu, ap):
            bad.append("family %s: model %r, want %r" % (fam, got, (b, sz, cu, ap)))
    for n, cu, sc, ro, party, want in LIVE:
        got = BL.live_holders(cu, "d1", sc, ro, party, LK(party), LW)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for n, files, cu, w, lk, ln, ok, ce, want in ARRIVED_FOR:
        got = BL.arrived_for(files, cu, {"alice"}, "d1", lk, w, ln, ok, ce)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for n, cu, hold, scope, room, want in HELD:
        got = BL.held_here(cu, "d1", hold, scope, room)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for pat, conc in PAIRS:
        if family_reads(pat) != family_reads(conc):
            bad.append("pattern: %s and %s read differently: %r, %r" % (pat, conc, family_reads(pat), family_reads(conc)))
    for n, row, want in ROUTE_BLOB:
        got = route_blob_run(row)
        if got != want:
            bad.append("route_blob: %s: model %r, want %r" % (n, got, want))
    return bad + problems_of_custody()


def misses(plant=None):
    for m in (BL.MUT, BL.PL.MUT, AU.MUT):
        m.clear()
    if plant:
        for m in (BL.MUT, BL.PL.MUT, AU.MUT):
            m.add(plant)
    try:
        return problems_of_cases()
    finally:
        for m in (BL.MUT, BL.PL.MUT, AU.MUT):
            m.clear()


def fixture():
    cases = [{k: c[k] for k in ("name", "side", "files", "custody", "peer", "holding", "digest", "link", "bytes_held",
                                 "w", "want", "row")} for c in CASES]
    held = [{"name": n, "custody": cu, "holders": sorted(h), "scope": s, "room": r, "want": w}
            for n, cu, h, s, r, w in HELD]
    return {"source": "models/causal_kernel/check_blob.py", "cases": cases, "held": held,
            "families": [{"family": f, "blob": b, "sized": s, "custody": c, "approval": a} for f, b, s, c, a in FAMILIES2],
            "undeclared": [{"shaping": s, "want": w} for s, w in UNDECLARED],
            "installer_bytes": [{"name": n, "entry": e, "length": ln, "sha_ok": ok, "chunk_sizes": cs, "total_size": tot, "joined_len": j,
                                 "want": list(w)} for n, e, ln, ok, cs, tot, j, w in INSTALLER_BYTES],
            "arrived": [{"name": n, "shaping": s, "length": ln, "digest_ok": ok, "ceiling": ce, "want": list(w)}
                        for n, s, ln, ok, ce, w in ARRIVED],
            "arrived_for": [{"name": n, "files": f, "custody": cu, "w": w, "link": lk, "length": ln, "digest_ok": ok, "ceiling": ce,
                             "want": list(want)} for n, f, cu, w, lk, ln, ok, ce, want in ARRIVED_FOR],
            "live": [{"name": n, "custody": cu, "scope": sc, "room": ro,
                      "party": {"kind": "me"} if party == LP_ME else {"kind": "peer", "key": party[1]}, "want": want}
                     for n, cu, sc, ro, party, want in LIVE],
            "pairs": [{"pattern": p, "concrete": c, "same": family_reads(p) == family_reads(c)} for p, c in PAIRS],
            "route_blob": [{"name": n, "row": row, "want": w, "w": W()} for n, row, w in ROUTE_BLOB],
            "persons": PERS,
            "contains": [{"name": n, "a": a, "b": b, "want": w} for n, a, b, w in CONTAINS],
            "custody": [{k: c[k] for k in ("name", "files", "entries", "b", "w", "want")} for c in CUSTODY],
            "kept": [{"name": n, "files": f, "entries": e, "withdrawn": a, "w": KEPT_W.get(n, cw()), "want": w}
                     for n, f, e, a, w in KEPT],
            "offer_custody": [{"name": n, "files": f, "custody": cu, "entries": e, "bytes_held": h, "w": OFFER_W.get(n, cw()),
                               "want": w, "row": r} for n, f, cu, e, h, w, r in OFFER_C]}


def main():
    problems = problems_of_cases()
    caught = 0
    for mut, case in PLANTS + INSTALLER_BYTES_PLANTS + ARRIVED_PLANTS + ARRIVED_FOR_PLANTS + LIVE_PLANTS + CPLANTS:
        h = misses(mut)
        killed = any(p.startswith(case + ":") for p in h)
        caught += killed
        print("  plant %-26s %s" % (mut, "caught by %d, kills %r" % (len(h), case) if killed else "NOT CAUGHT by %r" % case))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d held readings, %d custody + %d contains + %d kept + %d offer cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(HELD), len(CUSTODY), len(CONTAINS), len(KEPT),
             len(OFFER_C), caught, len(PLANTS + INSTALLER_BYTES_PLANTS + ARRIVED_PLANTS + ARRIVED_FOR_PLANTS + LIVE_PLANTS + CPLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
