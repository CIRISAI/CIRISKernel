#!/usr/bin/env python3
"""
check_next_names.py: the rows the next change of a device list must name (seat.next_change_names; a row is judged by its own
past; heads and cites, and D14b: a removal names no change the removed key landed alone, nor one built on it). A row that names exactly this output reads the list as a reader that holds everything does (the roster over its own
past, person_keys and the person of each key); and leaving out any one id of the output changes the reading in at least one
world (the plants, and the per-id test).

    python3 -I check_next_names.py      random lists of two to five devices (changes by signatures on the row, by answers, a
                                         removal), the one-day worlds of check_device_list, six seeds each; exit 1 on any difference
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import check_key_person as K  # noqa: E402
import check_device_list as DL  # noqa: E402

CK = ST.CK
RULE = DL.RULE
world = DL.world


def random_list(seed):
    """A list of two to five devices grown by random changes; every later row names the answers that landed its head."""
    rnd = random.Random(seed)
    keys = ["k1"]
    rows = [K.found("S", "k1")]
    head, answers, n = "S", [], 0
    target = rnd.randint(2, 5)
    while len(keys) < target:
        n += 1
        new = "k%d" % (len(keys) + 1)
        i = "c%d" % n
        way = rnd.choice(("sig", "ans", "ans"))
        if way == "sig" or len(keys) == 1:
            r = K.add(i, "S", new, tuple(keys), (head,))
            rows.append(K.nm(r, *answers))
        else:
            r = K.nm(K.add(i, "S", new, ("k1",), (head,)), *answers)
            rows.append(r)
            need = (len(keys) // 2 + 1) - 1                                   # a strict majority, the proposer counted
            for j, who in enumerate(rnd.sample(keys[1:], min(need, len(keys) - 1))):
                a = K.ans("n%d_%d" % (n, j), who, i, "assent")
                rows.append(a)
                answers.append(a["id"])
        keys.append(new)
        head = i
        if rnd.random() < 0.3 and len(keys) > 2:                              # a removal by the signatures of the others
            n += 1
            gone = keys.pop(rnd.randrange(1, len(keys)))
            e = K.nm(K.evict("e%d" % n, "S", gone, tuple(keys), (head,)), *answers)
            rows.append(e)
            head = e["id"]
    return rows


def read(S, person, ks):
    P = list(S.Cs)
    return (sorted(ST.person_keys(S, person)), tuple(ST.rep_of(P, k) for k in ks))


def closure(S, ids):
    out = set(ids)
    for i in ids:
        out |= set(S.anc[i])
    return out


def keys_of(S):
    return sorted(set(k for r in S.rows for k in ([r["signer"]] + list(r.get("to", ())))))


def reading_over(S, ids, person, build):
    keep = closure(S, ids)
    return read(build([r for r in S.Cs if r["id"] in keep]), person, keys_of(S))


def worlds():
    for seed in range(12):
        yield "random list %d" % seed, random_list(seed), "k1", K.answer_state
    for name, rows, received, _m, _n in DL.WORLDS:
        if "one-day" in name or "three devices" in name or "added back" in name:
            yield name, rows + received, "g1", world


def check(mut=()):
    problems = []
    ST.MUT.clear(); ST.MUT.update(mut)
    hit = {"head": 0, "answer": 0}
    try:
        for name, rows, person, build in worlds():
            S = build(rows)
            obj = "S"
            heads, cites = ST.next_change_names(S, obj)
            names = sorted(set(heads) | set(cites))
            full = read(S, person, keys_of(S))
            if reading_over(S, names, person, build) != full:
                problems.append("%s: a row naming %s reads %s, a reader holding everything %s" % (name, names, reading_over(S, names, person, build), full))
            if mut:
                continue
            tips = {t["id"] for t in ST.Seats(S).tips(obj)}
            for i in names:
                rest = [x for x in names if x != i]
                if reading_over(S, rest, person, build) != full:
                    hit["head" if i in tips else "answer"] += 1
    finally:
        ST.MUT.clear()
    if not mut:
        for kind, n in hit.items():
            if n == 0:
                problems.append("no world where leaving out one %s changes the reading" % kind)
    return problems


# D14b: a list A, B, C; A adds T by the day (the landing LT); a removal of A names C's addition, not T's landing
AW = DL.WN.secs("self_roster_add")
LA = K.found("S", "A")
LB = K.add("b", "S", "B", ("A",), ("S",))
LC = K.add("c", "S", "C", ("A", "B"), ("b",))
LT = [dict(DL.WN.opener("opT", "A", "self_roster_add", "S", ("c",)), to=("T",), cosigners=("T",)), DL.WN.receipt("rT", "A", "opT", 0),
      DL.WN.landing("LT", "A", "opT", "rT", "landed", AW, ())]
BASE_T = [LA, LB, LC] + LT
LA2 = ST.offer("R", "A", ("A",), "self", "@", "self", identity=("agent",))             # a second first record of A's list, saying agent
U_ON_T = K.add("u", "S", "U", ("B", "C", "T"), ("LT",))                                  # a change on T's landing, by the count
U_ANS = [K.add("u", "S", "U", ("B",), ("LT",)), K.ans("ua1", "C", "u", "assent"), K.ans("ua2", "T", "u", "assent")]
U_R = [K.add("u", "S", "U", ("B",), ("c",)), K.ans("ua1", "C", "u", "assent")]              # a change on C's addition, landed by C's answer
D14B = [
    # (name, rows, removing, heads, cites)
    ("A removes itself: its own one-day addition T is left out, C's addition is the head", BASE_T, ("A",), ["c"], []),
    ("the same with a further device U added on T: U's change is built on one, it is left out too", BASE_T + [U_ON_T], ("A",), ["c"], []),
    ("T added by A, then B and C approved a further change on top by separate answers: left out, the head falls back",
     BASE_T + U_ANS, ("A",), ["c"], []),
    ("the removal of somebody else (B): T's landing is named as usual", BASE_T, ("B",), ["LT"], []),
    ("an addition: T's landing is named as usual", BASE_T, (), ["LT"], []),
    ("an addition with U added on T: U's change is the head", BASE_T + [U_ON_T], (), ["u"], []),
    # KEY_KIND.md 5d: a list is read from every first record of it that a row's past holds, so the next change names them all
    ("the first key signed a second first record that says agent, with the lesser id: the next change names the tip and that record",
     [LA, LA2, LB, LC], (), ["c"], ["R"]),
    ("the same with no change yet: the head is the record with the lesser id, and the other first record is named with it",
     [LA, LA2], (), ["R"], ["S"]),
    ("the same, a removal: the other first record is named as well", [LA, LA2, LB, LC], ("A",), ["c"], ["R"]),
    # the list is asked by `S`, which is not its head here (the record `R` has the lesser id): the rows over `S` are the list's all the same,
    # so an answer that landed a change is cited as usual, beside the other first record
    ("the same, and a further change landed by an answer: the answer is cited, and the other first record with it",
     [LA, LA2, LB, LC] + U_R, (), ["u"], ["R", "ua1"]),
    ("the same, a removal", [LA, LA2, LB, LC] + U_R, ("A",), ["u"], ["R", "ua1"]),
]


# D7b, the writer's own view: A alone added T at the list's first head, beside the chain B, C
T_OLD = K.add("t", "S", "T", ("A",), ("S",))
RM_A = K.evict("rm", "S", "A", ("B", "C"), ("c",))
OWN = [
    # (name, rows, removing, the writer, heads, cites, the writer's list once a removal by B and C names them, for a reader with no mark)
    ("B removes A: T, added by A alone at the first head, is not named", [LA, LB, LC, T_OLD], ("A",), "B", ["c"], [], ["B", "C", "T"]),
    ("C writes it: the same", [LA, LB, LC, T_OLD], ("A",), "C", ["c"], [], ["B", "C", "T"]),
    ("B adds another device: T is not named", [LA, LB, LC, T_OLD], (), "B", ["c"], [], None),
    ("then B removes T: T's row is named, with the removal of A", [LA, LB, LC, T_OLD, RM_A], ("T",), "B", ["rm", "t"], [], ["B", "C"]),
    ("a writer with no view given: every change in force is named", [LA, LB, LC, T_OLD], ("A",), None, ["c", "t"], [], ["A", "B", "C", "T"]),
    ("two devices: B removes A, T beside B: only B's own row is named", [LA, LB, T_OLD], ("A",), "B", ["b"], [], None),
    ("nothing void for B: the tip as usual", [LA, LB, LC], ("A",), "B", ["c"], [], ["B", "C"]),
]


def check_own(mut=()):
    problems = []
    ST.MUT.clear(); ST.MUT.update(mut)
    try:
        for name, rows, removing, own, heads, cites, after in OWN:
            got = ST.next_change_names(world(rows), "S", removing, own)
            if got != (heads, cites):
                problems.append("own %s: %s, want %s" % (name, got, (heads, cites)))
            if after is not None and not mut:
                e = K.evict("ex", "S", removing[0], ("B", "C"), tuple(got[0]))
                for who in ("B", None):
                    keys = sorted(ST.Seats(world(rows + [e]), own=who).holders("self", "S"))
                    want = after if who is None else [k for k in after if k != "T" or own is None]
                    if keys != want:
                        problems.append("own %s: after the removal %s reads %s, want %s" % (name, who, keys, want))
    finally:
        ST.MUT.clear()
    return problems


def check_d14b(mut=()):
    problems = []
    ST.MUT.clear(); ST.MUT.update(mut)
    try:
        for name, rows, removing, heads, cites in D14B:
            S = world(rows)
            got = ST.next_change_names(S, "S", removing)
            if got != (heads, cites):
                problems.append("D14b %s: %s, want %s" % (name, got, (heads, cites)))
            # a list with a second first record is asked by either record and names the same rows (KEY_KIND.md 5d)
            if any(r["id"] == "R" for r in rows) and ST.next_change_names(S, "R", removing) != (heads, cites):
                problems.append("D14b %s, asked by the other first record: %s, want %s" % (name, ST.next_change_names(S, "R", removing), (heads, cites)))
    finally:
        ST.MUT.clear()
    return problems


PLANTS = ("next_names_heads_left_out", "next_names_answers_left_out", "next_names_lone_left_out", "next_names_exception_unread",
          "next_names_own_unread", "next_names_void_kept_out", "next_names_first_records_left_out")


def main():
    bad = check() + check_d14b() + check_own()
    caught = 0
    for m in PLANTS:
        if check_own((m,)) or check_d14b((m,)) or check((m,)):
            caught += 1
        else:
            bad.append("planted break %s is not caught" % m)
    for b in bad:
        print(b[:300])
    print("RESULT: %s: %d worlds, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad),
                                                                      len(list(worlds())), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
