"""
root_placement.py: a row that states no `cohort_scope`, and where a reader places it (CC 2.6.1.11, "What a bundle
carries and names"; CC 2.1). A reference for `ciris_kernel::audience::placement_of`, with the checked model's world
(the Constitution's formal/root_placement/RootPlacement.tla, v1.0-rc23-pre15) beside it so the crate's answer is
read where the model reads it.

THE RULE, as the text (pre12) has it, and RootPlacement's RULE.md reads it:

    A row the first bundle of a lineage names MAY state no `cohort_scope`, and a later bundle of that lineage MAY name
    it again; every other row a bundle names states one. A bundle Valid under the reader's anchor places such a row at
    `federation`, and a bundle merely held places nothing. A key record or seat binding that states no `cohort_scope`
    waits on a Valid bundle that names it; a row of any other family that states none is Invalid. A record a bundle
    names by row id serves that bundle when a later record supersedes it. An accord invocation and an accord
    lifecycle row state no `cohort_scope`, since their payloads are closed, and a reader reads each at `federation`.

placement_of(family, stated, genesis), in this order (the accord check FIRST: a halt never waits on a bundle):
    1. an accord invocation (`accord:invoke:*`) or lifecycle row (`accord:lifecycle`, `accord:lifecycle:*`)
       -> ("at", "federation"), whatever it carries
    2. a row that states a scope -> ("at", that scope): a placement value is no door refusal (the one door rule is
       `cohort_scope` present and paired with its group id, CC 2.1), so nothing here refuses it
    3. a key record or seat binding (`key:record`, `identity:occurrence`) that a Valid bundle names -> federation
    4. the same, no Valid bundle names it -> ("wait",): no end, no refusal, until a Valid bundle is held
    5. any other family -> ("invalid",)
`genesis` is what the reader holds of the bundles that name the row: "valid" (one Valid under the reader's anchor),
"held" (held, none Valid) or "absent". "held" places nothing.

MUT (planted breaks, each caught by check_root_placement.py; the names are RootPlacement's plants where it has one):
    any_held             a bundle merely held places the row (RootPlacement_any_held)
    no_sentence          a row stating none is Invalid even where a Valid bundle names it (no_sentence)
    refuse_wait          an unplaced key record waits no longer: it is refused (refuse_wait)
    refuse_unnamed       it waits only until a bundle is in force: after that it is refused (refuse_unnamed)
    wide_door            a Valid bundle places a row of any family (wide_door)
    place_by_held        a bundle reads every held record of a place it names, not the rows it cites (place_by_held)
    in_force_only        the sentence reaches only the bundle at the head of what is held (in_force_only)
    strict               every row a later bundle names states a scope: a later bundle may not name a minted row again
                         (S1Scope "strict")
    scope_any            any bundle of the lineage may name a row stating none (S1Scope "any", NoNewUnplaced_any)
    superseded_void      a record a later record supersedes no longer serves the bundle that names it
    wait_any_family      the wait reaches every family, a content row too (Content "wait")
    accord_by_scope      an accord row waits or is refused like any other (the accord check is not first)
"""
MUT = set()

ACCORD_EXACT = ("accord:lifecycle",)
ACCORD_PREFIX = ("accord:invoke:", "accord:lifecycle:")
NAMEABLE = ("key:record", "identity:occurrence")        # a key record; a seat's binding is an identity:occurrence


def is_accord(family):
    return family in ACCORD_EXACT or family.startswith(ACCORD_PREFIX)


def placement_of(family, stated, genesis):
    """("at", scope) | ("wait",) | ("invalid",)."""
    if is_accord(family) and "accord_by_scope" not in MUT:
        return ("at", "federation")
    if stated is not None:
        return ("at", stated)
    if "no_sentence" in MUT:
        return ("invalid",)
    named = genesis == "valid" or (genesis == "held" and "any_held" in MUT)
    if named and (family in NAMEABLE or "wide_door" in MUT):
        return ("at", "federation")
    if family in NAMEABLE or "wait_any_family" in MUT:
        return ("invalid",) if "refuse_wait" in MUT else ("wait",)
    return ("invalid",)


# ---- the model's world: RootPlacement.tla's universe, SeatBy "key", Superseded "serves", the text's S1 ("first") ---
FAM = {"keyrec": "key:record", "seat": "identity:occurrence", "content": "chat:msg"}
ROWS = {      # family, author key, stated placement, the row it supersedes
    "H1": ("keyrec", "k1", None, ""), "H2": ("keyrec", "k2", None, ""), "H3": ("keyrec", "k3", None, ""),
    "SR": ("seat", "ks", None, ""),
    "H1p": ("keyrec", "k1", "federation", "H1"), "H2p": ("keyrec", "k2", "federation", "H2"),
    "H3p": ("keyrec", "k3", "federation", "H3"), "SRp": ("seat", "ks", "federation", "SR"),
    "H1u": ("keyrec", "k1", None, ""), "AH": ("keyrec", "ka", None, ""), "X": ("content", "ka", None, ""),
}
HK = frozenset({"k1", "k2", "k3"})
BUNDLES = {   # first, prev, holders, seats, cites, sigs
    "B1": (True, "", HK, {"ks"}, {"H1", "H2", "H3", "SR"}, HK),
    "B2": (False, "B1", HK, {"ks"}, {"H1p", "H2p", "H3p", "SRp"}, frozenset()),
    "B2a": (False, "B1", HK, {"ks"}, {"H1p", "H2p", "H3", "SRp"}, {"k1", "k2"}),
    "B3": (False, "B2", HK, {"ks"}, {"H1u", "H2p", "H3p", "SRp"}, {"k1", "k2"}),
    "B3m": (False, "B2", HK, {"ks"}, {"H1u", "H2p", "H3p", "SRp"}, {"k1"}),
    "B3r": (False, "B2", HK, {"ks"}, {"H1", "H2p", "H3p", "SRp"}, {"k1", "k2"}),
    "BX": (False, "B1", HK, {"ks"}, {"H1", "H2", "H3", "SR", "X"}, {"k1", "k2"}),
    "BA": (False, "B1", HK | {"ka"}, {"ks"}, {"H1", "H2", "H3", "SR", "AH"}, {"ka"}),
    "AB": (True, "", frozenset({"ka"}), set(), {"AH"}, {"ka"}),
}
STMTS = {"V2_1": ("B2", "k1"), "V2_2": ("B2", "k2"), "V2_3": ("B2", "k3")}
FINAL = ("ValidFed", "Valid", "Invalid")      # a verdict that, once given, never changes as more is held
ANCHOR = "B1"
ROOT_ROWS = ("H1", "H2", "H3", "SR")
UNIVERSES = {
    "all": ["B1", "H1", "H2", "H3", "SR", "H1p", "H2p", "H3p", "SRp", "B2", "V2_1", "V2_2", "V2_3"],
    "adv": ["B1", "H1", "H2", "H3", "SR", "AB", "AH", "X", "BX", "BA"],
    "ratchet": ["B1", "H1", "H2", "H3", "SR", "H1p", "H2p", "H3p", "SRp", "B2", "V2_1", "V2_2", "H1u", "B3", "B3m",
                "B3r"],
}


def ancestors(b):
    out = []
    while not BUNDLES[b][0] and BUNDLES[b][1]:
        b = BUNDLES[b][1]
        out.append(b)
    return out


def lineage_cites(b):
    return set().union(*[BUNDLES[a][4] for a in ancestors(b)]) if ancestors(b) else set()


class Reader:
    """One reader's held set S; every verdict is an operator of S (RootPlacement.tla's BV and RV)."""

    def __init__(self, held):
        self.S = frozenset(held)
        self.rows = self.S & ROWS.keys()
        self.bundles = sorted(self.S & BUNDLES.keys())
        self._bv = {}

    def place_of(self, c, b):
        """A named row is placed by its family and its author alone (CC 2.6.1.11); `wide_door` places any family."""
        fam, auth = ROWS[c][0], ROWS[c][1]
        B = BUNDLES[b]
        if fam == "keyrec" and auth in B[2]:
            return ("holder", auth)
        if fam == "seat" and auth in B[3]:
            return ("seat", auth)
        return ("any", c) if "wide_door" in MUT else ("none", c)

    def read_rows(self, b):
        cites = set(BUNDLES[b][4])
        if "place_by_held" in MUT:
            for r in self.rows:
                for c in BUNDLES[b][4]:
                    p = self.place_of(c, b)
                    if self.place_of(r, b) == p and p[0] != "none":
                        cites.add(r)
        return cites

    def unplaced(self, b):
        rr = sorted(self.read_rows(b))
        if any(self.place_of(c, b)[0] == "none" for c in rr):
            return True
        return any(c != d and self.place_of(c, b) == self.place_of(d, b) for c in rr for d in rr)

    def row_ok(self, c, b):
        if "superseded_void" in MUT and any(ROWS[r][3] == c for r in self.rows):
            return False
        if ROWS[c][2] is not None:
            return True
        if "no_sentence" in MUT:
            return False
        first = BUNDLES[b][0]
        if "scope_any" in MUT:
            s1 = True
        elif "strict" in MUT:
            s1 = first
        else:
            s1 = first or c in lineage_cites(b)
        head = not any(BUNDLES[d][1] == b for d in self.bundles)
        return s1 and ("in_force_only" not in MUT or head)

    def signers(self, b):
        return set(BUNDLES[b][5]) | {k for v, (over, k) in STMTS.items() if v in self.S and over == b}

    def BV(self, b):
        if b not in self._bv:
            self._bv[b] = self._bv_(b)
        return self._bv[b]

    def _bv_(self, b):
        first, prev, holders, seats, cites, _ = BUNDLES[b]
        if first and b != ANCHOR:
            return "NoConcl"                                  # step 3, not the reader's anchor
        if not first and prev not in self.S:
            return "Waiting"
        if not first and self.BV(prev) != "Valid":
            return "NoConcl"
        if any(c not in self.S for c in cites):
            return "Waiting"                                  # step 4, a named row not held
        if self.unplaced(b):
            return "NoConcl"
        if any(not self.row_ok(c, b) for c in self.read_rows(b)):
            return "NoConcl"
        sg = self.signers(b)
        if first and not holders <= sg:
            return "NoConcl"
        if not first:
            ph = BUNDLES[prev][2]
            if 2 * len(sg & ph) <= len(ph) or not ((holders - ph) <= sg):
                return "NoConcl"
        return "Valid"

    def valid_bundles(self):
        return [b for b in self.bundles if self.BV(b) == "Valid"]

    def in_force(self):
        v = self.valid_bundles()
        return [b for b in v if not any(BUNDLES[d][1] == b for d in v)]

    def genesis_of(self, r):
        named = [b for b in self.bundles if r in BUNDLES[b][4]]
        if any(self.BV(b) == "Valid" for b in named):
            return "valid"
        return "held" if named else "absent"

    def inputs(self, r):
        """What the crate is asked for row r over this held set: (family, stated, genesis)."""
        rw = ROWS[r]
        return FAM[rw[0]], rw[2], self.genesis_of(r)

    def RV(self, r):
        ans = placement_of(*self.inputs(r))
        if ans == ("at", "federation"):
            return "ValidFed"
        if ans == ("invalid",):
            return "Invalid"
        if "refuse_unnamed" in MUT and self.in_force():
            return "Invalid"
        return "Waiting"

    def verdict(self, o):
        return self.RV(o) if o in ROWS else self.BV(o) if o in BUNDLES else "Stmt"
