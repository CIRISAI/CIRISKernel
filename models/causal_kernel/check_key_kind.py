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
LIST_CASES (0.16.3, KEY_KIND.md 3d and 3e): a machine's key on another key's list is its own key (no voice of the person, none of the person's keys,
in no count of the list), and the key that founded a list is left out of the list's own count only by the founding record or a row of the
change's own past. Read with the presentation (an admission is its proposal and its acceptance). Planted breaks: node_speaks, agent_speaks,
typed_genesis_own, list_founder_typed_out.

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
    ("node_speaks", "a node's key on a person's list"),
    ("agent_speaks", "an agent's key on a person's list"),
    ("typed_genesis_own", "a first key taken off its list, then typed: nobody's key"),
    ("list_founder_typed_out", "a first key taken off its list, then typed: the list stays as it was"),
    ("key_standing_read", "p1 evicted, then p1 signs an agent record"),
    ("voice_standing_unread", "a voice's first room key taken off its list, then typed: no key of the voice"),
    ("name_standing_unread", "a first key off its list, then typed: the person keeps the seat"),
    ("name_ends_beside_unread", "a first key off its list, then typed: the removal is read beside the room's head"),
    ("middle_pass_unread", "two others alone, the vote not naming the removal: not met"),
    ("link_ends_unread", "the third key votes: the removal is read beside the vote in the linked pass"),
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
    for name, rows, held, want in LIST_CASES:
        refs = {}
        got, S = list_view(rows, held, want, state=True)
        out.append({"name": name, "rows": with_refs(S.rows, refs), "held": with_refs(list(held), refs), "refs": refs,
                    "probes": [{"ask": a, "key": k, "reader": None, "want": got[(a, k)]} for a, k in sorted(want)]})
    return {"source": "models/causal_kernel/check_key_kind.py", "cases": out, "terms": term_fixture(with_refs), "names": name_fixture(with_refs)}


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


# ---- a machine's key on another key's list (0.16.3; CC 2.6.1.7: an occurrence "never binds a `node` or `agent` key under an identity whose genesis
# record is `user` or `accord_holder`"). Four persons, each with a list of its own; p1 has a second key. They are the members of a room that
# admits by two thirds of four: three voices. A further key of p1's list signs an admission with p2 and p3.
def ladd(i, roster, k, signers, heads, **kw):
    """A key added to a list by the list's own count, the key signing its own seat (a person's list: scope `self`)."""
    sc = kw.pop("scope", "self")
    return ST.offer(i, signers[0], k, sc, roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add", counted=sc,
                    cosigners=tuple(signers[1:]) + (k,), **kw)


def loff(i, roster, k, signers, heads):
    """A key taken off a person's list by the list's own count."""
    return ST.unseat(i, signers[0], k, "self", roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_evict", counted="self",
                     cosigners=tuple(signers[1:]))


LS = [ST.offer("S%d" % i, "p%d" % i, ("p%d" % i,), "self", "@", "self") for i in (1, 2, 3, 4)]
L1B = ladd("l1b", "S1", "p1b", ("p1",), ("S1",))
# (the room names a moderator, so it is not locked: p2, whose keys no case touches)
ROOM4 = ST.found("gc", "p1", ["p1", "p2", "p3", "p4"], {"moderate": ("p2",)}, cosigners=("p2", "p3", "p4"), names=("l1b", "S2", "S3", "S4"))
LBASE = LS + [L1B, ROOM4]
LK = ladd("lk", "S1", "K", ("p1", "p1b"), ("l1b",))                              # the key K on p1's list, by p1's two keys and K itself
LKR = dict(LK, names=tuple(LK["names"]) + ("rk",))                                # the same, citing K's own record (as a host's row does)
LKB = dict(LK, names=tuple(LK["names"]) + ("bk",))                                # the same, citing the owner-binding that types K
L1C = ladd("l1c", "S1", "p1c", ("p1", "p1b"), ("l1b",))                          # p1's third key
OFF1 = loff("off1", "S1", "p1", ("p1b", "p1c"), ("l1c",))                        # p1's first key taken off the list by the two others
KN, KA, KU = reg("rk", "K", "node"), reg("rk", "K", "agent"), reg("rk", "K", "user")
KB = own("bk", "K", "p1", target_kind="node")                                    # K typed by an owner-binding it cosigned, no record of it
P1A, P1N = reg("r1", "p1", "agent"), reg("r1", "p1", "node")                     # a record of p1's first key, naming nothing
VF = ST.offer("vf2", "V", ("V",), "key", "@", "self", room="gc")                 # a voice in the room, and a further room key of it
VK = ladd("vk", "vf2", "K", ("V",), ("vf2",), scope="key", room="gc")


def again(i):
    """Another FIRST record of p1's key: the same key, naming no earlier record. Every first record of one key is the one head of its list
    (CC 2.4.1.1; D18 of PERSONS_AND_DEVICES.md), whichever of them has the lesser id."""
    return ST.offer(i, "p1", ("p1",), "self", "@", "self")


VK3 = ladd("vk3", "vf2", "K3", ("V", "K"), ("vk",), scope="key", room="gc")          # the voice's third room key
VOFF = ST.unseat("voff", "K", "V", "key", "vf2", "group", ("vk3",), head=("vk3",), policy="self_roster_evict", counted="key",
                 cosigners=("K3",), room="gc")                                        # its first room key taken off by the two others
VA, VN = reg("rv", "V", "agent"), reg("rv", "V", "node")                             # a record of the voice's first room key, naming nothing


def admit(signers, extra=()):
    return ST.offer("az", signers[0], "z", "member", "gc", "group", ("gc",) + tuple(extra), head=("gc",), policy="community_invite",
                    cosigners=tuple(signers[1:]) + ("z",))


LIST_CASES = [
    # (name, rows, the records held beside them, {(ask, key): the answer}); ask `stands`: the row's count is met; `keys`: seat.person_keys
    ("a person's further key signs with two others: three voices, and it is a key of the person",
     LBASE + [KU, LKR, admit(("K", "p2", "p3"), ("lk",))], [], {("stands", "az"): T, ("keys", "p1"): ["K", "p1", "p1b"]}),
    ("a node's key on a person's list, its record in the vote's past: no voice of the person, and no key of theirs",
     LBASE + [KN, LKR, admit(("K", "p2", "p3"), ("lk",))], [], {("stands", "az"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the same, the node's record held beside the rows", LBASE + [LK, admit(("K", "p2", "p3"), ("lk",))], [KN],
     {("stands", "az"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the same key with no record of it held: a person's key", LBASE + [LK, admit(("K", "p2", "p3"), ("lk",))], [],
     {("stands", "az"): T, ("keys", "p1"): ["K", "p1", "p1b"]}),
    ("a key typed a node's by an owner-binding it cosigned, on a person's list: no voice",
     LBASE + [KB, LKB, admit(("K", "p2", "p3"), ("lk",))], [], {("stands", "az"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("an agent's key on a person's list, its record held beside the rows: no voice, no key of theirs",
     LBASE + [LK, admit(("K", "p2", "p3"), ("lk",))], [KA], {("stands", "az"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the person's own second key signs while a node's key is on the list: three voices",
     LBASE + [KN, LKR, admit(("p1b", "p2", "p3"), ("lk",))], [], {("stands", "az"): T}),
    ("the node's key not on the list: no voice", LBASE + [KN, admit(("K", "p2", "p3"), ("rk",))], [], {("stands", "az"): F}),
    # the list's own count: by key, and a machine's key on another key's list is in no count of it
    ("the list's own count: the node's key and one other of three keys add a key: one voice of two, not met",
     LBASE + [KN, LKR, ladd("l1c", "S1", "p1c", ("K", "p1b"), ("lk",))], [], {("stands", "l1c"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the same, the node's record held beside the rows", LBASE + [LK, ladd("l1c", "S1", "p1c", ("K", "p1b"), ("lk",))], [KN],
     {("stands", "l1c"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the list's own count: the person's two keys add a key beside the node's: two of two",
     LBASE + [KN, LKR, ladd("l1c", "S1", "p1c", ("p1", "p1b"), ("lk",))], [], {("stands", "l1c"): T, ("keys", "p1"): ["p1", "p1b", "p1c"]}),
    ("the list's own count with a person's third key in the node's place: two of three",
     LBASE + [KU, LKR, ladd("l1c", "S1", "p1c", ("K", "p1b"), ("lk",))], [], {("stands", "l1c"): T}),
    # a voice's list of room keys
    ("a voice's further room key, a person's: a key of the voice", [VF, KU, VK], [], {("keys", "V"): ["K", "V"]}),
    ("a voice's further room key whose record says node: no key of the voice", [VF, VK], [KN], {("keys", "V"): ["V"]}),
    ("a voice's further room key whose record says agent: no key of the voice", [VF, VK], [KA], {("keys", "V"): ["V"]}),
    # the key that founded a list is counted in its own list whatever it is typed
    ("a first key taken off its list by the two others, with no record of it: the two others are the person's keys, and one of them votes",
     LBASE + [L1C, OFF1, admit(("p1b", "p2", "p3"), ("off1",))], [], {("stands", "off1"): T, ("stands", "az"): T, ("keys", "p1"): ["p1b", "p1c"]}),
    ("the same, and the first key then says it is an agent's (held beside the rows): the list stays as it was, and the first key is nobody's",
     LBASE + [L1C, OFF1, admit(("p1b", "p2", "p3"), ("off1",))], [P1A], {("stands", "l1b"): T, ("stands", "off1"): T, ("keys", "p1"): ["p1b", "p1c"]}),
    ("the same, the first key says it is a node's", LBASE + [L1C, OFF1], [P1N],
     {("stands", "l1b"): T, ("stands", "off1"): T, ("keys", "p1"): ["p1b", "p1c"]}),
    ("the same, the record naming the removal", LBASE + [L1C, OFF1, dict(P1A, names=("off1",))], [],
     {("stands", "off1"): T, ("keys", "p1"): ["p1b", "p1c"]}),
    # ... nor by another first record of itself, whichever of the two records has the lesser id (the list has one head)
    ("a first key taken off its list, then another first record of it with the LESSER id: it stays off, the two others are the person's keys",
     LBASE + [L1C, OFF1, again("A1")], [], {("stands", "off1"): T, ("keys", "p1"): ["p1b", "p1c"]}),
    ("the same, the new record with the greater id", LBASE + [L1C, OFF1, again("Z1")], [],
     {("stands", "off1"): T, ("keys", "p1"): ["p1b", "p1c"]}),
    ("the same, the new record naming the removal", LBASE + [L1C, OFF1, dict(again("A1"), names=("off1",))], [],
     {("stands", "off1"): T, ("keys", "p1"): ["p1b", "p1c"]}),
    ("the first key, off its list, signs an admission that names its new record: no voice", LBASE + [L1C, OFF1, again("A1"),
     admit(("p1", "p2", "p3"), ("off1", "A1"))], [], {("stands", "az"): F, ("keys", "p1"): ["p1b", "p1c"]}),
    ("a person's second key signs it instead: three voices", LBASE + [L1C, OFF1, again("A1"), admit(("p1b", "p2", "p3"), ("off1", "A1"))], [],
     {("stands", "az"): T}),
    ("a voice's first room key taken off by the two others: they are the voice's keys", [VF, KU, VK, VK3, VOFF], [],
     {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    ("the same, then another first record of that room key with the LESSER id: it stays off",
     [VF, KU, VK, VK3, VOFF, ST.offer("va0", "V", ("V",), "key", "@", "self", room="gc")], [], {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    ("the same, the new record with the greater id",
     [VF, KU, VK, VK3, VOFF, ST.offer("vz9", "V", ("V",), "key", "@", "self", room="gc")], [], {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    # ... and a voice's first room key is read as a person's first key is (0.16.4; CC 2.4.1.1: "The founding records of a voice are read the same
    # way within their one room"): off its list, it is no key of the voice again by saying it is a machine's
    ("a voice's first room key taken off by the two others, and it then says it is an agent's (held beside the rows): it stays off",
     [VF, KU, VK, VK3, VOFF], [VA], {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    ("the same, the first room key says it is a node's", [VF, KU, VK, VK3, VOFF], [VN], {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    ("the same, the agent's record among the rows", [VF, KU, VK, VK3, VOFF, VA], [], {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    ("the same, the record naming the removal", [VF, KU, VK, VK3, VOFF, dict(VA, names=("voff",))], [],
     {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    ("a first key still on its list says it is an agent's, in a record held beside the rows: the list holds what it held",
     LBASE + [L1C], [P1A], {("stands", "l1b"): T, ("stands", "l1c"): T, ("keys", "p1"): ["p1", "p1b", "p1c"]}),
    ("a voice's first room key still on its list says it is an agent's, held beside the rows: the list holds what it held",
     [VF, KU, VK, VK3], [VA], {("stands", "vk3"): T, ("keys", "V"): ["K", "K3", "V"]}),
    # ... and is left out of it by a row of the change's own past: an agent's own signature adds no key to the agent
    ("a first key whose own record says agent, the record in the change's past: its signature adds no key to its list",
     [LS[0], P1A, dict(L1B, names=tuple(L1B["names"]) + ("r1",))], [], {("stands", "l1b"): F, ("keys", "p1"): ["p1"]}),
    ("the same for a first key whose own record says node", [LS[0], P1N, dict(L1B, names=tuple(L1B["names"]) + ("r1",))], [],
     {("stands", "l1b"): F, ("keys", "p1"): ["p1"]}),
    ("a list whose founding record says agent: its first key's signature adds no key to it",
     [dict(LS[0], identity=("agent",)), L1B], [], {("stands", "l1b"): F}),
]


# ---- the NAME of a person or a voice in a ROOM (0.16.5; KEY_KIND.md 3g; CC 8.3.4: a record "types the identity the key founded ... only where
# it stands against the key's own ends"). The room of four above: p1 with three keys, the first taken off by the two others; p2 the moderator,
# in the second world with three keys of its own, the first taken off. A record that the removed first key then signs of itself takes nothing
# from the person: not the seat, not the place in a count, not the duty, not the room. `passes`: read as a host reads, with the passes
# (seat.concluded_linked); a row that does not name the removal is read right only so.
A3 = lambda names: admit(("p1b", "p2", "p3"), names)          # the person's second key and two others: three voices of four
A2 = lambda names: admit(("p2", "p3"), names)                  # two others alone: two voices of four, not met
A3C = lambda names: admit(("p1c", "p2", "p3"), names)         # the person's third key, whose place on the list the room's rows do not name
NP = LBASE + [L1C, OFF1]
L2B, L2C = ladd("l2b", "S2", "p2b", ("p2",), ("S2",)), ladd("l2c", "S2", "p2c", ("p2", "p2b"), ("l2b",))
OFF2 = loff("off2", "S2", "p2", ("p2b", "p2c"), ("l2c",))
P2N, P2A = reg("r2", "p2", "node"), reg("r2", "p2", "agent")
NM = LBASE + [L2B, L2C, OFF2]
ONE = [LS[0], L1B, L1C, OFF1]                                                          # p1 alone, three keys, the first taken off
G1 = ST.found("g1", "p1", ["p1"], {"moderate": ("p1",)}, names=("S1",))               # a room p1 founds alone, before the removal
G2 = ST.found("g2", "p1", ["p1", "p2"], {}, cosigners=("p2",), names=("S1", "S2"))    # two persons sign a record that names no duty holder
G3 = ST.found("g3", "p1", ["p1", "p2"], None, cosigners=("p2",), names=("S1", "S2"))  # the older presentation: no map of duty holders at all
GI = ST.offer("gi", "p1", ("p1", "p2"), "founder", "@", "self", cosigners=("p2",), cohort_subkind="infrastructure",
              consensus_protocol="quorum:2/2", names=("S1", "S2"))                    # an infrastructure community that p1 and p2 found
R4 = ["p1", "p2", "p3", "p4"]
NAME_CASES = [
    # (name, rows, the records held beside them, read with the passes, {(ask, key): the answer}); asks: `stands`, `roster` (the room's roster),
    # `holders` (its moderators), `locked` (seat.room_locked), `founders` and `nodes` (the holders of those seats), `reading`
    # (seat.founding_reading of the record over its own past, with the rows of the pass before beside it where the case is read with the passes)
    ("a first key off its list says it is a node's: the person keeps the seat, and their second key votes with two others (three of four)",
     NP + [A3(("off1",))], [P1N], F, {("stands", "az"): T, ("roster", "gc"): R4 + ["z"]}),
    ("the same, two others sign alone: two of four, not met", NP + [A2(("off1",))], [P1N], F, {("stands", "az"): F, ("roster", "gc"): R4}),
    ("a first key off its list says it is an agent's: the person stays in the count, two others alone are two of four",
     NP + [A2(("off1",))], [P1A], F, {("stands", "az"): F, ("roster", "gc"): R4}),
    ("the same, the second key votes with two others", NP + [A3(("off1",))], [P1A], F, {("stands", "az"): T}),
    ("the node's record among the rows and naming the removal, the vote naming both",
     NP + [dict(P1N, names=("off1",)), A3(("off1", "r1"))], [], F, {("stands", "az"): T, ("roster", "gc"): R4 + ["z"]}),
    ("a first key still on its list says it is a node's: the person has no seat", LBASE + [L1C], [P1N], F, {("roster", "gc"): ["p2", "p3", "p4"]}),
    # a vote that does not name the removal: read with the passes
    ("the vote does not name the removal (node): with the passes the second key votes with two others", NP + [A3(())], [P1N], T,
     {("stands", "az"): T, ("roster", "gc"): R4 + ["z"]}),
    ("the same, two others alone: two of four, not met (it concluded in the first pass alone)", NP + [A2(())], [P1N], T,
     {("stands", "az"): F, ("roster", "gc"): R4}),
    ("the vote does not name the removal (agent): two others alone are two of four", NP + [A2(())], [P1A], T, {("stands", "az"): F}),
    ("the third key, whose place the room's rows do not name, votes with two others: the link and the removal are both read beside the vote",
     NP + [A3C(())], [P1N], T, {("stands", "az"): T}),
    ("the removed first key itself signs with two others, the vote naming the removal: it has no voice, in the middle pass too (a pass that read "
     "less of the vote's past than the first one would count it)", NP + [admit(("p1", "p2", "p3"), ("off1",))], [P1N], T,
     {("stands", "az"): F, ("roster", "gc"): R4}),
    # the room's moderator
    ("the moderator's first key off its list says it is a node's: the room stands, it has its moderator and is not locked", NM, [P2N], T,
     {("stands", "gc"): T, ("holders", "gc"): ["p2"], ("roster", "gc"): R4, ("locked", "gc"): F}),
    ("the same, it says it is an agent's", NM, [P2A], T,
     {("stands", "gc"): T, ("holders", "gc"): ["p2"], ("roster", "gc"): R4, ("locked", "gc"): F}),
    ("the same, the agent's record among the rows and naming the removal", NM + [dict(P2A, names=("off2",))], [], T,
     {("stands", "gc"): T, ("holders", "gc"): ["p2"], ("roster", "gc"): R4, ("locked", "gc"): F}),
    # a room that one person founds alone, and the persons who signed a founding record
    ("a room one person founds alone; their first key is then taken off its list and says it is a node's: the room stands, with its founder",
     ONE + [G1], [P1N], T, {("stands", "g1"): T, ("roster", "g1"): ["p1"], ("holders", "g1"): ["p1"], ("locked", "g1"): F}),
    ("the same, it says it is an agent's", ONE + [G1], [P1A], T,
     {("stands", "g1"): T, ("roster", "g1"): ["p1"], ("holders", "g1"): ["p1"], ("locked", "g1"): F}),
    ("the same read in one pass alone: the founding record is read with no removal beside it, and seats nobody (a host reads with the passes)",
     ONE + [G1], [P1N], F, {("stands", "g1"): F, ("roster", "g1"): []}),
    ("a record two persons signed that names no duty holder is refused, also where one signer's removed first key says it is a node's",
     ONE + [LS[1], G2], [P1N], T, {("stands", "g2"): F, ("roster", "g2"): []}),
    ("an older record with no map of duty holders that two persons signed stands with no moderator, also where one signer's removed first key "
     "says it is a node's (seat.founding_reading, the host's reading of the record over its own past)", ONE + [LS[1], G3], [P1N], T,
     {("reading", "g3"): "stands_no_moderator"}),
    # an infrastructure community: a founder is a person, and stays one
    ("an infrastructure community's founder whose first key is taken off its list and then says it is a node's keeps the founder's seat",
     ONE + [LS[1], GI], [P1N], T, {("stands", "gi"): T, ("founders", "gi"): ["p1", "p2"], ("nodes", "gi"): []}),
    ("the same read in one pass", ONE + [LS[1], GI], [P1N], F, {("founders", "gi"): ["p1", "p2"], ("nodes", "gi"): []}),
    ("the moderator's first key still on its list says it is a node's: the founding record seats nobody", LBASE + [L2B, L2C], [P2N], T,
     {("holders", "gc"): [], ("roster", "gc"): []}),
]


def name_view(rows, held, passes, asks, state=False):
    ST.PRESENT.append(True)
    try:
        with ST.holding(held):
            S = ST.concluded_linked(CK.kept(list(rows)), RULE) if passes else CK.concluded(CK.kept(list(rows)), RULE)
            seats = ST.seats_of(list(S.Cs))
            def reading(k):
                own = [q for q in S.Cs if q["id"] == k or q["id"] in S.anc.get(k, ())]
                ST.LINK_ENDS.append(tuple(S.Cs) if passes else ())
                try:
                    return ST.founding_reading(S.by[k], own)[0]
                finally:
                    ST.LINK_ENDS.pop()
            got = {(a, k): (bool(S.C.get(k)) if a == "stands" else sorted(seats.roster(k)) if a == "roster"
                            else ST.room_locked(list(S.Cs), k) if a == "locked" else sorted(seats.holders("founder", k)) if a == "founders"
                            else sorted(seats.holders(ST.NODE, k)) if a == "nodes" else reading(k) if a == "reading"
                            else sorted(seats.holders("moderate", k)))
                   for a, k in asks}
    finally:
        ST.PRESENT.pop()
    return (got, S) if state else got


def name_fixture(with_refs):
    """NAME_CASES for the crate: each case its rows, the records held beside them, `passes` (read as a host reads, with the passes: the first,
    the middle one where seat.ends_take_typing says so, the linked one), and its probes. `without_middle`: the answers of the same probes with
    the middle pass left out, stated where they differ (a host that forgets the middle pass reads those, and is wrong)."""
    out = []
    for name, rows, held, passes, want in NAME_CASES:
        refs = {}
        got, S = name_view(rows, held, passes, want, state=True)
        case = {"name": name, "rows": with_refs(S.rows, refs), "held": with_refs(list(held), refs), "refs": refs, "passes": passes,
                "probes": [{"ask": a, "key": k, "reader": None, "want": got[(a, k)]} for a, k in sorted(want)]}
        if passes:
            ST.MUT.add("middle_pass_unread")
            try:
                two = name_view(rows, held, passes, want)
            finally:
                ST.MUT.discard("middle_pass_unread")
            if two != got:
                case["without_middle"] = [{"ask": a, "key": k, "want": two[(a, k)]} for a, k in sorted(want)]
        out.append(case)
    return out


def name_problems(first=False):
    """The name of a person in a room is typed by what stands: each case in its rows' order, reversed and rotated."""
    bad = []
    for name, rows, held, passes, want in NAME_CASES:
        for order in (rows, rows[::-1], rows[len(rows) // 2:] + rows[:len(rows) // 2]):
            got = name_view(order, held, passes, want)
            diff = {k: (got[k], v) for k, v in want.items() if got[k] != v}
            if diff:
                bad.append("%s: %r (got, wanted)" % (name, diff))
                break
        if first and bad:
            break
    return bad


def list_view(rows, held, asks, state=False):
    """The answers of a list case, read WITH the presentation (an admission is its proposal and its acceptance), whatever the caller reads under."""
    ST.PRESENT.append(True)
    try:
        with ST.holding(held):
            S = CK.concluded(CK.kept(list(rows)), RULE)
            got = {(a, k): (ST.stands(S, k) if a == "stands" else sorted(ST.person_keys(S, k))) for a, k in asks}
    finally:
        ST.PRESENT.pop()
    return (got, S) if state else got


def list_problems(first=False):
    """A machine's key on another key's list is its own: no voice of the person, no key of theirs, and in no count of the list; and the key that
    founded a list is counted in it whatever it is typed. Each case in its rows' order, reversed and rotated."""
    bad = []
    for name, rows, held, want in LIST_CASES:
        for order in (rows, rows[::-1], rows[len(rows) // 2:] + rows[:len(rows) // 2]):
            got = list_view(order, held, want)
            diff = {k: (got[k], v) for k, v in want.items() if got[k] != v}
            if diff:
                bad.append("%s: %r (got, wanted)" % (name, diff))
                break
        if first and bad:
            break
    return bad


def main():
    ST.MUT.clear()
    bad = problems_of_cases() + trace_problems() + id_problems() + term_problems() + agent_problems() + list_problems() + name_problems()
    caught = 0
    for m, _case in PLANTS:
        ST.MUT.clear(); KE.MUT.clear()
        (KE.MUT if m.startswith("ke:") else ST.MUT).add(m.replace("ke:", ""))
        try:
            h = problems_of_cases(first=True) or trace_problems() or id_problems(first=True) or agent_problems(first=True) or list_problems(first=True) \
                or name_problems(first=True)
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
    print("RESULT: %s: %d cases in every order, %d of %d planted breaks caught" % ("ok" if not bad else "%d problems" % len(bad), len(CASES) + len(IDCASES) + len(LIST_CASES) + len(NAME_CASES) + 1, caught, len(PLANTS) + 1))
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
