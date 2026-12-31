"""
election_worlds.py: a world written before the election as the Constitution now states it (CC 4.5.13, "One result on every
node": nothing signed opens an election; its id is named by what every node holds; the acceptance binds the set it counted,
names the roster in `refs.head`, and counts only where the node holds the landing that closes the ballot window), read as
the rows that election needs.

A legacy world names its election by a row id (the founding row, or a seating whose seat ended), states a seating's set only
as the rows it names, names no head, and holds no window row. `opened` writes each as the new election reads it, and changes
no causal edge:

  * each ballot, decline and acceptance names the election id read in its own causal past (seat.election_id): the latest
    seating rows that count, or the roster's genesis where the room was never seated;
  * each acceptance carries `set`, every ballot, withdrawal, decline and resignation of its election in its own past, and
    `head`, the newest counted changes over the room in its past (the founding row where it has none), the roster it names;
  * each acceptance's signer lands the ballot window of its election: a held row at instant 0 and a landing that names it
    at 86,400, both its own.

A world that already names its election by an id tuple is read as written. Used by the checks whose worlds hold an election
only as a fixture; the election's own cases (check_election.py, check_election_close.py) state their rows.
"""
import seat as ST
CK = ST.CK
OBJ = "g"
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
_MEMO = {}


def _legacy(r):
    of = r.get("of")
    if not isinstance(of, str): return False
    if r["kind"] == "ballot": return "ranking" in r
    if r["kind"] == "decline": return "answers" not in r
    return ST.is_election(r)


def _room(r, by):
    if r.get("obj") in by: return r["obj"]
    e = by.get(r.get("of"))
    if e is not None: return e.get("obj", OBJ) if e["id"] != e.get("obj") else e["id"]
    return OBJ


def opened(rows):
    """The world `rows` with each legacy election row written as the election reads it (see the module's words)."""
    if not any(_legacy(r) for r in rows): return list(rows)
    key = frozenset(id(r) for r in rows)
    got = _MEMO.get(key)
    if got is None:
        got = _MEMO[key] = (tuple(rows),) + _open(rows)
    new, after = got[1], got[2]
    out = []
    for r in rows:
        out.append(new.get(id(r), r))
        out += after.get(id(r), [])
    return out


def _open(rows):
    by = {r["id"]: r for r in rows}
    anc = {}
    def up(i):
        if i not in anc:
            anc[i] = set()
            for n in by[i]["names"] if i in by else ():
                if n in by: anc[i] |= {n} | up(n)
        return anc[i]
    past = lambda a, b: a in up(b)
    todo = sorted((r for r in rows if _legacy(r)), key=lambda r: (len(up(r["id"])), r["id"]))
    cur = dict(by)                                   # the rows as translated so far, by id
    new, after = {}, {}
    wins = {}
    for r in todo:
        obj = _room(r, cur)
        P0 = [cur[i] for i in sorted(up(r["id"])) if i in cur]
        S = CK.concluded(CK.kept(list(P0)), RULE)
        P = list(S.Cs)
        E = ST.election_id(P, lambda a, b: a in S.anc[b], obj)
        if E is None: E = ("election", obj, ())
        x = dict(r, of=E)
        if ST.is_election(r):
            byP = {q["id"]: q for q in P}
            pst = lambda a, b: a in S.anc[b]
            if not x.get("head"):
                acts = [q for q in P if q["id"] == obj or ST.change(q, obj, byP)]
                heads = tuple(sorted(q["id"] for q in acts if not any(pst(q["id"], y["id"]) for y in acts)))
                if heads: x["head"] = heads
                elif obj in byP: x["head"] = (obj,)
            heads = tuple(x.get("head", ()))
            sub = [q for q in P if q["id"] in heads or any(pst(q["id"], h) for h in heads)]
            mem = ST.members_at(sub, pst, obj, heads, "member") - ST.members_at(sub, pst, obj, heads, ST.AGENT) if heads else frozenset()
            roster = ST.as_persons(mem, P, obj, room=obj)
            cur_new = {q["id"]: q for q in P}
            mine = [q for q in P if q.get("of") == E and q["kind"] in ("ballot", "decline")] + \
                   [q for q in (cur[i] for i in up(r["id"]) if i in cur) if q.get("of") == E and q["kind"] in ("ballot", "decline")]
            ids = {q["id"] for q in mine}
            wds = [q for q in P if q["kind"] == "withdraw" and q.get("target") in ids]
            ends = ST.stay_ends([q for q in P if q["kind"] == "withdraw"], byP, lambda a, w: a["id"] in byP and pst(a["id"], w["id"]), held=P)
            res = [w for w, k, g in ends if g == obj and ST.person_for(k, roster, P, byP, obj, room=obj) is not None]
            st = tuple(sorted(ids | {q["id"] for q in wds} | {w["id"] for w in res}))
            x["set"] = st
            x["names"] = tuple(x["names"]) + tuple(i for i in st + heads + ("wh:" + x["id"], "wl:" + x["id"]) if i not in x["names"])
            wins.setdefault(x["id"], (E, x["signer"], obj))
        cur[x["id"]] = x
        new[id(r)] = x
    # a counted row written after an acceptance names it among the newest counted changes (the acceptance names its head, so it
    # is one: H1), as the signer that held its own past wrote it
    if wins:
        tr = {r["id"]: new.get(id(r), r) for r in rows}
        for r in rows:
            x = tr[r["id"]]
            if _legacy(r) or x["kind"] not in ("offer", "unseat") or x.get("conf") != "group" or not x.get("head") or x.get("keep_head"): continue
            if not any(i in wins for i in up(r["id"])): continue
            obj = x.get("obj")
            ch = [tr[i] for i in up(r["id"]) if i in tr and ST.change(tr[i], obj, tr)]
            hs = tuple(sorted(q["id"] for q in ch if not any(q["id"] in up(o["id"]) for o in ch))) or (obj,)
            if hs != tuple(x["head"]):
                new[id(r)] = tr[r["id"]] = dict(x, head=hs, names=tuple(dict.fromkeys(tuple(x["names"]) + hs)))
    # a row that names an acceptance holds its window's landing too, as the node that wrote it did: a reading in its causal
    # past (the lock, the next election's id) counts the acceptance there only with that landing
    landing = {rid: "wl:" + rid for rid in wins}
    for r in rows:
        x = new.get(id(r), r)
        add = tuple(landing[n] for n in x["names"] if n in landing and landing[n] not in x["names"])
        if add: new[id(r)] = dict(x, names=tuple(x["names"]) + add)
    for rid, (E, k, obj) in wins.items():
        h = ST.ewin_held("wh:" + rid, k, E, 0, names=(obj,) if obj in cur else ())
        l = ST.ewin_land("wl:" + rid, k, h["id"], ST.BALLOT_WINDOW_SECS)
        after.setdefault(id(next(r for r in rows if r["id"] == rid)), []).extend([h, l])
    return new, after
