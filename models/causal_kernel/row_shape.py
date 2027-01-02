"""
row_shape.py: the shape of one row of a family, read from the row alone (CC 2.6.6.1, CC 3.3.3, CC 3.4.5, CC 2.4.1.2,
CC 2.6.1.4). The Rust twin is `signers::{location_door, score_door, ownership_door}`. The rules page is ROW_SHAPE.md.

Every door answers ("ok",) or ("refuse", name). A name is the crate's own unless `text_token(name)` gives the text's.
    location_door(cell_id, stated, author, iss, sub)
    score_door(family, is_score, signers, subjects, cites_grant)
    ownership_door(family, row_type, purpose, dimension, cohort_scope)

Planted breaks (MUT), each must change a case of check_row_shape.py:
    hex_unchecked            a cell_id that is not 15 lower-case hexadecimal characters reads as a cell
    stated_absent_passes     a missing cell_resolution passes
    bound_nine               the bound is 9, not 7
    bound_unread             a resolution above 7 passes
    decode_unread            a cell_id that is no H3 cell passes
    mismatch_unread          a cell_resolution that is not the cell's own passes
    author_unread            the author is not compared with the subject
    iss_unread               the attester is not compared with the subject
    subject_absent_passes    a row that names no attester, author or subject passes
    self_score_unread        a signer that scores itself passes
    no_grant_passes          a capacity score naming no grant passes
    score_all_families       the grant and the anti-self rules read every family
    assurance_is_capacity    capacity_assurance rows are read as capacity rows
    withdraws_read           a row that is no score is read (a withdrawal of a score)
    type_unread              a row type the ownership verbs do not allow passes
    purpose_outside_unread   owner_binding outside the ownership family passes
    purpose_inside_unread    a delegates_to of the ownership family with another purpose passes
    grant_scope_absent       a root grant with no cohort_scope passes
    grant_scope_any          a root grant at a scope other than federation passes
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402
import location as L  # noqa: E402

MUT = set()
BOUND = 7
OWNERSHIP = "ownership:{relation}:{target_kind}:{version}"
# the family model's verbs cell for the ownership family is authorize, replace, withdraw; each is a row type (CC 2.4)
OWNERSHIP_ROW_TYPES = ("delegates_to", "supersedes", "withdraws")
GRANT_DIMENSION = "trust:confers:v1"
OWNER_BINDING = "owner_binding"
TEXT_TOKENS = {"location_resolution_above_bound": "hard_case:location_proof_resolution_violation"}


def text_token(name):
    return TEXT_TOKENS.get(name)


def refuse(name):
    return ("refuse", name)


OK = ("ok",)


def location_door(cell_id, stated, author, iss, sub):
    """A `location_proof:v1` row: `cell_id` 15 lower-case hex characters; `stated`, the payload's cell_resolution (int or None);
    author, iss and sub the three names on the row (None where absent). CC 3.3.3 "The row", CC 2.6.6.1, CC 4.5.9."""
    hexed = isinstance(cell_id, str) and re.fullmatch(r"[0-9a-f]{15}", cell_id) is not None
    if not hexed and "hex_unchecked" not in MUT:
        return refuse("location_cell_malformed")
    if stated is None and "stated_absent_passes" not in MUT:
        return refuse("location_resolution_absent")
    bound = 9 if "bound_nine" in MUT else BOUND
    if stated is not None and stated > bound and "bound_unread" not in MUT:
        return refuse("location_resolution_above_bound")
    try:
        decoded = L.resolution(int(cell_id, 16))
    except (ValueError, TypeError):
        decoded = None
    if decoded is None and "decode_unread" not in MUT:
        return refuse("location_cell_malformed")
    if decoded is not None and stated is not None and decoded != stated and "mismatch_unread" not in MUT:
        return refuse("location_resolution_mismatch")
    if sub is None and "subject_absent_passes" not in MUT:
        return refuse("location_not_subjects_own")
    if iss != sub and "iss_unread" not in MUT:
        return refuse("location_not_subjects_own")
    if author != sub and "author_unread" not in MUT:
        return refuse("location_not_subjects_own")
    return OK


def _is_capacity(family):
    pat = AU.family_of(family) if family is not None else None
    if "assurance_is_capacity" in MUT and pat not in (None, AU.AMBIGUOUS) and pat.startswith("capacity_assurance:"):
        return True
    return pat not in (None, AU.AMBIGUOUS) and pat.startswith("capacity:")


def score_door(family, is_score, signers, subjects, cites_grant):
    """A score row of a `capacity:*` family (CC 3.4.5): the signer is none of the subjects; the row names a grant in
    refs.also.cites. A row of another family, or one that is no score, is no concern of this door."""
    applies = "score_all_families" in MUT or _is_capacity(family)
    if not is_score and "withdraws_read" not in MUT:
        applies = False
    if not applies:
        return OK
    if any(s in signers for s in subjects) and "self_score_unread" not in MUT:
        return refuse("score_self")
    if not cites_grant and "no_grant_passes" not in MUT:
        return refuse("score_no_grant_named")
    return OK


def ownership_door(family, row_type, purpose, dimension, cohort_scope):
    """CC 2.4.1.2, CC 2.6.1.4 (the owner-binding and the grant), CC 3.4.5 (`ownership:*`)."""
    pat = AU.family_of(family) if family is not None else None
    inside = pat == OWNERSHIP
    if inside and row_type not in OWNERSHIP_ROW_TYPES and "type_unread" not in MUT:
        return refuse("ownership_row_type_not_allowed")
    if purpose == OWNER_BINDING and not inside and "purpose_outside_unread" not in MUT:
        return refuse("owner_binding_outside_family")
    if inside and row_type == "delegates_to" and purpose != OWNER_BINDING and "purpose_inside_unread" not in MUT:
        return refuse("ownership_purpose_not_owner_binding")
    if dimension == GRANT_DIMENSION:
        if cohort_scope is None and "grant_scope_absent" not in MUT:
            return refuse("grant_unplaced")
        if cohort_scope is not None and cohort_scope != "federation" and "grant_scope_any" not in MUT:
            return refuse("grant_not_federation")
    return OK
