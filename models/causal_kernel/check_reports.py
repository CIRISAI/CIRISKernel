#!/usr/bin/env python3
"""
check_reports.py: what a report is after a moderator's withhold (CC 4.5.13; rules page REPORTS.md, R1 to R9), as moderation.report_result and
moderation.item_result read it. Each case is the item's state at one reader; every case is read in both arrival orders of its rows, and the
report's state and the item's state come from the one reading (R8).

Planted breaks (moderation.MUT), each of which must change a case's answer:
    reseat_unread            an end in the row's past counts though the key was seated again after it
    r10_no_inherit           an unvoted second report removes an item whose other report was voted on
    set_aside_answers        ballots set aside by a withhold save a later report
    keep_beats_against       a keep beside an against shows
    key_compare              keys are compared as keys, not as persons (a device's withdrawal, lay-down or recall, the reader's own device)
    only_standing_read       only a standing withhold is read: a taken-back item whose window closed with no vote is removed
    seat_end_gates           every withhold whose signer's seat ended (void ones too) gates
    late_withdrawal_keeps    a withdrawal signed after the seat's end is a keep
    release_in_past_unread   a report with the release in its past is read as answered
    answered_votes_tallied   the votes of an answered window are tallied after the release
    withdrawn_lifted_shows   a withdrawal of a lifted withhold shows the item whatever the order
    out_shows                a withhold out of force shows the item
    cannot_say_removes       "cannot say" removes the item

    python3 -I check_reports.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import moderation as M  # noqa: E402
import seat as ST  # noqa: E402
import window as WN  # noqa: E402
import check_moderation as CM  # noqa: E402

ST.LAW_LOCK[0] = "not_read"
SECS, OPENED = CM.SECS, CM.OPENED
OPEN_NOW, CLOSED_NOW = OPENED + 100, OPENED + SECS + 1
IW, flag, ILIFTED, ILAY, IACK = CM.IW, CM.flag, CM.ILIFTED, CM.ILAY, CM.IACK
REV = [False]


def report(i, names=()):
    return CK.row(i, "report", "p3", ("g", "c1") + tuple(names), of="c1", room="g")


def fw(i, signer, names=()):
    return CK.row(i, "flag_withdraw", signer, ("f1",) + tuple(names), target="f1")


def lift_after(*names):
    lf = CM.ILIFT("lf", ("o2", "o3", "o4"), "f1")
    return dict(lf, names=tuple(lf["names"]) + tuple(names))


OBJ_ROWS = ILIFTED[1:4]                              # the members' objections to f1
LAY_CONC = ST.withdraw("ld", "p1", "g", ("g",), scope="moderate")      # p1 lays `moderate` down, naming no withhold
RP, RP2 = report("rp"), report("rp2")
REPORT = ("rp", {"opened": OPENED, "vote": "none"})
NOW = {"open": OPEN_NOW, "closed": CLOSED_NOW}
# (name, rows, [(report id, its state)], now, own, vote override, want the item, want the first report's word)
CASES = [
    ("a report, the window open: shown", IW + [RP], [REPORT], "open", None, "shown", "not_answered"),
    ("a report nobody answered, the window closed, no vote: removed", IW + [RP], [REPORT], "closed", None, "removed", "not_answered"),
    ("votes against carried: gated", IW + [RP], [("rp", {"opened": OPENED, "vote": "against"})], "closed", None, "gated", "not_answered"),
    ("votes to keep carried: shown", IW + [RP], [("rp", {"opened": OPENED, "vote": "for"})], "closed", None, "shown", "not_answered"),
    ("a moderator withholds and it stands: held", IW + [flag("f1", "p1"), RP], [REPORT], "closed", None, "held", "standing"),
    ("the moderator takes it back: shown, not removed for want of votes", IW + [flag("f1", "p1"), fw("w1", "p1"), RP], [REPORT], "closed",
     None, "shown", "taken_back"),
    ("the moderator takes it back, and votes against carried: the votes of an answered window are not tallied, shown",
     IW + [flag("f1", "p1"), fw("w1", "p1"), RP], [("rp", {"opened": OPENED, "vote": "against"})], "closed", None, "shown", "taken_back"),
    ("the members lift it: gated", IW + ILIFTED + [RP], [REPORT], "closed", None, "gated", "lifted"),
    ("the members lift it, and the moderator then withdraws it (the lift in the withdrawal's past): gated",
     IW + ILIFTED + [fw("w1", "p1", ("lf",)), RP], [REPORT], "closed", None, "gated", "lifted"),
    ("the moderator withdraws it, and a lift that has the withdrawal in its past arrives: shown",
     IW + [flag("f1", "p1"), fw("w1", "p1")] + OBJ_ROWS + [lift_after("w1"), RP], [REPORT], "closed", None, "shown", "taken_back"),
    ("a withdrawal and a lift concurrent: gated", IW + [flag("f1", "p1"), fw("w1", "p1")] + OBJ_ROWS + [lift_after(), RP], [REPORT], "closed",
     None, "gated", "lifted"),
    ("it falls with the moderator's seat, no clean receipt, no votes: gated", IW + [flag("f1", "p1"), ILAY("f1"), RP], [REPORT], "closed",
     None, "gated", "out_of_force"),
    ("the same with a clean receipt by another holder: held", IW + [flag("f1", "p1"), IACK("f1"), ILAY("f1"), RP], [REPORT], "closed",
     None, "held", "standing"),
    ("it falls with the seat, and the window's votes to keep carried: shown", IW + [flag("f1", "p1"), ILAY("f1"), RP],
     [("rp", {"opened": OPENED, "vote": "for"})], "closed", None, "shown", "out_of_force"),
    ("a moderator who laid the duty down signs a withhold at a head that does not name the end: as if the row were not held (the report is removed)",
     IW + [LAY_CONC, flag("f1", "p1"), RP], [REPORT], "closed", None, "removed", "not_answered"),
    ("the same where the reader had signed a row naming that withhold before holding the end: it counts, out of force",
     IW + [LAY_CONC, flag("f1", "p1"), CK.row("rk", "ack", "p4", ("f1",), of="f1"), RP], [REPORT], "closed", "p4", "gated", "out_of_force"),
    ("a second report that has the release in its past, nobody acts: removed",
     IW + [flag("f1", "p1"), fw("w1", "p1"), RP, report("rp2", ("w1",))], [REPORT, ("rp2", {"opened": OPENED, "vote": "none"})], "closed",
     None, "removed", "taken_back"),
    ("a second report while the withhold stands: held", IW + [flag("f1", "p1"), RP, RP2], [REPORT, ("rp2", {"opened": OPENED, "vote": "none"})],
     "closed", None, "held", "standing"),
    ("a second report that does not name the release: answered", IW + [flag("f1", "p1"), fw("w1", "p1"), RP2],
     [("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown", "taken_back"),
    ("an unreported item, withheld and taken back: shown", IW + [flag("f1", "p1"), fw("w1", "p1")], [], "closed", None, "shown", "taken_back"),
    ("an unreported item, withheld and the withhold falls with the seat: shown", IW + [flag("f1", "p1"), ILAY("f1")], [], "closed", None,
     "shown", "out_of_force"),
    ("an unreported item, withheld and it stands: held", IW + [flag("f1", "p1")], [], "closed", None, "held", "standing"),
    ("a withhold signed after an undefended close answers by rows: it stands, so held (never removed)",
     IW + [RP, flag("f1", "p1", names=("rp",))], [REPORT], "closed", None, "held", "standing"),
    # a withdrawal that is no keep still ends the withhold: out of force (R6), also where another holder's receipt kept it standing
    ("a withdrawal that fails (a) (the seat's end in its past): out of force, gated", IW + [flag("f1", "p1"), ILAY("f1"), fw("w1", "p1", ("ld",)), RP],
     [REPORT], "closed", None, "gated", "out_of_force"),
    ("a withdrawal that fails (c) (concurrent with the seat's end, no reader row): out of force, gated",
     IW + [flag("f1", "p1"), ILAY("f1"), fw("w1", "p1"), RP], [REPORT], "closed", None, "gated", "out_of_force"),
    ("the same with another holder's clean receipt of the withhold: out of force still, gated",
     IW + [flag("f1", "p1"), IACK("f1"), ILAY("f1"), fw("w1", "p1"), RP], [REPORT], "closed", None, "gated", "out_of_force"),
    ("the same, the window's votes to keep carried: shown", IW + [flag("f1", "p1"), IACK("f1"), ILAY("f1"), fw("w1", "p1"), RP],
     [("rp", {"opened": OPENED, "vote": "for"})], "closed", None, "shown", "out_of_force"),
    # R10: a decision on one report of an item answers every other report of it that does not have the decision in its past
    ("R10: keep carried on one report, no vote on a concurrent second: shown", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown", "not_answered"),
    ("R10: against on one, none on the second: gated", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "against"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "gated", "not_answered"),
    ("R10: uncarried on one, none on the second: gated", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "uncarried"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "gated", "not_answered"),
    ("R10: keep on one report and against on the other, concurrent: gated", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "against"})], "closed", None, "gated", "not_answered"),
    ("R10: contested on one report, none on the second: the count answers the second too and sets no gate: shown", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "contested"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown", "not_answered"),
    ("R10: keep on one report beside a contested count on the other: shown", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "contested"})], "closed", None, "shown", "not_answered"),
    ("R10: keep on both: shown", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "for"})], "closed", None, "shown", "not_answered"),
    ("R10: the second report has the first's landing in its past, nobody acts: removed",
     IW + [RP, CK.row("rl", "rlanding", "p3", ("rp",), of="rp"), report("rp2", ("rl",))],
     [("rp", {"opened": OPENED, "vote": "for", "landing": "rl"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "removed",
     "not_answered"),
    ("R10: report, ballots, a withhold inside the window, released, then a second report naming the release, nobody acts: removed",
     IW + [flag("f1", "p1"), fw("w1", "p1"), RP, report("rp2", ("w1",))],
     [("rp", {"opened": OPENED, "vote": "against"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "removed", "taken_back"),
    ("R10: a moderator's keep on one report, none on the second: shown", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "none", "keep": True}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown",
     "not_answered"),
    ("the host cannot say: gated, never removed", IW + [RP], [REPORT], "closed", None, "gated", "cannot_say"),
    ("a report whose window's landing is in the withhold's past is not answered by it",
     IW + [RP, CK.row("rl", "rlanding", "p3", ("rp",), of="rp"), flag("f1", "p1", names=("rl",))], [REPORT], "closed", None, "removed",
     "not_answered"),
]

RECALL = ST.unseat("rc", "p2", "p1", "moderate", "g", "group", ("g",), head=("g",), policy="moderator_recall", cosigners=("p3", "p4"))
RESIGN = ST.resignation("rc", "p1", "g", "g")
for _kind, _end in (("recall", RECALL), ("resignation", RESIGN)):
    CASES += [
        ("R1 (a), %s: the end is in the withhold's past: as if not held (the report is removed)" % _kind,
         IW + [_end, flag("f1", "p1", names=("rc",)), RP], [REPORT], "closed", None, "removed", "not_answered"),
        ("R1 (b), %s: the withhold is in the end's past: it counts, out of force, gated" % _kind,
         IW + [flag("f1", "p1"), dict(_end, names=tuple(_end["names"]) + ("f1",)), RP], [REPORT], "closed", None, "gated", "out_of_force"),
        ("R1 (c), %s: the end and the withhold concurrent, no reader row: as if not held" % _kind,
         IW + [_end, flag("f1", "p1"), RP], [REPORT], "closed", None, "removed", "not_answered"),
        ("R1, %s: the same where the reader's own row took the withhold up before the end: counts, out of force" % _kind,
         IW + [_end, flag("f1", "p1"), CK.row("rk", "ack", "p4", ("f1",), of="f1"), RP], [REPORT], "closed", "p4", "gated", "out_of_force"),
    ]

# a second key of the same person (a device): p1b is p1's, p4b is p4's, each on a self roster
DEV = [ST.found("la", "p1", ("p1",), scope="self"), ST.offer("oa", "p1", ("p1b",), "self", "la", "self", ("la",)),
       ST.accept("aoa", "p1b", "oa", ("oa",)), ST.found("lb", "p4", ("p4",), scope="self"),
       ST.offer("ob", "p4", ("p4b",), "self", "lb", "self", ("lb",)), ST.accept("aob", "p4b", "ob", ("ob",)),
       ST.offer("mb1", "p1", "p1b", "member", "g", "group", ("g", "aoa"), head=("g",), policy="community_invite", cosigners=("p2", "p3", "p1b"))]
RESEAT = ST.offer("rd", "p2", "p1", "moderate", "g", "group", ("rc",), head=("rc",), policy="duty_confer", counted="duty", cosigners=("p1",))
RECALL2 = ST.unseat("rc", "p2", "p1", "moderate", "g", "group", ("g",), head=("g",), policy="moderator_recall", cosigners=("p3",))
XP3 = ST.unseat("xp3", "p2", "p3", "member", "g", "group", ("g",), head=("g",), policy="community_remove", cosigners=("p4", "p1"))
TWO = ST.found("g", "p1", ("p1", "p2", "p3", "p4", "p1b"), {"moderate": ("p1", "p2", "p1b")}, cosigners=("p2", "p3", "p4", "p1b"))
SEATS = [
    ("a counted removal of the MEMBER seat ends the duty: the withhold is in its past, out of force",
     IW + [flag("f1", "p1"), ST.unseat("rm", "p2", "p1", "member", "g", "group", ("g", "f1"), head=("g",), policy="community_remove",
                                       cosigners=("p3", "p4")), RP], [REPORT], "closed", None, "gated", "out_of_force"),
    ("a lay-down that targets a conferral's offer ends that seat: out of force",
     IW + [CM.IDT, flag("f3", "p3", heads=("dt",)), ST.withdraw("ld3", "p3", "dt", ("dt", "f3")), RP], [REPORT], "closed", None, "gated", "out_of_force"),
    ("the withhold by one device and the withdrawal by another device of the same person: taken back",
     IW + DEV + [flag("f1", "p1"), fw("w1", "p1b"), RP], [REPORT], "closed", None, "shown", "taken_back"),
    ("the withhold by one device and the member's resignation by another: the end is the person's, out of force",
     IW + DEV + [flag("f1", "p1"), ST.resignation("rs", "p1b", "g", "mb1", ("f1", "mb1")), RP], [REPORT], "closed", None, "gated", "out_of_force"),
    ("a lay-down by another device of the person, with the row that links the device in its past: the person's end, out of force",
     IW + DEV + [flag("f1", "p1"), ST.withdraw("ld", "p1b", "g", ("g", "f1", "mb1", "aoa"), scope="moderate"), RP], [REPORT], "closed", None,
     "gated", "out_of_force"),
    ("a withdrawal of a conferral's acceptance, naming the newest counted change of the room (the conferral): out of force",
     IW + [dict(CM.IDT, cosigners=("p2",)), ST.accept("ac", "p3", "dt"), flag("f3", "p3", heads=("dt",), names=("ac",)),
           ST.withdraw("ld3", "p3", "ac", ("ac", "f3", "dt")), RP], [REPORT], "closed", None, "gated", "out_of_force"),
    ("recalled, seated again, then withholds: the end is no end of a row after the re-seating: held",
     IW + [RECALL, RESEAT, flag("f1", "p1", heads=("rd",), names=("rc", "rd")), RP], [REPORT], "closed", None, "held", "standing"),
    ("recalled, a withhold from between the recall and the re-seating (the recall in its past, the seating not): answers nothing",
     IW + [RECALL, RESEAT, flag("f1", "p1", names=("rc",)), RP], [REPORT], "closed", None, "removed", "not_answered"),
    ("a recall that is void for this reader (its count is contested by a concurrent removal of a voice): the withhold stands",
     IW + [RECALL2, XP3, flag("f1", "p1", names=("rc",)), RP], [REPORT], "closed", None, "held", "standing"),
    ("a counted unseat naming one of a person's two seated keys: the withhold by the other key stands, held",
     [TWO, DEV[0], DEV[1], DEV[2], CM.IC1, flag("f1", "p1"), ST.unseat("rc", "p2", "p1b", "moderate", "g", "group", ("g", "f1"), head=("g",),
                                                                         policy="moderator_recall", cosigners=("p3", "p4")), RP], [REPORT],
     "closed", None, "held", "standing"),
    ("a recall that names another key of the moderator's person ends only that key's seat: the withhold stands, held",
     IW + DEV + [ST.unseat("rc", "p2", "p1b", "moderate", "g", "group", ("g",), head=("g",), policy="moderator_recall", cosigners=("p3", "p4")),
                 flag("f1", "p1", names=("rc",)), RP], [REPORT], "closed", None, "held", "standing"),
    ("the reader is a person: a row signed by another device of the reader's person took the withhold up before the end: counts, out of force",
     IW + DEV + [LAY_CONC, flag("f1", "p1"), CK.row("rk", "ack", "p4b", ("f1",), of="f1"), RP], [REPORT], "closed", "p4", "gated", "out_of_force"),
    ("after a recall a member reports again naming the recall, nobody acts: removed (a new matter)",
     IW + [flag("f1", "p1"), dict(RECALL, names=("g", "f1")), report("rp2", ("rc",))], [("rp2", {"opened": OPENED, "vote": "none"})], "closed",
     None, "removed", "not_answered"),
    ("the same with a new moderator's withhold: held",
     IW + [flag("f1", "p1"), dict(RECALL, names=("g", "f1")), report("rp2", ("rc",)), flag("f2", "p2")],
     [("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "held", "standing"),
]
CASES += SEATS
CANNOT = {"the host cannot say: gated, never removed"}
PLANTS = ("reseat_unread", "r10_no_inherit", "set_aside_answers", "keep_beats_against", "key_compare", "only_standing_read", "seat_end_gates", "late_withdrawal_keeps", "release_in_past_unread", "answered_votes_tallied",
          "withdrawn_lifted_shows", "out_shows", "cannot_say_removes")


def conclude(rows):
    rule = lambda r, P, past: True if r["kind"] in ("view_consent", "view_withdraw", "flag_withdraw", "report", "rlanding") else WN.rule(r, P, past)
    return CK.concluded(CK.kept(list(rows[::-1] if REV[0] else rows)), rule)


def read(case):
    name, rows, reports, now, own, _item, _word = case
    S = conclude(rows)
    item = M.item_result(S, "c1", reports, SECS, NOW[now], own, name in CANNOT)
    first = M.report_result(S, "c1", reports[0][0], reports[0][1], SECS, NOW[now], own, name in CANNOT) if reports else item
    # R8: the report's state and the item's come from the one word, so a single report always gives the item's state
    if len(reports) == 1 and first[1] != item[1]:
        return ("DISAGREE", first, item)
    return item[1], first[0]


def answers():
    return [read(c) for c in CASES]


def main():
    bad = []
    REV[0] = False
    fwd = answers()
    REV[0] = True
    try:
        if answers() != fwd:
            bad.append("ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for c, got in zip(CASES, fwd):
        if got != (c[5], c[6]):
            bad.append("%s: got %r, want %r" % (c[0], got, (c[5], c[6])))
    missed = 0
    for p in PLANTS:
        M.MUT.add(p)
        try:
            hit = [c[0] for c, g in zip(CASES, answers()) if g != (c[5], c[6])]
        finally:
            M.MUT.discard(p)
        print("  plant %-24s %s" % (p, "caught by %d cases, first: %s" % (len(hit), hit[0][:80]) if hit else "NOT CAUGHT"))
        missed += not hit
    for b in bad:
        print("DIFF", b)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(CASES), len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
