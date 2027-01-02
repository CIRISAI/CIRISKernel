#!/usr/bin/env python3
"""
check_lock_windows.py: the lock reads a window's two rows (CC 4.5.13, data/lock_table.tsv `window:{state}`): "the ballot window and a
candidate's grace=exempt; the members' fallback on a report=exempt; any other window of the room=stopped". An invitation proposed
before the room locked does not land after it. LOCK_WINDOWS.md states each rule with its sentence. Issue 187 of the kernel.

    "Every other row placed in the room is reached. One that changes who is seated, the record or a duty, and has the lock in its causal
    past, concludes nothing, reason `community_locked`. That covers an invitation, its acceptance, a removal, a conferral, an act under a
    duty and the opening of a poll. An invitation stopped so does not land after the seating, and is proposed again."
    "What the members' vote concludes takes effect while the room is locked."
    "An item a holder quarantined stays held, and its release waits for a holder."

Every case is a hand-written answer, read in every arrival order of its rows above the first.

    python3 -I check_lock_windows.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import election_fixtures as FX
from election_fixtures import ST, CK, T, F, OBJ, planted  # noqa: F401
import window as WN  # noqa: E402

FX.RULE = lambda r, P, past: WN.rule(r, P, past)          # the window rows conclude by the window layer's rule over the seat rule

CASES = []


def case(cid, name, rows, asks, rule, **fl):
    CASES.append((cid, name, rows, asks, rule, fl))


G = ST.found("g", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1",), "slash": ("p1",)}, cosigners=("p2", "p3", "p4"))
LM = ST.withdraw("lm", "p1", "g", ("g",), scope="moderate")        # the laying down of `moderate`
LS = ST.withdraw("ls", "p1", "g", ("g",), scope="slash")           # and of `slash`: no duty holder is left
W = 172800


def named(row, names):
    """`row` naming `names` beside what it names."""
    return dict(row, names=tuple(row["names"]) + tuple(n for n in names if n not in row["names"]))


# the windows the lock stops (answer 5): default_content, default_standing, default_irreversible, community_invite. A member lands them and they change who is
# seated or the record. `default_content@active@3` is the table of default_content with a stated count of three: three approvals land it at once.
DC = WN.opener("p", "p2", "default_content@active@3", OBJ, ("g",))
DA = [WN.answer("a%d" % i, "p%d" % i, "p", "approve") for i in (2, 3, 4)]
HELD = lambda names=(): named(WN.receipt("r", "p2", "p", 0), names)
LAND = lambda names=(): named(WN.landing("L", "p2", "p", "r", "landed", W, ("a2", "a3", "a4")), names)

# 1. the four windows are stopped
case("W01", "a room with a holder: the held row and the landing of a default_content window conclude",
     [G, DC, HELD(), *DA, LAND()], [("r", "concludes", T), ("L", "concludes", T)], "R1")
case("W02", "the window opened and held before the lock; its landing after: stopped (what was proposed does not land after the seating)",
     [G, DC, HELD(), *DA, LM, LS, LAND(("lm", "ls"))], [("r", "concludes", T), ("L", "concludes", F)], "R1")
case("W03", "the held row signed after the lock: stopped", [G, LM, LS, DC, HELD(("lm", "ls"))], [("r", "concludes", F)], "R1")
case("W04", "a landing concurrent with the lay-downs has a holder in its past: it concludes",
     [G, DC, HELD(), *DA, LM, LS, LAND()], [("L", "concludes", T)], "R1")
case("W05", "one duty holder's duty seat remains (the room is not locked): the landing concludes",
     [G, DC, HELD(), *DA, LM, LAND(("lm",))], [("L", "concludes", T)], "R1")
# the members' check on a holder's act (`moderation_overturn`) takes effect in a locked room (answer 4): two objections of four members lift the act
QW = ST.R("qw", "quarantine:withhold", "p1", ("g",), obj=OBJ, head=("g",), window="moderation_overturn", target="p3")
O2, O3 = WN.answer("o2", "p2", "qw", "object"), WN.answer("o3", "p3", "qw", "object")
CHELD = lambda names=(): named(WN.receipt("r", "p2", "qw", 0), names)
CLAND = lambda names=(): named(WN.landing("L", "p2", "qw", "r", "lifted", W, ("o2", "o3")), names)
case("W11", "the members' check on a holder's act: its landing after the lock concludes (the cell was wrong, answer 4)",
     [G, QW, CHELD(), O2, O3, LM, LS, CLAND(("lm", "ls"))], [("r", "concludes", T), ("L", "concludes", T)], "R2")
case("W12", "the members' check: its held row after the lock concludes", [G, QW, LM, LS, CHELD(("lm", "ls"))], [("r", "concludes", T)], "R2")
# 2. the members' fallback on a report is exempt
FB = WN.opener("p", "p2", "moderation_fallback", OBJ, ("g",), names=("lm", "ls"))
FBH = lambda names=(): named(WN.receipt("r", "p2", "p", 0), names)
FBL = lambda names=(): named(WN.landing("L", "p2", "p", "r", "lapsed", W), names)
case("W06", "the members' fallback: its landing after the lock concludes (what the members' vote concludes takes effect)",
     [G, LM, LS, FB, FBH(), FBL(("lm", "ls"))], [("L", "concludes", T)], "R2")
case("W07", "the members' fallback: its held row after the lock concludes", [G, LM, LS, FB, FBH(("lm", "ls"))], [("r", "concludes", T)], "R2")
# 3. the election's ballot window and grace are exempt
case("W08", "a ballot window of an election: its rows conclude in the locked room",
     [G, LM, LS, ST.ewin_held("eh", "p2", ("election", "g", ("g",)), 0, None, ("g", "lm", "ls")),
      ST.ewin_land("el", "p2", "eh", W, ("g", "lm", "ls"), eid=("election", "g", ("g",)))],
     [("eh", "concludes", T), ("el", "concludes", T)], "R3")
case("W13", "a candidate's grace of an election: its rows conclude in the locked room",
     [G, LM, LS, ST.ewin_held("eh", "p2", ("election", "g", ("g",)), 0, "p3", ("g", "lm", "ls")),
      ST.ewin_land("el", "p2", "eh", W, ("g", "lm", "ls"), eid=("election", "g", ("g",)))],
     [("eh", "concludes", T), ("el", "concludes", T)], "R3")
# 4. the window of a seat's end is another window
case("W09", "the held row of a seat's end, signed after the lock, concludes (a room with a standing seat is not locked)",
     [G, LM, LS, ST.send_held("sh", "p2", "g", 1, names=("g", "lm", "ls"))], [("sh", "concludes", T)], "R3")
case("W10", "the landing of a seat's end, after the lock, concludes",
     [G, ST.send_held("sh", "p2", "g", 1, names=("g",)), LM, LS, ST.send_land("sl", "p2", "sh", 2, names=("sh", "lm", "ls"))],
     [("sh", "concludes", T), ("sl", "concludes", T)], "R3")
# 5. an item a holder quarantined stays held: its release waits for a holder
QR = lambda names: ST.R("qr", "quarantine:release", "p1", ("qw",) + tuple(names), obj=OBJ, head=("g",), window="moderation_overturn",
                        target="qw")
case("Q01", "the holder releases its own withhold while it still holds: the release concludes", [G, QW, QR(())],
     [("qw", "concludes", T), ("qr", "concludes", T)], "R4")
case("Q02", "the former holder's release with the lay-downs in its past: concludes nothing, the withhold stays",
     [G, QW, LM, LS, QR(("lm", "ls"))], [("qw", "concludes", T), ("qr", "concludes", F)], "R4")

PLANTS = [
    ("lock_window_all_exempt", "lock_window_all_exempt", "R1: the four windows are stopped"),
    ("lock_fallback_stopped", "lock_fallback_stopped", "R2: the members' fallback is exempt"),
    ("lock_election_window_stopped", "lock_election_window_stopped", "R3: the ballot window and the grace are exempt"),
    ("lock_seat_end_window_stopped", "lock_seat_end_window_stopped", "R3: the end a seat's row states goes on"),
    ("lock_check_stopped", "lock_check_stopped", "R2: the members' check takes effect"),
    ("lock_every_window_stopped", "lock_every_window_stopped", "R1: only the four windows are stopped"),
]
NOT_HERE = {}


def main():
    return FX.run(CASES, PLANTS, (), None, NOT_HERE)


if __name__ == "__main__":
    sys.exit(main())
