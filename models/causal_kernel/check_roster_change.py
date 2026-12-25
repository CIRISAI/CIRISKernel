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

Two further cases (device_cases) hold seat.room_removals: a room whose member stays while its self roster's lone-path
eviction of one of its devices lands names that landing; refused, it names nothing.

The crate replays every case and every set (tools/kernel_fixtures.py writes roster_change.json; tests/roster_change.rs
reads seat::roster_change over each, for the reader each case names).

    python3 -I check_roster_change.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test the count on a roster; the lock has its own checks (check_election.py)
import window as WN  # noqa: E402
import check_resignation as RS  # noqa: E402
import check_roster_merge as RM  # noqa: E402
import check_key_person as KP  # noqa: E402

CK = ST.CK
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


def cases():
    return community_cases() + merge_cases() + self_cases() + \
        [(n, rows, None, rule, obj, want) for n, rows, rule, obj, want, _ in device_cases()]


def state(rows, rule):
    return CK.concluded(CK.kept(list(rows)), rule)


def answers(rows, own, rule, obj):
    S = state(rows, rule)
    Q = ST.Seats(S, own=own)
    return S, Q, {r["id"]: ST.roster_change(Q, obj, r["id"]) for r in rows}


def props(S, Q, got, obj):
    """The properties over one reading: the names of those that fail."""
    bad = []
    roster = frozenset()
    for r in S.rows:
        ch = got.get(r["id"])
        if ch is None: continue
        roster = (roster | ch[1]) - ch[2]
    if roster != ST.roster_keys(Q, obj): bad.append("replay")
    for r in S.Cs:
        if r["id"] not in got: continue      # a row the presentation (seat.present) added
        if (r["id"] in Q.stale or r["id"] in Q.dropped) and got[r["id"]][0] != "other": bad.append("void_silent")
        ch = got[r["id"]]
        if ch[0] == "resignation" and (r["kind"] != "withdraw" or ch[2] != {r["signer"]}): bad.append("own_end")
    return bad


def check(plant=None):
    """(cases run, problems): every case's named answers, and the properties over every set of the community's rows."""
    if plant: ST.MUT.add(plant)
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
        RS.use("member")
        n = 0
        for rows in RS.sets():
            n += 1
            S, Q, got = answers(rows, None, SEAT, "g")
            for p in props(S, Q, got, "g"):
                problems.append((p, " ".join(r["id"] for r in rows)))
    finally:
        if plant: ST.MUT.discard(plant)
    return len(cs), n, problems


def enc_change(ch):
    return None if ch is None else {"kind": ch[0], "admitted": sorted(ch[1]), "removed": sorted(ch[2])}


def fixture(with_refs):
    """The cases and every set of the community's rows for the crate (tests/roster_change.rs), each with the rows that
    conclude and the change of every row, as the model reads it for the case's reader."""
    out = []

    def one(name, rows, own, rule, obj):
        S, Q, got = answers(rows, own, rule, obj)
        refs = {}
        out.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "reader": own, "obj": obj,
                    "c": [bool(S.C.get(r["id"])) for r in S.rows],
                    "changes": {i: enc_change(ch) for i, ch in got.items()},
                    "removals": ST.roster_removals(Q, obj), "room_removals": ST.room_removals(Q, obj),
                    "roster": sorted(ST.roster_keys(Q, obj))})
    for name, rows, own, rule, obj, _ in cases():
        one(name, rows, own, rule, obj)
    RS.use("member")
    for rows in RS.sets():
        one("rows " + " ".join(r["id"] for r in rows), rows, None, SEAT, "g")
    return {"about": "read under seat.json's law", "cases": out}


PLANTS = ("change_full_unread", "change_resignation_unread", "device_removals_unread")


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
    print("RESULT: %s: %d cases, %d sets of rows, 3 properties; %d of %d planted breaks caught"
          % ("ok" if not problems else "FAIL", nc, ns, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
