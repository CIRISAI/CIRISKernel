#!/usr/bin/env python3
"""
check_reports.py: what a report is after a moderator's withhold (CC 4.5.13; rules page REPORTS.md, R1 to R9), as moderation.report_result and
moderation.item_result read it. Each case is the item's state at one reader; every case is read in both arrival orders of its rows, and the
report's state and the item's state come from the one reading (R8).

Planted breaks (moderation.MUT), each of which must change a case's answer:
    fallen_before_kept       a withhold that fell goes before one its signer took back
    item_withhold_unread     a withhold that answers no report (signed after the votes landed) does not hold the item
    fallen_votes_unread      after a withhold fell, each report reads its own votes alone
    out_keep_unread          another moderator's keep is not read after a withhold fell
    keep_as_act_in_force     a keep falls with its signer's seat, as a withhold does
    reseat_unread            an end in the row's past counts though the key was seated again after it
    r10_no_inherit           an unvoted second report removes an item whose other report was voted on
    set_aside_answers        ballots set aside by a withhold save a later report
    keep_beats_against       a keep beside an against shows
    key_compare              keys are compared as keys, not as persons (a device's withdrawal, lay-down or recall, the reader's own device)
    st:seated_agent_speaks   (seat.py's) a device the room has seated as an agent acts there as the person whose list names it
    only_standing_read       only a standing withhold is read: a taken-back item whose window closed with no vote is removed
    seat_end_gates           every withhold whose signer's seat ended (void ones too) gates
    late_withdrawal_keeps    a withdrawal signed after the seat's end is a keep
    release_in_past_unread   a report with the release in its past is read as answered
    answered_votes_tallied   the votes of an answered window are tallied after the release
    release_order_any_withdrawal   a withdrawal that does not count puts an objection after the release (#180)
    removal_window_unread    an item removed for an undefended report names no window (#188)
    keeps_first_only         only the first of a report's keeps is read (#179)
    landings_first_only      only the first of a count's landings is read (#179)
    report_opener_unread     a report whose opener does not count is read as held (#178)
    item_room_unread         a withhold or a keep placed in another room than the item's counts (#177)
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
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import window as WN  # noqa: E402
import check_moderation as CM  # noqa: E402

SECS, OPENED = CM.SECS, CM.OPENED
OPEN_NOW, CLOSED_NOW = OPENED + 100, OPENED + SECS + 1
IW, flag, ILIFTED, ILAY, IACK = CM.IW, CM.flag, CM.ILIFTED, CM.ILAY, CM.IACK
REV = [False]
ROOM = "g"                                   # the room the item `c1` is placed in: the host hands it in, it is never read as "the same"


def report(i, names=()):
    return CK.row(i, "report", "p3", ("g", "c1") + tuple(names), of="c1", room="g")


def fw(i, signer, names=()):
    return CK.row(i, "flag_withdraw", signer, ("f1",) + tuple(names), target="f1")


def lift_after(*names):
    lf = CM.ILIFT("lf", ("o2", "o3", "o4"), "f1")
    return dict(lf, names=tuple(lf["names"]) + tuple(names))


# a second room, whose moderators p1 and p2 are the same people: a duty holder acts for the room the duty is in (#177)
IH = ST.found("h", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1", "p2")}, cosigners=("p2", "p3", "p4"))
FH = lambda i="f1", signer="p1": dict(flag(i, signer, heads=("h",)), obj="h")            # a withhold of the item, placed in room h
KH = lambda i="k1", by="p1": dict(flag(i, by, heads=("h",)), obj="h", kind="approve_keep")  # an approve-to-keep, placed in room h

OBJ_ROWS = ILIFTED[1:4]                              # the members' objections to f1
LAY_CONC = ST.withdraw("ld", "p1", "g", ("g",), scope="moderate")      # p1 lays `moderate` down, naming no withhold
RO = lambda i, signer, names=(): WN.opener(i, signer, "moderation_fallback", "g", ("g",), names=names)    # a report read by window.rule: its opener must be a member
RP, RP2 = report("rp"), report("rp2")
RL = CK.row("rl", "rlanding", "p3", ("rp",), of="rp")                              # the row where the ballots of `rp` landed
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
     [("rp", {"opened": OPENED, "vote": "for", "landings": ["rl"]}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "removed",
     "not_answered"),
    ("R10: report, ballots, a withhold inside the window, released, then a second report naming the release, nobody acts: removed",
     IW + [flag("f1", "p1"), fw("w1", "p1"), RP, report("rp2", ("w1",))],
     [("rp", {"opened": OPENED, "vote": "against"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "removed", "taken_back"),
    ("R10: a moderator's keep on one report, none on the second: shown", IW + [RP, RP2],
     [("rp", {"opened": OPENED, "vote": "none", "keep": True}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown",
     "not_answered"),
    # R12: a withhold signed after a report's votes landed answers no report of that window, and still holds the item
    ("votes to keep landed, then a moderator withholds, naming the landing: held while it stands", IW + [RP, RL, flag("f1", "p1", names=("rl",))],
     [("rp", {"opened": OPENED, "vote": "for", "landings": ["rl"]})], "closed", None, "held", "not_answered"),
    ("votes against landed, then a withhold that names the landing: held", IW + [RP, RL, flag("f1", "p1", names=("rl",))],
     [("rp", {"opened": OPENED, "vote": "against", "landings": ["rl"]})], "closed", None, "held", "not_answered"),
    ("the same withhold lifted by the members: gated, never plain again", IW + [RP, RL, flag("f1", "p1", names=("rl",))] + OBJ_ROWS + [lift_after()],
     [("rp", {"opened": OPENED, "vote": "for", "landings": ["rl"]})], "closed", None, "gated", "not_answered"),
    ("the same withhold taken back: the members' count before it decides, kept: shown",
     IW + [RP, RL, flag("f1", "p1", names=("rl",)), fw("w1", "p1")], [("rp", {"opened": OPENED, "vote": "for", "landings": ["rl"]})], "closed", None,
     "shown", "not_answered"),
    ("the same, the count went against: the withdrawal keeps only what the withhold answered: gated",
     IW + [RP, RL, flag("f1", "p1", names=("rl",)), fw("w1", "p1")], [("rp", {"opened": OPENED, "vote": "against", "landings": ["rl"]})], "closed", None,
     "gated", "not_answered"),
    ("two withholds, one taken back and one fallen with its signer's seat: the withdrawal is a moderator's keep, shown",
     IW + [flag("f1", "p1"), ILAY("f1"), flag("f2", "p2"), CK.row("w2", "flag_withdraw", "p2", ("f2",), target="f2"), RP],
     [("rp", {"opened": OPENED, "vote": "against"})], "closed", None, "shown", "taken_back"),
    ("two withholds, one taken back and one lifted by the members: gated",
     IW + ILIFTED + [flag("f2", "p2"), CK.row("w2", "flag_withdraw", "p2", ("f2",), target="f2"), RP], [REPORT], "closed", None, "gated", "lifted"),
    # R6 with R10: a fallen withhold gives every count of the item back
    ("fallen, a vote to keep on one report and none on the second: shown", IW + [flag("f1", "p1"), ILAY("f1"), RP, RP2],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown", "out_of_force"),
    ("fallen, a vote to keep on one and against on the second: gated", IW + [flag("f1", "p1"), ILAY("f1"), RP, RP2],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "against"})], "closed", None, "gated", "out_of_force"),
    ("fallen, a vote to keep on one and a contested count on the second: shown", IW + [flag("f1", "p1"), ILAY("f1"), RP, RP2],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "contested"})], "closed", None, "shown", "out_of_force"),
    ("fallen, a contested count alone: no count kept it, gated", IW + [flag("f1", "p1"), ILAY("f1"), RP],
     [("rp", {"opened": OPENED, "vote": "contested"})], "closed", None, "gated", "out_of_force"),
    ("fallen, and a later report that names the seat's end: the count that kept the item answers it, not removed",
     IW + [flag("f1", "p1"), ILAY("f1"), RP, report("rp2", ("ld",))],
     [("rp", {"opened": OPENED, "vote": "for"}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown", "out_of_force"),
    ("fallen, another moderator's approve-to-keep counts: shown", IW + [flag("f1", "p1"), ILAY("f1"), RP],
     [("rp", {"opened": OPENED, "vote": "none", "keep": True})], "closed", None, "shown", "out_of_force"),
    ("taken back, a keep by another moderator on the first report, a second report that names the release and not the keep: the keep answers it, shown",
     IW + [flag("f1", "p1"), fw("w1", "p1"), RP, report("rp2", ("w1",))],
     [("rp", {"opened": OPENED, "vote": "none", "keep": True}), ("rp2", {"opened": OPENED, "vote": "none"})], "closed", None, "shown", "taken_back"),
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
# the room's count admits p1's device p1b as an agent
AGB = ST.offer("agb", "p1", "p1b", "agent", "g", "group", ("g", "aoa"), head=("g",), policy="community_invite", cosigners=("p2", "p3", "p1b"))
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
    # a key the room has seated as a machine signs there as itself (KEY_KIND.md 5b): no act of the person whose list names it
    ("the same where the room's count has seated that device as an agent: its withdrawal is no act of the moderator, so the withhold stands: held",
     IW + DEV[:6] + [AGB, flag("f1", "p1"), fw("w1", "p1b"), RP], [REPORT], "closed", None, "held", "standing"),
    ("and the moderator still takes it back under their own key: shown",
     IW + DEV[:6] + [AGB, flag("f1", "p1"), fw("w1", "p1"), RP], [REPORT], "closed", None, "shown", "taken_back"),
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
# a person who holds the seat by one key and acts from another device: a lay-down is the person's from any device, a recall names the key that holds
# the seat, and the act stands on that key's seat
LAYB = lambda past=(): ST.withdraw("ld", "p1b", "g", ("g", "mb1", "aoa") + past, scope="moderate")
RCB = lambda past=(): ST.unseat("rc", "p2", "p1", "moderate", "g", "group", ("mb1",) + past, head=("mb1",), policy="moderator_recall",
                                cosigners=("p3", "p4"))
FB = lambda names=(): flag("f1", "p1b", heads=("mb1",), names=("mb1",) + names)
NEW = [("rp2", {"opened": OPENED, "vote": "none"})]
SEATS += [
    ("laid down from another device, the withhold concurrent with it: as if not held", IW + DEV + [LAYB(), flag("f1", "p1"), RP], [REPORT], "closed",
     None, "removed", "not_answered"),
    ("laid down from another device, a report that names the lay-down: a new matter, removed",
     IW + DEV + [flag("f1", "p1"), LAYB(("f1",)), report("rp2", ("ld",))], NEW, "closed", None, "removed", "not_answered"),
    ("laid down from another device, the moderator then withdraws the withhold: no keep, gated",
     IW + DEV + [flag("f1", "p1"), LAYB(("f1",)), fw("w1", "p1", ("ld",)), RP], [REPORT], "closed", None, "gated", "out_of_force"),
    ("withheld from another device than the one that holds the seat: held", IW + DEV + [FB(), RP], [REPORT], "closed", None, "held", "standing"),
    ("the same, then a recall that names the key that holds the seat: out of force, gated", IW + DEV + [FB(), RCB(("f1",)), RP], [REPORT],
     "closed", None, "gated", "out_of_force"),
    ("the same, and a report that names the recall: a new matter, removed", IW + DEV + [FB(), RCB(("f1",)), report("rp2", ("rc",))], NEW,
     "closed", None, "removed", "not_answered"),
    ("the same, the recall concurrent: as if not held", IW + DEV + [FB(), RCB(), RP], [REPORT], "closed", None, "removed", "not_answered"),
    ("a person with two seated keys lays down once, the withhold by the other key concurrent: the person's end, as if not held",
     [TWO, DEV[0], DEV[1], DEV[2], CM.IC1, flag("f1", "p1b"), ST.withdraw("ld", "p1", "g", ("g", "aoa"), scope="moderate"), RP], [REPORT], "closed",
     None, "removed", "not_answered"),
    ("a keep beside votes against, and a report that has the keep and not the votes in its past: the votes answer it, gated",
     IW + [RP, RL, dict(flag("k1", "p2", names=("rp",)), kind="approve_keep"), report("rp2", ("k1",))],
     [("rp2", {"opened": OPENED, "vote": "none"}), ("rp", {"opened": OPENED, "vote": "against", "keep": True, "keep_rows": ["k1"], "landings": ["rl"]})],
     "closed", None, "gated", "not_answered"),
]
CASES += SEATS
CASES += [
    ("#178: a report opened by one who is no member is as if not held: nothing is removed, the item is shown", IW + [RO("rq", "p5")],
     [("rq", {"opened": OPENED, "vote": "none"})], "closed", None, "shown", "not_answered"),
    ("#178: the same where a member's report stands beside it, undefended: removed by that one", IW + [RO("rq", "p5"), RP],
     [("rq", {"opened": OPENED, "vote": "none"}), REPORT], "closed", None, "removed", "not_answered"),
    ("#178: a report opened by a member, nobody answers: removed", IW + [RO("rq", "p3")], [("rq", {"opened": OPENED, "vote": "none"})], "closed",
     None, "removed", "not_answered"),
    ("#178: a non-member's report whose votes went against: the votes are no count, shown", IW + [RO("rq", "p5")],
     [("rq", {"opened": OPENED, "vote": "against"})], "closed", None, "shown", "not_answered"),
    ("#177: a withhold signed by a moderator of another room, placed there, names the item of this room: it counts for nothing (the report is removed)",
     IW + [IH, FH(), RP], [REPORT], "closed", None, "removed", "not_answered"),
    ("#177: the same beside a withhold of the item's own room: that one holds", IW + [IH, FH("f2"), flag("f1", "p1"), RP], [REPORT], "closed", None,
     "held", "standing"),
    ("#177: an unreported item, a withhold of another room: shown", IW + [IH, FH()], [], "closed", None, "shown", "not_answered"),
]

KEEP = lambda i="k1", by="p1", names=(): dict(flag(i, by, names=names), kind="approve_keep")
RECEIPT = CK.row("rk", "ack", "p4", ("k1",), of="k1")
# R11: does a moderator's approve-to-keep count? (name, rows, reader, want)
KEEPS = [
    ("a moderator's keep", IW + [KEEP()], None, True),
    ("a keep by a member who is no moderator", IW + [KEEP(by="p3")], None, False),
    ("#177: a keep of another room than the item's, its signer a moderator there: it does not count", IW + [IH, KH()], None, False),
    ("#177: the same keep where the item is that room's: it counts", IW + [IH, KH()], None, True, "h"),
    ("#177: a keep of the item's room where the item is another room's: it does not count", IW + [KEEP()], None, False, "h"),
    ("a keep that names no head", IW + [dict(KEEP(), head=())], None, False),
    ("the moderator later lays the duty down, the keep in that row's past, no receipt: it goes on counting", IW + [KEEP(), ILAY("k1")], None, True),
    ("the moderator is later recalled, the keep in the recall's past: it goes on counting",
     IW + [KEEP(), dict(RECALL, names=tuple(RECALL["names"]) + ("k1",))], None, True),
    ("the end is in the keep's past: it does not count", IW + [LAY_CONC, KEEP(names=("ld",))], None, False),
    ("the end and the keep concurrent, no row of the reader: it does not count", IW + [LAY_CONC, KEEP()], None, False),
    ("the same, a row the reader signed took the keep up before the end: it counts", IW + [LAY_CONC, KEEP(), RECEIPT], "p4", True),
    ("the moderator laid the duty down from another device, concurrent with the keep: it does not count", IW + DEV + [LAYB(), KEEP()], None, False),
]
KEEPS = [(k + ("g",))[:5] if len(k) == 4 else k for k in KEEPS]        # (name, rows, reader, want, the item's room)
# the members' lift as the host counts it (objections, no row of their own: moderation.item_answer), and what EACH report makes of the item:
# (name, rows, reports, now, reader, {withhold: the objections its lift was counted over}, want the item, [want each report])
OBS = ("o2", "o3", "o4")
_F1 = IW + [flag("f1", "p1")]
_K = lambda i, names=(): dict(flag(i, "p2", names=names), kind="approve_keep")
_R = lambda i, **kw: (i, dict({"opened": OPENED, "vote": "none"}, **kw))
ANSWERS = [
    ("lift: the members lifted a standing withhold: gated", _F1 + OBJ_ROWS + [RP], [_R("rp")], "closed", None, {"f1": OBS}, "gated", ["gated"]),
    ("lift: no lift counted: held", _F1 + OBJ_ROWS + [RP], [_R("rp")], "closed", None, {}, "held", ["held"]),
    ("lift: lifted, and the moderator withdrew it too: gated, never plain again", _F1 + OBJ_ROWS + [fw("w1", "p1"), RP], [_R("rp")], "closed", None,
     {"f1": OBS}, "gated", ["gated"]),
    ("lift: the same with no report", _F1 + OBJ_ROWS + [fw("w1", "p1")], [], "closed", None, {"f1": OBS}, "gated", []),
    ("lift: the moderator's seat ended after it: gated", _F1 + OBJ_ROWS + [ILAY("f1"), RP], [_R("rp")], "closed", None, {"f1": OBS}, "gated",
     ["gated"]),
    ("lift: two withholds, one lifted, the other stands: held", _F1 + [flag("f2", "p1", "spam")] + OBJ_ROWS + [RP], [_R("rp")], "closed", None,
     {"f1": OBS}, "held", ["held"]),
    ("lift: a withhold that does not count (its signer's seat ended before it) answers nothing, lifted or not",
     IW + [LAY_CONC, flag("f1", "p1", names=("ld",))] + OBJ_ROWS + [RP], [_R("rp")], "closed", None, {"f1": OBS}, "removed", ["removed"]),
    ("lift: a later report that names every objection of the lift is a new matter: removed", _F1 + OBJ_ROWS + [report("rp2", OBS)], [_R("rp2")],
     "closed", None, {"f1": OBS}, "removed", ["removed"]),
    ("lift: one that names a single objection has no lift in its past: gated", _F1 + OBJ_ROWS + [report("rp2", ("o2",))], [_R("rp2")], "closed", None,
     {"f1": OBS}, "gated", ["gated"]),
    ("each report: a keep answers the first, and a later one that names the keep is undefended", IW + [RP, _K("k1", ("rp",)), report("rp2", ("k1",))],
     [_R("rp", keep=True, keep_rows=["k1"]), _R("rp2")], "closed", None, {}, "removed", ["shown", "removed"]),
    ("each report: votes against on the first gate the second, concurrent with it", IW + [RP, RP2], [_R("rp", vote="against"), _R("rp2")], "closed",
     None, {}, "gated", ["gated", "gated"]),
    ("each report: the second is undefended, and a later withhold that answers neither holds the item: removed goes first",
     IW + [RP, RL, dict(_K("k1", ("rl",))), report("rp2", ("k1", "rl")), CK.row("rl2", "rlanding", "p3", ("rp2",), of="rp2"),
           flag("f1", "p1", names=("rl", "rl2"))],
     [_R("rp", vote="for", landings=["rl"], keep=True, keep_rows=["k1"]), _R("rp2", landings=["rl2"])], "closed", None, {}, "removed", ["shown", "removed"]),
    # #179: two keeps on one report, and two landings of one count; a later report names one of each and not the other
    ("#179: two moderators keep one report; a later report names the first keep only: the second keep answers it, shown",
     IW + [RP, _K("k1", ("rp",)), dict(flag("k2", "p1", names=("rp",)), kind="approve_keep"), report("rp2", ("k1",))],
     [_R("rp", keep=True, keep_rows=["k1", "k2"]), _R("rp2")], "closed", None, {}, "shown", ["shown", "shown"]),
    ("#179: the same, the later report names the second keep only: shown", 
     IW + [RP, _K("k1", ("rp",)), dict(flag("k2", "p1", names=("rp",)), kind="approve_keep"), report("rp2", ("k2",))],
     [_R("rp", keep=True, keep_rows=["k2", "k1"]), _R("rp2")], "closed", None, {}, "shown", ["shown", "shown"]),
    ("#179: the later report names both keeps: a new matter, nobody answers it, removed",
     IW + [RP, _K("k1", ("rp",)), dict(flag("k2", "p1", names=("rp",)), kind="approve_keep"), report("rp2", ("k1", "k2"))],
     [_R("rp", keep=True, keep_rows=["k1", "k2"]), _R("rp2")], "closed", None, {}, "removed", ["shown", "removed"]),
    ("#179: the second report names one landing of the count, not the other: the count is decided, a new matter as to it, removed",
     IW + [RP, RL, CK.row("rl2", "rlanding", "p4", ("rp",), of="rp"), report("rp2", ("rl",))],
     [_R("rp", vote="for", landings=["rl2", "rl"]), _R("rp2")], "closed", None, {}, "removed", ["shown", "removed"]),
    ("#179: the same, it names the other landing: removed", IW + [RP, RL, CK.row("rl2", "rlanding", "p4", ("rp",), of="rp"), report("rp2", ("rl2",))],
     [_R("rp", vote="for", landings=["rl", "rl2"]), _R("rp2")], "closed", None, {}, "removed", ["shown", "removed"]),
    ("#179: the second report names neither landing: the count answers it, shown",
     IW + [RP, RL, CK.row("rl2", "rlanding", "p4", ("rp",), of="rp"), RP2],
     [_R("rp", vote="for", landings=["rl", "rl2"]), _R("rp2")], "closed", None, {}, "shown", ["shown", "shown"]),
    ("#178: each report: a non-member's report is left out of the answer", IW + [RO("rq", "p5"), RP], [_R("rq"), _R("rp")], "closed", None, {},
     "removed", ["removed"]),
    ("#177: each report, a withhold of another room: removed", IW + [IH, FH(), RP, RP2], [_R("rp"), _R("rp2")], "closed", None, {}, "removed",
     ["removed", "removed"]),
    ("each report: taken down in the name of one", IW + [RP, RP2], [_R("rp", taken_down=True), _R("rp2", vote="for")], "closed", None, {}, "taken_down",
     ["taken_down", "shown"]),
]


def answer_of(case):
    _n, rows, reports, now, own, lifted, _i, _e = case
    whole, each = M.item_answer(conclude(rows), "c1", ROOM, reports, SECS, NOW[now], own, False, lifted)
    return whole[1], [st for _r, _w, st in each]


# #180: does the objection `o2` have a counting withdrawal of the withhold `f1` in its past? (name, rows, reader, want)
OBJ = lambda names=(): WN.answer("o2", "p2", "f1", "object", names=names)
RELEASES = [
    ("an objection that has the moderator's withdrawal in its past was signed after the release", _F1 + [fw("w1", "p1"), OBJ(("w1",))], None, True),
    ("the withdrawal has the objection in its past: signed before the release, it counts", _F1 + [OBJ(), fw("w1", "p1", ("o2",))], None, False),
    ("the two concurrent: no order, it counts", _F1 + [fw("w1", "p1"), OBJ()], None, False),
    ("no withdrawal: it counts", _F1 + [OBJ()], None, False),
    ("a withdrawal that does not count (the seat's end is in its past) sets no order", _F1 + [ILAY("f1"), fw("w1", "p1", ("ld",)), OBJ(("w1",))], None, False),
    ("another moderator's withdrawal is no release of the withhold", _F1 + [CK.row("w1", "flag_withdraw", "p2", ("f1",), target="f1"), OBJ(("w1",))],
     None, False),
]


def release_answers():
    return [M.objection_after_release(conclude(rows), "f1", "o2", own) for _n, rows, own, _w in RELEASES]


# #188: the state of an item, and the window its bytes are kept withheld before they are deleted (the CommunityStandards window of CC 4.5.3, 30 days)
REMOVALS = [("removed", 30 * 86400), ("held", None), ("gated", None), ("shown", None), ("taken_down", None)]


def removal_answers():
    return [M.removal_withheld(state) for state, _w in REMOVALS]


CANNOT = {"the host cannot say: gated, never removed"}
PLANTS = ("st:seated_agent_speaks", "lay_down_by_key", "seat_of_signer", "fallen_before_kept", "item_withhold_unread", "fallen_votes_unread", "out_keep_unread", "keep_as_act_in_force", "reseat_unread", "r10_no_inherit", "set_aside_answers", "keep_beats_against", "key_compare", "only_standing_read", "seat_end_gates", "late_withdrawal_keeps", "release_in_past_unread", "answered_votes_tallied",
          "item_room_unread", "release_order_any_withdrawal", "removal_window_unread", "keeps_first_only", "landings_first_only", "report_opener_unread", "withdrawn_lifted_shows", "out_shows", "cannot_say_removes", "lift_input_unread", "lift_input_withdrawn_shows", "lift_input_any_objection")


def conclude(rows):
    rule = lambda r, P, past: True if r["kind"] in ("view_consent", "view_withdraw", "flag_withdraw", "report", "rlanding", "approve_keep") else WN.rule(r, P, past)
    return CK.concluded(CK.kept(list(rows[::-1] if REV[0] else rows)), rule)


def read(case):
    name, rows, reports, now, own, _item, _word = case
    S = conclude(rows)
    item = M.item_result(S, "c1", ROOM, reports, SECS, NOW[now], own, name in CANNOT)
    first = M.report_result(S, "c1", ROOM, reports[0][0], reports[0][1], SECS, NOW[now], own, name in CANNOT) if reports and M.report_counts(S, reports[0][0]) \
        else (M.report_word(S, "c1", ROOM, None, own, name in CANNOT), item[1])
    # R8: the report's state and the item's come from the one word, so a single report always gives the item's state
    # (but for a withhold that stands or was lifted and answers no report: it holds or gates the item, R12)
    if len(M.counted_reports(S, reports)) == 1 and first[1] != item[1] and not (first[0] == "not_answered" and item[0] in ("standing", "lifted")):
        return ("DISAGREE", first, item)
    return item[1], first[0]


def answers():
    return [read(c) for c in CASES] + [M.keep_counts(conclude(rows), "k1", room, own) for _n, rows, own, _w, room in KEEPS] + [answer_of(c) for c in ANSWERS] + release_answers() + removal_answers()


WANT = [(c[0], (c[5], c[6])) for c in CASES] + [(n, w) for n, _r, _o, w, _m in KEEPS] + [(c[0], (c[6], c[7])) for c in ANSWERS] + [(n, w) for n, _r, _o, w in RELEASES] + [("the window of an item in state %s" % st, w) for st, w in REMOVALS]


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
    for (name, want), got in zip(WANT, fwd):
        if got != want:
            bad.append("%s: got %r, want %r" % (name, got, want))
    missed = 0
    for p in PLANTS:
        mut, m = (ST.MUT, p[3:]) if p.startswith("st:") else (M.MUT, p)      # "st:" names a break of seat.py's
        mut.add(m)
        try:
            # (a case that already differs with no break planted catches none: it is a problem above, not a catch)
            hit = [n for (n, w), g, g0 in zip(WANT, answers(), fwd) if g != w and g0 == w]
        finally:
            mut.discard(m)
        print("  plant %-24s %s" % (p, "caught by %d cases, first: %s" % (len(hit), hit[0][:80]) if hit else "NOT CAUGHT"))
        missed += not hit
    for b in bad:
        print("DIFF", b)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), len(WANT), len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
