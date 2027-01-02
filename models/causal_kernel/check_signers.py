#!/usr/bin/env python3
"""
check_signers.py: who may sign a row of a family (signers.py; rust `signers::may_sign`, `signers::reads`; CC 3.1).

The cases: every word the pinned family model's signer_rule column uses (self, owner_of_subject, seat_role, roster_member,
steward, any_registered, and minter, which the model has only in an undecided cell) on a synthetic cell, signer who
holds it and signer who does not; `via` delegates_to and none; the not_subject condition; a list of words as any-of; an
undecided cell and a family no pattern matches; and real families of the pinned table. And the planted breaks of signers.py.
`fixture()` is the case table for the crate (tools/kernel_fixtures.py writes tests/fixtures/signers.json).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import signers as SG  # noqa: E402


def cell(*who, via=None, ns=False):
    return {"who": [list(w) for w in who], "via": via, "not_subject": ns}


NOF = {}
# (name, family, cell, signer, subject, owner, facts, want); a cell is used where family is None
CASES = [
    ("self: no subject", None, cell(("self",)), "A", None, None, NOF, "admitted"),
    ("self: the signer is the subject", None, cell(("self",)), "A", "A", None, NOF, "admitted"),
    ("self: the row is about another", None, cell(("self",)), "A", "B", None, NOF, "refused not_the_signer"),
    ("owner_of_subject: the owner", None, cell(("owner_of_subject",)), "O", "B", "O", NOF, "admitted"),
    ("owner_of_subject: not the owner", None, cell(("owner_of_subject",)), "A", "B", "O", NOF, "refused not_the_signer"),
    ("owner_of_subject: no owner held", None, cell(("owner_of_subject",)), "A", "B", None, NOF, "refused not_the_signer"),
    ("seat_role: holds the duty", None, cell(("seat_role", "moderate")), "A", None, None, {"seat": {"moderate"}}, "admitted"),
    ("seat_role: another duty", None, cell(("seat_role", "moderate")), "A", None, None, {"seat": {"slash"}}, "refused not_the_signer"),
    ("seat_role: no seat", None, cell(("seat_role", "moderate")), "A", None, None, NOF, "refused not_the_signer"),
    ("roster_member: on the roster", None, cell(("roster_member(at)",)), "A", None, None, {"roster": True}, "admitted"),
    ("roster_member: off it", None, cell(("roster_member(at)",)), "A", None, None, NOF, "refused not_the_signer"),
    ("minter: the minter", None, cell(("minter",)), "A", None, None, {"minter": True}, "admitted"),
    ("minter: not", None, cell(("minter",)), "A", None, None, NOF, "refused not_the_signer"),
    ("steward: the steward", None, cell(("steward",)), "A", None, None, {"steward": True}, "admitted"),
    ("steward: not", None, cell(("steward",)), "A", None, None, NOF, "refused not_the_signer"),
    ("any_registered: registered", None, cell(("any_registered",)), "A", None, None, {"registered": True}, "admitted"),
    ("any_registered: not", None, cell(("any_registered",)), "A", None, None, NOF, "refused not_the_signer"),
    ("a list is any of its words: the second", None, cell(("self",), ("owner_of_subject",)), "O", "B", "O", NOF, "admitted"),
    ("a list is any of its words: the first", None, cell(("self",), ("owner_of_subject",)), "A", "A", "O", NOF, "admitted"),
    ("a list is any of its words: neither", None, cell(("self",), ("owner_of_subject",)), "X", "A", "O", NOF, "refused not_the_signer"),
    ("via delegates_to: a live delegate", None, cell(("steward",), via="resolve"), "D", None, None, {"delegated": {"resolve"}}, "admitted"),
    ("via delegates_to: a delegation for other arguments", None, cell(("steward",), via="resolve"), "D", None, None, {"delegated": {"other"}}, "refused not_the_signer"),
    ("via none: a delegation admits nobody", None, cell(("steward",)), "D", None, None, {"delegated": {"resolve"}}, "refused not_the_signer"),
    ("not_subject: the signer is the subject", None, cell(("any_registered",), ns=True), "A", "A", None, {"registered": True}, "refused signer_is_subject"),
    ("not_subject: another subject", None, cell(("any_registered",), ns=True), "A", "B", None, {"registered": True}, "admitted"),
    ("not_subject: a delegate that is the subject", None, cell(("seat_role", "attest"), via="d", ns=True), "A", "A", None, {"delegated": {"d"}}, "refused signer_is_subject"),
    ("an undecided cell admits nobody", None, None, "A", None, None, {"registered": True, "roster": True, "steward": True}, "undecided p"),
    ("a family no pattern matches is refused", "no_such_family_zz", None, "A", None, None, {"registered": True}, "refused family_unknown"),
    # the pinned table
    ("config:{scope}: the node about itself", "config:{scope}", None, "N", "N", "O", NOF, "admitted"),
    ("config:{scope}: the node's owner", "config:{scope}", None, "O", "N", "O", NOF, "admitted"),
    ("config:{scope}: a stranger", "config:{scope}", None, "X", "N", "O", NOF, "refused not_the_signer"),
    ("accord:*: a holder", "accord:lifecycle", None, "H", None, None, {"seat": {"holder"}}, "admitted"),
    ("accord:*: not a holder", "accord:lifecycle", None, "H", None, None, {"registered": True}, "refused not_the_signer"),
    ("group:roster: a member", "group:roster", None, "M", None, None, {"roster": True}, "admitted"),
    ("lawful_order:release: the steward", "lawful_order:release", None, "S", None, None, {"steward": True}, "admitted"),
    ("capacity:{factor}: registered, not about itself", "capacity:composite", None, "A", "B", None, {"registered": True}, "admitted"),
    ("capacity:{factor}: registered, about itself", "capacity:composite", None, "A", "A", None, {"registered": True}, "refused signer_is_subject"),
    # CC 3.4.11 (rc26): the delegation is by `assure:age`, held by a person or an institution under a root the reader trusts;
    # before the re-pin the cell named `infra:attest_assurance`, which no delegation of an age assessor carries now
    ("age_assurance: a delegate of an age assessor (assure:age)", "age_assurance:over18:adult:v1", None, "D", "B", None, {"delegated": {"assure:age"}}, "admitted"),
    ("age_assurance: a delegation by the old infra:attest_assurance admits nobody", "age_assurance:over18:adult:v1", None, "D", "B", None, {"delegated": {"infra:attest_assurance"}}, "refused not_the_signer"),
    ("age_assurance: the assessor is the subject", "age_assurance:over18:adult:v1", None, "D", "D", None, {"delegated": {"assure:age"}}, "refused signer_is_subject"),
    # CC 3.4.1 (rc26): no holder signs accord:human_dignity; a row under it is out of role (the cell is undecided, never admitted)
    ("accord:human_dignity: a holder signs nothing under it", "accord:human_dignity", None, "H", None, None, {"seat": {"holder"}, "registered": True}, "undecided accord:human_dignity"),
    # CC 3.3.6 (rc26): an agent's identity: its owner only, beside the key itself; a row a key of the agent authors adds no key
    ("identity:occurrence: the key about itself", "identity:occurrence", None, "K", "K", "O", NOF, "admitted"),
    ("identity:occurrence: the subject's owner", "identity:occurrence", None, "O", "K", "O", NOF, "admitted"),
    ("identity:occurrence: another key", "identity:occurrence", None, "X", "K", "O", {"registered": True}, "refused not_the_signer"),
    # CC 4.2.1 (rc26): mesh_config:{key} is signed by a holder
    ("mesh_config:{key}: a holder", "mesh_config:k", None, "H", None, None, {"seat": {"holder"}}, "admitted"),
    ("mesh_config:{key}: not a holder", "mesh_config:k", None, "X", None, None, {"registered": True}, "refused not_the_signer"),
    ("a family whose cell is prose is undecided", "audit_chain:hash_continuity", None, "A", None, None, {"registered": True}, "undecided audit_chain:hash_continuity"),
    # key:revocation (CC 2.4.1.1, a table cell from v1.0-rc24-pre2). The cell is wider than the rule: that the owner names
    # its binding in refs.head is the seat lane's reading. A refusal here is a row that concludes nothing
    # (key_revocation_no_standing), not one refused at admission.
    ("key:revocation: the key itself", "key:revocation", None, "K", "K", "O", NOF, "admitted"),
    ("key:revocation: the key's owner", "key:revocation", None, "O", "K", "O", NOF, "admitted"),
    ("key:revocation: any other key", "key:revocation", None, "X", "K", "O", {"registered": True, "steward": True, "roster": True}, "refused not_the_signer"),
    ("key:revocation: a key with no owner read, by another", "key:revocation", None, "X", "K", None, {"registered": True}, "refused not_the_signer"),
]
PLANTS = ("self_unread", "owner_unread", "seat_unread", "roster_unread", "minter_unread", "steward_unread",
          "registered_unread", "delegate_unread", "delegate_any", "not_subject_unread", "any_of_all",
          "undecided_admits", "unknown_admits", "seat_any_duty")


def got(c):
    n, fam, ce, signer, subject, owner, facts, want = c
    if fam is None:
        return SG.reads("p", ce, signer, subject, owner, facts)
    return SG.may_sign(fam, signer, subject, owner, facts)


def check(plant=None):
    SG.MUT.clear()
    if plant:
        SG.MUT.add(plant)
    try:
        return ["%s: got %s" % (c[0], got(c)) for c in CASES if got(c) != c[-1]]
    finally:
        SG.MUT.clear()


def fixture():
    def enc(c):
        n, fam, ce, signer, subject, owner, facts, want = c
        f = {k: (sorted(v) if isinstance(v, set) else v) for k, v in facts.items()}
        return {"name": n, "family": fam, "cell": ce, "signer": signer, "subject": subject, "owner": owner,
                "facts": f, "want": got(c)}
    return {"source": "models/causal_kernel/check_signers.py", "cases": [enc(c) for c in CASES]}


def main():
    problems = check()
    caught = 0
    for p in PLANTS:
        hit = check(p)
        caught += bool(hit)
        print("  plant %-20s %s" % (p, "caught by %d" % len(hit) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % p)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES), caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
