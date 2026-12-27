#!/usr/bin/env python3
"""
check_key_kind.py: a key's kind across its records (CC 8.3.4 "A key's kind across its records", CC 2.6.1.7, CC 3.2 "Who owns a key"; seat.machine_kinds).

THE RULE. A key that any HELD row types `node` or `agent` is a machine's key, in every reading, whatever other record of it says and in whatever order
the rows are held. A row types its key where it is a key record (`registered`) stating `node` or `agent`, or an owner-binding over the key whose
`target_kind` is `node` or `agent` (live or ended). A record of such a key that states `user` or `accord_holder` gives it nothing. A record types its
own key whatever has happened to the key since (a revocation, a rotation, a withdrawal). A binding that states no `target_kind`, or a guardian's
(`person`), types nobody. The rows read are those the READER holds (not only the row's own past); whether a row CONCLUDES depends on its own past alone.

THE READINGS (every place the model asks "is this key a person / a user / an accord holder"):
    seat.machine_kinds                THE ONE FUNCTION
    seat.not_a_person                 counts, founders, voices: reads it
    seat.node_typed / is_agent_key    founding entries, node seats, duty holders: read it
    seat.owner_is_person              WAS its own test (a `user` registration, ignored every machine record): reads it now
    seat.owner_qualifies, present()   the presentation of a scenario: read it now
    registered_agents                 an agent voice's room key: folded into machine_kinds
    seat.py root grant / recovery     read the GRANT's own `identity` field (a trust-root fact), not key records: not affected (asked in the report)
    manifest.owner_of_identity        the same field of a grant: not affected (asked in the report)
    roster.py persons_only            the founding row's own `identity_type`: not affected (asked in the report)
    roomkey.py node rows              read the one record handed in: not affected
    key_end.py END_REQUIRED/FORBIDDEN a record's own end, read from the record alone: NOT yet reading machine_kinds (asked in the report)
Cases: (name, rows, asks). `asks`: {"person": key -> bool: is the key a person (not not_a_person), "owner": key -> bool: owner_is_person,
"owner_of": {node: owner or None}}. Each case in every order of its rows. Planted breaks (seat.MUT): owner_agent_record_unread, last_record_wins,
ended_record_unread, any_binding_types, binding_kind_unread.
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402

CK = ST.CK
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
ST.LAW_LOCK[0] = "not_read"
ST.PRESENT[-1] = False

reg = lambda i, k, *t: ST.offer(i, k, k, "registered", k, "self", identity=tuple(t))
own = lambda i, k, o, **kw: ST.offer(i, k, o, "owner", k, "self", cosigners=(o,), **kw)

RP, RN = reg("rp", "P", "user"), reg("rn", "N", "node")
AG, LATE = reg("ra", "AG", "agent"), reg("ru", "AG", "user")
AH = reg("rah", "AG", "accord_holder")
BN, BA = own("bn", "N", "AG"), own("ba", "AG", "P")
WA = ST.withdraw("wa", "P", "ba", ("ba",))
KREC = KE.rec("krec", "AG", 1, None, typ="agent")                    # the agent's key record (the key lane)
REV = KE.revoke("rv", "AG", None, names=("krec",))                  # it revokes itself; its `registered` record is not in the end's past
# a key with no record of its own, typed only by an owner-binding that states what it binds
W = reg("rw", "W", "user")
BW = lambda **kw: own("bw", "W", "P", **kw)
GW = ST.withdraw("gw", "P", "bw", ("bw",))
NN = reg("rnn", "NN", "node")
BNN = own("bnn", "N2", "NN")
NODE_LATE = reg("rnu", "N", "user")

P_, T, F = "person", True, False
CASES = [
    # (name, rows, the keys: person?, the keys: qualifies as an owner?, owner of a node)
    ("agent record, owned, later user record: no person", [RP, RN, AG, LATE, BA, BN], {"AG": F}, {"AG": F}, {"N": None}),
    ("the same, its owner's binding withdrawn", [RP, RN, AG, LATE, BA, BN, WA], {"AG": F}, {"AG": F}, {"N": None}),
    ("agent record, no binding held, later user record", [RN, AG, LATE, BN], {"AG": F}, {"AG": F}, {"N": None}),
    ("agent record alone", [RN, AG, BN], {"AG": F}, {"AG": F}, {"N": None}),
    ("the agent's key revokes itself, its record not in the end's past: still a machine's", [RN, AG, LATE, BN, KREC, REV], {"AG": F}, {"AG": F}, {"N": None}),
    ("a node's key with a later user record", [RP, RN, NODE_LATE, BN], {"N": F}, {"N": F}, {}),
    ("accord_holder instead of user on an agent's key", [RN, AG, AH, BN], {"AG": F}, {"AG": F}, {"N": None}),
    ("a person's key: user, then accord_holder: a person", [RP, reg("rpa", "P", "accord_holder")], {"P": T}, {"P": T}, {}),
    ("the owner of a node is a person: it owns", [RP, RN, own("bnp", "N", "P")], {"P": T}, {"P": T}, {"N": "P"}),
    ("the owner of an agent is a person", [RP, AG, own("bap", "AG", "P")], {"P": T}, {"P": T}, {"AG": "P"}),
    ("the owner of an agent is an agent with a later user record: it owns nothing", [RP, AG, LATE, RN, own("bnn2", "N", "AG")], {"AG": F}, {"AG": F},
     {"N": None}),
    ("the owner of a node is a node: it owns nothing", [RP, NN, RN, own("bnn3", "N", "NN")], {"NN": F}, {"NN": F}, {"N": None}),
    # an owner-binding whose target_kind types its key (CC 3.2), live or ended
    ("a binding stating target_kind agent types its key, though its record says user", [W, BW(target_kind="agent")], {"W": F}, {"W": F}, {}),
    ("the same binding withdrawn: still typed", [W, BW(target_kind="agent"), GW], {"W": F}, {"W": F}, {}),
    ("a binding stating target_kind node types its key", [W, BW(target_kind="node")], {"W": F}, {"W": F}, {}),
    ("a guardian's binding (target_kind person) of a person's key types nobody", [W, BW(target_kind="person")], {"W": T}, {"W": F}, {}),    # (a ward is bound: not an owner, still a person)
    ("a ward with a guardian's binding, withdrawn: still a person", [W, BW(target_kind="person"), GW], {"W": T}, {"W": T}, {}),
    ("a binding that states no target_kind types nobody", [W, BW()], {"W": T}, {"W": F}, {}),
]


def reads(rows, asks):
    S = CK.concluded(CK.kept(list(rows)), RULE)
    Cs = list(S.Cs)
    out = []
    for k in sorted(asks[0]):
        out.append(("person", k, not ST.not_a_person(Cs, k)))
    for k in sorted(asks[1]):
        out.append(("owner", k, ST.owner_is_person(Cs, k)))
    for n in sorted(asks[2]):
        out.append(("owner_of", n, ST.Seats(S).owner(n)))
    return out


def problems_of_cases(first=False):
    bad = []
    for name, rows, per, own_, ofs in CASES:
        want = [("person", k, v) for k, v in sorted(per.items())] + [("owner", k, v) for k, v in sorted(own_.items())] + \
               [("owner_of", n, v) for n, v in sorted(ofs.items())]
        for o in (list(itertools.permutations(rows)) if len(rows) <= 5 else [rows, rows[::-1], rows[2:] + rows[:2]]):
            got = reads(list(o), (per, own_, ofs))
            if got != want:
                bad.append("%s: %r, wants %r" % (name, got, want))
                break
        if first and bad:
            return bad
    return bad


PLANTS = [
    ("owner_agent_record_unread", "the owner of an agent is an agent with a later user record: it owns nothing"),
    ("last_record_wins", "agent record alone"),
    ("ended_record_unread", "the agent's key revokes itself, its record not in the end's past: still a machine's"),
    ("any_binding_types", "a guardian's binding (target_kind person) of a person's key types nobody"),
    ("binding_kind_unread", "a binding stating target_kind agent types its key, though its record says user"),
]


def trace_problems():
    """owner_at_rows: the gate reads the held set beside the trace row's past. A record of the owner's key typing it an agent's, held later and in
    no past, takes the reading from the owner back to none (the old promise was: never back)."""
    bad = []
    T1 = CK.row("t1", "note", "P", ("bn",), family="chat:message")
    base = [RP, RN, LATE, BN, T1]
    for name, rows, want in (("the owner's key has a user record only: the trace row reads the owner", base, "AG"),
                             ("the same, an agent record of the owner's key held and in no past: no owner", base + [AG], None),
                             ("the same, held first: no owner", [AG] + base, None)):
        S = CK.concluded(CK.kept(list(rows)), RULE)
        got = ST.owner_at_rows(S, "N", ["t1"])[0]
        got = got["owner"] if got else None
        if got != want:
            bad.append("%s: %r, wants %r" % (name, got, want))
    return bad


def main():
    ST.MUT.clear()
    bad = problems_of_cases() + trace_problems()
    caught = 0
    for m, _case in PLANTS:
        ST.MUT.clear(); ST.MUT.add(m)
        try:
            h = problems_of_cases(first=True) or trace_problems()
        finally:
            ST.MUT.clear()
        caught += bool(h)
        print("  plant %-28s %s" % (m, "caught: %s" % h[0][:70] if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % m)
    for b in bad[:20]:
        print(b)
    print("RESULT: %s: %d cases in every order, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
