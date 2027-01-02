#!/usr/bin/env python3
"""
check_seat_end.py: the end a duty seat's own row states (CC 4.5.13, rc25/rc26): it closes by two rows, a held row that names the
seating row and a landing that names the held row, one key signing both. SEAT_END.md states each rule with its sentence.

    "The end a seat's own row states closes by the same two rows, the held row naming the seating row. That end has run when the
    held row's `asserted_at` is not before it, and no node's clock is read. Until that landing the seat stands for every row, and
    the landing is an end read at the head it names."

The seating row states the end as `expires_at`; the held row is an `ewin` with `seat` (no election), the landing an `eland`. Every
case is a hand-written answer, read in every arrival order of its rows above the first.

    python3 -I check_seat_end.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_fixtures as FX
from election_fixtures import ST, CK, R, T, F, OBJ, RULE, G5, WIN, MOD, NOMOD, window, planted  # noqa: F401

CASES = []


def case(cid, name, rows, asks, rule, **fl):
    CASES.append((cid, name, rows, asks, rule, fl))


END = 100
G = dict(G5, expires_at=END)                      # A holds `moderate` by this record, which states an end
SH = lambda at=END, signer="B", seat="g", i="sh": ST.send_held(i, signer, seat, at, names=(seat,))
SL = lambda signer="B", i="sl", held="sh", at=END + 1: ST.send_land(i, signer, held, at, names=(held,))
A_GONE = [("A", "moderate", F), ("A", "member", T)]
A_HOLDS = [("A", "moderate", T), ("A", "member", T)]

# 1. the landing closes the end
case("S01", "a member's held row at the stated end and its landing: the duty seat ends, the member seat stands", [G, SH(), SL()], A_GONE, "R1, R2")
case("S02", "the held row later than the end closes it as well", [G, SH(at=END + 500), SL()], A_GONE, "R2")
case("S03", "an end passed and no row closes it: the seat stands for every row", [dict(G5, expires_at=1, asserted_at=2_000_000)], A_HOLDS, "R3")
case("S04", "a held row and no landing: the seat stands", [G, SH()], A_HOLDS, "R3")
case("S05", "a landing whose held row is not held waits: the seat stands", [G, SL()], A_HOLDS, "R3")
# 2. when the end has run
case("S06", "a held row one instant before the end closes nothing", [G, SH(at=END - 1), SL()], A_HOLDS, "R2")
case("S07", "a held row that states no instant closes nothing", [G, SH(at=None), SL()], A_HOLDS, "R2")
case("S08", "a seating row that states no end is closed by nothing", [G5, SH(), SL()], A_HOLDS, "R2")
# 3. who signs
case("S09", "the landing signed by another member than the held row's closes nothing", [G, SH(), SL(signer="C")], A_HOLDS, "R4")
case("S10", "a key that is no member signs both rows: nothing closes", [G, SH(signer="Z"), SL(signer="Z")], A_HOLDS, "R4")
# 3b. the same key signs both rows (answer 3 of the Constitution session, 2027-01-01, CIRISConstitution#338): B's roster with a second key Bb
_LOCK = ST.LAW_LOCK[0]
import check_key_person as KP  # noqa: E402
ST.LAW_LOCK[0] = _LOCK          # (check_key_person states the lock not read once at its top; these worlds read it as they were)
SB = KP.found("SB", "B")
ABB = KP.add("aBb", "SB", "Bb", ("B",), ("SB",))
G3 = dict(ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C")), expires_at=END)
D = lambda hs, ls: [G3, SB, ABB, ST.send_held("sh", hs, "g", END, names=("g", "aBb")), ST.send_land("sl", ls, "sh", END + 1, names=("sh",))]
case("S17", "a person's other key lands the row its first key held: nothing closes", D("B", "Bb"), A_HOLDS, "R4")
case("S18", "any live key of a member signs the held row, and the same key its landing: the seat closes", D("Bb", "Bb"), A_GONE, "R4")
# 4. which seat
CB = ST.offer("cb", "A", "B", "moderate", OBJ, "self", ("g",), expires_at=END)         # A's own conferral of the duty to B, stating an end
AB = ST.accept("ab", "B", "cb")
case("S11", "a conferral states the end: the landing closes B's seat and leaves A's", [G5, CB, AB, SH(seat="cb"), SL()],
     [("B", "moderate", F), ("A", "moderate", T), ("B", "member", T)], "R5")
case("S12", "the same landing before B's seat has an end stated: both stand", [G5, dict(CB, expires_at=None), AB, SH(seat="cb"), SL()],
     [("B", "moderate", T), ("A", "moderate", T)], "R2")
# 5. the lock and the election read that end
ADM = lambda cites: FX.admit("ax", "X", ("A", "B", "C"), ("g",), cites=cites)
case("S13", "the only holder's seat is closed; an admission with the landing in its past concludes nothing (the lock)",
     [G, SH(), SL(), ADM(("sl",))], [("X", "member", F)], "R6")
case("S14", "an admission concurrent with the landing has the holder in its past: it concludes", [G, SH(), SL(), ADM(())], [("X", "member", T)], "R6")
_ends = ("sl",)
_b = [FX.ballot(b["id"], b["signer"], b["ranking"], names=_ends) for b in FX.H5[1:]]
_ctl = [FX.ballot(b["id"], b["signer"], b["ranking"], names=("g",)) for b in FX.H5[1:]]
case("S15", "an election seats C where the closed seat's landing is in its past", [G, SH(), SL()] + _b +
     [FX.accept("ec", "C", tuple(b["id"] for b in _b), names=_ends)] + window(), MOD("C"), "R6")
case("S16", "the same acceptance with the landing beside it, not in its past: the room is not locked, nobody is seated",
     [G, SH(), SL()] + _ctl + [FX.accept("ec", "C", tuple(b["id"] for b in _ctl), names=("g",))] + window(), NOMOD("C"), "R6")

PLANTS = [
    ("seat_end_unread", "seat_end_unread", "R1: a landing closes nothing"),
    ("seat_end_any_signer", "seat_end_any_signer", "R4: held row and landing by one key"),
    ("seat_end_non_member", "seat_end_non_member", "R4: a member signs"),
    ("seat_end_instant_unread", "seat_end_instant_unread", "R2: the end has run"),
    ("seat_end_before_unread", "seat_end_before_unread", "R2: not before the end"),
    ("seat_end_shortcut_unread", "seat_end_shortcut_unread", "R6: the lock's shortcut sees the landing"),
]
NOT_HERE = {}


def extras():
    """What the host is told (election_now's cites name the landing; lock_since names it), each a plant of its own."""
    bad = []

    def world(rows, plant=None):
        with planted(plant):
            ST.forget_memos()
            return CK.concluded(CK.kept(list(rows)), RULE)
    rows = [G, SH(), SL()]
    for plant, want in ((None, True), ("seat_end_unnamed", False)):
        S = world(rows, plant)
        with planted(plant):
            ST.forget_memos()
            kind, d = ST.election_now(S, "g")
        got = kind == "open" and "sl" in d["cites"]
        if got != want: bad.append("election_now cites the landing: %s with plant %s, expected %s" % (got, plant, want))
    for plant, want in ((None, ("ends", ("sl",))), ("seat_end_lock_since_unread", ("founding",))):
        S = world(rows, plant)
        with planted(plant):
            ST.forget_memos()
            got = ST.lock_since(list(S.Cs), lambda a, b: a in S.anc[b], "g")
        if got != want: bad.append("lock_since: %s with plant %s, expected %s" % (got, plant, want))
    print("host answers:", "ok, 4 answers (2 plants)" if not bad else "; ".join(bad))
    return 1 if bad else 0


def main():
    return FX.run(CASES, PLANTS, (), None, NOT_HERE) or extras()


if __name__ == "__main__":
    sys.exit(main())
