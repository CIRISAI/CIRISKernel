#!/usr/bin/env python3
"""
check_target_assent.py: the key an eviction names, in a person's own roster, assents to it and only assents
(CC 3.3.6.4: "At two keys the quorum path is both keys"; the policy row `self_roster_evict`, cell `counted.target_voice`).

The cell: `no` today; `assent` is the reading here. `yes` stays the target of an addition, a full voice of the floor
(`target_votes`); `assent` is told apart from it by its own field (`target_assents`) and is read only where the row removes.

The rule, read by two twins (seat.quorum_standing / count_met, and window.table_outcome):
    1  the key an eviction names counts toward its approval where it signs the proposal, cosigns it or assents by an answer
       row; a key that says two things says nothing
    2  no key's assent is read for another key: a signature the key view does not count on the row is no voice
    3  its raised counts toward nothing; any row the key signs inside the lone path's window refuses that path, an assent
       among them
    4  the size counted over includes the evicted key

    python3 -I check_target_assent.py      exit 1 on any difference
"""
import copy
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_key_person as KP  # noqa: E402
import window as WN  # noqa: E402

ST, CK, ELW = KP.ST, KP.CK, KP.ELW
S, A2, Q3, E3, ans, evict, nm = KP.S, KP.A2, KP.Q3, KP.E3, KP.ans, KP.evict, KP.nm
POL = "self_roster_evict"
FIN = {"bad": []}


def under(cell, plant=()):
    """Context: the policy cell, and planted breaks."""
    class C:
        def __enter__(s):
            s.was = dict(ST.TARGET_VOICE), set(ST.MUT), set(WN.MUT)
            ST.TARGET_VOICE[POL] = cell
            for p in plant:
                (WN.MUT if p.startswith("window_") else ST.MUT).add(p)
        def __exit__(s, *a):
            ST.TARGET_VOICE.clear(); ST.TARGET_VOICE.update(s.was[0])
            ST.MUT.clear(); ST.MUT.update(s.was[1]); WN.MUT.clear(); WN.MUT.update(s.was[2])
    return C()


def stand(rows, rid, kv=None):
    if kv is not None:
        ST.KEY_VIEW.append(kv)
    try:
        return KP.stand_of(KP.answer_state(rows), rid)
    finally:
        if kv is not None:
            ST.KEY_VIEW.pop()


def every_order(rows, rid, kv=None):
    """The standing in every arrival order (the reordered rows up to six, else forty shuffles) equals the batch's."""
    want = stand(rows, rid, kv)
    for o in KP.orders(rows)[:41]:
        if kv is not None:
            ST.KEY_VIEW.append(kv)
        try:
            got = KP.stand_of(CK.arrive(ELW.opened(o), KP.RULE), rid)
        finally:
            if kv is not None:
                ST.KEY_VIEW.pop()
        if got != want:
            return None
    return want


def want(name, got, exp):
    if got != exp:
        FIN["bad"].append("%s: got %r, expected %r" % (name, got, exp))
    return "ok" if got == exp else "DIFFERS (expected %r)" % (exp,)


# rosters: two keys (k1, k2), three (k1, k2, k3), four (k1 .. k4)
Q4 = Q3 + [nm(KP.add("q4", "S", "k4", ("k1",), ("q3",)), "n2"), ans("n3", "k3", "q4", "assent")]
n3 = lambda r: nm(r, "n2", "n3")

E2 = evict("e2", "S", "k2", ("k1",), ("a2",))
E2C = evict("e2", "S", "k2", ("k1", "k2"), ("a2",))
E3C = nm(evict("e3", "S", "k3", ("k1", "k3"), ("q3",)), "n2")
E4 = n3(evict("e4", "S", "k4", ("k1",), ("q4",)))
T1 = nm(evict("t1", "S", "k1", ("k3",), ("q3",)), "n2")                      # the thief holds k3 and proposes to evict k1
T1F = nm(evict("t1", "S", "k1", ("k3", "k1"), ("q3",)), "n2")                # ... and lists k1 as a cosigner
T2 = nm(evict("t2", "S", "k2", ("k3",), ("q3",)), "n2")

# (name, rows, proposal, kv, standing today (cell `no`), standing under `assent`)
QUORUM = [
    ("two keys: the proposer alone, open", [S, A2, E2], "e2", None, "open", "open"),
    ("two keys: both keys sign the proposal (the target cosigns)", [S, A2, E2C], "e2", None, "open", "landed"),
    ("two keys: the target assents by an answer row", [S, A2, E2, ans("w", "k2", "e2", "assent")], "e2", None, "open", "landed"),
    ("two keys: the target raised, open", [S, A2, E2, ans("w", "k2", "e2", "raised")], "e2", None, "open", "open"),
    ("two keys: the target assents and raises, it says nothing", [S, A2, E2, ans("w", "k2", "e2", "assent"), ans("v", "k2", "e2", "raised")],
     "e2", None, "open", "open"),
    ("two keys: the target cosigns, a raise follows: the count was met in the row, the raise changes nothing",
     [S, A2, E2C, ans("v", "k2", "e2", "raised")], "e2", None, "open", "landed"),
    ("two keys: a stranger's assent", [S, A2, E2, ans("w", "k9", "e2", "assent")], "e2", None, "open", "open"),
    ("two keys: an assent to another proposal", [S, A2, E2, ans("w", "k2", "x", "assent")], "e2", None, "open", "open"),
    ("three keys: the target assents, two of three", Q3 + [E3, ans("w", "k3", "e3", "assent")], "e3", None, "open", "landed"),
    ("three keys: the target cosigns", Q3 + [E3C], "e3", None, "open", "landed"),
    ("three keys: another key assents (today's reading)", Q3 + [E3, ans("w", "k2", "e3", "assent")], "e3", None, "landed", "landed"),
    ("three keys: the proposer alone", Q3 + [E3], "e3", None, "open", "open"),
    ("three keys: the target raised", Q3 + [E3, ans("w", "k3", "e3", "raised")], "e3", None, "open", "open"),
    ("three keys: the target and the other key raise: the target's raised is no part of the count",
     Q3 + [E3, ans("w", "k3", "e3", "raised"), ans("v", "k2", "e3", "raised")], "e3", None, "open", "open"),
    ("three keys: the target raised, another assents", Q3 + [E3, ans("w", "k3", "e3", "raised"), ans("v", "k2", "e3", "assent")],
     "e3", None, "landed", "landed"),
    ("three keys: a thief holding k3 proposes to evict k1", Q3 + [T1], "t1", None, "open", "open"),
    ("three keys: the thief lists k1 as a cosigner, k1's signature is not on the row", Q3 + [T1F], "t1", lambda row, k: not (row == "t1" and k == "k1"),
     "open", "open"),
    ("three keys: the same row where the key view counts every listed signature", Q3 + [T1F], "t1", None, "open", "landed"),
    ("three keys: the thief proposes to evict k2, which signs nothing", Q3 + [T2], "t2", None, "open", "open"),
    ("three keys: the thief's own assent on its proposal", Q3 + [T1, ans("w", "k3", "t1", "assent")], "t1", None, "open", "open"),
    ("four keys: the target assents, two of four", Q4 + [E4, ans("w", "k4", "e4", "assent")], "e4", None, "open", "open"),
    ("four keys: the target and one key assent, three of four", Q4 + [E4, ans("w", "k4", "e4", "assent"), ans("v", "k2", "e4", "assent")],
     "e4", None, "open", "landed"),
    ("four keys: the target assents, one key assents beside it", Q4 + [E4, ans("v", "k2", "e4", "assent")], "e4", None, "open", "open"),
]
# an addition's target is no voice of it either way; the cell is read only where the row removes
ADD = [("two keys: the key an addition names assents to its own addition (today's reading)",
        [S, A2, KP.add("p3", "S", "k3", ("k1",), ("a2",)), ans("w", "k3", "p3", "assent")], "p3", None, "open", "open")]


def quorum():
    print("QUORUM twin (seat.quorum_standing, count_met)")
    for name, rows, rid, kv, today, new in QUORUM + ADD:
        with under("no"):
            a = every_order(rows, rid, kv)
        with under("assent"):
            b = every_order(rows, rid, kv)
        print("  %-92s today %-7s %-3s | assent %-7s %s" % (name[:92], a, "ok" if a == today else "BAD", b, want("assent " + name, b, new)))
        want("today " + name, a, today)


def exhaustive():
    """Item 5. Every eviction of the last key of a roster of 2, 3 and 4 keys by k1, over every set of the others' assents and
    the target's say (nothing, assent, cosign, raised, assent and raised): the standing today and under `assent`."""
    print("EXHAUSTIVE: evictions of the last key, k1 proposing; every open one that lands under `assent`")
    base = {2: ([S, A2], ("a2",), ""), 3: (Q3, ("q3",), "n2"), 4: (Q4, ("q4",), "n2,n3")}
    flips, total = [], 0
    for n, (rows0, head, names) in base.items():
        keys = ["k%d" % i for i in range(2, n + 1)]
        tgt, others = keys[-1], keys[:-1]
        for r in range(len(others) + 1):
            for yes in itertools.combinations(others, r):
                for say in ("none", "assent", "cosign", "raised", "both"):
                    ev = evict("ex", "S", tgt, ("k1", tgt) if say == "cosign" else ("k1",), head)
                    ev = nm(ev, *[x for x in names.split(",") if x])
                    rows = rows0 + [ev] + [ans("y" + k, k, "ex", "assent") for k in yes]
                    if say in ("assent", "both"):
                        rows.append(ans("ta", tgt, "ex", "assent"))
                    if say in ("raised", "both"):
                        rows.append(ans("tr", tgt, "ex", "raised"))
                    with under("no"):
                        a = stand(rows, "ex")
                    with under("assent"):
                        b = stand(rows, "ex")
                    total += 1
                    if (a, b) != ("open", "landed") and a != b:
                        FIN["bad"].append("exhaustive %d %s %s: %s -> %s" % (n, yes, say, a, b))
                    if a != b:
                        flips.append((n, yes, say))
                    should = say in ("assent", "cosign") and 2 * (len(yes) + 2) > n and a != "landed"
                    if should != (a != b):
                        FIN["bad"].append("exhaustive %d %s %s: expected a flip %s" % (n, yes, say, should))
    print("  %d worlds; %d change, all open -> landed: %s" % (total, len(flips), sorted({(n, len(y) + 1, s) for n, y, s in flips})))
    ok = all(say in ("assent", "cosign") and 2 * (len(y) + 2) > n for n, y, say in flips)
    print("  every one has the target's assent or cosign and a strict majority of the roster with it: %s" % want("flips", ok, True))
    print("  and every open world with the target's assent or cosign and that majority flips (checked in the loop): %s" % (
        "ok" if not [b for b in FIN["bad"] if b.startswith("exhaustive")] else "DIFFERS"))


# ---- the window twin --------------------------------------------------------------------------------------------------
def built(cell):
    row = copy.deepcopy([f for f in WN.policy_table()["families"] if f["family"] == POL][0])
    row["counted"]["target_voice"]["value"] = cell
    return WN.spec_from_policy(row, WN.policy_table(), None, "self")


def roster_g(n):
    ks = tuple("d%d" % i for i in range(1, n + 1))
    return ST.offer("g", "d1", ks, "self", "@", "self", cosigners=ks[1:])


def win(spec, rows):
    saved = WN.WINDOWS[POL]
    WN.WINDOWS[POL] = spec
    try:
        return WN.outcomes(CK.concluded(CK.kept(list(rows)), WN.rule), "p")["recount"]
    finally:
        WN.WINDOWS[POL] = saved


def window():
    print("WINDOW twin (window.table_outcome over the table the row gives)")
    W = WN.secs(POL)
    A = lambda i, s, w: WN.answer(i, s, "p", w)
    opn = lambda n, tgt: WN.opener("p", "d1", POL, "g", ("g",), target=tgt)
    g2, g3, g4 = roster_g(2), roster_g(3), roster_g(4)
    lone = lambda g, tgt, extra: [g, opn(0, tgt), WN.receipt("r", "d1", "p", 0)] + extra + [WN.landing("L", "d1", "p", "r", "landed", W)]
    cases = [
        # name, rows, outcome under `no`, under `assent`
        ("two keys: the proposer alone", [g2, opn(2, "d2")], "open", "open"),
        ("two keys: the target assents", [g2, opn(2, "d2"), A("a", "d2", "assent")], "landed", "landed"),
        ("two keys: the target raised: today refused at once, under assent open", [g2, opn(2, "d2"), A("a", "d2", "raised")], "refused", "open"),
        ("three keys: the target assents", [g3, opn(3, "d3"), A("a", "d3", "assent")], "landed", "landed"),
        ("three keys: another assents", [g3, opn(3, "d3"), A("a", "d2", "assent")], "landed", "landed"),
        ("three keys: the target and one key raise", [g3, opn(3, "d3"), A("a", "d3", "raised"), A("b", "d2", "raised")], "refused", "open"),
        ("three keys: both others raised, a thief proposing to evict d1: the target's raised is out of the count under assent",
         [g3, WN.opener("p", "d3", POL, "g", ("g",), target="d1"), A("a", "d1", "raised"), A("b", "d2", "raised")], "refused", "open"),
        ("four keys: the target assents, two of four", [g4, opn(4, "d4"), A("a", "d4", "assent")], "open", "open"),
        ("lone path, four keys: the target's assent is a row it signed inside the window, the landing's count does not stand",
         lone(g4, "d4", [A("a", "d4", "assent")]), "contested", "contested"),
        ("lone path, four keys: the target silent, the landing stands", lone(g4, "d4", []), "landed", "landed"),
    ]
    # the third case of the thief: a stranger's answer
    for name, rows, no_, as_ in cases:
        a, b = win(built("no"), rows), win(built("assent"), rows)
        print("  %-100s no %-8s %-3s | assent %-8s %s" % (name[:100], a, "ok" if a == no_ else "BAD", b, want("window assent " + name, b, as_)))
        want("window no " + name, a, no_)


def cells():
    print("THE CELL, and the word")
    pol = WN.policy_table()
    rows = {f["family"]: f for f in pol["families"]}
    v = {f: rows[f]["counted"]["target_voice"]["value"] for f in rows if rows[f].get("counted")}
    print("  target_voice today: %s" % {k: x for k, x in v.items() if x not in (None, "unstated")})
    ci = copy.deepcopy(rows["community_invite"])
    s1 = WN.spec_from_policy(ci, pol, ci["base"] == "active" and None, "member") if False else None
    # the word: yes (an addition's full voice) against assent (a removal's approval only), each its own field
    ev_assent, ev_no = built("assent"), built("no")
    want("assent: target_votes", ev_assent["target_votes"], False)
    want("assent: target_assents", ev_assent["target_assents"], True)
    want("no: target_assents", ev_no["target_assents"], False)
    want("no: target_votes", ev_no["target_votes"], False)
    print("  self_roster_evict `assent`: target_votes %s, target_assents %s; `no`: target_votes %s, target_assents %s" % (
        ev_assent["target_votes"], ev_assent["target_assents"], ev_no["target_votes"], ev_no["target_assents"]))
    for fam in ("community_invite",):
        row = rows[fam]
        if row["counted"]["target_voice"]["value"] == "yes":
            sp = WN.spec_from_policy(row, pol, None, "member") if row["counted"]["count_set"]["value"].count("+") == 0 else None
            print("  %s (target_voice yes): target_votes %s" % (fam, None if sp is None else sp["target_votes"]))
    bad = copy.deepcopy(rows["community_invite"])
    bad["counted"]["target_voice"]["value"] = "assent"
    try:
        WN.spec_from_policy(bad, pol, None, "member")
        got = "built"
    except WN.PolicyRefusal as e:
        got = "refused: " + str(e)[:80]
    print("  an addition's row reading `assent`: %s  %s" % (got, want("assent on an addition", got.startswith("refused"), True)))
    bad2 = copy.deepcopy(rows[POL])
    bad2["counted"]["target_voice"]["value"] = "yes"
    try:
        WN.spec_from_policy(bad2, pol, None, "self")
        got2 = "built"
    except WN.PolicyRefusal as e:
        got2 = "refused"
    print("  a removal's row reading `yes`: %s  %s" % (got2, want("yes on a removal", got2, "refused")))


# ---- the plants ---------------------------------------------------------------------------------------------------------
def plants():
    print("PLANTS (each must change a case)")
    sp = lambda c: (c["spec"] if False else None)
    seat = [
        ("c1  target_assent_unread: the cell read as `no`", "target_assent_unread", [S, A2, E2C], "e2", None, "landed", "open"),
        ("c2  cosigner_key_unchecked: a listed signature counted without the key view", "cosigner_key_unchecked",
         Q3 + [T1F], "t1", lambda row, k: not (row == "t1" and k == "k1"), "open", "landed"),
        ("c2  stranger_assent: a non-key's assent counted", "stranger_assent", [S, A2, E2, ans("w", "k9", "e2", "assent")], "e2", None, "open", "landed"),
        ("c3  target_raised_counts: the target's raised in the cancel count", "target_raised_counts",
         Q3 + [E3, ans("w", "k3", "e3", "raised"), ans("v", "k2", "e3", "raised")], "e3", None, "open", "refused"),
        ("c4  target_out_of_base: the size without the evicted key", "target_out_of_base", [S, A2, E2], "e2", None, "open", "landed"),
    ]
    for name, plant, rows, rid, kv, norm, planted in seat:
        with under("assent"):
            a = stand(rows, rid, kv)
        with under("assent", (plant,)):
            b = stand(rows, rid, kv)
        print("  %-86s rule %-7s planted %-7s %s" % (name, a, b, want("plant " + plant, (a, b), (norm, planted))))
    A = lambda i, s, w: WN.answer(i, s, "p", w)
    g2, g3, g4 = roster_g(2), roster_g(3), roster_g(4)
    W = WN.secs(POL)
    p2 = WN.opener("p", "d1", POL, "g", ("g",), target="d2")
    p3 = WN.opener("p", "d1", POL, "g", ("g",), target="d3")
    p4 = WN.opener("p", "d1", POL, "g", ("g",), target="d4")
    lone4 = [g4, p4, WN.receipt("r", "d1", "p", 0), A("a", "d4", "assent"), WN.landing("L", "d1", "p", "r", "landed", W)]
    wins = [
        ("c1  window_target_assent_unread: the target's assent counted for nothing", "window_target_assent_unread",
         [g2, p2, A("a", "d2", "assent")], "landed", "open"),
        ("c3  window_target_raised_counts: the target's raised as any key's", "window_target_raised_counts",
         [g3, p3, A("a", "d3", "raised"), A("b", "d2", "raised")], "open", "refused"),
        ("c3  window_assent_no_row: the target's assent is no row of the lone path", "window_assent_no_row", lone4, "contested", "landed"),
    ]
    for name, plant, rows, norm, planted in wins:
        spec = built("assent")
        a = win(spec, rows)
        WN.MUT.add(plant)
        try:
            b = win(spec, rows)
        finally:
            WN.MUT.discard(plant)
        print("  %-86s rule %-8s planted %-8s %s" % (name, a, b, want("plant " + plant, (a, b), (norm, planted))))


def hand(cell):
    """The hand-coded self_roster_evict table (words approve and object) read as the cell says."""
    sp = dict(WN.WINDOWS[POL])
    if cell == "assent":
        sp.update(target_apart=True, target_assents=True)
    return sp


def win_hand(cell, rows, pid="p"):
    saved = WN.WINDOWS[POL]
    WN.WINDOWS[POL] = hand(cell)
    try:
        return WN.outcomes(CK.concluded(CK.kept(list(rows)), WN.rule), pid)["recount"]
    finally:
        WN.WINDOWS[POL] = saved


def kp_out(cell, rows):
    saved = WN.WINDOWS[POL]
    WN.WINDOWS[POL] = hand(cell)
    try:
        return KP.window_outcome(rows)
    finally:
        WN.WINDOWS[POL] = saved


def four():
    """The four cases of check_key_person where the target objects at two keys: unchanged under `no`, `open` under `assent`
    (the target's objection is out of the cancel count, and the lone path never lands: a row of the target refuses it)."""
    print("THE FOUR CASES (target objects, two keys)")
    names = [c for c in KP.WINDOW_CASES if "objecting" in c[0] or "thief objects" in c[0] or "each objecting" in c[0] or "and g1's proposal" in c[0]]
    for name, rows, exp in names:
        a, b = kp_out("no", rows), kp_out("assent", rows)
        print("  %-100s no %-8s %-3s | assent %-8s %s" % (name[:100], a, "ok" if a == exp else "BAD", b, want("four " + name[:60], b, "open")))
        want("four no " + name[:60], a, exp)
    want("four: count", len(names), 4)


def order():
    """Objection, its withdrawal, then the assent: lands at once, at two and three keys, in every arrival order."""
    print("OBJECTION, WITHDRAWAL, ASSENT")
    wd = lambda i, k, t, names=(): KP.R(i, "withdraw", k, tuple(names) + (t,), target=t)
    worlds = [
        ("two keys, quorum twin, the assent names the withdrawal", [S, A2, E2, ans("ob", "k2", "e2", "raised"), wd("wd", "k2", "ob"),
                                                                    nm(ans("a", "k2", "e2", "assent"), "wd")], "e2"),
        ("two keys, quorum twin, the assent does not name it", [S, A2, E2, ans("ob", "k2", "e2", "raised"), wd("wd", "k2", "ob"),
                                                                ans("a", "k2", "e2", "assent")], "e2"),
        ("three keys, quorum twin", Q3 + [E3, ans("ob", "k3", "e3", "raised"), wd("wd", "k3", "ob"), nm(ans("a", "k3", "e3", "assent"), "wd")], "e3"),
    ]
    for name, rows, rid in worlds:
        with under("assent"):
            a = every_order(rows, rid)
        with under("no"):
            b = every_order(rows, rid)
        with under("assent", ("answer_withdrawal_unread",)):
            c = every_order(rows, rid)
        print("  %-62s assent %-7s %s | no %-7s | answer_withdrawal_unread planted %-7s %s" % (
            name, a, want("order " + name, a, "landed"), b, c, want("plant order " + name, c, "open")))
    A = lambda i, sg, w, names=(): WN.answer(i, sg, "p", w, names)
    g2, g3 = roster_g(2), roster_g(3)
    for name, g, tg, who in (("two keys", g2, "d2", "d2"), ("three keys", g3, "d3", "d3")):
        pp = WN.opener("p", "d1", POL, "g", ("g",), target=tg)
        rows = [g, pp, A("ob", who, "raised"), KP.R("wd", "withdraw", who, ("ob",), target="ob"), A("a", who, "assent", ("wd",))]
        spec = built("assent")
        o = win(spec, rows)
        saved = set(WN.MUT)
        WN.MUT.add("window_objection_withdrawal_unread")
        try:
            pl = win(spec, rows)
        finally:
            WN.MUT.clear(); WN.MUT.update(saved)
        print("  %-62s window twin %-7s %s | planted window_objection_withdrawal_unread %-7s %s" % (
            name, o, want("window order " + name, o, "landed"), pl, want("window plant order " + name, pl, "open")))


def thief():
    """A thief's proposal that the target assents to lands, and nothing tells it apart from an honest pair's."""
    print("A THIEF'S PROPOSAL THAT THE TARGET ASSENTS TO")
    honest = [S, A2, evict("h", "S", "k2", ("k1",), ("a2",)), ans("w", "k2", "h", "assent")]
    thf = [S, A2, evict("h", "S", "k1", ("k2",), ("a2",)), ans("w", "k1", "h", "assent")]
    for name, rows in (("two keys, k1 evicts k2, k2 assents", honest), ("two keys, k2 evicts k1, k1 assents", thf)):
        with under("assent"):
            r = every_order(rows, "h")
        print("  %-48s %s %s" % (name, r, want("thief " + name, r, "landed")))
    r3 = Q3 + [nm(evict("t", "S", "k1", ("k3",), ("q3",)), "n2"), ans("w", "k1", "t", "assent")]
    with under("assent"):
        r = every_order(r3, "t")
    print("  three keys, k3 evicts k1, k1 assents: %s %s   (the same rows with the keys renamed read the same: the assent is the target's own signature)" % (r, want("thief 3", r, "landed")))


def withdrawn():
    """The proposer withdraws its open eviction, the target's assent follows."""
    print("THE PROPOSER WITHDRAWS, THE TARGET ASSENTS AFTER")
    wd = lambda names=(): KP.R("wp", "withdraw", "k1", tuple(names) + ("e2",), target="e2")
    rows = lambda named: [S, A2, E2, wd(), nm(ans("a", "k2", "e2", "assent"), "wp") if named else ans("a", "k2", "e2", "assent")]
    for named in (True, False):
        with under("assent"):
            a = every_order(rows(named), "e2")
        print("  quorum twin, the assent %s the withdrawal in its past: e2 reads %s %s" % ("has" if named else "lacks", a,
              want("quorum withdrawn %s" % named, a, "refused" if named else "landed")))
    A = lambda i, sg, w, names=(): WN.answer(i, sg, "p", w, names)
    g2 = roster_g(2)
    pp = WN.opener("p", "d1", POL, "g", ("g",), target="d2")
    for named in (True, False):
        rws = [g2, pp, A("wd", "d1", "withdraw"), A("a", "d2", "assent", ("wd",) if named else ())]
        o = win(built("assent"), rws)
        print("  window twin, the assent %s the withdrawal in its past: %s  %s" % ("has" if named else "lacks", o,
              want("withdrawn window %s" % named, o, "refused" if named else "landed")))
    both = [g2, pp, A("ob", "d2", "raised"), A("a", "d2", "assent")]
    o = win(built("assent"), both)
    WN.MUT.add("window_both_ways_unread")
    try:
        o2 = win(built("assent"), both)
    finally:
        WN.MUT.discard("window_both_ways_unread")
    print("  window twin, the target raised and assented, no withdrawal: %s %s | plant window_both_ways_unread %s %s" % (
        o, want("both ways", o, "open"), o2, want("plant both ways", o2, "landed")))
    # three keys, the proposer's withdrawal an answer row of its own: the approval after it approves nothing; before it or beside
    # it stands; both orders of arrival read the same; under both cells
    op = dict(ST.unseat("op", "k1", "g1", "self", "S", "group", ("d2",), head=("d2",), policy="self_roster_evict", counted="self",
                        cosigners=()), window="self_roster_evict", target="g1", slot=("win", "op"))
    an = lambda i, s_, w_, n: KP.R(i, "answer", s_, tuple(n), of="op", says=w_, obj="S", on=(("win", "op"),))
    import itertools
    worlds = (("withdrawal, then the approval", [an("w", "k1", "withdraw", ("op",)), an("a", "k2", "assent", ("op", "w"))], True),
              ("approval, then the withdrawal", [an("a", "k2", "assent", ("op",)), an("w", "k1", "withdraw", ("op", "a"))], False),
              ("concurrent", [an("a", "k2", "assent", ("op",)), an("w", "k1", "withdraw", ("op",))], False))
    for cell in ("no", "assent"):
        for name, x, kept_ in worlds:
            def read():
                return {tuple(sorted(ST.person_keys(KP.landed_state([KP.GS, KP.GD1, KP.GD2, op] + list(p)), "g1")))
                        for p in itertools.permutations(x)}
            with under(cell):
                got = read()
                ST.MUT.add("proposer_withdrawal_unread")
                try:
                    unread = read()
                finally:
                    ST.MUT.discard("proposer_withdrawal_unread")
            print("  three keys, cell %-6s %-30s g1 %s every order %s | plant proposer_withdrawal_unread: %s" % (
                cell, name, "stays" if kept_ else "removed", want("withdrawal3 %s %s" % (cell, name), got,
                {("g1", "k1", "k2")} if kept_ else {("k1", "k2")}), "g1 removed" if ("g1" not in next(iter(unread))) else "g1 stays"))
            if kept_:
                want("withdrawal3 plant %s" % cell, "g1" not in next(iter(unread)), True)
    print("ONE OPEN PROPOSAL PER PROPOSER")
    nxt = lambda: [evict("e2b", "S", "k2", ("k1",), ("a2",)), ans("a2b", "k2", "e2b", "assent")]
    with under("assent"):
        r = every_order(rows(True) + nxt(), "e2b")
    print("  quorum twin, after the withdrawal the same proposer's next eviction of k2, assented: %s" % r)
    p2 = WN.opener("p2", "d1", POL, "g", ("g",), target="d2")
    rws = [g2, pp, A("wd", "d1", "withdraw"), p2, WN.answer("a2", "d2", "p2", "assent")]
    S_ = CK.concluded(CK.kept(rws), WN.rule)
    saved = WN.WINDOWS[POL]
    WN.WINDOWS[POL] = built("assent")
    try:
        o1, o2 = WN.outcomes(S_, "p")["recount"], WN.outcomes(S_, "p2")["recount"]
    finally:
        WN.WINDOWS[POL] = saved
    print("  window twin, the withdrawn proposal p and the same proposer's next one p2, assented: p %s, p2 %s %s" % (o1, o2, want("next proposal", (o1, o2), ("refused", "landed"))))
    two = [S, A2, E2, evict("e2b", "S", "k2", ("k1",), ("a2",))]
    with under("assent"):
        print("  two open proposals by one proposer at once: standings %s, %s (no rule here limits them)" % (stand(two, "e2"), stand(two, "e2b")))


def fx_cases():
    """The cases the crate replays (fixture target_assent.json), each stating its cell: (name, cell, kind, rows, row, want).
    kind `standing`: the quorum path's standing of proposal `row`; `window`: the window twin's outcome of opener `row` under
    the table the policy row gives for the cell; `keys`: the live keys of g1 after the rows conclude (the lone path's landing,
    and a quorum eviction). The expected value is what the model reads under the cell, every arrival order the same."""
    out = []
    for name, rows, rid, kv, today, new in QUORUM + ADD:
        if kv is not None:
            continue
        for cell, w in (("no", today), ("assent", new)):
            with under(cell):
                got = every_order(rows, rid)
            assert got == w, (name, cell, got, w)
            out.append((name, cell, "standing", rows, rid, w))
    wd = lambda names=(): KP.R("wp", "withdraw", "k1", tuple(names) + ("e2",), target="e2")
    for named in (True, False):
        rows = [S, A2, E2, wd(), nm(ans("a", "k2", "e2", "assent"), "wp") if named else ans("a", "k2", "e2", "assent")]
        for cell in ("no", "assent"):
            with under(cell):
                got = every_order(rows, "e2")
            out.append(("two keys: the proposer withdraws, the assent %s the withdrawal in its past" % ("has" if named else "lacks"),
                        cell, "standing", rows, "e2", got))
    # the withdrawn objection: raised, withdrawn by its signer, then the assent
    rw = [S, A2, E2, ans("ob", "k2", "e2", "raised"), KP.R("ow", "withdraw", "k2", ("ob",), target="ob"), ans("a", "k2", "e2", "assent")]
    for cell in ("no", "assent"):
        with under(cell):
            got = every_order(rw, "e2")
        out.append(("two keys: the target raised, withdrew it, then assented", cell, "standing", rw, "e2", got))
    # the proposer's withdrawal as its own answer row, three keys
    op = dict(ST.unseat("op", "k1", "g1", "self", "S", "group", ("d2",), head=("d2",), policy="self_roster_evict", counted="self",
                        cosigners=()), window="self_roster_evict", target="g1", slot=("win", "op"))
    an = lambda i, s_, w_, n: KP.R(i, "answer", s_, tuple(n), of="op", says=w_, obj="S", on=(("win", "op"),))
    for name, x in (("withdrawal, then the approval", [an("w", "k1", "withdraw", ("op",)), an("a", "k2", "assent", ("op", "w"))]),
                    ("approval, then the withdrawal", [an("a", "k2", "assent", ("op",)), an("w", "k1", "withdraw", ("op", "a"))]),
                    ("concurrent", [an("a", "k2", "assent", ("op",)), an("w", "k1", "withdraw", ("op",))])):
        rows = [KP.GS, KP.GD1, KP.GD2, op] + x
        for cell in ("no", "assent"):
            with under(cell):
                got = sorted(ST.person_keys(KP.landed_state(rows), "g1"))
            out.append(("three keys, the proposer's own withdrawal, %s" % name, cell, "keys", rows, "g1", got))
    # a yes on a device list is never withdrawn (CC, 2026-12-16): the removal stands under both cells
    ydrop = [KP.R("w", "withdraw", "k2", ("y",), target="y")]
    yrows = Q3 + [nm(evict("e", "S", "k3", ("k1",), ("q3",)), "n2"), ans("y", "k2", "e", "assent")] + ydrop
    for cell in ("no", "assent"):
        with under(cell):
            got = every_order(yrows, "e")
        out.append(("three keys: k2 says yes, then withdraws the yes", cell, "standing", yrows, "e", got))
    # the window twin
    W = WN.secs(POL)
    A = lambda i, s_, w_, n=(): WN.answer(i, s_, "p", w_, n)
    opn = lambda tgt: WN.opener("p", "d1", POL, "g", ("g",), target=tgt)
    g2, g3, g4, g5 = roster_g(2), roster_g(3), roster_g(4), roster_g(5)
    lone = lambda g, tgt, extra: [g, opn(tgt), WN.receipt("r", "d1", "p", 0)] + extra + [WN.landing("L", "d1", "p", "r", "landed", W)]
    worlds = [
        ("two keys: the target assents", [g2, opn("d2"), A("a", "d2", "assent")]),
        ("two keys: the target raised", [g2, opn("d2"), A("a", "d2", "raised")]),
        ("two keys: the target raised, withdrew it, then assented",
         [g2, opn("d2"), A("ob", "d2", "raised"), KP.R("ow", "withdraw", "d2", ("ob",), target="ob"), A("a", "d2", "assent")]),
        ("two keys: the target raised and assented", [g2, opn("d2"), A("ob", "d2", "raised"), A("a", "d2", "assent")]),
        ("two keys: the proposer withdraws, the assent has the withdrawal in its past", [g2, opn("d2"), A("wd", "d1", "withdraw"), A("a", "d2", "assent", ("wd",))]),
        ("two keys: the proposer withdraws, the assent lacks it", [g2, opn("d2"), A("wd", "d1", "withdraw"), A("a", "d2", "assent")]),
        ("three keys: the target assents", [g3, opn("d3"), A("a", "d3", "assent")]),
        ("three keys: another assents", [g3, opn("d3"), A("a", "d2", "assent")]),
        ("three keys: the target and one key raise", [g3, opn("d3"), A("a", "d3", "raised"), A("b", "d2", "raised")]),
        ("three keys: the thief, the target's raised is out of the count",
         [g3, WN.opener("p", "d3", POL, "g", ("g",), target="d1"), A("a", "d1", "raised"), A("b", "d2", "raised")]),
        ("four keys: the target assents, two of four", [g4, opn("d4"), A("a", "d4", "assent")]),
        ("lone path, four keys: the target's assent is a row it signed inside the window", lone(g4, "d4", [A("a", "d4", "assent")])),
        ("lone path, four keys: the target silent", lone(g4, "d4", [])),
        ("lone path, five keys: the target's assent has the proposal in its past, a sign of life on the one-day path, and the count (2 of 5) is not met",
         lone(g5, "d5", [A("a", "d5", "assent", ("p",))])),
        ("lone path, five keys: the target silent", lone(g5, "d5", [])),
    ]
    wdr = lambda names: lone(g4, "d4", [A("ob", "d4", "raised"), KP.R("wd", "withdraw", "d4", ("ob",), target="ob")])
    inpast = [dict(x, names=tuple(x["names"]) + ("ob", "wd")) if x["id"] == "L" else x for x in wdr(())]
    worlds += [("lone path, four keys: the target raised and withdrew it, the withdrawal beside the landing", wdr(())),
               ("lone path, four keys: the target raised and withdrew it, both in the landing's past", inpast)]
    for name, rows in worlds:
        for cell in ("no", "assent"):
            out.append((name, cell, "window", rows, "p", win(built(cell), rows)))
    return out


def main():
    cells()
    four()
    order()
    thief()
    withdrawn()
    quorum()
    exhaustive()
    window()
    plants()
    for p in FIN["bad"]:
        print(p)
    print("check_target_assent: %s" % ("every case as pinned" if not FIN["bad"] else "%d differences" % len(FIN["bad"])))
    return 1 if FIN["bad"] else 0


if __name__ == "__main__":
    sys.exit(main())
