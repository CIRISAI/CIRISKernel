#!/usr/bin/env python3
"""
check_key_kind.py: a key's kind, by its place (KEY_KIND.md draft 3; the Constitution's reading of 2026-12-30 on CC 8.3.4 "A key's kind across its
records", CC 2.4.1.1, CC 2.6.1.7, CC 3.2 "Who owns a key").

THE RULE. A key is a machine's IN A PLACE where the row that gives it that place is its own word that it is a machine's, or has that word in its
past. A word that the placing row neither is nor has in its past changes nothing there, whenever it is held or named later. No end of a key is
read for its kind, no record that is only held, and every case reads the same in one pass.

Part 1, WORD_CASES: what a key's own word is (seat.word_of).
Part 2, PLACE_CASES: (name, rows, {(ask, key): the answer}). Each case in its rows' order, reversed and rotated, in ONE pass, and again with
    the device links of a first pass (seat.concluded_linked): the answers are the same. The asks: `stands` (the row concluded and, a list's counted
    change, its count is met), `keys` (seat.person_keys), `roster`, `holders` (the moderators), `founders`, `nodes`, `placed` (the members whose
    seat is an agent's place), `locked`, `reading` (seat.founding_reading over the record's own past), `owner` (the owner of a key), `kinds`
    (seat.kinds_at: asked of (row, key)), `agent` (seat.agent_keys: a key with an `agent` word or an `agent` seat anywhere, which a host fills
    the `agent` fact of a withdrawal's target from; it is no seat's kind).
Part 3, the term of a key (key_end.recs; KEY_KIND.md 5h).
Planted breaks: PLANTS (seat.MUT; `ke:` for key_end.MUT).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import key_end as KE  # noqa: E402
import seat as ST  # noqa: E402
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
T, F = True, False

reg = lambda i, k, *t, **kw: dict(ST.offer(i, k, k, "registered", k, "self", identity=tuple(t)), **kw)
own = lambda i, k, o, **kw: ST.offer(i, k, o, "owner", k, "self", cosigners=(o,), **kw)
named = lambda r, *ids: dict(r, names=tuple(r["names"]) + tuple(ids))          # the same row, naming these rows too

# ---- Part 1: a key's own word ----------------------------------------------------------------------------------------------------------------------
WORD_CASES = [
    # (name, the row, (key, kinds) or None)
    ("a key's own record that says agent", reg("r", "K", "agent"), ("K", ["agent"])),
    ("a key's own record that says node", reg("r", "K", "node"), ("K", ["node"])),
    ("a key's own record that says user", reg("r", "K", "user"), None),
    ("a key's own record that says accord_holder", reg("r", "K", "accord_holder"), None),
    ("a record over the key that another key signed", dict(reg("r", "K", "agent"), signer="z"), None),
    ("an owner-binding the key signed whose target_kind is agent", own("b", "K", "P", target_kind="agent"), ("K", ["agent"])),
    ("the same, target_kind node", own("b", "K", "P", target_kind="node"), ("K", ["node"])),
    ("a guardian's binding (target_kind person)", own("b", "K", "P", target_kind="person"), None),
    ("a binding that states no target_kind", own("b", "K", "P"), None),
    ("a binding over the key that another key signed", dict(own("b", "K", "P", target_kind="agent"), signer="z"), None),
    ("the first record of a voice that says agent: the word of its first room key",
     ST.offer("v", "V", ("V",), "key", "@", "self", identity=("agent",)), ("V", ["agent"])),
    ("the first record of a person's list that says user", ST.offer("s", "P", ("P",), "self", "@", "self", identity=("user",)), None),
    ("the first record of a list that says agent: the word of its first key",
     ST.offer("s", "A", ("A",), "self", "@", "self", identity=("agent",)), ("A", ["agent"])),
    ("the founding record of a room", ST.found("g", "P", ["P"], {"moderate": ("P",)}), None),
]


def word_problems(first=False):
    bad = []
    for name, row, want in WORD_CASES:
        w = ST.word_of(row)
        got = None if w is None else (w[0], sorted(w[1]))
        if got != want:
            bad.append("word: %s: got %r, wants %r" % (name, got, want))
            if first: break
    return bad


# ---- Part 2: places --------------------------------------------------------------------------------------------------------------------------------
def ladd(i, roster, k, signers, heads, **kw):
    """A key added to a list by the list's own count, the key signing its own seat (a person's list: scope `self`)."""
    sc = kw.pop("scope", "self")
    return ST.offer(i, signers[0], k, sc, roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add", counted=sc,
                    cosigners=tuple(signers[1:]) + (k,), **kw)


def loff(i, roster, k, signers, heads, scope="self", **kw):
    """A key taken off a list by the list's own count."""
    return ST.unseat(i, signers[0], k, scope, roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_evict", counted=scope,
                     cosigners=tuple(signers[1:]), **kw)


def admit(signers, extra=(), who="z", i="az", room="gc"):
    return ST.offer(i, signers[0], who, "member", room, "group", (room,) + tuple(extra), head=(room,), policy="community_invite",
                    cosigners=tuple(signers[1:]) + (who,))


# four persons, each with a list of its own; p1 has three keys. They are the members of a room that admits by two thirds: three voices of four
LS = [ST.offer("S%d" % i, "p%d" % i, ("p%d" % i,), "self", "@", "self") for i in (1, 2, 3, 4)]
L1B = ladd("l1b", "S1", "p1b", ("p1",), ("S1",))
L1C = ladd("l1c", "S1", "p1c", ("p1", "p1b"), ("l1b",))
OFF1 = loff("off1", "S1", "p1", ("p1b", "p1c"), ("l1c",))                        # p1's first key taken off by the two others
ROOM4 = ST.found("gc", "p1", ["p1", "p2", "p3", "p4"], {"moderate": ("p2",)}, cosigners=("p2", "p3", "p4"), names=("l1b", "S2", "S3", "S4"))
LBASE = LS + [L1B, ROOM4]
NP = LBASE + [L1C, OFF1]
R4 = ["p1", "p2", "p3", "p4"]
A3 = lambda names: admit(("p1b", "p2", "p3"), names)          # the person's second key and two others: three voices of four
A2 = lambda names: admit(("p2", "p3"), names)                  # two others alone: two voices of four, not met
P1N, P1A = reg("r1", "p1", "node"), reg("r1", "p1", "agent")
P1BN, P1BA = reg("rb", "p1b", "node"), reg("rb", "p1b", "agent")
# the moderator p2 with three keys, the first taken off
L2B, L2C = ladd("l2b", "S2", "p2b", ("p2",), ("S2",)), ladd("l2c", "S2", "p2c", ("p2", "p2b"), ("l2b",))
OFF2 = loff("off2", "S2", "p2", ("p2b", "p2c"), ("l2c",))
P2N, P2A = reg("r2", "p2", "node"), reg("r2", "p2", "agent")
NM = LBASE + [L2B, L2C, OFF2]
# a further key K of p1, and what K says of itself
LK = ladd("lk", "S1", "K", ("p1", "p1b"), ("l1b",))
KN, KA, KU = reg("rk", "K", "node"), reg("rk", "K", "agent"), reg("rk", "K", "user")
KB = own("bk", "K", "p1", target_kind="node")
KSTR = dict(reg("rk", "K", "node"), signer="q9")                                  # a stranger's record over K
KG = own("bk", "K", "p1", target_kind="person")                                   # a guardian's binding of K
VK4 = lambda *extra: admit(("K", "p2", "p3"), ("lk",) + tuple(extra))            # K votes with two others
RM4 = lambda signers, names=(): ST.unseat("rm4", signers[0], "p4", "member", "gc", "group", ("gc",) + tuple(names), head=("gc",),
                                          policy="community_remove", counted="member", cosigners=tuple(signers[1:]))
# a voice in a room, with further room keys
VF = ST.offer("vf", "V", ("V",), "key", "@", "self", room="gc")
VK = ladd("vk", "vf", "K", ("V",), ("vf",), scope="key", room="gc")
VK3 = ladd("vk3", "vf", "K3", ("V", "K"), ("vk",), scope="key", room="gc")
VOFF = loff("voff", "vf", "V", ("K", "K3"), ("vk3",), scope="key", room="gc")
VAG = reg("rv", "V", "agent")
VF2A = ST.offer("vf2", "V", ("V",), "key", "@", "self", room="gc", identity=("agent",))      # a second first record of the voice, saying agent
VFAA = ST.offer("va", "V", ("V",), "key", "@", "self", room="gc", identity=("agent",))       # the same with the lesser id
VKO = lambda over, *names: named(ladd("vk", over, "K", ("V",), (over,), scope="key", room="gc"), *names)      # a room key added over a first record
S1N = ST.offer("S1n", "p1", ("p1",), "self", "@", "self", identity=("node",))                 # a second first record of p1, saying node
S0N = ST.offer("S0n", "p1", ("p1",), "self", "@", "self", identity=("node",))                 # the same with the lesser id ("S0n" before "S1")
# a room of three persons, which admits by a strict majority of its persons; a further admission that two of them sign, counted at the first
ROOM3 = LS[:3] + [ST.found("gt", "p1", ["p1", "p2", "p3"], {"moderate": ("p2",)}, cosigners=("p2", "p3"), names=("S1", "S2", "S3"))]
AY = ST.offer("ay", "p1", "y", "member", "gt", "group", ("gt", "az"), head=("az",), policy="community_invite", cosigners=("p2", "y"))
# a room of the four persons whose founding record names no first record of any of them, and a second first record of p1 that says agent
GP = ST.found("gp", "p1", ["p1", "p2", "p3", "p4"], {"moderate": ("p2",)}, cosigners=("p2", "p3", "p4"))
S1A = ST.offer("S1a", "p1", ("p1",), "self", "@", "self", identity=("agent",))
# a private room of five voices, one room key each: A founds it, B is let in by A, C and D by A and B, E by A, B and C. Each admission names
# the voice it admits and no record of any other key
V5 = [ST.offer("v" + k, k, (k,), "key", "@", "self", room="r5") for k in "ABCDE"]
ADM5 = lambda i, who, signers, head: ST.offer(i, signers[0], who, "member", "r5", "group", (head, "v" + who), head=(head,),
                                              policy="community_invite", cosigners=tuple(signers[1:]) + (who,))
ROOM5 = V5 + [ST.found("r5", "A", ["A"], {"moderate": ("A",)}, names=("vA",), membership="private"), ADM5("aB", "B", ("A",), "r5"),
              ADM5("aC", "C", ("A", "B"), "aB"), ADM5("aD", "D", ("A", "B"), "aC"), ADM5("aE", "E", ("A", "B", "C"), "aD")]
FIVE = {("roster", "r5"): list("ABCDE"), ("stands", "aC"): T, ("stands", "aD"): T, ("stands", "aE"): T, ("keys", "B"): ["B"], ("placed", "r5"): []}
# rooms that one or two keys found
ONE = [LS[0], L1B, L1C]
G1 = lambda *names: ST.found("g1", "p1", ["p1"], {"moderate": ("p1",)}, names=("S1",) + tuple(names))
G2 = ST.found("g2", "p1", ["p1", "p2"], {}, cosigners=("p2",), names=("S1", "S2"))
G3 = ST.found("g3", "p1", ["p1", "p2"], None, cosigners=("p2",), names=("S1", "S2"))
GAB = lambda *names: ST.found("f", "a", ["a", "b"], {"moderate": ("a",)}, cosigners=("b",), names=tuple(names))
RA, RB = reg("ra", "a", "node"), reg("rb2", "b", "node")
GI = lambda *names: ST.offer("gi", "p1", ("p1", "p2", "n1"), "founder", "@", "self", cosigners=("p2",), cohort_subkind="infrastructure",
                             consensus_protocol="quorum:2/2", names=("S1", "S2") + tuple(names))
RN1 = reg("rn1", "n1", "node")
# owners
RP, RN, AG, LATE = reg("rp", "P", "user"), reg("rn", "N", "node"), reg("ra", "AG", "agent"), reg("ru", "AG", "user")
NN = reg("rnn", "NN", "node")
VOICE = ST.offer("vo", "V", ("V",), "key", "@", "self", identity=("user",))
VOICE_AG = ST.offer("vo", "V", ("V",), "key", "@", "self", identity=("agent",))

PLACE_CASES = [
    # ---- the first key of a list (KEY_KIND.md 5d) ----
    ("a person's first key is taken off its list by the two others and then says it is a node's: nothing changes for the person",
     NP + [named(P1N, "off1"), A3(("off1",))], {("stands", "az"): T, ("roster", "gc"): R4 + ["z"], ("keys", "p1"): ["p1b", "p1c"]}),
    ("the same, it says it is an agent's", NP + [named(P1A, "off1"), A3(("off1",))],
     {("stands", "az"): T, ("roster", "gc"): R4 + ["z"], ("keys", "p1"): ["p1b", "p1c"]}),
    ("the same, two others sign alone: two of four, not met", NP + [P1N, A2(())], {("stands", "az"): F, ("roster", "gc"): R4}),
    ("the same with an agent's record: the person stays in the count", NP + [P1A, A2(())], {("stands", "az"): F}),
    ("a first key still on its list says it is a node's: it is the person's key as before, and votes", LBASE + [L1C, P1N, admit(("p1", "p2", "p3"), ("r1",))],
     {("stands", "az"): T, ("roster", "gc"): R4 + ["z"], ("keys", "p1"): ["p1", "p1b", "p1c"]}),
    ("a first key says it is an agent's, and then adds a key to its list by a row that names the record: the list is the person's, the add stands",
     [LS[0], P1A, named(L1B, "r1")], {("stands", "l1b"): T, ("keys", "p1"): ["p1", "p1b"]}),
    ("a list whose first record says agent: its first key's own signature adds no key to it",
     [dict(LS[0], identity=("agent",)), L1B], {("stands", "l1b"): F, ("kinds", ("S1", "p1")): ["agent"]}),
    # ---- a further key on a list (5c) ----
    ("a key added to a person's list by a row that names the key's node record: none of the person's keys, and no voice of theirs",
     LBASE + [KN, named(LK, "rk"), VK4()], {("stands", "az"): F, ("keys", "p1"): ["p1", "p1b"], ("kinds", ("lk", "K")): ["node"]}),
    ("the same with an agent's record", LBASE + [KA, named(LK, "rk"), VK4()], {("stands", "az"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the same, the key's word an owner-binding it signed", LBASE + [KB, named(LK, "bk"), VK4()], {("stands", "az"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the adding row does not name the node record: the key is the person's device, whatever is held",
     LBASE + [KN, LK, VK4()], {("stands", "az"): T, ("keys", "p1"): ["K", "p1", "p1b"], ("kinds", ("lk", "K")): []}),
    ("the record is signed after the add and names it: the key stays the person's device", LBASE + [LK, named(KN, "lk"), VK4("rk")],
     {("stands", "az"): T, ("keys", "p1"): ["K", "p1", "p1b"]}),
    ("the adding row names a user record of the key: the person's device", LBASE + [KU, named(LK, "rk"), VK4()],
     {("stands", "az"): T, ("keys", "p1"): ["K", "p1", "p1b"]}),
    ("the adding row names a node record over the key that a stranger signed: no word of the key", LBASE + [KSTR, named(LK, "rk"), VK4()],
     {("stands", "az"): T, ("keys", "p1"): ["K", "p1", "p1b"]}),
    ("the adding row names a guardian's binding of the key: no word", LBASE + [KG, named(LK, "bk"), VK4()], {("keys", "p1"): ["K", "p1", "p1b"]}),
    ("the list's own count: a key whose place is a machine's and one other of three keys add a key: one voice of two, not met",
     LBASE + [KN, named(LK, "rk"), ladd("l1c", "S1", "p1c", ("K", "p1b"), ("lk",))], {("stands", "l1c"): F, ("keys", "p1"): ["p1", "p1b"]}),
    ("the list's own count: the person's two keys add a key beside it: two of two",
     LBASE + [KN, named(LK, "rk"), ladd("l1c", "S1", "p1c", ("p1", "p1b"), ("lk",))], {("stands", "l1c"): T, ("keys", "p1"): ["p1", "p1b", "p1c"]}),
    ("the SECOND device votes with two others to remove a member and then says it is a node's: the removal stands, the member stays out",
     LBASE + [L1C, RM4(("p1b", "p2", "p3")), named(P1BN, "rm4")], {("stands", "rm4"): T, ("roster", "gc"): ["p1", "p2", "p3"], ("keys", "p1"): ["p1", "p1b", "p1c"]}),
    ("the same, it says it is an agent's, naming nothing", LBASE + [L1C, RM4(("p1b", "p2", "p3")), P1BA],
     {("stands", "rm4"): T, ("roster", "gc"): ["p1", "p2", "p3"], ("keys", "p1"): ["p1", "p1b", "p1c"]}),
    ("a voice's further room key added by a row that names its agent record: no key of the voice", [VF, KA, named(VK, "rk")], {("keys", "V"): ["V"]}),
    ("the same, the adding row not naming it: a key of the voice", [VF, KA, VK], {("keys", "V"): ["K", "V"]}),
    ("a voice's first room key is taken off by the two others and then says it is an agent's: it stays off, the others are the voice's keys",
     [VF, VK, VK3, VOFF, named(VAG, "voff")], {("stands", "voff"): T, ("keys", "V"): ["K", "K3"]}),
    # ---- several first records of one key (5d): every one is the list's one head, and one that is no word is enough for a person's list ----
    ("a voice with two first records, one of them saying agent: it has a person's list, and its own count adds a room key",
     [VF, VF2A, VK], {("stands", "vk"): T, ("keys", "V"): ["K", "V"]}),
    ("the same, the record that says agent having the lesser id", [VFAA, VF, VK], {("stands", "vk"): T, ("keys", "V"): ["K", "V"]}),
    ("the same, the room key added over the record that says agent by a row that names both records", [VF, VF2A, VKO("vf2", "vf")],
     {("stands", "vk"): T, ("keys", "V"): ["K", "V"]}),
    ("the same with the lesser id", [VFAA, VF, VKO("va", "vf")], {("stands", "vk"): T, ("keys", "V"): ["K", "V"]}),
    ("the same, added over the other record by a row that names both", [VFAA, VF, VKO("vf", "va")], {("stands", "vk"): T, ("keys", "V"): ["K", "V"]}),
    ("a room key added by a row that names only the record that says agent: an agent's voice as that row reads it, and nothing is added",
     [VF, VF2A, VKO("vf2")], {("stands", "vk"): F, ("keys", "V"): ["V"]}),
    ("the same with the lesser id", [VFAA, VF, VKO("va")], {("stands", "vk"): F, ("keys", "V"): ["V"]}),
    ("a voice whose one first record says agent adds no room key",
     [ST.offer("vf", "V", ("V",), "key", "@", "self", room="gc", identity=("agent",)), VK], {("stands", "vk"): F, ("keys", "V"): ["V"]}),
    ("a person with two first records, one of them saying node: the person's list, and its count adds a key",
     [LS[0], S1N, L1B], {("stands", "l1b"): T, ("keys", "p1"): ["p1", "p1b"]}),
    ("the same, the key added over the record that says node: the list is one, and the key is added",
     [LS[0], S1N, ladd("l1b", "S1n", "p1b", ("p1",), ("S1n",))], {("stands", "l1b"): T, ("keys", "p1"): ["p1", "p1b"]}),
    ("the same, the record that says node having the lesser id and the add naming only that record: the lesser id decides nothing",
     [LS[0], S0N, ladd("l1b", "S0n", "p1b", ("p1",), ("S0n",))], {("stands", "l1b"): T, ("keys", "p1"): ["p1", "p1b"]}),
    ("a person whose one first record says node adds no key by its own signature", [S1N, ladd("l1b", "S1n", "p1b", ("p1",), ("S1n",))],
     {("stands", "l1b"): F, ("keys", "p1"): ["p1"]}),
    # ---- two rows that give one key the same seat: a row that placed it as a person's keeps it one (4) ----
    ("a voice's room key says it is a node's and is added to the voice a second time by a row that names that record: the first row placed "
     "it as the voice's key, and it stays one",
     [VF, VK, VK3, reg("rk", "K", "node", names=("vk3",)), named(ladd("vk2", "vf", "K", ("V", "K3"), ("vk3",), scope="key", room="gc"), "rk")],
     {("stands", "vk2"): T, ("keys", "V"): ["K", "K3", "V"], ("kinds", ("vk2", "K")): ["node"], ("kinds", ("vk", "K")): []}),
    ("a member seated as a person is admitted a second time by a row that names its agent record: the seat stays a person's until the room "
     "removes it",
     LBASE + [reg("rz", "z", "agent"), admit(("p1", "p2", "p3")),
              ST.offer("az2", "p1", "z", "member", "gc", "group", ("gc", "az", "rz"), head=("az",), policy="community_invite",
                       cosigners=("p2", "p3", "z"))],
     {("stands", "az2"): T, ("roster", "gc"): R4 + ["z"], ("placed", "gc"): [], ("kinds", ("az2", "z")): ["agent"]}),
    ("the SECOND device votes with two others to remove a member, says it is a node's, and is added to its list a second time by a row that "
     "names that record: the first row placed it as the person's key, so it stays one and the removal stands",
     LBASE + [L1C, RM4(("p1b", "p2", "p3")), named(P1BN, "rm4"), named(ladd("l1b2", "S1", "p1b", ("p1", "p1c"), ("l1c",)), "rb")],
     {("stands", "rm4"): T, ("roster", "gc"): ["p1", "p2", "p3"], ("keys", "p1"): ["p1", "p1b", "p1c"], ("kinds", ("l1b2", "p1b")): ["node"],
      ("kinds", ("l1b", "p1b")): []}),
    # ---- a seat in a room, and its counts (5a, 5b) ----
    ("a key admitted as a member by a row that names its agent record: seated, and in no count",
     LBASE + [reg("rz", "z", "agent"), admit(("p1", "p2", "p3"), ("rz",))],
     {("stands", "az"): T, ("roster", "gc"): R4 + ["z"], ("placed", "gc"): ["z"], ("seated", ("gc", "z")): T, ("seated", ("gc", "p1")): F}),
    # no end of the stay is read for "has seated", whatever its shape: the key's own resignation (it names no target), and, where the key
    # consented on a row of its own, its withdrawal of that acceptance
    ("the key admitted by a row that names its agent record, and then its own resignation: off the roster, and still a key the room has "
     "seated as a machine",
     LBASE + [reg("rz", "z", "agent"), admit(("p1", "p2", "p3"), ("rz",)), ST.resignation("rsz", "z", "gc", ("az",), ("az",))],
     {("stands", "rsz"): T, ("roster", "gc"): R4, ("seated", ("gc", "z")): T}),
    ("the key admitted with its consent on a row of its own, which names its agent record: seated as a machine",
     LBASE + [reg("rz", "z", "agent"), ST.accept("yz", "z", None, ("rz",), scope="member"),
              ST.offer("az", "p1", "z", "member", "gc", "group", ("gc", "yz"), head=("gc",), policy="community_invite", cosigners=("p2", "p3"))],
     {("stands", "az"): T, ("roster", "gc"): R4 + ["z"], ("placed", "gc"): ["z"], ("seated", ("gc", "z")): T}),
    ("and then it withdraws that acceptance: off the roster, and still a key the room has seated as a machine",
     LBASE + [reg("rz", "z", "agent"), ST.accept("yz", "z", None, ("rz",), scope="member"),
              ST.offer("az", "p1", "z", "member", "gc", "group", ("gc", "yz"), head=("gc",), policy="community_invite", cosigners=("p2", "p3")),
              ST.withdraw("wyz", "z", "yz", ("yz", "az"))],
     {("roster", "gc"): R4, ("seated", ("gc", "z")): T}),
    ("the same key admitted by a row that does not name it: a person's seat", LBASE + [reg("rz", "z", "agent"), admit(("p1", "p2", "p3"))],
     {("stands", "az"): T, ("roster", "gc"): R4 + ["z"], ("placed", "gc"): [], ("agent", "z"): T, ("agent", "p1"): F,
      ("seated", ("gc", "z")): F}),
    # 5b: a key that a row HAS seated in the room as a machine, whether or not that seat still stands (seat.machine_seated; what a host asks
    # for a row the kernel does not read through a voice): the room's counted removal of the seat changes nothing in it
    ("the key admitted by a row that names its agent record, and then removed by the room's count: off the roster, and still a key the room "
     "has seated as a machine",
     LBASE + [reg("rz", "z", "agent"), admit(("p1", "p2", "p3"), ("rz",)),
              ST.unseat("rmz", "p1", "z", "member", "gc", "group", ("az",), head=("az",), policy="community_remove", counted="member",
                        cosigners=("p2", "p3"))],
     {("stands", "rmz"): T, ("roster", "gc"): R4, ("seated", ("gc", "z")): T}),
    ("a member whose seat is an agent's place is in no count of the room: two of the three persons admit a further member",
     ROOM3 + [reg("rz", "z", "agent"), admit(("p1", "p2"), ("rz",), room="gt"), AY],
     {("stands", "ay"): T, ("roster", "gt"): ["p1", "p2", "p3", "y", "z"], ("placed", "gt"): ["z"], ("agent", "z"): T}),
    ("the same room, the member seated as a person by a row that does not name its record: it is in the count, and two of four are too few",
     ROOM3 + [reg("rz", "z", "agent"), admit(("p1", "p2"), room="gt"), AY],
     {("stands", "ay"): F, ("roster", "gt"): ["p1", "p2", "p3", "z"], ("placed", "gt"): []}),
    ("its agent record signed after the admission: the seat stays a person's, until the room removes it",
     LBASE + [admit(("p1", "p2", "p3")), reg("rz", "z", "agent", names=("az",))],
     {("roster", "gc"): R4 + ["z"], ("placed", "gc"): [], ("seated", ("gc", "z")): F}),
    ("a key admitted as a member by a row that names its node record: seated nowhere", LBASE + [reg("rz", "z", "node"), admit(("p1", "p2", "p3"), ("rz",))],
     {("roster", "gc"): R4}),
    ("the same, the admission not naming the record: a person's seat", LBASE + [reg("rz", "z", "node"), admit(("p1", "p2", "p3"))],
     {("roster", "gc"): R4 + ["z"]}),
    ("the room's moderator, the first key taken off its list and then saying node: the room has its moderator and is not locked",
     NM + [named(P2N, "off2")], {("holders", "gc"): ["p2"], ("roster", "gc"): R4, ("locked", "gc"): F}),
    ("the same, it says agent", NM + [named(P2A, "off2")], {("holders", "gc"): ["p2"], ("roster", "gc"): R4, ("locked", "gc"): F}),
    ("the moderator's first key still on its list says node, the founding record not naming it: the room is as it was",
     LBASE + [L2B, L2C, P2N], {("holders", "gc"): ["p2"], ("roster", "gc"): R4, ("locked", "gc"): F}),
    # ---- the three cases of the Constitution's answer of 2026-12-31 ----
    ("A. a member seated by a row that names no first record; its first key then signs a second first record that says agent, and another "
     "member cites that record in a counted row which holds no other first record of the member: nothing changes there, the member is in "
     "the base and its vote counts",
     LS + [GP, S1A, ST.offer("az", "p2", "z", "member", "gp", "group", ("gp", "S1a"), head=("gp",), policy="community_invite",
                            cosigners=("p1", "p3", "z"))],
     {("stands", "az"): T, ("roster", "gp"): R4 + ["z"], ("placed", "gp"): []}),
    ("A. the same counted row without the member's signature: two of four, not met", 
     LS + [GP, S1A, ST.offer("az", "p2", "z", "member", "gp", "group", ("gp", "S1a"), head=("gp",), policy="community_invite",
                            cosigners=("p3", "z"))],
     {("stands", "az"): F, ("roster", "gp"): R4}),
    ("B. a member whose seat is an agent's place signs an admission with two of the four persons, which is no voice; then it ends its own "
     "key by a row that names its seat and that admission and not its record: the seat is still an agent's place and the admission is "
     "still not met",
     LBASE + [reg("rz", "z", "agent"), admit(("p1", "p2", "p3"), ("rz",)),
              ST.offer("ay", "p1", "y", "member", "gc", "group", ("gc", "az"), head=("az",), policy="community_invite", cosigners=("p2", "z", "y")),
              CK.row("rvz", "revoke", "z", ("az", "ay"), key="z", ra=None)],
     {("stands", "ay"): F, ("roster", "gc"): R4 + ["z"], ("placed", "gc"): ["z"], ("kinds", ("az", "z")): ["agent"]}),
    ("B. a room that one key founds, with the key's node record in the founding record's past, concludes nothing; the key then ends itself "
     "by a row that names neither: the room is still founded by no person (no end of a key takes a word out of a placing row's past)",
     [RA, ST.found("g5", "a", ["a"], None, names=("ra",)), CK.row("rva", "revoke", "a", (), key="a", ra=None)],
     {("stands", "g5"): F, ("roster", "g5"): []}),
    ("C. a member seated as a person is admitted in scope agent by the room's count and its own signature: it is seated as a machine beside the "
     "member's seat, and no base moves (its vote on a row that does not have that seating in its past counts)",
     ROOM3 + [admit(("p1", "p2"), room="gt"),
              ST.offer("zg", "p1", "z", "agent", "gt", "group", ("gt", "az"), head=("az",), policy="community_invite", cosigners=("p2", "p3", "z")),
              ST.offer("ay", "p1", "y", "member", "gt", "group", ("gt", "az"), head=("az",), policy="community_invite", cosigners=("p2", "z", "y"))],
     {("stands", "zg"): T, ("stands", "ay"): T, ("roster", "gt"): ["p1", "p2", "p3", "y", "z"], ("placed", "gt"): []}),
    ("C. a member's admission and an admission in scope agent of one key, concurrent at one head, neither in the other's past: both seat "
     "it; the member's seat stays in the base and the key votes for it no more (two of the four do not admit a further member)",
     ROOM3 + [admit(("p1", "p2"), room="gt"),
              ST.offer("zg", "p1", "z", "agent", "gt", "group", ("gt",), head=("gt",), policy="community_invite", cosigners=("p2", "p3", "z")),
              ST.offer("ay", "p1", "y", "member", "gt", "group", ("gt", "az", "zg"), head=("az", "zg"), policy="community_invite",
                       cosigners=("p2", "y"))],
     {("stands", "az"): T, ("stands", "zg"): T, ("stands", "ay"): F, ("roster", "gt"): ["p1", "p2", "p3", "z"], ("placed", "gt"): []}),
    ("C. a key that holds no seat in the room is admitted in scope agent: seated, on the roster and in no count",
     ROOM3 + [ST.offer("zg", "p1", "z", "agent", "gt", "group", ("gt",), head=("gt",), policy="community_invite", cosigners=("p2", "p3", "z"))],
     {("stands", "zg"): T, ("roster", "gt"): ["p1", "p2", "p3", "z"]}),
    # ---- a member's only key says afterwards that it is a machine's: the votes it gave stay a person's (the room of five) ----
    ("a private room of five, each a voice with one room key; the second member's key, which voted for the third, fourth and fifth, signs "
     "a record of itself that says agent and names nothing: the room is as it was", ROOM5 + [reg("rB", "B", "agent")], FIVE),
    ("the same, the record naming the last admission", ROOM5 + [reg("rB", "B", "agent", names=("aE",))], FIVE),
    ("the same, the record saying node", ROOM5 + [reg("rB", "B", "node")], FIVE),
    # ---- a room's founding record (5f) ----
    ("a room one person founds; their first key is then taken off and says it is a node's: the room stands, with its founder",
     ONE + [G1(), OFF1, named(P1N, "off1")], {("stands", "g1"): T, ("roster", "g1"): ["p1"], ("holders", "g1"): ["p1"], ("locked", "g1"): F}),
    ("a room whose one founder has a person's first record and one that says node, both in the founding record's past: a seat in a room is a name's, read "
     "from its first records all together, and one of them is a person's (CIRISConstitution#335): a person founded it",
     ONE + [P1N, G1("r1")], {("stands", "g1"): T, ("roster", "g1"): ["p1"]}),
    ("an older record with no map of duty holders that one key signs, the key's node record in its past: no person founded the room, it concludes "
     "nothing", [RA, ST.found("g5", "a", ["a"], None, names=("ra",))], {("stands", "g5"): F, ("roster", "g5"): []}),
    ("the same record not naming the node record: one person founds the room", [RA, ST.found("g5", "a", ["a"], None)],
     {("stands", "g5"): T, ("roster", "g5"): ["a"]}),
    ("a record two keys sign whose node records it does not name: it stands and seats both, as persons", [RA, RB, GAB()],
     {("stands", "f"): T, ("roster", "f"): ["a", "b"]}),
    ("the same record naming both node records: it concludes nothing", [RA, RB, GAB("ra", "rb2")], {("stands", "f"): F, ("roster", "f"): []}),
    ("the same naming one of them: the other signer is a person, the node is seated nowhere and holds no duty", [RA, RB, GAB("rb2")],
     {("stands", "f"): T, ("roster", "f"): ["a"], ("holders", "f"): ["a"]}),
    ("a record two persons signed that names no duty holder is refused, whatever one signer's first key says later",
     ONE + [LS[1], G2, OFF1, named(P1N, "off1")], {("stands", "g2"): F}),
    ("an older record with no map of duty holders that two persons signed stands with no moderator, whatever one signer's first key says later",
     ONE + [LS[1], G3, OFF1, named(P1N, "off1")], {("reading", "g3"): "stands_no_moderator"}),
    ("an infrastructure community that lists a node and names the node's record: the node holds a node's seat",
     [LS[0], LS[1], RN1, GI("rn1")], {("stands", "gi"): T, ("founders", "gi"): ["p1", "p2"], ("nodes", "gi"): ["n1"]}),
    ("the same not naming the record: the key is listed as a person who did not sign, and the record stands nowhere",
     [LS[0], LS[1], RN1, GI()], {("stands", "gi"): F, ("nodes", "gi"): []}),
    ("a founder of an infrastructure community whose first key says node later keeps the founder's seat",
     [LS[0], LS[1], RN1, GI("rn1"), named(P1N, "gi")], {("founders", "gi"): ["p1", "p2"], ("nodes", "gi"): ["n1"]}),
    # ---- the owner of a key (5g) ----
    ("the owner of a node is a person", [RP, RN, own("bn", "N", "P", target_kind="node")], {("owner", "N"): "P", ("kinds", ("bn", "N")): ["node"]}),
    ("the owner is an agent, the binding naming the owner's agent record: it owns nothing",
     [AG, LATE, RN, own("bn", "N", "AG", names=("ra",))], {("owner", "N"): None}),
    ("the owner's agent record is not named by the binding, and it has a separate user record: it owns (a machine that never shows its word)",
     [AG, LATE, RN, own("bn", "N", "AG")], {("owner", "N"): "AG"}),
    ("the owner's user record names its own agent record: it concludes nothing, and the owner has no registration",
     [AG, named(LATE, "ra"), RN, own("bn", "N", "AG")], {("owner", "N"): None}),
    ("the owner is a node, the binding naming its node record: it owns nothing", [RP, NN, RN, own("bn", "N", "NN", names=("rnn",))],
     {("owner", "N"): None}),
    ("a person's room key with a live seat in its voice owns a node", [RN, VOICE, own("bn", "N", "V", names=("vo",))], {("owner", "N"): "V"}),
    ("an agent's voice owns nothing", [RN, VOICE_AG, own("bn", "N", "V", names=("vo",))], {("owner", "N"): None}),
    ("a person's owner whose key says agent after the binding: it still owns", [RP, RN, own("bn", "N", "P"), reg("rpa", "P", "agent", names=("bn",))],
     {("owner", "N"): "P"}),
]


def place_view(rows, passes, asks, state=False):
    """The answers of a place case. A case that asks for an owner states its own records and is read without the presentation (as a host's rows
    are); every other is read with it (an admission is its proposal and its acceptance)."""
    ST.PRESENT.append(not any(a == "owner" for a, _ in asks))
    try:
        S = ST.concluded_linked(CK.kept(list(rows)), RULE) if passes else CK.concluded(CK.kept(list(rows)), RULE)
        seats = ST.seats_of(list(S.Cs))

        def answer(a, k):
            if a == "stands": return ST.stands(S, k) if k in S.by else False
            if a == "keys": return sorted(ST.person_keys(S, k))
            if a == "roster": return sorted(seats.roster(k))
            if a == "holders": return sorted(seats.holders("moderate", k))
            if a == "founders": return sorted(seats.holders("founder", k))
            if a == "nodes": return sorted(seats.holders(ST.NODE, k))
            if a == "placed": return sorted(seats.placed("member", k, "agent"))
            if a == "seated": return ST.machine_seated(list(S.Cs), k[0], k[1])     # asked of (the room, the key), over every row concluded
            if a == "locked": return ST.room_locked(list(S.Cs), k)
            if a == "reading": return ST.founding_reading(S.by[k], [q for q in S.Cs if q["id"] in S.anc.get(k, ())])[0]
            if a == "owner": return ST.Seats(S).owner(k)
            if a == "kinds": return sorted(ST.kinds_at(S, k[0], k[1]))
            if a == "agent": return k in ST.agent_keys(list(S.Cs))      # what a host fills a withdrawal's `agent` fact from: a word or an agent seat anywhere
            raise KeyError(a)
        got = {(a, k): answer(a, k) for a, k in asks}
    finally:
        ST.PRESENT.pop()
    return (got, S) if state else got


def place_problems(first=False):
    bad = []
    for name, rows, want in PLACE_CASES:
        for order in (rows, rows[::-1], rows[len(rows) // 2:] + rows[:len(rows) // 2]):
            for linked in (False, True):
                got = place_view(order, linked, want)
                diff = {k: (got[k], v) for k, v in want.items() if got[k] != v}
                if diff:
                    bad.append("%s%s: %r (got, wanted)" % (name, " (with the passes)" if linked else "", diff))
                    break
            else:
                continue
            break
        if first and bad:
            break
    return bad


# ---- Part 3: the term of a key (key_end.recs; KEY_KIND.md 5h) --------------------------------------------------------------------------------------
def term_cases():
    """(name, rows, key, {instant: (live, ended)})."""
    out = []
    for m in ("agent", "node"):
        a = KE.rec("e1", "AG", 1, 10, typ=m)
        for typ in ("user", "accord_holder"):
            u = KE.rec("e2", "AG", 1, None, typ=typ, names=("e1",))
            out.append(("%s record ending at 10, then a %s record that names it: the later record gives no term" % (m, typ), [a, u], "AG",
                        {5: (True, False), 11: (False, True)}))
        out.append(("%s record ending at 10, and a separate user record that does not name it: that record covers as its bytes say" % m,
                    [a, KE.rec("e2", "AG", 1, None, typ="user")], "AG", {5: (True, False), 11: (True, False)}))
    out.append(("a person's key: its user record states no end, and it is live", [KE.rec("p1r", "PK", 1, None, typ="user")], "PK", {50: (True, False)}))
    return out


def term_problems(first=False):
    bad = []
    for name, rows, k, want in term_cases():
        for order in (rows, rows[::-1]):
            S = KE.state(list(order))
            for now, w in want.items():
                got = (KE.live(S, k, now), KE.ended(S, k, now))
                if got != w:
                    bad.append("term: %s: (live, ended) at %d %r, wants %r" % (name, now, got, w))
        if first and bad:
            break
    return bad


def term_fixture(with_refs):
    return [{"name": name, "rows": with_refs(rows, {}), "key": k, "want": [[now, lv, en] for now, (lv, en) in sorted(want.items())]}
            for name, rows, k, want in term_cases()]


# ---- planted breaks ------------------------------------------------------------------------------------------------------------------------------------
PLANTS = [
    "seated_resignation_read",       # "has seated": only a withdrawal that names the seating row is left out, so a resignation unseats it
    "kind_from_held",                # any word of the key among the rows read types it in every place (0.9 to 0.17.0, less the held records)
    "typing_signer_unread",          # a record another key signed over the key is its word
    "binding_kind_unread",           # an owner-binding is no word
    "any_binding_types",             # every owner-binding over a key says agent
    "agent_speaks",                  # a key whose place on a list is a machine's is the person's key
    "node_speaks",                   # a key whose place on a list is a node's is counted in the list
    "node_admitted_seated",          # a member's seat that a row with the key's node word in its past gave is a seat
    "node_founder_seated",           # the same for a founding record
    "agent_founds_alone",            # a room no person signed for concludes
    "owner_agent_record_unread",     # an owner that is a machine's at the binding owns
    "owner_agent_room_key",          # an agent's voice owns
    "kinds_any_seat",                # a seat two rows give is a machine's place where one of them gives one
    "head_record_types",             # a list with several first records is typed by the one with the least id
    "first_records_by_name",         # ... or by the first records a row names, and not every one among the rows read
    "both_seats_out_of_base",        # a member's seat leaves the base while its key also holds an agent's seat there
    "place_counted",                 # a member's seat that is an agent's place is counted in the room's counts
    "type_any_record",               # one first record of a voice that says agent makes it an agent's voice
    "type_one_record",               # a voice is an agent's by the one record a row names
    "agent_voice_adds",              # an agent's voice adds a room key by its own count
    "agent_by_seat_only",            # the host's agent fact reads no word
    "user_record_after_word_counts", # a user record that has the key's machine word in its own past is a registration
    "founding_node_needs_sign",      # a node listed in an infrastructure founding that names its record is not seated
    "ke:machine_user_record_counts", # the term: a later user record that names the machine record gives a term
    "ke:machine_user_record_held",   # the term: any machine record held takes the term from a separate user record
]


def problems(first=False):
    return word_problems(first) or place_problems(first) or term_problems(first) if first else word_problems() + place_problems() + term_problems()


def fixture(with_refs):
    """The cases for the crate (tools/kernel_fixtures.py writes it to tests/fixtures/key_kind.json): `words` (a row and the word it is), `cases`
    (rows, read in one pass and again with the passes, and probes with the model's answers) and `terms`."""
    words = []
    for name, row, want in WORD_CASES:
        refs = {}
        words.append({"name": name, "rows": with_refs([row], refs), "refs": refs, "row": row["id"],
                      "want": None if want is None else {"key": want[0], "kinds": want[1]}})
    cases = []
    for name, rows, want in PLACE_CASES:
        refs = {}
        got, S = place_view(rows, False, want, state=True)
        cases.append({"name": name, "rows": with_refs(S.rows, refs), "refs": refs, "presented": not any(a == "owner" for a, _ in want),
                      "probes": [{"ask": a, "key": list(k) if isinstance(k, tuple) else k, "want": got[(a, k)]} for a, k in sorted(want, key=str)]})
    return {"source": "models/causal_kernel/check_key_kind.py", "words": words, "cases": cases, "terms": term_fixture(with_refs)}


def main():
    ST.MUT.clear(); KE.MUT.clear()
    bad = problems()
    caught = 0
    for m in PLANTS:
        ST.MUT.clear(); KE.MUT.clear()
        (KE.MUT if m.startswith("ke:") else ST.MUT).add(m.replace("ke:", ""))
        try:
            h = problems(first=True)
        finally:
            ST.MUT.clear(); KE.MUT.clear()
        caught += bool(h)
        print("  plant %-30s %s" % (m, "caught: %s" % h[0][:80] if h else "NOT CAUGHT"))
        if not h:
            bad.append("plant %s not caught" % m)
    for b in bad[:30]:
        print(b)
    n = len(WORD_CASES) + len(PLACE_CASES) + len(term_cases())
    print("RESULT: %s: %d cases (%d words, %d places in three orders, %d terms), %d of %d planted breaks caught" % (
        "ok" if not bad else "%d problems" % len(bad), n, len(WORD_CASES), len(PLACE_CASES), len(term_cases()), caught, len(PLANTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
