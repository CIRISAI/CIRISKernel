#!/usr/bin/env python3
"""
period.py: who ranks (the period), and the two wagers alpha and beta (CC 5.2 draft; rulings relayed 2026-12-13).
The rank function still takes the period value as an abstract input (custody.rank_sha(ck, kid, period)).

Anchor (i), read on the binding: a node ranks for the period fixed by row P iff its owner-binding IN FORCE (a binding no
replacing row and no withdraw/recant names, in the reader's rows) is in the causal past of P, and exactly one binding is in
force. The node's owner is that binding's author. The occurrence need not be in the past (condition two reads the
occurrence in force: an input fact). The conditions are a conjunction with the eligibility facts.
No period value ever: no rank (no node holds a custody place; the fetch falls back to the signer plus a serve seat). A later
period row with no value keeps the last value in force; the salt and the standing set are read from the SAME row, the one
carrying the value.

Plants (shared MUT with custody.py): anchor_claimed (ii), rebound_after_period, ended_after_still_ranks, genesis_set,
signer_picks_period_row.
"""
import hashlib
import itertools
import random

import custody as C

MUT = C.MUT
GENESIS = ["g0", "g1", "g2"]


def index(rows):
    return {r["id"]: r for r in rows}


def binding_owner(sub, bindings, replaced, ended, pa):
    """(owner, ranks) of a node from its bindings, as read by a reader holding `rows`."""
    live = [b for b in bindings if b["id"] not in replaced and b["id"] not in ended]
    if len(live) != 1:
        return None, False
    b = live[0]
    if "rebound_after_period" in MUT:      # any binding of the node in the past counts, whoever it is bound to now
        return b["author"], any(x["id"] in pa for x in bindings)
    return b["author"], b["id"] in pa


def ranking_nodes(rows, facts, pid, period_start=None, pa=None):
    """Nodes that rank under the period fixed by row pid, read from a reader's rows. facts: kid -> plain eligibility facts."""
    byid = index(rows)
    if pa is None:
        pa = C.past(byid, pid)
    bnd = {}
    for r in rows:
        if r["fam"] == "ownership:binding":
            bnd.setdefault(r["sub"], []).append(r)
    replaced = {r["target"] for r in rows if r["fam"] == "ownership:binding" and r["target"]}
    ended = {r["target"] for r in rows if r["fam"] in C.WITHDRAWS and r["target_fam"] == "ownership:binding"
             and (r["id"] in pa or "ended_after_still_ranks" not in MUT)}
    out = []
    for kid, f in facts.items():
        bs = bnd.get(kid, [])
        owner, ok = binding_owner(kid, bs, replaced, ended, pa)
        if "anchor_claimed" in MUT and period_start is not None:        # (ii): a claimed instant before the period start, whenever the rows arrived
            if not bs or f["claimed_at"] >= period_start:
                continue
            owner, ok = bs[-1]["author"], True
        if ok:
            out.append(C.node(kid, owner, **{k: v for k, v in f.items() if k in
                              ("occurrence_live", "transport_destination", "opted_out", "device_class", "holds_serve_seat")}))
    return sorted(out, key=lambda n: n["kid"])


def standing_nodes(rows, facts, commit_ids):
    """alpha: standing read from the UNION of the causal pasts of the seats' commitments (the commitments included)."""
    byid = index(rows)
    pasts = [C.past(byid, c) | {c} for c in commit_ids]
    pa = set.intersection(*pasts) if "anchor_common_past" in MUT else set.union(*pasts)
    return ranking_nodes(rows, facts, None, pa=pa)


def commit_cites(seat_nodes, known):
    """What a commitment cites: everything its seat knows (mainline); plant: only the seat's own nodes."""
    return list(seat_nodes) if "commitment_cites_own_only" in MUT else list(known)


def value_in_force(rows):
    """(value, row id of the period row carrying it): the nearest period row, from the head back along prev, with a value."""
    byid = {r["id"]: r for r in rows if r["fam"] == "period"}
    prevs = {r["prev"] for r in byid.values() if r["prev"]}
    heads = [i for i in byid if i not in prevs]
    if len(heads) != 1:
        return None, None
    cur = byid[heads[0]]
    while cur is not None:
        if cur["value"] is not None:
            return cur["value"], cur["id"]
        cur = byid.get(cur["prev"])
    return None, None


def places(rows, facts, key, target, period_start=None):
    v, prow = value_in_force(rows)
    if v is None:
        return list(GENESIS) if "genesis_set" in MUT else []
    return C.custodians(ranking_nodes(rows, facts, prow, period_start), key, target, C.rank_sha, v)


def fallback_holders(signer, nodes):
    return [signer] + sorted(n["kid"] for n in nodes if n["holds_serve_seat"] and n["kid"] != signer)


# ---- signer choice --------------------------------------------------------------------------------------------
def own_count(value, keys, nodes, own_owners, target):
    byk = {n["kid"]: n["owner"] for n in nodes}
    return sum(1 for k in keys for c in C.custodians(nodes, k, target, C.rank_sha, value) if byk[c] in own_owners)


def chosen_value(candidates, derived, scorer):
    """The value that stands for the period. Mainline: the derived value (a candidate row with any other value is not valid).
    Plant: the period row's signer picks, after seeing which places its nodes."""
    if "signer_picks_period_row" in MUT:
        return max(candidates, key=scorer)
    return derived


def composite_values(shares, t):
    """CC 6.1.9 census composite: the aggregator may drop shares; the value is the digest of the shares it keeps."""
    out = {}
    for k in range(t, len(shares) + 1):
        for sub in itertools.combinations(sorted(shares), k):
            out[hashlib.sha256(b"|".join(sub)).digest()] = sub
    return out


# ---- alpha: every seat commits a period ahead -----------------------------------------------------------------
def commit_of(kid, opening):
    return hashlib.sha256(b"commit|" + kid.encode() + opening).digest()


def alpha_new(seats, held):
    return hashlib.sha256(b"".join(held[k] for k in sorted(seats))).digest()


def alpha_value(seats, commits, held, stay, eq=None, withdrawn=()):
    """The value in force: the digest of all openings in kid order where every seat's opening is held and matches its
    commitment; otherwise the last value stays. eq: how a seat that committed twice is read."""
    if "opening_needs_standing" in MUT:    # plant: an opening counts only while its signer is seated
        held = {k: v for k, v in held.items() if k not in withdrawn}
    if eq is None:
        eq = "either" if "equivocation_accepted" in MUT else "void"      # equivocation voids: two commitments = none
    if "value_over_held" in MUT:                                           # plant: a digest over whatever openings are held
        return alpha_new(sorted(held), held) if held else stay
    for k in seats:
        cs = [d for kk, d in commits if kk == k]
        if (eq == "void" and len(cs) != 1) or not cs:
            return stay
        o = held.get(k)
        if o is None or commit_of(k, o) not in cs:
            return stay
    return alpha_new(seats, held)


# ---- beta: no period, R's id is the salt ----------------------------------------------------------------------
def digest_of(r):
    d = {k: v for k, v in r.items() if k != "id"}
    return hashlib.sha256(repr(sorted(d.items(), key=lambda kv: kv[0])).encode()).hexdigest()[:20]


def mkrow(fam, **kw):
    r = C.row("", fam, root="x", **kw)
    r["id"] = digest_of(r)
    return r


class NeedRow(Exception):
    pass


def beta_places(rows, facts, rid, key, target, cap=None):
    """Places in R's order: binding in R's OWN causal past, R's id the salt. A reader must hold R (NeedRow otherwise).
    Walk in rank order over every node the reader knows; returns (places, candidates examined). cap limits the walk."""
    byid = index(rows)
    if rid not in byid:
        raise NeedRow(rid)
    ok = {n["kid"]: n for n in ranking_nodes(rows, facts, rid)}
    salt = rid.encode()
    ck = C.ckey_bytes(key)
    order = sorted(facts, key=lambda k: (C.rank_sha(ck, k, salt), k))
    out, owners, steps = [], set(), 0
    for kid in order:
        if cap is not None and steps >= cap:
            break
        steps += 1
        n = ok.get(kid)
        if n is None or not C.eligible(n) or n["owner"] in owners:
            continue
        owners.add(n["owner"]); out.append(kid)
        if len(out) == target:
            break
    return out, steps


def introducing_rows(sub, rows):
    """Minimal rows about a key (no ancestor among the rows about the key): the candidates for 'the row that introduces it'."""
    about = [r for r in rows if r["sub"] == sub]
    byid = index(rows)
    ids = {r["id"] for r in about}
    return sorted(r["id"] for r in about if not (C.past(byid, r["id"]) & ids))


def key_salt(sub, rows):
    m = introducing_rows(sub, rows)
    return m[0] if len(m) == 1 else None


# ---- the hold: a seat withholds its openings across periods; the seat set is read by rule A or B ---------------------------
def hold_sim(rule, p0, tw, P=10, nseats=5, read_at=None):
    """Periods 1..P. Commitments for period p at time p-0.9, openings at p+0.1, read at p+0.5 (or read_at). Seat s0 withholds every
    opening from period p0 on. Its withdrawal (a counted duty withdrawal) lands at time tw, cited by every later row. Rule A: the
    seat set is read from the UNION of the pasts of the period's commitments. Rule B: from the reader's own rows.
    Returns [(p, stands)]."""
    seats = ["s%d" % i for i in range(nseats)]
    h = seats[0]
    ids, log = [], []
    def add(t, fam, **kw):
        r = C.row("%s%d" % (fam, len(log)), fam, deps=list(ids), claimed_at=t, **kw)
        log.append((t, r)); ids.append(r["id"]); return r
    ops = {}
    timeline = []
    for p in range(1, P + 1):
        timeline.append((p - 0.9, "commit", p)); timeline.append((p + 0.1, "open", p))
    timeline.append((tw, "wd", 0))
    timeline.sort()
    for t, kind, p in timeline:
        if kind == "wd":
            add(t, "withdraw", target="seat" + h, sub=h); continue
        byid = {r["id"]: r for _, r in log}
        for s in seats:
            gone = any(r["fam"] == "withdraw" and r["sub"] == s for r in byid.values())
            if gone and kind == "commit": continue       # a withdrawn seat commits no more, but may open what it committed
            if kind == "commit":
                o = ("%s-%d" % (s, p)).encode()
                ops[(s, p)] = o
                add(t, "commit", sub=s, value=commit_of(s, o), prev=str(p))
            elif not (s == h and p >= p0) and any(r["fam"] == "commit" and r["sub"] == s and r["prev"] == str(p) for _, r in log):
                add(t, "open", sub=s, value=ops[(s, p)], prev=str(p))
    stay, out = b"v0", []
    for p in range(1, P + 1):
        rt = (p + 0.5) if read_at is None else read_at
        rows = [r for t, r in log if t <= rt]
        byid = index(rows)
        cm = [r for r in rows if r["fam"] == "commit" and r["prev"] == str(p)]
        ops_held = {r["sub"]: r["value"] for r in rows if r["fam"] == "open" and r["prev"] == str(p)
                    and not ("opening_needs_standing" in MUT and any(
                        w["fam"] == "withdraw" and w["sub"] == r["sub"] and w["id"] in C.past(byid, r["id"]) for w in rows))}
        wds = {r["sub"] for r in rows if r["fam"] == "withdraw"}
        if rule == "A":
            pa = set()
            for c in cm: pa |= C.past(byid, c["id"]) | {c["id"]}
            gone = {r["sub"] for r in rows if r["fam"] == "withdraw" and r["id"] in pa}
        else:
            gone = wds
        need = [s for s in seats if s not in gone]
        ok = all(any(c["sub"] == s for c in cm) for s in need) and all(
            s in ops_held and any(c["sub"] == s and c["value"] == commit_of(s, ops_held[s]) for c in cm) for s in need)
        if ok:
            stay = alpha_new(need, ops_held)
        out.append((p, ok, stay))
    return out
