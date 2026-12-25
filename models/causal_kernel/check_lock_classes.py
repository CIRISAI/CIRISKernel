#!/usr/bin/env python3
"""
check_lock_classes.py: the classes of the seat model's lock (seat.LOCK_TABLE) against the ruled table (data/lock_table.tsv,
one row a family, CC 4.5.13): each class that maps to a family (seat.LOCK_FAMILY) says "may conclude while locked" exactly where
the table says free or exempt, and "stopped" where it says stopped. A class changed against the table is caught.

    python3 -I check_lock_classes.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402

TABLE = os.path.join(HERE, "..", "..", "data", "lock_table.tsv")


def rows():
    return {r[0]: r for r in (ln.split("\t") for ln in open(TABLE, encoding="utf-8").read().splitlines()
                              if ln.strip() and not ln.startswith("#")) if len(r) == 4}


def value(t, fam, label):
    r = t[fam]
    if r[1] != "by_act": return r[1]
    for part in r[2].split("; "):
        l, v = part.split("=")
        if label and label in l: return v
    return None


def problems(lock_table):
    t, out = rows(), []
    for cls, (fam, label) in ST.LOCK_FAMILY.items():
        v = value(t, fam, label)
        if v is None: out.append("%s: no label %r in %s" % (cls, label, fam)); continue
        if (v in ("free", "exempt")) != lock_table[cls][0]: out.append("%s: table says %s, model says %s" % (cls, v, lock_table[cls][0]))
    return out


def main():
    bad = problems(ST.LOCK_TABLE)
    caught = 0
    for cls in ST.LOCK_FAMILY:
        t = dict(ST.LOCK_TABLE); t[cls] = (not t[cls][0], t[cls][1])
        caught += bool(problems(t))
    bad += ["class %s turned and not caught" % c for c in ST.LOCK_FAMILY if not problems(dict(ST.LOCK_TABLE, **{c: (not ST.LOCK_TABLE[c][0], "")}))]
    for b in bad: print(b)
    print("RESULT: %s: %d classes against data/lock_table.tsv, %d of %d turned classes caught"
          % ("ok" if not bad else "%d problems" % len(bad), len(ST.LOCK_FAMILY), caught, len(ST.LOCK_FAMILY)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
