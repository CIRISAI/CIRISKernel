#!/usr/bin/env python3
"""
check_device_list.py: which rows of a person's device list a peer is owed (seat.device_list_owed; D10 of
PERSONS_AND_DEVICES.md; one device list per person, placed at `self`). Separate from audience.audiences: the audience of a
`self` row is not changed by it.

The check: a reader that holds only a device-signed row plus what device_list_owed returns reads the same device list as the
person's own node (person_keys, and the person each key counts as), in every arrival order, over two and three devices, the
first device removed, one added back, and a one-day change that was later undone. And the answers themselves: a landed
one-day change brings its request, waiting row, landing and answers (an objection after the landing too); a request still
open brings nothing; another person's rows are never owed.

    python3 -I check_device_list.py      the worlds, the arrival orders, the planted breaks; exit 1 on any difference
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
import check_key_person as KP  # noqa: E402

CK, R = ST.CK, ST.R
RULE = lambda r, P, past: WN.rule(r, P, past)
EW = WN.secs("self_roster_evict")
found, add, evict = KP.found, KP.add, KP.evict


def world(rows):
    return CK.concluded(CK.kept(list(rows)), RULE)


def rec(k):
    return ST.offer("rec_" + k, k, k, "registered", k, "self")


F = found("S", "g1")
D1 = add("d1", "S", "k1", ("g1",), ("S",))
D2 = add("d2", "S", "k2", ("g1", "k1"), ("d1",))
E_G1 = evict("e1", "S", "g1", ("k1", "k2"), ("d2",))                       # the first device removed
E_K2 = evict("e2", "S", "k2", ("g1", "k1"), ("d2",))
D3 = add("d3", "S", "k2", ("g1", "k1"), ("e2",))                           # k2 added back
RECS = [dict(rec(k), at=1) for k in ("g1", "k1", "k2")]       # key records carry their instant
T = found("T", "t1")                                                       # another person's list


def note(i, k, names):
    return R(i, "note", k, tuple(names))


def lone(opener, target, pid="op", tag="", answers=(), landed=True, receipt=True):
    rows = [WN.opener(pid, opener, "self_roster_evict", "S", ("d1",), target=target)]
    rows += [WN.answer(a, who, pid, says, (pid,)) for a, who, says in answers]
    if receipt:
        rows.append(WN.receipt("r" + tag, opener, pid, 0))
    if landed:
        rows.append(WN.landing("L" + tag, opener, pid, "r" + tag, "landed", EW, tuple(a for a, _, _ in answers)))
    return rows


LATE = WN.answer("late", "g1", "op", "object", ("op",))                    # an objection that does not name the landing
# (name, the person's rows, the received rows, the ids that must be owed, the ids that must not)
WORLDS = [
    ("two devices", [F, D1] + RECS[:2], [note("n1", "k1", ("d1",))], {"S", "d1", "rec_g1", "rec_k1"}, {"T"}),
    ("three devices", [F, D1, D2] + RECS, [note("n2", "k2", ("d2",))], {"S", "d1", "d2", "rec_k2"}, set()),
    ("the first device removed", [F, D1, D2, E_G1] + RECS, [note("n3", "k1", ("e1",))], {"S", "d1", "d2", "e1"}, set()),
    ("one device removed and added back", [F, D1, D2, E_K2, D3] + RECS, [note("n4", "k2", ("d3",))],
     {"S", "d1", "d2", "e2", "d3"}, set()),
    ("a one-day removal that landed", [F, D1, RECS[1]] + lone("k1", "g1"), [note("n5", "k1", ("L",))],
     {"S", "d1", "op", "r", "L", "rec_k1"}, set()),
    ("a one-day removal that landed, a later answer naming the landing", [F, D1, RECS[1]] + lone("k1", "g1")
     + [WN.answer("after", "g1", "op", "object", ("L",))], [note("n6", "k1", ("L",))],
     {"S", "d1", "op", "r", "L", "after"}, set()),
    ("a one-day removal undone by an objection that does not name the landing", [F, D1, RECS[1]] + lone("k1", "g1") + [LATE],
     [note("n7", "g1", ("S",))], {"S", "d1"}, {"op", "r", "L", "late"}),
    ("a one-day removal that landed and then the key added back", [F, D1, RECS[0]] + lone("g1", "k1")
     + [add("d9", "S", "k1", ("g1",), ("L",))], [note("n8", "k1", ("d9",))], {"S", "d1", "op", "r", "L", "d9"}, set()),
    ("a request still open: nothing of it", [F, D1, RECS[1]] + lone("k1", "g1", landed=False),
     [note("n9", "g1", ("S",))], {"S", "d1"}, {"op", "r"}),
    ("another person's rows are never owed", [F, D1, T] + RECS[:2] + [rec("t1"), add("b1", "T", "t2", ("t1",), ("T",))],
     [note("n10", "k1", ("d1",))], {"S", "d1"}, {"T", "b1", "rec_t1"}),
    ("nothing owed where the peer may receive no row of the person", [F, D1] + RECS[:2], [], set(), {"S", "d1"}),
    ("a received row of another person's device: nothing", [F, D1, T] + RECS[:2], [note("n11", "t1", ("T",))], set(),
     {"S", "d1"}),
]
def citing(rows, rid, cites):
    """The row `rid` among rows, naming `cites` too (a waiting row cites the target's newest row)."""
    return [dict(r, cites=tuple(cites)) if r["id"] == rid else r for r in rows]


RV2 = CK.row("rvk2", "revoke", "k2", ("d2",), key="k2", ra=None)              # the second device revoked itself
RV1 = CK.row("rvk1", "revoke", "g1", ("S",), key="g1", ra=5)                  # the first, with a stated moment
AWS = WN.secs("self_roster_add")
ADD2 = [dict(WN.opener("opA2", "g1", "self_roster_add", "S", ("d1",)), to=("k2",), cosigners=("k2",), at=1),
        WN.receipt("rA2", "g1", "opA2", 0), dict(WN.landing("LA2", "g1", "opA2", "rA2", "landed", AWS, ()), at=AWS),
        WN.answer("late2", "k1", "opA2", "object", ("opA2",))]            # an addition by the day, undone by an objection after it
MB = citing([dict(r, at=1) if r["id"] == "opB" else r for r in lone("k1", "g1", pid="opB", tag="B")], "rB", ("LA2",))   # the removal's waiting row cites it
MA = [dict(r, at=1) if r["id"] == "opA" else r for r in lone("g1", "k1", pid="opA", tag="A")]     # a mutual removal: each removes the other
MB1 = citing(MB, "rB", ("LA",))                                   # B's waiting row cites A's landing
REC_G1 = RECS[0]                                                  # the target's key record, with its instant
BESIDE = [F, D1, RECS[1]] + lone("k1", "g1") + [REC_G1]                     # the target's key record held beside the request
WORLDS += [
    ("the second device revoked itself", [F, D1, D2, RV2] + RECS, [note("n12", "k1", ("d1",))],
     {"S", "d1", "d2", "rvk2"}, set()),
    ("the first device revoked itself with a stated moment", [F, D1, RV1] + RECS[:2], [note("n13", "k1", ("d1",))],
     {"S", "d1", "rvk1"}, set()),
    ("a mutual removal: a waiting row cites the other device's landing and does not name it as a change of the list: neither stands",
     [F, D1] + RECS[:2] + MA + MB1, [note("n14", "k1", ("LB",))], {"S", "d1"}, {"opA", "rA", "LA", "opB", "rB", "LB"}),
    ("a removal whose waiting row cites a request of the removed device that never landed: the cited request is owed with it",
     [F, D1] + RECS[:2] + MA[:1] + citing(MB, "rB", ("opA",)), [note("n19", "k1", ("LB",))], {"S", "d1", "opA", "opB", "rB", "LB"}, set()),
    ("a waiting row cites a row of the list that is not in force (an addition undone after its landing): handed over with what it rests on",
     [F, D1] + RECS[:2] + ADD2 + MB, [note("n14", "k1", ("LB",))],
     {"S", "d1", "opB", "rB", "LB", "LA2", "opA2", "rA2", "late2"}, set()),
    ("the target's key record beside the request, no waiting row cites it: a sign of life, the removal stands not", BESIDE,
     [note("n15", "k1", ("L",))], {"S", "d1", "rec_g1"}, {"op", "L"}),
    ("the target's key record beside the request, the waiting row cites it", citing(BESIDE, "r", ("rec_g1",)),
     [note("n16", "k1", ("L",))], {"S", "d1", "op", "r", "L", "rec_g1"}, set()),
    ("KEY RECORD WITHOUT AN INSTANT, cited: the cited row is never a sign of life, so the removal stands (the caller must present the "
     "instant of every OTHER row of the target)",
     citing([dict(r, at=None) if r["id"] == "rec_g1" else r for r in BESIDE], "r", ("rec_g1",)), [note("n18", "k1", ("L",))],
     {"S", "d1", "op", "r", "L", "rec_g1"}, set()),
    ("KEY RECORD WITHOUT AN INSTANT, cited, and another row of the target with none beside: that one is a sign of life",
     citing([dict(r, at=None) if r["id"] == "rec_g1" else r for r in BESIDE], "r", ("rec_g1",)) + [note("ng2", "g1", ())],
     [note("n19", "k1", ("L",))], {"S", "d1", "rec_g1"}, {"op", "L"}),
    ("the waiting row cites the key record, and a NEWER row of the target is held beside",
     citing(BESIDE, "r", ("rec_g1",)) + [dict(note("ng", "g1", ()), at=3)], [note("n17", "k1", ("L",))],
     {"S", "d1", "rec_g1"}, {"op", "L"}),
]
# a waiting row that cites the target's newest row, which is private: the row travels, the cited row does not. WAITING for
# the `named-rows` branch: a reader does not wait for a row named as cited (it becomes an equality check once merged)
PRIV = dict(note("priv", "g1", ("S",)), at=1)
CITING = dict(WN.receipt("r", "k1", "op", 0), cites=("priv",))
CITED = [F, D1, RECS[1], PRIV, WN.opener("op", "k1", "self_roster_evict", "S", ("d1",), target="g1"), CITING,
         WN.landing("L", "k1", "op", "r", "landed", EW, ())]
KEYS = ("g1", "k1", "k2")                                        # the person's own keys: another person's are not read


def read(S):
    P = list(S.Cs)
    return (sorted(ST.person_keys(S, "g1")), tuple(ST.rep_of(P, k) for k in KEYS))


def check(mut=()):
    problems = []
    ST.MUT.clear(); ST.MUT.update(mut)
    rnd = random.Random(11)
    try:
        for name, rows, received, must, mustnot in WORLDS:
            S = world(rows + received)
            have = {r["id"] for r in rows}
            got = ST.device_list_owed(S, "g1", [r["id"] for r in received])
            for i in must:
                if i not in got:
                    problems.append("%s: %s must be owed, got %s" % (name, i, sorted(got)))
            for i in mustnot:
                if i in got:
                    problems.append("%s: %s must not be owed" % (name, i))
            if not received or not must:
                continue
            want = read(world(rows))
            for _ in range(6):
                held = [r for r in rows + received if r["id"] in got or r in received]
                rnd.shuffle(held)
                if read(world(held)) != want:
                    problems.append("%s: a reader holding the received row and the owed rows reads %s, the person's node %s"
                                    % (name, read(world(held)), want))
                    break
    finally:
        ST.MUT.clear()
    return problems


PLANTS = ("devlist_later_removal_left_out", "devlist_landing_without_request", "devlist_open_included",
          "devlist_other_person", "devlist_late_answers_left_out", "devlist_records_left_out", "devlist_cited_handed_out",
          "devlist_revocations_left_out", "devlist_cited_list_row_left_out")


def check_cited(mut=()):
    problems = []
    ST.MUT.clear(); ST.MUT.update(mut)
    try:
        S = world(CITED + [note("nc", "k1", ("L",))])
        got = ST.device_list_owed(S, "g1", ["nc"])
        if "priv" in got:
            problems.append("cited: the target's newest row, cited by the waiting row, is handed out")
        if not {"op", "r", "L"} <= got:
            problems.append("cited: the request, the waiting row and the landing must be owed, got %s" % sorted(got))
    finally:
        ST.MUT.clear()
    return problems


def report():
    """The key record beside the request: what the person's own node and a contact each read."""
    for name, rows, received, must, _ in WORLDS:
        if "key record" not in name and "NEWER" not in name:
            continue
        S = world(rows + received)
        got = ST.device_list_owed(S, "g1", [r["id"] for r in received])
        held = [r for r in rows + received if r["id"] in got or r in received]
        print("  %s: own node %s, contact %s" % (name, read(world(rows)), read(world(held))))


def main():
    if "-v" in sys.argv:
        report()
    bad = check() + check_cited()
    caught = 0
    for m in PLANTS:
        if check((m,)) or check_cited((m,)):
            caught += 1
        else:
            bad.append("planted break %s is not caught" % m)
    for b in bad:
        print(b)
    print("RESULT: %s: %d worlds, 6 arrival orders each, %d of %d planted breaks caught" % (
        "ok" if not bad else "%d problems" % len(bad), len(WORLDS), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
