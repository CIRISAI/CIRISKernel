#!/usr/bin/env python3
"""
check_moderation_voices.py: who takes a withhold back, and whose voice an objection is (CIRISKernel#248, #249; MODERATION_VOICES.md).

Piece 1 (#248). A withhold is its PERSON's act, read AT THE ACT (seat.act_author: "Nothing that happens to the key afterwards makes the act somebody else's"). A
withdrawal of it is a statement of authority (CC 2.6.1.7: "A statement signed as the identity keeps its authority where every other held, concluded eviction of its
key reaches it, or is followed by a place on the roster that the statement has in its past. Any other is no receipt, consent, withdrawal, delegation or grant of the
identity"): it counts where its signer, read at the withdrawal's own row (seat.author_person_at), is the person who made the withhold. A key the room seats as a
machine stays itself. Each case asks the item (`item_state`): a withhold that is taken back shows the item; one that stands holds it.

    python3 -I check_moderation_voices.py      exit 1 on any difference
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
import check_moderation as CM  # noqa: E402

CASES = []


def case(name, rows, want, rule="P1", **kw):
    CASES.append((name, rows, want, rule, kw))


def add(i, roster, k, signers, heads):
    return ST.offer(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add", counted="self", cosigners=tuple(signers[1:]) + (k,))


def evict(i, roster, k, signers, heads):
    return ST.unseat(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_evict", counted="self", cosigners=tuple(signers[1:]))


HELD = "held"
SHOWN = "shown"
S1 = ST.offer("S1", "p1", ("p1",), "self", "@", "self")                           # A's own list: A's first key p1
AT = add("at", "S1", "t", ("p1",), ("S1",))                                    # the tablet t is added
AU = add("au", "S1", "u", ("p1", "t"), ("at",))                                # a device u added after the withhold can be too
ET = dict(evict("et", "S1", "t", ("p1", "u"), ("au",)), names=("au", "f1"))                  # after the withhold                              # the tablet is taken off A's list


def fl(i="f1", signer="t", names=("at",)):
    return CM.flag(i, signer, names=names)


def wd(i, signer, names=()):
    r = M.flag_withdraw(i, signer, "f1")
    return dict(r, names=tuple(r["names"]) + tuple(names))


BASE = CM.IW + [S1, AT, AU]
# Persist's scene: the tablet withholds, the tablet is taken off the list, the first key takes the withhold back, beside nothing of the tablet's
case("P1 the scene of #248: the tablet withholds, is taken off A's list, A's first key takes it back: the item is shown",
     BASE + [fl(), ET, wd("w1", "p1", ("et",))], SHOWN)
case("the same with the tablet still listed: shown, as before", BASE + [fl(), wd("w1", "p1")], SHOWN)
case("the removed tablet itself withdraws with its removal in the withdrawal's past: no withdrawal, the item stays held",
     BASE + [fl(), ET, wd("w1", "t", ("et",))], HELD)
case("the tablet withdraws beside its removal, the removal not reaching the withdrawal: none (CC 2.6.1.7: the eviction must reach it), the item stays held",
     BASE + [fl(), ET, wd("w1", "t")], HELD)
case("the same, the removal naming the withdrawal in `trusted_through`: it reaches it, the withdrawal counts, shown",
     BASE + [fl(), dict(ET, tt=("w1",)), wd("w1", "t")], SHOWN)
case("a device added after the withhold takes it back: the person is the same, it counts",
     BASE + [fl(), AU, wd("w1", "u", ("au",))], SHOWN)
case("a device of another person takes it back: none, the item stays held", BASE + [fl(), CM.ST.offer("S2", "p2", ("p2",), "self", "@", "self"), wd("w1", "p2")], HELD)
case("the first key's own withhold taken back by the tablet (a live device): the person's own, it counts", BASE + [fl("f1", "p1", ()), wd("w1", "t", ("at",))], SHOWN)


# a deputy's withhold (kept as the page says: its signer takes it back, the holder whose seat it stands on does not)
DE = ST.offer("de", "p1", "p3", "moderate", "g", "seat", ("g",), under="g")
DA = ST.accept("da", "p3", "de")
DF = dict(CM.flag("f1", "p3", names=("de", "da")), under_edge="de")
case("a deputy's withhold: the deputy takes it back: shown", CM.IW + [DE, DA, DF, wd("w1", "p3")], SHOWN)
case("a deputy's withhold: the holder's own withdrawal of it counts for nothing (D9): held", CM.IW + [DE, DA, DF, wd("w1", "p1")], HELD)


# the lay-down of a seat (and a resignation) is compared by the person AT the row, as the withdrawal is: the tablet lays A's `moderate` down, then is taken off A's list
LD = ST.withdraw("ld", "t", "g", ("at", "f1"), scope="moderate")
ETL = dict(evict("et", "S1", "t", ("p1", "u"), ("au",)), names=("au", "ld"))
ENDS = [
    ("the tablet lays A's seat down, then is taken off A's list, the removal after the lay-down: the lay-down ends A's seat", BASE + [fl("f1", "p1", ()), LD, ETL], ["ld"]),
    ("the tablet lays it down with its removal in the lay-down's past: no lay-down", BASE + [fl("f1", "p1", ()), dict(LD, names=("at", "f1", "et")), dict(ET, names=("au", "f1"))], []),
    ("another person's key lays A's seat down: none", BASE + [fl("f1", "p1", ()), ST.offer("S2", "p2", ("p2",), "self", "@", "self"), dict(LD, signer="p2", names=("f1",))], []),
]


def item(rows, rev=False):
    S = CM.item_conclude(rows[::-1] if rev else rows)
    return M.item_result(S, "c1", "g", [], 0, 0)[1]


def problems():
    bad = []
    for name, rows, want, rule, kw in CASES:
        for rev in (False, True):
            got = item(rows, rev)
            if got != want: bad.append("%s (reversed %s): got %s, want %s" % (name, rev, got, want))
    for name, rows, want in ENDS:
        S = CM.item_conclude(rows)
        got = [e for e in M.seat_ends(S, "p1", "g") if e == "ld"]
        if got != want: bad.append("%s: seat ends %s, want %s" % (name, got, want))
    return bad


def fixture(with_refs):
    """Every case with the model's answer, for the crate (tests/moderation_voices.rs)."""
    out = []
    for name, rows, want, rule, kw in CASES:
        S = CM.item_conclude(rows)
        refs = {}
        out.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "c": [bool(S.C.get(r["id"])) for r in S.rows], "item": item(rows)})
    ends = []
    for name, rows, want in ENDS:
        S = CM.item_conclude(rows)
        refs = {}
        ends.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "c": [bool(S.C.get(r["id"])) for r in S.rows], "ld": [e for e in M.seat_ends(S, "p1", "g") if e == "ld"]})
    return {"about": "check_moderation_voices.py: who takes a withhold back (CIRISKernel#248)", "cases": out, "ends": ends}


def main():
    bad = problems()
    for b in bad: print(b)
    print("RESULT: %s: %d cases" % ("ok" if not bad else "%d problems" % len(bad), len(CASES)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
