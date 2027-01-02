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
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import key_end as KE  # noqa: E402
import key_grant as KG  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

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
    if "unheld_head_skipped" in KG.MUT:                                       # planted: a name not held is dropped, not waited on
        have = {r["id"] for r in rows}
        rows = [dict(r, names=tuple(n for n in r["names"] if n in have), head=tuple(h for h in r.get("head", ()) if h in have))
                for r in rows]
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


def DM(minter, signer, names=(), sub="b", rk="b", id="g"):
    """A grant of the mint of person k1's device `minter`, signed by `signer`."""
    return G(id=id, axis="epoch", minter=minter, signer=signer, sub=sub, rk=rk, names=("a4",) + tuple(names))


DSEAT = ST.offer("addd", "a", "k2", "member", "f", "group", ("f",), head=("f",), cosigners=("k2", "a", "b"))   # a seat that names device k2
FP = ST.found("fp", "a", ["a", "b"], cosigners=("b",), membership="private")                                  # a private room
DEV_PRIV = [FP, S0, A2, A4]
DSEAT_P = ST.offer("addp", "a", "k2", "member", "fp", "group", ("fp",), head=("fp",), cosigners=("k2", "a", "b"))


FR = ST.found("fr", "a", ["a", "k2", "c"], cosigners=("k2", "c"))                                 # a room that names k2, and not its person k1


def MINT(minter, sub, rk, names=()):
    """An epoch grant of room fr, minted and signed by `minter`, to voice `sub`'s key `rk`."""
    return G(axis="epoch", minter=minter, signer=minter, sub=sub, rk=rk, room="fr", head=("fr",), names=("a4",) + tuple(names))


F0 = ST.found("f0", "a", ["a", "k1", "c"], cosigners=("k1", "c"))                                 # the control: the record names k1, the person


def _scene():
    """Persist's scene (CIRISKernel#234): a room founded by A, a person's device D1 (k2) or the person P (k1), and C; P's list is P, D1, E (k3);
    P and E may take D1 off it. Every minter (A, P, E, D1) mints an epoch to every live key of every voice (A, C, P's keys), the grant naming the
    founding as its head and the newest row of P's list. All conclude, except D1's own mint after it was taken off the list."""
    out = []
    for names_d1 in (False, True):
        for off in (False, True):
            room = FR if names_d1 else F0
            rows = DEV + [room] + ([RM(names=(room["id"],))] if off else [])
            tip = ("rm",) if off else ("a4",)
            for mname, m in (("A", "a"), ("P", "k1"), ("E", "k3"), ("D1", "k2")):
                good = not (off and m == "k2")
                for vname, sub, rk in (("A", "a", "a"), ("C", "c", "c"), ("P for P", "k1", "k1"), ("P for E", "k1", "k3")) + (
                        () if off else (("P for D1", "k1", "k2"),)):
                    g = G(axis="epoch", minter=m, signer=m, sub=sub, rk=rk, room=room["id"], head=(room["id"],), names=("a4",) + tip)
                    out.append(case("scene: the seat names %s, D1 %s: %s mints to %s" % ("D1" if names_d1 else "P", "off the list" if off else "on the list", mname, vname),
                                    rows + [g], "g", SEALER if good else NOTHING(NSL)))
    return out


SCENE_CASES = _scene()


def GD(sub="k1", rk="k2", names=(), epoch=False, room="f", seat="addd"):
    """A grant to person k1 naming the device k2's key, in a room whose seat is the device's (room f, seat addd; or the private room fp,
    seat addp)."""
    kw = dict(axis="epoch", minter="a") if epoch else {}
    return G(sub=sub, rk=rk, room=room, head=(seat,), names=("a4",) + tuple(names), **kw)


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
    # a device mints under its own key, its person seated in the room under another (CC 3.3.2: "an active member occurrence")
    case("epoch: a device of a seated person is the minter and signs", DEV + [DM("k2", "k2")], "g", SEALER),
    case("epoch: a device is the minter and the person's first key signs in its name", DEV + [DM("k2", "k1")], "g", NOTHING(NSL)),
    case("epoch: a device is the minter and another device of the person signs in its name, concurrent with that one's removal",
         DEV + [DM("k3", "k2"), RM()], "g", NOTHING(NSL)),
    case("epoch: a device that is off the list, in the grant's past, is the minter", DEV + [RM(), DM("k2", "k2", names=("rm",))], "g", NOTHING(NSL)),
    case("epoch: a device whose removal is concurrent is the minter: the grant stands", DEV + [DM("k2", "k2"), RM()], "g", SEALER),
    case("epoch: a device is the minter, its person not seated at the head named", DEV + [dict(DM("k2", "k2"), head=("f",))], "g", NOTHING(NSL)),
    case("epoch: a forward of a device's own mint", DEV + [DM("k2", "k2", id="g1", sub="b", rk="b"),
                                                       G(id="f1", axis="epoch", minter="k2", signer="b", sub="b", rk="b", cites=("g1",))], "f1",
         ("concludes", "forward", "g1")),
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
    # a seat that names a further key of the person's list is the person's seat (CC 4.5.4); the host names the person as the voice
    case("a seat names the person's device: a grant to the person, naming the device's key, concludes", DEV + [DSEAT, GD()], "g", SEALER),
    case("a seat names the person's device: a grant to the device as the voice concludes nothing", DEV + [DSEAT, GD(sub="k2")], "g",
         NOTHING(NV)),
    case("a seat names the person's device: an epoch grant to the person's device concludes", DEV + [DSEAT, GD(epoch=True)], "g", SEALER),
    case("a seat names the person's device: a grant to the person's other key concludes", DEV + [DSEAT, GD(rk="k1")], "g", SEALER),
    case("a seat names the person's device: a grant to another voice concludes nothing", DEV + [DSEAT, GD(sub="z", rk="z")], "g",
         NOTHING(NS)),
    case("a seat names the person's device: the device's removal is in the grant's past: the seat stays the person's (it was theirs when given), "
         "and the device's key is no longer theirs to wrap to",
         DEV + [DSEAT, RM(names=("addd",)), GD(names=("rm",))], "g", NOTHING(NV)),
    case("a seat names the person's device: the device's removal is in the seat's own past, the seat is the device's own and seats no voice",
         DEV + [RM(), dict(DSEAT, names=("rm",) + tuple(DSEAT["names"])), GD(names=("rm",))], "g", NOTHING(NS)),
    case("a seat names the person's device: the device's removal is concurrent, the seat stands",
         DEV + [DSEAT, RM(names=("addd",)), GD()], "g", SEALER),
    case("a seat names the person's device: the device's removal comes after the grant, the seat stands",
         DEV + [DSEAT, GD(), RM(names=("addd", "g"))], "g", SEALER),
    case("a seat names the person's device in a private room: a grant to the person, naming the device's key, concludes",
         DEV_PRIV + [DSEAT_P, GD(room="fp", seat="addp")], "g", SEALER),
    case("a seat names the person's device in a private room: a grant to the device as the voice concludes nothing",
         DEV_PRIV + [DSEAT_P, GD(sub="k2", room="fp", seat="addp")], "g", NOTHING(NV)),
    case("a seat names the person's first key in a private room: a grant naming the device's key concludes",
         DEV_PRIV + [ST.offer("addq", "a", "k1", "member", "fp", "group", ("fp",), head=("fp",), cosigners=("k1", "a", "b")),
                     GD(room="fp", seat="addq")],
         "g", SEALER),
    # a room whose record names the device k2 and not its person k1 (CC 4.5.4: the seat is the person's); who mints there
    case("a room seats the person's device: a seated key of another person mints to the person's other key", DEV + [FR, MINT("a", "k1", "k3")], "g", SEALER),
    case("a room seats the person's device: the person's first key mints, for itself", DEV + [FR, MINT("k1", "a", "a")], "g", SEALER),
    case("a room seats the person's device: the person's other device mints, for itself", DEV + [FR, MINT("k3", "c", "c")], "g", SEALER),
    case("a room seats the person's device: the device mints while it is on the list", DEV + [FR, MINT("k2", "a", "a")], "g", SEALER),
    case("a room seats the person's device: the device, taken off the list before the grant, mints nothing",
         DEV + [FR, RM(names=("fr",)), MINT("k2", "a", "a", names=("rm",))], "g", NOTHING(NSL)),
    case("a room seats the person's device: the device's removal is concurrent with its grant: it stands",
         DEV + [FR, RM(names=("fr",)), MINT("k2", "a", "a")], "g", SEALER),
    case("a room seats the person's device: the device's removal comes after its grant: it stands",
         DEV + [FR, MINT("k2", "a", "a"), RM(names=("fr", "g"))], "g", SEALER),
    case("a room seats the person's device: the person's first key mints to the person's other key after the device's removal",
         DEV + [FR, RM(names=("fr",)), MINT("k1", "k1", "k3", names=("rm",))], "g", SEALER),
    *SCENE_CASES,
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


# ---- a grant that names several roster heads (GRANT_HEADS.md) ----------------------------------------------------------
# The rule under test: a key grant whose signer held several tips names one in refs.head and the others in refs.further_heads (the
# model's rows carry them all in `head`); its signer and its recipient are read as members of the fold of the tips it names
# (CC 2.7.8); a grant naming one head is read at that head. Each expected answer below was written from the text FIRST, and the
# sentence it rests on is in `why`. The model is then run; a difference is reported, never adjusted.
HF = ST.found("f", "a", ["a", "d", "e"], cosigners=("d", "e"))                        # room f: members a, d, e (majority: two)


def adm(i, who, heads=("f",), signer="a", cos=("d",), names=()):
    """`signer` admits `who` at `heads` (the count: signer and `cos`, and `who` accepts)."""
    return ST.offer(i, signer, who, "member", "f", "group", tuple(heads) + tuple(names), head=tuple(heads),
                    cosigners=(who,) + tuple(cos))


def rem(i, who, heads=("f",), signer="a", cos=("d",), names=()):
    """`signer` removes `who` at `heads` (the count: signer and `cos`)."""
    return ST.unseat(i, signer, who, "member", "f", "group", tuple(heads) + tuple(names), head=tuple(heads), cosigners=tuple(cos))


def amend(i, proto, heads=("f",), signer="a", cos=("d",)):
    """A change of the room's protocol, counted at `heads`."""
    return ST.offer(i, signer, (), "record", "f", "group", tuple(heads), head=tuple(heads), cosigners=tuple(cos),
                    consensus_protocol=proto)


def hg(heads, signer="b", sub="c", id="g", rk=None, minter=None, names=(), cites=(), owner=None):
    """An epoch grant from `signer` (the minter, unless `minter`) to voice `sub`, naming `heads`."""
    return KG.grant(id, signer, "epoch", sub, rk or sub, owner=owner or minter or signer, room="f", minter=minter or signer,
                    head=tuple(heads), names=tuple(names), cites=cites)


def note(i, signer="x", names=()):
    return CK.row(i, "note", signer, tuple(names))


HB, HC_, HH = adm("addb", "b"), adm("addc", "c"), adm("addh", "h")                       # three concurrent admissions
NS_, NSL_ = NOTHING(NS), NOTHING(NSL)
HC = []                                                                                # the cases: (name, rows, gid, want, why)


def hc(name, rows, want, why, gid="g"):
    HC.append((name, rows, gid, want, why))


# 0. the case itself
hc("0 two tips: naming both concludes", [HF, HB, HC_, hg(("addb", "addc"))], SEALER,
   "CC 3.3.2 'the signing key ... seated at the roster heads the row names'; CC 2.7.8 'a member a tip adds is in where that addition meets its count ... starting from the members common to the tips': b and c are both in the fold")
hc("0 two tips: the other order of the names", [HF, HB, HC_, hg(("addc", "addb"))], SEALER,
   "refs.further_heads is a set (CC 2.6.1.9, 2.6.1.2): its order is no part of the reading")
hc("0 two tips: naming the recipient's tip alone", [HF, HB, HC_, hg(("addc",))], NSL_,
   "one head is read at that head: b is no member at addc, so the minter is not seated (leg 4)")
hc("0 two tips: naming the signer's tip alone", [HF, HB, HC_, hg(("addb",))], NS_,
   "one head is read at that head: c is no member at addb, so the voice is not seated (leg 2, which is read before leg 4)")
# 1. a member one tip admits and another removes is out
hc("1 removed on one tip, carried on the other: a grant to them", [HF, HB, rem("rx", "e"), hg(("addb", "rx"), sub="e")], NS_,
   "CC 2.7.8 'a member one tip admits and another removes is out' and 'a member is out where a version of some tip's line removed them and no later addition of them has that removal in its past'")
hc("1 removed on one tip, carried on the other: a grant from them", [HF, HB, rem("rx", "e"), hg(("addb", "rx"), signer="e", sub="b")], NSL_,
   "the same: e is out of the fold, so e is no minter seated")
hc("1 removed on one tip, carried on the other: the others are unmoved", [HF, HB, rem("rx", "e"), hg(("addb", "rx"), signer="b", sub="a")],
   SEALER, "CC 2.7.8 'and the rest folds': b (added by addb) and a (common) are in")
hc("1 the tip that carries them, alone", [HF, HB, rem("rx", "e"), hg(("addb",), sub="e")], SEALER,
   "one head is read at that head: e is a member at addb (control: the fold, not the tip, puts e out)")
hc("1 admitted on one tip and again admitted and removed on the other",
   [HF, adm("px1", "x"), adm("px2", "x"), rem("rx", "x", heads=("px2",)), hg(("px1", "rx"), sub="x", signer="a")],
   NS_, "CC 2.7.8 'a member is out where a version of some tip's line removed them and no later addition of them has that removal in its past': the admission on the first tip is not later than the removal on the second")
hc("1 admitted on one tip, and removed on the other: the first tip alone",
   [HF, adm("px1", "x"), adm("px2", "x"), rem("rx", "x", heads=("px2",)), hg(("px1",), sub="x", signer="a")], SEALER,
   "one head is read at that head: x is a member at px1 (control)")
hc("1 removed on one tip and added again after the removal on its own line",
   [HF, HB, rem("rx", "e"), adm("re", "e", heads=("rx",), cos=("d",)), hg(("addb", "re"), sub="e")], SEALER,
   "CC 2.7.8 'unless a later addition of them has that removal in its past': e is in")
# 2. tips that differ in protocol: the roster is the members common to the tips
AM = amend("am", "quorum:2/3")
hc("2 tips of two protocols: a grant to the member one tip adds", [HF, HB, AM, hg(("addb", "am"), sub="a", signer="b")], NSL_,
   "CC 2.7.8 'Tips that differ in protocol or policy wait: the roster is then the members common to them': b is not common, so b is no minter seated")
hc("2 tips of two protocols: a grant to the added member", [HF, HB, AM, hg(("addb", "am"), signer="d", sub="b")], NS_,
   "the same: b is not in the roster, the voice is not seated")
hc("2 tips of two protocols: members common to both", [HF, HB, AM, hg(("addb", "am"), signer="a", sub="d")], SEALER,
   "the roster is the members common to the tips: a and d are common, so a grant between them concludes")
hc("2 tips that differ in the entrenched flag alone", [HF, HB, ST.offer("amx", "a", (), "record", "f", "group", ("f",), head=("f",), cosigners=("d",),
                                                                      consensus_protocol="majority", consensus_protocol_entrenched=True),
                                                      hg(("addb", "amx"), signer="b", sub="a")], NSL_,
   "CC 2.7.8 'the roster version's consensus_protocol, consensus_protocol_entrenched, policy and, for a room, membership, compared by equality': b is not common (check_regime.py reads each member)")
hc("2 tips that state the same protocol fold", [HF, HB, amend("am2", "majority"), hg(("addb", "am2"), signer="b", sub="a")], SEALER,
   "CC 2.7.8 'compared by equality': the protocol stated is the protocol in force, so the tips do not differ and fold")
# 3. a signer that leaves a tip out
RB = rem("rb", "b", heads=("addb",), cos=("d",))                                        # removes the signer, on the signer's own line
hc("3 left out: the removal of the signer, in the grant's past: the grant stands at the heads it names",
   [HF, HB, HC_, RB, hg(("addb", "addc"), names=("rb",))], SEALER,
   "CC 2.4.1.1 'An act that names an older head than its signer holds is not refused for it, and it counts at the head it names'")
hc("3 left out: the removal of the signer, in the grant's past: no eviction is concurrent, so it is in force",
   [HF, HB, HC_, RB, hg(("addb", "addc"), names=("rb",)), note("at", names=("g", "rb"))], ("force", ["rb"], True),
   "rule 4 reads an eviction CONCURRENT with the grant; one in its past is not")
hc("3 left out: the removal of the signer, concurrent with the grant", [HF, HB, HC_, RB, hg(("addb", "addc"))], SEALER,
   "the seat is read in the row's own causal past and the removal is not in it (CC 3.3.2)")
hc("3 left out: the removal of the signer, concurrent: out of force at a row that has both",
   [HF, HB, HC_, RB, hg(("addb", "addc")), note("at", names=("g", "rb"))], ("force", ["rb"], False),
   "rule 4 (key_grant.py in_force_at): out of force from the head of an eviction of the signer that is concurrent with it")
hc("3 left out: the removal of the signer, concurrent: in force at a row that has only the grant",
   [HF, HB, HC_, RB, hg(("addb", "addc")), note("at", names=("g",))], ("force", ["rb"], True), "the same rule: only a row that holds the eviction reads it")
hc("3 the removal of the signer named too: the fold puts the signer out", [HF, HB, HC_, RB, hg(("rb", "addc"))], NSL_,
   "CC 2.7.8: b is removed on one line and added on no other line: b is out of the fold")
hc("3 the removal of the signer named with the tip it follows: the older name is read under the newer",
   [HF, HB, HC_, RB, hg(("addb", "addc", "rb"))], NSL_, "CC 2.7.8 'newest counted versions among the heads it names': addb is behind rb")
RC = rem("rc", "c", heads=("addc",), cos=("d",))
hc("3 left out: the removal of the recipient: the grant stands", [HF, HB, HC_, RC, hg(("addb", "addc"), names=("rc",))], SEALER,
   "counts at the heads it names (CC 2.4.1.1)")
hc("3 left out: the removal of the recipient: in force (the recipient's eviction ends nothing)",
   [HF, HB, HC_, RC, hg(("addb", "addc")), note("at", names=("g", "rc"))], ("force", [], True),
   "rule 4 reads an eviction of the signer only: no row evicts the signing key, so the caller passes none")
hc("3 the removal of the recipient named too", [HF, HB, HC_, RC, hg(("addb", "rc"))], NS_,
   "CC 2.7.8: c is out of the fold, the voice is not seated")
RA = rem("ra", "a", heads=("f",), signer="d", cos=("e",))                               # removes a, who admitted b and c
hc("3 left out: the removal of the one who admitted them: the grant stands", [HF, HB, HC_, RA, hg(("addb", "addc"), names=("ra",))], SEALER,
   "counts at the heads it names: b and c are in at addb and addc")
hc("3 the removal of the one who admitted them, named too: their admissions no longer meet the count",
   [HF, HB, HC_, RA, hg(("addb", "addc", "ra"))], NS_,
   "(leg 2 is read before leg 4, so the token is the recipient's) CC 2.7.8 'meets its count on the voices of members the fold seats': a is out, the count of addb (a and d of three) is one voice of two")
hc("3 left out: the removal of the admitter: in force (no eviction of the signer)",
   [HF, HB, HC_, RA, hg(("addb", "addc")), note("at", names=("g", "ra"))], ("force", [], True),
   "rule 4 reads an eviction of the signer only: no row evicts the signing key, so the caller passes none")
hc("3 left out: a change of protocol: the grant stands at the tips it names", [HF, HB, HC_, AM, hg(("addb", "addc"), names=("am",))], SEALER,
   "counts at the heads it names; the tips it names do not differ")
hc("3 the change of protocol named too: the tips wait at their common members", [HF, HB, HC_, AM, hg(("addb", "addc", "am"))], NS_,
   "(leg 2 before leg 4: the token is the recipient's) CC 2.7.8 'Tips that differ in protocol or policy wait: the roster is then the members common to them'")
hc("3 one head, the removal left out (as today)", [HF, HB, RB, hg(("addb",), sub="a", names=("rb",))], SEALER,
   "CC 2.4.1.1: a grant naming one head is read at that head, a newer removal left out")
# 4. a named tip that is not held
hc("4 a named tip not held: the grant waits on it", [HF, HB, hg(("addb", "addc"))], ("waits", ("row", "g")),
   "CC 2.7.3 a row that names a row not held waits; it neither concludes nor falls. The row asked for again is the grant itself, as for one head not held today (case 'the roster's head is not held')")
hc("4 a named tip not held: waits, not held with the other tips present", [HF, HB, hg(("addb", "zz", "addc")), HC_], ("waits", ("row", "g")), "the same")
hc("4 a named tip that waits itself", [HF, HB, adm("addc", "c", heads=("zz",)), hg(("addb", "addc"))], ("waits", ("row", "g")),
   "the tip is held but concludes nothing yet: the grant waits (the row to ask for again is the grant itself)")
# 5. three tips, order, repeats, ancestors, a name that is no roster row
hc("5 three tips: all named", [HF, HB, HC_, HH, hg(("addb", "addc", "addh"), sub="h")], SEALER, "CC 2.7.8: the fold of every tip's changes")
hc("5 three tips: the other order", [HF, HB, HC_, HH, hg(("addh", "addb", "addc"), sub="h")], SEALER, "refs.further_heads is a set: no order")
hc("5 three tips: one rotated", [HF, HB, HC_, HH, hg(("addc", "addh", "addb"), sub="h")], SEALER, "the same")
hc("5 three tips: the recipient's tip left out", [HF, HB, HC_, HH, hg(("addb", "addc"), sub="h")], NS_, "h is no member at the fold of addb and addc")
hc("5 three tips: the signer and the recipient's tips", [HF, HB, HC_, HH, hg(("addb", "addh"), sub="h")], SEALER,
   "b and h are the members of the fold of addb and addh")
hc("5 a tip named twice: read as named once", [HF, HB, HC_, hg(("addb", "addc", "addb"))], SEALER,
   "a set holds no repeat (CC 2.6.1.2): on the wire this row is refused (set_order); in the model a repeat adds no tip")
hc("5 a named tip that is an ancestor of another named tip", [HF, HB, HC_, adm("addb2", "h", heads=("addb",)),
                                                              hg(("addb", "addb2", "addc"), sub="c")], SEALER,
   "CC 2.7.8 'the newest counted versions among the heads it names': addb is behind addb2 and adds nothing")
hc("5 a named ancestor and the tip's recipient", [HF, HB, HC_, adm("addb2", "h", heads=("addb",)),
                                                  hg(("addb", "addb2", "addc"), sub="h")], SEALER, "h is admitted at addb2, in the fold")
hc("5 a named id that is no roster row: read as the heads that are", [HF, HB, HC_, note("n1"), hg(("addb", "n1"), sub="a")], SEALER,
   "NOT STATED in the text: derived from 'the fold of every tip's changes': a row that changes no roster adds no change")
hc("5 a named id that is no roster row: it adds no member", [HF, HB, HC_, note("n1"), hg(("addb", "n1"))], NS_,
   "the same: c is admitted at addc, which the grant does not name")
hc("5 a named id that is no roster row, with a real tip beside", [HF, HB, HC_, note("n1"), hg(("addb", "addc", "n1"))], SEALER,
   "the same: the two real tips fold")
# 6. a forwarded grant (leg 5)
PK = [ST.offer("S", "k1", ("k1",), "self", "@", "self"),
      ST.offer("a2", "k1", "k2", "self", "S", "group", ("S",), head=("S",), policy="self_roster_add", counted="self", cosigners=("k2",)),
      ST.offer("a4", "k1", "k3", "self", "S", "group", ("a2",), head=("a2",), policy="self_roster_add", counted="self",
               cosigners=("k3", "k2"))]                                                 # person k1 with the keys k2 and k3
HK = adm("addk", "k1", names=("a4",))                                                   # k1 is admitted on the one tip, b on the other


def entitling(heads, id="g1"):
    """b's grant to the voice k1 of the key k2: both tips are needed to seat the minter b and the voice k1."""
    return hg(heads, signer="b", sub="k1", rk="k2", id=id, names=("a4",))


def forward(heads, id="f1", cites=("g1",)):
    return hg(heads, signer="k2", sub="k1", rk="k3", id=id, minter="b", names=("a4",) + tuple(cites), cites=cites)


PF = [HF, HB, HK] + PK
hc("6 the entitling grant names both tips, the forward one", PF + [entitling(("addb", "addk")), forward(("addk",))],
   ("concludes", "forward", "g1"), "CC 3.3.2 'It concludes where the entitling grant concludes in the forward's own causal past and recipient_key is a key of the author's own voice seated at the head named': g1 concludes at its heads; k1 is seated at addk",
   gid="f1")
hc("6 the entitling grant names both tips, the forward both", PF + [entitling(("addb", "addk")), forward(("addb", "addk"))],
   ("concludes", "forward", "g1"), "the same", gid="f1")
hc("6 the entitling grant names one tip, the forward both: the grant is not read by the forward's heads",
   PF + [entitling(("addk",)), forward(("addb", "addk"))], NSL_,
   "the entitling grant concludes at ITS OWN head (it names only addk, where b is no member): the forward has no grant to stand on",
   gid="f1")
hc("6 the entitling grant names both tips, the forward one tip that does not seat the voice",
   PF + [entitling(("addb", "addk")), forward(("addb",))], NS_,
   "leg 2 of the forward: the voice k1 is no member at addb", gid="f1")
hc("6 the entitling grant itself, naming one tip", PF + [entitling(("addk",))], NSL_, "one head is read at that head", gid="g1")
# 7. the minter is not the signer
DV = hg(("addk", "addc"), signer="k2", sub="c", minter="k1", names=("a4",))
hc("7 a device of the minter's person signs, two tips", [HF, HK, HC_] + PK + [DV], SEALER,
   "CC 3.3.2 'the signing key is a key of the minter's voice seated at the roster heads the row names': k1 is in at addk, c at addc")
hc("7 a device of the minter's person signs, the recipient's tip alone", [HF, HK, HC_] + PK + [hg(("addc",), signer="k2", sub="c", minter="k1", names=("a4",))],
   NSL_, "one head: the minter k1 is no member at addc")
hc("7 a device of the minter's person signs, the minter's tip alone", [HF, HK, HC_] + PK + [hg(("addk",), signer="k2", sub="c", minter="k1", names=("a4",))],
   NS_, "one head: the voice c is no member at addk")
hc("7 a key that is not the minter's person's signs, two tips", [HF, HK, HC_] + PK + [hg(("addk", "addc"), signer="z", sub="c", minter="k1", names=("a4",))],
   NSL_, "the signer is no key of the minter's voice (leg 4)")
RMK = ST.unseat("rmk", "k1", "k2", "self", "S", "group", ("a4",), head=("a4",), policy="self_roster_evict", counted="self", cosigners=("k3",))
hc("7 the signing device removed from its person's list before the grant, two tips",
   [HF, HK, HC_] + PK + [RMK, hg(("addk", "addc"), signer="k2", sub="c", minter="k1", names=("rmk",))], NSL_,
   "the person is read in the row's own causal past (CC 3.3.2): k2 is no key of k1 there")
hc("7 the signing device removed concurrently with the grant: it stands", [HF, HK, HC_] + PK + [RMK, DV], SEALER,
   "the seat is read in the row's own causal past, so a removal that is not in it leaves the grant standing (CC 3.3.2)")


# The cases where the text and the model answer differently. Each is pinned at the model's answer (so a change of the model shows),
# and the text's answer stands beside it. Reported, not adjusted.
TEXT_DIFFERS = []                                  # (none now: the entrenched case was one, until check_regime.py and seat.regime_fields)


def differs_problems():
    bad = []
    for name, rows, gid, model_want, text_want, why in TEXT_DIFFERS:
        for o in heads_orders(rows, 3):
            got = KG.concludes(conclude(o), gid)
            if got != model_want:
                bad.append("heads (text differs) %s: model now %r, pinned %r" % (name, got, model_want))
    return bad


def heads_orders(rows, n):
    """The rows in n arrival orders: as written, reversed, and seeded shuffles."""
    out = [list(rows), list(rows)[::-1]]
    rnd = random.Random(len(rows) * 7919 + 13)
    for _ in range(max(0, n - 2)):
        x = list(rows)
        rnd.shuffle(x)
        out.append(x)
    return out


def union_problems():
    """A signer that leaves a tip out gains no seat that none of the tips it names seats (case 3): over the rows of every several-heads
    case and every set of one to three roster acts as the heads a row names, the roster at those heads is within the union of the
    rosters at each of them alone."""
    import itertools as it
    bad, seen, n = [], set(), 0
    for name, rows, gid, want, why in HC:
        base = [r for r in rows if "kg" not in r and r["id"] != "at"]
        key = tuple(sorted(r["id"] for r in base))
        if key in seen:
            continue
        seen.add(key)
        acts = [r["id"] for r in base if r["kind"] in ("offer", "unseat") and r.get("obj") == "f" and (r.get("conf") == "group" or r["id"] == "f")]
        for k in (1, 2, 3):
            for sub in it.combinations(acts, k):
                S = conclude(base + [CK.row("pp", "note", "a", sub, head=sub)])
                if not S.C.get("pp"):
                    continue
                n += 1
                un = set()
                for h in sub:
                    un |= ST.members_at_row(conclude(base + [CK.row("p1", "note", "a", (h,), head=(h,))]), "p1", "f")
                if not set(ST.members_at_row(S, "pp", "f")) <= un:
                    bad.append("heads %s: the roster at %s is not within the union of the rosters at each alone" % (key, sub))
    union_problems.n = n
    return bad


def head_problems(n=6):
    bad, runs = [], 0
    for name, rows, gid, want, why in HC:
        got = set()
        for o in heads_orders(rows, n):
            S = conclude(o)
            a = KG.in_force_at(S, "g", "at", want[1]) if want[0] == "force" else KG.concludes(S, gid)
            got.add(repr(a))
            runs += 1
        if len(got) != 1:
            bad.append("heads %s: arrival orders differ: %s" % (name, sorted(got)))
        elif got != {repr(want[2] if want[0] == "force" else want)}:
            bad.append("heads %s: model %s, text %r" % (name, sorted(got)[0], want))
    head_problems.runs = runs
    return bad


PLANTS = [
    ("seat_unread", "the voice is not on the room's roster"),
    ("minter_seat_ended_unread", "a room seats the person's device: the device, taken off the list before the grant, mints nothing"),
    ("seat_key_unread", "a seat names the person's device: a grant to the person, naming the device's key, concludes"),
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
    ("minter_roster_key_only", "epoch: a device of a seated person is the minter and signs"),
    ("minter_sibling_signs", "epoch: a device is the minter and the person's first key signs in its name"),
    ("forward_any_leg", "a forward whose recipient key is not the voice's concludes nothing: only leg 4 is forwarded"),
    ("mint_any", "a forward of another mint concludes nothing"),
    ("voice_any", "a forward to another voice concludes nothing"),
    ("concurrent_unread", "an eviction in the grant's past: the grant stands"),
    ("past_ends", "an eviction in the grant's past: the grant stands"),
    # a grant that names several heads (GRANT_HEADS.md)
    ("first_head_only", "0 two tips: naming both concludes"),
    ("seat.meet_tips", "0 two tips: naming both concludes"),
    ("members_union", "1 removed on one tip, carried on the other: a grant to them"),
    ("seat.regime_folds", "2 tips of two protocols: a grant to the member one tip adds"),
    ("seat.regime_entrenched_unread", "2 tips that differ in the entrenched flag alone"),
    ("all_tips_in_past", "3 left out: the removal of the signer, in the grant's past: the grant stands at the heads it names"),
    ("unheld_head_skipped", "4 a named tip not held: the grant waits on it"),
    ("dup_refused", "5 a tip named twice: read as named once"),
    ("ancestor_refused", "5 a named tip that is an ancestor of another named tip"),
    ("first_head_only", "6 the entitling grant names both tips, the forward both"),
    ("first_head_only", "7 a device of the minter's person signs, two tips"),
]


def problems_of_cases(heads=True):
    bad = []
    for c in CASES:
        got = KG.concludes(conclude(c["rows"]), c["gid"], placed=c["opts"].get("placed"), complete=c["opts"].get("complete", True))
        if got != c["want"]:
            bad.append("%s: model %r, want %r" % (c["name"], got, c["want"]))
        got2 = KG.concludes(conclude(c["rows"][::-1]), c["gid"], placed=c["opts"].get("placed"),
                            complete=c["opts"].get("complete", True))
        if got2 != got:
            bad.append("%s: order: %r then %r" % (c["name"], got, got2))
    return bad + lane_b_problems() + keep_problems() + lane_a_problems() + (head_problems() + union_problems() + differs_problems() if heads else [])


def misses(plant=None):
    """The problems with one planted break on. `seat.X` is a break of seat.py (ST.MUT); a break of the several-heads reading is
    read over those cases alone (the other cases do not name several heads)."""
    KG.MUT.clear()
    seat_mut = plant[5:] if plant and plant.startswith("seat.") else None
    if seat_mut:
        ST.MUT.add(seat_mut)
    elif plant:
        KG.MUT.add(plant)
    try:
        return head_problems(3) if plant and (seat_mut or plant in KG.HEAD_PLANTS) else problems_of_cases(heads=False)
    finally:
        KG.MUT.clear()
        if seat_mut:
            ST.MUT.discard(seat_mut)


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


def heads_fixture(with_refs):
    """The several-heads cases for the crate (tests/key_grant_heads.rs): each case's rows (a grant is `g` or the case's `gid`), its answer in
    the model's words, or ("force", removals, bool) for the seat lane's read at the row `at`. The crate replays each in several arrival orders."""
    cases, force = [], []
    for name, rows, gid, want, why in HC:
        refs = {}
        enc = with_refs(marked(rows), refs)
        if want[0] == "force":
            force.append({"name": name, "rows": enc, "refs": refs, "gid": "g", "at": "at", "removals": want[1], "want": want[2]})
        else:
            cases.append({"name": name, "rows": enc, "refs": refs, "gid": gid, "placed": {}, "complete": True, "reader": None,
                          "want": flat(want)})
    return {"source": "models/causal_kernel/check_key_grant.py (several heads)", "cases": cases, "in_force": force}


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
    head_problems()
    print("RESULT: %s: %d cases, %d lane B worlds, %d keep cases, %d lane A cases, %d several-heads cases (%d arrival orders, %d head sets in the union check), "
          "%d where the text and the model differ (pinned), %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), getattr(lane_b_problems, "n", 0), len(KEEP),
             len(LANE_A), len(HC), head_problems.runs, union_problems.n, len(TEXT_DIFFERS), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
