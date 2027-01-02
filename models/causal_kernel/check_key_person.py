#!/usr/bin/env python3
"""
check_key_person.py: a key's person at a row, as a function of rows, with no instant (seat.person_of).

Ruled on CIRISConstitution#224: a key is live for its person at a row when, in the row's own past, the key is the
person's genesis key or was seated by an `identity:occurrence` that landed (self_roster_add); no eviction of it has
landed (self_roster_evict), an eviction concurrent with the row following rule 4 (it counts at its own head and is
out of force from that head on); and the key's own revocation is not in the row's past (seat.key_record_ended). The
key record's stated end is the key's own instant against the key's own row (key_end.covers), read there and not
here: no foreign clock. The person is the self roster (an object of kind `self`: a person's own key roster, CC
3.3.6.4, or a voice's room keys, CC 3.1.3.2); two persons are none.

Part 1. Cases: (name, rows, the row asked at, the key, the person expected), each in arrival orders.
Part 2. Planted breaks (seat.MUT), each of which must change a case's answer:
    person_evict_unread   an admission in the past is enough: an evicted key keeps its person
    person_first          two persons read as the first: a key in two self rosters gets one
    person_any_kind       any group is a person: a community's member seat makes the community a key's person
    person_end_unread     the key's own end is not read: a revoked key keeps its person
    concurrent_eviction_unread  rule 4 not read: a key evicted concurrently keeps its person at the eviction's head
    persons_unread        a count of keys, not persons: two keys of one person are two voices, a device no voice
    base_by_key           the base read by key: a person seated by two keys is two members (KP4)
    revoked_voice_kept    a key's own revocation leaves its voice, and its devices speak for it (KP6)
    seated_agent_speaks   a key that a room has seated as a machine speaks there for the person whose list names it (KP5; agent_speaks, a place on a list, is planted in check_key_kind.py)
    seated_end_gives_voice  only a machine's seat that still stands is read: a removal or the key's own leaving gives the key a person's voice in that room
    lift_author_device    the lift leaves out only the remover's own key, not its devices (KP1)
    genesis_unread        each roster a person: two rosters of one genesis key make a key of two persons (K7)
    (fold_lift_by_key and fold_author_by_key went with the fold's own copy of the count: the fold asks the seat rule's count, so KP-A and KP-B are its breaks now)
    remover_counted_over  the count's receipt keeps the remover's person in its base (KP-C)
    opener_withdrawal_voter  the opener's own withdrawal needs a person: a revoked opener withdraws nothing (r78k)
    opener_withdrawal_by_key the opener's own withdrawal is the signing key's alone: another device of its person withdraws nothing
    apart_by_key          a named key set apart by key only: a device-held duty's person votes on its recall (r78k)
    person_keys_by_offer  a person's keys read as every key ever offered to its rosters: an evicted device kept
    nodes_by_offer        an owner's nodes read from the offers, not the owner seat: an unsigned or ended binding binds
    nodes_two_owners_kept a node bound to two live owners read as each one's
    nodes_revocation_unread  the node key's (or the owner's) own revocation not read
    evicted_genesis_speaks  a genesis key its own roster evicted still speaks as its person (r95 P1b)
    voice_founder_unread  a voice's first room key its roster evicted still speaks as the voice (0.5.1; 0.5.0's reading)
    two_records_two_rosters  the retired r96 G1 reading: two records of one key are two rosters, a rival that waits; no key then
                          has a roster (the 0.7.17 ruling's opposite)
    one_head_merges_rows  the records of one key merged into one row before admission (the retired rewrite): only one concludes
    renewal_not_genesis_head  a renewal (a record naming an earlier record of its key) is no genesis head: a second roster
    self_voice_counted_together  a key's self and voice foundings counted as one family, whatever the room
    (type_one_record, a voice typed by the one record a row names, is planted in check_key_kind.py since the place rule: no case here turns on it)
    reader_void_roster_unread  a change void for the reader by its line still adds its key to the roster the reader reads
    as_itself_unread / as_itself_own_party / own_row_unread / iss_unread / statement_by_every_list  statement_voice's plants (SV), and lists_at_row's own three
    seated_key_founds     a key seated in another identity's self roster authors its own `user` record as a genesis record
    rebinding_unread      Seats.owner reads no re-binding: a re-bound node has two owners, none (consent-set's plant)
    landed_eviction_unread  a self roster's landed lone-path eviction ends nothing (the window an outcome only)
    landed_add_unread     a self roster's landed lone-path addition seats nothing
    answer_words_unread   the wire's answer words (assent, raised) are no approval or objection of a self roster's window
    empty_head_concludes  a counted occurrence or revocation naming no head concludes (act_names_no_head unread)
    landing_head_stale_unread  a landing seats or ends at a head that is no longer the newest, or beside another landing at its head
    list_beside_bars  a change at an older head bars a later one that has seen it and doesn't name it
    answer_identity_key_unread  an answer naming the list by its first key is not read
    built_by_past  a change is built on every row in its past, not only on the heads it names
    removal_on_landing_silences  a removal in force only through a landing drops the removed key's answer to that landing
    open_window_void_all  every row built on a proposal not landed by its count is void, its window's rows too
    gone_unstanding_unread  a proposal that does not stand has ended its target's voice
    self_founding_family  a family's founding read as a self roster's (a rival of the person's roster)
    line_order_unread     the line read out of order: a later row over the rival takes it up too, and the reader waits (P1)
    line_key_end_unread   the line reads no key end: a thief's row with the reader's revoked key seeds it (K1)
    person_key_lane_unread  the person map reads no key-lane revocation (key_end.MUT; r106 PG1)
    registered_by_past    with no key view, only a row with the reader's registered self-unseat in its past is cut
    claimed_cosigner_counted  another signer's claimed cosigners on a note seed the reader's line (r101 R2)
    seat_voice_counted    a concluded seat row listing the reader as a cosigner seeds its line (review-48 R2s)
    agent_by_seat_only    an agent recognised by its agent seat only: a registered agent admitted as a member speaks
Every count reads one function, seat.count_persons: the base and the voices by person, a named key (the lift's author,
the receipt's remover, the recall's holder) set apart by person from both (the review r78k).

    python3 -I check_key_person.py      exit 1 on any difference
"""
import itertools
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # law.lock: these worlds test the count on a roster; the lock has its own checks (check_election.py)
import key_end as KE  # noqa: E402
import election_worlds as ELW  # noqa: E402
import roomkey as RK  # noqa: E402
import window as WN  # noqa: E402
import check_election as EL  # noqa: E402
import check_room_keys as CR  # noqa: E402
import audience as AU  # noqa: E402

CK, R = ST.CK, ST.R
RULE = lambda r, P, past: ST.seat_rule(r, P, past)
LEDGER = "a key to its person at a row, with no instant (0.5.0)"


def found(i, k, scope="self"):
    """A self roster founded by its first key."""
    return ST.offer(i, k, (k,), scope, "@", "self")


def add(i, roster, k, signers, heads, scope="self"):
    """A key added by the roster's own count (self_roster_add), the key signing its own seat."""
    return ST.offer(i, signers[0], k, scope, roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_add",
                    counted=scope, cosigners=tuple(signers[1:]) + (k,))


def evict(i, roster, k, signers, heads, scope="self"):
    """A key evicted by the roster's own count (self_roster_evict)."""
    return ST.unseat(i, signers[0], k, scope, roster, "group", tuple(heads), head=tuple(heads), policy="self_roster_evict",
                     counted=scope, cosigners=tuple(signers[1:]))


def at(names):
    """The row asked at: a row naming `names`."""
    return R("at", "note", "x", tuple(names))


S = found("S", "k1")
A2 = add("a2", "S", "k2", ("k1",), ("S",))
A3 = add("a3", "S", "k3", ("k1", "k2"), ("a2",))
E3 = evict("e3", "S", "k3", ("k1", "k2"), ("a3",))
T = found("T", "t1")
T2 = add("b2", "T", "k2", ("t1",), ("T",))
REC = ST.offer("rec", "k1", "k1", "registered", "k1", "self")                  # k1's key record
RV = ST.unseat("rv", "k1", "k1", "registered", "k1", "self", ("rec", "S"))      # k1's own revocation
VA, HA = RK.voice_rows("vA", ["rk:a0", "rk:a1"])
G = ST.offer("g", "m1", ("m1", "m2"), "member", "@", "self", cosigners=("m2",))   # a community, no self roster
E2 = evict("e2", "S", "k2", ("k1", "k3"), ("a3",))                             # k2 evicted at the head a3

# (name, rows, key, person)
REC2 = ST.offer("rec2", "k1", "k1", "registered", "k1", "self", ("rec",))        # k1's second key record
SX = found("SX", "k1")                                                            # a second roster k1 founds
AX = add("ax", "SX", "kx", ("k1",), ("SX",))
AX2 = add("ax2", "SX", "k2", ("k1",), ("SX",))                                   # k2 seated in k1's second roster too
CASES = [
    ("the first key of a self roster, at a row naming the roster", [S, at(("S",))], "k1", "k1"),
    ("a key added by the roster's count, at a row naming the addition", [S, A2, at(("a2",))], "k2", "k1"),
    ("the same key at a row that does not have the addition in its past: no person yet", [S, A2, at(("S",))], "k2", None),
    ("a third key added by two, at a row naming its addition", [S, A2, A3, at(("a3",))], "k3", "k1"),
    ("the third key evicted by the roster's count, at a row naming the eviction: no person", [S, A2, A3, E3, at(("e3",))],
     "k3", None),
    ("the other keys keep their person after the eviction", [S, A2, A3, E3, at(("e3",))], "k2", "k1"),
    ("the evicted key at the eviction's own head, the eviction concurrent with the row: out (rule 4)",
     [S, A2, A3, E3, at(("a3",))], "k3", None),
    ("the evicted key at that head with no eviction held: its person then", [S, A2, A3, at(("a3",))], "k3", "k1"),
    ("a key seated in two self rosters: two persons is none", [S, A2, T, T2, at(("a2", "b2"))], "k2", None),
    ("the same key with only one of the two in the row's past", [S, A2, T, T2, at(("a2",))], "k2", "k1"),
    ("the key's own revocation in the row's past ends its person (the liveness half)", [S, REC, RV, at(("rv",))], "k1", None),
    ("the key's revocation not in the row's past", [S, REC, RV, at(("S",))], "k1", "k1"),
    ("a room key of a voice: the voice is its person", VA + [at((HA,))], "rk:a1", "rk:a0"),
    ("a member seat of a community is no person", [G, at(("g",))], "m1", None),
    ("a key no roster seats", [S, at(("S",))], "zz", None),
    # rule 4: an eviction concurrent with the row counts at its own head and is out of force from that head on
    ("an eviction concurrent with the row, the row at the eviction's head: the key is out from that head on",
     [S, A2, A3, E2, at(("a3",))], "k2", None),
    ("the same eviction, the row at an earlier head: the key's person then", [S, A2, A3, E2, at(("a2",))], "k2", "k1"),
    ("0.6.12: the eviction concluded as a proposal, one voice of three and no answers: it has not landed, so the key is "
     "still its person at that head", [S, A2, A3, evict("e2u", "S", "k2", ("k1",), ("a3",)), at(("a3",))], "k2", "k1"),
    ("the other keys at the eviction's head keep their person", [S, A2, A3, E2, at(("a3",))], "k3", "k1"),
    # G5: a self roster's object is the identity key, not one key record: a genesis key with two key records and two
    # rosters is one person, whichever roster seats the key
    ("G5: a genesis key with two key records and two rosters: a key of the second roster is the same one person",
     [S, REC, REC2, SX, AX, at(("ax", "rec2"))], "kx", "k1"),
    ("G1 (the reader's line): a fresh reader holding both of k1's rosters, its line taking up neither, waits: a key of "
     "either is no person", [S, A2, REC, REC2, SX, AX, at(("a2", "ax", "rec2"))], "k2", None),
    ("G1: and a key in both of them", [S, A2, REC, REC2, SX, AX2, at(("a2", "ax2", "rec2"))], "k2", None),
    # a seated key's own `user` record is the genesis record of nothing (CC 3.3.6.4): a key speaking for another identity in the founding's
    # own past founds no self roster; where its past holds no seating, or the key was evicted there, it founds
    ("a later key founding its own self roster with its seating in the founding's past: it is the genesis record of nothing, the key still "
     "speaks for the identity", [S, A2, ST.offer("SK", "k2", ("k2",), "self", "@", "self", ("a2",)), at(("SK",))], "k2", "k1"),
    ("the same founding with the seating not in its past: it founds, and a row holding both rosters finds the key of two "
     "persons: no one", [S, A2, found("SK", "k2"), at(("a2", "SK"))], "k2", None),
    ("the same founding alone in the row's past: the key is its own person there", [S, A2, found("SK", "k2"), at(("SK",))],
     "k2", "k2"),
    ("a key evicted from the identity's roster before the founding, the eviction in the founding's past: it founds, and is "
     "its own person", [S, A2, A3, E2, ST.offer("SK", "k2", ("k2",), "self", "@", "self", ("e2",)), at(("SK",))], "k2", "k2"),
    ("a genesis key's ordinary founding is untouched", [S, T, at(("S", "T"))], "t1", "t1"),
    # CC 3.3.6.4: "a seat in a self roster ends only by the roster's count". A withdrawal of the offer that seats a key ends
    # no seat, whoever signs it, and a roster row of another head stands beside it
    ("a key's own withdrawal of its only seating: the seat stands", [S, A2, ST.withdraw("wx", "k2", "a2", ("a2",)), at(("wx",))],
     "k2", "k1"),
    ("the founding key's withdrawal of a key's seating: the seat stands",
     [S, A2, ST.withdraw("wx", "k1", "a2", ("a2",)), at(("wx",))], "k2", "k1"),
    ("a seating written at an older head, withdrawn by its signer: it ends no seat, and the keys seated beside it stand",
     [S, A2, A3, add("w3", "S", "k3", ("k1",), ("S",)), ST.withdraw("wx", "k1", "w3", ("w3",)), at(("wx", "a3"))], "k2", "k1"),
    ("the same, the key it seated", [S, A2, A3, add("w3", "S", "k3", ("k1",), ("S",)), ST.withdraw("wx", "k1", "w3", ("w3",)),
                                     at(("wx", "a3"))], "k3", "k1"),
    ("D12c: the roster's first key withdrawing the founding row ends nothing: it keeps its place",
     [S, ST.withdraw("wx", "k1", "S", ("S",)), at(("wx",))], "k1", "k1"),
    ("D12c: and another key's withdrawal of the founding row ends nothing either",
     [S, A2, ST.withdraw("wx", "k2", "S", ("S",)), at(("wx",))], "k1", "k1"),
    # CC 3.1.3.2: a room key's seat in the voice "is ended by the voice's own count or by the key's own withdrawal"
    ("a room key of a voice: its own withdrawal of the offer that seats it ends its seat",
     VA + [ST.withdraw("wx", "rk:a1", "vA+1", ("vA+1",)), at(("wx", HA))], "rk:a1", None),
    ("a room key of a voice: another key's withdrawal of that offer ends no seat",
     VA + [ST.withdraw("wx", "rk:a0", "vA+1", ("vA+1",)), at(("wx", HA))], "rk:a1", "rk:a0"),
    ("a seat in a self roster ends by the roster's count after the withdrawal", [S, A2, A3, ST.withdraw("wx", "k3", "a3", ("a3",)),
                                                                              E3, at(("wx", "e3"))], "k3", None),
    ("and where the count's row has that withdrawal in its past: the withdrawal ended nothing, so it is no earlier end",
     [S, A2, A3, ST.withdraw("wx", "k3", "a3", ("a3",)), dict(evict("e3w", "S", "k3", ("k1", "k2"), ("a3",)), names=("a3", "wx")),
      at(("e3w",))], "k3", None),
]
# ---- Part 3: counts over persons (ruled on CIRISConstitution#224: one voice however many live keys sign) ------------
# four persons, each a self roster named by its genesis key; p1 has a second device key p1b. They found a room whose
# members are the persons' genesis keys; a counted admission of z (community_invite, two thirds of four: three voices)
SP = {i: found("S%d" % i, "p%d" % i) for i in (1, 2, 3, 4)}
P1B = add("a1b", "S1", "p1b", ("p1",), ("S1",))
GC = ST.offer("gc", "p1", ("p1", "p2", "p3", "p4"), "member", "@", "self", cosigners=("p2", "p3", "p4"),
              names=("a1b", "S2", "S3", "S4"))
P1C = add("a1c", "S1", "p1c", ("p1", "p1b"), ("a1b",))                         # p1's third key
EV1B = evict("e1b", "S1", "p1b", ("p1", "p1c"), ("a1c",))                       # p1b evicted by p1's two other keys
X1B = add("x1b", "S2", "p1b", ("p2",), ("S2",))                                 # p1b seated in a second roster
BASE = [SP[1], SP[2], SP[3], SP[4], P1B, GC]


def admit_z(signers, extra=()):
    return ST.offer("az", signers[0], "z", "member", "gc", "group", ("gc",) + tuple(extra), head=("gc",),
                    policy="community_invite", cosigners=tuple(signers[1:]) + ("z",))


# (name, rows, row asked, concludes)
# the recall's holder apart by person (r78k: one reading of every count): A's device a2 holds moderate; A, B and C
# recall it; A is the holder, no voice of its own recall, so B and C are two of the three others: no recall
SA, AA2 = found("SA", "A"), add("aa2", "SA", "a2", ("A",), ("SA",))
FHD = ST.found("g", "A", ("A", "B", "C", "D", "a2"), {"moderate": ("a2",)}, cosigners=("B", "C", "D", "a2"), names=("aa2",))
def recall_a2(signers):
    return ST.unseat("r", signers[0], "a2", "moderate", "g", "group", ("g",), head=("g",), policy="moderator_recall",
                     cosigners=tuple(signers[1:]))
COUNT_CASES = [
    ("three persons sign the admission: met", BASE + [admit_z(("p1", "p2", "p3"))], "az", True),
    ("two keys of one person and one other: two voices, not met", BASE + [admit_z(("p1", "p1b", "p2"))], "az", False),
    ("a person's device key speaks for its person: met", BASE + [admit_z(("p1b", "p2", "p3"))], "az", True),
    ("an evicted device key is no voice: not met", BASE + [P1C, EV1B, admit_z(("p1b", "p2", "p3"), ("e1b",))], "az", False),
    ("a key seated in two rosters of two different genesis keys (p1's and p2's) has no person and is no voice: not met", BASE + [X1B, admit_z(("p1b", "p2", "p3"), ("x1b",))],
     "az", False),
    ("a self roster's own count stays a count of keys: two keys of S1 add a third", BASE + [P1C], "a1c", True),
    ("the recall's holder apart by person: A's device a2 holds moderate, and A, B and C recall it; A is no voice, two "
     "of three others", [SA, AA2, FHD, recall_a2(("A", "B", "C"))], "r", False),
    ("and B, C and D recall it: three of three others", [SA, AA2, FHD, recall_a2(("B", "C", "D"))], "r", True),
]


def concludes(rows, rid):
    return ST.stands(CK.concluded(CK.kept(list(ELW.opened(rows))), RULE), rid)


# ---- the review r74's rows (CIRISConstitution#224, counts over persons) --------------------------------------------
AB = ST.offer("ab", "p1", "p1b", "member", "gc", "group", ("gc",), head=("gc",), policy="community_invite",
              cosigners=("p2", "p3", "p1b"))                     # p1's device also admitted to the room as a member
def admit_y(signers):
    return ST.offer("ay", signers[0], "y", "member", "gc", "group", ("ab",), head=("ab",), policy="community_invite",
                    cosigners=tuple(signers[1:]) + ("y",))
REC1 = ST.offer("rec", "p1", "p1", "registered", "p1", "self")
RV1 = ST.unseat("rv", "p1", "p1", "registered", "p1", "self", ("rec", "a1b"))
SM = found("Sm1", "m1")
AM1B = add("am1b", "Sm1", "m1b", ("m1",), ("Sm1",))
AAG = add("aAG", "Sm1", "AG", ("m1",), ("Sm1",))                   # the room's agent key, also a key of m1's roster
def admit_cr(i, signers, extra):
    return ST.offer(i, signers[0], "y", "member", "g", "group", ("ag",) + tuple(extra), head=("ag",),
                    policy="community_invite", cosigners=tuple(signers[1:]) + ("y",))
def lift_with(objectors):
    objs = [WN.answer("o_" + k, k, "x", "object", ("x", "am1b")) for k in objectors]
    return CR.PV + [SM, AM1B, CR.XL] + objs + [CR.lift("rs", "m2", "AG", "x", ("x",), tuple(o["id"] for o in objs))]
S9 = ST.offer("S9", "p2", ("p2", "p1b"), "self", "@", "self")           # p2 founds a second roster, listing p1b unsigned
GF = ST.offer("gf", "p1", ("p1", "p1b", "p2"), "member", "@", "self", cosigners=("p1b", "p2"), names=("a1b", "S2"))
XF = lambda signers: ST.unseat("xf", signers[0], "p2", "member", "gf", "group", ("gf",), head=("gf",),
                               policy="community_remove", cosigners=tuple(signers[1:]))
EG2 = ST.found("g", "A", ("A", "B", "C", "d2", "E"), {"moderate": ("A",)}, cosigners=("B", "C", "d2", "E"), names=("ad2",))
R74_CASES = [
    ("KP4: a person seated by two keys is one member: three of four persons admit y (five keys seated)",
     BASE + [AB, admit_y(("p1", "p2", "p3"))], "ay", True, RULE),
    ("KP4: and its two keys signing are one voice: p1, p1b and p2 are two of four persons, short",
     BASE + [AB, admit_y(("p1", "p1b", "p2"))], "ay", False, RULE),
    ("KP6: p1 revoked itself: its device p1b still speaks for the person (CC 3.3.6.4: nothing is reserved to the genesis "
     "key), so p1b, p2 and p3 are three voices of four",
     BASE + [REC1, RV1, admit_z(("p1b", "p2", "p3"), ("rv",))], "az", True, RULE),
    ("KP6: a device p1b that revoked itself speaks for no one: p1b, p2 and p3 are two voices of four",
     BASE + [ST.offer("rec1b", "p1b", "p1b", "registered", "p1b", "self"),
             ST.unseat("rv1b", "p1b", "p1b", "registered", "p1b", "self", ("rec1b", "a1b")),
             admit_z(("p1b", "p2", "p3"), ("rv1b",))], "az", False, RULE),
    ("KP6: and p1's own signature is no voice though p1 is still a member", BASE + [REC1, RV1, admit_z(("p1", "p2", "p3"), ("rv",))],
     "az", False, RULE),
    ("KP5: the room's agent key, also a key of m1's roster, never speaks for m1: AG, m2, m3 are two of five (were AG "
     "m1's voice, three of five, a majority of the room's protocol)",
     CR.PV + [SM, AAG, admit_cr("ay", ("AG", "m2", "m3"), ("Sm1", "aAG"))], "ay", False, CR.RULE),
    ("KP5: m1 itself with m2, m3, m4 admits", CR.PV + [admit_cr("ay", ("m1", "m2", "m3", "m4"), ())], "ay", True, CR.RULE),
    ("KP1: the lift's objections: the remover's device is the remover, so m1b, m2, m3 are two of the others, short",
     lift_with(("m1b", "m2", "m3")), "rs", False, CR.RULE),
    ("KP1: m2, m3, m4 lift", lift_with(("m2", "m3", "m4")), "rs", True, CR.RULE),
]
# KP3: a window over a self roster is counted by key: p1's key of another roster withdrawing is not the opener
WS1, WA = found("S1", "p1"), add("a1b", "S1", "p1b", ("p1",), ("S1",))
WS1X, WD = found("S1x", "p1"), add("ad", "S1x", "d", ("p1",), ("S1x",))
WOP = dict(WN.opener("op", "p1", "self_roster_add", "S1", ("a1b",)), to=("k7",))
SELF_WINDOW = [WS1, WA, WS1X, WD, WOP]


# a window's answers by person: p2 has a second key p2b; p1 opens a proposal the others refuse by more than half of
# them and never fewer than two (proposal@others over p2, p3, p4)
P2B = add("a2b", "S2", "p2b", ("p2",), ("S2",))
GW = dict(GC, names=("a1b", "a2b", "S3", "S4"))
WBASE = [SP[1], SP[2], SP[3], SP[4], P1B, P2B, GW, WN.opener("op", "p1", "proposal@others", "gc", ("gc",))]
obj_ = lambda i, k: WN.answer(i, k, "op", "object", ("op",))
# (name, rows, opener, outcome)
WINDOW_CASES = [
    ("a device key's objection counts for its person: p2b and p3, two of three, refuse", WBASE + [obj_("o1", "p2b"),
                                                                                              obj_("o2", "p3")], "refused"),
    ("two keys of one person object: one voice, short of two", WBASE + [obj_("o1", "p2"), obj_("o2", "p2b")], "open"),
]
RULE_W = lambda r, P, past: WN.rule(r, P, past)
WINDOW_CASES += [
    ("KP3: over a self roster the opener's own withdrawal refuses", SELF_WINDOW + [WN.answer("w", "p1", "op", "withdraw",
                                                                                            ("op", "ad"))], "refused"),
    ("KP3: another roster's key of p1 is no opener of this one (a self roster is counted by key)",
     SELF_WINDOW + [WN.answer("w", "d", "op", "withdraw", ("op", "ad"))], "open"),
]


def _moderator_lays_down():
    """The moderation fallback landed; the moderator MOD answers, then lays its appointment down. An answer the laying down has in
    its past counts in the recount (read at the head: CC 3.2 (iii), ruled 2026-12-17); one after it does not."""
    _t, cases = WN.moderation_world()
    fb = cases[5][1]
    rn = lambda x: "op" if x == "p" else x
    def ren(r):
        out = dict(r, id=rn(r["id"]), names=tuple(rn(n) for n in r.get("names", ())))
        deep = lambda v: tuple(deep(x) for x in v) if isinstance(v, tuple) else rn(v) if isinstance(v, str) else v
        for f in ("slot", "on", "cuts"):
            if isinstance(out.get(f), tuple): out[f] = deep(out[f])
        for f in ("of", "head"):
            if isinstance(out.get(f), str): out[f] = rn(out[f])
            elif isinstance(out.get(f), tuple): out[f] = tuple(rn(n) for n in out[f])
        return out
    A = WN.answer("A", "MOD", "p", "answered")
    before = fb[:-1] + [A, dict(ST.withdraw("um", "MOD", "md", ("md", "A")), target="md"), fb[-1]]
    after = fb + [ST.withdraw("um", "MOD", "md", ("L",)), A]
    return [("the moderator answers, then lays its appointment down: its answer counts", [ren(r) for r in before], "contested"),
            ("the moderator lays its appointment down, then answers: nothing", [ren(r) for r in after], "fallback")]


def window_outcome(rows):
    return WN.outcome(CK.concluded(CK.kept(list(ELW.opened(rows))), RULE_W), "op", "recount")


# an election's ballots by person (check_election.py's five members A to E, A laying moderate down): D has a second
# key d2, admitted to D's own roster (its genesis key D)
SD = found("SD", "D")
D2 = add("ad2", "SD", "d2", ("D",), ("SD",))
EG = dict(EL.G5, names=("ad2",))
def bal(i, k, r):
    return EL.ballot(i, k, r, ("lm", "ad2"))
B5 = [bal("ba", "A", "B"), bal("bb", "B", "B"), bal("bc", "C", "C"), bal("be", "E", "C")]
BALLOT_CASES = [
    ("a device key's ballot counts for its person: d2 ranks C for D, and C is seated (three of five)",
     [SD, D2, EG, EL.LM] + B5 + [bal("bd", "d2", "C"), EL.elect("ec", "C", ("ba", "bb", "bc", "be", "bd"))], "ec", True),
    ("two keys of one person rank the same: one ballot, C seated",
     [SD, D2, EG, EL.LM] + B5 + [bal("bd", "D", "C"), bal("bd2", "d2", "C"),
                                 EL.elect("ec", "C", ("ba", "bb", "bc", "be", "bd", "bd2"))], "ec", True),
    ("two keys of one person rank differently: the person says two things and casts nothing; B and C tie, nobody",
     [SD, D2, EG, EL.LM] + B5 + [bal("bd", "D", "C"), bal("bd2", "d2", "B"),
                                 EL.elect("ec", "C", ("ba", "bb", "bc", "be", "bd", "bd2"))], "ec", False),
]
R74_CASES += [
    ("K7, a fresh reader (its line takes up no roster): it waits, z not admitted",
     BASE + [S9, admit_z(("p1b", "p2", "p3"), ("S9",))], "az", False, RULE),
    ("the floor of two (KP4): p1 and its device p1b, both seated, are one voice and never meet it: p2 is not removed",
     [SP[1], SP[2], P1B, GF, XF(("p1", "p1b"))], "xf", False, RULE),
    ("the electorate by person (KP4): D is seated only by its device d2, and D's own ballot counts for that member",
     [SD, D2, EG2, EL.LM] + B5 + [bal("bd", "D", "C"), EL.elect("ec", "C", ("ba", "bb", "bc", "be", "bd"))], "ec", True, RULE),
]


# the review r78k: one reading of a count by person (seat.count_persons) at every count. The world: six founding
# members m1 to m4 (moderators), q and q2; m1's device m1b admitted as a member too; m2's device m2b no member; the
# agent's key AG; m1's lone removal x of AG; the members' lift rs on objections. A counted admission az concurrent
# with rs makes two tips over g, so the roster is the fold's (Seats.tips_fold), and the fold reads the lift.
import check_room_keys as CRK
import check_removal_in_force as CRF
G6 = ST.found("g", "m1", ("m1", "m2", "m3", "m4", "q", "q2"), {"moderate": ("m1", "m2", "m3", "m4")},
              cosigners=("m2", "m3", "m4", "q", "q2"))
SM1, SM2 = found("Sm1", "m1"), found("Sm2", "m2")
AM2B = add("am2b", "Sm2", "m2b", ("m2",), ("Sm2",))
LW = [G6, SM1, AM1B, SM2, AM2B, dict(CRK.admit("ab", "m1b", ("m1", "m2", "m3", "m4"), ("g",)), names=("g", "am1b")),
      CRK.admit("ag", "AG", ("m1", "m2", "m3", "m4"), ("ab",), "agent"), CRK.lone("x", "m1", "AG", ("ag",))]
AZ = CRK.admit("az", "z", ("m1", "m2", "m3", "m4"), ("x",))
def lifted(objectors, tip=True):
    os_ = [WN.answer("o_" + k, k, "x", "object", ("x", "am2b")) for k in objectors]
    return LW + os_ + [CRK.lift("rs", "m2", "AG", "x", ("x",), tuple(o["id"] for o in os_))] + ([AZ] if tip else [])
# the count's receipt (CRF's R5): four persons p1 to p4, p1 the one moderator; p1's device p1b admitted as a member;
# p1 removes AG alone and lays moderate down, so the removal stays in force only by the count's receipt
G4 = ST.found("g", "p1", ("p1", "p2", "p3", "p4"), {"moderate": ("p1",)}, cosigners=("p2", "p3", "p4"))
R5D = [G4, SP[1], P1B, dict(CRF.admit("ab", "p1b", ("p1", "p2", "p3"), ("g",)), names=("g", "a1b")),
       CRF.admit("ag", "AG", ("p1", "p2", "p3", "p4"), ("ab",), "agent"), CRF.lone("x", "p1", "AG", ("ag",))]
def receipted(signers):
    return R5D + [CRF.counted_receipt("qc", signers, "x", ("x",)), ST.withdraw("wm", "p1", "g", ("x",), scope="moderate")]
# (name, rows, whether AG holds its agent seat over g)
R78K_CASES = [
    ("KP-A: the fold's lift maps its objections first: m2's device m2b objects for m2; three of the five others, AG re-seated",
     lifted(("m2b", "m3", "m4")), True),
    ("KP-B: the fold's lift takes the author out by person: m1's device m1b, a member, is m1; three of five, AG re-seated",
     lifted(("m2", "m3", "m4")), True),
    ("the seat rule's lift, one tip: the same three of five", lifted(("m2", "m3", "m4"), False), True),
    ("the author's device is the author: m1b's objection is no voice; two of five, AG stays removed",
     lifted(("m1b", "m3", "m4")), False),
    ("KP-C: the count's receipt takes the remover out by person: p1b, a member, is p1; p2 and p3 are two of three, "
     "the removal stands", receipted(("p2", "p3")), False),
    ("KP-C: the remover's device is no voice of the receipt: p1b and p2 are one of three, AG back",
     receipted(("p1b", "p2")), True),
]
# THE SAME TWO COUNTS WITH A KEY THE ROOM HAS SEATED AS A MACHINE among the voices (KEY_KIND.md 5b): m2's device m2b, and p2's device p2b, each
# admitted by the room's count as an agent before the removal. Its objection, and its signature on the receipt, are no voice of its person
AM2S = CRK.admit("as", "m2b", ("m1", "m2", "m3", "m4"), ("ag",), "agent")
def lifted_seated(objectors):
    lw = [r for r in LW if r["id"] != "x"] + [AM2S, CRK.lone("x", "m1", "AG", ("as",))]
    os_ = [WN.answer("o_" + k, k, "x", "object", ("x", "am2b")) for k in objectors]
    return lw + os_ + [CRK.lift("rs", "m2", "AG", "x", ("x",), tuple(o["id"] for o in os_)), AZ]
P2B = add("a2b", "S2", "p2b", ("p2",), ("S2",))
AP2S = CRF.admit("as", "p2b", ("p1", "p3", "p4"), ("ag",), "agent")
def receipted_seated(signers, seated=True):
    r5 = [r for r in R5D if r["id"] != "x"] + [SP[2], P2B] + ([AP2S] if seated else []) + [CRF.lone("x", "p1", "AG", ("as" if seated else "ag",))]
    qc = CRF.counted_receipt("qc", signers, "x", ("x",))
    return r5 + [dict(qc, names=tuple(qc["names"]) + ("a2b",)), ST.withdraw("wm", "p1", "g", ("x",), scope="moderate")]
R78K_CASES += [
    ("the fold's lift: m2b, seated as an agent, objects with m3 and m4: two of the five others, AG stays removed",
     lifted_seated(("m2b", "m3", "m4")), False),
    ("and m2 objects under m2's own key: three of the five others, AG re-seated", lifted_seated(("m2", "m3", "m4")), True),
    ("the count's receipt: p2's device p2b and p3 are two of three, the removal stands", receipted_seated(("p2b", "p3"), seated=False), False),
    ("the same where the room has seated p2b as an agent: it is no voice of p2, one of three, AG back", receipted_seated(("p2b", "p3")), True),
]


def ag_held(rows):
    return "AG" in ST.Seats(CK.concluded(CK.kept(list(ELW.opened(rows))), RULE_W)).holders("agent", "g")


# the opener's own withdrawal (r78k, latent: no window of the table reads it over persons): a table that reads the
# opener's withdrawal over a member count, with its own entry. A key of no person (one that revoked itself) that
# opened the window withdraws it as itself, with no voter needed.
LATENT = "kp:opener_withdraws"
LATENT_SPEC = {"policy": "moderation_action", "counted": "member", "concluder": "member", "opener_says": None,
               "at_once": (("withdraw", "one", "opener", "refused"), ("object", ("more", 1, 2, 2), "others", "refused")),
               "silent": None, "at_close": (), "default": "landed"}
LWB = [r for r in WBASE if r["id"] != "op"] + [WN.opener("op", "p1", LATENT, "gc", ("gc",))]
LWB_DEV = [r for r in WBASE if r["id"] != "op"] + [WN.opener("op", "p1b", LATENT, "gc", ("gc",))]     # p1's device opens it
LREC = ST.offer("rec", "p1", "p1", "registered", "p1", "self", ("op",))
LRV = ST.unseat("rv", "p1", "p1", "registered", "p1", "self", ("rec",))
LATENT_CASES = [
    ("the opener withdraws its own proposal: refused", LWB + [WN.answer("w", "p1", "op", "withdraw", ("op",))], "refused"),
    ("the opener revoked its key, a key of no person, and withdraws: still the opener's own, refused",
     LWB + [LREC, LRV, WN.answer("w", "p1", "op", "withdraw", ("op", "rv"))], "refused"),
    ("another member's withdrawal is none", LWB + [WN.answer("w", "p2", "op", "withdraw", ("op",))], "open"),
    # the opener's own is its PERSON's: any live device of the person that opened it withdraws it (0.7.15; MUTATION
    # opener_withdrawal_by_key: only the key that signed the proposal)
    ("another device of the opener's person withdraws the proposal: the person's own, refused",
     LWB + [WN.answer("w", "p1b", "op", "withdraw", ("op",))], "refused"),
    ("a device opens it and the person's first key withdraws it: refused",
     LWB_DEV + [WN.answer("w", "p1", "op", "withdraw", ("op",))], "refused"),
    ("a device opens it and another person's device withdraws: none",
     LWB_DEV + [WN.answer("w", "p2b", "op", "withdraw", ("op",))], "open"),
]


def latent_outcome(rows):
    WN.WINDOWS[LATENT] = LATENT_SPEC
    try:
        return window_outcome(rows)
    finally:
        WN.WINDOWS.pop(LATENT, None)


# the keys a row reaches, for persist (the node set = audiences o person_keys o nodes_of), over the concluded set
# with no instant. person_keys: a person's live keys, the inverse of persons_of. nodes_of: the node keys an owner
# owns, the inverse of a node's owner-binding.
A1D = add("a1d", "S1", "p1d", ("p1", "p1b"), ("a1c",))
E1D = evict("e1d", "S1", "p1d", ("p1", "p1b", "p1c"), ("a1d",))          # p1d evicted by the roster's count
PKW = [SP[1], P1B, P1C, A1D, E1D]
PREC = ST.offer("prec", "p1", "p1", "registered", "p1", "self")
PRV = ST.unseat("prv", "p1", "p1", "registered", "p1", "self", ("prec", "e1d"))   # p1's genesis key revokes itself
BREC = ST.offer("brec", "p1b", "p1b", "registered", "p1b", "self")
BRV = ST.unseat("brv", "p1b", "p1b", "registered", "p1b", "self", ("brec", "e1d"))  # the device p1b revokes itself
# (name, rows, person, its live keys)
PERSON_KEYS_CASES = [
    ("a person with two live devices and one evicted: its genesis key and the two", PKW, "p1", ["p1", "p1b", "p1c"]),
    ("a device also in another person's roster is a key of two persons: none of p1's", PKW + [SP[2], X1B], "p1",
     ["p1", "p1c"]),
    ("and none of p2's", PKW + [SP[2], X1B], "p2", ["p2"]),
    ("a device that revoked itself is no live key", PKW + [BREC, BRV], "p1", ["p1", "p1c"]),
    ("a person whose genesis key revoked itself in the seat lane keeps its devices (CC 3.3.6.4: nothing is reserved to the "
     "genesis key)", PKW + [PREC, PRV], "p1", ["p1b", "p1c"]),
    ("the same in the key lane", PKW + [CK.row("prk", "revoke", "p1", ("e1d",), key="p1", ra=5)], "p1", ["p1b", "p1c"]),
    ("one key, revoked: no live key", [S, REC, RV], "k1", []),
    ("one key, revoked in the key lane: no live key", [S, CK.row("rvk", "revoke", "k1", ("S",), key="k1", ra=5)], "k1", []),
    ("two keys, the genesis key revoked: the second is the person's", [S, A2, REC, RV], "k1", ["k2"]),
    ("two keys, the genesis key revoked in the key lane", [S, A2, CK.row("rvk", "revoke", "k1", ("a2",), key="k1", ra=5)],
     "k1", ["k2"]),
    ("two keys, the second revoked: the genesis key alone", [S, A2, ST.offer("rec2b", "k2", "k2", "registered", "k2", "self"),
                                                          ST.unseat("rv2b", "k2", "k2", "registered", "k2", "self", ("rec2b", "a2"))],
     "k1", ["k1"]),
    ("three keys, the genesis key revoked: the other two", [S, A2, A3, REC, RV], "k1", ["k2", "k3"]),
    ("three keys, the genesis key revoked in the key lane", [S, A2, A3, CK.row("rvk", "revoke", "k1", ("a3",), key="k1", ra=5)],
     "k1", ["k2", "k3"]),
    ("three keys, two revoked, the genesis key among them: the third", [S, A2, A3, REC, RV,
     ST.offer("rec3b", "k2", "k2", "registered", "k2", "self"),
     ST.unseat("rv3b", "k2", "k2", "registered", "k2", "self", ("rec3b", "a3"))], "k1", ["k3"]),
    ("a key of no roster is its own person", PKW, "zz", ["zz"]),
    ("G5: a genesis key with two key records and one roster: one person, its keys", [S, A2, REC, REC2], "k1",
     ["k1", "k2"]),
    ("G1: a fresh reader holding both rosters waits: no live key", [S, A2, REC, REC2, SX, AX], "k1", []),
]
def bind(i, node, owner, names=()):
    """An owner-binding: the node's offer of the owner seat over its key, the owner's cosignature its consent."""
    return ST.offer(i, node, owner, "owner", node, "self", names, cosigners=(owner,))
NB1, NB2 = bind("nb1", "n1", "o1"), bind("nb2", "n2", "o1")
NUO = ST.unseat("nuo", "o1", "o1", "owner", "n2", "seat", ("nb2",), under="nb2")     # o1 revokes n2's binding
NBU = ST.offer("nbu", "n3", "o1", "owner", "n3", "self")                             # n3's offer o1 never signed
NB4A, NB4B = bind("nb4a", "n4", "o1"), bind("nb4b", "n4", "o2")                       # n4 bound to two owners
NWB = ST.withdraw("nwb", "o1", "nb1", ("nb1",))                                       # o1 withdraws n1's binding
NREC = ST.offer("nrec", "n1", "n1", "registered", "n1", "self")
NRV = ST.unseat("nrv", "n1", "n1", "registered", "n1", "self", ("nrec", "nb1"))       # the node n1 revokes itself
NOA = ST.offer("noa", "n5", "o1", "owner", "n5", "self")
NAC = ST.accept("nac", "o1", "noa")                                                   # o1 accepts n5's offer
NRB = ST.offer("nrb", "n1", "o2", "owner", "n1", "self", ("nb1",), cosigners=("o2",))      # n1 re-bound to o2
NRBU = ST.offer("nrbu", "n1", "o2", "owner", "n1", "self", ("nb1",))                       # o2 has not accepted
# (name, rows, owner, its nodes)
NODES_CASES = [
    ("an owner with two bound nodes", [NB1, NB2], "o1", ["n1", "n2"]),
    ("an owner with two bound nodes, one whose binding the owner revoked", [NB1, NB2, NUO], "o1", ["n1"]),
    ("a binding the owner withdrew binds nothing", [NB1, NB2, NWB], "o1", ["n2"]),
    ("a node's offer the owner never signed binds nothing", [NB1, NBU], "o1", ["n1"]),
    ("the owner's own acceptance binds", [NOA, NAC], "o1", ["n5"]),
    ("a node bound to two live owners is neither's", [NB1, NB4A, NB4B], "o1", ["n1"]),
    ("and not the other's", [NB1, NB4A, NB4B], "o2", []),
    ("a node key that revoked itself is no node of its owner", [NB1, NB2, NREC, NRV], "o1", ["n2"]),
    # the one owner reading (Seats.owner): a re-binding ends the binding before it, a stint and not a rival
    ("a re-binding of n1 to o2 (its offer has o1's in its past): n1 is o2's", [NB1, NB2, NRB], "o2", ["n1"]),
    ("and no longer o1's", [NB1, NB2, NRB], "o1", ["n2"]),
    ("an unaccepted re-binding ends o1's binding: n1 is nobody's yet", [NB1, NB2, NRBU], "o1", ["n2"]),
]

# 0.5.7: does peer node N receive the rows of an audience (persist's question, audience.receives)? The rule is the
# owner_self composition: some key k of the audience has N in owner_self(k), the nodes being nodes_of. receives reads
# it from the node: N, its person's live keys, its live owner (seat.live_owner) and that owner's person's live keys.
# Each world is checked node by node and key by key against the composition; the cases name the answers persist's
# stand-in missed (a node that is itself a person's device; a node a device owns) and a revoked owner.
def rcv_rec(i, k, names=()):
    return ST.offer(i, k, k, "registered", k, "self", tuple(names))
def rcv_rv(i, k, names):
    return ST.unseat(i, k, k, "registered", k, "self", tuple(names))
RW_AG = ST.offer("rag", "AG", "AG", "registered", "AG", "self", identity=("agent",))     # AG, a registered agent
RCV_WORLDS = [
    # p1 with devices p1b and p1c; p2. n1 is bound to the device p1b, n2 to the genesis key p1, n4 to p1 and p2 (two
    # owners: neither's), n6 bound to the agent AG (an agent owns nothing: CC 3.2), n7 to o3, which revoked itself, n9 to the node n2 (one level only: n2's own record is typed `node`, no person's, so n9 has no owner: CC 3.2), and
    # the device p1c is itself a node bound to p2
    ("persons, devices, an agent and owners", [SP[1], P1B, P1C, SP[2], bind("nb1", "n1", "p1b"), bind("nb2", "n2", "p1"),
     bind("nb4a", "n4", "p1"), bind("nb4b", "n4", "p2"), RW_AG, bind("nb6", "n6", "AG", ("rag",)), rcv_rec("o3rec", "o3"),
     bind("nb7", "n7", "o3"), rcv_rv("o3rv", "o3", ("o3rec", "nb7")), bind("nb9", "n9", "n2"),
     bind("nbc", "p1c", "p2"), ST.offer("n2reg", "n2", "n2", "registered", "n2", "self", identity=("node",))]),
    # the device p1b revoked itself: no key of p1's, and the node it owns is nobody's
    ("a device that revoked itself", [SP[1], P1B, P1C, bind("nb1", "n1", "p1b"), bind("nb3", "n3", "p1c"),
     rcv_rec("brec", "p1b", ("nb1",)), rcv_rv("brv", "p1b", ("brec",))]),
    # p1b is a key of two persons (p1's and p2's rosters): no one's key, and the node it owns reaches only p1b; n2 is
    # bound to p1 and revoked itself
    ("a key of two persons and a node that revoked itself", [SP[1], P1B, SP[2], X1B, bind("nb1", "n1", "p1b"),
     bind("nb2", "n2", "p1"), rcv_rec("n2rec", "n2", ("nb2",)), rcv_rv("n2rv", "n2", ("n2rec",))]),
]
# (name, world, audience keys, node, receives)
RCV_CASES = [
    ("a node that is a person's own device receives for that person's genesis key", 0, ["p1"], "p1b", True),
    ("and for the person's other device", 0, ["p1c"], "p1b", True),
    ("a node owned by a device key receives for the person", 0, ["p1"], "n1", True),
    ("and for the person's other device", 0, ["p1c"], "n1", True),
    ("a node owned by the genesis key receives for a device", 0, ["p1b"], "n2", True),
    ("a device that is a node bound to p2 receives for p2", 0, ["p2"], "p1c", True),
    ("a node with two owners receives for neither", 0, ["p1", "p2"], "n4", False),
    # CC 3.2 "Who owns a key": an owner is an adult `user`, and "neither can an agent-role identity" accept for itself;
    # the binding naming AG's registration as an agent concludes nothing, so n6 has no owner (it moved with 0.6)
    ("a node bound to an agent has no owner: it receives for no key through it", 0, ["AG"], "n6", False),
    ("a revoked owner gives no reception through the owner", 0, ["o3"], "n7", False),
    ("a node owned by a node: one level, not the owner's owner", 0, ["p1"], "n9", False),
    ("a node receives for itself", 0, ["n9"], "n9", True),
    ("a node receives for a set holding none of its keys: no", 0, ["p2", "o3", "AG"], "n1", False),
    ("a node owned by a device that revoked itself receives for no key of the person", 1, ["p1", "p1b", "p1c"], "n1",
     False),
    ("a node owned by a live device still receives for the person", 1, ["p1"], "n3", True),
    ("a node owned by a key of two persons receives for neither person", 2, ["p1", "p2"], "n1", False),
    ("but for that key", 2, ["p1b"], "n1", True),
    ("a node that revoked itself receives through no owner", 2, ["p1"], "n2", False),
]
RCV_PLANTS = ("receives_node_person_unread", "receives_owner_person_unread")   # planted in audience
LIVE_OWNER_PLANTS = ("live_owner_revocation_unread",)


def rcv_keys(rows):
    """Every key the rows name: signers, seat holders, cosigners and key objects (not row ids)."""
    ids = {r["id"] for r in rows}
    ks = set()
    for r in rows:
        ks.add(r["signer"]); ks.update(r.get("to", ())); ks.update(r.get("cosigners", ()))
        if isinstance(r.get("obj"), str) and r["obj"] not in ids:
            ks.add(r["obj"])
    return sorted(ks)


def rcv_table(rows):
    """For each key as a node: the keys k with the node in owner_self(k) (the composition, nodes_of the nodes), and
    the keys for which receives answers yes."""
    S = concluded_set(rows)
    person = AU.persons_over(S)
    nodes = lambda x: ST.nodes_of(S, x)
    ks = rcv_keys(rows)
    comp, got = {}, {}
    for n in ks:
        comp[n] = sorted(k for k in ks if n in AU.owner_self(k, person, nodes))
        o = ST.live_owner(S, n)
        got[n] = sorted(k for k in ks if AU.receives(frozenset([k]), n, person, o))
    return comp, got


def rcv_case(c):
    S = concluded_set(RCV_WORLDS[c[1]][1])
    return AU.receives(frozenset(c[2]), c[3], AU.persons_over(S), ST.live_owner(S, c[3]))


def rcv_problems():
    out = []
    for name, rows in RCV_WORLDS:
        comp, got = rcv_table(rows)
        for n in comp:
            if comp[n] != got[n]:
                out.append("%s: node %s receives for %r, the composition %r" % (name, n, got[n], comp[n]))
    for c in RCV_CASES:
        if rcv_case(c) != c[4]:
            out.append("%s: got %r, expected %r" % (c[0], not c[4], c[4]))
    return out


def concluded_set(rows):
    return CK.concluded(CK.kept(list(rows)), RULE)

# the review r95 (G33: an eviction ends a key AS THE PERSON'S): p1's devices p1b and p1c evict its genesis key p1
# from S1. The person is its identity p1, which the room still seats; only a live key of S1 speaks for it, so the
# evicted p1 is no voice of it (and its own rows are a bare key's), while a live device still is
EVG = evict("evg", "S1", "p1", ("p1b", "p1c"), ("a1c",))
GREC = ST.offer("grec", "p1", "p1", "registered", "p1", "self", ("evg",))     # the evicted p1's own key record
R74_CASES += [
    ("r95 P1b: p1's genesis key evicted from its own roster by its devices: the evicted p1, p2 and p3 are two voices "
     "of four, z is not admitted", BASE + [P1C, EVG, admit_z(("p1", "p2", "p3"), ("evg",))], "az", False, RULE),
    ("r95 P1c (control): an evicted device p1b, p2 and p3 are two voices of four",
     BASE + [P1C, EV1B, admit_z(("p1b", "p2", "p3"), ("e1b",))], "az", False, RULE),
    ("r95: after the genesis key's eviction a live device p1b still votes as the person p1: three of four",
     BASE + [P1C, EVG, admit_z(("p1b", "p2", "p3"), ("evg",))], "az", True, RULE),
    ("r95: the evicted genesis key's own self-signed key record concludes, as a bare key's",
     BASE + [P1C, EVG, GREC], "grec", True, RULE),
    # confirmed by the Constitution: no exemption for the first key; the identity outlives its genesis key
    ("the genesis key's yes counts (D8, the target's yes is a voice): p1 and p1b are one voice of three keys, and it evicts p1 when its other devices stay",
     [SP[1], P1B, P1C, evict("evg", "S1", "p1", ("p1", "p1b"), ("a1c",))], "evg", True, RULE),
    ("and p1b and p1c, two of three, evict it", [SP[1], P1B, P1C, evict("evg", "S1", "p1", ("p1b", "p1c"), ("a1c",))],
     "evg", True, RULE),
    ("the one-key residual: a roster whose only live key is the genesis key cannot evict it",
     [SP[1], evict("evg", "S1", "p1", ("p1",), ("S1",))], "evg", False, RULE),
    ("one row naming all three keys of the list as targets, all three approving: it concludes nothing",
     [SP[1], P1B, P1C, dict(evict("evall", "S1", "p1", ("p1", "p1b", "p1c"), ("a1c",)), to=("p1", "p1b", "p1c"), cuts=ST._slots(("p1", "p1b", "p1c"), "self", "S1"))],
     "evall", False, RULE),
]
R74_CASES += [
    # CC 3.3.6.4: a change of a list names the answers its head landed by in `refs.also.cites`: on a change they are parents, in its
    # past (a waiting row's `cites` alone are references). The wire form: `names` holds them too.
    ("a change on a landed head names the answers it landed by in cites: they are in its past and it counts",
     [S, A2, A3, add("p4", "S", "k4", ("k1",), ("a3",)), R("w2", "answer", "k2", ("p4",), of="p4", says="assent", obj="S"), R("w3", "answer", "k3", ("p4",), of="p4", says="assent", obj="S"),
      dict(add("p5", "S", "k5", ("k1", "k2", "k3"), ("p4",)), names=("p4", "w2", "w3"), cites=("w2", "w3"))], "p5", True, RULE),
]
CASES += [
    ("r95: the genesis key its devices evicted, at a row naming the eviction: no person (a bare key)",
     [S, A2, A3, ST.unseat("eg1", "k2", "k1", "self", "S", "group", ("a3",), head=("a3",), policy="self_roster_evict",
                           counted="self", cosigners=("k3",)), at(("eg1",))], "k1", None),
]

# the review r96 (G1, ruled): ONE SELF ROSTER PER IDENTITY. p1's devices p1b and p1c evict p1 from S1; a second
# founding by p1 is a rival and concludes nothing, so p1 neither re-founds itself nor adds a device that way; only S1's
# own counted re-admission restores it. Two foundings neither in the other's past: a reader holding both waits.
GA1C = add("a1c", "S1", "p1c", ("p1", "p1b"), ("a1b",))
GW = [SP[1], SP[2], SP[3], SP[4], P1B, dict(GC, names=("a1b", "S2", "S3", "S4")), GA1C]
GEV = evict("evg", "S1", "p1", ("p1b", "p1c"), ("a1c",))
S1N = dict(found("S1n", "p1"), names=("evg",))                  # p1 founds again after its eviction
GAN = add("an", "S1n", "p1n", ("p1",), ("S1n",))                  # and adds a device to it alone
S1P = dict(found("S1n", "p1"), names=("a1c",))                  # p1 founds a second roster before its eviction
S1C = found("S1n", "p1")                                          # a second founding concurrent with S1's line
GRE = add("re", "S1", "p1", ("p1b", "p1c"), ("evg",))            # S1's own count re-admits p1
GS = found("S", "g1")
GD1 = add("d1", "S", "k1", ("g1",), ("S",))                       # a two-key roster: g1 and its device k1
R74_CASES += [
    ("r96 E2: after its eviction p1 founds a second roster S1n: a rival founding, it concludes nothing",
     GW + [GEV, S1N], "S1n", False, RULE),
    ("r96 E2: and p1, p2 and p3 are two voices of four: z is not admitted",
     GW + [GEV, S1N, admit_z(("p1", "p2", "p3"), ("evg", "S1n"))], "az", False, RULE),
    ("r96 E3: a device p1 adds to the rival roster is seated nowhere", GW + [GEV, S1N, GAN], "an", False, RULE),
    ("r96 E3: and p1n, p2 and p3 are two voices of four", GW + [GEV, S1N, GAN, admit_z(("p1n", "p2", "p3"), ("an",))],
     "az", False, RULE),
    ("r96: the pre-emptive device add: p1 founds S1n before its eviction (S1 in its past): refused, and its device too",
     GW + [S1P, GAN, GEV], "an", False, RULE),
    ("r96: a second founding concurrent with S1: a reader holding both waits, so the device p1n speaks for no one",
     GW + [S1C, GAN, admit_z(("p1n", "p2", "p3"), ("an", "a1c"))], "az", False, RULE),
    ("r96: and p1 itself, of two rival rosters, waits too", GW + [S1C, GAN, admit_z(("p1", "p2", "p3"), ("an", "a1c"))],
     "az", False, RULE),
    ("r96 E4 (D9): the roster's own counted re-admission does not restore the first key p1: an admission that names it as its head concludes nothing",
     GW + [GEV, GRE, admit_z(("p1", "p2", "p3"), ("re",))], "az", False, RULE),
    # a two-key roster by the COUNT: the key evicted is no voice, so neither key evicts the other this way (the lone
    # path, below, does where the other key is silent)
    ("r96 V1: a two-key roster: the device k1 alone cannot evict the genesis key g1",
     [GS, GD1, evict("v", "S", "g1", ("k1",), ("d1",))], "v", False, RULE),
    ("r96 V2: nor g1 alone a stolen device k1", [GS, GD1, evict("v", "S", "k1", ("g1",), ("d1",))], "v", False, RULE),
]
PERSON_KEYS_CASES += [
    ("r96: after p1's eviction and its rival founding, p1's live keys are its two devices", GW + [GEV, S1N], "p1",
     ["p1b", "p1c"]),
]
# the review r99 (D1): rivals are judged in the judged row's own past. A founding names nothing, so a stolen genesis
# key's bare founding S1r is concurrent with S1; the row's past takes up S1 (rows name it or are counted over it) and
# not S1r, so S1 stays the person's roster and the honest devices still speak. A row whose past takes up both waits.
RIV = found("S1r", "p1")
RIVH = ST.cosign("hh", "p1b", "hh", ("S1", "S1r"))                     # a row naming both foundings
R74_CASES += [
    ("r99 D1: the evicted p1's bare founding S1r concludes (nothing in its past)", GW + [GEV, RIV], "S1r", True, RULE),
    ("r99 D2, a fresh reader (its line takes up no roster): it waits, z not admitted", GW + [GEV, RIV,
     admit_z(("p1b", "p2", "p3"), ("evg", "S1r"))], "az", False, RULE),
    ("r99 D4, a fresh reader (its line takes up no roster): it waits, z not admitted", GW + [GEV, RIV, RIVH, admit_z(("p1b", "p2", "p3"), ("evg", "hh"))], "az",
     False, RULE),
    ("r99 D5: the devices are no keys of the rival roster, so their eviction of p1 from it does not conclude",
     GW + [GEV, RIV, evict("evr", "S1r", "p1", ("p1b", "p1c"), ("S1r",))], "evr", False, RULE),
    ("r99 D6, a fresh reader (its line takes up no roster): it waits, z not admitted",
     GW + [RIV, admit_z(("p1b", "p2", "p3"), ("a1c", "S1r"))], "az", False, RULE),
    ("r99 D7, fresh reader: it waits, so p1, p2 and p3 are two of four", GW + [RIV, admit_z(("p1", "p2", "p3"), ("a1c", "S1r"))], "az", False, RULE),
]
R74_CASES += [
    ("r99 drift: a family founding by p1 (scope self, group_kind family) after S1 is no self roster, so no rival: it "
     "concludes", GW + [dict(found("F1", "p1"), names=("a1c",), group_kind="family")], "F1", True, RULE),
]
# the review r99 part 2 (D8 to D10): TAKEN UP means COUNTED by a live voice of the identity, so one thief row naming
# its rival stalls nothing; a thief's counted row on the rival takes it up only while the thief is a live voice
RT = ST.cosign("t", "p1", "t", ("S1r",))                                 # the thief names only its rival
RT2 = ST.cosign("t2", "p1", "t2", ("S1r", "a1c"))                       # names its rival and the honest roster's head
RTA = add("ta", "S1r", "p1x", ("p1",), ("S1r",))
RIVD = ST.offer("S1d", "p1", ("p1", "p1x"), "self", "@", "self", cosigners=("p1x",))   # a rival seating p1x                         # the thief's counted addition on its rival
R74_CASES += [
    ("r99 D8, a fresh reader (its line takes up no roster): it waits, z not admitted",
     GW + [GEV, RIV, RT, admit_z(("p1b", "p2", "p3"), ("evg", "t"))], "az", False, RULE),
    ("r99 D9, a fresh reader (its line takes up no roster): it waits, z not admitted", GW + [GEV, RIV, RT2, admit_z(("p1b", "p2", "p3"), ("evg", "t2"))], "az",
     False, RULE),
    ("r99 D10, a fresh reader (its line takes up no roster): it waits, z not admitted",
     GW + [RIV, RT2, admit_z(("p1b", "p2", "p3"), ("a1c", "t2"))], "az", False, RULE),
    ("r99c T1, a fresh reader (its line takes up no roster): it waits, z not admitted", GW + [RIV, RTA, admit_z(("p1b", "p2", "p3"), ("a1c", "ta"))], "az", False, RULE),
    ("r99c T1, fresh reader: the thief's device p1x speaks for no one", GW + [RIV, RTA, admit_z(("p1x", "p2", "p3"), ("a1c", "ta"))],
     "az", False, RULE),
    ("r100 X-like: a rival founding cosigned by a thief's own device: a fresh reader waits",
     GW + [RIVD, admit_z(("p1b", "p2", "p3"), ("a1c", "S1d"))], "az", False, RULE),
    ("r99 Y3-like, a fresh reader (its line takes up no roster): it waits, z not admitted",
     GW + [GEV, RIV, RTA, admit_z(("p1b", "p2", "p3"), ("evg", "ta"))], "az", False, RULE),
]
# the review r99c (T3, T4): a two-key person g1 (stolen) and k1. The thief founds Sr and adds its own device by its
# count. A fresh reader holding both waits; a reader whose line took up S reads S (LINE_CASES): the two-key stalemate
# stands, with no muting.
TGR = ST.offer("gr", "g1", ("g1", "m2", "m3", "m4"), "member", "@", "self", cosigners=("m2", "m3", "m4"), names=("d1",))
TRV = found("Sr", "g1")
TTX = add("tx2", "Sr", "x9", ("g1",), ("Sr",))
def tadm(signers, names):
    return ST.offer("az", signers[0], "z", "member", "gr", "group", ("gr",) + tuple(names), head=("gr",),
                    policy="community_invite", cosigners=tuple(signers[1:]) + ("z",))
TB = [GS, GD1, TGR, TRV, TTX]
R74_CASES += [
    ("r99c T3, a fresh reader (its line takes up no roster): it waits, z not admitted",
     TB + [tadm(("k1", "m2", "m3"), ("tx2",))], "az", False, RULE),
    ("r99c T3, fresh reader: it waits, so the thief's device x9 is no voice",
     TB + [tadm(("x9", "m2", "m3"), ("tx2",))], "az", False, RULE),
    ("r99c T3, fresh reader: x9 naming its own rival changes nothing: x9 is no voice", TB + [R("xn", "note", "x9", ("tx2",)), tadm(("x9", "m2", "m3"), ("xn",))], "az", False, RULE),
    ("r99c T3, fresh reader: g1 waits with its identity: g1, m2 and m3 are two of four",
     TB + [tadm(("g1", "m2", "m3"), ("tx2",))], "az", False, RULE),
    ("r99c: an honest single founding is unaffected: g1, m2 and m3 admit z", [GS, GD1, TGR, tadm(("g1", "m2", "m3"), ("d1",))],
     "az", True, RULE),
    ("the residual: a fresh reader holding only the rival (S not held) holds one founding, and reads it: g1, m2, m3 "
     "admit z",
     [TRV, TTX, ST.offer("gr", "g1", ("g1", "m2", "m3", "m4"), "member", "@", "self", cosigners=("m2", "m3", "m4"),
                         names=("tx2",)), tadm(("g1", "m2", "m3"), ("tx2",))], "az", True, RULE),
]
WINDOW_CASES += [
    ("r99c T4: k1 lone-evicts g1 and the thief objects: open (the target's objection is no voice, nothing is refused; as a row of the target it stops the one-day path)",
     TB + [WN.opener("op", "k1", "self_roster_evict", "S", ("d1",), target="g1"), WN.answer("og", "g1", "op", "object", ("op",)),
           WN.receipt("r", "k1", "op", 0), WN.landing("L", "k1", "op", "r", "landed", WN.secs("self_roster_evict"), ("og",))],
     "open"),
]
PERSON_KEYS_CASES += [
    ("the ruling of 2026-12-16: the only key proposes its own removal and the window lands: the list is not emptied, the key stays",
     [GS, WN.opener("op", "g1", "self_roster_evict", "S", ("S",), target="g1"), WN.receipt("r", "g1", "op", 0),
      WN.landing("L", "g1", "op", "r", "landed", WN.secs("self_roster_evict"), ())], "g1", ["g1"]),
    ("r99 D3, the reader's line: a fresh reader holding the rival waits: no live key", GW + [GEV, RIV], "p1", []),
]
# the lone path in a two-key roster (CC 4.5.13; Eric's correction): one key proposes the other's eviction, and after
# the window it LANDS unless the other key, the whole of "the other members" and a voice here, objects within it.
# That covers a lost or dead device; an active stolen key that objects blocks its own eviction, and two live keys
# proposing against each other, each objecting, stalemate.
EW = WN.secs("self_roster_evict")
def lone_evict(opener, target, objects, pid="op", tag=""):
    rows = [WN.opener(pid, opener, "self_roster_evict", "S", ("d1",), target=target)]
    if objects:
        rows.append(WN.answer("ob" + tag, target, pid, "object", (pid,)))
    rows += [WN.receipt("r" + tag, opener, pid, 0),
             WN.landing("L" + tag, opener, pid, "r" + tag, "landed", EW, ("ob" + tag,) if objects else ())]
    return rows
WINDOW_CASES += [
    ("two keys: k1 proposes evicting g1, and g1 is silent through the window: the eviction lands",
     [GS, GD1] + lone_evict("k1", "g1", False), "landed"),
    ("two keys: the same with g1 objecting within the window: open", [GS, GD1] + lone_evict("k1", "g1", True),
     "open"),
    ("two keys proposing against each other, each objecting: neither lands (k1's proposal)",
     [GS, GD1] + lone_evict("k1", "g1", True) + lone_evict("g1", "k1", True, "op2", "2"), "open"),
    ("and g1's proposal", [GS, GD1] + lone_evict("g1", "k1", True) + lone_evict("k1", "g1", True, "op2", "2"), "open"),
]

# a landed lone-path eviction TAKES EFFECT (one ends reading): after k1's proposal lands with g1 silent, g1 is out of
# the roster, no voice of the person, no live key of it, and its later rows read as a bare key's; k1 alone is the
# person
LANDED = [GS, GD1] + lone_evict("k1", "g1", False)
LNOTE = R("ln", "note", "g1", ("L",))                                     # g1's own row after the landing
LNOTE_K = R("lk", "note", "k1", ("L",))
AW = WN.secs("self_roster_add")
AOP = dict(WN.opener("opa", "k1", "self_roster_add", "S", ("d1",)), to=("k2",), cosigners=("k2",))   # k2 signs it
AOP_NC = dict(WN.opener("opa", "k1", "self_roster_add", "S", ("d1",)), to=("k2",))                   # k2 does not
ADDED = [GS, GD1, AOP, WN.receipt("ra", "k1", "opa", 0), WN.landing("La", "k1", "opa", "ra", "landed", AW)]
ADDED_T = [GS, GD1, dict(WN.opener("opa", "k1", "self_roster_add", "S", ("d1",), target="k2"), cosigners=("k2",)),
           WN.receipt("ra", "k1", "opa", 0), WN.landing("La", "k1", "opa", "ra", "landed", AW)]
ADDED_NC = [GS, GD1, AOP_NC, WN.receipt("ra", "k1", "opa", 0), WN.landing("La", "k1", "opa", "ra", "landed", AW)]
def R3ADD(objectors):
    rows = [dict(WN.opener("op", "p1", "self_roster_add", "S1", ("a1c",), target="k9"), to=("k9",), cosigners=("k9",))]
    rows += [WN.answer("o" + o, o, "op", "object", ("op",)) for o in objectors]
    return rows + [WN.receipt("r", "p1", "op", 0),
                   WN.landing("L", "p1", "op", "r", "landed", AW, tuple("o" + o for o in objectors))]


def landed_state(rows):
    return CK.concluded(CK.kept(list(rows)), RULE_W)
# (name, rows, what is read, want)
LANDED_CASES = [
    # the ruling of 2026-12-16: a removal that would leave a device list with nobody on it concludes nothing, by any path
    ("the lone path: the only key proposes its own removal, silent through the day: the window lands, no eviction stands",
     [GS, WN.opener("op", "g1", "self_roster_evict", "S", ("S",), target="g1"), WN.receipt("r", "g1", "op", 0),
      WN.landing("L", "g1", "op", "r", "landed", EW, ())], lambda S_: len(ST.landed_evictions(S_, S_.Cs)), 0),
    ("the lone path: two keys, one's removal leaves the other: the eviction stands",
     [GS, GD1] + lone_evict("k1", "g1", False), lambda S_: len(ST.landed_evictions(S_, S_.Cs)), 1),
    # r106 PG1: the person map reads a key's own revocation in EITHER lane (key_end.revocations over key_end.key_ends)
    ("r106 PG1: the genesis key revoked in the key lane: its device still speaks for the person (CC 3.3.6.4: nothing is "
     "reserved to the genesis key)",
     [S, A2, CK.row("rvk", "revoke", "k1", ("S",), key="k1", ra=5)], lambda S_: ST.rep_of(list(S_.Cs), "k2"), "k1"),
    ("a device that revoked itself in the key lane speaks for no one",
     [S, A2, CK.row("rvk2", "revoke", "k2", ("a2",), key="k2", ra=5)], lambda S_: ST.rep_of(list(S_.Cs), "k2"), None),
    ("and the revoked genesis key itself speaks for no one",
     [S, A2, CK.row("rvk", "revoke", "k1", ("S",), key="k1", ra=5)], lambda S_: ST.rep_of(list(S_.Cs), "k1"), None),
    ("the seat lane's revocation of the genesis key: the device speaks for the person",
     [S, A2, REC, RV], lambda S_: ST.rep_of(list(S_.Cs), "k2"), "k1"),
    ("and a person of one key that revokes it has no voice", [S, REC, RV], lambda S_: ST.rep_of(list(S_.Cs), "k1"), None),
    ("and with no revocation the device speaks for its person", [S, A2], lambda S_: ST.rep_of(list(S_.Cs), "k2"), "k1"),
    ("the landed eviction ends g1's seat: the roster's live keys", LANDED,
     lambda S: sorted(ST.Seats(S).holders("self", "S")), ["k1"]),
    ("the evicted g1 is no voice of the person", LANDED, lambda S: ST.rep_of(list(S.Cs), "g1"), None),
    ("person_keys excludes it: k1 alone is the person's", LANDED, lambda S: sorted(ST.person_keys(S, "g1")), ["k1"]),
    ("g1's own later row reads as a bare key's: no person", LANDED + [LNOTE], lambda S: ST.person_of(S, "ln", "g1"), None),
    ("and k1's later row is the person's", LANDED + [LNOTE_K], lambda S: ST.person_of(S, "lk", "k1"), "g1"),
    ("an eviction the target objected to is refused and ends nothing", [GS, GD1] + lone_evict("k1", "g1", True),
     lambda S: sorted(ST.Seats(S).holders("self", "S")), ["g1", "k1"]),
    # g1's row concurrent with the landing recounts the proposal: the target is no longer silent, so it is contested and
    # g1 stays seated (CC 3.3.6.4, "Recount")
    ("a row of g1 concurrent with the landing: the proposal is contested and g1 stays the person's",
     LANDED + [R("lc", "note", "g1", ("r",))], lambda S: ST.person_of(S, "lc", "g1"), "g1"),
    # the add twin: a landed self_roster_add seats its key, which consented (its own approving answer)
    ("the add twin: k1's proposal to add k2 (k2 signing it) lands: k2 is a live key of the person",
     ADDED, lambda S: sorted(ST.person_keys(S, "g1")), ["g1", "k1", "k2"]),
    ("0.6.12: a second lone-path addition of k2, seated at the head it names, is no roster change: only the first lands",
     ADDED + [dict(WN.opener("opb", "k1", "self_roster_add", "S", ("La",)), to=("k2",), cosigners=("k2",)),
              WN.receipt("rb", "k1", "opb", 0), WN.landing("Lb", "k1", "opb", "rb", "landed", AW)],
     lambda S: [L["id"] for L, _, _, _ in ST.landed_adds(S, S.Cs)], ["La"]),
    ("and k2's later row is the person's", ADDED + [R("k2n", "note", "k2", ("La",))],
     lambda S: ST.person_of(S, "k2n", "k2"), "g1"),
    ("after the landed eviction k1 alone is the roster: its addition of k3 at the landing, its head, concludes",
     LANDED + [add("d3", "S", "k3", ("k1",), ("L",))], lambda S: ST.stands(S, "d3"), True),
    ("and g1, evicted, adds nothing", LANDED + [add("d3", "S", "k3", ("g1",), ("L",))], lambda S: ST.stands(S, "d3"),
     False),
    ("r99 M1: two concurrent lone-path evictions of each other, both silent, are contested: neither lands",
     [GS, GD1] + lone_evict("k1", "g1", False) + lone_evict("g1", "k1", False, "op2", "2"),
     lambda S: sorted(ST.Seats(S).holders("self", "S")), ["g1", "k1"]),
    # R3, the text (CC 3.3.6.4, a stated cost: "One objection of two others does not stop a lone addition... only a
    # strict majority of the others refuses it. That is weaker than the eviction"): a live thief genesis key lone-adds
    # its own key k9 to the honest roster S1. The residual, stated (the Constitution, for 0.5.0; to the steward after
    # the tag): "a holder of one key of three that adds a key while one other is silent holds half the roster, and no count or lone path removes it"
    ("R3 (CC 3.3.6.4, a stated cost): the live thief p1 lone-adds k9 to S1, no objection: k9 is a key of p1",
     GW + R3ADD(()), lambda S: sorted(ST.person_keys(S, "p1")), ["k9", "p1", "p1b", "p1c"]),
    ("R3: one objection of the two others does not stop it", GW + R3ADD(("p1b",)),
     lambda S: sorted(ST.person_keys(S, "p1")), ["k9", "p1", "p1b", "p1c"]),
    ("R3: a strict majority of the others (both) refuses it", GW + R3ADD(("p1b", "p1c")),
     lambda S: sorted(ST.person_keys(S, "p1")), ["p1", "p1b", "p1c"]),
    ("one shape: an addition opener naming its key by `target` alone, with no `to`, seats nothing",
     ADDED_T, lambda S: sorted(ST.Seats(S).holders("self", "S")), ["g1", "k1"]),
    ("a landed addition without the new key's own consent seats nothing", ADDED_NC,
     lambda S: sorted(ST.Seats(S).holders("self", "S")), ["g1", "k1"]),
]

# THE READER'S LINE (ruled): a reader's roster for an identity is the founding its line takes up (checkpoint.takes_up);
# a rival founding concludes nothing for that reader, and neither does everything built on it; neither or both taken up
# is a wait. The genesis key keeps its voice on the taken-up roster, as any key does, until that roster evicts it.
# Readers: p4, whose line took up S1 (the room's founding it cosigned names a1b); None, a fresh reader; x, whose line
# took up only the cosigned rival S1r; m4 in the two-key world (the room's founding names d1).
LEVT = evict("evt", "S1", "p1", ("p1b", "p1c"), ("a1c",))
LRX = ST.offer("S1r", "p1", ("p1", "x"), "self", "@", "self", cosigners=("x",))     # a rival cosigned by a thief key x
LT = ST.cosign("t", "x", "t", ("S1r", "a1c"))
LTX = add("tx", "S1r", "y", ("p1", "x"), ("S1r",))
LTXa = add("txa", "S1r", "y", ("p1", "x"), ("S1r", "evt"))
LTXx = add("txx", "S1r", "y", ("x",), ("S1r", "evt"))
LH = ("p1b", "p2", "p3")
LWORLD = {
    "X1": GW + [LRX, admit_z(LH, ("a1c",))], "X2": GW + [LRX, admit_z(LH, ("a1c", "S1r"))],
    "X3": GW + [LRX, LT, admit_z(LH, ("t",))], "X4": GW + [LRX, LEVT, admit_z(LH, ("evt", "S1r"))],
    "X5": GW + [LRX, admit_z(("x", "p2", "p3"), ("S1r", "a1c"))],
    "Y3": GW + [LRX, LTX, LEVT, admit_z(LH, ("evt", "tx"))], "Y5": GW + [LRX, LEVT, LTXa, admit_z(LH, ("txa",))],
    "Y6": GW + [LRX, LEVT, LTXx, admit_z(LH, ("txx",))], "Y6 (y signs)": GW + [LRX, LEVT, LTXx, admit_z(("y", "p2", "p3"), ("txx",))],
    "D2": GW + [GEV, RIV, admit_z(LH, ("evg", "S1r"))], "D4": GW + [GEV, RIV, RIVH, admit_z(LH, ("evg", "hh"))],
    "D6": GW + [RIV, admit_z(LH, ("a1c", "S1r"))], "D7": GW + [RIV, admit_z(("p1", "p2", "p3"), ("a1c", "S1r"))],
    "D8": GW + [GEV, RIV, RT, admit_z(LH, ("evg", "t"))], "D9": GW + [GEV, RIV, RT2, admit_z(LH, ("evg", "t2"))],
    "D10": GW + [RIV, RT2, admit_z(LH, ("a1c", "t2"))],
    "T1": GW + [RIV, RTA, admit_z(LH, ("a1c", "ta"))], "T1 (p1x signs)": GW + [RIV, RTA, admit_z(("p1x", "p2", "p3"), ("a1c", "ta"))],
    "T2": GW + [RIV, RTA, GEV, admit_z(LH, ("evg", "ta"))],
    "T3": TB + [tadm(("k1", "m2", "m3"), ("tx2",))], "T3 (g1 signs)": TB + [tadm(("g1", "m2", "m3"), ("tx2",))],
    "T3 (x9 signs)": TB + [tadm(("x9", "m2", "m3"), ("tx2",))],
}
# (case, reader, whether z is admitted for it)
LWANT = [("X1", "p4", True), ("X1", None, True), ("X1", "x", False), ("X2", "p4", True), ("X2", None, False),
         ("X3", "p4", True), ("X3", None, False), ("X4", "p4", True), ("X4", None, False), ("X5", "p4", False),
         ("X5", None, False), ("X5", "x", True), ("Y3", "p4", True), ("Y3", None, False), ("Y5", "p4", True),
         ("Y5", None, False), ("Y6", "p4", True), ("Y6", None, False), ("Y6 (y signs)", "p4", False),
         ("D2", "p4", True), ("D2", None, False), ("D4", "p4", True), ("D6", "p4", True), ("D7", "p4", True),
         ("D7", None, False), ("D8", "p4", True), ("D9", "p4", True), ("D10", "p4", True), ("D10", None, False),
         ("T1", "p4", True), ("T1", None, False), ("T1 (p1x signs)", "p4", False), ("T2", "p4", True),
         ("T3", "m4", True), ("T3", None, False), ("T3 (g1 signs)", "m4", True), ("T3 (x9 signs)", "m4", False),
         ("T3 (x9 signs)", "x9", True)]
# the restore case (the Constitution's cost case): a one-key identity g restores its genesis key onto a fresh install
# and founds Sg2 before fetching its roster Sg. "The re-founding concludes nothing for readers on the first roster; the
# genesis key's voice there is unchanged; a fresh reader holding both waits."
RSg, RSg2 = found("Sg", "g"), found("Sg2", "g")
RRM = ST.offer("rm", "g", ("g", "m2", "m3", "m4"), "member", "@", "self", cosigners=("m2", "m3", "m4"), names=("Sg",))
RADM = ST.offer("az", "g", "z", "member", "rm", "group", ("rm", "Sg2"), head=("rm",), policy="community_invite",
                cosigners=("m2", "m3", "z"))
LWORLD["restore"] = [RSg, RRM, RSg2, RADM]
# the line in its ORDER (r100r): the earliest taking-up rows fix the roster; a later row over the rival takes up
# nothing. p4's first taking-up row is the room's founding gc (S1 in its past)
LN4 = R("n4", "note", "p4", ("S1r", "gc", "p4n"))          # a tip-following note, naming p4's own previous row
LV4 = R("v4", "note", "p4", ("S1r",))                      # a row naming only the rival, concurrent with gc
LZ4 = admit_z(("p1b", "p2", "p4"), ("a1c", "S1r"))          # p4 cosigns the admission itself (P3)
LM4N = R("m4n", "note", "m4", ("tx2", "gr", "m4r"))
LQ1, LQ2 = R("q1", "note", "q", ("a1c",)), R("q2", "note", "q", ("S1r",))   # q's two concurrent first rows
LWORLD.update({
    "P1": GW + [LRX, LN4, admit_z(LH, ("a1c", "S1r", "n4"))], "P1'": GW + [LRX, LN4, admit_z(LH, ("a1c", "S1r"))],
    "P2": GW + [LRX, LV4, admit_z(LH, ("a1c", "S1r"))], "P3": GW + [LRX, LZ4],
    "T6": TB + [LM4N, tadm(("k1", "m2", "m3"), ("tx2",))],
    "Q": GW + [LRX, LQ1, LQ2, admit_z(LH, ("a1c", "S1r"))],
})
# P2: v4 names only the rival, not p4's own earlier row gc: an honest client's rows always have its own last row in
# their past, so a reader row omitting it is the reader's own self-fork, and waiting is the honest answer (ruled)
LSD = R("sd", "note", "p1", ("S1r",), cosigners=("p4",))     # the thief's row CLAIMING p4 as a cosigner (R2)
LWORLD["R2"] = GW + [LRX, LSD, admit_z(LH, ("a1c", "S1r"))]
LWANT += [("P1", "p4", True), ("P1'", "p4", True), ("P2", "p4", False), ("P3", "p4", True), ("P3", None, False),
          ("T6", "m4", True), ("Q", "q", False), ("Q", "p4", True),
          # R2 (r101, the safer form): the line reads the reader's own signed rows and the seat rows whose voice it is,
          # never another signer's claimed cosigners on any other row: the thief's note claiming p4 seeds nothing
          ("R2", "p4", True),
          # S5, S6: a thief's seat row that concludes nothing, listing p4 as a cosigner, seeds nothing
          ("S5", "p4", True), ("S6", "p4", True)]
# a seat row's voice through a cosign row (seat.voices): q4, a member of a second room G2 only, cosigns its counted
# admission ra2 by a cosign row naming G2's head; the cosign row reaches no founding of p1, the seat row (naming a1c)
# reaches S1: q4's line takes up S1 through its voice on the concluded seat row
LG2 = ST.offer("G2", "p2", ("p2", "p3", "q4"), "member", "@", "self", cosigners=("p3", "q4"))
LCQ = ST.cosign("cq4", "q4", "ra2", ("G2",))
LRA2 = ST.offer("ra2", "p2", "w", "member", "G2", "group", ("G2", "cq4", "a1c"), head=("G2",), policy="community_invite",
                cosigners=("p3", "w"))
LWORLD["V"] = GW + [LRX, LG2, LCQ, LRA2, admit_z(LH, ("a1c", "S1r"))]
# STRICT own_row (review-48 R2s): q4's only rows are its cosign row, which reaches no founding; the seat row it is a
# voice of is not its own row, so q4 has no line and waits
LWANT += [("V", "q4", False)]
# review-48 R2s: X's self-conferred offer over its own object (it concludes on X's word alone) lists p4 as a cosigner
# and names the rival: no row of p4's line, so p4's line takes up S1 and p4 admits
LWORLD["R2s"] = GW + [LRX, ST.offer("ox", "X", "X2", "member", "X", "self", ("S1r",), cosigners=("p4",)),
                      admit_z(LH, ("a1c", "S1r"))]
LWANT += [("R2s", "p4", True)]
LWORLD["S5"] = GW + [LRX, ST.offer("sdo", "p1", "zz", "member", "gc", "group", ("S1r",), head=("S1r",),
                                   policy="community_invite", cosigners=("p4", "zz")), admit_z(LH, ("a1c", "S1r"))]
LWORLD["S6"] = GW + [LRX, ST.unseat("sdu", "p1", "p2", "member", "gc", "group", ("S1r",), head=("S1r",),
                                    policy="community_remove", cosigners=("p4",)), admit_z(LH, ("a1c", "S1r"))]
LWANT += [("restore", "m4", True), ("restore", None, False)]
# a reader that signs the count itself names its own previous row in it (an honest client, ADOPTING): x and x9
LWORLD["X5 (x names its own row)"] = GW + [LRX, R("xn", "note", "x", ("S1r",)),
                                         admit_z(("x", "p2", "p3"), ("S1r", "a1c", "xn"))]
LWORLD["T3 (x9 signs, naming its own row)"] = TB + [R("x9n", "note", "x9", ("tx2",)), tadm(("x9", "m2", "m3"), ("tx2", "x9n"))]
LWORLD["restore (m4's row)"] = [RSg, RRM, RSg2, R("m4r", "note", "m4", ("rm",)), RADM]
LWANT = [(k, rd, w) for k, rd, w in LWANT if (k, rd) not in (("X5", "x"), ("T3 (x9 signs)", "x9"), ("restore", "m4"))]
LWANT += [("X5 (x names its own row)", "x", True), ("T3 (x9 signs, naming its own row)", "x9", True),
          ("restore (m4's row)", "m4", True),
          # STRICT own_row: x's cosignature on the rival founding is no row of its own; its own rows are xn and the
          # count it signs, which names a1c and omits xn: two first rows reaching both foundings, a wait (P2's rule)
          ("X5", "x", False)]
# each reader's own first row (a reader's line is only the rows it signed itself, r101 R2): p4 and m4 acknowledge
# their rooms, x and x9 the rivals they hold; q's own rows are in its world
READER_ROW = {"p4": R("p4n", "note", "p4", ("gc",)), "m4": R("m4r", "note", "m4", ("gr",)),
              "x": R("xn", "note", "x", ("S1r",)), "x9": R("x9n", "note", "x9", ("tx2",))}
def with_reader(rows, rd):
    extra = READER_ROW.get(rd)
    return list(rows) + ([extra] if extra is not None and all(r["id"] != extra["id"] for r in rows) else [])
LINE_CASES = [("r100 %s, %s" % (k, "a fresh reader" if rd is None else "reader " + rd), with_reader(LWORLD[k], rd), rd,
               "az", w) for k, rd, w in LWANT]


def line_concludes(rows, reader, rid, kv=None):
    if kv is not None: ST.KEY_VIEW.append(kv)
    try:
        S = CK.concluded(CK.kept(list(rows)), RULE)
        R = ST.reader_state(S, reader) if reader is not None else S
        return bool(R.C.get(rid))
    finally:
        if kv is not None: ST.KEY_VIEW.pop()


# K1 on the person lane (the ruling, at the line fold): the reader's own rows seed its roster line only where its key
# stands, by the key view the reader passes. A thief holding p4's stolen key writes a row naming the rival S1r,
# concurrent with p4's revocation of that key: the key view does not count p4's signature there, so the row takes up
# no founding and p4's line still takes up S1; with no key view passed, the thief's row seeds the line and p4 waits.
# (The key view here stands in for key_end's reading of the revocation: it counts p4's signature on every row but tn.)
_TN = ST.R("tn", "note", "p4", ("S1r",))
_KV_UNCOUNTED = (("tn", "p4"),)                 # the key view's table: the (row, key) signatures it does not count
_KV_THIEF = lambda rid, k: (rid, k) not in _KV_UNCOUNTED
KV_LINE_CASES = [
    ("K1 on the line: the thief's row with p4's revoked key, the key view passed: p4's line takes up S1, z admitted",
     with_reader(LWORLD["P1"], "p4") + [_TN], "p4", "az", True, _KV_THIEF),
    ("K1 on the line: the same rows with no key view: the thief's row seeds the line, p4 waits",
     with_reader(LWORLD["P1"], "p4") + [_TN], "p4", "az", False, None),
    # the seat lane alone (no key view: seat_lane_ends_ok): the thief's row is concurrent with p4's own registered
    # self-unseat, which names only p4's honest row: the row is no row of p4's line, and p4's line takes up S1
    ("K1 on the line with no key view: p4's registered self-unseat names p4n; the thief's concurrent row is cut",
     with_reader(LWORLD["P1"], "p4") + [_TN, ST.unseat("up4", "p4", "p4", "registered", "p4", "self", ("p4n",))],
     "p4", "az", True, None),
]

# THE ONE agent recognition (seat.agent_keys / registered_agents): an agent is recognised by its agent seat over any
# room or by its agent registration, whatever scope it was admitted under. AG registers as an agent and is admitted as
# a member: it is still no voice (not even as a device of m1's roster) and in no count's base
AGG = ST.found("g", "m1", ("m1", "m2", "m3", "m4"), {"moderate": ("m1", "m2", "m3", "m4")}, cosigners=("m2", "m3", "m4"))
AGRAG = ST.offer("rag", "AG", "AG", "registered", "AG", "self", identity=("agent",))
AGAM = dict(CRK.admit("am", "AG", ("m1", "m2", "m3"), ("g",)), names=("g", "rag"))
def agadm(signers, extra=()):
    return ST.offer("ay", signers[0], "y", "member", "g", "group", ("am",) + tuple(extra), head=("am",),
                    policy="community_invite", cosigners=tuple(signers[1:]) + ("y",))
AGS1, AGA1 = found("Sm1", "m1"), add("aAG", "Sm1", "AG", ("m1",), ("Sm1",))
R74_CASES += [
    ("an agent registered but admitted as member is still no voice: AG (also m1's device), m2 and m3 do not admit y",
     [AGG, AGRAG, AGS1, AGA1, AGAM, agadm(("AG", "m2", "m3"), ("aAG",))], "ay", False, RULE),
    ("and it is in no count's base: m1, m2 and m3 are three of the four persons, and admit y",
     [AGG, AGRAG, AGAM, agadm(("m1", "m2", "m3"))], "ay", True, RULE),
]

# A KEY THE ROOM HAS SEATED AS A MACHINE SIGNS THERE AS ITSELF (KEY_KIND.md 5b; the Constitution's reading of 2026-12-31 for CC 4.5.4 "in no
# count and in no base of any count" and CC 4.5.13 "its consent and no voice"). A key that a row in the past of a row has seated in that row's
# room as a machine gives the row nothing under a person's name, whether or not that seat still stands; in a room that never seated it so it
# is read by its place on the list. World 1 is KP5's room above (AG holds an `agent` seat, and m1 put AG on m1's own list by a row that names
# no record of AG); world 2 the room just above (AG admitted as a member by a row that has AG's agent record in its past). Each answer is
# written from that sentence.
def admit_at(i, head, signers, extra=()):
    return ST.offer(i, signers[0], "y", "member", "g", "group", tuple(head) + tuple(extra), head=tuple(head),
                    policy="community_invite", cosigners=tuple(signers[1:]) + ("y",))
W1AG = CR.PV + [SM, AAG]
W2AG = [AGG, AGRAG, AGS1, AGA1, AGAM]
XAM = CRK.remove("xm", "AG", ("m1", "m2", "m3"), ("am",))                    # the room's count removes AG's member seat (world 2)
R74_CASES += [
    ("world 1 after a moderator's lone removal of AG: a removal gives the removed key no person's voice: AG, m2 and m3 are two of five",
     W1AG + [CR.XL, admit_at("ay", ("x",), ("AG", "m2", "m3"), ("Sm1", "aAG"))], "ay", False, CR.RULE),
    ("world 1 after the room's counted removal of AG: the same",
     W1AG + [CR.XA, admit_at("ay", ("xa",), ("AG", "m2", "m3"), ("Sm1", "aAG"))], "ay", False, CR.RULE),
    ("world 1 after AG laid its agent's seat down: the same (the key's own leaving gives it no person's voice either)",
     W1AG + [CR.WAG, admit_at("ay", ("ag",), ("AG", "m2", "m3"), ("Sm1", "aAG", "wag"))], "ay", False, CR.RULE),
    ("world 1 after AG's own resignation, a row that names no target: the same (no end of the stay gives the voice back, whatever its shape)",
     W1AG + [ST.resignation("rs", "AG", "g", ("ag",), ("ag",)), admit_at("ay", ("ag",), ("AG", "m2", "m3"), ("Sm1", "aAG", "rs"))], "ay", False,
     CR.RULE),
    ("world 1, an admission at the head before AG was seated, AG's seating not in its past: the row is read by the list, AG is m1's voice, "
     "and AG, m2 and m3 are three of five",
     W1AG + [admit_at("ay", ("aq",), ("AG", "m2", "m3"), ("Sm1", "aAG"))], "ay", True, CR.RULE),
    ("world 1, and m1's other device signs with m2 and m3: the person keeps their voice under another key: three of five",
     W1AG + [AM1B, admit_at("ay", ("ag",), ("m1b", "m2", "m3"), ("Sm1", "aAG", "am1b"))], "ay", True, CR.RULE),
    ("world 2 after the room's counted removal of AG's member seat: AG, m2 and m3 are two of four",
     W2AG + [XAM, admit_at("ay", ("xm",), ("AG", "m2", "m3"), ("aAG",))], "ay", False, RULE),
    ("a room that never seated AG: AG is m1's device there by its place on the list, whatever seat it holds in another room: AG, m2 and "
     "m3 are three of four",
     W2AG + [ST.found("h", "m1", ("m1", "m2", "m3", "m4"), {"moderate": ("m1",)}, cosigners=("m2", "m3", "m4")),
             ST.offer("hy", "AG", "y", "member", "h", "group", ("h", "aAG", "am"), head=("h",), policy="community_invite",
                      cosigners=("m2", "m3", "y"))], "hy", True, RULE),
]
# THE BASE STAYS BY THE LIST. World 1, and the room's count also admits AG as a member, by a row that names no record of AG: a person's place,
# and by the list m1's own (one member with m1's seat). Then AG lays its agent's seat down. The room has seated AG as a machine, so AG casts
# no vote, neither m1's nor one of its own for that seat; m1 speaks under m1's own key, and the room has five persons, never six
AMG = ST.offer("am", "m1", "AG", "member", "g", "group", ("ag",), head=("ag",), policy="community_invite", cosigners=("m2", "m3", "AG"))
WAGM = ST.withdraw("wag", "AG", "ag", ("ag", "am"))
W1BOTH = W1AG + [AMG, WAGM]
_both = lambda signers: admit_at("ay", ("am",), signers, ("Sm1", "aAG", "wag"))
R74_CASES += [
    ("world 1, AG also admitted as a member and its agent's seat laid down: m1, m2 and m3 are three of five (AG's member seat is m1's by "
     "the list, no sixth member)", W1BOTH + [_both(("m1", "m2", "m3"))], "ay", True, CR.RULE),
    ("the same room: AG, m2 and m3 are two of five (AG casts no vote for that seat)", W1BOTH + [_both(("AG", "m2", "m3"))], "ay", False, CR.RULE),
    ("the same room: AG, m1 and m2 are two of five (AG and m1 are not two voices)", W1BOTH + [_both(("AG", "m1", "m2"))], "ay", False, CR.RULE),
    ("the same room: m1, AG, m2 and m3 are three of five", W1BOTH + [_both(("m1", "AG", "m2", "m3"))], "ay", True, CR.RULE),
    ("the same four, and AG puts it forward: a member puts an admission forward, and AG uses no member's seat there (KEY_IN_ROOM.md 3)",
     W1BOTH + [_both(("AG", "m1", "m2", "m3"))], "ay", False, CR.RULE),
]

# A LIFT'S OBJECTIONS are read the same way. A moderator removes the agent AG alone. AG2, a key on m3's own list (the add names no record of
# it), objects with m2 and m4. Where the room's count has seated AG2 as an agent, its objection is no voice of m3
SM3 = found("Sm3", "m3")
AAG2 = add("aAG2", "Sm3", "AG2", ("m3",), ("Sm3",))
AG2S = CR.admit("ag2", "AG2", ("m1", "m2", "m3"), ("ag",), "agent")
def lift_ag2(seated, objectors):
    x = CR.lone("x", "m1", "AG", ("ag2" if seated else "ag",))
    objs = [WN.answer("o_" + k, k, "x", "object", ("x", "aAG2")) for k in objectors]
    return CR.PV + [SM3, AAG2] + ([AG2S] if seated else []) + [x] + objs + [CR.lift("rs", "m2", "AG", "x", ("x",), tuple(o["id"] for o in objs))]
R74_CASES += [
    ("a lift's objections: m3's device AG2 objects with m2 and m4: three of the four others, and they lift",
     lift_ag2(False, ("AG2", "m2", "m4")), "rs", True, CR.RULE),
    ("the same where the room's count has seated AG2 as an agent: its objection is no voice of m3, so m2 and m4 are two of the four others, "
     "short", lift_ag2(True, ("AG2", "m2", "m4")), "rs", False, CR.RULE),
    ("and m3 objects under m3's own key: three of the four others, and they lift", lift_ag2(True, ("m3", "m2", "m4")), "rs", True, CR.RULE),
]

# an agent typed ONLY by its owner-binding's target_kind (CC 8.3.4: the one kind reading, registered_agents): the same room, no registered record
AGBIND = ST.offer("bagk", "AG", "m1", "owner", "AG", "self", ("g",), cosigners=("m1",), target_kind="agent")
AGBINDW = ST.withdraw("bagkw", "m1", "bagk", ("bagk",))
AGAMB = dict(AGAM, names=("g", "bagk"))
R74_CASES += [
    ("an agent known only by its owner-binding, admitted as a member, is no voice: AG, m2 and m3 do not admit y",
     [AGG, AGBIND, AGAMB, agadm(("AG", "m2", "m3"))], "ay", False, RULE),
    ("and it is in no count's base: m1, m2 and m3 are three of the four persons, and admit y",
     [AGG, AGBIND, AGAMB, agadm(("m1", "m2", "m3"))], "ay", True, RULE),
    ("the same with the binding withdrawn: the key is still an agent's, still in no base",
     [AGG, AGBIND, AGBINDW, AGAMB, agadm(("m1", "m2", "m3"), ("bagkw",))], "ay", True, RULE),
    ("control, the agent typed by nothing: AG is a person in the base (three of five), and m1, m2 and m3 do not admit y",
     [AGG, AGAMB, agadm(("m1", "m2", "m3"))], "ay", False, RULE),
]


# 0.5.1 (review-48 r120): a voice's roster of room keys (founding scope `key`, CC 3.1.3.2) names the voice by its first
# room key v1, as a self roster names its person by its genesis key. Its first key evicted is no voice of it, and
# person_keys drops it, as for a person's evicted genesis key; a later key evicted, and the same rows under `self`,
# are unchanged. A room seats three voices by their first keys (v1, w1, u1); community_invite needs two of three.
VR = lambda sc: [found("V", "v1", sc), add("av2", "V", "v2", ("v1",), ("V",), sc), add("av3", "V", "v3", ("v1", "v2"), ("av2",), sc)]
VE1 = lambda sc: evict("ve1", "V", "v1", ("v2", "v3"), ("av3",), sc)
VE3 = lambda sc: evict("ve3", "V", "v3", ("v1", "v2"), ("av3",), sc)
VW, VU = found("VW", "w1", "key"), found("VU", "u1", "key")
VG = ST.offer("vg", "v1", ("v1", "w1", "u1"), "member", "@", "self", ("V", "VW", "VU"), cosigners=("w1", "u1"))
def vadmit(signers, names):
    return ST.offer("vz", signers[0], "z", "member", "vg", "group", ("vg",) + tuple(names), head=("vg",),
                    policy="community_invite", cosigners=tuple(signers[1:]) + ("z",))
PERSON_KEYS_CASES += [
    ("0.5.1 a voice's roster: its first room key and the two it added", VR("key"), "v1", ["v1", "v2", "v3"]),
    ("0.5.1 a voice's first room key evicted by its other two: no live key of the voice", VR("key") + [VE1("key")], "v1",
     ["v2", "v3"]),
    ("0.5.1 a voice's later room key evicted: unchanged, the first key and the other", VR("key") + [VE3("key")], "v1",
     ["v1", "v2"]),
    ("0.5.1 the same eviction of the first key under scope `self`: unchanged", VR("self") + [VE1("self")], "v1",
     ["v2", "v3"]),
]
CASES += [
    ("0.5.1 a voice's evicted first room key, at a row naming the eviction: no voice", VR("key") + [VE1("key"), at(("ve1",))],
     "v1", None),
    ("0.5.1 and its other room key speaks for the voice", VR("key") + [VE1("key"), at(("ve1",))], "v2", "v1"),
]
COUNT_CASES += [
    ("0.5.1 a room seating three voices: the first keys of two of them admit z: met",
     VR("key") + [VW, VU, VG, vadmit(("v1", "w1"), ("av3",))], "vz", True),
    ("0.5.1 a voice's evicted first room key is no voice of it: v1 and w1 do not admit z",
     VR("key") + [VE1("key"), VW, VU, VG, vadmit(("v1", "w1"), ("ve1",))], "vz", False),
    ("0.5.1 the voice's live room key speaks for it: v2 and w1 admit z",
     VR("key") + [VE1("key"), VW, VU, VG, vadmit(("v2", "w1"), ("ve1",))], "vz", True),
]


# 0.5.2 (the Constitution's ruling of 2026-11-30, text owed): "A room key whose seat has ended is not seated again ...
# The person returns only under a new room key." Scope `key` is final over a voice: a re-add of an evicted room key with
# the eviction in its past concludes nothing; a new key added there concludes; the same re-add under a self roster
# (`self`) concludes. A re-add concurrent with the eviction concludes by the rule (finality is by past, as for `member`),
# and the eviction's cut voids it: the key is not live (person_keys).
def vreadd(i, k, heads, sc):
    return add(i, "V", k, ("v1", "v2"), heads, sc)


COUNT_CASES += [
    ("0.5.2 a voice re-adds its evicted room key with the eviction in its past: nothing",
     VR("key") + [VE3("key"), vreadd("rv3", "v3", ("ve3",), "key")], "rv3", False),
    ("0.5.2 the voice adds a new room key after the eviction: concludes",
     VR("key") + [VE3("key"), vreadd("rv4", "v4", ("ve3",), "key")], "rv4", True),
    ("0.5.2 a self roster re-adds its evicted key: concludes (finality is the voice's)",
     VR("self") + [VE3("self"), vreadd("rv3", "v3", ("ve3",), "self")], "rv3", True),
    ("0.5.2 a voice's re-add concurrent with the eviction (not in its past): concludes, as for `member`",
     VR("key") + [VE3("key"), vreadd("rv3", "v3", ("av3",), "key")], "rv3", True),
]
PERSON_KEYS_CASES += [
    ("0.5.2 and the eviction's cut voids that concurrent re-add: the voice's live keys are v1 and v2",
     VR("key") + [VE3("key"), vreadd("rv3", "v3", ("av3",), "key")], "v1", ["v1", "v2"]),
]


# KEY_IN_ROOM.md section 12 (lane-leaves): a FURTHER room key leaves its voice by its own withdrawal, CC 3.1.3.2: "Its seat in the voice is ended by the voice's own
# count or by the key's own withdrawal", and of every end: "In a private room a room key whose seat has ended is not seated again. This holds of every
# end of the seat, a resignation included." The withdrawal is of the occurrence that seats the key (B) or of the key's own `key:record` (C, ruled
# 2026-11-30); nobody else's withdrawal ends it, and a person's list (scope `self`) keeps its seat ("a seat in a self roster ends only by the roster's count").
KL_REC2 = ST.offer("rec2", "v2", "v2", "registered", "v2", "self")
KL_REC3 = ST.offer("rec3", "v3", "v3", "registered", "v3", "self")
KL_WR3 = ST.withdraw("wr3", "v3", "rec3", ("rec3", "av3"))                  # C: v3 withdraws its own record, the seat in its past
KL_WO3 = ST.withdraw("wo3", "v3", "av3", ("av3",))                           # B: v3 withdraws the occurrence that seats it
KL_WX = ST.withdraw("wx", "v2", "rec3", ("rec3", "av3"))                     # another key withdraws v3's record
KL_WV2 = ST.withdraw("wv2", "v3", "rec2", ("rec2", "av2", "av3"))            # v3 withdraws v2's record
KL_SELF = [S, A2, ST.offer("rc2", "k2", "k2", "registered", "k2", "self"), ST.withdraw("wsx", "k2", "rc2", ("rc2", "a2"))]   # a person's list
def kl_readd(k, wid, heads=("av3",)):
    return dict(add("rv", "V", k, ("v1", "v2"), heads, "key"), names=tuple(heads) + ((wid,) if wid else ()))
PERSON_KEYS_CASES += [
    ("KL C: a further room key withdraws its own key:record: it is no key of the voice", VR("key") + [KL_REC3, KL_WR3], "v1", ["v1", "v2"]),
    ("KL B: a further room key withdraws the occurrence that seats it: the same", VR("key") + [KL_WO3], "v1", ["v1", "v2"]),
    ("KL C: another key's withdrawal of its record ends nothing", VR("key") + [KL_REC3, KL_WX], "v1", ["v1", "v2", "v3"]),
    ("KL C: a key's withdrawal of another key's record ends neither seat", VR("key") + [KL_REC2, KL_WV2], "v1", ["v1", "v2", "v3"]),
    ("KL C: a key of a person's list withdrawing its own record keeps its seat (CC 3.3.6.4)", KL_SELF, "k1", ["k1", "k2"]),
]
CASES += [
    ("KL C: a row with the withdrawal of its own record in its past: the key speaks for nobody", VR("key") + [KL_REC3, KL_WR3, at(("wr3",))], "v3", None),
    ("KL C: a row beside the withdrawal: the voice's (ancestry, never instantly)", VR("key") + [KL_REC3, KL_WR3, at(("av3",))], "v3", "v1"),
    ("KL C: and the voice's other keys speak as before", VR("key") + [KL_REC3, KL_WR3, at(("wr3",))], "v2", "v1"),
    ("KL B: a row with the withdrawal of the occurrence in its past: nobody's", VR("key") + [KL_WO3, at(("wo3",))], "v3", None),
]
COUNT_CASES += [
    ("KL C: the voice re-adds the key after its own withdrawal of its record: nothing (every end of the seat)",
     VR("key") + [KL_REC3, KL_WR3, kl_readd("v3", "wr3")], "rv", False),
    ("KL B: the same after its withdrawal of the occurrence: nothing", VR("key") + [KL_WO3, kl_readd("v3", "wo3")], "rv", False),
    ("KL C: a new key added after the withdrawal concludes", VR("key") + [KL_REC3, KL_WR3, kl_readd("v4", "wr3")], "rv", True),
    ("KL C: a re-add beside the withdrawal (not in its past) concludes, as beside an eviction", VR("key") + [KL_REC3, KL_WR3, kl_readd("v3", None)], "rv", True),
]

# 0.5.2 (the Constitution's ruling of 2026-11-30, text owed): "An agent's voice seats no further key by its own count."
# An agent's voice is a founding row of scope `key` whose `identity` says `agent` (the mark a `registered` offer
# carries): any add under it concludes nothing. A person's voice adds as before, and the agent's one key is read as
# before (its voice's live key; the room's count over the voices unchanged: the mark is read on the add only).
VAG = dict(found("VA", "a1", "key"), identity=("agent",))
VAGW = dict(found("VW", "w1", "key"), identity=("agent",))      # the room's second voice, an agent's

# 0.6 (lane G; persist's private-room question, found by the Server's test): in a private room the audience holds ROOM
# keys. A room key maps through the ONE persons reading (Persons::voice, person_keys) to its VOICE (the identity reference
# of its first room key, CC 3.1.3.2), read from the rows: its seat in the voice's roster (scope `key`). Not to the
# PERSON behind the voice: "the statement that a voice is a given person's is the binding. It is never a row" (CC 3.1.3.2,
# "The binding"), and a key record's `author` is the voice, so no row names the person and no reading may. receives then
# says yes for a room key of the voice, and for a node room key a room key of the voice owns in the room (an in-room
# owner-binding, a row); a node's own key, a device's node key, is in no row of the room's, so it is no one's.
# The world: V (v1, v2, v3; v3 evicted), the agent voice VA (a1) with a node room key nra it owns, the voice VW (w1),
# a node room key nr2 owned by v2, one owned by the evicted v3, and a stranger x9.
RCV_WORLDS += [
    ("a private room: voices of room keys, an agent's voice, in-room owned node keys",
     VR("key") + [VE3("key"), VW, VAG, bind("nbr2", "nr2", "v2"), bind("nbr3", "nr3", "v3"), bind("nbra", "nra", "a1")]),
    ("a private room whose voice evicted its first room key",
     VR("key") + [VE1("key"), bind("nbr2", "nr2", "v2"), bind("nbr1", "nr1", "v1")]),
]
RW = len(RCV_WORLDS) - 2
RCV_CASES += [
    ("a room key of a voice receives for another room key of its voice", RW, ["v1"], "v2", True),
    ("and for the voice's first key", RW, ["v2"], "v1", True),
    ("a node room key a room key owns receives for the voice's other room key", RW, ["v1"], "nr2", True),
    ("and for the owner's own room key", RW, ["v2"], "nr2", True),
    ("a room key whose seat in its voice ended is no key of the voice: the voice's key does not reach it", RW, ["v1"], "v3",
     False),
    ("and it does not reach the voice's key", RW, ["v3"], "v1", False),
    ("but it reaches itself", RW, ["v3"], "v3", True),
    ("a node room key owned by the ended room key reaches neither the voice's keys", RW, ["v1", "v2"], "nr3", False),
    # (an agent owns nothing, CC 3.2 "Who owns a key"; up to 0.15.0 the scenario's presentation gave the agent's key a `user` record, and it owned)
    ("an agent's room key is no owner: a node room key bound to it receives for no key through it", RW, ["a1"], "nra", False),
    ("and no person's room key reaches the agent's", RW, ["v1", "w1"], "a1", False),
    ("another voice's room key does not reach this voice", RW, ["w1"], "v1", False),
    ("and not its owned node key", RW, ["w1"], "nr2", False),
    ("a stranger key receives for no voice", RW, ["v1", "v2", "w1", "a1"], "x9", False),
    ("a device node key no row of the room names: no link to the person behind a voice (the binding is no row)", RW,
     ["v1", "v2", "v3"], "dev1", False),
    ("a voice's evicted FIRST room key is no voice's: the others do not reach it", RW + 1, ["v2", "v3"], "v1", False),
    ("and it does not reach the others", RW + 1, ["v1"], "v2", False),
    ("the node room key it owns reaches no key of the voice", RW + 1, ["v2", "v3"], "nr1", False),
    ("the voice's other room keys still reach each other", RW + 1, ["v3"], "v2", True),
    ("and the node room key owned by one of them", RW + 1, ["v3"], "nr2", True),
]
COUNT_CASES += [
    ("0.5.2 an agent's voice adds a second room key: nothing", [VAG, add("aa2", "VA", "a2", ("a1",), ("VA",), "key")],
     "aa2", False),
    ("0.5.2 a person's voice adds a second room key: concludes", VR("key"), "av2", True),
    ("0.5.5 an agent's voice in the room is in no count: the first keys of a person's voice and an agent's do not "
     "admit z (one voice of the two persons)", VR("key") + [VAGW, VU, VG, vadmit(("v1", "w1"), ("av3",))], "vz", False),
]
PERSON_KEYS_CASES += [
    ("0.5.2 an agent's voice after a refused add: its one key", [VAG, add("aa2", "VA", "a2", ("a1",), ("VA",), "key")],
     "a1", ["a1"]),
]


# 0.5.5 (the Constitution's ruling of 28 November for identity rooms, extended to private rooms 2026-11-30): counts are
# over persons, and an agent's key is out before the key-to-person map. In a private room an agent's voice is SEATED and
# speaks, and is in no count, as voter or as counted over (seat.registered_agents reads the mark on the voice's founding
# row through agent_voice_founding, the one reading is_agent_voice shares). A private room of two persons' voices (p1,
# q1) and an agent's (a1), each named by its one room key.
VP, VQ = found("VP", "p1", "key"), found("VQ", "q1", "key")
GA = ST.offer("ga", "p1", ("p1", "q1", "a1"), "member", "@", "self", ("VP", "VQ", "VA"), cosigners=("q1", "a1"),
              membership="private")
GA_BASE = [VP, VQ, VAG, GA]


def gadmit(signers):
    return ST.offer("gz", signers[0], "z", "member", "ga", "group", ("ga",), head=("ga",), policy="community_invite",
                    cosigners=tuple(signers[1:]) + ("z",))


def gremove(signers, who):
    return ST.unseat("gx", signers[0], who, "member", "ga", "group", ("ga",), head=("ga",), policy="community_remove",
                     cosigners=tuple(signers[1:]))


OWN_ADD = ST.offer("oa2", "a1", "a2", "key", "VA", "self", ("VA",), cosigners=("a2",))   # the founding key's own add
COUNT_CASES += [
    # the voice's own count no longer reaches an agent's voice (its one key is in no count), so is_agent_voice is
    # shown by the founding key's own add, which a person's voice concludes
    ("0.5.5 an agent's voice's founding key adds a second room key on its own signature: nothing", [VAG, OWN_ADD],
     "oa2", False),
    ("0.5.5 a person's voice's founding key adds a second room key on its own signature: concludes",
     [found("VA", "a1", "key"), OWN_ADD], "oa2", True),
    ("0.5.5 a private room of two persons and an agent: the agent's voice is seated (the founding concludes)", GA_BASE,
     "ga", True),
    ("0.5.5 one person and the agent do not admit z (one voice of two persons; the agent counted would make two of "
     "three)", GA_BASE + [gadmit(("p1", "a1"))], "gz", False),
    ("0.5.5 the agent alone does not admit z", GA_BASE + [gadmit(("a1",))], "gz", False),
    ("0.5.5 the two persons admit z", GA_BASE + [gadmit(("p1", "q1"))], "gz", True),
    ("0.5.5 one person and the agent do not remove the other person (one voice, under the floor of two)",
     GA_BASE + [gremove(("p1", "a1"), "q1")], "gx", False),
    ("0.5.5 the two persons remove the agent's voice", GA_BASE + [gremove(("p1", "q1"), "a1")], "gx", True),
]
CASES += [
    ("0.5.5 the agent's room key speaks as its own key (an agent's, never a person's)", GA_BASE + [at(("ga",))], "a1",
     "a1"),
]
# 0.5.5 (the Constitution's answer of 2026-11-30, CC 4.5.4): a room an agent founds alone is refused (its `moderate`
# is unheld: an agent holds a duty only with its owner's signature on the record). Ruled sufficient: a community's
# founding record no person signs concludes nothing, an identity room's (a registered agent) and a private room's (an
# agent's voice) alike. The owner requirement is on the DUTY, not the founding: with any person signing (here p1), the
# room is founded, the person is the base and holds `moderate`, and the agent is a member with no duty.
GP = ST.offer("gp", "a1", ("a1",), "member", "@", "self", ("VA",), membership="private")
RAGI = ST.offer("rgi", "AI", "AI", "registered", "AI", "self", identity=("agent",))
GI = ST.offer("gi", "AI", ("AI",), "member", "@", "self", ("rgi",))
GO = ST.found("go", "a1", ("a1", "p1"), {"moderate": ("p1",)}, cosigners=("p1",), names=("VA", "VP"), membership="private")


def goadmit(signers):
    return ST.offer("goz", signers[0], "z", "member", "go", "group", ("go",), head=("go",), policy="community_invite",
                    cosigners=tuple(signers[1:]) + ("z",))


COUNT_CASES += [
    ("0.5.5 a private room an agent's voice founds alone: refused", [VAG, GP], "gp", False),
    ("0.5.5 an identity room a registered agent founds alone: refused", [RAGI, GI], "gi", False),
    ("0.5.5 a private room an agent's voice founds with its owner's room key signing: founded", [VAG, VP, GO], "go", True),
    ("0.5.5 and the owner's voice is the base: it admits z alone", [VAG, VP, GO, goadmit(("p1",))], "goz", True),
    ("0.5.5 and the agent alone admits no one", [VAG, VP, GO, goadmit(("a1",))], "goz", False),
]


# 0.5.5 (ruled): a room whose only remaining duty holder is an agent's key LOCKS (CC 4.5.4 (v): no live duty holder).
# The record names a person and the agent for `moderate`, the agent's owner not a signer: the agent holds no duty, so
# the person is the LONE holder and confers `review` alone; once the person lays `moderate` down, the agent is the
# only one named, holds nothing, and its lone conferral concludes nothing (the room is locked). A private room (an
# agent's voice) and an identity room (a registered agent) alike.
GL = ST.found("gl", "p1", ("p1", "q1", "a1"), {"moderate": ("p1", "a1")}, cosigners=("q1", "a1"),
              names=("VA", "VP", "VQ"), membership="private")
GL_BASE, GL_DOWN = [VAG, VP, VQ, GL], ST.withdraw("lp", "p1", "gl", ("gl",), scope="moderate")
RAGL = ST.offer("rag", "AG", "AG", "registered", "AG", "self", identity=("agent",))
GLI = ST.found("gli", "P", ("P", "Q", "AG"), {"moderate": ("P", "AG")}, cosigners=("Q", "AG"), names=("rag",))
GLI_BASE, GLI_DOWN = [RAGL, GLI], ST.withdraw("lpi", "P", "gli", ("gli",), scope="moderate")


def lconfer(i, by, to, obj, names):
    return ST.offer(i, by, to, "review", obj, "self", names, cosigners=(to,))


COUNT_CASES += [
    ("0.5.5 private: the agent named for moderate holds nothing, so the person is the lone holder and confers review",
     GL_BASE + [lconfer("cr", "p1", "q1", "gl", ("gl",))], "cr", True),
    ("0.5.5 private: the person lays moderate down, the agent is the only one named: the room locks, its conferral is "
     "nothing", GL_BASE + [GL_DOWN, lconfer("cr", "a1", "q1", "gl", ("lp",))], "cr", False),
    ("0.5.5 identity: the agent named for moderate holds nothing, so the person is the lone holder and confers review",
     GLI_BASE + [lconfer("cri", "P", "Q", "gli", ("gli",))], "cri", True),
    ("0.5.5 identity: the person lays moderate down, the agent is the only one named: the room locks, its conferral "
     "is nothing", GLI_BASE + [GLI_DOWN, lconfer("cri", "AG", "Q", "gli", ("lpi",))], "cri", False),
]


# 0.6.12 (CC 3.3.6.4, the Constitution's ruling of 2026-12-02): an addition is the proposer's occurrence (one live roster
# key authors it, the new key cosigns it), an eviction the proposer's revocation; every other roster key votes by an
# answer row (`objection:assent:v1` / `objection:raised:v1`, `refs.answers` the proposal, over the roster). The change
# LANDS at a reading whose past holds the proposal and the assents, once a strict majority of the roster at the head it
# names approves, the proposer counted: no clock, no concluder, no landing row. A strict majority of the OTHERS raising
# refuses it at once. A key counts once however it speaks; a row naming a seated key is no roster change.
def ans(i, signer, p, says, roster="S"):
    """An answer row: signer's `objection:{says}` over the roster, naming proposal p."""
    return R(i, "answer", signer, (p,), of=p, says=says, obj=roster)


def nm(r, *ids):
    """Row r also naming rows (the answers that landed its head, which a row naming a head holds)."""
    return dict(r, names=tuple(dict.fromkeys(tuple(r["names"]) + ids)))


def answer_state(rows):
    return CK.concluded(CK.kept(list(ELW.opened(rows))), RULE)


def stand_of(S, rid):
    return ST.quorum_standing(S.Cs, lambda i: S.anc[i], S.by[rid]) if S.C.get(rid) else "unconcluded"


# a roster k1 (genesis), k2 (added alone at one key: landed at once), k3 (added by k1, k2's assent); every later row naming
# q3 as head names the answer that landed it
Q2 = [S, A2]
Q3 = [S, A2, add("q3", "S", "k3", ("k1",), ("a2",)), ans("n2", "k2", "q3", "assent")]
P4 = nm(add("p4", "S", "k4", ("k1",), ("q3",)), "n2")                           # k1 proposes k4 over three keys
E3 = nm(evict("e3", "S", "k3", ("k1",), ("q3",)), "n2")                          # k1 proposes to evict k3
Q5 = Q3 + [nm(add("q4", "S", "k4", ("k1",), ("q3",)), "n2"), ans("n3", "k3", "q4", "assent"),
           nm(add("q5", "S", "k5", ("k1",), ("q4",)), "n2", "n3"), ans("n4", "k2", "q5", "assent"), ans("n5", "k3", "q5", "assent")]
P6 = nm(add("p6", "S", "k6", ("k1",), ("q5",)), "n2", "n3", "n4", "n5")          # k1 proposes k6 over five keys
ANSWER_CASES = [
    # (name, rows, proposal, outcome)
    ("a one-key roster adds at once: the proposer is the whole roster", [S, A2], "a2", "landed"),
    ("a pair: the proposer alone is one of two, open", Q2 + [add("p3", "S", "k3", ("k1",), ("a2",))], "p3", "open"),
    ("a pair lands at once on one assent (both keys)",
     Q2 + [add("p3", "S", "k3", ("k1",), ("a2",)), ans("w", "k2", "p3", "assent")], "p3", "landed"),
    ("a pair: the other key's raised refuses it at once",
     Q2 + [add("p3", "S", "k3", ("k1",), ("a2",)), ans("w", "k2", "p3", "raised")], "p3", "refused"),
    ("three keys: the proposer and one assent are two of three, landed", Q3 + [P4, ans("w", "k3", "p4", "assent")], "p4", "landed"),
    ("three keys: no assent, open", Q3 + [P4], "p4", "open"),
    ("three keys: one of the two others raising is not a strict majority of them, open",
     Q3 + [P4, ans("w", "k3", "p4", "raised")], "p4", "open"),
    ("three keys: both others raising refuse it", Q3 + [P4, ans("w", "k2", "p4", "raised"), ans("v", "k3", "p4", "raised")],
     "p4", "refused"),
    ("three keys: one assents and one raises, landed (the assent and the proposer are a majority)",
     Q3 + [P4, ans("w", "k2", "p4", "assent"), ans("v", "k3", "p4", "raised")], "p4", "landed"),
    ("a stranger's assent is not read", Q3 + [P4, ans("w", "k9", "p4", "assent")], "p4", "open"),
    ("an assent naming another proposal is not read for this one",
     Q3 + [P4, nm(add("p5", "S", "k5", ("k2",), ("q3",)), "n2"), ans("w", "k3", "p5", "assent")], "p4", "open"),
    ("an assent over another roster is not read", Q3 + [P4, ans("w", "k3", "p4", "assent", "T")], "p4", "open"),
    ("one signer that answers both ways says nothing",
     Q3 + [P4, ans("w", "k3", "p4", "assent"), ans("v", "k3", "p4", "raised")], "p4", "open"),
    ("an eviction lands on the proposer and one assent of three", Q3 + [E3, ans("w", "k2", "e3", "assent")], "e3", "landed"),
    ("an eviction: the target's own raised is no voice", Q3 + [E3, ans("w", "k3", "e3", "raised")], "e3", "open"),
    ("a key counts once: k2's statement on the revocation row and its assent are one voice (two of five, open)",
     Q5 + [nm(evict("e5", "S", "k5", ("k1", "k2"), ("q5",)), "n2", "n3", "n4", "n5"), ans("w", "k2", "e5", "assent")],
     "e5", "open"),
    # the causal bound (CC 3.3.6.4: "An answer that names the landing came after it and changes nothing")
    ("a key assents and then raises before the count is met: it says nothing (k2 out, k1 and k3 are two of five)",
     Q5 + [P6, ans("w", "k2", "p6", "assent"), nm(ans("v", "k2", "p6", "raised"), "w"), ans("x", "k3", "p6", "assent")],
     "p6", "open"),
    ("a raise whose past already holds the met count is ignored: still landed",
     Q3 + [P4, ans("w", "k2", "p4", "assent"), nm(ans("v", "k2", "p4", "raised"), "w")], "p4", "landed"),
    ("an assent whose past already holds the cancel count is ignored: still refused",
     Q3 + [P4, ans("w", "k2", "p4", "raised"), ans("v", "k3", "p4", "raised"), nm(ans("u", "k2", "p4", "assent"), "w", "v")],
     "p4", "refused"),
    ("an assent and a raise by one key, neither in the other's past, say nothing, however the others answer",
     Q3 + [P4, ans("w", "k2", "p4", "assent"), ans("v", "k2", "p4", "raised")], "p4", "open"),
    ("and the same pair, the third key assenting: the proposer and it land",
     Q3 + [P4, ans("w", "k2", "p4", "assent"), ans("v", "k2", "p4", "raised"), ans("x", "k3", "p4", "assent")], "p4", "landed"),
    ("an occurrence of a key already seated at the head it names is no roster change: no count, nothing seated anew",
     Q3 + [nm(add("r2", "S", "k2", ("k1",), ("q3",)), "n2"), ans("w", "k3", "r2", "assent")], "r2", "nochange"),
    ("and answers to it change nothing: still no change with every key assenting",
     Q3 + [nm(add("r2", "S", "k2", ("k1",), ("q3",)), "n2"), ans("w", "k3", "r2", "assent"), ans("v", "k2", "r2", "assent")],
     "r2", "nochange"),
]
# (name, rows, person, its live keys)
# a change of the list read beside another add of a device that is on it, and an add its proposer withdrew
_WD = ST.withdraw("wd", "k1", "q3")
_OFF = [nm(evict("e2", "S", "k2", ("k1",), ("q3",)), "n2"), ans("ea", "k3", "e2", "assent")]
PERSON_KEYS_CASES = list(PERSON_KEYS_CASES) + [
    ("D11 a second add of k2 at the founding head, beside the first: k3, added on top of the first, stays on the list",
     Q3 + [add("b2", "S", "k2", ("k1",), ("S",))], "k1", ["k1", "k2", "k3"]),
    ("D11 the same, the second add placed at the federation",
     Q3 + [dict(add("b2", "S", "k2", ("k1",), ("S",)), cohort="federation")], "k1", ["k1", "k2", "k3"]),
    ("D12c the first key withdraws the list's founding row: nothing ends, every device stays",
     Q3 + [ST.withdraw("wf", "k1", "S", ("S",))], "k1", ["k1", "k2", "k3"]),
    ("D12c another key withdraws it: the same",
     Q3 + [ST.withdraw("wf", "k2", "S", ("S",))], "k1", ["k1", "k2", "k3"]),
    ("D5 k1 withdraws its request for k3, the assent beside the withdrawal: a majority met stands",
     Q3 + [_WD], "k1", ["k1", "k2", "k3"]),
    ("a removal that does not have the answer that landed k3 in its past is not counted with k3's vote",
     Q3 + [evict("e2", "S", "k2", ("k1", "k3"), ("q3",))], "k1", ["k1", "k2", "k3"]),
    ("the same removal, the answer in its past: it stands",
     Q3 + [nm(evict("e2", "S", "k2", ("k1", "k3"), ("q3",)), "n2")], "k1", ["k1", "k3"]),
    ("D9 k2 removed by k1 with k3's answer, then added back by k1 with k3's answer, the answer to the removal in its past",
     Q3 + _OFF + [nm(add("bk", "S", "k2", ("k1",), ("e2",)), "ea"), ans("eb", "k3", "bk", "assent")], "k1", ["k1", "k2", "k3"]),
    ("D9 the same, the answer that landed the removal not in its past: the removal is not read as landed there",
     Q3 + _OFF + [add("bk", "S", "k2", ("k1",), ("e2",)), ans("eb", "k3", "bk", "assent")], "k1", ["k1", "k3"]),
    ("the same with a new key", Q3 + _OFF + [nm(add("bk", "S", "k4", ("k1",), ("e2",)), "ea"), ans("eb", "k3", "bk", "assent")],
     "k1", ["k1", "k3", "k4"]),
    ("the same with a new key, the answer not in its past", Q3 + _OFF + [add("bk", "S", "k4", ("k1",), ("e2",)),
     ans("eb", "k3", "bk", "assent")], "k1", ["k1", "k3"]),
]


def _beside_lone_add():
    """Three devices g1, k2, k3; g1 adds kt by itself in a day. k2 and k3 take g1 off together at the older head. The landing in the
    removal's past does not stop it (a one-day addition gives nobody a voice against the count); their objections, not naming the
    landing, take kt off as well. And no row at an older head gets past a COUNTED change, or a landed removal, in its own past."""
    d, a = WN.secs("self_roster_evict"), WN.secs("self_roster_add")
    base = [GS, add("b", "S", "k2", ("g1",), ("S",)), add("c", "S", "k3", ("g1", "k2"), ("b",))]
    T = base + [dict(WN.opener("F", "g1", "self_roster_add", "S", ("c",), target="kt"), to=("kt",), cosigners=("kt",), at=2 * d),
                WN.receipt("hF", "g1", "F", 3 * d), WN.landing("lF", "g1", "F", "hF", "landed", 3 * d + a)]
    no = lambda i, k, *n: nm(dict(WN.answer(i, k, "F", "raised"), at=3 * d + 10), *n)
    out = lambda *n: [nm(evict("E", "S", "g1", ("k2", "k3"), ("c",)), *n)]
    n1, n2 = no("n1", "k2"), no("n2", "k3")
    off = lambda i, t, h, at: [dict(WN.opener(i, "k3", "self_roster_evict", "S", (h,), target=t), at=at * d), WN.receipt("h" + i, "k3", i, (at + 1) * d),
                               WN.landing("l" + i, "k3", i, "h" + i, "landed", (at + 2) * d)]
    both = base + off("R1", "g1", "c", 2) + off("R2", "k2", "lR1", 5)
    new = lambda sg, h, *n: [nm(add("ad", "S", "kt", sg, (h,)), *n)]
    return [
        ("a one-day addition stands", T, "g1", ["g1", "k2", "k3", "kt"]),
        ("the adder removed by count at the older head, the landing named, nobody objected", T + out("lF"), "g1", ["k2", "k3", "kt"]),
        ("the same, both objected, all named", T + [n1, n2] + out("lF", "n1", "n2"), "g1", ["k2", "k3"]),
        ("the same, one objected", T + [n1] + out("lF", "n1"), "g1", ["k2", "k3", "kt"]),
        ("the same, both objections name the landing", T + [no("n1", "k2", "lF"), no("n2", "k3", "lF")] + out("lF", "n1", "n2"), "g1", ["k2", "k3", "kt"]),
        ("the same, the removal does not name the objections", T + [n1, n2] + out("lF"), "g1", ["k2", "k3"]),
        ("the same, the removal does not name the landing", T + out(), "g1", ["k2", "k3"]),
        ("two devices taken off by a day each, adding one together at the older head and naming both landings: two of three, as if it named neither (a stated cost)", both + new(("g1", "k2"), "c", "lR1", "lR2"), "g1", ["k3", "kt"]),
        ("a removed device's own one-day request, naming its removal: nothing", both[:6] + [dict(WN.opener("X", "g1", "self_roster_evict", "S", ("c",), target="k3", names=("lR1",)), at=8 * d),
            WN.receipt("hX", "g1", "X", 9 * d), WN.landing("lX", "g1", "X", "hX", "landed", 10 * d)], "g1", ["k2", "k3"]),
        ("the first device takes k2 off by a day; k2 and k3 remove it together, naming that landing",
         base + [dict(WN.opener("X", "g1", "self_roster_evict", "S", ("c",), target="k2"), at=2 * d), WN.receipt("hX", "g1", "X", 3 * d),
                 WN.landing("lX", "g1", "X", "hX", "landed", 4 * d)] + out("lX"), "g1", ["k3"]),
        ("the first device taken off by a day, adding one alone at the first head and naming the landing", both[:6] + new(("g1",), "S", "lR1"), "g1", ["k2", "k3"]),
        ("the first device alone at the first head, naming the counted addition after it", base[:2] + new(("g1",), "S", "b"), "g1", ["g1", "k2"]),
        ("the first device removed by count, alone at the first head, naming its removal", base + out() + new(("g1",), "S", "E"), "g1", ["k2", "k3"]),
    ]


def _undone():
    """Two devices, g1 (the owner's) and k1 (stolen). k1 takes g1 off by a day (F, hF, lF); g1 objects (N); k1 then says nothing more.
    (Read by the seat's rule alone; that a waiting row citing an older row than the landing is refused is check_lone_silence.py's.)
    What g1 can still do about k1, and what the two together can still change (the ruling of 2026-12-16: a landing that was undone
    is no change of the list, judged over the past of the row that reads it). Instants are days."""
    d = WN.secs("self_roster_evict")
    note_ = lambda i, k, at: R(i, "note", k, (), at=at, family="chat:message")
    op = lambda i, k, t, at, names=(): dict(WN.opener(i, k, "self_roster_evict", "S", ("d1",), target=t, names=names), at=at)
    F = [GS, GD1, note_("XA", "g1", d), note_("XB", "k1", d), op("F", "k1", "g1", 2 * d),
         dict(WN.receipt("hF", "k1", "F", 3 * d), names=("F", "XA"), cites=("XA",)), WN.landing("lF", "k1", "F", "hF", "landed", 4 * d)]
    N = dict(WN.answer("N", "g1", "F", "raised"), at=5 * d)
    def asks(prev, cite="lF"):
        return [op("E", "g1", "k1", 6 * d),
                dict(WN.receipt("h", "g1", "E", 7 * d), names=tuple(dict.fromkeys(("E",) + prev + (cite,))), cites=(cite,), parents=prev),
                WN.landing("l", "g1", "E", "h", "landed", 8 * d, prev)]
    both = lambda head, names: [nm(add("ad", "S", "d9", ("g1", "k1"), (head,)), *names)]
    alone = lambda head, i, k: [add(i, "S", k, ("k1",), (head,))]
    yes = dict(WN.answer("Y", "g1", "F", "assent"), at=3 * d)
    counted = [dict(r, names=tuple(r["names"]) + ("Y",)) if r["id"] == "lF" else r for r in F] + [yes]
    # g1 takes k1 off by a day (no objection), adds it back with its old key, and is then lost itself
    off = [GS, GD1, op("E", "g1", "k1", 2 * d), note_("XB", "k1", d),
           dict(WN.receipt("h", "g1", "E", 3 * d), names=("E", "XB"), cites=("XB",)), WN.landing("l", "g1", "E", "h", "landed", 4 * d)]
    again = add("bk", "S", "k1", ("g1",), ("l",))
    def takes(head, prev, seen=()):
        return [op("F", "k1", "g1", 6 * d, (head,) + seen) | {"head": (head,)},
                dict(WN.receipt("hF", "k1", "F", 7 * d), names=("F",) + prev), WN.landing("lF", "k1", "F", "hF", "landed", 8 * d, prev)]
    back = off + [again] + takes("bk", ("bk",))
    return [
        ("undone: the thief's day removed the owner's device", F, "g1", ["k1"]),
        ("undone: the owner's device objects: both are on the list", F + [N], "g1", ["g1", "k1"]),
        ("undone: it then removes the thief's by a day, naming the thief's landing and its own objection", F + [N] + asks(("lF", "N")), "g1", ["g1"]),
        ("undone: the same, the objection not named: both stay", F + [N] + asks(("lF",)), "g1", ["g1", "k1"]),
        ("undone: it never objected, only asked itself: both stay", F + asks(("lF", "E")), "g1", ["g1", "k1"]),
        ("undone: the owner's device agreed to its own removal: no landing of its own counts after it", counted + asks(("lF", "Y")), "g1", ["k1"]),
        ("undone: both devices add a third at the old head, the undone landing and the objection in its past", F + [N] + both("d1", ("lF", "N")), "g1", ["d9", "g1", "k1"]),
        ("undone: the same, not having seen the landing", F + [N] + both("d1", ()), "g1", ["d9", "g1", "k1"]),
        ("undone: the same, naming the undone landing as the head: counted over the list as it reads now", F + [N] + both("lF", ("N",)), "g1", ["d9", "g1", "k1"]),
        ("undone: the thief alone adds a device on its landing, before the objection", F + alone("lF", "ad", "d9") + [N], "g1", ["g1", "k1"]),
        ("undone: the same, and a second on top of it, the two signing together", F + alone("lF", "ad", "d9") + [add("ae", "S", "d8", ("k1", "d9"), ("ad",)), N], "g1", ["g1", "k1"]),
        ("the same with nobody objecting: the thief's own list", F + alone("lF", "ad", "d9"), "g1", ["d9", "k1"]),
        ("a device taken off by a day, added back by the other, then takes the lost other off by a day", back, "g1", ["k1"]),
        ("the same, not added back, its request made after its removal: nothing", off + takes("d1", ("l",), ("l",)), "g1", ["g1"]),
        ("the same, its request beside its removal: a sign of life, so it is back, and its own landing does nothing", off + takes("d1", ("l",)),
         "g1", ["g1", "k1"]),
    ]


def _phone_with_two_keys():
    """The first phone holds two keys of the list: P, the person's first key, and dA, its own. The second phone holds dB. The
    kernel counts keys (D1), so the first phone has two votes of three. Instants are days."""
    d = WN.secs("self_roster_evict")
    note_ = lambda i, k, at: R(i, "note", k, (), at=at, family="chat:message")
    L = [found("S", "P"), add("a1", "S", "dA", ("P",), ("S",)), add("a2", "S", "dB", ("P", "dA"), ("a1",)),
         note_("XP", "P", d), note_("XA", "dA", d)]
    def off(n, t, cite, head, day, seen=()):
        o = dict(WN.opener("E" + n, "dB", "self_roster_evict", "S", (head,), target=t), at=day * d, head=(head,))
        return [o, dict(WN.receipt("h" + n, "dB", "E" + n, (day + 1) * d), names=("E" + n, cite), cites=(cite,)),
                WN.landing("l" + n, "dB", "E" + n, "h" + n, "landed", (day + 2) * d, seen)]
    side = off("p", "P", "XP", "a2", 2) + off("a", "dA", "XA", "a2", 2)
    two = off("p", "P", "XP", "a2", 2) + off("a", "dA", "XA", "lp", 5)
    no = lambda at: dict(WN.answer("N", "P", "Ea", "raised"), at=at * d)
    rv = KE.revoke("rv", "P", None, ("a2",))
    return [
        ("two keys on the first phone: it is lost, the other takes off P and then dA, a day each", L + two, "P", ["dB"]),
        ("two keys on the first phone: the same, dA first", L + off("a", "dA", "XA", "a2", 2) + off("p", "P", "XP", "la", 5), "P", ["dB"]),
        ("two keys on the first phone: both asked at one head, neither landing naming the other: neither goes", L + side, "P", ["P", "dA", "dB"]),
        ("two keys on the first phone: P says no to the removal of dA while it is on the list: dA stays", L + side + [no(3)], "P", ["P", "dB"]),
        ("two keys on the first phone: P says no after it was taken off: dA goes", L + two + [no(6)], "P", ["dB"]),
        ("two keys on the first phone: the two together take the other off at once", L + [evict("x", "S", "dB", ("P", "dA"), ("a2",))], "P", ["P", "dA"]),
        ("the first key is kept elsewhere: it and the other device take the lost dA off at once", L + [evict("x", "S", "dA", ("P", "dB"), ("a2",))], "P", ["P", "dB"]),
        ("the first key revokes itself: the person goes on with the other two", L + [rv], "P", ["dA", "dB"]),
        ("the first key taken off the list by the others: the same", L + [evict("x", "S", "P", ("dA", "dB"), ("a2",))], "P", ["dA", "dB"]),
    ]


def _seen_not_built():
    """A change that has seen another one, and does not name it as a head, is not built on it (D7): what is not in force, or
    changes nothing, stands in nobody's way, also where it is seen only through another row. B's own rows are of that kind here."""
    L = [found("S", "A"), add("b", "S", "B", ("A",), ("S",)), add("c", "S", "C", ("A", "B"), ("b",))]
    off = lambda seen: evict("x", "S", "B", ("A", "C"), ("c",)) if seen is None else nm(evict("x", "S", "B", ("A", "C"), ("c",)), seen)
    more = lambda seen: nm(add("y", "S", "D", ("A", "C"), ("c",)), seen)
    chat = lambda: R("m", "note", "C", ("q",), family="chat:message")
    out = []
    for n, q in (("B is added again by its own row", add("q", "S", "B", ("B",), ("c",))),
                 ("B is added again by two others", add("q", "S", "B", ("A", "C"), ("c",))),
                 ("B alone asks to add T", add("q", "S", "T", ("B",), ("c",))),
                 ("B alone asks to remove A", evict("q", "S", "A", ("B",), ("c",)))):
        out += [("%s, then removed by a row that has seen it" % n, L + [q, off("q")], "A", ["A", "C"]),
                ("%s, then removed by a row that has seen it through a post" % n, L + [q, chat(), off("m")], "A", ["A", "C"]),
                ("%s, then D is added by a row that has seen it" % n, L + [q, more("q")], "A", ["A", "B", "C", "D"])]
    out.append(("B is added again at the list's first head, then removed by a row that names it too", L + [
        add("q", "S", "B", ("A",), ("S",)), evict("x", "S", "B", ("A", "C"), ("c", "q"))], "A", ["A", "C"]))
    # a change at an older head, beside the head named: seen and not named it bars no more than unseen
    old = lambda k: add("q", "S", k, ("A",), ("S",))
    out += [("B is added again at the list's first head, then removed by a row that has seen it and doesn't name it", L + [old("B"), off("q")], "A", ["A", "C"]),
            ("T is added at the list's first head by A alone, then A is removed by a row that has seen it and doesn't name it", L + [
                old("T"), nm(evict("x", "S", "A", ("B", "C"), ("c",)), "q")], "A", ["B", "C", "T"]),
            ("T is added at the head the removal names, and seen by it: the removal is asked again at the newer head", L + [
                add("q", "S", "T", ("A", "B"), ("c",)), off("q")], "A", ["A", "B", "C", "T"])]
    return out


def _signed_again():
    """A one-day removal signed again on its own landing, over the list it left, is in force only through that landing: it
    doesn't keep the removed device from undoing it (D3b, D8, D11b). A majority of the list as it was does."""
    d = WN.secs("self_roster_evict")
    L = [found("S", "P"), add("a1", "S", "dB", ("P",), ("S",)), R("XP", "note", "P", (), at=d, family="chat:message")]
    def off(head):
        o = dict(WN.opener("Ep", "dB", "self_roster_evict", "S", (head,), target="P"), at=2 * d, head=(head,))
        return [o, dict(WN.receipt("hp", "dB", "Ep", 3 * d), names=("Ep", "XP"), cites=("XP",)),
                WN.landing("lp", "dB", "Ep", "hp", "landed", 4 * d, ())]
    no = dict(WN.answer("N", "P", "Ep", "raised"), at=6 * d)
    z = evict("z", "S", "P", ("dB",), ("lp",))
    n1 = add("n1", "S", "dN", ("dB",), ("lp",))
    T3 = L + [add("a2", "S", "dC", ("P", "dB"), ("a1",))]
    return [
        ("removed by a day, and signed again on the landing: off", L + off("a1") + [z], "P", ["dB"]),
        ("... the removed device objects: it is back", L + off("a1") + [z, no], "P", ["P", "dB"]),
        ("... a post of it from inside the day turns up: it is back", L + off("a1") + [z, R("BK", "note", "P", (), at=3 * d + 1, family="chat:message")], "P", ["P", "dB"]),
        ("... signed again with a device added on the landing: the same", L + off("a1") + [n1, evict("z", "S", "P", ("dB", "dN"), ("n1",)), no], "P", ["P", "dB"]),
        ("of three, signed again by the other two: final, its objection changes nothing", T3 + off("a2") + [
            evict("z", "S", "P", ("dB", "dC"), ("lp",)), no], "P", ["dB", "dC"]),
    ]


def _first_key_removed_by_two():
    """The first key P removed by its two devices, whichever of them is presented as the row's signer (G2): d3 was added by P with
    d2's assent, and the removal names that assent."""
    L = [found("S", "P"), add("a2", "S", "d2", ("P",), ("S",)), add("a3", "S", "d3", ("P",), ("a2",)), ans("y", "d2", "a3", "assent")]
    return [("an answer naming the list by its first key counts as one naming the list's row",
             [found("S", "A"), add("b", "S", "B", ("A",), ("S",)), add("h", "S", "H", ("A",), ("b",)), ans("y", "B", "h", "assent", roster="A")],
             "A", ["A", "B", "H"])] + [("the first key removed by its two devices, %s presented as the signer" % sg[0], L + [nm(evict("x", "S", "P", sg, ("a3",)), "a3", "y")],
             "P", ["d2", "d3"]) for sg in (("d2", "d3"), ("d3", "d2"))]


PERSON_KEYS_CASES += _undone() + _beside_lone_add() + _phone_with_two_keys() + _seen_not_built() + _signed_again() + _first_key_removed_by_two()
ANSWER_KEYS_CASES = [
    ("a pair's addition lands at once on the other key's assent: k3 is a key",
     Q2 + [add("p3", "S", "k3", ("k1",), ("a2",)), ans("w", "k2", "p3", "assent")], "k1", ["k1", "k2", "k3"]),
    ("without the assent k3 is no key", Q2 + [add("p3", "S", "k3", ("k1",), ("a2",))], "k1", ["k1", "k2"]),
    ("with the other key's raised, k3 is no key",
     Q2 + [add("p3", "S", "k3", ("k1",), ("a2",)), ans("w", "k2", "p3", "raised")], "k1", ["k1", "k2"]),
    ("a stranger's assent seats nobody", Q3 + [P4, ans("w", "k9", "p4", "assent")], "k1", ["k1", "k2", "k3"]),
    ("three keys, one assent: k4 is a key", Q3 + [P4, ans("w", "k3", "p4", "assent")], "k1", ["k1", "k2", "k3", "k4"]),
    ("an eviction by one assent ends the key", Q3 + [E3, ans("w", "k2", "e3", "assent")], "k1", ["k1", "k2"]),
    ("a rebind of the evicted key concurrent with its eviction revives nothing (it is no roster change)",
     Q3 + [E3, ans("w", "k2", "e3", "assent"), nm(add("r3", "S", "k3", ("k2",), ("q3",)), "n2"), ans("v", "k1", "r3", "assent")],
     "k1", ["k1", "k2"]),
]
ANSWER_PLANTS = ("answers_unread", "raised_unread", "stranger_assent", "other_proposal_assent", "double_count",
                 "seated_rebind_counts", "late_raise_withdraws", "late_assent_withdraws")


# a count made naming a second record of its key's self is read as the same count naming the first (CC 3.3.6.4, the reading
# of 2026-12-18): the answer is the one-record answer, whatever it is
ANSWER_KEYS_CASES += [
    ("a count made naming the second record is read as the same count naming the first: the one-record answer (the twin GAN1 names S1)",
     GW + [GEV, S1N, GAN], "p1", ["p1b", "p1c", "p1n"]),
    ("the one-record twin of the case before", GW + [GEV, add("an", "S1", "p1n", ("p1",), ("S1",))], "p1", ["p1b", "p1c", "p1n"]),
    ("the same count before the eviction: p1n is a key of p1 (the eviction is not in its past)",
     GW + [S1C, GAN], "p1", ["p1", "p1b", "p1c", "p1n"]),
]


def answer_problems():
    out = []
    for name, rows, rid, want in ANSWER_CASES:
        got = stand_of(answer_state(rows), rid)
        if got != want:
            out.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:41]:
            if stand_of(CK.arrive(ELW.opened(o), RULE), rid) != got:
                out.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, k, want in ANSWER_KEYS_CASES:
        got = sorted(ST.person_keys(answer_state(rows), k))
        if got != want:
            out.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:21]:
            if sorted(ST.person_keys(CK.arrive(ELW.opened(o), RULE), k)) != got:
                out.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    return out


# ---- M10.5 / M10.6 (Constitution session, 2026-12-04): an END of a key's voice ends an authored row's party.
# seat.author_person_at: the party of a row the key SIGNED (a consent row, a vouch's member-to-device link) is its person
# (person_of) only where every end of the key the reader holds (a landed eviction from a self roster, a revocation of either
# form) reaches the row: the row is among the end's ancestors, or the end names it in `trusted_through` (`tt`). A COUNT keeps
# person_of's head-wise rule 4 (M10.10). No instant.
def authored(i, signer, names):
    """A row `signer` authored (a consent row, a vouch): it names the voice head it reads (`also.voice`)."""
    return R(i, "note", signer, tuple(names))


E2NAMED = dict(E2, tt=("ra",))                                                    # k2's eviction holds the row `ra` good
E2LATER = ST.unseat("e2l", "k1", "k2", "self", "S", "group", ("a3", "ra"), head=("a3",), policy="self_roster_evict",
                    counted="self", cosigners=("k3",))                            # an eviction that has `ra` in its past
RA = authored("ra", "k2", ("a2",))                                                # k2's row, concurrent with its eviction
RV2 = dict(KE.revoke("rv2", "k2", 3, names=("a2",)), tt=("ra",))                 # k2's revocation of its own key
RV2N = KE.revoke("rv2", "k2", 3, names=("a2",))                                   # the same naming no row held good
GP = ST.found("gp", "zz", ("zz",), {"moderate": ("zz",)})                                         # a room that somebody else founded
def at_room(who): return dict(authored("gr", "k2", ("a2", "gp")), room="gp", author=who)          # a row that k2 places at it, and the author it states
# (name, rows, row asked at, key, person expected)
AUTHOR_CASES = [
    ("KEY_IN_ROOM 2a a row that k2 places at a room under its own name is its person's (CC 2.6.1.7)", [S, A2, GP, at_room("k2")], "gr", "k2", "k1"),
    ("KEY_IN_ROOM 2a the same naming its person: theirs", [S, A2, GP, at_room("k1")], "gr", "k2", "k1"),
    ("KEY_IN_ROOM 2a the same naming somebody else: nobody's", [S, A2, GP, at_room("zz")], "gr", "k2", None),
    ("M10.3 two devices of one person sign rows: the first is the person's",
     [S, A2, A3, authored("n2", "k2", ("a2",)), authored("n3", "k3", ("a3",))], "n2", "k2", "k1"),
    ("M10.3 the second device's row is the same person's (R1: one person both sides)",
     [S, A2, A3, authored("n2", "k2", ("a2",)), authored("n3", "k3", ("a3",))], "n3", "k3", "k1"),
    ("M10.4 device k2 evicted; its row after the eviction names an older voice head: a reader holding the eviction reads no party",
     [S, A2, A3, E2, RA], "ra", "k2", None),
    ("M10.4b the same reader without the eviction reads the row at the named head: the person",
     [S, A2, A3, RA], "ra", "k2", "k1"),
    ("M10.4 the row has the eviction in its past: the end does not reach it (it is after the end): no party",
     [S, A2, A3, E2, authored("rb", "k2", ("e2",))], "rb", "k2", None),
    ("M10.11 an agent key in no roster signs a consent row: it reads as itself",
     [S, A2, A3, authored("ag1", "ag", ("a3",))], "ag1", "ag", "ag"),
    ("M10.11b the agent key revoked, a row the end does not reach: none",
     [S, A2, A3, KE.revoke("rvag", "ag", 3), authored("ag1", "ag", ("a3",))], "ag1", "ag", None),
    ("M10.5 the eviction names the row in trusted_through: the row is the person's",
     [S, A2, A3, E2NAMED, RA], "ra", "k2", "k1"),
    ("M10.6 the eviction omits the row: no party (a grant counts for no one, a revocation blocks as an unresolved key's)",
     [S, A2, A3, E2, RA], "ra", "k2", None),
    ("M10.7 a grant after the eviction that the eviction does not reach: no party",
     [S, A2, A3, E2, authored("ga", "k2", ("a3",))], "ga", "k2", None),
    ("M10.7 the same grant before any eviction is held: the person",
     [S, A2, A3, authored("ga", "k2", ("a3",))], "ga", "k2", "k1"),
    ("M10.8 a row evicted LATER (the eviction has it among its ancestors) is still the person's",
     [S, A2, A3, E2LATER, RA], "ra", "k2", "k1"),
    ("M10.9 the eviction names a row concurrent with it in trusted_through: it counts",
     [S, A2, A3, dict(E2, tt=("rc",)), authored("rc", "k2", ("a2",))], "rc", "k2", "k1"),
    ("M10.9 a row in the past of a trusted_through row counts too (the prev chain)",
     [S, A2, A3, dict(E2, tt=("rd",)), authored("rc", "k2", ("a2",)), authored("rd", "k2", ("rc",))], "rc", "k2", "k1"),
    ("M10.9 a row of the key the eviction neither names nor has in its past: no party",
     [S, A2, A3, dict(E2, tt=("rd",)), authored("rc", "k2", ("a2",)), authored("rd", "k2", ("a2",))], "rc", "k2", None),
    ("M10.5 a revocation of the key (key lane) naming the row in trusted_through: the row is the person's",
     [S, A2, A3, RV2, RA], "ra", "k2", "k1"),
    ("M10.6 a revocation of the key that omits the row: no party",
     [S, A2, A3, RV2N, RA], "ra", "k2", None),
    ("a key with no end held: the person", [S, A2, A3, RA, authored("rz", "k3", ("a3",))], "rz", "k3", "k1"),
    ("another key's end ends nothing of this key's rows", [S, A2, A3, E3, authored("rk", "k2", ("a2",))], "rk", "k2", "k1"),
]
# M10.6' (CC): a REVOCATION by an ended key that the end does not reach keeps the voice read in its own past (author_revoker_at),
# for one purpose: the person's later grant from a live key lifts it. (name, rows, row, key, voice expected)
REVOKER_CASES = [
    ("M10.6' the eviction omits A's revocation: it keeps A's person", [S, A2, A3, E2, RA], "ra", "k2", "k1"),
    ("M10.6'c a revocation signed through A after A's eviction (a thief's), not reached: still the person's, to be lifted",
     [S, A2, A3, E2, authored("rt", "k2", ("a2",))], "rt", "k2", "k1"),
]
CASES += [
    ("M10.10 a counted voice of a key concurrent with its eviction (rule 4: the eviction's head not in the row's past) still "
     "counts as today: the person", [S, A2, A3, E2, at(("a2",))], "k2", "k1"),
]


def revoker_answer(rows, rid, k):
    return ST.author_revoker_at(CK.concluded(CK.kept(list(ELW.opened(rows))), RULE), rid, k)


# a key on two persons' lists (CC 4.4.3.30, ruled 2026-12-17): for an authored act the lists are read from the rows held; a list
# whose removal of the key is in the act's own past does not hold it; one beside the act, or after it, frees nothing
def _two_lists():
    S1, SQ = found("S1", "p1"), found("SQ", "q")
    AB, QB = add("a1b", "S1", "d", ("p1",), ("S1",)), add("qb", "SQ", "d", ("q",), ("SQ",))
    XQ = evict("xq", "SQ", "d", ("q", "d"), ("qb",))
    FB = found("SB", "d")
    n = lambda *names: authored("w", "d", names)
    return [
        ("two lists hold the device, its act names only the first: nobody's", [S1, SQ, AB, QB, n("a1b")], "w", "d", None),
        ("two lists hold the device, its act names both: nobody's", [S1, SQ, AB, QB, n("a1b", "qb")], "w", "d", None),
        ("the second list removed it, the act has the removal in its past: the first person's", [S1, SQ, AB, QB, XQ, n("a1b", "xq")], "w", "d", "p1"),
        ("the second list removed it beside the act: nobody's", [S1, SQ, AB, QB, XQ, n("a1b")], "w", "d", None),
        ("the second list removed it after the act (the removal has the act in its past): nobody's",
         [S1, SQ, AB, QB, n("a1b"), nm(XQ, "w")], "w", "d", None),
        ("the device founds a list of its own with its seat in the founding's past: it founds nothing, the act is its person's",
         [S1, AB, dict(FB, names=("a1b",)), n("a1b")], "w", "d", "p1"),
        ("the device founds a list of its own beside its seat: two lists, nobody's", [S1, AB, FB, n("a1b")], "w", "d", None),
        ("the device founded a list of its own before it was added: nobody's", [S1, FB, dict(AB, names=("S1", "SB")), n("a1b")], "w", "d", None),
    ]


def author_answer(rows, rid, k):
    return ST.author_person_at(CK.concluded(CK.kept(list(ELW.opened(rows))), RULE), rid, k)


# SV: what a statement speaks for given the identity it signed as (seat.statement_voice): (name, rows, the row whose past
# is read, kid, iss, own_row, (tag, party)). The row's past is read with the row itself.
F2 = found("F2", "k2")                                                                        # k2 founds a list of its own first
AGK = ST.offer("ragk", "AG", "AG", "registered", "AG", "self", identity=("agent",))        # AG's agent registration
SV_CASES = [
    ("SV: a genesis key signing as itself speaks for itself", [S, at(("S",))], "at", "k1", "k1", False, ("speaks_for", "k1")),
    ("SV: a seated key signing as its identity speaks for it", [S, A2, at(("a2",))], "at", "k2", "k1", False,
     ("speaks_for", "k1")),
    ("SV: a seated key signing under its own reference speaks for its person (\"reads it as it reads a statement of the key signed as the identity\")",
     [S, A2, at(("a2",))], "at", "k2", "k2", False, ("speaks_for", "k1")),
    ("SV: the same on one of the two rows: read in its role, no voice of the identity", [S, A2, at(("a2",))], "at", "k2",
     "k2", True, ("own_row", None)),
    ("SV: a seated key signing as another seated key: not a key of that identity", [S, A2, A3, at(("a3",))], "at", "k2", "k3",
     False, ("kid_not_of_iss", None)),
    ("SV: the identity's key signing as a device of it: not a key of that identity", [S, A2, at(("a2",))], "at", "k1", "k2",
     False, ("kid_not_of_iss", None)),
    ("SV: a seated key signing as a stranger: not a key of that identity", [S, A2, at(("a2",))], "at", "k2", "zz", False,
     ("kid_not_of_iss", None)),
    ("SV: the seating not in the row's past: the key is its own party there, signing as itself it speaks for itself",
     [S, A2, at(("S",))], "at", "k2", "k2", False, ("speaks_for", "k2")),
    ("SV: and signing as its identity there is not a key of that identity", [S, A2, at(("S",))], "at", "k2", "k1", False,
     ("kid_not_of_iss", None)),
    ("SV: a key its roster evicted is its own party: signing as itself it speaks for itself", [S, A2, A3, E2, at(("e2",))],
     "at", "k2", "k2", False, ("speaks_for", "k2")),
    ("SV: and signing as the identity it was evicted from, it is not a key of it", [S, A2, A3, E2, at(("e2",))], "at", "k2",
     "k1", False, ("kid_not_of_iss", None)),
    ("SV: a key two other persons' lists have, signing as itself: nobody's (the one case left of seated_key_signs_as_itself)",
     [S, A2, T, T2, at(("a2", "b2"))], "at", "k2", "k2", False, ("seated_key_signs_as_itself", None)),
    ("SV: the same on one of the two rows: read in its role", [S, A2, T, T2, at(("a2", "b2"))], "at", "k2", "k2", True, ("own_row", None)),
    ("SV: a key two persons' lists have, signing as the identity of one of them (\"A statement's key MUST be a key of its `iss`\"): speaks for it",
     [S, A2, T, T2, at(("a2", "b2"))], "at", "k2", "k1", False, ("speaks_for", "k1")),
    ("SV: a key two persons' lists have, signing as a stranger: not a key of that identity", [S, A2, T, T2, at(("a2", "b2"))], "at", "k2", "zz",
     False, ("kid_not_of_iss", None)),
    ("SV: a key that had an identity of its own before it was bound (its own list, founded first), signing under its own reference: speaks for that identity alone",
     [F2, S, A2, at(("a2", "F2"))], "at", "k2", "k2", False, ("speaks_for", "k2")),
    ("SV: and signing as the identity that bound it, it is a key of it", [F2, S, A2, at(("a2", "F2"))], "at", "k2", "k1", False, ("speaks_for", "k1")),
    ("SV: the key's own list is not in the row's past (a statement is read over its past alone): the list that has the key decides, it speaks for its person",
     [S, A2, at(("a2",)), F2], "at", "k2", "k2", False, ("speaks_for", "k1")),
    ("SV: a key that revoked itself has no voice", [S, REC, RV, at(("rv",))], "at", "k1", "k1", False, ("no_voice", None)),
    ("SV: a voice's later room key signing under its own reference speaks for the voice", VA + [at((HA,))], "at", "rk:a1",
     "rk:a1", False, ("speaks_for", "rk:a0")),
    ("SV: a voice's later room key signing as the voice speaks for it", VA + [at((HA,))], "at", "rk:a1", "rk:a0", False,
     ("speaks_for", "rk:a0")),
    ("SV: a voice's first room key signing as itself speaks for the voice", VA + [at((HA,))], "at", "rk:a0", "rk:a0", False,
     ("speaks_for", "rk:a0")),
    ("SV: an agent's key is its own party: signing as itself it speaks for itself", [AGK, at(("ragk",))], "at", "AG", "AG",
     False, ("speaks_for", "AG")),
    ("SV: an agent's key signing as an identity is not a key of it", [AGK, at(("ragk",))], "at", "AG", "k1", False,
     ("kid_not_of_iss", None)),
]
SV_PLANTS = ("as_itself_unread", "as_itself_own_party", "own_row_unread", "iss_unread", "statement_by_every_list", "own_name_is_nobodys",
             "own_name_by_list")


def sv_answer(rows, rid, kid, iss, own):
    S_ = CK.concluded(CK.kept(list(ELW.opened(rows))), RULE)
    anc = S_.anc[rid]
    return ST.statement_voice([q for q in S_.Cs if q["id"] in anc or q["id"] == rid], kid, iss, own)


def sv_problems():
    out = []
    for name, rows, rid, kid, iss, own, want in SV_CASES:
        got = sv_answer(rows, rid, kid, iss, own)
        if got != want: out.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:21]:
            if sv_answer(o, rid, kid, iss, own) != got:
                out.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    return out


def sv_hit():
    return [c[0] for c in SV_CASES if sv_answer(c[1], c[2], c[3], c[4], c[5]) != c[6]]


# ---- a landed lone-path eviction is an end EVERYWHERE the roster's ends are read (CC 3.3.6.4, "A landed eviction ends
# the key's seat") -------------------------------------------------------------------------------------------------
# (name, rows, read, row, key, iss, own_row, want): `read` is one of person_at (the key's person at the row), author (the
# party of a row the key authored), voice (what the key's statement as `iss` speaks for), person_keys (the person `key`'s
# live keys), stands (the row concludes). Each over the concluded set under the window rule; every row of the evicted key
# g1 is (a) before the landing and in its past, (b) concurrent with it, (c) after it.
def lone_evict_n(opener, target, names, objects=False, pid="op", tag=""):
    rows = [WN.opener(pid, opener, "self_roster_evict", "S", ("d1",), target=target, names=names)]
    if objects:
        rows.append(WN.answer("ob" + tag, target, pid, "object", (pid,)))
    rows += [WN.receipt("r" + tag, opener, pid, 0),
             WN.landing("L" + tag, opener, pid, "r" + tag, "landed", EW, ("ob" + tag,) if objects else ())]
    return rows
FXB = R("lb", "note", "g1", ("d1",))                                      # g1's row, in the eviction's past
FXLAND = [GS, GD1, FXB] + lone_evict_n("k1", "g1", ("lb",))
FXHEAD = R("lc", "note", "g1", ("r",))                                    # concurrent, with the landing's head in its past
FXCONC = R("ld", "note", "g1", ("d1",))                                   # concurrent, the head not in its past
FXAFTER = R("la", "note", "g1", ("L",))                                   # after the landing
GD2 = add("d2", "S", "k2", ("g1", "k1"), ("d1",))                          # a third key: a majority is two
FXQ = [GS, GD1, GD2] + [WN.opener("op", "k1", "self_roster_evict", "S", ("d2",), target="g1"),
                        WN.answer("a1", "k2", "op", "approve", ("op",)), WN.receipt("r", "k1", "op", 0),
                        WN.landing("L", "k1", "op", "r", "landed", EW, ("a1",))]
FXQT = FXQ[:3] + [dict(FXQ[3], tt=("lq",))] + FXQ[4:]                     # the proposal names `lq` in trusted_through
FXLQ = R("lq", "note", "g1", ("d2",))
FXQS = FXQ[:3] + [FXLQ] + FXQ[3:6] + [WN.landing("L", "k1", "op", "r", "landed", EW, ("a1", "lq"))]      # the landing has seen lq
FXQP = FXQ[:3] + [FXLQ, dict(FXQ[3], names=tuple(FXQ[3]["names"]) + ("lq",))] + FXQ[4:]                  # the request has
FXMUT = [GS, GD1] + lone_evict("k1", "g1", False) + lone_evict("g1", "k1", False, "op2", "2")
FXREF = [GS, GD1] + lone_evict("k1", "g1", True)
FXSTR = [GS, GD1, R("lz", "note", "zz", ()), ST.unseat("ez", "g1", "zz", "self", "S", "group", ("d1",), head=("d1",), policy="self_roster_evict", counted="self",
                                                        cosigners=("k1",))]
FXSTR2 = FXSTR + [add("az", "S", "zz", ("g1", "k1"), ("ez",))]                                     # and the list adds zz after that, the removal in the addition's past
def _rotated_out(old):
    """k9 was rotated from `old`, and g1's list (g1, k1, k2) removes k9 by g1 and k2, citing the rotation: the old key is no voice of that row (the void of a rotation)."""
    return [GS, GD1, GD2, KE.rec("rt", "k9", 0, None, ("d2",), "user", succ_of=old), R("l9", "note", "k9", ("rt",)),
            ST.unseat("e9", "g1", "k9", "self", "S", "group", ("d2", "rt"), head=("d2",), policy="self_roster_evict", counted="self", cosigners=("k2",))]
FXROT, FXROT2 = _rotated_out("k1"), _rotated_out("zz")
# g1's list removes k9, which it never had; after that k1, a device of the list, is rotated into k9: the place it hands on came after the removal
FXROT3 = [GS, GD1, GD2, R("l9", "note", "k9", ()),
          ST.unseat("e9", "g1", "k9", "self", "S", "group", ("d2",), head=("d2",), policy="self_roster_evict", counted="self", cosigners=("k2",)),
          KE.rec("rt", "k9", 0, None, ("e9",), "user", succ_of="k1")]
LANDED_FX = [
    ("landed lone eviction, g1's row before it and in its past: its person", FXLAND, "person_at", "lb", "g1", None, False, "g1"),
    ("the same row's authored party: the end reaches it (it is among the end's ancestors)", FXLAND, "author", "lb", "g1", None, False, "g1"),
    # a list removes only a key it has had ("Three may revoke a key, and no other", CC 2.4.1.1): zz is on no list, and g1's list removes it, by its count
    ("a key of no list, removed by a list that never named it: its rows are its own", FXSTR, "author", "lz", "zz", None, False, "zz"),
    ("and it is not ended for that row", FXSTR, "evicted_at", "lz", "zz", None, False, False),
    ("the same where that list adds the key after its removal: a place it gives later is none it had then", FXSTR2, "evicted_at", "lz", "zz", None, False, False),
    ("and the key's earlier row is its own", FXSTR2, "author", "lz", "zz", None, False, "zz"),
    # a place that a rotation hands on is one the list gave: k1 was rotated into k9, and g1's list removes k9, citing the rotation (its void)
    ("the key that a listed device was rotated into, removed by that list: it is ended", FXROT, "evicted_at", "l9", "k9", None, False, True),
    ("the same where k9 was rotated from a key the list never had: it is not", FXROT2, "evicted_at", "l9", "k9", None, False, False),
    ("the same where a listed device was rotated into k9 after that removal: it is not ended for its earlier row", FXROT3, "evicted_at", "l9", "k9", None, False, False),
    ("the same row's statement as g1: speaks for the person", FXLAND, "voice", "lb", "g1", "g1", False, ("speaks_for", "g1")),
    ("the landed eviction removes g1 from the person's live keys", FXLAND, "person_keys", None, "g1", None, False, ["k1"]),
    # a row of the target concurrent with the landing recounts the proposal: the target is no longer silent, the
    # proposal is contested, and the target stays seated (CC 3.3.6.4, "Recount", "The outcome")
    ("a row of g1 concurrent with the landing: the proposal is contested and g1 stays the person's",
     FXLAND + [FXHEAD], "person_at", "lc", "g1", None, False, "g1"),
    ("and its authored party: no end to reach it", FXLAND + [FXHEAD], "author", "lc", "g1", None, False, "g1"),
    ("and g1 stays a live key", FXLAND + [FXHEAD], "person_keys", None, "g1", None, False, ["g1", "k1"]),
    ("a row of g1 concurrent with the landing, the receipt not in its past: the same",
     FXLAND + [FXCONC], "person_at", "ld", "g1", None, False, "g1"),
    ("and its authored party", FXLAND + [FXCONC], "author", "ld", "g1", None, False, "g1"),
    ("a concurrent objection of the target: contested, g1 stays", FXLAND + [WN.answer("ob", "g1", "op", "object", ("op",))],
     "person_keys", None, "g1", None, False, ["g1", "k1"]),
    # the count that is met needs no clock and no silence: a strict majority approving lands at once, whatever the target
    # signed beside the landing
    ("a majority approving lands at once: g1's row concurrent with the landing does not recount it",
     FXQ + [R("lq", "note", "g1", ("d2",))], "person_keys", None, "g1", None, False, ["k1", "k2"]),
    ("and that row's authored party: the end does not reach it", FXQ + [R("lq", "note", "g1", ("d2",))], "author", "lq", "g1",
     None, False, None),
    # trusted_through is a field of the proposal (a landing carries no other role): the end reaches the row it names
    ("the proposal holds g1's concurrent row good: the end reaches it", FXQT + [R("lq", "note", "g1", ("d2",))], "author",
     "lq", "g1", None, False, "g1"),
    # the end reaches what is in the past of the eviction's REQUEST (R3 of PERSONS_AND_DEVICES.md): a landing that has seen
    # the key's row adds nothing to that
    ("a row of g1 beside the request, the landing has seen it: no party", FXQS, "author", "lq", "g1", None, False, None),
    ("the same row in the request's past: the person's", FXQP, "author", "lq", "g1", None, False, "g1"),
    ("a row of g1 after the landing: no person", FXLAND + [FXAFTER], "person_at", "la", "g1", None, False, None),
    ("the same row's authored party: no party", FXLAND + [FXAFTER], "author", "la", "g1", None, False, None),
    ("the same row's statement as g1: speaks for no one", FXLAND + [FXAFTER], "voice", "la", "g1", "g1", False, ("no_voice", None)),
    ("an addition by g1 after the landing concludes nothing", FXLAND + [add("d3", "S", "k3", ("g1",), ("L",))], "stands",
     "d3", None, None, False, False),
    ("two concurrent landed evictions of each other are contested: g1's row with both landings in its past is the person's",
     FXMUT + [R("la", "note", "g1", ("L", "L2"))], "person_at", "la", "g1", None, False, "g1"),
    ("and the authored party", FXMUT + [R("la", "note", "g1", ("L", "L2"))], "author", "la", "g1", None, False, "g1"),
    ("a row with only one of the two landings in its past reads that landing alone (the other is not in its past)",
     FXMUT + [R("la", "note", "g1", ("L",))], "person_at", "la", "g1", None, False, None),
    ("and the person's live keys: both", FXMUT, "person_keys", None, "g1", None, False, ["g1", "k1"]),
    ("and a row concurrent with one landing", FXMUT + [R("lc", "note", "g1", ("r",))], "person_at", "lc", "g1", None, False, "g1"),
    ("a landing that says refused: g1's row after it is the person's", FXREF + [R("la", "note", "g1", ("L",))], "person_at",
     "la", "g1", None, False, "g1"),
    ("and the authored party", FXREF + [R("la", "note", "g1", ("L",))], "author", "la", "g1", None, False, "g1"),
    ("and the person's live keys: both", FXREF, "person_keys", None, "g1", None, False, ["g1", "k1"]),
]


def lone_world(evict, pool, names_l, l2, pres="plain", vocab="win", prop="k1"):
    """A three-key roster and a lone-path proposal by `prop` (the eviction of g1, or the addition of k3), the pool rows
    answering or following it, and the landing L that states `landed` (naming the answers present, or none); `l2`: no
    second landing, one that names L (after it), or one that does not (concurrent): by the other key, stating
    `refused`. `pres`: the proposal a plain `open` row (`plain`), or the counted `Unseat` (an eviction) or `Offer` (an
    addition) under its self-roster policy that also opens its window (`dual`: the one presentation). `vocab`: the
    answers say the window's words (`win`: approve, object) or the wire's (`wire`: assent, raised)."""
    win = "self_roster_evict" if evict else "self_roster_add"
    oth = "k2" if prop == "k1" else "k1"
    yes, no = ("approve", "object") if vocab == "win" else ("assent", "raised")
    if pres == "dual":
        op = dict(evict_("op", "S", "g1", (prop,), ("d2",)) if evict else add("op", "S", "k3", (prop,), ("d2",)),
                  window=win, slot=("win", "op"), target="g1" if evict else None)
        if not evict: op.pop("target")
    else:
        op = WN.opener("op", prop, win, "S", ("d2",), target="g1") if evict else \
            dict(WN.opener("op", prop, win, "S", ("d2",)), to=("k3",), cosigners=("k3",))
    ans_ = lambda i, who, w: dict(WN.answer(i, who, "op", w, ("op",)), obj="S")
    rows_ = {"a1": ans_("a1", oth, yes), "o1": ans_("o1", "g1", no), "o2": ans_("o2", oth, no),
             "w1": ans_("w1", prop, "withdraw"), "n1": R("n1", "note", "g1", ("r",))}
    ans = [i for i in ("a1", "o1", "o2", "w1") if i in pool]
    rows = [GS, GD1, GD2, op, WN.receipt("r", prop, "op", 0), WN.landing("L", prop, "op", "r", "landed", WN.secs(win),
                                                                          tuple(ans) if names_l else ())]
    rows += [rows_[i] for i in pool]
    if l2:
        rows += [WN.receipt("r2", oth, "op", 0), WN.landing("L2", oth, "op", "r2", "refused", 0, ("L",) if l2 == "after" else ())]
    return rows


evict_ = evict
LONE_PRES = (("plain", "win", "k1"), ("plain", "wire", "k1"), ("dual", "win", "k1"), ("dual", "wire", "k1"),
             ("dual", "wire", "k2"))


def landed_worlds():
    out = []
    for pres, vocab, prop in LONE_PRES:
        for evict in (True, False):
            items = ("a1", "o1", "o2", "w1") + (("n1",) if evict else ())
            for mask in range(1 << len(items)):
                pool = tuple(i for j, i in enumerate(items) if mask >> j & 1)
                for names_l in (True, False):
                    for l2 in (None, "after", "conc"):
                        out.append(("%s %s %s by %s: %s world %s landing names %s second landing %s" % (
                            pres, vocab, prop, prop, "eviction" if evict else "addition", "+".join(pool) or "alone",
                            names_l, l2), evict, lone_world(evict, pool, names_l, l2, pres, vocab, prop)))
    return out


def landed_world_read(evict, rows):
    """(the key set of the person g1 as the seat reads it, whether the change landed: through a landing that stands
    (the recount, `window.outcome`), or by its count (`quorum_standing`) where the proposal is the counted row)."""
    S_ = landed_state(rows)
    got = WN.outcome(S_, "op", "recount", landings=True) if S_.C.get("op") else "none"
    through = isinstance(got, tuple) and got[0] == "landed" and bool(got[1])
    op = S_.by["op"]
    counted = ST.self_roster_change(op) and ST.quorum_standing(S_.Cs, lambda i: S_.anc[i], op) == "landed"
    return sorted(ST.person_keys(S_, "g1")), through or counted


def landed_world_problems():
    out = []
    for name, evict, rows in landed_worlds():
        keys, through = landed_world_read(evict, rows)
        # the seat ends the key (eviction) or seats it (addition) exactly where the change landed
        if ("g1" not in keys) != through if evict else ("k3" in keys) != through:
            out.append("%s: the seat reads %s, the change landed %s" % (name, keys, through))
    return out


def dual_evict(cos=()):
    """The one presentation of an eviction proposal: the counted `Unseat` that also opens its window."""
    return dict(evict_("op", "S", "g1", ("k1",) + tuple(cos), ("d2",)), window="self_roster_evict", slot=("win", "op"))


FXDUAL = [GS, GD1, GD2]
LANDED_FX += [
    ("the one presentation, no answers: open, g1 stays", FXDUAL + [dual_evict()], "person_keys", None, "g1", None, False,
     ["g1", "k1", "k2"]),
    ("a cosigner on the row is a voice: a majority lands it at once", FXDUAL + [dual_evict(("k2",))], "person_keys", None, "g1",
     None, False, ["k1", "k2"]),
    ("the held row and a landing that stands: the end is at the landing", FXDUAL + [dual_evict(), WN.receipt("r", "k1", "op", 0),
     WN.landing("L", "k1", "op", "r", "landed", EW, ())], "person_keys", None, "g1", None, False, ["k1", "k2"]),
    ("a majority of wire answers and no landing lands at once", FXDUAL + [dual_evict(), dict(WN.answer("a1", "k2", "op", "assent",
     ("op",)), obj="S")], "person_keys", None, "g1", None, False, ["k1", "k2"]),
    ("the same on a plain opener lands nothing without a landing (the stated limit)", FXDUAL + [WN.opener("op", "k1",
     "self_roster_evict", "S", ("d2",), target="g1"), dict(WN.answer("a1", "k2", "op", "assent", ("op",)), obj="S")],
     "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]),
    ("every other key raised, and a landing: the count refused it, the landing does not stand", FXDUAL + [dual_evict(),
     dict(WN.answer("o1", "k2", "op", "raised", ("op",)), obj="S"), dict(WN.answer("o2", "g1", "op", "raised", ("op",)), obj="S"),
     WN.receipt("r", "k1", "op", 0),
     WN.landing("L", "k1", "op", "r", "landed", EW, ())], "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]),
]


# 0.7.15: rule 4 for a landed lone-path eviction, and a change built on one that was presented as a counted row. No
# fixture asked either: the planted breaks of the crate at these two places failed no test.
_FXQ_L = FXDUAL + [dual_evict(), WN.receipt("r", "k1", "op", 0), WN.landing("L", "k1", "op", "r", "landed", EW, ())]
LANDED_FX += [
    # an eviction that landed by its count stands whatever the target signs beside the landing (above); rule 4 then reads
    # it as it reads a counted eviction: the key is out for a row that has every row the landing names in its past
    ("a landing that met its count, and a row of the target beside it that holds the two rows the landing names: the "
     "target is out at that row (rule 4, as for a counted eviction)", FXQ + [R("lz", "note", "g1", ("r", "a1"))], "person_at",
     "lz", "g1", None, False, None),
    ("the same where the target's row holds the held row and not the approval: not every row the landing names, so its "
     "person still", FXQ + [R("lw", "note", "g1", ("r",))], "person_at", "lw", "g1", None, False, "g1"),
    ("the same where the target's row holds only the request: its person still", FXQ + [R("ly", "note", "g1", ("op",))],
     "person_at", "ly", "g1", None, False, "g1"),
    ("another key's row beside the landing that holds the two rows it names, asked of the target: out there too",
     FXQ + [R("lv", "note", "k2", ("r", "a1"))], "person_at", "lv", "g1", None, False, None),
    # the one presentation (a counted removal that opens its own window) landed by its landing, not by its count: the
    # landing is the head, and a change that names it counts
    ("the one presentation landed by its landing, then an addition at the landing by the two keys left: it counts",
     _FXQ_L + [add("d3", "S", "k3", ("k1", "k2"), ("L",))], "person_keys", None, "g1", None, False, ["k1", "k2", "k3"]),
    ("the same addition naming the proposal as its head: the landing is the newest change, and it concludes nothing",
     _FXQ_L + [add("d3", "S", "k3", ("k1", "k2"), ("op",))], "person_keys", None, "g1", None, False, ["k1", "k2"]),
]


def dual_ev(oid, who, tgt, head, names=()):
    o = evict_(oid, "S", tgt, (who,), head)
    return dict(o, window="self_roster_evict", slot=("win", oid), names=tuple(names) + tuple(h for h in head if h not in names))


FXH = [GS, GD1, dual_ev("op", "k1", "g1", ("d1",)), WN.receipt("r", "k1", "op", 0), WN.landing("L", "k1", "op", "r", "landed", EW, ())]
FXHC = add("c", "S", "kc", ("k1",), ("L",))
FXHD = add("d", "S", "kd", ("k1", "kc"), ("c",))
FXHO = dict(WN.answer("ob", "g1", "op", "raised", ("op",)), obj="S")
LANDED_FX += [
    ("after a lone landing the tip is the landing", FXH, "tips", None, "S", None, False, ["L"]),
    ("a change that names the landing as its head seats its key and is the tip", FXH + [FXHC], "person_keys", None, "g1", None, False,
     ["k1", "kc"]),
    ("and its tip is that change", FXH + [FXHC], "tips", None, "S", None, False, ["c"]),
    ("two changes on the landing: the keys both seat", FXH + [FXHC, FXHD], "person_keys", None, "g1", None, False, ["k1", "kc", "kd"]),
    ("the target objects after the landing, naming only the proposal: contested, g1 and k1 are live and the changes are not in force",
     FXH + [FXHC, FXHD, FXHO], "person_keys", None, "g1", None, False, ["g1", "k1"]),
    ("and the tip is the roster's, as before the proposal", FXH + [FXHC, FXHD, FXHO], "tips", None, "S", None, False, ["d1"]),
    ("the same objection with the landing in its past changes nothing: g1 stays out",
     FXH + [dict(FXHO, names=("op", "L"))], "person_keys", None, "g1", None, False, ["k1"]),
]


def two_adds(d_names, d_extra=(), rd_names=()):
    c = dict(WN.opener("c", "k1", "self_roster_add", "S", ("d1",)), to=("kc",), cosigners=("kc",))
    d = dict(WN.opener("d", "k1", "self_roster_add", "S", ("d1",)), to=("kd",), cosigners=("kd",), names=("d1",) + tuple(d_names))
    return [GS, GD1, c, d, WN.receipt("rc", "k1", "c", 0), WN.landing("Lc", "k1", "c", "rc", "landed", EW, ()),
            dict(WN.receipt("rd", "k1", "d", 0), names=("d",) + tuple(rd_names)), WN.landing("Ld", "k1", "d", "rd", "landed", EW, ())]


LANDED_FX += [
    ("one key, two additions at one head, the second's receipt names the first's landing: the first seats, the second does not",
     two_adds(("c",), rd_names=("Lc",)), "person_keys", None, "g1", None, False, ["g1", "k1", "kc"]),
    ("the second proposal names the first's landing: refused at the door, the first seats",
     two_adds(("c", "Lc")), "person_keys", None, "g1", None, False, ["g1", "k1", "kc"]),
    ("the second names only the first proposal: two landings at one head, neither seats",
     two_adds(("c",)), "person_keys", None, "g1", None, False, ["g1", "k1"]),
    ("two concurrent additions at one head: neither seats",
     two_adds(()), "person_keys", None, "g1", None, False, ["g1", "k1"]),
]


def double_speaker(at, names_both):
    """k2 opens the eviction of g1; k1 approves and objects (it says both, so nothing); the landing names the approval
    and the held row (and the objection where `names_both`); `at`: the landing's instant (None: no instant anywhere)."""
    op = WN.opener("op", "k2", "self_roster_evict", "S", ("d2",), target="g1")
    a1, o1 = WN.answer("a1", "k1", "op", "approve", ("op",)), WN.answer("o1", "k1", "op", "object", ("op",))
    rec = WN.receipt("r", "k2", "op", None if at is None else 0)
    return [GS, GD1, GD2, op, a1, o1, rec,
            WN.landing("L", "k2", "op", "r", "landed", at, ("a1", "o1") if names_both else ("a1",))]


LANDED_FX += [
    ("a landing with no instant anywhere stands by its count alone: a key that approved and objected counts for nothing, g1 stays",
     double_speaker(None, False), "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]),
    ("the same with the objection in the landing's past: the landing concludes nothing, g1 stays",
     double_speaker(None, True), "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]),
    ("the same with instants and the window elapsed: it stands by the close, g1 is out",
     double_speaker(EW, False), "person_keys", None, "g1", None, False, ["k1", "k2"]),
    ("and with the objection in the landing's past: it still stands by the close, g1 is out",
     double_speaker(EW, True), "person_keys", None, "g1", None, False, ["k1", "k2"]),
    ("an addition whose landing is concurrent with a majority of raises (the wire's word): refused, k3 is not seated",
     [GS, GD1, GD2, dict(WN.opener("op", "k1", "self_roster_add", "S", ("d2",)), to=("k3",), cosigners=("k3",)),
      WN.receipt("r", "k1", "op", 0), WN.landing("L", "k1", "op", "r", "landed", EW, ()),
      dict(WN.answer("o1", "g1", "op", "raised", ("op",)), obj="S"), dict(WN.answer("o2", "k2", "op", "raised", ("op",)), obj="S")],
     "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]),
]


def lone_chg(i, who, win, key=None, head=("d2",)):
    o = WN.opener(i, who, win, "S", head, target=key) if win == "self_roster_evict" else \
        dict(WN.opener(i, who, win, "S", head), to=(key,), cosigners=(key,))
    return [o, WN.receipt("r" + i, who, i, 0), WN.landing("L" + i, who, i, "r" + i, "landed", EW, ())]


FXCB = [GS, GD1, GD2]
LANDED_FX += [
    # a change landed by COUNT and a concurrent lone landing at one head: the lone landing never knocks out the counted one
    ("a counted addition and a concurrent lone addition at one head: both stand (the counted one is not knocked out)",
     FXCB + [add("c", "S", "kc", ("k1", "k2"), ("d2",))] + lone_chg("x", "k1", "self_roster_add", "kd"), "person_keys", None, "g1",
     None, False, ["g1", "k1", "k2", "kc", "kd"]),
    ("a counted eviction and a concurrent lone addition", FXCB + [evict("c", "S", "g1", ("k1", "k2"), ("d2",))]
     + lone_chg("x", "k1", "self_roster_add", "kd"), "person_keys", None, "g1", None, False, ["k1", "k2", "kd"]),
    ("a counted addition and a concurrent lone eviction", FXCB + [add("c", "S", "kc", ("k1", "k2"), ("d2",))]
     + lone_chg("x", "k1", "self_roster_evict", "g1"), "person_keys", None, "g1", None, False, ["k1", "k2", "kc"]),
    ("a counted eviction and a concurrent lone eviction of another key", FXCB + [evict("c", "S", "g1", ("k1", "k2"), ("d2",))]
     + lone_chg("x", "k1", "self_roster_evict", "k2"), "person_keys", None, "g1", None, False, ["k1", "k2"]),
    # (k2 signed the counted row, as its cosigner: a row of the target is any row it signed, so the lone eviction of k2 stands
    # refused; whoever is presented as the counted row's signer, k2's own signature is its sign of life)
    # the honest version: after the target's late objection a new held row cannot name it (the receipt rule), so the second
    # landing concludes nothing; TODAY'S answer, which the silence rule changes (the new held row will name the target's
    # newest row, and then the second landing stands and the changes on the first come back)
    ("TODAY: the target objected after the first landing; a new held row naming it concludes nothing: the changes stay out",
     FXH + [FXHC, FXHD, FXHO, dict(WN.receipt("r2", "k1", "op", 0), names=("op", "ob")), WN.landing("L2", "k1", "op", "r2", "landed", EW, ("ob",))],
     "person_keys", None, "g1", None, False, ["g1", "k1"]),
]


LANDED_FX += [
    ("an eviction and an addition by one key at one head, concurrent: neither stands",
     [GS, GD1] + lone_chg("c", "k1", "self_roster_evict", "g1", ("d1",)) + lone_chg("d", "k1", "self_roster_add", "kd", ("d1",)),
     "person_keys", None, "g1", None, False, ["g1", "k1"]),
    ("two evictions of different keys by one key at one head, concurrent: neither stands",
     [GS, GD1, GD2] + lone_chg("c", "k1", "self_roster_evict", "g1") + lone_chg("d", "k1", "self_roster_evict", "k2"),
     "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]),
]


TA, TB, TC = "k1", "g1", "k2"
tbase = [GS, GD1, GD2]
def t_ev(i,t,head,names=(),rn=()):
    o=WN.opener(i, TA, "self_roster_evict","S",head,target=t,names=names)
    return [o, dict(WN.receipt("r" + i, TA, i,0),names=(i,)+tuple(rn)), WN.landing("L" + i, TA, i,"r"+i,"landed",EW,())]
def t_ad(i,key,head,names=()):
    o=dict(WN.opener(i, TA, "self_roster_add","S",head,names=names),to=(key,),cosigners=(key,))
    return [o, WN.receipt("r" + i, TA, i,0), WN.landing("L" + i, TA, i,"r"+i,"landed",EW,())]
def thief_world(shape,obs,adds):
    if shape==1: r=t_ev("b", TB, ("d2",))+t_ev("c", TC,("Lb",),names=("Lb",),rn=("Lb",)); last="Lc"
    elif shape==2: r=t_ev("b", TB, ("d2",))+t_ev("c", TC,("d2",),names=("Lb",),rn=("Lb",)); last="Lc"
    else: r=t_ev("b", TB, ("d2",))+t_ev("c", TC,("d2",)); last=("Lb","Lc")
    head=last if isinstance(last,tuple) else (last,)
    if adds>=1: r+=t_ad("d","kd",head,names=head); 
    if adds>=2: r+=t_ad("e","ke",("Ld",),names=("Ld",))
    if "B" in obs: r.append(dict(WN.answer("obB", TB,"b","object",("b",)),obj="S"))
    if "C" in obs: r.append(dict(WN.answer("obC", TC,"c","object",("c",)),obj="S"))
    return tbase + r


def thief_oracle(shape, obs, adds):
    """What the text says (CC 3.3.6.4 as of 2026-12-16): each objection brings its own device back and nothing
    else, so in shape 1 C stays off until C objects although B's removal, which C's was built on, fell. A one-day addition built on a
    removal that fell stands by itself: the device that comes back objects to it separately."""
    b, c = "B" in obs, "C" in obs
    if shape == 1:
        keys = {"k1"} | ({"g1"} if b else set()) | ({"k2"} if c else set())
        tips = ["d2"] if b and c else ["Lb"] if c else ["Lc"]
    elif shape == 2:                                   # C's proposal has B's landing in its past at an older head: refused
        keys = {"k1", "k2"} | ({"g1"} if b else set())
        tips = ["d2"] if b else ["Lb"]
    else:                                              # concurrent removals at one head: neither stands until both are signed again
        keys = {"k1"} | ({"g1", "k2"} if b and c else {"g1"} if b else {"k2"} if c else {"g1", "k2"})
        tips = ["d2"] if b and c or not (b or c) else ["Lc"] if b else ["Lb"]
    if adds: keys, tips = keys | {"kd"} | ({"ke"} if adds > 1 else set()), [["Ld", "Le"][adds - 1]]
    return sorted(keys), tips


for _sh in (1, 2, 3):
    for _ob in ((), ("B",), ("C",), ("B", "C")):
        for _ad in (0, 1, 2):
            _nm = "thief: shape %d, objections %s, %d additions" % (_sh, "+".join(_ob) or "none", _ad)
            _w = thief_world(_sh, _ob, _ad)
            _k, _t = thief_oracle(_sh, _ob, _ad)
            LANDED_FX.append((_nm + ": the roster", _w, "person_keys", None, "g1", None, False, _k))
            LANDED_FX.append((_nm + ": the tips", _w, "tips", None, "S", None, False, _t))


LANDED_FX += [
    # an occurrence that names no head concludes nothing (act_names_no_head): counted and lone, its count met or not
    ("a counted addition naming no head concludes nothing, though its count is met (one key)",
     [GS, add("e", "S", "ke", ("g1",), ())], "person_keys", None, "g1", None, False, ["g1"]),
    ("the same naming the founding row as its head seats the key",
     [GS, add("e", "S", "ke", ("g1",), ("S",))], "person_keys", None, "g1", None, False, ["g1", "ke"]),
    ("a counted addition naming no head, its count not met: nothing",
     [GS, GD1, add("e", "S", "ke", ("k1",), ())], "person_keys", None, "g1", None, False, ["g1", "k1"]),
    ("a lone addition naming no head concludes nothing, though its landing stands",
     [GS, GD1] + lone_chg("x", "k1", "self_roster_add", "ke", head=()), "person_keys", None, "g1", None, False, ["g1", "k1"]),
    ("the same naming its head lands",
     [GS, GD1] + lone_chg("x", "k1", "self_roster_add", "ke", head=("d1",)), "person_keys", None, "g1", None, False, ["g1", "k1", "ke"]),
]


# ---- the proposer's withdrawal around the landing, and answers that come after it (CC 3.3.6.4) ----------------------
WB3 = [GS, GD1, GD2]
WGD3 = add("d3", "S", "k3", ("g1", "k1", "k2"), ("d2",))
WB4 = WB3 + [WGD3]


def w_op():
    return WN.opener("op", "k1", "self_roster_evict", "S", ("d2",), target="g1"), WN.receipt("r", "k1", "op", 0)


def w_ans(i, who, word, names=()):
    """An answer on the proposal; the proposal is always named (it is the row answered)."""
    return dict(WN.answer(i, who, "op", word, ("op",)), names=tuple(dict.fromkeys(("op",) + tuple(names))), obj="S")


def w_land(names=()):
    return WN.landing("L", "k1", "op", "r", "landed", EW, tuple(names))


def w_dual(head):
    return dual_ev("op", "k1", "g1", head)


def w_case(name, rows, want, tips=None):
    LANDED_FX.append((name, rows, "person_keys", None, "g1", None, False, want))
    if tips is not None:
        LANDED_FX.append((name + ": the tip", rows, "tips", None, "S", None, False, tips))


_o, _r = w_op()
w_case("the proposer withdraws before the landing and the landing names it: the landing concludes nothing, g1 stays",
       WB3 + [_o, _r, w_ans("w1", "k1", "withdraw"), w_land(("w1",))], ["g1", "k1", "k2"])
w_case("the proposer's withdrawal concurrent with the landing: contested, g1 stays",
       WB3 + [_o, _r, w_ans("w1", "k1", "withdraw"), w_land()], ["g1", "k1", "k2"])
w_case("the proposer's withdrawal with the landing in its past changes nothing: g1 is out",
       WB3 + [_o, _r, w_land(), w_ans("w1", "k1", "withdraw", ("L",))], ["k1", "k2"])
w_case("a majority approved and then the proposer withdrew: the approval stands, g1 is out",
       WB3 + [_o, _r, w_ans("a1", "k2", "approve"), w_ans("w1", "k1", "withdraw", ("a1",)), w_land(("a1", "w1"))], ["k1", "k2"])
w_case("an approval that has the withdrawal in its past approves nothing: g1 stays",
       WB3 + [_o, _r, w_ans("w1", "k1", "withdraw"), w_ans("a1", "k2", "approve", ("w1",)), w_land(("a1", "w1"))], ["g1", "k1", "k2"])
w_case("a withdrawal signed by another key is no voice: the landing stands, g1 is out",
       WB3 + [_o, _r, w_ans("w1", "k2", "withdraw"), w_land(("w1",))], ["k1", "k2"])

# late answers after a landing that stands: the removal lands by count too, and C is out for good
_dp = lambda h: [w_dual(h), _r, w_land()]
w_case("A removes C alone, the landing stands; B assents concurrent with it and C objects: landed by count, C out; the tip is the proposal",
       WB3 + _dp(("d2",)) + [w_ans("a1", "k2", "assent"), w_ans("ob", "g1", "raised")], ["k1", "k2"], ["op"])
w_case("the assent has the landing in its past (not named among its answers): the same",
       WB3 + _dp(("d2",)) + [w_ans("a1", "k2", "assent", ("L",)), w_ans("ob", "g1", "raised")], ["k1", "k2"], ["op"])
w_case("four keys, one late assent and C's objection: not landed by count, the landing is contested, C stays",
       WB4 + _dp(("d3",)) + [w_ans("a1", "k2", "assent"), w_ans("ob", "g1", "raised")], ["g1", "k1", "k2", "k3"], ["d3"])
w_case("four keys, two late assents: landed by count, C is out",
       WB4 + _dp(("d3",)) + [w_ans("a1", "k2", "assent"), w_ans("a2", "k3", "assent"), w_ans("ob", "g1", "raised")],
       ["k1", "k2", "k3"], ["op"])
w_case("B assents and later raises, the met count in the raise's past: the raise is disregarded, C is out",
       WB3 + _dp(("d2",)) + [w_ans("a1", "k2", "assent"), w_ans("a2", "k2", "raised", ("a1",)), w_ans("ob", "g1", "raised")], ["k1", "k2"], ["op"])
w_case("B assents and raises concurrently: B says nothing, the landing is contested, C stays",
       WB3 + _dp(("d2",)) + [w_ans("a1", "k2", "assent"), w_ans("a2", "k2", "raised"), w_ans("ob", "g1", "raised")], ["g1", "k1", "k2"], ["d2"])
# a new phone headed at the landing keeps its seat when a second device then confirms the removal by count
_ph = dict(add("ph", "S", "kp", ("k1", "k2"), ("L",)))
_ph = dict(_ph, names=tuple(_ph["names"]) + ("L",))
w_case("a new phone headed at the landing: seated, and the landing is the tip", WB3 + _dp(("d2",)) + [_ph], ["k1", "k2", "kp"], ["ph"])
w_case("then B assents (the count is met after the landing): the phone keeps its seat",
       WB3 + _dp(("d2",)) + [_ph, w_ans("a1", "k2", "assent")], ["k1", "k2", "kp"], ["ph"])
w_case("the assent has the phone in its past: the same",
       WB3 + _dp(("d2",)) + [_ph, w_ans("a1", "k2", "assent", ("ph",))], ["k1", "k2", "kp"], ["ph"])


# ---- the lone path over a voice's roster of room keys (CC 3.1.3.2): the seat the object counts is `key`, and the window's
# counted scope, concluder and opener are that seat. Each scenario is built over a voice and, beside it, over a person's
# roster of the same shape; the two read the same, in every order the rows arrive in. ----
def vroster(sc, v, devs, agent=False):
    """(rows, head) of a roster of scope `sc` (`self` or `key`) founded by devs[0], each further key added by a strict
    majority of the keys live at the head named."""
    kw = dict(room=RK.ROOM) if sc == "key" else {}
    f = ST.offer(v, devs[0], (devs[0],), sc, "@", "self", **(dict(kw, identity=("agent",)) if agent else kw))
    rows, head = [f], v
    for i, d in enumerate(devs[1:], 1):
        rid = "%s+%d" % (v, i)
        rows.append(ST.offer(rid, devs[0], d, sc, v, "group", (head,), head=(head,), policy="self_roster_add", counted=sc,
                             cosigners=tuple(devs[1:i // 2 + 1]) + (d,), **kw))
        head = rid
    return rows, head


def vchg(sc, v, head, who, win, key, tag="", names=()):
    """A lone change's window rows: the opener, its receipt and its landing."""
    kw = dict(room=RK.ROOM) if sc == "key" else {}
    o = WN.opener("op" + tag, who, win, v, (head,), target=key, names=names) if win == "self_roster_evict" else \
        dict(WN.opener("op" + tag, who, win, v, (head,), names=names), to=(key,), cosigners=(key,))
    return [dict(o, **kw), WN.receipt("r" + tag, who, "op" + tag, 0),
            WN.landing("L" + tag, who, "op" + tag, "r" + tag, "landed", WN.secs(win), ())]


def vans(v, i, who, word, p="op", names=()):
    return dict(WN.answer(i, who, p, word, tuple(names)), obj=v)


def voice_scenarios(sc, v, devs, head):
    """name -> (window rows, want of the roster's holders as indexes into devs, or None where only the twin is compared)."""
    n, d = len(devs), devs
    ev = lambda tgt, who=None: vchg(sc, v, head, who or d[1], "self_roster_evict", tgt)
    out = {}
    last = d[-1]
    first = d[0]
    kwr = dict(room=RK.ROOM) if sc == "key" else {}
    drop = lambda *ix: [i for i in range(n) if i not in ix]
    out["a lone removal"] = (ev(last, d[0]) if n > 2 else ev(first), drop(n - 1) if n > 2 else drop(0))
    out["a lone removal and the target's objection"] = (ev(last, d[0]) + [vans(v, "ob", last, "object", names=("op",))], list(range(n)))
    out["the objection and its withdrawal"] = (ev(last, d[0]) + [vans(v, "ob", last, "object", names=("op",)),
                                                           vans(v, "obw", last, "withdraw", names=("op", "ob"))], None)
    out["a late second approval"] = (ev(last, d[0]) + [vans(v, "ap", d[1], "approve", names=("op",))], None)
    out["the proposer withdraws"] = (ev(last, d[0]) + [vans(v, "pw", d[0], "withdraw", names=("op",))], None)
    out["the voice's first room key removed alone"] = (ev(first, d[1]), drop(0))
    out["a lone removal, the target's objection voids it: the key stays seated"] = (
        ev(last, d[0]) + [vans(v, "ob", last, "object", names=("op",)),
                          WN.landing("L2", d[0], "op", "r", "landed", WN.secs("self_roster_evict"), ("ob",))], None)
    out["a lone addition"] = (vchg(sc, v, head, d[0], "self_roster_add", "kn"), list(range(n)) + [n])
    out["a removal then an addition headed at its landing"] = (
        ev(last, d[0]) + [dict(WN.opener("opb", d[0], "self_roster_add", v, ("Lop" if False else "L",), names=("L",)), to=("kn",),
                               cosigners=("kn",), **kwr), WN.receipt("rb", d[0], "opb", 0),
                          WN.landing("Lb", d[0], "opb", "rb", "landed", WN.secs("self_roster_add"), ())], None)
    out["a key of another voice as the opener"] = (vchg(sc, v, head, "x:other", "self_roster_evict", last), list(range(n)))
    return out


def voice_hold(sc, v, base, rows):
    S_ = landed_state(base + rows)
    return sorted(ST.Seats(S_).holders(sc, v))


def voice_problems(agent_too=True):
    """Every scenario over a voice of two and of three room keys, in every order the window rows arrive in, read the same as
    over a person's roster of the same shape, and where a result is stated, that one."""
    out = []
    for n in (2, 3):
        devs = {"key": ["rk:a%d" % i for i in range(n)], "self": ["x:a%d" % i for i in range(n)]}
        built = {}
        for sc, v in (("key", "vA"), ("self", "S")):
            base, head = vroster(sc, v, devs[sc])
            built[sc] = (base, voice_scenarios(sc, v, devs[sc], head))
        for name in built["key"][1]:
            vrows, want = built["key"][1][name]
            srows, _ = built["self"][1][name]
            got = set()
            for perm in itertools.permutations(range(len(vrows))):
                h = tuple(voice_hold("key", "vA", built["key"][0], [vrows[i] for i in perm]))
                got.add(h)
                tw = tuple(voice_hold("self", "S", built["self"][0], [srows[i] for i in perm]))
                if [x.replace("rk:", "x:") for x in h] != [x.replace("rk:", "x:") for x in tw]:
                    out.append("%d keys: %s: the voice reads %s, the person's roster %s" % (n, name, h, tw))
            if len(got) != 1:
                out.append("%d keys: %s: the order changes the reading: %s" % (n, name, sorted(got)))
            if want is not None and got != {tuple(sorted(devs["key"][i] if i < n else "kn" for i in want))}:
                out.append("%d keys: %s: reads %s, expected %s" % (n, name, sorted(got), want))
    # an agent's voice: neither path runs (CC 3.1.3.2): its one key stays, whoever opens
    ab, ah = vroster("key", "vG", ["rk:g0"], agent=True)
    for name, rows in (("a lone removal", vchg("key", "vG", ah, "rk:g0", "self_roster_evict", "rk:g0")),
                       ("a lone addition", vchg("key", "vG", ah, "rk:g0", "self_roster_add", "rk:g1"))):
        got = voice_hold("key", "vG", ab, rows)
        if got != ["rk:g0"]:
            out.append("an agent's voice, %s: reads %s" % (name, got))
    # a person's roster and a voice held together: neither's change reaches the other
    pb, ph = vroster("self", "S", ["x:a0", "x:a1", "x:a2"])
    vb, vh = vroster("key", "vA", ["rk:a0", "rk:a1", "rk:a2"])
    both = pb + vb + vchg("self", "S", ph, "x:a0", "self_roster_evict", "x:a2", tag="s") + \
        vchg("key", "vA", vh, "rk:a0", "self_roster_evict", "rk:a1", tag="v")
    S_ = landed_state(both)
    got = (sorted(ST.Seats(S_).holders("self", "S")), sorted(ST.Seats(S_).holders("key", "vA")))
    if got != (["x:a0", "x:a1"], ["rk:a0", "rk:a2"]):
        out.append("a person's roster and a voice together: %s" % (got,))
    return out


def _voice_fx():
    for n in (2, 3):
        devs = ["rk:a%d" % i for i in range(n)]
        base, head = vroster("key", "vA", devs)
        for name, (rows, want) in voice_scenarios("key", "vA", devs, head).items():
            got = voice_hold("key", "vA", base, rows)
            LANDED_FX.append(("a voice of %d room keys, %s" % (n, name), base + rows, "holders", None, "vA", "key", False, got))
    ab, ah = vroster("key", "vG", ["rk:g0"], agent=True)
    LANDED_FX.append(("an agent's voice: a lone removal of its key concludes nothing",
                      ab + vchg("key", "vG", ah, "rk:g0", "self_roster_evict", "rk:g0"), "holders", None, "vG", "key", False, ["rk:g0"]))
    LANDED_FX.append(("an agent's voice: a lone addition concludes nothing",
                      ab + vchg("key", "vG", ah, "rk:g0", "self_roster_add", "rk:g1"), "holders", None, "vG", "key", False, ["rk:g0"]))


_voice_fx()


# ---- a later occurrence seats a key again for the rows that have it in their past (CC 2.6.1.7), after a counted eviction
# and after a landed lone one. The rows: `old` (in the eviction's past), `mid` (the eviction in its past, no occurrence),
# `post` (the occurrence in its past), `conc` (concurrent with the eviction). ----
def _ra_world(lone_evict, lone_add, tag, T="k2"):
    """T, a device (k2) or the list's first key (g1), removed and added again. A device comes back; the first key never does."""
    names_old = ("old",)
    sg = ("k1", "k2") if T == "g1" else ("g1", "k1")
    if lone_evict:
        ev = [dict(dual_ev("op", "k1", T, ("d2",), names_old))] + [WN.receipt("r", "k1", "op", 0), w_land()]
        end = "L"
    else:
        ev = [dict(evict("e", "S", T, sg, ("d2",)), names=("d2", "old"))]
        end = "e"
    if lone_add:
        ra = lone_chg("x", "k1", "self_roster_add", T, head=(end,))
        ra[0] = dict(ra[0], names=ra[0]["names"] + (end,))
        again = "Lx"
    else:
        ra = [dict(add("re", "S", T, sg, (end,)))]
        ra[0] = dict(ra[0], names=tuple(dict.fromkeys(tuple(ra[0]["names"]) + (end,))))
        again = "re"
    rows = WB3 + [R("old", "note", T, ("d2",))] + ev + ra + [
        R("mid", "note", T, (end,)), R("post", "note", T, (again,))]
    if not lone_evict:        # (a row of the target concurrent with a lone landing refuses it: the window's silence)
        rows.append(R("conc", "note", T, ("d2",)))
    return rows, end, again


def _ra_cases():
    # a device (k2) comes back by a re-add; the list's first key (g1) never does (D9: a removed first key stays out, by count
    # and by waiting; its device comes back with a new key)
    for T in ("k2", "g1"):
        for le, la in ((False, False), (True, False), (False, True), (True, True)):
            rows, end, again = _ra_world(le, la, "", T)
            t = "%s %seviction, %s re-add" % ("a lone" if le else "a counted", "first key " if T == "g1" else "", "a lone" if la else "a counted")
            back = T != "g1"
            for r, pa, au, sv in (("old", "g1", "g1", ("speaks_for", "g1")), ("mid", None, None, ("no_voice", None) if T == "g1" else ("kid_not_of_iss", None)),
                                  ("post", "g1" if back else None, "g1" if back else None,
                                   ("speaks_for", "g1") if back else ("no_voice", None)),
                                  ("conc", None, None, ("speaks_for", "g1"))):
                for read, want in (("person_at", pa), ("author", au), ("voice", sv)):
                    if r == "conc" and le: continue
                    LANDED_FX.append(("%s: the row `%s` read by %s" % (t, r, read), rows, read, r, T, "g1" if read == "voice" else None,
                                      False, want))
            LANDED_FX.append(("%s: the person's keys at the end" % t, rows, "person_keys", None, "g1", None, False,
                              ["g1", "k1", "k2"] if back else ["k1", "k2"]))
    T = "k2"
    # evicted, added again, evicted again: a row after the second eviction is nobody's
    rows, end, again = _ra_world(False, False, "")
    e2 = evict("e2", "S", T, ("g1", "k1"), (again,))
    e2 = dict(e2, names=tuple(dict.fromkeys(tuple(e2["names"]) + (again, "post"))))
    z = R("z", "note", T, ("e2",))
    for read, want in (("person_at", None), ("author", None)):
        LANDED_FX.append(("evicted, added again, evicted again: a row after the second eviction (%s)" % read, rows + [e2, z], read, "z", T,
                          None, False, want))
    LANDED_FX.append(("the second eviction does not undo the first re-add for a row between them", rows + [e2, z], "author", "post", T, None,
                      False, "g1"))
    # a re-add that does not stand lifts nothing: its landing says `refused`
    rows, end, again = _ra_world(False, True, "")
    rows = [dict(q, says="refused") if q["id"] == "Lx" else q for q in rows]
    for read, want in (("person_at", None), ("author", None)):
        LANDED_FX.append(("a lone re-add whose landing is refused lifts nothing (%s)" % read, rows, read, "post", T, None, False, want))
    # an occurrence that seats the key but has the eviction concurrent with it lifts nothing
    rows, end, again = _ra_world(False, False, "")
    conc_re = dict(add("re2", "S", T, ("g1", "k1"), ("d2",)))
    both = R("both", "note", T, ("e", "re2"))
    LANDED_FX.append(("an occurrence without the eviction in its past lifts nothing for a row that has both", rows + [conc_re, both],
                      "author", "both", T, None, False, None))
    # CC 3.3.6.4 "A device added back": key_evicted_at reads each row in its own past. The key stands for a row only where every
    # held eviction is behind a standing return in that row's own past (so the whole-key answer, key_evictions, still says "held")
    rows, end, again = _ra_world(False, False, "")
    for r, want, why in (("old", True, "a row before the eviction, no return in its past"), ("mid", True, "a row after the eviction without the return"),
                         ("post", False, "a row with the return in its past"), ("conc", True, "a row beside the eviction")):
        LANDED_FX.append(("key_evicted_at: %s (%s)" % (why, r), rows, "evicted_at", r, T, None, False, want))
    LANDED_FX.append(("key_evicted_at: a return beside the eviction re-seats nothing", rows + [conc_re, both], "evicted_at", "both", T, None,
                      False, True))
    e2 = evict("e2", "S", T, ("g1", "k1"), (again,))
    e2 = dict(e2, names=tuple(dict.fromkeys(tuple(e2["names"]) + (again, "post"))))
    LANDED_FX.append(("key_evicted_at: evicted again after the return, a row naming only the first return is ended", rows + [e2, R("z2", "note", T, (again,))],
                      "evicted_at", "z2", T, None, False, True))
    # CC 3.3.6.4, the person map and the per-row reading together: the key is live again for the person, and the readers split by
    # row (a row before the eviction or beside it is ended, a row with the return in its past is not)
    LANDED_FX.append(("a device added back with its key: the person's live keys list it again", rows, "person_keys", None, "g1", None,
                      False, ["g1", "k1", "k2"]))
    LANDED_FX.append(("a device added back with its key: a row naming the return speaks for the person", rows, "author", "post", T, None,
                      False, "g1"))
    LANDED_FX.append(("a device added back with its key: a row beside the eviction speaks for no one", rows, "author", "conc", T, None,
                      False, None))
    LANDED_FX.append(("key_evicted_at: the same row before the second eviction is read as the first return reads it", rows + [e2],
                      "evicted_at", "post", T, None, False, True))
    # a consent revocation by the key reads as it does (M10.6'): the revocation ends the key's voice, a re-add does not undo it
    rows, end, again = _ra_world(False, False, "")
    rvk = CK.row("rvk", "revoke", T, (again,), key=T, ra=5)
    after = R("after", "note", T, ("rvk",))
    LANDED_FX.append(("a key's own revocation after the re-add: a row after it is nobody's", rows + [rvk, after], "author", "after", T, None,
                      False, None))
    # the device comes back, another device is removed by waiting after it: k1 goes, k2 stays (every one-day request after the first
    # is read: newer_landed_head_in_past)
    rows, end, again = _ra_world(True, True, "")
    rows = rows + [WN.opener("op2", "g1", "self_roster_evict", "S", (again,), target="k1"), WN.receipt("r2", "g1", "op2", 0),
                   WN.landing("L2", "g1", "op2", "r2", "landed", EW, ()), R("last", "note", "g1", ("L2",))]
    LANDED_FX.append(("a device removed by waiting, added back by waiting, then another device removed by waiting: the roster", rows,
                      "person_keys", None, "g1", None, False, ["g1", "k2"]))
    # a new key for the device: the old key stays ended, its old rows keep their reading
    rows = WB3 + [R("old", "note", "g1", ("d2",)), dict(evict("e", "S", "g1", ("k1", "k2"), ("d2",)), names=("d2", "old")),
                  add("nk", "S", "g9", ("k1", "k2"), ("e",))]
    rows = rows[:-1] + [dict(rows[-1], names=tuple(dict.fromkeys(tuple(rows[-1]["names"]) + ("e",)))), R("newn", "note", "g9", ("nk",))]
    for r, k, want in (("old", "g1", "g1"), ("newn", "g9", "g1")):
        LANDED_FX.append(("a new key for the device (%s): the old rows keep their reading" % k, rows, "author", r, k, None, False, want))
    LANDED_FX.append(("a new key for the device: g1 stays out of the person's keys", rows, "person_keys", None, "g1", None, False, ["g9", "k1", "k2"]))
    # a voice: a later occurrence of an evicted room key is refused
    devs = ["rk:a0", "rk:a1", "rk:a2"]
    base, head = vroster("key", "vA", devs)
    kw = dict(room=RK.ROOM)
    ev = ST.unseat("ev", "rk:a0", "rk:a2", "key", "vA", "group", (head,), head=(head,), policy="self_roster_evict", counted="key",
                   cosigners=("rk:a1",), **kw)
    re = ST.offer("re", "rk:a0", "rk:a2", "key", "vA", "group", ("ev",), head=("ev",), policy="self_roster_add", counted="key",
                  cosigners=("rk:a1", "rk:a2"), **kw)
    LANDED_FX.append(("a voice: a later occurrence of an evicted room key is refused, its seat stays ended", base + [ev, re], "holders", None,
                      "vA", "key", False, ["rk:a0", "rk:a1"]))
    # who is presented as the removal's signer changes nothing (G2): the voice's first key and a later key remove the third
    for sg, cos in (("rk:a0", ("rk:a1",)), ("rk:a1", ("rk:a0",))):
        ev2 = ST.unseat("ev", sg, "rk:a2", "key", "vA", "group", (head,), head=(head,), policy="self_roster_evict", counted="key",
                        cosigners=cos, **kw)
        LANDED_FX.append(("a voice: two of three room keys remove the third, %s presented as the signer" % sg, base + [ev2], "holders",
                          None, "vA", "key", False, ["rk:a0", "rk:a1"]))
    for sg, cos in (("x:a0", ("x:a1",)), ("x:a1", ("x:a0",))):
        pb, ph = vroster("self", "S", ["x:a0", "x:a1", "x:a2"])
        ev3 = ST.unseat("ev", sg, "x:a2", "self", "S", "group", (ph,), head=(ph,), policy="self_roster_evict", counted="self", cosigners=cos)
        LANDED_FX.append(("a person: two of three devices remove the third, %s presented as the signer" % sg, pb + [ev3], "holders",
                          None, "S", "self", False, ["x:a0", "x:a1"]))


_ra_cases()

# the same with a room the post is in, founded by A or by another member W (the withdrawal headed at the room)
for _f in ("A", "W"):
    for _sg in (("B", "H"), ("H", "B")):
        _L = [found("S", "A"), add("b", "S", "B", ("A",), ("S",)), add("h", "S", "H", ("A", "B"), ("b",))]
        _g = ST.offer("g", _f, ("A", "W"), "member", "@", "self", cosigners=("W",) if _f == "A" else ("A",))
        _p = R("post", "note", "A", ("g",), room="g", head=("g",))
        _w = dict(ST.withdraw("wp", "A", "post", ("post", "g", "x")), head=("g",))
        LANDED_FX.append(("the first key removed by its two devices, %s presented as the signer, in a room %s founded: its withdrawal is no one's"
                          % (_sg[0], _f), _L + [_g, _p, evict("x", "S", "A", _sg, ("h",)), _w], "author", "wp", "A", None, False, None))


# the first key A removed by B and H, whichever is presented as the removal's signer (G2): A's later withdrawal of its post is no one's
for _seen in (True, False):
    for _sg in (("B", "H"), ("H", "B")):
        _L = [found("S", "A"), add("b", "S", "B", ("A",), ("S",)), add("h", "S", "H", ("A", "B"), ("b",)), R("post", "note", "A", ("S",), family="chat:message")]
        _w = ST.withdraw("wp", "A", "post", ("post",) + (("x",) if _seen else ()))
        LANDED_FX.append(("the first key removed by its two devices, %s presented as the signer: its withdrawal %s is no one's"
                          % (_sg[0], "after the removal" if _seen else "beside it"), _L + [evict("x", "S", "A", _sg, ("h",)), _w],
                          "author", "wp", "A", None, False, None))



# A row several keys signed reads the same whichever of them is presented as its signer, and one signer of a counted row
# cannot undo it alone (rules page F3, F4, D14): the cases, each presentation its own entry (check_signers_presented.py reads
# them in every order of their rows, and the planted breaks)
SP_FX = []


def presented(r, sg):
    """r with `sg` presented as its signer and the others, in order, as its cosigners."""
    allk = [r["signer"]] + list(r.get("cosigners", ()))
    return dict(r, signer=sg, cosigners=tuple(x for x in allk if x != sg))


def _sp_lone():
    return [WN.opener("x", "k1", "self_roster_evict", "S", ("d2",), target="k2"), WN.receipt("rx", "k1", "x", 0),
            WN.landing("Lx", "k1", "x", "rx", "landed", EW, ())]


def _sp_dual(signer, cos, answers):
    names = ["g1", "k1", "k2", "k3", "k4"]
    rows, head = [found("S", "g1")], "S"
    for i, k in enumerate(names[1:], 1):
        rid = "d%d" % i
        rows.append(add(rid, "S", k, tuple(names[:i // 2 + 1]), (head,)))
        head = rid
    op = dict(evict_("op", "S", "g1", (signer,) + tuple(cos), (head,)), window="self_roster_evict", slot=("win", "op"))
    op = dict(op, names=tuple(dict.fromkeys(tuple(op["names"]) + (head,))))
    rec = WN.receipt("r", signer, "op", 0)
    land = WN.landing("L", signer, "op", "r", "landed", EW, ())
    ans = [dict(WN.answer("a%d" % i, w, "op", s_, ("op",)), obj="S") for i, (w, s_) in enumerate(answers)]
    return rows + [op, rec, land] + ans


def _sp_gone(who, d2=None):
    x = [WN.opener("x", "k1", "self_roster_evict", "S", ("d2",), target="k2"), WN.receipt("rx", "k1", "x", 0),
         dict(WN.answer("ob", "k2", "x", "object", ("x",)), obj="S"), WN.landing("Lx", "k1", "x", "rx", "landed", EW, ())]
    return [GS, GD1, d2 if d2 is not None else GD2] + x + ([ST.withdraw("w", who, "d2", ("d2",))] if who else [])


def _sp_cases():
    import check_acts as A
    out = []
    keys = lambda name, rows, want: out.append(("signers: " + name, rows, "person_keys", None, "g1", None, False, want))
    base = [GS, GD1, GD2]
    keys("a lone removal alone lands", base + _sp_lone(), ["g1", "k1"])
    for pres in ("k1", "k2"):
        c = presented(dict(evict("c", "S", "g1", ("k1", "k2"), ("d2",)), signer="k1", cosigners=("k2",)), pres)
        pre = presented(dict(add("pre", "S", "kz", ("k1", "k2"), ("d2",)), signer="k1", cosigners=("k2", "kz")), pres)
        keys("a counted row the target cosigned beside the landing (%s presented) refuses it" % pres,
             base + _sp_lone() + [c], ["k1", "k2"])
        keys("a counted row the target signed before the opener (%s presented)" % pres, base + [pre] + _sp_lone(),
             ["g1", "k1", "k2", "kz"])
    z = dict(evict("z", "S", "g1", ("k1", "ZZ"), ("d2",)), signer="k1", cosigners=("ZZ",))
    keys("a row the target did not sign is no sign of life", base + _sp_lone() + [z], ["g1", "k1"])
    five = ["g1", "k1", "k2", "k3", "k4"]
    for name, ans, want in (
            ("the other signer objects, and two more", [("k2", "object"), ("k3", "object"), ("k4", "object")], five),
            ("two others object", [("k3", "object"), ("k4", "object")], five),
            ("the other signer approves", [("k2", "approve")], five[1:]),
            ("the first signer withdraws: one of two counted voices, it does nothing", [("k1", "withdraw")], five[1:]),
            ("the second signer withdraws: it does nothing", [("k2", "withdraw")], five[1:])):
        for sg, co in (("k1", ("k2",)), ("k2", ("k1",))):
            keys("a proposal signed by two, %s presented: %s" % (sg, name), _sp_dual(sg, co, ans), want)
    keys("a stranger cosigner changes nothing", _sp_dual("k1", ("k2", "ZZ"), []), five[1:])
    keys("a proposal signed by one: its withdrawal ends it", _sp_dual("k1", (), [("k1", "withdraw")]), five)
    keys("the target's objection stands", _sp_gone(None), ["g1", "k1", "k2"])
    for who in ("g1", "k1", "k2"):
        keys("%s withdraws the counted row that seated k2: nobody is gone" % who, _sp_gone(who), ["g1", "k1", "k2"])
    for sg, co in (("g1", ("k1", "k2")), ("k1", ("g1", "k2"))):
        keys("the same, %s presented" % sg, _sp_gone("k1", dict(GD2, signer=sg, cosigners=co)), ["g1", "k1", "k2"])
    # one who asks alone for an addition (the row carries their signature and the new key's) withdraws it until the count is met
    # (D14, D14b); an assent that has the withdrawal in its past approves nothing, one beside it counts
    roster2 = [GS, GD1]
    def add_world(yes_names, w_by, w_names=("op",)):
        o = dict(WN.opener("op", "k1", "self_roster_add", "S", ("d1",)), to=("kn",), cosigners=("kn",))
        rows = roster2 + [o, WN.receipt("rop", "k1", "op", 0)]
        if yes_names is not None:
            rows.append(dict(WN.answer("yes", "g1", "op", "approve", yes_names), obj="S"))
        if w_by:
            rows.append(dict(WN.answer("w", w_by, "op", "withdraw", w_names), obj="S"))
        return rows + [WN.landing("Lop", "k1", "op", "rop", "landed", EW, ())]
    keys("a lone request to add a key, withdrawn by its asker, the yes naming the withdrawal: the key is not on the list",
         add_world(("op", "w"), "k1"), ["g1", "k1"])
    keys("the same, the yes beside the withdrawal: the key is on the list", add_world(("op",), "k1"), ["g1", "k1", "kn"])
    keys("the same, the count met before the withdrawal: the key is on the list", add_world(("op",), "k1", ("op", "yes")),
         ["g1", "k1", "kn"])
    keys("the key being added withdraws: it changes nothing", add_world(("op",), "kn"), ["g1", "k1", "kn"])
    # a withdrawal before the joiner accepts ends the offer only where the withdrawer is its lone conferrer
    for name, rows, rid, wb, wu in A.CONCLUDE:
        if name.startswith("and h1 and h2, counted over the holders"):
            base_rows = rows
    r = next(x for x in base_rows if x["id"] == "r")
    j = r["to"][0]
    others = [x for x in base_rows if x["id"] != "r"]
    sg_all = [x for x in [r["signer"]] + list(r.get("cosigners", ())) if x != j]
    for stranger in (False, True):
        for pres in sg_all:
            rr = dict(r, signer=pres, cosigners=tuple([x for x in sg_all if x != pres] + (["ZZ"] if stranger else [])))
            for who in sg_all + (["ZZ"] if stranger else []):
                out.append(("signers: %s withdraws a counted offer (%s presented%s) before %s accepts" % (
                    who, pres, ", a stranger beside" if stranger else "", j),
                    others + [rr, ST.withdraw("w", who, "r", ("r",)), ST.accept("acc", j, "r", ("r", "w"))],
                    "holders", None, "g", "holder", False, ["X", "h1", "h2", "h3"]))
    SP_FX.extend(out)
    LANDED_FX.extend(out)


_sp_cases()


# ---- the window's real length: a landing that came early on a count the recount no longer meets does not stand; one that came
# after the day stands by time; with nobody approving, only the day lets it stand. The crate reads the length from the
# adapter, and where it has none from the count (the cases marked "the adapter states no length"). ----
def _len_fx():
    o, r = w_op()
    early = lambda at, names=(): WN.landing("L", "k1", "op", "r", "landed", at, tuple(names))
    for sfx in ("", " (the adapter states no length)"):
        tag = lambda n: n + sfx
        LANDED_FX.append((tag("landed by count early, then the approval undone: the landing does not stand, g1 stays"),
                          WB3 + [o, r, w_ans("a1", "k2", "approve"), w_ans("e2", "k2", "object"), early(0, ("a1",))],
                          "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]))
        LANDED_FX.append((tag("landed by time, nobody approving: the landing stands, g1 is out"),
                          WB3 + [o, r, early(EW)], "person_keys", None, "g1", None, False, ["k1", "k2"]))
        LANDED_FX.append((tag("landed early with nobody approving: the day has not passed, g1 stays"),
                          WB3 + [o, r, early(0)], "person_keys", None, "g1", None, False, ["g1", "k1", "k2"]))
    LANDED_FX.append(("the approval undone, but the day really passed: the landing stands, g1 is out",
                      WB3 + [o, r, w_ans("a1", "k2", "approve"), w_ans("e2", "k2", "object"), early(EW, ("a1",))],
                      "person_keys", None, "g1", None, False, ["k1", "k2"]))


_len_fx()

# KEY_IN_ROOM.md section 12: the host's list of ends of a room's group (key_evicted_at) names a further key's own withdrawal, of the occurrence or of its record
for _w, _rows in (("C", VR("key") + [KL_REC3, KL_WR3]), ("B", VR("key") + [KL_WO3])):
    _wid = "wr3" if _w == "C" else "wo3"
    LANDED_FX.append(("KL %s: key_evicted_at: a room key that left by its own withdrawal: a row after it is ended" % _w, _rows + [R("x1", "note", "v3", (_wid,))],
                      "evicted_at", "x1", "v3", None, False, True))
    LANDED_FX.append(("KL %s: key_evicted_at: a row beside the withdrawal is ended too (the reader holds the end, as for an eviction)" % _w,
                      _rows + [R("x2", "note", "v3", ("av3",))], "evicted_at", "x2", "v3", None, False, True))
    if _w == "C":
        LANDED_FX.append(("KL C: key_evicted_at: a key of a person's list that withdrew its own record is not ended (CC 3.3.6.4)", KL_SELF + [R("xs", "note", "k2", ("wsx",))],
                          "evicted_at", "xs", "k2", None, False, False))
    LANDED_FX.append(("KL %s: key_evicted_at: the voice's other key is not ended" % _w, _rows + [R("x3", "note", "v2", (_wid,))], "evicted_at", "x3", "v2", None,
                      False, False))


def landed_fx(c):
    _, rows, read, rid, key, iss, own, _ = c
    S_ = landed_state(rows)
    if read == "person_at": return ST.person_of(S_, rid, key)
    if read == "author": return ST.author_person_at(S_, rid, key)
    if read == "evicted_at": return ST.key_evicted_at(S_, rid, key)
    if read == "person_keys": return sorted(ST.person_keys(S_, key))
    if read == "stands": return ST.stands(S_, rid)
    if read == "roster_ends": return sorted(ST.self_roster_ends(S_))
    if read == "tips": return sorted(t["id"] for t in ST.Seats(S_).tips(key))
    if read == "holders": return sorted(ST.Seats(S_).holders(iss, key))
    anc = S_.anc[rid]
    got = ST.statement_voice([q for q in S_.Cs if q["id"] in anc or q["id"] == rid], key, iss, own)
    return got if isinstance(got, tuple) else tuple(got)


def landed_fx_problems():
    out = []
    for c in LANDED_FX:
        got = landed_fx(c)
        if got != c[-1]:
            out.append("%s: got %r, expected %r" % (c[0], got, c[-1]))
    return out


# THE READING OF 2026-12-18 (the Constitution session; CC 2.4.1.1 "Which record begins a self", CC 3.3.6.4, CC 2.7.8 "The
# residual", CC 2.7.9): EVERY FOUNDING RECORD OF ONE KEY IS THE SAME HEAD, the genesis head, and a row that names a second
# record as its head is read exactly as the same row naming the first (seat.head_map: a roster reading, the rows stay as admitted). A second record opens no second roster
# and no second line; binds on different records are ordinary siblings or successors at that one head, by the rules already
# there. Renewals all count (CC 2.4.1.1); no instant is read: asserted_at and attestation_evidence may differ between the
# records with no effect. A record with a `room` is a room key's record and stays apart. One key on two DIFFERENT persons'
# rosters is still nobody's (CC 4.4.3.30). The deciding test is deciding_problems(): the answers for a case with two records of
# one key equal the answers for the same case with every reference to the second replaced by the first and the second dropped.
SB = found("S2", "k1")                                       # a second record of k1, no binds
SE = ST.offer("S", "k1", ("k1",), "self", "@", "self", asserted_at=5)      # the first record, stated later
SF = ST.offer("S2", "k1", ("k1",), "self", "@", "self", asserted_at=1)     # the second record, stated earlier
VR = ST.offer("A0", "k1", ("k1",), "key", "@", "self")      # a record with a room: a room key's, apart
B3 = add("b3", "S2", "k3", ("k1",), ("S2",))                 # k3 bound on the second record
E3B = evict("e3b", "S", "k3", ("k1", "k2"), ("a3",))         # k3 evicted on the first record (S: k1, k2, k3 by a3)
B3S = add("b3s", "S2", "k3", ("k1",), ("S2",))
CASES += [
    ("two alike records of k1, no binds: the key alone is the roster", [S, SB, at(("S", "S2"))], "k1", "k1"),
    ("two alike records of k1, no binds: a key not on it has none", [S, SB, at(("S", "S2"))], "k2", None),
    ("a reader holding only the second record: the key alone is the roster", [SB, at(("S2",))], "k1", "k1"),
    ("binds on the first record, both records held", [S, SB, A2, at(("a2", "S2"))], "k2", "k1"),
    ("binds on the second record, both records held", [S, SB, B3, at(("S", "b3"))], "k3", "k1"),
    ("binds on each record: the first record's bind stands", [S, SB, A2, B3, at(("a2", "b3"))], "k2", "k1"),
    ("binds on each record: the second record's bind stands (one head, two binds)", [S, SB, A2, B3, at(("a2", "b3"))], "k3", "k1"),
    ("a reader holding only the first record reads its bind alone", [S, A2, at(("a2",))], "k2", "k1"),
    ("a reader holding only the second record reads its bind alone", [SB, B3, at(("b3",))], "k3", "k1"),
    ("a reader holding only the second record: the first record's bind is not held", [SB, B3, at(("b3",))], "k2", None),
    ("the records state different instants: no effect, the first record's bind stands", [SE, SF, A2, at(("a2", "S2"))], "k2", "k1"),
    ("the records state different instants: no effect, the second record's bind stands", [SE, SF, B3, at(("S", "b3"))], "k3", "k1"),
    ("a record with a room beside a plain record: one founding, its bind stands", [VR, S, A2, at(("A0", "a2"))], "k2", "k1"),
    ("a record with a room beside a plain record: the key alone", [VR, S, at(("A0", "S"))], "k1", "k1"),
    ("one key on two persons' rosters is nobody's, though the first person has two records",
     [S, SB, A2, T, T2, at(("a2", "b2", "S2"))], "k2", None),
    ("the first person's two records do not make k2 a key of two persons when k2 is on one only",
     [S, SB, A2, T, at(("a2", "S2", "T"))], "k2", "k1"),
    ("the records state different instants: no effect, binds on each record stand",
     [SE, SF, A2, B3, at(("a2", "b3"))], "k2", "k1"),
    ("one key on two persons' rosters is nobody's, the first person's records both carrying binds: its other keys keep it",
     [S, SB, A2, B3, T, T2, at(("a2", "b3", "b2"))], "k2", None),
    ("one key on two persons' rosters is nobody's: the first person's key on its second record keeps its person",
     [S, SB, A2, B3, T, T2, at(("a2", "b3", "b2"))], "k3", "k1"),
    ("a key evicted on the first record is out of the roster of the second record too",
     [S, SB, A2, A3, E3B, B3, at(("e3b", "b3"))], "k3", None),
    ("the eviction concurrent with a bind on the second record, a row naming the head the eviction names: one head, out (CC 3.3.6.4 rule 4)",
     [S, SB, A2, A3, E3B, B3, at(("a3", "b3"))], "k3", None),
    ("the same twin: the bind on the first record, an eviction concurrent with it", [S, A2, A3, E3B, add("b3", "S", "k3", ("k1",), ("S",)),
     at(("a3", "b3"))], "k3", None),
    ("the eviction in the past of the row naming the second record's bind: out", [S, SB, A2, A3, E3B, B3, at(("e3b", "b3"))], "k3", None),
]


# PER-ROOM VOICE FOUNDINGS (CC 3.1.3.2: "The record names the key's one room in `room`, and the key has standing in that room
# only"; the Constitution session, 2026-12-18). A key's voice foundings are counted PER ROOM: one room key with records naming
# two rooms is a voice in each room, each read by its own record; records naming one room are one head (seat.head_map), one voice.
# Within one room a room key that two DIFFERENT voices' rosters seat speaks for neither, and a voice whose removal of the key is
# in the row's own past does not hold it for that row.
def voice_in(v, devs, room):
    """voice_rows with a named room."""
    rows = [ST.offer(v, devs[0], (devs[0],), "key", "@", "self", room=room)]
    head = v
    for i, d in enumerate(devs[1:], 1):
        rid = "%s+%d" % (v, i)
        rows.append(ST.offer(rid, devs[0], d, "key", v, "group", (head,), head=(head,), policy="self_roster_add", counted="key",
                             cosigners=tuple(devs[1:i // 2 + 1]) + (d,), room=room))
        head = rid
    return rows


VG = voice_in("vG", ["rk:a0", "rk:a1"], "g")                    # rk:a0's voice in room g, rk:a1 added
VH = voice_in("vH", ["rk:a0", "rk:b1"], "h")                    # rk:a0's voice in room h, rk:b1 added
VG2 = voice_in("vG2", ["rk:a0", "rk:a2"], "g")                  # a second record of rk:a0 naming room g
VC = voice_in("vC", ["rk:c0", "rk:x"], "g")                     # another voice of room g, rk:x added
VA3 = voice_in("vA", ["rk:a0", "rk:a1", "rk:x"], "g")           # a third key x added by a0 and a1
VX = evict("vAe", "vA", "rk:x", ("rk:a0", "rk:a1"), ("vA+2",), scope="key")      # x removed from vA
CASES += [
    ("one key, two rooms: the voice in the first room stands", VG + VH + [at(("vG",))], "rk:a0", "rk:a0"),
    ("one key, two rooms: the voice in the second room stands", VG + VH + [at(("vH",))], "rk:a0", "rk:a0"),
    ("one key, two rooms: both records named, the key is its own voice", VG + VH + [at(("vG", "vH"))], "rk:a0", "rk:a0"),
    ("one key, two rooms: a device added in the first room speaks there", VG + VH + [at(("vG+1",))], "rk:a1", "rk:a0"),
    ("one key, two rooms: a device added in the second room speaks there", VG + VH + [at(("vH+1",))], "rk:b1", "rk:a0"),
    ("one key, two rooms: a device of the second room has no standing in the first (CC 3.1.3.2)", VG + VH + [at(("vG+1",))],
     "rk:b1", None),
    ("one key, two rooms: a device of the first room has no standing in the second", VG + VH + [at(("vH+1",))], "rk:a1", None),
    ("one key, one room, two records: one voice, the first record's device", VG + VG2 + [at(("vG+1", "vG2"))], "rk:a1", "rk:a0"),
    ("one key, one room, two records: one voice, the second record's device", VG + VG2 + [at(("vG", "vG2+1"))], "rk:a2", "rk:a0"),
    ("one key, one room, two records: a reader holding only the second", VG2 + [at(("vG2+1",))], "rk:a2", "rk:a0"),
    ("a room key seated by two voices of one room is nobody's", VA3 + VC + [at(("vA+2", "vC+1"))], "rk:x", None),
    ("a room key seated by two voices of one room: each voice's other keys keep it", VA3 + VC + [at(("vA+2", "vC+1"))], "rk:c0", "rk:c0"),
    ("the same room key after one voice removed it in the row's own past: the other voice's", VA3 + VC + [VX, at(("vAe", "vC+1"))],
     "rk:x", "rk:c0"),
]

# THE RENEWAL, SELF AND VOICE APART, THE ONE TYPE RULE (the Constitution session, 2026-12-18). Each record is admitted alone and
# concludes as its own row (two concurrent first records both conclude, none picked); every founding record of a key, first or a
# renewal that supersedes its own earlier record (CC 2.4.1.1), is its genesis head for the roster readers.
SR = dict(found("S2", "k1"), names=("S",))                    # a renewal of k1's record S: it names the record it supersedes
CASES += [
    ("a renewal of k1's record: a bind naming the renewal as its head reads as naming the first record",
     [S, SR, B3, at(("b3",))], "k3", "k1"),
    ("a renewal of k1's record: a bind on the first record stands beside it", [S, SR, A2, at(("a2", "S2"))], "k2", "k1"),
    ("a renewal of k1's record: binds on each stand", [S, SR, A2, B3, at(("a2", "b3"))], "k3", "k1"),
    ("a renewal of k1's record: the key evicted on the first record is out of the renewal's roster too",
     [S, SR, A2, A3, E3B, B3, at(("e3b", "b3"))], "k3", None),
    ("a key founding a self and a voice: both read, the self's bind speaks for it",
     [S, A2] + voice_in("vk", ["k1", "k9"], "g") + [at(("a2", "vk+1"))], "k2", "k1"),
    ("a key founding a self and a voice: both read, the voice's device speaks for it",
     [S, A2] + voice_in("vk", ["k1", "k9"], "g") + [at(("a2", "vk+1"))], "k9", "k1"),
    ("a key founding a self and a voice: the voice's device has no standing in the self",
     [S, A2] + voice_in("vk", ["k1", "k9"], "g") + [at(("a2",))], "k9", None),
    ("a key founding a self and a voice, two records of the voice in its room: one voice, the second record's device",
     [S] + voice_in("vk", ["k1", "k9"], "g") + voice_in("vk2", ["k1", "k8"], "g") + [at(("vk+1", "vk2+1"))], "k8", "k1"),
]
def _typed(rows, tid): return [dict(r, identity=("agent",)) if r["id"] == tid else r for r in rows]
_VA2 = voice_in("vA", ["rk:a0", "rk:a1"], "g")
_VB2 = voice_in("vB", ["rk:a0", "rk:b1"], "g")
CASES += [
    # KEY_KIND.md 5d (the Constitution's reading of 2026-12-30; before it, the reading of 2026-12-18 typed the voice by any held record): of
    # several first records of a voice, one that is no word of its first key is enough for a person's list. The add under that record
    # speaks; the add under the record that says agent has only that record in its own past, and concludes nothing
    ("same-room records disagreeing on agent typing, the first typed: the voice has a person's list, and the add under the other record "
     "speaks", _typed(_VA2 + _VB2, "vA") + [at(("vA+1", "vB+1"))], "rk:b1", "rk:a0"),
    ("same-room records disagreeing on agent typing, the first typed: the add under the record that says agent concludes nothing",
     _typed(_VA2 + _VB2, "vA") + [at(("vA+1", "vB+1"))], "rk:a1", None),
    ("same-room records disagreeing on agent typing, the second typed: the voice has a person's list, and the add under the other record "
     "speaks", _typed(_VA2 + _VB2, "vB") + [at(("vA+1", "vB+1"))], "rk:a1", "rk:a0"),
    ("same-room records disagreeing on agent typing, the second typed: the add under the record that says agent concludes nothing",
     _typed(_VA2 + _VB2, "vB") + [at(("vA+1", "vB+1"))], "rk:b1", None),
]
FAMILY_T = dict(found("T", "k1"), group_kind="family")
CASES += [
    ("a family's founding is no record of a self roster: a key added to the family is no key of the person",
     [S, FAMILY_T, add("af", "T", "k2", ("k1",), ("T",)), at(("af", "S"))], "k2", None),
]
COUNT_CASES += [
    ("two concurrent first records of one key: the first concludes", [S, SB], "S", True),
    ("two concurrent first records of one key: the second concludes too, none is picked", [S, SB], "S2", True),
    ("a renewal of the key's record concludes", [S, SR], "S2", True),
    ("a renewal of the key's record: a bind naming it concludes", [S, SR, B3], "b3", True),
]
# (2) no second end of a seat: an eviction of a key the roster has already evicted, with that eviction in its past, concludes
# nothing, whoever signed either (end_of_ended_seat, #220)
_TWICE = [found("S", "k1"), add("a2", "S", "k2", ("k1",), ("S",)), add("a3", "S", "k3", ("k1", "k2"), ("a2",)),
          evict("e1", "S", "k3", ("k1", "k2"), ("a3",))]
COUNT_CASES += [
    ("an eviction of a key the roster has already evicted: the first concludes", _TWICE, "e1", True),
    ("a second eviction of a key already evicted, the first in its past: nothing (no second end of a seat)",
     _TWICE + [evict("e2", "S", "k3", ("k1", "k2"), ("e1",))], "e2", False),
]
# the one type rule: a voice is an agent's where ANY held founding record of it says agent, toward node or agent, in any order
VAGA = ST.offer("vA1", "rk:a0", ("rk:a0",), "key", "@", "self", room="g", identity=("agent",))     # a record of the voice typed agent
VPLN = voice_in("vB", ["rk:a0", "rk:b1"], "g")                  # a record of the same voice, not typed: and an add under it
TYPE_CASES = [
    ("the add under the untyped record concludes where no record typed agent is held", [VPLN[0], VPLN[1]], (), "vB+1", True),
    ("the add under the untyped record concludes also where another first record of the voice says agent: a first record without the word "
     "founds a person's list, and one that is the word takes nothing from it (KEY_KIND.md 5d)", [VPLN[0], VPLN[1], VAGA], (), "vB+1", True),
    ("the same, the add itself naming the agent's record: it is a change of the person's list all the same",
     [VPLN[0], dict(VPLN[1], names=tuple(VPLN[1]["names"]) + (VAGA["id"],)), VAGA], (), "vB+1", True),
]
def type_problems():
    out = []
    for name, rows, held, rid, want in TYPE_CASES:
        with ST.holding(held):
            for o in [list(rows)] + orders(rows)[:7]:
                got = bool(CK.concluded(CK.kept(list(o)), RULE).C.get(rid))
                if got != want: out.append("%s: got %r, expected %r" % (name, got, want)); break
    return out


# THE r96 E3 TWIN, by READER (CC 2.6.1.7: "A vote is read in the past of the row it is on. It counts unless that row has the eviction
# in its past"; CC 3.3.6.4): p1's lone count adds its device p1n to S1 after a landed eviction of p1. A reader with no acknowledgement
# of its own: the count stands. A reader holding the landed eviction in force and having acknowledged it: void for it (a sibling at
# the genesis head), unless two keys met it at the same head or the acknowledged change has it in its past. A count whose own row
# has the eviction in its past counts for no one.
E3_ACK = CK.row("ackn", "ack", "p1b", ("evg",), room="S1", head=("evg",))
E3_AN0 = add("an", "S1", "p1n", ("p1",), ("S1",))                 # p1's lone count, BEFORE the eviction in the eviction's past
E3_EVG2 = dict(GEV, names=("a1c", "an"))                        # the eviction names the count among its past
def e3(count, ack=None):
    return C_E3 + [count] + ([ack] if ack is not None else []) + [admit_z(("p1n", "p2", "p3"), ("an",))]
C_E3 = GW + [GEV]
E3_ONE = add("an", "S1", "p1n", ("p1",), ("S1",))
E3_TWO = add("an", "S1", "p1n", ("p1", "p1b"), ("S1",))
E3_LATE = add("an", "S1", "p1n", ("p1",), ("evg",))
LINE_CASES += [
    ("r96 E3 twin, a reader with no acknowledgement of its own: the count stands (z admitted by p1n, p2, p3)", e3(E3_ONE), None, "az", True),
    ("r96 E3 twin, a reader holding the eviction and having acknowledged it: the count is void for it", e3(E3_ONE, E3_ACK), "p1b", "az", False),
    ("r96 E3 twin, that reader, a count two keys met at the same head: it stands", e3(E3_TWO, E3_ACK), "p1b", "az", True),
    ("r96 E3 twin, that reader, a count the acknowledged change has in its past: it stands",
     GW + [E3_AN0, E3_EVG2, E3_ACK, admit_z(("p1n", "p2", "p3"), ("an",))], "p1b", "az", True),
    ("r96 E3 twin, a count whose own row has the eviction in its past: no reader counts it (no acknowledgement)", e3(E3_LATE), None, "az", False),
    ("r96 E3 twin, a count whose own row has the eviction in its past: no reader counts it (acknowledged)", e3(E3_LATE, E3_ACK), "p1b", "az", False),
]

# the same count on p1's second record (a renewal naming the eviction): one head, so the reader reads it as the one-record twin
E3_S2 = add("an", "S1n", "p1n", ("p1",), ("S1n",))
LINE_CASES += [
    ("r96 E3 twin on the second record, a reader with no acknowledgement of its own: the count stands",
     GW + [GEV, S1N, E3_S2, admit_z(("p1n", "p2", "p3"), ("an",))], None, "az", True),
    ("r96 E3 twin on the second record, a reader holding the eviction and having acknowledged it: void for it, as on the first record",
     GW + [GEV, S1N, E3_S2, E3_ACK, admit_z(("p1n", "p2", "p3"), ("an",))], "p1b", "az", False),
]

# (0.18.0: type_from_past and type_any_record_unread are off this list, and kind_from_held is on it. A key's kind is now read at the placing
# row with its past and from no held record beside it: that was the planted reading of type_from_past, so it is the rule and no break, and
# seat.py holds no code for either name. kind_from_held plants the reading of 0.9 to 0.17.0, any held word, and six cases here catch it.)
PLANTS = ("undone_landing_counts", "end_of_ended_seat", "one_head_unread", "two_records_two_rosters", "one_head_merges_rows", "renewal_not_genesis_head", "self_voice_counted_together",
          "reader_void_roster_unread", "person_evict_unread", "person_first", "person_any_kind", "person_end_unread", "concurrent_eviction_unread",
          "persons_unread", "base_by_key", "revoked_voice_kept", "seated_agent_speaks", "seated_end_gives_voice", "seated_resignation_read", "seated_key_own_seat", "kind_from_held", "lift_author_device", "genesis_unread",
          "remover_counted_over", "opener_withdrawal_voter", "opener_withdrawal_by_key",
          "apart_by_key", "person_keys_by_offer", "nodes_by_offer", "nodes_two_owners_kept", "nodes_revocation_unread",
          "evicted_genesis_speaks", "seated_key_founds", "stranger_evicts", "had_after_counts", "rotated_place_unread",
          "rebinding_unread", "landed_eviction_unread", "landed_add_unread", "landing_recount_unread", "landing_tt_read", "end_reach_at_landing", "answer_words_unread", "empty_head_concludes", "landing_head_stale_unread", "open_window_void_all", "gone_unstanding_unread", "voice_scope_self", "reseat_unread", "evicted_whole_key", "later_eviction_reseated", "own_record_unread", "own_record_self_read", "own_end_unread", "own_end_final_unread", "day_always_passed",
          "self_founding_family", "line_order_unread",
          "claimed_cosigner_counted", "seat_voice_counted", "line_key_end_unread", "agent_by_seat_only", "person_key_lane_unread",
          "end_in_past_only", "two_lists_by_past", "other_list_end_read", "softened_revocation_grants", "trusted_through_ignored", "counts_take_author_end",
          "registered_by_past", "voice_founder_unread", "voice_key_reseats", "agent_voice_adds", "agent_voice_counted", "agent_founds_alone", "room_key_no_person",
          "roster_seat_ended", "founding_withdrawal_ends", "room_key_stays", "genesis_revoked_ends_person", "empty_list_removal_stands", "landed_addition_bars", "landed_removal_bars", "undone_head_voids", "undone_head_own_past", "answer_identity_key_unread", "duty_holders_read_now", "built_by_past", "list_beside_bars", "removal_on_landing_silences", "first_key_readded", "fold_seated_base_self", "fold_answers_unread") + ("node_signer_person", "node_founder_seated", "node_admitted_seated", "infra_person_unsigned_ok", "founding_node_needs_sign", "person_rule_any_roster", "node_barred_any_roster") + SV_PLANTS + ANSWER_PLANTS + RCV_PLANTS + LIVE_OWNER_PLANTS
KE_PLANTS = ("person_key_lane_unread",)
WN_PLANTS = ("duty_holders_read_now",)   # planted in window: the holders a one-holder clause reads, read at the head


def answer(rows, k):
    return ST.person_of(CK.concluded(CK.kept(list(ELW.opened(rows))), RULE), "at", k)


def orders(rows):
    if len(rows) <= 6:
        return [list(p) for p in itertools.permutations(rows)]
    rnd = random.Random(len(rows))
    out = [rows[::-1]]
    for _ in range(40):
        p = list(rows)
        rnd.shuffle(p)
        out.append(p)
    return out


def answer_in(order, k):
    return ST.person_of(CK.arrive(ELW.opened(order), RULE), "at", k)


# the row itself, not who is seated by it: the count at the reading also stops a row with no head (CC 2.4.1.1)
LANDED_CASES += [
    ("a counted addition naming no head concludes nothing, whoever it would seat",
     [SP[1], ST.offer("adn", "p1", "kn", "self", "S1", "group", ("S1",), head=(), policy="self_roster_add", counted="self",
                      cosigners=("kn",))], lambda s: bool(s.C.get("adn")), False),
]



WINDOW_CASES += _moderator_lays_down()


AUTHOR_CASES += _two_lists()

# D9 for the rows a removed first key signs: an addition of it after its removal re-seats it for nothing it signs
_L9 = [found("S", "A"), add("b", "S", "B", ("A",), ("S",)), add("c", "S", "C", ("A", "B"), ("b",)), evict("x", "S", "A", ("B", "C"), ("c",))]
_A9 = add("ra", "S", "A", ("B", "C"), ("x",))
LANDED_FX.append(("a removed first key added back by the others: a row it signs with the addition in its past is no one's",
                  _L9 + [_A9, R("post", "note", "A", ("ra",), family="chat:message")], "author", "post", "A", None, False, None))



# 0.7.16 (the Constitution's reading of 2026-12-18: CC 3.1.3.2 "A node gives no acceptance" and "A node at founding"; CC 3.2
# "Infrastructure does not vote" and Trust + serve; CC 3.2 "Who owns a key"). A founding stands only where a PERSON's
# signature is on it, in any room kind: a founder is no person where ANY held key record of its key has an identity type
# that includes `node` or `agent`, read from every record held, never from the founding's own past. A founding no person
# signs is admitted, concludes nothing and seats nobody (`no_person_founder`). Over a room that is not `infrastructure` a
# node's key is never seated, as founder or as member. Over an `infrastructure` community the founding seats its listed
# nodes by the persons' signatures (a node never signs it) and stands only where every listed person signed.
def _reg(i, k, ident):
    return ST.offer(i, k, k, "registered", k, "self", identity=(ident,))


def _fcase(name, rows, held, probes):
    """(name, rows, the key records held beside them, [(probe, expected)]): a probe is ("c", row id): stands;
    ("h", scope, room): the holders of that seat."""
    return (name, rows, tuple(held), probes)


def _probe(S, pr):
    return ST.stands(S, pr[1]) if pr[0] == "c" else sorted(ST.Seats(S).holders(pr[1], pr[2]))


FP_N = (_reg("ra", "a", "node"), _reg("rb", "b", "node"))
FP_U = (_reg("ra", "a", "user"), _reg("rb", "b", "user"))
FP_G = (_reg("ra", "a", "agent"), _reg("rb", "b", "agent"))
FP_F = ST.found("f", "a", ["a", "b"], cosigners=("b",))
FP_FL = ST.found("f", "a", ["a", "b"], cosigners=("b",), names=("ra", "rb"))          # the records in its past
FP_N3 = R("n3", "note", "a", ("f",), head=("f",))
FP_MIX = (_reg("ra", "a", "node"), _reg("rb", "b", "user"))
FP_TWO = (_reg("ra", "a", "user"), _reg("ra2", "a", "node"))                          # one key, two held records
FP_I = lambda **kw: ST.offer("g", "p1", kw.pop("to", ("p1", "p2", "n1")), "founder", "@", "self",
                             cosigners=kw.pop("cosigners", ("p2",)), cohort_subkind="infrastructure",
                             consensus_protocol="quorum:2/3", **kw)
FP_RN = _reg("rn", "n1", "node")
FP_RN2 = FP_RN
FP_LONE = ST.found("f", "a", ["a"])
FP_GO = ST.found("go", "p1", ["p1"])
FP_ADM = ST.offer("goz", "p1", "n9", "member", "go", "group", ("go",), head=("go",), policy="community_invite",
                  cosigners=("n9",))
FOUNDING_CASES = [
    # a key's kind is asked of the row that places it (KEY_KIND.md 5f; the Constitution's reading of 2026-12-30): a founding record reads its signers
    # by their own words in ITS OWN past. A record of a signer that is held and that the founding record does not name changes nothing there
    _fcase("a community two keys found, their node records held and not in its past: both sign as persons, and it seats both",
           list(FP_N) + [FP_F, FP_N3], FP_N, [(("c", "f"), True), (("h", "member", "f"), ["a", "b"])]),
    _fcase("a community of two nodes, the records in its past: it concludes nothing and seats nobody", list(FP_N) + [FP_FL, FP_N3], FP_N,
           [(("c", "f"), False), (("h", "member", "f"), [])]),
    _fcase("a community of two agents concludes nothing (as before)", list(FP_G) + [FP_FL], FP_G,
           [(("c", "f"), False), (("h", "member", "f"), [])]),
    _fcase("two users found it: seated both", list(FP_U) + [FP_F], FP_U, [(("c", "f"), True), (("h", "member", "f"), ["a", "b"])]),
    _fcase("no key record held: both are persons and seated", [FP_F], (), [(("c", "f"), True), (("h", "member", "f"), ["a", "b"])]),
    _fcase("a node signs beside a person, its record in the founding record's past: it concludes, and the node is not seated as a member",
           list(FP_MIX) + [dict(FP_F, names=("ra",))], FP_MIX, [(("c", "f"), True), (("h", "member", "f"), ["b"])]),
    _fcase("the same, the record not in its past: the key signs as a person and is seated",
           list(FP_MIX) + [FP_F], FP_MIX, [(("c", "f"), True), (("h", "member", "f"), ["a", "b"])]),
    _fcase("a key with a user record and a node record, the founding record naming the node record: no person founded it, it concludes nothing",
           list(FP_TWO) + [dict(FP_LONE, names=("ra2",))], FP_TWO, [(("c", "f"), False)]),
    _fcase("the same, the founding record naming neither: one person founds the room",
           list(FP_TWO) + [FP_LONE], FP_TWO, [(("c", "f"), True)]),
    _fcase("a later admission of a key by a row that names the key's node record seats it nowhere",
           [_reg("rn9", "n9", "node"), FP_GO, dict(FP_ADM, names=tuple(FP_ADM["names"]) + ("rn9",))], [_reg("rn9", "n9", "node")],
           [(("c", "goz"), True), (("h", "member", "go"), ["p1"])]),
    _fcase("the same admission not naming the record: a person's seat",
           [_reg("rn9", "n9", "node"), FP_GO, FP_ADM], [_reg("rn9", "n9", "node")],
           [(("c", "goz"), True), (("h", "member", "go"), ["n9", "p1"])]),
    _fcase("an infrastructure community founded by its persons, naming its listed node's record, seats the node as a node, never a founder",
           [FP_RN, FP_I(names=("rn",))], [FP_RN], [(("c", "g"), True), (("h", "founder", "g"), ["p1", "p2"]), (("h", "node", "g"), ["n1"])]),
    _fcase("the same, the node's own signature on it: it is still a node's seat, never a founder's",
           [FP_RN, FP_I(cosigners=("p2", "n1"), names=("rn",))], [FP_RN],
           [(("c", "g"), True), (("h", "founder", "g"), ["p1", "p2"]), (("h", "node", "g"), ["n1"])]),
    _fcase("the same record not naming the node's record: the key is listed as a person who did not sign, and the record stands nowhere",
           [FP_RN, FP_I()], [FP_RN], [(("c", "g"), False), (("h", "node", "g"), [])]),
    _fcase("an infrastructure community whose listed person did not sign stands nowhere",
           [FP_RN, FP_I(cosigners=())], [FP_RN], [(("c", "g"), False), (("h", "node", "g"), [])]),
    _fcase("an infrastructure community of nodes alone concludes nothing", [FP_RN, ST.offer(
        "g", "n1", ("n1",), "founder", "@", "self", ("rn",), cohort_subkind="infrastructure", consensus_protocol="quorum:1/1")],
        [FP_RN], [(("c", "g"), False)]),
    _fcase("a node's own roster of keys is no room: its founding concludes (the person rule is a room's)",
           [FP_RN2, ST.found("sf", "n1", ["n1"], scope="self", names=("rn",))], [FP_RN2], [(("c", "sf"), True)]),
    _fcase("an agent's own roster of keys concludes as well", [_reg("rg", "g1", "agent"), ST.found("sg", "g1", ["g1"], scope="self", names=("rg",))],
           [_reg("rg", "g1", "agent")], [(("c", "sg"), True)]),
    # a node's or an agent's own roster of keys seats its key: a roster of keys is no room (CC 3.1.3.2; CC 3.2 Trust + serve)
    _fcase("a node's own self roster seats its key (a roster of keys is no room)",
           [FP_RN2, ST.found("sf", "n1", ["n1"], scope="self", names=("rn",))], [FP_RN2],
           [(("c", "sf"), True), (("h", "self", "sf"), ["n1"])]),
    _fcase("an agent's own self roster seats its key", [_reg("rg", "g1", "agent"), ST.found("sg", "g1", ["g1"], scope="self", names=("rg",))],
           [_reg("rg", "g1", "agent")], [(("c", "sg"), True), (("h", "self", "sg"), ["g1"])]),
    # CC 3.1.3.2 "A node's row in a private room": Persist's `pair` (ask_room_rows.rs). The room key ra's record is typed user
    # and issued by the person pa (modelled as a `registered` record of ra typed user: the model has no separate room-key form);
    # ra signs a private community founding, founders [ra], duty holder ra, majority. A key typed user is a person: it stands.
    _fcase("a private room founded by its room key, the key's record typed user: it stands and seats the key",
           [_reg("rra", "ra", "user"), ST.found("pf", "ra", ["ra"], {"moderate": ("ra",)}, membership="private",
                                              consensus_protocol="majority", head=("rra",), names=("rra",))], [_reg("rra", "ra", "user")],
           [(("c", "pf"), True), (("h", "member", "pf"), ["ra"])]),
    _fcase("the same, the room key's record typed node: it concludes nothing",
           [_reg("rra", "ra", "node"), ST.found("pf", "ra", ["ra"], {"moderate": ("ra",)}, membership="private",
                                              consensus_protocol="majority", head=("rra",), names=("rra",))], [_reg("rra", "ra", "node")],
           [(("c", "pf"), False), (("h", "member", "pf"), [])]),
    _fcase("a node's owner binding is its own proof and its owner's: it concludes (CC 3.2, unchanged)",
           [FP_RN, ST.offer("nb", "n1", "o1", "owner", "n1", "self", cosigners=("o1",))], [FP_RN],
           [(("c", "nb"), True)]),
]
def founding_problems():
    out = []
    for name, rows, held, probes in FOUNDING_CASES:
        with ST.holding(held):
            S = CK.concluded(CK.kept(list(ELW.opened(rows))), RULE)
            for pr, want in probes:
                got = _probe(S, pr)
                if got != want: out.append("%s: %r got %r, expected %r" % (name, pr, got, want))
            for o in orders(rows)[:41]:
                S2 = CK.arrive(ELW.opened(o), RULE)
                if [_probe(S2, pr) for pr, _ in probes] != [_probe(S, pr) for pr, _ in probes]:
                    out.append("%s: order %s differs" % (name, [r["id"] for r in o])); break
    return out


# THE CASES THE ONE-HEAD READING CHANGES. Until 0.7.16 a second founding of one key was a rival (r96 G1): a fresh reader waited
# and read neither. Under the reading of 2026-12-18 (CC 3.3.6.4, CC 2.7.8 "The residual", CC 2.4.1.1) the two records are one head,
# and each of these cases has the answer of its one-record twin (the same rows, the second record replaced by the first and
# dropped: deciding_problems). Each entry: (a case name up to its first ": ", the answer until 0.7.16, the answer now, how many
# cases). A problem line that matches an entry is the expected change; one that does not is a problem. RETIRED_G1 is empty: the
# cases that kept their answer (r99 D1, r100 X5 and r96 E2's second case) are live and unlisted.
ONE_HEAD_NOW = (
    # the key is on the one roster, so it has its person
    ("G1 (the reader's line)", 'None', "'k1'", 1),
    ('G1', 'None', "'k1'", 1),
    # the reader holds one head and waits for no rival: the row stands, or the count is met, as the same row naming the first record
    ('K7, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r96 E2: after its eviction p1 founds a second roster S1n', 'False', 'True', 1),
    ('r96 E3', 'False', 'True', 2),
    ('r96', 'False', 'True', 3),
    ('r99 D2, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99 D4, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99 D6, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99 D7, fresh reader', 'False', 'True', 1),
    ('r99 D8, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99 D9, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99 D10, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99c T1, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99c T1, fresh reader', 'False', 'True', 1),
    ('r100 X-like', 'False', 'True', 1),
    ('r99 Y3-like, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99c T3, a fresh reader (its line takes up no roster)', 'False', 'True', 1),
    ('r99c T3, fresh reader', 'False', 'True', 3),
    ('r100 X1, reader x', 'False', 'True', 1),
    ('r100 X2, a fresh reader', 'False', 'True', 1),
    ('r100 X3, a fresh reader', 'False', 'True', 1),
    ('r100 X4, a fresh reader', 'False', 'True', 1),
    ('r100 Y3, a fresh reader', 'False', 'True', 1),
    ('r100 Y5, a fresh reader', 'False', 'True', 1),
    ('r100 Y6, a fresh reader', 'False', 'True', 1),
    ('r100 D2, a fresh reader', 'False', 'True', 1),
    ('r100 D7, a fresh reader', 'False', 'True', 1),
    ('r100 D10, a fresh reader', 'False', 'True', 1),
    ('r100 T1, a fresh reader', 'False', 'True', 1),
    ('r100 T1 (p1x signs), reader p4', 'False', 'True', 1),
    ('r100 T3, a fresh reader', 'False', 'True', 1),
    ('r100 T3 (x9 signs), reader m4', 'False', 'True', 1),
    ('r100 P2, reader p4', 'False', 'True', 1),
    ('r100 P3, a fresh reader', 'False', 'True', 1),
    ('r100 Q, reader q', 'False', 'True', 1),
    ('r100 V, reader q4', 'False', 'True', 1),
    ('r100 restore, a fresh reader', 'False', 'True', 1),
    ('K1 on the line', 'False', 'True', 1),
    # the binds on both records are binds at the one head: its keys live
    ('G1', '[]', "['k1', 'k2', 'kx']", 1),
    ("r99 D3, the reader's line", '[]', "['p1b', 'p1c']", 1),
    # x names its own row: read as the same row naming the first record (the one-record answer)
    ('r100 X5 (x names its own row), reader x', 'True', 'False', 1),
)
RETIRED_G1 = ()


# The cases ONE_HEAD_NOW changed, with the answers they had until 0.7.16, read under the retired reading (MUTATION
# two_records_two_rosters: two records of one key are two rosters, a rival that waits, the reader's line choosing between them). The
# reader's line (takes_up, own_row) is read only there, so the planted breaks of the line are caught by these cases and by no other:
# the cases ONE_HEAD_NOW changed, and every case of the reader's line (LINE_CASES, KV_LINE_CASES).
RETIRED_READING = []


def retired_hits():
    """The names of the retired-reading cases whose answer differs from the one they had, with the retired reading armed."""
    out = []
    ST.MUT.add("two_records_two_rosters")
    try:
        for table, w, c in RETIRED_READING:
            if table is CASES: got = answer(c[1], c[2])
            elif table is COUNT_CASES: got = concludes(c[1], c[2])
            elif table is PERSON_KEYS_CASES: got = sorted(ST.person_keys(concluded_set(c[1]), c[2]))
            elif table is LINE_CASES: got = line_concludes(c[1], c[2], c[3])
            elif table is KV_LINE_CASES: got = line_concludes(c[1], c[2], c[3], c[5])
            else: got = ST.stands(CK.concluded(CK.kept(list(ELW.opened(c[1]))), c[4]), c[2])
            if got != c[w]: out.append("retired reading: " + c[0])
    finally:
        ST.MUT.discard("two_records_two_rosters")
    return out


def apply_one_head():
    """Set the expectation of every case ONE_HEAD_NOW lists to the one-record answer (its twin's), and say why in its name.
    Returns how many expectations it set; main requires the sum of the counts."""
    n = 0
    del RETIRED_READING[:]
    for table, w in ((CASES, 3), (COUNT_CASES, 3), (PERSON_KEYS_CASES, 3), (LINE_CASES, 4), (KV_LINE_CASES, 4), (R74_CASES, 3)):
        for i, c in enumerate(table):
            if (table is LINE_CASES or table is KV_LINE_CASES) and "twin on the second record" not in c[0]:
                RETIRED_READING.append((table, w, c))     # the whole of the reader's line (but the twins this patch added: no retired answer)
            for lab, old, new_, _ in ONE_HEAD_NOW:
                if (c[0].split(": ")[0] == lab or (": " in lab and c[0].startswith(lab))) and repr(c[w]) == old:
                    if table is not LINE_CASES and table is not KV_LINE_CASES: RETIRED_READING.append((table, w, c))
                    table[i] = (c[0] + " [one head, CC 3.3.6.4: the answer of the one-record twin]",) + tuple(c[1:w]) + (eval(new_),) + tuple(c[w + 1:])
                    n += 1
                    break
    return n


def one_record_twin(rows, keep_last=False):
    """The rows with every record of one key but the first (the last, keep_last) dropped and every reference to it replaced by
    the one kept: the same rows as a reader of ONE record reads them. None where no key has two records."""
    fam = {}
    for g in rows:
        f = ST.founding_family(g)
        if f is not None and all(x["id"] != g["id"] for x in fam.get(f, ())): fam.setdefault(f, []).append(g)
    m = {}
    for gs in fam.values():
        keep = (max if keep_last else min)(gs, key=lambda g: g["id"])
        for g in gs:
            if g is not keep: m[g["id"]] = keep["id"]
    if not m: return None
    out = [dict(r, **{k: ST._reread(v, m) for k, v in r.items() if k not in ST._NOT_REFS}) for r in rows if r["id"] not in m]
    return [dict(r, names=tuple(n for n in r["names"] if n != r["id"])) if r.get("names") and r["id"] in r["names"] else r for r in out]


def deciding_problems():
    """THE DECIDING TEST (the reading of 2026-12-18): for every reader and every arrival order, the answer for a row naming a
    second record of a key equals the answer for the same row naming the first with the second absent. Every case with two
    records of one key: its answers, and those of its one-record twin (the first record kept, and the last kept), equal."""
    out = []
    for name, rows, k, want in CASES:
        if name.startswith("same-room records disagreeing"): continue     # the type rule reads every record's mark: a twin drops one
        for last in (False, True):
            tw = one_record_twin(rows, last)
            if tw is None: break
            if answer(rows, k) != answer(tw, k):
                out.append("deciding test: %s: %r with two records, %r with one" % (name, answer(rows, k), answer(tw, k)))
            for o in orders(rows)[:12]:
                if answer_in(o, k) != answer_in(one_record_twin(o, last), k):
                    out.append("deciding test: %s: order %s differs from the twin" % (name, [r["id"] for r in o])); break
    for name, rows, rid, want in COUNT_CASES:
        for last in (False, True):
            tw = one_record_twin(rows, last)
            if tw is None: break
            if all(r["id"] != rid for r in tw): continue              # it asks of the dropped record's own row: it concludes, as the head does
            if concludes(rows, rid) != concludes(tw, rid):
                out.append("deciding test: %s: %r with two records, %r with one" % (name, concludes(rows, rid), concludes(tw, rid)))
    for name, rows, k, want in PERSON_KEYS_CASES:
        tw = one_record_twin(rows)
        if tw is not None and sorted(ST.person_keys(concluded_set(rows), k)) != sorted(ST.person_keys(concluded_set(tw), k)):
            out.append("deciding test: %s: %r with two records, %r with one" % (name, sorted(ST.person_keys(concluded_set(rows), k)),
                                                                              sorted(ST.person_keys(concluded_set(tw), k))))
    return out


def case_problems():
    problems, n = [], 0
    for name, rows, k, want in CASES:
        got = answer(rows, k)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows):
            n += 1
            if answer_in(o, k) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, rid, k, want in AUTHOR_CASES:
        got = author_answer(rows, rid, k)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:21]:
            n += 1
            if ST.author_person_at(CK.arrive(ELW.opened(o), RULE), rid, k) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, rid, k, want in REVOKER_CASES:
        got = revoker_answer(rows, rid, k)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
    for name, rows, rid, want in COUNT_CASES:
        got = concludes(rows, rid)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:41]:
            n += 1
            if ST.stands(CK.arrive(ELW.opened(o), RULE), rid) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, rid, want, rule in R74_CASES:
        got = ST.stands(CK.concluded(CK.kept(list(ELW.opened(rows))), rule), rid)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
    for name, rows, want in WINDOW_CASES:
        got = window_outcome(rows)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        if want != "landed" and ST.landed_evictions(CK.concluded(CK.kept(list(ELW.opened(rows))), RULE_W),
                                                    CK.concluded(CK.kept(list(ELW.opened(rows))), RULE_W).Cs):
            problems.append("%s: a landing after the day stands" % name)
    for name, rows, rid, want in BALLOT_CASES:
        got = concludes(rows, rid)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
    for name, rows, want in R78K_CASES:
        got = ag_held(rows)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:21]:
            n += 1
            if ("AG" in ST.Seats(CK.arrive(ELW.opened(o), RULE_W)).holders("agent", "g")) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, want in LATENT_CASES:
        got = latent_outcome(rows)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
    for name, rows, k, want in PERSON_KEYS_CASES:
        got = sorted(ST.person_keys(concluded_set(rows), k))
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:21]:
            n += 1
            if sorted(ST.person_keys(CK.arrive(o, RULE), k)) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, k, want in NODES_CASES:
        got = sorted(ST.nodes_of(concluded_set(rows), k))
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:21]:
            n += 1
            if sorted(ST.nodes_of(CK.arrive(o, RULE), k)) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, f, want in LANDED_CASES:
        got = f(landed_state(rows))
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
        for o in orders(rows)[:21]:
            n += 1
            if f(CK.arrive(o, RULE_W)) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in o]))
                break
    for name, rows, rd, rid, want in LINE_CASES:
        got = line_concludes(rows, rd, rid)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
    for name, rows, rd, rid, want, kv in KV_LINE_CASES:
        got = line_concludes(rows, rd, rid, kv)
        if got != want:
            problems.append("%s: got %r, expected %r" % (name, got, want))
    problems += rcv_problems() + answer_problems() + sv_problems() + landed_fx_problems() + landed_world_problems() + voice_problems() + founding_problems() + type_problems()
    return problems, n


def plant_hits():
    return [c[0] for c in CASES if answer(c[1], c[2]) != c[3]] + \
          [c[0] for c in AUTHOR_CASES if author_answer(c[1], c[2], c[3]) != c[4]] + \
          [c[0] for c in REVOKER_CASES if revoker_answer(c[1], c[2], c[3]) != c[4]] + \
          [c[0] for c in COUNT_CASES if concludes(c[1], c[2]) != c[3]] + \
          [c[0] for c in WINDOW_CASES if window_outcome(c[1]) != c[2]] + \
          [c[0] for c in BALLOT_CASES if concludes(c[1], c[2]) != c[3]] + \
          [c[0] for c in R74_CASES if ST.stands(CK.concluded(CK.kept(list(ELW.opened(c[1]))), c[4]), c[2]) != c[3]] + \
          [c[0] for c in R78K_CASES if ag_held(c[1]) != c[2]] + \
          [c[0] for c in LATENT_CASES if latent_outcome(c[1]) != c[2]] + \
          [c[0] for c in PERSON_KEYS_CASES if sorted(ST.person_keys(concluded_set(c[1]), c[2])) != c[3]] + \
          [c[0] for c in NODES_CASES if sorted(ST.nodes_of(concluded_set(c[1]), c[2])) != c[3]] + \
          [c[0] for c in LANDED_CASES if c[2](landed_state(c[1])) != c[3]] + \
          [c[0] for c in LINE_CASES if line_concludes(c[1], c[2], c[3]) != c[4]] + \
          [c[0] for c in KV_LINE_CASES if line_concludes(c[1], c[2], c[3], c[5]) != c[4]] + \
          [c[0] for c in RCV_CASES if rcv_case(c) != c[4]] + rcv_problems() + answer_problems() + sv_hit() + landed_fx_problems() + founding_problems() + deciding_problems() + type_problems() + retired_hits()


def plant_run(plant, base):
    """The cases whose answer the planted break `plant` changes (those that already differ with none planted are not counted)."""
    (KE.MUT if plant in KE_PLANTS else AU.MUT if plant in RCV_PLANTS else WN.MUT if plant in WN_PLANTS else ST.MUT).add(plant)
    try:
        return [h for h in plant_hits() if h not in base]
    finally:
        ST.MUT.discard(plant)
        KE.MUT.discard(plant)
        AU.MUT.discard(plant)
        WN.MUT.discard(plant)


def plants_forked(base, jobs):
    """plant_run for every planted break, `jobs` at a time, each in a child process forked from this one after the cases have run: it starts
    from the same state as a planted break does in the loop, and gives its memory back when it ends. {plant: the cases it changes}, None for
    a child that ended without a result. The check then runs in about a third of the time on three processors (it is the longest of all)."""
    import json
    import tempfile
    out, running, todo = {}, {}, list(PLANTS)
    with tempfile.TemporaryDirectory() as d:
        while todo or running:
            while todo and len(running) < jobs:
                plant = todo.pop(0)
                f = os.path.join(d, "%d.json" % len(out))
                out[plant] = None
                sys.stdout.flush()
                pid = os.fork()
                if pid == 0:
                    try:
                        hit = plant_run(plant, base)
                        with open(f, "w") as w:
                            json.dump(hit, w)
                        os._exit(0)
                    except BaseException:
                        os._exit(4)
                running[pid] = (plant, f)
                out[plant] = f
            pid, _status = os.wait()
            plant, f = running.pop(pid)
            try:
                with open(f) as r:
                    out[plant] = json.load(r)
            except (OSError, ValueError):
                out[plant] = None
    return out


def main(jobs=1):
    set_ = apply_one_head()
    if set_ != sum(c for *_, c in ONE_HEAD_NOW):
        print("the cases the one-head reading changes: %d expectations set, listed %d" % (set_, sum(c for *_, c in ONE_HEAD_NOW)))
        return 1
    problems, n = case_problems()
    problems += deciding_problems()
    base = set(plant_hits())      # what differs at the default: none now (the expectations are the one-record answers)
    caught = 0
    forked = plants_forked(base, jobs) if jobs > 1 else None
    for plant in PLANTS:
        hit = forked[plant] if forked is not None else plant_run(plant, base)
        if hit is None:
            print("  plant %-20s NO RESULT (its process ended without one)" % plant)
            problems.append("plant %s: no result" % plant)
            continue
        caught += bool(hit)
        print("  plant %-20s %s" % (plant, "caught by %d cases, first: %s" % (len(hit), hit[0]) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % plant)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases (%d of a key's person, %d of a count over persons, %d of a window's answers, %d of "
          "ballots, %d of the review r74, %d of the review r78k, %d of the opener's withdrawal, %d of a person's keys, "
          "%d of an owner's nodes, %d of a node's reception, %d of a self roster's answers), %d arrival orders, "
          "%d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems),
             len(CASES) + len(SV_CASES) + len(AUTHOR_CASES) + len(COUNT_CASES) + len(WINDOW_CASES) + len(BALLOT_CASES) + len(R74_CASES) + len(R78K_CASES)
             + len(LATENT_CASES) + len(PERSON_KEYS_CASES) + len(NODES_CASES) + len(RCV_CASES) + len(ANSWER_CASES) + len(ANSWER_KEYS_CASES), len(CASES),
             len(COUNT_CASES), len(WINDOW_CASES), len(BALLOT_CASES), len(R74_CASES), len(R78K_CASES), len(LATENT_CASES),
             len(PERSON_KEYS_CASES), len(NODES_CASES), len(RCV_CASES), len(ANSWER_CASES) + len(ANSWER_KEYS_CASES), n, caught, len(PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    # --jobs N: the planted breaks N at a time, each in a process of its own (plants_forked); the cases and the answers are the same
    _jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 1
    sys.exit(main(_jobs))

