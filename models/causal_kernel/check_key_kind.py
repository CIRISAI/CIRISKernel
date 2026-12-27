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
# the cases state their own records: they are read without the presentation, inside this check only (the generator makes other groups after it)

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

VOICE = ST.offer("vf", "V", ("V",), "key", "@", "self", identity=("user",))      # the founding of a voice (its first room key V)
WV = ST.withdraw("wv", "V", "vf", ("vf",))
BNV = own("bnv", "N", "V", names=("vf",))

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
    # a room key owns by its live seat in its voice; the voice's founding states `user` too, and is no registration of a person: once the seat has
    # ended, nothing makes the key an owner
    ("a person's room key with a live seat in its voice owns a node", [RN, VOICE, BNV], {"V": T}, {"V": F}, {"N": "V"}),
    ("the same, its seat ended: the voice's founding is no registration, it owns nothing", [RN, VOICE, WV, dict(BNV, names=("vf", "wv"))],
     {"V": T}, {"V": F}, {"N": None}),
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
    ("typing_signer_unread", "a stranger's agent record over a person's key"),
    ("person_ends_in_past_only", "p1 evicted by an honest eviction that names the agent record (trusted_through): the record stands, the person is a machine's"),
    ("agent_registration_any_signer", "a stranger's agent record over a person's key"),
    ("agent_binding_unread", "an agent known only by its owner-binding is recognised"),
    ("device_types_person", "a device's agent record FOR the person's key (the key the record names): the key is not typed, nor the person"),
    ("person_take_up_unread", "p1 evicted, then signs an agent record that no end has in its past; a row the reader signed has the record in its past and not the end: it stands, the person is a machine's"),
    ("identity_standing_unread", "p1 evicted, then p1 signs an agent record"),
    ("key_standing_read", "p1 evicted, then p1 signs an agent record"),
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


# ---- who signed it; key and identity; the term -----------------------------------------------------------------------------
Q1 = reg("q1", "p1", "user")                                                    # (the person's own record is the genesis founding, below)
G1 = ST.offer("G1", "p1", ("p1",), "self", "@", "self", identity=("user",))     # the genesis of person p1
A1 = ST.offer("a1", "p1", "p1b", "self", "G1", "group", ("G1",), head=("G1",), policy="self_roster_add", counted="self", cosigners=("p1b",))
A2 = ST.offer("a2", "p1", "p1c", "self", "G1", "group", ("a1",), head=("a1",), policy="self_roster_add", counted="self", cosigners=("p1c", "p1b"))
EV = ST.unseat("ev", "p1b", "p1", "self", "G1", "group", ("a2",), head=("a2",), policy="self_roster_evict", counted="self", cosigners=("p1c",))
BP1 = own("bp1", "N", "p1")
AGENT_NAMING_END = reg("rag", "p1", "agent")
AFTER = dict(AGENT_NAMING_END, names=("ev",))                                   # signed by p1 after its eviction
KR = KE.rec("kr1", "p1", 1, None, typ="user")
REVP = KE.revoke("rvp", "p1", None, names=("kr1",))                             # p1 revokes itself
ROT = KE.rec("kr2", "p1c", 1, None, typ="user", names=("kr1",), succ_of="p1", at_old=5)
AFTER_ROT = dict(AGENT_NAMING_END, names=("kr2",))
FOUND_B = ST.found("fb", "p1b", ["p1b"], {"moderate": ("p1b",)})                  # a founding signed by the person's other device


def view(rows, held=(), reader=None):
    S = CK.concluded(CK.kept(list(rows)), RULE)
    Cs = list(S.Cs)
    with ST.holding(held):
        return {"key:p1": bool(ST.machine_kinds(Cs, "p1")), "id:p1": bool(ST.machine_kinds(Cs, "p1", identity=True, reader=reader)),
                "p1b_person": not ST.not_a_person(Cs, "p1b"), "p1c_person": not ST.not_a_person(Cs, "p1c"),
                "owns": ST.owner_is_person(Cs, "p1", reader=reader), "fb_stands": ST.no_person_founder(S.by["fb"], Cs) is False if "fb" in S.by else None}


STR = lambda t, **kw: dict(reg("rs", "p1", t), signer="z", **kw)                # a stranger's record over p1's key
BSTR = dict(BP1, id="bs", signer="z", target_kind="agent")                       # a stranger's binding (target_kind agent) over p1
DEVREC = dict(reg("rdev", "p1", "agent"), signer="p1b", names=("a2",))          # a device of the person (p1b) signs an agent record FOR p1
READER = CK.row("rdr", "note", "R", ("rag",), family="chat:message")           # a row the reader signed: it has the agent record in its past, not the end
READER_D = CK.row("rdr2", "note", "R", (), family="chat:message")
READER_D = dict(READER_D, names=("rdev",))     # a row the reader signed holds the device's record (so it stands against the eviction)
IDCASES = [
    # (name, rows, held, wanted view, the reader)
    ("a device's agent record FOR the person's key (the key the record names), taken up by the reader: the key is not typed, nor the person", [G1, A1, A2, EV, BP1],
     [DEVREC, READER_D], {"key:p1": F, "id:p1": F, "owns": T}, "R"),
    ("a stranger's agent record over a person's key, held: types nobody", [G1], [STR("agent")],
     {"key:p1": F, "id:p1": F}),
    ("a stranger's node record over a person's key, held: types nobody", [G1], [STR("node")], {"key:p1": F, "id:p1": F}),
    ("a stranger's binding stating target_kind agent over a person's key, held: types nobody", [G1], [BSTR], {"key:p1": F, "id:p1": F}),
    ("p1 evicted, then p1 signs an agent record: the KEY is a machine's, the PERSON is not; p1b still votes, the person still owns N, p1b's founding stands",
     [G1, A1, A2, EV, AFTER, BP1, FOUND_B], [], {"key:p1": T, "id:p1": F, "p1b_person": T, "p1c_person": T, "owns": T, "fb_stands": T}),
    ("p1 evicted, then signs an agent record that no end has in its past; a row the reader signed has the record in its past and not the end: it stands, the person is a machine's",
     [G1, A1, A2, EV, AGENT_NAMING_END, READER, BP1], [], {"key:p1": T, "id:p1": T, "owns": F}, "R"),
    ("the same without the reader's row: the record does not stand against the eviction, the person is not a machine's",
     [G1, A1, A2, EV, AGENT_NAMING_END, BP1], [], {"key:p1": T, "id:p1": F, "owns": T}, "R"),
    ("p1 evicted by an honest eviction that names the agent record (trusted_through): the record stands, the person is a machine's",
     [G1, A1, A2, dict(EV, tt=("rag",), names=("a2", "rag")), reg("rag", "p1", "agent"), BP1], [], {"key:p1": T, "id:p1": T, "owns": F}),
    ("the eviction names a later row of p1 that has the agent record in its past: the record stands",
     [G1, A1, A2, dict(EV, tt=("later",), names=("a2", "later")), dict(reg("rag", "p1", "agent")), dict(CK.row("later", "note", "p1", ("rag",), family="chat:message")), BP1],
     [], {"key:p1": T, "id:p1": T, "owns": F}),
    ("an eviction whose window has not landed is no end: the record stands", [G1, A1, A2, dict(EV, cosigners=()), dict(AGENT_NAMING_END, names=("ev",)), BP1], [],
     {"key:p1": T, "id:p1": T, "owns": F}),
    ("an eviction followed by a re-add of the genesis key (the first key is never added back, D9): the eviction still ends it, the record does not stand",
     [G1, A1, A2, EV, ST.offer("a3", "p1b", "p1", "self", "G1", "group", ("ev",), head=("ev",), policy="self_roster_add", counted="self", cosigners=("p1", "p1c")), dict(AGENT_NAMING_END, names=("a3",)), BP1], [],
     {"key:p1": T, "id:p1": F, "owns": T}),
    ("the same, the agent record signed before the eviction and in its past: the person is a machine's", [G1, A1, A2, dict(EV, names=("a2", "rag")), dict(reg("rag", "p1", "agent")), BP1],
     [], {"key:p1": T, "id:p1": T, "owns": F}),
    ("p1 revokes itself, then signs an agent record: the person is not a machine's", [G1, KR, REVP, dict(AGENT_NAMING_END, names=("rvp",)), BP1], [],
     {"key:p1": T, "id:p1": F, "owns": T}),
    ("p1 revokes itself and names its agent record in trusted_through, the record in no end's past: the record stands, the person is a machine's",
     [G1, KR, dict(REVP, tt=("rag",)), reg("rag", "p1", "agent"), BP1], [], {"key:p1": T, "id:p1": T, "owns": F}),
    ("the same, the revocation naming nothing: the record does not stand", [G1, KR, REVP, reg("rag", "p1", "agent"), BP1], [],
     {"key:p1": T, "id:p1": F, "owns": T}),
    ("a rotation p1 to p1c, then p1 states agent: p1c stays a person's", [G1, KR, ROT, AFTER_ROT], [], {"key:p1": T, "id:p1": F, "p1c_person": T}),
]


def id_problems(first=False):
    bad = []
    for name, rows, held, want, *rd in IDCASES:
        for order in (rows, rows[::-1]):
            got = view(order, held, rd[0] if rd else None)
            diff = {k: (got[k], v) for k, v in want.items() if got[k] != v}
            if diff:
                bad.append("%s: %r (got, wanted)" % (name, diff))
                break
        if first and bad:
            break
    return bad


def term_cases():
    """(name, rows, key, {instant: (live, ended)}): CC 8.3.4 "for its term": a record of a machine's key that states user or accord_holder gives it no term."""
    out = []
    for m in ("agent", "node"):
        a = KE.rec("e1", "AG", 1, 10, typ=m)
        for typ in ("user", "accord_holder"):
            u = KE.rec("e2", "AG", 1, None, typ=typ, names=("e1",))
            out.append(("%s record ending at 10, later %s record" % (m, typ), [a, u], "AG", {5: (True, False), 11: (False, True)}))
    out.append(("a person's key: its user record states no end, and it is live", [KE.rec("p1r", "PK", 1, None, typ="user")], "PK", {50: (True, False)}))
    return out


def term_problems():
    bad = []
    for name, rows, k, want in term_cases():
        for order in (rows, rows[::-1]):
            S = KE.state(list(order))
            for now, w in want.items():
                got = (KE.live(S, k, now), KE.ended(S, k, now))
                if got != w:
                    bad.append("%s: (live, ended) at %d %r, wants %r" % (name, now, got, w))
    return bad


def term_fixture(with_refs):
    return [{"name": name, "rows": with_refs(rows, {}), "key": k, "want": [[now, lv, en] for now, (lv, en) in sorted(want.items())]}
            for name, rows, k, want in term_cases()]


def term_plant():
    KE.MUT.add("machine_user_record_counts")
    try:
        return term_problems()
    finally:
        KE.MUT.discard("machine_user_record_counts")


def fixture(with_refs):
    """The cases for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/key_kind.json): each case its rows, the rows the reader holds
    beside them (`held`), and probes: ask `key` (is the key a machine's: seat.machine_kinds, the key ask), `person` (the person it names, with the
    reader's key where one is given) or `owner_of` (the live owner of a node), with the model's answer."""
    out = []
    for name, rows, per, own_, ofs in CASES:
        refs = {}
        probes = [{"ask": "key", "key": k, "reader": None, "want": not v} for k, v in sorted(per.items())]
        probes += [{"ask": "owner_of", "key": n, "reader": None, "want": v} for n, v in sorted(ofs.items())]
        out.append({"name": name, "rows": with_refs(rows, refs), "held": [], "refs": refs, "probes": probes})
    for name, rows, held, want, *rd in IDCASES:
        refs = {}
        S = CK.concluded(CK.kept(list(rows)), RULE)
        probes = []
        if rd:                                  # a reader's take-up is read by a host only (the crate's owner readings pass none): not replayed
            continue
        for k in ("p1", "p1b", "p1c"):
            with ST.holding(held):
                probes.append({"ask": "key", "key": k, "reader": None, "want": bool(ST.machine_kinds(list(S.Cs), k))})
        with ST.holding(held):
            probes.append({"ask": "person", "key": "p1", "reader": rd[0] if rd else None,
                           "want": bool(ST.machine_kinds(list(S.Cs), "p1", identity=True, reader=rd[0] if rd else None))})
        out.append({"name": name, "rows": with_refs(rows, refs), "held": with_refs(list(held), refs), "refs": refs, "probes": probes})
    for name, rows, want, *held in AGENT_CASES:
        refs = {}
        out.append({"name": name, "rows": with_refs(rows, refs), "held": with_refs(list(held[0]) if held else [], refs), "refs": refs,
                    "probes": [{"ask": "agent", "key": k, "reader": None, "want": v} for k, v in sorted(want.items())]})
    return {"source": "models/causal_kernel/check_key_kind.py", "cases": out, "terms": term_fixture(with_refs)}


# ---- the agent recognition reads the same ask (seat.registered_agents, agent_keys_of, agents_at; the consent reading) ----------------------------
AX = own("bax", "AX", "P", target_kind="agent")                                # an agent known only by its owner-binding's target_kind
AXW = ST.withdraw("axw", "P", "bax", ("bax",))
AXN = own("bxn", "AX", "P", target_kind="node")
STR_AG = dict(reg("rsa", "P", "agent"), signer="z")                               # a stranger's agent record over a person's key


AGENT_CASES = [
    ("an agent known only by its owner-binding is recognised", [RP, AX], {"AX": T, "P": F}),
    ("the same, the binding withdrawn: still an agent's key", [RP, AX, AXW], {"AX": T, "P": F}),
    ("a binding stating node is no agent", [RP, AXN], {"AX": F}),
    ("a stranger's agent record over a person's key, held beside the rows", [RP], {"P": F}, [STR_AG]),
    ("a key's own agent record", [RP, AG], {"AG": T}),
    ("a key's own agent record held beside the rows", [RP], {"AG": T, "P": F}, [AG]),
]


def agent_problems(first=False):
    """The one agent recognition (registered_agents, so agent_keys_of, agents_at, the person map and the consent reading) is typed by the key ask:
    an agent known only by its binding (live or ended) is one; a node's binding is not an agent; a stranger's record over a person types nobody."""
    bad = []
    for name, rows, want, *held in AGENT_CASES:
        S = CK.concluded(CK.kept(list(rows)), RULE)
        Cs = list(S.Cs)
        for k, w in want.items():
            with ST.holding(held[0] if held else ()):
                got = (k in ST.registered_agents(Cs), k in ST.agent_keys_of(Cs, ()), k in ST.agents_at(Cs, lambda a, b: False, "none", ()))
            if got != (w, w, w):
                bad.append("%s: %s %r (registered_agents, agent_keys_of, agents_at), wants %r" % (name, k, got, w))
        if first and bad:
            return bad
    return bad


def main():
    ST.MUT.clear()
    bad = problems_of_cases() + trace_problems() + id_problems() + term_problems() + agent_problems()
    caught = 0
    for m, _case in PLANTS:
        ST.MUT.clear(); KE.MUT.clear()
        (KE.MUT if m.startswith("ke:") else ST.MUT).add(m.replace("ke:", ""))
        try:
            h = problems_of_cases(first=True) or trace_problems() or id_problems(first=True) or agent_problems(first=True)
        finally:
            ST.MUT.clear(); KE.MUT.clear()
        caught += bool(h)
        print("  plant %-28s %s" % (m, "caught: %s" % h[0][:70] if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % m)
    h = term_plant()
    caught += bool(h)
    print("  plant %-28s %s" % ("machine_user_record_counts", "caught: %s" % h[0][:70] if h else "NOT CAUGHT"))
    if not h:
        bad.append("plant machine_user_record_counts not caught")
    for b in bad[:20]:
        print(b)
    print("RESULT: %s: %d cases in every order, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES) + len(IDCASES) + 1, caught, len(PLANTS) + 1))
    return 1 if bad else 0


def unpresented(f):
    def g(*a, **k):
        ST.PRESENT.append(False)
        try: return f(*a, **k)
        finally: ST.PRESENT.pop()
    g.__doc__ = f.__doc__
    return g


for _n in ("problems_of_cases", "id_problems", "trace_problems", "fixture", "main"):
    globals()[_n] = unpresented(globals()[_n])


if __name__ == "__main__":
    sys.exit(main())
