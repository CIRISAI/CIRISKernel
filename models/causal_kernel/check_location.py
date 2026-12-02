#!/usr/bin/env python3
"""
check_location.py: location proofs and geographic admission (location.py; rust `location::h3`, `location::in_force`,
`location::admits_member`, `location::rooms_containing`; CC 3.3.3, CC 3.2, CC 0.8.2).

Part 1  H3 containment on published indexes (0x8a2a1072b59ffff at res 10 and its parents, 0x8928308280fffff and its
        parent 0x8828308281fffff, 0x85283473fffffff), siblings, a finer constraint, the refused indexes (mode,
        reserved bits, base cell, a used digit 7, an unused digit not 7), and generated parent chains.
Part 2  in_force: the proof's term (half-open at valid_until, not before its own instant, an end required), its
        withdrawal (by its signer; never by the subject or a stranger), not held waits.
Part 3  admits_member: a geographic roster version concludes only where each new member's proof is cited, in force at
        the version's own instant and contained in the constraint cell; uncited, uncontained, lapsed, withdrawn,
        not held (waits), a second bad proof of the member, no instant stated.
Part 4  rooms_containing over the community records presented.
Part 5  planted breaks (location.MUT), each of which must change a case's answer.

Every case is read over rows concluded by the accept-all rule, in both arrival orders.

    python3 -I check_location.py      exit 1 on any difference
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import location as L  # noqa: E402

REV = [False]


def conclude(rows):
    rows = list(rows)
    return CK.concluded(CK.kept(rows[::-1] if REV[0] else rows), lambda r, P, past: True)


def mk(base, digits, res=None, mode=1):
    """A cell index: the base cell and the digits (each 0..6) of resolutions 1..len(digits); the rest 7."""
    res = len(digits) if res is None else res
    h = (mode << 59) | (res << 52) | (base << 45)
    for r in range(1, 16):
        d = digits[r - 1] if r <= len(digits) else 7
        h |= d << (3 * (15 - r))
    return h


# ---- part 1 ----------------------------------------------------------------------------------------------------
C10 = 0x8A2A1072B59FFFF                      # H3 docs: res 10
CHAIN = {0: 0x802BFFFFFFFFFFF, 1: 0x812A3FFFFFFFFFF, 2: 0x822A17FFFFFFFFF, 3: 0x832A10FFFFFFFFF, 4: 0x842A107FFFFFFFF,
         5: 0x852A1073FFFFFFF, 6: 0x862A1072FFFFFFF, 7: 0x872A1072BFFFFFF, 8: 0x882A1072B5FFFFF, 9: 0x892A1072B5BFFFF,
         10: C10}
D10 = [0, 2, 0, 3, 4, 5, 3, 2, 6, 3]         # C10's digits, resolutions 1..10 (base cell 21)
SIB = mk(21, D10[:9] + [0])                  # C10's sibling: digit 10 changed (3 -> 0)
C9_OTHER = mk(21, D10[:8] + [5])             # a res 9 cell of another parent: digit 9 changed (6 -> 5)
BAD = {
    "mode 2 (an edge)": (C10 & ~(0xF << 59)) | (2 << 59),
    "mode 0": C10 & ~(0xF << 59),
    "reserved bit 63": C10 | (1 << 63),
    "reserved bit 56": C10 | (1 << 56),
    "base cell 122": (C10 & ~(0x7F << 45)) | (122 << 45),
    "a used digit 7": (C10 & ~(7 << 15)) | (7 << 15),
    "an unused digit not 7": CHAIN[9] & ~(7 << 0) | (3 << 0),
    "resolution below its digits": (C10 & ~(0xF << 52)) | (9 << 52),
    "resolution above its digits": (C10 & ~(0xF << 52)) | (11 << 52),
}
assert L.resolution(C10) == 10 and L.resolution(SIB) == 10 and L.resolution(C9_OTHER) == 9
assert mk(21, D10) == C10

# (name, constraint, cell, want True/False/None)
H3 = []
for r in range(0, 10):
    H3.append(("res %d parent of the res 10 cell contains it" % r, CHAIN[r], C10, True))
H3.append(("a cell contains itself", C10, C10, True))
H3.append(("a res 5 cell is contained by its res 4 parent", CHAIN[4], CHAIN[5], True))
H3.append(("a finer constraint contains no coarser cell", C10, CHAIN[9], False))
H3.append(("the parent of a sibling is the parent, the sibling is not contained at res 10", C10, SIB, False))
H3.append(("a sibling at res 10 is contained by the common parent at res 9", CHAIN[9], SIB, True))
H3.append(("a cell of another res 9 parent is not contained", CHAIN[9], C9_OTHER, False))
H3.append(("a res 9 cell is not contained by an unrelated res 9 cell", C9_OTHER, C10, False))
H3.append(("a res 0 constraint of another base cell", mk(22, []), C10, False))
H3.append(("a res 0 constraint of the base cell", mk(21, []), C10, True))
H3.append(("the docs res 9 cell is contained by its res 8 parent", 0x8828308281FFFFF, 0x8928308280FFFFF, True))
H3.append(("the docs res 5 cell contains itself", 0x85283473FFFFFFF, 0x85283473FFFFFFF, True))
R15 = mk(21, D10 + [1, 2, 4, 0, 5])
H3.append(("a res 15 cell is contained by its res 14 parent", mk(21, D10 + [1, 2, 4, 0]), R15, True))
H3.append(("a res 15 cell is contained by its res 10 ancestor", C10, R15, True))
H3.append(("a res 15 cell is not contained by a res 10 cell of another digit", SIB, R15, False))
for name, b in BAD.items():
    H3.append(("a constraint that is no cell is refused: " + name, b, C10, None))
    H3.append(("a cell that is no cell is refused: " + name, C10, b, None))

# parents: (name, cell, res, want or None)
PARENT = [("the parent of the res 10 cell at res %d" % r, C10, r, CHAIN[r]) for r in range(0, 11)]
PARENT += [("a parent finer than the cell is refused", CHAIN[5], 6, None), ("a parent of no cell is refused",
                                                                           BAD["mode 2 (an edge)"], 3, None),
           ("the docs res 8 parent", 0x8928308280FFFFF, 8, 0x8828308281FFFFF)]


# ---- part 2 ----------------------------------------------------------------------------------------------------
P1 = L.proof("p1", "att", "m1", C10, 10, 2)
IF = [
    ("in force inside its term", [P1], "p1", 5, True),
    ("in force at its own asserted instant", [P1], "p1", 2, True),
    ("not in force before its own asserted instant", [P1], "p1", 1, False),
    ("not in force at its valid_until (half-open)", [P1], "p1", 10, False),
    ("not in force after its valid_until", [P1], "p1", 11, False),
    ("a proof stating no asserted instant is in force from the start", [L.proof("p1", "att", "m1", C10, 10)], "p1", 0, True),
    ("a proof stating no valid_until is not in force", [L.proof("p1", "att", "m1", C10, None, 2)], "p1", 5, False),
    ("withdrawn by its attester", [P1, L.withdraws("w", "att", "p1")], "p1", 5, False),
    ("withdrawn by a stranger: still in force", [P1, L.withdraws("w", "z", "p1")], "p1", 5, True),
    ("withdrawn by its subject: rule 1 only, still in force", [P1, L.withdraws("w", "m1", "p1")], "p1", 5, True),
    ("a withdrawal of another proof", [P1, L.proof("p2", "att", "m2", C10, 10), L.withdraws("w", "att", "p2")], "p1", 5, True),
    ("a proof not held waits on it", [P1], "px", 5, ["wait", "px"]),
    ("a row that is no proof is not in force", [P1, L.community("c", "a", None)], "c", 5, False),
]

# ---- part 3 ----------------------------------------------------------------------------------------------------
CON = CHAIN[5]
OUT = mk(22, D10[:6])             # a res 6 cell of another base cell
GP = L.proof("p1", "att", "m1", C10, 10, 2)
GP2 = L.proof("p2", "att", "m2", SIB, 10, 2)
OP = L.proof("po", "att", "m1", OUT, 10, 2)
AD = [
    ("one new member, proof cited, in force, contained", [GP, L.roster("v", "a", ["m1"], ["p1"], 5)], "v", True),
    ("two new members, both cited and contained", [GP, GP2, L.roster("v", "a", ["m1", "m2"], ["p1", "p2"], 5)], "v", True),
    ("a member with no cited proof is not admitted", [GP, L.roster("v", "a", ["m1"], [], 5)], "v", False),
    ("a cited proof of another member stands for no one else", [GP2, L.roster("v", "a", ["m1"], ["p2"], 5)], "v", False),
    ("one of two members uncited: nothing", [GP, GP2, L.roster("v", "a", ["m1", "m2"], ["p1"], 5)], "v", False),
    ("a proof outside the constraint cell does not admit", [OP, L.roster("v", "a", ["m1"], ["po"], 5)], "v", False),
    ("a lapsed proof does not admit", [GP, L.roster("v", "a", ["m1"], ["p1"], 10)], "v", False),
    ("a proof not begun at the version's instant does not admit", [GP, L.roster("v", "a", ["m1"], ["p1"], 1)], "v", False),
    ("a proof withdrawn in the version's past does not admit",
     [GP, L.withdraws("w", "att", "p1"), L.roster("v", "a", ["m1"], ["p1"], 5, ("w",))], "v", False),
    ("a withdrawal not in the version's past is not read there",
     [GP, L.withdraws("w", "att", "p1"), L.roster("v", "a", ["m1"], ["p1"], 5)], "v", True),
    ("a cited proof not held waits on it", [L.roster("v", "a", ["m1"], ["p1"], 5)], "v", ["wait", "p1"]),
    ("the least of several proofs not held", [L.roster("v", "a", ["m1", "m2"], ["pz", "py"], 5)], "v", ["wait", "py"]),
    ("a version not held waits on it", [GP], "v", ["wait", "v"]),
    ("a good proof and a bad one of the same member: nothing", [GP, OP, L.roster("v", "a", ["m1"], ["p1", "po"], 5)], "v", False),
    ("a version stating no instant admits nothing", [GP, L.roster("v", "a", ["m1"], ["p1"], None)], "v", False),
    ("a version with no new member concludes", [L.roster("v", "a", [], [], 5)], "v", True),
    ("a proof naming an index that is no cell does not admit",
     [L.proof("p1", "att", "m1", BAD["mode 2 (an edge)"], 10, 2), L.roster("v", "a", ["m1"], ["p1"], 5)], "v", False),
    ("a cited proof naming no new member is read by none", [GP, GP2, L.roster("v", "a", ["m1"], ["p1", "p2"], 5)], "v", True),
    ("a proof of the coarser cell than the constraint is not contained",
     [L.proof("p1", "att", "m1", CHAIN[4], 10, 2), L.roster("v", "a", ["m1"], ["p1"], 5)], "v", False),
]

# ---- part 4 ----------------------------------------------------------------------------------------------------
RC = [L.community("r1", "a", CHAIN[5]), L.community("r2", "a", CHAIN[3]), L.community("r3", "a", mk(21, D10[:4] + [1])),
      L.community("r4", "a", None), L.community("r5", "a", mk(21, D10 + [1, 2])),
      L.community("r6", "a", BAD["mode 2 (an edge)"]), L.community("r7", "a", C10)]
ROOMS = [
    ("the rooms whose constraint contains the cell", RC, C10, ["r1", "r2", "r7"]),
    ("a res 5 cell is in the res 5 and coarser rooms only", RC, CHAIN[5], ["r1", "r2"]),
    ("a cell that is no cell is in no room", RC, BAD["mode 2 (an edge)"], []),
    ("no records, no rooms", [], C10, []),
]


# ---- reading ---------------------------------------------------------------------------------------------------
def answers():
    out = []
    for _, a, b, _ in H3:
        out.append(L.contains(a, b))
    for _, h, r, _ in PARENT:
        out.append(L.parent(h, r))
    for _, rows, pid, at, _ in IF:
        out.append(L.in_force(conclude(rows), pid, at))
    for _, rows, row, _ in AD:
        out.append(L.admits_member(conclude(rows), row, CON))
    for _, recs, cell, _ in ROOMS:
        out.append(L.rooms_containing(recs, cell))
    return out


def norm(x):
    return list(x) if isinstance(x, tuple) else x


def wants():
    return [c[-1] for c in H3] + [c[-1] for c in PARENT] + [c[-1] for c in IF] + [c[-1] for c in AD] + [c[-1] for c in ROOMS]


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
    names = [c[0] for c in H3] + [c[0] for c in PARENT] + [c[0] for c in IF] + [c[0] for c in AD] + [c[0] for c in ROOMS]
    for n, g, w in zip(names, fwd, wants()):
        if g != w:
            out.append("%s: got %r, want %r" % (n, g, w))
    return out


PLANTS = ["parent_keeps_digit", "parent_res_unset", "contains_reversed", "mode_unread", "reserved_unread", "base_unread",
          "used7_unread", "unused_unread", "withdraw_unread", "expiry_inclusive_wrong", "before_asserted_unread",
          "no_end_in_force", "withdraw_future_read", "uncited_admits", "uncited_proof_other", "contained_unread",
          "in_force_unread", "cite_all_unread", "wait_unread", "rooms_reversed", "rooms_ungeo"]


def main():
    bad = problems()
    for p in bad:
        print("DIFF", p)
    base = [norm(a) for a in answers()]
    missed = 0
    for name in PLANTS:
        L.MUT.add(name)
        try:
            caught = [norm(a) for a in answers()] != base
        finally:
            L.MUT.discard(name)
        print("  plant %-24s %s" % (name, "caught" if caught else "NOT CAUGHT"))
        missed += not caught
    n = len(H3) + len(PARENT) + len(IF) + len(AD) + len(ROOMS)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not bad and not missed else "%d problems" % (len(bad) + missed), n, len(PLANTS) - missed, len(PLANTS)))
    return 1 if bad or missed else 0


def hx(v):
    return None if v is None else "%x" % v


def fixture(with_refs):
    """The fixture `location.json`: cells are written as hex strings (a cell can have bit 63 set)."""
    def enc(rows):
        refs = {}
        out = with_refs(rows, refs)
        for e in out:
            if e.get("cell") is not None:
                e["cell"] = hx(e["cell"])
        return out, refs
    out = {"contains": [], "parent": [], "in_force": [], "admits": [], "rooms": [], "constraint": hx(CON)}
    for (name, a, b, want) in H3:
        out["contains"].append({"name": name, "constraint": hx(a), "cell": hx(b), "want": want})
    for (name, h, r, want) in PARENT:
        out["parent"].append({"name": name, "cell": hx(h), "res": r, "want": hx(want)})
    for (name, rows, pid, at, want) in IF:
        r, refs = enc(rows)
        out["in_force"].append({"name": name, "rows": r, "refs": refs, "proof": pid, "at": at,
                                "wait": isinstance(want, list), "want": want if not isinstance(want, list) else False,
                                "wait_on": want[1] if isinstance(want, list) else None})
    for (name, rows, row, want) in AD:
        r, refs = enc(rows)
        out["admits"].append({"name": name, "rows": r, "refs": refs, "row": row, "wait": isinstance(want, list),
                              "want": want if not isinstance(want, list) else False,
                              "wait_on": want[1] if isinstance(want, list) else None})
    for (name, recs, cell, want) in ROOMS:
        r, refs = enc(recs)
        out["rooms"].append({"name": name, "rows": r, "refs": refs, "cell": hx(cell), "want": want})
    return out


if __name__ == "__main__":
    sys.exit(main())
