#!/usr/bin/env python3
"""
check_consent_state.py: a party's stance toward a target, the per-party boundary fold (consent_state.py; rust
`consent_state::stance_fold`, `stance_fold_with_basis`; CC 3.3.1, as the Constitution corrected it on 2026-12-01).

The cases: a grant; a revocation after it; a grant after a revocation that names it, and one that does not; revoking the
newest grant never resurrecting an older one; a grant at the boundary; concurrent grants (scopes unite) and a later grant
replacing an earlier by causal past; another party's grant not restoring, and another party's revocation not ending, a
party's consent; the latest of two revocations being the one a regrant names; a revocation stating no instant; the
target's own end; a stance word not read; and the basis of each (BASIS: the frontier grants with their own scopes, the frontier revocations, the end rows). The joint reading (JOINT, C1 (a) to (i) and more) and the scope rule (SCOPES). And the planted breaks of consent_state.py.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes tests/fixtures/consent_state.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import consent_state as CS  # noqa: E402

R = CS.row
G1 = R("g1", "A", "granted", 1, (), ("a",))
RV = R("rv", "A", "revoked", 3, ("g1",))
CASES = [
    # (name, rows, whose, target_end (ids of the target's end rows), want)
    ("no row: no consent", [], "A", (), "none"),
    ("a grant", [G1], "A", (), "granted a"),
    ("a revocation after the grant revokes", [G1, RV], "A", (), "revoked"),
    ("a grant after the revocation, naming it, grants again",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",))], "A", (), "granted b"),
    ("a grant after the revocation that names nothing does not undo it",
     [G1, RV, R("g2", "A", "granted", 5, (), ("b",))], "A", (), "revoked"),
    ("a grant naming a grant, not the revocation, does not undo it",
     [G1, RV, R("g2", "A", "granted", 5, ("g1",), ("b",))], "A", (), "revoked"),
    ("revoking the newest grant never resurrects an older one",
     [G1, R("g2", "A", "granted", 2, (), ("b",)), R("rv", "A", "revoked", 3, ("g2",))], "A", (), "revoked"),
    ("a grant at the boundary is out, though it names the revocation",
     [G1, RV, R("g2", "A", "granted", 3, ("rv",), ("b",))], "A", (), "revoked"),
    ("a grant stating no instant after a revocation is out",
     [G1, RV, R("g2", "A", "granted", None, ("rv",), ("b",))], "A", (), "revoked"),
    ("a grant stating no instant with no revocation counts", [R("g0", "A", "granted", None, (), ("a",))], "A", (), "granted a"),
    ("a grant concurrent with a revocation that does not name it is out",
     [G1, R("rv", "A", "revoked", 3), R("g2", "A", "granted", 2, (), ("b",))], "A", (), "revoked"),
    ("two grants concurrent: both count, scopes unite", [G1, R("g2", "A", "granted", 2, (), ("b",))], "A", (), "granted a,b"),
    ("a later grant that has the earlier in its past replaces it",
     [G1, R("g2", "A", "granted", 2, ("g1",), ("b",))], "A", (), "granted b"),
    ("a grant naming a revocation and an older grant: the replacement stands",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("g3", "A", "granted", 6, ("g2",), ("c",))], "A", (), "granted c"),
    ("two revocations: the latest is the one a regrant names",
     [G1, RV, R("rv2", "A", "revoked", 6, ("rv",)), R("g2", "A", "granted", 7, ("rv2",), ("b",))], "A", (), "granted b"),
    ("a regrant naming only the earlier of two revocations does not undo",
     [G1, RV, R("rv2", "A", "revoked", 6, ("rv",)), R("g2", "A", "granted", 7, ("rv",), ("b",))], "A", (), "revoked"),
    ("a regrant with the older revocation in its past, concurrent with a newer one, is out",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("rv2", "A", "revoked", 4, ("g1",))], "A", (), "revoked"),
    ("a regrant with the latest revocation in its past, concurrent with an earlier one, is out too",
     [G1, RV, R("rv0", "A", "revoked", 2, ("g1",)), R("g2", "A", "granted", 5, ("rv",), ("b",))], "A", (), "revoked"),
    ("a regrant extending the regrant that named the revocation still counts",
     [G1, RV, R("g2", "A", "granted", 5, ("rv",), ("b",)), R("g3", "A", "granted", 6, ("g2",), ("c",))], "A", (), "granted c"),
    ("a revocation stating no instant: a grant naming it counts",
     [G1, R("rv", "A", "revoked", None, ("g1",)), R("g2", "A", "granted", 4, ("rv",), ("b",))], "A", (), "granted b"),
    ("a revocation stating no instant: a grant not naming it does not",
     [G1, R("rv", "A", "revoked", None, ("g1",)), R("g2", "A", "granted", 4, (), ("b",))], "A", (), "revoked"),
    ("another party's grant after the revocation does not restore it",
     [G1, RV, R("g9", "B", "granted", 5, ("rv",), ("z",))], "A", (), "revoked"),
    ("and is that party's own consent", [G1, RV, R("g9", "B", "granted", 5, ("rv",), ("z",))], "B", (), "granted z"),
    ("another party's revocation does not end this party's consent",
     [G1, R("rv9", "B", "revoked", 3, ("g1",))], "A", (), "granted a"),
    ("a party with no row", [G1], "B", (), "none"),
    ("the target ended: ended, whatever the stances", [G1], "A", ("e1",), "ended"),
    ("the target ended over a revocation: ended", [G1, RV], "A", ("e1",), "ended"),
    ("a stance word not read is no consent", [R("x", "A", "pending", 1)], "A", (), "none"),
    ("two concurrent grants with overlapping scopes: each keeps its own",
     [R("g1", "A", "granted", 1, (), ("a", "b")), R("g2", "A", "granted", 2, (), ("b", "c"))], "A", (), "granted a,b,c"),
    ("the target ended with two end rows: both are the basis", [G1], "A", ("e1", "e2"), "ended"),
    ("another party's later revocation is not this party's basis",
     [G1, RV, R("rv9", "B", "revoked", 4, ("rv",))], "A", (), "revoked"),
]
# the basis of every case: [(row id, scope)], sorted by id (the rows the stance rests on)
BASIS = {
    "no row: no consent": [],
    "a grant": [("g1", ("a",))],
    "a revocation after the grant revokes": [("rv", ())],
    "a grant after the revocation, naming it, grants again": [("g2", ("b",))],
    "a grant after the revocation that names nothing does not undo it": [("rv", ())],
    "a grant naming a grant, not the revocation, does not undo it": [("rv", ())],
    "revoking the newest grant never resurrects an older one": [("rv", ())],
    "a grant at the boundary is out, though it names the revocation": [("rv", ())],
    "a grant stating no instant after a revocation is out": [("rv", ())],
    "a grant stating no instant with no revocation counts": [("g0", ("a",))],
    "a grant concurrent with a revocation that does not name it is out": [("rv", ())],
    "two grants concurrent: both count, scopes unite": [("g1", ("a",)), ("g2", ("b",))],
    "a later grant that has the earlier in its past replaces it": [("g2", ("b",))],
    "a grant naming a revocation and an older grant: the replacement stands": [("g3", ("c",))],
    "two revocations: the latest is the one a regrant names": [("g2", ("b",))],
    "a regrant naming only the earlier of two revocations does not undo": [("rv2", ())],
    "a regrant with the older revocation in its past, concurrent with a newer one, is out": [("rv", ()), ("rv2", ())],
    "a regrant with the latest revocation in its past, concurrent with an earlier one, is out too":
        [("rv", ()), ("rv0", ())],
    "a regrant extending the regrant that named the revocation still counts": [("g3", ("c",))],
    "a revocation stating no instant: a grant naming it counts": [("g2", ("b",))],
    "a revocation stating no instant: a grant not naming it does not": [("rv", ())],
    "another party's grant after the revocation does not restore it": [("rv", ())],
    "and is that party's own consent": [("g9", ("z",))],
    "another party's revocation does not end this party's consent": [("g1", ("a",))],
    "a party with no row": [],
    "the target ended: ended, whatever the stances": [("e1", ())],
    "the target ended over a revocation: ended": [("e1", ())],
    "a stance word not read is no consent": [],
    "two concurrent grants with overlapping scopes: each keeps its own": [("g1", ("a", "b")), ("g2", ("b", "c"))],
    "the target ended with two end rows: both are the basis": [("e1", ()), ("e2", ())],
    "another party's later revocation is not this party's basis": [("rv", ())],
}
# The joint reading (C1.1, C1.3): (name, rows, want scope, expected evidence row ids or None). A row also carries
# `for_key_id` (an owner's row counts toward K only with for_key_id == K: the caller's selection, done by the harness) and
# `expired` (the harness drops its basis row before `joint`). Party K is the agent, party O its owner.
def jr(id, party, stance, at, names=(), scope=(), for_key=None, expired=False):
    return dict(R(id, party, stance, at, names, scope), for_key_id=for_key, expired=expired)


JOINT = [
    ("C1 (a) the owner revokes at t1, K grants at t2 after: not granted (any party's standing revoke wins)",
     [jr("o1", "O", "revoked", 1, (), (), "K"), jr("k1", "K", "granted", 2, (), ("analyze",))], "analyze:capacity", None),
    ("C1 (b) K revokes, the owner grants later: not granted",
     [jr("k1", "K", "revoked", 1), jr("o1", "O", "granted", 2, (), ("analyze",), "K")], "analyze:capacity", None),
    ("C1 (c) K has no rows, the owner granted with for_key_id K: granted, the owner's grant is the evidence",
     [jr("o1", "O", "granted", 1, (), ("analyze",), "K")], "analyze:capacity", ["o1"]),
    ("C1 (d) the owner's grant has another for_key_id, K has no rows: not granted (that row is not counted)",
     [jr("o1", "O", "granted", 1, (), ("analyze",), "J")], "analyze:capacity", None),
    ("C1 (e) K granted, the owner's grant expired: granted, on K's grant alone",
     [jr("k1", "K", "granted", 1, (), ("analyze",)), jr("o1", "O", "granted", 1, (), ("analyze",), "K", True)],
     "analyze:capacity", ["k1"]),
    ("C1 (f) a grant of analyze covers a want of analyze:capacity",
     [jr("k1", "K", "granted", 1, (), ("analyze",))], "analyze:capacity", ["k1"]),
    ("C1 (g) a grant of analyze:capacity covers a want of analyze:capacity",
     [jr("k1", "K", "granted", 1, (), ("analyze:capacity",))], "analyze:capacity", ["k1"]),
    ("C1 (h) a grant of analyze:train does not cover a want of analyze:capacity",
     [jr("k1", "K", "granted", 1, (), ("analyze:train",))], "analyze:capacity", None),
    ("C1 (i) a grant of analyze:capacity does not cover a bare want of analyze",
     [jr("k1", "K", "granted", 1, (), ("analyze:capacity",))], "analyze", None),
    ("C1 both parties granted: the evidence is both rows, sorted",
     [jr("o1", "O", "granted", 1, (), ("analyze",), "K"), jr("k1", "K", "granted", 1, (), ("analyze:capacity",))],
     "analyze:capacity", ["k1", "o1"]),
    ("C1 a party granted a scope that does not cover is no evidence, the other party's covering row is",
     [jr("o1", "O", "granted", 1, (), ("analyze:train",), "K"), jr("k1", "K", "granted", 1, (), ("analyze",))],
     "analyze:capacity", ["k1"]),
    ("C1 the owner's only grant expired and K has no rows: not granted",
     [jr("o1", "O", "granted", 1, (), ("analyze",), "K", True)], "analyze:capacity", None),
    ("C1 the owner's revoke for another key does not block K's grant",
     [jr("o1", "O", "revoked", 1, (), (), "J"), jr("k1", "K", "granted", 2, (), ("analyze",))], "analyze:capacity", ["k1"]),
]
SCOPES = [  # (have, want, covers)
    ("analyze", "analyze:capacity", True), ("analyze:capacity", "analyze:capacity", True),
    ("analyze:capacity", "analyze", False), ("analyze:train", "analyze:capacity", False),
    ("analyze", "analyzer", False), ("analyze", "analyze", True), ("analyze:", "analyze:capacity", False),
    ("a", "a:b:c", True), ("a:b", "a:b:c", True), ("a:b:c", "a:b", False),
]


def rr(id, signer, person, stance, at, names=(), scope=(), head="same", expired=False):
    """A READ row: the signer key, the person it speaks for AT that row (None: none), and at the head (planted only)."""
    return dict(R(id, None, stance, at, names, scope), signer=signer, person=person,
                person_at_head=person if head == "same" else head, expired=expired)


A_REV = rr("r1", "A", "P", "revoked", 1, (), (), None)      # A revokes for P; A is evicted later (no person at the head)
B_GR = rr("g1", "B", "P", "granted", 3, ("r1",), ("analyze",))
K_GR = rr("k1", "K", "K", "granted", 1, (), ("analyze",))
P_GR = rr("p1", "A", "P", "granted", 1, (), ("analyze",))
X_REV = rr("x1", "X", None, "revoked", 2)
# the consent read (C1.8): (name, rows, principals, want scope, expected evidence ids or None)
C19_R1 = rr("r1", "A", "P", "revoked", 1)
C19_W1 = rr("w1", "A", "P", "revoked", 2, ("r1",))         # the withdrawal of r1, presented as a revoked word naming it
OK, NONE = ("ok", None), ("none", None)
# the consent read (C1.8): (name, rows, principals, want scope, expected evidence ids or None, expected why (reason, ids or
# None), target_end ids)
READ = [
    ("C1.8 (j) A revokes, A is evicted later; B of the same self grants naming it: granted, B's grant is the evidence",
     [A_REV, B_GR], ["P", "K"], "analyze:capacity", ["g1"], OK, ()),
    ("C1.8 (k) A revokes, A is evicted later, no grant by B: not granted though K granted (the party is read at the row)",
     [rr("r1", "A", "P", "revoked", 2, (), (), "Q"), K_GR], ["P", "K"], "analyze:capacity", None, ("revoked", ["r1"]), ()),
    ("C1.8 (l) A revokes, B of the same self grants after, naming it: granted",
     [rr("r1", "A", "P", "revoked", 1), rr("g1", "B", "P", "granted", 2, ("r1",), ("analyze",))],
     ["P", "K"], "analyze:capacity", ["g1"], OK, ()),
    ("C1.8 (m) a grant by a key whose person at the row is none counts for no one",
     [rr("x1", "X", None, "granted", 1, (), ("analyze",))], ["P", "K"], "analyze:capacity", None, NONE, ()),
    ("C1.8 (n) a revoke by a key with no person blocks, beside a good grant by the owner",
     [P_GR, X_REV], ["P", "K"], "analyze:capacity", None, ("revoked", ["x1"]), ()),
    ("C1.8 (n2) X revokes (no person), X grants later naming it: the block is lifted, X's grant is no evidence",
     [P_GR, X_REV, rr("x2", "X", None, "granted", 3, ("x1",), ("analyze",))], ["P", "K"], "analyze:capacity", ["p1"], OK, ()),
    ("C1.8 (o) a key whose person is itself, in no roster, granting alone: not a party, not granted",
     [rr("z1", "Z", "Z", "granted", 1, (), ("analyze",))], ["P", "K"], "analyze:capacity", None, NONE, ()),
    ("C1.8 (o2) the same key revoking beside the owner's grant: not a party, still granted",
     [P_GR, rr("z1", "Z", "Z", "revoked", 2)], ["P", "K"], "analyze:capacity", ["p1"], OK, ()),
    ("C1.8 an expired grant is dropped from the evidence",
     [P_GR, rr("k1", "K", "K", "granted", 1, (), ("analyze",), expired=True)], ["P", "K"], "analyze:capacity", ["p1"], OK, ()),
    ("why Expired: a Granted owner whose only covering grant is expired",
     [rr("p1", "A", "P", "granted", 1, (), ("analyze",), expired=True)], ["P", "K"], "analyze:capacity", None,
     ("expired", ["p1"]), ()),
    ("why NotCovered: a Granted owner with scope analyze:train, want analyze:capacity",
     [rr("p1", "A", "P", "granted", 1, (), ("analyze:train",))], ["P", "K"], "analyze:capacity", None,
     ("not_covered", None), ()),
    ("why None: no rows", [], ["P", "K"], "analyze:capacity", None, NONE, ()),
    ("why Ended: the target ended, whatever the grants say",
     [P_GR, rr("e1", "P", "P", "ended", 2)], ["P", "K"], "analyze:capacity", None, ("ended", None), ("e1",)),
    ("why Revoked: the rows equal the blocking revocation",
     [P_GR, rr("r1", "A", "P", "revoked", 2)], ["P", "K"], "analyze:capacity", None, ("revoked", ["r1"]), ()),
    ("C1.9 (p) a party revokes at t1 and withdraws the revoke at t2 (a revoked-word row naming it); no later grant: revoked",
     [C19_R1, C19_W1], ["P", "K"], "analyze:capacity", None, ("revoked", ["w1"]), ()),
    ("C1.9 (q) the same, then the party grants at t3 naming the withdrawal: granted",
     [C19_R1, C19_W1, rr("g3", "A", "P", "granted", 3, ("w1",), ("analyze",))], ["P", "K"], "analyze:capacity",
     ["g3"], OK, ()),
    ("C1.9 (q-) the same, but the grant at t3 names only the revocation: the withdrawal is not in its past, revoked",
     [C19_R1, C19_W1, rr("g3", "A", "P", "granted", 3, ("r1",), ("analyze",))], ["P", "K"], "analyze:capacity",
     None, ("revoked", ["w1"]), ()),
    ("C1.9 (r) an unresolved key X revokes and withdraws its revoke (both unresolved); P has a standing grant: still blocks",
     [P_GR, rr("x1", "X", None, "revoked", 2), rr("x2", "X", None, "revoked", 3, ("x1",))], ["P", "K"],
     "analyze:capacity", None, ("revoked", ["x2"]), ()),
    ("C1.9 (s) the withdrawal states an earlier instant than the revoke (t3 < t5): R is the later, t5; a grant at t4 naming "
     "the withdrawal is out",
     [rr("r1", "A", "P", "revoked", 5), rr("w1", "A", "P", "revoked", 3, ("r1",)),
      rr("g4", "A", "P", "granted", 4, ("w1",), ("analyze",))], ["P", "K"], "analyze:capacity", None,
     ("revoked", ["w1"]), ()),
]


# M10.5 / M10.6 (Constitution session, 2026-12-04): the party of a row the key AUTHORED is read by seat.author_person_at: an
# end of the key's voice the reader holds (a landed eviction from the self roster, a revocation) that does not reach the row
# (the row is neither among its ancestors nor named in its `trusted_through`) leaves the row no party. The persons below are
# computed over the seat rows, never stated.
def _authored(world, consent):
    """The READ rows of `consent` ((id, signer, stance, at, names, scope)), each with the person author_person_at reads."""
    import causal_kernel as CK
    import seat as ST
    import check_key_person as KP
    state = CK.concluded(CK.kept(list(KP.ELW.opened(list(world) + [KP.authored(i, sg, nm) for i, sg, st, at, nm, sc in consent]))),
                         KP.RULE)
    # a REVOCATION is read by author_revoker_at (M10.6'), every other row by author_person_at
    return [rr(i, sg, (ST.author_revoker_at if st == "revoked" else ST.author_person_at)(state, i, sg), st, at, nm, sc)
            for i, sg, st, at, nm, sc in consent]


def _m10():
    import check_key_person as KP
    base = [KP.S, KP.A2, KP.A3]
    ra = ("ra", "k2", "revoked", 1, ("a2",), ())
    gb = ("gb", "k3", "granted", 3, ("a3", "ra"), ("analyze",))
    g0 = ("g0", "k1", "granted", 0, ("a3",), ("analyze",))
    ga = ("ga", "k2", "granted", 2, ("a3",), ("analyze",))
    want = "analyze:capacity"
    return [
        ("M10.5 A revokes consent; the eviction names that revocation in trusted_through; B (same person) grants naming it: granted",
         _authored(base + [KP.E2NAMED], [g0, ra, gb]), ["k1"], want, ["gb"], OK, ()),
        ("M10.6' the eviction omits A's revocation: it blocks, and B's grant naming it lifts it",
         _authored(base + [KP.E2], [g0, ra, gb]), ["k1"], want, ["gb"], OK, ()),
        ("M10.6' the revocation alone blocks: it never grants and nobody else lifts it",
         _authored(base + [KP.E2], [g0, ra]), ["k1"], want, None, ("revoked", ["ra"]), ()),
        ("M10.6'c a revocation signed through A after A's eviction (a thief's) blocks, and the person's grant from B lifts it",
         _authored(base + [KP.E2], [g0, ("rt", "k2", "revoked", 1, ("a2",), ()), ("gt", "k3", "granted", 3, ("a3", "rt"), ("analyze",))]),
         ["k1"], want, ["gt"], OK, ()),
        ("M10.7 A's grant after its eviction, not reached: it grants nothing",
         _authored(base + [KP.E2], [ga]), ["k1"], want, None, NONE, ()),
        ("M10.8 a revocation by A evicted LATER (the eviction has it among its ancestors): still A's person, it blocks",
         _authored(base + [KP.E2LATER], [g0, ra]), ["k1"], want, None, ("revoked", ["ra"]), ()),
        ("M10.8 and B's grant naming it lifts it",
         _authored(base + [KP.E2LATER], [g0, ra, gb]), ["k1"], want, ["gb"], OK, ()),
        ("M10.5 with no eviction held, B's grant lifts A's revocation as before",
         _authored(base, [g0, ra, gb]), ["k1"], want, ["gb"], OK, ()),
    ]


READ += _m10()


def read_run(rows, principals, want, te=()):
    return CS.consent_read(rows, principals, want, te, {r["id"] for r in rows if r["expired"]})


def why_run(rows, principals, want, te=()):
    why, ids = CS.consent_read_why(rows, principals, want, te, {r["id"] for r in rows if r["expired"]})
    return why, ids


def joint_run(rows, want):
    """The caller's work: select rows per party, fold each apart, drop expired basis rows, combine."""
    owner = [r for r in rows if r["party"] == "O" and r["for_key_id"] == "K"]
    mine = [r for r in rows if r["party"] == "K"]
    dead = {r["id"] for r in rows if r["expired"]}
    folds = []
    for who in ("K", "O"):
        st, basis = CS.stance_fold_with_basis(mine + owner, who)
        folds.append((st, [b for b in basis if b[0] not in dead]))
    return CS.joint(folds, want)


PLANTS = ("party_head_read", "party_signer_key", "unresolved_grant_counts", "unresolved_revoke_ignored",
          "outsider_party", "why_expired_as_none", "why_revoked_rows_wrong", "withdrawn_revoke_dropped", "joint_revoke_ignored", "joint_any_scope", "scope_prefix_bare", "scope_colon_rule", "boundary_unread", "boundary_open", "unnamed_regrant_counts", "latest_revocation_only", "other_party_restores",
          "other_party_revokes", "target_withdraw_unread", "basis_all_grants", "basis_union_scope",
          "basis_all_revocations")


def check(plant=None):
    CS.MUT.clear()
    if plant:
        CS.MUT.add(plant)
    try:
        out = []
        for n, rows, who, te, want in CASES:
            got = CS.stance_fold(rows, who, bool(te))
            if got != want:
                out.append("%s: got %s, want %s" % (n, got, want))
            got, basis = CS.stance_fold_with_basis(rows, who, te)
            if (got, basis) != (want, BASIS[n]):
                out.append("%s: basis got %s %s, want %s %s" % (n, got, basis, want, BASIS[n]))
        for n, rows, want, exp in JOINT:
            got = joint_run(rows, want)
            if got != exp:
                out.append("%s: got %s, want %s" % (n, got, exp))
        for n, rows, pr, want, exp, why, te in READ:
            got = read_run(rows, pr, want, te)
            if got != exp:
                out.append("%s: got %s, want %s" % (n, got, exp))
            got = why_run(rows, pr, want, te)
            why = ("ok", exp) if why == OK else why        # OK: the reason ok, with the evidence rows
            if got != why:
                out.append("%s: why got %s, want %s" % (n, got, why))
        for have, want, exp in SCOPES:
            if CS.scope_covers(have, want) != exp:
                out.append("scope_covers(%r, %r): got %s, want %s" % (have, want, not exp, exp))
        return out
    finally:
        CS.MUT.clear()


def fixture():
    def enc(r):
        return dict(r, names=list(r["names"]), scope=list(r["scope"]))
    return {"source": "models/causal_kernel/check_consent_state.py",
            "cases": [{"name": n, "rows": [enc(r) for r in rows], "whose": who, "target_ended": bool(te),
                       "target_end": list(te), "want": CS.stance_fold(rows, who, bool(te)),
                       "basis": [[i, list(sc)] for i, sc in CS.stance_fold_with_basis(rows, who, te)[1]]} for n, rows, who, te, want in CASES],
            "joint": [{"name": n, "rows": [enc(r) for r in rows], "want_scope": want, "want": joint_run(rows, want)}
                      for n, rows, want, exp in JOINT],
            "read": [{"name": n, "rows": [enc(r) for r in rows], "principals": list(pr), "want_scope": want,
                      "target_end": list(te), "want": read_run(rows, pr, want, te),
                      "why": {"reason": why_run(rows, pr, want, te)[0], "rows": why_run(rows, pr, want, te)[1]}}
                     for n, rows, pr, want, exp, why, te in READ],
            "scopes": [{"have": h, "want": w, "covers": c} for h, w, c in SCOPES]}


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-24s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases (+%d joint, %d read, %d scope), %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), len(JOINT), len(READ), len(SCOPES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
