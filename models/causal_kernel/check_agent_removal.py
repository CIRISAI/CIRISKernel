#!/usr/bin/env python3
"""
check_agent_removal.py: a moderator's lone removal of an AI agent's key (in a family, a member's) and the members' lift
of it (CC 4.5.13), with the two counts of the same clause: the members' check and the moderation fallback; the author's
withdrawal of its lone removal; and the lone removal's hold on a later admission of the key; no second bite.

The text: "no single key removes a member alone, and no duty holder removes another from the roster alone. ... An AI
agent's key is the exception. A moderator of the room MAY remove it alone and at once, and the members may lift that
act as they may any act of a moderator."

    the removal    a counted unseat of an agent's seat (scope `agent`: the seat's scope says whose key it is),
                   signed by a holder of `moderate` over the room at the head it names: it concludes on that one
                   voice (seat.seat_rule). The agent's key is admitted in scope `agent` (check_agent_seat.py)
    its window     the removal names the window `moderation_overturn` and is its opener (window.rule)
    the lift       "a strict majority of the members seated at the head the act names, the act's author apart",
                   by objecting, never fewer than two voices; the author's own objection is no voice and the
                   author is not counted over. The key removed is apart too: it is an agent's, and every count
                   of the room is by person (seat.counted_keys), so it is no voice and is not counted over, on every
                   path (the count with no landing, a landing, the recount, the re-seating). The window then reads
                   `lifted`, and the key is still out
    the re-seating a counted offer of policy `moderation_overturn` that seats the key again, cites the removal, names
                   the head it names and names objections: it concludes when those objections meet that same count.
                   It seats the key only with the key's own signature

    the family     a family has no duty holder: a member's seat stands where `moderate` stands in a community, for who
                   removes an agent's key alone, who opens the lift's window, which standing keeps the removal in
                   force and whose receipt keeps it. A member is a person: an agent's key is none. The acts of
                   scope `agent` over a family run under the family's protocol (admit, remove) and the members'
                   check (lift): the three `agent family` rows of the acts table
    the withdrawal the author's withdrawal of its lone removal restores the seat, in a family and a community alike, and
                   admits nothing: the same seat comes back. Decided by the author's person, from any live device
    the binding    a lone removal in force binds a later admission of that key while its author holds a seat: an
                   admission with the removal in its past counts the author as no voice and not in the base, and needs
                   two voices or more. Where the author holds no seat, or the removal is withdrawn, lifted or out of
                   force, the admission is counted as usual. A lift is no such admission
    the concurrent an admission and a lone removal concurrent at one head leave the key removed. This is the Cut's own
                   rule (cut.py: a row on a slot concurrent with a counting cut is void, here the removed key's
                   consent to the admission), so it has cases and no planted break of its own

Part 1. Cases, each a hand-written answer: which rows conclude, the roster (Seats.roster: members and agents), and
each window's outcome. Every case is
read as one batch and again in arrival orders of its rows (all of them up to six rows above the founding one, else
the batch order, its reverse and forty shuffles).

Part 2. Planted breaks in the seat rule, each of which must change a case's answer:
    agent_unread       the seat's scope is not read: a person's seat may be removed alone by a moderator
    moderator_unread   the signer's duty is not read: any key removes an agent's key alone
    author_voice       the removal's author's objection is a voice of the re-seating
    agent_voice        an agent's signature is a voice of a count (the removed key's objection counts)
    lift_over_all      the re-seating is counted over the whole roster, the author with it (the reading ruled out)
    lift_base_lift_head  the lift's base read at its own heads alone (a room that grows after a removal packs its lift)
    lift_base_removal_head  the lift's base read at the removal's head alone (a member removed since still a voice)
    restores_unseated  the re-seating seats a key that was not on the roster at the head the removal names (the
                       lone removal's own test that the key holds an agent's seat there, seen from the lift)
    agent_counted_over an agent is counted over, in the window and in the re-seating (the removed key with it)
    lift_no_floor      the re-seating has no floor of two voices
    family_standing_unread  a family reads `moderate` as a community does: no member removes alone, opens the window or
                       receipts
    family_receipt_unread   a family's receipts are the duty holders' alone (it has none): a member's ack keeps nothing
    withdraw_unread    the author's withdrawal of its lone removal ends nothing
    withdraw_by_key    the withdrawal is read by the author's own key, not its person
    binding_unread     a lone removal in force binds no admission (the author's signature counts, no floor)
    binding_floor_unread  the author is no voice and not in the base, and the count has no floor of two
    binding_seat_unread   the removal binds though its author holds no seat
    binding_any_removal   a removal withdrawn, lifted or out of force binds
    binding_one_author    of two members who each removed the key, one alone is apart
    second_bite_unread    the moderator whose removal was lifted removes the same key again
    second_bite_any_holder  any holder is barred, not the moderator whose removal was lifted
    second_bite_withdrawn_lifted  a removal its author withdrew still counts as lifted
    lift_half_lifts       the overturn is met by half of the base (two of four), not more than half
    second_bite_closes_count  a barred moderator's row that carries the room's count is refused too (only the lone path is closed)

Part 3. The window adversary table (window.adversary_table) under recount reads no property broken, and planted
breaks in the tables, each of which must break a row of it:
    fallback_of_all    the fallback is a strict majority of all members (the clause until now)
    fallback_no_floor  the fallback has no floor of two voices
    overturn_all       the author's objection is a voice of the lift, and the author counted over (the base `all`,
                       the clause until now)
    overturn_whole_roster  the author is no voice and is still counted over (the reading ruled out)
    vote_beside_answer a moderator's vote beside its answer makes the answer two things said
    overturn_no_floor  the overturn's clause has no floor of two voices

Not here: a re-seating row beside a second removal at tips (one tips case is here: an admission beside the
re-seating); agents' keys in the room's other counts (check_agent_seat.py).

    python3 -I check_agent_removal.py      exit 1 on any difference
"""
import copy
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test the count on a roster; the lock has its own checks (check_election.py)
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import window as WN  # noqa: E402

CK = ST.CK
OBJ, OV = "g", "moderation_overturn"
RULE = lambda r, P, past: WN.rule(r, P, past)


# a count names the newest counted changes over the room in its own past (H1): a row that is no counted change (m1's
# laying down of `moderate`) is in the past of the rows that name it, at the counted change before it
HEAD = {"lm": "md"}


def at(head):
    """(names, heads) of a row written at `head`: it names the row, and is counted at the newest counted change."""
    return ((head,) if HEAD.get(head, head) == head else (HEAD[head], head)), (HEAD.get(head, head),)


def admit(i, who, signers, head, scope="member"):
    """An admission, the joiner cosigning (its own yes). Scope `agent`: an AI agent's key, admitted by the persons'
    count; its own signature is its consent and no voice."""
    names, heads = at(head)
    return ST.offer(i, signers[0], who, scope, OBJ, "group", names, head=heads, policy="community_invite",
                    cosigners=tuple(signers[1:]) + (who,))


def remove(i, by, who, head, scope="agent", window=True):
    """A removal from the roster by one key, naming the overturn's window. `scope`: the seat removed, an agent's
    (`agent`) or a person's (`member`); the seat's scope says whose key it is."""
    kw = {"window": OV} if window else {}
    names, heads = at(head)
    return ST.unseat(i, by, who, scope, OBJ, "group", names, head=heads, policy="community_remove", **kw)


def obj(i, by, removal="x"):
    return WN.answer(i, by, removal, "object")


def reseat(i, by, who, removal, head, objections, accepted=True, cite=True):
    names, heads = at(head)
    return ST.offer(i, by, who, "agent", OBJ, "group", tuple(dict.fromkeys((removal,) + tuple(objections) + names)), head=heads, policy=OV,
                    cosigners=(who,) if accepted else (), **({"cites": (removal,)} if cite else {}))


# ---- world A: members m1 and m2, the agent's key AG, and MOD. The founding record names m1 the one moderator; m1, the
# lone holder, confers `moderate` on MOD once admitted, and then lays its own down (lm): MOD is the one moderator, a
# member. A duty is conferred by its holders, the founding record or an election, not by the members' admission count
# (CIRISConstitution#241), so world A no longer confers it by that count. World B has the four-holder case.
GA = ST.found("g", "m1", ("m1", "m2"), {"moderate": ("m1",)}, cosigners=("m2",))
AGA = admit("ag", "AG", ("m1", "m2"), "g", "agent")
AMA = admit("am", "MOD", ("m1", "m2"), "ag")
MDA = ST.offer("md", "m1", "MOD", "moderate", OBJ, "group", ("am",), head=("am",), policy="duty_confer", counted="duty",
               cosigners=("MOD",))
LMA = ST.withdraw("lm", "m1", "g", ("md",), scope="moderate")
A = [GA, AGA, AMA, MDA, LMA]
XA = remove("x", "MOD", "AG", "lm")
O1, O2, OA, OM = obj("o1", "m1"), obj("o2", "m2"), obj("oA", "AG"), obj("oM", "MOD")
RSA = reseat("rs", "m1", "AG", "x", "x", ("o1", "o2"))
X2 = remove("x2", "MOD", "AG", "rs")

# ---- world B: the moderator is on the roster. Duty holders m1..m4 (each a member and a moderator) and AG: five ----
GB = ST.offer("g", "m1", ("m1", "m2", "m3", "m4"), "duty", "@", "self", cosigners=("m2", "m3", "m4"))
AGB = admit("ag", "AG", ("m1", "m2", "m3"), "g", "agent")
B = [GB, AGB]
XB = remove("x", "m1", "AG", "ag")
O3, O4 = obj("o3", "m3"), obj("o4", "m4")
# a moderator conferred by the duty holders: a duty seat stands only on a member (CC 4.5.4), so MOD is admitted first
AMB = admit("am", "MOD", ("m1", "m2", "m3", "m4"), "ag")
MDB = ST.offer("md", "m1", "MOD", "moderate", OBJ, "group", ("am",), head=("am",), policy="duty_confer", counted="duty",
               cosigners=("m2", "m3", "MOD"))
MDB0 = dict(MDB, names=("ag",), head=("ag",))                                  # the same conferral, MOD not admitted

# ---- world C: three duty holders and AG, a roster of four with the moderator on it ----------------------------------
GC = ST.offer("g", "m1", ("m1", "m2", "m3"), "duty", "@", "self", cosigners=("m2", "m3"))
AGC = admit("ag", "AG", ("m1", "m2"), "g", "agent")
C = [GC, AGC]

# ---- world D: two duty holders and AG -----------------------------------------------------------------------------
GD = ST.offer("g", "m1", ("m1", "m2"), "duty", "@", "self", cosigners=("m2",))
D = [GD, admit("ag", "AG", ("m1", "m2"), "g", "agent")]

T, F = True, False
# (name, rows, {row: concludes}, the roster, {window: outcome})
CASES = [
    ("A: before any removal the agent's key is on the roster", A, {}, {"m1", "m2", "MOD", "AG"}, {}),
    ("A: a moderator removes an agent's key alone: out at once, and its window is open",
     A + [XA], {"x": T}, {"m1", "m2", "MOD"}, {"x": "open"}),
    ("A: a moderator removes a person's key alone: nothing",
     A + [remove("x", "MOD", "m2", "lm", scope="member")], {"x": F}, {"m1", "m2", "MOD", "AG"}, {"x": "none"}),
    ("A: a moderator's unseat of the agent's key in scope member (a seat it does not hold): nothing",
     A + [remove("x", "MOD", "AG", "lm", scope="member")], {"x": F}, {"m1", "m2", "MOD", "AG"}, {"x": "none"}),
    ("A: a member who is no moderator removes an agent's key alone: nothing",
     A + [remove("x", "m1", "AG", "lm")], {"x": F}, {"m1", "m2", "MOD", "AG"}, {"x": "none"}),
    ("A: the same row naming no window, read by the seat rule alone: nothing",
     A + [remove("x", "m1", "AG", "lm", window=False)], {"x": F}, {"m1", "m2", "MOD", "AG"}, {}),
    ("A: a moderator's removal naming no window concludes all the same",
     A + [remove("x", "MOD", "AG", "lm", window=False)], {"x": T}, {"m1", "m2", "MOD"}, {}),
    ("A: a key with no seat removes an agent's key alone: nothing",
     A + [remove("x", "z", "AG", "lm")], {"x": F}, {"m1", "m2", "MOD", "AG"}, {"x": "none"}),
    ("A: a former moderator, at a head after its own withdrawal: nothing",
     A + [ST.withdraw("wm", "MOD", "lm", ("lm",)), remove("x", "MOD", "AG", "wm")], {"x": F}, {"m1", "m2", "MOD", "AG"}, {"x": "none"}),
    ("A: one of the two persons objects, one of two: the window is open, the key out",
     A + [XA, O1], {"x": T}, {"m1", "m2", "MOD"}, {"x": "open"}),
    ("A: both persons object, two of two: the window reads lifted, and the key is still out",
     A + [XA, O1, O2], {"x": T}, {"m1", "m2", "MOD"}, {"x": "lifted"}),
    ("A: the re-seating row naming those two objections concludes and the key is seated again",
     A + [XA, O1, O2, RSA], {"x": T, "rs": T}, {"m1", "m2", "MOD", "AG"}, {"x": "lifted"}),
    ("A: a re-seating row naming one objection of the two does not conclude",
     A + [XA, O1, O2, reseat("rs", "m1", "AG", "x", "x", ("o1",))], {"rs": F}, {"m1", "m2", "MOD"}, {"x": "lifted"}),
    ("A: the removed key's own objection is no voice: of the window with no landing, nor of the re-seating",
     A + [XA, O1, OA, reseat("rs", "m1", "AG", "x", "x", ("o1", "oA"))], {"rs": F}, {"m1", "m2", "MOD"}, {"x": "open"}),
    ("A: nor of a landing: a member lands 'lifted' naming its own objection and the removed key's",
     A + [XA, O1, OA, WN.receipt("r", "m1", "x", 0), WN.landing("L", "m1", "x", "r", "lifted", 0, ("o1", "oA"))],
     {"x": T, "L": F}, {"m1", "m2", "MOD"}, {"x": "open"}),
    ("A: nor of the recount: 'stands' lands at the close over one objection; the removed key objects, unnamed",
     A + [XA, O1, WN.receipt("r", "m2", "x", 0), WN.landing("L", "m2", "x", "r", "stands", WN.secs(OV), ("o1",)), OA],
     {"x": T, "L": T}, {"m1", "m2", "MOD"}, {"x": "stands"}),
    ("A: the removed key objects beside both persons: lifted on the two, as without it",
     A + [XA, O1, O2, OA, reseat("rs", "m1", "AG", "x", "x", ("o1", "o2", "oA"))], {"rs": T}, {"m1", "m2", "MOD", "AG"}, {"x": "lifted"}),
    ("A: the moderator's own objection is no voice (it is the act's author)",
     A + [XA, O1, OM, reseat("rs", "m1", "AG", "x", "x", ("o1", "oM"))], {"rs": F}, {"m1", "m2", "MOD"}, {"x": "open"}),
    ("A: a re-seating row that does not cite the removal does not conclude",
     A + [XA, O1, O2, reseat("rs", "m1", "AG", "x", "x", ("o1", "o2"), cite=False)], {"rs": F}, {"m1", "m2", "MOD"}, {"x": "lifted"}),
    ("A: a re-seating row at the head the removal names, an older head than the removal itself, does not conclude (H4: no exemption)",
     A + [XA, O1, O2, reseat("rs", "m1", "AG", "x", "md", ("o1", "o2"))], {"rs": F}, {"m1", "m2", "MOD"}, {"x": "lifted"}),
    ("A: a re-seating row seating another key than the one removed does not conclude",
     A + [XA, O1, O2, reseat("rs", "m1", "Q", "x", "x", ("o1", "o2"))], {"rs": F}, {"m1", "m2", "MOD"}, {"x": "lifted"}),
    ("A: a re-seating row without the key's own signature concludes and seats nobody (two consents)",
     A + [XA, O1, O2, reseat("rs", "m1", "AG", "x", "x", ("o1", "o2"), accepted=False)], {"rs": T}, {"m1", "m2", "MOD"}, {"x": "lifted"}),
    ("A: objections to a removal that did not conclude re-seat nothing and remove nothing",
     A + [remove("x", "m1", "AG", "lm"), O1, O2, RSA], {"x": F, "rs": F}, {"m1", "m2", "MOD", "AG"}, {"x": "none"}),
    # CHANGED by CC 4.5.13 "No second bite" (ruled 2026-12-24): MOD's removal was lifted, so MOD's second removal of the same
    # key, the lift in its past, concludes nothing: the key stays seated (it was: out, and a new window open). The same
    # second removal by ANOTHER holder is the F3 case below
    ("A: after the lift the same moderator's second removal of the key concludes nothing (no second bite): the key stays",
     A + [XA, O1, O2, RSA, X2], {"x": T, "rs": T, "x2": F}, {"m1", "m2", "MOD", "AG"}, {"x": "lifted", "x2": "none"}),
    ("A: after the lift an admission at the re-seating's head signed by one person and the agent concludes nothing: the agent is no voice",
     A + [XA, O1, O2, RSA, admit("j", "N", ("m1", "AG"), "rs")], {"rs": T, "j": F}, {"m1", "m2", "MOD", "AG"}, {"x": "lifted"}),
    ("A: the same admission signed by both persons concludes",
     A + [XA, O1, O2, RSA, admit("j", "N", ("m1", "m2"), "rs")], {"rs": T, "j": T}, {"m1", "m2", "MOD", "AG", "N"}, {"x": "lifted"}),
    # CHANGED (no second bite): the second removal concludes nothing, so a re-seating of it concludes nothing too
    ("A: a re-seating of a second removal that concluded nothing concludes nothing: the key stays",
     A + [XA, O1, O2, RSA, X2, reseat("rs2", "m1", "AG", "x2", "x2", ("o1", "o2"))], {"x2": F, "rs2": F}, {"m1", "m2", "MOD", "AG"},
     {"x": "lifted", "x2": "none"}),
    ("A: a moderator 'removes' a key that was never seated: no agent's seat at that head, so nothing concludes, and "
     "objections and a re-seating admit nothing",
     A + [remove("x", "MOD", "Q", "lm"), O1, O2, reseat("rs", "m1", "Q", "x", "x", ("o1", "o2"))], {"x": F, "rs": F},
     {"m1", "m2", "MOD", "AG"}, {"x": "none"}),
    ("A: at tips, an admission at the removal beside the re-seating: the fold seats the key on its two objectors' voices",
     A + [XA, O1, O2, RSA, admit("j", "N", ("m1", "m2"), "x")], {"rs": T, "j": T}, {"m1", "m2", "MOD", "AG", "N"}, {"x": "lifted"}),
    ("A: at tips, the same admission beside a re-seating that does not conclude: the key stays out",
     A + [XA, O1, reseat("rs", "m1", "AG", "x", "x", ("o1",)), admit("j", "N", ("m1", "m2"), "x")], {"rs": F, "j": T},
     {"m1", "m2", "MOD", "N"}, {"x": "open"}),
    ("B: a duty holder removes an agent's key alone: out at once",
     B + [XB], {"x": T}, {"m1", "m2", "m3", "m4"}, {"x": "open"}),
    ("B: a moderator conferred on a key that is no member removes an agent's key alone: nothing (it holds no duty)",
     B + [MDB0, remove("x", "MOD", "AG", "md")], {"x": F}, {"m1", "m2", "m3", "m4", "AG"}, {"x": "none"}),
    ("B: the same key admitted first and then conferred `moderate` removes an agent's key alone: out at once",
     B + [AMB, MDB, remove("x", "MOD", "AG", "md")], {"am": T, "md": T, "x": T}, {"m1", "m2", "m3", "m4", "MOD"},
     {"x": "open"}),
    ("B: a duty holder removes another duty holder alone: nothing",
     B + [remove("x", "m1", "m2", "ag", scope="member")], {"x": F}, {"m1", "m2", "m3", "m4", "AG"}, {"x": "none"}),
    ("B: one person and the author object: one voice of the three persons, and the author is no voice",
     B + [XB, O1, O2, reseat("rs", "m2", "AG", "x", "x", ("o1", "o2"))], {"x": T, "rs": F}, {"m1", "m2", "m3", "m4"},
     {"x": "open"}),
    ("B: two of the three other persons object, the removed key apart: lifted, and the re-seating concludes",
     B + [XB, O2, O3, reseat("rs", "m2", "AG", "x", "x", ("o2", "o3"))], {"x": T, "rs": T},
     {"m1", "m2", "m3", "m4", "AG"}, {"x": "lifted"}),
    ("C: the moderator, the agent and two persons: both persons object, two of two, and it lifts",
     C + [remove("x", "m1", "AG", "ag"), O2, O3, reseat("rs", "m2", "AG", "x", "x", ("o2", "o3"))], {"x": T, "rs": T},
     {"m1", "m2", "m3", "AG"}, {"x": "lifted"}),
    ("C: one person and the removed key object: one voice of two, and nothing lifts",
     C + [remove("x", "m1", "AG", "ag"), O2, OA, reseat("rs", "m2", "AG", "x", "x", ("o2", "oA"))], {"x": T, "rs": F},
     {"m1", "m2", "m3"}, {"x": "open"}),
    ("D: the moderator, the agent and one person: the person objects, and the floor of two holds",
     D + [remove("x", "m1", "AG", "ag"), O2, reseat("rs", "m2", "AG", "x", "x", ("o2",))], {"x": T, "rs": F},
     {"m1", "m2"}, {"x": "open"}),
    ("C: one of the two persons objects: nothing lifts (one of two is no strict majority, and the floor is two)",
     C + [remove("x", "m1", "AG", "ag"), O2, reseat("rs", "m2", "AG", "x", "x", ("o2",))], {"x": T, "rs": F},
     {"m1", "m2", "m3"}, {"x": "open"}),
]
# The review of #54, item 8: in the window a withdrawal that names a scope departs its signer only where it ends the
# signer's stay as a member (seat.stay_ends), whatever scope it names. World C is in the older presentation, its
# founding row of scope `duty`: m2 laying down that founding seat (scope `duty`) ends its stay, so its objection after
# that is late. And a withdrawal naming `member` of an offer that seats no member (m2's `author`, conferred by the
# holders' count) ends no stay: m2's objection after it is a voice
WL = ST.withdraw("wl", "m2", "g", ("x",), scope="duty")
# a seat the duty holders place that holds no member: a detector seat (CC 4.5.7; the acts table binds its conferral;
# a scope no act names is no counted act, so the seat is presented as the one such seat the table knows)
AU = ST.offer("au", "m1", "m2", "detect:author", OBJ, "group", ("ag",), head=("ag",), policy="duty_confer", counted="duty",
              cosigners=("m3", "m2"))
WMA = ST.withdraw("wa", "m2", "au", ("x",), scope="member")
O3 = obj("o3", "m3")
CASES += [
    ("C: m2 lays down its founding seat of scope duty after the removal (the older presentation: that seat holds "
     "member, so its stay ends); its objection after that is late, and one voice of the two does not lift",
     C + [remove("x", "m1", "AG", "ag"), WL, WN.answer("o2", "m2", "x", "object", ("wl",)), O3], {"x": T, "wl": T},
     {"m1", "m3"}, {"x": "open"}),
    ("C: the same two objections with no laying down: lifted", C + [remove("x", "m1", "AG", "ag"), O2, O3], {"x": T},
     {"m1", "m2", "m3"}, {"x": "lifted"}),
    ("C: m2 withdraws `member` of its detector seat's offer (a seat that is no member's): no stay ends, so its objection "
     "after that is a voice, and the two lift", C + [AU, remove("x", "m1", "AG", "au"), WMA,
                                                    WN.answer("o2", "m2", "x", "object", ("wa",)), O3],
     {"x": T, "au": T, "wa": T}, {"m1", "m2", "m3"}, {"x": "lifted"}),
]
# The lift's base (roster-kinds' follow-up, after the head rules): the lift names the newest counted changes in its own
# past (H4, no exemption), and is counted over the persons seated at BOTH the removal's head and its own heads, the
# removal's author apart. World E: four founders p1 to p4 (p1 the moderator) and the agent's key AG; p1 removes AG
# alone at ag. World Q: a room of two, q1 (the moderator) and q2, that grows after the removal
GE = ST.found("g", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1",)}, cosigners=("p2", "p3", "p4"))
E = [GE, admit("ag", "AG", ("p1", "p2", "p3"), "g", "agent")]
XE = remove("x", "p1", "AG", "ag")
OE2, OE3, OE4 = obj("o2", "p2"), obj("o3", "p3"), obj("o4", "p4")


def cremove(i, who, signers, head):
    """A counted removal of a person's seat."""
    names, heads = at(head)
    return ST.unseat(i, signers[0], who, "member", OBJ, "group", names, head=heads, policy="community_remove",
                     cosigners=tuple(signers[1:]))


R4 = cremove("r4", "p4", ("p1", "p2", "p3"), "x")
L4 = ST.withdraw("l4", "p4", "g", ("x", "o4"))
GQ = ST.found("g", "q1", ("q1", "q2"), {"moderate": ("q1",)}, cosigners=("q2",))
QG = [GQ, admit("ag", "AG", ("q1", "q2"), "g", "agent"), remove("x", "q1", "AG", "ag"),
      admit("n1", "N1", ("q1", "q2"), "x"), admit("n2", "N2", ("q1", "q2", "N1"), "n1"),
      obj("oq", "q2"), obj("on1", "N1"), obj("on2", "N2")]
CASES += [
    ("E, the lift's base: p2 and p4 object and the lift names the removal, the newest change: two of the three at both "
     "heads (p1 the author apart), lifted", E + [XE, OE2, OE4, reseat("rs", "p2", "AG", "x", "x", ("o2", "o4"))],
     {"x": T, "rs": T}, {"p1", "p2", "p3", "p4", "AG"}, {"x": "lifted"}),
    ("E, a member removed and re-admitted since the removal: p4 is seated at both heads, so its objection is a voice: "
     "two of three, lifted",
     E + [XE, R4, admit("a4", "p4", ("p1", "p2", "p3"), "r4"), OE2, OE4,
          reseat("rs", "p2", "AG", "x", "a4", ("o2", "o4"))],
     {"x": T, "rs": T}, {"p1", "p2", "p3", "p4", "AG"}, {"x": "open"}),
    ("E, the same member removed and not re-admitted: p4 is not seated at the lift's head, so it is out of the base "
     "and no voice: one of two, and nothing lifts",
     E + [XE, R4, OE2, OE4, reseat("rs", "p2", "AG", "x", "r4", ("o2", "o4"))],
     {"x": T, "rs": F}, {"p1", "p2", "p3"}, {"x": "open"}),
    ("E, the author removed since: p1 is apart either way; p2 and p3 object, two of three, lifted (the removal is "
     "out of force besides, its remover's standing ended)",
     E + [XE, cremove("r1", "p1", ("p2", "p3", "p4"), "x"), OE2, OE3, reseat("rs", "p2", "AG", "x", "r1", ("o2", "o3"))],
     {"x": T, "rs": T}, {"p2", "p3", "p4", "AG"}, {"x": "lifted"}),
    ("E, a member who left in between: p4's leaving is in the lift's past, so p4 is out of the base and its objection "
     "no voice: one of two, nothing lifts",
     E + [XE, OE2, OE3, OE4, L4, reseat("rs", "p2", "AG", "x", "x", ("o2", "o4", "l4"))],
     {"x": T, "rs": F}, {"p1", "p2", "p3"}, {}),
    ("E, the same leaving, p2 and p3 objecting: two of the two left, lifted",
     E + [XE, OE2, OE3, OE4, L4, reseat("rs", "p2", "AG", "x", "x", ("o2", "o3", "l4"))],
     {"x": T, "rs": T}, {"p1", "p2", "p3", "AG"}, {}),
    ("Q, a room of two that grew: q1 removes AG, then q1 and q2 admit N1 and N2; q2, N1 and N2 object. The newcomers "
     "are not seated at the removal's head, so the base is q2 alone and the floor of two is not met: nothing lifts "
     "(a room cannot pack its lift by admitting after the removal; the room's own count can admit the key again, "
     "the removal's author counted as no voice there)",
     QG + [reseat("rs", "q2", "AG", "x", "n2", ("oq", "on1", "on2"))], {"x": T, "rs": F}, {"q1", "q2", "N1", "N2"},
     {"x": "open"}),
]

# ---- CC 4.5.13 "No second bite": the moderator whose lone removal was lifted takes no second removal of the same key ---------
# (ruled 2026-12-24: no row of a member states new facts yet, so none is read as stated). World E again, with p2 a second
# moderator: p1 removes AG (x), p2, p3 and p4 object and the re-seating row (rs) lifts it. A second removal of the same key by
# p1 with the lift in its past concludes nothing; by p2, the other holder, it concludes; where p1 withdrew the removal that was
# lifted, it was not lifted, and the second concludes.
SB_G = ST.found("g", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1", "p2")}, cosigners=("p2", "p3", "p4"))
SB_E = [SB_G, admit("ag", "AG", ("p1", "p2", "p3"), "g", "agent")]
SB_RS = reseat("rs", "p2", "AG", "x", "x", ("o2", "o3", "o4"))
SB_LIFTED = SB_E + [XE, OE2, OE3, OE4, SB_RS]
SB_X = lambda by, names=(), i="x2": ST.unseat(i, by, "AG", "agent", OBJ, "group", ("rs",) + tuple(names), head=("rs",),
                                            policy="community_remove", window=OV)
CASES += [
    ("second bite: p1's removal of AG is lifted; p1's second removal of AG, the lift in its past, concludes nothing and AG stays",
     SB_LIFTED + [SB_X("p1")], {"x": T, "rs": T, "x2": F}, {"p1", "p2", "p3", "p4", "AG"}, {"x": "lifted"}),
    ("second bite: the other moderator (p2) removes the same key after the lift of p1's: it concludes, AG is out",
     SB_LIFTED + [SB_X("p2")], {"x": T, "rs": T, "x2": T}, {"p1", "p2", "p3", "p4"}, {"x": "lifted"}),
    ("second bite: p1 withdrew the removal that was lifted (the withdrawal in the new removal's past): it was not lifted, and "
     "p1's second removal concludes",
     SB_LIFTED + [ST.withdraw("wx", "p1", "x", ("x",)), SB_X("p1", ("wx",))], {"x": T, "rs": T, "x2": T}, {"p1", "p2", "p3", "p4"},
     {"x": "lifted"}),
    ("second bite: only the lone path is closed: p1's second removal of AG carrying the voices of the room's count (p1, p2, p3 of four) is the count's act and concludes",
     SB_LIFTED + [ST.unseat("x2", "p1", "AG", "agent", OBJ, "group", ("rs",), head=("rs",), policy="community_remove", window=OV,
                            cosigners=("p2", "p3"))], {"x": T, "rs": T, "x2": T}, {"p1", "p2", "p3", "p4"}, {"x": "lifted"}),
    ("second bite: one voice besides p1's (p1, p2 of four) is short of the floor and the count: it concludes nothing",
     SB_LIFTED + [ST.unseat("x2", "p1", "AG", "agent", OBJ, "group", ("rs",), head=("rs",), policy="community_remove", window=OV,
                            cosigners=("p2",))], {"x": T, "rs": T, "x2": F}, {"p1", "p2", "p3", "p4", "AG"}, {"x": "lifted"}),
    ("second bite: a withdrawal by another key is none: p1's second removal concludes nothing",
     SB_LIFTED + [ST.withdraw("wx", "p2", "x", ("x",)), SB_X("p1", ("wx",))], {"x2": F}, {"p1", "p2", "p3", "p4", "AG"}, {"x": "lifted"}),
]
SEAT_PLANTS_SB = ("second_bite_unread", "second_bite_any_holder", "second_bite_withdrawn_lifted", "second_bite_closes_count")

# ---- CC 4.5.13, the lone removal in a family and the rules of its withdrawal and its admissions -------------------------
# A family has no duty holder, and there every member MAY remove an agent's key alone and at once: a member's seat stands
# where `moderate` stands in a community (who removes, who opens the lift's window, which standing keeps the removal in
# force, whose receipt keeps it). The author's withdrawal of its lone removal restores the seat and admits nothing. A lone
# removal in force binds a later admission of that key while its author holds a seat: the author no voice and not in the
# base, two voices at least. An admission and a lone removal concurrent at one head leave the key removed. Worlds F2, F3,
# F4: a family of two, three, four; `a` the founder, the others plain members; the agent AG admitted by all of them
def fam(ms, proto="majority", founders=None, **kw):
    g = ST.found("g", ms[0], ms, {"founder": tuple(founders or (ms[0],))}, cosigners=ms[1:], group_kind="family",
                 family_key_id="FK", consensus_protocol=proto, **kw)
    return [g, fadmit("ag", ms, "g", proto)]


def fadmit(i, signers, head, proto="majority", who="AG", names=()):
    """An admission of an agent's key under the family's protocol; the key cosigns (its consent, no voice). `names`: more
    rows in its past (the withdrawal of the removal, a leaving, a receipt) than the head it names."""
    return ST.offer(i, signers[0], who, "agent", "g", "group", (head,) + tuple(names), head=(head,), policy="cosigned_act",
                    cosigners=tuple(signers[1:]) + (who,), **({"counted": "founder"} if proto == "founder_only" else {}))


def fadmit2(i, signers, heads):
    """An admission of the agent's key naming several heads (two concurrent removals)."""
    return ST.offer(i, signers[0], "AG", "agent", "g", "group", heads, head=heads, policy="cosigned_act",
                    cosigners=tuple(signers[1:]) + ("AG",))


def fremove(i, by, head="ag", who="AG", scope="agent", names=None):
    """A member's lone removal in a family: under the family's protocol, naming the window."""
    return ST.unseat(i, by, who, scope, "g", "group", names or (head,), head=(head,), policy="cosigned_act", window=OV)


def fwd(i, by, target="x", names=None):
    """A withdrawal of the lone removal `target`."""
    return ST.withdraw(i, by, target, names or (target,))


def fack(i, by, of="x", names=None):
    return ST.R(i, "ack", by, names or (of,), of=of)


def fleave(i, by, names=("x",)):
    return ST.withdraw(i, by, "g", names)


F2, F3, F4 = fam(("a", "b")), fam(("a", "b", "c")), fam(("a", "b", "c", "d"))
FF = fam(("a", "b", "c"), "founder_only")
FF2 = fam(("a", "b", "c"), "founder_only", founders=("a", "b"))
FQ = fam(("a", "b", "c"), "quorum:2/3")
XF = fremove("x", "b")
FO = lambda i, k: obj(i, k)
FRS = lambda ids, by="a": reseat("rs", by, "AG", "x", "x", ids)
LIFT3 = [XF, FO("o1", "a"), FO("o2", "c"), FRS(("o1", "o2"))]
# a device of b: p1b of person p1 (self rosters S1..S3, the family founded naming the device's row)
SPS = [ST.offer("S%d" % i, "p%d" % i, ("p%d" % i,), "self", "@", "self") for i in (1, 2, 3)]
P1B = ST.offer("a1b", "p1", "p1b", "self", "S1", "group", ("S1",), head=("S1",), policy="self_roster_add", counted="self",
               cosigners=("p1b",))
FD = SPS + [P1B] + fam(("p1", "p2", "p3"), names=("a1b",))
FDX = fremove("x", "p1")
IN3, IN4 = {"a", "b", "c"}, {"a", "b", "c", "d"}
CASES += [
    # R1, R2: a member removes an agent's key alone, in a family of two, three and four
    ("F2: before any removal the agent's key is on the roster", F2, {"ag": T}, {"a", "b", "AG"}, {}),
    ("F2: a member removes an agent's key alone: out at once, its window is open", F2 + [XF], {"x": T}, {"a", "b"}, {"x": "open"}),
    ("F3: a member removes an agent's key alone: out at once, its window is open", F3 + [XF], {"x": T}, IN3, {"x": "open"}),
    ("F4: a member removes an agent's key alone: out at once, its window is open", F4 + [XF], {"x": T}, IN4, {"x": "open"}),
    ("F3: the founder removes it too", F3 + [fremove("x", "a")], {"x": T}, IN3, {"x": "open"}),
    ("F3: a key with no seat in the family removes an agent's key alone: nothing", F3 + [fremove("x", "z")], {"x": F},
     IN3 | {"AG"}, {"x": "none"}),
    ("F3: the agent's own key removes an agent's key alone (an agent's key is no member): nothing",
     F3 + [fremove("x", "AG")], {"x": F}, IN3 | {"AG"}, {"x": "none"}),
    ("F3: a member removes a person's key alone: nothing", F3 + [fremove("x", "b", who="c", scope="member")], {"x": F},
     IN3 | {"AG"}, {"x": "none"}),
    ("F3: a member's unseat of the agent's key in scope member (a seat it does not hold): nothing",
     F3 + [fremove("x", "b", scope="member")], {"x": F}, IN3 | {"AG"}, {"x": "none"}),
    ("F3: a member 'removes' a key never seated: nothing", F3 + [fremove("x", "b", who="Q")], {"x": F}, IN3 | {"AG"}, {"x": "none"}),
    ("F3: the same removal under founder_only and under a quorum: a plain member removes alone all the same",
     FF + [XF], {"x": T}, IN3, {"x": "open"}),
    ("FQ: a member removes alone under quorum:2/3", FQ + [XF], {"x": T}, IN3, {"x": "open"}),
    # R2: who opens the lift's window and who lifts
    ("F3: a and c object, two of the two others: the window reads lifted and the re-seating concludes, the key back",
     F3 + [XF, FO("o1", "a"), FO("o2", "c"), FRS(("o1", "o2"))], {"x": T, "rs": T}, IN3 | {"AG"}, {"x": "lifted"}),
    ("F3: one person objects: one of two is no strict majority and the floor is two: nothing lifts",
     F3 + [XF, FO("o1", "a"), FRS(("o1",))], {"x": T, "rs": F}, IN3, {"x": "open"}),
    ("F3: the author's own objection is no voice", F3 + [XF, FO("o1", "a"), FO("ob", "b"), FRS(("o1", "ob"))],
     {"x": T, "rs": F}, IN3, {"x": "open"}),
    ("F3: the removed agent's own objection is no voice", F3 + [XF, FO("o1", "a"), FO("oA", "AG"), FRS(("o1", "oA"))],
     {"x": T, "rs": F}, IN3, {"x": "open"}),
    ("F2: the other member objects: the author is one of two, no lift is possible",
     F2 + [XF, FO("o1", "a"), FRS(("o1",))], {"x": T, "rs": F}, {"a", "b"}, {"x": "open"}),
    ("F4: two of the three others object: a strict majority, lifted", F4 + [XF, FO("o1", "a"), FO("o2", "c"), FRS(("o1", "o2"))],
     {"x": T, "rs": T}, IN4 | {"AG"}, {"x": "lifted"}),
    ("F4: one of the three others objects: nothing lifts", F4 + [XF, FO("o1", "a"), FRS(("o1",))], {"x": T, "rs": F}, IN4,
     {"x": "open"}),
    # R3: the author's withdrawal of its lone removal restores the seat and admits nothing
    ("F3: the author withdraws its lone removal: the seat is back, no admission", F3 + [XF, fwd("w", "b")], {"x": T, "w": T},
     IN3 | {"AG"}, {}),
    ("F2: the author withdraws its lone removal: the seat is back", F2 + [XF, fwd("w", "b")], {"x": T, "w": T}, {"a", "b", "AG"}, {}),
    ("F4: the author withdraws its lone removal: the seat is back", F4 + [XF, fwd("w", "b")], {"x": T, "w": T}, IN4 | {"AG"}, {}),
    ("F3: another member's withdrawal of the removal concludes nothing: the key stays out", F3 + [XF, fwd("w", "a")],
     {"x": T, "w": F}, IN3, {}),
    ("F3: a stranger's withdrawal concludes nothing", F3 + [XF, fwd("w", "z")], {"x": T, "w": F}, IN3, {}),
    ("F3: the withdrawal after the lift: the key is back either way, and nothing is seated twice",
     F3 + [XF, FO("o1", "a"), FO("o2", "c"), FRS(("o1", "o2")), fwd("w", "b", names=("x", "rs"))], {"x": T, "rs": T, "w": T},
     IN3 | {"AG"}, {}),
    # CHANGED (no second bite): b's second removal would be a second bite, so the second removal here is another member's (a)
    ("F3: after the lift and a second removal by another member, the withdrawal of the first removal leaves the key out: the second keeps it",
     F3 + LIFT3 + [fremove("x2", "a", "rs"), fwd("w", "b", names=("x", "rs"))], {"x": T, "rs": T, "x2": T, "w": T}, IN3,
     {}),
    ("F3, no second bite: b's removal of the key was lifted, and b's second removal of it concludes nothing: the key stays",
     F3 + LIFT3 + [fremove("x2", "b", "rs")], {"x": T, "rs": T, "x2": F}, IN3 | {"AG"}, {}),
    ("F3: the withdrawal of the second removal (another member's) restores the seat: the first was lifted",
     F3 + LIFT3 + [fremove("x2", "a", "rs"), fwd("w", "a", "x2", names=("x2",))], {"x": T, "rs": T, "x2": T, "w": T},
     IN3 | {"AG"}, {}),
    ("F3: the second removal by another member, the author of the first withdraws its own: the second keeps the key out",
     F3 + LIFT3 + [fremove("x2", "c", "rs"), fwd("w", "b", names=("x", "rs"))], {"x": T, "rs": T, "x2": T, "w": T}, IN3, {}),
    ("F3, devices: a removal by person p1, the withdrawal from its other device p1b (the person's): the seat is back",
     FD + [FDX, ST.withdraw("w", "p1b", "x", ("x",))], {"x": T, "w": T}, {"p1", "p2", "p3", "AG"}, {}),
    ("F3, devices: the same withdrawal by a key that is no device of the author's: nothing",
     FD + [FDX, ST.withdraw("w", "p2", "x", ("x",))], {"x": T, "w": F}, {"p1", "p2", "p3"}, {}),
    ("F3, devices: a removal signed by the device, withdrawn by the person's first key: the seat is back",
     FD + [fremove("x", "p1b", "ag"), ST.withdraw("w", "p1", "x", ("x",))], {"x": T, "w": T}, {"p1", "p2", "p3", "AG"}, {}),
    # R4: a lone removal in force binds a later admission of the key while its author holds a seat
    ("F2: the other member alone re-admits the key: the author counted out, one voice of the one other, but two voices at "
     "least: does not conclude", F2 + [XF, fadmit("re", ("a",), "x")], {"x": T, "re": F}, {"a", "b"}, {"x": "open"}),
    ("F2: both members sign the admission: the author is no voice, one voice: does not conclude",
     F2 + [XF, fadmit("re", ("a", "b"), "x")], {"x": T, "re": F}, {"a", "b"}, {"x": "open"}),
    ("F3: the two others sign the admission: the author out of the base, two of two voices: concludes, the key is seated",
     F3 + [XF, fadmit("re", ("a", "c"), "x")], {"x": T, "re": T}, IN3 | {"AG"}, {"x": "open"}),
    ("F3: all three sign it, the author's signature no voice: still two voices, concludes",
     F3 + [XF, fadmit("re", ("a", "b", "c"), "x")], {"x": T, "re": T}, IN3 | {"AG"}, {"x": "open"}),
    ("F3: the author and one other sign it: one voice, does not conclude (without the rule, two of three)",
     F3 + [XF, fadmit("re", ("a", "b"), "x")], {"x": T, "re": F}, IN3, {"x": "open"}),
    ("F3: one other alone: does not conclude", F3 + [XF, fadmit("re", ("a",), "x")], {"x": T, "re": F}, IN3, {"x": "open"}),
    # two members each removed the key, concurrent: both are apart, whatever order the rows arrive in
    ("F3, removed by b and by c at one head: a and c sign the admission: both removers no voice, one voice: does not conclude",
     F3 + [XF, fremove("x2", "c"), fadmit2("re", ("a", "c"), ("x", "x2"))], {"x": T, "x2": T, "re": F}, IN3, {}),
    ("F4, removed by b and by c at one head: a and d sign the admission: two of the two others, concludes",
     F4 + [XF, fremove("x2", "c"), fadmit2("re", ("a", "d"), ("x", "x2"))], {"x": T, "x2": T, "re": T}, IN4 | {"AG"}, {}),
    ("F4, the same with a and c signing: c removed the key too, one voice: does not conclude",
     F4 + [XF, fremove("x2", "c"), fadmit2("re", ("a", "c"), ("x", "x2"))], {"x": T, "x2": T, "re": F}, IN4, {}),
    ("F4: two of the three others sign it: strictly more than half of three, two voices: concludes",
     F4 + [XF, fadmit("re", ("a", "c"), "x")], {"x": T, "re": T}, IN4 | {"AG"}, {"x": "open"}),
    ("F4: one other alone: one voice, does not conclude", F4 + [XF, fadmit("re", ("a",), "x")], {"x": T, "re": F}, IN4,
     {"x": "open"}),
    ("F4: the author and one other: one voice, does not conclude", F4 + [XF, fadmit("re", ("a", "b"), "x")], {"x": T, "re": F},
     IN4, {"x": "open"}),
    ("FQ, quorum:2/3: the author and one other sign it: one voice, does not conclude (two of three without the rule)",
     FQ + [XF, fadmit("re", ("a", "b"), "x", "quorum:2/3")], {"x": T, "re": F}, IN3, {"x": "open"}),
    ("FQ: the two others sign it: concludes", FQ + [XF, fadmit("re", ("a", "c"), "x", "quorum:2/3")], {"x": T, "re": T},
     IN3 | {"AG"}, {"x": "open"}),
    ("FF, founder_only: a plain member removes, the founder alone re-admits: one voice, does not conclude",
     FF + [XF, fadmit("re", ("a",), "x", "founder_only")], {"x": T, "re": F}, IN3, {"x": "open"}),
    ("FF2, founder_only with two founders: a plain member removes, both founders re-admit: two voices, concludes",
     FF2 + [fremove("x", "c"), fadmit("re", ("a", "b"), "x", "founder_only")], {"x": T, "re": T}, IN3 | {"AG"}, {"x": "open"}),
    ("FF2: a founder removes, both founders sign: the author no voice, one voice, does not conclude",
     FF2 + [fremove("x", "b"), fadmit("re", ("a", "b"), "x", "founder_only")], {"x": T, "re": F}, IN3, {"x": "open"}),
    ("F3: a re-seating is no such admission: the author apart is the lift's own rule, and two objections lift it",
     F3 + [XF, FO("o1", "a"), FO("o2", "c"), FRS(("o1", "o2"), "c")], {"x": T, "rs": T}, IN3 | {"AG"}, {"x": "lifted"}),
    ("F3: the removal withdrawn, the admission is ordinary: the author's signature counts, two of three, concludes",
     F3 + [XF, fwd("w", "b"), fadmit("re", ("a", "b"), "x", names=("w",))], {"x": T, "w": T, "re": T}, IN3 | {"AG"}, {}),
    ("F3: the removal lifted, the admission of the key already seated is ordinary: concludes on the author's signature",
     F3 + [XF, FO("o1", "a"), FO("o2", "c"), FRS(("o1", "o2")), fadmit("re", ("a", "b"), "rs")], {"x": T, "rs": T, "re": T},
     IN3 | {"AG"}, {"x": "lifted"}),
    ("F3: a second removal (another member's, a) after the lift binds the admission again",
     F3 + [XF, FO("o1", "a"), FO("o2", "c"), FRS(("o1", "o2")), fremove("x2", "a", "rs"), fadmit("re", ("a", "b"), "x2")],
     {"x": T, "rs": T, "x2": T, "re": F}, IN3, {"x": "lifted", "x2": "open"}),
    ("F3: a removal by a, an admission by b and c: a is the author, two voices, concludes",
     F3 + [fremove("x", "a"), fadmit("re", ("b", "c"), "x")], {"x": T, "re": T}, IN3 | {"AG"}, {"x": "open"}),
    # R4, the author's seat: where the author holds none, an admission is counted as usual
    ("F2: the other member acks, the author leaves, then the other alone re-admits: the author holds no seat, an ordinary "
     "admission, one of one, concludes",
     F2 + [XF, fack("k", "a"), fleave("lv", "b", ("x", "k")), fadmit("re", ("a",), "x", names=("k", "lv"))], {"x": T, "lv": T, "re": T},
     {"a", "AG"}, {}),
    ("F2: the same, the author still holds its seat: does not conclude (the case before)",
     F2 + [XF, fack("k", "a"), fadmit("re", ("a",), "x")], {"x": T, "re": F}, {"a", "b"}, {}),
    # R2: the author's own end: its leaving, with and without a receipt of another member
    ("F3: the author leaves with no ack: the removal is out of force, the agent's key holds its seat again",
     F3 + [XF, fleave("lv", "b")], {"x": T, "lv": T}, {"a", "c", "AG"}, {}),
    ("F3: the author leaves, c's ack came before and has no end in its past: a member's receipt keeps the removal",
     F3 + [XF, fack("k", "c"), fleave("lv", "b")], {"x": T, "lv": T}, {"a", "c"}, {}),
    ("F3: the author leaves, the ack comes after the leaving and has the end in its past: it keeps nothing",
     F3 + [XF, fleave("lv", "b"), fack("k", "c", names=("x", "lv"))], {"x": T, "lv": T}, {"a", "c", "AG"}, {}),
    ("F3: the author's own ack keeps nothing", F3 + [XF, fack("k", "b"), fleave("lv", "b")], {"x": T, "lv": T}, {"a", "c", "AG"}, {}),
    ("F3: the agent's own ack keeps nothing", F3 + [XF, fack("k", "AG"), fleave("lv", "b")], {"x": T, "lv": T}, {"a", "c", "AG"}, {}),
    ("F3: the author removed by the other two, no ack: the removal is out of force, the key holds its seat again",
     F3 + [XF, ST.unseat("cu", "a", "b", "member", "g", "group", ("x",), head=("x",), policy="cosigned_act", cosigners=("c",))],
     {"x": T, "cu": T}, {"a", "c", "AG"}, {}),
    # R5: an admission and a lone removal concurrent at one head leave the key removed
    ("F3: an admission at the head the removal names, concurrent with it: the admission concludes and the key is out",
     F3 + [XF, fadmit("re", ("a", "b", "c"), "ag")], {"x": T, "re": T}, IN3, {"x": "open"}),
    ("F3: the same admission by one member: it does not conclude, the key is out", F3 + [XF, fadmit("re", ("a",), "ag")],
     {"x": T, "re": F}, IN3, {"x": "open"}),
    ("F3: an admission before the removal, which names it: the removal cuts it, the key is out",
     F3 + [fadmit("j", ("a", "b", "c"), "ag"), fremove("x", "b", "j")], {"j": T, "x": T}, IN3, {"x": "open"}),
    ("A: a moderator's removal and a concurrent admission of the key at the founding head: the key is out",
     A + [XA, admit("j", "AG", ("m1", "m2"), "lm", "agent")], {"x": T, "j": T}, {"m1", "m2", "MOD"}, {"x": "open"}),
    # the community: R3 and R4 alike
    ("A: the moderator withdraws its lone removal: the seat is back, no new admission",
     A + [XA, ST.withdraw("w", "MOD", "x", ("x",))], {"x": T, "w": T}, {"m1", "m2", "MOD", "AG"}, {}),
    ("A: a member's withdrawal of the moderator's removal concludes nothing",
     A + [XA, ST.withdraw("w", "m1", "x", ("x",))], {"x": T, "w": F}, {"m1", "m2", "MOD"}, {}),
    ("A: a stranger's withdrawal of it concludes nothing", A + [XA, ST.withdraw("w", "z", "x", ("x",))], {"x": T, "w": F},
     {"m1", "m2", "MOD"}, {}),
    ("A: the withdrawal after the lift: the key is back, and nothing changes",
     A + [XA, O1, O2, RSA, ST.withdraw("w", "MOD", "x", ("x", "rs"))], {"x": T, "rs": T, "w": T}, {"m1", "m2", "MOD", "AG"}, {}),
    # CHANGED (no second bite): MOD's second removal concludes nothing, so the withdrawal of the first leaves the key in
    ("A: the withdrawal of the first removal after a second removal of the same author that concluded nothing: the key is in",
     A + [XA, O1, O2, RSA, X2, ST.withdraw("w", "MOD", "x", ("x", "rs"))], {"x": T, "rs": T, "x2": F, "w": T}, {"m1", "m2", "MOD", "AG"}, {}),
    ("A: the two persons re-admit the key, the moderator's removal in its past: the author out of the base, two of two "
     "voices: concludes", A + [XA, admit("re", "AG", ("m1", "m2"), "x", "agent")], {"x": T, "re": T}, {"m1", "m2", "MOD", "AG"},
     {"x": "open"}),
    ("A: one person alone: one voice, does not conclude", A + [XA, admit("re", "AG", ("m1",), "x", "agent")], {"x": T, "re": F},
     {"m1", "m2", "MOD"}, {"x": "open"}),
    ("A: the moderator and one person sign it: the moderator no voice, one voice, does not conclude",
     A + [XA, admit("re", "AG", ("MOD", "m1"), "x", "agent")], {"x": T, "re": F}, {"m1", "m2", "MOD"}, {"x": "open"}),
    ("Q, a room of two: the author's removal binds the key's re-admission: the other member alone cannot admit the key "
     "again, the author's signature being no voice", QG[:3] + [admit("re", "AG", ("q1", "q2"), "x", "agent")], {"x": T, "re": F},
     {"q1", "q2"}, {"x": "open"}),
]
# the overturn's "more than half" over an EVEN base (a family of five, b removes the agent: the four others are the base), and a
# lone removal's hold on a re-admission read at two concurrent tips (the fold): the re-admission and an unrelated counted change
# (another person's admission) are the two tips; with two voices besides the author the agent is seated in the fold, with one
# other voice and the author's it is not (the author is no voice) and the removal stands
F5 = fam(("a", "b", "c", "d", "e"))
IN5 = {"a", "b", "c", "d", "e"}
F4Q = fam(("a", "b", "c", "d"), "quorum:2/4")      # two voices meet the protocol; the author, apart, is none of them
SB_N1 = ST.offer("n1", "a", "E", "member", "g", "group", ("ag",), head=("ag",), policy="cosigned_act", cosigners=("c", "E"))
CASES += [
    ("F5: b removes the agent; two of the four others object (c, d): not more than half, the window stays open and the re-seating concludes nothing",
     F5 + [fremove("x", "b"), FO("oc", "c"), FO("od", "d"), reseat("rs", "c", "AG", "x", "x", ("oc", "od"))],
     {"x": T, "rs": F}, IN5, {"x": "open"}),
    ("F5: three of the four others object (c, d, e): more than half, lifted, and the re-seating concludes",
     F5 + [fremove("x", "b"), FO("oc", "c"), FO("od", "d"), FO("oe", "e"), reseat("rs", "c", "AG", "x", "x", ("oc", "od", "oe"))],
     {"x": T, "rs": T}, IN5 | {"AG"}, {"x": "lifted"}),
    ("F4Q, two tips: b's removal and a re-admission of the key signed by a and c (two voices besides the author) on one tip, another "
     "person's admission (E) on the other: the agent is seated in the fold, E waits",
     F4Q + [fremove("x", "b"), fadmit("re", ("a", "c"), "x", "quorum:2/4"), SB_N1], {"x": T, "re": T, "n1": T}, IN4 | {"AG"}, {"x": "open"}),
    ("F4Q, two tips: the re-admission signed by a and the author b: one other voice, the author is no voice, short of the two the protocol asks: "
     "it concludes nothing, the removal stands, E is seated on the one tip that counts",
     F4Q + [fremove("x", "b"), fadmit("re", ("a", "b"), "x", "quorum:2/4"), SB_N1], {"x": T, "re": F, "n1": T}, IN4 | {"E"}, {"x": "open"}),
]
SEAT_PLANTS = ("agent_unread", "moderator_unread", "author_voice", "agent_voice", "lift_over_all", "restores_unseated", "agent_counted_over",
               "lift_no_floor", "lift_base_lift_head", "lift_base_removal_head",
               "family_standing_unread", "family_receipt_unread", "withdraw_unread", "withdraw_by_key", "binding_unread",
               "binding_floor_unread", "binding_seat_unread", "binding_any_removal", "binding_one_author",
               "second_bite_unread", "second_bite_any_holder", "second_bite_withdrawn_lifted", "second_bite_closes_count", "lift_half_lifts")


def read(S, concl, wins):
    Q = ST.Seats(S)
    return ({i: bool(S.C.get(i)) for i in concl}, set(Q.roster(OBJ)),
            {w: WN.outcome(S, w, "recount") for w in wins})


def answers(rows, concl, wins):
    return read(CK.concluded(CK.kept(list(rows)), RULE), concl, wins)


def orders(rows):
    tail = rows[1:]
    if len(tail) <= 6:
        return [list(p) for p in itertools.permutations(tail)]
    rnd = random.Random(len(tail))
    out = [tail[::-1]]
    for _ in range(40):
        p = list(tail)
        rnd.shuffle(p)
        out.append(p)
    return out


def with_tables(change):
    """The adversary table with the window tables changed by `change(WINDOWS)`; the tables are restored."""
    saved, mut = copy.deepcopy(WN.WINDOWS), set(WN.MUT)
    try:
        change(WN.WINDOWS)
        return [t for t in WN.adversary_table() if t["needs"] is not None and not t["holds"]["recount"]]
    finally:
        WN.WINDOWS.clear(); WN.WINDOWS.update(saved)
        WN.MUT.clear(); WN.MUT.update(mut)


def clause(window, where, **kw):
    def change(W):
        v, how, over, out = W[window][where][0]
        W[window][where] = ((v, kw.get("how", how), kw.get("over", over), out),)
    return change


TABLE_PLANTS = (
    ("fallback_of_all", clause("moderation_fallback", "at_close", how="strict")),
    ("fallback_no_floor", clause("moderation_fallback", "at_close", how=("voted", 1, 2, 0, "against"))),
    ("overturn_all", clause("moderation_overturn", "at_once", over="all")),
    ("overturn_whole_roster", lambda W: WN.MUT.add("overturn_whole_roster")),
    ("vote_beside_answer", lambda W: WN.MUT.add("vote_beside_answer")),
    ("overturn_no_floor", clause("moderation_overturn", "at_once", how=("more", 1, 2, 0))),
)


def main():
    problems, n_orders = [], 0
    for name, rows, concl, roster, wins in CASES:
        got = answers(rows, concl, wins)
        if got != (concl, roster, wins):
            problems.append("%s: got %s, expected %s" % (name, got, (concl, roster, wins)))
        for p in orders(rows):
            n_orders += 1
            if read(CK.arrive([rows[0]] + p, RULE), concl, wins) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in p]))
                break
    caught = 0
    for plant in SEAT_PLANTS:
        ST.MUT.add(plant); WN.MUT.add(plant)
        try:
            hit = [name for name, rows, concl, roster, wins in CASES if answers(rows, concl, wins) != (concl, roster, wins)]
        finally:
            ST.MUT.discard(plant); WN.MUT.discard(plant)
        caught += bool(hit)
        print("  plant %-18s %s" % (plant, "caught by: %s" % hit[0] if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % plant)
    table = WN.adversary_table()
    checks = [t for t in table if t["needs"] is not None]
    for t in checks:
        if not t["holds"]["recount"]:
            problems.append("adversary table, recount BROKEN: %s: %s" % (t["window"], t["case"]))
    broke = {h: sum(not t["holds"][h] for t in checks) for h in WN.RULES}
    tcaught = 0
    for plant, change in TABLE_PLANTS:
        hit = with_tables(change)
        tcaught += bool(hit)
        print("  plant %-18s %s" % (plant, "caught by %d rows, first: %s" % (len(hit), hit[0]["case"]) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("table plant %s not caught" % plant)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d arrival orders, %d of %d planted breaks in the seat rule caught; adversary table %d rows, "
          "%d checks, broken under recount %d, void %d, contest %d; %d of %d planted breaks in the tables caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), n_orders, caught, len(SEAT_PLANTS),
             len(table), len(checks), broke["recount"], broke["void"], broke["contest"], tcaught, len(TABLE_PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
