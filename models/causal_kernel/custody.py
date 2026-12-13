#!/usr/bin/env python3
"""
custody.py: custody keys of a row, and the custodians of a custody key (CC 5.2 draft, seat relief; rulings relayed
2026-12-13). The RANK bytes are not settled: the rank is a function rank(custody_key_bytes, kid, period) passed in; the
default here (sha256 over a placeholder label) is for the model only. The period input is abstract.

Custody keys of a row, a function of that row ALONE (ruling a). A custody key is tagged ("row", id) or ("key", kid), two
distinct domains; its bytes are
    key  : sha256("ciris-custody/v1/key" || thumbprint[32])      (label is 20 ASCII bytes, no terminator)
    row  : sha256(row id)                                         (the 32-byte digest of the row id)
    - an ordinary row, or a replacing row: its own row id, and the row id it names under refs.target;
    - key:record, key:revocation: ("key", sub);
    - ownership:binding: ("key", sub) and ("key", author)          (the key bound, and its owner);
      (every row, key-plane included, also has its own ("row", id))
    - identity:occurrence: ("key", sub) and ("key", identity_key_id);
    - a withdraw or recant: its own row id, the row id it names, and, when its target family is a key-plane family,
      ("key", sub) with the target's family and sub read off the withdraw itself (no payload field).
Nothing from an index, no chain root. A chain is walked forward one fetch a link.

Plants (MUT): chain_root, target_unread, family_in_key, occurrence_no_identity, binding_no_owner, two_per_owner,
tie_higher_kid, stop_at_first, anchor_claimed.
"""
import hashlib

MUT = set()
LABEL = b"ciris-custody/v1/key"
assert len(LABEL) == 20
KEYPLANE = ("key:record", "ownership:binding", "key:revocation", "identity:occurrence")
WITHDRAWS = ("withdraw", "recant")
SERVE = ("server", "embedded", "service")


def row(id, fam, sub=None, target=None, identity=None, author=None, target_fam=None, deps=(), claimed_at=None, root=None):
    return dict(id=id, fam=fam, sub=sub, target=target, identity=identity, author=author,
                target_fam=target_fam, deps=tuple(deps), claimed_at=claimed_at, root=root or id)


def node(kid, owner, occurrence_live=True, transport_destination=True, opted_out=False, device_class="server",
         holds_serve_seat=False):
    return dict(kid=kid, owner=owner, occurrence_live=occurrence_live, transport_destination=transport_destination,
                opted_out=opted_out, device_class=device_class, holds_serve_seat=holds_serve_seat)


def keys_of(r):
    """The custody keys of a row, from the row alone."""
    if "chain_root" in MUT and r["target"] and r["fam"] not in KEYPLANE + WITHDRAWS:
        return {("row", r["root"])}
    ks = {("row", r["id"])}
    sub = lambda fam, k: ("key", (fam, k)) if "family_in_key" in MUT else ("key", k)
    if r["fam"] in KEYPLANE:
        ks.add(sub(r["fam"], r["sub"]))
        if r["fam"] == "identity:occurrence" and "occurrence_no_identity" not in MUT:
            ks.add(sub(r["fam"], r["identity"]))
        if r["fam"] == "ownership:binding" and "binding_no_owner" not in MUT:
            ks.add(sub(r["fam"], r["author"]))
        return ks
    if r["target"] and "target_unread" not in MUT:
        ks.add(("row", r["target"]))
        # a withdraw/recant carries its target's family id and sub on the wire (WIRE_MAP line 67): a key-plane target is
        # ranked under ("key", sub), read off the withdraw alone. The owner's key of a binding is NOT on the withdraw.
        if r["fam"] in WITHDRAWS and r["target_fam"] in KEYPLANE:
            ks.add(sub(r["target_fam"], r["sub"]))
    return ks


def ckey_bytes(k):
    kind, v = k
    if kind == "row":
        return hashlib.sha256(str(v).encode()).digest()
    return hashlib.sha256(LABEL + hashlib.sha256(str(v).encode()).digest()).digest()


def rank_sha(ck, kid, period=b""):
    return hashlib.sha256(b"PLACEHOLDER-RANK|" + period + b"|" + ck + b"|" + str(kid).encode()).digest()


def eligible(n):
    return (n["owner"] is not None and n["occurrence_live"] and n["transport_destination"] and not n["opted_out"]
            and n["device_class"] in SERVE and not n["holds_serve_seat"])


def order(nodes, ck, rank=rank_sha, period=b""):
    el = [n for n in nodes if eligible(n)]
    el.sort(key=lambda n: str(n["kid"]), reverse="tie_higher_kid" in MUT)
    el.sort(key=lambda n: rank(ck, n["kid"], period))      # stable: ties keep the kid order above
    return el


def custodians(nodes, key, target, rank=rank_sha, period=b""):
    ck = ckey_bytes(key)
    out, owners = [], set()
    for n in order(nodes, ck, rank, period):
        if n["owner"] in owners and "two_per_owner" not in MUT:
            continue
        owners.add(n["owner"])
        out.append(n["kid"])
        if len(out) == target:
            break
    return out


def is_custodian(peer, nodes, key, target, rank=rank_sha, period=b""):
    """Independent computation: the peer's own rank against the others', no list built."""
    me = next((n for n in nodes if n["kid"] == peer), None)
    if me is None or not eligible(me):
        return False
    ck = ckey_bytes(key)
    sgn = -1 if "tie_higher_kid" in MUT else 1
    sk = lambda n: (rank(ck, n["kid"], period), [sgn * ord(c) for c in str(n["kid"])])
    ahead = [n for n in nodes if n["kid"] != peer and eligible(n) and sk(n) < sk(me)]
    if "two_per_owner" in MUT:
        return len(ahead) < target
    if any(n["owner"] == me["owner"] for n in ahead):
        return False
    return len({n["owner"] for n in ahead}) < target


class Store:
    """Each custodian of a key holds every row that has the key."""
    def __init__(self, nodes, target, rows, rank=rank_sha, period=b""):
        self.nodes, self.target, self.rank, self.period = nodes, target, rank, period
        self.held = {}
        for r in rows:
            for k in keys_of(r):
                for c in custodians(nodes, k, target, rank, period):
                    self.held.setdefault((c, k), []).append(r)

    def custodians(self, key):
        return custodians(self.nodes, key, self.target, self.rank, self.period)

    def fetch_one(self, c, key, withhold=()):
        """A custodian's answer for a key; a withholder serves the row but omits rows naming it under refs.target."""
        rs = self.held.get((c, key), [])
        if c in withhold and key[0] == "row":
            rs = [r for r in rs if r["target"] != key[1]]
        return rs

    def fetch(self, key, withhold=(), m=None):
        cs = self.custodians(key)
        if "stop_at_first" in MUT:
            m = 1
        out = {}
        for c in (cs if m is None else cs[:m]):
            for r in self.fetch_one(c, key, withhold):
                out[r["id"]] = r
        return out


def walk_forward(store, rid):
    """Reader holding only a row id: at its custodians find the rows naming it, then repeat."""
    seen, cur, todo = set(), [rid], [rid]
    while todo:
        x = todo.pop()
        for r in store.fetch(("row", x)).values():
            if r["target"] == x and r["id"] not in seen:
                seen.add(r["id"]); todo.append(r["id"])
    return seen


def past(rows_by_id, pid):
    out, todo = set(), [pid]
    while todo:
        for d in rows_by_id[todo.pop()]["deps"]:
            if d not in out and d in rows_by_id:
                out.add(d); todo.append(d)
    return out


def ranking_nodes(view, joins, pid, period_start):
    """(c): the nodes that rank under the period fixed by row pid, as read from a reader's view (set of row ids).
    joins: node -> (binding row id, occurrence row id). Anchor (i): both rows in the causal past of pid.
    Anchor (ii): the node's occurrence claimed_at is earlier than the period start."""
    byid = {r["id"]: r for r in view["rows"]}
    pa = past(byid, pid)
    out = []
    for n, (b, o) in joins.items():
        if b not in byid or o not in byid:
            continue
        if "anchor_claimed" in MUT:
            ok = byid[o]["claimed_at"] < period_start
        else:
            ok = b in pa and o in pa
        if ok:
            out.append(n)
    return sorted(out)
