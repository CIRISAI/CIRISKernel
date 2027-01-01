#!/usr/bin/env python3
"""
breaks_planted.py: every planted break that a model reads is planted by some check.

    python3 -I tools/breaks_planted.py       exit 1 where a model reads a break's name that no check plants, or a name on OPEN is planted by now

A model reads a break as `"name" in MUT` (or `MUT & {"name", ...}`); a check plants it from a list of names. A name that is read and never planted says that
nobody has shown a case which would notice, and that is how a difference between the model and the crate stays unseen: a reply taken back from a second device
was read by person in the model and by key in the crate, with `reply_back_by_key` written down and planted nowhere (2027-01-01, before 0.19.0).
"""
import ast
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# read and planted nowhere since before 0.19.0: each needs a case, or its text taken out. Nothing is added here.
OPEN = set("""acceptance_key_view_unread ack_reads_void charter_part close_reads_concluded copy_cross_room cut_keeps_voided dissolve_any_heads end_of_ended_seat
evicted_key_votes fold_off fold_ranked_counted founder_role_survives_leave infra_founder_by_widening join_union landing_only laydown_ack_unread laydown_off_line
laydown_roster_unread line_after_cut link_person_unread list_row_held lone_any_object lone_any_target lone_joined_unread lone_landing_unread
membership_wire_unread mutual_evictions_land over_read owed_unplaced plain_fold purge_bytes_only recount_one_pass recount_unread recovery_exempt resignation_bound
rival_line_unread roster_by_name seat_recount_unread self_removal_as_leave silence_newest_unread twin_withdrawal_unread undeclared_bound_up_front
undone_landing_counts window_author_by_key""".split())


def is_mut(x):
    return isinstance(x, ast.Name) and x.id == "MUT" or isinstance(x, ast.Attribute) and x.attr == "MUT"


def strings(x):
    return {c.value for c in ast.walk(x) if isinstance(c, ast.Constant) and isinstance(c.value, str)}


def names_of(tree):
    """(the names the file reads in MUT, the words of every other string of it that is no docstring)"""
    read, used, docs = set(), set(), set()
    for x in ast.walk(tree):
        if isinstance(x, ast.Compare) and any(is_mut(c) for c in x.comparators):
            got = strings(x.left)
        elif isinstance(x, ast.BinOp) and isinstance(x.op, ast.BitAnd) and (is_mut(x.left) or is_mut(x.right)):
            got = strings(x.right if is_mut(x.left) else x.left)
        elif isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant):
            docs.add(id(x.value))
            continue
        else:
            continue
        read |= got
        docs |= {id(c) for c in ast.walk(x) if isinstance(c, ast.Constant)}
    for c in ast.walk(tree):
        if isinstance(c, ast.Constant) and isinstance(c.value, str) and id(c) not in docs:
            for w in c.value.replace("+", " ").split():       # (`a+b`: two planted together)
                w = w.strip(",;()")
                used |= {w, w.split(":", 1)[-1]}       # `w:name` is a break of window.py, `exempt_unread:withdrawal` a name of its own
    return read, used


def main():
    read, planted = {}, set()
    for d, _, fs in os.walk(os.path.join(ROOT, "models")):
        for f in sorted(fs):
            if f.endswith(".py"):
                r, u = names_of(ast.parse(open(os.path.join(d, f), encoding="utf-8").read()))
                for n in r:
                    read.setdefault(n, set()).add(f)
                planted |= u
    # (a name put together where it is read, `"known_%s_unread" % kind` or `"multi_target_" + kind`, is planted where a name of that form is)
    form = lambda n: re.compile("^" + re.escape(n).replace("%s", "[A-Za-z0-9_]+") + ("" if "%s" in n else "[A-Za-z0-9_]+") + "$")
    made = lambda n: ("%s" in n or n[-1] in "_:") and any(form(n).match(w) for w in planted)
    bare = {n for n in read if n not in planted and not made(n)}
    for n in sorted(bare - OPEN):
        print("read and planted nowhere: %s (%s)" % (n, ", ".join(sorted(read[n]))))
    for n in sorted(OPEN - bare):
        print("on the open list and planted by now, or gone: %s (take it off OPEN)" % n)
    bad = len(bare - OPEN) + len(OPEN - bare)
    print("breaks_planted: %s: %d names read by the models, %d of them planted nowhere (open since before 0.19.0)" % ("ok" if not bad else "%d problems" % bad, len(read), len(bare & OPEN)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
