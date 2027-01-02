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
        M12.2; the crate fixture mls_m11.json; plants link_ends_held, vouch_end_held_whole, vouch_end_unread, last_resort_spent.
Part 8  the joiner reads from its Welcome's Commit (M13): commit_stands_alone, welcome_counts, the starts and the `_from` forms;
        the crate fixture mls_m13.json; plants welcome_reads_ancestry, welcome_kp_unread, start_reads_ancestry, start_free.
Part 6  the group and suite change (M2, mls.py; the crate fixture mls_m2.json, `fixture_m2`): a Commit stands on the mls {gen, suite}
        its head version states, a successor group ends the Commits not in its past, a group once left never returns,
        no going back to the present suite, no suite change in place, two concurrent successors wait; plants commit_mls_unread,
        group_unread, suite_unread, key_package_suite_unread, welcome_tree_unread, end_by_own_past_only, cross_group_prev, group_reused, concurrent_successor_picks, suite_back,
        suite_in_place, welcome_any_signer, welcome_joiner_unseated (M2.1 to M2.14, the suite cases and
        mls.welcome_counts).

Part 9  "decided against", the fourth case of a reader's start (DECIDED_AGAINST.md): `welcome_starts`, `branch_standing_from` and
        `commit_head_from` over the cases DA, DAS, DAH; plants decided_against_off and the da_* breaks, one for each of conditions 1 to 5.

    python3 -I check_commit.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as _SEAT_ADULT; _SEAT_ADULT.LAW_ADULT[0] = "not_read"   # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)
import causal_kernel as CK  # noqa: E402
import mls as M  # noqa: E402
import check_mls as MC  # noqa: E402

REV = [False]


_CONCLUDED = {}


def conclude(rows):
    """The concluded state of a case's rows, in the order in force. Found once for each list of rows and order: the planted breaks read the
    same states again and again, and no planted break changes how the rows conclude (the list is kept so its id is not reused)."""
    key = (id(rows), REV[0])
    if key not in _CONCLUDED:
        listed = list(rows)
        _CONCLUDED[key] = (rows, CK.concluded(CK.kept(listed[::-1] if REV[0] else listed), lambda r, P, past: True))
    return _CONCLUDED[key][1]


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
    ("a KeyPackage row that states all a Commit states is still no Commit", world(commit("c1", NV, kind="key_package")), "c1", False),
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
# admissions on the version h2, stating no `mls`
ADM2 = M.ST.offer("adm2", "a", "p2", "member", "f", "group", ("h2",), head=("h2",), cosigners=("p2", "a", "b"))
ADM3 = M.ST.offer("adm3", "a", "p3", "member", "f", "group", ("adm2",), head=("adm2",), cosigners=("p3", "a", "b"))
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
    ("M2.9e a Commit citing the withdrawal it follows and removing that leaf stands: a withdrawal states no suite",
     w2(H2, WD3, mc("g2", NV2 + ("wd3",), 2, S1, head=("h2",), cites=("kg2", "wd3"), leaves=("d1", "d2"))), "g2", True),
    ("M2.9f the same keeping the leaf does not stand",
     w2(H2, WD3, mc("g2", NV2 + ("wd3",), 2, S1, head=("h2",), cites=("kg2", "wd3"), leaves=("d1", "d2", "d3"))), "g2", False),
    ("M2.15a a Commit whose head is an admission stands on the group of the version beneath it",
     w2(H2, ADM2, mc("g2", NV2 + ("adm2",), 2, S1, head=("adm2",))), "g2", True),
    ("M2.15b the same of another group than that version's does not",
     w2(H2, ADM2, mc("g2", NV2 + ("adm2",), 1, S0, head=("adm2",))), "g2", False),
    ("M2.15c two admissions, one on the other, above the version: the same", w2(H2, ADM2, ADM3, mc("g2", NV2 + ("adm3",), 2, S1,
                                                                                head=("adm3",))), "g2", True),
    ("M2.15d a version that states no mls is not passed: no Commit on an admission above it stands",
     w2(H2, without(rh("h3", ("h2",), 2, S1), "mls") | {"head": ("h2",)}, dict(ADM2, head=("h3",), names=("h3",)),
        mc("g2", NV2 + ("adm2",), 2, S1, head=("adm2",))), "g2", False),
    ("M2.15e a successor group written on the version beside the admission ends a Commit on the admission",
     w2(H2, ADM2, rh("h3", ("h2",), 3, S1), mc("g2", NV2 + ("adm2",), 2, S1, head=("adm2",))), "g2", False),
    ("M2.15f two admissions beside each other on one version: a Commit naming both stands",
     w2(H2, ADM2, dict(ADM3, head=("h2",), names=("h2",)), mc("g2", NV2 + ("adm2", "adm3"), 2, S1, head=("adm2", "adm3"))), "g2", True),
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
# the end of a device's KEY binds a Commit only from the Commit's past too (CC 5.1, 0.16.0): EV3N and RV3N neither have the vouch v3 in their past
# nor name it in `trusted_through`; L2 is a second person's list that names d3
EV3N = M.ST.unseat("ev3n", "p1", "d3", "self", "S", "group", ("a3",), head=("a3",), policy="self_roster_evict", counted="self", cosigners=("d1", "d2"))
RV3N = dict(MC.KE.revoke("rv3n", "d3", 3, names=("a3",)), tt=())
L2 = [MC.found("S2", "z2"), MC.add("l2a", "S2", "d3", ("z2",), ("S2",))]
wk = lambda *cs: WNR + KP + list(cs)
M11 += [
    ("KE.1 a device removed by a row that does not name its vouch: a Commit from before, carrying the leaf, stands", wk(C1, EV3N), "c1", True),
    ("KE.2 the same for a revocation", wk(C1, RV3N), "c1", True),
    ("KE.3 a Commit with the removal in its past that keeps the leaf does not stand", wk(C1, EV3N, commit("k3", NV + ("c1", "ev3n"), prev="c1")), "k3", False),
    ("KE.4 one that takes the leaf out stands on the line", wk(C1, EV3N, commit("k4", NV + ("c1", "ev3n"), prev="c1", leaves=("d1", "d2"))), "k4", True),
    ("KE.5 a Commit with the revocation in its past that keeps the leaf does not stand", wk(C1, RV3N, commit("k5", NV + ("c1", "rv3n"), prev="c1")), "k5", False),
    ("KE.6 a second person's list that names the device's key, not in the Commit's past: the Commit stands", wk(C1, *L2), "c1", True),
    ("KE.7 that list in the Commit's past: the key is nobody's device there", wk(*L2, commit("k7", NV + ("l2a",))), "k7", False),
]
M11_HEADS = [
    ("KE.8 the head after such a removal is the last Commit that stands, and not none", wk(C1, commit("k8", NV + ("c1",), prev="c1", at=6), EV3N), ["c1", "k8"],
     ("one", "k8")),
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
K3O = CK.row("k3o", "key_package", "d3", ("a3",))
EV3 = M.ST.unseat("ev3", "p1", "d3", "self", "S", "group", ("a3",), head=("a3",), policy="self_roster_evict", counted="self",
                  cosigners=("d1", "d2"))
CS1 = commit("s1", NV, cites=("ko",), at=5, digest=7)
CS2 = commit("s2", NV, cites=("kl",), at=6, digest=9)
M12_SERVED = [
    ("M12.3 the device has an unspent ordinary KeyPackage: its last-resort one is not served", W + [KSO, KSL], [], "kl",
     False),
    ("M12.4 the ordinary one spent: the last-resort one is served, and still served after it is used once",
     W + [KSO, KSL, CS1, CS2], ["s1", "s2"], "kl", True),
    ("M12.5 an ordinary KeyPackage, once spent, is not served", W + [KSO, KSL, CS1], ["s1"], "ko", False),
    ("M12.6 a live device's unspent KeyPackage is served", WNR + [K3O], [], "k3o", True),
    ("M12.7 the KeyPackage of a device whose key is revoked is not served", W + [K3O], [], "k3o", False),
    ("M12.8 the KeyPackage of a device removed from its person's list is not served", WNR + [K3O, EV3], [], "k3o", False),
    ("M12.9 nor its last-resort one", WNR + [dict(K3O, last_resort=True), EV3], [], "k3o", False),
    ("M12.10 the removal of one device leaves another's KeyPackage served", WNR + [KSO, EV3], [], "ko", True),
]


# ---- a device added back with its key (CC 3.3.6.4 "A device added back (normative)", ruled 2026-12-18) -----------------------------
# "It SHOULD come with a new key, and the old key stays ended. Where it keeps its key, each row it signs after MUST have its new
# occurrence in its past, by naming under `voice` a head of the roster that seats it again." d3 is evicted (ev3), added back
# (ret3, with ev3 in its past), evicted again (ev3b, with ret3 in its past); retc is an addition beside ev3; a4 adds a NEW key d4.
RET3 = MC.add("ret3", "S", "d3", ("p1", "d1"), ("ev3",))
EV3B = M.ST.unseat("ev3b", "p1", "d3", "self", "S", "group", ("ret3",), head=("ret3",), policy="self_roster_evict", counted="self",
                   cosigners=("d1", "d2"))
RETC = MC.add("retc", "S", "d3", ("p1", "d1"), ("a3",))
A4 = MC.add("a4", "S", "d4", ("p1", "d1"), ("ev3",))
RB = WNR + [EV3]                                                 # d3 evicted, d3's revocation not held
VR = lambda i, names, d="d3": M.vouch(i, d, "p1", "f", 0, 10, names)
KR = lambda i, names, d="d3": CK.row(i, "key_package", d, tuple(names))
CR = lambda i, names, leaves=("d1", "d2", "d3"): commit(i, ("addp", "a3") + tuple(names), leaves=leaves)
RET_STANDING = [
    ("R3.a the vouch names the return (its past holds the re-seating head): the leaf is live, the Commit stands",
     RB + [RET3, VR("va", ("ret3",)), CR("ca", ("ev3", "ret3", "va"))], "ca", True),
    ("R3.b the same key signs a vouch without the return in its past: no leaf, the Commit does not stand",
     RB + [RET3, VR("vb", ("a3",)), CR("cb", ("ev3", "ret3", "vb"))], "cb", False),
    ("R3.b2 the vouch signed before the eviction stays ended after the return (M10.5)",
     RB + [RET3, CR("cb2", ("ev3", "ret3", "v3"))], "cb2", False),
    ("R3.c a NEW key for the returned device needs none of this: its vouch names its own add",
     RB + [A4, VR("vc", ("a4",), "d4"), CR("cc", ("ev3", "a4", "vc"), ("d1", "d2", "d4"))], "cc", True),
    ("R3.d evict, return, evict again: a vouch naming only the first return is no leaf",
     RB + [RET3, EV3B, VR("vd", ("ret3",)), CR("cd", ("ev3", "ret3", "ev3b", "vd"))], "cd", False),
    ("R3.e a return beside the eviction does not re-seat: a vouch naming it is no leaf",
     WNR + [EV3, RETC, VR("ve", ("retc",)), CR("ce", ("ev3", "retc", "ve"))], "ce", False),
]
STANDING += RET_STANDING
RET_SERVED = [
    ("R4.a a KeyPackage naming the return is served", RB + [RET3, KR("ka", ("ret3",))], [], "ka", True),
    ("R4.b the same key's KeyPackage without the return in its past is not served", RB + [RET3, KR("kb", ("a3",))], [], "kb", False),
    ("R4.c a KeyPackage of a NEW key for the device is served", RB + [A4, KR("kc", ("a4",), "d4")], [], "kc", True),
    ("R4.d evict, return, evict again: a KeyPackage naming only the first return is not served",
     RB + [RET3, EV3B, KR("kd", ("ret3",))], [], "kd", False),
    ("R4.e a return beside the eviction does not re-seat: its KeyPackage is not served", WNR + [EV3, RETC, KR("ke", ("retc",))],
     [], "ke", False),
    ("R4.f an eviction that is the key's only one, no return: not served", RB + [KR("kf", ("a3",))], [], "kf", False),
]
M12_SERVED += RET_SERVED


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
    ("M13.11s (Carol signed nothing) D with an unheld prev is a start: it stands for Carol",
     w13(GA, GB, DM, W1("wm", "p1", "dm")), ["p1"], "dm", True),
    ("M13.11t the same without further_prev",
     w13(GA, GB, DM0, W1("wm", "p1", "dm")), ["p1"], "dm", True),
    ("M13.9b the same with me = the second key alone: it does not stand",
     w13(STA, STP, W1("w1", "p1", "st"), W1("w2", "p2", "sq"), DEC), ["p2"], "dec", ("wait", "gp")),
]
M13_HEADS = [
    ("M13.4 the head for the joiner is the later Commit extending the start",
     w13(STA, W1("w1", "p1", "st"), LA), ["p1"], ["st", "l1"], ("one", "l1")),
    ("M13.6 (M13', the 0.6.21 answer again) Carol has signed nothing: (a) holds, a Welcome onto a branch beside a standing one is a start: a fork",
     w13(STA, W1("w1", "p1", "st"), GA, GB), ["p1"], ["st", "g1"], ("fork", ["g1", "st"])),
    ("M13.6b a Welcome onto a branch nobody extends, beside another start: a fork",
     w13(STA, STB, W1("w1", "p1", "st"), W1("w2", "p1", "st2")), ["p1"], ["st", "st2"], ("fork", ["st", "st2"])),
    ("M13.11o (p1 in no tree, no acceptance row placed) a member reading g0 <- g1 in full: a Commit with an unheld prev naming g1: Carol has signed nothing, D is a start",
     w13(GA, GB, DM, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("fork", ["dm", "g1"])),
    ("M13.11bo the same without further_prev: Carol has signed nothing, D is a start",
     w13(GA, GB, DM0, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("fork", ["dm", "g1"])),
    ("M13.12 a joiner holding nothing of gen 1 but D and its Welcome: D is a start, the head is D (the insider case, recorded)",
     w13(DM, W1("wm", "p1", "dm")), ["p1"], ["dm"], ("one", "dm")),
    ("M13.12b the same with g0 and g1 held: Carol has signed nothing, (a) holds, D is a start: fork [D, g1]",
     w13(GA, GB, DM, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("fork", ["dm", "g1"])),
    ("M13.13 a start that stands only as a start shadows none of what it names: a Commit standing by recursion from another "
     "start stays a head",
     w13(D13, STP, X13, W1("w1", "p1", "d13"), W1("w2", "p2", "sq")), ["p1", "p2"], ["d13", "x1"], ("fork", ["d13", "x1"])),
]
# ---- M13' worlds (the start arms (a), (b), (c)) -------------------------------------------------------------------------
KR = dict(kpg("kr", S0), signer="p1")                                     # Bob's fresh KeyPackages
KR1, KR2 = dict(kpg("kr1", S0), signer="p1"), dict(kpg("kr2", S0), signer="p1")
KJL = dict(kpg("kjl", S0), signer="p1", last_resort=True)                 # a last-resort KeyPackage
kack = lambda id, c: CK.row(id, "key_package", "p1", (c,), suite=S0)       # the join row: a fresh KeyPackage naming the Commit joined at
VPL = M.vouch("vpl", "p1", "p1", "f", 0, 3, ("S",))                       # a vouch whose term has lapsed by the Commits' instants
WDL = M.withdraws("wdl", "p1", "vpl")
WSTR = M.withdraws("wdz", "z", "vp1")                                     # a stranger's withdrawal of Bob's vouch
WBB = W13 + [VP1, VP1B, ACB, WDP, KR, KR1, KR2]
BADD = mc("g0", NVA, 1, S0, cites=("kj0",), leaves=LV)                    # the Add of Bob (citing his KeyPackage)
BK0 = kack("kack0", "g0")                                                 # Bob's ack row of that Add
B1 = mc("g1", NVA + ("g0",), 1, S0, prev="g0", leaves=LV)
BX = mc("x", NVA + ("g0",), 1, S0, prev="g0", leaves=LV)
BY = mc("y", NVA + ("g0",), 1, S0, prev="g0", leaves=None)               # held, no tree: does not stand for Bob
BZ = mc("z", NVA + ("y",), 1, S0, prev="y", leaves=None)
BR = mc("r", NVA + ("z", "wdp"), 1, S0, prev="z", cites=("kr",), leaves=LV)   # R: wd in its past, Adds Bob from a fresh KeyPackage
BR0 = mc("r", NVA + ("z",), 1, S0, prev="z", cites=("kr",), leaves=LV)        # the same without wd in its past
BL = mc("l", NVA + ("r", "wdp"), 1, S0, prev="r", leaves=LV)
BDA = mc("dm", NVA + ("l",), 1, S0, prev="ghost", further=("l",), cites=("kj0",), leaves=LV)   # D names L (A3)
BDB = mc("dm", NVA + ("wdp",), 1, S0, prev="ghost", cites=("kj0",), leaves=LV)               # D names nothing of Bob's line (18b)
BU = dict(mc("u", NVA + ("r", "wdp"), 1, S0, prev="r", leaves=LV), signer="p1")              # Bob's own Update on R
BU2 = mc("u2", NVA + ("r",), 1, S0, prev="r", leaves=LV)
BU3 = mc("u3", NVA + ("u2",), 1, S0, prev="u2", leaves=LV)
BR2 = mc("r2", NVA + ("r", "wdp"), 1, S0, prev="r", cites=("kr2",), leaves=LV)                # M13.19: a second re-add
BREAL = dict(mc("b1", NVA + ("x",), 1, S0, prev="x", leaves=LV), signer="p1")                # Bob's Commit on the real head
RG1 = mc("g1", NVA + ("g0",), 1, S0, prev="g0", leaves=("d1", "d2", "d3"))                     # removes Bob's leaf
RG2 = mc("g2", NVA + ("g1",), 1, S0, prev="g1", leaves=None)
RG3 = mc("g3", NVA + ("g2",), 1, S0, prev="g2", leaves=None)
ACB2 = M.ST.accept("acb2", "p1", "addp", ("addp",))
RA = mc("a", NVA + ("g3", "acb2"), 1, S0, prev="g3", cites=("kr1",), leaves=LV)
RA0 = mc("a", NVA + ("g3",), 1, S0, prev="g3", cites=("kr1",), leaves=LV)
EE = mc("e", NVA + ("x", "wdp"), 1, S0, prev="x", cites=("kr2",), leaves=LV)                  # stands fully, cites Bob's KeyPackage, wd in its past
JST = mc("st", NVA, 1, S0, prev="gp", cites=("kj0",), leaves=LV)                              # Bob joined at st by an honest Welcome
JL = mc("l1", NVA + ("st",), 1, S0, prev="st", leaves=LV)
JD = mc("dm", NVA + ("l1",), 1, S0, prev="ghost", further=("l1",), cites=("kj0",), leaves=LV)  # Mallory's D
JU = dict(mc("u", NVA + ("st",), 1, S0, prev="st", leaves=LV), signer="p1")                   # the Update form of the ack row
JSTL = mc("st", NVA, 1, S0, prev="gp", cites=("kjl",), leaves=LV)                              # joined by a last-resort KeyPackage
MG0 = mc("g0", NV, 1, S0, leaves=("d1", "d2", "d3"))                                           # a line Bob is not in
DST = mc("dm", NV, 1, S0, prev="ghost", cites=("kj0",), leaves=LV)
DSTA = mc("dm", NVA, 1, S0, prev="ghost", cites=("kj0",), leaves=LV)
ST2 = mc("st2", NV, 1, S0, prev="gq", cites=("kj0",))
NOTREE0 = mc("g0", NVA, 1, S0, leaves=None)
NOTREE1 = mc("g1", NVA + ("g0",), 1, S0, prev="g0", leaves=None)
W13G = [H1 if x["id"] == "addp" else x for x in W] + KP + [KJ0, VP1, ACB]       # a world without the second person
H2G = rh("h2", ("addp",), 2, S1)
KJ1B = dict(kpg("kj1b", S1), signer="p1")
G2C = mc("c2", NV + ("h2",), 2, S1, head=("h2",), tree=True, cites=("kj1b",), leaves=("d1",))
G2D = mc("c2g", NV + ("h2",), 2, S1, head=("h2",), tree=True, prev="ghost", cites=("kj1b",), leaves=("d1",))
WBW = lambda *xs: WBB + list(xs)
HEADS_NEW = [
    ("M13.11 (A) Bob follows g0 <- g1 and has acked his Add: Mallory's D (prev ghost, further g1) is no start; head g1",
     WBW(BADD, BK0, B1, mc("dm", NVA + ("g1",), 1, S0, prev="ghost", further=("g1",), cites=("kj0",), leaves=LV),
         W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.11b (A) the same without further_prev: no start; head g1",
     WBW(BADD, BK0, B1, mc("dm", NVA, 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wm", "p1", "dm")), ["p1"],
     ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.11w (A) the same before Bob has placed any row: (a) holds, D is a start; fork [D, g1] by (i)",
     WBW(BADD, B1, mc("dm", NVA, 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wm", "p1", "dm")), ["p1"],
     ["g0", "g1", "dm"], ("fork", ["dm", "g1"])),
    ("M13.12c (B) Carol holds only D and its Welcome: a start by (a); head D (the insider limit)",
     WBW(DSTA, W1("wm", "p1", "dm")), ["p1"], ["dm"], ("one", "dm")),
    ("M13.16 (B2) Carol signed nothing: Mallory's start dm and an honest W2 on st2 are both starts; a fork",
     WBW(DST, ST2, W1("wm", "p1", "dm"), W1("w2", "p1", "st2")), ["p1"], ["dm", "st2"], ("fork", ["dm", "st2"])),
    ("M13.16a B2 after Carol's ack of st2 (her KeyPackage naming st2): dm loses (a); only st2 is a start",
     WBW(DST, ST2, kack("kack2", "st2"), W1("wm", "p1", "dm"), W1("w2", "p1", "st2")), ["p1"], ["dm", "st2"], ("one", "st2")),
    ("M13.23 Carol acks D first: W2 on st2 makes no start; only D (acked, (c)) is one; then a withdrawal of her vouch and a later Commit citing it with a Welcome: a start by (b)",
     WBW(DST, ST2, kack("kackd", "dm"), WDP, mc("h2", NV + ("wdp",), 1, S0, prev="gz", cites=("kr",), leaves=LV),
         W1("wm", "p1", "dm"), W1("w2", "p1", "st2"), W1("wh", "p1", "h2")), ["p1"], ["dm", "st2", "h2"], ("fork", ["dm", "h2"])),
    ("M13.23a the same before the withdrawal Commit: W2 makes no start; head D",
     WBW(DST, ST2, kack("kackd", "dm"), W1("wm", "p1", "dm"), W1("w2", "p1", "st2")), ["p1"], ["dm", "st2"], ("one", "dm")),
    ("M13.14 the stranded world (Y and Z held with no tree), no withdrawal in R's past: no start; head X",
     WBW(BADD, BK0, BX, BY, BZ, BR0, W1("wr", "p1", "r")), ["p1"], ["g0", "x", "y", "z", "r"], ("one", "x")),
    ("M13.14b the same with Bob's withdrawal in R's past: R is a start by (b-wd), shadows nothing: fork [R, X]",
     WBW(BADD, BK0, BX, BY, BZ, BR, W1("wr", "p1", "r")), ["p1"], ["g0", "x", "y", "z", "r"], ("fork", ["r", "x"])),
    ("M13.18 (A3) R re-adds Bob, L extends R, D names L: W_D makes no start (b1); fork [L, X] as without W_D",
     WBW(BADD, BK0, BX, BY, BZ, BR, BL, BDA, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "l", "dm"], ("fork", ["l", "x"])),
    ("M13.18b D names nothing of Bob's line and cites wd1, before Bob's Update: D is a start, shadows nothing: fork [D, R, X]",
     WBW(BADD, BK0, BX, BY, BZ, BR, BDB, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "dm"], ("fork", ["dm", "r", "x"])),
    ("M13.18r the same with Bob's own Commit on the real head, not naming D: a head beside the starts",
     WBW(BADD, BK0, BX, BY, BZ, BR, BDB, BREAL, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "dm", "b1"], ("fork", ["b1", "dm", "r"])),
    ("M13.18bu the same after Bob's Update U (wd1 in its past): no start for D (b3); R stays a start by (c) and U extends it",
     WBW(BADD, BK0, BX, BY, BZ, BR, BDB, BU, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "u", "dm"], ("fork", ["u", "x"])),
    ("M13.18u U loses a race (U2 on R, U3 on U2, nothing on U): U is held and b3 reads it: no start for D",
     WBW(BADD, BK0, BX, BY, BZ, BR, BDB, BU, BU2, BU3, W1("wr", "p1", "r"), W1("wd", "p1", "dm")), ["p1"],
     ["g0", "x", "y", "z", "r", "u", "u2", "u3", "dm"], ("fork", ["u", "u3", "x"])),
    ("M13.19 one withdrawal, one re-add: R2 on R also Adds Bob; W_R2 makes no start; fork [R2, X]",
     WBW(BADD, BK0, BX, BY, BZ, BR, BR2, W1("wr", "p1", "r"), W1("wr2", "p1", "r2")), ["p1"],
     ["g0", "x", "y", "z", "r", "r2"], ("fork", ["r2", "x"])),
    ("M13.20 a removed member re-admitted by an ordinary Add with a new acceptance: a start by (b-acc); fork [A, g1]",
     WBW(BADD, BK0, RG1, RG2, RG3, ACB2, RA, W1("wa", "p1", "a")), ["p1"], ["g0", "g1", "g2", "g3", "a"], ("fork", ["a", "g1"])),
    ("M13.20x the same with no new acceptance: no start; head g1",
     WBW(BADD, BK0, RG1, RG2, RG3, RA0, W1("wa", "p1", "a")), ["p1"], ["g0", "g1", "g2", "g3", "a"], ("one", "g1")),
    ("M13.20w W3: after Bob's own ack of A, a second Welcome (a Commit naming acb2, prev ghost) makes no start; A stays one by (c)",
     WBW(BADD, BK0, RG1, RG2, RG3, ACB2, RA, kack("kacka", "a"),
         mc("ba2", NVA + ("acb2",), 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wa", "p1", "a"), W1("wa2", "p1", "ba2")),
     ["p1"], ["g0", "g1", "g2", "g3", "a", "ba2"], ("fork", ["a", "g1"])),
    ("M13.21x a second device holding the group's rows with no trees, nothing signed: (a) holds, D is a start",
     WBW(NOTREE0, NOTREE1, DSTA, W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "dm"], ("one", "dm")),
    ("M13.21 (A-joined) p1 joined at st by an honest Welcome, l1 extends st, p1 placed its ack KeyPackage naming st; Mallory's D "
     "and W_D: no start; head l1",
     WBW(JST, JL, kack("kack", "st"), JD, W1("ws", "p1", "st"), W1("wd", "p1", "dm")), ["p1"], ["st", "l1", "dm"], ("one", "l1")),
    ("M13.21w the window: the same before the ack row is placed: (a) holds, D is a start; fork [D, l1]",
     WBW(JST, JL, JD, W1("ws", "p1", "st"), W1("wd", "p1", "dm")), ["p1"], ["st", "l1", "dm"], ("fork", ["dm", "l1"])),
    ("M13.21u the ack as an Update Commit signed by p1 on st: no start for D; head U",
     WBW(JST, JL, JU, JD, W1("ws", "p1", "st"), W1("wd", "p1", "dm")), ["p1"], ["st", "l1", "u", "dm"], ("fork", ["l1", "u"])),
    ("M13.21L joined at st citing a last-resort KeyPackage, then the join row: no start for D; head l1",
     WBW(KJL, JSTL, JL, kack("kack", "st"), JD, W1("ws", "p1", "st"), W1("wd", "p1", "dm")), ["p1"], ["st", "l1", "dm"], ("one", "l1")),
    ("M13.22 (W1) Bob signed b1 on the line; his leaf removed, later Commits held with no tree; R re-adds him from a fresh "
     "KeyPackage, no withdrawal, no new acceptance: no start",
     WBW(BADD, BK0, BX, BREAL, mc("rm", NVA + ("b1",), 1, S0, prev="b1", leaves=("d1", "d2", "d3")), mc("n1", NVA + ("rm",), 1, S0, prev="rm", leaves=None),
         mc("n2", NVA + ("n1",), 1, S0, prev="n1", leaves=None),
         mc("r", NVA + ("n2",), 1, S0, prev="n2", cites=("kr",), leaves=LV), W1("wr", "p1", "r")), ["p1"],
     ["g0", "x", "b1", "rm", "n1", "n2", "r"], ("one", "rm")),
    ("M13.22w the same with Bob's withdrawal of his old vouch in R's past: R is a start by (b); fork [R, rm]",
     WBW(BADD, BK0, BX, BREAL, mc("rm", NVA + ("b1",), 1, S0, prev="b1", leaves=("d1", "d2", "d3")), mc("n1", NVA + ("rm",), 1, S0, prev="rm", leaves=None),
         mc("n2", NVA + ("n1",), 1, S0, prev="n1", leaves=None),
         mc("r", NVA + ("n2", "wdp"), 1, S0, prev="n2", cites=("kr",), leaves=LV), W1("wr", "p1", "r")), ["p1"],
     ["g0", "x", "b1", "rm", "n1", "n2", "r"], ("fork", ["r", "rm"])),
    ("M13.24 (Edge) an Add of Bob placed before his withdrawal is in its past: no start; a later Commit with the withdrawal in its past: a start by (b)",
     WBW(BADD, BK0, BX, BREAL, mc("ba1", NVA + ("b1",), 1, S0, prev="b1", cites=("kr1",), leaves=LV),
         mc("ba2", NVA + ("ba1", "wdp"), 1, S0, prev="ba1", cites=("kr2",), leaves=LV),
         W1("wa1", "p1", "ba1"), W1("wa2", "p1", "ba2")), ["p1"], ["g0", "x", "b1", "ba1", "ba2"], ("fork", ["ba2"][0:1] and ["ba2", "x"]) if False else ("one", "ba2")),
    ("M13.25 (W1 lapsed) a withdrawal of a vouch whose term has already lapsed is an ask like any other: R citing it is a start by (b)",
     [x for x in WBW(VPL, WDL) if x["id"] != "vp1"] + [BADD, BK0, BX, BY, BZ, mc("r", NVA + ("z", "wdl"), 1, S0, prev="z", cites=("kr",), leaves=LV, at=6), W1("wr", "p1", "r")],
     ["p1"], ["g0", "x", "y", "z", "r"], ("fork", ["r", "x"])),
    ("M13.25n the same without the withdrawal: no start; head X",
     [x for x in WBW(VPL) if x["id"] != "vp1"] + [BADD, BK0, BX, BY, BZ, mc("r", NVA + ("z",), 1, S0, prev="z", cites=("kr",), leaves=LV, at=6), W1("wr", "p1", "r")],
     ["p1"], ["g0", "x", "y", "z", "r"], ("one", "x")),
    ("M13.26 (successor gen) a member at gen 1 who has signed gen 1 Commits enters gen 2: a start by (a) (it signed no Commit of gen 2)",
     W13G + [H2G, KJ1B, BADD, BK0, BREAL, G2C, W1("wg", "p1", "c2")], ["p1"], ["g0", "b1", "c2"], ("one", "c2")),
    ("M13.26a after the member's gen 2 ack row, a gen 2 Commit with a ghost prev and a Welcome: no start",
     W13G + [H2G, KJ1B, BADD, BK0, BREAL, G2C, kack("kack2g", "c2"), G2D, W1("wg", "p1", "c2"), W1("wg2", "p1", "c2g")],
     ["p1"], ["c2", "c2g"], ("one", "c2")),
    ("M13.27 an ask by a stranger (a withdrawal of Bob's vouch signed by z) is no ask: no start; head g1",
     WBW(BADD, BK0, B1, WSTR, mc("dm", NVA + ("wdz",), 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wm", "p1", "dm")),
     ["p1"], ["g0", "g1", "dm"], ("one", "g1")),
    ("M13.28 a Commit E standing by the full reading, citing Bob's KeyPackage, with wd1 in its past, outside D's past, answers the ask",
     WBW(BADD, BK0, BX, EE, mc("dm", NVA + ("wdp",), 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wm", "p1", "dm")),
     ["p1"], ["g0", "x", "e", "dm"], ("one", "e")),
    ("M13.29 a member joined by start st, acceptance in st's past, before M's Update: both starts",
     WBW(MG0, JSTM := mc("st", NVA, 1, S0, prev="gp", cites=("kj0",), leaves=LV), DSTA, W1("ws", "p1", "st"), W1("wd", "p1", "dm")),
     ["p1"], ["g0", "st", "dm"], ("fork", ["dm", "g0", "st"])),
    ("M13.29u the same after M's Update on st: no start for D; st stays one by (c) and U extends it: fork [g0, U]",
     WBW(MG0, JSTM, dict(mc("u", NVA + ("st",), 1, S0, prev="st", leaves=LV), signer="p1"), DSTA, W1("ws", "p1", "st"), W1("wd", "p1", "dm")),
     ["p1"], ["g0", "st", "u", "dm"], ("fork", ["g0", "u"])),
]
HEADS_NEW += [
    ("M13.30 the founder: p1 signed a Commit of the group (a first bullet), none citing its KeyPackage in its past: no start",
     WBW(GA, GB, dict(mc("f1", NV + ("g1",), 1, S0, prev="g1", leaves=("d1", "d2")), signer="p1"),
         mc("dm", NV, 1, S0, prev="ghost", cites=("kj0",), leaves=LV), W1("wm", "p1", "dm")), ["p1"], ["g0", "g1", "f1", "dm"],
     ("one", "f1")),
]
M13_HEADS += HEADS_NEW
M13_DELTA = [
    ("M13.10 a start's delta is from its own tree", w13(STA, W1("w1", "p1", "st"), LA), ["p1"], "st", (["d1"], [])),
    ("M13.10b a Commit on the start: the delta as commit_delta reads it", w13(STA, W1("w1", "p1", "st"), LA), ["p1"], "l1",
     ([], [])),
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


# ---- the member and the device (CC 5.1): a Welcome's `sub` is the MEMBER whose device joins --------------------------------
# p1's devices d1, d2, d3 are seated in its self roster by a3. A KeyPackage of a device names that head (the link is read in
# the KeyPackage's own past, as a vouch's is, M10); p1's first key reads as itself. The Welcome's `sub` is the member p1; the
# KeyPackage the Commit spends may be signed under any live device key of p1, not only its first.
KD = lambda id, dev, names=("a3",): dict(kpg(id, S0), signer=dev, names=tuple(names))
RV2 = lambda tt: dict(MC.KE.revoke("rv2", "d2", 3, names=("a3",)), tt=tuple(tt))
RV1 = dict(MC.KE.revoke("rv1", "d1", 3, names=("a3",)), tt=("kd1",))
EV2 = lambda tt: dict(M.ST.unseat("ev2", "p1", "d2", "self", "S", "group", ("a3",), head=("a3",), policy="self_roster_evict",
                                  counted="self", cosigners=("d1", "d3")), tt=tuple(tt))
DST = lambda *cites, names=NV, **kw: mc("st", names, 1, S0, prev="gp", cites=cites, **kw)       # a start citing the KeyPackages
AGS = dict(M.ST.offer("ag", "a", "AG", "agent", "f", "group", ("addp",), head=("addp",), policy="community_invite",
                      cosigners=("AG", "a", "b")), mls=mv(1, S0))
W13N = [x for x in W13 if x["id"] != "rv3"]                       # the world without d3's revocation
LD = mc("l1", NV + ("st",), 1, S0, prev="st", leaves=("d2",))     # extends a start that holds no d1 leaf
M13_WELCOME += [
    ("M13.d1 CC 5.1: a Welcome for the member p1, the KeyPackage signed by its second device d2: it counts",
     w13(KD("kd2", "d2"), DST("kd2"), W1("w1", "p1", "st")), "w1", True),
    ("M13.d2 the same with a third device d3, in the world where d3 is not revoked",
     W13N + [KD("kd3", "d3"), DST("kd3"), W1("w1", "p1", "st")], "w1", True),
    ("M13.d2b d3 revoked in the held rows without reaching its KeyPackage (M10.5; rv3 holds only its vouches good): no",
     w13(KD("kd3", "d3"), DST("kd3"), W1("w1", "p1", "st")), "w1", False),
    ("M13.d3 the first device d1 too, and the first key p1 (M13.1) as before",
     w13(KD("kd1", "d1"), DST("kd1"), W1("w1", "p1", "st")), "w1", True),
    ("M13.d4 a `sub` naming the device's own key: a device is not a member, it is not seated: no",
     w13(KD("kd2", "d2"), DST("kd2"), W1("w1", "d2", "st")), "w1", False),
    ("M13.d5 a KeyPackage signed by a key that is not a device of p1: no",
     w13(KD("kz", "z"), DST("kz"), W1("w1", "p1", "st")), "w1", False),
    ("M13.d6 a KeyPackage signed by another member (p2, seated), the Welcome's `sub` p1: no",
     w13(DST("kj2"), W1("w1", "p1", "st")), "w1", False),
    ("M13.d7 the Commit cites a device's KeyPackage and another member's: p1's device serves",
     w13(KD("kd2", "d2"), DST("kd2", "kj2"), W1("w1", "p1", "st")), "w1", True),
    ("M13.d8 a device's KeyPackage that names no voice (its link is not in its past): no",
     w13(KD("kd2", "d2", ()), DST("kd2"), W1("w1", "p1", "st")), "w1", False),
    ("M13.d9 the device revoked before its KeyPackage (the revocation in its past): no",
     w13(RV2(("kd2",)), KD("kd2", "d2", ("a3", "rv2")), DST("kd2", names=NV + ("rv2",)), W1("w1", "p1", "st")), "w1", False),
    ("M13.d10 the device revoked after its KeyPackage, the revocation in the Commit's past: no",
     w13(RV2(("kd2",)), KD("kd2", "d2"), DST("kd2", names=NV + ("rv2",)), W1("w1", "p1", "st")), "w1", False),
    ("M13.d11 the same revocation held, not in the Commit's past, and holding the KeyPackage good: it counts",
     w13(RV2(("kd2",)), KD("kd2", "d2"), DST("kd2"), W1("w1", "p1", "st")), "w1", True),
    ("M13.d12 a revocation held that does not reach the KeyPackage and holds nothing good (M10.5): no",
     w13(RV2(()), KD("kd2", "d2"), DST("kd2"), W1("w1", "p1", "st")), "w1", False),
    ("M13.d13 the device evicted from p1's roster before its KeyPackage (the eviction in its past): no",
     w13(EV2(()), KD("kd2", "d2", ("a3", "ev2")), DST("kd2", names=NV + ("ev2",)), W1("w1", "p1", "st")), "w1", False),
    ("M13.d14 the device evicted after its KeyPackage, the eviction in the Commit's past: no",
     w13(EV2(("kd2",)), KD("kd2", "d2"), DST("kd2", names=NV + ("ev2",)), W1("w1", "p1", "st")), "w1", False),
    ("M13.d15 the same eviction held, not in the Commit's past, holding the KeyPackage good: it counts",
     w13(EV2(("kd2",)), KD("kd2", "d2"), DST("kd2"), W1("w1", "p1", "st")), "w1", True),
    ("M13.d16 p1 not seated at the Commit's head: its device's Welcome does not count",
     w13(KD("kd2", "d2"), DST("kd2", names=("f",), head=("f",), leaves=()), W1("w1", "p1", "st")), "w1", False),
    ("M13.d17 an agent: its own key signs the KeyPackage and is the `sub`, seated at the head: it counts",
     w13(AGS, dict(kpg("kag", S0), signer="AG"), DST("kag", names=("addp", "ag"), head=("ag",), leaves=()),
         W1("w1", "AG", "st")), "w1", True),
    ("M13.d18 an agent's Welcome whose KeyPackage is signed by another key: no",
     w13(AGS, dict(kpg("kag", S0), signer="z"), DST("kag", names=("addp", "ag"), head=("ag",), leaves=()),
         W1("w1", "AG", "st")), "w1", False),
]
# (name, rows, me, commit, want): branch_standing_from (a start: the Commit stands for the reader with its prev not held)
W13R = W13N + [EV3, RET3]
M13_WELCOME += [
    ("R5.a CC 3.3.6.4: a Welcome whose KeyPackage, signed by the returned device d3, names the return: it counts",
     W13R + [KD("kr", "d3", ("ret3",)), DST("kr", names=NV + ("ev3", "ret3")), W1("w1", "p1", "st")], "w1", True),
    ("R5.b the same KeyPackage without the return in its past: it does not",
     W13R + [KD("kr", "d3", ("a3",)), DST("kr", names=NV + ("ev3", "ret3")), W1("w1", "p1", "st")], "w1", False),
    ("R5.c a KeyPackage naming only the first return, the device evicted again in the Commit's past: it does not",
     W13R + [EV3B, KD("kr", "d3", ("ret3",)), DST("kr", names=NV + ("ev3", "ret3", "ev3b")), W1("w1", "p1", "st")], "w1", False),
]
WDEV = w13(KD("kd2", "d2"), DST("kd2"), W1("w1", "p1", "st"), LA)
M13 += [
    ("M13.ds1 the device d2 that signed the KeyPackage: the Welcome for p1 is its start", WDEV, ["d2"], "l1", True),
    ("M13.ds2 its sibling device d1 holds no start from that Welcome (same `sub`, another device)", WDEV, ["d1"], "l1",
     ("wait", "gp")),
    ("M13.ds3 the member's own first key p1 holds none either", WDEV, ["p1"], "l1", ("wait", "gp")),
    ("M13.ds4 a reader holding both keys, d1 and d2: the start is d2's", WDEV, ["d1", "d2"], "l1", True),
    ("M13.ds5 a Commit that spends the KeyPackages of two devices starts for each", w13(KD("kd1", "d1"), KD("kd2", "d2"),
     DST("kd1", "kd2"), W1("w1", "p1", "st"), LA), ["d2"], "l1", True),
    ("M13.ds6 and for the other", w13(KD("kd1", "d1"), KD("kd2", "d2"), DST("kd1", "kd2"), W1("w1", "p1", "st"), LA),
     ["d1"], "l1", True),
    ("M13.ds7 a third device that signed none of them: no start", w13(KD("kd1", "d1"), KD("kd2", "d2"), DST("kd1", "kd2"),
     W1("w1", "p1", "st"), LA), ["d3"], "l1", ("wait", "gp")),
    ("M13.ds8 a device whose KeyPackage the Commit cites but whose link ended (revoked in the Commit's past): no start for it",
     w13(RV1, KD("kd1", "d1"), KD("kd2", "d2"), DST("kd1", "kd2", names=NV + ("rv1",), leaves=("d2",)),
         W1("w1", "p1", "st"), LD), ["d1"], "l1", ("wait", "gp")),
    ("M13.ds9 and the sibling whose link stands has it",
     w13(RV1, KD("kd1", "d1"), KD("kd2", "d2"), DST("kd1", "kd2", names=NV + ("rv1",), leaves=("d2",)),
         W1("w1", "p1", "st"), LD), ["d2"], "l1", True),
    ("M13.ds10 a Welcome naming the device as `sub` (not a member): no start for it",
     w13(KD("kd2", "d2"), DST("kd2"), W1("w1", "d2", "st"), LA), ["d2"], "l1", ("wait", "gp")),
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
              "joiner_by_full_reading", "joiner_reads_heads", "joiner_founder_unread", "joiner_ack_unread", "ack_unread", "asked_unread",
              "asked_any_signer", "asked_reused", "asked_answer_by_full_only", "asked_own_row_unread", "asked_own_row_standing",
              "asked_acceptance_unread",
              "welcome_joiner_is_key", "sibling_starts"]


# ---- Part 9: "decided against", the fourth case of a reader's start (DECIDED_AGAINST.md) -------------------------------------
# The reader is the device d2 of the member p1 (its leaf d2; d1 and d3 are its siblings). The group's fork point g0 holds d1, d3.
# pa is A's branch (its tree without d2), pb is B's branch that Adds d2 from kd0 (the field case); d2 acked pb (a KeyPackage row
# naming pb: arm (c), so d2 is no Joiner and pb is its start). x decides for A's branch and names pb in further_prev. y is a later
# Commit that Adds d2 again from a fresh KeyPackage kd1; the Welcome wy cites it.
DAB = W13N + [dict(kpg(i, S0), signer="d2", names=("a3",)) for i in ("kd0", "kd1", "kd2", "kd3")] + \
    [dict(kpg(i, S0), signer="d3", names=("a3",)) for i in ("ke0", "ke1")]
DL3, DL2 = ("d1", "d3"), ("d1", "d2", "d3")
dack = lambda id, c, dev="d2": dict(CK.row(id, "key_package", dev, (c,), suite=S0), names=("a3", c))
DW = lambda id, c, sub="p1": CK.row(id, "welcome", "a", (c,), sub=sub, cites=c)
dm = lambda id, prev=None, further=(), cites=(), leaves=DL3, call=None, also=(), **kw: mc(
    id, NV + tuple(x for x in ((prev,) if prev else ()) + tuple(further)) + tuple(also), 1, S0, prev=prev, further=further,
    cites=cites, leaves=leaves, call=call, **kw)
G0D = dm("g0")
PAD = dm("pa", "g0")
PBD = dm("pb", "g0", cites=("kd0",), leaves=DL2)
XD = dm("x", "pa", ("pb",))
YD = dm("y", "x", cites=("kd1",), leaves=DL2)
DBASE = [G0D, PAD, PBD, dack("ack0", "pb"), DW("wb", "pb")]
DAW = lambda *xs: DAB + list(xs)
def DAY(*xs):
    """The field world's rows, those named in `drop` replaced by the later rows of that id."""
    ids = {x["id"] for x in xs}
    return DAW(*[r for r in DBASE if r["id"] not in ids], *xs)
D2 = ["d2"]
# (name, rows, me, want): welcome_starts for the reader `me`, a sorted list of Commit ids
DA_RAW = [
    ("DA.1 the field case: B's Add of d2 is its start; x (prev pa, further pb) decides for A; y on x Adds d2 again: y is a start too",
     DAY(XD, YD, DW("wy", "y")), D2, ["pb", "y"]),
    ("DA.1b the cited Commit is x itself (x Adds d2 from kd1)",
     DAY(dm("x", "pa", ("pb",), cites=("kd1",), leaves=DL2), DW("wy", "x")), D2, ["pb", "x"]),
    ("DA.1c the cited Commit is three Commits after x", DAY(XD, dm("y0", "x"), dm("y1", "y0"), dm("y", "y1", cites=("kd1",), leaves=DL2),
                                                        DW("wy", "y")), D2, ["pb", "y"]),
    ("DA.1d a call group: the same rows, every Commit of call k",
     DAW(*[dict(r, call="k") if r["kind"] == "commit" else r for r in (G0D, PAD, PBD, dack("ack0", "pb"), DW("wb", "pb"), XD, YD,
                                                                            DW("wy", "y"))]), D2, ["pb", "y"]),
    ("DA.2 B's line is the one x extends (x2 prev pb, further pa): not decided against, no start from y2",
     DAY(dm("x2", "pb", ("pa",), leaves=DL2), dm("y", "x2", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb"]),
    ("DA.2b prev is a later Commit of B's branch (pb2 on pb): no start",
     DAY(dm("pb2", "pb", leaves=DL2), dm("x2", "pb2", ("pa",), leaves=DL2), dm("y", "x2", cites=("kd1",), leaves=DL2), DW("wy", "y")),
     D2, ["pb"]),
    ("DA.2c d2's start is the common ancestor g0 (Added at g0 from kd0): x decides between pa and pb, both past g0: no start",
     DAW(dm("g0", cites=("kd0",), leaves=DL2), PAD, dm("pb", "g0", leaves=DL2), dack("ack0", "g0"), DW("wb", "g0"), XD, YD, DW("wy", "y")),
     D2, ["g0"]),
    ("DA.2f prev is pb itself and further_prev a later Commit of pb's branch (x extends pb): no start (P is s, which is in its own past)",
     DAY(dm("pb2", "pb", leaves=DL2), dm("x2", "pb", ("pb2",), leaves=DL2), dm("y", "x2", cites=("kd1",), leaves=DL2), DW("wy", "y")),
     D2, ["pb"]),
    ("DA.2d x names prev and further_prev both in B's line (prev pb2, further pb): no start",
     DAY(dm("pb2", "pb", leaves=DL2), dm("x2", "pb2", ("pb",), leaves=DL2), dm("y", "x2", cites=("kd1",), leaves=DL2), DW("wy", "y")),
     D2, ["pb"]),
    ("DA.2e x names no prev: nothing is extended, no start", DAY(dm("x0", None, ("pb",)), dm("y", "x0", cites=("kd1",), leaves=DL2),
                                                                   DW("wy", "y")), D2, ["pb"]),
    ("DA.3 d2's line pb is not named by x at all (x names pa and a third branch pc): pb stays a live head, no start",
     DAY(dm("pc", "g0"), dm("x3", "pa", ("pc",)), dm("y", "x3", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb"]),
    ("DA.3b x names several further_prev, one of them pb: a start",
     DAY(dm("pc", "g0"), dm("x3", "pa", ("pc", "pb")), dm("y", "x3", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb", "y"]),
    ("DA.4 x does not stand (pa states a tree that holds a leaf never vouched): no start",
     DAY(dm("pa", "g0", leaves=("d1", "zz")), XD, YD, DW("wy", "y")), D2, ["pb"]),
    ("DA.4b the same, and the Welcome cites x itself",
     DAY(dm("pa", "g0", leaves=("d1", "zz")), dm("x", "pa", ("pb",), cites=("kd1",), leaves=DL2), DW("wy", "x")), D2, ["pb"]),
    ("DA.5 the cited Commit is on a third branch (y3 on pa), not descending from x: no start",
     DAY(XD, dm("y3", "pa", cites=("kd1",), leaves=DL2), DW("wy", "y3")), D2, ["pb"]),
    ("DA.5b the cited Commit is on pb (it descends from the losing branch): no start",
     DAY(XD, dm("y4", "pb", cites=("kd1",), leaves=DL2), DW("wy", "y4")), D2, ["pb"]),
    ("DA.6 the losing branch moved on before x: x names pb2 on pb, not pb itself: a start",
     DAY(dm("pb2", "pb", leaves=DL2), dm("x", "pa", ("pb2",)), YD, DW("wy", "y")), D2, ["pb", "y"]),
    ("DA.7 d2's start is pb2 (a Welcome and an ack at pb2) and x names pb, earlier than its start: x does not name pb2's line: no start",
     DAW(G0D, PAD, PBD, dm("pb2", "pb", cites=("kd2",), leaves=DL2), dack("ack2", "pb2"), DW("wb2", "pb2"), XD, YD, DW("wy", "y")),
     D2, ["pb2"]),
    ("DA.8 a link by a cited row is no link: pa cites d2's ack row (so pb is in pa's causal past, not on its line): pb's line is "
     "still the one x decides against, and a start",
     DAY(dm("pa", "g0", also=("ack0",)), XD, YD, DW("wy", "y")), D2, ["pb", "y"]),
    ("DA.8b a third branch pc cites d2's ack row; x (prev pa, further pc) does not name pb: pb is live, no start",
     DAY(dm("pc", "g0", also=("ack0",)), dm("x3", "pa", ("pc",)), dm("y", "x3", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb"]),
    ("DA.9 a row not held waits: F (pbx) has an unheld prev pbz on its way to pb: x does not stand, no start",
     DAY(dm("pbx", "pbz", leaves=DL2), dm("x", "pa", ("pbx",)), YD, DW("wy", "y")), D2, ["pb"]),
    ("DA.9b the unheld Commit arrives: a start", DAY(dm("pbz", "pb", leaves=DL2), dm("pbx", "pbz", leaves=DL2), dm("x", "pa", ("pbx",)), YD,
                                                      DW("wy", "y")), D2, ["pb", "y"]),
    ("DA.9c y's prev yz is not held: x is not known to be in y's past, no start", DAY(XD, dm("y", "yz", cites=("kd1",), leaves=DL2), DW("wy", "y")),
     D2, ["pb"]),
    ("DA.9d yz arrives: a start", DAY(XD, dm("yz", "x"), dm("y", "yz", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb", "y"]),
    ("DA.10 d2 also holds a start kk in a call group k (Welcome and ack): its start in the chat group is decided against, kk is another group's: a start y",
     DAY(XD, YD, dm("kk", cites=("kd3",), leaves=DL2, call="k"), dack("ackk", "kk"), DW("wk", "kk"), DW("wy", "y")), D2, ["kk", "pb", "y"]),
]
# two deciding Commits, each deciding against the other's line: pa Adds d3 (E), pb Adds d2 (D); x1 (prev pa, further pb) and x2 (prev pb,
# further pa); y1 on x1 Adds d2, y2 on x2 Adds d3; z names y1 and y2 and Adds d3 again
DC = dm("pa", "g0", cites=("ke0",), leaves=("d1", "d3"))
DE = lambda *xs: DAW(G0D, DC, PBD, dack("ack0", "pb"), dack("acke", "pa", "d3"), DW("wb", "pb"), DW("wa", "pa"), *xs)
X1 = dm("x1", "pa", ("pb",), leaves=("d1", "d3"))
X2 = dm("x2", "pb", ("pa",), leaves=("d1", "d2"))
Y1 = dm("y1", "x1", cites=("kd1",), leaves=DL2)
Y2 = dm("y2", "x2", cites=("ke1",), leaves=DL2)
Z = dm("z", "y1", ("y2",), leaves=DL2)
Z2 = dm("z2", "z", cites=("ke2",), leaves=DL2)           # the Commit after z that adds d3 again
DKE2 = dict(kpg("ke2", S0), signer="d3", names=("a3",))
D3 = ["d3"]
DA_RAW += [
    ("DA.11 two competing deciders: d2 (on pb) is decided against by x1 only: its starts pb and y1",
     DE(X1, X2, Y1, Y2, DW("wy1", "y1"), DW("wy2", "y2")), D2, ["pb", "y1"]),
    ("DA.11b the same rows for d3 (on pa), decided against by x2 only: its starts pa and y2",
     DE(X1, X2, Y1, Y2, DW("wy1", "y1"), DW("wy2", "y2")), D3, ["pa", "y2"]),
    ("DA.11c d2 is offered a Welcome on x2 (which extends pb): x2 does not decide against d2, no start",
     DE(X1, X2, Y1, dm("y2d", "x2", cites=("kd2",), leaves=DL2), DW("wy1", "y1"), DW("wy2d", "y2d")), D2, ["pb", "y1"]),
    ("DA.12 z (prev y1, further y2) decides and z2 on z adds d3 again; d3 has taken y2 (its row names y2), then z decides against its line: d3's current start is y2 "
     "(pa is in y2's past): z is a start; d2 follows z's line, no start",
     DE(X1, X2, Y1, Y2, DKE2, Z, Z2, dack("acke2", "y2", "d3"), dack("ack1", "y1"), DW("wy1", "y1"), DW("wy2", "y2"), DW("wz", "z2", "p1")),
     D3, ["pa", "y2", "z2"]),
    ("DA.12b d2, having taken y1: the same z cites d3's KeyPackage only; a Welcome for d2 on z would cite kd2: none here: d2's starts as before",
     DE(X1, X2, Y1, Y2, DKE2, Z, Z2, dack("acke2", "y2", "d3"), dack("ack1", "y1"), DW("wy1", "y1"), DW("wy2", "y2"), DW("wz", "z2", "p1")),
     D2, ["pb", "y1"]),
    ("DA.12c d3 has not yet placed its row for y2: its current start is pa; x2 decides against it and z descends x2: y2 and z are both starts (a choice of line, as DA.15b)",
     DE(X1, X2, Y1, Y2, DKE2, Z, Z2, dack("ack1", "y1"), DW("wy1", "y1"), DW("wy2", "y2"), DW("wz", "z2", "p1")), D3, ["pa", "y2", "z2"]),
]
# a reader holding two current starts on the two branches (pa and pb both Add d2): each is decided against, by a different decider
DT = lambda *xs: DAW(G0D, dm("pa", "g0", cites=("kd3",), leaves=DL2), PBD, dack("ack0", "pb"), dack("ackp", "pa"), DW("wb", "pb"),
                     DW("wp", "pa"), X1, X2, *xs)
DA_RAW += [
    ("DA.19 d2 holds pa and pb (both current); y1 on x1 is offered: pa is not decided against in y1's past (x2 is not there): the line x1 "
     "extends is d2's own, no start", DT(Y1, DW("wy1", "y1")), D2, ["pa", "pb"]),
    ("DA.19b z names y1 and y2: x1 (against pb) and x2 (against pa) are both in z's past: z is a start",
     DT(Y1, Y2, dm("z", "y1", ("y2",), cites=("kd2",), leaves=DL2), DW("wz", "z")), D2, ["pa", "pb", "z"]),
]
REM = M.ST.unseat("rem", "a", "p1", "member", "f", "group", ("addp",), head=("addp",), policy="community_remove", cosigners=("b",))
# a reader that already rejoined: its owed row names y, so y is its current start (arm (c)), not decided against
DR = lambda *xs: DAY(XD, YD, dack("acky", "y"), DW("wy", "y"), *xs)
DA_RAW += [
    ("DA.20 d2 live at y (row placed), a Welcome it did not ask for at y2 later on the same line: y is its current start, no start",
     DR(dm("y2", "y", cites=("kd2",), leaves=DL2), DW("wy2", "y2")), D2, ["pb", "y"]),
    ("DA.20b y2 on another branch that also descends from x (not d2's): no start, d2 is not moved between live branches",
     DR(dm("y2", "x", cites=("kd2",), leaves=DL2), DW("wy2", "y2")), D2, ["pb", "y"]),
    ("DA.20c d2 live at y, then y's line is decided against (x2: prev pq on x, further y): a start y3 on x2",
     DR(dm("pq", "x"), dm("x2", "pq", ("y",)), dm("y3", "x2", cites=("kd2",), leaves=DL2), DW("wy3", "y3")), D2, ["pb", "y", "y3"]),
    ("DA.20d d2 live at y, removed (rem, in the head of r), then an old Welcome at y2 below the removal (head addp): not decided against, no start",
     DR(REM, dm("r", "y", head=("rem",), leaves=()), dm("y2", "y", cites=("kd2",), leaves=DL2), DW("wy2", "y2")), D2, ["pb", "y"]),
    ("DA.20e the same with y's line decided against by x2 whose head is after the removal, Y3 naming the older head: condition 5, no start",
     DR(REM, dm("pq", "x"), dm("x2", "pq", ("y",), head=("rem",), leaves=()), dm("y3", "x2", cites=("kd2",), leaves=DL2), DW("wy3", "y3")),
     D2, ["pb", "y"]),
]
DAH_RAW = [
    ("DA.13h the heads for d2: the two deciders stand and each stands over its Welcome Commit: y1 and y2, a fork", DE(X1, X2, Y1, Y2, DW("wy1", "y1"), DW("wy2", "y2")),
     D2, ["x1", "x2", "y1", "y2"], ("fork", ["y1", "y2"])),
    ("DA.13i the same heads for d3", DE(X1, X2, Y1, Y2, DW("wy1", "y1"), DW("wy2", "y2")), D3, ["x1", "x2", "y1", "y2"], ("fork", ["y1", "y2"])),
    ("DA.13j a Commit z naming both ends it: one head for both readers",
     DE(X1, X2, Y1, Y2, DKE2, Z, DW("wy1", "y1"), DW("wy2", "y2")), D2, ["x1", "x2", "y1", "y2", "z"], ("one", "z")),
]
# two starts held at once (arm (c) twice): pb decided against, pc a line x does not name
DA_RAW += [
    ("DA.14 d2 holds two current starts, pb (decided against by x) and pc (a branch x does not name): not every current start is decided against, no start",
     DAY(dm("pc", "g0", cites=("kd3",), leaves=DL2), dack("ackc", "pc"), DW("wc", "pc"), dm("x3", "pa", ("pb",)), dm("y", "x3", cites=("kd1",), leaves=DL2), DW("wy", "y")),
     D2, ["pb", "pc"]),
    ("DA.14b the same where pc is also decided against (x3 names pb and pc): a start",
     DAY(dm("pc", "g0", cites=("kd3",), leaves=DL2), dack("ackc", "pc"), DW("wc", "pc"), dm("x3", "pa", ("pb", "pc")), dm("y", "x3", cites=("kd1",), leaves=DL2), DW("wy", "y")),
     D2, ["pb", "pc", "y"]),
    ("DA.14c two current starts decided against by two different Commits (x1 against pb, x2 on x1 against pc): a start",
     DAY(dm("pc", "g0", cites=("kd3",), leaves=DL2), dack("ackc", "pc"), DW("wc", "pc"), dm("x1", "pa", ("pb",)), dm("x2", "x1", ("pc",)),
         dm("y", "x2", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb", "pc", "y"]),
    ("DA.17 d2 holds an older start g0 (Added at g0, the common ancestor) and a newer one pb (Added again on pb, row placed): only the newer is "
     "current, and it is decided against by x: a start y (an older start below the fork never stops it)",
     DAW(dm("g0", cites=("kd0",), leaves=DL2), dack("ackg", "g0"), DW("wg", "g0"), PAD, dm("pb", "g0", cites=("kd3",), leaves=DL2),
         dack("ack0", "pb"), DW("wb", "pb"), XD, YD, DW("wy", "y")), D2, ["g0", "pb", "y"]),
    ("DA.15 d2 took y (its row names y); a second Welcome y' on another branch after x is no start: the row is the choice of line",
     DAY(XD, YD, dack("acky", "y"), dm("yb", "x", cites=("kd2",), leaves=DL2), DW("wy", "y"), DW("wyb", "yb")), D2, ["pb", "y"]),
    ("DA.15b before the row is placed both Welcomes are starts (a fork, the device chooses)",
     DAY(XD, YD, dm("yb", "x", cites=("kd2",), leaves=DL2), DW("wy", "y"), DW("wyb", "yb")), D2, ["pb", "y", "yb"]),
]
# removed on the deciding line
DA_RAW += [
    ("DA.16 x's head is one at which p1 is removed (rem in its past), y names that head: p1 is not seated at y's head, the Welcome does not count: no start",
     DAY(REM, dm("x", "pa", ("pb",), head=("rem",), leaves=()), dm("y", "x", cites=("kd1",), leaves=DL2, head=("rem",)), DW("wy", "y")), D2, ["pb"]),
    ("DA.16b y names the older roster head addp (before the removal): p1 is seated there, but y's head does not have x's in its past: no start",
     DAY(REM, dm("x", "pa", ("pb",), head=("rem",), leaves=()), dm("y", "x", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb"]),
    ("DA.16c a device removal: d2 is evicted by ev2, which is in x's past: its KeyPackage serves no Welcome of a Commit past it: no start",
     DAY(EV2(("kd0", "ack0", "wb")), dm("x", "pa", ("pb",), also=("ev2",), leaves=DL3), dm("y", "x", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2, ["pb"]),
]
# a start this case gives does not change whether anything stands: y0 (no tree) lies between x and y
Y0N = dm("y0", "x", leaves=None)
YN = dm("y", "y0", cites=("kd1",), leaves=DL2)
ZN = dm("z", "y", leaves=DL2)
# (name, rows, me, commit, want): branch_standing_from
DAS_RAW = [
    ("DA.18 x stands for d2 with the arm on (and off): it stands by the reading with no start", DAY(XD, Y0N, YN, DW("wy", "y")), D2, "x", True),
    ("DA.18b y (on y0, which has no tree) is a start: it stands for d2", DAY(XD, Y0N, YN, DW("wy", "y")), D2, "y", True),
    ("DA.18c z on y stands for d2 by its chain back to the start y", DAY(XD, Y0N, YN, ZN, DW("wy", "y")), D2, "z", True),
]
DAH_RAW += [
    ("DA.18d d2's heads: y stands only as a start and shadows none of x, z shadows y: x stays a head beside z (as M13.13)",
     DAY(XD, Y0N, YN, ZN, DW("wy", "y")), D2, ["x", "y", "z"], ("fork", ["x", "z"])),
]


# ---- Part 9b: the reader that holds the trees of only some Commits, and the ask and the endorsement (DECIDED_AGAINST.md) ---------
def _base_starts(rows, me):
    S = conclude(rows)
    M.MUT.add("decided_against_off")
    try:
        return S, M.welcome_starts(S, "f", me)
    finally:
        M.MUT.discard("decided_against_off")


def dview(rows, me, keep=(), drop=()):
    """The rows as the device `me` holds them: a tree only for the Commits in the past of its starts (by arms (a) to (c)), for the
    Commits its Welcomes cite (it has no state to read any other from) and for the ids in `keep`."""
    S, base = _base_starts(rows, me)
    own = set(keep)
    for s0 in base:
        own |= M._chain(S, s0)
    mine = {r["id"] for r in rows if r["kind"] == "key_package" and r["signer"] in me}
    ys = {w["cites"] for w in rows if w["kind"] == "welcome" and w.get("cites") and any(k in mine for k in (S.by.get(w["cites"]) or {}).get("cites") or ())}
    return [dict(r, leaves=None) if r["kind"] == "commit" and (r["id"] in drop or (r["id"] not in own and r["id"] not in ys)) else r
            for r in rows]


def cview(rows, me):
    """The rows of a case written for conditions 1 to 5, made to meet 6 and 7: each Commit Y that a Welcome for `me` cites and that is
    no start by arms (a) to (c) is signed by b (not X's signer a), as is its Welcome, and the KeyPackage of `me` it cites names the
    Commits of its chain (the reader's ask)."""
    S, base = _base_starts(rows, me)
    mine = {r["id"] for r in rows if r["kind"] == "key_package" and r["signer"] in me}
    ys = {w["cites"] for w in rows if w["kind"] == "welcome" and w.get("cites") in S.by and w["cites"] not in base
          and any(k in mine for k in S.by[w["cites"]].get("cites") or ())}
    ask = {}
    for y in ys:
        for k in S.by[y].get("cites") or ():
            if k in mine:
                ask.setdefault(k, set()).update(c for c in M._chain(S, y) if c != y and k not in S.anc[c])
    out = []
    for r in rows:
        if r["id"] in ys or (r["kind"] == "welcome" and r.get("cites") in ys):
            r = dict(r, signer="b")
        if r["id"] in ask:
            r = dict(r, names=tuple(dict.fromkeys(tuple(r.get("names", ())) + tuple(sorted(ask[r["id"]])))))
        out.append(r)
    return out


# every case of Part 9 read as the reader has it: with the trees it holds, Y made by another member and spending the reader's ask
DA_OVERRIDE = {"DA.1b": (" (form 1 is no start: x cannot spend an ask that names x)", ["pb"])}
DA = []
for (n, rows, me, want) in DA_RAW:
    keep = ("pa",) if n.startswith("DA.4") else ()          # DA.4: a tree the reader does hold, stated and refused
    tag, want = DA_OVERRIDE.get(n.split()[0], ("", want))
    DA.append((n + tag, cview(dview(rows, me, keep), me), me, want))
DA += [
    ("DV.4 x with a tree stated that fits no head falls; with none stated (pa's tree is not at the reader) it does not: a start (what the reading gives up)",
     cview(dview(DAY(dm("pa", "g0", leaves=("d1", "zz")), XD, YD, DW("wy", "y")), D2), D2), D2, ["pb", "y"]),
    ("DV.4c a tree d2 does hold (pa's, stated) that fits no head: x falls, no start",
     cview(DAY(dm("pa", "g0", leaves=("d1", "zz")), dm("x", "pa", ("pb",), leaves=None), dm("y", "x", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2), D2, ["pb"]),
    ("DV.4d a Commit of x's chain that states no head does not stand, trees or not",
     cview(DAY(dm("pa", "g0", head=(), leaves=None), dm("x", "pa", ("pb",), leaves=None), dm("y", "x", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2), D2, ["pb"]),
    ("DV.4e a Commit of x's chain whose mls is not its head version's (gen 2 on a gen 1 head) does not stand",
     cview(DAY(mc("pa", NV + ("g0",), 2, S0, prev="g0", leaves=None), dm("x", "pa", ("pb",), leaves=None), dm("y", "x", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2), D2, ["pb"]),
    ("DV.1f form 1, D's trees only: c3 (prev c2a, further c2b) itself adds D and the Welcome cites c3: no start (it cannot spend an ask that names c3)",
     cview(dview(DAY(dm("x", "pa", ("pb",), cites=("kd1",), leaves=DL2), DW("wy", "x")), D2), D2), D2, ["pb"]),
    ("DV.1g form 2: c4 on c3 adds D, the Welcome cites c4; no tree for c2a or c3: a start",
     cview(dview(DAY(XD, YD, DW("wy", "y")), D2), D2), D2, ["pb", "y"]),
    ("DV.n1 c3 without further_prev (it extends A's line and names nothing): no start",
     cview(dview(DAY(dm("x", "pa"), YD, DW("wy", "y")), D2), D2), D2, ["pb"]),
    ("DV.n2 a Welcome citing c2a (A's Commit): no start",
     cview(dview(DAY(XD, dm("pa", "g0", cites=("kd1",), leaves=DL2), DW("wy", "pa")), D2), D2), D2, ["pb"]),
    ("DV.n3 d2 removed from the room before c4 (c3's head is after the removal, c4 names the older head): no start",
     cview(dview(DAY(REM, dm("x", "pa", ("pb",), head=("rem",), leaves=()), dm("y", "x", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2), D2), D2, ["pb"]),
    ("DV.n4 d2 already on the deciding line (c3 extends pb): no start",
     cview(dview(DAY(dm("x", "pb", ("pa",), leaves=DL2), dm("y", "x", cites=("kd1",), leaves=DL2), DW("wy", "y")), D2), D2), D2, ["pb"]),
]
DAS = [(n, cview(rows, me), me, c, want) for (n, rows, me, c, want) in DAS_RAW]
DAH = [(n, cview(rows, me), me, cs, want) for (n, rows, me, cs, want) in DAH_RAW]

SG = lambda r, who: dict(r, signer=who)
# condition 6 and 7 by hand: X (c3) is signed by a, the reader is d2 (a device of p1), the ask is d2's KeyPackage naming x
KAX = dict(kpg("kask", S0), signer="d2", names=("a3", "x"))
YA = lambda who: SG(dm("y", "x", cites=("kask",), also=("kask",), leaves=DL2), who)
WYA = lambda who: SG(DW("wy", "y"), who)
DCX = lambda *xs: dview(DAY(XD, KAX, *xs), D2)
DC = [
    ("DC.1 THE CASE: a member other than c3's signer (b, not a) adds d2 again, spending its ask: y itself is the other person's row, no further row, no delay",
     DCX(YA("b"), WYA("b")), D2, ["pb", "y"]),
    ("DC.2 the same with a (c3's signer) making y: nobody else has x in its past: no start", DCX(YA("a"), WYA("a")), D2, ["pb"]),
    ("DC.2b and a row of b's with x in its past (b's Commit on x): a start",
     DCX(YA("a"), WYA("a"), SG(dm("zb", "x", leaves=DL2), "b")), D2, ["pb", "y"]),
    ("DC.3 a row of d1's, the reader's own sibling device, with x in its past stands in for another person's: a start",
     DCX(YA("a"), WYA("a"), SG(dm("z1", "x", leaves=DL2), "d1")), D2, ["pb", "y"]),
    ("DC.4 y made by z, who is not seated at the head y names: no start", DCX(YA("z"), WYA("z")), D2, ["pb"]),
    ("DC.5 b's row with x in its past names a row not held (it is not concluded): no start",
     DCX(YA("a"), WYA("a"), SG(dm("zb", "x", also=("nothere",), leaves=DL2), "b")), D2, ["pb"]),
    ("DC.5b y3 on A's branch (not on c3) cites the ask that names x: it is no Commit past x: no start",
     DCX(SG(dm("y3", "pa", cites=("kask",), also=("kask",), leaves=DL2), "b"), SG(DW("wy", "y3"), "b"), SG(dm("zb", "x", leaves=DL2), "b")), D2, ["pb"]),
    ("DC.5c b's Commit y3 on A's branch cites the ask that names x, so x is in its causal past but not in its chain: it is no second voice: no start (y by a)",
     DCX(YA("a"), WYA("a"), SG(dm("y3", "pa", cites=("kask",), also=("kask",), leaves=DL2), "b")), D2, ["pb"]),
    ("DC.6 y by b spends an ordinary KeyPackage (no ask naming x): no start", DCX(SG(dm("y", "x", cites=("kd1",), leaves=DL2), "b"), WYA("b")), D2, ["pb"]),
    ("DC.7 form 1: x itself adds d2 (from an ordinary KeyPackage) and the Welcome cites x: no start",
     dview(DAY(SG(dm("x", "pa", ("pb",), cites=("kd1",), leaves=DL2), "b"), SG(DW("wy", "x"), "b")), D2), D2, ["pb"]),
    ("DC.8 c3 signed by d3, a device of p1 (the reader's person), y by b: a start (b is another person)",
     dview(DAY(SG(XD, "d3"), KAX, YA("b"), WYA("b")), D2), D2, ["pb", "y"]),
    ("DC.8b y by d1, and c3's signer d3 is the reader's own person: nothing more is asked: a start",
     dview(DAY(SG(XD, "d3"), KAX, YA("d1"), WYA("d1")), D2), D2, ["pb", "y"]),
]

# ---- Part 9c: two people and three or four devices; the reader added on BOTH branches (DECIDED_AGAINST.md) -------------------------
# Alice: "a" (her phone A1) and e1 (A2). Bob: p1, with d1 (his phone B1) and d2 (his laptop B2, the reader). A room of two people: a founded
# it alone, p1 was seated at addp. Commits state trees as usual; the reader holds only g0, its own line and Y.
F2 = M.ST.found("f", "a", ["a"])
H12 = dict(M.ST.offer("addp", "a", "p1", "member", "f", "group", ("f",), head=("f",), cosigners=("p1", "a")), mls=mv(1, S0))
SA = MC.found("Sa", "a")
AE1 = MC.add("ae1", "Sa", "e1", ("a",), ("Sa",))
VA = M.vouch("va", "a", "a", "f", 0, 10, ("Sa",))
VE1 = M.vouch("ve1", "e1", "a", "f", 0, 10, ("ae1",))
DAB2 = [F2 if x["id"] == "f" else H12 if x["id"] == "addp" else x for x in DAB if x["id"] not in ("addp2", "kj2")] + [SA, AE1, VA, VE1]
KPS2 = [dict(kpg(i, S0), signer="d2", names=("a3",)) for i in ("kqa", "kqb", "kqc", "kask0")] + \
       [dict(kpg(i, S0), signer="e1", names=("ae1",)) for i in ("kea",)]
L4 = ("d1", "d2")
PEOPLE2 = [  # g0 and the two Adds of the reader, by Alice's phone and by Bob's phone
    dm("g0", leaves=("d1",)),
    SG(dm("c2a", "g0", cites=("kqa",), leaves=L4), "a"),
    SG(dm("c2b", "g0", cites=("kqb",), leaves=L4), "d1"),
    SG(DW("wa", "c2a"), "a"),
    SG(DW("wb", "c2b"), "d1"),
]
JOINB = dack("ackb", "c2b")                      # the reader took c2b and placed its join row
ASK3 = dict(kpg("kask", S0), signer="d2", names=("a3", "c3"))   # its ask: a fresh KeyPackage naming c3
C3A = SG(dm("c3", "c2a", ("c2b",), leaves=L4), "a")             # X by Alice's phone: prev c2a, further c2b
AL = lambda who: ("ae1",) if who == "e1" else ()                  # a row of Alice's second device names the add that seats it
C3E = SG(dm("c3", "c2a", ("c2b",), leaves=L4, also=("ae1",)), "e1")
C4 = lambda who, cites="kask": SG(dm("c4", "c3", cites=(cites,), also=((cites,) if cites == "kask" else ()) + AL(who), leaves=L4), who)
W4 = lambda who: SG(DW("w4", "c4"), who)


def two(*xs, base=None, drop=(), world=None):
    rows = (world or DAB2) + KPS2 + (PEOPLE2 if base is None else base) + list(xs)
    ids = {x["id"] for x in xs}
    rows = [r for r in rows if r["id"] not in ids or r in xs]
    return dview(rows, D2, drop=drop)


DSF = [
    ("DE.1 THE SECOND FORM, two people: c2a (A1) and c2b (B1) both add the reader; it took c2b, placed its join row; c3 (A1, prev c2a, further c2b); it asked (a KeyPackage naming c3); c4 by B1 removes the stale leaf and adds it anew in one Commit: a start; its current start is c2b alone, c2a (a counting Welcome, unread) is no start",
     two(JOINB, C3A, ASK3, C4("d1"), W4("d1")), D2, ["c2b", "c4"]),
    ("DE.1b the same with c4 made by A1 (c3's own signer): nobody else exists in a room of two: a start", two(JOINB, C3A, ASK3, C4("a"), W4("a")), D2, ["c2b", "c4"]),
    ("DE.1c the same before the ask is placed: c4 spends a plain KeyPackage: no start", two(JOINB, C3A, C4("d1", "kqc"), W4("d1")), D2, ["c2b"]),
    ("DE.2 D has placed no row at all (two Welcomes, nothing taken, no ask): it is a Joiner, every Welcome a start (a fork it settles by its row)",
     two(C3A, C4("d1", "kqc"), W4("d1")), D2, ["c2a", "c2b", "c4"]),
    ("DE.3 D placed its ask before any join row (it took neither Welcome): the ask is no acknowledgment, D is still a Joiner: every Welcome a start (as DE.2)",
     two(C3A, ASK3, C4("d1"), W4("d1")), D2, ["c2a", "c2b", "c4"]),
    ("DE.4 D took c2a instead (its join row names c2a) and c3 by A1 decides FOR c2a: its line is the one c3 extends: no start from c4",
     two(dack("acka", "c2a"), C3A, ASK3, C4("d1"), W4("d1")), D2, ["c2a"]),
    ("DE.4b D took c2a and c3 is by B1 (D's own person) prev c2b, further c2a: decided against, X's signer is the reader's own person: a start",
     two(dack("acka", "c2a"), SG(dm("c3", "c2b", ("c2a",), leaves=L4), "d1"), ASK3, C4("a"), W4("a")), D2, ["c2a", "c4"]),
    ("DE.5 four devices: Alice's second device e1 makes c3 (prev c2a, further c2b) and c4: a start (one person, and nobody else)",
     two(JOINB, C3E, ASK3, C4("e1"), W4("e1")), D2, ["c2b", "c4"]),
    ("DE.5b Alice's two devices make the fork (c2a by a, c2b by e1), c3 by a, c4 by e1: a start; nobody else exists",
     two(JOINB, ASK3, C3A, C4("e1"), W4("e1"), SG(dm("c2b", "g0", cites=("kqb",), leaves=L4, also=("ae1",)), "e1"), SG(DW("wb", "c2b"), "e1")), D2, ["c2b", "c4"]),
]
# a room of three: b is seated too (the base world of Part 9); Alice has the second device e1 there as well
DAB3 = DAB + [SA, AE1, VA, VE1]
DSF += [
    ("DE.6 a room of three, the second form: c3 by a, c4 by a (X's signer): b exists and has said nothing, the reader's sibling has not: no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), world=DAB3), D2, ["c2b"]),
    ("DE.6b c4 by d1, the reader's own other device (Bob's phone B1): its row stands in for a third person's: a start",
     two(JOINB, C3A, ASK3, C4("d1"), W4("d1"), world=DAB3), D2, ["c2b", "c4"]),
    ("DE.6c c4 by b, the third person: a start", two(JOINB, C3A, ASK3, C4("b"), W4("b"), world=DAB3), D2, ["c2b", "c4"]),
    ("DE.6d c4 by e1, Alice's second device: one person with c3's signer, no endorsement: no start",
     two(JOINB, C3A, ASK3, C4("e1"), W4("e1"), world=DAB3), D2, ["c2b"]),
]
# both at once: the reader d2 (Bob's laptop) and b (Carol, one device) are each added on BOTH branches; c3 by Alice's phone; both asked;
# c4 by Bob's phone removes both stale leaves and adds both anew
VB = M.vouch("vb", "b", "b", "f", 0, 10, ())
KB = [dict(kpg(i, S0), signer="b") for i in ("kbA", "kbB")]
L5 = ("d1", "d2", "b")
BOTH = DAB3 + [VB] + KB + KPS2 + [
    dm("g0", leaves=("d1",)),
    SG(dm("c2a", "g0", cites=("kqa", "kbA"), leaves=L5), "a"), SG(dm("c2b", "g0", cites=("kqb", "kbB"), leaves=L5), "d1"),
    SG(DW("wa", "c2a"), "a"), SG(DW("wb", "c2b"), "d1"),
    SG(DW("wa2", "c2a", "b"), "a"), SG(DW("wb2", "c2b", "b"), "d1"),
    dack("ackb", "c2b"), dack("ackc", "c2b", "b"),
    SG(dm("c3", "c2a", ("c2b",), leaves=L5), "a"),
    dict(kpg("kask", S0), signer="d2", names=("a3", "c3")), dict(kpg("kbask", S0), signer="b", names=("c3",)),
    SG(dm("c4", "c3", cites=("kask", "kbask"), also=("kask", "kbask"), leaves=L5), "d1"),
    SG(DW("w4", "c4"), "d1"), SG(DW("w4b", "c4", "b"), "d1"),
]
DSF += [
    ("DE.9 both at once, the reader d2 (Bob's laptop): c4 by Bob's phone removes both stale leaves and adds both anew: a start", dview(BOTH, D2), D2, ["c2b", "c4"]),
    ("DE.9b both at once, the reader b (Carol): the same c4: a start (Bob's phone is another person than Alice, X's signer, and than Carol)", dview(BOTH, ["b"]), ["b"], ["c2b", "c4"]),
]

# the roster the endorsement reads: X's signer chooses the head X names. T (p2) joined at addt, after addp. pb2, the reader's own line,
# names addt; X and Y, by Alice (a), name the older head addp, where T is not yet seated.
ADDT = dict(M.ST.offer("addt", "a", "p2", "member", "f", "group", ("addp",), head=("addp",), cosigners=("p2", "a", "p1")), mls=mv(1, S0))
REMT = M.ST.unseat("remt", "a", "p2", "member", "f", "group", ("addt",), head=("addt",), policy="community_remove", cosigners=("p1",))
STALE = [dm("g0", leaves=("d1",)), SG(dm("pa", "g0", leaves=("d1",)), "a"), SG(dm("pb", "g0", cites=("kqb",), leaves=L4), "d1"), SG(DW("wb", "pb"), "d1"), dack("ack0", "pb")]


def stale(head, *xs):
    pb2 = SG(dm("pb2", "pb", head=(head,), also=(head,), leaves=L4), "d1")
    x = SG(dm("x", "pa", ("pb2",), leaves=("d1",)), "a")
    rows = DAB2 + KPS2 + [ADDT, REMT] + STALE + [pb2, x, dict(KPS2[3], id="kask", names=("a3", "x"))] + list(xs)
    return dview(rows, D2)


Y_A = SG(dm("y", "x", cites=("kask",), also=("kask",), leaves=L4), "a")
DSF += [
    ("DE.7 T seated after addp; X and Y by Alice name the stale head addp (T hidden), the reader's line names addt: the roster read is the reader's line's (addt): T exists, nobody endorses: no start",
     stale("addt", Y_A, SG(DW("wy", "y"), "a")), D2, ["pb"]),
    ("DE.7b the same with the roster read as X's head (the first proposal): T is hidden, Alice moves the reader alone: a start (what it gives up)",
     stale("addt", Y_A, SG(DW("wy", "y"), "a")), D2, ["pb", "y"], ("da_roster_of_x",)),
    ("DE.7c T's own row with x in its past (seated at the head it names): a start",
     stale("addt", Y_A, SG(DW("wy", "y"), "a"), SG(dm("zt", "x", head=("addt",), also=("addt",), leaves=("d1",)), "p2")), D2, ["pb", "y"]),
    ("DE.7d T's row with x in its past names the head addp, where T is not seated: no endorsement: no start",
     stale("addt", Y_A, SG(DW("wy", "y"), "a"), SG(dm("zt", "x", leaves=("d1",)), "p2")), D2, ["pb"]),
    ("DE.8 T was removed (remt) before the reader's line named its head (pb2 names remt): T is not in that roster: nobody else exists: a start",
     stale("remt", Y_A, SG(DW("wy", "y"), "a")), D2, ["pb", "y"]),
]

# the lone member: M signs pm, xm and ym (xm names pb2, the line the room reads and d2 is on), sends them to d2 only, with a Welcome
KASK = dict(kpg("kask", S0), signer="d2", names=("a3", "xm"))            # d2's own ask: a KeyPackage with xm in its past
PB2 = SG(dm("pb2", "pb", leaves=DL2), "b")
MB = [G0D, PBD, dack("ack0", "pb"), DW("wb", "pb"), PB2, SG(dm("pm", "g0"), "m"), SG(dm("xm", "pm", ("pb2",)), "m")]
YM = SG(dm("ym", "xm", cites=("kask",), also=("kask",), leaves=DL2), "m")
YM0 = SG(dm("ym", "xm", cites=("kd1",), leaves=DL2), "m")                 # the same spending an ordinary KeyPackage (no ask)
WM = SG(DW("wm", "ym"), "m")
ZB = SG(dm("zb", "xm", leaves=DL2), "b")                                  # another member's Commit with xm in its past


def DM(*xs):
    ids = {x["id"] for x in xs}
    return dview(DAW(*[r for r in MB if r["id"] not in ids], *xs), D2)


# the candidates as switches: A has neither 6 nor 7, B has 6, C (the rule) both
A_, B_, C_ = ("da_ask_off", "da_endorse_off"), ("da_endorse_off",), ()
# (name, rows, me, flags (the MUT strings on), want)
DMC = [
    ("DM.1 the reading of 0.12.1 (the case off): d2 keeps pb, nothing moves it", DM(KASK, YM, WM), D2, ("decided_against_off",), ["pb"]),
    ("DM.2 candidate A (trees may be missing, nothing else): m's X' decides against d2's line and Y' is a start: d2 moves without any act", DM(KASK, YM, WM), D2, A_, ["pb", "ym"]),
    ("DM.3 candidate B (the ask): d2's KeyPackage naming xm is spent by ym: a start (d2's client, shown X', asked)", DM(KASK, YM, WM), D2, B_, ["pb", "ym"]),
    ("DM.3b candidate B where ym spends an ordinary KeyPackage: no start", DM(KASK, YM0, WM), D2, B_, ["pb"]),
    ("DM.4 candidate C (the rule): the ask is there and nobody but m holds xm: no start", DM(KASK, YM, WM), D2, C_, ["pb"]),
    ("DM.5 C, b's Commit zb has xm in its past: a start (two people acting together are not stopped)", DM(KASK, YM, WM, ZB), D2, C_, ["pb", "ym"]),
    ("DM.6 C, ym signed by b (another member) and xm by m: ym itself is another person's row: a start", DM(KASK, SG(YM, "b"), SG(WM, "b")), D2, C_, ["pb", "ym"]),
    ("DM.7 C, the second row signed by m2, a key seated at no head: it is no endorsement: no start", DM(KASK, YM, WM, SG(ZB, "m2")), D2, C_, ["pb"]),
    ("DM.8 form 1 under A: xm itself adds d2 (from an ordinary KeyPackage) and the Welcome cites xm: a start",
     DM(SG(dm("xm", "pm", ("pb2",), cites=("kd1",), leaves=DL2), "m"), SG(DW("wm", "xm"), "m")), D2, A_, ["pb", "xm"]),
    ("DM.8b the same under C: no start", DM(SG(dm("xm", "pm", ("pb2",), cites=("kd1",), leaves=DL2), "m"), SG(DW("wm", "xm"), "m")), D2, C_, ["pb"]),
    ("DM.9 the ask is not a start: d2's row names xm and no counting Welcome cites xm (case (c) reads only Welcome-cited Commits)",
     DM(KASK, YM, WM), D2, ("decided_against_off",), ["pb"]),
    ("DM.10 the confusion: a counting Welcome also cites xm (d2 'joined at xm'): the same row makes xm its current start, which is not decided against: no start for ym",
     DM(KASK, SG(dm("xm", "pm", ("pb2",), cites=("kd2",), leaves=DL2), "m"), SG(DW("wx", "xm"), "m"), YM, WM), D2, A_, ["pb", "xm"]),
]

# M signs F' as well: a Commit on s naming the stale head addp, then X (further_prev F'), then Y; the honest line pb2 (T seated, head addt)
# is held by the reader but not named by X, F' or Y
def stalem(*xs, honest=True):
    pb2 = SG(dm("pb2", "pb", head=("addt",), also=("addt",), leaves=L4), "d1")
    fm = SG(dm("fm", "pb", leaves=L4), "a")
    x = SG(dm("x", "pa", ("fm",), leaves=("d1",)), "a")
    rows = DAB2 + KPS2 + [ADDT, REMT] + STALE + ([pb2] if honest else []) + [fm, x, dict(KPS2[3], id="kask", names=("a3", "x"))] + list(xs)
    return dview(rows, D2)


DSF += [
    ("DE.10 M signs F' on s and X and Y, all naming the stale head addp (T not seated there); the reader holds the honest line pb2 and T's admission: O is read at the newest heads it holds, T is in it: no start",
     stalem(Y_A, SG(DW("wy", "y"), "a")), D2, ["pb"]),
    ("DE.10b the roster read at F's head (the cure before): F' is M's and names the stale head: T hidden, M moves the reader alone: a start",
     stalem(Y_A, SG(DW("wy", "y"), "a")), D2, ["pb", "y"], ("da_roster_of_f",)),
    ("DE.10c the roster read as the union of the heads of s, F, X and Y: all of them stale: a start",
     stalem(Y_A, SG(DW("wy", "y"), "a")), D2, ["pb", "y"], ("da_roster_union",)),
    ("DE.10d a reader that does not hold T's admission or the honest line (it was cut off before): T is hidden from it, it moves on M's word alone (what the rule gives up)",
     stalem(Y_A, SG(DW("wy", "y"), "a"), honest=False), D2, ["pb", "y"]),
    ("DE.10e T's own row with x in its past, seated at the head it names: a start",
     stalem(Y_A, SG(DW("wy", "y"), "a"), SG(dm("zt", "x", head=("addt",), also=("addt",), leaves=("d1",)), "p2")), D2, ["pb", "y"]),
    ("DE.11 a person who joins after Y: before, the reader holds only the heads where nobody else is seated: a start",
     stale("addp", Y_A, SG(DW("wy", "y"), "a")), D2, ["pb", "y"]),
    ("DE.11b the same after T's admission is held (pb3 names addt): O holds T and nobody endorses: no start (a yes turned no before the reader took it)",
     stale("addp", Y_A, SG(DW("wy", "y"), "a"), SG(dm("pb3", "pb2", head=("addt",), also=("addt",), leaves=L4), "d1")), D2, ["pb"]),
    ("DE.11c the reader had taken y (its join row names y) before T joined: y is a start by case (c) and stays one",
     stale("addp", Y_A, SG(DW("wy", "y"), "a"), dack("ackY", "y"), SG(dm("pb3", "pb2", head=("addt",), also=("addt",), leaves=L4), "d1")), D2, ["pb", "y"]),
    ("DE.12 an ORDINARY reader, nobody decided against: Welcomes at the two sibling Commits c2a and c2b and a note of its own naming c3 (which names both): "
     "arm (c) is as it was, both are its starts",
     two(C3A, dict(CK.row("rnote", "note", "d2", ("a3", "c3"))), world=DAB2), D2, ["c2a", "c2b"]),
    ("DE.13 the reader took c2b, then signed a NOTE naming c3 (not an MLS row), then asked: the note acknowledges nothing (a row is read by MLS rows only): a start",
     two(JOINB, C3A, dict(CK.row("rnote", "note", "d2", ("a3", "c3"))), ASK3, C4("d1"), W4("d1")), D2, ["c2b", "c4"]),
    ("DE.15 Bob's phone d1 follows c2a and signs a Commit p3 whose prev is c2a; the laptop d2 (the reader) took c2b and asked: the phone's row is not the laptop's (arms (a) and (c) read the keys of the reader): a start",
     two(JOINB, C3A, SG(dm("p3", "c2a", leaves=L4), "d1"), ASK3, C4("d1"), W4("d1")), D2, ["c2b", "c4"]),
    ("DE.15b the break: read by person, the phone's Commit acknowledges c2a for the laptop, which is on c3's prev line, and c4 by the phone's Welcome",
     two(JOINB, C3A, SG(dm("p3", "c2a", leaves=L4), "d1"), ASK3, C4("d1"), W4("d1")), D2, ["c2a", "c2b", "c4"], ("ack_by_person",)),
    ("DE.16 the reader took the Welcome at c2 but placed no join row, then signed a Commit r whose prev is l, a LATER Commit on c2's line: a Commit the reader signed "
     "acknowledges every Commit on its prev line, so c2 is a start",
     dview(C_DAB := DAB2 + KPS2 + [dm("g0", leaves=("d1",)), SG(dm("c2", "g0", cites=("kqa",), leaves=L4), "a"), SG(DW("w", "c2"), "a"),
                                    SG(dm("l", "c2", leaves=L4), "a"), SG(dm("r", "l", leaves=L4), "d2")], D2), D2, ["c2"]),
    ("DE.16b the break (`ack_own_commit_off`: a Commit of the reader acknowledges only what it names): c2 is not acknowledged, no start",
     dview(C_DAB, D2), D2, [], ("ack_own_commit_off",)),
    ("DE.16c with its prev c2 itself (named): c2 is a start",
     dview(DAB2 + KPS2 + [dm("g0", leaves=("d1",)), SG(dm("c2", "g0", cites=("kqa",), leaves=L4), "a"), SG(DW("w", "c2"), "a"), SG(dm("r", "c2", leaves=L4), "d2")], D2), D2, ["c2"]),
    ("DE.17 its own Commit names c2 in further_prev only: c2 is named, so acknowledged (as the causal past always read it)",
     dview(DAB2 + KPS2 + [dm("g0", leaves=("d1",)), SG(dm("c2", "g0", cites=("kqa",), leaves=L4), "a"), SG(DW("w", "c2"), "a"),
                          SG(dm("pq", "g0", leaves=L4), "d1"), SG(dm("r2", "pq", ("c2",), leaves=L4), "d2")], D2), D2, ["c2"]),
    ("DT.1 TODAY'S RULE (0.12.1), arm (c): joined at c2b, join row; a leaver's resignation names c2a among its tips; the reader's own message names the new head: "
     "the message acknowledges nothing, c2a is no start of its own",
     two(JOINB, dict(CK.row("wres", "note", "a", ("addp", "c2a"))), dict(CK.row("dnote", "note", "d2", ("a3", "wres")))), D2, ["c2b"]),
    ("DT.1b the same read by the causal past (`ack_past_causal`, the released kernel's answer): c2a is a start too",
     two(JOINB, dict(CK.row("wres", "note", "a", ("addp", "c2a"))), dict(CK.row("dnote", "note", "d2", ("a3", "wres")))), D2, ["c2a", "c2b"],
     ("ack_past_causal", "decided_against_off")),
    ("DT.2 TODAY'S RULE, arm (a): a counting Welcome for c2b not yet taken; c2a (no Welcome held) also cites the reader's KeyPackage; the same resignation and message: "
     "the reader is still a Joiner: c2b is a start",
     two(dict(CK.row("wres", "note", "a", ("addp", "c2a"))), dict(CK.row("dnote", "note", "d2", ("a3", "wres"))),
         base=[r for r in PEOPLE2 if r["id"] != "wa"]), D2, ["c2b"]),
    ("DT.2b the same read by the causal past: the reader is no Joiner and holds no start (the released kernel's answer)",
     two(dict(CK.row("wres", "note", "a", ("addp", "c2a"))), dict(CK.row("dnote", "note", "d2", ("a3", "wres"))),
         base=[r for r in PEOPLE2 if r["id"] != "wa"]), D2, [], ("ack_past_causal", "decided_against_off")),
    ("DT.3 condition 7: in a room of three a third person's (b's) message has c3 in its past through a resignation: no endorsement: no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), dict(CK.row("wres3", "note", "b", ("addp", "c3"))),
         dict(CK.row("bmsg", "note", "b", ("a3", "wres3")), head=("addp",)), world=DAB3), D2, ["c2b"]),
    ("DT.3b the same read by the causal past: the ask acknowledges c2a (it names c3), no start for c4 (the message would endorse)",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), dict(CK.row("wres3", "note", "b", ("addp", "c3"))),
         dict(CK.row("bmsg", "note", "b", ("a3", "wres3")), head=("addp",)), world=DAB3), D2, ["c2a", "c2b"], ("ack_past_causal",)),
    ("DT.4 condition 6: Y spends a KeyPackage of the reader that names a RESIGNATION with c3 in its past, not c3: no ask: no start",
     two(JOINB, C3A, dict(CK.row("wres3", "note", "b", ("addp", "c3"))), dict(kpg("kask", S0), signer="d2", names=("a3", "wres3")),
         C4("d1"), W4("d1")), D2, ["c2b"]),
    ("DT.4b the same read by the causal past: that KeyPackage acknowledges c2a: c2a is a start, c4 none",
     two(JOINB, C3A, dict(CK.row("wres3", "note", "b", ("addp", "c3"))), dict(kpg("kask", S0), signer="d2", names=("a3", "wres3")),
         C4("d1"), W4("d1")), D2, ["c2a", "c2b"], ("ack_past_causal",)),
    ("DE.18 not through further_prev: c2 has a later Commit m; the reader's Commit r3 (prev pq) names m in further_prev: m is named, c2 (m's prev) is not: no start",
     dview(DAB2 + KPS2 + [dm("g0", leaves=("d1",)), SG(dm("c2", "g0", cites=("kqa",), leaves=L4), "a"), SG(DW("w", "c2"), "a"), SG(dm("m", "c2", leaves=L4), "a"),
                          SG(dm("pq", "g0", leaves=L4), "d1"), SG(dm("r3", "pq", ("m",), leaves=L4), "d2")], D2), D2, []),
    ("DE.18b the break (`ack_own_further`): followed through further_prev, c2 is a start",
     dview(DAB2 + KPS2 + [dm("g0", leaves=("d1",)), SG(dm("c2", "g0", cites=("kqa",), leaves=L4), "a"), SG(DW("w", "c2"), "a"), SG(dm("m", "c2", leaves=L4), "a"),
                          SG(dm("pq", "g0", leaves=L4), "d1"), SG(dm("r3", "pq", ("m",), leaves=L4), "d2")], D2), D2, ["c2"], ("ack_own_further",)),
    ("DE.19 on the branch that lost: the reader signed a Commit rb on c2b (no join row); c3 decides against c2b; it asked; c4 adds it again: a start",
     two(SG(dm("rb", "c2b", leaves=L4), "d2"), C3A, ASK3, C4("d1"), W4("d1")), D2, ["c2b", "c4"]),
    ("DE.14 a reader that signed a Commit of the group (not a Joiner) and holds no start, and asks: no start (it asks by withdrawing its vouch, arm (b))",
     two(dict(dm("g0x", "g0", leaves=("d1", "d2"), cites=()), signer="d2"), C3A, ASK3, C4("d1"), W4("d1")), D2, []),
]
# one PERSON with devices, in a call (a public room) and in a private room (the person is the voice, its devices the voice's room keys): Bob's
# phone d1 and d3 and laptop d2 (the reader); no other person is seated at all
def world1p(private):
    kw = {"membership": "private"} if private else {}
    f1 = M.ST.found("f", "p1", ["p1"], **kw)
    h1 = dict(M.ST.offer("addp", "p1", "p1", "member", "f", "group", ("f",), head=("f",), cosigners=("p1",)), mls=mv(1, S0))
    return [f1 if x["id"] == "f" else h1 if x["id"] == "addp" else x for x in DAB if x["id"] not in ("addp2", "kj2")]


BASE1P = [dm("g0", leaves=("d1",)), SG(dm("c2a", "g0", cites=("kqa",), leaves=L4), "d1"), SG(dm("c2b", "g0", cites=("kqb",), leaves=L4), "d3"),
          SG(DW("wa", "c2a"), "d1"), SG(DW("wb", "c2b"), "d3")]
C3_1P = SG(dm("c3", "c2a", ("c2b",), leaves=L4), "d1")
DSF += [
    ("DP.1 one person, three devices, a call: c2a by the phone d1, c2b by the phone d3, both add the laptop d2 (the reader), which took c2b; c3 by d1, c4 by d3: a start (nobody else exists, and X's signer is the reader's own person)",
     two(JOINB, C3_1P, ASK3, C4("d3"), W4("d3"), world=world1p(False), base=BASE1P), D2, ["c2b", "c4"]),
    ("DP.2 the same in a private room (the voice p1, its room keys d1, d2, d3; the room's founding row declares membership private): a start",
     two(JOINB, C3_1P, ASK3, C4("d3"), W4("d3"), world=world1p(True), base=BASE1P), D2, ["c2b", "c4"]),
    ("DP.3 a private room, the first form: only pb adds the reader, c3 by d1 decides against it, c4 by d3 adds it again: a start",
     two(dack("ackb", "pb"), SG(dm("x", "pa", ("pb",), leaves=("d1",)), "d1"), dict(kpg("kask", S0), signer="d2", names=("a3", "x")),
         SG(dm("y", "x", cites=("kask",), also=("kask",), leaves=L4), "d3"), SG(DW("wy", "y"), "d3"), world=world1p(True),
         base=[dm("g0", leaves=("d1",)), SG(dm("pa", "g0", leaves=("d1",)), "d1"), SG(dm("pb", "g0", cites=("kqb",), leaves=L4), "d3"), SG(DW("wb", "pb"), "d3")]), D2, ["pb", "y"]),
    ("DP.4 a private room, the ask not placed (c4 spends a plain KeyPackage): no start", two(JOINB, C3_1P, C4("d3", "kqc"), W4("d3"), world=world1p(True), base=BASE1P), D2, ["c2b"]),
]

_r14 = [x for x in M13_HEADS if x[0].startswith("M13.14b")][0]
DSF += [
    ("DT.5 TODAY'S RULE, arm (b) (M13.14b): the reader withdrew its vouch and R, citing it, is a start; the reader then posts a message that has its withdrawal in its past: "
     "a message answers nothing (b3 reads MLS rows only): R is still a start",
     _r14[1] + [CK.row("pmsg", "note", "p1", ("wdp",))], _r14[2], ["r"]),
    ("DT.5b the same read by the causal past (the released kernel's answer): the message answers the ask, R is no start",
     _r14[1] + [CK.row("pmsg", "note", "p1", ("wdp",))], _r14[2], [], ("ack_past_causal",)),
]
# the founder: its first row is its own first Commit, without prev, never a join row; and a device that joined and signed nothing
FW = DAB2 + KPS2
FG0 = SG(dm("g0", leaves=("d1", "d2")), "d2")
OLD121 = ("decided_against_off", "ack_past_causal")                      # the reading of 0.12.1
FB3 = FW + [FG0, SG(dm("g1", "g0", leaves=("d1",)), "a"), SG(dm("g2", "g1", cites=("kqa",), leaves=("d1", "d2")), "a"), SG(DW("w", "g2"), "a")]
FB4 = FW + [FG0, SG(dm("c2a", "g0", cites=("kqa",), leaves=L4), "a"), SG(dm("c2b", "g0", cites=("kqb",), leaves=L4), "d1"), SG(DW("wa", "c2a"), "a"),
            SG(DW("wb", "c2b"), "d1"), dack("ackb", "c2b"), CK.row("wres", "note", "a", ("addp", "c2a")), CK.row("dnote", "note", "d2", ("a3", "wres"))]
FJ = FW + [dm("g0", leaves=("d1",)), SG(dm("c2b", "g0", cites=("kqb",), leaves=L4), "d1"), SG(DW("wb", "c2b"), "d1")]
FJ2 = FW + [dm("g0", leaves=("d1",)), SG(dm("c2b", "g0", cites=("kqb",), leaves=L4), "d1"), SG(DW("wb", "c2b"), "d1"), SG(dm("c2a", "g0", cites=("kqa",), leaves=L4), "a"),
            CK.row("wres", "note", "a", ("addp", "c2a")), CK.row("dnote", "note", "d2", ("a3", "wres"))]
DSF += [
    ("DF.1 the founder after its first Commit alone: no Welcome, no start (as 0.12.1)", dview(FW + [FG0], D2), D2, []),
    ("DF.2 the founder after a later Commit of its own on a line others extended: no start (as 0.12.1)",
     dview(FW + [FG0, SG(dm("c1", "g0", leaves=("d1", "d2")), "a"), SG(dm("g2", "g0", leaves=("d1", "d2")), "d2")], D2), D2, []),
    ("DF.3 the founder removed and welcomed again, no join row: it is no Joiner (it signed a Commit), no start until it acknowledges (as 0.12.1)", dview(FB3, D2), D2, []),
    ("DF.3b with its join row naming g2: a start (as 0.12.1)", dview(FB3 + [dack("jr", "g2")], D2), D2, ["g2"]),
    ("DF.3c with a plain message naming g2 instead of the join row: no start (0.12.1: a start, the message acknowledged it)",
     dview(FB3 + [CK.row("m1", "note", "d2", ("a3", "g2"))], D2), D2, []),
    ("DF.3d the same read as 0.12.1", dview(FB3 + [CK.row("m1", "note", "d2", ("a3", "g2"))], D2), D2, ["g2"], OLD121),
    ("DF.4 the founder, DT.1's resignation and message: c2a is no start of its own (0.12.1: a start)", dview(FB4, D2), D2, ["c2b"]),
    ("DF.4b the same read as 0.12.1", dview(FB4, D2), D2, ["c2a", "c2b"], OLD121),
    ("DF.5 a device that joined, wrote no join row and signed no Commit: still a Joiner, its Welcome is a start (as 0.12.1)", dview(FJ, D2), D2, ["c2b"]),
    ("DF.5b with a message naming c2b: the same (as 0.12.1)", dview(FJ + [CK.row("m2", "note", "d2", ("a3", "c2b"))], D2), D2, ["c2b"]),
    ("DF.5c with the resignation and the message: still a Joiner (0.12.1: no start, DT.2)", dview(FJ2, D2), D2, ["c2b"]),
    ("DF.5d the same read as 0.12.1", dview(FJ2, D2), D2, [], OLD121),
]
# an agent: seated over the room in scope `agent`; no person. It is in no O, endorses nothing, and where it signs X nothing is waived
def agoff(cosigners):
    return dict(M.ST.offer("ag", "a", "AG", "agent", "f", "group", ("addp",), head=("addp",), policy="community_invite", cosigners=cosigners), mls=mv(1, S0))


AGW2 = DAB2 + [agoff(("AG", "a", "p1"))]                        # a room of two people and an agent
AGW3 = DAB3 + [agoff(("AG", "a", "b"))]                          # three people and an agent
G0AG = dm("g0", leaves=("d1",), head=("ag",), also=("ag",))      # the newest roster head the reader holds seats the agent
PEOPLEAG = [G0AG] + PEOPLE2[1:]
C3AG = SG(dm("c3", "c2a", ("c2b",), leaves=L4, also=("ag",)), "AG")
KAG = [dict(kpg(i, S0), signer="AG") for i in ("kaga", "kagb")]
C4G = lambda who: SG(dm("c4", "c3", cites=("kask",), also=("kask", "ag"), leaves=L4, head=("ag",)), who)
BOTHAG = AGW3 + KAG + [dict(kpg("kaskg", S0), signer="AG", names=("c3",))]
DSF += [
    ("DG.1 an agent signs X, no owner is shown for it, and a person (a) makes Y: no person can be told apart from the owner: no start",
     two(JOINB, C3AG, ASK3, C4("a"), W4("a"), base=PEOPLEAG, world=AGW2), D2, ["c2b"]),
    ("DG.2 an agent signs X and Y: nobody endorses, an agent alone moves nobody's device: no start",
     two(JOINB, C3AG, ASK3, C4("AG"), W4("AG"), base=PEOPLEAG, world=AGW2), D2, ["c2b"]),
    ("DG.3 a room of the reader's person and an agent only (O empty), X and Y by the agent: nothing is waived for an agent: no start",
     two(JOINB, C3AG, ASK3, C4("AG"), W4("AG"), world=[x for x in world1p(False)] + [agoff(("AG", "p1"))], base=[G0AG] + BASE1P[1:]), D2, ["c2b"]),
    ("DG.3b the same with Y by the reader's other device d3: a start",
     two(JOINB, C3AG, ASK3, C4("d3"), W4("d3"), world=[x for x in world1p(False)] + [agoff(("AG", "p1"))], base=[G0AG] + BASE1P[1:]), D2, ["c2b", "c4"]),
    ("DG.3c the same with an agent read as a person (`da_agent_person`): O is empty, nothing is asked: a start",
     two(JOINB, C3AG, ASK3, C4("AG"), W4("AG"), world=[x for x in world1p(False)] + [agoff(("AG", "p1"))], base=[G0AG] + BASE1P[1:]), D2, ["c2b", "c4"], ("da_agent_person",)),
    ("DG.4 three people and an agent: X by a, Y by the agent: the agent is not the third person's voice: no start",
     two(JOINB, C3A, ASK3, C4G("AG"), W4("AG"), base=PEOPLEAG, world=AGW3), D2, ["c2b"]),
    ("DG.4b the same with the agent read as a person: a start",
     two(JOINB, C3A, ASK3, C4G("AG"), W4("AG"), base=PEOPLEAG, world=AGW3), D2, ["c2b", "c4"], ("da_agent_person",)),
    ("DG.4c Y by b, the third person: a start", two(JOINB, C3A, ASK3, C4("b"), W4("b"), base=PEOPLEAG, world=AGW3), D2, ["c2b", "c4"]),
    ("DG.5 the agent is the reader (cut off, added on both branches, took c2b), X by a, Y by Bob's phone d1: a start (an agent as reader is its own party; O holds b and p1)",
     dview(BOTHAG + KPS2 + [
         G0AG, SG(dm("c2a", "g0", cites=("kaga",), leaves=("d1",), head=("ag",), also=("ag",)), "a"), SG(dm("c2b", "g0", cites=("kagb",), leaves=("d1",), head=("ag",), also=("ag",)), "d1"),
         SG(DW("wa", "c2a", "AG"), "a"), SG(DW("wb", "c2b", "AG"), "d1"), dict(CK.row("jb", "key_package", "AG", ("c2b",), suite=S0)),
         SG(dm("c3", "c2a", ("c2b",), leaves=("d1",), head=("ag",), also=("ag",)), "a"), dict(kpg("kaskg2", S0), signer="AG", names=("c3",)),
         SG(dm("c4", "c3", cites=("kaskg2",), also=("kaskg2", "ag"), leaves=("d1",), head=("ag",)), "d1"), SG(DW("w4", "c4", "AG"), "d1")], ["AG"]), ["AG"], ["c2b", "c4"]),
]
# ---- growth: the same question over a group of 10, 100 and 400 Commits and 20 members (the crate counts the reads) ----------------------
def growth_world(n_commits, n_members=20):
    """A room of `n_members` persons (a, b, p1 and q1...), a fork at g0 (pa, and pb that Adds the reader d2), x deciding against pb's line, and a line of
    Commits after x (the reader signed a fifth of them) ending in zy (it sorts after every other row, the worst order for a scan), made by b, that spends the reader's ask. The reader holds trees only for g0, pb and y (no tree is stated for the others)."""
    qs = ["q%d" % k for k in range(1, n_members - 2)]
    rows, prev, persons = [], "addp", ["a", "b", "p1"]
    for k, q in enumerate(qs, 1):
        rows.append(dict(M.ST.offer("addq%d" % k, "a", q, "member", "f", "group", (prev,), head=(prev,), cosigners=tuple([q] + persons)), mls=mv(1, S0)))
        prev = "addq%d" % k
        persons.append(q)
    h = prev
    mk = lambda i, p=None, f=(), who="a", cites=(), leaves=None: SG(dm(i, p, f, cites=cites, leaves=leaves, head=(h,), also=(h,)), who)
    rows += [mk("g0", leaves=("d1",)), mk("pa", "g0"), mk("pb", "g0", cites=("kd0",), leaves=("d1", "d2")), SG(DW("wb", "pb"), "a"), dack("ack0", "pb"),
             mk("x", "pa", ("pb",)), dict(kpg("kask", S0), signer="d2", names=("a3", "x"))]
    last = "x"
    for i in range(1, n_commits - 5):
        rows.append(mk("y%d" % i, last, who="d2" if i % 5 == 0 else "a" if i % 2 else "d1"))
        last = "y%d" % i
    rows += [mk("zy", last, who="b", cites=("kask",), leaves=("d1", "d2")), SG(DW("wy", "zy"), "b")]
    rows[-2] = SG(dict(rows[-2], names=tuple(rows[-2]["names"]) + ("kask",)), "b")
    return DAB + rows


def growth_cases():
    return [(n, growth_world(n)) for n in (10, 100, 400, 2000)]

# an agent and its owner are one voice: where an agent signs X, its owner is not in O and gives no second voice
BAGW = lambda owner, i="bAG": M.ST.offer(i, "AG", owner, "owner", "AG", "self", (), cosigners=(owner,))
GW3 = lambda *bs: AGW3 + list(bs)
GW2 = lambda *bs: AGW2 + list(bs)
GX = lambda who, w, *bs, base=None: two(JOINB, C3AG, ASK3, C4(who), W4(who), world=w, base=PEOPLEAG if base is None else base)
DSF += [
    ("DG.6 three persons a, b and the reader's p1; the agent AG is owned by a; AG signs X, a makes Y: a goes with her agent, no second voice: no start",
     GX("a", GW3(BAGW("a"))), D2, ["c2b"]),
    ("DG.6b the same with Y by b, the third person: a start", GX("b", GW3(BAGW("a"))), D2, ["c2b", "c4"]),
    ("DG.6c the break (`da_owner_in_o`, the owner kept in O): a alone moves the reader through her agent", GX("a", GW3(BAGW("a"))), D2, ["c2b", "c4"], ("da_owner_in_o",)),
    ("DG.7 no owner is shown for AG: Y by b, a person, is no second voice: no start", GX("b", GW3()), D2, ["c2b"]),
    ("DG.7b the same with Y by the reader's other device d1: a start", GX("d1", GW3()), D2, ["c2b", "c4"]),
    ("DG.8 two owners are shown (a and b): none is one owner: Y by b: no start", GX("b", GW3(BAGW("a"), BAGW("b", "bAG2"))), D2, ["c2b"]),
    ("DG.8b the same with Y by d1: a start", GX("d1", GW3(BAGW("a"), BAGW("b", "bAG2"))), D2, ["c2b", "c4"]),
    ("DG.9 the reader's own agent signs X (AG owned by the reader's person p1) and Y is by the same agent: no start (no waiver, an agent is not its device)",
     GX("AG", GW3(BAGW("p1"))), D2, ["c2b"]),
    ("DG.9b Y by the reader's other device d1, although that person owns the agent: a start", GX("d1", GW3(BAGW("p1"))), D2, ["c2b", "c4"]),
    ("DG.9c Y by a third person (a): a start", GX("a", GW3(BAGW("p1"))), D2, ["c2b", "c4"]),
    ("DG.9d a room of that person and its agent only: only the other device helps: Y by the agent no start",
     GX("AG", [x for x in world1p(False)] + [agoff(("AG", "p1")), BAGW("p1")], base=[G0AG] + BASE1P[1:]), D2, ["c2b"]),
    ("DG.9e the same with Y by the other device d3: a start",
     GX("d3", [x for x in world1p(False)] + [agoff(("AG", "p1")), BAGW("p1")], base=[G0AG] + BASE1P[1:]), D2, ["c2b", "c4"]),
    ("DG.10 a room of two persons (a, p1) and a's agent: AG signs X, a signs Y: no start (a signing X alone would be waived: DE.1b)",
     GX("a", GW2(BAGW("a"))), D2, ["c2b"]),
]
# a key that reads as two persons at its newest rows is no voice; a memo of the roster by heads alone gives two rows naming one head the answer of the first
AK9A = MC.add("ak9a", "Sa", "k9", ("a", "e1"), ("ae1",))                 # k9 joins Alice's list ...
AK9P = MC.add("ak9p", "S", "k9", ("p1", "d1", "d2"), ("a3",))            # ... and, concurrently, the reader's person's
KW = DAB3 + [AK9A, AK9P]
R9P = dict(CK.row("r9p", "note", "k9", ("a3", "ak9p")))                  # k9's row that reads it as the reader's person
C4K = lambda *voice: SG(dm("c4", "c3", cites=("kask",), also=("kask",) + voice, leaves=L4), "k9")
# a person B resigns: one row of b's names the head before it, another after: two rows, one head, two rosters
WDB = M.ST.withdraw("wdb", "b", "f", ("f",))
BZ = [SG(dm("za2", "zc1", also=("wdb",), leaves=DL2), "b"), WDB, SG(dm("zc1", "c3", leaves=DL2), "b")]
DSF += [
    ("DK.1 k9 is in the reader's person's list only, but its Commit y names no voice (it reads as k9 itself): the newest row y shows no person and says nothing: "
     "r9p shows the reader's: Y by k9 is the reader's own other device: a start",
     two(JOINB, C3A, ASK3, C4K(), W4("k9"), R9P, world=DAB3 + [AK9P]), D2, ["c2b", "c4"]),
    ("DK.1b the break (`da_key_bare_counts`): the row that shows no person counts as one, the key reads as two: no voice, no start",
     two(JOINB, C3A, ASK3, C4K(), W4("k9"), R9P, world=DAB3 + [AK9P]), D2, ["c2b"], ("da_key_bare_counts",)),
    ("DK.2 k9 only in the reader's person's list (every newest row reads it so): a second voice as the reader's own other device: a start",
     two(JOINB, C3A, ASK3, C4K("ak9p"), W4("k9"), R9P, world=DAB3 + [AK9P]), D2, ["c2b", "c4"]),
    ("DK.3 b signs zc1 (reaching c3), resigns (wdb), and signs za2, which has the resignation in its past and names the same head: za2's roster has no b, zc1's has: "
     "zc1 is a second voice, whichever the scan reaches first (the break `da_seat_memo_by_heads` gives za2's roster to zc1 and answers by the order): a start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), *BZ, world=DAB3), D2, ["c2b", "c4"]),
]
# KeyPackages and Welcomes name no roster head on the wire: a Commit is signed by a person seated at the head IT names, any other row's signer has to be a person of O
KPB = lambda who, *named: dict(kpg("kh" + who, S0), signer=who, names=named or ("c3",))
WLC = lambda who, cites: dict(CK.row("wh" + who, "welcome", who, (cites,), sub="p1", cites=cites))
# three people: C is b, and a roster where b is removed before the newest head and p2 (T) is seated: p2's rows, b's rows
ADDT3 = dict(M.ST.offer("addt", "a", "p2", "member", "f", "group", ("addp",), head=("addp",), cosigners=("p2", "a", "b", "p1")), mls=mv(1, S0))
REMB = M.ST.unseat("remb", "a", "b", "member", "f", "group", ("addt",), head=("addt",), policy="community_remove", cosigners=("p1", "p2"))
REM1 = M.ST.unseat("rem1", "a", "p1", "member", "f", "group", ("addt",), head=("addt",), policy="community_remove", cosigners=("b", "p2"))
C2BB, WBB2 = SG(dm("c2b", "g0", cites=("kqb",), leaves=L4), "b"), SG(DW("wb", "c2b"), "b")       # the reader's line, made by b
NH1 = SG(dm("nh", "g0", head=("rem1",), also=("rem1",), leaves=("d1",)), "a")           # a Commit naming the newest head, after the reader's person was removed
NHB = SG(dm("nh", "g0", head=("remb",), also=("remb",), leaves=("d1",)), "a")           # a Commit naming the newest head, after b's removal
DSF += [
    ("DH.1 C (b) is a person of O: its KeyPackage names x (it names no head); A (a) signs X and Y: a start (0.12.2: no start, a KeyPackage names no head)",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("b"), world=DAB3), D2, ["c2b", "c4"]),
    ("DH.1b the break (`da_headless_unseated`, 0.12.2's reading: a row naming no head is not seated): no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("b"), world=DAB3), D2, ["c2b"], ("da_headless_unseated",)),
    ("DH.1c the break (`da_headless_any`, any signer where no head is named): z, who is nobody, counts: a start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("z"), world=DAB3), D2, ["c2b", "c4"], ("da_headless_any",)),
    ("DH.1d a KeyPackage of z, who is no person of O: no start", two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("z"), world=DAB3), D2, ["c2b"]),
    ("DH.2 C (b) was removed before the newest head and p2 is seated: b is no person of O, its KeyPackage is no voice: no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("b"), ADDT3, REMB, NHB, world=DAB3), D2, ["c2b"]),
    ("DH.2b the same with p2's KeyPackage (a person of O): a start", two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("p2"), ADDT3, REMB, NHB, world=DAB3), D2, ["c2b", "c4"]),
    ("DH.3 by a Welcome: p2's Commit zt names the head addp, where p2 is not yet seated, so it is no voice itself; p2's Welcome citing it names no head and p2 is a person of O: a start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), SG(dm("zt", "c3", leaves=DL2), "p2"), WLC("p2", "zt"), ADDT3, NHB2 := SG(dm("nh", "g0", head=("addt",), also=("addt",), leaves=("d1",)), "a"), world=DAB3), D2, ["c2b", "c4"]),
    ("DH.3b without the Welcome, zt alone names a head where p2 is not seated: no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), SG(dm("zt", "c3", leaves=DL2), "p2"), ADDT3, NHB2, world=DAB3), D2, ["c2b"]),
    ("DH.4 the agent AG's KeyPackage naming x (X by a): an agent endorses nothing: no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("AG"), world=AGW3, base=PEOPLEAG), D2, ["c2b"]),
    ("DH.4b the owner a of the agent AG that signed X: a's KeyPackage is no second voice (the owner goes with the agent): no start",
     two(JOINB, C3AG, ASK3, C4("AG"), W4("AG"), KPB("a"), BAGW("a"), world=AGW3, base=PEOPLEAG), D2, ["c2b"]),
    ("DH.4c b's KeyPackage in the same world (a third person): a start",
     two(JOINB, C3AG, ASK3, C4("AG"), W4("AG"), KPB("b"), BAGW("a"), world=AGW3, base=PEOPLEAG), D2, ["c2b", "c4"]),
    ("DH.5 d1, the reader's own other device, KeyPackage names x (it names no head); the reader's person p1 is seated at the newest heads: a start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("d1"), world=DAB3), D2, ["c2b", "c4"]),
    ("DH.5b the reader's person is no longer seated at the newest heads (removed by the others): the same KeyPackage is read there, p1 is not seated: no second voice, no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("d1"), ADDT3, REM1, NH1, world=DAB3), D2, ["c2b"]),
    ("DH.5e as DH.5b, the reader's line made by b, who is seated: no sender on it has ended (CC 5.1 settles nothing here), and the sibling of a removed person is still no voice: no start",
     two(JOINB, C2BB, WBB2, C3A, ASK3, C4("a"), W4("a"), KPB("d1"), ADDT3, REM1, NH1, world=DAB3), D2, ["c2b"]),
    ("DH.5f the break of DH.5e: a start",
     two(JOINB, C2BB, WBB2, C3A, ASK3, C4("a"), W4("a"), KPB("d1"), ADDT3, REM1, NH1, world=DAB3), D2, ["c2b", "c4"], ("da_headless_sibling_unseated",)),
    ("DH.5c the break (`da_headless_sibling_unseated`, the sibling is not asked to be seated): a start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), KPB("d1"), ADDT3, REM1, NH1, world=DAB3), D2, ["c2b", "c4"], ("da_headless_sibling_unseated",)),
]
# a person stays a person in the room (KEY_KIND.md 5a: the kind of a seat is asked of the row that gave it). The room of three: the third person
# b has two more devices, b2 and b3; b's first key signs a record of itself that says agent, taken off b's list or still on it. b's seat in the
# room was given by a row without that word in its past, so b is still a person there: it is in O, and its other device's row is a second voice
SB = MC.found("Sb", "b")
AB2 = MC.add("ab2", "Sb", "b2", ("b",), ("Sb",))
AB3 = MC.add("ab3", "Sb", "b3", ("b", "b2"), ("ab2",))
OFFB = M.ST.unseat("offb", "b2", "b", "self", "Sb", "group", ("ab3",), head=("ab3",), policy="self_roster_evict", counted="self", cosigners=("b3",))
RBAG = M.ST.offer("rbag", "b", "b", "registered", "b", "self", ("offb",), identity=("agent",))
BOFF = [SB, AB2, AB3, OFFB, RBAG]
C4B2 = SG(dm("c4", "c3", cites=("kask",), also=("kask", "ab2"), leaves=L4), "b2")
DSF += [
    ("DN.1 a room of three; b's first key was taken off b's list and then says it is an agent's; c3 by a, c4 by a (X's signer): b is a person who has "
     "said nothing: no start", two(JOINB, C3A, ASK3, C4("a"), W4("a"), world=DAB3 + BOFF), D2, ["c2b"]),
    ("DN.1b the break (`da_names_by_key`: any agent word of the key that is held): b is read as an agent, O is empty, nothing is asked: a start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), world=DAB3 + BOFF), D2, ["c2b", "c4"], ("da_names_by_key",)),
    ("DN.2 the same, c4 by b's second device (its place on b's list named): the third person's voice: a start",
     two(JOINB, C3A, ASK3, C4B2, W4("b2"), world=DAB3 + BOFF), D2, ["c2b", "c4"]),
    ("DN.3 b's first key still on b's list says it is an agent's: b's seat in the room is a person's still, b is in O and has said nothing: no start",
     two(JOINB, C3A, ASK3, C4("a"), W4("a"), world=DAB3 + [SB, AB2, AB3, dict(RBAG, names=("ab3",))]), D2, ["c2b"]),
]
for _e in DSF:
    DMC.append((_e[0], _e[1], _e[2], _e[4] if len(_e) > 4 else (), _e[3]))

# what the rest of the room reads (it holds none of m's rows; d2's rows naming them are not concluded, a row naming a row not held waits)
ACKM = dack("ackm", "ym")
ROOM = DAW(G0D, PBD, dack("ack0", "pb"), DW("wb", "pb"), PB2, KASK, ACKM)
ROOM_OK = DAW(G0D, PBD, dack("ack0", "pb"), DW("wb", "pb"), PB2, SG(dm("pm", "g0"), "m"), SG(dm("xm", "pm", ("pb2",)), "m"), YM, KASK, ACKM)
ROOM_BAD = DAW(G0D, PBD, dack("ack0", "pb"), DW("wb", "pb"), PB2, SG(dm("pm", "g0", leaves=("d1", "zz")), "m"), SG(dm("xm", "pm", ("pb2",)), "m"), YM, KASK, ACKM)
# (name, rows, what, want): what is ("head", commits), ("held", id) or ("stands", id), read with every tree stated
DO = [
    ("DO.1 the room's head is unchanged by d2's rows naming ym: pb2", ROOM, ("head", ["g0", "pb", "pb2"]), ("one", "pb2")),
    ("DO.2 d2's ask (names xm, not held) is not concluded: the room waits for it", ROOM, ("held", "kask"), False),
    ("DO.3 nor is d2's row naming ym", ROOM, ("held", "ackm"), False),
    ("DO.4 handed over, m's trees fit: the room reads m's line (a Commit naming both decides): head ym", ROOM_OK, ("head", ["g0", "pb", "pb2", "pm", "xm", "ym"]), ("one", "ym")),
    ("DO.4b handed over, pm states a tree no head holds: pm, xm and ym do not stand, the head stays pb2", ROOM_BAD, ("head", ["g0", "pb", "pb2", "pm", "xm", "ym"]), ("one", "pb2")),
    ("DO.4c and d2's ask is held once xm is", ROOM_BAD, ("held", "kask"), True),
]


def do_answer(rows, what):
    S = conclude(rows)
    if what[0] == "head":
        return M.commit_head(S, "f", what[1])
    if what[0] == "held":
        return bool(S.C.get(what[1]))
    return M.branch_standing(S, "f", what[1])


def dmc_starts(rows, me, flags):
    """The starts under the planted breaks `flags`; a break already on (a planted run) stays on afterwards."""
    added = [f for f in flags if f not in M.MUT]
    for f in added:
        M.MUT.add(f)
    try:
        return sorted(M.welcome_starts(conclude(rows), "f", me))
    finally:
        for f in added:
            M.MUT.discard(f)


def da_answers_iter():
    """The answers of Part 9 one by one, in the order of `da_names`: a planted break is caught at the first that differs."""
    for _, rows, me, _ in DA:
        yield sorted(M.welcome_starts(conclude(rows), "f", me))
    for _, rows, me, c, _ in DAS:
        yield M.branch_standing_from(conclude(rows), "f", me, c)
    for _, rows, me, cs, _ in DAH:
        yield M.commit_head_from(conclude(rows), "f", me, cs)
    for _, rows, me, _ in DC:
        yield sorted(M.welcome_starts(conclude(rows), "f", me))
    for _, rows, me, fl, _ in DMC:
        yield dmc_starts(rows, me, fl)
    for _, rows, what, _ in DO:
        yield do_answer(rows, what)


def da_answers():
    return list(da_answers_iter())


def da_differs(base):
    """Whether the answers of Part 9 differ from `base` (as `norm` reads them), read until the first that does."""
    return any(norm(a) != b for a, b in zip(da_answers_iter(), base))


def da_wants():
    return [norm(c[-1]) for c in DA + DAS + DAH + DC + DMC + DO]


def da_names():
    return [c[0] for c in DA + DAS + DAH + DC + DMC + DO]


def headless_problems():
    """A KeyPackage and a Welcome name no roster head on the wire (Verify refuses any `refs` member there but `also.voice` and `also.cites`): no case states one."""
    out = []
    for group in (DA, DC, [(n, r) for n, r, *_ in DMC], [(n, r) for n, r, *_ in DAS], [(n, r) for n, r, *_ in DAH], [(n, r) for n, r, *_ in DO]):
        for case in group:
            out += ["%s: row %s (%s) states a head" % (case[0].split()[0], x["id"], x["kind"]) for x in case[1]
                    if x["kind"] in ("key_package", "welcome") and x.get("head")]
    return out


def da_problems():
    out = headless_problems()
    REV[0] = False
    fwd = [norm(a) for a in da_answers()]
    REV[0] = True
    try:
        if [norm(a) for a in da_answers()] != fwd:
            out.append("DA ORDER: an answer differs with the rows in reverse")
    finally:
        REV[0] = False
    for n, g, w in zip(da_names(), fwd, da_wants()):
        if g != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    return out


DA_PLANTS = ["decided_against_off", "da_x_not_standing", "da_further_unread", "da_prev_unread", "da_prev_exclusive", "da_cited_unrelated",
             "da_head_unread", "da_causal_past", "da_some_start", "da_all_starts", "da_further_start_only", "da_group_unread", "da_one_x", "ack_unread",
             "da_full_x", "da_loose_tree_unread", "da_loose_head_unread", "da_loose_mls_unread",
             "da_ask_off", "da_endorse_off", "da_endorse_by_key", "da_endorse_unseated",
             "da_roster_of_x", "da_sibling_off", "da_xsigner_own_off", "da_o_unread", "ack_chain", "da_agent_person", "da_names_by_key", "da_owner_in_o", "da_key_bare_counts", "da_seat_memo_by_heads", "da_headless_unseated", "da_headless_any", "da_headless_sibling_unseated", "ack_own_commit_off", "ack_own_further", "ack_by_person", "ack_past_causal", "da_roster_of_f", "da_roster_union"]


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


M11_PLANTS = ["link_ends_held", "served_by_whole_key", "ended_device_served", "vouch_end_held_whole", "vouch_end_unread", "last_resort_spent", "last_resort_always_served"]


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


M2_PLANTS = ["admission_head_unread", "below_any_version", "cited_any_row", "group_unread", "suite_unread", "commit_mls_unread", "key_package_suite_unread", "welcome_tree_unread", "welcome_any_signer", "welcome_joiner_unseated", "end_by_own_past_only", "cross_group_prev", "group_reused",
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
          "withdrawn_vouch_counts", "other_room_vouch", "vouch_link_in_head_past", "evicted_by_whole_key"]


def planned():
    """(read, differ): who is seated, asked before each Commit of every case here is a row (mls.seated_before, CIRISKernel#217), against what the placed Commit
    reads its members from. A Commit whose stated head is not among the rows it names is left out: some cases here write one, and on the wire a row always
    names its heads."""
    seen, read, differ = set(), 0, []
    for lst in [v for v in globals().values() if isinstance(v, list)]:
        for c in lst:
            if not (isinstance(c, tuple) and len(c) > 2 and isinstance(c[1], list) and c[1] and isinstance(c[1][0], dict)): continue
            rows, S1 = c[1], None
            for r in rows:
                key = (r["id"], tuple(r["names"]), tuple(r.get("head") or ()), tuple(sorted(q["id"] for q in rows)))
                if r["kind"] != "commit" or not r.get("head") or not set(r["head"]) <= set(r["names"]) or key in seen: continue
                seen.add(key)
                S1 = S1 or conclude(rows)
                roster = ("wait",) if r["id"] not in S1.by else M.ST.members_at_row(S1, r["id"], "f")
                if isinstance(roster, tuple): continue
                p, a, _ = M._seated(M._sub(S1, r["id"]), "f", roster)
                got = M.seated_before(conclude([q for q in rows if q["id"] != r["id"]]), "f", tuple(r["head"]), tuple(n for n in r["names"] if n not in r["head"]))
                read += 1
                if got != (sorted(p), sorted(a)): differ.append("%s, %s: before %r, placed %r" % (c[0], r["id"], got, (sorted(p), sorted(a))))
    return read, differ


def main():
    bad = problems()
    read, differ = planned()
    print("  who is seated, asked before the Commit is a row: %d Commits, %d differ" % (read, len(differ)))
    if read < 500: differ.append("only %d Commits were read before they were rows" % read)
    for d in differ[:5]: print("DIFF", d)
    M.MUT.add("seated_by_heads_alone")
    try: caught = bool(planned()[1])
    finally: M.MUT.discard("seated_by_heads_alone")
    print("  plant %-22s %s" % ("seated_by_heads_alone", "caught" if caught else "NOT CAUGHT"))
    bad = bad + differ + ([] if caught else ["planted break seated_by_heads_alone is not caught"])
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
    bad5 = da_problems()
    for p in bad5:
        print("DIFF", p)
    base_da = [norm(a) for a in da_answers()]
    for name in DA_PLANTS:
        M.MUT.add(name)
        try:
            caught = da_differs(base_da)
        finally:
            M.MUT.discard(name)
        print("  plant %-26s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    bad = bad + bad2 + bad3 + bad4 + bad5
    n = len(M13_WELCOME) + len(M13) + len(M13_HEADS) + len(M13_DELTA) + len(M11) + len(M11_HEADS) + len(M12_SPENT) + len(M12_SERVED) + len(HEADS) + len(STANDING) + len(DELTAS) + len(SPENT) + len(M2) + len(M2_HEADS) + len(M2_SPENT) + len(M2_WELCOME) + len(DA) + len(DAS) + len(DAH) + len(DC) + len(DMC) + len(DO)
    total = len(PLANTS) + len(M2_PLANTS) + len(M11_PLANTS) + len(M13_PLANTS) + len(DA_PLANTS)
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


def fixture_m13(with_refs, ended=None):
    """The fixture `mls_m13.json` (Part 8): the joiner's reading. `me` is a list of device keys. With `ended` (mls_ended) the answers are said again with
    the ends of the senders' leaves read (CC 5.1; kernel 0.17.0), and a heads case has `waiting` {tip: ends}."""
    def stand_want(rows, me, c, want):
        v = ended.branch_standing(conclude(rows), "f", c, tuple(me)) if ended else None
        return norm(want) if v is None else {"stands": True, "no": False}.get(v[0], list(v))

    def starts_want(rows, me, want): return sorted(ended.welcome_starts(conclude(rows), "f", tuple(me))) if ended else norm(want)

    def heads_want(rows, me, cs, want):
        if not ended: return {"want": norm(want)}
        S = conclude(rows)
        h, tips = ended.heads(S, "f", cs, tuple(me))
        return {"want": norm(h), "waiting": {t: list(ended.branch_standing(S, "f", t, tuple(me))[1]) for t in tips}}

    def enc(rows):
        refs = {}
        return with_refs(rows, refs), refs
    out = {"welcome": [], "standing": [], "heads": [], "delta": []}

    def derived(rows, me):
        """The derived seating (fixture-only): `starts` (the final rule), `seated` {commit: members at its head} and `seat_by`
        {commit: {key of me: the id of the PLACED acceptance row it holds its seat by, or null (a derived acceptance only)}}."""
        S = conclude(rows)
        seated, seat_by = {}, {}
        for x in S.Cs:
            if x["kind"] != "commit":
                continue
            at = M.ST.members_at_row(S, x["id"], "f")
            seated[x["id"]] = [at[0], at[1]] if isinstance(at, tuple) else sorted(at)
            hs = list(x.get("head") or ())
            past = set().union(*[S.anc[h] | {h} for h in hs]) if hs else set()
            seat_by[x["id"]] = {k: (None if isinstance(at, tuple) or k not in at else next(
                iter(sorted(q["id"] for q in S.Cs if q["kind"] == "accept" and "~" not in q["id"] and q["signer"] == k
                            and q["id"] in past)), None)) for k in me}
        return starts_want(rows, me, sorted(M.welcome_starts(S, "f", me))), seated, seat_by

    def extra(rows, me):
        st, seated, seat_by = derived(rows, me)
        return {"starts": st, "seated": seated, "seat_by": seat_by}
    for (name, rows, w, want) in M13_WELCOME:
        r, refs = enc(rows)
        sub = next((q.get("sub") for q in rows if q["id"] == w), None)
        d = derived(rows, [sub] if sub else [])
        out["welcome"].append({"name": name, "rows": r, "refs": refs, "room": "f", "welcome": w, "want": norm(want),
                               "seated": d[1], "seat_by": d[2]})
    for (name, rows, me, c, want) in M13:
        r, refs = enc(rows)
        out["standing"].append(dict({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commit": c,
                                     "want": stand_want(rows, me, c, want)}, **extra(rows, me)))
    for (name, rows, me, cs, want) in M13_HEADS:
        r, refs = enc(rows)
        out["heads"].append(dict({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commits": cs},
                                 **heads_want(rows, me, cs, want), **extra(rows, me)))
    for (name, rows, me, c, want) in M13_DELTA:
        r, refs = enc(rows)
        out["delta"].append(dict({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commit": c,
                                  "want": norm(want)}, **extra(rows, me)))
    # Part 9, "decided against" (DECIDED_AGAINST.md): the starts of each DA case as `starts`; DAS and DAH go into `standing` and `heads`
    import hashlib

    def encd(rows):
        rows = [dict(r, call=hashlib.sha256(("call:" + r["call"]).encode()).hexdigest()) if r.get("call") is not None else r
                for r in rows]
        refs = {}
        return with_refs(rows, refs), refs
    out["starts"] = []
    out["growth"] = []
    for n, rows in growth_cases():
        r, refs = encd(rows)
        out["growth"].append({"name": "growth %d Commits, 20 members" % n, "commits": n, "rows": r, "refs": refs, "room": "f", "me": D2,
                              "want": ["pb", "zy"]})
    # the rule (conditions 1 to 7): the DA cases and DC, and the DM cases that answer under the rule (no candidate switch on)
    for (name, rows, me, want) in DA + DC + [(n, r, m, w) for (n, r, m, fl, w) in DMC if not fl]:
        r, refs = encd(rows)
        out["starts"].append({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "want": starts_want(rows, me, want)})
    for (name, rows, me, c, want) in DAS:
        r, refs = enc(rows)
        out["standing"].append(dict({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commit": c,
                                     "want": stand_want(rows, me, c, want)}, **extra(rows, me)))
    for (name, rows, me, cs, want) in DAH:
        r, refs = enc(rows)
        out["heads"].append(dict({"name": name, "rows": r, "refs": refs, "room": "f", "me": me, "commits": cs},
                                 **heads_want(rows, me, cs, want), **extra(rows, me)))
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
