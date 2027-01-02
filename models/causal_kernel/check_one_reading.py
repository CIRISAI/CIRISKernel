#!/usr/bin/env python3
"""check_one_reading.py: one function answers who a key is in a room, and every lane asks it there (KEY_IN_ROOM.md 7).

It reads the SOURCE of the model and fails where
  1. `machine_seated`, the seat lookup itself, is called anywhere but in `machine_here`, the one reading;
  2. a function that maps a key to a person (rep_of, person_for, persons_of, count_persons, acts_for) is called without saying which room, outside the list
     below. Each line of the list gives the reason, and a line that no call needs any more is a failure too;
  3. a function reads the stated key of a seat (`rec["k"]`) outside the list SEAT_NAMES: a seat's stated name is no person ("A person's seat is the seat of the person whose
     list gave the key that place, unless the row's past has the eviction that ends it", CC 4.5.4), so no code compares it with a person's key by itself; the ones that
     do ask `seat_person`.

    python3 -I check_one_reading.py      exit 1 on any call that is neither
"""
import ast, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("seat.py", "window.py", "moderation.py", "mls.py", "content.py", "key_grant.py", "agent_consent.py", "audience.py")
# the keyword or position that names the room, per function. Not here: a function that is given the ROW (rep_at, rep_for_act, voice_at, person_set with a row) takes the
# room from the row itself (seat.room_of_row), and a BASE is read by the list, so as_persons and any call with member=True need none
ROOM = {"rep_of": ("room", 3), "person_for": ("room", 5), "persons_of": ("room", 4), "count_persons": (None, 1), "acts_for": (None, 3)}
# (file, calling function): why it names no room
WITHOUT = {
    ("seat.py", "withdrawal_by_author"): "a target whose past the reader dropped: it kept who the row was by",
    ("seat.py", "lift_count"): "a planted break's own reading",
    ("seat.py", "holder_stands"): "whether a duty holder's key still stands, and not whom it speaks for",
    ("seat.py", "_seat_end_rows"): "gathers the rows a count names, and reads nobody's voice",
    ("seat.py", "__init__"): "a planted break's own reading",
    ("seat.py", "count_receipt"): "a planted break's own reading",
    ("seat.py", "statement_voice"): "a statement's identity at the door, before any room is read",
    ("seat.py", "seat_voice"): "a base's member, read by the list, after the machine has been told apart",
    ("seat.py", "person_keys"): "a person's own keys, over their lists",
    ("seat.py", "linked_keys"): "who a node's key belongs to",
    ("seat.py", "binding_authored"): "an owner-binding: a row about a key",
    ("seat.py", "binding_voice"): "an owner-binding: a row about a key",
    ("seat.py", "owner_revoked"): "an owner-binding: a row about a key",
    ("seat.py", "family_lone_state"): "whose seat ended, read by the list as a base is",
    ("seat.py", "apart_persons"): "the author's other keys, by the list, once the machine has been told apart",
    ("audience.py", "persons_over"): "a person's own devices and rows",
}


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


# (file, function): what it does with the stated key of a seat. The first group asks whose the seat is (`seat_person`); the rest answer by name, each for its reason
SEAT_NAMES = {
    ("seat.py", "_member"): "a duty seat follows the folded roster: its holder by whose the seat is, or the agent fold by name",
    ("seat.py", "removal_in_force"): "the remover's standing: each seat by whose it is (seat_person), never by its stated name",
    ("seat.py", "seat_person"): "THE answer to whose a seat is, for a caller that holds a seat and a person",
    ("seat.py", "holders"): "the names of the seats of a scope: the caller reads them by person (as_persons, acts_for)",
    ("seat.py", "tips_common"): "the names of the seats of one tip, for the fold",
    ("seat.py", "tips_fold"): "the names of the seats of each tip, for the fold",
    ("seat.py", "_out"): "the names of the seats of one line, for the fold",
    ("seat.py", "roster_keys"): "a roster split into its persons and its machines, by name (a machine's seat is its name's)",
    ("seat.py", "contested_out"): "the names a counted removal cuts, for the voices it takes",
    ("seat.py", "roster_change"): "the names a roster row adds and takes off: a roster is a set of names",
    ("seat.py", "__init__"): "a planted break's own reading, and the build's own walk of a family's lone admission",
    ("seat.py", "deputy_act_reason"): "whether the delegator's seat is live: the seat of the key the top edge hangs from",
    ("seat.py", "snapshot"): "the seats as a host is given them, by name",
    ("seat.py", "agent_places"): "a machine's place: the name",
    ("seat.py", "agent_keys"): "an agent's or a node's key: a machine is its own name",
    ("seat.py", "owner_rows"): "an owner-binding names the owner's key, no room's duty seat",
    ("seat.py", "_class_rows"): "the same",
    ("seat.py", "owner_binding"): "the same",
    ("seat.py", "owners_ever"): "the same",
    ("seat.py", "live_binding"): "the same",
    ("seat.py", "rebinding_drops"): "the same",
    ("seat.py", "binding_authored"): "the same",
    ("seat.py", "owner_revoked"): "the same",
    ("seat.py", "_ender"): "a node's or key's owner who steps down: the owner's own key",
}


def seat_key_reads(path):
    """The functions that read `x["k"]` (the stated key of a seat), each with how often."""
    tree = ast.parse(open(path).read())
    stack, out = [], {}

    def walk(n):
        named = isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        if named: stack.append(n.name)
        if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and n.slice.value == "k":
            out[stack[0] if stack else "<module>"] = out.get(stack[0] if stack else "<module>", 0) + 1
        for c in ast.iter_child_nodes(n): walk(c)
        if named: stack.pop()
    walk(tree)
    return out


# (file, function): why it asks for the rows read beside a row's heads itself. The model's one place is `seats_at` (with `seats_at_heads`, `_with_first_records`, `_windows_beside`);
# the rest are the readings that read fewer classes by rule (KEY_IN_ROOM.md 13).
HEADS = {
    ("seat.py", "seats_at"): "THE one place",
    ("seat.py", "seats_at_heads"): "the acceptances and withdrawals beside the heads: what `seats_at` hands it",
    ("seat.py", "_members_meet"): "a planted break's own reading (meet_tips)",
    ("seat.py", "removal_in_force"): "the seats at each head a lone act names: no first record, no answer",
    ("seat.py", "_tip_rows"): "a tip's line: no first record, no withdrawal",
    ("seat.py", "_windows_beside"): "the window rows themselves",
}


def heads_calls(path, text=None):
    """The functions that call `completing` or `_windows_beside`, the two that collect rows beside a row's heads."""
    tree = ast.parse(text if text is not None else open(path).read())
    stack, out = [], set()

    def walk(n):
        named = isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        if named: stack.append(n.name)
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if name in ("completing", "_windows_beside"): out.add(stack[0] if stack else "<module>")
        for c in ast.iter_child_nodes(n): walk(c)
        if named: stack.pop()
    walk(tree)
    return out


def main():
    bad, seen, n = [], set(), 0
    used = set()
    hused = set()
    # the control: a hand-made collection of the rows beside heads is found
    if heads_calls(None, 'def f(P, sub):\n    return sub + _windows_beside(P, sub)\n') != {'f'}: bad.append('the control (a hand-made collection) is not found')
    for f in FILES:
        p = os.path.join(HERE, f)
        if not os.path.exists(p): continue
        for fn in heads_calls(p):
            if (f, fn) in HEADS: hused.add((f, fn))
            else: bad.append("%s: %s collects rows beside a row's heads by hand (completing, _windows_beside): ask seats_at" % (f, fn))
    for k in sorted(set(HEADS) - hused - {("seat.py", "_windows_beside")}): bad.append("%s %s is on the heads list and collects no rows beside heads" % k)
    for f in FILES:
        p = os.path.join(HERE, f)
        if not os.path.exists(p): continue
        for fn, c in seat_key_reads(p).items():
            if (f, fn) in SEAT_NAMES: used.add((f, fn))
            else: bad.append("%s: %s reads the stated key of a seat %d time(s): a seat that names a further key of a person's list is that person's" % (f, fn, c))
    for k in sorted(set(SEAT_NAMES) - used): bad.append("%s %s is on the seat list and reads no seat's stated key" % k)
    for f in FILES:
        p = os.path.join(HERE, f)
        if not os.path.exists(p): continue
        for name, fn, c in calls(p):
            n += 1
            if name == "machine_seated":
                if fn not in ("machine_here", "machine_seated"): bad.append("%s:%d %s calls machine_seated; ask machine_here" % (f, c.lineno, fn))
                continue
            kw, pos = ROOM[name]
            says = len(c.args) > pos or any(k.arg in (kw, "obj", "room") for k in c.keywords) \
                or any(k.arg == "member" and isinstance(k.value, ast.Constant) and k.value.value is True for k in c.keywords)
            if says: continue
            if (f, fn) in WITHOUT: seen.add((f, fn)); continue
            bad.append("%s:%d %s calls %s and names no room" % (f, c.lineno, fn, name))
    for k in sorted(set(WITHOUT) - seen): bad.append("%s %s is on the list and makes no such call" % k)
    for b in bad: print("  " + b)
    print("RESULT: %s: %d calls read, %d callers without a room, each with its reason" % ("ok" if not bad else "%d problems" % len(bad), n, len(WITHOUT)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
