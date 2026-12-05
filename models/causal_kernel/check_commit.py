#!/usr/bin/env python3
"""
check_commit.py: the MLS Commit readings (mls.py; rust `mls::commit_head`, `mls::commit_delta`, `mls::branch_standing`,
`mls::key_package_spent_by`), read from the Constitution's checked model formal/mls_commit (MlsCommit.tla, RULE.md).

The group's first epoch `g` holds the leaves d1, d2, d3 of one member. Two roster heads: R0 (no row of a Commit names
the revocation of d3) and R1 (a Commit that names it: its past concludes the removal of d3).

    c1, c2   two Commits on g at R0: a fork                            c3  a Commit on g at R1 that keeps d3: skips the removal
    c4       names c1 and c2, removes d3: decides the fork             c5  names c1 and c2, keeps d3: decides nothing
    c6       removes d3 but extends c3, which does not stand           c7, c8  one Commit each on c1 and on c2 (R0)
    c9       names c7 and c8: decides that fork

Part 1  commit_head: One, Fork, Empty, Waits only where none stands (a waiting Commit is no candidate beside a standing
        one), a Commit with no head or no
        tree or not a Commit, a decided fork, a deciding Commit that does not stand, the rows in reverse.
Part 2  branch_standing.   Part 3  commit_delta.   Part 4  key_package_spent_by (consume-once).
        A Commit names no vouch (CC 5.1): its tree's vouches are the held rows, not those in its past (STANDING).
Part 5  planted breaks (mls.MUT), each of which must change a case's answer; the seven of the TLA model among them.
Part 7  a vouch's end binds only the Commits it is in the past of (M11''), a last-resort KeyPackage (M12): M11.1 to M11.7, M12.1,
        M12.2; the crate fixture mls_m11.json; plants vouch_end_held_whole, vouch_end_unread, last_resort_spent.
Part 8  the joiner reads from its Welcome's Commit (M13): commit_stands_alone, welcome_counts, the starts and the `_from` forms;
        the crate fixture mls_m13.json; plants welcome_reads_ancestry, welcome_kp_unread, start_reads_ancestry, start_free.
Part 6  the group and suite change (M2, mls.py; the crate fixture mls_m2.json, `fixture_m2`): a Commit stands on the mls {gen, suite}
        its head version states, a successor group ends the Commits not in its past, a group once left never returns,
        no going back to the present suite, no suite change in place, two concurrent successors wait; plants commit_mls_unread,
        group_unread, suite_unread, key_package_suite_unread, welcome_tree_unread, end_by_own_past_only, cross_group_prev, group_reused, concurrent_successor_picks, suite_back,
        suite_in_place, welcome_any_signer, welcome_joiner_unseated (M2.1 to M2.14, the suite cases and
        mls.welcome_counts).

    python3 -I check_commit.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import mls as M  # noqa: E402
import check_mls as MC  # noqa: E402

REV = [False]


def conclude(rows):
    rows = list(rows)
    return CK.concluded(CK.kept(rows[::-1] if REV[0] else rows), lambda r, P, past: True)


def commit(id, names, prev=None, further=(), cites=(), leaves=("d1", "d2", "d3"), head=("addp",), at=5, digest=0,
           kind="commit"):
    """An `mls:commit:v1` row. `names` are the rows it names (the vouches and revocations it relies on and the Commits it
    extends); `leaves` None states no tree."""
    return CK.row(id, kind, "a", tuple(names), room="f", head=tuple(head), prev=prev, further=tuple(further),
                  cites=tuple(cites), leaves=None if leaves is None else tuple(leaves), asserted_at=at, digest=digest)


def kp(id):
    return CK.row(id, "key_package", "d1", ())


NV = MC.BN + ("v1", "v2", "v3")
NR = NV + ("rv3",)
# d3's revocation holds its vouches good (`trusted_through`, M10.6): v3, and the vouch for another room v3g of some cases
W = MC.BASE + MC.ALL3 + [dict(MC.RV3, tt=("v3", "v3g"))]
KP = [kp("kp1"), kp("kp2"), kp("kp3")]
C1 = commit("c1", NV, cites=("kp1",), at=5, digest=7)
C2 = commit("c2", NV, cites=("kp1",), at=6, digest=9)
C3 = commit("c3", NR, cites=("kp3",))
C4 = commit("c4", NR + ("c1", "c2"), prev="c1", further=("c2",), cites=("kp2",), leaves=("d1", "d2"))
C5 = commit("c5", NR + ("c1", "c2"), prev="c1", further=("c2",))
C6 = commit("c6", NR + ("c3",), prev="c3", leaves=("d1", "d2"))
C7 = commit("c7", NV + ("c1",), prev="c1")
C8 = commit("c8", NV + ("c2",), prev="c2")
C9 = commit("c9", NV + ("c7", "c8"), prev="c7", further=("c8",))


def world(*cs, extra=()):
    return W + KP + list(extra) + list(cs)


# (name, rows, commits, want): want ("empty",), ("one", id), ("fork", [ids]) or ("wait", id)
HEADS = [
    ("no Commit: the first epoch is the head", world(), [], ("empty",)),
    ("one Commit on g stands", world(C1), ["c1"], ("one", "c1")),
    ("two Commits on one predecessor are both heads", world(C1, C2), ["c1", "c2"], ("fork", ["c1", "c2"])),
    ("a Commit naming both branches decides the fork", world(C1, C2, C4), ["c1", "c2", "c4"], ("one", "c4")),
    ("a deciding Commit that skips the removal decides nothing", world(C1, C2, C5), ["c1", "c2", "c5"],
     ("fork", ["c1", "c2"])),
    ("a Commit that skips a removal concluded in its head's past does not stand", world(C3), ["c3"], ("empty",)),
    ("a standing fork beside a Commit that does not stand", world(C1, C2, C3), ["c1", "c2", "c3"], ("fork", ["c1", "c2"])),
    ("a Commit that removes but stands on one that does not, does not stand", world(C3, C6), ["c3", "c6"], ("empty",)),
    ("the decision stands beside the ones that do not", world(C1, C2, C3, C4, C5, C6), ["c1", "c2", "c3", "c4", "c5", "c6"],
     ("one", "c4")),
    ("a Commit on c1 shadows c1: the other branch stays", world(C1, C2, C7), ["c1", "c2", "c7"], ("fork", ["c2", "c7"])),
    ("a fork of two Commits on the two branches", world(C1, C2, C7, C8), ["c1", "c2", "c7", "c8"], ("fork", ["c7", "c8"])),
    ("a join of the two decides it", world(C1, C2, C7, C8, C9), ["c1", "c2", "c7", "c8", "c9"], ("one", "c9")),
    ("only the Commits named are read", world(C1, C2), ["c1"], ("one", "c1")),
    ("a Commit named that is not held is no candidate: the standing branch is still the head", world(C1), ["c1", "cx"],
     ("one", "c1")),
    ("only a Commit named that is not held waits", world(), ["cx"], ("wait", "cx")),
    ("a stranger's Commit naming a further_prev not held beside a standing branch: that branch is still One",
     world(C1, commit("c4", NR + ("c1",), prev="c1", further=("c2",), leaves=("d1", "d2"))), ["c1", "c4"], ("one", "c1")),
    ("a stranger's Commit naming an unheld prev beside a standing branch: that branch is still One",
     world(C1, commit("c7", NV, prev="zz")), ["c1", "c7"], ("one", "c1")),
    ("a stranger's Commit naming an unheld prev beside a standing fork: the fork stays",
     world(C1, C2, commit("c7", NV, prev="zz")), ["c1", "c2", "c7"], ("fork", ["c1", "c2"])),
    ("a Commit citing a KeyPackage not held does not stand", world(C1, commit("c7", NV, prev="c1", cites=("kpx",))),
     ["c1", "c7"], ("one", "c1")),
    ("only a Commit citing a KeyPackage not held waits on it", world(commit("c7", NV, cites=("kpx",))), ["c7"],
     ("wait", "kpx")),
    ("of two waiting Commits and none standing, the least missing id", world(commit("c7", NV, prev="zz"),
                                                                           commit("c8", NV, prev="yy")), ["c7", "c8"],
     ("wait", "yy")),
    ("a Commit citing a prev not held waits on it", world(commit("c7", NV, prev="zz")), ["c7"], ("wait", "zz")),
    ("a Commit whose roster head is not held waits on it", world(commit("c1", NV, head=("zz",))), ["c1"], ("wait", "zz")),
    ("a Commit on one that waits waits on it too",
     world(commit("c7", NV, prev="c1")), ["c7"], ("wait", "c1")),
    ("a Commit on one that waits is no candidate beside a standing branch",
     world(C2, commit("c7", NV, prev="c1")), ["c2", "c7"], ("one", "c2")),
    ("a Commit stating no head does not stand", world(commit("c1", NV, head=())), ["c1"], ("empty",)),
    ("a Commit stating no tree does not stand", world(commit("c1", NV, leaves=None)), ["c1"], ("empty",)),
    ("a row that is not a Commit does not stand", world(commit("c1", NV, kind="note")), ["c1"], ("empty",)),
    ("a Commit holding a leaf that never had a vouch does not stand", world(commit("c1", NV, leaves=("d1", "zz"))), ["c1"],
     ("empty",)),
    ("a Commit with a smaller tree stands", world(commit("c1", NV, leaves=("d1",))), ["c1"], ("one", "c1")),
    ("a Commit at an instant where a vouch has lapsed holds its leaf wrongly",
     world(commit("c1", NV, at=11)), ["c1"], ("empty",)),
]

# a Commit names no vouch (CC 5.1: "A Commit does not name vouches"): the vouches are held, the tree reader presents them
CN = commit("c10", MC.BN)
WD3 = M.withdraws("wd3", "d3", "v3")
M10C = commit("m10", ("addp",), leaves=("d1",))         # names the room head only: no device's add is in its past
V1U = M.vouch("v1", "d1", "p1", "f", 0, 10)              # v1 naming no voice
V3G = M.vouch("v3g", "d3", "p1", "g", 0, 10, ("a3",))
VN = M.vouch("vn", "nn", "nn", "f", 0, 10)

# (name, rows, commit, want): True, False or ("wait", id)
STANDING = [
    ("a Commit whose vouches are held but not in its past stands", world(CN), "c10", True),
    # M11'' (2026-12-05; as 0.6.12 to 0.6.20 answered False): a held withdrawal that is not in the Commit's past does not end the vouch for it
    ("a held vouch withdrawn (the withdrawal held, not in the Commit's past) still counts for a Commit made before it",
     world(CN, extra=[WD3]), "c10", True),
    ("a Commit that leaves out the withdrawn vouch's leaf stands", world(commit("c10", MC.BN, leaves=("d1", "d2")),
                                                                        extra=[WD3]), "c10", True),
    ("a vouch for another room beside the right one does not change the answer", world(CN, extra=[V3G]), "c10", True),
    ("a vouch for another room only: its leaf is not one", [x for x in W if x["id"] != "v3"] + KP + [V3G, CN], "c10",
     False),
    ("a node key is never a leaf", world(commit("c10", MC.BN, leaves=("nn",)), extra=[VN]), "c10", False),
    ("a vouch held but lapsed at the Commit's instant does not count", world(commit("c10", MC.BN, at=11)), "c10", False),
    ("a Commit on g that realises its head stands", world(C1), "c1", True),
    ("a Commit that skips a concluded removal does not", world(C3), "c3", False),
    ("the deciding Commit stands on two standing branches", world(C1, C2, C4), "c4", True),
    ("a Commit on a Commit that does not stand does not", world(C3, C6), "c6", False),
    ("a deciding Commit that keeps the removed leaf does not", world(C1, C2, C5), "c5", False),
    ("a standing branch need not be a head", world(C1, C2, C4), "c1", True),
    ("a Commit not held waits", world(C1), "cx", ("wait", "cx")),
    ("a Commit naming a Commit not held waits on it", world(C1, commit("c4", NR + ("c1",), prev="c1", further=("c2",),
                                                                        leaves=("d1", "d2"))), "c4", ("wait", "c2")),
    ("a Commit extending an unheld Commit waits on it, before anything else", world(C1, commit("c7", NV, prev="zz",
                                                                                                leaves=None)), "c7",
     ("wait", "zz")),
    ("a row that is not a Commit is not a standing branch", world(commit("c1", NV, kind="note")), "c1", False),
    # M10 (2026-12-04): a device-signed vouch names its roster head (`also.voice`); its member-to-device link is read in the
    # vouch's own past, where the device's self-roster add is, not in the Commit's (which names the room head only)
    ("M10.1 a device-signed vouch naming its roster head: the leaf is live and the Commit holding it stands",
     world(M10C), "m10", True),
    ("M10.2 the same vouch naming no voice: the leaf is not live and the Commit does not stand",
     [x for x in W if x["id"] != "v1"] + KP + [V1U, M10C], "m10", False),
]

# (name, rows, commit, want (adds, removes) or ("wait", id))
DELTAS = [
    ("a Commit on g adds the leaves of its head", world(C1), "c1", (["d1", "d2", "d3"], [])),
    ("the deciding Commit removes what its head concluded", world(C1, C2, C4), "c4", ([], ["d3"])),
    ("a Commit on a Commit at the same head changes nothing", world(C1, C7), "c7", ([], [])),
    ("a Commit extending an unheld Commit waits on it", world(commit("c7", NV, prev="zz")), "c7", ("wait", "zz")),
    ("a Commit not held waits", world(C1), "cx", ("wait", "cx")),
    ("a row that is not a Commit waits", world(commit("c1", NV, kind="note")), "c1", ("wait", "c1")),
    ("the delta is read from the prev, for a Commit that does not stand too", world(C1, C2, C5), "c5", ([], ["d3"])),
]

# (name, rows, commits, package, want ids or ("wait", id))
SPENT = [
    ("a KeyPackage cited by a standing Commit is spent", world(C1), ["c1"], "kp1", ["c1"]),
    ("one cited by no Commit is not", world(C1), ["c1"], "kp3", []),
    ("one cited only by a Commit that does not stand is not spent", world(C3), ["c3"], "kp3", []),
    ("two standing Commits on one KeyPackage are both named", world(C1, C2), ["c1", "c2"], "kp1", ["c1", "c2"]),
    ("only the standing Commits are named", world(C1, C3, C4, C2), ["c1", "c2", "c3", "c4"], "kp2", ["c4"]),
    ("a Commit not read does not spend", world(C1, C2), ["c2"], "kp1", ["c2"]),
    ("a Commit named that is not held does not spend", world(C1), ["c1", "cx"], "kp1", ["c1"]),
    ("a citing Commit that waits does not spend",
     world(commit("c4", NR + ("c1",), prev="c1", further=("c2",), cites=("kp2",), leaves=("d1", "d2")), C1), ["c4"], "kp2",
     []),
    ("a Commit citing a KeyPackage not held does not stand, so spends nothing",
     world(commit("c7", NV, prev="c1", cites=("kpx", "kp2")), C1), ["c7"], "kp2", []),
    ("a Commit that waits but does not cite is not read", world(C1, commit("c4", NR + ("c1",), prev="c1", further=("c2",),
                                                                           leaves=("d1", "d2"))), ["c1", "c4"], "kp1",
     ["c1"]),
]


# ---- Part 6: the group and suite change (M2) -- not in fixture() ----------------------------------------------------
def mv(gen, suite):
    return {"gen": gen, "suite": suite}


def rh(id, names, gen, suite, at=6):
    """A roster head version row of the room carrying `mls: {gen, suite}`."""
    return CK.row(id, "roster_head", "a", tuple(names), head=("addp",), asserted_at=at, mls=mv(gen, suite))


def mc(id, names, gen, suite, head=("addp",), call=None, tree=None, **kw):
    """A Commit stating `mls: {gen, suite}` and, for a call, `call` (an opaque string)."""
    r = dict(commit(id, names, head=head, leaves=kw.pop("leaves", ("d1",)), **kw), mls=mv(gen, suite))
    if call is not None:
        r["call"] = call
    if tree is not None:
        r["tree"] = tree
    return r


def without(row, key):
    return {k: v for k, v in row.items() if k != key}


def kpg(id, suite=None):
    """A KeyPackage stating `suite` (M9); none stated if `suite` is None."""
    return dict(kp(id), suite=suite) if suite is not None else kp(id)


S0, S1 = M.S0, M.S1
H1 = dict(MC.ADDP, mls=mv(1, S0))                                     # the room's first roster head: its seat row
H1_NOMLS = MC.ADDP                                                    # a head version stating no `mls`
W2 = [H1 if x["id"] == "addp" else x for x in W] + KP + [kpg("kg1", S0), kpg("kg2", S1), kpg("kgn")]
H2 = rh("h2", ("addp",), 2, S1)
H2A, H2B = rh("h2a", ("addp",), 2, S1), rh("h2b", ("addp",), 3, S1)
G1C = mc("g1", NV, 1, S0)                                             # a gen 1 Commit on H1
H2P = rh("h2", ("addp", "g1"), 2, S1)                                 # H2 naming the gen 1 Commit: it is in H2's past
WEL = lambda id, signer, sub, c: CK.row(id, "welcome", signer, (c,), sub=sub, cites=c)


def w2(*xs, base=None):
    return (base or W2) + list(xs)


NV2 = NV + ("h2",)
M2 = [
    ("M2.1 a Commit of the head's group and suite stands", w2(G1C), "g1", True),
    ("M2.2 a Commit of another gen than its head states does not stand", w2(mc("g1", NV, 2, S0)), "g1", False),
    ("M2.2b a Commit stating no mls does not stand", w2(without(G1C, "mls")), "g1", False),
    ("M2.3 a Commit of another suite than its head states does not stand", w2(mc("g1", NV, 1, S1)), "g1", False),
    ("M2.4 a head version stating no mls: no Commit on it stands", w2(G1C, base=[H1_NOMLS if x["id"] == "addp" else x
                                                                         for x in W2]), "g1", False),
    ("M2.5 a G1 Commit in the successor head's past stands", w2(G1C, H2P), "g1", True),
    ("M2.6 a G1 Commit concurrent with the successor head, for a reader holding it, does not stand", w2(G1C, H2), "g1",
     False),
    ("M2.6b the same world without the successor head held: it stands", w2(G1C), "g1", True),
    ("M2.7 a G1 Commit that has the successor head in its past does not stand", w2(mc("g1", NV2, 1, S0), H2), "g1", False),
    ("M2.8a a G2 Commit on the successor head, no prev, stands", w2(mc("g2", NV2, 2, S1, head=("h2",)), H2), "g2", True),
    ("M2.8b a call Commit whose prev is a chat Commit of the same gen does not stand",
     w2(mc("g2", NV2, 2, S1, head=("h2",)), H2, mc("g3", NV2 + ("g2",), 2, S1, head=("h2",), prev="g2", call="k1")), "g3",
     False),
    ("M2.8e a call Commit whose prev is a Commit of the same call stands",
     w2(mc("g2", NV2, 2, S1, head=("h2",), call="k1"), H2, mc("g3", NV2 + ("g2",), 2, S1, head=("h2",), prev="g2",
                                                              call="k1")), "g3", True),
    ("M2.8d a gen 2 Commit extending a gen 1 Commit does not stand", w2(G1C, H2P, mc("g2", NV2 + ("g1",), 2, S1, head=("h2",),
                                                                              prev="g1")), "g2", False),
    ("M2.9 a Commit of suite S1 citing a KeyPackage of S0 does not stand", w2(H2, mc("g2", NV2, 2, S1, head=("h2",),
                                                                        cites=("kg1",))), "g2", False),
    ("M2.9b the same citing a KeyPackage of S1 stands", w2(H2, mc("g2", NV2, 2, S1, head=("h2",), cites=("kg2",))), "g2", True),
    ("M2.9d a Commit citing a KeyPackage that states no suite does not stand",
     w2(H2, mc("g2", NV2, 2, S1, head=("h2",), cites=("kgn",))), "g2", False),
    ("M2.10 a head of a lower gen than one in its past is ill-formed: no Commit on it stands",
     w2(rh("h2", ("addp",), 2, S0), rh("h3", ("h2",), 1, S0), mc("g1b", NV + ("h3",), 1, S0, head=("h3",))), "g1b", False),
    ("M2.10b the same head stating a suite too: no Commit on it stands (also ill-formed in place)",
     w2(H2, rh("h3", ("h2",), 1, S1), mc("g1b", NV + ("h3",), 1, S1, head=("h3",))), "g1b", False),
    ("M2.11a a Commit of the one concurrent successor waits", w2(H2A, H2B, mc("c2a", NV + ("h2a",), 2, S1, head=("h2a",))),
     "c2a", ("wait", "h2a")),
    ("M2.11b a Commit of the other concurrent successor waits too",
     w2(H2A, H2B, mc("c2b", NV + ("h2b",), 3, S1, head=("h2b",))), "c2b", ("wait", "h2a")),
    ("M2.11f two concurrent versions of one gen and different suites: a Commit of either waits",
     w2(rh("h2a", ("addp",), 2, S0), rh("h2b", ("addp",), 2, S1), mc("c2a", NV + ("h2a",), 2, S0, head=("h2a",))), "c2a",
     ("wait", "h2a")),
    ("M2.11c a head descending from both, of the higher gen: a Commit of it stands",
     w2(H2A, H2B, rh("h4", ("h2a", "h2b"), 3, S1), mc("c4", NV + ("h4",), 3, S1, head=("h4",))), "c4", True),
    ("M2.11e a head descending from both but of the lower gen is ill-formed: no Commit on it stands",
     w2(H2A, H2B, rh("h4", ("h2a", "h2b"), 2, S1), mc("c4", NV + ("h4",), 2, S1, head=("h4",))), "c4", False),
    ("M2.13 a head keeping its gen but stating S1: no suite change in place",
     w2(rh("h2", ("addp",), 1, S1), mc("c2", NV2, 1, S1, head=("h2",))), "c2", False),
    ("M2.14a a reader holding H2: a G1 Commit authored after it (not in its past) does not stand",
     w2(H2, mc("g1late", NV, 1, S0)), "g1late", False),
    ("M2.14b a G2 Commit not held changes nothing for a G1 Commit in H2's past", w2(G1C, H2P), "g1", True),
    ("M2.d1 a head after S1 stating S0 (a later gen): no going back",
     w2(H2, rh("h3", ("h2",), 3, S0), mc("c3", NV + ("h3",), 3, S0, head=("h3",))), "c3", False),
    ("M2.d2 a head stating a suite that is not S0 or S1 is ill-formed",
     w2(rh("h2", ("addp",), 2, 9), mc("c2", NV2, 2, 9, head=("h2",))), "c2", False),
    ("M2.d3 a head stating a later gen and the same suite is well-formed",
     w2(rh("h2", ("addp",), 2, S0), mc("c2", NV2, 2, S0, head=("h2",))), "c2", True),
]
M2_HEADS = [
    ("M2.14c commit_head over a held Commit and one not held: the held one in H2's past is the head",
     w2(G1C, H2P), ["g1", "cx"], ("one", "g1")),
    ("M2.11d commit_head with two waiting successors and none standing waits, never picks",
     w2(H2A, H2B, mc("c2a", NV + ("h2a",), 2, S1, head=("h2a",)), mc("c2b", NV + ("h2b",), 3, S1, head=("h2b",))),
     ["c2a", "c2b"], ("wait", "h2a")),
]
M2_SPENT = [
    ("M2.9c a KeyPackage of S0 is spent only by the S0 Commit among two citing it",
     w2(H2P, mc("g1", NV, 1, S0, cites=("kg1",)), mc("g2", NV2, 2, S1, head=("h2",), cites=("kg1",))),
     ["g1", "g2"], "kg1", ["g1"]),
]
# (name, rows, welcome, want)
# (M13: a counting Welcome's Commit cites a KeyPackage signed by the joiner's device, here the joiner p1)
KJ0, KJ1 = dict(kpg("kj0", S0), signer="p1"), dict(kpg("kj1", S1), signer="p1")
G1K = mc("g1", NV, 1, S0, cites=("kj0",))
M2_WELCOME = [
    ("M2.12a a Welcome by the committer for a seated joiner, citing a standing Commit, counts",
     w2(G1K, KJ0, WEL("w1", "a", "p1", "g1")), "w1", True),
    ("M2.12b a Welcome whose signer is not the committer does not count", w2(G1K, KJ0, WEL("w1", "b", "p1", "g1")), "w1", False),
    ("M2.12c a Welcome for a joiner not seated at the Commit's head does not count",
     w2(G1K, dict(KJ0, signer="zz"), WEL("w1", "a", "zz", "g1")), "w1", False),
    ("M2.12d a Welcome citing a Commit that does not stand does not count",
     w2(mc("g1", NV, 2, S0), WEL("w1", "a", "p1", "g1")), "w1", False),
    ("M2.12f a Welcome citing an S1 Commit that names no tree does not count",
     w2(H2, KJ1, mc("g2", NV2, 2, S1, head=("h2",), cites=("kj1",)), WEL("w1", "a", "p1", "g2")), "w1", False),
    ("M2.12g a Welcome citing an S1 Commit that names its tree counts",
     w2(H2, KJ1, mc("g2", NV2, 2, S1, head=("h2",), tree=True, cites=("kj1",)), WEL("w1", "a", "p1", "g2")), "w1", True),
    ("M2.12e a Welcome citing a Commit not held waits on it", w2(CK.row("w1", "welcome", "a", (), sub="p1", cites="cx")), "w1", ("wait", "cx")),
]


# ---- Part 7: a vouch's end binds only the Commits it is in the past of (M11''), a last-resort KeyPackage (M12) ----------
V3R = M.vouch("v3r", "d3", "p1", "f", 6, 20, ("a3", "v3"))     # replaces v3 (v3 is in its past); begins after C1's instant
V3B = M.vouch("v3b", "d3", "p1", "f", 0, 10, ("a3", "v3"))     # replaces v3, live over the instants read
V3C = M.vouch("v3c", "d3", "p1", "f", 0, 10, ("a3",))          # a fresh vouch of the device, replacing nothing
WNR = [x for x in W if x["id"] != "rv3"]                       # d3 not revoked: a fresh vouch of it is a live one (M10.5)
KPL = dict(kp("kl"), last_resort=True)
KPN = kp("kn")
LR1, LR2 = commit("l1", NV, cites=("kl", ), at=5, digest=7), commit("l2", NV, cites=("kl",), at=6, digest=9)
LN1, LN2 = commit("l1", NV, cites=("kn",), at=5, digest=7), commit("l2", NV, cites=("kn",), at=6, digest=9)
M11 = [
    ("M11.1 a Commit made before the withdrawal, carrying the leaf: stands for a reader holding the withdrawal",
     world(C1, commit("m111", NV + ("c1",), prev="c1", at=6), extra=[WD3]), "m111", True),
    ("M11.2 a Commit citing the withdrawal and still carrying the leaf does not stand",
     world(commit("m112", NV + ("wd3",)), extra=[WD3]), "m112", False),
    ("M11.3 a Commit citing the withdrawal and removing the leaf stands, with its prev chain",
     world(C1, commit("m113", NV + ("wd3", "c1"), prev="c1", leaves=("d1", "d2"), at=6), extra=[WD3]), "m113", True),
    ("M11.4 a replacing vouch beginning after an earlier Commit's instant, not in its past: the Commit still stands",
     world(C1, extra=[V3R]), "c1", True),
    ("M11.6 Edge's order: a fresh vouch while the old one is in force, then the old one withdrawn, a Commit citing the "
     "withdrawal: every Commit stands",
     WNR + KP + [V3B, WD3, C1, commit("m116b", NV + ("c1", "v3b"), prev="c1", at=6),
                 commit("m116c", NV + ("m116b", "v3b", "wd3"), prev="m116b", at=7)], "m116c", True),
    ("M11.7 the stranded device: a fresh vouch and a KeyPackage, the withdrawal cited, the leaf Added again: stands",
     WNR + KP + [V3C, WD3, C1, commit("m117", NV + ("c1", "wd3", "v3c"), prev="c1", cites=("kp3",), at=6)], "m117", True),
]
M11_HEADS = [
    ("M11.3h the room's head after the withdrawal is the Commit that cites it and removes the leaf",
     world(C1, commit("m113", NV + ("wd3", "c1"), prev="c1", leaves=("d1", "d2"), at=6), extra=[WD3]),
     ["c1", "m113"], ("one", "m113")),
    ("M11.5 the room's head after the withdrawal, no Commit citing it yet: the last Commit carrying the leaf",
     world(C1, commit("m115", NV + ("c1",), prev="c1", at=6), extra=[WD3]), ["c1", "m115"], ("one", "m115")),
]
M12_SPENT = [
    ("M12.1 a last-resort KeyPackage cited by two standing Commits is not spent", world(LR1, LR2, extra=[KPL]),
     ["l1", "l2"], "kl", []),
    ("M12.2 the same KeyPackage without last_resort is spent by both (consume-once, as before)",
     world(LN1, LN2, extra=[KPN]), ["l1", "l2"], "kn", ["l1", "l2"]),
]


# (name, rows, commits, package, want): whether the store serves the KeyPackage (M12); rows built without the shared KP
KSO = dict(CK.row("ko", "key_package", "d1", ()))
KSL = dict(CK.row("kl", "key_package", "d1", ()), last_resort=True)
CS1 = commit("s1", NV, cites=("ko",), at=5, digest=7)
CS2 = commit("s2", NV, cites=("kl",), at=6, digest=9)
M12_SERVED = [
    ("M12.3 the device has an unspent ordinary KeyPackage: its last-resort one is not served", W + [KSO, KSL], [], "kl",
     False),
    ("M12.4 the ordinary one spent: the last-resort one is served, and still served after it is used once",
     W + [KSO, KSL, CS1, CS2], ["s1", "s2"], "kl", True),
    ("M12.5 an ordinary KeyPackage, once spent, is not served", W + [KSO, KSL, CS1], ["s1"], "ko", False),
]


# ---- Part 8: the joiner reads from its Welcome's Commit (M13) ---------------------------------------------------------
# The joiner is the seated p1 (and p2 for M13.9), its device key its own; a start is a Commit the joiner holds a counting
# Welcome for, whose prev (an earlier epoch) it does not hold.
ADDP2 = M.ST.offer("addp2", "a", "p2", "member", "f", "group", ("addp",), head=("addp",), cosigners=("p2", "a", "b"))
H1B = dict(ADDP2, mls=mv(1, S0))
KJ2 = dict(kpg("kj2", S0), signer="p2")
W13 = [H1 if x["id"] == "addp" else x for x in W] + KP + [KJ0, KJ2, H1B]
STA = mc("st", NV, 1, S0, prev="gp", cites=("kj0",))               # a start: its prev gp is not held
STB = mc("st2", NV, 1, S0, prev="gq", cites=("kj0",))
STP = mc("sq", NV + ("addp2",), 1, S0, prev="gq", cites=("kj2",), head=("addp2",))
LA = mc("l1", NV + ("st",), 1, S0, prev="st")                      # extends the start; no ancestor of st held
LB = mc("l2", NV + ("st2",), 1, S0, prev="st2")
GA = mc("g0", NV, 1, S0)                                          # a branch whose ancestors all stand by the full reading
GB = mc("g1", NV + ("g0",), 1, S0, prev="g0", leaves=("d1", "d2"))
W1 = lambda id, sub, c: WEL(id, "a", sub, c)
DEC = mc("dec", NV + ("addp2", "st", "sq"), 1, S0, prev="st", further=("sq",), head=("addp2",))


DM = mc("dm", NV, 1, S0, prev="ghost", further=("g1",), cites=("kj0",))       # D: an unheld prev, further_prev the real head
DM0 = mc("dm", NV, 1, S0, prev="ghost", cites=("kj0",))
D13 = mc("d13", NV, 1, S0, prev="gp", further=("x1",), cites=("kj0",))      # a start naming another start's extension
X13 = mc("x1", NV + ("addp2", "sq"), 1, S0, prev="sq", head=("addp2",))
# M13' worlds: the reader Bob is the device p1, a leaf of the trees (LV) under the vouch vp1 (and a fresh vouch vp1b placed
# before his withdrawal wdp of vp1); his acceptance acb is a row, in the past of g0
LV = ("d1", "d2", "d3", "p1")
NVA = NV + ("acb",)
VP1 = M.vouch("vp1", "p1", "p1", "f", 0, 10, ("S",))
VP1B = M.vouch("vp1b", "p1", "p1", "f", 0, 10, ("S",))
ACB = M.ST.accept("acb", "p1", "addp", ("addp",))
WDP = M.withdraws("wdp", "p1", "vp1")
WB = W13 + [VP1, VP1B, ACB, WDP]
B0 = mc("g0", NVA, 1, S0, leaves=LV)                                    # Bob in the tree
B1 = mc("g1", NVA + ("g0",), 1, S0, prev="g0", leaves=LV)               # the line he follows by the full reading
BX = mc("x", NVA + ("g0",), 1, S0, prev="g0", leaves=LV)
BY = mc("y", NVA + ("g0",), 1, S0, prev="g0", leaves=None)               # held, no tree: does not stand for Bob
BZ = mc("z", NVA + ("y",), 1, S0, prev="y", leaves=None)
BR = mc("r", NVA + ("z", "wdp"), 1, S0, prev="z", cites=("kj0",), leaves=LV)   # R: wd in its past, Adds Bob from a fresh KeyPackage
BR0 = mc("r", NVA + ("z",), 1, S0, prev="z", cites=("kj0",), leaves=LV)        # the same without wd in its past
BL = mc("l", NVA + ("r", "wdp"), 1, S0, prev="r", leaves=LV)
BDA = mc("dm", NVA + ("l",), 1, S0, prev="ghost", further=("l",), cites=("kj0",), leaves=LV)   # D names L (A3)
BDB = mc("dm", NVA + ("wdp",), 1, S0, prev="ghost", cites=("kj0",), leaves=LV)               # D names nothing of Bob's line (18b)
BU = dict(mc("u", NVA + ("r", "wdp"), 1, S0, prev="r", leaves=LV), signer="p1")              # Bob's own Update on R
BU2 = mc("u2", NVA + ("r",), 1, S0, prev="r", leaves=LV)
BU3 = mc("u3", NVA + ("u2",), 1, S0, prev="u2", leaves=LV)
BR2 = mc("r2", NVA + ("r", "wdp"), 1, S0, prev="r", cites=("kj0",), leaves=LV)               # M13.19: a second re-add
BREAL = dict(mc("b1", NVA + ("x",), 1, S0, prev="x", leaves=LV), signer="p1")                # Bob's Commit on the real head
# the removed member re-admitted: g1 removes p1 (stands), g2 and g3 held with no tree, a new acceptance, A Adds p1
RG1 = mc("g1", NVA + ("g0",), 1, S0, prev="g0", leaves=("d1", "d2", "d3"))
RG2 = mc("g2", NVA + ("g1",), 1, S0, prev="g1", leaves=None)
RG3 = mc("g3", NVA + ("g2",), 1, S0, prev="g2", leaves=None)
ACB2 = M.ST.accept("acb2", "p1", "addp", ("addp",))
RA = mc("a", NVA + ("g3", "acb2"), 1, S0, prev="g3", cites=("kj0",), leaves=LV)
RA0 = mc("a", NVA + ("g3",), 1, S0, prev="g3", cites=("kj0",), leaves=LV)


def w13(*xs):
    return W13 + list(xs)


# (name, rows, me, commit, want): branch_standing_from
M13 = [
    ("M13.4s a later Commit extending the start, no ancestor held, stands for the joiner",
     w13(STA, W1("w1", "p1", "st"), LA), ["p1"], "l1", True),
    ("M13.5 (M13': no start beside a fully standing branch of that gen) a Commit whose ancestors stand by the full reading stands",
     w13(STA, W1("w1", "p1", "st"), GA, GB), ["p1"], "g1", True),
    ("M13.5b one whose ancestor is not held does not stand: it waits on it",
     w13(STA, W1("w1", "p1", "st"), mc("u1", NV, 1, S0, prev="zz")), ["p1"], "u1", ("wait", "zz")),
    ("M13.7 no counting Welcome for the joiner (the Welcome is for another device): the same later Commit does not stand",
     w13(STA, W1("w1", "p2", "st"), LA), ["p1"], "l1", ("wait", "gp")),
    ("M13.8 two counting Welcomes: a Commit extending the first start stands", 
     w13(STA, STB, W1("w1", "p1", "st"), W1("w2", "p1", "st2"), LA, LB), ["p1"], "l1", True),
    ("M13.8b a Commit extending the second start stands",
     w13(STA, STB, W1("w1", "p1", "st"), W1("w2", "p1", "st2"), LA, LB), ["p1"], "l2", True),
    ("M13.9 two keys, two starts on two branches: a deciding Commit naming both stands with me = both",
     w13(STA, STP, W1("w1", "p1", "st"), W1("w2", "p2", "sq"), DEC), ["p1", "p2"], "dec", True),
    ("M13.9a the same with me = the first key alone: it does not stand",
     w13(STA, STP, W1("w1", "p1", "st"), W1("w2", "p2", "sq"), DEC), ["p1"], "dec", ("wait", "gq")),
    ("M13.11s D with an unheld prev, beside a fully standing branch, waits on the prev",
     w13(GA, GB, DM, W1("wm", "p1", "dm")), ["p1"], "dm", ("wait", "ghost")),
    ("M13.11t the same without further_prev",
     w13(GA, GB, DM0, W1("wm", "p1", "dm")), ["p1"], "dm", ("wait", "ghost")),
    ("M13.9b the same with me = the second key alone: it does not stand",
     w13(STA, STP, W1("w1", "p1", "st"), W1("w2", "p2", "sq"), DEC), ["p2"], "dec", ("wait", "gp")),
]
M13_HEADS = [
    ("M13.4 the head for the joiner is the later Commit extending the start",
     w13(STA, W1("w1", "p1", "st"), LA), ["p1"], ["st", "l1"], ("one", "l1")),
    ("M13.6 (M13', changed from a fork) a Welcome onto a branch beside a fully standing branch of that gen: no start, the head is g1",
     w13(STA, W1("w1", "p1", "st"), GA, GB), ["p1"], ["st", "g1"], ("one", "g1")),
    ("M13.6b a Welcome onto a branch nobody extends, beside another start: a fork",
     w13(STA, STB, W1("w1", "p1", "st"), W1("w2", "p1", "st2")), ["p1"], ["st", "st2"], ("fork", ["st", "st2"])),
    ("M13.11o (p1 in no tree, no acceptance row placed) a member reading g0 <- g1 in full: a Commit with an unheld prev naming g1 is no start; the head is g1",
     w13(GA, GB, DM, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.11bo the same without further_prev: the head is g1",
     w13(GA, GB, DM0, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.12 a joiner holding nothing of gen 1 but D and its Welcome: D is a start, the head is D (the insider case, recorded)",
     w13(DM, W1("wm", "p1", "dm")), ["p1"], ["dm"], ("one", "dm")),
    ("M13.12b the same with g0 and g1 held: no start, the head is g1",
     w13(GA, GB, DM, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.13 a start that stands only as a start shadows none of what it names: a Commit standing by recursion from another "
     "start stays a head",
     w13(D13, STP, X13, W1("w1", "p1", "d13"), W1("w2", "p2", "sq")), ["p1", "p2"], ["d13", "x1"], ("fork", ["d13", "x1"])),
]
WSTR = M.withdraws("wdz", "z", "vp1")                                   # a stranger's withdrawal of Bob's vouch
EE = mc("e", NVA + ("x", "wdp"), 1, S0, prev="x", leaves=LV)           # stands by the full reading, carries Bob's leaf, wd in its past
DA = mc("dm", NVA + ("g1",), 1, S0, prev="ghost", further=("g1",), cites=("kj0",), leaves=LV)
DA0 = mc("dm", NVA, 1, S0, prev="ghost", cites=("kj0",), leaves=LV)
DB = mc("dm", NVA, 1, S0, prev="ghost", further=("g1",), cites=("kj0",), leaves=LV)
DST = mc("dm", NVA, 1, S0, prev="ghost", cites=("kj0",), leaves=LV)
MST = mc("st", NVA, 1, S0, prev="gp", cites=("kj0",), leaves=LV)
MU = dict(mc("u", NVA + ("st",), 1, S0, prev="st", leaves=LV), signer="p1")
MG0 = mc("g0", NV, 1, S0, leaves=("d1", "d2", "d3"))
NOTREE0 = mc("g0", NVA, 1, S0, leaves=None)
NOTREE1 = mc("g1", NVA + ("g0",), 1, S0, prev="g0", leaves=None)
WBW = lambda *xs: WB + list(xs)
M13_HEADS += [
    ("M13.11 (A) Bob follows g0 <- g1 by the full reading, his acceptance in g1's past: D (prev ghost, further g1) is no start; head g1",
     WBW(B0, B1, DA, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.11b (A) the same without further_prev: no start; head g1",
     WBW(B0, B1, DA0, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.12c (B) Carol holds only D and its Welcome: a start by (a); head D (the insider limit)",
     WBW(DB, W1("wm", "p1", "dm")), ["p1"], ["dm"], ("one", "dm")),
    ("M13.16 (B2) Mallory's start dm, then an honest W2 on st2 whose prev Carol lacks: W2 makes a start too; a fork",
     WBW(DST, mc("st2", NV, 1, S0, prev="gq", cites=("kj0",)), W1("wm", "p1", "dm"), W1("w2", "p1", "st2")), ["p1"],
     ["dm", "st2"], ("fork", ["dm", "st2"])),
    ("M13.14 the stranded world (Y and Z held with no tree), no withdrawal in R's past: no start; head X",
     WBW(B0, BX, BY, BZ, BR0, W1("wr", "p1", "r")), ["p1"], ["g0", "x", "y", "z", "r"], ("one", "x")),
    ("M13.14b the same with Bob's withdrawal in R's past: R is a start by (b-wd), and shadows nothing: fork [R, X]",
     WBW(B0, BX, BY, BZ, BR, W1("wr", "p1", "r")), ["p1"], ["g0", "x", "y", "z", "r"], ("fork", ["r", "x"])),
    ("M13.18 (A3) R re-adds Bob, L extends R, D names L: W_D makes no start (b1); the head is as without W_D, fork [L, X]",
     WBW(B0, BX, BY, BZ, BR, BL, BDA, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "l", "dm"], ("fork", ["l", "x"])),
    ("M13.18b D names nothing of Bob's line and cites wd1, before Bob's Update: D is a start, shadows nothing: fork [D, R, X]",
     WBW(B0, BX, BY, BZ, BR, BDB, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "dm"], ("fork", ["dm", "r", "x"])),
    ("M13.18r the same with Bob's own Commit on the real head, not naming D: a head beside the starts",
     WBW(B0, BX, BY, BZ, BR, BDB, BREAL, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "dm", "b1"], ("fork", ["b1", "dm", "r"])),
    ("M13.18bu the same after Bob's Update U (wd1 in its past): no start for D (b3), and R stops being one: head X",
     WBW(B0, BX, BY, BZ, BR, BDB, BU, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "u", "dm"], ("one", "x")),
    ("M13.18u U loses a race (U2 on R, U3 on U2, nothing on U): U is held and b3 reads it: no start for D; head X",
     WBW(B0, BX, BY, BZ, BR, BDB, BU, BU2, BU3, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "u", "u2", "u3", "dm"], ("one", "x")),
    ("M13.19 one withdrawal, one re-add: R2 on R also Adds Bob; W_R2 makes no start; fork [R2, X]",
     WBW(B0, BX, BY, BZ, BR, BR2, W1("wr", "p1", "r"), W1("wr2", "p1", "r2")), ["p1"],
     ["g0", "x", "y", "z", "r", "r2"], ("fork", ["r2", "x"])),
    ("M13.20 a removed member re-admitted by an ordinary Add with a new acceptance: a start by (b-acc); fork [A, g1]",
     WBW(B0, RG1, RG2, RG3, ACB2, RA, W1("wa", "p1", "a")), ["p1"], ["g0", "g1", "g2", "g3", "a"], ("fork", ["a", "g1"])),
    ("M13.20x the same with no new acceptance: no start (the old acceptance is answered by g0); head g1 (a start under (a'))",
     WBW(B0, RG1, RG2, RG3, RA0, W1("wa", "p1", "a")), ["p1"], ["g0", "g1", "g2", "g3", "a"], ("one", "g1")),
    ("M13.21 a second device holding the group's rows with no trees reads nothing as standing: (a) holds, D is a start",
     WBW(NOTREE0, NOTREE1, DST, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "dm")),
    ("M13.22 a member joined by start st (acceptance in st's past), a ghost D with it in its past, before M's Update: both starts",
     WBW(MG0, MST, DST, W1("ws", "p1", "st"), W1("wd", "p1", "dm")), ["p1"], ["g0", "st", "dm"], ("fork", ["dm", "g0", "st"])),
    ("M13.22u the same after M's Update on st: no start for D (b3), and st stops being one: head g0",
     WBW(MG0, MST, DST, MU, W1("ws", "p1", "st"), W1("wd", "p1", "dm")), ["p1"], ["g0", "st", "u", "dm"], ("one", "g0")),
    ("M13.23 an ask by a stranger (a withdrawal of Bob's vouch signed by z) is no ask: no start; head g1",
     WBW(B0, B1, WSTR, mc("dm", NVA + ("wdz",), 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wm", "p1", "dm")),
     ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.24 a Commit E standing by the full reading, carrying Bob's leaf with wd1 in its past, outside D's past, answers the ask",
     WBW(B0, BX, EE, mc("dm", NVA + ("wdp",), 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wm", "p1", "dm")),
     ["p1"], ["g0", "x", "e", "dm"], ("one", "e")),
]
M13 += [
    ("M13.11s (A) D with an unheld prev beside the fully standing line waits on it", WBW(B0, B1, DA, W1("wm", "p1", "dm")),
     ["p1"], "dm", ("wait", "ghost")),
    ("M13.14c the stranded world, no wd: R does not stand for Bob (Z does not)",
     WBW(B0, BX, BY, BZ, BR0, W1("wr", "p1", "r")), ["p1"], "r", False),
    ("M13.14d the stranded world with wd in R's past: R stands for Bob, a start by (b-wd)",
     WBW(B0, BX, BY, BZ, BR, W1("wr", "p1", "r")), ["p1"], "r", True),
    ("M13.18s Bob's own Commit on the real head stands for Bob (the from reading)",
     WBW(B0, BX, BY, BZ, BR, BDB, BREAL, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"], "b1", True),
    ("M13.18t the same for Alice (me empty: the plain reading)",
     WBW(B0, BX, BY, BZ, BR, BDB, BREAL, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), [], "b1", True),
    ("M13.19s R2 stands for Bob by recursion from R",
     WBW(B0, BX, BY, BZ, BR, BR2, W1("wr", "p1", "r"), W1("wr2", "p1", "r2")), ["p1"], "r2", True),
    ("M13.20s A stands for the re-admitted member as a start",
     WBW(B0, RG1, RG2, RG3, ACB2, RA, W1("wa", "p1", "a")), ["p1"], "a", True),
]
M13_DELTA = [
    ("M13.10 a start's delta is from its own tree", w13(STA, W1("w1", "p1", "st"), LA), ["p1"], "st", (["d1"], [])),
    ("M13.10b a Commit on the start: the delta as commit_delta reads it", w13(STA, W1("w1", "p1", "st"), LA), ["p1"], "l1",
     ([], [])),
]
M13_DELTA += [
    ("M13.14e R (a start with prev Z held): the plain delta", WBW(B0, BX, BY, BZ, BR, W1("wr", "p1", "r")), ["p1"], "r", ([], [])),
    ("M13.18d D (a start, prev ghost not held): its own tree", WBW(B0, BX, BY, BZ, BR, BDB, W1("wr", "p1", "r"), W1("wd", "p1", "dm")),
     ["p1"], "dm", (["d1", "d2", "d3", "p1"], [])),
]
# (name, rows, welcome, want): welcome_counts
M13_WELCOME = [
    ("M13.1 a Welcome for the joiner, only the cited Commit, its head and its KeyPackage held: it counts",
     w13(STA, W1("w1", "p1", "st")), "w1", True),
    ("M13.2 the cited Commit does not cite the joiner's KeyPackage: it does not count",
     w13(mc("st", NV, 1, S0, prev="gp"), W1("w1", "p1", "st")), "w1", False),
    ("M13.3 the cited Commit's tree carries a leaf removed in its head's past: it does not count",
     w13(mc("st", NR, 1, S0, prev="gp", cites=("kj0",), leaves=("d1", "d2", "d3")), W1("w1", "p1", "st")), "w1", False),
]


def m13_answers():
    out = [M.welcome_counts(conclude(rows), "f", w) for _, rows, w, _ in M13_WELCOME]
    out += [M.branch_standing_from(conclude(rows), "f", me, c) for _, rows, me, c, _ in M13]
    out += [M.commit_head_from(conclude(rows), "f", me, cs) for _, rows, me, cs, _ in M13_HEADS]
    out += [M.commit_delta_from(conclude(rows), "f", me, c) for _, rows, me, c, _ in M13_DELTA]
    return out


def m13_wants():
    return [norm(c[-1]) for c in M13_WELCOME + M13 + M13_HEADS + M13_DELTA]


def m13_names():
    return [c[0] for c in M13_WELCOME + M13 + M13_HEADS + M13_DELTA]


def m13_problems():
    out = []
    REV[0] = False
    fwd = [norm(a) for a in m13_answers()]
    REV[0] = True
    try:
        if [norm(a) for a in m13_answers()] != fwd:
            out.append("M13 ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for n, g, w in zip(m13_names(), fwd, m13_wants()):
        if g != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    return out


M13_PLANTS = ["welcome_reads_ancestry", "welcome_kp_unread", "start_reads_ancestry", "start_free", "start_shadows", "member_starts",
              "joiner_reads_heads", "asked_unread", "asked_any_signer", "asked_reused", "asked_answer_by_full_only",
              "asked_own_commit_unread", "asked_own_commit_standing", "asked_acceptance_unread"]


def m11_answers():
    out = [M.branch_standing(conclude(rows), "f", c) for _, rows, c, _ in M11]
    out += [M.commit_head(conclude(rows), "f", cs) for _, rows, cs, _ in M11_HEADS]
    out += [M.key_package_spent_by(conclude(rows), "f", cs, p) for _, rows, cs, p, _ in M12_SPENT]
    out += [M.key_package_served(conclude(rows), "f", cs, p) for _, rows, cs, p, _ in M12_SERVED]
    return out


def m11_wants():
    return [norm(c[-1]) for c in M11 + M11_HEADS + M12_SPENT + M12_SERVED]


def m11_names():
    return [c[0] for c in M11 + M11_HEADS + M12_SPENT + M12_SERVED]


def m11_problems():
    out = []
    REV[0] = False
    fwd = [norm(a) for a in m11_answers()]
    REV[0] = True
    try:
        if [norm(a) for a in m11_answers()] != fwd:
            out.append("M11 ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for n, g, w in zip(m11_names(), fwd, m11_wants()):
        if g != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    return out


M11_PLANTS = ["vouch_end_held_whole", "vouch_end_unread", "last_resort_spent", "last_resort_always_served"]


def m2_answers():
    out = [M.branch_standing(conclude(rows), "f", c) for _, rows, c, _ in M2]
    out += [M.commit_head(conclude(rows), "f", cs) for _, rows, cs, _ in M2_HEADS]
    out += [M.key_package_spent_by(conclude(rows), "f", cs, p) for _, rows, cs, p, _ in M2_SPENT]
    out += [M.welcome_counts(conclude(rows), "f", w) for _, rows, w, _ in M2_WELCOME]
    return out


def m2_wants():
    return [norm(c[-1]) for c in M2 + M2_HEADS + M2_SPENT + M2_WELCOME]


def m2_names():
    return [c[0] for c in M2 + M2_HEADS + M2_SPENT + M2_WELCOME]


def m2_problems():
    out = []
    REV[0] = False
    fwd = [norm(a) for a in m2_answers()]
    REV[0] = True
    try:
        if [norm(a) for a in m2_answers()] != fwd:
            out.append("M2 ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for n, g, w in zip(m2_names(), fwd, m2_wants()):
        if g != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    return out


M2_PLANTS = ["group_unread", "suite_unread", "commit_mls_unread", "key_package_suite_unread", "welcome_tree_unread", "welcome_any_signer", "welcome_joiner_unseated", "end_by_own_past_only", "cross_group_prev", "group_reused",
             "concurrent_successor_picks", "suite_back", "suite_in_place"]


def answers():
    out = []
    for _, rows, cs, _ in HEADS:
        out.append(M.commit_head(conclude(rows), "f", cs))
    for _, rows, c, _ in STANDING:
        out.append(M.branch_standing(conclude(rows), "f", c))
    for _, rows, c, _ in DELTAS:
        out.append(M.commit_delta(conclude(rows), "f", c))
    for _, rows, cs, p, _ in SPENT:
        out.append(M.key_package_spent_by(conclude(rows), "f", cs, p))
    return out


def norm(x):
    if isinstance(x, tuple) and x and x[0] in ("wait", "empty", "one", "fork"):
        return [x[0]] + ([list(x[1])] if x[0] == "fork" else list(x[1:]))
    if isinstance(x, tuple):
        return [list(x[0]), list(x[1])]
    return x if isinstance(x, bool) else list(x)


def names():
    return [c[0] for c in HEADS + STANDING + DELTAS + SPENT]


def wants():
    return [norm(c[-1]) for c in HEADS + STANDING + DELTAS + SPENT]


def problems():
    out = []
    REV[0] = False
    fwd = [norm(a) for a in answers()]
    REV[0] = True
    try:
        if [norm(a) for a in answers()] != fwd:
            out.append("ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for n, g, w in zip(names(), fwd, wants()):
        if g != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    return out


PLANTS = ["rank_by_arrival", "rank_by_instant", "rank_by_digest", "skip_removal", "key_from_held", "names_need_not_stand",
          "join_reads_prev_only", "spent_by_held", "wait_unread", "wait_blocks_all", "vouch_in_past_only",
          "withdrawn_vouch_counts", "other_room_vouch", "vouch_link_in_head_past"]


def main():
    bad = problems()
    for p in bad:
        print("DIFF", p)
    base = [norm(a) for a in answers()]
    base11 = [norm(a) for a in m11_answers()]
    missed = 0
    for name in PLANTS:
        M.MUT.add(name)
        try:
            caught = [norm(a) for a in answers()] != base or [norm(a) for a in m11_answers()] != base11
        finally:
            M.MUT.discard(name)
        print("  plant %-22s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    bad2 = m2_problems()
    for p in bad2:
        print("DIFF", p)
    base2 = [norm(a) for a in m2_answers()]
    for name in M2_PLANTS:
        M.MUT.add(name)
        try:
            caught = [norm(a) for a in m2_answers()] != base2 or [norm(a) for a in answers()] != base
        finally:
            M.MUT.discard(name)
        print("  plant %-26s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    bad3 = m11_problems()
    for p in bad3:
        print("DIFF", p)
    for name in M11_PLANTS:
        M.MUT.add(name)
        try:
            caught = [norm(a) for a in m11_answers()] != base11
        finally:
            M.MUT.discard(name)
        print("  plant %-26s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    bad4 = m13_problems()
    for p in bad4:
        print("DIFF", p)
    base13 = [norm(a) for a in m13_answers()]
    for name in M13_PLANTS:
        M.MUT.add(name)
        try:
            caught = [norm(a) for a in m13_answers()] != base13
        finally:
            M.MUT.discard(name)
        print("  plant %-26s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    bad = bad + bad2 + bad3 + bad4
    n = len(M13_WELCOME) + len(M13) + len(M13_HEADS) + len(M13_DELTA) + len(M11) + len(M11_HEADS) + len(M12_SPENT) + len(M12_SERVED) + len(HEADS) + len(STANDING) + len(DELTAS) + len(SPENT) + len(M2) + len(M2_HEADS) + len(M2_SPENT) + len(M2_WELCOME)
    total = len(PLANTS) + len(M2_PLANTS) + len(M11_PLANTS) + len(M13_PLANTS)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), n, total - missed, total))
    return 1 if bad or missed else 0


def fixture(with_refs):
    """The fixture `mls_commit.json`: each case's rows (objects written as references by `with_refs`), question, answer."""
    def enc(rows):
        refs = {}
        return with_refs(rows, refs), refs
    out = {"heads": [], "standing": [], "delta": [], "spent": []}
    for (name, rows, cs, want) in HEADS:
        r, refs = enc(rows)
        out["heads"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commits": cs, "want": norm(want)})
    for (name, rows, c, want) in STANDING:
        r, refs = enc(rows)
        out["standing"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commit": c, "want": norm(want)})
    for (name, rows, c, want) in DELTAS:
        r, refs = enc(rows)
        out["delta"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commit": c, "want": norm(want)})
    for (name, rows, cs, p, want) in SPENT:
        r, refs = enc(rows)
        out["spent"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commits": cs, "package": p,
                             "want": norm(want)})
    return out


def fixture_m11(with_refs):
    """The fixture `mls_m11.json` (Part 7): the standing, heads and spent cases of M11'' and M12."""
    def enc(rows):
        refs = {}
        return with_refs(rows, refs), refs
    out = {"standing": [], "heads": [], "spent": [], "served": []}
    for (name, rows, c, want) in M11:
        r, refs = enc(rows)
        out["standing"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commit": c, "want": norm(want)})
    for (name, rows, cs, want) in M11_HEADS:
        r, refs = enc(rows)
        out["heads"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commits": cs, "want": norm(want)})
    for (name, rows, cs, p, want) in M12_SPENT:
        r, refs = enc(rows)
        out["spent"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commits": cs, "package": p,
                             "want": norm(want)})
    for (name, rows, cs, p, want) in M12_SERVED:
        r, refs = enc(rows)
        out["served"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commits": cs, "package": p,
                              "want": norm(want)})
    return out


def fixture_m13(with_refs):
    """The fixture `mls_m13.json` (Part 8): the joiner's reading. `me` is a list of device keys."""
    def enc(rows):
        refs = {}
        return with_refs(rows, refs), refs
    out = {"welcome": [], "standing": [], "heads": [], "delta": []}
    for (name, rows, w, want) in M13_WELCOME:
        r, refs = enc(rows)
        out["welcome"].append({"name": name, "rows": r, "refs": refs, "room": "f", "welcome": w, "want": norm(want)})
    for (name, rows, me, c, want) in M13:
        r, refs = enc(rows)
        out["standing"].append({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commit": c,
                                "want": norm(want)})
    for (name, rows, me, cs, want) in M13_HEADS:
        r, refs = enc(rows)
        out["heads"].append({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commits": cs,
                             "want": norm(want)})
    for (name, rows, me, c, want) in M13_DELTA:
        r, refs = enc(rows)
        out["delta"].append({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commit": c,
                             "want": norm(want)})
    return out


def fixture_m2(with_refs):
    """The fixture `mls_m2.json` (Part 6): each case's rows (objects written as references by `with_refs`), question, answer.
    A row's `call`, an opaque string in the model, is written as the 64 hex digits of SHA-256("call:" + the string): the 32
    bytes of the wire's `call`. A row without `mls` states none."""
    import hashlib

    def enc(rows):
        rows = [dict(r, call=hashlib.sha256(("call:" + r["call"]).encode()).hexdigest()) if r.get("call") is not None else r
                for r in rows]
        refs = {}
        return with_refs(rows, refs), refs
    out = {"standing": [], "heads": [], "spent": [], "welcome": []}
    for (name, rows, c, want) in M2:
        r, refs = enc(rows)
        out["standing"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commit": c, "want": norm(want)})
    for (name, rows, cs, want) in M2_HEADS:
        r, refs = enc(rows)
        out["heads"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commits": cs, "want": norm(want)})
    for (name, rows, cs, p, want) in M2_SPENT:
        r, refs = enc(rows)
        out["spent"].append({"name": name, "rows": r, "refs": refs, "room": "f", "commits": cs, "package": p,
                             "want": norm(want)})
    for (name, rows, w, want) in M2_WELCOME:
        r, refs = enc(rows)
        out["welcome"].append({"name": name, "rows": r, "refs": refs, "room": "f", "welcome": w, "want": norm(want)})
    return out


if __name__ == "__main__":
    sys.exit(main())
