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
def ballots(taker=None):
    """m2 opens the members' decision on a moderation fallback; m1 and m2 vote for it and m3 against; `taker` has taken m1's ballot back in the
    landing's past, and then it is one against one."""
    vs = [dict(WN.answer("v_" + k, k, "pz", w), names=("pz",) + LN) for k, w in (("m1", "for"), ("m2", "for"), ("m3", "against"))]
    tb = [out("tb", taker, "v_m1", ("v_m1",))] if taker else []
    return BASE + [WN.opener("pz", "m2", "moderation_fallback", "g", ("ag",))] + vs + tb + [WN.receipt("w", "m2", "pz", 0),
        WN.landing("Ld", "m2", "pz", "w", "fallback", WN.secs("moderation_fallback"), tuple(v["id"] for v in vs) + tuple(t["id"] for t in tb))]


CASES += [
    ("m1 and m2 vote for the fallback and m3 against: decided", ballots(), {"Ld": T}, {"pz": "fallback"}),
    ("m1 takes the ballot back under the first key: one against one, not decided", ballots("m1"), {"tb": T}, {"pz": "!fallback"}),
    ("m1 takes the ballot back under the second device: the same", ballots("m1b"), {"tb": T}, {"pz": "!fallback"}),
    ("the agent, whose key m1's list names, takes m1's ballot back: it takes nothing back, and the decision stands", ballots("AG"), {"tb": F}, {"pz": "fallback"}),
]


def read(rows):
    ST.forget_memos()
    S = CK.concluded(CK.kept(list(rows)), CR.RULE)
    Q = ST.Seats(S)
    return S, Q


def check(orders=4):
    bad = []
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
    return bad


PLANTS = ("seated_key_ends_person", "seated_agent_speaks", "seated_end_gives_voice", "w:ballot_back_by_key")     # `w:`: a planted break of window.py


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
