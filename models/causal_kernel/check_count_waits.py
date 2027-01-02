#!/usr/bin/env python3
"""
check_count_waits.py: count_waits.py against COUNT_WAITS.md (CIRISKernel#250). The scene: C reports the item c1 in the room g (held rows of the model: the room,
the item, the report, the devices' lists). A moderator's withhold or approve-to-keep, or a member's ballot, answers the report and names a row behind its own
head (`h9`) that the reader does not hold: it is held and does not conclude. Four rows (A is a moderator, B a member; each has a device on its list):

    A's withhold, A's approve-to-keep   signed by A's device (`p1b`)
    B's ballot under the device's own name (`p4b`), B's ballot under B's name (`p4`)

each with the device on the list and with it removed beside the row (the removal is held and is not in the row's past), the row naming the row that seats the device or
naming none of them. The answers are read under each candidate reading of "its signer would be a voice" (`past`, `ever`, and `none`, which is today's), and the state the report
reads is shown today (`M.report_result` over the kept rows) and with the new function.

    python3 -I check_count_waits.py      exit 1 on any difference; the table of cases is printed
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import check_acts_by_person as AP  # noqa: E402
import check_moderation as CM  # noqa: E402
import check_reports as CR  # noqa: E402
import count_waits as CW  # noqa: E402
import moderation as M  # noqa: E402
import seat as ST  # noqa: E402

SECS, OPENED = CR.SECS, CR.OPENED
CLOSED_NOW = OPENED + SECS + 1
ROOM = "g"
REPORT_ST = {"opened": OPENED, "vote": "none"}

# the room g (p1, p2 moderators; p3 posted c1; p4 a member), the lists of p1 and p4 with one device each (p1b, p4b) and a second key (p1c, p4c) that can evict it
A1B = AP.add("a1b", "S1", "p1b", ("p1",), ("S1",))
A1C = AP.add("a1c", "S1", "p1c", ("p1", "p1b"), ("a1b",))
A4B = AP.add("a4b", "S4", "p4b", ("p4",), ("S4",))
A4C = AP.add("a4c", "S4", "p4c", ("p4", "p4b"), ("a4b",))
E1B = AP.evict("e1b", "S1", "p1b", ("p1", "p1c"), ("a1c",))
E4B = AP.evict("e4b", "S4", "p4b", ("p4", "p4c"), ("a4c",))
BASE = CM.IW + [AP.SP[1], AP.SP[4], A1B, A1C, A4B, A4C, CR.report("rp")]
SEATS = {"p1b": "a1b", "p4b": "a4b"}                                  # the row that seats each device


def held(i, kind, signer, names=(), **kw):
    """A held row that waits: it names the report, the item and a row behind its own head (`h9`, not held)."""
    return CK.row(i, kind, signer, ("h9", "c1", "rp") + tuple(names), obj=ROOM, head=("h9",), of="c1", **kw)


def rows_of(who, signer, removed, names_seat):
    kind = {"A's withhold": "content_class:harm", "A's approve-to-keep": "approve_keep", "B's ballot": "ballot"}[who]
    seat = (SEATS[signer],) if names_seat and signer in SEATS else ()
    rows = BASE + [held("w1", kind, signer, seat)]
    if removed:
        rows.append(E1B if signer == "p1b" else E4B)
    return rows


def scene(rows):
    """arrive in the order given; (S, [(row, lacks)] of the held rows that were not kept)."""
    S = CK.arrive(rows, AP.RULE)
    waiting = [(r, S.waiting[r["id"]]) for r in rows if r["id"] in S.waiting]
    return S, waiting


def answer(rows, reading, end="gone", closed=False, targets=("rp", "c1")):
    S, waiting = scene(rows)
    return CW.waits_for(S, waiting, targets, ROOM, "g", reading, end, closed)


def state(rows, waits):
    S, _ = scene(rows)
    return CW.report_while_waiting(S, "c1", ROOM, "rp", REPORT_ST, SECS, CLOSED_NOW, waits)


SIGNERS = [("A's withhold", "p1b", "A's withhold, the device's own name"), ("A's approve-to-keep", "p1b", "A's approve-to-keep, the device's own name"),
           ("B's ballot", "p4b", "B's ballot under the device's own name"), ("B's ballot", "p4", "B's ballot under B's name")]
CASES = []     # (name, rows, want under "past", want under "ever", want under "none")
for who, signer, label in SIGNERS:
    for removed in (False, True):
        for seat in (False, True):
            nm = "%s, device %s, the row %s" % (label, "removed" if removed else "on the list", "naming the row that seats it" if seat else "naming none")
            rows = rows_of(who, signer, removed, seat)
            # the wants: `ever` waits for any device that was ever listed, and for a person's own key; `past` needs the listing in the row's own past, or the person's own key
            person = signer in ("p1", "p2", "p3", "p4")
            ever = ["w1"]
            past = ["w1"] if (person or seat) else []
            CASES.append((nm, rows, past, ever, []))
# a stranger, the named row arriving, the named row withdrawn, a row that names no target, a row that lacks more than its head
STR = held("w1", "ballot", "zz")
CASES += [
    ("a stranger's held row: a key no held list names is no voice, the count does not wait", BASE + [STR], [], [], []),
    ("a row that names no target of the count is not waited for", BASE + [CK.row("w1", "ballot", "p4", ("h9", "g"), obj=ROOM, head=("h9",), of="c1x")], [], [], []),
    ("a row that also lacks a row of no head is not waited for", BASE + [CK.row("w1", "ballot", "p4", ("h9", "x7", "c1", "rp"), obj=ROOM, head=("h9",), of="c1")], [], [], []),
    ("the named row withdrawn: the wait ends", BASE + [held("w1", "ballot", "p4"), CK.row("wd9", "withdraw", "p4", ("g",), target="h9")], [], [], []),
    ("the named row arrives: the row is kept, nothing is waited for", BASE + [CK.row("h9", "post", "p1", ("g",), room=ROOM), held("w1", "ballot", "p4")], [], [], []),
]
PLANTS = ("target_unread", "head_unread", "stranger_waited", "ever_reads_live", "past_reads_all", "gone_unread", "state_removes")


def check():
    bad = []
    for nm, rows, past, ever, none in CASES:
        for reading, want in (("past", past), ("ever", ever), ("none", none)):
            got = answer(rows, reading)
            if got != want:
                bad.append("%s [%s]: got %s, want %s" % (nm, reading, got, want))
    # the window reading: a closed count goes on; the state while the count waits is never removed
    rows = rows_of("B's ballot", "p4", False, False)
    if answer(rows, "ever", "window", True) != []:
        bad.append("window end: a closed window still waits")
    if answer(rows, "ever", "never", True) != ["w1"]:
        bad.append("never end: the wait ended")
    waits = answer(rows, "ever")
    if state(rows, waits) != ("waits", "gated"):
        bad.append("state while the count waits: %s" % (state(rows, waits),))
    if state(rows, []) != ("not_answered", "removed"):
        bad.append("state with no wait (today): %s" % (state(rows, []),))
    return bad


def answers():
    out = [answer(rows, r) for _n, rows, *_ in CASES for r in ("past", "ever", "none")]
    rows = rows_of("B's ballot", "p4", False, False)
    out.append(state(rows, answer(rows, "ever")))
    return out


def table():
    print("%-92s %-5s %-5s %s" % ("case", "past", "ever", "today"))
    for nm, rows, *_ in CASES:
        w = {r: answer(rows, r) for r in ("past", "ever", "none")}
        print("%-92s %-5s %-5s %s" % (nm[:92], "wait" if w["past"] else "go", "wait" if w["ever"] else "go", "go (removed)"))


def main():
    bad = check()
    for b in bad:
        print("FAIL", b)
    base = answers()
    caught = 0
    for p in PLANTS:
        CW.MUT.add(p)
        try:
            if answers() != base or check():
                caught += 1
            else:
                print("planted break not caught:", p)
        finally:
            CW.MUT.discard(p)
    table()
    ok = not bad and caught == len(PLANTS)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if ok else "FAIL", len(CASES), caught, len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
