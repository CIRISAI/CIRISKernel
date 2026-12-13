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
import period as PR  # noqa: E402

R, N = C.row, C.node
TIE = lambda ck, kid, period=b"": b""
NODES = [N("n%02d" % i, "o%d" % (i % 7)) for i in range(14)]    # 7 owners, two nodes each
TARGET = 3
KEYS = [("row", "r%d" % i) for i in range(40)] + [("key", "k%d" % i) for i in range(40)]


def check_keys(out):
    def want(label, got, exp):
        if got != exp: out.append(("keys", "%s: %s != %s" % (label, sorted(got), sorted(exp))))
    want("ordinary row", C.keys_of(R("a", "msg")), {("row", "a")})
    want("replacing row", C.keys_of(R("b", "replace", target="a")), {("row", "b"), ("row", "a")})
    want("a non-composer naming a row is not placed at its places", C.keys_of(R("x", "msg", target="a")), {("row", "x")})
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
    rows = [R("a", "msg"), R("b", "replace", target="a"), R("w", "withdraw", target="b"),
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


# ---- fetch default (ruling 1): rows naming R from every place, a silent place passed over ----------------------
def check_fetch_default(out):
    Rr, W = R("R", "msg"), R("W", "withdraw", target="R")
    st = C.Store(NODES, TARGET, [Rr, W])
    cs = st.custodians(("row", "R"))
    # R's bytes: the first custodian that serves (a withholder serves R)
    if (st.fetch_row_bytes("R", withhold={cs[0]}) or {}).get("id") != "R": out.append(("fetch", "R's bytes"))
    if st.fetch_row_bytes("R", down={cs[0], cs[1]}) is None: out.append(("fetch", "R's bytes past silent places"))
    # a silent place is passed over; W returned while an answering holder is honest (any down/withholder split)
    for d in range(0, TARGET + 1):
        for down in itertools.combinations(cs, d):
            for w in range(0, TARGET + 1):
                for ws in itertools.combinations(cs, w):
                    honest_up = [c for c in cs if c not in down and c not in ws]
                    got = st.fetch(("row", "R"), withhold=set(ws), down=set(down))
                    if bool(honest_up) != ("W" in got):
                        out.append(("fetch", "down %s withhold %s: W %s, honest up %s" % (down, ws, "W" in got, honest_up)))
    # consequence: W is kept back only where every answering place withholds
    if "W" in st.fetch(("row", "R"), withhold=set(cs)): out.append(("fetch", "all places withhold yet W returned"))
    if st.PLACES != 10: out.append(("fetch", "ten places"))
    # the ask is for the three composers carrying refs.target, not every row naming R
    Rm = R("M", "msg", target="R")      # a row that names R but is no composer
    st2 = C.Store(NODES, TARGET, [Rr, W, R("S", "replace", target="R"), R("Q", "recant", target="R"), Rm])
    if set(st2.fetch_naming("R")) != {"W", "S", "Q"}: out.append(("fetch", "naming set %s" % sorted(st2.fetch_naming("R"))))
    if "M" in st2.fetch(("row", "R")): out.append(("fetch", "a non-composer is asked for"))


# ---- anchor (i) on the binding, the world of the period row ------------------------------------------------------
HONEST = ["H%d" % i for i in range(8)]
ATT = ["A1", "A2", "A3"]
FACT = dict(occurrence_live=True, transport_destination=True, opted_out=False, device_class="server", holds_serve_seat=False)


def world():
    rows, facts = [], {}
    for i, k in enumerate(HONEST):
        rows.append(R("b" + k, "ownership:binding", sub=k, author="oH%d" % i, claimed_at=100)); facts[k] = dict(FACT, claimed_at=100)
    for k in ATT:
        rows.append(R("b" + k, "ownership:binding", sub=k, author="OA", claimed_at=100)); facts[k] = dict(FACT, claimed_at=100)
    rows.append(R("P1", "period", value=b"v1", claimed_at=900, signer="H0", deps=[r["id"] for r in rows]))
    late = [R("r" + k, "ownership:binding", sub=k, author="F" + k, target="b" + k, claimed_at=1200, deps=["P1"]) for k in ATT]
    late.append(R("wd", "withdraw", target="bH0", target_fam="ownership:binding", sub="H0", author="oH0", deps=["P1"]))
    late.append(R("bL1", "ownership:binding", sub="L1", author="oL1", claimed_at=500, deps=["P1"]))   # backdated claim
    late.append(R("occH1", "identity:occurrence", sub="H1", identity="iH1", deps=["P1"]))              # occurrence after P
    facts["L1"] = dict(FACT, claimed_at=500)
    return rows, late, facts


def views(rows, late):
    byid = {r["id"]: r for r in late}
    for k in range(len(late) + 1):
        for sub in itertools.combinations(late, k):
            ids = {r["id"] for r in sub}
            if all(d in ids or d not in byid for r in sub for d in r["deps"]):
                yield ids, rows + list(sub)


def expected_ranking(ids):
    ex = {k for k in HONEST[1:]}
    if "wd" not in ids: ex.add("H0")
    ex |= {k for k in ATT if "r" + k not in ids}
    return ex


def check_anchor(out):
    rows, late, facts = world()
    seen, prev = [], {}
    for ids, vrows in views(rows, late):
        ns = PR.ranking_nodes(vrows, facts, "P1", 1000)
        got = {n["kid"] for n in ns}
        if got != expected_ranking(ids):
            out.append(("anchor", "view %s ranks %s, expected %s" % (sorted(ids), sorted(got), sorted(expected_ranking(ids)))))
        if "L1" in got: out.append(("anchor", "late node entered"))
        if {n["kid"] for n in ns if n["kid"] in ATT and n["owner"] != "OA"}:
            out.append(("anchor", "a re-bound node ranks under a fresh owner"))
        seen.append((ids, got))
    # monotone: a view holding more rows ranks a subset (late rows only take nodes away)
    for i1, g1 in seen:
        for i2, g2 in seen:
            if i1 <= i2 and not g2 <= g1: out.append(("anchor", "late rows added a node"))
    # the owner of A1..A3 holds at most one place per key, rebound or not; the attack (three fresh owners) takes none
    full = rows + late
    att_nodes = PR.ranking_nodes(full, facts, "P1", 1000)
    for k in KEYS[:30]:
        if set(C.custodians(att_nodes, k, TARGET, C.rank_sha, b"v1")) & set(ATT):
            out.append(("anchor", "rebound nodes hold places"))
    return len(seen)


def anchor_ii_demo():
    C.MUT.add("anchor_claimed")
    try:
        rows, late, facts = world()
        return {tuple(sorted(n["kid"] for n in PR.ranking_nodes(v, facts, "P1", 1000))) for _, v in views(rows, late)}
    finally:
        C.MUT.discard("anchor_claimed")


def check_novalue(out):
    rows, late, facts = world()
    nodes_all = [C.node(k, "o" + k, device_class="server", holds_serve_seat=(k == "H3")) for k in HONEST]
    p0 = R("P0", "period", value=None, signer="H0", deps=[r["id"] for r in rows[:-1]])
    base = rows[:-1] + [p0]
    for k in KEYS[:30]:
        if PR.places(base, facts, k, TARGET): out.append(("novalue", "a node holds a place with no period value"))
    if PR.fallback_holders("H0", nodes_all) != ["H0", "H3"]: out.append(("novalue", "fallback is the signer plus a serve seat"))
    # a later period with no value keeps the last value; salt and standing set from the same row (P1)
    p2 = R("P2", "period", value=None, prev="P1", signer="H1", deps=["P1", "bL1x"])
    nb = R("bL1x", "ownership:binding", sub="L1", author="oL1", claimed_at=500, deps=["P1"])
    w2 = rows + [nb, p2]
    if PR.value_in_force(w2) != (b"v1", "P1"): out.append(("novalue", "last value not kept: %s" % (PR.value_in_force(w2),)))
    for k in KEYS[:30]:
        if PR.places(w2, facts, k, TARGET, 1000) != PR.places(rows, facts, k, TARGET, 1000):
            out.append(("novalue", "standing set read from the later row, not the row carrying the value"))
    # a later period WITH a value reads its own set (same row for salt and set): L1 stands under P3
    p3 = R("P3", "period", value=b"v3", prev="P2", signer="H2", deps=["P2"])
    if PR.value_in_force(w2 + [p3]) != (b"v3", "P3"): out.append(("novalue", "new value"))
    if "L1" not in {n["kid"] for n in PR.ranking_nodes(w2 + [p3], facts, "P3")}: out.append(("novalue", "set at P3"))
    # a frozen value admits no late entry: every view holding P1 has the same places
    ref = None
    for ids, v in views(rows, late):
        pl = tuple(tuple(PR.places(v, facts, k, TARGET)) for k in KEYS[:10])
        # views may drop nodes (late endings/rebinds); late ENTRY is the property: places never include a late node
        for t in pl:
            if "L1" in t: out.append(("novalue", "late entry in a frozen value"))


def check_signer(out):
    rng = random.Random(7)
    DN = [C.node("d%02d" % i, "q%02d" % i) for i in range(14)]
    own = {"q00", "q01", "q02", "q03"}
    keys = KEYS[:40]
    gain, trials = 0, 60
    for t in range(trials):
        va, vb = b"va%d" % rng.randrange(10**9), b"vb%d" % rng.randrange(10**9)
        sc = lambda v: PR.own_count(v, keys, DN, own, TARGET)
        got = PR.chosen_value([va, vb], va, sc)
        gain += sc(got) - sc(va)
    nv, cg = composite_demo()
    if not (nv > 1 and cg > 0): out.append(("signer", "composite does not give the aggregator a choice"))
    if gain != 0: out.append(("signer", "the period row's signer steers the value: gain %d over %d" % (gain, trials)))
    return gain


def composite_demo():
    rng = random.Random(11)
    DN = [C.node("d%02d" % i, "q%02d" % i) for i in range(14)]
    own, keys = {"q00", "q01", "q02", "q03"}, KEYS[:40]
    g, n = 0, 40
    for t in range(n):
        shares = [b"share%d_%d" % (i, rng.randrange(10**9)) for i in range(5)]
        vals = PR.composite_values(shares, 3)
        honest = PR.composite_values(shares, 5)
        h = next(iter(honest))
        sc = lambda v: PR.own_count(v, keys, DN, own, TARGET)
        g += max(sc(v) for v in vals) - sc(h)
    return len(vals), g / n


# ---- wager alpha ------------------------------------------------------------------------------------------------
def alpha_report(out):
    rng = random.Random(5)
    seats = ["s%d" % i for i in range(5)]
    op = {k: bytes([i + 1]) * 8 for i, k in enumerate(seats)}
    commits = [(k, PR.commit_of(k, op[k])) for k in seats]
    stay = b"stay-value"
    new = PR.alpha_new(seats, op)
    # one seat's reachable values (others open honestly): open or withhold
    for s in seats:
        reach = {PR.alpha_value(seats, commits, op, stay), PR.alpha_value(seats, commits, {k: v for k, v in op.items() if k != s}, stay)}
        if reach != {new, stay}: out.append(("alpha", "seat %s reaches %d values" % (s, len(reach))))
    # a coalition of two: still two values
    reach = {PR.alpha_value(seats, commits, {k: v for k, v in op.items() if k not in cs}, stay)
             for cs in itertools.chain([()], itertools.combinations(seats, 2))}
    if reach != {new, stay}: out.append(("alpha", "coalition reaches %d values" % len(reach)))
    # equivocation: a seat commits two openings. void rule: two values; "either" rule: three (a kill if adopted)
    alt = b"\x99" * 8
    eqc = commits + [("s2", PR.commit_of("s2", alt))]
    r_void = {PR.alpha_value(seats, eqc, h, stay) for h in (op, dict(op, s2=alt), {k: v for k, v in op.items() if k != "s2"})}
    r_either = {PR.alpha_value(seats, eqc, h, stay, "either") for h in (op, dict(op, s2=alt), {k: v for k, v in op.items() if k != "s2"})}
    if len(r_void) > 1: out.append(("alpha", "equivocation does not void: %d values" % len(r_void)))
    for m in (1, 2, 3, 4):       # collusion: m seats, every open/withhold pattern: exactly two values
        reach = set()
        for cs in itertools.combinations(seats, m):
            for k in range(m + 1):
                for wh in itertools.combinations(cs, k):
                    reach.add(PR.alpha_value(seats, commits, {x: v for x, v in op.items() if x not in wh}, stay))
        if reach != {new, stay}: out.append(("alpha", "%d colluding seats reach %d values" % (m, len(reach))))
        # openings by withdrawn seats count: any colluders withdrawn after committing, any open/withhold pattern
        reach = set()
        for cs in itertools.combinations(seats, m):
            for k in range(m + 1):
                for wh in itertools.combinations(cs, k):
                    for j in range(m + 1):
                        for wd in itertools.combinations(cs, j):
                            reach.add(PR.alpha_value(seats, commits, {x: v for x, v in op.items() if x not in wh}, stay, withdrawn=wd))
        if reach != {new, stay}: out.append(("alpha", "%d colluding seats, openings by withdrawn seats: %d values" % (m, len(reach))))
    if len(r_either) != 3: out.append(("alpha", "either rule: %d" % len(r_either)))
    # standing set is read from the commitments' past: the same in every causally closed view of openings and late rows
    rows = [R("b" + k, "ownership:binding", sub=k, author="o" + k, claimed_at=1) for k in seats]
    cm = [R("c" + k, "msg", deps=["b" + k]) for k in seats]
    late = [R("o" + k, "msg", deps=["c" + k]) for k in seats] + [R("bX", "ownership:binding", sub="X", author="oX", deps=["c" + seats[0]])]
    standing, vals = set(), set()
    for ids, v in views(rows + cm, late):
        byid = index_rows(v)
        pa = set()
        for k in seats: pa |= C.past(byid, "c" + k) | {"c" + k}
        standing.add(frozenset(r["sub"] for r in v if r["fam"] == "ownership:binding" and r["id"] in pa))
        held = {k: op[k] for k in seats if "o" + k in ids}
        vals.add(PR.alpha_value(seats, commits, held, stay))
    if len(standing) != 1: out.append(("alpha", "views give %d standing sets" % len(standing)))
    if vals != {new, stay}: out.append(("alpha", "values across views: %d" % len(vals)))
    # the withholding seat's option: gain by publication order
    DN = [C.node("d%02d" % i, "q%02d" % i) for i in range(14)]
    keys, own = KEYS[:40], {"q00"}
    sc = lambda v: PR.own_count(v, keys, DN, own, TARGET)
    pm = sum(sc(b"prior%d" % i) for i in range(200)) / 200.0
    T, honest_open, last, first = 400, 0, 0, 0
    for t in range(T):
        stay_t = b"stay%d" % rng.randrange(10**9)
        newv = PR.alpha_new(seats, {k: bytes([rng.randrange(256)]) * 8 for k in seats})
        cn, cs = sc(newv), sc(stay_t)
        honest_open += cn
        last += max(cn, cs)                 # opens last: sees every other opening, so knows the new value exactly
        first += cn if pm >= cs else cs     # opens before the others: knows only the stay value and the prior mean
    A_hold = alpha_hold(out)
    return dict(hold=A_hold, union=alpha_union(out), last_gain=(last - honest_open) / T, first_gain=(first - honest_open) / T, honest=honest_open / T,
                reach_void=len(r_void), reach_either=len(r_either))


def alpha_hold(out):
    """The hold across periods (rule A: the seat set from the union of the pasts of the period's commitments; an opening counts by its
    commitment). Duration as a function of when the withdrawal lands; and an honest seat withdrawn between commitment and opening."""
    p0, P, table = 3, 10, {}
    for tw in (1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 20.0):
        sim = PR.hold_sim("A", p0, tw, P)
        held = [p for p, ok, _ in sim if not ok]
        exp = [p for p in range(p0, P + 1) if tw > p - 0.9]   # withholding from p0 on; the withdrawal is not yet in the commitments' pasts
        if held != exp: out.append(("hold", "tw %s held %s expected %s" % (tw, held, exp)))
        table[tw] = len(held)
    # 2. an honest seat withdrawn between its commitment and its opening, which then opens: no hold (nobody withholds)
    for tw in [x / 10.0 for x in range(5, 105, 3)] + [2.5, 3.0]:
        held = [p for p, ok, _ in PR.hold_sim("A", P + 5, tw, P) if not ok]
        if held: out.append(("hold", "honest seat withdrawn at %s causes a hold in %s" % (tw, held)))
    # ends exactly when the withdrawal is in the commitments' past: fix period p, move the reader's time (the value of p once opened
    # does not depend on the reader's clock; the hold of p does not end for a reader that merely holds the withdrawal)
    p, tw = 5, 5.2
    flips = [(r, [o for q, o, _ in PR.hold_sim("A", 3, tw, 8, read_at=r) if q == p][0]) for r in (4.0, 5.0, 5.15, 5.25, 5.5, 6.5, 9.5)]
    if any(ok for r, ok in flips): out.append(("hold", "a reader holding the withdrawal ends the hold of a period committed before it %s" % flips))
    return table


def alpha_union(out):
    """Standing from the UNION of the pasts of the commitments, and what the seats can do with it."""
    seats = ["H0", "H1", "H2", "H3", "H4"]
    hon = ["H%d" % i for i in range(8)]
    rows = [R("b" + k, "ownership:binding", sub=k, author="o" + k) for k in hon]
    facts = {k: dict(FACT) for k in hon}
    known = ["b" + k for k in hon]

    def build(cites_own_only_seat=None, adds=()):
        cm = []
        for s in seats:
            own = ["b" + s]
            deps = PR.commit_cites(own, known)
            if s == cites_own_only_seat: deps = own
            if s == "H1": deps = deps + [r["id"] for r in adds]
            cm.append(R("c" + s, "msg", deps=deps))
        late = [R("bL", "ownership:binding", sub="L", author="oL", deps=[])]
        facts["L"] = dict(FACT)
        return rows + list(adds) + cm + late, [c["id"] for c in cm]

    for k in ("H5",):
        pass
    full, cids = build()
    st_full = {n["kid"] for n in PR.standing_nodes(full, facts, cids)}
    if st_full != set(hon): out.append(("union", "standing %s" % sorted(st_full)))
    one, cids1 = build(cites_own_only_seat="H4")
    st_one = {n["kid"] for n in PR.standing_nodes(one, facts, cids1)}
    if st_one != st_full: out.append(("union", "one seat citing its own only changed standing: %s" % sorted(st_one ^ st_full)))
    # a seat adds its own late nodes at commitment time: under union they stand
    sy = [R("bY%d" % i, "ownership:binding", sub="Y%d" % i, author="oY%d" % i) for i in range(12)]
    for r in sy: facts[r["sub"]] = dict(FACT)
    pick = sy[:3]
    wadd, cadd = build(adds=pick)
    st_add = {n["kid"] for n in PR.standing_nodes(wadd, facts, cadd)}
    if not {r["sub"] for r in pick} <= st_add: out.append(("union", "added nodes do not stand"))
    if "L" in st_add: out.append(("union", "a node after the commitments stands"))
    # the gain: choose 3 of 12 candidate nodes at commitment time (value unknown) vs at random
    rng = random.Random(3)
    base_nodes = [C.node(k, "o" + k) for k in hon]
    cands = [C.node("Y%d" % i, "oY%d" % i) for i in range(12)]
    own = {"oH0"} | {n["owner"] for n in cands}
    keys = KEYS[:40]
    guess = b"guess"
    dil = sel = rnd = 0.0
    T = 300
    for t in range(T):
        v = b"val%d" % rng.randrange(10**9)
        score = lambda chosen, vv: PR.own_count(vv, keys, base_nodes + chosen, own, TARGET)
        by_guess = sorted(cands, key=lambda n: -score([n], guess))[:3]
        by_value = sorted(cands, key=lambda n: -score([n], v))[:3]          # a value known: not available at commitment time
        use = by_value if "seat_adds_at_commitment" in C.MUT else by_guess
        rand = rng.sample(cands, 3)
        sel += score(use, v); rnd += score(rand, v); dil += score([], v)
    gain_sel, gain_dil = (sel - rnd) / T, (rnd - dil) / T
    if abs(gain_sel) > 0.6: out.append(("union", "choosing added nodes gains %.2f over random" % gain_sel))
    return dict(selection_gain=gain_sel, sybil_dilution_gain=gain_dil, baseline=dil / T)


def index_rows(rows):
    return {r["id"]: r for r in rows}


# ---- wager beta -------------------------------------------------------------------------------------------------
def beta_report(out):
    P = PR
    n = 12
    bs = [P.mkrow("ownership:binding", sub="N%02d" % i, author="o%02d" % i) for i in range(n)]
    facts = {"N%02d" % i: dict(FACT) for i in range(n)}
    Rr = P.mkrow("msg", deps=[b["id"] for b in bs[:10]])         # R: nodes 10, 11 bind after it (not in its past)
    laterb = [P.mkrow("ownership:binding", sub=s, author="o" + s, deps=[Rr["id"]]) for s in ("N10", "N11")]
    allrows = bs[:10] + [Rr]
    W = P.mkrow("withdraw", deps=[Rr["id"]], target=Rr["id"])
    # circular: a reader holding only R's id needs R to compute the places
    try:
        P.beta_places([], facts, Rr["id"], ("row", Rr["id"]), TARGET); circular = False
    except P.NeedRow:
        circular = True
    # break the circle: R from anyone (the id checks the bytes), then its ancestry, then the places for rows naming R
    holders = {"liar": ("lie", {}), "mute": ("none", {}), "ok": ("honest", {r["id"]: r for r in allrows + laterb})}
    def get(rid):
        for mode, held in holders.values():
            r = held.get(rid)
            if mode == "lie" and rid in holders["ok"][1]: r = dict(holders["ok"][1][rid], author="evil", signer="evil")
            if mode == "none": r = None
            if r is not None and P.digest_of(r) == rid:
                return r
        return None
    liar_rejected = P.digest_of(dict(Rr, signer="evil")) != Rr["id"]
    got, todo, fetches = {}, [Rr["id"]], 0
    while todo:
        x = todo.pop()
        if x in got: continue
        r = get(x); fetches += 1
        if r is None: break
        got[x] = r; todo += [d for d in r["deps"]]
    reader_places = {k: P.beta_places(list(got.values()), facts, Rr["id"], ("row", Rr["id"]), TARGET)[0] for k in ("a",)}
    full_places = P.beta_places(allrows + laterb, facts, Rr["id"], ("row", Rr["id"]), TARGET)[0]
    resolved = reader_places["a"] == full_places and "N10" not in full_places
    if not (circular and liar_rejected and resolved): out.append(("beta", "circle %s liar %s resolved %s" % (circular, liar_rejected, resolved)))
    # the rank-order walk under minted later nodes
    steps, disagree = {}, {}
    ten = [P.mkrow("ownership:binding", sub="N%02d" % i, author="o%02d" % i) for i in range(30)]
    for M in (0, 10, 100, 1000):
        f = {"N%02d" % i: dict(FACT) for i in range(30)}
        rows = list(ten)
        rr = P.mkrow("msg", deps=[b["id"] for b in ten])
        rows.append(rr)
        for j in range(M):
            s = "m%04d" % j
            rows.append(P.mkrow("ownership:binding", sub=s, author="om" + s, deps=[rr["id"]])); f[s] = dict(FACT)
        tot, dis = 0, 0
        ks = [("row", "k%d" % i) for i in range(20)]
        for k in ks:
            pl, st = P.beta_places(rows, f, rr["id"], k, TARGET)
            pc, _ = P.beta_places(rows, f, rr["id"], k, TARGET, cap=10)
            tot += st; dis += (pl != pc)
        steps[M], disagree[M] = tot / len(ks), dis
    unbounded = steps[1000] > 20 * max(steps[0], 1) and disagree[1000] > 0
    past_cost = len(C.past(index_rows(rows), rr["id"]))
    if not unbounded: out.append(("beta", "walk not unbounded: %s" % steps))
    # key planes: the salt of a key's custody is the row that introduces it
    rec = P.mkrow("key:record", sub="K"); bd = P.mkrow("ownership:binding", sub="K", author="O", deps=[rec["id"]])
    oc = P.mkrow("identity:occurrence", sub="K", identity="I", deps=[bd["id"]])
    chain1 = P.introducing_rows("K", [rec, bd, oc])
    rec2 = P.mkrow("key:record", sub="K", author="issuer2"); bdc = P.mkrow("ownership:binding", sub="K", author="O")
    conc = P.introducing_rows("K", [rec2, bdc, rec])
    held_only_key = P.key_salt("K", [])
    if not (len(chain1) == 1 and len(conc) == 3 and held_only_key is None):
        out.append(("beta", "key plane salts %s %s %s" % (chain1, conc, held_only_key)))
    # grinding: a signer mints candidate R ids and keeps the one whose places are all its own owners
    DN = [C.node("d%02d" % i, "q%02d" % i) for i in range(20)]
    own = {"q%02d" % i for i in range(6)}
    byk = {x["kid"]: x["owner"] for x in DN}
    def tries(salt_of, start):
        for t in range(1, 20001):
            rid = "g%d_%d" % (start, t)
            cs = C.custodians(DN, ("row", rid), TARGET, C.rank_sha, salt_of(rid))
            if all(byk[c] in own for c in cs): return t, rid
        return 20000, None
    tb = [tries(lambda r: r.encode(), s)[0] for s in range(20)]
    tp = [tries(lambda r: b"v1", s)[0] for s in range(20)]
    tr, rid = tries(lambda r: r.encode(), 99)
    st = C.Store(DN, TARGET, [R(rid, "msg"), R("Wg", "withdraw", target=rid)])
    hidden = "Wg" not in st.fetch(("row", rid), withhold=set(st.custodians(("row", rid))))
    return dict(circular=circular, liar_rejected=liar_rejected, resolved=resolved, fetches=fetches, steps=steps, disagree=disagree,
                past_cost=past_cost, chain1=len(chain1), conc=len(conc), grind_beta=sum(tb) / len(tb), grind_period=sum(tp) / len(tp),
                expected=1140 / 20.0, hidden=hidden)


def check(plant=None):
    C.MUT.clear()
    if plant: C.MUT.add(plant)
    out = []
    try:
        check_keys(out); check_order(out); check_order_free(out); n = check_chain(out); check_keyplane(out)
        check_withhold(out); check_fetch_default(out); check_anchor(out); check_novalue(out); check_signer(out)
        alpha_report(out); beta_report(out)
    finally:
        C.MUT.clear()
    return out


PLANTS = ("chain_root", "target_unread", "family_in_key", "occurrence_no_identity", "binding_no_owner", "two_per_owner",
          "tie_higher_kid", "stop_at_first", "anchor_claimed", "rebound_after_period", "ended_after_still_ranks", "genesis_set",
          "signer_picks_period_row", "equivocation_accepted", "value_over_held", "anchor_common_past", "commitment_cites_own_only",
          "seat_adds_at_commitment", "opening_needs_standing")


def main():
    problems = check(None)
    for p, where in problems[:20]: print("%s: %s" % (p, where))
    caught = 0
    for plant in PLANTS:
        b = check(plant)
        caught += bool(b)
        print("  plant %-26s %s (%s)" % (plant, "caught" if b else "NOT CAUGHT", ", ".join(sorted({p for p, _ in b}))))
        if not b: problems.append(("plant", plant))
    C.MUT.clear()
    o = []
    nchains = check_chain(o)
    q = check_withhold([])
    print("  open point for CC: a reader holding only an owner's key finds the owner's bindings but %s a withdrawal of one"
          % ("ALSO finds" if OPEN_POINT.get("owner finds withdrawal of its binding") else "does NOT find"))
    print("  fetch: R's bytes from the first custodian that serves; rows naming R from every answering place of the target (a silent "
          "place passed over, at most ten tried); W is kept back only where every answering place withholds")
    print("  withholding, stop-at-first and quorum (withholders w, asked m) misses: %s"
          % ", ".join("w=%d,m=%d:%d" % (w, m, b) for (w, m), b in sorted(q.items()) if b))
    print("  anchor (i) on the binding: %d views, ranking set exact in each; anchor (ii) outcomes over the same views: %d distinct sets"
          % (check_anchor([]), len(anchor_ii_demo())))
    nv, cg = composite_demo()
    print("  census composite (CC 6.1.9): the aggregator reaches %d values, mean gain %.2f own places over 40 keys: the composite FAILS "
          "(signer gets a choice); derived value: gain 0" % (nv, cg))
    ao, bo = [], []
    A = alpha_report(ao)
    B = beta_report(bo)
    print("  ALPHA %s: any seat or pair reaches {new, stay} only (2 values); equivocation reaches %d (void rule) or %d (either rule: a kill "
          "if adopted); one standing set in every closed view; values across views {new, stay}. Withholding option, own places over 40 "
          "keys: honest open %.2f, last opener %.2f (+%.2f), first opener %.2f (+%.2f). A silent seat freezes the value."
          % ("KILLED" if ao else "SURVIVES", A["reach_void"], A["reach_either"], A["honest"], A["honest"] + A["last_gain"], A["last_gain"],
             A["honest"] + A["first_gain"], A["first_gain"]))
    print("  HOLD (seat s0 withholds every opening from period 3; periods held, by the time its withdrawal lands; the seat set is the union of the "
          "pasts of the period's commitments; an opening counts by its commitment): %s; an honest seat withdrawn between commitment and "
          "opening, then opening: no hold"
          % "; ".join("tw=%s: %d" % (tw, n) for tw, n in sorted(A["hold"].items())))
    print("  UNION anchor: choosing the added nodes at commitment time gains %+.2f own places over random (baseline with no added nodes %.2f, "
          "added at random %+.2f over baseline: the cost of extra owners, not of knowledge)"
          % (A["union"]["selection_gain"], A["union"]["baseline"], A["union"]["sybil_dilution_gain"]))
    print("  BETA %s: circle broken by fetching R from anyone (id checks bytes; liar rejected %s; %d fetches; places match the full reader %s); "
          "rank-order walk steps by minted nodes %s, readers capped at 10 disagree on keys %s, past-walk cost %d rows regardless; key plane: "
          "introducing rows one in a chain (%d), %d when concurrent, and a reader holding only the key has no salt; grinding tries to take "
          "all places with 6 of 20 owners: beta %.0f, period %.0f (expected %.0f), W kept back after the grind: %s"
          % ("KILLED" if (B["steps"][1000] > 20 * B["steps"][0] or B["conc"] != 1) else "SURVIVES", B["liar_rejected"],
             B["fetches"], B["resolved"], {m: round(s, 1) for m, s in B["steps"].items()}, B["disagree"], B["past_cost"], B["chain1"],
             B["conc"], B["grind_beta"], B["grind_period"], B["expected"], B["hidden"]))
    print("RESULT: %s: key cases, eligibility and order, is_custodian agreement, order-free, %d chains (replace/withdraw/recant, length <= 5) walked "
          "forward, key plane one-fetch with owner and identity, default fetch (every answering place, silent places passed over), anchor (i) "
          "on the binding vs (ii), no period value, signer choice, alpha, beta; %d of %d planted breaks caught"
          % ("ok" if not problems else "FAIL", nchains, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
