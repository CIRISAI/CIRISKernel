#!/usr/bin/env python3
"""
check_moderation.py: moderation readings (moderation.py; rust `moderation::report_state`, `moderation::held_for`,
`moderation::lift_standing`, `moderation::objections_missing`, `moderation::Vote::read`; CC 4.5.13, CC 4.5.5; Server #911
and #914).

Part 1  the vote from two window outcomes (a contested count is the vote "contested": the report stays open, in plain view,
        however late, CC 4.5.13).
Part 2  report_state: open before the close, removed at the close (half-open), a moderator's approve-to-keep at once, the
        members' vote-to-keep, the vote against (gated, never deleted, no later count reverses it), a withhold (immediate),
        a takedown (no window), a report filed privately (no window, no state), a lift (gated, never plain view).
Part 3  held_for: open and keep are shown; gated is held unless the viewer's own live view-consent naming the item is held;
        another's consent, a consent about another viewer, a withdrawn one, an unplaced one, one for another item or flag
        never counts; a stranger's withdrawal ends nothing; removed and taken-down have nothing to show.
Part 4  lift_standing and objections_missing: the strict majority of the members at the head, the author apart, the floor of
        two voices, the author's own objection no voice, a stale objection (first held later than W after its signed
        instant), a late one (after the window closed), one by one not seated, one signer once, the window closing;
        and the lift of a lone removal of an agent's key, which the caller states reads no window (a late objection counts, the
        act stands open for ever; freshness, membership and the floor still hold), an unstated caller keeping the close.
Part 5  planted breaks (moderation.MUT), each of which must change a case's answer.

The view-consent cases are read over rows concluded by the accept-all rule, in both arrival orders.

    python3 -I check_moderation.py      exit 1 on any difference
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

REV = [False]


def conclude(rows):
    rows = list(rows)
    return CK.concluded(CK.kept(rows[::-1] if REV[0] else rows), lambda r, P, past: True)


SECS = 172800          # moderation_action and moderation_overturn: window_secs
OPENED = 1000
CLOSE = OPENED + SECS
W = 60                 # the freshness window the caller supplies


# ---- part 1 ----------------------------------------------------------------------------------------------------
VOTE = [
    ("the keep count landed: for", "landed", "refused", "for"),
    ("the against count landed: against", "refused", "landed", "against"),
    ("neither landed, no vote counted: none", "refused", "refused", "none", False),
    ("neither landed, a vote counted: uncarried", "refused", "refused", "uncarried", True),
    ("neither landed, the caller does not say whether a vote was counted: uncarried, never none", "refused", "refused", "uncarried"),
    ("both landed (cannot be), votes counted: uncarried", "landed", "landed", "uncarried", True),
    ("both open, no vote counted: none", "open", "open", "none", False),
    ("both open, a vote counted: uncarried", "open", "open", "uncarried", True),
    ("a landed keep where the caller states no vote counted: for (the count is the lane's)", "landed", "refused", "for", False),
    ("contested, no vote counted: contested", "contested", "refused", "contested", False),
    ("contested outcomes: contested (two landings that stand state different outcomes, CC 4.5.13)", "contested", "contested", "contested"),
    ("the keep count contested, the against count open: contested", "contested", "open", "contested"),
    ("the keep count contested, the against count refused: contested", "contested", "refused", "contested"),
    ("the against count contested, the keep count open: contested", "open", "contested", "contested"),
    ("the keep count landed, the against count contested: contested (the text does not decide; nothing changes)", "landed", "contested",
     "contested"),
    ("the keep count contested, the against count landed: contested (the text does not decide; nothing changes)", "contested", "landed",
     "contested"),
    ("a landed keep with the against count open: for", "landed", "open", "for"),
    ("another outcome word is no landing", "carried", "refused", "none", False),
]


# ---- part 2 ----------------------------------------------------------------------------------------------------
def R(**kw):
    r = {"opened": OPENED, "keep": False, "withhold": False, "lifted": False, "taken_down": False, "vote": "none"}
    r.update(kw)
    return r


REPORT = [
    ("a report with nothing held is open inside its window", R(), OPENED + 1, "open"),
    ("open one instant before the close", R(), CLOSE - 1, "open"),
    ("removed at the close (half-open): the report undefended", R(), CLOSE, "removed"),
    ("removed long after the close", R(), CLOSE + 10 ** 6, "removed"),
    ("a now before the window opened is open", R(), OPENED - 5, "open"),
    ("a moderator's approve-to-keep keeps at once", R(keep=True), OPENED + 1, "keep"),
    ("an approve-to-keep keeps after the close too", R(keep=True), CLOSE + 5, "keep"),
    ("the members' vote-to-keep keeps", R(vote="for"), CLOSE, "keep"),
    ("the vote against gates inside the window", R(vote="against"), OPENED + 10, "gated"),
    ("the vote against gates at the close: it deletes nothing", R(vote="against"), CLOSE, "gated"),
    ("the vote against gates long after: no later count reverses it", R(vote="against"), CLOSE + 10 ** 6, "gated"),
    ("a moderator's withhold gates at once", R(withhold=True), OPENED + 1, "gated"),
    ("a withhold is not removal when the window closes", R(withhold=True), CLOSE + 1, "gated"),
    ("a withhold and an approve-to-keep: the withhold gates (fail closed)", R(withhold=True, keep=True), OPENED + 1, "gated"),
    ("a withhold over a vote-to-keep gates", R(withhold=True, vote="for"), CLOSE, "gated"),
    ("a moderator's keep over the members' vote against keeps", R(keep=True, vote="against"), OPENED + 1, "keep"),
    ("a takedown under a legal basis is taken down at once, no window", R(taken_down=True), OPENED + 1, "taken_down"),
    ("a takedown with no window opened is taken down", R(taken_down=True, opened=None), 5, "taken_down"),
    ("a takedown over a vote to keep", R(taken_down=True, vote="for"), CLOSE, "taken_down"),
    ("a report filed privately opens no window: open at any instant", R(opened=None), CLOSE + 10 ** 6, "open"),
    ("a private report changes no state: a vote is not read", R(opened=None, vote="against"), CLOSE, "open"),
    ("a lifted withhold returns consent-gated, never plain view", R(lifted=True), OPENED + 5, "gated"),
    ("a lifted takedown inside its window is gated", R(lifted=True, taken_down=False), OPENED + 7, "gated"),
    ("a lift is gated after the close too (not removed)", R(lifted=True), CLOSE + 5, "gated"),
    ("a lift over an approve-to-keep is gated", R(lifted=True, keep=True), OPENED + 5, "gated"),
    ("a lift with no window opened is gated", R(lifted=True, opened=None), 5, "gated"),
    ("votes counted, nothing carried: open inside the window", R(vote="uncarried"), CLOSE - 1, "open"),
    ("votes counted, nothing carried: gated at the close, never removed", R(vote="uncarried"), CLOSE, "gated"),
    ("votes counted, nothing carried: gated long after the close", R(vote="uncarried"), CLOSE + 10 ** 6, "gated"),
    ("a moderator's keep over votes that carried nothing keeps", R(vote="uncarried", keep=True), CLOSE + 5, "keep"),
    ("a takedown over votes that carried nothing is taken down", R(vote="uncarried", taken_down=True), CLOSE + 5, "taken_down"),
    ("votes that carried nothing on a report filed privately: open", R(vote="uncarried", opened=None), CLOSE + 5, "open"),
    ("a contested vote is open inside the window", R(vote="contested"), OPENED + 10, "open"),
    ("a contested vote is open at the close: no tombstone", R(vote="contested"), CLOSE, "open"),
    ("a contested vote is open long after the close: the report is never removed", R(vote="contested"), CLOSE + 10 ** 6, "open"),
    ("a moderator's keep over a contested vote keeps", R(vote="contested", keep=True), CLOSE + 5, "keep"),
    ("a moderator's withhold over a contested vote gates", R(vote="contested", withhold=True), CLOSE + 5, "gated"),
    ("a takedown over a contested vote is taken down", R(vote="contested", taken_down=True), CLOSE + 5, "taken_down"),
    ("a lift over a contested vote is gated", R(vote="contested", lifted=True), CLOSE + 5, "gated"),
    ("a contested vote on a report filed privately is open", R(vote="contested", opened=None), CLOSE + 5, "open"),
]

# ---- part 3 ----------------------------------------------------------------------------------------------------
ITEM = "it"
FLAG = "reported"
VC = M.view_consent("c1", "v", "v", FLAG, [ITEM])
VIEW = [
    ("an open item is shown", "open", [], "v", "shown"),
    ("a kept item is shown", "keep", [], "v", "shown"),
    ("a gated item is held from a viewer with no consent", "gated", [], "v", "held"),
    ("a gated item is shown by choice to its viewer's own consent", "gated", [VC], "v", "shown_by_choice"),
    ("another viewer's consent never counts", "gated", [VC], "w", "held"),
    ("a consent signed by another person about the viewer is not the viewer's own",
     "gated", [M.view_consent("c1", "w", "v", FLAG, [ITEM])], "v", "held"),
    ("a consent signed by the viewer about another is not the viewer's own",
     "gated", [M.view_consent("c1", "v", "w", FLAG, [ITEM])], "v", "held"),
    ("a stranger's consent for itself does not show it to the viewer",
     "gated", [M.view_consent("c1", "w", "w", FLAG, [ITEM])], "v", "held"),
    ("a withdrawn consent reads no more", "gated", [VC, M.view_withdraw("w1", "v", "c1")], "v", "held"),
    ("a stranger's withdrawal ends nothing", "gated", [VC, M.view_withdraw("w1", "z", "c1")], "v", "shown_by_choice"),
    ("a withdrawal of another consent ends nothing",
     "gated", [VC, M.view_consent("c2", "v", "v", FLAG, ["other"]), M.view_withdraw("w1", "v", "c2")], "v",
     "shown_by_choice"),
    ("a consent naming another item shows nothing here",
     "gated", [M.view_consent("c1", "v", "v", FLAG, ["other"])], "v", "held"),
    ("a consent not placed where the item is shows nothing",
     "gated", [M.view_consent("c1", "v", "v", FLAG, [ITEM], placed=False)], "v", "held"),
    ("a consent of another flag shows nothing", "gated", [M.view_consent("c1", "v", "v", "infohazard", [ITEM])], "v", "held"),
    ("a consent citing several items shows each", "gated", [M.view_consent("c1", "v", "v", FLAG, ["x", ITEM, "y"])], "v",
     "shown_by_choice"),
    ("one live consent of several is enough",
     "gated", [VC, M.view_withdraw("w1", "v", "c1"), M.view_consent("c3", "v", "v", FLAG, [ITEM])], "v", "shown_by_choice"),
    ("a removed item has nothing to show: held", "removed", [VC], "v", "held"),
    ("a taken-down item has nothing to show: held", "taken_down", [VC], "v", "held"),
    ("a consent adds nothing to an open item", "open", [VC], "v", "shown"),
]

# ---- part 4 ----------------------------------------------------------------------------------------------------
MEM = {"a", "b", "c", "d"}      # the persons seated at the head the act names; the act's author is "a": b, c, d count
ACT = 5000                       # the instant the node first held the act
NOW = ACT + 100
IN = ACT + SECS - 1              # the last instant inside the window
OUT = ACT + SECS                 # the close


def L(members, author, objections, now, secs=SECS, fresh=W, act=ACT, closes=None):
    """`closes` None: the caller states nothing (the close is kept); False: the lift of a lone removal of an agent's key (no window)."""
    a = (members, author, objections, act, secs, fresh, now)
    return a if closes is None else a + (closes,)


LIFT = [
    ("two of three others lift", L(MEM, "a", [("b", 5001, 5002), ("c", 5001, 5003)], NOW), ["lifted"]),
    ("one of three others does not lift (open)", L(MEM, "a", [("b", 5001, 5002)], NOW), ["stands", True]),
    ("no objection: the act stands, the window open", L(MEM, "a", [], NOW), ["stands", True]),
    ("three of three lift", L(MEM, "a", [("b", 5001, 5001), ("c", 5001, 5001), ("d", 5001, 5001)], NOW), ["lifted"]),
    ("the author's own objection is no voice", L({"a", "b", "c"}, "a", [("a", 5001, 5001), ("b", 5001, 5001)], NOW),
     ["stands", True]),
    ("the author and one other of four do not lift", L(MEM, "a", [("a", 5001, 5001), ("b", 5001, 5001)], NOW),
     ["stands", True]),
    ("the author's objection beside two others still lifts by the others", L(
        MEM, "a", [("a", 5001, 5001), ("b", 5001, 5001), ("c", 5001, 5001)], NOW), ["lifted"]),
    ("the floor is two voices: one of one other does not lift", L({"a", "b"}, "a", [("b", 5001, 5001)], NOW),
     ["stands", True]),
    ("two members, the author one of them: no lift is possible", L({"a", "b"}, "a", [("a", 5001, 5001), ("b", 5001, 5001)],
                                                                   NOW), ["stands", True]),
    ("half is not a majority: two of four others (five members)", L({"a", "b", "c", "d", "e"}, "a",
                                                                    [("b", 5001, 5001), ("c", 5001, 5001)], NOW),
     ["stands", True]),
    ("three of four others is a majority", L({"a", "b", "c", "d", "e"}, "a",
                                              [("b", 5001, 5001), ("c", 5001, 5001), ("d", 5001, 5001)], NOW), ["lifted"]),
    ("a stale objection (first held later than W after it was signed) is no voice",
     L(MEM, "a", [("b", 5001, 5002), ("c", 5001, 5001 + W + 1)], NOW), ["stands", True]),
    ("an objection first held exactly W after it was signed counts",
     L(MEM, "a", [("b", 5001, 5002), ("c", 5001, 5001 + W)], NOW), ["lifted"]),
    ("an objection held before its signed instant counts (the clocks may differ)",
     L(MEM, "a", [("b", 5100, 5002), ("c", 5001, 5002)], NOW), ["lifted"]),
    ("an objection by one not seated at the head is no voice",
     L(MEM, "a", [("b", 5001, 5001), ("x", 5001, 5001)], NOW), ["stands", True]),
    ("one signer's several objections are one voice",
     L(MEM, "a", [("b", 5001, 5001), ("b", 5002, 5002), ("b", 5003, 5003)], NOW), ["stands", True]),
    ("an objection first held in the window's last instant counts",
     L(MEM, "a", [("b", IN, IN), ("c", IN, IN)], IN), ["lifted"]),
    ("an objection first held at the close is late and counts for nothing",
     L(MEM, "a", [("b", 5001, 5001), ("c", OUT, OUT)], OUT), ["stands", False]),
    ("the window closed short of the count: the act stands, closed", L(MEM, "a", [("b", 5001, 5001)], OUT), ["stands", False]),
    ("lifted in time stays lifted after the window", L(MEM, "a", [("b", 5001, 5001), ("c", 5001, 5001)], OUT + 10 ** 6),
     ["lifted"]),
    ("a late pair does not lift", L(MEM, "a", [("b", OUT + 5, OUT + 5), ("c", OUT + 5, OUT + 5)], OUT + 10), ["stands", False]),
    ("the window is open one instant before the close", L(MEM, "a", [], IN), ["stands", True]),
    ("the window is closed at the close", L(MEM, "a", [], OUT), ["stands", False]),
    # CC 4.5.13, "The lift of an agent's removal": the re-seating row reads no window; it concludes whenever its objections meet the count
    ("an agent's removal, an objection first held after the window counts: a late pair lifts",
     L(MEM, "a", [("b", OUT + 5, OUT + 5), ("c", OUT + 5, OUT + 5)], OUT + 10, closes=False), ["lifted"]),
    ("an agent's removal, one on time and one long after the window lifts",
     L(MEM, "a", [("b", 5001, 5001), ("c", OUT + 10 ** 6, OUT + 10 ** 6)], OUT + 10 ** 6, closes=False), ["lifted"]),
    ("an agent's removal, the window passed short of the count: the act stands and the window is not closed",
     L(MEM, "a", [("b", 5001, 5001)], OUT + 10 ** 6, closes=False), ["stands", True]),
    ("an agent's removal, no objection at the close: stands, open", L(MEM, "a", [], OUT, closes=False), ["stands", True]),
    ("an agent's removal, a stale objection (first held later than W after it was signed) still counts for nothing",
     L(MEM, "a", [("b", OUT + 5, OUT + 5), ("c", OUT + 5, OUT + 5 + W + 1)], OUT + 10, closes=False), ["stands", True]),
    ("an agent's removal, an objection by one not seated is no voice after the window either",
     L(MEM, "a", [("b", OUT + 5, OUT + 5), ("x", OUT + 5, OUT + 5)], OUT + 10, closes=False), ["stands", True]),
    ("an agent's removal, the floor of two voices holds after the window", L({"a", "b"}, "a", [("b", OUT + 5, OUT + 5)], OUT + 10,
                                                                          closes=False), ["stands", True]),
    ("an act that states it closes: a late pair does not lift", L(MEM, "a", [("b", OUT + 5, OUT + 5), ("c", OUT + 5, OUT + 5)],
                                                                  OUT + 10, closes=True), ["stands", False]),
]

MISSING = [
    ("no objection: two needed of three, all unheard", L(MEM, "a", [], NOW), [2, ["b", "c", "d"]]),
    ("one objected: one more needed", L(MEM, "a", [("b", 5001, 5001)], NOW), [1, ["c", "d"]]),
    ("lifted: none needed", L(MEM, "a", [("b", 5001, 5001), ("c", 5001, 5001)], NOW), [0, ["d"]]),
    ("the author is apart: not unheard", L({"a", "b", "c"}, "a", [], NOW), [2, ["b", "c"]]),
    ("the author's objection is not counted", L({"a", "b", "c"}, "a", [("a", 5001, 5001)], NOW), [2, ["b", "c"]]),
    ("a stale objection leaves its signer unheard", L(MEM, "a", [("b", 5001, 5001 + W + 1)], NOW), [2, ["b", "c", "d"]]),
    ("a duplicate counts once", L(MEM, "a", [("b", 5001, 5001), ("b", 5002, 5002)], NOW), [1, ["c", "d"]]),
    ("a non-member objection is no voice", L(MEM, "a", [("x", 5001, 5001)], NOW), [2, ["b", "c", "d"]]),
    ("the floor: two members, the author one: two needed, one to hear", L({"a", "b"}, "a", [], NOW), [2, ["b"]]),
    ("the floor: that one has objected, one more needed and no one to hear",
     L({"a", "b"}, "a", [("b", 5001, 5001)], NOW), [1, []]),
    ("five members: three of four needed", L({"a", "b", "c", "d", "e"}, "a", [], NOW), [3, ["b", "c", "d", "e"]]),
    ("the window closed: no one is left to hear", L(MEM, "a", [("b", 5001, 5001)], OUT), [1, []]),
    ("a late objection is no voice and the window is closed", L(MEM, "a", [("b", OUT, OUT)], OUT + 1), [2, []]),
    ("the author alone: nothing to count", L({"a"}, "a", [], NOW), [2, []]),
    ("an agent's removal, the window passed: the members are still to hear", L(MEM, "a", [("b", 5001, 5001)], OUT + 10 ** 6, closes=False),
     [1, ["c", "d"]]),
    ("an agent's removal, a late objection counts and its signer is heard", L(MEM, "a", [("b", OUT, OUT)], OUT + 1, closes=False),
     [1, ["c", "d"]]),
    ("an act that states it closes: a late objection is no voice and no one is left to hear",
     L(MEM, "a", [("b", OUT, OUT)], OUT + 1, closes=True), [2, []]),
]


# ---- reading ---------------------------------------------------------------------------------------------------
def answers():
    out = []
    for _, k, a, _, *counted in VOTE:
        out.append(M.read_vote(k, a, *counted))
    for _, r, now, _ in REPORT:
        out.append(M.report_state(SECS, r, now))
    for _, state, rows, viewer, _ in VIEW:
        out.append(M.held_for(conclude(rows), state, viewer, ITEM, FLAG))
    for _, a, _ in LIFT:
        out.append(M.lift_standing(*a))
    for _, a, _ in MISSING:
        out.append(M.objections_missing(*a))
    return out


def norm(x):
    return list(x) if isinstance(x, tuple) else x


def names():
    return [c[0] for c in VOTE + REPORT + VIEW + LIFT + MISSING]


def wants():
    return [c[3] for c in VOTE] + [c[-1] for c in REPORT + VIEW + LIFT + MISSING]



# ---- Part 6  the moderator's content withhold (CC 4.5.13) ---------------------------------------------------------------------
# A room g of four: p1 and p2 hold `moderate`, p3 and p4 are members; p3 posted the item c1. A flag is a `content_class:{class}` row
# against the item, at the room's scope, naming the roster head it reads. Every case is read in both arrival orders of its rows.
IG = ST.found("g", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1", "p2")}, cosigners=("p2", "p3", "p4"))
IC1 = CK.row("c1", "post", "p3", ("g",), room="g")
IW = [IG, IC1]


def flag(i, signer, cls="harm", heads=("g",), names=(), **kw):
    return ST.R(i, "content_class:" + cls, signer, tuple(heads) + ("c1",) + tuple(names), obj="g", head=tuple(heads), of="c1",
                window="moderation_overturn", **kw)


IOB = lambda i, k, a: WN.answer(i, k, a, "object")
ILIFT = lambda i, objs, a: ST.offer(i, "p2", (), "act", "g", "group", (a,) + tuple(objs) + ("g",), head=("g",), cites=(a,),
                                    policy="moderation_overturn", cosigners=())
ILAY = lambda a: ST.withdraw("ld", "p1", "g", (a,), scope="moderate")
IACK = lambda a: CK.row("q2", "ack", "p2", (a,), of=a)
ILIFTED = [flag("f1", "p1"), IOB("o2", "p2", "f1"), IOB("o3", "p3", "f1"), IOB("o4", "p4", "f1"), ILIFT("lf", ("o2", "o3", "o4"), "f1")]
IDT = ST.offer("dt", "p1", "p3", "moderate", "g", "group", ("g",), head=("g",), cosigners=("p2", "p3"), counted="duty",
               policy="duty_confer")
VC = lambda i, k, cls: M.view_consent(i, k, k, cls, ["c1"])
H1 = {"item": "held", "flags": [("f1", "p1", "harm")], "needs": ["harm"]}
SHOWN = {"item": "shown", "flags": [], "needs": []}
# name, rows, vote, want the item, [(viewer, want shown)]
ITEMS = [
    ("a moderator's flag is a withhold: the item is held", IW + [flag("f1", "p1")], "none", H1, []),
    ("`reported` by a moderator is a withhold and opens no window", IW + [flag("f1", "p1", "reported")], "none",
     {"item": "held", "flags": [("f1", "p1", "reported")], "needs": ["reported"]}, []),
    ("the same row by a member with no such duty is the proposal, no withhold", IW + [flag("f1", "p3", "reported")], "none", SHOWN, []),
    ("a flag that names no head is the proposal", IW + [flag("f1", "p1", heads=())], "none", SHOWN, []),
    ("a signer that holds `moderate` only at a later head: a flag naming the earlier head is no withhold",
     IW + [IDT, flag("f1", "p3")], "none", SHOWN, []),
    ("the same signer, the flag naming the head it holds the duty at: a withhold",
     IW + [IDT, flag("f1", "p3", heads=("dt",))], "none", {"item": "held", "flags": [("f1", "p3", "harm")], "needs": ["harm"]}, []),
    ("it ends by its signer's withdrawal", IW + [flag("f1", "p1"), M.flag_withdraw("w1", "p1", "f1")], "none", SHOWN, []),
    ("another moderator's withdrawal ends nothing", IW + [flag("f1", "p1"), M.flag_withdraw("w1", "p2", "f1")], "none", H1, []),
    ("a second flag is a second withhold: the first signer's withdrawal leaves the second",
     IW + [flag("f1", "p1"), flag("f2", "p2"), M.flag_withdraw("w1", "p1", "f1")], "none",
     {"item": "held", "flags": [("f2", "p2", "harm")], "needs": ["harm"]}, []),
    ("two flags: both are listed, the least id first", IW + [flag("f2", "p2"), flag("f1", "p1")], "none",
     {"item": "held", "flags": [("f1", "p1", "harm"), ("f2", "p2", "harm")], "needs": ["harm"]}, []),
    ("another moderator's act does not end it: a second moderator's flag of another class", IW + [flag("f1", "p1"),
                                                                                                  flag("f2", "p2", "infohazard")],
     "none", {"item": "held", "flags": [("f1", "p1", "harm"), ("f2", "p2", "infohazard")], "needs": ["harm", "infohazard"]}, []),
    ("the members' lift ends it: the item is gated, never plain", IW + ILIFTED, "none",
     {"item": "gated", "flags": [], "needs": ["harm"]}, []),
    ("a vote against alone: gated", IW + [IC1], "against", {"item": "gated", "flags": [], "needs": ["reported"]}, []),
    ("votes counted and nothing carried, the window closed: gated under the report's class", IW + [IC1, VC("v1", "p3", "reported")], "uncarried",
     {"item": "gated", "flags": [], "needs": ["reported"]}, [("p3", "shown_by_choice"), ("p4", "held")], True),
    ("votes counted and nothing carried, the window open: shown", IW + [IC1], "uncarried", SHOWN, [("p4", "shown")], False),
    ("no vote counted, the window closed: the item read alone shows it (its removal is the report's)", IW + [IC1], "none", SHOWN, [], True),
    # CC 4.5.13 "No second bite" (ruled 2026-12-24: no member's row states new facts yet): the moderator whose act was lifted
    # takes no second act of the same kind on the same item. Another holder's flag after the lift holds; the same person's
    # concludes nothing (changed from the answer "a withhold signed after a lift ... holds again" for p1)
    ("a withhold by another moderator after a lift is a further act and holds again", IW + ILIFTED + [flag("f2", "p2", names=("lf",))], "none",
     {"item": "held", "flags": [("f2", "p2", "harm")], "needs": ["harm"]}, []),
    ("no second bite: the same moderator's withhold of the same class on the same item after the lift concludes nothing",
     IW + ILIFTED + [flag("f2", "p1", names=("lf",))], "none", {"item": "gated", "flags": [], "needs": ["harm"]}, []),
    ("the same moderator's withhold of another class after the lift holds", IW + ILIFTED + [flag("f2", "p1", "infohazard", names=("lf",))], "none",
     {"item": "held", "flags": [("f2", "p1", "infohazard")], "needs": ["harm", "infohazard"]}, []),
    ("a reconsideration row alone ends nothing", IW + [flag("f1", "p1"), ST.R("rc", "reconsideration:new_evidence", "p4",
                                                                              ("f1", "g"), obj="g", head=("g",), cites=("f1",),
                                                                              outcome="reversed", window="moderation_overturn")],
     "none", H1, []),
    ("E2: its signer lays `moderate` down after it: out of force from the end's head", IW + [flag("f1", "p1"), ILAY("f1")], "none",
     SHOWN, []),
    ("E8: another holder of `moderate` receipts it first: it stays in force", IW + [flag("f1", "p1"), IACK("f1"), ILAY("f1")], "none",
     H1, []),
    ("E4: a flag signed after its signer's lay-down (the end in its past) is no withhold in force",
     IW + [ILAY("g"), flag("f1", "p1", names=("ld",))], "none", SHOWN, []),
    ("E7: its signer's seat is live and no end is held: in force", IW + [flag("f1", "p1")], "none", H1, []),
    ("a reader sees a held item only where their own consent answers its class",
     IW + [flag("f1", "p1"), VC("v1", "p3", "harm")], "none", H1, [("p3", "shown_by_choice"), ("p4", "held")]),
    ("a consent of another class does not serve", IW + [flag("f1", "p1"), VC("v1", "p3", "reported")], "none", H1, [("p3", "held")]),
    ("every live withhold's class must be answered: harm alone is not enough", IW + [flag("f1", "p1"), flag("f2", "p2", "infohazard"),
                                                                                  VC("v1", "p3", "harm")], "none",
     {"item": "held", "flags": [("f1", "p1", "harm"), ("f2", "p2", "infohazard")], "needs": ["harm", "infohazard"]}, [("p3", "held")]),
    ("both classes answered: shown by the reader's choice", IW + [flag("f1", "p1"), flag("f2", "p2", "infohazard"),
                                                                   VC("v1", "p3", "harm"), VC("v2", "p3", "infohazard")], "none",
     {"item": "held", "flags": [("f1", "p1", "harm"), ("f2", "p2", "infohazard")], "needs": ["harm", "infohazard"]},
     [("p3", "shown_by_choice")]),
    ("after a lift the item stays consent-gated: the reader's consent of its class shows it to that reader alone",
     IW + ILIFTED + [VC("v1", "p3", "harm")], "none", {"item": "gated", "flags": [], "needs": ["harm"]},
     [("p3", "shown_by_choice"), ("p4", "held")]),
    ("a consent withdrawn by its signer withholds the item from that reader again",
     IW + [flag("f1", "p1"), VC("v1", "p3", "harm"), M.view_withdraw("vw", "p3", "v1")], "none", H1, [("p3", "held")]),
    ("an item with no withhold is shown to everyone", IW + [flag("f1", "p3", "reported")], "none", SHOWN, [("p4", "shown")]),
]
ITEM_PLANTS = ["item_second_flag_ends", "item_lift_plain", "item_withdrawn_unread", "flag_stranger_withdraws", "item_vote_against_unread",
               "item_class_merged", "item_uncarried_unread", "item_uncarried_open", "withhold_head_unread", "withhold_duty_unread", "withhold_end_unread", "withhold_lift_unread"]


def item_conclude(rows):
    rule = lambda r, P, past: True if r["kind"] in ("view_consent", "view_withdraw", "flag_withdraw") else WN.rule(r, P, past)
    return CK.concluded(CK.kept(list(rows[::-1] if REV[0] else rows)), rule)


def item_answers():
    out = []
    for _, rows, vote, want, viewers, *closed in ITEMS:
        S = item_conclude(rows)
        read = M.item_state(S, "c1", "g", vote=vote, window_closed=bool(closed and closed[0]))
        out.append((read, [(v, M.item_held_for(S, read, v, "c1")) for v, _ in viewers]))
    return out


def item_problems():
    out = []
    REV[0] = False
    fwd = item_answers()
    REV[0] = True
    try:
        if item_answers() != fwd:
            out.append("ITEM ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for (n, _, _, want, viewers, *_), (g, gv) in zip(ITEMS, fwd):
        if g != want or gv != list(viewers):
            out.append("item: %s: got %r %r, want %r %r" % (n, g, gv, want, viewers))
    return out


def item_plants():
    base = item_answers()
    out = []
    for name in ITEM_PLANTS:
        M.MUT.add(name)
        ST.MUT.add(name)
        try:
            out.append((name, item_answers() != base))
        finally:
            M.MUT.discard(name)
            ST.MUT.discard(name)
    return out


def problems():
    out = []
    REV[0] = False
    fwd = [norm(a) for a in answers()]
    REV[0] = True
    try:
        if [norm(a) for a in answers()] != fwd:
            out.append("ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for n, g, w in zip(names(), fwd, wants()):
        if norm(g) != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    # voices_needed is the count of the seat lane's strict majority with a floor of two
    for n in range(0, 30):
        for y in range(0, n + 1):
            if (y >= M.voices_needed(n)) != (2 * y > n and y >= 2):
                out.append("voices_needed(%d) disagrees at %d voices" % (n, y))
    return out + item_problems()


PLANTS = ["vote_against_deletes", "undefended_survives", "vote_reversed_by_close", "keep_unread", "withhold_unread",
          "lift_restores_open", "private_opens_window", "takedown_unread", "other_viewer_consents", "sub_unread",
          "withdrawn_consent_reads", "stranger_withdraws", "unplaced_consent_reads", "other_item_consent",
          "class_unread", "removed_viewable", "author_objection_counts", "stale_objection_counts",
          "late_objection_counts", "floor_unread", "nonmember_objection_counts", "duplicate_counts",
          "half_is_majority", "window_open_unread", "unheard_author", "contested_as_none", "contested_removes",
          "contested_beats_keep", "agent_lift_closes", "unstated_closes_not", "uncarried_removes", "uncarried_gates_open",
          "uncarried_beats_keep", "counted_unread", "counted_unset_none"]


def main():
    bad = problems()
    for p in bad:
        print("DIFF", p)
    base = [norm(a) for a in answers()]
    missed = 0
    for name in PLANTS:
        M.MUT.add(name)
        try:
            caught = [norm(a) for a in answers()] != base
        finally:
            M.MUT.discard(name)
        print("  plant %-28s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    n = len(names())
    for name, caught in item_plants():
        print("  plant %-28s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    print("RESULT: %s: %d cases, %d item cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), n, len(ITEMS),
             len(PLANTS) + len(ITEM_PLANTS) - missed, len(PLANTS) + len(ITEM_PLANTS)))
    return 1 if bad or missed else 0


def fixture(with_refs):
    """The fixture `moderation.json`."""
    out = {"secs": SECS, "fresh": W, "item": ITEM, "flag": FLAG, "vote": [], "report": [], "viewer": [], "lift": [],
           "missing": []}
    for (name, k, a, want, *counted) in VOTE:
        out["vote"].append(dict({"name": name, "keep": k, "against": a, "want": want}, **({"counted": counted[0]} if counted else {})))
    for (name, r, now, want) in REPORT:
        out["report"].append({"name": name, "readings": r, "now": now, "want": want})
    for (name, state, rows, viewer, want) in VIEW:
        refs = {}
        out["viewer"].append({"name": name, "state": state, "rows": with_refs(rows, refs), "refs": refs,
                              "viewer": viewer, "want": want})

    out["items"] = []
    for (name, rows, vote, want, viewers, *closed) in ITEMS:
        refs = {}
        S = item_conclude(rows)
        # the report `rp` the crate test hands in for a vote: a report the host names must be a held row that concluded (#178), so the row is in
        # the scene (a member's opener of the fallback window) and concluded there
        rp = WN.opener("rp", "p3", "moderation_fallback", "g", ("g",))
        out["items"].append({"name": name, "rows": with_refs(rows + [rp], refs), "refs": refs, "vote": vote, "window_closed": bool(closed and closed[0]),
                             "concluded": sorted([r["id"] for r in rows if S.C.get(r["id"])] + ["rp"]),
                             "want": {"item": want["item"], "flags": [list(f) for f in want["flags"]], "needs": want["needs"]},
                             "viewers": [list(v) for v in viewers]})

    def lift(a):
        members, author, objs, act, secs, fresh, now = a[:7]
        out = {"members": sorted(members), "author": author, "objections": [list(o) for o in objs], "act_held": act,
               "secs": secs, "fresh": fresh, "now": now}
        if len(a) > 7:
            out["closes"] = a[7]            # written only where the case states it
        return out
    for (name, a, want) in LIFT:
        out["lift"].append(dict(lift(a), name=name, want=want))
    for (name, a, want) in MISSING:
        out["missing"].append(dict(lift(a), name=name, want=want))
    return out


if __name__ == "__main__":
    sys.exit(main())
