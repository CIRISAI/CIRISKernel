#!/usr/bin/env python3
"""check_one_reading.py: one function answers who a key is in a room, and every lane asks it there (KEY_IN_ROOM.md 7).

It reads the SOURCE of the model and fails where
  1. `machine_seated`, the seat lookup itself, is called anywhere but in `machine_here`, the one reading;
  2. a function that maps a key to a person (rep_of, person_for, persons_of, count_persons, acts_for) is called without saying which room, outside the list
     below. Each line of the list gives the reason, and a line that no call needs any more is a failure too.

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


# WHICH KEYS ARE A PERSON'S, FOR A READER (READER_KEYS.md): a function that maps a key to the person's keys for a reader's own surface says the reader (`reader=`, or in its place), or is
# listed here with its reason. Up to 0.22.0 none said: every reader read the lists as the rows alone give them, and a caller that states no reader still does (the answer of today)
READER = {"person_keys": ("reader", 3), "persons_over": ("reader", 1)}
# (file, calling function): why it states no reader
READER_UNSTATED = {
    ("mls.py", "_refusals"): "the keys a room's own places name: the room's lists, as the rows give them",
    ("mls.py", "members_at"): "the keys a room's own places name: the room's lists, as the rows give them",
    ("mls_door.py", "committer_duty"): "a device of a person in the door's own past: the lists, as the rows give them",
    ("quarantine.py", "group_of"): "the audience of a marker: the lists, as the rows give them",
    ("refused_peer.py", "admission_peers"): "who a refusal is owed to: delivery, read over every list ever held",
    ("refused_peer.py", "devices_of"): "who a refusal is owed to: delivery",
    ("refused_peer.py", "n_keys"): "who a refusal is owed to: delivery",
    ("refused_peer_gather.py", "unreadable_wait"): "who a refusal is owed to: delivery",
    ("seat.py", "keys_standing"): "the keys a person's count stands on: a count reads the lists one way for every reader of the room, and the Constitution has not said whose acknowledgements (READER_KEYS.md, Asked)",
    ("seat.py", "linked_keys"): "who a node's key belongs to: the links a key ever had",
    ("seat.py", "person_keys_ever"): "delivery only: every key ever seated",
    ("seat.py", "room_key_recipients"): "who is given a room's key: the room's own place, a count of the room (READER_KEYS.md, Asked)",
}


def reader_calls(path):
    tree = ast.parse(open(path).read())
    stack, out = [], []

    def walk(n):
        named = isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        if named: stack.append(n.name)
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if name in READER: out.append((name, stack[0] if stack else "<module>", n))
        for c in ast.iter_child_nodes(n): walk(c)
        if named: stack.pop()
    walk(tree)
    return out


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
            says = len(c.args) > pos or any(k.arg in (kw, "obj", "room") for k in c.keywords) \
                or any(k.arg == "member" and isinstance(k.value, ast.Constant) and k.value.value is True for k in c.keywords)
            if says: continue
            if (f, fn) in WITHOUT: seen.add((f, fn)); continue
            bad.append("%s:%d %s calls %s and names no room" % (f, c.lineno, fn, name))
    for k in sorted(set(WITHOUT) - seen): bad.append("%s %s is on the list and makes no such call" % k)
    rseen, rn = set(), 0
    for f in FILES + ("mls_door.py", "quarantine.py", "refused_peer.py", "refused_peer_gather.py"):
        p = os.path.join(HERE, f)
        if not os.path.exists(p): continue
        for name, fn, c in reader_calls(p):
            rn += 1
            kw, pos = READER[name]
            if len(c.args) > pos or any(k.arg == kw for k in c.keywords): continue
            if (f, fn) in READER_UNSTATED: rseen.add((f, fn)); continue
            bad.append("%s:%d %s calls %s and states no reader" % (f, c.lineno, fn, name))
    for k in sorted(set(READER_UNSTATED) - rseen): bad.append("%s %s is on the reader list and makes no such call" % k)
    for b in bad: print("  " + b)
    print("RESULT: %s: %d calls read, %d callers without a room, each with its reason; %d calls of a person's keys read, %d callers without a reader, each with its reason" % ("ok" if not bad else "%d problems" % len(bad), n, len(WITHOUT), rn, len(READER_UNSTATED)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
