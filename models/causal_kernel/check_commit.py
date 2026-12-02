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
W = MC.BASE + MC.ALL3 + [MC.RV3]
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
V3G = M.vouch("v3g", "d3", "p1", "g", 0, 10)
VN = M.vouch("vn", "nn", "nn", "f", 0, 10)

# (name, rows, commit, want): True, False or ("wait", id)
STANDING = [
    ("a Commit whose vouches are held but not in its past stands", world(CN), "c10", True),
    ("a held vouch withdrawn (the withdrawal held, not in the Commit's past) does not count",
     world(CN, extra=[WD3]), "c10", False),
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
          "withdrawn_vouch_counts", "other_room_vouch"]


def main():
    bad = problems()
    for p in bad:
        print("DIFF", p)
    base = [norm(a) for a in answers()]
    missed = 0
    for name in PLANTS:
        M.MUT.add(name)
        try:
            caught = [norm(a) for a in answers()] != base
        finally:
            M.MUT.discard(name)
        print("  plant %-22s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    n = len(HEADS) + len(STANDING) + len(DELTAS) + len(SPENT)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), n, len(PLANTS) - missed, len(PLANTS)))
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


if __name__ == "__main__":
    sys.exit(main())
