#!/usr/bin/env python3
"""
check_duty_seat_device.py: a duty seat that names a further key of a person's list is that person's seat (CC 4.5.4, "A seat that names a further key of a
person's list"; KEY_IN_ROOM.md, "A duty seat that names a further key").

The rule, in two steps: the seat is a person's where the row that gives it has the addition that gave the key a person's place on a list and no eviction that ends
the place; it is the person whose list gave the key that place, unless the row's own past has the eviction. No later eviction changes that, and no record the key
signs later as itself does. So the person's lone takedown, withhold, slashing and removal from such a seat concludes and is in force, signed by the first key or
by any live device of the list; the evicted key gives no voice for the seat and is owed nothing by it, and another key of the list acts there. Where the seat row's
own past has the eviction, or a first record of the key's own, the name is the key's own, and the person has nothing by it.

The world: person P has the list (p3, p3b, p3c), the room g has the moderators p1 (alone: the founding record), p2, p3, p4, a post of p4 and an agent's key AGX. p1 confers
`takedown`, `slash` and `moderate` on the name NAME (p3 or p3b), each accepted by it. Each act is read for "concludes" and for "in force" (`seat.act_in_force`: the
same answer a host asks), by the signer's key, in every arrival order of its rows.

    python3 -I check_duty_seat_device.py      exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_acts_by_person as A  # noqa: E402
ST, CK = A.ST, A.CK
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test whose a duty seat is; the lock has its own checks (check_election.py)
T, F = True, False

S3 = ST.offer("S3", "p3", ("p3",), "self", "@", "self")
A3B = A.add("a3b", "S3", "p3b", ("p3",), ("S3",))
A3C = A.add("a3c", "S3", "p3c", ("p3", "p3b"), ("a3b",))
E3B = A.evict("e3b", "S3", "p3b", ("p3", "p3c"), ("a3c",))                # P's other keys take p3b off the list
OWNB = ST.offer("Sp3b", "p3b", ("p3b",), "self", "@", "self")              # p3b's own first record: a name of its own
POST = CK.row("c4", "post", "p4", ("g",), room="g")
AGX = ST.offer("agx", "p1", "AGX", "agent", "g", "group", ("cM", "a3b"), head=("cM",), policy="community_invite", cosigners=("p2", "p3", "AGX"))
KINDS = ("td", "qw", "sl", "rm")


def world(name, seat_past=(), act_past=(), own=False):
    """The rows: the list, the room, the three conferrals on `name` (each with `seat_past` in its own past), and the rows every act names."""
    extra = ([OWNB] if own else []) + ([E3B] if ("e3b" in seat_past or "e3b" in act_past) else [])
    lst = () if own else ("a3b", "a3c")                 # (a name of its own: the list that adds the key comes beside the seat, or after it)
    found = ST.found("g", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1",), "takedown": ("p1",), "slash": ("p1",)}, cosigners=("p2", "p3", "p4"),
                     names=lst + tuple(seat_past))
    # a name of its own is seated in the room as a member first (a duty stands only on a member): the room admits p3b by three of four persons and its own yes
    mem = [ST.offer("nb", "p1", "p3b", "member", "g", "group", ("g",) + lst + tuple(seat_past), head=("g",), policy="community_invite", cosigners=("p2", "p3", "p3b"), authors={"p3b": "p3b"})] \
        if name == "p3b" and seat_past else []
    at = ("nb",) if mem else ("g",)
    seats = [ST.offer(c, "p1", name, d, "g", "group", at + lst + tuple(seat_past), head=at, policy="duty_confer", counted="duty", cosigners=(name,),
                      **({"authors": {name: name}} if mem else {}))
             for d, c in (("takedown", "cT"), ("slash", "cS"), ("moderate", "cM"))]
    return [S3, A3B, A3C] + extra + [found, POST, AGX] + mem + seats


def scene_rows():
    """The scene behind CIRISKernel#241, as the host read it: the founding is written and signed by the device p3b, the room's members are p3b, p2 and p4 (p3, the person's
    first key, is named nowhere in the room), the duties are named on p3b in the founding's map, the device's own record is issued under the person's name and begins no list of its own (so it is not a row here), and the list row
    that adds p3b (a3b) is named by each act."""
    found = ST.found("g", "p3b", ("p3b", "p2", "p4"), {"moderate": ("p3b",), "takedown": ("p3b",), "slash": ("p3b",)}, cosigners=("p2", "p4"))
    agx = ST.offer("agx", "p3b", "AGX", "agent", "g", "group", ("g",), head=("g",), policy="community_invite", cosigners=("p2", "p4", "AGX"))
    return [S3, A3B, found, POST, agx]


def scene_act(kind, who):
    nm = ("a3b",)
    if kind == "td": return A.act("td", A.TDK, who, ("g",), nm + ("c4",), of="c4")
    if kind == "qw": return A.act("qw", "quarantine:withhold", who, ("g",), nm, target="p4")
    if kind == "sl": return A.act("sl", "slashing:proven_rogue", who, ("g",), nm, target="p4")
    return ST.unseat("rm", who, "AGX", "agent", "g", "group", ("agx",) + nm, head=("agx",), policy="community_remove")


def act(kind, who, names, author=None):
    """The act by key `who`; `author`: the person the row names (the wire's `iss`), as a key that two lists hold says whose it is (KEY_IN_ROOM.md 2a)."""
    nm = ("a3b", "a3c") + tuple(names)
    kw = {} if author is None else {"author": author}
    if kind == "td": return A.act("td", A.TDK, who, ("cT",), nm + ("c4",), of="c4", **kw)
    if kind == "qw": return A.act("qw", "quarantine:withhold", who, ("cS",), nm, target="p4", **kw)
    if kind == "sl": return A.act("sl", "slashing:proven_rogue", who, ("cS",), nm, target="p4", **kw)
    return ST.unseat("rm", who, "AGX", "agent", "g", "group", ("agx",) + nm, head=("agx",), policy="community_remove", **kw)


def answer(rows, kind):
    ST.forget_memos()
    S = ST.concluded_linked(CK.kept(list(rows)), A.RULE)
    c = bool(S.C.get(kind))
    return c, c and bool(ST.act_in_force(S, kind, None))


CASES = []        # (name, world kwargs, {signer: (concludes, in force)}): every kind of act


def case(title, want, **kw): CASES.append((title, kw, want))


ALL = {"p3": (T, T), "p3b": (T, T), "p3c": (T, T), "p2": (F, F)}
case("the seat names the person's first key (the control): p3 and each of its devices act, and a member who holds nothing does not", ALL, name="p3")
case("the seat names the person's device p3b: p3's lone act concludes and is in force, as from a seat that names p3; so is the device's, and a third device's", ALL, name="p3b")
case("p3b's place on the list is taken off before the seat is given (the eviction is in the seat row's own past): the name is p3b's own: p3 and p3c have nothing by it, and p3b acts for itself",
     {"p3": (F, F), "p3b": (T, T), "p3c": (F, F), "p2": (F, F)}, name="p3b", seat_past=("e3b",), act_past=("e3b",))
case("p3b is taken off the list after the seat, the act having that in its past: the seat stays p3's: p3 and p3c act, and p3b does not",
     {"p3": (T, T), "p3b": (F, F), "p3c": (T, T), "p2": (F, F)}, name="p3b", act_past=("e3b",))
case("the eviction beside the act, which does not name it: the seat is p3's and the act is read at its own past: p3b's act stands as it did",
     {"p3": (T, T), "p3b": (T, T), "p3c": (T, T), "p2": (F, F)}, name="p3b", act_past=())
case("the seat is given to p3b while p3b had a first record of its own (the record is in the seat row's past): the name is p3b's own: p3 and p3c have nothing by it",
     {"p3": (F, F), "p3b": (T, T), "p3c": (F, F), "p2": (F, F)}, name="p3b", seat_past=("Sp3b",), act_past=("Sp3b",), own=True)

for rc, f, what in (("p1", T, "another duty holder's receipt keeps it in force"), ("p3c", F, "a receipt by the person's own other device keeps nothing: one person never receipts their own act"),
                    ("p3", F, "nor does one by the first key"), ("p2", F, "nor does one of a member who holds no duty")):
    case("the person's lone takedown from a seat that names p3b, the seat laid down after it: %s" % what, {"p3": (T, f), "p3b": (T, f), "p3c": (T, f)}, name="p3b", receipt=rc, kinds=("td",))
case("the scene of CIRISKernel#241: the room is founded by the device p3b, which the founding's map names for `moderate`, `takedown` and `slash`; the person's first key p3 is named nowhere "
     "in the room; The person's first key acts by the device's seat, as the device does",
     {"p3": (T, T), "p3b": (T, T), "p2": (F, F)}, scene=True)
for rc, f, what in (("p3", T, "a receipt by the person whose seat names p3b keeps it in force: a duty holder other than the signer, by whichever key"),
                    ("p3c", T, "and one by that person's third device"), ("p4", F, "one by a member who holds no duty keeps nothing")):
    case("p1's lone takedown from the founding seat, laid down after it, a duty holder's seat naming p3b: %s" % what, {"p1": (T, f)}, name="p3b", receipt=rc, kinds=("td",))
PLANTS = (("duty_seat_by_name", "a duty seat stands on a member by its stated name"), ("removal_standing_by_name", "the remover's standing is collected by the seat's stated name"),
          ("seat_eviction_unread", "an eviction in the seat row's own past is not read"), ("seat_goes_with_key", "a later eviction takes the seat with the key"),
          ("remover_receipt_by_name", "the remover's own seat is left out of the receipts by its stated name"), ("seat_name_acts", "the key a seat names acts by the name, whoever's the seat is"))


def rows_of(kw, who, kind):
    if kw.get("scene"): return scene_rows() + [scene_act(kind, who)]
    w = world(kw["name"], kw.get("seat_past", ()), kw.get("act_past", ()), kw.get("own", False))
    rows = w + [act(kind, who, kw.get("act_past", ()), who if kw.get("own") and who == "p3b" else None)]
    if kw.get("receipt"):          # the signer lays its seat down after the act, and a receipt of the act is signed by `receipt`: kept only by another duty holder
        lay = ST.withdraw("ld", "p1", "g", ("td", "cT"), scope="takedown") if who == "p1" else ST.withdraw("ld", "p3b", "cT", ("td",))
        rows += [lay, CK.row("rq", "ack", kw["receipt"], ("td",), of="td")]
    return rows


def orders(rows, n=3):
    rng = random.Random(len(rows))
    yield list(rows); yield list(rows)[::-1]
    for _ in range(n): yield rng.sample(list(rows), len(rows))


def check(verbose=False, plant=None):
    bad = []
    mut = ST.MUT
    if plant: mut.add(plant)
    try:
        for name, kw, want in CASES:
            for who, (c, f) in want.items():
                for kind in kw.get("kinds", KINDS):
                    rows = rows_of(kw, who, kind)
                    for o, rs in enumerate(orders(rows, 1 if plant else 3)):
                        got = answer(rs, kind)
                        if verbose: print(" ", name[:50], who, kind, got)
                        if got != (c, f): bad.append("%s: %s signs %s: concludes/in force %s, wanted %s (order %d)" % (name[:60], who, kind, got, (c, f), o))
    finally:
        if plant: mut.discard(plant)
    return bad


# what a producer writes for a key (`seat.name_for`): a first key, a further key, a key on no list, a key taken off its list, a key on two lists, a change held and not yet counted
S5 = ST.offer("S5", "p5", ("p5",), "self", "@", "self")
A5B = A.add("a5b", "S5", "p3b", ("p5",), ("S5",))                          # p3b is on a second person's list too
AHELD = ST.offer("aX", "p3", "p7", "self", "S3", "group", ("S3",), head=("S3",), policy="self_roster_add", counted="self", cosigners=())   # p3 adds p7 to its list without p7's own yes: held, and it does not conclude
NAMES = [
    ("a first key is its own name", [S3, A3B], "p3", ("named", "p3")),
    ("a further key is named by the first key of the list that gave it its place", [S3, A3B], "p3b", ("named", "p3")),
    ("a third key of the list too", [S3, A3B, A3C], "p3c", ("named", "p3")),
    ("a key on no list is its own name", [S3, A3B], "p9", ("named", "p9")),
    ("a key taken off its list is its own name", [S3, A3B, A3C, E3B], "p3b", ("named", "p3b")),
    ("a key on two persons' lists: the rows do not say whom it is named by", [S3, S5, A3B, A5B], "p3b", ("cannot_say",)),
    ("a key a row held adds to a person's list, which does not conclude yet: wait", [S3, AHELD], "p7", ("wait",)),
]
NAME_PLANTS = ("name_by_key", "name_wait_unread", "name_two_lists_guessed", "name_first_key_unread")


def names_check(plant=None):
    bad = []
    if plant: ST.MUT.add(plant)
    try:
        for title, rows, key, want in NAMES:
            for o, rs in enumerate(orders(rows, 2)):
                ST.forget_memos()
                S = ST.concluded_linked(CK.kept(list(rs)), A.RULE)
                kp = CK.kept(list(rs))
                got = ST.name_for(kp, key, [q['id'] for q in kp if S.C.get(q['id']) and q['id'] != 'aX'])          # (aX is the row a host has held and not yet decided)
                if got != want: bad.append("%s: %s (order %d), wanted %s" % (title, got, o, want))
    finally:
        if plant: ST.MUT.discard(plant)
    return bad


# the rows read beside a row's heads (KEY_IN_ROOM.md 13): the window rows of a seat's stated end, in a lone act's own past. The answer is the same whether the seats at the head
# read them or not (`removal_in_force` reads them in the model; the crate read none before CIRISKernel#242), so the three copies that read none could not differ: pinned here
import election_fixtures as FX  # noqa: E402
import window as WN  # noqa: E402
_END = 100
_G = dict(ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",), "slash": ("A",)}, cosigners=("B", "C")), expires_at=_END)
_SH = ST.send_held("sh", "B", "g", _END, names=("g",))
_SL = ST.send_land("sl", "B", "sh", _END + 1, names=("sh",))
_QW = lambda names: ST.R("qw", "quarantine:withhold", "A", ("g",) + tuple(names), obj="g", head=("g",), window="moderation_overturn", target="B")
RAW = [("a holder's withhold with the landing that closes its seat in its past: concludes nothing", [_G, _SH, _SL, _QW(("sh", "sl"))], (False, False)),
       ("the landing beside it: concludes, and is not in force (the seat is closed for the reader that holds the landing)", [_G, _SH, _SL, _QW(())], (True, False))]


# a one-day request over a list with two first records, one of them saying node (KEY_KIND.md 5d), naming only that record as its head: as that row reads it the list is a node's, and the
# request concludes nothing, whether the seats at its head read the other first record or not (`first_records_by_name`): the second first record decides nothing there, which is why the crate's
# `rows_at_heads` reads none (CIRISKernel#242)
import check_key_person as KPX  # noqa: E402
ST.LAW_LOCK[0] = "not_read"
_S0 = KPX.found("S", "g1")
_NODE = ST.offer("Sn", "g1", ("g1",), "self", "@", "self", identity=("node",))
FIRST = [("the request names the record that says node only: concludes nothing", [_S0, _NODE] + KPX.lone_chg("tt", "g1", "self_roster_add", "kt", head=("Sn",)), False),
         ("the request names the person's record: concludes", [_S0, _NODE] + KPX.lone_chg("tt", "g1", "self_roster_add", "kt", head=("S",)), True)]


def first_check(plant=None):
    bad = []
    if plant: ST.MUT.add(plant)
    try:
        for title, rows, want in FIRST:
            ST.forget_memos()
            S = ST.concluded_linked(CK.kept(list(rows)), lambda r, P, past: WN.rule(r, P, past))
            got = bool(S.C.get("Ltt"))
            if got != want: bad.append("%s: %s, wanted %s" % (title, got, want))
    finally:
        if plant: ST.MUT.discard(plant)
    return bad


def raw_check(plant=None):
    bad = []
    old = ST._windows_beside
    if plant == "windows_beside_unread": ST._windows_beside = lambda P, sub: []
    try:
        for title, rows, want in RAW:
            ST.forget_memos()
            S = CK.concluded(CK.kept(list(rows)), lambda r, P, past: WN.rule(r, P, past))
            c = bool(S.C.get("qw"))
            got = (c, c and bool(ST.act_in_force(S, "qw", None)))
            if got != want: bad.append("%s: %s, wanted %s" % (title, got, want))
    finally: ST._windows_beside = old
    return bad


def fixture(with_refs):
    """The cases the crate answers with public calls: each act of each case, whether its row concludes (`concl`) and is in force (`force`, `seat::act_in_force`)."""
    out = []
    for title, kw, want in CASES:
        for who, (c, f) in want.items():
            for kind in kw.get("kinds", KINDS):
                refs = {}
                rs = with_refs(rows_of(kw, who, kind), refs)
                for query, w in (("concl", c), ("force", f)):
                    out.append({"name": "%s [%s signs %s]" % (title, who, kind), "rows": rs, "refs": refs, "query": query, "row": kind, "want": w})
    for title, rows, want in RAW:
        refs = {}
        rs = with_refs(list(rows), refs)
        for query, w in (("concl", want[0]), ("force", want[1])):
            out.append({"name": "%s [window rows]" % title, "rows": rs, "refs": refs, "query": query, "row": "qw", "want": w})
    names = []
    for title, rows, key, want in NAMES:
        refs = {}
        ST.forget_memos()
        names.append({"name": title, "rows": with_refs(list(rows), refs), "refs": refs, "key": key, "want": list(want),
                      "undecided": ["aX"] if want == ("wait",) else []})
    return {"cases": out, "names": names}


def main():
    bad = check()
    for b in bad[:40]: print("  DIFF", b)
    caught = 0
    for m, what in PLANTS:
        n = check(plant=m)
        print("  plant %-26s %s" % (m, "caught by %d readings, first: %s" % (len(n), n[0][:110]) if n else "NOT CAUGHT"))
        caught += bool(n)
        if not n: bad.append("planted break %s is not caught" % m)
    bad += names_check() + raw_check() + first_check() + first_check("first_records_by_name")
    for m in NAME_PLANTS:
        n = names_check(m)
        print("  plant %-26s %s" % (m, "caught by %d readings, first: %s" % (len(n), n[0][:110]) if n else "NOT CAUGHT"))
        caught += bool(n)
        if not n: bad.append("planted break %s is not caught" % m)
    for b in bad[:10]: print("  DIFF", b)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), caught, len(PLANTS) + len(NAME_PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
