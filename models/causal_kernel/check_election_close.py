#!/usr/bin/env python3
"""
check_election_close.py: how an election closes and which acceptance stands, as CC 4.5.13 ("One result on every node",
"The clock of a window") states it. models/causal_kernel/ELECTION.md has the rules (R15 to R24) and the table of cases (E01 to
E19, F01 to F13) with every answer derived by hand before this file ran.

Nothing signed opens an election and no receipt closes one. The 24 h ballot window and each candidate's grace close by two
rows of one member of the roster the election names (`window:held` and `window:landed`, by that member's own two instants,
no node's clock). An acceptance counts only where the node holds the landing that closes the ballot window; a candidate is
passed over only by a held landing of its grace, and an acceptance concurrent with that landing is counted with it. The
acceptance binds the set it counted: a set that leaves a row of the election out concludes nothing; among the valid
acceptances held the larger set stands, two different sets of equal size seat nobody until an acceptance over their union.

Every case is read in every arrival order of its rows (all orders up to six rows above the first, forty fixed shuffles
beyond), and a case that seats someone with each row of its acceptance's past left out in turn: a missing row waits and never
seats. Each planted break (seat.MUT) must change a case's answer.

    python3 -I check_election_close.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_fixtures as FX  # noqa: E402
from election_fixtures import (ST, T, F, OBJ, eid, E0, room, LM, G5, WIN, window, grace, held, land, MOD, NOMOD)  # noqa: E402

CASES = []


def case(cid, name, rows, asks, rule, **fl):
    CASES.append((cid, name, rows, asks, rule, fl))


wb = FX.ballot
acc = FX.accept
H5, IDS5 = FX.H5, FX.IDS5


def ids(rows):
    return tuple(r["id"] for r in rows)


BASE = [G5, LM] + H5
C_ACC = acc("ec", "C", IDS5)

# E. the ballot window (R18, R19)
case("E01", "no window row: the node does not hold the landing", BASE + [C_ACC], NOMOD("C"), "R19")
case("E02", "landed at 86,400", BASE + [C_ACC] + WIN, MOD("C"), "R18")
case("E03", "landed at 86,399: not run", BASE + [C_ACC] + window(at=86399), NOMOD("C"), "R18")
case("E04", "the landing states no instant", BASE + [C_ACC] + window(at=None), NOMOD("C"), "R18")
case("E05", "the held row states no instant", BASE + [C_ACC, held("wh", "A", E0, None), land("wl", "A", "wh")], NOMOD("C"), "R18")
case("E06", "held by A, landed by B: not one member's own two instants",
     BASE + [C_ACC, held("wh", "A"), land("wl", "B", "wh")], NOMOD("C"), "R18")
case("E07", "held and landed by X, who is no member", BASE + [C_ACC] + window(signer="X"), NOMOD("C"), "R18")
case("E08", "a held row and no landing", BASE + [C_ACC, held("wh", "A")], NOMOD("C"), "R18")
case("E09", "window rows that name another election", BASE + [acc("ec", "C", IDS5, extra=("wl",))] + window(of=eid("zz")), NOMOD("C"), "R18")
case("E10", "two held rows: one landed too early, the other at 86,400",
     BASE + [C_ACC, held("wh1", "A"), land("wl1", "A", "wh1", 100), held("wh2", "B"), land("wl2", "B", "wh2")], MOD("C"), "R18")

# E. the grace (R20, R21): B's acceptance follows C's silence
EB = acc("eb", "B", IDS5, extra=("gl",))
GR = BASE + WIN
case("E11", "C silent past its grace: a held landing passes C over, B has the next count",
     GR + grace("C") + [EB], MOD("B") + NOMOD("C"), "R20")
case("E12", "no landing of C's grace: C is not passed over, B's acceptance is not the yield",
     GR + [held("gh", "A", E0, 0, "C"), acc("eb", "B", IDS5, extra=("gh",))], NOMOD("B"), "R20")
case("E13", "C's grace landed at 86,399: not run", GR + grace("C", at=86399) + [EB], NOMOD("B"), "R21")
case("E14", "B's grace landed, C's not", GR + grace("B") + [EB], NOMOD("B"), "R20")
case("E15", "C accepts concurrently with the landing: counted with it; C seated, B's acceptance is not the yield",
     GR + grace("C") + [C_ACC, EB], MOD("C") + NOMOD("B"), "R20")
case("E16", "C's acceptance has the landing in its past: it counts for nothing; B seated",
     GR + grace("C") + [acc("ec", "C", IDS5, extra=("gl",)), EB], MOD("B") + NOMOD("C"), "R20")
case("E16b", "C has two acceptances, one with the landing in its past: that one never stands, the other does",
     GR + grace("C") + [acc("ec1", "C", IDS5, extra=("gl",)), acc("ec2", "C", IDS5)],
     [("ec1", "stands", F), ("ec2", "stands", T)], "R20")
case("E17", "a room whose record states `election_grace_secs` 3,600: landed at 3,600",
     [room(5, election_grace_secs=3600), LM] + H5 + WIN + grace("C", at=3600) + [EB], MOD("B"), "R21")
case("E18", "the same room, landed at 3,599", [room(5, election_grace_secs=3600), LM] + H5 + WIN + grace("C", at=3599) + [EB],
     NOMOD("B"), "R21")
case("E19", "C's grace held by A and landed by B", GR + grace("C", lander="B") + [EB], NOMOD("B"), "R18")

# F. the set and which acceptance stands (R15, R16, R17, R23)
_h = [wb("ba", "A", "B"), wb("bb", "B", "B"), wb("bc", "C", "C"), wb("bd", "D", "C", names=("lm", "ba")), wb("be", "E", "C")]
case("F01", "a ballot of the election in its past that the set leaves out: concludes nothing",
     [G5, LM] + _h + [acc("ec", "C", ("bb", "bc", "bd", "be"))] + WIN, NOMOD("C"), "R15 (E8)")
_dB = FX.decline("dB", "B")
case("F02", "a decline in its past that the set leaves out", BASE + [_dB, acc("ec", "C", IDS5, extra=("dB",))] + WIN, NOMOD("C"), "R15")
_wD = ST.withdraw("wD", "D", "bd", ("bd",))
case("F03", "a withdrawal in its past that the set leaves out", BASE + [_wD, acc("ec", "C", IDS5, extra=("wD",))] + WIN,
     NOMOD("C"), "R15")
case("F04", "a set that holds a row that is no row of the election", BASE + [acc("ec", "C", IDS5 + ("lm",))] + WIN, NOMOD("C"), "R15")
case("F05", "its set names a ballot not held: it waits",
     [r for r in BASE if r["id"] != "bd"] + [C_ACC] + WIN, NOMOD("C"), "R16")
case("F06", "a late ballot, concurrent with the acceptance, is stored and is no row of its set",
     BASE + [wb("bF", "E", "B"), C_ACC] + WIN, MOD("C"), "R7, R24")
_bD2 = wb("bD2", "D", "B", names=("wD",))
case("F07", "two acceptances, 5 rows and 7 rows: the larger set stands",
     BASE + [_wD, _bD2, C_ACC, acc("eb", "B", IDS5 + ("wD", "bD2"))] + WIN, MOD("B") + NOMOD("C"), "R23")
_s1 = [wb("ba", "A", "B"), wb("bb", "B", "B")]
_s2 = [wb("bc", "C", "C"), wb("bd", "D", "C")]
_be = wb("be", "E", "C")
case("F08", "different sets of equal size are a tie: neither seats",
     [G5, LM] + _s1 + _s2 + [_be, acc("eb", "B", ids(_s1)), acc("ec", "C", ids(_s2))] + WIN, NOMOD("B", "C"), "R23")
case("F09", "an acceptance over the union ends the tie: C three of five",
     [G5, LM] + _s1 + _s2 + [_be, acc("eb", "B", ids(_s1)), acc("ec", "C", ids(_s2)), acc("eu", "C", ids(_s1 + _s2) + ("be",))] + WIN,
     MOD("C") + NOMOD("B"), "R23")
_wDb = ST.withdraw("wD", "D", "bd", ("bd",))
case("F10", "an acceptance that has a standing acceptance of its election in its past concludes nothing",
     BASE + [_wDb, wb("bD2", "D", "B", names=("wD",)), C_ACC, acc("eb", "B", IDS5 + ("wD", "bD2"), head=("ec",), extra=("ec", "wl"))] + WIN,
     MOD("C") + NOMOD("B"), "R17")
case("F11", "two acceptances by C over one set are one seat", BASE + [C_ACC, acc("ec2", "C", IDS5)] + WIN, MOD("C"), "R23")
case("F12", "an acceptance over a smaller set loses to the larger", BASE + [C_ACC, acc("eb", "B", ("ba", "bb"))] + WIN,
     MOD("C") + NOMOD("B"), "R23")

# G. the early close, `law.early_close` on (R19): where the set holds, from every person of the electorate, one ballot that counts,
# the acceptance needs no landing of the ballot window
_E = dict(early="on")
_b = lambda i, k, r, **kw: wb(i, k, r, **kw)
G1_, G2_, G3_ = room(1), room(2), room(3)
_t3 = [_b("bA", "A", "B"), _b("bB", "B", "B"), _b("bC", "C", "C")]
_wC = ST.withdraw("wC", "C", "bC", ("bC",))
case("G01", "a room of one with its ballot: no window row", [G1_, LM, _b("bA", "A", "A"), acc("ec", "A", ("bA",))], MOD("A"), "R19 early", **_E)
case("G02", "a room of two, both ballots: no window row",
     [G2_, LM, _b("bA", "A", "B"), _b("bB", "B", "B"), acc("ec", "B", ("bA", "bB"))], MOD("B"), "R19 early", **_E)
case("G03", "a room of two, one ballot: the electorate has not all voted, no window, nothing",
     [G2_, LM, _b("bB", "B", "B"), acc("ec", "B", ("bB",))], NOMOD("B"), "R19 early", **_E)
case("G04", "a room of three, every ballot", [G3_, LM] + _t3 + [acc("ec", "B", ids(_t3))], MOD("B"), "R19 early", **_E)
case("G05", "a person whose two ballots disagree has none: the electorate has not all voted",
     [G3_, LM] + _t3 + [_b("bC2", "C", "B"), acc("ec", "B", ids(_t3) + ("bC2",))], NOMOD("B"), "R19 early", **_E)
case("G06", "a withdrawal in the set leaves C no ballot: not early (a landing seats)",
     [G3_, LM] + _t3 + [_wC, acc("ec", "B", ids(_t3) + ("wC",))], NOMOD("B"), "R19 early", **_E)
case("G07", "the same with the landing", [G3_, LM] + _t3 + [_wC, acc("ec", "B", ids(_t3) + ("wC",))] + WIN, MOD("B"), "R19 early", **_E)
case("G08", "a withdrawal beside the acceptance: the early acceptance stands", [G3_, LM] + _t3 + [_wC, acc("ec", "B", ids(_t3))],
     MOD("B"), "R19 early", **_E)
case("G09", "a decline in the set: the decliner's ballot counts, early",
     [G3_, LM, _b("bA", "A", "AB"), _b("bB", "B", "B"), _b("bC", "C", "CB"), FX.decline("dA", "A"), acc("ec", "B", ("bA", "bB", "bC", "dA"))],
     MOD("B"), "R19 early", **_E)
_rC = ST.resignation("rC", "C", "g", ("g",), names=("lm",))
case("G10", "a resignation in the set shrinks the electorate: early",
     [G3_, LM, _rC, _b("bA", "A", "B"), _b("bB", "B", "B"), acc("ec", "B", ("bA", "bB", "rC"))], MOD("B"), "R19 early", **_E)
case("G11", "a resignation beside the acceptance: C has no ballot, not early",
     [G3_, LM, _rC, _b("bA", "A", "B"), _b("bB", "B", "B"), acc("ec", "B", ("bA", "bB"))], NOMOD("B"), "R19 early", **_E)
_wB = ST.withdraw("wB", "B", "bB", ("bB",))
case("G12", "two early winners over different sets of equal size seat nobody",
     [G3_, LM] + _t3 + [_wB, _b("bB2", "B", "C", names=("wB",)), acc("e1", "B", ids(_t3)), acc("e2", "C", ids(_t3) + ("wB", "bB2"))],
     [("B", "moderate", F)], "R19 early", **_E)
case("G13", "with the early close off the same room of two needs its landing",
     [G2_, LM, _b("bA", "A", "B"), _b("bB", "B", "B"), acc("ec", "B", ("bA", "bB"))], NOMOD("B"), "R19 (default: off)")


# an acceptance that rests on the landing MUST name it: a landing in its causal past only through another row (a ballot that names it) is
# not named, so the acceptance stands by the early close alone (CC 4.5.13)
_bW = FX.ballot("bB", "B", "B", names=("wl",))
case("G23", "the landing is in the acceptance's past through B's ballot, which names it, and the acceptance names none: concludes nothing",
     [G2_, LM, _b("bA", "A", "B"), _bW, dict(acc("ec", "B", ("bA", "bB")), beside=True)] + window(signer="B"), NOMOD("B"), "R19 named")
case("G23b", "the same acceptance naming the landing itself: seated",
     [G2_, LM, _b("bA", "A", "B"), _bW, dict(acc("ec", "B", ("bA", "bB"), names=("wl",)), beside=True)] + window(signer="B"), MOD("B"), "R19 named")

# the stale head that hides a voter: A the only moderator, B a member, A admits C and leaves; B accepts alone
_SG = ST.found("g", "A", ("A", "B"), {"moderate": ("A",)}, cosigners=("B",))
_AC = FX.admit("ac", "C", ("A", "B"), ("g",))
_LMa = ST.withdraw("lm", "A", "g", ("g",), scope="moderate")
_RA = ST.resignation("rA", "A", "g", ("g",), names=("lm",))
_bB = _b("bB", "B", "B")
case("G14", "B's acceptance leaves C's admission out of its past: its electorate is B alone, but the reader holds C's admission and "
     "C has no ballot: the landing is needed", [_SG, _AC, _LMa, _RA, _bB, acc("ec", "B", ("bB", "rA"))], NOMOD("B"), "R19 early", **_E)
case("G15", "the same with the landing only held beside the acceptance (it names none): not seated",
     [_SG, _AC, _LMa, _RA, _bB, dict(acc("ec", "B", ("bB", "rA")), beside=True)] + window(signer="B"), NOMOD("B"), "R19 early", **_E)
case("G15b", "and the winner signs again naming the landing: seated, the earlier one does not block it",
     [_SG, _AC, _LMa, _RA, _bB, dict(acc("ec", "B", ("bB", "rA")), beside=True), acc("ec2", "B", ("bB", "rA"))] + window(signer="B"),
     MOD("B"), "R19 early", **_E)
case("G16", "no admission of C held anywhere: B alone, early", [_SG, _LMa, _RA, _bB, acc("ec", "B", ("bB", "rA"))], MOD("B"), "R19 early", **_E)
_RM = FX.remove("rm", "C", ("A", "B"), ("ac",))
_LM2 = ST.withdraw("lm", "A", "g", ("rm",), scope="moderate")
_RAr = ST.resignation("rA", "A", "g", ("rm",), names=("lm",))
case("G17", "C removed for real before the end, B's head names the removal: B alone is right, early",
     [_SG, _AC, _RM, _LM2, _RAr, _bB, acc("ec", "B", ("bB", "rA"), head=("rm",))], MOD("B"), "R19 early", **_E)
case("G18", "B's head is the one before C's admission and its past holds the admission: the head must be the newest, nothing",
     [_SG, _AC, _LMa, _RA, _bB, acc("ec", "B", ("bB", "rA"), names=("lm", "ac"))] + window(signer="B"), NOMOD("B"), "R19 early (H1)", **_E)

# a third member D votes; C is admitted beside B's acceptance and then leaves or is removed
_TG = ST.found("g", "A", ("A", "B", "D"), {"moderate": ("A",)}, cosigners=("B", "D"))
_TAC = FX.admit("ac", "C", ("A", "B", "D"), ("g",))
_TRC = ST.resignation("rC", "C", "g", ("ac",))
_TRM = FX.remove("rm", "C", ("B", "D"), ("ac",))
_tb = [_b("bB", "B", "B"), _b("bD", "D", "B")]
_tacc = acc("ec", "B", ("bB", "bD", "rA"))
case("G19", "C admitted and resigns, the reader holds both, B's acceptance has neither in its past: C is not asked, B seated early",
     [_TG, _TAC, _TRC, _LMa, _RA] + _tb + [_tacc], MOD("B"), "R19 early", **_E)
case("G20", "C admitted and kept: C has no ballot, the landing is needed", [_TG, _TAC, _LMa, _RA] + _tb + [_tacc], NOMOD("B"), "R19 early", **_E)
case("G21", "C admitted and removed by a count B has not seen: B's head is older than the removal's, so for a reader holding it the "
     "acceptance is void (the roster's line rule), early or with the landing", [_TG, _TAC, _TRM, _LMa, _RA] + _tb + [_tacc] + window(signer="B"),
     NOMOD("B"), "R19 early (line)", **_E)
case("G22", "and made again naming the removal as its head, B is seated early",
     [_TG, _TAC, _TRM, _LMa, _RA] + _tb + [acc("ec", "B", ("bB", "bD", "rA"), head=("rm",), extra=("rm",))], MOD("B"), "R19 early", **_E)

PLANTS = [
    ("early_reader_unread", "early_reader_unread", "R19 the early close trusts the head and ignores a person the reader holds"),
    ("landing_any_in_past", "landing_any_in_past", "R19 a landing reached only through another row counts as named"),
    ("early_unread", "early_all_unread", "R19 early close read where not every person has a counted ballot"),
    ("close_unread", "close_unread", "R19 the ballot window's landing not asked"),
    ("window_any_signer", "window_any_signer", "R18 a held row and a landing by two members"),
    ("window_non_member", "window_non_member", "R18 a window row by a non-member"),
    ("window_instant_unread", "window_instant_unread", "R18 the window read as run"),
    ("window_wrong_election", "window_wrong_election", "R18 a window row of another election"),
    ("grace_clock_read", "grace_clock_read", "R20 a node's own clock passes a candidate over"),
    ("concurrent_landing_passes", "concurrent_landing_passes", "R20 a concurrent acceptance not counted with the landing"),
    ("grace_in_past_unread", "grace_in_past_unread", "R20 an acceptance with the landing in its past counts"),
    ("pass_over_unread", "pass_over_unread", "R20 no candidate is passed over"),
    ("grace_default_wrong", "grace_default_wrong", "R21 the grace default is not 86,400 s"),
    ("window_secs_short", "window_secs_short", "R18 the ballot window shorter than 24 h"),
    ("set_open", "set_open", "R15 a set that leaves a row out"),
    ("set_unread", "set_unread", "R15 any set"),
    ("larger_set_unread", "larger_set_unread", "R23 every valid acceptance stands"),
    ("tie_picks", "tie_picks", "R23 a tie of equal sets seats both"),
    ("standing_past_unread", ("standing_in_past_unread", "id_stated_unread", "lock_unread_election"), "R17 a standing acceptance in its past (also implied by its id and the lock)"),
]


def main():
    return FX.run(CASES, PLANTS)


if __name__ == "__main__":
    sys.exit(main())
