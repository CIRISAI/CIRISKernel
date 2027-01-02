#!/usr/bin/env python3
"""check_worlds.py: every small world of one room with one agent's key, and the sentences that must hold in each (KEY_IN_ROOM.md section 8).

Part 3 of "When the scenes are enough" (ROADMAP.md). The cases of check_key_in_room.py are written by hand; here nobody chooses the worlds.

THE ROOM. g is private and has three persons p1, p2, p3, founded by all three; p1 and p2 hold `moderate`. The agent's key is A. p1 has a list of keys with a
second device d1. The START varies: A is on p1's list (by a row that names no record of A), or on no list. A's own record, which says that it is an agent, is held in
every world and named by no row.

THE EVENTS, each one row (the lift also has the two objections that carry it):
    ea    the room's count (p2, p3) admits A as an agent, with A's own signature      en    the same admission without A's consent
    em    the room's count admits A as a member                              res   A resigns
    wdr   A withdraws the offer that seats it                                xag   the room's count removes A's agent seat
    lone  p2 alone removes A's agent seat                                    lift  the members' lift of that lone removal
    p1r   p1 resigns                                                         d1r   d1 resigns for p1
    eva   p1's list evicts A                                                 adda  p1's list adds A

A WORLD is a start and a set of at most N events together with every way their pasts can stand to each other: each row's past is a choice of earlier rows,
closed downwards. Worlds are made by construction and kept once each (an event set with its pasts, not an order). A row's `head` is not guessed: it is the
newest counted roster changes the model itself reads in that row's past (Seats.tips of the world made of that past alone), so a head never names a row that
did not conclude. A row that is one key's own (A's resignation or withdrawal, p1's and d1's, p2's lone removal) states its author, who its signer signs as in
that past, as it does on the wire. Left out of the worlds, and counted in the report: a withdrawal whose past does not hold the admission it withdraws, and a lift whose past
does not hold the removal it lifts (they name a row they do not hold).

Every sub-world of a world (its past at any row) is itself a world of at most N events, so reading every world reads every row's past; a row whose past is the
whole set is the probe. In each world the model is asked: who speaks for whom (rep_of, room g), the base of a count over members, whether a probe admission
signed by each set of the five keys would conclude (the probe rows are appended, one row each, and read), who holds which seat, the machine seats, and the
leaves of the call group with one vouch per key (A has two: its own, and one as p1's device).

THE SENTENCES (CIRISConstitution#335; each is a comparison of two readings, not a table of answers):
    1  a key the room has seated as a machine adds no voice to any probe: signatures with it conclude as without it
    2  no seating (ea) and no end (res, wdr, xag, lone) of a machine's seat moves the base: the world with and without it
    3  no end of a machine's seat changes what a set of signatures gives a voice (the probes, and who speaks for whom)
    4  a key that holds a machine's seat is a leaf of the call group, whoever lists it
    5  no key is a leaf but a key of a person seated as a person, or a key that holds a machine's seat
    6  a key whose machine's seat has ended is no leaf
    7  the end of a machine's seat takes leaves from that key and from no other
    8  a seat placed without the key's consent (en) changes nothing: the world with and without it reads alike
    9  no add to a person's list and no eviction from one (adda, eva) gives or takes a machine's seat
    10 no end of a person's seat (p1r, d1r) ends a machine's seat
    11 (a further key of a seated agent adds no voice): NOT BUILT in this model; left out.
Two more, on what a removal from a person's list of keys (eva) leaves alone (R3a of PERSONS_AND_DEVICES.md; CC 2.6.1.7, CC 2.4.1.1):
    12 a member's seat that the room gave A while p1's list named it, or before, stays p1's: the removal moves no base, A casts no vote for it in a row that knows
       of the removal, and A's own leaving after it ends no seat
    13 a list that never had A removes nothing: the world with and without that removal reads alike
One more, on the reading of a count that one person's key alone met (R3d of PERSONS_AND_DEVICES.md; CC 2.6.1.7; issue #226):
    14 no row of these worlds is read as a single act: a count is the room's three persons, or a moderator's lone removal of an agent (its own end rule), so no end
       of a key of a list (eva takes A off p1's, d1r and p1r end seats) is the one voice of a count, and `Seats.single` is empty in every world; a row that is in it is
       a counted row of exactly one person's voices and is also in `Seats.stale`
THE ONE EXCEPTION of sentences 2 and 3: a later admission of the same key is not counted over the author (p2) of a lone removal in force. A comparison
where a concluded lone removal, with no lift, is in the past of an admission (ea or em) of A is read as equal apart from p2 in the base, and its probes are
not compared; the report counts those comparisons.
"Without" is the same world with the event taken out, and what names it taken out with it (a withdrawal of the admission, a lift of the removal).
A comparison is made only LIKE FOR LIKE: every other event concludes, and stands on the room's line, in both worlds as it did. A count that lost a person's
voice, an admission that an earlier leaving now refuses, or a change built on one that a removal beside it cut (it falls with it, CC 2.7.8, whoever it is
about) is the difference of that event and not of the one asked about; the report counts those left out. Sentence 8 is asked of an
admission with no consent of A anywhere in its past (after A's own admission it is a second seat row of a seated key, which the model lets conclude).
A head is the frontier of the concluded roster changes in the row's past, cut ones too (a row that names two concurrent changes says it has seen both).

    python3 -I -B check_worlds.py [N] [--part=k/m]      exit 1 on any difference or any planted break not caught
"""
import itertools
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import check_room_keys as CR  # noqa: E402
import seat as ST  # noqa: E402
import mls as M  # noqa: E402
import window as WN  # noqa: E402
CK = ST.CK
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test who signs; the lock has its own checks

N_DEFAULT = 3
EVENTS = ("ea", "en", "em", "res", "wdr", "xag", "lone", "lift", "p1r", "d1r", "eva", "adda")
NEEDS = {"wdr": "ea", "lift": "lone"}          # an event that names a row of another
KEYS = ("p1", "p2", "p3", "A", "d1")
PERSONS = ("p1", "p2", "p3", "A")
ENDS = ("res", "wdr", "xag", "lone")
# what is taken out with an event, of the events that have it in their past: a seating takes out every act on that seat (without it A's resignation is a
# device's, so it is no act on it), a removal its lift. An event beside it is read by the list as it was, and stays.
DEPENDENTS_OF = {"ea": {"wdr", "res", "xag", "lone", "lift"}, "lone": {"lift"}}
# The sets of signatures a probe admission is signed by. Each is a read of its own, and they are the cost of a world, so they are few: the pairs
# (X, X with A) for the two sets of the others that differ most (one voice short of a majority, and a majority of the persons).
SUBSETS = [("p2",), ("p2", "A"), ("p2", "p3"), ("p2", "p3", "A")]
PAIRS = [(("p2",), ("p2", "A")), (("p2", "p3"), ("p2", "p3", "A"))]
QUESTIONS_PER_WORLD = len(KEYS) + 1 + len(SUBSETS) + 3 + 1 + 1


# ---- the worlds -------------------------------------------------------------------------------------------------------------------------------
def posets(events):
    """Every way the pasts of `events` (each once) can stand, as a set of tuples ((event, sorted past), ...): each event's past a downward-closed choice of
    others, and the relation acyclic. Built over every order of the events, kept once."""
    out = set()
    for order in itertools.permutations(events):
        def go(i, past):
            if i == len(order):
                out.add(tuple(sorted((e, tuple(sorted(p))) for e, p in past.items())))
                return
            before = order[:i]
            for r in range(len(before) + 1):
                for pick in itertools.combinations(before, r):
                    s = set(pick)
                    if all(past[x] <= s for x in pick):
                        past[order[i]] = frozenset(s)
                        go(i + 1, past)
                        del past[order[i]]
        go(0, {})
    return out


def holds_needs(po):
    d = dict(po)
    return all(NEEDS[e] in d[e] for e in d if e in NEEDS)


def worlds(n):
    """(worlds, left_out): every (start, poset) up to n events, smallest first, and how many were left out by the two naming rules."""
    got, left = [], 0
    for size in range(n + 1):
        for ev in itertools.combinations(EVENTS, size):
            for po in sorted(posets(ev)):
                if holds_needs(po): got.append(po)
                else: left += 1
    return got, left


def restrict(po, keep):
    keep = set(keep)
    return tuple((e, tuple(x for x in p if x in keep)) for e, p in po if e in keep)


def closure(po, e):
    d = dict(po)
    return set(d[e])


def without(po, e):
    """The world with event e taken out, and what names it taken out with it; the order of the others is what it was."""
    d = dict(po)
    gone = {e}
    while True:
        more = {y for g in gone for y in DEPENDENTS_OF.get(g, ()) if y in d and g in d[y]} - gone
        if not more: break
        gone |= more
    return restrict(po, {x for x, _ in po} - gone)


# ---- the rows ---------------------------------------------------------------------------------------------------------------------------------
def add_to_list(i, k, signers, heads):
    return ST.offer(i, signers[0], k, "self", "Sp", "group", tuple(heads), head=tuple(heads), policy="self_roster_add", counted="self",
                    cosigners=tuple(signers[1:]) + (k,))


G = ST.found("g", "p1", ("p1", "p2", "p3"), {"moderate": ("p1", "p2")}, cosigners=("p2", "p3"), membership="private")
SP = ST.offer("Sp", "p1", ("p1",), "self", "@", "self")
AD1 = add_to_list("ad1", "d1", ("p1",), ("Sp",))
AA = add_to_list("aA", "A", ("p1", "d1"), ("ad1",))
RA = ST.offer("rA", "A", "A", "registered", "A", "self", identity=("agent",))      # A's own record, held and named by no row: no reader counts a row whose signer's record it lacks


def base_rows(start):
    return [G, SP, AD1, RA] + ([AA] if start else [])


def list_ids(start):
    return ("Sp", "ad1") + (("aA",) if start else ())


SINGLE = ("res", "wdr", "lone", "p1r", "d1r")      # the events that are one key's own row: on the wire each states its author (`iss`, a resignation's `member`)


def event_rows(start, ev, past_evs, heads, lheads, rep):
    """The rows of event `ev`, whose past holds the events `past_evs`; `heads`: the room's counted roster changes there, `lheads`: p1's list's. `rep`: who each
    key signs as in that past. A row of one key's own states it, as every such row does on the wire: so a list that names the key beside the row, and
    arrives later, makes the row nobody else's."""
    rows = event_rows_(start, ev, past_evs, heads, lheads)
    return [dict(r, author=rep.get(r["signer"]) or r["signer"]) for r in rows] if ev in SINGLE else rows


def event_rows_(start, ev, past_evs, heads, lheads):
    i = "e_" + ev
    nm = tuple("e_" + x for x in sorted(past_evs)) + tuple("e_lift_o%d" % n for n in (1, 3) if "lift" in past_evs) + list_ids(start)
    nm = nm + tuple(heads)

    def named(r): return dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + nm)))
    if ev == "ea": return [named(CR.admit(i, "A", ("p2", "p3"), heads, "agent"))]
    if ev == "en": return [named(CR.admit(i, "A", ("p2", "p3"), heads, "agent", joiner=False))]
    if ev == "em": return [named(CR.admit(i, "A", ("p2", "p3"), heads, "member"))]
    if ev == "res": return [named(ST.resignation(i, "A", "g", tuple(heads)))]
    if ev == "p1r": return [named(ST.resignation(i, "p1", "g", tuple(heads)))]
    if ev == "d1r": return [named(ST.resignation(i, "d1", "g", tuple(heads)))]
    if ev == "wdr": return [named(ST.withdraw(i, "A", "e_ea"))]
    if ev == "xag": return [named(CR.remove(i, "A", ("p2", "p3"), heads, "agent"))]
    if ev == "lone": return [named(CR.lone(i, "p2", "A", heads))]
    if ev == "lift":
        os_ = [named(WN.answer("e_lift_o%d" % n, "p%d" % n, "e_lone", "object", ("e_lone",))) for n in (1, 3)]
        return os_ + [named(CR.lift(i, "p3", "A", "e_lone", heads, ("e_lift_o1", "e_lift_o3")))]
    if ev == "adda": return [named(add_to_list(i, "A", ("p1", "d1"), lheads))]
    if ev == "eva":
        return [named(ST.unseat(i, "p1", "A", "self", "Sp", "group", tuple(lheads), head=tuple(lheads), policy="self_roster_evict", counted="self",
                                cosigners=("d1",)))]
    raise KeyError(ev)


# ---- the readings -----------------------------------------------------------------------------------------------------------------------------
class Reading:
    """What the model answers in one world: kept as plain values."""
    __slots__ = ("rep", "base", "hold", "machines", "out", "leaves", "c", "pk", "seated_persons", "tips", "ltips", "rows", "errors", "recursed", "links", "stands", "single", "single_stale")


CORE = {}           # (start, poset) -> Reading without probes (rows, tips and the seat answers)
FULL = {}           # (start, poset) -> Reading with the probes and the leaves


def clear():
    CORE.clear(); FULL.clear()


def all_rows(start, po):
    """The rows of a world; each event's heads are read from the counted past it has (the world made of that past alone)."""
    rows = list(base_rows(start))
    d = dict(po)
    for ev in sorted(d, key=lambda e: (len(d[e]), e)):
        sub = restrict(po, d[ev])
        c = core(start, sub)
        rows += event_rows(start, ev, d[ev], tuple(sorted(c.tips)), tuple(sorted(c.ltips)), c.rep)
    return rows


def tips_of(S, obj):
    """The newest counted roster changes of room `obj` that the world holds: the frontier of the concluded offers and removals over it, the founding row
    among them. (Not Seats.tips, which leaves out a change a concurrent removal cut: a row that names both says what it has seen.)"""
    acts = [r for r in S.Cs if r["kind"] in ("offer", "unseat") and r.get("obj") == obj and (r.get("conf") == "group" or r["id"] == obj)]
    return frozenset(r["id"] for r in CK.frontier(S, acts))


def core(start, po):
    key = (start, po)
    if key in CORE: return CORE[key]
    rows = all_rows(start, po)
    ST.forget_memos()
    kept = CK.kept(list(rows))
    S1 = CK.concluded(kept, CR.RULE)                     # (concluded_linked, in its two passes: the links it reads are kept for the probes)
    links = ST.links_of(S1)
    S = CK.concluded(kept, ST.linked_rule(CR.RULE, links))
    Q = ST.Seats(S)
    R = Reading()
    R.links = links
    R.rows = rows
    R.tips, R.ltips = tips_of(S, "g"), tips_of(S, "Sp")
    P = list(S.Cs)
    R.rep = {k: ST.rep_of(P, k, room="g") for k in KEYS}
    R.hold = {s: frozenset(Q.holders(s, "g")) for s in ("member", "agent", "moderate")}
    R.machines = frozenset(Q.roster_keys("g", True))
    past = lambda a, b: a in S.anc[b]
    # (the base is read as a counted row reads it: a head that the room's line holds void is no counted version there, CC 2.7.8, so the count is over the rest)
    # (where a head is void the count is over the rest: the room's own tips, the newest changes that stand, which take the place of a void head with the ones it was built on.
    # Where every head is void the row is itself built on a void change and reads as it stands: the probes' outcomes are the model's answer there)
    void_head = any(h in Q.stale for h in R.tips) and any(h not in Q.stale for h in R.tips)
    heads = tuple(sorted(t["id"] for t in Q.tips("g"))) if void_head else tuple(sorted(R.tips))
    ST._RVOID.append(frozenset(Q.stale) if void_head else frozenset())
    try:
        mem, vot = ST.count_base(P, past, "g", heads, "member")
        R.base = frozenset(ST.count_persons(P, "g", mem, frozenset(), vot)[0])
    finally:
        ST._RVOID.pop()
    # (concluded, and standing on the room's line: a change built on one that was cut beside it is void, whatever it says)
    R.c = {e: bool(S.C.get("e_" + e)) for e, _ in po}
    R.stands = {e: R.c[e] and "e_" + e not in Q.stale for e, _ in po}
    R.single = frozenset(Q.single)
    R.single_stale = frozenset(x for x in Q.single if x in Q.stale)
    R.pk = {p: frozenset(ST.person_keys(S, p)) for p in PERSONS}
    R.seated_persons = frozenset(ST.as_persons(R.hold["member"], P, "g", room="g"))
    R.out = R.leaves = R.errors = None
    CORE[key] = R
    return R


def probe_rows(start, po, R):
    """The probe admissions (one row each, of a fresh key, signed by a set of keys), the vouches and the note that reads the call group."""
    heads = tuple(sorted(R.tips))
    names = tuple(q["id"] for q in R.rows) + heads
    rows = []
    for X in SUBSETS:
        r = CR.admit("pr_" + "_".join(X), "y_" + "_".join(X), X, heads)
        rows.append(dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + names))))
    vs = [("vA_own", "A", "A"), ("vA_list", "A", "p1"), ("v_p1", "p1", "p1"), ("v_d1", "d1", "p1"), ("v_p2", "p2", "p2"), ("v_p3", "p3", "p3")]
    for vid, dev, mem in vs: rows.append(M.vouch(vid, dev, mem, "g", 0, 10))
    rows.append(CK.row("nn", "note", "a", names + tuple(v[0] for v in vs), head=heads, asserted_at=5))
    return rows


def linked_read(R, more):
    """The world's rows and `more`, concluded in one pass with the device links the world itself holds (they do not depend on the probes, the vouches or the note)."""
    return CK.concluded(CK.kept(list(R.rows) + list(more)), ST.linked_rule(CR.RULE, R.links))


def read_probes(R):
    """(outcomes, leaves, recursion): the probes read together with the call group's vouches and note. Where the model recurses without end on that
    (see the report: three or more concurrent admissions after a lone removal in force), the probes are read two at a time, and the flag is set."""
    pr = probe_rows(None, None, R)
    probes, rest = pr[:len(SUBSETS)], pr[len(SUBSETS):]
    out, flag = {}, False
    try:
        ST.forget_memos()
        S = linked_read(R, pr)
        out = {X: bool(S.C.get("pr_" + "_".join(X))) for X in SUBSETS}
    except RecursionError:
        flag = True
        for i in range(0, len(probes), 2):
            ST.forget_memos()
            S = linked_read(R, probes[i:i + 2])
            out.update({X: bool(S.C.get("pr_" + "_".join(X))) for X in SUBSETS if "pr_" + "_".join(X) in S.C})
        ST.forget_memos()
        S = linked_read(R, rest)
    return out, S, flag


def full(start, po):
    key = (start, po)
    if key in FULL: return FULL[key]
    R = core(start, po)
    R.out, S, R.recursed = read_probes(R)
    lv = M.members_at(S, "g", "nn")
    R.errors = None
    if isinstance(lv, tuple):
        R.errors = "the call group waits: %r" % (lv,)
        lv = []
    R.leaves = frozenset(lv)
    FULL[key] = R
    return R


def record(start, po, with_refs):
    """One world as the crate reads it (tests/worlds.rs): its rows with the probes, the vouches and the note, and what the model answers over all of them, concluded
    as a host concludes them (seat.concluded_linked): the rows that conclude, who holds which seat, the roster's two parts, and the leaves of the call group."""
    R = core(start, po)
    rows = list(R.rows) + probe_rows(start, po, R)
    ST.forget_memos()
    S = ST.concluded_linked(CK.kept(rows), CR.RULE)
    Q, refs = ST.Seats(S), {}
    return {"name": "%s; %s" % ("A is on p1's list" if start else "A is on no list", "; ".join("%s after %s" % (e, "+".join(p) or "-") for e, p in po) or "nothing"),
            "rows": with_refs(rows, refs), "refs": refs, "concluded": sorted(r["id"] for r in rows if S.C.get(r["id"])),
            "holders": {s: sorted(Q.holders(s, "g")) for s in ("member", "agent", "moderate")},
            "persons": sorted(Q.roster_keys("g", False)), "machines": sorted(Q.roster_keys("g", True)), "leaves": list(M.members_at(S, "g", "nn"))}


def fixture(with_refs, n=2, sample=150):
    """The fixture `worlds.json`: every world of up to `n` events in both starts, and `sample` of the worlds with one event more."""
    small = [(s, p) for s in (False, True) for p in worlds(n)[0]]
    more = [(s, p) for s in (False, True) for p in worlds(n + 1)[0] if len(p) == n + 1]
    # the hand worlds of four events ride along, so that the crate reads each (and a planted break of the crate is seen by one), but the first: the crate and the model
    # differ there, in what a probe signed by p2 and A concludes and in A's leaf (the crate reads A as seated as a machine where the model holds that seating void), a
    # difference of four events that the rows of up to three did not show. Open: WORLDS_FOUR_EVENTS.md
    hand = [(s, hand_world(t)) for s, t in HAND if (s, t) not in CRATE_OPEN]
    return {"cases": [record(s, p, with_refs) for s, p in small + random.Random(11).sample(more, min(sample, len(more))) + hand]}


# ---- the sentences ----------------------------------------------------------------------------------------------------------------------------
RECURSION = 99          # (no sentence: the model's own reading never ends)
STATS = {"exception": 0, "compared": 0, "alike": 0, "unlike": 0, "waiting": 0}


def exception_applies(po, R):
    """A concluded lone removal, with no lift, in the past of an admission of A (ea or em): the one exception of sentences 2 and 3."""
    d = dict(po)
    return any(e in d and "lone" in d[e] and "lift" not in d[e] and R.c.get("lone") for e in ("ea", "em"))


def alike(R, R2, po, po2):
    """The two worlds differ by the event taken out and nothing else: every other event concludes, and stands, as it did. Where it does not (a count that had the
    person's voice and now has not, an admission that an earlier leaving now refuses) the difference is that event's, not the one being asked about."""
    ok = all(R.c.get(e) == R2.c.get(e) and R.stands.get(e) == R2.stands.get(e) for e, _ in po2)
    STATS["alike" if ok else "unlike"] += 1
    return ok


def describe(start, po):
    lines = ["  start: A is %s" % ("on p1's list" if start else "on no list")]
    R = full(start, po)
    d = dict(po)
    for q in R.rows[len(base_rows(start)):]:
        lines.append("  row %-12s signer %-3s scope %-7s head %-14s past %s  concluded %s" % (
            q["id"], q["signer"], q.get("scope"), ",".join(q.get("head", ())), ",".join(x for x in q["names"] if x.startswith("e_")),
            R.c.get(q["id"][2:])))
    lines.append("  holders member %s agent %s; machine seats %s; base %s; leaves %s" % (
        sorted(R.hold["member"]), sorted(R.hold["agent"]), sorted(R.machines), sorted(R.base), sorted(R.leaves)))
    return "\n".join(lines)


def had(start, d):
    """p1's list had A before its removal in the world `d`, or beside it: a list ends nothing of a key that it never had."""
    return start or ("adda" in d and "eva" not in d["adda"])


def sentences(start, po):
    """[(number, what differs)] over one world: the sentences that fail in it."""
    R = full(start, po)
    d = dict(po)
    bad = []
    if R.errors: bad.append((0, R.errors))
    # 1 (a seating that does not stand on the room's line gave no seat: its head was cut by a concurrent removal, and a change built on it falls with it, CC 2.7.8)
    if R.stands.get("ea"):
        for X, Y in PAIRS:
            if R.out[X] != R.out[Y]: bad.append((1, "signed by %s: %s; with A: %s" % (X, R.out[X], R.out[Y])))
    # 2, 3, 7: the world without a seating or an end
    for e in ("ea",) + ENDS:
        # an end of a machine's seat is the end of a seat the room has given: the seating is in its past. (A's resignation with no seating is a device's, p1's.)
        if e not in d or not R.c.get("ea") or (e != "ea" and "ea" not in d[e]): continue
        po2 = without(po, e)
        R2 = full(start, po2)
        STATS["compared"] += 1
        if not alike(R, R2, po, po2): continue
        exc = exception_applies(po, R) or exception_applies(po2, R2)
        STATS["exception"] += exc
        b1, b2 = (R.base - {"p2"}, R2.base - {"p2"}) if exc else (R.base, R2.base)
        if b1 != b2: bad.append((2, "%s: base with %s, without %s" % (e, sorted(R.base), sorted(R2.base))))
        if e in ENDS:
            if R.rep != R2.rep and not exc: bad.append((3, "%s: who speaks for whom %s, without %s" % (e, R.rep, R2.rep)))
            if not exc:
                for X in SUBSETS:
                    if R.out[X] != R2.out[X]: bad.append((3, "%s: signed by %s: %s, without: %s" % (e, X, R.out[X], R2.out[X])))
            if not (R.leaves <= R2.leaves and R2.leaves - R.leaves <= {"A"}):
                bad.append((7, "%s: leaves %s, without %s" % (e, sorted(R.leaves), sorted(R2.leaves))))
    # 4
    if "A" in R.hold["agent"] and "A" not in R.leaves: bad.append((4, "A holds an agent's seat and is no leaf: %s" % sorted(R.leaves)))
    # 5
    for k in R.leaves:
        if k in R.hold["agent"] or k in R.machines: continue
        if any(p in R.seated_persons and k in R.pk.get(p, ()) for p in PERSONS): continue
        bad.append((5, "leaf %s is a key of no seated person and holds no machine's seat" % k))
    # 6
    if R.stands.get("ea") and "A" not in R.hold["agent"] and "A" in R.leaves: bad.append((6, "A's machine seat has ended and A is a leaf: %s" % sorted(R.leaves)))
    # 8
    if "en" in d and "ea" not in d["en"] and "em" not in d["en"]:
        po2 = without(po, "en")
        R2 = full(start, po2)
        for nm in ("rep", "base", "hold", "machines", "out", "leaves") if alike(R, R2, po, po2) else ():
            if getattr(R, nm) != getattr(R2, nm): bad.append((8, "%s: %r, without the admission: %r" % (nm, getattr(R, nm), getattr(R2, nm))))
    # 12: the seat was given with no removal in its past, and no list names A now (a later add would make it p1's again)
    if R.c.get("eva") and ("em" not in d or "eva" not in d["em"]) and had(start, d):
        po2 = without(po, "eva")
        R2 = full(start, po2)
        # (a leaving that A signed as p1's device, beside the removal, has lost its authority: p1 stays. That is the removal's reach over the act, R3, and no base moved)
        undone = "res" in d and "eva" not in d["res"] and "res" not in d["eva"] and any(q["id"] == "e_res" and q.get("author") == "p1" for q in R.rows)
        if not undone and alike(R, R2, po, po2) and R.base != R2.base: bad.append((12, "the removal moves the base: %s, without it %s" % (sorted(R.base), sorted(R2.base))))
        if R.rep["A"] == "A":
            for X, Y in PAIRS:
                if R.out[X] != R.out[Y]: bad.append((12, "the removed key votes: signed by %s: %s; with A: %s" % (X, R.out[X], R.out[Y])))
            # (WAITING, a question for the Constitution, WORLDS_FOUR_EVENTS.md: where p1's list adds A BESIDE A's own leaving and the member's seat names no list, whose is that seat
            # at the leaving: the key's own, which it leaves (the row's own past), or p1's, as "it was told later" (CC 4.5.4)? Those worlds are counted, not read)
            if "res" in d and "eva" in d["res"] and "ea" not in d and "adda" in d and "adda" not in d["res"]: STATS["waiting"] += 1
            elif "res" in d and "eva" in d["res"] and "ea" not in d:
                po3 = without(po, "res")
                R3 = full(start, po3)
                if alike(R, R3, po, po3) and R.hold["member"] != R3.hold["member"]:
                    bad.append((12, "the removed key's leaving ends a seat: %s, without it %s" % (sorted(R.hold["member"]), sorted(R3.hold["member"]))))
    # 14
    for x in sorted(R.single):
        bad.append((14, "%s is read as a single act (in stale: %s)" % (x, x in R.single_stale)))
    # 13
    if R.c.get("eva") and not had(start, d):
        po2 = without(po, "eva")
        R2 = full(start, po2)
        for nm in ("rep", "base", "hold", "machines", "out", "leaves") if alike(R, R2, po, po2) else ():
            if getattr(R, nm) != getattr(R2, nm): bad.append((13, "%s: %r, without the removal: %r" % (nm, getattr(R, nm), getattr(R2, nm))))
    # 9, 10
    for n, ev in ((9, "adda"), (9, "eva"), (10, "p1r"), (10, "d1r")):
        # (the objections of a lift count persons: one that has left no longer objects, so a lift is carried or not by that, and is no test of a seat)
        if ev in d and not (n == 10 and "lift" in d):
            po2 = without(po, ev)
            R2 = full(start, po2)
            if not alike(R, R2, po, po2): continue
            if R.hold["agent"] != R2.hold["agent"] or R.machines != R2.machines:
                bad.append((n, "%s: agent seats %s, machine seats %s; without: %s, %s" % (ev, sorted(R.hold["agent"]), sorted(R.machines), sorted(R2.hold["agent"]),
                                                                                       sorted(R2.machines))))
    return bad


def run(n, baseline=None, part=None):
    """Read every world of up to n events. Returns (the smallest failing world of each sentence, the number of worlds, the number left out, every
    (sentence, start, world) that fails). With a `baseline` (what fails with nothing planted) it stops at the first failure that is not in it."""
    ws, left = worlds(n)
    found, seen = {}, set()
    count = 0
    k, m = part or (0, 1)
    for start in (False, True):
        for i, po in enumerate(ws):
            if i % m != k: continue
            count += 1
            for s, why in sentences(start, po):
                seen.add((s, start, po))
                if baseline is not None:
                    if (s, start, po) not in baseline:
                        return {s: (start, po, why)}, count, left, seen
                elif s not in found:
                    found[s] = (start, po, why)
    return found, count, left, seen


# The smallest worlds of four events that failed a sentence before the mends of WORLDS_FOUR_EVENTS.md (the run of four events reads every one: 106,596 worlds, hours; these
# are read in every run, and with every planted break, so that a mend is held by a world and not only by the long run). (start, world as `event:past,past; ...`)
HAND = (
    (True, "ea:em,en,xag; em; en:em; xag"),                       # 1, 6: a seating built on a head a concurrent removal cut gave no seat
    (False, "ea; em; lone:ea,em; xag"),                           # 2: a lone removal built on a seating a concurrent removal cut is void: the count is over the rest (em, xag)
    (False, "adda; ea; em:ea; p1r:adda,ea"),                      # 2: a machine's seat in the past of p1's leaving is no seat of p1
    (False, "ea; en:ea; lone:ea; em:ea,en"),                      # 4, 2: the call group reads the room without a head its line holds void
    (False, "adda:em; em; p1r:em; xag:em,p1r"),                   # 5: a leaving in the heads' own past is read as the whole past reads it
    (True, "ea; eva:ea; res; xag:ea,res"),                        # 7, 2: the same, with the device's removal beside the leaving
)


CRATE_OPEN = set()       # (the world of sentences 1 and 6 was open until the crate read a void seating as the model does, CIRISConstitution#338)


def hand_world(s):
    """A world written as `ea:em,en; em; en:em` (each event with its past) in the form the generator makes."""
    out = []
    for part in s.split(";"):
        e, _, p = part.strip().partition(":")
        out.append((e.strip(), tuple(sorted(x.strip() for x in p.split(",") if x.strip()))))
    return tuple(sorted(out))


def hand(baseline=None):
    """The hand worlds read like the others. Returns the first sentence that fails in one that is not in `baseline` (or all of them, with none)."""
    found = {}
    for start, s in HAND:
        po = hand_world(s)
        for n, why in sentences(start, po):
            if baseline is None: found[(n, start, po)] = why
            elif (n, start, po) not in baseline: return {n: (start, po, why)}
    return found


def recursion_check():
    """The model's own reading (concluded_linked) of the smallest world where a lone removal is in force (A's admission, then p2's removal), with the probe
    admissions after it. Returns the world and a sentence if the reading never ends (RecursionError), else None. (The probes are then read with the links the
    world holds, in one pass, which does not recur: that is how every other world is read, and batch_check holds it equal to concluded_linked.)"""
    po = (("ea", ()), ("lone", ("ea",)))
    R = core(False, po)
    rows = list(R.rows) + probe_rows(None, None, R)[:len(SUBSETS)]
    ST.forget_memos()
    try:
        ST.concluded_linked(CK.kept(rows), CR.RULE)
    except RecursionError:
        return (False, po, "concluded_linked never ends on the world with %d concurrent admissions of fresh keys after the removal" % len(SUBSETS))
    return None


def batch_check(n, sample=40):
    """The probes are read together, in one world. Read alone, a probe must give the same answer: a sample of worlds."""
    ws, _ = worlds(n)
    rng = random.Random(7)
    diffs = checked = 0
    for start, po in rng.sample([(s, p) for s in (False, True) for p in ws if len(p) >= 2], sample):
        R = full(start, po)
        for X in rng.sample(SUBSETS, 4):
            rows = list(R.rows)
            heads = tuple(sorted(R.tips))
            r = CR.admit("pr_" + "_".join(X), "y_" + "_".join(X), X, heads)
            rows.append(dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + tuple(q["id"] for q in R.rows) + heads))))
            ST.forget_memos()
            S = ST.concluded_linked(CK.kept(rows), CR.RULE)
            checked += 1
            diffs += bool(S.C.get("pr_" + "_".join(X))) != R.out[X]
    return checked, diffs


# ---- the planted breaks -----------------------------------------------------------------------------------------------------------------------
PLANTS = ("own_machine_unread", "seated_key_ends_person", "seated_agent_speaks", "seated_end_gives_voice", "both_seats_out_of_base", "seated_unlisted_votes", "leaving_both_kinds",
          "any_word_types_seat", "seated_key_own_seat", "seat_goes_with_key", "stranger_evicts", "leaving_of_named_key",
          "m:machine_seat_by_list", "m:ended_machine_leaf",     # `m:`: a planted break of mls.py
          "leaving_reads_machine_seat", "void_head_read", "leaving_in_heads_own_past")     # the mends of WORLDS_FOUR_EVENTS.md: caught by the hand worlds
# Breaks of the model's switches that these worlds have no event for. Each was run over every world of up to 3 events and changed no answer: they are about an
# act the twelve events do not contain, so no sentence can see them. They are listed and not run again (each run is the full 4 minutes); they stay with the
# hand-written cases of check_key_in_room.py.
NOT_HERE = {
    "vote_read_at_count": "a vote on a row of its own, by a key that the room seats as a machine between that row and the count: no event seats an objector",
    "withdrawn_objection_counts": "an objection taken back: no event takes one back",
    "leaving_by_signing_key": "a person's resignation under a device that ends the person's other seats (A as a member on p1's list): no sentence asks it",
    "machine_consent_by_list": "a machine's consent on an acceptance row of its own, by a key a list names: no event is an acceptance",
    "machine_uses_member_seat": "a family's lone act by a machine that also holds a member's seat: the room is no family",
    "named_author_unread": "a row that names an author other than its signer: no event does",
    "room_unsaid": "a reader that does not say the room: the counts here say it; it reaches acts, content and audience, of which there are none",
    "silent_row_person": "a seating row that says nothing of the key's first records: the events name no record of A",
    "stated_scope_believed": "the scope a host states, against the first records: the same",
}


def part_arg(argv):
    """--part=k/m: read only the worlds whose place in the list is k modulo m (k from 0). The worlds of the m parts are all of them, each once."""
    for a in argv:
        if a.startswith("--part="):
            k, m = a[7:].split("/")
            return int(k), int(m)
    return None


def main(argv):
    n = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else N_DEFAULT
    t0 = time.time()
    part = part_arg(argv)
    found, count, left, baseline = run(n, None, part)
    ws, _ = worlds(n)
    secs = time.time() - t0
    n_posets = len(ws)
    print("N = %d events; %d events to choose from; %d worlds (%d event-sets with pasts, in 2 starts); %d left out by the naming rules; %d questions each" % (
        n, len(EVENTS), count, n_posets, left, QUESTIONS_PER_WORLD))
    print("not in the worlds: sentence 11 (not built); more than %d events; a row of p2 or p3 that is no signature of a count, no lone removal and no objection" % n)
    bad = []
    for s in sorted(found):
        start, po, why = found[s]
        if s == RECURSION: continue
        print("  %s FAILS in the smallest world found (%d events): %s" % ("SENTENCE %d" % s if s else "THE CALL GROUP", len(po), why))
        print("  world: %s" % "; ".join("%s after %s" % (e, "+".join(p) or "-") for e, p in po))
        print(describe(start, po))
        bad.append("sentence %d" % s)
    hw = hand()
    for (n, start, po), why in sorted(hw.items(), key=lambda x: x[0][0]):
        print("  SENTENCE %d FAILS in the hand world %s: %s" % (n, "; ".join("%s after %s" % (e, "+".join(q) or "-") for e, q in po), why[:160]))
        bad.append("sentence %d in a hand world" % n)
    baseline |= set(hw)
    rc = recursion_check()
    if rc:
        found[RECURSION] = rc
        baseline.add((RECURSION,) + rc[:2])
        print("  THE MODEL RECURSES WITHOUT END: %s" % rc[2])
        print("  world: %s" % "; ".join("%s after %s" % (e, "+".join(p) or "-") for e, p in rc[1]))
        print(describe(rc[0], rc[1]))
        bad.append("the model recurses without end")
    if part:            # a part prints its failures and stops: the checks below are whole-run ones
        print("PART %d/%d: %d worlds read, %d sentences fail (%s), %.0f s" % (part[0], part[1], count, len(found), ",".join(str(x) for x in sorted(found)), time.time() - t0))
        return 1 if bad else 0
    checked, diffs = batch_check(n)
    print("  probes read alone, against read together: %d checked, %d differ" % (checked, diffs))
    if diffs: bad.append("probes differ when read alone")
    for s in [*range(1, 11), 12, 13, 14]:
        print("  sentence %-2d %s" % (s, "FAILED in %d worlds" % sum(1 for b_ in baseline if b_[0] == s) if s in found else "ok"))
    if RECURSION in found: print("  the model recurses without end in its own reading (concluded_linked) of the smallest world where a lone removal is in force, with probes after it")
    print("  sentence 11: not built in this model")
    print("  comparisons of a world with and without an event: %d seating or end (%d read by the one exception: p2 set apart in the base, probes not compared);" % (
        STATS["compared"], STATS["exception"]))
    print("  of all comparisons %d were like for like and made, %d left out because taking the event out changed how another event concluded" % (
        STATS["alike"], STATS["unlike"]))
    print("  %d worlds of sentence 12 wait for the Constitution (A's add to p1's list beside A's own leaving; the seat names no list): counted, not read" % STATS["waiting"])
    print("  %d seconds for the full run of N = %d" % (secs, n))
    caught = 0
    for m in (() if "--no-plants" in argv else PLANTS):
        mut, name = (M.MUT, m[2:]) if m.startswith("m:") else (ST.MUT, m)
        mut.add(name)
        clear()
        t1 = time.time()
        try:
            f2, nn = hand(baseline), "the hand worlds"     # the hand worlds first (a few reads)
            for nn in ([] if f2 else sorted({min(n, 2), n})):           # then the small worlds: most breaks show there; the rest are looked for in all of them
                f2, _, _, _ = run(nn, baseline)
                if f2: break
        finally:
            mut.discard(name)
            clear()
        print("  plant %-28s %s (%.0fs)" % (m, ("caught in the worlds of up to %s events: sentence %d in a world of %d events, %s" % (
            nn, min(f2), len(f2[min(f2)][1]), f2[min(f2)][2][:110])) if f2 else "NOT CAUGHT in the worlds of up to %s events" % nn, time.time() - t1))
        caught += bool(f2)
        if not f2: bad.append("planted break %s is not caught" % m)
    for m, why in NOT_HERE.items():
        print("  plant %-28s NOT RUN HERE (no event for it; it changed no answer in any world of up to 3 events): %s" % (m, why))
    print("RESULT: %s: %d worlds, %d readings, %d of %d planted breaks caught" % (
        "ok" if not bad else "%d problems (%s)" % (len(bad), ", ".join(bad)), count, count * QUESTIONS_PER_WORLD, caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
