#!/usr/bin/env python3
"""
check_key_grant.py: does a key grant conclude (CC 3.3.2; key_grant.py, the crate's `key_grant` module).

  1. CASES: each leg alone, per axis, at `self` and at a room; the shape; the sealing row of the content axis (held, not held,
     its placement waiting or refused); forwards (a chain through a forward, a chain that falls, a chain beside one that
     stands, another mint, another voice, a signer that is not the voice's, a presentation that is not complete);
  2. LANE B: every kind of end of the signing key (none, revoke-all, revoked_after before / not before the grant's instant,
     a rotation) x where the grant lies (in the end's past, concurrent, the end in the grant's past) x the end held or not,
     against a table, and the reader's own line;
  3. LANE A: `in_force_at` over a roster eviction of the signing key in the grant's past / concurrent / after;
  4. the planted breaks of key_grant.py, each paired with a case that must change.
`fixture(with_refs)` is the table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/key_grant.json).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import key_end as KE  # noqa: E402
import key_grant as KG  # noqa: E402
import seat as ST  # noqa: E402

ACC = lambda r, P, past: True
SEALER = ("concludes", "sealer")
NOTHING = lambda t: ("concludes_nothing", t)
NS, NV, NSL = KG.NOT_SEAT, KG.NOT_VOICE, KG.NOT_SEALER

F = ST.found("f", "a", ["a", "b"], cosigners=("b",))                                   # room f: members a, b
S0 = ST.offer("S", "k1", ("k1",), "self", "@", "self")                                 # person k1 and its key k2
A2 = ST.offer("a2", "k1", "k2", "self", "S", "group", ("S",), head=("S",), policy="self_roster_add", counted="self",
              cosigners=("k2",))
T0 = ST.offer("T", "t1", ("t1",), "self", "@", "self")                                 # person t1 also seats k2: k2 is of two persons
A3 = ST.offer("a3", "t1", "k2", "self", "T", "group", ("T",), head=("T",), policy="self_roster_add", counted="self",
              cosigners=("k2",))
ADDK = ST.offer("addk", "a", "k1", "member", "f", "group", ("f",), head=("f",), cosigners=("k1", "a", "b"))   # person k1 is a member
BASE = [F, S0, A2, ADDK]
AREC = KE.rec("arec", "a", 1, None, typ="user")


def G(id="g", signer="a", axis="stream", sub="b", rk="b", owner="a", room="f", names=(), head=("addk",), **kw):
    return KG.grant(id, signer, axis, sub, rk, owner=owner, room=room, head=head, names=("a2",) + tuple(names), **kw)


def conclude(rows):
    return CK.concluded(CK.kept(list(rows)), ACC)


def case(name, rows, gid, want, **opts):
    return {"name": name, "rows": rows, "gid": gid, "want": want, "opts": opts}


E = lambda **kw: dict(G(axis="epoch", minter="a", **kw))
A4 = ST.offer("a4", "k1", "k3", "self", "S", "group", ("a2",), head=("a2",), policy="self_roster_add", counted="self",
              cosigners=("k3", "k2"))
DEV = BASE + [A4]                                                                      # person k1 with the devices k2 and k3


def D(names=(), **kw):
    """A grant of person k1 signed by its device k2."""
    return G(signer="k2", owner="k1", names=("a4",) + tuple(names), **kw)


def RM(names=()):
    """The removal of k2 from k1's own roster, counted by k1 and k3."""
    return ST.unseat("rm", "k1", "k2", "self", "S", "group", ("a4",) + tuple(names), head=("a4",), policy="self_roster_evict",
                     counted="self", cosigners=("k3",))


SEAL = dict(KG.sealing("s1", "a", "dg", head=("addk",)), scope_room="f")
CASES = [
    case("stream: the owner signs for a voice on the roster", BASE + [G()], "g", SEALER),
    case("a row that is no key grant is not one", BASE + [G(shape=False)], "g", ("not_a_grant",)),
    case("a row with no recipient_key is not one", BASE + [G(rk=None)], "g", ("not_a_grant",)),
    case("a row not held waits on itself", BASE, "g", ("waits", ("row", "g"))),
    # leg 2: the voice is seated
    case("the voice is not on the room's roster", BASE + [G(sub="z", rk="z")], "g", NOTHING(NS)),
    case("at self the voice is the owner", BASE + [G(room=None, sub="a", rk="a", owner="a")], "g", SEALER),
    case("at self the voice is not the owner", BASE + [G(room=None, sub="b", rk="b", owner="a")], "g", NOTHING(NS)),
    case("the roster's head is not held: it waits on it", BASE + [G(head=("zz",))], "g", ("waits", ("row", "g"))),
    # leg 3: the recipient key is the voice's at the row
    case("a key of the voice's person", BASE + [G(sub="k1", rk="k2", names=("S",))], "g", SEALER),
    case("a key of another person", BASE + [G(sub="b", rk="k2", names=("S",))], "g", NOTHING(NV)),
    case("a key of two persons", BASE + [T0, A3, G(sub="k1", rk="k2", names=("S", "T", "a3"))], "g", NOTHING(NV)),
    case("a key no roster seats is its own voice", BASE + [G(sub="b", rk="b")], "g", SEALER),
    case("a key no roster seats is not another voice", BASE + [G(sub="b", rk="b2")], "g", NOTHING(NV)),
    # leg 4: the signer speaks for the sealer
    case("stream: a cosigner that is the owner counts", BASE + [G(signer="b", cosigners=("a",))], "g", SEALER),
    case("stream: one proven key that counts is enough where another's own end cuts it",
         BASE + [KE.rec("k2rec", "k2", 1, None, typ="user"), G(signer="k2", cosigners=("k1",), owner="k1", names=("S", "k2rec")),
                 KE.revoke("k2rv", "k2", None, names=("k2rec", "g"))], "g", SEALER),
    case("stream: a signer that is not the owner", BASE + [G(signer="b")], "g", NOTHING(NSL)),
    case("stream: a key of the owner's person", BASE + [G(signer="k2", owner="k1", names=("S",))], "g", SEALER),
    case("stream: the owner is the room and the signer a member", BASE + [G(signer="b", owner="f")], "g", SEALER),
    case("stream: the owner is the room and the signer no member", BASE + [G(signer="z", owner="f")], "g", NOTHING(NSL)),
    case("epoch: the minter is seated and signs", BASE + [E()], "g", SEALER),
    case("epoch: a key of the minter's person signs", BASE + [dict(E(signer="k2", names=("S",)), kg=dict(E()["kg"], minter="k1"))],
         "g", SEALER),
    case("epoch: the minter is not seated", BASE + [dict(E(), kg=dict(E()["kg"], minter="z"), signer="z")], "g", NOTHING(NSL)),
    case("epoch: the signer is not the minter", BASE + [E(signer="b")], "g", NOTHING(NSL)),
    case("epoch at self: the minter is the owner", BASE + [E(room=None, sub="a", rk="a")], "g", SEALER),
    case("epoch at self: the minter is not the owner", BASE + [E(room=None, sub="b", rk="b", owner="b")], "g", NOTHING(NSL)),
    case("content: no sealing row held waits for it", BASE + [G(axis="content", at_rest="dg", owner="a")], "g",
         ("waits", ("sealing", "dg"))),
    case("content: the owner is the writer of the sealing row", BASE + [SEAL, G(axis="content", at_rest="dg", owner="a")], "g", SEALER,
         placed={"s1": ("placed", "f")}),
    case("content: the owner is the family the sealing row is placed in, a cosigner is the writer", BASE + [SEAL, G(axis="content", at_rest="dg", owner="f",
                                                                                        signer="b", cosigners=("a",))],
         "g", SEALER, placed={"s1": ("placed", "f")}),
    case("content: the owner is the family and no proven key is the writer's", BASE + [SEAL, G(axis="content", at_rest="dg", owner="f",
                                                                                          signer="b")],
         "g", NOTHING(NSL), placed={"s1": ("placed", "f")}),
    case("content: the owner is the family and the signer a key of the writer", BASE + [SEAL, G(axis="content", at_rest="dg", owner="f")],
         "g", SEALER, placed={"s1": ("placed", "f")}),
    case("content: the owner is neither", BASE + [SEAL, G(axis="content", at_rest="dg", owner="q")], "g", NOTHING(NSL),
         placed={"s1": ("placed", "f")}),
    case("content: the placement of the sealing row waits", BASE + [SEAL, G(axis="content", at_rest="dg", owner="f")], "g",
         ("waits", ("row", "m1")), placed={"s1": ("wait", "m1")}),
    case("content: the placement of the sealing row is refused", BASE + [SEAL, G(axis="content", at_rest="dg", owner="f")], "g",
         NOTHING(NSL), placed={"s1": ("refused",)}),
    case("content: a key of the writer's person signs", BASE + [KG.sealing("s2", "k1", "dg", head=("addk",), names=("a2",)),
                                                              G(axis="content", at_rest="dg", owner="k1", signer="k2", names=("S",))],
         "g", SEALER, placed={"s2": ("placed", "f")}),
    # a device removed from its person's own roster (CC 3.3.2: the seat is read in the row's own causal past)
    case("a grant concurrent with the removal of the device that signed it stands", DEV + [D(), RM()], "g", SEALER),
    case("a grant in the past of the removal of its signer stands", DEV + [D(), RM(names=("g",))], "g", SEALER),
    case("a grant signed after the removal of its signer concludes nothing", DEV + [RM(), D(names=("rm",))], "g", NOTHING(NSL)),
    case("a grant concurrent with the removal of the recipient's device stands", DEV + [G(sub="k1", rk="k2", names=("a4",)), RM()], "g",
         SEALER),
    case("content: a grant stands where the device that sealed the row is removed beside both",
         DEV + [KG.sealing("s3", "k2", "dg", head=("addk",), names=("a4",)), D(axis="content", at_rest="dg", names=("s3",)), RM()],
         "g", SEALER, placed={"s3": ("placed", "f")}),
    case("epoch: a mint concurrent with the removal of the minter's device stands",
         DEV + [dict(E(signer="k2", names=("a4",)), kg=dict(E()["kg"], minter="k1")), RM()], "g", SEALER),
    # forwards (epoch only)
    case("a forward cites a grant that concludes by the sealer", BASE + [E(id="g1", sub="b", rk="b"),
                                                                       G(id="f1", axis="epoch", minter="a", signer="b", cites=("g1",))],
         "f1", ("concludes", "forward", "g1")),
    case("a forward of another mint concludes nothing", BASE + [E(id="g1", epoch=2),
                                                              G(id="f1", axis="epoch", minter="a", signer="b", cites=("g1",))],
         "f1", NOTHING(NSL)),
    case("a forward to another voice concludes nothing", BASE + [dict(E(id="g1", sub="a", rk="a")),
                                                               G(id="f1", axis="epoch", minter="a", signer="b", cites=("g1",))],
         "f1", NOTHING(NSL)),
    case("a forward signed by a key that is not the voice's", BASE + [E(id="g1"),
                                                                    G(id="f1", axis="epoch", minter="a", signer="z", cites=("g1",))],
         "f1", NOTHING(NSL)),
    case("a forward through a forward", BASE + [E(id="g1"), G(id="f1", axis="epoch", minter="a", signer="b", cites=("g1",)),
                                                G(id="f2", axis="epoch", minter="a", signer="b", cites=("f1",))],
         "f2", ("concludes", "forward", "g1")),
    case("a forward cites a grant that concludes nothing: the chain falls", BASE + [E(id="g1", signer="z"),
                                                                                  G(id="f1", axis="epoch", minter="a", signer="b",
                                                                                    cites=("g1",))],
         "f1", NOTHING(NSL)),
    case("a forward stands where some cited chain stands", BASE + [E(id="g1"), E(id="g0", signer="z"),
                                                                 G(id="f1", axis="epoch", minter="a", signer="b", cites=("g0", "g1"))],
         "f1", ("concludes", "forward", "g1")),
    case("a forward whose first grant is cut by its signer's end: the chain falls",
         BASE + [AREC, dict(E(id="g1", names=("arec",)), at=5), KE.revoke("rv", "a", None, names=("g1",)),
                 G(id="f1", axis="epoch", minter="a", signer="b", cites=("g1", "rv"))], "f1", NOTHING(NSL)),
    case("a forward whose voice key's own end cuts it", BASE + [KE.rec("brec", "b", 1, None, typ="user"), E(id="g1"),
                                                              G(id="f1", axis="epoch", minter="a", signer="b", cites=("g1",),
                                                                names=("brec",)),
                                                              KE.revoke("brv", "b", None, names=("f1",))],
         "f1", NOTHING(NSL)),
    case("a forward cites a row not held: it waits on it", BASE + [G(id="f1", axis="epoch", minter="a", signer="b", cites=("zz",))],
         "f1", ("waits", ("row", "f1"))),
    case("a forward diamond reads each grant once", BASE + [E(id="g1"), G(id="f1", axis="epoch", minter="a", signer="b", cites=("g1",)),
                                                          G(id="f2", axis="epoch", minter="a", signer="b", cites=("g1",)),
                                                          G(id="f3", axis="epoch", minter="a", signer="b", cites=("f1", "f2"))],
         "f3", ("concludes", "forward", "g1")),
    case("the host's presentation is not complete and no chain stands: it waits", BASE + [E(id="g1", signer="z"),
                                                                                          G(id="f1", axis="epoch", minter="a",
                                                                                            signer="b", cites=("g1",))],
         "f1", ("waits", ("incomplete",)), complete=False),
    case("the host's presentation is not complete and a chain stands: it concludes", BASE + [E(id="g1"),
                                                                                           G(id="f1", axis="epoch", minter="a",
                                                                                             signer="b", cites=("g1",))],
         "f1", ("concludes", "forward", "g1"), complete=False),
    case("a forward whose recipient key is not the voice's concludes nothing: only leg 4 is forwarded",
         BASE + [E(id="g1"), G(id="f1", axis="epoch", minter="a", signer="b", rk="b2", cites=("g1",))], "f1", NOTHING(NV)),
    case("a forward on the stream axis is not read", BASE + [G(id="g1"), G(id="f1", signer="b", cites=("g1",))], "f1", NOTHING(NSL)),
]

# ---- lane B: the signer's own end, over a table ---------------------------------------------------------------------
ENDS = ("none", "all", "after_3", "rotation")
WHERE = ("in_past", "concurrent", "end_in_past")
ATS = (2, 5)


def lane_b_rows(end, where, at, held=True):
    g = dict(G(names=("arec",)), at=at)
    rows = BASE + [AREC]
    if end == "none" or not held:
        return rows + [g]
    names = {"in_past": ("g",), "concurrent": ("arec",), "end_in_past": ("arec",)}[where]
    e = {"all": KE.revoke("rv", "a", None, names=names), "after_3": KE.revoke("rv", "a", 3, names=names),
         "rotation": KE.rec("rot", "a9", 2, None, typ="node", succ_of="a", at_old=1, sigs=("a", "a9"), names=names)}[end]
    if where == "end_in_past":
        g = dict(g, names=g["names"] + (e["id"],))
        rows = rows + [e, g]
    else:
        rows = rows + [g, e]
    return rows


def lane_b_want(end, where, at, held=True):
    """The table: does the grant's signature count (an end reads the rows in its past; revoke-all reads none; a stated bound
    reads those before it)."""
    if end == "none" or not held:
        return True
    if end == "all":
        return False
    if where != "in_past":
        return False
    return True if end == "rotation" else at < 3


def lane_b_problems():
    bad, n = [], 0
    for end, where, at, held in itertools.product(ENDS, WHERE, ATS, (True, False)):
        rows = lane_b_rows(end, where, at, held)
        want = SEALER if lane_b_want(end, where, at, held) else NOTHING(NSL)
        for order in (rows, rows[::-1]):
            got = KG.concludes(conclude(order), "g")
            n += 1
            if got != want:
                bad.append("lane B: %s %s at %s held %s: model %r, table %r" % (end, where, at, held, got, want))
    lane_b_problems.n = n
    return bad


def keep_rows(end, at=2, first=()):
    g = dict(G(names=("arec",)), at=at, held_first=tuple(first))
    e = (KE.rec("rv", "a9", 2, None, typ="node", succ_of="a", at_old=1, sigs=("a", "a9"), names=("arec",)) if end == "rotation" else
         KE.revoke("rv", "a", None if end == "all" else 3, names=("arec",)))
    u = CK.row("u", "note", "r", ("g",))                                  # a row of reader r that holds the grant, with no end in its past
    return BASE + [AREC, g, e, u]


# (name, the end, the reader, the answer, the grant's instant, the ends the store held it before): a grant is a row signed alone (#160)
KEEP = [("the reader's own line keeps a grant it held before the end", "after_3", "r", SEALER, 2, ()),
        ("the reader's own line keeps nothing against a revoke-all", "all", "r", NOTHING(NSL), 2, ()),
        ("a reader with no row that holds the grant keeps nothing", "after_3", "z", NOTHING(NSL), 2, ()),
        ("a grant dated at the moment falls, though the reader's own line held it first", "after_3", "r", NOTHING(NSL), 3, ()),
        ("a grant the store held before the revocation, dated before the moment, stands", "after_3", None, SEALER, 2, ("rv",)),
        ("and dated at the moment it falls", "after_3", None, NOTHING(NSL), 3, ("rv",)),
        ("and under a revoke-all it falls", "all", None, NOTHING(NSL), 2, ("rv",)),
        ("a grant the store held before the key's rotation stands", "rotation", None, SEALER, 2, ("rv",)),
        ("and one it did not falls", "rotation", None, NOTHING(NSL), 2, ())]


def keep_problems():
    bad = []
    for n, end, reader, want, at, first in KEEP:
        got = KG.concludes(conclude(keep_rows(end, at, first)), "g", reader=reader)
        if got != want:
            bad.append("%s: model %r, want %r" % (n, got, want))
    return bad


# ---- lane A ------------------------------------------------------------------------------------------------------
EV = lambda **kw: CK.row("ev", "note", "b", kw.pop("names", ("addk",)), head=("addk",), **kw)
LANE_A = [
    ("an eviction of the signer concurrent with the grant, at a row that has both: out of force", BASE + [G(), EV(), CK.row("at", "note", "x", ("g", "ev"))],
     "g", "at", ["ev"], False),
    ("the same eviction, at a row that has only the grant: in force", BASE + [G(), EV(), CK.row("at", "note", "x", ("g",))], "g", "at",
     ["ev"], True),
    ("an eviction in the grant's past: the grant stands", BASE + [EV(), G(names=("ev",)), CK.row("at", "note", "x", ("g",))], "g", "at",
     ["ev"], True),
    ("a grant in the eviction's past: it stands", BASE + [G(), EV(names=("addk", "g")), CK.row("at", "note", "x", ("ev",))], "g", "at",
     ["ev"], True),
    ("no eviction of the signer: in force", BASE + [G(), CK.row("at", "note", "x", ("g",))], "g", "at", [], True),
]


def lane_a_problems():
    bad = []
    for n, rows, gid, at, rem, want in LANE_A:
        got = KG.in_force_at(conclude(rows), gid, at, rem)
        if got != want:
            bad.append("lane A: %s: model %r, want %r" % (n, got, want))
    return bad


PLANTS = [
    ("seat_unread", "the voice is not on the room's roster"),
    ("key_of_voice_unread", "a key of another person"),
    ("author_fallback_unread", "a key no roster seats is its own voice"),
    ("concurrent_eviction_cuts", "a grant concurrent with the removal of the device that signed it stands"),
    ("sealer_unread", "stream: a signer that is not the owner"),
    ("end_unread", "lane B: all in_past"),
    ("end_any_key", "stream: one proven key that counts is enough where another's own end cuts it"),
    ("forward_unread", "a forward cites a grant that concludes by the sealer"),
    ("forward_every_chain", "a forward stands where some cited chain stands"),
    ("forward_first_chain", "a forward stands where some cited chain stands"),
    ("forward_end_unread", "a forward whose voice key's own end cuts it"),
    ("placement_stated", "content: the placement of the sealing row is refused"),
    ("minter_unread", "epoch: the minter is not seated"),
    ("forward_any_leg", "a forward whose recipient key is not the voice's concludes nothing: only leg 4 is forwarded"),
    ("mint_any", "a forward of another mint concludes nothing"),
    ("voice_any", "a forward to another voice concludes nothing"),
    ("concurrent_unread", "an eviction in the grant's past: the grant stands"),
    ("past_ends", "an eviction in the grant's past: the grant stands"),
]


def problems_of_cases():
    bad = []
    for c in CASES:
        got = KG.concludes(conclude(c["rows"]), c["gid"], placed=c["opts"].get("placed"), complete=c["opts"].get("complete", True))
        if got != c["want"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["want"]))
        got2 = KG.concludes(conclude(c["rows"][::-1]), c["gid"], placed=c["opts"].get("placed"),
                            complete=c["opts"].get("complete", True))
        if got2 != got:
            bad.append("%s: order: %r then %r" % (c["name"], got, got2))
    return bad + lane_b_problems() + keep_problems() + lane_a_problems()


def misses(plant=None):
    KG.MUT.clear()
    if plant:
        KG.MUT.add(plant)
    try:
        return problems_of_cases()
    finally:
        KG.MUT.clear()


def flat(w):
    return [w[0]] + [x for p in w[1:] for x in (p if isinstance(p, tuple) else (p,))]


def marked(rows):
    """The rows for the crate: a grant says whether its owner is a row (a room) or a key."""
    ids = {r["id"] for r in rows}
    return [dict(r, kg=dict(r["kg"], owner_row=r["kg"]["owner"] in ids)) if "kg" in r else r for r in rows]


def fixture(with_refs):
    cases = []
    for c in CASES:
        refs = {}
        cases.append({"name": c["name"], "rows": with_refs(marked(c["rows"]), refs), "refs": refs, "gid": c["gid"],
                      "placed": {k: list(v) for k, v in (c["opts"].get("placed") or {}).items()},
                      "complete": c["opts"].get("complete", True), "reader": None, "want": flat(c["want"])})
    for end, where, at, held in itertools.product(ENDS, WHERE, ATS, (True, False)):
        refs = {}
        rows = lane_b_rows(end, where, at, held)
        want = SEALER if lane_b_want(end, where, at, held) else NOTHING(NSL)
        cases.append({"name": "lane B: %s %s at %s held %s" % (end, where, at, held), "rows": with_refs(marked(rows), refs), "refs": refs,
                      "gid": "g", "placed": {}, "complete": True, "reader": None, "want": flat(want)})
    for n, end, reader, want, at, first in KEEP:
        refs = {}
        cases.append({"name": n, "rows": with_refs(marked(keep_rows(end, at, first)), refs), "refs": refs, "gid": "g", "placed": {}, "complete": True,
                      "reader": reader, "want": flat(want)})
    force = []
    for n, rows, gid, at, rem, want in LANE_A:
        refs = {}
        force.append({"name": n, "rows": with_refs(marked(rows), refs), "refs": refs, "gid": gid, "at": at, "removals": rem, "want": want})
    return {"source": "models/causal_kernel/check_key_grant.py", "cases": cases, "in_force": force}


def main():
    problems = problems_of_cases()
    caught = 0
    for mut, case_ in PLANTS:
        h = misses(mut)
        killed = any(p.startswith(case_) or case_ in p for p in h)
        caught += killed
        print("  plant %-24s %s" % (mut, "caught by %d" % len(h) if killed else "NOT CAUGHT by %r" % case_))
        if not killed:
            problems.append("plant %s not caught by %s" % (mut, case_))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d lane B worlds, %d keep cases, %d lane A cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), getattr(lane_b_problems, "n", 0), len(KEEP),
             len(LANE_A), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
