#!/usr/bin/env python3
"""check_key_in_room.py: who a key is in a room (KEY_IN_ROOM.md), the cases written by hand.

The world: a private room g of five, m1 to m4 moderators and q, that has seated the agent's key AG (check_room_keys.PV). AG is also on m1's own device list, by a
row that names no record of it, and m1b is m1's second device. In every room but g, AG is m1's device; in g it signs as itself.

    python3 -I check_key_in_room.py      exit 1 on any difference
"""
import os, random, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_room_keys as CR  # noqa: E402
import seat as ST  # noqa: E402
import window as WN  # noqa: E402
CK = ST.CK
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test who signs, over a roster's counts; the lock has its own checks
T, F = True, False
SM1, AAG = CR.SM1, CR.AAG
M1B = ST.offer("am1b", "m1", "m1b", "self", "Sm1", "group", ("aAG",), head=("aAG",), policy="self_roster_add", counted="self", cosigners=("m1b", "AG"))
LIST = [SM1, AAG, M1B]                       # m1's list: m1, AG and m1b
BASE = CR.PV + LIST                          # g, q's admission, AG's admission `ag`; m1's list
LN = ("am1b",)                               # named by every act below, so that the list is in its past
M = ("m1", "m2", "m3", "m4")


def resign(i, k, head="ag", names=LN): return ST.resignation(i, k, "g", (head,), names)
def out(i, k, target, names=()): return ST.withdraw(i, k, target, tuple(names) + LN)


XAG = CR.remove("xag", "AG", ("m1", "m2", "m3"), ("ag",), "agent")                                # the room's count removes the agent
LONE = CR.lone("x", "m2", "AG", ("ag",))                                                           # m2 alone removes it
# (name, rows, {row: concluded}, {(key, scope): seated, or a window's opener: its outcome})
CASES = [
    ("the agent resigns while its seat stands: its own seat ends, and m1, whose list names its key, keeps seat and duty",
     BASE + [resign("r", "AG")], {"r": T}, {("AG", "agent"): F, ("m1", "member"): T, ("m1", "moderate"): T}),
    ("the agent withdraws the admission that seats it: the same", BASE + [out("r", "AG", "ag", ("ag",))], {"r": T},
     {("AG", "agent"): F, ("m1", "member"): T, ("m1", "moderate"): T}),
    ("the agent resigns after the room has removed it: it has no stay of its own there, so the row ends nothing",
     BASE + [XAG, resign("r", "AG", "xag")], {"xag": T, "r": F}, {("AG", "agent"): F, ("m1", "member"): T, ("m1", "moderate"): T}),
    ("the agent resigns after m2 alone has removed it: the same", BASE + [LONE, resign("r", "AG", "x")], {"x": T, "r": F},
     {("AG", "agent"): F, ("m1", "member"): T, ("m1", "moderate"): T}),
    ("the agent withdraws m1's founding seat: it is no act of m1", BASE + [out("r", "AG", "g", ("ag",))], {}, {("AG", "agent"): T, ("m1", "member"): T, ("m1", "moderate"): T}),
    ("m1 resigns under the first key: m1 is out, and the agent stays", BASE + [resign("r", "m1")], {"r": T},
     {("AG", "agent"): T, ("m1", "member"): F, ("m1", "moderate"): F}),
    ("m1 resigns under the second device: the same", BASE + [resign("r", "m1b")], {"r": T}, {("AG", "agent"): T, ("m1", "member"): F, ("m1", "moderate"): F}),
    ("another member resigns: nothing of m1 and nothing of the agent", BASE + [resign("r", "m2")], {"r": T},
     {("AG", "agent"): T, ("m1", "member"): T, ("m2", "member"): F}),
]


# ---- the taking back of a person's row: a ballot in a window that counts those who voted ------------------------------------------------------
def ballots(taker=None, beside=False):
    """m2 opens the members' decision on a moderation fallback; m1 and m2 vote for it and m3 against; `taker` has taken m1's ballot back in the
    landing's past, or beside it, and then it is one against one."""
    vs = [dict(WN.answer("v_" + k, k, "pz", w), names=("pz",) + LN) for k, w in (("m1", "for"), ("m2", "for"), ("m3", "against"))]
    tb = [out("tb", taker, "v_m1", ("v_m1",))] if taker else []
    return BASE + [WN.opener("pz", "m2", "moderation_fallback", "g", ("ag",))] + vs + tb + [WN.receipt("w", "m2", "pz", 0),
        WN.landing("Ld", "m2", "pz", "w", "fallback", WN.secs("moderation_fallback"), tuple(v["id"] for v in vs) + tuple(() if beside else (t["id"] for t in tb)))]


CASES += [
    ("m1 and m2 vote for the fallback and m3 against: decided", ballots(), {"Ld": T}, {"pz": "fallback"}),
    ("m1 takes the ballot back under the first key: one against one, not decided", ballots("m1"), {"tb": T}, {"pz": "!fallback"}),
    ("m1 takes the ballot back under the second device: the same", ballots("m1b"), {"tb": T}, {"pz": "!fallback"}),
    ("the agent, whose key m1's list names, takes m1's ballot back: it takes nothing back, and the decision stands", ballots("AG"), {"tb": F}, {"pz": "fallback"}),
    ("m1 takes the ballot back beside the landing: contested", ballots("m1", True), {"tb": T, "Ld": T}, {"pz": "contested"}),
    ("m1's second device does, beside the landing: the same", ballots("m1b", True), {"tb": T, "Ld": T}, {"pz": "contested"}),
]


# ---- a vote on a row of its own is read at its own row (2b): a lift's objection, signed by m1's device before or after the room seated it --------
M1C = ST.offer("am1c", "m1", "m1c", "self", "Sm1", "group", ("am1b",), head=("am1b",), policy="self_roster_add", counted="self", cosigners=("m1c", "m1b", "AG"))


def objected(when, by="m1c"):
    """m2 alone removes AG; m1's device m1c, m3 and m4 object, and a lift names the three: three of the four others. The room seats m1c as an agent
    `when`: never, before its objection and in that objection's past, or after it and in the lift's past."""
    x = CR.lone("x", "m2", "AG", ("ag",))
    seat = CR.admit("as", "m1c", M, ("x",), "agent")
    o = lambda k, extra=(): dict(WN.answer("o_" + k, k, "x", "object", ("x", "am1c") + tuple(extra)))
    os_ = [o(by, ("as",) if when == "before" else ()), o("m3"), o("m4")]
    l = CR.lift("rs", "m3", "AG", "x", ("x",) if when == "never" else ("as",), tuple(a["id"] for a in os_))
    return BASE + [M1C, x] + ([] if when == "never" else [seat]) + os_ + [dict(l, names=tuple(l["names"]) + ("am1c",))]


CASES += [
    ("a lift: m1's device objects with m3 and m4, and the room never seated it: carried", objected("never"), {"rs": T}, {("AG", "agent"): T}),
    ("the room seated that device as an agent before it objected: its own word, two of four: not carried", objected("before"), {"rs": F}, {("AG", "agent"): F}),
    ("the room seated it after it had objected, and before the lift: the objection was m1's and stays m1's: carried", objected("after"), {"rs": T}, {("AG", "agent"): T}),
]


def taken_back(taker, known=True):
    """m1, m3 and m4 object to m2's lone removal of AG; `taker` takes m1's objection back, in the lift's past or (`known` false) beside the lift."""
    rows = objected("never", "m1"); l = rows[-1]
    tb = out("tb", taker, "o_m1", ("o_m1", "am1c"))
    return rows[:-1] + [tb, dict(l, names=tuple(l["names"]) + (("tb",) if known else ()))]


CASES += [
    ("m1 takes the objection back before the lift: two of four, not carried", taken_back("m1"), {"tb": T, "rs": F}, {("AG", "agent"): F}),
    ("m1's second device takes it back: the same", taken_back("m1b"), {"tb": T, "rs": F}, {("AG", "agent"): F}),
    ("another member takes it back: nothing, and the lift stands", taken_back("m3"), {"tb": F, "rs": T}, {("AG", "agent"): T}),
    ("m1 takes it back, and the lift does not have that in its past: the lift stands as it was counted", taken_back("m1", False), {"tb": T, "rs": T}, {("AG", "agent"): T}),
]


# ---- a key that no list names, seated as a machine and as a member (4): the member's seat is in the base at all times, and the key never votes for it --
def both(signers, end=None, seat=True):
    """The room of five (m1 to m4 and q) seats the key z as an agent and then as a member; `end`: its machine's seat is over (the room's count, or z's own
    leaving) before `signers` admit y. The base is six with z's member's seat: four are needed of six (more than half)."""
    zg = CR.admit("zg", "z", M, ("ag",), "agent")
    zm = CR.admit("zm", "z", M, ("zg",))
    rows = BASE + [zg, zm]; h = "zm"
    if end == "count": rows.append(CR.remove("ze", "z", M, ("zm",), "agent")); h = "ze"
    if end == "own": rows.append(ST.withdraw("ze", "z", "zg", ("zm",)))
    a = CR.admit("ay", "y", signers, (h,))
    return rows + [dict(a, names=tuple(a["names"]) + (("ze",) if end == "own" else ()))]


CASES += [
    ("three of six with a key that is a member and a machine: not admitted", both(("m1", "m2", "m3")), {"zg": T, "zm": T, "ay": F}, {}),
    ("that key signs as the fourth: no voice, not admitted", both(("m1", "m2", "m3", "z")), {"ay": F}, {}),
    ("four of the six, without it: admitted", both(("m1", "m2", "m3", "m4")), {"ay": T}, {("y", "member"): T}),
    ("its machine's seat ended by the room's count: the base is six as before, three are not enough", both(("m1", "m2", "m3"), "count"), {"ze": T, "ay": F}, {}),
    ("and it still casts no vote for the seat", both(("m1", "m2", "m3", "z"), "count"), {"ay": F}, {("z", "member"): T, ("z", "agent"): F}),
    ("its machine's seat ended by its own leaving: the same", both(("m1", "m2", "m3", "z"), "own"), {"ze": T, "ay": F}, {("z", "member"): T, ("z", "agent"): F}),
]


# ---- what a leaving ends (5): a person's ends every seat there that counts as theirs, a machine's its own -----------------------------------------
AB1 = CR.admit("ab1", "m1b", M, ("ag",))                                       # m1's second device is a member too: two seats, one person
AC1 = CR.admit("ac1", "m1c", M, ("ab1",), "agent")                             # and the room seats m1's third device as an agent
TWO = BASE + [M1C, dict(AB1, names=("ag", "am1b")), dict(AC1, names=("ab1", "am1c"))]
CASES += [
    ("m1 is seated by two keys and resigns under the first: both seats end, and the agent's seat of m1's third device stays",
     TWO + [resign("r", "m1", "ac1", ("am1c",))], {"r": T}, {("m1", "member"): F, ("m1b", "member"): F, ("m1", "moderate"): F, ("m1c", "agent"): T, ("AG", "agent"): T}),
    ("m1b was seated before it was put on m1's list, and consented as itself; m1 resigns under the first: that seat counts as m1's by then, and ends too",
     BASE + [dict(AB1, names=("ag",)), resign("r", "m1", "ab1")], {"r": T}, {("m1", "member"): F, ("m1b", "member"): F, ("m1", "moderate"): F}),
    ("the same under the second", TWO + [resign("r", "m1b", "ac1", ("am1c",))], {"r": T},
     {("m1", "member"): F, ("m1b", "member"): F, ("m1", "moderate"): F, ("m1c", "agent"): T}),
    ("m1 is seated by two keys and resigns under the first, naming nothing of the list, which the reader holds: both seats end",
     TWO + [resign("r", "m1", "ac1", ())], {"r": T}, {("m1", "member"): F, ("m1b", "member"): F, ("m1", "moderate"): F, ("m1c", "agent"): T}),
    ("the third device, which the room has seated as an agent, resigns: its own seat ends and no other",
     TWO + [resign("r", "m1c", "ac1", ("am1c",))], {"r": T}, {("m1", "member"): T, ("m1b", "member"): T, ("m1", "moderate"): T, ("m1c", "agent"): F}),
    ("a key that is a member and a machine, on no list, resigns: its machine's seat ends, and the member's seat is no machine's to lay down",
     both(("m1",))[:-1] + [resign("r", "z", "zm")], {"r": T}, {("z", "agent"): F, ("z", "member"): T}),
]


# ---- the consent to a machine's seat is the key's own (5): a key that two persons' lists hold, in each shape of a consent ------------------------
SM2 = ST.offer("Sm2", "m2", ("m2",), "self", "@", "self")
W12 = [ST.offer("am%dw" % i, "m%d" % i, "w", "self", "Sm%d" % i, "group", (h,), head=(h,), policy="self_roster_add", counted="self", cosigners=("w",) + c)
       for i, h, c in ((1, "am1b", ("m1b",)), (2, "Sm2", ()))]
WN2 = ("am1w", "am2w")


def consents(shape, scope):
    """The room admits w, which m1's and m2's lists both name, in `scope`; w consents by `shape`: an acceptance that answers the proposal, or a standing
    acceptance that the admission names."""
    y = ST.accept("wy", "w", None, ("wp",) if shape == "answer" else ("ag",) + WN2, scope=scope, obj="g")
    if shape == "answer": y = dict(y, answers="wp")
    o = ST.offer("wg", "m1", "w", scope, "g", "group", ("ag", "wy") + WN2, head=("ag",), policy="community_invite", cosigners=("m2", "m3", "m4"), asserted_at=1)
    p = ST.proposal("wp", "m1", "w", "g", ("ag",), ST.PROPOSAL_MAX_SECONDS, asserted_at=0, names=WN2)
    return BASE + [SM2] + W12 + ([p] if shape == "answer" else []) + [y, o]


CASES += [
    ("a key on two persons' lists accepts an agent's seat by answering the proposal: seated", consents("answer", "agent"), {"wg": T}, {("w", "agent"): T}),
    ("the same by a standing acceptance", consents("standing", "agent"), {"wg": T}, {("w", "agent"): T}),
    ("the same key accepts a member's seat: it speaks for nobody, and is not seated", consents("answer", "member"), {}, {("w", "member"): F}),
    ("the same by a standing acceptance", consents("standing", "member"), {}, {("w", "member"): F}),
]


# ---- an invitation, and a reply to it, is taken back by its person, from any live device (3) ---------------------------------------------------------
SW_ = ST.offer("Sw", "w", ("w",), "self", "@", "self")
AWB = ST.offer("awb", "w", "wb", "self", "Sw", "group", ("Sw",), head=("Sw",), policy="self_roster_add", counted="self", cosigners=("wb",))


def invited(back=None, reply="decline", by="w"):
    """m1 invites w, whose list names a second device wb. w (or wb: `by`) declines and w accepts, or (`reply` another) w only accepts; `back` takes the decline, the
    acceptance or the invitation back. Then the room admits w with all of that in the admission's past."""
    p = ST.proposal("wp", "m1", "w", "g", ("ag",), ST.PROPOSAL_MAX_SECONDS, asserted_at=0, names=("awb",))
    d = [dict(ST.decline("wd", by, "wp"), names=("wp", "awb"))] if reply == "decline" else []
    y = dict(ST.accept("wy", "w", None, ("wp",) + tuple(r["id"] for r in d), scope="member", obj="g"), answers="wp")
    what = p if reply == "proposal" else d[0] if d else y
    tb = [ST.withdraw("tb", back, what["id"], (what["id"], "awb", "ag") + LN)] if back else []        # (an acceptance's names the room's newest change, H4)
    o = ST.offer("wg", "m1", "w", "member", "g", "group", ("ag", "wy", "awb") + tuple(r["id"] for r in d + tb), head=("ag",), policy="community_invite",
                 cosigners=("m2", "m3", "m4"), asserted_at=1)
    return BASE + [SW_, AWB, p] + d + [y] + tb + [o]


CASES += [
    ("w declines the invitation and accepts it: two replies that do not agree, not admitted", invited(), {"wg": F}, {("w", "member"): F}),
    ("w takes the decline back: admitted", invited("w"), {"tb": T, "wg": T}, {("w", "member"): T}),
    ("w's second device takes it back: the same", invited("wb"), {"tb": T, "wg": T}, {("w", "member"): T}),
    ("the second device declined, and the first takes it back: the same", invited("w", by="wb"), {"tb": T, "wg": T}, {("w", "member"): T}),
    ("another member takes it back: nothing", invited("m3"), {"tb": F, "wg": F}, {("w", "member"): F}),
    ("w accepts, and the second device takes the acceptance back before the admission: not admitted", invited("wb", "accept"), {"tb": T, "wg": F}, {("w", "member"): F}),
    ("w accepts, and m1 takes the invitation back before the admission: not admitted", invited("m1", "proposal"), {"tb": T, "wg": F}, {("w", "member"): F}),
    ("m1's second device takes the invitation back: the same", invited("m1b", "proposal"), {"tb": T, "wg": F}, {("w", "member"): F}),
    ("another member takes it back: nothing, and w is admitted", invited("m2", "proposal"), {"tb": F, "wg": T}, {("w", "member"): T}),
    ("the agent, whose key m1's list names, takes it back: nothing, and w is admitted", invited("AG", "proposal"), {"tb": F, "wg": T}, {("w", "member"): T}),
]


# ---- a person's own list of keys counts by key: an answer there is taken back by the key that gave it, and by no other device (CC 3.3.6.4) ------------
def objected_on_list(back=None):
    """m1 opens the removal of m1c from their own list of four; the devices AG and m1b object, which refuses it, and AG has cosigned m1b's row; `back` takes m1b's
    objection back."""
    op = dict(WN.opener("ope", "m1", "self_roster_evict", "Sm1", ("am1c",)), to=("m1c",))
    os_ = [WN.answer("ra", "AG", "ope", "object", ("ope",)), dict(WN.answer("rb", "m1b", "ope", "object", ("ope",)), cosigners=("AG",))]
    return BASE + [M1C, op] + os_ + ([ST.withdraw("tb", back, "rb", ("rb",))] if back else [])


CASES += [
    ("a removal from one's own list, and two other devices object: refused", objected_on_list(), {}, {"ope": "refused"}),
    ("one takes its objection back: open again", objected_on_list("m1b"), {"tb": T}, {"ope": "!refused"}),
    ("the device that opened it takes that objection back: no act of its own, and the removal stays refused", objected_on_list("m1"), {"tb": F}, {"ope": "refused"}),
    ("the device that cosigned the objection withdraws it: its row stands, and the answer is still the other key's", objected_on_list("AG"), {"tb": T}, {"ope": "refused"}),
]


def removal_asked(back=None, shape="row", beside=False, lander="m1b"):
    """m1 asks to remove m1c from their own list of four, by the one row that is the removal and opens its day; `back` withdraws that request, by a withdrawal row or
    (`shape` answer) an answer that says so; then `lander` lands it with that in the landing's past, or (`beside`) without."""
    q = dict(ST.unseat("uq", "m1", "m1c", "self", "Sm1", "group", ("am1c",), head=("am1c",), policy="self_roster_evict", counted="self"), window="self_roster_evict")
    w = [] if back is None else [ST.withdraw("w", back, "uq", ("uq",)) if shape == "row" else dict(WN.answer("w", back, "uq", "withdraw", ("uq",)), answers="uq", obj="Sm1")]
    return BASE + [M1C, q] + w + [WN.receipt("hh", lander, "uq", 0), WN.landing("Ld", lander, "uq", "hh", "landed", WN.secs("self_roster_evict"),
                                                                                  () if beside else tuple(x["id"] for x in w))]


CASES += [
    ("m1 asks to remove a device from their list, nobody objects, and another device lands it: landed", removal_asked(), {"Ld": T}, {"uq": "landed"}),
    ("m1 withdrew the request before the landing, by an answer: the landing concludes nothing", removal_asked("m1", "answer"), {"Ld": F}, {"uq": "refused"}),
    ("the same by a withdrawal of the row itself", removal_asked("m1"), {"w": T, "Ld": F}, {"uq": "refused"}),
    ("the device that asked lands what it withdrew: nothing either", removal_asked("m1", lander="m1"), {"Ld": F}, {"uq": "refused"}),
    ("m1 withdraws it beside the landing: contested", removal_asked("m1", beside=True), {"Ld": T}, {"uq": "contested"}),
    ("another device of m1 withdraws it: no voice, and it lands", removal_asked("m1b", lander="m1"), {"Ld": T}, {"uq": "landed"}),
    ("another device withdraws it beside the landing: the same", removal_asked("AG", beside=True), {"Ld": T}, {"uq": "landed"}),
    ("two other devices object, and one of them also withdraws the request, which is not its own: its objection counts, and nothing lands",
     removal_asked("m1b", lander="m1")[:-2] + [WN.answer("ra", "AG", "uq", "object", ("uq",)), WN.answer("rb", "m1b", "uq", "object", ("uq",))]
     + removal_asked("m1b", lander="m1")[-2:-1] + [WN.landing("Ld", "m1", "uq", "hh", "landed", WN.secs("self_roster_evict"), ("w", "ra", "rb"))],
     {"w": T, "Ld": F}, {"uq": "refused"}),
]


def addition_asked(back=None):
    """m1 asks to add m1k to their own list of four; `back` withdraws that request; then m1b and AG assent, with the withdrawal in their past: three of four. Then
    m1k votes in the room for y, as the third of five: m1's voice where the addition landed."""
    q = ST.offer("ak", "m1", "m1k", "self", "Sm1", "group", ("am1c",), head=("am1c",), policy="self_roster_add", counted="self", cosigners=("m1k",))
    w = [ST.withdraw("w", back, "ak", ("ak",))] if back else []
    ys = [ST.R(i, "answer", k, ("ak",) + tuple(x["id"] for x in w), obj="Sm1", of="ak", says="assent") for i, k in (("y1", "m1b"), ("y2", "AG"))]
    return BASE + [M1C, q] + w + ys + [dict(CR.admit("ay", "y", ("m1k", "m2", "m3"), ("ag",)), names=("ag", "ak", "y1", "y2"))]


CASES += [
    ("m1 asks to add a device to their list, and two others assent: it is m1's, and its vote counts", addition_asked(), {"ay": T}, {}),
    ("m1 withdrew the request before they assented: nothing is added", addition_asked("m1"), {"w": T, "ay": F}, {}),
    ("another device withdrew it: no voice, and the addition stands", addition_asked("m1b"), {"ay": T}, {}),
]


def addition_by_the_day(back=None):
    """The same request, whose day passes: m1b lands it, with the withdrawal by `back` in the landing's past. Then m1k votes in the room, as the third of five."""
    q = dict(ST.offer("ak", "m1", "m1k", "self", "Sm1", "group", ("am1c",), head=("am1c",), policy="self_roster_add", counted="self", cosigners=("m1k",)), window="self_roster_add")
    w = [ST.withdraw("w", back, "ak", ("ak",))] if back else []
    return BASE + [M1C, q] + w + [WN.receipt("hh", "m1b", "ak", 0), WN.landing("Ld", "m1b", "ak", "hh", "landed", WN.secs("self_roster_add"), tuple(x["id"] for x in w)),
                                  dict(CR.admit("ay", "y", ("m1k", "m2", "m3"), ("ag",)), names=("ag", "Ld"))]


CASES += [
    ("m1 asks to add a device, the day passes, and another device lands it: it is m1's, and its vote counts", addition_by_the_day(), {"Ld": T, "ay": T}, {"ak": "landed"}),
    ("m1 withdrew the request before the landing: the landing concludes nothing", addition_by_the_day("m1"), {"w": T, "Ld": F, "ay": F}, {"ak": "refused"}),
    ("another device withdrew it: no voice, and it lands", addition_by_the_day("AG"), {"Ld": T, "ay": T}, {"ak": "landed"}),
]


# who is presented as the signer of a request that several keys signed changes nothing: m1d, which m1's list has taken off, signs along
def asked_along(signer, cosigners):
    """The removal of m1c asked by a row that `signer` and `cosigners` sign; m1b lands it when its day has passed."""
    q = dict(ST.unseat("uq", signer, "m1c", "self", "Sm1", "group", ("xd",), head=("xd",), policy="self_roster_evict", counted="self", cosigners=cosigners), window="self_roster_evict")
    xd = ST.unseat("xd", "m1", "m1d", "self", "Sm1", "group", ("am1d",), head=("am1d",), policy="self_roster_evict", counted="self", cosigners=("m1b", "AG"))
    return BASE + [M1C, M1D, xd, q, WN.receipt("hh", "m1b", "uq", 0), WN.landing("Ld", "m1b", "uq", "hh", "landed", WN.secs("self_roster_evict"), ())]


M1D = ST.offer("am1d", "m1", "m1d", "self", "Sm1", "group", ("am1c",), head=("am1c",), policy="self_roster_add", counted="self", cosigners=("m1d", "m1b", "AG"))
CASES += [
    ("m1 asks to remove a device, and a key the list has taken off signs along: landed", asked_along("m1", ("m1d",)), {"uq": T, "Ld": T}, {"uq": "landed"}),
    ("the same row with that key presented as its signer: the same", asked_along("m1d", ("m1",)), {"uq": T, "Ld": T}, {"uq": "landed"}),
    ("that key asks alone: nothing is opened", asked_along("m1d", ()), {"uq": F, "Ld": F}, {}),
]


# An addition that has LANDED is not taken back by anybody: "An approval that is met stands against a withdrawal" (CC 3.3.6.4). The added device stays on the list, and
# signs for its person. In each world it votes in the room as the third of five, with the withdrawal in that row's past.
def withdrawn_after(who, key="m1c", names=("am1c",), rows=(), target="am1c"):
    w = ST.withdraw("w", who, target, (target,) + tuple(n for n in names if n != target))
    return BASE + [M1C] + list(rows) + [w, dict(CR.admit("ay", "y", (key, "m2", "m3"), ("ag",)), names=("ag", "w", target) + tuple(r["id"] for r in rows))]


_AK = addition_by_the_day()[len(BASE) + 1:-1]                  # the request, the held row and the landing
_YS = addition_asked()[len(BASE) + 1:-1]                        # the request and the two that assent
CASES += [
    ("m1 added a device by a count that was met, and later withdraws that addition, naming it alone: the device stays m1's", withdrawn_after("m1"), {"w": T, "ay": T}, {}),
    ("the same with the next change of the list in the withdrawal's past", withdrawn_after("m1", names=("am1d",), rows=(M1D,)), {"w": T, "ay": T}, {}),
    ("the same with the next change beside it", withdrawn_after("m1", rows=(M1D,)), {"w": T, "ay": T}, {}),
    ("another device withdraws the landed addition: the same", withdrawn_after("m1b"), {"ay": T}, {}),
    ("a device that cosigned it does: the same", withdrawn_after("AG"), {"ay": T}, {}),
    ("the added device itself does: the same, a list ends a place by its count", withdrawn_after("m1c"), {"ay": T}, {}),
    ("an addition that landed when its day had passed, and the withdrawal names the landing: it stays",
     withdrawn_after("m1", "m1k", ("Ld",), _AK, "ak"), {"Ld": T, "ay": T}, {"ak": "landed"}),
    ("the withdrawal is beside that landing: contested, and the device is on no list", withdrawn_after("m1", "m1k", (), _AK, "ak"), {"Ld": T, "ay": F}, {"ak": "contested"}),
    ("two others assented beside the withdrawal: the count is met, and it stays", withdrawn_after("m1", "m1k", (), _YS, "ak"), {"ay": T}, {}),
    ("the withdrawal names their assents: the same", withdrawn_after("m1", "m1k", ("y1", "y2"), _YS, "ak"), {"ay": T}, {}),
]


# ---- what the host says of records it only holds (`held_kinds`) is read for a seat in a room and not for a place on a list of keys (2c) -----------------
M1K = ST.offer("am1k", "m1", "m1k", "self", "Sm1", "group", ("am1b",), head=("am1b",), policy="self_roster_add", counted="self", cosigners=("m1k", "m1b", "AG"))
VOTE_K = [dict(CR.admit("ay", "y", ("m1k", "m2", "m3"), ("ag",)), names=("ag", "am1k"))]
CASES += [
    ("m1's further device votes in the room: m1's voice, three of five", BASE + [M1K] + VOTE_K, {"ay": T}, {}),
    ("the host holds a record of that key that says agent, which the row on m1's list does not name: still m1's device",
     BASE + [dict(M1K, held_kinds=(("m1k", ("agent",)),))] + VOTE_K, {"ay": T}, {}),
]


# ---- a family, where a member's seat does what `moderate` does in a community (7): a key the family has seated as an agent does not use it -------
import check_agent_removal as AR  # noqa: E402
CG = AR.fadmit("cg", ("a", "b"), "ag", who="c")                                # c, a member, is also admitted as an agent
CASES += [
    ("a family: a member removes the agent alone", AR.F3 + [AR.fremove("x", "b")], {"x": T}, {("AG", "agent"): F}),
    ("a member whose key the family has also seated as an agent removes another agent alone: no act of a member", AR.F3 + [CG, AR.fremove("x", "c", "cg")],
     {"cg": T, "x": F}, {("AG", "agent"): T, ("c", "member"): T, ("c", "agent"): T}),
    ("another member does it beside that seat: removed", AR.F3 + [CG, AR.fremove("x", "b", "cg")], {"x": T}, {("AG", "agent"): F, ("c", "agent"): T}),
]


# ---- the author a row states (2a, rule 1): a row that names somebody else than its signer signs as there is kept, and nobody's ----------------------
iss = lambda r, who: dict(r, author=who)          # (the wire's `iss`, a resignation's `member`)
AY = lambda who: [iss(dict(CR.admit("ay", "y", ("m2", "m1", "m4"), ("ag",)), names=("ag",) + LN), who)]
LX = lambda who: [iss(CR.lone("x", "m2", "AG", ("ag",)), who)]
def named_objection(who):
    return [iss(r, who) if r["id"] == "o_m3" else r for r in objected("never", "m1")]
def named_ballot(who):
    return [iss(r, who) if r["id"] == "v_m1" else r for r in ballots()]


CASES += [
    ("the agent signs a resignation that says m1 leaves: nobody's, and nobody leaves", BASE + [iss(resign("r", "AG"), "m1")], {"r": F},
     {("AG", "agent"): T, ("m1", "member"): T}),
    ("the agent signs its own", BASE + [iss(resign("r", "AG"), "AG")], {"r": T}, {("AG", "agent"): F, ("m1", "member"): T}),
    ("m1's second device signs m1's", BASE + [iss(resign("r", "m1b"), "m1")], {"r": T}, {("AG", "agent"): T, ("m1", "member"): F}),
    ("m2 signs a resignation that says m1 leaves: nobody's", BASE + [iss(resign("r", "m2"), "m1")], {"r": F}, {("m1", "member"): T, ("m2", "member"): T}),
    ("three of five admit y, the row stated as its signer's", BASE + AY("m2"), {"ay": T}, {("y", "member"): T}),
    ("the same row stated as m3's: its signer's name is another's, two of five", BASE + AY("m3"), {"ay": F}, {("y", "member"): F}),
    ("m2 removes the agent alone", BASE + LX("m2"), {"x": T}, {("AG", "agent"): F}),
    ("m2 signs a lone removal stated as m3's: nobody's act", BASE + LX("m3"), {"x": F}, {("AG", "agent"): T}),
    ("an objection m3 signs as m3: the lift is carried", named_objection("m3"), {"rs": T}, {("AG", "agent"): T}),
    ("the same stated as q's: no voice, two of four", named_objection("q"), {"rs": F}, {("AG", "agent"): F}),
    ("m1's ballot, stated as m1's: decided", named_ballot("m1"), {}, {"pz": "fallback"}),
    ("m1's ballot, stated as q's: nobody's, one against one", named_ballot("q"), {}, {"pz": "!fallback"}),
]


# ---- a seat is a name's (2c): what the first records of its key say, in the seating row's past or, where that holds none, held by the reader --------
ZP = ST.offer("rzp", "z", ("z",), "self", "@", "self")                                          # z's first record of a list of their own: a person's
ZA = ST.offer("rza", "z", "z", "registered", "z", "self", identity=("agent",))                    # z's record that says agent
def seated_z(scope="member", names=(), held=None, signers=("m1", "m2", "m3"), more=()):
    """The room of five (m1 to m4, q) admits z in `scope`, by a row that names `names`; the host states what the first records it holds of z say (`held`).
    Then `signers` admit y: three of five where z is a machine, three of six, which is not enough, where z is a person."""
    zs = CR.admit("zs", "z", M, ("ag",), scope)
    zs = dict(zs, names=tuple(zs["names"]) + tuple(names), **({} if held is None else {"held_kinds": (("z", held),)}))
    a = CR.admit("ay", "y", signers, ("zs",))
    return BASE + [ZP, ZA] + [zs, dict(a, names=tuple(a["names"]) + tuple(more))]


CASES += [
    ("the admission of z has z's agent record in its past, and no other: an agent, and three of five admit y", seated_z(names=("rza",)), {"zs": T, "ay": T}, {}),
    ("it has z's person's record: a person, three of six", seated_z(names=("rzp",)), {"zs": T, "ay": F}, {}),
    ("it has both: one of them is a person's, so a person", seated_z(names=("rza", "rzp")), {"ay": F}, {}),
    ("the same stated as an agent's seat by the host: still a person's", seated_z("agent", names=("rza", "rzp")), {"zs": T, "ay": F}, {}),
    ("the admission's past has z's person's record, and the host says agent of the ones it holds: the past decides, a person", seated_z(names=("rzp",), held=("agent",)),
     {"zs": T, "ay": F}, {}),
    ("a silent row, and every first record the reader holds says agent: an agent", seated_z(held=("agent",)), {"zs": T, "ay": T}, {}),
    ("a silent row, and one the reader holds is a person's: a person", seated_z(held=()), {"ay": F}, {}),
    ("the same stated as an agent's seat: still a person's", seated_z("agent", held=()), {"ay": F}, {}),
    ("a silent row with no record of the key held: as the host states it, a member", seated_z(), {"ay": F}, {}),
    ("the same stated as an agent's: an agent", seated_z("agent"), {"ay": T}, {}),
    ("a later row that names z's agent record changes nothing in the seat", seated_z(held=(), more=("rza",)), {"ay": F}, {}),
    ("z signs as the third of the five, seated by a silent row as an agent: no voice", seated_z(held=("agent",), signers=("m1", "m2", "z")), {"ay": F}, {}),
]


# ---- acts about somebody: whose post, whose key, whose officer (3) ---------------------------------------------------------------------------------
import check_acts_by_person as AP  # noqa: E402
P1SEAT = ST.offer("ags", "p2", "p1b", "agent", "g", "group", ("g",), head=("g",), policy="community_invite", cosigners=("p3", "p4", "p1b"))


def reviewed(seated, about="post"):
    """p1 holds `review`. p2 takes down a post that p1's second device p1b wrote in the room, or withholds that key; p1 reverses it. The person an act is against
    never reverses it: with the device seated as an agent the post, and the key, are the agent's and not p1's."""
    h = "ags" if seated else "g"
    rows = AP.ROSTERS + [AP.P1B, AP.room(("a1b",))] + ([P1SEAT] if seated else [])
    post = CK.row("c1", "post", "p1b", (h,), room="g")
    act = AP.act("td", AP.TDK, "p2", (h,), ("c1",), of="c1")
    return rows + [post, act, AP.act("rc", "reconsideration:new_evidence", "p1", (h,), ("td",), cites=("td",), outcome="reversed")]


RA_ = ST.offer("rA2", "A2", "A2", "registered", "A2", "self", identity=("agent",))


def officer(word):
    """The affiliation's one officer is A. Their device A2 is admitted as a member, by a row that has A2's own `agent` record in its past (a machine's place) or
    not; A2 signs the affiliation's takedown, and the designated official O countersigns."""
    a1o = ST.offer("a1o", "A", ("A2",), "member", "a1", "group", ("a1b", "aA2") + (("rA2",) if word else ()), head=("a1b",), cosigners=("A2",), counted=ST.OFFICER)
    return [AP.SO, AP.O2, AP.a1_row(), AP.A1B, AP.SA, AP.AA2, RA_, a1o, AP.B1, AP.act("atd", AP.TDK, "A2", ("a1o",), ("b1",), obj="a1", of="b1", cosigners=("O",))]


CASES += [
    ("a moderator reverses the takedown of a post their own device wrote: the person it is against, no", reviewed(False), {"td": T, "rc": F}, {}),
    ("the room has seated that device as an agent, and the post is the agent's: they reverse it", reviewed(True), {"ags": T, "td": T, "rc": T}, {}),
    ("an affiliation's act by its officer's device, countersigned: the officer's", officer(False), {"a1o": T, "atd": T}, {}),
    ("the same device in an agent's place there: no officer's act", officer(True), {"a1o": T, "atd": F}, {}),
]


# ---- a window reads it as every count does (7): an answer, and who opens and lands, by a key that is a member and a machine, on no list -----------
ZG_, ZM_ = CR.admit("zg", "z", M, ("ag",), "agent"), CR.admit("zm", "z", M, ("zg",))


def in_window(second, opener="m2", lander=None):
    """The room of five has seated z as an agent and as a member. `opener` opens the members' decision, m1 and `second` vote for it and m3 against: two to one,
    or one to one where the second vote is nobody's. `lander` (else the opener) holds and lands it."""
    lander = lander or opener
    vs = [dict(WN.answer("v_" + k, k, "pz", w), names=("pz",) + LN) for k, w in (("m1", "for"), (second, "for"), ("m3", "against"))]
    return BASE + [ZG_, ZM_, WN.opener("pz", opener, "moderation_fallback", "g", ("zm",))] + vs + [WN.receipt("w", lander, "pz", 0),
        WN.landing("Ld", lander, "pz", "w", "fallback", WN.secs("moderation_fallback"), tuple(v["id"] for v in vs))]


CASES += [
    ("m4's vote is the second for it: decided", in_window("m4"), {"Ld": T}, {"pz": "fallback"}),
    ("z's is, a key the room has seated as an agent beside its member's seat: no voice, one to one", in_window("z"), {}, {"pz": "!fallback"}),
    ("z opens the decision: no member opens it", in_window("m4", opener="z"), {"pz": F}, {"pz": "!fallback"}),
    ("m2 opens it, and z holds and lands it: no member concludes it", in_window("m4", lander="z"), {"Ld": F}, {"pz": "!fallback"}),
]


def overturned(objectors):
    """m2's act, which the members can lift: more than half of the others. q has left, so the others are m1, m3, m4 and z, whom the room has seated twice."""
    op = dict(WN.opener("po", "m2", "moderation_overturn", "g", ("zm",)), names=("zm", "rq"))
    return BASE + [ZG_, ZM_, resign("rq", "q", "zm"), op] + [dict(WN.answer("o_" + k, k, "po", "object", ("po",)), names=("po",) + LN) for k in objectors]


CASES += [
    ("two of the four others object, z's member's seat among the four: not lifted", overturned(("m1", "m3")), {}, {"po": "!lifted"}),
    ("z objects as the third: no voice, not lifted", overturned(("m1", "m3", "z")), {}, {"po": "!lifted"}),
    ("three of the four object: lifted", overturned(("m1", "m3", "m4")), {}, {"po": "lifted"}),
]


# ---- who a count sets apart (2b, 3): the author of an act it judges, as they were AT THE ACT; a key the counted row names, as it is at that row -----------
AH = CR.admit("ah", "AH", M, ("ag",), "agent")                                     # a second agent of the room
OWN = ST.offer("ob", "AG", "m1", "owner", "AG", "self", (), cosigners=("m1",))      # m1 owns AG, so m1's signature lets it hold a duty itself
MOD = ST.offer("cm", "m1", "AG", "moderate", "g", "group", ("ah", "ob") + LN, head=("ah",), policy="duty_confer", counted="duty", cosigners=("m2", "m3", "m4", "AG"))
DUTY = BASE + [M1C, AH, OWN, MOD]                                                  # m1 to m4 moderate, and so does the agent AG, whose key m1's list names
OUT = ST.unseat("xc", "m1", "m1c", "self", "Sm1", "group", ("am1c", "x"), head=("am1c",), policy="self_roster_evict", counted="self", cosigners=("m1b", "AG"))
def ln(r, *more): return dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + LN + more)))


def removed(author, after=None, heads=("cm",)):
    """`author` removes the agent AH alone. `after`: what then becomes of the author's key, in the past of every later row: the room seats it as an agent
    (`seat`), or m1 takes it off the list (`list`). Returns (the rows, the room's head, the ids a later row names for it)."""
    x = ln(CR.lone("x", author, "AH", heads), "am1c")
    if after == "seat": return [x, ln(CR.admit("as", author, M, ("x",), "agent"), "am1c")], "as", ()
    if after == "list": return [x, OUT], "x", ("xc",)
    return [x], "x", ()


def lifted_by(author, objectors, after=None, tips=False):
    """The objections of `objectors` to that removal, and m3's lift that names them; `tips`: an admission of y beside the lift, so that the room has two tips and
    AH is seated at one of them: the count of its lift is taken again there."""
    rows, h, also = removed(author, after)
    os_ = [ln(WN.answer("o_" + k, k, "x", "object", ("x",))) for k in objectors]
    l = ln(CR.lift("rs", "m3", "AH", "x", (h,), tuple(a["id"] for a in os_)), *also)
    return DUTY + rows + os_ + [l] + ([ln(CR.admit("ay", "y", M, (h,)), "am1c")] if tips else [])


def duty_ended(signers, who="AG", i="u"):
    return ln(ST.unseat(i, signers[0], who, "moderate", "g", "group", ("cm",), head=("cm",), policy="duty_withdraw", counted="duty", cosigners=tuple(signers[1:])))


def receipted(author, signers, after=None):
    """That removal, with its author's duty ended beside it (by the others), and the room's own receipt of it, which `signers` sign: more than half of the room
    less the author keeps the removal in force."""
    rows, h, also = removed(author, after)
    rq = CK.row("rq", "ack", signers[0], tuple(dict.fromkeys((h, "x"))), of="x", conf="group", obj="g", head=(h,), policy="accord_majority", cosigners=tuple(signers[1:]))
    return DUTY + rows + [duty_ended(("m2", "m3", "m4"), "AG" if author == "AG" else "m1", "e"), ln(rq, *also)]


def admitted_again(author, signers, after=None):
    """After that removal the room admits AH again by its ordinary count: the removal's author is no voice of it, and two voices at least are needed."""
    rows, h, also = removed(author, after)
    return DUTY + rows + [ln(CR.admit("ah2", "AH", signers, (h,), "agent"), *also)]


def four(tips):
    """A room of four (q has left): m1 removes AH alone, m2 and m3 admit it again, two of the three others; `tips`: an admission of y beside that one."""
    lq = ST.withdraw("lq", "q", "aq", ("cm",))
    x = ln(CR.lone("x", "m1", "AH", ("cm",)), "lq")
    return DUTY + [lq, x, ln(CR.admit("ah2", "AH", ("m2", "m3"), ("x",), "agent"))] + ([ln(CR.admit("ay", "y", M, ("x",)), "lq")] if tips else [])


IN, OFF = {("AH", "agent"): T}, {("AH", "agent"): F}
CASES += [
    ("an agent that moderates removes another alone; m1, whose list names it, objects with m3 and m4: no act of m1, three of five, lifted",
     lifted_by("AG", ("m1", "m3", "m4")), {"cm": T, "x": T, "rs": T}, {("AH", "agent"): T, ("AG", "moderate"): T}),
    ("m3 and m4 alone object: two of five, not lifted", lifted_by("AG", ("m3", "m4")), {"rs": F}, OFF),
    ("the first lift, with an admission of y beside it: both stand at the two tips", lifted_by("AG", ("m1", "m3", "m4"), None, True), {"rs": T, "ay": T},
     {("AH", "agent"): T, ("y", "member"): T}),
    ("m1's device removes it, and m1 objects with m3 and m4: the remover, two of four, not lifted", lifted_by("m1c", ("m1", "m3", "m4")), {"x": T, "rs": F}, OFF),
    ("the same, and the room has seated that device as an agent since: still m1's removal", lifted_by("m1c", ("m1", "m3", "m4"), "seat"), {"as": T, "rs": F}, OFF),
    ("the same, and m1 has taken that device off the list since: still m1's", lifted_by("m1c", ("m1", "m3", "m4"), "list"), {"xc": T, "rs": F}, OFF),
    ("m2, m3 and m4 object, and the room has seated the device since: three of four, lifted", lifted_by("m1c", ("m2", "m3", "m4"), "seat"), {"rs": T}, IN),
    ("two of the four other holders end the agent's duty: not carried", DUTY + [duty_ended(("m2", "m3"))], {"u": F}, {("AG", "moderate"): T}),
    ("three do, m1 among them: ended", DUTY + [duty_ended(("m1", "m2", "m3"))], {"u": T}, {("AG", "moderate"): F, ("m1", "moderate"): T}),
    ("the agent's removal of AH, its duty ended beside it: m1, m2 and m3 keep it in force, three of five", receipted("AG", ("m1", "m2", "m3")), {"x": T, "e": T, "rq": T}, OFF),
    ("m2 and m3 do: two of five, not kept", receipted("AG", ("m2", "m3")), {}, IN),
    ("the same of m1's device: m1 is no voice on m1's own act, two of four, not kept", receipted("m1c", ("m1", "m2", "m3")), {"x": T, "e": T}, IN),
    ("and with that device seated as an agent since", receipted("m1c", ("m1", "m2", "m3"), "seat"), {"as": T}, IN),
    ("and with that device off the list since", receipted("m1c", ("m1", "m2", "m3"), "list"), {"xc": T}, IN),
    ("m2, m3 and m4 keep it", receipted("m1c", ("m2", "m3", "m4"), "seat"), {"rq": T}, OFF),
    ("AH is admitted again after the agent's removal by m1, m2 and m3: seated", admitted_again("AG", ("m1", "m2", "m3")), {"ah2": T}, IN),
    ("after the removal by m1's device, by the same three: m1 is no voice, two of four", admitted_again("m1c", ("m1", "m2", "m3")), {"ah2": F}, OFF),
    ("and with that device seated as an agent since", admitted_again("m1c", ("m1", "m2", "m3"), "seat"), {"as": T, "ah2": F}, OFF),
    ("and with that device off the list since", admitted_again("m1c", ("m1", "m2", "m3"), "list"), {"xc": T, "ah2": F}, OFF),
    ("by m2, m3 and m4: seated", admitted_again("m1c", ("m2", "m3", "m4"), "seat"), {"ah2": T}, IN),
    ("a room of four: m1 removed AH, and m2 and m3 of the three others admit it again: seated", four(False), {"lq": T, "x": T, "ah2": T}, IN),
    ("and with an admission of y beside that one: both stand at the two tips", four(True), {"ah2": T, "ay": T}, {("AH", "agent"): T, ("y", "member"): T}),
]


# ---- a duty laid down under a second device, read at the heads a later row names (5) -------------------------------------------------------------
def laid_down(by, named=True):
    """m1 lays `moderate` down under the key `by`, and then removes the agent AG alone, naming the same head. `named`: the lay-down names m1's list."""
    w = ST.withdraw("w", by, "g", ("ag",) + (LN if named else ()), scope="moderate")
    return BASE + ([w] if by else []) + [ln(CR.lone("x", "m1", "AG", ("ag",)), *(("w",) if by else ()))]


CASES += [
    ("m1 removes the agent alone", laid_down(None), {"x": T}, {("AG", "agent"): F}),
    ("m1 has laid `moderate` down before that: no act of a moderator", laid_down("m1"), {"w": T, "x": F}, {("AG", "agent"): T, ("m1", "moderate"): F}),
    ("m1 has laid it down under the second device: the same", laid_down("m1b"), {"w": T, "x": F}, {("AG", "agent"): T, ("m1", "moderate"): F}),
    ("another member withdraws m1's founding seat: nothing, and m1 removes the agent", laid_down("m2"), {"x": T}, {("AG", "agent"): F, ("m1", "moderate"): T}),
]


# ---- a leaving is the person's wherever it is read (5): an open decision, and a consent given beside it ------------------------------------------
def voter_leaves(by, ballot="m1", known=False, shape="resign"):
    """m2 opens the members' decision; m1 and m2 vote for it and m3 against. m1 leaves under the key `by`, by a resignation or by taking back the founding seat,
    beside the ballot or (`known`) before it; the landing has the leaving in its past: one to one, and nothing is decided."""
    r = resign("r", by) if shape == "resign" else out("r", by, "g", ("ag",))
    vs = [dict(WN.answer("v_" + k, k, "pz", w), names=("pz",) + LN + (("r",) if known and k == ballot else ())) for k, w in ((ballot, "for"), ("m2", "for"), ("m3", "against"))]
    return BASE + [WN.opener("pz", "m2", "moderation_fallback", "g", ("ag",)), r] + vs + [WN.receipt("w", "m2", "pz", 0),
        WN.landing("Ld", "m2", "pz", "w", "fallback", WN.secs("moderation_fallback"), tuple(v["id"] for v in vs) + ("r",))]


def beside_leaving(device="m1b", by="m1", seat="member"):
    """The room's count admits m1's `device`, with that key's own yes, beside m1's leaving under `by`."""
    a = CR.admit("ad", device, ("m2", "m3", "m4"), ("ag",), seat)
    return BASE + [ln(a), resign("r", by)]


CASES += [
    ("m1 votes for it and leaves under the first key beside that: one to one, not decided", voter_leaves("m1"), {"r": T, "Ld": F}, {"pz": "!fallback"}),
    ("m1 leaves under the second device: the same", voter_leaves("m1b"), {"r": T, "Ld": F}, {"pz": "!fallback"}),
    ("m1 votes under the second device and leaves under the first", voter_leaves("m1", "m1b"), {"r": T, "Ld": F}, {"pz": "!fallback"}),
    ("m1 has left under the second device before the ballot", voter_leaves("m1b", "m1", True), {"r": T, "Ld": F}, {"pz": "!fallback"}),
    ("m1 takes the founding seat back under the second device", voter_leaves("m1b", "m1", False, "withdraw"), {"r": T, "Ld": F}, {"pz": "!fallback"}),
    ("m4, who did not vote, leaves: decided, two to one", voter_leaves("m4"), {"r": T, "Ld": T}, {"pz": "fallback"}),
    ("m1's second device is admitted as a member, and it says yes, beside m1's leaving: that yes is m1's own, and void", beside_leaving(), {"r": T},
     {("m1", "member"): F, ("m1b", "member"): F}),
    ("the same where the second device signs the leaving", beside_leaving(by="m1b"), {"r": T}, {("m1", "member"): F, ("m1b", "member"): F}),
    ("another person's key is admitted beside m1's leaving: seated", beside_leaving("y"), {"r": T}, {("m1", "member"): F, ("y", "member"): T}),
    ("m1's second device is admitted as an agent beside m1's leaving: its own seat, and its own yes", beside_leaving(seat="agent"), {"r": T},
     {("m1", "member"): F, ("m1b", "agent"): T}),
]


def ln_(r, *more): return dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + LN + more)))
SM2_, W12_ = SM2, W12                # m2's list, and w on m1's and on m2's


def device_leaves(removal, signers=("m1", "m2", "m3")):
    """m1's second device signs m1's leaving, and m1 takes that device off the list: beside the leaving (`beside`), or knowing of it (`after`); or not at all.
    Then `signers` admit y by a row that has both in its past: three of five with m1, two of four without."""
    r = resign("r", "m1b")
    x = ST.unseat("xb", "m1", "m1b", "self", "Sm1", "group", ("am1b",) + (("r",) if removal == "after" else ()), head=("am1b",), policy="self_roster_evict", counted="self", cosigners=("AG",))
    a = CR.admit("ay", "y", signers, ("ag",))
    return BASE + [r] + ([x] if removal else []) + [dict(a, names=tuple(a["names"]) + LN + ("r",) + (("xb",) if removal else ()))]


CASES += [
    ("m1's second device signs m1's leaving: m1 is out, and has no vote in what follows", device_leaves(None), {"r": T, "ay": F}, {("m1", "member"): F}),
    ("m1 takes that device off the list beside it: the leaving is nobody's, and m1 keeps the seat and the vote", device_leaves("beside"), {"xb": T, "ay": T},
     {("m1", "member"): T, ("y", "member"): T}),
    ("without m1 it is two of five there", device_leaves("beside", ("m2", "m3")), {"ay": F}, {("m1", "member"): T}),
    ("the removal of the device knows of the leaving: it takes nothing back, and m1 is out", device_leaves("after"), {"xb": T, "ay": F}, {("m1", "member"): F}),
]


# ---- a machine's seat in the past of a leaving is no seat of the person (WORLDS_FOUR_EVENTS.md, sentence 2) -----------------------------------------------------------------
def world_rows(start, *events):
    """The rows of one world of check_worlds.py (its room, its three persons and its agent's key A); `events`: (event, (its past...)) pairs."""
    import check_worlds as W
    return W.all_rows(start, tuple(sorted((e, tuple(sorted(p))) for e, p in events)))


CASES += [
    ("p1's list adds A; the room seats A as a machine, and admits A as a member after that; p1 leaves with the machine's seat in its past and the member's seat not: "
     "the leaving is not of that seat (its causal past), and A's seat stays p1's, as it does where the machine's seat is not in the leaving's past",
     world_rows(False, ("adda", ()), ("ea", ()), ("em", ("ea",)), ("p1r", ("adda", "ea"))), {"e_adda": T, "e_ea": T, "e_em": T, "e_p1r": T},
     {("A", "member"): T, ("A", "agent"): T, ("p1", "member"): F, ("p2", "member"): T}),
    ("the same without the machine's seat in the leaving's past",
     world_rows(False, ("adda", ()), ("ea", ()), ("em", ("ea",)), ("p1r", ("adda",))), {"e_adda": T, "e_ea": T, "e_em": T, "e_p1r": T},
     {("A", "member"): T, ("A", "agent"): T, ("p1", "member"): F, ("p2", "member"): T}),
]

# ---- two rules the Constitution answered (CIRISConstitution#338; CC 4.5.4 at rc27, CC 2.7.7, CC 2.7.8) ----------------------------------------------------------------------
def leaving_world(*events):
    """One world of check_worlds.py with A's own leaving `res` last: `events` are (event, past) pairs."""
    return world_rows(False, *events)


CASES += [
    # the leaving whose own past links the key to no list: the seat the admission gave is the key's own there, and the key's leaving ends it (CC 4.5.4, rc27). The four rows of the table
    ("A's leaving that has the seat and the removal in its past, and not the addition (beside the removal): the seat is A's own there, and A leaves it",
     leaving_world(("adda", ()), ("em", ()), ("eva", ()), ("res", ("em", "eva"))), {"e_res": T}, {("A", "member"): F, ("p1", "member"): T}),
    ("the seat alone in its past: the key's own, and the key leaves it", leaving_world(("em", ()), ("res", ("em",))), {"e_res": T}, {("A", "member"): F, ("p1", "member"): T}),
    ("the seat, the addition and the removal: the seat is p1's, and A's leaving, after the removal, ends nothing of it (it concludes nothing)",
     leaving_world(("em", ()), ("adda", ()), ("eva", ("adda",)), ("res", ("em", "adda", "eva"))), {"e_res": F}, {("A", "member"): T, ("p1", "member"): T}),
    ("the seat and the addition: the seat is p1's, A is p1's device, and the leaving is p1's: the seat of every key of p1 ends",
     leaving_world(("em", ()), ("adda", ()), ("res", ("em", "adda"))), {"e_res": T}, {("A", "member"): F, ("p1", "member"): F}),
]


def asked(removal):
    """A world of check_worlds.py whose `ea` (the room's machine's seat for A, A on p1's list) names the head `en`, and a row signed by p2 and A (two voices of three) that has all of it in its
    past. With `removal`, `xag` (the room's count removes A's agent seat, beside `en`, and in the past of `ea`) cut `en`, and `ea` is void: no seat, A is p1's device and the row concludes.
    Without it nothing cuts the head: the seat stands, A is seated as a machine, and its signature is no voice of p1 (CC 2.7.7, CC 2.7.8, CC 4.5.4)."""
    po = (("ea", ("em", "en") + (("xag",) if removal else ())), ("em", ()), ("en", ("em",))) + ((("xag", ()),) if removal else ())
    rows = world_rows(True, *po)
    past = ("e_ea", "e_en", "e_em") + (("e_xag",) if removal else ())
    q = CR.admit("asking", "y", ("p2", "A"), ("e_ea",))
    return rows + [dict(q, names=tuple(dict.fromkeys(tuple(q["names"]) + past + ("Sp", "ad1", "aA"))))]


CASES += [
    ("a row whose past holds the seating of A as a machine and no removal that cut its head: the seat stands, A is seated, and its signature is no voice of p1",
     asked(False), {"asking": F}, {}),
    ("the same row where the removal that cut the head is in its past: the seating is void there, A is p1's device, and p2 with A are two voices of three",
     asked(True), {"asking": T}, {}),
]


ADDZ = ST.offer("adz", "m1", "z", "self", "Sm1", "group", ("am1b",), head=("am1b",), policy="self_roster_add", counted="self", cosigners=("z", "m1b", "AG"))      # m1's list adds z
ZIN = CR.admit("zi", "z", M, ("ag",))                                              # the room admits z, which no list names, as a member
ZOWN = ST.offer("rz", "z", ("z",), "self", "@", "self")                              # z's own identity: the founding record of its own list
CASES += [
    ("z, a member with an identity of its own, leaves and says so itself; beside that m1 puts z on m1's list: z's own leaving, and m1 stays",
     BASE + [ZOWN, dict(ZIN, names=tuple(ZIN["names"]) + ("rz",)), iss(ST.resignation("r", "z", "g", ("zi",)), "z"), ADDZ], {"r": T, "adz": T}, {("z", "member"): F, ("m1", "member"): T}),
    ("the same where no row of z's names that identity, and the reader holds it: z's own, and m1 stays",
     BASE + [ZOWN, ZIN, iss(ST.resignation("r", "z", "g", ("zi",)), "z"), ADDZ], {"r": T}, {("m1", "member"): T}),
    ("z has no identity of its own, so it is a device of whoever's list has it, also where the leaving does not name the list: m1's leaving, and both seats end",
     BASE + [ZIN, iss(ST.resignation("r", "z", "g", ("zi",)), "z"), ADDZ], {"r": T, "adz": T}, {("z", "member"): F, ("m1", "member"): F}),
    ("the same where z had an identity of its own before, and the leaving knows that z is on m1's list and still names z: z's own, from the seat of that name, and m1 stays",
     BASE + [ZOWN, dict(ZIN, names=tuple(ZIN["names"]) + ("rz",)), ADDZ, iss(ST.resignation("r", "z", "g", ("zi",), ("adz",)), "z")], {"r": T}, {("z", "member"): F, ("m1", "member"): T}),
    ("z has no such record, and the leaving knows the list: it is read as if it named m1, and both seats end",
     BASE + [ZIN, ADDZ, iss(ST.resignation("r", "z", "g", ("zi",), ("adz",)), "z")], {"r": T}, {("z", "member"): F, ("m1", "member"): F}),
    ("it names m1 there: m1's leaving, and both seats end", BASE + [ZIN, ADDZ, iss(ST.resignation("r", "z", "g", ("zi",), ("adz",)), "m1")], {"r": T},
     {("z", "member"): F, ("m1", "member"): F}),
    ("m1's second device leaves for m1 and names m1, but not the list, which the reader holds: m1's", BASE + [iss(resign("r", "m1b", names=()), "m1")], {"r": T},
     {("m1", "member"): F, ("m2", "member"): T}),
]


# ---- a device signs a room's row under its OWN name (2a, rule 1) ------------------------------------------------------------------------------------
# Older producers signed every row as the signing key. "A reader that holds one reads it as it reads a statement of the key signed as the identity" (CC 2.6.1.7): each act
# of m1b, m1's second device, is m1's, whether its row names nobody, m1, or m1b itself. But a key that had an identity of its own before the list took it in signs under
# that one: nobody's here.
def by_name(rows, i, who): return [iss(r, who) if r["id"] == i else r for r in rows]
N1X = [ST.offer("Sn1x", "n1", ("n1",), "self", "@", "self"),                       # n1's list, and n1x on it
       ST.offer("an1x", "n1", "n1x", "self", "Sn1x", "group", ("Sn1x",), head=("Sn1x",), policy="self_roster_add", counted="self", cosigners=("n1x",))]
def invited_by_name(who, known=True):
    """n1 is invited, and n1's second device accepts, naming `who` as the author. `known`: the rows have n1's list in their past; else the reader just holds it."""
    p = ST.proposal("np", "m1", "n1", "g", ("ag",), ST.PROPOSAL_MAX_SECONDS, asserted_at=0, names=("Sn1x", "an1x") if known else ())
    y = dict(ST.accept("ny", "n1x", None, ("np",), scope="member", obj="g"), answers="np", author=who)
    o = ST.offer("nb", "m1", "n1", "member", "g", "group", ("ag", "ny"), head=("ag",), policy="community_invite", cosigners=("m2", "m3", "m4"), asserted_at=1)
    return BASE + N1X + [p, y, o]


CASES += [(what + (", naming %s as its author" % who if who else ", naming nobody"), by_name(rows, i, who), concl, seats)
          for who in (None, "m1", "m1b") for what, rows, i, concl, seats in (
    ("m1b leaves: m1 is out", BASE + [resign("r", "m1b")], "r", {"r": T}, {("m1", "member"): F, ("AG", "agent"): T}),
    ("m1b and two others admit y: m1's voice is the third of five", BASE + [ln_(CR.admit("ay", "y", ("m1b", "m2", "m3"), ("ag",)))], "ay", {"ay": T}, {("y", "member"): T}),
    ("m1b removes the agent alone: m1's act", BASE + [ln_(CR.lone("x", "m1b", "AG", ("ag",)))], "x", {"x": T}, {("AG", "agent"): F}),
    ("m1b's objection is m1's, and the lift is carried", [dict(r, signer="m1b") if r["id"] == "o_m1" else r for r in objected("never", "m1")], "o_m1", {"rs": T}, {("AG", "agent"): T}),
    ("m1b's ballot is m1's: decided", [dict(r, signer="m1b") if r["id"] == "v_m1" else r for r in ballots()], "v_m1", {"Ld": T}, {"pz": "fallback"}),
    ("m1b takes m1's ballot back: one against one", ballots("m1b"), "tb", {"tb": T}, {"pz": "!fallback"}))]
CASES += [("n1's second device accepts the invitation, naming %s as its author: n1 is seated" % (who or "nobody"), invited_by_name(who), {"nb": T}, {("n1", "member"): T})
          for who in (None, "n1", "n1x")]
# n2 had an identity of its own (Sn2) before n3's list added it; n3 is a member. What n2 signs under its own name is nobody's there, and under n3's name it is n3's
N3IN = CR.admit("n3i", "n3", M, ("ag",))
def n2_of_n3(own, who):
    """n3's device n2 leaves, naming `who`. `own`: n2's own founding record comes before n3's list adds it, after that (it names the addition), or not at all."""
    sn3 = ST.offer("Sn3x", "n3", ("n3",), "self", "@", "self"); rec = ST.offer("Sn2x", "n2", ("n2",), "self", "@", "self", ("an2x",) if own == "after" else ())
    add = ST.offer("an2x", "n3", "n2", "self", "Sn3x", "group", ("Sn3x",) + (("Sn2x",) if own == "before" else ()), head=("Sn3x",), policy="self_roster_add", counted="self", cosigners=("n2",))
    r = ST.resignation("r", "n2", "g", ("n3i",), ("an2x",) + (("Sn2x",) if own else ()))
    return BASE + [sn3] + ([rec] if own else []) + [add, N3IN, iss(r, who)]


CASES += [
    ("n3's device n2 leaves under its own name, and has no identity of its own: n3's leaving", n2_of_n3(None, "n2"), {"r": T}, {("n3", "member"): F}),
    ("n2 had one before n3's list took it in: that one's, and n3 stays", n2_of_n3("before", "n2"), {}, {("n3", "member"): T}),
    ("n2 had one before, and the same row names n3: n3's leaving, by n3's list", n2_of_n3("before", "n3"), {"r": T}, {("n3", "member"): F}),
    ("n2 signed that record after n3's list had added it: it was no identity from before, so n3's leaving", n2_of_n3("after", "n2"), {"r": T}, {("n3", "member"): F}),
    ("a key that two persons' lists hold leaves under its own name: nobody's", BASE + [SM2_, *W12_, iss(ST.resignation("r", "w", "g", ("ag",), ("am1w", "am2w")), "w")],
     {"r": F}, {("m1", "member"): T, ("m2", "member"): T}),
]
# An agent is an identity of its own by its `agent` record. Where a person's list has its key by a row that does not name that record, the key has a person's place there, and
# still what the agent signs under its own name is the agent's: its leaving takes nobody with it, also one that knows neither its seat nor its record. Only where its past has the
# list and nothing the agent said of itself does that place decide, as it does for a seat (CC 4.5.4)
AREC = ST.offer("rAH", "AH", "AH", "registered", "AH", "self", identity=("agent",))
AH_ON = ST.offer("aAH", "m1", "AH", "self", "Sm1", "group", ("am1b",), head=("am1b",), policy="self_roster_add", counted="self", cosigners=("AH", "m1b", "AG"))
def ah_leaves(*knows, seat=True, rec=AREC):
    return BASE + [AH_ON, rec] + ([CR.admit("as", "AH", M, ("ag",), "agent")] if seat else []) + [iss(ST.resignation("r", "AH", "g", ("ag",), knows), "AH")]


CASES += [(what + ": nothing of m1's ends", rows, {}, {("m1", "member"): T}) for what, rows in (
    ("the agent AH, which m1's list has, leaves under its own name, and knows its seat and the list", ah_leaves("as", "aAH")),
    ("the agent AH, which m1's list has, leaves under its own name, and knows neither", ah_leaves()),
    ("AH has no seat in the room, and its leaving knows the list and its record", ah_leaves("aAH", "rAH", seat=False)))]
CASES += [("AH leaves under its own name, and its leaving knows m1's list, and neither its seat nor its record: it has a person's place by what that knows, and m1 is out", ah_leaves("aAH"), {"r": T},
           {("m1", "member"): F}),
          ("AH says that it is an agent while m1's list has it, as that record knows, and leaves under its own name: a device of m1's that says so later, and m1 is out",
           ah_leaves("aAH", "rAH", seat=False, rec=dict(AREC, names=("aAH",))), {"r": T}, {("m1", "member"): F})]


def two_for_one(*persons, more=("m4",)):
    """m3 removes the agent alone. w, which the lists of m1 and of m2 hold, objects once for each of `persons`, and each key of `more` objects under its own name's person; m4 asks
    for the lift, which more than half of the four others (m1, m2, m4, q) has to carry: three."""
    os = [iss(dict(WN.answer("o_w%d" % i, "w", "x", "object", ("x",)), names=("x", "am1w", "am2w")), p) for i, p in enumerate(persons)] + [
        dict(WN.answer("o_" + k, k, "x", "object", ("x",)), names=("x",) + LN) for k in more]
    return BASE + [SM2_, *W12_, ln_(CR.lone("x", "m3", "AG", ("ag",)))] + os + [ln_(CR.lift("rs", "m4", "AG", "x", ("x",), tuple(o["id"] for o in os)), "am1w", "am2w")]


def two_ballots(*persons, more=(("m3", "for"),), against=("m4", "q")):
    """m2 opens the members' decision on a moderation fallback. w votes for it once for each of `persons`; `more` vote as given, and `against` vote against. It is decided where
    more of those who voted are for it than against."""
    vs = [iss(dict(WN.answer("v_w%d" % i, "w", "pz", "for"), names=("pz", "am1w", "am2w")), p) for i, p in enumerate(persons)] + [
        dict(WN.answer("v_" + k, k, "pz", w), names=("pz",) + LN) for k, w in tuple(more) + tuple((k, "against") for k in against)]
    return BASE + [SM2_, *W12_, WN.opener("pz", "m2", "moderation_fallback", "g", ("ag",))] + vs + [WN.receipt("wr", "m2", "pz", 0),
        WN.landing("Ld", "m2", "pz", "wr", "fallback", WN.secs("moderation_fallback"), tuple(v["id"] for v in vs))]


# The oldest rows were signed so and name no list either. The lists the reader holds say whose they are, and a record of the key's own that is only held goes before them
NX_OWN = ST.offer("Snx", "n1x", ("n1x",), "self", "@", "self")                     # a founding record of n1x's own, which names nothing
CASES += [
    ("n1's second device accepts under its own name, and no row of it names n1's list, which the reader holds: n1 is seated", invited_by_name("n1x", False), {"nb": T}, {("n1", "member"): T}),
    ("the same, and the reader holds a record by which n1x has an identity of its own: n1x's, so n1 is not seated", invited_by_name("n1x", False) + [NX_OWN], {"nb": F}, {("n1", "member"): F}),
    ("m1b leaves under its own name, and names no list, which the reader holds: m1 is out", BASE + [iss(resign("r", "m1b", names=()), "m1b")], {"r": T}, {("m1", "member"): F}),
    ("w, which m1's and m2's lists hold, leaves under its own name and names neither: nobody's", BASE + [SM2_, *W12_, iss(ST.resignation("r", "w", "g", ("ag",)), "w")],
     {"r": F}, {("m1", "member"): T, ("m2", "member"): T}),
]
# AN ACT THAT NAMES ITS PERSON IS READ BY THAT PERSON'S LIST ALONE (2a, rule 1), whatever else the reader holds of the key: a list of its own, or another person's
MB_OFF = ST.unseat("xb", "m1", "m1b", "self", "Sm1", "group", ("am1b", "r"), head=("am1b",), policy="self_roster_evict", counted="self", cosigners=("AG",))
MB_OWN = ST.offer("Smb", "m1b", ("m1b",), "self", "@", "self")
MB_ON2 = [SM2_, ST.offer("am2b", "m2", "m1b", "self", "Sm2", "group", ("Sm2",), head=("Sm2",), policy="self_roster_add", counted="self", cosigners=("m1b",))]
OTHER = (("a founding record of m1b's own", [MB_OWN]), ("another person's list that has m1b too", MB_ON2))
def as_m1b(rows, i): return [dict(r, signer="m1b", author="m1") if r["id"] == i else r for r in rows]
CASES += [("m1b leaves for m1, and the reader holds %s: m1 is out" % what, BASE + [iss(resign("r", "m1b"), "m1")] + more, {"r": T}, {("m1", "member"): F}) for what, more in OTHER]
CASES += [("the same where m1's list takes m1b off later, knowing of the leaving: m1 is out", BASE + [iss(resign("r", "m1b"), "m1"), MB_OFF] + more, {"xb": T, "r": T}, {("m1", "member"): F})
          for what, more in OTHER]
CASES += [("m1b leaves under its own name, and the leaving knows of m1's list; the reader holds %s: %s" % (what, "m1 is out" if out else "nobody's, and m1 stays"),
           BASE + [iss(resign("r", "m1b"), "m1b")] + more, {"r": T} if out else {}, {("m1", "member"): F if out else T}) for (what, more), out in zip(OTHER, (True, False))]
CASES += [("m1b's objection for m1 is decided by the past of the lift, and %s changes nothing: the lift is carried" % what, as_m1b(objected("never", "m1"), "o_m1") + more, {"rs": T},
           {("AG", "agent"): T}) for what, more in OTHER]
CASES += [
    ("n1x accepts for n1, and the reader holds a founding record of n1x's own: n1 is seated", invited_by_name("n1") + [NX_OWN], {"nb": T}, {("n1", "member"): T}),
    ("w, which m1's and m2's lists hold, leaves and names m1: m1's leaving alone", BASE + [SM2_, *W12_, iss(ST.resignation("r", "w", "g", ("ag",), ("am1w", "am2w")), "m1")],
     {"r": T}, {("m1", "member"): F, ("m2", "member"): T}),
    ("the same where m2's list takes w off beside that: a removal from m2's list ends nothing w does for m1",
     BASE + [SM2_, *W12_, ST.unseat("ow2", "m2", "w", "self", "Sm2", "group", ("am2w",), head=("am2w",), policy="self_roster_evict", counted="self"),
             iss(ST.resignation("r", "w", "g", ("ag",), ("am1w", "am2w")), "m1")], {"ow2": T, "r": T}, {("m1", "member"): F, ("m2", "member"): T}),
    # A VOTE IS ITS NAMED PERSON'S TOO, and each voice of a count needs a key of its own (2f)
    ("w, which the lists of m1 and m2 hold, objects to a removal for m1, with m4 and q: m1's voice, three of the four others", two_for_one("m1", more=("m4", "q")), {"rs": T}, {("AG", "agent"): T}),
    ("w objects for m1 and for m2, with m4: one key is one voice, so two of the four others", two_for_one("m1", "m2"), {"rs": F}, {("AG", "agent"): F}),
    ("the same, and m2 objects under its own key too: m1 by w and m2 by its own, three", two_for_one("m1", "m2", more=("m4", "m2")), {"rs": T}, {("AG", "agent"): T}),
    ("the same where it is m1 whose other device objects: m1 by that device and m2 by w, three", two_for_one("m1", "m2", more=("m4", "m1b")), {"rs": T}, {("AG", "agent"): T}),
    ("w objects for m1, with m4 and q, and then for m2 as well: what w signs later takes nothing from m1's voice", two_for_one("m1", "m2", more=("m4", "q")), {"rs": T}, {("AG", "agent"): T}),
    ("w objects and names itself: two lists hold it and it has no name of its own, so nobody's; two of four", two_for_one("w", more=("m4", "q")), {"rs": F}, {("AG", "agent"): F}),
    ("w cosigns an admission for m1, with m2 and m3: m1's voice, three of five", BASE + [SM2_, *W12_, dict(ln_(CR.admit("ay", "y", ("m2", "w", "m3"), ("ag",)), "am1w", "am2w"), authors={"w": "m1"})],
     {"ay": T}, {("y", "member"): T}),
    ("the same where w names nobody: two lists hold it, so nobody's, two of five", BASE + [SM2_, *W12_, ln_(CR.admit("ay", "y", ("m2", "w", "m3"), ("ag",)), "am1w", "am2w")], {"ay": F}, {("y", "member"): F}),
    ("the same where w names m4, whose list does not have it: nobody's", BASE + [SM2_, *W12_, dict(ln_(CR.admit("ay", "y", ("m2", "w", "m3"), ("ag",)), "am1w", "am2w"), authors={"w": "m4"})],
     {"ay": F}, {("y", "member"): F}),
    ("a ballot: w votes for m1, and m3 votes for, two against: two against two, not decided", two_ballots("m1"), {}, {"pz": "!fallback"}),
    ("w votes for m1 and for m2, and m3 for, two against: w is one voice for, two against two", two_ballots("m1", "m2"), {}, {"pz": "!fallback"}),
    ("the same, and m2 votes for under its own key too: three for, two against, decided", two_ballots("m1", "m2", more=(("m3", "for"), ("m2", "for"))), {"Ld": T}, {"pz": "fallback"}),
    ("w votes for m1 alone, and m3 for, one against: two for, decided", two_ballots("m1", against=("m4",)), {"Ld": T}, {"pz": "fallback"}),
    ("m1b leaves under its own name, knowing of m1's list, and beside that m1's list takes it off: nobody's, as if it named m1", [iss(r, "m1b") if r["id"] == "r" else r for r in device_leaves("beside")],
     {"xb": T, "ay": T}, {("m1", "member"): T, ("y", "member"): T}),
    ("n1x signs a record of its own while n1's list has it, as that record knows, and the room admits n1x by a row that names both: the seat is n1's, and ends as n1 leaves",
     BASE + N1X + [dict(NX_OWN, names=("an1x",)), dict(CR.admit("nb", "n1x", M, ("ag",)), names=("ag", "an1x", "Snx")), iss(ST.resignation("r", "n1", "g", ("nb",), ("an1x",)), "n1")],
     {"Snx": F, "nb": T, "r": T}, {("n1", "member"): F, ("n1x", "member"): F}),
]
# z has an identity of its own and a seat of its own in the room; then m1's list adds z. What z signs under its own name speaks for that seat, whether or not it knows the list
def z_objects(who, *knows):
    o = iss(dict(WN.answer("o_z", "z", "x", "object", ("x",)), names=("x", "zi") + knows), who)
    return BASE + [ZOWN, dict(ZIN, names=tuple(ZIN["names"]) + ("rz",)), ADDZ, ln_(CR.lone("x", "m2", "AG", ("zi",))), o] + [
        dict(WN.answer("o_" + k, k, "x", "object", ("x",)), names=("x",)) for k in ("m3", "m4")] + [CR.lift("rs", "m3", "AG", "x", ("x",), ("o_z", "o_m3", "o_m4"))]


CASES += [
    ("z objects under its own name, and the reader holds that m1's list added z: z's own voice, the third of the four others", z_objects("z"), {"x": T, "rs": T}, {("AG", "agent"): T}),
    ("the same where the objection knows of the list", z_objects("z", "adz"), {"x": T, "rs": T}, {("AG", "agent"): T}),
]


# ---- a removal from a list of keys, and a seat in the room (4, 5) ------------------------------------------------------------------------------
def on_list(i, on, k, by, head): return ST.offer(i, by, k, "self", on, "group", (head,), head=(head,), policy="self_roster_add", counted="self", cosigners=(k,))
def off_list(i, on, k, signers, head, names=()):
    return ST.unseat(i, signers[0], k, "self", on, "group", (head,) + tuple(names), head=(head,), policy="self_roster_evict", counted="self", cosigners=tuple(signers[1:]))


M2LIST = [ST.offer("Sm2", "m2", ("m2",), "self", "@", "self"), on_list("am2b", "Sm2", "m2b", "m2", "Sm2")]
OFF3 = off_list("o3", "Sm2", "m3", ("m2", "m2b"), "am2b")                          # m2's list removes m3's key, which it never named
CASES += [
    ("m3 leaves, and beside that m2's list removes m3's key, which it never named: m3 is out, as without it", BASE + M2LIST + [OFF3, iss(resign("r", "m3"), "m3")],
     {"o3": T, "r": T}, {("m3", "member"): F}),
]
# m2's list adds that key after its removal of it: a place it gives later is none it had then, so the removal ends nothing of what m3 did before
ADD3 = dict(on_list("am3", "Sm2", "m3", "m2", "o3"), cosigners=("m3", "m2b"))
M3OWN = ST.offer("Sm3", "m3", ("m3",), "self", "@", "self")                        # m3's own identity, which the founding of the room knows of
CASES += [
    ("m3 has an identity of its own, and m2's list adds m3's key after that removal: m3 is out all the same",
     [M3OWN, dict(BASE[0], names=tuple(BASE[0]["names"]) + ("Sm3",))] + BASE[1:] + M2LIST + [OFF3, ADD3, iss(resign("r", "m3"), "m3")],
     {"o3": T, "am3": T, "r": T}, {("m3", "member"): F, ("m2", "member"): T}),
]
# the same in a room that has no agent: who a row names is read there too
GP3 = ST.found("g", "m1", ("m1", "m2", "m3"), {"moderate": ("m1", "m2")}, cosigners=("m2", "m3"), membership="private")
ZI3 = dict(CR.admit("zi", "z", ("m1", "m2", "m3"), ("g",)), names=("g",))
L3 = [SM1, dict(M1B, names=("Sm1",), head=("Sm1",), cosigners=("m1b",))]                     # m1's list: m1 and m1b
Z3 = ST.offer("adz", "m1", "z", "self", "Sm1", "group", ("am1b",), head=("am1b",), policy="self_roster_add", counted="self", cosigners=("z", "m1b"))
def noagent(*rows): return [GP3] + L3 + list(rows)
CASES += [
    ("a room with no agent: z, who has an identity of its own, leaves and says so itself, and beside that m1's list adds z: z is out, and m1 stays",
     noagent(ZOWN, dict(ZI3, names=("g", "rz")), iss(ST.resignation("r", "z", "g", ("zi",)), "z"), Z3), {"r": T}, {("z", "member"): F, ("m1", "member"): T}),
    ("there m1's second device leaves and names m2: nobody's", noagent(iss(ST.resignation("r", "m1b", "g", ("g",), ("am1b",)), "m2")), {}, {("m1", "member"): T, ("m2", "member"): T}),
    ("there m1's second device leaves for m1: m1 is out", noagent(iss(ST.resignation("r", "m1b", "g", ("g",), ("am1b",)), "m1")), {"r": T}, {("m1", "member"): F}),
]
# n1 is in the room by their second device n1b alone, and their list has removed that device since. The room is six persons: four are needed of them
N1LIST = [ST.offer("Sn1", "n1", ("n1",), "self", "@", "self"), on_list("an1b", "Sn1", "n1b", "n1", "Sn1")]
NB = dict(CR.admit("nb", "n1b", M, ("ag",)), names=("ag", "an1b"))
OFFN = off_list("on", "Sn1", "n1b", ("n1", "n1b"), "an1b")
NIN = BASE + N1LIST + [NB]
def admits(signers, *names): return dict(CR.admit("ay", "y", signers, ("nb",)), names=("nb", "an1b") + names)
def leaves_n(k, who, *names): return iss(ST.resignation("r", k, "g", ("nb",), ("an1b",) + names), who)
CASES += [
    ("n1, seated by a second device, votes under the first key: the fourth of six", NIN + [admits(("m1", "m2", "m3", "n1"))], {"ay": T}, {}),
    ("n1's list has removed that device: the seat is n1's as before, and n1 votes for it", NIN + [OFFN, admits(("m1", "m2", "m3", "n1"), "on")], {"ay": T}, {}),
    ("the removed device votes, and the row knows of the removal: no voice", NIN + [OFFN, admits(("m1", "m2", "m3", "n1b"), "on")], {"on": T, "ay": F}, {}),
    ("the room is six persons still: three are not enough", NIN + [OFFN, admits(("m1", "m2", "m3"), "on")], {"ay": F}, {}),
    ("n1 leaves under the first key, the removal known: the seat ends", NIN + [OFFN, leaves_n("n1", "n1", "on")], {"r": T}, {("n1b", "member"): F}),
    ("the removed device leaves in its own name: the seat is n1's, and stays", NIN + [OFFN, leaves_n("n1b", "n1b", "on")], {"r": F}, {("n1b", "member"): T}),
    ("it withdraws the admission in its own name: the same", NIN + [OFFN, iss(ST.withdraw("r", "n1b", "nb", ("on", "an1b")), "n1b")], {}, {("n1b", "member"): T}),
    ("m1 has two seats, by the first key and by m1b, and m1's list has removed m1b: five persons still, and three of them admit",
     BASE + [dict(AB1, names=("ag", "am1b")), off_list("om", "Sm1", "m1b", ("m1", "m1b"), "am1b"),
             dict(CR.admit("ay", "y", ("m2", "m3", "m4"), ("ab1",)), names=("ab1", "am1b", "om"))], {"om": T, "ay": T}, {}),
]
# m2 takes one device off their list and adds another after that. The new one signs for m2 on a row that names nothing of the list ("A device added today can therefore sign
# a row written yesterday", CC 2.6.1.7); the one taken off does not
M2C = on_list("am2c", "Sm2", "m2c", "m2", "om2b")
M2NEW = M2LIST + [off_list("om2b", "Sm2", "m2b", ("m2", "m2b"), "am2b"), M2C]
def decided_by(key):
    """`key` opens the members' decision, holds it and lands it; m1 and m4 vote for it, and m3 against."""
    vs = [dict(WN.answer("v_" + k, k, "pz", w), names=("pz",)) for k, w in (("m1", "for"), ("m4", "for"), ("m3", "against"))]
    return [WN.opener("pz", key, "moderation_fallback", "g", ("ag",))] + vs + [WN.receipt("w", key, "pz", 0),
        WN.landing("Ld", key, "pz", "w", "fallback", WN.secs("moderation_fallback"), tuple(v["id"] for v in vs))]


CASES += [
    ("m2's new device, added after a removal, signs an admission that names nothing of the list: m2's voice, the third of five",
     BASE + M2NEW + [CR.admit("ay", "y", ("m1", "m3", "m2c"), ("ag",))], {"am2c": T, "ay": T}, {("y", "member"): T}),
    ("m2's new device opens, holds and lands the members' decision, naming nothing of the list: m2's acts", BASE + M2NEW + decided_by("m2c"), {"pz": T, "Ld": T}, {"pz": "fallback"}),
    ("it is taken off too, beside those rows: the same", BASE + M2NEW + [off_list("om2c", "Sm2", "m2c", ("m2", "m2c"), "am2c")] + decided_by("m2c"), {"pz": T, "Ld": T}, {"pz": "fallback"}),
    ("the device taken off opens it, and its row knows of the removal: no member opens it",
     BASE + M2NEW + [dict(r, names=tuple(r["names"]) + ("om2b",)) if r["id"] == "pz" else r for r in decided_by("m2b")], {"pz": F}, {"pz": "!fallback"}),
    ("the device taken off signs one that knows of the removal: no voice, two of five", BASE + M2NEW + [dict(CR.admit("ay", "y", ("m1", "m3", "m2b"), ("ag",)), names=("ag", "om2b"))],
     {"ay": F}, {}),
    ("the new device is taken off too, beside that admission, which does not know of it: m2's voice stands",
     BASE + M2NEW + [off_list("om2c", "Sm2", "m2c", ("m2", "m2c"), "am2c"), CR.admit("ay", "y", ("m1", "m3", "m2c"), ("ag",))], {"om2c": T, "ay": T}, {}),
    ("and where the admission knows of it: no voice, two of five",
     BASE + M2NEW + [off_list("om2c", "Sm2", "m2c", ("m2", "m2c"), "am2c"), dict(CR.admit("ay", "y", ("m1", "m3", "m2c"), ("ag",)), names=("ag", "om2c"))], {"ay": F}, {}),
    ("m2 leaves from the new device, naming nothing of the list: m2 is out", BASE + M2NEW + [iss(resign("r", "m2c", names=()), "m2")], {"r": T}, {("m2", "member"): F}),
]
# z is m1's device, on m1's list by a row that names no record of z. A room's row seats z and names no record of it either, and the reader holds one that says agent: the
# list decides where the seating row's past has it, and the record where it has not (an agent's key that its owner's list names beside the room's row stays the agent's)
def listed_z(names, signers=("m2", "m3", "z"), more=(), add=None):
    """Three of the five persons admit y, one of them by z: m1's voice where z's seat is m1's, and none where z is an agent there."""
    rows = seated_z(held=("agent",), names=names, signers=signers, more=("adz",) + tuple(more))
    return rows + [add or ADDZ]


ODZ = off_list("odz", "Sm1", "z", ("m1", "m1b", "AG"), "adz")
CASES += [
    ("a silent row whose past has z on m1's list, and a record that says agent is held: m1's seat, and z votes as m1's device", listed_z(("adz",)), {"zs": T, "ay": T}, {}),
    ("the same where the list adds z beside the row: the record decides, an agent, and no voice", listed_z(()), {"zs": T, "ay": F}, {}),
    ("the same where the row's past has z off the list again: the record decides", listed_z(("adz", "odz")) + [ODZ], {"odz": T, "ay": F}, {}),
    ("the same where the list's own row has z's agent record in its past: no person's place there, so the record decides",
     listed_z(("adz",), add=dict(ADDZ, names=tuple(ADDZ["names"]) + ("rza",))), {"ay": F}, {}),
    ("z comes off the list after that, and says it is an agent's: the seat is m1's as before, and m1 votes for it under the first key",
     listed_z(("adz",), signers=("m1", "m2", "m3"), more=("odz",)) + [ODZ], {"ay": T}, {}),
    ("and z does not", listed_z(("adz",), more=("odz",)) + [ODZ], {"ay": F}, {}),
]
# z was m1's device, and m1's list took it back before the room's silent row seats it: that place decides nothing any more, and the record that is held does
def once_listed(held):
    """Three of the persons admit y: enough where z is an agent there (five persons), and not where z is a person of their own (six)."""
    rows = seated_z(held=held, names=("adz", "odz"), more=("adz", "odz"))
    return rows + [ADDZ, ODZ]


CASES += [
    ("m1's list has taken z off before the room seats it, and a record that says agent is held: an agent, so three of five admit", once_listed(("agent",)), {"odz": T, "ay": T}, {}),
    ("and a record that is a person's: a person of their own, three of six", once_listed(()), {"odz": T, "ay": F}, {}),
]
# the same key on the list of n1, who is not in the room: the list's own row has z's agent record in its past or not
def listed_outside(word):
    """Three of the persons admit y: enough where z is an agent there (five persons), and not where the seat is n1's (six)."""
    az = ST.offer("az9", "n1", "z", "self", "Sn1", "group", ("Sn1",) + (("rza",) if word else ()), head=("Sn1",), policy="self_roster_add", counted="self", cosigners=("z",))
    return BASE + [N1LIST[0]] + seated_z(held=("agent",), names=("az9",), more=("az9",))[len(BASE):] + [az]


CASES += [
    ("n1, who is not in the room, lists z by a row that has z's agent record in its past: no person's place, so z is an agent there, and three of five admit",
     listed_outside(True), {"zs": T, "ay": T}, {}),
    ("the list's row has no such record: the seat is n1's, a sixth person, and three are not enough", listed_outside(False), {"zs": T, "ay": F}, {}),
]
# n1's device n1b is in an open room twice: the room ends the first stay, n1's list lets the device go, and the room admits the key again
GOPEN = ST.found("g", "m1", ("m1", "m2", "m3"), {"moderate": ("m1", "m2")}, cosigners=("m2", "m3"))
def stays(who, let_go=True):
    """y is admitted by m1, m2 and `who`, three of the four persons."""
    adm = lambda i, k, signers, head, *names: dict(CR.admit(i, k, signers, (head,)), names=(head, "an1b") + names)
    on = ("on",) if let_go else ()
    return [GOPEN] + N1LIST + [adm("nb", "n1b", M[:3], "g"), ST.unseat("xnb", "m1", "n1b", "member", "g", "group", ("nb",), head=("nb",), policy="community_remove", cosigners=("m2", "m3"))] \
        + ([OFFN] if let_go else []) + [adm("nb3", "n1b", M[:3], "xnb", *on), adm("ay", "y", ("m1", "m2", who), "nb3", *on)]


CASES += [
    ("a key's second stay, after its list let it go: the seat is its own, and it votes", stays("n1b"), {"xnb": T, "nb3": T, "ay": T}, {}),
    ("and n1, whose the first stay was, does not", stays("n1"), {"nb3": T, "ay": F}, {}),
    ("its second stay while it is on the list: n1's again, who votes", stays("n1", False), {"nb3": T, "ay": T}, {}),
]
# a room that knows a device by its own name, and by its person's ------------------------------------------------------------------------------------
# n2 is a device of n3's list (n3, n2). OWN: n2's first record of its own, so a name of its own
N3LIST = [ST.offer("Sn3", "n3", ("n3",), "self", "@", "self"), on_list("an2", "Sn3", "n2", "n3", "Sn3")]
OWNR = ST.offer("Sn2", "n2", ("n2",), "self", "@", "self")
OFFN2 = off_list("on2", "Sn3", "n2", ("n3", "n2"), "an2")
def n2in(*names): return dict(CR.admit("nb", "n2", M, ("ag",)), names=("ag",) + names)
def n2adm(who, *names): return dict(CR.admit("ay", "y", ("m1", "m2", "m3", who), ("nb",)), names=("nb",) + names)
CASES += [
    ("the seat names n3's device, the list beside the room's row; n2 comes off the list and signs a record of its own: the seat is n3's, who votes",
     BASE + N3LIST + [n2in(), OFFN2, OWNR, n2adm("n3", "on2", "Sn2")], {"ay": T}, {}),
    ("and n2 does not", BASE + N3LIST + [n2in(), OFFN2, OWNR, n2adm("n2", "on2", "Sn2")], {"ay": F}, {}),
    ("n2 signs that record while it is on the list: the seat is n3's as before", BASE + N3LIST + [n2in("an2"), OWNR, n2adm("n3", "an2", "Sn2")], {"ay": T}, {}),
    ("n2 had that name when the room took it in, and came on n3's list later: the seat is n2's own, and n3 has no vote by it",
     BASE + N3LIST + [OWNR, n2in("Sn2"), n2adm("n3", "an2", "Sn2")], {"ay": F}, {}),
    ("n3's list takes n2 off again: n2 votes for its own seat", BASE + N3LIST + [OWNR, n2in("Sn2"), OFFN2, n2adm("n2", "on2", "Sn2")], {"ay": T}, {}),
]
# a name outlives its first key: n2's own list (n2, n2d) has taken the key n2 off before the room seats that name, by a yes from n2d; later n3's list adds the key n2
N2D = on_list("an2d", "Sn2", "n2d", "n2", "Sn2")
N2OFF = off_list("on2x", "Sn2", "n2", ("n2d", "n2"), "an2d")
def name_kept(who):
    p = ST.proposal("np", "m1", "n2", "g", ("ag",), ST.PROPOSAL_MAX_SECONDS, asserted_at=0, names=("on2x",))
    y = dict(ST.accept("ny", "n2d", None, ("np",), scope="member", obj="g"), answers="np")
    nb = ST.offer("nb", "m1", "n2", "member", "g", "group", ("ag", "ny"), head=("ag",), policy="community_invite", cosigners=("m2", "m3", "m4"), asserted_at=1)
    return BASE + [N3LIST[0], OWNR, N2D, N2OFF, p, y, nb, N3LIST[1], n2adm(who, "an2")]


CASES += [
    ("the room seats the name n2, whose key n2 its own list has taken off, by a yes of its device n2d; n3's list adds that key later: the seat is the name's, and n2d votes",
     name_kept("n2d"), {"on2x": T, "nb": T, "ay": T}, {}),
    ("and n3, whose list has the key now, does not", name_kept("n3"), {"nb": T, "ay": F}, {}),
]
# the same device taken off the list first, and then admitted as itself: the seat is the key's own
NB2 = dict(CR.admit("nb", "n1b", M, ("ag",)), names=("ag", "an1b", "on"))
OWN = BASE + N1LIST + [OFFN, NB2]
CASES += [
    ("a key that the list had removed before the room admitted it: its own seat and its own vote", OWN + [admits(("m1", "m2", "m3", "n1b"), "on")], {"nb": T, "ay": T}, {}),
    ("and n1 has no vote by it", OWN + [admits(("m1", "m2", "m3", "n1"), "on")], {"ay": F}, {}),
    ("it leaves by itself", OWN + [leaves_n("n1b", "n1b", "on")], {"r": T}, {("n1b", "member"): F}),
    ("the same by a row that states no author", OWN + [ST.resignation("r", "n1b", "g", ("nb",), ("an1b", "on"))], {"r": T}, {("n1b", "member"): F}),
]

# ---- a removal of a key the list did not have ends nothing of it (CC 2.4.1.1, "Three may revoke a key, and no other"; issue 222) ---------------------------------------
# m2's list of two (m2, m2b) removes m2c, which it never had, and adds it after that with the key's consent. The new device signs an admission that names nothing of
# the list: it is m2's voice, the third of five ("A device added today can therefore sign a row written yesterday", CC 2.6.1.7). A removal of a key the list HAD is
# the key's end, and stays out of that reading as before.
def add2(i, k, head, by="m2"): return ST.offer(i, by, k, "self", "Sm2", "group", (head,), head=(head,), policy="self_roster_add", counted="self", cosigners=(k, "m2b"))
NEVER = off_list("ox", "Sm2", "m2c", ("m2", "m2b"), "am2b")                          # m2's list removes m2c, which it never had
Y2C = CR.admit("ay", "y", ("m1", "m3", "m2c"), ("ag",))                             # m2c signs for m2, naming nothing of the list
HAD1, HAD2, HAD3 = add2("h1", "m2c", "am2b"), off_list("h2", "Sm2", "m2c", ("m2", "m2b"), "h1"), add2("h3", "m2c", "h2")
M1ADD = ST.offer("am1c", "m1", "m2c", "self", "Sm1", "group", ("aAG",), head=("aAG",), policy="self_roster_add", counted="self", cosigners=("m2c", "m1b", "AG"))
NEW222 = [
    ("222 a: the list removes a key it never had and adds it after: the key signs for m2, and the third of five admits",
     BASE + M2LIST + [NEVER, add2("am2c", "m2c", "ox"), Y2C], {"ox": T, "am2c": T, "ay": T}, {}),
    ("222 b: the list had the key, removed it and added it again: as before (the removal of a key the list had is an end of it, and the later addition names it) the key signs for m2",
     BASE + M2LIST + [HAD1, HAD2, HAD3, Y2C], {"h2": T, "h3": T, "ay": T}, {}),
    ("222 c: the removal of a key it never had, and no addition after it: the key is nobody's", BASE + M2LIST + [NEVER, Y2C], {"ox": T, "ay": F}, {}),
    ("222 d: the removal and the addition concurrent, at the same head: the removal ends nothing of the key, and the key is m2's",
     BASE + M2LIST + [NEVER, add2("am2c", "m2c", "am2b"), Y2C], {"ox": T, "am2c": T, "ay": T}, {}),
    ("222 e: m1's list has the key as well, and m2's removes what it never had and adds it: two persons' lists, and the key speaks for neither",
     BASE + M2LIST + [M1ADD, NEVER, add2("am2c", "m2c", "ox"), Y2C], {"ox": T, "am2c": T, "ay": F}, {}),
]
CASES += NEW222
# the keys a person ever had, for delivery (person_keys_ever): (name, rows, person, key, whether it is one of them)
PK222 = [  # (the crate reads the same four worlds through check_removal_audience.py EVER222, removal_audience.json)

    ("222 a: m2c, added after a removal that ended nothing, is one of m2's keys", BASE + M2LIST + [NEVER, add2("am2c", "m2c", "ox")], "m2", "m2c", T),
    ("222 b: m2c, had, removed and added again, is one", BASE + M2LIST + [HAD1, HAD2, HAD3], "m2", "m2c", T),
    ("222 c: the removal of a key the list never had and no addition: not one", BASE + M2LIST + [NEVER], "m2", "m2c", F),
    ("222 d: the two beside each other: one", BASE + M2LIST + [NEVER, add2("am2c", "m2c", "am2b")], "m2", "m2c", T),
    ("222 e: m1's list has m2c, m2's removes and adds it: one of each person's keys ever", BASE + M2LIST + [M1ADD, NEVER, add2("am2c", "m2c", "ox")], "m2", "m2c", T),
    ("222 e: and of m1's", BASE + M2LIST + [M1ADD, NEVER, add2("am2c", "m2c", "ox")], "m1", "m2c", T),
]


def read(rows):
    ST.forget_memos()
    S = ST.concluded_linked(CK.kept(list(rows)), CR.RULE)         # (the links from a device to its person are read from everything held)
    Q = ST.Seats(S)
    return S, Q


def check(orders=4):
    bad = []
    del ST.HAD_FIRED[:]
    for name, rows, concl, seats in CASES:
        rng = random.Random(len(name) * 31 + len(rows))
        for o in range(orders):
            rs = list(rows) if o == 0 else list(rows)[::-1] if o == 1 else rng.sample(list(rows), len(rows))
            S, Q = read(rs)
            got = [("%s concluded" % i, bool(S.C.get(i)), w) for i, w in concl.items()]
            for ask, w in seats.items():
                if isinstance(ask, tuple): got.append(("%s in %s" % ask, ask[0] in Q.holders(ask[1], "g"), w))
                else:                       # a window's outcome, `!x` for anything but x
                    o_ = str(WN.outcome(S, ask, "recount"))
                    got.append(("the outcome of " + ask, o_, o_ if (w[0] == "!" and o_ != w[1:]) else w))
            bad += ["%s: %s is %s, wanted %s (order %d)" % (name, n, g, w, o) for n, g, w in got if g != w]
    # the cases of issue 222 in more orders (each row list read in 24 of its orders), and the keys a person ever had
    for name, rows, concl, _ in NEW222:
        rng = random.Random(len(name) * 17)
        for o in range(0 if orders < 4 else 24):
            S, Q = read(rng.sample(list(rows), len(rows)))
            bad += ["%s: %s is %s, wanted %s (order %d of 24)" % (name, i, bool(S.C.get(i)), w, o) for i, w in concl.items() if bool(S.C.get(i)) != w]
    for name, rows, person, key, want in PK222:
        for rs in (list(rows), list(rows)[::-1]):
            S, Q = read(rs)
            if (key in ST.person_keys_ever(S, person)) != want: bad.append("%s: person_keys_ever is %s" % (name, not want))
    # the reading of whether a list HAD a key asks itself again over fewer rows in the crate; the model's guard `_HAD_BUSY` answers only through the harness's key view, in the two
    # cases of KEY_IN_ROOM.md 2e ("Why the reading ends"), for this pair and no other
    bad += ["the guard of _list_had_in answered for %s: a case outside the two of KEY_IN_ROOM.md 2e" % (x,) for x in sorted(set(ST.HAD_FIRED) - {("xc", "m1c")})]
    return bad


PLANTS = ("seated_key_ends_person", "seated_agent_speaks", "seated_end_gives_voice", "vote_read_at_count", "both_seats_out_of_base", "seated_unlisted_votes",
          "leaving_by_signing_key", "leaving_both_kinds", "withdrawn_objection_counts", "machine_consent_by_list", "machine_uses_member_seat", "named_author_unread", "room_unsaid", "any_word_types_seat", "silent_row_person",
          "stated_scope_believed", "author_at_count", "named_key_by_list", "signed_over_head_rows", "own_void_by_key", "leaving_by_own_past",
          "seat_goes_with_key", "leaving_of_named_key", "list_ends_all_left_out", "held_record_over_list", "own_record_takes_seat", "author_read_beside_machines",
          "reply_back_by_key", "proposal_back_by_key", "list_answer_back_by_person", "request_withdrawal_needs_head", "silent_fact_on_list", "silent_fact_over_records",
          "own_name_is_nobodys", "own_name_by_list", "own_name_held_first", "own_machine_unread", "own_word_after_counts", "act_by_every_list", "vote_by_every_list", "one_key_many_voices", "cosigner_author_unread", "taken_back_place_decides", "own_name_unread", "linked_voice_takes_seat", "list_absent_removal_ends", "w:opened_by_presented",
          "leaving_reads_machine_seat", "w:ballot_back_by_key", "w:plain_withdrawal_unread", "w:plain_withdrawal_any")     # `w:`: a planted break of window.py


def main():
    bad = check(); caught = 0
    for b in bad: print("  DIFF", b[:260])
    for m in PLANTS:
        mut, name = (WN.MUT, m[2:]) if m.startswith("w:") else (ST.MUT, m)
        mut.add(name)
        try: n = check(1)
        finally: mut.discard(name)
        print("  plant %-26s %s" % (m, "caught by %d readings, first: %s" % (len(n), n[0][:120]) if n else "NOT CAUGHT"))
        caught += bool(n); bad += [] if n else ["planted break %s is not caught" % m]
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
