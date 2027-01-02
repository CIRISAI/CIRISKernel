#!/usr/bin/env python3
"""
check_removal_audience.py: who a self roster's removal is owed to (audience.removal_owed, seat.nodes_ever_of).

The rule, as built (CC has been asked to confirm; the whole of it is audience.removal_owed and the owed_over caller):
  1. A self roster's proposal (identity:occurrence, identity:occurrence_revocation), its held rows and its landings
     (window:{state}) are owed to the key the proposal names, live or not, and to every node a key of the person has
     ever bound where the binding carries the node's own signature, live or withdrawn, except a node that now has a live
     owner who is no key of the person. Beside the audience they have today.
  2. An answer over the proposal (objection:{state}) and a withdrawal of one are owed to everyone the proposal is owed to,
     whoever signed them.
  3. Nothing else becomes owed: not the person's later posts, not a row that only names the proposal, not the carriage.
  4. In a room the same, at the room's placement.
It is for delivery only: no count, seat or ownership answer reads it.

    python3 -I check_removal_audience.py     the cases, the arrival orders, the planted breaks; exit 1 on any difference
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import audience as AU  # noqa: E402
import check_key_person as KP  # noqa: E402
import check_audience as CA  # noqa: E402

CK = ST.CK
RULE = lambda r, P, past: ST.seat_rule(r, P, past)

def row(*a, removal_target=None, **kw):
    r = CA.row(*a, **kw)
    if removal_target is not None:
        r["removal_target"] = removal_target
    return r


def world(rows):
    return CK.concluded(CK.kept(list(rows)), RULE)


bind = KP.bind
NB1, NB2, NB3 = bind("nb1", "n1", "k1"), bind("nb2", "n2", "k2"), bind("nb3", "n3", "k3")
BASE = [KP.found("S", "k1"), KP.add("a2", "S", "k2", ("k1",), ("S",)), KP.add("a3", "S", "k3", ("k1", "k2"), ("a2",)),
        NB1, NB2, NB3]
E3 = KP.evict("e3", "S", "k3", ("k1", "k2"), ("a3",))                                                          # k3 evicted by the roster's count (k1, k2)
WD3 = ST.withdraw("wd3", "k3", "nb3", ("nb3",))                      # k3 withdraws n3's binding
WD3L = ST.withdraw("wd3l", "k3", "nb3", ("nb3", "e3"))               # the same, after the landing
NB3T = bind("nb3t", "n3", "t1")                                      # n3 bound anew, to a key of another person
T = KP.found("T", "t1")                                              # t1's own roster
NB3S = ST.offer("nb3s", "t1", "t1", "owner", "n3", "self")           # a stranger's binding naming n3, n3 not signing it
NBX = ST.offer("nbx", "k3", "k3", "owner", "n9", "self")             # k3 offers n9, n9 never signed
NB3U = ST.offer("nb3u", "n3", "t1", "owner", "n3", "self", ("wd3",)) # n3 offered to t1, t1 has not accepted

PEOPLE = ("k1", "k2", "k3", "n1", "n2", "n3", "t1")


def rows_over(landed=True, named=(), by="k1"):
    """The audience rows of one removal of k3 from S: the proposal, its held row and landing, k3's late objection and its
    withdrawal, k2's assent, a stranger's row naming the proposal, and the person's later post."""
    return [row("prop", "identity:occurrence_revocation", "self", signer=by, named=named, kind="unseat", obj="S",
                to=("k3",)),
            row("held", "window:held", "self", signer="k1", names=["prop"]),
            row("landed", "window:landed", "self", signer="k2", names=["prop", "held"], concluded=landed),
            row("ans3", "objection:raised", "self", signer="k3", names=["prop"]),
            row("ans2", "objection:assent", "self", signer="k2", names=["prop"]),
            row("wd", "chat:general", "self", signer="k3", names=["ans3"], kind="withdraw"),
            row("reply", "chat:general", "self", signer="t1", names=["prop"]),
            row("post", "chat:general", "self", signer="k1")]

def with_target(rows, target="k3"):
    return [dict(r, removal_target=target) if r["id"] == "prop" else r for r in rows]


def answer(seat_rows, arows, mut=()):
    """{row id: sorted audience, receivers}: audiences over the persons and nodes of the seat world."""
    S = world(seat_rows)
    person = AU.persons_over(S)
    out = AU.audiences(arows, CA.roster, person, CA.joins_of(None), AU.owed_over(S))
    res = {}
    for i, a in out.items():
        if a[0] != "placed":
            res[i] = (a[0], a[1:])
            continue
        aud = a[2]
        rec = tuple(x for x in PEOPLE if AU.receives(aud, x, person, ST.live_owner(S, x)))
        res[i] = (sorted(aud) if aud != AU.EVERYONE else "everyone", rec)
    return res


# (name, seat rows, audience rows, {row id: (keys that must be in its audience, keys that must not be)})
ALL_OWED = {"prop": (("k3", "n3"), ()), "held": (("k3", "n3"), ()), "landed": (("k3", "n3"), ()),
            "ans3": (("k3", "n3", "k1", "k2"), ()), "wd": (("k3", "n3", "k1", "k2"), ()),
            "ans2": (("k3", "n3", "k1", "k2"), ())}
NOT_OWED = {"post": ((), ("k3", "n3")), "reply": ((), ("k3", "n3"))}
NOT_OWED_LIVE = {"reply": ((), ("k3", "n3"))}              # k3 is still a key of the person before the removal lands
CASES = [
    ("before the landing: the proposal and its rows reach the key it names and its node (live)", BASE,
     with_target(rows_over(False)), dict(ALL_OWED, **NOT_OWED_LIVE)),
    ("after the landing: the removed key and its live node are owed the rows (the fault)", BASE + [E3],
     with_target(rows_over()), dict(ALL_OWED, **NOT_OWED)),
    ("after the landing: the person's later post is not owed to the removed key or its node", BASE + [E3],
     with_target(rows_over()), NOT_OWED),
    ("after a contested landing (the landing concludes nothing): the same", BASE,
     with_target(rows_over(False)), dict(ALL_OWED, **NOT_OWED_LIVE)),
    ("the binding withdrawn after the landing: the node is still owed", BASE + [E3, WD3L],
     with_target(rows_over()), dict(ALL_OWED, **NOT_OWED)),
    ("the binding withdrawn before the removal was proposed (the thief's order): the node is still owed",
     BASE + [WD3, E3], with_target(rows_over()), dict(ALL_OWED, **NOT_OWED)),
    ("withdrawn, and then the removed key's objection: owed to the person's other keys and to its node",
     BASE + [E3, WD3L], with_target(rows_over()), {"ans3": (("k1", "k2", "k3", "n3"), ())}),
    ("the node sold and bound to a key of another person: not owed", BASE + [E3, WD3L, NB3T],
     with_target(rows_over()), {"prop": (("k3",), ("n3",)), "held": (("k3",), ("n3",)),
                                "ans3": (("k1", "k2", "k3"), ("n3",))}),
    ("the node sold and not yet bound: still owed", BASE + [E3, WD3L, NB3U], with_target(rows_over()),
     {"prop": (("k3", "n3"), ())}),
    ("the node bound to a key of another person beside the removed device's own binding: the removal ended the device's, "
     "the other person is the one live owner: not owed", BASE + [E3, NB3T], with_target(rows_over()),
     {"prop": (("k3",), ("n3",))}),
    ("a binding the node never signed gives nothing: n9 is not owed", BASE + [E3, NBX], with_target(rows_over()),
     {"prop": (("k3", "n3"), ("n9",))}),
    ("a stranger's binding the node never signed, after the owner withdrew its own: the only live owner is the "
     "stranger's, which excludes nothing", BASE + [E3, WD3L, NB3S, T], with_target(rows_over()),
     {"prop": (("k3", "n3"), ("t1",)), "ans3": (("k3", "n3"), ("t1",))}),
    ("a stranger's binding naming n3, n3 not signing it: gives the stranger nothing and excludes nothing",
     BASE + [E3, NB3S, T], with_target(rows_over()), {"prop": (("k3", "n3"), ("t1",)), "ans3": (("k3", "n3"), ("t1",))}),
    ("a key of two persons' rosters, removed from one: owed the removal, not the other roster's rows",
     BASE + [E3, T, KP.add("b3", "T", "k3", ("t1",), ("T",))], with_target(rows_over()),
     {"prop": (("k3", "n3"), ("t1",)), "post": ((), ("k3",))}),
    ("an evicted genesis key: its person has no live key, the proposal still reaches it",
     BASE + [KP.evict("eg", "S", "k1", ("k2", "k3"), ("a3",))],
     [dict(r, removal_target="k1") if r["id"] == "prop" else r for r in with_target(rows_over(), "k1")],
     {"prop": (("k1",), ())}),
    ("a held row of the removal that is placed nowhere (a window row at the commons) gives the row that names it nothing: "
     "an objection naming only it is not owed to the removed key or its node", BASE + [E3],
     with_target(rows_over()) + [row("uw", "window:held", "federation", signer="k1", names=["prop"]),
                                 row("ans_u", "objection:raised", "self", signer="k1", names=["uw"])],
     {"prop": (("k3", "n3"), ()), "ans_u": ((), ("k3", "n3"))}),
    ("a stranger's proposal naming n3 (the victim's node): n3 is owed those rows, the stranger gains nothing of the "
     "victim's", BASE + [E3, T],
     [row("sp", "identity:occurrence_revocation", "self", signer="t1", kind="unseat", obj="T", to=("n3",),
          removal_target="n3"),
      row("sh", "window:held", "self", signer="t1", names=["sp"]),
      row("vpost", "chat:general", "self", signer="k1"),
      row("vprop", "identity:occurrence_revocation", "self", signer="k1", kind="unseat", obj="S", to=("k3",))],
     {"sp": (("n3", "t1"), ("k1",)), "sh": (("n3", "t1"), ("k1", "k3")), "vpost": ((), ("t1",)),
      "vprop": ((), ("t1",))}),
]

# a stranger's row that only names the proposal (a chat reply) is owed nothing; a proposal of another family is none
FAMILY_CASES = [
    ("a removal named by a row of another family: the key it names is owed nothing there", BASE + [E3],
     [dict(r, family="chat:general") if r["id"] == "prop" else r for r in with_target(rows_over())],
     {"prop": ((), ("k3", "n3")), "ans3": ((), ("n3",))}),
]


def check_cases(mut=()):
    problems = []
    AU.MUT.clear(); AU.MUT.update(m for m in mut if m.startswith("owed"))
    ST.MUT.clear(); ST.MUT.update(m for m in mut if not m.startswith("owed"))
    try:
        for name, seat_rows, arows, want in CASES + FAMILY_CASES:
            got = answer(seat_rows, arows)
            for i, (inc, exc) in want.items():
                aud = got[i][0]
                aud = set(PEOPLE) | set(aud) if aud == "everyone" else set(aud)
                for k in inc:
                    if k not in aud:
                        problems.append("%s: %s must be owed %s, audience %s" % (name, i, k, sorted(aud)))
                for k in exc:
                    if k in aud:
                        problems.append("%s: %s must not be owed %s, audience %s" % (name, i, k, sorted(aud)))
    finally:
        AU.MUT.clear(); ST.MUT.clear()
    return problems


def causal_orders(rows, n=12, seed=7):
    """Arrival orders of seat rows: each a topological order of the rows by what they name."""
    rnd = random.Random(seed)
    ids = {r["id"] for r in rows}
    out = []
    for _ in range(n):
        left, got = list(rows), []
        while left:
            ready = [r for r in left if all(x in {g["id"] for g in got} or x not in ids for x in r.get("names", ()))]
            r = rnd.choice(ready)
            got.append(r); left.remove(r)
        out.append(got)
    return out


ORDER_WORLDS = [
    ("sold", BASE + [E3, WD3L, NB3T]),
    ("withdrawn", BASE + [E3, WD3, NB3U]),
    ("plain", BASE + [E3, NBX, NB3S, T]),
]


def check_orders(mut=()):
    """The nodes a person is owed grow as bindings arrive, except by the different-owner exclusion; every order ends at the
    batch answer. For every prefix of an order and the nodes at the next prefix: a node dropped is a node that has a live
    owner who is no key of the person."""
    problems = []
    ST.MUT.clear(); ST.MUT.update(mut)
    try:
        for name, rows in ORDER_WORLDS:
            batch = ST.nodes_ever_of(world(rows), "k1")
            for order in causal_orders(rows):
                prev = frozenset()
                for n in range(1, len(order) + 1):
                    S = world(order[:n])
                    cur = ST.nodes_ever_of(S, "k1")
                    for dropped in prev - cur:
                        o = ST.live_owner(S, dropped)
                        keys = ST.person_keys_ever(S, "k1")
                        if o is None or o in keys:
                            problems.append("%s: node %s dropped at prefix %d with no different live owner" % (name, dropped, n))
                    prev = cur
                if prev != batch:
                    problems.append("%s: an order ends at %s, the batch at %s" % (name, sorted(prev), sorted(batch)))
    finally:
        ST.MUT.clear()
    return problems


# in a room: the proposal over a private room's voice roster is placed at the room, and the roster as it stands no longer
# holds the removed key; the key it names is owed it all the same. `roster` is the room's as it stands.
ROOM_ROSTER = {"r1": frozenset({"a", "b", "c"})}


ROOM_ROWS = [row("rp", "identity:occurrence_revocation", "community", signer="a", room="r1", kind="unseat", obj="S",
                 to=("d",), removal_target="d"),
             row("rh", "window:held", "community", signer="a", room="r1", names=["rp"]),
             row("ra", "objection:raised", "community", signer="d", room="r1", names=["rp"]),
             row("rl", "window:landed", "community", signer="b", room="r1", names=["rp", "rh"]),
             row("rw", "chat:general", "community", signer="d", room="r1", names=["ra"], kind="withdraw"),
             row("rc", "chat:general", "community", signer="a", room="r1")]


def room_answers(extra_keys=()):
    roster = lambda room: ROOM_ROSTER.get(room, frozenset())
    rows = ROOM_ROWS
    person = AU.persons_over(world(BASE))
    return AU.audiences(rows, roster, person, CA.joins_of({"at_head": {"rp": frozenset({"a", "b", "c", "d"})}}),
                        lambda p: frozenset(extra_keys))


def check_room(mut=()):
    problems = []
    AU.MUT.clear(); AU.MUT.update(m for m in mut if m.startswith("owed"))
    try:
        out = room_answers(("dn",))
        want = {"rp": (("a", "b", "c", "d", "dn"), ()), "rh": (("d", "dn"), ()), "ra": (("a", "b", "c", "d", "dn"), ()),
                "rl": (("d", "dn"), ()), "rw": (("a", "b", "c", "d", "dn"), ()),
                "rc": ((), ("d", "dn"))}
        for i, (inc, exc) in want.items():
            if out[i][0] != "placed":
                problems.append("room: %s is %s" % (i, out[i]))
                continue
            aud = out[i][2]
            for k in inc:
                if k not in aud:
                    problems.append("room: %s must be owed %s, audience %s" % (i, k, sorted(aud)))
            for k in exc:
                if k in aud:
                    problems.append("room: %s must not be owed %s" % (i, k))
    finally:
        AU.MUT.clear()
    return problems


# the revocation of a room key once that key has left the roster: placed at the room, its `named` key read against the
# members at the row's OWN head (at_head), never the roster as it stands. A revocation whose head still holds the key passes
# (the key's removal came later); one whose head is after the removal does not, unless the key signs it (the producer is
# outside the check)
NAMED_WITHIN = [
    ("a revocation of room key d read at a head that still seats d: placed", "a", ["a", "b", "c", "d"], "placed"),
    ("the same read at a head after d was removed: refused, the key it names is off the roster there", "a",
     ["a", "b", "c"], ("refused", "named_outside_audience")),
    ("signed by d itself, at a head after its removal: placed (the producer is not held to it)", "d", ["a", "b", "c"],
     "placed"),
]


def check_named_within():
    problems = []
    roster = lambda room: ROOM_ROSTER.get(room, frozenset())
    person = AU.persons_over(world(BASE))
    for name, signer, head, want in NAMED_WITHIN:
        r = row("kr", "key:revocation", "community", signer=signer, named=["d"])
        r["key_room"] = ["room", "r1"]
        out = AU.audiences([r], roster, person, CA.joins_of({"at_head": {"kr": frozenset(head)}}))["kr"]
        got = "placed" if out[0] == "placed" else out
        if got != want:
            problems.append("named_within: %s: got %s, want %s" % (name, got, want))
    return problems


# A WITHDRAWAL GOES WHERE ITS TARGET WENT (CC 2.4.1.1; issue #181): a request in a private room to take key d off a voice's list names d and was placed
# while d was a member at its head; its withdrawal may name d too (what its target names, as the target was placed), whether d left the roster by
# another request before or after the withdrawal, and it is owed to everyone the request is owed to, d and its node among them. The roster as it
# stands is {a, b, c}; `heads` is the members at each row's own head. Each world is read in every arrival order of its rows.
R1NOW = {"r1": frozenset({"a", "b", "c"})}
WREQ = row("rq", "identity:occurrence_revocation", "community", signer="a", room="r1", named=["d"], kind="unseat", obj="S", to=("d",), removal_target="d")
WREQ2 = row("rq2", "identity:occurrence_revocation", "community", signer="a", room="r1", named=["x"], kind="unseat", obj="S", to=("x",), removal_target="x")
WANS = row("wa", "objection:raised", "community", signer="d", room="r1", names=["rq"], named=["d"])
AD = ("a", "b", "c", "d", "dn")           # the request's audience: the roster, the key it names and its node
H4, H3 = ["a", "b", "c", "d"], ["a", "b", "c"]


def wd(i, names, named, signer="a"):
    return row(i, "chat:general", "community", signer=signer, room="r1", names=names, named=named, kind="withdraw")


# (name, rows, {row id: its head's members}, {row id: the answer: its audience, or ("refused", token)})
WITHDRAWAL_CASES = [
    ("the withdrawal of the request, its head still holding d (d leaves by another request later): placed, owed to d and its node",
     [WREQ, wd("w", ["rq"], ["d"])], {"rq": H4, "w": H4}, {"rq": AD, "w": AD}),
    ("the same, its head after d left by another request: placed all the same, owed to d and its node (the fault)",
     [WREQ, wd("w", ["rq"], ["d"])], {"rq": H4, "w": H3}, {"rq": AD, "w": AD}),
    ("a reader that fetches the history later sees the roster without d and the withdrawal's head without d: the same",
     [WREQ, wd("w", ["rq"], ["d"], signer="b")], {"rq": H4, "w": H3}, {"w": AD}),
    ("the withdrawal names a key its target does not name, and that is off the roster at its head: refused",
     [WREQ, wd("w", ["rq"], ["d", "e"])], {"rq": H4, "w": H3}, {"rq": AD, "w": ("refused", "named_outside_audience")}),
    ("a withdrawal of the request that names nothing: placed, owed to d and its node too",
     [WREQ, wd("w", ["rq"], [])], {"rq": H4, "w": H3}, {"w": AD}),
    ("the withdrawal of an answer over the request, unchanged where it names nothing: owed to all the request is owed to",
     [WREQ, WANS, wd("w", ["wa"], [])], {"rq": H4, "wa": H4, "w": H3}, {"w": AD}),
    ("the withdrawal of an answer that names d, d off the roster at its head: what the answer names, placed",
     [WREQ, WANS, wd("w", ["wa"], ["d"])], {"rq": H4, "wa": H4, "w": H3}, {"w": AD}),
    ("a target that was itself refused: the withdrawal names nothing of it, and nothing is owed (refused)",
     [WREQ2, wd("w", ["rq2"], ["x"])], {"rq2": H3, "w": H3}, {"rq2": ("refused", "named_outside_audience"), "w": ("refused", "named_outside_audience")}),
    ("a row that is no withdrawal, naming the request and d after d left: refused",
     [WREQ, row("rx", "chat:general", "community", signer="a", room="r1", names=["rq"], named=["d"])], {"rq": H4, "rx": H3},
     {"rx": ("refused", "named_outside_audience")}),
    ("a withdrawal of a row held nowhere names nothing: refused",
     [wd("w", ["gone"], ["d"])], {"w": H3}, {"w": ("refused", "named_outside_audience")}),
]


def withdrawal_answers(rows, heads):
    roster = lambda room: R1NOW.get(room, frozenset())
    person = AU.persons_over(world(BASE))
    out = AU.audiences(rows, roster, person, CA.joins_of({"at_head": {k: frozenset(v) for k, v in heads.items()}}), lambda p: frozenset(("dn",)))
    return {i: (tuple(sorted(a[2])) if a[0] == "placed" else (a[0], a[1])) for i, a in out.items()}


def check_withdrawals(mut=()):
    problems = []
    AU.MUT.clear(); AU.MUT.update(m for m in mut if m.startswith(("owed", "withdrawal")))
    try:
        for name, rows, heads, want in WITHDRAWAL_CASES:
            for order in itertools.permutations(rows) if len(rows) <= 3 else [rows, rows[::-1]]:
                got = withdrawal_answers(list(order), heads)
                for i, w in want.items():
                    if got.get(i) != (tuple(sorted(w)) if not isinstance(w, tuple) or w[0] != "refused" else w):
                        problems.append("%s: %s got %s, want %s (order %s)" % (name, i, got.get(i), w, [r["id"] for r in order]))
                        break
    finally:
        AU.MUT.clear()
    return problems


WITHDRAWAL_PLANTS = ["withdrawal_names_unread", "withdrawal_names_any", "withdrawal_target_refused_read", "withdrawal_names_of_any_row",
                     "owed_request_withdrawal_unread"]


PLANTS = [
    ("owed_unread", "cases"), ("owed_target_unread", "cases"), ("owed_window_unread", "cases"),
    ("owed_answers_unread", "cases"), ("owed_withdrawals_unread", "cases"), ("owed_answers_extras_only", "cases"),
    ("owed_any_row", "cases"), ("owed_any_family", "cases"), ("owed_unplaced", "cases"),
    ("nodes_ever_live_only", "cases"),  ("nodes_ever_sold_kept", "cases"),
    ("person_keys_ever_live_only", "cases"),
]

# ---- the keys a person ever had, read by a list that removed a key it never had (issue 222): the removal is no end of the key, so the addition after it stands ----------------
L2 = [KP.found("S", "k1"), KP.add("a2", "S", "k2", ("k1",), ("S",))]
X4 = KP.evict("x4", "S", "k4", ("k1", "k2"), ("a2",))                           # the list removes k4, which it never had
A4 = KP.add("a4", "S", "k4", ("k1", "k2"), ("x4",))                             # and adds it, naming that removal as its head
EVER222 = [
    ("222 a: a removal of a key the list never had, and its addition after: k4 is one of k1's keys", L2 + [X4, A4], "k1", "k4", True),
    ("222 b: the removal and no addition: not one", L2 + [X4], "k1", "k4", False),
    ("222 c: the list had k4, removed it, and added it again: one", L2 + [KP.add("h1", "S", "k4", ("k1", "k2"), ("a2",)),
        KP.evict("h2", "S", "k4", ("k1", "k2"), ("h1",)), KP.add("h3", "S", "k4", ("k1", "k2"), ("h2",))], "k1", "k4", True),
    ("222 d: the removal and the addition beside each other: one", L2 + [X4, KP.add("a4", "S", "k4", ("k1", "k2"), ("a2",))], "k1", "k4", True),
]


def check_ever(mut=()):
    out = []
    saved = set(ST.MUT)
    AU.MUT.clear(); AU.MUT.update(mut)
    ST.MUT.update(mut)
    try:
        for name, rows, person, key, want in EVER222:
            S = world(rows)
            if (key in ST.person_keys_ever(S, person)) != want: out.append("%s: person_keys_ever is %s" % (name, not want))
    finally:
        AU.MUT.clear(); ST.MUT.clear(); ST.MUT.update(saved)
    return out


def problems():
    bad = check_cases() + check_orders() + check_room() + check_named_within() + check_withdrawals() + check_ever()
    caught = 0
    for m, where in PLANTS:
        got = check_cases((m,)) + check_orders((m,) if not m.startswith("owed") else ()) + check_room((m,)) + check_ever((m,))
        if got:
            caught += 1
        else:
            bad.append("planted break %s is not caught" % m)
    for m in WITHDRAWAL_PLANTS:
        if check_withdrawals((m,)):
            caught += 1
        else:
            bad.append("planted break %s is not caught" % m)
    return bad, caught


def fixture(with_refs):
    """The cases for the crate (tests/removal_audience.rs): each case's seat rows (as references), its audience rows, the
    answer of every row (audience, and the peers of PEOPLE that receive it), and person_keys_ever / nodes_ever_of for the
    two persons the cases found; and the room case."""
    cases = []
    for name, seat_rows, arows, _ in CASES + FAMILY_CASES:
        refs = {}
        S = world(seat_rows)
        ever = {p: {"keys": sorted(ST.person_keys_ever(S, p)), "nodes": sorted(ST.nodes_ever_of(S, p))}
                for p in ("k1", "t1")}
        cases.append({"name": name, "rows": with_refs(seat_rows, refs), "refs": refs, "arows": arows, "ever": ever,
                      "people": list(PEOPLE),
                      "answers": {i: [a, list(r)] for i, (a, r) in answer(seat_rows, arows).items()
                                  if a not in ("refused", "undecided")}})         # (a row placed nowhere has no audience to compare)
    for name, rows, person, key, _ in EVER222:     # the keys a person ever had (issue 222); no audience rows
        refs = {}
        S = world(rows)
        ever = {p: {"keys": sorted(ST.person_keys_ever(S, p)), "nodes": sorted(ST.nodes_ever_of(S, p))} for p in ("k1", "t1")}
        cases.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "arows": [], "ever": ever, "people": list(PEOPLE), "answers": {}})
    out = room_answers(("dn",))
    room = {"roster": {k: sorted(v) for k, v in ROOM_ROSTER.items()}, "extra": ["dn"],
            "arows": ROOM_ROWS, "at_head": {"rp": ["a", "b", "c", "d"]},
            "answers": {i: sorted(a[2]) for i, a in out.items() if a[0] == "placed"}}
    withdrawals = [{"name": name, "arows": rows, "roster": {k: sorted(v) for k, v in R1NOW.items()}, "extra": ["dn"], "at_head": heads,
                    "answers": {i: (list(a) if a and a[0] == "refused" else list(a)) for i, a in withdrawal_answers(rows, heads).items()}}
                   for name, rows, heads, _ in WITHDRAWAL_CASES]
    return {"cases": cases, "room": room, "withdrawals": withdrawals}


def report():
    """What the audiences and receives answer today (owed_unread) and now, before and after the landing."""
    for label, mut in (("TODAY (rule off)", ("owed_unread",)), ("NOW", ())):
        AU.MUT.clear(); AU.MUT.update(mut)
        print("==", label)
        for name, seat_rows, arows, _ in CASES[:2] + CASES[7:9]:
            print("  --", name)
            for i, (aud, rec) in answer(seat_rows, arows).items():
                if i in ("prop", "held", "landed", "ans3", "wd", "post"):
                    print("     %-7s audience %-32s received by %s" % (i, aud, list(rec)))
    AU.MUT.clear()
    print("== the proposal's row naming its target (named=[k3]), today, after the landing")
    AU.MUT.add("owed_unread")
    arows = [dict(r, named=["k3"]) if r["id"] == "prop" else r for r in with_target(rows_over())]
    for i, (aud, rec) in answer(BASE + [E3], arows).items():
        print("     %-7s audience %-32s received by %s" % (i, aud, list(rec)))
    AU.MUT.clear()
    print("== named_within, a revocation of a room key after it left the roster")
    for name, signer, head, want in NAMED_WITHIN:
        print("  ", name, "->", want)


def main():
    if "--report" in sys.argv:
        report(); return 0
    bad, caught = problems()
    for b in bad:
        print(b)
    print("RESULT: %s: %d cases, %d orders worlds, %d of %d planted breaks caught" % (
        "ok" if not bad else "%d problems" % len(bad), len(CASES) + len(FAMILY_CASES) + len(WITHDRAWAL_CASES), len(ORDER_WORLDS), caught, len(PLANTS) + len(WITHDRAWAL_PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
