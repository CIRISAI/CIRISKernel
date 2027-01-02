#!/usr/bin/env python3
"""The link from a device to its person, read from whatever the reader holds (R3, R3b of PERSONS_AND_DEVICES.md), inside the
conclusion rule: `seat.concluded_linked`.

1. named cases: a person seated twice, a seat left, an old head beside a change that concludes by a link alone;
2. a search over random rooms, the links arriving in stages: a link that arrives ADDS conclusions and takes none back;
3. planted breaks, each caught by a case or by the search.

    python3 -I models/causal_kernel/check_links.py [worlds]"""
import itertools
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_key_person as K                                                                          # noqa: E402

ST, CK, RULE = K.ST, K.CK, K.RULE
SP = [r for r in K.BASE if r["id"] not in ("gc", "a1b")]
G4 = dict(K.BASE[-1], names=("S1", "S2", "S3", "S4"))                                  # p1, p2, p3, p4
G22 = dict(G4, to=("p1", "p1b", "p2", "p3"), cosigners=("p1b", "p2", "p3"))            # p1 seated twice, with p2 and p3
G21 = dict(G4, to=("p1", "p1b", "p2"), cosigners=("p1b", "p2"))                        # p1 seated twice, with p2
GMOD = dict(G4, duty_holders=(("moderate", ("p2",)),))                                 # the same room, and p2 moderates it


def _add(i, person, k, by, h):
    return K.add(i, "S%d" % person, k, by, (h,))


LINKS = {"L1b": _add("L1b", 1, "p1b", ("p1",), "S1"), "L2b": _add("L2b", 2, "p2b", ("p2",), "S2"),
         "L1c": _add("L1c", 1, "p1c", ("p1", "p1b"), "L1b")}
STAGES = ((), ("L1b",), ("L2b",), ("L1b", "L2b"), ("L1b", "L1c"), ("L1b", "L1c", "L2b"))
KEYS = ("p1", "p1b", "p1c", "p2", "p2b", "p3", "p4")


def invite(i, signers, who, names=(), head="gc"):
    return ST.offer(i, signers[0], who, "member", "gc", "group", ("gc",) + tuple(names), head=(head,), policy="community_invite",
                    cosigners=tuple(dict.fromkeys(tuple(signers[1:]) + (who,))))


def evict(i, signers, who, names=(), head="gc"):
    return ST.unseat(i, signers[0], who, "member", "gc", "group", ("gc",) + tuple(names), head=(head,), cosigners=tuple(signers[1:]))


LEFT = ST.resignation("w", "p1b", "gc", "gc")
AGENT_IN = dict(invite("ag", ("p1", "p2", "p3"), "A"), scope="agent")                                       # the room seats an agent, and p2 alone removes it:
LONE = ST.unseat("lo", "p2", "A", "agent", "gc", "group", ("ag",), head=("ag",), policy="community_remove", window="moderation_overturn")
BESIDE = [AGENT_IN, LONE] + [invite("b%d" % n, s, "z%d" % n, ("lo",), "lo") for n, s in enumerate((("p2",), ("p1", "p2", "p3"), ("p1", "p2", "p3")))]
X0 = evict("x0", ("p1b", "p2"), "p3")                        # p1b counts here only as p1's: else one of three
# (name, room, link rows held, rows, row -> concluded)
NAMED = [
    ("seated twice: the two keys of one person, no link held", G21, (), [invite("a", ("p1", "p1b"), "z")], {"a": True}),
    ("seated twice: the link held, not in the row's past: both seats keep their voice", G21, ("L1b",),
     [invite("a", ("p1", "p1b"), "z")], {"a": True}),
    ("seated twice: the link in the row's past: one person, one voice", G21, ("L1b",),
     [invite("a", ("p1", "p1b"), "z", ("L1b",))], {"a": False}),
    ("seated twice: the person and another, the link in the row's past", G21, ("L1b",),
     [invite("a", ("p1", "p2"), "z", ("L1b",))], {"a": True}),
    ("one of the two seats left, its key signs, no link held: no voice", G21, (),
     [LEFT, invite("a", ("p1b", "p2"), "z", ("w",))], {"w": True, "a": False}),
    ("one of the two seats left, its key signs, the link held: it speaks for the seat that is left", G21, ("L1b",),
     [LEFT, invite("a", ("p1b", "p2"), "z", ("w",))], {"w": True, "a": True}),
    ("a removal a second device signs: no link held", G4, (), [X0], {"x0": False}),
    ("a removal a second device signs: the link held, not named", G4, ("L1b",), [X0], {"x0": True}),
    ("beside it, an invitation at the head before it that has not seen it", G4, ("L1b",),
     [X0, invite("a", ("p1", "p2", "p4"), "z")], {"x0": True, "a": True}),
    ("an invitation that has seen it, the link in neither row's past: both stand", G4, ("L1b",),
     [X0, invite("a", ("p1", "p2", "p4"), "z", ("x0",))], {"x0": True, "a": True}),
    ("the same invitation where it concludes by a link of its own: it still stands beside what it merely saw", G4, ("L1b", "L2b"),
     [X0, invite("a", ("p1", "p2b", "p4"), "z", ("x0",))], {"x0": True, "a": True}),
    ("the link in the removal's own past: the invitation that has seen it names an old head", G4, ("L1b",),
     [dict(X0, names=("gc", "L1b")), invite("a", ("p1", "p2", "p4"), "z", ("x0",))], {"x0": True, "a": False}),
    ("the invitation built on the removal, by its head: no link held", G4, (),
     [X0, invite("a", ("p1", "p2", "p4"), "z", ("x0",), "x0")], {"x0": False, "a": False}),
    ("the invitation built on the removal, by its head: the link held", G4, ("L1b",),
     [X0, invite("a", ("p1", "p2", "p4"), "z", ("x0",), "x0")], {"x0": True, "a": True}),
    ("a lone removal in force and three invitations beside each other after it, one of them not carried: the reading ends", GMOD, ("L1b",),
     BESIDE, {"ag": True, "lo": True, "b0": False, "b1": True, "b2": True}),
]


def rows_of(room, links, rows):
    return SP + [room] + [LINKS[x] for x in links] + list(rows)


def concluded(rows):
    return ST.concluded_linked(CK.kept(rows), RULE)


def world(seed):
    """(the room, its later rows): two to four rows (a resignation, an invitation, a removal), at heads that run ahead or not."""
    rng = random.Random(seed)
    rows, head, seen = [], "gc", ["gc"]
    for n in range(rng.randint(2, 4)):
        i = "x%d" % n
        past = tuple(dict.fromkeys([head] + rng.sample(seen, rng.randint(0, len(seen)))))
        t, sg = rng.random(), rng.sample(KEYS, rng.randint(2, 4))
        if t < .35:
            rows.append(ST.resignation(i, rng.choice(KEYS), "gc", head, tuple(x for x in past if x != head)))
        elif t < .75:
            rows.append(invite(i, sg, "p1c" if rng.random() < .3 else "q%d" % n, past, head))
        else:
            rows.append(evict(i, sg, rng.choice(("p1", "p2", "p3", "p4")), past, head))
        seen.append(i)
        if rng.random() < .6:
            head = i
    return (G22 if seed % 2 else G4), [dict(r, names=tuple(dict.fromkeys(r["names"]))) for r in rows]


def staged(room, rows):
    """The rows of a world that conclude, per stage of the links held."""
    out = {}
    for s in STAGES:
        c = concluded(rows_of(room, s, rows))
        out[s] = frozenset(r["id"] for r in rows if c.C.get(r["id"]))
    return out


def search(seeds):
    gained, lost = 0, []
    for n in seeds:
        st = staged(*world(n))
        for a, b in itertools.permutations(STAGES, 2):
            if set(a) < set(b):
                gained += len(st[b] - st[a])
                lost += [(n, a, b, x) for x in sorted(st[a] - st[b])]
    return gained, lost


def wrong():
    out = []
    for name, room, links, rows, want in NAMED:
        for order in range(3):
            rs = rows_of(room, links, rows)
            rs = rs if order == 0 else rs[::-1] if order == 1 else rs[len(rs) // 2:] + rs[:len(rs) // 2]
            try: c = concluded(rs)
            except RecursionError:
                out.append("%s: the reading never ends" % name)
                break
            got = {i: bool(c.C.get(i)) for i in want}
            if got != want:
                out.append("%s: %s, expected %s" % (name, got, want))
                break
    return out


# the planted breaks, each with the worlds it is searched over beside the named cases. `links_take` (what concluded without
# the links is asked again) is caught where a rule bars one person twice: check_acts_by_person.py
PLANTS = (("links_unread", ()), ("links_read_within", ()), ("links_seen_read", range(300)), ("links_merge_seats", range(300)),
          ("links_head_past_read", (1943, 2692)))


def main():
    worlds = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    bad = wrong()
    gained, lost = search(range(worlds))
    bad += ["a link took a conclusion back: %s" % (x,) for x in lost[:5]]
    caught = 0
    for plant, seeds in PLANTS:
        ST.MUT.add(plant)
        try:
            hit = wrong()
            n = len(hit) or len(search(seeds)[1])
        finally:
            ST.MUT.discard(plant)
        caught += bool(n)
        print("  plant %-22s %s" % (plant, "caught (%d)" % n if n else "NOT CAUGHT"))
        if not n:
            bad.append("plant %s not caught" % plant)
    for b in bad:
        print(b)
    print("RESULT: %s: %d cases in 3 orders, %d random rooms (%d conclusions a link added, %d taken back), %d of %d planted "
          "breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(NAMED), worlds, gained, len(lost), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
