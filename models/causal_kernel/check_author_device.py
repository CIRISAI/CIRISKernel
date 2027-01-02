#!/usr/bin/env python3
"""
check_author_device.py: the author of an act, judged in a window of its own, is set apart as a person with all its devices.
A landing signed by the author's SECOND device, whose link to the author is held but named by no row of the window, is not in
force at a reader that holds the link.

WHERE it is asked. Concluded is not in force. A link takes no conclusion back (seat.concluded_linked: a row that concluded
without it stays concluded), so the landing stays concluded, and the answer "not in force" is window.outcome(S, pid, "recount",
landings=True) (Rust `window::outcome`): the first value is `contested`, not the outcome the landing states, where the landing is
by the author's own second device (the second value then lists only the landings that state that `contested`). A landing is in
force for an act only where the first value is the outcome it states and it is in the second.
Persist asks it before anything that cannot be undone. The link arriving later (b) is the same rows held later: the answer
changes from `stands` to `contested`, and nothing already stored is taken back by the kernel.

    python3 -I check_author_device.py       exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import window as WN  # noqa: E402
import check_key_person as K  # noqa: E402

ST = K.ST
CK = ST.CK
W = WN.secs("moderation_overturn")
SP = K.SP
# the author p1 and its second device p1c, both founders of the room's duty seats (p1c is a seat of its own there)
g = ST.offer("g", "p1", ("p1", "p2", "p3", "p1c"), "duty", "@", "self", ("S2", "S3"), cosigners=("p2", "p3", "p1c"))
p = WN.opener("p", "p1", "moderation_overturn", "g", ("g",))
o2 = WN.answer("o2", "p2", "p", "object")
r2 = WN.receipt("r", "p1c", "p", 0)
L2 = WN.landing("L", "p1c", "p", "r", "stands", W, ("o2",))
LINK = [K.P1B, K.P1C]                                   # the rows that make p1c a device of p1: named by no row of the window
BASE = [SP[1], SP[2], SP[3], g, p, o2, r2, L2]


def read(rows, order, linked):
    q = list(rows)
    if order == 1:
        q = q[::-1]
    elif order > 1:
        q = random.Random(order).sample(q, len(q))
    kept = CK.kept(q)
    S = ST.concluded_linked(kept, K.RULE_W) if linked else CK.concluded(kept, K.RULE_W)
    o = WN.outcome(S, "p", "recount", landings=True)
    return bool(S.C.get("L")), str(o[0]), tuple(o[1]) if isinstance(o, tuple) else ()


def problems(mut=()):
    out = []
    ST.MUT.clear(); WN.MUT.clear(); WN.MUT.update(mut)
    try:
        for order in range(6):
            # no link held: the second device is a member key of its own, the landing is concluded and the act stands
            got = read(BASE, order, True)
            if got != (True, "stands", ("L",)):
                out.append("no link held, order %d: %s, want (True, 'stands', ('L',))" % (order, got))
            # (a) the link held, named by no row of the window: the author's second device is no concluder
            got = read(BASE + LINK, order, True)
            if got[:2] != (True, "contested"):
                out.append("(a) link held, order %d: %s, want concluded but in no force: (True, 'contested', ..)" % (order, got))
            # (b) the same rows read by a reader that has not yet got the link, then by one that has: only the second differs
            before, after = read(BASE, order, True), read(BASE + LINK, order, True)
            if before == after:
                out.append("(b) the link arriving changed nothing, order %d" % order)
        # plain `concluded` sees no link: the landing is concluded there (the reader must use concluded_linked)
        got = read(BASE + LINK, 0, False)
        if got[0] is not True:
            out.append("plain concluded, link held: %s; the past alone sees no link" % (got,))
    finally:
        ST.MUT.clear(); WN.MUT.clear()
    return out


PLANTS = ("window_author_landing_in_force",)


def main():
    bad = problems()
    caught = 0
    for m in PLANTS:
        if problems((m,)):
            caught += 1
        else:
            bad.append("planted break %s is not caught" % m)
    for b in bad:
        print(b)
    print("RESULT: %s: 6 orders, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
