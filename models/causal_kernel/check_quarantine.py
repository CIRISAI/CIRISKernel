#!/usr/bin/env python3
"""
check_quarantine.py: what a standing quarantine withholds (QUARANTINE_WITHHELD.md; quarantine.py, the crate's `quarantine` module).

  1. CASES over REAL rows (a room of four, a slash holder's marker that takes effect, its release, the marker's own end when its signer
     loses the seat, E1 to E8, two markers of one key by two holders, one key marked in one of two rooms, the key's record, roster rows,
     its `membership:*` rows of the room (a resignation, an acceptance, a widening, a removal) and markers, a blob named by withheld and free rows, a placement that waits). Each case asserts the seat reads it relies on
     (`effects`: a marker in force or not, a row concluded, a person), so a marker or a release that is only a stand-in cannot pass.
  2. Every case in other row orders: the same answers.
  3. The BLOB half: quarantine.may_offer over blob.py's gates, files in blob.py's dialect with their twins among the seat rows.
  4. SWEEP over small worlds of markers, releases and posts: row order never matters; adding a withhold never frees a row; a release
     frees only what its named withhold held; a group with no marker is always Free.
  5. The planted breaks of quarantine.py, each caught by a named case.
`fixture(with_refs)` is the table for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/quarantine.json).
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import blob as BL  # noqa: E402
import check_lone_acts as LA  # noqa: E402
import copy_row as CP  # noqa: E402
import key_end as KE  # noqa: E402
import quarantine as Q  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
OBJ = "g"
FREE = ("free",)
RULE = LA.RULE
G = LA.G                      # room g: p1..p4; p1 and p2 hold slash and takedown, p4 holds review; p3 posts
G2 = ST.found("g2", "p1", ("p1", "p3"), {"moderate": ("p1",), "slash": ("p1",)}, cosigners=("p3",))      # a second room: p1 holds moderate (declared, so held: CC 4.5.4) and slash, p3 a member
S3 = ST.offer("S3", "p3", ("p3",), "self", "@", "self")                              # p3's own roster (its person)
A3B = ST.offer("a3b", "p3", "p3b", "self", "S3", "group", ("S3",), head=("S3",), policy="self_roster_add", counted="self", cosigners=("p3b",))
S3o, A3Bo = dict(S3, family="identity:occurrence"), dict(A3B, family="identity:occurrence")
OWN3 = ST.offer("bn", "n3", "p3", "owner", "n3", "self", ("S3",), cosigners=("p3",))                  # n3 is a node p3 owns
AN3 = ST.offer("an3", "p1", "n3", "member", "g", "group", ("g",), head=("g",), policy="community_invite", cosigners=("p2", "p3", "n3"))        # the person-level rows, as the wire names them


def post(i, signer, room="g", names=None, **kw):
    """A row of a room: its family places it at the community, in `room`."""
    return CK.row(i, "post", signer, tuple(names) if names is not None else (room,), room=room, family="chat:message", cohort_scope="community", **kw)


def stated(rows):
    """Every row states its issuer (`iss`, a fact of the row proven at the door). The cases state it as the signing key unless the row says
    otherwise: a person's device states the person."""
    return [dict(r, iss=r.get("iss", r["signer"])) for r in rows]


def mark(i, signer, target, state="withhold", room="g", names=(), heads=None, **kw):
    """A marker placed in `room` (its seat object and its placement are one room)."""
    return LA.act(i, "quarantine:" + state, signer, heads=heads or (room,), names=tuple(names), obj=room, target=target, room=room,
                  cohort_scope="community", **kw)


QW = mark("qw", "p1", "p3")
QR = mark("qr", "p1", "p3", "release", names=("qw",), **{})
QR = dict(QR, target="qw")
BASE = [G, post("c1", "p3"), post("c4", "p4")]
LAY = ST.withdraw("ld", "p1", "g", ("qw",), scope="slash")           # p1 lays its slash duty down after qw
ACK = CK.row("ak", "ack", "p2", ("qw",), of="qw")                     # p2, the other slash holder, receipts it (E8)


def mem(r, stage):
    """A `membership:{stage}` row of the room g (the roster rows of the room, CC 3.4.5.1): placed in it at the community."""
    return dict(r, family="membership:" + stage, room="g", cohort_scope="community")


Q1 = mark("q1", "p2", "p1")                                                   # p2's withhold of p1
RES3 = mem(ST.resignation("rs", "p3", "g", ("g",)), "resignation")             # p3's resignation from g
ACC3 = mem(ST.accept("ac", "p3", None, ("g",), scope="member", obj="g"), "acceptance")
REM1 = mem(ST.unseat("us", "p1", "p4", "member", "g", "group", ("g",), head=("g",), policy="community_remove", cosigners=("p2",)), "removal")
WID1 = mem(ST.offer("wd", "p1", "p9", "member", "g", "group", ("g",), head=("g",), policy="community_invite", cosigners=("p2", "p3", "p9")),
           "widening")


def case(name, rows, asks, effects=()):
    return {"name": name, "rows": rows, "asks": asks, "effects": list(effects)}


def W_(i):
    return ("withheld", i)


def WT(x):
    return ("waits", x)


CASES = [
    case("no marker: every row is free", BASE, {"c1": FREE, "c4": FREE}),
    case("a withhold by a slash holder takes effect: the marked key's row is withheld, another's is free", BASE + [QW],
         {"c1": W_("qw"), "c4": FREE}, [("inforce", "qw", True), ("concluded", "c1", True)]),
    case("a withheld row still counts: it concludes and is read (rule 6)", BASE + [QW], {"c1": W_("qw")}, [("concluded", "c1", True)]),
    case("a withhold by a key holding no slash duty concludes nothing: nothing is withheld and nothing waits",
         BASE + [mark("qx", "p4", "p3")], {"c1": FREE}, [("inforce", "qx", False), ("concluded", "qx", False)]),
    case("a withhold of a key that is no member of the room concludes nothing", BASE + [mark("qx", "p1", "p9")], {"c1": FREE},
         [("inforce", "qx", False)]),
    case("a release naming the withhold, by the holder that withheld, lifts it", BASE + [QW, QR], {"c1": FREE},
         [("inforce", "qw", False), ("inforce", "qr", True)]),
    case("a release by another holder lifts nothing", BASE + [QW, dict(mark("qr", "p2", "p3", "release", names=("qw",)), target="qw")],
         {"c1": W_("qw")}, [("inforce", "qw", True), ("inforce", "qr", False)]),
    case("a release names the withhold it lifts: a release of another marker lifts nothing",
         BASE + [QW, mark("qw2", "p2", "p3"), dict(mark("qr", "p2", "p3", "release", names=("qw2",)), target="qw2")],
         {"c1": W_("qw")}, [("inforce", "qw", True), ("inforce", "qw2", False)]),
    case("two withholds of one key by two holders, one released: still withheld by the other",
         BASE + [QW, mark("qw2", "p2", "p3"), QR], {"c1": W_("qw2")}, [("inforce", "qw", False), ("inforce", "qw2", True)]),
    case("two withholds of one key, both released: free",
         BASE + [QW, mark("qw2", "p2", "p3"), QR, dict(mark("qr2", "p2", "p3", "release", names=("qw2",)), target="qw2")],
         {"c1": FREE}, [("inforce", "qw", False), ("inforce", "qw2", False)]),
    case("two withholds of one key by one holder, released one: the other stands",
         BASE + [QW, mark("qw3", "p1", "p3"), QR], {"c1": W_("qw3")}, [("inforce", "qw", False), ("inforce", "qw3", True)]),
    # the marker's own end when its signer loses the seat (E1 to E8)
    case("the marker's signer lays the slash duty down after it: the marker is out of force, the row is free (E2)", BASE + [QW, LAY],
         {"c1": FREE}, [("inforce", "qw", False), ("concluded", "qw", True)]),
    case("the same, and the other slash holder receipts the marker: it stays in force, the row is withheld (E8)",
         BASE + [QW, ACK, LAY], {"c1": W_("qw")}, [("inforce", "qw", True)]),
    case("the lay-down before the marker: the marker concludes nothing, the row is free",
         BASE + [dict(ST.withdraw("ld", "p1", "g", (), scope="slash")), dict(QW, names=("g", "ld"), head=("g",))], {"c1": FREE},
         [("inforce", "qw", False)]),
    # groups
    case("a marker in one of two rooms: the key's row in the other is free",
         BASE + [G2, post("c2", "p3", room="g2"), QW], {"c1": W_("qw"), "c2": FREE}, [("inforce", "qw", True), ("concluded", "c2", True)]),
    case("a marker in the second room withholds the key's row there and not in the first",
         BASE + [G2, post("c2", "p3", room="g2"), mark("q2", "p1", "p3", room="g2")], {"c1": FREE, "c2": W_("q2")},
         [("inforce", "q2", True)]),
    case("markers of one key in both rooms: each room's row is withheld by its own marker",
         BASE + [G2, post("c2", "p3", room="g2"), QW, mark("q2", "p1", "p3", room="g2")], {"c1": W_("qw"), "c2": W_("q2")}),
    case("a marker placed outside any group (the commons) withholds nothing",
         BASE + [dict(QW, cohort_scope="federation")], {"c1": FREE}, [("inforce", "qw", True)]),
    case("a row of the marked key placed outside any group (the commons) is free: a marker reaches its own group alone",
         BASE + [QW, dict(post("cf", "p3", names=()), room=None, cohort_scope="federation")], {"cf": FREE, "c1": W_("qw")}, [("inforce", "qw", True)]),
    # the marked key's own rows
    case("the key's own record is never withheld", BASE + [QW, dict(KE.rec("k3", "p3", 1, None, typ="user"), family="key:record")], {"k3": FREE, "c1": W_("qw")}),
    case("the key's roster rows are never withheld: its own roster's founding record and an addition",
         BASE + [QW, S3o, A3Bo], {"S3": FREE, "a3b": FREE, "c1": W_("qw")}),
    # CC 3.1.9.2: "It still serves the subject's key records, its roster rows ..."; the roster rows include its `membership:*` rows of the room
    case("the subject's resignation from the room is never withheld; its content row is", BASE + [QW, RES3],
         {"rs": FREE, "c1": W_("qw")}, [("inforce", "qw", True), ("concluded", "rs", True)]),
    case("the subject's acceptance of a room seat is never withheld", BASE + [QW, ACC3], {"ac": FREE, "c1": W_("qw")},
         [("inforce", "qw", True), ("concluded", "ac", True)]),
    case("a widening the subject signed is never withheld; its post is", BASE + [Q1, WID1, post("c9", "p1")],
         {"wd": FREE, "c9": W_("q1")}, [("inforce", "q1", True), ("concluded", "wd", True)]),
    case("a removal the subject signed is never withheld; its post is", BASE + [Q1, REM1, post("c9", "p1")],
         {"us": FREE, "c9": W_("q1")}, [("inforce", "q1", True), ("concluded", "us", True)]),
    case("under a marker in the second room, the subject's resignation from that room is free and its post there is withheld",
         BASE + [G2, mark("q2", "p1", "p3", room="g2"), dict(RES3, room="g2", names=("g2",), obj="g2", head=("g2",)), post("c2", "p3", room="g2")],
         {"rs": FREE, "c2": W_("q2")}, [("inforce", "q2", True)]),
    case("every quarantine row is free: the marker plane never withholds itself (p2 withholds p1; p1's own withhold of p3 stands)",
         BASE + [QW, mark("q1", "p2", "p1")], {"qw": FREE, "q1": FREE, "c1": W_("qw")}, [("inforce", "qw", True), ("inforce", "q1", True)]),
    case("a release signed by the marked key is free, so it travels", BASE + [QW, mark("q1", "p2", "p1"), QR], {"qr": FREE, "c1": FREE},
         [("inforce", "qr", True)]),
    case("the marked key's other rows in the room are withheld: a post by p1 under p2's withhold of p1",
         BASE + [mark("q1", "p2", "p1"), post("c9", "p1")], {"c9": W_("q1")}),
    # a key, not a person
    case("a marker on a person covers every device of theirs: both devices' rows are withheld",
         BASE + [S3, A3B, post("c3", "p3b", names=("g", "a3b"), iss="p3"), QW], {"c3": W_("qw"), "c1": W_("qw")}, [("person", "c3", "p3b", "p3")]),
    case("a device whose row names no roster is still the person's: withheld (the issuer is the row's, not a roster's)",
         BASE + [post("c3", "p3b", iss="p3"), QW], {"c3": W_("qw")}),
    case("two devices of the marked person and the person itself: all withheld",
         BASE + [S3, A3B, post("c3", "p3b", names=("g", "a3b"), iss="p3"), post("c3c", "p3c", iss="p3"), QW],
         {"c3": W_("qw"), "c3c": W_("qw"), "c1": W_("qw")}),
    case("a node the person owns signs as itself and is not covered: its row is free",
         BASE + [S3, OWN3, post("c8", "n3", names=("g", "bn")), QW], {"c8": FREE, "c1": W_("qw")}),
    case("a marker on that node withholds the node's rows, not the person's",
         BASE + [S3, OWN3, AN3, post("c8", "n3", names=("g", "bn")), mark("qn", "p1", "n3", heads=("an3",), names=("an3",))], {"c8": W_("qn"), "c1": FREE},
         [("inforce", "qn", True)]),
    case("a duty holder's marker with a ref not held is not kept: nothing is withheld and nothing waits, until the row arrives",
         BASE + [dict(QW, names=QW["names"] + ("zz",))], {"c1": FREE}, [("concluded", "qw", False)]),
    case("the same marker once the row it names is held: it concludes and withholds",
         BASE + [dict(QW, names=QW["names"] + ("zz",)), post("zz", "p4")], {"c1": W_("qw")}, [("inforce", "qw", True)]),
    case("a stranger's marker, whole: nothing is withheld and nothing waits", BASE + [mark("qs", "p4", "p3")], {"c1": FREE}, [("concluded", "qs", False)]),
    case("a stranger's marker with a ref not held in its past: free", BASE + [dict(mark("qs", "p4", "p3"), names=("g", "zz"))], {"c1": FREE}),
    case("a plain member's marker (no duty): free", BASE + [G2, post("c9", "p1", room="g2"), mark("qm", "p3", "p1", room="g2")],
         {"c9": FREE}, [("inforce", "qm", False)]),
    case("a row the marked key only cosigned is another key's row: free", BASE + [QW, dict(post("c5", "p4"), cosigners=("p3",))],
         {"c5": FREE}),
    case("a row the marked key signed and another cosigned is the marked key's: withheld",
         BASE + [QW, dict(post("c6", "p3"), cosigners=("p4",))], {"c6": W_("qw")}),
    # a placement that waits
    case("a placement that waits is the row's own wait, on the head it names", BASE + [QW, dict(post("cw", "p3"), head=("zz",))],
         {"cw": WT("zz"), "c1": W_("qw")}),
    case("the same row with no marker of its key is free: nothing is walked", BASE + [dict(post("cw", "p4"), head=("zz",))],
         {"cw": FREE}),
    case("a row not held waits on itself", BASE + [QW], {"nope": WT("nope")}),
]

# ---- the blob half -------------------------------------------------------------------------------------------------------
ROOM = "g"
ROSTER = {ROOM: ["me", "bob", "p1", "p2", "p3", "p4"]}
WORLD = {"me": "me", "roster": ROSTER}
OFF = CP.link(attributed="bob", size=BL.BIG if hasattr(BL, "BIG") else 20000)
HAVE = BL.cust("c1", holder="me", scope="community", room=ROOM)


def filerow(i, signer, digest="d1", room=ROOM):
    """A file row in both dialects: the seat model's (a row of the room) and blob.py's."""
    seat = post(i, signer, room=room, digest=digest)
    return seat, BL.file_row(i, digest, signer=signer, scope="community", room=room, names=(room,))


F1S, F1B = filerow("f1", "p3")
F2S, F2B = filerow("f2", "p2")
F3S, F3B = filerow("f3", "p3")
FWS, FWB = filerow("fw", "p3")
FWS = dict(FWS, head=("zz",))
HAVE_B = BL.cust("c2", holder="me", scope="federation", room=None)            # the node's receipt for a row at everyone
G2_ROSTER = {"me", "bob", "p3"}
FBS = dict(post("fb", "p2", names=()), room=None, cohort_scope="federation", digest="d1")        # B's row: at everyone (placed in no group)
FBB = BL.file_row("fb", "d1", signer="p2", scope="federation")
FXS, FXB = filerow("fx", "p3")                                                                   # X's row: in the room g, X is the marked key
FNS, FNB = filerow("fn", "p1", room="g2")                                                         # p1's row in g2, a room the peer is not in
F0S, F0B = filerow("f0", "p3", room="g2")                                                         # a row of p3 in the room g2 ...
F0S = dict(F0S, head=("zz",))                                                                    # ... whose placement waits on a head not held
G2R = [G2]
ENTRY = lambda ids: ("recorded", ids)


def bcase(name, rows, files, want, custody=None, entries=None, roster=None):
    """`entries`: None (pre-record) or the ids of the rows the bytes were received under (blob.py's recorded form)."""
    return {"name": name, "rows": rows, "files": files, "want": want, "custody": custody if custody is not None else [HAVE], "entries": entries,
            "roster": roster or ROSTER}


BLOBS = [
    bcase("a blob named only by a withheld row is withheld", [QW, F1S], [F1B], ("withheld", "qw")),
    bcase("a blob named by a withheld row and by a free one is served: the free row serves it under its own family and audience",
          [QW, F1S, F2S], [F1B, F2B], ("go", None)),
    bcase("a blob named by two withheld rows is withheld", [QW, F1S, F3S], [F1B, F3B], ("withheld", "qw")),
    bcase("a blob no marker touches is offered as before", [F1S], [F1B], ("go", None)),
    bcase("a blob named by a withheld row and a row whose placement waits: it waits", [QW, F1S, FWS], [F1B, FWB], ("wait_row", "zz")),
    bcase("a blob named by a free row and a row whose placement waits is served", [QW, F2S, FWS], [F2B, FWB], ("go", None)),
    bcase("a blob named by a withheld row in the peer's room and by a free row in a room the peer is not in: refused as the free row alone is",
          [QW, G2, F1S, FNS], [F1B, FNB], ("not_audience", None), roster=dict(ROSTER, g2=["me", "p1", "p3"])),
    bcase("the free row alone: the same refusal", [QW, G2, FNS], [FNB], ("not_audience", None), roster=dict(ROSTER, g2=["me", "p1", "p3"])),
    bcase("the released withhold frees the blob", [QW, QR, F1S], [F1B], ("go", None)),
    # custody reads every held row that names the blob, withheld or not (rule 6): a quarantine never makes a file travel wider
    bcase("a blob held before the record, named by X's row in a room and B's row at everyone: no marker, X's row serves it", [FXS, FBS],
          [FXB, FBB], ("go", None), custody=[HAVE, HAVE_B]),
    bcase("the same with X withheld: X's row is still read, so custody refuses B (X's audience does not contain B's): the blob does not travel wider",
          [QW, FXS, FBS], [FXB, FBB], ("custody_not_for_audience", None), custody=[HAVE, HAVE_B]),
    bcase("the same under the recorded form, received under X's row only: custody refuses B", [QW, FXS, FBS], [FXB, FBB],
          ("custody_not_for_audience", None), custody=[HAVE, HAVE_B], entries=["fx"]),
    bcase("the same under the recorded form, received under B's row too: B is allowed and serves it", [QW, FXS, FBS], [FXB, FBB],
          ("go", None), custody=[HAVE, HAVE_B], entries=["fx", "fb"]),
    bcase("a row whose placement waits is read by custody and serves nothing: the free row's custody sees its audience", [QW, G2, F2S, F0S],
          [F2B, F0B], ("custody_not_for_audience", None), roster=dict(ROSTER, g2=["me", "bob", "p3"])),
]


def world_of(c):
    return dict(WORLD, roster=c["roster"])


def held_of(c):
    if c["entries"] is None:
        return BL.PRE_RECORD
    by = {f["id"]: f for f in c["files"]}
    return BL.recorded([by[i] for i in c["entries"]])


def blob_answer(c, order=None):
    allr = BASE + list(c["rows"])
    if order is not None:
        allr = order(allr)
    return Q.may_offer(conclude(allr), c["files"], c["custody"], "bob", ["me"], "d1", OFF, True, world_of(c), held_under=held_of(c))


# ---- running -----------------------------------------------------------------------------------------------------------------
def conclude(rows):
    return CK.concluded(CK.kept(stated(rows)), RULE)


def orders(rows):
    tail = rows[1:]
    if len(tail) <= 4:
        return [[rows[0]] + list(p) for p in itertools.permutations(tail)]
    rnd = random.Random(len(tail))
    out = [[rows[0]] + tail[::-1]]
    for _ in range(12):
        p = list(tail)
        rnd.shuffle(p)
        out.append([rows[0]] + p)
    return out


def asked(S, asks):
    return {i: Q.withheld(S, i) for i in asks}


def effect_problems(c, S):
    bad = []
    for e in c["effects"]:
        if e[0] == "inforce":
            got = ST.act_in_force(S, e[1])
        elif e[0] == "concluded":
            got = bool(S.C.get(e[1]))
        else:
            got = ST.person_in([q for q in S.Cs if q["id"] in S.anc[e[1]]], e[2])
        if got != e[-1] and not (e[0] == "person" and got == e[3]):
            bad.append("%s: seat reads %r of %r" % (c["name"], got, e))
    return bad


def problems_of_cases(plain=False):
    bad = []
    for c in CASES:
        S = conclude(c["rows"])
        got = asked(S, c["asks"])
        if got != c["asks"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["asks"]))
        if plain:
            continue
        bad += effect_problems(c, S)
        for o in orders(c["rows"]):
            g2 = asked(conclude(o), c["asks"])
            if g2 != got:
                bad.append("%s: order: %r then %r" % (c["name"], got, g2))
                break
    for c in BLOBS:
        got = blob_answer(c)
        if got != tuple(c["want"]):
            bad.append("blob: %s: model %r, want %r" % (c["name"], got, c["want"]))
        if plain:
            continue
        for o in orders(BASE + c["rows"])[:6]:
            g2 = Q.may_offer(conclude(o), c["files"], c["custody"], "bob", ["me"], "d1", OFF, True, world_of(c), held_under=held_of(c))
            if g2 != got:
                bad.append("blob: %s: order: %r then %r" % (c["name"], got, g2))
                break
    return bad + ([] if plain else sweep_problems() + blob_sweep_problems())


# ---- the sweep ----------------------------------------------------------------------------------------------------------------
POSTS = [post("c1", "p3"), post("c4", "p4"), post("c7", "p2"), post("c2", "p3", room="g2"), post("c8", "p1")]
POOL = [mark("m1", "p1", "p3"), mark("m2", "p2", "p3"), mark("m3", "p1", "p3", room="g2"), mark("m4", "p2", "p1"),
        dict(mark("r1", "p1", "p3", "release", names=("m1",)), target="m1"), dict(mark("r2", "p2", "p3", "release", names=("m2",)), target="m2"),
        dict(mark("r3", "p2", "p3", "release", names=("m1",)), target="m1"), mark("m5", "p2", "p2"), mark("m6", "p1", "p4"),
        dict(mark("r4", "p1", "p3", "release", names=("m3",)), target="m3"), dict(mark("r5", "p2", "p1", "release", names=("m4",)), target="m4")]
SWEEP_BASE = [G, G2] + POSTS
# rows signed by keys that hold no slash duty (p4 holds review; p3 is a plain member): none of them changes any answer
NOISE = [mark("z1", "p4", "p3"), mark("z2", "p4", "p1"), post("z3", "p4"), post("z4", "p3", room="g2"), mark("z5", "p3", "p1", room="g2"),
         dict(mark("z6", "p4", "p3", "release", names=("m1",)), target="m1"), dict(mark("z7", "p3", "p3", names=("zz",)))]


def withholders_all(rows):
    S = conclude(rows)
    return {p["id"]: Q.withholders(S, p["id"]) for p in POSTS}, S


def sweep_problems():
    bad, n = [], 0
    for size in range(0, 5):
        for sub in itertools.combinations(POOL, size):
            rows = SWEEP_BASE + list(sub)
            base, _ = withholders_all(rows)
            n += 1
            if size == 0 and any(v != [] for v in base.values()):
                bad.append("sweep: no marker and a row is not free: %r" % base)
            rev, _ = withholders_all(rows[:2] + rows[2:][::-1])
            if rev != base:
                bad.append("sweep: row order changed an answer: %r" % ([r["id"] for r in sub],))
            for x in NOISE:
                more, _ = withholders_all(rows + [x])
                if any(more[i] != v for i, v in base.items()):
                    bad.append("sweep: a row of %s, which holds no slash duty, changed an answer (%s)" % (x["signer"], x["id"]))
            for x in POOL:
                if x in sub:
                    continue
                more, _ = withholders_all(rows + [x])
                if x["kind"] == "quarantine:withhold":
                    for i, v in base.items():
                        if v and not set(v) <= set(more[i]):
                            bad.append("sweep: adding withhold %s freed %s (%r then %r)" % (x["id"], i, v, more[i]))
                elif x["kind"] == "quarantine:release":
                    named = x["target"]
                    for i, v in base.items():
                        if set(v) - {named} and not (set(v) - {named}) <= set(more[i]):
                            bad.append("sweep: release %s freed more than %s: %s %r then %r" % (x["id"], named, i, v, more[i]))
                        if v and set(more[i]) - set(v):
                            bad.append("sweep: release %s withheld what was free: %s" % (x["id"], i))
    sweep_problems.n = n
    return bad


# the blob sweep: adding a withhold marker never turns an offer that is not Go into Go (a quarantine never makes a file travel wider)
F8S, F8B = filerow("f8", "p1")
BLOB_CFGS = [([F1S, F2S], [F1B, F2B], [HAVE]), ([FXS, FBS], [FXB, FBB], [HAVE, HAVE_B]), ([F2S, F8S], [F2B, F8B], [HAVE])]


def blob_sweep_problems():
    bad, n = [], 0
    withholds = [x for x in POOL if x["kind"] == "quarantine:withhold"]
    for size in range(0, 3):
        for sub in itertools.combinations(POOL, size):
            for srows, files, custody in BLOB_CFGS:
                forms = [None, [f["id"] for f in files]]
                Sb = conclude(SWEEP_BASE + list(sub) + srows)
                for entries in forms:
                    hu = BL.PRE_RECORD if entries is None else BL.recorded([f for f in files if f["id"] in entries])
                    before = Q.may_offer(Sb, files, custody, "bob", ["me"], "d1", OFF, True, dict(WORLD, roster=dict(ROSTER, g2=["me", "bob", "p3"])), held_under=hu)
                    for x in withholds:
                        if x in sub:
                            continue
                        Sa = conclude(SWEEP_BASE + list(sub) + [x] + srows)
                        after = Q.may_offer(Sa, files, custody, "bob", ["me"], "d1", OFF, True, dict(WORLD, roster=dict(ROSTER, g2=["me", "bob", "p3"])), held_under=hu)
                        n += 1
                        if before != ("go", None) and after == ("go", None):
                            bad.append("blob sweep: adding withhold %s turned %r into Go (%r)" % (x["id"], before, [r["id"] for r in sub]))
    blob_sweep_problems.n = n
    return bad


PLANTS = [
    ("free_membership_unread", "the subject's resignation from the room is never withheld"),
    ("withhold_unread", "a withhold by a slash holder takes effect: the marked key's row is withheld, another's is free"),
    ("marker_stands_unread", "the marker's signer lays the slash duty down after it: the marker is out of force, the row is free (E2)"),
    ("release_lifts_all", "two withholds of one key by one holder, released one: the other stands"),
    ("group_unread", "a marker in one of two rooms: the key's row in the other is free"),
    ("key_only", "a marker on a person covers every device of theirs: both devices' rows are withheld"),
    ("free_record_unread", "the key's own record is never withheld"),
    ("free_roster_unread", "the key's roster rows are never withheld: its own roster's founding record and an addition"),
    ("free_markers_unread", "every quarantine row is free: the marker plane never withholds itself (p2 withholds p1; p1's own withhold of p3 stands)"),
    ("placement_wait_free", "a placement that waits is the row's own wait, on the head it names"),
    ("nowhere_withheld", "a row of the marked key placed outside any group (the commons) is free: a marker reaches its own group alone"),
    ("blob_any", "blob: a blob named by a withheld row and by a free one is served: the free row serves it under its own family and audience"),
    ("blob_free_wait", "blob: a blob named by a free row and a row whose placement waits is served"),
    ("withheld_leave_files", "blob: the same with X withheld: X's row is still read, so custody refuses B (X's audience does not contain B's): the blob does not travel wider"),
    ("wait_serves", "blob: a row whose placement waits is read by custody and serves nothing: the free row's custody sees its audience"),
    ("blob_wait_unread", "blob: a blob named by a withheld row and a row whose placement waits: it waits"),
]


def misses(plant=None):
    Q.MUT.clear()
    if plant:
        Q.MUT.add(plant)
    try:
        return problems_of_cases(plain=True)
    finally:
        Q.MUT.clear()


def flat(w):
    return list(w)


def fixture(with_refs):
    cases = []
    for c in CASES:
        refs = {}
        wrows = stated(with_refs(stated(c["rows"]), refs))
        ids = [r["id"] for r in wrows]
        rnd = random.Random(len(ids) * 5 + 3)
        ords = [list(ids), list(ids)[::-1], list(ids[2:]) + list(ids[:2])]
        for _ in range(2):
            x = list(ids)
            rnd.shuffle(x)
            ords.append(x)
        cases.append({"name": c["name"], "rows": wrows, "refs": refs, "orders": ords,
                      "asks": {k: flat(v) for k, v in c["asks"].items()}})
    blobs = []
    for c in BLOBS:
        refs = {}
        wrows = stated(with_refs(stated(BASE + list(c["rows"])), refs))
        ids = [r["id"] for r in wrows]
        rnd = random.Random(len(ids) * 5 + 3)
        ords = [list(ids), list(ids)[::-1]]
        x = list(ids)
        rnd.shuffle(x)
        ords.append(x)
        blobs.append({"name": c["name"], "rows": wrows, "refs": refs, "orders": ords, "files": c["files"], "custody": c["custody"], "peer": "bob",
                      "holding": ["me"], "digest": "d1", "link": OFF, "bytes_held": True, "w": world_of(c), "entries": c["entries"],
                      "want": [c["want"][0], c["want"][1]]})
    return {"source": "models/causal_kernel/check_quarantine.py", "cases": cases, "blobs": blobs}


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
    print("RESULT: %s: %d cases (each in other row orders, %d with their seat reads asserted), %d blob cases, %d row sweep worlds, %d blob sweep worlds, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), sum(1 for c in CASES if c["effects"]), len(BLOBS),
             getattr(sweep_problems, "n", 0), getattr(blob_sweep_problems, "n", 0), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
