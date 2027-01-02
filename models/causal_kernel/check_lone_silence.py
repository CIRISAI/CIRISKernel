#!/usr/bin/env python3
"""
check_lone_silence.py: what counts as the target's silence in the lone path (CC 3.3.6.4). The held row (the receipt) cites,
in `cites` (wire `refs.also.cites`), the rows of the target its signer holds; of those the newest is the reference. A row
of the target is a sign of life only if its instant is LATER than the reference; a row that has the proposal in its past
always is; a row with no instant is one; with no reference every row is one (the reading before a held row could cite).
A cited row is never one, and it covers no other row: where the target saw the request and signed rows over it, a waiting
row must cite each of them, or the asker asks anew (a new request has those rows before it; cases `asked`, 0.7.15).
The same instants decide the held row's own validity (a row of the target in its past, beyond the proposal's, that is a
sign of life makes it no receipt) and the landing's recount.

    python3 -I check_lone_silence.py      exit 1 on any difference; CASES feed tools/kernel_fixtures.py (lone_silence.json)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_key_person as KP  # noqa: E402

ST, WN, CK, R = KP.ST, KP.WN, KP.CK, KP.R
EW = WN.secs("self_roster_evict")
POL = "self_roster_evict"
FIN = {"bad": 0, "n": 0}


def RULE(r, P, past):
    # (an answer to a row that opens no window is the seat rule's: window.rule reads that itself since 0.7.14)
    return WN.rule(r, P, past)


def outcome(rows, pid="op"):
    S = CK.concluded(CK.kept(list(rows)), RULE)
    return WN.outcome(S, pid, "recount") if S.C.get(pid) else "none"


def note(i, at, names=(), tgt="g1"):
    return R(i, "note", tgt, tuple(names), **({"at": at} if at is not None else {}), family="chat:message")


def world(old=(), cites="last", extra=(), keys=2):
    """Two keys g1 and its device k1: k1 proposes against g1. `old`: the target's rows (id, instant) held before the
    proposal; the held row cites `cites` ("last": the last of them; None: nothing; a tuple of ids); the landing is a window later."""
    o = [note(i, at) for i, at in old]
    ids = [x["id"] for x in o]
    cit = (ids[-1],) if cites == "last" and ids else (() if cites in ("last", None) else tuple(cites))
    p = WN.opener("op", "k1", POL, "S", ("d1",), target="g1", names=())
    rc = WN.receipt("r", "k1", "op", 0)
    rc = dict(rc, names=tuple(rc["names"]) + cit, **({"cites": cit} if cit else {}))
    L = WN.landing("L", "k1", "op", "r", "landed", EW, ())
    return [KP.GS, KP.GD1] + o + [p, rc, L] + list(extra)


def older_in_past():
    """The held row cites the newest row o1 (day 8) and has the older o0 (day 2) in its past as a parent, uncited: o0 is no later
    than the cited one, so it is no sign of life (MUTATION silence_newest_unread: the cites are not read, every row counts)."""
    rows = world([("o0", 2), ("o1", 8)], cites=("o1",))
    par = ("o1", "o0")
    return [dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + par)), parents=par) if r["id"] == "r" else r for r in rows]


def with_past(extra_name):
    """The held row cites o0 but has o1 (later) in its own past as well."""
    rows = world([("o0", 2), ("o1", 8)], cites=("o0",))
    return [dict(r, names=tuple(r["names"]) + (extra_name,)) if r["id"] == "r" else r for r in rows]


def each_removes_other(cites_b_landing=True, as_parent=True):
    """Each of the two keys asks to remove the other (k1 is A, g1 is B). A asks at 2 and posts at 3; B has only the post, asks at 4,
    posts at 5 and lands at 6. A's second post at 7 cites B's landing (or nothing), and A lands at 8. Instants are days."""
    day = EW
    pA = dict(WN.opener("op", "k1", POL, "S", ("d1",), target="g1"), at=2 * day)
    rA1 = WN.receipt("rA1", "k1", "op", 3 * day)
    pB = dict(WN.opener("opB", "g1", POL, "S", ("d1",), target="k1", names=("rA1",)), at=4 * day)
    rB = WN.receipt("rB", "g1", "opB", 5 * day)
    LB = WN.landing("LB", "g1", "opB", "rB", "landed", 6 * day)
    rA2 = dict(WN.receipt("rA2", "k1", "op", 7 * day), names=("op", "LB") if cites_b_landing else ("op",),
               **({"cites": ("LB",)} if cites_b_landing else {}),
               **({"parents": ("LB",)} if cites_b_landing and as_parent else {}))      # on the wire LB is in `names` once; `parents` says it is also a parent
    LA = WN.landing("LA", "k1", "op", "rA2", "landed", 8 * day)
    return [KP.GS, KP.GD1, pA, rA1, pB, rB, LB, rA2, LA]


def late_row_repair():
    """The asker's landing is contested by a row of the target signed after the one it cited (day 9, beside the landing); the asker
    then signs a new held row that cites that row, and a new landing that names the earlier one."""
    day = EW
    o0 = note("o0", 0)
    p = WN.opener("op", "k1", POL, "S", ("d1",), target="g1")
    r1 = dict(WN.receipt("r", "k1", "op", 1 * day), names=("op", "o0"), cites=("o0",))
    L1 = WN.landing("L", "k1", "op", "r", "landed", 3 * day)
    late = note("x", 9 * day)
    r2 = dict(WN.receipt("r2", "k1", "op", 10 * day), names=("op", "x"), cites=("x",))
    L2 = WN.landing("L2", "k1", "op", "r2", "landed", 12 * day, ("L",))
    return [KP.GS, KP.GD1, o0, p, r1, L1, late, r2, L2]


def asked(cites, again=None, again_cites=(), late=False, withdrawn=False):
    """The target saw a request and kept signing. k1 asks at day 2 (`op`); g1 then signs s0, s1 and s2, each with the request and
    the row before it in its past (days 3, 4, 5). `cites`: what the waiting row of `op` cites (None: no waiting row and no landing of `op`).
    `again`: k1 asks anew at day 10 (`op2`), naming `again` (the rows the new request has in its past); its waiting row cites
    `again_cites`, and it lands a day on. `late`: g1 signs once more inside the new day. `withdrawn`: k1 first withdraws `op`."""
    day = EW
    rows = [KP.GS, KP.GD1, dict(WN.opener("op", "k1", POL, "S", ("d1",), target="g1"), at=2 * day)]
    rows += [note("s%d" % i, (3 + i) * day, ("op",) + (("s%d" % (i - 1),) if i else ())) for i in range(3)]     # each on the one before

    def held(i, of, at, c):
        r = WN.receipt(i, "k1", of, at)
        return dict(r, names=tuple(r["names"]) + tuple(c), **({"cites": tuple(c)} if c else {}))
    if cites is not None:
        rows += [held("r", "op", 10 * day, cites), WN.landing("L", "k1", "op", "r", "landed", 11 * day)]
    if withdrawn:
        rows.append(WN.answer("w", "k1", "op", "withdraw", ("op",)))
    if again is not None:
        rows += [dict(WN.opener("op2", "k1", POL, "S", ("d1",), target="g1", names=tuple(again) + (("w",) if withdrawn else ())),
                      at=10 * day),
                 held("r2", "op2", 10 * day, again_cites), WN.landing("L2", "k1", "op2", "r2", "landed", 11 * day)]
        if late:
            rows.append(note("s9", 10 * day + 5, ("op2",)))
    return rows


_SEEN = ("s0", "s1", "s2")
# (name, rows, outcome): the proposal is "op"
CASES = [
    # the target saw the request and kept signing (a waiting row cites row by row; asking again starts a new day)
    ("the target signed three rows over the request, and a waiting row cites all three: it lands a day on", asked(_SEEN), "landed"),
    ("the waiting row cites only the newest of the three: a cited row covers no other, and the two uncited are signs of life",
     asked(("s2",)), "contested"),
    ("the waiting row cites two of the three: the third is a sign of life", asked(("s1", "s2")), "contested"),
    ("the asker asks anew, the new request having the three rows in its past and its waiting row citing the newest: the new "
     "request lands", asked(None, _SEEN, ("s2",)), "landed", "op2"),
    ("and the first request stays open", asked(None, _SEEN, ("s2",)), "open"),
    ("a new request that has the three rows in its past needs none of them cited: they are before it", asked(None, _SEEN),
     "landed", "op2"),
    ("a new request that does not have them in its past, its waiting row citing the newest: the older fall by their instants",
     asked(None, (), ("s2",)), "landed", "op2"),
    ("the target signs once more inside the new day: the new request is contested", asked(None, _SEEN, ("s2",), late=True),
     "contested", "op2"),
    ("the asker withdraws the first request and asks anew: the first is refused", asked(None, _SEEN, ("s2",), withdrawn=True),
     "refused"),
    ("and the new one lands", asked(None, _SEEN, ("s2",), withdrawn=True), "landed", "op2"),
    ("a lost phone: the target's rows all older than or equal to the cited one: lands", world([("o0", 0), ("o1", 5)]), "landed"),
    ("a later row, concurrent with the landing, is a sign of life", world([("o0", 0)], extra=[note("x", 9)]), "contested"),
    ("a row at the cited instant (a tie) is no sign of life", world([("o0", 5)], extra=[note("x", 5)]), "landed"),
    ("a row earlier than the cited one is no sign of life", world([("o0", 5)], extra=[note("x", 3)]), "landed"),
    ("a row with no instant is a sign of life", world([("o0", 5)], extra=[note("x", None)]), "contested"),
    ("a row with the proposal in its past is a sign of life at any instant", world([("o0", 5)], extra=[note("x", 1, names=("op",))]), "contested"),
    ("the held row cites none: every row of the target, held concurrent with the landing, counts", world([("o0", 5)], cites=None), "contested"),
    ("the held row cites none and a later row follows", world([("o0", 5)], cites=None, extra=[note("x", 9)]), "contested"),
    ("a cited row of the target with no instant gives no reference: every OTHER row counts (x does), the cited one never", world([("o0", None)], extra=[note("x", 1)]), "contested"),
    ("a cited row with no instant is never a sign of life itself: the same world without x lands", world([("o0", None)]), "landed"),
    ("the same with the cited row not held (V1: nothing older counts): lands",
     [r for r in world([("o0", None)]) if r["id"] != "o0"], "landed"),
    ("line 3: the target's own landing that removes the asker, older than the cited row and not in the held row's past: a sign of life",
     world([("o0", 3 * EW)]) + [dict(WN.opener("opB", "g1", POL, "S", ("d1",), target="k1"), at=1), WN.receipt("rB", "g1", "opB", 2),
                                      WN.landing("LB", "g1", "opB", "rB", "landed", EW + 2)], "contested"),
    ("a lost phone with an old objection to something else, cited and not named: it comes off (line 3 is narrow)",
     [dict(r, kind="answer", of="zz", says="raised") if r["id"] == "o0" else r for r in world([("o0", 1)])], "landed"),
    ("the cited row not held and the target objects: contested",
     [r for r in world([("o0", None)]) if r["id"] != "o0"] + [WN.answer("ob", "g1", "op", "raised")], "contested"),
    ("the cited row not held and a later plain row of the target (no objection): V1 lands",
     [r for r in world([("o0", 2)]) if r["id"] != "o0"] + [note("x", 9)], "landed"),
    ("the newest of the rows cited is the reference", world([("o0", 2), ("o1", 8)], cites=("o0", "o1"), extra=[note("x", 6)]), "landed"),
    ("the newest of the rows cited is the reference: one past it counts", world([("o0", 2), ("o1", 8)], cites=("o0", "o1"), extra=[note("x", 9)]), "contested"),
    ("the held row cites only an older row: a later row of the target, concurrent with the landing, counts", world([("o0", 2), ("o1", 8)], cites=("o0",)), "contested"),
    ("a later row of the target in the held row's past, beyond the cited one: no receipt", with_past("o1"), "open"),
    ("each asks to remove the other: A's landing has B's landing in its past (A's own removal landed): it concludes nothing",
     each_removes_other(True), "open"),
    ("each asks to remove the other: B's proposal reads landed", each_removes_other(True), "landed", "opB"),
    ("each asks to remove the other, A's second post cites nothing: A's landing has no B landing in its past, B's row beside it counts",
     each_removes_other(False), "contested"),
    ("each asks to remove the other: A only CITES B's landing (no parent): nothing is waited for, and both read contested",
     each_removes_other(True, False), "contested"),
    ("... and B's proposal reads contested too", each_removes_other(True, False), "contested", "opB"),
    ("a late row of the target (after the cited one) beside the first landing: the first landing alone is contested",
     late_row_repair()[:-2] + late_row_repair()[-3:-2] if False else [x for x in late_row_repair() if x["id"] not in ("r2", "L2")], "contested"),
    ("a late row of the target, then a new held row citing it and a new landing naming the first: the second landing stands",
     late_row_repair(), "landed"),
    ("the held row cites the newest row and has an older one in its past, uncited: the older is no sign of life, it lands",
     older_in_past(), "landed"),
    ("a row of another key cited gives no reference", world([("o0", 5)], cites=("o0",), extra=[note("z", 99, tgt="k1")]), "landed"),
]


def main():
    bad = 0
    for name, rows, want, *pid in CASES:
        got = outcome(rows, *pid)
        ok = got == want
        bad += not ok
        print("  %-110s %-10s %s" % (name[:110], got, "ok" if ok else "DIFFERS (expected %s)" % want))
    # every arrival order reads the same
    import random
    rnd = random.Random(5)
    for name, rows, want, *pid in CASES:
        for _ in range(12):
            o = list(rows)
            rnd.shuffle(o)
            S = CK.arrive(o, RULE)
            pq = pid[0] if pid else "op"
            got = WN.outcome(S, pq, "recount") if S.C.get(pq) else "none"
            if got != want:
                bad += 1
                print("  ORDER-DEPENDENT: %s: got %s expected %s" % (name, got, want))
                break
    caught = 0
    PLANTS = ("silence_past_unread", "silence_tie_alive", "silence_no_instant_silent", "silence_unheld_counts_all",
              "silence_line3_unread", "silence_line3_wide", "silence_cited_row_counts", "silence_cite_covers_past",
              "silence_newest_unread")
    for pl in PLANTS:
        WN.MUT.add(pl)
        try:
            hit = [c[0] for c in CASES if outcome(c[1], *c[3:]) != c[2]]
        finally:
            WN.MUT.discard(pl)
        caught += bool(hit)
        print("  plant %-26s %s" % (pl, ("caught by %d cases" % len(hit)) if hit else "NOT CAUGHT"))
    bad += len(PLANTS) - caught
    print("check_lone_silence: %d cases, %d differences, %d/%d plants caught" % (len(CASES), bad, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
