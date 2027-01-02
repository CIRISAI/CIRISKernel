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


def signer_reads(tree, name):
    """How many times the function `name` reads the signer of the acting row: `r["signer"]`."""
    out = 0
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            out += sum(1 for m in ast.walk(n) if isinstance(m, ast.Subscript) and isinstance(m.slice, ast.Constant) and m.slice.value == "signer"
                       and isinstance(m.value, ast.Name) and m.value.id == "r")
    return out


def consent_problems():
    """An agent's consent is read for THE AGENT THE SIGNER SIGNS AS at the row (agent_consent.signs_as, by seat.agent_counts; CC 3.3.6 "What an added key signs"), never for the
    signing key: acts_under reads r["signer"] once (the key that is no added key) and asks signs_as. The control: a function that reads it twice is found."""
    tree = ast.parse(open(os.path.join(HERE, "agent_consent.py")).read())
    out = []
    if signer_reads(tree, "acts_under") != 1: out.append("agent_consent.acts_under reads the signer of the row beside the one answer of whose the row is")
    if "signs_as(S, r)" not in open(os.path.join(HERE, "agent_consent.py")).read(): out.append("agent_consent.acts_under no longer asks signs_as")
    if signer_reads(ast.parse('def acts_under(S, rid):\n    k = r["signer"]\n    j = r["signer"]\n'), "acts_under") != 2: out.append("the control (a consent read for the signer) is not found")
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
    now = fns.get("election_now")
    if now is not None:
        taken_args = {id(x) for c in ast.walk(now) if isinstance(c, ast.Call) and getattr(c.func, "id", None) == "taken" for x in ast.walk(c)}
        for a in ast.walk(now):
            if isinstance(a, ast.Attribute) and a.attr == "Cs" and id(a) not in taken_args: bad.append("seat.py:%d election_now reads S.Cs outside `taken`" % a.lineno)
    return bad


# 4. who is given a room's key is ONE answer (ONE_LIST.md point 3, `room_key_recipients`): a function that composes a person's keys with the nodes (`person_keys` beside `nodes_of`,
# or beside the node seats, `holders(... NODE ...)`) is a composition by parts. (file, function): why it is none
PARTS = {
    ("seat.py", "room_key_recipients"): "THE answer",
    ("mls.py", "members_at"): "the planted break `vouch_unread`'s own reading: every device of a seated member, less the nodes, is a leaf",
}


def composed_by_parts(source):
    """The functions of `source` (a module's text) that read a person's keys and the nodes together, each by its first enclosing function."""
    tree = ast.parse(source)
    out = {}

    def walk(n, top):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and top is None: top = n.name
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            rec = out.setdefault(top or "<module>", set())
            if name == "person_keys": rec.add("keys")
            if name == "nodes_of" or (name == "holders" and any(isinstance(a, ast.Name) and a.id == "NODE" or isinstance(a, ast.Attribute) and a.attr == "NODE" for a in n.args)): rec.add("nodes")
        for c in ast.iter_child_nodes(n): walk(c, top)
    walk(tree, None)
    return sorted(k for k, v in out.items() if v == {"keys", "nodes"})


CONTROL = "def recipients(S, p):\n    return set(ST.person_keys(S, p)) | set(ST.nodes_of(S, p))\n"


def parts_problems():
    bad = []
    if composed_by_parts(CONTROL) != ["recipients"]: bad.append("the control (person_keys beside nodes_of) is not found by the guard")
    found = set()
    for f in FILES:
        p = os.path.join(HERE, f)
        if not os.path.exists(p): continue
        for fn in composed_by_parts(open(p).read()):
            if (f, fn) in PARTS: found.add((f, fn))
            else: bad.append("%s: %s composes a person's keys with the nodes by parts; ask room_key_recipients" % (f, fn))
    for k in sorted(set(PARTS) - found): bad.append("%s %s is on the parts list and composes nothing" % k)
    return bad


# THE ROW'S OWN ACKNOWLEDGEMENT (READER_KEYS.md, Counts): a voice in a room is read in the past of the row it is on, less what that row's acknowledgement of a removal in that past voids
# (`ballot_void`). The one place that asks it is `rep_of`, which every count's reading of a voice goes through, and `rep_of` alone calls `_rep_of`: a count that read the list another way
# would read the rows alone.
def acknowledgement_problems(path):
    tree = ast.parse(open(path).read())
    stack, bad = [], []

    def walk(n):
        named = isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        if named: stack.append(n.name)
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if name in ("ballot_void", "_rep_of") and (stack[0] if stack else "<module>") not in ("rep_of", "ballot_void", "_rep_of"):
                bad.append("seat.py:%d %s calls %s: a voice in a room is read by rep_of, which reads the row's own acknowledgement" % (n.lineno, stack[0] if stack else "<module>", name))
        for c in ast.iter_child_nodes(n): walk(c)
        if named: stack.pop()
    walk(tree)
    return bad


def main():
    bad, seen, n = consent_problems() + election_reads(os.path.join(HERE, "seat.py")) + parts_problems() + acknowledgement_problems(os.path.join(HERE, "seat.py")), set(), 0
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
