#!/usr/bin/env python3
"""
check_family_lone_admit.py: one member of a family admits a person after a window, when every key of that person's seat is lost
(CC 3.3.4 "A member whose keys are lost", CC 3.1.3.2, CC 3.3.6.4, CC 4.5.13; the Constitution's rulings of 2026-12-25).
The rules are FAMILY_LONE_ADMIT.md; each case below is a case of its section 7, with the answer derived there from the text
(never from this model's output).

    the model   seat.py: family_lone_reason (the conditions in the page's order), family_lone_landings (a landing that
                stands seats its person: Seats recs, the tips, landed_change), family_lone_state (the page's answer),
                shape_word's family arm (a counted family admission states no word and is `cosigned_act`; a stated
                `family_lone_admit` is the window's, never a count's), lone_admit_secs (the window's length from the record
                at the proposal's head); window.py: WINDOWS["family_lone_admit"], lone_admit_spec, lone_concluder
    the answer  Seats, Refused, Contested, Pending, Nothing(reason), Waits(row), and who is a member at a reader that holds
                every row (a seated person; a lost key's seat stays; a counted removal's result)

Part 1  every case of the page, read in the order given, in reverse, and in five other seeded arrival orders: one answer each.
Part 2  planted breaks: each switches one reading off (seat.MUT), and must change at least one case; the first 23 are the draft's
        planted breaks, the last one for each ruling of 2026-12-25.
Part 3  the acts row for a family's admission and the word a counted row takes.

The crate replays the cases from `fixture` (tools/kernel_fixtures.py: family_lone_admit.json).

    python3 -I check_family_lone_admit.py      exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import window as WN  # noqa: E402
import key_end as KE  # noqa: E402

CK = ST.CK
DAY = 86400
W = 3 * DAY                      # 259 200: the floor of the window (72 h)
EXP = 20 * DAY                   # a proposal's `expires_at`, 20 days after its instant 0 (at most 30)
RULE = lambda r, P, past: WN.rule(r, P, past)


# ---- the rows ------------------------------------------------------------------------------------------------------
def fam(members=("A", "X"), proto="majority", founders=("A",), **kw):
    """The family's founding record: A signs, the others cosign; A is its founder. `kw`: record members (the window's)."""
    return ST.found("g", "A", members, {"founder": founders}, cosigners=tuple(members[1:]), group_kind="family",
                    family_key_id="FK", consensus_protocol=proto, **kw)


def P(i="p", signer="A", to="K", head="g", exp=EXP, at=0, role=None, names=()):
    return ST.proposal(i, signer, to, "g", head, exp, role=role, asserted_at=at, names=names)


def AC(i="ac", signer="K", p="p", role=None, names=()):
    return dict(ST.answer(i, signer, p, "g", names=names), role=role)


def DEC(i="dc", signer="K", p="p"):
    return ST.decline(i, signer, p)


def H(i="h", signer="A", p="p", at=0, names=()):
    r = WN.receipt(i, signer, p, at)
    r = dict(r, names=tuple(r["names"]) + tuple(names))
    if at is None: r = {k: v for k, v in r.items() if k != "at"}
    return r


def L(i="l", signer="A", p="p", rec="h", says="landed", at=W, names=("ac",)):
    r = WN.landing(i, signer, p, rec, says, at, names=names)
    if at is None: r = {k: v for k, v in r.items() if k != "at"}
    return r


def OB(i, signer, p="p", names=(), says="raised"):
    return WN.answer(i, signer, p, says, names=names)


def REM(i, signer, k, cosigners, head=("g",), names=None):
    return ST.unseat(i, signer, k, "member", "g", "group", tuple(names if names is not None else head), head=tuple(head),
                     policy=None, cosigners=tuple(cosigners), counted="member")


def FADM(i, signer, k, cosigners, policy=None, names=("g", "p", "ac")):
    """A counted family admission of k (the joiner's acceptance cited)."""
    return ST.offer(i, signer, k, "member", "g", "group", tuple(names), head=("g",), policy=policy, cosigners=tuple(cosigners),
                    counted="member", asserted_at=100)


SA = ST.offer("SA", "A", ("A",), "self", "@", "self")                       # A's own device list
AA2 = ST.offer("aa2", "A", "A2", "self", "SA", "group", ("SA",), head=("SA",), policy="self_roster_add", counted="self",
               cosigners=("A2",))                                            # A's second device
BASE = [fam(), P(), AC()]


def lone(land_at=W, held_at=0, extra=(), names=("ac",), g=None, **kw):
    """A, X; A proposes K, K accepts, A holds at `held_at` and lands at `land_at`."""
    return [g or fam(**kw), P(), AC(), H(at=held_at), L(at=land_at, names=names)] + list(extra)


DEVICE = [SA, AA2]                                       # the rows that make A2 a live device of A
LONG = lambda secs: dict(lone_admit_window_secs=secs)    # the family's own window member

# ---- the cases (the page's section 7): (number, name, rows, wanted) ---------------------------------------------------
# wanted: {"state": {proposal: answer}, "member": {key: bool}}; an answer is ("Seats",), ("Refused",), ("Contested",),
# ("Pending",), ("Nothing", reason) or ("Waits", row). Every answer is written from the text.
SEATS, REFUSED, CONTESTED, PENDING = ("Seats",), ("Refused",), ("Contested",), ("Pending",)
N = lambda t: ("Nothing", t)
WAITS = lambda r: ("Waits", r)
CASES = []


def case(num, name, rows, state=None, member=None):
    CASES.append((num, name, list(rows), {"state": state or {}, "member": member or {}}))


GF = fam(("A", "B", "C", "X"))                                   # four members, X the lost key
GFO = fam(("A", "B", "X"), proto="founder_only")                 # founder_only: A the founder

case("1", "A and X; A proposes K, K accepts, A holds at 0 and lands at 4 days, none object: Seats; the lost key's seat stays",
     lone(4 * DAY), {"p": SEATS}, {"K": True, "A": True, "X": True})
case("2", "the landing one second short of the window: the landing concludes nothing, Pending", lone(W - 1), {"p": PENDING}, {"K": False})
case("3", "the landing at exactly the window: Seats ('at least')", lone(W), {"p": SEATS}, {"K": True})
case("4", "the held row states no instant: not elapsed, Pending", lone(held_at=None), {"p": PENDING}, {"K": False})
case("5", "the landing states no instant: not elapsed, Pending", lone(land_at=None), {"p": PENDING}, {"K": False})
case("6", "no acceptance by K: Nothing(no_acceptance)", [fam(), P(), H(), L(names=())], {"p": N("no_acceptance")}, {"K": False})
case("7", "the acceptance restates another role: Nothing(membership_acceptance_mismatch)",
     [fam(), P(), AC(role="founder"), H(), L()], {"p": N("membership_acceptance_mismatch")}, {"K": False})
case("8", "X objects before the landing, A and X: Refused at once, no window",
     [fam(), P(), AC(), OB("o", "X"), H(), L(says="refused", names=("ac", "o"))], {"p": REFUSED}, {"K": False})
case("8b", "the same with no landing at all: Refused", [fam(), P(), AC(), OB("o", "X")], {"p": REFUSED}, {"K": False})
case("9", "A, B, C, X; B alone objects (one of three others): Refused",
     [GF, P(), AC(), OB("o", "B"), H(), L(says="refused", names=("ac", "o"))], {"p": REFUSED}, {"K": False})
case("9b", "and a landing that states landed over that objection concludes nothing: still Refused",
     [GF, P(), AC(), OB("o", "B"), H(), L(names=("ac", "o"))], {"p": REFUSED}, {"K": False})
case("10", "A's other device objects: the proposer's person is no other member: Seats",
     DEVICE + [fam(), P(), AC(), OB("o", "A2", names=("aa2",)), H(), L(names=("ac", "o"))], {"p": SEATS}, {"K": True})
case("11", "B signs a held row of its own, an assent and a chat message, and no objection: Seats",
     [GF, P(), AC(), H("hb", "B"), OB("as", "B", says="assent"), ST.R("m", "msg", "B", ("p",)), H(), L(names=("ac", "as", "m", "hb"))],
     {"p": SEATS}, {"K": True})
case("12", "an outsider and K itself object: not members, Seats",
     [fam(), P(), AC(), OB("o", "Z"), OB("ok", "K"), H(), L(names=("ac", "o", "ok"))], {"p": SEATS}, {"K": True})
case("13", "B's objection names the landing: it has the landing in its past, counts for nothing: Seats",
     lone(extra=[OB("o", "B", names=("l",))], g=GF), {"p": SEATS}, {"K": True})
case("14", "B's objection concurrent with the landing: counted again with it, the landing does not stand: Contested, K not seated",
     lone(extra=[OB("o", "B")], g=GF), {"p": CONTESTED}, {"K": False})
case("15", "B objects, then withdraws the objection before the landing: it still stops that proposal (ruling 2): Refused",
     [GF, P(), AC(), OB("o", "B"), ST.withdraw("wo", "B", "o", ("o",)), H(), L(names=("ac", "o", "wo"))], {"p": REFUSED}, {"K": False})
RMA = REM("rm", "B", "A", "C")                                                   # B and C remove A: two voices
case("16", "B and C remove A (counted); the landing has the removal in its past: Nothing(proposer_gone)",
     [GF, P(), AC(), RMA, H(), L(names=("ac", "rm"))], {"p": N("proposer_gone")}, {"K": False, "A": False})
case("17", "A resigns, the resignation in the landing's past: Nothing(proposer_gone)",
     [GF, P(), AC(), ST.resignation("rs", "A", "g", ("g",)), H(), L(names=("ac", "rs"))], {"p": N("proposer_gone")}, {"K": False})
case("18a", "A's removal concurrent with the landing, the reader does not hold the removal: Seats (ruling 3)",
     [GF, P(), AC(), H(), L()], {"p": SEATS}, {"K": True})
case("18b", "the same and the reader holds the removal: the person is not seated from the removal's head on (ruling 3)",
     [GF, P(), AC(), H(), L(), RMA], {"p": N("proposer_gone")}, {"K": False, "A": False})
case("19", "the proposal signed by A's second device, which is then revoked; A holds and lands: the seat is the person's: Seats",
     DEVICE + [fam(), P(signer="A2", names=("aa2",)), AC(), KE.revoke("rv", "A2", 100, ("aa2", "p")), H(), L(names=("ac", "rv"))],
     {"p": SEATS}, {"K": True, "A": True})
case("20", "founder_only; the proposer B is no founder: Nothing(not_a_proposal)",
     [GFO, P(signer="B"), AC(), H(signer="B"), L(signer="B")], {"p": N("not_a_proposal")}, {"K": False})
case("21", "founder_only; founder A proposes, nobody objects: Seats", [GFO, P(), AC(), H(), L()], {"p": SEATS}, {"K": True})
case("22", "founder_only; founder A proposes, plain member B objects: Refused",
     [GFO, P(), AC(), OB("o", "B"), H(), L(says="refused", names=("ac", "o"))], {"p": REFUSED}, {"K": False})
case("23", "K's decline in the landing's past and no acceptance: Nothing(membership_declined)",
     [fam(), P(), DEC(), H(), L(names=("dc",))], {"p": N("membership_declined")}, {"K": False})
case("24", "K accepted and declined, neither withdrawn: Nothing(membership_reply_conflict)",
     [fam(), P(), AC(), DEC(), H(), L(names=("ac", "dc"))], {"p": N("membership_reply_conflict")}, {"K": False})
case("25", "K accepted, then withdrew the acceptance, no decline: Nothing(membership_acceptance_withdrawn)",
     [fam(), P(), AC(), ST.withdraw("wa", "K", "ac", ("ac",)), H(), L(names=("ac", "wa"))],
     {"p": N("membership_acceptance_withdrawn")}, {"K": False})
case("26", "K's decline concurrent with the landing: judged over its own past: Seats",
     lone(extra=[DEC()]), {"p": SEATS}, {"K": True})
case("27", "A withdraws the proposal before the landing: Nothing(membership_proposal_expired)",
     [fam(), P(), AC(), ST.withdraw("wp", "A", "p", ("p",)), H(), L(names=("ac", "wp"))],
     {"p": N("membership_proposal_expired")}, {"K": False})
case("28", "the landing signed at the proposal's `expires_at`: Nothing(membership_proposal_expired)",
     [fam(), P(exp=W), AC(), H(), L(at=W)], {"p": N("membership_proposal_expired")}, {"K": False})
case("29", "the proposal states no `expires_at`: Nothing(invalid_expiry)",
     [fam(), P(exp=None), AC(), H(), L()], {"p": N("invalid_expiry")}, {"K": False})
case("30", "K is already a member at the head: Nothing(already_member)",
     [fam(("A", "X", "K")), P(), AC(), H(), L()], {"p": N("already_member")}, {"K": True})
P2 = P("p2", "B"); AC2 = AC("ac2", p="p2"); H2 = H("h2", "B", "p2"); LB = lambda **kw: L("l2", "B", "p2", "h2", **kw)
case("31", "B proposed K again and lands it with the first landing in its past: Nothing(already_member); K seated by the first",
     [GF, P(), AC(), H(), L(), P2, AC2, H2, LB(names=("ac2", "l"))], {"p": SEATS, "p2": N("already_member")}, {"K": True})
case("32", "two proposals for K by A and B land concurrently, no objection: Seats, K one seat",
     [GF, P(), AC(), H(), L(), P2, AC2, H2, LB(names=("ac2",))], {"p": SEATS, "p2": SEATS}, {"K": True})
case("33", "A signs the held row, B signs the landing: Nothing(not_concluder)",
     [GF, P(), AC(), H(), L(signer="B")], {"p": N("not_concluder")}, {"K": False})
RMB = REM("rb", "A", "B", "C")                                  # A and C remove B: B is no member at the head the proposal names
case("34", "the landing's signer B was removed at the proposal's head; B signs the held row and the landing: Nothing(not_concluder)",
     [GF, RMB, P(head="rb", names=("rb",)), AC(), H(signer="B"), L(signer="B")], {"p": N("not_concluder")}, {"K": False})
FM3 = fam(("A", "B", "X"))
case("35", "a counted admission of K by A and B, no word, K accepted: Seats by the count (cosigned_act)",
     [FM3, P(), AC(), FADM("c", "A", "K", ("B", "K"))], member={"K": True})
case("36", "a counted admission states `family_lone_admit`, signed by every member: Nothing",
     [FM3, P(), AC(), FADM("c", "A", "K", ("B", "X", "K"), policy="family_lone_admit")], member={"K": False})
case("37", "a counted admission states `community_invite`: Nothing",
     [FM3, P(), AC(), FADM("c", "A", "K", ("B", "K"), policy="community_invite")], member={"K": False})
LA = lone(g=fam(("A", "X")))
case("38", "A, X and K after the landing; A alone removes X (naming the landing): Nothing, the floor is two voices",
     LA + [REM("r", "A", "X", (), head=("l",), names=("l",))], member={"K": True, "X": True})
case("39", "the same; A and K remove X, naming the landing: X is removed (K counts)",
     LA + [REM("r", "A", "X", ("K",), head=("l",), names=("l",))], member={"K": True, "X": False})
case("40", "the same; A and K remove X naming only the earlier head: K is no member there: Nothing",
     LA + [REM("r", "A", "X", ("K",), head=("g",), names=("g",))], member={"K": True, "X": True})
case("40b", "the same, the landing in the removal's past though it names the earlier head: K is no member at that head: Nothing",
     LA + [REM("r", "A", "X", ("K",), head=("g",), names=("g", "l"))], member={"K": True, "X": True})
AGR = ST.offer("rg", "K", "K", "registered", "K", "self", identity=("agent",))
case("41", "the subject K is an agent key: Nothing(not_a_proposal)",
     [fam(), AGR, P(names=("rg",)), AC(), H(), L()], {"p": N("not_a_proposal")}, {"K": False})
# the subject's kind is asked of the proposal, the row that would give the seat (KEY_KIND.md 4, 5a): K with a list of three keys, the first taken
# off by the two others. A record that the removed first key then signs of itself takes nothing from the person: the family lets them in, by
# the second key's acceptance. A proposal that itself names the record places an agent, which the window never seats
KSK = ST.offer("SK", "K", ("K",), "self", "@", "self")
KK2 = ST.offer("k2", "K", "K2", "self", "SK", "group", ("SK",), head=("SK",), policy="self_roster_add", counted="self", cosigners=("K2",))
KK3 = ST.offer("k3", "K", "K3", "self", "SK", "group", ("k2",), head=("k2",), policy="self_roster_add", counted="self",
               cosigners=("K2", "K3"))
KOFF = ST.unseat("offk", "K2", "K", "self", "SK", "group", ("k3",), head=("k3",), policy="self_roster_evict", counted="self",
                 cosigners=("K3",))
KAG = ST.offer("rg", "K", "K", "registered", "K", "self", ("offk",), identity=("agent",))
case("41b", "the subject K is a person whose first key was taken off its list; their second key accepts: Seats",
     [fam(), KSK, KK2, KK3, KOFF, P(names=("offk",)), AC(signer="K2"), H(), L()], {"p": SEATS}, {"K": True})
case("41c", "the same, and the removed first key then says it is an agent's: Seats, the record takes nothing from the person",
     [fam(), KSK, KK2, KK3, KOFF, KAG, P(names=("offk",)), AC(signer="K2"), H(), L()], {"p": SEATS}, {"K": True})
case("41c3", "the same, the record named by the acceptance and so in the landing's past, the proposal not naming it: Seats (the seat's kind is asked "
     "of the proposal alone)", [fam(), KSK, KK2, KK3, KOFF, KAG, P(names=("offk",)), AC(signer="K2", names=("rg",)), H(), L()], {"p": SEATS}, {"K": True})
# the seat's own kind is given by the proposal too, never by the landing: with the record in the landing's past and not in the proposal's, K's
# seat is a person's place, and K's voice counts in the family (the removal is signed by A and K's second key: two voices of three)
case("41c4", "the same (the record in the landing's past and not in the proposal's), and A and K's second key then remove X, naming the landing: "
     "X is removed (K's seat is a person's place, so K counts)",
     [fam(), KSK, KK2, KK3, KOFF, KAG, P(names=("offk",)), AC(signer="K2", names=("rg",)), H(), L(),
      REM("r", "A", "X", ("K2",), head=("l",), names=("l",))], {"p": SEATS}, {"K": True, "X": False})
case("41c2", "the same, the proposal itself naming that record: it places an agent: Nothing(not_a_proposal)",
     [fam(), KSK, KK2, KK3, KOFF, KAG, P(names=("offk", "rg")), AC(signer="K2"), H(), L()], {"p": N("not_a_proposal")}, {"K": False})
case("41d", "the subject's first key, still on its list, says it is an agent's, and the proposal names the record: Nothing(not_a_proposal)",
     [fam(), KSK, KK2, KK3, dict(KAG, names=()), P(names=("k3", "rg")), AC(), H(), L()], {"p": N("not_a_proposal")}, {"K": False})
case("41e", "the same, the proposal not naming the record: a person's seat (a word the seating row does not have in its past changes nothing)",
     [fam(), KSK, KK2, KK3, dict(KAG, names=()), P(names=("k3",)), AC(), H(), L()], {"p": SEATS}, {"K": True})
case("42", "the proposal's role is `founder`: Nothing(not_a_proposal) (ruling 6)",
     [fam(), P(role="founder"), AC(role="founder"), H(), L()], {"p": N("not_a_proposal")}, {"K": False})
case("43a", "the family states 10 days; landing at 5 days: Pending", lone(5 * DAY, **LONG(10 * DAY)), {"p": PENDING}, {"K": False})
case("43b", "the family states 10 days; landing at 10 days: Seats", lone(10 * DAY, **LONG(10 * DAY)), {"p": SEATS}, {"K": True})
case("44a", "the family states 24 h; landing at 24 h: Pending (72 h applies)", lone(DAY, **LONG(DAY)), {"p": PENDING}, {"K": False})
case("44b", "the family states 24 h; landing at 72 h: Seats", lone(W, **LONG(DAY)), {"p": SEATS}, {"K": True})
case("45a", "the family states 31 days, the proposal ends at 30 days: the landing at 30 days is at the end: Nothing(membership_proposal_expired)",
     [fam(**LONG(31 * DAY)), P(exp=30 * DAY), AC(), H(), L(at=30 * DAY)], {"p": N("membership_proposal_expired")}, {"K": False})
case("45b", "and at 31 days: after the end: Nothing(membership_proposal_expired), never Seats",
     [fam(**LONG(31 * DAY)), P(exp=30 * DAY), AC(), H(), L(at=31 * DAY)], {"p": N("membership_proposal_expired")}, {"K": False})
case("46", "the landing names a proposal not held: Waits(proposal)", [fam(), AC(), H(), L()], {"p": WAITS("p")}, {"K": False})
case("47", "the founding record is not held: Waits(founding record)", [P(), AC(), H(), L()], {"p": WAITS("g")})
case("48", "A's second device signs the held row and the landing: any live device of the proposer: Seats (ruling 4)",
     DEVICE + [fam(), P(), AC(), H(signer="A2", names=("aa2",)), L(signer="A2", names=("ac", "aa2"))], {"p": SEATS}, {"K": True})
# A's second device, admitted by the family's count by a row that has the device's own `agent` record in its past: a machine's place (KEY_KIND.md
# 5a), so there it signs as itself and no act of it is A's (5b)
RA2 = ST.offer("ra2", "A2", "A2", "registered", "A2", "self", identity=("agent",))
FAB = fam(("A", "B", "X"))
SEATED2 = DEVICE + [FAB, RA2, P("p2", to="A2"), AC("ac2", "A2", "p2"), FADM("ag2", "A", "A2", ("B",), names=("g", "p2", "ac2", "ra2", "aa2"))]
case("48b", "the same device, which the family has seated as a machine, signs the held row and the landing: no member's: Nothing(not_concluder)",
     SEATED2 + [P(head="ag2"), AC(), H(signer="A2"), L(signer="A2")], {"p": N("not_concluder")}, {"K": False})
case("48c", "and A holds and lands under A's first key beside that seat: Seats", SEATED2 + [P(head="ag2"), AC(), H(), L()], {"p": SEATS}, {"K": True})
case("49", "the held row by A's second device, the landing by A: two keys, not the same key: Nothing(not_concluder)",
     DEVICE + [fam(), P(), AC(), H(signer="A2", names=("aa2",)), L(signer="A", names=("ac", "aa2"))], {"p": N("not_concluder")}, {"K": False})
case("50", "B signs a held row and a landing of A's proposal: another member's: Nothing(not_concluder)",
     [GF, P(), AC(), H(signer="B"), L(signer="B")], {"p": N("not_concluder")}, {"K": False})
case("51", "B signs the held row, A the landing naming it: the landing's prev is not its own signer's: Nothing(not_concluder)",
     [GF, P(), AC(), H(signer="B"), L(signer="A")], {"p": N("not_concluder")}, {"K": False})
case("52a", "the record states a non-number: 72 h applies; landing at 5 days: Seats",
     lone(5 * DAY, **LONG("ten days")), {"p": SEATS}, {"K": True})
case("52b", "the record states a non-number; landing at 72 h less a second: Pending",
     lone(W - 1, **LONG("ten days")), {"p": PENDING}, {"K": False})
case("52c", "the record states 1 hour; landing at 1 hour: Pending (never shorter than 72 h)", lone(3600, **LONG(3600)), {"p": PENDING}, {"K": False})
case("52d", "the record states a boolean: not a number: 72 h; landing at 72 h: Seats", lone(W, **LONG(True)), {"p": SEATS}, {"K": True})
FC = ST.offer("rc", "A", (), "record", "g", "group", ("g",), head=("g",), policy=None, counted="founder", lone_admit_window_secs=10 * DAY)
GO = fam(("A", "X"), proto="founder_only")
case("53a", "a record change states 10 days; the proposal names the change's head: 10 days: landing at 5 days is Pending",
     [GO, FC, P(head="rc", names=("rc",)), AC(), H(), L(at=5 * DAY)], {"p": PENDING}, {"K": False})
case("53b", "and at 10 days: Seats", [GO, FC, P(head="rc", names=("rc",)), AC(), H(), L(at=10 * DAY)], {"p": SEATS}, {"K": True})
case("53c", "a proposal that names the founding record's head (the change is in its past, not its head): 72 h; landing at 5 days: Seats",
     [GO, FC, P(names=("rc",)), AC(), H(), L(at=5 * DAY)], {"p": SEATS}, {"K": True})
P1_ = P("p1"); AC1 = AC("ac1", p="p1")
case("54", "two proposals for K by A; X objects to the first only; A lands both: the first Refused, the second Seats, K one seat",
     [fam(), P1_, AC1, P("p2", "A"), AC2, OB("o", "X", "p1"), H("h1", "A", "p1"), H("h2", "A", "p2"),
      L("l1", "A", "p1", "h1", "refused", names=("ac1", "o")), L("l2", "A", "p2", "h2", "landed", names=("ac2",))],
     {"p1": REFUSED, "p2": SEATS}, {"K": True})
case("54b", "the objection names the first proposal only; the second lands: K is seated by it, and the first, read at a reader that holds the landing, finds K already a member (line 3 before line 8)",
     [fam(), P1_, AC1, P("p2", "A"), AC2, OB("o", "X", "p1"), H("h2", "A", "p2"), L("l2", "A", "p2", "h2", "landed", names=("ac2",))],
     {"p1": N("already_member"), "p2": SEATS}, {"K": True})
case("54c", "the second landing has the objection to the first proposal in its past: it stops only the proposal it names, so the second seats K",
     [fam(), P1_, AC1, P("p2", "A"), AC2, OB("o", "X", "p1"), H("h2", "A", "p2"), L("l2", "A", "p2", "h2", "landed", names=("ac2", "o"))],
     {"p1": N("already_member"), "p2": SEATS}, {"K": True})
case("8c", "an objection beats a wait for the window: refused before any time passes",
     [fam(), P(), AC(), H(), OB("o", "X"), L(says="refused", at=0, names=("ac", "o"))], {"p": REFUSED}, {"K": False})


# ---- reading --------------------------------------------------------------------------------------------------------
NAME = {"seats": "Seats", "refused": "Refused", "contested": "Contested", "pending": "Pending"}


def norm(got):
    kind, x = got
    if kind in NAME: return (NAME[kind],)
    return ("Nothing", x) if kind == "nothing" else ("Waits", x)


def read(rows, order, want_state=()):
    """The state the rows give in arrival order `order` (a list of the rows), and the answers asked."""
    ST.forget_memos()
    for m in (ST._PERSON_IN, ST._LANDING_FORCE, ST._GROUP_MEMO, ST._STRICT_MEMO, ST._STAND_MEMO):
        m.clear()
    ST.PRESENT.append(False)
    try:
        S = CK.arrive(order, RULE)
        out = {"state": {}, "member": {}}
        for pid in want_state:
            out["state"][pid] = norm(ST.family_lone_state(S, pid, offered=order))
        mem = ST.Seats(S).holders("member", "g") if "g" in S.by else frozenset()
        out["mem"] = mem
        return out
    finally:
        ST.PRESENT.pop()


def orders(rows, k=5):
    rng = random.Random(len(rows) * 7919 + 17)
    outs = [list(rows), list(rows)[::-1]]
    for _ in range(k):
        x = list(rows); rng.shuffle(x); outs.append(x)
    return outs


def ask(rows, want, order):
    got = read(rows, order, tuple(want["state"]))
    bad = []
    for pid, w in want["state"].items():
        if got["state"].get(pid) != w: bad.append("%s: %s, not %s" % (pid, got["state"].get(pid), w))
    for k, w in want["member"].items():
        if (k in got["mem"]) != w: bad.append("member %s: %s, not %s" % (k, k in got["mem"], w))
    return bad


def part1():
    bad = 0
    for num, name, rows, want in CASES:
        # a case that names a proposal asks its state; a counted-row case asks members only
        diff = []
        for i, order in enumerate(orders(rows)):
            d = ask(rows, want, order)
            if d: diff.append((i, d))
        if diff:
            bad += 1
            print("FAIL %s %s" % (num, name))
            for i, d in diff[:2]: print("     order %d: %s" % (i, "; ".join(d)))
    print("Part 1. %d cases, each in 7 arrival orders: %s" % (len(CASES), "all as written" if not bad else "%d differ" % bad))
    return bad


# ---- part 2: planted breaks -----------------------------------------------------------------------------------------
PLANTS = [
    ("objection_majority", "1 one objection of several is not enough"),
    ("window_default_short", "2 no window: a landing at once seats"),
    ("lone_landing_unread", "2 a landing that stands seats nobody"),
    ("acceptance_unread", "3 no acceptance needed"),
    ("proposer_end_unread", "4 the proposer's seat ended before the landing and it still seats"),
    ("any_member_opens", "5 any member opens it under founder_only"),
    ("lone_ends_old_seat", "6 the lone admission ends an old seat"),
    ("lone_late_objection_counts", "7 an objection that has the landing in its past still stops it"),
    ("lone_concurrent_unread", "8 an objection concurrent with the landing is not counted again"),
    ("proposer_objects", "9 the proposer's other device counts as an objection"),
    ("assent_objects", "10 an assent of another member stops it"),
    ("window_floor_unread", "11 a window shorter than 72 h is kept"),
    ("lone_missing_instant_passed", "12 a missing instant reads as passed"),
    ("lone_landing_signer_free", "13 the landing signer differs from the held row's and still seats"),
    ("lone_word_counts", "14 a counted row stating family_lone_admit seats by its signatures"),
    ("family_word_required", "15 a counted family admission with no word concludes nothing"),
    ("decline_unread", "16 a decline in the landing's past is ignored"),
    ("acceptance_role_unread", "17 an acceptance restating another role is accepted"),
    ("expiry_unread", "18 a landing at or after expires_at seats"),
    ("second_landing_seats", "19 a second landing of an already seated person seats again"),
    ("lone_landing_all_heads", "20 K counted in a removal that names the earlier head"),
    ("family_floor_unread", "21 a removal of the lost seat on one voice after the landing"),
    ("lone_waits_unread", "22 a missing row reads as no row"),
    ("agent_subject_seats", "23 an agent subject seats by the window"),
    ("seated_agent_speaks", "48b a device the family has seated as a machine acts there as its person"),
    ("kind_from_held", "23b a subject whose agent record is in the landing's past and not in the proposal's is no proposal"),
    ("landing_head_unread", "R1 the landing is no roster head"),
    ("lone_objection_withdrawal_read", "R2 a withdrawn objection no longer stops"),
    ("lone_beside_removal_unread", "R3 a removal of the proposer concurrent with the landing changes nothing"),
    ("lone_beside_resignation", "R3 a resignation of the proposer concurrent with the landing is read as a concurrent removal"),
    ("lone_exclusion_by_key", "R3b the others leave out the proposal's signing key alone, not the proposer's person"),
    ("window_versions_floor", "R8b versions of the record that differ read as none"),
    ("lone_force_outcome_only+landed_removal_bars", "R1b a landing is in force by the window's outcome alone, where a landing in force bars the older head"),
    ("lone_resignation_unread", "R5 the person's own resignation after the landing ends nothing"),
    ("lone_signer_by_key", "R3 the landing's signer is read by key (a removal of the proposer's person beside the landing)"),
    ("any_member_concludes", "R4 any member holds and lands"),
    ("lone_proposer_by_key", "R4 the proposer's seat is read by key, not person"),
    ("lone_objection_any_proposal", "R5 an objection stops every proposal for the person"),
    ("role_unread", "R6 the founder role seats"),
    ("window_founding_record_only", "R8 the window read from the founding record alone"),
    ("window_version_unheaded", "R8 the window read from the newest version whatever the head"),
]


def signature(order_of=lambda rows: list(rows)):
    out = {}
    for num, name, rows, want in CASES:
        out[num] = ask(rows, want, order_of(rows))
    return out


# the case that shows a ruling's break with a device: the landing signed by A's second device beside a removal of A (R3)
case("55", "the landing signed by A's second device, a counted removal of A beside it, the reader holds both: not seated (ruling 3)",
     DEVICE + [GF, P(), AC(), H(signer="A2", names=("aa2",)), L(signer="A2", names=("ac", "aa2")), RMA], {"p": N("proposer_gone")}, {"K": False})
case("56", "a counted removal of the proposer AFTER the landing (the landing in its past) changes nothing for K: Seats",
     [GF, P(), AC(), H(), L(), REM("rl", "B", "A", ("C", "X"), head=("l",), names=("l",))], {"p": SEATS}, {"K": True, "A": False})


case("57", "a counted removal of X (not the proposer) beside the landing: both stand, K seated beside it",
     [GF, P(), AC(), H(), L(), REM("rx", "A", "X", "B")], {"p": SEATS}, {"K": True, "X": False, "A": True})


case("58", "A's resignation concurrent with the landing, the reader holds both: changes nothing, the person is seated (ruled)",
     [GF, P(), AC(), H(), L(), ST.resignation("rs", "A", "g", ("g",))], {"p": SEATS}, {"K": True, "A": False})


DEV = DEVICE
case("59", "the proposal signed by A's second device, an objection from A's member key: the proposer's PERSON is no other member: Seats",
     DEV + [fam(), P(signer="A2", names=("aa2",)), AC(), OB("o", "A"), H(signer="A2", names=("aa2",)),
            L(signer="A2", names=("ac", "o", "aa2"))], {"p": SEATS}, {"K": True})
case("60", "the same proposal, an objection from B: another member: Refused",
     DEV + [GF, P(signer="A2", names=("aa2",)), AC(), OB("o", "B"), H(signer="A2", names=("aa2",)),
            L(signer="A2", says="refused", names=("ac", "o", "aa2"))], {"p": REFUSED}, {"K": False})
RC1 = ST.offer("rc1", "A", (), "record", "g", "group", ("g",), head=("g",), policy=None, counted="founder", lone_admit_window_secs=10 * DAY)
RC2 = ST.offer("rc2", "A", (), "record", "g", "group", ("g",), head=("g",), policy=None, counted="founder", lone_admit_window_secs=20 * DAY)
FORK = [GO, RC1, RC2, P(head=("rc1", "rc2"), names=("rc1", "rc2"), exp=25 * DAY), AC(), H()]
case("61", "two versions of the record stand at the head, 10 days and 20 days: the longest, 20 days: the landing at 12 days is Pending",
     FORK + [L(at=12 * DAY)], {"p": PENDING}, {"K": False})
case("62", "and the landing at 20 days: Seats", FORK + [L(at=20 * DAY)], {"p": SEATS}, {"K": True})
case("63", "a landing contested by a concurrent objection is no roster head: a removal of X by A and C naming the earlier head, with the landing in its past, counts",
     [GF, P(), AC(), H(), L(), OB("o", "B"), REM("rx", "A", "X", "C", head=("g",), names=("g", "l"))], {"p": CONTESTED}, {"K": False, "X": False})
FM3B = fam(("A", "B", "X"))
LND = [FM3B, P(), AC(), H(), L()]
case("68", "a second landing of K that has the first in its past has a line of the page against it: no roster head: a removal of X by A and C naming the first landing counts",
     [GF, P(), AC(), H(), L(), P2, AC2, H2, LB(names=("ac2", "l")), REM("rx", "A", "X", ("B", "C"), head=("l",), names=("l", "l2"))],
     {"p": SEATS, "p2": N("already_member")}, {"K": True, "X": False})
case("64", "K resigns after the landing: no longer a member", LND + [ST.resignation("rk", "K", "g", ("l",))], {"p": SEATS}, {"K": False, "A": True})
case("65", "K is removed by two voices with the landing in its past: out", LND + [REM("rk", "A", "K", "B", head=("l",), names=("l",))],
     {"p": SEATS}, {"K": False})
case("66", "K resigns and is then admitted again by an ordinary count: a member",
     LND + [ST.resignation("rk", "K", "g", ("l",)), P("p2", "A", head="l", names=("rk",)), AC("ac2", p="p2"),
            ST.offer("c2", "A", "K", "member", "g", "group", ("l", "rk", "p2", "ac2"), head=("l",), policy=None, cosigners=("B", "K"),
                     counted="member", asserted_at=100)], {"p": SEATS}, {"K": True})
case("67", "K withdraws the acceptance after the landing: a growth already admitted is never re-judged: the landing stands, K stays",
     LND + [ST.withdraw("wa", "K", "ac", ("ac", "l"))], {"p": SEATS}, {"K": True})


def part2():
    base = signature()
    clean = sorted(n for n, d in base.items() if d)
    caught, missed = 0, []
    for mut, what in PLANTS:
        muts = mut.split("+")
        for m_ in muts: ST.MUT.add(m_); WN.MUT.add(m_)
        try:
            sig = signature()
        finally:
            for m_ in muts: ST.MUT.discard(m_); WN.MUT.discard(m_)
        hit = sorted(n for n in sig if sig[n] != base[n])
        if hit: caught += 1
        else: missed.append((mut, what))
        print("  %-34s %s  %s" % (mut, "caught by" if hit else "NOT CAUGHT", ", ".join(hit[:6])))
    print("Part 2. %d planted breaks, %d caught%s" % (len(PLANTS), caught, "" if not missed else "; not caught: " + ", ".join(m for m, _ in missed)))
    return len(missed)


# ---- part 3 ---------------------------------------------------------------------------------------------------------
ACTS_QUERIES = [
    (("admit", "member", "family"), (("cosigned_act", "family_lone_admit"), "row")),
    (("remove", "member", "family"), (("cosigned_act",), "fixed")),
    (("admit", "agent", "family"), (("cosigned_act",), "fixed")),
    (("admit", "member", "community"), (("cosigned_act", "community_invite"), "row")),
]


def part3():
    bad = 0
    for q, want in ACTS_QUERIES:
        got = ST.policy_for(*q)
        if got != want and not (q == ("admit", "member", "community") and got is not None):
            bad += 1; print("FAIL acts row %s: %s, not %s" % (q, got, want))
    print("Part 3. the acts rows: %s" % ("as written" if not bad else "%d differ" % bad))
    return bad


def main():
    b1 = part1()
    b2 = part2()
    b3 = part3()
    bad = b1 + b2 + b3
    print("RESULT check_family_lone_admit: %d cases, %d planted breaks%s" % (
        len(CASES), len(PLANTS), " all as written and all caught" if not bad else ", %d differences" % bad))
    return 1 if bad else 0


# ---- the fixture the crate replays --------------------------------------------------------------------------------------
def fixture(with_refs):
    """The fixture `family_lone_admit.json`: each case's rows (every object a reference), the reference table, the answer
    wanted for each proposal and the members wanted at a reader that holds every row."""
    out = {"floor_secs": W, "cases": []}
    for num, name, rows, want in CASES:
        refs = {}
        enc = with_refs(rows, refs)
        # a held row and a landing state their instant as `asserted_at` too (the crate reads that, in the law's ticks)
        for e in enc:
            if e["kind"] in ("receipt", "landing") and "at" in e: e["asserted_at"] = e["at"]
        out["cases"].append({"number": num, "name": name, "rows": enc, "refs": refs,
                             "state": {k: list(v) for k, v in want["state"].items()},
                             "member": dict(want["member"])})
    return out


if __name__ == "__main__":
    sys.exit(main())
