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


# ---- piece 2 (#249): the members' lift read from the rows (moderation.lift_facts) ------------------------------------------------------------------------------
# The room: p1 holds `moderate` and withholds item c1 (or acts, see below); p2 (B), p3, p4 are members. B has a first key p2 and a phone `ph` on B's own list S2. Each case gives
# rows, and what B's objections are: `b` the person they count for (None: nobody's), read next to the same device's BALLOT in an election of the same room.
S2 = ST.offer("S2", "p2", ("p2",), "self", "@", "self")
PH = add("ph", "S2", "phone", ("p2",), ("S2",))
PH2 = add("ph2", "S2", "pad", ("p2", "phone"), ("ph",))
SECS = 172800


def obj_row(i, k, names=()):
    return dict(WN.answer(i, k, "f1", "object"), names=("f1",) + tuple(names))


def lift_of(rows, closes=None):
    S = CM.item_conclude(rows)
    return S, M.lift_facts(S, "f1", SECS, 10, closes, lambda i: 1)


def voices_of(rows):
    """The persons whose objections count in the lift of f1 over `rows` (lift_facts: the persons of the objections, each read in its own past)."""
    S, f = lift_of(rows)
    return sorted({o[0] for o in f[2]}) if f is not None else None


def ballot_voted(lists, ballots):
    """The same devices' BALLOTS: the room of the same list rows, p1 lays the duty down, an election: the persons with a ballot that counts (election_now `voted`).
    `ballots`: (id, device, names beside the lay-down's)."""
    import election_fixtures as FX
    lm = ST.withdraw("lm", "p1", "g", ("g",), scope="moderate")
    bs = [FX.ballot(i, k, ("p3",), names=("lm",) + tuple(nm)) for i, k, nm in ballots]
    with FX.flags(early="off"):
        Sx = CK.concluded(CK.kept(list([RG] + lists + [lm] + bs)), FX.RULE)
        tag, d = ST.election_now(Sx, "g")
    return sorted(d["voted"]) if tag == "open" else None


LISTS = [S2, PH]
RG = ST.found("g", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1",)}, cosigners=("p2", "p3", "p4"))
# (name, the list rows, the objection devices as (id, device, names), the persons B's devices count for)
VOICES = []
PHONE = [("o2", "phone", ("ph",))]


def voice_case(name, lists, devices, extra=(), want=None):
    VOICES.append((name, lists, devices, extra, want))


RMPH_BESIDE = [PH2, dict(evict("rmph", "S2", "phone", ("p2", "pad"), ("ph2",)), names=("ph2",))]
voice_case("an objection by B's phone beside the phone's removal, the removal not naming it: B's voice", RMPH_BESIDE, PHONE, want=["p2"])
voice_case("the phone's removal in the objection's own past: nobody's voice", RMPH_BESIDE, [("o2", "phone", ("rmph",))], want=[])
voice_case("B's phone takes B's first key off the list and the first key objects beside that: B's voice",
           [PH2, dict(evict("rmp2", "S2", "p2", ("phone", "pad"), ("ph2",)), names=("ph2",))], [("o2", "p2", ())], want=["p2"])
voice_case("B's phone and B's pad both object: one person, one voice", [PH2], [("o2", "phone", ("ph",)), ("o3", "pad", ("ph2",))], want=["p2"])
voice_case("the phone is taken off the list, objects with the removal in its past, and is added again after: by the text the removal is in the objection's past, so nobody's voice",
           [PH2, dict(evict("rmph", "S2", "phone", ("p2", "pad"), ("ph2",)), names=("ph2",)),
            add("ph3", "S2", "phone", ("p2", "pad"), ("rmph",))], [("o2", "phone", ("rmph",))], want=[])


# the lift itself, from the rows (lift_standing over lift_facts): a withhold by p1 (author, apart), objections of B's devices and of the others
DEDGE = ST.offer("de", "p1", "p3", "moderate", "g", "seat", ("g",), under="g")
DACC = ST.accept("da", "p3", "de")
DFLAG = dict(CM.flag("f1", "p3", names=("de", "da")), under_edge="de")
LIFTS = [
    ("B's phone, p3 and p4 object to p1's withhold: three of three others, lifted", [RG, CM.IC1] + LISTS + [fl("f1", "p1", ()), obj_row("o2", "phone", ("ph",)), obj_row("o3", "p3"), obj_row("o4", "p4")], ("lifted",)),
    ("B's phone and B's first key both object, nobody else: one voice, not lifted", [RG, CM.IC1] + LISTS + [fl("f1", "p1", ()), obj_row("o2", "phone", ("ph",)), obj_row("o3", "p2")], ("stands", True)),
    ("the author's own objection is no voice: p1 and p2 object, two of the four are not three of four others", [RG, CM.IC1, fl("f1", "p1", ()), obj_row("o1", "p1"), obj_row("o2", "p2")], ("stands", True)),
    ("a deputy's withhold (p3 under p1's edge): the holder p1 is apart as the author is, p3 too: p2 and p4 object, two of two, lifted",
     [RG, CM.IC1, DEDGE, DACC, DFLAG, obj_row("o2", "p2", ("de",)), obj_row("o4", "p4", ("de",))], ("lifted",)),
    ("the same, the holder p1 and p2 object: the holder is no voice, one of two: not lifted", [RG, CM.IC1, DEDGE, DACC, DFLAG, obj_row("o1", "p1", ("de",)), obj_row("o2", "p2", ("de",))], ("stands", True)),
    ("a room of two members: one objection, the floor of two voices is never met: a count of one voice is no lift", [ST.found("g", "p1", ("p1", "p2"), {"moderate": ("p1",)}, cosigners=("p2",)), CM.IC1,
                                                                                                                       fl("f1", "p1", ()), obj_row("o2", "p2")], ("stands", True)),
]


def lift_problems():
    bad = []
    for name, rows, want in LIFTS:
        S = CM.item_conclude(rows)
        f = M.lift_facts(S, "f1", SECS, 10, None, lambda i: 1)
        got = M.lift_standing(*f) if f is not None else None
        if got != want: bad.append("lift: %s: got %s, want %s" % (name, got, want))
    return bad


def voice_problems():
    bad = []
    for name, lists, devices, extra, want in VOICES:
        rows = [RG, CM.IC1] + LISTS + lists + [fl("f1", "p1", ())] + [obj_row(i, k, nm) for i, k, nm in devices]
        got = voices_of(rows)
        rows_r = list(rows)
        if got != want: bad.append("voice: %s: lift_facts %s, want %s" % (name, got, want))
        # the same devices' ballots read the same way
        b = ballot_voted(LISTS + lists, devices)
        twin = sorted(x for x in (b or []) if x == "p2")
        if twin != want: bad.append("ballot: %s: the ballot's voice is %s, the objection's %s" % (name, twin, want))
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
    voices, lifts = [], []
    for name, lists, devices, extra, want in VOICES:
        rows = [RG, CM.IC1] + LISTS + lists + [fl("f1", "p1", ())] + [obj_row(i, k, nm) for i, k, nm in devices]
        S = CM.item_conclude(rows)
        refs = {}
        voices.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "c": [bool(S.C.get(r["id"])) for r in S.rows], "voices": voices_of(rows)})
        lm = ST.withdraw("lm", "p1", "g", ("g",), scope="moderate")
        import election_fixtures as FX
        brows = [RG] + LISTS + lists + [lm] + [FX.ballot(i, k, ("p3",), names=("lm",) + tuple(nm)) for i, k, nm in devices]
        with FX.flags(early="off"):
            Sb = CK.concluded(CK.kept(list(brows)), FX.RULE)
            tag, d = ST.election_now(Sb, "g")
        refs = {}
        voices[-1]["ballot"] = {"rows": with_refs(Sb.rows, refs), "refs": refs, "c": [bool(Sb.C.get(r["id"])) for r in Sb.rows], "voted": sorted(d["voted"]) if tag == "open" else None}
    for name, rows, want in LIFTS:
        S = CM.item_conclude(rows)
        refs = {}
        lifts.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "c": [bool(S.C.get(r["id"])) for r in S.rows], "standing": list(want)})
    return {"about": "check_moderation_voices.py: who takes a withhold back (CIRISKernel#248) and whose voice an objection is (#249)", "cases": out, "ends": ends, "voices": voices, "lifts": lifts}


WD2 = ST.withdraw("wo2", "p2", "o2", ("o2",))
LIFTS.append(("an objection its person took back is no voice: p2 objects and takes it back, p3 objects: one voice, not lifted (with the taken-back one counted it would be two of three)",
              [RG, CM.IC1, fl("f1", "p1", ()), obj_row("o2", "p2"), WD2, obj_row("o3", "p3")], ("stands", True)))
# (mutation, the module it is in)
PLANTS = [("same_person_by_end_state", M), ("withdraw_by_end_state", M), ("objection_by_signer", M), ("objection_end_state", M), ("author_by_signer", M),
          ("objection_withdrawn_counts", M), ("vote_persons_end_state", ST)]


def all_problems():
    return problems() + voice_problems() + lift_problems()


def main():
    bad = all_problems()
    caught = 0
    for name, mod in PLANTS:
        mod.MUT.add(name)
        try: hit = all_problems()
        finally: mod.MUT.discard(name)
        caught += bool(hit)
        print("  plant %-28s %s" % (name, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit: bad.append("plant %s not caught" % name)
    for b in bad: print(b)
    print("RESULT: %s: %d cases, %d voices, %d lifts, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), len(VOICES), len(LIFTS), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
