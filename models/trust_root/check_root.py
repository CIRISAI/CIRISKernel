#!/usr/bin/env python3
"""The trust root's fork fold (root.py): cases by rule, and a planted break for each rule.

Each case is (rule, name, bundles, revokes, grants, reader, want), want a dict over:
    concluded   {bundle: True|False}, the bundle's own count (its predecessors concluded)
    void        the set of bundles void by S'' and T
    heads       the reader's bundles in force (None: genesis_bundle_not_anchored)
    holders     the reader's in-force holders; seats likewise
    grant       {grant: (bool, reason)} read against the reader
    row         {grant: bool}, the grant as a row
Run: python3 -I models/trust_root/check_root.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import root as RT  # noqa: E402

B, RV, GR, RD, AK, CS = RT.bundle, RT.revoke, RT.grant, RT.reader, RT.ack, RT.cosign
HALT = RT.halt
F = "fam"
H3 = ("h1", "h2", "h3")
H5 = ("h1", "h2", "h3", "h4", "h5")
B0 = B("b0", F, 0, H3, seats=("n1",))
B0_5 = B("b0", F, 0, H5, seats=("n1",))
ANC = RD(anchor="b0")
C1 = {"name": "c1", "duties": ("infra",)}           # another charter carrying the same duty
C2 = {"name": "c2", "duties": ()}                   # a charter that drops the duty
BM = "infra:attest:provenance:build_manifest"       # a pipeline's sub-scope (CC 3.1.2.1)
CATT = {"name": "catt", "duties": ("infra:attest",)}
CBM = {"name": "cbm", "duties": (BM,)}
CTREE = {"name": "ctree", "duties": ("infra:attest:provenance:file_tree",)}


def bare(b):
    """A bundle left as its signers are written: resign() adds no statement to it (a case of a holder that does not
    sign). The bare bundles: the joins without the recovered holder's voice and without h6's; the join where the
    retired h3 signs with h4 alone; SJ (RS2, RS3: h1 and h2 alone); the single-predecessor cases of an added or
    re-committed holder not signing; the sibling of (2'') signed as written; and r116's K1, its junk rotation and junk
    recovery, and the rotated holder's own re-commitment."""
    return dict(b, bare=True)


def resign(bs):
    """The bundles with each holder a later bundle adds, and each holder whose recovery commitment it changes, signing
    it (CC 2.6.1.11, "How a bundle is counted"), under the least key the rule allows it: the cases were written before
    the rule read every later bundle, and are re-signed here mechanically. A recovery, a first bundle, a bundle whose
    predecessors are not all among `bs`, a bounded settler (it adds nobody: the Constitution's ruling), and a `bare`
    one are left as written."""
    if bs is None: return None
    R = RT.Root(bs)
    out = []
    for b in bs:
        if b.get("bare") or not b["prev"] or b.get("recovers") is not None or any(p not in R.by for p in b["prev"]) \
                or R.bounded_settler(b):
            out.append(b); continue
        have = {k for k, _ in b["stmts"]}
        add = [min(ks) for _, ks in R.join_signers(b) if ks and not (ks & have)]
        out.append(dict(b, stmts=tuple(b["stmts"]) + tuple((k, b["iat"]) for k in add)) if add else b)
    return out


def nxt(i, prev, holders, signers, version=None, charter=RT.C0, seats=("n1",), iat=0, family=F, recovers=None, **kw):
    """A later bundle on `prev` (one id, or a tuple for a join), signed by `signers`."""
    prev = (prev,) if isinstance(prev, str) else tuple(prev)
    return B(i, family, version if version is not None else 1, holders, prev=prev, charter=charter, seats=seats,
             stmts=[(k, iat) for k in signers], iat=iat, recovers=recovers, **kw)


# a linear lineage: b0 (h1 h2 h3) -> b1 (adds h4, by h1 h2) -> b2 (removes h3, by h1 h2 h4 of four)
LIN = [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2")),
       nxt("b2", "b1", ("h1", "h2", "h4"), ("h1", "h2", "h4"), version=2)]
# two successors of b0 with the same charter: s1 adds h4 (h1 h2), s2 adds h5 (h2 h3)
FORK = [B0, nxt("s1", "b0", H3 + ("h4",), ("h1", "h2")), nxt("s2", "b0", H3 + ("h5",), ("h2", "h3"))]
# the same, s2 under another charter
FORKC = [B0, nxt("s1", "b0", H3 + ("h4",), ("h1", "h2")), nxt("s2", "b0", H3 + ("h5",), ("h2", "h3"), charter=C1)]
# a removal on one tip and an addition on the other: s1 removes h3 (h1 h2), s2 adds h5 (h2 h3)
FORKR = [B0, nxt("s1", "b0", ("h1", "h2"), ("h1", "h2")), nxt("s2", "b0", H3 + ("h5",), ("h2", "h3"))]
# a join of FORK's tips, counted over the holders common to them (h1 h2 h3)
# a join of FORK's tips, counted by a strict majority of EACH predecessor's live holders: h1 h2 h3 are three of
# s1's four (h1..h4) and three of s2's four (h1 h2 h3 h5)
JOIN = FORK + [nxt("j", ("s1", "s2"), H3 + ("h4", "h5"), ("h1", "h2", "h3"), version=2)]
JOINC = FORKC + [nxt("j", ("s1", "s2"), H3 + ("h4", "h5"), ("h1", "h2", "h3"), version=2, charter=C1)]
# a forked join: two joins of FORK's tips, both by h1 and h2 (a strict majority of the common h1 h2 h3), under
# different charters: two tips whose regime differs, so the holders are again those common to them
C3 = {"name": "c3", "duties": ("infra",)}
FJ = lambda h1s, h2s: FORK + [nxt("j1", ("s1", "s2"), h1s, ("h1", "h2", "h3"), version=2),
                              nxt("j2", ("s1", "s2"), h2s, ("h1", "h2", "h3"), version=2, charter=C1)]
# a holder's recovery: h3's recovery key r:h3 replaces h3 by h3b
REC = nxt("rc", "b0", ("h1", "h2", "h3b"), ("r:h3",), recovers=("h3", "h3b"),
          recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b"})
# an amend concurrent with it: h1 h2 add h4 (same charter), or change the charter
AMD = nxt("am", "b0", H3 + ("h4",), ("h1", "h2"))
AMDC = nxt("am", "b0", H3 + ("h4",), ("h1", "h2"), charter=C1)
# S'' on a forked bundle: h1 and h2 sign s1 at b0, then sign b1 (adds h4) at b0 and b2 on b1, without s1
SFW = [B0, nxt("s1", "b0", H3 + ("h9",), ("h1", "h2")), nxt("b1", "b0", H3 + ("h4",), ("h1", "h2", "h3")),
       nxt("b2", "b1", H3 + ("h4", "h5"), ("h1", "h2", "h4"), version=2)]
# the same where h3 did not sign b1 (b1 by h1 h2 alone): the same voices on both sides, a tie
SFT = [B0, nxt("s1", "b0", H3 + ("h9",), ("h1", "h2")), nxt("b1", "b0", H3 + ("h4",), ("h1", "h2")),
       nxt("b2", "b1", H3 + ("h4", "h5"), ("h1", "h2", "h4"), version=2)]

T, Fa = True, False
CASES = [
    # ---- the count ------------------------------------------------------------------------------------------------
    ("count", "a linear lineage: each bundle counted over its predecessor's holders; the reader that acknowledged b2 "
              "holds b2's holders", LIN, (), (), RD(anchor="b0", acks=("b2",)),
     {"concluded": {"b0": T, "b1": T, "b2": T}, "heads": ("b2",), "holders": {"h1", "h2", "h4"}}),
    ("count", "the first bundle is counted over every holder it lists: two of three do not make it",
     [B("b0", F, 0, H3, stmts=[("h1", 0), ("h2", 0)])], (), (), ANC, {"concluded": {"b0": Fa}, "heads": None}),
    ("count", "a later bundle over a strict majority of its predecessor's holders: one of three is short",
     [B0, nxt("b1", "b0", H3 + ("h4",), ("h1",))], (), (), RD(anchor="b0", acks=("b1",)), {"concluded": {"b1": Fa}}),
    ("count", "counted over the predecessor's holders, not its own: h1 and h4 of b1's four are no count over b0's "
              "three (one of three)", [B0, nxt("b1", "b0", H3 + ("h4", "h5"), ("h1", "h4", "h5"))], (), (), ANC,
     {"concluded": {"b1": Fa}}),
    ("count", "an iat mismatch is Invalid on its own, and the bundle is counted on the rest: h2's statement names "
              "another iat, so h1 alone is one of three", [B0, B("b1", F, 1, H3 + ("h4",), prev=("b0",), seats=("n1",),
                                                               stmts=[("h1", 7), ("h2", 8)], iat=7)], (), (), ANC,
     {"concluded": {"b1": Fa}}),
    ("count", "the same with h3 signing at the payload's iat: two of three", [B0, B("b1", F, 1, H3 + ("h4",), prev=("b0",),
                                                                                  seats=("n1",), stmts=[("h1", 7), ("h2", 8), ("h3", 7)], iat=7)], (), (), ANC,
     {"concluded": {"b1": T}}),
    ("count", "a holder revoked with no bound leaves the live holders: h3 revoked, b1 by h1 and h2 is two of two", [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2"))], (RV("h3"),), (),
     RD(anchor="b0", acks=("b1",)), {"concluded": {"b1": T}, "holders": {"h1", "h2", "h3", "h4"}}),
    ("count", "a revoked holder's statement does not count: h3 revoked, b1 by h1 and h3 is one of two (not more than half)",
     [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h3"))], (RV("h3"),), (), ANC, {"concluded": {"b1": Fa}}),
    ("count", "a statement a holder's bound voids does not count: h2 bound at b0, so its statement on b1 is void: h1 "
              "alone is one of three", [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2"))], (RV("h2", bound="b0"),), (),
     ANC, {"concluded": {"b1": Fa}}),
    ("count", "a statement at the bound still counts: h2 bound at b1, b1 by h1 and h2", [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2"))],
     (RV("h2", bound="b1"),), (), ANC, {"concluded": {"b1": T}}),
    ("count", "the first bundle's count stands against a bound (CC 2.6.1.11, 'the first bundle's count stands'): h1's "
              "bound names a bundle not held, b0 still concludes", [B0], (RV("h1", bound="zz"),), (), ANC,
     {"concluded": {"b0": T}}),
    ("count", "a key revoked with no bound unmakes no first bundle (CC 2.6.1.11)", [B0], (RV("h1"),), (), ANC,
     {"concluded": {"b0": T}}),
    ("count", "the effective bound is the minimum across a key's revocations (CC 2.4.1.1 revoked_after): h4 bound at "
              "b2 and at b1, so its statement on b2 is void: h1 and h2 are two of four",
     LIN, (RV("h4", bound="b2"), RV("h4", bound="b1")), (), ANC, {"concluded": {"b2": Fa}}),
    ("count", "the later bound alone leaves the statement standing: h4 bound at b2, b2 by h1 h2 h4 is three of four",
     LIN, (RV("h4", bound="b2"),), (), ANC, {"concluded": {"b2": T}}),
    ("count", "R2 a foreign revocation takes nobody out of the base: h1 revokes h2 and h3 (by h1), so b1 by h1 alone is "
              "one of three, not one of one (CC 2.6.1.11: a key counts as revoked only through its own row)",
     [B0, nxt("b1", "b0", H3 + ("h4",), ("h1",))], (RV("h2", by="h1"), RV("h3", by="h1")), (), ANC,
     {"concluded": {"b1": Fa}}),
    ("count", "R2 a foreign revocation leaves the base whole: h3 revoked by h1, b1 by h1 and h2 is two of three",
     [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2"))], (RV("h3", by="h1"),), (), ANC, {"concluded": {"b1": T}}),
    ("count", "R2 a foreign bound voids nothing: h2's statement on b1 counts despite a revocation of h2 with bound b0 "
              "signed by h1 (h1 and h2 are two of three)",
     [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2"))], (RV("h2", bound="b0", by="h1"),), (), ANC,
     {"concluded": {"b1": T}}),
    ("count", "R3 the floor: three seats, h2 and h3 self-revoked with no bound, b1 by h1 alone is one voice of a base of "
              "one, and concludes nothing (min(2, seats) = 2)",
     [B0, nxt("b1", "b0", H3 + ("h4",), ("h1",))], (RV("h2"), RV("h3")), (), ANC, {"concluded": {"b1": Fa}}),
    ("count", "R3 the Constitution's named case: genesis of two seats (h1, h2), h2 self-revokes with no bound, b1 by h1 "
              "alone concludes nothing",
     [B("b0", F, 0, ("h1", "h2"), seats=("n1",)), nxt("b1", "b0", ("h1", "h2", "h4"), ("h1",))], (RV("h2"),), (), ANC,
     {"concluded": {"b0": T, "b1": Fa}}),
    ("count", "R3 a predecessor seating one holder passes on that one voice (min(2, 1) = 1)",
     [B("b0", F, 0, ("h1",), seats=("n1",)), nxt("b1", "b0", ("h1", "h2"), ("h1", "h2"))], (), (), ANC,
     {"concluded": {"b0": T, "b1": T}}),
    ("count", "R3 the seats are the holders listed, not the live ones: b0 lists two, h2 self-revoked, so the base is h1 "
              "alone and h1 with h2's statement is one voice, short of min(2, 2)",
     [B("b0", F, 0, ("h1", "h2"), seats=("n1",)), nxt("b1", "b0", ("h1", "h2", "h4"), ("h1", "h2"))], (RV("h2"),), (), ANC,
     {"concluded": {"b1": Fa}}),
    ("count", "R3 the floor does not touch the first bundle: three holders all sign b0, a revocation of two changes nothing",
     [B0], (RV("h2"), RV("h3")), (), ANC, {"concluded": {"b0": T}}),
    ("join", "R3 the floor in a join, per named predecessor: h2, h3 and h4 self-revoked leave s1 a base of one (h1) "
             "though s2 keeps h1 and h5; the join by h1 and h5 is one voice of s1's four seats and concludes nothing",
     FORK + [nxt("j", ("s1", "s2"), ("h1", "h5"), ("h1", "h5"), version=2)], (RV("h2"), RV("h3"), RV("h4")), (), ANC,
     {"concluded": {"j": Fa}}),
    ("grant", "R5 the floor in a grant's count: b0 seats three, h2 and h3 self-revoked, a grant by h1 alone is one voice "
              "of a base of one and is no row",
     [B0], (RV("h2"), RV("h3")), (GR("gA", "b0", "uA", "room", ("h1",)),), ANC, {"row": {"gA": False}}),
    ("grant", "R5 the floor in a grant's standing at a reader: the grant by h1 and h2 under b0 exists; b1 seats h1 and "
              "h4 (h4 self-revoked), so the reader at b1 has one voice (h1) of a base of one and two seats: "
              "grant_voices_not_in_force",
     [B0, nxt("b1", "b0", ("h1", "h4"), ("h1", "h2", "h4"))], (RV("h4"),), (GR("gA", "b0", "uA", "room", ("h1", "h2")),),
     RD(anchor="b0", acks=("b1",)), {"row": {"gA": True}, "grant": {"gA": (False, "grant_voices_not_in_force")}}),
    ("heads", "version is prev's plus one: a bundle on b0 at version 2 is Invalid", [B0, nxt("b1", "b0", H3, ("h1", "h2"), version=2)],
     (), (), ANC, {"concluded": {"b1": Fa}}),
    ("heads", "family is prev's: a bundle on b0 under another family_key_id is Invalid",
     [B0, nxt("b1", "b0", H3, ("h1", "h2"), family="other")], (), (), ANC, {"concluded": {"b1": Fa}}),
    ("count", "recovery_commitments are keys exactly the holders: a bundle missing h3's is Invalid, "
              "genesis_bundle_malformed, recovery_commitments_not_holders",
     [B0, nxt("b1", "b0", H3, ("h1", "h2"), recovery={"h1": "r:h1", "h2": "r:h2"})], (), (), ANC,
     {"concluded": {"b1": Fa}, "refusal": {"b1": ("genesis_bundle_malformed", "recovery_commitments_not_holders")}}),
    # ---- recovery ---------------------------------------------------------------------------------------------------
    ("recovery", "a holder's own key recovery: h3's recovery key alone replaces h3 by h3b", [B0, REC], (), (),
     RD(anchor="b0", acks=("rc",)), {"concluded": {"rc": T}, "holders": {"h1", "h2", "h3b"}}),
    ("recovery", "behind is the model's `behind` exactly (the Constitution's reading 3): h3 signed s1 on b0, and its "
                 "recovery on b0 is s1's sibling, a fork, both valid: rc concludes",
     [B0, nxt("s1", "b0", H3, ("h1", "h2", "h3"), seats=("n1", "n2")), REC], (), (), ANC, {"concluded": {"s1": T, "rc": T}}),
    ("recovery", "a recovery that changes another seat concludes nothing (recovery_changes_other_seat)",
     [B0, nxt("rc", "b0", ("h1", "h3b"), ("r:h3",), recovers=("h3", "h3b"), recovery={"h1": "r:h1", "h3b": "r:h3b"})],
     (), (), ANC, {"concluded": {"rc": Fa}}),
    ("recovery", "a spent commitment concludes nothing: a second recovery under r:h3 on the first",
     [B0, dict(REC, recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3"}),
      nxt("rc2", "rc", ("h1", "h2", "h3c"), ("r:h3",), version=2, recovers=("h3b", "h3c"),
          recovery={"h1": "r:h1", "h2": "r:h2", "h3c": "r:h3c"})], (), (), ANC, {"concluded": {"rc": T, "rc2": Fa}}),
    ("recovery", "concurrent with an amend under the same charter: both tips fold; h3 is out (the recovery removed it, "
                 "and no addition of h3 has that removal in its past), h3b is in (its own recovery), h4 is in (added by "
                 "h1 and h2, two of the fold's live h1 h2 h3b... over b0's holders the fold seats: h1 h2)",
     [B0, REC, AMD], (), (), RD(anchor="b0", acks=("rc", "am")),
     {"concluded": {"rc": T, "am": T}, "heads": ("am", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery", "concurrent with an amend that changes the charter: the tips do not fold, and the holders are those "
                 "common to them: h1, h2 and h3b, the holder one tip recovered, in force under the recovered key (CC 3.2 T6, "
                 "rc25; CIRISKernel#183: before, h1 and h2 only); h4 waits for a bundle that names both",
     [B0, REC, AMDC], (), (), RD(anchor="b0", acks=("rc", "am")), {"heads": ("am", "rc"), "holders": {"h1", "h2", "h3b"}}),
    ("recovery", "two recoveries of one seat, neither in the other's past (h3 forks its own recovery to h3b and h3c): "
                 "contested, neither replaces the seat, and h3's seat stays as it was",
     [B0, REC, nxt("rc2", "b0", ("h1", "h2", "h3c"), ("r:h3",), recovers=("h3", "h3c"),
                   recovery={"h1": "r:h1", "h2": "r:h2", "h3c": "r:h3c"})], (), (), RD(anchor="b0", acks=("rc", "rc2")),
     {"void": {"rc", "rc2"}, "heads": ("b0",), "holders": set(H3)}),
    ("recovery", "until a bundle names both: h1, h2 and h3b join them (over the holders common to them, h1 and h2; h3b "
                 "signs as the holder whose commitment the join changes from rc2's), seating h3b",
     [B0, REC, nxt("rc2", "b0", ("h1", "h2", "h3c"), ("r:h3",), recovers=("h3", "h3c"),
                   recovery={"h1": "r:h1", "h2": "r:h2", "h3c": "r:h3c"}),
      nxt("j", ("rc", "rc2"), ("h1", "h2", "h3b"), ("h1", "h2", "h3b"), version=2, recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b"})],
     (), (), RD(anchor="b0", acks=("j",)), {"concluded": {"j": True}, "void": set(), "holders": {"h1", "h2", "h3b"}}),
    # ---- the fold ---------------------------------------------------------------------------------------------------
    ("fold", "two successors with the same charter fold: h4 (s1, by h1 h2) and h5 (s2, by h2 h3) are both in",
     FORK, (), (), RD(anchor="b0", acks=("s1", "s2")), {"heads": ("s1", "s2"), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("fold", "rule 6 before the fold: s1 removes h3 (h1 h2), s2 keeps h3 and adds h5 (h2 h3); h2 signed both, one "
             "cutting a holder the other keeps, so h2 has no say on either: s1 and s2 are one of three, neither counts, "
             "and the reader is at b0", FORKR, (), (), RD(anchor="b0", acks=("s1", "s2")), {"heads": ("b0",), "holders": set(H3)}),
    ("fold", "two successors with different charters do not fold: the holders common to them (h1 h2 h3), waiting",
     FORKC, (), (), RD(anchor="b0", acks=("s1", "s2")), {"heads": ("s1", "s2"), "holders": {"h1", "h2", "h3"}}),
    ("fold", "the seats fold too: s1 seats n2, s2 seats n3 (same charter): n1, n2 and n3",
     [B0, nxt("s1", "b0", H3, ("h1", "h2"), seats=("n1", "n2")), nxt("s2", "b0", H3, ("h2", "h3"), seats=("n1", "n3"))],
     (), (), RD(anchor="b0", acks=("s1", "s2")), {"seats": {"n1", "n2", "n3"}}),
    ("fold", "and are common where charters differ: n1", [B0, nxt("s1", "b0", H3, ("h1", "h2"), seats=("n1", "n2")),
                                                         nxt("s2", "b0", H3, ("h2", "h3"), seats=("n1", "n3"), charter=C1)],
     (), (), RD(anchor="b0", acks=("s1", "s2")), {"seats": {"n1"}}),
    # the join (the Constitution's ruling): counted by a strict majority of EACH named predecessor's live holders,
    # each voice a key that predecessor seats under the same key, whatever the charters; prev is the greatest version
    # (least id among equals), further_prev the rest; a named predecessor in the past of another concludes nothing
    ("join", "a join of two tips, counted by a strict majority of each: h1, h2 and h3 are three of s1's four and of "
             "s2's four", JOIN, (), (), RD(anchor="b0", acks=("j",)),
     {"concluded": {"j": T}, "heads": ("j",), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("join", "the common holders' base (h1 h2 h3) would take h1 and h2 (two of three); each predecessor's does not: "
             "two of four, twice", FORK + [nxt("j", ("s1", "s2"), H3 + ("h4", "h5"), ("h1", "h2"), version=2)], (), (), ANC,
     {"concluded": {"j": Fa}}),
    ("join", "the same rule whatever the charters: h1, h2 and h3 join tips whose charters differ", JOINC, (), (),
     RD(anchor="b0", acks=("j",)), {"concluded": {"j": T}, "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("join", "the wire: prev is the greatest version, least id among equals; naming s2 first is Invalid: "
             "genesis_bundle_malformed, the detail version_prev_mismatch (the token table)",
     FORK + [nxt("j", ("s2", "s1"), H3 + ("h4", "h5"), ("h1", "h2", "h3"), version=2)], (), (), ANC,
     {"concluded": {"j": Fa}, "refusal": {"j": ("genesis_bundle_malformed", "version_prev_mismatch")}}),
    ("count", "a version not one greater than its predecessor's: genesis_bundle_malformed, version_prev_mismatch",
     [B0, nxt("b1", "b0", H3, ("h1", "h2"), version=2)], (), (), ANC,
     {"refusal": {"b1": ("genesis_bundle_malformed", "version_prev_mismatch")}}),
    ("count", "another family_key_id: genesis_bundle_malformed, family_key_id_changed",
     [B0, nxt("b1", "b0", H3, ("h1", "h2"), family="other")], (), (), ANC,
     {"refusal": {"b1": ("genesis_bundle_malformed", "family_key_id_changed")}}),
    ("count", "a bundle that counts has no refusal", [B0, nxt("b1", "b0", H3, ("h1", "h2"))], (), (), ANC,
     {"refusal": {"b1": None}}),
    # who else signs a join (CIRISVerify's per-bundle read; the Constitution's reading 1): a holder no named
    # predecessor seats, and a holder whose recovery commitment in the join differs from one a predecessor seating it
    # carries, each sign it, under a key some predecessor seats it at (not a retired one)
    ("join", "a recovery on one branch, then a join WITHOUT the recovered holder's voice: am still carries h3's "
             "commitment r:h3, the join carries h3b's r:h3b, so h3b signs it; by h1 and h2 alone it concludes nothing",
     [B0, REC, AMD, bare(nxt("j", ("am", "rc"), ("h1", "h2", "h3b", "h4"), ("h1", "h2"), version=2,
                             recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h4": "r:h4"}))], (), (), ANC,
     {"concluded": {"j": Fa}}),
    ("join", "a holder no named predecessor seats signs the join: h1, h2 and h3 join s1 and s2 adding h6, without h6's "
             "voice it concludes nothing", FORK + [bare(nxt("j", ("s1", "s2"), H3 + ("h4", "h5", "h6"), ("h1", "h2", "h3"),
                                                            version=2))], (), (), ANC, {"concluded": {"j": Fa}}),
    ("join", "and with it, it counts", FORK + [nxt("j", ("s1", "s2"), H3 + ("h4", "h5", "h6"), ("h1", "h2", "h3", "h6"),
                                                version=2)], (), (), ANC, {"concluded": {"j": T}}),
    ("join", "a key a recovery replaced is RETIRED: h3 signing with h1 and h3b is no voice anywhere in the join, and "
             "am's live holders are h1 h2 h4 (h1 alone of them): it concludes nothing",
     [B0, REC, AMD, nxt("j", ("am", "rc"), ("h1", "h2", "h3b", "h4"), ("h1", "h3", "h3b"), version=2,
                        recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h4": "r:h4"})], (), (), ANC, {"concluded": {"j": Fa}}),
    ("join", "a key left by routine rotation is LEFT: b1 rotates h2 to h2x (h1, h2 and h3; the old key signs), b2 keeps h2; h2 is still a voice on "
             "b2 (h1, h2 and h2x: two of each), and the join does not seat it again",
     [B0, nxt("b1", "b0", ("h1", "h2x", "h3"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"},
          rotates=("h2", "h2x")),
      nxt("b2", "b0", H3, ("h1", "h2"), seats=("n1", "n2")),
      nxt("j", ("b1", "b2"), ("h1", "h2x", "h3"), ("h1", "h2", "h2x"), version=2,
          recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"})], (), (), RD(anchor="b0", acks=("j",)),
     {"concluded": {"j": T}, "holders": {"h1", "h2x", "h3"}}),
    ("join", "without h2 it is one of b2's three: it concludes nothing",
     [B0, nxt("b1", "b0", ("h1", "h2x", "h3"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"},
          rotates=("h2", "h2x")),
      nxt("b2", "b0", H3, ("h1", "h2"), seats=("n1", "n2")),
      nxt("j", ("b1", "b2"), ("h1", "h2x", "h3"), ("h1", "h2x"), version=2,
          recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"})], (), (), ANC, {"concluded": {"j": Fa}}),
    # a join inherits the union of its branches, and so does any later bundle: a key retired (a counted recovery
    # replaced it) or left (a routine rotation) on any branch stays so; seating a holder at it is Invalid,
    # genesis_bundle_malformed with the detail holder_key_retired; the holder comes back only under a new key
    ("join", "a join seating the key a recovery retired (review-53's A2: h3 re-seated beside h3b, signed by h1, h2 and "
             "h3b) is Invalid: genesis_bundle_malformed, holder_key_retired",
     [B0, REC, AMD, nxt("j", ("am", "rc"), ("h1", "h2", "h3", "h3b", "h4"), ("h1", "h2", "h3b"), version=2,
                        recovery={"h1": "r:h1", "h2": "r:h2", "h3": "r:h3x", "h3b": "r:h3b", "h4": "r:h4"})], (), (), ANC,
     {"concluded": {"j": Fa}, "refusal": {"j": ("genesis_bundle_malformed", "holder_key_retired")}}),
    ("join", "a join seating the key a routine rotation left (h2, which b2 still seats): Invalid, holder_key_retired",
     [B0, nxt("b1", "b0", ("h1", "h2x", "h3"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"},
              rotates=("h2", "h2x")),
      nxt("b2", "b0", H3, ("h1", "h2"), seats=("n1", "n2")),
      nxt("j", ("b1", "b2"), H3, ("h1", "h2", "h2x", "h3"), version=2)], (), (), ANC,
     {"concluded": {"j": Fa}, "refusal": {"j": ("genesis_bundle_malformed", "holder_key_retired")}}),
    ("count", "a later bundle re-seating a retired key: on rc, h1 and h2 add h3 back beside h3b: Invalid, "
              "holder_key_retired; no counted change re-adds it",
     [B0, REC, nxt("b2", "rc", ("h1", "h2", "h3", "h3b"), ("h1", "h2"), version=2,
                   recovery={"h1": "r:h1", "h2": "r:h2", "h3": "r:h3x", "h3b": "r:h3b"})], (), (), ANC,
     {"refusal": {"b2": ("genesis_bundle_malformed", "holder_key_retired")}}),
    ("count", "a later bundle re-seating a left key: on b1 (h2 rotated to h2x, h2 signing), h1 and h3 seat h2 again: Invalid",
     [B0, nxt("b1", "b0", ("h1", "h2x", "h3"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"},
              rotates=("h2", "h2x")),
      nxt("b3", "b1", ("h1", "h2", "h2x", "h3"), ("h1", "h3"), version=2,
          recovery={"h1": "r:h1", "h2": "r:h2y", "h2x": "r:h2x", "h3": "r:h3"})], (), (), ANC,
     {"refusal": {"b3": ("genesis_bundle_malformed", "holder_key_retired")}}),
    ("join", "a recovery commitment spent on any branch stays so: the join keeps for h3b the commitment r:h3 that am "
             "still carries for h3 and rc spent: genesis_bundle_count_unmet, recovery_commitment_spent",
     [B0, REC, AMD, nxt("j", ("am", "rc"), ("h1", "h2", "h3b", "h4"), ("h1", "h2", "h3b"), version=2,
                        recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3", "h4": "r:h4"})], (), (), ANC,
     {"concluded": {"j": Fa}, "refusal": {"j": ("genesis_bundle_count_unmet", "recovery_commitment_spent")}}),
    ("count", "each holder a later bundle adds signs it too (CC 2.6.1.11, How a bundle is counted): b1 adding h4, by h1 "
              "and h2 alone, concludes nothing", [B0, bare(nxt("b1", "b0", H3 + ("h4",), ("h1", "h2")))], (), (), ANC,
     {"concluded": {"b1": Fa}, "refusal": {"b1": ("genesis_bundle_count_unmet", None)}}),
    ("count", "and with h4's statement it counts", [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2", "h4"))], (), (), ANC,
     {"concluded": {"b1": T}}),
    ("count", "as does each holder whose recovery commitment it changes: b1 re-committing h3, by h1 and h2 alone, "
              "concludes nothing", [B0, bare(nxt("b1", "b0", H3, ("h1", "h2"), recovery={"h1": "r:h1", "h2": "r:h2",
                                                                                     "h3": "r2:h3"}))], (), (), ANC,
     {"concluded": {"b1": Fa}}),
    ("count", "the holder comes back only under a new key: on rc, h1 and h2 seat h3n, and it counts",
     [B0, REC, nxt("b2", "rc", ("h1", "h2", "h3b", "h3n"), ("h1", "h2"), version=2,
                   recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h3n": "r:h3n"})], (), (), ANC,
     {"concluded": {"b2": T}, "refusal": {"b2": None}}),
    ("join", "with h3b's voice it counts: rc rotates h3 to h3b, and am (h1 h2 add h4) still lists h3; "
             "joining them, h3 is no live holder of am for the count, so h1 and h2 are two of am's three and of rc's three",
     [B0, REC, AMD, nxt("j", ("am", "rc"), ("h1", "h2", "h3b", "h4"), ("h1", "h2", "h3b"), version=2,
                        recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h4": "r:h4"})], (), (), RD(anchor="b0", acks=("j",)),
     {"concluded": {"j": T}, "holders": {"h1", "h2", "h3b", "h4"}}),
    ("join", "and revives nothing: the retired h3 signing it is no voice (h3 alone with h4 on am)",
     [B0, REC, AMD, bare(nxt("j", ("am", "rc"), ("h1", "h2", "h3b", "h4"), ("h3", "h4"), version=2,
                             recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h4": "r:h4"}))], (), (), ANC,
     {"concluded": {"j": Fa}}),
    ("join", "the wire: a named predecessor in the past of another is Invalid (s1 and b0): genesis_bundle_malformed, "
             "the detail further_prev_not_newest (as CIRISVerify returns it; the Constitution's commit after 0e80f21)",
     FORK + [nxt("j", ("s1", "b0"), H3 + ("h4",), ("h1", "h2", "h3"), version=2)], (), (), ANC,
     {"concluded": {"j": Fa}, "refusal": {"j": ("genesis_bundle_malformed", "further_prev_not_newest")}}),
    # the forked join (the Constitution's option (ii)): two joins of the same tips that do not fold with each other
    # (their charters differ), neither in the other's past, are contested: neither stands, and the reader keeps the
    # tips they tried to join; a bundle naming every one settles them, counted by a strict majority of those tips'
    # own count (each named join's majority). Two successors of one bundle are no joins and fold as tips; two joins
    # under the SAME charter fold as any tips do: concurrent successors are not contested
    ("join", "a forked join: two joins of s1 and s2 under different charters are contested: neither stands, and a "
             "reader that acknowledged both keeps s1 and s2 (their fold, h1..h5)",
     FJ(("h1", "h2", "h3", "h4", "h5"), ("h1", "h2", "h3", "h4")), (), (), RD(anchor="b0", acks=("j1", "j2")),
     {"concluded": {"j1": T, "j2": T}, "void": {"j1", "j2"}, "heads": ("s1", "s2"), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("join", "a contested join's token: genesis_join_contested (the text's report token, CC 3.2)",
     FJ(("h1", "h4"), ("h2", "h5")), (), (), RD(anchor="b0", acks=("j1", "j2")), {"reasons": {"j1": "genesis_join_contested"}}),
    ("join", "two joins with disjoint holders (h1 h4; h2 h5) leave no hole: they are contested, and the reader keeps "
             "s1 and s2", FJ(("h1", "h4"), ("h2", "h5")), (), (), RD(anchor="b0", acks=("j1", "j2")),
     {"void": {"j1", "j2"}, "heads": ("s1", "s2"), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("join", "a bundle naming both settles them, counted by each joined join's majority: h1 h4 and h2 h5",
     FJ(("h1", "h4"), ("h2", "h5")) + [nxt("j3", ("j1", "j2"), ("h1", "h2", "h4", "h5"), ("h1", "h2", "h4", "h5"), version=3, charter=C3)],
     (), (), RD(anchor="b0", acks=("j3",)), {"concluded": {"j3": T}, "void": set(), "heads": ("j3",),
                                             "holders": {"h1", "h2", "h4", "h5"}}),
    ("join", "h1 alone is no majority of either join's holders",
     FJ(("h1", "h4"), ("h1", "h5")) + [nxt("j3", ("j1", "j2"), ("h1", "h4", "h5"), ("h1",), version=3, charter=C3)], (), (),
     RD(anchor="b0", acks=("j3",)), {"concluded": {"j3": Fa}, "heads": ("s1", "s2")}),
    ("join", "two joins under the same charter are no forked join, but each drops a holder the other keeps (j1 drops "
             "h5, j2 h4), and h1 h2 h3 signed both: rule 6, neither counts, and the reader is back at s1 and s2",
     FORK + [nxt("j1", ("s1", "s2"), ("h1", "h2", "h3", "h4"), ("h1", "h2", "h3"), version=2),
             nxt("j2", ("s1", "s2"), ("h1", "h2", "h3", "h5"), ("h1", "h2", "h3"), version=2)], (), (),
     RD(anchor="b0", acks=("j1", "j2")), {"void": set(), "heads": ("s1", "s2"), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("join", "three joins, pairwise differing: all contested, and the reader keeps s1 and s2",
     FJ(("h1", "h2", "h3"), ("h1", "h2", "h4")) + [nxt("j3", ("s1", "s2"), ("h1", "h2", "h5"), ("h1", "h2", "h3"), version=2, charter=C3)],
     (), (), RD(anchor="b0", acks=("j1", "j2", "j3")), {"void": {"j1", "j2", "j3"}, "heads": ("s1", "s2")}),
    ("join", "a bundle naming two of the three settles nothing, and is void with them",
     FJ(("h1", "h2", "h3"), ("h1", "h2", "h4")) + [nxt("j3", ("s1", "s2"), ("h1", "h2", "h5"), ("h1", "h2", "h3"), version=2, charter=C3),
                                                   nxt("k", ("j1", "j2"), ("h1", "h2", "h3"), ("h1", "h2"), version=3)],
     (), (), RD(anchor="b0", acks=("k",)), {"concluded": {"k": T}, "void": {"j1", "j2", "j3", "k"}, "heads": ("s1", "s2")}),
    ("join", "one naming all three settles them", FJ(("h1", "h2", "h3"), ("h1", "h2", "h4"))
     + [nxt("j3", ("s1", "s2"), ("h1", "h2", "h5"), ("h1", "h2", "h3"), version=2, charter=C3),
        nxt("k", ("j1", "j2", "j3"), ("h1", "h2", "h3"), ("h1", "h2"), version=3)], (), (), RD(anchor="b0", acks=("k",)),
     {"concluded": {"k": T}, "void": set(), "heads": ("k",), "holders": {"h1", "h2", "h3"}}),
    ("join", "a join concurrent with an ordinary amend on one tip (a on s1, adding h6): for a reader that "
             "acknowledged a, s2 is behind its line (s2 names b0, strictly in the past of a's head s1), but the join "
             "is judged by its own heads (s1 is a's head, not strictly in its past): not behind, and acknowledgeable; "
             "the reader folds a and j1",
     FORK + [nxt("j1", ("s1", "s2"), H3 + ("h4", "h5"), ("h1", "h2", "h3"), version=2),
             nxt("a", "s1", H3 + ("h4", "h6"), ("h1", "h2", "h4"), version=2)], (), (),
     RD(anchor="b0", acks=("j1", "a")), {"void": set(), "heads": ("a", "j1"), "holders": {"h1", "h2", "h3", "h4", "h5", "h6"}}),
    ("join", "the same join read by a reader that acknowledged only j1: a is counted on s1, a predecessor of j1, so it is a "
     "tip beside j1 (CC 3.3.4), and the reader folds a and j1", FORK + [
        nxt("j1", ("s1", "s2"), H3 + ("h4", "h5"), ("h1", "h2", "h3"), version=2),
        nxt("a", "s1", H3 + ("h4", "h6"), ("h1", "h2", "h4"), version=2)], (), (),
     RD(anchor="b0", acks=("j1",)), {"heads": ("a", "j1"), "holders": {"h1", "h2", "h3", "h4", "h5", "h6"}}),
    ("join", "the settling bundle itself forked: two settlers of j1 and j2 under different charters are contested in "
             "turn, and the reader ends at s1 and s2, the same holders, never fewer",
     FJ(("h1", "h4"), ("h2", "h5")) + [nxt("k1", ("j1", "j2"), ("h1", "h2", "h4"), ("h1", "h2", "h4", "h5"), version=3),
                                       nxt("k2", ("j1", "j2"), ("h1", "h2", "h5"), ("h1", "h2", "h4", "h5"), version=3, charter=C1)],
     (), (), RD(anchor="b0", acks=("k1", "k2")),
     {"concluded": {"k1": T, "k2": T}, "void": {"j1", "j2", "k1", "k2"}, "heads": ("s1", "s2"),
      "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("join", "and a bundle naming both settlers settles all, by each settler's majority (h1 and h2 of three); h3, whom "
             "neither settler seats, signs it under its own key (reading 1)",
     FJ(("h1", "h4"), ("h2", "h5")) + [nxt("k1", ("j1", "j2"), ("h1", "h2", "h4"), ("h1", "h2", "h4", "h5"), version=3),
                                       nxt("k2", ("j1", "j2"), ("h1", "h2", "h5"), ("h1", "h2", "h4", "h5"), version=3, charter=C1),
                                       nxt("m", ("k1", "k2"), ("h1", "h2", "h3"), ("h1", "h2", "h3"), version=4, charter=C3)],
     (), (), RD(anchor="b0", acks=("m",)), {"concluded": {"m": T}, "void": set(), "heads": ("m",), "holders": {"h1", "h2", "h3"}}),
    # ---- the reader ------------------------------------------------------------------------------------------------
    ("in force", "per reader: a reader that acknowledged s1 alone is at s1 and its sibling s2, both tips (CC 3.3.4: a "
                 "sibling of the acknowledged head is behind no line), their fold; one that acknowledged nothing, the "
                 "same (a counted successor needs no acknowledgement)", FORK, (), (), RD(anchor="b0", acks=("s1",)),
     {"heads": ("s1", "s2"), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("in force", "the same rows, a reader that acknowledged nothing: its anchor b0 is behind both counted successors, "
                 "so it is at s1 and s2", FORK, (), (), ANC,
     {"heads": ("s1", "s2"), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("anchor", "under a thumbprint anchor, two first bundles that both match the holders give NEITHER (CIRISVerify): "
               "genesis_bundle_not_anchored", [B0, dict(B0, id="b0z", seats=("n2",))], (), (), RD(thumbs=H3),
     {"heads": None, "holders": None}),
    ("anchor", "the same pair under a bundle anchor: the one it names", [B0, dict(B0, id="b0z", seats=("n2",))], (), (),
     RD(anchor="b0z"), {"heads": ("b0z",), "seats": {"n2"}}),
    ("anchor", "the reader's anchor by the holders' thumbprints", LIN, (), (), RD(thumbs=H3, acks=("b1",)),
     {"heads": ("b2",)}),
    ("anchor", "no anchor: genesis_bundle_not_anchored", LIN, (), (), RD(acks=("b1",)), {"heads": None}),
    ("anchor", "any other first bundle is void for the reader: a second genesis x0 under the family, and a bundle on it "
               "the reader acknowledged: not in force", LIN + [B("x0", F, 0, ("x1", "x2")), nxt("x1b", "x0", ("x1", "x2"), ("x1", "x2"))],
     (), (), RD(anchor="b0", acks=("b2", "x1b")), {"heads": ("b2",)}),
    # ---- S'' and T on a forked bundle ------------------------------------------------------------------------------
    ("S''", "h1 and h2 sign s1 at b0, then b1 at b0 with h3 and b2 on b1, without s1: s1 is self-forked, and by T h3 "
            "(signed only b1) against none: s1 is void, and no reader holds it", SFW, (), (),
     RD(anchor="b0", acks=("s1", "b2")), {"void": {"s1"}, "heads": ("b2",)}),
    ("S''", "the same where h3 did not sign b1: the same voices on both sides, a tie: s1 stands, and a reader at s1 "
            "holds it", SFT, (), (), RD(anchor="b0", acks=("s1",)), {"void": set(), "heads": ("b2", "s1")}),
    ("S''", "a reader that acknowledged s1 and then b2: s1 is behind b2, so void for it (acknowledgements accumulate; "
            "an earlier one protects nothing)", SFT, (), (), RD(anchor="b0", acks=("s1", "b2")),
     {"void": set(), "heads": ("b2",)}),
    # ---- grants ----------------------------------------------------------------------------------------------------
    ("grant", "a root grant counted over the holders of the bundle it names, at a strict majority: h1 alone on b0 is "
              "one of three", LIN, (), (GR("gA", "b0", "uA", "room", ("h1",)),), ANC, {"row": {"gA": False}}),
    ("grant", "the same signed by h1 and h2: a row; for a reader whose bundle in force is b0, in force",
     LIN, (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),), ANC, {"row": {"gA": True}, "grant": {"gA": (True, None)}}),
    ("grant", "a later bundle re-scopes existing grants with no re-issuance: a grant by h1 and h2 under b0, read by a "
              "reader at b2 (h1 h2 h4), resolves while its voices are a strict majority there (two of three)",
     LIN, (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),), RD(anchor="b0", acks=("b2",)), {"grant": {"gA": (True, None)}}),
    ("grant", "the cost: a grant lapses when enough of its signers leave: at b1 (h1..h4) h1 and h2 are two of four",
     LIN[:2], (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),), RD(anchor="b0", acks=("b1",)),
     {"grant": {"gA": (False, "grant_voices_not_in_force")}}),
    ("grant", "the same lineage with b2 held: b2, a counted successor, moves the reader with no acknowledgement, and at "
              "b2 (h1 h2 h4) h1 and h2 are two of three: it resolves again",
     LIN, (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),), RD(anchor="b0", acks=("b1",)),
     {"grant": {"gA": (True, None)}}),
    ("grant", "growth lapses a grant: b1 adds h4 and h5 (by h1, h2 and h3); h1 and h2 are two of five",
     [B0, nxt("b1", "b0", H5, ("h1", "h2", "h3"))], (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),),
     RD(anchor="b0", acks=("b1",)), {"row": {"gA": True}, "grant": {"gA": (False, "grant_voices_not_in_force")}}),
    ("grant", "voices are addable: h4 cosigns the same grant, and it resolves again (three of five); its existence "
              "stays the issuance count over b0", [B0, nxt("b1", "b0", H5, ("h1", "h2", "h3"))], (),
     (GR("gA", "b0", "uA", "room", ("h1", "h2")), CS("c4", "gA", "h4")), RD(anchor="b0", acks=("b1",)),
     {"row": {"gA": True}, "grant": {"gA": (True, None)}}),
    ("grant", "a recovered holder re-cosigns under its new key: h2 recovers to h2b, the grant lapses (h1 one of h1 "
              "h2b h3), and h2b cosigns it: two of three, it resolves", [B0, nxt("rc", "b0", ("h1", "h2b", "h3"), ("r:h2",),
                                                                         recovers=("h2", "h2b"), recovery={"h1": "r:h1", "h2b": "r:h2b", "h3": "r:h3"})],
     (), (GR("gA", "b0", "uA", "room", ("h1", "h2")), CS("c2", "gA", "h2b")), RD(anchor="b0", acks=("rc",)),
     {"grant": {"gA": (True, None)}}),
    ("grant", "the named-bundle hole stays shut: h1, the last survivor of b0's set, and the removed h2 grant naming b0 "
              "(two of b0's three, so it exists); after b1 grows to ten without h2, h1 is one of ten: refused",
     [B0, nxt("b1", "b0", ("h1", "h3") + tuple("h%d" % i for i in range(4, 12)), ("h1", "h3"))], (),
     (GR("gA", "b0", "uA", "room", ("h1", "h2")),), RD(anchor="b0", acks=("b1",)),
     {"row": {"gA": True}, "grant": {"gA": (False, "grant_voices_not_in_force")}}),
    ("grant", "an amend swapping one of three holders (h3 for h6) leaves a grant by the other two standing",
     [B0, nxt("b1", "b0", ("h1", "h2", "h6"), ("h1", "h2"))], (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),),
     RD(anchor="b0", acks=("b1",)), {"grant": {"gA": (True, None)}}),
    ("grant", "at unjoined tips the majority is of the holders in force there: the fold (h1..h5), so h1, h2 and h4 "
              "on s1 are three of five", FORK, (), (GR("g1", "s1", "uA", "room", ("h1", "h2", "h4")),),
     RD(anchor="b0", acks=("s1", "s2")), {"grant": {"g1": (True, None)}}),
    ("grant", "and the common holders where charters differ (h1 h2 h3): h1, h2 and h4 on s1 are two of three",
     FORKC, (), (GR("g1", "s1", "uA", "room", ("h1", "h2", "h4")),), RD(anchor="b0", acks=("s1", "s2")),
     {"grant": {"g1": (True, None)}}),
    ("grant", "a voice under a key a recovery retired is no voice: h1 and h2 grant on b0, h2 recovers to h2b; at the "
              "recovery the holders are h1 h2b h3, and h1 alone is one of three: the grant lapses until re-issued",
     [B0, nxt("rc", "b0", ("h1", "h2b", "h3"), ("r:h2",), recovers=("h2", "h2b"),
              recovery={"h1": "r:h1", "h2b": "r:h2b", "h3": "r:h3"})], (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),),
     RD(anchor="b0", acks=("rc",)), {"grant": {"gA": (False, "grant_voices_not_in_force")}}),
    ("grant", "the same after b2 drops the duty from its charter: the grant exists, and stops resolving",
     LIN[:2] + [dict(LIN[2], charter=C2)], (), (GR("gA", "b0", "uA", "room", ("h1", "h2")), AK("kr", "b2", names=("gA",))),
     RD(anchor="b0", acks=("b2",)),
     {"row": {"gA": True}, "grant": {"gA": (False, "grant_scope_not_in_force")}}),
    ("grant", "a grant under s2 read at s1: its voices h2 and h3 are two of s1's four, so it does not resolve there",
     FORK, (), (GR("g2", "s2", "uB", "room", ("h2", "h3", "h5")),),
     RD(anchor="b0", acks=("s1",)), {"row": {"g2": True}, "grant": {"g2": (True, None)}}),
    ("grant", "a grant exists only where its bundle's charter carries its duty: a grant of `infra` under a bundle "
              "whose charter carries none", [dict(B0, charter=C2)], (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),),
     ANC, {"row": {"gA": False}}),
    # sub-scopes (CC 3.2 T6 "that bundle's charter covers it"; CC 4.5.5 "Sub-scope matching is directional")
    ("grant", "a charter's duty covers its sub-scopes: a grant of infra:attest:provenance:build_manifest under a "
              "charter listing infra:attest exists and resolves", [dict(B0, charter=CATT)], (),
     (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty=BM),), ANC, {"row": {"gA": True}, "grant": {"gA": (True, None)}}),
    ("grant", "and a wider duty covers it too: under a charter listing infra, a build_manifest grant exists",
     [B0], (), (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty=BM),), ANC,
     {"row": {"gA": True}, "grant": {"gA": (True, None)}}),
    ("grant", "a child never covers its parent: a grant of bare infra:attest under a charter listing only "
              "infra:attest:provenance:build_manifest concludes nothing", [dict(B0, charter=CBM)], (),
     (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty="infra:attest"),), ANC,
     {"row": {"gA": False}, "grant": {"gA": (False, "grant_count_short")}}),
    ("grant", "a sibling sub-scope covers nothing: a build_manifest grant under a charter listing only the file-tree "
              "sub-scope concludes nothing", [dict(B0, charter=CTREE)], (),
     (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty=BM),), ANC, {"row": {"gA": False}}),
    ("grant", "a token is matched whole, never by prefix: a charter listing infra:att covers no infra:attest grant",
     [dict(B0, charter={"name": "cpre", "duties": ("infra:att",)})], (),
     (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty="infra:attest"),), ANC, {"row": {"gA": False}}),
    ("grant", "the scope in force reads the same way: a later bundle narrowing infra:attest to the build_manifest "
              "sub-scope keeps a build_manifest grant resolving", [dict(B0, charter=CATT),
                                                                    nxt("b1", "b0", H3, ("h1", "h2", "h3"), charter=CBM)],
     (), (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty=BM),), RD(anchor="b0", acks=("b1",)),
     {"grant": {"gA": (True, None)}}),
    ("grant", "and stops a bare infra:attest grant made under the wider charter: the scope in force no longer "
              "covers it", [dict(B0, charter=CATT), nxt("b1", "b0", H3, ("h1", "h2", "h3"), charter=CBM)],
     (), (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty="infra:attest"),), RD(anchor="b0", acks=("b1",)),
     {"row": {"gA": True}, "grant": {"gA": (False, "grant_scope_not_in_force")}}),
    ("grant", "a later bundle with the same holders and charter that adds serve seats leaves a grant counted at the "
              "earlier bundle, made before it, in force: no re-issuance", [B0, nxt("b1", "b0", H3, ("h1", "h2", "h3"),
                                                                              seats=("n1", "n2", "n3"))],
     (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),), RD(anchor="b0", acks=("b1",)),
     {"row": {"gA": True}, "grant": {"gA": (True, None)}}),
    ("grant", "the same read by a reader that never acknowledged b1: b1, counted on b0, moves it with no "
              "acknowledgement, and the grant resolves there", [B0, nxt("b1", "b0", H3, ("h1", "h2", "h3"),
                                                                       seats=("n1", "n2", "n3"))],
     (), (GR("gA", "b0", "uA", "room", ("h1", "h2")),), ANC, {"row": {"gA": True}, "grant": {"gA": (True, None)}}),
    ("grant", "a grant made under either successor stands as a row: one on s1 by h1 h2, one on s2 by h2 h3",
     FORK, (), (GR("g1", "s1", "uA", "room", ("h1", "h2", "h4")), GR("g2", "s2", "uB", "room", ("h2", "h3", "h5"))),
     RD(anchor="b0", acks=("s1", "s2")), {"row": {"g1": True, "g2": True}, "grant": {"g1": (True, None), "g2": (True, None)}}),
    ("grant", "signers who hold only s1: a grant on s1 by h1, h2 and h4 is three of s1's four", FORK, (),
     (GR("g1", "s1", "uA", "room", ("h1", "h2", "h4")),), RD(anchor="b0", acks=("s1",)), {"row": {"g1": True},
                                                                                       "grant": {"g1": (True, None)}}),
    ("grant", "the head rule: signers who saw s2 but name only s1 conclude nothing (they must name both)", FORK, (),
     (AK("k2", "s2"), GR("g1", "s1", "uA", "room", ("h1", "h2", "h4"), names=("k2",))), RD(anchor="b0", acks=("s1",)),
     {"row": {"g1": False}}),
    ("grant", "the seen bundles are derived from the grant row's own past: an acceptance edge naming s2 there, and "
              "the grant naming only s1 concludes nothing", FORK, (),
     (AK("k1", "s1"), AK("k2", "s2", names=("k1",)), GR("g1", "s1", "uA", "room", ("h1", "h2", "h4"), names=("k2",))),
     RD(anchor="b0", acks=("s1",)),
     {"row": {"g1": False}}),
    ("grant", "the honest holder's acceptance edge: h2 signed s2 and its node wrote an acceptance edge to it (k2); "
              "h2's grant naming only s1, with k2 in its past, concludes nothing", FORK, (),
     (AK("k2", "s2"), GR("g1", "s1", "uA", "room", ("h2", "h1", "h4"), names=("k2",))), RD(anchor="b0", acks=("s1",)),
     {"row": {"g1": False}}),
    ("grant", "the residual, stated: the same grant with no row naming s2 in its past stands (h2's statement over s2 "
              "is not ordered against it, so it is not read)", FORK, (),
     (GR("g1", "s1", "uA", "room", ("h2", "h1", "h4")),), RD(anchor="b0", acks=("s1",)), {"row": {"g1": True}}),
    ("grant", "and from earlier grants in its past: one naming s2", FORK, (),
     (GR("g0", "s2", "uB", "room", ("h2", "h3", "h5")), AK("k1", "s1"),
      GR("g1", "s1", "uA", "room", ("h1", "h2", "h4"), names=("k1", "g0"))),
     RD(anchor="b0", acks=("s1",)), {"row": {"g1": False}}),
    ("grant", "a past that acknowledges s1 alone: the grant on s1 stands", FORK, (),
     (AK("k0", "b0"), AK("k1", "s1", names=("k0",)), GR("g1", "s1", "uA", "room", ("h1", "h2", "h4"), names=("k1",))),
     RD(anchor="b0", acks=("s1",)),
     {"row": {"g1": True}}),
    ("grant", "naming both, they are counted over the fold (h1..h5): h1, h2 and h4 are three of five", FORK, (),
     (AK("k2", "s2"), GR("g1", ("s1", "s2"), "uA", "room", ("h1", "h2", "h4"), names=("k2",))), RD(anchor="b0", acks=("s1", "s2")),
     {"row": {"g1": True}, "grant": {"g1": (True, None)}}),
    ("grant", "naming both under different charters, over the common holders (h1 h2 h3): h1 and h2", FORKC, (),
     (AK("k2", "s2"), GR("g1", ("s1", "s2"), "uA", "room", ("h1", "h2"), names=("k2",))), RD(anchor="b0", acks=("s1", "s2")),
     {"row": {"g1": True}}),
    ("grant", "a grant is counted over its own bundle's live holders: on s1 (h1..h4), h1 and h2 are two of four, short",
     FORK, (), (GR("g1", "s1", "uA", "room", ("h1", "h2")),), RD(anchor="b0", acks=("s1", "s2")),
     {"grant": {"g1": (False, "grant_count_short")}}),
    ("grant", "where charters differ, the scope in force is what both carry: both carry the duty, so h1, h2 and h4 on "
              "s1 resolve", FORKC, (), (GR("g1", "s1", "uA", "room", ("h1", "h2", "h4")),), RD(anchor="b0", acks=("s1", "s2")),
     {"grant": {"g1": (True, None)}}),
    ("grant", "and where s2's charter drops the duty, the scope in force does not carry it: the grant on s1 stops resolving",
     [B0, nxt("s1", "b0", H3 + ("h4",), ("h1", "h2")), nxt("s2", "b0", H3 + ("h5",), ("h2", "h3"), charter=C2)], (),
     (GR("g1", "s1", "uA", "room", ("h1", "h2", "h4")),), RD(anchor="b0", acks=("s1", "s2")),
     {"grant": {"g1": (False, "grant_scope_not_in_force")}}),
]

# ---- the root-fold attack (review-58b): rj, rs, g1, g2 -----------------------------------------------------------
H5 = ("h1", "h2", "h3", "h4", "h5")
RB1 = nxt("b1", "b0", H5, ("h1", "h2"))
RB2 = nxt("b2", "b1", ("h3", "h4", "h5"), ("h3", "h4", "h5"), version=2)      # h1 and h2 removed
RL = [B0, RB1, RB2]
RA = nxt("ra", "b0", ("h1x", "h2", "h3"), ("r:h1",), recovers=("h1", "h1x"), recovery={"h1x": "r:h1x", "h2": "r:h2", "h3": "r:h3"})
RJX = nxt("jx", ("b2", "ra"), ("h3",), ("h3",), version=3, recovery={"h3": "r:h3"})
_H = ("h1", "h2", "h3b")
SB2 = nxt("b2", "rc", _H + ("h4",), ("h1", "h2"), version=2, recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h4": "r:h4"})
SB3 = nxt("b3", "b2", _H + ("h4", "h5"), ("h1", "h2", "h4"), version=3,
          recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h4": "r:h4", "h5": "r:h5"})
SL = [B0, REC, SB2, SB3]
SRC2 = nxt("rc2", "b0", ("h1", "h2", "h3x"), ("r:h3",), recovers=("h3", "h3x"), recovery={"h1": "r:h1", "h2": "r:h2", "h3x": "r:h3x"})
SRC3 = nxt("rc3", "b0", ("h1", "h2", "h3y"), ("r:h3",), recovers=("h3", "h3y"), recovery={"h1": "r:h1", "h2": "r:h2", "h3y": "r:h3y"})
SJ = bare(nxt("j", ("b3", "rc2"), _H + ("h4", "h5"), ("h1", "h2"), version=4,
         recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b", "h4": "r:h4", "h5": "r:h5"}))
# a recovery behind a bundle its holder signed: h1, h2 and h3 sign b1 and b2 (on b1); r:h3 then recovers at b0
XB1 = nxt("b1", "b0", H3, ("h1", "h2", "h3"))
XB2 = nxt("b2", "b1", H3 + ("h4",), ("h1", "h2", "h3"), version=2)
XRC = nxt("rx", "b0", ("h1", "h2", "h3z"), ("r:h3",), recovers=("h3", "h3z"), recovery={"h1": "r:h1", "h2": "r:h2", "h3z": "r:h3z"})
def R5(i, holders, signers):
    return nxt(i, "b0", holders, signers, recovery={h: "r:" + h for h in holders})


# a recovery is a voice of its recovering holder when the self-forked are told (recovery_exempt): b0, a sibling s1 of the recovery rc (h1 and
# h2 sign s1; h3's recovery key recovers h3 to h3z at b0, and h1 and h2 build c1 on the recovery). h3 is a voice of rc only; s1, which h3
# did not sign, is void by T because h1 and h2, who hold the most there, built on the other side (#220)
_REC3 = lambda hs: {h: "r:" + h for h in hs}
_XB0 = dict(B0, recovery=_REC3(H3))
_XS1 = nxt("s1", "b0", H3, ("h1", "h2"), recovery=_REC3(H3))
_XR0 = nxt("r0", "b0", ("h1", "h2", "h3z"), ("r:h3",), recovers=("h3", "h3z"), recovery=_REC3(("h1", "h2", "h3z")))
_XC1 = nxt("c1", "r0", ("h1", "h2", "h3z"), ("h1", "h2"), version=2, recovery=_REC3(("h1", "h2", "h3z")))

CASES += [
    ("recovery", "a sibling of a recovery that h1 and h2 built on is void by T, where the recovery is counted as its recovering "
                 "holder's voice (recovery_exempt)", [_XB0, _XS1, _XR0, _XC1], (), (), RD(anchor="b0", acks=("c1",)),
     {"concluded": {"s1": T, "r0": T, "c1": T}, "void": {"s1"}}),
    ("rule5", "two siblings each remove h3, and one needs h3's own voice for its count (h2 and h3 of three), the other does not (all "
              "three): the dependent one falls and the reader is at the other", [B0, R5("s0", ("h1", "h2"), ("h2", "h3")), R5("s1", ("h1", "h2"), H3)],
     (), (), RD(anchor="b0", acks=("s0", "s1")), {"concluded": {"s0": T, "s1": T}, "heads": ("s1",), "holders": {"h1", "h2"}}),
    ("rule5", "each needs the voice of a holder the other removes, and no holder is cut by one and kept by the other: contested, both fall, the "
              "reader is at b0", [B0, R5("s0", ("h1",), ("h2", "h3")), R5("s1", ("h1",), ("h1", "h2"))],
     (), (), RD(anchor="b0", acks=("s0", "s1")), {"concluded": {"s0": T, "s1": T}, "heads": ("b0",), "holders": set(H3)}),
    ("attack", "RJ0: a removed holder's recovery at b0 (h1, removed at b2, recovers to h1x). Its prev b0 is what b1, "
               "which h1 signed, extends: ra is b1's sibling, a fork of siblings, both valid (the Constitution's reading "
               "3; was recovery_behind_head before it). The reader at b2 stays there", RL + [RA], (), (),
     RD(anchor="b0", acks=("b2",)), {"concluded": {"ra": T}, "void": set(), "heads": ("b2",)}),
    ("attack", "RJ1: h3 alone joins b2 and ra (one charter): the join is counted over their fold (h3 and h1x), and h3 "
               "is one of two: refused", RL + [RA, RJX], (), (), RD(anchor="b0", acks=("jx",)),
     {"concluded": {"jx": Fa}, "heads": ("b0",)}),
    ("attack", "RS0: h3 recovers, and the room grows on it to five", SL, (), (), RD(anchor="b0", acks=("b3",)),
     {"void": set(), "heads": ("b3",), "holders": {"h1", "h2", "h3b", "h4", "h5"}}),
    ("attack", "RS1: r:h3 later signs a second recovery at b0: by T between the two, h1 and h2 built only on the first: "
               "the stale one is void, nothing is contested, and b3 stands", SL + [SRC2], (), (), RD(anchor="b0", acks=("b3",)),
     {"void": {"rc2"}, "heads": ("b3",), "holders": {"h1", "h2", "h3b", "h4", "h5"}}),
    ("attack", "RS2: h1 and h2 'settle' with a join naming b3 and the void rc2: a join of both lines is counted without "
               "the void bundle, over b3's five: two of five, void", SL + [SRC2, SJ], (), (), RD(anchor="b0", acks=("j",)),
     {"concluded": {"j": Fa}, "void": {"rc2"}, "heads": ("b3",)}),
    ("attack", "RS3: a third recovery at b0: void too", SL + [SRC2, SJ, SRC3], (), (), RD(anchor="b0", acks=("b3",)),
     {"void": {"rc2", "rc3"}, "heads": ("b3",)}),
    ("attack", "a join naming a self-forked (S'') predecessor: s1 (void by T) and b2, joined by majorities of both; "
               "the counts decide: the join stands, its payload states its holders outright, and s1 stays void", [B0, nxt("s1", "b0", H3 + ("h8", "h9"), ("h1", "h2")),
                                                                         nxt("b1", "b0", H3 + ("h4",), ("h1", "h2", "h3")),
      nxt("b2", "b1", H3 + ("h4", "h5"), ("h1", "h2", "h4"), version=2),
      nxt("m", ("b2", "s1"), H3 + ("h4", "h5", "h8", "h9"), ("h1", "h2", "h3", "h8", "h9"), version=3)], (), (),
     RD(anchor="b0", acks=("m",)), {"concluded": {"m": T}, "void": {"s1"}, "heads": ("m",),
                                    "holders": {"h1", "h2", "h3", "h4", "h5", "h8", "h9"}}),
    ("attack", "a recovery takes the head rule: h3 signed b1 and b2, then its recovery key recovers it at b0; b0 is in "
               "the lineage past of b1, which h3 signed: it concludes nothing (recovery_behind_head)", [B0, XB1, XB2, XRC],
     (), (), RD(anchor="b0", acks=("b2", "rx")), {"concluded": {"rx": Fa}, "void": set(), "heads": ("b2",)}),
    ("attack", "G1: removed holders h1 and h2 grant on b0; at b2 (h3 h4 h5) they are no voices in force: refused",
     RL, (), (GR("g1", "b0", "uX", "room", ("h1", "h2")),), RD(anchor="b0", acks=("b2",)),
     {"grant": {"g1": (False, "grant_voices_not_in_force")}}),
    ("attack", "RJ0 read by a reader that acknowledged ra first, then b2: both siblings' lines are its own, and it is at "
               "b0 with b0's holders until a join names both (reading 3)", RL + [RA], (), (), RD(anchor="b0", acks=("ra", "b2")),
     {"heads": ("b0",), "holders": {"h1", "h2", "h3"}}),
    ("attack", "RJ0 by a reader that acknowledged b2 first: ra is behind its line, void for it", RL + [RA], (), (),
     RD(anchor="b0", acks=("b2", "ra")), {"heads": ("b2",)}),
    ("attack", "a join naming both siblings' lines (b2 and ra) settles the fork, h1's voice under h1x, the key ra seats "
               "it at (the Constitution's reading 3; ra was refused before it): the reader is at jx",
     RL + [RA, nxt("jx", ("b2", "ra"), ("h3", "h4", "h1x"), ("h3", "h4", "h1x"), version=3,
                   recovery={"h3": "r:h3", "h4": "r:h4", "h1x": "r:h1x"})], (), (), RD(anchor="b0", acks=("b2", "jx")),
     {"concluded": {"jx": T}, "heads": ("jx",), "holders": {"h3", "h4", "h1x"}}),
    ("attack", "RJ1 with ra under a different charter: h3 alone joins b2 and ra; one of b2's three: refused (only the "
               "per-predecessor count closes this cheap-tip shape)",
     RL + [dict(RA, charter=C1), nxt("jx", ("b2", "ra"), ("h3",), ("h3",), version=3, charter=C1, recovery={"h3": "r:h3"})],
     (), (), RD(anchor="b0", acks=("jx",)), {"concluded": {"jx": Fa}}),
    ("attack", "the mirror: b1 removes h3 (h1 h2), and a sibling recovery rotates h3 to h3b; read by both, the "
               "rotation follows the seat out", [B0, nxt("b1", "b0", ("h1", "h2"), ("h1", "h2")), REC], (), (),
     RD(anchor="b0", acks=("b1", "rc")), {"heads": ("b1", "rc"), "holders": {"h1", "h2"}}),
    ("attack", "a join naming both that seats the holder again is a new seating, by the join's own count, under the "
               "key its payload states (h3b): h1 and h2 of b1's two and of rc's three",
     [B0, nxt("b1", "b0", ("h1", "h2"), ("h1", "h2")), REC,
      nxt("j", ("b1", "rc"), ("h1", "h2", "h3b"), ("h1", "h2"), version=2, recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b"})],
     (), (), RD(anchor="b0", acks=("j",)), {"concluded": {"j": T}, "holders": {"h1", "h2", "h3b"}}),
    ("attack", "EDGE (a reader with no acknowledgement takes its first head from its anchor, CC 3.3.4; a counted "
               "successor moves it, CC 3.2 T6): in the seizure world (b2, and the cheap tip ra under another charter), "
               "a reader with no acknowledgement is at b2, the counted successor its anchor's line holds; h3's lone "
               "grant on b2 is one of three there and does not resolve", RL + [dict(RA, charter=C1)], (),
     (GR("g3", "b2", "uX", "room", ("h3",)),), ANC,
     {"heads": ("b2",), "holders": {"h3", "h4", "h5"}, "grant": {"g3": (False, "grant_count_short")}}),
    ("attack", "G2: a grant's named bundles are an antichain: h3 and h4 naming (b2, b0) conclude nothing",
     [B0, dict(RB1, charter=C1), dict(RB2, charter=C1)], (), (GR("g3", ("b2", "b0"), "uX", "room", ("h3", "h4")),),
     RD(anchor="b0", acks=("b2",)), {"row": {"g3": False}, "grant": {"g3": (False, "grant_bundles_not_antichain")}}),
]
# the re-attack on 272fcd6 (ao, g3, gl): the line is monotone, and grants resolve by the in-force count
AOS0 = nxt("s0", "b0", ("h1", "h2", "X"), ("h1", "h2"))             # removed h1 and h2's old-majority sibling at b0
AO = RL + [AOS0]
GLB1 = nxt("b1", "b0", ("h1", "h2", "h3", "h4"), ("h1", "h2", "h3"))
GLG = GR("g0", "b0", "uX", "room", ("h1", "h2", "h3"))
CASES += [
    ("attack", "AO1: a reader that acknowledged s0, then b2: s0 settles over its own past (b0, s0); b2 does not, since "
               "over its past h1 and h2 signed s0 and b1 (rule 6) and neither counts: the reader is at b0", AO, (), (),
     RD(anchor="b0", acks=("s0", "b2")), {"heads": ("b0",), "holders": set(H3)}),
    ("attack", "AO2: acknowledged b1, s0, then b2: b1 settles, s0 does not (over its past b1 and s0 contest), and b2 "
               "is built on b1, which the final reading holds contested: b0", AO, (), (), RD(anchor="b0", acks=("b1", "s0", "b2")),
     {"heads": ("b0",), "holders": set(H3)}),
    ("attack", "the capture by acknowledging the bad side first, closed (rule 6, every count at the head): a reader "
               "that acknowledged s0 first is at b0 (h1 h2 h3); h1 and h2 double-signed at b0, so they have no say in a "
               "count there: their grant is no voice of three, refused, and so is one all three sign (h3 alone)",
     AO, (), (GR("gx", "b0", "uX", "room", ("h1", "h2")), GR("gy", "b0", "uY", "room", ("h1", "h2", "h3"))),
     RD(anchor="b0", acks=("s0", "b2")), {"heads": ("b0",), "grant": {"gx": (False, "grant_voices_not_in_force"),
                                                                     "gy": (False, "grant_voices_not_in_force")}}),
    ("attack", "and settling: h1 and h2 sign a rule-3 bundle at b0 naming s0 and b1; they have no say at b0, so it is "
               "no voice of three, and the reader stays at b0 (stalled, not captured)",
     AO + [nxt("st", "b0", ("h1", "h2", "X"), ("h1", "h2"), names=("s0", "b1"))], (), (), RD(anchor="b0", acks=("s0", "st")),
     {"concluded": {"st": T}, "heads": ("b0",), "holders": set(H3)}),
    ("attack", "a halt counts nobody: h1's halt at b0 still halts for that reader (losing a say never removes the stop)",
     AO, (), (HALT("hx", "h1"), HALT("h4x", "h4")), RD(anchor="b0", acks=("s0", "b2")),
     {"halt": {"hx": (True, None), "h4x": (False, "halt_signer_not_in_force")}}),
    ("attack", "EDGE (the stated residual): a reader stalled at b0 leaves it by acknowledging a bundle that counts over "
               "its own past without the double signers, or by re-rooting. So a strict majority that double-signs can "
               "stall a reader that saw the bad side first, and cannot capture it",
     AO, (), (GR("gy", "b0", "uY", "room", ("h1", "h2", "h3")),), RD(anchor="b0", acks=("s0", "b2")),
     {"heads": ("b0",), "grant": {"gy": (False, "grant_voices_not_in_force")}}),
    ("attack", "concurrent own acknowledgements (a person's two devices, r76 q4): one acks b2, the other s0, neither "
               "naming the other; each is judged over its own past (b2 settles without s0, s0 without b1) and the line "
               "is their union: neither closes the other (depth between two devices decides nothing), and over what "
               "the reader holds h1 and h2 double-signed at b0: the reader is at b0", AO, (), (),
     RD(anchor="b0", acks=("b2", "s0"), after=((), ())), {"heads": ("b0",), "holders": set(H3)}),
    ("attack", "the same rows in the other order: b0", AO, (), (), RD(anchor="b0", acks=("s0", "b2"), after=((), ())),
     {"heads": ("b0",), "holders": set(H3)}),
    ("attack", "and a later acknowledgement naming both (of b2): over its own past s0 and b1 contest (rule 6), and b2 "
               "built on b1 does not settle: b0", AO, (), (), RD(anchor="b0", acks=("b2", "s0", "b2"), after=((), (), (0, 1))),
     {"heads": ("b0",), "holders": set(H3)}),
    ("attack", "the control, one device: b2 then s0 in a chain: s0 is behind the line, and the reader holds b2", AO, (), (),
     RD(anchor="b0", acks=("b2", "s0")), {"heads": ("b2",)}),
    ("attack", "concurrent acknowledgements of two tips no rule contests (s1 and s2 under different charters at b0): "
               "both stand, as for one device", FORKC, (), (), RD(anchor="b0", acks=("s1", "s2"), after=((), ())),
     {"heads": ("s1", "s2")}),
    ("attack", "AO0: a reader that acknowledged b2 first: s0 is behind its line and no input; b2 stands", AO, (), (),
     RD(anchor="b0", acks=("b2", "s0")), {"heads": ("b2",), "holders": {"h3", "h4", "h5"}}),
    ("attack", "AO3: a reader that acknowledged only s0: h1 and h2 signed s0 (cutting h3) and b1 (keeping it) at b0, "
               "so by rule 6 they have no say on either; neither counts, and the reader is at b0 (the residual closes)",
     AO, (), (), RD(anchor="b0", acks=("s0",)), {"heads": ("b0",), "holders": set(H3)}),
    ("attack", "AO1h: an honest grant on b2 by h3 and h4 resolves for the reader at b2", AO, (),
     (GR("gh", "b2", "uY", "room", ("h3", "h4")),), RD(anchor="b0", acks=("b2", "s0")), {"grant": {"gh": (True, None)}}),
    ("attack", "G5: removed holders' grant on b0, the reader's later acceptance edge naming it: no voices in force at "
               "b2, refused", RL, (), (GR("g1", "b0", "uX", "room", ("h1", "h2")), AK("k2", "b2", names=("g1",))),
     RD(anchor="b0", acks=("b2",)), {"grant": {"g1": (False, "grant_voices_not_in_force")}}),
    ("attack", "GL1: an honest grant by h1, h2 and h3 on b0, the reader at b1 (h1..h4): three of four, it resolves",
     [B0, GLB1], (), (GLG,), RD(anchor="b0", acks=("b0", "b1")), {"grant": {"g0": (True, None)}}),
    ("attack", "GL4: the same for a reader that acknowledged b1 only", [B0, GLB1], (), (GLG,), RD(anchor="b0", acks=("b1",)),
     {"grant": {"g0": (True, None)}}),
    ("attack", "the turnover: b2 (by h1, h2 and h3 of b1's four) leaves h3 h4 h5; g0's voices are one of three, and it "
               "lapses", [B0, GLB1, nxt("b2", "b1", ("h3", "h4", "h5"), ("h1", "h2", "h3"), version=2)], (), (GLG,),
     RD(anchor="b0", acks=("b1", "b2")), {"heads": ("b2",), "grant": {"g0": (False, "grant_voices_not_in_force")}}),
]


# the genesis stall (r76 ST1) and the BOUNDED SETTLER (the Constitution's ruling): b0 (h1 h2 h3); h1 and h2 sign b1
# (keeps all, adds h4 h5) and s0 (cuts h3): double signers at b0; b2, b3 the honest line on b1
SB1 = nxt("b1", "b0", H5, ("h1", "h2"))
SS0 = nxt("s0", "b0", ("h1", "h2", "X"), ("h1", "h2"))
SB2 = nxt("b2", "b1", ("h3", "h4", "h5"), ("h3", "h4", "h5"), version=2)
SB3 = nxt("b3", "b2", ("h3", "h4", "h5", "h6"), ("h3", "h4", "h5"), version=3)
STL = [B0, SB1, SB2, SB3, SS0]
def SETTLE(i, x, signers, sib, head="b0"):
    """A bounded settler at `head`: it names the contested siblings `sib` and settles toward `x`, stating nothing of
    its own (x's holders, seats, charter and recovery commitments)."""
    X = sib[x]
    return nxt(i, head, X["holders"], signers, version=X["version"], seats=X["seats"], charter=X["charter"],
               names=tuple(sorted(sib)), settles=x, recovery=X["recovery"])
STS = {"b1": SB1, "s0": SS0}
# five holders, h1 h2 h3 double-signed (c1 keeps all and adds h6, c0 cuts h4 and h5): h4 and h5 have a say
SC1 = nxt("b1", "b0", H5 + ("h6",), ("h1", "h2", "h3"))
SC0 = nxt("s0", "b0", ("h1", "h2", "h3", "X"), ("h1", "h2", "h3"))
SC5 = {"b1": SC1, "s0": SC0}
# all three double-signed: a1 keeps all, a0 cuts h3
SA1 = nxt("b1", "b0", H3 + ("h4",), ("h1", "h2", "h3"))
SA0 = nxt("s0", "b0", ("h1", "h2"), ("h1", "h2", "h3"))
SA = {"b1": SA1, "s0": SA0}
# a late settler (r81 RB1-style): the honest line b1 .. b4; t1 a sibling of b2 at b1 by h1 h2 and the turncoat h3
RLB1 = nxt("b1", "b0", H5, ("h1", "h2"))
RLB2 = nxt("b2", "b1", ("h3", "h4", "h5"), ("h3", "h4", "h5"), version=2)
RLB3 = nxt("b3", "b2", ("h3", "h4", "h5", "h6", "h7"), ("h3", "h4", "h5"), version=3)
RLB4 = nxt("b4", "b3", ("h3", "h4", "h5", "h6", "h7", "h8", "h9"), ("h4", "h5", "h6", "h7"), version=4)
RLT1 = nxt("t1", "b1", H5, ("h1", "h2", "h3"), version=2, seats=("n2",))
RLL = [B0, RLB1, RLB2, RLB3, RLB4, RLT1]
# h1, h2 and a turned h4 settle toward t1 at b1: of those with a say there (h1 h2 h4 h5; h3 double-signed), three of four
RLS = SETTLE("lt", "t1", ("h1", "h2", "h4"), {"b2": RLB2, "t1": RLT1}, head="b1")
# r81 jr.py: a recovery successor and the settler's base
JB1 = nxt("b1", "b0", H3 + ("h4",), ("h1", "h2", "h3"))
JS0 = nxt("s0", "b0", ("h1", "h2", "X"), ("h1", "h2"))
JB2 = nxt("b2", "b1", H5, ("h1", "h3", "h4"), version=2)
JRC = nxt("rc", "b0", ("h1", "h2", "h3x"), ("r:h3",), recovers=("h3", "h3x"), recovery={"h1": "r:h1", "h2": "r:h2", "h3x": "r:h3x"})
# 0.5.1, the ceremony's successors over a genesis shaped as the real one (three holders, one seat that is no holder,
# six duties): a charter amendment by two of three, the reader's ack, an added holder, a recommit, a charter sibling
DUT6 = ("assure:age", "infra:serve", "infra:attest", "infra:detect", "assure:capacity", "infra:attest_assurance")
CG = {"name": "accord", "duties": DUT6}
CG1 = {"name": "accord", "duties": DUT6 + ("infra:new",)}           # b1 adds a duty
CGS = {"name": "accord", "duties": DUT6 + ("infra:other",)}         # s0, a charter-only sibling
GEN = B("g", F, 1, H3, charter=CG, seats=("c1",))           # version 1, as the real genesis
GB1 = dict(nxt("b1", "g", H3, ("h1", "h2"), version=2, charter=CG1, seats=("c1",)), bare=True)
GS0 = dict(nxt("s0", "g", H3, ("h3", "h1"), version=2, charter=CGS, seats=("c1",)), bare=True)
GH4 = dict(nxt("b1", "g", H3 + ("h4",), ("h1", "h2"), version=2, charter=CG, seats=("c1",),
               recovery={"h1": "r:h1", "h2": "r:h2", "h3": "r:h3", "h4": "r:h4"}), bare=True)
GRC = dict(nxt("b1", "g", H3, ("h3", "h1"), version=2, charter=CG, seats=("c1",),
               recovery={"h1": "r:h1", "h2": "r:h2", "h3": "r:h3n"}), bare=True)
GNEW = GR("gn", "b1", "uA", "room", ("h1", "h2"), duty="infra:new")    # a grant of the added duty, on b1
CASES += [
    ("ceremony", "(i) a charter-only successor by two of three over the genesis (version 2): counted; a reader that "
                 "acknowledged it is at b1, and a grant of the added duty resolves there",
     [GEN, GB1], (), (GNEW,), RD(anchor="g", acks=("b1",)),
     {"concluded": {"g": T, "b1": T}, "heads": ("b1",), "holders": set(H3), "seats": {"c1"}, "row": {"gn": T},
      "grant": {"gn": (True, None)}}),
    ("ceremony", "(ii) the same without the reader's ack: b1 is counted and moves it, so it is at b1 all the same",
     [GEN, GB1], (), (GNEW,), RD(anchor="g"),
     {"heads": ("b1",), "holders": set(H3), "grant": {"gn": (True, None)}}),
    ("ceremony", "(iii) a successor adding h4 by two of three, without h4's statement: it concludes nothing",
     [GEN, GH4], (), (), RD(anchor="g", acks=("b1",)),
     {"concluded": {"b1": Fa}, "refusal": {"b1": ("genesis_bundle_count_unmet", None)}, "heads": ("g",)}),
    ("ceremony", "and with h4's statement: counted, and the reader at b1 holds four",
     [GEN, dict(GH4, stmts=tuple(GH4["stmts"]) + (("h4", 0),))], (), (), RD(anchor="g", acks=("b1",)),
     {"concluded": {"b1": T}, "heads": ("b1",), "holders": set(H3) | {"h4"}}),
    ("ceremony", "(iv) a recommit of h3's recovery commitment signed by h3 and h1: counted",
     [GEN, GRC], (), (), RD(anchor="g", acks=("b1",)), {"concluded": {"b1": T}, "heads": ("b1",)}),
    ("ceremony", "(v) b1 beside a charter-only sibling s0 signed by h3 and h1 (b1's signer): both stand as tips; a "
                 "reader that acknowledged both reads the duties both carry, so the added duty is not in force there",
     [GEN, GB1, GS0], (), (GNEW,), RD(anchor="g", acks=("b1", "s0")),
     {"concluded": {"b1": T, "s0": T}, "heads": ("b1", "s0"), "holders": set(H3),
      "grant": {"gn": (False, "grant_scope_not_in_force")}}),
]
GSUB = {"name": "accord", "duties": DUT6, "sub_delegation": DUT6}   # the real successor adds sub_delegation
GSB1 = dict(nxt("b1", "g", H3, ("h1", "h2"), version=2, charter=GSUB, seats=("c1",)), bare=True)
GSRV = GR("gs", "g", "uA", "room", ("h1", "h2"), duty="infra:serve")
CASES += [
    ("ceremony", "(vi) the real successor: b1 by two of three adds sub_delegation; a reader that acknowledged it is at "
                 "b1 with the holders and the seat unchanged, and a grant on g issued before it still resolves there",
     [GEN, GSB1], (), (GSRV,), RD(anchor="g", acks=("b1",)),
     {"concluded": {"b1": T}, "heads": ("b1",), "holders": set(H3), "seats": {"c1"}, "grant": {"gs": (True, None)}}),
]
# the genesis's pre-signed halts (the real package: one accord:invoke:constitutional row per holder, signed under the
# key the genesis seats it at, naming no bundle; its instants, iat and valid_until, are read by no root rule)
GHALTS = (HALT("hA", "h1"), HALT("hB", "h2"), HALT("hC", "h3"))
GHOK = {h["id"]: (True, None) for h in GHALTS}
CASES += [
    ("ceremony", "(viii) the genesis's three pre-signed halts: for a reader anchored at g each fires on its one holder's "
                 "row (no count)", [GEN], (), GHALTS, RD(anchor="g"), {"heads": ("g",), "halt": GHOK}),
    ("ceremony", "and for a reader that acknowledged the successor b1 (holders unchanged): each still fires",
     [GEN, GSB1], (), GHALTS, RD(anchor="g", acks=("b1",)), {"heads": ("b1",), "halt": GHOK}),
    ("ceremony", "a halt signed by a key that is no holder (the seat c1's, a stranger's): halt_signer_not_in_force",
     [GEN], (), (HALT("hc", "c1"), HALT("hx", "X")), RD(anchor="g"),
     {"halt": {"hc": (False, "halt_signer_not_in_force"), "hx": (False, "halt_signer_not_in_force")}}),
    ("ceremony", "a halt whose holder key is revoked with no bound: the key leaves the live holders, and its pre-signed "
                 "halt no longer fires (the others still do)", [GEN], (RV("h1"),), GHALTS, RD(anchor="g"),
     {"halt": {"hA": (False, "halt_signer_not_in_force"), "hB": (True, None), "hC": (True, None)}}),
]
# 0.5.1, no order asked of a store: a recovery whose new key does not sort into the old key's slot, presented sorted;
# its seats in another order; a settler stating its sibling's holders, seats and commitments in other orders
B0S = B("b0", F, 0, H3, seats=("n1", "n2"))
RECZ = nxt("rc", "b0", ("a3", "h1", "h2"), ("r:h3",), recovers=("h3", "a3"),
           recovery={"a3": "r:a3", "h1": "r:h1", "h2": "r:h2"})
RECS = nxt("rc", "b0", ("h1", "h2", "h3b"), ("r:h3",), recovers=("h3", "h3b"), seats=("n2", "n1"),
           recovery={"h1": "r:h1", "h2": "r:h2", "h3b": "r:h3b"})
SB1S = dict(SB1, seats=("n1", "n2"))
STSS = {"b1": SB1S, "s0": SS0}
def SETTLE_REORDERED(i, x, signers, sib):
    """SETTLE, its holders, seats and recovery commitments the sibling's in reverse order."""
    st = SETTLE(i, x, signers, sib)
    return dict(st, holders=tuple(reversed(st["holders"])), seats=tuple(reversed(st["seats"])),
                recovery=dict(reversed(list(st["recovery"].items()))))
CASES += [
    ("recovery", "0.5.1: h3 recovers to a3, which sorts before h1; the bundle presents its holders sorted (a3 h1 h2), not "
                 "in b0's order with a3 in h3's slot: the same holders, so it concludes, and h3 is replaced",
     [B0, RECZ], (), (), RD(anchor="b0", acks=("rc",)), {"concluded": {"rc": T}, "holders": {"a3", "h1", "h2"}}),
    ("recovery", "0.5.1: a recovery presenting b0's two seats in the other order (n2 n1) changes no seat: it concludes",
     [B0S, RECS], (), (), RD(anchor="b0", acks=("rc",)), {"concluded": {"rc": T}, "holders": {"h1", "h2", "h3b"}}),
    ("settle", "0.5.1: the bounded settler toward b1 stating b1's holders, seats and recovery commitments in other "
               "orders states nothing of its own: it is bounded, counted over {h3}, and the reader is at b3",
     [B0, SB1S, SB2, SB3, SS0, SETTLE_REORDERED("st", "b1", ("h3",), STSS)], (), (),
     RD(anchor="b0", acks=("s0", "b2", "b3", "st", "b2", "b3")),
     {"concluded": {"st": T}, "heads": ("b3",), "holders": {"h3", "h4", "h5", "h6"}}),
]
CASES += [
    ("settle", "ST1, the stall: a reader that acknowledged s0 first, then b2 and b3, is at b0", STL, (), (),
     RD(anchor="b0", acks=("s0", "b2", "b3")), {"heads": ("b0",), "holders": set(H3)}),
    ("settle", "(1) the bounded settler: h3, the one holder at b0 with a say (h1 and h2 double-signed), settles toward "
               "b1, stating nothing of its own: counted over {h3}, one of one; b1 stands, s0 falls, and the reader's "
               "later acknowledgements of b2 and b3 settle: b3", STL + [SETTLE("st", "b1", ("h3",), STS)], (), (),
     RD(anchor="b0", acks=("s0", "b2", "b3", "st", "b2", "b3")),
     {"concluded": {"st": T}, "heads": ("b3",), "holders": {"h3", "h4", "h5", "h6"}}),
    ("settle", "and acknowledging the settler alone puts the reader at b1 (a settler is no head of its own), and b2 and b3, counted on b1, move it on: b3",
     STL + [SETTLE("st", "b1", ("h3",), STS)], (), (), RD(anchor="b0", acks=("s0", "b2", "b3", "st")),
     {"heads": ("b3",), "holders": {"h3", "h4", "h5", "h6"}}),
    ("settle", "(2) h3 settling toward s0 is allowed: s0 was signed by a strict majority of b0 (h1 and h2 of three), "
               "so the reduced base only chooses which majority-signed bundle stands; the reader is at s0",
     STL + [SETTLE("st", "s0", ("h3",), STS)], (), (), RD(anchor="b0", acks=("s0", "b2", "b3", "st")),
     {"concluded": {"st": T}, "heads": ("s0",), "holders": {"h1", "h2", "X"}}),
    ("settle", "(2') a settler adds nobody (the Constitution's ruling): it states nothing of its own and names which "
               "contested sibling stands, whose added holder X consented by signing s0; by h3 alone (the head's one "
               "holder with a say) toward s0 it settles, without X's statement",
     STL + [SETTLE("st", "s0", ("h3",), STS)], (), (), RD(anchor="b0", acks=("s0", "b2", "b3", "st")),
     {"concluded": {"st": T}, "heads": ("s0",)}),
    ("settle", "(2'') the Constitution's case: b1 adds h4 and h5, signed by them; a settler toward b1 signed by h3, the "
               "head's holder with a say, and not by h4 or h5, settles: b1",
     [B0, bare(nxt("b1", "b0", H5, ("h1", "h2", "h4", "h5"))), SB2, SB3, SS0, SETTLE("st", "b1", ("h3",), STS)], (), (),
     RD(anchor="b0", acks=("s0", "b2", "b3", "st")), {"concluded": {"b1": T, "st": T}, "heads": ("b3",)}),
    ("settle", "(3) a settler by h3 that also seats a holder (h9) states something: counted over the full base, one "
               "of three, it concludes nothing; the reader stays at b0",
     STL + [dict(SETTLE("st", "b1", ("h3",), STS), holders=H5 + ("h9",), recovery={k: "r:" + k for k in H5 + ("h9",)})],
     (), (), RD(anchor="b0", acks=("s0", "b2", "b3", "st")), {"concluded": {"st": Fa}, "heads": ("b0",)}),
    ("settle", "(4) the holders with a say split: of five, h1 h2 h3 double-signed; h4 settles toward b1, h5 toward s0: "
               "each is one of two, neither settles: the reader stays at b0 (an even split settles nothing)",
     [B0_5, SC1, SC0, SETTLE("st", "b1", ("h4",), SC5), SETTLE("su", "s0", ("h5",), SC5)], (), (),
     RD(anchor="b0", acks=("s0", "b1", "st", "su")), {"concluded": {"st": Fa, "su": Fa}, "heads": ("b0",)}),
    ("settle", "and both together (h4 and h5 toward b1) settle it: b1", [B0_5, SC1, SC0, SETTLE("st", "b1", ("h4", "h5"), SC5)],
     (), (), RD(anchor="b0", acks=("s0", "b1", "st")), {"concluded": {"st": T}, "heads": ("b1",)}),
    ("settle", "settler equivocation (rule 6 read over settlers), the two-holder world: h4 signs settlers toward b1 "
               "and toward s0; it has no say in settling b0 (both its settler signatures count for nothing), and h5, "
               "who signed toward b1, decides alone: b1",
     [B0_5, SC1, SC0, SETTLE("st", "b1", ("h4", "h5"), SC5), SETTLE("su", "s0", ("h4",), SC5)], (), (),
     RD(anchor="b0", acks=("s0", "b1", "st", "su")), {"concluded": {"st": T, "su": Fa}, "heads": ("b1",)}),
    ("settle", "and where h5 signed neither, nothing settles: the reader stays at b0",
     [B0_5, SC1, SC0, SETTLE("st", "b1", ("h4",), SC5), SETTLE("su", "s0", ("h4",), SC5)], (), (),
     RD(anchor="b0", acks=("s0", "b1", "st", "su")), {"concluded": {"st": Fa, "su": Fa}, "heads": ("b0",)}),
    ("settle", "the lone-holder world: h3, the one holder with a say, settles toward b1 and toward s0: it has no say, "
               "the base is empty, and nothing settles (a stall)",
     STL + [SETTLE("st", "b1", ("h3",), STS), SETTLE("su", "s0", ("h3",), STS)], (), (),
     RD(anchor="b0", acks=("s0", "b2", "b3", "st", "su")), {"concluded": {"st": Fa, "su": Fa}, "heads": ("b0",)}),
    ("settle", "R6 a settle adds nothing: h2 and h3 self-revoked leave b0 a base of one (h1) of three seats; sibling d "
               "(by h1 and Y) met only a bare majority on one voice, fails the floor and concludes nothing, so it is "
               "no candidate: h1's settler toward d (a rival s0 by the revoked h2 and X) concludes nothing and d does not stand",
     [B0, nxt("d", "b0", H3 + ("Y",), ("h1", "Y")), nxt("s0", "b0", ("h1", "h2", "X"), ("h2", "X")),
      SETTLE("st", "d", ("h1",), {"d": nxt("d", "b0", H3 + ("Y",), ("h1", "Y")),
                                  "s0": nxt("s0", "b0", ("h1", "h2", "X"), ("h2", "X"))})],
     (RV("h2"), RV("h3")), (), RD(anchor="b0", acks=("d", "s0", "st")),
     {"concluded": {"d": Fa, "s0": Fa, "st": Fa}, "heads": ("b0",)}),
    ("settle", "a dummy target: a settler toward d, a sibling at b0 that did not conclude on its own count (h3 alone, "
               "one of three), concludes nothing, and the head is not wiped: the reader stays at b0",
     STL + [nxt("d", "b0", ("h3", "Y"), ("h3",)), SETTLE("st", "d", ("h3",), dict(STS, d=nxt("d", "b0", ("h3", "Y"), ("h3",))))],
     (), (), RD(anchor="b0", acks=("s0", "b2", "b3", "st")), {"concluded": {"st": Fa}, "heads": ("b0",)}),
    ("settle", "and a target no rival contests (b1 with no s0): concludes nothing, the reader is at b3 by its own acks",
     [B0, SB1, SB2, SB3, SETTLE("st", "b1", ("h3",), {"b1": SB1})], (), (), RD(anchor="b0", acks=("b2", "b3", "st")),
     {"concluded": {"st": Fa}, "heads": ("b3",)}),
    ("settle", "one base per head: h1 and h2 settle toward s0 naming only s0 (and so no double signing in what it "
               "names); the double signers at b0 are read over every successor there, so it is none of one; h3's settler "
               "toward b1 decides, whatever order the two are read in: b1",
     STL + [SETTLE("sz", "s0", ("h1", "h2"), {"s0": SS0}), SETTLE("st", "b1", ("h3",), STS)], (), (),
     RD(anchor="b0", acks=("s0", "b2", "b3", "sz", "st")), {"concluded": {"sz": Fa, "st": T}, "heads": ("b3",)}),
    ("settle", "JR0: h1 and h2 double-signed at b0 (b1 keeps all and adds h4; s0 cuts h3); h3 settles toward b1: b1",
     [B0, JB1, JS0, JB2, SETTLE("st", "b1", ("h3",), {"b1": JB1, "s0": JS0})], (), (), RD(anchor="b0", acks=("s0", "b1", "st")),
     {"concluded": {"st": T}, "heads": ("b2",), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("settle", "JR1: a recovery of h3's seat at b0 (by r:h3) neither shrinks nor inflates the settler's base: it is "
               "behind b1, which h3 signed (recovery_behind_head), concludes nothing, and h3's settler stands: b1",
     [B0, JB1, JS0, JB2, JRC, SETTLE("st", "b1", ("h3",), {"b1": JB1, "s0": JS0})], (), (),
     RD(anchor="b0", acks=("s0", "b1", "st")), {"concluded": {"rc": Fa, "st": T}, "heads": ("b2",)}),
    ("settle", "JR1b: the reader that acknowledged b2 first is at b2",
     [B0, JB1, JS0, JB2, JRC, SETTLE("st", "b1", ("h3",), {"b1": JB1, "s0": JS0})], (), (), RD(anchor="b0", acks=("b2",)),
     {"heads": ("b2",), "holders": set(H5)}),
    ("settle", "a late settler cannot overturn a reader settled past the contest: a reader at b4 (its line holds t1 "
               "void) receives a settler at b1 toward t1, by three of the four with a say there: the sibling it names is "
               "one the reader's line holds void, so its line closes the settler: b4",
     RLL + [RLS], (), (), RD(anchor="b0", acks=("b2", "b3", "b4")),
     {"concluded": {"lt": T}, "heads": ("b4",), "holders": {"h3", "h4", "h5", "h6", "h7", "h8", "h9"}}),
    ("settle", "the same in the stall world: a reader settled at b3 (b2 first: s0 behind its line) and a late settler "
               "by h3 toward s0: b3, not s0", STL + [SETTLE("st", "s0", ("h3",), STS)], (), (),
     RD(anchor="b0", acks=("b2", "b3", "st")), {"concluded": {"st": T}, "heads": ("b3",)}),
    ("settle", "and the reader acknowledging the settler later changes nothing: b4",
     RLL + [RLS], (), (), RD(anchor="b0", acks=("b2", "b3", "b4", "lt")), {"heads": ("b4",)}),
    ("settle", "the same settler for a stalled reader (one device at b4, the other at t1, concurrent: at b1) decides: "
               "t1 stands", RLL + [RLS], (), (), RD(anchor="b0", acks=("b2", "b3", "b4", "t1", "lt"),
                                                   after=((), (0,), (1,), (), (0, 1, 2, 3))),
     {"heads": ("t1",)}),
    ("settle", "and before it, that reader is at b1", RLL, (), (), RD(anchor="b0", acks=("b2", "b3", "b4", "t1"),
                                                                     after=((), (0,), (1,), ())), {"heads": ("b1",)}),
    ("settle", "(5) EDGE (stated): every holder double-signed (h1 h2 h3 on a1 and a0): the base is empty, nothing "
               "settles, and the reader re-roots", [B0, SA1, SA0, SETTLE("st", "b1", ("h1", "h2", "h3"), SA)], (), (),
     RD(anchor="b0", acks=("s0", "b1", "st")), {"concluded": {"st": Fa}, "heads": ("b0",)}),
    ("settle", "EDGE (the halt residual, stated): holders a later line removed can halt a reader that has not yet "
               "settled onto that line: h1, removed at b2, halts a reader at b1, where b2 is not held; where b2 is "
               "held it moves a reader with no acknowledgement (CC 3.2 T6), and for it h1 does not halt",
     RL[:2], (), (HALT("hx", "h1"),), ANC, {"halt": {"hx": (True, None)}}),
    ("settle", "and the same rows with b2 held: a reader with no acknowledgement is at b2, and h1 does not halt it",
     RL, (), (HALT("hx", "h1"),), ANC, {"halt": {"hx": (False, "halt_signer_not_in_force")}}),
    ("settle", "and for a reader settled at b2: halt_signer_not_in_force", RL, (), (HALT("hx", "h1"),),
     RD(anchor="b0", acks=("b2",)), {"halt": {"hx": (False, "halt_signer_not_in_force")}}),
]


# the third attack (dp.py): a sibling chain t1, t at b1 by h1, h2 (removed at b2) and the double-signing h3
DB1 = nxt("b1", "b0", H5, ("h1", "h2"))
DB2 = nxt("b2", "b1", ("h3", "h4", "h5"), ("h3", "h4", "h5"), version=2)
DT1 = nxt("t1", "b1", ("h1", "h2", "h3", "X"), ("h1", "h2", "h3"), version=2)
DT = nxt("t", "t1", ("h1", "h2", "h3", "X"), ("h1", "h2", "h3"), version=3)
DB3 = nxt("b3", "b2", ("h3", "h4", "h5", "h6"), ("h4", "h5", "h3"), version=3)
DL = [B0, DB1, DB2, DT1, DT]
DS = nxt("s", "b1", ("h3", "h4", "h5"), ("h3", "h4", "h5"), version=2, names=("b2", "t1"))   # rule 3: names both
CLST = SETTLE("sT", "t1", ("h1", "h2", "h4"), {"b2": DB2, "t1": DT1}, head="b1")
CLS0 = nxt("s0", "b0", ("h1", "h2", "X"), ("h1", "h2"))
CLS0T = SETTLE("s0t", "s0", ("h3",), {"b1": DB1, "s0": CLS0})
CLS0B = SETTLE("s0b", "b1", ("h3",), {"b1": DB1, "s0": CLS0})
CASES += [
    ("rules", "DP0: a reader that acknowledged b2: h3 signed b2 (cutting h1 h2) and t1 (keeping them) at b1: no say on "
              "either (rule 6), and b2 and t1 are two of b1's five: neither counts; the reader is at b1", DL, (), (),
     RD(anchor="b0", acks=("b2",)), {"heads": ("b1",), "holders": set(H5)}),
    ("rules", "DP1: acknowledging b2, then t: ack(b2) settles over its own past (no t1 there); ack(t) does not (over "
              "its past, holding b2 and t1, they are rule-6 contested and t falls): b2 and t1 contest in what is "
              "held, and the reader is at b1", DL, (), (), RD(anchor="b0", acks=("b2", "t")),
     {"heads": ("b1",), "holders": set(H5)}),
    ("rules", "DP2, EDGE (the stated residual, a newcomer): a new reader's ack(t) has no b2 in its past, so t counts "
              "there and settles; b2 is behind its line", DL, (), (), RD(anchor="b0", acks=("t",)), {"heads": ("t",)}),
    ("rules", "DP3: acknowledging b2, b3, then t: ack(b3) settles over its own past (b2 and b3, no t1); t1 is then "
              "behind the line, and t with it: the reader is at b3", DL + [DB3], (), (),
     RD(anchor="b0", acks=("b2", "b3", "t")), {"heads": ("b3",), "holders": {"h3", "h4", "h5", "h6"}}),
    ("rules", "two devices, the attacker chain concurrent with the honest line: one device acks b2 then b3, the other "
              "t (t1, t by h1 h2 and the double-signing h3); neither row closes the line the other settled onto (t1 for "
              "t, b2 for b3), so over what the reader holds b2 and t1 contest (rule 6): the reader is at b1, and X is "
              "not in force", DL + [DB3], (), (), RD(anchor="b0", acks=("b2", "b3", "t"), after=((), (0,), ())),
     {"heads": ("b1",), "holders": set(H5)}),
    ("rules", "CD1 EDGE (the fork-point residual, r81): one device at b3, the other concurrently at t: at b1", DL + [DB3],
     (), (), RD(anchor="b0", acks=("b2", "b3", "t"), after=((), (0,), ())), {"heads": ("b1",), "holders": set(H5)}),
    ("rules", "CD2 EDGE: the other device acks t1 and t in two rows: at b1", DL + [DB3], (), (),
     RD(anchor="b0", acks=("b2", "b3", "t1", "t"), after=((), (0,), (), (2,))), {"heads": ("b1",), "holders": set(H5)}),
    ("rules", "CD3 EDGE (the newcomer residual): a new reader whose only device acks t is at t", DL + [DB3], (), (),
     RD(anchor="b0", acks=("t",)), {"heads": ("t",), "holders": {"h1", "h2", "h3", "X"}}),
    ("rules", "CD4 EDGE: at a fork point the honest line's removals are not yet in force, so the holders it removed "
              "keep a say there: at b1 those with a say are h1 h2 h4 h5 (h3 double-signed); h4 and h5's settler "
              "toward b2 is two of four: refused, and the reader stays at b1",
     DL + [DB3, SETTLE("sb", "b2", ("h4", "h5"), {"b2": DB2, "t1": DT1}, head="b1")], (), (),
     RD(anchor="b0", acks=("b2", "b3", "t", "sb"), after=((), (0,), (), (0, 1, 2))),
     {"concluded": {"sb": Fa}, "heads": ("b1",), "holders": set(H5)}),
    ("rules", "CD5 EDGE: h1 and h2 (removed at b2, a say at b1) settle toward t1: two of four, refused: b1",
     DL + [DB3, SETTLE("st", "t1", ("h1", "h2"), {"b2": DB2, "t1": DT1}, head="b1")], (), (),
     RD(anchor="b0", acks=("b2", "b3", "t", "st"), after=((), (0,), (), (0, 1, 2))),
     {"concluded": {"st": Fa}, "heads": ("b1",), "holders": set(H5)}),
    ("rules", "CD6 EDGE: both settlers: a split among those with a say, the reader held at b1, where it reads h1 and "
              "h2 as holders (they can halt it); the exit is re-rooting, or one of them signing the honest settler",
     DL + [DB3, SETTLE("sb", "b2", ("h4", "h5"), {"b2": DB2, "t1": DT1}, head="b1"),
           SETTLE("st", "t1", ("h1", "h2"), {"b2": DB2, "t1": DT1}, head="b1")], (), (HALT("hx", "h1"),),
     RD(anchor="b0", acks=("b2", "b3", "t", "sb", "st"), after=((), (0,), (), (0, 1, 2), (0, 1, 2, 3))),
     {"concluded": {"sb": Fa, "st": Fa}, "heads": ("b1",), "halt": {"hx": (True, None)}}),
    ("rules", "and the exit: h1 signs the honest settler too (h1 h4 h5, three of four): b2 stands, t1 and t fall, and "
              "the reader is at b3, which its first device settled onto (a settler is closed by no line: it states "
              "nothing and decides its head)",
     DL + [DB3, SETTLE("sb", "b2", ("h1", "h4", "h5"), {"b2": DB2, "t1": DT1}, head="b1")], (), (),
     RD(anchor="b0", acks=("b2", "b3", "t", "sb"), after=((), (0,), (), (0, 1, 2))),
     {"concluded": {"sb": T}, "heads": ("b3",), "holders": {"h3", "h4", "h5", "h6"}}),
    ("rules", "CL0 (r82): sT, a settler at b1 toward t1 by h1 h2 (removed at b2) and a turned h4, three of the four "
              "with a say: a reader at b3 that then acknowledges it stays at b3 (its line holds t1 void)",
     DL + [DB3, CLST], (), (), RD(anchor="b0", acks=("b2", "b3", "sT")), {"concluded": {"sT": T}, "heads": ("b3",)}),
    ("rules", "CL1: a reader that acknowledged b2 only, then sT: b2 settled over a past without t1, so its line holds "
              "nothing of t1 void, and sT decides: t1", DL + [DB3, CLST], (), (), RD(anchor="b0", acks=("b2", "sT")),
     {"heads": ("t",), "holders": {"h1", "h2", "h3", "X"}}),
    ("rules", "CL1b: the same reader before acknowledging sT is at t as well: sT is held and counted, and it names t1, "
              "so t1 stands and t, counted on it, moves the reader (CC 3.2 T6, no acknowledgement needed)", DL + [DB3, CLST], (), (),
     RD(anchor="b0", acks=("b2",)), {"heads": ("t",)}),
    ("rules", "CL2: a new reader acknowledging sT only: t1, and t counted on it", DL + [DB3, CLST], (), (),
     RD(anchor="b0", acks=("sT",)), {"heads": ("t",)}),
    ("rules", "CL3: one device at b3, the other concurrently acknowledging sT: b3", DL + [DB3, CLST], (), (),
     RD(anchor="b0", acks=("b2", "b3", "sT"), after=((), (0,), ())), {"heads": ("b3",)}),
    ("rules", "CL3b: the same rows, sT's device first: b3", DL + [DB3, CLST], (), (),
     RD(anchor="b0", acks=("sT", "b2", "b3"), after=((), (), (1,))), {"heads": ("b3",)}),
    ("rules", "CL4 EDGE (the settler's protection is per device, not per person): one device at b3, the other "
              "concurrently at t and then sT: the person is stalled at b1, and the say-majority there decides it the "
              "other way, overturning the settled device: t", DL + [DB3, CLST], (), (),
     RD(anchor="b0", acks=("b2", "b3", "t", "sT"), after=((), (0,), (), (2,))),
     {"heads": ("t",), "holders": {"h1", "h2", "h3", "X"}}),
    ("rules", "CL5: s0 at b0 and h3's settler toward it; a reader at b3 (its line holds s0 void): b3",
     DL + [DB3, CLS0, CLS0T], (), (), RD(anchor="b0", acks=("b2", "b3", "s0t")), {"void": {"s0"}, "heads": ("b3",)}),
    ("rules", "CL5b: the same for a reader that acknowledged b2 only: b1", DL + [DB3, CLS0, CLS0T], (), (),
     RD(anchor="b0", acks=("b2", "s0t")), {"heads": ("b1",)}),
    ("rules", "CL6: chained settlers, b0 toward b1 and b1 toward t1, the reader acknowledging s0, b2, both: t1, and t "
              "counted on it",
     DL + [DB3, CLS0, CLS0B, CLST], (), (), RD(anchor="b0", acks=("s0", "b2", "s0b", "sT")), {"heads": ("t",)}),
    ("rules", "order case (1): the honest line advanced first (b3), a reader at b3: t1 is behind its line, and b2 and b3 "
              "stand", [B0, DB1, DB2, DB3, DT1], (), (), RD(anchor="b0", acks=("b3",)), {"heads": ("b3",)}),
    ("rules", "order case (2): a reader that acknowledged only b2, holding t1 and b3: t1 contests b2 (rule 6), and b3 "
              "is built on it: at b1, in any arrival order", [B0, DB1, DB2, DB3, DT1], (), (), RD(anchor="b0", acks=("b2",)),
     {"heads": ("b1",)}),
    ("rules", "and its own acknowledgement of b3 settles it (the store acknowledges the newest head it holds)",
     [B0, DB1, DB2, DB3, DT1], (), (), RD(anchor="b0", acks=("b2", "b3")), {"heads": ("b3",)}),
    ("rules", "rule 3: a bundle at b1 naming both b2 and t1 is counted over b1's five, and h3, a double signer at b1, "
              "has no say in it (rule 6 reaches every count at that head): h4 and h5 are two of five, and the reader "
              "stays at b1", DL + [DS], (), (), RD(anchor="b0", acks=("s",)),
     {"concluded": {"s": T}, "heads": ("b1",), "holders": set(H5)}),
    ("rules", "and one that counts without the double signer decides: h1, h4 and h5 of b1's five (the residual's way "
              "out)", DL + [nxt("s", "b1", ("h1", "h4", "h5"), ("h1", "h4", "h5"), version=2, names=("b2", "t1"))], (), (),
     RD(anchor="b0", acks=("s",)), {"heads": ("s",), "holders": {"h1", "h4", "h5"}}),
    ("rules", "and no mark is carried forward: the settler s (by h1, h4 and h5 of b1's five) keeps h3 (h1 h3 h4 h5); h3 "
              "double-signed at b1, which the reader still holds, not at s: h3, h4 and h5 on s are three of four, and "
              "it resolves", DL + [nxt("s", "b1", ("h1", "h3", "h4", "h5"), ("h1", "h4", "h5"), version=2, names=("b2", "t1"))],
     (), (GR("gs", "s", "uX", "room", ("h3", "h4", "h5")),), RD(anchor="b0", acks=("s",)),
     {"heads": ("s",), "grant": {"gs": (True, None)}}),
    ("rules", "the exclusion is at that head only: h3 double-signed at b1, not at b3; a reader at b3 (h3 h4 h5 h6) "
              "counts h3's voice as any holder's: h3, h4 and h5 on b3 are three of four, and it resolves",
     DL + [DB3], (), (GR("g3", "b3", "uX", "room", ("h3", "h4", "h5")),), RD(anchor="b0", acks=("b2", "b3", "t")),
     {"heads": ("b3",), "grant": {"g3": (True, None)}}),
    ("rules", "DP5, the control: h1 and h2 alone at b1 are two of five: t1 concludes nothing",
     [B0, DB1, DB2, nxt("t1", "b1", ("h1", "h2", "X"), ("h1", "h2"), version=2)], (), (), RD(anchor="b0", acks=("b2",)),
     {"concluded": {"t1": Fa}, "heads": ("b2",)}),
    ("rules", "the residual, stated: a five-holder roster split two against two: the swing holder decides, and if it "
              "has gone over, a majority of the holders at b1 is against the honest two; nothing in rows can do better "
              "(h3 signs t1 alone with h1 and h2: t1 counts, three of five)",
     [B0, DB1, DT1], (), (), RD(anchor="b0", acks=("t1",)), {"heads": ("t1",)}),
]


# ---- stalled recovery, judged against the root (seat.recovery_verdict) ------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "causal_kernel"))
import seat as ST  # noqa: E402
import check_acts as AC  # noqa: E402
CK = ST.CK
GI, W3 = AC.GI, AC.W3                     # f1 f2 f3 found an infrastructure room under quorum:2/3; f3 leaves: stalled
RCV = lambda **kw: dict(AC.RECOVER(heads=("g",), cites=("w3",)), **kw)          # f4 widens itself, naming grant B1
STALLED = [GI, W3]
GOK = GR("B1", "b0", "f4", "g", ("h1", "h2"))
ROOT_ROWS = [B0]
# (name, room rows, root bundles, grants, reader, recovery concludes, reason, f4 a founder)
RECOVERY = [
    ("stalled, a grant on the bundle in force counted by h1 and h2 of three, scope this room, a user key, signed by "
     "it: the recovery concludes, and f4 is a founder", STALLED + [RCV()], ROOT_ROWS, (GOK,), ANC, True, None, True),
    ("no trust root read: undecided, and it concludes nothing", STALLED + [RCV()], None, (), None, False,
     "stalled_recovery_needs_bundle", False),
    ("live (no founder left): no recovery", [GI, RCV(names=("g",))], ROOT_ROWS, (GOK,), ANC, False, "not_stalled", False),
    ("stalled is read over the founders, whatever scope the widening states: live, counted `member`",
     [GI, RCV(names=("g",), counted="member")], ROOT_ROWS, (GOK,), ANC, False, "not_stalled", False),
    ("the grant names another room", STALLED + [RCV()], ROOT_ROWS, (dict(GOK, scope="other"),), ANC, False,
     "grant_scope_not_this_room", False),
    ("the grant names a node key", STALLED + [RCV()], ROOT_ROWS, (dict(GOK, identity=("user", "node")),), ANC, False,
     "grant_identity_not_user", False),
    ("the widening is signed by another key than the grant names", STALLED + [RCV()], ROOT_ROWS, (dict(GOK, to="f5"),),
     ANC, False, "not_signed_by_named_key", False),
    ("the grant's count is short: h1 alone of three", STALLED + [RCV()], ROOT_ROWS, (dict(GOK, signers=("h1",)),), ANC,
     False, "grant_count_short", False),
    ("the grant names b0, and this node's bundle in force is b1 (h1..h4): h1 and h2 are two of four, the grant lapses",
     STALLED + [RCV()], LIN[:2], (GOK,), RD(anchor="b0", acks=("b1",)), False, "grant_voices_not_in_force", False),
    ("the same with b2 held: b2 (h1 h2 h4) is a counted successor and moves the reader, h1 and h2 are two of three",
     STALLED + [RCV()], LIN, (GOK,), RD(anchor="b0", acks=("b1",)), True, None, True),
    ("a grant by h1, h2 and h3 is three of four there, and the charter carries the duty: it resolves",
     STALLED + [RCV()], LIN, (dict(GOK, signers=("h1", "h2", "h3")),), RD(anchor="b0", acks=("b1",)), True, None, True),
    ("the same where b1's charter drops the duty", STALLED + [RCV()], [B0, dict(LIN[1], charter=C2)],
     (dict(GOK, signers=("h1", "h2", "h3")),), RD(anchor="b0", acks=("b1",)), False, "grant_scope_not_in_force", False),
    ("G4: a grant by removed holders h1 and h2 naming b0, the reader at b2: no voices in force, refused",
     STALLED + [RCV()], RL, (GOK,), RD(anchor="b0", acks=("b2",)), False, "grant_voices_not_in_force", False),
    ("the reader's anchor names no first bundle", STALLED + [RCV()], ROOT_ROWS, (GOK,), RD(anchor="zz"), False,
     "genesis_bundle_not_anchored", False),
    ("two tips: a grant on s1 by h1, h2 and h4, signers who hold only s1: three of s1's four",
     STALLED + [RCV()], FORK,
     (GR("B1", "s1", "f4", "g", ("h1", "h2", "h4")),), RD(anchor="b0", acks=("s1", "s2")), True, None, True),
    ("the same by h1 and h2 alone: two of four, short", STALLED + [RCV()], FORK, (GR("B1", "s1", "f4", "g", ("h1", "h2")),),
     RD(anchor="b0", acks=("s1", "s2")), False, "grant_count_short", False),
    ("charters differ, both carrying the duty: h1, h2 and h4 on s1 resolve", STALLED + [RCV()], FORKC,
     (GR("B1", "s1", "f4", "g", ("h1", "h2", "h4")),), RD(anchor="b0", acks=("s1", "s2")), True, None, True),
    ("one founder seat and nothing else: a widening that also changes the protocol", STALLED + [RCV(consensus_protocol="quorum:2/3")],
     ROOT_ROWS, (GOK,), ANC, False, "recovery_changes_more", False),
]
RECOVERY_PLANTS = ("recovery_inforce_unread", "recovery_scope_unread", "recovery_identity_unread", "recovery_signer_unread",
                   "recovery_stalled_unread", "recovery_more_unread")


# review-53's r116 (atk_r116.py): the owner map is read only from CONCLUDED recoveries and from CONCLUDED rotations the
# old key signs, over a bundle's own past while it is counted. A row that concludes nothing merges no keys, so a junk
# rotation or recovery cannot make h1 speak for h2 and capture h2's seat. (K1 and the junk rows are left bare.)
EVIL = {"h1": "r:h1", "h2": "r:evil", "h3": "r:h3"}
K1 = bare(nxt("b1", "b0", H3, ("h1", "h3"), recovery=EVIL))
KJK = bare(nxt("jk", "b0", H3, ("x9",), rotates=("h2", "h1")))
KRV = nxt("rv", "b1", ("h1", "h2e", "h3"), ("r:evil",), version=2, recovers=("h2", "h2e"),
          recovery={"h1": "r:h1", "h2e": "r:h2e", "h3": "r:h3"})
KJR = bare(nxt("jr", "b0", H3, ("x9",), recovers=("h2", "h1"), recovery={"h1": "r:h1", "h2": "r:h2", "h3": "r:h3"}))
CASES += [
    ("owner", "K1: h1 and h3 re-commit h2's recovery to r:evil without h2: it concludes nothing (h2 signs a change of its "
              "own commitment)", [B0, K1], (), (), RD(anchor="b0", acks=("b1",)),
     {"concluded": {"b1": Fa}, "heads": ("b0",)}),
    ("owner", "K2: a junk bundle by x9 declaring rotates (h2 to h1) concludes nothing and merges no keys: K1 still "
              "concludes nothing", [B0, KJK, K1], (), (), RD(anchor="b0", acks=("b1",)),
     {"concluded": {"jk": Fa, "b1": Fa}, "heads": ("b0",)}),
    ("owner", "K2': then the attacker's recovery of h2's seat under r:evil, on b1: nothing concludes, h2's seat is not "
              "captured", [B0, KJK, K1, KRV], (), (), RD(anchor="b0", acks=("b1", "rv")),
     {"concluded": {"jk": Fa, "b1": Fa, "rv": Fa}, "heads": ("b0",), "holders": set(H3)}),
    ("owner", "K2'': the control without the junk bundle: the same answers", [B0, K1, KRV], (), (),
     RD(anchor="b0", acks=("b1", "rv")), {"concluded": {"b1": Fa, "rv": Fa}, "heads": ("b0",), "holders": set(H3)}),
    ("owner", "K4: a junk recovery row by x9 (recovers h2 to h1) concludes nothing and merges no keys: K1 still "
              "concludes nothing", [B0, KJR, K1], (), (), RD(anchor="b0", acks=("b1",)),
     {"concluded": {"jr": Fa, "b1": Fa}, "heads": ("b0",)}),
    ("owner", "K5: a majority's concluded removal of h2 declaring rotates (h2 to h1) without h2's statement leaves no "
              "key: h2 stays re-seatable, and b2 seating it again (h2 signing) counts",
     [B0, nxt("b1", "b0", ("h1", "h3"), ("h1", "h3"), rotates=("h2", "h1")),
      nxt("b2", "b1", H3, ("h1", "h2", "h3"), version=2)], (), (), ANC,
     {"concluded": {"b1": T, "b2": T}, "refusal": {"b2": None}}),
    # 0.6 (Verify's port): a bundle may rotate several holders (CC 2.6.1.11 "Which key a later bundle seats": a later
    # bundle may seat a holder at a new key where that holder's statement under its current key counts in it, said of
    # each holder), and each pair is read alone
    ("owner", "a bundle rotating two holders leaves both old keys: b1 rotates h2 to h2x and h3 to h3x (each old key "
              "signs), and b3 seating h3 again is Invalid, holder_key_retired",
     [B0, nxt("b1", "b0", ("h1", "h2x", "h3x"), ("h1", "h2", "h3"),
              recovery={"h1": "r:h1", "h2x": "r:h2x", "h3x": "r:h3x"}, rotates=(("h2", "h2x"), ("h3", "h3x"))),
      nxt("b3", "b1", ("h1", "h2x", "h3x", "h3"), ("h1", "h2x"), version=2,
          recovery={"h1": "r:h1", "h2x": "r:h2x", "h3x": "r:h3x", "h3": "r:h3y"})], (), (), ANC,
     {"concluded": {"b1": T}, "refusal": {"b3": ("genesis_bundle_malformed", "holder_key_retired")}}),
    ("owner", "one well-formed pair and one malformed: b1 rotates h2 to h2x and declares h3 to h1 (h1 is another "
              "holder's key a predecessor seats: a removal of h3, no rotation); h2 is left (b4 seating it is Invalid) "
              "and h3 is not (b3 seating it again counts)",
     [B0, nxt("b1", "b0", ("h1", "h2x"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h2x": "r:h2x"},
              rotates=(("h2", "h2x"), ("h3", "h1"))),
      nxt("b3", "b1", ("h1", "h2x", "h3"), ("h1", "h2x"), version=2,
          recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3y"}),
      nxt("b4", "b1", ("h1", "h2x", "h2"), ("h1", "h2x"), version=2,
          recovery={"h1": "r:h1", "h2x": "r:h2x", "h2": "r:h2y"})], (), (), ANC,
     {"concluded": {"b1": T, "b3": T}, "refusal": {"b3": None, "b4": ("genesis_bundle_malformed", "holder_key_retired")}}),
    ("owner", "and a concluded rotation the old key signs does make one holder: b1 rotates h2 to h2x (h1, h2 and h3 "
              "sign), and h2x signs b2 changing its own commitment as h2's successor",
     [B0, nxt("b1", "b0", ("h1", "h2x", "h3"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"},
              rotates=("h2", "h2x")),
      bare(nxt("b2", "b1", ("h1", "h2x", "h3"), ("h1", "h2x"), version=2,
               recovery={"h1": "r:h1", "h2x": "r:h2y", "h3": "r:h3"}))], (), (), ANC,
     {"concluded": {"b1": T, "b2": T}}),
]


# 0.5.2 (CIRISKernel#63): the fold is over holders BY IDENTITY, and a signed rotation of a holder's key is no removal
# of that holder. ROT rotates h2 to h2x on b0 (h2 and h3 sign; the old key's statement is the holder's consent); SIB
# is a sibling at b0 keeping h2 under its old key and adding the seat n2 (h1 and h3 sign); SIBC the same under another
# charter. In 0.5.1 ROT removed h2 by key, SIB kept it, rule 6 took h3 (it signed both) and the reader stayed at b0,
# where a halt under h2x was not in force.
R3X = {"h1": "r:h1", "h2x": "r:h2x", "h3": "r:h3"}
ROT = nxt("r", "b0", ("h1", "h2x", "h3"), ("h2", "h3"), recovery=R3X, rotates=("h2", "h2x"))
SIB = nxt("s", "b0", H3, ("h1", "h3"), seats=("n1", "n2"))
SIBC = dict(SIB, charter=C1)
RHALTS = (HALT("hn", "h2x"), HALT("ho", "h2"), HALT("hz", "x"))
RG = (GR("g", "b0", "uX", "room", ("h1", "h3")),)
BOTH = RD(anchor="b0", acks=("r", "s"))
CASES += [
    ("identity", "a rotation beside an open sibling is no removal: the reader holding both is at r and s; h2 is in force "
                 "under both keys (h2x, the key r seats it at; h2, the key s seats it at), so a halt under either takes "
                 "hold; a grant by h1 and h3 is two of the three HOLDERS in force (not two of four keys)",
     [B0, ROT, SIB], (), RG + RHALTS, BOTH,
     {"heads": ("r", "s"), "holders": {"h1", "h2", "h2x", "h3"}, "seats": {"n1", "n2"},
      "halt": {"hn": (True, None), "ho": (True, None)}, "grant": {"g": (True, None)}}),
    ("identity", "the same, the sibling under another charter: the common holders are by identity, h2 under both keys; "
                 "the seats common by key (n1)", [B0, ROT, SIBC], (), RHALTS, BOTH,
     {"heads": ("r", "s"), "holders": {"h1", "h2", "h2x", "h3"}, "seats": {"n1"},
      "halt": {"hn": (True, None), "ho": (True, None)}}),
    ("identity", "a reader that acknowledged r alone is at r and its sibling s, both tips (CC 3.3.4): both keys halt",
     [B0, ROT, SIB], (), RHALTS, RD(anchor="b0", acks=("r",)),
     {"heads": ("r", "s"), "holders": {"h1", "h2", "h2x", "h3"}, "halt": {"hn": (True, None), "ho": (True, None)}}),
    ("identity", "the rotation joined: j names r and s (h1 and h3, two of each); at j h2 is left and h2x is the holder's "
                 "one key: the new key halts, the old key does not",
     [B0, ROT, SIB, nxt("j", ("r", "s"), ("h1", "h2x", "h3"), ("h1", "h3"), version=2, seats=("n1", "n2"), recovery=R3X)],
     (), RHALTS, RD(anchor="b0", acks=("r", "s", "j")),
     {"concluded": {"j": T}, "heads": ("j",), "holders": {"h1", "h2x", "h3"},
      "halt": {"hn": (True, None), "ho": (False, "halt_signer_not_in_force")}}),
    ("identity", "a REAL removal beside the rotation is still a removal: s2 at b0 removes h2 (h1 and h3), ROT keeps it "
                 "under h2x: a cut; h3 signed both (rule 6) and neither stands without it: the reader is at b0, h2 "
                 "under its old key", [B0, ROT, nxt("s2", "b0", ("h1", "h3"), ("h1", "h3"), recovery={"h1": "r:h1", "h3": "r:h3"})],
     (), RHALTS, RD(anchor="b0", acks=("r", "s2")),
     {"heads": ("b0",), "holders": set(H3), "halt": {"hn": (False, "halt_signer_not_in_force"), "ho": (True, None)}}),
    ("identity", "and a removal on the sibling's own line: s2 on s removes h2 (h1 and h3); r here signed by all three. "
                 "A reader whose two devices acknowledged r and s2 (neither naming the other) is at both tips; the holder "
                 "is out of every count, and the key r rotated it to goes out with it; r is in force and seats h2x, so a halt under h2x "
                 "still fires until a join (ruled 2026-12-27: a holder of any bundle in force fires), and one under h2 does not",
     [B0, dict(ROT, stmts=(("h1", 0), ("h2", 0), ("h3", 0))), SIB, nxt("s2", "s", ("h1", "h3"), ("h1", "h3"), version=2, seats=("n1", "n2"),
                        recovery={"h1": "r:h1", "h3": "r:h3"})],
     (), RHALTS, RD(anchor="b0", acks=("r", "s2"), after=((), ())),
     {"heads": ("r", "s2"), "holders": {"h1", "h3"},
      "halt": {"hn": (True, None), "ho": (False, "halt_signer_not_in_force")}}),
    ("identity", "HOSTILE: a 'rotation' of h2 to x that h2 does not sign (h1, h3 and x) is a removal of h2 and an "
                 "addition of x: beside s it is a cut (h1 and h3 signed both), the reader is at b0, x does not halt",
     [B0, nxt("r", "b0", ("h1", "x", "h3"), ("h1", "h3"), recovery={"h1": "r:h1", "x": "r:x", "h3": "r:h3"},
              rotates=("h2", "x")), SIB],
     (), RHALTS, BOTH,
     {"heads": ("b0",), "holders": set(H3), "halt": {"hz": (False, "halt_signer_not_in_force"), "ho": (True, None)}}),
    ("identity", "HOSTILE: a signed 'rotation' of h2 onto h1, a key b0 already seats (another holder's), is no rotation "
                 "(the shape: the new key no predecessor seats): a removal of h2, links no keys, and beside s it is a "
                 "cut: the reader is at b0 with three holders, where h1 and h3 signed both (rule 6): their grant is no "
                 "voice there",
     [B0, nxt("r", "b0", ("h1", "h3"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h3": "r:h3"}, rotates=("h2", "h1")),
      SIB], (), RG + RHALTS, BOTH,
     {"heads": ("b0",), "holders": set(H3), "grant": {"g": (False, "grant_voices_not_in_force")},
      "halt": {"ho": (True, None)}}),
]
# the Constitution's rulings on the 0.5.2 open questions. (1) Two rotations of one holder's key on siblings (both under
# the old key) are no cut, but the holder signed both: a double signer at b0, no say in any count there until a bundle
# names both tips, and its halt halts under each of its three keys; the join seats one key. (2) The old key revoked
# with no bound: where the rotation is held the holder goes on under the new key; at a reader holding only the
# sibling it leaves the live holders until the join (stalled, never lost).
ALL3 = (("h1", 0), ("h2", 0), ("h3", 0))
R1 = dict(ROT, id="r1", stmts=ALL3)
R2 = nxt("r2", "b0", ("h1", "h2y", "h3"), ("h1", "h2", "h3"), recovery={"h1": "r:h1", "h2y": "r:h2y", "h3": "r:h3"},
         rotates=("h2", "h2y"))
DHALTS = (HALT("hx", "h2x"), HALT("hy", "h2y"), HALT("ho", "h2"))
DG = (GR("g", "b0", "uX", "room", ("h1", "h3")), GR("gx", "b0", "uY", "room", ("h1", "h2")),
      CS("cx", "gx", "h2x"))
TWO = RD(anchor="b0", acks=("r1", "r2"))
CASES += [
    ("identity", "two rotations of h2 on siblings (to h2x on r1, to h2y on r2; h1, h2 and h3 sign each) are no cut: the "
                 "reader holding both is at r1 and r2; h2 double-signed at b0 and has no say there under any key: g by "
                 "h1 and h3 is two of the three holders, gx by h1 and h2 (cosigned by h2x) is one; its halt halts "
                 "under each of its three keys", [B0, R1, R2], (), DG + DHALTS, TWO,
     {"heads": ("r1", "r2"), "holders": {"h1", "h2x", "h2y", "h3"},
      "grant": {"g": (True, None), "gx": (False, "grant_voices_not_in_force")},
      "halt": {"hx": (True, None), "hy": (True, None), "ho": (True, None)}}),
    ("identity", "and the counts at b0 exclude it: r2 by h1 and h2 alone is one voice of three without h2, and falls; "
                 "the reader is at r1", [B0, R1, dict(R2, stmts=(("h1", 0), ("h2", 0)))], (), DHALTS, TWO,
     {"heads": ("r1",), "holders": {"h1", "h2x", "h3"},
      "halt": {"hx": (True, None), "hy": (False, "halt_signer_not_in_force"), "ho": (False, "halt_signer_not_in_force")}}),
    ("identity", "the join of r1 and r2 seats one key (h2x, by h1 and h3): h2 has its say again, and only h2x halts",
     [B0, R1, R2, nxt("j", ("r1", "r2"), ("h1", "h2x", "h3"), ("h1", "h3"), version=2, recovery=R3X)], (),
     DG + DHALTS, RD(anchor="b0", acks=("r1", "r2", "j")),
     {"concluded": {"j": T}, "heads": ("j",), "holders": {"h1", "h2x", "h3"},
      "grant": {"g": (True, None), "gx": (True, None)},
      "halt": {"hx": (True, None), "hy": (False, "halt_signer_not_in_force"), "ho": (False, "halt_signer_not_in_force")}}),
    ("identity", "the remedy for the old key's halt: h2 revoked with no bound; where the rotation is held (the reader at "
                 "r and s) the holder goes on under h2x: h2x halts, h2 does not, and g by h1 and h3 is two of the three "
                 "live holders", [B0, dict(ROT, stmts=ALL3), SIB], (RV("h2"),), RG + RHALTS, BOTH,
     {"heads": ("r", "s"), "halt": {"hn": (True, None), "ho": (False, "halt_signer_not_in_force")},
      "grant": {"g": (True, None)}}),
    ("identity", "and a reader that acknowledged only the sibling is at both tips (a sibling of the acknowledged head is a tip): "
                 "h2 is a live holder under the old key at s, and the new key halts as well",
     [B0, dict(ROT, stmts=ALL3), SIB], (RV("h2"),), RG + RHALTS, RD(anchor="b0", acks=("s",)),
     {"heads": ("r", "s"), "holders": {"h1", "h2", "h2x", "h3"},
      "halt": {"hn": (True, None), "ho": (False, "halt_signer_not_in_force")}, "grant": {"g": (True, None)}}),
]


# ---- a counted successor is in force without an acknowledgement of its own (CC 3.2 T6, "What moves the head": "A
# later bundle moves it, and nothing else does"; CC 2.7.9: "A reader's own acknowledged head closes older heads for
# that reader only"; CC 3.3.4: "A sibling of the acknowledged head is behind no line, and the two wait as tips").
# Today's mesh shape: v1 (holders h1 h2 h3, seat S1), v2 on v1 (same holders and charter, seats S1 S2 S3, by h1 h2).
V1 = B("v1", F, 0, H3, seats=("S1",))
V2 = nxt("v2", "v1", H3, ("h1", "h2"), version=1, seats=("S1", "S2", "S3"))
V2ONE = nxt("v2", "v1", H3, ("h1",), version=1, seats=("S1", "S2", "S3"))
XB = nxt("x", "b0", H3 + ("h6",), ("h2", "h3"))             # a fork off b0, behind a reader that acknowledged b2
CASES += [
    ("moves", "the mesh shape: a reader anchored at v1 with v2 counted and held is at v2, and its seats",
     [V1, V2], (), (), RD(anchor="v1"), {"heads": ("v2",), "holders": set(H3), "seats": {"S1", "S2", "S3"}}),
    ("moves", "a reader that acknowledged v1 is at v2 all the same", [V1, V2], (), (), RD(anchor="v1", acks=("v1",)),
     {"heads": ("v2",), "seats": {"S1", "S2", "S3"}}),
    ("moves", "v2 with one statement of three is not counted: the reader stays at v1", [V1, V2ONE], (), (),
     RD(anchor="v1"), {"concluded": {"v2": Fa}, "heads": ("v1",), "seats": {"S1"}}),
    ("moves", "v2 held without v1 is not placed: the reader is not anchored", [V2], (), (), RD(anchor="v1"),
     {"heads": None}),
    ("moves", "two counted successors of one bundle, no acknowledgement: both are tips", FORK, (), (), RD(anchor="b0"),
     {"heads": ("s1", "s2"), "holders": {"h1", "h2", "h3", "h4", "h5"}}),
    ("moves", "a sibling of the acknowledged head is a tip, not nothing: s2 beside s1", FORK, (), (),
     RD(anchor="b0", acks=("s1",)), {"heads": ("s1", "s2")}),
    ("moves", "and a sibling held by a reader with no acknowledgement: tips", FORK, (), (), RD(anchor="b0"),
     {"heads": ("s1", "s2")}),
    ("moves", "a fork off b0 is behind a reader that acknowledged b2 (b1 is its line's predecessor): nothing moves",
     LIN + [XB], (), (), RD(anchor="b0", acks=("b2",)), {"concluded": {"x": T}, "heads": ("b2",)}),
    ("moves", "the same fork read by a reader with no acknowledgement: x is counted on b0 beside b1, and b2 on b1: "
              "tips x and b2", LIN + [XB], (), (), RD(anchor="b0"), {"heads": ("b2", "x")}),
    ("moves", "a bundle in the acknowledged head's past moves nothing: b1 is behind b2", LIN, (), (),
     RD(anchor="b0", acks=("b2",)), {"heads": ("b2",)}),
]

# ---- a recovery beside another successor (CIRISKernel#183; ROOT_RECOVERY.md sections 1 and 2) ----------------------
# rc is REC (h3 -> h3b by r:h3). am is the sibling: it adds h4 and keeps h3. AMDC changes the charter (the regimes
# differ); AMS keeps the charter (the tips fold); the "3" forms have h3 sign am too.
RDR = RD(anchor="b0", acks=("rc", "am"))
AMDC2 = nxt("am2", "b0", H3 + ("h5",), ("h1", "h2"), charter=C3)                  # a second regime, no recovery
AMDC3 = nxt("am", "b0", H3 + ("h4",), ("h1", "h2", "h3"), charter=C1)            # h3 signs the other successor
SD = nxt("d", "am", H3 + ("h4",), ("h1", "h2"), version=2)                       # an act counted over am
SD4 = nxt("d", "am", H3 + ("h4",), ("h1", "h2", "h4"), version=2)
CUT = lambda act, t: RT.cut_t("cut_" + act, act, t)
RCPT = lambda i, k, act: RT.receipt(i, k, (act,))
ROT3 = nxt("rot", "b0", ("h1", "h2", "h3x"), ("h1", "h2", "h3"), charter=C1, rotates=("h3", "h3x"),
           recovery={"h1": "r:h1", "h2": "r:h2", "h3x": "r:h3x"})
AMS3 = nxt("am", "b0", H3 + ("h4",), ("h1", "h2", "h3"))                          # the same under one charter
RMV = nxt("rm", "b0", ("h1", "h2"), ("h1", "h2"), charter=C1)                     # removes h3, under another charter
GRH3 = GR("gA", "b0", "uA", "room", ("h1", "h3"))                                 # exists on b0 (two of three)
CASES += [
    # -- section 1: the holder one tip recovered, regimes differ ------------------------------------------------------
    ("recovery2", "S1: the regimes differ, h3 recovered on one tip and kept on the other: h3 is common, in force under the "
                  "recovered key (CC 3.2 T6: 'A holder that one tip recovered is common too, and its voice is the recovered "
                  "key'). h3 is out (retired), h4 waits for a join. A grant by h1 and h3 (two of b0's three) cosigned by h3b "
                  "resolves: two of three in force",
     [B0, REC, AMDC], (), (GRH3, CS("c2", "gA", "h3b")), RDR,
     {"heads": ("am", "rc"), "holders": {"h1", "h2", "h3b"}, "grant": {"gA": (True, None)}}),
    ("recovery2", "S1 edge, no recovery: the same amend beside a second regime that does not touch h3: the common holders "
                  "are h1 h2 h3 (CC 3.2 T6: the holders and seats common to them)",
     [B0, AMDC, AMDC2], (), (), RD(anchor="b0", acks=("am", "am2")),
     {"heads": ("am", "am2"), "holders": set(H3)}),
    ("recovery2", "S1 edge, the recovery in the other tip: the other tip REMOVES h3, so h3 is no holder it seats and is not "
                  "common (the sentence says 'common too', and common is seated by both): h1 h2 only",
     [B0, REC, RMV], (), (), RD(anchor="b0", acks=("rc", "rm")),
     {"heads": ("rc", "rm"), "holders": {"h1", "h2"}}),
    ("recovery2", "S1 edge, a bundle naming both tips: j (h1 h2 h4 h3b sign: three of am's four, two of rc's three) seats "
                  "h1 h2 h3b h4, and the reader is at j (CC 3.2 T6: 'until a join names the tips')",
     [B0, REC, AMDC, nxt("j", ("am", "rc"), ("h1", "h2", "h3b", "h4"), ("h1", "h2", "h4", "h3b"), version=2, charter=C1)],
     (), (), RD(anchor="b0", acks=("j",)),
     {"concluded": {"j": T}, "heads": ("j",), "holders": {"h1", "h2", "h3b", "h4"}}),
    # -- section 2: a statement under a key its own holder revoked with no bound --------------------------------------
    ("recovery2", "S2: h3 signed am and revoked its own key with no bound: its statement counts in no later bundle (CC 2.6.1.11 "
                  "'a statement over it that a holder's bound voids does not count'; CC 2.4.1.1 'Absent member = revoke-all'), "
                  "so it voiced no other successor, has no 'no say', and its recovery rc counts beside am (CC 3.2 T6 One say: "
                  "'where a holder's own statement counts in another successor that keeps that key'). One charter: the tips "
                  "fold, h3 is out, h3b and h4 are in",
     [B0, REC, AMS3], (RV("h3"),), (), RDR,
     {"concluded": {"rc": T, "am": T}, "heads": ("am", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "S2 edge, no revocation: h3's statement on am counts, h3 voiced both successors, one removing the key the other "
                  "keeps: it has no say at b0 and its recovery does not count (CC 3.2 T6 One say). The reader is at am alone",
     [B0, REC, AMS3], (), (), RDR,
     {"concluded": {"rc": T, "am": T}, "heads": ("am",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "S2 edge, a revocation with a bound that leaves the statement standing (bound am: am is at the bound): the "
                  "statement counts, as without a revocation: the reader is at am alone",
     [B0, REC, AMS3], (RV("h3", bound="am"),), (), RDR,
     {"heads": ("am",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "S2 edge, a revocation with a bound that voids it (bound b0: am is not at or before it): the statement does not "
                  "count in am, and the recovery counts beside it. The model reads this already",
     [B0, REC, AMS3], (RV("h3", bound="b0"),), (), RDR,
     {"heads": ("am", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "S2 edge, a revocation signed by another key sets no bound and revokes nothing (CC 2.6.1.11 'A revocation of it "
                  "signed by any other key takes nobody out of the live holders and sets no bound'): the statement counts, and "
                  "the recovery does not",
     [B0, REC, AMS3], (RV("h3", by="h1"),), (), RDR,
     {"heads": ("am",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "S1 and S2 together: the regimes differ, h3 signed am and revoked its key with no bound: its recovery counts, h3 "
                  "is common in force under h3b (h3 itself is out: it is retired, and revoked)",
     [B0, REC, AMDC3], (RV("h3"),), (), RDR,
     {"concluded": {"rc": T, "am": T}, "heads": ("am", "rc"), "holders": {"h1", "h2", "h3b"}}),
    # -- the revocation's past (Constitution session's answers of 2027-01-01 on CIRISConstitution#338, answer 11) ----------
    ("recovery2", "P1: h3 signed am and revoked its own key with no bound, the revocation having am in its past: its statement on am "
                  "STANDS (CC 2.4.1.1: 'Its voice on any other counted row stands only where the revocation has that row in its "
                  "past'), so h3 voiced both successors and its recovery does not count beside am: the reader is at am alone",
     [B0, REC, AMS3], (RV("h3", past=("am",)),), (), RDR,
     {"heads": ("am",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "P2: the same with a bound that would void am (bound b0), the revocation having am in its past: spared 'whether "
                  "or not the revocation states revoked_after' (CC 2.4.1.1)",
     [B0, REC, AMS3], (RV("h3", bound="b0", past=("am",)),), (), RDR,
     {"heads": ("am",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "P3: a revocation whose past holds another bundle (rc, not am) spares nothing on am: the recovery counts",
     [B0, REC, AMS3], (RV("h3", past=("rc",)),), (), RDR,
     {"concluded": {"rc": T, "am": T}, "heads": ("am", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "P4: a bound on a holder's key never unmakes the first bundle, whatever the revocation's past (CC 2.6.1.11 'The first "
                  "bundle's count stands'): h1 revoked with bound b0 over b0 itself; b0 counts",
     [B0], (RV("h1", bound="b0"),), (), RDR, {"concluded": {"b0": T}, "heads": ("b0",)}),
    # -- a holder one tip recovered and the other tip rotated (answer 10 of the Constitution session's answers of 2027-01-01 on
    # CIRISConstitution#338; CC 3.2 T6: "Where the other tip rotated that holder, it is one voice under either new key until a
    # join names the tips, and the replaced key is no voice") -------------------------------------------------------------
    ("recovery2", "P5: the reader ACKNOWLEDGED am by a row of its own that has h3's revocation (no bound) in no past: the statement "
                  "stands for that reader (CC 2.4.1.1 'An act a reader acknowledged keeps all three for that reader'): h3 voiced "
                  "both successors and its recovery does not count",
     [B0, REC, AMS3], (RV("h3", acknowledged_first=("am",)),), (), RDR,
     {"heads": ("am",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "P6: a bundle the reader merely held first is NOT spared (CC 2.4.1.1 'Holding a counted row first spares no voice on "
                  "it'; 'Absent member = revoke-all, whatever the reader held first'): the store gives no fact for it, and an "
                  "acknowledgement of ANOTHER bundle (b0) spares nothing on am: the recovery counts",
     [B0, REC, AMS3], (RV("h3", acknowledged_first=("b0",)),), (), RDR,
     {"concluded": {"rc": T, "am": T}, "heads": ("am", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "P7: a spared voice counts in its row's count and its holder is among those the count is taken over (CC 2.4.1.1 'A "
                  "voice that stands counts in that row's count, and its holder is among those the count is taken over'): c by h1 and "
                  "h3 over b0's holders h1 h2 h3; h3 then revokes with no bound, the revocation having c in its past: the base is "
                  "h1 h2 h3, two voices, c COUNTS",
     [B0, nxt("c", "b0", H3, ("h1", "h3"))], (RV("h3", past=("c",)),), (), RD(anchor="b0", acks=("c",)),
     {"concluded": {"c": T}, "heads": ("c",)}),
    ("recovery2", "P8: the same revocation without c in its past: h3 is out of the holders the count is taken over (base h1 h2), one "
                  "voice of two, c does not count",
     [B0, nxt("c", "b0", H3, ("h1", "h3"))], (RV("h3"),), (), RD(anchor="b0", acks=("c",)),
     {"concluded": {"c": Fa}, "heads": ("b0",)}),
    ("recovery2", "P9: the same, the reader having acknowledged c by a row of its own that lacks the revocation in its past: counts",
     [B0, nxt("c", "b0", H3, ("h1", "h3"))], (RV("h3", acknowledged_first=("c",)),), (), RD(anchor="b0", acks=("c",)),
     {"concluded": {"c": T}, "heads": ("c",)}),
    ("recovery2", "Q1: h3 signed rot, a signed rotation of its key to h3x under another regime, and its recovery rc to h3b stands beside it. "
                  "A rotation does not keep the KEY: it leaves it (CC 2.6.1.11 'A key that a routine rotation left'), and One say "
                  "speaks of 'another successor that keeps that key' (CC 3.2 T6; the Constitution session's answers of 2027-01-01 on "
                  "CIRISConstitution#338, follow-up 2). So h3 has no cut and both tips count: the holder is one voice under either new "
                  "key until a join names the tips, and the replaced key h3 is no voice. A grant by h1 and h3x is two voices of three "
                  "holders; by h3b and h3x one voice (the cost CC 3.2 states: 'a key that a rotation seated for a thief speaks beside "
                  "the recovered key, one voice between them, until that join'); by h1 and the retired h3, one",
     [B0, REC, ROT3], (), (GR("gq", ("rc", "rot"), "uQ", "room", ("h1", "h3x")), GR("gp", ("rc", "rot"), "uP", "room", ("h3b", "h3x")),
                        GR("go", ("rc", "rot"), "uO", "room", ("h1", "h3"))), RD(anchor="b0", acks=("rc", "rot")),
     {"heads": ("rc", "rot"), "holders": {"h1", "h2", "h3b", "h3x"},
      "grant": {"gq": (True, None), "gp": (False, "grant_count_short"), "go": (False, "grant_count_short")}}),
    ("recovery2", "H1: a halt under h3, the key rc's recovery retired, at a reader holding rc and the sibling am (same charter, h3 kept "
                  "there): it takes hold. A halt is no count, and 'a key that a recovery retired is no voice' is a rule of counts "
                  "(the Constitution session's answers of 2027-01-01 on CIRISConstitution#338, halt row; CC 4.2.1.1, ruled 2026-12-27). "
                  "Issue #65's sentence 'a halt under it does not take hold there' is the one to change",
     [B0, REC, AMD], (), (HALT("hr", "h3"),), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("am", "rc"), "halt": {"hr": (True, None)}}),
    # -- a settled act counted over the bundle (CC 2.4.1.1 "or a settled act was counted over it"; CC 2.7.5 "settled once receipts are held
    # from n - t + 1 of the n members at its head, where t can cut it"; the Constitution session's answers of 2027-01-01 on
    # CIRISConstitution#338, follow-up 3). A settled act spares for EVERY reader. t is the host's fact (`cut_t`, ROOT_RECOVERY.md "Asked")
    ("recovery2", "T1: d is counted over am (by h1 and h2, of the live h1 h2 h4: h3 revoked itself with no bound), n = 3 members at am, t = 3 "
                  "so 2 - no: n - t + 1 = 1 receipt settles it; h4, who did not sign d, gives one: the act is settled, h3's statement on "
                  "am stands for every reader, h3 voiced both successors and its recovery rc does not count: the reader is at d alone",
     [B0, REC, AMS3, SD], (RV("h3"),), (CUT("d", 3), RCPT("p", "h4", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "T2: the same with t = 2: n - t + 1 = 2 receipts are needed, one is held (n - t): not settled, nothing is spared, rc counts",
     [B0, REC, AMS3, SD], (RV("h3"),), (CUT("d", 2), RCPT("p", "h4", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "T3: the only receipt is h3's, a holder who is itself ended (revoked with no bound): not a member, it gives none: not settled",
     [B0, REC, AMS3, SD], (RV("h3"),), (CUT("d", 3), RCPT("p", "h3", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "T4: a receipt by d's own signer (h1) keeps nothing (CC 2.7.5, 2.7.3): with h1's alone, not settled",
     [B0, REC, AMS3, SD], (RV("h3"),), (CUT("d", 3), RCPT("p", "h1", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "T5: no t stated for the act: nothing is settled (reads as before), rc counts",
     [B0, REC, AMS3, SD], (RV("h3"),), (RCPT("p", "h4", "d"),), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "T6: the receipt is held before the revocation and the act (rows in any order): settled all the same, as in T1",
     [SD, AMS3, REC, B0], (RV("h3"),), (RCPT("p", "h4", "d"), CUT("d", 3)), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "T7: a revocation with a bound (b0) that voids h3's statement on am: d (by h1 h2 h4, of the four live holders) is settled "
                  "by h3's receipt (a member: only a key revoked with no bound is out), n = 4, t = 4: the statement stands, rc does not count",
     [B0, REC, AMS3, SD4], (RV("h3", bound="b0"),), (CUT("d", 4), RCPT("p", "h3", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "T8: the same with t = 3: two receipts are needed, one is held: not settled, the bounded revocation voids the statement, rc counts",
     [B0, REC, AMS3, SD4], (RV("h3", bound="b0"),), (CUT("d", 3), RCPT("p", "h3", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    ("recovery2", "T9: a reader's acknowledgement and a settled act together (T2's rows, t = 2, not settled; the reader acknowledged am): the "
                  "acknowledgement spares alone, for this reader",
     [B0, REC, AMS3, SD], (RV("h3", acknowledged_first=("am",)),), (CUT("d", 2), RCPT("p", "h4", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "T10: and both (t = 3, settled; the reader acknowledged am): the same answer",
     [B0, REC, AMS3, SD], (RV("h3", acknowledged_first=("am",)),), (CUT("d", 3), RCPT("p", "h4", "d")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("d",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "T11: the act is a grant g that names am (by h1 and h2, a strict majority of the live h1 h2 h4), settled by h4's receipt (n = 3, "
                  "t = 3): the same as T1",
     [B0, REC, AMS3], (RV("h3"),), (GR("g", "am", "uX", "room", ("h1", "h2")), CUT("g", 3), RCPT("p", "h4", "g")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("am",), "holders": {"h1", "h2", "h3", "h4"}}),
    ("recovery2", "T12: the grant with t = 2: not settled, rc counts",
     [B0, REC, AMS3], (RV("h3"),), (GR("g", "am", "uX", "room", ("h1", "h2")), CUT("g", 2), RCPT("p", "h4", "g")), RD(anchor="b0", acks=("rc", "am")),
     {"heads": ("am", "rc"), "holders": {"h1", "h2", "h3b", "h4"}}),
    # -- rule 6 reads the settled act on BOTH successors. Five holders; h1 is revoked with a bound (b0), so its statement on a successor of b0 counts only where a settled act was counted
    # over that successor. x (adds h6) and y (removes h2) are counted without h1 and each has a settled act (dx over x, dy over y, each with a receipt from a holder who signed neither), so h1's
    # statements on both stand (`counting_voices`), and h1 (with h2 and h3, who signed both) is a double signer at b0: no say in a count there. A grant of h1, h4 and h5 (three of the five) is
    # then short. (The same where only y's voice is read unsettled, the side a reader asks second, is the planted break `double_signer_c_unsettled`: h1 keeps its say and the grant resolves.)
    ("recovery2", "R6-1: two successors of b0, each with a settled act, h1 revoked with a bound b0 signing both: h1 is a double signer at b0 and a grant of h1 h4 h5 (three of five) "
                  "does not resolve",
     [B0_5, nxt("x", "b0", H5 + ("h6",), ("h1", "h2", "h3", "h4")), nxt("y", "b0", ("h1", "h3", "h4", "h5"), ("h1", "h2", "h3", "h5")),
      nxt("dx", "x", H5 + ("h6",), ("h2", "h3", "h4", "h5"), version=2), nxt("dy", "y", ("h1", "h3", "h4", "h5"), ("h3", "h4", "h5"), version=2)],
     (RV("h1", bound="b0"),),
     (CUT("dx", 6), RCPT("p1", "h1", "dx"), CUT("dy", 4), RCPT("p2", "h1", "dy"), GR("g", "b0", "uA", "room", ("h1", "h4", "h5"))),
     RD(anchor="b0", acks=("x", "y", "z")),
     {"heads": ("b0",), "grant": {"g": (False, "grant_voices_not_in_force")}}),
]

CASES = [(r, n, resign(bs), rv, gs, rd, w) for r, n, bs, rv, gs, rd, w in CASES]
RECOVERY = [(n, rows, resign(bs), gs, rd, c, why, f4) for n, rows, bs, gs, rd, c, why, f4 in RECOVERY]


def recovery_answer(rows, bs, gs, rd):
    view = (RT.Root(bs, (), gs), rd) if bs is not None else None
    ST.TRUST_ROOT.append(view)
    try:
        S = CK.concluded(CK.kept(list(rows)), lambda r, P, past: ST.seat_rule(r, P, past))
        P = [q for q in S.Cs if q["id"] in S.anc["rv"]] if "rv" in S.anc else []
        why = ST.recovery_verdict(S.by["rv"], P, lambda a, b: a in S.anc.get(b, ()))[1]
        return (bool(S.C.get("rv")), why, "f4" in ST.Seats(S).holders("founder", "g"))
    finally:
        ST.TRUST_ROOT.pop()


def run_recovery():
    return ["recovery %s: got %s" % (name, got) for name, rows, bs, gs, rd, c, why, f4 in RECOVERY
            for got in [recovery_answer(rows, bs, gs, rd)] if got != (c, why, f4)]


# Re-asking on the row a wait names (ADOPTING.md, "Re-asking"): the store holds a row that waits and asks again only
# when the row the answer names arrives. (name, fold rows, root read?, root bundles, root grants, reader, the row asked,
# the answer with every row held.) Each case runs in several arrival orders of its fold rows and root rows together;
# after each arrival the row asked is: not offered; offered and lacking the ids it names that are not held
# (causal_kernel.arrive, the crate's Held::lacks); or kept, and then True, False, or ("waits", x) (seat.seat_rule_why).
WAITS = [
    ("stalled, no trust root read: the widening waits on the grant it names, whatever the fold holds",
     STALLED + [RCV()], False, [], [], None, "rv", ("waits", "B1")),
    ("stalled, a root read: it waits on the grant, then on the reader's anchor b0, and concludes when both are held",
     STALLED + [RCV()], True, [B0], [GOK], ANC, "rv", True),
    ("a grant on b1, a bundle not held: it waits on b1, and concludes when b1 arrives",
     STALLED + [RCV()], True, resign(LIN[:2]), [GR("B1", "b1", "f4", "g", ("h1", "h2", "h3"))], RD(anchor="b0", acks=("b1",)),
     "rv", True),
    ("against: the grant names another room; with every row held the widening concludes nothing, and waits on nothing",
     STALLED + [RCV()], True, [B0], [dict(GOK, scope="other")], ANC, "rv", False),
    ("against: a live room (no founder left); the widening concludes nothing, waiting on no row in any order",
     [GI, RCV(names=("g",))], True, [B0], [GOK], ANC, "rv", False),
]
WAITS_PLANTS = (("seat", "waits_names_nothing"), ("root", "waits_on_grant"), ("root", "waits_anchor_unread"),
                ("kernel", "lacks_first_only"))
WAITS_ORDERS = 12      # arrival orders per case, at most


def waits_orders(n, fold):
    """The given order, its reverse, the fold rows first with the root's rows in every order, then evenly spaced
    permutations of all of them."""
    import itertools
    out = [tuple(range(n)), tuple(reversed(range(n)))]
    out += [tuple(range(fold)) + p for p in itertools.permutations(range(fold, n))]
    ps = list(itertools.permutations(range(n)))
    out += ps[::max(1, len(ps) // WAITS_ORDERS)]
    seen = []
    for o in out:
        if o not in seen: seen.append(o)
    return seen[:WAITS_ORDERS]


def waits_items(rows, bs, gs):
    return [("row", r) for r in rows] + [("bundle", b) for b in bs] + [("grant", g) for g in gs]


def waits_answer(items, root, rd, rid):
    """The row asked, over the items held: None (not offered), ("lacks", ids), or the seat rule's answer."""
    rows = [x for k, x in items if k == "row"]
    if rid not in {r["id"] for r in rows}: return None
    A = CK.arrive(rows, lambda r, P, past: True)
    if rid in A.waiting: return ("lacks", tuple(A.waiting[rid]))
    view = (RT.Root([x for k, x in items if k == "bundle"], (), [x for k, x in items if k == "grant"]), rd) if root else None
    ST.TRUST_ROOT.append(view)
    try:
        S = CK.concluded(CK.kept([r for r in rows if r["id"] in A.by]), lambda r, P, past: ST.seat_rule(r, P, past))
        P = [q for q in S.Cs if q["id"] in S.anc[rid]]
        return ST.seat_rule_why(S.by[rid], P, lambda a, b: a in S.anc[b])
    finally:
        ST.TRUST_ROOT.pop()


def waits_traces(case):
    name, rows, root, bs, gs, rd, rid, want = case
    items = waits_items(rows, bs, gs)
    return [(o, [waits_answer([items[i] for i in o[:k + 1]], root, rd, rid) for k in range(len(o))])
            for o in waits_orders(len(items), len(rows))]


def waits_named(a):
    return set(a[1]) if a[0] == "lacks" else {a[1]}


def waits_held(items):
    """The ids held after these arrivals: the root's rows, and the fold rows kept (a row offered that waits is not
    held)."""
    rows = [x for k, x in items if k == "row"]
    return {x["id"] for k, x in items if k != "row"} | set(CK.arrive(rows, lambda r, P, past: True).by)


def run_waits():
    """The contract a store relies on, over every order of every case: (1) with every row held the answer is the
    case's; (2) a wait names only rows not held, and a row offered lacks exactly the ids it names that are not held;
    (3) a wait is unchanged by an arrival that makes none of the rows it names held (a row kept on another's arrival,
    released by it, is held by that arrival: the crate's Admitted::kept); (4) a True or False stays as it is."""
    bad = []
    for case in WAITS:
        name, rows, root, bs, gs, rd, rid, want = case
        items = waits_items(rows, bs, gs)
        r = next(x for x in rows if x["id"] == rid)
        for o, tr in waits_traces(case):
            where = "waits %s, order %s" % (name, "".join(map(str, o)))
            if tr[-1] != want: bad.append("%s: with every row held got %s" % (where, tr[-1]))
            held = [waits_held([items[i] for i in o[:k + 1]]) for k in range(len(o))]
            for k, a in enumerate(tr):
                if isinstance(a, tuple):
                    if waits_named(a) & held[k]: bad.append("%s: after %d, %s names a row held" % (where, k + 1, a))
                    if a[0] == "lacks" and set(a[1]) != {n for n in r["names"] if n not in held[k]}:
                        bad.append("%s: after %d, lacks %s" % (where, k + 1, a[1]))
                if k + 1 < len(tr):
                    new = held[k + 1] - held[k]
                    if isinstance(a, tuple) and not (waits_named(a) & new) and tr[k + 1] != a:
                        bad.append("%s: %s changed on %s, none of it a row it names" % (where, a, sorted(new)))
                    if isinstance(a, bool) and tr[k + 1] != a:
                        bad.append("%s: %s changed on %s" % (where, a, sorted(new)))
    return bad


def waits_planted(where, plant):
    mut = {"seat": ST.MUT, "root": RT.MUT, "kernel": CK.MUT}[where]
    mut.add(plant)
    try:
        return run_waits()
    finally:
        mut.discard(plant)


PLANTS = ("rule5_unread", "rotation_first_only", "rotation_all_or_none", "bound_any", "first_bound_read", "first_majority", "count_over_own", "iat_unread", "revoked_counts", "foreign_revocation", "one_voice_concludes", "one_voice_grants", "settle_adds", "bound_unread", "version_unread",
          "family_unread", "commitments_unread", "recovery_other_seat", "spent_unread", "fold_common", "fold_union",
          "charter_folds", "anchor_unread", "ack_per_bundle", "root_sf_unread", "root_t_unread",
          "grant_count_unread", "grant_charter_unread", "grant_scope_unread", "recovery_fork_both", "joins_fork_both",
          "grant_head_unread", "join_common_base", "recovery_t_unread", "join_union", "charter_part", "recovery_exempt",
          "join_void_prev_blocks", "grant_antichain_unread", "regime_reads_commitments", "reader_line_unread",
          "recovery_holders_slice", "recovery_seats_slice", "settler_holders_slice", "settler_seats_slice",
          "settler_recovery_slice",
          "rotation_outlives_seat", "retired_unread", "join_prev_unread", "cosign_unread", "double_signer_voices",
          "ack_settles_over_all", "recovery_head_unread", "double_signer_grant_voices", "double_signer_settles",
          "double_signer_halt_suppressed", "double_signer_mark_carried",
          "concurrent_acks_chained", "settler_states_counted_reduced", "settler_double_signers_in_base",
          "settler_double_sign_counted", "settler_target_unchecked", "settler_base_from_names",
          "concurrent_keep_bundle_only",
          "settler_closed_by_line", "settler_overturns_settled", "join_signers_unread", "recovery_behind_sibling", "thumbs_pick_first", "detail_as_name", "retired_reseat_allowed", "spent_on_branch_unread", "added_signers_join_only", "owner_any_row", "settler_signs_for_added", "rotation_unsigned_leaves",
          "rotation_is_removal", "fold_by_key", "rotation_outlives_removal", "rotation_shape_unread", "grant_count_by_key",
          "double_rotation_say", "double_signer_tips_unread", "double_signer_halt_by_key", "halt_at_fold",
          "double_rotation_consent_dropped", "subscope_unread", "subscope_widens",
          "recovered_holder_unread", "revoked_statement_voiced", "revocation_past_unread", "rotation_keeps_key", "recovery_removes_rotator", "majority_recovery_unread", "acknowledged_first_unread", "held_first_spares", "spared_voice_base_unread",
          "settled_act_unread", "double_signer_c_unsettled", "settled_any_counted", "receipts_short_by_one", "receipt_of_ended_counted", "receipt_by_signer_counted")


def answer(bs, rv, gs, rd, want):
    R = RT.Root(bs, rv, gs)
    got = {}
    if "concluded" in want: got["concluded"] = {i: R.counted(i)[0] for i in want["concluded"]}
    if "refusal" in want: got["refusal"] = {i: R.refusal(i) for i in want["refusal"]}
    if "void" in want: got["void"] = set(R.void())
    if "reasons" in want: got["reasons"] = {i: R.void_reason(i) for i in want["reasons"]}
    if "heads" in want: got["heads"] = R.heads(rd)
    f = R.in_force(rd)
    if "holders" in want: got["holders"] = set(f[0]) if f else None
    if "seats" in want: got["seats"] = set(f[1]) if f else None
    if "grant" in want: got["grant"] = {g: R.grant_in_force(g, rd) for g in want["grant"]}
    if "row" in want: got["row"] = {g: R.grant_row(g) for g in want["row"]}
    if "halt" in want: got["halt"] = {h: R.halt_in_force(h, rd) for h in want["halt"]}
    return got


def norm(want):
    return {k: (set(v) if isinstance(v, (set, frozenset)) else v) for k, v in want.items()}


def run():
    bad = []
    for rule, name, bs, rv, gs, rd, want in CASES:
        got = answer(bs, rv, gs, rd, want)
        if got != norm(want): bad.append("%s %s: got %s" % (rule, name, got))
    return bad


# sub_delegation from the root's charter (for the delegation gate): (name, bundles, grants, reader, grant, answer)
CSUB = {"name": "c0s", "duties": ("infra",), "sub_delegation": ("infra",)}
SUB_CASES = [
    ("the charter in force carries sub_delegation for the grant's duty", [dict(B0, charter=CSUB)],
     (GR("gA", "b0", "uA", "room", ("h1", "h2")),), ANC, "gA", True),
    ("it does not", [B0], (GR("gA", "b0", "uA", "room", ("h1", "h2")),), ANC, "gA", False),
    ("the grant does not resolve for the reader: None", [B0], (GR("gA", "b0", "uA", "room", ("h1",)),), ANC, "gA", None),
    ("sub_delegation for a parent duty covers a sub-scoped grant",
     [dict(B0, charter={"name": "cas", "duties": ("infra:attest",), "sub_delegation": ("infra:attest",)})],
     (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty=BM),), ANC, "gA", True),
    ("sub_delegation for a sub-scope does not cover its parent",
     [dict(B0, charter={"name": "cbs", "duties": ("infra:attest",), "sub_delegation": (BM,)})],
     (GR("gA", "b0", "uA", "room", ("h1", "h2"), duty="infra:attest"),), ANC, "gA", False),
    ("the scope in force decides: a later bundle dropping it", [dict(B0, charter=CSUB), nxt("b1", "b0", H3, ("h1", "h2", "h3"))],
     (GR("gA", "b0", "uA", "room", ("h1", "h2")),), RD(anchor="b0", acks=("b1",)), "gA", False),
]


SUB_CASES = [(n, resign(bs), gs, rd, gid, w) for n, bs, gs, rd, gid, w in SUB_CASES]


def run_sub():
    return ["sub %s: got %s" % (n, got) for n, bs, gs, rd, gid, want in SUB_CASES
            for got in [RT.Root(bs, (), gs).sub_delegation(gid, rd)] if got != want]


# a seat's pinned binding (0.6, persist P9): (name, bundles, reader, rebinds [(id, head, signers)], past, renames,
# answer). `past`: {(a, b): True | False | ("need", id)}: row a in row b's causal past, a pair not listed False.
# `renames`: the bundles that name new transit keys for the seat n1.
L1 = RD(anchor="b0", acks=("b1",))                      # the reader at b1 (h1..h4) on the line LIN
L2 = RD(anchor="b0", acks=("b1", "b2"))                 # the reader at b2
H123 = ("h1", "h2", "h3")
NOSEAT = [B0, nxt("b1", "b0", H3 + ("h4",), ("h1", "h2"), seats=()),
          nxt("b2", "b1", ("h1", "h2", "h4"), ("h1", "h2", "h4"), version=2, seats=("n1",))]
REBIND_CASES = [
    ("none held: the cited binding", LIN, L1, [], {}, (), ("cited", "cb")),
    ("one re-bind counted at the bundle in force replaces it", LIN, L1, [("r1", "b1", H123)], {}, (),
     ("rebind", "r1")),
    ("a re-bind short of a strict majority of the holders: the cited binding", LIN, L1, [("r1", "b1", ("h1", "h2"))],
     {}, (), ("cited", "cb")),
    ("a re-bind counted at an older bundle stays in force under a later one that seats the node and names no keys "
     "(Q18)", LIN, L1, [("r1", "b0", H123)], {}, (), ("rebind", "r1")),
    ("a later bundle naming new keys for the seat supersedes it: the cited binding (Q18)", LIN, L1,
     [("r1", "b0", H123)], {}, ("b1",), ("cited", "cb")),
    ("a later bundle that does not seat the node ends it", NOSEAT, L1, [("r1", "b0", H123)], {}, (),
     ("cited", "cb")),
    ("a re-bind over a bundle the reader has not acknowledged: b2 is counted on b1, so it moves the reader and the "
     "re-bind counts there (CC 3.2 T6)", LIN, L1, [("r1", "b2", ("h1", "h2", "h4"))], {}, (), ("rebind", "r1")),
    ("a re-bind over a bundle behind the reader's line (a fork off b0, the reader at b2) does not count",
     LIN + [nxt("x", "b0", H3 + ("h6",), ("h2", "h3"))], L2, [("r1", "x", ("h1", "h2", "h3"))], {}, (), ("cited", "cb")),
    ("a re-bind over a bundle not held waits for it", LIN[:2], L1, [("r1", "b2", ("h1", "h2", "h4"))], {}, (),
     ("wait", "b2")),
    ("a chain: the one with every other in its past is the newest", LIN, L1,
     [("r1", "b1", H123), ("r2", "b1", H123)], {("r1", "r2"): True}, (), ("rebind", "r2")),
    ("concurrent re-binds are contested: before them, the cited binding stands (Q19)", LIN, L1,
     [("r1", "b1", H123), ("r2", "b1", H123)], {}, (), ("cited", "cb")),
    ("concurrent re-binds with an earlier re-bind before them: it stands, not the cited binding (Q19)", LIN, L1,
     [("r0", "b0", H123), ("r1", "b1", H123), ("r2", "b1", H123)],
     {("r0", "r1"): True, ("r0", "r2"): True}, (), ("rebind", "r0")),
    ("a re-bind that did not count is not read: the counted one", LIN, L1,
     [("r1", "b1", H123), ("r2", "b1", ("h1",))], {("r1", "r2"): True}, (), ("rebind", "r1")),
    ("a re-bind with both contested ones in its past decides (Q19)", LIN, L1,
     [("r1", "b1", H123), ("r2", "b1", H123), ("r3", "b1", H123)], {("r1", "r3"): True, ("r2", "r3"): True}, (),
     ("rebind", "r3")),
    ("a partly contested chain (r1 before r3, r2 concurrent with both): the cited binding, not r1 (Q19)", LIN, L1,
     [("r1", "b1", H123), ("r2", "b1", H123), ("r3", "b1", H123)], {("r1", "r3"): True}, (), ("cited", "cb")),
    ("the same, rows in the other order", LIN, L1,
     [("r3", "b1", H123), ("r2", "b1", H123), ("r1", "b1", H123)], {("r1", "r3"): True}, (), ("cited", "cb")),
    ("a partly contested chain after an earlier re-bind: the earlier one stands (Q19)", LIN, L1,
     [("r0", "b0", H123), ("r1", "b1", H123), ("r2", "b1", H123), ("r3", "b1", H123)],
     {("r0", "r1"): True, ("r0", "r2"): True, ("r0", "r3"): True, ("r1", "r3"): True}, (), ("rebind", "r0")),
    ("the same, rows in the other order", LIN, L1,
     [("r3", "b1", H123), ("r2", "b1", H123), ("r1", "b1", H123), ("r0", "b0", H123)],
     {("r0", "r1"): True, ("r0", "r2"): True, ("r0", "r3"): True, ("r1", "r3"): True}, (), ("rebind", "r0")),
    ("the past cannot tell: wait for the row", LIN, L1, [("r1", "b1", H123), ("r2", "b1", H123)],
     {("r1", "r2"): ("need", "r9")}, (), ("wait", "r9")),
    ("a re-bind's bundle not held: wait for it", LIN, L1, [("r1", "bz", H123)], {}, (), ("wait", "bz")),
    ("the reader's anchor not held: wait for it", LIN, RD(anchor="zz"), [("r1", "b1", H123)], {}, (),
     ("wait", "zz")),
    ("the reader anchored nowhere: the cited binding", LIN, RD(), [("r1", "b1", H123)], {}, (), ("cited", "cb")),
    ("a re-bind at b1 then one at b2, chained: the later", LIN, L2,
     [("r1", "b1", H123), ("r2", "b2", ("h1", "h2", "h4"))], {("r1", "r2"): True}, (), ("rebind", "r2")),
    ("the same, concurrent: contested, the cited binding stands", LIN, L2,
     [("r1", "b1", H123), ("r2", "b2", ("h1", "h2", "h4"))], {}, (), ("cited", "cb")),
]
REBIND_CASES = [(n, resign(bs), rd, rb, pa, rn, w) for n, bs, rd, rb, pa, rn, w in REBIND_CASES]

REBIND_PLANTS = ("rebind_any_line", "rebind_kept_over_keys", "rebind_dropped_by_bundle", "rebind_contested_least",
                 "rebind_contested_cited", "rebind_old_loop")


def _past_fn(table):
    def past(a, b):
        v = table.get((a, b), False)
        if isinstance(v, tuple): raise RT.Need(v[1])
        return v
    return past


def rebind_answer(bs, rd, rebinds, table, renames):
    return RT.Root(bs).pinned(rd, "n1", "cb", rebinds, _past_fn(table), lambda b: b in renames)


def run_rebind():
    return ["rebind %s: got %s" % (n, got) for n, bs, rd, rb, pa, rn, w in REBIND_CASES
            for got in [rebind_answer(bs, rd, rb, pa, rn)] if got != w]


def rebind_planted(plant):
    RT.MUT.add(plant)
    try:
        return run_rebind()
    finally:
        RT.MUT.discard(plant)


# a steward purge's count (0.6.10): (name, bundles, reader, head, signers, answer)
PURGE_CASES = [
    ("the bundle in force, a strict majority of its holders", LIN[:2], L1, "b1", H123, (True, None)),
    ("a bare majority short: 2 of 4", LIN[:2], L1, "b1", ("h1", "h2"), (False, "rebind_count_short")),
    ("b2 held: a counted successor, it is the bundle in force for the reader of b1, and b1 is not", LIN, L1, "b1", H123,
     (False, "purge_head_not_in_force")),
    ("b2 held: the reader of b1 is at b2, two of three", LIN, L1, "b2", ("h1", "h2"), (True, None)),
    ("an older bundle on the line is not the bundle in force", LIN, L1, "b0", H123, (False, "purge_head_not_in_force")),
    ("the reader at b2: the holders of b2 (h1, h2, h4), two of three", LIN, L2, "b2", ("h1", "h2"), (True, None)),
    ("the reader at b2: b1 is no longer in force", LIN, L2, "b1", H123, (False, "purge_head_not_in_force")),
    ("a bundle not held", LIN, L1, "bz", H123, (False, "purge_head_not_in_force")),
    ("the reader anchored nowhere", LIN, RD(), "b1", H123, (False, "genesis_bundle_not_anchored")),
]
PURGE_CASES = [(n, resign(bs), rd, h, sg, w) for n, bs, rd, h, sg, w in PURGE_CASES]


PURGE_PLANTS = ("purge_any_head",)


def run_purge():
    return ["purge %s: got %s" % (n, got) for n, bs, rd, h, sg, w in PURGE_CASES
            for got in [RT.Root(bs).purge_counts(h, sg, rd)] if got != w]


def purge_planted(plant):
    RT.MUT.add(plant)
    try:
        return run_purge()
    finally:
        RT.MUT.discard(plant)


def penc(table):
    return [{"a": a, "b": b, "v": ({"need": v[1]} if isinstance(v, tuple) else v)} for (a, b), v in table.items()]


def reader_vectors():
    """For Verify: what a reader acts on at UNJOINED tips, per case: the bundles, the reader, the tips in force, and
    the holders and seats in force, with the reason (one regime: the guarded fold; regimes differ: the common holders
    and seats), and what intersecting would give, for contrast."""
    import json
    out = []
    for rule, name, bs, rv, gs, rd, _ in CASES:
        R = RT.Root(bs, rv, gs)
        hs = R.heads(rd)
        if hs is None or len(hs) < 2: continue
        f = R.in_force(rd)
        same = len({R.regime(t) for t in hs}) == 1
        meet = frozenset.intersection(*[frozenset(R.by[t]["holders"]) for t in hs])
        meet_s = frozenset.intersection(*[frozenset(R.by[t]["seats"]) for t in hs])
        out.append({"name": rule + ": " + name,
                    "bundles": [{"id": b["id"], "prev": list(b["prev"]), "version": b["version"], "family": b["family"],
                                 "holders": list(b["holders"]), "seats": list(b["seats"]),
                                 "charter": json.dumps(b["charter"], sort_keys=True), "recovers": list(b["recovers"]) if b.get("recovers") else None,
                                 "rotates": [list(r) for r in b.get("rotates") or ()],
                                 "stmts": [[k, i] for k, i in b["stmts"]], "iat": b["iat"]} for b in bs],
                    "revokes": [{"key": r["key"], "by": r.get("by", r["key"]), "bound": r["bound"], "past": list(r.get("past", ())), "acknowledged_first": list(r.get("acknowledged_first", ()))} for r in rv],
                    "reader": {"anchor": rd["anchor"], "acks": list(rd["acks"]),
                               "after": [list(a) for a in rd["after"]] if rd.get("after") is not None else None},
                    "tips": list(hs), "holders": sorted(f[0]), "seats": sorted(f[1]),
                    "reason": "one regime: the guarded fold" if same else "regimes differ: the common holders and seats",
                    "intersect": {"holders": sorted(meet), "seats": sorted(meet_s)},
                    "intersect_differs": sorted(meet) != sorted(f[0]) or sorted(meet_s) != sorted(f[1])})
    return {"about": "what a reader acts on at unjoined tips (models/trust_root/check_root.py, root.py fold): the fold "
                     "where the tips' regimes (their charters, as one value, without recovery_commitments) are equal; "
                     "the common holders and seats where they differ", "cases": out}


import json
def benc(b):
    return {"id": b["id"], "family": b["family"], "version": b["version"], "prev": list(b["prev"]),
            "holders": list(b["holders"]), "seats": list(b["seats"]),
            "charter": json.dumps(b["charter"], sort_keys=True), "duties": sorted(RT.duties(b["charter"])),
            "sub_delegation": sorted(RT.sub_delegations(b["charter"])),
            "iat": b["iat"], "recovery": [[k, v] for k, v in b["recovery"].items()],   # as presented: no order asked
            "names": list(b.get("names", ())), "settles": b.get("settles"),
            "recovers": list(b["recovers"]) if b.get("recovers") else None,
            "rotates": [list(r) for r in b.get("rotates") or ()],
            "stmts": [[k, i] for k, i in b["stmts"]]}
def genc(g):
    if g["kind"] == "ack": return {"id": g["id"], "kind": "ack", "head": g["head"], "names": list(g["names"])}
    if g["kind"] == "receipt": return {"id": g["id"], "kind": "receipt", "signers": [g["signer"]], "acts": list(g["acts"]), "names": list(g["names"])}
    if g["kind"] == "cut": return {"id": g["id"], "kind": "cut", "act": g["act"], "t": g["t"], "names": list(g["names"])}
    if g["kind"] == "halt": return {"id": g["id"], "kind": "halt", "signers": [g["signer"]], "names": list(g["names"])}
    if g["kind"] == "cosign": return {"id": g["id"], "kind": "cosign", "of": g["of"], "signers": [g["signer"]],
                                      "names": list(g["names"])}
    return {"id": g["id"], "kind": "grant", "bundles": list(g["bundles"]), "names": list(g["names"]), "to": g["to"], "scope": g["scope"], "signers": list(g["signers"]),
            "identity": list(g["identity"]), "duty": g["duty"]}
def renc(rd):
    if rd is None: return None
    return {"anchor": rd["anchor"], "thumbs": sorted(rd["thumbs"]) if rd["thumbs"] is not None else None,
            "acks": list(rd["acks"]), "after": [list(a) for a in rd["after"]] if rd.get("after") is not None else None}


def fixture(with_refs):
    """The cases as a fixture for the crate (tests/root.rs): every bundle's count, the void, and the reader's heads,
    holders, seats and grants, as the model gives them; and the stalled recoveries with their seat rows."""
    cases = []
    def one(rule, name, bs, rv, gs, rd, line):
        R = RT.Root(bs, rv, gs)
        f = R.in_force(rd)
        hs = R.heads(rd)
        cases.append({"name": rule + ": " + name, "bundles": [benc(b) for b in bs],
                      "revokes": [{"key": r["key"], "by": r.get("by", r["key"]), "bound": r["bound"], "past": list(r.get("past", ())), "acknowledged_first": list(r.get("acknowledged_first", ()))} for r in rv], "grants": [genc(g) for g in gs],
                      "reader": renc(rd), "concluded": {b["id"]: R.counted(b["id"])[0] for b in bs},
                      "refusal": {b["id"]: (list(R.refusal(b["id"])) if R.refusal(b["id"]) else None) for b in bs},
                      "void": sorted(R.void()), "heads": list(hs) if hs is not None else None,
                      "void_reasons": {i: R.void_reason(i) for i in sorted(R.void())},
                      "holders": sorted(f[0]) if f else None, "seats": sorted(f[1]) if f else None,
                      "grant": {g["id"]: list(R.grant_in_force(g["id"], rd)) for g in gs if g["kind"] == "grant"},
                      "row": {g["id"]: R.grant_row(g["id"]) for g in gs if g["kind"] == "grant"},
                      "halt": {g["id"]: list(R.halt_in_force(g["id"], rd)) for g in gs if g["kind"] == "halt"},
                      "line": line})
    for rule, name, bs, rv, gs, rd, _ in CASES:
        one(rule, name, bs, rv, gs, rd, False)
    rec = []
    for name, rows, bs, gs, rd, c, why, f4 in RECOVERY:
        refs = {}
        rec.append({"name": name, "rows": with_refs(rows, refs), "refs": refs,
                    "bundles": [benc(b) for b in bs] if bs is not None else None, "grants": [genc(g) for g in gs],
                    "reader": renc(rd), "concluded": c, "reason": why, "f4": f4})
    sub = [{"name": n, "bundles": [benc(b) for b in bs], "grants": [genc(g) for g in gs], "reader": renc(rd),
            "grant": gid, "sub_delegation": want} for n, bs, gs, rd, gid, want in SUB_CASES]
    rebind = [{"name": n, "bundles": [benc(b) for b in bs], "reader": renc(rd),
               "rebinds": [{"id": i, "head": h, "signers": list(sg)} for i, h, sg in rb], "past": penc(pa),
               "renames": list(rn), "seat": "n1", "cited": "cb", "answer": list(w)}
              for n, bs, rd, rb, pa, rn, w in REBIND_CASES]
    purge = [{"name": n, "bundles": [benc(b) for b in bs], "reader": renc(rd), "head": h, "signers": list(sg),
              "answer": [w[0], w[1]]} for n, bs, rd, h, sg, w in PURGE_CASES]
    waits = []
    for case in WAITS:
        name, rows, root, bs, gs, rd, rid, want = case
        refs = {}
        items = [{"row": rows.index(x)} if k == "row" else {"bundle": benc(x)} if k == "bundle" else {"grant": genc(x)}
                 for k, x in waits_items(rows, bs, gs)]
        waits.append({"name": name, "rows": with_refs(rows, refs), "refs": refs, "root": root, "items": items,
                      "reader": renc(rd), "row": rid,
                      "orders": [{"order": list(o), "trace": [wenc(a) for a in tr]} for o, tr in waits_traces(case)]})
    return {"cases": cases, "recovery": rec, "sub_delegation": sub, "waits": waits, "rebind": rebind, "purge": purge}


def wenc(a):
    """An answer of the waits trace, for the crate: null (not offered), {"lacks": ids}, {"waits": id}, or a bool."""
    if a is None or isinstance(a, bool): return a
    return {"lacks": list(a[1])} if a[0] == "lacks" else {"waits": a[1]}


def main():
    bad = run() + run_recovery() + run_sub() + run_waits() + run_rebind() + run_purge()
    for b in bad: print(b)
    missed = []
    for p in PLANTS:
        RT.MUT.add(p)
        try:
            hit = next((name for rule, name, bs, rv, gs, rd, want in CASES
                        if not any(name in b for b in bad) and answer(bs, rv, gs, rd, want) != norm(want)), None)
        finally:
            RT.MUT.discard(p)
        print("  plant %-22s %s" % (p, ("caught by: " + hit[:90]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(p)
    for p in RECOVERY_PLANTS:
        ST.MUT.add(p)
        try:
            hit = next((name for name, rows, bs, gs, rd, c, why, f4 in RECOVERY
                        if recovery_answer(rows, bs, gs, rd) != (c, why, f4)), None)
        finally:
            ST.MUT.discard(p)
        print("  plant %-22s %s" % (p, ("caught by: " + hit[:90]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(p)
    for where, p in WAITS_PLANTS:
        hit = waits_planted(where, p)
        print("  plant %-22s %s" % (p, ("caught by: " + hit[0][:90]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(p)
    for p in REBIND_PLANTS:
        hit = rebind_planted(p)
        print("  plant %-22s %s" % (p, ("caught by: " + hit[0][:90]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(p)
    for p in PURGE_PLANTS:
        hit = purge_planted(p)
        print("  plant %-22s %s" % (p, ("caught by: " + hit[0][:90]) if hit else "NOT CAUGHT"))
        if not hit: missed.append(p)
    ok = not bad and not missed
    n = len(PLANTS) + len(RECOVERY_PLANTS) + len(WAITS_PLANTS) + len(REBIND_PLANTS) + len(PURGE_PLANTS)
    orders = sum(len(waits_orders(len(waits_items(c[1], c[3], c[4])), len(c[1]))) for c in WAITS)
    print("RESULT: %s: %d cases, %d of stalled recovery, %d of waiting (%d arrival orders), %d of %d planted breaks caught" % (
        "ok" if ok else "%d problems" % (len(bad) + len(missed)), len(CASES), len(RECOVERY), len(WAITS), orders,
        n - len(missed), n))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
