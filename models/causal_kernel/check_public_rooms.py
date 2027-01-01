#!/usr/bin/env python3
"""
check_public_rooms.py: public_rooms.py, one function for each question of a public room (PUBLIC_ROOMS.md), and the
planted breaks of it.

  1. CASES: the named cases of each function, with the answer each must give (the text's, quoted in PUBLIC_ROOMS.md);
     the listing cases are asked in both orders of the rows;
  2. SWEEP: every room kind (public, private) x every node (two members' nodes, a node of an outsider) x the rows of a
     room x the asker and the node asked. Two sentences must hold in every world: a row is pushed only to a node whose
     owner is on the roster (the model of TLA+ `PublicRooms.tla`, Inv_NoServeToNonMember), and a row of a private room is
     read by no key outside its audience (whoever is asked);
  3. PLANTS: each planted break of public_rooms.py, which must change at least one case or world.

    python3 -I check_public_rooms.py      exit 1 on any difference; the last line is RESULT: ok: N cases, K of K planted breaks caught
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import check_key_grant as CG  # noqa: E402
import copy_row as CP  # noqa: E402
import key_grant as KG  # noqa: E402
import public_rooms as PR  # noqa: E402

row, link = CP.row, CP.link
PUB = {"id": "r1", "kind": "community", "membership": "public", "cohort_subkind": "public"}
PRIV = {"id": "r2", "kind": "community", "membership": "private", "cohort_subkind": None}
PAIR = {"id": "r3", "kind": "community", "membership": "private", "cohort_subkind": "public"}
W = {"roster": {"r1": ["alice", "bob"], "r2": ["alice", "bob"], "r3": ["alice"]},
     "owners": {"n_alice": "alice", "n_bob": "bob", "n_eve": "eve"}}
POST = row("p1", "chat:msg", signer="alice", scope="community", room="r1", names=["r1"])
POST2 = row("p2", "chat:msg", signer="alice", scope="community", room="r2", names=["r2"])
ROSTER = row("ro1", "group:roster", signer="alice", scope="community", room="r1")
ADDR = row("a1", "ownership:owner:node:v1", signer="alice", scope="addressed", room="r1", named=["alice"])
EVE_POST = row("e1", "chat:msg", signer="eve", scope="community", room="r1", names=["r1"])
EVE_REPLY = row("e2", "topical_relation:replies_to", signer="eve", scope="federation", names=["p1"])
ALICE_FED = row("a2", "topical_relation:replies_to", signer="alice", scope="federation", names=["p1", "r1"])
ATT = lambda n: link(attributed=n)
STRANGER = link(attributed=None)

# ---- the joiner rule
BIND = lambda i, scope: row(i, "ownership:owner:node:v1", signer="k", scope=scope, named=["n"])
WJ = {"bindings": {"n1": BIND("b1", "federation"), "n2": BIND("b2", "self"), "n3": BIND("b3", "federation")},
      "owners": {"n1": "k", "n2": "k", "n3": None}}

# ---- the listing
L1 = row("L1", "community:listing", signer="m", room="r1", duty=True)
L2 = row("L2", "community:listing", signer="m", room="r1", duty=True, supersedes="L1")
L3 = row("L3", "community:listing", signer="m", room="r1", duty=True)
LW = dict(L1, withdrawn=True)
LX = dict(L1, duty=False)
RG = lambda i, signer="t1", names=("L1",), **kw: dict(row(i, "regard:room", signer=signer, names=list(names)), positive=True, **kw)

# ---- a stream grant to a viewer
GS = CG.conclude(CG.BASE + [CG.G(sub="z", rk="z")])                                  # a viewer with no seat
GM = CG.conclude(CG.BASE + [CG.G(sub="b", rk="b")])                                  # a member
GBAD = CG.conclude(CG.BASE + [CG.G(sub="z", rk="z", signer="b")])                    # no seat, and a signer that is no sealer
GE = CG.conclude(CG.BASE + [CG.G(axis="epoch", minter="a", sub="z", rk="z")])
STAND = ("b", "b")
NS, NSL = ("concludes_nothing", KG.NOT_SEAT), ("concludes_nothing", KG.NOT_SEALER)

# (name, function returning the answer, the answer)
CASES = []


def case(name, fn, want):
    CASES.append((name, fn, want))


U = lambda t: ("undecided", t)
# who reads
case("reads: a public room is read by anyone", lambda: PR.reads(PUB), "anyone")
case("reads: a private room is read by its roster", lambda: PR.reads(PRIV), "roster")
case("reads: a private seating with a public reading is not decided", lambda: PR.reads(PAIR), U(PR.T_PAIR))
case("reads: a later version that states another membership moves nothing",
     lambda: PR.reads(PUB, [{"membership": "private"}]), "anyone")
case("reads: a later version that states public does not make a private room public",
     lambda: PR.reads(PRIV, [{"membership": "public"}]), "roster")
case("reads: a later version that states another subkind is not decided",
     lambda: PR.reads(PUB, [{"cohort_subkind": "geographic"}]), U(PR.T_LATER))
case("reads: a later version that states public for a private room is not decided, and is not read as public",
     lambda: PR.reads(PRIV, [{"membership": "public", "cohort_subkind": "public"}]), U(PR.T_LATER))
case("reads: a founding record with no membership reads public seating", lambda: PR.membership_of({"id": "x"}), "public")
# may read
case("read: a member's post is read by anyone who asks a member's node", lambda: PR.may_read(PUB, (), POST, "n_eve", "n_bob", W), True)
case("read: not by asking a node of an outsider", lambda: PR.may_read(PUB, (), POST, "n_eve", "n_eve", W), False)
case("read: the roster's own row, asked at a member's node", lambda: PR.may_read(PUB, (), ROSTER, "n_eve", "n_bob", W), True)
case("read: a row addressed to a key is not the room's to give", lambda: PR.may_read(PUB, (), ADDR, "n_eve", "n_bob", W), False)
case("read: a private room's row is read by a member's node", lambda: PR.may_read(PRIV, (), POST2, "n_bob", "n_bob", W), True)
case("read: not by an outsider, though it asks a member's node", lambda: PR.may_read(PRIV, (), POST2, "n_eve", "n_bob", W), False)
case("read: a public reading over a private seating is not decided", lambda: PR.may_read(PAIR, (), POST, "n_eve", "n_alice", W), U(PR.T_PAIR))
# pushed to
case("push: a member's node is offered the row", lambda: PR.pushed_to(PUB, (), POST, "n_bob", ATT("n_bob"), W), "offer")
case("push: a node whose owner has not joined is offered nothing", lambda: PR.pushed_to(PUB, (), POST, "n_eve", ATT("n_eve"), W), "not_audience")
case("push: nor a stranger's link", lambda: PR.pushed_to(PUB, (), POST, "n_eve", STRANGER, W), "not_audience")
case("push: a private room, the same", lambda: PR.pushed_to(PRIV, (), POST2, "n_eve", ATT("n_eve"), W), "not_audience")
case("push: a private room's member", lambda: PR.pushed_to(PRIV, (), POST2, "n_bob", ATT("n_bob"), W), "offer")
# the joiner rule
case("joiner: a key on a node with a federation-scope binding counts", lambda: PR.acceptance_counts(PUB, (), "k", ["n1"], WJ), True)
case("joiner: a binding held at self does not", lambda: PR.acceptance_counts(PUB, (), "k", ["n2"], WJ), False)
case("joiner: a binding that has ended does not", lambda: PR.acceptance_counts(PUB, (), "k", ["n3"], WJ), False)
case("joiner: a node with no binding does not", lambda: PR.acceptance_counts(PUB, (), "k", ["n9"], WJ), False)
case("joiner: no occurrence does not", lambda: PR.acceptance_counts(PUB, (), "k", [], WJ), False)
case("joiner: one node of several is enough", lambda: PR.acceptance_counts(PUB, (), "k", ["n2", "n1"], WJ), True)
case("joiner: a private room has no such rule", lambda: PR.acceptance_counts(PRIV, (), "k", ["n2"], WJ), True)
case("joiner: the pair is not decided", lambda: PR.acceptance_counts(PAIR, (), "k", ["n1"], WJ), U(PR.T_PAIR))
# the listing (both orders of the rows are asked below)
LISTING = [
    ("listing: one live row", [L1], "live", "L1"),
    ("listing: a rename is the live row", [L1, L2], "live", "L2"),
    ("listing: a withdrawn row is none", [LW], "live", None),
    ("listing: a row signed with no duty is none", [LX], "live", None),
    ("listing: two live rows are not decided", [L1, L3], "live", ("two_live", ["L1", "L3"])),
    ("listing: a trusted key's regard lists it", [L1, RG("g1")], "shown", True),
    ("listing: no regard lists it for nobody", [L1], "shown", False),
    ("listing: a regard by a key outside the trust set counts for nothing", [L1, RG("g1", signer="x9")], "shown", False),
    ("listing: a regard placed at self lists nothing", [L1, RG("g1", scope="self")], "shown", False),
    ("listing: a negative regard lists nothing", [L1, dict(RG("g1"), positive=False)], "shown", False),
    ("listing: a withdrawn regard lists nothing", [L1, RG("g1", withdrawn=True)], "shown", False),
    ("listing: a regard about another subject lists nothing", [L1, dict(RG("g1"), family="regard:person")], "shown", False),
    ("listing: a rename is listed for nobody until a trusted key signs one for it", [L1, L2, RG("g1")], "shown", False),
    ("listing: and is listed when one does", [L1, L2, RG("g1"), RG("g2", names=("L2",))], "shown", True),
    ("listing: a withdrawn listing is listed for nobody", [LW, RG("g1")], "shown", False),
]
for _n, _rows, _what, _want in LISTING:
    for _i, _o in enumerate((_rows, _rows[::-1])):
        if _what == "live":
            case(_n + ("" if _i == 0 else " (rows reversed)"), (lambda o=_o: (lambda r: r["id"] if isinstance(r, dict) else r)(PR.live_listing(o, "r1"))), _want)
        else:
            case(_n + ("" if _i == 0 else " (rows reversed)"), (lambda o=_o: PR.listing_shown(o, "r1", {"t1"})), _want)
case("listing: another room's listing is not this room's", lambda: PR.live_listing([L1], "r2"), None)
# items, the outside voice
case("item: a member's content row at the room's scope", lambda: PR.is_item(PUB, POST, W), True)
case("item: a non-member's row in the room is none", lambda: PR.is_item(PUB, EVE_POST, W), False)
case("item: a non-member's reply is none", lambda: PR.is_item(PUB, EVE_REPLY, W), False)
case("item: a member's reply at federation scope is none", lambda: PR.is_item(PUB, ALICE_FED, W), False)
case("item: a private room's content row is read as before", lambda: PR.is_item(PRIV, POST2, W), True)
case("reply: shown where its author is in the reader's trust set", lambda: PR.reply_shown("eve", {"eve"}), True)
case("reply: shown to nobody else", lambda: PR.reply_shown("eve", set()), False)
case("reply: shown where its author is seated in a room the reader reads", lambda: PR.reply_shown("alice", set(), ("r1",), W), True)
case("reply: not where the room is not read", lambda: PR.reply_shown("alice", set(), (), W), False)
# streams
case("stream: a viewer with no seat is granted the key of a public room's stream", lambda: PR.stream_grant(PUB, (), GS, "g", "stream", STAND), ("concludes", "no_seat"))
case("stream: a member is granted as before", lambda: PR.stream_grant(PUB, (), GM, "g", "stream", STAND), ("concludes", "sealer"))
case("stream: in a private room it is refused, no seat", lambda: PR.stream_grant(PRIV, (), GS, "g", "stream", STAND), NS)
case("stream: every other leg still stands (a signer that is no sealer)", lambda: PR.stream_grant(PUB, (), GBAD, "g", "stream", STAND), NSL)
case("stream: the epoch axis is not excused", lambda: PR.stream_grant(PUB, (), GE, "g", "epoch", STAND), NS)
case("stream: the pair is not decided", lambda: PR.stream_grant(PAIR, (), GS, "g", "stream", STAND), U(PR.T_PAIR))
case("publisher: a member", lambda: PR.publisher_allowed(PUB, (), True), ("allowed",))
case("publisher: a key that is not a member is refused", lambda: PR.publisher_allowed(PUB, (), False), ("refused", PR.NOT_PUBLISHER))
case("publisher: a room that is not public is not asked here", lambda: PR.publisher_allowed(PRIV, (), False), ("not_asked",))
case("rotation: a viewer who leaves forces none", lambda: PR.leave_forces_rotation(PUB, (), "viewer"), False)
case("rotation: a member removed forces one", lambda: PR.leave_forces_rotation(PUB, (), "member"), True)
case("rotation: in a gated room a leaving forces one", lambda: PR.leave_forces_rotation(PRIV, (), "viewer"), True)
# declarations
D = PR.declaration_refused
INF = {"kind": "infrastructure", "membership": "private"}
case("declare: an infrastructure community that declares private is refused", lambda: D(INF), ("refused", PR.PRIVATE_REFUSED))
case("declare: a designated body too", lambda: D({"kind": "designated", "membership": "private"}), ("refused", PR.PRIVATE_REFUSED))
case("declare: at a later version too", lambda: D(dict(INF, founding_membership="public"), True), ("refused", PR.PRIVATE_REFUSED))
case("declare: an infrastructure community that declares public stands", lambda: D({"kind": "infrastructure", "membership": "public"}), ("ok",))
case("declare: a private community stands", lambda: D({"kind": "community", "membership": "private"}), ("ok",))
case("declare: a self room that carries membership is refused", lambda: D({"kind": "self", "membership": "private"}), ("refused", PR.NOT_A_COMMUNITY))
case("declare: a family too", lambda: D({"kind": "family", "membership": "public"}), ("refused", PR.NOT_A_COMMUNITY))
case("declare: a family with none stands", lambda: D({"kind": "family"}), ("ok",))
case("declare: a later version that states another membership concludes nothing",
     lambda: D({"kind": "community", "membership": "public", "founding_membership": "private"}, True), ("concludes_nothing",))
case("declare: a private seating with a public reading is not decided", lambda: D({"kind": "community", "membership": "private", "cohort_subkind": "public"}), U(PR.T_PAIR))

# ---- the sweep
NODES = ("n_alice", "n_bob", "n_eve")
ROOMS = ((PUB, (POST, ROSTER, ADDR)), (PRIV, (POST2,)))


def sweep():
    """(description, problem or None) for each world."""
    for (rec, rows), r, node, serving in itertools.product(ROOMS, range(3), NODES, NODES):
        if r >= len(rows):
            continue
        rw = rows[r]
        member = W["owners"][node] in W["roster"][rec["id"]]
        pushed = PR.pushed_to(rec, (), rw, node, ATT(node), W)
        bad = None
        if pushed == "offer" and not member:
            bad = "pushed to a node whose owner has not joined"
        asked = PR.may_read(rec, (), rw, node, serving, W)
        if rec is PRIV and asked is True and not member:
            bad = "a private room's row read by an outsider"
        if rec is PUB and rw is ADDR and asked is True and not member:
            bad = "a row addressed to a key read by an outsider"
        yield "%s %s at %s asked of %s" % (rec["id"], rw["id"], node, serving), bad


def problems():
    bad = []
    for n, fn, want in CASES:
        got = fn()
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    for d, b in sweep():
        if b:
            bad.append("%s: %s" % (d, b))
    return bad


PLANTS = ["membership_latest", "reads_pair_defaulted", "reads_later_subkind", "reads_subkind_unread",
          "read_ask_any_node", "read_public_no_ask", "read_every_row", "push_public_to_all",
          "joiner_rule_private", "joiner_any_node", "joiner_self_binding", "joiner_revoked", "joiner_rule_unread",
          "listing_superseded_live", "listing_withdrawn_live", "listing_no_duty",
          "regard_outside_trust", "regard_stale", "regard_not_federation", "regard_negative", "regard_withdrawn", "regard_any_room",
          "item_any_signer", "item_any_scope", "reply_shown_to_all", "reply_trust_unread",
          "stream_viewer_needs_seat", "stream_all_axes", "stream_other_legs_unread", "publisher_any",
          "viewer_leave_rotates", "member_leave_free",
          "decl_private_unread", "decl_later_unread", "decl_not_community_unread", "decl_later_moves", "decl_pair_refused", "decl_pair_ok"]


def main():
    PR.MUT.clear()
    bad = problems()
    n = len(CASES) + sum(1 for _ in sweep())
    caught = 0
    for p in PLANTS:
        PR.MUT.clear()
        PR.MUT.add(p)
        try:
            h = problems()
        finally:
            PR.MUT.clear()
        caught += bool(h)
        print("  plant %-26s %s" % (p, "caught by %d, first: %s" % (len(h), h[0][:100]) if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % p)
    for b in bad:
        print(b)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), n, caught, len(PLANTS))
          if not bad else "RESULT: %d problems: %d cases, %d of %d planted breaks caught" % (len(bad), n, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
