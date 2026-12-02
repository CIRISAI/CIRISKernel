#!/usr/bin/env python3
"""
check_moderation.py: moderation readings (moderation.py; rust `moderation::report_state`, `moderation::held_for`,
`moderation::lift_standing`, `moderation::objections_missing`, `moderation::Vote::read`; CC 4.5.13, CC 4.5.5; Server #911
and #914).

Part 1  the vote from two window outcomes.
Part 2  report_state: open before the close, removed at the close (half-open), a moderator's approve-to-keep at once, the
        members' vote-to-keep, the vote against (gated, never deleted, no later count reverses it), a withhold (immediate),
        a takedown (no window), a report filed privately (no window, no state), a lift (gated, never plain view).
Part 3  held_for: open and keep are shown; gated is held unless the viewer's own live view-consent naming the item is held;
        another's consent, a consent about another viewer, a withdrawn one, an unplaced one, one for another item or flag
        never counts; a stranger's withdrawal ends nothing; removed and taken-down have nothing to show.
Part 4  lift_standing and objections_missing: the strict majority of the members at the head, the author apart, the floor of
        two voices, the author's own objection no voice, a stale objection (first held later than W after its signed
        instant), a late one (after the window closed), one by one not seated, one signer once, the window closing.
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
    ("neither landed: none", "refused", "refused", "none"),
    ("both landed (cannot be): none", "landed", "landed", "none"),
    ("both open: none", "open", "open", "none"),
    ("contested outcomes: none", "contested", "contested", "none"),
    ("a landed keep with the against count open: for", "landed", "open", "for"),
    ("another outcome word is no landing", "carried", "refused", "none"),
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


def L(members, author, objections, now, secs=SECS, fresh=W, act=ACT):
    return (members, author, objections, act, secs, fresh, now)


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
]


# ---- reading ---------------------------------------------------------------------------------------------------
def answers():
    out = []
    for _, k, a, _ in VOTE:
        out.append(M.read_vote(k, a))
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
    return [c[-1] for c in VOTE + REPORT + VIEW + LIFT + MISSING]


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
    return out


PLANTS = ["vote_against_deletes", "undefended_survives", "vote_reversed_by_close", "keep_unread", "withhold_unread",
          "lift_restores_open", "private_opens_window", "takedown_unread", "other_viewer_consents", "sub_unread",
          "withdrawn_consent_reads", "stranger_withdraws", "unplaced_consent_reads", "other_item_consent",
          "class_unread", "removed_viewable", "author_objection_counts", "stale_objection_counts",
          "late_objection_counts", "floor_unread", "nonmember_objection_counts", "duplicate_counts",
          "half_is_majority", "window_open_unread", "unheard_author"]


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
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), n, len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


def fixture(with_refs):
    """The fixture `moderation.json`."""
    out = {"secs": SECS, "fresh": W, "item": ITEM, "flag": FLAG, "vote": [], "report": [], "viewer": [], "lift": [],
           "missing": []}
    for (name, k, a, want) in VOTE:
        out["vote"].append({"name": name, "keep": k, "against": a, "want": want})
    for (name, r, now, want) in REPORT:
        out["report"].append({"name": name, "readings": r, "now": now, "want": want})
    for (name, state, rows, viewer, want) in VIEW:
        refs = {}
        out["viewer"].append({"name": name, "state": state, "rows": with_refs(rows, refs), "refs": refs,
                              "viewer": viewer, "want": want})

    def lift(a):
        members, author, objs, act, secs, fresh, now = a
        return {"members": sorted(members), "author": author, "objections": [list(o) for o in objs], "act_held": act,
                "secs": secs, "fresh": fresh, "now": now}
    for (name, a, want) in LIFT:
        out["lift"].append(dict(lift(a), name=name, want=want))
    for (name, a, want) in MISSING:
        out["missing"].append(dict(lift(a), name=name, want=want))
    return out


if __name__ == "__main__":
    sys.exit(main())
