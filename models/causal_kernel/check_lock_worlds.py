#!/usr/bin/env python3
"""
check_lock_worlds.py: the lock (CC 4.5.13, data/lock_table.tsv) read over the ordinary roster worlds of other checks
(check_readmit.py, check_recall.py: admission, removal, re-admission, recall), generated from those worlds so that they cannot
drift apart. Each world is read three ways:

    unlocked      law.lock "not_read": the answers the check itself holds
    moderated     law.lock "text", the founding naming a moderator who never leaves: every answer equals the unlocked one
                  (a room that has a live moderator is never touched by the lock)
    locked        law.lock "text", the founding naming nobody (a member-only record, the same members): every counted
                  row the table stops concludes nothing, so the answers are those of the world with those rows left out

Only the worlds whose founding row seats a duty holder through the `moderate` map of `found` are used; the founding is the first
row.

    python3 -I check_lock_worlds.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
import check_readmit as RM  # noqa: E402
import check_recall as RC  # noqa: E402

WORLDS = [(n, r, a) for n, r, a in RC.CASES] + [(c[0], c[1], c[2]) for c in RM.CASES]


def read(rows, asks, law):
    ST.forget_memos()
    ST.LAW_LOCK.append(law)
    try:
        S = CK.concluded(CK.kept(list(rows)), RULE)
        Q = ST.Seats(S)
        return [Q.stands(k, s, "g") for k, s, _ in asks], S
    finally:
        ST.LAW_LOCK.pop()


def member_only(rows):
    g = rows[0]
    if g["kind"] != "offer" or g["obj"] != g["id"] or not ST.id_seats(g): return None
    keys = tuple(g["to"])
    return [ST.offer("g", g["signer"], keys, "member", "@", "self", cosigners=tuple(g.get("cosigners", ())))] + list(rows[1:])


def stopped(rows):
    """The ids of the rows the table stops in a room with no duty holder: counted offers and unseats of the room (not an election's
    acceptance), and everything built on them (rows that name them)."""
    by = {r["id"]: r for r in rows}
    out = {r["id"] for r in rows if ST.lock_class(r, by) in ("admit", "remove", "duty_confer", "duty_end", "other_count", "admit_acceptance")
           and r.get("obj") != r["id"]}
    while True:
        more = {r["id"] for r in rows if r["id"] not in out and any(n in out for n in r["names"])}
        if not more: return out
        out |= more


def main():
    problems, n_mod, n_lock = [], 0, 0
    for name, rows, asks in WORLDS:
        rows = list(rows)
        if not rows or not ST.id_seats(rows[0]): continue
        un, _ = read(rows, asks, "not_read")
        mo, _ = read(rows, asks, "text")
        n_mod += 1
        if mo != un: problems.append("moderated: %s: locked %s, unlocked %s" % (name, mo, un))
        mem = member_only(rows)
        if mem is None: continue
        lk, _ = read(mem, asks, "text")
        keep = [r for r in mem if r["id"] not in stopped(mem)]
        want, _ = read(keep, asks, "not_read")
        n_lock += 1
        if lk != want: problems.append("locked: %s: got %s, the world without the stopped rows gives %s" % (name, lk, want))
    # a planted break: the lock not read in the locked room must differ somewhere
    ST.MUT.add("lock_unread")
    try:
        hit = sum(read(member_only(r), a, "text")[0] != read([x for x in member_only(r) if x["id"] not in stopped(member_only(r))], a, "not_read")[0]
                  for n, r, a in WORLDS if r and ST.id_seats(r[0]))
    finally:
        ST.MUT.discard("lock_unread")
    if not hit: problems.append("plant lock_unread not caught")
    for p in problems[:20]: print(p)
    print("RESULT: %s: %d worlds read with a moderator (every answer equal), %d with none (as the table says); lock_unread changes %d"
          % ("ok" if not problems else "%d problems" % len(problems), n_mod, n_lock, hit))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
