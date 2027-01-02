#!/usr/bin/env python3
"""
check_keeps.py: whether a `membership:keeps` row counts (CC 3.1.3.2, "The tips"), as seat.keeps_counts reads it.

The text: "A counted `membership:keeps` row names further tips for one end, which it cites in `refs.also.cites`, and it names the
roster head it is counted over. It takes the count a removal of that member takes in that room (CC 4.5.13), over the members at
that head less each whose end is in the row's past. Where one voice remains, that voice's signature meets the count. [...] A
`keeps` row that cites no end of that member's seat concludes nothing, `keeps_cites_no_end`." data/governance_policy_acts.tsv
carries the act `keeps` (a removal's policy in a community, a family or an affiliation).

The rule, read by seat.keeps_counts (the crate's `seat::keeps_counts`):
    the end        the ONE cited row that is a removal or a resignation of the row's member, compared by person (WIRE_MAP
                   `extends`): other citations (another member's resignation, the places of a voice's keys) are never the end;
                   none, or two: it concludes nothing
    the members    those at the head it names, less each whose end is in its past (a resignation, or a counted removal), by
                   person: the member whose seat ended is no voice; an agent is no voice
    one voice      where one person remains, that person's signature meets the count; none remains, nothing does
    more           the count a removal of that member takes in that room: the room's protocol over those members, with the
                   community's floor of two voices (one voice is not enough, two are)

Every case is read in every arrival order of its rows (a fixed sample of 200 where more than five stand above the founding one).

Planted breaks (seat.MUT), each of which must change a case's answer:
    keeps_end_any            of two cited ends one is read as the end
    keeps_cites_key_person   a cited leaving of an agent is the end of the person whose list names its key
    keeps_ended_in_base      the members whose end is in the row's past are counted over, and may sign
    keeps_one_voice_floor    one voice remaining is held to the removal's floor of two
    keeps_head_unread        a head that is not the newest counted change in the row's past counts
    keeps_ended_by_person    one ended key of a person takes out the person, though another key of theirs still sits
    keeps_founder_body_unread a family under founder_only is counted over its members
    agent_voice              an agent's signature is a voice (the room's own plant: counted_keys)
    agent_counted_over       an agent is counted over, in the base (the room's own plant: counted_keys)
    keeps_member_votes       the member the row is about, admitted again since, is counted over and may sign
    lock_keeps_stopped       a locked room stops a keeps row (CC 4.5.13 says it does not)

    python3 -I check_keeps.py      exit 1 on any difference
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import seat as ST  # noqa: E402
ST.LAW_LOCK[0] = "not_read"      # the count of a keeps row is the subject here; the lock has its own checks (check_election.py)
ST.LAW_ADULT[0] = "not_read"      # law.duty_adult: these worlds are about something else; the statement has its own check (check_duty_adult.py)

CK = ST.CK
T, F = True, False
OBJ = "g"
RULE = lambda r, P, past: ST.seat_rule(r, P, past)

G2 = ST.offer("g", "A", ("A", "B"), "member", "@", "self", cosigners=("B",))                  # a chat of two
G3 = ST.offer("g", "A", ("A", "B", "C"), "member", "@", "self", cosigners=("B", "C"))         # three
RB = ST.resignation("rb", "B", OBJ, "g")                                                     # B resigns
RC = ST.resignation("rc", "C", OBJ, "g")                                                     # C resigns
XC = ST.unseat("xc", "A", "C", "member", OBJ, "group", ("g",), head=("g",), policy="community_remove", cosigners=("B",))   # A and B remove C


def keeps(i, signer, member, head, cites, names=(), cosigners=()):
    return ST.keeps(i, signer, member, OBJ, head, cites, names=names, cosigners=tuple(cosigners))


def admit(i, k, signers, heads, scope="member"):
    ks = (k,) if isinstance(k, str) else tuple(k)
    return ST.offer(i, signers[0], k, scope, OBJ, "group", tuple(heads), head=tuple(heads), policy="community_invite",
                    cosigners=tuple(signers[1:]) + tuple(x for x in ks if x not in signers))


MD = admit("md", "D", ("A", "B", "C"), ("g",))                                              # D joins the room of three
BB = ST.offer("bb", "A", ("B",), "member", OBJ, "group", ("g", "rb"), head=("g",), policy="community_invite", cosigners=("B",))   # B is admitted again
AG = admit("ag", "AG", ("A", "B"), ("g",), "agent")                                         # an agent in the chat of two
FF = ST.found("g", "A", ("A", "B", "C"), {"founder": ("A",)}, cosigners=("B", "C"), group_kind="family", family_key_id="FK",
              consensus_protocol="founder_only")
FF2 = ST.found("g", "A", ("A", "B"), {"founder": ("A",)}, cosigners=("B",), group_kind="family", family_key_id="FK",
               consensus_protocol="founder_only")
FQ1 = ST.found("g", "A", ("A", "B", "C"), {"founder": ("A",)}, cosigners=("B", "C"), group_kind="family", family_key_id="FK",
               consensus_protocol="quorum:1/3")
# a person with two room keys: D and D2 are D's keys (the self roster `la` lists both), both seated in the room
GP = ST.found("g", "A", ("A", "B", "C", "D", "D2"), cosigners=("B", "C", "D", "D2"))
LA2 = ST.found("la", "D", ("D",), scope="self")
OA2 = ST.offer("oa2", "D", ("D2",), "self", "la", "self", ("la",))
XD = ST.unseat("xd", "A", "D2", "member", OBJ, "group", ("g",), head=("g",), policy="community_remove", cosigners=("B", "C"))
AOA2 = ST.accept("aoa2", "D2", "oa2", ("oa2",))                                              # D2 accepts: D's second key
PERS = [GP, LA2, OA2, AOA2, XD, ST.resignation("rb", "B", OBJ, "xd"), ST.resignation("rc", "C", OBJ, "xd")]
RD2 = ST.resignation("rd2", "D2", OBJ, "g")
RD2 = dict(RD2, names=tuple(RD2["names"]) + ("aoa2",))                                       # it has the link of D and D2 in its past
PERS2 = [GP, LA2, OA2, AOA2, RD2, ST.resignation("rb", "B", OBJ, "g"), ST.resignation("rc", "C", OBJ, "g")]
# an agent that is seated as a member too. The agent's seat comes first: an admission in scope `agent` of a key that already holds a person's
# seat in the room concludes nothing (KEY_KIND.md 5k), and a key is in no count while it holds the agent's seat
AGB = admit("agb", "AG", ("A", "B"), ("g",), "agent")
AGM = admit("agm", "AG", ("A", "B"), ("agb",))
# (name, rows, the keeps row's id, whether it counts)
# C's second key C2, on C's own list, and the same key admitted by the room's count as an agent (KEY_KIND.md 5b)
LC = [ST.found("lc", "C", ("C",), scope="self"), ST.offer("oc2", "C", ("C2",), "self", "lc", "self", ("lc",)), ST.accept("aoc2", "C2", "oc2", ("oc2",))]
AC2 = admit("ac2", "C2", ("A", "B", "C"), ("g",), "agent")

# an agent AD on the list of D (D's own self roster names it), and the room seats AD as an agent: AD's leaving ends its own seat and nobody else's
# (KEY_IN_ROOM.md 5; CC 3.1.3.2: "A `keeps` row that cites no end of that member's seat concludes nothing"), so a keeps row about D that cites it cites no end of D's seat
G4 = ST.found("g", "A", ("A", "B", "C", "D"), cosigners=("B", "C", "D"))
LDA = [ST.found("ld", "D", ("D",), scope="self"), ST.offer("oad", "D", ("AD",), "self", "ld", "self", ("ld",)), ST.accept("aoad", "AD", "oad", ("oad",))]
AGD = admit("agd", "AD", ("A", "B", "C"), ("g",), "agent")
RAD = ST.resignation("rad", "AD", OBJ, "agd")                          # the agent leaves its own seat
RDD = ST.resignation("rdd", "D", OBJ, "g")                             # D leaves theirs
KN = ("rad", "oad", "aoad")

CASES = [
    ("a chat of two where B resigned: A, the one voice that remains, signs alone",
     [G2, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",))], "k", T),
    ("a chat of two where B resigned: B signs alone, and is no voice", [G2, RB, keeps("k", "B", "B", "g", ("rb",), names=("rb",))], "k", F),
    ("a chat of two where B resigned: B and A sign, A the one voice", [G2, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",), cosigners=("B",))],
     "k", T),
    ("a room of three where both others left: A signs alone",
     [G3, RB, RC, keeps("k", "A", "B", "g", ("rb", "rc"), names=("rb", "rc"))], "k", T),
    ("the same where the row cites only B's resignation: C's is in its past and C is no voice",
     [G3, RB, RC, keeps("k", "A", "B", "g", ("rb",), names=("rb", "rc"))], "k", T),
    ("the same, C signing for B's end: C left, and is no voice", [G3, RB, RC, keeps("k", "C", "B", "g", ("rb",), names=("rb", "rc"))], "k", F),
    ("a room of three where B resigned and C was removed (A and B signed that removal): the end of C is in the row's past too, "
     "and A, the one voice that remains, signs alone",
     [G3, XC, RB, keeps("k", "A", "B", "xc", ("rb",), names=("rb", "xc"))], "k", T),
    ("a room of three where B resigned: one voice of the two that remain is not enough",
     [G3, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",))], "k", F),
    ("a room of three where B resigned: A signs, and C by C's second key: the two that remain",
     [G3] + LC + [RB, keeps("k", "A", "B", "g", ("rb",), names=("rb", "aoc2"), cosigners=("C2",))], "k", T),
    ("the same where the room has seated that second key as an agent: no voice of C, one of the two that remain",
     [G3] + LC + [AC2, ST.resignation("rb", "B", OBJ, "ac2"), keeps("k", "A", "B", "ac2", ("rb",), names=("rb", "aoc2"), cosigners=("C2",))], "k", F),
    ("a room of three where B resigned: A and C, the two that remain, are", [G3, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",),
                                                                                        cosigners=("C",))], "k", T),
    ("a room of three where B resigned: A and B sign, and B is no voice", [G3, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",),
                                                                                      cosigners=("B",))], "k", F),
    ("a room of three after a counted removal of C: one voice of the two that remain is not enough",
     [G3, XC, keeps("k", "A", "C", "xc", ("xc",), names=("xc",))], "k", F),
    ("a room of three after a counted removal of C: the two that remain are", [G3, XC, keeps("k", "A", "C", "xc", ("xc",), names=("xc",),
                                                                                         cosigners=("B",))], "k", T),
    ("a family under quorum:1/3 (a word no community may declare): B resigned, A alone of the two that remain is under the floor of two a "
     "family's removal takes", [FQ1, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",))], "k", F),
    ("the same family: A and C, the two that remain, are", [FQ1, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",), cosigners=("C",))], "k", T),
    ("a chat of two where B resigned and was admitted again: B is no voice of the row about B, and A signs alone",
     [G2, RB, BB, keeps("k", "A", "B", "bb", ("rb",), names=("rb",))], "k", T),
    ("the same, B signing alone: nobody restores their own rows", [G2, RB, BB, keeps("k", "B", "B", "bb", ("rb",), names=("rb",))], "k", F),
    ("a room of three after a counted removal of C: C signs with A, and C is no voice",
     [G3, XC, keeps("k", "A", "C", "xc", ("xc",), names=("xc",), cosigners=("C",))], "k", F),
    ("an agent signs: the agent is no voice, and the chat of two's one voice has not signed",
     [G2, AG, RB, keeps("k", "AG", "B", "ag", ("rb",), names=("rb",))], "k", F),
    ("an agent signs with the one voice that remains: that voice's signature meets the count",
     [G2, AG, RB, keeps("k", "A", "B", "ag", ("rb",), names=("rb",), cosigners=("AG",))], "k", T),
    ("an agent's key that holds a member's seat in a person's place too: that seat stays in the base and its key votes for it no more, so A is one of the "
     "two that remain (KEY_IN_ROOM.md 4)", [G2, AGB, AGM, RB, keeps("k", "A", "B", "agm", ("rb",), names=("rb",))], "k", F),
    ("the same agent signs alone: it is no voice", [G2, AGB, AGM, RB, keeps("k", "AG", "B", "agm", ("rb",), names=("rb",))], "k", F),
    ("an old head: the row has D's admission in its past and names the head before it: it concludes nothing (A and C sign)",
     [G3, MD, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb", "md"), cosigners=("C",))], "k", F),
    ("the same naming the newer head: D sits there, and A, D and C remain, two of three sign",
     [G3, MD, RB, keeps("k", "A", "B", "md", ("rb",), names=("rb",), cosigners=("D",))], "k", T),
    ("a concurrent admission, not in the row's past, is no newer head of it: A and C, the two that remain, count at g",
     [G3, MD, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",), cosigners=("C",))], "k", T),
    ("no head is named: it concludes nothing", [G2, RB, ST.keeps("k", "A", "B", OBJ, (), ("rb",), names=("rb",))], "k", F),
    ("a family under founder_only, B resigned: A, a founder, signs alone among A and C, who remain: it counts",
     [FF, RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",))], "k", T),
    ("the same, signed by C, who is no founder: it does not count", [FF, RB, keeps("k", "C", "B", "g", ("rb",), names=("rb",))], "k", F),
    ("a family of two under founder_only, the founder A resigned: B, the one member that remains and no founder, signs alone: it counts",
     [FF2, ST.resignation("ra", "A", OBJ, "g"), keeps("k", "B", "A", "g", ("ra",), names=("ra",))], "k", T),
    ("a room where D holds two room keys, D2 removed and B and C resigned: D still sits by the other key, so A alone of the two that remain "
     "is not enough", PERS + [keeps("k", "A", "B", "xd", ("rb",), names=("rb", "rc", "xd", "aoa2"))], "k", F),
    ("the same: A and D, the two that remain, are", PERS + [keeps("k", "A", "B", "xd", ("rb",), names=("rb", "rc", "xd", "aoa2"), cosigners=("D",))],
     "k", T),
    ("the same with only C gone beside D2: A and B of the three persons that remain are", [r for r in PERS if r["id"] != "rb"] +
     [keeps("k", "A", "C", "xd", ("rc",), names=("rc", "xd", "aoa2"), cosigners=("B",))], "k", T),
    ("the same: A and D sign for the end of D2, D's own, and D is no voice of it", PERS + [keeps("k", "A", "D2", "xd", ("xd",),
     names=("rb", "rc", "xd", "aoa2"), cosigners=("D",))], "k", T),
    ("the same: D alone signs for the end of D2: nobody restores their own rows", PERS + [keeps("k", "D", "D2", "xd", ("xd",),
     names=("rb", "rc", "xd", "aoa2"))], "k", F),
    ("D resigns by the key D2, the link of the two keys in the resignation's past: it ends every seat of the person, and A signs alone",
     PERS2 + [keeps("k", "A", "B", "g", ("rb",), names=("rb", "rc", "rd2", "aoa2"))], "k", T),
    # (a leaving in a row's past is read as a reader who holds that whole past reads it: KEY_IN_ROOM.md 2b)
    ("the same with the link not in the resignation's past and in the row's own: D has left here too",
     [ST.resignation("rd2", "D2", OBJ, "g") if r["id"] == "rd2" else r for r in PERS2] +
     [keeps("k", "A", "B", "g", ("rb",), names=("rb", "rc", "rd2", "aoa2"))], "k", T),
    ("and with the link in neither past: D sits by the other key, and A alone is not enough",
     [ST.resignation("rd2", "D2", OBJ, "g") if r["id"] == "rd2" else r for r in PERS2] +
     [keeps("k", "A", "B", "g", ("rb",), names=("rb", "rc", "rd2"))], "k", F),
    ("two ends of the member are cited: it concludes nothing",
     [G3, RB, ST.unseat("xb", "A", "B", "member", OBJ, "group", ("g",), head=("g",), policy="community_remove", cosigners=("C",)),
      keeps("k", "A", "B", "xb", ("rb", "xb"), names=("rb", "xb"), cosigners=("C",))], "k", F),
    ("two ends are cited and one never met its count (a removal by A alone): two end rows, it concludes nothing",
     [G3, RB, ST.unseat("xb", "A", "B", "member", OBJ, "group", ("g",), head=("g",), policy="community_remove"),
      keeps("k", "A", "B", "xb", ("rb", "xb"), names=("rb", "xb"), cosigners=("C",))], "k", F),
    ("one end is cited and it never met its count: the row concludes, and adds nothing the end does not (A and C, the others, sign)",
     [G3, ST.unseat("xb", "A", "B", "member", OBJ, "group", ("g",), head=("g",), policy="community_remove"),
      keeps("k", "A", "B", "g", ("xb",), names=("xb",), cosigners=("C",))], "k", T),
    ("an affiliation is not read in this release: it concludes nothing",
     [ST.found("g", "A", ("A", "B"), None, cosigners=("B",), declared_cohort="affiliations"), RB, keeps("k", "A", "B", "g", ("rb",), names=("rb",))], "k", F),
    ("no end is cited (keeps_cites_no_end): it concludes nothing", [G2, RB, keeps("k", "A", "B", "g", (), names=("rb",))], "k", F),
    ("only another member's end is cited: it is no end of this member's seat", [G3, RB, RC, keeps("k", "A", "B", "g", ("rc",), names=("rb", "rc"))],
     "k", F),
    ("the cited row is no end (a bare admission): it concludes nothing", [G2, MD, keeps("k", "A", "B", "g", ("md",), names=("md",))], "k", F),
    ("a room of four, D's list names the agent AD and the room seats AD as an agent; AD leaves, and a keeps row about D cites that leaving: it is no end of "
     "D's seat, and the row concludes nothing (keeps_cites_no_end)", [G4] + LDA + [AGD, RAD, keeps("k", "A", "D", "agd", ("rad",), names=KN, cosigners=("B", "C"))], "k", F),
    ("the same row about AD, whose seat it ended: it counts", [G4] + LDA + [AGD, RAD, keeps("k", "A", "AD", "agd", ("rad",), names=KN, cosigners=("B", "C"))], "k", T),
    ("the same room: D leaves, and the row about D cites D's own leaving: it counts", [G4] + LDA + [AGD, RDD, keeps("k", "A", "D", "agd", ("rdd",), names=("rdd",) + KN[1:], cosigners=("B", "C"))], "k", T),
    ("the same room: AD leaves and D leaves, and the row about D cites both: the agent's is no end of D's seat, so D's own is the one it extends",
     [G4] + LDA + [AGD, RAD, RDD, keeps("k", "A", "D", "agd", ("rad", "rdd"), names=("rdd",) + KN, cosigners=("B", "C"))], "k", T),
]
# CC 4.5.13, "What the lock reaches": "A `membership:keeps` row is not stopped: it seats nobody, moves no duty and shows only rows the
# room holds." (data/lock_table.tsv `membership:{stage}`, label `keeps`; seat.LOCK_TABLE). A room whose only moderator left is locked: a
# removal there concludes nothing (`community_locked`), a keeps row counts
G3M = ST.found("g", "A", ("A", "B", "C"), {"moderate": ("A",)}, cosigners=("B", "C"))        # A the only moderator
LA = ST.withdraw("la", "A", "g", ("g",), scope="moderate")                                    # A lays the duty down: the room is locked
XB = ST.unseat("xb", "A", "B", "member", OBJ, "group", ("la",), head=("g",), policy="community_remove", cosigners=("C",))
LOCKED = [
    ("a room whose only moderator left is locked: a counted removal concludes nothing", [G3M, LA, XB], "xb", F),
    ("the same room: a keeps row for C's resignation, signed by the two that remain, counts", [G3M, LA, RC, keeps("k", "A", "C", "g", ("rc",), names=("rc", "la"), cosigners=("B",))], "k", T),
    ("the same room: a keeps row with one of the two that remain does not, as in a room with a moderator", [G3M, LA, RC, keeps("k", "A", "C", "g", ("rc",), names=("rc", "la"))], "k", F),
]
PLANTS = ("keeps_end_any", "keeps_member_votes", "keeps_ended_in_base", "keeps_one_voice_floor", "agent_voice", "agent_counted_over", "keeps_head_unread",
          "keeps_ended_by_person", "keeps_founder_body_unread", "keeps_cites_key_person")
LOCK_PLANTS = ("lock_keeps_stopped",)


def orders(tail):
    """Every order of the rows above the founding one; a fixed sample of 200 where there are more than five."""
    if len(tail) <= 5: return list(itertools.permutations(tail))
    rnd = random.Random(len(tail))
    return [tuple(tail), tuple(tail[::-1])] + [tuple(rnd.sample(tail, len(tail))) for _ in range(198)]


def counts(rows, kid, plant=None, arrive=False, law="not_read"):
    saved = set(ST.MUT)
    if plant: ST.MUT.add(plant)
    ST.forget_memos()
    ST.LAW_LOCK.append(law)
    try:
        rows = ST.honest(list(rows))
        with ST.holding_all(rows):
            S = CK.arrive(rows, RULE) if arrive else CK.concluded(CK.kept(rows), RULE)
        return bool(S.C[kid])
    finally:
        ST.LAW_LOCK.pop()
        ST.MUT.clear(); ST.MUT |= saved


def main():
    problems, n_orders = [], 0
    for name, rows, kid, want in CASES:
        got = counts(rows, kid)
        if got != want:
            problems.append("%s: counts %s, expected %s" % (name, got, want))
        for p in orders(rows[1:]):
            n_orders += 1
            if counts([rows[0]] + list(p), kid, arrive=True) != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in p]))
                break
    for name, rows, kid, want in LOCKED:
        got = counts(rows, kid, law="text")
        if got != want:
            problems.append("%s: counts %s, expected %s" % (name, got, want))
        for p in orders(rows[1:]):
            n_orders += 1
            if counts([rows[0]] + list(p), kid, arrive=True, law="text") != got:
                problems.append("%s: order %s differs" % (name, [r["id"] for r in p]))
                break
    # the fixtures record the answers the generator's own conclusion gives: they must be this check's expectations
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
    import kernel_fixtures as KF  # noqa: E402
    for name, got, want in KF.keeps_recorded():
        if got != want:
            problems.append("%s: the fixture would record %s, expected %s" % (name, got, want))
    caught = 0
    for plant in LOCK_PLANTS:
        hit = [name for name, rows, kid, want in LOCKED if counts(rows, kid, plant, law="text") != want]
        caught += bool(hit)
        print("  plant %-22s %s" % (plant, "caught by %d cases, first: %s" % (len(hit), hit[0]) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % plant)
    for plant in PLANTS:
        hit = [name for name, rows, kid, want in CASES if counts(rows, kid, plant) != want]
        caught += bool(hit)
        print("  plant %-22s %s" % (plant, "caught by %d cases, first: %s" % (len(hit), hit[0]) if hit else "NOT CAUGHT"))
        if not hit:
            problems.append("plant %s not caught" % plant)
    for p in problems:
        print(p)
    print("RESULT: %s: %d cases, %d orders, %d of %d planted breaks caught"
          % ("ok" if not problems else "%d problems" % len(problems), len(CASES) + len(LOCKED), n_orders, caught, len(PLANTS) + len(LOCK_PLANTS)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
