"""
election_fixtures.py: the rows and the harness the two election checks share (check_election.py, check_election_close.py).
The rows are the election as CC 4.5.13 states it (see ELECTION.md): a ballot, a decline and an acceptance naming an election
id (the tuple seat.election_id returns), the acceptance carrying its `set` and its `head`, and the window rows `ewin` and
`eland`. A case is (id, name, rows, asks, rule): `asks` the (key, scope, expected) answers over the rows read by the seat
rule, every case in every arrival order, and a case that seats someone also with each row of its acceptance's past left
out, one at a time (a missing row waits and never seats).
"""
import contextlib
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402

CK, R = ST.CK, ST.R
T, F = True, False
OBJ = "g"
import key_end as KE  # noqa: E402
# the key lane's own rows (a key record, a rotation) conclude by the key lane's rule, every other row by the seat rule
RULE = lambda r, P, past: KE.RULE(r, P, past) if r["kind"] in ("rec", "att", "edge") else ST.seat_rule(r, P, past)


def eid(*tips, room=OBJ):
    """The election id of `room` named by the latest seating rows `tips` (none: the roster's genesis)."""
    return ("election", room, tuple(sorted(tips)))


E0 = eid("g")             # the first election of a room founded with a duty holder
GEN = eid()               # the first election of a room never seated

KS5 = tuple("ABCDE")


def room(n, holders=("A",), **kw):
    """A founding record of n persons A, B, ..., `holders` holding `moderate`."""
    ks = tuple("ABCDEFGH"[:n])
    return ST.found("g", "A", ks, {"moderate": tuple(holders)}, cosigners=ks[1:], **kw)


LM = ST.withdraw("lm", "A", "g", ("g",), scope="moderate")        # A lays moderate down: no duty holder is left


def ballot(i, k, ranking, of=E0, names=("lm",)):
    return R(i, "ballot", k, tuple(names), ranking=tuple(ranking), of=of)


def decline(i, k, of=E0, names=("lm",)):
    return R(i, "decline", k, tuple(names), of=of)


def accept(i, k, rows, of=E0, head=("g",), names=("lm",), extra=(), signer=None):
    """The acceptance of k over the rows `rows` (its set), naming the roster at `head`; it names its set, the end(s) of
    the seat in `names` and `extra` beside them."""
    return ST.offer(i, signer or k, k, "moderate", OBJ, "group", tuple(rows) + tuple(names) + tuple(head) + tuple(extra),
                    head=tuple(head), policy="moderator_election", of=of, set=tuple(rows))


def held(i, signer="A", of=E0, at=0, cand=None, names=("g",)):
    return ST.ewin_held(i, signer, of, at, cand, names)


def land(i, signer, heldid, at=86400, of=E0):
    return ST.ewin_land(i, signer, heldid, at, eid=of)


def window(of=E0, signer="A", tag="", at=86400):
    """The ballot window of election `of`: a held row at 0 and its landing at `at`, both by `signer`."""
    return [held("wh" + tag, signer, of), land("wl" + tag, signer, "wh" + tag, at, of)]


def grace(cand, of=E0, signer="A", tag="", at=86400, lander=None):
    return [held("gh" + tag, signer, of, 0, cand), land("gl" + tag, lander or signer, "gh" + tag, at, of)]


def admit(i, k, signers, heads, cites=()):
    ks = (k,) if isinstance(k, str) else tuple(k)
    return ST.offer(i, signers[0], k, "member", OBJ, "group", tuple(heads) + tuple(cites), head=tuple(heads),
                    policy="community_invite", cosigners=tuple(signers[1:]) + tuple(x for x in ks if x not in signers))


def remove(i, k, signers, heads, cites=()):
    return ST.unseat(i, signers[0], k, "member", OBJ, "group", tuple(heads) + tuple(cites), head=tuple(heads),
                     policy="community_remove", cosigners=tuple(signers[1:]))


G5 = room(5)
H5 = [ballot("ba", "A", "B"), ballot("bb", "B", "B"), ballot("bc", "C", "C"), ballot("bd", "D", "C"), ballot("be", "E", "C")]
IDS5 = tuple(b["id"] for b in H5)
WIN = window()
MOD = lambda *ks: [(k, "moderate", T) for k in ks]
NOMOD = lambda *ks: [(k, "moderate", F) for k in ks]


@contextlib.contextmanager
def planted(plant):
    """Switch on a planted break: a name of seat.MUT or a tuple of them."""
    import reexpress as RX
    saved, saved_rx, saved_ke = set(ST.MUT), set(RX.MUT), set(KE.MUT)
    if plant:
        for m in ((plant,) if isinstance(plant, str) else plant):
            if m.startswith("rx:"): RX.MUT.add(m[3:])           # "rx:" names the ranked count's own
            elif m.startswith("ke:"): KE.MUT.add(m[3:])         # "ke:" names the key lane's own
            else: ST.MUT.add(m)
    try:
        yield
    finally:
        ST.MUT.clear(); ST.MUT |= saved
        RX.MUT.clear(); RX.MUT |= saved_rx
        KE.MUT.clear(); KE.MUT |= saved_ke


@contextlib.contextmanager
def flags(**kw):
    """The facts the model has no row for (seat.SEAT_LAPSED, BAND_MINOR, NO_ACCOUNTABLE_ROOT), as the caller states them."""
    names = {"lapsed": ST.SEAT_LAPSED, "minor": ST.BAND_MINOR, "no_root": ST.NO_ACCOUNTABLE_ROOT, "early": ST.LAW_EARLY, "facts": ST.FACTS_STATED}
    for k, v in kw.items(): names[k].append(v if k in ("early", "facts") else frozenset(v))
    try:
        yield
    finally:
        for k in kw: names[k].pop()


def name_landings(rows):
    """An acceptance rests on the landing it NAMES (CC 4.5.13, as ruled): each acceptance of the world names the landings of its
    election's ballot window the world holds (a landing's `eid`, set by the fixture), unless it is marked `beside` (the landing only
    held beside it, which does not help)."""
    held = {r["id"]: r for r in rows if r["kind"] == "ewin" and r.get("cand") is None}
    lands = {}
    for r in rows:
        if r["kind"] == "eland" and (r["held"] in held or r["held"] not in {x["id"] for x in rows}) and r.get("eid") is not None:
            lands.setdefault(r["eid"], []).append(r["id"])
    out = []
    for r in rows:
        if ST.is_election(r) and not r.get("beside") and lands.get(r.get("of")):
            r = dict(r, names=tuple(r["names"]) + tuple(i for i in lands[r["of"]] if i not in r["names"]))
        out.append(r)
    return out


def world(rows, arrive=False):
    rows = name_landings(rows)
    ST.forget_memos()
    return CK.arrive(list(rows), RULE) if arrive else CK.concluded(CK.kept(list(rows)), RULE)


def text_lock(fl):
    """The window and grace cases state `early_close` off once, here: they test the landing; the early close has its own cases."""
    return dict({"early": "off"}, **fl)


def answers(rows, asks, plant=None, arrive=False, **fl):
    """The answers to `asks` over `rows`: (key, scope, _) -> whether the key holds the scope over the room."""
    with planted(plant), flags(**text_lock(fl)):
        S = world(rows, arrive)
        Q = ST.Seats(S)
        st = ST.election_standing(S.Cs, lambda a, b: a in S.anc[b]) if any(s == "stands" for _, s, _ in asks) else frozenset()
        return [(k in st) if s == "stands" else bool(S.C.get(k)) if s == "concludes" else Q.stands(k, s, OBJ) for k, s, _ in asks]


def orders(rows, n=40):
    tail = list(rows[1:])
    if len(tail) <= 6:
        return [list(p) for p in itertools.permutations(tail)]
    rnd = random.Random(len(tail))
    out = [tail, tail[::-1]]
    for _ in range(n - 2):
        p = list(tail); rnd.shuffle(p); out.append(p)
    return out


def standing_ids(rows, **fl):
    """The ids of the acceptances that stand over `rows` as the rows are held (seat.election_standing)."""
    with flags(**text_lock(fl)):
        S = world(rows)
        past = lambda a, b: a in S.anc[b]
        return ST.election_standing(S.Cs, past)


def seats_by(rows, key, **fl):
    """The acceptances of `key` among rows that stand."""
    st = standing_ids(rows, **fl)
    return [r["id"] for r in rows if r["id"] in st and r.get("to") == (key,)]


def waits(rows, asks, **fl):
    """For each key an ask says is seated by acceptances of its own that stand: each row of such an acceptance's causal past
    left out in turn (a row naming it waits for it), and the ballot window's rows all left out: that acceptance then does not
    stand. Returns the problems."""
    out = []
    with flags(**text_lock(fl)):
        S = world(rows)
        past = lambda a, b: a in S.anc[b]
        st = ST.election_standing(S.Cs, past)
    mine = {r["id"] for r in rows}
    for k, s, want in asks:
        if not want or s != "moderate": continue
        acc = [r["id"] for r in rows if r["id"] in st and r.get("to") == (k,)]
        if not acc: continue
        need = set()
        for a in acc: need |= S.anc[a]
        need &= mine
        need.discard(rows[0]["id"])
        ofs = {r["of"] for r in rows if r["id"] in acc}
        wins = {r["id"] for r in rows if r["kind"] == "ewin" and r.get("cand") is None and r.get("eid") in ofs}
        wins |= {r["id"] for r in rows if r["kind"] == "eland" and r.get("held") in wins}
        tests = [(x, {x}) for x in sorted(need)] + [("the ballot window's rows", wins)]
        named = name_landings(rows)                       # the acceptance's names are fixed by the full world
        for label, gone in tests:
            rest = [r for r in named if r["id"] not in gone]
            f2 = dict(fl, early="off") if gone is wins else fl      # the ballot window's rows are not needed where the early close holds
            if any(i in standing_ids(rest, **f2) for i in acc):
                out.append("%s seated with %s missing" % (k, label if len(gone) != 1 else "row " + label))
    return out


def run_case(c, plant=None, arrive=False, rows=None):
    cid, name, rws, asks, rule, fl = c
    return answers(rows if rows is not None else rws, asks, plant, arrive, **fl)


def run(CASES, PLANTS, kinds=(), kind_answer=None, not_here=(), orders_of=orders):
    """Every case in its arrival orders and with each row of its acceptance's past missing, every plant against every case
    (each must change an answer), and the kinds of room. Prints one line a plant and the RESULT line; returns the exit code."""
    import time
    t0 = time.time()
    problems, n_orders, n_waits = [], 0, 0
    for c in CASES:
        cid, name, rows, asks, rule, fl = c
        want = [w for _, _, w in asks]
        got = run_case(c)
        if got != want:
            problems.append("%s %s: got %s, expected %s" % (cid, name, got, want))
        for p in orders_of(rows):
            n_orders += 1
            if run_case(c, arrive=True, rows=[rows[0]] + list(p)) != got:
                problems.append("%s: order %s differs" % (cid, [r["id"] for r in p]))
                break
        if got == want:
            for w in waits(rows, asks, **fl):
                problems.append("%s: %s" % (cid, w))
            n_waits += 1
    for cid, name, row, want in kinds:
        got = kind_answer(row)
        if got != want:
            problems.append("%s %s: locked %s, expected %s" % (cid, name, got, want))
    caught = 0
    for pname, plant, rule in PLANTS:
        hit = [c[0] for c in CASES if run_case(c, plant) != [w for _, _, w in c[3]]]
        hit += [cid for cid, name, row, want in kinds if kind_answer(row, plant) != want]
        if hit:
            caught += 1
            print("  plant %-26s %-70s caught by %d: %s" % (pname, rule, len(hit), ",".join(hit[:6])))
        elif pname in not_here:
            caught += 1
            print("  plant %-26s %-70s caught by %s" % (pname, rule, not_here[pname]))
        else:
            problems.append("plant %s not caught (%s)" % (pname, rule))
            print("  plant %-26s %-70s NOT CAUGHT" % (pname, rule))
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d kinds of room, %d orders, %d wait sets, %d of %d planted breaks caught (%.0fs)"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(kinds), n_orders, n_waits, caught,
             len(PLANTS), time.time() - t0))
    return 1 if problems else 0
