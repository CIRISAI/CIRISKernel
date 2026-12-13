#!/usr/bin/env python3
"""
check_custody.py: custody keys and custodians (custody.py; CC 5.2 draft seat relief, rulings relayed 2026-12-13).

Part 1. Custody keys of a row, named cases (ruling a): from the row alone; tagged domains ("row", id) / ("key", kid); the
        byte forms (label of 20 bytes, sha256 of label || thumbprint[32]; sha256 of the row id).
Part 2. Eligible set and order: each eligibility field excludes; rank ascending, tie to lower kid, one place per owner,
        first `target` hold it; is_custodian (computed apart) agrees with list membership for every node and key.
Part 3. Order-free: custody keys, the placement of rows, and the custodian list do not depend on the order of rows or nodes.
Part 4. Chain walk: every chain of length <= 5 over {replace, withdraw, recant}: a reader holding only the row id of link i
        reaches every later link by one fetch a link; a reader holding only a later row's id finds that row.
Part 5. Key plane: record, binding, revocation, occurrence of one key share a custody key in ONE fetch; occurrence also under
        identity_key_id; binding also under its owner (a reader holding only an owner's key finds every node it bound);
        withdraws of key-plane rows are found by that same fetch (family and sub read off the withdraw; its key equals its
        target's); every row is findable by its row id; owner's key does not find a binding's withdrawal (open point for CC).
Part 6. Withdrawal withholding: stop-at-first can return R without W; asking every custodian of R (or m > withholders of them)
        always returns W while one custodian is honest.
Part 7. Period (c): a node ranks only where it stood before the period. Anchor (i) (binding and occurrence in the causal past
        of the row fixing the period) gives every reader the same nodes; anchor (ii) (claimed instant before the period start)
        can be backdated so readers disagree and a late node enters.

Plants: chain_root, target_unread, family_in_key, occurrence_no_identity, binding_no_owner, two_per_owner, tie_higher_kid,
stop_at_first, anchor_claimed.

    python3 -I check_custody.py      exit 1 on any difference
"""
import hashlib
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import custody as C  # noqa: E402

R, N = C.row, C.node
TIE = lambda ck, kid, period=b"": b""
NODES = [N("n%02d" % i, "o%d" % (i % 7)) for i in range(14)]    # 7 owners, two nodes each
TARGET = 3
KEYS = [("row", "r%d" % i) for i in range(40)] + [("key", "k%d" % i) for i in range(40)]


def check_keys(out):
    def want(label, got, exp):
        if got != exp: out.append(("keys", "%s: %s != %s" % (label, sorted(got), sorted(exp))))
    want("ordinary row", C.keys_of(R("a", "msg")), {("row", "a")})
    want("replacing row", C.keys_of(R("b", "msg", target="a")), {("row", "b"), ("row", "a")})
    want("withdraw", C.keys_of(R("w", "withdraw", target="a")), {("row", "w"), ("row", "a")})
    want("withdraw of a key row", C.keys_of(R("w", "recant", target="x", target_fam="key:record", sub="K")),
         {("row", "w"), ("row", "x"), ("key", "K")})
    want("withdraw of a binding: sub only, not the owner", C.keys_of(R("w", "withdraw", target="x", target_fam="ownership:binding", sub="K", author="O")),
         {("row", "w"), ("row", "x"), ("key", "K")})
    want("record", C.keys_of(R("x", "key:record", sub="K")), {("row", "x"), ("key", "K")})
    want("revocation", C.keys_of(R("x", "key:revocation", sub="K")), {("row", "x"), ("key", "K")})
    want("binding", C.keys_of(R("x", "ownership:binding", sub="K", author="O")), {("row", "x"), ("key", "K"), ("key", "O")})
    want("occurrence", C.keys_of(R("x", "identity:occurrence", sub="K", identity="I")), {("row", "x"), ("key", "K"), ("key", "I")})
    want("one key per subject, apart from row ids", {k for k in C.keys_of(R("x", "key:record", sub="K")) if k[0] == "key"}, {("key", "K")})
    if len(C.LABEL) != 20: out.append(("keys", "label length"))
    thumb = hashlib.sha256(b"K").digest()
    if C.ckey_bytes(("key", "K")) != hashlib.sha256(b"ciris-custody/v1/key" + thumb).digest(): out.append(("keys", "key bytes"))
    if C.ckey_bytes(("row", "a")) != hashlib.sha256(b"a").digest(): out.append(("keys", "row bytes"))
    if C.ckey_bytes(("row", "K")) == C.ckey_bytes(("key", "K")): out.append(("keys", "domains collide"))


def check_order(out):
    # each field excludes
    base = [N("a", "o1"), N("b", "o2")]
    for f, bad in (("owner", None), ("occurrence_live", False), ("transport_destination", False), ("opted_out", True),
                   ("device_class", "phone"), ("holds_serve_seat", True)):
        n = N("x", "o3"); n[f] = bad
        if "x" in C.custodians(base + [n], ("row", "r"), 9, TIE): out.append(("eligible", f))
    for dc in C.SERVE:
        if "x" not in C.custodians(base + [N("x", "o3", device_class=dc)], ("row", "r"), 9, TIE): out.append(("eligible", dc))
    # tie to lower kid; one place per owner; first target
    ns = [N("k3", "A"), N("k1", "B"), N("k2", "C"), N("k0", "D")]
    if C.custodians(ns, ("row", "r"), 3, TIE) != ["k0", "k1", "k2"]: out.append(("order", "tie to lower kid"))
    ns = [N("a", "X"), N("b", "X"), N("c", "Y"), N("d", "Z")]
    if C.custodians(ns, ("row", "r"), 3, TIE) != ["a", "c", "d"]: out.append(("order", "one place per owner"))
    # rank ascending
    rk = lambda ck, kid, period=b"": {"a": b"3", "b": b"1", "c": b"2"}[kid]
    if C.custodians([N("a", "A"), N("b", "B"), N("c", "C")], ("row", "r"), 2, rk) != ["b", "c"]: out.append(("order", "rank"))
    # a lower-ranked second node of an owner is passed over; the owner's best holds
    for k in KEYS:
        cs = C.custodians(NODES, k, TARGET)
        own = [n["owner"] for n in NODES if n["kid"] in cs]
        if len(set(own)) != len(own): out.append(("order", "two per owner at %s" % (k,)))
        for rankfn in (C.rank_sha, TIE):
            for n in NODES:
                if C.is_custodian(n["kid"], NODES, k, TARGET, rankfn) != (n["kid"] in C.custodians(NODES, k, TARGET, rankfn)):
                    out.append(("is_custodian", "%s %s" % (n["kid"], k)))
    ns = [N("a", "X"), N("b", "X"), N("c", "Y")]
    for n in ns:
        if C.is_custodian(n["kid"], ns, ("row", "r"), 3, TIE) != (n["kid"] in C.custodians(ns, ("row", "r"), 3, TIE)):
            out.append(("is_custodian", "tie same owner %s" % n["kid"]))
    # the pre-period node set may differ by period: a different period value reshuffles
    if len({tuple(C.custodians(NODES, ("row", "r1"), TARGET, C.rank_sha, b"p%d" % i)) for i in range(8)}) < 2:
        out.append(("period", "period input unused"))


def check_order_free(out):
    rng = random.Random(1)
    rows = [R("a", "msg"), R("b", "msg", target="a"), R("w", "withdraw", target="b"),
            R("x", "key:record", sub="K"), R("y", "ownership:binding", sub="K", author="O"),
            R("z", "identity:occurrence", sub="K", identity="I")]
    ref = C.Store(NODES, TARGET, rows).held
    for _ in range(40):
        rs = rows[:]; rng.shuffle(rs); ns = NODES[:]; rng.shuffle(ns)
        st = C.Store(ns, TARGET, rs)
        if {k: sorted(r["id"] for r in v) for k, v in st.held.items()} != {k: sorted(r["id"] for r in v) for k, v in ref.items()}:
            out.append(("order-free", "placement"))
        for k in KEYS[:10] + KEYS[40:50]:
            for rankfn in (C.rank_sha, TIE):
                if C.custodians(ns, k, TARGET, rankfn) != C.custodians(NODES, k, TARGET, rankfn): out.append(("order-free", "list"))
    for r in rows:
        if C.keys_of(r) != C.keys_of(dict(r)): out.append(("order-free", "keys"))
    ns = [N("a", "X"), N("b", "X"), N("c", "Y"), N("d", "Z")]
    for perm in itertools.permutations(ns):
        if C.custodians(list(perm), ("row", "r"), 3, TIE) != C.custodians(ns, ("row", "r"), 3, TIE): out.append(("order-free", "tie perm"))


def chain(kinds):
    rows = [R("c0", "msg")]
    for i, k in enumerate(kinds, 1):
        rows.append(R("c%d" % i, k, target="c%d" % (i - 1), root="c0"))
    return rows


def check_chain(out):
    n_chain = 0
    for n in range(1, 6):
        for kinds in itertools.product(("replace", "withdraw", "recant"), repeat=n - 1):
            rows = chain(kinds); n_chain += 1
            st = C.Store(NODES, TARGET, rows)
            for i, r in enumerate(rows):
                if r["id"] not in st.fetch(("row", r["id"])):
                    out.append(("chain", "holder of %s does not find it, %s" % (r["id"], kinds)))
                got = C.walk_forward(st, r["id"])
                if got != {x["id"] for x in rows[i + 1:]}:
                    out.append(("chain", "walk from c%d reaches %s, %s" % (i, sorted(got), kinds)))
    return n_chain


OPEN_POINT = {}


def check_keyplane(out):
    K, I, O = "kA", "idA", "ownerO"
    rec, rev = R("rec", "key:record", sub=K), R("rev", "key:revocation", sub=K)
    bnd, bnd2 = R("bnd", "ownership:binding", sub=K, author=O), R("bnd2", "ownership:binding", sub="kB", author=O)
    occ = R("occ", "identity:occurrence", sub=K, identity=I)
    wd = R("wd", "withdraw", target="rec", target_fam="key:record", sub=K)
    rc = R("rc", "recant", target="bnd", target_fam="ownership:binding", sub=K, author="wdr")   # author = the withdrawer
    rows = [rec, rev, bnd, bnd2, occ, wd, rc]
    st = C.Store(NODES, TARGET, rows)
    ids = lambda key: set(st.fetch(key))
    if not {"rec", "bnd", "rev", "occ", "wd", "rc"} <= ids(("key", K)): out.append(("keyplane", "one fetch: %s" % sorted(ids(("key", K)))))
    if "occ" not in ids(("key", I)): out.append(("keyplane", "occurrence not under identity"))
    if not {"bnd", "bnd2"} <= ids(("key", O)): out.append(("keyplane", "owner's key does not find its bindings: %s" % sorted(ids(("key", O)))))
    OPEN_POINT["owner finds withdrawal of its binding"] = "rc" in ids(("key", O))   # expected False: owner's key is not on the withdraw
    for r in rows:
        if r["id"] not in st.fetch(("row", r["id"])): out.append(("keyplane", "%s not findable by its row id" % r["id"]))
    # property: a well-formed withdraw's key equals its target's key
    tg = {r["id"]: r for r in rows}
    for w in (wd, rc):
        t = tg[w["target"]]
        if w["target_fam"] != t["fam"] or w["sub"] != t["sub"]: out.append(("keyplane", "fixture not well-formed"))
        if not ({k for k in C.keys_of(w) if k[0] == "key"} <= {k for k in C.keys_of(t) if k[0] == "key"}) or ("key", t["sub"]) not in C.keys_of(w):
            out.append(("keyplane", "withdraw %s key differs from its target's" % w["id"]))
    found = {r["id"] for r in st.fetch(("key", O)).values() if r["fam"] == "ownership:binding"}
    if found != {"bnd", "bnd2"}: out.append(("keyplane", "bound by owner %s" % sorted(found)))
    if "wd" not in ids(("key", K)): out.append(("keyplane", "withdraw of a key row not found"))
    # one custodian set for a key, whichever plane the row came from
    for r in (rec, rev, bnd, occ):
        if ("key", K) not in C.keys_of(r): out.append(("keyplane", "%s lacks the shared key" % r["id"]))


def check_withhold(out):
    Rr, W = R("R", "msg"), R("W", "withdraw", target="R")
    st = C.Store(NODES, TARGET, [Rr, W])
    cs = st.custodians(("row", "R"))
    n = len(cs)
    if n != TARGET: out.append(("withhold", "custodians %s" % cs)); return None
    # the gap: stop at the first custodian that serves; the first one withholds
    got1 = st.fetch(("row", "R"), withhold={cs[0]}, m=1)
    if not ("R" in got1 and "W" not in got1) and "stop_at_first" not in C.MUT: out.append(("withhold", "gap not shown"))
    # the mainline fetch rule (every custodian) with every withholder set that leaves one honest
    missed = 0
    for w in range(0, n):
        for ws in itertools.combinations(cs, w):
            got = st.fetch(("row", "R"), withhold=set(ws))
            if "R" not in got or "W" not in got: out.append(("withhold", "fetch rule misses W, withholders %s" % (ws,)))
    # quorum: first m custodians; m > withholders always closes it, m = withholders can miss
    q = {}
    for w in range(0, n):
        for m in range(1, n + 1):
            bad = [ws for ws in itertools.combinations(cs, w) if "W" not in st.fetch(("row", "R"), withhold=set(ws), m=m)] if "stop_at_first" not in C.MUT else []
            q[(w, m)] = len(bad)
    if "stop_at_first" not in C.MUT:
        for (w, m), b in q.items():
            if (m > w) != (b == 0): out.append(("withhold", "quorum m=%d vs %d withholders: %d misses" % (m, w, b)))
    return q


def anchor_fixture():
    rows = [R("b0", "ownership:binding", sub="N0", author="O0", claimed_at=100), R("o0", "identity:occurrence", sub="N0", identity="I0", claimed_at=100, deps=["b0"]),
            R("b1", "ownership:binding", sub="N1", author="O1", claimed_at=800), R("o1", "identity:occurrence", sub="N1", identity="I1", claimed_at=800, deps=["b1"]),
            R("P", "period", claimed_at=900, deps=["o0", "o1"])]
    late = [R("b2", "ownership:binding", sub="N2", author="O2", claimed_at=500, deps=["P"]),
            R("o2", "identity:occurrence", sub="N2", identity="I2", claimed_at=500, deps=["P", "b2"]),   # backdated, causally after P
            R("b3", "ownership:binding", sub="N3", author="O3", claimed_at=100),
            R("o3", "identity:occurrence", sub="N3", identity="I3", claimed_at=100, deps=["b3"])]       # backdated, concurrent with P
    joins = {"N0": ("b0", "o0"), "N1": ("b1", "o1"), "N2": ("b2", "o2"), "N3": ("b3", "o3")}
    return rows, late, joins


def views(rows, late):
    byid = {r["id"]: r for r in late}
    for k in range(len(late) + 1):
        for sub in itertools.combinations(late, k):
            ids = {r["id"] for r in sub}
            if all(d in ids or d not in byid for r in sub for d in r["deps"]):
                yield dict(rows=rows + list(sub))


def check_period(out):
    rows, late, joins = anchor_fixture()
    res = {}
    for v in views(rows, late):
        ns = C.ranking_nodes(v, joins, "P", 1000)
        res.setdefault(tuple(ns), 0); res[tuple(ns)] += 1
        pool = [N(x, "ow" + x) for x in ns]
        for k in KEYS[:6]:   # the custodian list is a function of the nodes that rank, hence of the view only through them
            res.setdefault(("cust", k, tuple(C.custodians(pool, k, 2, C.rank_sha, b"P"))), 0)
    outcomes = {k for k in res if k and k[0] != "cust"}
    custs = {}
    for k in res:
        if k and k[0] == "cust": custs.setdefault(k[1], set()).add(k[2])
    if outcomes != {("N0", "N1")}: out.append(("period", "readers holding P disagree or a late node ranks: %s" % sorted(outcomes)))
    if any(len(v) != 1 for v in custs.values()): out.append(("period", "custodian lists differ between readers"))
    return outcomes


def period_demo():
    """Anchor (ii): what it does with the same views."""
    C.MUT.add("anchor_claimed")
    try:
        rows, late, joins = anchor_fixture()
        return {tuple(C.ranking_nodes(v, joins, "P", 1000)) for v in views(rows, late)}
    finally:
        C.MUT.discard("anchor_claimed")


def check(plant=None):
    C.MUT.clear()
    if plant: C.MUT.add(plant)
    out = []
    try:
        check_keys(out); check_order(out); check_order_free(out); n = check_chain(out); check_keyplane(out)
        check_withhold(out); check_period(out)
    finally:
        C.MUT.clear()
    return out


PLANTS = ("chain_root", "target_unread", "family_in_key", "occurrence_no_identity", "binding_no_owner", "two_per_owner",
          "tie_higher_kid", "stop_at_first", "anchor_claimed")


def main():
    problems = check(None)
    for p, where in problems[:20]: print("%s: %s" % (p, where))
    caught = 0
    for plant in PLANTS:
        b = check(plant)
        caught += bool(b)
        print("  plant %-24s %s (%s)" % (plant, "caught" if b else "NOT CAUGHT", ", ".join(sorted({p for p, _ in b}))))
        if not b: problems.append(("plant", plant))
    C.MUT.clear()
    o = []
    nchains = check_chain(o)
    q = check_withhold([])
    print("  open point for CC: a reader holding only an owner's key finds the owner's bindings but %s a withdrawal of one"
          % ("ALSO finds" if OPEN_POINT.get("owner finds withdrawal of its binding") else "does NOT find"))
    print("  withholding: stop-at-first misses W when the first custodian withholds; every-custodian never misses; quorum misses (withholders w, asked m): %s"
          % ", ".join("w=%d,m=%d:%d" % (w, m, b) for (w, m), b in sorted(q.items()) if b))
    print("  period views: anchor (i) outcomes %s ; anchor (ii) outcomes %s"
          % (sorted(check_period([])), sorted(period_demo())))
    print("RESULT: %s: key cases, eligibility and order, is_custodian agreement, order-free, %d chains (replace/withdraw/recant, length <= 5) walked "
          "forward, key plane one-fetch with owner and identity, withholding (every-custodian closes it), period anchors (i) vs (ii); "
          "%d of %d planted breaks caught" % ("ok" if not problems else "FAIL", nchains, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
