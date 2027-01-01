#!/usr/bin/env python3
"""check_one_reading.py: one function answers who a key is in a room, and every lane asks it there (KEY_IN_ROOM.md 7).

It reads the SOURCE of the model and fails where
  1. `machine_seated`, the seat lookup itself, is called anywhere but in `machine_here`, the one reading;
  2. a function that maps a key to a person for a row OF A ROOM (rep_of, rep_at, rep_for_act, person_for, persons_of, as_persons, count_persons, acts_for)
     is called without saying which room, outside the list below. Each line of the list gives the reason.

    python3 -I check_one_reading.py      exit 1 on any call that is neither
"""
import ast, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("seat.py", "window.py", "moderation.py", "mls.py", "content.py", "key_grant.py", "agent_consent.py", "audience.py")
# the keyword or position that names the room, per function
ROOM = {"rep_of": ("room", 3), "rep_at": ("room", 5), "rep_for_act": ("room", 5), "person_for": ("room", 5), "persons_of": ("room", 4), "as_persons": ("room", 3),
        "count_persons": (None, 1), "acts_for": (None, 3)}
# (file, calling function): why it names no room
WITHOUT = {}


def calls(path):
    tree = ast.parse(open(path).read())
    stack = []
    out = []

    def walk(n):
        named = isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        if named: stack.append(n.name)
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if name in ROOM or name == "machine_seated": out.append((name, stack[0] if stack else "<module>", n))
        for c in ast.iter_child_nodes(n): walk(c)
        if named: stack.pop()
    walk(tree)
    return out


def main():
    bad, seen, n = [], set(), 0
    for f in FILES:
        p = os.path.join(HERE, f)
        if not os.path.exists(p): continue
        for name, fn, c in calls(p):
            n += 1
            if name == "machine_seated":
                if fn not in ("machine_here", "machine_seated"): bad.append("%s:%d %s calls machine_seated; ask machine_here" % (f, c.lineno, fn))
                continue
            kw, pos = ROOM[name]
            says = len(c.args) > pos or any(k.arg in (kw, "obj") for k in c.keywords)
            if says: continue
            if (f, fn) in WITHOUT: seen.add((f, fn)); continue
            bad.append("%s:%d %s calls %s and names no room" % (f, c.lineno, fn, name))
    for k in sorted(set(WITHOUT) - seen): bad.append("%s %s is on the list and makes no such call" % k)
    for b in bad: print("  " + b)
    print("RESULT: %s: %d calls read, %d callers without a room, each with its reason" % ("ok" if not bad else "%d problems" % len(bad), n, len(WITHOUT)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
