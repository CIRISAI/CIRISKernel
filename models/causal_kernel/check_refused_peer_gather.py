#!/usr/bin/env python3
"""
check_refused_peer_gather.py: the gather for a refused peer (REFUSED_PEER_GATHER.md) answers what the full reading answers.

  1. EVERY CASE of check_refused_peer.py, each row of it asked as the arriving row (held out of the store): the gather's answer is the
     full reading's (refused_peer.take over every row), waits included. The store is a small index that answers the nine questions of the
     table and the past exactly, counts the rows it returns, and raises on a question not in the table or asked twice.
  2. RANDOM WORLDS (seeded): refused people, removed and re-added devices, nodes with ended owners, rooms, proposals, withdrawals, rows
     that reach each other only through rows nobody asked for; each row of each world asked in turn, the answers of a round given in
     shuffled order: the gather's answer is the full reading's.
  3. NO REFUSAL held: one round, one question. A message from someone never refused asks no past question, no RoomRoster, no Namers.
  4. THE ROWS FETCHED are the same when the store grows tenfold with unrelated rows, and when the room's content does.
  5. EVERY QUESTION is one of the table's, none is asked twice, the loop ends (the store raises).
  Run time: the default counts take under five minutes alone; CHECK_FULL=1 runs the full counts (see the end of this file).
  6. PLANTED BREAKS: each question left unasked, each order step skipped, an empty answer read as "not asked", and a past `waits` read as
     `no`, each caught by a named case.
"""
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import check_refused_peer as C  # noqa: E402
import refused_peer as RP  # noqa: E402
import refused_peer_gather as GA  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import window as WN  # noqa: E402

N = C.N


def with_groups(rows):
    """Each row states the name of the roster it is on, as `group`, beside `obj` (a name is not a row id): for a self or voice roster its identity
    key (the founding row's signer; the founding row and each roster row over it); for a room "G.<room>" (its `room`, a proposal's `obj`, the
    `obj` of a roster row of a community; the founding row too)."""
    founds = {r["id"] for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") not in ("self", "key")}
    selfs = {r["id"]: r["signer"] for r in rows if r["kind"] == "offer" and r.get("obj") == r["id"] and r.get("scope") in ("self", "key")}
    out = []
    for r in rows:
        if r["id"] in selfs:
            out.append(dict(r, group=selfs[r["id"]]))
            continue
        if r.get("obj") in selfs and r["kind"] in ("offer", "unseat", "proposal", "open", "accept", "decline", "resignation"):
            out.append(dict(r, group=selfs[r["obj"]]))
            continue
        room = r.get("room") or (r.get("kg") or {}).get("room") or (r.get("obj") if r["kind"] == "proposal" else None)
        if room is None and r.get("obj") in founds and r["kind"] in ("offer", "unseat", "accept", "answer", "cosign", "landing", "open"):
            room = r["obj"]
        out.append(dict(r, group="G." + room) if room is not None and r.get("scope") not in ("self", "key") else r)
    return out


def named(want, row):
    """The full reading names a missing room by its founding id; the gather, by the group id the row states."""
    if want[0] == "waits" and row is not None and want[1] == RP._room(row) and row.get("group"):
        return ("waits", row["group"])
    return want


def full_answer(c, rows):
    S = conclude(rows)
    if isinstance(c["rid"], tuple):
        return C.answer(c, rows)
    return named(RP.take(S, N, c["rid"], c["facts"]), S.by.get(c["rid"]))


def conclude(rows):
    return C.conclude(with_groups(rows))


# ---- the store: a small in-memory index ---------------------------------------------------------------------------------------
LOOKUPS = {                      # question -> the fields of a row it looks up by (the table of the design)
    "Refusals": ("family", "subjects"),
    "Row": ("id",),
    "Ends": ("kind=withdraw", "target"),
    "Owners": ("scope=owner", "obj"),
    "Seats": ("to", "obj"),
    "Roster": ("group",),
    "RoomRoster": ("group",),
    "NamersIn": ("of/answers/target/names", "kind"),
    "IsNamed": ("names", "the known set"),
    "KeyRows": ("kind=rec/revoke", "key", "succ_of"),
    "Contacts": ("scope=owner", "to", "for_key"),
}


ROSTER_KINDS = ("offer", "unseat", "proposal", "open", "accept", "decline", "resignation")   # group:roster and membership:*: no vote, receipt, landing


def dependents(S, ids):
    """The ids and every row that has one of them in its past (a row whose past is not all held is not kept)."""
    ids = set(ids)
    return ids | {i for i in S.by if S.anc[i] & ids}


class Store:
    """The held rows of a world, indexed by the fields the questions look up by. `hide`: the arriving row (not held: no question returns it).
    `absent`: rows whose signer is not proven (absent for every question), `unreadable`: rows whose signer is proven and whose past is not all
    held (listed beside the answers they would have been in, with their signers; nothing else); each with every row that has it in its past.
    `held_back`: rows that land later (`land`). Counts the rows returned; raises on a question not in the table, or asked twice (unless a
    landed row touched it)."""

    def __init__(self, rows, hide=None, S=None, absent=(), unreadable=(), held_back=()):
        full = S if S is not None else conclude(rows)
        self.hide = hide
        self.unread = {}
        drop = set()
        if absent or unreadable:
            gone_a = dependents(full, absent)
            gone_u = dependents(full, unreadable) - gone_a
            self.unread = {i: tuple(sorted(ST.signers(full.by[i]))) for i in gone_u}
            self.unread_rows = [full.by[i] for i in gone_u]
            drop = gone_a | gone_u
        else:
            self.unread_rows = []
        keep = [r for r in full.rows if r["id"] not in drop]
        if drop:
            full = C.conclude(keep)
        self.full = full
        self.back = dependents(full, held_back) if held_back else set()
        self.S = C.conclude([r for r in full.rows if r["id"] not in self.back]) if self.back else full
        self.asked, self.dirty = set(), set()
        self.rows_returned = 0
        self.qlog = []
        self.past_calls = 0
        self.past_pairs = 0
        self.facts = None
        self.last_unreadable = ()
        self._index()

    def _index(self):
        S = self.S
        self.by_id = dict(S.by)
        self._known = None
        ix = {n: {} for n in ("family", "target", "obj", "of", "to", "names", "key", "subject", "group", "unset")}

        def put(n, k, r):
            if k is not None:
                ix[n].setdefault(k, []).append(r)
        for r in S.rows:
            put("family", r.get("family"), r)
            put("obj", r.get("obj"), r)
            put("group", r.get("group"), r)
            for f in ("of", "target", "answers"):
                put("of", r.get(f), r)
            for k in tuple(r.get("to", ())) if not isinstance(r.get("to"), str) else (r["to"],):
                put("to", k, r)
            for n in r["names"]:
                put("names", n, r)
            put("key", r.get("key"), r)
            put("key", r.get("succ_of"), r)
            for s in tuple(r.get("subjects", ())):
                put("subject", s, r)
            if r.get("family") in (RP.REFUSAL, RP.ADMISSION) and not tuple(r.get("subjects", ())):
                put("unset", "all", r)                    # a refusal row that states no subject: given beside every Refusals answer
            if r["kind"] == "withdraw":
                put("target", r.get("target"), r)
        self.ix = ix

    def land(self):
        """The rows held back land (with what they were holding up): the store is now as it stands. -> the rows that landed; the questions
        they touch may be asked again."""
        landed = [r for r in self.full.rows if r["id"] in self.back]
        self.back = set()
        self.S = self.full
        self._index()
        for q in list(self.asked):
            if any(GA.touched_by(q, r) for r in landed):
                self.dirty.add(q)
        return landed

    def _out(self, rs):
        seen, out = set(), []
        for r in rs:
            if r["id"] != self.hide and r["id"] not in seen:
                seen.add(r["id"])
                out.append(dict(r, _c=bool(self.S.C.get(r["id"]))))
        return out

    def known(self):
        cache = self.S.__dict__.setdefault("_known_cache", {})            # the store keeps the known set (a table): one per state of the rows
        key = repr(sorted((self.facts or {}).items(), key=str))
        if key not in cache:
            cache[key] = RP.known_set(self.S, N, self.facts)
        return cache[key]

    def ask(self, q):
        kind, arg = q[0], q[1]
        if kind not in LOOKUPS:
            raise AssertionError("a question not in the table: %r" % (q,))
        if q in self.asked and q not in self.dirty:
            raise AssertionError("a question asked twice: %r" % (q,))
        self.dirty.discard(q)
        self.asked.add(q)
        self.qlog.append(q)
        ix, by = self.ix, self.by_id
        self.last_unreadable = tuple(sorted((r["id"], self.unread[r["id"]]) for r in self.unread_rows
                                            if kind in ("Seats", "Owners", "KeyRows", "Refusals", "Contacts") and self._lookup_match(q, r)))
        if kind == "IsNamed":                                            # yes or no: a held row whose signer is known names it
            ks = self.known()
            return [True] if any(h["id"] != arg and self.S.C.get(h["id"]) and any(x in ks for x in ST.signers(h))
                                 for h in ix["names"].get(arg, [])) else []
        if kind == "Refusals":
            rs = [r for r in ix["subject"].get(arg, []) if r.get("family") in (RP.REFUSAL, RP.ADMISSION)] + ix["unset"].get("all", [])
        elif kind == "Row":
            rs = [by[arg]] if arg in by else []
        elif kind == "Ends":
            rs = ix["target"].get(arg, [])
        elif kind == "Owners":
            rs = [r for r in ix["obj"].get(arg, []) if ST.is_binding(r)]            # bindings only; acceptances come from NamersIn(binding)
        elif kind == "Seats":
            cand = ix["to"].get(arg, []) + ix["obj"].get(arg, [])
            rs = [r for r in cand if r["kind"] in ("offer", "unseat") and not ST.is_binding(r)
                  and (ST.kind_of(by, r.get("obj")) in ST.SELF_KINDS or r.get("scope") == "registered")]
        elif kind in ("Roster", "RoomRoster"):                          # exactly the roster-family rows whose stated group is this
            rs = [r for r in ix["group"].get(arg, []) if r["kind"] in ROSTER_KINDS]
        elif kind == "Contacts":
            rs = [r for r in ix["to"].get(arg, []) if ST.is_binding(r) and r.get("for_key") is not None]
        elif kind == "NamersIn":
            _, i, roles, fams = q
            cand = ix["of"].get(i, []) + (ix["names"].get(i, []) if "cites" in roles else [])
            rs = [r for r in cand if r["kind"] in fams and (
                ("answers" in roles and i in (r.get("of"), r.get("answers")))
                or ("ack" in roles and r.get("of") == i and r["kind"] in ("landing", "receipt"))
                or ("target" in roles and r.get("target") == i) or ("cites" in roles and i in r["names"]))]
        else:                                                           # KeyRows
            rs = [r for r in ix["key"].get(arg, []) if r["kind"] in ("rec", "revoke")]
        out = self._out(rs)
        self.rows_returned += len(out)
        return out

    def _lookup_match(self, q, r):
        """Would the unreadable row r have been in the answer to q."""
        if q[0] == "Seats":
            return GA.touched_by(q, r) and (r["kind"] in ("offer", "unseat") and not ST.is_binding(r))
        return GA.touched_by(q, r)

    def in_past(self, b, As):
        self.past_calls += 1
        self.past_pairs += len(As)
        anc = self.S.anc[b]
        return ["yes" if a in anc else "no" for a in As]


def fetch(store, got, qs, rnd=None):
    for q in qs:
        rs = store.ask(q)
        if rnd is not None:
            rnd.shuffle(rs)
        got[q] = tuple(rs)
        if store.last_unreadable:
            got[("unreadable", q)] = store.last_unreadable
        else:
            got.pop(("unreadable", q), None)


def run(store, node, row, facts, concluded=True, rnd=None, prep=None, landing=None):
    """The loop a caller runs. -> (answer, stats). `prep`: the got of the prepared part (kept by the caller). Answers of a round are given
    in a shuffled order when `rnd` is. `landing`: the round after which the rows the store held back land; the questions they touch are
    asked again before the answer is given."""
    store.facts = facts
    got = dict(prep) if prep else {}
    rounds = 0
    landed = landing is None
    while True:
        if not landed and rounds >= landing:
            rows_landed = store.land()
            landed = True
            if "landing_not_reasked" not in GA.MUT:            # (a planted break: the answers a landed row touches are kept)
                fetch(store, got, [q for q in list(got) if q[0] not in ("past", "unreadable") and any(GA.touched_by(q, r) for r in rows_landed)], rnd)
            continue
        res = GA.step(node, row, facts, got, concluded)
        if res[0] == "answer":
            if not landed:
                rounds = landing
                continue
            return res[1], {"rounds": rounds, "rows": store.rows_returned, "past_calls": store.past_calls, "past_pairs": store.past_pairs,
                            "got": got}
        _, qs, pasts = res
        rounds += 1
        qs, pasts = list(qs), list(pasts)
        if rnd is not None:
            rnd.shuffle(qs)
            rnd.shuffle(pasts)
        fetch(store, got, qs, rnd)
        for b, As in pasts:
            for a, v in zip(As, store.in_past(b, As)):
                got[("past", b, a)] = v
        if rounds > 60:
            raise AssertionError("the loop does not end")


def prepared(store, node, facts, rnd=None):
    """The prepared part: run the node's questions, keep them (the caller keeps them until a row it read changes)."""
    store.facts = facts
    got, rounds = {}, 0
    while True:
        res = GA.prepare(node, facts, got)
        if res[0] == "ready":
            return got, rounds
        _, qs, pasts = res
        rounds += 1
        fetch(store, got, qs)
        for b, As in pasts:
            for a, v in zip(As, store.in_past(b, As)):
                got[("past", b, a)] = v


def gather_answer(c, rows, rnd=None):
    """The gather's answer for case c over `rows`, the arriving row held out; (answer, stats)."""
    S = conclude(rows)
    rid = c["rid"]
    if isinstance(rid, tuple):
        return None, None
    if rid not in S.by:
        return None, None
    st = Store(rows, hide=rid)
    return run(st, N, S.by[rid], c["facts"], bool(S.C.get(rid)), rnd)


# ---- random worlds ------------------------------------------------------------------------------------------------------------
KG = C.KG
KE = C.KE
UR = lambda i, signer, names=(): C.R(i, signer, tuple(names))          # an unrelated row: content nobody asked for


def world(rnd, full=False):
    """(rows, facts): the persons and rooms of the check's world, then at random: the peer's node X with one or two owners, one binding ended,
    a node passed on; a device of p1 on another roster; the removal of p2 and its re-adding (the re-add reached only through content rows),
    N's own owner ended; a private room with voices; a key record and its revocation; refusals (the node's, its owner's, admissions,
    withdrawn); content rows by others that link rows to one another (so the past between two roster rows runs through rows nobody asked for)."""
    p = rnd.random
    mode = rnd.choice(("any", "device", "node", "owner", "room"))
    rows = list(C.BASE)
    rows.append(C.BX)
    if p() < 0.5:
        rows.append(C.BX2)
    if p() < 0.12:
        rows.append(C.BXO)
    if p() < 0.12:
        rows.append(C.BXH)
    if p() < 0.12:
        rows.append(C.BX1)
    if p() < 0.2:
        rows.append(C.BR())
    if p() < 0.3:
        rows.append(C.TA)
    via = p() < 0.4                                                        # the removal and re-add linked through a content row
    if mode == "device" or p() < 0.55:
        prm = C.PRM()
        rows.append(prm)
        if p() < 0.5:
            rd = dict(C.READD)
            if via:
                rows.append(UR("u1", "z", ("prm",)))
                rd = dict(rd, names=("u1",), head=("prm",))
            rows.append(rd)
            if p() < 0.4:
                rows.append(C.PRM2())
    if p() < 0.3:
        rows.append(C.WDR("wbx", "X", "bX", ("PS",)))
    if p() < 0.15:
        rows.append(C.WDR("wbx2", "X", "bX2", ("TS",)) if any(r["id"] == "bX2" for r in rows) else C.WDR("wbn", "o1", "bN", ("bN",)))
    if p() < 0.12:
        rows.append(C.WDR("wbn", "o1", "bN", ("bN",)))
    if p() < 0.4:
        rows += [C.PG, *C.VN, *C.VZ, *C.VM]
    if p() < 0.3:
        rows.append(C.EVH)
    if p() < 0.25:
        rows += [KE.rec("prec", "p1", 1, None, typ="user"), CK.row("rv", "revoke", "p1", ("prec", "PS"), key="p1", ra=None, head=())]
    if p() < 0.2:
        rows.append(KE.rec("rec2", "p2", 1, None, typ="user", names=("PS", "pa2")))
    if p() < 0.3:                                                          # the node bound by a room key as well as by its person
        rows += list(C.RN) + (list(C.RN2) if p() < 0.4 else []) + (list(C.RN3) if p() < 0.2 else [])
    if p() < 0.3:                                                          # the peer's node bound by a room key (alone, or beside its person's binding)
        rows += list(C.RX) + (list(C.RX2) if p() < 0.4 else []) + (list(C.RX3) if p() < 0.2 else [])
    if p() < 0.3:
        rows.append(C.BC)                                                  # t1 is a contact of the node's person
    if p() < 0.3:
        rows.append(C.FT)                                                  # a room o1 and t1 are in
        if p() < 0.4:
            rows.append(ST.unseat("lvt", "o1", "t1", "member", "ft", "group", ("ft",), head=("ft",), cosigners=("y",)))
    if p() < 0.2:
        rows.append(ST.found("fz", "o1", ["o1", "z", "y"], cosigners=("z", "y")))
    if p() < 0.5:
        rows.append(UR("u2", "z", ("PS", "pa4") if p() < 0.5 else ("OS",)))
    if mode == "owner":                                                    # the owner's binding reaches the refusals only through a content row
        rows.append(UR("cbN", "z", ("bN",)))
        rows.append(C.WDR("wbn", "o1", "bN", ("bN",))) if p() < 0.3 else None
    refs = [C.REF] if p() < 0.8 else []
    if mode == "owner":
        refs = [C.RF("rf1", "o1", "p1", ("cbN",))] if p() < 0.7 else [C.REF_O]
        if p() < 0.4:
            refs.append(C.RF("rf2", "o2", "p4", ("cbN", "oa2")))
        if p() < 0.3:
            refs.append(C.WDR("w", "o1", "rf1", ("cbN",)))
        if p() < 0.3:
            refs.append(C.AD("ad2", "o1", ("p4",), ("cbN",), head=("bN",)))
    if p() < 0.25:
        refs.append(C.RF("rf2", "N", "p4"))
    if p() < 0.25:
        refs.append(C.AD("ad1", "N", ("p1", "t1")))
    if p() < 0.2:
        refs.append(C.REF_O)
    if p() < 0.12:
        refs.append(C.AD("ad2", "o1", ("p4",), ("bN",), head=("bN",)))
    if p() < 0.15:
        refs.append(C.RF("rf3", "N", "t1"))
    if p() < 0.15 and refs:
        refs.append(C.WDR("w", rnd.choice(("N", "o1", "z")), refs[0]["id"], ("bN",) if p() < 0.5 else ()))
    rows = [r for r in rows if r is not None]
    ids = {r["id"] for r in rows}
    seen, uniq = set(), []
    for r in rows + refs:
        if r["id"] not in seen and all(n in ids | {x["id"] for x in refs} | seen for n in r["names"] if True):
            seen.add(r["id"])
            uniq.append(r)
    rows = uniq
    facts = {}
    if p() < 0.6:
        facts["room_keys"] = {"rk": rnd.choice(("p1", "p2", "t1", UNREAD_))}
    if p() < 0.4:
        facts.setdefault("room_keys", {}).update({"xk": rnd.choice(("p1", "t1")), "xk2": rnd.choice(("p1", "t1"))})
    if p() < 0.25:
        facts["trusted"] = rnd.choice((["z"], ["t1", "p4"], []))
    v = rnd.choice((None, "dN0", {"dN0", "dM0"}, set(), {"dZ0"}))
    if v is not None:
        facts["voices"] = {"pg": v}
    return (rows, facts, mode) if full else (rows, facts)


UNREAD_ = RP.UNREAD
SIGNERS = ("p1", "p2", "p3", "X", "z", "rk", "o1", "o2", "N", "t1", "p4", "dN1", "dZ1", "fr", "y")


FOCUS = {"device": (("p2", "p3", "p1"), ("prm", "rea", "prm2", "pa2", "pa4", "PS", "ta")),
         "node": (("X", "p1"), ("bX", "bX2", "bXc", "wbx", "PS", "TS", "bXh")),
         "owner": (("p1", "p2", "X"), ("cbN", "bN", "oa2", "OS", "PS")),
         "room": (("p1", "p2", "z"), ("f", "g", "f0", "addp", "H", "PS", "pa2", "prm", "rea"))}


def tests(rnd, rows, count=6, extras=None, mode="any"):
    """The rows asked as arriving: chat rows of random signers naming random held rows (and earlier test rows), some in rooms; proposals
    to random keys; an owner-binding of X; a withdrawal; an eviction; a key record; a roster row; a welcome; a grant."""
    held = [r["id"] for r in rows]
    ids = set(held)
    state = [i for i in held if i in {"PS", "pa2", "pa4", "OS", "oa2", "bN", "bX", "bX2", "TS", "ta", "prm", "rea", "wbx", "u1", "u2", "bXc", "H",
                                      "ev", "prec", "rv", "rec2", "pg", "ft", "fz", "bc", "rbn", "rbx", "rbx2", "rbx3"}]
    out = []
    for i in range(count):
        tid = "t%d" % i
        sg = rnd.choice(SIGNERS)
        pool = [x for x in state if x in ids]
        wrap = 0.5
        if mode in FOCUS:
            sg = rnd.choice(FOCUS[mode][0]) if rnd.random() < 0.8 else sg
            pool = [x for x in FOCUS[mode][1] if x in ids] or pool
            wrap = 0.7
        names = set(rnd.sample(pool, rnd.randrange(0, min(5, len(pool)) + 1))) | {t["id"] for t in out if rnd.random() < 0.3}
        if extras is not None:                                  # a name reaches its row only through a content row nobody asks for
            for x in sorted(names & ids):
                if rnd.random() < wrap:
                    c = "c%d_%s" % (i, x)
                    extras.append(UR(c + "a", "z", (x,)))
                    extras.append(UR(c, "z", (c + "a",)))
                    names.discard(x)
                    names.add(c)
        k = rnd.random()
        if k < 0.45:
            kw = {}
            if rnd.random() < 0.4:
                room = rnd.choice(("f", "g", "f0", "H"))
                kw = {"room": room, "head": (room if room != "f0" or rnd.random() < 0.5 else "addp",)}
                names |= set(kw["head"])
            out.append(C.R(tid, sg, tuple(sorted(names)), **kw))
        elif k < 0.6:
            room = rnd.choice(("pg", "g", "f", "zz"))
            to = rnd.choice(("o1", "o2", "dN1", "dM1", "dZ1", "t1", "dQ", "z", "p2"))
            if room in ids:
                names.add(room)
            out.append(ST.proposal(tid, sg, to, room, room if room in ids else "g", 9, names=tuple(sorted(names | {"g"}))))
        elif k < 0.7:
            out.append(C.BP(for_key=rnd.choice((None, "N", "o1", "o2", "q9"))) | {"id": tid, "signer": rnd.choice(("X", "p1")),
                                                                                       "names": tuple(sorted(names | {"PS"}))})
        elif k < 0.78:
            tg = rnd.choice(held)
            out.append(C.WDR(tid, sg, tg, tuple(sorted(names))))
        elif k < 0.84 and "ev" not in ids:
            out.append(ST.unseat(tid, rnd.choice(("p1", "z")), rnd.choice(("z", "y")), "member", "H", "group", ("H",) + tuple(sorted(names)),
                                 head=("H",), cosigners=("y",)))
        elif k < 0.9:
            out.append(KE.rec(tid, rnd.choice(("p2", "X", "p1")), 1, 5, typ="node", names=tuple(sorted(names))))
        elif k < 0.95:
            out.append(ST.offer(tid, rnd.choice(("p1", "p3")), "p5", "self", "PS", "group", ("pa4",) + tuple(sorted(names)), head=("pa4",),
                                policy="self_roster_add", counted="self", cosigners=("p5", "p2")))
        elif k < 0.98:
            out.append(C.R(tid, sg, tuple(sorted(names)), to=("o1",), family="mls:welcome"))
        else:
            out.append(KG.grant(tid, sg, "stream", "o1", "N", owner="p1", room="g", head=("g",), names=tuple(sorted(names | {"g", "PS"}))))
    return out


def counters(st):
    return (st.rows_returned, st.past_calls, st.past_pairs, len(st.qlog))


def split_run(st, node, row, facts, concluded, rnd=None):
    """The prepared part first (kept, as a caller keeps it), then the arriving row. -> (answer, prep stats, row stats)."""
    pg, prounds = prepared(st, node, facts, rnd)
    m0 = counters(st)
    ans, sx = run(st, node, row, facts, concluded, rnd, prep=pg)
    m1 = counters(st)
    rnds = sx["rounds"]
    return ans, {"rounds": prounds, "rows": m0[0], "calls": m0[1], "pairs": m0[2], "qs": m0[3]}, \
        {"rounds": rnds, "rows": m1[0] - m0[0], "calls": m1[1] - m0[1], "pairs": m1[2] - m0[2], "qs": m1[3] - m0[3],
         "qlog": list(st.qlog[m0[3]:]), "got": sx["got"]}


def from_peer(S, t, facts):
    """Whether the full reading finds row t may be from a refused peer (a yes or a wait for some refused peer): the rows the lines are read for."""
    for P in sorted({p for _, p in RP.refusals(S, N)}):
        if RP.peer_of_signer(S, t["id"], t["signer"], P, facts) != "no" or RP._owners_refused(S, t["id"], t["signer"], [P]):
            return True
    return False


def never_refused(S, t, facts):
    """Whether row t's signer is someone never refused, read over every row held and independently of the gather: it is no refused peer, no key a
    peer's person ever seated (a name on a roster the peer founded), no room key the host binds, no node a peer's person is named an owner of."""
    peers = {p for _, p in RP.refusals(S, N)}
    ks = {t["signer"]}
    rk = (facts.get("room_keys") or {}).get(t["signer"])
    if rk == UNREAD_:                                    # the host holds a binding it cannot read: the row may be a peer's
        return False
    if rk is not None:
        ks.add(rk)
    for b in S.rows:
        if ST.is_binding(b) and b.get("obj") in ks:
            ks |= {x for x in tuple(b.get("to", ())) + tuple(b.get("cosigners", ())) + (b["signer"], b.get("author")) if isinstance(x, str)}
    for k in ks:
        if k in peers:
            return False
        for r in S.rows:
            if r["kind"] in ("offer", "unseat", "proposal", "open") and not ST.is_binding(r) and k in tuple(r.get("to", ())):
                g = S.by.get(r.get("obj"))
                if g is not None and g.get("obj") == g["id"] and g["signer"] in peers:
                    return False
    return True


def new_stats():
    z = lambda: {"n": 0, "rounds": 0, "rows": 0, "calls": 0, "pairs": 0, "qs": 0}
    return {"worlds": 0, "asked": 0, "ordinary": z(), "refused": z(), "prepare": z(), "kinds": {}}


def note(st, key, x):
    d = st[key]
    d["n"] += 1
    for k in ("rounds", "rows", "calls", "pairs", "qs"):
        d[k] = max(d[k], x[k])


def sweep(count=400, seed=7):
    """(2) random worlds: every test row asked as the arriving row (held out), the answers of a round given in shuffled order. -> (problems, stats)"""
    bad, rnd = [], random.Random(seed)
    stats = new_stats()
    for n in range(count):
        rows, facts, mode = world(rnd, True)
        ex = []
        ts = tests(rnd, rows, extras=ex, mode=mode)
        allr = rows + ex + ts
        S = conclude(allr)
        for t in ts:
            if t["id"] not in S.by:
                continue
            want = named(RP.take(S, N, t["id"], facts), S.by[t["id"]])
            st = Store(allr, hide=t["id"])
            got, ps, rs = split_run(st, N, S.by[t["id"]], facts, bool(S.C.get(t["id"])), random.Random(n * 31 + 1))
            stats["asked"] += 1
            stats["kinds"][want[0]] = stats["kinds"].get(want[0], 0) + 1
            if got != want:
                bad.append("world %d row %s (%s signs): gather %r, full %r" % (n, t["id"], t["signer"], got, want))
            note(stats, "ordinary" if never_refused(S, t, facts) else "refused", rs)
            note(stats, "prepare", ps)
        stats["worlds"] += 1
    return bad, stats


# ---- cases where the past between two rows runs through a row nobody asked for ------------------------------------------------
def gap_case(name, rows, rid, facts=None):
    return {"name": name, "rows": C.BASE + list(rows), "rid": rid, "facts": facts or {}, "effects": []}


CU = lambda i, *names: UR(i, "z", names)


def CH(i, *names):
    """Two content rows in a chain: `i` names `i`+'a', which names `names`. (One row would be returned by Namers of the row it names.)"""
    return [UR(i + "a", "z", names), UR(i, "z", (i + "a",))]

READD_GAP = dict(C.READD, names=("cu",), head=("prm",))               # the re-add reaches the removal only through content row cu
ADD_GAP = dict(C.ADD, names=("cuf",))                                  # the addition of p1 to room f0 reaches f0 only through cuf
EW_ = WN.secs("self_roster_evict")
LONE_OP = WN.opener("opx", "p1", "self_roster_evict", "PS", ("pa4",), target="p2")                  # p1 proposes p2's removal by the one-day path
LONE_RC = WN.receipt("rcx", "p1", "opx", 0)
LONE_LD = WN.landing("Lx", "p1", "opx", "rcx", "landed", EW_, ())
GAP_CASES = [
    gap_case("votes: a landed one-day removal of a device is read through the landing (NamersIn), never through the roster rows",
             [C.REF, LONE_OP, LONE_RC, LONE_LD, C.R("r", "p2", C.PAST + ("Lx",))], "r"),
    gap_case("votes: the same removal, no landing yet: the device is still the peer's",
             [C.REF, LONE_OP, LONE_RC, C.R("r", "p2", C.PAST + ("opx", "rcx"))], "r"),
    gap_case("gap: the removal of a device reaches the row only through a content row (target, roster)",
             [C.REF, C.PRM(), *CH("cu", "prm"), C.R("r", "p2", C.PAST + ("cu",))], "r"),
    gap_case("gap: the re-add reaches the removal only through a content row (roster, roster)",
             [C.REF, C.PRM(), *CH("cu", "prm"), READD_GAP, C.R("r", "p2", C.PAST + ("prm", "rea"))], "r"),
    gap_case("gap: a node's binding reaches the row only through a content row (target, bind)",
             [C.REF, C.BX, C.WDR("wbx", "X", "bX", ("PS",)), *CH("cu", "PS", "bX"), C.R("r", "X", ("PS", "cu"))], "r"),
    gap_case("gap: the end of a node's binding reaches the row only through a content row (target, withdrawal)",
             [C.REF, C.BX, C.WDR("wbx", "X", "bX", ("PS",)), *CH("cu", "PS", "bX", "wbx"), C.R("r", "X", ("PS", "cu"))], "r"),
    gap_case("gap: the owner's binding reaches the node's refusal only through a content row (refusal, bind)",
             [*CH("cbN", "bN"), C.RF("rf1", "o1", "p1", ("cbN",)), C.R("r", "p1")], "r"),
    gap_case("gap: an admission of the owner's reaches the owner's binding only through a content row (refusal, bind)",
             [*CH("cbN", "bN"), C.AD("ad1", "o1", ("p1",), ("cbN",), head=("bN",)), C.R("r", "p1")], "r"),
    gap_case("gap: a re-binding reaches the binding it ends only through a content row (bind, bind)",
             [C.REF, C.BX, *CH("cbx", "bX"), ST.offer("bXc", "X", "t1", "owner", "X", "self", ("TS", "cbx"), cosigners=("t1",)),
              C.R("r", "X", ("PS", "bX", "TS", "bXc"))], "r"),
    gap_case("gap: the addition to a room reaches its founding row only through a content row (roster, roster)",
             [C.REF, *CH("cuf", "f0"), ADD_GAP, C.R("r", "p1", ("addp",), room="f0", head=("addp",))], "r"),
    gap_case("gap: the withdrawal of a refusal reaches the owner's binding only through a content row (withdrawal, bind)",
             [C.REF, *CH("cbN", "bN"), C.WDR("w", "o1", "rf1", ("cbN",)), C.R("r", "p1", extra=("w",))], "r"),
    gap_case("gap: a device of the owner signs the refusal, its seat reaches it only through a content row (refusal, roster)",
             [*CH("cu", "bN", "oa2"), C.RF("rf1", "o2", "p1", ("cu",)), C.R("r", "p1")], "r"),
    gap_case("gap: a binding states a device of its author, the device's seat reaches it only through a content row (bind, roster)",
             [C.REF, C.BX, *CH("cx", "oa2"), ST.offer("bXd", "X", "o2", "owner", "X", "self", ("OS", "cx"), cosigners=("o2",), author="o1"),
              C.R("r", "X", ("PS", "bX", "OS", "bXd"))], "r"),
    gap_case("room: the head the row names is the second addition; the first reaches the founding row only through content rows",
             [C.REF, C.F0, *CH("cuf", "f0"), ADD_GAP, ST.offer("add3", "o1", "z", "member", "f0", "group", ("addp",), head=("addp",),
                                                              cosigners=("z", "o1", "p1")),
              C.R("r", "p1", ("add3",), room="f0", head=("add3",))], "r"),
    gap_case("room: the head the row names is the second addition; the first is read from the room's roster, not named",
             [C.REF, C.F0, C.ADD, ST.offer("add3", "o1", "z", "member", "f0", "group", ("addp",), head=("addp",), cosigners=("z", "o1", "p1")),
              C.R("r", "p1", ("add3",), room="f0", head=("add3",))], "r"),
    gap_case("gap: a key record, the revocation of a device, reaches the row only through a content row (target, key)",
             [C.REF, KE.rec("rec2", "p3", 1, None, typ="user", names=("PS", "pa4")),
              CK.row("rv3", "revoke", "p3", ("rec2", "PS"), key="p3", ra=None, head=()), *CH("cu", "rv3"),
              C.R("r", "p3", C.PAST + ("f", "cu"), room="f", head=("f",))], "r"),
]


# ---- the known set in parts; touched_by; rows landing between rounds; rows held and not readable --------------------------------
def known_run(store, part, facts):
    store.facts = facts
    got = {}
    for _ in range(60):
        res = GA.known(part, N, facts, got)
        if res[0] == "set":
            return res[1]
        _, qs, pasts = res
        fetch(store, got, qs)
        for b, As in pasts:
            for a, v in zip(As, store.in_past(b, As)):
                got[("past", b, a)] = v
    raise AssertionError("the known set's loop does not end")


def known_problems(count=40, seed=5):
    """`knows` equals membership in the union of the parts, each part a gather of its own, over random worlds (and the cases' worlds)."""
    bad, rnd = [], random.Random(seed)
    worlds = [(c["rows"], c["facts"]) for c in C.CASES if not isinstance(c["rid"], tuple)][::4]
    for n in range(count):
        rows, facts = world(rnd)
        worlds.append((rows + tests(rnd, rows, 3), facts))
    for wi, (rows, facts) in enumerate(worlds):
        S = conclude(rows)
        st = Store(rows, S=S)
        parts = [("Person",), ("Contacts",), ("Trusted",)] + [("Room", "G." + g) for g in RP.rooms_of(S)]
        sets = {}
        for part in parts:
            got = known_run(Store(rows, S=S), part, facts)
            if part[0] == "Person":
                want = RP.known_person(S, N, facts)
            elif part[0] == "Contacts":
                want = RP.known_contacts(S, N, facts)
            elif part[0] == "Trusted":
                want = RP.known_trusted(facts)
            else:
                want = RP.known_room(S, N, part[1][2:], facts)
            sets[part] = got
            if set(got) != set(want):
                bad.append("world %d: part %r gathered %r, the full reading %r" % (wi, part, sorted(got), sorted(want)))
        union = set().union(*sets.values())
        for k in sorted({r["signer"] for r in rows} | {"fr", "nobody"}):
            if (k in union) != RP.knows(S, N, k, facts):
                bad.append("world %d: knows(%s) is %r, membership in the parts %r" % (wi, k, RP.knows(S, N, k, facts), k in union))
    return bad


def answers_of(store, q):
    rs = store.ask(q)
    return frozenset(r if isinstance(r, bool) else r["id"] for r in rs)


def touch_problems(count=40, seed=9):
    """For random worlds and a random row landing (with the rows that wait for it): a question whose answer changed is one `touched_by` names,
    for a row among those that landed; and a part of the known set that changed is one `touched_by_part` names."""
    bad, rnd = [], random.Random(seed)
    # a fixed scenario: the landing of a one-day removal is the row the NamersIn answer gains
    rowsL = C.BASE + [C.REF, LONE_OP, LONE_RC, LONE_LD, C.R("r", "p2", C.PAST + ("Lx",))]
    SL = conclude(rowsL)
    q = ("NamersIn", "opx", GA.VOTE_ROLES, GA.VOTE_FAMILIES)
    if answers_of(Store(rowsL, hide="r", S=SL), q) == answers_of(Store(rowsL, hide="r", S=SL, held_back=("Lx",)), q) or not GA.touched_by(q, SL.by["Lx"]):
        bad.append("the landing of a one-day removal does not change NamersIn(opener), or touched_by does not name it")
    for n in range(count):
        rows, facts = world(rnd)
        ts = tests(rnd, rows, 4)
        allr = rows + ts
        S = conclude(allr)
        t = next((x for x in ts if x["id"] in S.by), None)
        if t is None:
            continue
        stq = Store(allr, hide=t["id"], S=S)
        run(stq, N, S.by[t["id"]], facts, bool(S.C.get(t["id"])))
        qs = list(stq.qlog)
        cands = [r["id"] for r in S.rows if r["id"] != t["id"] and t["id"] not in dependents(S, {r["id"]}) and r["id"] not in S.anc[t["id"]]]
        if not cands:
            continue
        for X in rnd.sample(cands, min(3, len(cands))):
            full = Store(allr, hide=t["id"], S=S)
            before = Store(allr, hide=t["id"], S=S, held_back=(X,))
            full.facts = before.facts = facts
            landed = [r for r in S.rows if r["id"] in dependents(S, {X})]
            for q in qs:
                if answers_of(full, q) != answers_of(before, q) and not any(GA.touched_by(q, r) for r in landed):
                    bad.append("world %d: row %s landing changed %r and touched_by does not name it" % (n, X, q))
            parts = [("Person",), ("Contacts",)] + [("Room", "G." + g) for g in RP.rooms_of(S)]
            for part in parts:
                a = known_run(Store(allr, S=S), part, facts)
                b = known_run(Store(allr, S=S, held_back=(X,)), part, facts)
                if a != b and not any(GA.touched_by_part(part, r) for r in landed):
                    bad.append("world %d: row %s landing changed part %r and touched_by_part does not name it" % (n, X, part))
    return bad


def landing_problems(count=60, seed=13):
    """Rows landing between two rounds, the touched answers re-asked: the answer is the full reading of the last store."""
    bad, rnd = [], random.Random(seed)
    for n in range(count):
        rows, facts, mode = world(rnd, True)
        ex = []
        ts = tests(rnd, rows, extras=ex, mode=mode)
        allr = rows + ex + ts
        S = conclude(allr)
        for t in ts[:3]:
            if t["id"] not in S.by:
                continue
            cands = [r["id"] for r in S.rows if r["id"] != t["id"] and r["id"] not in S.anc[t["id"]] and t["id"] not in dependents(S, {r["id"]})]
            if not cands:
                continue
            X = rnd.choice(cands)
            want = named(RP.take(S, N, t["id"], facts), S.by[t["id"]])
            st = Store(allr, hide=t["id"], S=S, held_back=(X,))
            try:
                pg, _ = prepared(st, N, facts)
                got, _ = run(st, N, S.by[t["id"]], facts, bool(S.C.get(t["id"])), random.Random(n), prep=pg, landing=rnd.choice((0, 1, 2, 4)))
            except AssertionError as e:
                bad.append("world %d row %s landing %s: %s" % (n, t["id"], X, e))
                continue
            if got != want:
                bad.append("world %d row %s, %s landing between rounds: gather %r, the last store's full reading %r" % (n, t["id"], X, got, want))
    return bad


def unproven(S, k):
    """A key the store cannot have proven: nobody's seat, no roster of its own, no node bound, not the node."""
    if k == N:
        return False
    for r in S.rows:
        to = r.get("to", ())
        if k in ((to,) if isinstance(to, str) else tuple(to)) and r["kind"] in ("offer", "unseat", "proposal"):
            return False
        if r["kind"] == "offer" and r.get("obj") == k:
            return False
    return True


def unreadable_wants(S, t, X, node_keys, refs_in_force=True):
    """The waits rule 4 gives, stated from the rows alone: the unreadable rows (X and what waits on it) that wait the arriving row."""
    U = [S.by[i] for i in dependents(S, {X})]
    K = t["signer"]
    hits = []
    for u in U:
        sg = set(ST.signers(u))
        for kind in ("Seats", "Owners", "KeyRows") if refs_in_force else ():
            if K in sg and GA.touched_by((kind, K), u) and (kind != "Seats" or u["kind"] in ("offer", "unseat") and not ST.is_binding(u)):
                hits.append(u["id"])
        if u.get("family") in (RP.REFUSAL, RP.ADMISSION) and N in tuple(u.get("subjects", ())) and node_keys & sg:
            hits.append(u["id"])
    return sorted(set(hits))


def unreadable_problems(count=80, seed=17):
    """A row held and not readable: ABSENT where its signer is not proven (every question), LISTED where it is proven and its past is not all
    held. The gather waits only where rule 4 says (Seats, Owners, KeyRows of the arriving row's signer that the row's signer signed; Refusals the node
    or its live owner signed) and otherwise reads the store without it. The direction of each absence is checked: leaving a row out turns
    a not-taken or waiting row into a taken one in `flips` cases, shown."""
    bad, rnd = [], random.Random(seed)
    flips = []
    for n in range(count):
        rows, facts, mode = world(rnd, True)
        ex = []
        ts = tests(rnd, rows, extras=ex, mode=mode)
        allr = rows + ex + ts
        S = conclude(allr)
        for t in ts[:3]:
            if t["id"] not in S.by:
                continue
            tid = t["id"]
            cands = [r["id"] for r in S.rows if r["id"] != tid and r["id"] not in S.anc[tid] and tid not in dependents(S, {r["id"]})
                     and "~" not in r["id"]]
            if not cands:
                continue
            mode_ = rnd.choice(("absent", "unreadable"))
            if mode_ == "absent":                                  # a row whose signer is not proven
                cands = [i for i in cands if unproven(S, S.by[i]["signer"]) and not set(ST.signers(S.by[i])) & {"o1", "p1", "N"}]
                if not cands:
                    continue
            X = rnd.choice(cands)
            gone = dependents(S, {X})
            S2 = conclude([r for r in S.rows if r["id"] not in gone])
            if tid not in S2.by:
                continue
            base = named(RP.take(S2, N, tid, facts), S2.by[tid])
            with_ = named(RP.take(S, N, tid, facts), S.by[tid])
            nk = RP.n_keys(S2, N, facts)
            hits = unreadable_wants(S, t, X, nk, bool(RP.refusals(S2, N))) if mode_ == "unreadable" else []              # (the flag of the arriving row is no part of rule 4)
            st = Store(allr, hide=tid, S=S, absent=(X,) if mode_ == "absent" else (), unreadable=(X,) if mode_ == "unreadable" else ())
            got, _ = run(st, N, S2.by[tid], facts, bool(S2.C.get(tid)), random.Random(n))
            if hits:
                if got[0] != "waits" or got[1] not in hits:
                    bad.append("world %d row %s, %s unreadable: wants a wait on one of %r, got %r" % (n, tid, X, hits, got))
            elif got != base:
                bad.append("world %d row %s, %s %s: gather %r, the store without it %r" % (n, tid, X, mode_, got, base))
            if not hits and with_[0] != "taken" and base[0] == "taken":
                flips.append((n, tid, X, mode_, with_, base))
    unreadable_problems.flips = flips
    return bad


# the only refusal held is one that is not readable, by who signed it: (name, rows, the arriving row, facts, unreadable, the answer)
LONE_UNREADABLE = [
    ("rule 4: the only refusal held is not readable and the node's owner signed it: every row waits on it",
     C.BASE + [C.RF("rf9", "o1", "p1", ("bN",)), C.R("m1", "z")], "m1", {}, ("rf9",), ("waits", "rf9")),
    ("rule 4: the only refusal held is not readable and the node signed it: every row waits on it",
     C.BASE + [C.RF("rf9", "N", "p1", ("bN",)), C.R("m1", "z")], "m1", {}, ("rf9",), ("waits", "rf9")),
    ("rule 4: the only refusal held is not readable and a stranger signed it: it is absent, the row is taken",
     C.BASE + [C.RF("rf9", "z", "p1", ("bN",)), C.R("m1", "p1")], "m1", {}, ("rf9",), ("taken",)),
    ("rule 4: a refusal and a key record the signer signed are both not readable: the signer's row waits on its own record first",
     C.BASE + [C.RF("rf9", "o1", "p1", ("bN",)), KE.rec("rz9", "o2", 1, None, typ="user", names=("OS", "oa2")), C.R("m1", "o2")], "m1", {},
     ("rf9", "rz9"), ("waits", "rz9")),
]
# a past the store answers with a gap: (the case of check_refused_peer.py, b, a, the row not held)
GAP_PAST = ("a row concurrent with the removal of its device is the peer's", "prm", "gapx")


# ---- a gap behind `prev` (CC 3.1.3.2 "The series": a content row does not wait for a row it names this way) -----------------------
ERASE_ = lambda i, signer, past, **kw: CK.row(i, "note", signer, tuple(past), family="erasure", target="PS", **kw)
# (name, rows, row id, facts, the row the store says is not held, wanted answer: None = the full reading's, a tuple = that answer)
PREV_CASES = [
    ("prev: a content row whose only gap is behind prev is read over the rows held (the device's removal is not in its past: the peer's)",
     C.BASE + [C.REF, C.PRM(), C.R("r", "p2", series_prev=("gapx",))], "r", {}, "gapx", C.NOT("rf1")),
    ("prev: the same row from a person never refused is taken without a past question", C.BASE + [C.REF, C.R("r", "t1", ("TS",), series_prev=("gapx",))], "r", {}, "gapx",
     C.TAKEN),
    ("prev: a content row of a room both are in, the only gap behind prev: taken", C.BASE + [C.REF, C.R("r", "p1", ("f",), room="f", head=("f",), series_prev=("gapx",))],
     "r", {}, "gapx", C.TAKEN),
    ("prev: a content row with a gap NOT behind prev (the store names a row the row does not name as prev) waits on it",
     C.BASE + [C.REF, C.PRM(), C.R("r", "p2", series_prev=("gapy",))], "r", {}, "gapx", C.WAITS("gapx")),
    ("prev: a content row with no prev at all waits on the gap, as before", C.BASE + [C.REF, C.PRM(), C.R("r", "p2")], "r", {}, "gapx", C.WAITS("gapx")),
    ("prev: a row that is no content row (an erasure) waits on a gap behind its prev too", C.BASE + [C.REF, C.PRM(), ERASE_("r", "p2", C.PAST, series_prev=("gapx",))],
     "r", {}, "gapx", C.WAITS("gapx")),
]


def prev_problems():
    """Each case: the store answers every past question of the arriving row with a wait on `x`; the answer is the one wanted, and for a row whose gap
    is behind prev, the full reading's over the rows held."""
    bad = []
    for name, rows, rid, facts, x, want in PREV_CASES:
        S = conclude(rows)
        st = _with_gaps(Store(rows, hide=rid, S=S), [[rid, "*", x]])
        got, _ = run(st, N, S.by[rid], facts, bool(S.C.get(rid)))
        if got != named(want, S.by[rid]):
            bad.append("%s: gather %r, wants %r" % (name, got, want))
        if x in tuple(S.by[rid].get("series_prev", ())) and GA.is_content(S.by[rid]):
            full = named(RP.take(S, N, rid, facts), S.by[rid])
            if got != full:
                bad.append("%s: gather %r, the full reading over the rows held %r" % (name, got, full))
    return bad


def prev_equal_problems(worlds=12):
    """The argument for the prev rule: for a content row whose only gap is behind prev, the gather's answer is the answer of the SAME row with that
    predecessor left out (not named at all, no gap), whatever the store holds. So a row gains nothing by naming a row that is missing: its signer could
    always have signed it without naming it. Over every content case of check_refused_peer.py and random worlds."""
    bad, n, rnd = [], 0, random.Random(5)
    work = [(c["name"], c["rows"], c["rid"], c["facts"]) for c in C.CASES if not isinstance(c["rid"], tuple)]
    for k in range(worlds):
        rows, facts, mode = world(rnd, True)
        ex = []
        ts = tests(rnd, rows, extras=ex, mode=mode)
        allr = rows + ex + ts
        S0 = conclude(allr)
        for t in ts[:3]:
            if t["id"] in S0.by:
                work.append(("world %d row %s" % (k, t["id"]), allr, t["id"], facts))
    for name, rows, rid, facts in work:
        S = conclude(rows)
        if rid not in S.by or not GA.is_content(S.by[rid]):
            continue
        r = S.by[rid]
        flag = bool(S.C.get(rid))
        with_gap = dict(r, series_prev=("gapx",))
        a, _ = run(_with_gaps(Store(rows, hide=rid, S=S), [[rid, "*", "gapx"]]), N, with_gap, facts, flag)
        b, _ = run(Store(rows, hide=rid, S=S), N, r, facts, flag)
        n += 1
        if a != b:
            bad.append("%s: with a gap behind prev %r, without the predecessor %r" % (name, a, b))
    prev_equal_problems.n = n
    return bad


def gap_direction_problems(step=1):
    """What the rows behind prev can change (shown, the one place the answer can become more permissive is stated). For each case of
    check_refused_peer.py whose arriving row is a content row, each held row h (the refusals in force unchanged): with h and every row that has it in
    its past NOT held and the row naming a row that has h in its past through prev alone (the gap), against the same rows all held. A row taken with the
    gap and not taken with the rows held is a PERMISSIVE pair. The check asserts that every permissive pair has a seat or a binding (an offer) as h:
    the absence of a removal, a withdrawal, an end, a key record or a plain row only ever makes the answer the same or stricter. The permissive
    pairs are the rows that place the signer or its node or re-add a removed device: the same as any such row not yet held (the answer is for now)."""
    bad, perm, n = [], [], 0
    for ci, c in enumerate(C.CASES):
        rid = c["rid"]
        if isinstance(rid, tuple):
            continue
        r = next((x for x in c["rows"] if x["id"] == rid), None)
        if r is None or r["kind"] != "note" or not GA.is_content(r):
            continue
        S = conclude(c["rows"])
        if rid not in S.by:
            continue
        for hi, h in enumerate(sorted(S.by)):
            if h == rid or (ci + hi) % step:
                continue
            X = CK.row("xprev", "note", r["signer"], (h,), family="chat:message")
            full = [x for x in c["rows"] if x["id"] != rid] + [X, dict(r, names=tuple(r["names"]) + ("xprev",))]
            Sf = conclude(full)
            if rid not in Sf.by:
                continue
            dep = dependents(Sf, {h, "xprev"}) - {rid}
            clo, todo = set(), list(r["names"])
            while todo:
                y = todo.pop()
                if y not in clo:
                    clo.add(y)
                    todo += list(Sf.by[y]["names"]) if y in Sf.by else []
            if clo & dep:
                continue
            gap = [x for x in full if x["id"] not in dep and x["id"] != rid] + [r]
            Sg = conclude(gap)
            if RP.refusals(Sg, N) != RP.refusals(Sf, N) or RP.unstated(Sg, N) != RP.unstated(Sf, N):
                continue                        # (the refusals themselves are not what is under test)
            n += 1
            a_gap, a_full = RP.take(Sg, N, rid, c["facts"]), RP.take(Sf, N, rid, c["facts"])
            if a_gap[0] == "taken" and a_full[0] != "taken":
                perm.append((c["name"], h))
                if S.by[h]["kind"] != "offer":
                    bad.append("gap behind prev: hiding %s (kind %s) made %r into Taken, case %r" % (h, S.by[h]["kind"], a_full, c["name"]))
    gap_direction_problems.n, gap_direction_problems.perm = n, perm
    return bad


def rule4_cases():
    """Unit cases of rule 4: an unreadable row of each question kind; a stranger's proven row that claims K, or that the refused person signs
    alone about K, never makes K's row wait."""
    bad = []
    base = C.BASE + [C.REF]

    def one(name, extra, unread, row, want_waits, absent=()):
        rows = base + extra + [row]
        S = conclude(rows)
        st = Store(rows, hide=row["id"], S=S, unreadable=unread, absent=absent)
        S2 = conclude([r for r in S.rows if r["id"] not in dependents(S, set(unread) | set(absent))])
        got, _ = run(st, N, S.by[row["id"]], {}, True)
        if want_waits is True:
            ok = got[0] == "waits" and got[1] in unread
        elif want_waits is False:
            ok = got == named(RP.take(S2, N, row["id"], {}), S.by[row["id"]]) and not (got[0] == "waits" and got[1] in unread)
        if not ok:
            bad.append("rule 4, %s: got %r" % (name, got))
    # the unreadable refusal is the ONLY one held: the node's owner is still read, and its key's refusal makes the row wait
    for name, rows, rid, facts, unread, want in LONE_UNREADABLE:
        S = conclude(rows)
        got, _ = run(Store(rows, hide=rid, S=S, unreadable=unread), N, S.by[rid], facts, True)
        if got != want:
            bad.append("%s: got %r, wants %r" % (name, got, want))
    r = C.R("r", "p2")
    one("a seat of the signer by the signer (Seats): the signer's row waits", [ST.offer("pa9", "p1", "p2", "self", "PS", "group", ("pa4",), head=("pa4",),
        policy="self_roster_add", counted="self", cosigners=("p2", "p3"))], ("pa9",), r, True)
    one("a seat of the signer claimed by a stranger alone (z signs): no wait", [ST.offer("pa9", "z", "p2", "self", "PS", "group", ("pa4",), head=("pa4",),
        policy="self_roster_add", counted="self", cosigners=("z",))], ("pa9",), r, False)
    one("a seat of the signer that the refused person signs alone: no wait", [ST.offer("pa9", "p1", "p2", "self", "PS", "group", ("pa4",), head=("pa4",),
        policy="self_roster_add", counted="self")], ("pa9",), r, False)
    one("a key record of the signer, signed by the signer (KeyRows): the signer's row waits", [KE.rec("rec9", "p2", 1, None, typ="user", names=("PS", "pa2"))],
        ("rec9",), C.R("r", "p2"), True)
    one("a key record of the signer that a stranger signs: no wait", [CK.row("rec9", "rec", "z", ("PS",), key="p2", n=1, end=None, typ="user")],
        ("rec9",), C.R("r", "p2"), False)
    one("an ownership of the signer node, signed by the node (Owners): the node's row waits", [C.BX], ("bX",), C.R("r", "X", ("PS",)), True)
    one("a refusal the node signed, unreadable (Refusals): every row waits", [], ("rf1",), C.R("r", "z"), True)
    one("a refusal a stranger signed, unreadable: absent", [C.RF("rf9", "z", "p1")], ("rf9",), C.R("r", "p1"), False)
    one("a row of an unproven signer: absent for every question", [C.R("u9", "z")], (), C.R("r", "p1"), False, absent=("u9",))
    return bad


def special_growth_problems():
    """1,000 content rows that name the head a widening made, 1,000 rows of an agent citing one grant, 1,000 fresh keys naming one post: no
    count of rows fetched changes."""
    bad = []
    cases = {c["name"]: c for c in C.CASES}
    g = [c for c in GAP_CASES if c["name"].startswith("room: the head the row names is the second addition; the first reaches")][0]
    kg = cases["1: a room key grant from the peer to the node in a shared room: taken"]
    fresh = cases["5: a fresh key names the post: not taken"]

    def measure(c, extra):
        S = conclude(c["rows"] + extra)
        st = Store(c["rows"] + extra, hide=c["rid"], S=S)
        a, ps, rs = split_run(st, N, S.by[c["rid"]], c["facts"], bool(S.C.get(c["rid"])))
        return a, st.qlog, st.rows_returned, st.past_calls, st.past_pairs
    contents = [C.R("hc%d" % i, "o1" if i % 2 else "p1", ("add3",), room="f0", head=("add3",)) for i in range(1000)]
    agents = [C.R("ag%d" % i, "agentk", ("g1",)) for i in range(1000)]
    keys = [C.R("fk%d" % i, "w%d" % i, ("c0",)) for i in range(1000)]
    for name, c, extra in (("1,000 content rows naming the head of a widening", g, contents), ("1,000 rows of an agent citing one grant", kg, agents),
                           ("1,000 fresh keys naming one post", fresh, keys)):
        if measure(c, []) != measure(c, extra):
            bad.append("%s: the questions or rows fetched changed" % name)
    return bad


# ---- the fixture: every round of every gather, for Persist's store and the crate to replay ----------------------------------------
def _q(q):
    """A question as [kind, args...]; the roles and families of a vote question (the same for every one) as "@roles", "@families" (the header of
    the file gives them), any others as lists."""
    ref = {GA.VOTE_ROLES: "@roles", GA.VOTE_FAMILIES: "@families"}
    return [q[0]] + [ref.get(x, list(x)) if isinstance(x, tuple) else x for x in q[1:]]


def _logged(call, store, got, final):
    """Run a gather step by step as the store would, writing each round: the questions in order, the ids of the rows that answered each (an
    IsNamed answer is [true] or []), the ids unreadable beside each, then the in_past answers. -> (rounds, the last result)."""
    rounds = []
    for _ in range(80):
        res = call(got)
        if res[0] in final:
            return rounds, res
        qs = list(res[1])
        pasts = list(res[2]) if len(res) > 2 else []
        rd = {"questions": [], "answers": [], "unreadable": [], "pasts": []}
        for q in qs:
            rs = store.ask(q)
            got[q] = tuple(rs)
            rd["questions"].append(_q(q))
            rd["answers"].append([x if isinstance(x, bool) else x["id"] for x in rs])
            if store.last_unreadable:
                got[("unreadable", q)] = store.last_unreadable
            rd["unreadable"].append([[i, list(sg)] for i, sg in store.last_unreadable])
        for b, As in pasts:
            ans = store.in_past(b, As)
            for a, v in zip(As, ans):
                got[("past", b, a)] = v
            rd["pasts"].append([b, As, [v if isinstance(v, str) else list(v) for v in ans]])
        if not any(rd["unreadable"]) and "unreadable" in rd:
            del rd["unreadable"]                               # (written only where some answer lists an unreadable row)
        if not rd["pasts"]:
            del rd["pasts"]
        rounds.append(rd)
    raise AssertionError("a gather does not end")


def _with_gaps(store, gaps):
    """The store, its answer to each past question (b, a) of `gaps` ([[b, a, x]]) a wait on the row x."""
    plain, at = store.in_past, {(b, a): x for b, a, x in gaps}
    wild = {b: x for b, a, x in gaps if a == "*"}                  # "*": every row asked of in b's past
    store.in_past = lambda b, As: [("waits", at[(b, a)]) if (b, a) in at else ("waits", wild[b]) if b in wild else v
                                   for a, v in zip(As, plain(b, As))]
    return store


def transcript(rows, rid, facts, absent=(), unreadable=(), gaps=()):
    """The store (rows held, the arriving row `rid` not held), node, facts; the rounds of prepare, of each part of the known set, of the arriving row."""
    S = conclude(rows)
    out = {}
    st = _with_gaps(Store(rows, hide=rid, S=S, absent=absent, unreadable=unreadable), gaps)
    st.facts = facts
    prep = {}
    prounds, pres = _logged(lambda g: GA.prepare(N, facts, g), st, prep, ("ready", "waits"))
    out["prepare"] = {"rounds": prounds, "refusals": [list(x) for x in pres[1]] if pres[0] == "ready" else None,
                      "waits": pres[1] if pres[0] == "waits" else None}
    parts = {}
    for part in [("Person",), ("Contacts",), ("Trusted",)] + [("Room", "G." + g) for g in RP.rooms_of(S)]:
        ps = Store(rows, S=S)
        ps.facts = facts
        rounds, res = _logged(lambda g: GA.known(part, N, facts, g), ps, {}, ("set", "waits"))
        parts["/".join(part)] = {"rounds": rounds, "set": sorted(res[1])}
    out["parts"] = parts
    if rid is not None and rid in S.by:
        row = S.by[rid]
        got = dict(prep)
        rounds, res = _logged(lambda g: GA.step(N, row, facts, g, bool(S.C.get(rid))), st, got, ("answer",))
        out["step"] = {"rounds": rounds, "answer": list(res[1])}
    return out


def _signature(c):
    """What a case asks and what comes back, as the gather sees it: every round's questions, whether each answer held rows, the rows asked of in the past,
    and the answer. Two cases with one signature are one case for a replay of the gather (their rows differ only in what no question reached)."""
    import json
    r = lambda rounds: [[x["questions"], [bool(y) for y in x["answers"]], [p[0] for p in x.get("pasts", [])]] for x in rounds]
    return json.dumps([r(c["prepare"]["rounds"]), r(c["step"]["rounds"]) if "step" in c else None,
                       {k: r(v["rounds"]) for k, v in c["parts"].items()}, c.get("step", {}).get("answer")])


LIMIT = 4_500_000


def fixture(with_refs, worlds=60, seed=21):
    """The cases of check_refused_peer.py and about 60 random worlds (fixed seed), and a few with a row held and not readable: for each, the rows, the
    node, the host's facts, and every round of prepare, of each part of the known set and of the arriving row (questions in order, the ids that
    answered, the unreadable ids, the in_past answers) and the final answer. The crate and Persist's store replay it."""
    cases = []

    def enc(rows, rid):
        refs = {}
        S = conclude(rows)
        marked = [dict(r, kg=dict(r["kg"], owner_row=False)) if "kg" in r else r for r in S.rows]
        marked = [dict(r, identity=tuple(r.get("identity") or ()) + ("user",)) if ST.founds_itself(r) and r.get("scope") == "self"
                  and "user" not in (r.get("identity") or ()) else r for r in marked]
        wrows = with_refs(marked, refs)
        return wrows, refs, sorted(r["id"] for r in S.rows if S.C.get(r["id"]))

    def add(name, rows, rid, facts, **kw):
        wrows, refs, conc = enc(rows, rid)
        cases.append({"name": name, "rows": wrows, "refs": refs, "concluded": conc, "node": N, "arriving": rid,
                      "room_keys": [[k, v] for k, v in (facts.get("room_keys") or {}).items()],
                      "voices": [[k, v if isinstance(v, str) else sorted(v)] for k, v in (facts.get("voices") or {}).items()],
                      "trusted": sorted(facts.get("trusted") or ()), **kw, **transcript(rows, rid, facts, **{k: v for k, v in kw.items() if k in ("absent", "unreadable", "gaps")})})
    seen, left_out = set(), 0
    for c in C.CASES + GAP_CASES:
        if not isinstance(c["rid"], tuple):
            add(c["name"], c["rows"], c["rid"], c["facts"])
            sig = _signature(cases[-1])
            if sig in seen:                                   # the same questions, rounds and answers as an earlier case: a repeat for the gather
                cases.pop()
                left_out += 1
            seen.add(sig)
    for name, rows, rid, facts, unread, want in LONE_UNREADABLE:   # never left out as a repeat: what is unreadable is the point
        add(name, rows, rid, facts, unreadable=list(unread))
        assert cases[-1]["step"]["answer"] == list(want), name
    c = next(c for c in C.CASES if c["name"] == GAP_PAST[0])
    add("a past that is a gap: the row waits on the row not held", c["rows"], c["rid"], c["facts"], gaps=[[c["rid"], GAP_PAST[1], GAP_PAST[2]]])
    assert cases[-1]["step"]["answer"] == ["waits", GAP_PAST[2]], cases[-1]["step"]["answer"]
    for name, rows, rid, facts, x, want in PREV_CASES:
        add(name, rows, rid, facts, gaps=[[rid, "*", x]])
        assert cases[-1]["step"]["answer"] == list(want), (name, cases[-1]["step"]["answer"])
    import json
    size = len(json.dumps(cases, separators=(",", ":")))
    rnd = random.Random(seed)
    for n in range(worlds):
        if size > LIMIT:                                       # the file stays near 3 MB: the worlds go, never the detail of a case
            break
        rows, facts, mode = world(rnd, True)
        ex = []
        ts = tests(rnd, rows, extras=ex, mode=mode)
        allr = rows + ex + ts
        S = conclude(allr)
        t = next((x for x in ts if x["id"] in S.by), None)
        if t is None:
            continue
        kw = {}
        if n % 6 == 0:                                         # a row held and not readable, or absent
            tid = t["id"]
            cands = [r["id"] for r in S.rows if r["id"] != tid and r["id"] not in S.anc[tid] and tid not in dependents(S, {r["id"]}) and "~" not in r["id"]]
            if cands:
                kw = {"unreadable": (rnd.choice(cands),)} if n % 12 == 0 else {"absent": (rnd.choice(cands),)}
        add("world %d (%s)" % (n, mode), allr, t["id"], facts, **{k: list(v) for k, v in kw.items()})
        size += len(json.dumps(cases[-1], separators=(",", ":")))
    return {"source": "models/causal_kernel/check_refused_peer_gather.py", "node": N, "repeats_left_out": left_out, "roles": list(GA.VOTE_ROLES), "families": list(GA.VOTE_FAMILIES),
            "cases": cases}



# ---- the six points ------------------------------------------------------------------------------------------------------------
def grow(rows, rnd, factor=10):
    """The same rows with `factor` times as many unrelated ones: content of other keys in other rooms, the content of the rooms the world
    has (rows of a room, by its members, that name nothing the questions ask about), other persons' rosters and nodes."""
    out = list(rows)
    n0 = len(rows)
    for i in range(n0 * (factor - 1)):
        k = rnd.randrange(5)
        sg = "w%d" % rnd.randrange(30)
        if k == 0:
            out.append(C.R("gx%d" % i, sg, (), room="f", head=("f",)) if "f" in {r["id"] for r in rows} else UR("gx%d" % i, sg))
        elif k == 1:
            out.append(UR("gx%d" % i, sg, ("gx%d" % (i - 1),) if i and rnd.random() < 0.5 and any(r["id"] == "gx%d" % (i - 1) for r in out) else ()))
        elif k == 2:
            out.append(ST.offer("gxs%d" % i, sg, (sg,), "self", "@", "self"))
        elif k == 3:
            out.append(ST.found("gxr%d" % i, sg, [sg, "w%d" % rnd.randrange(30)], cosigners=()))
        else:
            out.append(C.R("gx%d" % i, rnd.choice(("p1", "o1", "z", "t1")), (), room=rnd.choice(("f", "g")), head=("f",))
                       if False else UR("gx%d" % i, rnd.choice(("z", "t1", "p4"))))
    seen = set()
    return [r for r in out if not (r["id"] in seen or seen.add(r["id"]))]


def property_problems(count=40, seed=3, growth=True):
    """Points 3, 4 and 5 over cases and worlds."""
    bad, rnd = [], random.Random(seed)
    # 3. no refusal held: one round, one question
    rows = [r for r in C.BASE] + [C.R("m1", "p1"), C.R("m2", "z")]
    S = conclude(rows)
    for mid in ("m1", "m2"):
        st = Store(rows, hide=mid)
        got, sx = run(st, N, S.by[mid], {})
        if got != ("taken",) or sx["rounds"] != 1 or len(st.qlog) != 1 or st.qlog != [("Refusals", N)] or st.past_calls:
            bad.append("no refusal held: %r after %d rounds, questions %r" % (got, sx["rounds"], st.qlog))
    # 5. a question not in the table, and one asked twice, are refused by the store
    st = Store(rows, hide="m1")
    for q, why in ((("Everything", "x"), "a question not in the table"),):
        try:
            st.ask(q)
            bad.append("the store answered %s" % why)
        except AssertionError:
            pass
    st.ask(("Row", "OS"))
    try:
        st.ask(("Row", "OS"))
        bad.append("the store answered a question twice")
    except AssertionError:
        pass
    for n in range(count):
        rows, facts, mode = world(rnd, True)
        ex = []
        ts = tests(rnd, rows, extras=ex, mode=mode)
        allr = rows + ex + ts
        S = conclude(allr)
        S2 = None
        if growth:
            big = grow(allr, random.Random(n))
            S2 = conclude(big)
        for t in ts:
            if t["id"] not in S.by:
                continue
            st = Store(allr, hide=t["id"], S=S)
            a1, ps1, rs1 = split_run(st, N, S.by[t["id"]], facts, bool(S.C.get(t["id"])))
            if growth:
                st2 = Store(big, hide=t["id"], S=S2)
                a2, ps2, rs2 = split_run(st2, N, S2.by[t["id"]], facts, bool(S2.C.get(t["id"])))
                # 4. the same questions, the same rows, tenfold the store
                if st.qlog != st2.qlog or (st.rows_returned, st.past_calls, st.past_pairs) != (st2.rows_returned, st2.past_calls, st2.past_pairs):
                    bad.append("world %d row %s: the store grew tenfold and the gather fetched %r rows over %d questions, then %r over %d"
                               % (n, t["id"], st.rows_returned, len(st.qlog), st2.rows_returned, len(st2.qlog)))
                if a1 != a2:
                    bad.append("world %d row %s: the store grew tenfold and the answer changed %r -> %r" % (n, t["id"], a1, a2))
            # 3. a message from someone never refused: no past question, no RoomRoster, no Namers
            if never_refused(S, t, facts):
                if rs1["calls"] or any(q[0] in ("RoomRoster", "Namers") for q in rs1["qlog"]):
                    bad.append("world %d row %s: an ordinary message asked a past or a room roster or the namers" % (n, t["id"]))
    return bad


def waits_problems():
    """A past answer that is a gap (the row not held) is not a no: where the answer rests on it, the row waits on that row (point 6's
    `waits read as no`). The case: a row concurrent with the removal of its device is the peer's; the caller answers the past between the
    row and the removal with a gap."""
    bad = []
    c = [c for c in C.CASES if c["name"] == "a row concurrent with the removal of its device is the peer's"][0]
    S = conclude(c["rows"])
    st = Store(c["rows"], hide=c["rid"])
    row = S.by[c["rid"]]
    got = {}
    for _ in range(20):
        res = GA.step(N, row, c["facts"], got, True)
        if res[0] == "answer":
            if res[1] != ("waits", "gapx"):
                bad.append("a past that is a gap: the gather answered %r, wants ('waits', 'gapx')" % (res[1],))
            return bad
        _, qs, pasts = res
        for q in qs:
            got[q] = tuple(st.ask(q))
        for b, As in pasts:
            for a, v in zip(As, st.in_past(b, As)):
                got[("past", b, a)] = ("waits", "gapx") if (b == row["id"] and a == "prm") else v
    bad.append("a past that is a gap: the loop does not end")
    return bad


def bytes_problems():
    """1.4: bytes_of combines the step's answers for each held row that commits to the digest, checked against bytes_answer over the bytes cases."""
    bad = []
    for c in C.CASES:
        rid = c["rid"]
        if not (isinstance(rid, tuple) and rid[0] == "bytes"):
            continue
        digest = rid[1]
        S = conclude(c["rows"])
        answers = {}
        for r in S.rows:                                          # the rows that commit to the digest (the store's index of `commits`)
            if digest in r.get("commits", ()) and r["id"] in S.by:
                st = Store(c["rows"], hide=r["id"], S=S)
                answers[r["id"]], _ = run(st, N, S.by[r["id"]], c["facts"], bool(S.C.get(r["id"])))
        got = GA.bytes_of(digest, answers)
        want = C.answer(c, c["rows"])
        if got != want:
            bad.append("%s: gather %r, full %r" % (c["name"], got, want))
    bytes_problems.n = sum(1 for c in C.CASES if isinstance(c["rid"], tuple) and c["rid"][0] == "bytes")
    return bad


def claim_yes_problems():
    """1.5 from the prepared part alone."""
    bad = []
    for c in C.CASES:
        rid = c["rid"]
        if not (isinstance(rid, tuple) and rid[0] in ("claim", "yes")):
            continue
        st = Store(c["rows"])
        got, rounds = prepared(st, N, c["facts"])
        res = (GA.claim if rid[0] == "claim" else GA.yes)(N, c["facts"], got, rid[1])
        want = C.answer(c, c["rows"])
        if res != ("answer", want):
            bad.append("%s: gather %r, full %r" % (c["name"], res, want))
    return bad


def case_problems(first_only=False):
    bad = []
    n = 0
    for c in C.CASES + GAP_CASES:
        want = full_answer(c, c["rows"])
        try:
            got, stats = gather_answer(c, c["rows"], random.Random(len(c["name"])))
        except AssertionError as e:
            bad.append("%s: %s" % (c["name"], e))
            if first_only:
                return bad
            continue
        if got is None:
            continue
        n += 1
        if got != want:
            bad.append("%s: gather %r, full %r" % (c["name"], got, want))
            if first_only:
                return bad
    case_problems.n = n
    return bad


def all_problems(worlds):
    bad = case_problems()
    bad += claim_yes_problems() + bytes_problems() + waits_problems() + rule4_cases() + prev_problems() + prev_equal_problems()
    bad += gap_direction_problems(1 if os.environ.get("CHECK_FULL") else 5)
    bad += property_problems(int(30 * SCALE), growth=False) + property_problems(max(3, int(10 * SCALE)), seed=4)
    bad += landing_problems(int(40 * SCALE)) + touch_problems(int(25 * SCALE)) + known_problems(int(25 * SCALE))
    bad += unreadable_problems(int(150 * SCALE)) + special_growth_problems()
    b2, stats = sweep(worlds)
    return bad + b2, stats


def plant_problems(m):
    """What a planted break is looked for in: the named check first (cheap), the cases and a few worlds after it."""
    own = {"known_Person_unread": lambda: known_problems(8), "known_Contacts_unread": lambda: known_problems(8),
           "known_Room_unread": lambda: known_problems(8), "touched_never_Seats": lambda: touch_problems(12),
           "touched_never_NamersIn": lambda: touch_problems(12), "landing_not_reasked": lambda: landing_problems(12),
           "unreadable_unread": rule4_cases, "skip_step_none_in_force": lambda: property_problems(3, growth=False),
           "skip_step_placement": lambda: property_problems(6, growth=False), "waits_as_no": waits_problems,
           "prev_gap_waits": prev_equal_problems, "prev_gap_any_row": prev_problems, "gap_any_ignored": prev_problems}.get(m)
    checks = ([own] if own else []) + [case_problems, lambda: sweep(15)[0]]
    for f in checks:
        h = f()
        if h:
            return h
    return []


STEPS = ("skip_step_none_in_force", "skip_step_placement", "skip_step_pasts", "skip_step_lines", "empty_as_unasked", "waits_as_no", "unreadable_unread",
         "known_Person_unread", "known_Contacts_unread", "known_Room_unread", "touched_never_Seats", "touched_never_NamersIn", "landing_not_reasked", "room_map_unread",
         "prev_gap_waits", "prev_gap_any_row", "gap_any_ignored", "subject_unset_unread", "unconcluded_waits")
PAST_PLANTS = ["skip_prepare_pasts"]
PLANTS = ["past_unread_b_target", "past_unread_b_ref", "past_unread_b_roster", "past_unread_a_roster"]
PLANTS = ["past_unread_target_roster", "past_unread_target_bind", "past_unread_target_wd", "past_unread_ref_bind", "past_unread_ref_roster",
               "past_unread_roster_roster", "past_unread_bind_bind", "past_unread_wd_bind"]
PLANTS = ["skip_" + q for q in GA.TABLE] + list(STEPS) + PAST_PLANTS


def main():
    t0 = time.time()
    GA.MUT.clear()
    problems, stats = all_problems(WORLDS)
    flips = list(getattr(unreadable_problems, "flips", []))
    print("direction of a gap behind prev: %d (case, row left out) pairs, %d permissive (all by a seat or a binding): %s" % (
        gap_direction_problems.n, len(gap_direction_problems.perm), sorted({h for _, h in gap_direction_problems.perm})))
    print("direction of absence: %d of the unreadable/absent rows turned a not-taken or waiting row into a taken one (shown, not failures):" % len(flips))
    for f in flips[:10]:
        print("   world %d row %s, row %s left out (%s): with it %r, without it %r" % f)
    caught = 0
    for m in PLANTS:
        GA.MUT.clear()
        GA.MUT.add(m)
        try:
            h = plant_problems(m)
        except AssertionError as e:
            h = ["raised: %s" % e]
        GA.MUT.clear()
        caught += bool(h)
        print("  plant %-26s %s" % (m, "caught: %s" % h[0][:90] if h else "NOT CAUGHT"))
        if not h:
            problems.append("plant %s not caught" % m)
    for p in problems[:40]:
        print(p)
    o, r, pr = stats["ordinary"], stats["refused"], stats["prepare"]
    print("largest for an ordinary message (after prepare): %d rounds, %d rows, %d questions, %d past questions (%d pairs)"
          % (o["rounds"], o["rows"], o["qs"], o["calls"], o["pairs"]))
    print("largest for a refused peer's row (after prepare): %d rounds, %d rows, %d questions, %d past questions (%d pairs)"
          % (r["rounds"], r["rows"], r["qs"], r["calls"], r["pairs"]))
    print("largest prepare (kept by the caller): %d rounds, %d rows, %d questions, %d past questions (%d pairs)"
          % (pr["rounds"], pr["rows"], pr["qs"], pr["calls"], pr["pairs"]))
    print("RESULT: %s: %d cases of check_refused_peer.py as the arriving row (+%d of 1.5, %d of 1.4), %d random worlds with %d rows asked (%s), "
          "points 3 to 5 over %d more worlds, %d of %d planted breaks caught, %.0fs"
          % ("ok" if not problems else "%d problems" % len(problems), case_problems.n, sum(1 for c in C.CASES if isinstance(c["rid"], tuple)
                                                                                      and c["rid"][0] in ("claim", "yes")),
             bytes_problems.n, stats["worlds"], stats["asked"], ", ".join("%s %d" % kv for kv in sorted(stats["kinds"].items())), 40, caught, len(PLANTS),
             time.time() - t0))
    return 1 if problems else 0


# The default run is a fifth of the full one (CHECK_FULL=1 runs every count below in full: 250 worlds, 150 unreadable worlds, 40 landing, 25 touched_by,
# 25 known, 30+10 tenfold). The counts named in the RESULT line are the ones run; the last full run is stated in REFUSED_PEER_GATHER.md's report.
SCALE = 1.0 if os.environ.get("CHECK_FULL") else 0.25
WORLDS = int(250 * SCALE)


if __name__ == "__main__":
    sys.exit(main())
