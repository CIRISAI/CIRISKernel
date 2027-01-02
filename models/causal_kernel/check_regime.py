#!/usr/bin/env python3
"""
check_regime.py: the protocol and policy in force at a tip (CC 2.7.8: "Tips that differ in protocol or policy wait: the roster is then the
members common to them, until a version names them"; "They are the roster version's consensus_protocol, consensus_protocol_entrenched, policy
and, for a room, membership, compared by equality"). seat.regime_fields / regime_of read it, Seats.tips_fold waits on it.

The model's record rows carry `consensus_protocol_entrenched` (absent reads false, CC 2.6.1 table), `record_policy` (the wire's `policy`;
the row's own `policy` is the act's), `membership` (absent reads public, CC 2.6.1 table; CC 3.3.2 "A founding row with no `membership`
reads `public`"), and `unread`: the members the caller does not state at all. Absent `policy` reads absent and is equal only to absent:
the text gives it no other value. A member that is unread is equal to nothing but itself: two versions that leave it unread wait; two tips
under ONE version are equal whatever it leaves unread.

Each case reads the roster at a row naming the tips (members_at_row) and states the sentence its answer rests on.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

ACC = lambda r, P, past: True
COMMON, FOLD = frozenset("ade"), frozenset("abde")


def founding(**kw):
    return ST.found("f", "a", ["a", "d", "e"], cosigners=("d", "e"), **kw)


def adm(i, who, heads=("f",)):
    return ST.offer(i, "a", who, "member", "f", "group", tuple(heads), head=tuple(heads), cosigners=(who, "d"))


def chg(i, heads=("f",), proto="majority", **kw):
    """A change of the room's record at `heads`, stating the protocol and the members in `kw`."""
    return ST.offer(i, "a", (), "record", "f", "group", tuple(heads), head=tuple(heads), cosigners=("d",), consensus_protocol=proto, **kw)


def roster(rows, heads):
    S = CK.concluded(CK.kept(list(rows) + [CK.row("at", "note", "x", tuple(heads), head=tuple(heads))]), ACC)
    return ST.members_at_row(S, "at", "f")


CASES = []


def case(name, rows, heads, want, why):
    CASES.append((name, rows, heads, want, why))


ADMB = adm("addb", "b")
# the four members, one at a time: differs, the same, absent against stated, not read
FIELDS = [("consensus_protocol_entrenched", "entrenched", True, False, "CC 2.6.1 table: 'Absent reads false.'"),
          ("record_policy", "policy", {"x": 1}, {"x": 1}, "CC 2.7.8: the version's `policy`, compared by equality; no sentence gives an absent `policy` a value"),
          ("membership", "membership", "private", "public", "CC 2.6.1 table: 'Absent reads public.'")]
for key, nm, odd, dflt, line in FIELDS:
    case("%s differs: the tips wait" % nm, [founding(), ADMB, chg("am", **{key: odd})], ("addb", "am"), COMMON,
         "CC 2.7.8 'Tips that differ in protocol or policy wait: the roster is then the members common to them' (the member %s)" % nm)
    case("%s differs, in the other order of the heads" % nm, [founding(), ADMB, chg("am", **{key: odd})], ("am", "addb"), COMMON, "the same")
    case("%s the same on both versions: the tips fold" % nm,
         [founding(**{key: dict(odd) if isinstance(odd, dict) else odd}), ADMB, chg("am", **{key: dict(odd) if isinstance(odd, dict) else odd})],
         ("addb", "am"), FOLD, "CC 2.7.8 'compared by equality': equal values do not wait")
    if nm == "policy":
        case("policy stated against absent: the tips wait", [founding(), ADMB, chg("am", record_policy={})], ("addb", "am"), COMMON,
             "no sentence gives an absent `policy` a value, so a stated one (even empty) differs from it")
        case("policy absent on both: the tips fold", [founding(), ADMB, chg("am")], ("addb", "am"), FOLD, "absent is equal to absent")
        case("policy a map in another key order: equal", [founding(record_policy={"x": 1, "y": 2}), ADMB, chg("am", record_policy={"y": 2, "x": 1})],
             ("addb", "am"), FOLD, "a map is compared by its members, not their order")
    else:
        case("%s stated as its default against absent: the tips fold" % nm, [founding(), ADMB, chg("am", **{key: dflt})], ("addb", "am"), FOLD, line)
    # not read: the caller does not state the member at all
    case("%s not read on the founding version, the other tip a change that states it: the tips wait" % nm,
         [founding(unread=(nm,)), ADMB, chg("am", **{key: dflt})], ("addb", "am"), COMMON,
         "a fact the caller does not state must not give the wider answer: an unread member is equal to nothing but itself")
    case("%s not read on both versions: the tips wait" % nm, [founding(unread=(nm,)), ADMB, chg("am", unread=(nm,))], ("addb", "am"), COMMON,
         "the same: two different versions that leave it unread cannot be told equal")
    case("%s not read, both tips under that one version: the tips fold" % nm,
         [founding(unread=(nm,)), ADMB, adm("addc", "c")], ("addb", "addc"), frozenset("abcde"),
         "two tips under the same record version are equal without reading any member")
    case("%s not read on the version both tips stand on, one tip restating it: the tips wait" % nm,
         [founding(unread=(nm,)), ADMB, chg("am", unread=(nm,), **{key: dflt})], ("addb", "am"), COMMON,
         "the change is another version: an unread member there is not known equal")
# a room's membership is the founding record's (CC 3.3.2: "no record change moves it"), so a change that states none has it
case("membership private on the founding record, a change that states none: the tips fold",
     [founding(membership="private"), ADMB, chg("am")], ("addb", "am"), FOLD,
     "CC 3.3.2 'A room is private or public by its founding record, and no record change moves it': the change has the room's membership")
case("membership not read on the founding record, a change that states none: it is the room's, the tips fold",
     [founding(unread=("membership",)), ADMB, chg("am")], ("addb", "am"), FOLD, "the same: the change has the founding record's, read or not")
case("membership private on the founding record, a change that states public: the tips wait (the model does not refuse such a change; CC 3.3.2 says it concludes nothing)",
     [founding(membership="private"), ADMB, chg("am", membership="public")], ("addb", "am"), COMMON, "CC 2.7.8 equality, over a row CC 3.3.2 would not conclude")
# the protocol, and a founder seating, are read as before
case("protocol differs: the tips wait", [founding(), ADMB, chg("am", proto="quorum:2/3")], ("addb", "am"), COMMON, "CC 2.7.8 (the protocol)")
case("a change that restates every member as stated: the tips fold",
     [founding(consensus_protocol_entrenched=False, membership="public", record_policy={"x": 1}), ADMB,
      chg("am", consensus_protocol_entrenched=False, membership="public", record_policy={"x": 1})], ("addb", "am"), FOLD,
     "a record change on one tip that restates the same values does not wait (equality)")
case("a change that restates nothing the founding states: the tips fold", [founding(), ADMB, chg("am")], ("addb", "am"), FOLD,
     "every member equal, the absent ones included")
# three tips
AM0 = chg("am0", consensus_protocol_entrenched=True)
case("three tips, two agree: the one that differs waits them all", [founding(), ADMB, adm("addc", "c"), chg("am", consensus_protocol_entrenched=True)],
     ("addb", "addc", "am"), COMMON, "CC 2.7.8: tips that differ wait; the roster is the members common to them (all three)")
case("three tips, two of them agree and the third is under their version: they fold",
     [founding(), AM0, adm("addb", "b", heads=("am0",)), chg("am2", heads=("am0",), consensus_protocol_entrenched=True),
      chg("am3", heads=("am0",), consensus_protocol_entrenched=False)], ("addb", "am2"), FOLD,
     "addb is under am0 (entrenched), am2 restates it: equal, so they fold")
case("the same three, all named: the one that differs waits them", [founding(), AM0, adm("addb", "b", heads=("am0",)),
                                                                  chg("am2", heads=("am0",), consensus_protocol_entrenched=True),
                                                                  chg("am3", heads=("am0",), consensus_protocol_entrenched=False)],
     ("addb", "am2", "am3"), COMMON, "CC 2.7.8")
# a version that names the tips ends the wait
case("a version that names both tips ends the wait", [founding(), ADMB, chg("am", consensus_protocol_entrenched=True),
                                                      adm("mrg", "h", heads=("addb", "am"))], ("mrg",), frozenset("abdeh"),
     "CC 2.7.8 'the roster is then the members common to them, until a version names them'")


def problems():
    bad = []
    for name, rows, heads, want, why in CASES:
        for o in (rows, rows[::-1]):
            got = roster(o, heads)
            if got != want:
                bad.append("%s: model %s, text %s" % (name, "".join(sorted(got)), "".join(sorted(want))))
    return bad


PLANTS = [
    ("regime_protocol_alone", "entrenched differs: the tips wait"),
    ("regime_entrenched_unread", "entrenched differs: the tips wait"),
    ("regime_policy_unread", "policy differs: the tips wait"),
    ("regime_membership_unread", "membership differs: the tips wait"),
    ("regime_unread_equal", "policy not read on both versions: the tips wait"),
    ("regime_unread_equal", "membership not read on the founding version"),
    ("regime_absent_wide", "policy stated against absent: the tips wait"),
    ("regime_by_record_id", "a change that restates every member as stated: the tips fold"),
    ("regime_unread_by_tip", "membership not read, both tips under that one version: the tips fold"),
    ("regime_membership_per_version", "membership private on the founding record, a change that states none"),
    ("regime_folds", "protocol differs: the tips wait"),
]


def misses(plant):
    ST.MUT.add(plant)
    try:
        return problems()
    finally:
        ST.MUT.discard(plant)


def fixture(with_refs):
    """The cases for the crate (tests/regime.rs): the rows and a probe row `at` that names the tips as its heads; the roster the model
    reads there. The crate reads it by `members_at_row` in several arrival orders."""
    cases = []
    for name, rows, heads, want, why in CASES:
        refs = {}
        probe = CK.row("at", "note", "x", tuple(heads), head=tuple(heads))
        cases.append({"name": name, "rows": with_refs(list(rows) + [probe], refs), "refs": refs, "room": "f", "at": "at", "want": sorted(want)})
    return {"source": "models/causal_kernel/check_regime.py", "cases": cases}


def main():
    bad = problems()
    caught = 0
    for plant, case_ in PLANTS:
        h = misses(plant)
        ok = any(case_ in p for p in h)
        caught += ok
        print("  plant %-26s %s" % (plant, "caught by %d" % len(h) if ok else "NOT CAUGHT by %r" % case_))
        if not ok:
            bad.append("plant %s not caught by %s" % (plant, case_))
    for p in bad:
        print(p)
    print("RESULT: %s: %d regime cases, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
