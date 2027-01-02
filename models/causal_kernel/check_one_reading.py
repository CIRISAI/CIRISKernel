#!/usr/bin/env python3
"""check_one_reading.py: one function answers who a key is in a room, and every lane asks it there (KEY_IN_ROOM.md 7).

It reads the SOURCE of the model and fails where
  1. `machine_seated`, the seat lookup itself, is called anywhere but in `machine_here`, the one reading;
  2. a function that maps a key to a person (rep_of, person_for, persons_of, count_persons, acts_for) is called without saying which room, outside the list
     below. Each line of the list gives the reason, and a line that no call needs any more is a failure too;
  3. a function reads the stated key of a seat (`rec["k"]`) outside the list SEAT_NAMES: a seat's stated name is no person ("A person's seat is the seat of the person whose
     list gave the key that place, unless the row's past has the eviction that ends it", CC 4.5.4), so no code compares it with a person's key by itself; the ones that
     do ask `seat_person`.

  4. an election's answer is read over the concluded rows directly: each function of ELECTION_READERS must ask `taken` (the one set of changes the room's roster takes for
     every reader, CIRISKernel#245), and `election_now` may name `S.Cs` only as the argument of `taken`.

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


# the functions that read an election over a set of rows, each of which reads it over `taken(rows)`
ELECTION_READERS = ("election_now", "election_id", "acceptance_view", "_valid_acceptance", "no_duty_holder")


def election_reads(path):
    """Problems of rule 4 in `path`'s source."""
    tree = ast.parse(open(path).read())
    bad, fns = [], {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for name in ELECTION_READERS:
        fn = fns.get(name)
        if fn is None: bad.append("%s: no function %s" % (os.path.basename(path), name)); continue
        if not any(isinstance(c, ast.Call) and getattr(c.func, "id", None) == "taken" or (
                isinstance(c, ast.Call) and getattr(c.func, "id", None) == "seats_of" and any(isinstance(a, ast.Call) and getattr(a.func, "id", None) == "taken" for a in c.args))
                   for c in ast.walk(fn)):
            bad.append("seat.py: %s reads an election's rows and does not ask `taken`" % name)
    # an acceptance on a reader's line (ELECTION.md): the reading on the rest asks the acceptance's own rule and counts nothing itself
    rest = fns.get("acceptance_on_rest")
    if rest is None: bad.append("%s: no function acceptance_on_rest" % os.path.basename(path))
    else:
        called = {getattr(c.func, "id", None) for c in ast.walk(rest) if isinstance(c, ast.Call)}
        if "election_count" not in called: bad.append("seat.py: acceptance_on_rest does not ask election_count")
        for own in sorted(called & {"election_rows", "election_folded", "members_at", "RANKED", "RUNOFF", "acceptance_view"}):
            bad.append("seat.py: acceptance_on_rest calls %s: the count on the rest is election_count's" % own)
    now = fns.get("election_now")
    if now is not None:
        taken_args = {id(x) for c in ast.walk(now) if isinstance(c, ast.Call) and getattr(c.func, "id", None) == "taken" for x in ast.walk(c)}
        for a in ast.walk(now):
            if isinstance(a, ast.Attribute) and a.attr == "Cs" and id(a) not in taken_args: bad.append("seat.py:%d election_now reads S.Cs outside `taken`" % a.lineno)
    return bad


def parent_reads(sources):
    """Whether a name is a parent of the row that names it is decided in one place (HELD.md; CC 2.7.3): window.naming_is_parent. `sources`: file name ->
    text. A problem for each place that decides it beside: a second rule handed to the layers (`PARENTS_RULE = ` anything but window's `parents_of`),
    a `parents_of` that does not ask `naming_is_parent`, and a function other than `naming_is_parent` that reads the table of the five namings."""
    bad = []
    for f, text in sorted(sources.items()):
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(isinstance(t, (ast.Name, ast.Attribute)) and getattr(t, "id", getattr(t, "attr", None)) == "PARENTS_RULE"
                                                    for t in node.targets):
                v = node.value
                ok = (isinstance(v, ast.Constant) and v.value is None) or (f == "window.py" and isinstance(v, ast.Name) and v.id == "parents_of")
                if not ok: bad.append("%s:%d sets the rule of parents itself: window.parents_of is the one" % (f, node.lineno))
        inner = {id(y) for x in ast.walk(tree) if isinstance(x, ast.FunctionDef) and x.name == "naming_is_parent" for y in ast.walk(x)}
        for fn in [x for x in ast.walk(tree) if isinstance(x, ast.FunctionDef) and (id(x) not in inner or x.name == "naming_is_parent")]:
            names = {x.id for x in ast.walk(fn) if isinstance(x, ast.Name)} | {x.attr for x in ast.walk(fn) if isinstance(x, ast.Attribute)}
            if fn.name == "parents_of" and "naming_is_parent" not in names:
                bad.append("%s:%d parents_of does not ask naming_is_parent" % (f, fn.lineno))
            if "EXEMPT" in names and fn.name != "naming_is_parent" and any(isinstance(x, ast.FunctionDef) and x.name == "naming_is_parent" for x in ast.walk(tree)):
                bad.append("%s:%d %s reads the table of the five namings: ask naming_is_parent" % (f, fn.lineno, fn.name))
    return bad


PARENT_CONTROL = {"window.py": "EXEMPT = {}\ndef naming_is_parent(k, r): return EXEMPT\ndef parents_of(r): return [n for n in r['names'] if n not in r.get('tt', ())]\n"
                               "def mine(r): return EXEMPT.get('prev')\n",
                  "other.py": "import causal_kernel as CK\nCK.PARENTS_RULE = lambda r: r['names']\n"}


def main():
    bad, seen, n = election_reads(os.path.join(HERE, "seat.py")), set(), 0
    srcs = {f: open(os.path.join(HERE, f), encoding="utf-8").read() for f in sorted(os.listdir(HERE)) if f.endswith(".py")}
    bad += parent_reads(srcs)
    if "naming_is_parent" not in srcs.get("window.py", ""): bad.append("window.py has no naming_is_parent: the rule of parents is not found")
    if len(parent_reads(PARENT_CONTROL)) != 3: bad.append("the guard of the rule of parents does not find its control: %r" % parent_reads(PARENT_CONTROL))
    used = set()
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
