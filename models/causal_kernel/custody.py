#!/usr/bin/env python3
"""
custody.py: custody keys of a row, and the custodians of a custody key (CC 5.2 draft, seat relief; rulings relayed
2026-12-13). The RANK bytes are not settled: the rank is a function rank(custody_key_bytes, kid, period) passed in; the
default here (sha256 over a placeholder label) is for the model only. The period input is abstract.

Custody keys of a row, a function of that row ALONE (ruling a). A custody key is tagged ("row", id) or ("key", kid), two
distinct domains; its bytes are
    key  : sha256("ciris-custody/v1/key" || thumbprint[32])      (label is 20 ASCII bytes, no terminator)
    row  : sha256(row id)                                         (the 32-byte digest of the row id)
    - an ordinary row: its own row id; a replacing row: its own id and the row id it names under refs.target;
    - key:record, key:revocation: ("key", sub);
    - ownership:binding: ("key", sub) and ("key", author)          (the key bound, and its owner);
      (every row, key-plane included, also has its own ("row", id))
    - identity:occurrence: ("key", sub) and ("key", identity_key_id);
    - a withdraw or recant: its own row id, the row id it names, and, when its target family is a key-plane family,
      ("key", sub) with the target's family and sub read off the withdraw itself (no payload field).
Nothing from an index, no chain root. A chain is walked forward one fetch a link.

Plants (MUT): chain_root, target_unread, family_in_key, occurrence_no_identity, binding_no_owner, two_per_owner,
tie_higher_kid, stop_at_first (period.py adds anchor_claimed, rebound_after_period, ended_after_still_ranks,
genesis_set, signer_picks_period_row).
"""
import hashlib

MUT = set()
LABEL = b"ciris-custody/v1/key"
assert len(LABEL) == 20
KEYPLANE = ("key:record", "ownership:binding", "key:revocation", "identity:occurrence")
WITHDRAWS = ("withdraw", "recant")
COMPOSERS = ("replace", "withdraw", "recant")     # the composers carrying refs.target: supersede, withdraw, recant
SERVE = ("server", "embedded", "service")


def row(id, fam, sub=None, target=None, identity=None, author=None, target_fam=None, deps=(), claimed_at=None, root=None, value=None, prev=None,
        signer=None):
    return dict(id=id, fam=fam, sub=sub, target=target, identity=identity, author=author,
                target_fam=target_fam, deps=tuple(deps), claimed_at=claimed_at, root=root or id, value=value, prev=prev, signer=signer)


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
    if r["target"] and r["fam"] in COMPOSERS and "target_unread" not in MUT:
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

    PLACES = 10     # at most ten places are tried

    def fetch(self, key, withhold=(), m=None, down=()):
        """Rows under a key: ask every node holding one of its `target` places; a place that does not answer (down) is
        passed over in the order, at most ten places tried. m caps how many answering places are asked (quorum)."""
        want = self.target if m is None else m
        if "stop_at_first" in MUT:
            want = 1
        order = custodians(self.nodes, key, self.PLACES, self.rank, self.period)
        asked = []
        for c in order:
            if c in down:
                continue
            asked.append(c)
            if len(asked) == want:
                break
        out = {}
        for c in asked:
            for r in self.fetch_one(c, key, withhold):
                out[r["id"]] = r
        return out

    def fetch_naming(self, rid, withhold=(), m=None, down=()):
        """The rows that supersede, withdraw or recant R (composers carrying refs.target = R), asked of every place of R."""
        return {i: r for i, r in self.fetch(("row", rid), withhold, m, down).items()
                if r["target"] == rid and r["fam"] in COMPOSERS}

    def fetch_row_bytes(self, rid, withhold=(), down=()):
        """R's own bytes: the first custodian that serves (the id checks the bytes). A withholder serves the row."""
        for c in custodians(self.nodes, ("row", rid), self.PLACES, self.rank, self.period):
            if c in down:
                continue
            for r in self.held.get((c, ("row", rid)), []):
                if r["id"] == rid:
                    return r
        return None


def walk_forward(store, rid):
    """Reader holding only a row id: at its custodians find the rows naming it, then repeat."""
    seen, cur, todo = set(), [rid], [rid]
    while todo:
        x = todo.pop()
        for r in store.fetch_naming(x).values():
            if r["id"] not in seen:
                seen.add(r["id"]); todo.append(r["id"])
    return seen


def past(rows_by_id, pid):
    out, todo = set(), [pid]
    while todo:
        for d in rows_by_id[todo.pop()]["deps"]:
            if d not in out and d in rows_by_id:
                out.add(d); todo.append(d)
    return out
