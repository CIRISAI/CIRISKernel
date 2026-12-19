#!/usr/bin/env python3
"""The suites in force (root.py: Root.suites_in_force, suite_door, the two refusals), CC 2.6.1.13 "Suites in force" and
"Adding and retiring", CC 3.2 T6 "Two successors of one bundle", CC 2.6.1.7, CC 3.3.2, CC 2.6.1.11, CC 2.6.1.3.

Each case is held bundles, a reader and the answer; every one is run in EVERY order the bundles (and, for several
tips, the reader's acknowledgements) can arrive in, and must give one answer. A planted break (a MUTATION of root.py)
is caught when some case then gives another answer.
Run: python3 -I models/trust_root/check_root_suites.py
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import root as RT  # noqa: E402

B, RD = RT.bundle, RT.reader
F = "fam"
H3 = ("h1", "h2", "h3")
SIG, KX, DG = "signature", "key_exchange", "digest"
D_SIG, D_SIG2 = -70100, -70101
KX1, KX2, KX_V1 = ("x25519_mlkem768_aes256_gcm_hkdf_sha256", "xwing_hpke_aes256_gcm_hkdf_sha256", "x25519_aes256_gcm_hkdf_sha256")
D_DG = -16
DEF = RT.DEFAULT_SUITES
IMPL = {SIG: frozenset({D_SIG, D_SIG2}), KX: frozenset({KX1, KX2}), DG: frozenset({D_DG})}


def ch(name, sig=(D_SIG,), kx=(KX1, KX2), dg=(D_DG,), suites=True, **more):
    c = {"name": name, "duties": ("infra",)}
    if suites: c["suites"] = {SIG: tuple(sig), KX: tuple(kx), DG: tuple(dg)}
    c.update(more)
    return c


def nxt(i, prev, holders, signers, version=1, charter=RT.C0, seats=("n1",), **kw):
    prev = (prev,) if isinstance(prev, str) else tuple(prev)
    return B(i, F, version, holders, prev=prev, charter=charter, seats=seats, stmts=[(k, 0) for k in signers], **kw)


def sets(**kw):
    out = dict(DEF)
    out.update({k: frozenset(v) for k, v in kw.items()})
    return out


NONE = {k: frozenset() for k in RT.SUITE_KINDS}
B0 = B("b0", F, 0, H3, seats=("n1",))                      # a first bundle, no `suites`
V1 = B("v1", F, 0, H3, seats=("n1",), charter=ch("c", suites=False))
V2 = nxt("v2", "v1", H3, ("h1", "h2"), version=1, seats=("n1", "n2", "n3"), charter=ch("c", suites=False))   # seats two nodes
V3 = lambda **kw: nxt("v3", "v2", H3, ("h1", "h2"), version=2, seats=("n1", "n2", "n3"), charter=ch("c", **kw))
# two tips of b0 (same holders, charters differ only in `suites`)
TIPS = lambda a, b: [B0, nxt("s1", "b0", H3, ("h1", "h2"), charter=a), nxt("s2", "b0", H3, ("h2", "h3"), charter=b)]
ACK2 = RD(anchor="b0", acks=("s1", "s2"))
JOIN_C = ch("j", sig=(D_SIG,))
JOINS = lambda a, b: TIPS(ch("c", sig=(D_SIG, D_SIG2)), ch("c", suites=False)) + [
    nxt("j1", ("s1", "s2"), H3, ("h1", "h2", "h3"), version=2, charter=a),
    nxt("j2", ("s1", "s2"), H3, ("h1", "h2", "h3"), version=2, charter=b)]
REC = lambda c: [B("b0", F, 0, H3, seats=("n1",), charter=ch("c")),
                 nxt("rc", "b0", ("h1", "h2", "h3b"), ("r:h3",), charter=c, recovers=("h3", "h3b"),
                     recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b"})]

# (name, bundles, reader, want): want is the suites in force {kind: set}
SUITES = [
    ("1 a first bundle with no `suites`: the default set", [B0], RD(anchor="b0"), DEF),
    ("2 a v2 that seats two nodes with no `suites` (the mesh today): the default set", [V1, V2],
     RD(anchor="v1", acks=("v2",)), DEF),
    ("3 a v3 over v2 that adds the member with exactly the default values: in force as stated", [V1, V2, V3()],
     RD(anchor="v1", acks=("v2", "v3")), DEF),
    ("4 a v3 that adds a suite beyond the defaults (-70101): in force once v3 is the reader's head",
     [V1, V2, V3(sig=(D_SIG, D_SIG2))], RD(anchor="v1", acks=("v2", "v3")), sets(signature={D_SIG, D_SIG2})),
    ("4b the same, the reader acknowledged only v2: v3 is counted on v2 and moves it with no acknowledgement (CC 3.2 "
     "T6, \"A later bundle moves it, and nothing else does\"), so -70101 is in force",
     [V1, V2, V3(sig=(D_SIG, D_SIG2))], RD(anchor="v1", acks=("v2",)), sets(signature={D_SIG, D_SIG2})),
    ("4c the same, v3 held and the reader with no acknowledgement at all: -70101 is in force",
     [V1, V2, V3(sig=(D_SIG, D_SIG2))], RD(anchor="v1"), sets(signature={D_SIG, D_SIG2})),
    ("5 two tips, one adds a suite: not in force until a join names both",
     TIPS(ch("c", sig=(D_SIG, D_SIG2)), ch("c", suites=False)), ACK2, DEF),
    ("5b two tips, one adds a suite, the other names the default: not in force",
     TIPS(ch("c", sig=(D_SIG, D_SIG2)), ch("c")), ACK2, DEF),
    ("5c a join of those two tips that names the added suite: in force",
     TIPS(ch("c", sig=(D_SIG, D_SIG2)), ch("c")) + [nxt("j", ("s1", "s2"), H3, ("h1", "h2", "h3"), version=2,
                                                       charter=ch("c", sig=(D_SIG, D_SIG2)))],
     RD(anchor="b0", acks=("s1", "s2", "j")), sets(signature={D_SIG, D_SIG2})),
    ("6 two tips, one retires a suite (the other names the default): out at once",
     TIPS(ch("c", kx=(KX2,)), ch("c", suites=False)), ACK2, sets(key_exchange={KX2})),
    ("6b two tips, each retires a different suite: neither is in force",
     TIPS(ch("c", kx=(KX1,)), ch("c", kx=(KX2,))), ACK2, sets(key_exchange=())),
    ("7 two tips sharing no suite of a kind: every suite of that kind is not in force",
     TIPS(ch("c", sig=(D_SIG2,)), ch("c", suites=False)), ACK2, sets(signature=())),
    ("8 a criss-cross (two joins of the same tips, one charter): the tips' reading over the joins",
     JOINS(ch("j", sig=(D_SIG,), kx=(KX2,)), ch("j", sig=(D_SIG,), kx=(KX2,))), RD(anchor="b0", acks=("j1", "j2")),
     sets(key_exchange={KX2})),
    ("9 a contested join (two joins of s1 and s2, charters differ): the suites common to the tips held before",
     JOINS(ch("j", sig=(D_SIG,), kx=(KX1,)), ch("j", sig=(D_SIG, D_SIG2))), RD(anchor="b0", acks=("j1", "j2")),
     sets(signature={D_SIG})),
    ("13 no bundle in force (genesis_bundle_not_anchored): the default set (CC 2.1, CC 2.6.1.13: \"Absent means the "
     "suites this document names\")", [B0], RD(anchor="nowhere"), DEF),
]

# refusals: (name, bundles, bundle id, want refusal or None)
RECOVERY = ("genesis_bundle_malformed", "recovery_changes_other_seat")
REFUSALS = [
    ("10 a recovery that changes `suites` (adds -70101): refused, recovery_changes_other_seat",
     REC(ch("c", sig=(D_SIG, D_SIG2))), "rc", RECOVERY),
    ("10b a recovery that leaves `suites` as it is: counted", REC(ch("c")), "rc", None),
    ("10c a recovery that drops the member: refused, recovery_changes_other_seat", REC(ch("c", suites=False)), "rc",
     RECOVERY),
    ("11 a first bundle whose `suites` empties a kind: genesis_bundle_schema",
     [B("b0", F, 0, H3, seats=("n1",), charter=ch("c", sig=()))], "b0", ("genesis_bundle_schema", None)),
    ("11b a later bundle whose `suites` empties a kind: genesis_bundle_schema",
     [B0, nxt("b1", "b0", H3, ("h1", "h2"), charter=ch("c", dg=()))], "b1", ("genesis_bundle_schema", None)),
    ("11c an empty map: genesis_bundle_schema", [B("b0", F, 0, H3, charter=dict(ch("c"), suites={}))], "b0",
     ("genesis_bundle_schema", None)),
    ("11d a member missing: genesis_bundle_schema",
     [B("b0", F, 0, H3, charter=dict(ch("c"), suites={SIG: (D_SIG,), KX: (KX1,)}))], "b0", ("genesis_bundle_schema", None)),
    ("11e another member: genesis_bundle_schema",
     [B("b0", F, 0, H3, charter=dict(ch("c"), suites={SIG: (D_SIG,), KX: (KX1,), DG: (D_DG,), "other": (1,)}))], "b0",
     ("genesis_bundle_schema", None)),
    ("11f a bundle with all three kinds non-empty: counted", [B("b0", F, 0, H3, charter=ch("c"))], "b0", None),
]

# the door: (name, kind, alg, in force, implemented, want)
OK = ("ok",)
NOT_IMPL = {SIG: frozenset({D_SIG}), KX: frozenset({KX1}), DG: frozenset()}
UNANCHORED = RT.Root([B0]).suites_in_force(RD(anchor="nowhere"))      # no bundle in force: the default set
DOORS = [
    ("12 signature: in force and implemented is ok", SIG, D_SIG, DEF, IMPL, OK),
    ("12 signature: in force, not implemented", SIG, D_SIG2, sets(signature={D_SIG, D_SIG2}), NOT_IMPL,
     ("suite_refused", SIG, "not_implemented")),
    ("12 signature: not in force, implemented (the hash-floor suite)", SIG, D_SIG2, DEF, IMPL,
     ("suite_refused", SIG, "not_in_force")),
    ("12 signature: not in force, not implemented: not_in_force wins", SIG, -1, DEF, NOT_IMPL,
     ("suite_refused", SIG, "not_in_force")),
    ("12 key_exchange: in force and implemented is ok", KX, KX1, DEF, IMPL, OK),
    ("12 key_exchange: in force, not implemented", KX, KX2, DEF, NOT_IMPL, ("suite_refused", KX, "not_implemented")),
    ("12 key_exchange: the classical v1 string, implemented: not_in_force", KX, KX_V1, DEF,
     dict(IMPL, key_exchange=IMPL[KX] | {KX_V1}), ("suite_refused", KX, "not_in_force")),
    ("12 key_exchange: not in force, not implemented: not_in_force wins", KX, "nope", DEF, NOT_IMPL,
     ("suite_refused", KX, "not_in_force")),
    ("12 digest: in force and implemented is ok", DG, D_DG, DEF, IMPL, OK),
    ("12 digest: in force, not implemented", DG, D_DG, DEF, NOT_IMPL, ("suite_refused", DG, "not_implemented")),
    ("12 digest: not in force, implemented", DG, -43, DEF, dict(IMPL, digest=frozenset({-16, -43})),
     ("suite_refused", DG, "not_in_force")),
    ("12 digest: not in force, not implemented: not_in_force wins", DG, -43, DEF, NOT_IMPL,
     ("suite_refused", DG, "not_in_force")),
    ("12 a reader with nothing in force refuses even the default digest", DG, D_DG, NONE, IMPL,
     ("suite_refused", DG, "not_in_force")),
    ("14 an unanchored reader admits a -70100 row at the door", SIG, D_SIG, UNANCHORED, IMPL, OK),
    ("14 an unanchored reader refuses a -70101 row as not_in_force", SIG, D_SIG2, UNANCHORED, IMPL,
     ("suite_refused", SIG, "not_in_force")),
]

PLANTS = ("pick_one_tip", "union", "absent_as_empty", "door_waits", "not_implemented_wins", "recovery_suites_allowed",
          "empty_kind_allowed", "unanchored_nothing")


def orders(bs, rd):
    """Every order the bundles arrive in, and (for a reader of several rows) every order of its rows."""
    for perm in itertools.permutations(bs):
        for acks in set(itertools.permutations(rd["acks"])) or {()}:
            yield list(perm), dict(rd, acks=acks, after=None)


def run():
    bad, n = [], 0
    for name, bs, rd, want in SUITES:
        for perm, r in orders(bs, rd):
            n += 1
            got = RT.Root(perm).suites_in_force(r)
            if got != want:
                bad.append("%s: order %s acks %s: %s != %s" % (name, [b["id"] for b in perm], r["acks"], got, want)); break
    for name, bs, i, want in REFUSALS:
        for perm in itertools.permutations(bs):
            n += 1
            R = RT.Root(list(perm))
            got = R.refusal(i)
            if got != want:
                bad.append("%s: order %s: %s != %s" % (name, [b["id"] for b in perm], got, want)); break
    for name, kind, alg, inf, imp, want in DOORS:
        n += 1
        got = RT.suite_door(kind, alg, inf, imp)
        if got != want: bad.append("%s: %s != %s" % (name, got, want))
    return bad, n


def _enc_set(m):
    """A kind's suites as a sorted list (COSE ids or wrap names)."""
    return sorted(m)


def _benc(b):
    """The bundle as the crate's test presents it (tests/root_suites.rs): the charter WITHOUT `suites` (the member is
    presented apart, so the recovery rule on `suites` is read on its own), and `suites` None where absent, else the
    three kinds' sets (a kind missing from the member presented empty)."""
    import check_root as CR
    c = b["charter"]
    plain = dict(b, charter={k: v for k, v in c.items() if k != "suites"} if isinstance(c, dict) else c)
    e = CR.benc(plain)
    m = RT.suites_of(c)
    e["suites"] = None if m is None else {k: _enc_set(m.get(k, ())) for k in RT.SUITE_KINDS}
    return e


def _sets(m):
    return {k: _enc_set(m[k]) for k in RT.SUITE_KINDS}


def fixture():
    """The cases for the crate (tests/root_suites.rs): the suites in force, the two refusals and the door. A case
    whose `suites` member has a member beside the three kinds is not presentable as three sets (the store refuses it)
    and is left out."""
    import check_root as CR
    cases = [{"name": name, "bundles": [_benc(b) for b in bs], "reader": CR.renc(rd), "want": _sets(want)}
             for name, bs, rd, want in SUITES]
    refusals = [{"name": name, "bundles": [_benc(b) for b in bs], "id": i, "want": list(want) if want else None}
                for name, bs, i, want in REFUSALS
                if not any(isinstance(b["charter"], dict) and isinstance(b["charter"].get("suites"), dict)
                           and set(b["charter"]["suites"]) - set(RT.SUITE_KINDS) for b in bs)]
    doors = [{"name": name, "kind": kind, "alg": alg, "in_force": _sets(inf), "implemented": _sets(imp),
              "want": list(want)} for name, kind, alg, inf, imp, want in DOORS]
    return {"about": "the suites in force (models/trust_root/check_root_suites.py, root.py): per reader, per bundle, "
                     "and the door (CC 2.6.1.13)",
            "default": _sets(DEF), "cases": cases, "refusals": refusals, "doors": doors}


def main():
    bad, n = run()
    for b in bad: print(b)
    missed = []
    for p in PLANTS:
        RT.MUT.add(p)
        try:
            hit, _ = run()
        finally:
            RT.MUT.discard(p)
        print("  plant %-24s %s" % (p, ("caught by: " + hit[0][:80]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(p)
    ok = not bad and not missed
    print("RESULT: %s: %d checks (%d suites cases, %d refusals, %d door cases) over every arrival order, %d of %d planted breaks caught" % (
        "ok" if ok else "%d problems" % (len(bad) + len(missed)), n, len(SUITES), len(REFUSALS), len(DOORS),
        len(PLANTS) - len(missed), len(PLANTS)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
