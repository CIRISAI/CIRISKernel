#!/usr/bin/env python3
"""
check_cosigner_end.py: what a withdrawal ends, by who signed the row it withdraws (CC 2.4.1.1, 3.1.3.2, 4.5.4).

    F1  a founding record seats the members it lists that signed it; a signer it does not list has no seat in it
    F2  a listed member's withdrawal ends that member's own seat, and a duty alone where it names one
    F3  a withdrawal by a signer it does not list does nothing, also where that key is presented as the record's signer
    F1b one founder and no `duty_holders` map: that founder holds every duty, whoever else signed the record
    C1  a counted row's seat is the count's: a signer's withdrawal of the row ends no seat, whether or not that signer
        is a member; the holder still leaves, and the count still removes the holder, also after seeing it

Every case is read in every arrival order of its last rows. Plants: founding_unlisted_withdraws (F1, F3), lone_founder_alone_signs (F1b),
cosigner_ends_counted (C1). The crate replays the rows (tools/kernel_fixtures.py, `seat.json`).

    python3 -I check_cosigner_end.py      exit 1 on any difference
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_key_person as KP  # noqa: E402

ST, CK = KP.ST, KP.CK
ALL = ("p1", "p2", "p3")
MOD = ("p1", "p2")
BASE = [KP.SP[1], KP.SP[2], KP.SP[3], KP.P1B]


def room(*cosigners, signer="p1"):
    return ST.found("g", signer, ALL, {"moderate": MOD}, cosigners=cosigners, names=("a1b", "S2", "S3"))


def leave(key, target="g", names=(), id="w", **kw):
    return ST.withdraw(id, key, target, names or (target,), **kw)


def invite(*extra):
    return ST.offer("az", "p1", "q", "member", "g", "group", ("g",), head=("g",), policy="community_invite",
                    cosigners=("p2", "p3") + extra)


ACC = ST.accept("ac", "q", "az", ("az",))
ENDS = ("az", "g", "ac")
GO = lambda names: ST.withdraw("r", "q", "ac", names)
OUT = lambda names: ST.unseat("u", "p1", "q", "member", "g", "group", names, head=("az",), policy="community_remove",
                              cosigners=("p2", "p3"))
R3 = room("p2", "p3")
ONE = lambda *cosigners, signer="p1": ST.found("g", signer, ("p1",), None, cosigners=cosigners, names=("S1",))
# (name, the rows held first, the rows in every order, members, moderators, what of the last rows stands)
CASES = [
    ("F2 a listed member leaves", [R3], [leave("p2")], ("p1", "p3"), ("p1",), ("w",)),
    ("F2 and lays down one duty", [R3], [leave("p2", scope="moderate")], ALL, ("p1",), ("w",)),
    ("F2 the record's signer leaves", [R3], [leave("p1")], ("p2", "p3"), ("p2",), ("w",)),
    ("F2 each leaves in turn", [R3], [leave("p1", id="w1"), leave("p2", id="w2"), leave("p3", id="w3")], (), (),
     ("w1", "w2", "w3")),
    ("F3 a signer it does not list", [room("p2", "p3", "z")], [leave("z")], ALL, MOD, ()),
    ("F3 and a listed member leaves too", [room("p2", "p3", "z")], [leave("z"), leave("p2", id="w2")], ("p1", "p3"),
     ("p1",), ("w2",)),
    ("F3 that key presented as the record's signer", [room(*ALL, signer="z")], [leave("z")], ALL, MOD, ()),
    ("F2 a listed member leaves that room", [room(*ALL, signer="z")], [leave("p2")], ("p1", "p3"), ("p1",), ("w",)),
]
CASES += [
    ("F1b a lone founder", [], [ONE()], ("p1",), ("p1",), ()),
    ("F1b and a signer it does not list", [], [ONE("z")], ("p1",), ("p1",), ()),
    ("F1b that key presented as the record's signer", [], [ONE("p1", signer="z")], ("p1",), ("p1",), ()),
    ("F1b and it withdraws", [ONE("z")], [leave("z")], ("p1",), ("p1",), ()),
    ("F1b a record its one listed key did not sign", [], [ONE(signer="z")], (), (), ()),
]
for _who, _inv in (("a signer who is no member", invite("z")), ("a member of the count", invite())):
    _k = "z" if "no member" in _who else "p2"
    _w = leave(_k, "az", ENDS)
    CASES += [
        ("C1 %s withdraws the row" % _who, [R3], [_inv, ACC, _w], ALL + ("q",), MOD, ("w",)),
        ("C1 %s, and the holder leaves after it" % _who, [R3], [_inv, ACC, _w, GO(("w", "ac", "az", "g"))], ALL, MOD,
         ("w", "r")),
        ("C1 %s, and the holder leaves beside it" % _who, [R3], [_inv, ACC, _w, GO(("ac", "az", "g"))], ALL, MOD,
         ("w", "r")),
        ("C1 %s, and the count removes the holder after it" % _who, [R3], [_inv, ACC, _w, OUT(("w",) + ENDS)], ALL, MOD,
         ("w", "u")),
    ]


def failures():
    bad = []
    for name, first, last, members, mods, stand in CASES:
        for p in itertools.permutations(last):
            S = CK.concluded(CK.kept(list(KP.ELW.opened(BASE + first + list(p)))), KP.RULE)
            Q = ST.Seats(S)
            got = (tuple(sorted(Q.holders("member", "g"))), tuple(sorted(Q.holders("moderate", "g"))),
                   tuple(r["id"] for r in last if r["id"] not in ("g", "az", "ac") and ST.stands(S, r["id"])))
            if got != (tuple(sorted(members)), tuple(sorted(mods)), tuple(stand)):
                bad.append("%s: %s, expected %s" % (name, got, (members, mods, stand)))
                break
    return bad


def main():
    bad = failures()
    for b in bad:
        print("FAIL", b)
    print("%d cases, each in every order of its rows" % len(CASES))
    for plant in ("founding_unlisted_withdraws", "lone_founder_alone_signs", "cosigner_ends_counted"):
        ST.MUT.add(plant)
        got = failures()
        ST.MUT.discard(plant)
        print("plant %-28s %s" % (plant, "caught: %d cases" % len(got) if got else "NOT CAUGHT"))
        if not got:
            bad.append(plant)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
