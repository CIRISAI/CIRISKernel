#!/usr/bin/env python3
"""
check_copy.py: copy_row.py, what a node does with a row for a party (K1), what the answer read (K2), and the standing
between two node keys (Edge C).

Three checks:
  1. the named case table (CASES, TIES): strangers, attributed peers, withdrawn, taken down, lapsed, consent off,
     parked, shaped-only oversize, serve, a shared room, and the reads of each (what must be read, and what must not);
  2. a bounded sweep (the gone state, the link, the row, membership, the grant, the size) against an ORACLE written
     separately: every failing condition is collected first and the outcome chosen by a fixed priority, not by the
     model's early returns;
  3. the planted breaks of copy_row.py, each of which must change a named case or a sweep world.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/copy.json).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import copy_row as CP  # noqa: E402
import consent as CN  # noqa: E402
import check_consent as CCS  # noqa: E402

row, link = CP.row, CP.link
BOB = ("peer", "bob")
KR = row("kr", "key:record", signer="x")                                  # a key record: commons
CHAT = row("c1", "chat:msg", signer="alice", scope="community", room="r1", names=["r1"])
FILE = row("f1", "file:1", signer="alice")                                # a file row: commons
ADDR = row("a1", "identity:occurrence", signer="alice", scope="addressed", named=["bob"])
ME = {"me": "me"}


def W(**kw):
    return dict(ME, **kw)


R1 = {"r1": ["me", "bob", "alice"]}
OUT = {"r1": ["alice"]}
ATT = link(attributed="bob")
STR = link(attributed=None)

# (name, row, party, link, W, want, reads: ids, keys that must be read, ids, keys that must not)
CASES = [
    # me: what the node keeps
    ("me: a trusted key's commons row is bound", KR, "me", STR, W(trusted=["x"]), "hold", ["kr"], ["me", "x"], [], []),
    ("me: a stranger's commons row may be evicted", KR, "me", STR, W(), "hold_evictable", ["kr"], ["x"], [], []),
    ("me: a commons row a trusted row names is bound", KR, "me", STR, W(named_by_trusted=["kr"]), "hold", [], [], [], []),
    ("me: a room row of a room the node is in", CHAT, "me", STR, W(roster=R1), "hold", ["r1"], ["me"], [], []),
    ("me: a room row of a room it is not in", CHAT, "me", STR, W(roster=OUT), "not_audience", ["r1"], [], [], []),
    ("me: a room row for the owner reaches its node", CHAT, "me", STR,
     W(roster={"r1": ["boss"]}, owners={"me": "boss"}), "hold", ["r1"], ["me", "boss"], [], []),
    ("me: a required row outside the audience", CHAT, "me", STR, W(roster=OUT, required=["c1"]), "hold", [], [], [], []),
    ("me: an addressed row to the node", row("a2", "identity:occurrence", signer="alice", scope="addressed", named=["me"]), "me",
     STR, W(), "hold", [], [], [], []),
    ("me: an unplaced row", row("z1", "nosuch:family"), "me", STR, W(), "unplaced:family_unknown", [], [], [], []),
    ("reads: the rows a row names", row("c2", "chat:msg", signer="alice", scope="community", room="r1", names=["p1"]),
     "me", STR, W(roster=R1), "hold", ["p1", "c2", "r1"], ["me"], [], []),
    # the gone gates, and what a gone row does not read
    ("gone: a withdrawal in force", CHAT, "me", STR, W(roster=R1, withdrawn={"c1": [("w1", 1)]}), "withdrawn:w1=1",
     ["c1", "w1"], [], [], ["boss"]),
    ("gone: two takedowns, one order", CHAT, "me", STR, W(roster=R1, taken_down={"c1": ["t2", "t1"]}),
     "taken_down:t1,t2", ["t1", "t2"], [], [], []),
    ("gone: two takedowns, the other order", CHAT, "me", STR, W(roster=R1, taken_down={"c1": ["t1", "t2"]}),
     "taken_down:t1,t2", ["t1", "t2"], [], [], []),
    ("gone: two withdrawals, one order", CHAT, "me", STR, W(roster=R1, withdrawn={"c1": [("w2", 2), ("w1", 1)]}),
     "withdrawn:w1=1,w2=2", ["w1", "w2"], [], [], []),
    ("gone: two withdrawals, the other order", CHAT, "me", STR, W(roster=R1, withdrawn={"c1": [("w1", 1), ("w2", 2)]}),
     "withdrawn:w1=1,w2=2", ["w1", "w2"], [], [], []),
    ("gone: lapsed", CHAT, "me", STR, W(roster=R1, lapsed=["c1"]), "lapsed", [], [], [], []),
    ("gone: a row it names is not held", CHAT, "me", STR, W(roster=R1, lacks={"c1": "x9"}), "park:x9", ["x9"], [], [], []),
    ("gone: a withdrawal that waits parks", CHAT, "me", STR, W(roster=R1, withdraw_wait={"c1": "d1"}), "park:d1",
     ["d1"], [], [], []),
    ("gone: a withdrawal beats a wait", CHAT, "me", STR,
     W(roster=R1, withdrawn={"c1": [("w1", 2)]}, lacks={"c1": "x9"}), "withdrawn:w1=2", [], [], ["x9"], []),
    ("gone: a takedown beats a lapse", CHAT, "me", STR, W(roster=R1, taken_down={"c1": ["t1"]}, lapsed=["c1"]),
     "taken_down:t1", [], [], [], []),
    ("gone: a withdrawn row is not offered", CHAT, BOB, ATT, W(roster=R1, withdrawn={"c1": [("w1", 1)]}),
     "withdrawn:w1=1", [], ["bob"], [], []),
    ("gone: a taken-down file is not served", FILE, BOB, link(attributed="bob", wants="bytes"),
     W(taken_down={"f1": ["t1"]}), "taken_down:t1", [], [], [], []),
    # a peer on an attributed link
    ("peer: a member of the room is offered the row", CHAT, BOB, ATT, W(roster=R1), "offer", ["c1", "r1"],
     ["me", "bob"], [], []),
    ("peer: a non-member is not", CHAT, BOB, ATT, W(roster=OUT), "not_audience", ["r1"], ["bob"], [], []),
    ("peer: a key of the member's person", CHAT, BOB, ATT, W(roster={"r1": ["bob2"]}, persons={"bob": "p", "bob2": "p"}),
     "offer", [], ["bob"], [], []),
    ("peer: the member's owner stands for its node", CHAT, BOB, ATT, W(roster={"r1": ["boss"]}, owners={"bob": "boss"}),
     "offer", [], ["bob", "boss"], [], []),
    ("peer: an addressed row to the peer", ADDR, BOB, ATT, W(), "offer", [], [], [], []),
    ("peer: an addressed row to another", ADDR, ("peer", "carol"), link(attributed="carol"), W(), "not_audience", [], [],
     [], []),
    ("peer: a commons file is offered", FILE, BOB, ATT, W(), "offer", [], [], [], []),
    ("peer: the bytes asked for are served", FILE, BOB, link(attributed="bob", wants="bytes"), W(), "serve", [], [], [],
     []),
    ("peer: the bytes of a row that is no file are not", CHAT, BOB, link(attributed="bob", wants="bytes"),
     W(roster=R1), "offer", [], [], [], []),
    # consent (Q15)
    ("consent: a replicated row with no grant", CHAT, BOB, ATT, W(roster=R1, replicated=["c1"]), "no_consent", [], [],
     [], []),
    ("consent: with a grant in force", CHAT, BOB, ATT, W(roster=R1, replicated=["c1"], grants={("bob", "c1"): "g1"}),
     "offer", ["g1"], [], [], []),
    ("consent: a row that is not replicated reads no grant", CHAT, BOB, ATT, W(roster=R1, grants={("bob", "c1"): "g1"}),
     "offer", [], [], ["g1"], []),
    ("consent: the audience refuses before consent", CHAT, BOB, ATT, W(roster=OUT, replicated=["c1"]), "not_audience",
     [], [], [], []),
    # a stranger link
    ("stranger: a room row is not carried to a stranger", CHAT, BOB, STR, W(roster=R1), "not_audience", [], [], [], []),
    ("stranger: a key record is", KR, BOB, STR, W(), "offer", [], ["bob"], [], []),
    ("stranger: a key revocation is", row("kv", "key:revocation", signer="x"), BOB, STR, W(), "offer", [], [], [], []),
    ("stranger: the accord's halt is", row("h1", "accord:invoke:constitutional:h1", signer="x"), BOB, STR, W(),
     "offer", [], [], [], []),
    ("stranger: a commons chat row is not", row("c9", "chat:msg", signer="alice"), BOB, STR, W(), "not_audience", [], [],
     [], []),
    ("stranger: what the caller marks public is", row("c9", "chat:msg", signer="alice"), BOB, STR,
     W(stranger_public=["c9"]), "offer", [], [], [], []),
    ("stranger: the stranger set needs no consent", KR, BOB, STR, W(replicated=["kr"]), "offer", [], [], [], []),
    ("stranger: a file is not carried", FILE, BOB, link(attributed=None, wants="bytes"), W(), "not_audience", [], [], [],
     []),
    ("stranger: a transit key that is not the route row's", CHAT, BOB, link(attributed="bob", key_matches_row=False),
     W(roster=R1), "not_audience", [], [], [], []),
    ("stranger: the same link carries a key record", KR, BOB, link(attributed="bob", key_matches_row=False), W(),
     "offer", [], [], [], []),
    ("stranger: a link attributed to another key", CHAT, BOB, link(attributed="mallory"), W(roster=R1), "not_audience",
     [], [], [], ["mallory"]),
    ("stranger: the announced bit decides nothing", CHAT, BOB, link(attributed="bob", announced=False), W(roster=R1),
     "offer", [], [], [], []),
    # the plane (CC 5.4.3)
    ("plane: the BYTES of a file over 16 KiB on a shaped-only link", FILE, BOB,
     link(attributed="bob", shaping="shaped_only", wants="bytes", size=16385), W(), "refused_too_large", [], [], [], []),
    ("plane: the ROW of a large file rides a shaped-only link (CC 3.1.3.4, pre10)", FILE, BOB,
     link(attributed="bob", shaping="shaped_only", wants="row", size=900), W(), "offer", [], [], [], []),
    ("plane: the row of a 16 KiB file with its bytes inline (16500 encoded) rides", FILE, BOB,
     link(attributed="bob", shaping="shaped_only", wants="row", size=16500), W(), "offer", [], [], [], []),
    ("plane: a file row over Edge's limit is over the limit, not too large", FILE, BOB,
     link(attributed="bob", shaping="shaped_only", wants="row", size=65601), W(), "refused_shaped_frame_limit",
     [], [], [], []),
    ("plane: the bytes of a file of exactly 16 KiB are served", FILE, BOB,
     link(attributed="bob", shaping="shaped_only", wants="bytes", size=16384), W(), "serve", [], [], [], []),
    ("plane: another row over the frame bound", CHAT, BOB, link(attributed="bob", shaping="shaped_only", size=65601),
     W(roster=R1), "refused_shaped_frame_limit", [], [], [], []),
    ("plane: another row within the frame bound", CHAT, BOB, link(attributed="bob", shaping="shaped_only", size=65600),
     W(roster=R1), "offer", [], [], [], []),
    ("plane: a file row of 16384 encoded crosses", FILE, BOB, link(attributed="bob", shaping="shaped_only", size=16384),
     W(), "offer", [], [], [], []),
    ("plane: a large file on an offering link", FILE, BOB, link(attributed="bob", shaping="offering", size=10 ** 7),
     W(), "offer", [], [], [], []),
    ("plane: the audience refuses before the plane", CHAT, BOB, link(attributed="bob", shaping="shaped_only",
                                                                    size=10 ** 7), W(roster=OUT), "not_audience", [], [],
     [], []),
    ("plane: a large file for a stranger is no file of its set", FILE, BOB, link(attributed=None, shaping="shaped_only",
                                                                               size=10 ** 7), W(), "not_audience",
     [], [], [], []),
    ("plane: Edge's own frame limit is the bound", CHAT, BOB,
     link(attributed="bob", shaping="shaped_only", size=2000, frame_limit=1500), W(roster=R1),
     "refused_shaped_frame_limit", [], [], [], []),
    ("plane: a larger frame limit carries the row", CHAT, BOB,
     link(attributed="bob", shaping="shaped_only", size=70000, frame_limit=10 ** 6), W(roster=R1), "offer",
     [], [], [], []),
    ("plane: the bytes of a file over 16 KiB are too large whatever the frame limit", FILE, BOB,
     link(attributed="bob", shaping="shaped_only", wants="bytes", size=70000, frame_limit=10 ** 6), W(),
     "refused_too_large", [], [], [], []),
    ("plane: a file row of 70000 within a larger frame limit rides", FILE, BOB,
     link(attributed="bob", shaping="shaped_only", size=70000, frame_limit=10 ** 6), W(), "offer", [], [], [], []),
    # F6: a head not held is no verdict
    ("head: a room row whose head is not held parks", CHAT, "me", STR, W(roster=R1, at_head_wait={"r1": "h9"}),
     "park:h9", ["h9", "r1"], [], [], []),
    ("head: a head not held parks for a peer too", CHAT, BOB, ATT, W(roster=R1, at_head_wait={"r1": "h9"}),
     "park:h9", ["h9"], [], [], []),
    ("head: a commons row reads no head", KR, "me", STR, W(at_head_wait={"r1": "h9"}), "hold_evictable", [], [], ["h9"],
     []),
    # F8: a takedown that can still be lifted is no verdict
    ("takedown: an unsettled notice parks on the notice", CHAT, "me", STR,
     W(roster=R1, taken_down={"c1": ["t1"]}, unsettled=["t1"]), "park:t1", ["t1"], [], [], []),
    ("takedown: one unsettled of two parks", CHAT, "me", STR,
     W(roster=R1, taken_down={"c1": ["t1", "t2"]}, unsettled=["t2"]), "park:t2", ["t1", "t2"], [], [], []),
    ("takedown: a notice that waits on a row parks on it", CHAT, "me", STR,
     W(roster=R1, taken_down={"c1": ["t1"]}, settle_wait={"t1": "r7"}), "park:r7", ["t1", "r7"], [], [], []),
    ("takedown: settled is the verdict", CHAT, "me", STR, W(roster=R1, taken_down={"c1": ["t1"]}), "taken_down:t1",
     ["t1"], [], [], []),
]

# route_live: the grant read live as the fourth arm (CC 3.3.7, CC 5.2). The node is "me"; Bob is the peer.
# (name, row, party, link, W, consent rows, now, want, reads: ids, keys that must be read, ids, keys that must not)
MINE = row("c1", "chat:msg", signer="me", scope="community", room="r1", names=["r1"])    # the node's own room row
THEIRS = row("c1", "chat:msg", signer="alice", scope="community", room="r1", names=["r1"])
G1 = CN.grant("g1", "me", "bob", ("chat:",), 1, fed=False)
G2 = CN.grant("g2", "me", "bob", ("chat:",), 2, names=("g1",), fed=False)
LIVE = [
    ("live: in the audience with no grant", MINE, BOB, ATT, W(roster=R1), [], None, "offer", [], [], ["g1"], []),
    ("live: in the audience, a replication-class row needs no grant", MINE, BOB, ATT, W(roster=R1, replicated=["c1"]),
     [], None, "offer", [], [], [], []),
    ("live: in the audience, a grant that does not cover it changes nothing", MINE, BOB, ATT, W(roster=R1),
     [CN.grant("g1", "me", "bob", ("trace:",), 1, fed=False)], None, "offer", [], [], ["g1"], []),
    ("live: outside the audience, no grant", MINE, BOB, ATT, W(roster=OUT), [], None, "not_audience", [], [], [], []),
    ("live: the node's own row, a live grant covers it", MINE, BOB, ATT, W(roster=OUT), [G1], None, "offer",
     ["g1"], ["me", "bob"], [], []),
    ("live: the same row signed by another key", THEIRS, BOB, ATT, W(roster=OUT), [G1], None, "not_audience",
     [], [], ["g1"], []),
    ("live: the grant is withdrawn", MINE, BOB, ATT, W(roster=OUT), [G1, CN.withdraws("w1", "me", "g1")], None,
     "not_audience", [], [], [], []),
    ("live: a later grant supersedes it and no longer covers the row", MINE, BOB, ATT, W(roster=OUT),
     [G1, CN.grant("g2", "me", "bob", ("trace:",), 2, names=("g1",), fed=False)], None, "not_audience", [], [], [],
     []),
    ("live: a later grant that still covers it moves it, and is the one read", MINE, BOB, ATT, W(roster=OUT),
     [G1, G2], None, "offer", ["g2"], [], ["g1"], []),
    ("live: past valid_until at the sender's instant", MINE, BOB, ATT, W(roster=OUT),
     [CN.grant("g1", "me", "bob", ("chat:",), 1, until=5, fed=False)], 9, "not_audience", [], [], [], []),
    ("live: inside valid_until", MINE, BOB, ATT, W(roster=OUT),
     [CN.grant("g1", "me", "bob", ("chat:",), 1, until=5, fed=False)], 3, "offer", ["g1"], [], [], []),
    ("live: a term and no instant moves nothing", MINE, BOB, ATT, W(roster=OUT),
     [CN.grant("g1", "me", "bob", ("chat:",), 1, until=5, fed=False)], None, "not_audience", [], [], [], []),
    ("live: a prefix that does not cover", MINE, BOB, ATT, W(roster=OUT),
     [CN.grant("g1", "me", "bob", ("trace:",), 1, fed=False)], None, "not_audience", [], [], [], []),
    ("live: a corpus class covers itself only", MINE, BOB, ATT, W(roster=OUT),
     [CN.grant("g1", "me", "bob", ("chat",), 1, fed=False)], None, "not_audience", [], [], [], []),
    ("live: a grant to another peer", MINE, BOB, ATT, W(roster=OUT),
     [CN.grant("g1", "me", "carol", ("chat:",), 1, fed=False)], None, "not_audience", [], [], [], []),
    ("live: the row's dimension is covered", row("c1", "chat:msg", signer="me", scope="community", room="r1",
                                                  names=["r1"], dimension="capacity:cpu:v1"),
     BOB, ATT, W(roster=OUT), [CN.grant("g1", "me", "bob", ("capacity:",), 1, fed=False)], None, "offer", ["g1"], [],
     [], []),
    ("live: a stranger link reads no grant", MINE, BOB, STR, W(roster=OUT), [G1], None, "not_audience", [], [], ["g1"],
     []),
    ("live: a transit key that is not the route row's", MINE, BOB, link(attributed="bob", key_matches_row=False),
     W(roster=OUT), [G1], None, "not_audience", [], [], [], []),
    ("live: a withdrawn row is gone whatever the grant", MINE, BOB, ATT, W(roster=OUT, withdrawn={"c1": [("w1", 1)]}),
     [G1], None, "withdrawn:w1=1", [], [], ["g1"], []),
    ("live: a takedown is a verdict whatever the grant", MINE, BOB, ATT, W(roster=OUT, taken_down={"c1": ["t1"]}),
     [G1], None, "taken_down:t1", [], [], ["g1"], []),
    ("live: the plane still applies to a row the grant moves", MINE, BOB,
     link(attributed="bob", shaping="shaped_only", size=70000), W(roster=OUT), [G1], None,
     "refused_shaped_frame_limit", [], [], [], []),
    ("live: placement reads no grant", row("z1", "nosuch:family", signer="me"), BOB, ATT, W(),
     [CN.grant("g1", "me", "bob", ("nosuch:",), 1, fed=False)], None, "unplaced:family_unknown", [], [], ["g1"], []),
    # an owner's grant (CC 6.1.5.3's allow list is another rule): it moves the node its for_key names
    ("live: an owner's grant for the node moves the node's row", MINE, BOB, ATT, W(roster=OUT),
     CN.binding("b", "me", "boss") + [CN.grant("g1", "boss", "bob", ("chat:",), 1, fed=False, for_key="me")], None,
     "offer", ["g1"], ["boss"], [], []),
    ("live: an owner's grant for the node does not move another node's row", THEIRS, BOB, ATT, W(roster=OUT),
     CN.binding("b", "me", "boss") + [CN.grant("g1", "boss", "bob", ("chat:",), 1, fed=False, for_key="me")], None,
     "not_audience", [], [], ["g1"], []),
    ("live: an owner's grant that names another node moves nothing for this one", MINE, BOB, ATT, W(roster=OUT),
     CN.binding("b", "me", "boss") + [CN.grant("g1", "boss", "bob", ("chat:",), 1, fed=False, for_key="other")], None,
     "not_audience", [], [], [], []),
    ("live: an owner's grant that names no node moves nothing", MINE, BOB, ATT, W(roster=OUT),
     CN.binding("b", "me", "boss") + [CN.grant("g1", "boss", "bob", ("chat:",), 1, fed=False)], None,
     "not_audience", [], [], [], []),
    ("live: a steward's grant naming the node moves nothing (CC 2.6.1.5)", MINE, BOB, ATT, W(roster=OUT),
     [CCS.found_self("SH", "stew"), CCS.add_self("aN", "SH", "me", "stew", ("SH",)),
      CN.grant("g1", "stew", "bob", ("chat:",), 1, ("aN",), fed=False, for_key="me"), CN.note("n", "me", ("g1",))], None,
     "not_audience", [], [], ["g1"], []),
    ("live: the other node, sending its own row, under the same owner's grant for the first", MINE, BOB, ATT,
     {"me": "n2", "roster": OUT}, CN.binding("b", "n2", "boss")
     + [CN.grant("g1", "boss", "bob", ("chat:",), 1, fed=False, for_key="me")], None, "not_audience", [], [], [], []),
]

# (name, readings, a, b, want, ids and keys that must be read)
TIES = [
    ("between: a room both are members of", {"rooms": {"a": ["r1"], "b": ["r1"]}, "members": {"r1": ["a", "b"]}},
     "a", "b", ("shared_room", ["r1"]), ["r1"], ["a", "b"]),
    ("between: one is a member", {"rooms": {"a": ["r1"]}, "members": {"r1": ["a"]}}, "a", "b", ("stranger",), ["r1"],
     ["a", "b"]),
    ("between: through a person", {"rooms": {"a": ["r1"]}, "members": {"r1": ["a", "b2"]},
                                   "persons": {"b": "p", "b2": "p"}}, "a", "b", ("shared_room", ["r1"]), ["r1"], ["b"]),
    ("between: through an owner", {"rooms": {"a": ["r1"]}, "members": {"r1": ["a", "boss"]}, "owners": {"b": "boss"}},
     "a", "b", ("shared_room", ["r1"]), ["r1"], ["boss"]),
    ("between: every shared room is named", {"rooms": {"a": ["r2", "r1"], "b": ["r1", "r2"]},
                                            "members": {"r1": ["a", "b"], "r2": ["a", "b"]}}, "a", "b",
     ("shared_room", ["r1", "r2"]), ["r1", "r2"], []),
    ("between: every seat is named", {"seats": {"a": "bind0", "b": "bind1"}}, "a", "b", ("seat", ["bind0", "bind1"]),
     ["bind0", "bind1"], []),
    ("between: a candidate room it is no longer a member of", {"rooms": {"a": ["r1"], "b": ["r1"]},
                                                              "members": {"r1": ["a"]}}, "a", "b", ("stranger",), ["r1"],
     []),
    ("between: a serve seat", {"seats": {"b": "bind1"}}, "a", "b", ("seat", ["bind1"]), ["bind1"], []),
    ("between: a room before a seat", {"rooms": {"a": ["r1"], "b": ["r1"]}, "members": {"r1": ["a", "b"]},
                                       "seats": {"b": "bind1"}}, "a", "b", ("shared_room", ["r1"]), ["r1"], []),
    ("between: no standing", {}, "a", "b", ("stranger",), [], ["a", "b"]),
    ("between: mutual grants are a contact", {"grants": {"a>b": "g1", "b>a": "g2"}}, "a", "b", ("contact", ["g1", "g2"]),
     ["g1", "g2"], ["a", "b"]),
    ("between: one side's grant is only a request", {"grants": {"a>b": "g1"}}, "a", "b", ("stranger",), ["g1"], []),
    ("between: a contact before a serve seat", {"grants": {"a>b": "g1", "b>a": "g2"}, "seats": {"b": "bind1"}}, "a", "b",
     ("contact", ["g1", "g2"]), [], []),
    ("between: a room before a contact", {"rooms": {"a": ["r1"], "b": ["r1"]}, "members": {"r1": ["a", "b"]},
                                          "grants": {"a>b": "g1", "b>a": "g2"}}, "a", "b", ("shared_room", ["r1"]), [], []),
]

# the planted breaks, each with a case or a sweep world that must change
# withdrawn_by: the fold over each withdrawal's own admission. A withdrawal's outcome is ("adm", rule) | ("wait", x) |
# ("no",); every list of up to three, from the outcomes below, for a plain target and for a cosigned one (only a
# quorum admits there, and nothing waits)
WB_PLAIN = [("adm", 1), ("no",), ("wait", "d1"), ("wait", "d2")]
WB_COSIGNED = [("adm", 0), ("no",)]


def wb_worlds():
    for target, kinds in (("plain", WB_PLAIN), ("cosigned", WB_COSIGNED)):
        for n in range(0, 4):
            for combo in itertools.product(kinds, repeat=n):
                yield target, [("w%d" % i, o) for i, o in enumerate(combo)]


def wb_oracle(ws):
    # written apart from the model: collect, then choose by priority
    gone = {i: o[1] for i, o in ws if o[0] == "adm"}
    wait = next((o[1] for _, o in ws if o[0] == "wait"), None)
    if gone:
        return ("gone", sorted(gone.items()))
    return ("wait", wait) if wait is not None else ("none",)


PLANTS = [
    "withdrawn_unread", "takedown_unread", "takedown_first", "withdrawn_first", "lapsed_unread", "wait_unread", "withdraw_wait_unread",
    "stranger_gets_audience", "key_mismatch_unread", "attributed_other", "stranger_consent", "consent_unread",
    "plane_unread", "plane_offering", "row_of_large_file_refused", "serve_unread", "serve_any_family", "owner_unread", "hold_everyone_bound",
    "hold_required_unread", "hold_trust_unread", "reads_names_unread", "reads_room_unread", "reads_key_unread",
    "between_room_unread", "between_room_first", "between_member_only", "between_seat_unread", "between_contact_one_side",
    "between_contact_unread", "takedown_settled_unread", "head_wait_unplaced", "frame_limit_fixed",
    "wb_first_admitted", "wb_wait_wins", "wb_last_wait",
]
LIVE_PLANTS = ["grant_arm_not_own_row", "grant_arm_superseded_moves", "grant_arm_past_valid_until",
               "grant_arm_inside_audience", "grant_arm_steward_moves"]


def problems_of_cases():
    bad = []
    for name, r, party, lk, w, want, mi, mk, ni, nk in CASES:
        got, reads = CP.route(r, party, lk, w)
        if got != want:
            bad.append("%s: got %s, want %s" % (name, got, want))
        for i in mi:
            if i not in reads["ids"]:
                bad.append("%s: id %s not read (%s)" % (name, i, reads["ids"]))
        for k in mk:
            if k not in reads["keys"]:
                bad.append("%s: key %s not read (%s)" % (name, k, reads["keys"]))
        for i in ni:
            if i in reads["ids"]:
                bad.append("%s: id %s read" % (name, i))
        for k in nk:
            if k in reads["keys"]:
                bad.append("%s: key %s read" % (name, k))
    for name, r, party, lk, w, rows, now, want, mi, mk, ni, nk in LIVE:
        got, reads = CP.route_live(r, party, lk, w, rows, now)
        if got != want:
            bad.append("%s: got %s, want %s" % (name, got, want))
        bad += ["%s: id %s not read (%s)" % (name, i, reads["ids"]) for i in mi if i not in reads["ids"]]
        bad += ["%s: key %s not read (%s)" % (name, k, reads["keys"]) for k in mk if k not in reads["keys"]]
        bad += ["%s: id %s read" % (name, i) for i in ni if i in reads["ids"]]
        bad += ["%s: key %s read" % (name, k) for k in nk if k in reads["keys"]]
    for target, ws in wb_worlds():
        got, want = CP.withdrawn_by(ws), wb_oracle(ws)
        if got != want:
            bad.append("withdrawn_by %s %s: got %s, want %s" % (target, ws, got, want))
    for name, t, a, b, want, mi, mk in TIES:
        got, reads = CP.between(t, a, b)
        if got != want:
            bad.append("%s: got %s, want %s" % (name, got, want))
        bad += ["%s: id %s not read" % (name, i) for i in mi if i not in reads["ids"]]
        bad += ["%s: key %s not read" % (name, k) for k in mk if k not in reads["keys"]]
    return bad


# ---- the oracle: every failing condition collected, then the first by a fixed priority -----------------------
PRIORITY = ["withdrawn", "withdraw_wait", "taken_down", "lapsed", "lacks", "not_audience", "refused", "no_consent"]


def oracle(kind, party, lk, w):
    """kind: key record "kr" (commons), room chat "chat" (room r1), file "file" (commons)."""
    rid = {"kr": "kr", "chat": "c1", "file": "f1"}[kind]
    fails = {}
    if (w.get("withdrawn") or {}).get(rid):
        fails["withdrawn"] = "withdrawn:" + ",".join("%s=%d" % x for x in sorted(w["withdrawn"][rid]))
    if (w.get("withdraw_wait") or {}).get(rid):
        fails["withdraw_wait"] = "park:" + w["withdraw_wait"][rid]
    if (w.get("taken_down") or {}).get(rid):
        fails["taken_down"] = "taken_down:" + ",".join(sorted(w["taken_down"][rid]))
    if rid in (w.get("lapsed") or ()):
        fails["lapsed"] = "lapsed"
    if (w.get("lacks") or {}).get(rid):
        fails["lacks"] = "park:" + w["lacks"][rid]
    member = lambda k: k in (w.get("roster") or {}).get("r1", ())           # noqa: E731
    if party == "me":
        if kind == "chat" and not member("me") and rid not in (w.get("required") or ()):
            fails["not_audience"] = "not_audience"
        for p in PRIORITY:
            if p in fails:
                return fails[p]
        if kind == "chat" or rid in (w.get("required") or ()):
            return "hold"
        return "hold" if (w.get("trusted") or w.get("named_by_trusted")) else "hold_evictable"
    peer = party[1]
    attributed = lk["attributed"] == peer and lk["key_matches_row"]
    if attributed:
        if kind == "chat" and not member(peer):
            fails["not_audience"] = "not_audience"
    else:
        if kind != "kr":
            fails["not_audience"] = "not_audience"
    if lk["shaping"] == "shaped_only" and lk["size"] > 16384 and kind == "file" and lk["wants"] == "bytes":
        fails["refused"] = "refused_too_large"
    elif lk["shaping"] == "shaped_only" and lk["size"] > 65600:
        fails["refused"] = "refused_shaped_frame_limit"
    if attributed and rid in (w.get("replicated") or ()) and not (w.get("grants") or {}).get((peer, rid)):
        fails["no_consent"] = "no_consent"
    for p in PRIORITY:
        if p in fails:
            return fails[p]
    return "serve" if lk["wants"] == "bytes" and kind == "file" else "offer"


def sweep():
    rows = {"kr": KR, "chat": CHAT, "file": FILE}
    gone = [{}, {"withdrawn": {"X": [("w1", 3), ("w0", 4)]}}, {"withdraw_wait": {"X": "d1"}}, {"taken_down": {"X": ["t2", "t1"]}},
            {"lapsed": ["X"]}, {"lacks": {"X": "n1"}}]
    links = [link(attributed=a, key_matches_row=m, shaping=s, wants=wn, size=z)
             for a in (None, "bob", "mal") for m in (True, False) for s in ("offering", "shaped_only")
             for wn in ("row", "bytes") for z in (100, 70000)]
    for kind, g, lk, party, in_room, repl, grant, req, trusted in itertools.product(
            rows, gone, links, ("me", BOB), (True, False), (False, True), (False, True), (False, True), (False, True)):
        rid = rows[kind]["id"]
        w = {"me": "me", "roster": {"r1": ["me", "bob"] if in_room else ["alice"]}}
        if "lapsed" in g:
            w["lapsed"] = [rid]
        if "withdrawn" in g:
            w["withdrawn"] = {rid: [("w1", 3), ("w0", 4)]}
        if "withdraw_wait" in g:
            w["withdraw_wait"] = {rid: "d1"}
        if "taken_down" in g:
            w["taken_down"] = {rid: ["t2", "t1"]}
        if "lacks" in g:
            w["lacks"] = {rid: "n1"}
        if repl:
            w["replicated"] = [rid]
        if grant:
            w["grants"] = {("bob", rid): "g1"}
        if req:
            w["required"] = [rid]
        if trusted:
            w["trusted"] = ["x", "alice"]
        yield rows[kind], kind, party, lk, w


def sweep_problems(limit=3, first=False):
    bad, n = [], 0
    for r, kind, party, lk, w in sweep():
        n += 1
        got, want = CP.route(r, party, lk, w)[0], oracle(kind, party, lk, w)
        if got != want:
            bad.append("sweep %s %s %s %s: model %s, oracle %s" % (kind, party, lk, sorted(w), got, want))
            if first:
                break
    if not n:
        bad.append("no sweep world")
    return bad[:limit] + (["sweep: %d of %d worlds differ" % (len(bad), n)] if bad else [])


def misses(plant=None):
    saved = set(CP.MUT)
    if plant:
        CP.MUT.add(plant)
    try:
        hit = problems_of_cases()
        if plant:
            hit += sweep_problems(1, first=True) if not hit else []
        return hit
    finally:
        CP.MUT.clear()
        CP.MUT |= saved


def fixture():
    """The case table for the crate: each case's row, party, link and readings, the model's answer, the reads that
    must be there and the ones that must not."""
    def enc(w):
        w = dict(w)
        w["grants"] = [[p, i, g] for (p, i), g in sorted((w.get("grants") or {}).items())]
        w["withdrawn"] = {k: [list(x) for x in v] for k, v in (w.get("withdrawn") or {}).items()}
        return w
    routes = [{"name": n, "row": r, "party": p if p == "me" else p[1], "link": lk, "w": enc(w), "want": want,
               "ids": mi, "keys": mk, "no_ids": ni, "no_keys": nk}
              for n, r, p, lk, w, want, mi, mk, ni, nk in CASES]
    for i, (r, kind, party, lk, w) in enumerate(sweep()):
        if i % 997 == 0:
            routes.append({"name": "sweep %d" % i, "row": r, "party": party if party == "me" else party[1], "link": lk,
                           "w": enc(w), "want": CP.route(r, party, lk, w)[0], "ids": [], "keys": [], "no_ids": [],
                           "no_keys": []})
    live = []
    for n, r, p, lk, w, rows, now, want, mi, mk, ni, nk in LIVE:
        S = CN.state(rows)
        voiced, persons, owners = CCS.readings(S, rows, None)
        live.append({"name": n, "row": r, "party": p if p == "me" else p[1], "link": lk, "w": enc(w),
                     "consent": {"rows": [CCS._row_json(x) for x in rows], "voiced": voiced, "persons": persons,
                                 "owners": owners},
                     "now": now, "want": CP.route_live(r, p, lk, w, rows, now)[0], "ids": mi, "keys": mk,
                     "no_ids": ni, "no_keys": nk})
    ties = [{"name": n, "t": {"rooms": t.get("rooms", {}), "members": t.get("members", {}),
                             "persons": t.get("persons", {}), "owners": t.get("owners", {}), "seats": t.get("seats", {}),
                             "grants": t.get("grants", {})},
             "a": a, "b": b, "want": [want[0], list(want[1])] if len(want) > 1 else list(want), "ids": mi, "keys": mk} for n, t, a, b, want, mi, mk in TIES]
    def wb_want(ws):
        got = CP.withdrawn_by(ws)
        return {"gone": {"k": "gone", "by": [list(x) for x in got[1]]} if got[0] == "gone" else None,
                "wait": {"k": "wait", "x": got[1]} if got[0] == "wait" else None,
                "none": {"k": "none"}}[got[0]]
    wbs = [{"target": t, "ws": [[i, list(o)] for i, o in ws], "want": wb_want(ws)} for t, ws in wb_worlds()]
    return {"source": "models/causal_kernel/check_copy.py", "routes": routes, "live": live, "ties": ties, "withdrawn_by": wbs}


def main():
    problems = problems_of_cases() + sweep_problems()
    caught = 0
    for p in PLANTS + LIVE_PLANTS:
        h = misses(p)
        caught += bool(h)
        print("  plant %-24s %s" % (p, "caught by %d cases, first: %s" % (len(h), h[0][:110]) if h else "NOT CAUGHT"))
        if not h:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d ties, %d sweep worlds, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES) + len(LIVE), len(TIES),
             sum(1 for _ in sweep()), caught, len(PLANTS) + len(LIVE_PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
