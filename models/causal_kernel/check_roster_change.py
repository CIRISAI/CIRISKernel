#!/usr/bin/env python3
"""
check_roster_change.py: the kind of a concluded roster change (kernel 0.5.2, item E), as seat.py reads it
(seat.roster_change). A store keys an epoch on it: a removal mints, an admission wraps, so the kind is load-bearing.

    the change     what a concluded row changed on a room's roster, in one reading (Seats, for a reader or for none):
                   the roster over the concluded rows in the row's own past, against the roster over those rows and
                   the row, both read as members_at reads a past and both without the rows the reading holds void
                   (Seats.stale) or out of force and contested (Seats.dropped). No second rule: the seat walk decides.
    the row        the change is the row whose arrival completes it: the acceptance completing a two-consent seat (the
                   offer before it seats nobody), the counted admission that carries the joiner's consent, a
                   lone-path window's landing, a founding row for its signing founders.
    not taken      a key the row unseats is reported only where the reading holds no live roster seat of it whose offer
                   is the row or in its past: a removal void for the reader, contested or out of force is not reported.
    the kind       admission, removal, resignation (a withdrawal whose one unseated key is its signer), both (a roster
                   version stating its roster: it seats and unseats), other.
    the roster     a community's Seats.roster (members, agents, nodes); a self roster's or a voice's roster's own scope.

Cases, each a hand-written answer for the rows it names, in three rooms: check_resignation.py's community (founding,
resignations, a counted removal, admissions, two-consent seats, a contested pair of removals, a re-admission);
check_roster_merge.py's partitioned room read by a reader whose line voids one side (a removal void for it, a merge
that seats and unseats); check_key_person.py's self roster (a lone-path eviction and addition that land, two
concurrent evictions of each other that do not).

Properties, over every set of check_resignation.py's community rows closed under what they name (no reader):
    replay          the reading's roster is the empty set with every reported change applied in row order (each
                    admission adding its keys, each unseat taking its keys out): every change of the roster is reported
                    once, by the row that makes it, and nothing else is
    void_silent     a row the reading holds void, out of force or contested reports no change
    own_end         a resignation is a withdrawal signed by the key it unseats

Planted breaks (seat.MUT):
    change_full_unread          the reading's void rows and live seats unread: a contested removal is reported
    change_resignation_unread   every unseat a removal: a resignation reads as a removal
    device_removals_unread      seat.room_removals reads the room's roster only: a member's evicted device (CC 4.4.3.22,
                                "A device revoked from a member who stays is a removal for this purpose") is missed

    change_open_request_void    the open request of a list is left out of what its landing is read over: the landing changes nothing
    change_undone_landing       a landing the reading does not hold is read as one: an undone addition is reported
    change_answer_unread        an approval that completes a count is no change
    lists_by_live_key           a member's list is looked for by the keys live on it: a member whose first key is off it is missed
    change_head_unread          a list asked by a first record that is not its head has no changes (0.16.4)
    change_later_record_admits  each first record of a key is read as itself: a later one admits the first key again (0.16.4)
    silence_later_record_unread (window) a later first record of a key is no sign of life beside a one-day removal of it (0.16.4)

    entitled, quiet (entitled_problems) who a room's key may go to, as epoch.seal_entitled asks it: seat.person_keys of the key a
                    member is seated under are the keys on its list now less those that revoked themselves, and no row of a
                    key that never was on the list changes them

list_cases: a member's own list, each request the one row a host presents (the counted change that also opens its window), by a
day, by approvals and by one row, for the member's first key and for a further one. random_list: 100 worlds nobody chose (SEEDS), read for
`entitled` here and row by row by the crate.

cycle: a device added to a list and taken off again, time after time, each change counted by two keys. The list holds its two keys after
every pair, and each removal is one for the room the member is in. The crate reads twelve pairs and counts what the reading asks
(tests/list_memo.rs): that must not multiply with every pair.

Two further cases (device_cases) hold seat.room_removals: a room whose member stays while its self roster's lone-path
eviction of one of its devices lands names that landing; refused, it names nothing.

The crate replays every case and every set (tools/kernel_fixtures.py writes roster_change.json; tests/roster_change.rs
reads seat::roster_change over each, for the reader each case names).

    python3 -I check_roster_change.py      exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test the count on a roster; the lock has its own checks (check_election.py)
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import window as WN  # noqa: E402
import check_resignation as RS  # noqa: E402
import check_roster_merge as RM  # noqa: E402
import check_key_person as KP  # noqa: E402

CK, R = ST.CK, ST.R
SEAT = lambda r, P, past: ST.seat_rule(r, P, past)
WINDOW = lambda r, P, past: WN.rule(r, P, past)


def A(*ks): return ("admission", frozenset(ks), frozenset())
def D(*ks): return ("removal", frozenset(), frozenset(ks))
def W(k): return ("resignation", frozenset(), frozenset((k,)))
def B(add, rem): return ("both", frozenset(add), frozenset(rem))
O = ("other", frozenset(), frozenset())


def community_cases():
    RS.use("member")
    G, RES, P = RS.G, RS.RESIGN, RS.POOL
    x = P[6]
    # two removals of each other's voices at one head (CC 2.7.7 rule 5): contested, neither in force
    x2 = ST.unseat("x2", "c", "a", "member", "g", "group", ("g",), head=("g",), policy="community_remove",
                   cosigners=("b",))
    # c re-admitted at the removal (a community, not a private room: no end is final)
    v3 = RS.admit("v3", "c", ("a", "b"), ("x",))
    # a two-consent seat (CC 3.1.3.2 Admission): a proposal for d, d's acceptance of it, and the counted widening that
    # cites the acceptance; the widening is the change, the acceptance seats nobody by itself
    prop = ST.proposal("p1", "a", "d", "g", "g", 100)
    acc = ST.answer("acc1", "d", "p1", "g")
    off = ST.offer("v1", "a", "d", "member", "g", "group", ("g", "acc1"), head=("g",), policy="community_invite",
                   cosigners=("b",), asserted_at=50)
    unaccepted = ST.offer("v1", "a", "d", "member", "g", "group", ("g", "p1"), head=("g",), policy="community_invite",
                          cosigners=("b",), asserted_at=50)
    # d seated on two concurrent tips by two acceptances of two proposals; its resignation names one tip only
    def adm(n, signers, by):
        return [ST.proposal("p" + n, by, "d", "g", "g", 100), ST.answer("acc" + n, "d", "p" + n, "g"),
                ST.offer("v" + n, signers[0], "d", "member", "g", "group", ("g", "acc" + n), head=("g",),
                         policy="community_invite", cosigners=tuple(signers[1:]), asserted_at=50)]
    two_tips = [G] + adm("1", ("a", "b"), "a") + adm("2", ("b", "c"), "b") + [
        ST.resignation("w1", "d", "g", ("v1",), ("acc1",))]
    return [
        ("a founding row seats its signing founders", [G], None, SEAT, "g", {"g": A("a", "b", "c")}),
        ("a resignation is the member's own end", [G, RES["a"]], None, SEAT, "g", {"wa": W("a")}),
        ("a counted removal", [G, x], None, SEAT, "g", {"x": D("c")}),
        ("a counted admission carrying the joiner's consent", [G, P[3]], None, SEAT, "g", {"v1": A("d")}),
        ("an admission at an admission, citing a resignation", [G, RES["a"], P[3], P[8]], None, SEAT, "g",
         {"wa": W("a"), "v1": A("d"), "v2a": A("f")}),
        ("an admission short of its count concludes nothing", [G, P[3], P[7]], None, SEAT, "g", {"v2": None}),
        ("two consents: the acceptance of a proposal seats nobody by itself, the widening that cites it admits "
         "(CC 3.1.3.2 Admission)", [G, prop, acc, off], None, SEAT, "g", {"v1": A("d"), "acc1": O}),
        ("a widening that cites no acceptance of its proposal concludes nothing (CC 3.1.3.2 Admission (1))",
         [G, prop, unaccepted], None, SEAT, "g", {"v1": None}),
        ("two resign and the third is removed: each is its own change", [G, RES["a"], RES["b"], x], None, SEAT, "g",
         {"wa": W("a"), "wb": W("b"), "x": D("c")}),
        ("a resignation naming one tip ends the stay at every tip (case 69; d seated on two tips by two acceptances)",
         two_tips, None, SEAT, "g", {"v1": A("d"), "v2": A("d"), "w1": W("d")}),
        ("two removals of each other's voices are contested: neither is reported", [G, x, x2], None, SEAT, "g",
         {"x": O, "x2": O}),
        ("a removal and a re-admission at it: each reported", [G, x, v3], None, SEAT, "g", {"x": D("c"), "v3": A("c")}),
    ]


def merge_cases():
    C = RM.CASES
    partr, partr_m, partd_m, cheap = C[14][1], C[15][1], C[12][1], C[11][1]
    return [
        ("a removal on one tip, read by a reader with no row: reported", partr, None, SEAT, "g", {"x2": D("E")}),
        ("the same removal void for reader R1 (behind its line): not reported", partr, "R1", SEAT, "g",
         {"x2": O, "x1": A("H"), "y1": A("K")}),
        ("the merge states the roster outright: for R1 it seats L and unseats E", partr_m, "R1", SEAT, "g",
         {"m": B({"L"}, {"E"})}),
        ("a member's own end on the other tip, void for R1: the merge seats J and L and unseats D", partd_m, "R1",
         SEAT, "g", {"m": B({"J", "L"}, {"D"}), "wd": None}),
        # the rulings of 2026-11-30: x1's admission of H is counted under the room's protocol, and a reader with no
        # row folds the two tips: H is already seated there (C, D, E, three of the five common members, a majority),
        # so the merge, stating the same roster, is no change of it
        ("a cheap tip's removals; H is seated in the fold before the merge, which changes nothing", cheap, None, SEAT,
         "g", {"cr": D("A"), "cr2": D("B"), "mc": O}),
    ]


def self_cases():
    GS, GD1, lone = KP.GS, KP.GD1, KP.lone_evict
    return [
        ("a self roster: its founding seats its genesis key, a counted addition its device", [GS, GD1], None, WINDOW,
         "S", {"S": A("g1"), "d1": A("k1")}),
        ("a lone-path eviction that lands: the landing is the removal, the opener seats nobody", KP.LANDED, None,
         WINDOW, "S", {"op": O, "L": D("g1")}),
        ("a lone-path addition that lands: the landing is the admission", KP.ADDED, None, WINDOW, "S",
         {"opa": O, "La": A("k2")}),
        ("two concurrent lone-path evictions of each other, both silent: neither lands, neither reported",
         [GS, GD1] + lone("k1", "g1", False) + lone("g1", "k1", False, "op2", "2"), None, WINDOW, "S",
         {"L": O, "L2": O}),
    ]


def device_cases():
    """A room whose member keeps its seat while a device of its self roster is evicted (CC 4.4.3.22: "A device revoked
    from a member who stays is a removal for this purpose"): g1, the identity S's genesis key, founds room rm1 alone;
    S's lone-path eviction of its device k1 lands. On rm1's roster nothing changes, and seat.room_removals names the
    landing. (name, rows, rule, room, {row: change on the room}, the room's removals)"""
    GS, GD1, lone = KP.GS, KP.GD1, KP.lone_evict
    room = ST.found("rm1", "g1", ("g1",))
    base = [GS, GD1, room]
    return [
        ("a member's device evicted from its self roster: no change on the room, a removal for its mint",
         base + lone("g1", "k1", False), WINDOW, "rm1", {"rm1": A("g1"), "L": O}, ["L"]),
        ("the eviction refused (the device objects; its landing does not conclude): nothing to cover",
         base + lone("g1", "k1", True), WINDOW, "rm1",
         {"L": None}, []),
    ]


def request(r):
    """A window's opener over a list as the host presents it (ADOPTING, "The one presentation of a self roster's proposal"): the
    request is the counted change itself, and the same row opens its window."""
    if r["kind"] == "answer":
        return dict(r, obj="S", answers=r["of"], says={"approve": "assent", "object": "raised"}.get(r["says"], r["says"]))
    if r["kind"] != "open": return dict(r)
    ev = r["window"] == "self_roster_evict"
    to = (r["target"],) if ev else tuple(r["to"])
    q = (ST.unseat if ev else ST.offer)(r["id"], r["signer"], to[0], "self", r["obj"], "group", r["names"], head=r["head"],
                                       policy=r["window"], cosigners=r.get("cosigners", ()), counted="self")
    q = dict(q, window=r["window"], to=to, slot=r.get("slot"))
    if ev: q["target"] = to[0]
    return q




def list_cases():
    """A member's own list in room rm1, each request the one row a host presents: (name, rows, room, {row: change on the LIST},
    the room's removals). g1 is seated in the room under its first key, also once that key is off its list."""
    GS, GD1, GD2, room = KP.GS, KP.GD1, KP.GD2, ST.found("rm1", "g1", ("g1",))
    d3 = KP.add("d3", "S", "k3", ("g1", "k1"), ("d2",))
    d4 = KP.add("d4", "S", "k4", ("g1", "k1", "k2"), ("d3",))
    two, three, five = [GS, GD1, room], [GS, GD1, GD2, room], [GS, GD1, GD2, d3, d4, room]
    ask = lambda who, whom, head, p="op": WN.opener(p, who, "self_roster_evict", "S", (head,), target=whom)
    yes = lambda i, who, p="op", names=(): WN.answer(i, who, p, "approve", tuple(names) + (p,))
    def day(who, p="op", t="", names=()):
        return [WN.receipt("r" + t, who, p, 0), WN.landing("L" + t, who, p, "r" + t, "landed", KP.EW, names)]
    live = R("live", "note", "g1", ("op",))
    rq = lambda rows: [request(r) for r in rows]
    # the first key asked off its list by the other key alone: g1's room row is in the request's past, so g1 is silent
    first = [GS, GD1, room, dict(ask("k1", "g1", "d1"), names=("d1", "rm1"))] + day("k1")
    out = [
        ("a one-day removal of a further key", two + [ask("g1", "k1", "d1")] + day("g1"), {"op": O, "L": D("k1")}, ["L"]),
        ("a one-day removal of the member's first key", first, {"op": O, "L": D("g1")}, ["L"]),
        ("... the key gives a sign of life beside the landing: nothing is removed", first + [live], {"op": O, "L": O}, []),
        # every first record of one key is the one head of its list (CC 2.4.1.1; D18): another first record of a key that is off its list puts it
        # back on by neither path, whichever of the two records has the lesser id
        ("... another first record of that key is a row of the key, so a sign of life too: with the lesser id", first + [KP.found("A", "g1")],
         {"op": O, "L": O, "A": O}, []),
        ("... and with the greater id", first + [KP.found("Z", "g1")], {"op": O, "L": O, "Z": O}, []),
        ("a one-day removal undone by an objection", two + [ask("g1", "k1", "d1")] + day("g1") +
         [WN.answer("late", "k1", "op", "object", ("op",))], {"op": O, "L": O, "late": O}, []),
        ("removed and then added back: the removal is still one", two + [ask("g1", "k1", "d1")] + day("g1") +
         [KP.add("d9", "S", "k1", ("g1",), ("L",))], {"L": D("k1"), "d9": A("k1")}, ["L"]),
        ("two of three on one row, the first key removed", three + [KP.evict("e", "S", "g1", ("k1", "k2"), ("d2",))],
         {"e": D("g1")}, ["e"]),
        ("... then another first record of that key, with the lesser id: it stays off its list",
         three + [KP.evict("e", "S", "g1", ("k1", "k2"), ("d2",)), KP.found("A", "g1")], {"e": D("g1"), "A": O}, ["e"]),
        ("... with the greater id", three + [KP.evict("e", "S", "g1", ("k1", "k2"), ("d2",)), KP.found("Z", "g1")],
         {"e": D("g1"), "Z": O}, ["e"]),
        ("... and another key removed after it", five + [KP.evict("e", "S", "g1", ("k1", "k2", "k3"), ("d4",)),
                                                         KP.evict("e2", "S", "k4", ("k1", "k2", "k3"), ("e",))],
         {"e": D("g1"), "e2": D("k4")}, ["e", "e2"]),
        ("the request of one and the approval of another: the approval completes it", three + [ask("g1", "k1", "d2"), yes("a1", "k2")],
         {"op": O, "a1": D("k1")}, ["a1"]),
        ("... the same for the first key", three + [ask("k1", "g1", "d2"), yes("a1", "k2")], {"op": O, "a1": D("g1")}, ["a1"]),
        ("... with a landing that names the approval", three + [ask("g1", "k1", "d2"), yes("a1", "k2")] + day("g1", names=("a1",)),
         {"op": O, "a1": D("k1"), "L": O}, ["a1"]),
        ("an approval short of the count", five + [ask("g1", "k1", "d4"), yes("a1", "k2")], {"op": O, "a1": O}, []),
        ("three of five, the approvals one after the other", five + [ask("g1", "k1", "d4"), yes("a1", "k2"), yes("a2", "k3", names=("a1",))],
         {"op": O, "a1": O, "a2": D("k1")}, ["a2"]),
        ("three of five, the approvals beside each other: neither completes it alone, so no row is the removal",
         five + [ask("g1", "k1", "d4"), yes("a1", "k2"), yes("a2", "k3")], {"op": O, "a1": O, "a2": O}, []),
        ("a landing a sign of life holds up, and an approval after it that meets the count",
         [GS, GD1, GD2, room, ask("k1", "g1", "d2")] + day("k1") + [yes("a1", "k2", names=("L",))], {"op": O, "L": D("g1"), "a1": O},
         ["L"]),
        ("the first key asks itself off, objects beside its own landing, and the other key approves with the objection in its past",
         [GS, GD1, room, dict(ask("g1", "g1", "d1"), names=("d1", "rm1"))] + day("g1")
         + [WN.answer("n1", "g1", "op", "object", ("op",)), yes("a2", "k1", names=("n1",))], {"op": O, "L": D("g1")}, ["L"]),
        ("an addition by an approval its giver takes back beside it: the key was on the list and is off it", three + [
            dict(WN.opener("opa", "k1", "self_roster_add", "S", ("d2",)), to=("k9",), cosigners=("k9",)), yes("a1", "g1", "opa"),
            WN.answer("n1", "g1", "opa", "object", ("opa",))], {"opa": O, "a1": O, "n1": O}, []),
        ("an addition that never had its count names nothing", three + [
            dict(WN.opener("opa", "k1", "self_roster_add", "S", ("d2",)), to=("k9",), cosigners=("k9",)),
            WN.answer("n1", "g1", "opa", "object", ("opa",))], {"opa": O, "n1": O}, []),
        ("two keys ask each other off by a day, and a sign of life of one settles it: over a past without it neither stands",
         [GS, GD1, room, dict(ask("k1", "k1", "d1", "op0"), names=("d1", "rm1"))] + day("k1", "op0", "0")
         + [R("m1", "note", "k1", ("r0",)), dict(ask("g1", "g1", "d1", "op2"), names=("d1", "rm1", "op0", "r0"))]
         + day("g1", "op2", "2") + [WN.answer("a3", "k1", "op2", "object", ("op2", "L2"))], {"L0": O, "L2": D("g1")}, ["L2"]),
        ("removed, added back by a day, and that addition undone by most of the others", five + [
            KP.evict("e", "S", "k1", ("g1", "k2", "k3"), ("d4",)),
            dict(WN.opener("opa", "k4", "self_roster_add", "S", ("e",)), to=("k1",), cosigners=("k1",)), WN.receipt("ra", "k4", "opa", 0),
            WN.landing("La", "k4", "opa", "ra", "landed", KP.AW), WN.answer("n1", "g1", "opa", "object", ("opa",)),
            WN.answer("n2", "k2", "opa", "object", ("opa",))], {"e": D("k1"), "opa": O, "La": O}, ["e"]),
        ("removed, added back by a count, and an approval of that taken back beside it", five + [
            KP.evict("e", "S", "k1", ("g1", "k2", "k3"), ("d4",)),
            dict(WN.opener("opa", "k4", "self_roster_add", "S", ("e",)), to=("k1",), cosigners=("k1",)), yes("a1", "g1", "opa"),
            yes("a2", "k2", "opa"), WN.answer("n1", "g1", "opa", "object", ("opa",))], {"e": D("k1"), "opa": O}, ["e"]),
        ("one key removed by a count, and after it two one-day removals of others beside each other", five + [
            KP.evict("e", "S", "k1", ("g1", "k2", "k3"), ("d4",)), ask("g1", "k3", "e")] + day("g1") + [ask("g1", "k4", "e", "op2")]
         + day("g1", "op2", "2"), {"e": D("k1"), "L": O, "L2": O}, ["e"]),
        ("a device revokes its own key: its seat on the list stays, and it is no key of the person",
         two + [ST.unseat("rv", "k1", "k1", "registered", "k1", "self", ("d1",))], {"rv": O}, []),
        ("... the member's first key does", two + [ST.unseat("rv", "g1", "g1", "registered", "g1", "self", ("d1",))], {"rv": O}, []),
        ("... a key that is on no list of a member does",
         two + [ST.unseat("rv", "z", "z", "registered", "z", "self", ("d1",))], {"rv": O}, []),
        ("a one-day addition: the landing admits", two + [KP.AOP] + [WN.receipt("ra", "k1", "opa", 0),
         WN.landing("La", "k1", "opa", "ra", "landed", KP.AW)], {"opa": O, "La": A("k2")}, []),
        # the place of a key added by a day is given by the request, never by the landing (KEY_KIND.md 5a): a record the key signs after the
        # request types nothing in that place, also where the landing has it in its past
        ("... the key added says it is an agent's after the request, and the landing names that record: it is the member's key",
         two + [KP.AOP, WN.receipt("ra", "k1", "opa", 0), ST.offer("w2", "k2", "k2", "registered", "k2", "self", identity=("agent",)),
                WN.landing("La", "k1", "opa", "ra", "landed", KP.AW, ("w2",))], {"opa": O, "La": A("k2")}, []),
        # a key whose place on the list is a machine's is in no count of the list, a one-day window's included (KEY_KIND.md 4): m was added by a
        # row that has m's own `agent` record in its past, so the others of g1's request are k1 alone, and k1's objection undoes the addition
        ("a one-day addition on a list that holds an agent's key: the one other device objects, and nothing is admitted", two + [
            ST.offer("wm", "m", "m", "registered", "m", "self", identity=("agent",)),
            dict(KP.add("d3", "S", "m", ("g1", "k1"), ("d1",)), names=("d1", "wm")),
            dict(WN.opener("opa", "g1", "self_roster_add", "S", ("d3",)), to=("k9",), cosigners=("k9",)), WN.receipt("ra", "g1", "opa", 0),
            WN.landing("La", "g1", "opa", "ra", "landed", KP.AW), WN.answer("n1", "k1", "opa", "object", ("opa",))],
         {"d3": A("m"), "opa": O, "La": O}, []),
        ("a one-day addition that most of the others object to: nothing is admitted", three + [
            dict(WN.opener("opa", "k1", "self_roster_add", "S", ("d2",)), to=("k9",), cosigners=("k9",)), WN.receipt("ra", "k1", "opa", 0),
            WN.landing("La", "k1", "opa", "ra", "landed", KP.AW), WN.answer("n1", "g1", "opa", "object", ("opa",)),
            WN.answer("n2", "k2", "opa", "object", ("opa",))], {"opa": O, "La": O}, []),
        ("two one-day additions beside each other: neither is in", two + [
            KP.AOP, WN.receipt("ra", "k1", "opa", 0), WN.landing("La", "k1", "opa", "ra", "landed", KP.AW),
            dict(WN.opener("opb", "g1", "self_roster_add", "S", ("d1",)), to=("k8",), cosigners=("k8",)),
            WN.receipt("rb", "g1", "opb", 0), WN.landing("Lb", "g1", "opb", "rb", "landed", KP.AW)],
         {"La": O, "Lb": O}, []),
        ("k1 takes the first key off by a day and adds k9 on top of it, and the first key objects: both fall",
         first + [KP.add("d8", "S", "k9", ("k1",), ("L",)), WN.answer("late", "g1", "op", "object", ("op",))],
         {"L": O, "d8": O}, []),
        ("... the first key gives a sign of life instead", first + [KP.add("d8", "S", "k9", ("k1",), ("L",)), live],
         {"L": O, "d8": O}, []),
    ]
    # a room key off its voice is never seated there again (CC 3.1.3.2), so the row that adds it back concludes nothing
    # and nor does the request or the landing that would (the case of `e`, then `opa`), so only the removal is named
    again = lambda want: "e" in want and "opa" in want
    back = lambda want: {i: None if i == "d9" or (again(want) and i in ("opa", "La")) else w for i, w in want.items()}
    return [(n, rq(rows), "rm1", want, rem) for n, rows, want, rem in out] + \
        [("a voice's list: " + n, voice(rq(rows)), "rm1", back(want), ["e"] if again(want) else rem) for n, rows, want, rem in out]


def voice(rows):
    """The rows of a person's list as a voice's list of room keys (scope `key`)."""
    slot = lambda x: x[:2] + ("key",) + x[3:] if len(x) == 4 and x[0] == "seat" and x[2] == "self" else x
    out = []
    for r in rows:
        r = dict(r)
        if r.get("scope") == "self": r["scope"] = "key"
        if r.get("counted") == "self": r["counted"] = "key"
        for f in ("on", "cuts"):
            if r.get(f): r[f] = tuple(slot(x) for x in r[f])
        out.append(r)
    return out


# worlds an earlier rule missed a device in, and as many more
SEEDS = [31000708, 32001749, 33001342, 34001045, 21000097, 1000079, 11000057, 12000037, 13000011, 14000133] + list(range(500, 590))


def random_list(seed):
    """A member's list and two to four things done over it (a request with or without its landing, an answer, a withdrawal, any row of
    a key), each naming a random part of what came before; every request the one row a host presents."""
    rd = random.Random(seed)
    three = rd.random() < .6
    rows = [KP.GS, KP.GD1] + ([KP.GD2] if three else []) + [ST.found("rm1", "g1", ("g1",))]
    keys, heads, asked, new = ["g1", "k1"] + (["k2"] if three else []), ["d2" if three else "d1"], [], 0
    for step in range(rd.randint(2, 4)):
        c, t = rd.random(), str(step)
        extra = tuple(r["id"] for r in rows if rd.random() < .35 and r["id"] != "S")
        more = lambda r: dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + extra)))
        if c < .6 or not asked:
            who, head, off = rd.choice(keys), rd.choice(heads), rd.random() < .5
            if off:
                q = WN.opener("q" + t, who, "self_roster_evict", "S", (head,), target=rd.choice(keys))
            else:
                k, new = "n%d" % new, new + 1
                q = dict(WN.opener("q" + t, who, "self_roster_add", "S", (head,)), to=(k,), cosigners=(k,))
                keys.append(k)
            rows.append(more(q))
            asked.append((q, who))
            if rd.random() < .65:
                rows += [WN.receipt("r" + t, who, q["id"], 0),
                         WN.landing("L" + t, who, q["id"], "r" + t, "landed", KP.EW if off else KP.AW)]
                heads.append("L" + t)
            else: heads.append(q["id"])
        elif c < .9:
            q, _ = rd.choice(asked)
            rows.append(more(WN.answer("a" + t, rd.choice(keys), q["id"], rd.choice(("approve", "object")))))
        elif c < .95: rows.append(R("m" + t, "note", rd.choice(keys), extra or ("d1",)))
        else:
            q, who = rd.choice(asked)
            rows.append(R("w" + t, "withdraw", who, (q["id"],), target=q["id"]))
    return [request(r) for r in rows]


def chain(n):
    """k1's one-day additions, each on top of the one before: what a reading costs must not multiply with n (the crate's list_memo.rs)."""
    rows, head = [KP.GS, KP.GD1, ST.found("rm1", "g1", ("g1",))], "d1"
    for i in range(n):
        q = dict(WN.opener("q%d" % i, "k1", "self_roster_add", "S", (head,)), to=("n%d" % i,), cosigners=("n%d" % i,))
        rows += [dict(q, names=tuple(q["names"]) + (("rm1",) if i == 0 else ())), WN.receipt("r%d" % i, "k1", "q%d" % i, 0),
                 WN.landing("L%d" % i, "k1", "q%d" % i, "r%d" % i, "landed", KP.AW)]
        head = "L%d" % i
    return [request(r) for r in rows]


def cycle(n):
    """A device added to g1's list and taken off again, n times over, each change counted by g1 and k1 and built on the one before: what a
    reading costs must not multiply with n (the crate's list_memo.rs)."""
    rows, head = [KP.GS, KP.GD1, ST.found("rm1", "g1", ("g1",))], "d1"
    for i in range(n):
        a = KP.add("a%d" % i, "S", "c%d" % i, ("g1", "k1"), (head,))
        rows += [dict(a, names=tuple(a["names"]) + (("rm1",) if i == 0 else ())), KP.evict("e%d" % i, "S", "c%d" % i, ("g1", "k1"), ("a%d" % i,))]
        head = "e%d" % i
    return rows


def keys_now(S):
    """The keys on list S now, less those that revoked themselves and those whose place on the list is a machine's (a key added by a row that
    has the key's own machine word in its past is its own, and none of the member's keys: KEY_KIND.md 4): who a member's part of a room's
    key may go to."""
    Q, sc = ST.Seats(S), S.by["S"]["scope"]
    return frozenset(k for k in Q.holders(sc, "S") if not ST.key_record_ended(S.Cs, k)) - Q.placed(sc, "S")


def strangers(rows):
    """What a key that never was on the list may write over it: an answer, a withdrawal or a landing of each change, a request of
    its own, a note, its own revocation. Each a list of rows, the last named X."""
    out = [[request(WN.opener("X", "z", "self_roster_evict", "S", ("d1",), target="g1"))], [R("X", "note", "z", ("S",))],
           [ST.unseat("X", "z", "z", "registered", "z", "self", ("S",))]]
    for q in rows:
        if q.get("obj") != "S" or q["id"] == "S" or q["kind"] not in ("offer", "unseat"): continue
        i, w = q["id"], KP.EW if q["kind"] == "unseat" else KP.AW
        out += [[WN.answer("X", "z", i, "approve", (i,))], [WN.answer("X", "z", i, "object", (i,))], [R("X", "withdraw", "z", (i,), target=i)],
                [WN.receipt("Xr", "z", i, 0), WN.landing("X", "z", i, "Xr", "landed", w)]]
    return out


def entitled_problems():
    """THE TWO PROPERTIES behind epoch.seal_entitled, which asks whether everyone who got a room's key is entitled now:
    entitled    a member's keys (seat.person_keys of the key it is seated under) are the keys on its list now less those that
                revoked themselves, however each other key went off, also where the member's first key is off its own list
    quiet       no row of a key that never was on the list changes them, so nobody outside it can make a new key due"""
    bad, n = [], 0
    worlds = [(m, rows, True) for m, rows, _, _, _ in list_cases()]
    if not ST.MUT: worlds += [("world %d" % sd, random_list(sd), False) for sd in SEEDS]      # (a planted break is caught by the cases)
    for name, rows, chosen in worlds:
        S = state(rows, WINDOW)
        now = keys_now(S)
        got = frozenset(ST.person_keys(S, "g1"))
        n += 1
        if got != now: bad.append(("entitled", "%s: %s, on the list %s" % (name, sorted(got), sorted(now))))
        for x in strangers(rows) if chosen and not ST.MUT else ():
            n += 1
            after = frozenset(ST.person_keys(state(rows + x, WINDOW), "g1"))
            if after != got: bad.append(("quiet", "%s: %s of a stranger over %s: %s" % (name, x[-1]["kind"], x[-1].get("of"), sorted(after))))
    return n, bad


def cases():
    return community_cases() + merge_cases() + self_cases() + \
        [(n, rows, None, rule, obj, want) for n, rows, rule, obj, want, _ in device_cases()] + \
        [("list: " + n, rows, None, WINDOW, "S", want) for n, rows, _, want, _ in list_cases()]


def state(rows, rule):
    return CK.concluded(CK.kept(list(rows)), rule)


def answers(rows, own, rule, obj):
    S = state(rows, rule)
    Q = ST.Seats(S, own=own)
    return S, Q, {r["id"]: ST.roster_change(Q, obj, r["id"]) for r in rows}


def fold(S, got):
    """The keys the reported changes leave, applied in row order."""
    roster = frozenset()
    for r in S.rows:
        ch = got.get(r["id"])
        if ch is not None: roster = (roster | ch[1]) - ch[2]
    return roster


def props(S, Q, got, obj):
    """The properties over one reading: the names of those that fail."""
    bad = []
    if fold(S, got) != ST.roster_keys(Q, obj): bad.append("replay")
    for r in S.Cs:
        if r["id"] not in got: continue      # a row the presentation (seat.present) added
        if (r["id"] in Q.stale or r["id"] in Q.dropped) and got[r["id"]][0] != "other": bad.append("void_silent")
        ch = got[r["id"]]
        if ch[0] == "resignation" and (r["kind"] != "withdraw" or ch[2] != {r["signer"]}): bad.append("own_end")
    return bad


COVERED = [0]


def check(plant=None):
    """(cases run, problems): every case's named answers, and the properties over every set of the community's rows."""
    if plant: (WN.MUT if plant in WN_PLANTS else ST.MUT).add(plant)
    problems = []
    try:
        cs = cases()
        for name, rows, own, rule, obj, want in cs:
            _, _, got = answers(rows, own, rule, obj)
            for i, w in want.items():
                if got.get(i) != w: problems.append(("case", "%s: %s got %s" % (name, i, got.get(i))))
        for name, rows, rule, obj, _, want in device_cases():
            _, Q, _ = answers(rows, None, rule, obj)
            got = ST.room_removals(Q, obj)
            if got != want: problems.append(("case", "%s: the room's removals %s" % (name, got)))
        for name, rows, room, _, want in list_cases():
            Q = ST.Seats(state(rows, WINDOW))
            got = ST.room_removals(Q, room)
            if got != want: problems.append(("case", "%s: the room's removals %s" % (name, got)))
        for n in () if plant else (1, 2, 3):          # (the model reads a longer chain in minutes: the crate's test states what those hold)
            on = ST.Seats(state(chain(n), WINDOW)).holders("self", "S")
            if on != frozenset(["g1", "k1"] + ["n%d" % i for i in range(n)]): problems.append(("case", "chain %d: %s" % (n, sorted(on))))
        for n in () if plant else (1, 2, 3, 6):       # (the crate's test reads the longer ones: the fixture states what those hold)
            S, Q, _ = answers(cycle(n), None, WINDOW, "S")
            got = (sorted(Q.holders("self", "S")), ST.room_removals(Q, "rm1"), all(S.C.get(r["id"]) for r in S.rows))
            if got != (["g1", "k1"], ["e%d" % i for i in range(n)], True): problems.append(("case", "cycle %d: %s" % (n, got)))
        nv, vb = entitled_problems()
        if not plant: COVERED[0] = nv
        problems += vb
        RS.use("member")
        n = 0
        for rows in RS.sets():
            n += 1
            S, Q, got = answers(rows, None, SEAT, "g")
            for p in props(S, Q, got, "g"):
                problems.append((p, " ".join(r["id"] for r in rows)))
    finally:
        if plant: (WN.MUT if plant in WN_PLANTS else ST.MUT).discard(plant)
    return len(cs), n, problems


def enc_change(ch):
    return None if ch is None else {"kind": ch[0], "admitted": sorted(ch[1]), "removed": sorted(ch[2])}


def fixture(with_refs):
    """The cases and every set of the community's rows for the crate (tests/roster_change.rs), each with the rows that
    conclude and the change of every row, as the model reads it for the case's reader."""
    out, apart = [], []

    def one(name, rows, own, rule, obj, room=None):
        S, Q, got = answers(rows, own, rule, obj)
        refs = {}
        out.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "reader": own, "obj": obj,
                    "c": [bool(S.C.get(r["id"])) for r in S.rows],
                    "changes": {i: enc_change(ch) for i, ch in got.items()},
                    "removals": ST.roster_removals(Q, obj), "room_removals": ST.room_removals(Q, obj),
                    "in_room": None if room is None else [room, ST.room_removals(Q, room)],
                    "keys_now": None if room is None else sorted(keys_now(S)),
                    "roster": sorted(fold(S, got))})
        # approvals beside each other complete a count together: no one row is that change, and seat.room_removals names them all
        if fold(S, got) != ST.roster_keys(Q, obj): apart.append(name)
    # a member's list is asked of the room the member is in as well: what room_removals names there is what the case is about
    rooms = {"list: " + n: room for n, _, room, _, _ in list_cases()}
    for name, rows, own, rule, obj, _ in cases():
        one(name, rows, own, rule, obj, rooms.get(name))
    for sd in SEEDS:
        one("world %d" % sd, random_list(sd), None, WINDOW, "S", "rm1")
    RS.use("member")
    for rows in RS.sets():
        one("rows " + " ".join(r["id"] for r in rows), rows, None, SEAT, "g")
    apart = [n for n in apart if not n.startswith("world")]
    assert len(apart) == 2 and all("beside each other: neither completes" in n for n in apart), apart
    chains = []
    for n in range(1, 7):
        refs = {}
        chains.append({"n": n, "rows": with_refs(chain(n), refs), "refs": refs, "holds": sorted(["g1", "k1"] + ["n%d" % i for i in range(n)])})
    cycles = []
    for n in range(1, 13):
        refs = {}
        S, Q, _ = answers(cycle(n), None, WINDOW, "S")
        cycles.append({"n": n, "rows": with_refs(S.rows, refs), "refs": refs, "c": [bool(S.C.get(r["id"])) for r in S.rows],
                       "holds": sorted(Q.holders("self", "S")), "room_removals": ST.room_removals(Q, "rm1")})
    return {"about": "read under seat.json's law", "cases": out, "chains": chains, "cycles": cycles}


PLANTS = ("change_full_unread", "change_resignation_unread", "device_removals_unread", "change_open_request_void",
          "change_undone_landing", "change_answer_unread", "lists_by_live_key", "change_head_unread", "change_later_record_admits",
          "silence_later_record_unread")
WN_PLANTS = ("silence_later_record_unread",)        # planted in window: what counts as a sign of life beside a landing


def main():
    nc, ns, problems = check()
    for p, where in problems:
        print("%s: %s" % (p, where))
    caught = 0
    for plant in PLANTS:
        _, _, b = check(plant)
        ok = bool(b)
        caught += ok
        print("  plant %-28s %s (%s)" % (plant, "caught" if ok else "NOT CAUGHT", ", ".join(sorted({p for p, _ in b}))))
        if not ok: problems.append(("plant", plant))
    print("RESULT: %s: %d cases, %d sets of rows, 5 properties (%d readings of a member's keys); %d of %d planted breaks caught"
          % ("ok" if not problems else "FAIL", nc, ns, COVERED[0], caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
