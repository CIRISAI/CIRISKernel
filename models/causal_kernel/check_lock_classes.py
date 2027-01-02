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
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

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


def phrases(t, fam):
    """The phrases of a by_act family's cell: (label, value)."""
    return [tuple(x.split("=")) for x in t[fam][2].split("; ")]


def problems(lock_table, family=None):
    family = ST.LOCK_FAMILY if family is None else family
    t, out = rows(), []
    # every phrase of the cell of `window:{state}` is named by a class (the cell is the kernel's own, CC 4.5.13; the value each class says is asked below)
    for label, v in phrases(t, "window:{state}"):
        if not any(f == "window:{state}" and l and l in label for f, l in family.values()):
            out.append("no class names the phrase %r of window:{state}" % label)
    for cls, (fam, label) in family.items():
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
    # a phrase of the cell that no class names is caught: the class of the end a seat's row states taken out of the family table
    for cls in ("check_window", "seat_end_window", "fallback_window", "window_row", "other_window"):
        fam = {c: v for c, v in ST.LOCK_FAMILY.items() if c != cls}
        if not problems(ST.LOCK_TABLE, fam): bad.append("the phrase of %s taken out and not caught" % cls)
    for b in bad: print(b)
    print("RESULT: %s: %d classes against data/lock_table.tsv, %d of %d turned classes caught"
          % ("ok" if not bad else "%d problems" % len(bad), len(ST.LOCK_FAMILY), caught, len(ST.LOCK_FAMILY)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
