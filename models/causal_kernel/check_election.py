#!/usr/bin/env python3
"""
check_election.py: the moderator election's count, its id, the lock and the seat, as the Constitution states them at
c44b7c16 (CC 4.5.13 "The moderator election", "One result on every node", "The floor in a small room", "Ranked choice is one
count"; CC 4.5.4 rule 2 and "Named-moderator binding"; Part 3 `ballot:moderator`, `ballot:moderator_acceptance`,
`ballot:moderator_decline`). models/causal_kernel/ELECTION.md states each rule with the sentence it rests on and holds the
case table with every answer derived by hand before this file ran; the case ids below are that table's (A01 ... L02).
The windows, the grace and which acceptance stands are check_election_close.py.

Nothing signed opens an election. Its id is the tuple ("election", room, tips), the latest seating rows that count read in
the causal past of the row that names it, or () for a room never seated. A ballot, a decline and an acceptance name it; the
acceptance binds the set it counted (every ballot, withdrawal, decline and resignation of the election in its causal
past), names the roster in `head`, and counts only where the node holds the landing that closes the ballot window.

Every case is a hand-written answer, read in every arrival order of its rows above the first (all orders where there are
six or fewer, forty fixed shuffles otherwise). A case that seats someone is also read with each row of its acceptance's
past left out in turn: a missing row waits and never seats. Each planted break (seat.MUT) must change a case's answer.

The legacy helpers at the head (ballot, elect, G5, LM, H5, EC, opened, ...) are the worlds the other checks were written
with, before the election as it is now: `opened` (election_worlds.py) reads each as the rows the election needs.

    python3 -I check_election.py      exit 1 on any difference
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_fixtures as FX
from election_fixtures import (ST, CK, R, T, F, OBJ, RULE, eid, E0, GEN, room, LM, G5, WIN, window, MOD, NOMOD,  # noqa: F401
                               planted, flags, answers, orders, waits)
NH5, NIDS5 = FX.H5, FX.IDS5

import election_worlds as EW  # noqa: E402
import key_end as KE  # noqa: E402

opened = EW.opened

# ---- the legacy helpers other checks import (worlds written before the election as the Constitution now states it) ----


def _legacy_ballot(i, k, ranking, names=("lm",), of="g"):
    return R(i, "ballot", k, tuple(names), ranking=tuple(ranking), of=of)


def _legacy_decline(i, k, names=("lm",), of="g"):
    return R(i, "decline", k, tuple(names), of=of)


def _legacy_elect(i, k, rows, of="g", cites=(), signer=None, vac=None, head=()):
    """The seating of k (its acceptance, signed by k) over the rows named, of the election named by row `of`, naming the end
    of the seat in `vac`; `cites` rows it names beside its set."""
    vac = ("lm",) if vac is None and of == "g" else tuple(vac or ())
    kw = {"head": tuple(head)} if head else {}
    return ST.offer(i, signer or k, k, "moderate", OBJ, "group", tuple(rows) + vac + tuple(cites) + tuple(head),
                    policy="moderator_election", of=of, **kw)


def _legacy_admit(i, k, signers, heads):
    return ST.offer(i, signers[0], k, "member", OBJ, "group", tuple(heads), head=tuple(heads), policy="community_invite",
                    cosigners=tuple(signers[1:]) + ((k,) if k not in signers else ()))


def leave(i, k, target, names):
    return ST.withdraw(i, k, target, tuple(names))


ballot, decline, elect, admit = _legacy_ballot, _legacy_decline, _legacy_elect, _legacy_admit
G1, G2, G3, G4 = (room(n) for n in (1, 2, 3, 4))
H5 = [ballot("ba", "A", "B"), ballot("bb", "B", "B"), ballot("bc", "C", "C"), ballot("bd", "D", "C"), ballot("be", "E", "C")]
IDS5 = tuple(b["id"] for b in H5)
EC = elect("ec", "C", IDS5)

# ---- the cases ------------------------------------------------------------------------------------------------------
# (id, name, rows, asks, rule[, flags])
CASES = []


def case(cid, name, rows, asks, rule, **fl):
    CASES.append((cid, name, rows, asks, rule, fl))


def wb(i, k, ranking, **kw):
    return FX.ballot(i, k, ranking, **kw)


def acc(i, k, rows, **kw):
    return FX.accept(i, k, rows, **kw)


def ids(rows):
    return tuple(r["id"] for r in rows)


# A. the count and the floor
case("A01", "a room of one elects itself by its own ballot", [room(1), LM, wb("bA", "A", "A"), acc("ec", "A", ("bA",))] + WIN,
     MOD("A"), "R12 (E1)")
case("A02", "a room of one with no ballot seats nobody", [room(1), LM, acc("ec", "A", ())] + WIN, NOMOD("A"), "R12, R19")
case("A03", "a room of two, one ballot: below the floor of two",
     [room(2), LM, wb("bB", "B", "B"), acc("ec", "B", ("bB",))] + WIN, NOMOD("B"), "R12 (E5)")
case("A04", "a room of two, two ballots for B",
     [room(2), LM, wb("bA", "A", "B"), wb("bB", "B", "B"), acc("ec", "B", ("bA", "bB"))] + WIN, MOD("B"), "R12, R11")
case("A05", "a room of two, each ranks itself: a tie seats nobody",
     [room(2), LM, wb("bA", "A", "A"), wb("bB", "B", "B"), acc("ea", "A", ("bA", "bB")), acc("eb", "B", ("bA", "bB"))] + WIN,
     NOMOD("A", "B"), "R11")
case("A06", "a room of three, two ballots for B",
     [room(3), LM, wb("bB", "B", "B"), wb("bC", "C", "B"), acc("ec", "B", ("bB", "bC"))] + WIN, MOD("B"), "R12")
case("A07", "a room of three, one ballot: below the floor of two",
     [room(3), LM, wb("bB", "B", "B"), acc("ec", "B", ("bB",))] + WIN, NOMOD("B"), "R12 (E5)")
case("A08", "a room of three: C has two of three first choices, B's acceptance is not the yield",
     [room(3), LM, wb("bA", "A", "B"), wb("bB", "B", "C"), wb("bC", "C", "C"), acc("ec", "C", ("bA", "bB", "bC")),
      acc("eb", "B", ("bA", "bB", "bC"))] + WIN, MOD("C") + NOMOD("B"), "R11, R19")
case("A09", "a room of five: C three of five; B's acceptance is not the yield",
     [G5, LM] + NH5 + [acc("ec", "C", NIDS5), acc("eb", "B", NIDS5)] + WIN, MOD("C") + NOMOD("B"), "R11")
_h = [wb("ba", "A", "B"), wb("bb", "B", "B"), wb("bc", "C", "C"), wb("bd", "D", "CABE"), wb("be", "E", "C")]
case("A10", "a ballot ranking four is void whole: B 2, C 2, a tie",
     [G5, LM] + _h + [acc("ec", "C", ids(_h)), acc("eb", "B", ids(_h))] + WIN, NOMOD("C", "B"), "R10")
_h = [wb("ba", "A", "B"), wb("bb", "B", "B"), wb("bc", "C", "C"), wb("bd", "D", "CAB"), wb("be", "E", "C")]
case("A11", "a ballot ranking three counts", [G5, LM] + _h + [acc("ec", "C", ids(_h))] + WIN, MOD("C"), "R10")

# two acceptances of one election by C over the same set are one seat (R23, C4): C's withdrawal of either ends C's seat, not half of it
# (twin_withdrawal_unread, #220)
_tw = [G5, LM] + NH5 + [acc("ec", "C", NIDS5), acc("ec2", "C", NIDS5)] + WIN
case("A12c", "two acceptances by C over the same set seat C once", _tw, MOD("C"), "R23")
case("A13c", "C withdraws one of the two acceptances: C holds nothing (equal sets are one seat)",
     _tw + [ST.withdraw("wec", "C", "ec", ("ec",))], NOMOD("C"), "R23")

# B. one ballot a person: D has a device key d2
SD = ST.offer("SD", "D", ("D",), "self", "@", "self")
D2 = ST.offer("ad2", "D", "d2", "self", "SD", "group", ("SD",), head=("SD",), policy="self_roster_add", counted="self",
              cosigners=("d2",))
GD = dict(G5, names=("ad2",))
B5 = [wb("ba", "A", "B", names=("lm", "ad2")), wb("bb", "B", "B", names=("lm", "ad2")), wb("bc", "C", "C", names=("lm", "ad2")),
      wb("be", "E", "C", names=("lm", "ad2"))]


def devworld(extra, accset=None):
    rows = [SD, D2, GD, LM] + B5 + list(extra)
    return rows + [acc("ec", "C", ids(B5) + ids(extra) if accset is None else accset, names=("lm", "ad2"))] + WIN


_bd2 = wb("bd2", "d2", "C", names=("lm", "ad2"))
case("B01", "a device's ballot is its person's", devworld([_bd2]), MOD("C"), "R9")
case("B02", "two keys of one person ranking alike are one ballot",
     devworld([wb("bd", "D", "C", names=("lm", "ad2")), _bd2]), MOD("C"), "R9")
_x = [wb("bd", "D", "C", names=("lm", "ad2")), wb("bd2", "d2", "B", names=("lm", "ad2"))]
case("B03", "two keys of one person ranking differently cast nothing: B 2, C 2",
     devworld(_x) + [acc("eb", "B", ids(B5) + ids(_x), names=("lm", "ad2"))], NOMOD("C", "B"), "R9")
_w = ST.withdraw("wd2", "d2", "bd2", ("bd2",))
case("B04", "until a withdrawal leaves one: D's `D>C` stands",
     devworld([wb("bd", "D", "C", names=("lm", "ad2")), wb("bd2", "d2", "B", names=("lm", "ad2")), _w]), MOD("C"), "R9")
_wD = ST.withdraw("wD", "D", "bd", ("bd",))
_bD2 = wb("bD2", "D", "B", names=("wD",))
case("B05", "D withdraws its ballot and casts another: B has A, B, D",
     [G5, LM] + NH5 + [_wD, _bD2, acc("eb", "B", NIDS5 + ("wD", "bD2"))] + WIN, MOD("B"), "R9, R15")
_wwD = ST.withdraw("wwD", "D", "wD", ("wD",))
case("B06", "a withdrawal of a withdrawal revives nothing",
     [G5, LM] + NH5 + [_wD, _bD2, _wwD, acc("eb", "B", NIDS5 + ("wD", "bD2", "wwD"))] + WIN, MOD("B"), "R9")
_h = NH5[:4] + [wb("be", "E", "C", of=eid("zz"))]
# a key the room has seated as a machine signs there as itself (KEY_KIND.md 5b; CC 4.5.4 "in no count and in no base of any count"): the room's count
# admits D's device d2 as an agent before A lays the duty down. d2's ballot is no ballot of D; D still votes under D's own key
_ND2 = ("lm", "ad2", "agd")
AGD2 = ST.offer("agd", "A", "d2", "agent", "g", "group", ("g", "ad2"), head=("g",), policy="community_invite", cosigners=("B", "C", "d2"))
LMD2 = ST.withdraw("lm", "A", "g", ("g", "agd"), scope="moderate")
B5D2 = [wb("ba", "A", "B", names=_ND2), wb("bb", "B", "B", names=_ND2), wb("bc", "C", "C", names=_ND2), wb("be", "E", "C", names=_ND2)]


def d2world(extra):
    rows = [SD, D2, GD, AGD2, LMD2] + B5D2 + list(extra)
    return rows + [acc("ec", "C", ids(B5D2) + ids(extra), names=_ND2, head=("agd",))] + WIN


case("B10", "a device the room has seated as an agent casts no ballot of its person: B 2, C 2",
     d2world([wb("bd2", "d2", "C", names=_ND2)]), NOMOD("C"), "R9, R13")
case("B11", "that person still votes under their own key: C has C, D, E",
     d2world([wb("bd", "D", "C", names=_ND2)]), MOD("C"), "R9")
_bdD = wb("bd", "D", "C", names=_ND2)
# a ballot is taken back from any live device of its voter (CC 4.5.13), here D's ballot for C from D's second device d2, which the room has not seated
_b5 = [wb("ba", "A", "B"), wb("bb", "B", "B"), wb("bc", "C", "C"), wb("be", "E", "C")]
_bdn = wb("bd", "D", "C", names=("lm", "ad2"))
case("B14", "D's ballot is the third for C", [SD, D2, GD, LM] + _b5 + [_bdn, acc("ec", "C", ids(_b5) + ("bd",), names=("lm", "ad2"))] + WIN, MOD("C"), "R9")
case("B15", "D's other device takes it back: B 2, C 2", [SD, D2, GD, LM] + _b5 + [_bdn, ST.withdraw("wbd", "d2", "bd", ("bd", "ad2")),
     acc("ec", "C", ids(_b5) + ("bd", "wbd"), names=("lm", "ad2"))] + WIN, NOMOD("C"), "R9")
_w2 = lambda ns: [dict(r, names=tuple(r["names"]) + tuple(ns)) if r["kind"] == "ewin" else r for r in window(signer="d2")]
case("B12", "the ballot window's rows signed by that device are no member's, its seating as an agent in their past: the window is not run, C is not seated",
     [SD, D2, GD, AGD2, LMD2] + B5D2 + [_bdD, acc("ec", "C", ids(B5D2) + ("bd",), names=_ND2, head=("agd",))] + _w2(_ND2),
     NOMOD("C"), "R19")
case("B12b", "the same rows, and the one that holds the window does not have that seating in its past: it is read by the list, as D's: the window is run",
     [SD, D2, GD, AGD2, LMD2] + B5D2 + [_bdD, acc("ec", "C", ids(B5D2) + ("bd",), names=_ND2, head=("agd",))] + window(signer="d2"),
     MOD("C"), "R19, KEY_IN_ROOM.md 2b")
_b3D = [wb("ba", "A", "D", names=_ND2), wb("bb", "B", "D", names=_ND2), wb("bc", "C", "D", names=_ND2)]
case("B13", "a decline signed by that device beside D's acceptance is no decline of D: D is seated",
     [SD, D2, GD, AGD2, LMD2] + _b3D + [acc("ed", "D", ids(_b3D), names=_ND2, head=("agd",)), FX.decline("dd", "d2", names=_ND2)] + WIN,
     MOD("D"), "R22")
case("B07", "a ballot naming another election is kept and not counted: B 2, C 2",
     [G5, LM] + _h + [acc("ec", "C", ids(_h[:4])), acc("eb", "B", ids(_h[:4]))] + WIN, NOMOD("C", "B"), "R7 (E9)")
case("B08", "a set that holds a ballot of another election is not the set",
     [G5, LM] + _h + [acc("ec", "C", ids(_h))] + WIN, NOMOD("C"), "R15 (E9)")
_h = NH5[:4] + [wb("bX", "X", "C")]
case("B09", "a ballot of a person the roster does not seat counts for nothing",
     [G5, LM] + _h + [acc("ec", "C", ids(_h)), acc("eb", "B", ids(_h))] + WIN, NOMOD("C", "B"), "R13")

# C. the electorate and who left
RA = ST.resignation("rA", "A", "g", ("g",), names=("lm",))
RE = ST.resignation("rE", "E", "g", ("g",), names=("lm",))
case("C01", "a room of two where one resigns is seated by the other's ballot",
     [room(2), LM, RA, wb("bB", "B", "B"), acc("ec", "B", ("bB", "rA"))] + WIN, MOD("B"), "R13, R12 (E2)")
case("C02", "an acceptance whose set leaves a resignation out concludes nothing",
     [room(2), LM, RA, wb("bB", "B", "B"), acc("ec", "B", ("bB",), extra=("rA",))] + WIN, NOMOD("B"), "R15 (E8)")
_h = [wb("bA", "A", "AB"), wb("bB", "B", "AB"), FX.decline("dA", "A")]
case("C03", "a room of two where one declines is seated by the two ballots; the decliner is struck",
     [room(2), LM] + _h + [acc("ec", "B", ids(_h)), acc("ea", "A", ids(_h))] + WIN, MOD("B") + NOMOD("A"), "R22, R12 (E2)")
_h = [wb("bA", "A", "AB"), wb("bB", "B", "B"), wb("bC", "C", "CB"), FX.decline("dA", "A")]
case("C05", "a decliner's ballot still counts: A's ballot passes to B",
     [room(3), LM] + _h + [acc("ec", "B", ids(_h))] + WIN, MOD("B"), "R22")
_h = [wb("bA", "A", "EB"), wb("bB", "B", "B"), wb("bC", "C", "C"), wb("bD", "D", "C"), wb("bE", "E", "C")]
case("C06", "a leaver is struck from the ranking that named them, their ballot kept, their own counts nothing: B 2, C 2",
     [G5, LM, RE] + _h + [acc("ec", "C", ids(_h) + ("rE",)), acc("eb", "B", ids(_h) + ("rE",))] + WIN, NOMOD("C", "B"),
     "R14, R13 (E3)")
_h = [wb("bA", "A", "B"), wb("bB", "B", "B"), wb("bC", "C", "B"), wb("bD", "D", "C"), wb("bE", "E", "C")]
case("C07", "a leaver's own ballot counts nothing: B has three of four",
     [G5, LM, RE] + _h + [acc("eb", "B", ids(_h) + ("rE",))] + WIN, MOD("B"), "R13")
_h = [wb("bA", "A", "E"), wb("bB", "B", "E"), wb("bC", "C", "E"), wb("bD", "D", "C")]
case("C08", "ballots that ranked a leaver have no standing choice and stop counting; D's counts",
     [G5, LM, RE] + _h + [acc("ec", "C", ids(_h) + ("rE",))] + WIN, MOD("C") + NOMOD("E"), "R14, R11")
AX = FX.admit("ax", "X", ("A", "B", "C"), ("g",))
LMX = ST.withdraw("lm", "A", "g", ("ax",), scope="moderate")
_h = [wb("bA", "A", "X"), wb("bB", "B", "X"), wb("bX", "X", "X"), wb("bC", "C", "C"), wb("bD", "D", "C")]
case("C09", "a member admitted before the lock votes and stands: X three of five",
     [G5, AX, LMX] + _h + [acc("ex", "X", ids(_h), head=("ax",))] + WIN, MOD("X"), "R13")
RM = FX.remove("rm", "E", ("B", "C", "D"), ("g",))
case("C10", "a removal concurrent with a ballot: the roster at the head the acceptance names has no E, so E's ballot counts nothing",
     [G5, RM, LM] + NH5 + [acc("ec", "C", NIDS5, head=("rm",), names=("lm", "rm")), acc("eb", "B", NIDS5, head=("rm",), names=("lm", "rm"))] + WIN,
     NOMOD("C", "B"), "R13")

# D. declines
DC = FX.decline("dC", "C")
case("D01", "C declines: struck as a candidate, C's ballot and D's and E's stop counting, B has both that count",
     [G5, LM] + NH5 + [DC, acc("eb", "B", NIDS5 + ("dC",)), acc("ec", "C", NIDS5 + ("dC",))] + WIN, MOD("B") + NOMOD("C"), "R22")
case("D02", "a decline that has the acceptance in its past concludes nothing",
     [G5, LM] + NH5 + [acc("ec", "C", NIDS5), FX.decline("dC", "C", names=("ec",))] + WIN, MOD("C"), "R22 (E7)")
case("D03", "a decline concurrent with its signer's own acceptance seats nobody",
     [G5, LM] + NH5 + [acc("ec", "C", NIDS5), DC] + WIN, NOMOD("C"), "R22 (E4)")
_wdC = ST.withdraw("wdC", "C", "dC", ("dC",))
case("D04", "no withdrawal of a decline counts: C stays struck",
     [G5, LM] + NH5 + [DC, _wdC, acc("eb", "B", NIDS5 + ("dC", "wdC")), acc("ec", "C", NIDS5 + ("dC", "wdC"))] + WIN,
     MOD("B") + NOMOD("C"), "R22")
case("D05", "a second decline strikes the name again",
     [G5, LM] + NH5 + [DC, FX.decline("dC2", "C"), acc("eb", "B", NIDS5 + ("dC", "dC2"))] + WIN, MOD("B"), "R22")
_ds = [FX.decline("d" + k, k) for k in "ABCDE"]
case("D06", "every candidate declines: nobody can be seated and the room stays locked",
     [G5, LM] + NH5 + _ds + [acc("ec", "C", NIDS5 + ids(_ds)), acc("eb", "B", NIDS5 + ids(_ds))] + WIN, NOMOD("C", "B"), "R22")
case("D07", "a decline of a person the roster does not seat strikes nobody",
     [G5, LM] + NH5 + [FX.decline("dX", "X"), acc("ec", "C", NIDS5 + ("dX",))] + WIN, MOD("C"), "R22")
case("D08", "a decline of B, who was not the winner: the count with B struck is still C's",
     [G5, LM] + NH5 + [FX.decline("dB", "B"), acc("ec", "C", NIDS5 + ("dB",))] + WIN, MOD("C"), "R22")
_h = [wb("bA", "A", "B"), wb("bB", "B", "B"), wb("bC", "C", "CBA"), wb("bD", "D", "ECB"), wb("bE", "E", "ECD")]
case("D09", "a decline by a candidate who was not the winner: the count runs again with the name struck (B led, C wins)",
     [G5, LM] + _h + [FX.decline("dE", "E"), acc("ec", "C", ids(_h) + ("dE",)), acc("eb", "B", ids(_h) + ("dE",))] + WIN,
     MOD("C") + NOMOD("B"), "R22 (Q4)")

_h = [wb("bC", "C", "DB"), wb("bD", "D", "C"), wb("bE", "E", "C"), wb("bB", "B", "AD"), wb("bA", "A", "DA")]
case("A12", "no majority and two options with no first choice: they go out together (the ruling E1), then A, whose ballot passes to D",
     [G5, LM] + _h + [acc("ed", "D", ids(_h))] + WIN, MOD("D"), "R11 (Q15)")

# G. the id, the seating rows, a second election
MG3 = ST.offer("g", "p1", ("p1", "p2", "p3"), "member", "@", "self", cosigners=("p2", "p3"))
_h = [wb("bp1", "p1", ("p2",), of=GEN, names=("g",)), wb("bp3", "p3", ("p2",), of=GEN, names=("g",))]
case("G01", "a room founded with members only is locked from the founding; its id is the roster's genesis",
     [MG3] + _h + [acc("ec", "p2", ids(_h), of=GEN, names=("g",))] + window(of=GEN, signer="p1"), MOD("p2"), "R2, R26")
_h = [wb("ba", "A", "B", of=GEN), wb("bb", "B", "B", of=GEN), wb("bc", "C", "C", of=GEN), wb("bd", "D", "C", of=GEN),
      wb("be", "E", "C", of=GEN)]
case("G02", "a room that was seated has no genesis id: the ballots and the acceptance name one it does not read",
     [G5, LM] + _h + [acc("ec", "C", ids(_h), of=GEN)] + window(of=GEN), NOMOD("C"), "R2, R6")
WC = ST.withdraw("wC", "C", "ec", ("ec",))
E1 = eid("ec")
N2 = [wb("nA", "A", "D", of=E1, names=("wC", "wl")), wb("nB", "B", "D", of=E1, names=("wC", "wl")), wb("nD", "D", "D", of=E1, names=("wC", "wl"))]
SECOND = [G5, LM] + NH5 + [acc("ec", "C", NIDS5)] + WIN + [WC]
case("G03", "a second election after the first one's winner leaves is named by the seating row ec",
     SECOND + N2 + [acc("e2", "D", ids(N2), of=E1, head=("ec",), names=("wC", "wl"))] + window(of=E1, tag="2"), MOD("D") + NOMOD("C"),
     "R2, R8")
_old = [wb("nA", "A", "D", of=E0, names=("wC", "wl")), wb("nB", "B", "D", of=E0, names=("wC", "wl")), wb("nD", "D", "D", of=E0, names=("wC", "wl"))]
case("G04", "ballots that still name the first election count for nothing in the second",
     SECOND + _old + [acc("e2", "D", (), of=E1, head=("ec",), names=("wC", "wl") + ids(_old))] + window(of=E1, tag="2"), NOMOD("D"),
     "R7")
_lost = acc("eb", "B", ("ba", "bb"))
N2b = [wb("nA", "A", "D", of=E1, names=("wC", "eb", "wl")), wb("nB", "B", "D", of=E1, names=("wC", "eb", "wl")),
       wb("nD", "D", "D", of=E1, names=("wC", "eb", "wl"))]
case("G05", "an acceptance that lost to a larger set is no seating row: the second election's id is still (ec)",
     [G5, LM] + NH5 + [acc("ec", "C", NIDS5), _lost] + WIN + [WC] + N2b +
     [acc("e2", "D", ids(N2b), of=E1, head=("eb", "ec"), names=("wC", "eb", "wl"))] + window(of=E1, tag="2"), MOD("D"), "R4")
G2H = room(5, holders=("A", "B"))
LMA = ST.withdraw("lmA", "A", "g", ("g",), scope="moderate")
LMB = ST.withdraw("lmB", "B", "g", ("g",), scope="moderate")
_h2 = [wb(b["id"], b["signer"], b["ranking"], names=("lmA", "lmB")) for b in NH5]
case("G06", "two duty holders ended concurrently: both ends in its past, the room is locked there",
     [G2H, LMA, LMB] + _h2 + [acc("ec", "C", ids(_h2), names=("lmA", "lmB"))] + WIN, MOD("C"), "R26")
_h1 = [wb(b["id"], b["signer"], b["ranking"], names=("lmA",)) for b in NH5]
case("G07", "with one end in its past B still holds there: not locked, the acceptance concludes nothing",
     [G2H, LMA, LMB] + _h1 + [acc("ec", "C", ids(_h1), names=("lmA",))] + WIN, NOMOD("C"), "R26")

# G08 to G10: members who hold different seating rows vote under different ids
S1 = ST.offer("s1", "A", "B", "review", OBJ, "self", ("g",), cosigners=("B",))
LMo = ST.withdraw("lm", "A", "g", ("g",), scope="moderate")
LMBo = ST.withdraw("lmB", "B", "s1", ("s1",))
EX, EY = eid("g"), eid("s1")
XB = [wb("bC", "C", "C", of=EX), wb("bD", "D", "C", of=EX)]
YB = [wb("bA", "A", "B", of=EY, names=("lm", "lmB")), wb("bB", "B", "B", of=EY, names=("lm", "lmB")),
      wb("bE", "E", "B", of=EY, names=("lm", "lmB"))]
DIV = [G5, S1, LMo, LMBo] + XB + YB + window(of=EX, tag="x") + window(of=EY, tag="y")
AX_ = acc("aX", "C", ids(XB), of=EX, head=("g",), names=("lm",))
AY_ = acc("aY", "B", ids(YB), of=EY, head=("s1",), names=("lm", "lmB"))
case("G08", "C and D hold only g: their ballots name (g); the acceptance read in a past without s1 counts them",
     DIV + [AX_], MOD("C"), "R6, R7")
case("G09", "A, B and E hold s1: their ballots name (s1); the other id's ballots are not that acceptance's set",
     DIV + [AY_], MOD("B"), "R6, R7")
case("G10", "both acceptances stand, each read in its own past: two ids are two elections (as the text reads)",
     DIV + [AX_, AY_], [("aX", "stands", T), ("aY", "stands", T)], "R6, R7")

# H. the last holder's seat ends
_rc = ST.unseat("rc", "B", "A", "moderate", OBJ, "group", ("g",), head=("g",), policy="moderator_recall",
                cosigners=("C", "D", "E"))
_rs = ST.resignation("rs", "A", "g", ("g",))
_lv = ST.withdraw("lv", "A", "g", ("g",))
_xa = FX.remove("xa", "A", ("B", "C", "D"), ("g",))
_rvA = KE.revoke("rvA", "A", 0, names=("g",))


def endcase(cid, name, end, rule, ends_set=(), head=("g",), n=("g",), plain=NH5, wsigner="A", **fl):
    """The room's last holder's seat ends by `end`: the acceptance names the end (a ballot, a window row and the acceptance's
    names hold it) and seats C; the control leaves the end concurrent with it and seats nobody."""
    ev = [end["id"]] if end is not None else []
    bs = [wb(b["id"], b["signer"], b["ranking"], names=tuple(ev) or n) for b in plain]
    ctl = [wb(b["id"], b["signer"], b["ranking"], names=("g",)) for b in plain]
    pre = [G5] + ([end] if end is not None else [])
    case(cid, name, pre + bs + [acc("ec", "C", ids(bs) + tuple(ends_set), head=head, names=tuple(ev) or n)] + window(signer=wsigner), MOD("C"), rule, **fl)
    case(cid + "x", name + " (control: the end concurrent, not in its past)",
         pre + ctl + [acc("ec", "C", ids(ctl), head=("g",), names=("g",))] + window(signer=wsigner), NOMOD("C"), rule)


FOUR = [wb("bB", "B", "B"), wb("bC", "C", "C"), wb("bD", "D", "C"), wb("bE", "E", "C")]
endcase("H01", "A lays moderate down", LM, "R26")
endcase("H02", "the members recall A", _rc, "R26", head=("rc",))
endcase("H03", "A resigns", _rs, "R26", ends_set=("rs",), plain=FOUR)
endcase("H04", "A leaves (its own withdrawal of its member seat)", _lv, "R26", ends_set=("lv",), plain=FOUR)
endcase("H05", "A is removed from the roster by a count", _xa, "R26", head=("xa",), plain=FOUR, wsigner="B")
case("H06", "a seat whose own row states an end that has long passed still stands for every row (no node's clock is read, and a stated end does nothing until a landing closes it)",
     [dict(G5, expires_at=1, asserted_at=2_000_000)] + [wb(b["id"], b["signer"], b["ranking"], names=("g",)) for b in NH5] +
     [acc("ec", "C", NIDS5, names=("g",))] + WIN, NOMOD("C"), "R26")
case("H06x", "and with no end passed A still holds: not locked",
     [G5] + [wb(b["id"], b["signer"], b["ranking"], names=("g",)) for b in NH5] + [acc("ec", "C", NIDS5, names=("g",))] + WIN,
     NOMOD("C"), "R26")
# I. the lock
XLM = ST.withdraw("lm", "A", "g", ("g",), scope="moderate")
case("I01", "a locked room admits nobody", [G5, LM, FX.admit("ax", "X", ("A", "B", "C"), ("g",), cites=("lm",))],
     [("X", "member", F)], "R27")
case("I02", "an admission concurrent with the lay-down has a holder in its past: it concludes",
     [G5, LM, FX.admit("ax", "X", ("A", "B", "C"), ("g",))], [("X", "member", T)], "R26")
case("I03", "a locked room removes nobody", [G5, LM, FX.remove("rm", "E", ("B", "C", "D"), ("g",), cites=("lm",))],
     [("E", "member", T)], "R27")
case("I04", "a resignation is the member's own act: a lock traps nobody",
     [G5, LM, ST.resignation("rE", "E", "g", ("g",), names=("lm",))], [("E", "member", F)], "R27")
case("I05", "another duty holder remains: the room does not lock",
     [G2H, LMA, FX.admit("ax", "X", ("A", "B", "C"), ("g",), cites=("lmA",))], [("X", "member", T)], "R26")
case("I06", "two holders ended concurrently, the admission names both: locked",
     [G2H, LMA, LMB, FX.admit("ax", "X", ("A", "B", "C"), ("g",), cites=("lmA", "lmB"))], [("X", "member", F)], "R26")
case("I07", "a room founded with members only admits nobody",
     [MG3, FX.admit("ax", "X", ("p1", "p2"), ("g",))], [("X", "member", F)], "R26")
_h = [wb("bp1", "p1", ("p2",), of=GEN, names=("g",)), wb("bp3", "p3", ("p2",), of=GEN, names=("g",))]
_ex = acc("ec", "p2", ids(_h), of=GEN, names=("g",))
case("I08", "until a moderator is seated: then the admission naming the seating concludes",
     [MG3] + _h + [_ex] + window(of=GEN, signer="p1") +
     [ST.offer("ax", "p1", "X", "member", OBJ, "group", ("ec", "wl"), head=("ec",), policy="community_invite", cosigners=("p2", "X"))],
     [("X", "member", T), ("p2", "moderate", T)], "R27")

_agl = ST.offer("aag", "A", "AG", "agent", OBJ, "group", ("lm", "g"), head=("g",), policy="community_invite", cosigners=("B", "C", "AG"))
case("I09", "a locked room admits no agent either", [G5, LM, _agl], [("AG", "agent", F)], "R27")


# the joiner's acceptance of an admission (the lock stops EVERY acceptance of an admission, though the admission was counted before)
_PP = ST.proposal("pp", "A", "X", "g", ("g",), 10 ** 6)
_ANS = lambda i, n: ST.answer(i, "X", "pp", "g", names=n)
case("I10", "the joiner answers before the lock: it concludes", [G5, _PP, _ANS("a1", ("pp",))], [("a1", "concludes", T)], "R27")
case("I11", "the joiner answers with the lock in its past: it concludes nothing (`community_locked`)",
     [G5, _PP, LM, _ANS("a1", ("pp", "lm"))], [("a1", "concludes", F)], "R27")
case("I12", "a proposal of an admission written under the lock concludes nothing",
     [G5, LM, ST.proposal("pq", "A", "X", "g", ("g",), 10 ** 6, names=("lm",))], [("pq", "concludes", F)], "R27")
case("I13", "the answer concurrent with the lay-down has a holder in its past: it concludes", [G5, _PP, LM, _ANS("a1", ("pp",))],
     [("a1", "concludes", T)], "R26")
_H = [FX.ballot(b["id"], b["signer"], b["ranking"], names=("lm",)) for b in NH5]
_el = [G5, _PP, LM, _ANS("a1", ("pp", "lm"))] + _H + [acc("ec", "C", NIDS5)] + WIN
case("I14", "the answer under the lock stays without effect after a moderator is seated; the joiner answers again and it concludes",
     _el + [_ANS("a2", ("pp", "ec", "wl"))], [("a1", "concludes", F), ("a2", "concludes", T), ("C", "moderate", T)], "R27")

# K. the seat
_ag = ST.offer("aag", "A", "AG", "agent", OBJ, "group", ("g",), head=("g",), policy="community_invite", cosigners=("B", "C", "AG"))
LMAG = ST.withdraw("lm", "A", "g", ("aag",), scope="moderate")
_hag = NH5 + [wb("bAG", "AG", "B")]
case("K04", "an agent has no vote: its ballot for B would make B 3, C 3", [G5, _ag, LMAG] + _hag + [acc("ec", "C", ids(_hag), head=("aag",))] + WIN,
     MOD("C") + NOMOD("AG"), "R13")


# key revocation (CC 4.5.4: a holder with no key that stands is no duty holder; a person with no key that stands is of no electorate)
_RVA = KE.revoke("rvA", "A", 0, names=("g",))
_kb = lambda i, k, r, n=("rvA",): wb(i, k, r, names=n)
G2k = room(2)
case("H07a", "A's only key revoked: the room is locked, B alone is the electorate by the revocation the acceptance names: seated at once",
     [G2k, _RVA, _kb("bB", "B", "B"), acc("ec", "B", ("bB", "rvA"), names=("rvA",))], MOD("B"), "R26, R13", early="on")
case("H07b", "the same without naming the revocation: A holds the duty in its past, nothing",
     [G2k, _RVA, wb("bB", "B", "B", names=("g",)), acc("ec", "B", ("bB",), names=("g",))], NOMOD("B"), "R26", early="on")
_SA = ST.offer("SA", "A", ("A",), "self", "@", "self")
_D2A = ST.offer("ad2A", "A", "a2", "self", "SA", "group", ("SA",), head=("SA",), policy="self_roster_add", counted="self", cosigners=("a2",))
case("H07c", "A has a second key that stands: still a holder, the room is not locked, nothing seats",
     [dict(G2k, names=("ad2A",)), _SA, _D2A, _RVA, _kb("bB", "B", "B", ("rvA", "ad2A")), acc("ec", "B", ("bB",), names=("rvA", "ad2A"))],
     NOMOD("B"), "R26", early="on")
case("H07d", "A gets a key again, a row without the acceptance in its past: the seat A held stands beside B's",
     [G2k, _RVA, _kb("bB", "B", "B"), acc("ec", "B", ("bB", "rvA"), names=("rvA",)), _SA, _D2A], MOD("B", "A"), "R26", early="on")

# a person's keys as the kernel reads them (person_keys): a removed device, a key offered and never accepted, a stranger's roster
def _sadd(i, k, signers, heads, roster="SA"):
    return ST.offer(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add", counted="self",
                    cosigners=tuple(signers[1:]) + ((k,) if k in ("b", "c") else ()))


def _sevict(i, k, signers, heads, roster="SA"):
    return ST.unseat(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_evict",
                     counted="self", cosigners=tuple(signers[1:]))


_SA2 = ST.offer("SA", "A", ("A",), "self", "@", "self")
_ab, _ac = _sadd("ab", "b", ("A",), ("SA",)), _sadd("ac", "c", ("A", "b"), ("ab",))
_eb = _sevict("eb", "b", ("A", "c"), ("ac",))
_G2n = dict(room(2), names=("eb",))
_rA, _rc = KE.revoke("rvA", "A", 0, names=("g",)), KE.revoke("rvc", "c", 0, names=("g",))
_W = [_G2n, _SA2, _ab, _ac, _eb, _rA, _rc]
_bBk = lambda n: wb("bB", "B", "B", names=n)
case("H08a", "A's device b removed by a count, A's other keys revoked: A has no key that stands; the revocations and the removal are in the set",
     _W + [_bBk(("rvA", "rvc")), acc("ec", "B", ("bB", "rvA", "rvc", "eb"), names=("rvA", "rvc", "eb"))], MOD("B"), "R13, R26", early="on")
case("H08b", "the removal missing from the set: concludes nothing",
     _W + [_bBk(("rvA", "rvc")), acc("ec", "B", ("bB", "rvA", "rvc"), names=("rvA", "rvc", "eb"))], NOMOD("B"), "R15", early="on")
_adx = ST.offer("ad2", "A", "a2", "self", "SA", "group", ("SA",), head=("SA",), policy="self_roster_add", counted="self", cosigners=())
case("H08c", "a key offered and never accepted is no key of A's: A's founding key revoked, B seated",
     [dict(room(2), names=("ad2",)), _SA2, _adx, _rA, _bBk(("rvA",)), acc("ec", "B", ("bB", "rvA"), names=("rvA",))], MOD("B"), "R13", early="on")
_SB = ST.offer("SB", "B", ("B", "A"), "self", "@", "self")
case("H08d", "B's self roster lists A's key without A's consent: nothing changes about A (A not revoked: still a holder, nothing)",
     [room(2), _SB, _bBk(("g", "SB")), acc("ec", "B", ("bB",), names=("g", "SB"))], NOMOD("B"), "R13", early="on")
case("H08e", "...and A's key revoked: B's roster adds nothing, A has no key that stands, B seated (B's roster is in the acceptance's past)",
     [room(2), _SB, _rA, _bBk(("rvA", "SB")), acc("ec", "B", ("bB", "rvA"), names=("rvA", "SB"))], MOD("B"), "R13", early="on")
case("H08f", "a device row the acceptance's past lacks (private to A, the node holds it): the election stands",
     [room(2), _SA2, _sadd("ad2", "a2", ("A",), ("SA",)), _rA, _bBk(("rvA",)), acc("ec", "B", ("bB", "rvA"), names=("rvA",))], MOD("B"),
     "R13", early="on")



# a duty seat held by a DEVICE key of A: when that device is revoked, A still has a key of their own identity that stands, and a holder
# with another standing key of their own identity is still a holder (CC 4.5.4); the revoked device has no voice of its own, so the person
# behind it is the one the rosters name (keys_named_for). MUTATION device_holder_unread: only the key's own voice is read
_SAd = ST.offer("SA", "A", ("A",), "self", "@", "self")
_add = ST.offer("ad2", "A", "a2", "self", "SA", "group", ("SA",), head=("SA",), policy="self_roster_add", counted="self", cosigners=("a2",))   # a2 consents
_Gd = ST.found("g", "a2", ("a2", "B"), {"moderate": ("a2",)}, cosigners=("B",), names=("ad2",))
_rva2 = KE.revoke("rva2", "a2", 0, names=("g",))
case("H11", "the moderator is A's device a2 and a2 is revoked: A still has a key that stands, so A still holds the duty: not locked, nothing seats",
     [_SAd, _add, _Gd, _rva2, wb("bB", "B", "B", names=("rva2",)), acc("ec", "B", ("bB", "rva2"), names=("rva2",))], NOMOD("B"), "R26", early="on")
case("H11b", "...and with A's other key revoked as well, A has none: the room is locked, B seated (the revocations named in the set)",
     [_SAd, _add, _Gd, _rva2, KE.revoke("rvA", "A", 0, names=("g",)), wb("bB", "B", "B", names=("rva2", "rvA")),
      acc("ec", "B", ("bB", "rva2", "rvA"), names=("rva2", "rvA"))], MOD("B"), "R26", early="on")
# the lock is what decides here: A and B both vote for B, and A, by the key that still stands, holds the duty, so the room is not locked
case("H11d", "the moderator is A's device a2 and a2 is revoked, and A and B both vote for B: A still holds the duty, so the room elects nobody",
     [_SAd, _add, _Gd, _rva2, wb("bA", "A", "B", names=("rva2",)), wb("bB", "B", "B", names=("rva2",)),
      acc("ec", "B", ("bA", "bB"), names=("rva2",))], NOMOD("B"), "R26", early="on")
# the seat that names a2 is A's (whose a seat is, is read at the row that gives it), so what shows that A has no key left is the end of every key of A
case("H11c", "the same, and the set names the revocation of a2 alone: it does not show that A has no key, and seats nobody",
     [_SAd, _add, _Gd, _rva2, KE.revoke("rvA", "A", 0, names=("g",)), wb("bB", "B", "B", names=("rva2", "rvA")),
      acc("ec", "B", ("bB", "rva2"), names=("rva2", "rvA"))], NOMOD("B"), "R26", early="on")


# a revoked key that held the duty is still a holder only where ONE person's own roster seated it with the key's consent: a stranger's
# list that names it (Z1), or offers it and is never answered (Z2), keeps no room unlocked; a key seated in two persons' lists speaks for
# neither (Z3)
_ab2 = ST.offer("ab2", "B", "A", "self", "SB", "group", ("SB",), head=("SB",), policy="self_roster_add", counted="self", cosigners=())
_SB1 = ST.offer("SB", "B", ("B",), "self", "@", "self")
case("Z1", "B's own list names A's revoked key without A's consent: A has no key, the room is locked, B seated",
     [room(2), _SB, _rA, _bBk(("rvA", "SB")), acc("ec", "B", ("bB", "rvA"), names=("rvA", "SB"))], MOD("B"), "R26", early="on")
case("Z2", "B's list founded with B alone, A's key offered later and never answered: the same",
     [room(2), _SB1, _ab2, _rA, _bBk(("rvA", "ab2")), acc("ec", "B", ("bB", "rvA"), names=("rvA", "ab2"))], MOD("B"), "R26", early="on")
_SBc = ST.offer("SB", "B", ("B", "A"), "self", "@", "self", cosigners=("A",))
_SCc = ST.offer("SC", "C", ("C", "A"), "self", "@", "self", cosigners=("A",))
case("Z3", "A's key is seated in the lists of two persons, B and C: it speaks for neither; A revoked, the room is locked, B seated",
     [room(3), _SBc, _SCc, _rA, wb("bB", "B", "B", names=("rvA", "SB", "SC")), wb("bC", "C", "B", names=("rvA", "SB", "SC")),
      acc("ec", "B", ("bB", "bC", "rvA"), names=("rvA", "SB", "SC"))], MOD("B"), "R26", early="on")


_H5 = [wb("ba", "A", "B"), wb("bb", "B", "B"), wb("bc", "C", "C"), wb("bd", "D", "C"), wb("be", "E", "C")]
# a second acceptance of an election with the first standing in its past (R17): the id read in its own past names the first, so the id it
# states is no longer the one read (R6 implies it: no plant of its own can change an answer); and the seating is the winner's own (R11): an
# acceptance of C that B signs, C cosigning, is no seating of C
case("A90", "C is seated by its acceptance; a second acceptance of the same election that has the first in its past concludes nothing",
     [G5, LM] + _H5 + [acc("ec", "C", ids(_H5)), acc("ec2", "C", ids(_H5), extra=("ec",))],
     [("C", "moderate", T), ("ec2", "concludes", F)], "R17 (implied by R6)", early="on")
case("A91", "an acceptance of C signed by B, C cosigning, is no seating of C (the seating is the winner's own)",
     [G5, LM] + _H5 + [dict(acc("ec", "C", ids(_H5)), signer="B", cosigners=("C",))],
     [("C", "moderate", F), ("ec", "concludes", F)], "R11", early="on")

# a key that was ROTATED is not a key that ended (CC 2.4.1.1; the ruling (1) on r114, key_end.revocation_stands): a revocation is no end
# while a rotation of the key stands, in its past or concurrent with it; a rotation with the revocation in ITS past concludes nothing;
# a person lives through the key she was rotated to (a rotated-to key that is revoked leaves her none) and the roster's void of a rotation
# (a counted eviction of the rotated-to key citing it) gives the old key back
_RC = KE.rec("recA", "A", 0, 100, names=())
_RT = lambda names: KE.rec("rot", "A2", 0, 100, names=names, succ_of="A", at_old=50)
_RV = lambda i, k, names: KE.revoke(i, k, 0, names=names)
_bR = lambda names: wb("bB", "B", "B", names=names)
case("H09", "A rotates the only key: A has a key (the successor), not locked, nothing seats",
     [room(2), _RC, _RT(("recA", "g")), _bR(("rot",)), acc("ec", "B", ("bB",), names=("rot",))], NOMOD("B"), "R26", early="on")
case("H09b", "...also where the acceptance puts the rotation in its set as showing no key",
     [room(2), _RC, _RT(("recA", "g")), _bR(("rot",)), acc("ec", "B", ("bB", "rot"), names=("rot",))], NOMOD("B"), "R26", early="on")
case("H09c", "A rotates and THEN revokes the old key (a new phone): the revocation is no end while the rotation stands, A has a key; "
     "nothing seats, also where the acceptance names the revocation",
     [room(2), _RC, _RT(("recA", "g")), _RV("rvA", "A", ("rot", "g")), _bR(("rvA",)), acc("ec", "B", ("bB",), names=("rvA",))],
     NOMOD("B"), "R26", early="on")
case("H09c2", "...and where it puts the revocation in its set",
     [room(2), _RC, _RT(("recA", "g")), _RV("rvA", "A", ("rot", "g")), _bR(("rvA",)), acc("ec", "B", ("bB", "rvA"), names=("rvA",))],
     NOMOD("B"), "R26", early="on")
case("H09d", "the rotation and the revocation concurrent: the same",
     [room(2), _RC, _RT(("recA", "g")), _RV("rvA", "A", ("recA", "g")), _bR(("rvA", "rot")), acc("ec", "B", ("bB",), names=("rvA", "rot"))],
     NOMOD("B"), "R26", early="on")
case("H09d2", "...also where the acceptance puts the revocation in its set",
     [room(2), _RC, _RT(("recA", "g")), _RV("rvA", "A", ("recA", "g")), _bR(("rvA", "rot")), acc("ec", "B", ("bB", "rvA"), names=("rvA", "rot"))],
     NOMOD("B"), "R26", early="on")
case("H09e", "revoked FIRST, a rotation after it: the rotation concludes nothing, A has no key, B named the revocation: seated",
     [room(2), _RC, _RV("rvA", "A", ("recA", "g")), _RT(("recA", "rvA")), _bR(("rvA",)), acc("ec", "B", ("bB", "rvA"), names=("rvA",))],
     MOD("B"), "R26, R13", early="on")
case("H09f", "the rotated-to key is revoked as well: A has none, B naming both revocations is seated",
     [room(2), _RC, _RT(("recA", "g")), _RV("rvA", "A", ("rot", "g")), _RV("rv2", "A2", ("rot", "g")), _bR(("rvA", "rv2")),
      acc("ec", "B", ("bB", "rvA", "rv2"), names=("rvA", "rv2"))], MOD("B"), "R26, R13", early="on")
case("H09f2", "...and with the second revocation left out of the set it is not the set: nothing",
     [room(2), _RC, _RT(("recA", "g")), _RV("rvA", "A", ("rot", "g")), _RV("rv2", "A2", ("rot", "g")), _bR(("rvA", "rv2")),
      acc("ec", "B", ("bB", "rvA"), names=("rvA", "rv2"))], NOMOD("B"), "R15", early="on")
_SAr = ST.offer("SA", "A", ("A",), "self", "@", "self")
_a2r = ST.offer("a2row", "A", "A2", "self", "SA", "group", ("SA",), head=("SA",), policy="self_roster_add", counted="self", cosigners=("A2",))
_evr = dict(ST.unseat("ev", "A", "A2", "self", "SA", "group", ("a2row", "rot"), head=("a2row",), policy="self_roster_evict", counted="self",
                      cosigners=("A2",)), cites=("rot",))
case("H09g", "the roster voids the rotation (K2 evicted, the rotation cited): K1 stands again, A has a key even with K2 revoked: nothing",
     [room(2), _SAr, _RC, _a2r, _RT(("recA", "g")), _evr, _RV("rv2", "A2", ("rot", "g")), _bR(("rv2", "ev")),
      acc("ec", "B", ("bB",), names=("rv2", "ev"))], NOMOD("B"), "R26", early="on")


# a founding whose only moderator is a registered agent's key (its owner signing): an agent holds no duty as a person, so the
# room has no duty holder from the founding and is locked: the shortcut of no_duty_holder is taken only where the founding seats
# a key that is no registered agent
_RAG = ST.offer("rag", "AG", "AG", "registered", "AG", "self", identity=("agent",))
_OBO = ST.offer("ob", "AG", "O", "owner", "AG", "self", (), cosigners=("O",))
_GAG = ST.found("g", "O", ("O", "AG"), {"moderate": ("AG",)}, cosigners=("AG",), names=("rag", "ob"))
case("H10", "a founding whose only moderator is an agent: no duty holder from the start, an admission by its owner is stopped",
     [_RAG, _OBO, _GAG, FX.admit("ax", "X", ("O", "AG"), ("g",))], [("X", "member", F)], "R26")

G3k = room(3)
_k3 = [wb("bB", "B", "B", names=("rvA",)), wb("bC", "C", "B", names=("rvA",))]
case("H07e", "three people, one without a key: floor two of the two left, both ballots needed for the early close: seated",
     [G3k, _RVA] + _k3 + [acc("ec", "B", ("bB", "bC", "rvA"), names=("rvA",))], MOD("B"), "R13, R12", early="on")
case("H07f", "and with one ballot only: below the floor, nothing", [G3k, _RVA, _k3[0], acc("ec", "B", ("bB", "rvA"), names=("rvA",))],
     NOMOD("B"), "R12", early="on")
# a later row reads the seating in its own causal past, the newest heads too (an admission by the early-seated moderator)
_G3 = ST.found("g", "A", ("A", "B", "D"), {"moderate": ("A",)}, cosigners=("B", "D"))
_CAD = FX.admit("ac", "C", ("A", "B", "D"), ("g",))
_ra = ST.resignation("rA", "A", "g", ("g",), names=("lm",))
_e3 = [wb("bB", "B", "B"), wb("bD", "D", "B"), acc("ec", "B", ("bB", "bD", "rA"))]
_AX = ST.offer("ax", "B", "X", "member", OBJ, "group", ("ec",), head=("ec",), policy="community_invite", cosigners=("D", "X"))
case("I15", "an admission by the early-seated moderator concludes in its own past whether or not the node holds an admission of C it lacks",
     [_G3, LM, _ra] + _e3 + [_AX], [("ax", "concludes", T)], "R26", early="on")
case("I16", "...and a node that also holds C's admission reads it the same", [_G3, _CAD, LM, _ra] + _e3 + [_AX], [("ax", "concludes", T)],
     "R26", early="on")

# the kinds of room that have no election and no lock (R28), read directly: (id, name, founding row, locked)
KINDS = [
    ("J01", "a community with no duty holder is locked", MG3, True),
    ("J02", "a community with a holder is not", room(3), False),
    ("J03", "a family with no duty holder is not locked",
     dict(ST.offer("g", "A", ("A", "B"), "member", "@", "self", cosigners=("B",)), group_kind="family"), False),
    ("J04", "a self roster is not locked", ST.offer("g", "A", ("A",), "self", "@", "self"), False),
    ("J05", "a voice's roster of room keys is not locked", ST.offer("g", "rkA", ("rkA",), "key", "@", "self"), False),
    ("J06", "an infrastructure community is not locked",
     dict(ST.offer("g", "A", ("A", "B"), "member", "@", "self", cosigners=("B",)), cohort_subkind="infrastructure"), False),
    ("J07", "an affiliation is not locked",
     dict(ST.offer("g", "A", ("A", "B"), "member", "@", "self", cosigners=("B",)), declared_cohort="affiliations"), False),
]

# K2. a key that the lists of two persons hold casts a ballot for each: each ballot is its named person's (KEY_IN_ROOM.md 2a), and each voice of a count needs a key
# of its own, so that key casts one ballot and no more. A and B rank B, C ranks C, and w casts for D and for E
_W2 = [ST.offer("SDw", "D", ("D",), "self", "@", "self"), ST.offer("SEw", "E", ("E",), "self", "@", "self")] + [
    ST.offer("aw" + k, k, "w", "self", "S%sw" % k, "group", ("S%sw" % k,), head=("S%sw" % k,), policy="self_roster_add", counted="self", cosigners=("w",)) for k in "DE"]
def _wbal(i, who, k="w"): return dict(wb(i, k, "C", names=("lm", "awD", "awE")), author=who)
_abc = [wb("ba", "A", "B"), wb("bb", "B", "B"), wb("bc", "C", "C")]
_h = _abc + [_wbal("bw1", "D")]
case("K21", "a key on the lists of D and E casts D's ballot: C has two, B has two, a tie", [G5, LM] + _W2 + _h + [acc("ec", "C", ids(_h)), acc("eb", "B", ids(_h))] + WIN,
     NOMOD("C", "B"), "R9")
_h = _abc + [_wbal("bw1", "D"), wb("be", "E", "C")]
case("K22", "the same, and E casts its own ballot under its own key: C three of five", [G5, LM] + _W2 + _h + [acc("ec", "C", ids(_h))] + WIN, MOD("C"), "R9")
_h = _abc + [_wbal("bw1", "D"), _wbal("bw2", "E")]
case("K23", "that key casts D's ballot and E's: one key is one ballot, so C has two and B two, a tie",
     [G5, LM] + _W2 + _h + [acc("ec", "C", ids(_h)), acc("eb", "B", ids(_h))] + WIN, NOMOD("C", "B"), "R9")
_h = _abc + [_wbal("bw1", "D"), _wbal("bw2", "E"), wb("be", "E", "C")]
case("K24", "the same, and E also casts under its own key: D by that key and E by its own, C three of five", [G5, LM] + _W2 + _h + [acc("ec", "C", ids(_h))] + WIN, MOD("C"), "R9")
_h = _abc + [dict(wb("bw1", "w", "C", names=("lm", "awD", "awE")))]
case("K25", "that key casts a ballot that names nobody: two lists hold it, so nobody's; B two, C one", [G5, LM] + _W2 + _h + [acc("eb", "B", ids(_h))] + WIN, MOD("B"), "R9")

# L. a private room: its members are voices, the room key signing in the voice's name
V5 = tuple("v" + k for k in "ABCDE")
VOICES = [ST.offer(v, "rk" + v[1], ("rk" + v[1],), "key", "@", "self") for v in V5]
GV5 = ST.found("g", "vA", V5, {"moderate": ("vA",)}, cosigners=V5[1:], membership="private")
LMV = ST.withdraw("lm", "vA", "g", ("g",), scope="moderate")


def vb(i, v, ranking, dev=None):
    return dict(R(i, "ballot", v, ("lm",), ranking=tuple(ranking), of=E0), dev=dev or "rk" + v[1])


_hv = [vb("ba", "vA", ("vB",)), vb("bb", "vB", ("vB",)), vb("bc", "vC", ("vC",)), vb("bd", "vD", ("vC",)), vb("be", "vE", ("vC",))]
case("L01", "a private room's voters are voices: vC three of five", VOICES + [GV5, LMV] + _hv +
     [acc("ec", "vC", ids(_hv))] + window(signer="vA"), MOD("vC"), "R9")
_hv2 = _hv[:3] + [vb("bd", "vD", ("vC",)), vb("bd2", "vD", ("vB",), dev="rkD2"), _hv[4]]
case("L02", "a voice whose room keys say two things says nothing: B 2, C 2",
     VOICES + [GV5, LMV] + _hv2 + [acc("ec", "vC", ids(_hv2))] + window(signer="vA"), NOMOD("vC"), "R9")

# ---- the plants: (name, the break (a seat.MUT name or a tuple), the rule it breaks) --------------------------------------
PLANTS = [
    ("floor_two", "floor_two", "R12 the floor fixed at two"),
    ("twin_withdrawal_unread", "twin_withdrawal_unread", "R23 equal sets are one seat: a withdrawal of one ends it"),
    ("floor_named", "floor_named", "R12 the floor read over the roster, leavers in it"),
    ("decliner_no_vote", "decliner_no_vote", "R22 a decliner's ballot dropped"),
    ("leaver_votes", "leaver_votes", "R13 a leaver's ballot counted"),
    ("decline_unread", "decline_unread", "R22 a decline not read"),
    ("id_all_rows", "id_all_rows", "R5 the id moved by every row"),
    ("lost_seats", "lost_seats", "R4 a losing acceptance read as a seating row"),
    ("acceptance_not_seating", "acceptance_not_seating", "R3 an election's acceptance is no seating row"),
    ("id_unread", ("id_stated_unread", "ballot_id_unread"), "R6 an id read nowhere"),
    ("lock_unread_election", "lock_unread_election", "R26 an acceptance beside a live duty holder"),
    ("set_open", "set_open", "R15 a set that leaves a row out"),
    ("set_unread", "set_unread", "R15 any set"),
    ("ballot_any_election", "ballot_any_election", "R7 a ballot of any election counted"),
    ("ballot_ranks_unbounded", "ballot_ranks_unbounded", "R10 a ballot ranking more than three counts"),
    ("persons_unread", "persons_unread", "R9 a ballot by key, not by person"),
    ("disagree_first", "disagree_first", "R9 disagreeing ballots: the first counts"),
    ("withdrawal_revives", "withdrawal_revives", "R9 a withdrawal of a withdrawal revives the ballot"),
    ("decline_order", "decline_order", "R22 the first in runoff order not struck, no recount"),
    ("agent_in_roster", "agent_in_roster", "R13 an agent a voice and a candidate"),
    ("lock_unread", "lock_unread", "R27 the lock stops nothing"),
    ("lock_admit_exempt", "lock_admit_exempt", "R27 a locked room admits"),
    ("lock_resign_blocked", "lock_resign_blocked", "R27 a lock traps a leaver"),
    ("keyless_unread", "keyless_unread", "R13 a person with no key that stands is of the electorate"),
    ("rotation_ends_key", "rotation_ends_key", "R26 a rotated key read as an ended key"),
    ("rotation_chain_unread", "rotation_chain_unread", "R26 a person lives through the key she was rotated to (the chain unread)"),
    ("revocation_without_rotation", "ke:retired_key_revokes", "R26 a revocation read without the rotation concurrent with it"),
    ("named_holder_read", "named_holder_read", "R26 a revoked device key is its person's where a roster only names it"),
    ("seating_any_signer", "seating_any_signer", "R11 a seating signed by another than the winner concludes"),
    ("device_two_persons", "device_two_persons", "R26 a key seated in two persons' rosters speaks for the first"),
    ("one_key_many_voices", "one_key_many_voices", "R9 one key that two persons' lists hold casts a ballot for each of them"),
    ("vote_by_every_list", "vote_by_every_list", "R9 a ballot that names its person is nobody's where another list holds the key"),
    ("device_holder_unread", "device_holder_unread", "R26 a revoked device key holds nothing, whatever its person has"),
    ("holder_keys_unread", "holder_keys_unread", "R26 a holder with no key that stands still holds"),
    ("early_past_unread", "early_past_unread", "R19 the early close not read in a later row's past"),
    ("lock_any_kind", "lock_any_kind", "R28 every kind of room locked"),
    ("agent_holder_counted", "agent_holder_counted", "R26 a registered agent's duty seat holds the duty"),
    ("seated_agent_speaks", "seated_agent_speaks", "R9 a device the room has seated as an agent casts its person's ballot"),
    ("election_ballot_back_by_key", "election_ballot_back_by_key", "R9 a ballot is taken back only under the key that cast it"),
    ("shortcut_agent_unread", "shortcut_agent_unread", "R26 an agent-only founding takes the shortcut (not locked)"),
    ("late_decline_unseats", "late_decline_unseats", "R22 a decline that has the acceptance in its past unseats it"),
    ("concurrent_decline_unread", "concurrent_decline_unread", "R22 a decline concurrent with the acceptance seats"),
    ("zero_strike_off", "rx:zero_strike_off", "R11 options with no first choice are not struck together (E1)"),
    ("founding_not_seating", "founding_not_seating", "R3 the founding record is no seating row"),
    ("conferral_not_seating", "conferral_not_seating", "R3 a conferral with its acceptance is no seating row"),
    ("tips_all", "tips_all", "R5 every seating row is a latest one"),
    ("decline_withdrawn_counts", "decline_withdrawn_counts", "R22 a withdrawn decline is no decline"),
    ("ballot_key_view_unread", "ballot_key_view_unread", "key end rule: a revoked key's ballot (check_key_view)"),
]
NOT_HERE = {"ballot_key_view_unread": "check_key_view's election case"}      # a key view is that check's, not a world here


def kind_answer(row, plant=None):
    with planted(plant):
        ST.forget_memos()
        P = [row]
        return ST.room_locked(P, "g", {"g": row})


def run_case(c, plant=None, arrive=False, rows=None):
    return FX.run_case(c, plant, arrive, rows)


def lock_since_checks():
    """The host's `lock_since` answer: from the founding where nothing ended a seat, the latest ends otherwise, None where not locked."""
    bad = []
    def ask(rows):
        ST.forget_memos()
        S = CK.concluded(CK.kept(rows), RULE)
        return ST.lock_since(list(S.Cs), lambda a, b: a in S.anc[b], "g")
    for name, rows, want in (
            ("founded with members only", [MG3], ("founding",)),
            ("the one moderator lays down", [G5, LM], ("ends", ("lm",))),
            ("a held founding with a holder", [G5], None)):
        got = ask(rows)
        if got != want: bad.append("%s: got %s, expected %s" % (name, got, want))
    print("lock_since:", "ok, 3 answers" if not bad else "; ".join(bad))
    return 1 if bad else 0


def main():
    return FX.run(CASES, PLANTS, KINDS, kind_answer, NOT_HERE) or lock_since_checks()


if __name__ == "__main__":
    sys.exit(main())
