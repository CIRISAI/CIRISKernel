"""
age.py: the age band, and what reads it (AGE_BANDS.md). The reference model for step 5 of ROADMAP.md.

The kernel reads no age entry anywhere; the band rule lived in two TLA+ models (models/tla/MinorSuspend.tla and StandingProtection.tla).
This file is that rule as one function, `band_of`, and one function for each question that asks it:

    band_of            the band of a person over the rows held                              CC 3.4.11, 3.4.13 Q1
    placed_minor       a row on record places the person in a minor band                    CC 3.2
    owner_qualifies    an owner must be an adult (CKernel issue #105)                       CC 3.2 "Who may be an owner"
    announce_ok        a node that carries a minor is not announced at federation scope     CC 3.2, CC 5.4.6
    guardians_of       who a person's guardians are                                         CC 3.2 guardianship rule, CC 3.4.13 Q3, Q7
    cosigned           an act of a person under 16 has its guardian's co-signature          CC 3.4.13 Q1, Q7
    public_seat_ok     a minor holds a seat in a public room only through a guardian        CC 3.4.13 Q5
    gate_open          the gate on adult content                                            CC 3.4.11 "The protective gate"
    bars_duty_seat     the person's own node bars a duty seat                               CC 3.2 "A minor is a ward"
    duty_seat_counts   no count reads an age entry (the answer is the seat's own)           CC 3.2, CC 4.5.13

What is not written here, because the kernel already answers it: whose key is whose person (consent.person_over, the one person map), the
one owner of a key and the owner's registration (seat.Seats, seat.owner_qualifies), who holds a seat (seat.Seats.holders and .stands).
A second copy of any of them is a fault; this file calls them.

An age entry is a row of kind `age`: subject (a person's key), level (`self`, `provider`, `government`), band, `at` (its asserted_at), its
signer, and optionally `expires` (read by nothing: no expiry). A retraction is a row of kind `age_retract` that names its target.
A host passes the keys that hold the duty `assure:age` (`assessors`): no row says it, so the function is asked it.

Where this model and the two TLA+ models differ, and why, is section 5 of AGE_BANDS.md. The main ones: the TLA+ models take one signer for the
whole self rung (here: the person, whatever device signed); the TLA+ models read a retraction by no signer (here: the row's author or its
subject, the table of CC 8.x); `minor` (the coarse token) is not a row band in the TLA+ models; the model answers ASKED where the text is
listed open.

A planted break is a name in MUT. `check_age.py` switches each on and every one must fail a case.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import causal_kernel as CK  # noqa: E402
import seat as ST  # noqa: E402
import consent as CO  # noqa: E402

MUT = set()
ASKED = "asked"            # the text does not decide; the function says so and decides nothing

# ---- the ladder (CC 3.4.13 Q1; CC 3.4.11) -------------------------------------------------------------
# under_13 < 13_15 < 16_17 < adult. `minor` is the coarse token a deployment that cannot resolve the band emits; the text says the sub-bands imply it
# and that what cannot be resolved takes the most protective band, so it is ranked with under_13 and nothing is read as older than it (ASKED 1.3).
RANK = {"minor": 0, "under_13": 0, "13_15": 1, "16_17": 2, "adult": 3}
MINOR = ("minor", "under_13", "13_15", "16_17")
LEVEL = {"self": 0, "provider": 1, "government": 2}
FOREVER = 10 ** 9          # a standing reading counts every held row and every held retraction (no expiry, no clock)
NONE = "none"              # no row on record


# ---- rows ---------------------------------------------------------------------------------------------
def age(id, signer, subject, level, band, at, names=(), expires=None):
    """An age entry about `subject`: `age_self_declared:band:{band}` (level self) or `age_assurance:{level}:{band}` (provider, government)."""
    return CK.row(id, "age", signer, names, subject=subject, level=level, band=band, at=at, expires=expires)


def retract(id, signer, target, at, names=()):
    """A withdrawal of an age entry (the table of the two ladders: who signs: author, subject). Names its target, so it waits for it."""
    return CK.row(id, "age_retract", signer, tuple(names) + (target,), target=target, at=at)


def gcosign(id, signer, of, names=()):
    """A guardian's co-signature on row `of` (an act of the ward, or the admission of a further guardian). The text has no row form for it
    (CC 8.3.4, listed open): this form is the model's own and is asked (ASKED 2)."""
    return CK.row(id, "gcosign", signer, tuple(names) + (of,), of=of)


def court(id, signer, ward, named, displaced, names=(), refuses=False):
    """A person's attestation of a court's order naming `named` as the ward's guardian in place of `displaced` (CC 3.2, the guardianship rule).
    `refuses`: the ward's attested refusal (16_17)."""
    return CK.row(id, "court", signer, names, ward=ward, named=named, displaced=displaced, refuses=refuses)


def court_withdraw(id, signer, target, names=()):
    """The withdrawal of a court attestation by its signer (a contest ends when every attestation that opened it is withdrawn)."""
    return CK.row(id, "court_withdraw", signer, tuple(names) + (target,), target=target)


def rule(r, P, past):
    """The conclusion rule of the model's own kinds, beside the seat rule (as consent.RULE does)."""
    k = r["kind"]
    if k in ("age", "age_retract", "gcosign", "court", "court_withdraw"):
        return True
    return ST.seat_rule(r, P, past)


def state(rows):
    return CK.concluded(CK.kept(list(rows)), rule)


def arrived(order):
    return CK.arrive(list(order), rule)


# ---- the readings this file takes from the kernel ----------------------------------------------------------
_CUT = [None]      # a reading "as a row signed it": the ends (a step-down, a withdrawal) that the row did not have in its past are left out


def _past(S, at_row):
    """The concluded rows read: all held (at_row None), or at_row's past with it. Inside `as_signed(row)`: without the ends of seats that are not
    in that row's own past, so that a co-signature by a guardian who stepped down later still stands."""
    rows = list(S.Cs) if at_row is None else CO._rows_before(S, at_row, True)
    cut = _CUT[-1]
    if cut is not None:
        a = S.anc[cut] | {cut}
        rows = [r for r in rows if r["kind"] not in ("unseat", "withdraw") or r["id"] in a]
    return rows


class as_signed:
    """`with as_signed(S, row_id):` the readings inside see a seat as it stood at that row, whatever ended it later."""
    def __init__(self, S, rid): self.S, self.rid = S, rid
    def __enter__(self): _CUT.append(self.rid)
    def __exit__(self, *a): _CUT.pop()


def _person(S, key, at_row=None):
    """The one person map: consent.person_over (seat.rep_of). A key that no list names is its own person."""
    p = CO.person_over(_past(S, at_row), key)
    return key if p is None else p


# ---- the band of a person ----------------------------------------------------------------------------
def _counts(S, r, assessors, at_row):
    """Whether an age row counts at all. The self rung: its signer acts for the subject (CC 3.4.11: "Admitted iff the signer acts for the
    subject"). The witness rungs: its signer holds `assure:age` and is not the subject ("A subject MUST NOT emit on `age_assurance:`")."""
    if r["level"] not in LEVEL or r["band"] not in RANK: return False          # `self` as a level of the assured prefix is malformed
    sub, sg = r["subject"], _person(S, r["signer"], at_row)
    if r["level"] == "self":
        return "self_any_signer" in MUT or sg == sub
    if "assessor_unchecked" not in MUT and r["signer"] not in assessors: return False
    if "assessor_is_subject_ok" not in MUT and (sg == sub or r["signer"] == sub): return False
    return True


def _retracted(S, r, at_row, t):
    """A retraction of r counts when dated at or before t, signed by r's author or by its subject (the table: `withdraw: author, subject`)."""
    if "retract_unread" in MUT: return False
    for x in _past(S, at_row):
        if x["kind"] == "age_retract" and x["target"] == r["id"] and x["at"] <= t:
            sg = _person(S, x["signer"], at_row)
            if "retract_any_signer" in MUT or sg == _person(S, r["signer"], at_row) or sg == r["subject"]:
                return True
    return False


def _held_rows(S, subject, assessors, at_row, t):
    out = []
    for r in _past(S, at_row):
        if r["kind"] != "age" or r["subject"] != subject or not _counts(S, r, assessors, at_row): continue
        if "expiry_read" in MUT and r.get("expires") is not None and r["expires"] <= t: continue
        if "coarse_token_unread" in MUT and r["band"] == "minor": continue
        if r["at"] <= t and not _retracted(S, r, at_row, t): out.append(r)
    return out


def _current(S, rows, at_row):
    """Each signer's one current row: the newest; at one instant the lowest id (CC 3.5.1 rules 2 and 3, as MinorSuspend.tla CurrentAt).
    The signer is the person for the self rung and the signing key for a witness."""
    by = {}
    for r in rows:
        who = (r["level"], _person(S, r["signer"], at_row) if r["level"] == "self" and "self_per_key" not in MUT else r["signer"])
        by.setdefault(who, []).append(r)
    cur = []
    for who, rs in by.items():
        if "oldest_row_stands" in MUT: m = min(r["at"] for r in rs)
        else: m = max(r["at"] for r in rs)
        tied = [r for r in rs if r["at"] == m]
        if "tie_first_held" in MUT: cur.append(tied[0])
        elif "tie_highest_id" in MUT: cur.append(max(tied, key=lambda r: r["id"]))
        else: cur.append(min(tied, key=lambda r: r["id"]))
    return cur


def _stands_over(r, q):
    if "equal_level_minor_wins" in MUT: return RANK[r["band"]] <= RANK[q["band"]]
    if r["at"] != q["at"]: return q["at"] < r["at"]
    return RANK[r["band"]] >= RANK[q["band"]] if "tie_older_band" in MUT else RANK[r["band"]] <= RANK[q["band"]]


def _witness_row(cur):
    """Among the current rows of the highest level on record: the row with the later asserted_at stands, at one instant the younger band
    (MinorSuspend.tla LadderBand: the comparison the Constitution accepted)."""
    wit = [r for r in cur if r["level"] != "self"]
    if not wit: return None
    if "levels_merged" in MUT: top = wit
    else:
        m = max(LEVEL[r["level"]] for r in wit)
        top = [r for r in wit if LEVEL[r["level"]] == m]
    if "tie_band_first_held" in MUT and len({r["at"] for r in top}) == 1: return top[0]
    win = [r for r in top if all(_stands_over(r, q) for q in top)]
    return min(win, key=lambda r: r["id"]) if win else min(top, key=lambda r: r["id"])


def band_of(S, subject, assessors=(), at_row=None, t=FOREVER):
    """The band of `subject` over the rows held (S.Cs), or over at_row's past: NONE, or one of the ladder's bands. A standing reading (t FOREVER)
    counts every held row and every held retraction; `t` is MinorSuspend.tla's reading at an instant.
    The subject's own younger declaration lowers the band whenever it is made and never raises it; a witness row of a higher level outranks a
    lower one whatever the dates; an entry of the self rung alone never reaches `adult`."""
    if "t_unread" in MUT: t = FOREVER
    rows = _held_rows(S, subject, assessors, at_row, t)
    cur = _current(S, rows, at_row)
    w = _witness_row(cur)
    wb = NONE if w is None else w["band"]
    selfr = [r for r in cur if r["level"] == "self"]
    sb = selfr[0]["band"] if selfr else NONE
    if "self_raises" in MUT and wb == NONE and sb != NONE: return sb
    if "self_outranks" in MUT and sb != NONE: return sb
    if sb in MINOR and (wb == NONE or RANK[sb] < RANK[wb]): return sb
    if "self_adult_lifts" in MUT and sb == "adult" and wb in MINOR: return "adult"
    if "none_reads_adult" in MUT and wb == NONE: return "adult"
    return wb


def reading(band):
    """What an absent entry, a declined answer and an unknown assurance are read as where a band is needed to decide what a person may do
    (CC 3.4.11, CC 3.4.13 Q1 "Fail-secure"): the most protective band, under_13."""
    return "under_13" if band == NONE and "none_unguarded" not in MUT else band


def placed_minor(S, person, assessors=(), at_row=None):
    """"a row on record places in a minor band" (CC 3.2). A person with no row is not one ("A person with no age assurance on record is not
    placed in a minor band")."""
    b = band_of(S, person, assessors, at_row)
    if "none_blocks" in MUT and b == NONE: return True
    return b in MINOR


def assured_level(S, person, assessors=(), at_row=None):
    """The level the reading stands on: `self` (only a declaration), `provider`, `government`, or NONE."""
    cur = _current(S, _held_rows(S, person, assessors, at_row, FOREVER), at_row)
    w = _witness_row(cur)
    return NONE if w is None else w["level"]


# ---- an owner must be an adult (#105) -----------------------------------------------------------------
def owner_qualifies(S, owner, assessors=(), scope="self", at_row=None, **kw):
    """CC 3.2 "Who may be an owner": "A binding whose owner a row on record places in a minor band counts for nothing." "An owner with no band on
    record counts." The kernel's own reading (seat.owner_qualifies: a registered, un-steward-bound person, or a room key) first, then the band.
    Every scope alike: there is no carve-out by scope (StandingProtection.tla P10)."""
    if "owner_kernel_unread" not in MUT and not ST.owner_qualifies(_past(S, at_row), owner, **kw): return False
    if "owner_band_unread" in MUT: return True
    if "owner_federation_only" in MUT and scope != "federation": return True
    return not placed_minor(S, _person(S, owner, at_row), assessors, at_row)


# ---- a node that carries a minor is not announced ---------------------------------------------------------
def announce_ok(S, carried, owner=None, assessors=(), at_row=None):
    """CC 3.2, CC 5.4.6: "A node that carries the occurrence of a `user` key a row on record places in a minor band never carries one at
    `federation`, whoever owns it." `carried`: the persons whose occurrences the node carries (a fact the host passes). True: the node may
    carry a federation-scope owner-binding."""
    if "announce_unread" in MUT: return True
    if "announce_owner_only" in MUT: return not placed_minor(S, owner, assessors, at_row) if owner is not None else True
    return not any(placed_minor(S, p, assessors, at_row) for p in carried)


def must_withdraw(S, carried, standing, assessors=(), at_row=None):
    """CC 5.4.6: "Where such a binding already stands at `federation` when the row arrives, the person's node withdraws it". `standing`: a
    federation-scope binding stands. It is asked again on every arrival, so a retraction that lifts the band restores it (StandingProtection.tla
    P14, P15)."""
    return bool(standing) and not announce_ok(S, carried, None, assessors, at_row)


# ---- guardians -------------------------------------------------------------------------------------
def _guardian_rows(S, ward, at_row):
    """The seats of the kernel's one owner reading over `ward`, read in the past of at_row: the bindings the seat model holds live. A guardian's
    binding is the row the text says it is: the owner-binding `delegates_to` that `is_steward_bound` folds (CC 3.2)."""
    rows = _past(S, at_row)
    Q = ST.Seats(CK.State(rows, {r["id"]: True for r in rows}))
    return sorted(Q.holders("owner", ward))


def _binding_offers(S, ward, g, at_row):
    return [q for q in _past(S, at_row) if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == ward and g in q["to"]]


def _person_attests(S, r, at_row):
    return _person(S, r["signer"], at_row)


def order_admitted(S, ward, named, displaced, assessors=(), at_row=None):
    """CC 3.2 "A contested guardianship": whose attestations admit a court's order, by the ward's band (the table). The named guardian always
    attests with another. A declared minor band `under_13`, or none: the named and the displaced guardian; `13_15`: the named and either the
    ward or the displaced; `16_17`: the named and the ward, or the named and the displaced unless the ward attested a refusal."""
    rows = [q for q in _past(S, at_row) if q["kind"] == "court" and q["ward"] == ward and q["named"] == named and q["displaced"] == displaced
            and not any(w["kind"] == "court_withdraw" and w["target"] == q["id"] and w["signer"] == q["signer"] for w in _past(S, at_row))]
    who = {_person_attests(S, q, at_row) for q in rows if not q["refuses"]}
    refused = any(q["refuses"] and _person_attests(S, q, at_row) == ward for q in rows)
    b = "under_13" if band_of(S, ward, assessors, at_row) == NONE else band_of(S, ward, assessors, at_row)
    if "order_band_unread" in MUT: b = "13_15"
    if "minor_word_counts_young" in MUT and b in ("under_13", "minor"): return named in who and (ward in who or (displaced in who))
    if "order_named_alone" in MUT: return named in who
    if b in ("under_13", "minor"): return named in who and displaced in who
    if b == "13_15": return named in who and (ward in who or displaced in who)
    if b == "16_17":
        if "refusal_unread" in MUT: refused = False
        return named in who and (ward in who or (displaced in who and not refused))
    return False


def _ordered(S, ward, assessors, at_row):
    """The (named, displaced) pairs of court orders about `ward` that are admitted."""
    pairs = {(q["named"], q["displaced"]) for q in _past(S, at_row) if q["kind"] == "court" and q["ward"] == ward}
    return {p for p in pairs if order_admitted(S, ward, p[0], p[1], assessors, at_row)}


def _adult_assured(S, g, assessors, at_row):
    """The guardian is an adult at a witness rung ("at least `age_assurance:provider:adult`", CC 3.4.13 Q3)."""
    if "guardian_adult_unread" in MUT: return True
    return band_of(S, _person(S, g, at_row), assessors, at_row) == "adult"


def guardians_of(S, ward, assessors=(), at_row=None):
    """The ward's live guardians over the rows held (or at_row's past): the kernel's live owner-bindings over the ward (seat.Seats), each by an
    adult at a witness rung; a binding made while the ward had a live guardian counts only where every guardian live in its own past
    co-signed it, or a court's order that is admitted names it ("adding a guardian ... requires M-of-N authorisation", CC 3.4.13 Q7 rule 3;
    "A new guardian's signature alone displaces no one", CC 3.2); a guardian an admitted order displaces is no guardian.
    A guardian's stepping down, a `withdraws` by the current steward, is the kernel's own end of the binding."""
    live = _guardian_rows(S, ward, at_row)
    orders = _ordered(S, ward, assessors, at_row)
    out = []
    for g in live:
        if not _adult_assured(S, g, assessors, at_row): continue
        offers = _binding_offers(S, ward, g, at_row)
        ok = False
        for b in offers:
            prior = _guardian_rows(S, ward, b["id"]) if "prior_unread" not in MUT else []
            prior = [p for p in prior if p != g and p in live and _adult_assured(S, p, assessors, at_row)]
            cosigned = all(any(c["kind"] == "gcosign" and c["of"] == b["id"] and c["signer"] == p for c in _past(S, at_row)) for p in prior)
            named = any(n == g for n, d in orders)
            if not prior or cosigned or named or "addition_unchecked" in MUT: ok = True
        if not ok: continue
        if "order_displaces_unread" not in MUT and any(d == g and (n, d) in orders for n, d in orders): continue
        out.append(g)
    return sorted(out)


def guardian_admitted(S, ward, guardian, assessors=(), at_row=None):
    """CC 3.2 `admit_user_steward_binding`: the ward's `age_band == minor` and the steward an adult at a witness rung. A ward with no band on
    record is ASKED: the text says "A person with no band on record is governed by the fail-secure rule" and the predicate says `age_band(T) ==
    minor` (ASKED 3.2)."""
    b = band_of(S, ward, assessors, at_row)
    if b == NONE and "guardian_none_admits" not in MUT: return ASKED
    if b == NONE: return _adult_assured(S, guardian, assessors, at_row)
    if b not in MINOR and "guardian_of_adult" not in MUT: return False
    return _adult_assured(S, guardian, assessors, at_row)


def guardian_required(S, person, assessors=(), at_row=None):
    """"No `user` identity that a row on record places in a minor band operates without a live adult steward" (CC 3.2). A person with no row is
    not placed in a minor band, so none is required by this sentence (the TLA+ model keeps the guardianship live for any band but adult)."""
    return placed_minor(S, person, assessors, at_row)


def may_operate(S, person, assessors=(), at_row=None):
    """A minor left with no live steward-binding "is steward-less and MUST NOT operate until re-stewarded" (CC 3.2)."""
    if not guardian_required(S, person, assessors, at_row) and "steward_less_operates" not in MUT: return True
    return bool(guardians_of(S, person, assessors, at_row)) or "steward_less_operates" in MUT


def contested(S, ward, assessors=(), at_row=None):
    """CC 3.2 "A contested guardianship": "while a node holds an attestation of a court's order by a person the order binds, the order is not
    yet admitted, and the current guardian has not stepped down"; it ends when the guardian steps down, the order is admitted, or every
    attestation that opened it is withdrawn. The minor's own attestation opens it, "whatever band is on record and where none is"."""
    P = _past(S, at_row)
    gs = _guardian_rows(S, ward, at_row)         # the bindings that still stand: stepped down or not (an admitted order is read on its own below)
    for q in P:
        if q["kind"] != "court" or q["ward"] != ward or q["refuses"]: continue
        if any(w["kind"] == "court_withdraw" and w["target"] == q["id"] and w["signer"] == q["signer"] for w in P): continue
        bound = {q["named"], q["displaced"], ward}
        if "contest_minor_unheard" in MUT: bound = {q["named"], q["displaced"]}
        if _person_attests(S, q, at_row) not in bound: continue
        if order_admitted(S, ward, q["named"], q["displaced"], assessors, at_row) and "contest_ignores_order" not in MUT: continue
        if q["displaced"] not in gs and "contest_ignores_stepdown" not in MUT: continue
        return True
    return False


def power_admitted(S, ward, guardian, assessors=(), at_row=None):
    """CC 3.2: "While the contest stands no new act of either guardian over the minor is admitted: no new delegation, no new grant of the
    minor's content to a guardian, no change to a group the minor is in." Only a live guardian acts at all."""
    if guardian not in guardians_of(S, ward, assessors, at_row): return False
    if contested(S, ward, assessors, at_row) and "freeze_unread" not in MUT: return False
    return True


# ---- co-signature ---------------------------------------------------------------------------------------
def cosigned(S, act, ward, assessors=(), widening=False, at_row=None):
    """CC 3.4.13 Q1: "Under-13 and 13-15 MUST require guardian co-sign for any community-scope action." "Band 16-17 MAY act solo." Absence reads
    under_13. A co-signature is a row of a guardian who is live at that row; a widening ("Exposure-increasing actions", Q7 rule 2) needs every
    live guardian ("default: all live guardians"). True: the act may stand. A person with no live guardian acts solo only at 16 or over."""
    b = reading(band_of(S, ward, assessors, at_row))
    if b == "adult" or b == NONE: return True
    if b == "16_17" and "sixteen_needs_cosign" not in MUT: return True
    if b == "13_15" and "thirteen_solo" in MUT: return True
    if b in ("under_13", "minor") and "under13_solo" in MUT: return True
    signers = set()
    for c in _past(S, at_row):
        if c["kind"] != "gcosign" or c["of"] != act: continue
        if "cosign_now" in MUT: live = guardians_of(S, ward, assessors, at_row)
        else:
            with as_signed(S, c["id"]): live = guardians_of(S, ward, assessors, at_row)
        if c["signer"] in live or "cosign_any_signer" in MUT: signers.add(c["signer"])
    need = guardians_of(S, ward, assessors, at_row)
    if widening and "widening_one" not in MUT: return bool(need) and all(g in signers for g in need)
    return bool(signers)


def protective_ok(S, ward, signer, assessors=(), at_row=None):
    """CC 3.4.13 Q7 rule 1: "any single live guardian MAY immediately tighten scope, narrow capabilities, or revoke exposure back to the strict
    floor. No consensus is required." """
    gs = guardians_of(S, ward, assessors, at_row)
    if "protective_needs_all" in MUT: return bool(gs) and signer in gs and len(gs) == 1
    return signer in gs


# ---- a minor in a public room --------------------------------------------------------------------------
def public_seat_ok(S, key, assessors=(), at_row=None):
    """CC 3.4.13 Q5: "A person a row on record places in a minor band takes part in a public room only through a guardian's seat ... The minor's own
    key is never on a public room's roster ... The minor's own acceptance never counts at a public room's door." True: this key may hold a seat
    of its own. A person with no row: ASKED (CC 8.3.4 lists it open)."""
    p = _person(S, key, at_row)
    b = band_of(S, p, assessors, at_row)
    if b == NONE: return ASKED if "public_none_ok" not in MUT else True
    if "public_minor_seat" in MUT: return True
    return b not in MINOR


def public_speech_ok(S, minor, signer, assessors=(), at_row=None):
    """What the minor says in a public room is "a row the guardian's key signs, and the guardian answers for it": the signer is a live guardian
    of the minor (and the guardian's own seat is a public seat that qualifies)."""
    if "public_any_signer" in MUT: return True
    return signer in guardians_of(S, minor, assessors, at_row) and public_seat_ok(S, signer, assessors, at_row) is True


def served_row_ok(row, minor):
    """"A row the room serves MUST NOT name the minor's key or carry the minor's age band." `row`: its fields (`signer`, `names_keys`, `band`)."""
    if "serves_minor" in MUT: return True
    return minor not in tuple(row.get("names_keys", ())) and row.get("signer") != minor and "band" not in row


# ---- the gate on adult content --------------------------------------------------------------------------
def gate_open(S, reader, content_class, required="provider", assessors=(), at_row=None):
    """CC 3.4.11 "The protective gate": "`general`-class content is visible to everyone"; "`adult`-class content is visible ONLY to a viewer whose
    band is `adult`. The band opens this gate only at a verified level, `provider` or `government`." A minor band, declined, unknown and absent
    are all blocked. `required`: the level the content's rating asks (CC 4.4.x age_gate). Answers yes or no and tells no band."""
    if content_class == "general": return "general_blocked" not in MUT
    if content_class != "adult": return False
    b = band_of(S, reader, assessors, at_row)
    if "gate_none_opens" in MUT and b == NONE: return True
    if "gate_minor_opens" in MUT and b in MINOR: return True
    if "gate_self_adult_opens" in MUT and any(r["level"] == "self" and r["band"] == "adult" for r in _held_rows(S, reader, assessors, at_row, FOREVER)): return True
    if b != "adult": return False
    if "gate_level_unread" in MUT: return True
    return LEVEL.get(assured_level(S, reader, assessors, at_row), 0) >= LEVEL[required]


# ---- the bar on a duty seat, and what counts ----------------------------------------------------------------
def bars_duty_seat(S, person, assessors=(), at_row=None):
    """CC 3.2, "A minor is a ward": the person's own node bars a duty seat where (1) "it holds a `minor`-band age row about that person, assured or
    `age_self_declared`, live or retracted", and (2) "it holds no assured `adult` age row about that person". "A self-declared `adult` lifts
    nothing." Read over the held rows, not the band: a retracted minor row still bars. Where the node holds an assured adult row that is retracted
    is ASKED (ASKED 1.6); the model reads a live one, as MinorVoid.tla did."""
    P = _past(S, at_row)
    minors = [r for r in P if r["kind"] == "age" and r["subject"] == person and r["band"] in MINOR and _counts(S, r, assessors, at_row)]
    if "bar_live_only" in MUT: minors = [r for r in minors if not _retracted(S, r, at_row, FOREVER)]
    adults = [r for r in P if r["kind"] == "age" and r["subject"] == person and r["band"] == "adult" and r["level"] != "self"
              and _counts(S, r, assessors, at_row) and not _retracted(S, r, at_row, FOREVER)]
    if "bar_self_adult_lifts" in MUT:
        adults += [r for r in P if r["kind"] == "age" and r["subject"] == person and r["band"] == "adult" and r["level"] == "self"]
    if "bar_unread" in MUT: return False
    return bool(minors) and not adults


def duty_seat_counts(S, key, duty, room, assessors=(), at_row=None):
    """A duty seat counts as the seat model says it does, and the person's band is read by nothing in a count or a lock (CC 3.2: "No count and no
    lock reads an age row"; CC 4.5.13: "the seat counts on every node until the members recall it"). The answer is seat.Seats.stands."""
    if "count_reads_age" in MUT and placed_minor(S, _person(S, key, at_row), assessors, at_row): return False
    rows = _past(S, at_row)
    return bool(ST.Seats(CK.State(rows, {r["id"]: True for r in rows})).stands(key, duty, room))
