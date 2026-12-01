"""
signers.py: who may sign a row of a family (CC 3.1, the family model's `signer_rule` column, derived into
data/family_placement.json by tools/family_placement.py); the Rust twin is `signers::may_sign` and `signers::reads`.

A family's cell is {"who": [word, ...], "via": None | the `delegates_to` arguments, "not_subject": bool}, or None where
the model's cell is prose, a gap, or holds a word, `via` or condition outside the vocabulary: undecided, never admitted.
The words (a word is ["seat_role", duty] or [name]):
    self              the row is about no other party: subject is None, or the signer is the subject
    owner_of_subject  the signer is the subject's owner (the caller's reading, `owner`)
    seat_role(duty)   the signer holds the seat for the duty (`facts["seat"]`, a set of duties)
    roster_member(at) the signer is on the roster at the row's head (`facts["roster"]`)
    minter            the signer minted the content or stream (`facts["minter"]`)
    steward           the signer is the trust root's steward (`facts["steward"]`)
    any_registered    the signer is a registered key (`facts["registered"]`)
A list of words is any of them. `via` delegates_to(args) also admits where `facts["delegated"]` (a set of argument
strings) holds the args; none admits no delegate. `not_subject` refuses a signer that is the subject, a delegate too.

may_sign(family, signer, subject, owner, facts, cells=None) -> one of
    "admitted"
    "refused family_unknown"      no pattern matches, or two tie (audience.family_of, the one matcher)
    "refused signer_is_subject"   the cell has not_subject and the signer is the subject
    "refused not_the_signer"      no word admits and no delegation does
    "undecided <pattern>"         the cell is not one the kernel reads
`cells` is a table of cells by pattern (default: the pinned one), as blind.py's.

Planted breaks (MUT), each must change a case of check_signers.py:
    self_unread, owner_unread, seat_unread, roster_unread, minter_unread, steward_unread, registered_unread
                      that word never admits
    delegate_unread   a delegate never admits
    delegate_any      `via` none admits a delegate too
    not_subject_unread  the not_subject condition is not read
    any_of_all        a list of words needs every word, not any
    undecided_admits  an undecided cell admits
    unknown_admits    a family no pattern matches is admitted
    seat_any_duty     a seat for any duty admits for every duty
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import audience as AU  # noqa: E402

MUT = set()
CELLS = {f["family"]: f.get("signer") for f in AU.TABLE["families"]}


def _word(w, signer, subject, owner, facts):
    k = w[0]
    if k == "self":
        return "self_unread" not in MUT and (subject is None or subject == signer)
    if k == "owner_of_subject":
        return "owner_unread" not in MUT and owner is not None and owner == signer
    if k == "seat_role":
        if "seat_unread" in MUT:
            return False
        return bool(facts.get("seat")) if "seat_any_duty" in MUT else w[1] in facts.get("seat", ())
    if k == "roster_member(at)":
        return "roster_unread" not in MUT and bool(facts.get("roster"))
    if k == "minter":
        return "minter_unread" not in MUT and bool(facts.get("minter"))
    if k == "steward":
        return "steward_unread" not in MUT and bool(facts.get("steward"))
    if k == "any_registered":
        return "registered_unread" not in MUT and bool(facts.get("registered"))
    raise ValueError(k)


def reads(pattern, cell, signer, subject, owner, facts):
    if cell is None:
        return "admitted" if "undecided_admits" in MUT else "undecided %s" % pattern
    if cell["not_subject"] and subject == signer and "not_subject_unread" not in MUT:
        return "refused signer_is_subject"
    ws = [_word(w, signer, subject, owner, facts) for w in cell["who"]]
    direct = all(ws) if "any_of_all" in MUT else any(ws)
    delegated = False
    if "delegate_unread" not in MUT:
        if cell["via"] is not None:
            delegated = cell["via"] in facts.get("delegated", ())
        elif "delegate_any" in MUT:
            delegated = bool(facts.get("delegated"))
    return "admitted" if direct or delegated else "refused not_the_signer"


def may_sign(family, signer, subject, owner, facts, cells=None):
    pat = AU.family_of(family)
    if pat is None or pat == AU.AMBIGUOUS:
        return "admitted" if "unknown_admits" in MUT else "refused family_unknown"
    return reads(pat, (CELLS if cells is None else cells)[pat], signer, subject, owner, facts)
