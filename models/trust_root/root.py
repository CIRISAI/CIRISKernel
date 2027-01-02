#!/usr/bin/env python3
"""The trust root's fork fold (persist's item 15): a root's lineage of genesis bundles, its count, its heads, the
fold at two tips, the bundle in force for one reader, and the root grants counted over it.

    the object   a bundle (`ceg-genesis-bundle/2`) is a signed object, not a row. Its payload: `holders`, `seats`
                 (serve_nodes), `charter` (one value), `version`, `family` (family_key_id, the lineage's name),
                 `recovery` (recovery_commitments: holder -> recovery key, keys exactly the holders) and `prev` (the
                 bundles it extends: refs.prev, then for a join refs.further_prev; refs.prev is the greatest version,
                 least id among equals, and a named predecessor in the past of another concludes nothing). `stmts` are its holders' statements, (key, iat), one per
                 key over the one payload; `iat` is the payload's.
    the count    the first bundle is counted over every holder it lists; a later one over a strict majority of its
                 predecessor's live holders; a JOIN by a strict majority of EACH named predecessor's live holders,
                 each voice a key that predecessor seats under the same key, whatever the charters, less the keys
                 retired across its branches (a join inherits the union of retired keys and spent commitments, and
                 revives nothing). A statement whose iat disagrees is Invalid on
                 its own, and the bundle is counted on the rest. A holder whose key is revoked with no bound leaves
                 the live holders; a statement its bound voids (on a bundle not at or before the bound) does not
                 count. The exception: a holder's own key recovery, a later bundle under that holder's recovery key
                 changing only its own seat (else `recovery_changes_other_seat`); a spent commitment (one a
                 recovery in the bundle's past used) concludes nothing. A recovery takes S'' like any bundle, the
                 holder (either key) its voice; recoveries of one seat are settled by T between them.
    the heads    `version` is prev's plus one (a join: the greater plus one) and `family` is prev's: a consistency
                 check, never ranked; a mismatch is Invalid, `genesis_bundle_malformed` with the detail `version_prev_mismatch`
                 (`family_key_id_changed` for the family); a join naming a predecessor in another's lineage past is
                 Invalid, `genesis_bundle_malformed` with the detail `further_prev_not_newest`; a recovery whose prev is in the
                 lineage past of a bundle its holder signed concludes nothing (`recovery_behind_head`). A later bundle is a counted change of the holders'
                 roster: it names the newest bundle in its signers' own past, and S'' and T at the fork point
                 apply to it as to a roster change (MINE, the Constitution's derived reading).
    the fold     two later bundles on one bundle are both tips, and no rule picks one. The holders and seats at
                 several tips are the guarded fold (CC 2.7.8). Tips whose regime differs do not fold: a bundle's
                 regime is its WHOLE charter, compared as one value (without recovery_commitments, which are per
                 holder), and the holders are then those common to the tips (and the seats likewise) until a bundle
                 names both. A holder one tip RECOVERED is common too, in force under the recovered key (CC 3.2 T6,
                 rc25: the retired key is no voice; ROOT_RECOVERY.md section 1). A recovery is a rotation of an
                 existing seat, not an addition: the key it seats is in
                 the fold only where the holder's seat itself is in (CC 2.6.1.11).
    in force     per reader, never global: the reader's anchor (a bundle id, or the holders' thumbprints) names its
                 first bundle (else `genesis_bundle_not_anchored`), and any other first bundle is void for it; the
                 reader's line starts at the newest bundle it acknowledged (acceptance edges with
                 attached_head_digest), read by its line, in the order it acknowledged them, else at its anchor: a
                 bundle behind one it acknowledged and not on its line is void for it, and so is every bundle built
                 on one, a join included (an acknowledgement closes what is behind it and admits nothing ahead, CC
                 2.7.9). A held, counted bundle that descends from the line through counted bundles moves the head
                 with no acknowledgement of its own (CC 3.2 T6, "What moves the head": "A later bundle moves it, and
                 nothing else does"); so does a sibling of a bundle on the line, counted on a predecessor it is
                 counted on, as a tip (CC 3.3.4: "A sibling of the acknowledged head is behind no line, and the two
                 wait as tips"). The bundles in force are the newest such bundles, several folded. A bundle with too
                 few statements does not count; one whose predecessor is not held is not placed. Callers pass
                 acknowledgement rows only as rows that close what is behind them.
    grants       a root grant EXISTS where it is counted at a strict majority (accord_majority) over the live
                 holders of the bundles it names, and their charters carry its duty; it names the newest bundles in
                 its signers' own past (signers who saw s2 name s1 and s2, and are counted over their fold, or the
                 common holders where charters differ; one naming only s1 by signers who saw s2 concludes nothing); one made under either
                 successor stands as a row. It RESOLVES for a reader only while its voices are a strict majority of
                 the holders IN FORCE at that reader (the fold at unjoined tips, the common holders where charters
                 differ; live and under the same key, so a voice under a key a recovery retired is no voice) and the
                 scope in force there carries the duty (several tips: what all carry). A later bundle re-scopes
                 existing grants with no re-issuance. Voices are addable: a holder seated later cosigns the same
                 grant (`cosign`), and resolution counts every voice the grant holds (existence stays the issuance
                 count over the bundle it names). The cost: a grant lapses when its voices stop being a strict
                 majority of the holders in force, whether by signers leaving or holders being added, and resolves
                 again once enough present holders have cosigned it.
    contested    two recoveries of one seat, neither in the other's past, are contested: neither replaces the seat
                 until a bundle names both, and the old key's seat stays as it was (the causal form of a spent
                 commitment).
    the costs    (a recovery concurrent with an amend that changes the charter used to leave the recovering holder no seat
                 in force until a bundle names both tips: no longer, ROOT_RECOVERY.md section 1.) While a fork stands, a key one tip rotated away still halts and
                 still counts as that holder's voice (holders are identity references, CC 2.6.1.11, CC 2.6.1.7: "The
                 holder is one voice under either of its keys"), in the fold and in the common holders alike; a holder
                 that rotated because its old key was taken is exposed until a join names both tips. The halt side
                 stops (a lift needs a majority); the count side is bounded (one voice whichever key signs); a join
                 ends it, the key the join seats being the holder's key (the Constitution session, 2026-12-18).
    residual    a holder's statement over a sibling bundle is not ordered against its grant, so it is not read; a grant on one tip is judged by the rows in its own past. It can matter only where that holder's voice is the
                 deciding one of an exact majority, and the statement over s2 and the grant on s1 are held evidence
                 the other holders can cite when they name both tips. A holder's own node that writes an acceptance
                 edge to each bundle it signs closes it for an honest holder.
    forked join  two joins of the same tips that do not fold with each other (their charters differ), neither in
                 the other's past, are contested: neither stands, and a reader that acknowledged them keeps the tips
                 they tried to join. A bundle naming every one settles them, counted by a strict majority of those
                 tips' common holders (so a forked settler ends at the same holders, never fewer). Two successors
                 of one bundle are no joins and fold as tips, and two joins under the SAME charter fold as any tips
                 do: concurrent successors are not contested.

    suites       the charter's `suites` member (CC 2.6.1.13): a map of exactly three members, each a non-empty set,
                 `signature` (COSE ids), `key_exchange` (wrap_algorithm strings), `digest` (COSE hash ids). Absent, the
                 default set (DEFAULT_SUITES: -70100; the two hybrid wraps; -16). In force for a reader: one bundle in
                 force, its suites; several tips, what EVERY tip names, an absent member read as the default set (never
                 a wait, never one chosen tip; CC 3.2 T6 for a contested join: the tips held before the joins). A suite
                 a tip adds is not in force until a join names the tips; one a tip retires is out at once; where the
                 tips share none of a kind, none of that kind is in force until a join. A reader with no bundle in
                 force (`genesis_bundle_not_anchored`) has the default set in force (CC 2.1, CC 2.6.1.13: "Absent
                 means the suites this document names"), while its holders, seats and grants fail closed. A recovery that changes `suites` is Invalid,
                 `recovery_changes_other_seat`; a member with a kind empty (or any other member) is
                 `genesis_bundle_schema`. The door (suite_door): a suite in force and implemented is ok; else
                 `suite_refused` with the kind and the cause, `not_in_force` first, never a wait.

Receipts, equivocation records and fork-attempt records move no head and are not read here.

MUT holds planted breaks, switched on by check_root.py.
"""

MUT = set()


def _same(a, b):
    """Two sequences of equal length holding the same members, in any order (the crate's same_set)."""
    a, b = tuple(a), tuple(b)
    return len(a) == len(b) and frozenset(a) == frozenset(b)


def _same_prev(a, b):
    """Two bundles extend the same bundles, compared as sets (0.5.1). Its callers read a settler's head, one bundle,
    so the order cannot differ there today; it is a set so that none is asked of a store."""
    return _same(a, b)

# The details and the refusal each is a detail of (the Constitution's token table, manifests/refusal_tokens.tsv at
# rc23-next 0e80f21, and CC 2.6.1.11's table of a malformed bundle's details). further_prev_not_newest is a detail of
# genesis_bundle_malformed, as CIRISVerify returns it: the Constitution's commit after 0e80f21 makes it one (0e80f21's
# table still lists it as a refusal of its own; re-pin the table at the tag). MUTATION detail_as_name: counted()
# and refusal() give the detail as the refusal name, with none.
DETAIL_OF = {
    "version_prev_mismatch": "genesis_bundle_malformed",
    "further_prev_not_newest": "genesis_bundle_malformed",
    "holder_key_retired": "genesis_bundle_malformed",
    "family_key_id_changed": "genesis_bundle_malformed",
    "recovery_commitments_not_holders": "genesis_bundle_malformed",
    "recovery_changes_other_seat": "genesis_bundle_malformed",
    "recovery_commitment_mismatch": "genesis_bundle_count_unmet",
    "recovery_commitment_spent": "genesis_bundle_count_unmet",
}

# PROTOTYPE (r78 q4, pending the Constitution): UNION VOIDING. A bundle behind ANY of the reader's settled
# acknowledgements is void, whatever their concurrency (the monotone line over the union of the person's
# acknowledgement rows); each acknowledgement still settles only over its own past. Off: a row closes nothing a row
# concurrent with it settled.
UNION_VOIDING = [False]


# The default suites, as wire values (CC 2.6.1.13 "Suites in force", by reference): the composite signature of
# CC 2.6.1.7 (-70100; -70101, the hash-floor suite, is defined and is not among them), the hybrid key exchanges of
# CC 3.3.2 and CC 2.6.1.11 (the classical v1 string is named only as refused), the digest of CC 2.6.1.3 (SHA-256).
SUITE_KINDS = ("signature", "key_exchange", "digest")
DEFAULT_SUITES = {
    "signature": frozenset({-70100}),
    "key_exchange": frozenset({"x25519_mlkem768_aes256_gcm_hkdf_sha256", "xwing_hpke_aes256_gcm_hkdf_sha256"}),
    "digest": frozenset({-16}),
}


def suites_of(charter):
    """The charter's `suites` member as {kind: frozenset}, or None where the member is absent."""
    if not isinstance(charter, dict) or "suites" not in charter: return None
    m = charter["suites"]
    return {k: frozenset(v) for k, v in m.items()} if isinstance(m, dict) else {}


def suites_schema_ok(charter):
    """CC 2.6.1.13: a map of exactly three members, each a non-empty set; an empty map, a missing or empty member, or
    any other member is `genesis_bundle_schema` (MUTATION empty_kind_allowed: a kind present with no suite passes)."""
    if not isinstance(charter, dict) or "suites" not in charter: return True
    m = charter["suites"]
    if not isinstance(m, dict) or any(k not in SUITE_KINDS for k in m): return False
    if "empty_kind_allowed" in MUT: return bool(m)
    return set(m) == set(SUITE_KINDS) and all(len(m[k]) > 0 for k in SUITE_KINDS)


def suite_door(kind, alg, in_force, implemented):
    """The door (CC 2.6.1.13): ("ok",) where `alg` of `kind` is in force and implemented; else ("suite_refused", kind,
    cause), the cause `not_in_force` or `not_implemented`, and a suite neither is `not_in_force` (MUTATION
    not_implemented_wins: the other way round; door_waits: a refusal is a wait). Never a wait."""
    inf = alg in in_force.get(kind, ())
    imp = alg in implemented.get(kind, ())
    if inf and imp: return ("ok",)
    if "not_implemented_wins" in MUT: why = "not_implemented" if not imp else "not_in_force"
    else: why = "not_in_force" if not inf else "not_implemented"
    if "door_waits" in MUT: return ("wait", kind, why)
    return ("suite_refused", kind, why)


INVALID, VOID, CONCLUDED, REFUSED = "invalid", "void", "concluded", "refused"


C0 = {"name": "c0", "duties": ("infra",)}


def bundle(id, family, version, holders, prev=(), charter=C0, seats=(), stmts=None, iat=0, recovery=None,
           recovers=None, names=(), settles=None, rotates=None):
    """A bundle. stmts defaults to every holder of the predecessor... callers name them. recovers: (holder, new key).
    rotates: (old key, new key), a holder's routine rotation by an ordinary counted bundle (the old key is LEFT); or a
    tuple of such pairs, a bundle that rotates several holders (0.6: a set, CC 2.6.1.11 "Which key a later bundle
    seats" says it of each holder)."""
    if rotates and isinstance(rotates[0], str): rotates = (tuple(rotates),)
    holders = tuple(holders)
    rec = dict(recovery) if recovery is not None else {k: "r:" + k for k in holders}
    return {"id": id, "kind": "bundle", "family": family, "version": version, "holders": holders,
            "prev": tuple(prev), "charter": charter, "seats": tuple(seats), "iat": iat, "recovery": rec,
            "stmts": tuple(stmts if stmts is not None else ((k, iat) for k in holders)), "recovers": recovers,
            "names": tuple(names), "settles": settles, "rotates": tuple(tuple(r) for r in rotates) if rotates else ()}


def revoke(key, bound=None, by=None, past=(), acknowledged_first=()):
    """A revocation of `key`; `bound` the last bundle its statements are good on (None: no bound); `by` the key that
    signed the row (default: `key` itself). Only a key's OWN revocation counts (CC 2.6.1.11, ruling 0.6.13).
    `past`: the bundles the revocation row has in its own causal past (CC 2.4.1.1: "Its voice on any other counted row
    stands only where the revocation has that row in its past"); none by default.
    `acknowledged_first`: the bundles whose act the READER acknowledged by a row of its own that has no such revocation in its
    own past (CC 2.4.1.1: "An act a reader acknowledged keeps all three for that reader"; "Where that own row does not have
    the end in its past, the reader held those rows before the end"). A bundle the reader merely held first is NOT among
    them: "Holding a counted row first spares no voice on it." A fact of the store that holds the reader's rows; none by default."""
    return {"kind": "revoke", "key": key, "bound": bound, "by": key if by is None else by, "past": tuple(past),
            "acknowledged_first": tuple(acknowledged_first)}


def ack(id, head, names=()):
    """A row of the root's lane: an acceptance edge whose attached_head_digest names bundle `head`."""
    return {"id": id, "kind": "ack", "head": head, "names": tuple(names)}


def receipt(id, signer, acts, names=()):
    """A receipt (CC 2.7.5, family `act:ack`): `signer` acknowledges each act in `acts` (a bundle or a grant id). It names no head.
    A row of the root's lane; the model reads no more of it (its placement, its past and the cuts of its signer are the host's)."""
    return {"id": id, "kind": "receipt", "signer": signer, "acts": tuple(acts), "names": tuple(names)}


def cut_t(id, act, t, names=()):
    """The host's fact t for `act` (CC 2.7.5: "receipts are held from n - t + 1 of the n members at its head, where t can
    cut it"): the number of voices that can cut the act. No text states it for a root's act (ROOT_RECOVERY.md "Asked"): an
    act with no such row is settled by nothing, which reads as today."""
    return {"id": id, "kind": "cut", "act": act, "t": t, "names": tuple(names)}


def cosign(id, of, signer, names=()):
    """A row of the root's lane: a later cosignature of grant `of` by `signer` (under the grant's own family and row
    id, as a cosigned row short of its count is held, CC 3.3.4): a voice added to the grant."""
    return {"id": id, "kind": "cosign", "of": of, "signer": signer, "names": tuple(names)}


def halt(id, signer, names=()):
    """A row of the root's lane: a holder's halt (CC 4.2.1), one holder's row that counts nobody: it halts for a
    reader where its signer is a holder in force there."""
    return {"id": id, "kind": "halt", "signer": signer, "names": tuple(names)}


def grant(id, bundle_id, to, scope, signers, identity=("user",), duty="infra", names=()):
    """A root grant: a row counted over the holders of the bundles it names (`bundle_id`, one id or several), naming
    key `to` for room `scope`, of `duty` (the duty the bundles' charters must carry). `names`: the rows it names
    (acceptance edges and earlier grants); the bundles its signers had seen are derived from its causal past
    (seen_of)."""
    named = (bundle_id,) if isinstance(bundle_id, str) else tuple(bundle_id)
    return {"id": id, "kind": "grant", "bundle": named[0], "bundles": named, "to": to, "scope": scope,
            "signers": tuple(signers), "identity": tuple(identity), "duty": duty,
            "names": tuple(names)}


def sub_delegations(charter):
    """The duties for which a charter carries sub_delegation."""
    return frozenset(charter.get("sub_delegation", ())) if isinstance(charter, dict) else frozenset()


def duties(charter):
    """The duties a charter carries (its scope)."""
    return frozenset(charter.get("duties", ())) if isinstance(charter, dict) else frozenset()


def covers(have, want):
    """A duty held covers the duty wanted (CC 4.5.5, "Sub-scope matching is directional"): equal, or the wanted one
    narrower by a `:` segment. A parent token satisfies a check for its child; a child never satisfies a check for its
    parent (MUTATION subscope_widens: either way). seat::covers in the crate."""
    if "subscope_widens" in MUT:
        return have == want or have.startswith(want + ":") or want.startswith(have + ":")
    return have == want or want.startswith(have + ":")


def carries(held, duty):
    """A set of duties (a charter's scope, or its sub_delegation) carries `duty`: one of them covers it (CC 3.2 T6:
    "that bundle's charter covers it"; MUTATION subscope_unread: an exact match only)."""
    if "subscope_unread" in MUT: return duty in held
    return any(covers(d, duty) for d in held)


def reader(anchor=None, thumbs=None, acks=(), after=None):
    """A reader: its anchor (a first bundle's id, or the holders' thumbprints), and its acknowledgement rows: `acks`
    the bundle each acknowledges, and `after`, per row, the positions of the reader's earlier rows its own causal past
    names (a person's devices sign concurrently: two rows neither naming the other). None: one chain, each row with
    every earlier one in its past."""
    if after is not None: after = tuple(tuple(a) for a in after)
    return {"anchor": anchor, "thumbs": frozenset(thumbs) if thumbs is not None else None, "acks": tuple(acks),
            "after": after}


def ack_pasts(rd):
    """Per acknowledgement row (by position), the positions of the reader's rows in its own causal past (closed)."""
    n, after = len(rd["acks"]), rd.get("after")
    out = []
    for i in range(n):
        direct = range(i) if after is None else after[i]
        got = set()
        for j in direct:
            if j < i: got |= {j} | out[j]
        out.append(got)
    return out





class Root:
    def __init__(self, bundles, revokes=(), grants=()):
        self.by = {b["id"]: b for b in bundles}
        self.revokes = list(revokes)
        self.rows = {g["id"]: g for g in grants}            # the root's lane: grants and acceptance edges
        self.grants = {g["id"]: g for g in grants if g["kind"] == "grant"}
        self._past, self._concl = {}, {}
        self.receipts = [g for g in grants if g["kind"] == "receipt"]
        self.cut_of = {g["act"]: g["t"] for g in grants if g["kind"] == "cut"}
        # a holder is one voice whatever key it signs with: its key, its recovery key, and the key a recovery seats,
        # or a routine rotation; read only from CONCLUDED recoveries and rotations (review-53's r116 K2: a row that
        # concludes nothing merges no keys), over a bundle's own past while it is counted (owner(k, at))
        self._order = [b["id"] for b in bundles]
        self._own_at, self._own_all = {}, None

    def _owner_map(self, ids, own_rotation=None):
        """The union of keys from the concluded recoveries in `ids` (the holder, the key it seats and its recovery key)
        and the concluded rotations signed by the old key (MUTATION owner_any_row: every held row, concluded or not, in
        or out of the bundle's past, as before r116)."""
        own = {}
        def find(k):
            while own.get(k, k) != k: k = own[k]
            return k
        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb: own[max(ra, rb)] = min(ra, rb)
        ids = set(ids)
        for i in self._order:
            if i not in ids: continue
            b = self.by[i]
            if "owner_any_row" not in MUT and not self.counted(i)[0]: continue
            if b.get("recovers") is not None and len(b["prev"]) == 1 and b["prev"][0] in self.by:
                h, new = b["recovers"]
                rk = self.by[b["prev"][0]]["recovery"].get(h)
                for k in (new, rk):
                    if k is not None: union(h, k)
            for r in self.signed_rotations(b):
                if "rotation_unsigned_leaves" not in MUT or r[0] in self.voices(b): union(*r)
        # the bundle being counted reads its own rotation, where the old key signs it: the holder's consent under the
        # key its predecessor seats (it cannot wait on its own conclusion)
        r = self.by[own_rotation] if own_rotation is not None else None
        if r is not None:
            for x in self.signed_rotations(r):
                if x[0] in self.voices(r): union(*x)
        return own

    def owner(self, k, at=None):
        """The holder a key speaks for: its key, its recovery key, and the key a recovery or a rotation seats are one
        voice. `at`: as bundle `at` reads it while it is counted, from the concluded bundles in its own past; None: from
        every concluded bundle (read only once the counts are done). A bundle being counted also reads its own rotation,
        where the old key signs it."""
        if at is None:
            if self._own_all is None: self._own_all = self._owner_map(self.concluded())
            m = self._own_all
        else:
            if at not in self._own_at:
                self._own_at[at] = self._owner_map(self._order if "owner_any_row" in MUT else self.past(at),
                                                   own_rotation=at)
            m = self._own_at[at]
        while m.get(k, k) != k: k = m[k]
        return k

    # ---- the lineage --------------------------------------------------------------------------------------
    def past(self, i):
        """The bundles in i's past (by prev), not i."""
        if i not in self._past:
            out = set()
            for p in self.by[i]["prev"]:
                if p in self.by:
                    out.add(p); out |= self.past(p)
            self._past[i] = frozenset(out)
        return self._past[i]

    def line(self, i):
        return self.past(i) | {i}

    # ---- the count ----------------------------------------------------------------------------------------
    def own_revokes(self):
        """The revocations that count: a key's own rows (MUTATION foreign_revocation: any signer's)."""
        return [r for r in self.revokes if r.get("by", r["key"]) == r["key"] or "foreign_revocation" in MUT]

    def unbounded(self):
        return frozenset(r["key"] for r in self.own_revokes() if r["bound"] is None)

    def live(self, holders):
        if "revoked_counts" in MUT: return frozenset(holders)
        return frozenset(holders) - self.unbounded()

    def voices(self, b, settled=False):
        """The keys whose statement on b counts: iat agreeing, not voided by a bound. (A key revoked with no bound
        leaves the live holders, so a later count reads none of its statements: `base`.)"""
        out = set()
        for k, iat in b["stmts"]:
            if iat != b["iat"] and "iat_unread" not in MUT: continue            # Invalid on its own
            # the first bundle's count stands against any bound (CC 2.6.1.11; MUTATION first_bound_read). The
            # effective bound is the MINIMUM across a key's revocations (CC 2.4.1.1): the statement counts only
            # on a bundle at or before every bound (MUTATION bound_any: before any one of them)
            # a revocation that has b in its own past spares the statement, bounded or not (CC 2.4.1.1; `spared`)
            oks = [(r["bound"] in self.by and b["id"] in self.line(r["bound"])) or self.spared(r, b)
                   or (settled and self.settled_over(b))
                   for r in self.own_revokes() if r["key"] == k and r["bound"] is not None]
            ok = any(oks) if "bound_any" in MUT else all(oks)
            if oks and (b["prev"] or "first_bound_read" in MUT) and "bound_unread" not in MUT and not ok:
                continue                                                          # after the bound
            out.add(k)
        return frozenset(out)

    def spared(self, r, b):
        """The revocation row `r` spares a key's statement on bundle `b`, bounded or not (CC 2.4.1.1: "Its voice on any other
        counted row stands only where the revocation has that row in its past, or a settled act was counted over it"; "An act a
        reader acknowledged keeps all three for that reader": `acknowledged_first`; "Holding a counted row first spares no
        voice on it"). A settled act counted over b spares as well, for every reader (`settled_over`, read by rule 6 only).
        MUTATION revocation_past_unread: no revocation has a past; acknowledged_first_unread: the reader's acknowledgement
        spares nothing; held_first_spares: every bundle is spared (whatever the reader held first)."""
        if "held_first_spares" in MUT: return True
        return ("revocation_past_unread" not in MUT and b["id"] in r.get("past", ())) or \
               ("acknowledged_first_unread" not in MUT and b["id"] in r.get("acknowledged_first", ()))

    def ended_at(self, k, b, settled=False):
        """Key k is out of the holders the count of bundle b is taken over: revoked with no bound, and its statement on b is not
        a voice that stands (every revocation of it spares b, and it made a statement on b). "A voice that stands counts in that
        row's count, and its holder is among those the count is taken over" (CC 2.4.1.1); out of every count that is not spared
        (CC 3.2 T8 (viii)). The one function the count (`live_at`) and rule 6 (`counting_voices`) both ask. `settled`: a settled
        act counted over b also spares it, for every reader: asked by rule 6 only, since such an act presupposes that b counted
        already, on the voices that stand without it (a count asking it would ask its own answer)."""
        if k not in self.unbounded(): return False
        if "spared_voice_base_unread" in MUT: return True
        if k not in self.voices(b, settled): return True
        sp = settled and self.settled_over(b)
        return not all(sp or self.spared(r, b) for r in self.own_revokes() if r["key"] == k and r["bound"] is None)

    def settled_over(self, b):
        """A settled act was counted over bundle b (CC 2.4.1.1: "or a settled act was counted over it"): a counted bundle
        built on b, or a grant that names b and is counted over the holders of the bundles it names (`grant_counts`; the bundles counted), with receipts held from n - t + 1 of the n members at b, its head
        (`settled`). MUTATION settled_act_unread: none is."""
        if "settled_act_unread" in MUT: return False
        if self._concl.get(b["id"], (None, None))[1] == "cycle": return False      # b is being counted right now
        acts = [c for c in self.by.values() if b["id"] in c["prev"] and self._concl.get(c["id"], (None, None))[1] != "cycle"
                and self.counted(c["id"])[0]]
        acts += [g for g in self.grants.values() if b["id"] in g["bundles"] and all(self.counted(n)[0] for n in g["bundles"])
                 and self.grant_counts(g)]
        return any(self.settled(a, b) for a in acts)

    def settled(self, act, head):
        """`act` (a bundle or a grant) is settled at `head`: receipts held from n - t + 1 of the n members at the head, t the
        host's fact for the act (`cut_t`; none: not settled). The members are the holders `head` seats that are not ended
        (a holder ended gives none, MUTATION receipt_of_ended_counted: it does); a receipt by a signer of the act keeps
        nothing (CC 2.7.5, 2.7.3; MUTATION receipt_by_signer_counted); MUTATION receipts_short_by_one: n - t receipts
        settle; settled_any_counted: a counted act is settled with no receipt."""
        if "settled_any_counted" in MUT: return True
        t = self.cut_of.get(act["id"])
        if t is None: return False
        members = frozenset(head["holders"]) if "receipt_of_ended_counted" in MUT else self.live(head["holders"])
        n = len(members)
        if not 1 <= t <= n: return False
        signed = {k for k, _ in act["stmts"]} if "stmts" in act else set(act["signers"])
        out = {self.owner(k) for k in signed} if "receipt_by_signer_counted" not in MUT else set()
        got = {self.owner(r["signer"]) for r in self.receipts if act["id"] in r["acts"]
               and r["signer"] in members and self.owner(r["signer"]) not in out}
        return len(got) >= n - t + (0 if "receipts_short_by_one" in MUT else 1)

    def live_at(self, holders, b):
        """`live`, for the count of bundle b: a holder whose voice on b stands stays among those the count is taken over."""
        if "revoked_counts" in MUT: return frozenset(holders)
        return frozenset(k for k in holders if not self.ended_at(k, b))

    def counting_voices(self, b, settled=True):
        """The keys whose statement on b COUNTS as the holder's say: `voices`, less a key that is out of the holders b's count is
        taken over (`ended_at`), a settled act counted over b sparing as well (for every reader). Read by rule 6's double signers: "no say only where its own statement counts in
        the other successor" (CC 8.3.4, CC 3.2 T6 One say). MUTATION revoked_statement_voiced: such a statement is voiced."""
        v = self.voices(b, settled)
        if not b["prev"] or "revoked_statement_voiced" in MUT: return v
        return frozenset(k for k in v if not self.ended_at(k, b, settled))

    def consistent(self, b):
        return self.inconsistency(b) is None

    def inconsistency(self, b):
        """Why b is Invalid or waits, by the text's tokens (CC 2.6.1.11, CC 3.2), or None: a refusal name, or a detail
        (DETAIL_OF), which counted() reports under its refusal name and refusal() gives apart."""
        ps = [self.by[p] for p in b["prev"] if p in self.by]
        if len(ps) != len(b["prev"]): return "waiting"      # one not held: the verdict Waiting (no token: waits_on)
        if set(b["recovery"]) != set(b["holders"]) and "commitments_unread" not in MUT: return "recovery_commitments_not_holders"
        if not suites_schema_ok(b["charter"]): return "genesis_bundle_schema"
        if not ps: return None
        if "version_unread" not in MUT and b["version"] != max(p["version"] for p in ps) + 1: return "version_prev_mismatch"
        if "family_unread" not in MUT and any(p["family"] != b["family"] for p in ps): return "family_key_id_changed"
        if len(ps) >= 2:
            # the join's wire: refs.prev is the greatest version, least id among equals; refs.further_prev the rest;
            # a named predecessor in the lineage past of another is Invalid
            if "join_prev_unread" not in MUT and b["prev"][0] != min(b["prev"], key=lambda i: (-self.by[i]["version"], i)):
                return "version_prev_mismatch"
            if any(a in self.past(c) for a in b["prev"] for c in b["prev"]): return "further_prev_not_newest"
        # a join inherits the union of its branches, and any later bundle reads its predecessors' lines: a key retired
        # by a counted recovery or left by a routine rotation on any of them stays so; seating a holder at it is
        # Invalid, holder_key_retired. The holder comes back only under a new key (MUTATION retired_reseat_allowed)
        if "retired_reseat_allowed" not in MUT:
            gone = self.retired(b["prev"]) | self.left(b["prev"])
            if any(k in gone for k in b["holders"]): return "holder_key_retired"
        return None

    def retired(self, prevs):
        """The keys retired across the branches of `prevs`: every key a recovery in their lines rotated out. A join
        inherits the union, and revives nothing (MUTATION retired_unread)."""
        if "retired_unread" in MUT: return frozenset()
        out = set()
        for p in prevs:
            for x in self.line(p):
                q = self.by[x]
                if q.get("recovers") is not None: out.add(q["recovers"][0])
        return frozenset(out)

    def spent(self, prevs):
        """The recovery commitments spent across the branches of `prevs`: for each counted-or-not recovery in their
        lines, the commitment its predecessor carried for the holder it recovers."""
        out = set()
        for p in prevs:
            for x in self.line(p):
                q = self.by[x]
                if q.get("recovers") is not None and len(q["prev"]) == 1 and q["prev"][0] in self.by:
                    c = self.by[q["prev"][0]]["recovery"].get(q["recovers"][0])
                    if c is not None: out.add(c)
        return frozenset(out)

    def left(self, prevs):
        """The keys a routine rotation left across the branches of `prevs`: each key a bundle in their lines rotated
        a holder away from (`rotates`). Like a retired key, it stays so (MUTATION retired_unread)."""
        if "retired_unread" in MUT: return frozenset()
        return frozenset(r[0] for p in prevs for x in self.line(p) for r in self.signed_rotations(self.by[x]))

    def signed_rotations(self, b):
        """b's routine rotations where the old key signs b: the one reading of `rotates` (a SET, 0.6), for the owner map
        and for the keys left (review-53's K5: a removal declaring `rotates` without the old key's statement leaves no
        key; MUTATION rotation_unsigned_leaves: every declared rotation). Each pair is read on its own: a malformed one
        links no keys and the others still count (MUTATION rotation_all_or_none: one malformed pair voids every pair;
        rotation_first_only: only the first pair is read, as before 0.6)."""
        rs = list(b.get("rotates") or ())
        if "rotation_first_only" in MUT: rs = rs[:1]
        out = []
        for r in rs:
            if not ("owner_any_row" in MUT or "rotation_unsigned_leaves" in MUT or r[0] in self.voices(b)): continue
            # 0.5.2 (CIRISKernel#63): a rotation is of the SHAPE of one: the old key a predecessor seats and b does not,
            # the new key b seats and no predecessor does. A declared rotation onto a key a predecessor already seats
            # (another holder's) is a removal, and links no keys (MUTATION rotation_shape_unread)
            if "rotation_shape_unread" not in MUT and not self.rotation_shaped(b, r): continue
            out.append(r)
        if "rotation_all_or_none" in MUT and len(out) != len(rs): return []
        return out

    def rotation_shaped(self, b, r):
        old, new = r
        ps = [self.by[p] for p in b["prev"] if p in self.by]
        return (old != new and old not in b["holders"] and new in b["holders"]
                and any(old in p["holders"] for p in ps) and not any(new in p["holders"] for p in ps))

    def rotates_holder(self, b, k):
        """b's signed rotation moves holder k (under the key k) to a new key: b keeps that holder, it does not remove it
        (CC 2.6.1.11: a later bundle seats a holder at a new key where the holder's statement under its current key
        counts in it; MUTATION rotation_is_removal: as 0.5.1, a rotation removes the old key's holder)."""
        if "rotation_is_removal" in MUT: return False
        return any(r[0] == k for r in self.signed_rotations(b))

    def holder_ident(self, tips, recoveries=False):
        """The fold's holder identity at `tips`: keys are one holder where a signed, concluded rotation on the tips'
        lines links them (routine rotations only; a recovery keeps its own reading in the fold). A function from a key
        to its holder's least key (MUTATION fold_by_key: every key its own holder, as 0.5.1).
        `recoveries`: a counted recovery on the lines links the key it replaces and the key it seats as well. Only the
        common holders of tips whose regimes differ ask for it (fold): there "A holder that one tip recovered is common
        too" (CC 3.2 T6, rc25), the holder is the one identity under both keys."""
        if "fold_by_key" in MUT: return lambda k: k
        lines = set().union(*[self.line(t) for t in tips]) if tips else set()
        own = {}
        def find(k):
            while own.get(k, k) != k: k = own[k]
            return k
        for i in self._order:
            if i not in lines or not self.counted(i)[0]: continue
            links = list(self.signed_rotations(self.by[i]))
            if recoveries and self.by[i].get("recovers") is not None: links.append(tuple(self.by[i]["recovers"]))
            for r in links:
                a, c = find(r[0]), find(r[1])
                if a != c: own[max(a, c)] = min(a, c)
        return find

    def meets(self, b, voices, within=None, prevs=None, consent=None, floor=True):
        """b's count on `voices`: one predecessor, a strict majority of its live holders; a JOIN, a strict majority
        of EACH named predecessor's live holders, each voice a key that predecessor seats under the same key, less the
        keys retired across its branches (MUTATION join_common_base: a strict majority of the holders common to
        them). `within`: only these holders (the fold's); `prevs`: these predecessors only (a merge counted without
        the void bundles it names)."""
        prevs = tuple(prevs if prevs is not None else b["prev"])
        if not prevs: return False
        if "count_over_own" in MUT:
            bases = [self.live(b["holders"])]
        elif len(prevs) >= 2 and "join_common_base" in MUT:
            bases = [self.live(frozenset.intersection(*[frozenset(self.by[p]["holders"]) for p in prevs]))]
        elif len(prevs) >= 2 and "join_union" in MUT:
            bases = [self.live(frozenset().union(*[frozenset(self.by[p]["holders"]) for p in prevs]))]
        else:
            gone = self.retired(prevs) if len(prevs) >= 2 else frozenset()
            bases = [self.live_at(self.by[p]["holders"], b) - gone for p in prevs]
        if within is not None: bases = [x & within for x in bases]
        # a later bundle also needs min(2, seats) voices in each predecessor's base, `seats` the holders that
        # predecessor LISTS (CC 2.6.1.11, 4.5.13; MUTATION one_voice_concludes: the floor dropped)
        floors = [1 if "one_voice_concludes" in MUT or not floor else min(2, len(frozenset(self.by[p]["holders"]))) for p in prevs] \
            if len(bases) == len(prevs) else [1] * len(bases)
        if not all(2 * len(frozenset(voices) & x) > len(x) and len(frozenset(voices) & x) >= f
                   for x, f in zip(bases, floors)): return False
        # who else signs a join (CIRISVerify's per-bundle read, the Constitution's reading 1; MUTATION
        # join_signers_unread: nobody else)
        # each holder a later bundle adds signs it too, as does each holder whose recovery commitment it changes (CC
        # 2.6.1.11, "How a bundle is counted"; a join reads it over each predecessor). MUTATION join_signers_unread:
        # nobody else; added_signers_join_only: only a join's
        # a bounded settler adds nobody: it states nothing of its own and names which contested sibling stands, whose
        # added holders consented by signing it; it needs exactly its own count (the Constitution's ruling; MUTATION
        # settler_signs_for_added: it is read as adding the sibling's holders)
        if prevs and "count_over_own" not in MUT and "join_common_base" not in MUT and "join_union" not in MUT \
                and "join_signers_unread" not in MUT and ("added_signers_join_only" not in MUT or len(prevs) >= 2) \
                and ("settler_signs_for_added" in MUT or not self.bounded_settler(b)):
            # `consent`: the voices read for the holders that must sign it (default: `voices`)
            cv = frozenset(voices if consent is None else consent)
            return all(cv & ks for _, ks in self.join_signers(b, prevs))
        return True

    def join_signers(self, b, prevs=None):
        """The holders of later bundle b that must sign it beside its predecessors' majorities, each with the keys its
        statement may be under (CC 2.6.1.11, "How a bundle is counted": "Each holder it adds signs it too, as does each
        holder whose recovery commitment it changes", for every later bundle; a join reads both over each predecessor,
        reading 1): (a) a holder no named predecessor seats, under its own key; (b) a holder whose recovery commitment
        in b differs from the one any named predecessor seating it carries, under a key some predecessor seats it at and
        no recovery in b's branches retired. So after a recovery on one branch, a join carries the recovered holder's
        voice. [(holder, keys)], in b's holder order. A recovery is the exception to the count, and is never read here.
        """
        prevs = tuple(prevs if prevs is not None else b["prev"])
        gone = self.retired(prevs)
        out = []
        for h in b["holders"]:
            own = lambda k: self.owner(k, at=b["id"])
            at = [(p, k) for p in prevs for k in self.by[p]["holders"] if own(k) == own(h)]
            if not at:
                out.append((h, frozenset([h])))
            elif any(self.by[p]["recovery"].get(k) != b["recovery"].get(h) for p, k in at):
                out.append((h, frozenset(k for _, k in at if k not in gone)))
        return out

    def contested_join(self, i):
        """A join (two predecessors or more) contested by a rival: a concluded join of the same predecessors under
        another charter, neither in the other's past. Joins that do not fold with each other may not both stand.
        Two successors of one bundle are no joins and fold as tips; two joins under the SAME charter fold as any
        tips do (MUTATION joins_fork_both: no join is contested)."""
        if "joins_fork_both" in MUT: return False
        b = self.by[i]
        if len(b["prev"]) < 2 or not self.counted(i)[0]: return False
        return any(x["id"] != i and len(x["prev"]) >= 2 and frozenset(x["prev"]) == frozenset(b["prev"])
                   and self.regime(x["id"]) != self.regime(i) and x["id"] not in self.past(i) and i not in self.past(x["id"])
                   and self.counted(x["id"])[0] for x in self.by.values())

    def base(self, b):
        """The live holders whose statements on b are voices: its predecessor's; a join's, each named predecessor's
        (the union, less the keys retired across its branches; its count is per predecessor, `meets`)."""
        if "count_over_own" in MUT: return self.live(b["holders"])
        ps = [self.by[p] for p in b["prev"]]
        if not ps: return frozenset()
        if len(ps) == 1: return self.live_at(ps[0]["holders"], b)
        return self.live_at(frozenset().union(*[frozenset(p["holders"]) for p in ps]), b) - self.retired(b["prev"])

    def recovery_ok(self, b):
        """A holder's own key recovery: (True, None), (False, reason), or None where b is no recovery."""
        if b.get("recovers") is None: return None
        h, new = b["recovers"]
        if len(b["prev"]) != 1: return (False, "recovery_changes_other_seat")
        p = self.by[b["prev"][0]]
        rk = p["recovery"].get(h)
        if rk is None or not any(k == rk and iat == b["iat"] for k, iat in b["stmts"]): return (False, "recovery_commitment_mismatch")
        # a recovery whose prev is in the lineage past of a bundle its holder signed concludes nothing (the holder is
        # the voice under its key or its recovery key; MUTATION recovery_head_unread)
        # behind: the model's `behind` exactly (a sibling on the same predecessor is a fork, both valid; MUTATION
        # recovery_behind_sibling: any bundle with the recovery's prev in its past)
        if "recovery_head_unread" not in MUT and any(
                (b["prev"][0] in self.past(x["id"]) if "recovery_behind_sibling" in MUT else self.behind(b, x)) and any(self.owner(k, at=b["id"]) == self.owner(h, at=b["id"]) for k, _ in x["stmts"])
                for x in self.by.values() if x["id"] != b["id"] and b["id"] not in self.past(x["id"])
                and x.get("recovers") is None):   # a bundle it signed as a holder, not another recovery
            return (False, "recovery_behind_head")
        # compared as sets (0.5.1): no order is asked of a store (MUTATIONS recovery_holders_slice,
        # recovery_seats_slice: in slice order)
        want = tuple(new if k == h else k for k in p["holders"])
        hs_eq = (tuple(b["holders"]) == want) if "recovery_holders_slice" in MUT else _same(b["holders"], want)
        ss_eq = (tuple(b["seats"]) == tuple(p["seats"])) if "recovery_seats_slice" in MUT else _same(b["seats"], p["seats"])
        others = {k: v for k, v in b["recovery"].items() if k != new}
        def _noss(c): return {k: v for k, v in c.items() if k != "suites"} if isinstance(c, dict) else c
        # CC 2.6.1.13: a recovery MUST NOT change `suites` (MUTATION recovery_suites_allowed: the member is not compared)
        ch_eq = (_noss(b["charter"]) == _noss(p["charter"])) if "recovery_suites_allowed" in MUT else b["charter"] == p["charter"]
        same = (hs_eq and ss_eq and ch_eq
                and others == {k: v for k, v in p["recovery"].items() if k != h})
        if not same and "recovery_other_seat" not in MUT: return (False, "recovery_changes_other_seat")
        if "spent_unread" not in MUT:
            for x in self.past(b["id"]):
                q = self.by[x]
                if q.get("recovers") is not None and self.by[q["prev"][0]]["recovery"].get(q["recovers"][0]) == rk:
                    return (False, "recovery_commitment_spent")
        return (True, None)

    def counted(self, i):
        """The bundle's own count, its predecessors concluded: (True|False, the refusal name). The detail, where the
        token table gives the refusal one, is refusal(i)'s."""
        ok, why = self._counted_raw(i)
        return (ok, DETAIL_OF.get(why, why) if "detail_as_name" not in MUT else why)

    def waits_on(self, i):
        """The predecessors bundle i names that are not held: it is Waiting on them (CC 2.6.1.11, the order of
        verification, step 3: Waiting where one is not held). Empty where it waits on none."""
        return [p for p in self.by[i]["prev"] if p not in self.by]

    def refusal(self, i):
        """None where bundle i counts; else (name, detail), the detail None where the refusal carries none (and
        ("waiting", None) for the verdict Waiting, which has no token: waits_on names the rows): the
        malformed bundle's (genesis_bundle_malformed, version_prev_mismatch), a recovery's statement that does not
        count (genesis_bundle_count_unmet, recovery_commitment_mismatch), as manifests/refusal_tokens.tsv names them."""
        ok, why = self._counted_raw(i)
        if ok: return None
        return (DETAIL_OF[why], why) if why in DETAIL_OF and "detail_as_name" not in MUT else (why, None)

    def _counted_raw(self, i):
        if i in self._concl: return self._concl[i]
        b = self.by[i]
        self._concl[i] = (False, "cycle")
        out = self._counted(b)
        self._concl[i] = out
        return out

    def _counted(self, b):
        why = self.inconsistency(b)
        if why is not None: return (False, why)
        if any(not self.counted(p)[0] for p in b["prev"]): return (False, "genesis_bundle_prev_not_valid")
        v = self.voices(b)
        if not b["prev"]:
            hs = frozenset(b["holders"])
            if "first_majority" in MUT: return (2 * len(v & hs) > len(hs), None)
            return (True, None) if bool(hs) and hs <= v else (False, "genesis_bundle_count_unmet")
        rec = self.recovery_ok(b)
        if rec is not None: return rec
        # a recovery commitment spent on any branch stays so: a later bundle (a join included) carrying it for a holder
        # concludes nothing, genesis_bundle_count_unmet with the detail recovery_commitment_spent (MUTATION
        # spent_on_branch_unread)
        if "spent_on_branch_unread" not in MUT and set(b["recovery"].values()) & self.spent(b["prev"]):
            return (False, "recovery_commitment_spent")
        if self.bounded_settler(b):
            # THE BOUNDED SETTLER (the ruling on the genesis stall, ST1): counted over the head's holders who have a
            # say there, rule 6's double signers at that head (over the siblings it names) out of the base for this
            # one count, by strict majority of them (MUTATION settler_double_signers_in_base: they stay in). Each
            # sibling it can choose was already signed by a strict majority, so the reduced base only decides which
            # majority-signed bundle stands, and a holder cannot be made a double signer against its will. Every
            # holder double-signed: an empty base, nothing settles (the reader re-roots); those with a say split
            # evenly: nothing settles; a lone holder with a say settles alone, choosing only between majority-signed
            # bundles.
            # its `settles` must be one of the CONTESTED siblings at that head that concluded on its own count, else it
            # concludes nothing (a target that did not conclude would wipe the head; MUTATION settler_target_unchecked)
            kids = self.head_successors(b["prev"])
            x = self.by[b["settles"]]
            if "settler_target_unchecked" not in MUT and not (
                    x in kids and any(self._cut(x, c) or self._cut(c, x) for c in kids)):
                return (False, "genesis_bundle_count_unmet")
            # the double signers at that head, over every successor there that concluded (not only those it names:
            # every settler at a head is counted over one base, so two settlers toward different siblings cannot both
            # conclude, and none depends on the order they are read in)
            # (MUTATION settler_base_from_names: over the siblings it names only)
            over = [self.by[n] for n in b["names"] if n in self.by and self.counted(n)[0]] \
                if "settler_base_from_names" in MUT else kids
            D = {} if "settler_double_signers_in_base" in MUT else self.double_signers(over, at=b["id"])
            d = set(D.get(frozenset(b["prev"]), set())) | self.settler_double_signers(b["prev"], at=b["id"])
            base = frozenset(k for k in self.live(self.by[b["prev"][0]]["holders"]) if self.owner(k, at=b["id"]) not in d)
            ok = bool(base) and self.meets(b, v, within=base, floor=False)  # a settler's reduced base: no floor (flagged)
            return (True, None) if ok else (False, "genesis_bundle_count_unmet")
        return (True, None) if self.meets(b, v) else (False, "genesis_bundle_count_unmet")

    def head_successors(self, prev):
        """The successors at head `prev` that concluded on their own count (the floor included: CC 2.6.1.11, ruling R6),
        settlers apart, in id order (MUTATION settle_adds: any successor, counted or not)."""
        return [self.by[i] for i in sorted(self.by) if _same_prev(self.by[i]["prev"], prev)
                and not self.bounded_settler(self.by[i]) and ("settle_adds" in MUT or self.counted(i)[0])]

    def settler_double_signers(self, prev, at=None):
        """Rule 6 read over settlers: the holders (owner classes) that signed two bounded settlers at head `prev`
        naming different siblings. Such a holder has no say in settling that head: both its settler signatures count
        for nothing (MUTATION settler_double_sign_counted: they count)."""
        if "settler_double_sign_counted" in MUT: return set()
        ss = [self.by[i] for i in sorted(self.by) if _same_prev(self.by[i]["prev"], prev) and self.bounded_settler(self.by[i])]
        out = set()
        for a in ss:
            for c in ss:
                if a["settles"] != c["settles"]:
                    oc = {self.owner(k, at) for k in self.voices(c)}
                    out |= {self.owner(k, at) for k in self.voices(a) if self.owner(k, at) in oc}
        return out

    def bounded_settler(self, b):
        """A settler at a head that names one contested sibling there (`settles`) as the one that stands and states
        nothing of its own: its holders, seats, charter and recovery commitments are that sibling's. One stating
        anything else is counted over the full base, as any bundle is (MUTATION settler_states_counted_reduced: it is
        counted over the reduced base too)."""
        x = self.by.get(b.get("settles"))
        if x is None or len(b["prev"]) != 1 or not _same_prev(x["prev"], b["prev"]) or x["id"] not in b["names"]:
            return False
        if "settler_states_counted_reduced" in MUT: return True
        # compared as sets (0.5.1; MUTATIONS settler_holders_slice, settler_seats_slice, settler_recovery_slice: in
        # slice order, the recovery commitments as presented)
        same = lambda f, m: (tuple(x[f]) == tuple(b[f])) if m in MUT else _same(x[f], b[f])
        rec = (list(x["recovery"].items()) == list(b["recovery"].items())) if "settler_recovery_slice" in MUT \
            else x["recovery"] == b["recovery"]
        return (same("holders", "settler_holders_slice") and same("seats", "settler_seats_slice")
                and x["charter"] == b["charter"] and rec)

    def concluded(self):
        return [i for i in self.by if self.counted(i)[0]]

    # ---- S'' and T on a forked bundle ----------------------------------------------------------------------
    def behind(self, b, c):
        """b is behind c: every bundle b extends is strictly in the past of a bundle c extends, b not in c's past."""
        if c["id"] == b["id"] or b["id"] in self.past(c["id"]) or not b["prev"]: return False
        cp = set().union(*[self.line(p) for p in c["prev"]]) if c["prev"] else set()
        return all(p in cp and p not in c["prev"] for p in b["prev"])

    def void(self):
        """S'': a later bundle every counted voice of which signed a bundle without it in its past that it is behind
        (self-forked), void by T at its fork point: of the live holders at its predecessor, those whose statements
        count only on the other side outnumber those only on its side (a tie voids neither); a bundle built on a void
        one is void, but a join of both lines. MUTATION root_sf_unread: nothing is void; root_t_unread: every
        self-forked bundle is void."""
        self._contest = set()
        if "root_sf_unread" in MUT: return frozenset()
        cs = [self.by[i] for i in self.concluded()]
        own = lambda ks: frozenset(self.owner(k) for k in ks)
        def voices_of(b):
            """b's counted voices, as the holders they speak for: a recovery's is the recovering holder."""
            if b.get("recovers") is not None and "recovery_exempt" not in MUT:
                return own([b["recovers"][0]])
            return own(self.voices(b) & (self.base(b) if b["prev"] else frozenset(b["holders"])))
        def rivals(b):
            """The bundles b is behind (sibling-safe: a sibling is no rival; the Constitution declined SIBLING_T)."""
            return [c for c in cs if self.behind(b, c)]
        def forked(b):
            if not b["prev"]: return False
            if b.get("recovers") is not None and "recovery_exempt" in MUT: return False
            # a bounded settler states nothing of its own: it decides its head, and is no fork of the lines on it
            if self.bounded_settler(b): return False
            v = voices_of(b)
            rv = rivals(b)
            return bool(v) and all(any(k in own(self.voices(c)) for c in rv) for k in v)
        out = {b["id"] for b in cs if forked(b)}
        tv = set()
        for i in out:
            b = self.by[i]
            if "root_t_unread" in MUT: tv.add(i); continue
            mem = own(self.base(b))
            beh = rivals(b)
            chain = set()
            todo = [c["id"] for c in beh]
            while todo:
                x = todo.pop()
                if x in chain or x in self.line(b["prev"][0]) or x not in self.by: continue
                chain.add(x); todo.extend(self.by[x]["prev"])
            mine = [c for c in cs if (c["id"] == i or i in self.past(c["id"]))
                    and not any(x["id"] in self.past(c["id"]) for x in beh)]
            other = [c for c in cs if c["id"] != i and i not in self.past(c["id"])
                     and (c["id"] in chain or any(x["id"] in self.past(c["id"]) for x in beh))]
            km = set().union(*[voices_of(c) & mem for c in mine]) if mine else set()
            ko = set().union(*[voices_of(c) & mem for c in other]) if other else set()
            if len(ko - km) > len(km - ko): tv.add(i)
        def close():
            """Built on: void, but a join. A join is judged by its own count (a strict majority of each named
            predecessor's live holders) and its payload states its holders, seats and charter outright, so a void
            predecessor it names does not stop it and is not revived: it heals the fork (MUTATION
            join_void_prev_blocks: a join naming a void predecessor is void)."""
            changed = True
            while changed:
                changed = False
                for c in cs:
                    if c["id"] in tv or not any(p in tv for p in c["prev"]): continue
                    if len(c["prev"]) >= 2 and "join_void_prev_blocks" not in MUT: continue
                    tv.add(c["id"]); changed = True
        close()
        # two recoveries of one seat, neither in the other's past, are contested: neither replaces the seat until a
        # bundle names both (one holder may not seat two keys for one seat by forking its own recovery); a bundle
        # built on some of a contest and not all is void with them (MUTATION recovery_fork_both: both conclude)
        if "recovery_fork_both" not in MUT:
            recs = [c for c in cs if c.get("recovers") is not None and c["id"] not in tv]
            seat = lambda c: (c["prev"][0], c["recovers"][0])
            groups = {}
            for c in recs:
                rivals = [x["id"] for x in recs if x["id"] != c["id"] and seat(x) == seat(c)
                          and x["id"] not in self.past(c["id"]) and c["id"] not in self.past(x["id"])]
                if rivals: groups.setdefault(seat(c), set()).update(rivals + [c["id"]])
            for (pv, _), g in groups.items():
                if any(g <= self.past(c["id"]) for c in cs if c["id"] not in tv): continue    # a bundle names both
                # T among them: of the live holders at their predecessor, those who built only on one recovery's
                # line; the recoveries short of the most are void, and only a tie at the most is contested
                if "recovery_t_unread" not in MUT:
                    mem = own(self.live(self.by[pv]["holders"]))
                    side = {}
                    for r in g:
                        xs = [x for x in cs if r in self.line(x["id"]) and not (g - {r}) & self.line(x["id"])]
                        side[r] = set().union(*[voices_of(x) & mem for x in xs]) if xs else set()
                    only = {r: len(side[r] - set().union(*[side[q] for q in g if q != r])) for r in g}
                    top = max(only.values())
                    lose = {r for r in g if only[r] < top}
                    for r in lose: tv.add(r)
                    g = g - lose
                    if len(g) < 2: continue
                for c in cs:
                    line = self.line(c["id"])
                    if line & g and not g <= line: tv.add(c["id"])
                    if c["id"] in g: self._contest.add(c["id"])
            close()
        # a forked join: joins of the same tips under different charters are contested, neither stands, and a reader
        # keeps the tips they tried to join; a bundle naming every one of them settles them (counted over those tips'
        # common holders, prev_base); one built on some and not all is void with them
        jgroups = {}
        for c in cs:
            if self.contested_join(c["id"]): jgroups.setdefault(frozenset(c["prev"]), set()).add(c["id"])
        changed = True
        while changed:
            changed = False
            for g in jgroups.values():
                if any(g <= self.past(c["id"]) for c in cs if c["id"] not in tv): continue    # settled
                for c in cs:
                    line = self.line(c["id"])
                    if c["id"] not in tv and line & g and (c["id"] in g or not g <= line):
                        tv.add(c["id"]); changed = True
                        if c["id"] in g: self._contest.add(c["id"])
        close()
        return frozenset(tv)

    # ---- for one reader ----------------------------------------------------------------------------------
    def valid(self):
        v = self.void()
        return [i for i in self.concluded() if i not in v]

    def first(self, rd):
        """The reader's first bundle, or None (`genesis_bundle_not_anchored`)."""
        firsts = [i for i in self.valid() if not self.by[i]["prev"]]
        if "anchor_unread" in MUT: return firsts[0] if firsts else None
        if rd["anchor"] in firsts: return rd["anchor"]
        # under a thumbprint (holders) anchor, two first bundles that both match give NEITHER (CIRISVerify v23.8.0;
        # MUTATION thumbs_pick_first: the least id of them)
        m = sorted(i for i in firsts if rd["thumbs"] is not None and frozenset(self.by[i]["holders"]) == rd["thumbs"])
        if len(m) == 1 or (m and "thumbs_pick_first" in MUT): return m[0]
        return None

    def _rv(self, settled, ids, keep=frozenset()):
        """The bundles of `ids` behind any of the bundles `settled`, and every bundle built on one but a join; `keep`
        (bundles a concurrent row of the reader settled) apart."""
        # A bounded settler states nothing of its own and decides its head: a line closes it EXACTLY WHEN the sibling
        # it names is one that line holds void. So it rescues a stalled reader (whose line holds both sides) and never
        # overturns a reader that already settled past the contest (MUTATION settler_overturns_settled: no line closes
        # it; settler_closed_by_line: it is closed as any bundle behind a settled one).
        ids = set(ids)
        st = {i for i in ids if self.bounded_settler(self.by[i])}
        if "settler_closed_by_line" in MUT: st = set()
        rest = (ids - st) | {self.by[i]["settles"] for i in st}       # its target read even where not held here
        out = {i for i in rest if i not in keep and any(self.behind(self.by[i], self.by[a]) for a in settled)}
        def close():
            changed = True
            while changed:
                changed = False
                for i in rest:
                    if i not in out and i not in keep and any(p in out for p in self.by[i]["prev"]) \
                            and (len(self.by[i]["prev"]) < 2 or "join_void_prev_blocks" in MUT):
                        out.add(i); changed = True
        close()
        if "settler_overturns_settled" not in MUT:
            out |= {i for i in st if self.by[i]["settles"] in out}
        return out & ids

    def reader_line(self, rd):
        """The reader's own line, and the bundles void for the reader by it. Its acknowledgements are its own rows,
        each later one with the earlier ones in its past (rd["acks"], in that causal order). An acknowledgement
        settles only if the acknowledged bundle counts over that acknowledgement row's OWN PAST: the bundle's past,
        the reader's earlier acknowledgement rows and the line they drew (the Constitution's ruling; MUTATION
        ack_settles_over_all: over every bundle held). The void: every bundle behind ANY settled bundle, a settled
        one included, and every bundle built on one but a join (a join is behind only where every predecessor it
        names is strictly in the past of the settled bundle's heads, and a void predecessor does not stop it).
        Acknowledging never revives (MUTATION reader_line_unread: nothing is void by the line)."""
        valid = self.valid()
        vs = set(valid)
        if "reader_line_unread" in MUT: return [a for a in rd["acks"] if a in vs], frozenset()
        # each row judged over its OWN causal past: the bundles its earlier rows (those it names, transitively) and
        # it acknowledged, and what those rows settled; two concurrent rows (a person's two devices) are each judged
        # without the other, and the reader's line is drawn over their union (MUTATION concurrent_acks_chained: every
        # earlier row read as in its past)
        pasts = ack_pasts(dict(rd, after=None) if "concurrent_acks_chained" in MUT else rd)
        acks = rd["acks"]
        won = {}                                      # position: the bundle it settled
        def closes(rows, ids):
            # what the bundles settled at `rows` close among `ids`: each closes what is behind it, a bundle settled by
            # a row not in its own row's past apart (acknowledging closes older heads; a row closes nothing a row
            # concurrent with it settled, so depth between a person's two devices decides nothing)
            out = set()
            for j in rows:
                if j not in won: continue
                # (a concurrent row's settled bundle and its whole line: the line it settled onto)
                keep = frozenset() if UNION_VOIDING[-1] else frozenset().union(
                    *[self.line(won[m]) if "concurrent_keep_bundle_only" not in MUT else {won[m]}
                      for m in won if m != j and m not in pasts[j]])
                out |= self._rv([won[j]], ids, keep=keep)
            return out
        for i, a in enumerate(acks):
            if a not in vs: continue
            seen = set(self.line(a)).union(*[self.line(acks[j]) for j in pasts[i] if acks[j] in vs])
            pool = vs if "ack_settles_over_all" in MUT else (seen & vs)
            rv = closes(sorted(pasts[i]), pool)
            rest = [x for x in pool if x not in rv]
            if a not in rv and a not in self.contested(rest): won[i] = a
        settled = [won[i] for i in sorted(won)]
        return settled, frozenset(closes(sorted(won), vs))

    def reader_void(self, rd):
        return self.reader_line(rd)[1]

    # ---- rules 5, 6 and 3 for bundles (the Constitution's ruling on the third attack) ------------------------
    def _siblings(self, b, c):
        """b and c extend the same bundles, neither in the other's past, and neither names the other."""
        return b["id"] != c["id"] and b["prev"] and frozenset(b["prev"]) == frozenset(c["prev"]) \
            and b["id"] not in self.past(c["id"]) and c["id"] not in self.past(b["id"]) \
            and b["id"] not in c.get("names", ()) and c["id"] not in b.get("names", ())

    def _removes(self, b, k):
        """b removes holder k: a predecessor seats k, and b does not, under k or under the key b's own signed rotation
        moves it to (a rotation is no removal, 0.5.2)."""
        return k not in b["holders"] and not self.rotates_holder(b, k) and any(k in self.by[p]["holders"] for p in b["prev"])

    def _keeps(self, c, k, key_only=False):
        """c keeps holder k: under k, or under the key c's own signed rotation moves it to. `key_only`: the KEY k alone,
        which a rotation does not keep ("A key that a routine rotation left", CC 2.6.1.11): read where the bundle that
        removes k is a recovery of it (CC 3.2 T6 One say: "where a holder's own statement counts in another successor
        that keeps that key, its recovery beside it does not count"; the Constitution session's answers of 2027-01-01 on
        CIRISConstitution#338, follow-up 2). MUTATION rotation_keeps_key: a rotation keeps the key, and the recovery falls."""
        if "rotation_keeps_key" in MUT: key_only = False
        return k in c["holders"] or (not key_only and self.rotates_holder(c, k))

    def _recovers_key(self, b, k):
        """b is a recovery of the holder whose key is k."""
        return b.get("recovers") is not None and b["recovers"][0] == k

    def void_reason(self, i):
        """Why bundle i is void, where it is: `genesis_join_contested` for a join a rival under another charter
        contests (the text's report token, CC 3.2), `void` otherwise; None where it is not void."""
        if i not in self.void(): return None
        return "genesis_join_contested" if self.contested_join(i) else "void"

    def _cut(self, b, c):
        """Siblings b and c, one cutting a holder the other keeps."""
        return self._siblings(b, c) and (
            any(self._removes(b, k) and self._keeps(c, k, self._recovers_key(b, k)) for k in self.by[b["prev"][0]]["holders"]) or
            any(self._removes(c, k) and self._keeps(b, k, self._recovers_key(c, k)) for k in self.by[c["prev"][0]]["holders"]))

    def double_signers(self, bs, at=None):
        """RULE 6's double signers, per head: {the head (a successor's prev, as a set): the holders (owner classes,
        so under either key) that signed two successors of it, one cutting a holder the other keeps, neither naming
        the other}, over the bundles `bs` (dicts) a reader holds (MUTATION double_signer_voices: none)."""
        out = {}
        if "double_signer_voices" in MUT: return out
        for b in bs:
            for c in bs:
                if not self._cut(b, c): continue
                oc = {self.owner(k, at) for k in self.counting_voices(c, at is None and "double_signer_c_unsettled" not in MUT)}
                out.setdefault(frozenset(b["prev"]), set()).update(
                    self.owner(k, at) for k in self.counting_voices(b, at is None) if self.owner(k, at) in oc)
        # a holder's two rotations at one head (the Constitution's ruling, 0.5.2): siblings each rotating the same old
        # key to a different new key are no cut (the holders by identity are the same), but the holder signed both: it
        # is a double signer at that head (owner class, so under any of its keys) and the others who signed both are
        # not (they cut nobody). MUTATION double_rotation_say: it keeps its say
        if "double_rotation_say" not in MUT:
            for b in bs:
                for c in bs:
                    for rb in self.signed_rotations(b):
                        for rc in self.signed_rotations(c):
                            if rb[0] == rc[0] and rb[1] != rc[1] and self._siblings(b, c):
                                out.setdefault(frozenset(b["prev"]), set()).add(self.owner(rb[0], at))
        return out

    def no_say(self, rd):
        """The holders (owner classes) with no say in any count at the reader's heads in force: rule 6's double
        signers at those heads, over what the reader holds. Only AT THAT HEAD: at a later head where the signer did
        not double-sign, it counts as any holder (MUTATION double_signer_mark_carried: the mark is carried, every
        head of the reader's lineage)."""
        hs = self.heads(rd)
        if hs is None: return frozenset()
        D = self.double_signers([self.by[i] for i in self._base(rd)])
        if "double_signer_mark_carried" in MUT: return frozenset().union(*D.values()) if D else frozenset()
        # at that head: the reader is at it, or at two or more of its successors that no bundle has joined (heads in
        # force whose prev is that head: the 0.5.2 ruling, "until a bundle names both tips"; one successor in force,
        # a settler's or a line's, has decided the head for the reader; MUTATION double_signer_tips_unread: only a
        # reader at the head itself)
        at = lambda p: p <= set(hs) or ("double_signer_tips_unread" not in MUT
                                         and sum(frozenset(self.by[h]["prev"]) == p for h in hs) >= 2)
        return frozenset().union(*[v for p, v in D.items() if at(p)])

    def contested(self, ids):
        """Of the bundles `ids` (those counting for a reader before these rules), the ones that do not count:
            RULE 6  on one slot at one head, a voice that acknowledged an act and voted to cut it, in two rows neither
                    of which names the other, has no say there, and stays among the holders the count is over: a key
                    that signed two siblings, one removing a holder the other keeps, is no voice on either
                    (MUTATION double_signer_voices: it is a voice on both)
            RULE 5  siblings that each remove a holder whose voice the other needs are contested, and neither
                    counts; one-sided, the dependent one falls (MUTATION rule5_unread)
        and every bundle built on one but a join (judged by its own count). RULE 3: a bundle at that head naming both
        decides, counted over that head's holders (it names them, so rule 6 does not reach its voices)."""
        ids = sorted(set(ids))                   # a total order: nothing may depend on set iteration order
        bs = [self.by[i] for i in ids if self.by[i]["prev"]]
        out = set()
        # rule 6: a double signer at a head has no say in ANY count at that head: the two successors it signed, a
        # third, and a rule-3 bundle naming both (MUTATION double_signer_settles: only on the successors it signed,
        # so a settler counts it)
        D = self.double_signers(bs)
        no = {}
        for b in bs:
            if self.bounded_settler(b):
                no[b["id"]] = set(); continue           # counted by its own rule
            d = D.get(frozenset(b["prev"]), set())
            if "double_signer_settles" in MUT and not any(self._cut(b, c) for c in bs): d = set()
            ks = {k for k in self.voices(b) if self.owner(k) in d}
            no[b["id"]] = ks
            # a double signer's statement under the old key of b's OWN rotation of it stays its consent to its own
            # seat (no say in the count, but the seat change is its own: the 0.5.2 ruling on two rotations of one
            # holder; MUTATION double_rotation_consent_dropped: it is dropped with the say)
            cons = (self.voices(b) - ks) | ({r[0] for r in self.signed_rotations(b) if r[0] in ks}
                                            if "double_rotation_consent_dropped" not in MUT else set())
            if ks and (b.get("recovers") is not None or not self.meets(b, self.voices(b) - ks, consent=cons)): out.add(b["id"])
        # rule 5
        if "rule5_unread" not in MUT:
            live = [b for b in bs if b["id"] not in out and not self.bounded_settler(b)]
            def needs(y, k):
                v = self.voices(y) - no[y["id"]]
                return k in v and self.meets(y, v) and not self.meets(y, v - {k})
            dep = set()
            for x in live:
                for y in live:
                    # a recovery takes the KEY of a holder, and the holder stays: the voice a sibling's own rotation of
                    # that holder asks of it is no voice the recovery removes (follow-up 2; MUTATION
                    # recovery_removes_rotator: it is)
                    if self._siblings(x, y) and any(
                            self._removes(x, k) and needs(y, k)
                            and ("recovery_removes_rotator" in MUT or not (self._recovers_key(x, k) and self.rotates_holder(y, k)))
                            for k in self.by[x["prev"][0]]["holders"]):
                        dep.add(y["id"])            # y needs a voice x removes
            out |= dep
        # a bounded settler held (it concluded) decides its head: the sibling it names stands, the others at that head
        # fall (and what is built on them)
        for b in bs:
            if self.bounded_settler(b) and b["id"] not in out:
                x = self.by[b["settles"]]
                out.discard(x["id"])
                out |= {c["id"] for c in bs if c["id"] not in (x["id"], b["id"]) and self._siblings(x, c)
                        and not self.bounded_settler(c)}
        changed = True
        while changed:
            changed = False
            for i in ids:
                b = self.by[i]
                if i not in out and len(b["prev"]) < 2 and any(p in out for p in b["prev"]):
                    out.add(i); changed = True
        return frozenset(out)

    def held(self, rd):
        """The bundles valid for the reader: of its anchored lineage, not void by its line, and counting under
        rules 5 and 6 over the rest (a row void by the line is no input to them)."""
        return self._held(rd)[0]

    def _base(self, rd):
        """The bundles of the reader's anchored lineage its line does not hold void: the input to rules 5 and 6."""
        f = self.first(rd)
        if f is None: return []
        rv = self.reader_void(rd)
        return [i for i in self.valid() if (i == f or f in self.past(i)) and i not in rv]

    def _held(self, rd):
        if self.first(rd) is None: return [], frozenset()
        base = self._base(rd)
        ct = self.contested(base)
        return [i for i in base if i not in ct], ct

    def heads(self, rd):
        """The bundles in force for the reader. The reader's line starts at the newest bundle it acknowledged (read by
        its line), else its anchor; a held, counted bundle that descends from the line through counted bundles moves
        the head with no acknowledgement of its own (CC 3.2 T6, "What moves the head": "A later bundle moves it, and
        nothing else does"; CC 2.7.9: "A reader's own acknowledged head closes older heads for that reader only", so
        an acknowledgement closes what is behind it and admits nothing ahead; CC 3.3.6.4). A sibling of the
        acknowledged head, counted on the same predecessor, is a tip and not nothing (CC 3.3.4: "A sibling of the
        acknowledged head is behind no line, and the two wait as tips"). A bundle strictly behind the line is void
        for the reader already (reader_line) and so is not held, and moves nothing (T6: "Holders revoked at head five
        can sign forks off head four forever, and none of them moves a reader that acknowledged head five").
        MUTATION ack_per_bundle: a later bundle waits for the reader's own acknowledgement (the old reading).
        (The break inforce_global, every tip of the lineage whatever the reader acknowledged, is retired: under this
        reading the reader's line is not narrower than the tips of what it holds, a bundle behind its line being void
        for it already, so no case can tell the two apart.)"""
        h = self.held(rd)
        if not h: return None
        acked = {i for i in self.reader_line(rd)[0] if i in h}
        # a contested bundle the reader acknowledged leaves it at the bundles it extends (the tips a forked join
        # tried to join; the seat a contested recovery tried to replace), and so on down
        self.void()
        ct = self._held(rd)[1]
        # (and one the reader acknowledged that its own line holds void: a reader that acknowledged both sides of
        # a split falls back to where they meet)
        down = set(self._contest) | set(ct) | (set(rd["acks"]) & set(self.reader_void(rd)))
        todo = [i for i in rd["acks"] if i in down]
        held = set(h)
        while todo:
            x = todo.pop()
            for p in self.by[x]["prev"]:
                if p in held: acked.add(p)
                elif p in down: todo.append(p)
        if "ack_per_bundle" not in MUT:
            # the line starts at the acknowledged bundles, else the anchor; counted bundles that descend from it move
            # the head, and so do the siblings of a bundle on it, counted on a predecessor it is counted on (a sibling
            # is behind no line; a bundle behind the line is void for the reader and is not held)
            line = set(acked) if acked else {self.first(rd)}
            grew = True
            while grew:
                grew = False
                for i in sorted(held):
                    if i in line: continue
                    b = self.by[i]
                    if any(p in line for p in b["prev"]) or any(
                            set(b["prev"]) & set(self.by[j]["prev"]) for j in list(line)):
                        line.add(i); grew = True
            acked = line
        # a bounded settler is no head of its own: the reader is at the sibling it names
        acked = {self.by[i]["settles"] if self.bounded_settler(self.by[i]) else i for i in acked}
        if not acked: return (self.first(rd),)
        return tuple(sorted(i for i in acked if not any(i in self.past(j) for j in acked)))

    def in_force(self, rd):
        """(holders, seats) in force for the reader, or None (`genesis_bundle_not_anchored`)."""
        hs = self.heads(rd)
        if hs is None: return None
        return self.fold(hs)

    # ---- the fold ----------------------------------------------------------------------------------------
    def regime(self, i):
        c = self.by[i]["charter"]
        if "charter_part" in MUT and isinstance(c, dict): return repr(sorted(c.get("duties", ())))
        if "regime_reads_commitments" in MUT: return repr((c, sorted(self.by[i]["recovery"].items())))
        return repr(c) if isinstance(c, dict) else c

    def fold(self, tips):
        """The holders and seats at the tips: one tip, its own; several, the guarded fold; tips whose charters
        differ, those common to them (MUTATION fold_common: always the common; fold_union: no guard)."""
        bs = [self.by[t] for t in tips]
        if len(bs) == 1: return (frozenset(bs[0]["holders"]), frozenset(bs[0]["seats"]))
        # the holders common to the tips BY IDENTITY (0.5.2, CIRISKernel#63): a holder every tip seats, under whichever
        # key each seats it at, so a holder one tip rotated is common beside a sibling keeping the old key, under both
        # keys (each is the key a bundle in force seats it at) until a bundle names both
        idn = self.holder_ident(tips)
        ch = frozenset(k for b in bs for k in b["holders"]
                       if all(any(idn(j) == idn(k) for j in c["holders"]) for c in bs))
        cs = frozenset.intersection(*[frozenset(b["seats"]) for b in bs])
        if "fold_common" in MUT or (len({self.regime(t) for t in tips}) > 1 and "charter_folds" not in MUT):
            if "recovered_holder_unread" in MUT: return (ch, cs)
            # a holder that one tip RECOVERED is common too, and its voice is the recovered key, since a recovery
            # retires the key it replaces (CC 3.2 T6, rc25; CIRISKernel#183 place 1): the holder is one identity under
            # both keys, and the retired key is out. Where no tip recovers, this is `ch` (MUTATION
            # recovered_holder_unread: as before, a holder one tip recovered is in force under neither key)
            idr, gone = self.holder_ident(tips, recoveries=True), self.retired(tips)
            ch = frozenset(k for b in bs for k in b["holders"] if k not in gone
                           and all(any(idr(j) == idr(k) for j in c["holders"]) for c in bs))
            return (ch, cs)
        if "fold_union" in MUT:
            return (frozenset().union(*[frozenset(b["holders"]) for b in bs]),
                    frozenset().union(*[frozenset(b["seats"]) for b in bs]))
        H = self._fold_field(tips, "holders", ch, None)
        S = self._fold_field(tips, "seats", cs, H)
        return (H, S)

    def _adding(self, t, k, field):
        """The bundles on t's line that add k to `field` (k there, and in none of its predecessors')."""
        return [i for i in self.line(t) if k in self.by[i][field]
                and (not self.by[i]["prev"] or all(k not in self.by[p][field] for p in self.by[i]["prev"]))]

    def _removals(self, t, k, field):
        return [i for i in self.line(t) if self.by[i]["prev"] and k not in self.by[i][field]
                and any(k in self.by[p][field] for p in self.by[i]["prev"])]

    def _fold_field(self, tips, field, common, holders):
        union = frozenset().union(*[frozenset(self.by[t][field]) for t in tips])
        def survives(k):
            at = [t for t in tips if k in self.by[t][field]]
            for t in at:
                adds = self._adding(t, k, field)
                a = max(adds, key=lambda i: (self.by[i]["version"], i)) if adds else None
                ok = True
                for t2 in tips:
                    if t2 in at: continue
                    for r in self._removals(t2, k, field):
                        if a is None or r not in self.past(a): ok = False; break     # removed beside it
                    if not ok: break
                    # a recovery is a rotation of an existing seat, not an addition (CC 2.6.1.11: it "changes only
                    # its own seat"): the key it seats is in only where the holder's seat itself is in, so a tip
                    # that removes the holder (by a bundle that is no rotation of it) takes the rotation out
                    # (MUTATION rotation_outlives_seat)
                    rot = self.by[a].get("recovers") if a is not None and field == "holders" else None
                    if rot is not None and rot[1] == k and "rotation_outlives_seat" not in MUT:
                        for r in self._removals(t2, rot[0], field):
                            rr = self.by[r].get("recovers")
                            if (rr is None or rr[0] != rot[0]) and r not in self.past(a): ok = False; break
                    if not ok: break
                    # so is a routine rotation (0.5.2): the key a signed rotation seats is in only where the holder
                    # itself is in, so a tip that REALLY removes the holder (by a bundle that neither rotates nor
                    # recovers it) takes the rotated key out (MUTATION rotation_outlives_removal)
                    sr = next((r for r in self.signed_rotations(self.by[a]) if r[1] == k), None) \
                        if a is not None and field == "holders" else None
                    if sr is not None and "rotation_outlives_removal" not in MUT:
                        for r in self._removals(t2, sr[0], field):
                            q = self.by[r]
                            if q.get("recovers") is None and not self.rotates_holder(q, sr[0]) and r not in self.past(a):
                                ok = False; break
                    if not ok: break
                if ok: return True
            return False
        cand = [k for k in sorted(union - common) if survives(k)]
        F = set(common) if holders is None else set(common)
        H = set(common) if holders is None else set(holders)
        changed = True
        while changed:
            changed = False
            for k in cand:
                if k in F: continue
                ok = True
                for t in tips:
                    if k not in self.by[t][field]: continue
                    for a in self._adding(t, k, field):
                        b = self.by[a]
                        if not b["prev"]: continue
                        if b.get("recovers") is not None and b["recovers"][1] == k: continue   # its own recovery
                        if not self.meets(b, self.voices(b), within=H): ok = False
                if ok:
                    F.add(k); changed = True
                    if holders is None: H.add(k)
        return frozenset(F)

    # ---- grants ------------------------------------------------------------------------------------------
    def grant_row(self, gid):
        """A grant EXISTS: counted at a strict majority over the live holders of the bundles it names (one: its
        holders; several: their fold, the common holders where the charters differ), those bundles concluded and
        not void, their charters carrying the grant's duty (MUTATION grant_charter_unread); and it names the newest
        bundles in its signers' own past (the head rule: a grant naming only s1 by signers who had seen s2 concludes
        nothing; MUTATION grant_head_unread)."""
        g = self.grants.get(gid)
        if g is None: return False
        named = g["bundles"]
        if any(n not in self.valid() for n in named): return False
        if not self.antichain(named): return False
        if any(not carries(duties(self.by[n]["charter"]), g["duty"]) for n in named) and "grant_charter_unread" not in MUT:
            return False
        seen = self.seen_of(g)
        if "grant_head_unread" not in MUT:
            lines = set().union(*[self.line(n) for n in named])
            if any(x not in lines for x in seen): return False
        return self.grant_counts(g)

    def grant_counts(self, g):
        """The grant's signers are a strict majority of the live holders of the bundles it names (their fold where several),
        counted over holders, not keys (0.5.2): a holder seated under two keys at unjoined tips is one. The count of a grant
        (`grant_row`), and what a settled act over a bundle reads of a grant (`settled_over`)."""
        named = g["bundles"]
        listed = self.fold(named)[0]
        base = self.live(listed)
        return self.majority(g["signers"], base, named, listed)

    def majority(self, voices, held, tips, seats):
        """The voices among `held` (the holders in force at `tips`, as keys) are a strict majority of them, counted by
        holder: the keys of one holder (holder_ident) are one (MUTATION grant_count_by_key: counted by key). A recovery links its two keys as well: a holder one tip
        recovered and another rotated is one voice under either new key (CC 3.2 T6; MUTATION majority_recovery_unread).
        It also needs min(2, seats) distinct voices, `seats` the keys the fold LISTS before live() (CC 2.6.1.11, 4.5.13;
        MUTATION one_voice_grants: the floor dropped)."""
        idn = (lambda k: k) if "grant_count_by_key" in MUT else self.holder_ident(tips, recoveries="majority_recovery_unread" not in MUT)
        hs = {idn(k) for k in held}
        vs = len({idn(k) for k in voices if k in held})
        floor = 1 if "one_voice_grants" in MUT else min(2, len({idn(k) for k in seats}))
        return 2 * vs > len(hs) and vs >= floor

    def antichain(self, named):
        """The bundles a grant names are an antichain: none in another's past (MUTATION grant_antichain_unread)."""
        return "grant_antichain_unread" in MUT or not any(a in self.past(b) for a in named for b in named)

    def row_past(self, i):
        """The rows of the root's lane in row i's causal past, by what they name."""
        out, todo = set(), list(self.rows[i]["names"])
        while todo:
            x = todo.pop()
            if x in out or x not in self.rows: continue
            out.add(x); todo.extend(self.rows[x]["names"])
        return out

    def seen_of(self, g):
        """The bundles a grant's signers had seen, DERIVED from the rows in the grant row's own causal past: a
        bundle is there only by being named, by an acceptance edge's attached_head_digest or by an earlier grant
        naming the bundles it is counted over (a named bundle brings its whole prev chain, so the head rule reads
        the bundle itself)."""
        out = set()
        for x in self.row_past(g["id"]):
            r = self.rows[x]
            if r["kind"] == "ack": out.add(r["head"])
            elif r["kind"] == "grant": out |= set(r["bundles"])
        return frozenset(out)

    def grant_voices(self, gid):
        """Every voice a grant holds: its own signers (its issuance, which its existence is counted on over the bundle
        it names) and the signers of the cosignatures of it held since (MUTATION cosign_unread: its issuance alone).
        A retired key is no voice where it is not in force; a recovered holder cosigns again under its new key."""
        g = self.grants[gid]
        out = set(g["signers"])
        if "cosign_unread" not in MUT:
            out |= {r["signer"] for r in self.rows.values() if r["kind"] == "cosign" and r["of"] == gid}
        return frozenset(out)

    def sub_delegation(self, gid, rd):
        """Whether the scope in force at the reader carries sub_delegation for the grant's duty: what every bundle in
        force carries (as for the duty itself). None: the grant does not resolve for this reader."""
        if not self.grant_in_force(gid, rd)[0]: return None
        hs = self.heads(rd)
        return all(carries(sub_delegations(self.by[h]["charter"]), self.grants[gid]["duty"]) for h in hs)

    def scope_in_force(self, rd):
        """The duties the reader's bundles in force carry: one head's charter; several, what all carry."""
        hs = self.heads(rd)
        if hs is None: return frozenset()
        return frozenset.intersection(*[duties(self.by[h]["charter"]) for h in hs])

    def suites_in_force(self, rd, default=None):
        """The suites in force for the reader, {kind: frozenset} (CC 2.6.1.13, CC 3.2 T6). One bundle in force: its
        `suites`, or the default set where it has none. Several tips (a criss-cross included): what EVERY tip names,
        an absent member read as the default set; never a wait, never one chosen tip. A contested join: heads() reads
        the tips held before the joins, so those tips'. No bundle in force (genesis_bundle_not_anchored): the default
        set, as CC 2.1 and CC 2.6.1.13 say ("Absent means the suites this document names"); the root's authority
        (holders, seats, grants) still fails closed for that reader. MUTATIONS pick_one_tip: the least tip's; union:
        the union of the tips'; absent_as_empty: an absent member names nothing; unanchored_nothing: nothing in
        force for an unanchored reader."""
        default = DEFAULT_SUITES if default is None else default
        hs = self.heads(rd)
        if hs is None:
            return {k: frozenset() for k in SUITE_KINDS} if "unanchored_nothing" in MUT \
                else {k: frozenset(v) for k, v in default.items()}
        if "pick_one_tip" in MUT: hs = hs[:1]
        def of(h):
            m = suites_of(self.by[h]["charter"])
            if m is None: return {k: frozenset() for k in SUITE_KINDS} if "absent_as_empty" in MUT else dict(default)
            return m
        ms = [of(h) for h in hs]
        comb = frozenset().union if "union" in MUT else frozenset.intersection
        return {k: comb(*[m.get(k, frozenset()) for m in ms]) for k in SUITE_KINDS}

    def halt_in_force(self, hid, rd):
        """(True|False, reason): a halt halts for the reader where its signer is a live holder, under the same key, of ANY
        bundle in force there: beside an open sibling a holder only one of them seats halts too, since a missed halt cannot be
        recovered and a wrong one costs one fuse (CC 4.2.1.1, ruled 2026-12-27; MUTATION halt_at_fold: the holders common to them). A halt counts nobody, so a double signer's halt at that head still halts: losing a say
        never removes the stop (MUTATION double_signer_halt_suppressed: it does not)."""
        h = self.rows.get(hid)
        if h is None or h["kind"] != "halt": return (False, "halt_unknown")
        hs = self.heads(rd)
        if hs is None: return (False, "genesis_bundle_not_anchored")
        held = self.live(self.fold(hs)[0]) if "halt_at_fold" in MUT else self.live(k for t in hs for k in self.fold([t])[0])
        if h["signer"] not in held and not self.double_signer_key(h["signer"], hs, held, rd):
            return (False, "halt_signer_not_in_force")
        if "double_signer_halt_suppressed" in MUT and self.owner(h["signer"]) in self.no_say(rd):
            return (False, "halt_signer_not_in_force")
        return (True, None)

    def double_signer_key(self, k, hs, held, rd):
        """A double signer at the reader's head halts under ANY of its keys there (the 0.5.2 ruling: the old key and
        both keys its two rotations seat): k is live, a key some bundle on the lines of the heads in force seats, its
        holder (owner class) has no say at that head, and that holder is in force (MUTATION
        double_signer_halt_by_key: only a key in force halts)."""
        if "double_signer_halt_by_key" in MUT or not self.live([k]): return False
        o = self.owner(k)
        if o not in self.no_say(rd) or not any(self.owner(j) == o for j in held): return False
        return any(k in self.by[x]["holders"] for t in hs for x in self.line(t))

    def grant_waits(self, gid, rd):
        """The row grant_in_force waits on for reader rd, where it refuses the grant for a row not held: the grant itself
        (grant_unknown, and no lane row of that id), the reader's anchor (genesis_bundle_not_anchored, and no bundle of
        that id), or the first bundle the grant names that is not held (grant_bundle_void). None where the grant is in
        force, or refused with every row it reads held: that refusal is re-read when a held row changes, not on an
        arrival it names. In the order grant_in_force reads them (MUTATION waits_on_grant: always the grant;
        waits_anchor_unread: never the anchor)."""
        if "waits_on_grant" in MUT: return None if self.grant_in_force(gid, rd)[0] else gid
        g = self.grants.get(gid)
        if g is None: return gid if gid not in self.rows else None
        if self.heads(rd) is None:
            a = rd.get("anchor")
            return a if a is not None and a not in self.by and "waits_anchor_unread" not in MUT else None
        n = next((n for n in g["bundles"] if n not in self.valid()), None)
        return n if n is not None and n not in self.by else None

    def grant_in_force(self, gid, rd):
        """(True|False, reason): the grant exists and RESOLVES for the reader only while (i) its voices (every voice
        it holds: its own signers and later cosignatures, grant_voices) are a strict majority of ALL the holders IN
        FORCE at that reader (the fold at unjoined tips, or the common holders where
        charters differ; live, and under the same key: a voice under a key a recovery retired is no voice;
        MUTATION grant_count_unread) and (ii) the scope in force there carries its duty (MUTATION
        grant_scope_unread). A later bundle re-scopes existing grants with no re-issuance; a grant lapses when
        enough of its signers leave, and is re-issued."""
        g = self.grants.get(gid)
        if g is None: return (False, "grant_unknown")
        hs = self.heads(rd)
        if hs is None: return (False, "genesis_bundle_not_anchored")
        if any(n not in self.valid() for n in g["bundles"]): return (False, "grant_bundle_void")
        if not self.antichain(g["bundles"]): return (False, "grant_bundles_not_antichain")
        if not self.grant_row(gid): return (False, "grant_count_short")
        listed = self.fold(hs)[0]
        H = self.live(listed)
        # rule 6: a double signer at the reader's head has no say in a count there, under either key (MUTATION
        # double_signer_grant_voices: it is a voice)
        gv = self.grant_voices(gid)
        if "double_signer_grant_voices" not in MUT:
            ns = self.no_say(rd)
            gv = frozenset(k for k in gv if self.owner(k) not in ns)
        if not self.majority(gv, H, hs, listed) and "grant_count_unread" not in MUT:
            return (False, "grant_voices_not_in_force")
        hs_in = self.heads(rd) or ()
        if not (hs_in and all(carries(duties(self.by[h]["charter"]), g["duty"]) for h in hs_in)) \
                and "grant_scope_unread" not in MUT:
            return (False, "grant_scope_not_in_force")
        return (True, None)

    # ---- a seat's pinned binding: the canonical re-bind (0.6, persist P9; Q18 to Q20 ruled 2026-11-30) -------
    def descend_status(self, i, path=()):
        """What bundle i is to a reader that must decide descent from it: "ok" (held, counted, not void), "waiting" (it, or
        a predecessor it needs, is not held), "unmet" (held, its count is not met: a wait, CC 3.2 T6, P3:85), or "invalid"
        (void by S'' or T, or refused on a ground no later row lifts, or built on one: no bundle of the lineage)."""
        if i not in self.by: return "waiting"
        if i in path: return "invalid"
        ok, why = self._counted_raw(i)
        if ok: return "invalid" if i in self.void() and "descends_void_ok" not in MUT else "ok"
        why = DETAIL_OF.get(why, why)
        if why == "waiting": return "waiting"
        if why == "genesis_bundle_prev_not_valid":
            sts = [self.descend_status(p, path + (i,)) for p in self.by[i]["prev"]]
            for w in ("invalid", "waiting", "unmet"):
                if w in sts: return w
            return "invalid"
        if why == "genesis_bundle_count_unmet": return "unmet"
        return "invalid"

    def descends(self, head, bundle):
        """Whether `head` is `bundle` or descends from it, for a manifest row naming `head` under a grant that names
        `bundle` (P3:85: "Descent from any one of them is enough. A head the reader does not hold, or whose count is not
        met, makes the verdict wait, and an Invalid bundle is no bundle of the lineage"): "yes" (head is the bundle, or
        the bundle is on its prev chain, and head is held, counted and not void); "head_not_held" (head, or a
        predecessor its count needs, is not held: the chain by names stops at a bundle not held, and that is a wait,
        never a "no": MUTATION descends_missing_is_no); "count_not_met" (held, its count not met, not void); "no"
        (head is Invalid, or counted and neither the bundle nor a descendant of it). Read before descent by names (MUTATION
        descends_by_names: a head not counted is still placed by its names). `bundle` is a name: it need not be held."""
        if head not in self.by:
            return "no" if "descends_head_unheld_no" in MUT else "head_not_held"
        if "descends_by_names" in MUT:
            return "yes" if head == bundle or bundle in self.past(head) else "no"
        st = self.descend_status(head)
        if st == "waiting": return "no" if "descends_missing_is_no" in MUT else "head_not_held"
        if st == "unmet": return "no" if "descends_unmet_is_no" in MUT else "count_not_met"
        if st == "invalid": return "count_not_met" if "descends_invalid_waits" in MUT else "no"
        if head == bundle: return "no" if "descends_self_no" in MUT else "yes"
        return "yes" if bundle in self.past(head) else "no"

    def withdrawal_counts(self, gid, head, signers, rd):
        """(answer, reason) for a `withdraws` of grant `gid` naming `head` in `refs.head`, signed by `signers`, for reader
        `rd`: "counts", "waits" or "nothing" (CC 4.2.1 (3): "The holders end it by a `withdraws` of the grant row, counted
        by a strict majority of the holders of the bundle in force. That row names in `refs.head` the head it acts from";
        CC 3.1.2.1; P3:145, P3:161; ruled 2026-12-22). The withdrawal is counted as the grant is: a strict majority of the
        holders of the bundle it names (the grant's own count: live holders of the fold at the head, holders not keys,
        the floor of min(2, seats) voices), AND that bundle is in force at this reader by the grant's own rule for its
        head: the grant's bundle (any it names) or a descendant of it (`descends`), on the reader's line: one of the
        bundles in force or in the past of one (tips that fold under CC 2.7.8 are on the line, each of them).
        waits    the grant is not held (grant_unknown), the reader's anchor is not held (genesis_bundle_not_anchored), the
                 head is not held or a predecessor its count needs is not (withdrawal_head_not_held), or its count is
                 not met (withdrawal_count_not_met): grant_withdrawn is not yet named, and the grant's answer stands as
                 it was, with a wait.
        nothing  the head is Invalid (withdrawal_bundle_void), is no descendant of a bundle the grant names, another
                 lineage's or older than the grant's (withdrawal_not_from_grant_bundle), is not on the reader's line:
                 a sibling of a successor the reader acknowledged (withdrawal_not_in_line), or the signers are short
                 (withdrawal_count_short): it counts nothing here.
        It differs from rebind_counts in two things: the head must descend from a bundle the grant names, and a head on
        the line is one in force or in the past of one (rebind asks every head in force: a tip that folds would fail).
        MUTATIONS withdrawal_line_unread, withdrawal_all_heads (rebind's test), withdrawal_grant_bundle_unread,
        withdrawal_waits_is_nothing, withdrawal_unheld_is_nothing, withdrawal_invalid_waits, withdrawal_one_voice,
        withdrawal_revoked_counts, withdrawal_unanchored_nothing."""
        g = self.grants.get(gid)
        if g is None: return ("waits", "grant_unknown")
        if head not in self.by:
            return ("nothing" if "withdrawal_unheld_is_nothing" in MUT else "waits", "withdrawal_head_not_held")
        st = self.descend_status(head)
        if st == "waiting": return ("nothing" if "withdrawal_unheld_is_nothing" in MUT else "waits", "withdrawal_head_not_held")
        if st == "unmet": return ("nothing" if "withdrawal_waits_is_nothing" in MUT else "waits", "withdrawal_count_not_met")
        if st == "invalid": return ("waits" if "withdrawal_invalid_waits" in MUT else "nothing", "withdrawal_bundle_void")
        hs = self.heads(rd)
        if hs is None: return ("nothing" if "withdrawal_unanchored_nothing" in MUT else "waits", "genesis_bundle_not_anchored")
        if "withdrawal_grant_bundle_unread" not in MUT and not any(self.descends(head, n) == "yes" for n in g["bundles"]):
            return ("nothing", "withdrawal_not_from_grant_bundle")
        if "withdrawal_all_heads" in MUT: on_line = all(head == h or head in self.past(h) for h in hs)
        else: on_line = any(head == h or head in self.past(h) for h in hs)
        if "withdrawal_line_unread" not in MUT and not on_line: return ("nothing", "withdrawal_not_in_line")
        listed = self.fold((head,))[0]
        held = frozenset(listed) if "withdrawal_revoked_counts" in MUT else self.live(listed)
        if "withdrawal_one_voice" in MUT:
            ok = any(k in held for k in signers)
        else:
            ok = self.majority(signers, held, (head,), listed)
        return ("counts", None) if ok else ("nothing", "withdrawal_count_short")

    def rebind_counts(self, head, signers, rd):
        """(True|False, reason): a `transport:canonical_rebind` COUNTS (CC 3.1.1 registry row: "counted at a strict
        majority of the holders of the bundle in force, over refs.head naming that bundle") at the head it names
        (Q18, derived: an act counts at the head it names, CC 2.2): `head` is a valid bundle on the reader's line (a
        head in force or in the past of every head in force), and `signers` are a strict majority of that bundle's
        holders (grant_row's own count; MUTATION rebind_any_line: a bundle off the reader's line counts). Not
        required: that `head` is the bundle in force; a later bundle that names no new keys for the seat leaves it
        standing (rebind_stands)."""
        hs = self.heads(rd)
        if hs is None: return (False, "genesis_bundle_not_anchored")
        if head not in self.valid(): return (False, "rebind_bundle_void")
        if "rebind_any_line" not in MUT and not all(head == h or head in self.past(h) for h in hs):
            return (False, "rebind_bundle_not_in_line")
        if not self.majority(signers, self.live(self.fold((head,))[0]), (head,), self.fold((head,))[0]): return (False, "rebind_count_short")
        return (True, None)

    def purge_counts(self, head, signers, rd):
        """(True|False, reason): a `steward_purge` (a `takedown_notice` with that basis, CC 3.3.2: counted, no author, naming
        the bundle in `refs.head`) COUNTS at a strict majority of the holders of the bundle IN FORCE (0.6.10; CC 4.5.3). `head`
        is one of the reader's bundles in force (`heads`; MUTATION purge_any_head: any bundle the re-bind reads, a bundle
        in the past of every head in force too), and `signers` a strict majority of its holders (rebind_counts' own count)."""
        hs = self.heads(rd)
        if hs is None: return (False, "genesis_bundle_not_anchored")
        if "purge_any_head" not in MUT and head not in hs: return (False, "purge_head_not_in_force")
        return self.rebind_counts(head, signers, rd)

    def rebind_stands(self, head, seat, rd, renames):
        """A counted re-bind over `head` stays in force under every later bundle on the reader's line that seats the
        same node and names no new transit keys for it; a later bundle that names keys for the seat (`renames(id)`,
        the caller's: the crate sees no transit key) supersedes it (Q18; CC 3.3.6.2). MUTATION rebind_kept_over_keys:
        a later bundle naming keys leaves it standing; rebind_dropped_by_bundle: any later bundle ends it."""
        hs = self.heads(rd)
        later = [x for x in self.valid() if x != head and head in self.past(x)
                 and any(x == h or x in self.past(h) for h in hs)]
        for x in sorted(later):
            if "rebind_dropped_by_bundle" in MUT: return False
            if seat not in self.by[x]["seats"]: return False
            if renames(x) and "rebind_kept_over_keys" not in MUT: return False
        return True

    def pinned(self, rd, seat, cited, rebinds, past, renames=lambda b: False):
        """The seat's pinned binding for the reader: ("cited", id) the binding the bundle in force cites, or
        ("rebind", id) the re-bind in force, or ("wait", id) the row to hold first. `rebinds`: (id, head, signers) of
        the seat's re-binds. `past(a, b)`: row a is in row b's causal past (True|False; raises Need(id) where it cannot
        tell). `renames(bundle)`: the bundle names transit keys for the seat. A re-bind is IN PLAY where it counted at
        its head (rebind_counts) and stands (rebind_stands). Among those the newest is the one with every other in its
        past. Concurrent ones are contested (Q19, derived: CC 2.7.7 rule 2, both count or neither; rule 3, a row
        naming both decides): what stays in force is what was in force before the pair, an earlier re-bind in play
        or else the cited binding, whichever was last; a later re-bind naming both decides. MUTATION
        rebind_contested_least: the least id of a contested pair wins; rebind_contested_cited: the cited binding
        stands even over an earlier re-bind."""
        if self.heads(rd) is None:
            a = rd.get("anchor")
            return ("wait", a) if a is not None and a not in self.by else ("cited", cited)
        for _, head, _ in sorted(rebinds):
            if head not in self.by: return ("wait", head)
        play = sorted(i for i, head, sg in rebinds
                      if self.rebind_counts(head, sg, rd)[0] and self.rebind_stands(head, seat, rd, renames))
        behind = {}
        try:
            for a in play:
                for b in play:
                    if a != b: behind[(a, b)] = past(a, b)
        except Need as e:
            return ("wait", e.id)
        n_ = len(play)
        win = [c for c in play if all(o == c or behind[(o, c)] for o in play)]
        if "rebind_old_loop" in MUT:
            rest = play
            while rest:
                top = [r for r in rest if not any(behind[(r, o)] for o in rest if o != r)]
                if len(top) == 1: return ("rebind", top[0])
                if not top: break
                rest = [r for r in rest if r not in top]
            return ("cited", cited)
        if len(win) == 1 and n_: return ("rebind", win[0])
        if "rebind_contested_least" in MUT and play:
            top = [r for r in play if not any(behind[(r, o)] for o in play if o != r)]
            if top: return ("rebind", top[0])
        if "rebind_contested_cited" in MUT: return ("cited", cited)
        before = [c for c in play if all(o == c or behind[(c, o)] for o in play)]
        latest = [c for c in before if not any(o != c and behind[(c, o)] for o in before)]
        if len(latest) == 1: return ("rebind", latest[0])
        return ("cited", cited)


class Need(Exception):
    """The caller's past cannot tell until it holds this row."""

    def __init__(self, id):
        super().__init__(id)
        self.id = id
