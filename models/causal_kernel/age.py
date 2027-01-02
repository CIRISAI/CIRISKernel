"""
age.py: the age band, and what reads it (AGE_BANDS.md). The reference model for step 5 of ROADMAP.md.

The kernel reads no age entry anywhere; the band rule lived in two TLA+ models (models/tla/MinorSuspend.tla and StandingProtection.tla).
This file is that rule as one function, `band_of`, and one function for each question that asks it. Every function says on WHOSE node it is
asked (its first doc line, "Asked on ..."), and reads the age entries of that one person only:

    band_of              the band of a person, read on that person's own node                CC 3.4.11, 3.4.13 Q1
    placed_minor         a row on record places the person in a minor band (own node)        CC 3.2; it is also whether the ward's node states "minor" on a binding
    owner_qualifies      an owner must be an adult, on any node: the kernel's reading only    CC 3.2 "Who may be an owner"
    owner_qualifies_own  the same, on the owner's own node: and the owner's band             CKernel issue #105
    announce_ok          a node that carries a minor is not announced at federation scope     CC 3.2, CC 5.4.6
    guardians_of         who a person's guardians are: by the statements the bindings carry   CC 3.2, CC 3.4.13 Q3, Q7
    guardian_admitted    a binding's statements admit it: no age entry is read                CC 3.2 "User-target admission rule"
    guardian_states_adult  the guardian's own node states "adult" on its binding             CC 3.4.13 Q3
    guardianship_counts  a guardianship counts on the ward's own node                         CC 3.2
    cosigned             an act of a person under 16 has its guardian's statement            CC 3.4.13 Q1, Q7
    public_seat_ok       the asking node's own person may take a seat in a public room       CC 3.4.13 Q5
    gate_open            the gate on adult content, on the reader's own node                  CC 3.4.11 "The protective gate"
    bars_duty_seat       the person's own node bars a duty seat                                CC 3.2 "A minor is a ward"
    acceptance_takes_seat  an acceptance of a duty seat states "adult"; without it no seat     the steward's decision on minors 1
    duty_seat_counts     no count reads an age entry (the answer is the seat's own)           CC 3.2, CC 4.5.13

The principle (CC 3.4.11, "A declared band stays with its person"): a band stays with its person. So every age reading is made on the person's
own node, and no node reads another person's age entry. What other nodes read is the statements a row carries (the ward's, the guardian's,
the acceptance's). `check_age.py` reads this file's source and fails if a function reads an entry of a person other than the one whose node asks.

What is not written here, because the kernel already answers it: whose key is whose person (consent.person_over, the one person map), the
one owner of a key and the owner's registration (seat.Seats, seat.owner_qualifies), who holds a seat (seat.Seats.holders and .stands).
A second copy of any of them is a fault; this file calls them.

An age entry is a row of kind `age`: subject (a person's key), level (`self`, `provider`, `government`), band, `at` (its asserted_at), its
signer, and optionally `expires` (read by nothing: no expiry). A withdrawal is a row of kind `age_retract` that names its target; a recant is
a row of kind `age_recant` that names its target. A host passes the keys that hold the duty `assure:age` (`assessors`): no row says it.

The answers of the Constitution session of 2027-01-01 on CIRISConstitution#338 decide every question this file first asked; AGE_BANDS.md
section 6 cites each and lists the three points that stay open. Where this model and the two TLA+ models differ, and why, is section 5.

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
ASKED = "asked"            # the text does not decide; the function says so and decides nothing (used by no function now: every question is answered)
OWN = "own"                # `band=OWN`: the band the court order's table reads is the ward's own reading (the function is asked on the ward's own node)

# ---- the ladder (CC 3.4.13 Q1; CC 3.4.11) -------------------------------------------------------------
# under_13 < 13_15 < 16_17 < adult. `minor` is the coarse token a deployment that cannot resolve the band emits; it is read as under_13 wherever a
# rule reads a sub-band (the answer to 8 (a)).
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
    """A withdrawal of an age entry (the table of the two ladders, who signs: author, subject). Names its target, so it waits for it."""
    return CK.row(id, "age_retract", signer, tuple(names) + (target,), target=target, at=at)


def recant(id, signer, target, at, names=()):
    """A recant of an age entry (the answer to 17): read as its author's withdrawal. Only the author's counts ("Only the signer recants")."""
    return CK.row(id, "age_recant", signer, tuple(names) + (target,), target=target, at=at)


def statements(ward=True, adult=True, yes=(), supersedes=None):
    """The statements a guardian's binding carries (answers 10, 13, 14, 15), as the fields of the owner-binding row: `ward` the ward's own key states
    that it is placed in a minor band; `adult` the guardian's own key states that it is an adult at the provider level; `yes` the guardians
    standing in its past who state they agree; `supersedes` the binding it replaces (CC 3.2, "carried as a `supersedes`"). No row carries an age."""
    return dict(w_says=bool(ward), g_adult=bool(adult), yes=tuple(yes), supersedes=supersedes)


def gcosign(id, signer, of, under=None, names=()):
    """A guardian's co-signature of an act (the answer to 2): a further statement over the act's own payload (CC 2.6.1.9) by a live key of a
    guardian, naming that guardian's binding under `refs.also.under`."""
    return CK.row(id, "gcosign", signer, tuple(names) + (of,) + ((under,) if under else ()), of=of, under=under)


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
    if k in ("age", "age_retract", "age_recant", "gcosign", "court", "court_withdraw"):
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
    """r is taken back by a row dated at or before t. A withdrawal counts where r's author signed it (CC 2.4.1.1), or its subject (the table:
    `withdraw: author, subject`), but nothing the subject signs raises the reading: the subject's withdrawal of an assessor's minor entry leaves
    it lowering (the answer to 5). A recant counts where r's author signed it, and is read as that author's withdrawal (the answer to 17)."""
    if "retract_unread" in MUT: return False
    for x in _past(S, at_row):
        if x["kind"] not in ("age_retract", "age_recant") or x["target"] != r["id"] or x["at"] > t: continue
        if x["kind"] == "age_recant" and "recant_unread" in MUT: continue
        sg = _person(S, x["signer"], at_row)
        author = sg == _person(S, r["signer"], at_row)
        if "retract_any_signer" in MUT or (x["kind"] == "age_recant" and "recant_any_signer" in MUT): return True
        if author: return True
        if x["kind"] == "age_retract" and sg == r["subject"] and (r["band"] == "adult" or "subject_withdraw_raises" in MUT):
            if "subject_withdraw_unread" in MUT: continue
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
    """Each signer's one current row: the newest by its date; at one instant the younger band, also between two entries of one signer (the
    answer to 4: it differs from the TLA+ models, which take the lowest id; among entries of one band the lowest id only makes the pick
    repeatable). The signer is the person for the self rung and the signing key for a witness."""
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
        elif "tie_lowest_id" in MUT: cur.append(min(tied, key=lambda r: r["id"]))
        elif "tie_highest_id" in MUT: cur.append(max(tied, key=lambda r: r["id"]))
        elif "tie_older_band" in MUT: cur.append(max(tied, key=lambda r: (RANK[r["band"]], r["id"])))
        else: cur.append(min(tied, key=lambda r: (RANK[r["band"]], r["id"])))
    return cur


def _stands_over(r, q):
    if "equal_level_minor_wins" in MUT: return RANK[r["band"]] <= RANK[q["band"]]
    if r["at"] != q["at"]: return q["at"] < r["at"]
    return RANK[r["band"]] >= RANK[q["band"]] if "tie_older_band" in MUT else RANK[r["band"]] <= RANK[q["band"]]


def _witness_row(cur):
    """Among the current rows of the highest level on record: the row with the later asserted_at stands, at one instant the younger band
    (the answer to 9: the highest level decides, whatever the dates)."""
    wit = [r for r in cur if r["level"] != "self"]
    if not wit: return None
    if "protective_top" in MUT: return min(wit, key=lambda r: (RANK[r["band"]], r["id"]))
    if "levels_merged" in MUT: top = wit
    else:
        m = max(LEVEL[r["level"]] for r in wit)
        top = [r for r in wit if LEVEL[r["level"]] == m]
    if "tie_band_first_held" in MUT and len({r["at"] for r in top}) == 1: return top[0]
    win = [r for r in top if all(_stands_over(r, q) for q in top)]
    return min(win, key=lambda r: r["id"]) if win else min(top, key=lambda r: r["id"])


def _fine(b):
    return "under_13" if b == "minor" and "coarse_kept" not in MUT else b


def band_of(S, own, assessors=(), at_row=None, t=FOREVER):
    """Asked on `own`'s own node: the band of `own` over the rows that node holds (S.Cs), or over at_row's past: NONE, or one of the ladder's bands.
    A band stays with its person: no other node reads it.
    Each signer's newest entry stands (the answer to 4); a witness row of a higher level outranks a lower one whatever the dates (9); the
    person's own younger declaration lowers the band whenever it is made and never raises it (3 (a)); the person's own `adult` replaces their
    own older minor declaration (3 (b)), and with no witness entry reads `adult` at the self level (the ruling of 2026-12-11), except while a
    guardian's binding stands: then it raises nothing. The coarse token `minor` reads as under_13 (8 (a))."""
    if "t_unread" in MUT: t = FOREVER
    rows = _held_rows(S, own, assessors, at_row, t)
    cur = _current(S, rows, at_row)
    w = _witness_row(cur)
    wb = NONE if w is None else _fine(w["band"])
    selfr = [r for r in cur if r["level"] == "self"]
    sb = NONE if not selfr else _fine(selfr[0]["band"])
    ward = _binding_stands(S, own, at_row) and "ward_adult_raises" not in MUT
    if "self_raises" in MUT and wb == NONE and sb != NONE: return sb
    if "self_outranks" in MUT and sb != NONE: return sb
    if sb in MINOR and (wb == NONE or RANK[sb] < RANK[wb]): return sb
    if "self_adult_lifts" in MUT and sb == "adult" and wb in MINOR: return "adult"
    if wb != NONE: return wb
    if sb == "adult" and not ward and "self_adult_never" not in MUT: return "adult"
    if "none_reads_adult" in MUT: return "adult"
    return NONE


def reading(band):
    """What an absent entry, a declined answer and an unknown assurance are read as where a band is needed to decide what a person may do
    (CC 3.4.11, CC 3.4.13 Q1 "Fail-secure"): the most protective band, under_13. Reads no entry."""
    return "under_13" if band == NONE and "none_unguarded" not in MUT else band


def placed_minor(S, own, assessors=(), at_row=None):
    """Asked on `own`'s own node: "a row on record places in a minor band" (CC 3.2). A person with no row is not one ("A person with no age
    assurance on record is not placed in a minor band"). It is also whether the ward's own key states "minor" on a guardian's binding (the
    answer to 10): the ward's node does so only where a row on record places its person in a minor band, and a self-declared band is enough."""
    b = band_of(S, own, assessors, at_row)
    if "none_blocks" in MUT and b == NONE: return True
    return b in MINOR


def assured_level(S, own, assessors=(), at_row=None):
    """Asked on `own`'s own node: the level the reading stands on: `self` (only a declaration), `provider`, `government`, or NONE."""
    b = band_of(S, own, assessors, at_row)
    if b == NONE: return NONE
    w = _witness_row(_current(S, _held_rows(S, own, assessors, at_row, FOREVER), at_row))
    return "self" if w is None or b != _fine(w["band"]) else w["level"]


# ---- an owner must be an adult (#105) -----------------------------------------------------------------
def owner_qualifies(S, owner, at_row=None, **kw):
    """Asked on any node: whether an owner qualifies. It reads the kernel's own reading only (seat.owner_qualifies: a registered, un-steward-bound
    person, or a room key) and no age entry: an owner's band stays on the owner's own node. What another node reads is the owner's own key
    cosigning the binding (answer 10's principle), and that is the next function."""
    return bool(ST.owner_qualifies(_past(S, at_row), owner, **kw))


def owner_qualifies_own(S, owner, assessors=(), scope="self", at_row=None, **kw):
    """Asked on the owner's own node: CC 3.2 "Who may be an owner": "A binding whose owner a row on record places in a minor band counts for
    nothing." "An owner with no band on record counts." The kernel's reading first (`owner_qualifies`), then the band. Every scope alike: there is
    no carve-out by scope (StandingProtection.tla P10). Where this is false the owner's node signs no cosignature of the binding."""
    if "owner_kernel_unread" not in MUT and not owner_qualifies(S, owner, at_row, **kw): return False
    if "owner_band_unread" in MUT: return True
    if "owner_federation_only" in MUT and scope != "federation": return True
    return not placed_minor(S, _person(S, owner, at_row), assessors, at_row)


# ---- a node that carries a minor is not announced ---------------------------------------------------------
def announce_ok(S, carried, assessors=(), at_row=None):
    """Asked on the node that carries the occurrences of `carried` (the persons whose own node it is: a fact the host passes). CC 3.2, CC 5.4.6:
    "A node that carries the occurrence of a `user` key a row on record places in a minor band never carries one at `federation`, whoever owns
    it." The owner's band is not read: it is another person's. True: the node may carry a federation-scope owner-binding."""
    if "announce_unread" in MUT: return True
    return not any(placed_minor(S, p, assessors, at_row) for p in carried)


def must_withdraw(S, carried, standing, assessors=(), at_row=None):
    """Asked on the node that carries `carried`. CC 5.4.6: "Where such a binding already stands at `federation` when the row arrives, the
    person's node withdraws it". `standing`: a federation-scope binding stands. It is asked again on every arrival, so a retraction that lifts
    the band restores it (StandingProtection.tla P14, P15)."""
    return bool(standing) and not announce_ok(S, carried, assessors, at_row)


# ---- guardians -------------------------------------------------------------------------------------
def _guardian_rows(S, ward, at_row):
    """The seats of the kernel's one owner reading over `ward`, read in the past of at_row: the bindings the seat model holds live. A guardian's
    binding is the row the text says it is: the owner-binding `delegates_to` that `is_steward_bound` folds (CC 3.2)."""
    rows = _past(S, at_row)
    Q = ST.Seats(CK.State(rows, {r["id"]: True for r in rows}))
    return sorted(Q.holders("owner", ward))


def _binding_offers(S, ward, g, at_row):
    return [q for q in _past(S, at_row) if q["kind"] == "offer" and q.get("scope") == "owner" and q.get("obj") == ward and (g is None or g in q["to"])]


def _person_attests(S, r, at_row):
    return _person(S, r["signer"], at_row)


def _order_band(S, ward, assessors, at_row, band):
    """The band a court order's table is read at: where the function is asked on the ward's own node (`band=OWN`), the reading of the ward's own
    band; on another node it is the band that node is given, which the text does not say (AGE_BANDS.md section 6, "Asked")."""
    b = band_of(S, ward, assessors, at_row) if band == OWN else band
    return "under_13" if b == NONE else b


def order_admitted(S, ward, named, displaced, assessors=(), at_row=None, band=OWN):
    """Asked on the ward's own node (`band=OWN`), or on another node with the band it is given. CC 3.2 "A contested guardianship": whose
    attestations admit a court's order, by the ward's band (the table). The named guardian always attests with another. A declared minor band
    `under_13`, or none: the named and the displaced guardian; `13_15`: the named and either the ward or the displaced; `16_17`: the named and
    the ward, or the named and the displaced unless the ward attested a refusal."""
    rows = [q for q in _past(S, at_row) if q["kind"] == "court" and q["ward"] == ward and q["named"] == named and q["displaced"] == displaced
            and not any(w["kind"] == "court_withdraw" and w["target"] == q["id"] and w["signer"] == q["signer"] for w in _past(S, at_row))]
    who = {_person_attests(S, q, at_row) for q in rows if not q["refuses"]}
    refused = any(q["refuses"] and _person_attests(S, q, at_row) == ward for q in rows)
    b = _order_band(S, ward, assessors, at_row, band)
    if "order_band_unread" in MUT: b = "13_15"
    if "minor_word_counts_young" in MUT and b in ("under_13", "minor"): return named in who and (ward in who or (displaced in who))
    if "order_named_alone" in MUT: return named in who
    if b in ("under_13", "minor"): return named in who and displaced in who
    if b == "13_15": return named in who and (ward in who or displaced in who)
    if b == "16_17":
        if "refusal_unread" in MUT: refused = False
        return named in who and (ward in who or (displaced in who and not refused))
    return False


def _ordered(S, ward, assessors, at_row, band=OWN):
    """The (named, displaced) pairs of court orders about `ward` that are admitted."""
    pairs = {(q["named"], q["displaced"]) for q in _past(S, at_row) if q["kind"] == "court" and q["ward"] == ward}
    return {p for p in pairs if order_admitted(S, ward, p[0], p[1], assessors, at_row, band)}


def _guardian_of_binding(q):
    return q["to"][0]


def _binding_stands(S, ward, at_row=None):
    """A guardian's binding stands over `ward`: a live owner-binding whose statements admit it. It reads no age entry; the reading of the band
    asks it only to know whether a ward's own `adult` raises anything."""
    offers = _binding_offers(S, ward, None, at_row)
    if not offers: return False
    live = set(_guardian_rows(S, ward, at_row))
    return any(_guardian_of_binding(q) in live and guardian_admitted(S, ward, _guardian_of_binding(q), at_row) for q in offers)


def guardian_admitted(S, ward, guardian, at_row=None):
    """Asked on any node: the statements of a guardian's binding admit it (CC 3.2 `admit_user_steward_binding`), and no age entry is read, the
    ward's or the guardian's (answers 10, 13, 14). The binding carries the guardian's own statement that it is an adult at the provider level;
    and the ward's own statement (the ward's key cosigns it, as a node's key cosigns its owner's), or, where a guardian already stands in its
    own past, the statement of every such guardian; or it carries a `supersedes`, whose own conditions `guardians_of` reads."""
    for b in _binding_offers(S, ward, guardian, at_row):
        if not b.get("g_adult") and "guardian_adult_unstated" not in MUT: continue
        if "guardian_admitted_reads_entry" in MUT and band_of(S, guardian, (), at_row) == NONE: continue
        if b.get("supersedes"): return True
        knew = [p for p in _guardian_rows(S, ward, b["id"]) if p != guardian]
        if not knew:
            if b.get("w_says") or "ward_statement_unread" in MUT: return True
        elif all(p in b.get("yes", ()) for p in knew) or "addition_unchecked" in MUT:
            return True
    return False


def guardian_states_adult(S, own, assessors=(), high_impact=False, at_row=None):
    """Asked on the guardian's own node (the answer to 13): whether that node states "adult" on its binding: its person's band reads adult at the
    provider level, and at the government level for a high-impact power (the four CC 3.4.13 Q3 names: export of the child's data,
    irreversible or financial actions, consenting on the child's behalf, unlocking A3 or A4 capabilities). The guardian's own `adult` states
    nothing."""
    if band_of(S, own, assessors, at_row) != "adult": return False
    need = "provider" if not high_impact or "high_impact_provider_ok" in MUT else "government"
    return LEVEL.get(assured_level(S, own, assessors, at_row), 0) >= LEVEL[need]


def guardians_of(S, ward, assessors=(), at_row=None, band=OWN):
    """Asked on any node, by the statements the bindings carry; the ward's band is read only for a court order's table, on the ward's own node
    (`band=OWN`) or as the asking node is given it. The ward's live guardians over the rows held (or at_row's past): the kernel's live
    owner-bindings over the ward (seat.Seats), each admitted by its statements (`guardian_admitted`). A first guardian's binding counts with the
    ward's statement (10); two bindings that do not know of each other both count where each carries it (14); a binding that has standing
    guardians in its own past counts only with the statement of every such guardian (14); a binding that carries a `supersedes` replaces once
    the guardian it replaces has stepped down, whether or not that is in its past (15), or a court's order names it, and the order takes the
    guardian it names as displaced and no other (16). "A new guardian's signature alone displaces no one."."""
    live = set(_guardian_rows(S, ward, at_row))
    orders = _ordered(S, ward, assessors, at_row, band)
    bs = sorted(_binding_offers(S, ward, None, at_row), key=lambda q: q["id"])
    seated, changed = set(), True
    while changed:
        changed = False
        for b in bs:
            g = _guardian_of_binding(b)
            if g in seated: continue
            if not b.get("g_adult") and "guardian_adult_unstated" not in MUT: continue
            named = any(n == g for n, d in orders) and "order_unnamed" not in MUT
            if b.get("supersedes"):
                old = next((_guardian_of_binding(x) for x in bs if x["id"] == b["supersedes"]), None)
                ok = named or "replace_alone" in MUT or (old is not None and old not in live and
                                                           ("replace_needs_past" not in MUT or old not in _guardian_rows(S, ward, b["id"])))
            else:
                knew = [p for p in _guardian_rows(S, ward, b["id"]) if p != g] if "prior_unread" not in MUT else []
                if not knew: ok = bool(b.get("w_says")) or "ward_statement_unread" in MUT or named
                else: ok = all(p in seated and p in b.get("yes", ()) for p in knew) or named or "addition_unchecked" in MUT
            if ok: seated.add(g); changed = True
    out = [g for g in seated if g in live]
    if "order_displaces_unread" not in MUT:
        out = [g for g in out if not any(d == g and n in seated for n, d in orders)]
    if "order_displaces_both" in MUT and orders:
        out = [g for g in out if g in {n for n, d in orders}]
    return sorted(out)


def guardianship_counts(S, ward, assessors=(), at_row=None):
    """Asked on the ward's own node (the answer to 6): a guardianship counts until the ward's band reads `adult` at a verified level (provider or
    government); it counts again if that entry is withdrawn, for it is a standing reading of the rows held. The ward's own `adult` never ends
    it. A step-down, a `withdraws` and an admitted order end it too, and are `guardians_of`'s."""
    if "guardianship_never_ends" in MUT: return True
    b = band_of(S, ward, assessors, at_row)
    if "guardianship_ends_self_adult" in MUT: return b != "adult"
    return not (b == "adult" and LEVEL.get(assured_level(S, ward, assessors, at_row), 0) >= LEVEL["provider"])


def guardian_required(S, own, assessors=(), at_row=None):
    """Asked on the ward's own node: "No `user` identity that a row on record places in a minor band operates without a live adult steward"
    (CC 3.2). A person with no row is not placed in a minor band, so none is required by this sentence."""
    return placed_minor(S, own, assessors, at_row)


def may_operate(S, own, assessors=(), at_row=None):
    """Asked on the ward's own node: a minor left with no live steward-binding "is steward-less and MUST NOT operate until re-stewarded" (CC 3.2)."""
    if not guardian_required(S, own, assessors, at_row) and "steward_less_operates" not in MUT: return True
    return bool(guardians_of(S, own, assessors, at_row)) or "steward_less_operates" in MUT


def contested(S, ward, assessors=(), at_row=None, band=OWN):
    """Asked on the ward's own node (`band=OWN`), or on another node with the band it is given. CC 3.2 "A contested guardianship": "while a node
    holds an attestation of a court's order by a person the order binds, the order is not yet admitted, and the current guardian has not
    stepped down"; it ends when the guardian steps down, the order is admitted, or every attestation that opened it is withdrawn. The minor's
    own attestation opens it, "whatever band is on record and where none is"."""
    P = _past(S, at_row)
    gs = _guardian_rows(S, ward, at_row)         # the bindings that still stand: stepped down or not (an admitted order is read on its own below)
    for q in P:
        if q["kind"] != "court" or q["ward"] != ward or q["refuses"]: continue
        if any(w["kind"] == "court_withdraw" and w["target"] == q["id"] and w["signer"] == q["signer"] for w in P): continue
        bound = {q["named"], q["displaced"], ward}
        if "contest_minor_unheard" in MUT: bound = {q["named"], q["displaced"]}
        if _person_attests(S, q, at_row) not in bound: continue
        if order_admitted(S, ward, q["named"], q["displaced"], assessors, at_row, band) and "contest_ignores_order" not in MUT: continue
        if q["displaced"] not in gs and "contest_ignores_stepdown" not in MUT: continue
        return True
    return False


def power_admitted(S, ward, guardian, assessors=(), at_row=None, band=OWN):
    """Asked on the ward's own node (`band=OWN`), or on another node with the band it is given. CC 3.2: "While the contest stands no new act of
    either guardian over the minor is admitted: no new delegation, no new grant of the minor's content to a guardian, no change to a group
    the minor is in." Only a live guardian acts at all."""
    if guardian not in guardians_of(S, ward, assessors, at_row, band): return False
    if contested(S, ward, assessors, at_row, band) and "freeze_unread" not in MUT: return False
    return True


# ---- co-signature ---------------------------------------------------------------------------------------
def _cosigners(S, act, ward, assessors, at_row, band):
    """The guardians whose co-signature of `act` stands: a row of a key that was a live guardian when it signed (a later step-down does not void
    it), which names that guardian's own binding under `refs.also.under` (the answer to 2)."""
    signers = set()
    for c in _past(S, at_row):
        if c["kind"] != "gcosign" or c["of"] != act: continue
        u = next((q for q in _past(S, at_row) if q["id"] == c.get("under")), None)
        if "cosign_without_under" not in MUT and (u is None or u.get("obj") != ward or c["signer"] not in u.get("to", ())): continue
        if "cosign_now" in MUT: live = guardians_of(S, ward, assessors, at_row, band)
        else:
            with as_signed(S, c["id"]): live = guardians_of(S, ward, assessors, at_row, band)
        if c["signer"] in live or "cosign_any_signer" in MUT: signers.add(c["signer"])
    return signers


def cosigned(S, act, ward, assessors=(), widening=False, at_row=None, band=OWN):
    """Asked on the ward's own node (`band=OWN`): "The minor's own node reads it before it places the act at community scope" (the answer to 2), or
    on another node with the band it is given. CC 3.4.13 Q1: "Under-13 and 13-15 MUST require guardian co-sign for any community-scope
    action." "Band 16-17 MAY act solo." Absence reads under_13. One standing guardian's co-signature is enough for an act within the floor; a
    widening ("Exposure-increasing actions", Q7 rule 2) needs every standing guardian ("default: all live guardians"). While a contest stands,
    the co-signature of an act within the floor still counts, or the child would be cut off; no widening does. True: the act may stand."""
    b = reading(band_of(S, ward, assessors, at_row)) if band == OWN else reading(band)
    if b == "adult" or b == NONE: return True
    if b == "16_17" and "sixteen_needs_cosign" not in MUT: return True
    if b == "13_15" and "thirteen_solo" in MUT: return True
    if b in ("under_13", "minor") and "under13_solo" in MUT: return True
    signers = _cosigners(S, act, ward, assessors, at_row, band)
    need = guardians_of(S, ward, assessors, at_row, band)
    if contested(S, ward, assessors, at_row, band):
        if widening and "widening_in_contest" not in MUT: return False
        if not widening and "cosign_frozen_in_contest" in MUT: return False
    if widening and "widening_one" not in MUT: return bool(need) and all(g in signers for g in need)
    if "cosign_all" in MUT: return bool(need) and all(g in signers for g in need)
    return bool(signers)


def protective_ok(S, ward, signer, assessors=(), at_row=None, band=OWN):
    """Asked on the ward's own node (`band=OWN`), or on another node with the band it is given. CC 3.4.13 Q7 rule 1: "any single live guardian MAY
    immediately tighten scope, narrow capabilities, or revoke exposure back to the strict floor. No consensus is required." """
    gs = guardians_of(S, ward, assessors, at_row, band)
    if "protective_needs_all" in MUT: return bool(gs) and signer in gs and len(gs) == 1
    return signer in gs


# ---- a minor in a public room --------------------------------------------------------------------------
def public_seat_ok(S, own, assessors=(), at_row=None):
    """Asked on the asking node's own person `own` (the answer to 12): CC 3.4.13 Q5: "A person a row on record places in a minor band takes part
    in a public room only through a guardian's seat ... The minor's own key is never on a public room's roster ... The minor's own acceptance
    never counts at a public room's door." A person with no row takes no seat: their own node signs no acceptance of a public room's seat until
    an `adult` entry is on record, and their own declaration is enough for that. True: this node may sign the acceptance."""
    if "public_minor_seat" in MUT: return True
    b = band_of(S, _person(S, own, at_row), assessors, at_row)
    if "public_none_ok" in MUT and b == NONE: return True
    if "public_self_adult_unread" in MUT and assured_level(S, own, assessors, at_row) == "self": return False
    return b == "adult"


def public_speech_ok(S, minor, signer, assessors=(), at_row=None, band=OWN):
    """Asked on the minor's own node (`band=OWN`), or on another node with the band it is given. What the minor says in a public room is "a row
    the guardian's key signs, and the guardian answers for it": the signer is a live guardian of the minor, read by the statements of the
    bindings. The guardian's own seat is its own node's (`public_seat_ok`), and is not read here. With several guardians, whose word a guardian
    needs is open (AGE_BANDS.md section 6): the model takes any one live guardian."""
    if "public_any_signer" in MUT: return True
    return signer in guardians_of(S, minor, assessors, at_row, band)


def served_row_ok(row, minor):
    """Asked on any node: reads no age entry. "A row the room serves MUST NOT name the minor's key or carry the minor's age band." `row`: its
    fields (`signer`, `names_keys`, `band`)."""
    if "serves_minor" in MUT: return True
    return minor not in tuple(row.get("names_keys", ())) and row.get("signer") != minor and "band" not in row


# ---- the gate on adult content --------------------------------------------------------------------------
def gate_open(S, reader, content_class, required="provider", assessors=(), at_row=None):
    """Asked on the reader's own node: CC 3.4.11 "The protective gate": "`general`-class content is visible to everyone"; "`adult`-class content is
    visible ONLY to a viewer whose band is `adult`. The band opens this gate only at a verified level, `provider` or `government`." A minor band,
    declined, unknown and absent are all blocked. A person's own `adult` opens no gate that asks a verified level (the ruling of 2026-12-11).
    `required`: the level the content's rating asks (CC 4.4.x age_gate). Answers yes or no and tells no band."""
    if content_class == "general": return "general_blocked" not in MUT
    if content_class != "adult": return False
    b = band_of(S, reader, assessors, at_row)
    if "gate_none_opens" in MUT and b == NONE: return True
    if "gate_minor_opens" in MUT and b in MINOR: return True
    if "gate_self_adult_opens" in MUT and b == "adult": return True
    if b != "adult": return False
    if "gate_level_unread" in MUT: return True
    return LEVEL.get(assured_level(S, reader, assessors, at_row), 0) >= LEVEL[required]


# ---- the bar on a duty seat, and what counts ----------------------------------------------------------------
def bars_duty_seat(S, own, assessors=(), at_row=None):
    """Asked on `own`'s own node (the answer to 11): CC 3.2, "A minor is a ward": the node bars a duty seat for its own person where (1) "it holds a
    `minor`-band age row about that person, assured or `age_self_declared`, live or retracted" (a replaced entry too: the answer to 4), and (2)
    "it holds no assured `adult` age row about that person". Only an assured `adult` entry that stands lifts the bar (one that was retracted
    or replaced does not), and "a self-declared `adult` lifts nothing". The bar also holds while the person's band reads minor."""
    P = _past(S, at_row)
    if "bar_unread" in MUT: return False
    if placed_minor(S, own, assessors, at_row) and "bar_now_unread" not in MUT: return True
    minors = [r for r in P if r["kind"] == "age" and r["subject"] == own and r["band"] in MINOR and _counts(S, r, assessors, at_row)]
    if "bar_live_only" in MUT: minors = [r for r in minors if not _retracted(S, r, at_row, FOREVER)]
    held = _held_rows(S, own, assessors, at_row, FOREVER)
    cur = _current(S, held, at_row)
    # (an assured `adult` entry that its signer replaced is read from `cur`, which does not hold it. No planted break of its own: the entry that replaced it is that
    # signer's newest, so either it is `adult` and lifts the bar itself, or it is a minor band and the bar holds by it, whichever of the two lists is read)
    adults = [r for r in cur if r["band"] == "adult" and r["level"] != "self"]
    if "bar_retracted_adult_lifts" in MUT:
        adults += [r for r in P if r["kind"] == "age" and r["subject"] == own and r["band"] == "adult" and r["level"] != "self" and _counts(S, r, assessors, at_row)]
    if "bar_self_adult_lifts" in MUT:
        adults += [r for r in P if r["kind"] == "age" and r["subject"] == own and r["band"] == "adult" and r["level"] == "self"]
    return bool(minors) and not adults


def acceptance_takes_seat(r, how):
    """Asked on any node: reads the member in the row and no age entry (the steward's decision on minors 1, and the Constitution session's answer
    of 2027-01-01). `how`: "conferral" or "election" (an acceptance of a conferred or elected duty seat), "founding" (a founding record), or "other".
    Whoever accepts a conferred or elected duty seat states that they are an adult: one member of the acceptance, and no band. An acceptance
    without it takes no seat. A founding record is no acceptance and states nothing. The member is `adult_stated` here, a stand-in: its
    name, and the refusal's, come with the 1.0-rc26 text. A count reads the member in the row, so no count reads an age row."""
    if how in ("conferral", "election"):
        if "acceptance_unstated_takes" in MUT: return True
        return r.get("adult_stated") is True
    if how == "founding" and "founding_needs_statement" in MUT: return r.get("adult_stated") is True
    return True


def duty_seat_counts(S, key, duty, room, assessors=(), at_row=None):
    """Asked on any node: a duty seat counts as the seat model says it does, and the person's band is read by nothing in a count or a lock (CC 3.2:
    "No count and no lock reads an age row"; CC 4.5.13: "the seat counts on every node until the members recall it"). The answer is
    seat.Seats.stands."""
    if "count_reads_age" in MUT and placed_minor(S, _person(S, key, at_row), assessors, at_row): return False
    rows = _past(S, at_row)
    return bool(ST.Seats(CK.State(rows, {r["id"]: True for r in rows})).stands(key, duty, room))


# ---- whose node each function is asked on (read by check_age.py) ----------------------------------------------------------
# function -> the parameter that names the one person whose entries it may read (None: it reads no age entry at all). An age entry is read
# only through band_of, placed_minor, assured_level, _held_rows, _current and bars_duty_seat, and only with that parameter.
NODE = {
    "band_of": "own", "placed_minor": "own", "assured_level": "own", "owner_qualifies": None, "owner_qualifies_own": "owner",
    "announce_ok": "carried", "must_withdraw": "carried", "guardian_admitted": None, "guardian_states_adult": "own",
    "guardians_of": "ward", "guardianship_counts": "ward", "guardian_required": "own", "may_operate": "own", "order_admitted": "ward",
    "contested": "ward", "power_admitted": "ward", "cosigned": "ward", "protective_ok": "ward", "public_seat_ok": "own",
    "public_speech_ok": "minor", "served_row_ok": None, "gate_open": "reader", "bars_duty_seat": "own", "acceptance_takes_seat": None,
    "duty_seat_counts": None, "reading": None, "_binding_stands": "ward", "_ordered": "ward", "_order_band": "ward", "_cosigners": "ward",
}
READERS = ("band_of", "placed_minor", "assured_level", "_held_rows", "bars_duty_seat")
