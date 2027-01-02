#!/usr/bin/env python3
"""
check_named_rows.py: rows a removal names but the reader does not hold are not waited for.

The rule (for a change of a device list: a person's list or a voice's list). A row named in a removal's
`trusted_through` (`tt`), and a row a held row cites (`refs.also.cites`), is a reference and not a parent: nothing waits
for it. An act the removal names directly stands. An act only in the past of a trusted row has no authority until the
reader holds that row (and that row is kept: its own past complete); it can only gain when the row arrives. Heads, key
records, and the request, held row and answers a landing names are parents, and are still waited for.

Part 1. Cases (world W: a person's roster S with keys k1, k2, k3; k2's eviction names rows in two rooms), each in every
        arrival order: the own node, a contact (holds the removal only), a member of one room, an act named directly, an
        act only in the past of a trusted row (held, missing, arriving late, its own past incomplete), a vote in a count
        such an act decides, the private cited row.
Part 2. The answer after each arrival equals the answer computed from scratch over the rows held then. A cache that wakes
        only the descendants of an arrival fails there: a late trusted row changes the answer of the rows in ITS past.
Part 3. Plants, each of which must change a case:
    trusted_rows_waited_for       the removal's `tt` ids are parents: it waits at a contact, and the removed device reads live
    cited_row_waited_for          the held row's `cites` ids are parents: the landing waits for ever at a contact
    unheld_trusted_reaches        a trusted row not held is taken as reaching every row of the key
    late_trusted_unnoticed        an arrival wakes only its descendants: a late trusted row changes nothing cached
    trusted_past_before_kept      a trusted row that waits on its own past already reaches the rows in it
"""
import itertools
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_key_person as KP  # noqa: E402
import check_lone_silence as LS  # noqa: E402
import key_end as KE  # noqa: E402

ST, CK, WN, ELW, R = KP.ST, KP.CK, KP.WN, KP.ELW, KP.R
RULE, S, A2, A3, E2 = KP.RULE, KP.S, KP.A2, KP.A3, KP.E2
MODE = set()


def note(i, k, names, **kw):
    return R(i, "note", k, tuple(names), **kw)


# the rows of the removed device k2: ra in room one, rb in room two, rc and rd (rd names rc), rl after the removal
RA, RB = note("ra", "k2", ("a2",)), note("rb", "k2", ("a2",))   # rooms one and two
RC, RD = note("rc", "k2", ("a2",)), note("rd", "k2", ("rc",))
RL = note("rl", "k2", ("a3",))
RDX = note("rdx", "k2", ("rcx",))                       # a row whose own past (rcx) is not held
RCX = note("rcx", "k2", ("a2",))
RDY = note("rdy", "k2", ("rcx", "zz"))                   # waits on a row nobody holds
BASE = [S, A2, A3]


def end(tt):
    return dict(E2, tt=tuple(tt))


def wire(rows):
    """The rows as the wire carries them: `names` holds every id the row names under any role, the trusted and the cited
    ids too (a row says `parents` for an id it names as an ordinary parent beside citing it). The crate reads which are
    parents (window.parents_of, the crate's Row::is_parent). MUTATION references_are_parents (window): every name is."""
    out = []
    for r in rows:
        r = dict(r)
        extra = [x for x in tuple(r.get("tt", ())) + tuple(r.get("cites", ())) if x not in r["names"]]
        r["names"] = tuple(r["names"]) + tuple(extra)
        out.append(r)
    return out


def reaches_plant(S_, e, rid):
    if e["id"] == rid or rid in S_.anc[e["id"]]:
        return True
    for t in e.get("tt", ()):
        if t == rid or (t in S_.anc and rid in S_.anc[t]):
            return True
        if "unheld_trusted_reaches" in MODE and t not in S_.by:
            return True
        if "trusted_past_before_kept" in MODE and t in PENDING_PAST and rid in PENDING_PAST[t]:
            return True
    return False


PENDING_PAST = {}
_REAL = ST.end_reaches


def install():
    """Route the seat rule's reach test through the plants (nothing changes while no plant is on)."""
    ST.end_reaches = lambda S_, e, rid: reaches_plant(S_, e, rid)


def state(rows):
    rows = wire(rows)
    if "trusted_past_before_kept" in MODE:
        PENDING_PAST.clear()
        held = {r["id"] for r in CK.kept(list(ELW.opened(rows)))}
        for r in rows:
            if r["id"] not in held:
                PENDING_PAST[r["id"]] = set(r["names"])
    return CK.concluded(CK.kept(list(ELW.opened(rows))), RULE)


def person(rows, rid, k):
    S_ = state(rows)
    return ST.author_person_at(S_, rid, k) if rid in S_.by else "absent"


def voice_met(rows, voters):
    """A count met by one voice of the persons the voters speak as (a vote of the removed device counts where its person
    is read): the count a such act decides."""
    return any(person(rows, v, k) not in (None, "absent") for v, k in voters)


def orders(rows):
    return KP.orders(rows)


def arrived(order, rid, k):
    S_ = CK.arrive(ELW.opened(wire(order)), RULE)
    return ST.author_person_at(S_, rid, k) if rid in S_.by else "absent"


def ok_everywhere(rows, rid, k, want):
    """The answer is `want` from scratch and in every order of arrival (arrive: the rows as a node holds them)."""
    got = person(rows, rid, k)
    bad = [] if got == want else ["got %r want %r" % (got, want)]
    for o in orders(rows)[:24]:
        if arrived(o, rid, k) != got:
            bad.append("order %s" % [r["id"] for r in o])
            break
    return bad


# (name, rows held, row asked, key, person expected)
CASES = [
    ("own node: a row named directly stands (room one)", BASE + [end(("ra", "rb")), RA, RB], "ra", "k2", "k1"),
    ("own node: a row named directly stands (room two)", BASE + [end(("ra", "rb")), RA, RB], "rb", "k2", "k1"),
    ("own node: the row after the removal is no one's", BASE + [end(("ra", "rb")), RA, RB, RL], "rl", "k2", None),
    ("contact: holds the removal alone, which is kept and the row after it is no one's",
     BASE + [end(("ra", "rb")), RL], "rl", "k2", None),
    ("contact: the removal itself is kept (nothing waits for ra, rb)", BASE + [end(("ra", "rb"))], "e2", "k1", "k1"),
    ("contact: a row named but not held is absent, not waited for", BASE + [end(("ra", "rb"))], "ra", "k2", "absent"),
    ("member of room one holds ra: it stands; rb is absent", BASE + [end(("ra", "rb")), RA], "ra", "k2", "k1"),
    ("member of room one: rb absent", BASE + [end(("ra", "rb")), RA], "rb", "k2", "absent"),
    ("member of room two holds rb: it stands", BASE + [end(("ra", "rb")), RB, RL], "rb", "k2", "k1"),
    ("past of a trusted row, held: rc (named by no removal) reads the person", BASE + [end(("rd",)), RC, RD], "rc", "k2", "k1"),
    ("past of a trusted row, held: the trusted row itself", BASE + [end(("rd",)), RC, RD], "rd", "k2", "k1"),
    ("past of a trusted row, missing: rc has no authority", BASE + [end(("rd",)), RC], "rc", "k2", None),
    ("past of a trusted row, missing: the removal is still kept", BASE + [end(("rd",)), RC], "e2", "k1", "k1"),
    ("past of a trusted row, its own past incomplete (rdx waits on rcx): no authority",
     BASE + [end(("rdx",)), RDX], "rdx", "k2", "absent"),
    ("past of a trusted row, incomplete, then complete: rcx reads the person", BASE + [end(("rdx",)), RDX, RCX], "rcx", "k2", "k1"),
    ("past of a trusted row, incomplete, then complete: rdx too", BASE + [end(("rdx",)), RDX, RCX], "rdx", "k2", "k1"),
    ("a trusted row that waits on its own past is not kept: the row in its past (held) has no authority",
     BASE + [end(("rdy",)), RDY, RCX], "rcx", "k2", None),
    ("a row beside the removal that no tt names and is in no trusted past: no party", BASE + [end(("rd",)), RC, RL], "rc", "k2", None),
]
# counts: (name, rows, the votes (row, key), met expected)
COUNTS = [
    ("a vote the removal names directly counts", BASE + [end(("ra",)), RA], [("ra", "k2")], True),
    ("a vote only in the past of a trusted row, held, counts", BASE + [end(("rd",)), RC, RD], [("rc", "k2")], True),
    ("the same vote, the trusted row missing: the count is not met", BASE + [end(("rd",)), RC], [("rc", "k2")], False),
    ("the same vote, the trusted row late: met", BASE + [end(("rd",)), RC, RD], [("rc", "k2")], True),
    ("a vote after the removal, named by nothing: not met", BASE + [end(("rd",)), RC, RD, RL], [("rl", "k2")], False),
]


def window_world(cited_held):
    """A landing whose held row cites a private row: the contact lacks it (unheld.py's base, no cited instant read)."""
    POL = "self_roster_evict"
    D = WN.secs(POL)
    p = WN.opener("op", "k1", POL, "S", ("d1",), target="g1")
    r = dict(WN.receipt("r", "k1", "op", 6 * D), cites=("o1",))
    L = WN.landing("L", "k1", "op", "r", "landed", 8 * D)
    o1 = R("o1", "note", "g1", (), at=5 * D, family="chat:message")
    return [KP.GS, KP.GD1, p, r, L] + ([o1] if cited_held else [])


def window_out(rows):
    S_ = CK.concluded(CK.kept(list(wire(rows))), LS.RULE)
    return WN.outcome(S_, "op", "recount") if S_.C.get("op") else "none"


def window_arrived(order):
    S_ = CK.arrive(wire(order), LS.RULE)
    return WN.outcome(S_, "op", "recount") if S_.C.get("op") else "none"


def incremental(order, asks, wake_past):
    """What a cache between arrivals holds: after each arrival it recomputes the asks of the arrived row and its
    descendants, and (wake_past) the rows in the past of an arrived row that a held end trusts. Returns the first
    arrival where the cache differs from scratch, or None."""
    held, cache, before = [], {}, set()
    for r0 in order:
        held.append(r0)
        S_ = state(held)
        now = set(S_.by)
        news = [S_.by[i] for i in now - before]                # the arrival and the rows it releases
        before = now
        for rid, k in asks:
            fresh = ST.author_person_at(S_, rid, k) if rid in S_.by else "absent"
            if rid not in cache:
                cache[rid] = fresh
                continue
            for r in news:
                desc = r["id"] == rid or r["id"] in S_.anc.get(rid, ())
                end_of_k = r["kind"] in ("unseat", "revoke") and k in r.get("to", (k,))
                trusted = any(r["id"] in e.get("tt", ()) for e in S_.Cs)
                if rid in S_.by and (desc or (wake_past and (end_of_k or trusted))):
                    cache[rid] = fresh
        for rid, k in asks:
            fresh = ST.author_person_at(S_, rid, k) if rid in S_.by else "absent"
            if cache.get(rid) != fresh:
                return "after %s: %s cached %r, from scratch %r" % (r0["id"], rid, cache.get(rid), fresh)
    return None


# ---- the ruling of 2026-12-16 (D9b): removals at one head that TOGETHER would leave no key conclude nothing. Read at the
# reading (group_void), so a second removal arriving late takes the first back, and a row built on the first is read again.
EW = KP.EW
GS, GD1 = KP.GS, KP.GD1
evA = KP.evict("eA", "S", "g1", ("k1", "g1"), ("d1",))      # A = g1 and B = k1, a two-key list; each removal signed by both
evB = KP.evict("eB", "S", "k1", ("g1", "k1"), ("d1",))
ev2 = KP.evict("e2x", "S", "k2", ("k3", "k1", "k2"), ("a3",))
ev3 = KP.evict("e3x", "S", "k3", ("k2", "k1", "k3"), ("a3",))
ev1 = KP.evict("e1x", "S", "k1", ("k2", "k3", "k1"), ("a3",))
# three devices, each removal signed by the two OTHERS (the target does not sign its own): all three stay
t1 = KP.evict("t1x", "S", "k1", ("k2", "k3"), ("a3",))
t2 = KP.evict("t2x", "S", "k2", ("k1", "k3"), ("a3",))
t3 = KP.evict("t3x", "S", "k3", ("k1", "k2"), ("a3",))
# beside a one-day removal of k1 that k1 signs nothing of (its signature on any row is a sign of life, D3)
ev2b = KP.evict("e2x", "S", "k2", ("k3", "k2"), ("a3",))
ev3b = KP.evict("e3x", "S", "k3", ("k2", "k3"), ("a3",))
lone1 = [WN.opener("opx", "k2", "self_roster_evict", "S", ("a3",), target="k1"), WN.receipt("rx", "k2", "opx", 0),
         WN.landing("Lx", "k2", "opx", "rx", "landed", EW, ())]
only = KP.evict("eo", "S", "k1", ("k1",), ("S",))
# (name, rows, {removal: stands}); a landing is read by landed_evictions
GROUP = [
    ("a one-device list: its removal concludes nothing", [S, only], {"eo": False}),
    ("A and B, 'remove A' and 'remove B', each signed by both: neither stands", [GS, GD1, evA, evB], {"eA": False, "eB": False}),
    ("A and B, only 'remove A': it stands", [GS, GD1, evA], {"eA": True}),
    ("A, B and C where two go: C stays, both removals stand", [S, A2, A3, ev2, ev3], {"e2x": True, "e3x": True}),
    ("A, B and C with all three removals: none stands", [S, A2, A3, ev1, ev2, ev3], {"e1x": False, "e2x": False, "e3x": False}),
    ("three devices, each removal signed by the two others: none stands", [S, A2, A3, t1, t2, t3], {"t1x": False, "t2x": False, "t3x": False}),
    ("two counted removals and the third key's removal landed after a day: together all three: none stands",
     [S, A2, A3, ev2b, ev3b] + lone1, {"e2x": False, "e3x": False, "Lx": False}),
    ("the same without the second counted removal: C stays and both stand", [S, A2, A3, ev2b] + lone1, {"e2x": True, "Lx": True}),
]


def stood(rows, i):
    S_ = CK.concluded(CK.kept(list(ELW.opened(rows))), RULE)
    if i.startswith("L"): return any(e["id"] == i for e in ST.landed_evictions(S_, S_.Cs))
    return ST.stands(S_, i)


def group_problems():
    out, n = [], 0
    for name, rows, want in GROUP:
        for i, w in want.items():
            n += 1
            if stood(rows, i) != w: out.append("%s: %s stands %r, expected %r" % (name, i, stood(rows, i), w))
        for o in orders(rows)[:24]:
            S_ = CK.arrive(ELW.opened(o), RULE)
            for i, w in want.items():
                got = ST.stands(S_, i) if not i.startswith("L") else any(e["id"] == i for e in ST.landed_evictions(S_, S_.Cs))
                if got != w: out.append("%s: order %s: %s %r" % (name, [r["id"] for r in o], i, got)); break
    # the second removal arrives late: the first one stood, then is taken back
    early = [GS, GD1, evA]
    n += 1
    if not (stood(early, "eA") and not stood(early + [evB], "eA")): out.append("a late second removal takes the first back")
    return out, n


# ---- which ids a row waits for (the crate's `parents`), the wire form, every arrival order. (name, rows, row, kept at the end)
ZZ = note("zz", "k2", ("a2",))
ROOM_U = dict(ST.unseat("ru", "k1", "k2", "member", "S", "seat", ("a3",), head=("a3",)), tt=("zz",))      # a room's removal, not a list's
RESIGN_U = dict(ST.resignation("rs", "k2", "S", ("a3",)), tt=("zz",))                                      # a resignation with tips
KEEPS_U = ST.keeps("kp", "k1", "k2", "S", ("a3",), ("ru",), tt=("zz",))                                   # a `keeps` row: it cites the end, its tips are trusted
CLAIM_U = dict(ST.unseat("cu", "k1", "k2", "self", "G", "group", ("a3",), head=("a3",)), tt=("zz",))       # claims scope self, on a community
WAITS = [
    ("a list's removal naming a row only as trusted: kept without it", BASE + [end(("zz",))], "e2", True),
    ("the same row a head too (trusted and head at once): waited for", [S, A2, dict(E2, tt=("a3",))], "e2", False),
    ("a removal from a room's seat naming a row only as trusted: kept without it (CC 2.7.3, naming 2; it waited before 0.22.3)", BASE + [ROOM_U], "ru", True),
    ("the same once the trusted row arrives: kept", BASE + [ROOM_U, ZZ], "ru", True),
    ("a resignation naming a row only as trusted: kept without it", BASE + [RESIGN_U], "rs", True),
    ("a `keeps` row naming a tip not held: kept without it", BASE + [ROOM_U, KEEPS_U], "kp", True),
    ("a `keeps` row waits for the end it cites (a `keeps` row is no held row)", BASE + [KEEPS_U], "kp", False),
    ("a room's removal that names the trusted row as a head too: waited for", [S, A2, dict(ROOM_U, tt=("a3",))], "ru", False),
    ("a row that claims scope self and is no list's: kept, reading the trusted row only as a reference", BASE + [CLAIM_U], "cu", True),
]


def wait_problems():
    out, n = [], 0
    for name, rows, rid, want in WAITS:
        for o in orders(rows)[:24]:
            n += 1
            S_ = CK.arrive(ELW.opened(wire(o)), RULE)
            if (rid in S_.by) != want:
                out.append("%s: order %s: kept %r, expected %r" % (name, [r["id"] for r in o], rid in S_.by, want)); break
    return out, n


# ---- cases 3 to 7 of CC's table, own node and contact, V1 (a cited row not held: only an objection counts) and line 3 (narrow).
import check_lone_silence as LS  # noqa: E402


def _list(S_):
    return tuple(sorted(ST.person_keys(S_, "g1"))) if "S" in S_.by else ()


def _read(rows, pids):
    ref = None
    for o in orders(wire(rows))[:30]:
        S_ = CK.arrive(o, LS.RULE)
        got = (_list(S_), tuple(WN.outcome(S_, p, "recount") if S_.C.get(p) else "none" for p in pids))
        if ref is None: ref = got
        elif got != ref: return None
    return ref


POL = "self_roster_evict"
_ax = dict(KP.add("ax", "S", "kx", ("g1", "k1"), ("d1",)), at=5)
_p4 = WN.opener("op", "k1", POL, "S", ("ax",), target="g1")
_r4 = dict(WN.receipt("r", "k1", "op", 0), names=("op", "ax"), cites=("ax",), parents=("ax",))
_L4 = WN.landing("L", "k1", "op", "r", "landed", EW, ())
_w3 = LS.world([("o0", 0), ("o1", 5)], cites=("o1",))
_w5 = LS.each_removes_other(True)
_w6 = LS.each_removes_other(True, False)
_w7 = LS.world([("ob", 1)], cites=("ob",))
# (name, rows, the proposals read, the row the contact lacks, own node, contact)
TABLE = [
    ("3 the cited row is private and newer than all: held, then not held (V1)", _w3, ["op"], "o1",
     (("k1",), ("landed",)), (("k1",), ("landed",))),
    ("4 the cited row is a row of the list, also named as a parent: waited for at a contact", [KP.GS, KP.GD1, _ax, _p4, _r4, _L4], ["op"], "ax",
     (("k1", "kx"), ("landed",)), (("g1", "k1"), ("none",))),
    ("5 A and B remove each other, A names B's landing as a parent: B stays; a contact lacking it waits", _w5, ["op", "opB"], "LB",
     (("g1",), ("open", "landed")), (("g1", "k1"), ("open", "open"))),
    ("6 the same, A only cites B's landing: both stay; a contact lacking it lets A land (V1), contested once it arrives",
     _w6, ["op", "opB"], "LB", (("g1", "k1"), ("contested", "contested")), (("k1",), ("landed", "open"))),
    ("7 a lost phone with an old unrelated row that the held row cites: it comes off, held or not", _w7, ["op"], "ob",
     (("k1",), ("landed",)), (("k1",), ("landed",))),
]


def table_problems():
    out, n = [], 0
    for name, rows, pids, lack, own, contact in TABLE:
        n += 2
        got = _read(rows, pids)
        if got != own: out.append("%s: own node %r, expected %r" % (name, got, own))
        got = _read([r for r in rows if r["id"] != lack], pids)
        if got != contact: out.append("%s: contact %r, expected %r" % (name, got, contact))
    return out, n


# ---- `refs.also.cites` is a reference on a WAITING row alone. On a change of a list it names the answers its head landed by:
# they are parents, waited for and in its past. (CC 3.3.6.4; the Constitution's ruling of 2026-12-16.)
_p4 = dict(KP.add("p4", "S", "k4", ("k1",), ("a3",)))
_w2 = KP.ans("w2", "k2", "p4", "assent")
_w3 = KP.ans("w3", "k3", "p4", "assent")
_p5 = dict(KP.add("p5", "S", "k5", ("k1", "k2", "k3"), ("p4",)), cites=("w2", "w3"))      # a change on head p4, naming the answers it landed by
_rem = dict(E2, names=("a3",), cites=("w3",), tt=("zz",))                          # a removal: an answer in `cites`, another id in `tt`
_rec = dict(WN.receipt("rc", "k1", "op", 0), names=("op", "LBx", "ansx", "post"), parents=("LBx", "ansx"), cites=("post",))
_zzn = note("zz", "k2", ("a2",))


def cites_problems():
    out, n = [], 0
    def kept(rows, rid, order=None):
        S_ = CK.arrive(ELW.opened(wire(order or rows)), RULE)
        return rid in S_.by, S_
    # (a) the yes is in the change's past and the change counts, in every order
    rows = BASE + [_p4, _w2, _w3, _p5]
    for o in orders(rows)[:30]:
        n += 1
        k, S_ = kept(rows, "p5", o)
        if not (k and "w2" in S_.anc["p5"] and ST.stands(S_, "p4") and ST.stands(S_, "p5")):
            out.append("(a) a change citing the answers its head landed by: order %s" % [r["id"] for r in o]); break
    # (b) a removal waits for the answer in `cites`, not for the id in `tt`
    for lab, rs, want in (("the answer held, tt row not", BASE + [_p4, _w3, _rem], True), ("the answer missing", BASE + [_p4, _rem], False)):
        n += 1
        if kept(rs, "e2")[0] != want: out.append("(b) a removal with an answer in cites and an id in tt: %s: kept %r" % (lab, kept(rs, "e2")[0]))
    # (c) a waiting row waits for the landings and answers it names as parents, not for its cited newest post
    lb = [R("LBx", "note", "k1", ("op",)), R("ansx", "note", "k1", ("op",))]
    base = [KP.GS, KP.GD1, WN.opener("op", "k1", "self_roster_evict", "S", ("d1",), target="g1")]
    for lab, rs, want in (("parents held, post not", base + lb + [_rec], True), ("a parent missing", base + lb[:1] + [_rec], False)):
        n += 1
        if kept(rs, "rc")[0] != want: out.append("(c) a waiting row naming landings in prev: %s: kept %r" % (lab, kept(rs, "rc")[0]))
    # (e) a key's own revocation naming rows it holds good (`tt`) waits for nobody: kept without them, in every order
    rv = dict(KE.revoke("rvt", "k2", 3, names=("a2", "zz9")), tt=("zz9",))
    for lab, rs in (("the held row missing", [S, A2, rv]),):
        n += 1
        if not kept(rs, "rvt")[0]: out.append("(e) a key's revocation with an id in tt: %s: not kept" % lab)
    # (d) a waiting row of an ADDITION to a list and of a ROOM's proposal, each citing a row not held: kept, and the window
    # concludes the same once the row arrives
    zz = R("zz", "note", "g1", (), family="chat:message")
    add_rows = [KP.GS, KP.GD1] + [dict(r, cites=("zz",)) if r["id"] == "rx" else r for r in KP.lone_chg("x", "k1", "self_roster_add", "ke", head=("d1",))]
    m = ST.offer("g", "m1", ("m1", "m2", "m3"), "member", "@", "self", cosigners=("m2", "m3"))
    W = WN.secs("default_content@active")
    room = [m, WN.opener("p", "m1", "default_content@active", "g", ("g",)), WN.answer("a2", "m2", "p", "approve"), WN.answer("a3", "m3", "p", "approve"),
            dict(WN.receipt("r", "m2", "p", 0), cites=("zz",)), WN.landing("L", "m2", "p", "r", "landed", W, ("a2", "a3"))]
    for lab, rs, pid, rid in (("an addition", add_rows, "x", "rx"), ("a room's proposal", room, "p", "r")):
        n += 1
        res = []
        for held in (False, True):
            r2 = rs + ([zz] if held else [])
            k, S_ = kept(r2, rid)
            res.append((k, WN.outcome(S_, pid, "recount") if S_.C.get(pid) else "none", _list(S_) if rid == "rx" else ()))
        if not res[0][0] or res[0] != res[1]: out.append("(d) %s citing a row not held: %r then %r" % (lab, res[0], res[1]))
    return out, n


# ---- the same worlds as person_keys cases: check_key_person's fixture section `person_keys` (rows, person, live keys) reads them in
# the crate too. The rows are the wire's (`names` hold every id the row names). (name, rows, person, keys)
_G = {name: rows for name, rows, _ in GROUP}
KEYS_CASES = [
    ("named rows, group: a one-device list keeps its key", (_G["a one-device list: its removal concludes nothing"]), "k1", ["k1"]),
    ("named rows, group: A and B, each removed by a row signed by both: neither stands, both keys stay",
     (_G["A and B, 'remove A' and 'remove B', each signed by both: neither stands"]), "g1", ["g1", "k1"]),
    ("named rows, group: only 'remove A' stands", (_G["A and B, only 'remove A': it stands"]), "g1", ["k1"]),
    ("named rows, group: A, B and C where two go, C stays", (_G["A, B and C where two go: C stays, both removals stand"]), "k1", ["k1"]),
    ("named rows, group: A, B and C with all three removals: none stands",
     (_G["A, B and C with all three removals: none stands"]), "k1", ["k1", "k2", "k3"]),
    ("named rows, group: three devices, each removal signed by the two others: all three stay",
     (_G["three devices, each removal signed by the two others: none stands"]), "k1", ["k1", "k2", "k3"]),
    ("named rows, group: two counted removals and a landed one that together take all three: none stands",
     (_G["two counted removals and the third key's removal landed after a day: together all three: none stands"]), "k1",
     ["k1", "k2", "k3"]),
    ("named rows, group: the same without the second counted one: both stand", (_G["the same without the second counted removal: C stays and both stand"]),
     "k1", ["k3"]),
]
for _name, _rows, _lack, _own, _contact in ((t[0], t[1], t[3], t[4], t[5]) for t in TABLE):
    KEYS_CASES.append(("named rows, table %s, own node" % _name[:60], wire(_rows), "g1", list(_own[0])))
    KEYS_CASES.append(("named rows, table %s, contact" % _name[:60], wire([r for r in _rows if r["id"] != _lack]), "g1", list(_contact[0])))
# a change whose head is not held is no change of the list yet, and takes nobody off it; a key's own revocation that names a row
# not held still ends that key
_US, _U1, _U2 = KP.found("S", "g1"), KP.add("d1", "S", "k1", ("g1",), ("S",)), KP.add("d2", "S", "k2", ("g1", "k1"), ("d1",))
_UBAD = KP.add("bad", "S", "kz", ("k2",), ("nope",))
_URV = dict(KE.revoke("rv", "k2", None, ("d2",)), tt=("nope",))
for _name, _more, _want in (
        ("an addition at a head not held", (_UBAD,), ["g1", "k1", "k2"]),
        ("a later change built on it", (_UBAD, KP.add("on", "S", "ky", ("g1", "k1"), ("bad",))), ["g1", "k1", "k2"]),
        ("and its asker removed", (_UBAD, KP.evict("ev", "S", "k2", ("g1", "k1"), ("d2",))), ["g1", "k1"]),
        ("a removal naming a further head not held", (KP.evict("evb", "S", "k2", ("g1", "k1"), ("d2", "nope")),), ["g1", "k1", "k2"]),
        ("a key's own revocation naming a trusted row not held", (_URV,), ["g1", "k1"])):
    KEYS_CASES.append(("named rows, not held: " + _name, wire([_US, _U1, _U2] + list(_more)), "g1", _want))
KP.PERSON_KEYS_CASES += KEYS_CASES


def keys_problems():
    out = []
    for name, rows, person, want in KEYS_CASES:
        rule = RULE if name.startswith("named rows, group") else LS.RULE
        got = sorted(ST.person_keys(CK.concluded(CK.kept(list(ELW.opened(rows))), rule), person))
        if got != want: out.append("%s: keys %r, expected %r" % (name, got, want))
    return out, len(KEYS_CASES)


# ---- two devices A=g1 and B=k1. B asks to remove A (its waiting row cites A's post XA) and lands; A never
# objects; A then asks to remove B (its waiting row names B's landing as a parent and cites it) and lands. Both stay (variant 7; with A's objection, only A stays, variant 5): B's landing is no change
# of the list for a row that has A's request in its own past only where it stands over that row's own past (landing_in_force). Variant 5: A's
# request names B's landing and A's objection; variant 7: A never objected. Every order of arrival.
def edge_rows(objected):
    d = LS.EW
    XA, XB = LS.note("XA", d), LS.note("XB", d, tgt="k1")
    F = dict(LS.WN.opener("F", "k1", LS.POL, "S", ("d1",), target="g1"), at=2 * d)
    hF = dict(LS.WN.receipt("hF", "k1", "F", 3 * d), names=("F", "XA"), cites=("XA",))
    lF = LS.WN.landing("lF", "k1", "F", "hF", "landed", 4 * d)
    N = dict(KP.ans("N", "g1", "F", "raised"), at=5 * d)
    prev = ("lF", "N") if objected else ("lF",)
    E = dict(LS.WN.opener("E", "g1", LS.POL, "S", ("d1",), target="k1"), at=6 * d)
    h = dict(LS.WN.receipt("h", "g1", "E", 7 * d), names=tuple(dict.fromkeys(("E",) + prev + ("lF",))), cites=("lF",), parents=prev)
    l = LS.WN.landing("l", "g1", "E", "h", "landed", 8 * d, prev)
    return [KP.GS, KP.GD1, XA, XB, F, hF, lF] + ([N] if objected else []) + [E, h, l]


_EDGE = [("named rows, edge's case: A never objected, both stay", edge_rows(False), "g1", ["g1", "k1"]),
         ("named rows, edge's case: A objected, only A stays", edge_rows(True), "g1", ["g1"])]
KEYS_CASES += _EDGE
KP.PERSON_KEYS_CASES += _EDGE


def edge_problems():
    out, n = [], 0
    for objected, want in ((True, ["g1"]), (False, ["g1", "k1"])):
        rows = edge_rows(objected)
        for o in orders(rows)[:24]:
            n += 1
            got = sorted(ST.person_keys(CK.concluded(CK.kept(list(o)), LS.RULE), "g1"))
            if got != want: out.append("edge's case (objected=%s): order %s: keys %r, expected %r" % (objected, [r["id"] for r in o], got, want)); break
    return out, n


def run():
    problems, n = [], 0
    for name, rows, rid, k, want in CASES:
        n += 1
        bad = ok_everywhere(rows, rid, k, want)
        if bad:
            problems.append("%s: %s" % (name, "; ".join(bad)))
    for name, rows, votes, want in COUNTS:
        n += 1
        got = voice_met(rows, votes)
        if got != want:
            problems.append("%s: got %r want %r" % (name, got, want))
    n += 1
    for held, want in ((False, "landed"), (True, "landed")):
        if window_out(window_world(held)) != want:
            problems.append("private cited row, held=%s: %r" % (held, window_out(window_world(held))))
        for o in orders(window_world(held))[:24]:
            if window_arrived(o) != window_out(window_world(held)):
                problems.append("private cited row order differs, held=%s" % held)
                break
    # part 2: the answer after each arrival equals scratch, every order, the late trusted row
    late = BASE + [end(("rd",)), RC, RD]
    asks = [("rc", "k2"), ("rd", "k2")]
    for o in orders(late)[:60]:
        n += 1
        m = incremental(o, asks, True)
        if m:
            problems.append("late trusted row, order %s: %s" % ([r["id"] for r in o], m))
            break
    gp, gn = group_problems()
    problems += gp
    n += gn
    wp, wn = wait_problems()
    problems += wp
    n += wn
    tp, tn = table_problems()
    problems += tp
    n += tn
    cp, cn = cites_problems()
    problems += cp
    n += cn
    ep, en = edge_problems()
    problems += ep
    n += en
    kp_, kn = keys_problems()
    problems += kp_
    n += kn
    return problems, n


PLANTS = ["trusted_rows_waited_for", "cited_row_waited_for", "unheld_trusted_reaches", "late_trusted_unnoticed",
          "trusted_past_before_kept", "group_removals_judged_alone", "list_ends_only", "silence_unheld_counts_all", "silence_line3_wide", "cites_on_every_row", "revoke_tt_waited"]


def main():
    install()
    MODE.clear()
    problems, n = run()
    for p in problems:
        print("DIFF", p)
    print("check_named_rows: %d checks, %d differences" % (n, len(problems)))
    killed = 0
    for pl in PLANTS:
        MODE.clear()
        MODE.add(pl)
        if pl == "late_trusted_unnoticed":
            late = BASE + [end(("rd",)), RC, RD]
            asks = [("rc", "k2"), ("rd", "k2")]
            MODE.clear()
            hit = any(incremental(o, asks, False) for o in orders(late)[:60])
        elif pl in ("cites_on_every_row", "revoke_tt_waited"):
            WN.MUT.add(pl)
            hit = bool(cites_problems()[0])
            WN.MUT.discard(pl)
        elif pl.startswith("silence_"):
            WN.MUT.add(pl)
            hit = bool(table_problems()[0])
            WN.MUT.discard(pl)
        elif pl == "list_ends_only":
            WN.MUT.add(pl)
            hit = bool(wait_problems()[0])
            WN.MUT.discard(pl)
        elif pl in ("trusted_rows_waited_for", "cited_row_waited_for"):
            WN.MUT.add("references_are_parents")
            hit = bool(run()[0])
            WN.MUT.discard("references_are_parents")
        elif pl == "group_removals_judged_alone":
            ST.MUT.add(pl)
            hit = bool(group_problems()[0])
            ST.MUT.discard(pl)
        else:
            hit = bool(run()[0])
        MODE.clear()
        killed += bool(hit)
        print("plant %-28s %s" % (pl, "changes a case" if hit else "NO EFFECT"))
    print("%d of %d plants change a case" % (killed, len(PLANTS)))
    return 1 if problems or killed < len(PLANTS) else 0


if __name__ == "__main__":
    sys.exit(main())
