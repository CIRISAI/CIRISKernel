#!/usr/bin/env python3
"""MLS_DOOR.md against mls_door.py: the door of a leaf (`vouch_door`), the Commit message facts (`commit_door`), a device's next step (`device_duty`) and a
committer's duty (`committer_duty`), over real rows (the room of check_mls_ended.py), each in both arrival orders, and every planted break of mls_door.py.

    python3 -I check_mls_door.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import check_mls as MC  # noqa: E402
import check_mls_ended as EC  # noqa: E402
import mls as M  # noqa: E402
import mls_door as D  # noqa: E402
import seat as ST  # noqa: E402

REV = [False]


def conclude(rows):
    ids = {}
    for q in EC.BASE + EC.KPS + list(rows): ids[q["id"]] = q
    rs = list(ids.values())
    return CK.concluded(CK.kept(rs[::-1] if REV[0] else rs), lambda r, P, past: True)


def v(i, d, m, room, vf, vu, names=("a3",), suite=M.S0):
    """A vouch of the room's rows that states its suite."""
    return dict(M.vouch(i, d, m, room, vf, vu, names), suite=suite)


# a person p1 with three devices whose vouches (for the room f) are in force from 0 until 99; a and b, the other two members
VS = [v("v1", "d1", "p1", "f", 0, 99), v("v2", "d2", "p1", "f", 0, 99), v("v3", "d3", "p1", "f", 0, 99)]
WV = M.withdraws("wv", "d3", "v3", ("a3",))
NC = CK.row("nc", "commit", "a", ("addp", "a3"), room="f", head=("addp",), prev=None, further=(), cites=(), leaves=EC.ALL, asserted_at=5, digest=0)
PRES, ABS, END, ROOM, LEAF, MEM, RET = D.PRESENTATION, D.ABSENT, D.ENDED, D.OTHER_ROOM, D.OTHER_LEAF, D.NOT_BY_MEMBER, D.RETIRED
REF = lambda t: ("refused", t)
# (name, rows, vouch, keywords of vouch_door, want)
DOOR = [
    ("a vouch in force is read", VS, "v1", {}, ("read", "v1")),
    ("a presentation that is not well formed is refused first", VS, "v1", dict(pres=False), REF(PRES)),
    ("the presentation is named before the five: a vouch that has ended too", VS, "v1", dict(pres=False, t=99), REF(PRES)),
    ("a vouch that states a suite that is none of the text's has a presentation that is not valid", VS + [v("vs", "d1", "p1", "f", 0, 99, suite=5)], "vs", {}, REF(PRES)),
    ("a vouch that is not held is absent", VS, "zz", {}, REF(ABS)),
    ("a row that is no vouch is absent", VS + [WV], "wv", {}, REF(ABS)),
    ("a vouch presented before its valid_from is absent", VS + [v("vl", "d1", "p1", "f", 6, 99)], "vl", {}, REF(ABS)),
    ("a vouch stating no end is absent", VS + [v("vn", "d1", "p1", "f", 0, None)], "vn", {}, REF(ABS)),
    ("a vouch whose term is over has ended", VS, "v1", dict(t=99), REF(END)),
    ("the term is half open: in force at the last instant before the end, ended at it", VS, "v1", dict(t=98), ("read", "v1")),
    ("a vouch its device withdrew has ended", VS + [M.withdraws("w1", "d1", "v1", ("a3",))], "v1", {}, REF(END)),
    ("a key revoked ends its vouch", VS + [MC.RV3], "v3", {}, REF(END)),
    ("a device taken off its person's list has ended", VS + [MC.EV3], "v3", {}, REF(END)),
    # door 4 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): what ends a vouch is its term, its withdrawal in
    # the Commit's past and the removal or revocation of a device's key; the end of a seat in the room is not among them, so the key of a person who holds no seat is not the member's
    ("a vouch of a member who was removed, its term running on, is a key that is not the member's", VS + [MC.REMOVE], "v1", {}, REF(MEM)),
    ("a member who holds no seat and a term that is over: ended is named first", VS + [MC.REMOVE], "v1", dict(t=99), REF(END)),
    ("a member who holds no seat and a withdrawal of the vouch: ended is named first", VS + [MC.REMOVE, M.withdraws("w1", "d1", "v1", ("a3",))], "v1", {}, REF(END)),
    ("a member who holds no seat and a vouch that has not begun: absent is named first", VS + [MC.REMOVE, v("vl", "d1", "p1", "f", 6, 99)], "vl", {}, REF(ABS)),
    ("a later vouch of the device replaces it", VS + [v("v1b", "d1", "p1", "f", 0, 99, ("v1",))], "v1", {}, REF(END)),
    ("a vouch for another room", VS + [v("vg", "d1", "p1", "g", 0, 99)], "vg", {}, REF(ROOM)),
    ("a vouch for another leaf key", VS, "v1", dict(leaf=False), REF(LEAF)),
    ("a vouch under a key that is not the member's", VS + [v("vx", "d9", "p1", "f", 0, 99)], "vx", {}, REF(MEM)),
    ("a node key never vouches", VS + [EC.MC.INF, EC.MC.ADDIN, v("vn", "nn", "p1", "f", 0, 99)], "vn", {}, REF(MEM)),
    ("ended is named before the other room", VS + [v("vg", "d1", "p1", "g", 0, 5)], "vg", dict(t=9), REF(END)),
    ("ended is named before the wrong leaf", VS, "v1", dict(t=99, leaf=False), REF(END)),
    ("ended is named before the wrong member", VS + [v("vx", "d9", "p1", "f", 0, 5)], "vx", dict(t=9), REF(END)),
    ("the other room is named before the other leaf", VS + [v("vg", "d1", "p1", "g", 0, 99)], "vg", dict(leaf=False), REF(ROOM)),
    ("the other leaf is named before the wrong member", VS + [v("vx", "d9", "p1", "f", 0, 99)], "vx", dict(leaf=False), REF(LEAF)),
    ("absent is named before ended: the vouch of another term that has not begun and the member gone", VS + [MC.REMOVE, v("vl", "d1", "p1", "f", 6, 99)], "vl", {}, REF(ABS)),
    ("a vouch of 0x004D that ends after the stop is refused", VS, "v1", dict(stop=50), REF(RET)),
    ("one that ends at the stop or before it stands", VS + [v("vs", "d1", "p1", "f", 0, 50)], "vs", dict(stop=50), ("read", "vs")),
    ("a vouch whose term is over the bound is refused as a presentation that is not valid", VS + [v("vt", "d1", "p1", "f", 0, 2592001)], "vt", {}, REF(PRES)),
    ("a term over the bound is named before the five", VS + [v("vt", "d1", "p1", "g", 0, 2592001)], "vt", dict(leaf=False, t=2592002), REF(PRES)),
    ("a term of exactly the bound stands", VS + [v("vt", "d1", "p1", "f", 0, 2592000)], "vt", {}, ("read", "vt")),
    ("a term over the bound that starts late is over it too", VS + [v("vt", "d1", "p1", "f", 5, 2592006)], "vt", {}, REF(PRES)),
    ("a vouch of 0xF04D is not retired by the stop", VS + [v("vs", "d1", "p1", "f", 0, 99, suite=M.S1)], "vs", dict(stop=50), ("read", "vs")),
    ("the stop is named after the five", VS, "v1", dict(stop=50, t=99), REF(END)),
    ("no stop is stated: nothing retires", VS, "v1", dict(stop=None), ("read", "v1")),
    ("at a Commit: a withdrawal in its causal past ends the vouch", VS + [M.withdraws("w1", "d1", "v1", ("a3",)), dict(NC, id="nw", names=("addp", "a3", "w1"))], "v1", dict(commit="nw"), REF(END)),
    ("at a Commit: a withdrawal that is not in its past does not", VS + [M.withdraws("w1", "d1", "v1", ("a3",)), NC], "v1", dict(commit="nc"), ("read", "v1")),
    ("at a Commit that is not held", VS, "v1", dict(commit="zz"), ("wait", "zz")),
]
CF = D.commit_door
COMMIT = [
    # facts: (external, group id is the row's, suite is the row's, adds cited, tree is the row's, refusal of the leaf's door or None)
    ("a Commit message with every fact in order is ok", (False, True, True, True, True, None), ("ok",)),
    ("the tree fact, where a host states none, is true: the four facts read as before", (False, True, True, True), ("ok",)),
    ("an external Commit is refused at the sender's place", (True, True, True, True, True, None), ("refused", D.EXTERNAL)),
    ("a group id that is not the id the row derives", (False, False, True, True, True, None), ("refused", D.GROUP)),
    ("a suite that is not the row's", (False, True, False, True, True, None), ("refused", D.SUITE)),
    ("a tree that is not the row's", (False, True, True, True, False, None), ("refused", D.TREE)),
    ("an Add whose KeyPackage is not one the Commit cites", (False, True, True, False, True, None), ("refused", D.ADD)),
    ("a leaf the door of a leaf refuses", (False, True, True, True, True, D.ABSENT), ("refused", D.ABSENT)),
    ("the group before the suite, the tree, the sender and the Add", (True, False, False, False, False, None), ("refused", D.GROUP)),
    ("the suite before the tree, the sender and the Add", (True, True, False, False, False, None), ("refused", D.SUITE)),
    ("the tree before the sender and the Add", (True, True, True, False, False, None), ("refused", D.TREE)),
    ("the sender before the leaf's door and the Add", (True, True, True, False, True, D.PRESENTATION), ("refused", D.EXTERNAL)),
    ("the leaf's door before the Add", (False, True, True, False, True, D.ENDED), ("refused", D.ENDED)),
    ("an external Commit whose group id is the row's is not first: the suite is read before it", (True, True, False, True, True, None), ("refused", D.SUITE)),
]

ME = ("b",)
P0N, ADDS, WA, G = EC.P0N, EC.ADDS, EC.WA, EC.C("g", "a", "p1c", leaves=("a",))
KB = CK.row("kb2", "key_package", "b", ("p1c",))
WB = M.withdraws("wb", "b", "vb")
W0 = CK.row("p1w", "commit", "a", EC.N + ("addp",), room="f", head=("addp",), prev="p0w", further=("zz",), cites=("kb",), leaves=EC.ALL, asserted_at=5, digest=0)
P0W = EC.C("p0w", "d3", leaves=None)
W2 = CK.row("p1x", "commit", "a", EC.N + ("addp",), room="f", head=("addp",), prev="p0x", further=("zz",), cites=("kb",), leaves=EC.ALL, asserted_at=5, digest=0)
# door 2 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): the line. A chain of Commits that stand, the device applied g1
G0, G1 = EC.C("g0", "a", None, leaves=EC.ALL), EC.C("g1", "a", "g0", leaves=EC.ALL)
G2 = EC.C("g2", "a", "g1", leaves=EC.ALL)
GX = EC.C("gx", "a", "g0", further=("g1",), leaves=EC.ALL)          # names the applied g1 under further_prev and g0 (not applied, g1 not in its chain) under prev
GY = EC.C("gy", "a", "g1", further=("g0",), leaves=EC.ALL)          # extends what the device applied
GZ = EC.C("gz", "a", "g2", further=("g1",), leaves=EC.ALL)          # its prev has the applied g1 in its chain
GW = EC.C("gw", "a", "g0", further=("g2",), leaves=EC.ALL)          # its further has the applied g1 in its chain
GV = EC.C("gv", "a", "g1", further=("g2",), leaves=EC.ALL)          # its prev is the applied g1 itself, and its further has g1 in its chain
GU = EC.C("gu", "a", "g0", further=("g1",), leaves=EC.ALL + ("zz",))     # does not stand (its tree holds a leaf that is not one at its head)
# (name, rows, applied, (seated, host asks, cannot follow), want)
DUTY = [
    ("a start whose rows are held is applied", [P0N, ADDS, WA], (), (True, False, False), [("go", "p1c")]),
    ("a start applied with no row of the device that acknowledges it holds the sends", [P0N, ADDS, WA], ("p1c",), (True, False, False), [("hold", "p1c")]),
    ("a KeyPackage that names the start is that row", [P0N, ADDS, WA, KB], ("p1c",), (True, False, False), []),
    ("a start that names a row that is not held waits for the least such", [P0W, W0, EC.WEL("ww", "a", "p1w")], (), (True, False, False), [("wait", "p1w", "zz")]),
    ("a start that names two rows that are not held waits for the least of them", [W2, EC.WEL("wx", "a", "p1x")], (), (True, False, False), [("wait", "p1x", "p0x")]),
    ("its host asks", [P0N, ADDS, WA, KB], ("p1c",), (True, True, False), [("ask", "host")]),
    ("it cannot follow its group's line", [P0N, ADDS, WA, KB], ("p1c",), (True, False, True), [("ask", "line")]),
    ("a Commit it applied took its leaf out", [P0N, ADDS, WA, KB, G], ("p1c", "g"), (True, False, False), [("ask", "removed")]),
    ("a device that holds no seat asks for nothing", [P0N, ADDS, WA, KB, G], ("p1c", "g"), (False, True, True), []),
    ("a withdrawal of its own that nobody answered: no further one", [P0N, ADDS, WA, KB, G, WB], ("p1c", "g"), (True, True, False), [("asked", "wb")]),
    ("a reader with no Welcome has nothing to do", [P0N], (), (True, False, False), []),
    ("rows show a device cannot follow: a standing Commit names the Commit it applied under further_prev and a Commit it did not under prev",
     [G0, G1, GX], ("g1",), (True, False, False), [("ask", "line")]),
    ("the same where the further Commit only has the applied one in its chain", [G0, G1, G2, GW], ("g1",), (True, False, False), [("ask", "line")]),
    ("a prev the device applied: it follows", [G0, G1, GY], ("g1",), (True, False, False), []),
    ("a prev that is the applied Commit itself, with a further that has it in its chain: it follows", [G0, G1, G2, GV], ("g1",), (True, False, False), []),
    ("a prev that has the applied Commit in its chain: it follows", [G0, G1, G2, GZ], ("g1",), (True, False, False), []),
    ("a device that applied none of it is not shown to be off its line", [G0, G1, GX], (), (True, False, False), []),
    ("a Commit that does not stand shows nothing", [G0, G1, GU], ("g1",), (True, False, False), []),
    ("the rows show it and the host states it too: one ask", [G0, G1, GX], ("g1",), (True, False, True), [("ask", "line")]),
    ("the host states it where the rows do not (lost state, a message it cannot open)", [G0, G1], ("g1",), (True, False, True), [("ask", "line")]),
    ("a device that holds no seat asks for nothing, rows or not", [G0, G1, GX], ("g1",), (False, False, False), []),
]

# door 1: a Welcome over a held group
BC = EC.C("bc", "b", None, leaves=EC.ALL)
ADDSA = EC.C("p1c", "a", "p0", cites=("kb",), also=("wb",), leaves=("a", "d1", "d2", "d3"))
# (name, rows, welcome, applied, want)
WELCOME = [
    ("a Welcome whose Commit is a start gives up the group held: a joiner's", [P0N, ADDS, WA], "wa", (), ("applies", "p1c")),
    ("a start that names a row not held waits for it, and the Welcome is not refused", [P0W, W0, EC.WEL("ww", "a", "p1w")], "ww", (), ("wait", "p1w", "zz")),
    ("a start the device applied is applied", [P0N, ADDS, WA], "wa", ("p1c",), ("applied", "p1c")),
    ("a member a Welcome names without its asking reads the group as it did", [P0N, ADDS, WA, BC], "wa", (), ("keeps",)),
    ("an ask its Commit's past holds that no one answered makes a member's Welcome a start", [P0N, ADDSA, WA, BC, WB], "wa", (), ("applies", "p1c")),
    ("a row that is no Welcome is no start", [P0N, ADDS, WA], "p1c", (), ("keeps",)),
    ("a Welcome that is not held is no start", [P0N, ADDS, WA], "zz", (), ("keeps",)),
]

TREE = ("a", "b", "d1", "d2", "d3")
# the vouch a KeyPackage's leaf key stands under is the host's fact `vouch` of the row (door 5)
K3 = CK.row("k3", "key_package", "d3", ("a3",), suite=M.S0, vouch="v3n")
K4 = CK.row("k4", "key_package", "d3", ("a3",), suite=M.S0, vouch="v3n")
K5 = CK.row("k5", "key_package", "d3", ("a3",), suite=M.S0)
K6 = CK.row("k6", "key_package", "d3", ("a3",), suite=M.S0, vouch="v3l")
K7 = CK.row("k7", "key_package", "d3", ("a3",), suite=M.S0, vouch="v3")
K8 = CK.row("k8", "key_package", "d3", ("a3",), suite=M.S0, vouch="v1")
K9 = CK.row("k9", "key_package", "d3", ("a3",), suite=M.S0, vouch="v3g")
C8 = EC.C("c8", "a", None, cites=("k4",), leaves=TREE)
V3N = M.vouch("v3n", "d3", "p1", "f", 0, 99, ("a3",))
V3L = M.vouch("v3l", "d3", "p1", "f", 0, 4, ("a3",))        # lapsed at t=5
V3G = M.vouch("v3g", "d3", "p1", "g", 0, 99, ("a3",))       # for another room
C9 = EC.C("c9", "a", None, also=("wv", "v3n"), cites=("k3",), leaves=TREE)
V1B = M.vouch("v1b", "d1", "p1", "f", 0, 4, ("v1",))
V1L = M.vouch("v1", "d1", "p1", "f", 0, 4, ("a3",))
NAMES = ("addp", "a3")
# (name, rows, keywords of committer_duty, want)
COMM = [
    ("a tree of leaves with vouches in force: nothing to do", [], {}, dict(own="commit", removes=[], adds={}, cites=[])),
    ("a member removed in the rows it names: its devices are removed", [EC.X], dict(heads=("x",), names=("x",)), dict(own="commit", removes=["d1", "d2", "d3"], adds={}, cites=[])),
    ("a vouch whose withdrawal is held, the device holding its seat: the Commit names the withdrawal and removes the old leaf", [WV], {},
     dict(own="commit", removes=["d3"], adds={"d3": []}, cites=["wv"])),
    ("and adds it again from a KeyPackage of it that is served", [WV, K3, V3N], {}, dict(own="commit", removes=["d3"], adds={"d3": ["k3"]}, cites=["wv"])),
    ("a KeyPackage that no Commit has spent is fresh, one that is spent is not (both under a vouch in force)", [WV, K3, K4, V3N, C8], dict(commits=("c8",)),
     dict(own="commit", removes=["d3"], adds={"d3": ["k3"]}, cites=["wv"])),
    # door 5 (derived by the Constitution's session, 2027-01-02, CIRISConstitution#338; the steward may overturn it, #328): fresh also means its leaf key stands under a vouch in
    # force that is not the one withdrawn; with no fresh KeyPackage the leaf is removed only, and there is no wait
    ("a KeyPackage whose leaf key stands under no stated vouch is not fresh: the leaf is removed only", [WV, K5, V3N], {}, dict(own="commit", removes=["d3"], adds={"d3": []}, cites=["wv"])),
    ("a KeyPackage under a vouch whose term is over is not fresh", [WV, K6, V3L], {}, dict(own="commit", removes=["d3"], adds={"d3": []}, cites=["wv"])),
    ("a KeyPackage under the vouch that was withdrawn is not fresh", [WV, K7], {}, dict(own="commit", removes=["d3"], adds={"d3": []}, cites=["wv"])),
    ("a KeyPackage under a vouch of another device is not fresh", [WV, K8], {}, dict(own="commit", removes=["d3"], adds={"d3": []}, cites=["wv"])),
    ("a KeyPackage under a vouch for another room is not fresh", [WV, K9, V3G], {}, dict(own="commit", removes=["d3"], adds={"d3": []}, cites=["wv"])),
    ("a KeyPackage under a vouch that is not held is not fresh", [WV, K3], {}, dict(own="commit", removes=["d3"], adds={"d3": []}, cites=["wv"])),
    ("of two KeyPackages only the one under a vouch in force is named", [WV, K3, K6, V3N, V3L], {}, dict(own="commit", removes=["d3"], adds={"d3": ["k3"]}, cites=["wv"])),
    ("a withdrawal that a standing Commit answered is not named again", [WV, K3, V3N, C9], dict(commits=("c9",)), dict(own="commit", removes=[], adds={}, cites=[])),
    ("a device that holds no seat is not added, and its withdrawal is not named", [WV, EC.X], dict(heads=("x",), names=("x",)), dict(own="commit", removes=["d1", "d2", "d3"], adds={}, cites=[])),
    ("a withdrawal by a key that did not sign the vouch ends nothing and is not named", [M.withdraws("wz", "z", "v3", ("a3",))], {},
     dict(own="commit", removes=[], adds={}, cites=[])),
    ("a vouch replaced by a lapsed one: the end is in no past the Commit names, its leaf stays", [V1B], {}, dict(own="commit", removes=[], adds={}, cites=[])),
    ("its own vouch has lapsed: it signs the Update that replaces its leaf", [V1L], dict(me="d1"), dict(own="update", removes=["d1"], adds={}, cites=[])),
    ("its own vouch was withdrawn: it makes no Commit", [M.withdraws("wv1", "d1", "v1", ("a3",))], dict(me="d1", names=("addp", "a3", "wv1")),
     dict(own="none", removes=["d1"], adds={"d1": []}, cites=["wv1"])),
    ("its own vouch in force: it may make a Commit", [], dict(me="d1"), dict(own="commit", removes=[], adds={}, cites=[])),
    ("a row it names that is not held waits", [], dict(names=("zz",)), ("wait", "zz")),
]


def run_door(rows, vouch, kw):
    S = conclude(rows)
    return D.vouch_door(S, kw.get("room", "f"), vouch, kw.get("leaf", True), kw.get("pres", True), kw.get("t", 5), kw.get("commit"), kw.get("stop"))


def run_duty(rows, applied, flags):
    return D.device_duty(conclude(rows), "f", ME, applied, *flags)


def run_welcome(rows, welcome, applied):
    return D.welcome_over_group(conclude(rows), "f", ME, welcome, applied)


def run_comm(rows, kw):
    kw = dict(kw)
    return D.committer_duty(conclude(rows), "f", kw.get("me", "a"), kw.get("heads", ("addp",)), kw.get("names", NAMES), kw.get("t", 5), TREE,
                            kw.get("commits", ()), M.S0)


def answers():
    """Every case's answer now: a list of (name, got), for the plants to compare."""
    out = []
    for nm, rows, vouch, kw, _ in DOOR: out.append((nm, run_door(rows, vouch, kw)))
    for nm, facts, _ in COMMIT: out.append((nm, CF(*facts)))
    for nm, rows, applied, flags, _ in DUTY: out.append((nm, run_duty(rows, applied, flags)))
    for nm, rows, kw, _ in COMM: out.append((nm, run_comm(rows, kw)))
    for nm, rows, welcome, applied, _ in WELCOME: out.append((nm, run_welcome(rows, welcome, applied)))
    return out


def over_cases():
    bad = []
    for rev in (False, True):
        REV[0] = rev
        want = ([c[4] for c in DOOR] + [c[2] for c in COMMIT] + [c[4] for c in DUTY] + [c[3] for c in COMM] + [c[4] for c in WELCOME])
        for (nm, got), w in zip(answers(), want):
            if got != w: bad.append((nm, "reversed" if rev else "in order", got, w))
    REV[0] = False
    return bad


def fixture(with_refs):
    """`mls_door.json`: every case above, for the crate (tests/mls_door.rs). A duty is a list of words; a want of the door is ["read", id], ["refused", token] or ["wait", id]."""
    def rows_of(rows):
        ids = {}
        for q in EC.BASE + EC.KPS + list(rows): ids[q["id"]] = q
        refs = {}
        return with_refs(list(ids.values()), refs), refs
    out = {"door": [], "commit": [], "duty": [], "committer": [], "welcome": []}
    for nm, rows, vouch, kw, want in DOOR:
        r, refs = rows_of(rows)
        out["door"].append({"name": nm, "rows": r, "refs": refs, "room": kw.get("room", "f"), "vouch": vouch, "leaf": kw.get("leaf", True), "pres": kw.get("pres", True),
                            "t": kw.get("t", 5), "commit": kw.get("commit"), "stop": kw.get("stop"), "want": list(want)})
    for nm, facts, want in COMMIT:
        out["commit"].append({"name": nm, "facts": list(facts), "want": list(want)})
    for nm, rows, applied, flags, want in DUTY:
        r, refs = rows_of(rows)
        out["duty"].append({"name": nm, "rows": r, "refs": refs, "room": "f", "me": list(ME), "applied": list(applied), "seated": flags[0], "host_asks": flags[1],
                            "cannot_follow": flags[2], "want": [[str(x) for x in d] for d in want]})
    for nm, rows, welcome, applied, want in WELCOME:
        r, refs = rows_of(rows)
        out["welcome"].append({"name": nm, "rows": r, "refs": refs, "room": "f", "me": list(ME), "welcome": welcome, "applied": list(applied), "want": [str(x) for x in want]})
    for nm, rows, kw, want in COMM:
        r, refs = rows_of(rows)
        out["committer"].append({"name": nm, "rows": r, "refs": refs, "room": "f", "me": kw.get("me", "a"), "heads": list(kw.get("heads", ("addp",))),
                                 "names": list(kw.get("names", NAMES)), "t": kw.get("t", 5), "tree": list(TREE), "commits": list(kw.get("commits", ())), "suite": M.S0,
                                 "leaves": None if isinstance(want, tuple) else M.leaves_before(
                                     conclude(rows), "f", kw.get("heads", ("addp",)), tuple(kw.get("names", NAMES)) + tuple(want["cites"]), kw.get("t", 5)),
                                 "want": list(want) if isinstance(want, tuple) else {"own": want["own"], "removes": want["removes"],
                                                                                     "adds": want["adds"], "cites": want["cites"]}})
    return out


def main():
    bad = over_cases()
    for b in bad: print("FAIL", b)
    if bad: sys.exit(1)
    base = answers()
    missed = []
    for m in PLANTS:
        D.MUT.add(m)
        try:
            same = answers() == base
        finally:
            D.MUT.discard(m)
        if same: missed.append(m)
    for m in missed: print("NOT CAUGHT", m)
    if missed: sys.exit(1)
    print("ok: %d cases (%d of the door of a leaf, %d of a Commit message, %d of a device, %d of a committer, %d of a Welcome over a held group), both arrival orders, %d of %d planted breaks caught"
          % (len(base), len(DOOR), len(COMMIT), len(DUTY), len(COMM), len(WELCOME), len(PLANTS), len(PLANTS)))


PLANTS = ("presentation_unread", "suite_row_unread", "absent_unread", "ended_unread", "room_unread", "leaf_unread", "member_unread", "order_reversed",
          "retired_unread", "retired_first", "external_unread", "group_unread", "suite_unread", "add_unread", "commit_order", "tree_unread", "leaf_door_unread", "external_first", "leaf_last",
          "term_bound_unread", "term_bound_open", "term_bound_closed", "term_bound_absent", "wait_unread", "wait_any",
          "go_applied", "hold_unread", "hold_any_row", "removed_unread", "ask_unseated", "ask_twice", "own_any", "own_none", "removes_unread",
          "removes_all_held", "adds_unread", "adds_any_package", "adds_unseated", "cites_unread", "cites_answered", "withdrawal_unchecked",
          "asked_leaf_kept", "fresh_vouch_unread", "fresh_vouch_not_in_force", "fresh_vouch_other_device", "seat_end_is_ended",
          "welcome_always", "welcome_never", "welcome_named_applies", "line_rows_unread", "line_prev_applied_ok", "line_further_own_only", "line_prev_chain_unread",
          "line_any_commit")

if __name__ == "__main__":
    main()
